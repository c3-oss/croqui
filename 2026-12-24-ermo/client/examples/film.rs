//! Films a play without a window, sixty pictures a second and the sound with them:
//! `cargo run --release -p ermo-client --example film -- 127.0.0.1:4391 OUT "in ACCOUNT PASS WORDS; enter Ash; hour 22; ready; film; go 100 112; slay 3 20; cut"`.
//!
//! `SLOW=4` for this and for the server gives each picture four times as long; the film runs at the usual speed.
//! `OUT.mov` and `OUT.f32` (48 kHz, stereo) come out. The pointer glides like a hand and is drawn, because no window draws it.
//! Each order prints the time of the film at which it begins.
//!
//! | Order | What it does |
//! | --- | --- |
//! | `in ACCOUNT PASS`, `account ACCOUNT PASS`, `enter NAME`, `leave` | `account` opens a new one when there is none, `leave` goes back to the people |
//! | `ready`, `wait S`, `play S` | Until all pictures are here, some seconds, or at most S seconds until one is in the world |
//! | `hour H` | Holds the hour of the light. A number below 0 lets the clock of the server through |
//! | `before S`, `eleven S` | Waits until S seconds before 04:10 by the clock of the server, or up to S seconds for it |
//! | `film [NAME]`, `cut` | Begin and end. With a name the film is `OUT_NAME`. Prints the unix time of the first picture in ms |
//! | `still NAME` | Writes `OUT_NAME.png` |
//! | `music V`, `sound V`, `ambience V` | The sliders, 0 to 1 |
//! | `hud on\|off`, `hints on\|off`, `minimap on\|off`, `pointer on\|off` | Without `hud` neither the interface nor the pointer is drawn, and both still work |
//! | `interface S` | The size of the interface as in the settings, 1 is usual, 2 is the most |
//! | `zoom Z` | The zoom of the game: 0.75 to 1.5, sharp up to 1.06 |
//! | `lens X Y Z [S]` | Without `hud`: looks at a part of the picture, Z times nearer (1 to 1.6), with its middle X Y shares of the picture from the middle. Glides there in S seconds while other orders go on |
//! | `go X Y [S]`, `walk X Y [S]` | Leads with the button held until one is there, or finds the way by itself |
//! | `slay N S [KEYS]` | Fights the nearest until N have fallen or S seconds are over. `KEYS` such as `R1243`, in turns, `R` for the right button |
//! | `fight S [care] KEYS` | S seconds against the nearest with the button held. Each key once, in turn, when it has rested; `-` waits a second. `care` rolls out of announced marks |
//! | `prey [KIND]` | `slay`, `fight`, `use` and `aim` go for the nearest of this kind while one stands |
//! | `use KEY [X Y]` | A skill at the nearest foe or at a place |
//! | `aim`, `cast KEYS [S]` | Keeps the pointer on the nearest foe. Uses skills one after the other, S seconds apart |
//! | `take N` | Picks up what lies near |
//! | `on KIND [NAME]`, `see KIND [NAME]` | Clicks the nearest player, npc, monster, foe, node, station, loot or portal, or only points at it |
//! | `tap PART`, `right PART`, `over PART`, `drag PART PART`, `wheel N` | Parts of the interface by name. `parts` lists them |
//! | `roll X Y`, `key NAME`, `hold NAME S`, `type WORDS`, `rest X Y` | `X Y` of `rest` are shares of the picture |
//! | `listen FILE` | Takes orders from a file while it grows, up to the line `end` |
//! | `say` | Where one is and what is near |

use ermo::app::App;
use ermo::input::{Hands, named};
use paint::{Painter, Quality, wgpu};
use rules::wire::{Intro, Up};
use std::io::Write;
use std::sync::mpsc::{SyncSender, sync_channel};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};
use ui::egui::{MouseWheelUnit, PointerButton, vec2};

const RATE: f64 = 60.0;
const HEARD: usize = 800;

#[derive(Clone)]
enum Goal { Still, Pixel(f32, f32), Ground(f32, f32), Thing(u32), Foe, Part(String) }
struct Tape { out: String, to: SyncSender<Vec<u8>>, end: std::thread::JoinHandle<()>, sound: Vec<[f32; 2]>, from: f64, n: u32, behind: f64 }
/// Where the free view is and where it goes: middle and nearness, from when and how long.
#[derive(Clone, Copy)]
struct Lens { from: [f32; 3], to: [f32; 3], since: f64, lasts: f64 }
impl Lens {
    fn at(&self, now: f64) -> [f32; 3] { if self.lasts <= 0.0 { return self.to } let t = ((now - self.since) / self.lasts.max(0.001)).clamp(0.0, 1.0) as f32; let k = t * t * (3.0 - 2.0 * t); std::array::from_fn(|i| self.from[i] + (self.to[i] - self.from[i]) * k) }
}
struct Shape { side: usize, hot: [i32; 2], px: Vec<u8> }
struct Film { app: App, painter: Painter, hands: Hands, w: u32, h: u32, native: f32, start: Instant, hour: Option<f32>, at: [f32; 2], goal: Goal, tape: Option<Tape>, late: f64, slow: f64, shapes: Vec<(&'static str, Shape)>, cursor: ui::Cursor, out: String, hud: bool, pointer: bool, lens: Lens, told: (f64, f32), prey: String }

fn kind(what: &Intro) -> (&'static str, String) {
    match what {
        Intro::Player { name, .. } => ("player", name.clone()), Intro::Monster { kind, .. } | Intro::Helper { kind, .. } => ("monster", kind.get().id.clone()), Intro::Npc { npc } => ("npc", npc.get().id.clone()),
        Intro::Node { node, .. } => ("node", node.get().id.clone()), Intro::Station { station, .. } => ("station", station.get().id.clone()), Intro::Loot { item, .. } => ("loot", item.map_or("cells".into(), |i| i.get().id.clone())), Intro::Portal { .. } => ("portal", String::new()),
    }
}

impl Film {
    /// The clock of the film goes in even steps. `late` is what it has lost to the real one.
    fn now(&self) -> f64 { match &self.tape { Some(t) => t.from + f64::from(t.n) / RATE, None => self.real() } }
    fn real(&self) -> f64 { self.start.elapsed().as_secs_f64() / self.slow - self.late }

    fn picture(&mut self) {
        let now = self.now();
        let held = self.hour.map(|h| h * 3600.0);
        if let Some(what) = held { self.app.view.clock = ui::Dated { at: now, what } }
        self.glide();
        let raw = self.hands.take(self.w, self.h, self.native, self.app.ctx.zoom_factor());
        if let Some(c) = self.app.picture(&mut self.painter, raw, now).cursor { self.cursor = c }
        // What differs from the held hour came from the server.
        let c = &self.app.view.clock;
        if held.is_none_or(|h| c.what != h) { self.told = (c.at, c.what) }
        if !self.hud { self.bare(now) }
        let mut heard = [[0.0f32; 2]; HEARD];
        self.app.sound.render(&mut heard);
        let px = self.tape.is_some().then(|| {
            let mut px = self.painter.read().px;
            if self.hud && self.pointer { self.point(&mut px) }
            px
        });
        let (real, slow) = (self.real(), self.slow);
        if let Some((t, px)) = self.tape.as_mut().zip(px) {
            t.sound.extend(heard);
            t.to.send(px).expect("the film is being written");
            t.n += 1;
            let next = t.from + f64::from(t.n) / RATE;
            t.behind = t.behind.max(real - next);
            std::thread::sleep(Duration::from_secs_f64((next - real).max(0.0) * slow));
        } else {
            self.painter.wait();
            std::thread::sleep(Duration::from_secs_f64((now + 1.0 / RATE - self.real()).max(0.0) * self.slow));
        }
    }

    /// Draws the same moment again without the interface, and through the lens.
    fn bare(&mut self, now: f64) {
        self.app.scene.bursts.clear();
        // Rings say who is who and where a gate is.
        self.app.scene.marks.retain(|m| !matches!(m.shape, paint::Shape::Ring { .. }));
        let ([x, y, near], eye) = (self.lens.at(now), self.app.scene.camera);
        let (near, k) = (near.max(1.0), self.painter.view(&eye).scale());
        let room = (1.0 - 1.0 / near) / 2.0;
        let ((sx, sy), w, h) = (paint::project(eye.x, eye.y, 0.0), self.w as f32, self.h as f32);
        let (cx, cy) = paint::unproject(sx + x.clamp(-room, room) * w / k, sy + y.clamp(-room, room) * h / k, 0.0);
        self.app.scene.camera = paint::Camera { x: cx, y: cy, zoom: eye.zoom * near, ..eye };
        self.painter.draw(&self.app.scene, None);
        self.app.scene.camera = eye;
    }

    fn aim(&self) -> Option<[f32; 2]> {
        let (w, h) = (self.w as f32, self.h as f32);
        match &self.goal {
            Goal::Still => None,
            Goal::Pixel(x, y) => Some([*x, *y]),
            // Far places are pointed at within the free middle of the picture.
            Goal::Ground(x, y) => {
                let (px, py) = self.painter.view(&self.app.scene.camera).to_screen(*x, *y, 0.0);
                let (dx, dy) = (px - w / 2.0, py - h / 2.0);
                // A button pressed over a creature would attack it.
                let k = (w * 0.27 / dx.abs().max(1.0)).min(h * 0.27 / dy.abs().max(1.0)).min(1.0) * if self.cursor == ui::Cursor::Attack { 0.5 } else { 1.0 };
                Some([w / 2.0 + dx * k, h / 2.0 + dy * k])
            }
            Goal::Thing(id) => self.app.view.things.iter().find(|t| t.id == *id).map(|t| [(t.head[0] + t.foot[0]) / 2.0, t.head[1] * 0.45 + t.foot[1] * 0.55]),
            Goal::Foe => self.foe(16.0).and_then(|id| self.app.view.things.iter().find(|t| t.id == id)).map(|t| [(t.head[0] + t.foot[0]) / 2.0, t.head[1] * 0.45 + t.foot[1] * 0.55]),
            Goal::Part(name) => self.app.ui.hot().iter().find(|p| p.0.contains(name.as_str())).map(|p| { let c = p.1.center() * self.app.ctx.zoom_factor() * self.native; [c.x, c.y] }),
        }
    }
    fn far(&self) -> f32 { self.aim().map_or(0.0, |a| (a[0] - self.at[0]).hypot(a[1] - self.at[1])) }
    fn glide(&mut self) {
        let Some(to) = self.aim() else { return };
        let (dx, dy) = (to[0] - self.at[0], to[1] - self.at[1]);
        let far = dx.hypot(dy);
        if far < 0.5 { return }
        let step = (far * 0.15).max(1.5).min(self.w as f32 / 45.0).min(far);
        self.at = [self.at[0] + dx / far * step, self.at[1] + dy / far * step];
        self.hands.to(self.at[0], self.at[1]);
    }
    fn wait(&mut self, s: f64) { let end = self.now() + s; while self.now() < end { self.picture() } }
    fn until(&mut self, s: f64, f: impl Fn(&Film) -> bool) -> bool { let end = self.now() + s; while self.now() < end { self.picture(); if f(self) { return true } } false }
    /// Glides there and waits for the pointer to come.
    fn reach(&mut self, goal: Goal) { self.goal = goal; self.until(1.6, |f| f.far() < 9.0); }
    /// Glides to a part of the interface, or says that there is none of this name.
    fn part(&mut self, name: &str) -> bool {
        let here = self.app.ui.hot().iter().any(|p| p.0.contains(name));
        if here { self.reach(Goal::Part(name.into())) } else { println!("no part {name}") }
        here
    }
    fn click(&mut self) { self.press(PointerButton::Primary) }
    fn press(&mut self, b: PointerButton) { self.hands.button(b, true); self.wait(0.08); self.hands.button(b, false); self.picture() }
    fn key(&mut self, code: &str) { self.hold(code, 0.07) }
    fn hold(&mut self, code: &str, s: f64) { let k = named(code).unwrap_or_else(|| panic!("no key {code}")); self.hands.key(k, Some(k), true, false); self.wait(s); self.hands.key(k, Some(k), false, false); self.picture() }
    /// A skill by its key, `R` or `0` for the one of the right button.
    fn skill(&mut self, c: char) { if c == 'R' || c == '0' { self.press(PointerButton::Secondary) } else { self.key(&c.to_string()) } }

    fn go(&mut self, x: f32, y: f32, limit: f64) {
        self.goal = Goal::Ground(x, y);
        self.wait(0.2);
        self.until(0.7, |f| f.cursor != ui::Cursor::Attack);
        self.hands.button(PointerButton::Primary, true);
        let there = self.until(limit, |f| (f.app.view.at[0] - x).hypot(f.app.view.at[1] - y) < 1.2);
        self.hands.button(PointerButton::Primary, false);
        self.goal = Goal::Still;
        self.picture();
        if !there { println!("{:5.1} s: not at {x} {y} but at {:.1} {:.1}", self.time(), self.app.view.at[0], self.app.view.at[1]) }
    }
    fn time(&self) -> f64 { self.tape.as_ref().map_or(0.0, |t| f64::from(t.n) / RATE) }
    fn foe(&self, reach: f32) -> Option<u32> {
        if let Some(id) = (!self.prey.is_empty()).then(|| self.nearest("monster", &self.prey)).flatten() { return Some(id) }
        let v = &self.app.view;
        v.things.iter().filter(|t| !t.fallen && self.app.crowd.get(t.id).is_some_and(ermo::crowd::Body::foe)).map(|t| (t.id, (t.at[0] - v.at[0]).hypot(t.at[1] - v.at[1]))).filter(|t| t.1 < reach).min_by(|a, b| a.1.total_cmp(&b.1)).map(|t| t.0)
    }
    fn stands(&self, id: u32) -> bool { self.app.view.things.iter().any(|t| t.id == id && !t.fallen) }
    fn slay(&mut self, n: usize, limit: f64, keys: &[char]) {
        let (end, mut fallen, mut turn, mut next) = (self.now() + limit, 0, 0, self.now() + 0.2);
        while fallen < n && self.now() < end {
            let Some(id) = self.foe(13.0) else { println!("{:5.1} s: nobody left after {fallen}", self.time()); break };
            self.goal = Goal::Thing(id);
            self.until(0.5, |f| f.far() < 40.0);
            self.hands.button(PointerButton::Primary, true);
            while self.stands(id) && self.now() < end {
                self.picture();
                let near = self.app.view.things.iter().find(|t| t.id == id).is_some_and(|t| (t.at[0] - self.app.view.at[0]).hypot(t.at[1] - self.app.view.at[1]) < 7.0);
                if near && self.now() > next && self.ready() && self.far() < 60.0 {
                    self.skill(keys[turn % keys.len()]);
                    (turn, next) = (turn + 1, self.now() + 0.95);
                }
            }
            self.hands.button(PointerButton::Primary, false);
            if !self.stands(id) { fallen += 1; println!("{:5.1} s: {fallen} down, life {:.0}, charge {:.0}", self.time(), self.app.view.now.life, self.app.view.now.charge) }
            self.wait(0.12);
        }
        self.goal = Goal::Still;
    }
    fn take(&mut self, n: usize) {
        for _ in 0..n {
            let v = &self.app.view;
            let Some(id) = v.things.iter().filter(|t| matches!(t.what, Intro::Loot { .. })).map(|t| (t.id, (t.at[0] - v.at[0]).hypot(t.at[1] - v.at[1]))).filter(|t| t.1 < 9.0).min_by(|a, b| a.1.total_cmp(&b.1)).map(|t| t.0) else { return };
            self.reach(Goal::Thing(id));
            self.click();
            self.goal = Goal::Still;
            self.until(2.5, |f| !f.app.view.things.iter().any(|t| t.id == id));
            println!("{:5.1} s: took one", self.time());
        }
    }

    fn skinned(&self) -> bool { self.app.skin.len() == 2 }
    /// The nearest of a kind, one with this in its name.
    fn nearest(&self, of: &str, name: &str) -> Option<u32> {
        let v = &self.app.view;
        if of == "foe" && name.is_empty() { return self.foe(30.0) }
        v.things.iter().filter(|t| t.id != v.id && !t.fallen).filter(|t| { let (k, n) = kind(&t.what); (k == of || of == "foe" && k == "monster") && n.contains(name) }).min_by(|a, b| { let far = |t: &ui::Thing| (t.at[0] - v.at[0]).hypot(t.at[1] - v.at[1]); far(a).total_cmp(&far(b)) }).map(|t| t.id)
    }
    /// Orders from a file while it grows. A wrong one is told and does not end the film.
    fn listen(&mut self, path: &str) {
        let (mut done, mut last) = (0, self.now());
        loop {
            let text = std::fs::read_to_string(path).unwrap_or_default();
            // The last line counts only once it has its end.
            let Some(next) = text.rfind('\n').and_then(|i| text[..i].lines().nth(done)) else {
                if self.now() - last > 300.0 { println!("nobody says anything: listening ends"); return }
                self.picture();
                continue;
            };
            done += 1;
            if next.trim() == "end" { return }
            for o in next.split(';') { if std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| self.order(o.trim()))).is_err() { println!("not done: {o}") } }
            println!("listened {done}");
            last = self.now();
        }
    }

    /// Whether the running blow is nearly over: a skill that is pressed earlier is forgotten.
    fn ready(&self) -> bool { self.now() > self.app.hand.free - 0.4 }
    fn rested(&self, key: char) -> bool {
        let v = &self.app.view;
        let Some(skill) = if key == 'R' { Some(0) } else { key.to_digit(10) }.and_then(|k| v.me.as_ref()?.bar.get(k as usize).copied().flatten()) else { return true };
        v.now.rests.iter().all(|r| r.0 != skill || r.1 < 0.1)
    }
    /// Seconds against the nearest with the button held. Presses keys in turn, each when it has rested, and rolls out of announced marks with `care`.
    fn fight(&mut self, s: f64, care: bool, keys: &[char]) {
        let (end, mut i, mut next, mut since, mut down) = (self.now() + s, 0, self.now() + 0.3, None, false);
        while self.now() < end && self.app.view.now.down.is_none() {
            let me = self.app.view.at;
            if let Some((mid, left)) = care.then(|| self.app.show.threat(me, &self.app.crowd, self.now())).flatten() {
                if self.now() - *since.get_or_insert(self.now()) > 0.2 {
                    let (dx, dy) = (me[0] - mid[0], me[1] - mid[1]);
                    let far = dx.hypot(dy);
                    let way = if far > 0.2 { [dx / far, dy / far] } else { [0.7, -0.7] };
                    self.hands.button(PointerButton::Primary, false);
                    down = false;
                    self.goal = Goal::Ground(me[0] + way[0] * 4.0, me[1] + way[1] * 4.0);
                    self.until(f64::from(left - 0.3).clamp(0.05, 0.3), |f| f.far() < 60.0);
                    self.key("Space");
                    self.wait(0.25);
                    since = None;
                    continue;
                }
            } else { since = None }
            let Some(id) = self.foe(16.0) else { self.hands.button(PointerButton::Primary, false); down = false; self.picture(); continue };
            self.goal = Goal::Thing(id);
            self.picture();
            // A second press makes the client forget the skill that waits.
            if self.far() < 60.0 && !down { self.hands.button(PointerButton::Primary, true); down = true }
            if self.now() > next && self.ready() && self.far() < 60.0 && i < keys.len() && (keys[i] == '-' || self.rested(keys[i])) {
                if keys[i] != '-' { self.skill(keys[i]) }
                (i, next) = (i + 1, self.now() + 0.9);
            }
        }
        self.hands.button(PointerButton::Primary, false);
        self.goal = Goal::Still;
    }

    /// The pointers of the skin at the size that the window gives them.
    fn cut_shapes(&mut self) -> Option<()> {
        let note: serde_json::Value = serde_json::from_slice(self.app.skin.get("ui/skin.json")?).ok()?;
        let mut d = image_webp::WebPDecoder::new(std::io::Cursor::new(self.app.skin.get("ui/skin.webp")?)).ok()?;
        let w = d.dimensions().0 as usize;
        let mut px = vec![0; d.output_buffer_size()?];
        d.read_image(&mut px).ok()?;
        for name in ["point", "attack", "talk", "take", "work", "gate", "wait"] {
            let i = note["names"][format!("cursor_{name}")].as_u64()? as usize;
            let f: [usize; 6] = std::array::from_fn(|k| note["frames"][i][k].as_u64().unwrap_or(0) as usize);
            let side = (36.0 * self.native).round() as usize;
            let step = f[2] as f32 / side as f32;
            let mut out = Vec::with_capacity(side * side * 4);
            for y in 0..side { for x in 0..side {
                let (mut sum, mut n) = ([0u32; 4], 0);
                for v in (y as f32 * step) as usize..(((y + 1) as f32 * step).ceil() as usize).min(f[3]) { for u in (x as f32 * step) as usize..(((x + 1) as f32 * step).ceil() as usize).min(f[2]) {
                    let p = &px[((f[1] + v) * w + f[0] + u) * 4..][..4];
                    for k in 0..3 { sum[k] += u32::from(p[k]) * u32::from(p[3]) }
                    (sum[3], n) = (sum[3] + u32::from(p[3]), n + 1);
                } }
                let a = sum[3].max(1);
                out.extend([(sum[0] / a) as u8, (sum[1] / a) as u8, (sum[2] / a) as u8, (sum[3] / n.max(1)) as u8]);
            } }
            self.shapes.push((name, Shape { side, hot: [(f[4] as f32 / step) as i32, (f[5] as f32 / step) as i32], px: out }));
        }
        Some(())
    }
    fn point(&self, px: &mut [u8]) {
        use ui::Cursor::*;
        let name = match self.cursor { Attack => "attack", Talk => "talk", Take => "take", Work | Raise => "work", Enter => "gate", Refuse => "wait", _ => "point" };
        let Some((_, s)) = self.shapes.iter().find(|s| s.0 == name) else { return };
        for y in 0..s.side { for x in 0..s.side {
            let (u, v) = (self.at[0] as i32 - s.hot[0] + x as i32, self.at[1] as i32 - s.hot[1] + y as i32);
            if u < 0 || v < 0 || u >= self.w as i32 || v >= self.h as i32 { continue }
            let (from, to) = (&s.px[(y * s.side + x) * 4..][..4], &mut px[(v as usize * self.w as usize + u as usize) * 4..][..3]);
            for k in 0..3 { to[k] = ((u32::from(from[k]) * u32::from(from[3]) + u32::from(to[k]) * (255 - u32::from(from[3]))) / 255) as u8 }
        } }
    }

    fn begin(&mut self, name: &str) {
        if self.shapes.is_empty() { self.cut_shapes(); }
        let out = if name.is_empty() { self.out.clone() } else { format!("{}_{name}", self.out) };
        let (to, frames) = sync_channel::<Vec<u8>>(16);
        let (size, file, rate) = (format!("{}x{}", self.w, self.h), format!("{out}.mov"), if self.h > 1500 { "200M" } else { "110M" });
        let end = std::thread::spawn(move || {
            let mut c = std::process::Command::new("ffmpeg").args(["-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", &size, "-r", "60", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=nv12,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv", "-c:v", "hevc_videotoolbox", "-b:v", rate, "-tag:v", "hvc1", &file]).stdin(std::process::Stdio::piped()).spawn().expect("ffmpeg");
            let mut pipe = c.stdin.take().expect("a pipe");
            for f in frames { pipe.write_all(&f).expect("ffmpeg takes it") }
            drop(pipe);
            assert!(c.wait().expect("ffmpeg ends").success());
        });
        println!("{out} begins at {} ms", SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |d| d.as_millis()));
        self.tape = Some(Tape { out, to, end, sound: vec![], from: self.now(), n: 0, behind: 0.0 });
    }
    fn end(&mut self) {
        let now = self.now();
        let Some(t) = self.tape.take() else { return };
        self.late += self.real() - now;
        println!("{} pictures, {:.1} s, at most {:.0} ms behind", t.n, f64::from(t.n) / RATE, t.behind * 1000.0);
        drop(t.to);
        t.end.join().expect("the film is written");
        std::fs::write(format!("{}.f32", t.out), t.sound.iter().flatten().flat_map(|s| s.to_le_bytes()).collect::<Vec<u8>>()).expect("the sound is written");
        println!("missing sounds: {:?}", self.app.sound.missing());
    }

    fn order(&mut self, line: &str) {
        let w: Vec<&str> = line.split_whitespace().collect();
        let n = |i: usize, usual: f32| w.get(i).and_then(|v| v.parse().ok()).unwrap_or(usual);
        let s = |i: usize| w.get(i).copied().unwrap_or("");
        let on = s(1) != "off";
        if self.tape.is_some() && !s(0).is_empty() { println!("{:5.2} s: {line}", self.time()) }
        match s(0) {
            "size" => { (self.w, self.h, self.native) = (n(1, 2560.0) as u32, n(2, 1440.0) as u32, n(3, 1.3333)); self.painter.resize(self.w, self.h) }
            "in" => {
                assert!(self.until(20.0, |f| f.app.net.ready()), "the server does not answer");
                let now = self.now();
                self.app.tell(Up::Login { name: s(1).into(), pass: w[2..].join(" ") }, now);
                assert!(self.until(20.0, |f| f.app.view.stage == ui::Stage::People), "not in: {:?}", self.app.view.refused);
            }
            "account" => {
                assert!(self.until(20.0, |f| f.app.net.ready()), "the server does not answer");
                self.wait(0.3);
                let (name, pass) = (s(1).to_string(), w[2..].join(" "));
                for up in [Up::Login { name: name.clone(), pass: pass.clone() }, Up::Register { name, pass }] {
                    let now = self.now();
                    self.app.tell(up, now);
                    if self.until(5.0, |f| f.app.view.stage == ui::Stage::People) { break }
                }
                assert!(self.app.view.stage == ui::Stage::People, "no account: {:?}", self.app.view.refused);
            }
            "enter" => { let now = self.now(); self.app.tell(Up::Enter { name: s(1).into() }, now); assert!(self.until(60.0, |f| f.app.view.stage == ui::Stage::Play), "never in: {:?}", self.app.view.refused) }
            "leave" => { let now = self.now(); self.app.tell(Up::Leave, now); assert!(self.until(20.0, |f| f.app.view.stage == ui::Stage::People), "still in the world") }
            "play" => if !self.until(f64::from(n(1, 30.0)), |f| f.app.view.stage == ui::Stage::Play) { println!("not in: {:?}", self.app.view.refused) },
            "ready" => { self.until(60.0, |f| (if f.app.view.stage == ui::Stage::Play { f.app.art.known() && f.app.art.left() == 0 } else { f.skinned() && f.app.front(&f.painter, f.now()) }) && f.app.ui.settled() && f.painter.loading() == 0); self.cut_shapes().expect("the pointers of the skin"); self.wait(1.0) }
            "hour" => self.hour = Some(n(1, 22.0)).filter(|h| *h >= 0.0),
            "before" => {
                let left = |f: &Film| ((4.0 * 3600.0 + 600.0 - f64::from(f.told.1)) / 86400.0 * f64::from(rules::numbers::DAY) - (f.now() - f.told.0)).rem_euclid(f64::from(rules::numbers::DAY));
                let s = f64::from(n(1, 5.0));
                if !self.until(600.0, |f| left(f) <= s) { println!("04:10 is {:.0} s away", left(self)) }
            }
            "eleven" => if !self.until(f64::from(n(1, 60.0)), |f| f.app.view.silence(f.now()).is_some()) { println!("04:10 did not come") },
            "zoom" => self.app.zoom_to(n(1, 1.0)),
            "music" => self.app.view.settings.music = n(1, 0.6),
            "sound" => self.app.view.settings.sound = n(1, 0.8),
            "ambience" => self.app.view.settings.ambience = n(1, 0.8),
            "hud" => self.hud = on,
            "pointer" => self.pointer = on,
            "hints" => self.app.view.settings.hints = on,
            "minimap" => self.app.view.settings.minimap = on,
            "interface" => self.app.view.settings.scale = n(1, 1.0),
            "lens" => { let now = self.now(); self.lens = Lens { from: self.lens.at(now), to: [n(1, 0.0), n(2, 0.0), n(3, 1.0)], since: now, lasts: f64::from(n(4, 0.0)) } }
            "wait" => self.wait(f64::from(n(1, 1.0))),
            "film" => self.begin(s(1)),
            "still" => {
                self.picture();
                let p = self.painter.read();
                let mut e = png::Encoder::new(std::io::BufWriter::new(std::fs::File::create(format!("{}_{}.png", self.out, s(1))).expect("a file")), p.w, p.h);
                e.set_color(png::ColorType::Rgba);
                e.set_depth(png::BitDepth::Eight);
                e.write_header().and_then(|mut w| w.write_image_data(&p.px)).expect("a picture");
            }
            "cut" => self.end(),
            "go" => self.go(n(1, 0.0), n(2, 0.0), f64::from(n(3, 12.0))),
            "walk" => {
                let (x, y, end) = (n(1, 0.0), n(2, 0.0), self.now() + f64::from(n(3, 20.0)));
                let far = |f: &Film| (f.app.view.at[0] - x).hypot(f.app.view.at[1] - y);
                while self.now() < end && far(self) > 0.7 { self.app.hand.go([x, y]); self.until(0.5, |f| far(f) < 0.7); }
                if far(self) > 0.7 { println!("not at {x} {y} but at {:?}", self.app.view.at) }
            }
            "slay" => self.slay(n(1, 1.0) as usize, f64::from(n(2, 15.0)), &if s(3).is_empty() { "R21423" } else { s(3) }.chars().collect::<Vec<_>>()),
            "fight" => { let care = s(2) == "care"; self.fight(f64::from(n(1, 6.0)), care, &w[(2 + usize::from(care)).min(w.len())..].concat().chars().collect::<Vec<_>>()) }
            "use" => {
                self.goal = if w.len() > 3 { Goal::Ground(n(2, 0.0), n(3, 0.0)) } else { Goal::Foe };
                self.until(0.8, |f| f.far() < 12.0);
                for c in s(1).chars() { self.skill(c) }
                self.goal = Goal::Still;
            }
            "prey" => self.prey = s(1).into(),
            "aim" => self.goal = Goal::Foe,
            "cast" => for c in s(1).chars() { self.until(1.5, Film::ready); self.skill(c); self.wait(f64::from(n(2, 0.95))) },
            "take" => self.take(n(1, 1.0) as usize),
            "roll" => { self.reach(Goal::Ground(n(1, 0.0), n(2, 0.0))); self.key("Space"); self.goal = Goal::Still }
            "key" => self.key(s(1)),
            "hold" => self.hold(s(1), f64::from(n(2, 1.0))),
            // About nine letters a second, never quite even.
            "type" => for (i, c) in line.trim_start().strip_prefix("type ").unwrap_or("").chars().enumerate() { self.hands.text(&c.to_string()); self.wait(0.08 + 0.07 * f64::from((i as f32 * 2.3 + c as u32 as f32).sin().abs())) },
            "on" | "see" => match self.nearest(s(1), s(2)) { Some(id) => { self.reach(Goal::Thing(id)); if s(0) == "on" { self.click(); self.goal = Goal::Still } } None => println!("nothing of {} {} here", s(1), s(2)) },
            "right" => if self.part(s(1)) { self.press(PointerButton::Secondary); self.goal = Goal::Still },
            "drag" => if self.part(s(1)) {
                self.hands.button(PointerButton::Primary, true);
                self.wait(0.15);
                self.part(s(2));
                self.wait(0.1);
                self.hands.button(PointerButton::Primary, false);
                self.picture();
                self.goal = Goal::Still;
            }
            "wheel" => for _ in 0..n(1, 1.0).abs() as u32 { self.hands.wheel(MouseWheelUnit::Line, vec2(0.0, n(1, 1.0).signum())); self.wait(0.09) },
            "listen" => self.listen(s(1)),
            "tap" => if self.part(s(1)) { self.click(); self.goal = Goal::Still },
            "over" => { self.part(s(1)); self.goal = Goal::Still }
            "rest" => { self.reach(Goal::Pixel(n(1, 0.5) * self.w as f32, n(2, 0.5) * self.h as f32)); self.goal = Goal::Still }
            "parts" => println!("{:?}", self.app.ui.hot().iter().map(|h| h.0.as_str()).collect::<Vec<_>>()),
            "say" => {
                let v = &self.app.view;
                println!("{:5.1} s: at {:.1} {:.1}, life {:.0}, charge {:.0}", self.time(), v.at[0], v.at[1], v.now.life, v.now.charge);
                let mut near: Vec<_> = v.things.iter().filter(|t| t.id != v.id).map(|t| ((t.at[0] - v.at[0]).hypot(t.at[1] - v.at[1]), kind(&t.what), t.at)).collect();
                near.sort_by(|a, b| a.0.total_cmp(&b.0));
                for (far, (k, name), at) in near.into_iter().take(14) { println!("    {k} {name} at {:.0} {:.0}, {far:.0} m", at[0], at[1]) }
            }
            "" => {}
            other => panic!("no order {other}"),
        }
    }
}

fn main() {
    let mut args = std::env::args().skip(1);
    let (host, out) = (args.next().expect("an address"), args.next().expect("a name for the film"));
    let orders: Vec<String> = args.flat_map(|a| a.split(';').map(str::to_string).collect::<Vec<_>>()).collect();
    let instance = wgpu::Instance::new(wgpu::InstanceDescriptor::new_without_display_handle());
    let mut painter = pollster::block_on(Painter::new(&instance, None, 2560, 1440)).expect("a GPU");
    painter.quality = Quality { auto: false, ..Quality::default() };
    let mut f = Film { app: App::new(&host, false), painter, hands: Hands::default(), w: 2560, h: 1440, native: 1.3333, start: Instant::now(), hour: None, at: [1280.0, 900.0], goal: Goal::Still, tape: None, late: 0.0, slow: std::env::var("SLOW").ok().and_then(|s| s.parse().ok()).unwrap_or(1.0), shapes: vec![], cursor: ui::Cursor::default(), out, hud: true, pointer: true, lens: Lens { from: [0.0, 0.0, 1.0], to: [0.0, 0.0, 1.0], since: 0.0, lasts: 0.0 }, told: (0.0, 0.0), prey: String::new() };
    f.app.sound = ermo::ears::Ears::studio(48_000.0);
    f.app.sound.scene(sound::Mood { map: "title", ..Default::default() });
    for o in &orders { f.order(o.trim()) }
}

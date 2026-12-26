//! Shows one creature in the real client by made words of a server, without a window: walking, each skill, hurt, dying.
//! Needs a server only for its files: `cargo run -p ermo-client --example beasts -- 127.0.0.1:4391 "map cinder 142 140; beast foreman 142 134 2; do foreman_sweep; film sweep 8 0.25"`.
//!
//! | Order | What it does |
//! | --- | --- |
//! | `size W H`, `zoom Z`, `hour H` | The picture, how near, and the time of day |
//! | `map NAME X Y [CLASS] [BODY]` | Enters a map and stands there |
//! | `beast KIND X Y FACE` | Puts the creature there. `clear` takes it away |
//! | `person CLASS BODY X Y FACE` | The same with a player, who does everything that follows |
//! | `turn FACE`, `walk METRES`, `run METRES` | Turns it, sends it straight on at its own pace |
//! | `do SKILL [X Y]` | Begins a skill at a place, or at the player. All that the skill does is shown, nobody is hurt |
//! | `hit`, `die`, `rise` | |
//! | `wait S` | Goes on |
//! | `film NAME N EVERY [W H SHRINK]` | N pictures side by side, EVERY seconds apart, cut around where the creature stands now |
//! | `shot NAME` | The whole picture |
//!
//! Its clock counts pictures and not time, so a film is the same on a busy machine.

use ermo::app::App;
use ermo::input::Hands;
use paint::{Painter, wgpu};
use rules::content::{Act, Aim, ClassId, MapId, MonsterId, SkillId};
use rules::wire::{Doing, Down, Frame, Intro, News, Now, Seen};
use std::time::Duration;

const BEAT: f64 = 1.0 / 60.0;
const WHO: u32 = 900;

struct Beast { kind: MonsterId, who: Option<(ClassId, u8)>, x: f32, y: f32, face: u8, doing: Doing, new: bool, life: u8, ends: f64, go: f32, pace: f32, deed: Option<Deed> }
struct Deed { skill: SkillId, aim: [f32; 2], lands: f64, landed: bool, slide: f32, speed: f32 }

struct Show { app: App, painter: Painter, hands: Hands, w: u32, h: u32, now: f64, tick: u32, hour: f32, me: [f32; 2], beast: Option<Beast>, shots: u32, later: Vec<(f64, News)>, gone: Vec<u32>, out: std::path::PathBuf }

fn way(face: u8) -> (f32, f32) { let a = f32::from(face) * std::f32::consts::FRAC_PI_4; (a.cos(), a.sin()) }
fn eighth(dx: f32, dy: f32) -> u8 { (dy.atan2(dx) / std::f32::consts::FRAC_PI_4).round().rem_euclid(8.0) as u8 }

impl Show {
    fn picture(&mut self) {
        self.now += BEAT;
        if self.beast.is_some() || !self.gone.is_empty() { if self.now >= f64::from(self.tick) * 0.05 { self.word() } }
        self.app.view.clock = ui::Dated { at: self.now, what: self.hour * 3600.0 };
        let raw = self.hands.take(self.w, self.h, 1.0, self.app.ctx.zoom_factor());
        self.app.picture(&mut self.painter, raw, self.now);
        self.painter.wait();
    }
    fn wait(&mut self, s: f64) { let end = self.now + s; while self.now < end { self.picture() } }
    fn hear(&mut self, down: Down) { let now = self.now; self.app.hear(down, now) }

    /// One word of the server: where the creature is and what it does.
    fn word(&mut self) {
        self.tick = (self.now / 0.05) as u32 + 1;
        let now = self.now;
        let mut news: Vec<News> = vec![];
        let (due, wait): (Vec<_>, Vec<_>) = std::mem::take(&mut self.later).into_iter().partition(|l| l.0 <= now);
        self.later = wait;
        news.extend(due.into_iter().map(|l| l.1));
        let mut seen = vec![];
        if let Some(b) = &mut self.beast {
            let (dx, dy) = way(b.face);
            if b.go > 0.0 { let step = (b.pace * 0.05).min(b.go); b.go -= step; b.x += dx * step; b.y += dy * step; if b.go <= 0.0 { b.doing = Doing::Stand } }
            if let Some(d) = &mut b.deed {
                if !d.landed && now >= d.lands {
                    d.landed = true;
                    news.push(News::Lands { who: WHO, skill: d.skill, x: d.aim[0], y: d.aim[1] });
                    let (ax, ay) = (d.aim[0] - b.x, d.aim[1] - b.y);
                    let a = ay.atan2(ax);
                    for act in &d.skill.get().acts { match act {
                        Act::Dash { distance, speed, .. } => { d.slide = if d.skill.get().aim == Aim::Point { distance.abs().min(ax.hypot(ay)) } else { distance.abs() }; d.speed = speed.abs() * distance.signum() }
                        Act::Beam { length, seconds, sweep, .. } => { let from = a - sweep.to_radians() / 2.0; news.push(News::Beam { who: WHO, skill: d.skill, dx: from.cos(), dy: from.sin(), length: *length, seconds: *seconds, sweep: *sweep }) }
                        Act::Shoot { speed, range, count, spread, .. } => { let n = f32::from(*count.max(&1)); for i in 0..*count.max(&1) { let t = a + if *spread >= 360.0 { std::f32::consts::TAU * f32::from(i) / n } else if n > 1.0 { (f32::from(i) / (n - 1.0) - 0.5) * spread.to_radians() } else { 0.0 }; let r = b.kind.get().radius; self.shots += 1; let (x, y) = (b.x + t.cos() * r, b.y + t.sin() * r); news.push(News::Shot { id: self.shots, who: WHO, skill: d.skill, x, y, dx: t.cos(), dy: t.sin(), speed: *speed, range: *range }); self.later.push((now + f64::from(range / speed), News::ShotEnds { id: self.shots, x: x + t.cos() * range, y: y + t.sin() * range, hit: false })) } }
                        Act::Field { radius, seconds, .. } => { self.shots += 1; news.push(News::Field { id: self.shots, skill: d.skill, x: d.aim[0], y: d.aim[1], radius: *radius, seconds: *seconds }); self.later.push((now + f64::from(*seconds), News::FieldEnds { id: self.shots })) }
                        Act::Blast { delay, .. } if *delay > 0.0 => news.push(News::Warns { who: WHO, skill: d.skill, x: d.aim[0], y: d.aim[1], seconds: *delay }),
                        _ => {}
                    } }
                }
                if d.slide > 0.0 { let step = (d.speed.abs() * 0.05).min(d.slide); d.slide -= step; b.x += dx * step * d.speed.signum(); b.y += dy * step * d.speed.signum() }
                if now >= b.ends { b.deed = None; b.doing = Doing::Stand }
            }
            let intro = b.new.then(|| Box::new(match b.who {
                Some((class, body)) => Intro::Player { name: String::new(), class, body, level: 5, crew: false, agent: false, of: None },
                None => Intro::Monster { kind: b.kind, level: b.kind.get().level[0], named: None, boss: !b.kind.get().phases.is_empty() },
            }));
            b.new = false;
            seen.push(Seen { id: WHO, x: b.x, y: b.y, face: b.face, doing: b.doing, life: b.life, effects: 0, intro });
        }
        let (tick, gone) = (self.tick, std::mem::take(&mut self.gone));
        let me = Now { x: self.me[0], y: self.me[1], life: 100.0, charge: 60.0, ..Now::default() };
        self.hear(Down::Frame(Frame { tick, ack: 0, me, seen, gone }));
        if !news.is_empty() { self.hear(Down::News(news)) }
    }

    fn enter(&mut self, map: &str, at: [f32; 2], class: &str, body: u8) {
        let map = MapId::find(map).unwrap_or_else(|| panic!("no map {map}"));
        let class = ClassId::find(class).unwrap_or_else(|| panic!("no class {class}"));
        self.me = at;
        self.hear(Down::Enter { map, me: 1, at, clock: self.hour * 3600.0 });
        self.hear(Down::Me(Box::new(rules::Character::new("Visitor".into(), class, body, map, at))));
        self.painter.resize(480, 270);
        let from = std::time::Instant::now();
        for _ in 0..12_000 { self.small(); if self.app.view.stage == ui::Stage::Play { break } std::thread::sleep(Duration::from_millis(8)) }
        assert!(self.app.view.stage == ui::Stage::Play, "never in: {}", self.app.view.loading.what);
        println!("in after {:.0} s", from.elapsed().as_secs_f32());
        self.tick = (self.now / 0.05) as u32 + 1;
        self.word();
        self.ready();
    }
    fn small(&mut self) { let full = (self.w, self.h); (self.w, self.h) = (480, 270); self.picture(); (self.w, self.h) = full }
    /// Until every picture is there, drawn small meanwhile. What is still far off after a minute is not awaited.
    fn ready(&mut self) {
        self.painter.resize(480, 270);
        let from = std::time::Instant::now();
        while from.elapsed().as_secs() < 60 { self.small(); if self.app.art.left() == 0 && self.app.ui.settled() && self.painter.loading() == 0 { break } std::thread::sleep(Duration::from_millis(8)) }
        println!("ready after {:.0} s, {} files left", from.elapsed().as_secs_f32(), self.app.art.left());
        self.painter.resize(self.w, self.h);
        self.wait(0.6);
    }

    fn begin(&mut self, name: &str, aim: Option<[f32; 2]>) {
        let skill = SkillId::find(name).unwrap_or_else(|| panic!("no skill {name}"));
        let me = self.me;
        let now = self.now;
        let Some(b) = &mut self.beast else { return };
        let k = skill.get();
        let to = aim.unwrap_or(me);
        if (to[0] - b.x).hypot(to[1] - b.y) > 0.1 { b.face = eighth(to[0] - b.x, to[1] - b.y) }
        let aim = if k.aim == Aim::Own { [b.x, b.y] } else { to };
        let long = k.acts.iter().map(|a| match a { Act::Dash { distance, speed, .. } => (distance / speed).abs(), Act::Beam { seconds, .. } => *seconds, _ => 0.0 }).fold(0.0, f32::max);
        b.ends = now + f64::from(k.windup + long + k.recover);
        b.deed = Some(Deed { skill, aim, lands: now + f64::from(k.windup), landed: false, slide: 0.0, speed: 0.0 });
        (b.doing, b.go) = (Doing::Act { skill, seconds: k.windup }, 0.0);
        self.word();
        self.hear(Down::News(vec![News::Warns { who: WHO, skill, x: aim[0], y: aim[1], seconds: k.windup }]));
        println!("{name}: lands after {:.2} s, ends after {:.2} s", k.windup, k.windup + long + k.recover);
    }

    fn write(&self, name: &str, w: u32, h: u32, px: &[u8]) {
        let file = std::fs::File::create(self.out.join(format!("{name}.png"))).expect("a file");
        let mut e = png::Encoder::new(std::io::BufWriter::new(file), w, h);
        e.set_color(png::ColorType::Rgba);
        e.set_depth(png::BitDepth::Eight);
        e.write_header().and_then(|mut e| e.write_image_data(px)).expect("a picture");
        println!("{name}.png {w}x{h}");
    }
    fn film(&mut self, name: &str, n: u32, every: f64, (w, h, by): (u32, u32, u32)) {
        let at = self.beast.as_ref().map_or(self.me, |b| [b.x, b.y]);
        let (cx, cy) = self.painter.view(&self.app.scene.camera).to_screen(at[0], at[1], 0.0);
        let (x0, y0) = (cx as i32 - (w * by) as i32 / 2, cy as i32 - (h * by) as i32 * 7 / 10);
        let mut out = vec![0u8; (w * n * h * 4) as usize];
        for i in 0..n {
            if i > 0 { self.wait(every) } else { self.picture() }
            let p = self.painter.read();
            for y in 0..h { for x in 0..w {
                let mut sum = [0u32; 3];
                for (a, b) in (0..by).flat_map(|a| (0..by).map(move |b| (a, b))) {
                    let (u, v) = (x0 + (x * by + a) as i32, y0 + (y * by + b) as i32);
                    if u >= 0 && v >= 0 && (u as u32) < p.w && (v as u32) < p.h { let k = (v as u32 * p.w + u as u32) as usize * 4; for c in 0..3 { sum[c] += u32::from(p.px[k + c]) } }
                }
                let k = ((y * n * w + i * w + x) * 4) as usize;
                for c in 0..3 { out[k + c] = (sum[c] / (by * by)) as u8 }
                out[k + 3] = 255;
                if x == 0 { out[k..k + 3].copy_from_slice(&[90, 90, 90]) }
            } }
        }
        self.write(name, w * n, h, &out);
    }

    fn put(&mut self, kind: MonsterId, who: Option<(ClassId, u8)>, at: [f32; 2], face: u8) {
        if self.beast.take().is_some() { self.gone.push(WHO); self.word(); self.wait(1.5) }
        self.beast = Some(Beast { kind, who, x: at[0], y: at[1], face, doing: Doing::Stand, new: true, life: 255, ends: 0.0, go: 0.0, pace: 0.0, deed: None });
        self.word();
        self.ready();
    }

    fn order(&mut self, line: &str) {
        let w: Vec<&str> = line.split_whitespace().collect();
        let n = |i: usize, usual: f32| w.get(i).and_then(|v| v.parse().ok()).unwrap_or(usual);
        let s = |i: usize| w.get(i).copied().unwrap_or("");
        match s(0) {
            "" => {}
            "size" => { (self.w, self.h) = (n(1, 1600.0) as u32, n(2, 900.0) as u32); self.painter.resize(self.w, self.h) }
            "zoom" => self.app.zoom_to(n(1, 1.0)),
            "hour" => self.hour = n(1, 23.0),
            "map" => self.enter(s(1), [n(2, 10.0), n(3, 10.0)], if s(4).is_empty() { "warden" } else { s(4) }, n(5, 0.0) as u8),
            "beast" => self.put(MonsterId::find(s(1)).unwrap_or_else(|| panic!("no creature {}", s(1))), None, [n(2, self.me[0]), n(3, self.me[1] - 4.0)], n(4, 2.0) as u8),
            "person" => self.put(MonsterId::all().next().expect("a creature"), Some((ClassId::find(s(1)).unwrap_or_else(|| panic!("no class {}", s(1))), n(2, 0.0) as u8)), [n(3, self.me[0]), n(4, self.me[1] - 4.0)], n(5, 2.0) as u8),
            "clear" => { self.beast = None; self.gone.push(WHO); self.word(); self.wait(1.5) }
            "wait" => self.wait(f64::from(n(1, 1.0))),
            "shot" => { self.picture(); let p = self.painter.read(); self.write(s(1), p.w, p.h, &p.px) }
            "film" => self.film(s(1), n(2, 6.0) as u32, f64::from(n(3, 0.2)), (n(4, 480.0) as u32, n(5, 480.0) as u32, (n(6, 1.0) as u32).max(1))),
            "do" => self.begin(s(1), (w.len() > 3).then(|| [n(2, 0.0), n(3, 0.0)])),
            "turn" | "walk" | "run" | "hit" | "die" | "rise" => {
                let Some(b) = &mut self.beast else { return };
                match s(0) {
                    "turn" => b.face = n(1, 0.0) as u8 & 7,
                    "die" => (b.doing, b.life, b.deed) = (Doing::Dead, 0, None),
                    "rise" => (b.doing, b.life) = (Doing::Stand, 255),
                    "hit" => {}
                    how => { let run = how == "run"; (b.go, b.pace, b.doing) = (n(1, 4.0), match b.who { Some(_) => if run { 4.6 } else { 1.5 }, None => b.kind.get().speed[usize::from(run)] }, if run { Doing::Run } else { Doing::Walk }) }
                }
                self.word();
                if s(0) == "hit" { self.hear(Down::News(vec![News::Hit { who: WHO, by: Some(1), amount: 12, kind: rules::content::DamageKind::Blunt, crit: false, stopped: false }])) }
                if s(0) == "die" { self.hear(Down::News(vec![News::Dies { who: WHO }])) }
            }
            other => panic!("nobody knows the order {other}"),
        }
    }
}

fn main() {
    let mut args = std::env::args().skip(1);
    let host = args.next().unwrap_or_else(|| "127.0.0.1:4391".into());
    let orders: Vec<String> = args.flat_map(|a| a.split(';').map(str::to_string).collect::<Vec<_>>()).collect();
    let out = std::env::var("OUT").map_or_else(|_| std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../.build/look/beasts"), Into::into);
    std::fs::create_dir_all(&out).expect("a folder for pictures");
    let instance = wgpu::Instance::new(wgpu::InstanceDescriptor::new_without_display_handle());
    let painter = pollster::block_on(Painter::new(&instance, None, 1600, 900)).expect("a GPU");
    let mut v = Show { app: App::new(&host, false), painter, hands: Hands::default(), w: 1600, h: 900, now: 0.0, tick: 0, hour: 23.0, me: [0.0; 2], beast: None, shots: 5000, later: vec![], gone: vec![], out };
    v.app.sound = ermo::ears::Ears::studio(48_000.0);
    for _ in 0..600 { v.picture(); if v.app.art.known() { break } std::thread::sleep(Duration::from_millis(16)) }
    assert!(v.app.art.known(), "no list of files from {host}");
    for o in &orders { v.order(o.trim()) }
}

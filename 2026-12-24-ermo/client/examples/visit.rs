//! Plays without a window and keeps pictures: `cargo run -p ermo-client --example visit -- 127.0.0.1:4391 "size 1600 900; join; shot one"`.
//!
//! | Order | What it does |
//! | --- | --- |
//! | `size W H [native]` | Size of the picture, and pixels for each point |
//! | `join [name] [class] [body]` | Opens an account of its own, makes a character and enters |
//! | `look MAP X Y` | Shows a map without playing |
//! | `wait S`, `ready` | Goes on for some seconds, or until the page and its pictures are there |
//! | `at X Y`, `on KIND [NAME]` | Puts the pointer on a pixel, or on the nearest of a kind |
//! | `ground X Y` | Puts the pointer on a place of the map |
//! | `click`, `right`, `press`, `release` | Buttons |
//! | `key NAME [S]`, `type WORDS` | Keys |
//! | `walk X Y` | Clicks its way to a place |
//! | `fight S` | Goes for the nearest foe, again and again |
//! | `hour H`, `zoom Z`, `eleven` | Sets things that are in the way of looking |
//! | `finest` | Gives up no detail when pictures take long |
//! | `far MS [WAVER_MS] [LOSS_%]` | A server that is far away: milliseconds for each way |
//! | `keys S` | Walks, strikes, casts and rolls by keys for some seconds, and prints what the server had to correct |
//! | `answer` | Prints how many pictures pass between a press and the first change that one sees |
//! | `small rat\|crow NAME` | Waits for one of these animals and takes its picture |
//! | `shot NAME` | Writes `.build/look/NAME.png` |
//! | `say` | Prints where one is and what is near |

use ermo::app::App;
use ermo::input::{Hands, named};
use paint::{Painter, wgpu};
use rules::content::{ClassId, Goal, MapId, SkillId};
use rules::wire::{Doing, Down, Frame, Intro, Now, Seen, Up};
use std::time::{Duration, Instant};
use ui::egui::{PointerButton, TouchPhase};

struct Visit { app: App, painter: Painter, hands: Hands, w: u32, h: u32, native: f32, start: Instant, slow: Vec<f32>, brain: Vec<f32>, heard: (f64, f64, f32, usize), hour: Option<f32>, still: bool, out: std::path::PathBuf, fights: u32, /** Leaves the marks on the ground a quarter of a second after seeing them. */ careful: bool }

impl Visit {
    fn now(&self) -> f64 { self.start.elapsed().as_secs_f64() }
    fn picture(&mut self) {
        let from = Instant::now();
        let now = self.now();
        if let Some(h) = self.hour { self.app.view.clock = ui::Dated { at: now, what: h * 3600.0 } }
        if self.still && self.app.view.stage == ui::Stage::Play { self.still = false; self.people(now) }
        let raw = self.hands.take(self.w, self.h, self.native, self.app.ctx.zoom_factor());
        self.app.picture(&mut self.painter, raw, now);
        self.brain.push(from.elapsed().as_secs_f32() * 1000.0);
        self.painter.wait();
        let took = from.elapsed();
        self.hear();
        self.slow.push(took.as_secs_f32() * 1000.0);
        if self.brain.len() > 9_000 { self.brain.clear() }
        std::thread::sleep(Duration::from_millis(16).saturating_sub(took));
    }
    /// Lets the mixer go on for as long as the picture took.
    fn hear(&mut self) {
        let mut out = vec![[0.0f32; 2]; ((self.now() - self.heard.0).min(0.5) * 48_000.0) as usize];
        self.heard.0 = self.now();
        self.app.sound.render(&mut out);
        for s in &out { self.heard.1 += f64::from(s[0] * s[0] + s[1] * s[1]) / 2.0; self.heard.2 = self.heard.2.max(s[0].abs()).max(s[1].abs()) }
        self.heard.3 += out.len();
    }
    /// What was asked of the mixer since the last time, how loud it was, and what is missing.
    fn sounds(&mut self, what: &str) {
        let (_, sum, top, n) = self.heard;
        println!("sounds of {what}: {:.1} dB on average, {:.1} dB at the top, over {:.0} s", 10.0 * (sum / n.max(1) as f64).max(1e-9).log10(), 20.0 * top.max(1e-6).log10(), n as f32 / 48_000.0);
        println!("  {}", self.app.sound.asked.iter().flatten().map(|(n, k)| format!("{n} {k}")).collect::<Vec<_>>().join(", "));
        let [unknown, absent] = self.app.sound.missing();
        println!("  unknown: {unknown:?}\n  known, but no file came: {absent:?}\n  files that wait: {}", self.app.sound.waits());
        self.heard = (self.now(), 0.0, 0.0, 0);
        if let Some(a) = &mut self.app.sound.asked { a.clear() }
    }
    fn wait(&mut self, s: f64) { let end = self.now() + s; while self.now() < end { self.picture() } }
    fn until(&mut self, s: f64, f: impl Fn(&App) -> bool) -> bool { let end = self.now() + s; while self.now() < end { self.picture(); if f(&self.app) { return true } } false }
    fn ready(&mut self) {
        let end = self.now() + 60.0;
        while self.now() < end { self.picture(); if self.app.view.stage != ui::Stage::Loading && self.app.art.known() && self.app.art.left() == 0 && self.app.ui.settled() && self.painter.loading() == 0 { break } }
        self.wait(0.8);
    }
    fn shot(&mut self, name: &str) {
        self.picture();
        let p = self.painter.read();
        let file = std::fs::File::create(self.out.join(format!("{name}.png"))).expect("a file");
        let mut e = png::Encoder::new(std::io::BufWriter::new(file), p.w, p.h);
        e.set_color(png::ColorType::Rgba);
        e.set_depth(png::BitDepth::Eight);
        e.write_header().and_then(|mut w| w.write_image_data(&p.px)).expect("a picture");
        self.slow.sort_by(f32::total_cmp);
        let at = |k: f32| self.slow.get((self.slow.len() as f32 * k) as usize).copied().unwrap_or(0.0);
        println!("{name}: {:.1} ms usual, {:.1} ms at worst of a hundred, {} sprites, {} lamps, {} emitters", at(0.5), at(0.99), self.app.scene.sprites.len(), self.app.scene.lamps.len(), self.app.scene.emitters.len());
        self.slow.clear();
    }
    fn button(&mut self, b: PointerButton, s: f64) { self.hands.button(b, true); self.wait(s); self.hands.button(b, false); self.picture() }
    fn ground(&mut self, x: f32, y: f32) { let v = self.painter.view(&self.app.scene.camera); let (px, py) = v.to_screen(x, y, 0.0); self.hands.to(px.clamp(4.0, self.w as f32 - 4.0), py.clamp(4.0, self.h as f32 - 4.0)) }
    fn nearest(&self, kind: &str, name: &str) -> Option<([f32; 2], f32)> {
        let v = &self.app.view;
        v.things.iter().filter(|t| t.id != v.id && !t.fallen).filter(|t| {
            let (k, n) = kind_of(&t.what);
            (k == kind || kind == "foe" && self.app.crowd.get(t.id).is_some_and(ermo::crowd::Body::foe)) && (name.is_empty() || n.contains(name))
        }).map(|t| ([(t.head[0] + t.foot[0]) / 2.0, (t.head[1] + t.foot[1]) / 2.0], (t.at[0] - v.at[0]).hypot(t.at[1] - v.at[1]))).min_by(|a, b| a.1.total_cmp(&b.1))
    }
    fn walk(&mut self, x: f32, y: f32) -> bool {
        let end = self.now() + 60.0;
        while self.now() < end {
            let at = self.app.view.at;
            if (at[0] - x).hypot(at[1] - y) < 0.7 { return true }
            self.app.hand.go([x, y]);
            self.wait(0.5);
        }
        false
    }
    fn join(&mut self, name: &str, class: &str, body: u8) {
        let secret = format!("{:x}", std::process::id() as u128 * 7_919 + std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_micros());
        assert!(self.until(20.0, |a| a.net.ready()), "the server does not answer");
        let tell = |v: &mut Visit, up| { let now = v.now(); v.app.tell(up, now) };
        // The home of an earlier play may know an account.
        if self.until(if self.app.keep { 1.5 } else { 0.3 }, |a| a.view.stage == ui::Stage::People) && let Some(p) = self.app.view.people.first().map(|p| p.name.clone()) {
            println!("goes on with {p}");
            tell(self, Up::Enter { name: p });
            assert!(self.until(20.0, |a| a.view.stage == ui::Stage::Play), "never in: {:?}", self.app.view.refused);
            return;
        }
        tell(self, Up::Register { name: format!("v{}", &secret[secret.len() - 9..]), pass: secret.clone() });
        assert!(self.until(20.0, |a| a.view.stage == ui::Stage::People), "no account: {:?}", self.app.view.refused);
        let class = ClassId::find(class).unwrap_or_else(|| panic!("no class {class}"));
        tell(self, Up::Make { name: name.into(), class, body });
        self.until(8.0, |a| !a.view.people.is_empty());
        tell(self, Up::Enter { name: name.into() });
        assert!(self.until(20.0, |a| a.view.stage == ui::Stage::Play), "never in: {:?} {:?} {}", self.app.view.refused, self.app.view.link, self.app.view.loading.what);
    }
    fn look(&mut self, map: &str, x: f32, y: f32) {
        let map = MapId::find(map).unwrap_or_else(|| panic!("no map {map}"));
        let now = self.now();
        let me = rules::Character::new("Visitor".into(), ClassId::all().next().unwrap(), 0, map, [x, y]);
        self.app.hear(Down::Enter { map, me: 1, at: [x, y], clock: 72_000.0 }, now);
        self.app.hear(Down::Me(Box::new(me)), now);
        self.still = true;
        self.until(90.0, |a| a.view.stage == ui::Stage::Play);
    }
    /// Everyone of a map stands where the map puts them.
    fn people(&mut self, now: f64) {
        let Some(map) = self.app.view.map.clone() else { return };
        let [x, y] = self.app.feet.at;
        let mut all: Vec<(f32, f32, u8, Intro)> = vec![];
        all.extend(map.npcs.iter().map(|(npc, x, y, f)| (*x, *y, *f, Intro::Npc { npc: *npc })));
        all.extend(map.nodes.iter().map(|(node, x, y)| (*x, *y, 0, Intro::Node { node: *node, look: 0, left: 3 })));
        all.extend(map.stations.iter().map(|(station, x, y)| (*x, *y, 0, Intro::Station { station: *station })));
        for (i, s) in map.spawns.iter().enumerate() { for k in 0..s.count.min(3) {
            let part = |n: u32| rules::chance::chance(i as i32, i32::from(k), n);
            let at = [s.area[0] + s.area[2] * part(1), s.area[1] + s.area[3] * part(2)];
            if map.walkable(at[0], at[1]) { all.push((at[0], at[1], (part(3) * 8.0) as u8, Intro::Monster { kind: s.monster, level: 1, named: None, boss: !s.monster.get().phases.is_empty() })) }
        } }
        let seen = all.into_iter().enumerate().map(|(i, (x, y, face, what))| Seen { id: 100 + i as u32, x, y, face, doing: Doing::Stand, life: 255, effects: 0, intro: Some(Box::new(what)) }).collect();
        self.app.hear(Down::Frame(Frame { tick: 1, ack: 0, me: Now { x, y, life: 100.0, charge: 60.0, ..Now::default() }, seen, gone: vec![] }), now);
    }

    /// Milliseconds of a picture on the processor and on the graphics chip.
    fn measure(&mut self, seconds: f64) {
        self.painter.measure();
        self.brain.clear();
        let (end, mut chip, mut parts) = (self.now() + seconds, vec![], std::collections::BTreeMap::<&str, f32>::new());
        while self.now() < end { self.picture(); let t = self.painter.times(); chip.push(t.iter().map(|t| t.1).sum::<f32>()); for (n, ms) in t { *parts.entry(n).or_default() += ms } }
        let n = chip.len().max(1) as f32;
        let at = |v: &mut Vec<f32>, k: f32| { v.sort_by(f32::total_cmp); v.get((v.len() as f32 * k) as usize).copied().unwrap_or(0.0) };
        let mut brain = std::mem::take(&mut self.brain);
        println!("{}x{}: processor {:.1} ms usual, {:.1} at worst of twenty; chip {:.1} ms usual, {:.1} at worst of twenty; {n} pictures", self.w, self.h, at(&mut brain, 0.5), at(&mut brain, 0.95), at(&mut chip, 0.5), at(&mut chip, 0.95));
        println!("  chip: {}", parts.iter().map(|(p, ms)| format!("{p} {:.2}", ms / n)).collect::<Vec<_>>().join(", "));
    }
    fn tap(&mut self, name: &str) -> bool {
        let Some(p) = self.app.ui.hot().iter().find(|h| h.0.contains(name)).map(|h| h.1.center() * self.app.ctx.zoom_factor() * self.native) else { return false };
        self.hands.to(p.x, p.y);
        self.wait(0.15);
        self.button(PointerButton::Primary, 0.06);
        self.wait(0.25);
        true
    }
    fn key(&mut self, code: &str, s: f64) { let k = named(code).unwrap_or_else(|| panic!("no key {code}")); self.hands.key(k, Some(k), true, false); self.wait(s); self.hands.key(k, Some(k), false, false); self.picture() }

    /// Plays the quests that are followed, by pointer and keys, with a picture at every turn.
    fn newcomer(&mut self, seconds: f64) {
        assert!(self.app.view.me.is_some(), "nobody walks yet: {:?}", self.app.view.stage);
        let (from, mut last, mut shots, mut level) = (self.now(), None, 0, 1);
        let mut tries = 0;
        while self.now() - from < seconds {
            let Some(me) = self.app.view.me.clone() else { self.wait(0.5); continue };
            let (up, cells, life) = (me.level, me.cells, self.app.view.now.life);
            if self.app.view.now.down.is_some() { println!("{:5.0} s  down", self.now() - from); self.shot(&format!("n-down{shots}")); shots += 1; self.tap("give up"); self.wait(3.0); self.ready(); continue }
            if up > level { level = up; println!("{:5.0} s  level {up}", self.now() - from); self.shot(&format!("n-level{up}")); self.learn() }
            let Some((quest, step, count)) = self.app.view.follows() else {
                if self.app.view.open.is_some() { self.converse(); continue }
                let news: Vec<String> = self.app.view.map.iter().flat_map(|m| &m.npcs).filter(|n| econ::tale::mark(&me, n.0, self.app.view.unix) == Some(econ::tale::Mark::News)).map(|n| n.0.get().id.clone()).collect();
                tries += 1;
                println!("{:5.0} s  nothing to follow; news from {news:?}", self.now() - from);
                match news.get(tries / 2 % news.len().max(1)) { Some(n) if tries < 12 => self.meet(&n.clone()), _ => return }
                continue;
            };
            let goal = &quest.get().steps[step as usize];
            if last != Some((quest, step)) {
                (last, tries) = (Some((quest, step)), 0);
                println!("{:5.0} s  {}: {} (level {up}, life {life:.0}, {cells} cells)", self.now() - from, quest.get().name, goal.text);
                self.shot(&format!("n-{shots:02}-{}-{step}", quest.get().id));
                shots += 1;
            }
            tries += 1;
            if tries > 40 { println!("{:5.0} s  gives up at {:?}, {count} so far, {:?}", self.now() - from, goal.goal, self.app.view.log.iter().rev().take(5).map(|l| l.what.text.as_str()).collect::<Vec<_>>()); self.shot("n-stuck"); return }
            if self.app.view.open.is_some() { self.converse(); continue }
            if let Some(map) = goal.map && self.app.view.map.as_ref().is_some_and(|m| m.id != map) { self.travel(map); continue }
            match &goal.goal {
                Goal::Talk(npc) => self.meet(&npc.get().id),
                Goal::Touch(_, place) | Goal::Reach(_, place) | Goal::Listen(_, place) => { if let Some(at) = self.place(place) { self.walk(at[0], at[1]); self.key("E", 0.06); self.wait(1.5) } }
                Goal::Slay(kind, _) => {
                    let near = self.nearest("foe", &kind.get().id).is_some_and(|f| f.1 < 9.0) || self.nearest("foe", "").is_some_and(|f| f.1 < 7.0);
                    if near { tries = tries.min(24) }
                    if near { self.brawl(&kind.get().id) } else if let Some(at) = self.haunt(*kind, tries) { self.walk_until_foe(at) }
                }
                Goal::Hold(item, _) if self.app.view.map.as_ref().is_some_and(|m| m.nodes.iter().any(|n| yields(n.0.get().loot, *item))) => self.gather(|n| yields(n.get().loot, *item), tries),
                Goal::Gather(node, _) if self.app.view.map.as_ref().is_some_and(|m| m.nodes.iter().any(|n| n.0 == *node)) => self.gather(|n| n == *node, tries),
                _ => { println!("{:5.0} s  the driver does not know {:?}", self.now() - from, goal.goal); return }
            }
        }
    }
    /// Works at the nearest nodes of a kind, another one with each try.
    fn gather(&mut self, fits: impl Fn(rules::content::NodeId) -> bool, tries: usize) {
        let at = self.app.view.at;
        let mut all: Vec<_> = self.app.view.map.iter().flat_map(|m| &m.nodes).filter(|n| fits(n.0)).map(|n| (n.0, [n.1, n.2], (n.1 - at[0]).hypot(n.2 - at[1]))).collect();
        all.sort_by(|a, b| a.2.total_cmp(&b.2));
        let Some((node, to, _)) = all.get(tries % all.len().clamp(1, 5)).copied() else { return };
        for _ in 0..60 {
            if self.nearest("foe", "").is_some_and(|f| f.1 < 7.0) { self.brawl("") }
            if self.nearest("node", &node.get().id).is_some_and(|n| n.1 < 2.5) || self.app.view.now.down.is_some() { break }
            self.app.hand.go(to);
            self.wait(0.4);
        }
        for _ in 0..node.get().charges {
            let Some((p, _)) = self.nearest("node", &node.get().id).filter(|n| n.1 < 4.0) else { return };
            self.hands.to(p[0], p[1]);
            self.wait(0.15);
            self.button(PointerButton::Primary, 0.06);
            self.wait(f64::from(node.get().seconds) + 1.2);
        }
    }
    /// Spends the points in the panel of skills, by pointer.
    fn learn(&mut self) {
        self.key("K", 0.05);
        self.wait(0.7);
        self.shot("n-skills");
        for _ in 0..4 {
            let Some(me) = self.app.view.me.clone() else { break };
            let Some(k) = SkillId::all().find(|k| econ::grow::may_learn(&me, *k).is_ok()) else { break };
            if !self.tap(&format!("/skill/{}", k.get().id)) { println!("         {} is not in the panel", k.get().id); break }
            self.until(2.0, |a| a.view.me.as_ref().is_some_and(|m| m.rank(k) > me.rank(k)));
        }
        if let Some(me) = &self.app.view.me { println!("         knows {:?}, bar {:?}", me.skills.iter().map(|(k, n)| format!("{} {n}", k.get().id)).collect::<Vec<_>>(), me.bar.iter().flatten().map(|k| k.get().id.as_str()).collect::<Vec<_>>()) }
        self.hands.to(self.w as f32 * 0.4, self.h as f32 * 0.4);
        self.wait(0.4);
        self.shot("n-learnt");
        self.key("K", 0.05);
        self.wait(0.4);
    }
    /// Goes home, asks somebody what they sell, buys one thing and leaves again.
    fn errand(&mut self, npc: &str) {
        let Some(home) = MapId::find("halfway") else { return };
        for _ in 0..3 { if self.app.view.map.as_ref().is_some_and(|m| m.id != home) { self.travel(home) } }
        let cells = |v: &Visit| v.app.view.me.as_ref().map_or(0, |m| m.cells);
        println!("         goes to {npc} with {} cells", cells(self));
        self.approach(npc);
        for _ in 0..6 {
            let Some(ui::Open::Talk { answers, says, .. }) = self.app.view.open.clone() else { break };
            let n = answers.iter().position(|a| ["got", "sell", "Show me"].iter().any(|w| a.contains(w))).unwrap_or(0) + 1;
            println!("         {} / {answers:?} -> {n}", says.join(" "));
            self.wait(1.2);
            self.key(&n.to_string(), 0.05);
            self.until(2.0, |a| !matches!(&a.view.open, Some(ui::Open::Talk { says: s, .. }) if *s == says));
        }
        self.wait(0.8);
        self.shot("n-shop");
        let rows: Vec<String> = self.app.ui.hot().iter().map(|h| h.0.clone()).filter(|n| n.contains("/buy") || n.contains("row/")).collect();
        println!("         on the desk: {rows:?}");
        if let Some(n) = rows.first() { self.tap(n); }
        self.wait(0.8);
        self.shot("n-bought");
        println!("         {} cells after it", cells(self));
        self.key("Escape", 0.05);
        self.wait(0.5);
        if self.app.view.open.is_some() { self.key("Escape", 0.05); self.wait(0.5) }
        self.shot("n-back");
    }
    fn place(&self, name: &str) -> Option<[f32; 2]> { self.app.view.map.as_ref()?.places.iter().find(|p| p.name == name).map(|p| [p.area[0] + p.area[2] / 2.0, p.area[1] + p.area[3] / 2.0]) }
    /// Where creatures of a kind live: the nearest place first, and another one with each try.
    fn haunt(&self, kind: rules::content::MonsterId, tries: usize) -> Option<[f32; 2]> {
        let at = self.app.view.at;
        let mut all: Vec<[f32; 2]> = self.app.view.map.as_ref()?.spawns.iter().filter(|s| s.monster == kind).map(|s| [s.area[0] + s.area[2] / 2.0, s.area[1] + s.area[3] / 2.0]).collect();
        all.sort_by(|a, b| { let d = |p: &[f32; 2]| (p[0] - at[0]).hypot(p[1] - at[1]); d(a).total_cmp(&d(b)) });
        all.get(tries % all.len().clamp(1, 3)).copied()
    }
    fn walk_until_foe(&mut self, to: [f32; 2]) {
        let end = self.now() + 30.0;
        self.app.hand.go(to);
        while self.now() < end && self.nearest("foe", "").is_none_or(|f| f.1 > 7.0) && !matches!(self.app.hand.errand, ermo::hand::Errand::None) { self.wait(0.2) }
    }
    /// Strikes the nearest, rolls away and drinks when it gets tight, and picks up what fell.
    fn brawl(&mut self, kind: &str) {
        let (from, mut drank, mut since, mut marks, mut left_marks) = (self.now(), -9.0, None, 0, 0);
        self.fights += 1;
        let mut low = format!("n-fight{}-low", self.fights);
        self.shot(&format!("n-fight{}", self.fights));
        let v = &self.app.view;
        let life = v.now.life;
        let near: Vec<String> = self.app.crowd.all.values().filter(|b| b.foe()).map(|b| ((b.at[0] - v.at[0]).hypot(b.at[1] - v.at[1]), b)).filter(|b| b.0 < 14.0).map(|(d, b)| format!("{d:.1} m{}", if b.speed > 0.5 { " moving" } else { "" })).collect();
        println!("         fight at {:.0} {:.0}, life {life:.0}, foes: {}", v.at[0], v.at[1], near.join(", "));
        while self.now() - from < 25.0 && self.app.view.now.down.is_none() {
            let Some((p, far)) = self.nearest("foe", kind).filter(|f| f.1 < 9.0).or_else(|| self.nearest("foe", "")) else { break };
            if far > 9.0 { break }
            let share = self.app.crowd.get(self.app.view.id).map_or(1.0, |b| b.life);
            let me = self.app.view.at;
            match self.app.show.threat(me, &self.app.crowd, self.now()) {
                None => since = None,
                Some((mid, left)) => {
                    let seen = *since.get_or_insert(self.now());
                    if marks < 2 { marks += 1; self.shot(&format!("n-fight{}-mark{marks}", self.fights)) }
                    if self.careful && self.now() - seen > 0.25 {
                        let (dx, dy) = (me[0] - mid[0], me[1] - mid[1]);
                        let far = dx.hypot(dy);
                        let way = if far > 0.2 { [dx / far, dy / far] } else { [0.7, -0.7] };
                        let to = [me[0] + way[0] * 4.0, me[1] + way[1] * 4.0];
                        if left < 0.45 { self.ground(to[0], to[1]); self.key("Space", 0.05) } else { self.app.hand.go(to) }
                        self.wait(0.1);
                        left_marks += 1;
                        continue;
                    }
                }
            }
            if share < 0.5 && !low.is_empty() { self.shot(&std::mem::take(&mut low)) }
            if share < 0.5 && self.now() - drank > 6.0 { drank = self.now(); self.key("Q", 0.05) }
            if share < 0.35 { let at = self.app.view.at; self.ground(at[0] + 4.0, at[1] - 4.0); self.key("Space", 0.05) }
            self.hands.to(p[0], p[1]);
            self.picture();
            self.button(if self.app.view.me.as_ref().is_some_and(|m| m.bar[0].is_some()) && (self.now() * 0.7) as i64 % 4 == 0 { PointerButton::Secondary } else { PointerButton::Primary }, 0.45);
        }
        println!("         over after {:.0} s, life {:.0}{}", self.now() - from, self.app.view.now.life, if self.careful { format!(", {left_marks} steps out of marks") } else { String::new() });
        for _ in 0..4 { if self.nearest("loot", "").is_some_and(|l| l.1 < 4.0) { self.key("E", 0.05); self.wait(0.7) } }
    }
    fn travel(&mut self, to: MapId) {
        let Some(area) = self.app.view.map.as_ref().and_then(|m| m.portals.iter().find(|p| p.to == to)).map(|p| p.area) else { println!("no way to {}", to.get().id); return };
        let (x, y) = (area[0] + area[2] / 2.0, area[1] + area[3] / 2.0);
        let from = self.app.view.map.as_ref().map(|m| m.id);
        for _ in 0..80 {
            // The gate may have opened while the key was held.
            if self.app.view.map.as_ref().map(|m| m.id) != from { break }
            self.app.hand.go([x, y]);
            self.wait(0.5);
            if self.app.view.map.as_ref().map(|m| m.id) != from { break }
            if (self.app.view.at[0] - x).hypot(self.app.view.at[1] - y) < 2.0 { self.key("E", 0.05); self.wait(0.6) }
        }
        self.ready();
    }
    fn meet(&mut self, npc: &str) { self.approach(npc); self.converse() }
    fn approach(&mut self, npc: &str) {
        let Some(at) = self.app.view.map.as_ref().and_then(|m| m.npcs.iter().find(|n| n.0.get().id == npc).map(|n| [n.1, n.2])) else { return };
        for _ in 0..60 { if self.nearest("npc", npc).is_some_and(|n| n.1 < 4.0) { break } self.app.hand.go(at); self.wait(0.4) }
        self.app.hand.stop();
        self.wait(0.8);
        if let Some((p, _)) = self.nearest("npc", npc) { self.hands.to(p[0], p[1]); self.wait(0.2); self.button(PointerButton::Primary, 0.06) }
        self.until(4.0, |a| a.view.open.is_some());
    }
    /// Reads, takes the first answer until nothing is left, and closes what stays open.
    fn converse(&mut self) {
        for i in 0..14 {
            match &self.app.view.open {
                None => return,
                Some(ui::Open::Talk { says, answers, .. }) => { let seen = says.clone(); if i == 0 { println!("         {} / {answers:?}", says.join(" ")) } self.wait(0.9); self.key("1", 0.05); self.until(1.5, |a| !matches!(&a.view.open, Some(ui::Open::Talk { says, .. }) if *says == seen)); }
                Some(_) => { self.shot("n-desk"); self.key("Escape", 0.05); self.wait(0.5) }
            }
        }
        self.key("Escape", 0.05);
        self.wait(0.4);
    }

    fn hold(&mut self, code: &str, on: bool) { let k = named(code).unwrap_or_else(|| panic!("no key {code}")); self.hands.key(k, Some(k), on, false) }

    /// Somebody who plays by keys in a hurry. The same presses each time.
    fn keys(&mut self, seconds: f64) {
        let (from, before, metres) = (self.now(), self.app.feet.fixes, self.app.feet.fixed[0]);
        self.app.feet.fixed[1] = 0.0;
        let (mut n, mut blows, mut last, mut jumps, mut worst, mut own) = (0i32, 0, 0.0, 0, 0.0f32, 0.0f32);
        let part = |n: i32, k: i32| rules::chance::chance(n, k, 23);
        let mut held: Vec<&str> = vec![];
        let mut next = 0.0;
        let mut spots: std::collections::HashMap<u32, [f32; 2]> = Default::default();
        let (mut at, mut clock) = (self.app.view.at, self.now());
        let Some(map) = self.app.view.map.as_ref().map(|m| m.id) else { return println!("no map to walk on") };
        let (mut fixes, mut fixed, mut slow, mut hurt, mut near, mut life) = (before, metres, 0.0f32, 0, 0.0f32, self.app.view.now.life);
        while self.now() < from + seconds {
            if self.now() > next {
                n += 1;
                next = self.now() + 0.25 + f64::from(part(n, 1)) * 0.6;
                for k in held.drain(..) { let k = named(k).unwrap(); self.hands.key(k, Some(k), false, false) }
                if part(n, 2) < 0.85 { for (code, on) in [("W", part(n, 3) < 0.35), ("S", part(n, 3) > 0.65), ("A", part(n, 4) < 0.35), ("D", part(n, 4) > 0.65)] { if on { self.hold(code, true); held.push(code) } } }
                let (x, y) = match self.nearest("foe", "").filter(|f| f.1 < 9.0) { Some((p, _)) => (p[0], p[1]), None => (self.w as f32 * (0.2 + 0.6 * part(n, 5)), self.h as f32 * (0.2 + 0.5 * part(n, 6))) };
                self.hands.to(x, y);
                match part(n, 7) { v if v < 0.45 => { self.hands.button(PointerButton::Primary, true); self.picture(); self.hands.button(PointerButton::Primary, false) } v if v < 0.6 => self.key("Space", 0.03), v if v < 0.75 => self.key("1", 0.03), _ => {} }
            }
            self.picture();
            if let Some(w) = self.app.hand.swing && w.from > last { (blows, last) = (blows + 1, w.from) }
            let dt = (self.now() - clock) as f32;
            clock = self.now();
            let (f, v) = (&self.app.feet, &self.app.view);
            if v.map.as_ref().map(|m| m.id) != Some(map) { println!("  left the map after {:.1} s: what follows does not count", clock - from); break }
            if f.fixes > fixes {
                let swing = self.app.hand.swing.map(|w| format!("{} {:.2} s ago", w.skill.get().id, clock - w.from));
                println!("  {:.2} s: off by {:.2} m, picture of {:.0} ms, {swing:?}, dashes {}, stuck {} {}, rooted for {:.2} s, effects {:?}, life {:.0}", clock - from, f.fixed[0] - fixed, dt * 1000.0, f.dashing(), f.stuck, v.now.stuck, self.app.hand.rooted - clock, v.now.effects.iter().map(|e| e.effect).collect::<Vec<_>>(), v.now.life);
            }
            (fixes, fixed) = (f.fixes, f.fixed[0]);
            slow = slow.max(dt);
            if v.now.life < life - 0.5 { hurt += 1 }
            life = v.now.life;
            if self.app.crowd.all.values().any(|b| b.foe() && b.alive() && (b.at[0] - v.at[0]).hypot(b.at[1] - v.at[1]) < 6.0) { near += dt }
            own = own.max((self.app.view.at[0] - at[0]).hypot(self.app.view.at[1] - at[1]) / dt.max(0.004));
            at = self.app.view.at;
            for b in self.app.crowd.all.values().filter(|b| b.id != self.app.view.id && b.moves() && b.alive()) {
                if let Some(o) = spots.insert(b.id, b.at) { let v = (b.at[0] - o[0]).hypot(b.at[1] - o[1]) / dt.max(0.004); if v > 11.0 && !matches!(b.doing, Doing::Act { .. }) { jumps += 1; worst = worst.max(v) } }
            }
        }
        for k in held { let k = named(k).unwrap(); self.hands.key(k, Some(k), false, false) }
        self.wait(1.0);
        let f = &self.app.feet;
        println!("  on {}, a foe within 6 m for {near:.0} s, hurt {hurt} times, longest picture {:.0} ms", map.get().id, slow * 1000.0);
        println!("keys for {seconds:.0} s: {blows} blows, {} corrections, {:.2} m in all, the longest {:.2} m; oneself at most {own:.1} m/s; others: {jumps} jumps, at most {worst:.0} m/s; lag {:.0} ms", f.fixes - before, f.fixed[0] - metres, f.fixed[1], f.lag * 1000.0);
    }

    fn answer(&mut self) {
        for what in ["walk by key", "walk by click", "strike", "roll", "talk to nobody"] {
            self.wait(1.6);
            let (at, swing) = (self.app.view.at, self.app.hand.swing.map(|s| s.from));
            let here = self.now();
            match what { "walk by key" => self.hold("D", true), "walk by click" => { self.ground(at[0] - 3.0, at[1] + 3.0); self.hands.button(PointerButton::Primary, true) } "strike" => { self.hands.mods.shift = true; self.hands.button(PointerButton::Primary, true) } "roll" => self.hold("Space", true), _ => self.hold("E", true) }
            let mut n = 0;
            loop {
                self.picture();
                n += 1;
                let v = self.app.view.at;
                if (v[0] - at[0]).hypot(v[1] - at[1]) > 0.002 || self.app.hand.swing.map(|s| s.from) != swing || n > 60 { break }
            }
            println!("answer to {what}: picture {n}, {:.0} ms", (self.now() - here) * 1000.0);
            match what { "walk by key" => self.hold("D", false), "roll" => self.hold("Space", false), "talk to nobody" => self.hold("E", false), _ => { self.hands.button(PointerButton::Primary, false); self.hands.mods.shift = false } }
        }
    }

    fn order(&mut self, line: &str) {
        let w: Vec<&str> = line.split_whitespace().collect();
        let n = |i: usize, usual: f32| w.get(i).and_then(|v| v.parse().ok()).unwrap_or(usual);
        let s = |i: usize| w.get(i).copied().unwrap_or("");
        match s(0) {
            "size" => { (self.w, self.h, self.native) = (n(1, 1600.0) as u32, n(2, 900.0) as u32, n(3, 1.0)); self.painter.resize(self.w, self.h) }
            "join" => { let own = format!("V{}", (b'a' + (std::process::id() % 26) as u8) as char).repeat(2) + &letters(std::process::id()); let (a, b) = (if s(1).is_empty() || s(1) == "-" { own.as_str() } else { s(1) }, if s(2).is_empty() { "outrider" } else { s(2) }); let (a, b) = (a.to_string(), b.to_string()); self.join(&a, &b, n(3, 0.0) as u8) }
            "look" => self.look(s(1), n(2, 10.0), n(3, 10.0)),
            "wait" => self.wait(f64::from(n(1, 1.0))),
            "ready" => self.ready(),
            "at" => self.hands.to(n(1, 0.0), n(2, 0.0)),
            "ground" => self.ground(n(1, 0.0), n(2, 0.0)),
            "on" => match self.nearest(s(1), s(2)) { Some((p, _)) => self.hands.to(p[0], p[1]), None => println!("nothing of {} {} in view", s(1), s(2)) },
            "click" => self.button(PointerButton::Primary, 0.06),
            "right" => self.button(PointerButton::Secondary, 0.06),
            "press" => self.hands.button(PointerButton::Primary, true),
            "release" => self.hands.button(PointerButton::Primary, false),
            "touch" => { self.hands.touch(1, TouchPhase::Start, n(1, 0.0), n(2, 0.0)); self.wait(0.1); self.hands.touch(1, TouchPhase::End, n(1, 0.0), n(2, 0.0)) }
            "finger" => { let phase = match s(2) { "down" => TouchPhase::Start, "to" => TouchPhase::Move, _ => TouchPhase::End }; self.hands.touch(n(1, 2.0) as u64, phase, n(3, 0.0), n(4, 0.0)); self.picture() }
            "finger-on" => if let Some((p, _)) = self.nearest(s(1), s(2)) { self.hands.touch(1, TouchPhase::Start, p[0], p[1]); self.wait(0.08); self.hands.touch(1, TouchPhase::End, p[0], p[1]); self.picture() } else { println!("nothing of {} {} in view", s(1), s(2)) },
            "key" => self.key(s(1), f64::from(n(2, 0.06))),
            "type" => self.hands.text(line.trim_start().strip_prefix("type ").unwrap_or("")),
            "walk" => if !self.walk(n(1, 0.0), n(2, 0.0)) { println!("never came to {line}, stands at {:?}", self.app.view.at) },
            "fight" => {
                let (end, mut blows, mut last) = (self.now() + f64::from(n(1, 10.0)), 0, 0.0);
                while self.now() < end && self.app.view.now.down.is_none() {
                    if let Some((p, _)) = self.nearest("foe", s(2)) { self.hands.to(p[0], p[1]); self.picture(); self.button(PointerButton::Primary, 0.5) } else { self.wait(0.2) }
                    if let Some(w) = self.app.hand.swing && w.from > last { (blows, last) = (blows + 1, w.from) }
                }
                println!("{blows} blows, life {:.0}, {:.1} s left", self.app.view.now.life, end - self.now());
            }
            "hour" => self.hour = (n(1, -1.0) >= 0.0).then_some(n(1, 0.0)),
            // Lays what a skill leaves on the ground: `lay lookout_flare 40 60 12`.
            "lay" => {
                let (now, skill) = (self.now(), SkillId::find(s(1)).unwrap_or_else(|| panic!("no skill {}", s(1))));
                let radius = skill.get().acts.iter().find_map(|a| match a { rules::content::Act::Field { radius, .. } => Some(*radius), _ => None }).unwrap_or(1.0);
                self.app.hear(Down::News(vec![rules::wire::News::Field { id: 900, skill, x: n(2, 0.0), y: n(3, 0.0), radius, seconds: n(4, 12.0) }]), now);
            }
            // As if a quest were done.
            "did" => if let (Some(mut me), Some(q)) = (self.app.view.me.clone(), rules::content::QuestId::find(s(1))) { me.quests.insert(q, rules::person::Progress::Done { at: 1 }); let now = self.now(); self.app.hear(Down::Me(me), now) },
            "eleven" => { let now = self.now(); self.app.hear(Down::Eleven { voice: None }, now) }
            "zoom" => self.app.zoom_to(n(1, 1.0)),
            // Everything drawn at its best, however long a picture takes.
            "finest" => self.painter.quality.auto = false,
            "far" => self.app.net.far = ermo::net::Far { lag: f64::from(n(1, 0.0)) / 1000.0, waver: f64::from(n(2, 0.0)) / 1000.0, loss: n(3, 0.0) / 100.0 },
            "keys" => self.keys(f64::from(n(1, 20.0))),
            "answer" => self.answer(),
            "shot" => self.shot(s(1)),
            "say" => {
                let v = &self.app.view;
                println!("{:?} at {:.1} {:.1}, life {:.0}, charge {:.0}, {:.0} pictures a second, lag {:.0} ms, mended {} times, fps now {:.0}, link {:?}", v.stage, v.at[0], v.at[1], v.now.life, v.now.charge, self.app.pace, self.app.feet.lag * 1000.0, self.app.feet.fixes, v.pace.0, v.link);
                println!("  first step made and heard {} s after the world was shown", self.app.first.told());
                println!("  doing {:?}, open {}, over {:?}, log {:?}", self.app.hand.errand, v.open.is_some(), v.over, v.log.iter().rev().take(4).map(|l| l.what.text.as_str()).collect::<Vec<_>>());
                let mut near: Vec<_> = v.things.iter().filter(|t| t.id != v.id).collect();
                near.sort_by_key(|t| (kind_of(&t.what).0 != "player", ((t.at[0] - v.at[0]).hypot(t.at[1] - v.at[1]) * 10.0) as i32));
                for t in near.into_iter().take(12) { let (k, name) = kind_of(&t.what); println!("  {k} {name} at {:.1} {:.1}, life {:.2}", t.at[0], t.at[1], t.life) }
            }
            "into" => { self.out = self.out.join(s(1)); std::fs::create_dir_all(&self.out).expect("a folder") }
            "careful" => self.careful = true,
            // Waits until one lies down; `raise` waits until somebody else does, goes there and helps with the key.
            "fall" => { println!("down: {}", self.until(f64::from(n(1, 90.0)), |a| a.view.now.down.is_some())); self.wait(1.0); self.shot(s(2)) }
            "raise" => {
                let lies = |a: &App| a.view.things.iter().find(|t| t.fallen && t.id != a.view.id && matches!(t.what, Intro::Player { .. })).map(|t| (t.id, t.at));
                if !self.until(f64::from(n(1, 120.0)), |a| lies(a).is_some()) { return println!("nobody lies down") }
                let Some((_, at)) = lies(&self.app) else { return };
                self.shot(&format!("{}-lies", s(2)));
                self.walk(at[0] + 0.8, at[1]);
                self.key("E", 0.05);
                self.wait(1.5);
                self.shot(&format!("{}-helps", s(2)));
                println!("up again: {}", self.until(8.0, |a| lies(a).is_none()));
                self.wait(0.5);
                self.shot(&format!("{}-up", s(2)));
            }
            "errand" => self.errand(if s(1).is_empty() { "nkechi" } else { s(1) }),
            "learn" | "bar" => {
                let (now, at) = (self.now(), if s(0) == "bar" { 2 } else { 1 });
                let skill = SkillId::find(s(at)).unwrap_or_else(|| panic!("no skill {}", s(at)));
                self.app.tell(if at == 1 { Up::Learn { skill } } else { Up::Bar { at: n(1, 0.0) as u8, skill: Some(skill) } }, now);
                self.wait(0.4);
            }
            // Clicks a part of the interface by its name.
            "tap" => if !self.tap(s(1)) { println!("no {} among {:?}", s(1), self.app.ui.hot().iter().map(|h| h.0.as_str()).collect::<Vec<_>>()) },
            // A finger that stays for 0.3 s on a part of the interface: when it was answered, and whether lifting it does it again.
            "thumb" => {
                let (id, name) = (n(1, 2.0) as u64, s(2));
                let Some(p) = self.app.ui.hot().iter().find(|h| h.0.contains(name)).map(|h| h.1.center() * self.app.ctx.zoom_factor() * self.native) else { return println!("no {name} to put a thumb on") };
                let last = |v: &Visit| v.app.hand.swing.map(|w| w.from);
                let (before, from, leads) = (last(self), self.now(), matches!(self.app.hand.errand, ermo::hand::Errand::Lead));
                self.hands.touch(id, TouchPhase::Start, p.x, p.y);
                let mut took = None;
                while self.now() - from < 0.3 { self.picture(); if took.is_none() && last(self) != before { took = Some((self.now() - from) * 1000.0) } }
                let (down, still) = (last(self), matches!(self.app.hand.errand, ermo::hand::Errand::Lead));
                self.hands.touch(id, TouchPhase::End, p.x, p.y);
                self.wait(0.5);
                println!("thumb {id} on {name}: cast after {took:?} ms while it was down, again on lifting {}, the first finger led before {leads} and during it {still}", last(self) != down);
            }
            // Takes orders from a file while it grows, one line at a time: `listen FILE`. Ends at the line `end`, or after five minutes
            // without a new one. While it waits it draws slowly, but it still holds its place in the line of `tools/heavy`.
            "listen" => {
                let (path, mut done, mut last) = (s(1).to_string(), 0, self.now());
                loop {
                    let text = std::fs::read_to_string(&path).unwrap_or_default();
                    // The last line counts only once it has its end.
                    let whole = text.rfind('\n').map_or("", |i| &text[..i]);
                    let Some(next) = whole.lines().nth(done).filter(|_| !whole.is_empty()) else {
                        if self.now() - last > 300.0 { println!("nobody says anything: listening ends"); break }
                        std::thread::sleep(Duration::from_millis(120));
                        self.picture();
                        continue;
                    };
                    done += 1;
                    let end = next.trim() == "end";
                    for o in next.split(';').filter(|_| !end) {
                        // A wrong word must not end the play.
                        if std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| self.order(o))).is_err() { println!("not done: {o}") }
                    }
                    println!("listened {done}");
                    let _ = std::io::Write::flush(&mut std::io::stdout());
                    if end { break }
                    last = self.now();
                }
            }
            // `account NAME PASS` opens an account again, or makes it when there is none of this name.
            "account" if !s(1).is_empty() => {
                let (name, pass) = (s(1).to_string(), s(2).to_string());
                if !self.until(20.0, |a| a.net.ready()) { return println!("the server does not answer") }
                self.wait(0.3);
                for up in [Up::Login { name: name.clone(), pass: pass.clone() }, Up::Register { name, pass }] {
                    let now = self.now();
                    self.app.tell(up, now);
                    if self.until(5.0, |a| a.view.stage == ui::Stage::People) { break }
                }
                println!("{:?}, here are {:?} {}", self.app.view.stage, self.app.view.people.iter().map(|p| p.name.as_str()).collect::<Vec<_>>(), self.app.view.refused.as_ref().map_or("", |r| r.what.as_str()));
            }
            // Enters with a character that the account has.
            "enter" => { let now = self.now(); self.app.tell(Up::Enter { name: s(1).into() }, now); self.ready() }
            // An account by the title page, with a name of its own each time.
            "account" => {
                let word = format!("n{:x}{}", std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_secs(), std::process::id() % 1000);
                self.tap("title/tabs/1");
                for f in ["title/account", "title/pass", "title/again"] { if self.tap(f) { self.hands.text(&word); self.wait(0.2) } }
                self.shot("n-account");
                self.tap("title/go");
                if !self.until(8.0, |a| a.view.stage == ui::Stage::People) { println!("no account: {:?}", self.app.view.refused) }
                self.ready();
            }
            // A character by the page that makes them, and into the world.
            "maker" => {
                self.tap(&format!("class/{}", s(1)));
                self.wait(1.2);
                self.tap("/name");
                self.hands.text(&w[2..].join(" "));
                self.wait(0.3);
                self.shot("n-class");
                self.tap("/go");
                self.until(6.0, |a| !a.view.people.is_empty() || a.view.stage != ui::Stage::People);
                self.wait(1.0);
                if self.app.view.stage == ui::Stage::People { self.ready(); self.shot("n-people"); self.tap("/enter"); }
                if !self.until(8.0, |a| a.view.stage != ui::Stage::People) { println!("not in: {:?} {:?}", self.app.view.refused, self.app.ui.hot().iter().map(|h| h.0.as_str()).collect::<Vec<_>>()) }
                self.until(0.5, |_| false);
                self.shot("n-loading");
                self.until(30.0, |a| a.view.stage == ui::Stage::Play);
            }
            "hot" => println!("{}: {:?}", self.app.ctx.zoom_factor(), self.app.ui.hot().iter().map(|h| h.0.as_str()).collect::<Vec<_>>()),
            "sounds" => self.sounds(line.trim_start().strip_prefix("sounds ").unwrap_or("this")),
            // Waits up to 20 s for a rat or a crow in sight, takes its picture and says where on it.
            "small" => {
                let kind = if s(1) == "rat" { ermo::fauna::Kind::Rat } else { ermo::fauna::Kind::Crow };
                for _ in 0..200 {
                    self.wait(0.1);
                    let v = self.painter.view(&self.app.scene.camera);
                    let seen = self.app.fauna.iter().flat_map(|f| &f.all).filter(|a| a.kind == kind).map(|a| v.to_screen(a.at[0], a.at[1], a.z)).find(|p| p.0 > 200.0 && p.1 > 150.0 && p.0 < self.w as f32 - 200.0 && p.1 < self.h as f32 - 250.0);
                    if let Some(p) = seen { println!("{} at pixel {:.0} {:.0}", s(1), p.0, p.1); return self.shot(s(2)) }
                }
                println!("no {} in sight for 20 s", s(1))
            }
            "measure" => self.measure(f64::from(n(1, 4.0))),
            "newcomer" => self.newcomer(f64::from(n(1, 900.0))),
            "" => {}
            other => panic!("nobody knows the order {other}"),
        }
    }
}

fn letters(mut n: u32) -> String { let mut s = String::new(); while n > 0 { s.push((b'a' + (n % 26) as u8) as char); n /= 26 } s }

/// Whether a table of finds can give an item.
fn yields(loot: rules::content::LootId, item: rules::content::ItemId) -> bool { loot.get().rolls.iter().any(|r| r.item == Some(item) || r.table.is_some_and(|t| yields(t, item))) }

fn kind_of(what: &Intro) -> (&'static str, String) {
    match what {
        Intro::Player { name, .. } => ("player", name.clone()),
        Intro::Monster { kind, .. } | Intro::Helper { kind, .. } => ("monster", kind.get().id.clone()),
        Intro::Npc { npc } => ("npc", npc.get().id.clone()),
        Intro::Node { node, .. } => ("node", node.get().id.clone()),
        Intro::Station { station, .. } => ("station", station.get().id.clone()),
        Intro::Loot { item, .. } => ("loot", item.map_or("cells".into(), |i| i.get().id.clone())),
        Intro::Portal { .. } => ("portal", String::new()),
    }
}

fn main() {
    let mut args = std::env::args().skip(1);
    let host = args.next().unwrap_or_else(|| "127.0.0.1:4391".into());
    let orders: Vec<String> = args.flat_map(|a| a.split(';').map(str::to_string).collect::<Vec<_>>()).collect();
    let out = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../.build/look");
    std::fs::create_dir_all(&out).expect("a folder for pictures");
    let instance = wgpu::Instance::new(wgpu::InstanceDescriptor::new_without_display_handle());
    let painter = pollster::block_on(Painter::new(&instance, None, 1600, 900)).expect("a GPU");
    println!("{}", painter.about);
    let mut v = Visit { app: App::new(&host, std::env::var_os("ERMO_HOME").is_some()), painter, hands: Hands::default(), w: 1600, h: 900, native: 1.0, start: Instant::now(), slow: vec![], brain: vec![], heard: (0.0, 0.0, 0.0, 0), hour: None, still: false, out, fights: 0, careful: false };
    v.app.sound = ermo::ears::Ears::studio(48_000.0);
    v.app.sound.scene(sound::Mood { map: "title", ..Default::default() });
    for o in &orders { v.order(o) }
}

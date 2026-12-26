//! Rats and crows. They have no part in any rule: each client makes up its own, and they flee from feet.

use crate::art::Art;
use crate::crowd::{Body, Crowd};
use crate::path::Spot;
use crate::stage::{Moment, Stage};
use paint::{Painter, Scene, Sprite, View};
use rules::chance::chance;
use rules::{Map, facing};
use std::f32::consts::{PI, TAU};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind { Rat, Crow }

#[derive(Clone, Copy, Debug, PartialEq)]
enum Does { Sit, Walk, Flee, Fly, /** Comes down to a place, from another, in this many seconds. */ Land { from: Spot, to: Spot, seconds: f32 } }

#[derive(Clone, Debug)]
pub struct Small {
    pub kind: Kind,
    pub at: Spot,
    pub z: f32,
    /// Height of what it sits on.
    perch: f32,
    way: f32,
    /// On which side the wall is.
    side: f32,
    does: Does,
    since: f64,
    until: f64,
    walked: f32,
    /// When it notices the feet that came near, and whence they came.
    alarm: Option<(f64, Spot)>,
    fade: f32,
    leaves: bool,
    seed: u32,
}

pub struct Fauna { pub all: Vec<Small>, most: [usize; 2], perches: Vec<(Spot, f32)>, next: [f64; 2], shown: [f64; 2], dice: u32, /** What is to be heard. */ pub calls: Vec<(&'static str, Spot, f32)>, begun: bool }

/// How many rats and crows are around somebody at the most.
fn most(map: &str) -> [usize; 2] { match map { "halfway" | "relay" => [2, 2], "tether" => [3, 3], "verge" => [0, 5], "cinder" => [2, 3], "lowwater" => [3, 3], "white" => [0, 2], _ => [0, 0] } }

/// Metres of the roof of a wreck.
fn roof(prop: &rules::content::Prop) -> Option<f32> { (prop.tall > 0.4 && ["car_wreck", "car_burnt", "car_sunk", "van_wreck", "bus_wreck", "bus_sunk", "truck_wreck", "tires_"].iter().any(|w| prop.id.starts_with(w))).then_some(prop.tall) }

fn far(a: Spot, b: Spot) -> f32 { (a[0] - b[0]).hypot(a[1] - b[1]) }
fn ahead(at: Spot, way: f32, metres: f32) -> Spot { [at[0] + way.cos() * metres, at[1] + way.sin() * metres] }
fn between(a: f32, b: f32, t: f32) -> f32 { a + (b - a) * t }
/// The shorter turn from one angle to another.
fn turn(from: f32, to: f32) -> f32 { (to - from + PI).rem_euclid(TAU) - PI }
const RAT: f32 = 0.12;
fn wall(map: &Map, at: Spot, way: f32) -> bool { let p = ahead(at, way, 0.45); !map.walkable(p[0], p[1]) }

/// The way along a wall from here, or straight on where there is none.
fn along(map: &Map, at: Spot, way: f32, side: f32) -> Option<f32> {
    let near = [1.57, 0.9, 2.4].iter().any(|t| wall(map, at, way + side * t));
    let turns: &[f32] = if near { &[0.5, 0.2, 0.0, -0.35, -0.8, -1.3, -1.9, -2.6] } else { &[0.0, -0.4, 0.4, -0.9, 0.9, -1.5, 1.5, 2.4] };
    turns.iter().map(|t| way + side * t).find(|w| { let p = ahead(at, *w, 0.3); map.fits(p[0], p[1], RAT) })
}

impl Fauna {
    pub fn new(stage: &Stage) -> Fauna {
        let perches = stage.placed.iter().filter_map(|p| Some(([p.x, p.y], roof(p.prop.get())?))).collect();
        Fauna { all: vec![], most: most(&stage.map.id.get().id), perches, next: [0.0; 2], shown: [0.0; 2], dice: 1, calls: vec![], begun: false }
    }

    fn roll(&mut self) -> f32 { self.dice = self.dice.wrapping_add(1); chance(self.dice as i32, 7, 97) }
    fn count(&self, kind: Kind) -> usize { self.all.iter().filter(|s| s.kind == kind).count() }
    fn from(&mut self, a: f32, b: f32) -> f32 { let t = self.roll(); between(a, b, t) }

    /// Lets them live for one picture. `still` is the silence of 04:10.
    pub fn live(&mut self, stage: &Stage, crowd: &Crowd, here: Spot, view: &View, now: f64, dt: f32, still: bool) {
        if self.most == [0, 0] { return }
        // Whoever could frighten them: what walks, and what stands very near.
        let feet: Vec<(Spot, bool)> = crowd.all.values().filter(|b| b.moves() && b.alive()).map(|b| (b.at, b.speed > 0.5)).collect();
        if !still { self.come(stage, crowd, &feet, here, view, now) }
        let mut all = std::mem::take(&mut self.all);
        let mut told: Vec<(f64, Spot, Spot)> = vec![];
        for s in &mut all {
            if still && matches!(s.does, Does::Sit | Does::Walk) { continue }
            match s.kind { Kind::Rat => self.rat(s, &stage.map, &feet, here, now, dt), Kind::Crow => if let Some(scare) = self.crow(s, &stage.map, &feet, now, dt) { told.push((now, s.at, scare)) } }
        }
        // One that flies up takes those beside it along.
        for (t, at, scare) in told { for s in all.iter_mut().filter(|s| s.kind == Kind::Crow && s.does == Does::Sit && s.alarm.is_none() && far(s.at, at) < 5.0) { s.alarm = Some((t + f64::from(self.from(0.12, 0.7)), scare)) } }
        all.retain(|s| s.fade > 0.0 && far(s.at, here) < 27.0);
        self.all = all;
    }

    /// New ones: out of sight they sit already, in sight they come out of a wall or down from the sky.
    fn come(&mut self, stage: &Stage, crowd: &Crowd, feet: &[(Spot, bool)], here: Spot, view: &View, now: f64) {
        let first = !std::mem::replace(&mut self.begun, true);
        for (n, kind) in [Kind::Rat, Kind::Crow].into_iter().enumerate() {
            if self.count(kind) >= self.most[n] || now < self.next[n] { continue }
            self.next[n] = now + f64::from(self.from(0.5, 1.2));
            if first { self.shown[n] = now + f64::from(self.from(4.0, 12.0)) }
            for _ in 0..if first { 24 } else { 6 } {
                let (at, perch) = match kind { Kind::Rat => (self.crack(stage, here), 0.0), Kind::Crow => self.seat(stage, crowd, here, now) };
                let room = if kind == Kind::Rat { 3.5 } else { 6.0 };
                if feet.iter().any(|f| far(f.0, at) < room) || kind == Kind::Rat && !stage.map.fits(at[0], at[1], RAT) || self.all.iter().any(|s| far(s.at, at) < 0.5) { continue }
                let seen = view.sees(at[0], at[1], 0.6);
                if seen && !first && now < self.shown[n] { continue }
                let Some(near) = self.settle(stage, kind, at, perch, now, seen && !first, here) else { continue };
                if seen { self.shown[n] = now + f64::from(self.from(12.0, 28.0)) }
                self.next[n] = now + f64::from(self.from(3.0, 8.0));
                // Crows are seldom alone.
                if kind == Kind::Crow { for _ in 0..((self.roll() * 3.0) as usize).min(self.most[n].saturating_sub(self.count(kind))) {
                    let (way, metres) = (self.from(0.0, TAU), self.from(0.7, 2.0));
                    let at = ahead(near, way, metres);
                    if stage.map.fits(at[0], at[1], 0.3) && stage.depth(at[0], at[1]) < 0.12 { self.settle(stage, kind, at, 0.0, now, seen && !first, here); }
                } }
                if !first || self.count(kind) >= self.most[n] { break }
            }
        }
    }

    fn settle(&mut self, stage: &Stage, kind: Kind, at: Spot, perch: f32, now: f64, comes: bool, here: Spot) -> Option<Spot> {
        if perch == 0.0 && stage.depth(at[0], at[1]) > 0.12 { return None }
        let way = self.from(0.0, TAU);
        let (stay, seed) = (self.from(1.0, 5.0), (self.roll() * 9999.0) as u32);
        let mut s = Small { kind, at, z: perch, perch, way, side: if self.roll() < 0.5 { 1.0 } else { -1.0 }, does: Does::Sit, since: now, until: now + f64::from(stay), walked: 0.0, alarm: None, fade: 1.0, leaves: false, seed };
        if comes { match kind {
            Kind::Rat => { (s.does, s.fade, s.until) = (Does::Walk, 0.02, now + f64::from(self.from(0.7, 1.6))) }
            Kind::Crow => {
                let from = ahead(at, (at[1] - here[1]).atan2(at[0] - here[0]) + self.from(-0.9, 0.9), 13.0);
                (s.does, s.at, s.z, s.fade) = (Does::Land { from, to: at, seconds: self.from(2.2, 3.0) }, from, 7.0, 0.02);
                s.way = (at[1] - from[1]).atan2(at[0] - from[0]);
            }
        } }
        self.all.push(s);
        Some(at)
    }

    /// A place at the foot of a wall.
    fn crack(&mut self, stage: &Stage, here: Spot) -> Spot {
        let (way, metres) = (self.from(0.0, TAU), self.from(6.0, 18.0));
        let mut p = ahead(here, way, metres);
        let to = self.from(0.0, TAU);
        for _ in 0..14 { if wall(&stage.map, p, to) { break } p = ahead(p, to, 0.35) }
        if wall(&stage.map, p, to) { p } else { [-9.0; 2] }
    }

    /// Where a crow would sit: beside the dead, on a wreck, or on open ground.
    fn seat(&mut self, stage: &Stage, crowd: &Crowd, here: Spot, now: f64) -> (Spot, f32) {
        let what = self.roll();
        let dead: Vec<&Body> = crowd.all.values().chain(&crowd.fallen).filter(|b| b.died.is_some_and(|d| now - d > 8.0) && b.moves() && far(b.at, here) < 18.0).collect();
        if what < 0.6 && !dead.is_empty() { let b = dead[(self.roll() * dead.len() as f32) as usize % dead.len()]; let (at, way) = (b.at, self.from(0.0, TAU)); return (ahead(at, way, 0.5 + b.girth() * 0.6), 0.0) }
        if what < 0.75 {
            let near: Vec<(Spot, f32)> = self.perches.iter().filter(|p| (5.0..20.0).contains(&far(p.0, here))).copied().collect();
            if !near.is_empty() { return near[(self.roll() * near.len() as f32) as usize % near.len()] }
        }
        let (way, metres) = (self.from(0.0, TAU), self.from(7.0, 19.0));
        let p = ahead(here, way, metres);
        if stage.map.fits(p[0], p[1], 0.8) { (p, 0.0) } else { ([-9.0; 2], 0.0) }
    }

    fn rat(&mut self, s: &mut Small, map: &Map, feet: &[(Spot, bool)], here: Spot, now: f64, dt: f32) {
        if s.leaves { s.fade -= dt * 4.0 } else { s.fade = (s.fade + dt * 3.0).min(1.0) }
        let scare = feet.iter().filter(|f| far(f.0, s.at) < if f.1 { 2.6 } else { 1.1 }).min_by(|a, b| far(a.0, s.at).total_cmp(&far(b.0, s.at)));
        if let Some(f) = scare && s.does != Does::Flee {
            s.way = (s.at[1] - f.0[1]).atan2(s.at[0] - f.0[0]);
            s.side = if wall(map, s.at, s.way + 1.3) { 1.0 } else { -1.0 };
            (s.does, s.since, s.until) = (Does::Flee, now, now + f64::from(self.from(1.4, 2.4)));
            self.calls.push(("rat/scurry", s.at, 0.6));
            if self.roll() < 0.25 { self.calls.push(("rat/squeak", s.at, 0.6)) }
        }
        if now > s.until {
            let old = far(s.at, here) > 6.0 && self.roll() < 0.12;
            (s.does, s.until) = match s.does {
                // It is gone into a crack once it is by a wall.
                Does::Flee => { s.leaves = [0.0, 1.57, -1.57].iter().any(|t| wall(map, s.at, s.way + t)) || now - s.since > 5.0; (Does::Flee, now + 0.2) }
                Does::Sit => (Does::Walk, now + f64::from(self.from(0.4, 1.8))),
                _ => { s.leaves = old && wall(map, s.at, s.way + s.side * 1.57); if self.roll() < 0.3 { s.side = -s.side; s.way += PI } (Does::Sit, now + f64::from(self.from(0.7, 4.0))) }
            };
            if s.does != Does::Flee { s.since = now }
        }
        let speed = match s.does { Does::Flee => 4.4, Does::Walk => 1.7, _ => 0.0 };
        if speed == 0.0 { return }
        match along(map, s.at, s.way, s.side) {
            Some(w) => { s.way += turn(s.way, w).clamp(-dt * 14.0, dt * 14.0); let p = ahead(s.at, s.way, speed * dt); if map.fits(p[0], p[1], 0.05) { s.at = p; s.walked += speed * dt } else { s.way = w } }
            None => s.leaves = true,
        }
    }

    /// Gives back what frightened it when it takes off.
    fn crow(&mut self, s: &mut Small, map: &Map, feet: &[(Spot, bool)], now: f64, dt: f32) -> Option<Spot> {
        s.fade = if s.leaves { s.fade - dt * 1.4 } else { (s.fade + dt * 2.0).min(1.0) };
        let low = matches!(s.does, Does::Sit | Does::Walk);
        if low && s.alarm.is_none() && let Some(f) = feet.iter().find(|f| far(f.0, s.at) < if f.1 { 4.4 } else { 2.0 }) { s.alarm = Some((now + f64::from(self.from(0.0, 0.25)), f.0)) }
        if low && let Some((t, scare)) = s.alarm && now >= t {
            s.way = (s.at[1] - scare[1]).atan2(s.at[0] - scare[0]) + self.from(-0.7, 0.7);
            (s.does, s.since, s.alarm) = (Does::Fly, now, None);
            self.calls.push(("crow/wings", s.at, 0.8));
            if self.roll() < 0.45 { self.calls.push(("crow/call", s.at, 0.7)) }
            return Some(scare);
        }
        match s.does {
            Does::Fly => {
                let t = (now - s.since) as f32;
                let v = between(2.2, 8.5, (t / 1.2).min(1.0));
                s.at = ahead(s.at, s.way, v * dt);
                s.way += (t * 1.3 + s.seed as f32).sin() * 0.25 * dt;
                s.z += dt * between(3.4, 2.0, (t / 1.5).min(1.0));
                if t > 2.4 { s.leaves = true }
            }
            Does::Land { from, to, seconds } => {
                let t = (((now - s.since) as f32) / seconds).min(1.0);
                let k = 1.0 - (1.0 - t).powf(1.6);
                (s.at, s.z) = ([between(from[0], to[0], k), between(from[1], to[1], k)], between(7.0, s.perch, 1.0 - (1.0 - t).powi(2)));
                if feet.iter().any(|f| far(f.0, to) < 3.5) { (s.does, s.since) = (Does::Fly, now) } else if t >= 1.0 { (s.does, s.since, s.until) = (Does::Sit, now, now + f64::from(self.from(2.0, 6.0))) }
            }
            Does::Sit => if now > s.until {
                let (what, next) = (self.roll(), f64::from(self.from(2.0, 7.0)));
                if what < 0.12 { self.calls.push(("crow/call", s.at, 0.8)) } else if what < 0.4 { self.calls.push(("crow/peck", s.at, 0.5)) }
                if s.perch == 0.0 && what > 0.4 { s.way += self.from(-1.4, 1.4); (s.does, s.until) = (Does::Walk, now + f64::from(self.from(0.4, 1.2))) } else { s.until = now + next }
            },
            Does::Walk => {
                let p = ahead(s.at, s.way, 0.45 * dt);
                if now > s.until || !map.fits(p[0], p[1], 0.25) { (s.does, s.until) = (Does::Sit, now + f64::from(self.from(2.0, 7.0))) } else { s.at = p; s.walked += 0.45 * dt }
            }
            Does::Flee => s.does = Does::Fly,
        }
        None
    }

    pub fn draw(&self, scene: &mut Scene, view: &View, art: &mut Art, painter: &Painter, m: &Moment) {
        for s in &self.all {
            if !view.sees(s.at[0], s.at[1], s.z * 1.2 + 1.0) { continue }
            let Some(sheet) = art.sheet(match s.kind { Kind::Rat => "beasts/rat", Kind::Crow => "beasts/crow" }).filter(|i| painter.ready(*i)) else { continue };
            let book = painter.sheet(sheet);
            let face = facing(s.way.cos(), s.way.sin());
            let t = if m.silence.is_some() { 0.0 } else { (m.now + f64::from(s.seed)) as f32 % 600.0 };
            let name = match s.does { Does::Sit => "idle", Does::Walk => if s.kind == Kind::Rat { "run" } else { "walk" }, Does::Flee => "run", Does::Fly => "fly", Does::Land { seconds, .. } => if book.anim("glide").is_some() && (m.now - s.since) as f32 > seconds * 0.3 { "glide" } else { "fly" } };
            let (frame, mirror) = match book.anim(name) {
                Some(a) if a.metres > 0.0 && matches!(s.does, Does::Walk | Does::Flee) => a.step(face, ((s.walked / a.metres).fract() * a.n as f32) as u32),
                _ => book.pose(name, face, t),
            };
            let mut p = Sprite::body(sheet, (frame, mirror), s.at[0], s.at[1]);
            (p.z, p.fade) = (s.z, s.fade.clamp(0.0, 1.0));
            // A bright edge and the blue of the sky would turn black feathers pale.
            (p.rim, p.tint) = match s.kind { Kind::Rat => (0.35, [1.0; 3]), Kind::Crow => (0.12, [0.85, 0.80, 0.75]) };
            p.shadow = if s.perch > 0.0 && s.z <= s.perch { 0.0 } else { 0.8 * (1.0 - (s.z - s.perch) / 5.0).clamp(0.0, 1.0) };
            p.layer = i8::from(s.perch > 0.0);
            scene.sprites.push(p);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use paint::Camera;
    use rules::content::{MapId, NpcId};
    use rules::wire::{Doing, Frame, Intro, Seen};

    const EYE: View = View { camera: Camera { x: 0.0, y: 0.0, zoom: 1.0, shake: 0.0 }, w: 1600.0, h: 900.0 };

    /// A map that is there, with a place on it where one stands.
    fn yard(name: &str) -> (Stage, Spot) {
        rules::content();
        assert!(MapId::find(name).is_some(), "the content knows no map {name}");
        let path = format!("{}/../maps/out/{name}.json", env!("CARGO_MANIFEST_DIR"));
        let map = Map::read(&std::fs::read_to_string(&path).unwrap_or_else(|e| panic!("{path}: {e}"))).unwrap_or_else(|e| panic!("{path}: {e}"));
        let at = [map.start[0], map.start[1]];
        (Stage::new(map.into()), at)
    }
    fn someone(crowd: &mut Crowd, tick: u32, at: Spot, now: f64) {
        let who = Intro::Npc { npc: NpcId::all().next().unwrap() };
        crowd.hear(&Frame { tick, seen: vec![Seen { id: 3, x: at[0], y: at[1], face: 0, doing: Doing::Stand, life: 255, effects: 0, intro: Some(Box::new(who)) }], ..Default::default() }, 1, now);
    }

    #[test]
    fn they_are_few_stay_out_of_walls_and_flee_from_feet() {
        for (name, kind) in [("lowwater", Kind::Rat), ("verge", Kind::Crow)] {
            let (stage, here) = yard(name);
            let (mut f, mut crowd) = (Fauna::new(&stage), Crowd::default());
            let eye = View { camera: Camera { x: here[0], y: here[1], ..EYE.camera }, ..EYE };
            let (mut now, mut came, dt) = (100.0, 0, 1.0 / 60.0);
            for _ in 0..60 * 90 {
                now += f64::from(dt);
                f.live(&stage, &crowd, here, &eye, now, dt, false);
                for k in [Kind::Rat, Kind::Crow] { assert!(f.all.iter().filter(|s| s.kind == k).count() <= f.most[k as usize], "too many on {name}") }
                for s in f.all.iter().filter(|s| s.kind == Kind::Rat) { assert!(stage.map.fits(s.at[0], s.at[1], 0.04), "a rat in a wall at {:?}", s.at) }
                came = came.max(f.all.iter().filter(|s| s.kind == kind).count());
            }
            assert!(came > 0, "nothing came on {name}");
            // Somebody steps beside one that sits or walks.
            let Some((seed, at)) = (0..60 * 60).find_map(|_| { now += f64::from(dt); f.live(&stage, &crowd, here, &eye, now, dt, false); f.all.iter().find(|s| s.kind == kind && s.fade >= 1.0 && s.perch == 0.0 && matches!(s.does, Does::Sit | Does::Walk)).map(|s| (s.seed, s.at)) }) else { panic!("none rests on {name}") };
            let feet = ahead(at, 0.4, 0.8);
            someone(&mut crowd, 7, feet, now);
            for _ in 0..60 * 5 { now += f64::from(dt); crowd.flow(now, dt, 1); f.live(&stage, &crowd, here, &eye, now, dt, false) }
            assert!(f.all.iter().find(|s| s.seed == seed).is_none_or(|s| far(s.at, feet) > 2.0), "one stays at the feet on {name}");
        }
    }
}

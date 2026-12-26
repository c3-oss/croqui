//! Everyone and everything around, drawn a little in the past so that they move between two words of the server.

use crate::path::Spot;
use rules::STEP;
use rules::content::{Act, Effect, Motion, SkillId};
use rules::wire::{Doing, Eid, Frame, Intro, Seen};
use std::collections::{HashMap, VecDeque};

/// Seconds that others are behind the last word of the server on a calm line, and at most.
pub const BEHIND: [f64; 2] = [0.12, 0.35];
/// Seconds that somebody who walks goes on when the server's word is late.
const GUESS: f64 = 0.15;
/// Seconds that a body stays on the ground.
const REST: f64 = 40.0;

/// A blow or a gesture: what comes before it lands is stretched over the wind-up. A beam holds it where it lands, and a dash
/// goes on for as long as it flies.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Swing { pub skill: SkillId, pub from: f64, pub windup: f32, pub recover: f32, held: f32, dash: f32 }
impl Swing {
    pub fn new(skill: SkillId, from: f64, windup: f32) -> Swing {
        let s = skill.get();
        let quick = if s.windup > 0.0 { (windup / s.windup).clamp(0.3, 2.0) } else { 1.0 };
        Swing::of(skill, from, windup, (s.recover * quick).max(0.22))
    }
    pub fn of(skill: SkillId, from: f64, windup: f32, recover: f32) -> Swing {
        let (mut held, mut dash) = (0.0f32, 0.0f32);
        for a in &skill.get().acts { match a { Act::Beam { seconds, .. } => held = held.max(*seconds), Act::Dash { distance, speed, .. } => dash += distance.abs() / speed.max(1.0), _ => {} } }
        Swing { skill, from, windup, recover, held, dash }
    }
    pub fn lands(&self) -> f64 { self.from + f64::from(self.windup) }
    pub fn ends(&self) -> f64 { self.lands() + f64::from(self.held + self.dash + self.recover) }
    /// How far the animation is, 0 to 1, when the blow lands at `hit` of it.
    pub fn done(&self, now: f64, hit: f32) -> f32 { self.part(now, hit, self.held) }
    /// The same for a picture that was drawn for this skill alone: it goes on while a beam burns.
    pub fn whole(&self, now: f64, hit: f32) -> f32 { Swing { recover: self.recover + self.held, ..*self }.part(now, hit, 0.0) }
    fn part(&self, now: f64, hit: f32, held: f32) -> f32 {
        let t = (now - self.from) as f32;
        if t < self.windup { hit * (t / self.windup).max(0.0).powf(1.15) } else { hit + (1.0 - hit) * ((t - self.windup - held).max(0.0) / (self.dash + self.recover)).min(1.0) }
    }
}

#[derive(Clone, Debug)]
pub struct Body {
    pub id: Eid,
    pub what: Intro,
    spots: VecDeque<(f64, Spot)>,
    said: VecDeque<(f64, Doing, u8)>,
    pub at: Spot,
    /// Where it looks, and the eighth that is drawn while it turns.
    pub face: u8,
    drawn: f32,
    pub doing: Doing,
    pub since: f64,
    pub swing: Option<Swing>,
    /// Metres a second as they are drawn, and metres walked since it came.
    pub speed: f32,
    pub walked: f32,
    /// Metres a second and whither, as it is in this picture.
    pub going: Spot,
    pub life: f32,
    pub effects: u32,
    pub came: f64,
    pub struck: f64,
    /// When it last flashed. Many blows do not keep it white.
    pub flashed: f64,
    /// Whence the last blow came, as a unit vector.
    pub knock: Spot,
    pub died: Option<f64>,
    pub left: Option<f64>,
    /// Metres between where it is drawn and what the server said, while a word was late.
    off: Spot,
    blind: bool,
    /// Metres a second between the last two words.
    pace: Spot,
}

impl Body {
    pub fn new(id: Eid, what: Intro, at: Spot, face: u8, now: f64) -> Body {
        Body { id, what, spots: VecDeque::new(), said: VecDeque::new(), at, face, drawn: f32::from(face), doing: Doing::Stand, since: now, swing: None, speed: 0.0, walked: 0.0, going: [0.0; 2], life: 1.0, effects: 0, came: now, struck: -9.0, flashed: -9.0, knock: [0.0; 2], died: None, left: None, off: [0.0; 2], blind: false, pace: [0.0; 2] }
    }
    pub fn has(&self, e: Effect) -> bool { self.effects >> e as u32 & 1 == 1 }
    /// Whether it can be struck: a creature that is up.
    pub fn foe(&self) -> bool { matches!(self.what, Intro::Monster { .. }) && self.died.is_none() && self.left.is_none() && !self.has(Effect::Hacked) }
    pub fn alive(&self) -> bool { self.died.is_none() && self.left.is_none() && !matches!(self.doing, Doing::Dead) }
    pub fn moves(&self) -> bool { matches!(self.what, Intro::Player { .. } | Intro::Monster { .. } | Intro::Helper { .. } | Intro::Npc { .. }) }
    pub fn monster(&self) -> Option<rules::content::MonsterId> { match self.what { Intro::Monster { kind, .. } | Intro::Helper { kind, .. } => Some(kind), _ => None } }
    /// Whether it is a robot of an agent.
    pub fn hand(&self) -> bool { matches!(&self.what, Intro::Player { class, .. } if class.get().hand) }
    /// Metres from the middle to the skin.
    pub fn girth(&self) -> f32 { match &self.what { Intro::Station { .. } | Intro::Portal { .. } => 0.8, Intro::Node { .. } => 0.7, Intro::Loot { .. } => 0.2, _ => self.monster().map_or(0.35, |m| m.get().radius) } }
    pub fn height(&self) -> f32 { match &self.what { Intro::Loot { .. } => 0.3, Intro::Node { .. } | Intro::Station { .. } => 1.2, Intro::Portal { .. } => 2.2, _ => self.monster().map_or(1.8, |m| m.get().height) } }

    /// Says what it does from now on.
    pub fn does(&mut self, doing: Doing, now: f64) {
        if let Doing::Act { skill, seconds } = doing && self.doing != doing { self.swing = Some(Swing::new(skill, now, seconds)) }
        if matches!(doing, Doing::Dead) && self.died.is_none() { self.died = Some(now) }
        if !matches!(doing, Doing::Dead) && self.died.is_some() { self.died = None }
        if std::mem::discriminant(&doing) != std::mem::discriminant(&self.doing) { self.since = now }
        self.doing = doing;
    }

    /// Stands at a place in this picture, and counts how far it went.
    pub fn moved(&mut self, to: Spot, dt: f32) {
        let (dx, dy) = (to[0] - self.at[0], to[1] - self.at[1]);
        let far = dx.hypot(dy);
        self.at = to;
        if dt <= 0.0 { return }
        self.going = if far > 3.0 { [0.0; 2] } else { [dx / dt, dy / dt] };
        let v = if far > 3.0 { 0.0 } else { far / dt };
        self.speed += (v - self.speed) * (1.0 - (-dt * 18.0).exp());
        // Wheels and feet turn back when a creature goes backwards.
        let (c, s) = rules::ahead(self.face);
        let back = self.monster().is_some() && dx * c + dy * s < far * -0.7;
        if far < 3.0 { self.walked += if back { -far } else { far } }
        // Turns pass through the eighths between.
        let turn = (f32::from(self.face) - self.drawn + 12.0).rem_euclid(8.0) - 4.0;
        self.drawn = (self.drawn + turn.clamp(-dt * 30.0, dt * 30.0)).rem_euclid(8.0);
    }
    pub fn eighth(&self) -> u8 { self.drawn.round() as u8 & 7 }
    /// Turns at once, without the eighths between.
    pub fn look(&mut self, face: u8) { self.face = face }

    fn spot_at(&mut self, t: f64) -> Spot {
        while self.spots.len() > 1 && self.spots[1].0 <= t { self.spots.pop_front(); }
        let Some(a) = self.spots.front() else { return self.at };
        let Some(b) = self.spots.get(1) else { return a.1 };
        let k = ((t - a.0) / (b.0 - a.0)).clamp(0.0, 1.0) as f32;
        [a.1[0] + (b.1[0] - a.1[0]) * k, a.1[1] + (b.1[1] - a.1[1]) * k]
    }

    /// Goes on for a moment where the next word is late, and lets the error fade once it is there.
    fn guessed(&mut self, t: f64, dt: f32) -> Spot {
        let to = self.spot_at(t);
        let over = self.spots.back().map_or(0.0, |s| t - s.0);
        if over > 0.0 && over < 1.0 && matches!(self.doing, Doing::Walk | Doing::Run) && self.said.is_empty() {
            self.blind = true;
            let k = dt.min(over as f32) * (1.0 - (over / GUESS) as f32).max(0.0);
            self.off = [self.off[0] + self.pace[0] * k, self.off[1] + self.pace[1] * k];
        } else {
            if self.blind { (self.blind, self.off) = (false, [self.at[0] + self.pace[0] * dt - to[0], self.at[1] + self.pace[1] * dt - to[1]]) }
            let k = (-dt * 10.0).exp();
            self.off = [self.off[0] * k, self.off[1] * k];
        }
        if self.off[0].hypot(self.off[1]) > 3.0 { self.off = [0.0; 2] }
        [to[0] + self.off[0], to[1] + self.off[1]]
    }

    /// Where it will be after some seconds if it goes on as it goes, from the newest word of the server.
    pub fn ahead(&self, seconds: f32) -> Spot {
        let Some(&(t, p)) = self.spots.back() else { return self.at };
        let Some(&(u, q)) = self.spots.iter().rev().nth(1) else { return p };
        let span = (t - u) as f32;
        if !(0.01..0.4).contains(&span) { return p }
        let v = [(p[0] - q[0]) / span, (p[1] - q[1]) / span];
        let long = v[0].hypot(v[1]);
        if long > 14.0 { return p }
        [p[0] + v[0] * seconds, p[1] + v[1] * seconds]
    }
}

/// How the animation of a body stands in this picture.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Pose { /** Seconds into an animation that runs by itself. */ Clock(&'static str, f32), /** Metres walked, at the pace the animation was drawn for. */ Feet(&'static str, f32), /** A blow, whose frames follow its wind-up and recovery. */ Blow(&'static str, Swing) }

#[derive(Default)]
pub struct Crowd {
    pub all: HashMap<Eid, Body>,
    /// Bodies the server has forgotten and that still lie there.
    pub fallen: Vec<Body>,
    /// Local seconds minus those of the server, at the quickest that a word came.
    skew: Option<f64>,
    /// How late words came of late, and how far behind everyone is drawn because of it.
    late: f64,
    behind: f64,
    pub tick: u32,
}

/// The dead turn a little while they fall, so that a herd does not lie in rows.
fn falls(id: Eid, face: u8) -> u8 { (face + [0, 1, 7, 2][(id.wrapping_mul(2_654_435_761) >> 30) as usize & 3]) & 7 }

impl Crowd {
    /// What the server says of others. `me` is left to `Feet`.
    pub fn hear(&mut self, f: &Frame, me: Eid, now: f64) {
        let t = f64::from(f.tick) * f64::from(STEP);
        let skew = now - t;
        self.skew = Some(match self.skew { Some(s) if (s - skew).abs() > 2.0 => skew, Some(s) if skew < s => s + (skew - s) * 0.5, Some(s) => s + (skew - s) * 0.01, None => skew });
        // One late word is remembered for some seconds.
        self.late = (self.late * 0.985).max(skew - self.skew.unwrap_or(skew)).min(1.0);
        self.tick = f.tick;
        for s in &f.seen {
            if s.id == me { continue }
            self.see(s, t, now);
        }
        for id in &f.gone { if let Some(b) = self.all.get_mut(id) && b.left.is_none() { b.left = Some(now) } }
    }

    fn see(&mut self, s: &Seen, t: f64, now: f64) {
        let spot = [s.x, s.y];
        if let Some(what) = &s.intro {
            // The same number may come back into view, or stand for something else.
            let old = self.all.get(&s.id).filter(|b| b.left.is_none());
            match old { Some(_) => { 
                let b = self.all.get_mut(&s.id).unwrap();
                // Whoever works here has got a piece, and the next one begins.
                if let (Intro::Node { left: had, .. }, Intro::Node { left, .. }) = (&b.what, &**what) && left < had { b.since = now }
                b.what = (**what).clone()
            } None => { let mut b = Body::new(s.id, (**what).clone(), spot, s.face, now); b.spots.push_back((t, spot)); if s.doing == Doing::Dead { b.died = Some(now - 60.0) } b.doing = s.doing; b.life = f32::from(s.life) / 255.0; self.all.insert(s.id, b); } }
        }
        let Some(b) = self.all.get_mut(&s.id) else { return };
        // Nothing was said of it while it stood still.
        if let Some(&(last, at)) = b.spots.back() && t - last > 0.15 && at != spot { b.spots.push_back((t - 0.1, at)) }
        if let Some(&(u, p)) = b.spots.back() { let span = (t - u) as f32; b.pace = if (0.01..0.4).contains(&span) && (spot[0] - p[0]).hypot(spot[1] - p[1]) < span * 14.0 { [(spot[0] - p[0]) / span, (spot[1] - p[1]) / span] } else { [0.0; 2] } }
        b.spots.push_back((t, spot));
        if b.spots.len() > 40 { b.spots.pop_front(); }
        (b.life, b.effects) = (f32::from(s.life) / 255.0, s.effects);
        match s.doing {
            Doing::Act { .. } | Doing::Dead | Doing::Down => { b.said.clear(); b.does(s.doing, now); b.face = s.face; if s.doing == Doing::Dead && b.monster().is_some() { b.face = falls(s.id, s.face) } }
            d => b.said.push_back((t, d, s.face)),
        }
    }

    /// Moves everyone to where they are in this picture.
    pub fn flow(&mut self, now: f64, dt: f32, me: Eid) {
        let want = (0.1 + self.late.max(0.02) * 1.1).clamp(BEHIND[0], BEHIND[1]);
        self.behind = if self.behind == 0.0 { want } else { self.behind + (want - self.behind).clamp(f64::from(-dt) * 0.03, f64::from(dt) * 0.25) };
        let t = now - self.skew.unwrap_or(0.0) - self.behind;
        for b in self.all.values_mut() {
            if b.id == me { continue }
            while b.said.front().is_some_and(|s| s.0 <= t) { let (_, doing, face) = b.said.pop_front().unwrap(); b.does(doing, now); b.face = face }
            let to = b.guessed(t, dt);
            b.moved(to, dt);
        }
        let gone: Vec<Eid> = self.all.iter().filter(|(_, b)| b.left.is_some_and(|l| b.died.is_some() || now - l > 0.35)).map(|b| *b.0).collect();
        for id in gone { if let Some(b) = self.all.remove(&id) && b.died.is_some() && b.moves() { self.fallen.push(b) } }
        self.fallen.retain(|b| b.died.is_some_and(|d| now - d < REST));
        if self.fallen.len() > 60 { self.fallen.remove(0); }
    }

    pub fn clear(&mut self) { self.all.clear(); self.fallen.clear(); (self.skew, self.late, self.behind) = (None, 0.0, 0.0) }
    pub fn get(&self, id: Eid) -> Option<&Body> { self.all.get(&id) }
}

impl Body {
    /// Share of a body that is there: it comes and goes softly.
    pub fn fade(&self, now: f64) -> f32 {
        let gone = self.left.filter(|_| self.died.is_none()).map_or(1.0, |l| 1.0 - (now - l) as f32 / 0.35);
        let rest = self.died.map_or(1.0, |d| ((REST - (now - d)) as f32 / 4.0).min(1.0));
        let come = if self.moves() { ((now - self.came) as f32 / 0.25).min(1.0) } else { 1.0 };
        (gone * rest * come).clamp(0.0, 1.0)
    }

    pub fn pose(&self, now: f64) -> Pose { self.pose_in(now, self.swing) }
    /// The pose with some blow or with none.
    pub fn pose_in(&self, now: f64, swing: Option<Swing>) -> Pose {
        if let Some(d) = self.died { return Pose::Clock("die", (now - d) as f32) }
        if matches!(self.doing, Doing::Down) { return Pose::Clock("die", (now - self.since) as f32) }
        // There is no picture of a roll: one goes low and lets the trail say the rest.
        if let Some(s) = swing && now - s.from < 0.32 && s.skill.get().id == "roll" && self.monster().is_none() { return Pose::Clock("work", 0.0) }
        if let Some(s) = swing && now < s.ends() {
            let on = now < s.lands() + f64::from(s.held + s.dash + s.recover * 0.5) || self.speed < 0.4;
            let name = match s.skill.get().motion { Motion::Attack => "attack", Motion::Cast => "cast", Motion::Shoot => "shoot", Motion::Work => "work", Motion::Run => "run", Motion::Idle => "idle" };
            if on && name != "idle" { return Pose::Blow(name, s) }
        }
        if now - self.struck < 0.28 && self.speed < 0.6 { return Pose::Clock("hit", (now - self.struck) as f32) }
        if self.speed > 0.35 { return Pose::Feet(if self.runs() { "run" } else { "walk" }, self.walked) }
        match self.doing { Doing::Work => Pose::Clock("work", (now - self.since) as f32), Doing::Rest => Pose::Clock("rest", (now - self.since) as f32), _ => Pose::Clock("idle", (now - self.came) as f32 + (self.id % 17) as f32 * 0.37) }
    }
    fn runs(&self) -> bool { match self.monster() { Some(m) => { let [calm, hunt] = m.get().speed; hunt > calm * 1.15 && self.speed > (calm + hunt) / 2.0 } None => self.speed > 2.6 } }

    /// Metres a second for which `walk` or `run` was drawn.
    pub fn stride(&self, anim: &str) -> f32 { match self.monster() { Some(m) => m.get().speed[usize::from(anim == "run")].max(0.3), None => if anim == "run" { 4.6 } else { 1.5 } } }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn seen(id: Eid, x: f32, intro: bool) -> Seen { Seen { id, x, y: 5.0, face: 0, doing: Doing::Walk, life: 255, effects: 0, intro: intro.then(|| Box::new(Intro::Loot { item: None, quality: rules::content::Quality::Plain, name: "x".into(), count: 1, cells: 1 })) } }

    #[test]
    fn others_glide_between_frames_that_come_unevenly() {
        let mut c = Crowd::default();
        let (mut last, mut worst) = (0.0f32, 0.0f32);
        let mut next = 0u32;
        for i in 0..600 {
            let now = 100.0 + f64::from(i) / 100.0;
            // A frame each tenth of a second, up to 15 ms late.
            while f64::from(next) * 0.1 + f64::from(next % 4) * 0.005 <= now - 100.0 { c.hear(&Frame { tick: next * 2 + 7, seen: vec![seen(3, next as f32 * 0.3, next == 0)], ..Default::default() }, 1, now); next += 1 }
            c.flow(now, 0.01, 1);
            let x = c.all[&3].at[0];
            if i > 60 { worst = worst.max((x - last - 0.03).abs()) }
            last = x;
        }
        assert!(worst < 0.012, "uneven by {worst}");
        let behind = 600.0 * 0.03 - last;
        assert!(behind > 0.2 && behind < 0.6, "{behind}");
    }

    #[test]
    fn a_late_word_is_no_jump() {
        let mut c = Crowd::default();
        let (mut last, mut worst, mut next) = (0.0f32, [0.0f32; 2], 0u32);
        // Each fifteenth word is 180 ms late, and the two after it wait for it.
        let due = |n: u32| { let on = |k: u32| f64::from(k) * 0.1 + if k % 15 == 14 { 0.18 } else { 0.0 }; (0..3).filter(|b| n >= *b).map(|b| on(n - b)).fold(0.0, f64::max) };
        for i in 0..2000 {
            let now = 100.0 + f64::from(i) / 100.0;
            while due(next) <= now - 100.0 { c.hear(&Frame { tick: next * 2 + 7, seen: vec![seen(3, next as f32 * 0.3, next == 0)], ..Default::default() }, 1, now); next += 1 }
            c.flow(now, 0.01, 1);
            let x = c.all[&3].at[0];
            if i > 60 { let w = &mut worst[usize::from(i > 600)]; *w = w.max((x - last - 0.03).abs()) }
            last = x;
        }
        assert!(worst[0] < 0.031 && worst[1] < 0.012, "uneven by {worst:?}");
    }

    #[test]
    fn standing_still_is_not_a_slow_slide() {
        let mut c = Crowd::default();
        c.hear(&Frame { tick: 0, seen: vec![seen(3, 1.0, true)], ..Default::default() }, 1, 0.0);
        c.hear(&Frame { tick: 100, seen: vec![seen(3, 1.5, false)], ..Default::default() }, 1, 5.0);
        c.flow(4.9, 0.01, 1);
        assert_eq!(c.all[&3].at[0], 1.0);
        c.flow(5.2, 0.01, 1);
        assert!((c.all[&3].at[0] - 1.5).abs() < 0.03);
    }
}

//! What happens once and what lasts a while: blows, shots, fires, warnings, and the sounds that go with them.

use std::f32::consts::TAU;
use crate::crowd::{Body, Crowd, Swing};
use crate::path::Spot;
use paint::{Beam, BeamKind, Burst, BurstKind, Emitter, EmitterKind, Lamp, Mark, Rgb, Scene, Shape, hex};
use rules::content::{Act, Aim, DamageKind, Effect, Family, SkillId};
use rules::wire::{Eid, Intro, News};
use rules::{Map, facing};
use sound::Beast;

/// A sound for the ears: where it comes from, or nowhere when it is one's own.
#[derive(Clone, Debug)]
pub struct Noise { pub name: String, pub at: Option<Spot>, pub loud: f32, pub spread: f32, pub from: f64 }

#[derive(Clone, Debug)]
struct Shot { id: Option<u32>, who: Eid, skill: SkillId, look: String, from: Spot, way: Spot, speed: f32, range: f32, born: f64, ends: Option<f64>, tint: Rgb }
#[derive(Clone, Debug)]
struct Field { id: u32, skill: SkillId, at: Spot, radius: f32, born: f64, until: f64, foe: bool }
#[derive(Clone, Debug)]
struct Ray { who: Eid, skill: SkillId, way: f32, length: f32, width: f32, born: f64, seconds: f32, sweep: f32, harm: DamageKind }
#[derive(Clone, Debug)]
struct Warning { who: Eid, skill: SkillId, at: Spot, from: Spot, born: f64, seconds: f32 }
/// Something painted on the ground for a while: a name of the decals.
#[derive(Clone, Debug)]
pub struct Stain { pub name: String, pub at: Spot, pub turn: f32, pub scale: f32, pub born: f64, pub lasts: f32 }

#[derive(Default)]
pub struct Show {
    shots: Vec<Shot>,
    fields: Vec<Field>,
    rays: Vec<Ray>,
    warnings: Vec<Warning>,
    pub stains: Vec<Stain>,
    bursts: Vec<(f64, Burst)>,
    /// When the last blows hit, for the light that they share.
    hits: Vec<f64>,
    /// Pale ground throws light back, so effects give less of it.
    pub pale: bool,
    /// The edge of the picture at the moment one is hit.
    pub push: f32,
    pub noises: Vec<Noise>,
    arcs: Vec<(f64, [f32; 3], [f32; 3], f32)>,
    /// Metres of the shake now, and red at the edges.
    pub shake: f32,
    /// Lights do not shiver.
    pub steady: bool,
    pub hurt: f32,
    /// When a blow last fell on oneself.
    pub struck: f64,
    /// Since when one has stood in what is about to come down.
    under: Option<f64>,
    clicks: Vec<(f64, Spot, bool)>,
    /// Blows of one's own that were shown before the server told of them.
    mine: Vec<(f64, Swing, Spot, bool)>,
    /// Until when the blow of a body holds still, for weight.
    pub hold: Vec<(Eid, f64)>,
}

/// Keeps the light that blows throw on one place together below a limit, so that bodies stay to be seen in it. One lamp alone may be brighter.
fn temper(lamps: &mut [Lamp], most: f32) {
    let all: Vec<(Spot, f32, f32)> = lamps.iter().map(|l| ([l.x, l.y], l.radius, l.power)).collect();
    for l in lamps {
        let sum: f32 = all.iter().map(|(at, r, p)| p * (1.0 - (at[0] - l.x).hypot(at[1] - l.y) / r).max(0.0)).sum();
        let most = most.max(l.power);
        if sum > most { l.power *= most / sum }
    }
}

/// How far one gets from a place before the first wall.
fn open(map: &rules::Map, at: Spot, way: Spot, most: f32) -> f32 { (1..=(most * 3.0) as usize).map(|i| i as f32 / 3.0).find(|d| !map.clear(at[0] + way[0] * d, at[1] + way[1] * d)).unwrap_or(most) }

/// Skills that come as a jet out of a burner or a torch.
fn flames(s: SkillId) -> bool { let s = &s.get().sound; s.starts_with("flame_") || s == "fitter_torch" }
fn heat(kind: DamageKind) -> Rgb { match kind { DamageKind::Fire => [1.0, 0.42, 0.1], DamageKind::Shock => [0.5, 0.75, 1.0], DamageKind::Toxin => [0.55, 0.85, 0.2], DamageKind::Cold => [0.5, 0.95, 0.9], _ => [1.0, 0.85, 0.6] } }
pub fn family(b: &Body) -> Family { b.monster().map_or(if b.hand() { Family::Stale } else { Family::Person }, |m| m.get().family) }
fn jolt(n: u32) -> f32 { rules::chance::chance(n as i32, 5, 91) }

/// How far a skill reaches and what shape it draws on the ground, for a warning.
fn shapes(skill: SkillId, from: Spot, at: Spot, body: f32) -> Vec<(Shape, Spot)> {
    let k = skill.get();
    let aim = (at[1] - from[1]).atan2(at[0] - from[0]);
    let mut out = vec![];
    let add = |acts: &[Act], out: &mut Vec<(Shape, Spot)>| for a in acts {
        let center = if k.aim == Aim::Own { from } else { at };
        out.push(match a {
            Act::Strike { arc, reach, .. } if *arc >= 300.0 => (Shape::Circle { radius: reach + body }, from),
            Act::Strike { arc, reach, .. } => (Shape::Cone { radius: reach + body, aim, spread: arc.to_radians() / 2.0 }, from),
            Act::Blast { radius, .. } => (Shape::Circle { radius: *radius }, center),
            Act::Field { radius, .. } => (Shape::Circle { radius: *radius }, center),
            Act::Shoot { spread, count, range, .. } if *spread >= 300.0 && *count > 1 => (Shape::Ring { radius: range.min(4.0) }, from),
            Act::Shoot { spread, count, range, .. } if *count > 1 => (Shape::Cone { radius: *range, aim, spread: (spread.to_radians() / 2.0).max(0.05) }, from),
            Act::Shoot { range, width, .. } => (Shape::Line { length: *range, width: (width * 2.0).max(0.4), aim }, from),
            Act::Dash { distance, .. } => (Shape::Line { length: if k.aim == Aim::Way { distance.abs() } else { (at[0] - from[0]).hypot(at[1] - from[1]).min(distance.abs()) }, width: body * 2.0, aim: if *distance < 0.0 { aim + std::f32::consts::PI } else { aim } }, from),
            Act::Beam { length, width, .. } => (Shape::Line { length: *length, width: width.max(0.3), aim }, from),
            Act::Push { radius, .. } => (Shape::Ring { radius: *radius }, center),
            _ => continue,
        });
    };
    add(&k.acts, &mut out);
    out.truncate(3);
    out
}

/// Whether a shape on the ground covers a place.
fn covers(shape: &Shape, at: Spot, p: Spot) -> bool {
    let (dx, dy) = (p[0] - at[0], p[1] - at[1]);
    let far = dx.hypot(dy);
    let off = |aim: f32| ((dy.atan2(dx) - aim + TAU / 2.0).rem_euclid(TAU) - TAU / 2.0).abs();
    match *shape {
        Shape::Circle { radius } | Shape::Ring { radius } => far < radius,
        Shape::Cone { radius, aim, spread } => far < radius && off(aim) < spread,
        Shape::Line { length, width, aim } => { let (along, aside) = (dx * aim.cos() + dy * aim.sin(), dy * aim.cos() - dx * aim.sin()); (0.0..length).contains(&along) && aside.abs() < width / 2.0 }
    }
}

impl Show {
    /// The middle of what is about to come down on a place, and the seconds until then.
    pub fn threat(&self, p: Spot, crowd: &Crowd, now: f64) -> Option<(Spot, f32)> {
        self.warnings.iter().filter(|w| w.skill.get().class.is_none()).filter_map(|w| {
            let (from, body) = crowd.get(w.who).map_or((w.from, 0.35), |b| (b.at, b.girth()));
            let left = w.seconds - (now - w.born) as f32;
            shapes(w.skill, from, w.at, body).iter().find(|(s, at)| left > 0.0 && covers(s, *at, p)).map(|s| (s.1, left))
        }).min_by(|a, b| a.1.total_cmp(&b.1))
    }

    pub fn clear(&mut self) { *self = Show { noises: std::mem::take(&mut self.noises), ..Show::default() } }

    /// How strongly oneself is to flash, 0 to 1: at once when a mark comes over one, then in a beat.
    pub fn alarm(&self, now: f64) -> f32 {
        self.under.map_or(0.0, |since| if self.steady { 1.0 } else { 0.6 + 0.4 * ((now - since) * std::f64::consts::TAU * 3.5).cos() as f32 })
    }

    fn bare(&self) -> f32 { if self.pale { 0.5 } else { 1.0 } }
    fn burst(&mut self, at: f64, mut b: Burst) {
        if matches!(b.kind, BurstKind::Arc | BurstKind::Frost | BurstKind::Explosion) { b.tint = b.tint.map(|v| v * self.bare()) }
        self.bursts.push((at, b))
    }
    pub fn noise(&mut self, name: &str, at: Option<Spot>, loud: f32, from: f64) { if !name.is_empty() { self.noises.push(Noise { name: name.into(), at, loud, spread: 0.05, from }) } }
    pub fn click(&mut self, at: Spot, foe: bool, now: f64) { self.clicks.push((now, at, foe)) }
    pub fn shakes(&mut self, much: f32) { self.shake = (self.shake + much).min(0.35) }
    fn stain(&mut self, name: String, at: Spot, scale: f32, lasts: f32, now: f64) {
        if self.stains.len() > 90 { self.stains.remove(0); }
        let turn = jolt((now * 977.0) as u32 ^ (at[0] * 31.0) as u32) * TAU;
        self.stains.push(Stain { name, at, turn, scale, born: now, lasts });
    }

    /// One of the two bursts that a skill names: when it begins and when it lands.
    fn flourish(&mut self, skill: SkillId, which: usize, from: Spot, at: Spot, height: f32, now: f64) {
        let k = skill.get();
        let Some(kind) = k.fx.get(which).and_then(|n| BurstKind::named(n)) else { return };
        // A ray does not blow up in the hands of who holds it.
        if kind == BurstKind::Explosion && k.acts.iter().any(|a| matches!(a, Act::Beam { .. })) { return }
        // Poison that is shot flies with the dart: a cloud would hide who shoots.
        if kind == BurstKind::Poison && k.acts.iter().any(|a| matches!(a, Act::Shoot { .. })) { return }
        let (dx, dy) = (at[0] - from[0], at[1] - from[1]);
        let long = dx.hypot(dy).max(0.01);
        let ahead = |far: f32| [from[0] + dx / long * far, from[1] + dy / long * far];
        let wide = k.acts.iter().find_map(|a| match a { Act::Blast { radius, .. } | Act::Field { radius, .. } | Act::Push { radius, .. } => Some(*radius), Act::Give { radius, .. } | Act::Heal { radius, .. } if *radius > 0.0 => Some(*radius), _ => None });
        let chest = height * 0.62;
        let own = k.aim == Aim::Own;
        let (spot, z, size) = match k.acts.iter().find(|a| !matches!(a, Act::Give { .. } | Act::Heal { .. })) {
            _ if which == 0 => (from, chest, 0.8),
            Some(Act::Strike { reach, .. }) => (ahead((reach * 0.8).min(long.max(1.0))), if matches!(kind, BurstKind::Dust | BurstKind::Ring) { 0.05 } else { chest }, 1.0),
            Some(Act::Shoot { .. }) if kind == BurstKind::Arc && k.class.is_some() => (ahead(0.9), height * 0.76, 1.0),
            Some(Act::Shoot { .. }) => (ahead(0.55), chest, 1.0),
            Some(Act::Beam { .. }) => (ahead(0.6), chest, 1.0),
            Some(Act::Dash { .. }) => (from, 0.1, 1.0),
            Some(Act::Summon { .. } | Act::Trap { .. }) => (at, 0.1, 1.0),
            _ => (if own { from } else { at }, 0.1, wide.unwrap_or(1.0)),
        };
        let size = if matches!(kind, BurstKind::Ring | BurstKind::Explosion) { wide.unwrap_or(1.6) } else if wide.is_some() { size.clamp(1.0, 2.5) } else { size };
        let far = if matches!(kind, BurstKind::Arc | BurstKind::Tracer) { [at[0], at[1], 0.6] } else { let a = [spot[0] + dx / long, spot[1] + dy / long]; [a[0], a[1], z] };
        self.burst(now, Burst::new(kind, spot[0], spot[1], z, size).to(far[0], far[1], far[2]));
        // A wide one breaks out in more than one place.
        if let Some(r) = wide && which == 1 && r > 1.5 && !matches!(kind, BurstKind::Ring | BurstKind::Explosion) {
            for i in 0..(r * 3.0) as u32 { let (a, d) = (jolt(i * 3 + (now * 50.0) as u32) * TAU, r * jolt(i * 7 + 2).sqrt()); self.burst(now + f64::from(d / r) * 0.12, Burst::new(kind, spot[0] + a.cos() * d, spot[1] + a.sin() * d, 0.1, 0.9)) }
        }
    }

    /// Plays one's own blow at the click; `lands` follows by itself.
    pub fn begin(&mut self, who: Eid, swing: Swing, from: Spot, at: Spot, now: f64) {
        self.flourish(swing.skill, 0, from, at, 1.8, now);
        self.mine.push((now, swing, at, false));
        let _ = who;
    }
    pub fn broke(&mut self) { self.mine.retain(|m| m.3) }

    /// One's own shots leave the barrel when the blow lands, not when the server says so.
    fn land(&mut self, who: Eid, skill: SkillId, from: Spot, at: Spot, mine: bool, height: f32, now: f64) {
        let k = skill.get();
        self.flourish(skill, 1, from, at, height, now);
        let quiet = if mine { 1.0 } else { 0.9 };
        if !k.sound.is_empty() { self.noise(&k.sound, (!mine).then_some(from), quiet, now) }
        let heavy = k.acts.iter().map(|a| match a { Act::Blast { radius, .. } => radius * 0.03, Act::Strike { .. } if k.windup > 0.45 => 0.05, _ => 0.0 }).fold(0.0, f32::max);
        if mine { self.shakes(heavy.min(0.16)) }
        if heavy > 0.05 && k.aim != Aim::Way && k.fx.get(1).is_some_and(|f| f == "explosion") { self.stain(format!("scorch_{}", 1 + (now * 7.0) as u32 % 4), if k.aim == Aim::Own { from } else { at }, 1.0, 45.0, now) }
        // A tongue of fire out of a burner.
        if flames(skill) { for a in &k.acts { if let Act::Strike { reach, .. } = a {
            self.rays.push(Ray { who, skill, way: (at[1] - from[1]).atan2(at[0] - from[0]), length: *reach, width: 0.5, born: now, seconds: 0.4, sweep: 0.0, harm: DamageKind::Fire });
        } } }
        if mine { for a in &k.acts { if let Act::Shoot { speed, range, count, spread, look, harm, .. } = a { self.fire(None, who, skill, from, at, *speed, *range, *count, *spread, look, harm.unwrap_or(DamageKind::Pierce), now) } } }
    }

    fn fire(&mut self, id: Option<u32>, who: Eid, skill: SkillId, from: Spot, at: Spot, speed: f32, range: f32, count: u8, spread: f32, look: &str, harm: DamageKind, now: f64) {
        let aim = (at[1] - from[1]).atan2(at[0] - from[0]);
        for i in 0..count {
            let turn = if count < 2 { 0.0 } else if spread >= 359.0 { f32::from(i) / f32::from(count) * std::f32::consts::TAU } else { (f32::from(i) / f32::from(count - 1) - 0.5) * spread.to_radians() };
            let way = [(aim + turn).cos(), (aim + turn).sin()];
            self.shots.push(Shot { id, who, skill, look: look.into(), from: [from[0] + way[0] * 0.4, from[1] + way[1] * 0.4], way, speed, range, born: now, ends: None, tint: heat(harm) });
        }
    }

    /// What the server tells.
    pub fn hear(&mut self, n: &News, crowd: &mut Crowd, me: Eid, here: Spot, full: f32, now: f64) {
        let place = |c: &Crowd, id: Eid| if id == me { Some((here, 1.8)) } else { c.get(id).map(|b| (b.at, b.height())) };
        match n {
            News::Hit { who, by, amount, kind, crit, stopped } => {
                let Some((at, tall)) = place(crowd, *who) else { return };
                let from = by.and_then(|b| place(crowd, b)).map(|p| p.0);
                let knock = from.map_or([0.0; 2], |f| { let (x, y) = (at[0] - f[0], at[1] - f[1]); let l = x.hypot(y).max(0.05); [x / l, y / l] });
                let mine = *by == Some(me);
                if *amount < 0 { self.burst(now, Burst::new(BurstKind::Heal, at[0], at[1], 0.6, 1.0)); return }
                // Burning and poison bite small and often.
                let small = *who != me && by.is_none() || *amount < 3 && !*stopped;
                let (life, fam, voice) = match crowd.all.get_mut(who) {
                    Some(b) => { if !small { (b.struck, b.knock) = (now, knock); if now - b.flashed > 0.45 { b.flashed = now } } (b.monster().map_or(60.0, |m| rules::numbers::grown(m.get().life, 1)), family(b), b.monster()) }
                    None => (full, Family::Person, None),
                };
                let z = tall * 0.6;
                let to = [at[0] + knock[0], at[1] + knock[1], z + 0.4];
                let size = if *crit { 1.6 } else if small { 0.45 } else { 1.0 };
                // Many at once share the light of one, and the body stays a drawing in it.
                self.hits.retain(|t| now - t < 0.15);
                self.hits.push(now);
                let shine = 0.55 * self.bare() / (self.hits.len() as f32).sqrt();
                let glow = |c: Rgb| c.map(|v| v * shine);
                let spark = match kind { DamageKind::Shock => [0.45, 0.85, 1.7], _ => [1.0; 3] };
                let what = match (stopped, fam) { (true, _) => BurstKind::Sparks, (_, Family::Stale) => BurstKind::Sparks, (_, Family::Glass) => BurstKind::Glass, _ => BurstKind::Blood };
                let tint = if what == BurstKind::Sparks { glow(spark) } else { [1.0; 3] };
                self.burst(now, Burst { tint, ..Burst::new(what, at[0], at[1], z, size).to(to[0], to[1], to[2]) });
                if fam == Family::Stale && !stopped && (*crit || jolt((now * 1000.0) as u32) > 0.5) { self.burst(now, Burst::new(BurstKind::Oil, at[0], at[1], z, size).to(to[0], to[1], to[2])) }
                let more = match kind { DamageKind::Fire => Some(BurstKind::Embers), DamageKind::Shock => Some(BurstKind::Sparks), DamageKind::Toxin => Some(BurstKind::Poison), DamageKind::Cold => Some(BurstKind::Frost), _ => None };
                if let Some(m) = more { self.burst(now, Burst { tint: if m == BurstKind::Sparks { glow(spark) } else { [1.0; 3] }, ..Burst::new(m, at[0], at[1], z, 0.5 * size).to(to[0], to[1], to[2]) }) }
                if small { return }
                let spot = (*who != me).then_some(at);
                let name = if *stopped { "shield/block" } else { match fam { Family::Stale => "hit/metal", Family::Glass => "hit/glass", _ => "hit/flesh" } };
                if matches!(kind, DamageKind::Blunt | DamageKind::Pierce) || *stopped { self.noise(name, spot, if *crit { 1.2 } else { 0.9 }, now) } else if *kind == DamageKind::Shock { self.noise("shock/hit", spot, 0.8, now) }
                if *crit { self.noise("hit/crit", spot, 1.0, now) }
                if jolt((now * 313.0) as u32 ^ who) > 0.45 { match voice { Some(m) => self.noise(sound::beast(&m.get().id, Beast::Hurt), spot, 0.8, now + 0.03), None => self.noise(if fam == Family::Stale { "hand/hurt" } else if *who == me { "player/hurt" } else { "human/hurt" }, spot, if *who == me { 0.9 } else { 0.6 }, now + 0.03) } }
                if *who == me {
                    let share = *amount as f32 / full.max(1.0);
                    self.hurt = (self.hurt + 0.25 + share * 2.5).min(1.0);
                    self.struck = now;
                    self.push = self.push.max((0.08 + share).min(0.2));
                    self.shakes(0.03 + share * 0.5);
                } else if mine {
                    let heavy = *crit || *amount as f32 > life * 0.45;
                    if heavy { self.shakes(0.045); self.hold.push((*who, now + 0.055)); self.hold.push((me, now + 0.055)) }
                    if fam == Family::Beast || fam == Family::Person { if *crit || jolt((now * 717.0) as u32) > 0.75 { self.stain(format!("blood_{}", 1 + (now * 13.0) as u32 % 3), [at[0] + knock[0] * 0.5, at[1] + knock[1] * 0.5], 0.5, 50.0, now) } }
                }
            }
            News::Lands { who, skill, x, y } => {
                if *who == me && self.mine.iter().any(|m| m.1.skill == *skill) { return }
                let Some((from, tall)) = place(crowd, *who) else { return };
                self.land(*who, *skill, from, [*x, *y], *who == me, tall, now);
                if *who == me { return }
                if let Some(m) = crowd.get(*who).and_then(Body::monster) && skill.get().sound.is_empty() { self.noise(sound::beast(&m.get().id, Beast::Strike), Some(from), 1.0, now) }
                let (dx, dy) = (x - from[0], y - from[1]);
                if dx.hypot(dy) > 0.1 && let Some(b) = crowd.all.get_mut(who) { b.look(facing(dx, dy)) }
            }
            News::Warns { who, skill, x, y, seconds } => {
                let Some((from, _)) = place(crowd, *who) else { return };
                self.warnings.push(Warning { who: *who, skill: *skill, at: [*x, *y], from, born: now, seconds: seconds.max(0.05) });
                let name = crowd.get(*who).and_then(Body::monster).map_or("", |m| sound::warns(&m.get().id, &skill.get().id));
                self.noise(name, Some(from), 0.8, now);
                self.flourish(*skill, 0, from, [*x, *y], 1.4, now);
            }
            News::Shot { id, who, skill, x, y, dx, dy, speed, range } => {
                // The one that already flies here takes the number of the server.
                if *who == me && let Some(s) = self.shots.iter_mut().filter(|s| s.who == me && s.id.is_none() && s.skill == *skill && now - s.born < 1.5).max_by(|a, b| (a.way[0] * dx + a.way[1] * dy).total_cmp(&(b.way[0] * dx + b.way[1] * dy))) && s.way[0] * dx + s.way[1] * dy > 0.9 { s.id = Some(*id); return }
                let act = skill.get().acts.iter().find_map(|a| match a { Act::Shoot { look, harm, .. } => Some((look.clone(), harm.unwrap_or(DamageKind::Pierce))), _ => None }).unwrap_or((String::new(), DamageKind::Pierce));
                self.shots.push(Shot { id: Some(*id), who: *who, skill: *skill, look: act.0, from: [*x, *y], way: [*dx, *dy], speed: *speed, range: *range, born: now, ends: None, tint: heat(act.1) });
            }
            News::ShotEnds { id, x, y, hit } => {
                let Some(i) = self.shots.iter().position(|s| s.id == Some(*id)) else { return };
                let s = self.shots.remove(i);
                let wide = s.skill.get().acts.iter().find_map(|a| match a { Act::Shoot { burst, .. } if *burst > 0.0 => Some(*burst), _ => None });
                if let Some(r) = wide { self.burst(now, Burst::new(BurstKind::Explosion, *x, *y, 0.5, r)); self.noise("blast/small", Some([*x, *y]), 0.8, now) }
                else if !hit { self.burst(now, Burst::new(match &*s.look { "box" | "scrap" | "shelf" => BurstKind::Scrap, "glass" | "roots" => BurstKind::Glass, "water" => BurstKind::Splash, "bolt" | "ray" => BurstKind::Sparks, _ => BurstKind::Dust }, *x, *y, 1.0, 0.7)); if s.look == "bullet" || s.look == "tracer" { self.noise("gun/ricochet", Some([*x, *y]), 0.6, now) } }
            }
            News::Field { id, skill, x, y, radius, seconds } => {
                // The first word of a field may come again when one walks into view of it.
                self.fields.retain(|f| f.id != *id);
                self.fields.push(Field { id: *id, skill: *skill, at: [*x, *y], radius: *radius, born: now, until: now + f64::from(*seconds), foe: skill.get().class.is_none() });
                if field_look(*skill) == "fire" { self.stain(format!("scorch_{}", 1 + id % 4), [*x, *y], (radius / 1.6).clamp(0.6, 2.0), seconds + 30.0, now) }
            }
            News::FieldEnds { id } => {
                let sprung = self.fields.iter().find(|f| f.id == *id && f.until > now + 0.3 && f.skill.get().sound == "trap_set").map(|f| f.at);
                if let Some(at) = sprung { self.noise("trap/spring", Some(at), 1.0, now) }
                for f in &mut self.fields { if f.id == *id { f.until = f.until.min(now + 0.3) } }
            }
            News::Beam { who, skill, dx, dy, length, seconds, sweep } => {
                let (width, harm) = skill.get().acts.iter().find_map(|a| match a { Act::Beam { width, harm, .. } => Some((*width, *harm)), _ => None }).unwrap_or((0.3, DamageKind::Fire));
                self.rays.push(Ray { who: *who, skill: *skill, way: dy.atan2(*dx), length: *length, width, born: now, seconds: *seconds, sweep: sweep.to_radians(), harm });
            }
            News::Chain { skill, points } => {
                let _ = skill;
                for w in points.windows(2) { self.burst(now, Burst::new(BurstKind::Arc, w[0][0], w[0][1], 1.1, 1.0).to(w[1][0], w[1][1], 1.0)); self.arcs.push((now, [w[0][0], w[0][1], 1.1], [w[1][0], w[1][1], 1.0], 0.18)) }
                if let Some(p) = points.last() { self.noise("shock/hit", Some(*p), 0.8, now) }
            }
            News::Dies { who } => {
                if *who == me { self.noise("player/down", None, 1.0, now); self.shakes(0.15); return }
                let Some(b) = crowd.all.get_mut(who) else { return };
                if b.died.is_none() { b.died = Some(now) }
                let (at, tall, fam) = (b.at, b.height(), family(b));
                let name = b.monster().map_or(if b.hand() { "hand/down" } else { "human/die" }, |m| sound::beast(&m.get().id, Beast::Die));
                self.noise(name, Some(at), 1.0, now);
                self.noise("body/fall", Some(at), 0.7, now + 0.35);
                let to = [at[0] + b.knock[0], at[1] + b.knock[1], tall];
                let big = (tall / 1.6).clamp(0.7, 3.0);
                match fam {
                    Family::Stale => { for (k, s) in [(BurstKind::Scrap, 1.4), (BurstKind::Sparks, 1.6), (BurstKind::Oil, 1.2), (BurstKind::Smoke, 1.0)] { self.burst(now, Burst::new(k, at[0], at[1], tall * 0.5, s * big).to(to[0], to[1], to[2])) } self.stain(format!("oil_{}", 1 + who % 3), at, 0.6 * big, 60.0, now) }
                    Family::Glass => { self.burst(now, Burst::new(BurstKind::Glass, at[0], at[1], tall * 0.5, 2.0 * big).to(to[0], to[1], to[2])); self.burst(now, Burst::new(BurstKind::Spores, at[0], at[1], 0.6, big)) }
                    _ => { self.burst(now, Burst::new(BurstKind::Blood, at[0], at[1], tall * 0.5, 1.8 * big).to(to[0], to[1], to[2])); self.burst(now + 0.35, Burst::new(BurstKind::Dust, at[0], at[1], 0.05, big)); self.stain(format!("blood_{}", 1 + who % 3), at, 0.8 * big, 60.0, now + 0.4) }
                }
                if big > 1.8 { self.shakes(0.18) }
            }
            News::Rises { who } => { let Some((at, _)) = place(crowd, *who) else { return }; self.burst(now, Burst::new(BurstKind::Rise, at[0], at[1], 0.0, 1.0)); self.noise("player/rise", (*who != me).then_some(at), 1.0, now) }
            News::Level { who, .. } => {
                let Some((at, _)) = place(crowd, *who) else { return };
                self.burst(now, Burst::new(BurstKind::Rise, at[0], at[1], 0.0, 1.6));
                self.burst(now, Burst::new(BurstKind::Ring, at[0], at[1], 0.05, 3.0));
                self.noise("player/level", (*who != me).then_some(at), 1.0, now);
            }
            News::Burst { look, x, y, size } => {
                if let Some(k) = BurstKind::named(look) { self.burst(now, Burst::new(k, *x, *y, 0.4, *size)) }
                if sound::known(look) { self.noise(look, Some([*x, *y]), 0.9, now) }
            }
            News::Quest { done, .. } => self.noise(if *done { "ui/quest_done" } else { "ui/quest" }, None, 0.9, now),
            News::Took { who, item, cells, .. } => { let Some((at, _)) = place(crowd, *who) else { return }; self.noise(item.map_or(if *cells > 4 { "cell/many" } else { "cell/one" }, |i| crate::ears::pick(&i.get().id)), (*who != me).then_some(at), 0.8, now) }
            _ => {}
        }
    }

    /// Fills a scene with what goes on, and lets it age.
    pub fn draw(&mut self, scene: &mut Scene, crowd: &Crowd, map: &Map, me: Eid, here: Spot, now: f64, dt: f32) {
        let place = |id: Eid| if id == me { Some((here, 1.8)) } else { crowd.get(id).map(|b| (b.at, b.height())) };
        for i in 0..self.mine.len() { let (_, swing, at, done) = self.mine[i]; if !done && now >= swing.lands() { self.mine[i].3 = true; self.land(me, swing.skill, here, at, true, 1.8, now) } }
        self.mine.retain(|m| now - m.1.lands() < 1.2);
        self.hold.retain(|h| h.1 > now);

        for (_, b) in self.bursts.extract_if(.., |b| b.0 <= now) { scene.bursts.push(b) }
        let lamps = scene.lamps.len();

        for s in &mut self.shots {
            let far = ((now - s.born) as f32 * s.speed).min(s.range);
            let at = [s.from[0] + s.way[0] * far, s.from[1] + s.way[1] * far];
            // One's own shot stops where it meets a foe or a wall here, and waits for the server to say so.
            if s.who == me && s.ends.is_none() && (far >= s.range || !map.clear(at[0], at[1]) || crowd.all.values().any(|b| b.foe() && (b.at[0] - at[0]).hypot(b.at[1] - at[1]) < b.girth() + 0.15)) && !pierces(s.skill) { s.ends = Some(now) }
            if s.ends.is_some() { continue }
            fly(scene, s, at, far, now);
        }
        self.shots.retain(|s| (now - s.born) as f32 * s.speed < s.range + 0.5 && s.ends.is_none_or(|e| now - e < 1.0));

        for f in &self.fields {
            // Several of a kind on one place shine as one.
            let look = field_look(f.skill);
            let same = self.fields.iter().filter(|g| (g.at[0] - f.at[0]).hypot(g.at[1] - f.at[1]) < f.radius && field_look(g.skill) == look).count().max(1);
            field(scene, f, now, self.steady, self.bare() / same as f32)
        }
        self.fields.retain(|f| f.until > now);

        // Several at once must not bury the ground and the marks on it in light.
        let share = 1.0 / (self.rays.len().max(1) as f32).sqrt();
        for r in &self.rays {
            let Some((at, tall)) = place(r.who) else { continue };
            let t = ((now - r.born) as f32 / r.seconds).clamp(0.0, 1.0);
            let way = r.way + r.sweep * (t - 0.5);
            let (c, s) = (way.cos(), way.sin());
            let long = open(map, at, [c, s], r.length);
            let z = (tall * 0.6).min(2.4);
            let kind = match r.harm { DamageKind::Shock => BeamKind::Arc, DamageKind::Fire => BeamKind::Heat, _ => BeamKind::Laser };
            let color = heat(r.harm);
            // It begins in front of the hands or the lens, not inside the body.
            let hand = 0.2 + crowd.get(r.who).map_or(0.35, Body::girth) * 1.1;
            let person = crowd.get(r.who).is_some_and(|b| b.monster().is_none());
            // People hold what shoots at arm's length, a lance lower and an aerial at the shoulder.
            let from = if person { let far = hand + 0.3; [at[0] + c * far, at[1] + s * far, tall * if flames(r.skill) { 0.51 } else { 0.74 }] } else { [at[0] + c * hand, at[1] + s * hand, z] };
            let to = [at[0] + c * long, at[1] + s * long, z * 0.6];
            if flames(r.skill) {
                let left = r.seconds - (now - r.born) as f32;
                let (width, color) = if r.skill.get().sound.starts_with("flame") { (0.9, [1.0; 3]) } else { (0.35, [0.55, 0.8, 1.5]) };
                scene.beams.push(Beam { kind: BeamKind::Flame, from, to, width, color, power: (left / 0.15).clamp(0.0, 1.0) });
                continue;
            }
            scene.beams.push(Beam { kind, from, to, width: if kind == BeamKind::Arc { r.width.min(0.22) } else { r.width }, color, power: share.max(0.6) });
            for d in [0.3, 0.85] { let mut l = Lamp::new(at[0] + c * long * d, at[1] + s * long * d, 0.9, color, 3.6); (l.power, l.shadow, l.air) = (0.7 * share * self.bare(), 0.4, 0.1); scene.lamps.push(l) }
        }
        self.rays.retain(|r| ((now - r.born) as f32) < r.seconds);

        for (born, a, b, long) in &self.arcs { let k = 1.0 - (now - born) as f32 / long; scene.beams.push(Beam { kind: BeamKind::Arc, from: *a, to: *b, width: 0.12, color: [0.5, 0.75, 1.0], power: k.max(0.0) * 1.4 }) }
        self.arcs.retain(|a| ((now - a.0) as f32) < a.3);

        let mut under = false;
        for w in &self.warnings {
            let body = crowd.get(w.who).map_or(0.35, Body::girth);
            let foe = w.skill.get().class.is_none() && !crowd.get(w.who).is_some_and(|b| matches!(b.what, Intro::Helper { .. }) || b.has(Effect::Hacked));
            let t = (now - w.born) as f32 / w.seconds;
            let color = if foe { [1.0, 0.16, 0.05] } else { [0.25, 0.5, 0.7] };
            let from = place(w.who).map_or(w.from, |p| p.0);
            for (mut shape, at) in shapes(w.skill, from, w.at, body) {
                if let Shape::Line { length, aim, width } = &mut shape {
                    let (c, s) = (aim.cos(), aim.sin());
                    // A post in the middle does not stop what is wider than the post.
                    *length = [-0.4, 0.0, 0.4].map(|k| open(map, [at[0] - s * *width * k, at[1] + c * *width * k], [c, s], *length)).into_iter().fold(0.0, f32::max);
                }
                let covered = foe && covers(&shape, at, here);
                under |= covered && t < 1.0;
                let color = if covered { [1.0, 0.34, 0.1] } else { color };
                scene.marks.push(Mark { shape, x: at[0], y: at[1], color, fill: t.clamp(0.0, 1.0), fade: if t > 1.0 { (1.0 - (t - 1.0) * w.seconds / 0.18).max(0.0) } else { (t * w.seconds / 0.08).min(1.0) } * if foe { 1.0 } else { 0.5 } });
            }
        }
        self.under = under.then(|| self.under.unwrap_or(now));
        self.warnings.retain(|w| ((now - w.born) as f32) < w.seconds + 0.18 && (((now - w.born) as f32) < 0.05 || crowd.get(w.who).is_none_or(|b| b.died.is_none())));

        for (born, at, foe) in &self.clicks {
            let t = ((now - born) / 0.4) as f32;
            scene.marks.push(Mark { shape: Shape::Ring { radius: 0.42 - 0.26 * t }, x: at[0], y: at[1], color: if *foe { [1.0, 0.25, 0.1] } else { [0.95, 0.75, 0.4] }, fill: 0.0, fade: (1.0 - t).max(0.0) });
        }
        self.clicks.retain(|c| now - c.0 < 0.4);

        temper(&mut scene.lamps[lamps..], 1.4 * self.bare());

        self.stains.retain(|s| ((now - s.born) as f32) < s.lasts);
        self.shake *= (-dt * 9.0).exp();
        self.hurt *= (-dt * 2.6).exp();
        self.push = (self.push - dt).max(0.0);
    }

    /// Loops of fires and rays: a number that stays, a name, and where.
    pub fn beds(&self, crowd: &Crowd, me: Eid, here: Spot) -> Vec<(u64, &'static str, Spot)> {
        let mut out = vec![];
        for f in &self.fields { let name = match &*field_look(f.skill) { "fire" => "loop/flame", "poison" | "steam" | "smoke" | "spores" => "loop/gas", "arcs" => "loop/arc", _ => continue }; out.push((u64::from(f.id), name, f.at)) }
        for (i, r) in self.rays.iter().enumerate() { let at = if r.who == me { here } else { crowd.get(r.who).map_or(here, |b| b.at) }; if r.who != me { out.push((1 << 33 | i as u64, match r.harm { DamageKind::Shock => "loop/arc", DamageKind::Fire => "loop/flame", _ => "loop/beam" }, at)) } }
        out
    }
}

fn pierces(s: SkillId) -> bool { s.get().acts.iter().any(|a| matches!(a, Act::Shoot { pierce, .. } if *pierce > 0)) }
fn field_look(s: SkillId) -> String { fn find(acts: &[Act]) -> Option<String> { acts.iter().find_map(|a| match a { Act::Field { look, .. } | Act::Trap { look, .. } => Some(look.clone()), _ => None }) } find(&s.get().acts).unwrap_or_default() }

fn fly(scene: &mut Scene, s: &Shot, at: Spot, far: f32, now: f64) {
    let z = 1.05;
    let line = |long: f32| [at[0] - s.way[0] * long.min(far), at[1] - s.way[1] * long.min(far), z];
    let mut lamp = |color: Rgb, radius: f32, power: f32| { let mut l = Lamp::new(at[0], at[1], z, color, radius); (l.power, l.shadow) = (power, 0.3); scene.lamps.push(l) };
    let tip = [at[0], at[1], z];
    match &*s.look {
        "bullet" | "tracer" => { scene.beams.push(Beam { kind: BeamKind::Laser, from: line(1.5), to: tip, width: 0.045, color: [1.0, 0.8, 0.45], power: 1.3 }); lamp([1.0, 0.75, 0.4], 2.2, 0.5) }
        "bolt" => { scene.beams.push(Beam { kind: BeamKind::Arc, from: line(0.8), to: tip, width: 0.1, color: [0.5, 0.8, 1.0], power: 1.4 }); lamp([0.5, 0.8, 1.0], 3.0, 0.8) }
        "dart" => { scene.beams.push(Beam { kind: BeamKind::Laser, from: line(0.45), to: tip, width: 0.05, color: [0.7, 1.0, 0.45], power: 0.9 }); lamp([0.6, 1.0, 0.4], 1.6, 0.35) }
        "nail" => scene.beams.push(Beam { kind: BeamKind::Laser, from: line(0.5), to: tip, width: 0.04, color: [1.0, 0.55, 0.3], power: 1.0 }),
        "ray" => { scene.beams.push(Beam { kind: BeamKind::Heat, from: line(1.2), to: tip, width: 0.22, color: [1.0, 0.95, 0.8], power: 1.2 }); lamp([1.0, 0.95, 0.8], 4.0, 1.0) }
        "wave" => { for i in -2..=2 { let k = i as f32 * 0.42; let p = [at[0] - s.way[1] * k, at[1] + s.way[0] * k]; let mut e = Emitter::new(EmitterKind::Dust, p[0], p[1], 0.1, 0.5); e.seed = (i + 9) as u32 * 31; e.power = 1.6; scene.emitters.push(e) } scene.marks.push(Mark { shape: Shape::Cone { radius: 1.3, aim: s.way[1].atan2(s.way[0]), spread: 0.9 }, x: at[0] - s.way[0], y: at[1] - s.way[1], color: [0.9, 0.7, 0.4], fill: 1.0, fade: 0.35 }) }
        "hook" | "cable" | "arm" => { scene.beams.push(Beam { kind: BeamKind::Rope, from: [s.from[0], s.from[1], z], to: tip, width: 0.06, color: [0.5, 0.5, 0.5], power: 1.0 }); scene.beams.push(Beam { kind: BeamKind::Laser, from: line(0.25), to: tip, width: 0.06, color: [0.8, 0.75, 0.65], power: 0.6 }) }
        "water" => { let mut e = Emitter::new(EmitterKind::Steam, at[0], at[1], 0.6, 0.7); e.seed = s.id.unwrap_or(1); scene.emitters.push(e); scene.beams.push(Beam { kind: BeamKind::Laser, from: line(0.9), to: tip, width: 0.2, color: [0.35, 0.55, 0.55], power: 0.7 }) }
        "glass" | "roots" => { scene.beams.push(Beam { kind: BeamKind::Laser, from: line(0.55), to: tip, width: 0.08, color: [0.25, 0.95, 0.9], power: 1.0 }); lamp([0.25, 0.95, 0.9], 2.2, 0.5) }
        _ => lamp(s.tint, 1.8, 0.25),
    }
    let _ = now;
}

/// Shots that are things: the prop that flies, and its size.
pub fn thing(look: &str) -> Option<(&'static [&'static str], f32)> { match look { "box" => Some((&["parcels_1", "parcels_2", "parcels_3"], 0.5)), "scrap" => Some((&["tires_1", "crates_1", "trash_bags_1"], 0.45)), "shelf" => Some((&["rack_fallen_1", "rack_fallen_2"], 0.6)), _ => None } }

impl Show {
    /// Things in the air: prop names, place, height, size and turn of the seed.
    pub fn thrown(&self, now: f64) -> Vec<(&'static str, Spot, f32, f32, u32)> {
        self.shots.iter().filter(|s| s.ends.is_none()).filter_map(|s| {
            let (names, size) = thing(&s.look)?;
            let far = ((now - s.born) as f32 * s.speed).min(s.range);
            let n = s.id.unwrap_or(0);
            Some((names[n as usize % names.len()], [s.from[0] + s.way[0] * far, s.from[1] + s.way[1] * far], 0.7 + (far / s.range * std::f32::consts::PI).sin() * 0.8, size, n))
        }).collect()
    }
}

/// `bare` is the share of its light that it keeps.
fn field(scene: &mut Scene, f: &Field, now: f64, steady: bool, bare: f32) {
    let (age, left) = ((now - f.born) as f32, (f.until - now) as f32);
    let k = (age / 0.3).min(1.0) * (left / 0.6).clamp(0.0, 1.0);
    let look = field_look(f.skill);
    let spread = |scene: &mut Scene, kind: EmitterKind, n: u32, size: f32, light: f32| for i in 0..n {
        let (a, d) = (jolt(f.id.wrapping_mul(13) ^ i * 5) * TAU, f.radius * 0.92 * jolt(f.id ^ (i * 11 + 3)).sqrt());
        let mut e = Emitter::new(kind, f.at[0] + a.cos() * d, f.at[1] + a.sin() * d, 0.0, size * (0.7 + 0.6 * jolt(i ^ f.id)));
        (e.seed, e.power, e.light) = (f.id.wrapping_mul(31) ^ i, k, light);
        scene.emitters.push(e);
    };
    let area = f.radius * f.radius;
    let one = |scene: &mut Scene, kind: EmitterKind| { let mut e = Emitter::new(kind, f.at[0], f.at[1], 0.0, f.radius); (e.seed, e.power) = (f.id, k); e.light *= bare; scene.emitters.push(e) };
    let mut lamp = |color: Rgb, power: f32| { let mut l = Lamp::new(f.at[0], f.at[1], 0.7, color, f.radius * 2.2 + 2.0); (l.power, l.shadow) = (power * k * bare, 0.6); if look == "arcs" { l.air = 0.15 } scene.lamps.push(l) };
    match &*look {
        "fire" => { lamp([1.0, 0.45, 0.13], 1.3); spread(scene, EmitterKind::Fire, (area * 2.4) as u32 + 3, 0.8, 0.0) }
        "poison" => { lamp([0.5, 0.8, 0.2], 0.35); one(scene, EmitterKind::Poison) }
        "spores" => { lamp([0.3, 0.9, 0.85], 0.5); one(scene, EmitterKind::Spores) }
        "heal" => { lamp([0.45, 1.0, 0.6], 0.5); spread(scene, EmitterKind::Heal, area as u32 + 2, 0.8, 0.0) }
        "arcs" => { lamp([0.45, 0.7, 1.0], 0.7); one(scene, EmitterKind::Arcs) }
        "smoke" => spread(scene, EmitterKind::Smoke, area as u32 + 2, 1.2, 0.0),
        "steam" => spread(scene, EmitterKind::Steam, area as u32 + 2, 1.0, 0.0),
        "dust" => one(scene, EmitterKind::Dust),
        "wake" => spread(scene, EmitterKind::Wake, (area * 0.3) as u32 + 2, 1.4, 0.0),
        "rain" => { one(scene, EmitterKind::Poison); let n = (now * 24.0) as u32; for i in 0..2 { let s = n * 2 + i; let (a, d) = (jolt(s) * TAU, f.radius * jolt(s ^ 77).sqrt()); let p = [f.at[0] + a.cos() * d, f.at[1] + a.sin() * d]; scene.beams.push(Beam { kind: BeamKind::Laser, from: [p[0], p[1], 3.5], to: [p[0], p[1], 0.0], width: 0.02, color: [0.6, 0.9, 0.3], power: 0.5 * k }) } }
        "rounds" => { let n = (now * 11.0) as u32; let (a, d) = (jolt(n) * TAU, f.radius * jolt(n ^ 99).sqrt()); let p = [f.at[0] + a.cos() * d, f.at[1] + a.sin() * d]; if ((now * 11.0).fract() as f32) < 0.45 { scene.beams.push(Beam { kind: BeamKind::Laser, from: [p[0] - 2.0, p[1] + 2.0, 6.0], to: [p[0], p[1], 0.0], width: 0.04, color: [1.0, 0.8, 0.45], power: 1.2 }) } spread(scene, EmitterKind::Dust, 3, 1.0, 0.0) }
        "flare" => {
            let shiver = if steady { 1.0 } else { 0.86 + 0.09 * (now * 31.0).sin() as f32 + 0.05 * (now * 53.0).sin() as f32 };
            let mut l = Lamp::new(f.at[0], f.at[1], 0.35, [1.0, 0.13, 0.07], 14.0);
            (l.power, l.shadow) = (1.7 * k * shiver, 1.0);
            scene.lamps.push(l);
            scene.beams.push(Beam { kind: BeamKind::Laser, from: [f.at[0], f.at[1], 0.04], to: [f.at[0] + 0.12, f.at[1] - 0.05, 0.12], width: 0.03, color: [1.0, 0.72, 0.62], power: 2.4 * k * shiver });
            for (kind, z, size, power, tint) in [(EmitterKind::Fire, 0.1, 0.24, 1.0, [1.6, 0.6, 0.62]), (EmitterKind::Sparks, 0.12, 0.35, 0.9, [1.0; 3]), (EmitterKind::Smoke, 0.25, 0.4, 0.45, [1.0; 3])] { let mut e = Emitter::new(kind, f.at[0] + 0.12, f.at[1] - 0.05, z, size); (e.seed, e.power, e.light, e.tint) = (f.id ^ kind as u32, power * k, 0.0, tint); scene.emitters.push(e) }
        }
        "trap" => lamp([1.0, 0.3, 0.15], 0.15 + 0.15 * ((now * 5.0).sin() as f32).max(0.0)),
        other => if let Some(kind) = EmitterKind::named(other) { one(scene, kind) },
    }
    let color = if f.foe { [1.0, 0.2, 0.06] } else { match &*look { "heal" => [0.35, 0.9, 0.5], _ => [0.35, 0.55, 0.6] } };
    if look != "trap" { scene.marks.push(Mark { shape: Shape::Ring { radius: f.radius }, x: f.at[0], y: f.at[1], color, fill: 0.0, fade: 0.55 * k }) } else { scene.marks.push(Mark { shape: Shape::Ring { radius: 0.4 }, x: f.at[0], y: f.at[1], color: hex("#d08a3a"), fill: 0.0, fade: 0.6 }) }
}

//! Bouts: people who play well against what the real maps hold. They print how long a fight takes, who falls and to what.
//!
//! `cargo test -p ermo-world bosses_ -- --ignored --nocapture`. `RUNS=n`, `ONLY=van,burner`, `THREADS=n`, `CARE=0.85` (share of the
//! announced blows that a player heeds), `LAG=0.2` (seconds more until they see one) and `ERMO_TRY=<folder>` (another content) work on all of them.

use crate::body::{Body, Side, Stage};
use crate::cast::hostile;
use crate::mind::Mood;
use crate::path::size;
use crate::zone::Zone;
use crate::{BODY, Hand, Key, World};
use rules::chance::Dice;
use rules::content::{Act, Aim, Brain, ClassId, DamageKind, Effect, Family, Given, ItemId, ItemKind, MonsterId, Quality, SkillId, Slot, Stat, Who};
use rules::numbers::{grown, slot_of, stopped};
use rules::person::Stack;
use rules::wire::{Crew, Doing, Down, Eid, News, Place, Up};
use rules::{Character, Map, STEP, TICKS, dist};
use std::collections::BTreeMap;
use std::f32::consts::{FRAC_PI_4, FRAC_PI_8, PI, TAU};

// People as they are at a level.

/// How the four points of a level go, and which skills come first, each up to a rank.
const PLANS: [(&str, [f32; 4], &str); 6] = [
    ("warden", [1.6, 0.0, 1.8, 0.6], "ram:2 pull:1 plate:1 slam:3 hold:1 slam:5 rhythm:2 block:1 receipts:3 grid:3 receipts:5 rhythm:5 grid:5"),
    ("breaker", [2.4, 0.0, 1.2, 0.4], "drop:2 wave:1 scars:1 redline:2 weight:1 leap:3 through:2 rings:3 collapse:3 stubborn:2 through:5 weight:3 redline:3 collapse:5"),
    ("outrider", [0.0, 2.6, 0.8, 0.6], "mark:2 snare:1 hands:1 long:3 feet:1 back:1 hollow:2 volley:3 zone:3 hollow:5 night:3 long:5 zone:5"),
    ("operator", [0.0, 2.0, 0.7, 1.3], "arc:2 drone:1 contacts:1 hack:1 spare:1 arc:4 jam:1 short:2 live:3 grid:3 contacts:4 live:5 drone:3 short:4 grid:5"),
    ("burner", [0.0, 2.2, 1.0, 0.8], "pool:2 gas:1 jet:3 mixture:1 draft:2 residue:1 mixture:3 rain:3 flash:3 mixture:5 jet:5 rain:5 flash:5"),
    ("medic", [0.0, 1.8, 1.0, 1.2], "bottle:2 call:1 hands:1 effects:3 tolerance:1 rush:1 concentrate:2 line:3 raise:1 concentrate:4 bottle:4 effects:5 chain:3 line:5"),
];

/// Somebody of a class who has played up to a level: points and skills spent, gear that one has by then, medicine and cells.
fn grown_up(of: &str, level: u8, seed: u32) -> Character {
    let class = ClassId::find(of).unwrap();
    let (_, spread, plan) = PLANS.iter().find(|p| p.0 == of).unwrap();
    let mut c = Character::new(format!("P{seed}{of}"), class, 0, rules::content::MapId(0), [0.0; 2]);
    let mut dice = Dice::new(seed.wrapping_mul(77) + u32::from(level));
    c.level = level;
    for (a, more) in c.attributes.iter_mut().zip(spread) { *a += (more * f32::from(level - 1)).round() as u16 }
    let mut wishes: Vec<(SkillId, u8)> = plan.split(' ').map(|w| { let (s, r) = w.split_once(':').unwrap(); (SkillId::find(&format!("{of}_{s}")).unwrap_or_else(|| panic!("{of}_{s}")), r.parse().unwrap()) }).collect();
    wishes.extend(SkillId::all().filter(|s| s.get().class == Some(class) && s.get().ranks > 1).map(|s| (s, 5)));
    for l in 1..=level {
        let next = wishes.iter().find(|(s, top)| c.rank(*s) < *top && s.get().level <= l && s.get().needs.is_none_or(|n| c.rank(n) > 0)).map(|w| w.0);
        if let Some(s) = next { match c.skills.iter_mut().find(|k| k.0 == s) { Some(k) => k.1 += 1, None => c.skills.push((s, 1)) } }
    }
    for slot in Slot::ALL {
        let fits = |i: &ItemId| { let k = i.get(); slot_of(k.kind).is_some_and(|s| s == *slot || s == Slot::DeviceA && *slot == Slot::DeviceB) && !k.bound && k.tier < 5 && k.level <= level && econ::bag::suits(class, *i) };
        let Some(best) = ItemId::all().filter(fits).max_by_key(|i| (i.get().level, i.0)) else { continue };
        // The longer one has worn a kind of thing, the better a copy of it one has come by.
        let quality = match level - best.get().level { _ if env("PLAIN", 0) > 0 => Quality::Plain, 0..=1 => Quality::Plain, 2..=4 => Quality::Sound, 5..=8 => Quality::Fine, _ => Quality::Master };
        c.worn[*slot as usize] = Some(Stack { wear: 0, ..econ::make::found(best, quality, &mut dice) });
    }
    c.bag.fill(None);
    for (i, (id, count)) in physic(level).into_iter().enumerate() { c.bag[i] = Some(Stack::new(ItemId::find(id).unwrap(), count)) }
    econ::grow::heal(&mut c);
    c
}
/// What a careful person of a level carries.
fn physic(level: u8) -> [(&'static str, u16); 2] {
    [(match level { 0..=8 => "bandage", 9..=17 => "tincture", 18..=26 => "clinic_dose", _ => "keepsake_ampoule" }, 15), (match level { 0..=9 => "warm_cell", 10..=19 => "cell_pack", _ => "dense_cell" }, 10)]
}

// What a player sees coming.

enum Shape { Round { at: [f32; 2], r: f32 }, Wedge { at: [f32; 2], way: f32, half: f32, r: f32 }, Flies { at: [f32; 2], d: [f32; 2], speed: f32, long: f32, wide: f32 }, Turns { at: [f32; 2], from: f32, turn: f32, long: f32, wide: f32 } }
/// Something that will hurt between two moments from now, and the share of a life it takes: once, or in a second.
struct Threat { shape: Shape, from: f32, till: f32, takes: f32 }

fn turned(a: f32) -> f32 { (a + PI).rem_euclid(TAU) - PI }

impl Threat {
    fn meets(&self, p: [f32; 2], t: f32) -> bool {
        match self.shape {
            Shape::Round { at, r } => dist(p[0], p[1], at[0], at[1]) <= r + BODY,
            Shape::Wedge { at, way, half, r } => { let d = dist(p[0], p[1], at[0], at[1]); d <= r + BODY && turned((p[1] - at[1]).atan2(p[0] - at[0]) - way).abs() <= half + if d > BODY { (BODY / d).asin() } else { PI } }
            Shape::Flies { at, d, speed, long, wide } => {
                let gone = ((t - self.from) * speed).clamp(0.0, long);
                let along = ((p[0] - at[0]) * d[0] + (p[1] - at[1]) * d[1]).clamp((gone - speed * 0.06).max(0.0), (gone + speed * 0.06).min(long));
                dist(p[0], p[1], at[0] + d[0] * along, at[1] + d[1] * along) <= wide + BODY + 0.05
            }
            Shape::Turns { at, from, turn, long, wide } => { let a = from + turn * (t - self.from).max(0.0); let (u, v) = (p[0] - at[0], p[1] - at[1]); let along = u * a.cos() + v * a.sin(); along > -BODY && along < long + BODY && (u * a.sin() - v * a.cos()).abs() <= wide / 2.0 + BODY + 0.15 }
        }
    }
    /// What it takes from somebody on a way that is given in tenths of a second. Nothing touches them for the first `spare` seconds.
    fn cost(&self, way: &[[f32; 2]], spare: f32) -> f32 {
        let at = |t: f32| way[((t * 10.0).round() as usize).min(way.len() - 1)];
        let near = |t: f32| 1.0 - 0.12 * t.min(4.0);
        let step = 0.1;
        match self.shape {
            Shape::Flies { speed, long, .. } => {
                let mut t = self.from.max(spare).max(0.0);
                while t < (self.from + long / speed).min(3.0) { if self.meets(at(t), t) { return self.takes * near(t) } t += step / 2.0 }
                0.0
            }
            _ if self.till - self.from < 0.11 => if self.from >= spare && self.meets(at(self.from), self.from) { self.takes * near(self.from) } else { 0.0 },
            _ => { let (mut t, mut sum) = (self.from.max(spare).max(0.0), 0.0); while t < self.till.min(2.5) { if self.meets(at(t), t) { sum += self.takes * step * near(t) } t += step } sum }
        }
    }
}

fn soak(me: &Body, harm: DamageKind, level: u8) -> f32 { (1.0 - me.nums.resist[harm as usize]) * if matches!(harm, DamageKind::Blunt | DamageKind::Pierce) { 1.0 - stopped(me.nums.armor, level) } else { 1.0 } }

/// Reads what the acts of a blow that is under way will do.
fn foresee(b: &Body, me: &Body, z: &Zone, out: &mut Vec<Threat>) {
    let Some(d) = &b.deed else { return };
    let aimed = d.skill.get().aim;
    let share = |power: f32, harm: Option<DamageKind>| power * b.nums.might * soak(me, harm.unwrap_or(b.nums.harm), b.level) / me.top;
    let (dx, dy) = (d.aim[0] - b.x, d.aim[1] - b.y);
    let far = dx.hypot(dy);
    let (fx, fy) = rules::ahead(b.face);
    let way = if aimed != Aim::Own && far > 0.1 { dy.atan2(dx) } else { fy.atan2(fx) };
    let mut at = [b.x, b.y];
    let mut dashed = d.next > 0;
    let mut pulled = false;
    let mut t = match d.stage {
        Stage::Windup => d.left.max(0.0),
        Stage::Slide => { let Some(s) = &b.slide else { return }; if let Some(Act::Dash { power, .. }) = s.act { if *power > 0.0 { out.push(Threat { shape: Shape::Flies { at, d: [s.dx, s.dy], speed: s.speed, long: s.left, wide: b.r + 0.15 }, from: 0.0, till: s.left / s.speed, takes: share(*power, None) }) } } at = [at[0] + s.dx * s.left, at[1] + s.dy * s.left]; s.left / s.speed }
        Stage::Hold => b.ray.as_ref().map_or(0.0, |r| r.left),
        Stage::Recover => return,
    };
    for act in &d.acts[d.next..] {
        let aim = match aimed { _ if dashed => at, Aim::Own | Aim::Way => at, Aim::Point => d.aim, Aim::Target => d.target.and_then(|t| z.find(t)).map_or(d.aim, |t| [z.bodies[t].x, z.bodies[t].y]) };
        match act {
            Act::Strike { arc, reach, power, harm, .. } => out.push(Threat { shape: Shape::Wedge { at, way, half: arc.to_radians() / 2.0, r: reach + b.r }, from: t, till: t, takes: share(*power, *harm) }),
            Act::Shoot { speed, range, width, power, harm, count, spread, burst, .. } => {
                let n = f32::from(*count.max(&1));
                for i in 0..*count.max(&1) {
                    let turn = if *spread >= 360.0 { TAU * f32::from(i) / n } else if n > 1.0 { (f32::from(i) / (n - 1.0) - 0.5) * spread.to_radians() } else { 0.0 };
                    out.push(Threat { shape: Shape::Flies { at, d: [(way + turn).cos(), (way + turn).sin()], speed: *speed, long: *range, wide: width.max(burst * 0.5) }, from: t, till: t + range / speed, takes: share(*power, *harm) });
                }
            }
            Act::Blast { radius, delay, power, harm, gives, .. } => { let when = t + if pulled { delay.max(0.3) } else { *delay }; let worse = if gives.iter().any(|g| matches!(g.effect, Effect::Stun | Effect::Root)) { 0.08 } else { 0.0 }; out.push(Threat { shape: Shape::Round { at: aim, r: *radius }, from: when, till: when, takes: share(*power, *harm) + worse }) }
            Act::Field { radius, seconds, every, power, harm, who: Who::Foes, .. } => out.push(Threat { shape: Shape::Round { at: aim, r: *radius }, from: t, till: t + seconds, takes: (share(*power, *harm) / every).max(0.01) }),
            Act::Dash { distance, speed, power, .. } => {
                let long = match aimed { Aim::Point if *distance > 0.0 => distance.min(far), Aim::Target if *distance > 0.0 => distance.min(far), _ => distance.abs() };
                let back = if *distance < 0.0 { -1.0 } else { 1.0 };
                let dir = [way.cos() * back, way.sin() * back];
                if *power > 0.0 { out.push(Threat { shape: Shape::Flies { at, d: dir, speed: *speed, long, wide: b.r + 0.15 }, from: t, till: t + long / speed, takes: share(*power, None) }) }
                (at, dashed) = ([at[0] + dir[0] * long, at[1] + dir[1] * long], true);
                t += long / speed;
            }
            Act::Beam { length, width, seconds, power, harm, sweep, .. } => { let turn = sweep.to_radians(); out.push(Threat { shape: Shape::Turns { at, from: way - turn / 2.0, turn: turn / seconds.max(0.1), long: *length, wide: *width }, from: t, till: t + seconds, takes: share(*power, Some(*harm)) }); t += seconds }
            Act::Push { distance, .. } if *distance < 0.0 => pulled = true,
            _ => {}
        }
    }
}

// The player.

/// A blow that was announced: when it lands, from which step the player has understood it, and whether they saw it at all.
struct Watch { who: Eid, skill: SkillId, land: u32, from: u32, seen: bool }

struct Pilot {
    key: Key, eid: Eid, dice: Dice,
    /// Share of the announced blows that they heed.
    care: f32,
    /// Steps more than a quick player needs to see what a blow means.
    slow: u32,
    watch: Vec<Watch>,
    way: Option<f32>, path: Vec<[f32; 2]>, sought: u32,
    prey: Option<Eid>,
    drank: u32, pressed: BTreeMap<SkillId, u32>,
    seq: u32,
    /// Where the fight is, and how far from it one may go.
    home: Option<([f32; 2], f32)>,
    /// Where to go while there is nobody to fight.
    goal: Option<[f32; 2]>,
    /// Only clicks: no skill, no roll, no medicine.
    plain: bool,
}

const AHEAD: usize = 31;

impl Pilot {
    fn new(key: Key, eid: Eid, care: f32, seed: u32) -> Pilot { Pilot { key, eid, dice: Dice::new(seed), care, slow: (env("LAG", 0.0f32) * TICKS as f32) as u32, watch: vec![], way: None, path: vec![], sought: 0, prey: None, drank: 0, pressed: BTreeMap::new(), seq: 0, home: None, goal: None, plain: false } }

    /// Looks at who raises a hand. It takes a quarter of a second or more to see what it means.
    fn look(&mut self, z: &Zone, x: f32, y: f32) {
        for i in z.near(x, y, 26.0) {
            let b = &z.bodies[i];
            let Some(d) = b.deed.as_ref().filter(|d| b.side == Side::Wild && d.stage == Stage::Windup) else { continue };
            let land = z.now + (d.left / STEP).round().max(0.0) as u32;
            if self.watch.iter().any(|w| w.who == b.id && w.skill == d.skill && w.land.abs_diff(land) <= 3) { continue }
            let (from, seen) = (z.now + 4 + self.dice.below(5) as u32 + self.slow, self.dice.roll() < self.care);
            self.watch.push(Watch { who: b.id, skill: d.skill, land, from, seen });
        }
        self.watch.retain(|w| w.land + 30 * TICKS > z.now);
    }
    fn knows(&self, who: Eid, skill: SkillId, now: u32) -> bool { self.watch.iter().rev().find(|w| w.who == who && w.skill == skill).is_some_and(|w| w.from <= now && (w.seen || now > w.land + 10)) }

    fn threats(&self, z: &Zone, me: &Body) -> Vec<Threat> {
        let mut out = vec![];
        for i in z.near(me.x, me.y, 26.0) {
            let b = &z.bodies[i];
            if b.side != Side::Wild || !b.alive() { continue }
            if b.deed.as_ref().is_some_and(|d| self.knows(b.id, d.skill, z.now)) { foresee(b, me, z, &mut out) }
            if let Some(r) = &b.ray && let Act::Beam { length, width, power, harm, .. } = r.act { out.push(Threat { shape: Shape::Turns { at: [b.x, b.y], from: r.angle, turn: r.turn, long: *length, wide: *width }, from: 0.0, till: r.left, takes: power * b.nums.might * soak(me, *harm, b.level) / me.top }) }
        }
        let share = |blow: &crate::cast::Blow, power: f32, harm: Option<DamageKind>| power * blow.nums.might * soak(me, harm.unwrap_or(blow.nums.harm), blow.level) / me.top;
        for l in z.later.iter().filter(|l| l.blow.side == Side::Wild && self.knows(l.blow.by, l.blow.skill, z.now)) { if let Act::Blast { radius, power, harm, .. } = l.act { out.push(Threat { shape: Shape::Round { at: [l.x, l.y], r: *radius }, from: l.left, till: l.left, takes: share(&l.blow, *power, *harm) + 0.05 }) } }
        for g in z.grounds.iter().filter(|g| g.blow.side == Side::Wild) { if let Act::Field { every, power, harm, .. } = g.act { out.push(Threat { shape: Shape::Round { at: [g.x, g.y], r: g.radius }, from: 0.0, till: g.left, takes: (share(&g.blow, *power, *harm) / every).max(0.01) }) } }
        for s in z.shots.iter().filter(|s| s.blow.side == Side::Wild && self.knows(s.blow.by, s.blow.skill, z.now)) { if let Act::Shoot { speed, width, power, harm, burst, .. } = s.act { out.push(Threat { shape: Shape::Flies { at: [s.x, s.y], d: [s.dx, s.dy], speed: *speed, long: s.left, wide: width.max(burst * 0.5) }, from: 0.0, till: s.left / speed, takes: share(&s.blow, *power, *harm) }) } }
        out
    }

    /// One step of play.
    fn play(&mut self, w: &mut World) {
        let tick = w.tick;
        let Some((p, z, a)) = w.whose(self.key) else { return };
        let me = &z.bodies[a];
        if !me.alive() { return }
        self.look(z, me.x, me.y);
        if tick % 2 == 0 { if let Some(a) = self.way { self.go(w, a) } return }
        let (x, y) = (me.x, me.y);
        // Medicine and cells, as quickly as a finger finds the key.
        if tick % 5 == self.key % 5 && !self.plain {
            if me.share() < 0.5 && let Some(at) = World::medicine(&p.c, me.top - me.life) && w.rested(self.key, at) { self.drank += 1; w.tell(self.key, Up::Use { at }); return }
            if me.charge < me.full * 0.3 && let Some(i) = p.c.bag.iter().position(|s| s.as_ref().is_some_and(|s| s.item.get().kind == ItemKind::Consumable && s.item.get().effect.as_ref().is_some_and(|u| u.charge > 0.0 && u.life <= 0.0))) && w.rested(self.key, Place::Bag(i as u8)) { w.tell(self.key, Up::Use { at: Place::Bag(i as u8) }); return }
        }
        let threats = self.threats(z, me);
        // Whoever is on the ground comes before the fight, for the one who is nearest.
        let fallen = z.near(x, y, 24.0).into_iter().map(|i| &z.bodies[i]).filter(|q| q.person() && q.doing == Doing::Down && q.ends > 3.2).min_by(|a, b| a.far(x, y).total_cmp(&b.far(x, y)))
            .filter(|q| !z.bodies.iter().any(|o| o.person() && o.alive() && o.id != me.id && (o.far(q.x, q.y), o.id) < (me.far(q.x, q.y), me.id)));
        let wild = |i: &usize| { let q = &z.bodies[*i]; q.side == Side::Wild && q.alive() && !q.clings.has(Effect::Hidden) && self.home.is_none_or(|(h, far)| q.boss || q.far(h[0], h[1]) < far + 4.0) && q.mind.as_ref().is_some_and(|m| m.mood != Mood::Return) };
        let hunts = |i: &usize| z.bodies[*i].boss || z.bodies[*i].mind.as_ref().is_some_and(|m| m.mood == Mood::Hunt);
        // One pack after the other: who still sleeps is left alone while others are awake, and given a wide berth.
        let (awake, calm): (Vec<usize>, Vec<usize>) = z.near(x, y, 24.0).into_iter().filter(wild).partition(hunts);
        let foes: Vec<usize> = if awake.is_empty() { calm.iter().copied().filter(|&i| z.bodies[i].far(x, y) < 12.0).collect() } else { awake };
        let calm = if foes.iter().any(hunts) { calm } else { vec![] };
        let prey = foes.iter().copied().min_by(|&i, &j| self.liking(z, me, i).total_cmp(&self.liking(z, me, j)));
        self.prey = prey.map(|t| z.bodies[t].id);
        let long = p.sheet.reach;
        let ranged = long > 3.0;
        let pace = me.stride(true) / STEP * if z.map.heavy(x, y) { rules::numbers::MIRE } else { 1.0 };
        let held = me.stuck();
        // Where to stand: at the weapon's length, in sight, not among others, and not too far from where it is.
        let help = fallen.map(|q| [q.x, q.y]);
        let place = |q: [f32; 2]| {
            let mut cost = 0.0;
            if let Some(h) = help { return dist(q[0], q[1], h[0], h[1]) }
            if let (None, Some(g)) = (prey, self.goal) { cost += dist(q[0], q[1], g[0], g[1]) }
            if let Some(t) = prey {
                let t = &z.bodies[t];
                let gap = t.far(q[0], q[1]) - t.r - BODY;
                let (low, high) = if self.plain { (0.0, long * 0.8) } else if ranged { (long * 0.4, long * 0.8) } else { (0.0, long * 0.7) };
                cost += (gap - high).max(0.0) + (low - gap).max(0.0) * 0.6 + (-gap).max(0.0);
                if !z.map.sees(q[0], q[1], t.x, t.y) { cost += 2.0 }
            }
            if ranged && !self.plain { for &i in &foes { let f = &z.bodies[i]; cost += (3.0 - f.far(q[0], q[1]) + f.r).max(0.0) * 0.4 } }
            for &i in &calm { cost += (8.0 - z.bodies[i].far(q[0], q[1])).max(0.0) * 0.4 }
            if let Some((h, far)) = self.home { cost += (dist(q[0], q[1], h[0], h[1]) - far).max(0.0) * 2.0 }
            if z.safe(q[0], q[1]) || z.map.portals.iter().any(|p| rules::map::within(&p.area, q[0], q[1])) { cost += 30.0 }
            cost
        };
        let walk = |dir: Option<f32>, hold: f32| -> Vec<[f32; 2]> {
            let mut at = [x, y];
            (0..AHEAD).map(|i| { let was = at; if let Some(d) = dir { if i as f32 * 0.1 >= hold { let (u, v) = z.map.walk(at[0], at[1], d.cos() * pace * 0.1, d.sin() * pace * 0.1, BODY); at = [u, v] } } was }).collect()
        };
        let price = |way: &[[f32; 2]], spare: f32| threats.iter().map(|t| t.cost(way, spare)).sum::<f32>();
        let ways: Vec<Option<f32>> = std::iter::once(None).chain((0..16).map(|i| Some(i as f32 * FRAC_PI_8))).collect();
        let mut best = (f32::MAX, None, 0.0);
        for dir in &ways {
            let path = walk(*dir, 0.0);
            let hurt = price(&path, 0.0);
            let score = hurt * 100.0 + place(path[6]) + if *dir == self.way { -0.15 } else { 0.0 } + if dir.is_some() { 0.1 } else { 0.0 };
            if score < best.0 { best = (score, *dir, hurt) }
        }
        let (_, mut dir, hurt) = best;
        // Round what stands in the way.
        let goal = self.goal.filter(|g| prey.is_none() && dist(g[0], g[1], x, y) > 1.5);
        let target = help.or(goal).or_else(|| prey.filter(|&t| { let t = &z.bodies[t]; t.far(x, y) - t.r > long * 0.8 || !z.map.sees(x, y, t.x, t.y) }).map(|t| [z.bodies[t].x, z.bodies[t].y]));
        let around = hurt < 0.02 && target.is_some_and(|t| !z.ways.line([x, y], t, size(BODY)));
        // The roll: when one cannot walk out of it in time.
        let roll = SkillId::find("roll").unwrap();
        let mut out: Vec<Up> = vec![];
        if hurt > 0.04 && me.rest(roll, z.now) == 0.0 && me.charge >= roll.get().cost[0] && me.slide.is_none() && me.ray.is_none() && !me.clings.has(Effect::Stun) && !me.clings.has(Effect::Root) {
            let mut leap = (hurt - 0.03, None);
            for i in 0..8 {
                let a = i as f32 * FRAC_PI_4;
                let mut at = [x, y];
                let path: Vec<[f32; 2]> = (0..AHEAD).map(|i| { let was = at; if i < 3 { for _ in 0..3 { let (u, v) = z.map.walk(at[0], at[1], a.cos() * 0.39, a.sin() * 0.39, BODY); at = [u, v] } } was }).collect();
                let hurt = price(&path, 0.3) + place(path[4]) * 0.002;
                if hurt < leap.0 { leap = (hurt, Some(a)) }
            }
            if let Some(a) = leap.1 { out.push(Up::Do { skill: roll, x: x + a.cos() * 3.5, y: y + a.sin() * 3.5, target: None }) }
        }
        let raising = me.doing == Doing::Work;
        if out.is_empty() && !held && let Some(q) = fallen && q.far(x, y) < 2.2 {
            if hurt < 0.1 { dir = None; if !raising { out.push(Up::Touch { who: q.id }) } }
        } else if out.is_empty() && !raising && me.deed.is_none() && me.slide.is_none() && me.ray.is_none() && !me.clings.has(Effect::Stun) && let Some(t) = prey {
            let quick = (1.0 + p.sheet.get(Stat::AttackSpeed) + me.quick()).clamp(0.5, 2.5);
            let mut can = self.wishes(p, z, me, t, &foes, quick);
            let q = &z.bodies[t];
            let gap = q.far(x, y) - q.r - me.r;
            let strike = p.c.class.get().strike;
            if gap <= long * if ranged { 0.92 } else { 0.96 } && z.map.sees(x, y, q.x, q.y) && me.rest(strike, z.now) == 0.0 { can.push((strike, [q.x, q.y], Some(q.id), rules::numbers::beat(&p.sheet, strike, true, me.quick()).0)) }
            // Nobody begins a stroke that ends under a hammer.
            let fine = can.into_iter().find(|c| { let least = ways.iter().step_by(2).map(|d| price(&walk(*d, c.3 + 0.05), 0.0)).fold(f32::MAX, f32::min); least < hurt + 0.03 });
            if let Some((skill, at, target, _)) = fine { *self.pressed.entry(skill).or_default() += 1; out.push(Up::Do { skill, x: at[0], y: at[1], target }) }
        }
        let zone = p.zone;
        if around && let Some(to) = target {
            if self.path.is_empty() || tick > self.sought + 2 * TICKS { let (way, _) = w.zones[zone].ways.find([x, y], to, 0.8, size(BODY), 40_000, false); (self.path, self.sought) = (way, tick) }
            while self.path.len() > 1 && dist(self.path[0][0], self.path[0][1], x, y) < 0.4 { self.path.remove(0); }
            if let Some(p) = self.path.first() { dir = Some((p[1] - y).atan2(p[0] - x)) }
        } else { self.path.clear() }
        self.way = dir;
        for up in out { w.tell(self.key, up) }
        if let Some(a) = self.way { self.go(w, a) }
    }
    fn go(&mut self, w: &mut World, a: f32) { self.seq += 1; w.tell(self.key, Up::Step { seq: self.seq, dx: (a.cos() * 100.0) as i8, dy: (a.sin() * 100.0) as i8 }) }

    /// Whom to go for: the nearest, what is nearly down, and what a boss called before the boss.
    fn liking(&self, z: &Zone, me: &Body, i: usize) -> f32 { let q = &z.bodies[i]; q.far(me.x, me.y) - q.r + q.share() * 3.0 + if q.boss { 5.0 } else { 0.0 } - if self.prey == Some(q.id) { 2.0 } else { 0.0 } + if z.map.sees(me.x, me.y, q.x, q.y) { 0.0 } else { 6.0 } }

    /// The skills worth a press now, the best first: what each gives beyond the free strike for its charge.
    fn wishes(&self, p: &crate::people::Player, z: &Zone, me: &Body, t: usize, foes: &[usize], quick: f32) -> Vec<(SkillId, [f32; 2], Option<Eid>, f32)> {
        if self.plain || me.clings.has(Effect::Silence) { return vec![] }
        let (x, y, c, q) = (me.x, me.y, &p.c, &z.bodies[t]);
        let strike = c.class.get().strike;
        let gap = q.far(x, y) - q.r - me.r;
        let sees = z.map.sees(x, y, q.x, q.y);
        let hits = |q: &Body, harm: Option<DamageKind>| { let h = harm.unwrap_or(me.nums.harm); (1.0 - q.nums.resist[h as usize]) * if matches!(h, DamageKind::Blunt | DamageKind::Pierce) { 1.0 - stopped(q.nums.armor, me.level) } else { 1.0 } * (1.0 + me.nums.kinds[h as usize] / me.nums.might) };
        let free = strike.get().acts.iter().map(|a| match a { Act::Strike { power, gives, .. } | Act::Shoot { power, gives, .. } => power + wounds(gives), _ => 0.0 }).sum::<f32>() * quick * hits(q, None) * if gap <= p.sheet.reach { 1.0 } else { 0.3 };
        let mine = (me.nums.damage[0] + me.nums.damage[1]) / 2.0 * me.nums.speed * me.nums.might;
        // Seconds that the fight will still take.
        let friends: Vec<&Body> = z.near(x, y, 16.0).into_iter().map(|i| &z.bodies[i]).filter(|f| f.person() && f.alive()).collect();
        let long = foes.iter().map(|&i| z.bodies[i].life).sum::<f32>() / (mine * free.max(0.8) * friends.len() as f32).max(1.0);
        let worst = friends.iter().min_by(|a, b| a.share().total_cmp(&b.share())).copied().unwrap_or(me);
        let mut list: Vec<(f32, (SkillId, [f32; 2], Option<Eid>, f32))> = vec![];
        // `KEYS=n`: somebody who presses only the first so many.
        for &(s, rank) in c.skills.iter().filter(|s| !s.0.get().acts.is_empty()).take(env("KEYS", 99usize)) {
            let k = s.get();
            if k.acts.is_empty() || me.rest(s, z.now) > 0.0 { continue }
            let cost = k.cost[0] + k.cost[1] * f32::from(rank - 1);
            if me.charge < cost + 4.0 || me.clings.has(Effect::Root) && matches!(k.acts.first(), Some(Act::Dash { .. })) { continue }
            let harms = hostile(&k.acts);
            let up = |power: f32, more: f32| power + more * f32::from(rank - 1);
            let spots: Vec<([f32; 2], Option<Eid>)> = match k.aim { Aim::Own => vec![([x, y], None)], Aim::Way => vec![([q.x, q.y], Some(q.id))], Aim::Target if harms => vec![([q.x, q.y], Some(q.id))], Aim::Target => vec![([worst.x, worst.y], Some(worst.id))], Aim::Point => vec![([q.x, q.y], None), ([worst.x, worst.y], None)] };
            for (at, target) in spots {
                let off = dist(at[0], at[1], x, y);
                if k.aim != Aim::Own && harms && (gap > k.range * 0.95 || !sees) || matches!(k.aim, Aim::Point | Aim::Target) && off > k.range + 0.5 { continue }
                let mut now = at;
                let mut wide = 0.0f32;
                let mut value = 0.0;
                let round = |p: [f32; 2], r: f32| foes.iter().map(|&i| &z.bodies[i]).filter(move |f| f.far(p[0], p[1]) - f.r <= r).collect::<Vec<_>>();
                let mut acts: Vec<&Act> = vec![];
                for a in &k.acts { if let Act::Trap { acts: inner, .. } = a { acts.extend(inner) } else { acts.push(a) } }
                let (mut held, mut slid) = (0.0, false);
                for act in acts {
                    if k.aim == Aim::Way && !slid && matches!(act, Act::Blast { .. } | Act::Field { .. }) { now = [x, y] }
                    value += match act {
                        Act::Strike { reach, power, more, harm, gives, .. } => round([x, y], reach + me.r).iter().map(|f| (up(*power, *more) + wounds(gives)) * hits(f, *harm) + holds(gives, f)).sum::<f32>(),
                        Act::Shoot { power, more, harm, gives, count, spread, pierce, width, .. } => {
                            let meet = if *count > 1 { (1.0 + f32::from(*count - 1) * (2.0 * (q.r + width) / gap.max(1.0) / spread.to_radians()).min(1.0)).min(f32::from(*count)) } else { 1.0 };
                            let line = if *pierce > 0 { foes.iter().map(|&i| &z.bodies[i]).filter(|f| { let (u, v) = (q.x - x, q.y - y); let l = u.hypot(v).max(0.1); ((f.x - x) * v - (f.y - y) * u).abs() / l < f.r + width && (f.x - x) * u + (f.y - y) * v > 0.0 && f.far(x, y) < k.range }).count().max(1) as f32 } else { 1.0 };
                            ((up(*power, *more) + wounds(gives)) * hits(q, *harm) + holds(gives, q)) * meet * line
                        }
                        Act::Blast { radius, power, more, harm, gives, .. } => round(now, radius.max(wide)).iter().map(|f| (up(*power, *more) + wounds(gives)) * hits(f, *harm) + holds(gives, f)).sum::<f32>(),
                        Act::Field { radius, seconds, every, power, more, harm, gives, who, heals, .. } => {
                            let stay = |f: &Body| if f.nums.pace[1] == 0.0 { 0.95 } else if f.boss || f.nums.pace[1] < 2.5 { 0.7 } else { 0.45 };
                            if *who == Who::Foes { round(now, *radius).iter().map(|f| ((up(*power, *more) * hits(f, *harm)) * seconds.min(long) / every + holds(gives, f)) * stay(f)).sum::<f32>() }
                            else { friends.iter().filter(|f| f.far(now[0], now[1]) < *radius).map(|f| if *heals > 0.0 && f.share() < 0.75 { up(*heals, *more) * seconds / every * 25.0 } else if !gives.is_empty() && f.calm < 40 { 0.6 } else { 0.0 }).sum::<f32>() }
                        }
                        Act::Dash { distance, power, more, gives, .. } => {
                            slid = true;
                            if *distance > 0.0 { let l = off.max(0.1); let go = distance.min(l); now = if k.aim == Aim::Point { at } else { [x + (at[0] - x) / l * go, y + (at[1] - y) / l * go] } }
                            if *power > 0.0 { (up(*power, *more) + wounds(gives)) * hits(q, None) + holds(gives, q) + 0.4 } else if *distance < 0.0 { if gap < 2.5 { 1.0 } else { -2.0 } } else { 0.0 }
                        }
                        Act::Heal { amount, more, radius, who } => if *amount < 0.0 { if me.share() < 0.4 { -50.0 } else { -1.0 } } else {
                            let list: Vec<&&Body> = friends.iter().filter(|f| if *radius > 0.0 && *who == Who::Friends { f.far(x, y) < *radius } else { f.id == worst.id }).collect();
                            list.iter().map(|f| if f.share() < 0.65 { up(*amount, *more) * 40.0 } else { 0.0 }).sum::<f32>()
                        },
                        Act::Give { gives, more, radius, who } => gives.iter().map(|g| {
                            let power = if g.power > 0.0 || *more > 0.0 { g.power + more * f32::from(rank - 1) } else { 0.2 };
                            let span = g.seconds.min(long);
                            let to = match who { Who::Me => 1.0, Who::Friends => friends.iter().filter(|f| f.far(x, y) <= radius.max(0.5)).count() as f32, Who::Foes => 0.0 };
                            match (who, g.effect) {
                                (Who::Foes, Effect::Marked | Effect::Exposed) => if q.clings.has(g.effect) { 0.0 } else { power * span * friends.len() as f32 },
                                (Who::Foes, Effect::Taunted) => if friends.len() > 1 { round([x, y], *radius).iter().filter(|f| f.mind.as_ref().is_some_and(|m| m.target.is_some_and(|t| t != me.id))).count() as f32 * 1.5 } else { 0.0 },
                                (Who::Foes, _) => holds(std::slice::from_ref(g), q),
                                (_, Effect::Fury) => power * span * free * to,
                                (_, Effect::Haste) => power * span * free * to * 0.8,
                                (_, Effect::Guard | Effect::Shield) if worst.calm < 60 && worst.share() < 0.8 => power * g.seconds * to,
                                _ => 0.0,
                            }
                        }).sum::<f32>(),
                        Act::Push { distance, radius } => { if *distance < 0.0 { wide = *radius * 0.7 } 0.0 }
                        Act::Chain { jumps, range, power, more, harm, gives } => { let others = round([q.x, q.y], *range).len().saturating_sub(1).min(*jumps as usize); (up(*power, *more) + holds(gives, q)) * hits(q, Some(*harm)) * (1.0 + 0.8 * others as f32) }
                        Act::Beam { seconds, power, more, harm, .. } => { held += seconds; up(*power, *more) * seconds * 0.85 * hits(q, Some(*harm)) }
                        Act::Summon { monster, seconds, .. } => if z.bodies.iter().any(|b| b.alive() && b.kind() == Some(*monster) && b.mind.as_ref().is_some_and(|m| m.owner.is_some_and(|o| o.0 == me.id))) { -20.0 } else {
                            let m = monster.get();
                            let beat = m.skills.first().map_or(0.0, |t| { let s = t.skill.get(); s.acts.iter().map(|a| if let Act::Shoot { power, .. } = a { *power } else { 0.0 }).sum::<f32>() / (s.rest.max(s.windup + s.recover) + 0.6) });
                            grown(beat, me.level) * (1.0 + 0.15 * f32::from(rank - 1)) * seconds.min(long) * hits(q, Some(DamageKind::Shock)) / mine
                        },
                        Act::Hack { .. } => if q.family == Family::Stale && !q.boss && q.level <= me.level + 2 && q.mind.as_ref().is_some_and(|m| m.named.is_none() && !m.called) && foes.len() > 1 { q.life / mine + 3.0 } else { 0.0 },
                        Act::Raise { radius, .. } => z.near(x, y, *radius).into_iter().filter(|&i| z.bodies[i].person() && z.bodies[i].doing == Doing::Down).count() as f32 * 60.0,
                        Act::Trap { .. } => 0.0,
                    };
                }
                let time = (k.windup + k.recover) / quick + held;
                // A crew mends each other in the middle of a fight, and so does somebody alone.
                let gain = value - free * time;
                if gain > 0.3 { list.push((gain / (cost + 8.0), (s, at, target, k.windup / quick + held))) }
            }
        }
        list.sort_by(|a, b| b.0.total_cmp(&a.0));
        list.into_iter().map(|l| l.1).collect()
    }
}
/// What burns, poisons and bleeds afterwards, in seconds of the weapon.
fn wounds(gives: &[Given]) -> f32 { gives.iter().filter(|g| matches!(g.effect, Effect::Burn | Effect::Poison | Effect::Bleed)).map(|g| g.power * g.seconds * 0.7).sum() }
/// What it is worth to hinder somebody.
fn holds(gives: &[Given], f: &Body) -> f32 {
    gives.iter().map(|g| match g.effect { Effect::Stun if !f.boss => g.seconds * 0.8, Effect::Root if !f.boss => g.seconds * 0.3, Effect::Weak | Effect::Slow | Effect::Chill | Effect::Silence => if f.clings.has(g.effect) { 0.0 } else { 0.25 }, Effect::Exposed | Effect::Marked | Effect::Shocked => if f.clings.has(g.effect) { 0.0 } else { g.power * g.seconds }, _ => 0.0 }).sum()
}

// The bout.

#[derive(Default, Clone)]
struct Told {
    won: bool, seconds: f32, /** Share of life left, of all who began. */ life: f32, /** The least that anybody had. */ least: f32, drank: u32, fell: u32, mended: u32,
    /// What brought people down, and what hurt them, in shares of a life.
    bane: BTreeMap<String, u32>, hurt: BTreeMap<String, f32>,
    pressed: BTreeMap<String, u32>, dealt: BTreeMap<String, f32>,
    /// How often each skill of a creature landed.
    landed: BTreeMap<String, u32>,
    /// Seconds in which a creature hunted, or the boss when there is one, and in which it did nothing at all while it could.
    hunted: f32, idle: f32, most: usize,
}

fn env<T: std::str::FromStr>(name: &str, or: T) -> T { std::env::var(name).ok().and_then(|v| v.parse().ok()).unwrap_or(or) }
fn only(name: &str) -> bool { std::env::var("ONLY").map_or(true, |o| { let of = |x: &&str| PLANS.iter().any(|p| p.0 == *x); let list: Vec<&str> = o.split(',').collect(); let mine: Vec<&&str> = list.iter().filter(|x| of(x) == of(&name)).collect(); mine.is_empty() || mine.contains(&&name) }) }
fn real(which: &str) -> Option<Map> { Map::read(&std::fs::read_to_string(format!("{}/../maps/out/{which}.json", env!("CARGO_MANIFEST_DIR"))).ok()?).ok() }

/// Does the jobs on a few threads and gives back what came of them, in order.
fn each<T: Sync, R: Send>(jobs: &[T], f: impl Fn(&T) -> R + Sync) -> Vec<R> {
    let next = std::sync::atomic::AtomicUsize::new(0);
    let mut all: Vec<(usize, R)> = std::thread::scope(|s| {
        let hands: Vec<_> = (0..env("THREADS", 2usize)).map(|_| s.spawn(|| { let mut out = vec![]; loop { let n = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); let Some(j) = jobs.get(n) else { return out }; out.push((n, f(j))) } })).collect();
        hands.into_iter().flat_map(|h| h.join().unwrap()).collect()
    });
    all.sort_by_key(|r| r.0);
    all.into_iter().map(|r| r.1).collect()
}

struct Bout { w: World, now: u64, pilots: Vec<Pilot> }

impl Bout {
    fn new(map: &Map, seed: u64) -> Bout { let mut w = World::new(vec![map.clone()], None, seed, 1_000); w.set_hour(12.0 * 3600.0); Bout { w, now: 1_000, pilots: vec![] } }
    fn step(&mut self) -> Vec<(Key, Down)> { self.now += u64::from(self.w.tick % TICKS == 0); self.w.step(self.now); self.w.take() }
    /// Puts a crew near a point and lets it settle.
    fn bring(&mut self, crew: &[&str], level: u8, at: [f32; 2], seed: u32) {
        let map = self.w.zones[0].map.id;
        for (i, of) in crew.iter().enumerate() {
            let mut c = grown_up(of, level, seed * 7 + i as u32);
            c.name = format!("P{i}");
            let near = self.w.zones[0].ways.nearest([at[0] + (i % 2) as f32 * 1.2, at[1] + (i / 2) as f32 * 1.2], size(BODY), 8).unwrap_or(at);
            (c.map, c.home, c.at) = (map, map, near);
            let key = self.w.enter(c, Hand::Person);
            let eid = self.w.people[&key].eid;
            self.pilots.push(Pilot::new(key, eid, env("CARE", 0.85), seed * 31 + i as u32));
        }
        for i in 1..self.pilots.len() { let (a, b) = (self.pilots[0].key, self.pilots[i].key); self.w.tell(a, Up::Crew(Crew::Invite { name: format!("p{i}") })); self.w.tell(b, Up::Crew(Crew::Accept)) }
        self.step();
    }
    /// Takes away the creatures around a point. They come back as the map says.
    fn clear(&mut self, at: [f32; 2], r: f32, but: impl Fn(&Body) -> bool) {
        let z = &mut self.w.zones[0];
        let mut dens = vec![];
        for b in z.bodies.iter_mut().filter(|b| !but(b) && b.far(at[0], at[1]) < r) { if let Some(m) = &mut b.mind { dens.extend(m.den.take()); b.gone = true } }
        for d in dens { z.grieve(d) }
    }
    /// Fights until `over` says so, everybody is down or the time is up.
    fn fight(&mut self, limit: f32, mut over: impl FnMut(&Zone) -> bool) -> Told {
        let mut told = Told { least: 1.0, ..Told::default() };
        let mut out: Vec<bool> = vec![false; self.pilots.len()];
        let mut top: BTreeMap<Eid, f32> = BTreeMap::new();
        let steps = (limit * TICKS as f32) as u32;
        for t in 0..steps {
            for p in &mut self.pilots { p.play(&mut self.w) }
            let said = self.step();
            for (k, d) in &said { if *k == self.pilots[0].key && let Down::News(list) = d { for n in list { if let News::Lands { who, skill, .. } = n && skill.get().class.is_none() && !self.pilots.iter().any(|p| p.eid == *who) { *told.landed.entry(skill.get().id.clone()).or_default() += 1 } } } }
            let z = &mut self.w.zones[0];
            for (by, to, skill, amount) in std::mem::take(&mut z.ledger) {
                let name = skill.map_or_else(|| "wounds".to_string(), |s| s.get().id.clone());
                if let Some(p) = self.pilots.iter().find(|p| p.eid == to) { if let Some(i) = z.find(to) { *told.hurt.entry(name.clone()).or_default() += amount / z.bodies[i].top; if z.bodies[i].doing == Doing::Down && !out[(p.key - self.pilots[0].key) as usize] { *told.bane.entry(name).or_default() += 1; told.fell += 1; out[(p.key - self.pilots[0].key) as usize] = true } } }
                else if self.pilots.iter().any(|p| p.eid == by) || z.find(by).is_some_and(|i| z.bodies[i].side == Side::People) { *told.dealt.entry(name).or_default() += amount }
            }
            for (i, p) in self.pilots.iter().enumerate() { if let Some(b) = z.find(p.eid).map(|a| &z.bodies[a]) { if b.alive() { out[i] = false; told.least = told.least.min(b.share()) } } }
            let mut awake = 0;
            let boss = z.bodies.iter().any(|b| b.boss && b.alive() && b.mind.as_ref().is_some_and(|m| m.mood == Mood::Hunt));
            for b in z.bodies.iter().filter(|b| b.side == Side::Wild && b.alive()) {
                let Some(m) = &b.mind else { continue };
                if b.boss { let was = top.insert(b.id, b.life).unwrap_or(b.life); if self.pilots.len() == 1 && b.life > was + b.top * 0.02 { told.mended += 1 } }
                if m.mood != Mood::Hunt { continue }
                awake += 1;
                if boss && !b.boss { continue }
                told.hunted += STEP;
                if b.deed.is_none() && b.slide.is_none() && b.ray.is_none() && b.doing == Doing::Stand && !b.clings.has(Effect::Stun) && !b.clings.has(Effect::Root) { told.idle += STEP }
            }
            told.most = told.most.max(awake);
            told.seconds = t as f32 * STEP;
            if t % (5 * TICKS) == 0 && env("TRACE", 0) > 0 {
                for p in &self.pilots { if let Some(b) = z.find(p.eid).map(|a| &z.bodies[a]) { print!("{:4.0} me {:.1},{:.1} {:?} life {:.2} charge {:.0} way {:?} | ", told.seconds, b.x, b.y, b.doing, b.share(), b.charge, p.way.map(|w| (w * 100.0).round() / 100.0)) } }
                for b in z.bodies.iter().filter(|b| b.side == Side::Wild && b.alive() && b.mind.as_ref().is_some_and(|m| b.boss || m.mood == Mood::Hunt)) { let m = b.mind.as_ref().unwrap(); print!("{} {:.1},{:.1} {:?} {:?} {:.2} {} ", m.kind.get().id, b.x, b.y, m.mood, b.doing, b.share(), b.deed.as_ref().map_or("", |d| &d.skill.get().id)) }
                println!();
            }
            if over(z) { told.won = true; break }
            // Alone and down, or everybody down or gone home.
            if self.pilots.iter().all(|p| self.w.people.get(&p.key).is_none_or(|q| { let z = &self.w.zones[q.zone]; q.eid != p.eid || z.find(p.eid).is_none_or(|i| !z.bodies[i].alive()) })) { break }
        }
        let z = &self.w.zones[0];
        told.life = self.pilots.iter().map(|p| z.find(p.eid).map_or(0.0, |i| z.bodies[i].share())).sum::<f32>() / self.pilots.len().max(1) as f32;
        for p in &self.pilots { told.drank += p.drank; for (s, n) in &p.pressed { *told.pressed.entry(s.get().id.clone()).or_default() += n } }
        told
    }
}

/// A point on the way from the start of the map, so many meters before a place.
fn before(z: &mut Zone, at: [f32; 2], far: f32) -> [f32; 2] {
    let from = z.map.start;
    let (way, _) = z.ways.find(from, at, 3.0, size(BODY), 400_000, false);
    way.iter().rev().copied().find(|p| dist(p[0], p[1], at[0], at[1]) >= far).or_else(|| z.ways.nearest([at[0] - far, at[1]], size(BODY), 12)).unwrap_or(from)
}

fn most(m: &BTreeMap<String, f32>, n: usize, whole: f32) -> String { let mut l: Vec<_> = m.iter().collect(); l.sort_by(|a, b| b.1.total_cmp(a.1)); l.iter().take(n).map(|(k, v)| format!("{k} {:.0}%", **v / whole.max(0.001) * 100.0)).collect::<Vec<_>>().join(", ") }
fn sum<'a, V: Copy + std::ops::AddAssign + Default + 'a>(l: &[Told], f: impl Fn(&Told) -> &BTreeMap<String, V>) -> BTreeMap<String, V> { let mut all = BTreeMap::new(); for t in l { for (k, v) in f(t) { *all.entry(k.clone()).or_default() += *v } } all }

/// One row: wins, seconds of the won ones, life left, the least, medicine, and what hurt.
fn row(l: &[Told]) -> String {
    let n = l.len() as f32;
    let won: Vec<&Told> = l.iter().filter(|t| t.won).collect();
    let mean = |l: &[&Told], f: &dyn Fn(&Told) -> f32| if l.is_empty() { f32::NAN } else { l.iter().map(|t| f(t)).sum::<f32>() / l.len() as f32 };
    let all: Vec<&Told> = l.iter().collect();
    let lost: Vec<&Told> = l.iter().filter(|t| !t.won).collect();
    let hurt = sum(l, |t| &t.hurt);
    format!("won {:3.0}% in {:3.0} s, life {:3.0}%, least {:3.0}%, drank {:4.1}, fell {:.1}, lost after {:3.0} s, idle {:2.0}%, mended {}; lives lost {:.1}: {}; brought down by {:?}", won.len() as f32 / n * 100.0, mean(&won, &|t| t.seconds), mean(&won, &|t| t.life) * 100.0, mean(&won, &|t| t.least) * 100.0, mean(&all, &|t| t.drank as f32), mean(&all, &|t| t.fell as f32),
        mean(&lost, &|t| t.seconds), all.iter().map(|t| t.idle).sum::<f32>() / all.iter().map(|t| t.hunted).sum::<f32>().max(0.1) * 100.0, all.iter().map(|t| t.mended).sum::<u32>(), hurt.values().sum::<f32>() / n, most(&hurt, 5, hurt.values().sum()), sum(l, |t| &t.bane))
}

const BOSSES: [(&str, &str); 7] = [("van", "verge"), ("foreman", "cinder"), ("pumpsix", "lowwater"), ("shiftlead", "fulfilment"), ("noon", "white"), ("orchard", "glasswood"), ("lossadjuster", "choir")];

fn against(map: &Map, boss: MonsterId, crew: &[&str], level: u8, seed: u32) -> Told {
    let mut b = Bout::new(map, u64::from(seed) * 7919 + 3);
    let i = b.w.zones[0].bodies.iter().position(|b| b.kind() == Some(boss)).expect("a boss on its map");
    let (home, r) = (b.w.zones[0].bodies[i].mind.as_ref().unwrap().home, b.w.zones[0].bodies[i].r);
    let id = b.w.zones[0].bodies[i].id;
    let at = before(&mut b.w.zones[0], home, 15.0 + r);
    // `KEEP=1` leaves the neighbours of the boss where they are.
    if env("KEEP", 0) == 0 { b.clear(home, 45.0, |b| b.boss) }
    b.bring(crew, level, at, seed);
    for p in &mut b.pilots { (p.home, p.goal) = (Some((home, 19.0)), Some(home)) }
    b.fight(env("LIMIT", 600.0), |z| z.find(id).is_none_or(|i| !z.bodies[i].alive()))
}

/// Every boss on its map against each class, alone and as a crew of three. `LEVELS=n` puts people so many levels above the boss.
#[test]
#[ignore = "prints a table"]
fn bosses_fight() {
    let (runs, more) = (env("RUNS", 10u32), env("LEVELS", 0i32));
    rules::content();
    let crews: Vec<usize> = std::env::var("CREWS").ok().map_or(vec![1, 3], |c| c.split(',').filter_map(|n| n.parse().ok()).collect());
    for (boss, map) in BOSSES {
        if !only(boss) { continue }
        let Some(map) = real(map) else { println!("{boss}: the map is not there"); continue };
        let kind = MonsterId::find(boss).unwrap();
        let level = (i32::from(kind.get().level[0]) + more).clamp(1, 30) as u8;
        for &n in &crews {
            let mut whole = vec![];
            for (i, of) in PLANS.iter().enumerate() {
                if !only(of.0) { continue }
                // Everybody meets different others: the next, and the one after the one after that.
                let crew: Vec<&str> = [0, 1, 3, 5, 2, 4].iter().take(n).map(|k| PLANS[(i + k) % 6].0).collect();
                let l = each(&(0..runs).collect::<Vec<_>>(), |s| against(&map, kind, &crew, level, *s + 1 + env("SEED", 0)));
                println!("{boss:12} L{level:2} {:24} {}", crew.join("+"), row(&l));
                if env("SKILLS", 0) > 0 { let p = sum(&l, |t| &t.pressed); let d = sum(&l, |t| &t.dealt); println!("    presses a fight: {}; damage: {}", p.iter().map(|(k, v)| format!("{k} {:.1}", *v as f32 / runs as f32)).collect::<Vec<_>>().join(", "), most(&d, 12, d.values().sum())) }
                whole.extend(l);
            }
            let secs = whole.iter().map(|t| t.seconds).sum::<f32>();
            println!("{boss:12} L{level:2} {:24} {}\n    landed a minute: {}", format!("all, {n} at once"), row(&whole), sum(&whole, |t| &t.landed).iter().map(|(k, v)| format!("{k} {:.1}", *v as f32 / secs * 60.0)).collect::<Vec<_>>().join(", "));
        }
    }
}

const FIELDS: [&str; 7] = ["verge", "cinder", "lowwater", "fulfilment", "white", "glasswood", "choir"];

/// Each den of the real maps against each class at its level: the group that lives there, with whoever hears it. `ONLY` takes maps too.
#[test]
#[ignore = "prints a table"]
fn packs_fight() {
    let runs = env("RUNS", 4u32);
    rules::content();
    for name in FIELDS {
        if std::env::var("MAP").is_ok_and(|m| !m.split(',').any(|m| m == name)) { continue }
        let Some(map) = real(name) else { continue };
        for (d, s) in map.spawns.iter().enumerate() {
            let kind = s.monster.get();
            if kind.brain == Brain::Boss || !only(&kind.id) || std::env::var("DEN").is_ok_and(|n| !n.split(',').any(|n| n.parse() == Ok(d))) { continue }
            let span = s.level.unwrap_or(kind.level);
            let level = (span[0] + span[1]).div_ceil(2);
            let mut cells = vec![];
            let mut whole = vec![];
            for of in PLANS.iter().filter(|p| only(p.0)) {
                let l = each(&(0..runs).collect::<Vec<_>>(), |seed| {
                    let mut b = Bout::new(&map, u64::from(*seed) * 7919 + d as u64 * 31 + 5);
                    let z = &mut b.w.zones[0];
                    let group: Vec<Eid> = z.bodies.iter().filter(|b| b.mind.as_ref().is_some_and(|m| m.den == Some((d, 0)))).map(|b| b.id).collect();
                    let Some(home) = group.first().and_then(|g| z.find(*g)).map(|i| z.bodies[i].mind.as_ref().unwrap().home) else { return Told::default() };
                    let at = before(z, home, 15.0);
                    b.bring(&[of.0], level, at, seed + 1);
                    let me = b.pilots[0].eid;
                    (b.pilots[0].goal, b.pilots[0].home) = (Some(home), Some((home, 16.0)));
                    let mut calm = 0;
                    b.fight(180.0, |z| { let busy = z.bodies.iter().any(|b| b.side == Side::Wild && b.alive() && b.mind.as_ref().is_some_and(|m| m.mood == Mood::Hunt && m.target == Some(me))); let left = group.iter().any(|g| z.find(*g).is_some_and(|i| z.bodies[i].alive())); calm = if busy || left { 0 } else { calm + 1 }; calm > 3 * TICKS })
                });
                cells.push(format!("{} {:3.0}% {:3.0}s {:.1}", &of.0[..3], l.iter().filter(|t| t.won).count() as f32 / l.len() as f32 * 100.0, l.iter().map(|t| t.seconds).sum::<f32>() / l.len() as f32, l.iter().map(|t| t.hurt.values().sum::<f32>()).sum::<f32>() / l.len() as f32));
                whole.extend(l);
            }
            let secs = whole.iter().map(|t| t.seconds).sum::<f32>();
            println!("{name} {d:2} {:11} {}x{:?} L{level:2} | {} | awake {:.1}, idle {:2.0}%, landed a minute {}", kind.id, s.count, s.pack, cells.join(" | "), whole.iter().map(|t| t.most as f32).sum::<f32>() / whole.len() as f32, whole.iter().map(|t| t.idle).sum::<f32>() / whole.iter().map(|t| t.hunted).sum::<f32>().max(0.1) * 100.0,
                sum(&whole, |t| &t.landed).iter().map(|(k, v)| format!("{k} {:.1}", *v as f32 / secs * 60.0)).collect::<Vec<_>>().join(", "));
        }
    }
}

/// One creature of each kind alone, where it lives, against each class at three of its levels.
#[test]
#[ignore = "prints a table"]
fn creatures_fight() {
    let runs = env("RUNS", 6u32);
    rules::content();
    for name in FIELDS {
        let Some(map) = real(name) else { continue };
        let mut kinds: Vec<MonsterId> = map.spawns.iter().map(|s| s.monster).filter(|m| m.get().brain != Brain::Boss && only(&m.get().id)).collect();
        kinds.sort_by_key(|k| k.0);
        kinds.dedup();
        for kind in kinds {
            let (d, s) = map.spawns.iter().enumerate().find(|s| s.1.monster == kind).unwrap();
            let low = map.spawns.iter().filter(|s| s.monster == kind).filter_map(|s| s.level).map(|l| l[0]).min().unwrap_or(kind.get().level[0]);
            let high = map.spawns.iter().filter(|s| s.monster == kind).filter_map(|s| s.level).map(|l| l[1]).max().unwrap_or(kind.get().level[1]);
            let level = (low + high) / 2;
            let mut cells = vec![];
            let mut whole = vec![];
            for of in PLANS.iter().filter(|p| only(p.0)) {
                let l = each(&(0..runs).collect::<Vec<_>>(), |seed| {
                    let mut b = Bout::new(&map, u64::from(*seed) * 104_729 + 11);
                    let area = s.area;
                    let home = b.w.zones[0].bodies.iter().filter_map(|b| b.mind.as_ref()).find(|m| m.den.is_some_and(|q| q.0 == d)).map_or([area[0], area[1]], |m| m.home);
                    let at = before(&mut b.w.zones[0], home, 13.0);
                    b.clear(home, 60.0, |_| false);
                    b.bring(&[of.0], level, at, seed + 1);
                    b.pilots[0].goal = Some(home);
                    let z = &mut b.w.zones[0];
                    let id = { let a = z.hatch(kind, level, home, Side::Wild); z.bodies[a].id };
                    b.fight(90.0, |z| z.find(id).is_none_or(|i| !z.bodies[i].alive()))
                });
                cells.push(format!("{} {:3.0}% {:3.0}s {:3.0}%", &of.0[..3], l.iter().filter(|t| t.won).count() as f32 / l.len() as f32 * 100.0, l.iter().map(|t| t.seconds).sum::<f32>() / l.len() as f32, l.iter().map(|t| t.hurt.values().sum::<f32>()).sum::<f32>() / l.len() as f32 * 100.0));
                whole.extend(l);
            }
            let secs = whole.iter().map(|t| t.seconds).sum::<f32>();
            println!("{name} {:11} L{level:2} | {} | idle {:2.0}%, landed a minute {}", kind.get().id, cells.join(" | "), whole.iter().map(|t| t.idle).sum::<f32>() / whole.iter().map(|t| t.hunted).sum::<f32>().max(0.1) * 100.0, kind.get().skills.iter().map(|t| { let id = &t.skill.get().id; format!("{id} {:.1}", whole.iter().filter_map(|t| t.landed.get(id)).sum::<u32>() as f32 / secs * 60.0) }).collect::<Vec<_>>().join(", "));
        }
    }
}

/// The same ground for each class: so many creatures around the same points of a map, one after another, with what rest it takes.
#[test]
#[ignore = "prints a table"]
fn classes_clear_ground() {
    let (runs, count) = (env("RUNS", 4u32), env("COUNT", 14u32));
    rules::content();
    for (name, level) in [("verge", 2u8), ("verge", 5), ("cinder", 8), ("cinder", 11), ("lowwater", 13), ("fulfilment", 16), ("white", 18), ("white", 21), ("glasswood", 23), ("choir", 28)] {
        if std::env::var("MAP").is_ok_and(|m| !m.split(',').any(|m| m == name)) { continue }
        let Some(map) = real(name) else { continue };
        let mut rows = vec![];
        let mut pressed: BTreeMap<String, u32> = BTreeMap::new();
        for of in PLANS.iter().filter(|p| only(p.0)) {
            let l = each(&(0..runs).collect::<Vec<_>>(), |seed| clear_ground(&map, of.0, level, count, 900, *seed));
            let n = l.len() as f32;
            // The middle one of the runs: a player who got stuck once says nothing about the class.
            let middle = |f: &dyn Fn(&Cleared) -> f32| { let mut v: Vec<f32> = l.iter().map(|r| f(r) / r.down.max(1) as f32).collect(); v.sort_by(f32::total_cmp); v[v.len() / 2] };
            let (time, busy) = (middle(&|r| r.seconds), middle(&|r| r.busy));
            rows.push([busy, time]);
            println!("{name:10} L{level:2} {:9} {busy:5.1} s of fight and {time:5.1} s in all for each, {:4.1} down, {:.2} falls, {:4.1} medicine", of.0, l.iter().map(|r| r.down as f32).sum::<f32>() / n, l.iter().map(|r| r.falls as f32).sum::<f32>() / n, l.iter().map(|r| r.drank as f32).sum::<f32>() / n);
            for r in l { for (k, v) in r.pressed { *pressed.entry(k).or_default() += v } }
        }
        let apart = |i: usize| rows.iter().map(|r| r[i]).fold(0.0, f32::max) / rows.iter().map(|r| r[i]).fold(f32::MAX, f32::min);
        println!("{name:10} L{level:2} the slowest takes {:.2} times as long as the quickest, {:.2} times in fights alone", apart(1), apart(0));
        let idle: Vec<&str> = SkillId::all().filter(|s| { let k = s.get(); k.class.is_some_and(|c| !c.get().hand && only(&c.get().id)) && !k.acts.is_empty() && k.level <= level && !pressed.contains_key(&k.id) }).map(|s| s.get().id.as_str()).collect();
        println!("{name:10} L{level:2} never pressed: {idle:?}\n    presses a run: {}", pressed.iter().map(|(k, v)| format!("{k} {:.1}", *v as f32 / runs as f32)).collect::<Vec<_>>().join(", "));
    }
}

/// Falls of somebody who hunts on the Verge for twenty minutes without a pause but to get well.
#[test]
#[ignore = "prints a table"]
fn falls_in_twenty_minutes() {
    let runs = env("RUNS", 8u32);
    rules::content();
    let Some(map) = real("verge") else { return };
    for level in 1..=6 {
        let banes = std::sync::Mutex::new(BTreeMap::<String, f32>::new());
        let row: Vec<String> = PLANS.iter().filter(|p| only(p.0)).map(|of| {
            let l = each(&(0..runs).collect::<Vec<_>>(), |seed| clear_ground(&map, of.0, level, u32::MAX, 1200, *seed));
            for (who, n) in l.iter().flat_map(|r| &r.banes) { *banes.lock().unwrap().entry(format!("{who} and {} more", n.saturating_sub(1))).or_default() += 1.0 }
            let n = l.len() as f32;
            format!("{} {:.2} falls {:3.0} down", &of.0[..3], l.iter().map(|r| r.falls as f32).sum::<f32>() / n, l.iter().map(|r| r.down as f32).sum::<f32>() / n)
        }).collect();
        println!("verge L{level} | {}", row.join(" | "));
        println!("   last blows: {}", { let l = banes.into_inner().unwrap(); let n = l.values().sum(); most(&l, 6, n) });
    }
}

/// The first creatures of the Verge against each class: somebody who only clicks, and somebody who takes care.
#[test]
#[ignore = "prints a table"]
fn the_first_creatures() {
    let runs = env("RUNS", 16u32);
    rules::content();
    let Some(map) = real("verge") else { return };
    let rows = [("stray", 2u8, 2u8), ("courier", 1, 2), ("courier", 2, 2), ("collector", 1, 3), ("collector", 1, 7), ("collector", 2, 4), ("collector", 2, 7), ("lienman", 2, 4)];
    for (name, count, level, plain) in rows.iter().flat_map(|r| [(r.0, r.1, r.2, true), (r.0, r.1, r.2, false)]) {
        let kind = MonsterId::find(name).unwrap();
        let mut all = vec![];
        let row: Vec<String> = PLANS.iter().filter(|p| only(p.0)).map(|of| {
            let l = each(&(0..runs).collect::<Vec<_>>(), |seed| {
                let mut b = Bout::new(&map, u64::from(*seed) * 7_919 + 23);
                let homes: Vec<[f32; 2]> = b.w.zones[0].bodies.iter().filter(|q| q.kind() == Some(kind)).map(|q| [q.x, q.y]).collect();
                let home = homes[*seed as usize * 5 % homes.len()];
                let at = before(&mut b.w.zones[0], home, 11.0);
                b.clear(home, 60.0, |_| false);
                b.bring(&[of.0], level, at, seed + 1);
                (b.pilots[0].goal, b.pilots[0].plain) = (Some(home), plain);
                if plain { b.pilots[0].care = 0.0 }
                let z = &mut b.w.zones[0];
                let ids: Vec<Eid> = (0..count).map(|i| { let a = z.hatch(kind, level, [home[0] + f32::from(i) * 1.2, home[1]], Side::Wild); z.bodies[a].id }).collect();
                b.fight(120.0, |z| ids.iter().all(|id| z.find(*id).is_none_or(|i| !z.bodies[i].alive())))
            });
            let n = l.len() as f32;
            let won: Vec<&Told> = l.iter().filter(|t| t.won).collect();
            all.extend(l.iter().map(|t| (t.fell, t.hurt.values().sum::<f32>())));
            format!("{} {:3.0}% fell {:.2} {:2.0}s {:3.0}%", &of.0[..3], won.len() as f32 / n * 100.0, l.iter().map(|t| t.fell as f32).sum::<f32>() / n, won.iter().map(|t| t.seconds).sum::<f32>() / won.len() as f32, won.iter().map(|t| t.least).sum::<f32>() / won.len() as f32 * 100.0)
        }).collect();
        let n = all.len() as f32;
        println!("{count} {name} L{level} {} loses {:.0}% of a life, falls in {:.1}% | {}", if plain { "only clicks" } else { "takes care" }, all.iter().map(|a| a.1).sum::<f32>() / n * 100.0, all.iter().map(|a| a.0 as f32).sum::<f32>() / n * 100.0, row.join(" | "));
    }
}

/// Somebody walks from the start of a map straight to the boss and fights nobody: who has come along.
#[test]
#[ignore = "prints a table"]
fn who_follows_to_the_boss() {
    rules::content();
    for (boss, name) in BOSSES {
        let Some(map) = real(name) else { continue };
        if !only(boss) { continue }
        let kind = MonsterId::find(boss).unwrap();
        let l = each(&(0..env("RUNS", 8u32)).collect::<Vec<_>>(), |seed| {
            let mut b = Bout::new(&map, u64::from(*seed) * 7_919 + 31);
            b.bring(&["breaker"], kind.get().level[0], map.start, seed + 1);
            let key = b.pilots[0].key;
            let z = &mut b.w.zones[0];
            let lair = z.bodies.iter().find(|q| q.kind() == Some(kind)).map(|q| [q.x, q.y]).unwrap();
            let (mut way, there) = z.ways.find(map.start, lair, 1.5, size(BODY), 200_000, false);
            let (mut most, mut t, mut seq) = (0, 0, 0);
            let after = |b: &Bout| { let eid = b.w.people[&key].eid; b.w.zones[0].bodies.iter().filter(|q| !q.boss && q.alive() && q.mind.as_ref().is_some_and(|m| !m.called && m.mood == Mood::Hunt && m.target == Some(eid))).count() };
            while t < 400 * TICKS {
                t += 1;
                let Some(me) = b.w.body(key) else { break };
                me.life = me.top;
                let (x, y) = (me.x, me.y);
                while way.first().is_some_and(|p| dist(p[0], p[1], x, y) < 0.4) { way.remove(0); }
                let Some(p) = way.first() else { break };
                let a = (p[1] - y).atan2(p[0] - x);
                seq += 1;
                b.w.tell(key, Up::Step { seq, dx: (a.cos() * 100.0) as i8, dy: (a.sin() * 100.0) as i8 });
                b.step();
                most = most.max(after(&b));
            }
            let come = after(&b);
            // It stays there for ten seconds more.
            for _ in 0..10 * TICKS { if let Some(me) = b.w.body(key) { me.life = me.top } b.step(); }
            (come, after(&b), most, t as f32 * STEP, there)
        });
        let n = l.len() as f32;
        let mean = |f: &dyn Fn(&(usize, usize, usize, f32, bool)) -> usize| l.iter().map(|r| f(r) as f32).sum::<f32>() / n;
        println!("{boss:12} {:4.0} s on the way ({} of {n} got there), {:4.1} came along, {:4.1} after ten seconds, at most {:4.1} at once, worst {}", l.iter().map(|r| r.3).sum::<f32>() / n, l.iter().filter(|r| r.4).count(), mean(&|r| r.0), mean(&|r| r.1), mean(&|r| r.2), l.iter().map(|r| r.0).max().unwrap());
    }
}

/// Three who stand in one place of a map and do nothing: when each goes down, and by whom.
#[test]
#[ignore = "prints a table"]
fn three_who_only_stand() {
    rules::content();
    let name = std::env::var("MAP").unwrap_or("lowwater".into());
    let Some(map) = real(&name) else { return };
    let at = [env("X", 116.5f32), env("Y", 119.5)];
    for level in [15u8, 22, 30] {
        for seed in 0..env("RUNS", 4u32) {
            let mut b = Bout::new(&map, u64::from(seed) * 7_919 + 5);
            b.bring(&["warden", "outrider", "medic"], level, at, seed + 1);
            let keys: Vec<Key> = b.pilots.iter().map(|p| p.key).collect();
            let top: Vec<f32> = keys.iter().map(|k| b.w.body(*k).unwrap().top).collect();
            let mut hurt: BTreeMap<String, f32> = BTreeMap::new();
            let mut down: Vec<Option<f32>> = vec![None; 3];
            let mut most = 0;
            for t in 0..60 * TICKS {
                b.step();
                let z = &mut b.w.zones[0];
                for (by, to, skill, amount) in std::mem::take(&mut z.ledger) { if b.pilots.iter().any(|p| p.eid == to) { let _ = by; *hurt.entry(skill.map_or("burning".into(), |s| s.get().id.clone())).or_default() += amount } }
                most = most.max(z.bodies.iter().filter(|q| q.mind.as_ref().is_some_and(|m| m.mood == Mood::Hunt) && q.alive()).count());
                for (i, p) in b.pilots.iter().enumerate() { if down[i].is_none() && z.find(p.eid).is_none_or(|a| z.bodies[a].doing == Doing::Down) { down[i] = Some(t as f32 * STEP) } }
            }
            let mut l: Vec<_> = hurt.into_iter().collect();
            l.sort_by(|a, b| b.1.total_cmp(&a.1));
            println!("{name} L{level} life {top:.0?} down after {down:.0?} s, {most} awake at most, {}", l.iter().take(5).map(|(k, v)| format!("{k} {v:.0}")).collect::<Vec<_>>().join(", "));
        }
    }
}

struct Cleared { seconds: f32, /** Of these in fights. */ busy: f32, down: u32, falls: u32, drank: u32, pressed: BTreeMap<String, u32>, /** Who struck last, and how many were awake. */ banes: Vec<(String, usize)> }

fn clear_ground(map: &Map, of: &str, level: u8, count: u32, limit: u32, seed: u32) -> Cleared {
    let mut b = Bout::new(map, u64::from(seed) * 6151 + 17);
    // Among creatures of this level that stand near each other, the same for every class.
    let z = &mut b.w.zones[0];
    let mut mine: Vec<[f32; 2]> = z.bodies.iter().filter(|b| !b.boss && b.mind.is_some() && b.level.abs_diff(level) <= 1).map(|b| [b.x, b.y]).collect();
    if mine.is_empty() { mine.push(z.map.start) }
    let pick = mine[seed as usize * 37 % mine.len()];
    let at = before(z, pick, 14.0);
    b.bring(&[of], level, at, seed + 1);
    let key = b.pilots[0].key;
    let (mut down, mut falls, mut busy, mut t) = (0, 0, 0.0f32, 0u32);
    let mut dead: Vec<Eid> = vec![];
    let (mut banes, mut awake) = (vec![], 0);
    while down < count && t < limit * TICKS {
        t += 1;
        let Some((p, z, a)) = b.w.whose(key) else { break };
        let me = &z.bodies[a];
        let (x, y) = (me.x, me.y);
        if me.doing == Doing::Down { falls += 1; banes.push((me.bane.clone().map_or(String::new(), |b| b.0), awake)); b.w.tell(key, Up::GiveUp); let eid = b.w.people[&key].eid; b.pilots[0].eid = eid; b.step(); continue }
        awake = z.bodies.iter().filter(|q| q.side == Side::Wild && q.alive() && q.far(x, y) < 24.0 && q.mind.as_ref().is_some_and(|m| m.mood == Mood::Hunt && m.target == Some(me.id))).count();
        let near = awake > 0;
        let whole = me.share() > 0.8 && me.charge > me.full * 0.5;
        let eid = p.eid;
        let goal = z.bodies.iter().filter(|q| q.side == Side::Wild && q.alive() && !q.boss && q.level <= level + 1 && q.level + 2 >= level && !q.clings.has(Effect::Hidden)).min_by(|a, b| a.far(x, y).total_cmp(&b.far(x, y))).map(|q| ([q.x, q.y], q.far(x, y)));
        b.pilots[0].eid = eid;
        // One goes on when one is well, towards the next of one's level.
        b.pilots[0].goal = goal.filter(|_| whole).map(|g| g.0);
        if near || whole { busy += if near { STEP } else { 0.0 }; b.pilots[0].play(&mut b.w) }
        b.step();
        let z = &mut b.w.zones[0];
        z.ledger.clear();
        let fresh: Vec<Eid> = z.bodies.iter().filter(|q| q.doing == Doing::Dead && q.far(x, y) < 24.0 && !dead.contains(&q.id)).map(|q| q.id).collect();
        down += fresh.len() as u32;
        dead.extend(fresh);
        while b.w.people[&key].c.bag[0].as_ref().is_none_or(|s| s.count < 5) { let (id, _) = physic(level)[0]; let c = &mut b.w.people.get_mut(&key).unwrap().c; c.bag[0] = Some(Stack::new(ItemId::find(id).unwrap(), 15)) }
    }
    let p = &b.pilots[0];
    Cleared { seconds: t as f32 * STEP, busy, down, falls, banes, drank: p.drank, pressed: p.pressed.iter().map(|(s, n)| (s.get().id.clone(), *n)).collect() }
}

/// Whoever stands in a place when a step asks them to go there has arrived.
#[test]
fn a_step_that_begins_in_its_own_place_is_done() {
    let Some(map) = real("choir") else { return };
    let quest = rules::content::QuestId::find("a4_close").unwrap();
    let place = map.places.iter().find(|p| p.name == "terminal").unwrap().area;
    let mut b = Bout::new(&map, 5);
    b.clear([place[0], place[1]], 80.0, |_| false);
    b.bring(&["warden"], 30, [place[0] + place[2] / 2.0, place[1] + place[3] / 2.0], 1);
    let key = b.pilots[0].key;
    for _ in 0..20 { b.step(); }
    b.w.people.get_mut(&key).unwrap().c.quests.insert(quest, rules::person::Progress::On { step: 2, count: 0 });
    b.w.happen(key, econ::tale::Event::Slay(MonsterId::find("lossadjuster").unwrap()));
    for _ in 0..20 { b.step(); }
    let now = b.w.people[&key].c.quests.get(&quest).cloned();
    assert!(matches!(now, Some(rules::person::Progress::Done { .. })), "one stands at the terminal and is still sent there: {now:?}");
}

#[test]
fn a_step_waits_for_the_end_of_the_own_blow() {
    let Some(ground) = real("verge") else { return };
    let mut w = World::new(vec![ground.clone()], None, 3, 1_800_000_000);
    let key = w.enter(grown_up("breaker", 3, 1), Hand::Person);
    w.zones[0].map.safe.clear();
    w.step(1_800_000_000);
    let strike = ClassId::of("breaker").get().strike;
    let at = { let b = w.body(key).unwrap(); [b.x, b.y] };
    let ack = |w: &World| w.zones[w.people[&key].zone].viewers.iter().find(|v| v.key == key).unwrap().ack;
    w.tell(key, Up::Step { seq: 1, dx: 0, dy: 0 });
    w.tell(key, Up::Do { skill: strike, x: at[0] + 1.0, y: at[1], target: None });
    w.step(1_800_000_000);
    assert!(w.body(key).unwrap().stuck());
    for seq in 2..=4 { w.tell(key, Up::Step { seq, dx: 100, dy: 0 }) }
    assert_eq!(ack(&w), 1);
    for _ in 0..30 { w.step(1_800_000_000) }
    assert_eq!(ack(&w), 4);
    let b = w.body(key).unwrap();
    assert!(b.far(at[0], at[1]) > 0.4, "it stands at {}, {} and began at {at:?}", b.x, b.y);
    w.tell(key, Up::Do { skill: strike, x: at[0] + 1.0, y: at[1], target: None });
    w.step(1_800_000_000);
    for seq in 5..=60 { w.tell(key, Up::Step { seq, dx: 100, dy: 0 }) }
    assert!(ack(&w) >= 40, "a full queue counts as heard");
}

#[test]
fn who_hunts_stays_outside_of_a_safe_place() {
    let Some(ground) = real("verge") else { return };
    let mut w = World::new(vec![ground.clone()], None, 5, 1_800_000_000);
    let key = w.enter(grown_up("warden", 3, 1), Hand::Person);
    let [x, y, wide, high] = ground.safe[0];
    let z = w.people[&key].zone;
    let (inside, outside) = ([x + wide - 1.0, y + high / 2.0], [x + wide + 4.0, y + high / 2.0]);
    let a = w.zones[z].hatch(MonsterId::find("collector").unwrap(), 3, outside, Side::Wild);
    let id = w.zones[z].bodies[a].id;
    { let b = w.body(key).unwrap(); (b.x, b.y) = (outside[0] + 1.5, outside[1]) }
    for _ in 0..40 { w.step(1_800_000_000) }
    { let b = w.body(key).unwrap(); (b.x, b.y) = (inside[0], inside[1]) }
    for _ in 0..200 {
        w.step(1_800_000_000);
        if let Some(i) = w.zones[z].find(id) { let b = &w.zones[z].bodies[i]; assert!(!w.zones[z].safe(b.x, b.y), "it stands inside at {}, {}", b.x, b.y) }
    }
}

#[test]
fn who_arrives_is_left_alone_until_the_first_step() {
    let Some(ground) = real("verge") else { return };
    let mut c = grown_up("medic", 1, 1);
    (c.map, c.at) = (ground.id, [40.0, 110.0]);
    let mut w = World::new(vec![ground], None, 9, 1_800_000_000);
    w.spares = crate::SPARED;
    let key = w.enter(c, Hand::Person);
    let (at, eid, whole) = { let b = w.body(key).unwrap(); ([b.x, b.y], b.id, b.life) };
    let z = w.people[&key].zone;
    assert!(!w.zones[z].safe(at[0], at[1]));
    for i in 0..3 { w.zones[z].hatch(MonsterId::find("stray").unwrap(), 2, [at[0] + 1.5, at[1] + i as f32], Side::Wild); }
    for _ in 0..40 * TICKS { w.step(1_800_000_000) }
    assert!(w.body(key).unwrap().life >= whole, "hurt while the map was loading");
    assert!(w.zones[z].bodies.iter().all(|b| b.mind.as_ref().is_none_or(|m| m.target != Some(eid))));
    w.tell(key, Up::Step { seq: 1, dx: 0, dy: 100 });
    for _ in 0..20 * TICKS { w.step(1_800_000_000) }
    assert!(w.body(key).unwrap().life < whole, "nobody minds somebody who walks about");
}

/// Somebody who does not die, a collector whose home is `far` metres away and, where asked, a boss that fights them.
fn beside(boss: bool, home: f32) -> (World, Key, Eid) {
    let ground = real("white").unwrap();
    let mut c = grown_up("outrider", 20, 1);
    let mut w = World::new(vec![ground.clone()], None, 21, 1_800_000_000);
    w.zones[0].map.safe.clear();
    let lair = w.zones[0].bodies.iter().find(|b| b.boss).map(|b| [b.x, b.y]).unwrap();
    (c.map, c.at) = (ground.id, [lair[0] - 8.0, lair[1]]);
    let key = w.enter(c, Hand::Person);
    let z = &mut w.zones[0];
    for b in &mut z.bodies { if b.mind.is_some() && !(boss && b.boss) { b.gone = true } }
    let at = { let b = z.bodies.iter().find(|b| b.key == Some(key)).unwrap(); [b.x, b.y] };
    let a = z.hatch(MonsterId::find("collector").unwrap(), 20, [at[0] - home, at[1]], Side::Wild);
    let id = z.bodies[a].id;
    z.bodies[a].mind.as_mut().unwrap().home = [at[0] - home, at[1]];
    (w, key, id)
}

#[test]
fn a_boss_fights_without_strangers_until_they_are_shot_at() {
    if real("white").is_none() { return }
    let run = |w: &mut World, key: Key, id: Eid, seconds: u32| { let mut struck = false; for _ in 0..seconds * TICKS { if let Some(b) = w.body(key) { b.life = b.top } w.step(1_800_000_000); struck |= w.zones[0].ledger.drain(..).any(|l| l.0 == id) } struck };
    let (mut w, key, id) = beside(false, 11.0);
    assert!(run(&mut w, key, id, 20), "without a boss it comes");
    let (mut w, key, id) = beside(true, 11.0);
    let eid = w.people[&key].eid;
    assert!(!run(&mut w, key, id, 20), "a stranger came into the hall of a boss that fights");
    let a = w.zones[0].find(id).unwrap();
    let boss = w.zones[0].bodies.iter().find(|b| b.boss).unwrap();
    assert!(boss.mind.as_ref().unwrap().mood == Mood::Hunt, "the boss sleeps");
    let hurt = w.zones[0].bodies[a].top * 0.3;
    w.zones[0].bodies[a].top *= 50.0;
    w.zones[0].bodies[a].life = w.zones[0].bodies[a].top;
    w.zones[0].wound(a, hurt * 5.0, DamageKind::Pierce, false, eid, Some(key));
    assert!(run(&mut w, key, id, 12), "one shoots out of the hall and nobody comes");
}

#[test]
fn a_second_press_does_not_begin_the_work_anew() {
    let Some(ground) = real("verge") else { return };
    let mut w = World::new(vec![ground.clone()], None, 4, 1_800_000_000);
    let mut c = grown_up("medic", 5, 1);
    let (node, x, y) = *ground.nodes.iter().find(|n| econ::make::may_gather(&c, n.0).is_ok()).expect("something anybody can search");
    (c.map, c.at) = (ground.id, [x, y + 1.0]);
    let seconds = econ::make::gather_seconds(&c, node);
    let key = w.enter(c, Hand::Person);
    for b in &mut w.zones[0].bodies { if b.mind.is_some() { b.gone = true } }
    let who = w.zones[0].things.iter().find(|t| matches!(t.what, crate::zone::What::Node { .. }) && (t.x, t.y) == (x, y)).unwrap().id;
    let left = |w: &World| w.zones[0].things.iter().find_map(|t| match t.what { crate::zone::What::Node { left, .. } if t.id == who => Some(left), _ => None }).unwrap();
    let whole = left(&w);
    for t in 0..((seconds + 2.0) * TICKS as f32) as u32 { if t % 10 == 0 { w.tell(key, Up::Touch { who }) } w.step(1_800_000_000) }
    assert!(left(&w) < whole, "{seconds} s of work and nothing came of it");
}

#[test]
fn newcomers_do_not_stand_inside_each_other() {
    let Some(ground) = real("halfway") else { return };
    let mut w = World::new(vec![ground.clone()], None, 4, 1_800_000_000);
    let keys: Vec<Key> = (0..6).map(|i| { let mut c = grown_up("medic", 5, i); (c.map, c.at) = (ground.id, ground.start); w.enter(c, Hand::Person) }).collect();
    let at: Vec<[f32; 2]> = keys.iter().map(|k| w.stands(*k).unwrap()).collect();
    for (i, p) in at.iter().enumerate() { for q in &at[..i] { assert!((p[0] - q[0]).hypot(p[1] - q[1]) >= 0.7, "{at:?}") } }
}

#[test]
fn two_aim_at_one_person_at_a_time() {
    let Some(ground) = real("lowwater") else { return };
    let mut w = World::new(vec![ground.clone()], None, 5, 1_800_000_000);
    w.zones[0].map.safe.clear();
    let kind = MonsterId::find("attendant").unwrap();
    let many: Vec<Eid> = w.zones[0].bodies.iter().filter(|b| b.kind() == Some(kind)).map(|b| b.id).take(6).collect();
    let at = w.zones[0].find(many[0]).map(|i| [w.zones[0].bodies[i].x, w.zones[0].bodies[i].y]).unwrap();
    let mut c = grown_up("medic", 13, 1);
    (c.map, c.at) = (ground.id, at);
    let key = w.enter(c, Hand::Person);
    let z = &mut w.zones[0];
    for b in &mut z.bodies { if b.mind.is_some() && !many.contains(&b.id) { b.gone = true } }
    for (n, id) in many.iter().enumerate() {
        let a = n as f32 / many.len() as f32 * TAU;
        let i = z.find(*id).unwrap();
        let p = [at[0] + a.cos() * 6.0, at[1] + a.sin() * 6.0];
        let b = &mut z.bodies[i];
        (b.x, b.y) = (p[0], p[1]);
        b.mind.as_mut().unwrap().home = p;
    }
    let (mut most, mut whole) = (0, 0);
    for t in 0..30 * TICKS {
        if t == 1 { w.tell(key, Up::Step { seq: 1, dx: 100, dy: 0 }) }
        w.step(1_800_000_000);
        let (_, z, a) = w.whose(key).unwrap();
        let (me, x, y, r) = (z.bodies[a].id, z.bodies[a].x, z.bodies[a].y, z.bodies[a].r);
        let aiming = z.bodies.iter().filter(|b| b.far(x, y) - b.r - r > 3.0 && b.deed.as_ref().is_some_and(|d| d.target == Some(me) && d.stage != crate::body::Stage::Recover)).count();
        (most, whole) = (most.max(aiming), whole + aiming);
        let b = w.body(key).unwrap();
        b.life = b.top;
    }
    assert!(whole > 0 && most <= 2, "{most} at once, {whole} in all");
}

#[test]
fn late_steps_from_behind_a_gate_do_not_end_the_quiet() {
    let maps: Vec<Map> = FIELDS.iter().filter_map(|m| real(m)).collect();
    let quiet = |m: &Map, p: [f32; 2]| m.safe.iter().any(|s| p[0] >= s[0] && p[1] >= s[1] && p[0] <= s[0] + s[2] && p[1] <= s[1] + s[3]);
    let Some((from, area, to, at)) = maps.iter().flat_map(|m| m.portals.iter().map(move |q| (m, q))).find_map(|(m, q)| maps.iter().find(|n| n.id == q.to && q.needs.is_none() && !quiet(n, q.arrive)).map(|n| (m.id, q.area, n.id, q.arrive))) else { return println!("no such gate") };
    let mut w = World::new(maps.clone(), None, 9, 1_800_000_000);
    w.spares = crate::SPARED;
    let mut c = grown_up("medic", 5, 1);
    (c.map, c.at) = (from, [area[0] + area[2] / 2.0, area[1] + area[3] / 2.0]);
    let key = w.enter(c, Hand::Person);
    let walk = |w: &mut World, n: u32| for _ in 0..n { w.tell(key, Up::Step { seq: w.tick + 1, dx: 100, dy: 0 }); w.step(1_800_000_000) };
    for _ in 0..40 { if w.people[&key].c.map == to { break } walk(&mut w, 1) }
    assert!(w.people[&key].c.map == to, "the gate leads nowhere");
    let z = w.people[&key].zone;
    for i in 0..3 { w.zones[z].hatch(MonsterId::find("stray").unwrap(), 5, [at[0] + 1.5, at[1] + i as f32 * 0.5], Side::Wild); }
    let whole = w.body(key).unwrap().life;
    walk(&mut w, 3);
    for _ in 0..20 * TICKS { w.step(1_800_000_000) }
    assert!(w.body(key).unwrap().life >= whole, "hurt while the map was loading");
    walk(&mut w, 1);
    for _ in 0..20 * TICKS { w.step(1_800_000_000) }
    assert!(w.body(key).unwrap().life < whole, "nobody minds somebody who walks about");
}

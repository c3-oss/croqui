//! Skills of people and creatures: the wind-up, every kind of act, and what stays in the air or on the ground.

use crate::Key;
use crate::body::{Deed, Nums, Ray, Side, Slide, Stage, Stuck};
use crate::zone::{Event, Zone};
use rules::content::{Act, Aim, DamageKind, Effect, Family, Given, SkillId, Who};
use rules::numbers::{beat, stopped};
use rules::wire::{Doing, Eid, News};
use rules::{STEP, dist, facing};
use std::f32::consts::{PI, TAU};
use std::sync::Arc;

/// Seconds that a push or a pull takes, and that a blast after a pull waits for those who are on their way.
const PULL: f32 = 0.25;

/// What is left of the blow of a creature against somebody who has outgrown it.
pub fn above(level: u8, foe: u8) -> f32 { (1.0 - 0.04 * (f32::from(level) - f32::from(foe) - 2.0)).clamp(0.6, 1.0) }

/// What a blow carries from the one who gave it, so that it stays true after they are gone.
#[derive(Clone, Debug)]
pub struct Blow { pub by: Eid, pub key: Option<Key>, pub side: Side, pub skill: SkillId, pub level: u8, pub rank: u8, pub nums: Nums, pub person: bool, /** Reach of the weapon, for the free strike. */ pub reach: Option<f32>, /** From a blow to a second, for wounds. */ pub beat: f32 }

impl Blow {
    fn grown(&self, power: f32, more: f32) -> f32 { power + more * f32::from(self.rank - 1) }
    fn factor(&self, harm: DamageKind) -> f32 { self.nums.might + self.nums.kinds[harm as usize] * self.nums.might.min(1.0) }
}

pub struct Shot { pub id: u32, pub blow: Arc<Blow>, pub act: &'static Act, pub x: f32, pub y: f32, pub dx: f32, pub dy: f32, pub left: f32, pub pierce: u8, pub hit: Vec<Eid> }
/// A field.
pub struct Ground { pub id: u32, pub blow: Arc<Blow>, pub act: &'static Act, pub x: f32, pub y: f32, pub radius: f32, pub left: f32, pub beat: f32 }
/// A trap.
pub struct Snare { pub id: u32, pub blow: Arc<Blow>, pub acts: &'static [Act], pub x: f32, pub y: f32, pub trigger: f32, pub left: f32 }
/// A blast that waits.
pub struct Later { pub blow: Arc<Blow>, pub act: &'static Act, pub x: f32, pub y: f32, pub left: f32 }

/// Where an act happens and which way it goes.
#[derive(Clone, Copy)]
struct Spot { at: [f32; 2], from: [f32; 2], way: f32, target: Option<Eid>, body: Option<usize>, aimed: Aim }

/// How fast a stroke of the skill is, for a creature.
pub fn tempo(skill: SkillId, quick: f32) -> (f32, f32) { let (k, q) = (skill.get(), (1.0 + quick).clamp(0.5, 2.5)); (k.windup / q, k.recover / q) }
/// The same for a person.
pub fn pulse(s: &rules::numbers::Sheet, skill: SkillId, strike: bool, quick: f32) -> (f32, f32) { beat(s, skill, strike, quick) }

/// Whether a skill hurts or hinders anybody.
pub fn hostile(acts: &[Act]) -> bool {
    acts.iter().any(|a| match a {
        Act::Strike { .. } | Act::Shoot { .. } | Act::Blast { .. } | Act::Push { .. } | Act::Chain { .. } | Act::Beam { .. } | Act::Hack { .. } | Act::Trap { .. } => true,
        Act::Field { who, .. } | Act::Give { who, .. } => *who == Who::Foes,
        Act::Dash { power, .. } => *power > 0.0,
        _ => false,
    })
}

fn turn(a: f32) -> f32 { let mut a = a % TAU; if a > PI { a -= TAU } else if a < -PI { a += TAU } a }

impl Zone {
    /// Begins a skill. Whoever calls has checked that it may be used. `time` is wind-up and recovery.
    pub fn begin(&mut self, a: usize, skill: SkillId, rank: u8, aim: [f32; 2], target: Option<Eid>, time: (f32, f32)) {
        let k = skill.get();
        let b = &self.bodies[a];
        let mut aim = aim;
        let target = target.filter(|t| self.find(*t).is_some());
        if k.aim == Aim::Target && let Some(t) = target.and_then(|t| self.find(t)) { aim = [self.bodies[t].x, self.bodies[t].y] }
        if k.aim == Aim::Own { aim = [b.x, b.y] }
        let d = b.far(aim[0], aim[1]);
        if k.aim == Aim::Point && d > k.range && d > 0.01 { let f = k.range / d; aim = [b.x + (aim[0] - b.x) * f, b.y + (aim[1] - b.y) * f] }
        let b = &mut self.bodies[a];
        if d > 0.05 && k.aim != Aim::Own { b.face = facing(aim[0] - b.x, aim[1] - b.y) }
        if k.aim == Aim::Way && d <= 0.05 { let (x, y) = rules::ahead(b.face); aim = [b.x + x, b.y + y] }
        b.doing = Doing::Act { skill, seconds: time.0 };
        // The same skill twice in a row is news both times.
        b.shown.3 = Doing::Dead;
        b.deed = Some(Deed { skill, rank, acts: &k.acts, next: 0, aim, target, stage: Stage::Windup, left: time.0, recover: time.1 });
        let (x, y, who, warns) = (b.x, b.y, b.id, !b.person() && b.side == Side::Wild && time.0 >= 0.3);
        if warns { self.say(x, y, News::Warns { who, skill, x: aim[0], y: aim[1], seconds: time.0 }) }
        if time.0 <= 0.001 { self.act_on(a) }
    }

    /// Lets the deed of a body go on.
    pub fn act_on(&mut self, a: usize) {
        let b = &mut self.bodies[a];
        let (still, dark) = (b.slide.is_none(), b.ray.is_none());
        let Some(d) = &mut b.deed else { return };
        d.left -= STEP;
        match d.stage {
            Stage::Windup if d.left <= 0.001 => self.land(a),
            Stage::Slide if still => self.run(a),
            Stage::Hold if dark => self.run(a),
            Stage::Recover if d.left <= 0.001 => { let b = &mut self.bodies[a]; b.deed = None; if matches!(b.doing, Doing::Act { .. }) { b.doing = Doing::Stand } }
            _ => {}
        }
    }

    fn land(&mut self, a: usize) {
        let now = self.now;
        let b = &mut self.bodies[a];
        let d = b.deed.as_ref().unwrap();
        let (skill, aim, rank) = (d.skill, d.aim, d.rank);
        let k = skill.get();
        let whole = k.cost[0] + k.cost[1] * f32::from(rank.max(1) - 1);
        if b.person() { b.charge = (b.charge - whole).max(0.0) }
        b.tire(skill, k.rest * (1.0 - b.nums.cooldown), now);
        if hostile(&k.acts) { b.clings.end(Effect::Hidden) }
        let (x, y, who) = (b.x, b.y, b.id);
        self.say(x, y, News::Lands { who, skill, x: aim[0], y: aim[1] });
        self.run(a);
    }

    /// Does the acts that are left, up to one that takes time.
    fn run(&mut self, a: usize) {
        loop {
            let b = &self.bodies[a];
            let Some(d) = &b.deed else { return };
            let aimed = d.skill.get().aim;
            let Some(act) = d.acts.get(d.next) else {
                let b = &mut self.bodies[a];
                let d = b.deed.as_mut().unwrap();
                (d.stage, d.left) = (Stage::Recover, d.recover);
                if d.recover <= 0.001 { b.deed = None; b.doing = Doing::Stand }
                return;
            };
            let (dx, dy) = (d.aim[0] - b.x, d.aim[1] - b.y);
            let way = if aimed != Aim::Own && dx.hypot(dy) > 0.1 { dy.atan2(dx) } else { let (x, y) = rules::ahead(b.face); y.atan2(x) };
            let dashed = d.acts[..d.next].iter().any(|q| matches!(q, Act::Dash { .. }));
            let pulled = d.acts[..d.next].iter().any(|q| matches!(q, Act::Push { distance, .. } if *distance < 0.0));
            let here = [b.x, b.y];
            let at = match aimed { _ if dashed => here, Aim::Own | Aim::Way => here, Aim::Point => d.aim, Aim::Target => d.target.and_then(|t| self.find(t)).map_or(d.aim, |t| [self.bodies[t].x, self.bodies[t].y]) };
            let strike = b.key.is_some() && d.skill.get().class.is_some_and(|c| c.get().strike == d.skill);
            let blow = Arc::new(self.blow(a, d.skill, d.rank, strike.then_some(b.nums.reach)));
            let spot = Spot { at, from: here, way, target: d.target, body: Some(a), aimed };
            let far = dx.hypot(dy);
            let touch = d.target.and_then(|t| self.find(t)).map_or(0.0, |t| self.bodies[t].r + b.r + 0.1);
            self.bodies[a].deed.as_mut().unwrap().next += 1;
            match act {
                Act::Dash { distance, speed, .. } => {
                    let long = match aimed { Aim::Point if *distance > 0.0 => distance.min(far), Aim::Target if *distance > 0.0 => distance.min((far - touch).max(0.0)), _ => distance.abs() };
                    let back = if *distance < 0.0 { -1.0 } else { 1.0 };
                    let b = &mut self.bodies[a];
                    if b.clings.has(Effect::Root) || long < 0.05 { continue }
                    b.slide = Some(Slide { dx: way.cos() * back, dy: way.sin() * back, speed: *speed, left: long, dash: true, hit: vec![], act: Some(act) });
                    b.deed.as_mut().unwrap().stage = Stage::Slide;
                    return;
                }
                Act::Beam { seconds, sweep, length, .. } => {
                    let turn = sweep.to_radians();
                    let b = &mut self.bodies[a];
                    b.ray = Some(Ray { act, angle: way - turn / 2.0, turn: turn / seconds.max(0.1), left: *seconds, beat: 0.0 });
                    b.deed.as_mut().unwrap().stage = Stage::Hold;
                    let (x, y, who) = (b.x, b.y, b.id);
                    self.say(x, y, News::Beam { who, skill: blow.skill, dx: way.cos(), dy: way.sin(), length: *length, seconds: *seconds, sweep: *sweep });
                    return;
                }
                Act::Blast { delay, .. } if pulled && *delay <= PULL => self.later.push(Later { blow, act, x: at[0], y: at[1], left: PULL + STEP }),
                _ => self.perform(act, &blow, spot),
            }
            if !self.bodies[a].alive() { return }
        }
    }

    /// One act that takes no time.
    fn perform(&mut self, act: &'static Act, blow: &Arc<Blow>, s: Spot) {
        let [x, y] = s.at;
        match act {
            Act::Strike { arc, reach, power, more, harm, gives, push } => {
                let (own, long) = (s.body.map_or(0.0, |a| self.bodies[a].r), blow.reach.unwrap_or(*reach));
                let [x, y] = s.from;
                let mut any = false;
                for t in self.foes(blow.side, x, y, own + long) {
                    let q = &self.bodies[t];
                    let d = q.far(x, y);
                    let wide = arc.to_radians() / 2.0 + if d > q.r { (q.r / d).asin() } else { PI };
                    if *arc < 360.0 && turn((q.y - y).atan2(q.x - x) - s.way).abs() > wide { continue }
                    if !self.map.sees(x, y, q.x, q.y) && d > q.r + own { continue }
                    any |= self.hit(t, blow, blow.grown(*power, *more), *harm, gives);
                    self.shove(t, x, y, *push, blow);
                }
                if any { self.drink(blow) }
            }
            Act::Shoot { speed, range, count, spread, pierce, .. } => {
                let n = f32::from(*count.max(&1));
                let ahead = s.body.map_or(0.0, |a| if self.bodies[a].person() { 0.4 } else { self.bodies[a].r });
                let range = blow.reach.unwrap_or(*range);
                for i in 0..*count.max(&1) {
                    let i = f32::from(i);
                    let turn = if *spread >= 360.0 { TAU * i / n } else if n > 1.0 { (i / (n - 1.0) - 0.5) * spread.to_radians() } else { 0.0 };
                    let (dx, dy) = ((s.way + turn).cos(), (s.way + turn).sin());
                    let id = self.id();
                    let (x, y) = (s.from[0] + dx * ahead, s.from[1] + dy * ahead);
                    self.say(x, y, News::Shot { id, who: blow.by, skill: blow.skill, x, y, dx, dy, speed: *speed, range });
                    self.shots.push(Shot { id, blow: blow.clone(), act, x, y, dx, dy, left: range, pierce: *pierce, hit: vec![] });
                }
            }
            Act::Blast { delay, .. } => {
                if *delay > 0.0 {
                    self.say(x, y, News::Warns { who: blow.by, skill: blow.skill, x, y, seconds: *delay });
                    self.later.push(Later { blow: blow.clone(), act, x, y, left: *delay });
                } else { self.blast(act, blow, x, y) }
            }
            Act::Field { radius, seconds, every, .. } => {
                let id = self.id();
                self.grounds.push(Ground { id, blow: blow.clone(), act, x, y, radius: *radius, left: *seconds, beat: every * 0.5 });
            }
            Act::Heal { amount, more, radius, who } => {
                let share = blow.grown(*amount, if *amount < 0.0 { 0.0 } else { *more });
                for t in self.meant(*who, *radius, blow, &s) { self.mend(t, share, blow) }
            }
            Act::Give { gives, more, radius, who } => for t in self.meant(*who, *radius, blow, &s) { self.cling(t, gives, blow, more * f32::from(blow.rank - 1)); if *who == Who::Foes { self.resent(t, blow.by, blow.key, 1.0) } },
            Act::Push { distance, radius } => for t in self.foes(blow.side, x, y, *radius) { self.shove(t, x, y, *distance, blow) },
            Act::Chain { jumps, range, power, more, harm, gives } => {
                let mut at = s.from;
                let mut points = vec![at];
                let mut hit: Vec<usize> = vec![];
                let mut force = blow.grown(*power, *more);
                let aim = s.at;
                for i in 0..=*jumps {
                    let reach = if i == 0 { blow.skill.get().range + 0.5 } else { *range };
                    let from = if i == 0 { s.from } else { at };
                    let first = if i == 0 { s.target.and_then(|t| self.find(t)) } else { None };
                    let list = self.foes(blow.side, from[0], from[1], reach);
                    let goal = if i == 0 { aim } else { at };
                    let best = list.iter().copied().filter(|t| !hit.contains(t) && (i > 0 || first.is_none_or(|f| f == *t || !list.contains(&f)))).filter(|&t| { let q = &self.bodies[t]; self.map.sees(from[0], from[1], q.x, q.y) })
                        .min_by(|&p, &q| self.bodies[p].far(goal[0], goal[1]).total_cmp(&self.bodies[q].far(goal[0], goal[1])));
                    let Some(t) = best else { break };
                    at = [self.bodies[t].x, self.bodies[t].y];
                    points.push(at);
                    hit.push(t);
                    self.hit(t, blow, force, Some(*harm), gives);
                    force *= 0.85;
                    if i == *jumps { break }
                }
                if points.len() > 1 { self.drink(blow); self.say(points[1][0], points[1][1], News::Chain { skill: blow.skill, points }) }
            }
            Act::Summon { monster, count, seconds } => self.summon(*monster, *count, *seconds, blow, s),
            Act::Trap { trigger, seconds, acts, .. } => {
                let mine: Vec<u32> = self.snares.iter().filter(|t| t.blow.by == blow.by).map(|t| t.id).collect();
                if mine.len() >= 3 { self.snares.retain(|t| t.id != mine[0]); self.say(x, y, News::FieldEnds { id: mine[0] }) }
                let id = self.id();
                self.snares.push(Snare { id, blow: blow.clone(), acts, x, y, trigger: *trigger, left: *seconds });
            }
            Act::Hack { seconds, more } => if let Some(t) = self.meant(Who::Foes, 0.0, blow, &s).first().copied() { self.turn_coat(t, blow, seconds + more * f32::from(blow.rank - 1)) },
            Act::Raise { radius, life } => {
                for t in self.near(x, y, *radius) { if self.bodies[t].side == blow.side && self.bodies[t].doing == Doing::Down { self.raise(t, *life, blow.key); } }
            }
            Act::Dash { .. } | Act::Beam { .. } => {}
        }
    }

    /// Whom an act is for. Without a radius it is the target, or oneself for friends.
    fn meant(&self, who: Who, radius: f32, blow: &Blow, s: &Spot) -> Vec<usize> {
        let me = s.body.or_else(|| self.find(blow.by));
        match who {
            Who::Me => me.into_iter().collect(),
            Who::Friends if radius > 0.0 => self.friends(blow.side, s.at[0], s.at[1], radius),
            Who::Friends => s.target.and_then(|t| self.find(t)).filter(|&t| s.aimed == Aim::Target && self.bodies[t].side == blow.side && self.bodies[t].alive()).or(me).into_iter().collect(),
            Who::Foes if radius > 0.0 => self.foes(blow.side, s.at[0], s.at[1], radius),
            Who::Foes => {
                let list = self.foes(blow.side, s.at[0], s.at[1], 2.5);
                let target = s.target.and_then(|t| self.find(t));
                if let Some(t) = target.filter(|t| list.contains(t)) { return vec![t] }
                // A target that has changed sides is nobody's foe, and nobody takes its place.
                if target.is_some_and(|t| self.bodies[t].side == blow.side) { return vec![] }
                list.into_iter().min_by(|&a, &b| self.bodies[a].far(s.at[0], s.at[1]).total_cmp(&self.bodies[b].far(s.at[0], s.at[1]))).into_iter().collect()
            }
        }
    }

    // What happens to those who are met.

    /// Counts a blow and gives it. Returns whether it hurt.
    pub fn hit(&mut self, t: usize, blow: &Blow, power: f32, harm: Option<DamageKind>, gives: &[Given]) -> bool {
        if !self.bodies[t].alive() || self.bodies[t].spared > self.now { return false }
        let harm = harm.unwrap_or(blow.nums.harm);
        if power > 0.0 {
            let base = if blow.person { self.dice.between(blow.nums.damage[0], blow.nums.damage[1]) } else { self.dice.between(0.9, 1.1) };
            let crit = blow.nums.crit > 0.0 && self.dice.roll() < blow.nums.crit;
            let mut amount = base * power * blow.factor(harm) * if crit { 1.0 + blow.nums.crit_damage } else { 1.0 };
            let b = &self.bodies[t];
            if matches!(harm, DamageKind::Blunt | DamageKind::Pierce) { amount *= 1.0 - stopped(b.nums.armor, blow.level) }
            amount *= 1.0 - b.nums.resist[harm as usize];
            if !blow.person && b.side == Side::People { amount *= above(b.level, blow.level) }
            let c = &b.clings;
            if harm == DamageKind::Cold && c.has(Effect::Warm) { amount *= 1.0 - c.power(Effect::Warm).min(0.6) }
            if harm == DamageKind::Shock { amount *= 1.0 + c.power(Effect::Shocked); if c.has(Effect::Chill) || self.wet(b.x, b.y) { amount *= 1.25 } }
            amount *= 1.0 + c.power(Effect::Exposed) + c.power(Effect::Marked);
            amount *= 1.0 - c.power(Effect::Guard).min(1.0);
            if let Some(key) = blow.key.filter(|_| blow.person) { self.events.push(Event::Strain { key, hurt: false }) }
            #[cfg(test)]
            self.ledger.push((blow.by, self.bodies[t].id, Some(blow.skill), amount));
            self.wound(t, amount, harm, crit, blow.by, blow.key);
            if let Some(a) = self.find(blow.by) { self.bodies[a].calm = 0 }
        }
        if self.bodies[t].alive() { self.cling(t, gives, blow, 0.0) }
        power > 0.0
    }

    /// Life for the one whose act met somebody.
    fn drink(&mut self, blow: &Blow) {
        if blow.nums.on_hit <= 0.0 { return }
        if let Some(a) = self.find(blow.by) { let b = &mut self.bodies[a]; if b.alive() { b.life = (b.life + blow.nums.on_hit).min(b.top) } }
    }

    /// Lets effects take hold.
    pub fn cling(&mut self, t: usize, gives: &[Given], blow: &Blow, more: f32) {
        let hostile = self.bodies[t].side != blow.side;
        if hostile && self.bodies[t].clings.power(Effect::Guard) >= 1.0 { return }
        for g in gives {
            let b = &mut self.bodies[t];
            let mut power = if g.power > 0.0 || more > 0.0 { g.power + more } else { 0.0 };
            match g.effect {
                Effect::Burn | Effect::Poison | Effect::Bleed => {
                    let harm = match g.effect { Effect::Burn => DamageKind::Fire, Effect::Poison => DamageKind::Toxin, _ => DamageKind::Pierce };
                    power = power.max(0.05) * (blow.nums.damage[0] + blow.nums.damage[1]) / 2.0 * blow.beat * blow.factor(harm) * if !blow.person && b.side == Side::People { above(b.level, blow.level) } else { 1.0 };
                }
                Effect::Regen => power = power.max(0.005) * b.top,
                Effect::Shield => power = power.max(0.05) * b.top,
                _ => {}
            }
            let took = b.clings.add(Stuck { effect: g.effect, power, left: g.seconds, by: blow.by, key: blow.key }, b.boss);
            if took && g.effect == Effect::Taunted && let Some(m) = &mut b.mind { m.taunt(blow.by, blow.key) }
        }
    }

    /// A share of the whole life, or a price in life.
    fn mend(&mut self, t: usize, share: f32, blow: &Blow) {
        let b = &mut self.bodies[t];
        if !b.alive() { return }
        let (x, y, who) = (b.x, b.y, b.id);
        if share < 0.0 {
            let price = -share * b.top;
            if b.person() { b.life = (b.life - price).max(1.0); return }
            b.life -= price;
            if b.life < 0.5 { self.topple(t) }
            return;
        }
        let amount = (share * b.top * blow.nums.healing).min(b.top - b.life);
        if amount < 0.5 { return }
        b.life += amount;
        self.say(x, y, News::Hit { who, by: Some(blow.by), amount: -(amount.round() as i32), kind: DamageKind::Blunt, crit: false, stopped: false });
        if blow.side == Side::People { self.envy(x, y, blow.by, blow.key, amount * 0.4) }
    }

    /// Pushes somebody from a point, or pulls them to it when the distance is below zero.
    fn shove(&mut self, t: usize, x: f32, y: f32, distance: f32, blow: &Blow) {
        if distance == 0.0 { return }
        let b = &mut self.bodies[t];
        if !b.alive() || b.nums.pace[1] == 0.0 || b.side == blow.side || b.clings.power(Effect::Guard) >= 1.0 || b.slide.as_ref().is_some_and(|s| s.dash && s.left > 0.5) { return }
        if b.boss && distance < 0.0 { return }
        let d = b.far(x, y);
        let long = if distance < 0.0 { (-distance).min(d - b.r - 0.6) } else { distance * if b.boss { 0.25 } else { 1.0 } };
        if long < 0.05 || d < 0.01 { return }
        let f = distance.signum() / d;
        let (dx, dy) = ((b.x - x) * f, (b.y - y) * f);
        // A pull or a push of more than two metres breaks what one was about to do.
        if long > 2.0 && b.deed.as_ref().is_some_and(|d| d.stage == Stage::Windup) && !b.boss { b.deed = None; b.doing = Doing::Stand }
        b.slide = Some(Slide { dx, dy, speed: long / PULL, left: long, dash: false, hit: vec![], act: None });
    }

    pub fn blast(&mut self, act: &'static Act, blow: &Arc<Blow>, x: f32, y: f32) {
        let Act::Blast { radius, power, more, harm, gives, push, .. } = act else { return };
        let mut any = false;
        for t in self.foes(blow.side, x, y, *radius) {
            let q = &self.bodies[t];
            if q.far(x, y) > q.r + 0.3 && !self.map.sees(x, y, q.x, q.y) { continue }
            any |= self.hit(t, blow, blow.grown(*power, *more), *harm, gives);
            self.shove(t, x, y, *push, blow);
        }
        if any { self.drink(blow) }
    }

    fn turn_coat(&mut self, t: usize, blow: &Blow, seconds: f32) {
        let b = &mut self.bodies[t];
        let Some(m) = &mut b.mind else { return };
        if b.family != Family::Stale || b.boss || m.named.is_some() || m.owner.is_some() || b.level > blow.level + 2 { return }
        m.serve(blow.by, blow.key, self.now + (seconds / STEP) as u32, true);
        (b.side, b.deed, b.ray, b.remade) = (blow.side, None, None, self.now);
        b.doing = Doing::Stand;
        b.clings.add(Stuck { effect: Effect::Hacked, power: 1.0, left: seconds, by: blow.by, key: blow.key }, false);
        let id = b.id;
        for b in &mut self.bodies { if let Some(m) = &mut b.mind { m.forgive(id) } }
    }

    fn summon(&mut self, monster: rules::content::MonsterId, count: u8, seconds: f32, blow: &Blow, s: Spot) {
        let Some(owner) = self.find(blow.by) else { return };
        if self.bodies[owner].mind.as_ref().is_some_and(|m| m.called) { return }
        let (ends, boss) = (self.now + (seconds / STEP) as u32, self.bodies[owner].boss);
        if blow.side == Side::People {
            for b in &mut self.bodies { if b.mind.as_ref().is_some_and(|m| m.kind == monster && m.owner.is_some_and(|o| o.0 == blow.by) && !m.hacked) { b.gone = true } }
        }
        for _ in 0..count {
            let at = if s.aimed == Aim::Point { s.at } else { s.from };
            let p = self.beside(at[0], at[1], if s.aimed == Aim::Point { 0.6 } else { 3.0 });
            let a = self.hatch(monster, blow.level, p, blow.side);
            let target = self.bodies[owner].mind.as_ref().and_then(|m| m.target);
            let b = &mut self.bodies[a];
            let m = b.mind.as_mut().unwrap();
            m.called = true;
            if blow.side == Side::People {
                let more = 1.0 + 0.15 * f32::from(blow.rank - 1);
                (b.top, b.life, b.nums.might) = (b.top * more, b.top * more, b.nums.might * more);
                m.serve(blow.by, blow.key, ends, false);
            } else {
                (m.ends, m.den) = (ends, None);
                if let Some(t) = target { m.threaten(t, None, 1.0) }
                if boss { (b.top, b.life, b.nums.might) = (b.top * 0.5, b.top * 0.5, b.nums.might * 0.35) }
            }
            self.say(p[0], p[1], News::Burst { look: "rise".into(), x: p[0], y: p[1], size: 1.0 });
        }
    }

    // What moves and what stays.

    pub fn slide(&mut self, a: usize) {
        let Some(mut s) = self.bodies[a].slide.take() else { return };
        let step = (s.speed * STEP).min(s.left);
        let moved = self.shift(a, s.dx * step, s.dy * step);
        s.left -= step;
        if let Some(Act::Dash { power, more, gives, push, .. }) = s.act.filter(|_| s.dash) && *power > 0.0 {
            let b = &self.bodies[a];
            let (x, y, r, side) = (b.x, b.y, b.r, b.side);
            let (skill, rank) = b.deed.as_ref().map_or((None, 1), |d| (Some(d.skill), d.rank));
            if let Some(skill) = skill {
                let list = self.foes(side, x, y, r + 0.15);
                if !list.is_empty() {
                    let blow = self.blow(a, skill, rank, None);
                    let first = s.hit.is_empty();
                    for t in list {
                        let id = self.bodies[t].id;
                        if s.hit.contains(&id) { continue }
                        s.hit.push(id);
                        self.hit(t, &blow, blow.grown(*power, *more), None, gives);
                        self.shove(t, x - s.dx, y - s.dy, *push, &blow);
                    }
                    if first && !s.hit.is_empty() { self.drink(&blow) }
                }
            }
        }
        let b = &mut self.bodies[a];
        if s.left > 0.001 && moved >= step * 0.3 && b.alive() { b.slide = Some(s) }
    }

    /// The beam of a body goes on.
    pub fn shine(&mut self, a: usize) {
        let Some(mut r) = self.bodies[a].ray.take() else { return };
        let Act::Beam { length, width, power, more, harm, .. } = r.act else { return };
        r.angle += r.turn * STEP;
        r.left -= STEP;
        r.beat -= STEP;
        let (dx, dy) = (r.angle.cos(), r.angle.sin());
        let b = &mut self.bodies[a];
        b.face = facing(dx, dy);
        if r.beat <= 0.0 {
            r.beat += 0.2;
            let b = &self.bodies[a];
            let (x, y, side) = (b.x, b.y, b.side);
            let mut long = 0.0;
            while long < *length && self.map.clear(x + dx * long, y + dy * long) { long += 0.25 }
            let (skill, rank) = b.deed.as_ref().map_or((None, 1), |d| (Some(d.skill), d.rank));
            if let Some(skill) = skill {
                let blow = self.blow(a, skill, rank, None);
                let mut any = false;
                for t in self.foes(side, x + dx * long / 2.0, y + dy * long / 2.0, long / 2.0 + width) {
                    let q = &self.bodies[t];
                    let along = (q.x - x) * dx + (q.y - y) * dy;
                    let off = ((q.x - x) * dy - (q.y - y) * dx).abs();
                    if along < -q.r || along > long + q.r || off > width / 2.0 + q.r { continue }
                    any |= self.hit(t, &blow, blow.grown(*power, *more) * 0.2, Some(*harm), &[]);
                }
                if any { self.drink(&blow) }
            }
        }
        if r.left > 0.001 && self.bodies[a].alive() { self.bodies[a].ray = Some(r) }
    }

    /// Shots fly.
    pub fn fly(&mut self) {
        let mut shots = std::mem::take(&mut self.shots);
        shots.retain_mut(|s| {
            let Act::Shoot { speed, width, power, more, harm, gives, push, burst, .. } = s.act else { return false };
            let step = (speed * STEP).min(s.left);
            // The wall comes first, then whoever stands before it.
            let mut long = 0.0;
            let mut wall = false;
            while long < step { let next = (long + 0.3).min(step); if !self.map.clear(s.x + s.dx * next, s.y + s.dy * next) { wall = true; break } long = next }
            let mut met: Vec<(f32, usize)> = self.foes(s.blow.side, s.x + s.dx * long / 2.0, s.y + s.dy * long / 2.0, long / 2.0 + width).into_iter().filter_map(|t| {
                let q = &self.bodies[t];
                if s.hit.contains(&q.id) { return None }
                let along = ((q.x - s.x) * s.dx + (q.y - s.y) * s.dy).clamp(0.0, long);
                let off = dist(q.x, q.y, s.x + s.dx * along, s.y + s.dy * along);
                (off <= width + q.r).then_some((along, t))
            }).collect();
            met.sort_by(|a, b| a.0.total_cmp(&b.0));
            let mut end = None;
            for (along, t) in met {
                let (id, first) = (self.bodies[t].id, s.hit.is_empty());
                s.hit.push(id);
                self.hit(t, &s.blow, s.blow.grown(*power, *more), *harm, gives);
                let from = if *push < 0.0 { self.find(s.blow.by).map(|a| [self.bodies[a].x, self.bodies[a].y]) } else { None }.unwrap_or([s.x - s.dx, s.y - s.dy]);
                self.shove(t, from[0], from[1], *push, &s.blow);
                if first { let blow = s.blow.clone(); self.drink(&blow) }
                if s.pierce == 0 { end = Some(along); break }
                s.pierce -= 1;
            }
            let hit = end.is_some();
            let long = end.unwrap_or(long);
            (s.x, s.y, s.left) = (s.x + s.dx * long, s.y + s.dy * long, s.left - step);
            let over = s.left <= 0.001;
            if !hit && !wall && !over { return true }
            if *burst > 0.0 {
                for t in self.foes(s.blow.side, s.x, s.y, *burst) {
                    let q = &self.bodies[t];
                    if s.hit.contains(&q.id) || !self.map.sees(s.x, s.y, q.x, q.y) { continue }
                    self.hit(t, &s.blow, s.blow.grown(*power, *more), *harm, gives);
                    self.shove(t, s.x, s.y, push.max(0.0), &s.blow);
                }
            }
            if hit || wall { self.say(s.x, s.y, News::ShotEnds { id: s.id, x: s.x, y: s.y, hit }) }
            false
        });
        shots.append(&mut self.shots);
        self.shots = shots;
    }

    /// Fields work on whoever stands in them.
    pub fn burn(&mut self) {
        let mut grounds = std::mem::take(&mut self.grounds);
        grounds.retain_mut(|g| {
            g.left -= STEP;
            g.beat -= STEP;
            if g.beat > 0.0 { return g.left > 0.0 }
            let Act::Field { every, power, more, harm, heals, gives, who, .. } = g.act else { return false };
            g.beat += every.max(0.1);
            if *who == Who::Foes {
                let mut any = false;
                for t in self.foes(g.blow.side, g.x, g.y, g.radius) {
                    if self.bodies[t].flies && self.bodies[t].side == Side::People { continue }
                    any |= if *power > 0.0 { self.hit(t, &g.blow, g.blow.grown(*power, *more), *harm, gives) } else { self.cling(t, gives, &g.blow, 0.0); false };
                }
                if any { let blow = g.blow.clone(); self.drink(&blow) }
            } else {
                let list = if *who == Who::Me { self.find(g.blow.by).filter(|&a| self.bodies[a].far(g.x, g.y) <= g.radius).into_iter().collect() } else { self.friends(g.blow.side, g.x, g.y, g.radius) };
                for t in list {
                    if *heals > 0.0 { self.mend(t, g.blow.grown(*heals, if *power > 0.0 { 0.0 } else { *more }), &g.blow) }
                    self.cling(t, gives, &g.blow, 0.0);
                }
            }
            g.left > 0.0
        });
        grounds.append(&mut self.grounds);
        self.grounds = grounds;
    }

    /// Traps go off.
    pub fn spring(&mut self) {
        let mut snares = std::mem::take(&mut self.snares);
        snares.retain_mut(|s| {
            s.left -= STEP;
            let prey = self.foes(s.blow.side, s.x, s.y, s.trigger).into_iter().find(|&t| !self.bodies[t].flies);
            let Some(t) = prey else { if s.left <= 0.0 { self.say(s.x, s.y, News::FieldEnds { id: s.id }) } return s.left > 0.0 };
            let spot = Spot { at: [s.x, s.y], from: [s.x, s.y], way: 0.0, target: Some(self.bodies[t].id), body: None, aimed: Aim::Point };
            self.say(s.x, s.y, News::FieldEnds { id: s.id });
            self.say(s.x, s.y, News::Lands { who: s.blow.by, skill: s.blow.skill, x: s.x, y: s.y });
            let blow = s.blow.clone();
            for act in s.acts { self.perform(act, &blow, spot) }
            false
        });
        snares.append(&mut self.snares);
        self.snares = snares;
    }

    /// Blasts whose time has come.
    pub fn fall_due(&mut self) {
        let mut later = std::mem::take(&mut self.later);
        later.retain_mut(|l| { l.left -= STEP; if l.left <= 0.001 { let blow = l.blow.clone(); self.blast(l.act, &blow, l.x, l.y) } l.left > 0.001 });
        later.append(&mut self.later);
        self.later = later;
    }
}

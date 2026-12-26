//! What the mouse and the keys mean: walking, striking, using and casting.

use crate::crowd::{Body, Crowd, Swing};
use crate::feet::Feet;
use crate::path::{Spot, Ways};
use econ::tale::Mark;
use rules::content::{Act, Aim, Effect, Goal, ItemId, LootId, NodeId, SkillId, Stat, Who};
use rules::person::Progress;
use rules::numbers::{self, Sheet};
use rules::wire::{Eid, Intro, Now, Place, Up};
use rules::{Character, Map, STEP, facing};
use std::collections::HashMap;

/// A button or a key in one picture.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Press { pub down: bool, pub hit: bool, pub up: bool }

/// What is held and what was pressed since the last picture.
#[derive(Clone, Debug, Default)]
pub struct Controls {
    /// Screen directions: right and down.
    pub walk: [f32; 2],
    pub left: Press,
    /// The right button, and the keys 1 to 7.
    pub skills: [Press; 8],
    pub stand: bool,
    pub roll: bool,
    pub grab: bool,
    pub drink: bool,
    pub cell: bool,
    /// The pointer in pixels, the ground under it, and who it means.
    pub pointer: [f32; 2],
    pub ground: Spot,
    pub over: Option<Eid>,
    /// The note under it, by its place in the list of the map.
    pub note: Option<usize>,
    /// The named place under it where a quest wants something done.
    pub place: Option<usize>,
    /// Where a skill goes that came from the bar or from a second finger. The pointer goes on meaning what it meant.
    pub aim: Option<Aimed>,
}

/// A place, and who is meant there.
pub type Aimed = (Spot, Option<Eid>);

impl Controls {
    fn aimed(&self, aim: Option<Aimed>) -> Controls { match aim { Some((ground, over)) => Controls { ground, over, note: None, place: None, ..self.clone() }, None => self.clone() } }
}

/// What the hand can see.
pub struct Sight<'a> { pub map: &'a Map, pub crowd: &'a Crowd, pub me: &'a Character, pub sheet: &'a Sheet, pub now: &'a Now, pub now_at: f64, /** Until when medicine, cells and food have to wait. */ pub rests: &'a [f64; 3], pub id: Eid, pub unix: u64 }

/// What the hand did, for eyes and ears.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Deed { Clicked(Spot), Chose(Eid), Cast(SkillId, Spot), Refused(Why), Read(usize) }
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Why { Rest, Charge, Target, Silence, Nothing, Room }

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub enum Errand {
    #[default]
    None,
    Go { to: Spot },
    /// Walks towards the pointer while the button is down.
    Lead,
    /// Goes to a foe and strikes: once, or for as long as the button is down.
    Fight { who: Eid, struck: bool },
    /// The foe fell with the button still down. Waits for the pointer to move or to find another.
    Pause { from: [f32; 2] },
    Touch { who: Eid, sent: f64 },
    /// Goes into a named place and acts there.
    Act { place: usize },
    /// Goes to a note of the map and reads it.
    Read { note: usize },
    /// Goes into range and casts.
    Cast { skill: SkillId, who: Eid },
}

pub struct Hand {
    pub errand: Errand,
    way: Vec<Spot>,
    /// What the way was made for, and when.
    planned: (Spot, f64),
    /// Since when the left button is down, when the world got it.
    held: Option<f64>,
    /// When a new blow may begin, and until when one stands still for the last.
    pub free: f64,
    pub rooted: f64,
    /// A skill pressed too early: which, whether it follows the button, and until when it is worth casting.
    next: Option<(SkillId, f64, Option<Aimed>)>,
    /// When a skill may be used again, as reckoned here.
    rests: HashMap<SkillId, f64>,
    /// Charge spent since the last word of the server.
    spent: Vec<(f64, f32)>,
    pub out: Vec<Up>,
    pub deeds: Vec<Deed>,
    /// Where to look while a blow lasts.
    pub look: Option<(u8, f64)>,
    pub swing: Option<Swing>,
    /// The last one struck, for the plate and for soft aim.
    pub target: Option<Eid>,
    refused: f64,
    /// When the keys last walked, and whether the left button is held to strike where it points.
    keyed: f64,
    swings: bool,
}

/// Seconds after the last key of walking in which the left button still strikes.
const KEYED: f64 = 1.2;

/// Metres from the middle of a thing at which one uses it. Where the way ends earlier, `AWAY` is enough.
fn arm(b: &Body) -> f32 { match b.what { Intro::Loot { .. } => 0.9, Intro::Portal { .. } => 0.4, _ => 1.4 } }

/// The server allows 2.4.
const AWAY: f32 = 2.3;

/// Metres from which a note can be read.
pub const EYES: f32 = 2.5;

/// What the key for using things means now.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Near { Thing(Eid), Note(usize), Place(usize) }

/// The named places of a map where a quest wants one to do something now.
pub fn wanted(map: &Map, me: &Character) -> Vec<usize> {
    let goals = me.quests.iter().filter_map(|(q, p)| match p { Progress::On { step, .. } => q.get().steps.get(usize::from(*step)), _ => None });
    goals.filter_map(|s| match &s.goal { Goal::Touch(m, name) if *m == map.id => map.places.iter().position(|p| p.name == *name), _ => None }).collect()
}
/// Whether a table of finds can give an item.
pub fn yields(loot: LootId, item: ItemId) -> bool { loot.get().rolls.iter().any(|r| r.item == Some(item) || r.table.is_some_and(|t| yields(t, item))) }
/// Whether an open quest still asks for what this gives.
fn asked(node: NodeId, me: &Character) -> bool {
    me.quests.keys().filter_map(|q| econ::tale::progress(me, *q)).any(|(goal, done, of)| done < of && match goal { Goal::Gather(n, _) => *n == node, Goal::Hold(i, _) => yields(node.get().loot, *i), _ => false })
}
/// Whether one stands where the place can be used. The server allows a metre around it.
pub fn inside(p: &rules::map::Place, at: Spot, more: f32) -> bool { let a = p.area; at[0] > a[0] - more && at[1] > a[1] - more && at[0] < a[0] + a[2] + more && at[1] < a[1] + a[3] + more }

/// Whether the skill looks for a friend.
fn kind(s: SkillId) -> bool { s.get().acts.iter().any(|a| matches!(a, Act::Heal { who: Who::Friends, .. } | Act::Give { who: Who::Friends, .. } | Act::Raise { .. })) }

/// Metres a second of what a skill throws.
fn throw(s: SkillId) -> Option<f32> { s.get().acts.iter().find_map(|a| match a { Act::Shoot { speed, .. } => Some(*speed), _ => None }) }

/// Metres that a skill reaches. The free strike has the reach of the weapon.
fn range(skill: SkillId, s: &Sight) -> f32 { if skill == s.me.class.get().strike { s.sheet.reach } else { skill.get().range } }

/// Whether a skill reaches no further than an arm, and does not carry one there.
fn arms(skill: SkillId, s: &Sight) -> bool { range(skill, s) < 4.5 && throw(skill).is_none() && !skill.get().acts.iter().any(|a| matches!(a, Act::Dash { .. })) }
/// Whether a dash would end at a wall within the first metre, with no foe there to hit.
fn walled(skill: SkillId, at: Spot, s: &Sight, feet: &Feet) -> bool {
    let Some(distance) = skill.get().acts.iter().find_map(|a| match a { Act::Dash { distance, .. } if *distance > 0.0 => Some(*distance), _ => None }) else { return false };
    let (dx, dy) = (at[0] - feet.at[0], at[1] - feet.at[1]);
    let long = dx.hypot(dy);
    if long < 0.05 || s.crowd.all.values().any(|b| b.foe() && (b.at[0] - feet.at[0]).hypot(b.at[1] - feet.at[1]) - b.girth() < 2.0) { return false }
    let most = if skill.get().aim == Aim::Way { distance } else { distance.min(long) }.min(1.0);
    feet.room(s.map, [dx / long, dy / long], most) < most * 0.9
}
fn cost(skill: SkillId, me: &Character) -> f32 { let k = skill.get(); if k.cost[0] > 0.0 { k.cost[0] + k.cost[1] * (f32::from(me.rank(skill).max(1)) - 1.0) } else { 0.0 } }

/// Screen directions on the ground: right is `+x-y`, down is `+x+y`.
pub fn ground_way(right: f32, down: f32) -> Spot {
    let (x, y) = (down + right, down - right);
    let long = x.hypot(y);
    if long < 0.01 { [0.0; 2] } else { [x / long, y / long] }
}

impl Default for Hand { fn default() -> Self { Hand { errand: Errand::None, way: vec![], planned: ([0.0; 2], 0.0), held: None, free: 0.0, rooted: 0.0, next: None, rests: HashMap::new(), spent: vec![], out: vec![], deeds: vec![], look: None, swing: None, target: None, refused: 0.0, keyed: f64::MIN, swings: false } } }

impl Hand {
    pub fn stop(&mut self) { self.errand = Errand::None; self.way.clear(); self.next = None }

    /// Goes to someone or something and uses it, or strikes it once.
    pub fn reach(&mut self, who: Eid, s: &Sight) {
        self.errand = if s.crowd.get(who).is_some_and(Body::foe) { Errand::Fight { who, struck: false } } else { Errand::Touch { who, sent: 0.0 } };
        self.plan_again();
        self.deeds.push(Deed::Chose(who));
    }
    pub fn go(&mut self, to: Spot) { self.errand = Errand::Go { to }; self.plan_again() }
    fn plan_again(&mut self) { self.way.clear(); self.planned.1 = f64::MIN }

    /// Once a picture: turns what was pressed into something to do.
    pub fn hear(&mut self, c: &Controls, s: &Sight, feet: &mut Feet, now: f64) {
        self.spent.retain(|p| p.0 > s.now_at - f64::from(feet.lag));
        if s.now.down.is_some() { self.stop(); self.held = None; return }
        let walking = c.walk != [0.0; 2];
        if walking {
            self.keyed = now;
            if matches!(self.errand, Errand::Fight { .. } | Errand::Pause { .. }) && self.held.is_some() { self.swings = true }
            if !matches!(self.errand, Errand::None) { self.stop() }
        }
        // Whoever walks by keys has the left button for blows.
        let keys = now - self.keyed < KEYED;

        if c.left.hit {
            self.held = Some(now);
            self.next = None;
            let over = c.over.and_then(|w| s.crowd.get(w));
            self.swings = c.stand || keys && c.place.is_none() && c.note.is_none() && over.is_none_or(|b| walking && b.foe());
            match over {
                _ if self.swings => {}
                None if c.place.is_some() => { self.errand = Errand::Act { place: c.place.unwrap() }; self.plan_again() }
                None if c.note.is_some() => { self.errand = Errand::Read { note: c.note.unwrap() }; self.plan_again() }
                Some(b) if b.foe() => { self.errand = Errand::Fight { who: b.id, struck: false }; self.target = Some(b.id); self.plan_again(); self.deeds.push(Deed::Chose(b.id)) }
                Some(b) => { let id = b.id; self.reach(id, s) }
                None => { self.go(c.ground); self.deeds.push(Deed::Clicked(c.ground)) }
            }
        }
        if !c.left.down && let Some(since) = self.held.take() {
            self.swings = false;
            match self.errand {
                Errand::Lead => { self.stop(); if now - since < 0.3 { self.go(c.ground) } }
                Errand::Fight { struck: true, .. } | Errand::Pause { .. } => self.stop(),
                _ => {}
            }
        }
        if let Some(since) = self.held {
            match self.errand {
                _ if walking => {}
                Errand::Go { .. } if now - since > 0.16 => { self.errand = Errand::Lead; self.plan_again() }
                Errand::Pause { from } => {
                    if let Some(b) = self.another(c, s, feet.at) { self.errand = Errand::Fight { who: b, struck: false }; self.target = Some(b); self.plan_again() }
                    else if (c.pointer[0] - from[0]).hypot(c.pointer[1] - from[1]) > 60.0 { self.errand = Errand::Lead; self.plan_again() }
                }
                Errand::None if c.stand || self.swings => {}
                Errand::None if now - since > 0.16 && self.next.is_none() && now > self.free => { self.errand = Errand::Lead; self.plan_again() }
                _ => {}
            }
            if c.stand || self.swings {
                if !matches!(self.errand, Errand::None) { self.stop() }
                let strike = s.me.class.get().strike;
                if !self.cast(strike, c, s, feet, now, false) && c.left.hit { self.next = Some((strike, now + 0.7, None)) }
            }
        }

        if c.roll { self.roll(c, s, feet, now) }
        for (i, p) in c.skills.iter().enumerate() {
            let Some(skill) = s.me.bar[i].or_else(|| (i == 0).then(|| s.me.class.get().strike)) else { if p.hit { self.refuse(Why::Nothing, now) } continue };
            if p.hit { if !self.cast(skill, &c.aimed(c.aim), s, feet, now, true) { self.next = Some((skill, now + 0.7, c.aim)) } } else if p.down { self.cast(skill, c, s, feet, now, false); }
        }
        if let Some((skill, until, aim)) = self.next && (now > until || self.cast(skill, &c.aimed(aim), s, feet, now, false)) { self.next = None }
        if c.grab { self.grab(c, s, feet.at) }
        if c.drink { self.swallow(s, now, true) }
        if c.cell { self.swallow(s, now, false) }

        match self.errand {
            Errand::Fight { who, struck } => match s.crowd.get(who).filter(|b| b.foe()) {
                None => self.errand = if self.held.is_some() { Errand::Pause { from: c.pointer } } else { Errand::None },
                Some(b) => {
                    let strike = s.me.class.get().strike;
                    if self.within(b, strike, s, feet) && now >= self.free {
                        let at = self.lead(b, strike, s, feet);
                        if self.begin(strike, at, Some(who), s, feet, now) { self.errand = if self.held.is_some() { Errand::Fight { who, struck: true } } else { Errand::None } }
                    }
                    let _ = struck;
                }
            },
            Errand::Cast { skill, who } => match s.crowd.get(who).filter(|b| b.alive()) {
                None => self.stop(),
                Some(b) => if self.within(b, skill, s, feet) && now >= self.free { let at = self.lead(b, skill, s, feet); self.begin(skill, at, Some(who), s, feet, now); self.stop() },
            },
            Errand::Act { place } => match s.map.places.get(place) {
                None => self.stop(),
                Some(p) => {
                    let mid = [p.area[0] + p.area[2] / 2.0, p.area[1] + p.area[3] / 2.0];
                    let far = (mid[0] - feet.at[0]).hypot(mid[1] - feet.at[1]);
                    if inside(p, feet.at, 0.7) && (far < 1.6 || self.way.is_empty() && self.planned.1 > 0.0) {
                        if far > 0.1 { self.look = Some((facing(mid[0] - feet.at[0], mid[1] - feet.at[1]), now + 0.6)) }
                        self.out.push(Up::Touch { who: 0 });
                        self.stop();
                    }
                }
            },
            Errand::Read { note } => match s.map.notes.get(note) {
                None => self.stop(),
                Some(n) => if (n.1 - feet.at[0]).hypot(n.2 - feet.at[1]) < EYES * 0.8 || self.way.is_empty() && self.planned.1 > 0.0 {
                    self.look = Some((facing(n.1 - feet.at[0], n.2 - feet.at[1]), now + 0.6));
                    self.stop();
                    self.deeds.push(Deed::Read(note));
                }
            },
            Errand::Touch { who, sent } => match s.crowd.get(who).filter(|b| b.left.is_none()) {
                None => self.stop(),
                Some(b) => {
                    let far = (b.at[0] - feet.at[0]).hypot(b.at[1] - feet.at[1]);
                    if sent > 0.0 { if now - sent > 0.5 { self.stop() } }
                    else if far <= arm(b) || self.way.is_empty() && self.planned.1 > 0.0 && far <= AWAY {
                        self.look = Some((facing(b.at[0] - feet.at[0], b.at[1] - feet.at[1]), now + 0.6));
                        self.out.push(Up::Touch { who });
                        self.errand = Errand::Touch { who, sent: now };
                        self.way.clear();
                    }
                }
            },
            _ => {}
        }
    }

    /// The next foe for a button that is still down: near the pointer, or in the reach of the arm.
    fn another(&self, c: &Controls, s: &Sight, at: Spot) -> Option<Eid> {
        if let Some(b) = c.over.and_then(|w| s.crowd.get(w)).filter(|b| b.foe()) { return Some(b.id) }
        let reach = s.sheet.reach;
        let near = |b: &&Body, p: Spot, r: f32| (b.at[0] - p[0]).hypot(b.at[1] - p[1]) - b.girth() < r;
        s.crowd.all.values().filter(|b| b.foe() && (near(b, c.ground, 1.3) || reach < 4.0 && near(b, at, reach))).min_by(|a, b| { let d = |b: &Body| (b.at[0] - c.ground[0]).hypot(b.at[1] - c.ground[1]); d(a).total_cmp(&d(b)) }).map(|b| b.id)
    }

    fn within(&self, b: &Body, skill: SkillId, s: &Sight, feet: &Feet) -> bool {
        let k = skill.get();
        let p = b.ahead(feet.lag * 0.5);
        let far = (p[0] - feet.at[0]).hypot(p[1] - feet.at[1]) - b.girth();
        let range = range(skill, s);
        if range < 4.5 && throw(skill).is_none() { far <= numbers::BODY + range - (range * 0.2).min(0.35) } else { far <= range * 0.92 && (k.acts.iter().all(|a| !matches!(a, Act::Shoot { .. })) || s.map.sees(feet.at[0], feet.at[1], b.at[0], b.at[1])) }
    }

    /// Where to aim so that what flies or falls meets a foe that walks.
    fn lead(&self, b: &Body, skill: SkillId, s: &Sight, feet: &Feet) -> Spot {
        let p = b.ahead(0.0);
        let fly = throw(skill).map_or(0.0, |v| (p[0] - feet.at[0]).hypot(p[1] - feet.at[1]) / v);
        let q = b.ahead((feet.lag * 0.5 + self.beat(skill, s).0 + fly).min(0.9) * 0.85);
        if s.map.sees(p[0], p[1], q[0], q[1]) { q } else { p }
    }

    fn beat(&self, skill: SkillId, s: &Sight) -> (f32, f32) {
        let power = |of: Effect| s.now.effects.iter().filter(|e| e.effect == of).map(|e| e.power).fold(0.0, f32::max);
        numbers::beat(s.sheet, skill, skill == s.me.class.get().strike, power(Effect::Haste) - power(Effect::Chill))
    }

    fn charge(&self, s: &Sight) -> f32 { s.now.charge - self.spent.iter().map(|p| p.1).sum::<f32>() }
    pub fn rest(&self, skill: SkillId, s: &Sight, now: f64) -> f32 {
        let told = s.now.rests.iter().find(|r| r.0 == skill).map_or(0.0, |r| r.1 - (now - s.now_at) as f32);
        told.max(self.rests.get(&skill).map_or(0.0, |r| (r - now) as f32)).max(0.0)
    }
    fn refuse(&mut self, why: Why, now: f64) { if now - self.refused > 0.35 { self.refused = now; self.deeds.push(Deed::Refused(why)) } }

    /// Casts towards the pointer. False when it is too early and worth keeping.
    fn cast(&mut self, skill: SkillId, c: &Controls, s: &Sight, feet: &mut Feet, now: f64, fresh: bool) -> bool {
        let k = skill.get();
        let cost = cost(skill, s.me);
        if s.now.effects.iter().any(|e| matches!(e.effect, Effect::Silence)) && cost > 0.0 { if fresh { self.refuse(Why::Silence, now) } return true }
        if cost > self.charge(s) { if fresh { self.refuse(Why::Charge, now) } return true }
        let rest = self.rest(skill, s, now);
        if rest > 0.6 { if fresh { self.refuse(Why::Rest, now) } return true }
        if rest > 0.0 || now < self.free { return false }
        let friend = kind(skill);
        let pointed = c.over.and_then(|w| s.crowd.get(w)).filter(|b| b.alive() && if friend { matches!(b.what, Intro::Player { .. } | Intro::Helper { .. }) } else { b.foe() });
        match k.aim {
            Aim::Own => { self.begin(skill, feet.at, None, s, feet, now); }
            Aim::Target => {
                let near = pointed.or_else(|| self.soft(c, s, feet.at, 2.6, friend));
                match near {
                    Some(b) if self.within(b, skill, s, feet) => { let (id, at) = (b.id, self.lead(b, skill, s, feet)); self.begin(skill, at, Some(id), s, feet, now); }
                    Some(b) => self.fetch(skill, b.id),
                    None if friend => { self.begin(skill, feet.at, Some(s.id), s, feet, now); }
                    None => if fresh { self.refuse(Why::Target, now) },
                }
            }
            _ => {
                let near = pointed.or_else(|| if friend { None } else { self.soft(c, s, feet.at, if throw(skill).is_some() { 1.1 } else { 0.5 }, false) });
                let at = near.map_or(c.ground, |b| self.lead(b, skill, s, feet));
                let who = near.map(|b| b.id);
                // An arm's length does not reach a foe across the road: one walks up, unless something else leads the feet.
                let led = c.stand || now - self.keyed < KEYED || c.aim.is_some() && self.held.is_some();
                if let Some(b) = pointed && !led && arms(skill, s) && !self.within(b, skill, s, feet) { self.fetch(skill, b.id) }
                else if cost > 0.0 && walled(skill, at, s, feet) { if fresh { self.refuse(Why::Room, now) } }
                else { self.begin(skill, at, who, s, feet, now); }
            }
        }
        true
    }

    /// Goes into range first. A button that stays down does not plan the way anew.
    fn fetch(&mut self, skill: SkillId, who: Eid) {
        if self.errand != (Errand::Cast { skill, who }) { self.errand = Errand::Cast { skill, who }; self.plan_again() }
    }

    /// Whom the pointer nearly means: close to it on the ground, or close to the line from here to it.
    fn soft<'a>(&self, c: &Controls, s: &'a Sight, at: Spot, room: f32, friend: bool) -> Option<&'a Body> {
        let (dx, dy) = (c.ground[0] - at[0], c.ground[1] - at[1]);
        let long = dx.hypot(dy).max(0.1);
        s.crowd.all.values().filter(|b| if friend { b.alive() && matches!(b.what, Intro::Player { .. } | Intro::Helper { .. }) } else { b.foe() }).filter_map(|b| {
            let (ex, ey) = (b.at[0] - at[0], b.at[1] - at[1]);
            let near = (b.at[0] - c.ground[0]).hypot(b.at[1] - c.ground[1]) - b.girth();
            let along = (ex * dx + ey * dy) / long;
            let aside = (ex * dy - ey * dx).abs() / long - b.girth();
            // The body stands taller than its foot: the pointer on a chest means ground behind it.
            let line = along > 0.5 && along < long + 2.0 && aside < room * 0.35 && near < 3.0;
            (near < room || line && !friend).then_some((near.max(0.0) + aside.max(0.0), b))
        }).min_by(|a, b| a.0.total_cmp(&b.0)).map(|b| b.1)
    }

    /// Starts a skill at once, here and there.
    fn begin(&mut self, skill: SkillId, at: Spot, who: Option<Eid>, s: &Sight, feet: &mut Feet, now: f64) -> bool {
        let k = skill.get();
        let cost = cost(skill, s.me);
        if cost > self.charge(s) || self.rest(skill, s, now) > 0.0 || s.now.effects.iter().any(|e| matches!(e.effect, Effect::Stun)) { return false }
        let (windup, recover) = self.beat(skill, s);
        let swing = Swing::of(skill, now, windup, recover);
        let (whole, rest) = (beats(windup), beats(recover));
        let (dx, dy) = (at[0] - feet.at[0], at[1] - feet.at[1]);
        let long = dx.hypot(dy);
        let lands = now + whole;
        let mut held = 0.0f64;
        for a in &k.acts {
            match a {
                Act::Dash { distance, speed, .. } if long > 0.05 || *distance < 0.0 => {
                    let far = if k.aim == Aim::Way { distance.abs() } else { distance.abs().min(long) };
                    let way = if long > 0.05 { [dx / long * distance.signum(), dy / long * distance.signum()] } else { [0.0; 2] };
                    held = beats(far / speed.max(1.0));
                    feet.dash(way, *speed, far, lands);
                }
                Act::Beam { seconds, .. } => held = held.max(beats(*seconds)),
                _ => {}
            }
        }
        if matches!(self.errand, Errand::Cast { skill: k, .. } if k == skill) { self.errand = Errand::None; self.way.clear() }
        self.free = lands + held + rest;
        self.rooted = lands + held;
        self.rests.insert(skill, now + f64::from(k.rest * (1.0 - s.sheet.get(Stat::Cooldown)).clamp(0.5, 1.0)));
        if cost > 0.0 { self.spent.push((now, cost)) }
        if long > 0.05 { self.look = Some((facing(dx, dy), self.free)) }
        if let Some(w) = who && w != s.id { self.target = Some(w) }
        self.swing = Some(swing);
        self.out.push(Up::Do { skill, x: at[0], y: at[1], target: who });
        self.deeds.push(Deed::Cast(skill, at));
        true
    }

    fn roll(&mut self, c: &Controls, s: &Sight, feet: &mut Feet, now: f64) {
        let mut way = ground_way(c.walk[0], c.walk[1]);
        if way == [0.0; 2] { let (dx, dy) = (c.ground[0] - feet.at[0], c.ground[1] - feet.at[1]); let long = dx.hypot(dy); if long < 0.1 { return } way = [dx / long, dy / long] }
        let to = [feet.at[0] + way[0] * 4.0, feet.at[1] + way[1] * 4.0];
        if feet.dashing() { return }
        match SkillId::find("roll") {
            Some(roll) => {
                if self.rest(roll, s, now) > 0.0 { self.next = Some((roll, now + 0.4, None)); return }
                // What a roll breaks off before it lands costs nothing.
                if let Some(w) = self.swing.filter(|w| now < w.lands()) { self.rests.remove(&w.skill); self.spent.retain(|p| p.0 != w.from) }
                self.stop();
                self.begin(roll, to, None, s, feet, now);
            }
            None => self.go([feet.at[0] + way[0] * 2.0, feet.at[1] + way[1] * 2.0]),
        }
    }

    /// Uses the nearest thing, or the named place where one stands.
    fn grab(&mut self, c: &Controls, s: &Sight, at: Spot) {
        match self.near(c, s, at) {
            Some(Near::Thing(who)) => self.reach(who, s),
            Some(Near::Place(place)) => { self.errand = Errand::Act { place }; self.plan_again() }
            Some(Near::Note(note)) => { self.errand = Errand::Read { note }; self.plan_again() }
            None => self.out.push(Up::Touch { who: 0 }),
        }
    }

    /// What the key would use: what is under the pointer and at hand, or else the nearest. Who waits for one and what a quest asks for count as nearer than they are.
    pub fn near(&self, c: &Controls, s: &Sight, at: Spot) -> Option<Near> {
        let use_of = |b: &Body| {
            if b.left.is_some() { return None }
            let far = (b.at[0] - at[0]).hypot(b.at[1] - at[1]) - b.girth();
            let first = match b.what {
                Intro::Player { .. } if matches!(b.doing, rules::wire::Doing::Down) => -3.0,
                Intro::Loot { .. } => 0.0,
                Intro::Npc { npc } => match econ::tale::mark(s.me, npc, s.unix) { Some(Mark::Ends) => -2.0, Some(Mark::News) => -1.0, _ => 0.5 },
                Intro::Station { .. } => 0.5,
                Intro::Node { node, left, .. } if left > 0 => if asked(node, s.me) { -1.5 } else { 0.5 },
                Intro::Portal { .. } => 1.5,
                _ => return None,
            };
            (far < 5.0).then_some((far + first, Near::Thing(b.id)))
        };
        if let Some(n) = c.note { return Some(Near::Note(n)) }
        if let Some((_, n)) = c.over.and_then(|w| s.crowd.get(w)).and_then(use_of) { return Some(n) }
        let down = |b: &Body| matches!(b.what, Intro::Player { .. }) && b.id != s.id && (b.at[0] - at[0]).hypot(b.at[1] - at[1]) < 3.0 && matches!(b.doing, rules::wire::Doing::Down);
        if !s.crowd.all.values().any(down) && let Some(p) = wanted(s.map, s.me).into_iter().find(|p| inside(&s.map.places[*p], at, 0.9)) { return Some(Near::Place(p)) }
        let notes = s.map.notes.iter().enumerate().filter_map(|(i, n)| { let far = (n.1 - at[0]).hypot(n.2 - at[1]); (far < EYES).then_some((far + 0.5, Near::Note(i))) });
        s.crowd.all.values().filter_map(use_of).chain(notes).min_by(|a, b| a.0.total_cmp(&b.0)).map(|n| n.1)
    }

    /// Uses the same thing that the slot in the window shows.
    fn swallow(&mut self, s: &Sight, now: f64, life: bool) {
        match ui::remedy(s.me, s.rests, life, now) { Some((i, _)) => self.out.push(Up::Use { at: Place::Bag(i as u8) }), None => self.refuse(Why::Nothing, now) }
    }

    /// Where to walk in the next step: a vector of length 1 or less.
    pub fn way(&mut self, c: &Controls, s: &Sight, ways: &mut Ways, feet: &Feet, now: f64) -> Spot {
        if now < self.rooted || s.now.down.is_some() { return [0.0; 2] }
        if c.walk != [0.0; 2] { return ground_way(c.walk[0], c.walk[1]) }
        if c.stand && self.held.is_some() { return [0.0; 2] }
        // One does not walk away from the blow that one is about to repeat.
        let (to, near, again, reach): (Spot, f32, f64, usize) = match self.errand {
            Errand::None | Errand::Pause { .. } => return [0.0; 2],
            Errand::Go { to } => (to, 0.0, 9.0, 60_000),
            Errand::Lead => (c.ground, 0.0, 0.12, 12_000),
            Errand::Fight { who, .. } | Errand::Cast { who, .. } => {
                let skill = if let Errand::Cast { skill, .. } = self.errand { skill } else { s.me.class.get().strike };
                let Some(b) = s.crowd.get(who) else { return [0.0; 2] };
                if self.within(b, skill, s, feet) { return [0.0; 2] }
                let range = range(skill, s);
                let near = if s.map.sees(feet.at[0], feet.at[1], b.at[0], b.at[1]) { range * 0.75 + b.girth() } else { (range * 0.75).min(2.0) + b.girth() };
                (b.ahead(feet.lag * 0.5), near, 0.2, 30_000)
            }
            Errand::Act { place } => { let Some(p) = s.map.places.get(place) else { return [0.0; 2] }; ([p.area[0] + p.area[2] / 2.0, p.area[1] + p.area[3] / 2.0], 1.0, 9.0, 60_000) }
            Errand::Read { note } => { let Some(n) = s.map.notes.get(note) else { return [0.0; 2] }; ([n.1, n.2], EYES * 0.6, 9.0, 60_000) }
            Errand::Touch { sent, .. } if sent > 0.0 => return [0.0; 2],
            Errand::Touch { who, .. } => { let Some(b) = s.crowd.get(who) else { return [0.0; 2] }; (b.at, arm(b) * 0.8, 0.4, 60_000) }
        };
        let moved = (to[0] - self.planned.0[0]).hypot(to[1] - self.planned.0[1]);
        if self.planned.1 == f64::MIN || moved > 0.2 && now - self.planned.1 >= again.min(0.4) || now - self.planned.1 >= again && self.way.is_empty() {
            self.way = ways.find(s.map, feet.at, to, near, reach);
            self.planned = (to, now);
        }
        let stride = feet.stride(s.map).max(0.01);
        loop {
            let Some(&p) = self.way.first() else { if matches!(self.errand, Errand::Go { .. }) { self.errand = Errand::None } return [0.0; 2] };
            let (dx, dy) = (p[0] - feet.at[0], p[1] - feet.at[1]);
            let far = dx.hypot(dy);
            if far < 0.06 || self.way.len() > 1 && far < 0.6 && ways.straight(s.map, feet.at, self.way[1]) { self.way.remove(0); continue }
            let k = (far / stride).min(1.0) / far;
            return [dx * k, dy * k];
        }
    }
}

/// Seconds that something lasts on the server, which counts in whole steps.
fn beats(seconds: f32) -> f64 { f64::from((seconds / STEP - 0.02).ceil().max(0.0)) * f64::from(STEP) }

/// Speed of a person now, without what the ground does.
pub fn speed(me: &Character, sheet: &Sheet, now: &Now) -> f32 { numbers::pace(sheet, me.weight()) * numbers::hurry(now.effects.iter().map(|c| (c.effect, c.power))) * if me.class.get().hand && now.charge <= 0.0 { 0.5 } else { 1.0 } }

#[cfg(test)]
mod tests {
    use super::*;
    use crate::path::tests::field;
    use rules::content::{ClassId, MonsterId};
    use rules::wire::{Doing, Frame, Seen};

    struct Yard { map: Map, ways: Ways, crowd: Crowd, me: Character, now: Now, feet: Feet, hand: Hand, t: f64, sent: Vec<(f64, Up)> }
    impl Yard {
        fn new(class: &str, walls: &str) -> Yard {
            let map = field(walls);
            let mut me = Character::new("Wick".into(), ClassId::of(class), 0, map.id, [10.0, 10.0]);
            me.bar[1] = me.class.get().strike.into();
            let ways = Ways::new(&map, numbers::BODY);
            let now = Now { charge: 100.0, life: 100.0, ..Now::default() };
            Yard { ways, map, crowd: Crowd::default(), me, now, feet: Feet::new([10.0, 10.0]), hand: Hand::default(), t: 10.0, sent: vec![] }
        }
        fn foe(&mut self, id: Eid, x: f32, y: f32, life: u8) {
            let kind = MonsterId::of("stray");
            let known = self.crowd.get(id).is_some();
            let seen = Seen { id, x, y, face: 0, doing: if life == 0 { Doing::Dead } else { Doing::Stand }, life, effects: 0, intro: (!known).then(|| Box::new(Intro::Monster { kind, level: 1, named: None, boss: false })) };
            self.crowd.hear(&Frame { tick: (self.t * 20.0) as u32, seen: vec![seen], ..Default::default() }, 1, self.t);
        }
        fn run(&mut self, seconds: f64, mut c: impl FnMut(f64) -> Controls) {
            let from = self.t;
            while self.t < from + seconds {
                let c = c(self.t - from);
                self.crowd.flow(self.t, 0.01, 1);
                let sheet = numbers::sheet(&self.me);
                self.feet.speed = speed(&self.me, &sheet, &self.now);
                let s = Sight { map: &self.map, crowd: &self.crowd, me: &self.me, sheet: &sheet, now: &self.now, now_at: self.t, rests: &[0.0; 3], id: 1, unix: 0 };
                self.hand.hear(&c, &s, &mut self.feet, self.t);
                while self.feet.due(self.t) { let w = self.hand.way(&c, &s, &mut self.ways, &self.feet, self.t); if let Some(u) = self.feet.step(&self.map, w, self.t) { self.sent.push((self.t, u)) } }
                let t = self.t;
                self.sent.extend(self.hand.out.drain(..).map(|u| (t, u)));
                self.t += 0.01;
            }
        }
        fn blows(&self) -> usize { self.sent.iter().filter(|s| matches!(s.1, Up::Do { .. })).count() }
    }
    fn left(t: f64, until: f64) -> Press { Press { down: t < until, hit: t < 0.005, up: false } }

    #[test]
    fn a_click_walks_there_at_once_and_around() {
        let mut y = Yard::new("warden", "[[20, 0, 21, 30]]");
        y.run(16.0, |t| Controls { left: left(t, 0.05), ground: [30.0, 10.0], ..Default::default() });
        assert!(y.sent[0].0 < 10.02, "the first step comes at the click");
        assert!((y.feet.at[0] - 30.0).hypot(y.feet.at[1] - 10.0) < 0.1, "{:?}", y.feet.at);
        assert_eq!(y.hand.errand, Errand::None);
    }

    #[test]
    fn a_held_button_follows_the_pointer_and_lets_go() {
        let mut y = Yard::new("warden", "[]");
        y.run(1.0, |t| Controls { left: left(t, 0.9), ground: [10.0 + 20.0 * t as f32, 10.0], ..Default::default() });
        let at = y.feet.at;
        assert!(at[0] > 13.0 && at[0] < 15.0, "{at:?}");
        y.run(1.0, |_| Controls::default());
        assert!((y.feet.at[0] - at[0]).abs() < 0.3);
    }

    #[test]
    fn a_held_button_keeps_striking_the_same_foe() {
        let mut y = Yard::new("warden", "[]");
        y.foe(5, 14.0, 10.0, 255);
        y.run(3.0, |t| Controls { left: left(t, 9.0), over: (t < 0.1).then_some(5), ground: [18.0 - t as f32 * 4.0, 10.0], ..Default::default() });
        assert!(y.blows() >= 3, "{} blows", y.blows());
        assert!(y.feet.at[0] > 11.0 && y.feet.at[0] < 13.6, "{:?}", y.feet.at);
        y.foe(5, 14.0, 10.0, 0);
        let (n, at) = (y.blows(), y.feet.at);
        y.run(1.0, |_| Controls { left: Press { down: true, ..Default::default() }, ground: [6.0, 10.0], ..Default::default() });
        assert!(y.blows() == n && (y.feet.at[0] - at[0]).abs() < 0.1, "it does not wander off when the foe falls");
    }

    #[test]
    fn the_key_prefers_what_a_quest_asks_for() {
        let mut y = Yard::new("breaker", "[]");
        let (q, node, item) = rules::content().quests.iter().enumerate().find_map(|(i, q)| match q.steps.first()?.goal {
            Goal::Hold(item, n) if n > 0 => Some((rules::content::QuestId(i as u16), rules::content().nodes.iter().position(|n| yields(n.loot, item))?, item)),
            _ => None,
        }).expect("a quest that begins with things to be found");
        let other = rules::content().nodes.iter().position(|n| !yields(n.loot, item)).unwrap();
        let seen = [(5, 10.8, other), (6, 12.0, node)].map(|(id, x, n)| Seen { id, x, y: 10.0, face: 0, doing: Doing::Stand, life: 100, effects: 0, intro: Some(Box::new(Intro::Node { node: NodeId(n as u16), left: 1, look: 0 })) });
        y.crowd.hear(&Frame { tick: 200, seen: seen.to_vec(), ..Default::default() }, 1, y.t);
        let near = |y: &Yard| { let sheet = numbers::sheet(&y.me); y.hand.near(&Controls::default(), &Sight { map: &y.map, crowd: &y.crowd, me: &y.me, sheet: &sheet, now: &y.now, now_at: y.t, rests: &[0.0; 3], id: 1, unix: 0 }, [10.0, 10.0]) };
        assert_eq!(near(&y), Some(Near::Thing(5)));
        y.me.quests.insert(q, Progress::On { step: 0, count: 0 });
        assert_eq!(near(&y), Some(Near::Thing(6)));
    }
    #[test]
    fn a_note_is_read_from_where_it_can_be_seen() {
        let (mut y, note) = (Yard::new("breaker", "[]"), rules::content::NoteId::all().next().expect("a note"));
        y.map.notes.push((note, 16.0, 10.0));
        y.run(3.0, |t| Controls { note: Some(0), left: left(t, 0.05), ..Controls::default() });
        assert_eq!(y.hand.deeds.iter().filter(|d| matches!(d, Deed::Read(0))).count(), 1);
        assert!((16.0 - y.feet.at[0]).abs() < EYES);
    }

    #[test]
    fn a_click_on_a_foe_is_one_blow() {
        let mut y = Yard::new("breaker", "[]");
        y.foe(5, 13.0, 10.0, 255);
        y.run(3.0, |t| Controls { left: left(t, 0.05), over: Some(5), ground: [13.0, 10.0], ..Default::default() });
        assert_eq!(y.blows(), 1);
    }

    #[test]
    fn whoever_walks_by_keys_strikes_with_the_button() {
        let mut y = Yard::new("breaker", "[]");
        y.run(3.0, |t| Controls { walk: if t < 2.0 { [1.0, 0.0] } else { [0.0; 2] }, left: Press { down: t > 0.5 && t < 2.6, hit: (t - 0.505).abs() < 0.005, up: false }, ground: [4.0, 4.0], ..Default::default() });
        assert!(y.blows() >= 2, "{} blows", y.blows());
        let at = y.feet.at;
        assert!(at[0] > 11.0 && at[1] < 9.0, "it walks on between them: {at:?}");
        y.run(2.0, |_| Controls::default());
        y.run(2.0, |t| Controls { left: left(t, 0.05), ground: [4.0, 4.0], ..Default::default() });
        assert!((y.feet.at[0] - at[0]).abs() > 1.0, "a while after the keys the button walks again");
    }

    #[test]
    fn a_second_finger_casts_and_the_first_goes_on_leading() {
        let mut y = Yard::new("breaker", "[]");
        // The first finger leads to the right, the second taps far to the left.
        let mut n = 0;
        y.run(2.0, |t| {
            let mut c = Controls { left: left(t, 9.0), ground: [30.0, 10.0], ..Default::default() };
            if t > 1.0 && n == 0 { n = 1; c.skills[0] = Press { hit: true, ..Default::default() }; c.aim = Some(([2.0, 10.0], None)) }
            c
        });
        let aims: Vec<f32> = y.sent.iter().filter_map(|u| match &u.1 { Up::Do { x, .. } => Some(*x), _ => None }).collect();
        assert_eq!(aims.len(), 1, "{aims:?}");
        assert!(aims[0] < 5.0, "the blow goes where the second finger was: {aims:?}");
        assert!(matches!(y.hand.errand, Errand::Lead), "{:?}", y.hand.errand);
    }

    #[test]
    fn a_short_skill_walks_up_to_the_foe_under_the_pointer() {
        let press = |t: f64, stand: bool| { let mut c = Controls { over: Some(5), ground: [18.0, 10.0], stand, ..Default::default() }; c.skills[1] = left(t, 0.05); c };
        for stand in [false, true] {
            let mut y = Yard::new("breaker", "[]");
            y.me.bar[1] = Some(SkillId::of("breaker_drop"));
            y.foe(5, 18.0, 10.0, 255);
            y.run(3.0, |t| press(t, stand));
            assert_eq!(y.blows(), 1);
            if stand { assert!(y.feet.at[0] < 10.1, "{:?}", y.feet.at) } else { assert!(y.feet.at[0] > 14.0 && matches!(y.hand.errand, Errand::None), "{:?} {:?}", y.feet.at, y.hand.errand) }
        }
    }

    #[test]
    fn nobody_charges_into_a_wall() {
        for (walls, blows) in [("[]", 1), ("[[10.8, 5, 11.8, 15]]", 0)] {
            let mut y = Yard::new("warden", walls);
            y.me.bar[1] = Some(SkillId::of("warden_ram"));
            y.run(1.0, |t| { let mut c = Controls { ground: [18.0, 10.0], ..Default::default() }; c.skills[1] = left(t, 0.05); c });
            assert_eq!(y.blows(), blows, "walls {walls}");
            assert_eq!(y.hand.deeds.contains(&Deed::Refused(Why::Room)), blows == 0);
        }
    }

    #[test]
    fn a_skill_pressed_too_early_comes_out_when_it_can() {
        let mut y = Yard::new("outrider", "[]");
        let hit = |on: bool| { let mut c = Controls { ground: [20.0, 10.0], ..Default::default() }; c.skills[1] = Press { down: false, hit: on, up: false }; c };
        y.run(0.3, |t| hit(t < 0.005 || (t - 0.2).abs() < 0.005));
        assert_eq!(y.blows(), 1);
        y.run(1.0, |_| hit(false));
        let times: Vec<f64> = y.sent.iter().filter(|s| matches!(s.1, Up::Do { .. })).map(|s| s.0).collect();
        assert_eq!(times.len(), 2);
        let (a, b) = numbers::beat(&numbers::sheet(&y.me), y.me.class.get().strike, true, 0.0);
        assert!((times[1] - times[0] - beats(a) - beats(b)).abs() < 0.02);
    }
}

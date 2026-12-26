//! The simulation of every map, twenty steps a second, without clock or network.
//!
//! The server calls `enter` when somebody picks a character, `tell` for each message after that, `step` twenty times
//! a second, and `take` after each step for what has to be sent. `Hello`, `Register`, `Login`, `Logout`, `Make`,
//! `Forget`, `Enter`, `Leave`, `AgentKey` and `Pass` belong to the server: `tell` does nothing with them. `pass` carries
//! out a `Pass`.
//!
//! A `Frame` holds what changed since the last one for the same key. Waiting frames may be merged: the last `Seen` of
//! each id wins and keeps an earlier `intro`, and `gone` adds up. Who leaves while down is still down on the next `enter`.

pub mod account;
mod body;
#[cfg(test)]
mod bouts;
mod cast;
mod crew;
mod errand;
mod glance;
mod mind;
mod path;
mod people;
pub mod saves;
mod shift;
mod sight;
mod time;
#[cfg(test)]
mod trial;
mod voices;
mod work;
mod zone;

pub use glance::{Errand, Glance, Kind, Near, Ready, State, Talk, Task, Way};
pub use rules::numbers::BODY;
pub use shift::{Tally, Order, Plan, Shift};

use econ::intake::Intake;
use econ::market::{Exchange, Stalls, Town};
use people::Player;
use rules::chance::Dice;
use rules::content::MapId;
use rules::wire::{Down, Eid, Place, Rate, Up};
use rules::{Character, Map, PACE, STEP};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap};
use zone::{What, Zone};

/// A slow client loads a map for more than a minute.
const SPARED: u32 = 90 * rules::TICKS;
/// `Up::Touch` with this number acts on the named place where one stands.
pub const HERE: Eid = 0;
/// Seconds that things lie on the ground after a fall.
const LIES: f32 = 1200.0;

/// One stay of one character in the world. A key is never used twice.
pub type Key = u32;

/// Who plays.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Hand { Person, Agent }

/// Who gets what is passed on: somebody who is here, or a character that is not in the world.
pub enum Other<'a> { Here(Key), Away(&'a mut Character) }

/// What the world remembers between two runs, besides the characters.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Saved {
    /// Seconds since the first morning.
    pub clock: f64,
    pub exchanges: Vec<Exchange>,
    pub stalls: Vec<(MapId, Stalls)>,
    pub town: Town,
    pub intake: Option<Intake>,
    pub crews: Vec<crew::Crew>,
}

impl Saved {
    /// Brings every number into its limits, so that none can hold the world or break it.
    fn mended(mut self, now: u64) -> Saved {
        // The hour stays. Beyond this a step would be too small for the clock.
        if !(0.0..1e9).contains(&self.clock) { self.clock = if self.clock.is_finite() { self.clock.rem_euclid(f64::from(rules::numbers::DAY)) } else { 0.0 } }
        for (_, s) in &mut self.stalls { s.renew(now) }
        self.town.renew();
        for c in &mut self.crews { c.renew() }
        self
    }
}

/// Something of a person that lies on the ground, only for them.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Lying { pub map: MapId, pub at: [f32; 2], pub thing: rules::person::Stack, /** Seconds until it is gone. */ pub left: f32 }

pub struct World {
    zones: Vec<Zone>,
    at: HashMap<MapId, usize>,
    people: BTreeMap<Key, Player>,
    crews: BTreeMap<u32, crew::Crew>,
    out: Vec<(Key, Down)>,
    asked: Vec<(Key, Up)>,
    dice: Dice,
    /// Seconds since the first morning.
    clock: f64,
    /// Seconds left of the silence of 04:10.
    silence: f32,
    tick: u32,
    now: u64,
    last: Key,
    exchanges: BTreeMap<MapId, Exchange>,
    stalls: BTreeMap<MapId, Stalls>,
    /// What townspeople bought today.
    town: Town,
    intake: Intake,
    /// Long ways that may still be looked for in this step.
    searches: u32,
    /// Steps for which a person who arrives is left alone, unless they move first.
    spares: u32,
}

impl World {
    /// Needs one map at least. `now` is in Unix seconds.
    pub fn new(maps: Vec<Map>, saved: Option<Saved>, seed: u64, now: u64) -> World {
        assert!(!maps.is_empty(), "a world needs a map");
        let saved = saved.unwrap_or_default().mended(now);
        let seed = (seed ^ seed >> 32) as u32;
        let mut exchanges: BTreeMap<MapId, Exchange> = saved.exchanges.into_iter().map(|mut e| { e.renew(); (e.map, e) }).collect();
        for m in &maps { if !exchanges.contains_key(&m.id) && let Some(e) = Exchange::open(m.id) { exchanges.insert(m.id, e); } }
        let mut intake = saved.intake.unwrap_or_default();
        if intake.renew().is_some() { for e in exchanges.values_mut() { e.cheer = econ::intake::CHEER } }
        let at = maps.iter().enumerate().map(|(i, m)| (m.id, i)).collect();
        World {
            zones: maps.into_iter().enumerate().map(|(i, m)| Zone::new(m, seed.wrapping_add(i as u32 * 977), 1)).collect(), at, people: BTreeMap::new(), crews: (1..).zip(saved.crews).collect(), out: vec![], asked: vec![], dice: Dice::new(seed ^ 0x5EED),
            clock: saved.clock, silence: 0.0, tick: 1, now, last: 0, exchanges, stalls: saved.stalls.into_iter().collect(), town: saved.town, intake, searches: 0,
            // Most trials let people stand still and be struck.
            spares: if cfg!(test) { 0 } else { SPARED },
        }
    }

    /// Puts a character on its map, at the start of it when the saved place does not fit. The first messages for the
    /// key are `Enter` and `Me`, and the first `Frame` after each `Enter` is whole.
    pub fn enter(&mut self, character: Character, hand: Hand) -> Key { self.arrive(character, hand) }

    /// Changes who plays somebody who is here. An errand ends when a person takes over. Nothing is sent to the key.
    pub fn hand(&mut self, key: Key, hand: Hand) { self.change_hand(key, hand) }

    /// Queues `Enter`, `Me` and a whole `Frame` for the key again, and changes nothing.
    pub fn again(&mut self, key: Key) { self.greet(key) }

    /// A message of a client. An unknown key is ignored. `Step`, `Do` and `Touch` end the errand in hand.
    pub fn tell(&mut self, key: Key, up: Up) {
        if !self.people.contains_key(&key) { return }
        if matches!(up, Up::Step { .. } | Up::Do { .. } | Up::Touch { .. }) { self.end_errand(key, "Stopped."); self.end_shift(key, State::Failed, "Somebody took over.") }
        self.heed(key, up);
    }

    /// One twentieth of a second. `now` is in Unix seconds.
    pub fn step(&mut self, now: u64) {
        self.now = now;
        self.tick += 1;
        self.searches = 1;
        self.pass_time();
        let keys: Vec<Key> = self.people.keys().copied().collect();
        for key in &keys { self.live(*key) }
        for z in 0..self.zones.len() {
            self.zones[z].step(self.tick);
            for e in std::mem::take(&mut self.zones[z].events) { self.answer_for(z, e) }
        }
        if self.tick % PACE == 0 {
            for key in &keys { self.settle(*key) }
            for z in &mut self.zones { if !z.sleeps() { z.frames(&mut self.out) } }
        }
    }

    /// What has to be sent since the last call, in order.
    pub fn take(&mut self) -> Vec<(Key, Down)> { std::mem::take(&mut self.out) }

    /// Takes somebody out of the world. `None` when nobody has this key.
    pub fn leave(&mut self, key: Key) -> Option<Character> { self.depart(key) }

    /// What lies on the ground for somebody alone, such as what they dropped by falling.
    pub fn lying(&self, key: Key) -> Vec<Lying> {
        self.zones.iter().flat_map(|z| z.things.iter().map(move |t| (z.map.id, t))).filter_map(|(map, t)| match &t.what {
            What::Loot { thing: Some(s), owner: Some(o), free: u32::MAX, ends, .. } if *o == key && !t.gone => Some(Lying { map, at: [t.x, t.y], thing: s.clone(), left: ends.saturating_sub(self.tick) as f32 * STEP }),
            _ => None,
        }).collect()
    }

    /// Takes that off the ground, right before `leave`.
    pub fn lift(&mut self, key: Key) -> Vec<Lying> {
        let all = self.lying(key);
        if !all.is_empty() {
            for z in &mut self.zones {
                for t in &mut z.things { if let What::Loot { thing: Some(_), owner: Some(o), free: u32::MAX, .. } = &t.what && *o == key { t.gone = true } }
                z.tidy();
            }
        }
        all
    }

    /// Lays it on the ground again, right after `enter`.
    pub fn lay_out(&mut self, key: Key, all: Vec<Lying>) {
        for l in all {
            let Some(z) = self.at.get(&l.map).map(|z| &mut self.zones[*z]) else { continue };
            let at = if l.at.iter().all(|v| (0.0..1e5).contains(v)) { l.at } else { z.map.start };
            let at = z.ways.nearest(at, 0, 6).unwrap_or(z.map.start);
            let ends = self.tick + (l.left.clamp(1.0, LIES) / STEP) as u32;
            z.put(at[0], at[1], What::Loot { thing: Some(l.thing), cells: 0, owner: Some(key), free: u32::MAX, ends });
        }
    }

    /// Someone who no longer exists leaves the stalls and the list at the Intake.
    pub fn forget(&mut self, name: &str) { for s in self.stalls.values_mut() { s.forget(name) } self.intake.forget(name) }

    /// Tells the account of somebody, right after `enter`. The town buys only from those who have one.
    pub fn account(&mut self, key: Key, id: i64) { if let Some(p) = self.people.get_mut(&key) { p.account = Some(id) } }

    /// Says whose hand somebody is. To be called right after `enter`.
    pub fn owner(&mut self, key: Key, of: Option<String>) { self.belong(key, of) }

    /// Moves a thing from the bag of somebody at the lockers to the stash of another character of the account. The server
    /// knows who that may be. `Err` says in words why not, and then nothing has changed.
    pub fn pass(&mut self, from: Key, at: Place, count: u16, to: Other) -> Result<(), String> {
        let r = self.hand_over(from, at, count, to);
        if let Err(why) = &r { self.refused(from, why.clone()) }
        r
    }

    /// Messages that a hand at work raises by itself and that only the server can carry out: `Pass`. To be taken after
    /// each `step`.
    pub fn asks(&mut self) -> Vec<(Key, Up)> { std::mem::take(&mut self.asked) }

    /// The server will not carry out what a hand asked for.
    pub fn refuse(&mut self, key: Key, why: String) { self.refused(key, why) }

    /// Gives somebody a list of orders that repeats without anybody asking. An errand, or a step, a skill or a touch that
    /// is told, ends it. See `Shift`.
    pub fn work(&mut self, key: Key, plan: Plan) -> Result<(), String> { let shift = Shift::new(plan)?; self.resume(key, shift) }

    /// Goes on with work that was broken off by a restart.
    pub fn resume(&mut self, key: Key, shift: Shift) -> Result<(), String> { self.take_up(key, shift) }

    /// What the exchange of the map asks and pays, as it is shown to this character. `None` where there is none.
    pub fn rates(&self, key: Key) -> Option<Vec<Rate>> { let c = &self.people.get(&key)?.c; Some(self.exchanges.get(&c.map)?.rows(econ::is_hand(c))) }

    /// How the work goes, or how the last one ended.
    pub fn shift(&self, key: Key) -> Option<Shift> { self.people.get(&key)?.shift.as_ref().map(|s| s.shift.clone()) }

    /// What a hand did since the last call. `None` for people.
    pub fn report(&mut self, key: Key) -> Option<Tally> { let p = self.people.get_mut(&key)?; p.robot.then(|| std::mem::take(&mut p.tally)) }

    /// The character as it is now, for saving.
    pub fn character(&self, key: Key) -> Option<&Character> { self.people.get(&key).map(|p| &p.c) }

    /// The key of somebody in the world, by name, without regard to case.
    pub fn find(&self, name: &str) -> Option<Key> { self.people.iter().find(|p| p.1.c.name.eq_ignore_ascii_case(name)).map(|p| *p.0) }

    pub fn save(&self) -> Saved { Saved { clock: self.clock, exchanges: self.exchanges.values().cloned().collect(), stalls: self.stalls.iter().map(|(m, s)| (*m, s.clone())).collect(), town: self.town.clone(), intake: Some(self.intake.clone()), crews: self.lasting_crews() } }

    /// People in the world.
    pub fn online(&self) -> usize { self.people.len() }

    /// What somebody can see and do, in words and numbers.
    pub fn glance(&self, key: Key) -> Option<Glance> { self.describe(key) }

    /// Gives somebody a thing to do, whoever plays them. It goes on until it ends, fails or another takes its place:
    /// see `Glance::task`. `Err` says in words why it cannot begin.
    pub fn errand(&mut self, key: Key, errand: Errand) -> Result<(), String> {
        if !matches!(errand, Errand::Say { .. } | Errand::Drink) { self.end_shift(key, State::Failed, "Another order came.") }
        self.begin_errand(key, errand)
    }

    fn seconds(&self, s: f32) -> u32 { (s / STEP).round() as u32 }
}

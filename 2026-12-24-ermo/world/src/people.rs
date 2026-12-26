//! Characters in the world: how they come and go, and what their owners ask for.

use crate::body::{Card, Nums, Side, Stage};
use crate::cast::{hostile, pulse};
use crate::errand::Job;
use crate::shift::Running;
use crate::sight::Viewer;
use crate::work::Work;
use crate::zone::{What, Zone};
use crate::{BODY, HERE, Hand, Key, LIES, Tally, Other, World, voices};
use econ::tale::{self, Turn};
use econ::{bag, grow, make, market};
use rules::content::{Act, Aim, Desk, Effect, Family, ItemKind, MapId, NpcId, SkillId, Stat, StationId};
use rules::map::within;
use rules::numbers::{self, Sheet};
use rules::person::{Progress, Stack};
use rules::wire::{Channel, Doing, Down, Eid, News, Place, Stalls, Tone, Up};
use rules::{Character, TICKS, dist, facing};
use std::collections::VecDeque;

/// Metres from which one can use a thing.
pub const TOUCH: f32 = 2.4;
/// Steps that may come at once after a pause of the network.
const BURST: f32 = 12.0;
/// Steps and wishes that may wait for the end of one's own blow.
const KEPT: usize = 16;
/// Steps after an arrival in which a step or a skill may still be meant for the map before.
const LATE: u32 = 2 * TICKS;
/// Flag of a character who left while down: seconds that were left.
const FELL: &str = "down";

#[derive(Clone, Copy, Debug)]
pub struct Wish { skill: SkillId, at: [f32; 2], target: Option<Eid>, until: u32 }

enum Verdict { Done, Wait, No }

pub struct Player {
    pub c: Character,
    pub hand: Hand,
    pub zone: usize,
    pub eid: Eid,
    pub sheet: Sheet,
    /// The owner has to hear of a change.
    changed: bool,
    told: u32,
    steps: f32,
    wish: Option<Wish>,
    /// What came during one's own blow, in order. A step in here is not acknowledged yet.
    kept: VecDeque<Up>,
    /// Messages that may still be said, near and far.
    voice: [f32; 2],
    grumbled: u32,
    pub talk: Option<tale::Talk>,
    pub desk: Option<(Desk, Option<NpcId>)>,
    /// Where the talk, the desk or the station is.
    pub spot: [f32; 2],
    pub work: Option<Work>,
    /// Step from which each sort of medicine works again.
    pub uses: [u32; 4],
    pub crew: Option<u32>,
    pub invited: Option<(Key, u32)>,
    pub job: Option<Job>,
    /// The fight of somebody without an errand.
    pub guard: Option<Job>,
    pub heard: VecDeque<String>,
    pub places: Vec<String>,
    /// Step from which a radio may speak to them again, and what they heard last from one.
    pub tuned: u32,
    pub aired: Option<&'static str>,
    /// A hand, which only an agent drives, and whose it is.
    pub robot: bool,
    pub of: Option<String>,
    pub account: Option<i64>,
    pub shift: Option<Running>,
    pub tally: Tally,
    /// Cells at the last look, for the tally.
    purse: u32,
}

impl Player {
    /// Writes in the tally of a hand.
    pub fn note_down(&mut self, f: impl FnOnce(&mut Tally)) { if self.robot { f(&mut self.tally) } }
}

/// Which medicine rests with which.
fn sort_of(u: &rules::content::Use) -> usize { if u.gives.iter().any(|g| g.effect == Effect::Fed) { 2 } else if u.life > 0.0 { 0 } else if u.charge > 0.0 { 1 } else { 3 } }

impl World {
    pub fn note(&mut self, key: Key, text: impl Into<String>, kind: Tone) {
        let text = text.into();
        self.hear(key, text.clone());
        self.out.push((key, Down::Note { text, kind }));
    }
    pub fn hear(&mut self, key: Key, text: String) { if let Some(p) = self.people.get_mut(&key) { p.heard.push_back(text); while p.heard.len() > 24 { p.heard.pop_front(); } } }
    /// Tells a refusal.
    fn or_note<T>(&mut self, key: Key, r: Result<T, String>) -> Option<T> { match r { Ok(t) => Some(t), Err(why) => { self.note(key, why, Tone::Bad); None } } }
    pub fn news(&mut self, key: Key, news: News) { self.out.push((key, Down::News(vec![news]))) }

    pub fn whose(&self, key: Key) -> Option<(&Player, &Zone, usize)> { let p = self.people.get(&key)?; let z = &self.zones[p.zone]; Some((p, z, z.find(p.eid)?)) }
    pub fn body(&mut self, key: Key) -> Option<&mut crate::body::Body> { let p = self.people.get(&key)?; let z = &mut self.zones[p.zone]; let a = z.find(p.eid)?; Some(&mut z.bodies[a]) }
    pub fn stands(&self, key: Key) -> Option<[f32; 2]> { self.whose(key).map(|(_, z, a)| [z.bodies[a].x, z.bodies[a].y]) }
    pub fn upright(&self, key: Key) -> bool { self.whose(key).is_some_and(|(_, z, a)| z.bodies[a].alive()) }

    // Coming and going.

    pub fn arrive(&mut self, mut c: Character, hand: Hand) -> Key {
        self.last += 1;
        let key = self.last;
        let zone = self.at.get(&c.map).or_else(|| self.at.get(&c.home)).copied().unwrap_or(0);
        let z = &self.zones[zone];
        if z.map.id != c.map { (c.map, c.at) = (z.map.id, z.map.start) }
        let ok = c.at.iter().all(|v| *v > 0.0 && *v < 1e5);
        c.at = ok.then(|| z.ways.nearest(c.at, crate::path::size(BODY), 4)).flatten().unwrap_or(z.map.start);
        let mut thanks = None;
        if let Some((t, level)) = self.intake.claim(&mut c) { thanks = Some((t, level)) }
        let sheet = numbers::sheet(&c);
        self.people.insert(key, Player {
            hand, zone, eid: 0, sheet, changed: false, told: 0, steps: BURST, wish: None, kept: VecDeque::new(), voice: [5.0, 2.0], grumbled: 0, talk: None, desk: None, spot: [0.0; 2], work: None, uses: [0; 4], crew: None, invited: None, job: None, guard: None,
            heard: VecDeque::new(), places: vec![], tuned: 0, aired: None, robot: c.class.get().hand, of: None, account: None, shift: None, tally: Tally::default(), purse: c.cells, c,
        });
        self.embody(key, zone, true);
        self.rejoin(key);
        self.greet(key);
        self.reach(key);
        if let Some((t, level)) = thanks {
            self.note(key, format!("A container opened while you were away. They left you {}.", econ::cells_of(t.cells)), Tone::Good);
            if let Some(level) = level { self.cheer_level(key, level) }
        }
        let name = &self.people[&key].c.name;
        let waits: Vec<String> = self.stalls.iter().filter_map(|(m, s)| { let w = s.mine(name, self.now).2.cells; (w > 0).then(|| format!("{} for you at the stalls of {}.", if w == 1 { "1 cell waits".into() } else { format!("{w} cells wait") }, m.get().name)) }).collect();
        for w in waits { self.note(key, w, Tone::Trade) }
        key
    }

    /// Makes the body of a character where it is saved to stand.
    fn embody(&mut self, key: Key, zone: usize, new: bool) {
        let old = self.body(key).map(|b| (b.clings.clone(), std::mem::take(&mut b.rests), b.life, b.charge));
        self.withdraw(key);
        let tick = self.tick;
        let Some(p) = self.people.get_mut(&key) else { return };
        let z = &mut self.zones[zone];
        z.now = tick;
        let nums = Nums::person(&p.sheet, p.c.weight());
        p.c.at = z.footing(p.c.at);
        let mut b = z.blank(p.c.at[0], p.c.at[1], nums, Side::People, Family::Person, p.c.level);
        (b.top, b.full, b.key) = (p.sheet.get(Stat::Life), p.sheet.get(Stat::Charge), Some(key));
        (b.life, b.charge) = (p.c.life.clamp(0.0, b.top), p.c.charge.clamp(0.0, b.full));
        b.card = Some(Box::new(Card { name: p.c.name.clone(), class: p.c.class, body: p.c.body, agent: p.hand == Hand::Agent, of: p.of.clone() }));
        b.robot = p.robot;
        if let Some((clings, rests, ..)) = old { (b.clings, b.rests) = (clings, rests) }
        if new && b.life < 0.5 { let left = p.c.flags.get(FELL).copied().unwrap_or(numbers::DOWN as i32); (b.life, b.doing, b.ends) = (0.0, Doing::Down, (left as f32).clamp(1.0, numbers::DOWN)) }
        (p.zone, p.eid, p.places) = (zone, b.id, vec![]);
        if p.hand == Hand::Person { b.spared = tick + self.spares }
        let id = b.id;
        z.add(b);
        z.viewers.push(Viewer::new(key, id));
        let (map, hold) = (z.map.id, z.hold);
        p.c.map = map;
        if hold { p.c.home = map }
        if !p.c.seen.contains(&map) { p.c.seen.push(map) }
        self.look_round(key);
        self.crew_changed(key);
    }

    /// Takes the body of a character out of its map, and what follows it.
    fn withdraw(&mut self, key: Key) {
        let Some(p) = self.people.get(&key) else { return };
        let (eid, z) = (p.eid, &mut self.zones[p.zone]);
        if eid == 0 { return }
        z.viewers.retain(|v| v.key != key);
        let mut followers = vec![];
        for b in &mut z.bodies { if let Some(m) = &mut b.mind { m.forgive(eid); if m.owner.is_some_and(|o| o.0 == eid) { if m.hacked { m.ends = 1 } else { followers.push(b.id) } } } }
        for f in followers { z.remove(f) }
        z.remove(eid);
    }

    pub fn greet(&mut self, key: Key) {
        let hour = self.hour();
        let online = self.people.len() as u32;
        self.sync(key);
        let Some(p) = self.people.get_mut(&key) else { return };
        (p.changed, p.told) = (false, self.tick);
        self.out.push((key, Down::Enter { map: p.c.map, me: p.eid, at: p.c.at, clock: hour }));
        self.out.push((key, Down::Me(Box::new(p.c.clone()))));
        self.out.push((key, Down::Clock { seconds: hour, online }));
        if let Some(v) = self.zones[p.zone].viewers.iter_mut().find(|v| v.key == key) { v.renew() }
        self.tell_crew(key);
    }

    pub fn change_hand(&mut self, key: Key, hand: Hand) {
        let tick = self.tick;
        let Some(p) = self.people.get_mut(&key) else { return };
        if p.hand == hand { return }
        p.hand = hand;
        if hand == Hand::Person { self.end_errand(key, "Somebody took over.") }
        if let Some(b) = self.body(key) { b.remade = tick; if let Some(c) = &mut b.card { c.agent = hand == Hand::Agent } }
    }

    pub fn depart(&mut self, key: Key) -> Option<Character> {
        self.sync(key);
        self.withdraw(key);
        self.part_from_crew(key);
        self.people.remove(&key).map(|p| p.c)
    }

    /// Moves somebody to another map.
    pub fn travel(&mut self, key: Key, map: MapId, at: Option<[f32; 2]>) {
        let Some(&zone) = self.at.get(&map) else { return self.note(key, "Nobody has come back from there yet.", Tone::Bad) };
        self.sync(key);
        self.stop_all(key);
        let z = &self.zones[zone];
        let at = at.and_then(|p| z.ways.nearest(p, crate::path::size(BODY), 6)).unwrap_or(z.map.start);
        let Some(p) = self.people.get_mut(&key) else { return };
        p.c.at = at;
        self.embody(key, zone, false);
        self.greet(key);
        self.reach(key);
    }
    fn reach(&mut self, key: Key) { if let Some(map) = self.people.get(&key).map(|p| p.c.map) { self.happen(key, tale::Event::Reach(map, "")) } }

    /// Ends talk, desk, work and wish.
    fn stop_all(&mut self, key: Key) {
        self.shut(key);
        self.halt(key, None);
        self.let_go(key);
        if let Some(p) = self.people.get_mut(&key) { p.wish = None }
    }
    pub fn shut(&mut self, key: Key) { if let Some(p) = self.people.get_mut(&key) && (p.talk.take().is_some() | p.desk.take().is_some()) { self.out.push((key, Down::Shut)) } }

    /// Copies what the body went through to the character.
    fn sync(&mut self, key: Key) {
        let Some(p) = self.people.get_mut(&key) else { return };
        let z = &self.zones[p.zone];
        let Some(a) = z.find(p.eid) else { return };
        let b = &z.bodies[a];
        (p.c.at, p.c.life, p.c.charge) = ([b.x, b.y], b.life, b.charge);
        if b.doing == Doing::Down { p.c.flags.insert(FELL.into(), b.ends.max(1.0).ceil() as i32); } else { p.c.flags.remove(FELL); }
    }

    /// Copies what changed in the character to its body, and remembers to tell its owner.
    pub fn push(&mut self, key: Key) {
        let tick = self.tick;
        let Some(p) = self.people.get_mut(&key) else { return };
        p.changed = true;
        let (had, has) = (std::mem::replace(&mut p.purse, p.c.cells), p.c.cells);
        if has != had { p.note_down(|l| if has > had { l.earned += u64::from(has - had) } else { l.spent += u64::from(had - has) }) }
        p.sheet = numbers::sheet(&p.c);
        let z = &mut self.zones[p.zone];
        let Some(a) = z.find(p.eid) else { return };
        let b = &mut z.bodies[a];
        b.nums = Nums::person(&p.sheet, p.c.weight());
        (b.top, b.full) = (p.sheet.get(Stat::Life), p.sheet.get(Stat::Charge));
        if b.doing != Doing::Down { b.life = p.c.life.clamp(1.0, b.top.max(1.0)) }
        b.charge = p.c.charge.clamp(0.0, b.full);
        if b.level != p.c.level { (b.level, b.remade) = (p.c.level, tick) }
    }

    /// Lets something change a character, with its life as it is now, and carries the change to its body.
    pub fn alter<T>(&mut self, key: Key, f: impl FnOnce(&mut Character) -> T) -> Option<T> {
        self.sync(key);
        let t = f(&mut self.people.get_mut(&key)?.c);
        self.push(key);
        Some(t)
    }
    /// The same for what may be refused. A refusal is told and changes nothing.
    fn attempt<T>(&mut self, key: Key, f: impl FnOnce(&mut Character) -> Result<T, String>) -> Option<T> {
        self.sync(key);
        let r = f(&mut self.people.get_mut(&key)?.c);
        if r.is_ok() { self.push(key) }
        self.or_note(key, r)
    }

    /// Every other step: what the owner hears about their own character.
    pub fn settle(&mut self, key: Key) {
        self.sync(key);
        let Some(p) = self.people.get_mut(&key) else { return };
        if !p.changed || self.tick - p.told < TICKS / 10 { return }
        (p.changed, p.told) = (false, self.tick);
        let me = Down::Me(Box::new(p.c.clone()));
        self.out.push((key, me));
        self.look_round(key);
    }

    /// Which npcs are there for this character, and which ways are open.
    fn look_round(&mut self, key: Key) {
        let Some(p) = self.people.get(&key) else { return };
        let z = &mut self.zones[p.zone];
        let (mut hidden, mut shut) = (vec![], vec![]);
        for t in &z.things {
            match &t.what {
                What::Npc { npc, .. } if !tale::present(&p.c, *npc, self.now) => hidden.push(t.id),
                What::Portal { index } if z.map.portals[*index].needs.as_ref().is_some_and(|f| tale::flag(&p.c, f) == 0) => shut.push(t.id),
                _ => {}
            }
        }
        let Some(v) = z.viewers.iter_mut().find(|v| v.key == key) else { return };
        v.redo.extend(v.shut.iter().filter(|s| !shut.contains(s)).chain(shut.iter().filter(|s| !v.shut.contains(s))).copied().collect::<Vec<_>>());
        (v.hidden, v.shut) = (hidden, shut);
    }

    // Each step.

    pub fn live(&mut self, key: Key) {
        let tick = self.tick;
        let Some(p) = self.people.get_mut(&key) else { return };
        p.steps = (p.steps + 1.03).min(BURST);
        p.voice = [(p.voice[0] + 0.035).min(5.0), (p.voice[1] + 0.01).min(2.0)];
        let whole = tick % TICKS == key % TICKS;
        if whole { p.c.played += 1 }
        if let Some(w) = p.wish { if tick > w.until || !matches!(self.order(key, w.skill, w.at, w.target), Verdict::Wait) { if let Some(p) = self.people.get_mut(&key) { p.wish = None } } }
        self.catch_up(key);
        self.labour(key);
        self.toil(key);
        if whole { self.look_for_means(key) }
        self.drive(key);
        self.stand_guard(key);
        if tick % 5 == key % 5 { self.surroundings(key) }
    }

    /// Named places, cells on the ground, and how far one went from who one talks to.
    fn surroundings(&mut self, key: Key) {
        let Some((p, z, a)) = self.whose(key) else { return };
        let b = &z.bodies[a];
        let (x, y, map) = (b.x, b.y, z.map.id);
        let far = (p.talk.is_some() || p.desk.is_some()) && dist(x, y, p.spot[0], p.spot[1]) > 5.0;
        let here: Vec<String> = z.map.places.iter().filter(|q| within(&q.area, x, y)).map(|q| q.name.clone()).collect();
        let fresh: Vec<String> = here.iter().filter(|h| !p.places.contains(h)).cloned().collect();
        let cells: Vec<Eid> = if b.alive() { z.things.iter().filter(|t| dist(t.x, t.y, x, y) < 1.3 && matches!(t.what, What::Loot { thing: None, owner: Some(o), .. } if o == key)).map(|t| t.id).collect() } else { vec![] };
        if far { self.shut(key) }
        if let Some(p) = self.people.get_mut(&key) { p.places = here }
        for place in fresh { self.happen(key, tale::Event::Reach(map, &place)) }
        for id in cells { self.pick(key, id); }
    }

    // What the owner asks for.

    pub fn heed(&mut self, key: Key, up: Up) {
        match up {
            Up::Step { .. } | Up::Do { .. } if self.waits(key) => self.keep(key, up),
            Up::Step { seq, dx, dy } => self.pace(key, seq, dx, dy),
            Up::Face { x, y } => if let Some(b) = self.body(key) { if !b.stuck() && (x - b.x).hypot(y - b.y) > 0.05 { b.face = facing(x - b.x, y - b.y) } },
            Up::Do { skill, x, y, target } => { if x.is_finite() && y.is_finite() { self.want(key, skill, [x, y], target) } }
            Up::Stop => {
                if let Some(p) = self.people.get_mut(&key) { p.wish = None }
                if let Some(b) = self.body(key) { b.ray = None; if b.deed.as_ref().is_some_and(|d| d.stage == Stage::Windup) { b.deed = None; b.doing = Doing::Stand } }
            }
            Up::Touch { who } => { let _ = self.touch(key, who); }
            Up::GiveUp => if self.whose(key).is_some_and(|(_, z, a)| z.bodies[a].doing == Doing::Down) { self.wake_at_home(key) },
            Up::Say { on, text } => self.speak(key, on, &text),
            Up::Learn { skill } => { self.attempt(key, |c| grow::learn(c, skill)); }
            Up::Raise { attribute } => { self.attempt(key, |c| grow::raise(c, attribute)); }
            Up::Bar { at, skill } => { self.attempt(key, |c| grow::bar(c, at, skill)); }
            Up::Move { from, to, count } => { let stash = self.at_desk(key, Desk::Stash); if self.attempt(key, |c| bag::shift(c, from, to, count, stash)).is_some() { self.check(key) } }
            Up::Use { at } => { self.consume(key, at); }
            Up::Drop { at, count } => if let Some(thing) = self.attempt(key, |c| bag::drop(c, at, count)) { self.lay(key, thing, None, 300.0); self.check(key) },
            Up::Sort => { self.alter(key, |c| bag::sort(&mut c.bag)); }
            Up::Craft { recipe, count } => { let _ = self.craft(key, recipe, count); }
            Up::Halt => self.halt(key, None),
            Up::Answer { answer } => { self.reply(key, answer); }
            Up::Buy { item, count } => {
                let Some((Desk::Shop, Some(npc))) = self.people[&key].desk else { return self.note(key, "Nobody here sells that.", Tone::Bad) };
                if let Some(d) = self.attempt(key, |c| market::shop_buy(c, npc, item, count)) { self.note(key, format!("{} × {} for {}.", d.count, item.get().name, econ::cells_of(d.cells)), Tone::Trade); self.check(key) }
            }
            Up::Sell { at, count } => {
                if !self.at_desk(key, Desk::Shop) { return self.note(key, "Nobody here buys that.", Tone::Bad) }
                if let Some(d) = self.attempt(key, |c| market::shop_sell(c, at, count)) { self.note(key, format!("Sold {} × {} for {}.", d.count, d.item.get().name, econ::cells_of(d.cells)), Tone::Trade); self.happen(key, tale::Event::Sell(d.count)) }
            }
            Up::Mend { at } => {
                if !self.at_desk(key, Desk::Repair) { return self.note(key, "Nobody here mends things.", Tone::Bad) }
                if let Some(b) = self.attempt(key, |c| make::mend(c, at)) { self.note(key, format!("Mended for {}.", econ::cells_of(b.cells)), Tone::Good) }
            }
            Up::Respec => {
                if !self.at_desk(key, Desk::Respec) { return self.note(key, "Not on your own.", Tone::Bad) }
                if self.attempt(key, grow::respec).is_some() { self.note(key, "You remember how it was before you knew all that.", Tone::Good) }
            }
            Up::Trade { item, count, buy } => self.exchange(key, item, count, buy),
            Up::Stalls(s) => self.stall(key, s),
            Up::Supply { item, count } => self.supply(key, item, count),
            Up::Follow { quest } => { self.attempt(key, |c| tale::follow(c, quest)); }
            Up::Drop_ { quest } => { self.attempt(key, |c| tale::give_up(c, quest)); }
            Up::Crew(c) => self.crew(key, c),
            Up::Pass { .. } => self.note(key, "The lockers are shut.", Tone::Bad),
            Up::Close => self.shut(key),
            // The rest belongs to the server.
            _ => {}
        }
    }

    /// Whether something that comes now has to wait: its own blow is not over, or others wait already.
    fn waits(&self, key: Key) -> bool {
        let Some((p, z, a)) = self.whose(key) else { return false };
        let b = &z.bodies[a];
        b.alive() && !b.clings.has(Effect::Stun) && !b.clings.has(Effect::Root) && (!p.kept.is_empty() || p.wish.is_some() || b.stuck())
    }
    fn keep(&mut self, key: Key, up: Up) {
        // A skill does not wait behind nothing: it has its own patience.
        if matches!(up, Up::Do { .. }) && self.people[&key].kept.is_empty() { let Up::Do { skill, x, y, target } = up else { return }; if x.is_finite() && y.is_finite() { self.want(key, skill, [x, y], target) } return }
        if self.people[&key].kept.len() >= KEPT { self.let_go(key) }
        if let Some(p) = self.people.get_mut(&key) { p.kept.push_back(up) }
    }
    /// Forgets what waited. Its steps count as heard.
    fn let_go(&mut self, key: Key) {
        let Some(p) = self.people.get_mut(&key) else { return };
        let last = p.kept.iter().rev().find_map(|u| if let Up::Step { seq, .. } = u { Some(*seq) } else { None });
        p.kept.clear();
        if let Some(seq) = last && let Some(v) = self.zones[p.zone].viewers.iter_mut().find(|v| v.key == key) { v.ack = seq }
    }
    /// Does what waited, as soon as one is free.
    fn catch_up(&mut self, key: Key) {
        while self.people.get(&key).is_some_and(|p| !p.kept.is_empty()) {
            let Some((p, z, a)) = self.whose(key) else { return };
            let b = &z.bodies[a];
            if !b.alive() || b.clings.has(Effect::Stun) || b.clings.has(Effect::Root) { return self.let_go(key) }
            if p.wish.is_some() || b.stuck() { return }
            match self.people.get_mut(&key).and_then(|p| p.kept.pop_front()) {
                Some(Up::Step { seq, dx, dy }) => self.pace(key, seq, dx, dy),
                Some(Up::Do { skill, x, y, target }) if x.is_finite() && y.is_finite() => self.want(key, skill, [x, y], target),
                _ => {}
            }
        }
    }

    fn pace(&mut self, key: Key, seq: u32, dx: i8, dy: i8) {
        let Some(p) = self.people.get_mut(&key) else { return };
        let z = &mut self.zones[p.zone];
        if let Some(v) = z.viewers.iter_mut().find(|v| v.key == key) { v.ack = seq }
        if p.steps < 1.0 { return }
        p.steps -= 1.0;
        let (dx, dy) = (f32::from(dx) / 100.0, f32::from(dy) / 100.0);
        self.stroll(key, dx, dy);
    }

    /// Ends the quiet of an arrival. What comes in the first moments was sent before the client knew of the new map.
    fn stir(&mut self, key: Key) {
        let now = self.tick + self.spares;
        if let Some(b) = self.body(key) && b.spared + LATE <= now { b.spared = 0 }
    }

    /// One step of walking, for people and agents alike. Returns whether it moved.
    pub fn stroll(&mut self, key: Key, dx: f32, dy: f32) -> bool {
        let long = dx.hypot(dy);
        if long < 0.05 { return false }
        let f = 1.0 / long.max(1.0);
        self.stir(key);
        let Some(p) = self.people.get(&key) else { return false };
        let z = &mut self.zones[p.zone];
        let Some(a) = z.find(p.eid) else { return false };
        let moved = z.walk(a, dx * f, dy * f);
        if !moved { return false }
        let (x, y) = (z.bodies[a].x, z.bodies[a].y);
        let gate = z.map.portals.iter().position(|q| within(&q.area, x, y));
        if self.people[&key].work.is_some() { self.halt(key, None) }
        if let Some(i) = gate { self.go_through(key, i) }
        true
    }

    fn go_through(&mut self, key: Key, index: usize) {
        let p = &self.people[&key];
        let q = &self.zones[p.zone].map.portals[index];
        if let Some(f) = &q.needs && tale::flag(&p.c, f) == 0 {
            if self.tick - p.grumbled > 3 * TICKS { let text = format!("The way to {} is shut.", q.to.get().name); self.people.get_mut(&key).unwrap().grumbled = self.tick; self.note(key, text, Tone::Bad) }
            return;
        }
        let (to, at) = (q.to, q.arrive);
        self.travel(key, to, Some(at));
    }

    // Skills.

    pub fn want(&mut self, key: Key, skill: SkillId, at: [f32; 2], target: Option<Eid>) {
        let until = self.tick + 8;
        self.stir(key);
        if let Verdict::Wait = self.order(key, skill, at, target) { if let Some(p) = self.people.get_mut(&key) { p.wish = Some(Wish { skill, at, target, until }) } } else if let Some(p) = self.people.get_mut(&key) { p.wish = None }
    }

    /// Rank of a skill that somebody may use. The free strike and the roll are everybody's.
    pub fn knows(c: &Character, skill: SkillId) -> Option<u8> { if skill == c.class.get().strike || SkillId::find("roll") == Some(skill) { Some(1) } else { Some(c.rank(skill)).filter(|r| *r > 0 && grow::active(skill)) } }

    fn order(&mut self, key: Key, skill: SkillId, at: [f32; 2], target: Option<Eid>) -> Verdict {
        let tick = self.tick;
        let Some(p) = self.people.get_mut(&key) else { return Verdict::No };
        let Some(rank) = World::knows(&p.c, skill) else { return Verdict::No };
        let strike = skill == p.c.class.get().strike;
        let k = skill.get();
        let z = &mut self.zones[p.zone];
        let Some(a) = z.find(p.eid) else { return Verdict::No };
        let b = &z.bodies[a];
        if !b.alive() || (b.clings.has(Effect::Silence) || b.spent()) && !strike { return Verdict::No }
        let rest = b.rest(skill, z.now);
        if rest > 0.45 { return Verdict::No }
        if rest > 0.0 || b.slide.is_some() || b.ray.is_some() || b.clings.has(Effect::Stun) { return Verdict::Wait }
        let dashes = k.acts.iter().any(|a| matches!(a, Act::Dash { .. }));
        if b.clings.has(Effect::Root) && k.acts.first().is_some_and(|a| matches!(a, Act::Dash { .. })) { return Verdict::No }
        if let Some(d) = &b.deed { if !dashes || !matches!(d.stage, Stage::Windup | Stage::Recover) || d.skill == skill { return Verdict::Wait } }
        let cost = k.cost[0] + k.cost[1] * f32::from(rank - 1);
        if b.charge < cost {
            if tick - p.grumbled > TICKS { p.grumbled = tick; self.note(key, "Not enough charge.", Tone::Bad) }
            return Verdict::No;
        }
        let harms = hostile(&k.acts);
        if harms && !z.hold && z.safe(b.x, b.y) { if tick - p.grumbled > TICKS { p.grumbled = tick; self.note(key, "Safe ground. Nobody fights here.", Tone::Bad) } return Verdict::No }
        let (x, y) = (b.x, b.y);
        let mut target = target.filter(|t| z.find(*t).is_some_and(|t| z.bodies[t].alive()));
        if k.aim == Aim::Target {
            if target.is_none() {
                let list = if harms { z.foes(Side::People, at[0], at[1], 2.0) } else { z.friends(Side::People, at[0], at[1], 1.2) };
                target = list.into_iter().min_by(|&i, &j| z.bodies[i].far(at[0], at[1]).total_cmp(&z.bodies[j].far(at[0], at[1]))).map(|i| z.bodies[i].id);
            }
            if !harms && target.is_none() { target = Some(p.eid) }
            let Some(t) = target.and_then(|t| z.find(t)) else { return Verdict::No };
            let q = &z.bodies[t];
            if q.far(x, y) > k.range + q.r + 0.8 || !z.map.sees(x, y, q.x, q.y) || q.clings.has(Effect::Hidden) && harms { return Verdict::No }
        }
        let time = pulse(&p.sheet, skill, strike, b.quick());
        z.begin(a, skill, rank, at, target, time);
        self.halt(key, None);
        Verdict::Done
    }

    // Hands.

    pub fn at_desk(&self, key: Key, desk: Desk) -> bool { self.people.get(&key).is_some_and(|p| p.desk.is_some_and(|d| d.0 == desk)) }

    /// Talks, takes, works, opens, raises or goes through. The error is for agents, the note for people.
    fn busy_with(&self, key: Key, thing: Eid) -> bool { matches!(self.people.get(&key).and_then(|p| p.work.as_ref()), Some(Work::Gather { who, .. } | Work::Raise { who, .. }) if *who == thing) }
    pub fn touch(&mut self, key: Key, who: Eid) -> Result<(), String> { self.stir(key); let r = self.handle(key, who); if let Err(why) = &r { self.note(key, why.clone(), Tone::Bad) } r }

    fn handle(&mut self, key: Key, who: Eid) -> Result<(), String> {
        let Some((p, z, a)) = self.whose(key) else { return Err("You are nowhere.".into()) };
        let b = &z.bodies[a];
        if !b.alive() { return Err("You are in no state for that.".into()) }
        let (x, y, map) = (b.x, b.y, z.map.id);
        if who == HERE {
            let here: Vec<String> = z.map.places.iter().filter(|q| { let g = q.area; within(&[g[0] - 1.0, g[1] - 1.0, g[2] + 2.0, g[3] + 2.0], x, y) }).map(|q| q.name.clone()).collect();
            if here.is_empty() { return Err("There is nothing to do here.".into()) }
            for place in here { self.happen(key, tale::Event::Touch(map, &place)) }
            return Ok(());
        }
        if let Some(i) = z.find(who) {
            let q = &z.bodies[i];
            if q.doing != Doing::Down { return Err(if q.person() { "They are fine." } else { "Better not." }.into()) }
            if q.far(x, y) > TOUCH { return Err("Too far away.".into()) }
            // A second press leaves the work in hand alone.
            if !self.busy_with(key, who) { self.begin_work(key, Work::Raise { who, left: 3.0 }) }
            return Ok(());
        }
        let Some(i) = z.things.iter().position(|t| t.id == who && !t.gone) else { return Err("It is gone.".into()) };
        let hidden = z.viewers.iter().find(|v| v.key == key).map(|v| v.hidden.clone()).unwrap_or_default();
        if !z.may_see(i, key, &hidden) { return Err("There is nobody there.".into()) }
        let t = &z.things[i];
        if t.far(x, y) > TOUCH { return Err("Too far away.".into()) }
        let (tx, ty) = (t.x, t.y);
        match t.what.clone() {
            What::Npc { npc, .. } => {
                let Some(talk) = tale::open(&p.c, npc, self.now) else { return Err(format!("{} has nothing to say now.", npc.get().name)) };
                self.shut(key);
                self.converse(key, talk, [tx, ty]);
            }
            What::Node { node, left, .. } => {
                if left == 0 { return Err("There is nothing left in it.".into()) }
                make::may_gather(&p.c, node)?;
                let whole = make::gather_seconds(&p.c, node);
                if !self.busy_with(key, who) { self.begin_work(key, Work::Gather { who, node, left: whole }) }
            }
            What::Station { station } => { self.near_station(key, station, [tx, ty]); }
            What::Portal { index } => self.go_through(key, index),
            What::Loot { .. } => { if !self.pick(key, who) { return Err("There is no room in your bag.".into()) } }
        }
        Ok(())
    }

    fn near_station(&mut self, key: Key, station: StationId, at: [f32; 2]) { if let Some(p) = self.people.get_mut(&key) { p.spot = at } self.out.push((key, Down::Station { station })) }

    fn converse(&mut self, key: Key, talk: tale::Talk, at: [f32; 2]) {
        self.out.push((key, talk.down()));
        let name = &talk.npc.get().name;
        for s in &talk.says { self.hear(key, format!("{name}: {s}")) }
        if let Some(p) = self.people.get_mut(&key) { (p.talk, p.spot) = (Some(talk), at) }
        self.halt(key, None);
    }

    pub fn reply(&mut self, key: Key, answer: u8) -> bool {
        self.sync(key);
        let now = self.now;
        let Some(p) = self.people.get_mut(&key) else { return false };
        let Some(talk) = p.talk.take() else { return false };
        match tale::answer(&mut p.c, &talk, answer, now) {
            Err(why) => { p.talk = Some(talk); self.note(key, why, Tone::Bad); false }
            Ok((next, turns)) => {
                let at = p.spot;
                self.push(key);
                let opens = turns.iter().any(|t| matches!(t, Turn::Open(_)));
                match next { Some(t) => self.converse(key, t, at), None => if !opens { self.out.push((key, Down::Shut)) } }
                self.turns(key, turns, Some(talk.npc));
                true
            }
        }
    }

    /// Takes something from the ground. False when nothing of it fits.
    pub fn pick(&mut self, key: Key, id: Eid) -> bool {
        self.sync(key);
        let tick = self.tick;
        let Some(p) = self.people.get_mut(&key) else { return false };
        let z = &mut self.zones[p.zone];
        let Some(t) = z.thing_mut(id) else { return false };
        let What::Loot { thing, cells, .. } = &mut t.what else { return false };
        let who = p.eid;
        let (took, news) = match thing.take() {
            None => { let n = std::mem::take(cells); econ::earn(&mut p.c, n); t.gone = true; (true, News::Took { who, item: None, count: 0, cells: n }) }
            Some(s) => {
                let (item, whole) = (s.item, s.count);
                let left = bag::give(&mut p.c, s);
                let n = whole - left.as_ref().map_or(0, |l| l.count);
                if left.is_none() { t.gone = true } else { t.remade = tick }
                *thing = left;
                (n > 0, News::Took { who, item: Some(item), count: n, cells: 0 })
            }
        };
        if t.gone { z.tidy() }
        if let News::Took { item: Some(i), count, .. } = news { if took { p.note_down(|l| *l.gained.entry(i).or_default() += u32::from(count)) } }
        if took { self.push(key); self.news(key, news); self.check(key) }
        took
    }

    /// Lays something on the ground beside somebody. With an owner, only they can take it.
    pub fn lay(&mut self, key: Key, thing: Stack, owner: Option<Key>, seconds: f32) {
        let ends = self.tick + self.seconds(seconds);
        let Some(p) = self.people.get(&key) else { return };
        let z = &mut self.zones[p.zone];
        let Some(a) = z.find(p.eid) else { return };
        let at = z.beside(z.bodies[a].x, z.bodies[a].y, 1.0);
        z.put(at[0], at[1], What::Loot { thing: Some(thing), cells: 0, owner, free: if owner.is_some() { u32::MAX } else { 0 }, ends });
    }

    /// Whether enough time has passed to use a thing of the bag.
    pub fn rested(&self, key: Key, at: Place) -> bool { let p = &self.people[&key]; bag::effect(&p.c, at).is_some_and(|u| p.uses[sort_of(u)] <= self.tick) }
    pub fn consume(&mut self, key: Key, at: Place) -> bool {
        self.sync(key);
        let tick = self.tick;
        if !self.upright(key) { return false }
        let Some(p) = self.people.get_mut(&key) else { return false };
        let sort = bag::effect(&p.c, at).map(sort_of);
        let what = bag::look(&p.c, at).map(|s| s.item);
        if let (Some(s), Some(i)) = (sort, what) && p.uses[s] > tick { let left = (p.uses[s] - tick).div_ceil(TICKS); self.note(key, format!("{}: not yet, {left} seconds.", i.get().name), Tone::Bad); return false }
        let used = bag::uses(&mut p.c, at);
        let Some(used) = self.or_note(key, used) else { return false };
        if let (Some(p), Some(i), false) = (self.people.get_mut(&key), what, matches!(used, bag::Used::Wore(..) | bag::Used::TookOff(..))) { p.note_down(|l| *l.used.entry(i).or_default() += 1) }
        // At the sockets of a hold a hand gets all there is out of a warm cell.
        let fills = what == crate::shift::warm_cell() && self.people[&key].robot;
        let (whole, spent) = self.whose(key).map_or((false, false), |(_, z, a)| (fills && z.hold, z.bodies[a].spent()));
        let effect = match used { bag::Used::Spent(_, u) => Some(u), bag::Used::Mended(kit, slot, u) => { let _ = (kit, slot); Some(u) } _ => None };
        if let Some(u) = effect {
            let rest = tick + self.seconds(u.rest);
            let p = self.people.get_mut(&key).unwrap();
            p.uses[sort_of(u)] = rest;
            let mut healed = 0.0;
            if let Some(b) = self.body(key) {
                let healing = u.life.min(b.top - b.life).max(0.0);
                healed = healing;
                b.life += healing;
                b.charge = (b.charge + if whole { crate::shift::CELL } else { u.charge }).min(b.full);
                for e in &u.ends { b.clings.end(*e) }
                let id = b.id;
                for g in &u.gives { b.clings.add(crate::body::Stuck { effect: g.effect, power: g.power, left: g.seconds, by: id, key: None }, false); }
            }
            if fills { self.sound(key, "cell_in"); if spent { self.sound(key, "hand_rises") } }
            let Some(p) = self.people.get(&key) else { return true };
            let (who, z) = (p.eid, &mut self.zones[p.zone]);
            if healed >= 1.0 && let Some(a) = z.find(who) { let (x, y) = (z.bodies[a].x, z.bodies[a].y); z.say(x, y, News::Hit { who, by: Some(who), amount: -(healed.round() as i32), kind: rules::content::DamageKind::Blunt, crit: false, stopped: false }) }
            self.sync(key);
        }
        self.push(key);
        self.check(key);
        true
    }

    /// The best medicine for the wounds one has. Returns its place in the bag.
    pub fn medicine(c: &Character, missing: f32) -> Option<Place> {
        c.bag.iter().enumerate().filter_map(|(i, s)| { let u = s.as_ref()?.item.get(); let e = u.effect.as_ref()?; (u.kind == ItemKind::Consumable && e.life > 0.0 && sort_of(e) == 0).then_some((i, e.life)) })
            .min_by(|a, b| (a.1 - missing).abs().total_cmp(&(b.1 - missing).abs())).map(|m| Place::Bag(m.0 as u8))
    }

    // Trade.

    pub fn hold_of(&self, key: Key) -> Option<MapId> { let p = self.people.get(&key)?; let z = &self.zones[p.zone]; z.hold.then_some(z.map.id) }

    fn open_desk(&mut self, key: Key, desk: Desk, npc: Option<NpcId>) {
        if let Some(p) = self.people.get_mut(&key) { p.desk = Some((desk, npc)) }
        self.out.push((key, Down::Desk { desk, npc }));
        match desk {
            Desk::Exchange => self.show_exchange(key),
            Desk::Stalls => self.stall(key, Stalls::Look { item: None, page: 0 }),
            Desk::Intake => self.show_intake(key),
            _ => {}
        }
    }
    fn show_exchange(&mut self, key: Key) { if let Some(e) = self.people.get(&key).and_then(|p| self.exchanges.get(&p.c.map)) { let rows = e.rows(econ::is_hand(&self.people[&key].c)); self.out.push((key, Down::Exchange { rows })) } }
    fn show_intake(&mut self, key: Key) { if let Some(p) = self.people.get(&key) { let view = self.intake.view(&p.c.name); self.out.push((key, Down::Intake(view))) } }

    fn exchange(&mut self, key: Key, item: rules::content::ItemId, count: u16, buy: bool) {
        if !self.at_desk(key, Desk::Exchange) { return self.note(key, "That is done at the exchange.", Tone::Bad) }
        self.sync(key);
        let Some(p) = self.people.get_mut(&key) else { return };
        let Some(e) = self.exchanges.get_mut(&p.c.map) else { return };
        let r = e.trade(&mut p.c, item, count, buy);
        let Some(d) = self.or_note(key, r) else { return };
        self.push(key);
        let charge = if d.charge > 0 { format!(" {} of it is the handling charge.", econ::cells_of(d.charge)) } else { String::new() };
        self.note(key, format!("{} {} × {} for {}.{charge}", if buy { "Bought" } else { "Sold" }, d.count, item.get().name, econ::cells_of(d.cells)), Tone::Trade);
        if d.charge > 0 { if let Some(p) = self.people.get_mut(&key) { p.note_down(|l| l.handling += u64::from(d.charge)) } }
        self.show_exchange(key);
        if buy { self.check(key) } else { self.happen(key, tale::Event::Sell(d.count)) }
    }

    fn stall(&mut self, key: Key, s: Stalls) {
        if !self.at_desk(key, Desk::Stalls) { return self.note(key, "That is done at the stalls.", Tone::Bad) }
        self.sync(key);
        let now = self.now;
        let Some(p) = self.people.get_mut(&key) else { return };
        let all = self.stalls.entry(p.c.map).or_default();
        let mut sales = vec![];
        let mut mine = true;
        let done = match s {
            Stalls::Look { item, page } => { let l = all.look(item, page, now); self.out.push((key, Down::Offers { rows: l.rows, asks: l.asks, page: l.page, pages: l.pages })); return }
            Stalls::Mine => Ok(()),
            Stalls::Offer { at, count, price } => all.offer_of(p.account, &mut p.c, at, count, price, now).map(|r| sales = r.sales),
            Stalls::Ask { item, count, price } => all.ask(&mut p.c, item, count, price, now).map(|r| sales = r.sales),
            Stalls::Buy { id, count } => { mine = false; all.buy(&mut p.c, id, count, now).map(|r| sales.push(r)) }
            Stalls::Fill { id, count } => { mine = false; all.fill(&mut p.c, id, count, now).map(|r| sales.push(r)) }
            Stalls::Cancel { id } => all.cancel(&mut p.c, id),
            Stalls::Collect => all.collect(&mut p.c).map(|_| ()),
        };
        if self.or_note(key, done).is_none() { return }
        self.push(key);
        let p = &self.people[&key];
        let (name, town) = (p.c.name.clone(), p.account.map_or(String::new(), |a| self.town.says(a, now)));
        let all = self.stalls.entry(p.c.map).or_default();
        if mine { let (rows, asks, w) = all.mine(&name, now); self.out.push((key, Down::Mine { rows, asks, cells: w.cells.min(u64::from(u32::MAX)) as u32, things: w.things, town })) }
        else { let l = all.look(None, 0, now); self.out.push((key, Down::Offers { rows: l.rows, asks: l.asks, page: l.page, pages: l.pages })) }
        for s in sales {
            if let Some(k) = self.find(&s.buyer) { self.note(k, format!("{} sold you {} × {} for {}.", s.seller, s.count, s.item.get().name, econ::cells_of(s.paid)), Tone::Trade) }
            self.sold(&s);
        }
        self.check(key);
    }

    /// The seller hears of a sale at the stalls, when they are here.
    pub fn sold(&mut self, s: &econ::market::Sale) {
        let Some(k) = self.find(&s.seller) else { return };
        self.note(k, format!("{} bought {} × {} from you for {}.", s.buyer, s.count, s.item.get().name, econ::cells_of(s.paid - s.kept)), Tone::Trade);
        self.happen(k, tale::Event::Sell(s.count));
    }

    fn supply(&mut self, key: Key, item: rules::content::ItemId, count: u16) {
        if self.hold_of(key).is_none() { return self.note(key, "Bring it to a hold.", Tone::Bad) }
        self.sync(key);
        let Some(p) = self.people.get_mut(&key) else { return };
        let r = self.intake.give(&mut p.c, item, count);
        let Some(g) = self.or_note(key, r) else { return };
        self.push(key);
        self.news(key, News::Xp { amount: g.xp });
        if let Some(l) = g.level { self.cheer_level(key, l) }
        self.happen(key, tale::Event::Supply(g.count));
        if let Some(full) = g.full {
            for e in self.exchanges.values_mut() { e.cheer = econ::intake::CHEER }
            let best = full.helped.first().map(|b| b.0.clone()).unwrap_or_default();
            for k in self.people.keys().copied().collect::<Vec<_>>() {
                let line = voices::hundred(&mut self.dice);
                self.note(k, format!("Container {} is open. A hundred people walk out blinking. {best} brought the most. \"{line}\"", full.number), Tone::World);
                self.sync(k);
                let p = self.people.get_mut(&k).unwrap();
                if let Some((t, level)) = self.intake.claim(&mut p.c) {
                    self.push(k);
                    self.news(k, News::Xp { amount: t.xp });
                    self.note(k, format!("They thank you with {}.", econ::cells_of(t.cells)), Tone::Good);
                    if let Some(l) = level { self.cheer_level(k, l) }
                }
                if self.at_desk(k, Desk::Intake) { self.show_intake(k) }
            }
        } else { self.show_intake(key) }
    }

    pub fn belong(&mut self, key: Key, of: Option<String>) {
        let tick = self.tick;
        if let Some(p) = self.people.get_mut(&key) { p.of.clone_from(&of) }
        if let Some(b) = self.body(key) { b.remade = tick; if let Some(c) = &mut b.card { c.of = of } }
    }

    pub fn hand_over(&mut self, from: Key, at: Place, count: u16, to: Other) -> Result<(), String> {
        if !self.at_desk(from, Desk::Stash) { return Err("That is done at the lockers.".into()) }
        if matches!(to, Other::Here(k) if k == from || !self.people.contains_key(&k)) { return Err("There is nobody to give it to.".into()) }
        self.sync(from);
        let mut giver = self.people[&from].c.clone();
        let here = if let Other::Here(k) = to { Some(k) } else { None };
        let taker = match to { Other::Here(k) => &mut self.people.get_mut(&k).unwrap().c, Other::Away(c) => c };
        let thing = bag::pass(&mut giver, taker, at, count)?;
        if let Some(k) = here { self.push(k) }
        let p = self.people.get_mut(&from).unwrap();
        p.c = giver;
        p.note_down(|l| *l.handed.entry(thing.item).or_default() += u32::from(thing.count));
        self.push(from);
        self.check(from);
        self.passed(from);
        Ok(())
    }

    // What happens to them.

    pub fn cheer_level(&mut self, key: Key, level: u8) {
        self.push(key);
        let Some(p) = self.people.get(&key) else { return };
        let z = &mut self.zones[p.zone];
        if let Some(a) = z.find(p.eid) { let (x, y) = (z.bodies[a].x, z.bodies[a].y); z.say(x, y, News::Level { who: p.eid, level }) }
        self.hear(key, format!("You reached level {level}."));
    }

    pub fn gain(&mut self, key: Key, xp: u32) {
        if xp == 0 { return }
        let level = self.alter(key, |c| grow::xp(c, xp)).flatten();
        self.news(key, News::Xp { amount: xp });
        if let Some(l) = level { self.cheer_level(key, l) }
    }

    /// Something that a quest may wait for.
    pub fn happen(&mut self, key: Key, e: tale::Event) {
        self.sync(key);
        let now = self.now;
        let Some(p) = self.people.get_mut(&key) else { return };
        let before = p.c.quests.clone();
        let touched = matches!(e, tale::Event::Touch(..));
        let turns = tale::event(&mut p.c, e, now);
        if turns.is_empty() && p.c.quests == before { return }
        let found: Vec<&str> = if touched { before.iter().filter_map(|(q, was)| { let Progress::On { step, .. } = was else { return None }; let over = !matches!(p.c.quests.get(q), Some(Progress::On { step: s, .. }) if s == step); over.then(|| voices::found(*q, *step)).flatten() }).collect() } else { vec![] };
        self.push(key);
        for text in found { self.note(key, text, Tone::Quest) }
        self.turns(key, turns, None);
    }
    /// After the bag changed.
    pub fn check(&mut self, key: Key) {
        self.sync(key);
        let now = self.now;
        let Some(p) = self.people.get_mut(&key) else { return };
        let turns = tale::check(&mut p.c, now);
        if turns.is_empty() { return }
        self.push(key);
        self.turns(key, turns, None);
    }

    /// Tells what came of a quest or a talk, and does what is left to do.
    pub fn turns(&mut self, key: Key, turns: Vec<Turn>, npc: Option<NpcId>) {
        let began = turns.iter().any(|t| matches!(t, Turn::Started(_) | Turn::Step(..)));
        for t in turns {
            let Some(p) = self.people.get(&key) else { return };
            let who = p.eid;
            match t {
                Turn::Started(q) => { self.hear(key, format!("New task: {}.", q.get().name)); self.news(key, News::Quest { quest: q, done: false }) }
                Turn::Step(q, n) => if let Some(s) = q.get().steps.get(n as usize) { self.note(key, s.text.clone(), Tone::Quest) },
                Turn::Ended(q) => { self.hear(key, format!("Done: {}.", q.get().name)); self.news(key, News::Quest { quest: q, done: true }) }
                Turn::Xp(n) => self.news(key, News::Xp { amount: n }),
                Turn::Level(l) => self.cheer_level(key, l),
                Turn::TradeXp { trade, amount, .. } => self.taught(key, trade, amount),
                Turn::Got(s) => self.news(key, News::Took { who, item: Some(s.item), count: s.count, cells: 0 }),
                Turn::Took(i, n) => self.note(key, format!("You gave {n} × {}.", i.get().name), Tone::Plain),
                Turn::Cells(n) if n > 0 => self.news(key, News::Took { who, item: None, count: 0, cells: n.min(i64::from(u32::MAX)) as u32 }),
                Turn::Cells(n) => self.note(key, format!("You paid {}.", econ::cells_of(n.unsigned_abs().min(u64::from(u32::MAX)) as u32)), Tone::Trade),
                Turn::Left(s) => { self.note(key, "There was no room. It is at your feet.", Tone::Bad); self.lay(key, s, Some(key), 900.0) }
                Turn::Flag(..) => {}
                Turn::Healed => { if let Some(b) = self.body(key) { b.clings.clear(|e| matches!(e, Effect::Fed | Effect::Warm | Effect::Haste | Effect::Fury | Effect::Guard | Effect::Regen | Effect::Shield)); (b.life, b.charge) = (b.top, b.full) } self.sync(key) }
                Turn::Open(desk) => self.open_desk(key, desk, npc),
                Turn::Go(map) => self.travel(key, map, None),
            }
        }
        // Who stands already where the new step sends them has arrived.
        if began {
            if let Some(p) = self.people.get_mut(&key) { p.places.clear() }
            self.reach(key);
        }
    }
    pub fn taught(&mut self, key: Key, trade: rules::content::TradeId, amount: u32) { if let Some(p) = self.people.get(&key) { let level = make::level(&p.c, trade); self.news(key, News::TradeXp { trade, amount, level }) } }

    /// Nobody came, or one gave up: the hold is where one opens one's eyes.
    pub fn wake_at_home(&mut self, key: Key) {
        self.sync(key);
        let Some(p) = self.people.get_mut(&key) else { return };
        let lost = grow::fall(&mut p.c);
        let left = bag::spill(&mut p.c, &mut self.dice);
        if !p.robot || self.dice.roll() < 0.5 { make::strain(&mut p.c, make::Strain::Fall, &mut self.dice); }
        let dropped = !left.is_empty();
        let z = &self.zones[p.zone];
        let grave = z.find(p.eid).map(|a| &z.bodies[a]).map(|b| format!("{}, {}", b.bane.as_ref().map_or("something nobody saw", |w| w.0.as_str()), z.whereabouts(b.x, b.y).unwrap_or_else(|| format!("in {}", z.map.id.get().name))));
        p.note_down(|l| { l.falls += 1; if let Some(g) = grave { *l.fell.entry(g).or_default() += 1 } for s in &left { *l.lost.entry(s.item).or_default() += u32::from(s.count) } });
        for s in left { self.lay(key, s, Some(key), LIES) }
        let home = self.people[&key].c.home;
        if let Some(b) = self.body(key) { (b.doing, b.life, b.charge) = (Doing::Stand, b.top * 0.7, b.full * 0.7); b.clings.clear(|e| matches!(e, Effect::Fed | Effect::Warm)) }
        self.sync(key);
        self.travel(key, home, None);
        self.push(key);
        self.end_errand(key, "You fell, and woke at home.");
        let line = voices::waking(&mut self.dice);
        self.note(key, line, Tone::Plain);
        let lost = if lost > 0 { format!("You lost {lost} experience. ") } else { String::new() };
        if !lost.is_empty() || dropped { self.note(key, format!("{lost}{}", if dropped { "What you dropped is still out there." } else { "" }).trim().to_string(), Tone::Bad) }
    }

    // Talk among people.

    fn speak(&mut self, key: Key, on: Channel, text: &str) {
        let text: String = text.chars().filter(|c| !c.is_control()).take(200).collect::<String>().trim().to_string();
        if text.is_empty() { return }
        let Some(p) = self.people.get_mut(&key) else { return };
        let far = usize::from(on == Channel::World);
        if p.voice[0] < 1.0 || p.voice[far] < 1.0 { return self.note(key, "Slowly. One thing at a time.", Tone::Bad) }
        p.voice[0] -= 1.0;
        if far == 1 { p.voice[1] -= 1.0 }
        let (who, zone, eid, crew) = (p.c.name.clone(), p.zone, p.eid, p.crew);
        if on == Channel::Crew && crew.is_none() { return self.note(key, "You have no crew.", Tone::Bad) }
        let at = self.stands(key).unwrap_or_default();
        let to: Vec<(Key, bool)> = self.people.iter().filter(|(_, q)| match on { Channel::Near => q.zone == zone && dist(q.c.at[0], q.c.at[1], at[0], at[1]) <= 24.0, Channel::Hold => q.zone == zone, Channel::Crew => q.crew == crew, Channel::World => true }).map(|(k, q)| (*k, q.zone == zone)).collect();
        for (k, here) in to {
            if k != key { self.hear(k, format!("{who}: {text}")) }
            self.out.push((k, Down::Said { on, who: who.clone(), from: here.then_some(eid), text: text.clone() }));
        }
    }
}

//! The thread where the world runs, and who listens to whom in it. Everything else asks it things.

use crate::agent::{self, Papers};
use crate::door::Wire;
use crate::ledger::{self, Kept, Ledger};
use crate::roads::Roads;
use rules::content::{MapId, MapKind};
use rules::numbers::AWAKE;
use rules::wire::{Down, Eid, Frame, Person, Place, Rate, Tone, Up};
use rules::{Character, TICKS};
use std::collections::{HashMap, VecDeque};
use std::hash::{DefaultHasher, Hash, Hasher};
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::sync::mpsc::{self, RecvTimeoutError, Sender};
use std::sync::Arc;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};
use tokio::sync::{Notify, oneshot};
use world::account::card;
use world::saves::{self, Log};
use world::{Errand, Hand, Key, Order, Other, Plan, Saved, State, World};

type Job = Box<dyn FnOnce(&mut Table) + Send>;
/// The row of a character in the ledger.
pub type Row = i64;

const SAVE: Duration = Duration::from_secs(30);
/// How long somebody stays in the world when the line breaks.
const LINGER: Duration = Duration::from_secs(8);
/// How long an agent may be silent before a hand without work goes to rest.
const SILENCE: Duration = Duration::from_secs(180);
/// Hours that a hand may look for a hold before it rests where it is.
const HOMEWARD: f32 = 0.25;
/// Bytes that may wait before frames are merged, and before the line is cut.
const LATE: usize = 24 << 10;
const LOST: usize = 2 << 20;
/// Faults of the simulation after which the server saves and ends, for whoever starts it to start it again.
const FAULTS: u32 = 50;

/// Nothing fights there.
pub fn safe(map: MapId) -> bool { map.get().kind == MapKind::Hold }

pub fn unix() -> u64 { SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs() }

/// Somebody who watches and may play through a socket.
pub struct Viewer { pub seat: u64, pub line: Wire, pub called: Arc<Notify>, late: Option<Frame> }
impl Viewer {
    pub fn new(seat: u64, line: Wire, called: Arc<Notify>) -> Viewer { Viewer { seat, line, called, late: None } }

    /// Frames wait and merge while the line is slow. Everything else always goes.
    fn give(&mut self, down: Down) {
        match down {
            Down::Frame(new) => {
                let frame = match self.late.take() { Some(mut old) => { merge(&mut old, new); old } None => new };
                if self.line.waiting() > LATE { self.late = Some(frame) } else { self.line.say(&Down::Frame(frame)) }
            }
            other => { if matches!(other, Down::Enter { .. }) { self.late = None } self.line.say(&other) }
        }
        if self.line.waiting() > LOST { self.line.close() }
    }
}

/// Adds a newer frame to one that waits.
fn merge(old: &mut Frame, new: Frame) {
    for id in new.gone { old.seen.retain(|s| s.id != id); if !old.gone.contains(&id) { old.gone.push(id) } }
    for mut s in new.seen {
        old.gone.retain(|g| *g != s.id);
        match old.seen.iter_mut().find(|o| o.id == s.id) { Some(o) => { if s.intro.is_none() { s.intro = o.intro.take() } *o = s } None => old.seen.push(s) }
    }
    (old.tick, old.ack, old.me) = (new.tick, new.ack, new.me);
}

/// Somebody who is in the world: a person with a viewer, or a hand with papers.
pub struct Stay {
    pub key: Key,
    pub me: Eid,
    account: i64,
    pub viewer: Option<Viewer>,
    pub papers: Option<Papers>,
    log: Log,
    /// When it leaves, because the line broke or because it goes to rest.
    until: Option<Instant>,
    /// Why a hand goes to rest once it has found a hold.
    home: Option<String>,
    /// For the person, once the world is on the screen.
    notes: Vec<String>,
}
impl Stay { fn awake(&self) -> bool { self.papers.is_some() && self.until.is_none() } }

/// Somebody who left, until long after the file knows it.
struct Left { person: Character, log: Log, stamp: u64, kept: Option<Instant> }

/// A hand as its agent and its person see it.
pub struct Seat { pub row: Row, pub person: Character, pub awake: bool, pub does: String, /** Whether what it does is work that goes on. */ pub working: bool }

pub struct Table {
    pub world: World,
    pub stays: HashMap<Row, Stay>,
    rows: HashMap<Key, Row>,
    left: HashMap<Row, Left>,
    /// When the agent of an account last said something.
    heard: HashMap<i64, Instant>,
    /// Prices of the exchanges as the hands of an account last saw them, and when.
    seen: HashMap<i64, HashMap<MapId, (u64, Vec<Rate>)>>,
    /// How often somebody was made or let go in an account.
    made: HashMap<i64, u64>,
    roads: Arc<Roads>,
    press: Sender<Page>,
    stamp: u64,
    saved: Instant,
    hurry: bool,
    pub spent: VecDeque<f32>,
    pub ticks: u64,
    pub faults: u32,
}

type Found = Box<dyn FnOnce(&mut Table, Result<Kept, String>) + Send>;
enum Page { Save { people: Vec<(Row, Character, Option<Log>)>, world: Saved, stamp: u64 }, Find { account: i64, name: String, then: Found }, Last(oneshot::Sender<()>) }

impl Table {
    fn new(world: World, roads: Arc<Roads>, press: Sender<Page>) -> Table {
        Table { world, stays: HashMap::new(), rows: HashMap::new(), left: HashMap::new(), heard: HashMap::new(), seen: HashMap::new(), made: HashMap::new(), roads, press, stamp: 0, saved: Instant::now(), hurry: false, spent: VecDeque::new(), ticks: 0, faults: 0 }
    }

    /// Runs a piece of the simulation. A fault in it is told and does not end the world for everybody.
    fn safe<R>(&mut self, what: &str, job: impl FnOnce(&mut World) -> R) -> Option<R> {
        let world = &mut self.world;
        let done = catch_unwind(AssertUnwindSafe(|| job(world))).ok();
        if done.is_none() { self.faults += 1; eprintln!("world: fault {} in {what}", self.faults) }
        done
    }

    /// A person opens a character. Whoever had it open before goes back to their list.
    pub fn open(&mut self, kept: Kept, viewer: Viewer) {
        let Kept { row, account, person, notes, .. } = kept;
        if let Some(s) = self.stays.get_mut(&row) {
            if let Some(old) = s.viewer.replace(viewer) { old.called.notify_one() }
            s.until = None;
            let key = s.key;
            self.safe("again", |w| w.again(key));
        } else {
            let line = viewer.line.clone();
            if self.enter(Stay { key: 0, me: 0, account, viewer: Some(viewer), papers: None, log: Log::default(), until: None, home: None, notes }, row, person).is_none() { line.close() }
        }
    }

    fn enter(&mut self, mut stay: Stay, row: Row, person: Character) -> Option<Key> {
        // The file may be older than what just left.
        let (person, log) = self.left.remove(&row).map_or((person, None), |l| (l.person, Some(l.log)));
        if let Some(log) = log { stay.log = log }
        let hand = if stay.papers.is_some() { Hand::Agent } else { Hand::Person };
        let key = self.safe("enter", |w| w.enter(person, hand))?;
        let account = stay.account;
        self.safe("account", |w| w.account(key, account));
        stay.key = key;
        self.rows.insert(key, row);
        self.stays.insert(row, stay);
        Some(key)
    }

    fn leave(&mut self, row: Row) {
        self.gather(row);
        let Some(s) = self.stays.remove(&row) else { return };
        self.rows.remove(&s.key);
        if let Some(person) = self.safe("leave", |w| w.leave(s.key)).flatten() { self.left.insert(row, Left { person, log: s.log, stamp: self.stamp + 1, kept: None }); }
        self.hurry = true;
    }

    /// The person at this seat goes away: on purpose, or because the line broke.
    pub fn quit(&mut self, row: Row, seat: u64, broken: bool) {
        let Some(s) = self.stays.get_mut(&row).filter(|s| s.viewer.as_ref().is_some_and(|v| v.seat == seat)) else { return };
        s.viewer = None;
        if broken { s.until = Some(Instant::now() + LINGER) } else { self.leave(row) }
    }

    pub fn seated(&self, row: Row, seat: u64) -> bool { self.stays.get(&row).and_then(|s| s.viewer.as_ref()).is_some_and(|v| v.seat == seat) }

    /// A message of the person at this seat.
    pub fn tell(&mut self, row: Row, seat: u64, up: Up) {
        if !self.seated(row, seat) { return }
        let key = self.stays[&row].key;
        self.safe("tell", |w| w.tell(key, up));
    }

    /// Puts a thing of somebody who is here into the stash of another character of the account.
    pub fn pass(&mut self, from: Row, at: Place, count: u16, to: Kept) -> Result<(), String> {
        const FAULT: &str = "That did not work. Nothing was moved";
        let (key, who) = match self.stays.get(&from) { Some(s) if s.account == to.account => (s.key, self.world.character(s.key).map(|c| c.name.clone()).unwrap_or_default()), _ => return Err("There is nobody to give it to.".into()) };
        let what = match at { Place::Bag(i) => self.world.character(key).and_then(|c| c.bag.get(i as usize)?.as_ref().map(|t| format!("{} × {}", count.min(t.count), t.name()))), _ => None }.unwrap_or_default();
        if let Some(s) = self.stays.get(&to.row) {
            let there = s.key;
            self.safe("pass", |w| w.pass(key, at, count, Other::Here(there))).unwrap_or(Err(FAULT.into()))?;
            if let Some(v) = self.stays.get_mut(&to.row).and_then(|s| s.viewer.as_mut()) { v.give(Down::Note { text: format!("{who} left {what} in your stash."), kind: Tone::Good }) }
        } else {
            let mut l = self.left.remove(&to.row).unwrap_or(Left { person: to.person, log: to.log, stamp: 0, kept: Some(Instant::now()) });
            let before = l.person.clone();
            let done = self.safe("pass", |w| w.pass(key, at, count, Other::Away(&mut l.person))).unwrap_or(Err(FAULT.into()));
            if done.is_ok() { (l.stamp, l.kept) = (self.stamp + 1, None) } else { l.person = before }
            self.left.insert(to.row, l);
            done?;
        }
        self.hurry = true;
        Ok(())
    }

    /// Wakes a hand, or keeps it from going to rest.
    pub fn wake(&mut self, kept: Kept, of: Option<String>) -> Result<Key, String> {
        self.heard.insert(kept.account, Instant::now());
        if let Some(s) = self.stays.get_mut(&kept.row).filter(|s| s.awake() && s.home.is_none()) { s.papers.get_or_insert_default().used = Instant::now(); return Ok(s.key) }
        let up: Vec<String> = self.stays.iter().filter(|(r, s)| **r != kept.row && s.account == kept.account && s.awake()).filter_map(|(_, s)| Some(self.world.character(s.key)?.name.clone())).collect();
        if up.len() >= AWAKE { return Err(format!("{AWAKE} hands are awake already: {}. Send one to rest with rest_hand first", up.join(", "))) }
        if self.stays.contains_key(&kept.row) {
            self.stop(kept.row);
            let s = self.stays.get_mut(&kept.row).expect("it is there");
            (s.until, s.home, s.papers) = (None, None, Some(Papers::default()));
            return Ok(s.key);
        }
        let Kept { row, account, person, log, notes } = kept;
        let mut papers = Papers::default();
        for n in notes { papers.note(n) }
        let key = self.enter(Stay { key: 0, me: 0, account, viewer: None, papers: Some(papers), log, until: None, home: None, notes: vec![] }, row, person).ok_or("It could not enter the world. Try again")?;
        if let Some(s) = self.stays.get_mut(&row) { s.log.shift = None }
        self.safe("owner", |w| w.owner(key, of));
        Ok(key)
    }

    /// Goes on with what a hand was at when the server closed.
    fn resume(&mut self, kept: Kept, of: Option<String>) {
        let (row, shift) = (kept.row, kept.log.shift.clone());
        let done = self.wake(kept, of).and_then(|key| match shift { Some(s) => self.safe("resume", |w| w.resume(key, s)).unwrap_or(Err("Its work could not go on.".into())), None => Ok(()) });
        // Nobody spoke yet: it is work that keeps it awake.
        self.heard.clear();
        if let Err(why) = done { self.rest(row, &why) }
    }

    /// Ends what a hand is at, and keeps what came of it.
    fn stop(&mut self, row: Row) {
        let Some(key) = self.stays.get(&row).map(|s| s.key) else { return };
        self.safe("stop", |w| { let _ = w.errand(key, Errand::Stop); });
        self.gather(row);
    }

    /// Sends a hand to rest: at once in a hold, after a moment elsewhere.
    pub fn rest(&mut self, row: Row, why: &str) {
        let Some(s) = self.stays.get(&row).filter(|s| s.awake()) else { return };
        let (key, before) = (s.key, s.home.clone().unwrap_or_else(|| self.does(row)));
        let hold = self.world.character(key).is_none_or(|c| safe(c.map));
        self.stop(row);
        let Some(s) = self.stays.get_mut(&row) else { return };
        s.log.did = if before.is_empty() { why.to_string() } else { format!("{before} {why}") };
        s.log.tally.stopped = Some(s.log.did.clone());
        s.home = None;
        if hold { self.leave(row) } else { s.until = Some(Instant::now() + LINGER) }
    }

    /// Sends a hand to rest that nobody drives: first out of danger, if there is a way.
    fn retire(&mut self, row: Row, why: &str) {
        let Some(s) = self.stays.get(&row).filter(|s| s.awake() && s.home.is_none()) else { return };
        let key = s.key;
        let to = self.world.character(key).filter(|c| !safe(c.map)).and_then(|c| self.roads.hold(c.map, &c.flags));
        let Some(to) = to else { return self.rest(row, why) };
        let before = self.does(row);
        self.stop(row);
        let plan = Plan { orders: vec![Order::Travel { to }], rounds: Some(1), hours: Some(HOMEWARD) };
        if !matches!(self.safe("home", |w| w.work(key, plan)), Some(Ok(()))) { return self.rest(row, why) }
        if let Some(s) = self.stays.get_mut(&row) { s.home = Some(if before.is_empty() { why.to_string() } else { format!("{before} {why}") }) }
    }

    /// Moves what a hand did from the world into its log.
    fn gather(&mut self, row: Row) {
        let Some(s) = self.stays.get(&row).filter(|s| s.papers.is_some()) else { return };
        let (key, home) = (s.key, s.home.is_some());
        let Some(mut new) = self.safe("report", |w| w.report(key)).flatten() else { return };
        // The way home is no work of anybody.
        if home { (new.rounds, new.stopped) = (0, None) }
        if let Some(s) = self.stays.get_mut(&row) { s.log.tally.add(new) }
    }

    /// Every hand of an account does what it can to be safe: its key is no longer good.
    pub fn new_key(&mut self, account: i64) {
        let all: Vec<Row> = self.stays.iter().filter(|(_, s)| s.account == account && s.papers.is_some()).map(|(r, _)| *r).collect();
        for row in all { self.retire(row, "Went to rest: there is a new key.") }
    }

    /// An agent speaks to a hand. `None` when it is at rest.
    pub fn attend(&mut self, row: Row) -> Option<Key> {
        let s = self.stays.get_mut(&row).filter(|s| s.papers.is_some() && s.until.is_none() && s.home.is_none())?;
        s.papers.as_mut()?.used = Instant::now();
        self.heard.insert(s.account, Instant::now());
        Some(s.key)
    }

    pub fn papers(&mut self, row: Row) -> Option<&mut Papers> { self.stays.get_mut(&row)?.papers.as_mut() }

    /// How many hands of an account are at work.
    pub fn busy(&self, account: i64) -> usize { self.stays.values().filter(|s| s.account == account && s.papers.is_some() && self.works(s.key)).count() }
    fn works(&self, key: Key) -> bool { self.world.shift(key).is_some_and(|s| s.state == State::Going) }

    /// What a hand does now, or what it did last, in a few words.
    fn does(&self, row: Row) -> String {
        let Some(s) = self.stays.get(&row) else { return String::new() };
        if let Some(why) = &s.home { return format!("Looks for a hold. {why}") }
        if s.until.is_some() { return s.log.did.clone() }
        match self.world.shift(s.key) {
            Some(w) if w.state == State::Going => w.note,
            Some(w) => {
                let rounds = agent::many(u32::from(w.round), "round");
                match (w.state, w.round) { (State::Failed, 0) => format!("Stopped its work: {}", w.note), (State::Failed, _) => format!("Worked {rounds}, then stopped: {}", w.note), _ => format!("Worked {rounds}. {}", w.note) }
            }
            None => self.world.glance(s.key).and_then(|g| g.task).filter(|t| t.state == State::Going).map(|t| { let e = agent::errand(&t.errand); format!("{}{}.", e[..1].to_uppercase(), &e[1..]) }).unwrap_or_default(),
        }
    }

    /// Somebody as they are now, whatever the file says.
    pub fn seat(&self, kept: Kept) -> Seat {
        let row = kept.row;
        match (self.stays.get(&row), self.left.get(&row)) {
            (Some(s), _) => { let does = self.does(row); Seat { row, person: self.world.character(s.key).cloned().unwrap_or(kept.person), awake: s.papers.is_some(), working: self.works(s.key), does: if does.is_empty() && s.papers.is_some() { "Waits for orders.".into() } else { does } } }
            (None, Some(l)) => Seat { row, person: l.person.clone(), awake: false, working: false, does: l.log.did.clone() },
            _ => Seat { row, person: kept.person, awake: false, working: false, does: kept.log.did },
        }
    }
    pub fn card(&self, kept: Kept) -> Person {
        let s = self.seat(kept);
        card(&s.person, s.awake, if s.person.class.get().hand { s.does } else { String::new() })
    }

    /// What a hand did since this was last asked.
    pub fn report(&mut self, kept: Kept) -> (Seat, world::Tally) {
        self.gather(kept.row);
        let row = kept.row;
        let tally = if let Some(s) = self.stays.get_mut(&row) { std::mem::take(&mut s.log.tally) } else {
            let stamp = self.stamp + 1;
            let l = self.left.entry(row).or_insert_with(|| Left { person: kept.person.clone(), log: kept.log.clone(), stamp: 0, kept: Some(Instant::now()) });
            let t = std::mem::take(&mut l.log.tally);
            if t != world::Tally::default() { (l.stamp, l.kept) = (stamp, None) }
            t
        };
        (self.seat(kept), tally)
    }

    /// Somebody of the account was made or let go.
    pub fn changed(&mut self, account: i64) { *self.made.entry(account).or_default() += 1 }

    /// A number that changes when the hands of an account do something else. Zero while there is nothing to tell.
    pub fn turn(&self, account: i64) -> u64 {
        let made = self.made.get(&account).copied().unwrap_or(0);
        // Where they are and what they do, without how far they are in it.
        let mut hands: Vec<(Row, bool, Option<MapId>, String)> = self.stays.iter().filter(|(_, s)| s.account == account && s.papers.is_some()).map(|(r, s)| (*r, s.awake(), self.world.character(s.key).map(|c| c.map), self.does(*r).chars().filter(|c| !c.is_ascii_digit()).collect())).collect();
        if made == 0 && hands.is_empty() { return 0 }
        hands.sort();
        let mut h = DefaultHasher::new();
        (made, hands).hash(&mut h);
        h.finish()
    }

    /// The first person of an account changed.
    pub fn belong(&mut self, account: i64, of: Option<String>) {
        let all: Vec<Key> = self.stays.values().filter(|s| s.account == account && s.papers.is_some()).map(|s| s.key).collect();
        for key in all { let of = of.clone(); self.safe("owner", |w| w.owner(key, of)); }
    }

    /// Takes a character out for good. The one who asks may not have it open elsewhere.
    pub fn forget(&mut self, row: Row) -> Result<(), String> {
        if self.stays.get(&row).is_some_and(|s| s.viewer.is_some()) { return Err("That character is still out there".into()) }
        self.leave(row);
        self.left.remove(&row);
        Ok(())
    }
    /// What somebody left in the world goes once nobody has the name any more.
    pub fn clear(&mut self, name: String) { self.safe("clear", |w| w.forget(&name)); }

    fn step(&mut self) {
        let start = Instant::now();
        let now = unix();
        self.safe("step", |w| w.step(now));
        for (key, down) in self.safe("take", World::take).unwrap_or_default() {
            let Some(s) = self.rows.get(&key).and_then(|r| self.stays.get_mut(r)) else { continue };
            if let Down::Enter { me, .. } = &down { s.me = *me }
            if let Some(p) = &mut s.papers { p.hear(&down, s.me) }
            let shown = matches!(down, Down::Frame(_));
            if let Some(v) = &mut s.viewer {
                v.give(down);
                if shown { for text in s.notes.drain(..) { v.give(Down::Note { text, kind: Tone::World }) } }
            }
        }
        for (key, up) in self.safe("asks", World::asks).unwrap_or_default() { self.errand(key, up) }
        let gone: Vec<Row> = self.stays.iter().filter(|(_, s)| s.until.is_some_and(|u| start > u)).map(|(r, _)| *r).collect();
        for row in gone { self.leave(row) }
        if self.ticks % u64::from(TICKS) == 0 { self.watch() }
        if self.ticks % u64::from(10 * TICKS) == 0 { self.look_at_prices(now) }
        if self.saved.elapsed() > if self.hurry { Duration::from_millis(500) } else { SAVE } { self.save() }
        self.ticks += 1;
        if self.spent.len() >= 1200 { self.spent.pop_front(); }
        self.spent.push_back(start.elapsed().as_secs_f32() * 1e3);
    }

    /// What a hand at work asks of the server.
    fn errand(&mut self, key: Key, up: Up) {
        let (Up::Pass { to, at, count }, Some(row)) = (up, self.rows.get(&key).copied()) else { return };
        let Some(account) = self.stays.get(&row).map(|s| s.account) else { return };
        let _ = self.press.send(Page::Find { account, name: to, then: Box::new(move |t, found| match found {
            Ok(kept) => { let _ = t.pass(row, at, count, kept); }
            Err(why) => { t.safe("refuse", |w| w.refuse(key, why)); }
        }) });
    }

    fn look_at_prices(&mut self, now: u64) {
        for s in self.stays.values().filter(|s| s.papers.is_some()) {
            let Some((map, rates)) = self.world.character(s.key).map(|c| c.map).zip(self.world.rates(s.key)) else { continue };
            self.seen.entry(s.account).or_default().insert(map, (now, rates));
        }
        self.seen.retain(|_, maps| { maps.retain(|_, m| now.saturating_sub(m.0) < 24 * 3600); !maps.is_empty() });
    }
    /// The exchanges of other maps as hands of this account last saw them, with the seconds since then.
    pub fn seen(&self, account: i64, but: MapId) -> Vec<(MapId, u64, Vec<Rate>)> {
        let mut all: Vec<_> = self.seen.get(&account).into_iter().flatten().filter(|m| *m.0 != but).map(|(m, (when, rates))| (*m, unix().saturating_sub(*when), rates.clone())).collect();
        all.sort_by_key(|m| m.0);
        all
    }

    /// Hands without work whose agent is silent go to rest.
    fn watch(&mut self) {
        let hands: Vec<(Row, Key, i64)> = self.stays.iter().filter(|(_, s)| s.awake()).map(|(r, s)| (*r, s.key, s.account)).collect();
        for (row, key, account) in hands {
            let works = self.works(key);
            let away = self.heard.get(&account).is_none_or(|h| h.elapsed() > SILENCE);
            let s = self.stays.get_mut(&row).expect("it is there");
            let papers = s.papers.as_mut().expect("a hand has papers");
            if let Some(why) = s.home.clone() {
                if works { continue }
                let there = self.world.character(key).is_some_and(|c| safe(c.map));
                self.gather(row);
                let s = self.stays.get_mut(&row).expect("it is there");
                s.home = None;
                let map = self.world.character(key).map(|c| c.map.get().name.clone()).unwrap_or_default();
                let told = if there { format!("{why} It walked to {map} first.") } else { format!("{why} It found no way to a hold and rests in {map}.") };
                s.log.did = told.clone();
                s.log.tally.stopped = Some(told);
                if there { self.leave(row) } else { s.until = Some(Instant::now() + LINGER) }
            } else if works { if !away { papers.used = Instant::now() } }
            else if papers.used.elapsed() > SILENCE && (away || self.world.glance(key).and_then(|g| g.task).is_none_or(|t| t.state != State::Going)) { self.retire(row, "Went to rest: nobody gave it orders for three minutes.") }
        }
    }

    /// Everybody and the world at the same instant, so that a sale is never kept by half.
    fn save(&mut self) {
        let hands: Vec<Row> = self.stays.iter().filter(|(_, s)| s.papers.is_some()).map(|(r, _)| *r).collect();
        for row in hands { self.gather(row) }
        self.stamp += 1;
        (self.saved, self.hurry) = (Instant::now(), false);
        self.left.retain(|_, l| l.kept.is_none_or(|k| k.elapsed() < Duration::from_secs(60)));
        let log = |c: &Character, log: Log| c.class.get().hand.then_some(log);
        let mut people: Vec<(Row, Character, Option<Log>)> = self.stays.iter().filter_map(|(r, s)| {
            let c = self.world.character(s.key)?;
            let shift = self.world.shift(s.key).filter(|w| w.state == State::Going && s.awake() && s.home.is_none());
            Some((*r, c.clone(), log(c, Log { shift, did: if s.papers.is_some() { self.does(*r) } else { String::new() }, tally: s.log.tally.clone() })))
        }).collect();
        people.extend(self.left.iter().filter(|(_, l)| l.kept.is_none()).map(|(r, l)| (*r, l.person.clone(), log(&l.person, l.log.clone()))));
        if let Some(world) = self.safe("save", |w| w.save()) { let _ = self.press.send(Page::Save { people, world, stamp: self.stamp }); }
    }

    /// The last thing that happens. The answer comes when everything is in the file.
    pub fn close(&mut self) -> oneshot::Receiver<()> {
        for s in self.stays.values() { if let Some(v) = &s.viewer { v.line.say(&Down::Refused { why: "The server is closing. Everything is kept".into() }) } }
        self.save();
        let (tell, done) = oneshot::channel();
        let _ = self.press.send(Page::Last(tell));
        done
    }
}

#[derive(Clone)]
pub struct Game { jobs: Sender<Job> }

impl Game {
    pub fn start(world: World, roads: Arc<Roads>, ledger: Arc<Ledger>) -> Game {
        let (jobs, inbox) = mpsc::channel::<Job>();
        let (press, pages) = mpsc::channel::<Page>();
        let back = jobs.clone();
        let at_work = ledger.at_work().unwrap_or_default().into_iter().map(|k| { let of = ledger.first(k.account).ok().flatten(); (k, of) }).collect::<Vec<_>>();
        std::thread::Builder::new().name("ledger".into()).spawn(move || for page in pages {
            let done = catch_unwind(AssertUnwindSafe(|| match page {
                Page::Save { people, world, stamp } => {
                    let people: Vec<ledger::Page> = people.iter().map(|(row, c, log)| ledger::Page { row: *row, person: saves::text(c), log: log.as_ref().map(saves::text) }).collect();
                    if ledger.save(&people, Some(&saves::text(&world))) { let _ = back.send(Box::new(move |t| for l in t.left.values_mut().filter(|l| l.stamp <= stamp && l.kept.is_none()) { l.kept = Some(Instant::now()) })); }
                }
                Page::Find { account, name, then } => { let found = ledger.character(account, &name); let _ = back.send(Box::new(move |t| then(t, found))); }
                Page::Last(tell) => { let _ = tell.send(()); }
            }));
            if done.is_err() { eprintln!("ledger: a page could not be written") }
        }).expect("a thread");
        std::thread::Builder::new().name("world".into()).stack_size(8 << 20).spawn(move || {
            let mut table = Table::new(world, roads, press);
            for (kept, of) in at_work { table.resume(kept, of) }
            let beat = Duration::from_secs(1) * crate::setting("SLOW", 1u32).max(1) / TICKS;
            let mut next = Instant::now() + beat;
            loop {
                match inbox.recv_timeout(next.saturating_duration_since(Instant::now())) {
                    Ok(job) => if catch_unwind(AssertUnwindSafe(|| job(&mut table))).is_err() { table.faults += 1; eprintln!("world: fault {} in a job", table.faults) },
                    Err(RecvTimeoutError::Disconnected) => return,
                    Err(RecvTimeoutError::Timeout) => {}
                }
                if Instant::now() < next { continue }
                // After a long pause the world goes on from where it was.
                next = if next.elapsed() > beat * 20 { Instant::now() } else { next } + beat;
                table.step();
                if table.faults >= FAULTS {
                    eprintln!("world: too many faults, the server ends");
                    let _ = table.close().blocking_recv();
                    std::process::exit(1);
                }
            }
        }).expect("a thread");
        Game { jobs }
    }

    pub fn run(&self, job: impl FnOnce(&mut Table) + Send + 'static) { let _ = self.jobs.send(Box::new(job)); }

    pub async fn ask<R: Send + 'static>(&self, job: impl FnOnce(&mut Table) -> R + Send + 'static) -> R {
        let (tell, answer) = oneshot::channel();
        self.run(move |t| { let _ = tell.send(job(t)); });
        answer.await.expect("the world goes on")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use rules::wire::{Doing, Intro, Seen};

    fn seen(id: Eid, x: f32, name: Option<&str>) -> Seen { Seen { id, x, y: 0.0, face: 0, doing: Doing::Stand, life: 255, effects: 0, intro: name.map(|n| Box::new(Intro::Player { name: n.into(), class: rules::content::ClassId(0), body: 0, level: 1, crew: false, agent: false, of: None })) } }

    #[test]
    fn waiting_frames_lose_nothing() {
        let mut f = Frame { tick: 2, ack: 5, seen: vec![seen(1, 1.0, Some("Tansy")), seen(2, 1.0, Some("Sorrel"))], gone: vec![9], ..Default::default() };
        merge(&mut f, Frame { tick: 4, ack: 7, seen: vec![seen(1, 2.0, None), seen(9, 3.0, Some("Juno"))], gone: vec![2], ..Default::default() });
        merge(&mut f, Frame { tick: 6, ack: 9, seen: vec![seen(1, 4.0, None)], ..Default::default() });
        assert_eq!((f.tick, f.ack, &f.gone), (6, 9, &vec![2]));
        assert_eq!(f.seen, [seen(1, 4.0, Some("Tansy")), seen(9, 3.0, Some("Juno"))]);
    }

    #[test]
    fn a_slow_line_loses_frames_but_no_news_and_is_cut_at_the_end() {
        let (line, mut inbox) = Wire::loose();
        let mut v = Viewer::new(1, line.clone(), Arc::default());
        let long = Down::Note { text: "x".repeat(LATE), kind: Tone::Plain };
        let frame = |tick, id| Down::Frame(Frame { tick, seen: vec![seen(id, 1.0, Some("Tansy"))], ..Default::default() });
        let mut next = || inbox.try_recv().ok().map(|m| m.map(|b| rules::wire::open::<Down>(&b).unwrap()));
        v.give(frame(2, 1));
        v.give(long.clone());
        for (tick, id) in [(4, 2), (6, 3)] { v.give(frame(tick, id)); }
        v.give(Down::News(vec![]));
        assert!(matches!(next(), Some(Some(Down::Frame(f))) if f.tick == 2));
        assert!(matches!(next(), Some(Some(Down::Note { .. }))) && matches!(next(), Some(Some(Down::News(_)))) && next().is_none());
        line.drained();
        v.give(frame(8, 4));
        assert!(matches!(next(), Some(Some(Down::Frame(f))) if f.tick == 8 && f.seen.len() == 3), "what waited comes in one");
        for _ in 0..LOST / LATE + 1 { v.give(long.clone()); }
        assert!(std::iter::from_fn(next).any(|m| m.is_none()), "the line is cut");
    }
    /// Two maps with a way between them, and the lockers in the first.
    fn table() -> (Table, mpsc::Receiver<Page>) {
        let map = |id: &str, to: &str, npcs: serde_json::Value| rules::Map::read(&serde_json::json!({ "id": id, "w": 40, "h": 40, "ground": { "materials": ["asphalt"], "cells": "A".repeat(2132) + "AA==" }, "props": [], "npcs": npcs, "start": [10.0, 10.0],
            "portals": [{ "to": to, "area": [20.0, 8.0, 2.0, 4.0], "arrive": [12.0, 10.0], "label": to }], "sky": { "ambient": "#223", "key": "#445", "fog": "#111", "haze": 0.2, "grade": ["#000", "#888", "#fff"] } }).to_string()).unwrap();
        let maps = vec![map("halfway", "verge", serde_json::json!([["petra", 11.0, 10.0, 0]])), map("verge", "halfway", serde_json::json!([]))];
        let roads = Arc::new(Roads::new(&maps));
        let (press, pages) = mpsc::channel();
        (Table::new(World::new(maps, None, 7, unix()), roads, press), pages)
    }
    fn kept(row: Row, class: &str, map: &str) -> Kept { Kept { row, account: 1, person: Character::new(format!("Number {row}"), rules::content::ClassId::of(class), 0, MapId::of(map), [10.0, 10.0]), log: Log::default(), notes: vec![] } }
    fn wake(t: &mut Table, k: Kept) -> Result<Key, String> { t.wake(k, Some("Sorrel".into())) }
    fn run(t: &mut Table, seconds: u32, mut until: impl FnMut(&mut Table) -> bool) -> bool { (0..seconds * TICKS).any(|_| { t.step(); until(t) }) }
    fn silent(t: &mut Table, row: Row) { let long = Instant::now() - SILENCE * 2; t.papers(row).unwrap().used = long; t.heard.clear(); }

    #[test]
    fn prices_are_known_where_no_hand_is_any_more() {
        let (mut t, _pages) = table();
        let (here, there) = (MapId::of("halfway"), MapId::of("verge"));
        wake(&mut t, kept(1, "porter", "halfway")).unwrap();
        run(&mut t, 11, |_| false);
        t.leave(1);
        let seen = t.seen(1, there);
        assert!(seen.len() == 1 && seen[0].0 == here && seen[0].1 < 60 && !seen[0].2.is_empty());
        assert!(t.seen(1, here).is_empty() && t.seen(2, there).is_empty(), "neither where one stands nor of another account");
        t.look_at_prices(unix() + 25 * 3600);
        assert!(t.seen(1, there).is_empty(), "a day later nobody remembers");
    }

    #[test]
    fn things_handed_over_are_never_lost_or_doubled() {
        let (mut t, pages) = table();
        let (hand, person) = (kept(1, "porter", "halfway"), kept(2, "breaker", "halfway"));
        let cell = hand.person.bag[0].clone().unwrap();
        let (key, at) = (wake(&mut t, hand.clone()).unwrap(), Place::Bag(0));
        let held = |t: &Table| t.world.character(t.stays[&1].key).unwrap().holds(cell.item);
        let stash = |t: &Table, row: Row| -> u32 { let c = t.stays.get(&row).map_or_else(|| &t.left[&row].person, |s| t.world.character(s.key).unwrap()); c.stash.iter().flatten().filter(|s| s.item == cell.item).map(|s| u32::from(s.count)).sum() };
        let all = held(&t);
        assert!(t.pass(1, at, 1, person.clone()).unwrap_err().contains("lockers"));
        assert_eq!((held(&t), stash(&t, 2)), (all, 0));

        // Work asks for it, and the thread of the file answers.
        let plan = |to: &str| Plan { orders: vec![Order::HandOver { to: to.into(), item: Some(cell.item) }], rounds: Some(1), hours: None };
        t.world.work(key, plan("Number 2")).unwrap();
        assert!(run(&mut t, 20, |t| {
            while let Ok(p) = pages.try_recv() { if let Page::Find { account, name, then } = p { assert_eq!((account, name.as_str()), (1, "Number 2")); then(t, Ok(person.clone())) } }
            assert_eq!(held(t) + t.left.get(&2).map_or(0, |_| stash(t, 2)), all);
            !t.works(key)
        }));
        assert_eq!((held(&t), stash(&t, 2)), (0, all), "asleep, with a file that is older");
        while pages.try_recv().is_ok() {}
        t.save();
        let Ok(Page::Save { people, .. }) = pages.try_recv() else { panic!("no save") };
        assert_eq!(people.iter().map(|p| p.0).collect::<Vec<_>>(), [1, 2], "both in the same save");

        // Awake, then with a full stash, then somebody of another account.
        let other = kept(3, "fitter", "halfway");
        let food = Place::Bag(t.world.character(key).unwrap().bag.iter().position(Option::is_some).unwrap() as u8);
        wake(&mut t, other.clone()).unwrap();
        t.pass(1, food, 1, other.clone()).unwrap();
        assert_eq!(t.world.character(t.stays[&3].key).unwrap().stash.iter().flatten().count(), 1);
        let mut full = kept(4, "breaker", "halfway");
        for s in &mut full.person.stash { *s = Some(rules::person::Stack::new(rules::content::ItemId::of("road_baton"), 1)) }
        let before = t.world.character(key).unwrap().clone();
        assert!(t.pass(1, food, 1, full.clone()).unwrap_err().contains("Number 4"));
        assert_eq!((t.world.character(key).unwrap(), &t.left[&4].person), (&before, &full.person));
        assert!(t.pass(1, food, 1, Kept { account: 2, ..kept(5, "breaker", "halfway") }).is_err() && !t.left.contains_key(&5));
    }

    #[test]
    fn three_hands_are_awake_and_the_silent_ones_go_to_rest() {
        let (mut t, _pages) = table();
        for row in 1..=3 { wake(&mut t, kept(row, "lookout", "halfway")).unwrap(); }
        assert!(wake(&mut t, kept(4, "lookout", "halfway")).unwrap_err().contains("Send one to rest"));
        assert!(wake(&mut t, Kept { account: 2, ..kept(5, "lookout", "halfway") }).is_ok());
        t.rest(2, "Sent.");
        assert!(!t.stays.contains_key(&2), "at once in a hold");
        wake(&mut t, kept(4, "lookout", "halfway")).unwrap();

        silent(&mut t, 1);
        assert!(run(&mut t, 2, |t| !t.stays.contains_key(&1)));
        let (seat, tally) = t.report(kept(1, "lookout", "halfway"));
        assert!(!seat.awake && tally.stopped.unwrap().contains("three minutes"));
        assert_eq!(t.report(kept(1, "lookout", "halfway")).1, world::Tally::default(), "told once");
    }

    #[test]
    fn a_silent_hand_in_a_field_walks_to_a_hold_first_and_work_keeps_it_awake() {
        let (mut t, _pages) = table();
        let key = wake(&mut t, kept(1, "lookout", "verge")).unwrap();
        t.world.work(key, Plan { orders: vec![Order::Travel { to: MapId::of("halfway") }, Order::Travel { to: MapId::of("verge") }], rounds: Some(1), hours: None }).unwrap();
        silent(&mut t, 1);
        assert!(!run(&mut t, 5, |t| t.stays[&1].home.is_some()), "it has work");
        assert!(run(&mut t, 120, |t| !t.works(key)));
        assert!(run(&mut t, 60, |t| !t.stays.contains_key(&1)), "nobody spoke since");
        let l = &t.left[&1];
        assert_eq!(l.person.map, MapId::of("halfway"));
        assert!(l.log.did.contains("1 round") && l.log.did.contains("three minutes") && l.log.did.contains("walked to"), "{}", l.log.did);
        assert_eq!((l.log.tally.rounds, l.log.tally.stopped.as_ref()), (1, Some(&l.log.did)));
    }
}

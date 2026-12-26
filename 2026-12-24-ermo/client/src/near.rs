//! A game without a server: the world runs in this program, and answers like a line to one.
//!
//! Nothing is written before the world has run with a game for a moment. What a file takes the place of is put away until the new
//! game was played for a while.

use crate::seat::{self, Seat};
use crate::slots::{Fault, Kept, Slots, Store, release, stamp};
use rules::content::{MapId, content};
use rules::wire::{Down, Person, Tone, Up, VERSION};
use rules::{Map, STEP};
use solo::Solo;
use std::cell::RefCell;
use std::collections::VecDeque;
use std::rc::{Rc, Weak};
use ui::{Alone, Brought, Door};

/// Steps that the world makes in one picture at most. What is missed beyond them does not happen.
const MOST: u32 = 5;
/// Seconds between two saves.
const SAVE: f64 = 10.0;
/// Seconds until a map that did not come is asked for again.
const AGAIN: f64 = 3.0;
/// Steps after which a game counts as one that runs.
const PROOF: u32 = 10;
/// Saves of a new game after which the one from before it is let go: about ten minutes of play.
const WHILE: u64 = 60;

const NEWER: &str = "There is a new version. Load this page again";
const HOLDS: &str = "Another tab asked for this game. It stays here, because the browser has no room to save it. Save it to a file";

/// Twenty steps a second, whatever the rate of pictures.
#[derive(Default)]
struct Pace { next: f64 }
impl Pace {
    fn steps(&mut self, now: f64) -> u32 {
        let step = f64::from(STEP);
        let n = (((now - self.next) / step + 1e-6).floor() + 1.0).max(0.0);
        if n > f64::from(MOST) { self.next = now + step; return MOST }
        self.next += n * step;
        n as u32
    }
}

/// What a game takes the place of, until it is written itself.
struct Prior { text: Option<String>, door: Door, /** Whether that is put away then. */ stays: bool }

struct Game {
    slots: Slots<Box<dyn Store>>,
    /// Of this page, and of the save if the page has none.
    release: u64,
    wrote: u64,
    solo: Option<Solo>,
    maps: Vec<Map>,
    /// Maps that are still to be asked for, and from when on.
    wants: Vec<(String, f64)>,
    /// Whether this page has the game, and what it found is known.
    seated: bool,
    door: Door,
    /// What the world begins with.
    saved: Option<String>,
    prior: Option<Prior>,
    /// Whether what begins now is the game from before.
    returns: bool,
    /// Whether a game from before is there.
    before: bool,
    /// Steps since the world began, and whether its mark stands.
    steps: u32,
    marked: bool,
    people: Vec<Person>,
    /// How many of the save cannot be read.
    unread: usize,
    brought: Option<(Brought, String)>,
    /// What was told before the world was there.
    early: Vec<Up>,
    out: VecDeque<Down>,
    pace: Pace,
    plays: bool,
    loose: bool,
    /// Whether another page was told that the game stays here, or told this one so.
    holds: bool,
    held: bool,
    /// Whether the list of people changed since the last save.
    due: bool,
    kept: u32,
    kept_at: f64,
}

impl Game {
    fn new(store: Box<dyn Store>, release: u64) -> Game {
        let wants = MapId::all().map(|m| (m.get().id.clone(), 0.0)).collect();
        Game {
            slots: Slots::new(store), release, wrote: 0, solo: None, maps: vec![], wants, seated: false, door: Door::Open, saved: None, prior: None, returns: false, before: false, steps: 0, marked: false, people: vec![], unread: 0,
            brought: None, early: vec![], out: VecDeque::new(), pace: Pace::default(), plays: false, loose: false, holds: false, held: false, due: false, kept: 0, kept_at: 0.0,
        }
    }

    /// Takes what is kept, once no other page has it.
    fn sit(&mut self) {
        (self.seated, self.held) = (true, false);
        self.loose = !self.slots.takes();
        self.open();
        self.slots.claim();
        self.before = self.slots.before().is_some();
        if self.saved.as_deref().is_some_and(|t| self.slots.marked(t)) && self.door == Door::Open { self.door = Door::Stopped }
        self.read();
    }
    fn open(&mut self) {
        (self.door, self.saved) = match self.slots.open() {
            Kept::Nothing => (Door::Open, None),
            Kept::Whole(text) => (Door::Open, Some(text)),
            Kept::Torn(text) => (Door::Unread("The saved game is damaged".into()), Some(text)),
        };
    }
    fn mark(&mut self) { if let Some(t) = &self.saved { self.slots.mark(t); self.marked = true } }
    fn unmark(&mut self) {
        if !std::mem::take(&mut self.marked) { return }
        // What stopped a page before is still in the slots.
        match &self.prior { Some(Prior { text: Some(t), door: Door::Stopped, .. }) => self.slots.mark(t), _ => self.slots.unmark() }
    }

    /// Who is in a game, and how many of it cannot be read.
    fn list_of(&self, text: &str) -> Result<(Vec<Person>, usize), String> {
        if self.release > 0 && release(text) > self.release { return Err(NEWER.into()) }
        Solo::people(text)
    }
    /// The people of the saved game, long before the world is there.
    fn read(&mut self) {
        self.people.clear();
        self.unread = 0;
        let (Door::Open, Some(text)) = (&self.door, self.saved.clone()) else { return };
        self.mark();
        match self.list_of(&text) { Ok(all) => { (self.people, self.unread) = all; self.wrote = release(&text) } Err(why) => self.door = Door::Unread(why) }
        self.unmark();
    }
    /// Leaves everything that ran, and begins with what is in `saved`.
    fn afresh(&mut self) {
        (self.solo, self.plays, self.due, self.door, self.steps) = (None, false, false, Door::Open, 0);
        self.unmark();
        self.early.clear();
        self.read();
        self.list();
    }
    /// The game goes on in another page.
    fn lose(&mut self) {
        self.held = seat::held();
        self.loose = !self.slots.takes();
        self.unmark();
        (self.solo, self.saved, self.prior, self.brought, self.plays, self.due, self.door, self.unread) = (None, None, None, None, false, false, Door::Elsewhere, 0);
        self.people.clear();
        self.early.clear();
        self.out.clear();
        self.list();
        seat::leave();
    }
    /// Whether this page has the only copy of the game.
    fn only(&self) -> bool { self.loose && self.solo.is_some() && (!self.people.is_empty() || self.unread > 0) }
    /// Keeps the game although another page wants it.
    fn hold(&mut self) {
        if std::mem::replace(&mut self.holds, true) { return }
        self.out.push_back(if self.plays { Down::Note { text: format!("{HOLDS}."), kind: Tone::Bad } } else { Down::Refused { why: HOLDS.into() } });
    }
    fn list(&mut self) { self.out.push_back(Down::Open { account: String::new(), token: String::new(), people: self.people.clone() }) }

    fn tell(&mut self, up: Up) {
        if let Some(s) = &mut self.solo { s.tell(up); return self.collect() }
        match up {
            Up::Hello { .. } => { self.out.push_back(Down::Welcome { version: VERSION, mark: content().mark, online: 1 }); self.list() }
            Up::Make { .. } | Up::Forget { .. } | Up::Enter { .. } if self.door == Door::Open => self.early.push(up),
            _ => {}
        }
    }
    fn collect(&mut self) {
        for d in self.solo.iter_mut().flat_map(Solo::take) {
            match &d {
                Down::Enter { .. } => { if !self.plays { seat::stay() } self.plays = true }
                Down::Open { people, .. } => { (self.plays, self.due) = (false, true); self.people.clone_from(people) }
                Down::People { people } => { self.due = true; self.people.clone_from(people) }
                _ => {}
            }
            self.out.push_back(d);
        }
    }

    fn begin(&mut self, seed: u64, unix: u64) {
        self.mark();
        self.steps = 0;
        match Solo::new(self.maps.clone(), self.saved.as_deref(), seed, unix) {
            Ok(mut s) => {
                s.tell(Up::Hello { version: VERSION, mark: content().mark, token: None });
                // Whoever stands at the door was welcomed long ago.
                for d in s.take() { if let Down::Open { people, .. } = d && people != self.people { self.people.clone_from(&people); self.out.push_back(Down::People { people }) } }
                self.solo = Some(s);
                for up in std::mem::take(&mut self.early) { self.tell(up) }
            }
            Err(why) => {
                self.unmark();
                self.early.clear();
                // A file that does not begin leaves what was there.
                if let Some(prior) = self.prior.take() {
                    self.returns = false;
                    self.saved = prior.text;
                    if prior.door == Door::Open { self.afresh() } else { self.people.clear(); self.unread = 0; self.door = prior.door; self.list() }
                    self.out.push_back(Down::Refused { why });
                } else { self.door = Door::Unread(why); self.people.clear() }
            }
        }
    }

    fn run(&mut self, now: f64, unix: u64) {
        match seat::state() {
            Seat::Mine if !self.seated => self.sit(),
            Seat::Other if self.seated && self.only() => self.hold(),
            Seat::Other if !self.seated || self.door != Door::Elsewhere => { self.seated = true; self.lose() }
            _ => {}
        }
        if !self.seated || self.door != Door::Open { return }
        if self.solo.is_none() && self.wants.is_empty() && self.maps.len() == MapId::all().count() { self.begin(seat::chance(), unix) }
        if self.solo.is_some() && self.steps < PROOF && !self.marked { self.mark() }
        for _ in 0..self.pace.steps(now) {
            let Some(s) = &mut self.solo else { break };
            s.step(unix);
            self.steps = self.steps.saturating_add(1);
            self.collect();
            if self.steps == PROOF && self.saved.is_some() && self.prior.is_some() { self.due = true }
        }
        if self.steps >= PROOF { self.unmark() }
        if self.due || self.plays && !(0.0..SAVE).contains(&(now - self.kept_at)) { self.kept_at = now; self.save() }
    }
    fn save(&mut self) {
        // A game that was never kept has to show first that it runs.
        if self.saved.is_some() && self.steps < PROOF { return }
        let Some(s) = &mut self.solo else { return };
        self.due = false;
        // Nobody ever was here.
        if self.people.is_empty() && self.saved.is_none() { return }
        let text = stamp(&s.save(), self.release.max(self.wrote));
        self.write(text);
    }
    fn write(&mut self, text: String) {
        let away = match &self.prior { Some(Prior { text: Some(old), stays: true, .. }) => { if !self.slots.put_away(old) { self.slots.forget_before(); self.loose = true; self.saved = Some(text); return } true } _ => false };
        match self.slots.write(&text) {
            Ok(()) => {
                self.kept += 1;
                (self.loose, self.holds, self.prior) = (false, false, None);
                self.before |= away;
                if self.before && (std::mem::take(&mut self.returns) || self.slots.before().is_none_or(|b| b.0 > WHILE)) { self.slots.forget_before(); self.before = false }
            }
            Err(Fault::Room) => { if away { self.slots.forget_before() } self.loose = true }
            // Two pages, and what this one has is nowhere else.
            Err(Fault::Other) if self.loose => if away { self.slots.forget_before() },
            Err(Fault::Other) => { if away { self.slots.forget_before() } return self.lose() }
        }
        self.saved = Some(text);
    }
    fn text(&mut self) -> Option<String> { let n = self.release.max(self.wrote); self.solo.as_mut().map(|s| stamp(&s.save(), n)).or_else(|| self.saved.clone()) }

    /// Whether what is here stays when something takes its place.
    fn stays(&self) -> bool { !self.loose && !self.before }
    fn bring(&mut self, name: String, text: String) {
        if self.door == Door::Elsewhere { return }
        match self.list_of(&text) {
            Ok((p, n)) if p.is_empty() => self.out.push_back(Down::Refused { why: if n > 0 { "Nobody in that file can be read today" } else { "Nobody is in that file" }.into() }),
            Ok((people, unread)) => { let free = self.door == Door::Open && self.saved.is_none() && self.people.is_empty() && self.early.is_empty(); self.brought = Some((Brought { name, people, unread }, text)); if free { self.take(true) } }
            Err(why) => self.out.push_back(Down::Refused { why }),
        }
    }
    /// Asks whether the game from before shall come back.
    fn back(&mut self) {
        let Some((_, text)) = self.slots.before() else { self.before = false; return };
        match self.list_of(&text) { Ok((people, unread)) => self.brought = Some((Brought { name: String::new(), people, unread }, text)), Err(why) => self.out.push_back(Down::Refused { why }) }
    }
    /// Puts what was brought in the place of this game, or away.
    fn take(&mut self, yes: bool) {
        let Some((b, text)) = self.brought.take().filter(|_| yes) else { return };
        self.returns = b.name.is_empty();
        let stays = !self.before && !self.returns;
        // Of several files only the last one takes the place of what was there first.
        if self.prior.is_none() { self.prior = Some(Prior { text: self.text(), door: self.door.clone(), stays }) }
        self.saved = Some(text);
        self.afresh();
    }
    /// Begins without the game that cannot be read.
    fn anew(&mut self) {
        if self.prior.is_none() { self.prior = Some(Prior { text: self.saved.take(), door: self.door.clone(), stays: !self.before }) }
        self.saved = None;
        self.afresh();
    }
}

thread_local! { static HERE: RefCell<Weak<RefCell<Game>>> = const { RefCell::new(Weak::new()) } }
/// For what the browser tells between two pictures. Nothing happens if the game broke while it ran.
fn here(f: impl FnOnce(&mut Game)) { if let Some(g) = HERE.with_borrow(Weak::upgrade) && let Ok(mut g) = g.try_borrow_mut() { f(&mut g) } }
/// The page goes away or is hidden. It is not stuck, so no mark stays behind.
pub fn farewell() { here(|g| { g.unmark(); if g.plays || g.due { g.save() } }) }
/// Another page asks for the game.
pub fn called() { here(|g| if g.seated && g.door != Door::Elsewhere { g.save(); if g.only() { g.holds = false; g.hold(); seat::hold() } else if g.door != Door::Elsewhere { g.lose() } }) }

pub struct Near(Rc<RefCell<Game>>);
impl Near {
    /// `release` is the one of this page, or 0.
    pub fn open(store: Box<dyn Store>, release: u64) -> Near {
        let game = Rc::new(RefCell::new(Game::new(store, release)));
        HERE.set(Rc::downgrade(&game));
        seat::ask(false);
        Near(game)
    }
    /// Whether it is known who has the game, and what is in it.
    pub fn ready(&self) -> bool { self.0.borrow().seated }
    pub fn tell(&mut self, up: Up) { self.0.borrow_mut().tell(up) }
    pub fn hear(&mut self) -> Option<Down> { self.0.borrow_mut().out.pop_front() }
    /// Lets the world go on. Once a picture.
    pub fn run(&mut self, now: f64, unix: u64) { self.0.borrow_mut().run(now, unix) }

    /// Whether somebody waits for the world.
    pub fn waits(&self) -> bool { !self.0.borrow().early.is_empty() }
    /// A map that is to be asked for now.
    pub fn wants(&mut self, now: f64) -> Option<String> {
        let mut g = self.0.borrow_mut();
        let i = g.wants.iter().position(|w| w.1 <= now)?;
        g.wants[i].1 = f64::INFINITY;
        Some(g.wants[i].0.clone())
    }
    /// A map that came, or did not.
    pub fn map(&mut self, id: &str, map: Option<&Map>, now: f64) {
        let mut g = self.0.borrow_mut();
        let Some(i) = g.wants.iter().position(|w| w.0 == id) else { return };
        match map { Some(m) => { g.wants.remove(i); g.maps.push(m.clone()) } None => { g.wants[i].1 = now + AGAIN; if !g.early.is_empty() { g.out.push_back(Down::Refused { why: "A map did not come. Asking again".into() }) } } }
    }

    pub fn look(&self, back: bool) -> Alone {
        let g = self.0.borrow();
        Alone { back, loose: g.loose, waits: !g.seated || !g.early.is_empty(), door: g.door.clone(), brought: g.brought.as_ref().map(|b| b.0.clone()), held: g.held, before: g.before, stays: g.stays(), unread: g.unread }
    }
    /// How often the game was kept since the page opened, or nothing while the browser keeps nothing.
    pub fn kept(&self) -> Option<u32> { let g = self.0.borrow(); (!g.loose).then_some(g.kept) }
    /// The whole game, for a file.
    pub fn text(&mut self) -> Option<String> { self.0.borrow_mut().text() }
    pub fn bring(&mut self, name: String, text: String) { self.0.borrow_mut().bring(name, text) }
    pub fn take(&mut self, yes: bool) { self.0.borrow_mut().take(yes) }
    pub fn back(&mut self) { self.0.borrow_mut().back() }
    /// Takes the game over from another page. Until that one has let go nothing is known.
    pub fn claim(&mut self) { let mut g = self.0.borrow_mut(); (g.seated, g.held) = (false, false); drop(g); seat::ask(true) }
    pub fn anew(&mut self) { self.0.borrow_mut().anew() }
    /// Tries once more what stopped a page.
    pub fn again(&mut self) { self.0.borrow_mut().afresh() }
}
impl Drop for Near { fn drop(&mut self) { if let Ok(mut g) = self.0.try_borrow_mut() { g.unmark(); g.save() } seat::leave() } }

#[cfg(test)]
mod tests {
    use super::*;
    use crate::slots::{Box_, Memory};

    fn maps(near: &mut Near) {
        while let Some(id) = near.wants(0.0) { near.map(&id, Map::read(&std::fs::read_to_string(format!("{}/../maps/out/{id}.json", env!("CARGO_MANIFEST_DIR"))).unwrap()).ok().as_ref(), 0.0) }
    }
    fn heard(near: &mut Near) -> Vec<Down> { std::iter::from_fn(|| near.hear()).collect() }
    fn names(all: &[Down]) -> Option<Vec<String>> { all.iter().rev().find_map(|d| if let Down::Open { people, .. } | Down::People { people } = d { Some(people.iter().map(|p| p.name.clone()).collect()) } else { None }) }
    fn class() -> rules::content::ClassId { rules::content::ClassId::find("warden").unwrap() }

    #[test]
    fn twenty_steps_a_second_at_any_rate_of_pictures() {
        for rate in [24.0, 60.0, 144.0] {
            let mut p = Pace::default();
            p.steps(100.0);
            let n: u32 = (1..=(rate as u32 * 10)).map(|i| p.steps(100.0 + f64::from(i) / rate)).sum();
            assert!((199..=201).contains(&n), "{n} steps at {rate}");
        }
        let mut p = Pace::default();
        p.steps(1.0);
        // An hour is not caught up with.
        assert_eq!((p.steps(3601.0), p.steps(3601.01), p.steps(3601.06)), (MOST, 0, 1));
    }

    #[test]
    fn people_are_shown_and_told_before_the_maps_are_here() {
        let mut near = Near::open(Box::new(Memory::default()), 0);
        near.run(0.0, 1_000);
        assert!(near.ready());
        near.tell(Up::Hello { version: VERSION, mark: 0, token: None });
        assert_eq!(names(&heard(&mut near)), Some(vec![]));
        near.tell(Up::Make { name: "Ada".into(), class: class(), body: 0 });
        assert!(near.look(false).waits && heard(&mut near).is_empty());
        let id = near.wants(0.0).unwrap();
        near.map(&id, None, 0.0);
        assert!(matches!(heard(&mut near)[..], [Down::Refused { .. }]));
        maps(&mut near);
        near.run(1.0, 1_000);
        assert!(near.look(false).waits, "one map is still missing");
        assert_eq!(near.wants(AGAIN).as_ref(), Some(&id));
        near.0.borrow_mut().wants[0].1 = 0.0;
        maps(&mut near);
        near.run(1.1, 1_000);
        assert_eq!(names(&heard(&mut near)), Some(vec!["Ada".into()]));
        assert_eq!((near.look(false).waits, near.kept()), (false, Some(1)));
        near.tell(Up::Enter { name: "Ada".into() });
        for i in 0..40 { near.run(1.2 + f64::from(i) * 0.05, 1_000) }
        let all = heard(&mut near);
        assert!(all.iter().any(|d| matches!(d, Down::Enter { .. })) && all.iter().filter_map(|d| if let Down::Frame(f) = d { Some(f.tick) } else { None }).max() >= Some(40));
        for i in 0..250 { near.run(4.0 + f64::from(i) * 0.05, 1_000) }
        assert_eq!(near.kept(), Some(2), "ten seconds make a save");

        // A file goes into another browser at once if nobody is there, and after a question if somebody is.
        let text = near.text().unwrap();
        let mut other = Near::open(Box::new(Memory::default()), 0);
        other.run(0.0, 1_000);
        other.bring("notes.txt".into(), "nothing".into());
        assert!(matches!(heard(&mut other)[..], [Down::Refused { .. }]));
        other.bring("ermo.json".into(), text.clone());
        assert_eq!(names(&heard(&mut other)), Some(vec!["Ada".into()]));
        other.bring("ermo.json".into(), text);
        assert_eq!(other.look(false).brought.unwrap().people[0].name, "Ada");
        other.take(false);
        assert!(other.look(false).brought.is_none() && other.kept() == Some(0), "nothing is written before the world ran with it");
        maps(&mut other);
        play(&mut other, 1.0, 20);
        assert_eq!((other.kept(), other.look(false).before), (Some(1), false));
    }

    #[test]
    fn a_save_that_cannot_be_read_stays_until_somebody_new_is_here() {
        let old = r#"{"ermo":999}"#;
        let mut near = Near::open(Box::new(Memory::default()), 0);
        near.0.borrow_mut().slots.write(old).unwrap();
        near.run(0.0, 1_000);
        maps(&mut near);
        near.tell(Up::Hello { version: VERSION, mark: 0, token: None });
        near.tell(Up::Make { name: "Ada".into(), class: class(), body: 0 });
        for i in 0..400 { near.run(f64::from(i) * 0.05, 1_000) }
        assert!(matches!(near.look(false).door, Door::Unread(_)) && near.kept() == Some(0));
        assert_eq!(near.text().as_deref(), Some(old));
        near.anew();
        for i in 400..800 { near.run(f64::from(i) * 0.05, 1_000) }
        assert_eq!(near.kept(), Some(0), "nobody new is here yet");
        near.tell(Up::Make { name: "Ada".into(), class: class(), body: 0 });
        near.run(50.0, 1_000);
        assert_eq!((near.kept(), near.look(false).door), (Some(1), Door::Open));
        // It is put away, and says again why it cannot be read.
        assert!(near.look(false).before);
        heard(&mut near);
        near.back();
        assert!(matches!(heard(&mut near)[..], [Down::Refused { .. }]));
    }

    fn play(near: &mut Near, from: f64, steps: u32) { for i in 0..steps { near.run(from + f64::from(i) * 0.05, 1_000) } }
    fn page(store: &Box_, release: u64) -> Near { let mut n = Near::open(Box::new(store.clone()), release); n.run(0.0, 1_000); n.tell(Up::Hello { version: VERSION, mark: 0, token: None }); n }
    fn here_are(near: &mut Near) -> Vec<String> { names(&heard(near)).unwrap() }
    /// A store with the game of somebody, and that game.
    fn game(name: &str) -> (Box_, String) {
        let store = Box_::default();
        let mut near = page(&store, 0);
        maps(&mut near);
        near.tell(Up::Make { name: name.into(), class: class(), body: 0 });
        play(&mut near, 1.0, 20);
        let text = near.text().unwrap();
        (store, text)
    }
    fn slots(store: &Box_, what: &str) -> usize { store.all.borrow().iter().filter(|(k, v)| k.starts_with("ermo.game.") && v.contains(what)).count() }

    #[test]
    fn a_file_that_stops_the_page_leaves_the_game_that_was_there() {
        let (store, _) = game("Ada");
        let mut near = page(&store, 0);
        maps(&mut near);
        play(&mut near, 1.0, 20);
        near.bring("gift.json".into(), game("Bea").1);
        near.take(true);
        assert_eq!(here_are(&mut near), ["Bea"]);
        near.run(3.0, 1_000);
        assert!(near.0.borrow().marked && slots(&store, "Bea") == 0);
        // The page hangs: nothing of it runs any more.
        std::mem::forget(near);
        let mut next = page(&store, 0);
        assert_eq!((here_are(&mut next), next.look(false).door), (vec!["Ada".into()], Door::Open));
    }

    #[test]
    fn a_game_that_stopped_a_page_is_not_tried_again_by_itself() {
        let (store, _) = game("Ada");
        let mut near = page(&store, 0);
        maps(&mut near);
        near.run(1.0, 1_000);
        std::mem::forget(near);
        let mut near = page(&store, 0);
        maps(&mut near);
        play(&mut near, 1.0, 40);
        assert!(near.look(false).door == Door::Stopped && near.0.borrow().solo.is_none() && near.text().unwrap().contains("Ada"));
        // A file that does not begin either leads back to that door.
        near.bring("gift.json".into(), game("Bea").1);
        near.take(true);
        near.0.borrow_mut().maps.pop();
        let one = near.0.borrow().maps[0].clone();
        near.0.borrow_mut().maps.push(one);
        near.run(4.0, 1_000);
        assert_eq!(near.look(false).door, Door::Stopped);
        std::mem::forget(near);
        assert_eq!(page(&store, 0).look(false).door, Door::Stopped);
        let mut near = page(&store, 0);
        maps(&mut near);
        near.again();
        near.run(1.0, 1_000);
        // Closing the page in the middle of a start is no fault of the game.
        farewell();
        std::mem::forget(near);
        let mut near = page(&store, 0);
        assert_eq!((here_are(&mut near), near.look(false).door), (vec!["Ada".into()], Door::Open));
    }

    #[test]
    fn the_game_from_before_waits_until_the_new_one_was_played_for_a_while() {
        let (store, _) = game("Ada");
        let bring = |near: &mut Near, name: &str, at: f64| { near.bring("gift.json".into(), game(name).1); HERE.set(Rc::downgrade(&near.0)); near.take(true); play(near, at, 20) };
        let mut near = page(&store, 0);
        maps(&mut near);
        assert!(near.look(false).stays);
        bring(&mut near, "Bea", 1.0);
        assert!(near.look(false).before && !near.look(false).stays && slots(&store, "Bea") == 1);
        // A second file takes the place of the first one, not of the game that was there.
        bring(&mut near, "Cato", 3.0);
        drop(near);
        let mut near = page(&store, 0);
        maps(&mut near);
        assert_eq!(here_are(&mut near), ["Cato"]);
        near.back();
        assert_eq!(near.look(false).brought.map(|b| (b.name, b.people[0].name.clone())), Some((String::new(), "Ada".into())));
        near.take(true);
        play(&mut near, 1.0, 20);
        near.0.borrow_mut().save();
        assert_eq!((here_are(&mut near), near.look(false).before, slots(&store, "Ada")), (vec!["Ada".into()], false, 2));

        bring(&mut near, "Bea", 3.0);
        for _ in 0..WHILE { assert!(near.look(false).before); near.0.borrow_mut().save() }
        assert!(!near.look(false).before && near.look(false).stays);
    }

    #[test]
    fn a_game_that_cannot_be_saved_does_not_leave_its_page() {
        let store = Box_::default();
        let mut near = page(&store, 0);
        maps(&mut near);
        store.room.set(Some(200));
        near.tell(Up::Make { name: "Ada".into(), class: class(), body: 0 });
        play(&mut near, 1.0, 20);
        assert_eq!(near.kept(), None);
        heard(&mut near);
        called();
        assert!(near.look(false).door == Door::Open && matches!(heard(&mut near)[..], [Down::Refused { .. }]) && near.text().unwrap().contains("Ada"));
        // With room again it is saved, and goes.
        store.room.set(None);
        called();
        assert_eq!((near.look(false).door, slots(&store, "Ada")), (Door::Elsewhere, 1));
    }

    #[test]
    fn a_full_store_keeps_the_game_that_a_file_would_take_the_place_of() {
        let (store, _) = game("Ada");
        let mut near = page(&store, 0);
        maps(&mut near);
        store.room.set(Some(store.all.borrow().values().map(String::len).sum::<usize>() + 100));
        near.bring("gift.json".into(), game("Bea").1);
        near.take(true);
        play(&mut near, 1.0, 20);
        assert_eq!((near.kept(), here_are(&mut near), slots(&store, "Bea")), (None, vec!["Bea".into()], 0));
        assert!(slots(&store, "Ada") > 0);
    }

    #[test]
    fn a_game_of_a_newer_release_stays_as_it_is() {
        let (_, text) = game("Ada");
        let store = Box_::default();
        crate::slots::Slots::new(store.clone()).write(&stamp(&text, 9)).unwrap();
        let was = store.all.borrow()["ermo.game.0"].clone();
        let mut old = page(&store, 5);
        maps(&mut old);
        play(&mut old, 1.0, 40);
        assert_eq!(old.look(false).door, Door::Unread(NEWER.into()));
        assert_eq!(store.all.borrow()["ermo.game.0"], was);
        drop(old);
        // A page without a number refuses nothing and leaves the number in.
        for release in [0, 12] {
            let mut near = page(&store, release);
            maps(&mut near);
            play(&mut near, 1.0, 20);
            near.0.borrow_mut().save();
            assert_eq!((near.look(false).door, crate::slots::release(&near.text().unwrap())), (Door::Open, release.max(9)));
        }
        let mut old = page(&Box_::default(), 5);
        heard(&mut old);
        old.bring("ermo.json".into(), stamp(&text, 9));
        assert!(matches!(&heard(&mut old)[..], [Down::Refused { why }] if why == NEWER));
    }

    #[test]
    fn who_cannot_be_read_is_counted_and_not_replaced_without_a_question() {
        let (_, text) = game("Ada");
        let odd = |keep: bool| { let mut v: serde_json::Value = serde_json::from_str(&text).unwrap(); let all = v["people"].as_array_mut().unwrap(); if !keep { all.clear() } all.push(serde_json::json!({ "person": { "class": "none" }, "notes": [] })); v.to_string() };
        let store = Box_::default();
        crate::slots::Slots::new(store.clone()).write(&odd(false)).unwrap();
        let mut near = page(&store, 0);
        assert_eq!((near.look(false).unread, here_are(&mut near).len()), (1, 0));
        near.bring("nobody.json".into(), odd(false));
        assert!(matches!(heard(&mut near)[..], [Down::Refused { .. }]));
        near.bring("ermo.json".into(), odd(true));
        assert_eq!(near.look(false).brought.map(|b| b.unread), Some(1));
        maps(&mut near);
        play(&mut near, 1.0, 20);
        near.0.borrow_mut().save();
        assert!(near.text().unwrap().contains("none"));
    }
}

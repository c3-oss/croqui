//! The saved game in the store of the browser: two slots in turn, and beside them the game that a file took the place of.
//!
//! A page that breaks costs the seconds since its last save. A browser or a computer that goes down costs up to about a minute,
//! because browsers bring their store to the disk only now and then.

const SLOTS: [&str; 2] = ["ermo.game.0", "ermo.game.1"];
/// The game from before the one in the slots.
const BEFORE: &str = "ermo.before";
/// The check sum of a game that is being started. It stays behind when that stops the page.
const START: &str = "ermo.start";
/// Counts the pages that had the game.
const TURN: &str = "ermo.turn";

/// Where texts are kept by name.
pub trait Store { fn get(&self, name: &str) -> Option<String>; /** False when it was not kept. An empty text takes the name away. */ fn put(&mut self, name: &str, text: &str) -> bool; }
impl Store for Box<dyn Store> {
    fn get(&self, name: &str) -> Option<String> { (**self).get(name) }
    fn put(&mut self, name: &str, text: &str) -> bool { (**self).put(name, text) }
}
/// The store of this browser, or a folder.
pub struct Shelf;
impl Store for Shelf {
    fn get(&self, name: &str) -> Option<String> { crate::shelf::get(name) }
    fn put(&mut self, name: &str, text: &str) -> bool { crate::shelf::put(name, text) }
}
/// Forgets everything with the program.
#[derive(Default)]
pub struct Memory(std::collections::HashMap<String, String>);
impl Store for Memory {
    fn get(&self, name: &str) -> Option<String> { self.0.get(name).cloned() }
    fn put(&mut self, name: &str, text: &str) -> bool { if text.is_empty() { self.0.remove(name); } else { self.0.insert(name.into(), text.into()); } true }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Fault { /** The store is full, or may not be used. */ Room, /** Somebody else wrote meanwhile: this game is no longer the last one. */ Other }

/// What the slots hold.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Kept { Nothing, Whole(String), /** No slot is whole. The longer text, as far as it goes. */ Torn(String) }

/// FNV-1a over 64 bits.
fn sum(text: &str) -> u64 { text.bytes().fold(0xcbf2_9ce4_8422_2325, |h, b| (h ^ u64::from(b)).wrapping_mul(0x0100_0000_01b3)) }
fn record(count: u64, text: &str) -> String { format!("{count} {:016x} {text}", sum(text)) }
/// The counter and the text of a record that is whole.
fn read(record: &str) -> Option<(u64, &str)> {
    let mut parts = record.splitn(3, ' ');
    let (count, mark, text) = (parts.next()?.parse().ok()?, u64::from_str_radix(parts.next()?, 16).ok()?, parts.next()?);
    (sum(text) == mark).then_some((count, text))
}

const HEAD: &str = "{\"release\":";
/// The release of the page that wrote a game, or 0.
pub fn release(text: &str) -> u64 {
    if let Some(rest) = text.strip_prefix(HEAD) { return rest.split(|c: char| !c.is_ascii_digit()).next().and_then(|n| n.parse().ok()).unwrap_or(u64::MAX) }
    serde_json::from_str::<serde_json::Value>(text).ok().and_then(|v| v["release"].as_u64()).unwrap_or(0)
}
/// The same game, written by this release.
pub fn stamp(text: &str, release: u64) -> String {
    let bare = text.strip_prefix(HEAD).map_or_else(|| text.strip_prefix('{'), |rest| rest.split_once(',').map(|r| r.1));
    match bare { Some(bare) if release > 0 => format!("{HEAD}{release},{bare}"), Some(bare) => format!("{{{bare}"), None => text.into() }
}

pub struct Slots<S> { store: S, /** Counter of the last record that was read or written here. */ count: u64, turn: u64 }

impl<S: Store> Slots<S> {
    pub fn new(store: S) -> Slots<S> { Slots { store, count: 0, turn: 0 } }
    /// Whether the store takes anything at all.
    pub fn takes(&mut self) -> bool { let yes = self.store.put("ermo.try", "1"); self.store.put("ermo.try", ""); yes }
    fn turn(&self) -> u64 { self.store.get(TURN).and_then(|t| t.parse().ok()).unwrap_or(0) }
    /// From now on whoever had the game before writes nothing any more.
    pub fn claim(&mut self) { self.turn = self.turn() + 1; self.store.put(TURN, &self.turn.to_string()); }

    /// Notes that a game is being started.
    pub fn mark(&mut self, text: &str) { self.store.put(START, &format!("{:016x}", sum(text))); }
    /// As long as a mark, so that there is always room for the next one.
    pub fn unmark(&mut self) { self.store.put(START, "0000000000000000"); }
    /// Whether this very game was being started when a page stopped.
    pub fn marked(&self, text: &str) -> bool { self.store.get(START).is_some_and(|m| m == format!("{:016x}", sum(text))) }

    /// The game from before, and how many saves ago it was put away.
    pub fn before(&self) -> Option<(u64, String)> { let r = self.store.get(BEFORE)?; let (count, text) = read(&r)?; Some((self.count.saturating_sub(count), text.into())) }
    /// False if it is not there afterwards.
    pub fn put_away(&mut self, text: &str) -> bool { let r = record(self.count, text); self.store.put(BEFORE, &r) && self.store.get(BEFORE).as_ref() == Some(&r) }
    pub fn forget_before(&mut self) { self.store.put(BEFORE, ""); }

    fn all(&self) -> [Option<String>; 2] { SLOTS.map(|s| self.store.get(s)) }

    /// The newest text that is whole. What is written from now on comes after it.
    pub fn open(&mut self) -> Kept {
        let all = self.all();
        self.count = 0;
        if let Some((count, text)) = all.iter().flatten().filter_map(|r| read(r)).max_by_key(|r| r.0) { self.count = count; return Kept::Whole(text.into()) }
        let bare = |r: &String| r.splitn(3, ' ').nth(2).unwrap_or(r).to_string();
        all.iter().flatten().map(bare).max_by_key(String::len).map_or(Kept::Nothing, Kept::Torn)
    }

    /// Writes over the older slot. The other one stays as it is until this one is whole.
    pub fn write(&mut self, text: &str) -> Result<(), Fault> {
        let [a, b] = self.all().map(|r| r.as_deref().and_then(read).map(|r| r.0));
        if a.max(b).unwrap_or(0) > self.count || self.turn() > self.turn { return Err(Fault::Other) }
        let slot = usize::from(a > b);
        if !self.store.put(SLOTS[slot], &record(self.count + 1, text)) { return Err(Fault::Room) }
        self.count += 1;
        Ok(())
    }
}

/// A store that several can open, with so much room.
#[cfg(test)]
#[derive(Clone, Default)]
pub struct Box_ { pub all: std::rc::Rc<std::cell::RefCell<std::collections::HashMap<String, String>>>, pub room: std::rc::Rc<std::cell::Cell<Option<usize>>> }

#[cfg(test)]
mod tests {
    use super::*;

    impl Store for Box_ {
        fn get(&self, name: &str) -> Option<String> { self.all.borrow().get(name).cloned() }
        fn put(&mut self, name: &str, text: &str) -> bool {
            let others: usize = self.all.borrow().iter().filter(|r| r.0 != name).map(|r| r.1.len()).sum();
            if text.is_empty() { self.all.borrow_mut().remove(name); return true }
            if self.room.get().is_some_and(|r| others + text.len() > r) { return false }
            self.all.borrow_mut().insert(name.into(), text.into());
            true
        }
    }
    fn whole(s: &str) -> Kept { Kept::Whole(s.into()) }

    #[test]
    fn the_newest_slot_is_read_and_the_older_one_is_written() {
        let store = Box_::default();
        let mut s = Slots::new(store.clone());
        assert_eq!(s.open(), Kept::Nothing);
        for n in 1..=5 {
            s.write(&format!("game {n}")).unwrap();
            assert_eq!(Slots::new(store.clone()).open(), whole(&format!("game {n}")));
        }
        let mut both: Vec<String> = store.all.borrow().values().map(|r| read(r).unwrap().1.to_string()).collect();
        both.sort();
        assert_eq!(both, ["game 4", "game 5"]);
        // Whoever opens it later goes on counting.
        let mut later = Slots::new(store.clone());
        later.open();
        later.write("game 6").unwrap();
        assert_eq!(Slots::new(store).open(), whole("game 6"));
    }

    #[test]
    fn a_torn_slot_costs_one_save_and_not_the_game() {
        let store = Box_::default();
        let mut s = Slots::new(store.clone());
        s.write("{\"old\":1}").unwrap();
        s.write("{\"new\":2}").unwrap();
        let newest = SLOTS.into_iter().find(|n| store.get(n).unwrap().ends_with("2}")).unwrap();
        let good = store.get(newest).unwrap();
        for torn in [&good[..good.len() - 3], &good[..5], "", "nonsense", &good.replace('2', "3")] {
            store.all.borrow_mut().insert(newest.into(), torn.into());
            let mut s = Slots::new(store.clone());
            assert_eq!(s.open(), whole("{\"old\":1}"), "{torn:?}");
            // The next save goes over the torn one.
            s.write("next").unwrap();
            assert!(store.get(newest).unwrap().ends_with("next"));
        }
        for n in SLOTS { store.all.borrow_mut().insert(n.into(), "7 00 {\"half".into()); }
        assert_eq!(Slots::new(store).open(), Kept::Torn("{\"half".into()));
    }

    #[test]
    fn a_full_store_keeps_what_it_has() {
        let store = Box_::default();
        store.room.set(Some(80));
        let mut s = Slots::new(store.clone());
        s.write("small").unwrap();
        assert_eq!(s.write(&"x".repeat(100)), Err(Fault::Room));
        assert_eq!(Slots::new(store.clone()).open(), whole("small"));
        s.write("again").unwrap();
        assert_eq!(Slots::new(store.clone()).open(), whole("again"));
        store.room.set(Some(0));
        assert_eq!((Slots::new(store.clone()).put_away("a"), Slots::new(store).before()), (false, None));
    }

    #[test]
    fn whoever_was_overtaken_writes_nothing() {
        let store = Box_::default();
        let (mut one, mut two) = (Slots::new(store.clone()), Slots::new(store.clone()));
        one.write("one").unwrap();
        two.open();
        two.write("two").unwrap();
        assert_eq!(one.write("one, later"), Err(Fault::Other));
        assert_eq!(Slots::new(store).open(), whole("two"));
        two.write("two, later").unwrap();
    }

    #[test]
    fn whoever_claims_the_game_stops_the_others_before_it_writes() {
        let store = Box_::default();
        let (mut one, mut two) = (Slots::new(store.clone()), Slots::new(store));
        one.claim();
        one.write("one").unwrap();
        two.open();
        two.claim();
        assert_eq!(one.write("one, later"), Err(Fault::Other));
        two.write("two").unwrap();
    }

    #[test]
    fn a_mark_means_one_game_and_a_game_put_away_ages_with_the_saves() {
        let mut s = Slots::new(Box_::default());
        s.write("own").unwrap();
        s.mark("own");
        assert!(s.marked("own") && !s.marked("other"));
        s.unmark();
        assert!(!s.marked("own"));
        assert!(s.put_away("own"));
        for _ in 0..3 { s.write("new").unwrap() }
        assert_eq!(s.before(), Some((3, "own".into())));
        s.forget_before();
        assert_eq!(s.before(), None);
    }

    #[test]
    fn a_game_carries_the_release_that_wrote_it() {
        let bare = r#"{"aside":[],"ermo":1}"#;
        let new = stamp(bare, 1_798_000_000);
        assert_eq!((release(bare), release(&new)), (0, 1_798_000_000));
        assert_eq!(serde_json::from_str::<serde_json::Value>(&new).unwrap()["ermo"], 1);
        assert_eq!((stamp(&new, 7), stamp(&new, 0)), (stamp(bare, 7), bare.into()));
        // Somebody laid it out anew in an editor.
        assert_eq!(release("{ \"ermo\": 1,\n  \"release\": 12 }"), 12);
        assert_eq!((release("half a ga"), stamp("half a ga", 5)), (0, "half a ga".into()));
    }
}

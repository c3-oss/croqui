//! Accounts, characters and the state of the world, in one SQLite file.

use argon2::Argon2;
use argon2::password_hash::{PasswordHasher, PasswordVerifier, phc::PasswordHash};
use rules::content::ClassId;
use rules::Character;
use rusqlite::{Connection, OptionalExtension, params};
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::collections::HashMap;
use std::sync::{Mutex, MutexGuard};
use std::time::{Duration, Instant};
use world::account::{clean, newcomer, room};
use world::saves::{self, Log};

/// Goes up when the tables change. What the characters and the world in them say is for `saves` to read.
const FORM: i64 = 1;
const TRIES: u32 = 5;
const LOCK: Duration = Duration::from_secs(30);
const SESSION_DAYS: u32 = 60;
/// Names that one account may keep from others, of everybody it ever made.
const NAMES: i64 = 60;

pub struct Ledger {
    db: Mutex<Connection>,
    /// Wrong passwords in a row, by account name and by where they come from.
    missed: Mutex<HashMap<(String, String), (u32, Instant)>>,
}

/// A character as the server moves it around: the row it lives in, and what the file says.
#[derive(Clone, Debug)]
pub struct Kept { pub row: i64, pub account: i64, pub person: Character, pub log: Log, /** What the content lost since the last time. */ pub notes: Vec<String> }

/// What goes into the file of one character. People have no log.
pub struct Page { pub row: i64, pub person: String, pub log: Option<String> }

fn hex(bytes: &[u8]) -> String { bytes.iter().map(|b| format!("{b:02x}")).collect() }
fn secret() -> String {
    let mut bytes = [0; 24];
    getrandom::fill(&mut bytes).expect("the system gives random numbers");
    hex(&bytes)
}
/// Tokens and keys are random, so a plain digest is enough to keep them out of the file.
fn digest(secret: &str) -> String { hex(&Sha256::digest(secret.as_bytes())) }

pub type Said<T> = Result<T, String>;
fn oops(e: rusqlite::Error) -> String {
    eprintln!("ledger: {e}");
    "The ledger could not be read. Try again".into()
}

impl Ledger {
    pub fn open(path: &str) -> Result<Ledger, Box<dyn std::error::Error>> {
        let db = Connection::open(path)?;
        db.busy_timeout(Duration::from_secs(5))?;
        let form: i64 = db.query_row("PRAGMA user_version", [], |r| r.get(0))?;
        if form > FORM { return Err(format!("{path} was written by a newer server").into()) }
        db.execute_batch(
            "PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL; PRAGMA foreign_keys = ON;
             CREATE TABLE IF NOT EXISTS accounts (id INTEGER PRIMARY KEY, name TEXT NOT NULL, low TEXT NOT NULL UNIQUE, password TEXT NOT NULL, since TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, key TEXT UNIQUE);
             CREATE TABLE IF NOT EXISTS sessions (digest TEXT PRIMARY KEY, account INTEGER NOT NULL REFERENCES accounts ON DELETE CASCADE, since TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
             CREATE TABLE IF NOT EXISTS characters (id INTEGER PRIMARY KEY AUTOINCREMENT, account INTEGER NOT NULL REFERENCES accounts ON DELETE CASCADE, low TEXT NOT NULL UNIQUE, data TEXT NOT NULL, log TEXT);
             CREATE INDEX IF NOT EXISTS people ON characters(account);
             CREATE TABLE IF NOT EXISTS names (low TEXT PRIMARY KEY, account INTEGER NOT NULL);
             CREATE INDEX IF NOT EXISTS named ON names(account);
             CREATE TABLE IF NOT EXISTS world (one INTEGER PRIMARY KEY CHECK (one = 1), data TEXT NOT NULL);
             CREATE TABLE IF NOT EXISTS aside (since TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, data TEXT NOT NULL);",
        )?;
        db.pragma_update(None, "user_version", FORM)?;
        Ok(Ledger { db: Mutex::new(db), missed: Mutex::default() })
    }

    fn db(&self) -> MutexGuard<'_, Connection> { self.db.lock().unwrap_or_else(|e| e.into_inner()) }

    pub fn sign_up(&self, name: &str, password: &str) -> Said<(i64, String)> {
        let name = clean(name);
        if name.chars().count() < 3 { return Err("The account name needs 3 to 16 letters or numbers".into()) }
        if password.chars().count() < 8 { return Err("The password needs at least 8 characters".into()) }
        if password.len() > 256 { return Err("That password is too long".into()) }
        let low = name.to_lowercase();
        let taken = || "That account name is taken".to_string();
        // Costs nothing to find out before the slow part.
        if self.db().query_row("SELECT 1 FROM accounts WHERE low = ?1", [&low], |_| Ok(())).optional().map_err(oops)?.is_some() { return Err(taken()) }
        let hash = Argon2::default().hash_password(password.as_bytes()).map_err(|_| "That password cannot be used")?.to_string();
        let db = self.db();
        let added = db.execute("INSERT OR IGNORE INTO accounts (name, low, password) VALUES (?1, ?2, ?3)", params![name, low, hash]).map_err(oops)?;
        if added == 0 { return Err(taken()) }
        Ok((db.last_insert_rowid(), name))
    }

    /// `from` is where the attempt comes from, so that a stranger cannot lock someone out.
    pub fn sign_in(&self, name: &str, password: &str, from: &str) -> Said<(i64, String)> {
        let low = clean(name).to_lowercase();
        let place = (low.clone(), from.to_string());
        {
            let mut missed = self.missed.lock().unwrap_or_else(|e| e.into_inner());
            missed.retain(|_, (_, last)| last.elapsed() < LOCK);
            if missed.get(&place).is_some_and(|(n, _)| *n >= TRIES) { return Err("Too many tries. Wait half a minute".into()) }
        }
        let row = self.db().query_row("SELECT id, name, password FROM accounts WHERE low = ?1", [&low], |r| Ok((r.get::<_, i64>(0)?, r.get::<_, String>(1)?, r.get::<_, String>(2)?))).optional().map_err(oops)?;
        let password = &password.as_bytes()[..password.len().min(256)];
        let right = match &row {
            Some((_, _, hash)) => PasswordHash::new(hash).is_ok_and(|h| Argon2::default().verify_password(password, &h).is_ok()),
            // Takes the time of a real check, so that the answer does not tell which names exist.
            None => { let _ = Argon2::default().hash_password(password); false }
        };
        let mut missed = self.missed.lock().unwrap_or_else(|e| e.into_inner());
        match row {
            Some((id, name, _)) if right => { missed.remove(&place); Ok((id, name)) }
            _ => { let m = missed.entry(place).or_insert((0, Instant::now())); *m = (m.0 + 1, Instant::now()); Err("Wrong name or password".into()) }
        }
    }

    pub fn open_session(&self, account: i64) -> Said<String> {
        let token = secret();
        let db = self.db();
        db.execute("DELETE FROM sessions WHERE since < datetime('now', ?1)", [format!("-{SESSION_DAYS} days")]).map_err(oops)?;
        db.execute("INSERT INTO sessions (digest, account) VALUES (?1, ?2)", params![digest(&token), account]).map_err(oops)?;
        Ok(token)
    }

    pub fn resume(&self, token: &str) -> Said<Option<(i64, String)>> {
        self.db().query_row(
            "SELECT accounts.id, accounts.name FROM sessions JOIN accounts ON accounts.id = account WHERE digest = ?1 AND sessions.since >= datetime('now', ?2)",
            params![digest(token), format!("-{SESSION_DAYS} days")], |r| Ok((r.get(0)?, r.get(1)?)),
        ).optional().map_err(oops)
    }

    pub fn close_session(&self, token: &str) { let _ = self.db().execute("DELETE FROM sessions WHERE digest = ?1", [digest(token)]).map_err(oops); }

    /// Everybody of an account, people and hands, in the order in which they were made.
    pub fn all(&self, account: i64) -> Said<Vec<Kept>> { self.many("SELECT id, account, data, log FROM characters WHERE account = ?1 ORDER BY id", [account]) }

    /// Hands that were at work when the server closed.
    pub fn at_work(&self) -> Said<Vec<Kept>> { Ok(self.many("SELECT id, account, data, log FROM characters WHERE json_extract(log, '$.shift.state') = 'going' ORDER BY id", [])?.into_iter().filter(|k| k.log.shift.is_some()).collect()) }

    pub fn make(&self, account: i64, name: &str, class: ClassId, body: u8, fresh: impl FnOnce(String) -> Character) -> Said<()> {
        let name = newcomer(name, class, body)?;
        let low = name.to_lowercase();
        let mut db = self.db();
        let deal = db.transaction().map_err(oops)?;
        let (people, hands) = kinds(&deal, account).map_err(oops)?;
        room(class, people, hands)?;
        // Stalls know people by name, so a name stays with the account that first used it.
        let (known, kept): (bool, i64) = deal.query_row("SELECT EXISTS (SELECT 1 FROM names WHERE low = ?1), (SELECT count(*) FROM names WHERE account = ?2)", params![low, account], |r| Ok((r.get(0)?, r.get(1)?))).map_err(oops)?;
        if !known && kept >= NAMES { return Err(format!("This account has used {NAMES} names. Take one of them again")) }
        deal.execute("INSERT OR IGNORE INTO names (low, account) VALUES (?1, ?2)", params![low, account]).map_err(oops)?;
        let owner: i64 = deal.query_row("SELECT account FROM names WHERE low = ?1", [&low], |r| r.get(0)).map_err(oops)?;
        let added = if owner == account { deal.execute("INSERT OR IGNORE INTO characters (account, low, data) VALUES (?1, ?2, ?3)", params![account, low, saves::write(&fresh(name))]).map_err(oops)? } else { 0 };
        if added == 0 { return Err("Someone already goes by that name".into()) }
        deal.commit().map_err(oops)
    }

    /// Hands stay with the account only while there is somebody they belong to.
    pub fn may_forget(&self, account: i64, class: ClassId) -> Said<()> {
        let (people, hands) = kinds(&self.db(), account).map_err(oops)?;
        if !class.get().hand && people <= 1 && hands > 0 { return Err("Your hands would be nobody's. Make another person first, or let the hands go".into()) }
        Ok(())
    }

    pub fn forget(&self, account: i64, row: i64) -> Said<()> {
        let gone = self.db().execute("DELETE FROM characters WHERE account = ?1 AND id = ?2", params![account, row]).map_err(oops)?;
        if gone == 1 { Ok(()) } else { Err("Nobody of yours has that name".into()) }
    }

    fn many(&self, sql: &str, with: impl rusqlite::Params) -> Said<Vec<Kept>> {
        let rows: Vec<(i64, i64, String, Option<String>)> = {
            let db = self.db();
            let mut find = db.prepare_cached(sql).map_err(oops)?;
            find.query_map(with, |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?))).map_err(oops)?.collect::<Result<_, _>>().map_err(oops)?
        };
        Ok(rows.into_iter().filter_map(|(row, account, data, log)| {
            let (person, notes) = saves::person(&data).map_err(|e| eprintln!("ledger: row {row}: {e}")).ok()?;
            let log = log.map(|l| saves::log(&l).unwrap_or_else(|| { eprintln!("ledger: {}: what it did before cannot be read", person.name); Log::default() })).unwrap_or_default();
            Some(Kept { row, account, person, log, notes })
        }).collect())
    }
    pub fn character(&self, account: i64, name: &str) -> Said<Kept> {
        let kept = self.many("SELECT id, account, data, log FROM characters WHERE low = ?1 AND account = ?2", params![clean(name).to_lowercase(), account])?.pop().ok_or("Nobody of yours has that name")?;
        for n in &kept.notes { eprintln!("ledger: {}: {n}", kept.person.name) }
        Ok(kept)
    }

    /// The name under which others know the hands of an account.
    pub fn first(&self, account: i64) -> Said<Option<String>> { Ok(self.all(account)?.into_iter().find(|k| !k.person.class.get().hand).map(|k| k.person.name)) }

    pub fn by_key(&self, key: &str) -> Said<Option<i64>> { self.db().query_row("SELECT id FROM accounts WHERE key = ?1", [digest(key)], |r| r.get(0)).optional().map_err(oops) }

    /// A new key for the agent of an account. The previous one stops working.
    pub fn new_key(&self, account: i64) -> Said<String> {
        let key = format!("ermo_{}", secret());
        self.db().execute("UPDATE accounts SET key = ?1 WHERE id = ?2", params![digest(&key), account]).map_err(oops)?;
        Ok(key)
    }

    /// Characters and the world go into the same transaction, so that a sale is never kept by half.
    pub fn save(&self, people: &[Page], world: Option<&str>) -> bool {
        let mut db = self.db();
        let saved = db.transaction().and_then(|deal| {
            {
                let mut put = deal.prepare_cached("UPDATE characters SET data = ?1, log = ?2 WHERE id = ?3")?;
                for p in people { put.execute(params![p.person, p.log, p.row])?; }
            }
            if let Some(w) = world { deal.execute("INSERT OR REPLACE INTO world (one, data) VALUES (1, ?1)", [w])?; }
            deal.commit()
        });
        saved.map_err(oops).is_ok()
    }

    pub fn world(&self) -> Said<Option<Value>> {
        let data: Option<String> = self.db().query_row("SELECT data FROM world", [], |r| r.get(0)).optional().map_err(oops)?;
        data.map(|d| serde_json::from_str(&d).map_err(|e| format!("the saved world makes no sense: {e}"))).transpose()
    }

    /// Keeps a world that cannot be read, for somebody to look at.
    pub fn set_aside(&self) -> Said<()> { self.db().execute("INSERT INTO aside (data) SELECT data FROM world", []).map(|_| ()).map_err(oops) }
}

/// People and hands of an account.
fn kinds(db: &Connection, account: i64) -> rusqlite::Result<(usize, usize)> {
    let mut find = db.prepare_cached("SELECT json_extract(data, '$.class') FROM characters WHERE account = ?1")?;
    let hands: Vec<bool> = find.query_map([account], |r| r.get::<_, String>(0))?.map(|c| c.map(|c| ClassId::find(&c).is_some_and(|c| c.get().hand))).collect::<Result<_, _>>()?;
    let n = hands.iter().filter(|h| **h).count();
    Ok((hands.len() - n, n))
}

#[cfg(test)]
mod tests {
    use super::*;
    use rules::content;
    use rules::numbers::HANDS;
    use world::Shift;

    const HERE: &str = "";
    fn ledger() -> Ledger { Ledger::open(":memory:").unwrap() }
    fn fresh(name: String) -> Character { Character::new(name, ClassId(0), 0, saves::first_map(), [1.0, 1.0]) }
    fn make(l: &Ledger, account: i64, name: &str) -> Said<Kept> { l.make(account, name, ClassId(0), 0, fresh)?; l.character(account, name) }

    #[test]
    fn accounts_open_only_with_their_password() {
        let l = ledger();
        assert!(l.sign_up("wi", "long enough").is_err());
        assert!(l.sign_up("Tansy", "short").is_err());
        let (id, name) = l.sign_up(" Tansy ", "a long night").unwrap();
        assert_eq!(name, "Tansy");
        assert!(l.sign_up("tansy", "another password").is_err());
        assert_eq!(l.sign_in("TANSY", "a long night", HERE).unwrap().0, id);
        for _ in 0..TRIES { assert_eq!(l.sign_in("tansy", "a short night", HERE).unwrap_err(), "Wrong name or password") }
        assert!(l.sign_in("tansy", "a long night", HERE).unwrap_err().starts_with("Too many"));
        assert!(l.sign_in("tansy", "a long night", "10.0.0.9").is_ok(), "a stranger locks only the place they come from");
        let file: String = l.db().query_row("SELECT password FROM accounts", [], |r| r.get(0)).unwrap();
        assert!(file.starts_with("$argon2id$") && !file.contains("long night"));
    }

    #[test]
    fn sessions_and_keys_are_kept_only_as_digests() {
        let l = ledger();
        let (id, _) = l.sign_up("Tansy", "a long night").unwrap();
        let token = l.open_session(id).unwrap();
        assert_eq!(l.resume(&token).unwrap().unwrap().0, id);
        assert!(l.resume(&digest(&token)).unwrap().is_none());
        l.close_session(&token);
        assert!(l.resume(&token).unwrap().is_none());

        let (old, new) = (l.new_key(id).unwrap(), l.new_key(id).unwrap());
        assert_eq!((l.by_key(&old).unwrap(), l.by_key(&new).unwrap()), (None, Some(id)));
    }

    #[test]
    fn characters_and_their_names_belong_to_one_account() {
        let l = ledger();
        let (a, b) = (l.sign_up("Tansy", "a long night").unwrap().0, l.sign_up("Juno", "a long night").unwrap().0);
        let dov = make(&l, a, "Sorrel").unwrap();
        assert!(make(&l, b, "DOV").is_err(), "names are unique");
        assert!(l.make(a, "Ana", ClassId(999), 0, fresh).is_err() && l.make(a, "Ana", ClassId(0), 200, fresh).is_err());
        assert!(l.character(b, "Sorrel").is_err() && l.forget(b, dov.row).is_err());
        for n in ["Ana", "Bracken"] { make(&l, a, n).unwrap(); }
        let known = &content().npcs[0].name;
        assert!(make(&l, b, known).is_err() && make(&l, b, known.split(' ').next().unwrap()).is_err(), "nobody passes for somebody of the valley");
        assert!(make(&l, a, "Cy").is_err());

        let mut grown = dov.person.clone();
        grown.cells = 77;
        let page = || Page { row: dov.row, person: saves::text(&grown), log: None };
        assert!(l.save(&[page()], Some("{}")));
        assert_eq!(l.character(a, "sorrel").unwrap().person, grown);
        l.forget(a, dov.row).unwrap();
        l.save(&[page()], None);
        assert_eq!(l.all(a).unwrap().len(), 2, "a late save does not bring anyone back");
        assert!(make(&l, b, "Sorrel").is_err(), "what Sorrel left at the stalls is not for others");
        assert_ne!(make(&l, a, "Sorrel").unwrap().row, dov.row);
    }

    #[test]
    fn an_account_cannot_take_every_name() {
        let l = ledger();
        let (a, b) = (l.sign_up("Tansy", "a long night").unwrap().0, l.sign_up("Juno", "a long night").unwrap().0);
        for i in 0..NAMES { let k = make(&l, a, &format!("Reed {i}")).unwrap(); l.forget(a, k.row).unwrap(); }
        assert!(make(&l, a, "Bracken").unwrap_err().contains("used 60 names"));
        assert!(make(&l, a, "Reed 7").is_ok() && make(&l, b, "Bracken").is_ok());
    }

    /// A file as a process leaves it that is killed while it writes: the log ends anywhere.
    #[test]
    fn a_log_that_ends_in_the_middle_leaves_one_whole_save() {
        let home = std::env::temp_dir().join(format!("ermo-torn-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&home);
        std::fs::create_dir_all(&home).unwrap();
        let at = |name: &str| home.join(name).display().to_string();
        let l = Ledger::open(&at("a.sqlite")).unwrap();
        let account = l.sign_up("Tansy", "a long night").unwrap().0;
        let mut all: Vec<Kept> = ["Sorrel", "Bracken", "Reed"].iter().map(|n| make(&l, account, n).unwrap()).collect();
        l.db().execute_batch("PRAGMA wal_checkpoint(TRUNCATE); PRAGMA wal_autocheckpoint = 0;").unwrap();
        let world = |n: u32| format!("{{\"n\":{n},\"more\":\"{}\"}}", "x".repeat(9000));
        let save = |all: &mut Vec<Kept>, n: u32| { for k in all.iter_mut() { k.person.cells = n } assert!(l.save(&all.iter().map(|k| Page { row: k.row, person: saves::text(&k.person), log: None }).collect::<Vec<_>>(), Some(&world(n)))) };
        for n in 1..=6 { save(&mut all, n) }
        let (file, log) = (std::fs::read(at("a.sqlite")).unwrap(), std::fs::read(at("a.sqlite-wal")).unwrap());
        assert!(log.len() > 50_000);
        let mut seen = std::collections::BTreeSet::new();
        for cut in (0..=log.len()).step_by(1531).chain([log.len()]) {
            std::fs::write(at("b.sqlite"), &file).unwrap();
            std::fs::write(at("b.sqlite-wal"), &log[..cut]).unwrap();
            let _ = std::fs::remove_file(at("b.sqlite-shm"));
            let b = Ledger::open(&at("b.sqlite")).unwrap();
            let sound: String = b.db().query_row("PRAGMA integrity_check", [], |r| r.get(0)).unwrap();
            let n = b.world().unwrap().map_or(0, |w| w["n"].as_u64().unwrap() as u32);
            let cells: Vec<u32> = b.all(account).unwrap().iter().map(|k| k.person.cells).collect();
            assert!(sound == "ok" && cells.iter().all(|c| *c == if n == 0 { cells[0] } else { n }), "{cut}: {sound}, world {n}, people {cells:?}");
            seen.insert(n);
        }
        assert_eq!(seen.len(), 7, "every save was the last one once");
        let _ = std::fs::remove_dir_all(&home);
    }
    #[test]
    fn hands_belong_to_the_first_person() {
        let l = ledger();
        let a = l.sign_up("Tansy", "a long night").unwrap().0;
        let porter = ClassId::all().find(|c| c.get().hand).unwrap();
        let build = |name: &str| l.make(a, name, porter, 0, |n| Character::new(n, porter, 0, saves::first_map(), [1.0, 1.0]));
        assert!(build("Marrow").unwrap_err().starts_with("A hand belongs to somebody"));
        make(&l, a, "Sorrel").unwrap();
        for i in 0..HANDS { build(&format!("Marrow {i}")).unwrap(); }
        assert!(build("Marrow last").is_err());
        make(&l, a, "Ana").unwrap();
        assert_eq!((l.first(a).unwrap().as_deref(), l.all(a).unwrap().len()), (Some("Sorrel"), HANDS + 2));
        assert!(l.may_forget(a, ClassId(0)).is_ok());
        l.forget(a, l.character(a, "Sorrel").unwrap().row).unwrap();
        assert_eq!(l.first(a).unwrap().as_deref(), Some("Ana"));
        assert!(l.may_forget(a, ClassId(0)).is_err() && l.may_forget(a, porter).is_ok());
    }

    #[test]
    fn what_the_town_bought_today_outlives_the_server() {
        use econ::market::{Stalls, TOWN_ALIKE};
        use rules::content::{ItemId, MapId};
        use rules::person::Stack;
        use rules::wire::Place;
        use serde_json::json;
        use world::{Saved, World};
        rules::content();
        let noon = 20_000 * 86_400 + 43_200;
        let (l, hold, gear) = (ledger(), MapId::of("halfway"), ItemId::of("road_baton"));
        let map = |id: &str| rules::Map::read(&json!({ "id": id, "w": 40, "h": 40, "ground": { "materials": ["asphalt"], "cells": "A".repeat(2132) + "AA==" }, "props": [], "npcs": [["petra", 11.0, 10.0, 0], ["odile", 14.0, 10.0, 0], ["teo", 17.0, 10.0, 0]], "start": [10.0, 10.0], "portals": [],
            "sky": { "ambient": "#223", "key": "#445", "fog": "#111", "haze": 0.2, "grade": ["#000", "#888", "#fff"] } }).to_string()).unwrap();
        let hour = |saved: Saved, from: u64| { let mut w = World::new(vec![map("halfway")], Some(saved), 7, from); for t in 0..61 * u64::from(rules::TICKS) { w.step(from + t / u64::from(rules::TICKS)) } w.save() };
        let mine = |s: &Saved, now: u64| { let (left, _, got) = s.stalls[0].1.mine("Juno", now); (left.len(), got.cells) };

        let mut c = fresh("Juno".into());
        let mut stalls = Stalls::default();
        for _ in 0..=TOWN_ALIKE {
            c.bag[0] = Some(Stack { maker: Some("Juno".into()), ..Stack::new(gear, 1) });
            stalls.offer_of(Some(1), &mut c, Place::Bag(0), 1, 5, noon - 7200).unwrap();
        }
        let first = hour(Saved { stalls: vec![(hold, stalls)], ..Default::default() }, noon);
        let (left, cells) = mine(&first, noon);
        assert!(left == 1 && cells > 0, "{left} left, {cells} cells");

        assert!(l.save(&[], Some(&serde_json::to_string(&first).unwrap())));
        let (again, notes) = saves::world::<Saved>(l.world().unwrap().unwrap()).unwrap();
        assert!(notes.is_empty() && again.town == first.town);
        let later = hour(again, noon + 3600);
        assert_eq!(mine(&later, noon + 3600), (left, cells), "the limit of today holds after a restart");
        let next = hour(later, noon + 86_400);
        assert!(mine(&next, noon + 86_400).0 == 0, "and tomorrow the town buys again");
    }

    #[test]
    fn what_a_hand_did_and_does_outlives_the_server() {
        let l = ledger();
        let a = l.sign_up("Tansy", "a long night").unwrap().0;
        let k = make(&l, a, "Sorrel").unwrap();
        assert_eq!((k.log.clone(), l.at_work().unwrap().len()), (Log::default(), 0));
        let mut log = Log { shift: Some(Shift::new(world::Plan { orders: vec![world::Order::Charge], rounds: None, hours: None }).unwrap()), did: "Waits".into(), ..Default::default() };
        log.tally.gained.insert(rules::content::ItemId(3), 12);
        let put = |log: String| l.save(&[Page { row: k.row, person: saves::text(&k.person), log: Some(log) }], None);
        put(saves::text(&log));
        assert_eq!(l.at_work().unwrap()[0].log, log);
        put(saves::text(&log).replace(&rules::content::ItemId(3).get().id, "moonstone"));
        let kept = l.character(a, "Sorrel").unwrap().log;
        assert!(kept.tally.gained.is_empty() && kept.shift == log.shift, "only what is gone goes");
        put("[]".into());
        assert_eq!(l.character(a, "Sorrel").unwrap().log, Log::default());
    }
}

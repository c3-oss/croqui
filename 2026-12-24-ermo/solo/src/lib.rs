//! The whole game for one person, without a server: the front door, the world and what is kept of both.
//!
//! `tell` takes the messages that a server hears over its socket, and `take` gives those that it would send. The world stands
//! still between two calls of `step`. Trade catches up with the time that passed meanwhile.

use rules::content::MapId;
use rules::numbers::PEOPLE;
use rules::wire::{Down, Person, Tone, Up, VERSION};
use rules::{Character, Map};
use serde_json::{Value, json};
use std::sync::atomic::{AtomicBool, Ordering::SeqCst};
use world::account::{card, clean, newcomer, room, sane};
use world::{Hand, Key, Lying, Other, Saved, World, saves};

/// Goes up when an older page can no longer read what `save` gives.
const FORM: u64 = 1;
/// Seconds without a step after which trade catches up.
const PAUSE: u64 = 60;
/// The town buys only from those who have an account.
const ACCOUNT: i64 = 1;

/// The last second that is a date. It leaves room to count on from it.
const LATEST: u64 = 253_402_300_799;

/// Somebody of this game, what they have to be told when they enter, and what lies on the ground for them.
struct Kept { person: Character, notes: Vec<String>, lies: Vec<Lying> }

/// A save that was read. Of `aside` nothing can be read today: it stays in the save as it is.
struct Book { when: u64, people: Vec<Kept>, world: Value, aside: Vec<Value> }

/// Up to three people and no hands.
pub struct Solo {
    world: World,
    people: Vec<Kept>,
    aside: Vec<Value>,
    /// Who plays, by their place among the people.
    here: Option<(usize, Key)>,
    start: (MapId, [f32; 2]),
    now: u64,
    out: Vec<Down>,
    last: String,
    /// Set while the simulation runs. A fault in a page ends the program without unwinding, so it stays set after one. Atomic,
    /// because the compiler may leave out a plain write that only a fault could show.
    inside: AtomicBool,
}

fn read(saved: &str) -> Result<Book, String> {
    const DAMAGED: &str = "This is not a saved game, or it is damaged";
    let mut v: Value = serde_json::from_str(saved).map_err(|_| DAMAGED)?;
    let form = v["ermo"].as_u64().ok_or(DAMAGED)?;
    if form > FORM { return Err("This game was saved by a newer version. Load the page again".into()) }
    let mut list = |name: &str| v[name].as_array_mut().map(std::mem::take).ok_or(DAMAGED);
    let (mut book, rows) = (Book { when: 0, people: vec![], world: Value::Null, aside: vec![] }, list("people")?.into_iter().chain(list("aside").unwrap_or_default()));
    for row in rows {
        match saves::somebody(row["person"].clone()) {
            Ok((person, new)) => {
                let list = |name: &str| row[name].as_array().cloned().unwrap_or_default();
                let mut notes: Vec<String> = list("notes").iter().filter_map(|n| Some(n.as_str()?.to_string())).chain(new).collect();
                let (all, lies) = (list("lies").len(), list("lies").into_iter().filter_map(saves::lying).collect::<Vec<_>>());
                if lies.len() < all { notes.push("Some of what you dropped is no longer made. It is gone".into()) }
                book.people.push(Kept { person, notes, lies })
            }
            Err(_) => book.aside.push(row),
        }
    }
    name(&mut book.people);
    (book.when, book.world) = (v["when"].as_u64().unwrap_or(0), v["world"].take());
    Ok(book)
}
/// Gives everybody a name that the rules allow and nobody else has.
fn name(people: &mut [Kept]) {
    let mut taken: Vec<String> = vec![];
    for k in people {
        let mut wish = clean(&k.person.name);
        if wish.chars().count() < 2 { wish = clean(&k.person.class.get().name) }
        let mut fits = wish.clone();
        for n in 2.. {
            if !taken.contains(&fits.to_lowercase()) { break }
            let end = format!(" {n}");
            fits = clean(&(wish.chars().take(16 - end.len()).collect::<String>() + &end));
        }
        taken.push(fits.to_lowercase());
        if fits != k.person.name { k.notes.push(format!("The name in the save could not stay. You go by {fits} now")); k.person.name = fits }
    }
}

fn cards(people: &[Kept]) -> Vec<Person> { people.iter().map(|k| card(&k.person, false, String::new())).collect() }

impl Solo {
    /// `maps` are the ten maps in any order. `saved` is what `save` gave. `now` is in Unix seconds.
    pub fn new(mut maps: Vec<Map>, saved: Option<&str>, seed: u64, now: u64) -> Result<Solo, String> {
        let now = now.min(LATEST);
        if let Some(m) = MapId::all().find(|id| maps.iter().all(|m| m.id != *id)) { return Err(format!("The map of {} is missing", m.get().name)) }
        maps.sort_by_key(|m| m.id);
        let first = saves::first_map();
        let start = maps.iter().find(|m| m.id == first).map(|m| (first, m.start)).ok_or("There is no map to begin on")?;
        let Book { when, mut people, world, mut aside } = saved.map_or(Ok(Book { when: now, people: vec![], world: Value::Null, aside: vec![] }), read)?;
        let kept = if world.is_null() { None } else {
            let (read, lost) = match saves::world::<Saved>(world.clone()) {
                Ok((s, gone)) => (Some(s), (!gone.is_empty()).then_some("Some things are no longer made. The stalls and the exchanges do without them")),
                Err(_) => { aside.push(json!({ "world": world })); (None, Some("What lay at the stalls and the exchanges could not be read. They start over")) }
            };
            if let Some(text) = lost { for k in &mut people { k.notes.push(text.into()) } }
            read
        };
        let mut world = World::new(maps, kept, seed, now);
        if when < now { world.away(when, now) }
        let mut solo = Solo { world, people, aside, here: None, start, now, out: vec![], last: String::new(), inside: AtomicBool::new(false) };
        solo.last = match saved { Some(s) => s.to_string(), None => solo.save() };
        Ok(solo)
    }

    /// The people of a save, as `Open` lists them, without maps and world, and how many more of them cannot be read. Those
    /// stay in the save.
    pub fn people(saved: &str) -> Result<(Vec<Person>, usize), String> { let book = read(saved)?; Ok((cards(&book.people), book.aside.iter().filter(|a| a["world"].is_null()).count())) }

    /// Runs a piece of the simulation. After a fault in it nothing of the world is kept any more.
    fn safe<R>(&mut self, job: impl FnOnce(&mut World) -> R) -> R {
        self.inside.store(true, SeqCst);
        let r = job(&mut self.world);
        self.inside.store(false, SeqCst);
        r
    }
    fn broken(&self) -> bool { self.inside.load(SeqCst) }

    /// The same messages as over the socket, front door included.
    pub fn tell(&mut self, up: Up) {
        if self.broken() { return }
        self.hear();
        if !matches!(up, Up::Hello { .. } | Up::Register { .. } | Up::Login { .. } | Up::Logout | Up::Make { .. } | Up::Forget { .. } | Up::Enter { .. } | Up::Leave | Up::Rest { .. } | Up::AgentKey | Up::Pass { .. }) {
            if let (Some((_, key)), Some(up)) = (self.here, sane(up)) { self.safe(|w| w.tell(key, up)) }
            return
        }
        if let Err(why) = self.desk(up) { self.out.push(Down::Refused { why }) }
    }

    fn desk(&mut self, up: Up) -> Result<(), String> {
        const HANDS: &str = "Hands need a server, and this game runs without one";
        match up {
            Up::Hello { .. } => { self.go(); self.out.push(Down::Welcome { version: VERSION, mark: rules::content().mark, online: 0 }); self.list() }
            Up::Register { .. } | Up::Login { .. } | Up::Logout => return Err("There are no accounts here. This game needs none".into()),
            Up::AgentKey | Up::Rest { .. } => return Err(HANDS.into()),
            Up::Make { name, class, body } => {
                let name = newcomer(&name, class, body)?;
                if class.get().hand { return Err(HANDS.into()) }
                room(class, self.people.len(), 0).map_err(|_| format!("There is room for {PEOPLE} people"))?;
                if self.find(&name).is_ok() { return Err("Someone already goes by that name".into()) }
                self.people.push(Kept { person: Character::new(name, class, body, self.start.0, self.start.1), notes: vec![], lies: vec![] });
                self.list();
            }
            Up::Forget { name } => {
                let i = self.find(&name)?;
                self.go();
                let gone = self.people.remove(i).person.name;
                self.safe(|w| w.forget(&gone));
                self.list();
            }
            Up::Enter { name } => {
                let i = self.find(&name)?;
                self.go();
                let (person, lies) = (self.people[i].person.clone(), std::mem::take(&mut self.people[i].lies));
                let key = self.safe(|w| { let key = w.enter(person, Hand::Person); w.account(key, ACCOUNT); w.lay_out(key, lies); key });
                self.here = Some((i, key));
            }
            Up::Leave => { self.go(); self.list() }
            Up::Pass { to, at, count } => {
                let (mine, key) = self.here.ok_or("Enter the world first")?;
                let done = self.find(&to).and_then(|i| {
                    if i == mine { return self.safe(|w| w.pass(key, at, count, Other::Here(key))) }
                    let mut taker = self.people[i].person.clone();
                    self.safe(|w| w.pass(key, at, count, Other::Away(&mut taker)))?;
                    self.people[i].person = taker;
                    Ok(())
                });
                if let Err(text) = done { self.out.push(Down::Note { text, kind: Tone::Bad }) }
            }
            _ => {}
        }
        Ok(())
    }

    fn find(&self, name: &str) -> Result<usize, String> { let low = clean(name).to_lowercase(); self.people.iter().position(|k| k.person.name.to_lowercase() == low).ok_or("Nobody of yours has that name".into()) }
    fn list(&mut self) { self.out.push(Down::Open { account: String::new(), token: String::new(), people: cards(&self.people) }) }

    /// Whoever plays goes back to the others.
    fn go(&mut self) {
        let Some((i, key)) = self.here.take() else { return };
        let (lies, person) = self.safe(|w| (w.lift(key), w.leave(key)));
        self.people[i].lies = lies;
        if let Some(person) = person { self.people[i].person = person }
    }

    /// Moves what the world says to what the client hears.
    fn hear(&mut self) {
        let said = self.safe(World::take);
        let Some((i, key)) = self.here else { return };
        for (_, down) in said.into_iter().filter(|s| s.0 == key) {
            let shown = matches!(down, Down::Frame(_));
            self.out.push(down);
            if shown { self.out.extend(self.people[i].notes.drain(..).map(|text| Down::Note { text, kind: Tone::World })) }
        }
    }

    /// One twentieth of a second. `now` may jump: trade catches up.
    pub fn step(&mut self, now: u64) {
        if self.broken() { return }
        let now = now.min(LATEST);
        let was = std::mem::replace(&mut self.now, now);
        self.safe(|w| { if now > was + PAUSE { w.away(was, now) } w.step(now) });
        self.hear();
    }

    /// What the client has to hear since the last call, in order.
    pub fn take(&mut self) -> Vec<Down> { if !self.broken() { self.hear() } std::mem::take(&mut self.out) }

    /// Everybody and the world at this instant, as text. After a fault of the world it is the last good one again.
    pub fn save(&mut self) -> String {
        if self.broken() { return self.last.clone() }
        let here = self.here;
        let (person, world) = self.safe(|w| (here.and_then(|(_, key)| Some((w.character(key).cloned()?, w.lying(key)))), w.save()));
        if let (Some((i, _)), Some((person, lies))) = (here, person) { (self.people[i].person, self.people[i].lies) = (person, lies) }
        let people: Vec<Value> = self.people.iter().map(|k| json!({ "person": saves::value(&k.person), "notes": k.notes, "lies": saves::value(&k.lies) })).collect();
        self.last = json!({ "ermo": FORM, "when": self.now, "people": people, "aside": self.aside, "world": saves::value(&world) }).to_string();
        self.last.clone()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_world_that_failed_is_never_saved() {
        let maps: Vec<Map> = MapId::all().map(|m| Map::read(&std::fs::read_to_string(format!("{}/../maps/out/{}.json", env!("CARGO_MANIFEST_DIR"), m.get().id)).unwrap()).unwrap()).collect();
        let mut s = Solo::new(maps.clone(), None, 7, 1000).unwrap();
        s.tell(Up::Make { name: "Sorrel".into(), class: rules::content::ClassId(0), body: 0 });
        s.tell(Up::Enter { name: "Sorrel".into() });
        s.step(1000);
        let good = s.save();
        let key = s.here.unwrap().1;
        let half = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| s.safe(|w| { w.leave(key); panic!("in the middle of a step") })));
        assert!(half.is_err() && s.broken());
        s.take();
        s.tell(Up::Leave);
        s.step(1001);
        assert!(s.take().is_empty() && s.save() == good, "nothing happens any more, and the last good save stays");
        assert_eq!(Solo::new(maps, Some(&good), 7, 1001).unwrap().people[0].person.name, "Sorrel");
    }
}

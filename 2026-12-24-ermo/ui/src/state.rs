//! What the interface reads and what it asks for.
//!
//! The client keeps one [`View`], gives every message of the server to [`View::hear`], refreshes
//! `things`, `at`, `face`, `over` and `cast` for every picture, and hands it to `Interface::show`.

use rules::content::{DamageKind, Desk, Effect, ItemId, ItemKind, MapId, NoteId, NpcId, QuestId, SkillId, StationId, TradeId, Use};
use rules::person::Stack;
use rules::wire::{Channel, Down, Eid, Intake, Intro, Mate, News, Now, Offer, Person, Rate, Seen, Tone, Up};
use rules::{Character, Map, numbers};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap};
use std::sync::Arc;

/// What the interface asks the client to do.
#[derive(Clone, Debug, PartialEq)]
pub enum Wish {
    /// A message for the server.
    Tell(Up),
    /// The same as pressing the key of this action.
    Press(Action),
    /// Walks to someone or something and touches it.
    Reach(Eid),
    /// Walks to a place of this map, in meters.
    Walk([f32; 2]),
    /// The settings changed: use them and keep them.
    Settings(Box<Settings>),
    /// One of [`SOUNDS`].
    Sound(&'static str),
    /// Comes when the shape changes.
    Cursor(Cursor),
    /// A file under `art/`, such as `icons/raw.webp`. Answer with `Interface::give`.
    Fetch(String),
    Copy(String),
    Open(String),
    /// Shows who made what the game is made of.
    Credits,
    /// Forgets the token of the session, and then leaves.
    Forget,
    /// Plays in this program without a server, or goes back to the server.
    Alone(bool),
    /// Something about the game that is kept in this browser.
    Keep(Keep),
    Quit,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Keep {
    /// Gives the player the game as a file.
    Save,
    /// Asks the player for a file.
    Open,
    /// The answer to the question about [`Alone::brought`].
    Take(bool),
    /// Takes the game over from the other page.
    Claim,
    /// Begins without the game that cannot be read.
    Anew,
    /// Tries a game once more that stopped the page.
    Again,
    /// Asks for the game from before the one that is here.
    Before,
}

/// Sounds of the interface, under `ui/`.
pub const SOUNDS: [&str; 25] = [
    "hover", "press", "refuse", "open", "close", "tab", "type", "lift", "place", "split", "wear", "equip_metal", "coin", "buy", "sell", "craft", "crafted", "learn", "level", "quest", "quest_done", "invite", "page", "power_off", "power_on",
];

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Cursor { #[default] Arrow, Hand, Text, Grab, Attack, Talk, Take, Work, Enter, Raise, Refuse }

/// Where the player is.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Stage {
    /// The door: name and password.
    #[default]
    Title,
    /// The account is open and shows its characters.
    People,
    /// A map is being read.
    Loading,
    Play,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub enum Link { #[default] Dialing, On, /** Why, in one line. */ Lost(String) }

/// A game without a server. It runs in this program and is kept in this browser.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Alone {
    /// Whether this page also leads to a server.
    pub back: bool,
    /// The browser keeps nothing.
    pub loose: bool,
    /// The world is not here yet, and somebody waits for it.
    pub waits: bool,
    pub door: Door,
    /// A file that would take the place of this game, or the game from before.
    pub brought: Option<Brought>,
    /// The other page was asked for the game and has the only copy.
    pub held: bool,
    /// A game from before this one is there.
    pub before: bool,
    /// What is here is put away when something takes its place, and not lost.
    pub stays: bool,
    /// How many people of the save cannot be read.
    pub unread: usize,
}
#[derive(Clone, Debug, Default, PartialEq)]
pub enum Door { #[default] Open, /** Another page has the game. */ Elsewhere, /** Why the game that is kept cannot be read. */ Unread(String), /** It stopped the page when it was last opened. */ Stopped }
#[derive(Clone, Debug, PartialEq)]
pub struct Brought { /** Of the file. Empty for the game from before. */ pub name: String, pub people: Vec<Person>, pub unread: usize }

/// Everything the interface reads.
#[derive(Clone, Debug, Default)]
pub struct View {
    pub stage: Stage,
    pub link: Link,
    pub settings: Settings,
    /// Whether the client holds the token of an earlier session, and is trying it.
    pub remembered: bool,
    /// Whether the program can close its own window.
    pub can_quit: bool,
    /// Whether it can be played here without the server.
    pub can_alone: bool,
    /// Set while it is.
    pub alone: Option<Alone>,
    pub account: Option<String>,
    pub people: Vec<Person>,
    pub online: u32,
    /// The last refusal and when it came.
    pub refused: Option<Dated<String>>,
    pub agent: Option<AgentKey>,
    pub loading: Loading,
    /// Seconds since 1970, for jobs that come back after some hours.
    pub unix: u64,
    /// Pictures a second and milliseconds to the server and back.
    pub pace: (f32, f32),

    pub me: Option<Box<Character>>,
    pub id: Eid,
    /// Where the character is drawn, in meters, and where it looks, in radians from `+x` towards `+y`.
    pub at: [f32; 2],
    pub face: f32,
    pub now: Now,
    /// When `now` came.
    pub now_at: f64,
    /// When something last hurt one.
    pub hurt: Option<f64>,
    /// Where one went down last, and since when what was dropped lies there.
    pub fell: Option<(MapId, [f32; 2], Option<f64>)>,
    /// Until when medicine, cells and food rest, see [`remedy`].
    pub rests: [f64; 3],
    pub cast: Option<Cast>,
    /// Everyone and everything around, the character included.
    pub things: Vec<Thing>,
    /// Who or what is under the pointer in the world.
    pub over: Option<Eid>,
    /// Who is being fought. The plate at the top shows them, or whoever is under the pointer.
    pub target: Option<Eid>,
    /// What the key for the nearest thing would take now. The line of keys names it.
    pub near: Option<Eid>,

    pub map: Option<Arc<Map>>,
    /// The last word on the hour of the game, in seconds since midnight.
    pub clock: Dated<f32>,
    /// The silence of 04:10 and what was heard in it.
    pub eleven: Option<Dated<Option<String>>>,

    pub said: Vec<Dated<Said>>,
    pub log: Vec<Dated<Line>>,
    pub bubbles: Vec<Dated<Bubble>>,
    pub floats: Vec<Dated<Float>>,
    /// Large words in the upper middle: a level, a finished quest.
    pub banners: Vec<Dated<Banner>>,

    /// Goes up when the server opens a talk, a desk or a station.
    pub opened: u32,
    pub open: Option<Open>,
    pub work: Option<Dated<Work>>,
    pub rates: Vec<Rate>,
    /// Whose exchange `rates` are from.
    pub rates_of: Option<MapId>,
    /// The prices of every exchange as one last saw them, the latest first.
    pub seen_rates: Vec<(MapId, Vec<Rate>)>,
    /// Prices seen since the program started: when, and what one unit cost.
    pub prices: HashMap<ItemId, Vec<(f64, u32)>>,
    pub offers: Offers,
    pub mine: Mine,
    pub intake: Option<Intake>,
    pub crew: Vec<Mate>,
    pub invited: Option<Dated<String>>,
    /// Notes that are near.
    pub notes: Vec<Leaf>,
    /// The one that `Action::Use` would open now.
    pub note: Option<NoteId>,
    /// The words of a step of a quest, while `Action::Use` would do it where the character stands.
    pub place: Option<String>,
}

/// Something and when it came, in the seconds of `egui`'s clock.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Dated<T> { pub at: f64, pub what: T }
impl<T> Dated<T> { pub fn age(&self, now: f64) -> f32 { (now - self.at) as f32 } }

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Loading { pub map: Option<MapId>, /** 0 to 1. */ pub done: f32, /** What is being read. */ pub what: String }

#[derive(Clone, Debug, PartialEq)]
pub struct AgentKey { pub key: String, pub address: String }

/// Someone or something in the world, as it stands in this picture.
#[derive(Clone, Debug, PartialEq)]
pub struct Thing {
    pub id: Eid,
    pub what: Intro,
    /// Meters.
    pub at: [f32; 2],
    /// Pixels of the window: just above the head, and between the feet.
    pub head: [f32; 2],
    pub foot: [f32; 2],
    /// 0 to 1.
    pub life: f32,
    /// One bit for each `Effect`.
    pub effects: u32,
    pub fallen: bool,
    /// What it is raising, how far it is, and how many seconds are left.
    pub cast: Option<(SkillId, f32, f32)>,
}
impl Thing {
    pub fn new(seen: &Seen, what: Intro, head: [f32; 2], foot: [f32; 2]) -> Thing {
        let fallen = matches!(seen.doing, rules::wire::Doing::Down | rules::wire::Doing::Dead);
        Thing { id: seen.id, what, at: [seen.x, seen.y], head, foot, life: f32::from(seen.life) / 255.0, effects: seen.effects, fallen, cast: None }
    }
}

/// The bar in the lower middle: a skill that is raised, a node that is worked, someone who is helped up.
#[derive(Clone, Debug, PartialEq)]
pub struct Cast { pub label: String, /** 0 to 1. */ pub done: f32, pub left: f32 }

#[derive(Clone, Debug, PartialEq)]
pub struct Said { pub on: Channel, pub who: String, pub text: String }
#[derive(Clone, Debug, PartialEq)]
pub struct Line { pub text: String, pub tone: Tone, pub counts: bool }
#[derive(Clone, Debug, PartialEq)]
pub struct Bubble { pub who: Eid, pub text: String }
#[derive(Clone, Debug, PartialEq)]
pub struct Banner { pub title: String, pub under: String, pub tone: Tone }
/// A number that rises from someone.
#[derive(Clone, Debug, PartialEq)]
pub struct Float { pub who: Eid, /** When it began to rise. */ pub since: f64, pub amount: i32, pub kind: DamageKind, pub crit: bool, pub stopped: bool, /** Whether it came from this character. */ pub mine: bool }

#[derive(Clone, Debug, PartialEq)]
pub enum Open {
    Talk { npc: NpcId, says: Vec<String>, answers: Vec<String>, more: bool },
    Desk { desk: Desk, npc: Option<NpcId> },
    Station(StationId),
    /// Something that lies about and is read. The client opens it and takes it away, and the server knows nothing of it.
    Note(NoteId),
}
/// The mark over a note that is near.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Leaf { pub note: NoteId, /** Pixels of the window, just above it. */ pub head: [f32; 2], pub read: bool, /** Whether it is under the pointer. */ pub over: bool }
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Work { pub recipe: rules::content::RecipeId, pub left: u16, pub seconds: f32 }
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Offers { pub rows: Vec<Offer>, pub asks: Vec<Offer>, pub page: u16, pub pages: u16 }
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Mine { pub rows: Vec<Offer>, pub asks: Vec<Offer>, pub cells: u32, pub things: Vec<Stack>, /** What the town bought and still buys, in words. */ pub town: String }

impl View {
    /// Whether an action means anything here. Alone there is nobody to go with or to speak to.
    pub fn offers(&self, a: Action) -> bool { self.alone.is_none() || !matches!(a, Action::Crew | Action::Talk) }
    /// Takes in a message of the server. `now` is `egui`'s clock. What it does not touch: `things`, `map`, `loading.done` and the step from `Loading` to `Play`.
    pub fn hear(&mut self, down: &Down, now: f64) {
        let dated = |t| Dated { at: now, what: t };
        match down {
            Down::Welcome { online, .. } => (self.link, self.online) = (Link::On, *online),
            Down::Open { account, people, .. } => {
                (self.account, self.people, self.remembered) = (Some(account.clone()), people.clone(), false);
                self.leave();
                self.stage = Stage::People;
            }
            Down::Closed => { (self.account, self.people, self.remembered, self.agent) = (None, vec![], false, None); self.leave(); self.stage = Stage::Title }
            Down::People { people } => self.people = people.clone(),
            Down::Refused { why } => {
                (self.refused, self.remembered) = (Some(dated(why.clone())), false);
                if self.stage == Stage::Play { self.note(why.clone(), Tone::Bad, now) }
            }
            Down::AgentKey { key, address } => self.agent = Some(AgentKey { key: key.clone(), address: address.clone() }),
            Down::Enter { map, me, at, clock } => {
                (self.id, self.at, self.stage, self.map) = (*me, *at, Stage::Loading, None);
                self.loading = Loading { map: Some(*map), done: 0.0, what: String::new() };
                self.clock = Dated { at: now, what: *clock };
                (self.open, self.work, self.cast, self.over, self.target, self.eleven) = (None, None, None, None, None, None);
                (self.notes, self.note, self.place) = Default::default();
                self.things.clear();
                self.floats.clear();
                self.bubbles.clear();
            }
            Down::Me(c) => { self.count(c, now); self.swallowed(c, now); self.me = Some(c.clone()) }
            Down::Frame(f) => {
                if f.me.down.is_some() && self.now.down.is_none() { self.fell = self.map.as_ref().map(|m| (m.id, [f.me.x, f.me.y], None)) }
                if self.grave(now).is_some_and(|(m, at)| self.map.as_ref().is_some_and(|x| x.id == m) && rules::dist(at[0], at[1], f.me.x, f.me.y) < 2.0) { self.fell = None }
                (self.now, self.now_at) = (f.me.clone(), now)
            }
            Down::News(all) => for n in all { self.news(n, now) },
            Down::Said { on, who, from, text } => {
                self.said.push(dated_said(now, *on, who, text));
                if self.said.len() > 400 { self.said.drain(..100); }
                if let Some(who) = from { self.bubble(*who, text.clone(), now) }
            }
            Down::Note { text, kind } => {
                if text.ends_with("still out there.") && let Some(f) = &mut self.fell { f.2 = Some(now) }
                self.note(text.clone(), *kind, now)
            }
            Down::Talk { npc, says, answers, more } => self.opens(Open::Talk { npc: *npc, says: says.clone(), answers: answers.clone(), more: *more }),
            Down::Desk { desk, npc } => self.opens(Open::Desk { desk: *desk, npc: *npc }),
            Down::Station { station } => self.opens(Open::Station(*station)),
            Down::Working { recipe, left, seconds } => self.work = (*left > 0).then_some(Dated { at: now, what: Work { recipe: *recipe, left: *left, seconds: *seconds } }),
            Down::Worked { made, recipe, .. } => {
                self.note(format!("Made {}", many(&made.name(), made.count)), Tone::Loot, now);
                if self.work.is_some_and(|w| w.what.recipe == *recipe && w.what.left <= 1) { self.work = None }
            }
            Down::Exchange { rows } => {
                for r in rows {
                    let seen = self.prices.entry(r.item).or_default();
                    if seen.last().is_none_or(|l| now - l.0 > 5.0 || l.1 != r.buy) { seen.push((now, r.buy)) }
                    if seen.len() > 60 { seen.remove(0); }
                }
                self.rates = rows.clone();
                self.rates_of = self.map.as_ref().map(|m| m.id);
                if let Some(hold) = self.rates_of {
                    self.seen_rates.retain(|x| x.0 != hold);
                    self.seen_rates.insert(0, (hold, rows.clone()));
                }
            }
            Down::Offers { rows, asks, page, pages } => self.offers = Offers { rows: rows.clone(), asks: asks.clone(), page: *page, pages: *pages },
            Down::Mine { rows, asks, cells, things, town } => self.mine = Mine { rows: rows.clone(), asks: asks.clone(), cells: *cells, things: things.clone(), town: town.clone() },
            Down::Intake(i) => self.intake = Some(i.clone()),
            Down::Shut => self.open = None,
            Down::Crew { people } => { self.crew = people.clone(); self.invited = None }
            Down::Invited { by } => self.invited = Some(dated(by.clone())),
            Down::Clock { seconds, online } => (self.clock, self.online) = (Dated { at: now, what: *seconds }, *online),
            Down::Eleven { voice } => self.eleven = Some(Dated { at: now, what: voice.clone() }),
        }
    }

    fn news(&mut self, n: &News, now: f64) {
        match n {
            News::Hit { who, by, amount, kind, crit, stopped } => {
                let new = Float { who: *who, since: now, amount: *amount, kind: *kind, crit: *crit, stopped: *stopped, mine: *by == Some(self.id) };
                if *who == self.id && *amount > 0 { self.hurt = Some(now) }
                // One number for each body and sign. What follows at once is added to it, what comes later takes its place.
                // The hits of others are left out where one strikes oneself.
                let same = |f: &Dated<Float>| f.what.who == new.who && now - f.at < 1.15 && (f.what.amount < 0) == (new.amount < 0);
                let old = self.floats.iter().rposition(same);
                let ours = new.mine || new.who == self.id;
                if !ours && self.floats.iter().any(|f| f.what.who == new.who && f.what.mine && now - f.at < 3.0) { return }
                let crit = new.crit && ours;
                match old {
                    Some(_) if new.amount == 0 => {}
                    Some(i) if now - self.floats[i].at < 0.4 && self.floats[i].what.amount != 0 && self.floats[i].what.mine == new.mine => {
                        let f = &mut self.floats[i];
                        if new.amount.abs() > f.what.amount.abs() { f.what.kind = new.kind }
                        f.at = now;
                        f.what.amount += new.amount;
                        f.what.crit |= crit;
                    }
                    _ => { if let Some(i) = old { self.floats.remove(i); } self.floats.push(Dated { at: now, what: Float { crit, ..new } }) }
                }
                if self.floats.len() > 80 { self.floats.drain(..20); }
            }
            News::Line { who, text } => self.bubble(*who, text.clone(), now),
            News::Took { who, item, count, cells } if *who == self.id => {
                // What an errand counts may stand there already.
                if let Some(i) = item && !self.lately(now, |l| l.counts && l.text.starts_with(&i.get().name)) {
                    // The label on the ground knows the whole name.
                    let name = self.things.iter().find_map(|t| match &t.what { Intro::Loot { item: Some(x), name, .. } if x == i && rules::dist(t.at[0], t.at[1], self.at[0], self.at[1]) < 4.0 => Some(name.clone()), _ => None });
                    self.note(many(name.as_ref().unwrap_or(&i.get().name), *count), Tone::Loot, now)
                }
                if *cells > 0 { self.note(crate::look::cells(*cells), Tone::Loot, now) }
            }
            News::Level { who, level } if *who == self.id => {
                self.note(format!("Level {level}: {} attribute points and a skill point to spend", numbers::POINTS), Tone::Good, now);
                self.banner(format!("Level {level}"), format!("{} attribute points, 1 skill point", numbers::POINTS), Tone::Good, now)
            }
            News::TradeXp { trade, amount, level } => {
                let before = self.me.as_ref().map_or(*level, |m| numbers::trade_level(m.trades.get(trade).copied().unwrap_or(0)));
                if *level > before { self.banner(format!("{} {level}", trade.get().name), brings(*trade, before + 1, *level), Tone::Trade, now) }
                self.note(format!("{} +{amount}", trade.get().name), Tone::Trade, now);
            }
            News::Quest { quest, done: true } => { self.note(format!("Journal: {}, done", quest.get().name), Tone::Quest, now); self.banner(quest.get().name.clone(), "Done".into(), Tone::Quest, now);
                // The last of an act closes it. The last act closes with a sheet of its own.
                let (acts, a) = (["prologue", "one", "two", "three", "four"], quest.get().act.as_str());
                let done = |q: QuestId| q == *quest || matches!(self.me.as_ref().and_then(|m| m.quests.get(&q)), Some(rules::person::Progress::Done { .. }));
                if let Some(next) = acts.iter().position(|x| *x == a).and_then(|i| acts.get(i + 1)) && QuestId::all().filter(|q| q.get().act == a).all(done) {
                    self.banner(crate::book::act(a).into(), format!("Done. Next: {}", crate::book::act(next)), Tone::Quest, now)
                }
            }
            News::Quest { quest, done: false } => self.note(format!("Journal: {}", quest.get().name), Tone::Quest, now),
            _ => {}
        }
    }

    /// The map and the place where dropped things lie. They are gone after twenty minutes.
    pub fn grave(&self, now: f64) -> Option<(MapId, [f32; 2])> { self.fell.filter(|f| f.2.is_some_and(|t| now - t < 1200.0)).map(|f| (f.0, f.1)) }
    fn lately(&mut self, now: f64, f: impl Fn(&Line) -> bool) -> bool { self.log.iter().rev().take_while(|l| l.age(now) < 1.0).any(|l| f(&l.what)) }
    /// Whoever has one bandage less at once, and no counter before them, has used it.
    fn swallowed(&mut self, new: &Character, now: f64) {
        let Some(old) = self.me.as_ref().filter(|_| self.open.is_none()) else { return };
        for t in old.bag.iter().flatten() {
            let Some((sort, u)) = sort(t.item) else { continue };
            if u.rest > 0.0 && self.rests[sort] <= now && new.holds(t.item) + 1 == old.holds(t.item) { self.rests[sort] = now + f64::from(u.rest) }
        }
    }
    /// Things that an errand asks for tell how many there are now.
    fn count(&mut self, new: &Character, now: f64) {
        let Some(old) = &self.me else { return };
        let more: Vec<(&str, String)> = old.quests.keys().filter_map(|q| match econ::tale::progress(old, *q)? {
            (rules::content::Goal::Hold(i, _), had, of) if of > 1 => { let has = new.holds(*i).min(u32::from(of)) as u16; (has > had).then(|| (i.get().name.as_str(), format!("{}, {has} of {of}", i.get().name))) }
            _ => None,
        }).collect();
        for (name, text) in more {
            // The line of the thing itself becomes this one.
            if let Some(i) = self.log.iter().rposition(|l| l.age(now) < 1.0 && l.what.text.starts_with(name)) { self.log.remove(i); }
            self.log.push(Dated { at: now, what: Line { text, tone: Tone::Quest, counts: true } });
        }
    }
    /// Whether a line tells something. The errands of a quest are the same color, and stand in the corner already.
    pub fn tells(&self, l: &Line) -> bool { l.tone == Tone::Quest && !l.counts && !l.text.starts_with("Journal: ") && !self.me.as_ref().is_some_and(|m| m.quests.keys().any(|q| q.get().steps.iter().any(|s| s.text == l.text))) }
    /// Adds a line to the log.
    pub fn note(&mut self, text: String, tone: Tone, now: f64) {
        // A refusal that is still on the screen is renewed, not repeated.
        if tone == Tone::Bad { self.log.retain(|l| l.what.tone != tone || l.what.text != text || l.age(now) > 8.0) }
        self.log.push(Dated { at: now, what: Line { text, tone, counts: false } }); if self.log.len() > 300 { self.log.drain(..100); }
    }
    /// Large words. A second banner waits until the first was read.
    pub fn banner(&mut self, title: String, under: String, tone: Tone, now: f64) {
        self.banners.retain(|b| b.age(now) < 6.0);
        let at = self.banners.last().map_or(now, |b| now.max(b.at + 2.8));
        self.banners.push(Dated { at, what: Banner { title, under, tone } })
    }
    pub fn bubble(&mut self, who: Eid, text: String, now: f64) { self.bubbles.retain(|b| b.what.who != who && b.age(now) < 12.0); self.bubbles.push(Dated { at: now, what: Bubble { who, text } }) }
    fn opens(&mut self, open: Open) { self.opened += 1; self.open = Some(open) }
    fn leave(&mut self) {
        (self.me, self.map, self.open, self.work, self.cast, self.over, self.target, self.eleven, self.invited, self.intake) = (None, None, None, None, None, None, None, None, None, None);
        (self.things, self.floats, self.bubbles, self.banners, self.crew, self.notes, self.note, self.place) = Default::default();
        (self.mine, self.offers, self.now) = Default::default();
    }

    pub fn thing(&self, id: Eid) -> Option<&Thing> { self.things.iter().find(|t| t.id == id) }
    /// Seconds since midnight in the game, carried on from the last word of the server.
    pub fn hour(&self, now: f64) -> f32 { (self.clock.what + self.clock.age(now) * 86400.0 / numbers::DAY).rem_euclid(86400.0) }
    /// Seconds into the silence of 04:10.
    pub fn silence(&self, now: f64) -> Option<f32> { self.eleven.as_ref().map(|e| e.age(now)).filter(|a| *a < numbers::ELEVEN) }
    /// Seconds until a skill may be used again.
    pub fn rest(&self, skill: SkillId, now: f64) -> f32 { let past = (now - self.now_at) as f32; self.now.rests.iter().find(|r| r.0 == skill).map_or(0.0, |r| (r.1 - past).max(0.0)) }
    /// The quest shown on the screen, and the step that waits.
    pub fn follows(&self) -> Option<(QuestId, u8, u16)> {
        let me = self.me.as_ref()?;
        let on = |q: QuestId| match me.quests.get(&q) { Some(rules::person::Progress::On { step, count }) => Some((q, *step, *count)), _ => None };
        // One that is done or gone gives its place to another.
        let next = || me.quests.keys().copied().filter(|q| on(*q).is_some()).min_by_key(|q| q.get().act == "work");
        me.follows.and_then(|q| on(q).or_else(|| next().and_then(on)))
    }
}
fn dated_said(at: f64, on: Channel, who: &str, text: &str) -> Dated<Said> { Dated { at, what: Said { on, who: who.into(), text: text.into() } } }
/// Medicine, cells and food each rest on their own.
fn sort(i: ItemId) -> Option<(usize, &'static Use)> {
    let u = i.get().effect.as_ref().filter(|_| i.get().kind == ItemKind::Consumable)?;
    Some((if u.gives.iter().any(|g| g.effect == Effect::Fed) { 2 } else if u.life > 0.0 { 0 } else if u.charge > 0.0 { 1 } else { return None }, u))
}
/// What the key for medicine or for a cell takes: its place in the bag, and the seconds until it may be used.
/// The best one that is ready, or else the one that is ready first.
pub fn remedy(me: &Character, rests: &[f64; 3], life: bool, now: f64) -> Option<(usize, f32)> {
    let all = me.bag.iter().enumerate().filter_map(|(i, t)| {
        let (sort, u) = sort(t.as_ref()?.item)?;
        let slow: f32 = u.gives.iter().filter(|g| g.effect == Effect::Regen).map(|g| g.power * g.seconds).sum();
        let worth = if life { (u.life + slow, u.life) } else { (u.charge, 0.0) };
        (worth.0 > 0.0).then(|| (i, (rests[sort] - now).max(0.0) as f32, worth))
    });
    all.min_by(|a, b| a.1.total_cmp(&b.1).then(b.2.0.total_cmp(&a.2.0)).then(b.2.1.total_cmp(&a.2.1))).map(|a| (a.0, a.1))
}
pub fn many(name: &str, count: u16) -> String { if count == 1 { name.to_string() } else { format!("{name} ×{count}") } }

/// What a key does. The interface answers to the ones from `Bag` on by itself. The client answers to the others.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord, Serialize, Deserialize)]
pub enum Action {
    Up, Down, Left, Right,
    /// Strikes without walking.
    Stand,
    Roll,
    /// Names what lies on the ground, while it is held.
    Names,
    Use,
    Drink,
    Cell,
    /// Places 1 to 7 of the bar. The right button is place 0.
    Skill(u8),
    Bag, Skills, Character, Journal, Trades, Crew, Chart,
    /// Lays the map over the world.
    Overlay,
    Talk,
    /// The sheet with every key.
    Help,
    /// The line of keys at the lower edge, on or off.
    Hints,
    Menu,
}
impl Action {
    pub const ALL: [Action; 29] = {
        use Action::*;
        [Up, Down, Left, Right, Stand, Roll, Names, Use, Drink, Cell, Skill(1), Skill(2), Skill(3), Skill(4), Skill(5), Skill(6), Skill(7), Bag, Skills, Character, Journal, Trades, Crew, Chart, Overlay, Talk, Help, Hints, Menu]
    };
    pub fn name(self) -> String {
        use Action::*;
        match self {
            Up => "Walk up", Down => "Walk down", Left => "Walk left", Right => "Walk right", Stand => "Stand and strike", Roll => "Roll", Names => "Show the names of things", Use => "Use the nearest", Drink => "Best medicine", Cell => "Change cell",
            Skill(n) => return format!("Skill {n}"),
            Bag => "Bag", Skills => "Skills", Character => "Character", Journal => "Journal", Trades => "Crafts", Crew => "Crew", Chart => "Map", Overlay => "Map as overlay", Talk => "Say something", Help => "Help", Hints => "Line of keys", Menu => "Close, menu",
        }.into()
    }
}

/// A key, by the name `egui` gives it, or one of the keys that `egui` only knows as modifiers.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Press { Key(egui::Key), Shift, Alt, Control }
impl Press {
    pub fn label(self) -> &'static str {
        use egui::Key;
        match self {
            Press::Shift => "Shift", Press::Alt => "Alt", Press::Control => "Ctrl",
            Press::Key(Key::Escape) => "Esc", Press::Key(Key::ArrowUp) => "↑", Press::Key(Key::ArrowDown) => "↓", Press::Key(Key::ArrowLeft) => "←", Press::Key(Key::ArrowRight) => "→",
            Press::Key(k) => k.name(),
        }
    }
}
impl Serialize for Press { fn serialize<S: serde::Serializer>(&self, s: S) -> Result<S::Ok, S::Error> { s.serialize_str(match self { Press::Key(k) => k.name(), other => other.label() }) } }
impl<'de> Deserialize<'de> for Press {
    fn deserialize<D: serde::Deserializer<'de>>(d: D) -> Result<Press, D::Error> {
        let s = String::deserialize(d)?;
        Ok(match &*s { "Shift" => Press::Shift, "Alt" => Press::Alt, "Ctrl" => Press::Control, _ => Press::Key(egui::Key::from_name(&s).ok_or_else(|| serde::de::Error::custom(format!("no key is called {s}")))?) })
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub enum Names { Nobody, /** People, and creatures that were hurt. */ #[default] Some, Everyone }

/// How much the picture of the world may cost.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub enum Detail { Low, Normal, #[default] High }

/// What the player chose. Keep it as JSON. Unknown and missing fields are fine.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Settings {
    /// 0 to 1.
    pub sound: f32,
    pub music: f32,
    pub ambience: f32,
    /// Size of the interface: 0.8 to 1.5.
    pub scale: f32,
    /// Share of the window's pixels that the world is drawn with: 0.5 to 1.
    pub picture: f32,
    pub detail: Detail,
    pub fullscreen: bool,
    pub names: Names,
    pub numbers: bool,
    /// 0 to 1.
    pub shake: f32,
    /// Lamps do not flicker and nothing flashes.
    pub steady: bool,
    pub minimap: bool,
    /// The line of keys at the lower edge.
    pub hints: bool,
    /// The map laid over the world.
    pub overlay: bool,
    pub keys: BTreeMap<String, Press>,
    /// Where panels were left: name, and the corner in points.
    pub places: BTreeMap<String, [f32; 2]>,
}
impl Default for Settings {
    fn default() -> Self {
        Settings { sound: 0.8, music: 0.6, ambience: 0.8, scale: 1.0, picture: 1.0, detail: Detail::High, fullscreen: false, names: Names::Some, numbers: true, shake: 1.0, steady: false, minimap: true, hints: true, overlay: false, keys: BTreeMap::new(), places: BTreeMap::new() }
    }
}
impl Settings {
    /// The key of an action: the one that was chosen, or the usual one.
    pub fn key(&self, a: Action) -> Press {
        if let Some(k) = self.keys.get(&a.name()) { return *k }
        use egui::Key as K;
        Press::Key(match a {
            Action::Up => K::W, Action::Down => K::S, Action::Left => K::A, Action::Right => K::D, Action::Stand => return Press::Shift, Action::Roll => K::Space, Action::Names => return Press::Alt,
            Action::Use => K::E, Action::Drink => K::Q, Action::Cell => K::F,
            Action::Skill(n) => [K::Num0, K::Num1, K::Num2, K::Num3, K::Num4, K::Num5, K::Num6, K::Num7][usize::from(n).min(7)],
            Action::Bag => K::I, Action::Skills => K::K, Action::Character => K::C, Action::Journal => K::J, Action::Trades => K::T, Action::Crew => K::P, Action::Chart => K::M, Action::Overlay => K::Tab,
            Action::Talk => K::Enter, Action::Help => K::F1, Action::Hints => K::H, Action::Menu => K::Escape,
        })
    }
    pub fn bind(&mut self, a: Action, to: Press) {
        let before = self.key(a);
        if let Some(other) = Action::ALL.into_iter().find(|o| *o != a && self.key(*o) == to) { self.keys.insert(other.name(), before); }
        self.keys.insert(a.name(), to);
    }
    /// Whether the key of an action is down.
    pub fn held(&self, a: Action, input: &egui::InputState) -> bool {
        match self.key(a) { Press::Key(k) => input.key_down(k), Press::Shift => input.modifiers.shift, Press::Alt => input.modifiers.alt, Press::Control => input.modifiers.ctrl }
    }
}

/// What somebody can do from these levels of a trade on.
fn brings(trade: TradeId, from: u8, to: u8) -> String {
    let c = rules::content();
    let new = |l: u8| (from..=to).contains(&l);
    let mut names: Vec<&str> = c.recipes.iter().filter(|r| r.trade == trade && new(r.level)).map(|r| r.gives.0.get().name.as_str()).chain(c.nodes.iter().filter(|n| n.trade == trade && new(n.level)).map(|n| n.name.as_str())).collect();
    names.dedup();
    match names[..] { [] => "The work goes quicker".into(), [a] => format!("New: {a}"), [a, b] => format!("New: {a}, {b}"), [a, b, ..] => format!("New: {a}, {b} and {} more", names.len() - 2) }
}

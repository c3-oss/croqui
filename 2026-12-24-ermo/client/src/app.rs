//! Everything between the window and the server: one call of [`App::picture`] for each picture.

use crate::input::Fingers;
use crate::art::{self, Art};
use crate::clay::Clay;
use crate::crowd::{Body, Crowd};
use crate::ears::Ears;
use crate::fauna::Fauna;
use crate::feet::Feet;
use crate::hand::{Controls, Deed, EYES, Errand, Hand, Near, Press, Sight, Why, inside, speed, wanted};
use crate::net::Net;
use crate::path::{Spot, Ways};
use crate::shelf;
use crate::show::Show;
use crate::stage::{self, Moment, Stage};
use paint::{InterfaceFrame, Mark, Painter, Scene, Shape, View as Eye};
use rules::content::{Act, ClassId, Desk, Effect, Goal, MapId, MapKind, NodeId, NoteId, SkillId, Stat, content};
use rules::map::within;
use rules::wire::{Doing, Down, Eid, Intro, News, Place, Tone, Up, VERSION};
use rules::{Map, facing, numbers};
use sound::{Beast, Mood, Volumes};
use std::collections::{BTreeSet, HashMap};
use std::sync::Arc;
use ui::egui::{self, PointerButton, RawInput};
use ui::{Action, Cast, Cursor, Interface, Keep, Leaf, Link, Open, Settings, Stage as Page, Thing, View, Wish};

/// What the window has to do after a picture.
#[derive(Default)]
pub struct Told { pub cursor: Option<Cursor>, pub quit: bool, pub open: Vec<String>, pub copy: Option<String>, pub fullscreen: Option<bool>, pub typing: Option<egui::Rect>, /** A text that the player wants as a file. */ pub save: Option<String>, /** The player wants to choose a file, for [`App::bring`]. */ pub bring: bool }

/// Chooses between what is exactly under the pointer and what is near it, each with its rank: 0 is a foe, 1 somebody who lies down.
/// Thin and flying foes have gaps through which a wall behind them shows.
fn meant(exact: Option<(u8, Eid)>, near: Option<(u8, f32, Eid)>, fight: bool) -> Option<Eid> {
    match (exact, near) {
        (Some((r, _)), Some((0, far, foe))) if r > 1 && far < if fight { 1.0 } else { 0.6 } => Some(foe),
        (Some((_, id)), _) => Some(id),
        (None, near) => near.map(|n| n.2),
    }
}

/// Whom the pointer may mean: where the head and the foot are, and how wide it is, in pixels.
#[derive(Clone, Copy)]
struct Seat { id: Eid, head: [f32; 2], foot: [f32; 2], room: f32 }

pub struct App {
    host: String,
    pub ctx: egui::Context,
    pub ui: Interface,
    pub view: View,
    pub net: Net,
    pub art: Art,
    pub sound: Ears,
    pub crowd: Crowd,
    pub feet: Feet,
    pub hand: Hand,
    pub show: Show,
    pub stage: Option<Stage>,
    pub fauna: Option<Fauna>,
    pub scene: Scene,
    ways: Option<Ways>,
    clay: Option<Clay>,
    seats: Vec<Seat>,
    /// When the pictures of a map had come, while its sounds are still awaited.
    seen_at: Option<f64>,
    /// When the world was first shown, when the first step was made, and when one was first heard.
    pub first: First,
    /// Where one stood when a note was opened, and the names of those that were read.
    reading: Option<Spot>,
    /// A note that opens by itself as soon as nothing else is open.
    due: Option<NoteId>,
    known: BTreeSet<String>,
    /// The map that was last fetched before anybody entered it.
    ahead: Option<String>,
    pub keep: bool,
    greeted: bool,
    token: Option<String>,
    /// The character in play, to take back after a broken line.
    playing: Option<String>,
    broken: bool,
    /// Buttons that began over the world.
    grip: [bool; 2],
    held: HashMap<Action, bool>,
    pressed: Vec<Action>,
    fingers: Fingers,
    zoom: [f32; 2],
    offset: Spot,
    dark: f32,
    fallen: f32,
    last: f64,
    /// When the last picture was, by the window, and the seconds in which a game without a server stood still.
    seen: f64,
    lost: f64,
    steps: HashMap<Eid, u32>,
    place: String,
    danger: f32,
    beat: f64,
    warned: HashMap<Eid, f64>,
    /// Things of the map that let hear of themselves, and what clings to oneself since the last picture.
    stands: Vec<([f32; 2], &'static str)>,
    felt: Vec<Effect>,
    cursor: Cursor,
    pub pace: f32,
    volumes: Option<Volumes>,
    /// The files of the skin, for the shapes of the pointer.
    pub skin: HashMap<String, Vec<u8>>,
}

/// Seconds that a map waits for people, reliefs and sounds once one can walk in it.
const PATIENCE: f64 = 1.5;
/// Seconds between two pictures after which a game without a server stands still: nobody looks at it.
const STILL: f64 = 0.2;
/// Metres from the arrival inside which every picture has to be here before one sees the map: a little more than one sees.
const NEAR: f32 = 19.0;
/// Metres from a gate at which the map behind it is fetched.
const GATE: f32 = 45.0;

#[derive(Clone, Copy, Debug, Default)]
pub struct First { pub shown: Option<f64>, pub made: Option<f64>, pub heard: Option<f64> }
impl First {
    fn step(&mut self, loud: bool, now: f64) { self.made.get_or_insert(now); if loud { self.heard.get_or_insert(now); } }
    /// Seconds after the world was shown: the first step, and the first that was heard.
    pub fn told(&self) -> String { let s = |t: Option<f64>| t.zip(self.shown).map_or("-".into(), |(t, from)| format!("{:.2}", t - from)); format!("{} {}", s(self.made), s(self.heard)) }
}

/// The words of the quest that wants something done in a place.
fn words(me: &rules::Character, map: &Map, place: usize) -> Option<String> {
    let name = &map.places.get(place)?.name;
    me.quests.iter().filter_map(|(q, p)| match p { rules::person::Progress::On { step, .. } => q.get().steps.get(usize::from(*step)), _ => None }).find(|s| matches!(&s.goal, Goal::Touch(m, n) if *m == map.id && n == name)).map(|s| s.text.clone())
}
fn away(a: Spot, b: Spot) -> f32 { (a[0] - b[0]).hypot(a[1] - b[1]) }
/// Left and right of the screen for a place.
fn pan(at: Spot, here: Spot) -> f32 { (((at[0] - here[0]) - (at[1] - here[1])) / 18.0).clamp(-0.8, 0.8) }

impl App {
    /// `keep` says whether tokens and settings are read and written on this machine.
    pub fn new(host: &str, keep: bool) -> App { App::with(Net::open(host), host, keep) }
    /// A game without a server. `host` still has the files.
    pub fn alone(host: &str, keep: bool) -> App { App::with(Net::near(keep), host, keep) }
    fn with(net: Net, host: &str, keep: bool) -> App {
        let ctx = egui::Context::default();
        let ui = Interface::new(&ctx);
        let token = token(keep && net.near.is_none());
        let settings = if keep { shelf::read("settings").and_then(|s| serde_json::from_str::<Settings>(&s).ok()).unwrap_or_default() } else { Settings::default() };
        let view = View { settings, remembered: token.is_some(), can_quit: cfg!(not(target_arch = "wasm32")), ..View::default() };
        let mut sound = Ears::default();
        let mut art = Art::new(host);
        // Feet are heard from the first second of the first map.
        let (press, rest): (Vec<_>, Vec<_>) = sound::files_for("title").into_iter().partition(|n| n.contains("ui/"));
        for name in press.into_iter().chain(sound::files_for("halfway").into_iter().filter(|n| n.contains("step/"))).chain(rest) { art.sound(&name) }
        art.sooner("ui/click_1");
        for e in sound::list::LIST.iter().filter(|e| e.name.starts_with("step/")) { sound.first(e.name) }
        for name in ["ui/skin.json", "ui/skin.webp"] { art.picture(name) }
        if cfg!(target_arch = "wasm32") { art.title() }
        sound.scene(Mood { map: "title", ..Mood::default() });
        App {
            host: host.into(), ctx, ui, view, net, art, sound, crowd: Crowd::default(), feet: Feet::new([0.0; 2]), hand: Hand::default(), show: Show::default(), stage: None, fauna: None, scene: Scene::default(), ways: None, clay: None,
            seats: vec![], fingers: Fingers::default(), seen_at: None, first: First::default(), reading: None, due: None, ahead: None, known: if keep { shelf::read("notes").map(|t| t.lines().map(str::to_string).collect()).unwrap_or_default() } else { BTreeSet::new() }, keep, greeted: false, token, playing: None, broken: false, grip: [false; 2], held: HashMap::new(), pressed: vec![], zoom: [1.0; 2], offset: [0.0; 2], dark: 1.0, fallen: 0.0, last: 0.0, seen: 0.0, lost: 0.0,
            steps: HashMap::new(), place: String::new(), danger: 0.0, beat: 0.0, warned: HashMap::new(), stands: vec![], felt: vec![], cursor: Cursor::Arrow, pace: 60.0, volumes: None, skin: HashMap::new(),
        }
    }

    pub fn me(&self) -> Option<&Body> { self.crowd.get(self.view.id) }
    pub fn tell(&mut self, up: Up, now: f64) {
        match &up {
            Up::Enter { name } => self.playing = Some(name.clone()),
            Up::Leave | Up::Logout => self.playing = None,
            Up::Mend { .. } => self.show.noise("gear_mended", None, 0.8, now),
            Up::Use { at: Place::Bag(i) } => if let Some(u) = self.view.me.as_ref().and_then(|m| m.bag.get(usize::from(*i))?.as_ref()).map(|t| t.item.get()).filter(|u| u.effect.is_some()) {
                self.show.noise(crate::ears::used(&u.id), None, 0.8, now);
            },
            _ => {}
        }
        self.net.send(&up, now);
    }

    /// Leaves the server for the world in this program, or comes back from it.
    fn home(&mut self, alone: bool) {
        self.leave();
        self.net = if alone { Net::near(self.keep) } else { Net::open(&self.host) };
        self.token = token(self.keep && !alone);
        (self.greeted, self.broken, self.playing) = (false, false, None);
        let v = std::mem::take(&mut self.view);
        self.view = View { settings: v.settings, can_quit: v.can_quit, can_alone: v.can_alone, opened: v.opened, remembered: self.token.is_some(), ..View::default() };
    }
    /// A file that was chosen.
    pub fn bring(&mut self, name: String, text: String) { if let Some(n) = &mut self.net.near { n.bring(name, text) } }

    /// The time in the game, which stands still with a world of its own.
    fn time(&mut self, now: f64) -> f64 {
        if self.net.near.is_some() { self.lost += (now - self.seen - STILL).max(0.0) }
        self.seen = now;
        now - self.lost
    }

    /// Holds the line and takes in what came through it.
    fn listen(&mut self, now: f64) {
        if let Some(n) = &mut self.net.near { n.run(now, unix()) }
        while let Some(down) = self.net.hear(now) { self.hear(down, now) }
        if self.net.mend(now) { self.greeted = false; self.broken = self.playing.is_some(); if self.view.link != Link::Dialing { self.view.link = Link::Lost("The line is down. Dialing again.".into()) } }
        if !self.net.ready() { if std::mem::take(&mut self.greeted) && self.net.near.is_none() { self.view.link = Link::Lost("The line is down. Dialing again.".into()) } }
        else if !self.greeted {
            self.greeted = true;
            self.net.send(&Up::Hello { version: VERSION, mark: content().mark, token: self.token.clone() }, now);
        }
        let back = self.view.can_alone;
        self.view.alone = self.net.near.as_ref().map(|n| n.look(back));
    }

    pub fn hear(&mut self, down: Down, now: f64) {
        match &down {
            Down::Welcome { version, mark, .. } if (*version, *mark) != (VERSION, content().mark) => { self.view.link = Link::Lost("This program and the server do not match. Get the new one.".into()); return }
            Down::Open { token, people, .. } => {
                // It comes again whenever a row of the list changes.
                if self.net.near.is_none() && self.token.as_ref() != Some(token) { self.token = Some(token.clone()); if self.keep { shelf::write("token", token) } }
                if let (true, Some(name)) = (self.broken, self.playing.clone()) {
                    self.broken = false;
                    if people.iter().any(|p| p.name == name) { self.view.hear(&down, now); self.tell(Up::Enter { name }, now); return }
                }
                self.leave();
            }
            Down::Closed => { self.token = None; self.playing = None; if self.keep { shelf::write("token", "") } self.leave() }
            Down::Refused { .. } => if self.broken { self.broken = false; self.playing = None } else if matches!(self.view.open, Some(Open::Desk { desk: Desk::Shop | Desk::Exchange | Desk::Stalls, .. })) { self.sound.play("sale_stopped", 0.8, 0.0, 0.0, 0.02) },
            Down::Worked { .. } => self.sound.play("work_done", 0.8, 0.0, 0.0, 0.02),
            Down::Enter { map, me, at, .. } => {
                let passed = self.stage.is_some();
                self.leave();
                (self.feet, self.hand, self.dark) = (Feet::new(*at), Hand::default(), 1.0);
                self.view.id = *me;
                let id = map.get().id.clone();
                if passed { self.show.noise("world/gate", None, 0.8, now) }
                self.art.map(&id);
                if self.keep { shelf::write("map", &id) }
                self.seen_at = None;
                for name in sound::files_for(&id) { self.art.sound(&name) }
            }
            Down::Me(c) => {
                if self.view.me.is_none() { for f in sound::files_of(&c.class.get().strike.get().sound) { self.art.sooner(&f) } for k in SkillId::all().map(SkillId::get).filter(|k| k.class.is_none_or(|x| x == c.class) && !k.sound.is_empty()) { self.sound.first(&k.sound) } }
                let what = Intro::Player { name: c.name.clone(), class: c.class, body: c.body, level: c.level, crew: false, agent: false, of: None };
                let (id, at) = (self.view.id, self.feet.at);
                self.crowd.all.entry(id).and_modify(|b| b.what = what.clone()).or_insert_with(|| Body::new(id, what, at, 1, now - 9.0));
            }
            Down::Frame(f) => {
                self.crowd.hear(f, self.view.id, now);
                if let Some(s) = f.seen.iter().find(|s| s.id == self.view.id) && let Some(b) = self.crowd.all.get_mut(&s.id) {
                    b.effects = s.effects;
                    b.life = f32::from(s.life) / 255.0;
                    match s.doing {
                        // What one does oneself was shown at the click; this is its echo.
                        Doing::Act { skill, seconds } => if self.hand.swing.is_none_or(|w| now - w.ends() > 0.6 + f64::from(self.feet.lag)) { b.does(Doing::Act { skill, seconds }, now) },
                        d => { b.does(d, now); if matches!(d, Doing::Down) { self.hand.stop() } }
                    }
                }
                if let Some(s) = &self.stage {
                    let held = numbers::hurry(f.me.effects.iter().map(|c| (c.effect, c.power))) == 0.0 || f.me.down.is_some();
                    // The server may hold the feet for a reason that is not known here.
                    self.feet.meant(f.tick, now);
                    self.feet.stuck = held;
                    self.feet.hear(&s.map, [f.me.x, f.me.y], f.ack, held, now);
                } else { self.feet.put([f.me.x, f.me.y]) }
            }
            Down::News(all) => {
                let full = self.view.me.as_ref().map_or(100.0, |m| numbers::sheet(m).get(Stat::Life));
                let here = self.feet.shown(now);
                for n in all {
                    if let News::Quest { quest, done: true } = n && quest.get().id == "a4_sign" { self.due = self.view.me.as_ref().and_then(|m| m.flags.get("signature")).and_then(|f| NoteId::find(&format!("halfway_signed_{f}"))) }
                    self.show.hear(n, &mut self.crowd, self.view.id, here, full, now);
                    if let News::TradeXp { trade, level, .. } = n && self.view.me.as_ref().is_some_and(|m| *level > numbers::trade_level(m.trades.get(trade).copied().unwrap_or(0))) { self.sound.play("trade_level", 0.8, 0.0, 0.0, 0.02) }
                    if let News::Hit { who, by, amount, .. } = n && *by == Some(self.view.id) && *amount > 0 { self.view.target = Some(*who); self.hand.target = Some(*who) }
                }
            }
            Down::Said { from: Some(who), .. } => { let at = self.crowd.get(*who).map(|b| b.at); if *who != self.view.id { self.show.noise("ui/type", at, 0.4, now) } }
            Down::Eleven { .. } => { self.view.clock = ui::Dated { at: now, what: 4.0 * 3600.0 + 600.0 } }
            _ => {}
        }
        self.view.hear(&down, now);
    }

    fn leave(&mut self) {
        self.due = None;
        self.stage = None;
        self.fauna = None;
        self.ways = None;
        self.crowd.clear();
        self.show.clear();
        self.seats.clear();
        self.steps.clear();
        self.place.clear();
        self.hand.stop();
    }

    /// Files that came.
    fn unpack(&mut self, painter: &mut Painter, now: f64) {
        for n in self.art.pump(painter) {
            match n {
                art::News::Map(id, got) => {
                    if let Some(n) = &mut self.net.near { n.map(&id, got.as_deref().ok(), now) }
                    if self.view.stage != Page::Loading || self.view.loading.map.is_none_or(|m| m.get().id != id) { if let Ok(map) = got && self.view.stage != Page::Loading && (self.net.near.is_none() || self.ahead.as_ref() == Some(&id)) { self.prepare(*map) } continue }
                    if self.stage.is_some() { continue }
                    match got {
                        Ok(map) => {
                            let map: Arc<Map> = map.into();
                            let stage = Stage::new(map.clone());
                            self.fauna = Some(Fauna::new(&stage));
                            self.stands = crate::ears::stands(&map);
                            self.ways = Some(Ways::new(&map, numbers::BODY));
                            self.art.keep(&stage.used(), painter);
                            for g in &map.ground.materials { self.treads(g) }
                            let me = self.view.me.as_ref();
                            let all = self.by_need(&stage, self.feet.at, me.and_then(|m| m.class.get().sheets.get(m.body as usize).cloned()), me.map(|m| m.class));
                            self.art.enter(map.clone(), all);
                            (self.view.map, self.stage) = (Some(map), Some(stage));
                        }
                        Err(e) => { self.view.link = Link::Lost(format!("The map cannot be read: {e}")); crate::say(&e) }
                    }
                }
                art::News::Picture(path, bytes) => {
                    self.ui.give(&self.ctx, &path, bytes.as_deref());
                    if let Some(b) = bytes.filter(|_| path.starts_with("ui/skin.")) { self.skin.insert(path, b); }
                }
                art::News::Sound(name, bytes) => self.sound.load(&name, bytes),
            }
        }
        for e in painter.complaints() { crate::say(&e) }
        if matches!(self.view.stage, Page::Title | Page::People) && self.art.known() && self.art.unseen() == 0 && self.ui.settled() && painter.loading() == 0 {
            let id = match (self.view.people.first(), &self.ahead) { (Some(p), _) => p.map.get().id.clone(), (None, Some(id)) => id.clone(), _ => shelf::read("map").filter(|m| self.keep && MapId::find(m).is_some()).unwrap_or("halfway".into()) };
            if self.ahead.as_ref() != Some(&id) { self.art.ahead(&id); self.ahead = Some(id) }
        }
        // A world of one's own needs every map. The door is painted first, unless somebody is in a hurry.
        if self.ahead.is_some() || self.net.near.as_ref().is_some_and(crate::near::Near::waits) { while let Some(id) = self.net.near.as_mut().and_then(|n| n.wants(now)) { self.art.ahead(&id) } }
        // Whoever comes near a gate finds the land behind it ready.
        if self.view.stage == Page::Play && self.art.left() == 0 && painter.loading() == 0 {
            let far = |p: &rules::map::Portal| away([p.area[0] + p.area[2] / 2.0, p.area[1] + p.area[3] / 2.0], self.feet.at);
            let next = self.view.map.iter().flat_map(|m| &m.portals).filter(|p| far(p) < GATE).min_by(|a, b| far(a).total_cmp(&far(b))).map(|p| p.to.get().id.clone());
            if let Some(id) = next && self.ahead.as_ref() != Some(&id) { self.art.ahead(&id); self.ahead = Some(id) }
        }
        if self.view.stage == Page::People && self.ahead.is_some() && let Some(s) = self.view.people.first().and_then(|p| p.class.get().sheets.get(usize::from(p.body))) {
            self.art.front(s);
        }
        if self.view.stage == Page::Loading {
            let done = self.art.done(painter);
            (self.view.loading.done, self.view.loading.what) = (self.view.loading.done.max(done), self.art.what.clone());
            if done >= 1.0 && self.seen_at.is_none() { self.seen_at = Some(now) }
            if done >= 1.0 && self.view.me.is_some() && (self.heard() && self.art.whole(painter) || self.seen_at.is_some_and(|t| now - t > PATIENCE)) {
                self.seen_at = None;
                self.view.stage = Page::Play;
                if let Some(m) = self.view.loading.map { self.view.banner(m.get().name.clone(), m.get().note.clone(), Tone::World, now) }
            }
        }
    }

    /// Fetches what somebody who enters will see first. Where a known character stands on a map is not known here, but where a new one wakes up is, and where a gate leads.
    fn prepare(&mut self, map: Map) {
        for g in &map.ground.materials { self.treads(g) }
        let map = Arc::new(map);
        let at = if self.view.stage == Page::Play { self.view.map.as_ref().and_then(|m| m.portals.iter().find(|p| p.to == map.id)).map(|p| p.arrive) } else { self.view.people.is_empty().then_some(map.start) };
        let [first, second, _] = match (at, self.view.people.first()) {
            (Some(at), _) => self.by_need(&Stage::new(map.clone()), at, None, None),
            (None, Some(p)) => [p.class.get().sheets.get(usize::from(p.body)).cloned().into_iter().collect(), vec!["props/decals".into()], vec![]],
            _ => return,
        };
        self.art.begin(&map, &first, &second);
    }

    /// Fetches how a ground sounds under the feet, before other sounds.
    fn treads(&mut self, ground: &str) { for f in sound::files_of(sound::step(ground)).iter().take(3) { self.art.sooner(f) } }

    /// Sheets of what stands in sight of a place, of what lives there, and all others, the nearest first.
    fn by_need(&self, stage: &Stage, at: Spot, own: Option<String>, class: Option<ClassId>) -> [Vec<String>; 3] {
        let mut all = [vec![], vec![], vec![]];
        let mut once = std::collections::HashSet::new();
        let help = SkillId::all().map(SkillId::get).filter(|k| class.is_some() && k.class == class).flat_map(|k| &k.acts).filter_map(|a| match a { Act::Summon { monster, .. } => Some((NEAR, monster.get().sheet.clone())), _ => None });
        for (far, s) in own.iter().map(|s| (0.0, s.clone())).chain(stage.sheets(at)).chain(help) {
            if s.is_empty() || !self.art.has(&s) || !once.insert(s.clone()) { continue }
            // One can walk before the stains on the ground are there.
            all[if far >= NEAR { 2 } else if Some(&s) == own.as_ref() || s.starts_with("props/") && s != "props/decals" { 0 } else { 1 }].push(s);
        }
        all
    }

    /// Whether the first page can be seen: with its picture, or without it where the line is slow.
    pub fn front(&self, painter: &Painter, now: f64) -> bool {
        self.art.known() && (self.net.near.is_none() || self.greeted) && (self.art.unseen() == 0 && self.ui.settled() && painter.loading() == 0 || self.skin.len() == 2 && self.art.titled() && now > 0.4) || now > 12.0
    }

    /// Whether feet, buttons and the first blow can sound here.
    fn heard(&self) -> bool {
        let grounds = self.view.map.iter().flat_map(|m| &m.ground.materials).map(|g| sound::step(g));
        let strike = self.view.me.iter().map(|m| m.class.get().strike.get().sound.as_str());
        grounds.chain(strike).chain(["ui/click"]).all(|n| !sound::known(n) || self.sound.ready(n))
    }

    /// Reads keys and buttons as the player set them.
    fn controls(&mut self, eye: &Eye, painter: &Painter) -> Controls {
        let s = &self.view.settings;
        let (typing, busy) = (self.ui.holds_keys(&self.ctx), self.ui.holds_pointer(&self.ctx));
        let mut c = Controls::default();
        let ppp = self.ctx.pixels_per_point();
        let mut wheel = 0.0;
        let mut now_held = HashMap::new();
        let (buttons, at) = self.ctx.input(|i| {
            for a in Action::ALL {
                let down = !typing && s.held(a, i);
                now_held.insert(a, down);
            }
            for e in &i.raw.events { if let egui::Event::MouseWheel { unit, delta, .. } = e { wheel += delta.y * if *unit == egui::MouseWheelUnit::Point { 0.004 } else { 0.12 } } }
            let b = |b: PointerButton| Press { down: i.pointer.button_down(b), hit: i.pointer.button_pressed(b), up: i.pointer.button_released(b) };
            ([b(PointerButton::Primary), b(PointerButton::Secondary)], i.pointer.latest_pos())
        });
        let quick: Vec<Action> = if typing { vec![] } else { self.ctx.input(|i| i.events.iter().filter_map(|e| match e { egui::Event::Key { key, pressed: true, repeat: false, .. } => Action::ALL.into_iter().find(|a| s.key(*a) == ui::Press::Key(*key)), _ => None }).collect()) };
        let press = |a: Action| { let (d, before) = (now_held[&a], self.held.get(&a).copied().unwrap_or(false)); Press { down: d, hit: quick.contains(&a) || self.pressed.contains(&a) || d && !before && !matches!(s.key(a), ui::Press::Key(_)), up: before && !d } };
        c.walk = [f32::from(u8::from(press(Action::Right).down)) - f32::from(u8::from(press(Action::Left).down)), f32::from(u8::from(press(Action::Down).down)) - f32::from(u8::from(press(Action::Up).down))];
        // Pixels, not metres: up on the screen is as quick as aside.
        c.stand = press(Action::Stand).down;
        // Nobody casts at a counter, and in a talk the digits are answers.
        let deals = self.ui.deals();
        if !deals { for (i, k) in c.skills.iter_mut().enumerate().skip(1) { *k = press(Action::Skill(i as u8)) } }
        (c.roll, c.grab, c.drink, c.cell) = (press(Action::Roll).hit, press(Action::Use).hit, press(Action::Drink).hit, press(Action::Cell).hit);
        let mut presses = std::mem::take(&mut self.pressed);
        let on = |t: egui::Pos2| self.ui.hot().iter().rev().find(|h| h.1.contains(t)).map(|h| h.0.as_str());
        let button = |t: egui::Pos2| on(t).is_some_and(|n| { let mut n = n.rsplit('/'); match n.next() { Some("drink" | "cell" | "roll" | "use") => true, Some(_) => n.next() == Some("bar"), None => false } });
        let (taps, apart) = self.ctx.input(|i| self.fingers.read(&i.raw.events, button));
        let mut cast_at = None;
        // An empty place on the bar does not stand between the hand and a foe behind it.
        let empty = |n: &str| { let mut n = n.rsplit('/'); let i = n.next().and_then(|i| i.parse::<usize>().ok()); n.next() == Some("bar") && i.is_some_and(|i| self.view.me.as_ref().is_some_and(|m| m.bar.get(i).is_some_and(Option::is_none))) };
        let busy = busy && !at.is_some_and(|p| on(p).is_some_and(empty) && { let q = [p.x * ppp, p.y * ppp]; self.point(q, eye, painter).and_then(|id| self.crowd.get(id)).is_some_and(Body::foe) });
        for t in taps {
            match on(t).map(|n| n.rsplit('/').collect::<Vec<_>>()) {
                Some(n) => match n[..] {
                    [i, "bar", ..] if let Ok(i) = i.parse() => presses.push(Action::Skill(i)),
                    ["drink", ..] => c.drink = true,
                    ["cell", ..] => c.cell = true,
                    ["roll", ..] => c.roll = true,
                    ["use", ..] => c.grab = true,
                    _ => {}
                },
                None if self.ctx.layer_id_at(t).is_none_or(|l| l.order == ui::egui::Order::Background) => cast_at = Some(t),
                None => {}
            }
        }
        presses.retain(|a| !deals || !matches!(a, Action::Skill(_)));
        for (i, b) in buttons.into_iter().enumerate() {
            if b.hit { self.grip[i] = !busy }
            let mine = self.grip[i];
            let p = Press { down: b.down && mine, hit: b.hit && mine, up: b.up && mine };
            if !b.down && !b.hit { self.grip[i] = false }
            if i == 0 { c.left = p } else { c.skills[0] = p }
        }
        for a in &presses { match a { Action::Skill(i) => if let Some(k) = c.skills.get_mut(usize::from(*i)) { k.hit = true }, Action::Roll => c.roll = true, Action::Use => c.grab = true, _ => {} } }
        self.held = now_held;
        if let Some(p) = at { c.pointer = [p.x * ppp, p.y * ppp] } else { c.pointer = [eye.w / 2.0, eye.h / 2.0] }
        c.ground = eye.to_ground(c.pointer[0], c.pointer[1], 0.0).into();
        let foe = |id: &Eid| self.crowd.get(*id).is_some_and(Body::foe);
        let pointed = if busy && !self.grip.contains(&true) { None } else { self.point(c.pointer, eye, painter) };
        // A label does not hide the foe that it lies on.
        c.over = pointed.filter(foe).or_else(|| self.ui.over()).or(pointed);
        c.note = if busy || c.over.is_some_and(|id| self.crowd.get(id).is_some_and(|b| b.foe() || b.moves() && self.covers(id, c.pointer, eye, painter))) { None } else { self.leaf(c.pointer, eye).filter(|n| c.over.is_none() || !self.knows(*n)) };
        if c.note.is_some() { c.over = None }
        // A skill that was pressed on the bar has no place in the world: it goes to whom one fights.
        if let Some(p) = cast_at {
            let p = [p.x * ppp, p.y * ppp];
            let ground = eye.to_ground(p[0], p[1], 0.0).into();
            (c.aim, c.skills[0].hit) = (Some((ground, self.point(p, eye, painter))), true);
        } else if presses.iter().any(|a| matches!(a, Action::Skill(_))) {
            let (here, foe) = (self.view.at, self.foe());
            c.aim = Some((foe.map_or_else(|| { let a = f32::from(self.me().map_or(1, Body::eighth)) * std::f32::consts::FRAC_PI_4; [here[0] + a.cos() * 4.0, here[1] + a.sin() * 4.0] }, |b| b.at), foe.map(|b| b.id)));
        }
        if !busy && c.over.is_none() && c.note.is_none() { c.place = self.spot(c.pointer, eye) }
        if !busy && apart != 1.0 { self.zoom[0] = (self.zoom[0] * apart).clamp(0.75, 1.5) }
        if !busy && wheel != 0.0 { self.zoom[0] = (self.zoom[0] * wheel.exp()).clamp(0.75, 1.5) }
        c
    }

    /// Whom one fights, or else the nearest foe in sight.
    fn foe(&self) -> Option<&Body> {
        let (here, map) = (self.view.at, &self.stage.as_ref()?.map);
        let near = |b: &&Body| b.foe() && b.alive() && away(b.at, here) < 11.0 && map.sees(here[0], here[1], b.at[0], b.at[1]);
        self.hand.target.and_then(|t| self.crowd.get(t)).filter(near).or_else(|| self.crowd.all.values().filter(near).min_by(|a, b| away(a.at, here).total_cmp(&away(b.at, here))))
    }

    /// The place of a quest under the pointer, up to the height of a person.
    fn spot(&self, p: [f32; 2], eye: &Eye) -> Option<usize> {
        let (map, me) = (&self.stage.as_ref()?.map, self.view.me.as_ref()?);
        wanted(map, me).into_iter().find(|i| [0.0, 0.6, 1.2].iter().any(|z| inside(&map.places[*i], eye.to_ground(p[0], p[1], *z).into(), 0.0)))
    }

    /// The note under the pointer: the sheet on the ground, or the mark over it.
    fn leaf(&self, p: [f32; 2], eye: &Eye) -> Option<usize> {
        let (notes, here) = (&self.stage.as_ref()?.map.notes, self.feet.at);
        notes.iter().enumerate().filter(|(_, n)| away(here, [n.1, n.2]) < EYES).map(|(i, n)| {
            let (foot, head) = (eye.to_screen(n.1, n.2, 0.0), eye.to_screen(n.1, n.2, 0.9));
            (i, segment(p, head.into(), foot.into()))
        }).filter(|n| n.1 < 26.0 * eye.scale()).min_by(|a, b| a.1.total_cmp(&b.1)).map(|n| n.0)
    }

    /// A note that was read gives way to the thing that it lies on.
    fn knows(&self, note: usize) -> bool { self.stage.as_ref().and_then(|s| s.map.notes.get(note)).is_some_and(|n| self.known.contains(&n.0.get().id)) }

    /// Whether the picture of a body lies under the pointer.
    fn covers(&self, id: Eid, p: [f32; 2], eye: &Eye, painter: &Painter) -> bool {
        self.stage.as_ref().is_some_and(|s| s.hits.iter().any(|h| h.id == id && if h.clay { segment(p, h.head, h.foot) < 0.3 * paint::PX * eye.scale() } else { stage::under(painter, h, p) }))
    }

    /// Whom the pointer means: a foe that it is on or close to, or else exactly what is under it, or else what is near.
    /// While blows fall on one, things to work at need the key.
    fn point(&self, p: [f32; 2], eye: &Eye, painter: &Painter) -> Option<Eid> {
        let fight = self.last - self.show.struck < 4.0 && self.crowd.all.values().any(|b| b.foe() && away(b.at, self.feet.at) < 12.0);
        let rank = |id: Eid| { let b = self.crowd.get(id)?; if id == self.view.id || b.died.is_some() || b.left.is_some() { return None } Some(match b.what { _ if b.foe() => 0, Intro::Player { .. } if matches!(b.doing, Doing::Down) => 1, Intro::Npc { .. } => 2, Intro::Loot { .. } => 3, Intro::Node { left, .. } => if left > 0 && !fight { 4 } else { return None }, Intro::Station { .. } => if fight { return None } else { 5 }, Intro::Portal { .. } => 6, _ => 7 }) };
        let exact = self.stage.iter().flat_map(|s| &s.hits).filter(|h| if h.clay { segment(p, h.head, h.foot) < 0.3 * paint::PX * eye.scale() } else { stage::under(painter, h, p) });
        let exact = exact.filter_map(|h| Some((rank(h.id)?, h))).filter(|h| h.0 < 7).min_by(|a, b| a.0.cmp(&b.0).then(b.1.depth.total_cmp(&a.1.depth))).map(|(r, h)| (r, h.id));
        let before = self.view.over;
        let near = self.seats.iter().filter_map(|s| {
            let r = rank(s.id).filter(|r| *r < 7)?;
            let room = s.room * if before == Some(s.id) { 1.25 } else { 1.0 };
            let far = segment(p, s.head, s.foot);
            (far < room).then_some((r, far / room, s.id))
        }).min_by(|a, b| a.0.min(1).cmp(&b.0.min(1)).then(a.1.total_cmp(&b.1)));
        meant(exact, near, fight)
    }

    /// One picture: hears, feels, thinks, lays out, draws.
    pub fn picture(&mut self, painter: &mut Painter, mut raw: RawInput, now: f64) -> Told {
        let now = self.time(now);
        let dt = ((now - self.last) as f32).clamp(0.0, 0.1);
        self.last = now;
        self.pace += (1.0 / dt.max(0.001) - self.pace) * 0.05;
        self.view.unix = unix();
        self.view.pace = (self.pace, self.feet.lag * 1000.0);
        if self.clay.is_none() { self.clay = Some(Clay::new(painter)) }
        self.listen(now);
        self.unpack(painter, now);

        raw.time = Some(now);
        self.ctx.begin_pass(raw);
        self.zoom[1] += (self.zoom[0] - self.zoom[1]) * (1.0 - (-dt * 12.0).exp());
        let playing = self.view.stage == Page::Play && self.stage.is_some() && self.view.me.is_some();
        self.scene.clear();
        self.scene.time = now;
        // A bench closes behind whoever walks off, as the server closes a desk.
        if let Some(ui::Open::Station(open)) = self.view.open && !self.crowd.all.values().any(|b| matches!(b.what, Intro::Station { station } if station == open) && away(b.at, self.feet.at) < 5.0) { self.view.open = None }
        if playing { self.first.shown.get_or_insert(now); self.play(painter, now, dt) } else { self.wait(dt) }
        let wishes = self.ui.show(&self.ctx, &self.view);
        let out = self.ctx.end_pass();
        let mut told = Told { typing: out.platform_output.ime.map(|i| i.rect), ..Told::default() };
        for c in out.platform_output.commands { match c { egui::OutputCommand::CopyText(t) => told.copy = Some(t), egui::OutputCommand::OpenUrl(u) => told.open.push(u.url), _ => {} } }
        for w in wishes { self.grant(w, &mut told, now) }
        let ppp = out.pixels_per_point;
        let mut frame = InterfaceFrame { meshes: self.ctx.tessellate(out.shapes, ppp), textures: out.textures_delta, pixels_per_point: ppp };
        painter.draw(&self.scene, Some(&frame));
        frame.textures.clear();
        self.listen_in(now);
        told
    }

    fn settle(&self) { if self.keep && let Ok(text) = serde_json::to_string(&self.view.settings) { shelf::write("settings", &text) } }
    /// The window went over the whole screen, or came back from it.
    pub fn full(&mut self, on: bool) { if self.view.settings.fullscreen != on { self.view.settings.fullscreen = on; self.settle() } }

    fn grant(&mut self, wish: Wish, told: &mut Told, now: f64) {
        match wish {
            Wish::Tell(up) => self.tell(up, now),
            Wish::Press(a) => self.pressed.push(a),
            Wish::Reach(who) => self.with_sight(now, |hand, s| hand.reach(who, s)),
            Wish::Walk(to) => self.hand.go(to),
            Wish::Settings(s) => {
                if s.fullscreen != self.view.settings.fullscreen { told.fullscreen = Some(s.fullscreen) }
                self.view.settings = *s;
                self.settle();
            }
            Wish::Sound(name) => self.sound.play(&crate::ears::face(name), 1.0, 0.0, 0.0, 0.02),
            Wish::Cursor(c) => { self.cursor = c; told.cursor = Some(c) }
            Wish::Fetch(path) => self.art.picture(&path),
            Wish::Copy(text) => told.copy = Some(text),
            Wish::Open(url) => told.open.push(url),
            Wish::Credits => told.open.push(if cfg!(target_arch = "wasm32") { "credits.txt".into() } else { format!("http://{}/credits.txt", self.host) }),
            Wish::Forget => { self.token = None; if self.keep { shelf::write("token", "") } self.tell(Up::Logout, now) }
            Wish::Alone(on) => self.home(on),
            Wish::Keep(what) => if let Some(n) = &mut self.net.near {
                match what { Keep::Save => told.save = n.text(), Keep::Open => told.bring = true, Keep::Take(yes) => n.take(yes), Keep::Claim => { n.claim(); self.greeted = false } Keep::Anew => n.anew(), Keep::Again => n.again(), Keep::Before => n.back() }
            },
            Wish::Quit => told.quit = true,
        }
    }

    fn with_sight(&mut self, now: f64, f: impl FnOnce(&mut Hand, &Sight)) {
        let (Some(stage), Some(me)) = (&self.stage, &self.view.me) else { return };
        let sheet = numbers::sheet(me);
        let _ = now;
        f(&mut self.hand, &Sight { map: &stage.map, crowd: &self.crowd, me, sheet: &sheet, now: &self.view.now, now_at: self.view.now_at, rests: &self.view.rests, id: self.view.id, unix: self.view.unix });
    }

    /// The screens before the world.
    fn wait(&mut self, dt: f32) {
        self.view.things.clear();
        self.view.notes.clear();
        self.scene.camera = paint::Camera::default();
        self.scene.sky = paint::Sky { ambient: [0.0; 3], key: [0.0; 3], fog: [0.0; 3], fog_density: 0.0, inside: true, ..paint::Sky::default() };
        self.scene.reveal = None;
        self.dark = 1.0;
        self.scene.screen = paint::Screen { dark: 1.0, ..paint::Screen::default() };
        let _ = dt;
    }

    fn play(&mut self, painter: &mut Painter, now: f64, dt: f32) {
        let id = self.view.id;
        let camera = paint::Camera { zoom: self.zoom[1], ..self.scene.camera };
        let eye = painter.view(&camera);
        let mut controls = self.controls(&eye, painter);
        if controls.grab && self.ui.reading().is_some() { controls.grab = false; self.shut() }
        if self.view.open.is_none() && let Some(n) = self.due.take() { self.view.opened += 1; self.view.open = Some(Open::Note(n)) }
        let (map, me) = (self.stage.as_ref().unwrap().map.clone(), self.view.me.take().unwrap());
        self.stage.as_mut().unwrap().left_by(&me);
        let sheet = numbers::sheet(&me);
        self.feet.speed = speed(&me, &sheet, &self.view.now);

        // The hand, then as many steps as the clock asks for.
        let mut faces = None;
        let deeds = {
            let s = Sight { map: &map, crowd: &self.crowd, me: &me, sheet: &sheet, now: &self.view.now, now_at: self.view.now_at, rests: &self.view.rests, id, unix: self.view.unix };
            self.hand.hear(&controls, &s, &mut self.feet, now);
            let near = self.hand.near(&controls, &s, self.feet.at);
            let empty = || self.crowd.all.values().filter(|b| matches!(b.what, Intro::Node { left: 0, .. }) && b.left.is_none()).map(|b| (away(b.at, self.feet.at), b.id)).filter(|e| e.0 < 2.4).min_by(|a, b| a.0.total_cmp(&b.0)).map(|e| e.1);
            self.view.near = match near { Some(Near::Thing(id)) => Some(id), Some(_) => None, None => empty() };
            self.view.note = if let Some(Near::Note(i)) = near { map.notes.get(i).map(|n| n.0) } else { None };
            self.view.place = if let Some(Near::Place(i)) = near { words(&me, &map, i) } else { None };
            let ways = self.ways.as_mut().unwrap();
            let mut ups = std::mem::take(&mut self.hand.out);
            for _ in 0..10 {
                if !self.feet.due(now) { break }
                let way = self.hand.way(&controls, &s, ways, &self.feet, now);
                let before = self.feet.at;
                if let Some(up) = self.feet.step(&map, way, now) { ups.push(up) }
                if now >= self.hand.look.map_or(0.0, |l| l.1) && away(before, self.feet.at) > 0.01 { faces = Some(facing(way[0], way[1])) }
            }
            for up in ups { self.net.send(&up, now) }
            std::mem::take(&mut self.hand.deeds)
        };
        self.feet.ease(dt);
        let here = self.feet.shown(now);
        for d in deeds { self.did(d, here, now) }
        if let Some(b) = self.crowd.all.get_mut(&id) {
            b.moved(here, dt);
            if let Some(f) = faces { b.look(f) }
            if let Some((face, until)) = self.hand.look && now < until { b.look(face) }
            if let Some(w) = self.hand.swing && b.swing.is_none_or(|s| s.from < w.from) { b.swing = Some(w) }
        }
        self.crowd.flow(now, dt, id);
        self.view.me = Some(me);
        (self.view.at, self.view.over) = (here, controls.over);
        if self.reading.is_some_and(|at| away(at, here) > 0.3) { self.shut() }
        self.view.target = self.hand.target.filter(|t| self.crowd.get(*t).is_some_and(Body::foe));
        if let Errand::Fight { who, .. } = self.hand.errand { self.view.target = Some(who) }

        // The camera keeps the character in the middle of what the panels leave free.
        let k = eye.scale();
        let mut aim = self.ui.free().map_or([0.0; 2], |r| [(eye.w / 2.0 - r.center().x) / k, (eye.h / 2.0 - r.center().y) / k]);
        // The bar and the gauges take the lowest tenth.
        aim[1] += eye.h * 0.05 / k;
        for i in 0..2 { self.offset[i] += (aim[i] - self.offset[i]) * (1.0 - (-dt * 7.0).exp()) }
        let (sx, sy) = paint::project(here[0], here[1], 0.75);
        let (cx, cy) = paint::unproject(sx + self.offset[0], sy + self.offset[1], 0.0);
        let shake = self.show.shake * self.view.settings.shake;
        self.scene.camera = paint::Camera { x: cx, y: cy, zoom: self.zoom[1], shake };
        self.fill(painter, &controls, here, now, dt);
    }

    fn did(&mut self, deed: Deed, here: Spot, now: f64) {
        match deed {
            Deed::Clicked(at) => self.show.click(at, false, now),
            Deed::Chose(who) => if self.crowd.get(who).is_some_and(|b| !b.foe()) { self.show.noise("ui/click", None, 0.35, now) },
            Deed::Read(i) => self.read(i, here),
            Deed::Cast(_, at) => {
                if let Some(s) = self.hand.swing { if self.crowd.get(self.view.id).and_then(|b| b.swing).is_some_and(|o| now < o.lands() && o.from < s.from) { self.show.broke() } self.show.begin(self.view.id, s, here, at, now) }
            }
            Deed::Refused(why) => {
                self.show.noise("ui/deny", None, 0.7, now);
                let text = match why { Why::Charge => "Not enough charge.", Why::Target => "Nobody to aim at.", Why::Silence => "Silenced.", Why::Room => "No room.", Why::Nothing | Why::Rest => return };
                self.view.note(text.into(), Tone::Bad, now);
            }
        }
    }

    fn shut(&mut self) { self.reading = None; if matches!(self.view.open, Some(Open::Note(_))) { self.view.open = None } }

    /// Opens a note of the map, and remembers on this machine that it was read.
    fn read(&mut self, i: usize, here: Spot) {
        let Some(note) = self.stage.as_ref().and_then(|s| s.map.notes.get(i)).map(|n| n.0) else { return };
        self.reading = Some(here);
        self.view.opened += 1;
        self.view.open = Some(Open::Note(note));
        if self.known.insert(note.get().id.clone()) && self.keep { shelf::write("notes", &self.known.iter().map(String::as_str).collect::<Vec<_>>().join("\n")) }
    }

    /// Builds the scene and tells the interface where everything is.
    fn fill(&mut self, painter: &mut Painter, c: &Controls, here: Spot, now: f64, dt: f32) {
        let id = self.view.id;
        let (stage, clay) = (self.stage.as_mut().unwrap(), self.clay.unwrap());
        let map = stage.map.clone();
        let eye = painter.view(&self.scene.camera);
        let silence = self.view.silence(now);
        let hour = self.view.hour(now) / 3600.0;
        let m = Moment { now, dt, hour, silence, steady: self.view.settings.steady };
        self.scene.sky = stage::sky(&map, &m);
        self.scene.sky.flash = stage.lightning(now, m.steady);
        stage.hits.clear();
        if now % 1.0 < f64::from(dt) { self.art.nearer(|| stage.sheets(here).into_iter().map(|s| s.1).collect()) }
        stage.build(&mut self.scene, &eye, id, here, &mut self.art, painter, &clay, &m);
        self.show.steady = m.steady;
        self.show.pale = stage.pale(here);
        self.show.draw(&mut self.scene, &self.crowd, &map, id, here, now, dt);
        stage.litter(&mut self.scene, &eye, &self.show, &mut self.art, painter, now);
        if let Some(f) = &mut self.fauna {
            f.live(stage, &self.crowd, here, &eye, now, dt, silence.is_some());
            f.draw(&mut self.scene, &eye, &mut self.art, painter, &m);
            for (name, at, loud) in f.calls.drain(..) { if sound::known(name) { self.show.noise(name, Some(at), loud, now) } }
        }

        self.view.notes = map.notes.iter().enumerate().filter(|(_, n)| away(here, [n.1, n.2]) < EYES).map(|(i, n)| Leaf { note: n.0, head: eye.to_screen(n.1, n.2, 0.9).into(), read: self.known.contains(&n.0.get().id), over: c.note == Some(i) }).collect();
        self.seats.clear();
        self.view.things.clear();
        let light = self.view.me.as_ref().map(|me| numbers::sheet(me).get(Stat::Light)).unwrap_or(6.0);
        let crowded = self.crowd.all.values().any(|b| b.id != id && b.moves() && away(b.at, here) < 2.2);
        stage.alarm = self.show.alarm(now);
        stage.ring += (if crowded { 0.6 } else { 0.28 } - stage.ring) * (1.0 - (-dt * 0.8).exp());
        let mut order: Vec<&Body> = self.crowd.all.values().chain(&self.crowd.fallen).collect();
        order.sort_by_key(|b| b.id);
        for b in order {
            let mine = b.id == id;
            let hold = self.show.hold.iter().find(|h| h.0 == b.id).map(|h| h.1 - 0.055);
            let lamp = match b.what { Intro::Player { .. } if mine => Some(light), Intro::Player { .. } => Some(5.0), _ => None };
            let Some((head, foot)) = stage.body(&mut self.scene, &eye, id, b, &mut self.art, painter, &clay, &m, c.over == Some(b.id) && !mine, self.view.target == Some(b.id), hold, lamp) else { continue };
            if b.left.is_some() || b.died.is_some_and(|d| now - d > 0.6) { continue }
            // Small and quick things get more room around them.
            let room = (24.0 + 26.0 * (1.0 - b.height() / 1.8).clamp(0.0, 1.0) + 24.0 * (b.speed / 6.0).min(1.0) + match b.what { Intro::Station { .. } => 60.0, Intro::Portal { .. } => 80.0, _ => b.girth() * 20.0 }) * eye.scale();
            self.seats.push(Seat { id: b.id, head, foot, room });
            let cast = b.swing.filter(|s| now < s.lands() && s.windup > 0.3 && !mine).map(|s| (s.skill, s.done(now, 1.0).min(1.0), (s.lands() - now) as f32));
            self.view.things.push(Thing { id: b.id, what: b.what.clone(), at: b.at, head, foot, life: b.life, effects: b.effects, fallen: b.died.is_some() || matches!(b.doing, Doing::Down | Doing::Dead), cast });
        }

        if let Some(b) = self.crowd.get(id) {
            self.view.face = f32::from(b.eighth()) * std::f32::consts::FRAC_PI_4;
            self.view.cast = None;
            if let Some(s) = b.swing && now < s.lands() && s.windup > 0.45 { self.view.cast = Some(Cast { label: s.skill.get().name.clone(), done: s.done(now, 1.0).min(1.0), left: (s.lands() - now) as f32 }) }
            else if matches!(b.doing, Doing::Work) && self.view.work.is_none() {
                let near = self.crowd.all.values().filter(|o| matches!(o.what, Intro::Node { .. }) || matches!(o.doing, Doing::Down)).min_by(|a, b| away(a.at, here).total_cmp(&away(b.at, here)));
                if let Some(o) = near.filter(|o| away(o.at, here) < 4.5) {
                    let hand = |n: NodeId| self.view.me.as_ref().map_or(n.get().seconds, |m| econ::make::gather_seconds(m, n));
                    let (label, whole) = match &o.what { Intro::Node { node, left, .. } => (if *left > 1 { format!("{}, {left} left", node.get().name) } else { node.get().name.clone() }, hand(*node)), Intro::Player { name, .. } => (format!("Helping {name} up"), 3.0), _ => (String::new(), 3.0) };
                    // Each piece that comes begins a new round.
                    let t = (now - b.since.max(o.since)) as f32;
                    self.view.cast = Some(Cast { label, done: (t / whole.max(0.1)).min(1.0), left: (whole - t).max(0.0) });
                }
            }
        }

        // Where the quest that is followed wants one to go.
        if let Some((quest, step, _)) = self.view.follows() && let Some(goal) = quest.get().steps.get(step as usize) && goal.map == Some(map.id) {
            let name = match &goal.goal { Goal::Reach(_, p) | Goal::Listen(_, p) | Goal::Touch(_, p) if goal.place.is_empty() => p, _ => &goal.place };
            if let Some(p) = map.place(name) {
                let at = [p.area[0] + p.area[2] / 2.0, p.area[1] + p.area[3] / 2.0];
                let k = 0.5 + 0.5 * (now * 2.2).sin() as f32;
                self.scene.marks.push(Mark { shape: Shape::Ring { radius: 0.9 + 0.12 * k }, x: at[0], y: at[1], color: [0.95, 0.66, 0.2], fill: 0.0, fade: 0.45 + 0.4 * k });
            }
        }
        let place = map.places.iter().filter(|p| !p.label.is_empty()).find(|p| within(&p.area, here[0], here[1]));
        if let Some(p) = place { if self.place != p.name { self.place = p.name.clone(); self.view.banner(p.label.clone(), String::new(), Tone::World, now) } }

        // What the whole picture feels.
        let now_life = self.view.now.life;
        let full = self.view.me.as_ref().map_or(100.0, |m| numbers::sheet(m).get(Stat::Life)).max(1.0);
        let low = (1.0 - now_life / full / 0.3).clamp(0.0, 1.0);
        let down = self.view.now.down.is_some();
        self.fallen += ((if down { 1.0 } else { 0.0 }) - self.fallen).clamp(-dt * 2.0, dt * 1.2);
        self.dark = (self.dark - dt * 1.8).max(0.0);
        if low > 0.0 && !down && now - self.beat > 1.05 - f64::from(low) * 0.35 { self.beat = now; self.show.noise("player/heartbeat", None, 0.4 + low * 0.6, now) }
        let cold = self.view.now.effects.iter().any(|e| e.effect == rules::content::Effect::Chill);
        let noise = silence.map_or(0.0, |s| if s < 0.5 || s > numbers::ELEVEN - 0.35 { 0.55 } else { 0.05 });
        self.scene.screen = paint::Screen { hurt: self.show.push, fallen: self.fallen * 0.85, cold: f32::from(u8::from(cold)) * 0.6, static_: if m.steady { 0.0 } else { noise }, dark: self.dark };
        self.ears(here, hour, silence.is_some(), now, dt);
    }

    /// What there is to hear in this picture.
    fn ears(&mut self, here: Spot, hour: f32, eleven: bool, now: f64, dt: f32) {
        let stage = self.stage.as_ref().unwrap();
        let id = self.view.id;
        let foes = self.crowd.all.values().filter(|b| b.foe() && b.speed + f32::from(u8::from(b.swing.is_some_and(|s| now - s.ends() < 4.0))) > 0.5).map(|b| (1.0 - away(b.at, here) / 13.0).max(0.0) * if matches!(b.what, Intro::Monster { boss: true, .. }) { 1.6 } else { 0.8 }).sum::<f32>();
        let to = (foes + self.show.hurt * 0.4).min(1.0);
        self.danger += (to - self.danger) * (1.0 - (-dt * if to > self.danger { 2.0 } else { 0.25 }).exp());
        let map = &stage.map;
        self.sound.scene(Mood { map: &map.id.get().id, danger: if map.id.get().kind == MapKind::Hold { self.danger * 0.3 } else { self.danger }, hour, inside: map.sky.inside, eleven });
        for (at, name) in &self.stands { let far = away(*at, here); if far < 40.0 { self.sound.around(name, far, pan(*at, here)) } }
        if map.id.get().kind == MapKind::Hold {
            let all: Vec<Spot> = self.crowd.all.values().filter(|b| b.moves() && b.alive() && b.monster().is_none() && away(b.at, here) < 9.0).map(|b| b.at).collect();
            let n = all.len() as f32;
            if n >= 3.0 { let mid = [all.iter().map(|p| p[0]).sum::<f32>() / n, all.iter().map(|p| p[1]).sum::<f32>() / n]; self.sound.around("crowd", away(mid, here), pan(mid, here)) }
        }
        let feels: Vec<Effect> = self.view.now.effects.iter().map(|e| e.effect).collect();
        for e in feels.iter().filter(|e| !self.felt.contains(e)) { let name = sound::feels(&format!("{e:?}").to_lowercase()); if !name.is_empty() { self.sound.play(name, 0.9, 0.0, 0.0, 0.03) } }
        self.felt = feels;
        for b in self.crowd.all.values() {
            let far = away(b.at, here);
            if far > 30.0 || b.died.is_some() { continue }
            if let Some(k) = b.monster() { let hum = sound::hum(&k.get().id); if !hum.is_empty() { self.sound.around(hum, far, pan(b.at, here)) } }
            if far < 14.0 && matches!(b.doing, Doing::Work) {
                let n = 1_000_000 + ((now - b.since) / 0.95) as u32;
                let at = |x: &&Body| away(x.at, b.at) < 3.2;
                if self.steps.insert(b.id, n).is_some_and(|o| o != n) {
                    let near = self.crowd.all.values().filter(at).filter_map(|x| match &x.what { Intro::Node { node, .. } => Some(crate::ears::work(&node.get().trade.get().id, &node.get().id).to_string()), Intro::Station { station } => Some(format!("craft/{}", station.get().id)), _ => None }).next();
                    if let Some(name) = near { let mine = b.id == id; self.sound.play(&name, 0.8, if mine { 0.0 } else { pan(b.at, here) }, far, 0.08) }
                }
            }
            if far > 17.0 || !b.moves() || b.speed < 0.4 { continue }
            let foot = match b.monster() { Some(k) => 0.35 + k.get().radius * 0.9, None => if b.speed > 2.6 { 1.2 } else { 0.75 } };
            let n = (b.walked.abs() / foot) as u32;
            if self.steps.insert(b.id, n).is_some_and(|o| o != n) {
                let name = match b.monster() { Some(k) => sound::tread(&k.get().id, stage.ground(b.at[0], b.at[1])), None if b.hand() && sound::known("hand/step") => "hand/step", None => sound::step(stage.ground(b.at[0], b.at[1])) };
                if !name.is_empty() { let mine = b.id == id; if mine { self.first.step(self.sound.awake() && self.sound.has(name), now) } self.sound.play(name, if mine { 0.8 } else { 0.65 }, if mine { 0.0 } else { pan(b.at, here) }, if mine { 0.0 } else { far }, 0.08) }
            }
        }
        // Someone who notices says so.
        let mut calls = vec![];
        for b in self.crowd.all.values().filter(|b| b.foe()) {
            let far = away(b.at, here);
            // The calm ones let hear of themselves now and then.
            if far < 14.0 && b.speed < 1.0 && b.died.is_none() && dt * 0.07 > rules::chance::chance((now * 60.0) as i32, b.id as i32, 5) { if let Some(k) = b.monster() { calls.push((sound::beast(&k.get().id, Beast::Idle), b.at)) } }
            if far < 9.0 && b.speed > 1.0 && self.warned.get(&b.id).is_none_or(|t| now - t > 14.0) { self.warned.insert(b.id, now); if let Some(k) = b.monster() { calls.push((sound::beast(&k.get().id, Beast::Notice), b.at)) } }
        }
        for (name, at) in calls { self.show.noise(name, Some(at), 0.8, now) }
        for (n, name, at) in self.show.beds(&self.crowd, id, here) { self.sound.bed(n, name, (1.0 - away(at, here) / 18.0).max(0.0), pan(at, here)) }
    }

    /// Plays what is due and lets the mixer go on.
    fn listen_in(&mut self, now: f64) {
        let here = self.view.at;
        let mut later = vec![];
        for n in std::mem::take(&mut self.show.noises) {
            if n.from > now { later.push(n); continue }
            let (p, far) = n.at.map_or((0.0, 0.0), |a| (pan(a, here), away(a, here)));
            self.sound.play(&n.name, n.loud, p, far, n.spread);
        }
        self.show.noises = later;
        let s = &self.view.settings;
        let v = Volumes { master: 1.0, music: s.music, effects: s.sound, ambience: s.ambience };
        if self.volumes != Some(v) { self.volumes = Some(v); self.sound.volumes(v) }
        if self.view.stage != Page::Play { self.sound.scene(Mood { map: "title", ..Mood::default() }) }
        // While there is nothing to see, more time goes into opening sounds.
        if self.dark > 0.3 || self.view.stage != Page::Play { self.sound.prepare(std::time::Duration::from_millis(10)) }
        self.sound.tick();
    }

    /// Answers the server while nothing is drawn.
    pub fn idle(&mut self, now: f64) { let now = self.time(now); self.listen(now); self.last = now }

    /// The last words anyone said near.
    pub fn said(&self) -> String { self.view.said.last().map_or(String::new(), |s| s.what.text.clone()) }
    pub fn zoom_to(&mut self, zoom: f32) { self.zoom = [zoom; 2] }
    pub fn page(&self) -> String { format!("{:?}", self.view.stage).to_lowercase() }
}

/// The token of the last session on a server.
fn token(keep: bool) -> Option<String> { if keep { shelf::read("token").filter(|t| !t.is_empty()) } else { None } }

/// Seconds since 1970.
fn unix() -> u64 {
    #[cfg(target_arch = "wasm32")]
    return (js_sys::Date::now() / 1000.0) as u64;
    #[cfg(not(target_arch = "wasm32"))]
    std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_secs())
}

/// Pixels from a point to a line between two others.
fn segment(p: [f32; 2], a: [f32; 2], b: [f32; 2]) -> f32 {
    let (dx, dy) = (b[0] - a[0], b[1] - a[1]);
    let t = (((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy).max(0.01)).clamp(0.0, 1.0);
    (p[0] - a[0] - dx * t).hypot(p[1] - a[1] - dy * t)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_foe_wins_over_the_wall_that_shows_through_it() {
        let (locker, foe, friend) = (Some((4, 7)), Some((0, 0.1, 8)), Some((1, 9)));
        assert_eq!(meant(locker, foe, false), Some(8));
        assert_eq!(meant(locker, Some((0, 0.8, 8)), false), Some(7));
        assert_eq!(meant(locker, Some((0, 0.8, 8)), true), Some(8));
        assert_eq!(meant(friend, foe, true), Some(9), "somebody who lies down is helped up between foes");
        assert_eq!(meant(None, Some((4, 0.5, 7)), false), Some(7));
    }
}

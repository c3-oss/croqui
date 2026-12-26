//! Screens and panels. Reads a [`View`] of the game and returns [`Wish`]es.
//!
//! ```text
//! let mut ui = Interface::new(&ctx);
//! // for every picture
//! for m in messages { view.hear(&m, time) }
//! view.things = …; view.at = …;
//! let out = ctx.run_ui(input, |root| wishes = ui.show(root.ctx(), &view));
//! ```

mod art;
mod book;
mod front;
mod hold;
mod hud;
mod item;
mod kit;
mod look;
mod map;
mod person;
mod read;
pub mod state;
mod world;

pub use egui;
pub use state::*;

use egui::{Color32, Id, Order, Pos2, Rect, Sense, pos2, vec2};
use kit::{C, Carry, Kit, L, Memory, rect};
use rules::content::{NoteId, QuestId, StationId};
use rules::wire::{Eid, Place, Up};
use std::collections::HashMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Panel { Bag, Character, Skills, Journal, Trades, Crew, Chart, Help, Menu, Settings, Agent, Talk, Shop, Exchange, Stalls, Stash, Intake, Mend, Respec, Board, Note }
use Panel::{Agent, Bag, Board, Character, Chart, Crew, Exchange, Help, Intake, Journal, Mend, Menu, Note, Respec, Shop, Skills, Stalls, Stash, Talk, Trades};

impl Panel {
    /// What `View::open` opens and closes.
    fn served(self) -> bool { matches!(self, Note | Talk | Shop | Exchange | Stalls | Stash | Intake | Mend | Respec | Board) }
    /// Title, size and side: 0 left, 1 right, 3 low in the middle. The middle of the window belongs to the character.
    fn shape(self) -> (&'static str, [f32; 2], u8) {
        match self {
            Bag => ("Bag", [540.0, 616.0], 1), Character => ("Character", [540.0, 744.0], 0), Skills => ("Skills", [560.0, 800.0], 1), Journal => ("Journal", [690.0, 640.0], 0), Trades => ("Crafts", [700.0, 700.0], 0), Crew => ("Crew", [420.0, 590.0], 0),
            Chart => ("Map", [1300.0, 880.0], 0), Help => ("Every key", [880.0, 512.0], 0), Menu => ("Ermo", [300.0, 430.0], 1), Panel::Settings => ("Settings", [600.0, 580.0], 0), Agent => ("Connect an agent", [560.0, 406.0], 0),
            Talk => ("", [760.0, 300.0], 3), Shop => ("For sale", [540.0, 640.0], 0), Exchange => ("Exchange", [700.0, 760.0], 0), Stalls => ("Stalls", [700.0, 700.0], 0), Stash => ("Locker", [540.0, 770.0], 0), Intake => ("The Intake", [600.0, 660.0], 0),
            Mend => ("Mending", [620.0, 560.0], 0), Respec => ("Start over", [420.0, 330.0], 0), Board => ("Work", [600.0, 600.0], 0), Note => ("", [560.0, 700.0], 0),
        }
    }
    /// The height below which the whole panel is scrolled. The others have a list inside that gives way.
    fn least(self) -> f32 { match self { Skills | Character | Talk | Note | Stash | Chart => 0.0, Exchange => 545.0, Crew => 590.0, Bag | Menu | Agent | Respec | Help | Panel::Settings => self.shape().1[1], _ => self.shape().1[1].min(480.0) } }
    fn action(self) -> Option<Action> { Some(match self { Bag => Action::Bag, Character => Action::Character, Skills => Action::Skills, Journal => Action::Journal, Trades => Action::Trades, Crew => Action::Crew, Chart => Action::Chart, Help => Action::Help, _ => return None }) }
}

/// What the interface remembers between two pictures.
#[derive(Default)]
struct State {
    open: Vec<Panel>,
    /// The last thing the server opened that was taken in, and whether it was closed here.
    opened: u32,
    front: front::Front,
    picked: Option<Place>,
    ask: Option<person::Ask>,
    exchange: hold::Trading,
    stalls: hold::Stalls,
    bench: hold::Bench,
    station: Option<StationId>,
    journal: (usize, Option<QuestId>),
    settings: usize,
    /// Fingers have the row of buttons brought out.
    more: bool,
    binding: Option<Action>,
    scale: Option<f32>,
    /// The second word of a question that wants two clicks.
    sure: bool,
    invite: String,
    /// The other character of the account that things are handed to.
    heir: Option<String>,
    refused: Option<f64>,
    chat: hud::Chat,
    slip: Option<hud::Slip>,
    /// Where the plate of the foe stood in the last picture.
    plate: Option<Rect>,
    chart: usize,
    near: f32,
    plan: Option<map::Plan>,
    heads: HashMap<Eid, (Pos2, f64)>,
    /// Where panels stand in this picture.
    shapes: Vec<(Panel, Rect)>,
    /// A panel that is being moved: which, and where its corner is.
    moving: Option<(Panel, Pos2)>,
    dark: bool,
    /// Since when the skills rest after a desk, when that was looked up, and when the desk was closed.
    dealt: Option<(f64, f64, f64)>,
    /// Where one stood when the menu opened.
    stood: [f32; 2],
    told: front::Told,
    /// What the interface covered in the last picture.
    laid: Vec<Rect>,
    /// The last note that was opened, and when.
    note: Option<(NoteId, f64)>,
    down: bool,
    /// Whether the door was that of a game without a server.
    alone: bool,
}
impl State {
    fn deals(&self) -> bool { self.open.iter().any(|p| p.served() && *p != Note) || self.station.is_some() && self.shows(Trades) }
    fn shows(&self, p: Panel) -> bool { self.open.contains(&p) }
    /// What the panels at the sides leave free of the window at some height.
    fn strip(&self, room: Rect, band: egui::Rangef) -> Rect {
        let mut r = room;
        for at in self.shapes.iter().map(|x| x.1).filter(|at| at.y_range().intersects(band)) { if at.center().x < room.center().x { r.min.x = r.min.x.max(at.right()) } else { r.max.x = r.max.x.min(at.left()) } }
        if r.width() < 120.0 { room } else { r }
    }
    /// Where the middle of something goes that is `half` as wide on each side: in the middle of the window, or as near to it as panels allow.
    fn mid(&self, room: Rect, band: egui::Rangef, half: f32) -> f32 {
        let r = self.strip(room, band).shrink2(vec2(half + 8.0, 0.0));
        if r.width() < 0.0 { r.center().x } else { room.center().x.clamp(r.left(), r.right()) }
    }
}

impl Kit<'_> {
    pub fn open(&mut self, s: &mut State, p: Panel) {
        if s.shows(p) { return }
        let side = p.shape().2;
        // One panel for each side: the new one takes the place of the old one.
        let gone: Vec<Panel> = s.open.iter().copied().filter(|o| o.shape().2 == side && !s.moved(self.view, *o)).collect();
        for g in gone { self.shut(s, g) }
        s.open.push(p);
        s.sure = false;
        self.sound(if p == Note { "page" } else { "open" });
        if matches!(p, Shop | Stash) && !s.shows(Bag) { self.open(s, Bag) }
    }
    fn shut(&mut self, s: &mut State, p: Panel) {
        if !s.shows(p) { return }
        s.open.retain(|o| *o != p);
        s.sure = false;
        self.sound("close");
        if p.served() && p != Note || p == Trades && s.station.is_some() { self.tell(Up::Close); s.station = None }
        if p == Bag { s.picked = None; s.ask = None }
    }
    fn toggle(&mut self, s: &mut State, p: Panel) { if s.shows(p) { self.shut(s, p) } else { self.open(s, p) } }
}
impl State { fn moved(&self, view: &View, p: Panel) -> bool { view.settings.places.contains_key(&format!("{p:?}")) } }

/// Below this the panels would not hold their letters.
const CLOSEST: f32 = 0.84;
/// How large the interface is in this window when the player asks for nothing else.
fn fit(ctx: &egui::Context) -> f32 {
    let size = ctx.content_rect().size() * ctx.pixels_per_point() / ctx.native_pixels_per_point().unwrap_or(1.0);
    (size.y / 1080.0).min(size.x / 1560.0).clamp(CLOSEST, 2.5)
}

/// The interface: its fonts, its pictures and what is open.
pub struct Interface { art: art::Art, mem: Memory, s: State, over: Option<Eid>, free: Option<Rect>, hot: Vec<(String, Rect)>, front: bool }

impl Interface {
    /// Installs fonts and style in the context.
    pub fn new(ctx: &egui::Context) -> Interface {
        // Names are only found once the content was read.
        rules::content();
        ctx.set_fonts(look::fonts());
        ctx.all_styles_mut(|s| {
            #[cfg(debug_assertions)]
            { s.debug.show_unaligned = false }
            s.animation_time = 0.08;
            s.interaction.selectable_labels = false;
            s.visuals = egui::Visuals::dark();
            s.visuals.selection.bg_fill = Color32::from_rgb(110, 78, 22);
            s.visuals.selection.stroke = egui::Stroke::new(1.0, look::INK);
            s.visuals.text_cursor.stroke = egui::Stroke::new(2.0, look::AMBER);
            s.visuals.panel_fill = Color32::TRANSPARENT;
        });
        ctx.options_mut(|o| o.zoom_with_keyboard = false);
        Interface { art: art::Art::default(), mem: Memory::default(), s: State { near: 1.0, ..State::default() }, over: None, free: None, hot: vec![], front: true }
    }

    /// Lays out and paints everything. Call it once a picture, inside `ctx.run_ui` or between `begin_pass` and `end_pass`.
    pub fn show(&mut self, ctx: &egui::Context, view: &View) -> Vec<Wish> {
        // The layout is drawn for 1080 points of height. Smaller windows get a smaller interface, down to a limit where words stay readable.
        ctx.set_zoom_factor(((fit(ctx) * view.settings.scale.min(2.0)).max(CLOSEST) * 100.0).round() / 100.0);

        let now = ctx.input(|i| i.time);
        let mut k = Kit { ctx, view, art: &mut self.art, mem: &mut self.mem, out: vec![], now, room: ctx.content_rect(), reading: false, laid: vec![], power: 1.0, tips: vec![], cursor: Cursor::Arrow, hot: vec![], place: String::new() };
        ctx.input(|i| for e in &i.events { match e { egui::Event::Touch { .. } => k.mem.touch = true, egui::Event::Key { .. } => k.mem.touch = false, _ => {} } });
        let s = &mut self.s;
        self.over = None;
        self.front = view.stage != Stage::Play;
        if s.alone != view.alone.is_some() { (s.alone, s.front) = (!s.alone, front::Front::default()) }
        match view.stage {
            Stage::Title => { k.title(s); s.open.retain(|p| *p == Panel::Settings) }
            Stage::People => { if view.alone.as_ref().is_some_and(|a| a.door != Door::Open) { k.gate(s) } else { k.people(s) } k.brought(); s.open.retain(|p| matches!(p, Panel::Settings | Agent)) }
            Stage::Loading => { s.open.clear(); s.chat.typing = false; k.loading(s) }
            Stage::Play if view.me.is_none() => k.loading(s),
            Stage::Play => {
                s.told.since = None;
                k.power = power(view.silence(now), view.settings.steady);
                // Whoever fights, is hurt or lies on the ground needs the gauges, whatever the hour.
                if k.power < 1.0 && k.pressed() { k.power = k.power.max(0.9) }
                let dark = view.silence(now).is_some();
                if dark != s.dark { s.dark = dark; k.sound(if dark { "power_off" } else { "power_on" }) }
                k.served(s);
                // Whoever goes on drumming answers after the talk has ended casts nothing with them, for 1.5 s at most.
                let drums = ctx.input(|i| i.events.iter().any(|e| matches!(e, egui::Event::Key { key, pressed: true, .. } if (egui::Key::Num0..=egui::Key::Num9).contains(key))));
                s.dealt = if s.deals() { Some((now, now, now)) } else { s.dealt.map(|t| (if drums && t.1 - t.0 < 0.5 && now - t.2 < 1.5 { now } else { t.0 }, now, t.2)) };
                // Whoever goes down has to see the way back, not a bag.
                let down = view.now.down.is_some();
                if down && !s.down { for p in s.open.clone() { k.shut(s, p) } s.ask = None }
                s.down = down;
                k.keys(s);
                k.reading = s.shows(Note);
                if view.settings.overlay { k.overlay(s) }
                self.over = k.over_things(s);
                k.hud(s);
            }
        }
        k.panels(s);
        k.ask(s);
        let let_go = k.show_carry();
        if let Some(Carry::Skill { from: Some(at), .. }) = let_go { k.sound("place"); k.tell(Up::Bar { at, skill: None }) }
        if let Some(Carry::Thing { from, count, stack }) = let_go {
            // Let go over the world: it falls to the ground.
            let over_nothing = ctx.pointer_latest_pos().is_some_and(|q| ctx.layer_id_at(q).is_none_or(|l| l.order == Order::Background));
            if over_nothing && matches!(from, Place::Bag(_)) && !stack.item.get().bound {
                if person::precious(&stack) { s.ask = Some(person::Ask { what: person::Asked::Drop, at: from, count, top: count, near: Rect::from_center_size(ctx.pointer_latest_pos().unwrap_or_default(), vec2(40.0, 40.0)) }) } else { k.sound("place"); k.tell(Up::Drop { at: from, count }) }
            }
        }
        if s.ask.is_some() { k.tips.clear() }
        k.show_tips();
        if k.cursor == Cursor::Arrow && self.over.is_none() && view.stage == Stage::Play && !on_surface(ctx) { k.cursor = k.world_cursor() }
        if k.cursor != k.mem.cursor { let c = k.cursor; k.mem.cursor = c; k.wish(Wish::Cursor(c)) }
        k.finish();
        let wants: Vec<Wish> = k.art.wants.drain(..).map(Wish::Fetch).collect();
        let mut out = std::mem::take(&mut k.out);
        self.hot = std::mem::take(&mut k.hot);
        s.laid = std::mem::take(&mut k.laid);
        let room = k.room;
        out.extend(wants);
        self.free = self.free_of(room, ctx.pixels_per_point());
        if view.stage != Stage::Play || !view.floats.is_empty() || !view.bubbles.is_empty() { ctx.request_repaint() }
        out
    }

    fn free_of(&self, room: Rect, k: f32) -> Option<Rect> {
        let mut r = room;
        for (p, at) in &self.s.shapes {
            if p.shape().2 > 1 { continue }
            if at.center().x < room.center().x && at.right() > room.center().x - 60.0 { r.min.x = r.min.x.max(at.right()) }
            if at.center().x > room.center().x && at.left() < room.center().x + 60.0 { r.max.x = r.max.x.min(at.left()) }
        }
        (r != room && r.width() > 120.0).then(|| Rect::from_min_max(pos2(r.min.x * k, r.min.y * k), pos2(r.max.x * k, r.max.y * k)))
    }

    /// The answer to `Wish::Fetch`: the bytes of the file, or `None` when there is no such file.
    pub fn give(&mut self, ctx: &egui::Context, path: &str, bytes: Option<&[u8]>) { self.art.give(ctx, path, bytes) }
    /// Whether every picture that was asked for has come, or is known to be missing.
    pub fn settled(&self) -> bool { self.art.settled() }
    /// Whether the pointer is on the interface or carries something of it, and the world must not hear it.
    pub fn holds_pointer(&self, ctx: &egui::Context) -> bool { self.front || self.mem.carry.is_some() || ctx.egui_is_using_pointer() || on_surface(ctx) }
    /// Whether someone is typing or choosing a key, and the world must not hear the keyboard.
    pub fn holds_keys(&self, ctx: &egui::Context) -> bool { self.front || self.s.chat.typing || self.s.binding.is_some() || self.s.ask.is_some() || ctx.text_edit_focused() || self.s.shows(Talk) }
    /// Whether one deals with somebody at a desk or a station, or did half a second ago. The keys of the skills rest then, walking does not.
    pub fn deals(&self) -> bool { self.s.deals() || self.s.dealt.is_some_and(|t| t.1 - t.0 < 0.5) }
    /// The thing whose label is under the pointer. It counts as being under the pointer in the world.
    pub fn over(&self) -> Option<Eid> { self.over }
    /// The part of the window that panels leave free, in pixels, when they reach toward the middle. The camera keeps the character in the middle of it.
    pub fn free(&self) -> Option<Rect> { self.free }
    /// What could be pressed or typed into in the last picture, in points.
    pub fn hot(&self) -> &[(String, Rect)] { &self.hot }
    /// The note that is being read. `View::open` may still name one that the player has put down.
    pub fn reading(&self) -> Option<NoteId> { self.s.note.filter(|_| self.s.shows(Note)).map(|n| n.0) }
    /// Opens or closes a panel, for tests and for whoever plays without keys.
    pub fn open(&mut self, p: Panel) { if !self.s.shows(p) { self.s.open.push(p) } }
    pub fn close_all(&mut self) { self.s.open.clear() }
}

fn on_surface(ctx: &egui::Context) -> bool { ctx.pointer_latest_pos().and_then(|p| ctx.layer_id_at(p)).is_some_and(|l| l.order != Order::Background) }

/// The light of the interface when the silence begins: it goes out, stutters, and comes back lower.
fn power(silence: Option<f32>, steady: bool) -> f32 {
    let Some(t) = silence else { return 1.0 };
    if steady { return 0.6 }
    match t { t if t < 0.09 => 0.25, t if t < 0.16 => 0.85, t if t < 0.55 => 0.0, t if t < 0.62 => 0.5, t if t < 0.74 => 0.06, t if t < 0.8 => 0.7, t if t < 0.88 => 0.2, t if t > rules::numbers::ELEVEN - 0.12 => 0.1, _ => 0.6 }
}

impl Kit<'_> {
    fn world_cursor(&self) -> Cursor {
        use rules::wire::Intro;
        let Some(t) = self.view.over.and_then(|o| self.view.thing(o)) else { return Cursor::Arrow };
        match &t.what { Intro::Monster { .. } if !t.fallen => Cursor::Attack, Intro::Npc { .. } => Cursor::Talk, Intro::Loot { .. } => Cursor::Take, Intro::Node { left, .. } if *left > 0 => Cursor::Work, Intro::Station { .. } => Cursor::Work, Intro::Portal { open, .. } => if *open { Cursor::Enter } else { Cursor::Refuse }, Intro::Player { .. } if t.fallen && t.id != self.view.id => Cursor::Raise, _ => Cursor::Arrow }
    }

    /// Opens and closes what the server opened and closed.
    fn served(&mut self, s: &mut State) {
        // Whoever walks off or speaks to somebody is done with the menu.
        if !s.shows(Menu) { s.stood = self.view.at } else if rules::dist(s.stood[0], s.stood[1], self.view.at[0], self.view.at[1]) > 1.0 { self.shut(s, Menu) }
        if s.opened != self.view.opened {
            s.opened = self.view.opened;
            if self.view.open.is_some() { s.open.retain(|p| *p != Menu) }
            let note = matches!(self.view.open, Some(Open::Note(_)));
            // The server does not see a note take the place of a desk.
            if note && s.open.iter().any(|p| p.served() && *p != Note) { self.tell(Up::Close) }
            s.open.retain(|p| !p.served());
            if !note { s.station = None }
            match &self.view.open {
                Some(Open::Talk { .. }) => { s.open.push(Talk); self.sound("page") }
                Some(Open::Desk { desk, .. }) => { let p = hold::desk(*desk); match p { Stalls => s.stalls.looked = false, Exchange => { s.exchange.search.clear(); s.exchange.count = 1 } _ => {} } self.open(s, p) }
                Some(Open::Station(st)) => { s.open.retain(|p| *p != Trades); s.station = Some(*st); s.bench.trade = None; s.bench.recipe = None; s.bench.back.clear(); s.bench.search.clear(); self.open(s, Trades) }
                Some(Open::Note(n)) => { s.note = Some((*n, self.now)); self.open(s, Note) }
                None => {}
            }
        } else if self.view.open.is_none() { self.shut(s, Note); s.open.retain(|p| !p.served()); if s.station.take().is_some() { s.open.retain(|p| *p != Trades) } }
    }

    fn keys(&mut self, s: &mut State) {
        if s.binding.is_some() || self.ctx.text_edit_focused() || s.chat.typing { return }
        let set = &self.view.settings;
        let hit: Vec<Action> = self.ctx.input(|i| Action::ALL.into_iter().filter(|a| matches!(set.key(*a), Press::Key(k) if i.key_pressed(k))).collect());
        for a in hit.into_iter().filter(|a| self.view.offers(*a)) {
            match a {
                Action::Overlay => { self.sound("page"); self.set(|s| s.overlay = !s.overlay) }
                Action::Hints => self.set(|s| s.hints = !s.hints),
                Action::Talk if s.ask.is_none() => (s.chat.typing, s.chat.focus) = (true, true),
                Action::Menu => {
                    if self.mem.carry.take().is_some() || s.ask.take().is_some() { continue }
                    let served: Vec<Panel> = s.open.clone();
                    if served.is_empty() { self.open(s, Menu) } else { for p in served { self.shut(s, p) } }
                }
                _ => if let Some(p) = [Bag, Character, Skills, Journal, Trades, Crew, Chart, Help].into_iter().find(|p| p.action() == Some(a)) { self.toggle(s, p) },
            }
        }
        for w in self.out.clone() { if let Wish::Press(a) = w { if a == Action::Help { self.toggle(s, Help); self.out.retain(|w| *w != Wish::Press(Action::Help)) } } }
    }

    fn panels(&mut self, s: &mut State) {
        s.shapes.clear();
        for p in s.open.clone() { if s.shows(p) { self.panel(s, p) } }
    }

    /// The plate of a panel: its tape, its cross, and the place where it was left.
    fn panel(&mut self, s: &mut State, which: Panel) {
        if which == Note { return self.note(s) }
        let (title, size, side) = which.shape();
        let title = match which { Trades => s.station.map_or(title, |t| &t.get().name), _ => title };
        let room = self.room;
        let play = self.view.stage == Stage::Play;
        // The vessels stay in sight, except in a window that is too low for both.
        let foot = if play && side != 3 && room.height() > 640.0 { 186.0 } else if play && side != 3 { 36.0 } else { 16.0 };
        let bare = which == Journal && self.view.me.as_deref().is_some_and(|me| book::listed(me, s.journal.0).is_empty());
        let size = if bare { [460.0, 260.0] } else { size };
        let least = if bare { 0.0 } else { which.least() };
        let size = vec2(size[0].min(room.width() - 16.0), size[1].min(room.height() - 12.0 - foot));
        // A talk grows upward with its page.
        let size = if which == Talk { vec2(size.x, self.talk_high(size.x).clamp(size.y, (room.height() - 136.0).clamp(size.y, 420.0))) } else { size };
        // The map is as wide as its picture is at this height.
        let size = if which == Chart { vec2(((size.y - 202.0) * 1.6 + 58.0).clamp(860.0, 1300.0).min(room.width() - 16.0), size.y) } else { size };
        // Beside the bag a desk takes what is left, or the bag would lie on its buttons.
        let left = room.width() - Bag.shape().1[0] - 32.0;
        let size = if matches!(which, Shop | Stash) && s.shows(Bag) && left > 360.0 { vec2(size.x.min(left), size.y) } else { size };
        let name = format!("{which:?}");
        let usual = match side {
            0 if play => pos2(room.left() + 12.0, room.top() + 10.0),
            1 => pos2(room.right() - size.x - 12.0, room.top() + 10.0),
            3 => pos2(room.center().x - size.x / 2.0, room.bottom() - size.y - 124.0),
            _ => pos2(room.center().x - size.x / 2.0, room.top() + ((room.height() - size.y) * 0.4).max(6.0)),
        };
        let left = match s.moving { Some((p, at)) if p == which => at, _ => self.view.settings.places.get(&name).map_or(usual, |p| pos2(p[0], p[1])) };
        let at = pos2(left.x.clamp(room.left() - size.x + 90.0, room.right() - 90.0), left.y.clamp(room.top(), room.bottom() - 60.0));
        let r = Rect::from_min_size(at.round(), size);
        s.shapes.push((which, r));
        self.surface(&name, Order::Foreground, r, |k, ui| {
            let p = ui.painter().clone();
            k.shade(&p, r);
            k.nine(&p, "panel", r);
            let bare = title.is_empty();
            let top = if bare { 12.0 } else { 58.0 };
            let handle = rect(r.left(), r.top(), r.width() - 48.0, if bare { 14.0 } else { 52.0 });
            let a = ui.interact(handle, Id::unique((&name, "handle")), Sense::click_and_drag());
            if a.drag_started() { s.moving = Some((which, r.min)) }
            if let Some((_, at)) = s.moving.as_mut().filter(|m| m.0 == which) {
                *at += a.drag_delta();
                if a.drag_stopped() { let (x, y) = (at.x, at.y); s.moving = None; k.set(|s| { s.places.insert(name.clone(), [x, y]); }) }
            }
            if a.double_clicked() { k.set(|s| { s.places.remove(&name); }) }
            if a.hovered() || a.dragged() { k.cursor = Cursor::Grab }
            if !bare {
                let wide = (k.width(title, look::TITLE) + 96.0).max(190.0);
                let tape = rect(r.left() + 14.0, r.top() + 10.0, wide, 44.0);
                k.nine(&p, "panel_title", tape);
                k.text(&p, tape.center() + vec2(0.0, 1.0), C, title, look::TITLE, look::INK);
            }
            if let Some(key) = which.action().map(|a| k.key(a)) { let w = k.width(key, look::TINY).max(8.0) + 11.0; k.keycap(&p, pos2(r.right() - 58.0 - w, r.top() + 22.0), key); }
            if k.knob(ui, "close", pos2(r.right() - 32.0, r.top() + 32.0), 30.0, "close", true) { k.shut(s, which) }
            let inner = if bare { Rect::from_min_max(r.min + vec2(20.0, 18.0), r.max - vec2(48.0, 18.0)) } else { Rect::from_min_max(r.min + vec2(22.0, top + 6.0), r.max - vec2(22.0, 20.0)) };
            let npc = match &k.view.open { Some(Open::Desk { npc, .. }) => *npc, _ => None };
            if let Some(n) = npc.filter(|_| which.served() && !bare) { let x = r.left() + 14.0 + (k.width(title, look::TITLE) + 96.0).max(190.0) + 14.0; k.fit(&p, Rect::from_min_max(pos2(x, r.top() + 20.0), pos2(r.right() - 60.0, r.top() + 44.0)), L, n.get().name.clone(), look::SMALL, look::DIM); }
            let rim = r.height() - inner.height();
            if r.height() + 1.0 < least { k.scroll(ui, "all", inner, |k, ui, r| { let r = Rect::from_min_size(r.min, vec2(r.width(), least - rim)); k.inside(ui, s, which, npc, r); r.height() }) } else { k.inside(ui, s, which, npc, inner) }
            if ui.rect_contains_pointer(r) && k.cursor == Cursor::Arrow { k.cursor = Cursor::Arrow }
        });
    }

    fn inside(&mut self, ui: &mut egui::Ui, s: &mut State, which: Panel, npc: Option<rules::content::NpcId>, inner: Rect) {
        match which {
            Bag => self.bag(ui, s, inner), Character => self.character(ui, inner), Skills => self.skills(ui, s, inner), Journal => self.journal(ui, s, inner), Trades => { let st = s.station; self.trades(ui, s, st, inner) }
            Crew => self.crew(ui, s, inner), Chart => self.chart(ui, s, inner), Help => self.help(ui, inner), Menu => self.menu(ui, s, inner), Panel::Settings => self.settings(ui, s, inner), Agent => self.agent(ui, s, inner),
            Talk => if let Some(Open::Talk { npc, says, answers, more }) = &self.view.open { self.talk(ui, *npc, says, answers, *more, inner) },
            Shop => self.shop(ui, s, npc, inner), Exchange => self.exchange(ui, s, inner), Stalls => self.stalls(ui, s, inner), Stash => self.stash(ui, s, inner), Intake => self.intake(ui, s, inner), Mend => self.mend(ui, inner), Respec => self.respec(ui, s, inner), Board => self.board(ui, inner), Note => {}
        }
    }
}

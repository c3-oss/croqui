//! What is on the screen while one plays: vessels, bar, map, clock, crew, target, chat, log.

use crate::kit::*;
use crate::look::*;
use crate::state::*;
use crate::{Panel, State};
use egui::{Align2, Color32, Mesh, Order, Painter, Rect, Sense, Shape, Stroke, Ui, Vec2, pos2, vec2};
use rules::content::{Effect, ItemId, MapKind, Quality, QuestId, Slot, Stat};
use rules::numbers;
use rules::wire::{Channel, Crew, Intro, Tone, Up};

/// The last thing told: when it came, where one stood, and since when it goes.
pub struct Slip { came: f64, place: [f32; 2], gone: Option<f64> }
#[derive(Default)]
pub struct Chat { pub typing: bool, pub focus: bool, pub text: String, pub on: usize, pub filter: usize }
const CHANNELS: [(Channel, &str, Color32); 4] = [(Channel::Near, "Near", INK), (Channel::Hold, "Hold", Color32::from_rgb(0xe6, 0xc0, 0x7a)), (Channel::Crew, "Crew", TEAL), (Channel::World, "World", BLUE)];
/// Nodes that one looks through; from all others one gathers.
const SEARCHED: [&str; 12] = ["car_wreck", "burnt_car", "luggage", "lost_cart", "parcel_lockers", "gutted_fridge", "sunk_kiosk", "cooler", "fallen_rack", "parcels", "clinic_ward", "fallen_server"];
/// A dark behind words over the world. It is even under them and fades out on one side: to the left if `far` is less than zero.
fn dusk(p: &Painter, r: Rect, far: f32, a: f32) {
    let mut m = Mesh::default();
    let (edge, wall) = if far < 0.0 { (r.left() - 6.0, r.right()) } else { (r.right() + 6.0, r.left()) };
    for (x, c) in [(edge + far, 0.0), (edge, 180.0), (wall, 180.0)] { for y in [r.top(), r.bottom()] { m.colored_vertex(pos2(x, y), Color32::from_black_alpha((c * a) as u8)) } }
    for i in [0, 2] { m.add_triangle(i, i + 1, i + 2); m.add_triangle(i + 1, i + 2, i + 3) }
    p.add(Shape::mesh(m));
}
/// Seconds that a banner stands.
const BANNER: f32 = 4.2;
/// The name of a place goes sooner.
const PLACE: f32 = 2.5;

/// How long the last thing told stands, in seconds.
fn stay(l: &Line) -> f32 { 9.0 + l.text.chars().count() as f32 * 0.09 }

fn channel(c: Channel) -> usize { CHANNELS.iter().position(|x| x.0 == c).unwrap_or(0) }

const GAUGE: f32 = 178.0;
impl Kit<'_> {
    /// How large the two gauges are. A phone on its side has no room to spare.
    fn ball(&self) -> f32 { if self.room.height() < 500.0 { 118.0 } else { GAUGE } }
}
const SLOT: f32 = 50.0;
const BUTTONS: [(Panel, Action, &str, &str); 9] = [
    (Panel::Bag, Action::Bag, "glyph_bag", "Bag"), (Panel::Skills, Action::Skills, "glyph_skills", "Skills"), (Panel::Character, Action::Character, "glyph_character", "Character"), (Panel::Journal, Action::Journal, "glyph_journal", "Journal"),
    (Panel::Trades, Action::Trades, "glyph_trades", "Crafts"), (Panel::Crew, Action::Crew, "glyph_crew", "Crew"), (Panel::Chart, Action::Chart, "glyph_chart", "Map"), (Panel::Help, Action::Help, "glyph_help", "Every key"), (Panel::Menu, Action::Menu, "glyph_menu", "Menu"),
];

impl<'a> Kit<'a> {
    pub fn hud(&mut self, s: &mut State) {
        let Some(me) = self.view.me.as_deref() else { return };
        let sheet = numbers::sheet(me);
        let room = self.room;
        if self.view.now.down.is_some() { self.edges(Color32::from_rgb(60, 4, 2), 1.0, 0.28); self.under().rect_filled(room, 0, Color32::from_black_alpha(90)); }
        let low = (self.view.now.life / sheet.get(Stat::Life).max(1.0)).clamp(0.0, 1.0);
        if low < 0.3 && self.view.now.down.is_none() {
            let beat = if self.view.settings.steady { 0.5 } else { 0.5 + 0.5 * (self.now as f32 * 2.4).sin() };
            // Strong for a second after a blow, a third of that while nothing happens.
            let past = self.view.hurt.map_or(9.0, |t| (self.now - t) as f32);
            let fresh = 0.33 + 0.67 * (1.0 - (past - 1.0) / 0.5).clamp(0.0, 1.0);
            self.edges(Color32::from_rgb(120, 10, 6), (0.12 + (0.3 - low) / 0.3 * 0.2) * (1.0 + 0.4 * beat) * fresh, 0.07 + 0.05 * fresh)
        }
        let ball = self.ball();
        let y = room.bottom() - ball - 2.0;
        self.vessel("gauge_life", rect(room.left() + 4.0, y, ball, ball), self.view.now.life, sheet.get(Stat::Life), "Life", sheet.get(Stat::LifeRegen));
        self.vessel("gauge_charge", rect(room.right() - ball - 4.0, y, ball, ball), self.view.now.charge, sheet.get(Stat::Charge), "Charge", sheet.get(Stat::ChargeRegen));
        let bar = self.hotbar(s);
        let row = self.buttons(s, bar);
        if self.view.settings.hints || self.mem.touch { self.keyline(s, bar) }
        self.effects(bar, row);
        self.casting(s, bar);
        let below = self.corner(s);
        let end = self.tracker(s, below);
        let crew = self.crew_plates(s);
        self.target_plate(s);
        self.chat(s, crew);
        let slip = self.found(s, bar, row);
        self.log(s, bar, row, end, slip);
        self.banners(s);
        if self.view.now.down.is_some() { self.fallen(s, me) }
        self.silence();
    }

    /// A glow from the edges of the window, `deep` as a share of its height.
    pub fn edges(&self, c: Color32, a: f32, deep: f32) {
        let r = self.room;
        let deep = r.height() * deep;
        let p = self.under();
        for (a0, b0, c0, d0) in [
            (r.left_top(), r.right_top(), r.right_top() + vec2(0.0, deep), r.left_top() + vec2(0.0, deep)), (r.right_bottom(), r.left_bottom(), r.left_bottom() - vec2(0.0, deep), r.right_bottom() - vec2(0.0, deep)),
            (r.left_bottom(), r.left_top(), r.left_top() + vec2(deep, 0.0), r.left_bottom() + vec2(deep, 0.0)), (r.right_top(), r.right_bottom(), r.right_bottom() - vec2(deep, 0.0), r.right_top() - vec2(deep, 0.0)),
        ] {
            let mut m = Mesh::default();
            for (q, t) in [(a0, 1.0), (b0, 1.0), (c0, 0.0), (d0, 0.0)] { m.colored_vertex(q, fade(c, a * t)) }
            m.add_triangle(0, 1, 2);
            m.add_triangle(0, 2, 3);
            p.add(Shape::mesh(m));
        }
    }

    fn vessel(&mut self, name: &str, r: Rect, have: f32, most: f32, title: &str, back: f32) {
        let share = (have / most.max(1.0)).clamp(0.0, 1.0);
        self.surface(name, Order::Middle, r, |k, ui| {
            let p = ui.painter().clone();
            let part = |n: &str| format!("{name}_{n}");
            let well = k.art.well(name);
            let inside = Rect::from_min_max(r.min + well.min.to_vec2() * r.size(), r.min + well.max.to_vec2() * r.size());
            if k.art.has(&part("frame")) {
                k.art.part(&p, &part("frame"), r, Color32::WHITE);
                // The fluid breathes a little.
                let wave = if k.view.settings.steady { 0.0 } else { (k.now as f32 * 1.7).sin() * 0.004 };
                let top = (well.top() + well.height() * (1.0 - share) + wave * f32::from(u8::from(share > 0.02 && share < 0.98))).clamp(well.top(), well.bottom());
                let cut = Rect::from_min_max(pos2(0.0, top), pos2(1.0, 1.0));
                k.art.cut(&p, &part("fill"), Rect::from_min_max(pos2(r.left(), r.top() + top * r.height()), r.max), cut, Color32::WHITE);
                if share > 0.01 && share < 0.99 {
                    let half = inside.width() / 2.0;
                    let d = (inside.center().y - (r.top() + top * r.height())).abs().min(half);
                    let w = (half * half - d * d).max(0.0).sqrt();
                    let tint = if name == "gauge_life" { Color32::from_rgb(255, 150, 130) } else { Color32::from_rgb(150, 255, 240) };
                    k.art.part(&p, "gauge_surface", Rect::from_center_size(pos2(inside.center().x, r.top() + top * r.height()), vec2(w * 2.0, 5.0)), fade(tint, 0.8));
                }
                k.art.part(&p, &part("glass"), r, Color32::WHITE);
            } else {
                let c = r.center();
                p.circle(c, r.width() / 2.0 - 3.0, Color32::from_rgb(20, 23, 21), Stroke::new(8.0, Color32::from_rgb(58, 64, 60)));
                let clip = p.with_clip_rect(Rect::from_min_max(pos2(r.left(), inside.bottom() - inside.height() * share), r.max));
                clip.circle_filled(c, inside.width() / 2.0, if name == "gauge_life" { Color32::from_rgb(142, 26, 18) } else { Color32::from_rgb(26, 122, 114) });
            }
            let c = if name == "gauge_life" { mix(INK, Color32::from_rgb(255, 170, 150), 0.3) } else { mix(INK, TEAL, 0.3) };
            k.over_world(&p, inside.center() + vec2(0.0, 2.0), C, format!("{}", have.max(0.0).ceil().min(most.round())), Type(Face::Figures, if r.width() < GAUGE { 27.0 } else { 34.0 }), c);
            k.over_world(&p, inside.center() + vec2(0.0, 27.0 * (r.width() / GAUGE).max(0.8)), C, format!("{}", most.round()), SMALL_FIGURE, fade(c, 0.75));
            let a = ui.interact(r, ui.scope_id().with("whole"), Sense::hover());
            if a.hovered() { k.tip(Tip::of(title, if name == "gauge_life" { "Medicine, food and rest bring it back." } else { "Runs your lamp, your gear and your skills." }).pair("Comes back each second", short(back), INK).at(r)) }
        });
    }

    fn hotbar(&mut self, s: &mut State) -> Rect {
        let me = self.view.me.as_deref();
        let Some(me) = me else { return Rect::NOTHING };
        let step = SLOT + 4.0;
        let gap = 12.0;
        let wide = 11.0 * step - 4.0 + 2.0 * gap + 36.0;
        let foot = self.room.bottom() - if self.mem.touch { 48.0 } else if self.view.settings.hints { 32.0 } else { 6.0 };
        let r = Rect::from_min_size(pos2((self.room.center().x - wide / 2.0).round(), foot - 82.0), vec2(wide, 82.0));
        self.surface("bar", Order::Middle, r, |k, ui| {
            let p = ui.painter().clone();
            k.nine(&p, "hotbar", r);
            // Experience, along the upper edge.
            let line = rect(r.left() + 18.0, r.top() + 9.0, r.width() - 36.0, 5.0);
            let need = numbers::need(me.level);
            let share = if me.level >= numbers::TOP { 1.0 } else { me.xp as f32 / need as f32 };
            k.gauge(&p, line, share, AMBER);
            for i in 1..10 { let x = line.left() + line.width() * i as f32 / 10.0; p.line_segment([pos2(x, line.top()), pos2(x, line.bottom())], Stroke::new(1.0, Color32::from_black_alpha(150))); }
            let a = ui.interact(line.expand(4.0), ui.scope_id().with("xp"), Sense::hover());
            if a.hovered() { k.tip(Tip::of(format!("Level {}", me.level), "").pair("Experience", if me.level >= numbers::TOP { "highest level".into() } else { format!("{} of {}", thousands(me.xp), thousands(need)) }, INK).at(line)) }
            let mut x = r.left() + 18.0;
            let y = r.top() + 20.0;
            let mut next = |more: f32| { let at = rect(x, y, SLOT, SLOT); x += step + more; at };
            k.belt(ui, me, next(0.0), Action::Drink);
            k.belt(ui, me, next(gap), Action::Cell);
            // The free strike sits on the left button and stays there.
            let at = next(0.0);
            let strike = me.class.get().strike;
            let a = ui.interact(at, ui.scope_id().with("strike"), Sense::hover());
            k.nine(&p, "slot_skill", at);
            k.skill_icon(&p, strike, at.shrink(5.0), Color32::WHITE);
            k.mouse(&p, at.left_top() + vec2(6.0, 4.0), 0);
            if a.hovered() { k.skill_tip(strike, at, Some("On the left button.".into())) }
            k.bar_place(ui, s, ("bar", 0), 0, next(gap));
            for i in 1..numbers::BAR { k.bar_place(ui, s, ("bar", i), i, next(0.0)) }
        });
        r
    }

    /// The best medicine or cell in the bag, and how many there are.
    fn belt(&mut self, ui: &Ui, me: &rules::Character, at: Rect, action: Action) {
        let life = action == Action::Drink;
        let best = remedy(me, &self.view.rests, life, self.now).and_then(|(i, wait)| Some((me.bag[i].as_ref()?, wait)));
        let p = ui.painter().clone();
        let a = self.spot(ui, if life { "drink" } else { "cell" }, at);
        self.nine(&p, if a.hovered() { "slot_hover" } else { "slot_skill" }, at);
        if let Some((t, wait)) = best {
            self.thing_icon(&p, t.item, at.shrink(5.0), if wait > 0.0 { Color32::from_gray(110) } else { Color32::WHITE });
            if wait > 0.0 { self.over_world(&p, at.center(), C, format!("{}", wait.ceil()), Type(Face::Figures, 24.0), INK); }
            self.over_world(&p, at.right_bottom() - vec2(6.0, 4.0), Align2::RIGHT_BOTTOM, me.holds(t.item).to_string(), SMALL_FIGURE, INK);
            if a.hovered() { let line = format!("{}: the best you carry", self.key(action)); self.thing_tip(t, at, &[(line, FAINT)]) }
        } else {
            self.text(&p, at.center() + vec2(0.0, 4.0), C, "none", TINY, FAINT);
            if a.hovered() { self.tip(Tip::of(if life { "Medicine" } else { "Warm cells" }, if life { "You carry nothing that heals." } else { "You carry no warm cell." }).at(at)) }
        }
        let key = self.key(action);
        self.keycap(&p, at.left_top() + vec2(-3.0, -5.0), key);
        if self.struck(&a) { self.wish(Wish::Press(action)) }
    }

    /// The panels, for the mouse. They stand between the bar and the right vessel, or in a row over the bar where that is too narrow.
    fn buttons(&mut self, s: &mut State, bar: Rect) -> Rect {
        let (w, h) = (38.0, 46.0);
        let from = bar.right() + 10.0;
        let to = self.room.right() - self.ball() - 8.0;
        // Fingers have a small window: the row comes when it is asked for.
        if self.mem.touch && self.low() && !s.more { return Rect::from_min_max(bar.right_top(), bar.right_top()) }
        let all: Vec<_> = BUTTONS.into_iter().filter(|b| self.view.offers(b.1)).collect();
        let across = (((to - from) / w).floor().max(0.0) as usize).min(all.len());
        let (across, r) = if across < 3 {
            let wide = all.len() as f32 * w;
            (all.len(), Rect::from_min_size(pos2(bar.right().min(to) - wide, bar.top() - h - 4.0), vec2(wide, h)))
        } else {
            let rows = all.len().div_ceil(across);
            let across = all.len().div_ceil(rows);
            (across, Rect::from_min_size(pos2(from, bar.bottom() - rows as f32 * h), vec2(across as f32 * w, rows as f32 * h)))
        };
        self.surface("buttons", Order::Middle, r, |k, ui| {
            let p = ui.painter().clone();
            for (i, (panel, action, glyph, name)) in all.into_iter().enumerate() {
                let b = rect(r.left() + (i % across) as f32 * w, r.top() + (i / across) as f32 * h, w - 3.0, h - 3.0);
                let a = k.spot(ui, name, b);
                let on = s.open.contains(&panel);
                k.nine(&p, if on || a.is_pointer_button_down_on() { "button_down" } else if a.hovered() { "button_hover" } else { "button_off" }, b);
                let ink = if on { AMBER } else if a.hovered() { INK } else { DIM };
                let key = k.key(action);
                if k.mem.touch && k.art.part(&p, glyph, Rect::from_center_size(b.center(), Vec2::splat(28.0)), ink) {} else if k.art.part(&p, glyph, Rect::from_center_size(b.center() - vec2(0.0, 7.0), Vec2::splat(24.0)), ink) { k.text(&p, b.center_bottom() - vec2(0.0, 10.5), C, key, TINY, ink); } else { k.text(&p, b.center() - vec2(0.0, 7.0), C, &name[..1], LABEL, ink); k.text(&p, b.center_bottom() - vec2(0.0, 10.5), C, key, TINY, fade(ink, 0.8)); }
                if k.new_in(panel) { p.circle(b.right_top() + vec2(-6.0, 6.0), 4.5, AMBER, Stroke::new(1.5, DARK)); }
                if a.hovered() { k.tip(Tip::new().text(name, SMALL_STRONG, INK).at(b)) }
                if a.clicked() { k.toggle(s, panel) }
            }
        });
        r
    }

    /// Whether something in a panel waits for a choice.
    fn new_in(&self, p: Panel) -> bool {
        self.view.me.as_deref().is_some_and(|m| match p { Panel::Skills => m.skill_points > 0, Panel::Character => m.points > 0, _ => false }) || p == Panel::Crew && self.view.invited.is_some()
    }
    fn news(&self) -> bool { BUTTONS.iter().any(|b| self.new_in(b.0)) }

    /// What the key for the nearest thing would do now, in words, and whether that gets somebody up.
    fn near(&self) -> Option<(String, bool)> {
        let v = self.view;
        if matches!(v.open, Some(Open::Note(_))) && self.reading { return Some(("Put it down".into(), false)) }
        let word = |t: &Thing| Some(match &t.what {
            Intro::Player { name, .. } if t.fallen && t.id != v.id => format!("Get {name} up"),
            Intro::Npc { npc } => format!("Talk to {}", npc.get().name),
            Intro::Loot { item: None, .. } => "Take the cells".into(),
            Intro::Loot { .. } => "Take it".into(),
            Intro::Node { node, left, .. } if *left > 0 => format!("{}: {}", if SEARCHED.contains(&node.get().id.as_str()) { "Search" } else { "Gather" }, node.get().name.to_lowercase()),
            Intro::Station { station } => format!("Use the {}", station.get().name.to_lowercase()),
            Intro::Portal { to, open } => if *open { format!("Go to {}", to.get().name) } else { format!("{}: closed", to.get().name) },
            _ => return None,
        });
        let near = v.near.and_then(|id| v.things.iter().find(|t| t.id == id)).and_then(|t| Some((word(t)?, t.fallen)));
        // Somebody who is down comes before everything else.
        if near.as_ref().is_some_and(|n| n.1) { return near }
        v.place.clone().or(v.note.map(|_| "Read".into())).map(|w| (w, false)).or(near)
    }

    /// One quiet line of keys on tape, along the lower edge.
    fn keyline(&mut self, s: &mut State, bar: Rect) {
        let k = |a: Action| self.key(a);
        let mut parts: Vec<(&str, String, Color32, Option<Action>)> = vec![];
        let foe = self.view.things.iter().any(|t| matches!(t.what, Intro::Monster { .. }) && !t.fallen);
        if self.view.now.down.is_some() { parts.push(("", if self.view.alone.is_some() { "You wake at home when the time is up" } else { "Wait: anyone can get you up" }.into(), RED, None)) }
        else {
            let spent = |t: &Thing| matches!(t.what, Intro::Node { left: 0, .. }) && rules::dist(t.at[0], t.at[1], self.view.at[0], self.view.at[1]) < 3.2;
            if let Some((what, _)) = self.near() { parts.push((k(Action::Use), what, AMBER, Some(Action::Use))) }
            else if self.view.things.iter().any(spent) { parts.push(("", "Nothing left here for now".into(), DIM, None)) }
            // What is held down, and what the mouse does, says nothing to fingers. For them the line is a row of buttons and always there.
            let held = !self.mem.touch;
            if held { parts.push(("left", if foe { "Strike" } else { "Walk" }.into(), DIM, None)) }
            if foe && held { parts.push(("right", "Skill".into(), DIM, None)) }
            if foe || !held { parts.push((k(Action::Roll), "Roll".into(), DIM, Some(Action::Roll))) }
            if foe && held { parts.push((k(Action::Stand), "Stand".into(), DIM, None)) }
            if held { parts.push((k(Action::Names), "Names".into(), DIM, None)) }
            if !foe || !held { parts.push((k(Action::Overlay), "Map".into(), DIM, Some(Action::Overlay))); if held { parts.push((k(Action::Bag), "Bag".into(), DIM, None)); if self.view.offers(Action::Talk) { parts.push((k(Action::Talk), "Say".into(), DIM, None)) } } }
        }
        if !self.mem.touch { parts.push((k(Action::Help), "Keys".into(), DIM, Some(Action::Help))) }
        if self.mem.touch { return self.fingers(s, bar, parts.into_iter().map(|x| (x.1, x.2, x.3)).collect()) }
        parts.push((k(Action::Hints), "Hide".into(), FAINT, Some(Action::Hints)));
        let r = rect(bar.left(), self.room.bottom() - 29.0, bar.width(), 26.0);
        let size = |k: &Self, x: &(&str, String, Color32, Option<Action>)| (match x.0 { "" => 0.0, "left" | "right" => 19.0, s => k.width(s, TINY).max(8.0) + 16.0 }) + k.width(&x.1, TINY) + 16.0;
        let mut total: f32 = parts.iter().map(|x| size(self, x)).sum();
        while total > r.width() - 16.0 && parts.len() > 3 { let gone = parts.remove(parts.len() - 3); total -= size(self, &gone) }
        self.surface("keys", Order::Middle, r, |k, ui| {
            let p = ui.painter().clone();
            k.nine(&p, "tape", r);
            let mut x = r.center().x - total / 2.0 + 8.0;
            let y = r.center().y;
            for part in &parts {
                let full = size(k, part);
                let mut lit = false;
                if let Some(act) = part.3 {
                    let name = match act { Action::Hints => "hide", Action::Help => "every", Action::Use => "use", Action::Roll => "roll", _ => "map" };
                    let a = k.spot(ui, name, Rect::from_min_max(pos2(x - 5.0, r.top()), pos2(x + full - 7.0, r.bottom())));
                    lit = a.hovered();
                    if a.clicked() { match act { Action::Hints => k.set(|s| s.hints = false), Action::Overlay => { k.sound("page"); k.set(|s| s.overlay = !s.overlay) } act => k.wish(Wish::Press(act)) } }
                }
                match part.0 { "" => {} "left" | "right" => { k.mouse(&p, pos2(x, y - 9.5), usize::from(part.0 == "right")); x += 19.0 } s => { let c = k.keycap(&p, pos2(x, y - 9.5), s); x = c.right() + 5.0 } }
                let t = k.text(&p, pos2(x, y), L, part.1.clone(), TINY, if lit { INK } else { part.2 });
                x = t.right() + 16.0;
            }
        });
    }

    /// What the line of keys offers, as wide as fingers need it.
    fn fingers(&mut self, s: &mut State, bar: Rect, mut parts: Vec<(String, Color32, Option<Action>)>) {
        if self.low() { parts.push(("More".into(), if s.more { INK } else { DIM }, Some(Action::Menu))) }
        let r = rect(bar.left(), self.room.bottom() - 46.0, bar.width(), 42.0);
        self.surface("keys", Order::Middle, r, |k, ui| {
            let p = ui.painter().clone();
            let sizes: Vec<f32> = parts.iter().map(|x| k.width(&x.0, SMALL_STRONG).clamp(60.0, 230.0) + 36.0).collect();
            let mut x = r.center().x - (sizes.iter().sum::<f32>() + 6.0 * (parts.len() as f32 - 1.0)) / 2.0;
            for ((text, color, act), wide) in parts.into_iter().zip(sizes) {
                let b = rect(x, r.top(), wide, r.height());
                k.nine(&p, "tape", b);
                x = b.right() + 6.0;
                let mut lit = false;
                if let Some(act) = act {
                    let a = k.spot(ui, match act { Action::Use => "use", Action::Roll => "roll", Action::Menu => "more", _ => "map" }, b);
                    lit = a.is_pointer_button_down_on();
                    if act == Action::Menu && !s.more && k.news() { p.circle(b.right_top() + vec2(-8.0, 6.0), 4.5, AMBER, Stroke::new(1.5, DARK)); }
                    if k.struck(&a) { if act == Action::Menu { s.more = !s.more } else if act == Action::Overlay { k.sound("page"); k.set(|s| s.overlay = !s.overlay) } else { k.wish(Wish::Press(act)) } }
                }
                k.fit(&p, b.shrink2(vec2(14.0, 0.0)), C, text, SMALL_STRONG, if lit { AMBER } else { color });
            }
        });
    }

    /// What clings to one, above the bar.
    fn effects(&mut self, bar: Rect, row: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let past = (self.now - self.view.now_at) as f32;
        let mut all: Vec<(String, String, String, bool, f32)> = self.view.now.effects.iter().filter(|e| e.left - past > 0.0).map(|e| { let (n, good) = effect(e.effect); (format!("effects/{}", word(e.effect)), n.to_string(), effect_note(e.effect).to_string(), good, e.left - past) }).collect();
        if me.weight() > numbers::sheet(me).get(Stat::Carry) { all.push(("glyph_weight".into(), "Too heavy".into(), "You walk slower with this much on your back.".into(), false, 0.0)) }
        if let Some(w) = Slot::ALL.iter().filter_map(|s| me.worn[*s as usize].as_ref()).find(|t| t.wear >= 90) { all.push(("trades/armoury".into(), if w.wear >= 100 { "Worn out".into() } else { "Nearly worn out".into() }, format!("{}: have it mended in a town.", w.name()), false, 0.0)) }
        if all.is_empty() { return }
        let size = 34.0;
        let wide = all.len() as f32 * (size + 5.0);
        let x = if row.top() < bar.top() { bar.left() + 8.0 } else { self.room.center().x - wide / 2.0 };
        let r = Rect::from_min_size(pos2(x, bar.top() - size - 24.0).round(), vec2(wide, size + 18.0));
        self.surface("effects", Order::Middle, r, |k, ui| {
            let p = ui.painter().clone();
            for (i, (icon, name, note, good, left)) in all.iter().enumerate() {
                let b = rect(r.left() + i as f32 * (size + 5.0), r.top(), size, size);
                k.effect_icon(&p, icon, name, *good, b);
                if *left > 0.0 { k.over_world(&p, pos2(b.center().x, b.bottom() + 8.0), C, if *left >= 60.0 { format!("{}m", (left / 60.0).ceil()) } else { format!("{}", left.ceil()) }, TINY, if *left < 4.0 && !good { DIM } else { INK }); }
                let a = ui.interact(b, ui.scope_id().with(i), Sense::hover());
                if a.hovered() { k.tip(Tip::new().head(name.clone(), if *good { GREEN } else { RED }, if *left > 0.0 { seconds(*left) } else { String::new() }).text(note.clone(), SMALL, DIM).at(b)) }
            }
        });
    }
    fn effect_icon(&mut self, p: &Painter, icon: &str, name: &str, good: bool, b: Rect) {
        let c = if good { GREEN } else { RED };
        p.rect_filled(b, 3, Color32::from_rgb(12, 14, 13));
        let drawn = if icon.contains('/') { self.art.icon(p, icon, b.shrink(2.0), Color32::WHITE) } else { self.art.part(p, icon, b.shrink(6.0), mix(c, INK, 0.5)) };
        if !drawn { p.rect_filled(b.shrink(2.0), 2, mix(c, DARK, 0.72)); self.text(p, b.center(), C, &name[..2.min(name.len())], LABEL, mix(c, INK, 0.5)); }
        p.rect_stroke(b, 3, Stroke::new(1.5, fade(c, 0.8)), egui::StrokeKind::Inside);
    }

    fn casting(&mut self, s: &State, bar: Rect) {
        // The bench shows its own work.
        let work = self.view.work.filter(|w| w.what.left > 0 && !s.shows(Panel::Trades)).map(|w| { let d = (w.age(self.now) / w.what.seconds.max(0.1)).min(1.0); Cast { label: format!("{}{}", w.what.recipe.get().gives.0.get().name, if w.what.left > 1 { format!(", {} left", w.what.left) } else { String::new() }), done: d, left: w.what.seconds * (1.0 - d) } });
        let Some(c) = self.view.cast.clone().or(work) else { return };
        let p = self.under();
        let mut r = Rect::from_center_size(pos2(self.room.center().x, bar.top() - 92.0), vec2(280.0, 22.0));
        for (_, at) in &s.shapes { if at.intersects(r.expand2(vec2(10.0, 24.0))) { let x = if at.center().x < self.room.center().x { at.right() + 14.0 } else { at.left() - 14.0 - r.width() }; r = r.translate(vec2(x - r.left(), 0.0)) } }
        self.over_world(&p, r.center_top() - vec2(0.0, 11.0), C, c.label, SMALL_STRONG, INK);
        self.bar(&p, "bar_xp", r, c.done);
        self.over_world(&p, r.center(), C, format!("{:.1}", c.left.max(0.0)), TINY, INK);
    }

    /// Map and clock in the upper right corner. Gives where the room below them begins.
    fn corner(&mut self, s: &mut State) -> f32 {
        let room = self.room;
        let on = self.view.settings.minimap;
        let size = if self.low() { 140.0 } else { 204.0 };
        let map = rect(room.right() - size - 8.0, room.top() + 8.0, size, size);
        if on { self.surface("small map", Order::Middle, map, |k, ui| {
            k.minimap(ui, s, map);
            if k.knob(ui, "off", map.right_top() + vec2(-15.0, 15.0), 20.0, "close", true) { k.set(|s| s.minimap = false) }
        }) }
        let dial = if on { rect(map.left() - 88.0, room.top() + 8.0, 84.0, 84.0) } else { rect(room.right() - 92.0, room.top() + 8.0, 84.0, 84.0) };
        // The clocks hold their breath as well.
        let hour = if self.view.silence(self.now).is_some() { 4.0 * 3600.0 + 600.0 } else { self.view.hour(self.now) };
        self.surface("clock", Order::Middle, dial, |k, ui| {
            let p = ui.painter().clone();
            k.dial(&p, dial, hour);
            let a = ui.interact(dial, ui.scope_id().with("dial"), Sense::click());
            if a.hovered() {
                let to = (4.0 * 3600.0 + 600.0 - hour).rem_euclid(86400.0) * numbers::DAY / 86400.0;
                let tip = Tip::of(clock(hour), if (6.0..20.0).contains(&(hour / 3600.0)) { "Day, such as it is." } else { "Night." }).pair("Until ten past four", seconds(to), AMBER);
                k.tip(if k.view.alone.is_some() { tip } else { tip.pair("People in the world", thousands(k.view.online), INK) }.at(dial));
                k.cursor = Cursor::Hand;
            }
            if a.clicked() && !on { k.set(|s| s.minimap = true) }
        });
        // Where one is, under the map.
        let p = self.under();
        let Some(m) = &self.view.map else { return if on { map.bottom() } else { dial.bottom() } };
        let foot = if on { map.bottom() } else { dial.bottom() };
        let safe = m.id.get().kind == MapKind::Hold || m.safe.iter().any(|a| rules::map::within(a, self.view.at[0], self.view.at[1]));
        let name = m.id.get().name.clone();
        let wide = self.width(&name, LABEL) + if safe { self.width("safe", SMALL) + 10.0 } else { 0.0 };
        dusk(&p, Rect::from_min_max(pos2(room.right() - 14.0 - wide, foot + 1.0), pos2(room.right(), foot + 24.0)), -44.0, 0.62);
        let t = self.over_world(&p, pos2(room.right() - 14.0, foot + 12.0), R, name, LABEL, INK);
        let u = self.over_world(&p, pos2(t.left() - 10.0, foot + 13.0), R, if safe { "safe" } else { "" }, SMALL, GREEN);
        self.laid.push(t.union(u));
        foot + 26.0
    }

    /// A face of twenty-four hours, midnight at the top, with a red mark at ten past four.
    fn dial(&mut self, p: &Painter, r: Rect, hour: f32) {
        let c = r.center();
        let round = |h: f32| { let a = h / 24.0 * std::f32::consts::TAU - std::f32::consts::FRAC_PI_2; vec2(a.cos(), a.sin()) };
        let far = r.width() / 2.0;
        if !self.art.part(p, "clock_dial", r, Color32::WHITE) {
            p.circle(c, far - 2.0, Color32::from_rgb(18, 21, 20), Stroke::new(4.0, Color32::from_rgb(66, 72, 68)));
            let mut day = Mesh::default();
            day.colored_vertex(c, Color32::from_rgb(60, 62, 56));
            for i in 0..=24 { day.colored_vertex(c + round(6.0 + i as f32 * 14.0 / 24.0) * (far - 6.0), Color32::from_rgb(78, 80, 72)) }
            for i in 1..=24 { day.add_triangle(0, i, i + 1) }
            p.add(Shape::mesh(day));
            for i in 0..24 { let d = round(i as f32); let long = if i % 6 == 0 { 8.0 } else { 4.0 }; p.line_segment([c + d * (far - 7.0), c + d * (far - 7.0 - long)], Stroke::new(if i % 6 == 0 { 2.0 } else { 1.0 }, fade(INK, if i % 6 == 0 { 0.9 } else { 0.5 }))); }
            let mark = round(4.0 + 10.0 / 60.0);
            p.line_segment([c + mark * (far - 5.0), c + mark * (far - 18.0)], Stroke::new(2.5, RED));
        }
        let d = round(hour / 3600.0);
        let n = vec2(-d.y, d.x);
        p.add(Shape::convex_polygon(vec![c + d * (far - 12.0), c + n * 2.6 - d * 6.0, c - n * 2.6 - d * 6.0], INK, Stroke::new(1.0, DARK)));
        p.circle(c, 4.0, Color32::from_rgb(120, 118, 106), Stroke::new(1.0, DARK));
        self.over_world(p, c + vec2(0.0, far * 0.46), C, clock(hour), SMALL_FIGURE, if self.view.silence(self.now).is_some() { RED } else { INK });
    }

    /// Gives back where it ends.
    fn tracker(&mut self, s: &mut State, y: f32) -> f32 {
        let y = self.who_has_work(s, y);
        let Some((q, ..)) = self.view.follows() else { return y };
        let end = self.errand(s, y, q, true);
        let Some(me) = self.view.me.as_deref().filter(|_| end > y && self.room.height() >= 700.0) else { return end };
        // Two more, those of this map and of the story first.
        let mut more: Vec<(bool, bool, QuestId)> = me.quests.iter().filter_map(|(o, p)| match p {
            rules::person::Progress::On { step, .. } if *o != q => Some((o.get().steps.get(usize::from(*step))?.map.is_some_and(|m| m != me.map), o.get().act == "work", *o)),
            _ => None,
        }).collect();
        more.sort();
        more.into_iter().take(2).fold(end, |y, (_, _, o)| self.errand(s, y, o, false))
    }

    /// One errand: the first in large, the others small. Gives back where it ends.
    fn errand(&mut self, s: &mut State, y: f32, q: QuestId, first: bool) -> f32 {
        let Some(me) = self.view.me.as_deref() else { return y };
        let Some(rules::person::Progress::On { step, .. }) = me.quests.get(&q) else { return y };
        let Some(goal) = q.get().steps.get(usize::from(*step)) else { return y };
        let (head, body, c) = if first { (LABEL, BODY, INK) } else { (SMALL_STRONG, SMALL, DIM) };
        // In a low window it makes room for whoever talks, and for what is told.
        let told = self.room.height() < 520.0 && self.view.log.iter().rev().take(30).any(|l| self.view.tells(&l.what) && l.age(self.now) < stay(&l.what));
        if self.low() && (told || s.shows(Panel::Talk)) { return y }
        let wide = 250.0;
        let mut text = goal.text.clone();
        if let Some((_, have, of)) = econ::tale::progress(me, q) { if of > 1 { text = format!("{text}\u{a0}\u{a0}{have}/{of}") } }
        let away = goal.map.filter(|m| *m != me.map).map(|m| m.get().name.clone());
        let g = self.galley(text.clone(), body, wide - 24.0);
        let r = rect(self.room.right() - wide - 8.0, y + if first { 8.0 } else { 4.0 }, wide, g.size().y + 34.0 + if away.is_some() { 20.0 } else { 0.0 });
        // A panel that reaches this far would cut the words in two.
        if s.shapes.iter().any(|(_, at)| at.intersects(r)) { return y }
        // In a fight a foe can stand behind it, and afterwards what the foe has left.
        let live = !self.fights() && !self.view.things.iter().any(|t| matches!(t.what, Intro::Loot { .. }) && r.expand(8.0).contains(self.spot_of(t.foot)));
        self.pane(&if first { "tracker".to_string() } else { format!("tracker of {}", q.get().id) }, Order::Middle, r, live, |k, ui| {
            let p = ui.painter().clone();
            let a = live.then(|| k.spot(ui, "open", r));
            let lit = a.as_ref().is_some_and(|a| a.hovered());
            dusk(&p, r.with_min_x((r.right() - 24.0 - g.size().x.max(k.width(&q.get().name, head))).min(r.right() - 80.0)), -64.0, if lit { 1.2 } else { 1.0 });
            let amber = if first || lit { AMBER } else { mix(AMBER, DIM, 0.55) };
            p.rect_filled(rect(r.right() - 3.0, r.top(), 3.0, r.height()), 0, amber);
            k.text(&p, r.right_top() + vec2(-14.0, 14.0), R, q.get().name.clone(), head, amber);
            let mut job = egui::text::LayoutJob::simple(text, body.into(), c, wide - 24.0);
            job.halign = egui::Align::RIGHT;
            let g = k.ctx.fonts_mut(|f| f.layout_job(job));
            let h = g.size().y;
            p.galley_with_override_text_color(r.right_top() + vec2(-14.0, 27.0), g.clone(), DARK);
            p.galley_with_override_text_color(r.right_top() + vec2(-14.0, 26.0), g, c);
            if let Some(m) = away { k.text(&p, pos2(r.right() - 14.0, r.top() + 36.0 + h), R, format!("in {m}"), SMALL, DIM); }
            if a.is_some_and(|a| a.clicked()) {
                if !first { k.tell(Up::Follow { quest: Some(q) }) }
                s.journal = (0, Some(q));
                k.open(s, Panel::Journal)
            }
        });
        r.bottom()
    }

    /// Above the errand: who carries the story on, while one has none of the story. Somebody without any errand hears of side work too.
    fn who_has_work(&mut self, s: &mut State, y: f32) -> f32 {
        let (Some(me), Some(m)) = (self.view.me.as_deref(), &self.view.map) else { return y };
        let open = |q: &QuestId| matches!(me.quests.get(q), Some(rules::person::Progress::On { .. }));
        if self.low() || me.quests.keys().any(|q| open(q) && q.get().act != "work") { return y }
        let idle = !me.quests.keys().any(open);
        let far = |x: f32, y: f32| rules::dist(x, y, self.view.at[0], self.view.at[1]);
        let who = m.npcs.iter().filter_map(|n| crate::hold::calls(me, n.0, self.view.unix).filter(|story| *story || idle).map(|story| (n.0, !story, far(n.1, n.2)))).min_by(|a, b| a.1.cmp(&b.1).then(a.2.total_cmp(&b.2)));
        let Some((npc, side, _)) = who else { return y };
        let mut words = vec![(format!("{} {}", npc.get().name, if side { "has work" } else { "asks for you" }), LABEL, if side { INK } else { AMBER })];
        if !side && !me.quests.is_empty() { words.push((npc.get().title.clone(), SMALL, DIM)) }
        if me.quests.is_empty() { words.push((if self.mem.touch { "Tap on whoever has a mark" } else { "Click on whoever has a mark" }.to_string(), BODY, INK)) }
        let r = rect(self.room.right() - 258.0, y + 8.0, 250.0, 8.0 + 23.0 * words.len() as f32);
        if s.shapes.iter().any(|(_, at)| at.intersects(r)) { return y }
        self.surface("news", Order::Middle, r, |k, ui| {
            let p = ui.painter().clone();
            let a = k.spot(ui, "work", r);
            let wide = words.iter().map(|w| k.width(&w.0, w.1)).fold(80.0, f32::max);
            dusk(&p, r.with_min_x(r.right() - 24.0 - wide), -64.0, if a.hovered() { 1.2 } else { 1.0 });
            p.rect_filled(rect(r.right() - 3.0, r.top(), 3.0, r.height()), 0, AMBER);
            for (n, (w, t, c)) in words.into_iter().enumerate() { k.text(&p, r.right_top() + vec2(-14.0, 15.0 + 23.0 * n as f32), R, w, t, c); }
            if a.clicked() { s.chart = 1; k.open(s, Panel::Chart) }
        });
        r.bottom()
    }

    /// Gives back where they end.
    fn crew_plates(&mut self, s: &mut State) -> f32 {
        let Some(me) = self.view.me.as_deref() else { return self.room.top() };
        let mut y = self.room.top() + 8.0;
        if self.view.alone.as_ref().is_some_and(|a| a.loose) {
            let p = self.under();
            let r = self.over_world(&p, pos2(self.room.left() + 12.0, y + 10.0), L, "This browser keeps nothing. Save to a file in the menu.", SMALL, AMBER);
            self.laid.push(r);
            y = r.bottom() + 6.0;
        }
        let mates: Vec<_> = self.view.crew.iter().filter(|m| m.name != me.name).cloned().collect();
        let p = self.under();
        for m in &mates {
            let r = rect(self.room.left() + 8.0, y, 210.0, 50.0);
            if s.shapes.iter().any(|(_, at)| at.intersects(r)) { y += 56.0; continue }
            self.laid.push(r);
            dusk(&p, Rect::from_min_max(pos2(self.room.left(), y - 4.0), pos2(r.left() + 150.0, y + 52.0)), 96.0, 0.5);
            self.badge(&p, rect(r.left(), r.top(), 46.0, 46.0), m.class, m.level, m.online);
            let near = m.map == me.map;
            let top = r.top() - if m.class.get().hand { 5.0 } else { 0.0 };
            self.over_world(&p, pos2(r.left() + 54.0, top + 13.0), L, m.name.clone(), SMALL_STRONG, if m.online { INK } else { FAINT });
            let b = rect(r.left() + 54.0, top + 25.0, 132.0, 9.0);
            let (life, charge) = if m.online { (f32::from(m.life) / 255.0, f32::from(m.charge) / 255.0) } else { (0.0, 0.0) };
            let blood = if m.life < 77 { RED } else { Color32::from_rgb(176, 50, 38) };
            if m.class.get().hand {
                self.gauge(&p, b, charge, if charge < 0.2 { AMBER } else { TEAL });
                self.gauge(&p, rect(b.left(), b.bottom() + 2.0, b.width(), 4.0), life, blood);
                if m.online && m.charge == 0 { self.over_world(&p, pos2(b.right() + 8.0, b.center().y), L, "empty", TINY, AMBER); }
            } else { self.gauge(&p, b, life, blood) }
            let b = if m.class.get().hand { b.with_max_y(b.bottom() + 6.0) } else { b };
            if m.life == 0 && m.online { self.over_world(&p, pos2(b.left(), b.bottom() + 9.0), L, "down", TINY, RED); } else if !near || !m.online { self.over_world(&p, pos2(b.left(), b.bottom() + 9.0), L, if m.online { m.map.get().name.clone() } else { "away".into() }, TINY, DIM); }
            y += 56.0;
        }
        if let Some(by) = self.view.invited.as_ref().filter(|i| i.age(self.now) < 60.0 && s.refused != Some(i.at)) {
            let r = rect(self.room.left() + 8.0, y + 4.0, 270.0, 92.0);
            // Beside a panel, never under it.
            let r = r.translate(vec2(s.strip(self.room, r.y_range()).left() - self.room.left(), 0.0));
            let (at, name) = (by.at, by.what.clone());
            self.surface("invitation", Order::Middle, r, |k, ui| {
                let p = ui.painter().clone();
                k.shade(&p, r);
                k.nine(&p, "panel_dark", r);
                k.fit(&p, rect(r.left() + 16.0, r.top() + 12.0, r.width() - 32.0, 24.0), L, format!("{name} asks you along"), STRONG, INK);
                if k.button(ui, "yes", rect(r.left() + 14.0, r.bottom() - 46.0, 118.0, 34.0), "Join", Key::Main) { k.tell(Up::Crew(Crew::Accept)); s.refused = Some(at) }
                if k.button(ui, "no", rect(r.right() - 132.0, r.bottom() - 46.0, 118.0, 34.0), "Not now", Key::Usual) { k.tell(Up::Crew(Crew::Refuse)); s.refused = Some(at) }
            });
            y += 100.0;
        }
        y
    }

    /// Whom the plate at the top is about.
    /// Whether one cannot do without the gauges now.
    pub fn pressed(&self) -> bool {
        self.view.now.down.is_some() || self.foe().is_some() || self.view.me.as_deref().is_some_and(|m| self.view.now.life < numbers::sheet(m).get(Stat::Life) * 0.95)
    }
    /// Whether one was hurt a moment ago or has a living foe at hand.
    fn fights(&self) -> bool {
        let v = self.view;
        v.hurt.is_some_and(|t| self.now - t < 6.0) || v.target.and_then(|t| v.thing(t)).is_some_and(|t| matches!(t.what, Intro::Monster { .. }) && !t.fallen && rules::dist(t.at[0], t.at[1], v.at[0], v.at[1]) < 14.0)
    }
    fn foe(&self) -> Option<&'a Thing> {
        let v = self.view;
        let foe = |t: &&Thing| matches!(t.what, Intro::Monster { .. }) && !t.fallen;
        let boss = v.things.iter().find(|t| matches!(t.what, Intro::Monster { boss: true, .. }) && !t.fallen && (t.life < 1.0 || rules::dist(t.at[0], t.at[1], v.at[0], v.at[1]) < 16.0));
        v.over.and_then(|o| v.thing(o)).filter(foe).or_else(|| v.target.and_then(|t| v.thing(t)).filter(foe)).or(boss)
    }
    fn target_plate(&mut self, s: &mut State) {
        s.plate = None;
        let Some(t) = self.foe() else { return };
        let Intro::Monster { kind, level, named, boss } = &t.what else { return };
        let k = kind.get();
        let mid = s.mid(self.room, egui::Rangef::new(self.room.top(), self.room.top() + 110.0), if *boss { 320.0 } else { 175.0 });
        let p = self.under();
        let me = self.view.me.as_ref().map_or(1, |m| m.level);
        let family = match k.family { rules::content::Family::Beast => "beast", rules::content::Family::Person => "person", rules::content::Family::Stale => "stale machine", rules::content::Family::Glass => "glass" };
        let name = named.clone().unwrap_or_else(|| k.name.clone());
        let hard = if *level > me + 3 { RED } else if *level + 6 < me { FAINT } else { DIM };
        let below = if *boss {
            let plate = Rect::from_center_size(pos2(mid, self.room.top() + 30.0), vec2(self.width(&name, TITLE) + 130.0, 48.0));
            self.nine(&p, "panel_title", plate);
            self.text(&p, plate.center() + vec2(0.0, 1.0), C, name, TITLE, INK);
            let r = Rect::from_center_size(pos2(mid, plate.bottom() + 14.0), vec2(620.0, 30.0));
            self.nine(&p, "bar_frame", r);
            let i = self.art.inner("bar_frame");
            let well = Rect::from_min_max(r.min + vec2(i[0], 7.0), r.max - vec2(i[2], 7.0));
            let fluid = if self.art.has("bar_boss") { "bar_boss" } else { "bar_life" };
            self.fluid(&p, fluid, well, t.life);
            for f in &k.phases { let x = well.left() + well.width() * f.below; if !self.art.part(&p, "phase_notch", Rect::from_center_size(pos2(x, well.center().y), vec2(5.0, 18.0)), Color32::WHITE) { p.line_segment([pos2(x, well.top() - 2.0), pos2(x, well.bottom() + 2.0)], Stroke::new(3.0, DARK)); p.line_segment([pos2(x, well.top() - 2.0), pos2(x, well.bottom() + 2.0)], Stroke::new(1.0, AMBER)); } }
            self.over_world(&p, well.center(), C, format!("{}%", (t.life * 100.0).ceil()), TINY, INK);
            self.over_world(&p, pos2(r.left() + 14.0, r.bottom() + 10.0), L, format!("Level {level}, {family}"), SMALL, hard);
            s.plate = Some(Rect::from_min_max(pos2(r.left(), plate.top()), r.max + vec2(0.0, 26.0)));
            self.laid.extend(s.plate);
            r.bottom() + 6.0
        } else {
            let r = Rect::from_center_size(pos2(mid, self.room.top() + 44.0), vec2(330.0, 24.0));
            self.veil(&p, Rect::from_min_max(r.min - vec2(-20.0, 22.0), r.max + vec2(-20.0, 14.0)), vec2(60.0, 12.0), 110.0);
            let t0 = self.over_world(&p, pos2(mid, r.top() - 13.0), C, name, LABEL, if named.is_some() { AMBER } else { INK });
            s.plate = Some(r.union(t0).with_max_y(r.bottom() + 26.0));
            self.laid.extend(s.plate);
            self.bar(&p, "bar_life", r, t.life);
            self.over_world(&p, r.center(), C, format!("{}%", (t.life * 100.0).ceil()), TINY, INK);
            self.over_world(&p, pos2(r.left() + 12.0, r.bottom() + 10.0), L, format!("Level {level}, {family}"), SMALL, hard);
            r.bottom() + 4.0
        };
        let half = if *boss { 296.0 } else { 153.0 };
        let mut x = mid + half - 22.0;
        for e in Effect::ALL { if t.effects & (1 << *e as u32) != 0 { let (n, good) = effect(*e); self.effect_icon(&p, &format!("effects/{}", word(*e)), n, good, rect(x, below, 22.0, 22.0)); x -= 26.0 } }
        if let Some((skill, done, left)) = &t.cast {
            let r = Rect::from_center_size(pos2(mid, below + 40.0), vec2(200.0, 18.0));
            self.laid.push(r);
            self.bar(&p, "bar_xp", r, *done);
            self.over_world(&p, r.center(), C, format!("{}  {left:.1}", skill.get().name), TINY, INK);
        }
    }

    fn banners(&mut self, s: &State) {
        if self.view.now.down.is_some() { return }
        // Panels lie over it: it stands in what they leave free, and in smaller letters where that is little.
        let p = self.under();
        // High, so that it does not hide what it names, and below the plate of a foe and the bar of its next blow.
        let y = self.room.top() + match self.foe().map(|t| &t.what) { Some(Intro::Monster { boss: true, .. }) => 186.0, Some(_) => 156.0, None => 120.0 };
        let band = egui::Rangef::new(y - 40.0, y + 56.0);
        let free = s.strip(self.room, band).width() - 40.0;
        let show = |k: &mut Self, title: &str, under: &str, c: Color32, age: f32, last: f32, size: f32| {
            let a = (age / 0.25).min(1.0) * ((last - age) / 0.6).clamp(0.0, 1.0);
            if a <= 0.0 { return }
            let size = size * (free / (k.width(title, Type(Face::Title, size)) + 120.0)).min(1.0);
            if size < 18.0 { return }
            let w = k.width(title, Type(Face::Title, size)) / 2.0 + 60.0 * (1.0 - (-age * 3.0).exp());
            let mid = pos2(s.mid(k.room, band, (w + 8.0).max(k.width(under, BODY) / 2.0)), y);
            let half = w.max(k.width(under, BODY) / 2.0);
            k.patch(&p, mid + vec2(0.0, size * 0.3), vec2(half * 1.7, size * 0.75 + 62.0), Color32::from_black_alpha((190.0 * a) as u8));
            k.over_world(&p, mid, C, title, Type(Face::Title, size), fade(c, a));
            for y in [-size * 0.72, size * 0.62] { p.line_segment([mid + vec2(-w, y), mid + vec2(w, y)], Stroke::new(1.0, fade(c, 0.5 * a))); }
            if !under.is_empty() { k.over_world(&p, mid + vec2(0.0, size * 0.62 + 16.0), C, under, BODY, fade(INK, a)); }
            // Names and bubbles keep off it while it can be read.
            if a > 0.4 { k.laid.push(Rect::from_center_size(mid, vec2(w * 2.0, size * 1.4)).with_max_y(mid.y + size * 0.62 + if under.is_empty() { 0.0 } else { 26.0 })) }
        };
        if let Some(b) = self.view.banners.iter().rev().find(|b| (0.0..BANNER).contains(&b.age(self.now))) { show(self, &b.what.title, &b.what.under, if b.what.tone == Tone::World { INK } else { tone(b.what.tone) }, b.age(self.now), if b.what.tone == Tone::World { PLACE } else { BANNER }, if b.what.tone == Tone::World { 34.0 } else { 42.0 }) }
    }

    fn fallen(&mut self, s: &State, me: &rules::Character) {
        let left = (self.view.now.down.unwrap_or(0.0) - (self.now - self.view.now_at) as f32).max(0.0);
        let y = self.room.top() + (self.room.height() * 0.3).max(112.0);
        let r = Rect::from_center_size(pos2(s.mid(self.room, egui::Rangef::new(y - 100.0, y + 100.0), 230.0), y), vec2(460.0, 200.0));
        self.surface("fallen", Order::Middle, r, |k, ui| {
            let p = ui.painter().clone();
            k.patch(&p, r.center(), vec2(r.width() * 0.8, r.height() * 0.8), Color32::from_black_alpha(190));
            k.over_world(&p, r.center_top() + vec2(0.0, 24.0), C, "You are down", Type(Face::Title, 56.0), Color32::from_rgb(214, 78, 58));
            k.over_world(&p, r.center_top() + vec2(0.0, 70.0), C, if k.view.alone.is_some() { "You wake at home when the time is up." } else { "Anyone can get you up while there is time." }, Type(Face::Text, 20.0), INK);
            let b = Rect::from_center_size(r.center_top() + vec2(0.0, 104.0), vec2(320.0, 22.0));
            k.bar(&p, "bar_life", b, left / numbers::DOWN);
            k.over_world(&p, b.center(), C, format!("{}", left.ceil()), TINY, INK);
            if k.button(ui, "give up", Rect::from_center_size(r.center_top() + vec2(0.0, 152.0), vec2(260.0, 42.0)), &format!("Wake in {}", me.home.get().name), Key::Usual) { k.tell(Up::GiveUp) }
            k.over_world(&p, r.center_top() + vec2(0.0, 188.0), C, "It costs a tenth of the level, and some materials stay here.", SMALL, DIM);
        });
    }

    /// A thin line that counts the eleven seconds.
    fn silence(&mut self) {
        let Some(age) = self.view.silence(self.now) else { return };
        let left = 1.0 - age / numbers::ELEVEN;
        let p = self.above("silence");
        // Below the page of whoever is down.
        let y = if self.view.now.down.is_some() { self.room.top() + (self.room.height() * 0.3).max(112.0) + 140.0 } else { self.room.top() + self.room.height() * 0.13 };
        let half = self.room.width() * 0.3;
        let mid = self.room.center().x;
        p.line_segment([pos2(mid - half, y), pos2(mid + half, y)], Stroke::new(1.0, Color32::from_white_alpha(26)));
        p.line_segment([pos2(mid - half * left, y), pos2(mid + half * left, y)], Stroke::new(2.0, Color32::from_rgb(235, 232, 222)));
        self.over_world(&p, pos2(mid, y - 20.0), C, "04:10", Type(Face::Figures, 26.0), Color32::from_rgb(240, 238, 230));
        for i in 1..11 { for d in [-1.0, 1.0] { let x = mid + d * half * i as f32 / 11.0; p.line_segment([pos2(x, y + 4.0), pos2(x, y + 8.0)], Stroke::new(1.0, Color32::from_white_alpha(70))); } }
        if let Some(voice) = self.view.eleven.as_ref().and_then(|e| e.what.clone()) {
            let shown: String = voice.chars().take((age * 26.0) as usize).collect();
            let g = self.galley(shown, Type(Face::Note, 21.0), half * 1.6);
            let r = CT.anchor_size(pos2(mid, y + 22.0), g.size());
            p.rect_filled(r.expand2(vec2(18.0, 8.0)), 2, Color32::from_black_alpha(150));
            p.galley_with_override_text_color(r.min, g, INK);
        }
    }

    /// What one finds and is told stands in the middle until one has read it and walks on. Gives back when it came, if it stands there.
    fn found(&mut self, s: &mut State, bar: Rect, row: Rect) -> Option<f64> {
        let v = self.view;
        let l = v.log.iter().rev().take(30).find(|l| v.tells(&l.what))?;
        if s.slip.as_ref().is_none_or(|x| x.came != l.at) { s.slip = Some(Slip { came: l.at, place: v.at, gone: None }) }
        let x = s.slip.as_mut()?;
        let read = 3.0 + l.what.text.chars().count() as f32 * 0.055;
        let age = l.age(self.now);
        if x.gone.is_none() && (age > 45.0 || age > read && rules::dist(x.place[0], x.place[1], v.at[0], v.at[1]) > 3.0) { x.gone = Some(self.now) }
        let a = x.gone.map_or(1.0, |t| 1.0 - (self.now - t) as f32 / 0.6).min(age / 0.3);
        if x.gone.is_some() && a <= 0.0 { return Some(l.at) }
        // Whoever fights has no eyes for it there.
        if v.now.down.is_some() || self.fights() { return None }
        // Between the chat and the lines at the right.
        let g = self.galley(l.what.text.clone(), Type(Face::Note, 21.0), (self.room.width() - 760.0).clamp(340.0, 520.0));
        let foot = bar.top().min(if row.height() > 0.0 { row.top() } else { bar.top() }) - if v.cast.is_some() || v.work.is_some() { 112.0 } else { 68.0 };
        let r = Align2::CENTER_BOTTOM.anchor_size(pos2(self.room.center().x, foot), g.size() + vec2(52.0, 26.0));
        if s.shapes.iter().any(|(_, at)| at.intersects(r)) { return None }
        self.laid.push(r);
        let mut p = self.under();
        p.set_opacity(self.power * a.max(0.0));
        self.nine(&p, "tape", r);
        p.rect_filled(rect(r.left() + 10.0, r.top() + 10.0, 3.0, r.height() - 20.0), 0, AMBER);
        self.put(&p, Align2::CENTER_CENTER.anchor_size(r.center() + vec2(4.0, 0.0), g.size()), g, INK);
        Some(l.at)
    }

    fn log(&mut self, s: &State, bar: Rect, row: Rect, top: f32, slip: Option<f64>) {
        let p = self.under();
        let right = self.room.right() - 8.0;
        let mut y = (self.room.bottom() - self.ball() - 4.0).min(bar.top() - 16.0);
        // Long lines reach over the buttons where these stand above the bar.
        if row.height() > 0.0 && row.bottom() <= bar.top() { y = y.min(row.top() - 4.0) }
        let lines: Vec<(&Dated<Line>, bool)> = self.view.log.iter().rev().take(30).map(|l| (l, self.view.tells(&l.what))).collect();
        // The last thing told stays until it can have been read twice.
        let last = lines.iter().position(|l| l.1);
        let mut shown = 0;
        for (i, (l, told)) in lines.iter().enumerate() {
            if *told && slip == Some(l.at) { continue }
            let stay = if last == Some(i) { stay(&l.what) } else { 8.0 };
            let a = ((stay - l.age(self.now)) / 1.5).clamp(0.0, 1.0);
            if a <= 0.0 || shown == 7 { continue }
            shown += 1;
            let t = if *told { Type(Face::Note, 18.0) } else { SMALL_STRONG };
            let mut job = egui::text::LayoutJob::simple(l.what.text.clone(), t.into(), Color32::PLACEHOLDER, 440.0);
            job.halign = egui::Align::RIGHT;
            let g = self.ctx.fonts_mut(|f| f.layout_job(job));
            let air = if *told { 6.0 } else { 2.0 };
            let line = Rect::from_min_max(pos2(right - 12.0 - g.size().x, y - g.size().y - air * 2.0), pos2(right, y));
            if line.top() < top || s.shapes.iter().any(|(_, at)| at.intersects(line)) { break }
            self.laid.push(line);
            dusk(&p, line, -64.0, a);
            let c = if *told { INK } else { tone(l.what.tone) };
            p.rect_filled(line.with_min_x(right - 3.0), 0, fade(if *told { AMBER } else { c }, a));
            let at = pos2(right - 12.0, line.top() + air);
            p.galley_with_override_text_color(at + vec2(0.0, 1.0), g.clone(), fade(DARK, a));
            p.galley_with_override_text_color(at, g, fade(c, a));
            y = line.top();
        }
    }

    // Chat.

    fn chat(&mut self, s: &mut State, crew: f32) {
        let t = &mut s.chat;
        let wide = (self.room.width() * 0.24).clamp(330.0, 420.0);
        // Beside the bar stands what works on one, also over a small gauge.
        let foot = self.room.bottom() - GAUGE - 12.0;
        let line = rect(self.room.left() + 10.0, foot - 34.0, wide, 34.0);
        let tall = if t.typing { 240.0 } else { 150.0 };
        let r = Rect::from_min_max(pos2(line.left(), line.top() - tall - if t.typing { 40.0 } else { 4.0 }), line.max);
        let said: Vec<&Dated<Said>> = self.view.said.iter().filter(|m| t.filter == 0 || channel(m.what.on) + 1 == t.filter).collect();
        if !t.typing {
            let p = self.under();
            let mut y = line.top() - 6.0;
            // Panels lie over the talk: it keeps to what they leave free.
            let top = s.shapes.iter().filter(|(_, at)| at.intersects(r)).map(|(_, at)| at.bottom() + if self.reading { 40.0 } else { 0.0 }).fold(r.top().max(crew), f32::max);
            for m in said.iter().rev().take(8) {
                let age = m.age(self.now);
                if age > 14.0 { break }
                let a = ((14.0 - age) / 3.0).clamp(0.0, 1.0);
                let (g, _) = self.said(&m.what, wide, a);
                y -= g.size().y + 2.0;
                if y < top { break }
                self.laid.push(Rect::from_min_size(pos2(line.left() + 4.0, y), g.size()));
                dusk(&p, Rect::from_min_max(pos2(line.left() - 4.0, y - 1.0), pos2(line.left() + 4.0 + g.size().x, y + g.size().y + 1.0)), 64.0, 0.75 * a);
                for (dx, dy) in [(-1.0, 0.0), (1.0, 0.0), (0.0, -1.0), (0.0, 1.3)] { p.galley_with_override_text_color(pos2(line.left() + 4.0 + dx, y + dy), g.clone(), fade(DARK, 0.75 * a)); }
                p.galley(pos2(line.left() + 4.0, y), g, INK);
            }
            if !self.view.offers(Action::Talk) { return }
            let b = rect(line.left(), line.top() + 6.0, 116.0, 26.0);
            self.surface("chat", Order::Middle, b, |k, ui| {
                let p = ui.painter().clone();
                let a = k.spot(ui, "talk", b);
                k.nine(&p, "tape", b);
                let key = k.key(Action::Talk);
                let c = k.keycap(&p, b.left_center() + vec2(5.0, -9.5), key);
                k.text(&p, pos2(c.right() + 7.0, b.center().y), L, "Say", TINY, if a.hovered() { INK } else { DIM });
                if a.clicked() { (t.typing, t.focus) = (true, true) }
            });
            return;
        }
        let mut close = false;
        self.surface("chat", Order::Middle, r, |k, ui| {
            let p = ui.painter().clone();
            p.rect_filled(Rect::from_min_max(r.min, line.right_top() + vec2(0.0, -2.0)), 3, Color32::from_rgba_unmultiplied(8, 10, 9, 205));
            let names = ["All", "Near", "Hold", "Crew", "World"];
            if let Some(n) = k.tabs(ui, "filter", rect(r.left(), r.top(), wide, 34.0), &names, t.filter) { t.filter = n; if n > 0 { t.on = n - 1 } t.focus = true }
            let body = Rect::from_min_max(pos2(r.left() + 10.0, r.top() + 40.0), pos2(r.right() - 6.0, line.top() - 8.0));
            k.scroll(ui, ("said", t.filter, said.len()), body, |k, ui, at| {
                let p = ui.painter().clone();
                // The newest lie at the bottom, and the window opens on them.
                let mut y = 0.0;
                let rows: Vec<_> = said.iter().rev().take(80).rev().map(|m| k.said(&m.what, at.width() - 6.0, 1.0)).collect();
                let tall: f32 = rows.iter().map(|r| r.0.size().y + 3.0).sum();
                let start = if tall < at.height() { at.top() + at.height() - tall } else { at.top() };
                for (g, links) in rows {
                    let o = pos2(at.left(), start + y);
                    let h = g.size().y;
                    for (range, item) in links {
                        let (a, b) = (g.pos_from_cursor(egui::text::CCursor::new(range.0)), g.pos_from_cursor(egui::text::CCursor::new(range.1)));
                        let hit = Rect::from_min_max(a.min, pos2(if b.top() > a.top() { g.size().x } else { b.left() }, a.bottom())).translate(o.to_vec2());
                        let h = ui.interact(hit, ui.scope_id().with(("link", y as i32, range.0)), Sense::hover());
                        if h.hovered() { k.thing_tip(&rules::person::Stack::new(item, 1), hit, &[]) }
                    }
                    p.galley(o + vec2(0.0, 1.0), g, INK);
                    y += h + 3.0;
                }
                tall.max(at.height())
            });
            let (_, name, color) = CHANNELS[t.on];
            let b = rect(line.left(), line.top(), 66.0, 34.0);
            let a = k.spot(ui, "channel", b);
            k.nine(&p, if a.hovered() { "button_hover" } else { "button" }, b);
            k.text(&p, b.center(), C, name, SMALL_STRONG, color);
            if a.clicked() { t.on = (t.on + 1) % CHANNELS.len(); t.focus = true }
            if a.hovered() { k.tip(Tip::of("Who hears it", "Near: whoever stands around. Hold: everyone in this place. Crew. World.").at(b)) }
            // The channel changes with Tab as well, before the field sees the key.
            if ui.input_mut(|i| i.consume_key(egui::Modifiers::NONE, egui::Key::Tab)) { t.on = (t.on + 1) % CHANNELS.len(); t.focus = true }
            let f = k.field(ui, "say", rect(line.left() + 70.0, line.top(), wide - 70.0, 34.0), &mut t.text, "Say something", false, 200);
            for (i, short) in ["/n ", "/h ", "/c ", "/w "].into_iter().enumerate() { if t.text.starts_with(short) { t.on = i; t.text = t.text[3..].to_string() } }
            // The key that opened the field is still down in this picture.
            let fresh = std::mem::take(&mut t.focus);
            if fresh { f.request_focus() }
            let enter = !fresh && ui.input(|i| i.key_pressed(egui::Key::Enter));
            if f.lost_focus() && enter || enter && f.has_focus() {
                let text = t.text.trim().to_string();
                if !text.is_empty() { k.tell(Up::Say { on: CHANNELS[t.on].0, text }) }
                t.text.clear();
                close = true;
            } else if !fresh && ui.input(|i| i.key_pressed(egui::Key::Escape)) || !f.has_focus() && ui.input(|i| i.pointer.any_pressed()) && !ui.rect_contains_pointer(r) { close = true }
        });
        if close { s.chat.typing = false; self.ctx.memory_mut(|m| if let Some(f) = m.focused() { m.surrender_focus(f) }) }
    }

    /// One line of talk, with things that are named in it, and where they stand in the letters.
    #[expect(clippy::type_complexity)]
    fn said(&self, m: &Said, wide: f32, a: f32) -> (std::sync::Arc<egui::Galley>, Vec<((usize, usize), ItemId)>) {
        let (_, name, color) = CHANNELS[channel(m.on)];
        let mut job = egui::text::LayoutJob::default();
        job.wrap.max_width = wide;
        let mut add = |s: &str, t: Type, c: Color32| job.append(s, 0.0, egui::TextFormat::simple(t.into(), fade(c, a)));
        if m.on != Channel::Near { add(&format!("{name}  "), TINY, mix(color, INK, 0.25)) }
        add(&format!("{}: ", m.who), SMALL_STRONG, color);
        let mut links = vec![];
        let mut rest = m.text.as_str();
        let mut at = m.who.chars().count() + 2 + if m.on == Channel::Near { 0 } else { name.chars().count() + 2 };
        while let Some(i) = rest.find("[#") {
            let Some(j) = rest[i..].find(']') else { break };
            let id = &rest[i + 2..i + j];
            add(&rest[..i], SMALL, mix(color, INK, 0.75));
            at += rest[..i].chars().count();
            let shown = ItemId::find(id).map_or(id.to_string(), |x| x.get().name.clone());
            add(&shown, SMALL_STRONG, quality(Quality::Sound));
            if let Some(x) = ItemId::find(id) { links.push(((at, at + shown.chars().count()), x)) }
            at += shown.chars().count();
            rest = &rest[i + j + 1..];
        }
        add(rest, SMALL, mix(color, INK, 0.75));
        (self.ctx.fonts_mut(|f| f.layout_job(job)), links)
    }
}

pub fn clock(hour: f32) -> String { format!("{:02}:{:02}", (hour / 3600.0) as u32 % 24, (hour / 60.0) as u32 % 60) }

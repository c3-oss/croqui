//! Before and between the maps: the door, the line of characters, the making of one, and the wait.

use crate::hud::clock;
use crate::kit::*;
use crate::look::*;
use crate::state::*;
use crate::{Panel, State};
use egui::{Color32, Mesh, Order, Painter, Rect, Sense, Shape, Stroke, Ui, pos2, vec2};
use rules::content::{ClassId, SkillId};
use rules::numbers;
use rules::wire::{Person, Up};

#[derive(Default)]
pub struct Front { pub register: bool, pub name: String, pub pass: String, pub again: String, pub sent: f64, pub picked: usize, pub making: bool, /** Whether it is asked about starting over. */ pub anew: bool, pub class: usize, pub body: u8, pub call: String, /** Whether a letter of it is being composed, such as one with an accent. */ pub composes: bool, pub forget: bool, pub asked: Option<f64>, /** The hand that is shown, whether it is being let go, and the name typed for it. */ pub hand: Option<String>, pub letting: bool, pub word: String, /** Who was sent to rest, and when. In a field it takes a hand some seconds to sit down. */ pub resting: Option<(String, f64)> }

/// What is said while a map loads: `loading` in `content/voices.json`.
#[derive(serde::Deserialize)]
struct Line { text: String, #[serde(default)] map: Option<String> }
fn lines() -> &'static [Line] {
    static ALL: std::sync::OnceLock<Vec<Line>> = std::sync::OnceLock::new();
    ALL.get_or_init(|| {
        let all: serde_json::Value = serde_json::from_str(include_str!("../../content/voices.json")).unwrap_or_default();
        all["voices"].as_array().into_iter().flatten().filter(|v| v["when"] == "loading").filter_map(|v| serde::Deserialize::deserialize(v).ok()).collect()
    })
}
/// Which lines were shown, the last one last, and since when that one stands.
#[derive(Default)]
pub struct Told { seen: Vec<usize>, shown: Option<usize>, pub since: Option<f64> }
/// The link to the game that was put away.
const BEFORE: &str = "The game from before";
/// The line about people of the save who cannot be read.
fn lacking(n: usize) -> Option<String> { (n > 0).then(|| format!("{} of your people cannot be read today. They stay in the saved game.", if n == 1 { "One".into() } else { n.to_string() })) }

impl Told {
    /// A line of the map that loads, then one for any map, and none again before the others had their turn.
    fn next(&mut self, all: &[Line], map: &str, seed: usize) -> Option<usize> {
        let own: Vec<usize> = (0..all.len()).filter(|i| all[*i].map.as_deref() == Some(map)).collect();
        let any: Vec<usize> = (0..all.len()).filter(|i| all[*i].map.is_none()).collect();
        for _ in 0..2 {
            for some in [&own, &any] {
                let left: Vec<usize> = some.iter().copied().filter(|i| !self.seen.contains(i)).collect();
                if !left.is_empty() { let n = left[seed % left.len()]; self.seen.push(n); return Some(n) }
            }
            let last = self.seen.last().copied();
            self.seen.retain(|i| Some(*i) == last || !own.contains(i) && !any.contains(i));
        }
        None
    }
}

impl Kit<'_> {
    /// A picture that covers the window, darkened by `dark`. A bare horizon stands in for it until it is here.
    fn backdrop(&mut self, p: &Painter, name: &str, dark: f32) {
        let r = self.room;
        let v = (255.0 * (1.0 - dark)) as u8;
        let here = self.art.picture(name).is_some();
        // At once if it is here from the start, softly if it arrives later.
        let come = self.ctx.animate_bool_with_time(egui::Id::unique(("backdrop", name)), here, 0.8);
        if come < 1.0 { self.horizon(p, dark) }
        let cover = |pic: &crate::art::Picture, a: f32| {
            let k = (pic.size.x / r.width()).min(pic.size.y / r.height());
            let uv = vec2(k * r.width() / pic.size.x, k * r.height() / pic.size.y);
            p.image(pic.texture.id(), r, Rect::from_min_size(pos2((1.0 - uv.x) / 2.0, (1.0 - uv.y) / 2.0), uv), Color32::from_gray(v).gamma_multiply(a));
        };
        // A small picture that came first lies under the sharp one until that covers it.
        let sharp = self.ctx.animate_bool_with_time(egui::Id::unique(("sharp", name)), self.art.before.contains_key(name), 0.8);
        if sharp >= 1.0 { self.art.before.remove(name); }
        let small = self.art.before.get(name).map(|b| cover(b, come)).is_some();
        if let Some(pic) = self.art.picture(name) { cover(pic, if small { sharp } else { come }) }
    }
    fn horizon(&self, p: &Painter, dark: f32) {
        let r = self.room;
        let l = 1.0 - dark;
        let sky = |t: f32| mix(Color32::from_rgb(13, 18, 19), Color32::from_rgb(58, 50, 38), t).gamma_multiply(1.0).lerp_to_gamma(Color32::BLACK, 1.0 - l);
        let far = r.top() + r.height() * 0.68;
        let mut m = Mesh::default();
        for (y, c) in [(r.top(), sky(0.0)), (r.top() + r.height() * 0.4, sky(0.25)), (far, sky(1.0)), (far + 1.0, Color32::from_rgb(9, 11, 10)), (r.bottom(), Color32::from_rgb(5, 6, 6))] { m.colored_vertex(pos2(r.left(), y), c); m.colored_vertex(pos2(r.right(), y), c) }
        for i in 0..4u32 { m.add_triangle(i * 2, i * 2 + 1, i * 2 + 2); m.add_triangle(i * 2 + 1, i * 2 + 2, i * 2 + 3) }
        p.add(Shape::mesh(m));
        // Pylons that carry nothing.
        let ink = Color32::from_rgb(10, 12, 12);
        let mut last = None;
        for i in 0..5 {
            let (x, h) = (r.left() + r.width() * (0.42 + i as f32 * 0.15), r.height() * (0.34 - i as f32 * 0.045));
            let at = |a: f32, b: f32| pos2(x + a * h, far - b * h);
            for l in [[at(-0.12, 0.0), at(-0.02, 1.0)], [at(0.12, 0.0), at(0.02, 1.0)], [at(-0.2, 0.72), at(0.2, 0.72)], [at(-0.15, 0.86), at(0.15, 0.86)], [at(-0.1, 0.2), at(0.07, 0.5)], [at(0.1, 0.2), at(-0.07, 0.5)], [at(-0.07, 0.5), at(0.05, 0.72)], [at(0.07, 0.5), at(-0.05, 0.72)]] { p.line_segment(l, Stroke::new((h * 0.012).max(1.0), ink)); }
            if let Some(b) = last { let a = at(-0.2, 0.72); let b: egui::Pos2 = b; p.add(Shape::line((0..=14).map(|i| { let t = i as f32 / 14.0; pos2(b.x + (a.x - b.x) * t, b.y + (a.y - b.y) * t + (t * (1.0 - t)) * h * 0.4) }).collect(), Stroke::new(1.0, ink))); }
            last = Some(at(0.2, 0.72));
        }
    }

    fn cover<T>(&mut self, name: &str, draw: impl FnOnce(&mut Self, &mut Ui) -> T) -> T { let r = self.room; self.surface(name, Order::Background, r, draw) }

    /// A link that can be read over a picture.
    fn quiet(&mut self, ui: &mut Ui, name: &str, at: egui::Pos2, align: egui::Align2, words: &str, t: Type) -> bool { self.over_world(ui.painter(), at, align, words, t, DIM); self.link(ui, name, at, align, words, t, DIM) }
    /// Whether things stand one above another that otherwise stand side by side.
    fn thin(&self) -> bool { self.room.width() < 820.0 }

    fn door_knobs(&mut self, ui: &mut Ui, s: &mut State) {
        let r = self.room;
        let mut x = r.right() - 24.0 - 120.0;
        if self.view.can_quit { if self.button(ui, "quit", rect(x, r.bottom() - 60.0, 120.0, 36.0), "Leave", Key::Usual) { self.wish(Wish::Quit) } x -= 130.0; }
        if self.button(ui, "settings", rect(x, r.bottom() - 60.0, 120.0, 36.0), "Settings", Key::Usual) { self.toggle(s, Panel::Settings) }
        if self.quiet(ui, "credits", pos2(x - 16.0, r.bottom() - 42.0), R, "Credits", SMALL) { self.wish(Wish::Credits) }
    }

    pub fn title(&mut self, s: &mut State) {
        let r = self.room;
        // Who is here is known in a moment.
        if self.view.alone.is_some() { return self.cover("title", |k, ui| { k.backdrop(ui.painter(), "ui/title", 0.62); k.door_knobs(ui, s) }) }
        self.cover("title", |k, ui| {
            let p = ui.painter().clone();
            k.backdrop(&p, "ui/title", 0.0);
            let f = &mut s.front;
            let tall = if f.register { 312.0 } else { 262.0 } + if matches!(k.view.link, Link::Lost(_)) { 14.0 } else { 0.0 };
            let mid = r.left() + (r.width() * 0.2).max(230.0);
            // A low window has the form beside the name.
            let low = r.height() < 176.0 + tall + 150.0;
            let top = r.top() + if low { r.height() * 0.5 - 80.0 } else { (r.height() * 0.2).min(r.height() - 250.0 - tall) };
            if let Some(l) = k.art.picture("ui/logo") { let h = 150.0; let w = h * l.size.x / l.size.y; p.image(l.texture.id(), Rect::from_center_size(pos2(mid, top + 40.0), vec2(w, h)), Rect::from_min_max(pos2(0.0, 0.0), pos2(1.0, 1.0)), Color32::WHITE); } else {
                k.over_world(&p, pos2(mid, top + 30.0), C, "ERMO", Type(Face::Title, 168.0), INK);
            }
            k.over_world(&p, pos2(mid, top + 132.0), C, "Everything past the last lamp", Type(Face::Note, 22.0), DIM);
            let form = if low { Rect::from_min_size(pos2((mid + 230.0).max(r.right() - r.width() * 0.3 - 190.0).min(r.right() - 390.0), r.top() + ((r.height() - 64.0 - tall) / 2.0).max(6.0)), vec2(380.0, tall)) } else { Rect::from_min_size(pos2(mid - 190.0, top + 176.0), vec2(380.0, tall)) };
            k.shade(&p, form);
            k.nine(&p, "panel", form);
            let mut c = Cut(form.shrink2(vec2(26.0, 22.0)));
            if k.view.remembered || k.view.link == Link::Dialing {
                let t = if k.view.remembered { "Opening your session" } else { "Calling the hold" };
                k.text(&p, form.center() - vec2(0.0, 12.0), C, t, HEAD, INK);
                let n = (k.now * 2.0) as usize % 4;
                for i in 0..3 { p.circle_filled(form.center() + vec2(i as f32 * 16.0 - 16.0, 22.0), 3.5, if i < n { AMBER } else { Color32::from_gray(52) }); }
                if let Link::Lost(w) = &k.view.link { k.para(&p, pos2(form.left() + 26.0, form.center().y + 36.0), form.width() - 52.0, w.clone(), SMALL, RED); }
                if k.view.remembered && k.link(ui, "other", form.center_bottom() - vec2(0.0, 30.0), C, "Use another account", SMALL, DIM) { k.wish(Wish::Forget) }
            } else {
                let tabs = c.top(36.0);
                if let Some(n) = k.tabs(ui, "tabs", tabs, &["Sign in", "New account"], usize::from(f.register)) { f.register = n == 1; f.sent = 0.0 }
                c.top(12.0);
                let first = k.field(ui, "account", c.top(36.0), &mut f.name, if f.register { "Account, 3 letters or more" } else { "Account" }, false, 16);
                c.top(8.0);
                let pass = k.field(ui, "pass", c.top(36.0), &mut f.pass, if f.register { "Password, 8 characters or more" } else { "Password" }, true, 64);
                let mut last = pass.clone();
                if f.register { c.top(8.0); last = k.field(ui, "again", c.top(36.0), &mut f.again, "The password again", true, 64) }
                if f.name.is_empty() && f.sent == 0.0 && ui.memory(|m| m.focused().is_none()) { first.request_focus(); f.sent = -1.0 }
                let enter = ui.input(|i| i.key_pressed(egui::Key::Enter));
                if first.lost_focus() && enter { pass.request_focus() }
                let same = !f.register || f.again == f.pass;
                let lost = if let Link::Lost(w) = &k.view.link { Some(w.clone()) } else { None };
                let ready = lost.is_none() && f.name.trim().len() > 1 && f.pass.len() > 3 && same;
                c.top(12.0);
                let go = c.top(40.0);
                let waiting = f.sent > 0.0 && k.now - f.sent < 6.0 && k.view.refused.as_ref().is_none_or(|w| w.at < f.sent);
                if k.button(ui, "go", go, if waiting { "One moment" } else if f.register { "Create account" } else { "Sign in" }, if ready && !waiting { Key::Main } else { Key::Off }) || ready && !waiting && last.lost_focus() && enter {
                    f.sent = k.now;
                    let (name, pass) = (f.name.trim().to_string(), f.pass.clone());
                    k.tell(if f.register { Up::Register { name, pass } } else { Up::Login { name, pass } });
                }
                let why = if f.register && !f.again.is_empty() && !same { Some("The two passwords differ.".to_string()) } else { k.view.refused.as_ref().filter(|w| w.age(k.now) < 12.0 || f.sent > 0.0 && w.at >= f.sent).map(|w| w.what.clone()) };
                if let Some(w) = lost { k.para(&p, pos2(form.left() + 26.0, form.bottom() - 66.0), form.width() - 52.0, w, SMALL, RED); }
                else if let Some(w) = why { k.fit(&p, rect(form.left() + 26.0, form.bottom() - 50.0, form.width() - 52.0, 22.0), C, w, SMALL, RED); }
            }
            let (at, side) = if low { (pos2(r.left() + 24.0, r.bottom() - 72.0), L) } else if form.bottom() + 24.0 > r.bottom() - 70.0 { (form.right_bottom() + vec2(20.0, -16.0), L) } else { (form.center_bottom() + vec2(0.0, 24.0), C) };
            if k.view.can_alone && k.quiet(ui, "alone", at, side, "Play alone in this browser", BODY) { k.wish(Wish::Alone(true)) }
            let foot = pos2(r.left() + 24.0, r.bottom() - 42.0);
            let (c, t) = match &k.view.link { Link::On => (GREEN, if k.view.online == 1 { "One person out there".to_string() } else { format!("{} people out there", thousands(k.view.online)) }), Link::Dialing => (AMBER, "Calling".into()), Link::Lost(w) => (RED, w.clone()) };
            p.circle(foot, 5.0, c, Stroke::new(2.0, fade(c, 0.3)));
            k.over_world(&p, foot + vec2(14.0, 0.0), L, t, SMALL, DIM);
            k.door_knobs(ui, s);
        });
    }

    pub fn people(&mut self, s: &mut State) {
        if s.front.making || self.view.people.iter().all(|x| x.class.get().hand) { return self.maker(s) }
        let all = self.room;
        // People stand on the left and hands are listed on the right, or below them in a window that stands.
        let upright = all.height() > all.width() * 1.1;
        let shelf = if upright { Rect::from_min_max(pos2(all.left() + 24.0, all.top() + all.height() * 0.6), pos2(all.right() - 24.0, all.bottom() - 84.0)) } else { Rect::from_min_max(pos2(all.right() - 424.0, all.top() + 24.0), pos2(all.right() - 24.0, all.bottom() - 84.0)) };
        let alone = self.view.alone.as_ref();
        // Without a server there are no hands.
        let r = if alone.is_some() { all } else if upright { all.with_max_y(shelf.top()) } else { all.with_max_x(shelf.left()) };
        let waits = alone.is_some_and(|a| a.waits);
        let lift = if alone.is_some() && self.thin() { 120.0 + self.more_tall() } else { 0.0 };
        self.cover("people", |k, ui| {
            let p = ui.painter().clone();
            k.backdrop(&p, "ui/title", 0.62);
            let mut shade = Mesh::default();
            for (y, a) in [(r.top(), 120u8), (r.top() + r.height() * 0.3, 20), (r.top() + r.height() * 0.62, 90), (all.bottom(), 235)] { shade.colored_vertex(pos2(r.left(), y), Color32::from_black_alpha(a)); shade.colored_vertex(pos2(all.right(), y), Color32::from_black_alpha(a)) }
            for i in 0..3u32 { shade.add_triangle(i * 2, i * 2 + 1, i * 2 + 2); shade.add_triangle(i * 2 + 1, i * 2 + 2, i * 2 + 3) }
            p.add(Shape::mesh(shade));
            let view = k.view;
            let (hands, list): (Vec<&Person>, Vec<&Person>) = view.people.iter().partition(|x| x.class.get().hand);
            // Keys belong to a field or a panel first.
            let keys = !ui.ctx().text_edit_focused() && s.open.is_empty();
            let places = (list.len() + 1).min(numbers::PEOPLE).max(list.len());
            let wide = ((r.width() - 120.0) / places as f32).min(330.0);
            let x0 = r.center().x - wide * places as f32 / 2.0;
            let low = k.low();
            let (top, tall) = if low { (r.top() + 80.0, r.height() - 80.0 - 194.0 - lift) } else { (r.top() + r.height() * 0.21, (r.height() * 0.42).min(r.height() * 0.79 - 247.0 - lift)) };
            let f = &mut s.front;
            f.picked = f.picked.min(list.len().saturating_sub(1));
            let place = |i: usize| rect(x0 + i as f32 * wide, top, wide, tall);
            // Everyone is as tall as the one who has the least room.
            let high = list.iter().enumerate().map(|(i, who)| k.stance(who.class, who.body, place(i), f32::INFINITY).1).fold(f32::INFINITY, f32::min);
            for (i, who) in list.iter().enumerate().take(places) {
                let b = rect(x0 + i as f32 * wide, top, wide, tall + 84.0);
                let a = k.spot(ui, ("person", i), b);
                let on = f.picked == i;
                if on {
                    // A lamp above the one who is chosen.
                    let c = pos2(k.stance(who.class, who.body, place(i), high).0.x, top + tall * 0.93);
                    let warm = |a: f32| Color32::from_rgba_unmultiplied(240, 196, 116, a as u8);
                    k.patch(&p, c, vec2(wide * 0.62, wide * 0.17), warm(92.0));
                    // The beam is brightest along its middle and gone at its edges.
                    let lamp = pos2(c.x, (top - if low { 14.0 } else { 40.0 }).max(c.y - high * 1.45));
                    let mut m = Mesh::default();
                    let across = [(-1.0, 0.0), (-0.55, 0.62), (0.0, 1.0), (0.55, 0.62), (1.0, 0.0)];
                    let down = [(0.0, 9.0, 74.0), (0.2, wide * 0.16, 40.0), (0.5, wide * 0.32, 20.0), (1.0, wide * 0.56, 5.0)];
                    for (y, half, a) in down { for (x, b) in across { m.colored_vertex(pos2(c.x + half * x, lamp.y + (c.y - lamp.y) * y), warm(a * b)) } }
                    for row in 0..3u32 { for col in 0..4u32 { let n = row * 5 + col; if col < 2 { m.add_triangle(n, n + 1, n + 6); m.add_triangle(n, n + 6, n + 5) } else { m.add_triangle(n, n + 1, n + 5); m.add_triangle(n + 1, n + 5, n + 6) } } }
                    p.rect_filled(Rect::from_center_size(lamp - vec2(0.0, 3.0), vec2(26.0, 6.0)), 2, Color32::from_rgb(52, 50, 44));
                    p.rect_filled(Rect::from_center_size(lamp + vec2(0.0, 1.0), vec2(18.0, 3.0)), 1, Color32::from_rgb(250, 222, 160));
                    p.add(Shape::mesh(m));
                }
                k.stand(&p, who.class, who.body, place(i), high, if on { 1.0 } else if a.hovered() { 0.8 } else { 0.6 });
                let y = top + tall + 36.0;
                let accent = hex(&who.class.get().accent);
                let letters = k.shrunk(&who.name, Type(Face::Label, if on { 26.0 } else { 22.0 }), wide - 10.0);
                k.over_world(&p, pos2(b.center().x, y), C, who.name.clone(), letters, if on { INK } else { DIM });
                k.over_world(&p, pos2(b.center().x, y + 24.0), C, format!("{}, level {}", who.class.get().name, who.level), SMALL_STRONG, mix(accent, if on { INK } else { FAINT }, 0.35));
                k.over_world(&p, pos2(b.center().x, y + 44.0), C, format!("in {}", who.map.get().name), SMALL, DIM);
                if a.clicked() { k.sound("press"); f.picked = i; f.forget = false }
                if a.double_clicked() && !waits { k.tell(Up::Enter { name: who.name.clone() }) }
            }
            if list.len() < numbers::PEOPLE {
                let b = rect(x0 + (places - 1) as f32 * wide, top, wide, tall + 84.0);
                let a = k.spot(ui, "new", b);
                let c = pos2(b.center().x, top + tall * 0.55);
                let ink = if a.hovered() { AMBER } else { FAINT };
                p.add(Shape::dashed_line(&(0..=60).map(|i| { let a = i as f32 / 60.0 * std::f32::consts::TAU; c + vec2(a.cos(), a.sin()) * 38.0 }).collect::<Vec<_>>(), Stroke::new(2.0, ink), 7.0, 6.0));
                for d in [vec2(13.0, 0.0), vec2(0.0, 13.0)] { p.line_segment([c - d, c + d], Stroke::new(3.0, ink)); }
                k.over_world(&p, pos2(b.center().x, top + tall + 36.0), C, "Someone new", Type(Face::Label, 22.0), if a.hovered() { INK } else { DIM });
                if a.clicked() { k.sound("press"); f.making = true; f.asked = None }
            }
            // Over the figures: an antenna reaches up to the title.
            k.over_world(&p, pos2(r.center().x, r.top() + if low { 36.0 } else { 60.0 }), C, "Who walks tonight?", Type(Face::Title, if low { 36.0 } else { 44.0 }), INK);
            let who = list[f.picked];
            let y = r.bottom() - lift - if low { 42.0 } else { 118.0 };
            let (has, forget) = if low { ((pos2(r.center().x - 12.0, y - 46.0), R), (pos2(r.center().x + 12.0, y - 46.0), L)) } else { ((pos2(r.center().x, y + 44.0), C), (pos2(r.center().x, y + 74.0), C)) };
            if k.button(ui, "enter", Rect::from_center_size(pos2(r.center().x, y), vec2(280.0, if low { 44.0 } else { 50.0 })), &if waits { "One moment".into() } else { format!("Walk as {}", who.name) }, if waits { Key::Off } else { Key::Main }) || keys && !waits && ui.input(|i| i.key_pressed(egui::Key::Enter)) { k.tell(Up::Enter { name: who.name.clone() }) }
            if keys && ui.input(|i| i.key_pressed(egui::Key::ArrowLeft)) { f.picked = f.picked.saturating_sub(1) }
            if keys && ui.input(|i| i.key_pressed(egui::Key::ArrowRight)) { f.picked = (f.picked + 1).min(list.len() - 1) }
            k.over_world(&p, has.0, has.1, format!("{}. Played for {}.", cells(who.cells), match who.played / 3600 { 0 => "less than an hour".into(), 1 => "an hour".into(), h => format!("{} hours", thousands(h)) }), SMALL, DIM);
            if k.link(ui, "forget", forget.0, forget.1, "Forget this one", SMALL, FAINT) { (f.forget, f.letting) = (!f.forget, false); f.word.clear() }
            if alone.is_some() { k.keepers(ui, true) }
            else if k.button(ui, "out", rect(all.left() + 24.0, all.bottom() - 60.0, 120.0, 36.0), "Sign out", Key::Usual) { k.wish(Wish::Forget); k.tell(Up::Logout) }
            k.refusal(&p, pos2(r.center().x, y - if low { 70.0 } else { 44.0 }));
            if alone.is_none() { k.shelf(ui, s, &hands, shelf) }
            k.door_knobs(ui, s);
            let f = &mut s.front;
            if f.forget {
                let plate = Rect::from_center_size(pos2(r.center().x, y - if low { 145.0 } else { 175.0 }), vec2(400.0, 250.0));
                // Nothing under the question can be pressed.
                ui.interact(plate, ui.scope_id().with("asks"), egui::Sense::click());
                k.nine(&p, "panel", plate);
                if let Some(sure) = k.farewell(ui, plate.shrink2(vec2(24.0, 22.0)), &who.name, &mut f.word, [&format!("Forget {} for good?", who.name), "Bag, locker and goods on the stalls go too. Nothing brings them back.", "Forget", "Keep"], ["name", "forget now", "keep"]) {
                    if sure { k.tell(Up::Forget { name: who.name.clone() }) }
                    f.forget = false;
                    f.word.clear();
                }
            }
        });
    }

    /// What can be done with a game that is kept in this browser, along the left edge.
    fn keepers(&mut self, ui: &mut Ui, some: bool) {
        let Some(a) = self.view.alone.as_ref() else { return };
        let (r, p) = (self.room, ui.painter().clone());
        let thin = self.thin();
        let b = |n: f32| rect(r.left() + 24.0 + n * 128.0, r.bottom() - if thin { 104.0 } else { 60.0 }, 120.0, 36.0);
        if a.back && self.button(ui, "home", if !some { b(1.0) } else if thin { b(2.0) } else { rect(r.left() + 24.0, r.top() + 24.0, 120.0, 36.0) }, "Sign in", Key::Usual) { self.wish(Wish::Alone(false)) }
        if some && self.button(ui, "save file", b(0.0), "Save to a file", Key::Usual) { self.wish(Wish::Keep(Keep::Save)) }
        if self.button(ui, "open file", b(f32::from(u8::from(some))), "Open a file", Key::Usual) { self.wish(Wish::Keep(Keep::Open)) }
        let more = lacking(a.unread);
        if !some {
            // Beside the buttons, and in a thin window below them.
            let mut x = b(1.0 + f32::from(u8::from(a.back))).left() + 8.0;
            let y = b(0.0).center().y;
            if a.before { if self.quiet(ui, "before", pos2(x, y), L, BEFORE, SMALL) { self.wish(Wish::Keep(Keep::Before)) } x += self.width(BEFORE, SMALL) + 24.0 }
            let (x, y, right) = if thin { (r.left() + 24.0, r.bottom() - 42.0, r.right() - 220.0) } else { (x, y, r.right() - if self.view.can_quit { 350.0 } else { 220.0 }) };
            if let Some(t) = more { let h = self.galley(t.clone(), SMALL, right - x).size().y; self.para(&p, pos2(x, y - h / 2.0), right - x, t, SMALL, DIM); }
            return
        }
        let (words, color) = if a.loose { (LOOSE, AMBER) } else { ("This game is kept in this browser. Some browsers clear it after a week without a visit. A file stays.", FAINT) };
        if self.low() {
            if a.before && self.quiet(ui, "before", b(0.0).left_top() - vec2(0.0, 16.0), L, BEFORE, SMALL) { self.wish(Wish::Keep(Keep::Before)) }
            let mut y = r.top() + 64.0;
            for (t, color) in a.loose.then(|| (words.to_string(), color)).into_iter().chain(more.map(|t| (t, DIM))) { self.over_world(&p, pos2(r.center().x, y), C, t, SMALL, color); y += 17.0 }
            return
        }
        let wide = if thin { r.width() - 48.0 } else { 236.0 };
        let mut y = b(0.0).top() - 10.0;
        for (t, color) in std::iter::once((words.to_string(), color)).chain(more.map(|t| (t, DIM))) { y -= self.galley(t.clone(), SMALL, wide).size().y; self.para(&p, pos2(r.left() + 24.0, y), wide, t, SMALL, color); y -= 6.0 }
        if a.before && self.quiet(ui, "before", pos2(r.left() + 24.0, y - 12.0), L, BEFORE, SMALL) { self.wish(Wish::Keep(Keep::Before)) }
    }
    /// Height in a thin window of what `keepers` says only sometimes.
    fn more_tall(&self) -> f32 {
        let Some(a) = self.view.alone.as_ref() else { return 0.0 };
        lacking(a.unread).map_or(0.0, |t| self.galley(t, SMALL, self.room.width() - 48.0).size().y + 6.0) + if a.before { 28.0 } else { 0.0 }
    }

    /// Instead of the people: another page has the game, or it cannot be read.
    pub fn gate(&mut self, s: &mut State) {
        let Some(a) = self.view.alone.clone() else { return };
        self.cover("door", |k, ui| {
            let p = ui.painter().clone();
            k.backdrop(&p, "ui/title", 0.62);
            let tall = match a.door { Door::Elsewhere if a.held => 204.0, Door::Elsewhere | Door::Open => 164.0, _ if s.front.anew => 206.0, _ => 226.0 };
            let r = Rect::from_center_size(k.room.center() - vec2(0.0, 20.0), vec2(460.0, tall));
            k.shade(&p, r);
            k.nine(&p, "panel", r);
            let mut c = Cut(r.shrink2(vec2(26.0, 24.0)));
            let foot = c.bottom(40.0);
            let half = |n: f32| rect(foot.left() + n * (foot.width() + 10.0) / 2.0, foot.top(), (foot.width() - 10.0) / 2.0, 40.0);
            let mut say = |k: &mut Self, t: Type, words: &str, color| { let h = k.para(&p, c.0.min, c.0.width(), words, t, color); c.top(h + 10.0); };
            match &a.door {
                Door::Open => {}
                Door::Elsewhere => {
                    say(k, HEAD, "The game is open in another tab", INK);
                    if a.held { say(k, BODY, "That tab has no room to save the game, so it stays there. Save it to a file there and close the tab. Then play here and open the file.", AMBER) }
                    else if a.loose { say(k, BODY, "This browser keeps nothing. Save to a file there first, and open it here.", AMBER) } else { say(k, BODY, "Play here, and it stops there. It goes on where it is now.", DIM) }
                    if k.button(ui, "play here", foot, if a.waits { "One moment" } else { "Play here" }, if a.waits { Key::Off } else { Key::Main }) { k.wish(Wish::Keep(Keep::Claim)) }
                }
                _ if s.front.anew => {
                    say(k, HEAD, "Start over?", INK);
                    say(k, BODY, if a.stays { "The game that cannot be read is put away until you have played the new one for a while. A file of it stays longer." } else { "The game that cannot be read is gone once somebody new is here. Save it to a file first if you want it back." }, DIM);
                    if k.button(ui, "yes", half(0.0), "Start over", Key::Main) { s.front.anew = false; k.wish(Wish::Keep(Keep::Anew)) }
                    if k.button(ui, "no", half(1.0), "Back", Key::Usual) { s.front.anew = false }
                }
                Door::Unread(_) | Door::Stopped => {
                    say(k, HEAD, "The saved game cannot be read", INK);
                    say(k, BODY, &if let Door::Unread(why) = &a.door { format!("{}.", why.trim_end_matches('.')) } else { "It stopped the page when it was last opened.".into() }, RED);
                    say(k, BODY, "It is still here, as it was.", DIM);
                    if k.button(ui, "save file", half(0.0), "Save to a file", Key::Main) { k.wish(Wish::Keep(Keep::Save)) }
                    if k.button(ui, "open file", half(1.0), "Open a file", Key::Usual) { k.wish(Wish::Keep(Keep::Open)) }
                    // Side by side from edge to edge, or one in the middle.
                    let links: Vec<_> = [(a.door == Door::Stopped, "again", "Try again"), (a.before, "before", BEFORE), (true, "start over", "Start over")].into_iter().filter(|l| l.0).collect();
                    for (n, (_, id, words)) in links.iter().enumerate() {
                        let (x, align) = match (links.len(), n) { (1, _) | (3, 1) => (foot.center().x, C), (_, 0) => (foot.left(), L), _ => (foot.right(), R) };
                        if k.link(ui, id, pos2(x, foot.top() - 22.0), align, words, SMALL, FAINT) { match *id { "again" => k.wish(Wish::Keep(Keep::Again)), "before" => k.wish(Wish::Keep(Keep::Before)), _ => s.front.anew = true } }
                    }
                }
            }
            k.refusal(&p, r.center_bottom() + vec2(0.0, 26.0));
            if a.back && k.button(ui, "home", rect(k.room.left() + 24.0, k.room.top() + 24.0, 120.0, 36.0), "Sign in", Key::Usual) { k.wish(Wish::Alone(false)) }
            k.door_knobs(ui, s);
        });
    }

    /// The question before a file, or the game from before, takes the place of this one.
    pub fn brought(&mut self) {
        let Some((a, b)) = self.view.alone.as_ref().and_then(|a| Some((a.clone(), a.brought.clone()?))) else { return };
        let all = self.room;
        self.surface("ask", Order::Foreground, all, |k, ui| {
            let p = ui.painter().clone();
            // Nothing under the question can be pressed.
            ui.interact(all, ui.scope_id().with("under"), Sense::click());
            p.rect_filled(all, 0, Color32::from_black_alpha(150));
            let r = Rect::from_center_size(all.center(), vec2(480.0, 300.0));
            k.nine(&p, "panel", r);
            let mut c = Cut(r.shrink2(vec2(26.0, 24.0)));
            let foot = c.bottom(40.0);
            let file = !b.name.is_empty();
            let h = k.para(&p, c.0.min, c.0.width(), if file { "Open this file?" } else { "Go back to the game from before?" }, HEAD, INK);
            c.top(h + 10.0);
            let who = |all: &[Person], unread: usize| {
                let mut all: Vec<_> = all.iter().filter(|x| !x.class.get().hand).map(|x| format!("{}, level {}", x.name, x.level)).collect();
                if unread > 0 { all.push(format!("{unread} that cannot be read")) }
                if all.is_empty() { "Nobody".into() } else { all.join("; ") }
            };
            let here = if a.door == Door::Open { who(&k.view.people, a.unread) } else { "A game that cannot be read".into() };
            for (what, words) in [(if file { b.name.as_str() } else { BEFORE }, who(&b.people, b.unread)), ("In this browser now", here)] {
                let l = c.top(48.0);
                k.fit(&p, l.with_max_y(l.top() + 20.0), L, what, SMALL, FAINT);
                k.fit(&p, l.with_min_y(l.top() + 20.0), L, words, STRONG, INK);
            }
            c.top(8.0);
            let words = match (file, a.stays) { (true, true) => "The file takes the place of what is here. That is put away until you have played the file for a while.", (true, false) => "The file takes the place of what is here. Nothing brings that back, unless you save it to a file first.", (false, _) => "It takes the place of what is here. Nothing brings that back, unless you save it to a file first." };
            k.para(&p, c.0.min, c.0.width(), words, BODY, DIM);
            let half = (foot.width() - 10.0) / 2.0;
            if k.button(ui, "open it", rect(foot.left(), foot.top(), half, 40.0), if file { "Open the file" } else { "Go back" }, Key::Main) { k.wish(Wish::Keep(Keep::Take(true))) }
            if k.button(ui, "keep", rect(foot.right() - half, foot.top(), half, 40.0), "Keep this game", Key::Usual) || ui.input(|i| i.key_pressed(egui::Key::Escape)) { k.wish(Wish::Keep(Keep::Take(false))) }
        });
    }

    /// The hands of the account: a list, what is known of the chosen one, and the way to connect an agent.
    fn shelf(&mut self, ui: &mut Ui, s: &mut State, hands: &[&Person], r: Rect) {
        const WHAT: [&str; 2] = ["A hand is a robot with a small old mind in it. It gathers, carries, makes and trades while you do something else.", "You do not play them yourself. If you use an AI agent, connect it here: it builds hands and runs them for you."];
        let p = ui.painter().clone();
        let wide = r.width() - 44.0;
        let chosen = s.front.hand.as_ref().and_then(|n| hands.iter().position(|x| x.name == *n));
        let words: Vec<f32> = WHAT.iter().map(|w| self.galley(*w, BODY, wide).size().y).collect();
        let card = chosen.map_or(0.0, |n| 12.0 + self.about_tall(&s.front, hands[n], wide));
        let need = if hands.is_empty() { words[0] + 10.0 + words[1] + 6.0 } else { hands.len() as f32 * 50.0 + card };
        let r = r.with_max_y(r.bottom().min(r.top() + 136.0 + need));
        self.nine(&p, "panel", r);
        let mut c = Cut(r.shrink2(vec2(22.0, 20.0)));
        let head = c.top(34.0);
        self.text(&p, head.left_center(), L, "Hands", Type(Face::Title, 28.0), INK);
        let awake = hands.iter().filter(|x| x.awake).count();
        self.text(&p, head.right_center(), R, format!("{} of {}, {awake} awake", hands.len(), numbers::HANDS), SMALL, DIM);
        c.top(8.0);
        // In a low window the question before a hand is gone has the plate for itself.
        if let Some(n) = chosen && s.front.letting && c.0.height() - 54.0 - card < 96.0 { return self.about(ui, &mut s.front, hands[n], c.0) }
        let link = c.bottom(42.0);
        if self.button(ui, "agent", link, "Connect an agent", if hands.is_empty() { Key::Main } else { Key::Usual }) { self.open(s, crate::Panel::Agent) }
        c.bottom(12.0);
        if hands.is_empty() {
            let h = self.para(&p, c.0.min, wide, WHAT[0], BODY, INK);
            self.para(&p, c.0.min + vec2(0.0, h + 10.0), wide, WHAT[1], BODY, DIM);
            return;
        }
        let f = &mut s.front;
        // Where there is no room for the list and the card, the chosen one stands alone until it is pressed again.
        let alone = chosen.filter(|_| c.0.height() - card < 96.0);
        if let Some(n) = chosen {
            let list = if alone.is_some() { 48.0 } else { (hands.len() as f32 * 50.0).min(c.0.height() - card) };
            let about = Rect::from_min_max(pos2(c.0.left(), c.0.top() + list + 12.0), pos2(c.0.right(), c.0.bottom().min(c.0.top() + list + card)));
            c.0.max.y = c.0.top() + list;
            self.about(ui, f, hands[n], about);
        }
        self.scroll(ui, "hands", c.0, |k, ui, r| {
            let p = ui.painter().clone();
            for (i, (n, x)) in hands.iter().enumerate().filter(|(n, _)| alone.is_none_or(|a| a == *n)).enumerate() {
                let row = rect(r.left(), r.top() + i as f32 * 50.0, r.width(), 47.0);
                let a = k.spot(ui, ("hand", n), row);
                let on = chosen == Some(n);
                p.rect_filled(row, 2, if on { Color32::from_rgba_unmultiplied(150, 112, 40, 70) } else if a.hovered() { Color32::from_white_alpha(12) } else { Color32::from_black_alpha(if n % 2 == 0 { 56 } else { 28 }) });
                if on { p.rect_filled(rect(row.left(), row.top(), 3.0, row.height()), 0, AMBER); }
                k.badge(&p, rect(row.left() + 8.0, row.top() + 3.0, 41.0, 41.0), x.class, x.level, x.awake);
                let words = Rect::from_min_max(pos2(row.left() + 60.0, row.top()), pos2(row.right() - 12.0, row.bottom()));
                let state = if x.awake { "awake" } else { "resting" };
                let far = k.text(&p, words.right_top() + vec2(0.0, 14.0), R, state, SMALL, if x.awake { GREEN } else { FAINT });
                p.circle(pos2(far.left() - 10.0, far.center().y), 3.5, if x.awake { GREEN } else { Color32::from_gray(66) }, Stroke::new(1.0, DARK));
                k.fit(&p, Rect::from_min_max(pos2(words.left(), row.top() + 3.0), pos2(far.left() - 20.0, row.top() + 25.0)), L, x.name.clone(), STRONG, if x.awake { INK } else { DIM });
                let far = k.text(&p, pos2(words.right(), row.bottom() - 13.0), R, x.map.get().name.clone(), SMALL, DIM);
                k.fit(&p, Rect::from_min_max(pos2(words.left(), row.bottom() - 23.0), pos2(far.left() - 10.0, row.bottom() - 3.0)), L, format!("{}, level {}", x.class.get().name, x.level), SMALL, DIM);
                if a.clicked() { k.sound("press"); f.hand = if on { None } else { Some(x.name.clone()) }; (f.letting, f.forget) = (false, false); f.word.clear() }
            }
            if alone.is_some() { 47.0 } else { hands.len() as f32 * 50.0 }
        });
    }

    /// What is said of a hand: what its kind is for, what it does now, and what it has.
    fn said_of(x: &Person) -> [(String, Type, Color32); 3] {
        let now = if x.did.is_empty() { format!("{} in {}.", if x.awake { "Awake" } else { "Resting" }, x.map.get().name) } else { x.did.clone() };
        [(x.class.get().note.clone(), Type(Face::Note, 18.0), INK), (now, SMALL_STRONG, if x.awake { GREEN } else { DIM }), (format!("It carries {}.", cells(x.cells)), SMALL, DIM)]
    }
    fn about_tall(&self, f: &Front, x: &Person, wide: f32) -> f32 {
        if f.letting { return 236.0 }
        let words: f32 = Self::said_of(x).into_iter().map(|(s, t, _)| self.galley(s, t, wide - 32.0 - 124.0).size().y + 6.0).sum();
        (words + 28.0 + 44.0).max(208.0)
    }
    fn about(&mut self, ui: &mut Ui, f: &mut Front, x: &Person, r: Rect) {
        let p = ui.painter().clone();
        self.nine(&p, "inset", r);
        let mut c = Cut(r.shrink2(vec2(16.0, 14.0)));
        if f.letting {
            if let Some(sure) = self.farewell(ui, c.0, &x.name, &mut f.word, [&format!("Let {} go for good?", x.name), "Bag, locker and goods on the stalls go too. Nothing brings them back.", "Let go", "Keep it"], ["word", "let go now", "keep"]) {
                if sure { self.tell(Up::Forget { name: x.name.clone() }); f.hand = None }
                f.letting = false;
                f.word.clear();
            }
            return;
        }
        let foot = c.bottom(36.0);
        c.bottom(8.0);
        let side = c.left(112.0);
        self.standing(&p, x.class, x.body, side.expand2(vec2(4.0, 4.0)), if x.awake { 1.0 } else { 0.55 });
        c.left_gap(12.0);
        self.scroll(ui, ("about", &x.name), c.0, |k, ui, r| {
            let p = ui.painter().clone();
            let mut y = r.top();
            for (s, t, color) in Self::said_of(x) { y += k.para(&p, pos2(r.left(), y), r.width(), s, t, color) + 6.0 }
            y - r.top() - 6.0
        });
        if x.awake {
            let told = f.resting.as_ref().is_some_and(|(n, t)| *n == x.name && self.now - t < 12.0);
            if told { ui.ctx().request_repaint_after(std::time::Duration::from_millis(500)) }
            if self.button(ui, "rest", rect(foot.left(), foot.top(), foot.width() - 120.0, 36.0), if told { "Going to rest" } else { "Send to rest" }, if told { Key::Off } else { Key::Usual }) { self.tell(Up::Rest { name: x.name.clone() }); f.resting = Some((x.name.clone(), self.now)) }
        }
        if self.button(ui, "let go", rect(foot.right() - 110.0, foot.top(), 110.0, 36.0), "Let go", Key::Usual) { (f.letting, f.forget, f.word) = (true, false, String::new()) }
    }
    /// The question before somebody is gone. The answer counts once the name is typed.
    fn farewell(&mut self, ui: &mut Ui, r: Rect, name: &str, word: &mut String, [asks, what, yes, no]: [&str; 4], ids: [&str; 3]) -> Option<bool> {
        let p = ui.painter().clone();
        let h = self.para(&p, r.min, r.width(), asks, HEAD, INK) + 6.0;
        let h = h + self.para(&p, r.min + vec2(0.0, h), r.width(), what, BODY, DIM) + 8.0;
        self.para(&p, r.min + vec2(0.0, h), r.width(), format!("Type {name} to be sure."), SMALL, AMBER);
        self.field(ui, ids[0], rect(r.left(), r.top() + h + 22.0, r.width(), 36.0), word, name, false, 24);
        let half = (r.width() - 10.0) / 2.0;
        let foot = r.bottom() - 36.0;
        if self.button(ui, ids[1], rect(r.left(), foot, half, 36.0), yes, if word.trim() == name { Key::Main } else { Key::Off }) { return Some(true) }
        self.button(ui, ids[2], rect(r.right() - half, foot, half, 36.0), no, Key::Usual).then_some(false)
    }
    pub fn refusal(&self, p: &Painter, at: egui::Pos2) { if let Some(w) = self.view.refused.as_ref().filter(|w| w.age(self.now) < 8.0) { self.over_world(p, at, C, w.what.clone(), STRONG, RED); } }

    fn maker(&mut self, s: &mut State) {
        let r = self.room;
        let classes: Vec<ClassId> = { let mut c: Vec<ClassId> = ClassId::all().filter(|c| !c.get().hand).collect(); let order = ["warden", "breaker", "outrider", "operator", "burner", "medic"]; c.sort_by_key(|c| order.iter().position(|o| *o == c.get().id)); c };
        if classes.is_empty() { return }
        self.cover("make", |k, ui| {
            let p = ui.painter().clone();
            k.backdrop(&p, "ui/title", 0.68);
            p.rect_filled(r, 0, Color32::from_black_alpha(70));
            let f = &mut s.front;
            f.class = f.class.min(classes.len() - 1);
            let squat = k.low();
            let thin = k.thin() && !squat;
            let total = (r.width() - if thin { 48.0 } else { 80.0 }).min(1440.0);
            let x0 = r.center().x - total / 2.0;
            // Six cards along the top, in two rows where there is no room for one.
            let across = if thin { classes.len().div_ceil(2) } else { classes.len() };
            let (cw, one) = (total / across as f32, if squat { r.height() * 0.22 } else if thin { (r.height() * 0.13).clamp(84.0, 150.0) } else { (r.height() * 0.25).clamp(170.0, 240.0) });
            let ch = if thin { one * 2.0 + 8.0 } else { one };
            let y0 = r.top() + if squat { 56.0 } else { 84.0 };
            // The figure on the left, the words in the middle, the name on the right.
            let low = Rect::from_min_max(pos2(x0 + 5.0, y0 + ch + if squat { 12.0 } else { 20.0 }), pos2(x0 + total - 5.0, r.bottom() - if squat { 70.0 } else if thin { 124.0 } else { 84.0 }));
            let side = if thin { low.width() * 0.56 } else { (total * 0.24).max(240.0) };
            let left = if thin { rect(low.left(), low.top(), low.width() - side - 10.0, 250.0) } else { rect(low.left(), low.top(), side, low.height()) };
            // Under the cards: a hammer and an antenna reach that high.
            k.standing(&p, classes[f.class], f.body.min(classes[f.class].get().sheets.len().max(1) as u8 - 1), Rect::from_min_max(left.min, pos2(left.right(), left.bottom() - 44.0)), 1.0);
            k.over_world(&p, pos2(r.center().x, r.top() + if squat { 30.0 } else { 46.0 }), C, "Someone new", Type(Face::Title, if squat { 34.0 } else { 42.0 }), INK);
            for (i, c) in classes.iter().enumerate() {
                let class = c.get();
                let b = rect(x0 + (i % across) as f32 * cw + 5.0, y0 + (i / across) as f32 * (one + 8.0), cw - 10.0, one);
                let a = k.spot(ui, ("class", &class.id), b);
                let on = f.class == i;
                let accent = hex(&class.accent);
                k.nine(&p, if on || a.hovered() { "slot_hover" } else { "slot_skill" }, b);
                let i_ = b.shrink(7.0);
                p.rect_filled(i_, 2, mix(accent, DARK, if on { 0.6 } else { 0.78 }));
                let light = if on || a.hovered() { 1.0 } else { 0.84 };
                if k.bust(&p, *c, i_, light) {
                } else if let Some(pic) = k.art.picture(&format!("ui/portraits/class_{}", class.id)) {
                    let share = (i_.height() / i_.width()) * pic.size.x / pic.size.y;
                    p.image(pic.texture.id(), i_, Rect::from_min_size(pos2(0.0, 0.03), vec2(1.0, share.min(0.97))), Color32::from_gray((light * 255.0) as u8));
                } else { k.standing(&p, *c, 0, Rect::from_min_max(pos2(i_.left(), i_.top() + 8.0), pos2(i_.right(), i_.bottom() - 20.0)), light) }
                let band = Rect::from_min_max(pos2(i_.left(), i_.bottom() - 32.0), i_.max);
                p.rect_filled(band, 0, Color32::from_black_alpha(190));
                p.rect_filled(Rect::from_min_size(band.min, vec2(band.width(), 2.0)), 0, if on { AMBER } else { mix(accent, DARK, 0.4) });
                k.text(&p, band.center() + vec2(0.0, 1.0), C, class.name.clone(), HEAD, if on { INK } else { mix(INK, DIM, 0.5) });
                if a.clicked() && !on { k.sound("tab"); f.class = i }
            }
            let class_id = classes[f.class];
            let class = class_id.get();
            let accent = mix(hex(&class.accent), INK, 0.3);
            if class.sheets.len() > 1 {
                let c = pos2(left.center().x, left.bottom() - 18.0);
                let n = class.sheets.len() as u8;
                if k.knob(ui, "body back", c - vec2(70.0, 0.0), 32.0, "arrow_left", true) { f.body = (f.body + n - 1) % n }
                if k.knob(ui, "body on", c + vec2(70.0, 0.0), 32.0, "arrow_right", true) { f.body = (f.body + 1) % n }
                k.over_world(&p, c, C, format!("Body {} of {n}", f.body.min(n - 1) + 1), SMALL, DIM);
            }
            // In a thin window the words lie below, with a line between for a refusal.
            let words = if thin { low.with_min_y(low.top() + 284.0) } else { Rect::from_min_max(pos2(left.right() + 24.0, low.top()), pos2(low.right() - side - 40.0, low.bottom())) };
            let narrow = words.width() < 460.0;
            let words = words.with_max_y(words.bottom().min(words.top() + if narrow { 760.0 } else { 540.0 }));
            if words.height() > 110.0 {
                k.nine(&p, "panel", words);
                k.scroll(ui, ("words", f.class), words.shrink2(vec2(26.0, 20.0)), |k, ui, all| {
                    let p = ui.painter().clone();
                    let mut c = Cut(all.with_max_y(f32::INFINITY));
                    let w = c.0.width();
                    let t = c.top(34.0);
                    k.text(&p, t.left_top(), LT, class.name.clone(), Type(Face::Title, 32.0), accent);
                    let h = k.para(&p, c.0.min + vec2(0.0, 4.0), w, class.note.clone(), Type(Face::Note, 20.0), DIM);
                    c.top(h + 10.0);
                    let (how, tools) = plays(&class.id, k.view.alone.is_some());
                    let h = k.para(&p, c.0.min, w, how, Type(Face::Text, 19.0), INK);
                    c.top(h + 12.0);
                    let bars = c.top(58.0);
                    for (i, (name, note)) in ATTRIBUTES.iter().enumerate() {
                        let bw = w / 4.0;
                        let b = rect(bars.left() + i as f32 * bw, bars.top(), bw - 16.0, 50.0);
                        k.text(&p, b.left_top(), LT, *name, SMALL, DIM);
                        k.text(&p, b.right_top(), RT, class.attributes[i].to_string(), FIGURE, INK);
                        k.gauge(&p, rect(b.left(), b.top() + 26.0, b.width(), 6.0), f32::from(class.attributes[i]) / 18.0, accent);
                        let a = ui.interact(b, ui.scope_id().with(("what", i)), Sense::hover());
                        if a.hovered() { k.tip(Tip::of(*name, *note).at(b)) }
                    }
                    let line = c.top(24.0);
                    k.text(&p, line.left_center(), L, "Carries", SMALL, DIM);
                    k.fit(&p, Rect::from_min_max(pos2(line.left() + 60.0, line.top()), line.max), L, tools, SMALL_STRONG, INK);
                    c.top(8.0);
                    let head = c.top(24.0);
                    k.heading(&p, head, "First skills");
                    c.top(6.0);
                    let mut first: Vec<SkillId> = SkillId::all().filter(|x| x.get().class == Some(class_id) && !x.get().acts.is_empty()).collect();
                    first.sort_by_key(|x| (*x != class.strike, x.get().level, x.get().place));
                    let half = if narrow { w } else { (w - 24.0) / 2.0 };
                    let mut y = c.0.top();
                    for two in first[..first.len().min(6)].chunks(if narrow { 1 } else { 2 }) {
                        let tall = two.iter().map(|x| k.galley(k.skill_note(*x), SMALL, half - 62.0).size().y).fold(28.0, f32::max) + 34.0;
                        for (i, x) in two.iter().enumerate() {
                            let sk = x.get();
                            let icon = rect(c.0.left() + i as f32 * (half + 24.0), y, 52.0, 52.0);
                            k.nine(&p, "slot_skill", icon);
                            k.skill_icon(&p, *x, icon.shrink(5.0), Color32::WHITE);
                            k.fit(&p, rect(icon.right() + 10.0, y, half - 62.0, 22.0), L, sk.name.clone(), STRONG, INK);
                            k.para(&p, pos2(icon.right() + 10.0, y + 23.0), half - 62.0, k.skill_note(*x), SMALL, DIM);
                            let a = ui.interact(icon, ui.scope_id().with(("first", x.0)), Sense::hover());
                            if a.hovered() { k.skill_tip(*x, icon, None) }
                        }
                        y += tall;
                    }
                    y - all.top()
                });
            }
            let right = Rect::from_min_max(pos2(low.right() - side, low.top()), low.max);
            k.nine(&p, "panel_dark", right.with_max_y((low.top() + 250.0).min(low.bottom())));
            let mut c = Cut(right.shrink2(vec2(22.0, 22.0)));
            let t = c.top(24.0);
            k.text(&p, t.left_center(), L, "What do they call you?", LABEL, INK);
            c.top(10.0);
            let a = k.field(ui, "name", c.top(38.0), &mut f.call, "A name", false, 16);
            // The bare accent of a letter that is being composed stays: the field counts on it.
            for e in ui.input(|i| i.events.clone()) { if let egui::Event::Ime(e) = e { f.composes = matches!(e, egui::ImeEvent::Preedit { text, .. } if !text.is_empty()) } }
            f.composes &= a.has_focus();
            if !f.composes { f.call.retain(|c| c.is_alphanumeric() || c == '-' || c == '\'' || c == ' ') }
            c.top(8.0);
            let hint = c.top(40.0);
            let alone = k.view.alone.as_ref();
            let (words, color) = match alone { Some(a) if a.loose => ("This browser keeps nothing. Save to a file.", AMBER), Some(_) => ("Two to sixteen letters or digits.", FAINT), None => ("Two to sixteen letters or digits. Others see it over your head.", FAINT) };
            k.para(&p, hint.min, hint.width(), words, SMALL, color);
            c.top(10.0);
            let ready = f.call.trim().chars().count() >= 2;
            let waiting = alone.is_some_and(|a| a.waits) || f.asked.is_some_and(|t| k.now - t < 5.0 && k.view.refused.as_ref().is_none_or(|w| w.at < t));
            let enter = a.lost_focus() && ui.input(|i| i.key_pressed(egui::Key::Enter));
            if k.button(ui, "go", c.top(46.0), if alone.is_some_and(|a| a.waits) { "One moment" } else { "Create" }, if ready && !waiting { Key::Main } else { Key::Off }) || enter && ready && !waiting { f.asked = Some(k.now); k.tell(Up::Make { name: f.call.trim().to_string(), class: class_id, body: f.body }) }
            // The list grew: the new one is at its end.
            if f.asked.is_some() && k.view.people.iter().any(|x| x.name == f.call.trim()) { f.picked = k.view.people.iter().filter(|x| !x.class.get().hand).position(|x| x.name == f.call.trim()).unwrap_or(0); f.making = false; f.asked = None; f.call.clear() }
            k.refusal(&p, if squat { pos2(r.center().x, r.bottom() - 42.0) } else if thin { pos2(r.center().x, low.top() + 267.0) } else { pos2(right.center().x, right.top() + 272.0) });
            if k.view.people.iter().any(|x| !x.class.get().hand) { if k.button(ui, "back", rect(r.left() + 24.0, r.bottom() - 60.0, 120.0, 36.0), "Back", Key::Usual) { f.making = false } } else if alone.is_some() { k.keepers(ui, false) } else if k.button(ui, "out", rect(r.left() + 24.0, r.bottom() - 60.0, 120.0, 36.0), "Sign out", Key::Usual) { k.wish(Wish::Forget); k.tell(Up::Logout) }
            k.door_knobs(ui, s);
        });
    }

    pub fn loading(&mut self, s: &mut State) {
        let r = self.room;
        self.cover("loading", |k, ui| {
            let p = ui.painter().clone();
            let l = &k.view.loading;
            let name = l.map.map(|m| m.get());
            if let Some(m) = name { let pic = format!("ui/places/{}", m.id); if k.art.picture(&pic).is_some() { k.backdrop(&p, &pic, 0.35) } else { k.ground(&p, s) } } else { k.backdrop(&p, "ui/title", 0.78) }
            let told = &mut s.told;
            let y = r.top() + r.height() * 0.62;
            let mut m = Mesh::default();
            for (at, a) in [(y - 190.0, 0u8), (y - 30.0, 190), (r.bottom(), 238)] { m.colored_vertex(pos2(r.left(), at), Color32::from_black_alpha(a)); m.colored_vertex(pos2(r.right(), at), Color32::from_black_alpha(a)) }
            for i in 0..2u32 { m.add_triangle(i * 2, i * 2 + 1, i * 2 + 2); m.add_triangle(i * 2 + 1, i * 2 + 2, i * 2 + 3) }
            p.add(Shape::mesh(m));
            let x = r.left() + r.width() * 0.08;
            if let Some(m) = name {
                k.over_world(&p, pos2(x, y), L, m.name.clone(), Type(Face::Title, 96.0), INK);
                let hold = m.kind == rules::content::MapKind::Hold;
                k.over_world(&p, pos2(x + 2.0, y + 66.0), L, format!("{}.  {}", m.note, if hold { "Safe.".to_string() } else { format!("Levels {} to {}.", m.level[0], m.level[1]) }), Type(Face::Text, 24.0), DIM);
            }
            let line = rect(x, y + 104.0, r.width() * 0.84, 4.0);
            k.gauge(&p, line, l.done, AMBER);
            k.over_world(&p, pos2(line.right(), line.bottom() + 18.0), R, format!("{}%", (l.done * 100.0).round()), SMALL_FIGURE, DIM);
            if told.since.is_none_or(|t| k.now - t > 9.0) { told.since = Some(k.now); told.shown = told.next(lines(), name.map_or("", |m| &m.id), (k.view.unix as usize).wrapping_mul(31) + (k.now * 1000.0) as usize) }
            if let Some(n) = told.shown { k.para(&p, pos2(x, line.bottom() + 28.0), line.width() - 70.0, lines()[n].text.clone(), Type(Face::Note, 21.0), INK); }
            if k.view.clock.what > 0.0 { let t = clock(k.view.hour(k.now)); k.over_world(&p, pos2(r.right() - r.width() * 0.08, y + 8.0), R, t, Type(Face::Figures, 34.0), DIM); }
        });
    }
}

const LOOSE: &str = "This browser keeps nothing. Save to a file before you close the page.";

/// What a class is like to play, by oneself or among others, and what it holds.
fn plays(id: &str, alone: bool) -> (&'static str, &'static str) {
    match id {
        "warden" if alone => ("Pulls enemies onto a car door, takes what they have, and hits back.", "baton or axe, and a door"),
        "outrider" if alone => ("Shoots from far away, sets traps, and marks one target that every round then hurts more. Weak when caught.", "rifle"),
        "medic" if alone => ("Mends and poisons with the same bottle. Outlasts more than it outfights.", "injector"),
        "warden" => ("Pulls enemies onto a car door and holds the place while the others work behind it.", "baton or axe, and a door"),
        "breaker" => ("Slow, enormous blows and walls of shockwave. More dangerous when hurt. Bad at waiting.", "sledge, in both hands"),
        "outrider" => ("Shoots from far away, sets traps, and marks one target for the whole crew. Weak when caught.", "rifle"),
        "operator" => ("Talks to machines: turns one against the rest, calls a drone, arcs current.", "terminal or pistol"),
        "burner" => ("Fire that stays on the ground, gas that waits for it, and chemical rain. Decides where nobody may stand.", "lance, in both hands"),
        "medic" => ("Keeps a crew on its feet, poisons with the same bottles, and brings back the fallen. Never short of friends.", "injector"),
        _ => ("", ""),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn line(text: &str, map: Option<&str>) -> Line { Line { text: text.into(), map: map.map(Into::into) } }

    #[test]
    fn a_map_speaks_first_and_nobody_twice_in_a_row() {
        let all = [line("a", None), line("own", Some("verge")), line("b", None), line("other", Some("relay")), line("c", None)];
        for seed in 0..50 {
            let mut t = Told::default();
            assert_eq!(t.next(&all, "verge", seed), Some(1));
            let mut last = 1;
            for i in 0..40 {
                let n = t.next(&all, "verge", seed * 7 + i).unwrap();
                assert!(n != last && n != 3, "{n} after {last}");
                last = n;
            }
        }
        let mut t = Told::default();
        assert_eq!((t.next(&all[..1], "verge", 0), t.next(&all[..1], "verge", 0), t.next(&[], "verge", 0)), (Some(0), None, None));
    }
}

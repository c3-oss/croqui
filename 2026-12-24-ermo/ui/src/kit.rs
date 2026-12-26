//! What every screen is made of: letters, plates, buttons, fields, scrolls, slots and tips.

use crate::art::Art;
use crate::look::*;
use crate::state::*;
use egui::text::{LayoutJob, TextFormat};
use egui::{Align2, Color32, Context, FontId, Galley, Id, Order, Painter, PointerButton, Pos2, Rect, Response, Sense, Shape, Stroke, Ui, UiBuilder, Vec2, pos2, vec2};
use rules::content::SkillId;
use rules::person::Stack;
use rules::wire::{Place, Up};
use std::collections::HashMap;
use std::hash::Hash;
use std::sync::Arc;

pub const C: Align2 = Align2::CENTER_CENTER;
pub const L: Align2 = Align2::LEFT_CENTER;
pub const R: Align2 = Align2::RIGHT_CENTER;
pub const LT: Align2 = Align2::LEFT_TOP;
pub const RT: Align2 = Align2::RIGHT_TOP;
pub const CT: Align2 = Align2::CENTER_TOP;

/// What hangs from the pointer.
#[derive(Clone, Debug)]
pub enum Carry { Thing { from: Place, count: u16, stack: Stack }, Skill { skill: SkillId, from: Option<u8> } }

/// What stays between two pictures.
#[derive(Default)]
pub struct Memory {
    scrolls: HashMap<Id, (f32, f32)>,
    pub carry: Option<Carry>,
    hot: Option<Id>,
    was_hot: Option<Id>,
    /// The innermost thing under the pointer that can still scroll, in this picture and in the last one.
    wheel: Option<Id>,
    was_wheel: Option<Id>,
    pub cursor: Cursor,
    /** Fingers are at work, not a mouse and keys. */ pub touch: bool,
}

pub struct Kit<'a> {
    pub ctx: &'a Context,
    pub view: &'a View,
    pub art: &'a mut Art,
    pub mem: &'a mut Memory,
    pub out: Vec<Wish>,
    pub now: f64,
    /// Size of the window in points.
    pub room: Rect,
    /// Whether a note is open.
    pub reading: bool,
    /// What the interface covers in this picture, for whatever hangs over the world.
    pub laid: Vec<Rect>,
    /// How much light the interface has, 0 to 1.
    pub power: f32,
    pub tips: Vec<Tip>,
    pub cursor: Cursor,
    /// What can be pressed or typed into in this picture, by the names of its surface and of itself.
    pub hot: Vec<(String, Rect)>,
    pub place: String,
}

/// A box of lines beside something.
#[derive(Clone, Default)]
pub struct Tip { pub lines: Vec<Row>, pub beside: Option<Rect>, pub wide: f32, pub edge: Option<Color32> }
#[derive(Clone)]
pub enum Row { Text(String, Type, Color32), Pair(String, Color32, String, Color32), Head(String, Color32, String), Rule, Gap(f32) }
impl Tip {
    pub fn new() -> Tip { Tip { wide: 300.0, ..Tip::default() } }
    pub fn of(title: impl Into<String>, note: impl Into<String>) -> Tip { let mut t = Tip::new().head(title, INK, ""); let n: String = note.into(); if !n.is_empty() { t = t.text(n, SMALL, DIM) } t }
    pub fn head(mut self, s: impl Into<String>, c: Color32, right: impl Into<String>) -> Tip { self.lines.push(Row::Head(s.into(), c, right.into())); self }
    pub fn text(mut self, s: impl Into<String>, t: Type, c: Color32) -> Tip { self.lines.push(Row::Text(s.into(), t, c)); self }
    pub fn pair(mut self, a: impl Into<String>, b: impl Into<String>, c: Color32) -> Tip { self.lines.push(Row::Pair(a.into(), DIM, b.into(), c)); self }
    pub fn rule(mut self) -> Tip { self.lines.push(Row::Rule); self }
    pub fn gap(mut self, h: f32) -> Tip { self.lines.push(Row::Gap(h)); self }
    pub fn at(mut self, r: Rect) -> Tip { self.beside = Some(r); self }
}

/// Stencils are cut in capitals.
fn spelt(s: String, t: Type) -> String { if t.stencil() { s.to_uppercase() } else { s } }

pub fn rect(x: f32, y: f32, w: f32, h: f32) -> Rect { Rect::from_min_size(pos2(x, y), vec2(w, h)) }

/// A rectangle that is cut from its edges.
#[derive(Clone, Copy)]
pub struct Cut(pub Rect);
impl Cut {
    pub fn top(&mut self, h: f32) -> Rect { let r = Rect::from_min_max(self.0.min, pos2(self.0.right(), self.0.top() + h)); self.0.min.y += h; r }
    pub fn bottom(&mut self, h: f32) -> Rect { let r = Rect::from_min_max(pos2(self.0.left(), self.0.bottom() - h), self.0.max); self.0.max.y -= h; r }
    pub fn left(&mut self, w: f32) -> Rect { let r = Rect::from_min_max(self.0.min, pos2(self.0.left() + w, self.0.bottom())); self.0.min.x += w; r }
}

#[derive(Clone, Copy, PartialEq)]
pub enum Key { Usual, Main, Off }

impl Kit<'_> {
    pub fn wish(&mut self, w: Wish) { self.out.push(w) }
    pub fn tell(&mut self, up: Up) { self.out.push(Wish::Tell(up)) }
    pub fn sound(&mut self, name: &'static str) { self.out.push(Wish::Sound(name)) }
    /// Changes the settings.
    pub fn set(&mut self, f: impl FnOnce(&mut Settings)) {
        let mut s = self.out.iter().rev().find_map(|w| if let Wish::Settings(s) = w { Some((**s).clone()) } else { None }).unwrap_or_else(|| self.view.settings.clone());
        f(&mut s);
        self.out.retain(|w| !matches!(w, Wish::Settings(_)));
        self.out.push(Wish::Settings(Box::new(s)));
    }
    /// The letter of a key for a label.
    pub fn key(&self, a: Action) -> &'static str { self.view.settings.key(a).label() }

    // Letters.

    /// The letters of a type. In a small window the smallest ones stop shrinking.
    fn font(&self, t: Type) -> FontId { let mut f = FontId::from(t); f.size = f.size.max(LEAST / self.ctx.zoom_factor()); f }
    pub fn galley(&self, s: impl Into<String>, t: Type, wide: f32) -> Arc<Galley> {
        let mut job = LayoutJob::simple(spelt(s.into(), t), self.font(t), Color32::PLACEHOLDER, wide);
        // The stencil has gaps inside its letters. The space between two of them has to be wider.
        if t.0 == Face::Title { for x in &mut job.sections { x.format.extra_letter_spacing = t.1 * 0.055 } }
        self.ctx.fonts_mut(|f| f.layout_job(job))
    }
    pub fn width(&self, s: &str, t: Type) -> f32 { self.galley(s, t, f32::INFINITY).size().x }
    pub fn put(&self, p: &Painter, r: Rect, g: Arc<Galley>, c: Color32) {
        let a = f32::from(c.a()) / 255.0;
        p.galley_with_override_text_color(r.min + vec2(0.0, 1.0), g.clone(), DARK.gamma_multiply(0.85 * a));
        p.galley(r.min, g, c);
    }
    /// What somebody says. What one only sees stands in parentheses, and in the slanted face.
    pub fn spoken(&self, s: &str, t: Type, seen: Color32, wide: f32) -> Arc<Galley> {
        let mut job = LayoutJob::default();
        job.wrap.max_width = wide;
        let mut rest = s;
        while !rest.is_empty() {
            let aside = rest.starts_with('(');
            let end = if aside { rest.find(')').map(|n| n + 1) } else { rest.find('(') }.unwrap_or(rest.len());
            let (font, color) = if aside { (Type(Face::Note, t.1 - 1.0), seen) } else { (t, Color32::PLACEHOLDER) };
            job.append(&rest[..end], 0.0, TextFormat { font_id: self.font(font), color, ..TextFormat::default() });
            rest = &rest[end..];
        }
        self.ctx.fonts_mut(|f| f.layout_job(job))
    }
    pub fn say(&self, p: &Painter, at: Pos2, wide: f32, s: &str, t: Type, seen: Color32, c: Color32) -> f32 {
        let g = self.spoken(s, t, seen, wide);
        let r = Rect::from_min_size(at, g.size());
        self.put(p, r, g, c);
        r.height()
    }
    /// One line. The dark under it makes it look printed on the plate.
    pub fn text(&self, p: &Painter, at: Pos2, align: Align2, s: impl Into<String>, t: Type, c: Color32) -> Rect {
        let g = self.galley(s, t, f32::INFINITY);
        let r = align.anchor_size(at, g.size());
        self.put(p, r, g, c);
        r
    }
    /// A type made smaller until the words fit.
    pub fn shrunk(&self, s: &str, t: Type, wide: f32) -> Type { Type(t.0, t.1 * (wide / self.width(s, t).max(1.0)).min(1.0)) }
    /// One line that ends in dots where the room ends.
    pub fn fit(&self, p: &Painter, room: Rect, align: Align2, s: impl Into<String>, t: Type, c: Color32) -> Rect {
        let mut job = egui::text::LayoutJob::simple_singleline(spelt(s.into(), t), self.font(t), Color32::PLACEHOLDER);
        job.wrap = egui::text::TextWrapping::truncate_at_width(room.width());
        let g = self.ctx.fonts_mut(|f| f.layout_job(job));
        let r = align.align_size_within_rect(g.size(), room);
        self.put(p, r, g, c);
        r
    }
    /// A paragraph. Gives its height.
    pub fn para(&self, p: &Painter, at: Pos2, wide: f32, s: impl Into<String>, t: Type, c: Color32) -> f32 {
        let g = self.galley(s, t, wide);
        let r = Rect::from_min_size(at, g.size());
        self.put(p, r, g, c);
        r.height()
    }
    /// A soft round patch of light or shade that lies on the ground.
    pub fn patch(&self, p: &Painter, c: Pos2, far: Vec2, color: Color32) {
        let mut m = egui::Mesh::default();
        m.colored_vertex(c, color);
        for (ring, a) in [(0.5, 0.5), (1.0, 0.0)] { for n in 0..40 { let t = n as f32 / 40.0 * std::f32::consts::TAU; m.colored_vertex(c + vec2(t.cos() * far.x, t.sin() * far.y) * ring, color.gamma_multiply(a)) } }
        for n in 0..40u32 { let o = (n + 1) % 40; m.add_triangle(0, 1 + n, 1 + o); m.add_triangle(1 + n, 1 + o, 41 + n); m.add_triangle(1 + o, 41 + n, 41 + o) }
        p.add(egui::Shape::mesh(m));
    }
    /// Shade that is even behind a rectangle and gone `far` outside it. On dark ground it does not show.
    pub fn veil(&self, p: &Painter, r: Rect, far: Vec2, dark: f32) {
        let (x, y) = ([r.left() - far.x, r.left(), r.right(), r.right() + far.x], [r.top() - far.y, r.top(), r.bottom(), r.bottom() + far.y]);
        let mut m = egui::Mesh::default();
        for (i, y) in y.into_iter().enumerate() { for (j, x) in x.into_iter().enumerate() { m.colored_vertex(pos2(x, y), Color32::from_black_alpha(if (1..3).contains(&i) && (1..3).contains(&j) { dark as u8 } else { 0 })) } }
        for i in 0..3u32 { for j in 0..3u32 { let n = i * 4 + j; m.add_triangle(n, n + 1, n + 4); m.add_triangle(n + 1, n + 4, n + 5) } }
        p.add(Shape::mesh(m));
    }
    /// Letters over the world: dark all round, on a breath of shade.
    pub fn over_world(&self, p: &Painter, at: Pos2, align: Align2, s: impl Into<String>, t: Type, c: Color32) -> Rect {
        let g = self.galley(s, t, f32::INFINITY);
        let r = align.anchor_size(at, g.size());
        let a = f32::from(c.a()) / 255.0;
        if r.width() > 1.0 { self.veil(p, r.shrink2(vec2(0.0, r.height() * 0.3)), vec2(11.0, r.height() * 0.3 + 3.0), 96.0 * a) }
        for (x, y) in [(-1.2, 0.0), (1.2, 0.0), (0.0, -1.2), (0.0, 1.4), (1.0, 1.4), (-1.0, 1.4)] { p.galley_with_override_text_color(r.min + vec2(x, y), g.clone(), DARK.gamma_multiply(0.62 * a)); }
        p.galley_with_override_text_color(r.min, g, c);
        r
    }

    // Plates.

    pub fn nine(&mut self, p: &Painter, name: &str, r: Rect) { self.art.nine(p, name, r, Color32::WHITE) }
    /// A soft dark under a panel.
    pub fn shade(&self, p: &Painter, r: Rect) { for i in 1..=6u8 { p.rect_filled(r.expand(f32::from(i) * 3.0).translate(vec2(0.0, 4.0)), 10 + i * 2, Color32::from_black_alpha(26 - i * 3)); } }
    pub fn rule(&mut self, p: &Painter, x0: f32, x1: f32, y: f32) {
        p.line_segment([pos2(x0, y), pos2(x1, y)], Stroke::new(1.0, DARK));
        p.line_segment([pos2(x0, y + 1.0), pos2(x1, y + 1.0)], Stroke::new(1.0, Color32::from_white_alpha(22)));
    }
    /// A small heading with a line that runs on from it.
    pub fn heading(&mut self, p: &Painter, r: Rect, s: &str) {
        let t = self.text(p, r.left_center(), L, s, LABEL, DIM);
        self.rule(p, t.right() + 10.0, r.right(), r.center().y);
    }
    /// A bar in its frame. `name` is `bar_life`, `bar_charge` or `bar_xp`.
    pub fn bar(&mut self, p: &Painter, name: &str, r: Rect, share: f32) {
        self.nine(p, "bar_frame", r);
        let i = if self.art.has("bar_frame") { self.art.inner("bar_frame") } else { [4.0; 4] };
        let k = (r.height() / self.art.size("bar_frame").map_or(r.height(), |s| s.y)).min(1.0);
        let well = Rect::from_min_max(pos2(r.left() + i[0], r.top() + i[1] * k), pos2(r.right() - i[2], r.bottom() - i[3] * k));
        self.fluid(p, name, well, share);
    }
    /// The inside of a bar alone.
    pub fn fluid(&mut self, p: &Painter, name: &str, r: Rect, share: f32) {
        let part = Rect::from_min_size(r.min, vec2(r.width() * share.clamp(0.0, 1.0), r.height()));
        if part.width() < 0.5 { return }
        if !self.art.row(p, name, part, Color32::WHITE) {
            let c = match name { "bar_life" | "bar_boss" => Color32::from_rgb(168, 36, 28), "bar_charge" => Color32::from_rgb(52, 148, 138), _ => Color32::from_rgb(190, 142, 56) };
            p.rect_filled(part, 1, c);
        }
        p.line_segment([part.right_top(), part.right_bottom()], Stroke::new(1.0, Color32::from_white_alpha(90)));
    }
    /// A thin plain bar for tables and plates.
    pub fn gauge(&self, p: &Painter, r: Rect, share: f32, c: Color32) {
        p.rect_filled(r, 1, Color32::from_rgb(9, 11, 10));
        p.rect_stroke(r, 1, Stroke::new(1.0, Color32::from_white_alpha(26)), egui::StrokeKind::Outside);
        let part = Rect::from_min_size(r.min, vec2(r.width() * share.clamp(0.0, 1.0), r.height()));
        p.rect_filled(part, 1, c);
        p.rect_filled(Rect::from_min_size(part.min, vec2(part.width(), (r.height() * 0.4).max(1.0))), 1, Color32::from_white_alpha(34));
    }

    // Things to press.

    /// Notes that something can be pressed, and says so by pointer and sound.
    pub fn lively(&mut self, r: &Response) {
        if r.hovered() || r.dragged() { self.cursor = Cursor::Hand; self.mem.hot = Some(r.id); if self.mem.was_hot != Some(r.id) && r.hovered() { self.sound("hover") } }
    }
    /// Keeps where a control is, for those who play without a hand on the mouse.
    pub fn name(&mut self, ui: &Ui, salt: &dyn std::fmt::Debug, r: Rect) {
        let r = r.intersect(ui.clip_rect()).intersect(self.room);
        if r.width() < 4.0 || r.height() < 4.0 { return }
        let s: String = format!("{salt:?}").chars().filter(|c| !"\"()".contains(*c)).collect();
        self.hot.push((format!("{}/{}", self.place, s.replace(", ", "/")), r));
    }
    pub fn spot(&mut self, ui: &Ui, salt: impl Hash + std::fmt::Debug, r: Rect) -> Response { self.name(ui, &salt, r); let a = ui.interact(r, ui.scope_id().with(salt), Sense::click()); self.lively(&a); a }

    pub fn button(&mut self, ui: &Ui, salt: impl Hash + std::fmt::Debug, r: Rect, s: &str, key: Key) -> bool {
        let p = ui.painter();
        if key == Key::Off {
            self.name(ui, &salt, r);
            let off = ui.interact(r, ui.scope_id().with(salt), Sense::click());
            self.nine(p, "button_off", r);
            self.fit(p, r.shrink2(vec2(8.0, 0.0)), C, s, LABEL, FAINT);
            if off.hovered() { self.cursor = Cursor::Refuse }
            if off.clicked() { self.sound("refuse") }
            return false;
        }
        let a = self.spot(ui, salt, r);
        let down = a.is_pointer_button_down_on();
        self.nine(p, if down { "button_down" } else if a.hovered() { "button_hover" } else { "button" }, r);
        let c = if key == Key::Main { AMBER } else { INK };
        self.fit(p, r.shrink2(vec2(8.0, 0.0)).translate(vec2(0.0, f32::from(u8::from(down)))), C, s, LABEL, if a.hovered() { mix(c, Color32::WHITE, 0.35) } else { c });
        if a.clicked() { self.sound("press"); true } else { false }
    }
    /// Words that can be pressed.
    pub fn link(&mut self, ui: &Ui, salt: impl Hash + std::fmt::Debug, at: Pos2, align: Align2, s: &str, t: Type, c: Color32) -> bool {
        let g = self.galley(s, t, f32::INFINITY);
        let r = align.anchor_size(at, g.size());
        let a = self.spot(ui, salt, r.expand2(vec2(4.0, 3.0)));
        self.text(ui.painter(), at, align, s, t, if a.hovered() { mix(c, Color32::WHITE, 0.4) } else { c });
        if a.hovered() { ui.painter().line_segment([r.left_bottom(), r.right_bottom()], Stroke::new(1.0, fade(c, 0.7))); }
        if a.clicked() { self.sound("press"); true } else { false }
    }
    /// A round button of the skin: `close`, `check`, `arrow_*`.
    pub fn knob(&mut self, ui: &Ui, salt: impl Hash + std::fmt::Debug, at: Pos2, size: f32, name: &str, on: bool) -> bool {
        let r = Rect::from_center_size(at, Vec2::splat(size));
        let a = self.spot(ui, salt, r);
        let tint = if !on { Color32::from_white_alpha(70) } else if a.is_pointer_button_down_on() { Color32::from_gray(180) } else if a.hovered() { Color32::WHITE } else { Color32::from_gray(218) };
        if !self.art.part(ui.painter(), name, r, tint) {
            ui.painter().circle(at, size / 2.0 - 1.0, if name == "close" { Color32::from_rgb(120, 34, 28) } else { Color32::from_rgb(56, 60, 57) }, Stroke::new(1.5, Color32::from_gray(100)));
            let s = match name { "close" => "×", "arrow_left" => "←", "arrow_right" => "→", "arrow_up" => "↑", "arrow_down" => "↓", _ => "·" };
            self.text(ui.painter(), at, C, s, STRONG, INK);
        }
        if a.clicked() { self.sound(if on { "press" } else { "refuse" }); on } else { false }
    }
    /// A row of tabs. Gives the one that was pressed.
    pub fn tabs(&mut self, ui: &Ui, salt: &str, r: Rect, names: &[&str], on: usize) -> Option<usize> {
        let wide = (r.width() / names.len() as f32).min(150.0);
        let mut pressed = None;
        for (i, n) in names.iter().enumerate() {
            let t = rect(r.left() + i as f32 * wide, r.top(), wide, r.height());
            let a = self.spot(ui, (salt, i), t);
            self.nine(ui.painter(), if i == on { "tab_on" } else { "tab" }, t);
            self.fit(ui.painter(), t.shrink2(vec2(8.0, 0.0)).translate(vec2(0.0, 2.0)), C, *n, LABEL, if i == on { INK } else if a.hovered() { mix(DIM, INK, 0.7) } else { DIM });
            if a.clicked() && i != on { self.sound("tab"); pressed = Some(i) }
        }
        pressed
    }
    pub fn field(&mut self, ui: &mut Ui, salt: impl Hash + std::fmt::Debug, r: Rect, text: &mut String, hint: &str, secret: bool, limit: usize) -> Response {
        self.nine(ui.painter(), "field", r);
        self.name(ui, &salt, r);
        let id = ui.scope_id().with(salt);
        let inside = r.shrink2(vec2(12.0, 0.0));
        let before = text.len();
        let whole = ui.interact(r, id.with("room"), Sense::click());
        let tall = 22.0;
        let line = Rect::from_center_size(inside.center(), vec2(inside.width(), tall));
        let a = ui.place(line, egui::TextEdit::singleline(text).id(id).frame(egui::Frame::NONE).margin(egui::Margin::ZERO).font(FontId::from(BODY)).text_color(INK).password(secret).char_limit(limit).desired_width(line.width()).align(egui::Align2::LEFT_CENTER)).interact(Sense::click());
        if text.is_empty() { self.fit(ui.painter(), inside, L, hint, BODY, fade(FAINT, if a.has_focus() { 0.6 } else { 0.9 })); }
        if a.has_focus() { ui.painter().rect_stroke(r.shrink(3.0), 2, Stroke::new(1.0, fade(AMBER, 0.55)), egui::StrokeKind::Inside); }
        if whole.clicked() && !a.has_focus() { ui.memory_mut(|m| m.request_focus(id)) }
        if a.hovered() || whole.hovered() { self.cursor = Cursor::Text }
        if text.len() != before { self.sound("type") }
        a
    }
    /// A field whose old words are gone as soon as one types.
    pub fn seek(&mut self, ui: &mut Ui, salt: impl Hash + std::fmt::Debug + Copy, r: Rect, text: &mut String, hint: &str, limit: usize) -> Response {
        let a = self.field(ui, salt, r, text, hint, false, limit);
        if a.gained_focus() && let Some(mut state) = egui::text_edit::TextEditState::load(self.ctx, a.id) {
            use egui::text::{CCursor, CCursorRange};
            state.cursor.set_char_range(Some(CCursorRange::two(CCursor::new(0), CCursor::new(text.chars().count()))));
            state.store(self.ctx, a.id);
        }
        a
    }
    /// A lever from 0 to 1. Gives the new place while it is moved.
    pub fn slider(&mut self, ui: &Ui, salt: impl Hash + std::fmt::Debug, r: Rect, value: f32) -> Option<f32> {
        self.name(ui, &salt, r);
        let a = ui.interact(r, ui.scope_id().with(salt), Sense::click_and_drag());
        self.lively(&a);
        let p = ui.painter();
        let groove = Rect::from_center_size(r.center(), vec2(r.width() - 14.0, 6.0));
        self.gauge(p, groove, value, fade(AMBER, 0.75));
        for i in 0..=10 { let x = groove.left() + groove.width() * i as f32 / 10.0; p.line_segment([pos2(x, groove.bottom() + 4.0), pos2(x, groove.bottom() + if i % 5 == 0 { 9.0 } else { 7.0 })], Stroke::new(1.0, fade(DIM, 0.5))); }
        let knob = Rect::from_center_size(pos2(groove.left() + groove.width() * value.clamp(0.0, 1.0), groove.center().y), vec2(14.0, 24.0));
        self.nine(p, if a.dragged() { "button_down" } else if a.hovered() { "button_hover" } else { "button" }, knob);
        p.line_segment([knob.center_top() + vec2(0.0, 6.0), knob.center_bottom() - vec2(0.0, 6.0)], Stroke::new(1.5, INK));
        if a.dragged() || a.clicked() { let x = a.interact_pointer_pos()?.x; let v = ((x - groove.left()) / groove.width()).clamp(0.0, 1.0); return Some((v * 20.0).round() / 20.0) }
        None
    }
    /// A switch with its words. Gives true when it was pressed.
    pub fn switch(&mut self, ui: &Ui, salt: impl Hash + std::fmt::Debug, r: Rect, s: &str, on: bool) -> bool {
        let a = self.spot(ui, salt, r);
        let p = ui.painter();
        let track = rect(r.right() - 50.0, r.center().y - 11.0, 50.0, 22.0);
        self.nine(p, "field", track);
        let knob = rect(if on { track.right() - 25.0 } else { track.left() + 3.0 }, track.top() + 3.0, 22.0, 16.0);
        self.nine(p, if a.hovered() { "button_hover" } else { "button" }, knob);
        p.circle_filled(pos2(if on { track.left() + 13.0 } else { track.right() - 13.0 }, track.center().y), 3.0, if on { AMBER } else { Color32::from_gray(50) });
        self.fit(p, r.with_max_x(track.left() - 8.0), L, s, BODY, if a.hovered() { INK } else { DIM });
        if a.clicked() { self.sound("press"); true } else { false }
    }
    /// A number between two arrows, for amounts.
    pub fn count(&mut self, ui: &mut Ui, salt: &str, r: Rect, n: &mut u16, top: u16) {
        let top = top.max(1);
        *n = (*n).clamp(1, top);
        let step = if ui.input(|i| i.modifiers.shift) { 10 } else { 1 };
        if self.knob(ui, (salt, 0), r.left_center() + vec2(14.0, 0.0), 26.0, "arrow_left", *n > 1) { *n = n.saturating_sub(step).max(1) }
        if self.knob(ui, (salt, 1), r.right_center() - vec2(14.0, 0.0), 26.0, "arrow_right", *n < top) { *n = n.saturating_add(step).min(top) }
        let well = r.shrink2(vec2(30.0, 1.0));
        // While one types, the words of the field count, also when they are none or too many.
        let id = ui.scope_id().with((salt, 2));
        let typed = ui.memory(|m| m.has_focus(id)).then(|| ui.data(|d| d.get_temp::<String>(id))).flatten();
        let mut text = typed.unwrap_or_else(|| n.to_string());
        let a = self.seek(ui, (salt, 2), well, &mut text, "", 4);
        text.retain(|c| c.is_ascii_digit());
        if a.changed() && let Ok(v) = text.parse::<u16>() { *n = v.clamp(1, top) }
        ui.data_mut(|d| d.insert_temp(id, text));
        if a.hovered() && !a.has_focus() { let turn = ui.input(|i| i.smooth_scroll_delta().y); if turn.abs() > 3.0 { *n = if turn > 0.0 { n.saturating_add(1).min(top) } else { n.saturating_sub(1).max(1) } } }
    }

    /// A window too low for everything at its usual size.
    pub fn low(&self) -> bool { self.room.height() < 640.0 }

    /// A window on something taller. The closure draws from the top left it is given and says how tall it was.
    pub fn scroll(&mut self, ui: &mut Ui, salt: impl Hash + std::fmt::Debug, r: Rect, draw: impl FnOnce(&mut Self, &mut Ui, Rect) -> f32) {
        let id = ui.scope_id().with(salt);
        let (mut offset, tall) = self.mem.scrolls.get(&id).copied().unwrap_or((0.0, 0.0));
        let most = (tall - r.height()).max(0.0);
        if ui.rect_contains_pointer(r) && self.mem.carry.is_none() && most > 0.0 {
            // Fingers push the list itself.
            let turn = ui.input(|i| if self.mem.touch && i.pointer.is_decidedly_dragging() { i.pointer.delta().y } else { i.smooth_scroll_delta().y });
            if self.mem.was_wheel.is_none_or(|w| w == id) { offset -= turn }
            if turn == 0.0 || turn > 0.0 && offset > 0.0 || turn < 0.0 && offset < most { self.mem.wheel = Some(id) }
        }
        let bar = Rect::from_min_max(pos2(r.right() - 12.0, r.top()), r.max);
        if most > 0.0 {
            let grip = (bar.height() * r.height() / tall).max(34.0);
            let a = ui.interact(bar, id.with("bar"), Sense::click_and_drag());
            if let Some(at) = a.interact_pointer_pos().filter(|_| a.dragged() || a.is_pointer_button_down_on()) { offset = (at.y - bar.top() - grip / 2.0) / (bar.height() - grip) * most }
            offset = offset.clamp(0.0, most);
            self.nine(ui.painter(), "scroll", bar);
            let g = rect(bar.left() + 1.0, bar.top() + (bar.height() - grip) * offset / most, bar.width() - 2.0, grip);
            self.art.nine(ui.painter(), "scroll_grip", g, if a.hovered() || a.dragged() { Color32::WHITE } else { Color32::from_gray(200) });
            if a.hovered() || a.dragged() { self.cursor = Cursor::Hand }
        } else { offset = 0.0 }
        let inside = Rect::from_min_max(r.min, pos2(if most > 0.0 { bar.left() - 6.0 } else { r.right() }, r.max.y));
        let mut child = ui.new_child(UiBuilder::new().max_rect(inside).id_salt(("scroll", id.value())));
        child.set_clip_rect(ui.clip_rect().intersect(inside.expand2(vec2(3.0, 0.0))));
        let start = Rect::from_min_size(inside.min - vec2(0.0, offset.round()), vec2(inside.width(), r.height()));
        let tall = draw(self, &mut child, start);
        if tall > r.height() + offset + 1.0 { self.fade_edge(ui.painter(), Rect::from_min_max(pos2(inside.left(), r.bottom() - 18.0), inside.max)) }
        self.mem.scrolls.insert(id, (offset, tall));
    }
    fn fade_edge(&self, p: &Painter, r: Rect) {
        let mut m = egui::Mesh::default();
        for (at, c) in [(r.left_top(), Color32::TRANSPARENT), (r.right_top(), Color32::TRANSPARENT), (r.right_bottom(), Color32::from_black_alpha(130)), (r.left_bottom(), Color32::from_black_alpha(130))] { m.colored_vertex(at, c) }
        m.add_triangle(0, 1, 2);
        m.add_triangle(0, 2, 3);
        p.add(Shape::mesh(m));
    }

    // Surfaces.

    /// A piece of the interface over the world. It keeps the pointer from what is under it.
    pub fn surface<T>(&mut self, name: &str, order: Order, r: Rect, draw: impl FnOnce(&mut Self, &mut Ui) -> T) -> T { self.pane(name, order, r, true, draw) }
    /// A surface that lets the pointer through to the world unless it is `live`.
    pub fn pane<T>(&mut self, name: &str, order: Order, r: Rect, live: bool, draw: impl FnOnce(&mut Self, &mut Ui) -> T) -> T {
        self.place = name.to_string();
        if order != Order::Background { self.laid.push(r) }
        egui::Area::new(Id::unique(name)).order(order).interactable(live).fixed_pos(r.min).default_size(r.size()).constrain(false).fade_in(false).show(self.ctx, |ui| {
            ui.expand_to_include_rect(r);
            ui.set_clip_rect(self.room.expand(40.0));
            ui.set_opacity(self.power);
            draw(self, ui)
        }).inner
    }
    /// Paints under every surface, and the pointer does not notice.
    pub fn under(&self) -> Painter { let mut p = self.ctx.layer_painter(egui::LayerId::background()); p.set_opacity(self.power); p }
    pub fn above(&self, name: &str) -> Painter { self.ctx.layer_painter(egui::LayerId::new(Order::Tooltip, Id::unique(name))) }

    // Carrying.

    /// Gives what was let go over this rectangle.
    pub fn dropped(&mut self, ui: &Ui, r: Rect) -> Option<Carry> {
        if self.mem.carry.is_some() && ui.input(|i| i.pointer.button_released(PointerButton::Primary)) && ui.rect_contains_pointer(r) { self.mem.carry.take() } else { None }
    }
    pub fn over_with(&self, ui: &Ui, r: Rect) -> bool { self.mem.carry.is_some() && ui.rect_contains_pointer(r) }

    // Tips.

    pub fn tip(&mut self, t: Tip) { if self.mem.carry.is_none() { self.tips.push(t) } }

    /// Lays a tip out, and paints it when there is a painter.
    fn tip_rows(&mut self, tip: &Tip, at: Option<(Painter, Pos2)>) -> Vec2 {
        let wide = tip.wide;
        let mut y = 0.0;
        let mut most: f32 = 0.0;
        for row in &tip.lines {
            match row {
                Row::Text(s, t, c) => { let g = self.galley(s.clone(), *t, wide); most = most.max(g.size().x); if let Some((p, o)) = &at { self.put(p, Rect::from_min_size(*o + vec2(0.0, y), g.size()), g.clone(), *c) } y += g.size().y }
                Row::Head(s, c, right) => {
                    let side = if right.is_empty() { 0.0 } else { self.width(right, SMALL) + 14.0 };
                    let g = self.galley(s.clone(), HEAD, wide - side);
                    most = most.max(g.size().x + side);
                    if let Some((p, o)) = &at { self.put(p, Rect::from_min_size(*o + vec2(0.0, y), g.size()), g.clone(), *c); if side > 0.0 { self.text(p, pos2(o.x + tip.wide, o.y + y + 4.0), RT, right.clone(), SMALL, DIM); } }
                    y += g.size().y;
                }
                Row::Pair(a, ca, b, cb) => { let w = self.width(a, SMALL) + self.width(b, SMALL_FIGURE) + 20.0; most = most.max(w); if let Some((p, o)) = &at { let mid = o.y + y + 10.0; self.text(p, pos2(o.x, mid), L, a.clone(), SMALL, *ca); self.text(p, pos2(o.x + tip.wide, mid), R, b.clone(), SMALL_FIGURE, *cb); } y += 20.0 }
                Row::Rule => { if let Some((p, o)) = &at { self.rule(p, o.x, o.x + tip.wide, o.y + y + 5.0) } y += 11.0 }
                Row::Gap(h) => y += h,
            }
        }
        vec2(most, y)
    }
    /// Paints the tips of this picture side by side, beside what they speak of.
    pub fn show_tips(&mut self) {
        let mut tips = std::mem::take(&mut self.tips);
        if tips.is_empty() { return }
        // One that is taller than the window goes on beside itself.
        let mut i = 0;
        while i < tips.len() {
            let tall = self.tip_rows(&tips[i], None).y;
            if tall > self.room.height() - 40.0 && tips[i].lines.len() > 3 {
                let mut half = Tip { lines: vec![], ..tips[i].clone() };
                let mut n = 1;
                while n < tips[i].lines.len() - 1 && { half.lines = tips[i].lines[..n].to_vec(); self.tip_rows(&half, None).y < tall * 0.55 } { n += 1 }
                half.lines = tips[i].lines.split_off(n);
                if matches!(half.lines.first(), Some(Row::Rule | Row::Gap(_))) { half.lines.remove(0); }
                tips.insert(i + 1, half);
                i += 1;
            }
            i += 1;
        }
        let p = self.above("tips");
        let pad = vec2(16.0, 13.0);
        let sizes: Vec<Vec2> = tips.iter_mut().map(|t| { let s = self.tip_rows(t, None); t.wide = s.x.min(t.wide).max(120.0); let s = self.tip_rows(t, None); vec2(t.wide, s.y) + pad * 2.0 }).collect();
        let near = tips[0].beside.unwrap_or_else(|| Rect::from_min_size(self.ctx.pointer_latest_pos().unwrap_or_default(), vec2(14.0, 18.0)));
        // What does not fit into the window at all is left out.
        let mut n = sizes.len();
        let mut total: f32 = sizes.iter().map(|s| s.x + 6.0).sum();
        while n > 1 && total > self.room.width() - 8.0 { n -= 1; total -= sizes[n].x + 6.0 }
        let left = near.left() - 2.0 - total >= self.room.left();
        let right = near.right() + 8.0 + total < self.room.right() || !left;
        let mut x = if right { (near.right() + 8.0).min(self.room.right() - total).max(4.0) } else { near.left() - 8.0 - sizes[0].x };
        for (i, (t, s)) in tips.iter().zip(&sizes).enumerate().take(n) {
            let y = near.top().min(self.room.bottom() - s.y - 8.0).max(6.0);
            let r = Rect::from_min_size(pos2(x, y), *s);
            self.shade(&p, r);
            self.nine(&p, "tooltip", r);
            if let Some(c) = t.edge { p.rect_filled(Rect::from_min_max(r.min + vec2(7.0, 6.0), pos2(r.right() - 7.0, r.top() + 8.0)), 0, c); }
            self.tip_rows(t, Some((p.clone(), r.min + pad)));
            if right { x += s.x + 6.0 } else { x -= sizes.get(i + 1).map_or(0.0, |n| n.x + 6.0) }
        }
    }

    /// Closes the picture: what is under the pointer now becomes what was.
    /// Whether something that acts in the game is pressed: by a finger when it goes down, by a mouse when it lifts.
    pub fn struck(&self, a: &Response) -> bool { if self.mem.touch { a.is_pointer_button_down_on() && a.ctx.input(|i| i.pointer.any_pressed()) } else { a.clicked() } }
    pub fn finish(&mut self) { self.mem.was_hot = self.mem.hot.take(); self.mem.was_wheel = self.mem.wheel.take() }
}

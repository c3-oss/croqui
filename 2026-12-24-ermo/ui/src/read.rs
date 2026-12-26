//! Notes that lie about: each on what it was written on.

use crate::Panel;
use crate::State;
use crate::art::dice;
use crate::kit::*;
use crate::look::*;
use crate::state::*;
use egui::epaint::TextShape;
use egui::text::{LayoutJob, TextFormat};
use egui::{Color32, Galley, Id, Mesh, Order, Painter, Pos2, Rect, Shape, Stroke, StrokeKind, Vec2, pos2, vec2};
use rules::content::{Note, Print};
use rules::numbers;
use rules::person::Character;
use std::sync::Arc;

/// Pixels of the smallest letters of a note.
const LEAST_READ: f32 = 16.0;

/// Something flat that lies a little askew. Places on it are counted from its middle.
#[derive(Clone, Copy)]
struct Flat { mid: Pos2, size: Vec2, turn: f32 }
impl Flat {
    fn at(&self, x: f32, y: f32) -> Pos2 { let (s, c) = self.turn.sin_cos(); self.mid + vec2(x * c - y * s, x * s + y * c) }
    fn half(&self) -> Vec2 { self.size / 2.0 }
    /// Its edge, clockwise from the upper left. `rough` says how far a place on a side was torn: 0 top, 1 right, 2 bottom, 3 left.
    fn edge(&self, step: f32, rough: impl Fn(usize, i32) -> f32) -> Vec<Vec2> {
        let h = self.half();
        let corners = [vec2(-h.x, -h.y), vec2(h.x, -h.y), vec2(h.x, h.y), vec2(-h.x, h.y)];
        let mut out = vec![];
        for side in 0..4 {
            let (a, b) = (corners[side], corners[(side + 1) % 4]);
            let n = ((b - a).length() / step).ceil().max(1.0) as i32;
            let inward = [vec2(0.0, 1.0), vec2(-1.0, 0.0), vec2(0.0, -1.0), vec2(1.0, 0.0)][side];
            for i in 0..n { out.push(a + (b - a) * (i as f32 / n as f32) + inward * rough(side, i)) }
        }
        out
    }
    /// Fills an edge. With a texture, its grain keeps its size whatever the size of the sheet.
    fn fill(&self, p: &Painter, edge: &[Vec2], grow: f32, off: Vec2, grain: Option<(egui::TextureId, Vec2)>, c: Color32) {
        let mut m = grain.map_or_else(Mesh::default, |g| Mesh::with_texture(g.0));
        let mut put = |q: Vec2| { let uv = grain.map_or(egui::epaint::WHITE_UV, |g| (g.1 + (q + self.half()) / 760.0).to_pos2()); m.vertices.push(egui::epaint::Vertex { pos: self.at(q.x, q.y) + off, uv, color: c }) };
        put(Vec2::ZERO);
        for q in edge { put(*q + vec2(q.x.signum(), q.y.signum()) * grow) }
        let n = edge.len() as u32;
        for i in 0..n { m.add_triangle(0, 1 + i, 1 + (i + 1) % n) }
        p.add(Shape::mesh(m));
    }
    /// Meshes have hard steps along a slope: a thin line in the color of the sheet takes them away.
    fn trim(&self, p: &Painter, edge: &[Vec2], c: Color32) { p.add(Shape::closed_line(edge.iter().map(|q| self.at(q.x, q.y)).collect(), Stroke::new(1.3, c))); }
    fn shadow(&self, p: &Painter, edge: &[Vec2], far: f32) { for i in (0..7u8).rev() { let k = f32::from(i); self.fill(p, edge, k * far / 6.0 - 2.0, vec2(far * 0.18, far * 0.42), None, Color32::from_black_alpha(34 - i * 4)) } }
    /// A darker rim that fades inward.
    fn rim(&self, p: &Painter, edge: &[Vec2], deep: f32, c: Color32) {
        let mut m = Mesh::default();
        let h = self.half();
        for q in edge {
            m.colored_vertex(self.at(q.x, q.y), c);
            m.colored_vertex(self.at(q.x.clamp(deep - h.x, h.x - deep), q.y.clamp(deep - h.y, h.y - deep)), Color32::TRANSPARENT);
        }
        let n = edge.len() as u32 * 2;
        for i in (0..n).step_by(2) { m.add_triangle(i, i + 1, (i + 2) % n); m.add_triangle(i + 1, (i + 2) % n, (i + 3) % n) }
        p.add(Shape::mesh(m));
    }
    /// Bands of light and shade across it: places along `x` or `y`, and their colors.
    fn bands(&self, p: &Painter, across: bool, stops: &[(f32, Color32)]) {
        let h = self.half();
        let mut m = Mesh::default();
        for (t, c) in stops { for e in [-1.0, 1.0] { let q = if across { vec2(*t, e * h.y) } else { vec2(e * h.x, *t) }; m.colored_vertex(self.at(q.x, q.y), *c) } }
        for i in 0..stops.len().saturating_sub(1) as u32 { let i = i * 2; m.add_triangle(i, i + 1, i + 2); m.add_triangle(i + 1, i + 2, i + 3) }
        p.add(Shape::mesh(m));
    }
    /// Where paper was folded.
    fn crease(&self, p: &Painter, across: bool, at: f32) {
        self.bands(p, across, &[(at - 26.0, Color32::TRANSPARENT), (at - 1.0, Color32::from_black_alpha(26)), (at, Color32::from_black_alpha(62)), (at + 0.8, Color32::from_white_alpha(70)), (at + 5.0, Color32::from_white_alpha(26)), (at + 30.0, Color32::TRANSPARENT)]);
    }
    fn write(&self, p: &Painter, x: f32, y: f32, g: &Arc<Galley>, c: Color32) { p.add(TextShape::new(self.at(x, y), g.clone(), c).with_angle(self.turn)); }
}

/// What a part of a note was written with. Its size is a share of the main one.
#[derive(Clone, Copy)]
struct Pen { face: Face, share: f32, apart: f32, color: Color32, /** Its own distance between lines, where the sheet has no rules. */ lead: Option<f32> }
/// The color comes with the sheet.
const INKED: Color32 = Color32::PLACEHOLDER;
const fn pen(face: Face, share: f32, color: Color32) -> Pen { Pen { face, share, apart: 0.0, color, lead: None } }

/// Takes a text apart where someone says how it was written: `(Under it, in another hand:)`. Those words get the second pen, and what follows them the third.
fn hands(s: &str, first: Pen, says: Pen, other: Pen) -> Vec<(String, Pen)> {
    let mut out = vec![];
    let (mut rest, mut now, mut from) = (s, first, 0);
    while let Some((a, b)) = rest[from..].find('(').and_then(|a| Some((from + a, from + a + rest[from + a..].find(')')? + 1))) {
        // `(4)` belongs to the text.
        if rest[a..b].chars().all(|c| !c.is_lowercase()) { from = b; continue }
        if !rest[..a].trim().is_empty() { out.push((rest[..a].trim().into(), now)) }
        out.push((rest[a..b].into(), says));
        (rest, now, from) = (&rest[b..], other, 0);
    }
    if !rest.trim().is_empty() { out.push((rest.trim().into(), now)) }
    out
}

fn salt(id: &str) -> u32 { id.bytes().fold(2_166_136_261, |h, b| (h ^ u32::from(b)).wrapping_mul(16_777_619)) }

/// A sheet that carries what its reader did.
fn filled(me: &Character, s: &str) -> String {
    let locker = match me.flags.get("signed_for") { Some(1) => me.name.as_str(), Some(2) => "E. Halloran", _ => "nobody" };
    s.replace("{name}", &me.name).replace("{locker}", locker).replace("{days}", &(1 + me.played / numbers::DAY as u32).to_string())
}

impl Kit<'_> {
    /// Lays a text out in the largest letters that keep it in its room: from `most` points down to sixteen pixels, in a wider sheet before they get small.
    fn set_out(&self, parts: &[(String, Pen)], most: f32, lead: f32, wide: &[f32], high: f32) -> (Arc<Galley>, f32) {
        let least = (LEAST_READ / self.ctx.zoom_factor()).min(most);
        let lay = |size: f32, w: f32| {
            let mut job = LayoutJob::default();
            for (i, (s, pen)) in parts.iter().enumerate() {
                if i > 0 && let Some(f) = job.sections.last().map(|s| s.format.clone()) { job.append("\n", 0.0, f) }
                let own = (size * pen.share).max(least);
                job.append(s, 0.0, TextFormat { font_id: Type(pen.face, own).into(), color: pen.color, line_height: Some(pen.lead.map_or(size * lead, |l| own * l).round()), extra_letter_spacing: pen.apart, ..TextFormat::default() });
            }
            job.wrap.max_width = w;
            self.ctx.fonts_mut(|f| f.layout_job(job))
        };
        let last = wide.last().copied().unwrap_or(400.0);
        for (w, floor) in wide.iter().map(|w| (*w, (most * 0.84).max(least))).chain([(last, least)]) {
            let mut size = most;
            loop {
                let g = lay(size, w);
                if g.size().y <= high { return (g, size) }
                if size <= floor { break }
                size = (size - 1.0).max(floor);
            }
        }
        (lay(least, last), least)
    }

    /// The note that is being read, beside the character.
    pub fn note(&mut self, s: &mut State) {
        let Some((id, since)) = s.note else { return };
        let n = id.get();
        let own = self.view.me.as_deref().filter(|_| n.text.contains('{')).map(|me| Note { text: filled(me, &n.text), ..n.clone() });
        let n = own.as_ref().unwrap_or(n);
        // Between the edge of the window and the character, above the vessels. In a low window letters that can be read come first.
        let free = if self.low() { Rect::from_min_max(self.room.min + vec2(14.0, 10.0), pos2(self.room.center().x + 110.0, self.room.bottom() - 62.0)) } else { Rect::from_min_max(self.room.min + vec2(14.0, 14.0), pos2(self.room.center().x - 74.0, self.room.bottom() - 196.0)) };
        let steady = self.view.settings.steady;
        let come = if steady { 1.0 } else { 1.0 - (1.0 - ((self.now - since) as f32 / 0.18).clamp(0.0, 1.0)).powi(3) };
        let age = (self.now - since) as f32;
        let free = free.translate(vec2(0.0, 16.0 * (1.0 - come)));
        let least = self.leaf(None, n, free, age, come);
        // A little above the middle, clear of the talk, and never out of the window.
        let free = free.translate(vec2((self.room.left() + 8.0 - least.left()).max(0.0), -((free.height() - least.height()) / 2.0).clamp(0.0, 46.0)));
        let r = self.leaf(None, n, free, age, come);
        let foot = rect(r.center().x - 74.0, r.bottom() + 16.0, 148.0, 28.0);
        s.shapes.push((Panel::Note, r));
        self.surface("Note", Order::Foreground, r.union(foot), |k, ui| {
            ui.set_opacity(k.power * come);
            let p = ui.painter().clone();
            let whole = ui.interact(r, Id::unique("note"), egui::Sense::click());
            k.leaf(Some(&p), n, free, age, come);
            let a = k.spot(ui, "close", foot);
            k.nine(&p, "tape", foot);
            let key = k.key(Action::Use);
            let long = k.width(key, TINY).max(8.0) + 18.0 + k.width("Put it down", SMALL_STRONG);
            let c = k.keycap(&p, pos2(foot.center().x - long / 2.0, foot.center().y - 9.5), key);
            k.text(&p, pos2(c.right() + 7.0, foot.center().y), L, "Put it down", SMALL_STRONG, if a.hovered() { INK } else { DIM });
            if whole.hovered() { k.cursor = Cursor::Hand }
            if a.clicked() || whole.clicked() { k.shut(s, Panel::Note) }
        });
    }
    /// Paints a note, or only says where it will lie.
    fn leaf(&mut self, p: Option<&Painter>, n: &Note, free: Rect, age: f32, come: f32) -> Rect {
        match n.print {
            Print::Paper => self.paper(p, n, free, come), Print::Board => self.slip(p, n, free, age), Print::Wall => self.wall(p, n, free), Print::Screen => self.screen(p, n, free),
            Print::Receipt => self.receipt(p, n, free), Print::Underwriter => self.card(p, n, free), Print::Attendant => self.dots(p, n, free, age), Print::Sight => self.sight(p, n, free),
        }
    }
    fn grain(&mut self, salt: u32) -> Option<(egui::TextureId, Vec2)> { Some((self.art.own(self.ctx).grain.id(), vec2(dice(1, 0, salt), dice(2, 0, salt)) * 0.12)) }

    /// A torn sheet, folded twice, written by hand on faint rules.
    fn paper(&mut self, p: Option<&Painter>, n: &Note, free: Rect, come: f32) -> Rect {
        let salt = salt(&n.id);
        let pad = vec2(44.0, 38.0);
        let parts = hands(&n.text, pen(Face::Hand, 1.0, INKED), pen(Face::Note, 0.72, Color32::from_rgb(0x6a, 0x52, 0x34)), pen(Face::Hand, 1.0, Color32::from_rgb(0x14, 0x14, 0x16)));
        let (g, size) = self.set_out(&parts, 30.0, 1.3, &[390.0, 480.0, 560.0], free.height() - pad.y * 2.0 - 12.0);
        let f = Flat { mid: free.center(), size: vec2(g.size().x.max(230.0), g.size().y.max(96.0)) + pad * 2.0, turn: -0.024 + 0.03 * dice(3, 0, salt) - 0.06 * (1.0 - come) };
        let r = Rect::from_center_size(f.mid, f.size + vec2(8.0, 12.0));
        let Some(p) = p else { return r };
        let torn = [dice(4, 0, salt) > 0.6, false, true, dice(4, 0, salt) <= 0.6];
        let rough = |far: f32| move |side: usize, i: i32| {
            let at = |k: i32| dice(k, side as i32, salt);
            let (k, t) = (i.div_euclid(5), i.rem_euclid(5) as f32 / 5.0);
            if torn[side] { far * (7.0 * (at(k) + (at(k + 1) - at(k)) * t) + 2.4 * at(i + 999)) } else { 0.7 * at(i) }
        };
        let (edge, fiber) = (f.edge(4.0, rough(1.0)), f.edge(4.0, rough(0.62)));
        let grain = self.grain(salt);
        f.shadow(p, &edge, 22.0);
        f.fill(p, &fiber, 0.0, Vec2::ZERO, None, Color32::from_rgb(0xec, 0xe6, 0xd6));
        f.trim(p, &fiber, Color32::from_rgb(0xe4, 0xdd, 0xc9));
        f.fill(p, &edge, 0.0, Vec2::ZERO, grain, Color32::from_rgb(0xe2, 0xd8, 0xbc));
        f.rim(p, &edge, 20.0, Color32::from_rgba_unmultiplied(92, 62, 24, 40));
        let (h, line) = (f.half(), (size * 1.3).round());
        let mut y = pad.y - h.y + line * 0.93;
        while y < h.y - 16.0 { p.line_segment([f.at(9.0 - h.x, y), f.at(h.x - 2.0, y)], Stroke::new(1.0, Color32::from_rgba_unmultiplied(70, 96, 130, 46))); y += line }
        f.write(p, pad.x - h.x, pad.y - h.y, &g, Color32::from_rgba_unmultiplied(0x1d, 0x25, 0x48, 240));
        f.crease(p, true, h.x * (0.1 * dice(5, 0, salt) - 0.05));
        if f.size.y > 260.0 { f.crease(p, false, h.y * (0.16 * dice(6, 0, salt) - 0.1)) }
        r
    }

    /// A typed slip that hangs from one pin.
    fn slip(&mut self, p: Option<&Painter>, n: &Note, free: Rect, age: f32) -> Rect {
        let salt = salt(&n.id);
        let (side, head, foot) = (36.0, 54.0, 38.0);
        let parts = hands(&n.text, pen(Face::Typed, 1.0, INKED), pen(Face::Note, 0.86, Color32::from_rgb(0x74, 0x5e, 0x40)), pen(Face::Hand, 1.3, Color32::from_rgb(0x1f, 0x2c, 0x5c)));
        let (g, _) = self.set_out(&parts, 22.0, 1.3, &[340.0, 430.0, 540.0], free.height() - head - foot - 10.0);
        let size = vec2(g.size().x.max(220.0) + side * 2.0, g.size().y + head + foot);
        let swing = if self.view.settings.steady { 0.0 } else { 0.07 * (-2.4 * age).exp() * (age * 7.0).cos() };
        let turn = 0.012 * if dice(1, 1, salt) > 0.5 { 1.0 } else { -1.0 } + swing;
        let pin = pos2(free.center().x, free.center().y - size.y / 2.0 + 22.0);
        let (s, c) = turn.sin_cos();
        let f = Flat { mid: pin + vec2(-s, c) * (size.y / 2.0 - 22.0), size, turn };
        let r = Rect::from_center_size(free.center(), size + vec2(8.0, 6.0));
        let Some(p) = p else { return r };
        let edge = f.edge(12.0, |side, i| 0.8 * dice(i, side as i32, salt));
        let grain = self.grain(salt);
        f.shadow(p, &edge, 26.0);
        f.fill(p, &edge, 0.0, Vec2::ZERO, grain, Color32::from_rgb(0xea, 0xe3, 0xcd));
        f.trim(p, &edge, Color32::from_rgb(0xd2, 0xc9, 0xaf));
        f.rim(p, &edge, 24.0, Color32::from_rgba_unmultiplied(80, 60, 30, 34));
        let h = f.half();
        f.bands(p, false, &[(h.y - 84.0, Color32::TRANSPARENT), (h.y - 30.0, Color32::from_black_alpha(22)), (h.y - 6.0, Color32::from_white_alpha(46)), (h.y - 1.0, Color32::from_white_alpha(80))]);
        f.write(p, side - h.x, head - h.y, &g, Color32::from_rgba_unmultiplied(0x1c, 0x19, 0x16, 236));
        // The pin and what it throws on the slip.
        for i in 0..4u8 { p.circle_filled(pin + vec2(3.0 + f32::from(i), 5.0 + 1.5 * f32::from(i)), 8.5 - f32::from(i) * 0.6, Color32::from_black_alpha(34)); }
        for (off, far, c) in [(0.0, 8.5, (0x6e, 0x1d, 0x16)), (0.6, 7.6, (0xa8, 0x30, 0x24)), (1.8, 4.8, (0xc8, 0x4a, 0x3a)), (2.8, 1.8, (0xf4, 0xb8, 0xaa))] { p.circle_filled(pin - vec2(off, off), far, Color32::from_rgb(c.0, c.1, c.2)); }
        r
    }

    /// Nobody wrote it: plain letters in the dark.
    fn sight(&mut self, p: Option<&Painter>, n: &Note, free: Rect) -> Rect {
        let pad = vec2(64.0, 54.0);
        let (g, _) = self.set_out(&[(n.text.clone(), pen(Face::Note, 1.0, INKED))], 27.0, 1.34, &[390.0, 480.0, 540.0], free.height() - pad.y * 2.0);
        let r = Rect::from_center_size(free.center(), g.size() + pad * 2.0);
        let Some(p) = p else { return r };
        soft(p, r.expand(88.0), 150.0, None, Color32::from_black_alpha(230));
        p.galley_with_override_text_color(r.min + pad, g, INK);
        r
    }

    /// No sheet at all: paint on a wall, and the wall comes out of the dark around it.
    fn wall(&mut self, p: Option<&Painter>, n: &Note, free: Rect) -> Rect {
        let salt = salt(&n.id);
        let pad = vec2(64.0, 54.0);
        let paint = if dice(2, 0, salt) > 0.45 { Color32::from_rgb(0xde, 0xd8, 0xc6) } else { Color32::from_rgb(0xc8, 0x40, 0x2a) };
        let parts = hands(&n.text, pen(Face::Brush, 1.0, INKED), Pen { lead: Some(1.45), ..pen(Face::Note, 0.5, DIM) }, pen(Face::Hand, 0.84, Color32::from_rgb(0xe6, 0xe6, 0xe0)));
        let (g, size) = self.set_out(&parts, 48.0, 1.14, &[440.0, 540.0], free.height() - pad.y * 2.0);
        let f = Flat { mid: free.center(), size: g.size(), turn: -0.03 + 0.02 * dice(1, 0, salt) };
        let r = Rect::from_center_size(f.mid, g.size() + pad * 2.0);
        let Some(p) = p else { return r };
        let h = f.half();
        soft(p, r.expand(84.0), 150.0, None, Color32::from_black_alpha(185));
        let grain = self.grain(salt).map(|g| g.0);
        soft(p, r.expand(40.0), 105.0, grain, Color32::from_rgba_unmultiplied(40, 42, 42, 246));
        p.add(TextShape::new(f.at(-h.x + 1.5, -h.y + 2.5), g.clone(), DARK).with_override_text_color(Color32::from_black_alpha(120)).with_angle(f.turn));
        // Only paint runs, and it always stands first.
        let brush = g.rows.first().and_then(|r| r.row.glyphs.first()).filter(|_| parts[0].1.face == Face::Brush).map(|l| l.font_height);
        for (i, row) in g.rows.iter().enumerate() {
            for (j, l) in row.row.glyphs.iter().enumerate().filter(|(j, l)| Some(l.font_height) == brush && l.chr.is_alphabetic() && dice(*j as i32, i as i32, salt) > 0.88) {
                let at = f.at(row.pos.x + l.pos.x + l.advance_width * 0.45 - h.x, row.pos.y + l.pos.y - 3.0 - h.y);
                let long = size * (0.2 + 0.7 * dice(j as i32, i as i32 + 50, salt));
                p.line_segment([at, at + vec2(0.0, long)], Stroke::new(size * 0.05, paint));
                p.circle_filled(at + vec2(0.0, long), size * 0.038, paint);
            }
        }
        f.write(p, -h.x, -h.y, &g, paint);
        // The wall shows where the paint came off.
        let wear = self.art.own(self.ctx).wear.id();
        let edge = f.edge(400.0, |_, _| -8.0);
        f.fill(p, &edge, 0.0, Vec2::ZERO, Some((wear, vec2(dice(3, 0, salt), dice(4, 0, salt)) * 0.1)), Color32::from_rgba_unmultiplied(38, 40, 40, 170));
        r
    }

    /// The glass of an old terminal: green or white on black.
    fn screen(&mut self, p: Option<&Painter>, n: &Note, free: Rect) -> Rect {
        let salt = salt(&n.id);
        let pad = 46.0;
        let (g, size) = self.set_out(&[(n.text.clone(), pen(Face::Terminal, 1.0, INKED))], 32.0, 1.0, &[410.0, 480.0, 560.0], free.height() - pad * 2.0);
        let r = Rect::from_center_size(free.center(), vec2(g.size().x.max(300.0), g.size().y.max(120.0)) + Vec2::splat(pad * 2.0));
        let Some(p) = p else { return r };
        let steady = self.view.settings.steady;
        let light = if dice(1, 0, salt) > 0.35 { Color32::from_rgb(0x74, 0xf7, 0x9c) } else { Color32::from_rgb(0xdc, 0xe8, 0xe6) };
        self.shade(p, r);
        p.rect_filled(r, 20, Color32::from_rgb(0x20, 0x22, 0x20));
        p.rect_stroke(r, 20, Stroke::new(1.5, Color32::from_rgb(0x46, 0x49, 0x44)), StrokeKind::Inside);
        let glass = r.shrink(14.0);
        p.rect_filled(glass.expand(3.0), 17, Color32::from_rgb(0x0c, 0x0d, 0x0c));
        p.rect_filled(glass, 14, mix(Color32::from_rgb(4, 7, 5), light, 0.045));
        self.patch(p, glass.center(), glass.size() * 0.5, fade(light, 0.075));
        let at = r.center() - vec2(g.size().x.max(300.0), g.size().y.max(120.0)) / 2.0;
        for (x, y) in [(-1.6, 0.0), (1.6, 0.0), (0.0, -1.6), (0.0, 1.6)] { p.galley_with_override_text_color(at + vec2(x, y), g.clone(), fade(light, 0.13)); }
        p.galley_with_override_text_color(at, g.clone(), light);
        if let Some((row, l)) = g.rows.last().and_then(|r| Some((r, r.row.glyphs.last()?))) && (steady || self.now.fract() < 0.55) {
            let end = at + row.pos.to_vec2() + vec2(l.pos.x + l.advance_width + 3.0, l.pos.y);
            p.rect_filled(Rect::from_min_max(end - vec2(0.0, size * 0.56), end + vec2(size * 0.36, size * 0.06)), 0, fade(light, 0.9));
        }
        let px = 1.0 / self.ctx.pixels_per_point();
        let lines = p.with_clip_rect(glass.shrink(1.0));
        let mut y = glass.top() + 2.0;
        while y < glass.bottom() - 2.0 {
            // The corners of the glass are round.
            let from = (glass.top() + 14.0 - y).max(y - glass.bottom() + 14.0).max(0.0);
            let cut = 14.0 - (14.0f32.powi(2) - from.powi(2)).max(0.0).sqrt();
            lines.rect_filled(Rect::from_min_max(pos2(glass.left() + cut, y), pos2(glass.right() - cut, y + px)), 0, Color32::from_black_alpha(96));
            y += px * 3.0;
        }
        if !steady {
            let y = glass.top() + ((self.now * 0.13).fract() as f32 * 1.3 - 0.15) * glass.height();
            let f = Flat { mid: pos2(glass.center().x, y), size: vec2(glass.width() - 2.0, 60.0), turn: 0.0 };
            f.bands(&lines, false, &[(-30.0, Color32::TRANSPARENT), (14.0, fade(light, 0.05)), (30.0, Color32::TRANSPARENT)]);
        }
        // A window somewhere behind the reader.
        let gleam = Flat { mid: glass.center(), size: glass.size() - Vec2::splat(8.0), turn: 0.0 };
        gleam.bands(p, false, &[(-gleam.half().y, Color32::from_white_alpha(12)), (-gleam.half().y * 0.3, Color32::TRANSPARENT)]);
        r
    }

    /// A strip of Homeward's printer: white, cut by its teeth, amber capitals.
    fn receipt(&mut self, p: Option<&Painter>, n: &Note, free: Rect) -> Rect {
        let salt = salt(&n.id);
        let (side, head, foot) = (30.0, 74.0, 104.0);
        let (g, _) = self.set_out(&[(n.text.to_uppercase(), pen(Face::Receipt, 1.0, INKED))], 24.0, 1.26, &[310.0, 390.0, 520.0], free.height() - head - foot - 8.0);
        let f = Flat { mid: free.center(), size: vec2(g.size().x.max(270.0) + side * 2.0, g.size().y + head + foot), turn: 0.0 };
        let r = Rect::from_center_size(f.mid, f.size + vec2(4.0, 4.0));
        let Some(p) = p else { return r };
        // Teeth above and below, straight sides.
        let edge = f.edge(4.0, |side, i| if side % 2 == 0 && i % 2 == 1 { 4.0 } else { 0.0 });
        let grain = self.grain(salt);
        f.shadow(p, &edge, 24.0);
        f.fill(p, &edge, 0.0, Vec2::ZERO, grain, Color32::from_rgb(0xff, 0xfd, 0xf8));
        f.trim(p, &edge, Color32::from_rgb(0xdc, 0xda, 0xd4));
        let h = f.half();
        // It remembers the roll.
        f.bands(p, true, &[(-h.x, Color32::from_black_alpha(44)), (-h.x * 0.72, Color32::from_black_alpha(8)), (-h.x * 0.2, Color32::TRANSPARENT), (h.x * 0.7, Color32::from_black_alpha(10)), (h.x, Color32::from_black_alpha(54))]);
        f.bands(p, false, &[(h.y - 120.0, Color32::TRANSPARENT), (h.y - 52.0, Color32::from_black_alpha(26)), (h.y - 26.0, Color32::from_white_alpha(60)), (h.y - 5.0, Color32::from_black_alpha(18))]);
        let ink = Color32::from_rgb(0xa6, 0x5a, 0x04);
        homeward(p, f.at(0.0, 40.0 - h.y), 30.0, ink);
        f.write(p, side - h.x, head - h.y, &g, ink);
        let y = h.y - foot + 20.0;
        let mut x = side - h.x;
        while x < h.x - side - 4.0 { p.line_segment([f.at(x, y), f.at(x + 6.0, y)], Stroke::new(1.5, ink)); x += 10.0 }
        let (mut x, mut i) = (side - h.x, 0);
        while x < h.x - side - 6.0 {
            let wide = 1.5 + (dice(i, 7, salt) * 3.0).floor() * 1.5;
            let a = [f.at(x, y + 16.0), f.at(x + wide, y + 16.0), f.at(x + wide, y + 52.0), f.at(x, y + 52.0)];
            p.add(Shape::convex_polygon(a.to_vec(), ink, Stroke::NONE));
            x += wide + 1.5 + (dice(i, 8, salt) * 3.0).floor() * 1.5;
            i += 1;
        }
        r
    }

    /// Underwriter's card: white, black capitals, one staple, and its lamp goes over it.
    fn card(&mut self, p: Option<&Painter>, n: &Note, free: Rect) -> Rect {
        let (side, head, foot) = (42.0, 58.0, 44.0);
        let (g, _) = self.set_out(&[(n.text.to_uppercase(), Pen { apart: 0.8, ..pen(Face::Strong, 1.0, INKED) })], 27.0, 1.3, &[360.0, 440.0, 540.0], free.height() - head - foot - 6.0);
        let f = Flat { mid: free.center(), size: vec2(g.size().x.max(250.0) + side * 2.0, g.size().y + head + foot), turn: 0.0 };
        let r = Rect::from_center_size(f.mid, f.size);
        let Some(p) = p else { return r };
        // Twice in quick order, then a long wait.
        let t = (self.now % 3.2) as f32;
        let flash = if self.view.settings.steady { 0.0 } else { (-t * 11.0).exp() + if t > 0.22 { 0.7 * (-(t - 0.22) * 9.0).exp() } else { 0.0 } };
        self.patch(p, f.mid, f.size * 0.95, Color32::from_rgba_unmultiplied(214, 232, 255, (46.0 * flash).min(60.0) as u8));
        let edge = f.edge(400.0, |_, _| 0.0);
        f.shadow(p, &edge, 24.0);
        let white = mix(Color32::from_rgb(0xdf, 0xe3, 0xe6), Color32::WHITE, flash);
        f.fill(p, &edge, 0.0, Vec2::ZERO, None, white);
        let h = f.half();
        f.bands(p, false, &[(-h.y, Color32::from_white_alpha(120)), (h.y, Color32::from_black_alpha(16))]);
        let ink = Color32::from_rgb(0x0b, 0x0c, 0x0e);
        f.write(p, side - h.x, head - h.y, &g, ink);
        for y in [h.y - 24.0, h.y - 20.0] { p.line_segment([f.at(side - h.x, y), f.at(h.x - side, y)], Stroke::new(1.0, ink)); }
        // The staple bites at an angle, and the card gives a little around it.
        let (at, d) = (f.at(34.0 - h.x, 28.0 - h.y), Vec2::angled(-0.5));
        for e in [-13.0, 13.0] { p.circle_filled(at + d * e + vec2(0.5, 1.0), 3.4, Color32::from_black_alpha(46)); }
        for (off, wide, c) in [(vec2(1.2, 2.6), 3.4, Color32::from_black_alpha(80)), (Vec2::ZERO, 3.2, Color32::from_rgb(0x6d, 0x73, 0x78)), (vec2(-0.3, -0.7), 1.2, Color32::from_rgb(0xe9, 0xee, 0xf2))] { p.line_segment([at - d * 13.0 + off, at + d * 13.0 + off], Stroke::new(wide, c)); }
        r
    }

    /// The small sign of an Attendant: lamps in rows, five by seven to a letter.
    fn dots(&mut self, p: Option<&Painter>, n: &Note, free: Rect, age: f32) -> Rect {
        let text = n.text.to_uppercase();
        let least = LEAST_READ / 7.0 / self.ctx.zoom_factor();
        let pad = 26.0;
        let mut step = 3.7f32.max(least);
        let (rows, across) = loop {
            let across = ((free.width() - pad * 2.0).min(600.0) / (6.0 * step)).floor() as usize;
            let rows = lines(&text, across);
            if rows.len() as f32 * 10.0 * step + pad * 2.0 <= free.height() || step <= least { break (rows, across) }
            step = (step - 0.1).max(least);
        };
        let across = rows.iter().map(|r| r.chars().count()).max().unwrap_or(1).clamp(14.min(across), across);
        let (w, h) = (across * 6 + 3, rows.len() * 10 + 1);
        let r = Rect::from_center_size(free.center(), vec2(w as f32, h as f32) * step + Vec2::splat(pad * 2.0));
        let Some(p) = p else { return r };
        self.shade(p, r);
        p.rect_filled(r, 7, Color32::from_rgb(0x24, 0x26, 0x25));
        p.rect_stroke(r, 7, Stroke::new(1.5, Color32::from_rgb(0x4a, 0x4e, 0x4a)), StrokeKind::Inside);
        let field = r.shrink(pad - 10.0);
        p.rect_filled(field.expand(2.0), 3, Color32::from_rgb(0x08, 0x07, 0x07));
        let o = r.min + Vec2::splat(pad);
        // Lamps that are off: a dim field cut by dark lines.
        let all = Rect::from_min_size(o, vec2(w as f32, h as f32) * step);
        p.rect_filled(all, 0, Color32::from_rgb(0x2b, 0x12, 0x0d));
        let gap = step * 0.36;
        for i in 0..=w { p.rect_filled(rect(o.x + i as f32 * step - gap / 2.0, all.top() - 1.0, gap, all.height() + 2.0), 0, Color32::from_rgb(0x08, 0x07, 0x07)); }
        for j in 0..=h { p.rect_filled(rect(all.left() - 1.0, o.y + j as f32 * step - gap / 2.0, all.width() + 2.0, gap), 0, Color32::from_rgb(0x08, 0x07, 0x07)); }
        let lamp = self.art.own(self.ctx).lamp.id();
        let mut m = Mesh::with_texture(lamp);
        let lit = if self.view.settings.steady { usize::MAX } else { (age * 150.0) as usize };
        for (j, row) in rows.iter().enumerate() {
            for (i, l) in row.chars().enumerate() {
                if i + j * 4 > lit { break }
                for (y, bits) in letter(l).iter().enumerate() {
                    for x in (0..5).filter(|x| bits >> (4 - x) & 1 == 1) {
                        let c = o + vec2((i * 6 + x + 2) as f32 + 0.5, (j * 10 + y + 2) as f32 + 0.5) * step;
                        m.add_rect_with_uv(Rect::from_center_size(c, Vec2::splat(step * 1.75)), Rect::from_min_max(Pos2::ZERO, pos2(1.0, 1.0)), Color32::from_rgb(0xff, 0x6a, 0x3c));
                    }
                }
            }
        }
        p.add(Shape::mesh(m));
        r
    }
}

/// The mark of Homeward: a roof that is an arrow, over an open door.
fn homeward(p: &Painter, mid: Pos2, size: f32, c: Color32) {
    let q = |x: f32, y: f32| mid + vec2(x, y) * size;
    for s in [-1.0, 1.0] { p.add(Shape::convex_polygon(vec![q(0.0, -0.52), q(0.52 * s, -0.04), q(0.52 * s, 0.2), q(0.0, -0.28)], c, Stroke::NONE)); }
    p.add(Shape::line(vec![q(-0.13, 0.52), q(-0.13, 0.08), q(0.19, 0.08), q(0.19, 0.52)], Stroke::new(size * 0.075, c)));
    p.add(Shape::convex_polygon(vec![q(-0.13, 0.06), q(-0.33, 0.17), q(-0.33, 0.62), q(-0.13, 0.52)], c, Stroke::NONE));
}

/// A patch with soft edges.
fn soft(p: &Painter, r: Rect, deep: f32, grain: Option<egui::TextureId>, c: Color32) {
    const N: usize = 9;
    let deep = deep.min(r.width() * 0.45).min(r.height() * 0.45);
    let mut m = grain.map_or_else(Mesh::default, Mesh::with_texture);
    let steps: Vec<(f32, f32, f32)> = (0..N).map(|i| { let t = i as f32 / (N - 1) as f32; (0.0, t * deep, t * t * (3.0 - 2.0 * t)) }).chain((0..N).rev().map(|i| { let t = i as f32 / (N - 1) as f32; (1.0, -t * deep, t * t * (3.0 - 2.0 * t)) })).collect();
    for (ey, y, b) in &steps { for (ex, x, a) in &steps {
        let q = pos2(r.left() + r.width() * ex + x, r.top() + r.height() * ey + y);
        let uv = if grain.is_some() { ((q - r.min) / 900.0).to_pos2() } else { egui::epaint::WHITE_UV };
        m.vertices.push(egui::epaint::Vertex { pos: q, uv, color: c.gamma_multiply(a * b) });
    } }
    let n = 2 * N as u32;
    for j in 0..n - 1 { for i in 0..n - 1 { let o = j * n + i; m.add_triangle(o, o + 1, o + n); m.add_triangle(o + 1, o + n, o + n + 1) } }
    p.add(Shape::mesh(m));
}

/// Breaks a text into rows of so many letters, between words where it can.
fn lines(s: &str, across: usize) -> Vec<String> {
    let mut out = vec![];
    for part in s.lines() {
        let mut row = String::new();
        for word in part.split(' ') {
            let mut word: Vec<char> = word.chars().collect();
            if !row.is_empty() && row.chars().count() + 1 + word.len() > across { out.push(std::mem::take(&mut row)) }
            while word.len() > across { out.push(word.drain(..across).collect()) }
            if !row.is_empty() { row.push(' ') }
            row.extend(word);
        }
        out.push(row);
    }
    out
}

/// Seven rows of five lamps, the leftmost in the highest bit.
fn letter(c: char) -> [u8; 7] {
    match c {
        'A' => [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11], 'B' => [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E], 'C' => [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E], 'D' => [0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E],
        'E' => [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F], 'F' => [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10], 'G' => [0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F], 'H' => [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
        'I' => [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E], 'J' => [0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C], 'K' => [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11], 'L' => [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
        'M' => [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11], 'N' => [0x11, 0x11, 0x19, 0x15, 0x13, 0x11, 0x11], 'O' => [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E], 'P' => [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
        'Q' => [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D], 'R' => [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11], 'S' => [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E], 'T' => [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
        'U' => [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E], 'V' => [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04], 'W' => [0x11, 0x11, 0x11, 0x15, 0x15, 0x15, 0x0A], 'X' => [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11],
        'Y' => [0x11, 0x11, 0x11, 0x0A, 0x04, 0x04, 0x04], 'Z' => [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
        '0' => [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E], '1' => [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E], '2' => [0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F], '3' => [0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E],
        '4' => [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02], '5' => [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E], '6' => [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E], '7' => [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08],
        '8' => [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E], '9' => [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C],
        ' ' => [0; 7], '.' => [0, 0, 0, 0, 0, 0x0C, 0x0C], ',' => [0, 0, 0, 0, 0x0C, 0x04, 0x08], ':' => [0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0], ';' => [0, 0x0C, 0x0C, 0, 0x0C, 0x04, 0x08],
        '!' => [0x04, 0x04, 0x04, 0x04, 0, 0, 0x04], '?' => [0x0E, 0x11, 0x01, 0x02, 0x04, 0, 0x04], '-' => [0, 0, 0, 0x0E, 0, 0, 0], '\u{2013}' | '\u{2014}' => [0, 0, 0, 0x1F, 0, 0, 0],
        '\'' | '\u{2018}' | '\u{2019}' => [0x0C, 0x04, 0x08, 0, 0, 0, 0], '"' | '\u{201C}' | '\u{201D}' => [0x0A, 0x0A, 0x0A, 0, 0, 0, 0], '/' => [0, 0x01, 0x02, 0x04, 0x08, 0x10, 0],
        '(' => [0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02], ')' => [0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08], '+' => [0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0], '=' => [0, 0, 0x1F, 0, 0x1F, 0, 0],
        '%' => [0x18, 0x19, 0x02, 0x04, 0x08, 0x13, 0x03], '&' => [0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D], '#' => [0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A], '*' => [0, 0x04, 0x15, 0x0E, 0x15, 0x04, 0],
        '\u{2026}' => [0, 0, 0, 0, 0, 0, 0x15], '\u{B0}' => [0x0C, 0x12, 0x12, 0x0C, 0, 0, 0], '\u{D7}' => [0, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0],
        _ => [0x1F, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1F],
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_number_in_parentheses_changes_no_hand() {
        let [a, b, c] = [Face::Typed, Face::Note, Face::Hand].map(|f| pen(f, 1.0, INKED));
        let said = hands("Beds (4). (Under it:) Three.", a, b, c);
        assert_eq!(said.iter().map(|(s, p)| (s.as_str(), p.face == b.face, p.face == c.face)).collect::<Vec<_>>(), [("Beds (4).", false, false), ("(Under it:)", true, false), ("Three.", false, true)]);
    }
}

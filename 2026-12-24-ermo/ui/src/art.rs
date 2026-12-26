//! Pictures: asked for when they are first needed, and drawn plainly until they come.

use crate::look::*;
use egui::{Color32, ColorImage, Context, CornerRadius, Mesh, Painter, Pos2, Rect, Shape, Stroke, StrokeKind, TextureHandle, TextureOptions, Vec2, pos2, vec2};
use serde::Deserialize;
use std::collections::HashMap;

/// The file beside a sheet. Keys that only the renderer reads are left alone.
#[derive(Deserialize, Default)]
#[serde(default)]
struct Notes {
    size: [f32; 2],
    frames: Vec<[f32; 6]>,
    names: HashMap<String, usize>,
    anims: HashMap<String, Anim>,
    slices: HashMap<String, [f32; 4]>,
    inner: HashMap<String, [f32; 4]>,
    wells: HashMap<String, [f32; 4]>,
}
#[derive(Deserialize, Clone, Copy)]
struct Anim { first: usize, n: usize, #[serde(default = "ten")] fps: f32 }
fn ten() -> f32 { 10.0 }

pub struct Picture { pub texture: TextureHandle, pub size: Vec2 }

/// Pictures of someone standing, turned to the viewer.
pub struct Figure { pub frames: Vec<(TextureHandle, Vec2, Vec2)>, pub fps: f32 }

/// A large picture of someone, in halves of halves, so that a small one is not made of skipped pixels.
pub struct Tall { steps: Vec<TextureHandle>, pub size: Vec2, /** The middle of the body, from the left. */ pub mid: f32, /** The middle of the head. */ pub head: f32 }
impl Tall {
    /// Pixels from sole to crown. Gear may stand out above.
    pub const BODY: f32 = 900.0;
    /// The smallest step that still has a pixel for each one of a body this high.
    pub fn step(&self, high: f32) -> egui::TextureId { let n = (Tall::BODY / high.max(1.0)).log2().floor().max(0.0) as usize; self.steps[n.min(self.steps.len() - 1)].id() }
}
/// Half of someone is on each side of it. A tool held out hardly moves it.
fn middle(w: usize, p: &[u8]) -> f32 {
    let mut columns = vec![0usize; w];
    for (i, c) in p.as_chunks::<4>().0.iter().enumerate() { if c[3] > 90 { columns[i % w] += 1 } }
    let half = columns.iter().sum::<usize>() / 2;
    let mut sum = 0;
    columns.iter().position(|n| { sum += n; sum > half }).map_or(w as f32 / 2.0, |x| x as f32)
}

/// The head is the part of the top that is a head wide and has the least holes. Poles and hammers beside it are thinner.
fn head(w: usize, h: usize, p: &[u8]) -> f32 {
    let (top, wide) = (h.saturating_sub(Tall::BODY as usize), 130.min(w));
    let mut columns = vec![0usize; w];
    for c in p.as_chunks::<4>().0[top * w..((top + 108) * w).min(w * h)].chunks_exact(w) { for (x, c) in c.iter().enumerate() { if c[3] > 90 { columns[x] += 1 } } }
    let full: Vec<usize> = columns.windows(wide).map(|c| c.iter().sum()).collect();
    let most = full.iter().copied().max().unwrap_or(0);
    let (a, b) = (full.iter().position(|n| *n == most).unwrap_or(0), full.iter().rposition(|n| *n == most).unwrap_or(0));
    (a + b + wide) as f32 / 2.0
}

#[derive(Default)]
pub struct Art {
    asked: HashMap<String, bool>,
    pub wants: Vec<String>,
    notes: HashMap<String, Notes>,
    pictures: HashMap<String, Picture>,
    /// What stood in for a picture that was given again, until the new one covers it.
    pub before: HashMap<String, Picture>,
    figures: HashMap<String, Figure>,
    tall: HashMap<String, Tall>,
    waiting: HashMap<String, Vec<u8>>,
    own: Option<Own>,
}
/// What is made here and not read: the grain of paper and plaster, the specks where paint came off, and a lamp of a dot display.
pub struct Own { pub grain: TextureHandle, pub wear: TextureHandle, pub lamp: TextureHandle }

/// The same number from 0 to 1 for the same place.
pub fn dice(x: i32, y: i32, salt: u32) -> f32 {
    let mut h = (x as u32).wrapping_mul(0x9E37_79B1) ^ (y as u32).wrapping_mul(0x85EB_CA77) ^ salt.wrapping_mul(0xC2B2_AE3D);
    h = (h ^ (h >> 15)).wrapping_mul(0x2C1B_3C6D);
    h = (h ^ (h >> 12)).wrapping_mul(0x297A_2D39);
    ((h ^ (h >> 15)) >> 8) as f32 / 16_777_216.0
}
/// Smooth noise from 0 to 1.
fn cloud(x: f32, y: f32, salt: u32) -> f32 {
    let (i, j) = (x.floor(), y.floor());
    let ease = |t: f32| t * t * (3.0 - 2.0 * t);
    let (u, v) = (ease(x - i), ease(y - j));
    let at = |a: i32, b: i32| dice(i as i32 + a, j as i32 + b, salt);
    let top = at(0, 0) + (at(1, 0) - at(0, 0)) * u;
    top + (at(0, 1) + (at(1, 1) - at(0, 1)) * u - top) * v
}
impl Own {
    fn new(ctx: &Context) -> Own {
        const N: usize = 384;
        let each = |f: &dyn Fn(f32, f32, i32, i32) -> Color32, n: usize| ColorImage::new([n, n], (0..n * n).map(|i| { let (x, y) = (i % n, i / n); f(x as f32, y as f32, x as i32, y as i32) }).collect());
        let grain = |x: f32, y: f32, i: i32, j: i32| {
            // Long fibers one way, broad stains, and the dust between.
            let v = 0.96 + 0.06 * (cloud(x / 90.0, y / 70.0, 1) - 0.5) * 2.0 + 0.045 * (cloud(x / 13.0, y / 2.2, 2) - 0.5) + 0.045 * (cloud(x / 3.0, y / 3.0, 3) - 0.5) + 0.03 * (dice(i, j, 4) - 0.5) - if dice(i, j, 5) > 0.9985 { 0.16 } else { 0.0 };
            Color32::from_gray((v.clamp(0.0, 1.0) * 255.0) as u8)
        };
        let wear = |x: f32, y: f32, i: i32, j: i32| {
            let v = 0.5 * cloud(x / 34.0, y / 26.0, 6) + 0.32 * cloud(x / 7.0, y / 6.0, 7) + 0.3 * dice(i, j, 8);
            Color32::from_white_alpha((((v - 0.74) / 0.1).clamp(0.0, 1.0) * 255.0) as u8)
        };
        let lamp = |x: f32, y: f32, _: i32, _: i32| {
            let far = vec2(x - 15.5, y - 15.5).length() / 16.0;
            Color32::from_white_alpha((((0.52 - far) / 0.08).clamp(0.0, 1.0).max(0.34 * (1.0 - far).clamp(0.0, 1.0).powi(2)) * 255.0) as u8)
        };
        Own { grain: texture(ctx, "grain", each(&grain, N)), wear: texture(ctx, "wear", each(&wear, N)), lamp: texture(ctx, "lamp", each(&lamp, 32)) }
    }
}

fn texture(ctx: &Context, name: &str, image: ColorImage) -> TextureHandle {
    let manager = ctx.tex_manager();
    let id = manager.write().alloc(name.into(), image.into(), TextureOptions::LINEAR);
    TextureHandle::new(manager, id)
}

fn decode(bytes: &[u8]) -> Option<(usize, usize, Vec<u8>)> {
    let mut d = image_webp::WebPDecoder::new(std::io::Cursor::new(bytes)).ok()?;
    let (w, h) = d.dimensions();
    let mut raw = vec![0; d.output_buffer_size()?];
    d.read_image(&mut raw).ok()?;
    let rgba = if d.has_alpha() { raw } else { raw.as_chunks::<3>().0.iter().flat_map(|p| [p[0], p[1], p[2], 255]).collect() };
    Some((w as usize, h as usize, rgba))
}

/// Half as wide and half as tall. Clear pixels do not color their neighbors.
fn halved(w: usize, h: usize, p: &[u8]) -> (usize, usize, Vec<u8>) {
    let (nw, nh) = (w / 2, h / 2);
    let mut out = Vec::with_capacity(nw * nh * 4);
    for y in 0..nh {
        for x in 0..nw {
            let four = [(0, 0), (1, 0), (0, 1), (1, 1)].map(|(i, j)| { let o = ((y * 2 + j) * w + x * 2 + i) * 4; [p[o], p[o + 1], p[o + 2], p[o + 3]].map(u32::from) });
            let a: u32 = four.iter().map(|q| q[3]).sum();
            for c in 0..3 { out.push(four.iter().map(|q| q[c] * q[3]).sum::<u32>().checked_div(a).unwrap_or(0) as u8) }
            out.push((a / 4) as u8);
        }
    }
    (nw, nh, out)
}

impl Art {
    pub fn own(&mut self, ctx: &Context) -> &Own { self.own.get_or_insert_with(|| Own::new(ctx)) }
    fn ask(&mut self, path: String) { if !self.asked.contains_key(&path) { self.asked.insert(path.clone(), false); self.wants.push(path) } }
    /// Whether everything that was asked for has come or is known to be missing.
    pub fn settled(&self) -> bool { self.asked.values().all(|a| *a) }

    pub fn give(&mut self, ctx: &Context, path: &str, bytes: Option<&[u8]>) {
        self.asked.insert(path.into(), true);
        let Some(bytes) = bytes else { return };
        let Some((name, kind)) = path.rsplit_once('.') else { return };
        if kind == "json" {
            if let Ok(n) = serde_json::from_slice(bytes) { self.notes.insert(name.into(), n); }
            if let Some(b) = self.waiting.remove(name) { self.stand(ctx, name, &b) }
        } else if name.starts_with("people/") {
            if self.notes.contains_key(name) { self.stand(ctx, name, bytes) } else { self.waiting.insert(name.into(), bytes.into()); }
        } else if name.starts_with("figures/") {
            let Some((mut w, mut h, mut p)) = decode(bytes) else { return };
            let (size, mid, head) = (vec2(w as f32, h as f32), middle(w, &p), head(w, h, &p));
            let mut steps = vec![];
            loop {
                steps.push(texture(ctx, name, ColorImage::from_rgba_unmultiplied([w, h], &p)));
                if steps.len() == 4 || w < 4 || h < 4 { break }
                (w, h, p) = halved(w, h, &p);
            }
            self.tall.insert(name.into(), Tall { steps, size, mid, head });
        } else if let Some((w, h, p)) = decode(bytes) {
            let size = vec2(w as f32, h as f32);
            let (w, h, p) = if name.starts_with("icons/") && ctx.pixels_per_point() < 1.4 { halved(w, h, &p) } else { (w, h, p) };
            let old = self.pictures.insert(name.into(), Picture { texture: texture(ctx, name, ColorImage::from_rgba_unmultiplied([w, h], &p)), size });
            if let Some(old) = old.filter(|_| name == "ui/title") { self.before.insert(name.into(), old); }
        }
    }

    /// Keeps only the frames of `idle` that look at the viewer.
    fn stand(&mut self, ctx: &Context, name: &str, bytes: &[u8]) {
        let (Some(n), Some((w, h, p))) = (self.notes.get(name), decode(bytes)) else { return };
        let Some(idle) = n.anims.get("idle") else { return };
        let frames = (idle.first..idle.first + idle.n).filter_map(|i| n.frames.get(i)).filter_map(|f| {
            let [x, y, fw, fh] = [f[0], f[1], f[2], f[3]].map(|v| v as usize);
            if x + fw > w || y + fh > h || fw * fh == 0 { return None }
            let cut: Vec<u8> = (y..y + fh).flat_map(|j| p[(j * w + x) * 4..(j * w + x + fw) * 4].iter().copied()).collect();
            Some((texture(ctx, name, ColorImage::from_rgba_unmultiplied([fw, fh], &cut)), vec2(f[2], f[3]), vec2(f[4], f[5])))
        }).collect();
        let figure = Figure { frames, fps: idle.fps };
        self.figures.insert(name.into(), figure);
    }

    pub fn picture(&mut self, name: &str) -> Option<&Picture> {
        if !self.pictures.contains_key(name) { self.ask(format!("{name}.webp")) }
        self.pictures.get(name)
    }
    /// The large picture of whoever a sheet is of.
    pub fn tall(&mut self, sheet: &str) -> Option<&Tall> {
        let name = format!("figures/{}", sheet.rsplit('/').next().unwrap_or(sheet));
        if !self.tall.contains_key(&name) { self.ask(format!("{name}.webp")) }
        self.tall.get(&name)
    }
    /// Whether the large picture is still on its way.
    pub fn tall_comes(&self, sheet: &str) -> bool { self.asked.get(&format!("figures/{}.webp", sheet.rsplit('/').next().unwrap_or(sheet))) == Some(&false) }
    /// A sheet of the world weighs more than a megabyte: only for who has no large picture.
    pub fn figure(&mut self, sheet: &str) -> Option<&Figure> {
        if !self.figures.contains_key(sheet) { self.ask(format!("{sheet}.json")); self.ask(format!("{sheet}.webp")) }
        self.figures.get(sheet).filter(|f| !f.frames.is_empty())
    }
    /// The texture and the place in it of a named frame, and its size in pixels as drawn.
    fn frame(&mut self, sheet: &str, name: &str) -> Option<(egui::TextureId, Rect, Vec2)> {
        if !self.notes.contains_key(sheet) { self.ask(format!("{sheet}.json")) }
        self.picture(sheet)?;
        let n = self.notes.get(sheet)?;
        let f = n.frames.get(*n.names.get(name)?)?;
        let size = if n.size[0] > 0.0 { Vec2::from(n.size) } else { self.pictures[sheet].size };
        let uv = Rect::from_min_size(pos2(f[0] / size.x, f[1] / size.y), vec2(f[2] / size.x, f[3] / size.y));
        Some((self.pictures[sheet].texture.id(), uv, vec2(f[2], f[3])))
    }

    /// Whether the picture of an icon is on its way.
    pub fn coming(&self, path: &str) -> bool { path.rsplit_once('/').is_some_and(|(pack, _)| ["json", "webp"].iter().any(|k| self.asked.get(&format!("icons/{pack}.{k}")) == Some(&false))) }
    /// Draws an icon named `pack/name`. Says whether there was one.
    pub fn icon(&mut self, p: &Painter, path: &str, rect: Rect, tint: Color32) -> bool {
        let Some((pack, name)) = path.rsplit_once('/') else { return false };
        let Some((id, uv, _)) = self.frame(&format!("icons/{pack}"), name) else { return false };
        p.image(id, rect, uv, tint);
        true
    }

    pub fn has(&mut self, name: &str) -> bool { self.frame("ui/skin", name).is_some() }
    /// Half the pixels of a part of the skin: its size in points.
    pub fn size(&mut self, name: &str) -> Option<Vec2> { self.frame("ui/skin", name).map(|f| f.2 / 2.0) }
    /// The window of a vessel, as shares of its frame.
    pub fn well(&mut self, name: &str) -> Rect {
        let size = self.frame("ui/skin", &format!("{name}_frame")).map_or(vec2(416.0, 416.0), |f| f.2);
        let w = self.notes.get("ui/skin").and_then(|n| n.wells.get(name)).copied().unwrap_or([68.0, 68.0, 348.0, 348.0]);
        Rect::from_min_max(pos2(w[0] / size.x, w[1] / size.y), pos2(w[2] / size.x, w[3] / size.y))
    }

    /// Draws a part of the skin as it is.
    pub fn part(&mut self, p: &Painter, name: &str, rect: Rect, tint: Color32) -> bool { self.cut(p, name, rect, Rect::from_min_max(Pos2::ZERO, pos2(1.0, 1.0)), tint) }
    /// Draws a share of a part.
    pub fn cut(&mut self, p: &Painter, name: &str, rect: Rect, share: Rect, tint: Color32) -> bool {
        let Some((id, uv, _)) = self.frame("ui/skin", name) else { return false };
        let at = |q: Pos2| uv.min + q.to_vec2() * uv.size();
        p.image(id, rect, Rect::from_min_max(at(share.min), at(share.max)), tint);
        true
    }
    /// Repeats a part sideways.
    pub fn row(&mut self, p: &Painter, name: &str, rect: Rect, tint: Color32) -> bool {
        let Some((id, uv, size)) = self.frame("ui/skin", name) else { return false };
        let (long, mut x) = (size.x / size.y * rect.height(), rect.left());
        while x < rect.right() - 0.01 {
            let w = long.min(rect.right() - x);
            p.image(id, Rect::from_min_size(pos2(x, rect.top()), vec2(w, rect.height())), Rect::from_min_size(uv.min, vec2(uv.width() * w / long, uv.height())), tint);
            x += w;
        }
        true
    }

    /// Draws a part whose corners keep their size.
    pub fn nine(&mut self, p: &Painter, name: &str, rect: Rect, tint: Color32) {
        let Some((id, uv, size)) = self.frame("ui/skin", name) else { return plain(p, name, rect, tint) };
        let s = self.notes["ui/skin"].slices.get(name).copied().unwrap_or([0.0; 4]);
        let squeeze = |a: f32, b: f32, room: f32| if a + b > room { room / (a + b) } else { 1.0 };
        let k = squeeze(s[0] / 2.0, s[2] / 2.0, rect.width()).min(squeeze(s[1] / 2.0, s[3] / 2.0, rect.height())) / 2.0;
        let xs = [rect.left(), rect.left() + s[0] * k, rect.right() - s[2] * k, rect.right()];
        let ys = [rect.top(), rect.top() + s[1] * k, rect.bottom() - s[3] * k, rect.bottom()];
        let us = [uv.left(), uv.left() + s[0] / size.x * uv.width(), uv.right() - s[2] / size.x * uv.width(), uv.right()];
        let vs = [uv.top(), uv.top() + s[1] / size.y * uv.height(), uv.bottom() - s[3] / size.y * uv.height(), uv.bottom()];
        let mut mesh = Mesh::with_texture(id);
        for j in 0..3 { for i in 0..3 {
            let r = Rect::from_min_max(pos2(xs[i], ys[j]), pos2(xs[i + 1], ys[j + 1]));
            if r.width() > 0.0 && r.height() > 0.0 { mesh.add_rect_with_uv(r, Rect::from_min_max(pos2(us[i], vs[j]), pos2(us[i + 1], vs[j + 1])), tint) }
        } }
        p.add(Shape::mesh(mesh));
    }
    /// Room that a part leaves inside its edges, in points: left, top, right, bottom.
    pub fn inner(&self, name: &str) -> [f32; 4] { self.notes.get("ui/skin").and_then(|n| n.inner.get(name)).map_or([12.0; 4], |i| i.map(|v| v / 2.0)) }
}

/// The skin before it comes.
fn plain(p: &Painter, name: &str, rect: Rect, tint: Color32) {
    let steel = |v: u8| Color32::from_rgb(v, v + 3, v + 1);
    let (fill, edge, round) = match name {
        "panel" => (steel(40), steel(78), 5), "panel_dark" => (steel(27), steel(66), 4), "panel_title" => (Color32::from_rgb(58, 26, 24), steel(78), 3),
        "inset" | "field" | "tooltip" => (steel(17), steel(58), 3), "slot" | "slot_skill" => (steel(22), steel(62), 3), "slot_hover" => (Color32::from_rgb(52, 48, 34), Color32::from_rgb(150, 138, 90), 3),
        "slot_blocked" => (Color32::from_rgb(40, 22, 20), Color32::from_rgb(120, 60, 50), 3), "button" => (steel(58), steel(100), 4), "button_hover" => (steel(76), steel(130), 4), "button_down" => (steel(40), steel(90), 4),
        "button_off" => (steel(30), steel(48), 4), "tab" => (steel(32), steel(60), 4), "tab_on" => (steel(50), AMBER, 4), "scroll" => (steel(14), steel(44), 3), "scroll_grip" => (steel(70), steel(110), 3),
        "bar_frame" => (steel(14), steel(70), 3), "hotbar" => (steel(34), steel(74), 5), "minimap_frame" => (Color32::TRANSPARENT, steel(84), 6), "tape" => (steel(12), steel(40), 2), "keycap" => (steel(52), steel(96), 4),
        q if q.starts_with("quality_") => (Color32::TRANSPARENT, tint, 3),
        _ => (Color32::TRANSPARENT, steel(60), 2),
    };
    let a = f32::from(tint.a()) / 255.0;
    let r = CornerRadius::same(round);
    p.rect_filled(rect, r, fill.gamma_multiply(a));
    p.rect_stroke(rect, r, Stroke::new(1.5, edge.gamma_multiply(a)), StrokeKind::Inside);
    if fill.a() > 0 { p.rect_stroke(rect.shrink(2.0), r, Stroke::new(1.0, DARK.gamma_multiply(0.5 * a)), StrokeKind::Inside); }
}

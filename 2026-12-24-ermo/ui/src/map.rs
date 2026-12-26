//! Maps: the small one in the corner, the one laid over the world, and the chart of the valley.

use crate::kit::*;
use crate::look::*;
use crate::state::*;
use crate::State;
use egui::{Color32, ColorImage, Mesh, Painter, Pos2, Rect, Shape, Stroke, TextureHandle, TextureOptions, Ui, Vec2, pos2, vec2};
use rules::content::{Deed, Desk, Goal, MapId, MapKind, NpcId};
use rules::wire::{Eid, Intro};
use rules::{Map, map::FINE};
use std::sync::Arc;

/// The ground of a map, drawn once: what one can walk on, what stands on it, and the water.
pub struct Plan { map: Arc<Map>, texture: TextureHandle, /** Middle of what can be walked on, and how wide and high it is when it lies like the world. */ mid: [f32; 2], span: Vec2 }

fn water(name: &str) -> bool { name.contains("water") || name.contains("brine") }

pub fn plan(ctx: &egui::Context, map: &Arc<Map>) -> Plan {
    let (w, h) = (map.w * FINE, map.h * FINE);
    let cells = map.cells().unwrap_or_else(|_| vec![0; map.w * map.h]);
    let open = |x: i32, y: i32| x >= 0 && y >= 0 && (x as usize) < w && (y as usize) < h && map.open.get(y as usize * w + x as usize).copied().unwrap_or(false);
    // How far each point is from open ground, up to a few steps.
    let mut near = vec![false; w * h];
    let (mut low, mut high) = ([f32::MAX; 2], [f32::MIN; 2]);
    for y in 0..h as i32 { for x in 0..w as i32 { if open(x, y) {
        let (a, b) = ((x - y) as f32 / FINE as f32, (x + y) as f32 / FINE as f32);
        (low, high) = ([low[0].min(a), low[1].min(b)], [high[0].max(a), high[1].max(b)]);
        if !(open(x - 1, y) && open(x + 1, y) && open(x, y - 1) && open(x, y + 1)) { for j in (y - 5).max(0)..(y + 6).min(h as i32) { for i in (x - 5).max(0)..(x + 6).min(w as i32) { near[j as usize * w + i as usize] = true } } }
    } } }
    let (u, v) = ((low[0] + high[0]) / 2.0, (low[1] + high[1]) / 2.0);
    let mut p = Vec::with_capacity(w * h);
    for y in 0..h as i32 { for x in 0..w as i32 {
        let name = map.ground.materials.get(usize::from(cells[y as usize / FINE * map.w + x as usize / FINE])).map_or("void", String::as_str);
        let o = open(x, y);
        let edge = [(1, 0), (-1, 0), (0, 1), (0, -1)].iter().any(|d| open(x + d.0, y + d.1) != o);
        p.push(if name == "void" || !o && !near[y as usize * w + x as usize] { Color32::TRANSPARENT } else if edge && !o { Color32::from_rgba_unmultiplied(196, 190, 164, 235) } else if water(name) { if o { Color32::from_rgba_unmultiplied(40, 86, 84, 215) } else { Color32::from_rgba_unmultiplied(22, 52, 54, 215) } }
            else if o { let road = ["asphalt", "concrete", "tiles", "planks", "steel", "paving", "epoxy", "raised"].iter().any(|k| name.contains(k)); if road { Color32::from_rgba_unmultiplied(92, 94, 86, 220) } else { Color32::from_rgba_unmultiplied(64, 68, 58, 215) } }
            else { Color32::from_rgba_unmultiplied(22, 25, 23, 200) });
    } }
    Plan { map: map.clone(), mid: [(u + v) / 2.0, (v - u) / 2.0], span: vec2((high[0] - low[0]).max(8.0), (high[1] - low[1]).max(8.0) / 2.0), texture: { let m = ctx.tex_manager(); let id = m.write().alloc("plan".into(), ColorImage::new([w, h], p).into(), TextureOptions::LINEAR); TextureHandle::new(m, id) } }
}

/// Where a mark stands and what it is.
pub struct Mark { pub at: [f32; 2], pub name: &'static str, pub label: String, pub who: Option<Eid> }

/// The place that a step of a quest points to in this map: a person, a named place, or the gate that leads on.
pub fn aim(view: &View, map: &Map) -> Option<([f32; 2], String)> {
    let (q, step, _) = view.follows()?;
    let s = q.get().steps.get(usize::from(step))?;
    let to = s.map.or(match &s.goal { Goal::Reach(m, _) | Goal::Listen(m, _) | Goal::Touch(m, _) => Some(*m), _ => None });
    if let Some(to) = to.filter(|m| *m != map.id) {
        let gate = way(map.id, to, view.me.as_deref())?;
        let p = map.portals.iter().find(|p| p.to == gate)?;
        return Some(([p.area[0] + p.area[2] / 2.0, p.area[1] + p.area[3] / 2.0], format!("To {}", to.get().name)));
    }
    if let Goal::Talk(n) = &s.goal { if let Some(p) = map.npcs.iter().find(|x| x.0 == *n) { return Some(([p.1, p.2], n.get().name.clone())) } }
    let named = match &s.goal { Goal::Reach(_, n) | Goal::Listen(_, n) | Goal::Touch(_, n) if !n.is_empty() => n, _ => &s.place };
    let p = map.place(named)?;
    Some(([p.area[0] + p.area[2] / 2.0, p.area[1] + p.area[3] / 2.0], if p.label.is_empty() { s.text.clone() } else { p.label.clone() }))
}

const ROADS: [(&str, &str); 10] = [("halfway", "verge"), ("halfway", "lowwater"), ("verge", "cinder"), ("cinder", "fulfilment"), ("lowwater", "tether"), ("fulfilment", "tether"), ("tether", "white"), ("white", "relay"), ("relay", "glasswood"), ("glasswood", "choir")];
/// The next map on the shortest road between two.
fn way(from: MapId, to: MapId, me: Option<&rules::Character>) -> Option<MapId> {
    let pass = me.is_some_and(|m| m.flags.get("pass_open").copied().unwrap_or(0) > 0);
    let near = |a: MapId| ROADS.iter().chain(pass.then_some(&("glasswood", "cinder"))).filter_map(move |(x, y)| if *x == a.get().id { MapId::find(y) } else if *y == a.get().id { MapId::find(x) } else { None });
    let (mut seen, mut line) = (vec![to], vec![to]);
    while !line.is_empty() {
        let mut next = vec![];
        for a in line { for b in near(a) { if b == from { return Some(a) }
            if !seen.contains(&b) { seen.push(b); next.push(b) } } }
        line = next;
    }
    None
}

/// What one looks for in a hold behind the name of a person.
fn post(n: NpcId) -> Option<&'static str> {
    let opens = |d: Desk| n.get().talk.iter().flat_map(|p| &p.answers).flat_map(|a| &a.deeds).any(|x| matches!(x, Deed::Open(o) if *o == d));
    [(Desk::Exchange, "Exchange"), (Desk::Stalls, "Stalls"), (Desk::Stash, "Lockers"), (Desk::Repair, "Mending")].into_iter().find(|x| opens(x.0)).map(|x| x.1)
}

impl Kit<'_> {
    pub fn plan(&mut self, s: &mut State) -> bool {
        let Some(m) = &self.view.map else { s.plan = None; return false };
        if s.plan.as_ref().is_none_or(|p| !Arc::ptr_eq(&p.map, m)) { s.plan = Some(plan(self.ctx, m)) }
        true
    }

    pub fn marks(&self) -> Vec<Mark> {
        let v = self.view;
        let Some(m) = &v.map else { return vec![] };
        let mut out: Vec<Mark> = vec![];
        for (s, x, y) in &m.stations { out.push(Mark { at: [*x, *y], name: "mark_station", label: s.get().name.clone(), who: None }) }
        for (n, x, y, _) in &m.npcs {
            let has = v.me.as_ref().and_then(|c| econ::tale::mark(c, *n, v.unix));
            let post = post(*n);
            let name = match has { Some(econ::tale::Mark::News | econ::tale::Mark::Ends) => "mark_quest", _ if post.is_some() => "mark_post", _ => "mark_npc" };
            out.push(Mark { at: [*x, *y], name, label: match (post, n.get().title.as_str()) { (Some(p), _) => format!("{p}, {}", n.get().name), (_, t) if name == "mark_npc" && !t.is_empty() => format!("{}: {t}", n.get().name), _ => n.get().name.clone() }, who: v.things.iter().find(|t| matches!(&t.what, Intro::Npc { npc } if npc == n)).map(|t| t.id) });
        }
        for p in &m.portals { out.push(Mark { at: [p.area[0] + p.area[2] / 2.0, p.area[1] + p.area[3] / 2.0], name: "mark_gate", label: if p.label.is_empty() { p.to.get().name.clone() } else { p.label.clone() }, who: None }) }
        for t in &v.things {
            let (name, label) = match &t.what {
                Intro::Node { node, left, .. } if *left > 0 => ("mark_node", node.get().name.clone()),
                Intro::Monster { kind, boss: true, .. } if !t.fallen => ("mark_boss", kind.get().name.clone()),
                Intro::Player { crew: false, name, of: Some(of), .. } if t.id != v.id => ("dot_hand", format!("{name}, hand of {of}")),
                Intro::Player { crew: false, name, .. } if t.id != v.id => ("dot_player", name.clone()),
                Intro::Monster { kind, .. } if !t.fallen => ("dot_foe", kind.get().name.clone()),
                _ => continue,
            };
            out.push(Mark { at: t.at, name, label, who: Some(t.id) });
        }
        for c in &v.crew { if c.online && c.map == m.id && v.me.as_ref().is_some_and(|me| me.name != c.name) { let at = v.things.iter().find(|t| matches!(&t.what, Intro::Player { name, .. } if *name == c.name)).map_or(c.at, |t| t.at); out.push(Mark { at, name: if c.class.get().hand { "crew_hand" } else { "mark_crew" }, label: c.name.clone(), who: None }) } }
        if let Some((_, at)) = v.grave(self.now).filter(|g| g.0 == m.id) { out.push(Mark { at, name: "mark_fall", label: "What you dropped".into(), who: None }) }
        if let Some((at, label)) = aim(v, m) {
            // Somebody in sight is walked to and spoken to.
            let who = v.things.iter().find(|t| matches!(&t.what, Intro::Npc { .. }) && rules::dist(t.at[0], t.at[1], at[0], at[1]) < 1.5).map(|t| t.id);
            out.push(Mark { at, name: "goal", label, who })
        }
        out
    }

    /// Paints the map as the world lies on the screen. `scale` is points for one meter across, `mid` the place in the middle.
    fn lay(&mut self, p: &Painter, s: &State, r: Rect, mid: [f32; 2], scale: f32, tint: Color32) {
        let Some(plan) = &s.plan else { return };
        let (w, h) = (plan.map.w as f32, plan.map.h as f32);
        let mut m = Mesh::with_texture(plan.texture.id());
        for (x, y, u, v) in [(0.0, 0.0, 0.0, 0.0), (w, 0.0, 1.0, 0.0), (w, h, 1.0, 1.0), (0.0, h, 0.0, 1.0)] { m.vertices.push(egui::epaint::Vertex { pos: iso(r.center(), mid, scale, [x, y]), uv: pos2(u, v), color: tint }) }
        m.add_triangle(0, 1, 2);
        m.add_triangle(0, 2, 3);
        p.with_clip_rect(r.intersect(p.clip_rect())).add(Shape::mesh(m));
    }

    pub fn mark(&mut self, p: &Painter, name: &str, at: Pos2, size: f32) {
        if name == "dot_foe" { p.circle(at, size * 0.13, RED, Stroke::new(1.0, DARK)); return }
        // Hands are square: small for those of others, large for one of the crew.
        if name == "dot_hand" || name == "crew_hand" { let (k, c) = if name == "dot_hand" { (0.28, GREEN) } else { (0.46, TEAL) }; p.rect(Rect::from_center_size(at, Vec2::splat(size * k)), 0, mix(c, DARK, 0.15), Stroke::new(1.5, DARK), egui::StrokeKind::Outside); return }
        if name == "dot_player" { p.circle(at, size * 0.15, BLUE, Stroke::new(1.0, DARK)); return }
        if name == "goal" {
            let beat = if self.view.settings.steady { 0.5 } else { (self.now as f32 * 1.4).fract() };
            p.circle_stroke(at, size * (0.3 + beat * 0.6), Stroke::new(2.0, fade(AMBER, 1.0 - beat)));
            p.circle(at, size * 0.24, AMBER, Stroke::new(1.5, DARK));
            return;
        }
        if name == "mark_fall" {
            let d = size * 0.24;
            for (w, c) in [(5.0, DARK), (2.5, RED)] { for s in [-1.0, 1.0] { p.line_segment([at + vec2(-d, -d * s), at + vec2(d, d * s)], Stroke::new(w, c)); } }
            return;
        }
        let name = if name == "mark_post" { "mark_npc" } else { name };
        if self.art.part(p, name, Rect::from_center_size(at, Vec2::splat(size)), Color32::WHITE) { return }
        let c = match name { "mark_npc" => INK, "mark_quest" => AMBER, "mark_gate" => BLUE, "mark_station" => DIM, "mark_boss" => RED, "mark_crew" => TEAL, _ => GREEN };
        p.circle(at, size * 0.22, c, Stroke::new(1.5, DARK));
    }

    /// The arrow of the character itself.
    fn here(&mut self, p: &Painter, at: Pos2, size: f32) {
        let a = self.view.face;
        // The way on the ground, as it looks on the screen.
        let d = vec2(a.cos() - a.sin(), (a.cos() + a.sin()) / 2.0).normalized();
        let n = vec2(-d.y, d.x);
        p.add(Shape::convex_polygon(vec![at + d * size * 0.62, at - d * size * 0.4 + n * size * 0.4, at - d * size * 0.18], INK, Stroke::new(1.0, DARK)));
        p.add(Shape::convex_polygon(vec![at + d * size * 0.62, at - d * size * 0.18, at - d * size * 0.4 - n * size * 0.4], mix(INK, DARK, 0.25), Stroke::new(1.0, DARK)));
    }

    /// Draws the marks inside a rectangle. Gives the one under the pointer.
    fn pin(&mut self, p: &Painter, r: Rect, mid: [f32; 2], scale: f32, size: f32, labels: bool) -> Option<Mark> {
        let pointer = self.ctx.pointer_latest_pos();
        let mut under = None;
        let clip = p.with_clip_rect(r.intersect(p.clip_rect()));
        let rank = |n: &str| ["goal", "mark_fall", "mark_gate", "mark_boss", "mark_crew", "mark_quest", "mark_post", "mark_station", "mark_npc"].iter().position(|x| *x == if n == "crew_hand" { "mark_crew" } else { n }).unwrap_or(9);
        let mut all: Vec<(Pos2, Mark)> = self.marks().into_iter().filter_map(|m| {
            let mut at = iso(r.center(), mid, scale, m.at);
            let edge = r.shrink(size * 0.7);
            if !edge.contains(at) { if !matches!(m.name, "goal" | "mark_fall" | "mark_crew" | "crew_hand") { return None } at = edge.clamp(at) }
            Some((at, m))
        }).collect();
        all.sort_by_key(|(_, m)| std::cmp::Reverse(rank(m.name)));
        for (at, m) in &all { self.mark(&clip, m.name, *at, size) }
        // Places and jobs carry their names, the weightier first. People, and what finds no room, wait for the pointer.
        let mut taken: Vec<Rect> = vec![];
        let own = all.iter().enumerate().filter(|(_, x)| pointer.is_some_and(|q| r.contains(q) && q.distance(x.0) < size * if x.1.name == "goal" { 1.0 } else { 0.5 })).min_by_key(|(_, x)| rank(x.1.name)).map(|x| x.0);
        for i in own.into_iter().chain((0..all.len()).rev().filter(|i| Some(*i) != own)) {
            let (at, m) = &all[i];
            // The goal that one follows says it already.
            if m.name == "mark_gate" && all.iter().any(|g| g.1.name == "goal" && g.0.distance(*at) < size) { continue }
            if m.name == "mark_quest" && all.iter().any(|g| g.1.name == "goal" && m.label.contains(&g.1.label)) { continue }
            if !labels || own != Some(i) && matches!(m.name, "mark_npc" | "mark_crew" | "crew_hand" | "dot_player" | "dot_hand" | "dot_foe" | "mark_node") { continue }
            let c = match m.name { "goal" | "mark_quest" => AMBER, "mark_fall" => RED, "mark_gate" => BLUE, "mark_crew" | "crew_hand" => TEAL, "mark_boss" => RED, _ => DIM };
            let t = if rank(m.name) < 3 { LABEL } else { TINY };
            let g = self.galley(m.label.clone(), t, f32::INFINITY).size();
            let Some(b) = [CT.anchor_size(*at + vec2(0.0, size * 0.45), g), egui::Align2::CENTER_BOTTOM.anchor_size(*at - vec2(0.0, size * 0.45), g)].into_iter().find(|b| r.contains_rect(*b) && !taken.iter().any(|t| t.intersects(*b))) else { continue };
            taken.push(b);
            self.over_world(&clip, b.center(), C, m.label.clone(), t, if own == Some(i) { INK } else { c });
        }
        if let Some(i) = own { under = Some(all.swap_remove(i).1) }
        let at = iso(r.center(), mid, scale, self.view.at);
        if r.contains(at) { self.here(&clip, at, size * 0.7) }
        under
    }

    /// The map in the corner. Click to walk there.
    pub fn minimap(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let p = ui.painter().clone();
        p.rect_filled(r.shrink(6.0), 8, Color32::from_rgb(9, 12, 11));
        let inside = r.shrink(11.0);
        let scale = 2.1 * s.near;
        self.plan(s);
        self.lay(&p, s, inside, self.view.at, scale, Color32::from_gray(225));
        self.name(ui, &"ground", inside);
        let a = ui.interact(inside, ui.scope_id().with("ground"), egui::Sense::click());
        let under = self.pin(&p, inside, self.view.at, scale, 18.0, false);
        self.nine(&p, "minimap_frame", r);
        if a.hovered() {
            self.cursor = Cursor::Hand;
            let turn = ui.input(|i| i.smooth_scroll_delta().y);
            if turn != 0.0 { s.near = (s.near * (1.0 + turn * 0.004)).clamp(0.5, 2.5) }
            if let Some(m) = &under { self.tip(Tip::new().text(m.label.clone(), SMALL_STRONG, INK)) }
        }
        if a.clicked() { self.go(iso_back(inside.center(), self.view.at, scale, a.interact_pointer_pos().unwrap_or(inside.center())), under) }
    }
    fn go(&mut self, at: [f32; 2], mark: Option<Mark>) {
        self.sound("press");
        match mark { Some(Mark { who: Some(who), .. }) => self.wish(Wish::Reach(who)), Some(m) => self.wish(Wish::Walk(m.at)), None => self.wish(Wish::Walk(at)) }
    }

    /// The map over the world, without a frame.
    pub fn overlay(&mut self, s: &mut State) {
        if !self.plan(s) { return }
        let p = self.under();
        let r = self.room;
        // Dark below it, for bright ground.
        self.lay(&p, s, r, self.view.at, 4.4, Color32::from_black_alpha(110));
        self.lay(&p, s, r, self.view.at, 4.4, Color32::from_white_alpha(120));
        self.pin(&p, r, self.view.at, 4.4, 22.0, true);
    }

    /// The plan of the place that one is on the way to, over the whole window. Nothing until the map is there.
    pub fn ground(&mut self, p: &Painter, s: &mut State) {
        let r = self.room;
        p.rect_filled(r, 0, Color32::from_rgb(12, 17, 18));
        if !self.plan(s) { return }
        let Some((mid, span)) = s.plan.as_ref().map(|m| (m.mid, m.span)) else { return };
        let f = r.translate(vec2(0.0, -r.height() * 0.06));
        let scale = (r.width() * 0.96 / span.x).min(r.height() * 1.02 / span.y);
        self.lay(p, s, f, mid, scale, Color32::from_white_alpha(170));
        let mut p = p.clone();
        p.set_opacity(0.8);
        self.pin(&p, f, mid, scale, 26.0, true);
    }

    /// The chart of the valley, or the plan of this place.
    pub fn chart(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let p = ui.painter().clone();
        let mut c = Cut(r);
        let head = c.top(36.0);
        let here = self.view.map.as_ref().map(|m| m.id.get().name.clone()).unwrap_or_else(|| "This place".into());
        if let Some(n) = self.tabs(ui, "tabs", rect(head.left(), head.top(), 300.0, 36.0), &["The valley", &here], s.chart) { s.chart = n }
        c.top(4.0);
        if s.chart == 1 {
            self.nine(&p, "inset", c.0);
            let f = c.0.shrink(8.0);
            if !self.plan(s) { return }
            let (mid, span) = s.plan.as_ref().map_or(([50.0, 50.0], vec2(100.0, 50.0)), |m| (m.mid, m.span));
            let scale = ((f.width() - 70.0) / span.x).min((f.height() - 70.0) / span.y);
            self.lay(&p, s, f, mid, scale, Color32::from_gray(235));
            self.name(ui, &"plan", f);
            // The whole map at this scale, for whoever reckons a click from meters. It reaches beyond the panel.
            if let Some(m) = &self.view.map { let (w, h) = (m.w as f32, m.h as f32); self.hot.push((format!("{}/ground", self.place), Rect::from_center_size(iso(f.center(), mid, scale, [w / 2.0, h / 2.0]), vec2(w + h, (w + h) / 2.0) * scale))) }
            let a = ui.interact(f, ui.scope_id().with("plan"), egui::Sense::click());
            let under = self.pin(&p, f, mid, scale, 22.0, true);
            if a.hovered() { self.cursor = Cursor::Hand; if under.is_none() { self.fit(&p, rect(f.left() + 6.0, f.bottom() - 24.0, 300.0, 20.0), L, "Click to walk there", SMALL, FAINT); } }
            if a.clicked() { self.go(iso_back(f.center(), mid, scale, a.interact_pointer_pos().unwrap_or(f.center())), under) }
            return;
        }
        let me = self.view.me.as_deref();
        // The words stand below the chart, or beside it where the panel is low.
        let beside = c.0.width() > c.0.height() * 2.1;
        let foot = if beside { let mut side = c.0; side.min.x = side.max.x - (c.0.width() - (c.0.height() - 14.0) * 1.6 - 14.0).min(340.0) + 14.0; c.0.max.x = side.min.x - 14.0; side } else { c.bottom(64.0) };
        self.nine(&p, "inset", c.0);
        let f = c.0.shrink(7.0);
        let picture = self.art.picture("ui/chart").map(|c| (c.texture.id(), c.size));
        let seat = { let k = (f.width() / 1.6).min(f.height()); Rect::from_center_size(f.center(), vec2(k * 1.6, k)) };
        if let Some((id, _)) = picture { p.image(id, seat, Rect::from_min_max(Pos2::ZERO, pos2(1.0, 1.0)), Color32::from_gray(222)); } else {
            p.rect_filled(seat, 2, Color32::from_rgb(22, 26, 24));
            for i in 1..12 { let x = seat.left() + seat.width() * i as f32 / 12.0; p.line_segment([pos2(x, seat.top()), pos2(x, seat.bottom())], Stroke::new(1.0, Color32::from_white_alpha(7))); }
            for i in 1..8 { let y = seat.top() + seat.height() * i as f32 / 8.0; p.line_segment([pos2(seat.left(), y), pos2(seat.right(), y)], Stroke::new(1.0, Color32::from_white_alpha(7))); }
        }
        let on = |m: MapId| { let a = m.get().at; seat.min + vec2(a[0] * seat.width(), a[1] * seat.height()) };
        let known = |m: MapId| me.is_some_and(|c| c.seen.contains(&m));
        for (a, b) in ROADS { if let (Some(a), Some(b)) = (MapId::find(a), MapId::find(b)) {
            let both = known(a) && known(b);
            if known(a) || known(b) { p.add(Shape::dashed_line(&[on(a), on(b)], Stroke::new(if both { 2.5 } else { 1.5 }, if both { fade(INK, 0.75) } else { fade(DIM, 0.5) }), 7.0, 5.0)); }
        } }
        let goal = self.view.follows().and_then(|(q, st, _)| q.get().steps.get(usize::from(st)).and_then(|g| g.map));
        let mut told = me.map(|m| m.map);
        for m in MapId::all() {
            let i = m.get();
            let at = on(m);
            let seen = known(m);
            let spot = Rect::from_center_size(at, Vec2::splat(40.0));
            let a = ui.interact(spot, ui.scope_id().with(("map", m.0)), egui::Sense::hover());
            let c = if i.kind == MapKind::Hold { AMBER } else { INK };
            if seen {
                if i.kind == MapKind::Hold { p.rect_filled(Rect::from_center_size(at, Vec2::splat(15.0)), 1, DARK); p.rect_filled(Rect::from_center_size(at, Vec2::splat(11.0)), 1, c); } else { p.circle(at, 6.0, DARK, Stroke::new(2.5, c)); }
                let t = self.over_world(&p, at + vec2(0.0, 11.0), CT, i.name.clone(), LABEL, if a.hovered() { Color32::WHITE } else { c });
                self.over_world(&p, pos2(at.x, t.bottom() - 3.0), CT, if i.kind == MapKind::Hold { "safe".to_string() } else { format!("{}\u{2013}{}", i.level[0], i.level[1]) }, TINY, if me.is_some_and(|c| i.kind != MapKind::Hold && c.level + 2 < i.level[0]) { RED } else { DIM });
            } else { p.circle(at, 4.0, DARK, Stroke::new(1.5, FAINT)); if a.hovered() { self.over_world(&p, at + vec2(0.0, 9.0), CT, "nobody told you", TINY, FAINT); } }
            if goal == Some(m) { self.mark(&p, "goal", at - vec2(0.0, 22.0), 24.0) }
            if self.view.grave(self.now).is_some_and(|g| g.0 == m) { self.mark(&p, "mark_fall", at - vec2(20.0, 0.0), 26.0) }
            if me.is_some_and(|c| c.map == m) { let up = at - vec2(0.0, if goal == Some(m) { 44.0 } else { 20.0 }); if !self.art.part(&p, "mark_me", Rect::from_center_size(up, Vec2::splat(26.0)), Color32::WHITE) { p.add(Shape::convex_polygon(vec![up + vec2(0.0, 9.0), up + vec2(-7.0, -6.0), up + vec2(7.0, -6.0)], INK, Stroke::new(1.0, DARK))); } }
            for (n, mate) in self.view.crew.iter().filter(|x| x.online && x.map == m && me.is_some_and(|c| c.name != x.name)).enumerate() { p.circle(at + vec2(16.0 + n as f32 * 10.0, -10.0), 4.5, hex(&mate.class.get().accent), Stroke::new(1.0, DARK)); }
            if a.hovered() && seen { told = Some(m) }
        }
        if let Some(m) = told {
            let i = m.get();
            let t = self.text(&p, foot.left_top() + vec2(4.0, 12.0), LT, i.name.clone(), HEAD, INK);
            let levels = if i.kind == MapKind::Hold { "a settlement, safe".to_string() } else { format!("levels {} to {}", i.level[0], i.level[1]) };
            let home = me.is_some_and(|c| c.home == m);
            if beside {
                self.text(&p, foot.left_top() + vec2(4.0, 40.0), LT, levels, SMALL, DIM);
                let h = self.para(&p, foot.min + vec2(4.0, 66.0), foot.width() - 8.0, format!("{}.", i.note), NOTE, DIM);
                if home { self.text(&p, foot.left_top() + vec2(4.0, 76.0 + h), LT, "You wake here after going down", SMALL, AMBER); }
                return;
            }
            self.text(&p, pos2(t.right() + 14.0, t.center().y + 1.0), L, levels, SMALL, DIM);
            self.para(&p, foot.min + vec2(4.0, 40.0), foot.width() - 8.0, format!("{}.", i.note), NOTE, DIM);
            if home { self.text(&p, foot.right_top() + vec2(-4.0, 16.0), RT, "You wake here after going down", SMALL, AMBER); }
        }
    }
}

/// Where a place in meters falls when the map is laid like the world.
fn iso(mid: Pos2, at: [f32; 2], scale: f32, q: [f32; 2]) -> Pos2 { let (x, y) = (q[0] - at[0], q[1] - at[1]); mid + vec2((x - y) * scale, (x + y) * scale / 2.0) }
fn iso_back(mid: Pos2, at: [f32; 2], scale: f32, q: Pos2) -> [f32; 2] { let (d, s) = ((q.x - mid.x) / scale, (q.y - mid.y) * 2.0 / scale); [at[0] + (s + d) / 2.0, at[1] + (s - d) / 2.0] }

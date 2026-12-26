//! Letters over the world: names, numbers, words, labels.

use crate::State;
use crate::kit::*;
use crate::look::*;
use crate::state::*;
use egui::{Align2, Color32, Painter, Pos2, Rect, Stroke, Vec2, pos2, vec2};
use rules::content::DamageKind;
use rules::wire::{Eid, Intro};

impl Kit<'_> {
    pub fn spot_of(&self, at: [f32; 2]) -> Pos2 { let k = self.ctx.pixels_per_point(); pos2(at[0] / k, at[1] / k) }

    /// How far something must move so that no plate covers it, or nothing when that is farther than `far`.
    fn clear(&self, laid: &[Rect], r: Rect, far: Vec2) -> Option<Vec2> {
        let hit = |by: Vec2| laid.iter().find(|l| l.expand(3.0).intersects(r.translate(by)));
        let (room, mut from, mut best) = (self.room.union(r), vec![Vec2::ZERO], None::<Vec2>);
        // A plate often has others beside it.
        for _ in 0..5 {
            let mut next = vec![];
            for by in from {
                let Some(l) = hit(by) else { if best.is_none_or(|b| by.length() < b.length()) { best = Some(by) } continue };
                let l = l.expand(4.0);
                next.extend([vec2(l.left() - r.right(), by.y), vec2(l.right() - r.left(), by.y), vec2(by.x, l.top() - r.bottom()), vec2(by.x, l.bottom() - r.top())].into_iter().filter(|m| m.x.abs() <= far.x && m.y.abs() <= far.y && room.contains_rect(r.translate(*m)) && best.is_none_or(|b| m.length() < b.length())));
            }
            from = next;
        }
        best
    }
    /// Paints everything that hangs over people and things. Gives the thing whose label is under the pointer.
    pub fn over_things(&mut self, s: &mut State) -> Option<Eid> {
        let p = self.under();
        let v = self.view;
        let all = self.ctx.input(|i| v.settings.held(Action::Names, i)) && !self.ctx.text_edit_focused();
        let pointer = self.ctx.pointer_latest_pos().filter(|q| self.ctx.layer_id_at(*q).is_none_or(|l| l.order == egui::Order::Background));
        let mut under = None;
        let mut names: Vec<Rect> = vec![];
        let mut order: Vec<&Thing> = v.things.iter().filter(|t| self.room.expand(120.0).contains(self.spot_of(t.foot))).collect();
        let person = |t: &Thing| matches!(t.what, Intro::Player { .. } | Intro::Npc { .. });
        // People first: the strips of things make room for their names and marks.
        order.sort_by(|a, b| person(b).cmp(&person(a)).then(b.foot[1].total_cmp(&a.foot[1])));
        for t in order {
            let (head, foot) = (self.spot_of(t.head), self.spot_of(t.foot));
            // `over` is only ever something one can use.
            let empty = matches!(&t.what, Intro::Node { left: 0, .. }) && v.over.is_none() && pointer.is_some_and(|q| Rect::from_two_pos(head, foot).expand2(vec2(24.0, 4.0)).contains(q));
            let hot = v.over == Some(t.id) || empty;
            let name = match &t.what { Intro::Player { name, .. } => name.as_str(), Intro::Npc { npc } => &npc.get().name, Intro::Monster { kind, named, .. } => named.as_deref().unwrap_or(&kind.get().name), Intro::Helper { kind, .. } => &kind.get().name, _ => "" };
            let head = if name.is_empty() { head } else {
                // Whoever is quite behind a plate has no name beside it.
                if s.laid.iter().any(|l| l.contains(head) && l.contains(foot)) { continue }
                let of = if let Intro::Player { of: Some(of), .. } = &t.what { self.width(&format!("hand of {of}"), TINY) } else { 54.0 };
                let (w, h) = (self.width(name, SMALL_STRONG).max(of), if matches!(t.what, Intro::Npc { .. }) { 44.0 } else { 26.0 });
                let Some(by) = self.clear(&s.laid, Rect::from_min_max(head - vec2(w / 2.0, h), head + vec2(w / 2.0, 6.0)), vec2(w / 2.0 + 56.0, 92.0) * if hot { 2.0 } else { 1.0 }) else { continue };
                let mut head = head + by;
                // Of two names on one spot the one behind goes up.
                if hot || match &t.what { Intro::Npc { .. } => rules::dist(t.at[0], t.at[1], v.at[0], v.at[1]) < 14.0, Intro::Player { .. } => t.id != v.id, _ => false } {
                    let robot = matches!(t.what, Intro::Player { of: Some(_), .. });
                    let at = |head: Pos2| if robot { Rect::from_min_max(head - vec2(w / 2.0, 33.0), head + vec2(w / 2.0, 6.0)) } else { Rect::from_center_size(head - vec2(0.0, 9.0), vec2(self.width(name, SMALL_STRONG) + 4.0, 15.0)) };
                    for _ in 0..3 { if names.iter().any(|n| n.intersects(at(head))) { head.y -= 16.0 } }
                    names.push(at(head));
                }
                head
            };
            let near = |d: f32| rules::dist(t.at[0], t.at[1], v.at[0], v.at[1]) < d;
            match &t.what {
                Intro::Player { name, crew, agent, of, .. } => {
                    let t_head = head;
                    if t.id == v.id || !(hot || *crew || v.settings.names != Names::Nobody) { continue }
                    // A hand carries the name of whoever answers for it.
                    if let Some(of) = of { self.over_world(&p, head - vec2(0.0, 9.0), C, format!("hand of {of}"), TINY, DIM); }
                    let head = head - vec2(0.0, if of.is_some() { 16.0 } else { 0.0 });
                    let r = self.over_world(&p, head - vec2(0.0, 9.0), C, name.clone(), SMALL_STRONG, if t.fallen { RED } else if *crew { TEAL } else { mix(INK, BLUE, 0.6) });
                    if *agent && of.is_none() { self.over_world(&p, pos2(r.right() + 6.0, r.center().y), L, "agent", TINY, FAINT); }
                    if *crew || t.life < 1.0 { self.small_bar(&p, t_head + vec2(0.0, 3.0), 54.0, t.life, Color32::from_rgb(176, 50, 38)) }
                    if t.fallen { self.over_world(&p, head - vec2(0.0, 26.0), C, "down", TINY, RED); }
                }
                Intro::Npc { npc } => {
                    let mark = v.me.as_ref().and_then(|m| econ::tale::mark(m, *npc, v.unix));
                    let mut y = head.y - 9.0;
                    if hot || all || v.settings.names != Names::Nobody && near(14.0) {
                        let n = npc.get();
                        if hot { self.over_world(&p, pos2(head.x, y), C, n.title.clone(), TINY, DIM); y -= 17.0 }
                        self.over_world(&p, pos2(head.x, y), C, n.name.clone(), SMALL_STRONG, Color32::from_rgb(0xe6, 0xd2, 0x9a));
                        y -= 12.0;
                    }
                    if let Some(m) = mark {
                        use econ::tale::Mark;
                        let bob = if v.settings.steady { 0.0 } else { (self.now as f32 * 2.2).sin() * 2.5 };
                        let at = pos2(head.x, y - 14.0 + bob);
                        // Side work is paler than the story.
                        let story = || v.me.as_ref().is_none_or(|c| crate::hold::calls(c, *npc, v.unix) == Some(true));
                        let (sign, c) = match m { Mark::News => ("!", if story() { AMBER } else { INK }), Mark::Ends => ("?", AMBER), Mark::Waits => ("?", FAINT) };
                        names.push(self.over_world(&p, at, C, sign, Type(Face::Title, 34.0), c));
                    }
                }
                Intro::Monster { kind, level, named, boss } => {
                    if t.fallen || *boss { continue }
                    let shown = hot || v.settings.names == Names::Everyone || v.settings.names == Names::Some && (t.life < 1.0 || named.is_some() && near(16.0));
                    if !shown { continue }
                    if hot || named.is_some() || v.settings.names == Names::Everyone { self.over_world(&p, head - vec2(0.0, 8.0), C, named.clone().unwrap_or_else(|| kind.get().name.clone()), SMALL_STRONG, if named.is_some() { AMBER } else { INK }); }
                    self.small_bar(&p, head + vec2(0.0, 4.0), 50.0, t.life, Color32::from_rgb(186, 44, 30));
                    let me = v.me.as_ref().map_or(1, |m| m.level);
                    if *level > me + 3 { self.over_world(&p, head + vec2(-33.0, 4.0), C, level.to_string(), TINY, RED); }
                }
                Intro::Helper { of, kind, .. } => { if hot { self.over_world(&p, head - vec2(0.0, 8.0), C, format!("{}, with {of}", kind.get().name), TINY, TEAL); } self.small_bar(&p, head + vec2(0.0, 4.0), 40.0, t.life, TEAL) }
                Intro::Loot { quality: q, name, count, cells, .. } => {
                    if !(hot || all || near(2.5) && v.settings.names != Names::Nobody) { continue }
                    let word = if *cells > 0 { format!("{cells} cells") } else if *count > 1 { format!("{name} ×{count}") } else { name.clone() };
                    let c = if *cells > 0 { AMBER } else { quality(*q) };
                    if self.label(&p, &s.laid, foot - vec2(0.0, 22.0), &word, c, hot, pointer, &mut names) { under = Some(t.id) }
                }
                Intro::Node { node, left, .. } => if hot || all && *left > 0 {
                    let n = node.get();
                    let able = v.me.as_ref().is_none_or(|m| econ::make::may_gather(m, *node).is_ok());
                    let word = if *left == 0 { format!("{}: empty, fills again", n.name) } else if able { n.name.clone() } else { format!("{}: {} {}", n.name, n.trade.get().name, n.level) };
                    if self.label(&p, &s.laid, head, &word, if *left == 0 { FAINT } else if able { GREEN } else { RED }, hot, pointer, &mut names) { under = Some(t.id) }
                },
                Intro::Station { station } => if hot || all || near(5.0) && v.settings.names != Names::Nobody { if self.label(&p, &s.laid, head, &station.get().name, INK, hot, pointer, &mut names) { under = Some(t.id) } },
                Intro::Portal { to, open } => { let word = if *open { format!("To {}", to.get().name) } else { format!("{}: closed", to.get().name) }; if self.label(&p, &s.laid, head, &word, if *open { BLUE } else { FAINT }, hot, pointer, &mut names) { under = Some(t.id) } }
            }
        }
        let laid = [s.laid.clone(), names].concat();
        self.leaves(&p, &laid);
        self.bubbles(&p, s, laid);
        self.floats(s);
        if under.is_some() { self.cursor = Cursor::Take }
        under
    }

    /// A small sheet over every note that is near, and fainter once it was read.
    fn leaves(&mut self, p: &Painter, laid: &[Rect]) {
        let v = self.view;
        for (i, l) in v.notes.iter().enumerate() {
            let hot = l.over || v.note == Some(l.note);
            let bob = if v.settings.steady || l.read { 0.0 } else { (self.now as f32 * 2.2 + i as f32).sin() * 2.5 };
            let mut at = self.spot_of(l.head) - vec2(0.0, 16.0);
            // Not on the chest of whoever stands on it.
            if let Some(me) = v.thing(v.id) { let (head, foot) = (self.spot_of(me.head), self.spot_of(me.foot)); if (at.x - foot.x).abs() < 26.0 && at.y > head.y - 14.0 && at.y < foot.y { at.y = head.y - 14.0 } }
            let Some(by) = self.clear(laid, Rect::from_center_size(at, vec2(20.0, 28.0)), vec2(60.0, 60.0)) else { continue };
            let at = at + by + vec2(0.0, bob);
            let a = if hot { 1.0 } else if l.read { 0.42 } else { 0.9 };
            let q = |x: f32, y: f32| { let (s, c) = 0.14f32.sin_cos(); at + vec2(x * c - y * s, x * s + y * c) };
            let sheet = |g: f32| vec![q(-7.0 - g, -10.0 - g), q(3.0 + g * 0.6, -10.0 - g), q(7.0 + g, -6.0 - g * 0.6), q(7.0 + g, 10.0 + g), q(-7.0 - g, 10.0 + g)];
            p.add(egui::Shape::convex_polygon(sheet(3.0), Color32::from_black_alpha((120.0 * a) as u8), Stroke::NONE));
            p.add(egui::Shape::convex_polygon(sheet(1.2), fade(if hot { AMBER } else { DARK }, a), Stroke::NONE));
            p.add(egui::Shape::convex_polygon(sheet(0.0), fade(INK, a), Stroke::NONE));
            for (y, w) in [(-4.0, 8.0), (0.0, 9.0), (4.0, 6.0)] { p.line_segment([q(-4.5, y), q(w - 4.5, y)], Stroke::new(1.4, fade(DARK, 0.75 * a))); }
            if hot && !self.reading { self.over_world(p, at - vec2(0.0, 22.0), Align2::CENTER_CENTER, "Read", SMALL_STRONG, INK); }
            if l.over { self.cursor = Cursor::Hand }
        }
    }

    fn small_bar(&self, p: &Painter, mid: Pos2, wide: f32, share: f32, c: Color32) {
        let r = Rect::from_center_size(mid, vec2(wide, 5.0));
        p.rect_filled(r.expand(1.0), 1, Color32::from_black_alpha(210));
        p.rect_filled(Rect::from_min_size(r.min, vec2(r.width() * share.clamp(0.0, 1.0), r.height())), 0, c);
        p.rect_filled(Rect::from_min_size(r.min, vec2(r.width() * share.clamp(0.0, 1.0), 1.5)), 0, Color32::from_white_alpha(50));
    }

    /// A strip with a name on it. Strips move up out of each other's way.
    fn label(&mut self, p: &Painter, laid: &[Rect], at: Pos2, s: &str, c: Color32, hot: bool, pointer: Option<Pos2>, taken: &mut Vec<Rect>) -> bool {
        let g = self.galley(s, SMALL_STRONG, f32::INFINITY);
        let mut r = Rect::from_center_size(at, g.size() + vec2(16.0, 3.0));
        let Some(by) = self.clear(laid, r, vec2(r.width() / 2.0 + 30.0, 74.0)) else { return false };
        r = r.translate(by);
        for _ in 0..24 { match taken.iter().find(|t| t.intersects(r)) { Some(t) => r = r.translate(vec2(0.0, t.top() - r.bottom() - 1.0)), None => break } }
        if laid.iter().any(|l| l.intersects(r)) { return false }
        taken.push(r);
        let over = pointer.is_some_and(|q| r.contains(q));
        p.rect_filled(r, 2, if over || hot { Color32::from_rgba_unmultiplied(54, 48, 30, 240) } else { Color32::from_rgba_unmultiplied(10, 12, 11, 205) });
        p.rect_filled(Rect::from_min_size(r.min, vec2(2.0, r.height())), 0, c);
        p.galley_with_override_text_color(r.min + vec2(9.0, 1.0), g, if over { mix(c, Color32::WHITE, 0.4) } else { c });
        over
    }

    /// What somebody says, clear of what is `taken`: plates, names, marks, and what others say.
    fn bubbles(&mut self, p: &Painter, s: &mut State, mut taken: Vec<Rect>) {
        for b in &self.view.bubbles {
            let long = 3.0 + b.what.text.len() as f32 * 0.055;
            let age = b.age(self.now);
            if age > long { continue }
            let Some(t) = self.view.thing(b.what.who) else { continue };
            // What a common foe growls is not worth the sight of it. A boss says what comes.
            let common = matches!(t.what, Intro::Monster { boss: false, .. });
            if common && self.view.target == Some(t.id) { continue }
            let a = ((long - age) / 0.5).min(age / 0.12).clamp(0.0, 1.0);
            let g = self.galley(b.what.text.clone(), SMALL, 230.0);
            // Above the name, and above the mark where there is one.
            let up = match &t.what { Intro::Npc { npc } if self.view.me.as_ref().is_some_and(|m| econ::tale::mark(m, *npc, self.view.unix).is_some()) => 82.0, Intro::Npc { .. } => 48.0, _ => 30.0 };
            let foot = self.spot_of(t.head) - vec2(0.0, up);
            if !self.room.expand2(vec2(40.0, 60.0)).contains(foot) { continue }
            let r = Rect::from_min_size(pos2(foot.x - g.size().x / 2.0 - 12.0, foot.y - g.size().y - 14.0), g.size() + vec2(24.0, 14.0));
            // Whoever stands at the edge of the window is heard in full.
            let inside = |r: Rect| r.translate(vec2((self.room.left() + 6.0 - r.left()).max(0.0) - (r.right() + 6.0 - self.room.right()).max(0.0), (self.room.top() + 6.0 - r.top()).max(0.0)));
            let r = inside(r);
            let r = inside(r.translate(self.clear(&taken, r, vec2(260.0, 200.0)).or_else(|| self.clear(&s.laid, r, vec2(400.0, 260.0))).unwrap_or_default()));
            let r = match s.plate { Some(b) if b.intersects(r) => if common { continue } else { r.translate(vec2(0.0, b.bottom() + 4.0 - r.top())) }, _ => r };
            taken.push(r);
            let tail = foot.x.clamp(r.left() + 12.0, r.right() - 12.0);
            p.add(egui::Shape::convex_polygon(vec![pos2(tail - 6.0, r.bottom() - 1.0), pos2(tail + 6.0, r.bottom() - 1.0), pos2(tail, r.bottom() + 8.0)], Color32::from_rgba_unmultiplied(14, 17, 16, (232.0 * a) as u8), Stroke::NONE));
            p.rect_filled(r, 4, Color32::from_rgba_unmultiplied(14, 17, 16, (232.0 * a) as u8));
            p.rect_stroke(r, 4, Stroke::new(1.0, Color32::from_white_alpha((34.0 * a) as u8)), egui::StrokeKind::Inside);
            p.galley_with_override_text_color(r.min + vec2(12.0, 7.0), g, fade(INK, a));
        }
        s.heads.retain(|_, h| self.now - h.1 < 3.0);
    }

    /// Numbers that rise from whoever was hit. They stay where the last picture had them when that one is gone.
    fn floats(&mut self, s: &mut State) {
        if !self.view.settings.numbers { return }
        let p = self.under();
        let mut taken: Vec<Rect> = vec![];
        for f in &self.view.floats {
            let age = f.age(self.now);
            if !(0.0..1.15).contains(&age) { continue }
            let f8 = &f.what;
            if let Some(t) = self.view.thing(f8.who) { s.heads.insert(f8.who, (self.spot_of(t.head), self.now)); }
            let Some((head, _)) = s.heads.get(&f8.who) else { continue };
            let me = f8.who == self.view.id;
            let toss = (f8.since * 7919.0).fract() as f32 - 0.5;
            let rise = 1.0 - (1.0 - ((self.now - f8.since) as f32 / 1.15).min(1.0)).powi(3);
            let at = *head + vec2(toss * 46.0 + toss * 34.0 * rise, 6.0 - 62.0 * rise);
            let a = ((1.15 - age) / 0.4).clamp(0.0, 1.0);
            let (text, c) = if f8.amount < 0 { (format!("+{}", -f8.amount), GREEN) } else if f8.amount == 0 { (if f8.stopped { "stopped" } else { "missed" }.into(), DIM) } else { (f8.amount.to_string(), if me { Color32::from_rgb(255, 92, 70) } else { harm(f8.kind) }) };
            let c = if !me && !f8.mine && f8.amount > 0 { mix(c, FAINT, 0.6) } else if f8.stopped { mix(c, FAINT, 0.5) } else { c };
            let pop = 1.0 + 0.5 * (1.0 - age / 0.13).clamp(0.0, 1.0);
            let size = if f8.crit { 34.0 } else if f8.mine || me { 24.0 } else { 18.0 };
            // Sizes go in steps, so that few letters are cut anew.
            let size = (size * pop / 4.0).round() * 4.0;
            // Where two touch, the later one goes up.
            let mut room = Rect::from_center_size(at, self.galley(text.clone(), Type(Face::Figures, size), f32::INFINITY).size() * vec2(1.0, 0.8));
            for _ in 0..4 { let Some(b) = taken.iter().find(|b| b.intersects(room)) else { break }; room = room.translate(vec2(0.0, b.top() - room.bottom() - 0.5)) }
            taken.push(room);
            let at = room.center();
            self.over_world(&p, at, Align2::CENTER_CENTER, text, Type(Face::Figures, size), fade(if f8.crit && f8.kind == DamageKind::Blunt { AMBER } else { c }, a));
        }
    }
}

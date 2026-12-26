//! Journal, crew, settings, keys and the menu.

use crate::kit::*;
use crate::look::*;
use crate::state::*;
use crate::{Panel, State};
use egui::{Color32, Rect, Stroke, Ui, pos2, vec2};
use rules::content::QuestId;
use rules::numbers;
use rules::person::Progress;
use rules::wire::{Crew, Up};

pub fn act(a: &str) -> &'static str { match a { "prologue" => "Prologue: Halfway", "one" => "I. Eleven Seconds", "two" => "II. Cold Chain", "three" => "III. Proof of Delivery", "four" => "IV. Signature", _ => "Work" } }
fn order(a: &str) -> usize { ["prologue", "one", "two", "three", "four"].iter().position(|x| *x == a).unwrap_or(9) }

/// The open jobs, or those that are done, in the order of the story.
pub fn listed(me: &rules::Character, tab: usize) -> Vec<(QuestId, u8)> {
    let mut list: Vec<(QuestId, u8)> = me.quests.iter().filter_map(|(q, p)| match (p, tab) { (Progress::On { step, .. }, 0) => Some((*q, *step)), (Progress::Done { .. }, 1) => Some((*q, u8::MAX)), _ => None }).collect();
    list.sort_by_key(|(q, _)| (order(&q.get().act), q.get().level));
    list
}

impl Kit<'_> {
    pub fn journal(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let p = ui.painter().clone();
        let mut c = Cut(r);
        let head = c.top(36.0);
        if let Some(n) = self.tabs(ui, "tabs", rect(head.left(), head.top(), 260.0, 36.0), &["Open", "Done"], s.journal.0) { s.journal = (n, None) }
        c.top(4.0);
        let list = listed(me, s.journal.0);
        if list.is_empty() {
            c.top(12.0);
            let h = self.para(&p, c.0.min + vec2(4.0, 0.0), r.width() - 8.0, if s.journal.0 == 0 { "No work yet. Whoever has a mark over their head has some for you." } else { "Nothing is done yet." }, BODY, INK);
            if s.journal.0 == 0 && self.button(ui, "where", rect(c.0.left(), c.0.top() + h + 14.0, 190.0, 36.0), "Show them on the map", Key::Main) { s.chart = 1; self.open(s, Panel::Chart) }
            return;
        }
        if s.journal.1.is_none_or(|q| !list.iter().any(|l| l.0 == q)) { s.journal.1 = me.follows.filter(|f| list.iter().any(|l| l.0 == *f)).or(list.first().map(|l| l.0)) }
        let left = c.left(r.width() * 0.4);
        c.left_gap(10.0);
        self.nine(&p, "inset", left);
        self.scroll(ui, "list", left.shrink(9.0), |k, ui, r| {
            let p = ui.painter().clone();
            let mut y = r.top();
            let mut last = "";
            for (q, _) in &list {
                let quest = q.get();
                if quest.act != last { last = &quest.act; if y > r.top() { y += 6.0 } k.heading(&p, rect(r.left() + 4.0, y, r.width() - 6.0, 24.0), act(last)); y += 27.0 }
                let row = rect(r.left(), y, r.width(), 32.0);
                let a = k.spot(ui, ("quest", &quest.id), row);
                let on = s.journal.1 == Some(*q);
                if on { p.rect_filled(row, 2, Color32::from_rgba_unmultiplied(232, 169, 58, 34)); p.rect_filled(rect(row.left(), row.top(), 3.0, row.height()), 0, AMBER); } else if a.hovered() { p.rect_filled(row, 2, Color32::from_white_alpha(14)); }
                if me.follows == Some(*q) { k.mark(&p, "goal", pos2(row.right() - 14.0, row.center().y), 17.0) }
                k.fit(&p, Rect::from_min_max(pos2(row.left() + 10.0, row.top()), pos2(row.right() - 26.0, row.bottom())), L, quest.name.clone(), BODY, if on { INK } else { DIM });
                if a.clicked() { k.sound("page"); s.journal.1 = Some(*q); s.sure = false }
                y += 34.0;
            }

            y - r.top()
        });
        let d = c.0;
        self.nine(&p, "panel_dark", d);
        let Some((q, step)) = s.journal.1.and_then(|q| list.iter().find(|l| l.0 == q)).copied() else { return };
        let quest = q.get();
        let i = d.shrink(18.0);
        let mut body = Cut(i);
        let foot = body.bottom(if step == u8::MAX { 0.0 } else { 46.0 });
        self.scroll(ui, ("page", q.0), body.0, |k, ui, r| {
            let p = ui.painter().clone();
            let mut y = r.top();
            y += k.para(&p, pos2(r.left(), y), r.width(), quest.name.clone(), Type(Face::Label, 25.0), INK);
            k.text(&p, pos2(r.left(), y), LT, format!("{}, level {}", act(&quest.act), quest.level), SMALL, DIM);
            y += 30.0;
            y += k.para(&p, pos2(r.left(), y), r.width(), quest.note.clone(), BODY, DIM) + 14.0;
            for (n, g) in quest.steps.iter().enumerate() {
                let n8 = n as u8;
                if n8 > step { break }
                let now = n8 == step;
                let mut text = g.text.clone();
                if now { if let Some((_, have, of)) = econ::tale::progress(me, q) { if of > 1 { text = format!("{text} ({have} of {of})") } } }
                let box_ = rect(r.left() + 1.0, y + 4.0, 13.0, 13.0);
                p.rect_stroke(box_, 1, Stroke::new(1.5, if now { AMBER } else { FAINT }), egui::StrokeKind::Inside);
                if !now { p.line_segment([box_.min + vec2(3.0, 7.0), box_.min + vec2(6.0, 10.0)], Stroke::new(2.0, GREEN)); p.line_segment([box_.min + vec2(6.0, 10.0), box_.min + vec2(11.0, 2.0)], Stroke::new(2.0, GREEN)); }
                y += k.para(&p, pos2(r.left() + 24.0, y), r.width() - 26.0, text, if now { STRONG } else { BODY }, if now { INK } else { FAINT });
                if now { if let Some(m) = g.map { k.text(&p, pos2(r.left() + 24.0, y + 9.0), L, m.get().name.clone(), SMALL, AMBER); y += 20.0 } }
                y += 6.0;
            }
            if quest.xp > 0 || quest.cells > 0 || !quest.gives.is_empty() {
                y += 6.0;
                k.heading(&p, rect(r.left(), y, r.width(), 24.0), if step == u8::MAX { "It gave you" } else { "It is worth" });
                k.reward(ui, &p, q, pos2(r.left() + 2.0, y + 34.0));
                y += 70.0;
            }
            y - r.top()
        });
        if step != u8::MAX {
            let follows = me.follows == Some(q);
            let b = rect(foot.left(), foot.top() + 8.0, 170.0, 38.0);
            if self.button(ui, "follow", b, if follows { "Stop following" } else { "Follow this" }, if follows { Key::Usual } else { Key::Main }) { self.tell(Up::Follow { quest: if follows { None } else { Some(q) } }) }
            if quest.act == "work" { let b = rect(foot.right() - 170.0, foot.top() + 8.0, 170.0, 38.0); if self.button(ui, "leave", b, if s.sure { "Yes, give it up" } else { "Give up the quest" }, Key::Usual) { if s.sure { self.tell(Up::Drop_ { quest: q }); s.sure = false } else { s.sure = true } } }
        }
    }

    pub fn crew(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let p = ui.painter().clone();
        let mut c = Cut(r);
        let foot = c.bottom(126.0);
        let people = &self.view.crew;
        if people.is_empty() {
            let h = self.para(&p, c.0.min + vec2(2.0, 2.0), r.width() - 4.0, "You walk alone", HEAD, INK);
            self.para(&p, c.0.min + vec2(2.0, h + 10.0), r.width() - 4.0, "Up to five can go together. A crew shares what it learns nearby, and sees each other on the map. Anyone can get you up when you are down.", BODY, DIM);
        }
        let head = people.first().is_some_and(|x| x.name == me.name);
        for (n, m) in people.iter().enumerate() {
            let row = c.top(66.0);
            c.top(6.0);
            self.nine(&p, "inset", row);
            let tag = rect(row.left() + 10.0, row.top() + 10.0, 46.0, 46.0);
            self.badge(&p, tag, m.class, m.level, m.online);
            let place = self.fit(&p, Rect::from_min_max(pos2(row.right() - 170.0, row.top() + 9.0), pos2(row.right() - 48.0, row.top() + 31.0)), R, if m.online { m.map.get().name.clone() } else { "away".into() }, SMALL, DIM);
            self.fit(&p, Rect::from_min_max(pos2(tag.right() + 12.0, row.top() + 9.0), pos2(place.left() - 8.0, row.top() + 31.0)), L, m.name.clone(), STRONG, if m.online { INK } else { FAINT });
            let b = rect(tag.right() + 12.0, row.top() + 40.0, row.width() - 120.0, 8.0);
            let (life, blood) = (f32::from(m.life) / 255.0, if m.life < 77 { RED } else { Color32::from_rgb(170, 48, 38) });
            if m.class.get().hand {
                self.gauge(&p, b, f32::from(m.charge) / 255.0, if m.charge < 51 { AMBER } else { TEAL });
                self.gauge(&p, rect(b.left(), b.bottom() + 3.0, b.width(), 4.0), life, blood);
            } else { self.gauge(&p, b, life, blood) }
            if head && m.name != me.name && self.knob(ui, ("remove", n), pos2(row.right() - 24.0, row.center().y), 26.0, "close", true) { self.tell(Up::Crew(Crew::Remove { name: m.name.clone() })) }
        }
        self.heading(&p, rect(foot.left(), foot.top(), foot.width(), 24.0), "Ask someone");
        let line = rect(foot.left(), foot.top() + 32.0, foot.width(), 36.0);
        let a = self.field(ui, "name", Rect::from_min_max(line.min, pos2(line.right() - 104.0, line.bottom())), &mut s.invite, "Their name", false, 20);
        let enter = a.lost_focus() && ui.input(|i| i.key_pressed(egui::Key::Enter));
        let ready = s.invite.trim().len() > 1;
        if self.button(ui, "ask", rect(line.right() - 96.0, line.top(), 96.0, 36.0), "Ask", if ready { Key::Main } else { Key::Off }) || enter && ready { self.sound("invite"); self.tell(Up::Crew(Crew::Invite { name: std::mem::take(&mut s.invite).trim().to_string() })) }
        let mut x = foot.left();
        if self.view.things.iter().any(|t| t.id != self.view.id && matches!(t.what, rules::wire::Intro::Player { crew: false, .. })) { x = self.text(&p, pos2(x, foot.bottom() - 14.0), L, "Near you", SMALL, DIM).right() + 12.0 }
        let near: Vec<String> = self.view.things.iter().filter(|t| t.id != self.view.id).filter_map(|t| if let rules::wire::Intro::Player { name, crew: false, .. } = &t.what { Some(name.clone()) } else { None }).take(3).collect();
        for (n, name) in near.iter().enumerate() { let w = self.width(name, SMALL_STRONG); if self.link(ui, ("near", n), pos2(x, foot.bottom() - 14.0), L, name, SMALL_STRONG, AMBER) { s.invite = name.clone() } x += w + 18.0; }
        if !people.is_empty() && self.link(ui, "leave", pos2(foot.right(), foot.bottom() - 14.0), R, "Leave the crew", SMALL_STRONG, RED) { self.tell(Up::Crew(Crew::Leave)) }
    }

    /// A plate with the color of a class and a level on it.
    pub fn badge(&mut self, p: &egui::Painter, r: Rect, class: rules::content::ClassId, level: u8, on: bool) {
        let c = class.get();
        let accent = if on { hex(&c.accent) } else { Color32::from_gray(80) };
        self.nine(p, "slot_skill", r);
        let i = r.shrink(5.0);
        p.rect_filled(i, 2, mix(accent, DARK, 0.62));
        if let Some(pic) = self.art.picture(&format!("ui/portraits/class_{}", c.id)) {
            let k = 0.8;
            p.image(pic.texture.id(), i, Rect::from_min_size(pos2((1.0 - k) / 2.0, 0.04), vec2(k, k * pic.size.x / pic.size.y)), if on { Color32::WHITE } else { Color32::from_gray(90) });
        } else if self.art.icon(p, &format!("classes/{}", c.id), i.shrink(1.0), if on { Color32::WHITE } else { Color32::from_gray(110) }) {
        } else { self.text(p, i.center() - vec2(0.0, 3.0), C, &c.name[..1], Type(Face::Label, r.height() * 0.5), mix(accent, INK, 0.5)); }
        self.over_world(p, r.right_bottom() - vec2(6.0, 3.0), egui::Align2::RIGHT_BOTTOM, level.to_string(), TINY, INK);
    }

    pub fn settings(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let p = ui.painter().clone();
        let v = self.view.settings.clone();
        let mut c = Cut(r);
        let head = c.top(36.0);
        if let Some(n) = self.tabs(ui, "tabs", rect(head.left(), head.top(), 330.0, 36.0), &["Sound", "Picture", "Keys"], s.settings) { s.settings = n; s.binding = None }
        c.top(4.0);
        self.nine(&p, "inset", c.0);
        let f = c.0.shrink2(vec2(20.0, 16.0));
        let line = |n: f32| rect(f.left(), f.top() + n * 50.0, f.width(), 40.0);
        let lever = |k: &mut Self, n: f32, name: &'static str, share: f32, shown: String| {
            let l = line(n);
            k.text(&p, l.left_center(), L, name, BODY, INK);
            k.text(&p, l.right_center(), R, shown, FIGURE, AMBER);
            k.slider(ui, name, Rect::from_min_max(pos2(l.left() + l.width() * 0.4, l.top()), pos2(l.right() - 64.0, l.bottom())), share)
        };
        let share = |v: f32| format!("{}%", (v * 100.0).round());
        match s.settings {
            0 => {
                if let Some(x) = lever(self, 0.0, "Sounds", v.sound, share(v.sound)) { self.set(|s| s.sound = x) }
                if let Some(x) = lever(self, 1.0, "Music", v.music, share(v.music)) { self.set(|s| s.music = x) }
                if let Some(x) = lever(self, 2.0, "Places and weather", v.ambience, share(v.ambience)) { self.set(|s| s.ambience = x) }
            }
            1 => {
                // The size changes when the lever is let go, or it would run from under the pointer.
                let low = ((crate::CLOSEST / crate::fit(self.ctx)).max(0.8) * 20.0).ceil() / 20.0;
                let size = s.scale.unwrap_or(v.scale).max(low);
                if let Some(x) = lever(self, 0.0, "Size of the interface", (size - low) / (1.5 - low), share(size)) { s.scale = Some(((low + x * (1.5 - low)) * 20.0).round() / 20.0) }
                if !ui.input(|i| i.pointer.any_down()) { if let Some(x) = s.scale.take() { if x != v.scale { self.set(|s| s.scale = x) } } }
                if let Some(x) = lever(self, 1.0, "Sharpness of the world", (v.picture - 0.5) / 0.5, share(v.picture)) { self.set(|s| s.picture = 0.5 + x * 0.5) }
                if let Some(x) = lever(self, 2.0, "Shaking of the picture", v.shake, share(v.shake)) { self.set(|s| s.shake = x) }
                let third = |n: f32, i: usize| { let l = line(n); let w = l.width() * 0.6 / 3.0; rect(l.right() - (3 - i) as f32 * w, l.top() + 3.0, w - 6.0, 34.0) };
                for (n, name) in [(3.0, "Detail of the world"), (4.0, "Names")] { self.text(&p, line(n).left_center(), L, name, BODY, INK); }
                for (i, (n, name)) in [(Detail::Low, "Low"), (Detail::Normal, "Normal"), (Detail::High, "High")].into_iter().enumerate() { if self.button(ui, ("detail", i), third(3.0, i), name, if v.detail == n { Key::Main } else { Key::Usual }) { self.set(|s| s.detail = n) } }
                for (i, (n, name)) in [(Names::Nobody, "None"), (Names::Some, "Some"), (Names::Everyone, "All")].into_iter().enumerate() { if self.button(ui, ("names", i), third(4.0, i), name, if v.names == n { Key::Main } else { Key::Usual }) { self.set(|s| s.names = n) } }
                let half = |n: f32, side: f32| { let l = line(n); rect(l.left() + side * (l.width() / 2.0 + 14.0), l.top(), l.width() / 2.0 - 14.0, 40.0) };
                if self.switch(ui, "numbers", half(5.0, 0.0), "Damage numbers", v.numbers) { self.set(|s| s.numbers = !s.numbers) }
                if self.switch(ui, "steady", half(5.0, 1.0), "Steady lights", v.steady) { self.set(|s| s.steady = !s.steady) }
                if self.switch(ui, "small map", half(6.0, 0.0), "Map in the corner", v.minimap) { self.set(|s| s.minimap = !s.minimap) }
                if self.switch(ui, "full", half(6.0, 1.0), "Full screen", v.fullscreen) { self.set(|s| s.fullscreen = !s.fullscreen) }
                if self.switch(ui, "hints", half(7.0, 0.0), "Line of keys", v.hints) { self.set(|s| s.hints = !s.hints) }
                let (fps, ping) = self.view.pace;
                if fps > 0.0 { let l = half(7.0, 1.0); self.text(&p, l.left_center(), L, if self.view.alone.is_some() { format!("{} frames a second", fps.round()) } else { format!("{} frames a second, {} ms", fps.round(), ping.round()) }, SMALL, FAINT); }
            }
            _ => {
                let foot = rect(f.left(), f.bottom() - 34.0, f.width(), 34.0);
                let list = Rect::from_min_max(f.min, pos2(f.right(), foot.top() - 10.0));
                self.scroll(ui, "keys", list, |k, ui, r| {
                    let p = ui.painter().clone();
                    let w = (r.width() - 20.0) / 2.0;
                    let all: Vec<Action> = Action::ALL.into_iter().filter(|a| k.view.offers(*a)).collect();
                    let rows = all.len().div_ceil(2);
                    for (n, a) in all.into_iter().enumerate() {
                        let l = rect(r.left() + (n / rows) as f32 * (w + 20.0), r.top() + (n % rows) as f32 * 34.0, w, 32.0);
                        let h = k.spot(ui, ("key", n), l);
                        let on = s.binding == Some(a);
                        if on || h.hovered() { p.rect_filled(l, 2, if on { Color32::from_rgba_unmultiplied(232, 169, 58, 40) } else { Color32::from_white_alpha(14) }); }
                        k.fit(&p, l.shrink2(vec2(8.0, 0.0)), L, a.name(), SMALL, if h.hovered() { INK } else { DIM });
                        if on { k.text(&p, l.right_center() - vec2(10.0, 0.0), R, "press a key", SMALL_STRONG, AMBER); } else { let s = v.key(a).label(); let w = k.width(s, TINY).max(8.0) + 11.0; k.keycap(&p, pos2(l.right() - w - 8.0, l.center().y - 9.5), s); }
                        if h.clicked() { k.sound("press"); s.binding = if on { None } else { Some(a) } }
                    }
                    rows as f32 * 34.0
                });
                if self.button(ui, "usual", rect(foot.right() - 170.0, foot.top(), 170.0, 34.0), "Reset keys", if v.keys.is_empty() { Key::Off } else { Key::Usual }) { self.set(|s| s.keys.clear()) }
                self.text(&p, foot.left_center(), L, "Click a line and press its new key.", SMALL, FAINT);
                if let Some(a) = s.binding {
                    let got = ui.input(|i| i.events.iter().find_map(|e| if let egui::Event::Key { key, pressed: true, .. } = e { Some(Press::Key(*key)) } else { None }).or(if i.modifiers.shift { Some(Press::Shift) } else if i.modifiers.alt { Some(Press::Alt) } else if i.modifiers.ctrl { Some(Press::Control) } else { None }));
                    if let Some(g) = got { s.binding = None; if a == Action::Menu || g != Press::Key(egui::Key::Escape) { self.sound("press"); self.set(|s| s.bind(a, g)) } }
                }
            }
        }
    }

    /// Every key on one sheet.
    pub fn help(&mut self, ui: &mut Ui, r: Rect) {
        let p = ui.painter().clone();
        // Two columns of keys, and a wider one of words.
        let w = (r.width() - 48.0) * 0.315;
        let wide = r.width() - 2.0 * (w + 24.0);
        let alone = self.view.alone.is_some();
        let mut groups: [(&str, Vec<(&str, Vec<String>)>); 3] = {
            let k = |a: Action| self.key(a).to_string();
            [
                ("Mouse and keys", vec![
                    ("Walk, strike, talk, take", vec!["mouse0".into()]), ("The skill in the first slot", vec!["mouse1".into()]), ("The other skills", vec![k(Action::Skill(1)), "\u{2013}".into(), k(Action::Skill(7))]),
                    ("Walk", vec![k(Action::Up), k(Action::Left), k(Action::Down), k(Action::Right)]), ("Strike without walking", vec![k(Action::Stand)]), ("Roll out of danger", vec![k(Action::Roll)]), ("Use the nearest thing", vec![k(Action::Use)]),
                    ("Show the names of things", vec![k(Action::Names)]), ("Use the best medicine", vec![k(Action::Drink)]), ("Put in a warm cell", vec![k(Action::Cell)]), ("Zoom", vec!["wheel".into()]),
                ]),
                ("Panels", vec![
                    ("Bag", vec![k(Action::Bag)]), ("Skills", vec![k(Action::Skills)]), ("Character", vec![k(Action::Character)]), ("Journal", vec![k(Action::Journal)]), ("Crafts", vec![k(Action::Trades)]), ("Crew", vec![k(Action::Crew)]), ("Map of the valley", vec![k(Action::Chart)]),
                    ("Map as overlay", vec![k(Action::Overlay)]), ("Say something", vec![k(Action::Talk)]), ("Line of keys on or off", vec![k(Action::Hints)]), ("Close, menu", vec![k(Action::Menu)]),
                ]),
                ("Good to know", vec![]),
            ]
        };
        if alone { groups[1].1.retain(|x| !matches!(x.0, "Crew" | "Say something")) }
        for (n, (title, rows)) in groups.iter().enumerate() {
            let x = r.left() + n as f32 * (w + 24.0);
            self.heading(&p, rect(x, r.top(), if n == 2 { wide } else { w }, 24.0), title);
            for (i, (what, keys)) in rows.iter().enumerate() {
                let l = rect(x, r.top() + 34.0 + i as f32 * 31.0, w, 29.0);
                if i % 2 == 0 { p.rect_filled(l.expand2(vec2(6.0, 0.0)), 1, Color32::from_black_alpha(46)); }
                self.fit(&p, l, L, *what, BODY, DIM);
                let mut x = l.right();
                for k in keys.iter().rev() {
                    let y = l.center().y - 9.5;
                    if let Some(b) = k.strip_prefix("mouse") { self.mouse(&p, pos2(x - 16.0, y), usize::from(b == "1")); x -= 20.0; continue }
                    if k == "\u{2013}" || k == "wheel" { let t = self.text(&p, pos2(x, l.center().y), R, k.clone(), SMALL_STRONG, INK); x = t.left() - 4.0; continue }
                    let kw = self.width(k, TINY).max(8.0) + 11.0;
                    self.keycap(&p, pos2(x - kw, y), k);
                    x -= kw + 3.0;
                }
            }
        }
        let x = r.left() + 2.0 * (w + 24.0);
        let mut y = r.top() + 34.0;
        for s in [
            "Every heavy blow is drawn on the ground before it lands. Step out of the mark, or roll.",
            "Charge runs your skills and your lamp. It comes back slowly, and at once from a cell.",
            if alone { "When you are down, you wake in your home town and leave some of what you carried where you fell." } else { "When you are down, anyone can get you up. After that you wake in your home town and leave some of what you carried where you fell." },
            "At ten past four in the morning, everything stale stands still for eleven seconds.",
            "Things that sell badly here may be short in the next town.",
            "Shift and click splits a pile. Right click does the usual thing. Drag what you like to where it belongs.",
        ] {
            // Nobody hears of it before it has happened to them.
            if s.starts_with("At ten past four") && self.view.eleven.is_none() { continue }
            p.rect_filled(rect(x, y + 5.0, 3.0, 12.0), 0, AMBER); y += self.para(&p, pos2(x + 13.0, y), wide - 14.0, s, BODY, INK) + 10.0;
        }
    }

    pub fn agent(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let p = ui.painter().clone();
        let mut y = r.top();
        y += self.para(&p, pos2(r.left(), y), r.width(), "An AI agent drives the hands of this account, and no one else in it.", BODY, INK) + 12.0;
        let steps = [
            "Give your agent the address, as an MCP server, and the key, as its bearer token.".to_string(),
            format!("Ask it to build a hand and to put it to work. Up to {} can be awake at once.", numbers::AWAKE),
            "Whoever has the key drives your hands. It is shown only when it is made.".to_string(),
        ];
        for s in steps { let h = self.para(&p, pos2(r.left() + 13.0, y), r.width() - 14.0, s, BODY, DIM); p.rect_filled(rect(r.left(), y + 4.0, 3.0, 14.0), 0, AMBER); y += h + 9.0 }
        y += 6.0;
        if let Some(a) = &self.view.agent {
            for (n, (name, v)) in [("Address", &a.address), ("Key", &a.key)].into_iter().enumerate() {
                self.text(&p, pos2(r.left(), y + 17.0), L, name, SMALL, DIM);
                let b = Rect::from_min_max(pos2(r.left() + 68.0, y), pos2(r.right() - 92.0, y + 34.0));
                self.nine(&p, "field", b);
                let secret = n == 1 && !s.sure;
                self.fit(&p, b.shrink2(vec2(12.0, 0.0)), L, if secret { "•".repeat(28) } else { v.clone() }, SMALL_FIGURE, INK);
                if n == 1 { let eye = ui.interact(b, ui.scope_id().with("show"), egui::Sense::click()); self.lively(&eye); if eye.clicked() { s.sure = !s.sure }
                    if eye.hovered() { self.tip(Tip::of(if s.sure { "Click to hide it" } else { "Click to see it" }, "").at(b)) } }
                if self.button(ui, ("copy", n), rect(r.right() - 84.0, y, 84.0, 34.0), "Copy", Key::Usual) { self.wish(Wish::Copy(v.clone())) }
                y += 42.0;
            }
        }
        let has = self.view.agent.is_some();
        let b = rect(r.left(), r.bottom() - 40.0, r.width(), 40.0);
        let (words, ink) = match self.view.refused.as_ref().filter(|w| w.age(self.now) < 8.0) { Some(w) => (w.what.clone(), RED), None => ("A new key ends the old one.".to_string(), AMBER) };
        self.fit(&p, rect(r.left(), b.top() - 28.0, r.width(), 20.0), L, words, SMALL, ink);
        if self.button(ui, "new", b, if has { "Make a new key" } else { "Make a key" }, Key::Main) { self.tell(Up::AgentKey) }
    }

    pub fn menu(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let rows: [(&str, &str); 6] = [("go on", "Back to it"), ("settings", "Settings"), ("help", "Keys"), if self.view.alone.is_some() { ("save file", "Save to a file") } else { ("agent", "Connect an agent") }, ("people", "Other characters"), ("quit", "Leave the game")];
        let mut y = r.top();
        for (id, name) in rows {
            if id == "quit" && !self.view.can_quit { continue }
            if self.button(ui, id, rect(r.left(), y, r.width(), 42.0), name, if id == "go on" { Key::Main } else { Key::Usual }) {
                s.open.retain(|p| *p != Panel::Menu);
                match id { "settings" => self.open(s, Panel::Settings), "help" => self.open(s, Panel::Help), "agent" => self.open(s, Panel::Agent), "save file" => self.wish(Wish::Keep(Keep::Save)), "people" => self.tell(Up::Leave), "quit" => self.wish(Wish::Quit), _ => {} }
            }
            y += 48.0;
        }
        let safe = self.view.map.as_ref().is_some_and(|m| m.id.get().kind == rules::content::MapKind::Hold);
        self.text(ui.painter(), pos2(r.center().x, y + 12.0), C, if safe { "You are safe here." } else { "The world goes on while this is open." }, SMALL, if safe { DIM } else { AMBER });
        if self.link(ui, "credits", pos2(r.center().x, y + 38.0), C, "Credits", SMALL, DIM) { self.wish(Wish::Credits) }
    }
}

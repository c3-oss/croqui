//! What is one's own: bag, character, skills.

use crate::item::{bag, force, place_for, slot_name};
use crate::kit::*;
use crate::look::*;
use crate::state::*;
use crate::{Panel, State};
use egui::{Color32, PointerButton, Rect, Response, Stroke, Ui, Vec2, pos2, vec2};
use rules::Character;
use rules::content::{ItemId, ItemKind, Quality, SkillId, Slot, Stat};
use rules::numbers;
use rules::person::Stack;
use rules::wire::{Place, Up};

/// A question about how many.
#[derive(Clone, Debug)]
pub struct Ask { pub what: Asked, pub at: Place, pub count: u16, pub top: u16, pub near: Rect }
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Asked { Split, Drop, Stash, Fetch, Sell, Pass }

/// Metal or cloth, when it is put on.
fn rustle(i: ItemId) -> &'static str { if matches!(i.get().kind, ItemKind::Weapon | ItemKind::Offhand | ItemKind::Tool | ItemKind::Device) { "equip_metal" } else { "wear" } }

impl Kit<'_> {
    /// Everything a slot of the character answers to: carrying, letting go, and the three clicks.
    pub fn hand(&mut self, ui: &Ui, s: &mut State, me: &Character, a: &Response, at: Place, thing: Option<&Stack>) {
        if let Some(c) = self.dropped(ui, a.rect) {
            if let Carry::Thing { from, count, stack } = c { if from != at { self.sound(if matches!(at, Place::Worn(_)) { rustle(stack.item) } else { "place" }); self.tell(Up::Move { from, to: at, count: count.min(stack.count) }) } }
            return;
        }
        let Some(t) = thing else { return };
        if a.drag_started_by(PointerButton::Primary) { self.sound("lift"); self.mem.carry = Some(Carry::Thing { from: at, count: t.count, stack: t.clone() }); return }
        let shift = ui.input(|i| i.modifiers.shift);
        if a.clicked() && shift && s.chat.typing { s.chat.text.push_str(&format!("[#{}] ", t.item.get().id)); s.chat.focus = true }
        else if a.clicked() && shift && t.count > 1 { let what = match at { Place::Stash(_) => Asked::Fetch, _ if s.shows(Panel::Stash) => Asked::Stash, _ => Asked::Split }; s.ask = Some(Ask { what, at, count: t.count / 2, top: t.count - 1, near: a.rect }) }
        else if a.secondary_clicked() || a.double_clicked() { self.quick(s, me, at, t, a.rect) }
        else if a.clicked() && matches!(at, Place::Bag(_)) && s.shows(Panel::Stalls) && s.stalls.tab == 2 { self.quick(s, me, at, t, a.rect); s.picked = Some(at) }
        else if a.clicked() { self.sound("press"); s.picked = if s.picked == Some(at) { None } else { Some(at) } }
        if a.hovered() && !a.dragged() { let l = self.quick_words(s, me, at, t); self.thing_tip(t, a.rect, &l) }
    }

    /// What the quick click does here, in words.
    fn quick_words(&self, s: &State, me: &Character, at: Place, t: &Stack) -> Vec<(String, Color32)> {
        let i = t.item.get();
        let word = match at {
            Place::Worn(_) => "take it off",
            Place::Stash(_) => "take it out",
            Place::Bag(_) if s.shows(Panel::Shop) && !i.bound => return vec![(format!("Right click: sell for {}", cells(econ::market::shop_pays(t, t.count))), AMBER)],
            Place::Bag(_) if s.shows(Panel::Stash) => "put it away",
            Place::Bag(_) if s.shows(Panel::Stalls) && s.stalls.tab == 2 => return vec![("Click: offer it".into(), FAINT)],
            Place::Bag(_) if s.shows(Panel::Exchange) || s.shows(Panel::Stalls) => "offer it",
            Place::Bag(_) if place_for(me, t.item).is_some() => "wear it",
            Place::Bag(_) if i.effect.is_some() => "use it",
            Place::Bag(_) => return vec![],
        };
        vec![(format!("Right click: {word}"), FAINT)]
    }

    pub fn quick(&mut self, s: &mut State, me: &Character, at: Place, t: &Stack, near: Rect) {
        let i = t.item.get();
        let free = |list: &[Option<Stack>]| list.iter().position(|b| b.as_ref().is_some_and(|b| b.joins(t) && b.count + t.count <= i.stack)).or_else(|| list.iter().position(Option::is_none));
        match at {
            Place::Worn(_) => match free(&me.bag) { Some(n) => { self.sound(rustle(t.item)); self.tell(Up::Move { from: at, to: bag(n), count: 1 }) } None => self.sound("refuse") },
            Place::Stash(_) => match free(&me.bag) { Some(n) => { self.sound("place"); self.tell(Up::Move { from: at, to: bag(n), count: t.count }) } None => self.sound("refuse") },
            Place::Bag(_) if s.shows(Panel::Shop) => if t.count > 5 { s.ask = Some(Ask { what: Asked::Sell, at, count: t.count, top: t.count, near }) } else { self.sound("sell"); self.tell(Up::Sell { at, count: t.count }) },
            Place::Bag(_) if s.shows(Panel::Stash) => match free(&me.stash) { Some(n) => { self.sound("place"); self.tell(Up::Move { from: at, to: Place::Stash(n as u8), count: t.count }) } None => self.sound("refuse") },
            Place::Bag(_) if s.shows(Panel::Exchange) => { self.sound("press"); s.exchange.item = Some(t.item); s.exchange.count = t.count; s.exchange.search.clear(); s.exchange.shelf = 0 }
            Place::Bag(_) if s.shows(Panel::Stalls) => { self.sound("press"); s.stalls.offer(at, t) }
            Place::Bag(_) => if let Some(slot) = place_for(me, t.item) { self.sound(rustle(t.item)); self.tell(Up::Move { from: at, to: Place::Worn(slot), count: 1 }) } else if i.effect.is_some() { self.sound("press"); self.tell(Up::Use { at }) } else { self.sound("refuse") },
        }
        s.picked = None;
    }

    pub fn bag(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let p = ui.painter().clone();
        let mut c = Cut(r);
        let head = c.top(24.0);
        self.heading(&p, head, "Worn");
        c.top(4.0);
        let size = 56.0;
        let step = (r.width() - size) / 7.0;
        let order = [Slot::Weapon, Slot::Offhand, Slot::Head, Slot::Body, Slot::Hands, Slot::Feet, Slot::Pack, Slot::Tool];
        let rows = c.top(size);
        for (i, w) in order.into_iter().enumerate() {
            let at = rect(rows.left() + i as f32 * step, rows.top(), size, size);
            let t = me.worn[w as usize].as_ref();
            let a = self.slot(ui, ("worn", i), at, t, slot_name(w));
            self.lit(&p, me, w, at);
            self.hand(ui, s, me, &a, Place::Worn(w), t);
        }
        c.top(6.0);
        let row = c.top(size);
        for (i, w) in [Slot::DeviceA, Slot::DeviceB].into_iter().enumerate() {
            let at = rect(row.left() + i as f32 * step, row.top(), size, size);
            let t = me.worn[w as usize].as_ref();
            let a = self.slot(ui, ("device", i), at, t, slot_name(w));
            self.lit(&p, me, w, at);
            self.hand(ui, s, me, &a, Place::Worn(w), t);
        }
        // What the clicked thing can do, for a hand that only has a mouse.
        let side = Rect::from_min_max(pos2(row.left() + 2.0 * step + 6.0, row.top()), row.max);
        self.nine(&p, "inset", side);
        let picked = s.picked.and_then(|at| econ::bag::look(me, at).map(|t| (at, t.clone())));
        match picked {
            Some((at, t)) => {
                let i = t.item.get();
                self.fit(&p, rect(side.left() + 12.0, side.top() + 5.0, side.width() - 24.0, 20.0), L, t.name(), SMALL_STRONG, quality(t.quality));
                let (wear, usable) = (place_for(me, t.item).is_some(), i.effect.is_some());
                let first = match at { Place::Worn(_) => "Take off", _ if s.shows(Panel::Shop) => "Sell", _ if s.shows(Panel::Stash) => "Put away", _ if wear => "Wear", _ => "Use" };
                let on = matches!(at, Place::Worn(_)) || wear || usable || s.shows(Panel::Shop) || s.shows(Panel::Stash);
                let w = (side.width() - 24.0 - 12.0) / 3.0;
                let b = |n: usize| rect(side.left() + 12.0 + n as f32 * (w + 6.0), side.bottom() - 32.0, w, 27.0);
                if self.button(ui, "first", b(0), first, if on { Key::Main } else { Key::Off }) { self.quick(s, me, at, &t, b(0)) }
                if self.button(ui, "split", b(1), "Split", if t.count > 1 { Key::Usual } else { Key::Off }) { s.ask = Some(Ask { what: Asked::Split, at, count: t.count / 2, top: t.count - 1, near: b(1) }) }
                if self.button(ui, "drop", b(2), "Drop", if i.bound || i.kind == ItemKind::Key { Key::Off } else { Key::Usual }) { s.ask = Some(Ask { what: Asked::Drop, at, count: t.count, top: t.count, near: b(2) }) }
            }
            None => { self.para(&p, side.min + vec2(14.0, 9.0), side.width() - 28.0, "Click a thing to see what it can do. Drag it to move it, or out of the bag to drop it.", SMALL, FAINT); }
        }
        c.top(8.0);
        let head = c.top(24.0);
        self.heading(&p, head, "Carried");
        c.top(4.0);
        let grid = c.top(5.0 * size + 4.0 * 3.0);
        for i in 0..numbers::BAG {
            let at = rect(grid.left() + (i % 8) as f32 * step, grid.top() + (i / 8) as f32 * (size + 3.0), size, size);
            let t = me.bag.get(i).and_then(Option::as_ref);
            let a = self.slot(ui, ("bag", i), at, t, "");
            if s.picked == Some(bag(i)) { p.rect_stroke(at.shrink(2.0), 3, Stroke::new(2.0, AMBER), egui::StrokeKind::Inside); }
            self.hand(ui, s, me, &a, bag(i), t);
        }
        c.top(10.0);
        let foot = c.top(32.0);
        let sheet = numbers::sheet(me);
        let (load, most) = (me.weight(), sheet.get(Stat::Carry));
        let wide = 200.0;
        let line = rect(foot.left(), foot.top(), wide, 18.0);
        let color = if load > most { RED } else if load > most * 0.85 { AMBER } else { DIM };
        self.text(&p, line.left_center(), L, "Weight", SMALL, DIM);
        self.text(&p, line.right_center(), R, format!("{} of {} kg", short(load), short(most)), SMALL_FIGURE, if load > most * 0.85 { color } else { INK });
        self.gauge(&p, rect(foot.left(), foot.top() + 22.0, wide, 6.0), load / most, color);
        let over = ui.interact(rect(foot.left(), foot.top(), wide, 30.0), ui.scope_id().with("weight"), egui::Sense::hover());
        if over.hovered() { self.tip(Tip::of("Weight", if load > most { "You carry too much, and walk slower for it." } else { "Above the limit you walk slower. Might and a better pack raise it." }).at(over.rect)) }
        let word = self.text(&p, pos2(foot.right() - 104.0, foot.center().y), R, if me.cells == 1 { "cell" } else { "cells" }, SMALL, AMBER);
        self.cells(&p, pos2(word.left() - 5.0, foot.center().y), me.cells);
        if self.button(ui, "sort", rect(foot.right() - 92.0, foot.top(), 92.0, 32.0), "Sort", Key::Usual) { self.sound("place"); self.tell(Up::Sort) }
    }

    /// Shows where the carried thing may be worn.
    fn lit(&mut self, p: &egui::Painter, me: &Character, slot: Slot, r: Rect) {
        if let Some(Carry::Thing { stack, .. }) = &self.mem.carry { if rules::numbers::slot_of(stack.item.get().kind).is_some() {
            if econ::bag::may_wear(me, stack, slot).is_ok() { p.rect_stroke(r.shrink(2.0), 3, Stroke::new(2.0, GREEN), egui::StrokeKind::Inside); }
        } }
    }

    /// Money, right-aligned to a point.
    pub fn cells(&mut self, p: &egui::Painter, right: egui::Pos2, n: u32) -> Rect {
        let t = self.text(p, right, R, thousands(n), FIGURE, AMBER);
        let i = Rect::from_center_size(pos2(t.left() - 13.0, right.y), Vec2::splat(18.0));
        if !self.art.part(p, "glyph_cell", i, AMBER) {
            let body = Rect::from_center_size(i.center(), vec2(8.0, 15.0));
            p.rect_filled(body, 2, AMBER);
            p.rect_filled(Rect::from_center_size(i.center() - vec2(0.0, 8.5), vec2(4.0, 3.0)), 0, AMBER);
            p.rect_filled(body.shrink2(vec2(2.0, 4.5)), 0, Color32::from_rgb(92, 58, 12));
        }
        t.union(i)
    }

    /// The small question of how many.
    pub fn ask(&mut self, s: &mut State) {
        let Some(mut q) = s.ask.take() else { return };
        let Some(me) = self.view.me.as_deref() else { return };
        let Some(t) = econ::bag::look(me, q.at).cloned() else { return };
        let size = vec2(250.0, 132.0);
        let at = pos2((q.near.center().x - size.x / 2.0).clamp(8.0, self.room.right() - size.x - 8.0), (q.near.bottom() + 8.0).min(self.room.bottom() - size.y - 8.0));
        let r = Rect::from_min_size(at, size);
        let mut done = false;
        let p = self.above("nothing");
        self.shade(&p.with_layer_id(egui::LayerId::new(egui::Order::Foreground, egui::Id::unique("ask"))), r);
        self.surface("ask", egui::Order::Foreground, r, |k, ui| {
            let p = ui.painter().clone();
            k.nine(&p, "panel_dark", r);
            let i = r.shrink(16.0);
            let word = match q.what { Asked::Split => "Split", Asked::Drop => "Drop", Asked::Stash => "Put away", Asked::Fetch => "Take out", Asked::Sell => "Sell", Asked::Pass => "Hand over" };
            k.fit(&p, rect(i.left(), i.top(), i.width(), 22.0), L, format!("{word}: {}", t.name()), STRONG, INK);
            k.count(ui, "n", rect(i.left(), i.top() + 28.0, i.width() - 62.0, 30.0), &mut q.count, q.top);
            if k.button(ui, "all", rect(i.right() - 56.0, i.top() + 28.0, 56.0, 30.0), "All", Key::Usual) { q.count = q.top }
            let half = (i.width() - 8.0) / 2.0;
            let label = if q.what == Asked::Sell { format!("Sell for {}", econ::market::shop_pays(&t, q.count)) } else { word.into() };
            let yes = k.button(ui, "yes", rect(i.left(), i.bottom() - 34.0, half, 34.0), &label, Key::Main) || ui.input(|i| i.key_pressed(egui::Key::Enter));
            if yes {
                let to = |list: &[Option<Stack>]| list.iter().position(Option::is_none);
                match q.what {
                    Asked::Split => match to(&me.bag) { Some(n) => { k.sound("split"); k.tell(Up::Move { from: q.at, to: bag(n), count: q.count }) } None => k.sound("refuse") },
                    Asked::Drop => { k.sound("place"); k.tell(Up::Drop { at: q.at, count: q.count }) }
                    Asked::Sell => { k.sound("sell"); k.tell(Up::Sell { at: q.at, count: q.count }) }
                    Asked::Stash => if let Some(n) = to(&me.stash) { k.sound("place"); k.tell(Up::Move { from: q.at, to: Place::Stash(n as u8), count: q.count }) },
                    Asked::Pass => if let Some(to) = s.heir.clone() { k.sound("place"); k.tell(Up::Pass { to, at: q.at, count: q.count }); s.picked = None },
                    Asked::Fetch => if let Some(n) = to(&me.bag) { k.sound("place"); k.tell(Up::Move { from: q.at, to: bag(n), count: q.count }) },
                }
                done = true;
            }
            if k.button(ui, "no", rect(i.left() + half + 8.0, i.bottom() - 34.0, half, 34.0), "Leave it", Key::Usual) { done = true }
        });
        if !done { s.ask = Some(q) }
    }

    pub fn character(&mut self, ui: &mut Ui, r: Rect) {
        // A low window gets closer lines first, and scrolls only when that is not enough.
        let tight = ((646.0 - r.height()) / 78.0).clamp(0.0, 1.0);
        self.scroll(ui, "sheet", r, |k, ui, r| { k.sheet(ui, r, tight); 646.0 - tight * 78.0 })
    }

    fn sheet(&mut self, ui: &mut Ui, r: Rect, tight: f32) {
        let Some(me) = self.view.me.as_deref() else { return };
        let p = ui.painter().clone();
        let class = me.class.get();
        let sheet = numbers::sheet(me);
        let mut c = Cut(r);
        let mut top = Cut(c.top(236.0 - tight * 60.0));
        let side = top.left(214.0);
        self.nine(&p, "inset", side);
        self.standing(&p, me.class, me.body, side.shrink2(vec2(12.0, 10.0)), 1.0);
        top.left_gap(16.0);
        let mut t = Cut(top.0);
        let line = t.top(30.0);
        self.fit(&p, line, L, me.name.clone(), Type(Face::Label, 26.0), INK);
        let line = t.top(22.0);
        self.fit(&p, line, L, format!("{}, level {}", class.name, me.level), STRONG, mix(hex(&class.accent), INK, 0.35));
        t.top(6.0);
        let line = t.top(18.0);
        let need = numbers::need(me.level);
        self.text(&p, line.left_center(), L, "To the next level", SMALL, DIM);
        self.text(&p, line.right_center(), R, if me.level >= numbers::TOP { "highest level".into() } else { format!("{} of {}", thousands(me.xp), thousands(need)) }, SMALL_FIGURE, INK);
        let bar = t.top(14.0);
        self.gauge(&p, rect(bar.left(), bar.top() + 4.0, bar.width(), 6.0), if me.level >= numbers::TOP { 1.0 } else { me.xp as f32 / need as f32 }, AMBER);
        t.top(8.0);
        for (a, b) in [("Home", me.home.get().name.clone()), ("Played for", if me.played < 3600 { format!("{} min", me.played / 60) } else { format!("{} h {} min", me.played / 3600, me.played / 60 % 60) }), ("Times down", me.deaths.to_string()), ("Cells", thousands(me.cells))] {
            let line = t.top(22.0 - tight * 3.0);
            self.text(&p, line.left_center(), L, a, SMALL, DIM);
            self.text(&p, line.right_center(), R, b, SMALL_STRONG, INK);
        }
        c.top(12.0);
        let head = c.top(24.0);
        self.heading(&p, head, if me.points > 0 { "Attributes, points to spend" } else { "Attributes" });
        if me.points > 0 { let b = rect(head.right() - 40.0, head.top(), 40.0, 24.0); p.rect_filled(b, 3, AMBER); self.text(&p, b.center(), C, me.points.to_string(), FIGURE, DARK); }
        c.top(4.0);
        let grid = c.top(76.0);
        for i in 0..4 {
            let w = (grid.width() - 24.0) / 4.0;
            let b = rect(grid.left() + i as f32 * (w + 8.0), grid.top(), w, 76.0);
            self.nine(&p, "inset", b);
            let stat = [Stat::Might, Stat::Reflex, Stat::Grit, Stat::Wit][i];
            self.text(&p, b.center_top() + vec2(0.0, 9.0), CT, ATTRIBUTES[i].0, LABEL, DIM);
            let total = sheet.get(stat).round();
            let gear = total - f32::from(me.attributes[i]);
            self.text(&p, pos2(if me.points > 0 { b.left() + w * 0.36 } else { b.center().x }, b.bottom() - 25.0), C, format!("{total}"), Type(Face::Figures, 28.0), if gear > 0.0 { TEAL } else { INK });
            let a = ui.interact(b, ui.scope_id().with(("attribute", i)), egui::Sense::hover());
            if me.points > 0 && self.knob(ui, ("raise", i), pos2(b.right() - 24.0, b.bottom() - 25.0), 28.0, "arrow_up", true) { self.sound("learn"); self.tell(Up::Raise { attribute: i as u8 }) }
            if a.contains_pointer() { let mut t = Tip::of(ATTRIBUTES[i].0, ATTRIBUTES[i].1).at(b); if gear > 0.0 { t = t.pair("Your own", me.attributes[i].to_string(), INK).pair("From gear and skills", format!("+{gear}"), TEAL) } self.tip(t) }
        }
        c.top(12.0);
        let columns = c.0;
        let half = (columns.width() - 24.0) / 2.0;
        use Stat::*;
        let stops = numbers::stopped(sheet.get(Armor), me.level);
        let plain = |st: Stat| (stat(st).0.to_string(), amount(st, sheet.get(st), true));
        let fight = vec![
            ("Weapon".into(), format!("{}\u{2013}{}", sheet.damage[0].round(), sheet.damage[1].round())), ("Damage a second".into(), short(force(&sheet))), ("Blows a second".into(), short(sheet.speed * (1.0 + sheet.get(AttackSpeed)))),
            plain(CritChance), plain(CritDamage), ("Reach".into(), format!("{} m", short(sheet.reach))), plain(Cooldown), plain(Healing), plain(LifeOnHit),
        ];
        let stand = vec![
            ("Life".into(), format!("{}", sheet.get(Life).round())), plain(LifeRegen), ("Charge".into(), format!("{}", sheet.get(Charge).round())), plain(ChargeRegen),
            ("Armor".into(), format!("{}, stops {}%", sheet.get(Armor).round(), (stops * 100.0).round())), ("Walking".into(), format!("{} m/s", short(numbers::pace(&sheet, me.weight())))), plain(Light), plain(Find), plain(Yield),
        ];
        let step = 21.0 - tight * 2.0;
        for (n, (title, rows)) in [("Fighting", fight), ("Body", stand)].into_iter().enumerate() {
            let x = columns.left() + n as f32 * (half + 24.0);
            self.heading(&p, rect(x, columns.top(), half, 24.0), title);
            for (i, (a, b)) in rows.into_iter().enumerate() { self.pair(&p, rect(x, columns.top() + 28.0 + i as f32 * step, half, step), &a, &b, INK, i) }
        }
        let y = columns.top() + 28.0 + 9.0 * step + 10.0;
        self.heading(&p, rect(columns.left(), y, columns.width(), 24.0), "Resistances");
        let w = columns.width() / 4.0;
        for (i, k) in [rules::content::DamageKind::Fire, rules::content::DamageKind::Shock, rules::content::DamageKind::Toxin, rules::content::DamageKind::Cold].into_iter().enumerate() {
            let x = columns.left() + i as f32 * w;
            let v = sheet.resist(k);
            self.text(&p, pos2(x, y + 38.0), L, sentence(harm_name(k)), SMALL, mix(harm(k), DIM, 0.3));
            self.text(&p, pos2(x + w - 20.0, y + 38.0), R, format!("{}%", (v * 100.0).round()), SMALL_FIGURE, INK);
            self.gauge(&p, rect(x, y + 50.0, w - 20.0, 5.0), v / 0.75, harm(k));
        }
    }
    /// A name and a number on one line of a table.
    pub fn pair(&self, p: &egui::Painter, r: Rect, a: &str, b: &str, c: Color32, n: usize) {
        if n % 2 == 0 { p.rect_filled(r.expand2(vec2(5.0, 0.0)), 1, Color32::from_black_alpha(46)); }
        self.text(p, r.left_center(), L, a, SMALL, DIM);
        self.text(p, r.right_center(), R, b, SMALL_FIGURE, c);
    }

    /// Head and chest of a class, cut by the frame. Says whether there is a picture, which may still be on its way.
    pub fn bust(&mut self, p: &egui::Painter, class: rules::content::ClassId, r: Rect, light: f32) -> bool {
        let Some(sheet) = class.get().sheets.first() else { return false };
        let body = r.height() * 1.9;
        let Some(aside) = self.art.tall(sheet).map(|f| (f.mid - f.head) * body / crate::art::Tall::BODY) else { return self.art.tall_comes(sheet) };
        self.tall(p, sheet, pos2(r.center().x + aside, r.top() + r.height() * 0.14 + body), body, r, light)
    }
    /// The large picture with its feet at a place. `body` is the height from sole to crown.
    fn tall(&mut self, p: &egui::Painter, sheet: &str, foot: egui::Pos2, body: f32, clip: Rect, light: f32) -> bool {
        let sharp = body * self.ctx.pixels_per_point();
        let Some(f) = self.art.tall(sheet) else { return false };
        let k = body / crate::art::Tall::BODY;
        let at = Rect::from_min_size(foot - vec2(f.mid, f.size.y) * k, f.size * k);
        p.with_clip_rect(clip.intersect(p.clip_rect())).image(f.step(sharp), at, Rect::from_min_max(pos2(0.0, 0.0), pos2(1.0, 1.0)), Color32::from_gray((255.0 * light) as u8));
        true
    }

    /// Where the middle of the feet goes and how high the body is, so that the large picture fits. Of a person only the body is measured in height: hammers and antennas may stand out. A hand fits whole.
    /// `most` keeps people in a row equally tall.
    pub fn stance(&mut self, class: rules::content::ClassId, body: u8, r: Rect, most: f32) -> (egui::Pos2, f32) {
        let foot = pos2(r.center().x, r.bottom() - r.height() * 0.07);
        let Some(f) = class.get().sheets.get(usize::from(body)).or_else(|| class.get().sheets.first()).and_then(|s| self.art.tall(s)) else { return (foot, (r.height() * 0.84).min(most)) };
        let k = if class.get().hand { (r.height() * 0.96 / f.size.y).min(r.width() / f.size.x) } else { (r.height() * 0.84 / crate::art::Tall::BODY).min(r.width() * 1.12 / f.size.x) };
        let k = k.min(most / crate::art::Tall::BODY);
        let (left, wide) = (foot.x - f.mid * k, f.size.x * k);
        let edge = r.expand2(vec2(r.width() * 0.06, 0.0));
        let x = if wide >= edge.width() { edge.center().x - wide / 2.0 } else { left.clamp(edge.left(), edge.right() - wide) };
        (pos2(foot.x + x - left, r.bottom() - r.height() * if class.get().hand { 0.02 } else { 0.035 }), k * crate::art::Tall::BODY)
    }

    /// Someone of a class standing on the ground, as large as the room allows.
    pub fn standing(&mut self, p: &egui::Painter, class: rules::content::ClassId, body: u8, r: Rect, light: f32) { self.stand(p, class, body, r, f32::INFINITY, light) }
    pub fn stand(&mut self, p: &egui::Painter, class: rules::content::ClassId, body: u8, r: Rect, most: f32, light: f32) {
        let k = class.get();
        let sheet = k.sheets.get(usize::from(body)).or_else(|| k.sheets.first()).cloned().unwrap_or_default();
        let (foot, high) = self.stance(class, body, r, most);
        self.patch(p, foot - vec2(0.0, high * 0.04), vec2(high * 0.28, high * 0.08), Color32::from_black_alpha(200));
        if self.tall(p, &sheet, foot, high, Rect::EVERYTHING, light) { return }
        let now = self.now;
        if !self.art.tall_comes(&sheet) && let Some(f) = self.art.figure(&sheet) {
            let n = f.frames.len();
            let (t, size, at) = &f.frames[(now * f64::from(f.fps)) as usize % n];
            // The sheet is drawn for the world: larger than this it only gets soft.
            let scale = (r.height() * 0.9 / at.y.max(1.0)).min(1.7);
            let v = (255.0 * light) as u8;
            p.image(t.id(), Rect::from_min_size(foot - *at * scale, *size * scale), Rect::from_min_max(pos2(0.0, 0.0), pos2(1.0, 1.0)), Color32::from_rgb(v, v, v));
            return;
        }
        // A shape in the dark until the picture comes.
        let (h, c) = (high, mix(hex(&k.accent), DARK, 0.72 + 0.2 * (1.0 - light)));
        let at = |x: f32, y: f32| foot + vec2(x * h, -y * h);
        p.add(egui::Shape::convex_polygon(vec![at(-0.12, 0.8), at(0.12, 0.8), at(0.15, 0.42), at(0.09, 0.0), at(-0.09, 0.0), at(-0.15, 0.42)], c, Stroke::NONE));
        p.circle_filled(at(0.0, 0.9), h * 0.075, c);
    }

    // The tree of skills.

    pub fn skills(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let class = me.class.get();
        let p = ui.painter().clone();
        let mut c = Cut(r);
        let head = c.top(28.0);
        self.fit(&p, head, L, class.name.clone(), HEAD, mix(hex(&class.accent), INK, 0.35));
        let points = me.skill_points;
        let w = self.text(&p, head.right_center(), R, if points == 1 { "point to spend".to_string() } else { "points to spend".into() }, SMALL, DIM);
        let b = Rect::from_center_size(pos2(w.left() - 24.0, head.center().y), vec2(32.0, 24.0));
        p.rect_filled(b, 3, if points > 0 { AMBER } else { Color32::from_gray(44) });
        self.text(&p, b.center(), C, points.to_string(), FIGURE, if points > 0 { DARK } else { DIM });
        c.top(8.0);
        let tree = c.top(r.height() - 36.0 - 78.0);
        self.nine(&p, "inset", tree);
        // In a low window the tree scrolls, and the bar below it stays.
        self.scroll(ui, "tree", tree.shrink2(vec2(14.0, 12.0)), |k, ui, r| { let r = Rect::from_min_size(r.min, vec2(r.width(), r.height().max(5.0 * 74.0))); k.tree(ui, me, r); r.height() });
        c.top(10.0);
        let foot = c.0;
        self.text(&p, foot.left_top() + vec2(0.0, 8.0), LT, "The bar", LABEL, DIM);
        self.para(&p, foot.left_top() + vec2(0.0, 28.0), 130.0, if me.skills.is_empty() { "Click a framed skill to learn it." } else { "Drag a skill to a place." }, SMALL, if me.skills.is_empty() { AMBER } else { FAINT });
        let x0 = foot.left() + 136.0;
        let step = ((foot.width() - 136.0) / 8.0).min(58.0);
        for i in 0..numbers::BAR { let at = rect(x0 + i as f32 * step, foot.top() + 2.0, step - 5.0, step - 5.0); self.bar_place(ui, s, ("tree", i), i, at) }
    }

    fn tree(&mut self, ui: &mut Ui, me: &Character, field: Rect) {
        let class = me.class.get();
        let accent = hex(&class.accent);
        let p = ui.painter().clone();
        let (cw, ch) = (field.width() / 3.0, field.height() / 5.0);
        let size = (ch - 26.0).min(66.0);
        let spot = |place: [u8; 2]| Rect::from_center_size(pos2(field.left() + (f32::from(place[0]) + 0.5) * cw, field.top() + f32::from(place[1]) * ch + size / 2.0 + 2.0), Vec2::splat(size));
        let mine: Vec<SkillId> = SkillId::all().filter(|k| k.get().class == Some(me.class)).collect();
        for &k in &mine {
            let Some(n) = k.get().needs else { continue };
            let (a, b) = (spot(n.get().place), spot(k.get().place));
            let open = me.rank(n) > 0 || n == class.strike;
            let (x0, x1, mid) = (a.center().x, b.center().x, (a.bottom() + 20.0 + b.top()) / 2.0);
            let line = [pos2(x0, a.center().y), pos2(x0, mid), pos2(x1, mid), pos2(x1, b.center().y)];
            p.add(egui::Shape::line(line.to_vec(), Stroke::new(5.0, DARK)));
            p.add(egui::Shape::line(line.to_vec(), Stroke::new(2.0, if open { accent } else { Color32::from_gray(70) })));
        }
        for &k in &mine {
            let sk = k.get();
            let at = spot(sk.place);
            let strike = k == class.strike;
            let rank = if strike { 1 } else { me.rank(k) };
            let may = econ::grow::may_learn(me, k);
            let passive = sk.acts.is_empty();
            self.name(ui, &("skill", &sk.id), at);
            let a = ui.interact(at, ui.scope_id().with(("skill", k.0)), egui::Sense::click_and_drag());
            self.lively(&a);
            let known = rank > 0;
            if passive {
                let round = Rect::from_center_size(at.center(), at.size() - Vec2::splat(4.0));
                self.nine(&p, "slot_skill", at);
                self.skill_icon(&p, k, round.shrink(7.0), if known { Color32::WHITE } else { Color32::from_gray(165) });
            } else {
                self.nine(&p, if a.hovered() { "slot_hover" } else { "slot_skill" }, at);
                self.skill_icon(&p, k, at.shrink(6.0), if known { Color32::WHITE } else if may.is_ok() { Color32::from_gray(205) } else { Color32::from_gray(150) });
            }
            if may.is_ok() { let glow = 0.55 + 0.45 * (self.now as f32 * 3.0).sin().abs() * f32::from(u8::from(!self.view.settings.steady)); p.rect_stroke(at, 4, Stroke::new(2.0, fade(AMBER, glow)), egui::StrokeKind::Outside); }
            // Marks for the ranks.
            if !strike { for n in 0..sk.ranks {
                let m = rect(at.right() + 6.0, at.bottom() - 9.0 - f32::from(n) * ((size - 4.0) / f32::from(sk.ranks.max(5))), 10.0, (size - 4.0) / f32::from(sk.ranks.max(5)) - 3.0);
                p.rect_filled(m, 1, if n < rank { accent } else { Color32::from_rgb(9, 11, 10) });
                p.rect_stroke(m, 1, Stroke::new(1.0, Color32::from_white_alpha(34)), egui::StrokeKind::Outside);
            } }
            let name = Rect::from_center_size(pos2(at.center().x, at.bottom() + 11.0), vec2(cw - 6.0, 18.0));
            self.fit(&p, name, C, sk.name.clone(), SMALL_STRONG, if known { INK } else if may.is_ok() { DIM } else { FAINT });
            if me.level < sk.level { self.text(&p, pos2(at.left() - 6.0, at.top() + 8.0), R, sk.level.to_string(), SMALL_FIGURE, RED); }
            if passive { self.text(&p, pos2(at.left() - 6.0, at.bottom() - 8.0), R, "passive", TINY, FAINT); }
            if a.clicked() { match &may { Ok(()) => { self.sound("learn"); self.tell(Up::Learn { skill: k }) } Err(_) => self.sound("refuse") } }
            if a.drag_started() && known && !passive { self.sound("lift"); self.mem.carry = Some(Carry::Skill { skill: k, from: None }) }
            if a.hovered() {
                let why = match &may { Ok(()) => Some(if known { "Click to learn it better." } else { "Click to learn." }.to_string()), Err(e) if !known => Some(e.clone()), Err(_) if known && !passive => Some("Drag it to the bar.".into()), Err(_) => None };
                self.skill_tip(k, at, why);
            }
        }
    }

    /// A place of the bar: takes skills that are let go over it.
    pub fn bar_place(&mut self, ui: &Ui, s: &mut State, salt: (&str, usize), i: usize, at: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let p = ui.painter().clone();
        let skill = me.bar.get(i).copied().flatten();
        self.name(ui, &salt, at);
        let a = ui.interact(at, ui.scope_id().with(salt), egui::Sense::click_and_drag());
        if let Some(c) = self.dropped(ui, at) {
            if let Carry::Skill { skill, .. } = c { self.sound("place"); self.tell(Up::Bar { at: i as u8, skill: Some(skill) }) }
            return;
        }
        self.lively(&a);
        let hot = a.hovered() || self.over_with(ui, at);
        self.nine(&p, if hot { "slot_hover" } else { "slot_skill" }, at);
        let label = if i == 0 { None } else { Some(self.key(Action::Skill(i as u8))) };
        if let Some(k) = skill {
            let sk = k.get();
            let rest = self.view.rest(k, self.now);
            let rank = me.rank(k).max(1);
            let cost = sk.cost[0] + sk.cost[1] * f32::from(rank - 1);
            let short_of = self.view.now.charge < cost;
            self.skill_icon(&p, k, at.shrink(5.0), if a.dragged() { Color32::from_white_alpha(70) } else if short_of { Color32::from_rgb(90, 110, 125) } else { Color32::WHITE });
            if rest > 0.05 { self.sweep(&p, at.shrink(5.0), (rest / sk.rest.max(rest)).min(1.0)); self.over_world(&p, at.center(), C, waits(rest), Type(Face::Figures, at.height() * 0.4), INK); }
            for n in 0..rank.min(5) { p.rect_filled(rect(at.right() - 11.0, at.bottom() - 12.0 - f32::from(n) * 5.0, 5.0, 3.0), 0, hex(&me.class.get().accent)); }
            if cost > 0.0 { self.over_world(&p, pos2(at.left() + 7.0, at.bottom() - 5.0), egui::Align2::LEFT_BOTTOM, short(cost.round()), TINY, if short_of { RED } else { TEAL }); }
            // A finger that slides off in a fight takes no skill along.
            let sorts = !self.mem.touch || s.shows(Panel::Skills);
            let struck = if sorts { a.clicked() } else { self.struck(&a) };
            if a.drag_started() && sorts { self.sound("lift"); self.mem.carry = Some(Carry::Skill { skill: k, from: Some(i as u8) }) }
            else if struck && salt.0 != "tree" { if i == 0 && !self.mem.touch { self.toggle(s, Panel::Skills) } else { self.wish(Wish::Press(Action::Skill(i as u8))) } }
            if a.hovered() && !a.dragged() { self.skill_tip(k, at, Some(if i == 0 { "On the right button.".into() } else { format!("On key {}. Drag it away to take it off.", label.unwrap_or("")) })) }
        } else {
            if a.clicked() && salt.0 != "tree" { self.toggle(s, Panel::Skills) }
            if a.hovered() && self.view.over.is_none() { self.tip(Tip::of("Empty place", format!("Drag a skill here from the skills ({}).", self.key(Action::Skills))).at(at)) }
        }
        match label { Some(l) => { self.keycap(&p, at.left_top() + vec2(-3.0, -5.0), l); } None => { self.mouse(&p, at.left_top() + vec2(6.0, 4.0), 1); } }
    }

    /// The part of a skill that still rests, as a dark clock hand over it.
    fn sweep(&self, p: &egui::Painter, r: Rect, share: f32) {
        let p = p.with_clip_rect(r.intersect(p.clip_rect()));
        let (n, far) = (40, r.width());
        let start = -std::f32::consts::FRAC_PI_2 + (1.0 - share) * std::f32::consts::TAU;
        let mut m = egui::Mesh::default();
        m.colored_vertex(r.center(), Color32::from_black_alpha(178));
        for i in 0..=n { let a = start + share * std::f32::consts::TAU * i as f32 / n as f32; m.colored_vertex(r.center() + vec2(a.cos(), a.sin()) * far, Color32::from_black_alpha(178)) }
        for i in 1..=n as u32 { m.add_triangle(0, i, i + 1) }
        p.add(egui::Shape::mesh(m));
        let edge = r.center() + vec2(start.cos(), start.sin()) * far;
        p.line_segment([r.center(), edge], Stroke::new(1.5, fade(INK, 0.5)));
    }

    /// A key top with its letter. The point is its upper left corner. Fingers have no keys, so for them there is none.
    pub fn keycap(&mut self, p: &egui::Painter, at: egui::Pos2, s: &str) -> Rect {
        if self.mem.touch { return rect(at.x, at.y, 0.0, 19.0) }
        let w = self.width(s, TINY).max(8.0) + 11.0;
        let r = rect(at.x, at.y, w, 19.0);
        self.nine(p, "keycap", r);
        self.text(p, r.center() - vec2(0.0, 0.5), C, s, TINY, INK);
        r
    }
    /// A mouse with one button lit: 0 left, 1 right.
    pub fn mouse(&mut self, p: &egui::Painter, at: egui::Pos2, button: usize) -> Rect {
        let r = rect(at.x, at.y, 14.0, 19.0);
        if self.mem.touch { return r }
        if self.art.part(p, ["glyph_mouse_left", "glyph_mouse_right"][button.min(1)], Rect::from_center_size(r.center(), Vec2::splat(22.0)), INK) { return r }
        p.rect_filled(r, 6, Color32::from_rgb(30, 34, 32));
        let half = rect(if button == 0 { r.left() + 1.5 } else { r.center().x + 0.5 }, r.top() + 1.5, 5.5, 7.0);
        p.rect_filled(half, egui::CornerRadius { nw: if button == 0 { 5 } else { 0 }, ne: if button == 1 { 5 } else { 0 }, sw: 0, se: 0 }, AMBER);
        p.rect_stroke(r, 6, Stroke::new(1.2, INK), egui::StrokeKind::Inside);
        p.line_segment([pos2(r.left() + 1.0, r.top() + 9.0), pos2(r.right() - 1.0, r.top() + 9.0)], Stroke::new(1.0, INK));
        r
    }
}

impl Cut { pub fn left_gap(&mut self, w: f32) { self.0.min.x += w } }
pub fn sentence(s: &str) -> String { let mut c = s.chars(); c.next().map_or(String::new(), |f| f.to_uppercase().collect::<String>() + c.as_str()) }
/// Whether a thing is worth a question before it is thrown away.
pub fn precious(t: &Stack) -> bool { t.quality >= Quality::Fine }

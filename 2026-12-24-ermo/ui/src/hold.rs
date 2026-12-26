//! What people of a hold do for one: talk, shops, the exchange, stalls, lockers, stations and the Intake.

use crate::item::{bag, does, serves};
use crate::kit::*;
use crate::look::*;
use crate::person::{Ask, Asked};
use crate::state::*;
use crate::{Panel, State};
use egui::{Align2, Color32, Rect, Sense, Stroke, Ui, Vec2, pos2, vec2};
use rules::Character;
use econ::tale::Mark;
use rules::content::{Deed, Desk, Goal, Good, ItemId, ItemKind, NpcId, Quality, QuestId, RecipeId, TradeId, When, content};
use rules::numbers::{self, FEE};
use rules::person::Stack;
use rules::wire::{Intro, Offer, Place, Rate, Stalls as Market, Up};

const SAID: Type = Type(Face::Text, 20.0);
static GO_ON: std::sync::LazyLock<[String; 1]> = std::sync::LazyLock::new(|| ["Go on.".to_string()]);

#[derive(Default)]
pub struct Trading { pub search: String, pub item: Option<ItemId>, pub count: u16, pub shelf: usize, pub order: usize, pub down: bool }

#[derive(Default)]
pub struct Stalls { /** When one's own stall was last asked for. */ pub mine: f64, pub tab: usize, pub search: String, pub asked: Option<Option<ItemId>>, pub place: Option<Place>, pub item: Option<ItemId>, pub count: u16, pub price: String, pub buying: Option<(u64, u16)>, pub looked: bool }
impl Stalls {
    pub fn offer(&mut self, at: Place, t: &Stack) { (self.tab, self.place, self.item, self.count) = (2, Some(at), None, t.count); self.price = (econ::make::value(t).ceil().max(1.0) as u32).to_string() }
}

#[derive(Default)]
pub struct Bench { pub trade: Option<TradeId>, pub recipe: Option<RecipeId>, /** The recipes one came from, by their parts. */ pub back: Vec<RecipeId>, pub count: u16, pub can: bool, pub search: String }

/// What the stalls pay for an offer that sells as a whole. They round their share down.
fn paid(cells: u32) -> u32 { cells - (u64::from(cells) * (FEE * 1000.0).round() as u64 / 1000) as u32 }

/// Cells for some units along the curve of an exchange, and the price of the last one.
pub fn quote(rate: &Rate, good: Option<&Good>, n: u16, buy: bool) -> Option<(u32, f32)> {
    let Some(g) = good else { return Some((u32::from(n) * if buy { rate.buy } else { rate.sell }, 0.0)) };
    if n == 0 || buy && u32::from(n) > rate.stock { return None }
    let price = |stock: u32| f64::from(numbers::price(rate.item.get().value, stock as f32, g.fair));
    let first = price(rate.stock.saturating_sub(1));
    // For an hour after an Intake the exchange keeps no share.
    let free = rate.stock > 0 && first.ceil() as u32 == rate.buy && (first * (1.0 + f64::from(FEE))).ceil() as u32 != rate.buy;
    let fee = if free { 0.0 } else { f64::from(FEE) };
    let n32 = u32::from(n);
    Some(if buy { (((0..n32).map(|i| price(rate.stock - 1 - i)).sum::<f64>() * (1.0 + fee)).ceil() as u32, price(rate.stock - n32) as f32) } else { (((0..n32).map(|i| price(rate.stock + i)).sum::<f64>() * (1.0 - fee)).floor() as u32, price(rate.stock + n32 - 1) as f32) })
}

const SHELVES: [&str; 6] = ["All", "Yours", "Raw", "Parts", "Goods", "To use"];
fn on_shelf(i: ItemId, shelf: usize, me: &Character) -> bool {
    match shelf { 0 => true, 1 => me.holds(i) > 0, 2 => i.get().kind == ItemKind::Material, 3 => i.get().kind == ItemKind::Component, 4 => i.get().kind == ItemKind::Commodity, _ => i.get().kind == ItemKind::Consumable }
}
pub fn found(name: &str, search: &str) -> bool { let s = search.trim().to_lowercase(); s.is_empty() || name.to_lowercase().contains(&s) }

impl Kit<'_> {
    // Talk.

    /// The face of someone, or their first letter.
    pub fn portrait(&mut self, p: &egui::Painter, name: &str, letter: &str, r: Rect) {
        self.nine(p, "inset", r);
        let i = r.shrink(6.0);
        if let Some(pic) = self.art.picture(name) {
            let (w, h) = (pic.size.x / i.width(), pic.size.y / i.height());
            let k = w.min(h);
            let (uw, uh) = (k * i.width() / pic.size.x, k * i.height() / pic.size.y);
            p.image(pic.texture.id(), i, Rect::from_min_size(pos2((1.0 - uw) / 2.0, (1.0 - uh) * 0.2), vec2(uw, uh)), Color32::WHITE);
        } else {
            let mut m = egui::Mesh::default();
            for (at, c) in [(i.left_top(), Color32::from_rgb(34, 40, 38)), (i.right_top(), Color32::from_rgb(24, 28, 27)), (i.right_bottom(), Color32::from_rgb(12, 14, 13)), (i.left_bottom(), Color32::from_rgb(16, 18, 17))] { m.colored_vertex(at, c) }
            m.add_triangle(0, 1, 2);
            m.add_triangle(0, 2, 3);
            p.add(egui::Shape::mesh(m));
            let h = i.height();
            p.circle_filled(i.center() - vec2(0.0, h * 0.06), h * 0.15, Color32::from_rgb(9, 11, 10));
            p.with_clip_rect(i.intersect(p.clip_rect())).add(egui::Shape::ellipse_filled(pos2(i.center().x, i.bottom() + h * 0.04), vec2(h * 0.31, h * 0.32), Color32::from_rgb(9, 11, 10)));
            self.text(p, i.center() - vec2(0.0, h * 0.06), C, letter, Type(Face::Label, 30.0), fade(DIM, 0.6));
        }
    }

    /// How a page of a talk lies in a width: height of the words, height of the answers, and how many answers stand in the first column.
    fn spread(&self, says: &[String], list: &[String], wide: f32) -> (f32, f32, usize) {
        let words = says.iter().map(|s| self.spoken(s, SAID, DIM, wide - 8.0).size().y + 8.0).sum::<f32>() + 4.0;
        let rows = |part: &[String], w: f32| part.iter().map(|a| self.spoken(a, STRONG, AMBER, w - 66.0).size().y + 11.0).sum::<f32>();
        let one = rows(list, wide);
        // Many answers stand in two columns, so that the way out of the talk is in view.
        if words + one <= 222.0 || list.len() <= 3 || wide <= 380.0 { return (words, one, list.len()) }
        let (a, b) = list.split_at(list.len().div_ceil(2));
        (words, rows(a, wide / 2.0 - 4.0).max(rows(b, wide / 2.0 - 4.0)), a.len())
    }
    /// How high the box of the talk has to be for all of the page.
    pub fn talk_high(&self, wide: f32) -> f32 {
        let Some(Open::Talk { says, answers, more, .. }) = &self.view.open else { return 0.0 };
        let (words, rows, _) = self.spread(says, if *more && answers.is_empty() { &GO_ON[..] } else { answers }, wide - 272.0);
        words + rows + 80.0
    }

    pub fn talk(&mut self, ui: &mut Ui, npc: NpcId, says: &[String], answers: &[String], more: bool, r: Rect) {
        let n = npc.get();
        let work: Vec<Option<Mark>> = answers.iter().map(|a| self.view.me.as_deref().and_then(|me| behind(me, npc, says, a, self.view.unix))).collect();
        let p = ui.painter().clone();
        let mut c = Cut(r);
        let face = c.left(184.0);
        let picture = if n.portrait.is_empty() { format!("ui/portraits/{}", n.id) } else { n.portrait.clone() };
        self.portrait(&p, &picture, &n.name[..1], face);
        c.left_gap(20.0);
        let head = c.top(28.0);
        let t = self.text(&p, head.left_center(), L, n.name.clone(), Type(Face::Label, 25.0), INK);
        self.fit(&p, Rect::from_min_max(pos2(t.right() + 14.0, head.top() + 3.0), head.max), L, n.title.clone(), SMALL, DIM);
        self.rule(&p, c.0.left(), c.0.right(), head.bottom() + 4.0);
        c.top(14.0);
        let room = c.0;
        let list: &[String] = if more && answers.is_empty() { &GO_ON[..] } else { answers };
        let (words, rows, first) = self.spread(says, list, room.width());
        // In a window too low for all of it the words scroll and the answers stay.
        let apart = words + rows > room.height() + 1.0 && rows < room.height() - 60.0;
        let (above, below) = if apart { room.split_top_bottom_at_y(room.bottom() - rows) } else { (room, room) };
        if apart {
            self.scroll(ui, ("words", says), above.with_max_y(above.bottom() - 6.0), |k, ui, r| {
                let mut y = r.top();
                for s in says { y += k.say(ui.painter(), pos2(r.left(), y), r.width() - 8.0, s, SAID, DIM, INK) + 8.0 }
                y - r.top()
            });
        }
        let page = |k: &mut Self, ui: &mut Ui, r: Rect| {
            let p = ui.painter().clone();
            let mut y = r.top();
            if !apart {
                for s in says { y += k.say(&p, pos2(r.left(), y), r.width() - 8.0, s, SAID, DIM, INK) + 8.0 }
                y += 4.0;
            }
            let (top, mut low) = (y, y);
            let wide = if first < list.len() { r.width() / 2.0 - 4.0 } else { r.width() };
            for (i, a) in list.iter().enumerate() {
                if i == first { y = top }
                let left = r.left() + if i < first { 0.0 } else { wide + 8.0 };
                let sign = match work.get(i).copied().flatten() { Some(Mark::News) => "!", Some(Mark::Ends) => "?", _ => "" };
                let inset = if sign.is_empty() { 0.0 } else { 16.0 };
                let g = k.spoken(a, STRONG, AMBER, wide - 50.0 - inset);
                let line = rect(left - 4.0, y, wide - 2.0, g.size().y + 9.0);
                let h = k.spot(ui, ("answer", i), line);
                if h.hovered() { p.rect_filled(line, 2, Color32::from_rgba_unmultiplied(232, 169, 58, 30)); p.rect_filled(rect(line.left(), line.top(), 3.0, line.height()), 0, AMBER); }
                if i < 10 { k.keycap(&p, line.min + vec2(9.0, 5.0), &((i + 1) % 10).to_string()); }
                if !sign.is_empty() { k.text(&p, line.min + vec2(38.0, 14.0), L, sign, Type(Face::Title, 24.0), AMBER); }
                k.say(&p, line.min + vec2(38.0 + inset, 4.0), wide - 50.0 - inset, a, STRONG, AMBER, if h.hovered() { mix(AMBER, INK, 0.3) } else { AMBER });
                let pressed = i < 10 && ui.input(|n| n.key_pressed([egui::Key::Num1, egui::Key::Num2, egui::Key::Num3, egui::Key::Num4, egui::Key::Num5, egui::Key::Num6, egui::Key::Num7, egui::Key::Num8, egui::Key::Num9, egui::Key::Num0][i])) && !k.ctx.text_edit_focused();
                if h.clicked() || pressed { k.sound("page"); k.tell(Up::Answer { answer: i as u8 }) }
                y += line.height() + 2.0;
                low = low.max(y);
            }
            low - r.top()
        };
        if apart || words + rows <= room.height() + 1.0 { page(self, ui, below); } else { self.scroll(ui, ("said", says), below, page) }
    }

    // Shops.

    pub fn shop(&mut self, ui: &mut Ui, s: &mut State, npc: Option<NpcId>, r: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let p = ui.painter().clone();
        let mut c = Cut(r);
        let foot = c.bottom(40.0);
        let goods: Vec<ItemId> = npc.map(|n| n.get().sells.clone()).unwrap_or_default();
        self.nine(&p, "inset", c.0);
        self.scroll(ui, "goods", c.0.shrink(10.0), |k, ui, r| {
            let p = ui.painter().clone();
            for (n, &i) in goods.iter().enumerate() {
                let line = rect(r.left(), r.top() + n as f32 * 62.0, r.width(), 58.0);
                let price = econ::market::shop_price(i);
                let a = ui.interact(line, ui.scope_id().with(("good", n)), Sense::click());
                if a.hovered() { p.rect_filled(line, 2, Color32::from_white_alpha(12)); }
                let icon = rect(line.left() + 4.0, line.top() + 3.0, 52.0, 52.0);
                let t = Stack::new(i, 1);
                let over = k.slot(ui, ("shown", n), icon, Some(&t), "");
                k.fit(&p, rect(icon.right() + 12.0, line.top() + 7.0, line.width() - 250.0, 22.0), L, i.get().name.clone(), STRONG, INK);
                let level = i.get().level;
                let need = if level > me.level { (format!("{}, level {level}", serves(i)), RED) } else { (serves(i), DIM) };
                k.fit(&p, rect(icon.right() + 12.0, line.top() + 30.0, line.width() - 250.0, 20.0), L, need.0, SMALL, need.1);
                k.cells(&p, pos2(line.right() - 106.0, line.center().y), price);
                let can = me.cells >= price;
                if k.button(ui, ("buy", n), rect(line.right() - 92.0, line.top() + 13.0, 84.0, 32.0), "Buy", if can { Key::Main } else { Key::Off }) {
                    let many = if ui.input(|i| i.modifiers.shift) { (me.cells / price.max(1)).min(5) as u16 } else { 1 };
                    k.sound("buy");
                    k.tell(Up::Buy { item: i, count: many.max(1) });
                }
                if a.hovered() || over.hovered() { k.thing_tip(&t, icon, &[("Shift and Buy: five at once".into(), FAINT)]) }
            }
            if goods.is_empty() { k.para(&p, r.min + vec2(8.0, 6.0), r.width() - 16.0, "Nothing on the shelves today.", BODY, DIM); }
            goods.len() as f32 * 62.0
        });
        if let Some(Carry::Thing { from, count, stack }) = self.dropped(ui, r) { if matches!(from, Place::Bag(_)) { if stack.count > 5 { s.ask = Some(Ask { what: Asked::Sell, at: from, count, top: count, near: r.shrink(r.height() * 0.4) }) } else { self.sound("sell"); self.tell(Up::Sell { at: from, count }) } } }
        let have = self.cells(&p, pos2(foot.right() - 4.0, foot.center().y + 5.0), me.cells);
        let how = if foot.width() < 420.0 { "Drop things here to sell them." } else { "Drop things here to sell them, or right click them in the bag." };
        let wide = have.left() - foot.left() - 20.0;
        let h = self.galley(how, SMALL, wide).size().y;
        self.para(&p, pos2(foot.left() + 2.0, foot.center().y + 5.0 - h / 2.0), wide, how, SMALL, DIM);
    }

    pub fn stash(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let p = ui.painter().clone();
        let used = me.stash.iter().flatten().count();
        let head = Cut(r).top(24.0);
        self.heading(&p, rect(head.left(), head.top(), head.width() - 90.0, 24.0), "Your locker");
        self.text(&p, head.right_center(), R, format!("{used} of {}", numbers::STASH), SMALL_FIGURE, DIM);
        let mut c = Cut(r);
        let foot = c.bottom(64.0);
        c.top(32.0);
        let rows = (numbers::STASH / 8) as f32;
        // Slots shrink a little so that all of them show. In a low window they scroll.
        let size = (c.0.height() / rows - 2.0).clamp(46.0, 56.0).min((c.0.width() - 16.0) / 8.0 - 2.0).floor();
        self.scroll(ui, "locker", c.0, |k, ui, r| {
            let step = (r.width() - size) / 7.0;
            for i in 0..numbers::STASH {
                let at = rect(r.left() + (i % 8) as f32 * step, r.top() + (i / 8) as f32 * (size + 2.0), size, size);
                let t = me.stash.get(i).and_then(Option::as_ref);
                let a = k.slot(ui, ("stash", i), at, t, "");
                k.hand(ui, s, me, &a, Place::Stash(i as u8), t);
            }
            rows * (size + 2.0) - 2.0
        });
        self.hand_over(ui, s, me, foot);
    }

    /// Moves a pile from the bag into the locker of another character of the account.
    fn hand_over(&mut self, ui: &mut Ui, s: &mut State, me: &rules::person::Character, r: Rect) {
        let p = ui.painter().clone();
        let r = r.with_min_y(r.top() + 10.0);
        let view = self.view;
        let others: Vec<&rules::wire::Person> = view.people.iter().filter(|x| x.name != me.name).collect();
        self.nine(&p, "inset", r);
        if others.is_empty() { self.text(&p, r.center(), C, if self.view.alone.is_some() { "Your other people can be handed things here." } else { "Your other people and hands can be handed things here." }, SMALL, FAINT); return }
        let n = s.heir.as_ref().and_then(|h| others.iter().position(|x| x.name == *h)).unwrap_or(0);
        s.heir = Some(others[n].name.clone());
        let y = r.center().y;
        let x = self.text(&p, pos2(r.left() + 14.0, y), L, if r.width() < 440.0 { "To" } else { "Hand over to" }, SMALL, DIM).right() + 24.0;
        let act = rect(r.right() - 126.0, y - 18.0, 116.0, 36.0);
        let who = Rect::from_min_max(pos2(x + 18.0, r.top() + 6.0), pos2(act.left() - 48.0, r.bottom() - 6.0));
        let many = others.len() > 1;
        if self.knob(ui, "heir back", pos2(x, y), 26.0, "arrow_left", many) { s.heir = Some(others[(n + others.len() - 1) % others.len()].name.clone()) }
        if self.knob(ui, "heir on", pos2(act.left() - 28.0, y), 26.0, "arrow_right", many) { s.heir = Some(others[(n + 1) % others.len()].name.clone()) }
        self.fit(&p, rect(who.left(), who.top() + 1.0, who.width(), 22.0), C, others[n].name.clone(), STRONG, INK);
        self.fit(&p, rect(who.left(), who.bottom() - 19.0, who.width(), 18.0), C, format!("{} in {}", others[n].class.get().name, others[n].map.get().name), TINY, DIM);
        let lit = self.over_with(ui, r);
        if lit { p.rect_stroke(r.shrink(3.0), 3, egui::Stroke::new(2.0, AMBER), egui::StrokeKind::Inside); }
        let to = others[n].name.clone();
        if let Some(c) = self.dropped(ui, r) {
            if let Carry::Thing { from: at @ Place::Bag(_), count, .. } = c { self.sound("place"); self.tell(Up::Pass { to, at, count }) } else { self.sound("refuse") }
            return;
        }
        let held = s.picked.filter(|at| matches!(at, Place::Bag(_))).and_then(|at| Some((at, econ::bag::look(me, at)?.count)));
        let a = self.button(ui, "hand over", act, "Hand over", if held.is_some() { Key::Main } else { Key::Off });
        if let Some((at, count)) = held.filter(|_| a) {
            if count > 1 { s.ask = Some(crate::person::Ask { what: crate::person::Asked::Pass, at, count, top: count, near: act }) } else { self.sound("place"); self.tell(Up::Pass { to, at, count }); s.picked = None }
        }
        let hint = ui.interact(who, ui.scope_id().with("heir"), egui::Sense::hover());
        if hint.hovered() { self.tip(Tip::of("Hand over", format!("Click a thing in the bag and hand it over, or drag it here. It goes into the locker of whoever you choose{}.", if self.view.alone.is_some() { "" } else { ", awake or not" })).at(r)) }
    }

    pub fn mend(&mut self, ui: &mut Ui, r: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let p = ui.painter().clone();
        let mut c = Cut(r);
        let mut foot = c.bottom(88.0);
        self.nine(&p, "inset", c.0);
        let worn: Vec<(Place, Stack)> = rules::content::Slot::ALL.iter().map(|w| Place::Worn(*w)).chain((0..numbers::BAG).map(bag)).filter_map(|at| Some((at, econ::bag::look(me, at)?.clone()))).filter(|(_, t)| t.wear > 0 && numbers::slot_of(t.item.get().kind).is_some()).collect();
        self.scroll(ui, "worn", c.0.shrink(10.0), |k, ui, r| {
            let p = ui.painter().clone();
            for (n, (at, t)) in worn.iter().enumerate() {
                let line = rect(r.left(), r.top() + n as f32 * 62.0, r.width(), 58.0);
                let icon = rect(line.left() + 4.0, line.top() + 3.0, 52.0, 52.0);
                let a = k.slot(ui, ("mend", n), icon, Some(t), "");
                if a.hovered() { k.thing_tip(t, icon, &[]) }
                let bill = econ::make::bill(me, Some(*at));
                k.fit(&p, rect(icon.right() + 12.0, line.top() + 6.0, line.width() - 260.0, 22.0), L, t.name(), STRONG, quality(t.quality));
                k.gauge(&p, rect(icon.right() + 12.0, line.top() + 37.0, 110.0, 6.0), 1.0 - f32::from(t.wear) / 100.0, if t.wear >= 80 { RED } else if t.wear >= 50 { AMBER } else { GREEN });
                k.text(&p, pos2(icon.right() + 132.0, line.top() + 40.0), L, format!("Wear {}%{}", t.wear, if matches!(at, Place::Worn(_)) { ", on you" } else { "" }), SMALL, DIM);
                k.parts(ui, &p, ("part", n), pos2(line.right() - 196.0, line.top() + 13.0), &bill.parts, 32.0);
                k.cells(&p, pos2(line.right() - 100.0, line.center().y), bill.cells);
                if k.button(ui, ("do", n), rect(line.right() - 88.0, line.top() + 13.0, 80.0, 32.0), "Mend", if me.cells >= bill.cells { Key::Usual } else { Key::Off }) { k.sound("craft"); k.tell(Up::Mend { at: Some(*at) }) }
            }
            if worn.is_empty() { k.para(&p, r.min + vec2(8.0, 6.0), r.width() - 16.0, "Nothing of yours needs mending.", BODY, DIM); }
            worn.len() as f32 * 62.0
        });
        if worn.is_empty() { return }
        let bill = econ::make::bill(me, None);
        foot.min.y += 14.0;
        self.text(&p, foot.left_top() + vec2(0.0, 6.0), LT, "All that you wear", STRONG, INK);
        self.parts(ui, &p, ("part", 999), foot.left_top() + vec2(0.0, 32.0), &bill.parts, 32.0);
        self.cells(&p, pos2(foot.right() - 160.0, foot.top() + 36.0), bill.cells);
        let any = bill.cells > 0 || !bill.parts.is_empty();
        if self.button(ui, "all", rect(foot.right() - 146.0, foot.top() + 16.0, 146.0, 40.0), "Mend it all", if any && me.cells >= bill.cells { Key::Main } else { Key::Off }) { self.sound("craft"); self.tell(Up::Mend { at: None }) }
    }
    /// Small pictures of what something takes.
    fn parts(&mut self, ui: &Ui, p: &egui::Painter, salt: (&str, usize), at: egui::Pos2, parts: &[rules::content::Some_], size: f32) {
        for (i, part) in parts.iter().take(6).enumerate() {
            let b = rect(at.x + i as f32 * (size + 4.0), at.y, size, size);
            self.thing_icon(p, part.0, b, Color32::WHITE);
            self.over_world(p, b.right_bottom() + vec2(1.0, 3.0), Align2::RIGHT_BOTTOM, part.1.to_string(), TINY, INK);
            let a = ui.interact(b, ui.scope_id().with((salt, i)), Sense::hover());
            if a.hovered() { self.thing_tip(&Stack::new(part.0, part.1), b, &[]) }
        }
    }

    pub fn respec(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let p = ui.painter().clone();
        let cost = econ::grow::respec_cost(me);
        let ranks: u16 = me.skills.iter().map(|s| u16::from(s.1)).sum();
        let spent: u16 = me.attributes.iter().zip(me.class.get().attributes).map(|(a, b)| a.saturating_sub(b)).sum();
        let h = self.para(&p, r.min, r.width(), "Everything you learned can be put down and picked up again in another order. Your crafts stay as they are.", BODY, INK);
        self.pair(&p, rect(r.left() + 4.0, r.top() + h + 14.0, r.width() - 8.0, 24.0), "Skill points you get back", &ranks.to_string(), INK, 0);
        self.pair(&p, rect(r.left() + 4.0, r.top() + h + 38.0, r.width() - 8.0, 24.0), "Attribute points you get back", &spent.to_string(), INK, 1);
        self.pair(&p, rect(r.left() + 4.0, r.top() + h + 62.0, r.width() - 8.0, 24.0), "It costs", &if cost == 0 { "nothing up to level 5".into() } else { cells(cost) }, AMBER, 2);
        let b = rect(r.left(), r.bottom() - 40.0, r.width(), 40.0);
        let can = me.cells >= cost && ranks + spent > 0;
        if self.button(ui, "respec", b, if s.sure { "Yes, start over" } else { "Start over" }, if can { Key::Main } else { Key::Off }) { if s.sure { self.sound("learn"); self.tell(Up::Respec); s.sure = false } else { s.sure = true } }
    }

    pub fn board(&mut self, ui: &mut Ui, r: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        // A job begins with a word to whoever gives it. Those who stand in this map come first.
        let here = |n: NpcId| self.view.map.as_ref().and_then(|m| m.npcs.iter().find(|x| x.0 == n)).map(|x| [x.1, x.2]);
        let mut work: Vec<(QuestId, Option<NpcId>)> = econ::tale::work(me, self.view.unix).into_iter().map(|q| (q, giver(q))).collect();
        work.sort_by_key(|(q, n)| (n.and_then(here).is_none(), q.get().level));
        self.nine(&ui.painter().clone(), "inset", r);
        self.scroll(ui, "work", r.shrink(10.0), |k, ui, r| {
            let p = ui.painter().clone();
            let mut y = r.top() + 4.0;
            for (q, by) in &work {
                let quest = q.get();
                let g = k.galley(quest.note.clone(), SMALL, r.width() - 150.0);
                let h = g.size().y + 58.0;
                k.fit(&p, rect(r.left() + 8.0, y, r.width() - 150.0, 24.0), L, quest.name.clone(), HEAD, INK);
                k.para(&p, pos2(r.left() + 8.0, y + 28.0), r.width() - 150.0, quest.note.clone(), SMALL, DIM);
                k.reward(ui, &p, *q, pos2(r.left() + 8.0, y + g.size().y + 34.0));
                if let Some(n) = by {
                    let to = k.view.map.as_ref().and_then(|m| m.npcs.iter().find(|x| x.0 == *n)).map(|x| [x.1, x.2]);
                    k.fit(&p, rect(r.right() - 132.0, y + 4.0, 128.0, 20.0), R, n.get().name.clone(), SMALL_STRONG, AMBER);
                    if let Some(to) = to {
                        if k.button(ui, ("ask", &quest.id), rect(r.right() - 112.0, y + 28.0, 108.0, 32.0), "Go and ask", Key::Usual) {
                            let who = k.view.things.iter().find(|t| matches!(&t.what, rules::wire::Intro::Npc { npc } if npc == n)).map(|t| t.id);
                            k.wish(who.map_or(Wish::Walk(to), Wish::Reach));
                        }
                    } else { k.text(&p, pos2(r.right() - 4.0, y + 36.0), R, "in another place", SMALL, FAINT); }
                }
                y += h + 8.0;
                k.rule(&p, r.left(), r.right(), y - 6.0);
                y += 4.0;
            }
            if work.is_empty() { k.para(&p, r.min + vec2(8.0, 6.0), r.width() - 16.0, "Nobody needs anything today.", BODY, DIM); }
            y - r.top()
        });
    }
    /// What a quest gives, on one line.
    pub fn reward(&mut self, ui: &Ui, p: &egui::Painter, q: QuestId, at: egui::Pos2) {
        let quest = q.get();
        let mut x = at.x;
        if quest.xp > 0 { x = self.text(p, pos2(x, at.y + 11.0), L, format!("{} experience", thousands(quest.xp)), SMALL_FIGURE, INK).right() + 38.0 }
        if quest.cells > 0 { let w = self.width(&thousands(quest.cells), FIGURE); self.cells(p, pos2(x + w, at.y + 11.0), quest.cells); x += w + 14.0 }
        if let Some((t, n)) = quest.trade { x = self.text(p, pos2(x, at.y + 11.0), L, format!("{} +{n}", t.get().name), SMALL, BLUE).right() + 14.0 }
        self.parts(ui, p, ("reward", q.0 as usize), pos2(x, at.y - 4.0), &quest.gives, 30.0);
    }

    // The exchange.

    pub fn exchange(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let p = ui.painter().clone();
        let goods: &[Good] = content().exchanges.iter().find(|e| e.map == me.map).map_or(&[], |e| &e.goods);
        let t = &mut s.exchange;
        let mut c = Cut(r);
        let head = c.top(36.0);
        self.seek(ui, "search", rect(head.left(), head.top(), 170.0, 34.0), &mut t.search, "Search", 24);
        // A search goes over all shelves.
        let shelf = if t.search.trim().is_empty() { t.shelf } else { 0 };
        if let Some(n) = self.tabs(ui, "shelves", Rect::from_min_max(pos2(head.left() + 180.0, head.top()), head.max), &SHELVES, shelf) { t.shelf = n; t.search.clear() }
        c.top(4.0);
        let desk = c.bottom(228.0);
        c.bottom(8.0);
        let table = c.0;
        self.nine(&p, "inset", table);
        let inside = table.shrink2(vec2(10.0, 8.0));
        let w = inside.width() - 18.0;
        // Right edges of the columns.
        let columns: [(f32, &str); 6] = [(0.0, "Good"), (w * 0.52, "Stock"), (w * 0.645, "Buy"), (w * 0.76, "Sell"), (w * 0.89, "Trend"), (w, "Yours")];
        let line = rect(inside.left(), inside.top(), w, 22.0);
        for (i, (x, name)) in columns.iter().enumerate() {
            let on = t.order == i;
            let at = pos2(line.left() + x + if i == 0 { 44.0 } else { 0.0 }, line.center().y);
            let s = if on { format!("{name} {}", if t.down { "▼" } else { "▲" }) } else { (*name).to_string() };
            if self.link(ui, ("order", i), at, if i == 0 { L } else { R }, &s, SMALL_STRONG, if on { AMBER } else { DIM }) { if on { t.down = !t.down } else { (t.order, t.down) = (i, i != 0) } }
        }
        self.rule(&p, inside.left(), inside.right(), line.bottom() + 2.0);
        let mut rows: Vec<&Rate> = self.view.rates.iter().filter(|x| on_shelf(x.item, shelf, me) && found(&x.item.get().name, &t.search)).collect();
        rows.sort_by(|a, b| {
            let o = match t.order { 0 => a.item.get().name.cmp(&b.item.get().name), 1 => a.stock.cmp(&b.stock), 2 => a.buy.cmp(&b.buy), 3 => a.sell.cmp(&b.sell), 4 => a.trend.total_cmp(&b.trend), _ => me.holds(a.item).cmp(&me.holds(b.item)) };
            if t.down { o.reverse() } else { o }
        });
        // What is chosen is in the list.
        if t.item.is_none_or(|i| !rows.iter().any(|x| x.item == i)) { (t.item, t.count) = (rows.first().map(|x| x.item), 1) }
        let list = Rect::from_min_max(pos2(inside.left(), line.bottom() + 6.0), inside.max);
        self.scroll(ui, "rates", list, |k, ui, r| {
            let p = ui.painter().clone();
            for (n, x) in rows.iter().enumerate() {
                let row = rect(r.left(), r.top() + n as f32 * 34.0, w, 33.0);
                if !ui.is_rect_visible(row) { continue }
                let a = k.spot(ui, ("row", &x.item.get().id), row);
                let on = t.item == Some(x.item);
                if on { p.rect_filled(row, 2, Color32::from_rgba_unmultiplied(232, 169, 58, 34)); p.rect_filled(rect(row.left(), row.top(), 3.0, row.height()), 0, AMBER); } else if a.hovered() { p.rect_filled(row, 2, Color32::from_white_alpha(14)); } else if n % 2 == 0 { p.rect_filled(row, 1, Color32::from_black_alpha(40)); }
                k.thing_icon(&p, x.item, rect(row.left() + 8.0, row.top() + 1.5, 30.0, 30.0), Color32::WHITE);
                let mid = row.center().y;
                k.fit(&p, Rect::from_min_max(pos2(row.left() + 44.0, row.top()), pos2(row.left() + w * 0.42, row.bottom())), L, x.item.get().name.clone(), BODY, INK);
                let fair = goods.iter().find(|g| g.item == x.item).map_or(x.stock, |g| g.fair).max(1);
                let share = x.stock as f32 / fair as f32;
                k.text(&p, pos2(row.left() + columns[1].0, mid), R, thousands(x.stock), FIGURE, if x.stock == 0 { RED } else if share < 0.5 { AMBER } else { INK });
                k.text(&p, pos2(row.left() + columns[2].0, mid), R, if x.stock == 0 { "\u{2013}".into() } else { thousands(x.buy) }, FIGURE, INK);
                k.text(&p, pos2(row.left() + columns[3].0, mid), R, thousands(x.sell), FIGURE, INK);
                let trend = (x.trend * 100.0).round() as i32;
                k.text(&p, pos2(row.left() + columns[4].0, mid), R, if trend == 0 { "0%".into() } else { format!("{}{}%", if trend > 0 { "+" } else { "\u{2212}" }, trend.abs()) }, SMALL_FIGURE, if trend > 0 { GREEN } else if trend < 0 { RED } else { FAINT });
                let mine = me.holds(x.item);
                if mine > 0 { k.text(&p, pos2(row.left() + w - 4.0, mid), R, thousands(mine), FIGURE, AMBER); }
                if a.clicked() { k.sound("press"); if !on { t.item = Some(x.item); t.count = if mine > 0 { mine.min(999) as u16 } else { 1 } } }
            }
            if rows.is_empty() { k.para(&p, r.min + vec2(8.0, 8.0), r.width() - 16.0, &match (t.search.trim(), shelf) { ("", 1) => "You carry nothing they trade here.".to_string(), ("", _) => "They do not trade that here.".into(), (s, _) => format!("Nothing called \u{201c}{s}\u{201d} here.") }, BODY, DIM); }
            rows.len() as f32 * 34.0
        });
        // The counter: what is chosen, its curve and the two deals.
        self.nine(&p, "panel_dark", desk);
        let Some(x) = t.item.and_then(|i| self.view.rates.iter().find(|x| x.item == i)).copied() else { return };
        let good = goods.iter().find(|g| g.item == x.item);
        let d = desk.shrink(14.0);
        let icon = rect(d.left(), d.top(), 60.0, 60.0);
        let stack = Stack::new(x.item, 1);
        let a = self.slot(ui, "chosen", icon, Some(&stack), "");
        if a.hovered() { self.thing_tip(&stack, icon, &[]) }
        let half = d.left() + d.width() * 0.5;
        self.fit(&p, Rect::from_min_max(pos2(icon.right() + 12.0, d.top() + 2.0), pos2(half - 10.0, d.top() + 28.0)), L, x.item.get().name.clone(), HEAD, INK);
        let mine = me.holds(x.item);
        self.text(&p, pos2(icon.right() + 12.0, d.top() + 42.0), L, format!("{} here, {} yours", thousands(x.stock), thousands(mine)), SMALL, DIM);
        t.count = t.count.max(1);
        let most = x.stock.max(mine).clamp(1, 9999) as u16;
        self.text(&p, pos2(d.left(), d.top() + 88.0), L, "How many", SMALL, DIM);
        self.count(ui, "count", rect(d.left() + 70.0, d.top() + 72.0, half - d.left() - 70.0 - 94.0, 32.0), &mut t.count, most);
        if self.button(ui, "mine", rect(half - 88.0, d.top() + 72.0, 78.0, 32.0), "All mine", if mine > 0 { Key::Usual } else { Key::Off }) { t.count = mine.min(9999) as u16 }
        let (buys, sells) = (quote(&x, good, t.count, true), quote(&x, good, t.count, false));
        let can_buy = buys.is_some_and(|b| b.0 <= me.cells);
        let can_sell = u32::from(t.count) <= mine && sells.is_some_and(|s| s.0 > 0) && !x.item.get().bound;
        let bw = (half - 10.0 - d.left() - 8.0) / 2.0;
        let label = |v: &str, q: &Option<(u32, f32)>| q.map_or(format!("{v}: too many"), |q| format!("{v} for {}", thousands(q.0)));
        if self.button(ui, "buy", rect(d.left(), d.top() + 116.0, bw, 42.0), &label("Buy", &buys), if can_buy { Key::Main } else { Key::Off }) { self.sound("buy"); self.tell(Up::Trade { item: x.item, count: t.count, buy: true }) }
        if self.button(ui, "sell", rect(d.left() + bw + 8.0, d.top() + 116.0, bw, 42.0), &label("Sell", &sells), if can_sell { Key::Main } else { Key::Off }) { self.sound("sell"); self.tell(Up::Trade { item: x.item, count: t.count, buy: false }) }
        self.text(&p, pos2(d.left(), d.bottom() - 13.0), L, "You have", SMALL, DIM);
        let w0 = self.width("You have", SMALL);
        let w1 = self.width(&thousands(me.cells), FIGURE);
        self.cells(&p, pos2(d.left() + w0 + 34.0 + w1, d.bottom() - 13.0), me.cells);
        let short = buys.map_or(0, |b| b.0.saturating_sub(me.cells));
        if short > 0 { self.fit(&p, Rect::from_min_max(pos2(d.left() + w0 + 44.0 + w1, d.bottom() - 24.0), pos2(half - 10.0, d.bottom() - 2.0)), R, format!("{} short", thousands(short)), SMALL, RED); }
        // What makes a trade route.
        let far: Vec<String> = self.view.seen_rates.iter().filter(|h| Some(h.0) != self.view.rates_of).filter_map(|h| h.1.iter().find(|r| r.item == x.item).map(|r| format!("{}: {} / {}", h.0.get().name, thousands(r.buy), thousands(r.sell)))).take(2).collect();
        if !far.is_empty() { self.fit(&p, rect(d.left(), d.top() + 160.0, half - 10.0 - d.left(), 18.0), L, format!("Last seen in {}", far.join(", ")), TINY, DIM); }
        self.curve(&p, Rect::from_min_max(pos2(half + 8.0, d.top()), d.max), &x, good, t.count);
    }

    /// Price against stock, with what buying and selling this many would walk along it.
    fn curve(&mut self, p: &egui::Painter, r: Rect, x: &Rate, good: Option<&Good>, n: u16) {
        self.nine(p, "inset", r);
        let Some(g) = good else { self.text(p, r.center(), C, "Not traded here", SMALL, FAINT); return };
        let f = Rect::from_min_max(r.min + vec2(14.0, 28.0), r.max - vec2(14.0, 26.0));
        let far = (x.stock.max(g.fair) as f32 * 1.7).max(20.0);
        let price = |s: f32| numbers::price(x.item.get().value, s, g.fair);
        let (low, high) = (price(far), price(0.0));
        let at = |s: f32| pos2(f.left() + f.width() * (s / far).clamp(0.0, 1.0), f.bottom() - f.height() * ((price(s) - low) / (high - low).max(0.01)).clamp(0.0, 1.0));
        for i in 1..4 { let y = f.top() + f.height() * i as f32 / 4.0; p.line_segment([pos2(f.left(), y), pos2(f.right(), y)], Stroke::new(1.0, Color32::from_white_alpha(10))); }
        let walk = |a: f32, b: f32, c: Color32| {
            let mut m = egui::Mesh::default();
            for i in 0..=16 { let s = a + (b - a) * i as f32 / 16.0; let q = at(s); m.colored_vertex(q, fade(c, 0.5)); m.colored_vertex(pos2(q.x, f.bottom()), fade(c, 0.12)) }
            for i in 0..16u32 { m.add_triangle(i * 2, i * 2 + 1, i * 2 + 2); m.add_triangle(i * 2 + 1, i * 2 + 2, i * 2 + 3) }
            p.add(egui::Shape::mesh(m));
        };
        let here = x.stock as f32;
        walk((here - f32::from(n)).max(0.0), here, RED);
        walk(here, (here + f32::from(n)).min(far), GREEN);
        p.add(egui::Shape::line((0..=60).map(|i| at(far * i as f32 / 60.0)).collect(), Stroke::new(2.0, DIM)));
        let fair = at(g.fair as f32);
        p.add(egui::Shape::dashed_line(&[pos2(fair.x, f.top()), pos2(fair.x, f.bottom())], Stroke::new(1.0, fade(FAINT, 0.8)), 3.0, 4.0));
        let dot = at(here);
        p.line_segment([pos2(dot.x, f.bottom()), dot], Stroke::new(1.0, AMBER));
        p.circle(dot, 4.5, AMBER, Stroke::new(1.5, DARK));
        self.text(p, r.left_top() + vec2(14.0, 8.0), LT, "Price by stock", SMALL, DIM);
        let now = price(here);
        self.text(p, r.right_top() + vec2(-14.0, 8.0), RT, format!("{} now", short(now)), SMALL_FIGURE, AMBER);
        self.text(p, pos2(f.left(), r.bottom() - 13.0), L, "empty", TINY, FAINT);
        self.text(p, pos2(f.right(), r.bottom() - 13.0), R, "full", TINY, FAINT);
        if (fair.x - f.left()) > 60.0 && f.right() - fair.x > 50.0 { self.text(p, pos2(fair.x, r.bottom() - 13.0), C, "usual", TINY, FAINT); }
    }

    // Stalls.

    pub fn stalls(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let p = ui.painter().clone();
        let t = &mut s.stalls;
        let mut lay_out = !t.looked && t.tab == 2;
        if !t.looked { (t.looked, t.asked) = (true, Some(None)); t.search.clear(); self.tell(Up::Stalls(Market::Look { item: None, page: 0 })); self.tell(Up::Stalls(Market::Mine)) }
        let mut c = Cut(r);
        let head = c.top(36.0);
        let waits = self.view.mine.cells > 0 || !self.view.mine.things.is_empty();
        // Alone nobody fills an ask.
        let (tabs, names): (&[usize], &[&str]) = if self.view.alone.is_some() { (&[0, 2], &["For sale", "Yours"]) } else { (&[0, 1, 2], &["For sale", "Asked for", "Yours"]) };
        let wide = tabs.len() as f32 * 140.0;
        if let Some(n) = self.tabs(ui, "tabs", rect(head.left(), head.top(), wide, 36.0), names, tabs.iter().position(|n| *n == t.tab).unwrap_or(0)) { t.tab = tabs[n]; if t.tab == 2 { self.tell(Up::Stalls(Market::Mine)); lay_out = true } }
        if waits { p.circle_filled(pos2(head.left() + wide - 8.0, head.top() + 10.0), 5.0, AMBER); }
        self.cells(&p, pos2(head.right() - 4.0, head.center().y), me.cells);
        c.top(2.0);
        if t.tab == 2 {
            // Things sell while one looks on.
            if lay_out || self.now < t.mine { t.mine = self.now }
            if self.now - t.mine > 15.0 { t.mine = self.now; self.tell(Up::Stalls(Market::Mine)) }
            // What one sells comes out of the bag, where there is room to show it.
            if lay_out && self.room.width() > 1080.0 { self.open(s, Panel::Bag) }
            return self.own_stall(ui, s, me, c.0)
        }
        let line = c.top(38.0);
        let typed = self.seek(ui, "search", rect(line.left(), line.top() + 2.0, 220.0, 34.0), &mut t.search, "What are you after?", 24);
        let match_ = if t.search.trim().len() < 2 { None } else { ItemId::all().filter(|i| found(&i.get().name, &t.search)).min_by_key(|i| i.get().name.len()) };
        if typed.changed() || t.asked.is_none() { let want = if t.search.trim().is_empty() { None } else { match_ }; if t.asked != Some(want) { t.asked = Some(want); self.tell(Up::Stalls(Market::Look { item: want, page: 0 })) } }
        if let Some(i) = match_ { self.text(&p, pos2(line.left() + 232.0, line.center().y + 1.0), L, format!("Showing: {}", i.get().name), SMALL, DIM); }
        let foot = c.bottom(36.0);
        self.nine(&p, "inset", c.0);
        let asks = t.tab == 1;
        let rows: &[Offer] = if asks { &self.view.offers.asks } else { &self.view.offers.rows };
        let inside = c.0.shrink2(vec2(10.0, 8.0));
        let w = inside.width() - 18.0;
        for (x, a, n) in [(52.0, L, if asks { "They want" } else { "On offer" }), (w * 0.60, R, "Each"), (w * 0.74, R, "Left"), (w * 0.76, L, "")] { self.text(&p, pos2(inside.left() + x, inside.top() + 10.0), a, n, SMALL_STRONG, DIM); }
        self.rule(&p, inside.left(), inside.right(), inside.top() + 23.0);
        self.scroll(ui, ("lots", asks), Rect::from_min_max(pos2(inside.left(), inside.top() + 27.0), inside.max), |k, ui, r| {
            let p = ui.painter().clone();
            for (n, o) in rows.iter().enumerate() {
                let row = rect(r.left(), r.top() + n as f32 * 50.0, w, 48.0);
                if n % 2 == 0 { p.rect_filled(row, 1, Color32::from_black_alpha(40)); }
                let icon = rect(row.left() + 2.0, row.top() + 2.0, 44.0, 44.0);
                let a = k.slot(ui, ("lot", o.id), icon, Some(&o.thing), "");
                if a.hovered() { k.thing_tip(&o.thing, row.expand2(vec2(28.0, 0.0)), &[]) }
                k.fit(&p, Rect::from_min_max(pos2(row.left() + 54.0, row.top() + 3.0), pos2(row.left() + w * 0.5, row.top() + 26.0)), L, o.thing.name(), STRONG, quality(o.thing.quality));
                k.fit(&p, Rect::from_min_max(pos2(row.left() + 54.0, row.top() + 24.0), pos2(row.left() + w * 0.5, row.top() + 44.0)), L, o.who.clone(), SMALL, DIM);
                k.cells(&p, pos2(row.left() + w * 0.60, row.center().y), o.price);
                k.text(&p, pos2(row.left() + w * 0.74, row.center().y), R, left(o.left), SMALL_FIGURE, DIM);
                let own = o.who == me.name;
                let many = t.buying.filter(|b| b.0 == o.id).map_or(if asks { me.holds(o.thing.item).min(u32::from(o.thing.count)) as u16 } else { o.thing.count }, |b| b.1).max(1);
                let total = o.price.saturating_mul(u32::from(many));
                let can = !own && if asks { me.holds(o.thing.item) >= u32::from(many) } else { me.cells >= total };
                let b = rect(row.right() - w * 0.235, row.top() + 7.0, w * 0.235 - 4.0, 34.0);
                if own { k.text(&p, b.center(), C, "yours", SMALL, FAINT); continue }
                if t.buying.is_some_and(|b| b.0 == o.id) || o.thing.count == 1 {
                    if k.button(ui, ("deal", o.id), b, &format!("{} for {}", if asks { "Sell" } else { "Buy" }, thousands(total)), if can { Key::Main } else { Key::Off }) {
                        k.sound(if asks { "sell" } else { "buy" });
                        k.tell(Up::Stalls(if asks { Market::Fill { id: o.id, count: many } } else { Market::Buy { id: o.id, count: many } }));
                        t.buying = None;
                    }
                } else if k.button(ui, ("choose", o.id), b, if asks { "Sell…" } else { "Buy…" }, Key::Usual) { t.buying = Some((o.id, many)) }
            }
            if rows.is_empty() { k.para(&p, r.min + vec2(8.0, 8.0), r.width() - 16.0, match (asks, t.search.trim().is_empty()) { (true, true) if !k.view.mine.asks.is_empty() => "Nobody else asks for anything today.", (false, true) if !k.view.mine.rows.is_empty() && k.view.alone.is_none() => "Nobody else sells anything here today.", (true, true) => "Nobody asks for anything today.", (true, false) => "Nobody asks for that today.", (false, true) => "Nobody sells anything here today. You can: see Yours.", (false, false) => "Nothing like that on the stalls today." }, BODY, DIM); }
            rows.len() as f32 * 50.0
        });
        let foot = Rect::from_min_max(foot.min + vec2(0.0, 6.0), foot.max);
        if let Some((id, n)) = &mut t.buying { if let Some(o) = rows.iter().find(|o| o.id == *id) {
            self.text(&p, foot.left_center(), L, "How many", SMALL, DIM);
            self.count(ui, "many", rect(foot.left() + 72.0, foot.top(), 180.0, 30.0), n, o.thing.count);
        } }
        let (page, pages) = (self.view.offers.page, self.view.offers.pages.max(1));
        if pages > 1 {
            self.text(&p, pos2(foot.right() - 72.0, foot.center().y), C, format!("{} of {pages}", page + 1), SMALL_FIGURE, DIM);
            if self.knob(ui, "back", pos2(foot.right() - 128.0, foot.center().y), 26.0, "arrow_left", page > 0) { self.tell(Up::Stalls(Market::Look { item: t.asked.flatten(), page: page - 1 })) }
            if self.knob(ui, "on", pos2(foot.right() - 16.0, foot.center().y), 26.0, "arrow_right", page + 1 < pages) { self.tell(Up::Stalls(Market::Look { item: t.asked.flatten(), page: page + 1 })) }
        }
    }

    fn own_stall(&mut self, ui: &mut Ui, s: &mut State, me: &Character, r: Rect) {
        let p = ui.painter().clone();
        let t = &mut s.stalls;
        let mine = &self.view.mine;
        let mut c = Cut(r);
        c.top(8.0);
        // What waits in the box.
        let boxed = c.top(62.0);
        self.nine(&p, "panel_dark", boxed);
        let i = boxed.shrink2(vec2(16.0, 10.0));
        if mine.cells == 0 && mine.things.is_empty() { self.text(&p, i.left_center(), L, "Your box is empty. What sells while you are away waits here.", SMALL, DIM); } else {
            let t = self.text(&p, i.left_center(), L, "In your box", STRONG, INK);
            let w = self.width(&thousands(mine.cells), FIGURE);
            self.cells(&p, pos2(t.right() + 40.0 + w, i.center().y), mine.cells);
            let from = t.right() + 60.0 + w;
            let room = (((i.right() - 160.0 - from) / 46.0) as usize).max(1);
            if mine.things.len() > room { self.text(&p, pos2(from + room as f32 * 46.0 + 4.0, i.center().y), L, format!("+{}", mine.things.len() - room), FIGURE, DIM); }
            for (n, th) in mine.things.iter().take(room).enumerate() { let b = rect(t.right() + 60.0 + w + n as f32 * 46.0, i.top(), 42.0, 42.0); let a = self.slot(ui, ("box", n), b, Some(th), ""); if a.hovered() { self.thing_tip(th, b, &[]) } }
            if self.button(ui, "collect", rect(i.right() - 110.0, i.top() + 3.0, 110.0, 36.0), "Collect", Key::Main) { self.sound("coin"); self.tell(Up::Stalls(Market::Collect)) }
        }
        if !mine.town.is_empty() {
            c.top(8.0);
            let g = self.galley(mine.town.clone(), SMALL, c.0.width() - 32.0);
            let line = c.top(g.size().y);
            self.put(&p, line.translate(vec2(16.0, 0.0)), g, DIM);
        }
        c.top(10.0);
        // A new offer or a new ask.
        let form = c.bottom(150.0);
        c.bottom(8.0);
        self.nine(&p, "panel_dark", form);
        let f = form.shrink(16.0);
        let held = t.place.and_then(|at| econ::bag::look(me, at).cloned());
        if t.place.is_some() && held.is_none() { t.place = None }
        let icon = rect(f.left(), f.top() + 2.0, 60.0, 60.0);
        let shown = held.clone().or_else(|| t.item.map(|i| Stack::new(i, 1)));
        let a = self.slot(ui, "new", icon, shown.as_ref().map(|s| Stack { count: 1, ..s.clone() }).as_ref(), "Drop");
        if let Some(Carry::Thing { from: at @ Place::Bag(_), stack, .. }) = self.dropped(ui, icon) { self.sound("place"); t.offer(at, &stack) }
        if a.hovered() { if let Some(h) = &held { self.thing_tip(h, icon, &[]) } else { self.tip(Tip::of("Sell something", "Click a thing in the bag, or drag it here.").at(icon)) } }
        let fetch = a.clicked() && held.is_none();
        let x = icon.right() + 14.0;
        let price = |s: &str| s.trim().parse::<u32>().ok().filter(|p| *p > 0);
        if let Some(h) = &held {
            self.fit(&p, Rect::from_min_max(pos2(x, f.top()), pos2(f.right() - 30.0, f.top() + 24.0)), L, format!("Leave for sale: {}", h.name()), STRONG, INK);
            if self.knob(ui, "clear", pos2(f.right() - 12.0, f.top() + 12.0), 24.0, "close", true) { t.place = None }
            let usual = econ::make::value(h).ceil().max(1.0) as u32;
            let steep = price(&t.price).is_some_and(|p| p > usual * 5);
            self.text(&p, pos2(x, f.top() + 42.0), L, format!("Usually about {} each{}", thousands(usual), if steep { ". You ask far more." } else { "" }), SMALL, if steep { AMBER } else { DIM });
        } else if self.view.alone.is_some() {
            t.item = None;
            self.para(&p, pos2(x, f.top() + 8.0), f.right() - x, "Click a thing in the bag, or drag it here.", BODY, DIM);
        } else {
            self.seek(ui, "wanted", rect(x, f.top(), 230.0, 32.0), &mut t.search, "Ask for a thing by its name", 24);
            let hits: Vec<ItemId> = if t.search.trim().len() < 2 { vec![] } else { ItemId::all().filter(|i| econ::make::is_goods(*i) && found(&i.get().name, &t.search)).take(4).collect() };
            for (n, i) in hits.iter().enumerate() { let b = rect(x + 240.0 + n as f32 * 38.0, f.top() - 1.0, 34.0, 34.0); let a = self.slot(ui, ("hit", n), b, Some(&Stack::new(*i, 1)), ""); if a.hovered() { self.tip(Tip::of(i.get().name.clone(), "Click to ask for it.").at(b)) }
                    if a.clicked() { self.sound("press"); t.item = Some(*i); t.price = i.get().value.to_string(); t.count = t.count.max(1) } }
            if let Some(i) = t.item { self.fit(&p, Rect::from_min_max(pos2(x, f.top() + 34.0), pos2(f.right(), f.top() + 54.0)), L, format!("Ask for: {}", i.get().name), SMALL_STRONG, AMBER); }
        }
        let y = f.bottom() - 40.0;
        let y0 = y - 4.0;
        self.text(&p, pos2(f.left(), y0 + 20.0), L, "Count", SMALL, DIM);
        let top = held.as_ref().map_or(999, |h| h.count);
        self.count(ui, "new count", rect(f.left() + 44.0, y0 + 4.0, 150.0, 32.0), &mut t.count, top);
        self.text(&p, pos2(f.left() + 208.0, y0 + 20.0), L, "Price each", SMALL, DIM);
        self.seek(ui, "price", rect(f.left() + 278.0, y0 + 3.0, 80.0, 34.0), &mut t.price, "", 7);
        t.price.retain(|c| c.is_ascii_digit());
        let each = price(&t.price);
        let all = each.map(|e| e.saturating_mul(u32::from(t.count)));
        let (word, ready) = match (&held, t.item) { (Some(_), _) => (all.map_or("Leave it".into(), |a| format!("Sell for {}", thousands(paid(a)))), all.is_some()), (None, Some(_)) => (all.map_or("Ask".into(), |a| format!("Ask, pay {}", thousands(a))), all.is_some_and(|a| a <= me.cells)), _ => ("Choose a thing".into(), false) };
        let b = rect(f.left() + 370.0, y0, f.right() - f.left() - 370.0, 40.0);
        if self.button(ui, "place", b, &word, if ready { Key::Main } else { Key::Off }) {
            let price = each.unwrap_or(1);
            self.sound("coin");
            match (t.place, t.item) { (Some(at), _) => self.tell(Up::Stalls(Market::Offer { at, count: t.count, price })), (None, Some(item)) => self.tell(Up::Stalls(Market::Ask { item, count: t.count, price })), _ => {} }
            (t.place, t.item, t.count) = (None, None, 1);
            t.price.clear();
        }
        // What is out.
        self.nine(&p, "inset", c.0);
        let rows: Vec<(&Offer, bool)> = mine.rows.iter().map(|o| (o, false)).chain(mine.asks.iter().map(|o| (o, true))).collect();
        self.scroll(ui, "own", c.0.shrink(9.0), |k, ui, r| {
            let p = ui.painter().clone();
            for (n, (o, ask)) in rows.iter().enumerate() {
                let row = rect(r.left(), r.top() + n as f32 * 44.0, r.width(), 42.0);
                if n % 2 == 0 { p.rect_filled(row, 1, Color32::from_black_alpha(40)); }
                let icon = rect(row.left() + 2.0, row.top() + 1.0, 40.0, 40.0);
                let a = k.slot(ui, ("out", o.id), icon, Some(&o.thing), "");
                if a.hovered() { k.thing_tip(&o.thing, icon, &[]) }
                k.text(&p, pos2(row.left() + 52.0, row.center().y), L, if *ask { "Asking" } else { "Selling" }, SMALL, if *ask { BLUE } else { DIM });
                k.fit(&p, Rect::from_min_max(pos2(row.left() + 104.0, row.top()), pos2(row.right() - 260.0, row.bottom())), L, o.thing.name(), BODY, quality(o.thing.quality));
                k.cells(&p, pos2(row.right() - 176.0, row.center().y), o.price);
                k.text(&p, pos2(row.right() - 108.0, row.center().y), R, left(o.left), SMALL_FIGURE, DIM);
                if k.button(ui, ("cancel", o.id), rect(row.right() - 94.0, row.top() + 5.0, 90.0, 32.0), "Take back", Key::Usual) { k.tell(Up::Stalls(Market::Cancel { id: o.id })) }
            }
            if rows.is_empty() { k.para(&p, r.min + vec2(8.0, 6.0), r.width() - 16.0, format!("You have nothing on the stalls. They sell while you sleep, and keep {}%.", FEE * 100.0), BODY, DIM); }
            rows.len() as f32 * 44.0
        });
        if fetch { self.open(s, Panel::Bag) }
    }

    // The Intake.

    pub fn intake(&mut self, ui: &mut Ui, s: &mut State, r: Rect) {
        let (Some(me), Some(i)) = (self.view.me.as_deref(), self.view.intake.as_ref()) else { return };
        let p = ui.painter().clone();
        let mut c = Cut(r);
        let head = c.top(74.0);
        self.text(&p, head.left_top(), LT, format!("Container {}", i.number), Type(Face::Label, 28.0), INK);
        self.text(&p, head.left_top() + vec2(0.0, 36.0), LT, "A hundred people wake when all of it is here.", SMALL, DIM);
        self.text(&p, head.right_top() + vec2(0.0, 2.0), RT, thousands(i.people), Type(Face::Figures, 26.0), TEAL);
        self.text(&p, head.right_top() + vec2(0.0, 36.0), RT, "awake so far", SMALL, DIM);
        let bar = c.top(20.0);
        self.bar(&p, "bar_charge", bar, i.done);
        self.over_world(&p, bar.center(), C, format!("{}%", (i.done * 100.0).floor()), TINY, INK);
        c.top(12.0);
        let foot = c.bottom(84.0);
        self.nine(&p, "inset", c.0);
        self.scroll(ui, "needs", c.0.shrink(10.0), |k, ui, r| {
            let p = ui.painter().clone();
            for (n, (item, given, asked)) in i.needs.iter().enumerate() {
                let row = rect(r.left(), r.top() + n as f32 * 56.0, r.width(), 54.0);
                if n % 2 == 0 { p.rect_filled(row, 1, Color32::from_black_alpha(40)); }
                let icon = rect(row.left() + 2.0, row.top() + 2.0, 50.0, 50.0);
                let t = Stack::new(*item, 1);
                let a = k.slot(ui, ("need", n), icon, Some(&t), "");
                if a.hovered() { k.thing_tip(&t, icon, &[]) }
                let left = asked.saturating_sub(*given);
                k.fit(&p, rect(row.left() + 62.0, row.top() + 6.0, row.width() - 280.0, 22.0), L, item.get().name.clone(), STRONG, if left == 0 { GREEN } else { INK });
                k.gauge(&p, rect(row.left() + 62.0, row.top() + 36.0, row.width() - 290.0, 7.0), *given as f32 / (*asked).max(1) as f32, if left == 0 { GREEN } else { TEAL });
                k.text(&p, pos2(row.right() - 134.0, row.top() + 17.0), R, format!("{} of {}", thousands(*given), thousands(*asked)), SMALL_FIGURE, DIM);
                let mine = me.holds(*item);
                k.text(&p, pos2(row.right() - 134.0, row.top() + 38.0), R, format!("you have {}", thousands(mine)), SMALL, if mine > 0 { AMBER } else { FAINT });
                let give = mine.min(left).min(u32::from(u16::MAX)) as u16;
                if left == 0 { k.text(&p, pos2(row.right() - 62.0, row.center().y), C, "enough", SMALL, GREEN); } else if k.button(ui, ("give", n), rect(row.right() - 122.0, row.top() + 10.0, 116.0, 34.0), &if give > 0 { format!("Give {give}") } else { "Give".into() }, if give > 0 { Key::Main } else { Key::Off }) { k.sound("place"); k.tell(Up::Supply { item: *item, count: give }) }
            }
            i.needs.len() as f32 * 56.0
        });
        let foot = Rect::from_min_max(foot.min + vec2(0.0, 10.0), foot.max);
        let best = if self.view.alone.is_some() { &[][..] } else { self.text(&p, foot.left_top() + vec2(0.0, 2.0), LT, "Who carried most", LABEL, DIM); &i.best[..] };
        for (n, (who, points)) in best.iter().take(4).enumerate() {
            let x = foot.left() + (n % 2) as f32 * foot.width() * 0.36;
            let y = foot.top() + 34.0 + (n / 2) as f32 * 22.0;
            self.text(&p, pos2(x, y), L, format!("{}. {who}", n + 1), SMALL, if *who == me.name { AMBER } else { INK });
            self.text(&p, pos2(x + foot.width() * 0.32, y), R, thousands(*points), SMALL_FIGURE, DIM);
        }
        self.text(&p, foot.right_top() + vec2(0.0, 2.0), RT, "Your part", LABEL, DIM);
        self.text(&p, foot.right_top() + vec2(0.0, 28.0), RT, thousands(i.mine), Type(Face::Figures, 28.0), AMBER);
        let _ = s;
    }

    // Trades and stations.

    pub fn trades(&mut self, ui: &mut Ui, s: &mut State, station: Option<rules::content::StationId>, r: Rect) {
        let Some(me) = self.view.me.as_deref() else { return };
        let p = ui.painter().clone();
        let b = &mut s.bench;
        let mut c = Cut(r);
        let trades: Vec<TradeId> = TradeId::all().collect();
        let row = c.top(76.0);
        let w = (row.width() + 6.0) / trades.len().max(1) as f32;
        let here = |t: TradeId| station.is_none_or(|st| content().recipes.iter().any(|x| x.station == st && x.trade == t));
        for (i, &t) in trades.iter().enumerate() {
            let at = rect(row.left() + i as f32 * w, row.top(), w - 6.0, 70.0);
            let a = self.spot(ui, ("trade", &t.get().id), at);
            let (on, live) = (b.trade == Some(t), here(t));
            self.nine(&p, if on { "slot_hover" } else { "slot" }, at);
            let level = econ::make::level(me, t);
            let icon = Rect::from_center_size(at.center_top() + vec2(0.0, 25.0), Vec2::splat(38.0));
            if !self.art.icon(&p, &t.get().icon, icon, if live { Color32::WHITE } else { Color32::from_gray(80) }) { self.text(&p, icon.center(), C, &t.get().name[..2], HEAD, if live { DIM } else { fade(FAINT, 0.5) }); }
            self.fit(&p, Rect::from_center_size(at.center_bottom() - vec2(0.0, 17.0), vec2(at.width() - 8.0, 16.0)), C, t.get().name.clone(), TINY, if on { AMBER } else if live { INK } else { FAINT });
            self.text(&p, at.right_top() + vec2(-9.0, 6.0), RT, level.to_string(), SMALL_FIGURE, AMBER);
            let mut xp = me.trades.get(&t).copied().unwrap_or(0);
            for l in 1..level { xp = xp.saturating_sub(numbers::trade_need(l)) }
            let need = numbers::trade_need(level);
            self.gauge(&p, rect(at.left() + 9.0, at.bottom() - 10.0, at.width() - 18.0, 3.0), if level >= numbers::TOP_TRADE { 1.0 } else { xp as f32 / need as f32 }, AMBER);
            if a.hovered() { self.tip(Tip::of(t.get().name.clone(), t.get().note.clone()).pair(format!("Level {level}"), if level >= numbers::TOP_TRADE { "highest level".into() } else { format!("{} of {}", thousands(xp), thousands(need)) }, INK).at(at)) }
            if a.clicked() { self.sound("tab"); b.trade = if on { None } else { Some(t) } }
        }
        let line = c.top(38.0);
        self.seek(ui, "find", rect(line.left(), line.top(), 180.0, 34.0), &mut b.search, "Search", 24);
        if self.switch(ui, "can", rect(line.left() + 196.0, line.top(), 190.0, 34.0), "What I can make", b.can) { b.can = !b.can }
        self.text(&p, pos2(line.right(), line.top() + 17.0), R, station.map_or("Recipes of every station".to_string(), |s| s.get().name.clone()), if station.is_some() { STRONG } else { SMALL }, if station.is_some() { INK } else { FAINT });
        c.top(4.0);
        let mut list: Vec<RecipeId> = RecipeId::all().filter(|x| { let k = x.get(); station.is_none_or(|s| s == k.station) && b.trade.is_none_or(|t| t == k.trade) && found(&k.gives.0.get().name, &b.search) && (!b.can || econ::make::most(me, *x) > 0 && econ::make::level(me, k.trade) >= k.level) }).collect();
        list.sort_by_key(|x| (x.get().level, x.get().gives.0.get().name.clone()));
        if b.recipe.is_none_or(|x| !list.contains(&x)) { b.recipe = list.first().copied(); b.count = 1; b.back.clear() }
        let left = c.left(r.width() * 0.45);
        c.left_gap(10.0);
        self.nine(&p, "inset", left);
        self.scroll(ui, "recipes", left.shrink(9.0), |k, ui, r| {
            let p = ui.painter().clone();
            for (n, &x) in list.iter().enumerate() {
                let row = rect(r.left(), r.top() + n as f32 * 40.0, r.width(), 38.0);
                if !ui.is_rect_visible(row) { continue }
                let a = k.spot(ui, ("recipe", &x.get().id), row);
                let (rec, on) = (x.get(), b.recipe == Some(x));
                let (most, known) = (econ::make::most(me, x), econ::make::level(me, rec.trade) >= rec.level);
                if on { p.rect_filled(row, 2, Color32::from_rgba_unmultiplied(232, 169, 58, 34)); p.rect_filled(rect(row.left(), row.top(), 3.0, row.height()), 0, AMBER); } else if a.hovered() { p.rect_filled(row, 2, Color32::from_white_alpha(14)); }
                k.thing_icon(&p, rec.gives.0, rect(row.left() + 7.0, row.top() + 2.0, 34.0, 34.0), if known { Color32::WHITE } else { Color32::from_gray(84) });
                k.fit(&p, Rect::from_min_max(pos2(row.left() + 48.0, row.top()), pos2(row.right() - 44.0, row.bottom())), L, many(&rec.gives.0.get().name, rec.gives.1), BODY, if known { INK } else { FAINT });
                if !known { k.text(&p, pos2(row.right() - 6.0, row.center().y), R, format!("lv {}", rec.level), SMALL, RED); } else if most > 0 { k.text(&p, pos2(row.right() - 6.0, row.center().y), R, format!("×{most}"), SMALL_FIGURE, GREEN); }
                if a.clicked() { k.sound("press"); b.recipe = Some(x); b.count = 1; b.back.clear() }
            }
            if list.is_empty() { k.para(&p, r.min + vec2(6.0, 6.0), r.width() - 12.0, if b.can { "You do not carry enough for anything here." } else { "Nothing by that name." }, BODY, DIM); }
            list.len() as f32 * 40.0
        });
        let d = c.0;
        self.nine(&p, "panel_dark", d);
        let Some(x) = b.recipe else { return };
        let rec = x.get();
        let i = d.shrink(16.0);
        let level = econ::make::level(me, rec.trade);
        let made = Stack::new(rec.gives.0, rec.gives.1);
        let icon = rect(i.left(), i.top(), 64.0, 64.0);
        let a = self.slot(ui, "made", icon, Some(&made), "");
        if a.hovered() { self.thing_tip(&made, icon, &[]) }
        self.para(&p, pos2(icon.right() + 12.0, i.top() - 2.0), i.width() - 76.0, many(&rec.gives.0.get().name, rec.gives.1), HEAD, INK);
        self.fit(&p, rect(icon.right() + 12.0, i.top() + 46.0, i.width() - 76.0, 20.0), L, format!("{}, level {}, {} s", rec.trade.get().name, rec.level, short(econ::make::seconds(me, x))), SMALL, if level >= rec.level { DIM } else { RED });
        let mut y = i.top() + 76.0;
        self.heading(&p, rect(i.left(), y, i.width(), 22.0), "Takes");
        if let Some(from) = b.back.last().copied() {
            let name = from.get().gives.0.get().name.clone();
            if self.link(ui, "back", pos2(i.right(), y + 10.0), R, &format!("Back to {}", name.to_lowercase()), SMALL_STRONG, AMBER) { self.sound("tab"); b.back.pop(); b.recipe = Some(from); b.count = 1 }
        }
        y += 27.0;
        // Many parts stand closer.
        let tall = ((i.bottom() - 74.0 - y) / rec.takes.len().max(1) as f32).clamp(20.0, 35.0);
        for (n, part) in rec.takes.iter().enumerate() {
            // While a series runs, what is still to be made counts.
            let times = self.view.work.filter(|w| w.what.left > 0 && w.what.recipe == x).map_or(b.count.max(1), |w| w.what.left);
            let (have, need) = (me.holds(part.0), u32::from(part.1) * u32::from(times));
            let row = rect(i.left(), y, i.width(), tall - 1.0);
            self.thing_icon(&p, part.0, Rect::from_center_size(row.left_center() + vec2(16.0, 0.0), Vec2::splat(tall - 3.0)), Color32::WHITE);
            self.fit(&p, Rect::from_min_max(pos2(row.left() + 40.0, row.top()), pos2(row.right() - 72.0, row.bottom())), L, part.0.get().name.clone(), if tall < 28.0 { SMALL } else { BODY }, if have >= need { INK } else { DIM });
            self.text(&p, row.right_center(), R, format!("{} / {need}", thousands(have)), if tall < 28.0 { SMALL_FIGURE } else { FIGURE }, if have >= need { GREEN } else { RED });
            let a = self.spot(ui, ("takes", n), row);
            if a.hovered() { let from = source(part.0); self.thing_tip(&Stack::new(part.0, 1), row, &from) }
            // A part that can be made here leads to its own recipe.
            if a.clicked() { if let Some(way) = RecipeId::all().find(|w| w.get().gives.0 == part.0 && station.is_none_or(|s| s == w.get().station)) { self.sound("tab"); b.search.clear(); b.trade = None; b.can = false; b.back.push(x); b.recipe = Some(way); b.count = 1 } }
            y += tall;
        }
        // What is not needed for making it gives way in a low panel.
        let end = i.bottom() - 70.0;
        // Whether it pays, by the exchange of this hold as one last saw it.
        if self.view.rates_of == Some(me.map) {
            let rate = |i: ItemId| self.view.rates.iter().find(|x| x.item == i);
            let times = u32::from(b.count.max(1));
            let parts: Option<u32> = rec.takes.iter().map(|t| rate(t.0).map(|x| x.buy * u32::from(t.1) * times)).sum();
            let made = u32::from(rec.gives.1.max(1)) * times;
            let sells = rate(rec.gives.0).map(|x| x.sell * made);
            if y + 24.0 < end && let (Some(parts), Some(sells)) = (parts, sells) {
                y += 2.0;
                self.fit(&p, rect(i.left(), y, i.width(), 20.0), L, format!("At the exchange: parts {}, sells for {}", thousands(parts), thousands(sells)), SMALL, if sells > parts { GREEN } else { DIM });
                y += 24.0;
            } else if y + 44.0 < end && sells.is_none() && !rec.gives.0.get().bound {
                // What the exchange does not take goes to the stalls or to a shop. The stalls propose the worth.
                let one = Stack::new(rec.gives.0, 1);
                let (stalls, shop) = ((econ::make::value(&one).ceil() as u32).max(1) * made, econ::market::shop_pays(&one, 1) * made);
                y += 2.0;
                if let Some(parts) = parts { self.fit(&p, rect(i.left(), y, i.width(), 20.0), L, format!("At the exchange: parts {}", thousands(parts)), SMALL, DIM); y += 20.0 }
                let kind = if numbers::slot_of(rec.gives.0.get().kind).is_some() { "A plain one" } else { "Worth" };
                self.fit(&p, rect(i.left(), y, i.width(), 20.0), L, format!("{kind}: about {} at the stalls, {} in a shop", thousands(stalls), thousands(shop)), SMALL, if parts.is_some_and(|x| stalls > x) { GREEN } else { DIM });
                y += 24.0;
            }
        }
        if numbers::slot_of(rec.gives.0.get().kind).is_some() && level >= rec.level {
            y += 4.0;
            self.heading(&p, rect(i.left(), y, i.width(), 22.0), "How it may turn out");
            let odds = econ::make::odds(level - rec.level);
            let bar = rect(i.left(), y + 27.0, i.width(), 8.0);
            let mut x0 = bar.left();
            for (q, o) in [Quality::Scrap, Quality::Plain, Quality::Sound, Quality::Fine, Quality::Master].into_iter().zip(odds) {
                let w = bar.width() * o;
                p.rect_filled(rect(x0, bar.top(), (w - 1.0).max(0.5), bar.height()), 0, mix(quality(q), DARK, 0.15));
                if o >= 0.12 { self.text(&p, pos2(x0 + w / 2.0, bar.bottom() + 11.0), C, format!("{}%", (o * 100.0).round()), TINY, quality(q)); }
                x0 += w;
            }
            y += 62.0;
        }
        if y + 48.0 < end {
            y += 4.0;
            self.heading(&p, rect(i.left(), y, i.width(), 22.0), "What it does");
            y += 26.0;
            for (s, c) in does(rec.gives.0, me) { if y + 20.0 > end { break } self.fit(&p, rect(i.left(), y, i.width(), 20.0), L, s, SMALL, c); y += 20.0 }
            let note = self.galley(rec.gives.0.get().note.clone(), NOTE, i.width());
            if y + 6.0 + note.size().y < end { self.para(&p, pos2(i.left(), y + 6.0), i.width(), rec.gives.0.get().note.clone(), NOTE, DIM); }
        }
        let most = econ::make::most(me, x);
        let foot = rect(i.left(), i.bottom() - 40.0, i.width(), 40.0);
        if let Some(w) = self.view.work.filter(|w| w.what.left > 0) {
            let done = (w.age(self.now) / w.what.seconds.max(0.1)).min(1.0);
            let bar = rect(foot.left(), foot.top() - 28.0, foot.width(), 20.0);
            self.bar(&p, "bar_xp", bar, done);
            self.over_world(&p, bar.center(), C, format!("{}, {} left", w.what.recipe.get().gives.0.get().name, w.what.left), TINY, INK);
            if self.button(ui, "halt", foot, "Stop", Key::Usual) { self.tell(Up::Halt) }
            return;
        }
        // The world lets one work within 2.9 m, however the panel was opened.
        let at_hand = self.view.things.iter().any(|t| matches!(&t.what, Intro::Station { station } if *station == rec.station) && rules::dist(t.at[0], t.at[1], self.view.at[0], self.view.at[1]) < 2.9);
        if station != Some(rec.station) && !(station.is_none() && at_hand) {
            let near = rules::content::MapId::all().filter(|m| m.get().kind == rules::content::MapKind::Hold && holds_station(self.view, *m, rec.station)).map(|m| m.get().name.clone()).collect::<Vec<_>>().join(", ");
            let at = one(&rec.station.get().name.to_lowercase());
            let s = if near.is_empty() { format!("Made at {at}.") } else { format!("Made at {at}: {near}.") };
            self.para(&p, foot.min + vec2(0.0, 4.0), foot.width(), s, SMALL, AMBER);
            return;
        }
        let top = most.max(1);
        self.count(ui, "times", rect(foot.left(), foot.top() + 4.0, 118.0, 32.0), &mut b.count, top);
        let may = econ::make::may_craft(me, x, rec.station);
        let word = format!("Make{}", if b.count > 1 { format!(" {}", b.count * rec.gives.1.max(1)) } else { String::new() });
        if self.button(ui, "all", rect(foot.left() + 122.0, foot.top() + 4.0, 46.0, 32.0), "All", if most > 1 { Key::Usual } else { Key::Off }) { b.count = most }
        if self.button(ui, "make", Rect::from_min_max(pos2(foot.left() + 174.0, foot.top()), foot.max), &word, if may.is_ok() { Key::Main } else { Key::Off }) { self.sound("craft"); self.tell(Up::Craft { recipe: x, count: b.count }) }
        if let Err(mut why) = may {
            // The rule names the first thing it misses only.
            if rec.takes.iter().filter(|t| me.holds(t.0) < u32::from(t.1)).count() > 1 && why.ends_with(" short.") { why = "You are short of what is red above.".into() }
            self.fit(&p, rect(foot.left(), foot.top() - 24.0, foot.width(), 20.0), L, why, SMALL, RED);
        }
    }
}

/// What an answer leads to, now or further on in the talk: something new, or the end of a step. `hub` is where one goes who refuses.
fn behind(me: &Character, npc: NpcId, says: &[String], answer: &str, now: u64) -> Option<Mark> {
    let talk = &npc.get().talk;
    // Whoever comes back to `hub` hears one of the short lines there.
    let back = matches!(says, [line] if npc.get().again.contains(line));
    let here = talk.iter().position(|p| (p.says == says || back && p.id == "hub") && p.answers.iter().any(|a| a.text == answer))?;
    let (mut todo, mut seen, mut best) = (talk[here].answers.iter().filter(|a| a.text == answer).collect::<Vec<_>>(), vec![here], None);
    while let Some(a) = todo.pop() {
        for d in &a.deeds {
            best = best.max(match d {
                Deed::Advance(q) if econ::tale::progress(me, *q).is_some_and(|(g, ..)| matches!(g, Goal::Talk(n) if *n == npc)) => Some(Mark::Ends),
                Deed::Start(q) if q.get().level <= me.level + 3 && econ::tale::can_start(me, *q, now) => Some(Mark::News),
                _ => None,
            });
        }
        if let Some(p) = a.to.as_ref().filter(|to| *to != "hub").and_then(|to| talk.iter().position(|p| p.id == *to)).filter(|p| !seen.contains(p)) { seen.push(p); todo.extend(&talk[p].answers) }
    }
    best
}
/// Whether somebody has a new errand now, and whether it is one of the story.
pub fn calls(me: &Character, npc: NpcId, now: u64) -> Option<bool> {
    if econ::tale::mark(me, npc, now) != Some(Mark::News) { return None }
    // Only pages that a talk could reach now: the same person may carry on a later part of the story too.
    let talk = &npc.get().talk;
    let holds = |w: &[When]| w.iter().all(|w| econ::tale::holds(me, w, now));
    let led = |id: &str| talk.iter().flat_map(|p| &p.answers).any(|a| a.to.as_deref() == Some(id));
    let mut todo: Vec<usize> = (0..talk.len()).filter(|&i| if talk[i].when.is_empty() { talk[i].id == "hub" || !led(&talk[i].id) } else { holds(&talk[i].when) }).collect();
    let mut n = 0;
    while n < todo.len() {
        for a in talk[todo[n]].answers.iter().filter(|a| holds(&a.when)) {
            if a.deeds.iter().any(|d| matches!(d, Deed::Start(q) if q.get().act != "work" && q.get().level <= me.level + 3 && econ::tale::can_start(me, *q, now))) { return Some(true) }
            if let Some(to) = talk.iter().position(|p| a.to.as_ref() == Some(&p.id)).filter(|i| !todo.contains(i)) { todo.push(to) }
        }
        n += 1;
    }
    Some(false)
}

/// Where a thing comes from, as far as the content tells.
fn source(i: ItemId) -> Vec<(String, Color32)> {
    let c = content();
    let mut out = vec![];
    if let Some(r) = c.recipes.iter().find(|r| r.gives.0 == i) { out.push((format!("{} {} at {}", r.trade.get().name, r.level, one(&r.station.get().name.to_lowercase())), DIM)) }
    let nodes: Vec<&str> = c.nodes.iter().filter(|n| n.loot.get().rolls.iter().any(|r| r.item == Some(i))).map(|n| n.name.as_str()).take(2).collect();
    if !nodes.is_empty() { out.push((format!("From: {}", nodes.join(", ").to_lowercase()), DIM)) }
    let beasts: Vec<&str> = c.monsters.iter().filter(|m| m.loot.get().rolls.iter().any(|r| r.item == Some(i))).map(|m| m.name.as_str()).take(3).collect();
    if !beasts.is_empty() { out.push((format!("Carried by: {}", beasts.join(", ").to_lowercase()), DIM)) }
    out
}
/// The map at hand says it for certain. For the others there is the table of the design.
fn holds_station(view: &View, m: rules::content::MapId, s: rules::content::StationId) -> bool {
    if let Some(map) = view.map.as_ref().filter(|x| x.id == m) { return map.stations.iter().any(|x| x.0 == s) }
    let list: &[&str] = match &*m.get().id { "halfway" => &["workbench", "stove", "furnace", "anvil"], "tether" => &["workbench", "stove", "still", "loom", "cold_bench"], "relay" => &["workbench", "stove", "bench_fine"], _ => &[] };
    list.contains(&&*s.get().id)
}
fn left(hours: f32) -> String { if hours >= 48.0 { format!("{} days", (hours / 24.0).round()) } else if hours >= 1.0 { format!("{} h", hours.round()) } else { format!("{} min", (hours * 60.0).round().max(1.0)) } }

/// The panel that a desk opens.
pub fn desk(d: Desk) -> Panel {
    match d { Desk::Shop => Panel::Shop, Desk::Exchange => Panel::Exchange, Desk::Stalls => Panel::Stalls, Desk::Stash => Panel::Stash, Desk::Intake => Panel::Intake, Desk::Repair => Panel::Mend, Desk::Respec => Panel::Respec, Desk::Board => Panel::Board }
}
/// Who gives a job.
fn giver(q: QuestId) -> Option<NpcId> {
    use rules::content::Deed;
    NpcId::all().find(|n| n.get().talk.iter().flat_map(|p| &p.answers).flat_map(|a| &a.deeds).any(|d| matches!(d, Deed::Start(s) if *s == q)))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_short_greeting_keeps_the_mark_of_new_work() {
        rules::content();
        let marisol = NpcId::of("marisol");
        let mut me = Character::new("Marrow".into(), rules::content::ClassId::of("warden"), 0, rules::content::MapId::of("halfway"), [40.0, 40.0]);
        me.level = 9;
        let page = |id: &str| marisol.get().talk.iter().find(|p| p.id == id).unwrap();
        let sign = |says: &[String], answer: &str| behind(&me, marisol, says, answer, 0);
        let work = &page("hub").answers.iter().find(|a| a.to.as_deref() == Some("kilos")).unwrap().text;
        for says in [page("hub").says.clone(), vec![marisol.get().again[0].clone()]] { assert_eq!(sign(&says, work), Some(Mark::News), "{says:?}") }
        assert_eq!(sign(&page("kilos").says, "Not today."), None);
    }
}

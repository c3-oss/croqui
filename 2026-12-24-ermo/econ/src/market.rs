//! Shops, exchanges and stalls. Things and cells only change hands here.

use crate::{Res, attempt, bag, is_hand, make, no, pay};
use rules::Character;
use rules::content::{Good, ItemId, ItemKind, MapId, NpcId, Quality, content};
use rules::numbers::{self, FEE, HAND_FEE};
use rules::person::Stack;
use rules::wire::{Offer, Place, Rate};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, VecDeque};

/// Something bought or sold: how many and for how much in all.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Deal { pub item: ItemId, pub count: u16, pub cells: u32, /** The handling charge in it, which only a hand pays at an exchange. */ pub charge: u32 }

fn earn(c: &mut Character, cells: u32) -> Res { match c.cells.checked_add(cells) { Some(n) => { c.cells = n; Ok(()) } None => no("You cannot carry more cells.") } }

// Shops.

/// What a person with a shop asks for one.
pub fn shop_price(item: ItemId) -> u32 { (item.get().value as f32 * 1.4).ceil().max(1.0) as u32 }

/// What a shop pays for some of a thing: a tenth of the worth of gear and at least a cell, three tenths of anything else. Less than the exchange.
pub fn shop_pays(thing: &Stack, count: u16) -> u32 {
    let (gear, count) = (numbers::slot_of(thing.item.get().kind).is_some(), count.min(thing.count));
    let cells = (make::value(thing) * if gear { 0.1 } else { 0.3 } * f32::from(count)) as u32;
    if gear && thing.item.get().value > 0 { cells.max(u32::from(count)) } else { cells }
}

pub fn shop_buy(c: &mut Character, npc: NpcId, item: ItemId, count: u16) -> Res<Deal> {
    if !npc.get().sells.contains(&item) { return no("I don't carry that.") }
    if count == 0 { return no("Not even one?") }
    let Some(cells) = shop_price(item).checked_mul(u32::from(count)) else { return no("Nobody has that many cells.") };
    attempt(c, |c| { pay(c, cells)?; bag::give_all(c, vec![Stack::new(item, count)]) })?;
    Ok(Deal { item, count, cells, charge: 0 })
}

/// Sells from the bag to whoever keeps a shop. What is sold is gone.
pub fn shop_sell(c: &mut Character, at: Place, count: u16) -> Res<Deal> {
    let thing = for_sale(c, at)?;
    let (item, count) = (thing.item, count.min(thing.count));
    let cells = shop_pays(thing, count);
    if count > 0 && cells == 0 { return no("That is not worth a cell. Bring more.") }
    attempt(c, |c| { bag::take(c, at, count)?; earn(c, cells) })?;
    Ok(Deal { item, count, cells, charge: 0 })
}

fn for_sale(c: &Character, at: Place) -> Res<&Stack> {
    let Some(thing) = bag::look(c, at) else { return no("There is nothing there.") };
    match at { Place::Bag(_) => {} Place::Worn(_) => return no("Take it off first."), Place::Stash(_) => return no("Take it out first.") }
    bag::may_part(thing)?;
    Ok(thing)
}

// The exchange.

/// Part of an hour between two looks at the prices, and how many looks are kept.
const SLICE: f32 = 1.0 / 12.0;
const LOOKS: usize = 13;
/// Hours that may pass at once.
const LONGEST: f32 = 24.0 * 14.0;
/// More cells than all there are.
const RICHES: u64 = 1 << 50;
/// Share of the distance to the fair stock that the road evens out in an hour.
const ROAD: f32 = 0.45;

/// The exchange of one hold.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Exchange {
    pub map: MapId,
    pub shelves: Vec<Shelf>,
    /// Hours left in which it keeps no share.
    #[serde(default)] pub cheer: f32,
    /// Cells it took in, less those it paid.
    #[serde(default)] pub till: i64,
    #[serde(default)] clock: f32,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Shelf { pub item: ItemId, pub stock: u32, #[serde(default)] part: f32, /** Prices, the oldest from an hour ago. */ #[serde(default)] was: VecDeque<f32> }

fn goods(map: MapId) -> impl Iterator<Item = &'static Good> { content().exchanges.iter().filter(move |e| e.map == map).flat_map(|e| &e.goods) }
fn good(map: MapId, item: ItemId) -> Option<&'static Good> { goods(map).find(|g| g.item == item) }
/// Stock between which what the hold makes and uses moves it, and the most it takes.
fn bounds(g: &Good) -> (f32, f32, u32) { let f = g.fair.max(1) as f32; (f * 0.15, f * 3.0, g.fair.saturating_mul(6).saturating_add(20)) }

impl Shelf {
    fn new(g: &Good) -> Shelf {
        let (low, high, _) = bounds(g);
        Shelf { item: g.item, stock: (g.fair as f32 + (g.makes - g.uses) / ROAD).clamp(low, high).round() as u32, part: 0.0, was: VecDeque::new() }
    }
    fn price(&self, stock: u32, fair: u32) -> f64 { f64::from(numbers::price(self.item.get().value, stock as f32, fair)) }
}

impl Exchange {
    /// Opens the exchange of a hold as if it had always been there. `None` where there is none.
    pub fn open(map: MapId) -> Option<Exchange> {
        let mut e = Exchange { map, shelves: vec![], cheer: 0.0, till: 0, clock: 0.0 };
        e.renew();
        (!e.shelves.is_empty()).then_some(e)
    }

    /// Fits a saved exchange to the goods it deals in today, and its numbers into their limits.
    pub fn renew(&mut self) {
        let (map, mut seen) = (self.map, vec![]);
        self.shelves.retain_mut(|s| {
            let Some(g) = good(map, s.item).filter(|_| !seen.contains(&s.item)) else { return false };
            seen.push(s.item);
            s.stock = s.stock.min(bounds(g).2);
            if !(0.0..1.0).contains(&s.part) { s.part = 0.0 }
            s.was.retain(|p| p.is_finite() && *p >= 0.0);
            true
        });
        if !(0.0..=24.0).contains(&self.cheer) { self.cheer = 0.0 }
        if !(0.0..SLICE).contains(&self.clock) { self.clock = 0.0 }
        self.till = self.till.clamp(-(RICHES as i64), RICHES as i64);
        for g in goods(map) { if !self.shelves.iter().any(|s| s.item == g.item) { self.shelves.push(Shelf::new(g)) } }
    }

    /// Share that comes on top of what one buys, or off what one sells. Nothing spares a hand the handling charge.
    fn fee(&self, buy: bool, hand: bool) -> f64 { if buy && hand { f64::from(HAND_FEE) } else if self.cheer > 0.0 { 0.0 } else { f64::from(FEE) } }
    fn shelf(&self, item: ItemId) -> Option<(&Shelf, &'static Good)> { self.shelves.iter().find(|s| s.item == item).zip(good(self.map, item)) }

    /// Worth of some of a good before any share, each unit at its own price along the curve.
    fn sum(&self, item: ItemId, count: u16, buy: bool) -> Option<f64> {
        let (s, g) = self.shelf(item)?;
        let n = u32::from(count);
        if buy && s.stock < n { return None }
        Some((0..n).map(|i| s.price(if buy { s.stock - 1 - i } else { s.stock + i }, g.fair)).sum())
    }

    /// Cells that some of a good costs or brings, for a person or for a hand. `None` when it does not deal in it or has too few.
    pub fn quote(&self, item: ItemId, count: u16, buy: bool, hand: bool) -> Option<u32> {
        let (sum, fee) = (self.sum(item, count, buy)?, self.fee(buy, hand));
        let all = if buy { (sum * (1.0 + fee)).ceil() } else { (sum * (1.0 - fee)).floor() };
        (all <= f64::from(u32::MAX)).then_some(all as u32)
    }

    /// Buys from the exchange or sells to it, all or nothing.
    pub fn trade(&mut self, c: &mut Character, item: ItemId, count: u16, buy: bool) -> Res<Deal> {
        let Some((s, g)) = self.shelf(item) else { return no("They don't deal in that here.") };
        if count == 0 { return no("Not even one?") }
        let stock = s.stock;
        if buy {
            if stock == 0 { return no("They are out of it.") }
            if stock < u32::from(count) { return no(format!("There are only {stock} left.")) }
        } else if stock + u32::from(count) > bounds(g).2 { return no("They have more of that than they can use.") }
        let hand = is_hand(c);
        let Some(cells) = self.quote(item, count, buy, hand) else { return no("Nobody has that many cells.") };
        let charge = if buy && hand { cells - self.sum(item, count, buy).map_or(cells, |s| s.ceil() as u32) } else { 0 };
        if buy {
            attempt(c, |c| { pay(c, cells)?; bag::give_all(c, vec![Stack::new(item, count)]) })?;
        } else {
            if item.get().bound || item.get().kind == ItemKind::Key { return no("That stays with you.") }
            let clean = |s: &Stack| s.extra.is_empty() && s.wear == 0 && s.quality >= Quality::Plain;
            let held: u32 = c.bag.iter().flatten().filter(|s| s.item == item && clean(s)).map(|s| u32::from(s.count)).sum();
            if held < u32::from(count) { return no(if c.holds(item) >= u32::from(count) { "They only take it whole and unused.".to_string() } else { format!("You are {} {} short.", u32::from(count) - held, item.get().name) }) }
            if cells == 0 { return no("That is not worth a cell. Bring more.") }
            attempt(c, |c| { bag::take_some(c, item, u32::from(count), clean)?; earn(c, cells) })?;
        }
        let s = self.shelves.iter_mut().find(|s| s.item == item).expect("it was there a moment ago");
        if buy { s.stock -= u32::from(count); self.till += i64::from(cells) } else { s.stock += u32::from(count); self.till -= i64::from(cells) }
        Ok(Deal { item, count, cells, charge })
    }

    /// Lets time pass: the hold makes and uses, and the road evens out the rest. Returns what came and went.
    pub fn advance(&mut self, hours: f32) -> Vec<(ItemId, i64)> {
        let before: Vec<u32> = self.shelves.iter().map(|s| s.stock).collect();
        let hours = if hours.is_nan() { 0.0 } else { hours.clamp(0.0, LONGEST) };
        self.cheer = (self.cheer - hours).max(0.0);
        self.clock += hours;
        // Counted, because a clock that is far too large does not change when a slice is taken off it.
        for _ in 0..(LONGEST / SLICE) as u32 + 2 {
            if self.clock < SLICE { break }
            self.clock -= SLICE;
            self.slice();
        }
        if !(0.0..SLICE).contains(&self.clock) { self.clock = 0.0 }
        self.shelves.iter().zip(before).filter(|(s, b)| s.stock != *b).map(|(s, b)| (s.item, i64::from(s.stock) - i64::from(b))).collect()
    }

    fn slice(&mut self) {
        for s in &mut self.shelves {
            let Some(g) = good(self.map, s.item) else { continue };
            let (low, high, _) = bounds(g);
            let now = s.stock as f32 + s.part;
            let step = (g.makes - g.uses + (g.fair as f32 - now) * ROAD) * SLICE;
            let next = if step > 0.0 { (now + step).min(high.max(now)) } else { (now + step).max(low.min(now)) }.max(0.0);
            (s.stock, s.part) = (next as u32, next.fract());
            let price = s.price(s.stock, g.fair) as f32;
            s.was.push_back(price);
            while s.was.len() > LOOKS { s.was.pop_front(); }
        }
    }

    /// Every good with the prices that a person or a hand sees at the desk.
    pub fn rows(&self, hand: bool) -> Vec<Rate> {
        self.shelves.iter().filter_map(|s| {
            let g = good(self.map, s.item)?;
            let now = s.price(s.stock, g.fair) as f32;
            let trend = s.was.front().map_or(0.0, |w| if *w > 0.0 { now / w - 1.0 } else { 0.0 });
            let buy = self.quote(s.item, 1, true, hand).unwrap_or_else(|| (f64::from(now) * (1.0 + self.fee(true, hand))).ceil() as u32);
            Some(Rate { item: s.item, stock: s.stock, buy, sell: self.quote(s.item, 1, false, hand).unwrap_or(0), trend })
        }).collect()
    }
}

// Stalls.

/// Seconds that something stays on the stalls.
pub const STAYS: u64 = 72 * 3600;
/// Rows on a page.
pub const PAGE: usize = 20;
/// Offers and asks that one person may have in a hold.
pub const LOTS: usize = 24;
/// Cells that a whole offer may ask for.
pub const DEAREST: u64 = 100_000_000;
const SHARE: u64 = (FEE * 1000.0 + 0.5) as u64;

/// Something on offer, or asked for. What is asked for is paid in advance: `price * thing.count` cells lie with it.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Lot { pub id: u64, pub who: String, pub thing: Stack, pub price: u32, pub until: u64, /** Cells that changed hands here. The share is taken from the sum. */ #[serde(default)] turned: u64, /** Whose it is, for the town. */ #[serde(default)] account: Option<i64>, #[serde(default)] since: u64 }

impl Lot {
    fn total(&self, count: u16) -> u64 { u64::from(self.price) * u64::from(count) }
    fn live(&self, now: u64) -> bool { self.until > now }
    /// Counts a sale in and returns the share that the stalls keep.
    fn share(&mut self, cells: u64) -> u64 { let before = self.turned * SHARE / 1000; self.turned += cells; self.turned * SHARE / 1000 - before }
    fn row(&self, now: u64) -> Offer { Offer { id: self.id, who: self.who.clone(), thing: self.thing.clone(), price: self.price, left: self.until.saturating_sub(now) as f32 / 3600.0 } }
}

/// What waits for someone who was away.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Waiting { pub cells: u64, pub things: Vec<Stack> }

/// The stalls of one hold.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Stalls { next: u64, offers: Vec<Lot>, asks: Vec<Lot>, boxes: BTreeMap<String, Waiting>, /** Cells kept as the share. */ pub kept: u64 }

/// Something changed hands. The other one may want to hear of it.
#[derive(Clone, Debug, PartialEq)]
pub struct Sale { pub seller: String, pub buyer: String, pub item: ItemId, pub count: u16, /** What the buyer paid. */ pub paid: u32, /** What the stalls kept of it. */ pub kept: u32 }

/// What came of an offer or an ask: what was settled at once, and the number of the rest.
#[derive(Clone, Debug, PartialEq)]
pub struct Placed { pub id: Option<u64>, pub sales: Vec<Sale> }

/// Something that nobody wanted in time. It waits in the box of its owner.
#[derive(Clone, Debug, PartialEq)]
pub struct Expired { pub who: String, pub item: ItemId, pub count: u16, pub ask: bool }

/// A page of what is on offer and asked for.
#[derive(Clone, Debug, PartialEq)]
pub struct Looked { pub rows: Vec<Offer>, pub asks: Vec<Offer>, pub page: u16, pub pages: u16 }

/// Whether a thing answers an ask: whole and nearly unused.
pub fn answers(thing: &Stack) -> bool { thing.quality >= Quality::Plain && thing.wear <= 10 }

impl Lot {
    /// Brings the numbers of a saved lot into their limits. `None` when nothing is in it.
    fn mended(mut self, now: u64) -> Option<Lot> {
        make::trim(&mut self.thing);
        self.thing.count = self.thing.count.min(self.thing.item.get().stack.max(1));
        if self.thing.count == 0 { return None }
        self.price = self.price.clamp(1, (DEAREST / u64::from(self.thing.count)) as u32);
        (self.turned, self.until, self.since) = (self.turned.min(DEAREST), self.until.min(now.saturating_add(STAYS)), self.since.min(now));
        Some(self)
    }
}

impl Stalls {
    /// Brings the numbers of saved stalls into their limits.
    pub fn renew(&mut self, now: u64) {
        for lots in [&mut self.offers, &mut self.asks] { *lots = std::mem::take(lots).into_iter().filter_map(|l| l.mended(now)).collect() }
        for w in self.boxes.values_mut() {
            w.cells = w.cells.min(RICHES);
            w.things.retain_mut(|t| { make::trim(t); t.count = t.count.min(t.item.get().stack.max(1)); t.count > 0 });
        }
        self.kept = self.kept.min(RICHES);
        let all = || self.offers.iter().chain(&self.asks).map(|l| l.id);
        self.next = self.next.max(all().max().unwrap_or(0));
        if self.next > RICHES { self.next = 0; for l in self.offers.iter_mut().chain(&mut self.asks) { self.next += 1; l.id = self.next } }
    }

    fn keep(&mut self, who: &str, thing: Stack) {
        let things = &mut self.boxes.entry(who.to_string()).or_default().things;
        let most = thing.item.get().stack.max(1);
        let mut left = thing.count;
        for t in things.iter_mut().filter(|t| t.joins(&thing)) { let n = most.saturating_sub(t.count).min(left); t.count += n; left -= n }
        while left > 0 { let n = left.min(most); left -= n; things.push(Stack { count: n, ..thing.clone() }) }
    }
    fn owe(&mut self, who: &str, cells: u64) { if cells > 0 { self.boxes.entry(who.to_string()).or_default().cells += cells } }
    /// Into the bag, and into the box what does not fit.
    fn hand(&mut self, c: &mut Character, thing: Stack) { if let Some(left) = bag::give(c, thing) { self.keep(&c.name, left) } }
    fn purse(&mut self, c: &mut Character, cells: u64) { let n = cells.min(u64::from(u32::MAX - c.cells)); c.cells += n as u32; self.owe(&c.name, cells - n) }

    fn may_place(&self, who: &str, count: u16, price: u32) -> Res {
        if count == 0 { return no("Not even one?") }
        if price == 0 { return no("Name a price.") }
        if u64::from(price) * u64::from(count) > DEAREST { return no("Nobody has that many cells.") }
        if self.offers.iter().chain(&self.asks).filter(|l| l.who == who).count() >= LOTS { return no("You have enough on the stalls already.") }
        Ok(())
    }
    fn number(&mut self) -> u64 { self.next += 1; self.next }

    /// Leaves a thing from the bag for sale, each at `price`. Whoever asks for it and pays as much gets it at once, at their price.
    pub fn offer(&mut self, c: &mut Character, at: Place, count: u16, price: u32, now: u64) -> Res<Placed> { self.offer_of(None, c, at, count, price, now) }

    /// The same for somebody of a known account. Only from them the town buys.
    pub fn offer_of(&mut self, account: Option<i64>, c: &mut Character, at: Place, count: u16, price: u32, now: u64) -> Res<Placed> {
        let count = count.min(for_sale(c, at)?.count);
        self.may_place(&c.name, count, price)?;
        let mut thing = bag::take(c, at, count)?;
        let mut sales = vec![];
        while thing.count > 0 && answers(&thing) {
            let Some(i) = best(&self.asks, |l| l.live(now) && l.who != c.name && l.thing.item == thing.item && l.price >= price, |l| u64::from(u32::MAX - l.price)) else { break };
            let n = thing.count.min(self.asks[i].thing.count);
            sales.push(self.settle_ask(i, c, Stack { count: n, ..thing.clone() }));
            thing.count -= n;
        }
        if thing.count == 0 { return Ok(Placed { id: None, sales }) }
        let id = self.number();
        self.offers.push(Lot { id, who: c.name.clone(), thing, price, until: now + STAYS, turned: 0, account, since: now });
        Ok(Placed { id: Some(id), sales })
    }

    /// Asks for a thing and leaves the cells. What is on offer for that price or less is bought at once, the cheapest first.
    pub fn ask(&mut self, c: &mut Character, item: ItemId, count: u16, price: u32, now: u64) -> Res<Placed> {
        bag::may_part(&Stack::new(item, 1)).or_else(|_| no("Nobody can sell you that."))?;
        self.may_place(&c.name, count, price)?;
        pay(c, (u64::from(price) * u64::from(count)) as u32)?;
        let (mut left, mut sales) = (count, vec![]);
        while left > 0 {
            let Some(i) = best(&self.offers, |l| l.live(now) && l.who != c.name && l.thing.item == item && l.price <= price && answers(&l.thing), |l| u64::from(l.price)) else { break };
            let n = left.min(self.offers[i].thing.count);
            let back = u64::from(price - self.offers[i].price) * u64::from(n);
            sales.push(self.settle_offer(i, c, n));
            self.purse(c, back);
            left -= n;
        }
        if left == 0 { return Ok(Placed { id: None, sales }) }
        let id = self.number();
        self.asks.push(Lot { id, who: c.name.clone(), thing: Stack::new(item, left), price, until: now + STAYS, turned: 0, account: None, since: now });
        Ok(Placed { id: Some(id), sales })
    }

    /// Hands over part of an offer that is already paid for.
    fn settle_offer(&mut self, i: usize, buyer: &mut Character, n: u16) -> Sale {
        let (sale, thing) = self.take_offer(i, buyer.name.clone(), n);
        self.hand(buyer, thing);
        sale
    }
    /// Takes part of an offer off the stalls and owes the seller for it.
    fn take_offer(&mut self, i: usize, buyer: String, n: u16) -> (Sale, Stack) {
        let lot = &mut self.offers[i];
        let paid = lot.total(n);
        let kept = lot.share(paid);
        let (seller, thing) = (lot.who.clone(), Stack { count: n, ..lot.thing.clone() });
        lot.thing.count -= n;
        if lot.thing.count == 0 { self.offers.remove(i); }
        self.kept += kept;
        self.owe(&seller, paid - kept);
        (Sale { seller, buyer, item: thing.item, count: n, paid: paid as u32, kept: kept as u32 }, thing)
    }

    /// Hands a thing to whoever asked for it and pays the seller out of what lies there.
    fn settle_ask(&mut self, i: usize, seller: &mut Character, thing: Stack) -> Sale {
        let lot = &mut self.asks[i];
        let (n, buyer) = (thing.count, lot.who.clone());
        let paid = lot.total(n);
        let kept = lot.share(paid);
        lot.thing.count -= n;
        if lot.thing.count == 0 { self.asks.remove(i); }
        self.kept += kept;
        self.purse(seller, paid - kept);
        let sale = Sale { seller: seller.name.clone(), buyer: buyer.clone(), item: thing.item, count: n, paid: paid as u32, kept: kept as u32 };
        self.keep(&buyer, thing);
        sale
    }

    /// Buys from an offer.
    pub fn buy(&mut self, c: &mut Character, id: u64, count: u16, now: u64) -> Res<Sale> {
        let Some(i) = self.offers.iter().position(|l| l.id == id && l.live(now)) else { return no("Someone was quicker.") };
        let lot = &self.offers[i];
        if lot.who == c.name { return no("That is your own.") }
        if count == 0 { return no("Not even one?") }
        if count > lot.thing.count { return no(format!("There are only {} left.", lot.thing.count)) }
        if bag::fits(&c.bag, &lot.thing) < u32::from(count) { return no("Your bag is full.") }
        let total = lot.total(count) as u32;
        pay(c, total)?;
        Ok(self.settle_offer(i, c, count))
    }

    /// Gives someone what they asked for, out of the bag, and takes the cells.
    pub fn fill(&mut self, c: &mut Character, id: u64, count: u16, now: u64) -> Res<Sale> {
        let Some(i) = self.asks.iter().position(|l| l.id == id && l.live(now)) else { return no("Someone was quicker.") };
        let lot = &self.asks[i];
        if lot.who == c.name { return no("That is your own.") }
        if count > lot.thing.count { return no(format!("They only want {}.", lot.thing.count)) }
        let item = lot.thing.item;
        let things = bag::take_some(c, item, u32::from(count), answers).map_err(|e| if c.holds(item) >= u32::from(count) { "Yours is too worn for that.".into() } else { e })?;
        let (mut paid, mut kept, mut buyer) = (0, 0, String::new());
        for t in things { let s = self.settle_ask(i, c, t); paid += s.paid; kept += s.kept; buyer = s.buyer }
        Ok(Sale { seller: c.name.clone(), buyer, item, count, paid, kept })
    }

    /// Takes one's own offer or ask back. What does not fit in the bag waits in the box.
    pub fn cancel(&mut self, c: &mut Character, id: u64) -> Res {
        if let Some(i) = self.offers.iter().position(|l| l.id == id && l.who == c.name) { let l = self.offers.remove(i); self.hand(c, l.thing); return Ok(()) }
        if let Some(i) = self.asks.iter().position(|l| l.id == id && l.who == c.name) { let l = self.asks.remove(i); self.purse(c, l.total(l.thing.count)); return Ok(()) }
        no("That is not yours to take down.")
    }

    /// Takes what waits, as much as fits.
    pub fn collect(&mut self, c: &mut Character) -> Res<Waiting> {
        let Some(mut w) = self.boxes.remove(&c.name) else { return no("Nothing is waiting for you.") };
        let mut got = Waiting { cells: w.cells.min(u64::from(u32::MAX - c.cells)), things: vec![] };
        c.cells += got.cells as u32;
        w.cells -= got.cells;
        for t in std::mem::take(&mut w.things) {
            let all = t.count;
            let left = bag::give(c, t.clone());
            let n = all - left.as_ref().map_or(0, |l| l.count);
            if n > 0 { got.things.push(Stack { count: n, ..t }) }
            w.things.extend(left);
        }
        let none = got == Waiting::default();
        if w != Waiting::default() { self.boxes.insert(c.name.clone(), w); }
        if none { return no("Your bag is full.") }
        Ok(got)
    }

    /// Takes down what stayed too long. Things and cells go to the boxes.
    pub fn expire(&mut self, now: u64) -> Vec<Expired> {
        let mut out = vec![];
        let old = |lots: &mut Vec<Lot>| -> Vec<Lot> { let (live, old) = std::mem::take(lots).into_iter().partition(|l| l.live(now)); *lots = live; old };
        for l in old(&mut self.offers) { out.push(Expired { who: l.who.clone(), item: l.thing.item, count: l.thing.count, ask: false }); self.keep(&l.who, l.thing) }
        for l in old(&mut self.asks) { out.push(Expired { who: l.who.clone(), item: l.thing.item, count: l.thing.count, ask: true }); let cells = l.total(l.thing.count); self.owe(&l.who, cells) }
        out
    }

    /// A page of one item or of all: offers from the cheapest, asks from the best paid.
    pub fn look(&self, item: Option<ItemId>, page: u16, now: u64) -> Looked {
        let list = |lots: &[Lot], ask: bool| { let mut l: Vec<Lot> = lots.iter().filter(|l| l.live(now) && item.is_none_or(|i| i == l.thing.item)).cloned().collect(); l.sort_by_key(|l| (l.thing.item, if ask { u32::MAX - l.price } else { l.price }, l.id)); l };
        let (rows, asks) = (list(&self.offers, false), list(&self.asks, true));
        let pages = rows.len().max(asks.len()).div_ceil(PAGE).max(1);
        let page = (page as usize).min(pages - 1);
        let cut = |l: Vec<Lot>| l.iter().skip(page * PAGE).take(PAGE).map(|l| l.row(now)).collect();
        Looked { rows: cut(rows), asks: cut(asks), page: page as u16, pages: pages as u16 }
    }

    /// Offers and asks of one person, and what waits for them.
    pub fn mine(&self, who: &str, now: u64) -> (Vec<Offer>, Vec<Offer>, Waiting) {
        let own = |lots: &[Lot]| lots.iter().filter(|l| l.who == who).map(|l| l.row(now)).collect();
        (own(&self.offers), own(&self.asks), self.boxes.get(who).cloned().unwrap_or_default())
    }

    /// Everything of someone who no longer exists goes with them.
    pub fn forget(&mut self, who: &str) { self.offers.retain(|l| l.who != who); self.asks.retain(|l| l.who != who); self.boxes.remove(who); }
}

// The town.

/// Pieces that the town buys from one account in a day, in all holds together.
pub const TOWN_BUYS: usize = 4;
/// How many of these may be the same item.
pub const TOWN_ALIKE: usize = 1;
/// Cells that the town spends on one account in a day.
pub const TOWN_SPENDS: u32 = 2500;
const DAY: u64 = 86_400;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
struct Bought { account: i64, item: String, name: String, by: String, cells: u32 }

/// What townspeople bought today, in all holds. Each of them buys one piece a day.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Town { day: u64, sold: Vec<Bought> }

/// The town buys gear that somebody made. What is found goes to the shops.
pub fn handmade(thing: &Stack) -> bool { thing.maker.is_some() && numbers::slot_of(thing.item.get().kind).is_some() }

/// Most that the town pays for a thing: its usual price.
pub fn usual(thing: &Stack) -> u32 { make::value(thing).ceil().max(1.0) as u32 }

/// Seconds until somebody from the town takes an offer: 4 to 6 minutes at half the usual price, 40 to 60 at all of it. Never above.
fn patience(lot: &Lot) -> Option<u64> {
    let part = lot.price as f32 / usual(&lot.thing) as f32;
    let odd = 0.8 + (lot.id.wrapping_mul(2_654_435_761) % 1000) as f32 / 2500.0;
    (part <= 1.0).then(|| ((5.0 + 90.0 * (part - 0.5).max(0.0)) * odd * 60.0) as u64)
}

impl Town {
    /// Brings the numbers of a saved day into their limits.
    pub fn renew(&mut self) { self.sold.truncate(10_000); for b in &mut self.sold { b.cells = b.cells.min(TOWN_SPENDS) } }

    fn turn(&mut self, now: u64) { if self.day != now / DAY { (self.day, self.sold) = (now / DAY, vec![]) } }

    /// Pieces and cells that are left of today.
    fn left(&self, account: i64) -> (usize, u32) {
        let (n, cells) = self.sold.iter().filter(|b| b.account == account).fold((0, 0), |n, b| (n.0 + 1, n.1 + b.cells));
        (TOWN_BUYS.saturating_sub(n), TOWN_SPENDS.saturating_sub(cells))
    }

    /// People of a hold look at its stalls and buy what lay there long enough.
    pub fn visit(&mut self, stalls: &mut Stalls, people: &[NpcId], now: u64) -> Vec<Sale> {
        self.turn(now);
        let mut due: Vec<(u64, u64)> = stalls.offers.iter().filter(|l| l.live(now) && handmade(&l.thing)).filter_map(|l| Some((l.since + patience(l)?, l.id))).filter(|d| d.0 <= now).collect();
        due.sort_unstable();
        let mut out = vec![];
        for (_, id) in due {
            let Some((i, account)) = stalls.offers.iter().position(|l| l.id == id).and_then(|i| Some((i, stalls.offers[i].account?))) else { continue };
            let item = &stalls.offers[i].thing.item.get().id;
            let alike = self.sold.iter().filter(|b| b.account == account && b.item == *item).count();
            let (pieces, cells) = self.left(account);
            if pieces == 0 || alike >= TOWN_ALIKE || stalls.offers[i].price > cells { continue }
            let free: Vec<NpcId> = people.iter().copied().filter(|p| p.get().when.is_empty() && !p.get().name.starts_with("Somebody") && self.sold.iter().all(|b| b.by != p.get().id)).collect();
            if free.is_empty() { break }
            let who = free[id as usize % free.len()].get();
            let (sale, thing) = stalls.take_offer(i, who.name.clone(), 1);
            self.sold.push(Bought { account, item: item.clone(), name: thing.name(), by: who.id.clone(), cells: sale.paid });
            out.push(sale);
        }
        out
    }

    /// For the seller: what the town bought last, and what it still buys today.
    pub fn says(&self, account: i64, now: u64) -> String {
        let new = Town::default();
        let today = if self.day == now / DAY { self } else { &new };
        let last = today.sold.iter().rfind(|b| b.account == account).map_or(String::new(), |b| format!("{} bought your {} for {}. ", NpcId::find(&b.by).map_or("Somebody", |n| n.get().name.as_str()), b.name, crate::cells_of(b.cells)));
        last + &match today.left(account) {
            (0, _) | (_, 0) => "The town buys no more handmade gear from you today.".into(),
            (n, cells) => {
                let alike = if TOWN_ALIKE == 1 { "no two alike".into() } else { format!("{TOWN_ALIKE} of a kind at most") };
                let cells = if cells < 1000 { crate::cells_of(cells) } else { format!("{},{:03} cells", cells / 1000, cells % 1000) };
                let (still, how) = if n == TOWN_BUYS { ("", ": at the usual price within an hour, cheaper sooner, dearer never") } else { (" still", "") };
                format!("Today the town{still} buys {} of handmade gear from you, {alike}, for {cells} in all{how}.", if n == 1 { "one piece".into() } else { format!("{n} pieces") })
            }
        }
    }
}

/// The first of the best among those that will do.
fn best(lots: &[Lot], will_do: impl Fn(&Lot) -> bool, rank: impl Fn(&Lot) -> u64) -> Option<usize> {
    lots.iter().enumerate().filter(|(_, l)| will_do(l)).min_by_key(|(_, l)| (rank(l), l.id)).map(|(i, _)| i)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::trial::*;
    use rules::chance::Dice;

    const NOW: u64 = 1_000_000;

    fn exchanges() -> Vec<Exchange> { MapId::all().filter_map(Exchange::open).collect() }

    /// With a clock of 1e30 the loop once had no end.
    #[test]
    fn no_number_holds_an_exchange() {
        let new = exchanges().remove(0);
        for odd in [1e30, f32::INFINITY, f32::NEG_INFINITY, f32::NAN, -5.0, 1e9] {
            let mut e = Exchange { clock: odd, ..new.clone() };
            e.advance(1.0);
            assert!((0.0..SLICE).contains(&e.clock), "{odd}: {}", e.clock);
            let mut e = new.clone();
            e.advance(odd);
            assert!((0.0..SLICE).contains(&e.clock) && e.cheer == 0.0, "{odd} hours");
            let mut e = Exchange { clock: odd, cheer: odd, till: i64::MIN, ..new.clone() };
            for s in &mut e.shelves { (s.stock, s.part) = (u32::MAX, odd); s.was.extend([odd, 3.0]) }
            e.shelves.push(e.shelves[0].clone());
            e.renew();
            assert!(e.shelves.len() == new.shelves.len() && e.shelves.iter().all(|s| s.stock <= bounds(good(e.map, s.item).unwrap()).2 && s.part == 0.0 && s.was.iter().all(|p| p.is_finite())) && e.till > i64::MIN);
            e.advance(48.0);
            assert_eq!(serde_json::from_str::<Exchange>(&serde_json::to_string(&e).unwrap()).unwrap().shelves.len(), new.shelves.len(), "it can be read again");
        }
        let mut same = new.clone();
        same.advance(30.3);
        let before = same.clone();
        same.renew();
        assert_eq!(same, before, "what is in its limits stays");
    }
    fn goods_pile() -> ItemId { item(|i| i.stack >= 20 && i.value >= 2 && !i.bound && i.kind == ItemKind::Material).expect("a material") }
    fn seller(name: &str, item: ItemId, count: u16) -> Character { let mut c = bare(name); c.cells = 0; assert_eq!(bag::give(&mut c, Stack::new(item, count)), None); c }
    fn buyer(name: &str, cells: u32) -> Character { let mut c = bare(name); c.cells = cells; c }

    // The town.

    fn town() -> Vec<NpcId> { NpcId::all().filter(|n| n.get().when.is_empty() && !n.get().name.starts_with("Somebody")).take(24).collect() }
    fn made(item: ItemId, quality: Quality) -> Stack { Stack { quality, maker: Some("Ines".into()), ..Stack::new(item, 1) } }
    /// Gear of different kinds that is worth less than the purse, the dearest first.
    fn wares(n: usize, most: u32) -> Vec<ItemId> {
        let mut all: Vec<ItemId> = ItemId::all().filter(|i| numbers::slot_of(i.get().kind).is_some() && !i.get().bound && (1..=most).contains(&i.get().value)).collect();
        all.sort_by_key(|i| std::cmp::Reverse(i.get().value));
        all.truncate(n);
        assert_eq!(all.len(), n);
        all
    }
    fn lay(s: &mut Stalls, account: Option<i64>, who: &str, thing: Stack, price: u32, now: u64) -> u64 {
        let mut c = bare(who);
        c.bag[0] = Some(thing);
        s.offer_of(account, &mut c, Place::Bag(0), 1, price, now).unwrap().id.unwrap()
    }

    #[test]
    fn the_town_buys_at_the_usual_price_and_sooner_below_it() {
        let item = wares(1, TOWN_SPENDS)[0];
        let full = usual(&made(item, Quality::Plain));
        for (price, from, to) in [(full, 40 * 60, 3600), (full / 2, 4 * 60, 6 * 60 + 5)] {
            for before in 0..20 {
                let (mut s, mut t) = (Stalls { next: before, ..Stalls::default() }, Town::default());
                lay(&mut s, Some(1), "Ines", made(item, Quality::Plain), price, NOW);
                assert_eq!(t.visit(&mut s, &town(), NOW + from - 1), [], "too soon at {price}");
                let sale = t.visit(&mut s, &town(), NOW + to).remove(0);
                assert!(sale.seller == "Ines" && sale.paid == price && town().iter().any(|n| n.get().name == sale.buyer));
                let (left, _, box_) = s.mine("Ines", NOW + to);
                assert!(left.is_empty() && box_.cells == u64::from(sale.paid - sale.kept) && t.says(1, NOW + to).starts_with(&format!("{} bought your ", sale.buyer)));
            }
        }
        let (mut s, mut t) = (Stalls::default(), Town::default());
        lay(&mut s, Some(1), "Ines", made(item, Quality::Plain), full + 1, NOW);
        for day in 0..3 { assert_eq!(t.visit(&mut s, &town(), NOW + day * DAY), []) }
    }

    #[test]
    fn the_town_leaves_what_nobody_made_and_what_has_no_account() {
        let (item, goods) = (wares(1, TOWN_SPENDS)[0], goods_pile());
        let mut dice = Dice::new(3);
        let (mut s, mut t) = (Stalls::default(), Town::default());
        lay(&mut s, Some(1), "Ines", make::found(item, Quality::Fine, &mut dice), 1, NOW);
        lay(&mut s, Some(1), "Ines", Stack::new(goods, 1), 1, NOW);
        lay(&mut s, None, "Ines", made(item, Quality::Plain), 1, NOW);
        assert_eq!(t.visit(&mut s, &town(), NOW + 7200), []);
        assert_eq!(s.offers.len(), 3);
    }

    #[test]
    fn the_limit_holds_for_all_characters_of_an_account_and_after_a_restart() {
        let mut holds = [Stalls::default(), Stalls::default()];
        let mut t = Town::default();
        let now = NOW / DAY * DAY + 60;
        // Two of each kind, laid out by three characters in two holds, all at a price for which it sells soon.
        for (n, item) in wares(TOWN_BUYS + 3, 300).into_iter().flat_map(|i| [i, i]).enumerate() { for account in [1, 2] { lay(&mut holds[n % 2], Some(account), ["Ines", "Porter Nine", "Teo"][n % 3], made(item, Quality::Plain), 1 + n as u32, now) ; } }
        let mut sales = [0; 2];
        for minute in 1..=22 * 60 {
            for h in &mut holds { t.visit(h, &town(), now + minute * 60); }
            (holds, t) = serde_json::from_str(&serde_json::to_string(&(&holds, &t)).unwrap()).unwrap();
        }
        for b in &t.sold { sales[b.account as usize - 1] += 1; assert_eq!(t.sold.iter().filter(|o| o.account == b.account && o.item == b.item).count(), TOWN_ALIKE) }
        assert_eq!(sales, [TOWN_BUYS; 2]);
        assert_eq!(t.says(1, now + DAY / 2).split(". ").last().unwrap(), "The town buys no more handmade gear from you today.");
        let next = now + DAY;
        assert!(t.says(1, next).contains(&format!("{TOWN_BUYS} pieces")) && !t.visit(&mut holds[0], &town(), next).is_empty());
        // Everybody in the hold buys once a day.
        let (mut s, mut t) = (Stalls::default(), Town::default());
        for account in 0..9 { lay(&mut s, Some(account), "Ines", made(wares(1, 300)[0], Quality::Plain), 1, now); }
        assert_eq!(t.visit(&mut s, &town()[..5], now + 7200).len(), 5);
    }

    #[test]
    fn what_players_buy_does_not_count() {
        let items = wares(TOWN_BUYS + 1, 300);
        let (mut s, mut t) = (Stalls::default(), Town::default());
        let now = NOW / DAY * DAY;
        let id = lay(&mut s, Some(1), "Ines", made(items[0], Quality::Plain), 1, now);
        s.buy(&mut buyer("Teo", 50), id, 1, now + 1).unwrap();
        s.ask(&mut buyer("Teo", 5000), items[0], 1, 400, now).unwrap();
        let mut c = bare("Ines");
        c.bag[0] = Some(made(items[0], Quality::Plain));
        assert_eq!(s.offer_of(Some(1), &mut c, Place::Bag(0), 1, 1, now).unwrap().sales[0].paid, 400);
        let says = t.says(1, now);
        assert!(says.contains(&format!("{TOWN_BUYS} pieces")) && says.len() <= 160, "{says}");
        for i in &items[1..] { lay(&mut s, Some(1), "Ines", made(*i, Quality::Plain), 1, now); }
        assert_eq!(t.visit(&mut s, &town(), now + 7200).len(), TOWN_BUYS);
    }

    #[test]
    fn a_loop_of_buying_making_and_selling_ends_at_the_limit_of_the_day() {
        let recipes: Vec<rules::content::RecipeId> = rules::content::RecipeId::all().filter(|r| numbers::slot_of(r.get().gives.0.get().kind).is_some()).collect();
        assert!(recipes.len() > 40);
        let (mut dice, mut s, mut t) = (Dice::new(9), Stalls::default(), Town::default());
        let first = NOW / DAY * DAY;
        for day in 0..6 {
            let now = first + day * DAY;
            // Somebody who has every part and all the skill lays out as much as the stalls hold.
            for who in ["Ines", "Porter Nine", "Teo"] {
                for r in recipes.iter().skip(day as usize * 5).take(LOTS) {
                    let mut c = bare(who);
                    for k in rules::content::TradeId::all() { c.trades.insert(k, 1_000_000); }
                    for w in &r.get().takes { assert_eq!(bag::give(&mut c, Stack::new(w.0, w.1)), None) }
                    let thing = make::craft(&mut c, *r, r.get().station, &mut dice).unwrap().thing;
                    let at = c.bag.iter().position(|b| b.as_ref() == Some(&thing)).unwrap();
                    let _ = s.offer_of(Some(7), &mut c, Place::Bag(at as u8), 1, usual(&thing).min(TOWN_SPENDS), now);
                }
            }
            let sales: Vec<Sale> = (0..24).flat_map(|h| t.visit(&mut s, &town(), now + h * 3600)).collect();
            assert!(!sales.is_empty() && sales.len() <= TOWN_BUYS && sales.iter().map(|s| s.paid).sum::<u32>() <= TOWN_SPENDS, "{sales:?}");
        }
    }

    #[test]
    fn no_round_trip_makes_cells() {
        let mut dice = Dice::new(21);
        for mut e in exchanges() {
            for cheer in [0.0, 5.0] {
                e.cheer = cheer;
                for i in 0..e.shelves.len() {
                    let (id, stock) = (e.shelves[i].item, e.shelves[i].stock);
                    let n = stock.min(u32::from(id.get().stack) * 20).min(200) as u16;
                    if n == 0 { continue }
                    let mut c = buyer("Wick", 50_000_000);
                    let cost = e.trade(&mut c, id, n, true).unwrap().cells;
                    let (mut left, mut back) = (n, 0);
                    while left > 0 { let k = (1 + dice.below(left as usize) as u16).min(left); match e.trade(&mut c, id, k, false) { Ok(d) => { back += d.cells; left -= k } Err(_) if k == left => break, Err(_) => {} } }
                    assert!(back <= cost, "{} pays {back} for what cost {cost}", id.get().id);
                    if left == 0 { assert_eq!(e.shelves[i].stock, stock) }
                    e.shelves[i].stock = stock;
                }
            }
        }
    }

    #[test]
    fn a_hand_pays_the_handling_charge_on_what_it_buys() {
        let mut dice = Dice::new(31);
        for mut e in exchanges() {
            for cheer in [0.0, 5.0] {
                e.cheer = cheer;
                for i in 0..e.shelves.len() {
                    let (id, stock) = (e.shelves[i].item, e.shelves[i].stock);
                    let n = stock.min(u32::from(id.get().stack) * 20).min(60) as u16;
                    if n == 0 { continue }
                    let plain = e.sum(id, n, true).unwrap();
                    let (hand, other) = (e.quote(id, n, true, true).unwrap(), e.quote(id, n, true, false).unwrap());
                    assert!((f64::from(hand) - plain * f64::from(1.0 + HAND_FEE)).abs() < 1.01 && (f64::from(other) - plain * if cheer > 0.0 { 1.0 } else { 1.04 }).abs() < 1.01, "{}: {hand} and {other} of {plain}", id.get().id);
                    assert_eq!(e.quote(id, n, false, true), e.quote(id, n, false, false));
                    let (mine, theirs) = (e.rows(true)[i], e.rows(false)[i]);
                    assert_eq!((Some(mine.buy), mine.sell, Some(theirs.buy)), (e.quote(id, 1, true, true), theirs.sell, e.quote(id, 1, true, false)));

                    let mut c = of_class("Porter Nine", hands()[0]);
                    c.bag.fill(None);
                    c.cells = hand - 1;
                    assert!(e.trade(&mut c, id, n, true).is_err());
                    c.cells = hand;
                    let deal = e.trade(&mut c, id, n, true).unwrap();
                    assert_eq!((deal.cells, c.cells, deal.charge), (hand, 0, hand - plain.ceil() as u32));
                    let mut left = n;
                    while left > 0 { let k = (1 + dice.below(left as usize) as u16).min(left); match e.trade(&mut c, id, k, false) { Ok(d) => { assert_eq!(d.charge, 0); left -= k } Err(_) if k == left => break, Err(_) => {} } }
                    assert!(c.cells < hand, "{} costs a hand nothing: {} of {hand}", id.get().id, c.cells);
                    e.shelves[i].stock = stock;
                    let mut c = buyer("Wick", other);
                    assert_eq!(e.trade(&mut c, id, n, true).map(|d| (d.cells, d.charge)), Ok((other, 0)));
                    e.shelves[i].stock = stock;
                }
            }
        }
    }

    #[test]
    fn a_shop_takes_any_gear_and_makes_nobody_rich() {
        for i in ItemId::all().filter(|i| numbers::slot_of(i.get().kind).is_some() && !i.get().bound) {
            let mut c = seller("Ines", i, 1);
            c.bag[0] = Some(Stack { quality: Quality::Scrap, wear: 100, ..Stack::new(i, 1) });
            assert!(shop_sell(&mut c, Place::Bag(0), 1).unwrap().cells >= 1);
            assert!(shop_pays(&Stack::new(i, 1), 1) < shop_price(i));
        }
        for r in &content().recipes { assert!(shop_pays(&Stack::new(r.gives.0, r.gives.1), r.gives.1) < r.takes.iter().map(|t| t.0.get().value * u32::from(t.1)).sum(), "{} pays at a shop", r.id) }
    }

    #[test]
    fn a_large_order_climbs_the_curve() {
        for e in exchanges() {
            for r in e.rows(false) {
                assert!(r.sell <= r.buy);
                if r.stock < 10 { continue }
                let (one, ten) = (e.quote(r.item, 1, true, false).unwrap(), e.quote(r.item, 10, true, false).unwrap());
                assert!(ten + 10 >= one * 10, "{}: {one} and {ten}", r.item.get().id);
                assert!(e.quote(r.item, 10, false, false).unwrap() <= ten);
                assert_eq!(e.quote(r.item, u16::MAX, true, false), None);
                assert!(shop_pays(&Stack::new(r.item, 10), 10) <= e.quote(r.item, 10, false, false).unwrap().max(1), "a shop beats the exchange at {}", r.item.get().id);
            }
        }
    }

    #[test]
    fn the_exchange_refuses_without_changing_anything() {
        for mut e in exchanges() {
            let id = e.shelves[0].item;
            let stock = e.shelves[0].stock;
            let mut poor = buyer("Dov", 0);
            assert!(e.trade(&mut poor, id, 1, true).unwrap_err().contains("short"));
            assert!(e.trade(&mut poor, id, 1, false).is_err() && e.trade(&mut poor, id, 0, true).is_err());
            let mut rich = buyer("Pilar", u32::MAX);
            assert!(e.trade(&mut rich, id, u16::MAX, true).unwrap_err().contains("left"));
            rich.bag.fill(Some(Stack::new(item(|i| i.stack == 1).unwrap(), 1)));
            assert!(e.trade(&mut rich, id, 1, true).unwrap_err().contains("full"));
            if let Some(other) = ItemId::all().find(|i| good(e.map, *i).is_none()) { assert!(e.trade(&mut rich, other, 1, true).is_err()) }
            assert_eq!((e.shelves[0].stock, e.till, poor.cells, rich.cells), (stock, 0, 0, u32::MAX));
        }
    }

    #[test]
    fn the_hold_makes_and_uses_within_bounds() {
        for mut e in exchanges() {
            for s in &mut e.shelves { s.stock = 0 }
            for h in 0..200 { e.advance(if h % 2 == 0 { 0.01 } else { 1.7 }); }
            for s in &e.shelves { let (low, high, _) = bounds(good(e.map, s.item).unwrap()); assert!(s.stock as f32 >= low.floor() - 1.0 && s.stock as f32 <= high, "{} settles at {}", s.item.get().id, s.stock) }
            let rows = e.rows(false);
            assert!(rows.iter().all(|r| r.trend.abs() < 0.2));
            let (i, was) = (e.shelves[0].item, e.shelves[0].stock);
            e.shelves[0].stock = was * 2;
            e.advance(0.1);
            assert!(e.rows(false)[0].trend < -0.1);
            e.advance(24.0);
            assert!(e.shelves[0].stock.abs_diff(was) <= was / 10 + 1, "{} does not come back", i.get().id);
            e.cheer = 1.0;
            let glad = e.quote(i, 1, false, false).unwrap();
            e.advance(1.1);
            assert!(e.cheer == 0.0 && e.quote(i, 1, false, false).unwrap() <= glad);
        }
    }

    #[test]
    fn stalls_sell_while_the_owner_sleeps() {
        let id = goods_pile();
        let mut s = Stalls::default();
        let (mut a, mut b) = (seller("Ines", id, 20), buyer("Teo", 1000));
        assert!(s.offer(&mut a, Place::Bag(0), 20, 0, NOW).is_err() && s.offer(&mut a, Place::Bag(1), 1, 5, NOW).is_err() && s.offer(&mut a, Place::Bag(0), 20, u32::MAX, NOW).is_err());
        let lot = s.offer(&mut a, Place::Bag(0), 20, 10, NOW).unwrap().id.unwrap();
        assert_eq!(a.holds(id), 0);
        assert!(s.buy(&mut a, lot, 1, NOW).is_err() && s.buy(&mut b, lot, 21, NOW).is_err() && s.cancel(&mut b, lot).is_err());
        for _ in 0..10 { s.buy(&mut b, lot, 1, NOW).unwrap(); }
        assert_eq!((b.cells, b.holds(id), s.kept), (900, 10, 4));
        assert_eq!(s.collect(&mut a).unwrap().cells, 96);
        assert!(s.collect(&mut a).is_err());
        assert_eq!(s.mine("Ines", NOW).0[0].thing.count, 10);
        assert!(s.buy(&mut b, lot, 1, NOW + STAYS).is_err());
        assert_eq!(s.expire(NOW + STAYS), [Expired { who: "Ines".into(), item: id, count: 10, ask: false }]);
        assert_eq!((s.collect(&mut a).unwrap().things[0].count, a.holds(id), a.cells), (10, 10, 96));
    }

    #[test]
    fn asks_meet_offers_at_the_older_price() {
        let id = goods_pile();
        let mut s = Stalls::default();
        let (mut a, mut b, mut d) = (seller("Ines", id, 10), buyer("Teo", 1000), seller("Dov", id, 10));
        s.offer(&mut a, Place::Bag(0), 5, 8, NOW).unwrap();
        s.offer(&mut a, Place::Bag(0), 5, 6, NOW).unwrap();
        let p = s.ask(&mut b, id, 12, 10, NOW).unwrap();
        assert_eq!(p.sales.iter().map(|s| (s.count, s.paid)).collect::<Vec<_>>(), [(5, 30), (5, 40)]);
        assert_eq!((b.cells, b.holds(id)), (1000 - 70 - 20, 10));
        let p = s.offer(&mut d, Place::Bag(0), 10, 7, NOW).unwrap();
        assert_eq!((p.sales[0].paid, d.cells, s.offers[0].thing.count, s.asks.len()), (20, 20, 8, 0));
        s.collect(&mut b).unwrap();
        assert_eq!(b.holds(id), 12);
        let ask = s.ask(&mut b, id, 4, 5, NOW).unwrap().id.unwrap();
        assert!(s.fill(&mut a, ask, 1, NOW).is_err());
        let lot = s.offers[0].id;
        s.cancel(&mut d, lot).unwrap();
        assert!(s.fill(&mut d, ask, 5, NOW).is_err());
        assert_eq!(s.fill(&mut d, ask, 3, NOW).unwrap().paid, 15);
        let before = b.cells;
        s.cancel(&mut b, ask).unwrap();
        assert_eq!(b.cells, before + 5);
        let mut worn = Stack::new(id, 1);
        worn.quality = Quality::Scrap;
        d.bag[9] = Some(worn);
        s.ask(&mut b, id, 1, 5, NOW).unwrap();
        assert_eq!(s.offer(&mut d, Place::Bag(9), 1, 1, NOW).unwrap().sales, []);
    }

    #[test]
    fn nobody_deals_with_themselves() {
        let id = goods_pile();
        let mut s = Stalls::default();
        let mut a = seller("Ines", id, 10);
        a.cells = 100;
        let ask = s.ask(&mut a, id, 2, 9, NOW).unwrap().id.unwrap();
        assert!(s.fill(&mut a, ask, 1, NOW).is_err());
        assert_eq!(s.offer(&mut a, Place::Bag(0), 5, 3, NOW).unwrap().sales, []);
        assert_eq!(s.ask(&mut a, id, 2, 9, NOW).unwrap().sales, []);
        assert_eq!((a.cells, a.holds(id), s.asks.len(), s.offers.len(), s.kept), (64, 5, 2, 1, 0));
    }

    #[test]
    fn pages_hold_everything_once() {
        let id = goods_pile();
        let mut s = Stalls::default();
        for i in 0..50 { let mut c = seller(&format!("Hand {i}"), id, 1); s.offer(&mut c, Place::Bag(0), 1, 100 - i, NOW).unwrap(); }
        let pages: Vec<Looked> = (0..3).map(|p| s.look(Some(id), p, NOW)).collect();
        assert!(pages.iter().all(|p| p.pages == 3));
        let prices: Vec<u32> = pages.iter().flat_map(|p| &p.rows).map(|o| o.price).collect();
        assert_eq!(prices, (51..=100).collect::<Vec<_>>());
        assert_eq!((s.look(None, 99, NOW).page, s.look(None, 0, NOW + STAYS).rows.len()), (2, 0));
        s.forget("Hand 0");
        assert_eq!(s.look(None, 2, NOW).rows.len(), 9);
    }

    #[test]
    fn someone_who_is_gone_leaves_nothing_on_the_stalls() {
        let id = goods_pile();
        let mut s = Stalls::default();
        let (mut a, mut b) = (seller("Ines", id, 9), buyer("Teo", 500));
        s.offer(&mut a, Place::Bag(0), 9, 5, NOW).unwrap();
        s.ask(&mut b, id, 2, 5, NOW).unwrap();
        a.cells = 100;
        s.ask(&mut a, id, 3, 4, NOW).unwrap();
        s.forget("Ines");
        assert_eq!(s.mine("Ines", NOW), (vec![], vec![], Waiting::default()));
        assert!(s.collect(&mut a).is_err() && b.holds(id) == 2 && s.look(None, 0, NOW).rows.is_empty());
    }

    /// Everything that people, stalls and the exchange own, less what shops and the hold itself added.
    struct Village { people: Vec<Character>, e: Exchange, s: Stalls, now: u64, things: BTreeMap<ItemId, i64>, cells: i64 }

    impl Village {
        fn count(&self) -> (BTreeMap<ItemId, i64>, i64) {
            let mut all = BTreeMap::new();
            for c in &self.people { tally(c.bag.iter().chain(&c.worn).chain(&c.stash).flatten(), &mut all) }
            tally(self.s.offers.iter().map(|l| &l.thing).chain(self.s.boxes.values().flat_map(|b| &b.things)), &mut all);
            for s in &self.e.shelves { *all.entry(s.item).or_insert(0) += i64::from(s.stock) }
            let cells = self.people.iter().map(|c| i64::from(c.cells)).sum::<i64>() + self.e.till + self.s.kept as i64
                + self.s.asks.iter().map(|l| l.total(l.thing.count) as i64).sum::<i64>() + self.s.boxes.values().map(|b| b.cells as i64).sum::<i64>();
            for (i, n) in &self.things { *all.entry(*i).or_insert(0) -= n }
            all.retain(|_, n| *n != 0);
            (all, cells - self.cells)
        }

        fn act(&mut self, dice: &mut Dice, all: &[ItemId]) -> Option<bool> {
            let who = dice.below(self.people.len());
            let c = &mut self.people[who];
            let (n, price) = (dice.below(12) as u16, 1 + dice.below(40) as u32);
            let at = Place::Bag(dice.below(40) as u8);
            let any = |lots: &[Lot], dice: &mut Dice| if lots.is_empty() { 0 } else { lots[dice.below(lots.len())].id };
            let id = *dice.pick(all);
            Some(match dice.below(14) {
                0 | 1 => self.s.offer(c, at, n, price, self.now).is_ok(),
                2 | 3 => self.s.ask(c, id, n, price, self.now).is_ok(),
                4 => { let l = any(&self.s.offers, dice); self.s.buy(c, l, n, self.now).is_ok() }
                5 => { let l = any(&self.s.asks, dice); self.s.fill(c, l, n, self.now).is_ok() }
                6 => { let l = if dice.roll() < 0.5 { any(&self.s.offers, dice) } else { any(&self.s.asks, dice) }; self.s.cancel(c, l).is_ok() }
                7 => self.s.collect(c).is_ok(),
                8 => { self.now += dice.below(40_000) as u64; self.s.expire(self.now); return None }
                9 | 10 => self.e.trade(c, id, n, dice.roll() < 0.5).is_ok(),
                11 => match shop_sell(c, at, n) { Ok(d) => { *self.things.entry(d.item).or_insert(0) -= i64::from(d.count); self.cells += i64::from(d.cells); true } Err(_) => false },
                12 => { let npc = NpcId::all().find(|n| !n.get().sells.is_empty())?; let i = *dice.pick(&npc.get().sells); match shop_buy(c, npc, i, n) { Ok(d) => { *self.things.entry(d.item).or_insert(0) += i64::from(d.count); self.cells -= i64::from(d.cells); true } Err(_) => false } }
                _ => { for (i, n) in self.e.advance(dice.roll()) { *self.things.entry(i).or_insert(0) += n } return None }
            })
        }
    }

    #[test]
    fn nothing_appears_and_nothing_is_lost() {
        for seed in 0..6 {
            let mut dice = Dice::new(100 + seed);
            let Some(e) = exchanges().into_iter().nth(seed as usize % 3) else { return };
            let mut all: Vec<ItemId> = e.shelves.iter().map(|s| s.item).take(8).collect();
            all.extend(numbers::gear([1, 30]).take(4));
            let mut people = vec![];
            for name in ["Ines", "Teo", "Mirela", "Odile"] {
                let mut c = buyer(name, 2000);
                for _ in 0..14 { let i = *dice.pick(&all); let mut s = Stack::new(i, 1 + dice.below(i.get().stack as usize) as u16); if i.get().stack == 1 { s = make::found(i, *dice.pick(Quality::ALL), &mut dice) } let _ = bag::give(&mut c, s); }
                people.push(c);
            }
            let mut v = Village { people, e, s: Stalls::default(), now: NOW, things: BTreeMap::new(), cells: 0 };
            let before = v.count();
            let mut done = 0;
            for step in 0..6000 {
                let was = (v.people.clone(), v.s.clone(), v.e.clone());
                let ok = v.act(&mut dice, &all);
                if ok == Some(false) { assert!(was.0 == v.people && was.1 == v.s && was.2 == v.e, "a refusal changed something, seed {seed} step {step}") }
                done += u32::from(ok == Some(true));
                assert_eq!(v.count(), before, "seed {seed} step {step}");
                assert!(v.s.offers.iter().chain(&v.s.asks).all(|l| l.thing.count > 0 && l.price > 0));
            }
            let saved = serde_json::to_string(&(&v.people, &v.s, &v.e)).unwrap();
            let read: (Vec<Character>, Stalls, Exchange) = serde_json::from_str(&saved).unwrap();
            assert!(read.0 == v.people && read.1 == v.s && read.2 == v.e, "a save reads back as something else");
            assert!(done > 1500, "only {done} deals");
            assert!(v.s.kept > 0);
        }
    }
}

//! Eight people who each live from one trade, with the rules, exchanges, stalls and maps of the game.
//!
//! `cargo test -p ermo-econ --test careers -- --ignored --nocapture` prints a week at each level and the way to the top.
//! `TRADE=foundry` picks one trade, `TELL=1` prints every piece of work. `ALONE=1` leaves only the holds and their people
//! as buyers, and `ALONE=0` the holds without them.

use ermo_econ::market::{Exchange, LOTS, Stalls, TOWN_ALIKE, TOWN_BUYS, TOWN_SPENDS, Town, shop_price, shop_sell};
use ermo_econ::{bag, make};
use rules::chance::Dice;
use rules::content::{ItemId, ItemKind, LootId, MapId, NodeId, NpcId, Quality, RecipeId, Stat, StationId, TradeId, content};
use rules::numbers::{self, FEE, Sheet, TOP_TRADE, slot_of, worth};
use rules::person::{Character, Stack};
use rules::wire::Place;
use rules::{Map, dist};
use std::cell::RefCell;
use std::collections::{BTreeMap, HashMap};
use std::sync::Mutex;
use std::sync::atomic::{AtomicUsize, Ordering};

/// Hours of work a day. The rest of the day the holds and the nodes fill up again.
const HOURS: f64 = 2.0;
/// Length of a real way against a straight one.
const DETOUR: f32 = 1.4;
/// Seconds at a desk, and between two pieces of work at a station.
const COUNTER: f32 = 20.0;
/// People on the server, and pieces of gear that each buys in a day.
const PEOPLE: f32 = 36.0;
const BUYS: f32 = 1.0;
/// Large works that the server buys of each kind in a day.
const WORKS: f32 = 0.25;
/// Price on the stalls over the worth: what this person asks, and what others ask.
const ASKS: f32 = 0.9;
const OTHERS: f32 = 1.1;
/// Levels that a person has for each level of the trade.
const PERSON: f32 = 1.5;
/// Share of the profit that gear, food and medicine take.
const LIVING: f32 = 0.25;
/// Longest walk for raw things, in seconds.
const OUTING: f32 = 1500.0;

/// Nobody else is on the server. `Some(true)`: the town buys handmade gear.
fn alone() -> Option<bool> { static A: std::sync::OnceLock<Option<bool>> = std::sync::OnceLock::new(); *A.get_or_init(|| std::env::var("ALONE").ok().map(|a| a != "0")) }

struct Way { size: [f32; 2], doors: BTreeMap<String, [f32; 2]> }
/// Everything about the land that does not change.
struct Land {
    holds: Vec<MapId>,
    /// Metres between the middles of two holds.
    far: Vec<Vec<f32>>,
    /// Hold, field, metres to its gate, and the gate.
    grounds: Vec<(usize, MapId, f32, [f32; 2])>,
    nodes: BTreeMap<MapId, Vec<(NodeId, f32, f32)>>,
    stations: BTreeMap<StationId, Vec<usize>>,
    shops: Vec<Vec<ItemId>>,
    people: Vec<Vec<NpcId>>,
    mean: BTreeMap<LootId, Vec<(ItemId, f32)>>,
    /// Whether an exchange deals in a thing, and who makes it, by the number of the thing.
    traded: Vec<bool>,
    makers: Vec<Vec<RecipeId>>,
    /// Units a day that others want at the stalls.
    wanted: BTreeMap<ItemId, f32>,
}

fn root() -> std::path::PathBuf { std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("..") }

fn mean(t: LootId, depth: u8) -> Vec<(ItemId, f32)> {
    let mut all: BTreeMap<ItemId, f32> = BTreeMap::new();
    for r in &t.get().rolls {
        let n = r.chance * f32::from(r.count[0] + r.count[1]) / 2.0;
        if let Some(i) = r.item { *all.entry(i).or_default() += n }
        if let Some(t) = r.table && depth < 6 { for (i, m) in mean(t, depth + 1) { *all.entry(i).or_default() += m * n } }
    }
    all.into_iter().collect()
}

fn is_gear(i: ItemId) -> bool { slot_of(i.get().kind).is_some() }
fn traded(i: ItemId) -> bool { content().exchanges.iter().any(|e| e.goods.iter().any(|g| g.item == i)) }
fn strips(r: RecipeId) -> bool { r.get().id.starts_with("strip_") }

impl Land {
    fn read() -> Land {
        content();
        let text = std::fs::read_to_string(root().join("maps/ways.json")).unwrap();
        let all: BTreeMap<String, serde_json::Value> = serde_json::from_str(&text).unwrap();
        let two = |v: &serde_json::Value| [v[0].as_f64().unwrap() as f32, v[1].as_f64().unwrap() as f32];
        let ways: BTreeMap<String, Way> = all.iter().map(|(k, v)| (k.clone(), Way { size: two(&v["size"]), doors: v["ways"].as_object().unwrap().iter().map(|(to, d)| (to.clone(), two(&d["arrive"]))).collect() })).collect();
        // Metres from the middle of the first map to the gate of the last, or to its middle.
        let metres = |way: &[&str], whole: bool| {
            let mut sum = 0.0;
            for (k, m) in way.iter().enumerate() {
                let middle = ways[*m].size.map(|s| s / 2.0);
                let a = if k == 0 { middle } else { ways[*m].doors[way[k - 1]] };
                let b = if k + 1 < way.len() { ways[*m].doors[way[k + 1]] } else if whole { middle } else { a };
                sum += dist(a[0], a[1], b[0], b[1]);
            }
            sum * DETOUR
        };
        let names = ["halfway", "tether", "relay"];
        let holds: Vec<MapId> = names.iter().map(|n| MapId::of(n)).collect();
        let road = |a: usize, b: usize| -> Vec<&str> { let line = ["halfway", "lowwater", "tether", "white", "relay"]; let (i, j) = (a.min(b) * 2, a.max(b) * 2); let mut w = line[i..=j].to_vec(); if a > b { w.reverse() } w };
        let far = (0..3).map(|a| (0..3).map(|b| if a == b { 0.0 } else { metres(&road(a, b), true) }).collect()).collect();
        let grounds = [(0, vec!["verge"]), (0, vec!["verge", "cinder"]), (0, vec!["lowwater"]), (1, vec!["lowwater"]), (1, vec!["fulfilment"]), (1, vec!["white"]), (2, vec!["white"]), (2, vec!["glasswood"]), (2, vec!["glasswood", "choir"])]
            .into_iter().map(|(h, w)| { let mut way = vec![names[h]]; way.extend(&w); let last = w[w.len() - 1]; (h, MapId::of(last), metres(&way, false), ways[last].doors[way[way.len() - 2]]) }).collect();
        let maps: BTreeMap<MapId, Map> = MapId::all().map(|m| (m, Map::read(&std::fs::read_to_string(root().join(format!("maps/out/{}.json", m.get().id))).unwrap()).unwrap())).collect();
        let stations = StationId::all().map(|s| (s, (0..3).filter(|h| maps[&holds[*h]].stations.iter().any(|t| t.0 == s)).collect())).collect();
        let sells = |n: NpcId| n.get().sells.clone();
        let shops = holds.iter().map(|h| maps[h].npcs.iter().flat_map(|n| sells(n.0)).collect()).collect();
        let people = holds.iter().map(|h| maps[h].npcs.iter().map(|n| n.0).collect()).collect();
        let mut land = Land { people, holds, far, grounds, nodes: maps.iter().map(|(k, m)| (*k, m.nodes.clone())).collect(), stations, shops, mean: LootId::all().map(|t| (t, mean(t, 0))).collect(), wanted: BTreeMap::new(),
            traded: ItemId::all().map(traded).collect(), makers: ItemId::all().map(|i| RecipeId::all().filter(|r| r.get().gives.0 == i && !strips(*r)).collect()).collect() };
        land.want();
        land
    }

    /// What people wear and what stands in holds is wanted for itself, and what goes into it with it.
    fn want(&mut self) {
        let gear: Vec<ItemId> = ItemId::all().filter(|i| is_gear(*i)).collect();
        let mut wanted: BTreeMap<ItemId, f32> = gear.iter().map(|i| (*i, PEOPLE * BUYS / gear.len() as f32)).collect();
        for i in ItemId::all().filter(|i| i.get().kind == ItemKind::Commodity && !traded(*i)) { wanted.insert(i, WORKS); }
        // Kits and food off the exchange: each person uses one every other day.
        for i in ItemId::all().filter(|i| i.get().kind == ItemKind::Consumable && !traded(*i)) { wanted.insert(i, PEOPLE / 2.0); }
        for _ in 0..5 {
            let mut parts: BTreeMap<ItemId, f32> = BTreeMap::new();
            for r in &content().recipes {
                let made = wanted.get(&r.gives.0).copied().unwrap_or(0.0) / f32::from(r.gives.1.max(1));
                for t in &r.takes { if !traded(t.0) && !is_gear(t.0) { *parts.entry(t.0).or_default() += made * f32::from(t.1) } }
            }
            for (i, n) in parts { let w = wanted.entry(i).or_default(); *w = w.max(n) }
        }
        if alone().is_some() { for n in wanted.values_mut() { *n = 0.0 } }
        self.wanted = wanted;
    }
}

/// What came of the hours at one level.
#[derive(Clone, Default)]
struct Row { hours: f64, cells: f64, /** Cells that came into the bag, as counted at the end. */ real: f64, by: BTreeMap<String, (f64, f64)>, bought: f64, own: f64, xp: f64 }

struct Life<'a> {
    land: &'a Land,
    c: Character,
    trade: TradeId,
    holds: Vec<Exchange>,
    stalls: Vec<Stalls>,
    town: Town,
    /// How much each thing is wanted at the stalls by now, and how much of it others still have for sale today.
    hunger: BTreeMap<ItemId, f32>,
    left: BTreeMap<ItemId, u32>,
    nodes: BTreeMap<MapId, Vec<(u8, f64)>>,
    at: usize,
    now: f64,
    dice: Dice,
    /// Cells that a point of experience is worth when choosing what to do.
    eager: f32,
    fixed: Option<u8>,
    /// Level of the trade when the present piece of work began.
    began: u8,
    /// Goes no further than the Verge.
    stays: bool,
    rows: BTreeMap<u8, Row>,
    tell: bool,
    /// What the body can do, and things of this person that lie on the stalls. Kept from one decision to the next.
    sheet: Sheet,
    lying: BTreeMap<ItemId, u16>,
    /// How much more of each thing each exchange takes.
    room: HashMap<(usize, ItemId), u16>,
    /// Offers of this person in each hold.
    lots: [usize; 3],
    /// Cells spent on living so far.
    lived: u32,
    /// Quotes of the exchanges since anything last changed.
    asked: RefCell<HashMap<(usize, ItemId, u16, bool), Option<u32>>>,
}

struct Batch { recipe: RecipeId, n: u16, steps: Vec<(RecipeId, u16)>, buys: Vec<(ItemId, u32, From)>, station: usize, sale: usize, seconds: f32, gain: f32, spent: f32, rate: f32 }
#[derive(Clone, Copy, Debug, PartialEq)]
enum From { Hold(usize), Shop, Stalls }

/// Experience at which a level of a trade begins.
fn begins(level: u8) -> u32 { (1..level).map(numbers::trade_need).sum() }

impl Life<'_> {
    fn new(land: &Land, trade: TradeId, seed: u32, eager: f32, fixed: Option<u8>, stays: bool) -> Life<'_> {
        let class = rules::content::ClassId::all().find(|k| !k.get().hand).unwrap();
        let mut c = Character::new("Ines".into(), class, 0, land.holds[0], [0.0; 2]);
        c.bag.fill(None);
        c.cells = 60;
        let holds: Vec<Exchange> = land.holds.iter().map(|m| Exchange::open(*m).unwrap()).collect();
        let nodes = land.nodes.iter().map(|(m, l)| (*m, l.iter().map(|n| (n.0.get().charges, 0.0)).collect())).collect();
        let hunger = land.wanted.iter().map(|(i, n)| (*i, if alone().is_some() { 0.0 } else { n.max(1.0) })).collect();
        let mut life = Life { land, trade, holds, stalls: vec![Stalls::default(); 3], town: Town::default(), hunger, left: BTreeMap::new(), nodes, at: 0, now: 0.0, dice: Dice::new(seed), eager, fixed, began: fixed.unwrap_or(1), stays, rows: BTreeMap::new(), tell: std::env::var("TELL").is_ok(), sheet: numbers::sheet(&c), lying: BTreeMap::new(), room: HashMap::new(), lots: [0; 3], lived: 0, asked: RefCell::default(), c };
        if let Some(l) = fixed { life.c.trades.insert(trade, begins(l)); life.c.cells = 60 + 40 * u32::from(l) * u32::from(l) }
        life.dress();
        life.morning();
        life
    }

    /// Something changed: what was kept is looked up again.
    fn look(&mut self) {
        self.sheet = numbers::sheet(&self.c);
        self.asked.borrow_mut().clear();
        self.lying.clear();
        for (h, e) in self.holds.iter().enumerate() {
            let fair = |i: ItemId| content().exchanges.iter().filter(|x| x.map == self.land.holds[h]).flat_map(|x| &x.goods).find(|g| g.item == i).map_or(0, |g| g.fair);
            for r in e.rows(false) { self.room.insert((h, r.item), (fair(r.item) * 6 + 20).saturating_sub(r.stock) as u16); }
        }
        let unix = 1_000_000 + self.now as u64;
        for (h, s) in self.stalls.iter().enumerate() {
            let mine = s.mine("Ines", unix).0;
            self.lots[h] = mine.len();
            for o in mine { *self.lying.entry(o.thing.item).or_default() += o.thing.count }
        }
    }
    fn quote(&self, hold: usize, i: ItemId, n: u16, buy: bool) -> Option<u32> { *self.asked.borrow_mut().entry((hold, i, n, buy)).or_insert_with(|| self.holds[hold].quote(i, n, buy, false)) }

    fn level(&self) -> u8 { make::level(&self.c, self.trade) }

    /// Someone of this level wears a pack and holds a tool of it.
    fn dress(&mut self) {
        let level = (f32::from(self.level()) * PERSON).ceil() as u8;
        if self.c.level >= level && self.c.level > 1 { return }
        self.c.level = level.min(numbers::TOP);
        self.c.attributes[0] = self.c.class.get().attributes[0] + u16::from(self.c.level);
        for kind in [ItemKind::Pack, ItemKind::Tool] {
            let best = ItemId::all().filter(|i| i.get().kind == kind && i.get().level <= self.c.level).max_by_key(|i| i.get().level);
            if let Some(i) = best { self.c.worn[slot_of(kind).unwrap() as usize] = Some(Stack::new(i, 1)) }
        }
    }

    /// Others bring goods to the stalls and buy what lies there.
    fn morning(&mut self) {
        if alone().is_some() { return }
        for i in ItemId::all().filter(|i| !traded(*i) && !is_gear(*i)) { self.left.insert(i, if i.get().tier >= 5 { 1 } else { (self.land.wanted.get(&i).copied().unwrap_or(1.0) * 2.0).ceil().max(4.0) as u32 }); }
        let unix = 1_000_000 + self.now as u64;
        for (i, h) in &mut self.hunger { let w = self.land.wanted[i]; *h = (*h + w).min((w * 3.0).max(1.0)) }
        for s in 0..self.stalls.len() {
            self.stalls[s].expire(unix);
            loop {
                let mine = self.stalls[s].mine("Ines", unix).0;
                let Some(o) = mine.iter().find(|o| self.hunger.get(&o.thing.item).is_some_and(|h| *h >= 1.0)) else { break };
                let mut buyer = Character::new("Teo".into(), self.c.class, 0, self.land.holds[s], [0.0; 2]);
                buyer.cells = o.price;
                self.stalls[s].buy(&mut buyer, o.id, 1, unix).unwrap();
                *self.hunger.get_mut(&o.thing.item).unwrap() -= 1.0;
            }
        }
    }

    fn collect(&mut self) { for s in 0..self.stalls.len() { let _ = self.stalls[s].collect(&mut self.c); } }

    fn pass(&mut self, seconds: f64) {
        self.now += seconds;
        for h in &mut self.holds { h.advance((seconds / 3600.0) as f32); }
        if alone() == Some(true) { self.visits() }
    }

    /// The people of the three holds look at the stalls.
    fn visits(&mut self) {
        let unix = 1_000_000 + self.now as u64;
        for h in 0..3 { self.town.visit(&mut self.stalls[h], &self.land.people[h], unix); }
    }

    /// Seconds on the road with some kilos.
    fn road(&self, a: usize, b: usize, kilos: f32) -> f32 { if a == b { 0.0 } else { self.land.far[a][b] / numbers::pace(&self.sheet, kilos) } }

    /// Cells for some of a thing in a hold. Things for the stalls count at what people pay there while they still want it.
    fn fetches(&self, i: ItemId, n: u16, hold: usize) -> f32 {
        if n == 0 { return 0.0 }
        if self.land.traded[i.0 as usize] {
            let n = n.min(self.room.get(&(hold, i)).copied().unwrap_or(0));
            return if n == 0 { 0.0 } else { self.quote(hold, i, n, false).unwrap_or(0) as f32 }
        }
        if self.lots[hold] >= LOTS - 3 { return 0.0 }
        let lying = self.lying.get(&i).copied().unwrap_or(0);
        if alone() == Some(true) && is_gear(i) {
            // Enough for today and tomorrow.
            let all: u16 = self.lying.iter().filter(|l| is_gear(*l.0)).map(|l| l.1).sum();
            let room = (2 * TOWN_BUYS).saturating_sub(usize::from(all)).min((2 * TOWN_ALIKE).saturating_sub(usize::from(lying)));
            return (i.get().value as f32 * f32::from(n).min(room as f32)).min(TOWN_SPENDS as f32) * (1.0 - FEE);
        }
        let wanted = self.land.wanted.get(&i).map_or(0.0, |w| self.hunger[&i] + w * 2.0) - f32::from(lying);
        i.get().value as f32 * ASKS * (1.0 - FEE) * f32::from(n).min(wanted.max(0.0).floor())
    }
    fn best_sale(&self, i: ItemId, n: u16) -> f32 { (0..3).map(|h| self.fetches(i, n, h) * if h == self.at { 1.0 } else { 0.9 }).fold(0.0, f32::max) }

    fn cheapest(&self, i: ItemId, n: u32, at: &[usize]) -> Option<(f32, From)> {
        let mut best: Option<(f32, From)> = None;
        let mut try_ = |cost: f32, from: From| if best.is_none_or(|b| cost < b.0) { best = Some((cost, from)) };
        for h in at {
            if let Some(q) = self.quote(*h, i, n as u16, true) { try_(q as f32, From::Hold(*h)) }
            if self.land.shops[*h].contains(&i) { try_((shop_price(i) * n) as f32, From::Shop) }
        }
        if self.left.get(&i).is_some_and(|l| *l >= n) { try_((i.get().value as f32 * OTHERS).ceil() * n as f32, From::Stalls) }
        best
    }

    fn known(&self, i: ItemId) -> Option<RecipeId> { let l = self.level(); self.land.makers[i.0 as usize].iter().copied().find(|r| r.get().trade == self.trade && r.get().level <= l) }

    /// What `n` works of a recipe need from outside. Parts that no exchange has are made by hand when one knows how.
    fn needs(&self, r: RecipeId, n: u16, out: &mut BTreeMap<ItemId, u32>, steps: &mut Vec<(RecipeId, u16)>) {
        for t in &r.get().takes {
            let n = n * t.1;
            match self.known(t.0) {
                Some(own) if !self.land.traded[t.0.0 as usize] => { let works = n.div_ceil(own.get().gives.1); self.needs(own, works, out, steps); steps.push((own, works)) }
                _ => *out.entry(t.0).or_default() += u32::from(n),
            }
        }
    }

    fn batch(&self, recipe: RecipeId, n: u16) -> Option<Batch> {
        let r = recipe.get();
        let (mut needs, mut steps) = (BTreeMap::new(), vec![]);
        self.needs(recipe, n, &mut needs, &mut steps);
        steps.push((recipe, n));
        let slots: u32 = needs.iter().map(|(i, n)| n.div_ceil(u32::from(i.get().stack.max(1)))).sum();
        if slots + 3 > self.c.bag.iter().filter(|b| b.is_none()).count() as u32 { return None }
        let kilos: f32 = needs.iter().map(|(i, n)| i.get().weight * *n as f32).sum();
        let work: f32 = steps.iter().map(|(r, n)| make::seconds(&self.c, *r) * f32::from(*n)).sum();
        let xp: f32 = steps.iter().map(|(r, n)| self.teaches(r.get().xp, r.get().level) * f32::from(*n)).sum();
        let (item, made) = (r.gives.0, r.gives.1 * n);
        let good = if is_gear(item) { let o = make::odds(self.level() - r.level); (0..5).map(|q| o[q] * worth(Quality::ALL[q]).1).sum() } else { 1.0 };
        let weight = item.get().weight * f32::from(made);
        let mut best: Option<Batch> = None;
        for &station in &self.land.stations[&r.station] {
            for (a, b) in [(self.at, self.at), (0, 0), (1, 1), (2, 2), (0, 1), (1, 0), (1, 2), (2, 1), (0, 2), (2, 0)] {
                let seen = [self.at, a, b, station];
                if steps.iter().any(|(r, _)| !self.land.stations[&r.get().station].iter().any(|s| seen.contains(s))) { continue }
                let (mut spent, mut buys, mut fine) = (0.0, vec![], true);
                for (i, n) in &needs {
                    let held = self.c.holds(*i).min(*n);
                    if held > 0 { spent += self.best_sale(*i, held as u16) }
                    if held < *n { match self.cheapest(*i, n - held, &seen) { Some((cost, from)) => { spent += cost; buys.push((*i, n - held, from)) } None => { fine = false; break } } }
                }
                if !fine || spent > self.c.cells as f32 { continue }
                let before = self.road(self.at, a, 0.0) + self.road(a, b, kilos * 0.6) + self.road(b, station, kilos);
                for sale in 0..3 {
                    let got = self.fetches(item, made, sale) * good;
                    let seconds = before + work + self.road(station, sale, weight) + COUNTER * (1.0 + buys.len().min(3) as f32 * 0.5 + f32::from(u8::from(sale != station)));
                    let rate = (got - spent + xp * self.eager) / seconds;
                    if got > spent && best.as_ref().is_none_or(|b| rate > b.rate) { best = Some(Batch { recipe, n, steps: steps.clone(), buys: buys.clone(), station, sale, seconds, gain: got - spent, spent, rate }) }
                }
            }
        }
        best
    }
    /// Experience of a piece of work at the present level.
    fn teaches(&self, xp: u32, its: u8) -> f32 { let over = f32::from(self.level().saturating_sub(its)); xp as f32 * (1.0 - (over - 4.0).max(0.0) * 0.12).max(0.1) }

    fn best_batch(&self) -> Option<Batch> {
        let mine = RecipeId::all().filter(|r| r.get().trade == self.trade && r.get().level <= self.level() && r.get().gives.0.get().kind != ItemKind::Key);
        mine.flat_map(|r| [1, 2, 3, 5, 8, 13, 20, 32, 50].map(|n| (r, n))).filter_map(|(r, n)| self.batch(r, n)).max_by(|a, b| a.rate.total_cmp(&b.rate))
    }

    fn note(&mut self, name: String, cells: f64, seconds: f64, xp: f64) {
        let row = self.rows.entry(self.began).or_default();
        row.hours += seconds / 3600.0;
        row.cells += cells;
        row.xp += xp;
        let by = row.by.entry(name).or_default();
        *by = (by.0 + cells, by.1 + seconds);
    }

    fn work(&mut self, b: &Batch) {
        for (i, n, from) in &b.buys {
            let n = *n as u16;
            match from {
                From::Hold(h) => { self.holds[*h].trade(&mut self.c, *i, n, true).unwrap_or_else(|e| panic!("{} {n}: {e}", i.get().id)); }
                From::Shop => { self.c.cells -= shop_price(*i) * u32::from(n); assert!(bag::give(&mut self.c, Stack::new(*i, n)).is_none()); }
                From::Stalls => { self.c.cells -= ((i.get().value as f32 * OTHERS).ceil() as u32) * u32::from(n); *self.left.get_mut(i).unwrap() -= u32::from(n); assert!(bag::give(&mut self.c, Stack::new(*i, n)).is_none()); }
            }
        }
        let own: f32 = b.spent - b.buys.iter().map(|(i, n, _)| i.get().value as f32 * *n as f32).sum::<f32>();
        let mut xp = 0;
        for (r, n) in &b.steps { for _ in 0..*n { let m = make::craft(&mut self.c, *r, r.get().station, &mut self.dice).unwrap_or_else(|e| panic!("{}: {e}", r.get().id)); xp += m.xp; make::strain(&mut self.c, make::Strain::Work, &mut self.dice); } }
        self.pass(f64::from(b.seconds));
        self.at = b.sale;
        let row = self.rows.entry(self.began).or_default();
        row.bought += f64::from(b.spent - own.max(0.0));
        row.own += f64::from(own.max(0.0));
        if self.tell { println!("  {:6.0} s  {} {} at {} for {}, gain {:.0} of {:.0} in {:.0} s", self.now, b.n, b.recipe.get().id, b.station, b.sale, b.gain, b.spent, b.seconds) }
        self.note(b.recipe.get().id.clone(), f64::from(b.gain), f64::from(b.seconds), f64::from(xp));
        if let Some(l) = self.fixed { self.c.trades.insert(self.trade, begins(l)); }
        self.sell();
    }

    fn sell(&mut self) {
        self.sell_here(0.9);
        // Half a load of what this hold does not want goes where it is wanted.
        for _ in 0..3 {
            if self.c.weight() <= self.sheet.get(Stat::Carry) * 0.5 { break }
            self.look();
            let mut goods: BTreeMap<ItemId, u16> = BTreeMap::new();
            for s in self.c.bag.iter().flatten() { *goods.entry(s.item).or_default() += s.count }
            let all = |h: usize| goods.iter().map(|(i, n)| self.fetches(*i, *n, h)).sum::<f32>();
            let to = (0..3).max_by(|a, b| (all(*a) / (1.0 + self.road(self.at, *a, 0.0))).total_cmp(&(all(*b) / (1.0 + self.road(self.at, *b, 0.0))))).unwrap();
            if all(to) <= 0.0 { break }
            let seconds = f64::from(self.road(self.at, to, self.c.weight()) + COUNTER);
            self.pass(seconds);
            self.at = to;
            self.note("(road)".into(), 0.0, seconds, 0.0);
            self.sell_here(0.0);
        }
    }

    /// Sells what no other hold pays much better for, and lays gear on the stalls.
    fn sell_here(&mut self, patience: f32) {
        self.look();
        let mut goods: BTreeMap<ItemId, u16> = BTreeMap::new();
        for s in self.c.bag.iter().flatten() { *goods.entry(s.item).or_default() += s.count }
        for (i, n) in goods {
            if self.land.traded[i.0 as usize] {
                let here = self.fetches(i, n, self.at);
                if here > 0.0 && here >= (0..3).map(|h| self.fetches(i, n, h) * patience).fold(0.0, f32::max) { let _ = self.holds[self.at].trade(&mut self.c, i, n.min(self.room[&(self.at, i)]), false); }
                continue
            }
            let unix = 1_000_000 + self.now as u64;
            while let Some(p) = self.c.bag.iter().position(|s| s.as_ref().is_some_and(|s| s.item == i)) {
                let s = self.c.bag[p].clone().unwrap();
                let price = if alone().is_some() { (make::value(&s) as u32).clamp(1, TOWN_SPENDS) } else { (make::value(&s) * ASKS).max(1.0) as u32 };
                if (alone() != Some(false) || !is_gear(i)) && self.stalls[self.at].offer_of(Some(1), &mut self.c, Place::Bag(p as u8), s.count, price, unix).is_ok() { continue }
                // No place on the stalls: it waits in the bag, or goes to the shop when the bag is full.
                if self.c.bag.iter().filter(|b| b.is_none()).count() > 8 { break }
                if shop_sell(&mut self.c, Place::Bag(p as u8), s.count).is_err() { self.c.bag[p] = None }
            }
        }
    }

    /// A walk for raw things, as it would go: where it ends, what it brings, how long it takes.
    fn outing(&self, hold: usize, map: MapId, metres: f32, gate: [f32; 2]) -> Option<(Character, Vec<(u8, f64)>, Dice, f32, BTreeMap<ItemId, u32>, u32)> {
        let (mut c, mut nodes, mut dice) = (self.c.clone(), self.nodes[&map].clone(), self.dice.clone());
        let all = &self.land.nodes[&map];
        let (room, pace) = (self.sheet.get(Stat::Carry), numbers::pace(&self.sheet, 0.0));
        let road = self.road(self.at, hold, c.weight()) + metres / pace;
        let price: BTreeMap<ItemId, f32> = self.land.mean.iter().filter(|(t, _)| all.iter().any(|n| n.0.get().loot == **t)).flat_map(|(_, m)| m.iter().map(|(i, _)| (*i, self.best_sale(*i, 10) / 10.0))).collect();
        let mine = |n: NodeId| n.get().trade == self.trade || n.get().level == 1;
        let (mut t, mut here, mut haul, mut xp) = (road, gate, BTreeMap::new(), 0);
        while t < road + OUTING && c.weight() < room {
            let now = self.now + f64::from(t);
            let mut best: Option<(f32, usize, f32)> = None;
            for (k, (id, x, y)) in all.iter().enumerate() {
                if !mine(*id) || make::may_gather(&c, *id).is_err() || nodes[k].0 == 0 && nodes[k].1 > now { continue }
                let n = id.get();
                let left = f32::from(if nodes[k].0 == 0 { n.charges } else { nodes[k].0 });
                let walk = dist(here[0], here[1], *x, *y) * DETOUR / pace;
                let teaches = if n.trade == self.trade { self.teaches(n.xp, n.level) } else { 0.0 };
                let each = self.land.mean[&n.loot].iter().map(|(i, m)| price[i] * m).sum::<f32>() + teaches * self.eager;
                let rate = each * left / (walk + make::gather_seconds(&c, *id) * left);
                if best.is_none_or(|b| rate > b.0) { best = Some((rate, k, walk)) }
            }
            let Some((_, k, walk)) = best else { break };
            let (id, x, y) = all[k];
            if nodes[k].0 == 0 { nodes[k].0 = id.get().charges }
            t += walk;
            here = [x, y];
            while nodes[k].0 > 0 && c.weight() < room {
                t += make::gather_seconds(&c, id);
                nodes[k].0 -= 1;
                let g = make::gather(&mut c, id, &mut dice).unwrap();
                if id.get().trade == self.trade { xp += g.xp }
                for s in g.haul.things { let (i, n) = (s.item, u32::from(s.count)); if bag::give(&mut c, s).is_none() { *haul.entry(i).or_default() += n } }
                make::strain(&mut c, make::Strain::Work, &mut dice);
            }
            if nodes[k].0 == 0 { nodes[k].1 = self.now + f64::from(t) + f64::from(id.get().respawn) }
        }
        if haul.is_empty() { return None }
        t += dist(here[0], here[1], gate[0], gate[1]) * DETOUR / pace + metres / pace + COUNTER;
        Some((c, nodes, dice, t, haul, xp))
    }

    fn day(&mut self) {
        let end = self.now + HOURS * 3600.0;
        self.collect();
        self.dress();
        let before = self.c.cells;
        while self.now < end {
            self.began = self.level();
            self.look();
            let batch = self.best_batch();
            let mut trip = None;
            for (hold, map, metres, gate) in &self.land.grounds {
                if f32::from(map.get().level[0]) > if self.stays { 1.0 } else { f32::from(self.c.level) + 2.0 } { continue }
                let Some(o) = self.outing(*hold, *map, *metres, *gate) else { continue };
                let cells: f32 = o.4.iter().map(|(i, n)| self.best_sale(*i, *n as u16)).sum();
                let rate = (cells + o.5 as f32 * self.eager) / o.3;
                if trip.as_ref().is_none_or(|t: &(f32, _, _, _, _)| rate > t.0) { trip = Some((rate, *hold, *map, cells, o)) }
            }
            match (batch, trip) {
                (Some(b), t) if t.as_ref().is_none_or(|t| b.rate >= t.0) => self.work(&b),
                (_, Some((_, hold, map, cells, (c, nodes, dice, seconds, _, xp)))) => {
                    (self.c, self.dice) = (c, dice);
                    self.nodes.insert(map, nodes);
                    self.pass(f64::from(seconds));
                    self.at = hold;
                    if self.tell { println!("  {:6.0} s  outing to {}, {cells:.0} cells in {seconds:.0} s", self.now, map.get().id) }
                    self.rows.entry(self.began).or_default().own += f64::from(cells);
                    self.note(format!("({})", map.get().id), f64::from(cells), f64::from(seconds), f64::from(xp));
                    if let Some(l) = self.fixed { self.c.trades.insert(self.trade, begins(l)); }
                    // Raw things stay in the bag when a batch wants them more than the exchange does.
                    self.look();
                    if self.best_batch().is_none_or(|b| !b.steps.iter().any(|(r, _)| r.get().takes.iter().any(|t| self.c.holds(t.0) > 0))) { self.sell() }
                }
                _ => self.pass(600.0),
            }
            if self.c.worn.iter().flatten().any(|s| s.wear > 60) { let _ = make::mend(&mut self.c, None); }
            self.dress();
        }
        self.lived += (self.c.cells.saturating_sub(before) as f32 * LIVING) as u32;
        self.c.cells -= (self.c.cells.saturating_sub(before) as f32 * LIVING) as u32;
        // The town looks at the stalls all day long.
        for _ in 0..22 { self.pass((24.0 - HOURS) * 3600.0 / 22.0) }
        self.morning();
    }
}

fn picked() -> Vec<TradeId> { let one = std::env::var("TRADE").ok(); TradeId::all().filter(|t| one.as_ref().is_none_or(|o| *o == t.get().id)).collect() }

fn main_work(row: &Row, n: usize) -> String {
    let mut by: Vec<_> = row.by.iter().filter(|b| b.1.0 > 0.0).collect();
    by.sort_by(|a, b| b.1.0.total_cmp(&a.1.0));
    by.iter().take(n).map(|(k, v)| format!("{k} {:.0}%", v.0 / row.cells.max(1.0) * 100.0)).collect::<Vec<_>>().join(", ")
}

/// Cells an hour of a week at one level, after a week to fill the stalls.
fn week(land: &Land, trade: TradeId, level: u8, stays: bool) -> Row {
    let mut sum = Row::default();
    for seed in 1..=2 {
        let mut l = Life::new(land, trade, seed * 97, 0.0, Some(level), stays);
        for _ in 0..7 { l.day() }
        l.collect();
        l.rows.clear();
        l.lived = 0;
        let before = f64::from(l.c.cells);
        for _ in 0..7 { l.day() }
        l.collect();
        let r = l.rows.remove(&level).unwrap_or_default();
        sum.real += f64::from(l.c.cells) + f64::from(l.lived) - before;
        (sum.hours, sum.cells, sum.bought, sum.own, sum.xp) = (sum.hours + r.hours, sum.cells + r.cells, sum.bought + r.bought, sum.own + r.own, sum.xp + r.xp);
        for (k, v) in r.by { let s = sum.by.entry(k).or_default(); *s = (s.0 + v.0, s.1 + v.1) }
    }
    sum
}

/// Does all the work on as many threads as there are (`THREADS`), and gives the answers in order.
fn all_at_once<J: Sync, A: Send>(jobs: &[J], f: impl Fn(&J) -> A + Sync) -> Vec<A> {
    let threads = std::env::var("THREADS").ok().and_then(|t| t.parse().ok()).unwrap_or_else(|| std::thread::available_parallelism().map_or(1, usize::from));
    let (next, done) = (AtomicUsize::new(0), Mutex::new(BTreeMap::new()));
    std::thread::scope(|s| for _ in 0..threads.min(jobs.len()) { s.spawn(|| loop { let i = next.fetch_add(1, Ordering::Relaxed); let Some(j) = jobs.get(i) else { break }; let a = f(j); done.lock().unwrap().insert(i, a); }); });
    done.into_inner().unwrap().into_values().collect()
}

#[test]
#[ignore = "a table"]
fn a_week_at_each_level() {
    let step = std::env::var("STEP").ok().and_then(|s| s.parse().ok()).unwrap_or(1);
    let land = Land::read();
    let jobs: Vec<(TradeId, u8)> = picked().into_iter().flat_map(|t| (1..=TOP_TRADE).step_by(step).map(move |l| (t, l))).collect();
    let rows = all_at_once(&jobs, |(t, l)| [false, true].map(|stays| week(&land, *t, *l, stays)));
    let mut best = [0.0f64; 2];
    for ((trade, level), rows) in jobs.iter().zip(&rows) {
        if *level == 1 { println!("\n{}: cells an hour of work, two hours a day for a week, alone in the trade: free to walk, and never beyond the Verge", trade.get().name); best = [0.0; 2] }
        print!("{level:3}");
        for (k, r) in rows.iter().enumerate() {
            let (rate, crafts) = (r.real / r.hours.max(0.1), r.by.iter().filter(|b| !b.0.starts_with('(')).map(|b| b.1.0).sum::<f64>() / r.cells.max(1.0));
            print!(" {rate:6.0}{} {:3.0}% made  {:<62}", if rate < best[k] * 0.97 { "-" } else { " " }, crafts * 100.0, main_work(r, 3));
            best[k] = best[k].max(rate);
        }
        let new = RecipeId::all().filter(|k| k.get().trade == *trade && k.get().level == *level).map(|k| k.get().id.as_str()).chain(NodeId::all().filter(|n| n.get().trade == *trade && n.get().level == *level).map(|n| n.get().id.as_str()));
        println!(" {}", new.collect::<Vec<_>>().join(", "));
    }
}

#[test]
#[ignore = "a table"]
fn the_way_to_the_top() {
    let land = Land::read();
    let trades = picked();
    let eager = std::env::var("EAGER").ok().and_then(|e| e.parse().ok()).unwrap_or(0.4);
    let lives = all_at_once(&trades, |t| {
        let mut l = Life::new(&land, *t, 5, eager, None, std::env::var("STAYS").is_ok());
        let mut day = 0;
        while l.level() < TOP_TRADE && day < 90 { l.day(); day += 1 }
        (l.level(), day, l.c.cells, l.rows)
    });
    for (trade, (level, days, cells, rows)) in trades.iter().zip(lives) {
        println!("\n{}: level {level} after {days} days of two hours, {cells} cells in hand", trade.get().name);
        let mut hours = 0.0;
        for (level, r) in &rows { hours += r.hours; println!("{level:3} {:6.1} h, {hours:5.1} in all  {:6.0} cells an hour  {:4.0} xp a minute  {}", r.hours, r.cells / r.hours.max(0.01), r.xp / r.hours.max(0.01) / 60.0, main_work(r, 4)) }
    }
}

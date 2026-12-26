//! Work: a list of orders that a hand repeats while nobody asks, and the tally of what came of it.

use crate::errand::Job;
use crate::glance::{Errand, State};
use crate::body::{Body, Side};
use crate::zone::{Thing, What, Zone};
use crate::{Key, World};
use econ::tale::{self, Turn};
use econ::{bag, make, market};
use rules::content::{Act, DamageKind, Desk, Effect, Family, Goal, ItemId, ItemKind, LootId, MapId, MapKind, Monster, MonsterId, NodeId, NpcId, RecipeId, Slot, Stat};
use rules::numbers::{BAG, Sheet, stopped};
use rules::wire::{Doing, Eid, News, Place, Up};
use rules::person::{Progress, Stack};
use rules::{Character, STEP, TICKS, dist};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, VecDeque};

/// Orders of one list, and hours that work goes on at most.
pub const ORDERS: usize = 12;
pub const HOURS: f32 = 8.0;
/// Falls in a row that end it, and errands in a row that may fail.
const FALLS: u8 = 3;
/// Metres at which a gathering hand minds a creature that turns to it, and at which it is too late to leave.
const SHY: f32 = 16.0;
const CAUGHT: f32 = 3.0;
/// The most that the creatures around a place may cost, as a share of life, for a hand to work there.
pub const GUARDED: f32 = 1.0 - SPARE;
/// How often, every five seconds, it looks whether something has grown back.
const GROW: u32 = 18;
/// Steps that a hand stands at something without a wound, a step or a find before it lets go of it.
const STILL: u32 = 25 * TICKS;
/// Seconds of a round at work and of the way across a map, roughly.
const ROUND: f32 = 400.0;
const WAY: f32 = 60.0;
/// Steps that it stays away after it has left a map in a chase.
const CALM: u32 = 12 * TICKS;
/// Steps that it fights on when those who are after it are in its way.
const STANDS: u32 = 8 * TICKS;
/// Share of its charge at which a hand without cells turns home.
pub const LOW: f32 = 0.2;
/// Share of its life that a hand means to have left after a fight: one that gathers, and one that hunts.
const SPARE: f32 = 0.5;
const BOLD: f32 = 0.2;
/// Steps for which it stays away from where it fell or was chased.
const WARY: u32 = 600 * TICKS;
/// Charge that a warm cell gives a hand in a hold, and what may be missing before another one goes in.
pub const CELL: f32 = 90.0;
const LACK: f32 = 60.0;
/// Rounds in a row without anything done that end the work.
const EMPTY: u8 = 2;

pub fn warm_cell() -> Option<ItemId> { ItemId::find("warm_cell") }
const TRIES: u8 = 4;
/// Names that a tally keeps.
const MET: usize = 40;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Order {
    /// To a named place of the map.
    Place { name: String },
    /// To another map, over as many as it takes.
    Travel { to: MapId },
    /// Works nodes of a kind, or any it can, until the bag is so full, in percent.
    Gather {
        node: Option<NodeId>,
        /// Only from what can give this good, until the bag holds so many of it.
        #[serde(default)] item: Option<ItemId>,
        #[serde(default)] count: Option<u16>,
        until: u8,
    },
    /// Fights creatures of a kind, or any, and takes what they leave, until the bag is so full.
    Hunt { monster: Option<MonsterId>, until: u8 },
    /// Makes things at the station of this map. Zero is as many as it has the materials for.
    Make { recipe: RecipeId, count: u16 },
    /// Sells one good, or all of the bag but what one uses up, where it brings most here, and keeps some of each. Gear that is
    /// not worn goes too. `least` is what one has to bring at least, on average over what it sells at once.
    Sell { item: Option<ItemId>, keep: u16, #[serde(default)] least: Option<f32> },
    /// Buys until it holds so many. `most` is what one may cost at most, with all charges, on average over what it buys at once.
    Buy { item: ItemId, count: u16, #[serde(default)] most: Option<f32> },
    /// Has all that it wears mended by whoever does that here, with parts of the bag and the rest for cells.
    Mend,
    /// Puts one good, or all but what one uses up, into the stash of another character of the account.
    HandOver { to: String, item: Option<ItemId> },
    /// Takes one good, or all but what one uses up, out of its own stash at the lockers, as much as it carries without slowing.
    /// Waits half a minute at an empty one.
    Fetch { item: Option<ItemId> },
    /// Fills up on warm cells in a hold, from the bag or bought there, or waits for the charge when it has no means. Elsewhere it
    /// uses cells of the bag.
    Charge,
}

/// Ends after so many rounds or hours, whichever comes first, and after eight hours at the latest.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Plan { pub orders: Vec<Order>, #[serde(default)] pub rounds: Option<u16>, #[serde(default)] pub hours: Option<f32> }

/// How far work has come. It can be kept and taken up again.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Shift {
    pub plan: Plan,
    /// The order it is at, and rounds that are over.
    pub order: usize,
    pub round: u16,
    /// Seconds left.
    pub left: f32,
    pub state: State,
    /// What it is doing, or why it stopped.
    pub note: String,
    /// The map where the order began, to go back to after a fall.
    pub ground: Option<MapId>,
    /// Falls since the last order that came to its end.
    pub falls: u8,
}

/// What a hand did since somebody last asked.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Tally {
    /// Taken, gathered and bought.
    pub gained: BTreeMap<ItemId, u32>,
    pub made: BTreeMap<ItemId, u32>,
    pub sold: BTreeMap<ItemId, u32>,
    pub handed: BTreeMap<ItemId, u32>,
    /// Dropped in a fall.
    pub lost: BTreeMap<ItemId, u32>,
    pub earned: u64,
    pub spent: u64,
    /// Of what was spent, the charge for handling at exchanges.
    pub handling: u64,
    /// Eaten, drunk, put in or worn on.
    pub used: BTreeMap<ItemId, u32>,
    pub slain: BTreeMap<MonsterId, u32>,
    /// People and hands that came near.
    pub met: Vec<String>,
    pub falls: u32,
    pub rounds: u32,
    /// Who brought it down and where, and how many times.
    pub fell: BTreeMap<String, u32>,
    /// Orders that were over without anything done: why, and how many times.
    pub left_out: BTreeMap<String, u32>,
    /// Rounds of trade that lost cells, with what was paid and what came back. The last ten.
    pub losses: Vec<String>,
    /// Creatures slain, and how many of them gave less because they are far below the hand.
    pub finds: u32,
    pub thin: u32,
    /// The field that would bring more than the one it last worked on.
    pub better: Option<String>,
    /// The field where it hunts better in a crew than alone.
    pub together: Option<String>,
    /// Why work last stopped.
    pub stopped: Option<String>,
}

impl Tally {
    /// Adds what came after it.
    pub fn add(&mut self, later: Tally) {
        for (mine, its) in [(&mut self.gained, later.gained), (&mut self.made, later.made), (&mut self.sold, later.sold), (&mut self.handed, later.handed), (&mut self.lost, later.lost), (&mut self.used, later.used)] { for (k, n) in its { *mine.entry(k).or_default() += n } }
        for (k, n) in later.fell { *self.fell.entry(k).or_default() += n }
        for l in later.losses { self.lose(l) }
        for (k, n) in later.left_out { *self.left_out.entry(k).or_default() += n }
        for (k, n) in later.slain { *self.slain.entry(k).or_default() += n }
        for n in later.met { if self.met.len() < MET && !self.met.contains(&n) { self.met.push(n) } }
        self.earned += later.earned;
        self.spent += later.spent;
        self.handling += later.handling;
        self.falls += later.falls;
        self.rounds += later.rounds;
        self.finds += later.finds;
        self.thin += later.thin;
        self.better = if later.finds > 0 { later.better } else { self.better.take() };
        self.together = if later.finds > 0 { later.together } else { self.together.take() };
        self.stopped = later.stopped.or(self.stopped.take());
    }
    fn lose(&mut self, how: String) { if self.losses.len() >= 10 { self.losses.remove(0); } self.losses.push(how) }
}

pub struct Running {
    pub shift: Shift,
    /// Steps to wait before the next look.
    wait: u32,
    /// Where it stands, and since when.
    stood: ([f32; 2], u32),
    tries: u8,
    /// What cannot be reached.
    skip: Vec<Eid>,
    down: bool,
    /// Where it fell.
    fell: Option<MapId>,
    /// Its falls in a row: who, whether that is a name, and where.
    graves: Vec<(String, bool, String)>,
    /// Where it fell or was chased, and at which step.
    wary: Vec<(MapId, [f32; 2], u32)>,
    /// Step at which it last looked for a way out of a chase.
    fled: u32,
    /// Until this step it stands and fights, because it did not get past them.
    stands: u32,
    /// Whether its low charge has been heard.
    low: bool,
    /// It has waited at an empty locker.
    waited: bool,
    /// Times that it waited for something to grow back.
    idles: u32,
    /// Why the last order that did nothing did nothing.
    why: Option<String>,
    /// It rests until it is fit to go on.
    mends: bool,
    /// Something was made, sold or bought by this order.
    some: bool,
    /// Step at which something was asked of the server.
    asked: Option<u32>,
    /// Step at which the round began, and whether something came of it.
    since: u32,
    use_of_it: bool,
    /// Rounds in a row in which nothing was done, and the price that stood in the way last.
    empty: u8,
    unmet: Option<String>,
    /// The trade of this round, and rounds in a row that lost cells.
    book: Book,
    losing: u8,
    /// It has stopped buying what it trades in, and why.
    shy: Option<String>,
}

/// What a round of trade began with, paid and brought.
#[derive(Default)]
struct Book { purse: u32, held: BTreeMap<ItemId, u32>, paid: BTreeMap<ItemId, (u32, u64)>, got: BTreeMap<ItemId, (u32, u64)>, given: BTreeMap<ItemId, u32> }

impl Running {
    /// Leaves somebody alone until the next order.
    pub fn give_up(&mut self, who: Eid) { if !self.leaves_be(who) { self.skip.push(who) } }
    pub fn leaves_be(&self, who: Eid) -> bool { self.skip.contains(&who) }
}

impl Book { fn new(c: &Character, goods: &[ItemId]) -> Book { Book { purse: c.cells, held: goods.iter().map(|i| (*i, c.holds(*i))).collect(), ..Book::default() } } }

impl Plan {
    /// What becomes of a good: itself, or what the list makes of it.
    fn outlets(&self, item: ItemId) -> Vec<ItemId> {
        let sold = |i: ItemId| self.orders.iter().any(|o| match o { Order::Sell { item: Some(s), .. } => *s == i, Order::Sell { item: None, .. } => wares(i), _ => false });
        let made = self.orders.iter().filter_map(|o| if let Order::Make { recipe, .. } = o { let r = recipe.get(); r.takes.iter().any(|t| t.0 == item).then_some(r.gives.0) } else { None });
        std::iter::once(item).chain(made).filter(|i| sold(*i)).collect()
    }
    /// Goods that it buys to sell again, as they are or worked.
    fn trades(&self) -> Vec<ItemId> { let mut all: Vec<ItemId> = self.orders.iter().filter_map(|o| if let Order::Buy { item, .. } = o { (!self.outlets(*item).is_empty()).then_some(*item) } else { None }).collect(); all.sort(); all.dedup(); all }
    /// A single thing to do, not work.
    fn once(&self) -> bool { self.orders.len() == 1 && self.rounds == Some(1) }
    /// Whether something else than trade fills the bag.
    fn earns(&self) -> bool { self.orders.iter().any(|o| matches!(o, Order::Gather { .. } | Order::Hunt { .. } | Order::Fetch { .. })) }
}

/// A price for one, with a decimal.
fn each(b: (u32, u64)) -> f64 { (b.1 as f64 / f64::from(b.0.max(1)) * 10.0).round() / 10.0 }

impl Shift {
    pub fn new(plan: Plan) -> Result<Shift, String> {
        if plan.orders.is_empty() { return Err("There is no order in the list.".into()) }
        if plan.orders.len() > ORDERS { return Err(format!("A list holds {ORDERS} orders.")) }
        if plan.rounds == Some(0) || plan.hours.is_some_and(|h| h.is_nan() || h <= 0.0) { return Err("That would be over before it began.".into()) }
        if plan.orders.iter().any(|o| matches!(o, Order::Gather { until, .. } | Order::Hunt { until, .. } if !(1..=100).contains(until))) { return Err("How full the bag gets is a number from 1 to 100.".into()) }
        if plan.orders.iter().any(|o| matches!(o, Order::Gather { item: None, count: Some(_), .. })) { return Err("A number to gather needs the good that is counted.".into()) }
        if plan.orders.iter().any(|o| matches!(o, Order::Sell { least: Some(l), .. } | Order::Buy { most: Some(l), .. } if !l.is_finite() || *l <= 0.0)) { return Err("A limit is a number of cells for one, above 0.".into()) }
        let left = plan.hours.unwrap_or(HOURS).min(HOURS) * 3600.0;
        Ok(Shift { plan, order: 0, round: 0, left, state: State::Going, note: String::new(), ground: None, falls: 0 })
    }
}

/// How full a bag is, by places or by the weight that is left to it, from 0 to 1.
pub fn fullness(c: &Character, s: &Sheet) -> f32 {
    let worn: f32 = c.worn.iter().flatten().map(Stack::weight).sum();
    (c.bag.iter().flatten().count() as f32 / BAG as f32).max((c.weight() - worn) / (s.get(Stat::Carry) - worn).max(1.0)).min(1.0)
}

/// What one work of a node is worth on average, in cells.
fn worth(table: LootId, deep: u8) -> f32 {
    let mean = |r: [f32; 2]| (r[0] + r[1]) / 2.0;
    let t = table.get();
    mean(t.cells.map(|c| c as f32)) + t.rolls.iter().map(|r| r.chance.min(1.0) * mean(r.count.map(f32::from)) * (r.item.map_or(0.0, |i| i.get().value as f32) + r.gear.map_or(0.0, scrap) + r.table.filter(|_| deep > 0).map_or(0.0, |t| worth(t, deep - 1)))).sum::<f32>()
}

/// What a shop pays for found gear of some levels on average, roughly.
fn scrap(levels: [u8; 2]) -> f32 {
    let (sum, n) = rules::numbers::gear(levels).fold((0.0, 0.0f32), |(sum, n), i| (sum + i.get().value as f32, n + 1.0));
    sum / n.max(1.0) * 0.15
}

/// How many of a good one work of a node gives on average.
fn gives(table: LootId, item: ItemId, deep: u8) -> f32 {
    table.get().rolls.iter().map(|r| r.chance.min(1.0) * (f32::from(r.count[0]) + f32::from(r.count[1])) / 2.0 * (f32::from(u8::from(r.item == Some(item))) + r.table.filter(|_| deep > 0).map_or(0.0, |t| gives(t, item, deep - 1)))).sum()
}

/// Damage a second of a creature, roughly. A hand walks out of more than half of what beasts and machines do, and people are
/// better at it: `what_a_fight_costs` among the trials compares this with fights.
fn bite(m: &Monster) -> f32 {
    let lands = if m.family == Family::Person { 0.8 } else { 0.4 };
    let power = |a: &Act| match a { Act::Strike { power, .. } | Act::Shoot { power, .. } | Act::Blast { power, .. } | Act::Dash { power, .. } | Act::Chain { power, .. } => *power, Act::Field { power, .. } | Act::Beam { power, .. } => power * 2.0, _ => 0.0 };
    m.skills.iter().map(|t| { let k = t.skill.get(); k.acts.iter().map(power).sum::<f32>() / (k.windup + k.recover + k.rest).max(0.5) }).sum::<f32>() * lands
}

/// Seconds that a body needs to bring another down, roughly.
fn seconds(b: &Body, q: &Body) -> f32 {
    let n = &b.nums;
    let deals = (n.damage[0] + n.damage[1]) / 2.0 * n.might * n.speed * if b.spent() { 0.7 } else { 1.0 };
    let plain = matches!(n.harm, DamageKind::Blunt | DamageKind::Pierce);
    let through = (1.0 - q.nums.resist[n.harm as usize]) * if plain { 1.0 - stopped(q.nums.armor, b.level) } else { 1.0 };
    q.life / (deals * through).max(0.1)
}

impl Zone {
    /// Share of a whole life that a fight against some creatures costs a body, roughly.
    pub fn risk(&self, a: usize, foes: &[usize]) -> f32 {
        let b = &self.bodies[a];
        // Company takes some of the blows and gives some.
        let mates = self.near(b.x, b.y, 14.0).into_iter().filter(|&i| i != a && self.bodies[i].person() && self.bodies[i].alive()).count();
        self.costs(b, foes) / (1 + mates) as f32
    }

    /// The same for a body alone, which may stand on another map.
    fn costs(&self, b: &Body, foes: &[usize]) -> f32 {
        let mut all: Vec<(f32, f32)> = foes.iter().filter_map(|&i| {
            let q = &self.bodies[i];
            let m = q.mind.as_ref()?.kind.get();
            Some((seconds(b, q), bite(m) * q.nums.might * (1.0 - stopped(b.nums.armor, q.level)) * crate::cast::above(b.level, q.level)))
        }).collect();
        // The one that falls soonest goes first, and the others bite meanwhile.
        all.sort_by(|p, q| p.0.total_cmp(&q.0));
        let mut left: f32 = all.iter().map(|f| f.1).sum();
        let mut lost = 0.0;
        for (seconds, bites) in all { lost += seconds * left; left -= bites }
        lost / b.top.max(1.0)
    }

    /// What the creatures around a place would cost a body.
    pub fn guarded(&self, a: usize, at: [f32; 2]) -> f32 {
        let near: Vec<usize> = self.near(at[0], at[1], 11.0).into_iter().filter(|&i| self.bodies[i].alive() && self.bodies[i].mind.as_ref().is_some_and(|m| m.owner.is_none())).collect();
        self.risk(a, &near)
    }

    /// Whether a body outlives those who are after it, as it is now.
    pub fn wins(&self, a: usize) -> bool {
        let b = &self.bodies[a];
        let foes: Vec<usize> = self.near(b.x, b.y, SHY).into_iter().filter(|&i| self.bodies[i].alive() && self.bodies[i].mind.as_ref().is_some_and(|m| m.target == Some(b.id))).collect();
        self.risk(a, &foes) < b.share()
    }

    /// Whether a hunting hand goes for a creature, with those that stand by it.
    pub fn takes_on(&self, a: usize, prey: usize) -> bool {
        let pack = self.pack(prey);
        !pack.iter().any(|&i| self.bodies[i].boss) && self.bodies[a].share() - self.risk(a, &pack) > BOLD
    }

    fn pack(&self, prey: usize) -> Vec<usize> { let q = &self.bodies[prey]; self.wild(q.x, q.y, 9.0) }

    /// Creatures around a point, also on a map that sleeps, where `near` knows nobody.
    fn wild(&self, x: f32, y: f32, r: f32) -> Vec<usize> {
        let of = |i: &usize| { let q = &self.bodies[*i]; q.alive() && q.side == Side::Wild };
        if self.sorted { self.near(x, y, r).into_iter().filter(of).collect() } else { (0..self.bodies.len()).filter(|&i| self.bodies[i].far(x, y) - self.bodies[i].r <= r).filter(of).collect() }
    }

    /// Cells a second that a creature brings somebody who stands so far from it. Blood is paid for with rest.
    fn pays(&self, c: &Character, b: &Body, prey: usize, far: f32) -> f32 {
        let q = &self.bodies[prey];
        let Some(m) = q.mind.as_ref().map(|m| m.kind.get()) else { return 0.0 };
        worth(m.loot, 3) * make::finds(c, q.level) / (far / b.nums.pace[1].max(1.0) + seconds(b, q) + self.costs(b, &self.pack(prey)) * 30.0 + 2.0)
    }

    /// The next prey of a hunting hand, among those that it takes on: the nearest, and what it finds less on counts as farther.
    pub fn best_prey(&self, a: usize, c: &Character, all: &[(f32, usize)]) -> Option<usize> {
        let mut by: Vec<(f32, usize)> = all.iter().map(|&(far, i)| ((far + 6.0) / make::finds(c, self.bodies[i].level), i)).collect();
        by.sort_by(|p, q| p.0.total_cmp(&q.0));
        by.into_iter().map(|p| p.1).find(|&i| self.takes_on(a, i))
    }

    /// Cells a second that an order to hunt or to gather brings a body of full life on this map, whether it is here or not.
    pub fn yields(&self, c: &Character, b: &Body, order: &Order) -> f32 { match order { Order::Hunt { monster, .. } => self.hunting(c, b, *monster), Order::Gather { node, item, .. } => self.gathering(c, b, *node, *item), _ => 0.0 } }

    /// Whether a body of full life outlives a creature with those that stand by it.
    fn bears(&self, b: &Body, prey: usize) -> bool { let pack = self.pack(prey); !pack.iter().any(|&i| self.bodies[i].boss) && 1.0 - self.costs(b, &pack) > BOLD }

    /// The creatures of the map that no person leads and no fight of many is about.
    fn beasts(&self) -> impl Iterator<Item = usize> { (0..self.bodies.len()).filter(|&i| { let q = &self.bodies[i]; q.alive() && q.side == Side::Wild && !q.boss && q.mind.as_ref().is_some_and(|m| m.owner.is_none()) }) }

    /// How freely a body works here, from 0 to 1. What it cannot take on comes after it all the same.
    fn tame(&self, b: &Body) -> f32 { let (fit, all) = self.beasts().fold((0.0, 0.0f32), |(fit, all), i| (fit + f32::from(u8::from(self.bears(b, i))), all + 1.0)); fit / all.max(1.0) }

    fn hunting(&self, c: &Character, b: &Body, of: Option<MonsterId>) -> f32 {
        let fit: Vec<usize> = self.beasts().filter(|&i| of.is_none_or(|m| self.bodies[i].kind() == Some(m)) && self.bears(b, i)).collect();
        let tame = self.tame(b);
        if fit.is_empty() || tame < 0.2 { return 0.0 }
        let apart = (self.map.w as f32 * self.map.h as f32 / fit.len() as f32).sqrt();
        // Hunters leave the field of beginners to beginners, and ground where nearly everything is too much for them.
        let own = match c.level.saturating_sub(self.level[1]) { 0..=2 => 1.0, 3 => 0.35, 4..=7 => 0.1, _ => 0.02 };
        fit.iter().map(|&i| self.pays(c, b, i, apart)).sum::<f32>() / fit.len() as f32 * tame * own
    }

    fn gathering(&self, c: &Character, b: &Body, of: Option<NodeId>, item: Option<ItemId>) -> f32 {
        let right = |n: NodeId| of.is_none_or(|k| k == n) && item.is_none_or(|i| gives(n.get().loot, i, 3) > 0.0) && make::may_gather(c, n).is_ok();
        let all: Vec<(NodeId, f32)> = self.things.iter().filter_map(|t| if let What::Node { node, .. } = t.what { right(node).then(|| (node, self.costs(b, &self.wild(t.x, t.y, 11.0)))) } else { None }).collect();
        let fit: Vec<(NodeId, f32)> = all.iter().copied().filter(|n| n.1 <= GUARDED).collect();
        if fit.is_empty() { return 0.0 }
        let apart = (self.map.w as f32 * self.map.h as f32 / fit.len() as f32).sqrt();
        let pays = |&(n, risk): &(NodeId, f32)| { let works = f32::from(n.get().charges); worth(n.get().loot, 3) * works / (apart / b.nums.pace[1].max(1.0) + risk * 30.0 + works * make::gather_seconds(c, n)) };
        fit.iter().map(pays).sum::<f32>() / fit.len() as f32 * self.tame(b).sqrt() * fit.len() as f32 / all.len() as f32
    }
}

/// What an order without a good means: all of the bag that one does not eat, drink or charge with, gear too.
fn wares(item: ItemId) -> bool { item.get().kind != ItemKind::Consumable }

/// A name with the article that it needs.
fn one(who: &str, named: bool) -> String { if named { who.into() } else { format!("{} {who}", if who.starts_with(['A', 'E', 'I', 'O', 'U']) { "an" } else { "a" }) } }

/// How three falls in a row are told: to whom and where.
fn epitaph(graves: &[(String, bool, String)]) -> String {
    let mut by: BTreeMap<String, usize> = BTreeMap::new();
    for g in graves { *by.entry(one(&g.0, g.1)).or_default() += 1 }
    let mut by: Vec<_> = by.into_iter().collect();
    by.sort_by_key(|b| std::cmp::Reverse(b.1));
    let times = |n: usize| match n { 1 => "once".into(), 2 => "twice".into(), n => format!("{n} times") };
    let told = if let [(who, _)] = &by[..] { format!("each time to {who}") } else { by.iter().enumerate().map(|(i, (who, n))| format!("{}{} to {who}", if i == 0 { "" } else if i + 1 == by.len() { " and " } else { ", " }, times(*n))).collect() };
    let last = graves.last().map_or("", |g| g.2.as_str());
    format!("It fell three times in a row, {told}, {}{last}.", if graves.iter().all(|g| g.2 == last) { "" } else { "the last time " })
}

/// Whether a talk with somebody leads to a desk, over a few answers. Who meets a hand for the first time has more to say.
fn leads(c: &Character, npc: NpcId, desk: Desk, now: u64) -> bool {
    let Some(first) = tale::open(c, npc, now) else { return false };
    let mut open = VecDeque::from([(c.clone(), first)]);
    let mut tries = 0;
    while let Some((c, talk)) = open.pop_front() {
        for a in 0..talk.answers.len() as u8 {
            tries += 1;
            if tries > 60 { return false }
            let mut c = c.clone();
            let Ok((next, turns)) = tale::answer(&mut c, &talk, a, now) else { continue };
            if turns.iter().any(|t| matches!(t, Turn::Open(d) if *d == desk)) { return true }
            if let Some(t) = next { open.push_back((c, t)) }
        }
    }
    false
}

enum Next { /** Something goes on: look again soon. */ Busy, /** Look again after so many seconds. */ Wait(f32, String), Over, /** Over, and nothing could be done. */ Idle(String), Stop(String) }
use Next::{Busy, Idle, Over, Stop, Wait};

impl World {
    /// The field where an order to hunt or to gather brings a hand the most: what it can bear there, what it finds there at its
    /// level, and the way.
    pub fn ground_for(&self, key: Key, order: &Order) -> Option<MapId> {
        let (p, z, a) = self.whose(key)?;
        let (b, c) = (&z.bodies[a], &p.c);
        let mut ways = VecDeque::from([(p.zone, 0u32)]);
        let mut seen = vec![p.zone];
        let mut best: Option<(f32, MapId)> = None;
        while let Some((i, far)) = ways.pop_front() {
            let z = &self.zones[i];
            let map = z.map.id;
            if map.get().kind != MapKind::Hold {
                let rate = z.yields(c, b, order) * ROUND / (ROUND + 2.0 * WAY * far as f32);
                if rate > 0.0 && best.is_none_or(|b| rate > b.0) { best = Some((rate, map)) }
            }
            for q in &z.map.portals {
                let Some(&next) = self.at.get(&q.to) else { continue };
                if seen.contains(&next) || q.to.get().level[0] > c.level + 2 || q.needs.as_ref().is_some_and(|f| tale::flag(c, f) == 0) { continue }
                seen.push(next);
                ways.push_back((next, far + 1));
            }
        }
        best.map(|b| b.1)
    }

    /// A list that is given in a hold and names no map gets the way to the field that suits the hand, and back.
    fn find_ground(&self, key: Key, plan: &mut Plan) {
        let Some((p, z, _)) = self.whose(key) else { return };
        let works = |o: &Order| matches!(o, Order::Hunt { .. } | Order::Gather { .. });
        if !z.hold || plan.orders.iter().any(|o| matches!(o, Order::Travel { .. })) { return }
        let (Some(first), Some(last)) = (plan.orders.iter().position(works), plan.orders.iter().rposition(works)) else { return };
        let Some(to) = self.ground_for(key, &plan.orders[first]) else { return };
        plan.orders.insert(last + 1, Order::Travel { to: p.c.map });
        plan.orders.insert(first, Order::Travel { to });
    }

    /// Better ground for a hand that has outgrown the map where it is.
    fn outgrown(&self, key: Key, order: &Order) -> Option<MapId> {
        let (p, z, a) = self.whose(key)?;
        if !p.robot || z.hold || p.c.level <= z.level[1] { return None }
        let brings = |z: &Zone, m: &Body| z.yields(&p.c, m, order);
        let b = &z.bodies[a];
        self.ground_for(key, order).filter(|m| *m != p.c.map && brings(&self.zones[self.at[m]], b) > 1.2 * brings(z, b))
    }

    /// Levels at which three hunt better together, from `what_hands_earn`.
    pub const CREWS: std::ops::RangeInclusive<u8> = 15..=22;

    /// Where a lookout, a fitter and a porter in one crew bring more than the same three alone, for a hand that hunts by itself.
    pub fn together(&self, key: Key, order: &Order) -> Option<MapId> {
        let p = self.people.get(&key)?;
        if !p.robot || p.crew.is_some() || !matches!(order, Order::Hunt { .. }) || !Self::CREWS.contains(&p.c.level) { return None }
        MapId::find("lowwater").filter(|m| self.at.contains_key(m))
    }

    pub fn take_up(&mut self, key: Key, mut shift: Shift) -> Result<(), String> {
        let Some(p) = self.people.get(&key) else { return Err("Nobody has this key.".into()) };
        if shift.order >= shift.plan.orders.len() || shift.left.is_nan() { return Err("That is not work that was begun.".into()) }
        for o in &shift.plan.orders {
            match o {
                Order::Travel { to } if !self.at.contains_key(to) => return Err(format!("There is no way to {}.", to.get().name)),
                Order::Gather { node: Some(n), .. } => make::may_gather(&p.c, *n)?,
                Order::Make { recipe, .. } if make::level(&p.c, recipe.get().trade) < recipe.get().level => { let q = recipe.get(); return Err(format!("{} needs {} {}, and it has {}.", q.gives.0.get().name, q.trade.get().name, q.level, make::level(&p.c, q.trade))) }
                _ => {}
            }
        }
        if shift.state != State::Going { return Err("That work is over.".into()) }
        self.find_ground(key, &mut shift.plan);
        shift.left = shift.left.min(HOURS * 3600.0);
        self.halt(key, None);
        let since = self.tick;
        let p = self.people.get_mut(&key).unwrap();
        let book = Book::new(&p.c, &shift.plan.trades());
        p.job = None;
        p.tally.stopped = None;
        p.shift = Some(Running { shift, wait: 0, stood: ([0.0; 2], since), tries: 0, skip: vec![], down: false, fell: None, graves: vec![], wary: vec![], fled: 0, stands: 0, low: false, mends: false, waited: false, idles: 0, why: None, some: false, asked: None, since, use_of_it: false, empty: 0, unmet: None, book, losing: 0, shy: None });
        if self.people[&key].robot { self.sound(key, "hand_rises") }
        Ok(())
    }

    pub fn end_shift(&mut self, key: Key, state: State, why: &str) {
        let Some(p) = self.people.get_mut(&key) else { return };
        let Some(r) = p.shift.as_mut().filter(|r| r.shift.state == State::Going) else { return };
        (r.shift.state, r.shift.note) = (state, why.into());
        p.note_down(|l| l.stopped = Some(why.into()));
        self.hear(key, format!("Work ended: {why}"));
    }

    pub fn refused(&mut self, key: Key, why: String) { if self.people.get(&key).and_then(|p| p.shift.as_ref()).is_some_and(|r| r.asked.is_some()) { self.end_errand(key, &why); self.end_shift(key, State::Failed, &why) } }

    /// What was asked of the server has been done.
    pub fn passed(&mut self, key: Key) { if let Some(r) = self.running(key) { if r.asked.take().is_some() { r.some = true } } }

    /// Something that everybody near a hand hears.
    pub fn sound(&mut self, key: Key, cue: &str) {
        let Some(zone) = self.people.get(&key).map(|p| p.zone) else { return };
        if let Some((x, y)) = self.body(key).map(|b| (b.x, b.y)) { self.zones[zone].say(x, y, News::Burst { look: cue.into(), x, y, size: 1.0 }) }
    }

    fn running(&mut self, key: Key) -> Option<&mut Running> { self.people.get_mut(&key)?.shift.as_mut() }

    /// One step of the work in hand.
    pub fn drive(&mut self, key: Key) {
        let tick = self.tick;
        if tick % TICKS == key % TICKS { self.meet(key) }
        let Some(p) = self.people.get_mut(&key) else { return };
        let Some(r) = p.shift.as_mut().filter(|r| r.shift.state == State::Going) else { return };
        r.shift.left -= STEP;
        if r.shift.left <= 0.0 { self.end_errand(key, "The time is over."); return self.end_shift(key, State::Done, "The time is over.") }
        let z = &self.zones[p.zone];
        let Some(a) = z.find(p.eid) else { return };
        if z.bodies[a].doing == Doing::Down {
            if !r.down {
                let b = &z.bodies[a];
                let map = &p.c.map.get().name;
                let (who, named) = b.bane.clone().unwrap_or(("something".into(), true));
                r.graves.push((who, named, z.whereabouts(b.x, b.y).map_or(format!("in {map}"), |n| format!("{n} in {map}"))));
                r.wary.push((p.c.map, [b.x, b.y], tick));
            }
            (r.down, r.fell) = (true, Some(p.c.map));
            r.shift.note = "It is down.".into();
            return;
        }
        let low = p.robot && !z.hold && z.bodies[a].charge < z.bodies[a].full * LOW;
        if std::mem::replace(&mut r.low, low) != low && low { return self.sound(key, "hand_low") }
        if std::mem::take(&mut r.down) {
            r.shift.falls += 1;
            (r.asked, r.tries, r.wait) = (None, 0, TICKS);
            r.skip.clear();
            // Nobody goes back at once to where everything is far above them.
            if r.fell.take().is_some_and(|m| m.get().level[0] > p.c.level + 3) { let g = &r.graves[r.graves.len() - 1]; let why = format!("It fell to {} {}, where everything is far above it.", one(&g.0, g.1), g.2); return self.end_shift(key, State::Failed, &why) }
            if r.shift.falls >= FALLS { let why = epitaph(&r.graves); return self.end_shift(key, State::Failed, &why) }
        }
        r.wait = r.wait.saturating_sub(1);
        if let Some(j) = p.job.as_ref().filter(|j| j.done()) { r.tries = 0; for w in j.left_out() { if !r.skip.contains(w) { r.skip.push(*w) } } }
        if tick % 5 != key % 5 || self.stands_still(key) || self.defend(key) { return }
        let p = &self.people[&key];
        if p.shift.as_ref().is_some_and(|r| r.wait > 0) { return }
        if p.work.is_some() { return }
        let (going, failed) = p.job.as_ref().map_or((false, None), Job::outcome);
        if going { return }
        if let Some(why) = failed {
            let who = p.job.as_ref().and_then(Job::whom);
            let p = self.people.get_mut(&key).unwrap();
            p.job = None;
            let r = p.shift.as_mut().unwrap();
            r.wait = TICKS;
            // One thing that does not work is left out. Without one, it is the order itself that fails.
            if let Some(w) = who { r.skip.push(w) } else { r.tries += 1 }
            if r.tries > TRIES { self.end_shift(key, State::Failed, &why) }
            return;
        }
        if self.mend(key) { return }
        let p = &self.people[&key];
        // After a fall the way back comes first.
        let here = p.c.map;
        let r = p.shift.as_ref().unwrap();
        let order = r.shift.plan.orders[r.shift.order].clone();
        let ground = r.shift.ground;
        // Those who were after it lose interest first.
        let hides = ground.is_some_and(|g| g != here) && !matches!(order, Order::Travel { .. }) && self.tick.wrapping_sub(r.fled) < CALM;
        let next = match (ground, &order) {
            _ if hides => Wait(2.0, "Waits until nobody is after it.".into()),
            (Some(g), o) if g != here && !matches!(o, Order::Travel { .. }) => self.send(key, Errand::Travel { to: g }, format!("On the way back to {}.", g.get().name)),
            _ => { if ground.is_none() { self.running(key).unwrap().shift.ground = Some(here) } self.follow(key, &order) }
        };
        match next {
            Busy => {}
            Wait(seconds, note) => { let steps = self.seconds(seconds); let r = self.running(key).unwrap(); (r.wait, r.shift.note) = (steps, note) }
            Stop(why) => self.end_shift(key, State::Failed, &why),
            Over => self.next_order(key),
            Idle(why) => { self.running(key).unwrap().why = Some(why.clone()); self.leave_out(key, why); self.next_order(key) }
        }
    }

    /// Something of the list that it did not do, or not to the end, for the report.
    fn leave_out(&mut self, key: Key, why: String) { if let Some(p) = self.people.get_mut(&key) { p.note_down(|l| *l.left_out.entry(why).or_default() += 1) } }

    fn next_order(&mut self, key: Key) {
        let tick = self.tick;
        let Some(p) = self.people.get_mut(&key) else { return };
        p.job = None;
        let r = p.shift.as_mut().unwrap();
        r.use_of_it |= r.some;
        (r.tries, r.some, r.waited, r.asked, r.idles) = (0, false, false, None, 0);
        r.skip.clear();
        r.graves.clear();
        let s = &mut r.shift;
        (s.ground, s.falls) = (None, 0);
        s.order += 1;
        if s.order < s.plan.orders.len() { return }
        s.order = 0;
        s.round = s.round.saturating_add(1);
        // A list of ways alone does nothing but walk, and that is what it is for.
        let works = s.plan.orders.iter().any(|o| !matches!(o, Order::Place { .. } | Order::Travel { .. } | Order::Charge | Order::Mend));
        // Who fetches waits for others, however long they take.
        let waits = s.plan.orders.iter().any(|o| matches!(o, Order::Fetch { .. }));
        r.empty = if r.use_of_it { 0 } else { r.empty.saturating_add(1) };
        let (enough, idle) = (s.plan.rounds.is_some_and(|n| s.round >= n), if works && !waits { r.empty >= EMPTY } else { r.empty > 0 && tick - r.since < 10 * TICKS });
        let unmet = r.unmet.take().map_or(String::new(), |u| format!(" {u}"));
        (r.since, r.use_of_it) = (tick, false);
        // One order done once is no work that one counts.
        let counts = !s.plan.once();
        let why = r.why.take().filter(|_| works && r.empty > 0);
        if counts { p.note_down(|l| l.rounds += 1) }
        let loss = self.balance(key);
        if enough { self.end_shift(key, State::Done, &why.map_or("Every round is done.".into(), |w| format!("Every round is done, but nothing came of the last one. {w}"))) } else if idle { self.end_shift(key, State::Failed, &format!("There was nothing left to do in the whole list{}.{unmet}", if works && !waits { " for two rounds" } else { "" })) } else if let Some(why) = loss { self.end_shift(key, State::Failed, &why) }
    }

    /// Closes the book of a round. A loss goes into the tally. After the second in a row it buys no more, and a list that lives
    /// by trade alone is over: the reason is returned.
    fn balance(&mut self, key: Key) -> Option<String> {
        let p = self.people.get_mut(&key)?;
        let c = &p.c;
        let r = p.shift.as_mut()?;
        let goods = r.shift.plan.trades();
        let old = std::mem::replace(&mut r.book, Book::new(c, &goods));
        if r.shy.is_some() { return None }
        // Two goods may go into one that is sold: it counts once.
        let (mut net, mut words, mut brought) = (0.0f64, vec![], BTreeMap::new());
        for i in &goods {
            let Some(&paid) = old.paid.get(i) else { continue };
            // What was handed over is no loss.
            let given = |i: &ItemId| old.given.get(i).copied().unwrap_or(0);
            if r.shift.plan.outlets(*i).iter().any(|o| o != i && given(o) > 0) || given(i) >= paid.0 { continue }
            let now = f64::from(c.holds(*i)) + f64::from(given(i)) - f64::from(old.held.get(i).copied().unwrap_or(0));
            net += each(paid) * now - paid.1 as f64;
            let mut line = format!("{} bought at {} cells each", i.get().name, each(paid));
            let sold: Vec<(ItemId, (u32, u64))> = r.shift.plan.outlets(*i).into_iter().filter_map(|o| Some((o, *old.got.get(&o)?))).collect();
            for (o, got) in &sold { line += &if o == i { format!(", sold at {}", each(*got)) } else { format!(", {} sold at {}", o.get().name, each(*got)) } }
            if sold.is_empty() { line += ", none sold" }
            brought.extend(sold);
            // What is worked does not arrive as it was.
            let gone = f64::from(paid.0) - now - f64::from(old.got.get(i).map_or(0, |g| g.0));
            if gone >= 1.0 && r.shift.plan.outlets(*i) == [*i] { line += &format!(", {gone:.0} of {} were not there to sell", paid.0) }
            words.push(line);
        }
        if words.is_empty() { return None }
        net += brought.values().map(|g| g.1 as f64).sum::<f64>();
        if net >= 0.0 || c.cells >= old.purse { r.losing = 0; return None }
        r.losing += 1;
        let (again, alone) = (r.losing >= 2, !r.shift.plan.earns());
        let words = words.join("; ");
        let why = format!("Two rounds in a row lost cells, so it stopped buying. {words}.");
        if again { r.shy = Some(why.clone()) }
        let lost = old.purse - c.cells;
        p.note_down(|l| l.lose(format!("Lost {lost} cells in a round: {words}.")));
        (again && alone).then_some(why)
    }

    /// Begins an errand of the work.
    fn send(&mut self, key: Key, e: Errand, note: String) -> Next {
        match self.begin_errand(key, e) {
            Ok(()) => { self.running(key).unwrap().shift.note = note; Busy }
            Err(why) => { let r = self.running(key).unwrap(); r.tries += 1; if r.tries > TRIES { Stop(why) } else { Wait(2.0, why) } }
        }
    }

    /// Lets go of something that leads nowhere, so that no hand stands at it for hours.
    fn stands_still(&mut self, key: Key) -> bool {
        let tick = self.tick;
        let Some((p, z, a)) = self.whose(key) else { return false };
        let at = [z.bodies[a].x, z.bodies[a].y];
        let r = p.shift.as_ref().unwrap();
        let at_it = r.wait == 0 && p.work.is_none() && p.job.as_ref().is_some_and(|j| j.outcome().0 && !j.waits() && j.wounded() <= r.stood.1);
        let (who, since) = (p.job.as_ref().and_then(Job::whom), r.stood.1);
        let moved = dist(at[0], at[1], r.stood.0[0], r.stood.0[1]) > 1.0;
        let r = self.running(key).unwrap();
        if !at_it || moved { r.stood = (at, tick); return false }
        if tick - since < STILL { return false }
        r.stood = (at, tick);
        r.wait = TICKS;
        if let Some(w) = who { r.give_up(w) } else { r.tries += 1 }
        self.people.get_mut(&key).unwrap().job = None;
        self.leave_out(key, format!("It stood still for {} s near {:.0},{:.0} and let go of what it was at.", STILL / TICKS, at[0], at[1]));
        true
    }

    /// Those who are upon it come before any work, and so does an empty charge when there is a cell.
    fn defend(&mut self, key: Key) -> bool {
        if self.people[&key].job.as_ref().is_some_and(|j| j.blocked() && matches!(j.errand, Errand::Go { .. } | Errand::Travel { .. })) && self.upon(key, &[]).is_some() {
            let stands = self.tick + STANDS;
            let p = self.people.get_mut(&key).unwrap();
            p.job = None;
            p.shift.as_mut().unwrap().stands = stands;
        }
        let Some((p, z, a)) = self.whose(key) else { return false };
        let b = &z.bodies[a];
        let low = (p.robot && !z.hold && b.charge < b.full * LOW).then(|| cell(&p.c)).flatten();
        if let Some(at) = low && self.rested(key, at) && self.consume(key, at) { return true }
        let Some((p, z, a)) = self.whose(key) else { return false };
        let b = &z.bodies[a];
        let r = p.shift.as_ref().unwrap();
        let fights = p.job.as_ref().is_some_and(Job::fights);
        // On the way somewhere it stands against one or two that are faster, and walks on before a crowd or the slow.
        let on_the_way = !z.hold && (r.shift.ground.is_some_and(|g| g != p.c.map) || matches!(r.shift.plan.orders[r.shift.order], Order::Travel { .. } | Order::Place { .. }));
        if on_the_way {
            let after: Vec<bool> = z.near(b.x, b.y, 14.0).into_iter().map(|i| &z.bodies[i]).filter(|q| q.alive() && q.mind.as_ref().is_some_and(|m| m.target == Some(b.id))).map(|q| q.stride(true) > b.stride(true) * 0.95).collect();
            if self.tick >= r.stands && (after.len() > 2 || !after.contains(&true) || !z.wins(a)) {
                if after.is_empty() { return false }
                let hurt = b.share() < 0.5;
                if fights { self.people.get_mut(&key).unwrap().job = None }
                if hurt { self.drink_up(key); }
                return false;
            }
        }
        let spare = match r.shift.plan.orders[r.shift.order] { Order::Gather { .. } => SPARE, Order::Hunt { .. } => 0.0, _ => 1.0 };
        if !on_the_way && !z.hold && spare < 1.0 && let Some(done) = self.shun(key, spare) { return done }
        if fights { return false }
        let Some(who) = self.upon(key, &self.people[&key].shift.as_ref().unwrap().skip) else { return false };
        matches!(self.send(key, Errand::Fight { who }, "Defends itself.".into()), Busy)
    }

    /// A hand at work takes the fights that it wins and leaves before the others. One that gathers takes only those that cost
    /// little blood, and carries home what it has when it is hurt. `None` leaves the rest to the usual defence, `Some(true)` means that there is something else to do now.
    fn shun(&mut self, key: Key, spare: f32) -> Option<bool> {
        let (p, z, a) = self.whose(key)?;
        let b = &z.bodies[a];
        let at = [b.x, b.y];
        if self.tick < p.shift.as_ref()?.stands { return None }
        let next = p.shift.as_ref().map(|r| &r.shift.plan.orders[r.shift.order + 1..])?;
        if spare > 0.0 && b.share() < 0.5 && next.iter().any(|o| matches!(o, Order::Travel { .. })) && !goods(&p.c, None).is_empty() {
            let full = fullness(&p.c, &p.sheet) * 100.0;
            self.leave_out(key, format!("Gathering: hurt, it went on with the bag {full:.0}% full."));
            self.next_order(key);
            return Some(true);
        }
        let leaves = p.job.as_ref().is_some_and(|j| matches!(j.errand, Errand::Go { .. } | Errand::Travel { .. }) && j.outcome().0);
        let foes: Vec<usize> = z.near(b.x, b.y, SHY).into_iter().filter(|&i| { let q = &z.bodies[i]; q.alive() && q.mind.as_ref().is_some_and(|m| m.target == Some(b.id)) }).collect();
        if foes.is_empty() || b.share() - z.risk(a, &foes) > spare {
            if leaves { self.people.get_mut(&key)?.job = None }
            return None;
        }
        let after: Vec<(f32, bool)> = foes.iter().map(|&i| { let q = &z.bodies[i]; (q.far(b.x, b.y), q.stride(true) > b.stride(true) * 0.95) }).collect();
        // One or two that are faster and there already are fought: turning away would only cost blood.
        if after.len() <= 2 && after.iter().any(|q| q.1 && q.0 < CAUGHT) { return None }
        if z.safe(b.x, b.y) { return None }
        // Those who come in the way later turn it aside.
        let (map, tick) = (p.c.map, self.tick);
        if leaves && tick.wrapping_sub(p.shift.as_ref()?.fled) < 2 * TICKS { return Some(false) }
        let to = self.refuge(key)?;
        let p = self.people.get_mut(&key)?;
        let same = leaves && p.job.as_ref().is_some_and(|j| j.errand == to);
        let r = p.shift.as_mut()?;
        r.fled = tick;
        // The work is here, wherever it hides.
        r.shift.ground.get_or_insert(map);
        if same { return Some(false) }
        r.wary.retain(|w| tick.wrapping_sub(w.2) < WARY);
        if !leaves { r.wary.push((map, at, tick)) }
        r.shift.note = "Leaves before it comes to a fight.".into();
        p.job = Some(Job::new(to));
        Some(true)
    }

    /// Where somebody gets away from those who are after them: a way to another map, a safe place, or open ground that leads past
    /// nobody.
    fn refuge(&self, key: Key) -> Option<Errand> {
        let (p, z, a) = self.whose(key)?;
        let b = &z.bodies[a];
        let at = [b.x, b.y];
        let wild: Vec<[f32; 2]> = z.near(b.x, b.y, 45.0).into_iter().map(|i| &z.bodies[i]).filter(|q| q.alive() && q.side == Side::Wild).map(|q| [q.x, q.y]).collect();
        // How many it leads past and how closely, and how long it is. The end of a chase is worth a detour.
        let cost = |to: [f32; 2], ends: bool| {
            let (dx, dy) = (to[0] - at[0], to[1] - at[1]);
            let long = dx.hypot(dy).max(0.1);
            let past = |q: &[f32; 2]| { let t = (((q[0] - at[0]) * dx + (q[1] - at[1]) * dy) / (long * long)).clamp(0.0, 1.0); (1.0 - dist(at[0] + dx * t, at[1] + dy * t, q[0], q[1]) / 12.0).max(0.0) + (0.5 - dist(to[0], to[1], q[0], q[1]) / 24.0).max(0.0) };
            wild.iter().map(past).sum::<f32>() + long / 50.0 - if ends { 0.8 } else { 0.0 }
        };
        let mut all: Vec<(f32, Errand)> = vec![];
        for q in &z.map.portals {
            if q.needs.as_ref().is_some_and(|f| tale::flag(&p.c, f) == 0) || !self.at.contains_key(&q.to) || q.to.get().level[0] > p.c.level + 2 { continue }
            all.push((cost([q.area[0] + q.area[2] / 2.0, q.area[1] + q.area[3] / 2.0], true), Errand::Travel { to: q.to }));
        }
        for s in &z.map.safe { let to = [b.x.clamp(s[0] + 1.0, s[0] + s[2] - 1.0), b.y.clamp(s[1] + 1.0, s[1] + s[3] - 1.0)]; all.push((cost(to, true), Errand::Go { x: to[0], y: to[1] })) }
        for i in 0..16 {
            let (sin, cos) = (i as f32 * std::f32::consts::TAU / 16.0).sin_cos();
            let to = [b.x + cos * 26.0, b.y + sin * 26.0];
            if to[0] < 1.0 || to[1] < 1.0 || to[0] > z.map.w as f32 - 1.0 || to[1] > z.map.h as f32 - 1.0 { continue }
            let Some(to) = z.ways.within(at, to, crate::path::size(crate::BODY), 6) else { continue };
            all.push((cost(to, false) + if z.ways.line(at, to, crate::path::size(crate::BODY)) { 0.0 } else { 0.4 }, Errand::Go { x: to[0], y: to[1] }));
        }
        all.into_iter().min_by(|p, q| p.0.total_cmp(&q.0)).map(|c| c.1)
    }

    /// Nobody sets out from a hold with less than most of their life, or goes on half broken. True while it rests.
    fn mend(&mut self, key: Key) -> bool {
        let Some((p, z, a)) = self.whose(key) else { return false };
        let (b, r) = (&z.bodies[a], p.shift.as_ref().unwrap());
        let away = z.hold && if let Order::Travel { to } = r.shift.plan.orders[r.shift.order] { to != p.c.map } else { r.shift.ground.is_some_and(|g| g != p.c.map) };
        let (low, fit) = if away { (0.8, 0.9) } else if z.hold { return false } else { (0.5, 0.65) };
        // With goods in the bag the way home is the best rest.
        if !z.hold && b.share() < low && matches!(r.shift.plan.orders[r.shift.order], Order::Travel { to } if to.get().kind == MapKind::Hold) && !goods(&p.c, None).is_empty() { self.drink_up(key); return false }
        let rests = b.share() < if r.mends { fit } else { low };
        let wait = self.seconds(1.5);
        let r = self.running(key).unwrap();
        r.mends = rests;
        if !rests { return false }
        (r.wait, r.shift.note) = (wait, "Rests until it is healed.".into());
        // Rest costs nothing: what heals little is kept for fights.
        let (p, z, a) = self.whose(key).unwrap();
        let top = z.bodies[a].top;
        let heals = World::medicine(&p.c, top - z.bodies[a].life).and_then(|at| bag::effect(&p.c, at)).map_or(0.0, |u| u.life);
        if heals > top * 0.2 { self.drink_up(key); }
        true
    }

    /// A price beyond the limit of an order: no failure, only nothing done.
    fn unmet(&mut self, key: Key, how: String) -> Next {
        if let Some(r) = self.running(key) { r.unmet = Some(format!("{how}.")) }
        Idle(how)
    }

    /// Whether a hand has neither a warm cell nor the means to get one here.
    pub fn look_for_means(&mut self, key: Key) {
        let Some((p, z, _)) = self.whose(key) else { return };
        if !p.robot || !z.hold { return }
        let Some(warm) = warm_cell() else { return };
        let price = self.exchanges.get(&p.c.map).and_then(|e| e.quote(warm, 1, true, true));
        let broke = p.c.holds(warm) == 0 && price.is_none_or(|q| q > p.c.cells);
        if let Some(b) = self.body(key) { b.broke = broke }
    }

    /// People and hands that came near go into the tally.
    fn meet(&mut self, key: Key) {
        let Some((p, z, a)) = self.whose(key) else { return };
        if !p.robot || p.tally.met.len() >= MET { return }
        let b = &z.bodies[a];
        let names: Vec<String> = z.near(b.x, b.y, 10.0).into_iter().filter(|&i| i != a).filter_map(|i| z.bodies[i].card.as_ref()).map(|c| c.name.clone()).filter(|n| !p.tally.met.contains(n)).collect();
        if !names.is_empty() { self.people.get_mut(&key).unwrap().tally.met.extend(names) }
    }

    /// What an order needs now.
    fn follow(&mut self, key: Key, order: &Order) -> Next {
        if matches!(order, Order::Gather { .. } | Order::Hunt { .. }) && self.people[&key].shift.as_ref().is_some_and(|r| !r.some) {
            // Nobody works without a weapon who carries one.
            if self.people[&key].c.worn[Slot::Weapon as usize].is_none() && let Some(at) = spare_arm(&self.people[&key].c) { self.alter(key, |c| bag::shift(c, Place::Bag(at as u8), Place::Worn(Slot::Weapon), 1, false)); }
            let better = self.outgrown(key, order).map(|m| m.get().name.clone());
            let together = self.together(key, order).map(|m| m.get().name.clone());
            if let Some(p) = self.people.get_mut(&key) { p.note_down(|l| (l.better, l.together) = (better, together)) }
        }
        let (p, z, a) = self.whose(key).unwrap();
        let (b, c) = (&z.bodies[a], &p.c);
        let (x, y) = (b.x, b.y);
        let r = p.shift.as_ref().unwrap();
        let some = r.some;
        // A fight on the way ends well too, but it is not the order.
        let done = p.job.as_ref().is_some_and(|j| j.done() && matches!((order, &j.errand), (Order::Place { .. }, Errand::Place { .. }) | (Order::Make { .. }, Errand::Work { .. })));
        let full = fullness(c, &p.sheet) * 100.0;
        let lies = matches!(order, Order::Gather { .. } | Order::Hunt { .. }) && z.things.iter().enumerate().any(|(i, t)| matches!(t.what, What::Loot { .. }) && dist(t.x, t.y, x, y) < 14.0 && z.may_see(i, key, &[]) && !r.skip.contains(&t.id));
        let picked = p.job.as_ref().is_some_and(Job::picks);
        // Who is short of charge goes home for it in time, when the list has it filled up.
        if matches!(order, Order::Gather { .. } | Order::Hunt { .. }) && !z.hold && b.charge < b.full * LOW && cell(c).is_none() && r.shift.plan.orders.contains(&Order::Charge) {
            if some { self.leave_out(key, "Its charge was low, and it had no cell: it went home early.".into()) }
            return if some { Over } else { Idle("Its charge was low, and it had no cell.".into()) };
        }
        match order {
            Order::Place { name } => if done { Over } else { self.send(key, Errand::Place { name: name.clone() }, format!("Goes to {name}.")) },
            Order::Travel { to } => if c.map == *to { Over } else { self.send(key, Errand::Travel { to: *to }, format!("Travels to {}.", to.get().name)) },
            Order::Gather { node, item, count, until } => {
                if let (Some(i), Some(n)) = (item, count) && c.holds(*i) >= u32::from(*n) { return if some { Over } else { Idle(format!("Gathering: it had {} {} already.", c.holds(*i), i.get().name)) } }
                if full >= f32::from(*until) { return if some { Over } else { Idle(format!("Gathering: the bag was {full:.0}% full already.")) } }
                // What it brought down on the way is worth something too.
                if lies && !picked { if let Some(r) = self.running(key) { r.some = true } return self.send(key, Errand::PickUp { who: None }, "Takes what is left.".into()) }
                let home = self.gate(key, c.home).ok().map(|i| { let g = z.map.portals[i].area; [g[0] + g[2] / 2.0, g[1] + g[3] / 2.0] });
                let (gate, tick, pace) = (home.unwrap_or_else(|| z.gate([x, y])), self.tick, b.nums.pace[1].max(1.0));
                // Seconds that a place costs besides the work: the way there, some of the way back, creatures near it, and bad memories.
                let trouble = |t: &Thing| {
                    let risk = z.guarded(a, [t.x, t.y]);
                    let bad = r.wary.iter().any(|w| w.0 == c.map && tick.wrapping_sub(w.2) < WARY && dist(w.1[0], w.1[1], t.x, t.y) < 14.0);
                    (t.far(x, y) + dist(gate[0], gate[1], t.x, t.y) * 0.3) / pace + risk * 30.0 + f32::from(z.ways.danger([t.x, t.y])) * 2.0 + if bad { 20.0 } else { 0.0 }
                };
                let right = |n: NodeId| node.is_none_or(|k| k == n) && item.is_none_or(|i| gives(n.get().loot, i, 3) > 0.0);
                let kind = |n: NodeId| right(n) && make::may_gather(c, n).is_ok();
                // The last number is what it brings a second.
                let brings = |t: &Thing, n: NodeId, left: u8| { let works = f32::from(left); item.map_or_else(|| worth(n.get().loot, 3), |i| gives(n.get().loot, i, 3)).max(0.1) * works / (trouble(t) + works * make::gather_seconds(c, n)) };
                let all: Vec<_> = z.things.iter().filter_map(|t| if let What::Node { node, left, .. } = t.what { (kind(node) && !r.skip.contains(&t.id)).then(|| (t.id, node, left, brings(t, node, left))) } else { None }).collect();
                let what = node.map(|n| &n.get().name).or(item.map(|i| &i.get().name)).map_or("anything to gather".to_string(), String::clone);
                if all.is_empty() {
                    let there: Vec<_> = z.things.iter().filter_map(|t| if let What::Node { node: n, .. } = t.what { right(n).then_some(n) } else { None }).collect();
                    if let (Some(i), true) = (item, there.is_empty()) {
                        let from: Vec<&str> = NodeId::all().filter(|n| gives(n.get().loot, *i, 3) > 0.0).map(|n| n.get().name.as_str()).collect();
                        return Stop(if from.is_empty() { format!("Nothing here gives {what}, and nothing elsewhere that one gathers.") } else { format!("Nothing here gives {what}. It comes from {}.", from.join(", ")) });
                    }
                    return Stop(match there.iter().min_by_key(|n| n.get().level) { None => format!("There is no {what} on this map."), Some(n) if make::may_gather(c, *n).is_err() => format!("All of it is above its trade here. The easiest is {}, {} {}.", n.get().name, n.get().trade.get().name, n.get().level), Some(_) => format!("There is no way to {what} on this map.") });
                }
                let free = |id: Eid| z.thing(id).is_some_and(|t| z.guarded(a, [t.x, t.y]) <= GUARDED);
                match all.iter().filter(|t| t.2 > 0 && free(t.0)).max_by(|a, b| a.3.total_cmp(&b.3)) {
                    Some(t) => { let (who, name) = (t.0, t.1.get().name.clone()); let n = self.send(key, Errand::Gather { who: Some(who) }, format!("Gathers {name}, the bag is {full:.0}% full.")); if let Some(r) = self.running(key) { r.some = true } n }
                    None if r.idles >= GROW => {
                        let why = format!("Gathering: no more {what} within its reach, the bag was {full:.0}% full.");
                        if some { self.leave_out(key, why); Over } else { Idle(why) }
                    }
                    None => { self.running(key).unwrap().idles += 1; Wait(5.0, format!("Waits for {what} to come back.")) }
                }
            }
            Order::Hunt { monster, until } => {
                if full >= f32::from(*until) { return if some { Over } else { Idle(format!("Hunting: the bag was {full:.0}% full already.")) } }
                // What lies there comes before the next one.
                if let Some(r) = self.running(key) { r.some = true }
                if lies && !picked { return self.send(key, Errand::PickUp { who: None }, "Takes what is left.".into()) }
                self.send(key, Errand::Hunt { monster: *monster, count: 1 }, format!("Hunts, the bag is {full:.0}% full."))
            }
            Order::Make { recipe, count } => {
                if done { if let Some(r) = self.running(key) { r.some = true } return Over }
                let n = if *count == 0 { make::most(c, *recipe).max(1) } else { *count };
                // Without a number, what is missing today may be there in the next round.
                if let Err(why) = make::may_craft(c, *recipe, recipe.get().station) { return if *count == 0 { Idle(format!("{}: {why}", recipe.get().gives.0.get().name)) } else { Stop(why) } }
                self.send(key, Errand::Work { recipe: *recipe, count: n }, format!("Makes {}.", recipe.get().gives.0.get().name))
            }
            Order::Sell { item, keep, least } => {
                let list: Vec<(ItemId, u16)> = goods(c, *item).into_iter().filter(|g| g.1 > *keep).map(|g| (g.0, g.1 - keep)).collect();
                if let (true, false, Some(i)) = (list.is_empty(), some, item) && c.holds(*i) > 0 { return Idle(format!("Selling: it kept all {} {}, as the list says.", c.holds(*i), i.get().name)) }
                if let (true, None, Some(why)) = (list.is_empty(), item, kept(c)) {
                    let why = format!("Selling: {why}");
                    return if some { self.leave_out(key, why); Over } else { Idle(why) };
                }
                if list.is_empty() { return if some { Over } else { Idle(format!("Selling: it had {} to sell.", item.map_or("nothing".into(), |i| format!("no {}", i.get().name)))) } }
                // The exchange pays more. What it does not take goes to a shop.
                let deals = |i: ItemId| self.exchanges.get(&c.map).is_some_and(|e| e.quote(i, 1, false, econ::is_hand(c)).is_some_and(|q| q > 0));
                let open = |i: ItemId, d: Desk| !p.shift.as_ref().unwrap().skip.contains(&mark(i, d));
                // Under a limit only as many go as bring that much each.
                let pays = |i: ItemId, d: Desk, n: u16| if d == Desk::Exchange { self.exchanges.get(&c.map).and_then(|e| e.quote(i, n, false, econ::is_hand(c))) } else { c.bag.iter().flatten().find(|s| s.item == i).map(|s| market::shop_pays(s, n)) };
                let fair = |(i, n): (ItemId, u16), d: Desk| match least { None => Some(n), Some(l) => (1..=n).rev().find(|n| pays(i, d, *n).is_some_and(|q| q as f32 >= l * f32::from(*n) - 0.001)) };
                let wanted = list.iter().copied().filter(|g| deals(g.0) && open(g.0, Desk::Exchange)).find_map(|g| Some(((g.0, fair(g, Desk::Exchange)?), Desk::Exchange)));
                let shop = || list.iter().copied().filter(|g| open(g.0, Desk::Shop)).find_map(|g| Some(((g.0, fair(g, Desk::Shop)?), Desk::Shop)));
                if let (Some(l), None, None, false) = (least, &wanted, shop(), some) {
                    let (i, n) = list[0];
                    let best = [Desk::Exchange, Desk::Shop].into_iter().filter(|d| *d == Desk::Shop || deals(i)).flat_map(|d| (1..=n).filter_map(move |n| Some(pays(i, d, n)? as f32 / f32::from(n)))).fold(0.0, f32::max);
                    return self.unmet(key, format!("{} stand at {best:.1}, limit {l:.1}", i.get().name));
                }
                let Some(((i, n), desk)) = wanted.or_else(shop) else { return if some { Over } else if item.is_none() { Idle("Selling: nobody here buys what it has.".into()) } else { Stop("Nobody here buys what it has.".into()) } };
                match self.go_to_desk(key, desk) {
                    Ok(true) => {}
                    Ok(false) => return Busy,
                    Err(_) => { self.running(key).unwrap().skip.push(mark(i, desk)); return Busy }
                }
                let (sold, cells) = self.sell_some(key, desk, i, n);
                if sold == 0 { self.running(key).unwrap().skip.push(mark(i, desk)) } else { let p = self.people.get_mut(&key).unwrap(); let r = p.shift.as_mut().unwrap(); r.some = true; let b = r.book.got.entry(i).or_default(); (b.0, b.1) = (b.0 + u32::from(sold), b.1 + u64::from(cells)); p.note_down(|l| *l.sold.entry(i).or_default() += u32::from(sold)) }
                Busy
            }
            Order::Buy { item, count, most } => {
                let held = c.holds(*item);
                if held >= u32::from(*count) { return Over }
                if r.shy.is_some() && r.shift.plan.trades().contains(item) { return Idle(r.shy.clone().unwrap()) }
                let n = (u32::from(*count) - held).min(u32::from(item.get().stack.max(1))) as u16;
                let desk = if self.exchanges.get(&c.map).is_some_and(|e| e.quote(*item, 1, true, econ::is_hand(c)).is_some()) { Desk::Exchange } else { Desk::Shop };
                let asks = |n: u16| if desk == Desk::Exchange { self.exchanges.get(&c.map).and_then(|e| e.quote(*item, n, true, econ::is_hand(c))) } else { Some(market::shop_price(*item) * u32::from(n)) };
                // One purchase alone is all or nothing. In a list the number is the most, and who gets none goes on without.
                let once = r.shift.plan.once();
                let refuses = |why: String| if once { Stop(why) } else { Idle(format!("Buying: {why}")) };
                let able = |n: u16| once || asks(n).is_none_or(|q| q <= c.cells);
                if desk == Desk::Shop && !z.map.npcs.iter().any(|q| q.0.get().sells.contains(item)) {
                    let deals = self.exchanges.get(&c.map).is_some_and(|e| e.quote(*item, 1, false, true).is_some());
                    return if some { Over } else { refuses(if deals { format!("there is no {} left here.", item.get().name) } else { "Nobody here sells that.".into() }) };
                }
                let n = match most {
                    // What there is, when there is less.
                    None if once => n,
                    None => (1..=n).rev().find(|n| asks(*n).is_some() && able(*n)).unwrap_or(1),
                    Some(l) => match (1..=n).rev().find(|n| asks(*n).is_some_and(|q| q as f32 <= l * f32::from(*n) + 0.001)) {
                        Some(n) => (1..=n).rev().find(|n| able(*n)).unwrap_or(1),
                        None if some => return Over,
                        None => { let best = (1..=n).filter_map(|n| Some(asks(n)? as f32 / f32::from(n))).fold(f32::MAX, f32::min); return self.unmet(key, format!("{} stand at {best:.1}, limit {l:.1}", item.get().name)) }
                    },
                };
                match self.go_to_keeper(key, desk, (desk == Desk::Shop).then_some(*item)) { Ok(true) => {} Ok(false) => return Busy, Err(why) => return Stop(why) }
                let Some((_, Some(npc))) = self.people[&key].desk else { return Stop("Nobody here sells that.".into()) };
                let mut e = self.exchanges.get(&self.people[&key].c.map).cloned();
                let mut buy = |n: u16| self.alter(key, |c| if desk == Desk::Exchange { e.as_mut().unwrap().trade(c, *item, n, true) } else { market::shop_buy(c, npc, *item, n) });
                let mut got = buy(n);
                // Less may fit into the bag.
                let mut less = n;
                while !once && less > 1 && matches!(got, Some(Err(_))) { less /= 2; got = buy(less) }
                match got {
                    Some(Ok(d)) => {
                        if let Some(e) = e { self.exchanges.insert(e.map, e); }
                        let p = self.people.get_mut(&key).unwrap();
                        let r = p.shift.as_mut().unwrap();
                        r.some = true;
                        let b = r.book.paid.entry(*item).or_default();
                        (b.0, b.1) = (b.0 + u32::from(d.count), b.1 + u64::from(d.cells));
                        p.note_down(|l| { *l.gained.entry(*item).or_default() += u32::from(d.count); l.handling += u64::from(d.charge) });
                        self.check(key);
                        Busy
                    }
                    Some(Err(why)) => {
                        if some { Over } else if once { Stop(why) } else { Idle(format!("Buying: {why}")) }
                    }
                    None => Busy,
                }
            }
            Order::HandOver { to, item } => {
                let tick = self.tick;
                if let Some(since) = r.asked {
                    return if tick - since > 10 * TICKS { Stop("Nobody answered at the lockers.".into()) } else { Busy };
                }
                let next = goods(c, *item).into_iter().find_map(|(i, n)| Some((lies_at(c, i)?, n)));
                if let (None, None, Some(why)) = (next, item, kept(c)) {
                    let why = format!("Handing over: {why}");
                    return if some { self.leave_out(key, why); Over } else { Idle(why) };
                }
                let Some((at, most)) = next else { return if some { Over } else { Idle(format!("Handing over: it had {} to give.", item.map_or("nothing".into(), |i| format!("no {}", i.get().name)))) } };
                match self.go_to_desk(key, Desk::Stash) { Ok(true) => {} Ok(false) => return Busy, Err(why) => return Stop(why) }
                let Some((given, count)) = self.people[&key].c.bag[at].as_ref().map(|s| (s.item, s.count.min(most))) else { return Busy };
                self.asked.push((key, Up::Pass { to: to.clone(), at: Place::Bag(at as u8), count }));
                let r = self.running(key).unwrap();
                r.asked = Some(tick);
                *r.book.given.entry(given).or_default() += u32::from(count);
                Busy
            }
            Order::Fetch { item } => {
                let wanted = |s: &Stack| item.map_or_else(|| wares(s.item), |i| i == s.item);
                if !c.stash.iter().flatten().any(wanted) { return if some { Over } else if r.waited { Idle("Fetching: its locker was empty.".into()) } else { self.running(key).unwrap().waited = true; Wait(30.0, "Waits for something in its locker.".into()) } }
                match self.go_to_desk(key, Desk::Stash) { Ok(true) => {} Ok(false) => return Busy, Err(why) => return Stop(why) }
                let most = self.people[&key].sheet.get(Stat::Carry);
                let taken = self.alter(key, |c| {
                    let mut n = 0u32;
                    for i in 0..c.stash.len() {
                        let Some(s) = c.stash[i].as_ref().filter(|s| wanted(s)) else { continue };
                        let fits = bag::fits(&c.bag, s).min(((most - c.weight()) / s.item.get().weight.max(0.001)).max(0.0) as u32).min(u32::from(s.count)) as u16;
                        if fits == 0 { continue }
                        if let Ok(t) = bag::take(c, Place::Stash(i as u8), fits) { n += u32::from(t.count); let left = bag::give(c, t); debug_assert!(left.is_none()) }
                    }
                    n
                }).unwrap_or(0);
                if taken == 0 { return Idle("Fetching: it could carry no more.".into()) }
                self.running(key).unwrap().some = true;
                self.check(key);
                Over
            }
            Order::Mend => {
                if !c.worn.iter().flatten().any(|s| s.wear > 0) { return if some { Over } else { Idle("Mending: nothing that it wears is worn.".into()) } }
                match self.go_to_desk(key, Desk::Repair) { Ok(true) => {} Ok(false) => return Busy, Err(why) => return Stop(why) }
                match self.alter(key, |c| make::mend(c, None)) {
                    Some(Ok(_)) => { self.running(key).unwrap().some = true; Over }
                    // Work goes on in worn gear, as it does for everybody.
                    Some(Err(why)) => Idle(format!("Mending: {why}")),
                    None => Busy,
                }
            }
            Order::Charge => {
                if b.charge >= b.full * 0.95 { return Over }
                if z.hold && b.broke { return Wait(2.0, "Restores its charge.".into()) }
                if z.hold {
                    let (lack, warm) = (b.full - b.charge, warm_cell());
                    if lack < LACK { return Over }
                    if let Some(at) = c.bag.iter().position(|s| s.as_ref().is_some_and(|s| Some(s.item) == warm)).map(|i| Place::Bag(i as u8)) {
                        if self.rested(key, at) { self.consume(key, at); }
                        return Wait(1.0, "Puts a cell in.".into());
                    }
                    let Some(warm) = warm else { return Over };
                    match self.go_to_desk(key, Desk::Exchange) { Ok(true) => {} Ok(false) => return Busy, Err(_) => return Over }
                    let mut e = self.exchanges.get(&self.people[&key].c.map).cloned();
                    let got = (1..=(lack / CELL).ceil() as u16).rev().find_map(|n| self.alter(key, |c| e.as_mut().map(|e| e.trade(c, warm, n, true)))??.ok());
                    let Some(d) = got else { return Idle("Charging: it has no room for a cell.".into()) };
                    if let Some(e) = e { self.exchanges.insert(e.map, e); }
                    let p = self.people.get_mut(&key).unwrap();
                    p.note_down(|l| { *l.gained.entry(warm).or_default() += u32::from(d.count); l.handling += u64::from(d.charge) });
                    return Busy;
                }
                match cell(c) { Some(at) => { if self.rested(key, at) { self.consume(key, at); } Wait(1.0, "Puts a cell in.".into()) } None => Stop("It has no cells left, and there is no hold here.".into()) }
            }
        }
    }

    /// Walks to whoever keeps a desk here. True when one stands there and it is open.
    fn go_to_desk(&mut self, key: Key, desk: Desk) -> Result<bool, String> { self.go_to_keeper(key, desk, None) }

    /// The same, to one who has a certain thing in the shop.
    fn go_to_keeper(&mut self, key: Key, desk: Desk, ware: Option<ItemId>) -> Result<bool, String> {
        let has = |n: NpcId| ware.is_none_or(|i| n.get().sells.contains(&i));
        if self.at_desk(key, desk) && self.people[&key].desk.is_some_and(|d| d.1.is_none_or(has)) { return Ok(true) }
        let (p, z, a) = self.whose(key).unwrap();
        let b = &z.bodies[a];
        let mut near: Vec<(f32, Eid, NpcId, [f32; 2])> = z.things.iter().filter_map(|t| if let What::Npc { npc, .. } = t.what { Some((t.far(b.x, b.y), t.id, npc, [t.x, t.y])) } else { None }).filter(|n| has(n.2) && !p.shift.as_ref().is_some_and(|r| r.skip.contains(&n.1))).collect();
        near.sort_by(|a, b| a.0.total_cmp(&b.0));
        let Some(&(far, who, npc, spot)) = near.iter().find(|n| leads(&p.c, n.2, desk, self.now)) else {
            return Err(match desk { Desk::Exchange => "There is no exchange here.", Desk::Shop => "There is no shop here.", Desk::Stash => "There are no lockers here.", _ => "There is no such desk here." }.into());
        };
        if far > crate::people::TOUCH {
            return match self.send(key, Errand::Reach { who }, format!("Goes to {}.", npc.get().name)) { Stop(why) => Err(why), _ => Ok(false) };
        }
        self.shut(key);
        let p = self.people.get_mut(&key).unwrap();
        (p.desk, p.spot) = (Some((desk, Some(npc))), spot);
        Ok(true)
    }

    /// Sells as many as they take, at most so many. Returns how many went and for how much.
    fn sell_some(&mut self, key: Key, desk: Desk, item: ItemId, most: u16) -> (u16, u32) {
        let mut n = most;
        while n > 0 {
            let mut e = self.exchanges.get(&self.people[&key].c.map).cloned();
            let place = lies_at(&self.people[&key].c, item);
            let Some(at) = place else { return (0, 0) };
            let r = self.alter(key, |c| if desk == Desk::Exchange { e.as_mut().unwrap().trade(c, item, n, false) } else { market::shop_sell(c, Place::Bag(at as u8), n) });
            if let Some(Ok(d)) = r {
                if let Some(e) = e { self.exchanges.insert(e.map, e); }
                self.happen(key, tale::Event::Sell(d.count));
                return (d.count, d.cells);
            }
            n /= 2;
        }
        (0, 0)
    }
}

/// A thing that nobody took at a desk, as a number that no body has.
fn mark(item: ItemId, desk: Desk) -> Eid { u32::MAX - u32::from(item.0) * 2 - u32::from(desk == Desk::Shop) }

/// Goods of the bag that an order is about, and how many of each.
fn goods(c: &Character, item: Option<ItemId>) -> Vec<(ItemId, u16)> {
    let mut all: BTreeMap<ItemId, u16> = BTreeMap::new();
    for s in c.bag.iter().flatten().filter(|s| item.map_or_else(|| wares(s.item), |i| i == s.item) && bag::may_part(s).is_ok()) { let n = all.entry(s.item).or_default(); *n = n.saturating_add(s.count) }
    if item.is_none() {
        for (i, n) in &mut all { *n = n.saturating_sub(owed(c, *i)) }
        if let Some(n) = spare_arm(c).and_then(|at| all.get_mut(&c.bag[at].as_ref()?.item)) { *n -= 1 }
    }
    all.into_iter().filter(|g| g.1 > 0).collect()
}

/// The best weapon of the bag, when it is better than the one in hand or the hand is empty.
fn spare_arm(c: &Character) -> Option<usize> {
    let fits = |s: &Stack| bag::may_wear(c, s, Slot::Weapon).is_ok();
    let (at, best) = c.bag.iter().enumerate().filter_map(|(i, s)| Some((i, s.as_ref().filter(|s| fits(s))?))).max_by(|a, b| make::value(a.1).total_cmp(&make::value(b.1)))?;
    c.worn[Slot::Weapon as usize].as_ref().is_none_or(|w| make::value(w) < make::value(best)).then_some(at)
}

/// Where a good lies in the bag. The weapon that is kept comes last.
fn lies_at(c: &Character, item: ItemId) -> Option<usize> {
    let mine = spare_arm(c);
    let all = || c.bag.iter().enumerate().filter(|s| s.1.as_ref().is_some_and(|s| s.item == item && bag::may_part(s).is_ok())).map(|s| s.0);
    all().find(|i| Some(*i) != mine).or_else(|| all().next())
}

/// What the open jobs of somebody ask for: the job, the good and how many.
fn debts(c: &Character) -> impl Iterator<Item = (&'static str, ItemId, u16)> {
    let open = c.quests.iter().filter(|q| matches!(q.1, Progress::On { .. })).map(|q| q.0.get());
    open.flat_map(|q| q.steps.iter().filter_map(|s| if let Goal::Hold(i, n) = s.goal { Some((q.name.as_str(), i, n)) } else { None }))
}
fn owed(c: &Character, item: ItemId) -> u16 { debts(c).filter(|d| d.1 == item).map(|d| d.2).sum() }

/// What a hand that gives all it has keeps for its jobs and for itself, in words.
fn kept(c: &Character) -> Option<String> {
    let all: Vec<String> = debts(c).filter(|d| wares(d.1) && c.holds(d.1) > 0).map(|(job, i, n)| format!("{} {} for {job}", c.holds(i).min(u32::from(n)), i.get().name)).collect();
    let arm = spare_arm(c).and_then(|at| c.bag[at].as_ref()).map(|s| format!("{}, better than what it has in hand", s.item.get().name));
    let all: Vec<String> = all.into_iter().chain(arm).collect();
    (!all.is_empty()).then(|| format!("it kept {}.", all.join(", ")))
}

/// The smallest thing of the bag that gives charge and nothing to eat.
pub fn cell(c: &Character) -> Option<Place> {
    c.bag.iter().enumerate().filter_map(|(i, s)| { let e = s.as_ref()?.item.get().effect.as_ref()?; (e.charge > 0.0 && e.life <= 0.0 && !e.gives.iter().any(|g| g.effect == Effect::Fed)).then_some((i, e.charge)) }).min_by(|a, b| a.1.total_cmp(&b.1)).map(|m| Place::Bag(m.0 as u8))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::Hand;

    #[test]
    fn what_two_goods_became_counts_once() {
        let mut w = World::new(vec![crate::trial::field(rules::content::MapKind::Hold, 42, 42, "")], None, 7, 1_000);
        let (iron, char, bar) = (ItemId::find("scrap_iron").unwrap(), ItemId::find("char").unwrap(), ItemId::find("iron_bar").unwrap());
        let mut c = crate::trial::hero("Spool", "fitter", 5);
        c.cells = 450;
        let k = w.enter(c, Hand::Agent);
        let orders = vec![Order::Buy { item: iron, count: 30, most: None }, Order::Buy { item: char, count: 10, most: None }, Order::Make { recipe: RecipeId::find("iron_bar").unwrap(), count: 0 }, Order::Sell { item: Some(bar), keep: 0, least: None }];
        w.work(k, Plan { orders, rounds: None, hours: None }).unwrap();
        // 150 cells for the goods, 100 for the bars: with the bars counted for each good it would look like a gain.
        let mut round = |bars: u64| {
            let b = &mut w.running(k).unwrap().book;
            b.purse = 500;
            (b.paid, b.got) = (BTreeMap::from([(iron, (30, 90)), (char, (10, 60))]), BTreeMap::from([(bar, (10, bars))]));
            w.balance(k)
        };
        assert_eq!(round(100), None);
        // A round that pays makes good for the last.
        assert_eq!(round(160), None);
        assert_eq!(round(100), None);
        let why = round(100).unwrap();
        assert!(why.contains("Iron bar sold at 10") && !why.contains("none sold"), "{why}");
        assert_eq!(w.report(k).unwrap().losses.len(), 3);
    }
}

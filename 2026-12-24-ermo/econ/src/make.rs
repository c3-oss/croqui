//! Work: crafting, gathering, mending, wear, and what is found.

use crate::{Res, attempt, bag, no, pay};
use rules::Character;
use rules::chance::Dice;
use rules::content::{Bonus, ClassId, ItemId, ItemKind, LootId, NodeId, Quality, RecipeId, Slot, Some_, Stat, StationId, TradeId, content};
use rules::numbers::{self, slot_of, worth};
use rules::person::Stack;
use rules::wire::Place;
use std::collections::BTreeMap;

pub fn level(c: &Character, trade: TradeId) -> u8 { numbers::trade_level(c.trades.get(&trade).copied().unwrap_or(0)) }

/// Adds experience to a trade. Returns the new level when there is one.
pub fn practise(c: &mut Character, trade: TradeId, xp: u32) -> Option<u8> {
    let before = level(c, trade);
    let all = c.trades.entry(trade).or_insert(0);
    *all = all.saturating_add(xp);
    let after = level(c, trade);
    (after > before).then_some(after)
}

/// Work far below one's level teaches less.
fn taught(xp: u32, mine: u8, its: u8) -> u32 { let over = f32::from(mine.saturating_sub(its)); ((xp as f32 * (1.0 - (over - 4.0).max(0.0) * 0.12).max(0.1)).round() as u32).max(u32::from(xp > 0)) }

/// Practice makes it quicker, up to 40%.
fn quicker(seconds: f32, mine: u8, its: u8) -> f32 { seconds * (1.0 - f32::from(mine.saturating_sub(its)) * 0.03).max(0.6) }

/// Seconds that one unit takes.
pub fn seconds(c: &Character, recipe: RecipeId) -> f32 { let r = recipe.get(); quicker(r.seconds, level(c, r.trade), r.level) }
pub fn gather_seconds(c: &Character, node: NodeId) -> f32 {
    let n = node.get();
    quicker(n.seconds, level(c, n.trade), n.level) * if crate::is_hand(c) { rules::numbers::HAND_PACE } else { 1.0 }
}

/// How many times the bag has what a recipe takes.
pub fn most(c: &Character, recipe: RecipeId) -> u16 {
    wants(&recipe.get().takes).iter().map(|(i, n)| c.holds(*i) / n).min().unwrap_or(u32::from(u16::MAX)).min(u32::from(u16::MAX)) as u16
}

fn wants(takes: &[Some_]) -> BTreeMap<ItemId, u32> { let mut all = BTreeMap::new(); for t in takes { *all.entry(t.0).or_insert(0) += u32::from(t.1.max(1)) } all }

/// Whether one unit can be made here and now.
pub fn may_craft(c: &Character, recipe: RecipeId, station: StationId) -> Res { attempt(&mut c.clone(), |c| { spend(c, recipe, station)?; bag::give_all(c, vec![product(c, recipe, Quality::Plain, 0)]) }) }

fn spend(c: &mut Character, recipe: RecipeId, station: StationId) -> Res {
    let r = recipe.get();
    if r.station != station { return no(format!("You need {} for that.", crate::an(&r.station.get().name))) }
    if level(c, r.trade) < r.level { return no(format!("You do not know enough yet. {} {}.", r.trade.get().name, r.level)) }
    for (item, n) in wants(&r.takes) { bag::take_item(c, item, n)?; }
    Ok(())
}

fn product(c: &Character, recipe: RecipeId, quality: Quality, more: u16) -> Stack {
    let Some_(item, count) = recipe.get().gives;
    let mut s = Stack::new(item, count.max(1) + more);
    if item.get().stack <= 1 { (s.quality, s.maker) = (quality, Some(c.name.clone())) }
    s
}

/// Chance of each quality from scrap to master, by levels of the trade over the recipe's.
pub fn odds(over: u8) -> [f32; 5] {
    let t = (f32::from(over) / 12.0).min(1.0);
    let (scrap, sound, fine, master) = (0.1 * (1.0 - t * 2.0).max(0.0), 0.17 + 0.28 * t, 0.03 + 0.27 * t, 0.005 + 0.1 * t * t);
    [scrap, 1.0 - scrap - sound - fine - master, sound, fine, master]
}

fn pick(odds: &[f32], dice: &mut Dice) -> usize {
    let mut at = dice.roll() * odds.iter().sum::<f32>();
    for (i, o) in odds.iter().enumerate() { if at < *o { return i } at -= o }
    odds.iter().rposition(|o| *o > 0.0).unwrap_or(0)
}

#[derive(Clone, Debug)]
pub struct Made { pub thing: Stack, pub xp: u32, /** The trade reached this level. */ pub level: Option<u8> }

/// Makes one unit: takes from the bag, puts what is made there and teaches the trade.
/// Gear comes in qualities. Things that lie single bear the name of their maker. Of things in piles a skilled hand sometimes gets one more.
pub fn craft(c: &mut Character, recipe: RecipeId, station: StationId, dice: &mut Dice) -> Res<Made> {
    let r = recipe.get();
    attempt(c, |c| {
        spend(c, recipe, station)?;
        let mine = level(c, r.trade);
        let over = mine.saturating_sub(r.level);
        let item = r.gives.0.get();
        let quality = if slot_of(item.kind).is_some() { Quality::ALL[pick(&odds(over), dice)] } else { Quality::Plain };
        let more = u16::from(item.stack > 1 && dice.roll() < (f32::from(over) * 0.02).min(0.2));
        let mut thing = product(c, recipe, quality, more);
        if bag::fits(&c.bag, &thing) < u32::from(thing.count) { thing.count -= more }
        bag::give_all(c, vec![thing.clone()])?;
        let xp = taught(r.xp, mine, r.level);
        let level = practise(c, r.trade, xp);
        Ok(Made { thing, xp, level })
    })
}

/// What came out of the ground, a body or a box.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Haul { pub cells: u32, pub things: Vec<Stack> }

impl Haul {
    /// Leaves a share of it. Parts of a unit are left to the dice.
    pub fn part(mut self, share: f32, dice: &mut Dice) -> Haul {
        if share >= 1.0 { return self }
        let mut cut = |n: u32| (n as f32 * share.max(0.0) + dice.roll()) as u32;
        self.cells = cut(self.cells);
        self.things.retain_mut(|t| { t.count = cut(u32::from(t.count)) as u16; t.count > 0 });
        self
    }
}

/// Puts what is alike into one pile.
pub fn heap(things: Vec<Stack>) -> Vec<Stack> {
    let mut out: Vec<Stack> = vec![];
    for t in things {
        match out.iter_mut().find(|o| o.joins(&t) && u32::from(o.count) + u32::from(t.count) <= u32::from(o.item.get().stack)) { Some(o) => o.count += t.count, None => out.push(t) }
    }
    out
}

/// Share of what there is that this character finds with prey of a level. A person finds all of it.
pub fn finds(c: &Character, prey: u8) -> f32 { if crate::is_hand(c) { numbers::hand_finds(c.level, prey) } else { 1.0 } }

/// Least chance that a creature leaves a good of its table that the story asks for.
pub const SOUGHT: f32 = 0.6;

/// What this character finds on a creature of a level. `find` is the stat.
pub fn spoils(c: &Character, table: LootId, prey: u8, find: f32, dice: &mut Dice) -> Haul {
    let mut haul = loot(table, find, Some(c.class), dice).part(finds(c, prey), dice);
    for r in &table.get().rolls {
        let Some(item) = r.item.filter(|i| crate::tale::seeks(c, *i)) else { continue };
        let usual = r.chance * (1.0 + find.max(0.0));
        if usual < SOUGHT && haul.things.iter().all(|t| t.item != item) && dice.roll() < (SOUGHT - usual) / (1.0 - usual) { haul.things.push(Stack::new(item, between(r.count.map(u32::from), dice).max(1) as u16)) }
    }
    haul
}

#[derive(Clone, Debug)]
pub struct Gathered { /** For `bag::give`. What does not fit belongs on the ground. */ pub haul: Haul, pub xp: u32, pub level: Option<u8> }

/// A node above one's level can be worked for as long as a quest still asks for something that it gives.
pub fn may_gather(c: &Character, node: NodeId) -> Res {
    let n = node.get();
    let asked = || n.loot.get().rolls.iter().any(|r| r.item.is_some_and(|i| crate::tale::asks_for(c, i)));
    if level(c, n.trade) < n.level && !asked() { return no(format!("You would only ruin it. {} {}.", n.trade.get().name, n.level)) }
    Ok(())
}

/// Works a node once. The haul is not in the bag yet.
pub fn gather(c: &mut Character, node: NodeId, dice: &mut Dice) -> Res<Gathered> {
    may_gather(c, node)?;
    let n = node.get();
    let sheet = numbers::sheet(c);
    let mut haul = loot(n.loot, sheet.get(Stat::Find), Some(c.class), dice);
    for t in &mut haul.things { if t.item.get().stack > t.count && dice.roll() < sheet.get(Stat::Yield) { t.count += 1 } }
    let mine = level(c, n.trade);
    let xp = taught(if mine < n.level { n.xp * u32::from(mine) / u32::from(n.level) } else { n.xp }, mine, n.level);
    Ok(Gathered { haul, xp, level: practise(c, n.trade, xp) })
}

/// Rolls a table and those inside it. `find` is the stat, `who` the class that gear leans towards.
pub fn loot(table: LootId, find: f32, who: Option<ClassId>, dice: &mut Dice) -> Haul {
    let mut haul = Haul::default();
    roll(table, find.max(0.0), who, dice, 0, &mut haul);
    haul
}

fn roll(table: LootId, find: f32, who: Option<ClassId>, dice: &mut Dice, depth: u8, haul: &mut Haul) {
    if depth > 6 { return }
    let t = table.get();
    haul.cells = haul.cells.saturating_add(between(t.cells, dice));
    for r in &t.rolls {
        if dice.roll() >= r.chance * if r.chance < 1.0 { 1.0 + find } else { 1.0 } { continue }
        let count = between(r.count.map(u32::from), dice);
        if let Some(item) = r.item {
            let most = u32::from(item.get().stack.max(1));
            let mut left = count;
            while left > 0 { let n = left.min(most); left -= n; haul.things.push(Stack::new(item, n as u16)) }
        }
        if let Some(inner) = r.table { for _ in 0..count { roll(inner, find, who, dice, depth + 1, haul) } }
        if let Some(levels) = r.gear { for _ in 0..count { haul.things.extend(gear(levels, find, who, dice)) } }
    }
}

fn between([low, high]: [u32; 2], dice: &mut Dice) -> u32 { if high <= low { low } else { low + dice.below((high - low + 1) as usize) as u32 } }

/// Kinds of gear among which a find is made. Where fewer have the level, it comes from below.
const CHOICE: usize = 3;

/// Found gear between two levels, used, in some quality and with the words it carries. `who` gets something useful more often than not.
pub fn gear([low, high]: [u8; 2], find: f32, who: Option<ClassId>, dice: &mut Dice) -> Option<Stack> {
    let all = (0..=low).map(|down| numbers::gear([low - down, high]).collect::<Vec<ItemId>>()).find(|l| l.len() >= CHOICE).unwrap_or_default();
    let mine: Vec<ItemId> = who.map(|w| all.iter().copied().filter(|i| bag::suits(w, *i)).collect()).unwrap_or_default();
    let list = if !mine.is_empty() && dice.roll() < 0.6 { &mine } else { &all };
    if list.is_empty() { return None }
    let item = *dice.pick(list);
    let up = 1.0 + find.max(0.0);
    let quality = Quality::ALL[pick(&[0.18, 0.46, 0.23 * up, 0.095 * up, 0.028 * up, 0.007 * up], dice)];
    Some(found(item, quality, dice))
}

/// One piece of found gear of a given quality.
pub fn found(item: ItemId, quality: Quality, dice: &mut Dice) -> Stack {
    let mut s = Stack::new(item, 1);
    (s.quality, s.wear) = (quality, dice.below(31) as u8);
    let (one, two) = match quality { Quality::Scrap | Quality::Plain => (false, false), Quality::Sound => (true, false), Quality::Fine => (true, dice.roll() < 0.4), Quality::Master | Quality::Named => (true, true) };
    let first = usize::from(dice.roll() < 0.5);
    for (at, on) in [(first, one), (1 - first, two)] { if on { word(&mut s, at == 1, dice) } }
    s
}

/// The least and the most that a word may add to a stat: three times what words give today, since older versions may have given more.
fn reach(stat: Stat) -> [f32; 2] { content().affixes.iter().filter(|a| a.bonus == stat).flat_map(|a| a.amount).fold([0.0, 0.0], |r, v| [r[0].min(v * 3.0), r[1].max(v * 3.0)]) }

/// Brings the numbers of a thing from a save into their limits. The count may still be more than one pile.
pub fn trim(s: &mut Stack) {
    s.wear = s.wear.min(100);
    s.extra.truncate(4);
    for Bonus(stat, n) in &mut s.extra { let [least, most] = reach(*stat); *n = if n.is_nan() { 0.0 } else { n.clamp(least, most) } }
    if let Some(m) = &mut s.maker && (m.chars().count() > 32 || m.contains(char::is_control)) { *m = m.chars().filter(|c| !c.is_control()).take(32).collect() }
}

fn word(s: &mut Stack, after: bool, dice: &mut Dice) {
    let item = s.item.get();
    let list: Vec<(u16, f32)> = content().affixes.iter().enumerate().filter(|(_, a)| a.after == after && a.kinds.contains(&item.kind)).map(|(i, a)| (i as u16, a.weight.max(0.0))).collect();
    if list.is_empty() { return }
    let id = list[pick(&list.iter().map(|l| l.1).collect::<Vec<_>>(), dice)].0;
    let a = &content().affixes[id as usize];
    let t = (f32::from(item.level.max(1)) - 1.0) / 29.0;
    let v = (a.amount[0] + (a.amount[1] - a.amount[0]) * t) * dice.between(0.8, 1.15) * if s.quality == Quality::Named { 1.2 } else { 1.0 };
    let v = if v.abs() >= 2.0 { v.round() } else { (v * 1000.0).round() / 1000.0 };
    s.extra.push(Bonus(a.bonus, v));
    s.words[usize::from(after)] = Some(id);
}

/// What wears gear out.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Strain { /** A blow that was given. */ Strike, /** A blow that was taken. */ Hurt, /** A unit made or a node worked. */ Work, /** Waking at home. */ Fall }

/// Wears what is worn. Returns the place of something that has just worn out.
pub fn strain(c: &mut Character, how: Strain, dice: &mut Dice) -> Option<Slot> {
    let tear = |c: &mut Character, slot: Slot, by: u8| {
        let s = c.worn[slot as usize].as_mut()?;
        let before = s.wear;
        s.wear = s.wear.saturating_add(by).min(100);
        (before < 100 && s.wear >= 100).then_some(slot)
    };
    match how {
        Strain::Strike => if dice.roll() < 0.016 { tear(c, Slot::Weapon, 1) } else { None },
        Strain::Work => if dice.roll() < 0.12 { tear(c, Slot::Tool, 1) } else { None },
        Strain::Hurt => { let slot = *dice.pick(&[Slot::Offhand, Slot::Head, Slot::Body, Slot::Body, Slot::Hands, Slot::Feet]); if dice.roll() < 0.06 { tear(c, slot, 1) } else { None } }
        Strain::Fall => { let mut out = None; for &s in Slot::ALL { out = tear(c, s, 3).or(out) } out }
    }
}

/// What mending takes. Parts that are not in the bag are paid for.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Bill { pub cells: u32, pub parts: Vec<Some_> }

/// What it takes to mend one thing, or everything that is worn.
pub fn bill(c: &Character, at: Option<Place>) -> Bill {
    let mut need: BTreeMap<ItemId, f32> = BTreeMap::new();
    let mut cells = 0.0;
    for s in worn_out(c, at).iter().filter_map(|p| bag::look(c, *p)) {
        let share = f32::from(s.wear.min(100)) / 100.0;
        cells += s.item.get().value as f32 * worth(s.quality).1.min(4.0) * share * 0.08;
        if let Some(r) = content().recipes.iter().find(|r| r.gives.0 == s.item) { for (item, n) in wants(&r.takes) { *need.entry(item).or_insert(0.0) += n as f32 * share * 0.3 } }
    }
    let mut bill = Bill::default();
    for (item, n) in need {
        let n = n.round() as u32;
        let held = c.holds(item).min(n);
        if held > 0 { bill.parts.push(Some_(item, held.min(u32::from(u16::MAX)) as u16)) }
        cells += (n - held) as f32 * item.get().value as f32 * 1.4;
    }
    bill.cells = cells.ceil() as u32;
    bill
}

fn worn_out(c: &Character, at: Option<Place>) -> Vec<Place> {
    let all = match at { Some(p) => vec![p], None => Slot::ALL.iter().map(|s| Place::Worn(*s)).collect() };
    all.into_iter().filter(|p| bag::look(c, *p).is_some_and(|s| s.wear > 0 && slot_of(s.item.get().kind).is_some())).collect()
}

/// Makes one thing new again, or everything that is worn.
pub fn mend(c: &mut Character, at: Option<Place>) -> Res<Bill> {
    if matches!(at, Some(Place::Stash(_))) { return no("Take it out first.") }
    let places = worn_out(c, at);
    if places.is_empty() { return no("There is nothing to mend.") }
    let bill = bill(c, at);
    attempt(c, |c| {
        pay(c, bill.cells)?;
        for Some_(item, n) in &bill.parts { bag::take_some(c, *item, u32::from(*n), |s| s.wear == 0 || slot_of(s.item.get().kind).is_none())?; }
        for p in places { match p { Place::Bag(i) => if let Some(s) = &mut c.bag[i as usize] { s.wear = 0 }, Place::Worn(w) => if let Some(s) = &mut c.worn[w as usize] { s.wear = 0 }, Place::Stash(_) => {} } }
        Ok(())
    })?;
    Ok(bill)
}

/// What a thing is worth in cells, each, by quality and wear.
pub fn value(s: &Stack) -> f32 { s.item.get().value as f32 * worth(s.quality).1 * (1.0 - f32::from(s.wear.min(100)) / 200.0) }

/// Whether it is something that one makes a living with, rather than wears or carries for a quest.
pub fn is_goods(item: ItemId) -> bool { let i = item.get(); !i.bound && matches!(i.kind, ItemKind::Material | ItemKind::Component | ItemKind::Commodity | ItemKind::Consumable) }

#[cfg(test)]
mod tests {
    use super::*;
    use crate::trial::*;

    fn worker(xp: u32) -> Character { let mut c = bare("Odile"); for t in TradeId::all() { c.trades.insert(t, xp); } c }

    #[test]
    fn every_recipe_can_be_made_by_a_master() {
        let mut dice = Dice::new(3);
        for r in RecipeId::all() {
            let (mut c, recipe) = (worker(1_000_000), r.get());
            assert!(may_craft(&c, r, recipe.station).is_err());
            for (i, n) in wants(&recipe.takes) { assert_eq!(bag::put(&mut c.bag, Stack::new(i, n as u16)), None) }
            assert_eq!(most(&c, r), 1);
            let before = c.clone();
            assert!(craft(&mut worker(0), r, recipe.station, &mut dice).is_err());
            if let Some(s) = StationId::all().find(|s| *s != recipe.station) { assert!(craft(&mut c, r, s, &mut dice).is_err()); assert_eq!(c, before) }
            may_craft(&c, r, recipe.station).unwrap_or_else(|e| panic!("{}: {e}", recipe.id));
            assert_eq!(c, before);
            let made = craft(&mut c, r, recipe.station, &mut dice).unwrap();
            assert!(made.thing.count >= recipe.gives.1 && made.xp <= recipe.xp && seconds(&c, r) <= recipe.seconds);
            assert_eq!(owned(&c), std::iter::once((recipe.gives.0, i64::from(made.thing.count))).collect(), "{}", recipe.id);
            assert_eq!(made.thing.maker.is_some(), recipe.gives.0.get().stack <= 1);
        }
    }

    #[test]
    fn practice_makes_better_things() {
        for over in 0..20 { let o = odds(over); assert!((o.iter().sum::<f32>() - 1.0).abs() < 1e-5 && o.iter().all(|x| *x >= 0.0), "{o:?}") }
        assert!(odds(0)[4] < 0.01 && odds(12)[0] == 0.0 && odds(12)[4] > 0.1);
        assert_eq!((taught(100, 1, 1), taught(100, 5, 1), taught(100, 20, 1), taught(5, 20, 1)), (100, 100, 10, 1));
        let mut c = worker(0);
        assert_eq!(practise(&mut c, TradeId(0), numbers::trade_need(1)), Some(2));
    }

    #[test]
    fn tables_give_what_they_promise() {
        let mut dice = Dice::new(11);
        let mut words = 0;
        for t in LootId::all() {
            for _ in 0..200 {
                let h = loot(t, 0.3, Some(ClassId(1)), &mut dice);
                for s in &h.things { assert!(s.count > 0 && s.count <= s.item.get().stack.max(1), "{} drops {} {}", t.get().id, s.count, s.item.get().id); words += s.extra.len(); assert_eq!(s.extra.len(), s.words.iter().flatten().count()) }
            }
        }
        if !content().affixes.is_empty() && LootId::all().any(|t| t.get().rolls.iter().any(|r| r.gear.is_some())) { assert!(words > 0) }
        assert_eq!(loot_twice(9), loot_twice(9));
    }
    fn loot_twice(seed: u32) -> Vec<Haul> { let mut d = Dice::new(seed); LootId::all().map(|t| loot(t, 0.0, None, &mut d)).collect() }

    #[test]
    fn found_gear_carries_words_by_quality() {
        let mut dice = Dice::new(2);
        for i in numbers::gear([1, 30]).collect::<Vec<_>>() {
            assert_eq!(found(i, Quality::Plain, &mut dice).extra.len(), 0);
            let s = found(i, Quality::Named, &mut dice);
            assert!(s.extra.len() <= 2 && s.name().to_lowercase().contains(&i.get().name.to_lowercase()) && s.extra.iter().all(|b| b.1 != 0.0), "{s:?}");
        }
    }

    #[test]
    fn gear_is_found_at_every_level() {
        let mut dice = Dice::new(12);
        let ranges = LootId::all().flat_map(|t| t.get().rolls.iter().filter_map(|r| r.gear)).chain((1..=numbers::TOP).map(|l| [l.saturating_sub(2).max(1), l + 1]));
        for [low, high] in ranges.collect::<Vec<_>>() {
            let all: Vec<u8> = (0..60).map(|_| gear([low, high], 0.0, None, &mut dice).unwrap_or_else(|| panic!("nothing between {low} and {high}")).item.get().level).collect();
            assert!(all.iter().all(|l| *l <= high && *l + 6 >= low), "{low} to {high}: {all:?}");
        }
    }

    #[test]
    fn nodes_ask_for_the_trade() {
        let mut dice = Dice::new(8);
        for n in NodeId::all() {
            if n.get().level > 1 { assert!(gather(&mut worker(0), n, &mut dice).is_err()) }
            let mut c = worker(1_000_000);
            assert!((0..60).any(|_| !gather(&mut c, n, &mut dice).unwrap().haul.things.is_empty()), "{} gives nothing", n.get().id);
        }
    }

    #[test]
    fn a_hand_gathers_at_its_own_pace_and_crafts_like_anyone() {
        let (mut hand, mut other) = (of_class("Porter Nine", hands()[0]), person("Ines"));
        for xp in [0, 5_000] {
            for c in [&mut hand, &mut other] { c.level = 12; for t in TradeId::all() { c.trades.insert(t, xp); } }
            for n in NodeId::all() { let (h, p) = (gather_seconds(&hand, n), gather_seconds(&other, n)); assert!(p > 0.0 && p < h && (h / p - numbers::HAND_PACE).abs() < 1e-3, "{}: {h} and {p}", n.get().id) }
            for r in RecipeId::all() { assert_eq!(seconds(&hand, r), seconds(&other, r)) }
        }
    }

    #[test]
    fn a_job_opens_the_nodes_that_give_what_it_asks_for() {
        let mut dice = Dice::new(5);
        for q in rules::content::QuestId::all() {
            let Some((step, item, many)) = q.get().steps.iter().enumerate().find_map(|(s, t)| if let rules::content::Goal::Hold(i, n) = t.goal { Some((s, i, n)) } else { None }) else { continue };
            for n in NodeId::all().filter(|n| n.get().level > 1 && n.get().loot.get().rolls.iter().any(|r| r.item == Some(item))) {
                let mut c = bare("Odile");
                assert!(may_gather(&c, n).is_err());
                c.quests.insert(q, rules::person::Progress::On { step: step as u8, count: 0 });
                let got = gather(&mut c, n, &mut dice).unwrap();
                assert!(got.xp <= n.get().xp.div_ceil(2), "{} teaches {}", n.get().id, got.xp);
                c.trades.clear();
                assert_eq!(bag::put(&mut c.bag, Stack::new(item, many)), None);
                assert!(may_gather(&c, n).is_err(), "{} stays open", n.get().id);
            }
        }
    }

    #[test]
    fn a_hand_finds_less_far_below_its_level_and_a_person_never() {
        let (hand, other) = (of_class("Porter Nine", hands()[0]), person("Ines"));
        let table = LootId::all().filter(|l| l.get().cells[1] > 4 && l.get().rolls.iter().any(|r| r.item.is_some())).max_by_key(|l| l.get().cells[1]).unwrap();
        let sum = |c: &Character, prey: u8| {
            let mut dice = Dice::new(7);
            let (mut cells, mut things) = (0.0, 0.0);
            for _ in 0..20_000 { let h = spoils(c, table, prey, 0.0, &mut dice); cells += h.cells as f32; things += h.things.iter().map(|t| f32::from(t.count)).sum::<f32>(); assert!(h.things.iter().all(|t| t.count > 0)) }
            [cells, things]
        };
        let at = |c: &Character, level: u8, prey: u8| { let mut c = c.clone(); c.level = level; sum(&c, prey) };
        let whole = at(&other, 20, 1);
        assert_eq!((at(&other, 1, 1), at(&hand, 20, 16), at(&hand, 1, 30)), (whole, whole, whole));
        for (prey, share) in [(12, 0.5), (10, 0.25), (1, 0.25)] { for (got, all) in at(&hand, 20, prey).iter().zip(whole) { assert!((got / all - share).abs() < 0.02, "{prey}: {got} of {all}") } }
    }

    /// Steps that ask for a good which some creature leaves by chance: quest, step, good, how many, table, chance.
    fn sought(story: bool) -> Vec<(rules::content::QuestId, u8, ItemId, u16, LootId, f32)> {
        let tables: std::collections::BTreeSet<LootId> = rules::content::MonsterId::all().map(|m| m.get().loot).collect();
        let mut out = vec![];
        for q in rules::content::QuestId::all().filter(|q| (q.get().act != "work") == story) {
            for (step, s) in q.get().steps.iter().enumerate() {
                let rules::content::Goal::Hold(item, many) = s.goal else { continue };
                for t in &tables { out.extend(t.get().rolls.iter().filter(|r| r.item == Some(item) && r.chance < SOUGHT).map(|r| (q, step as u8, item, many, *t, r.chance))) }
            }
        }
        assert!(!out.is_empty());
        out
    }

    /// Share of creatures that leave a good to somebody whose quest waits at a step.
    fn leaves(c: &Character, (q, step, item, _, table, _): (rules::content::QuestId, u8, ItemId, u16, LootId, f32)) -> f32 {
        let (mut c, mut dice) = (c.clone(), Dice::new(11));
        c.quests.insert(q, rules::person::Progress::On { step, count: 0 });
        (0..20_000).filter(|_| spoils(&c, table, 1, 0.0, &mut dice).things.iter().any(|t| t.item == item)).count() as f32 / 20_000.0
    }

    #[test]
    fn a_creature_leaves_what_the_story_asks_for_more_often() {
        let hand = Character { level: 1, ..of_class("Porter Nine", hands()[0]) };
        for s in sought(true) {
            let (person, robot) = (leaves(&bare("Odile"), s), leaves(&hand, s));
            assert!((person - SOUGHT).abs() < 0.02 && (robot - s.5).abs() < 0.02, "{}: {person} for a person, {robot} for a hand", s.2.get().id);
        }
    }

    #[test]
    fn the_story_stops_helping_once_bag_and_locker_hold_enough() {
        for s in sought(true).into_iter().filter(|s| s.3 > 1) {
            let mut c = bare("Odile");
            bag::put(&mut c.bag, Stack::new(s.2, 1));
            bag::put(&mut c.stash, Stack::new(s.2, s.3 - 2));
            assert!((leaves(&c, s) - SOUGHT).abs() < 0.02, "{} stops too early", s.2.get().id);
            bag::put(&mut c.stash, Stack::new(s.2, 1));
            assert!((leaves(&c, s) - s.5).abs() < 0.02, "{} does not stop", s.2.get().id);
        }
    }

    #[test]
    fn a_job_changes_nothing_in_what_creatures_leave() {
        for s in sought(false) { let got = leaves(&bare("Odile"), s); assert!((got - s.5).abs() < 0.02, "{}: {got}", s.2.get().id) }
    }

    #[test]
    fn what_is_alike_lies_in_one_pile() {
        let (many, one) = (item(|i| i.stack >= 10).unwrap(), item(|i| i.stack == 1).unwrap());
        let got = heap(vec![Stack::new(many, 2), Stack::new(one, 1), Stack::new(many, 2), Stack::new(one, 1), Stack::new(many, 2)]);
        assert_eq!(got, [Stack::new(many, 6), Stack::new(one, 1), Stack::new(one, 1)]);
    }

    #[test]
    fn gear_wears_out_and_is_mended() {
        let mut c = person("Mirela");
        let mut dice = Dice::new(4);
        assert!(mend(&mut c, None).is_err());
        let out = (0..40_000).filter_map(|_| strain(&mut c, Strain::Strike, &mut dice)).collect::<Vec<_>>();
        assert_eq!(out, [Slot::Weapon]);
        for _ in 0..3 { strain(&mut c, Strain::Fall, &mut dice); }
        let cost = bill(&c, None);
        assert!(cost.cells > 0);
        c.cells = cost.cells - 1;
        assert!(mend(&mut c, None).is_err() && c.worn.iter().flatten().any(|s| s.wear > 0));
        c.cells = cost.cells;
        assert_eq!(mend(&mut c, None).unwrap(), cost);
        assert!(c.cells == 0 && c.worn.iter().flatten().all(|s| s.wear == 0));
        for r in RecipeId::all().filter(|r| slot_of(r.get().gives.0.get().kind).is_some()) {
            let mut c = bare("Mirela");
            c.bag[0] = Some(Stack { wear: 100, ..Stack::new(r.get().gives.0, 1) });
            let without = bill(&c, Some(Place::Bag(0)));
            for (i, n) in wants(&r.get().takes) { let _ = bag::give(&mut c, Stack::new(i, n as u16)); }
            let with = bill(&c, Some(Place::Bag(0)));
            assert!(with.cells <= without.cells && without.cells <= r.get().gives.0.get().value, "mending {} costs {}", r.get().id, without.cells);
            c.cells = with.cells;
            mend(&mut c, Some(Place::Bag(0))).unwrap();
        }
    }
}

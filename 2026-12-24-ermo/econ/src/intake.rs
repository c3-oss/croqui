//! The container that everyone fills together.

use crate::{Res, bag, make, no};
use rules::Character;
use rules::chance::Dice;
use rules::content::{ItemId, ItemKind, TradeId, content};
use rules::wire;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

/// People in a container.
pub const PEOPLE: u32 = 100;
/// Hours of better prices after one is filled. For `Exchange::cheer`.
pub const CHEER: f32 = 1.0;
/// The list grows no further after this one.
const LAST: u32 = 100_000;
/// Different goods on a list.
const GOODS: usize = 6;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Intake {
    /// From 1.
    pub number: u32,
    pub needs: Vec<Need>,
    /// People who walked out so far.
    #[serde(default)] pub people: u32,
    /// Points of everyone, for this container.
    #[serde(default)] pub points: BTreeMap<String, u32>,
    /// Thanks for filled containers that wait until their owner comes.
    #[serde(default)] owed: BTreeMap<String, Thanks>,
}

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Need { pub item: ItemId, pub given: u32, pub asked: u32 }

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Thanks { pub cells: u32, pub xp: u32 }

#[derive(Clone, Debug, PartialEq)]
pub struct Given { pub item: ItemId, pub count: u16, pub points: u32, pub xp: u32, /** The level that the experience brought. */ pub level: Option<u8>, /** This one was the last thing. */ pub full: Option<Full> }

/// A container opened. Everyone who helped can `claim` their thanks. Set `cheer` on every exchange.
#[derive(Clone, Debug, PartialEq)]
pub struct Full { pub number: u32, pub people: u32, /** Best first. */ pub helped: Vec<(String, u32)> }

/// Points for one of a thing. Rare things count for more than their price.
fn points(item: ItemId) -> u32 { let i = item.get(); (i.value.max(1) as f32 * (0.9 + 0.1 * f32::from(i.tier))).round().max(1.0) as u32 }

/// Cells that each good of a list is worth.
fn budget(number: u32) -> f32 { 330.0 * (1.0 + 0.25 * (number.max(1) - 1) as f32) }

/// Goods of one list: what people wear, eat and need when they wake, from each trade in turn, and dearer things with time.
fn list(number: u32) -> Vec<Need> {
    let budget = budget(number);
    let mut dice = Dice::new(number.wrapping_mul(7919) ^ 0x1A7E);
    let mut by_trade: BTreeMap<TradeId, Vec<ItemId>> = BTreeMap::new();
    for r in &content().recipes {
        let i = r.gives.0.get();
        if !make::is_goods(r.gives.0) || !matches!(i.kind, ItemKind::Commodity | ItemKind::Consumable) || i.value as f32 > budget / 3.0 || bag::KITS.contains(&&*i.id) { continue }
        let l = by_trade.entry(r.trade).or_default();
        if !l.contains(&r.gives.0) { l.push(r.gives.0) }
    }
    let mut chosen: Vec<ItemId> = vec![];
    while chosen.len() < GOODS && by_trade.values().any(|l| !l.is_empty()) {
        for l in by_trade.values_mut() { if chosen.len() < GOODS && !l.is_empty() { let i = l.remove(dice.below(l.len())); if !chosen.contains(&i) { chosen.push(i) } } }
    }
    chosen.into_iter().map(|item| {
        let n = (budget * dice.between(0.8, 1.2) / item.get().value.max(1) as f32).max(2.0);
        let asked = if n >= 20.0 { (n / 5.0).round() * 5.0 } else { n.round() } as u32;
        Need { item, given: 0, asked }
    }).collect()
}

impl Default for Intake { fn default() -> Intake { Intake::first() } }

impl Intake {
    pub fn first() -> Intake { Intake { number: 1, needs: list(1), people: 0, points: BTreeMap::new(), owed: BTreeMap::new() } }

    /// Share done, 0 to 1. Every good weighs the same.
    pub fn done(&self) -> f32 { if self.needs.is_empty() { 0.0 } else { self.needs.iter().map(|n| n.given as f32 / n.asked.max(1) as f32).sum::<f32>() / self.needs.len() as f32 } }

    /// Gives from the bag, no more than is still needed. Experience is added, points are written down.
    pub fn give(&mut self, c: &mut Character, item: ItemId, count: u16) -> Res<Given> {
        let Some(need) = self.needs.iter_mut().find(|n| n.item == item) else { return no("They have no use for that now.") };
        let missing = need.asked.saturating_sub(need.given);
        if missing == 0 { return no("They have enough of that.") }
        if count == 0 { return no("Not even one?") }
        let held = c.holds(item);
        if held == 0 { return no(format!("You have no {}.", item.get().name)) }
        let count = u32::from(count).min(missing).min(held) as u16;
        bag::take_item(c, item, u32::from(count))?;
        need.given += u32::from(count);
        let points = points(item).saturating_mul(u32::from(count));
        let all = self.points.entry(c.name.clone()).or_insert(0);
        *all = all.saturating_add(points);
        let xp = points.div_ceil(2);
        let level = crate::grow::xp(c, xp);
        let full = self.met().then(|| self.open());
        Ok(Given { item, count, points, xp, level, full })
    }

    /// The container opens, thanks are shared out by points and a larger list begins.
    fn open(&mut self) -> Full {
        let mut helped: Vec<(String, u32)> = std::mem::take(&mut self.points).into_iter().collect();
        helped.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
        for (who, points) in &helped {
            let t = self.owed.entry(who.clone()).or_default();
            t.cells = t.cells.saturating_add(points.div_ceil(3) + 10);
            t.xp = t.xp.saturating_add(points.saturating_add(25));
        }
        self.people = self.people.saturating_add(PEOPLE);
        let full = Full { number: self.number, people: self.people, helped };
        self.number = (self.number + 1).min(LAST);
        self.needs = list(self.number);
        full
    }

    /// Hands over the thanks that wait for someone, and tells the level they reach. Call it when a container opens and when someone comes in.
    pub fn claim(&mut self, c: &mut Character) -> Option<(Thanks, Option<u8>)> {
        let t = self.owed.remove(&c.name)?;
        crate::earn(c, t.cells);
        Some((t, crate::grow::xp(c, t.xp)))
    }

    /// Puts a loaded list in order when goods of it are gone from the world: an empty one is written anew,
    /// and a container that waited only for those opens now. Its numbers come into their limits.
    pub fn renew(&mut self) -> Option<Full> {
        self.number = self.number.clamp(1, LAST);
        self.people = self.people.min(LAST * PEOPLE);
        self.needs.truncate(GOODS);
        // No list asks for more than its budget in goods of one cell.
        let most = (budget(self.number) * 1.2) as u32 + 5;
        for n in &mut self.needs { n.asked = n.asked.clamp(1, most); n.given = n.given.min(n.asked) }
        if self.needs.is_empty() { self.needs = list(self.number); return None }
        self.met().then(|| self.open())
    }

    /// Someone who no longer exists has no name on the list and no thanks to come for. What they gave stays given.
    pub fn forget(&mut self, who: &str) { self.points.remove(who); self.owed.remove(who); }

    fn met(&self) -> bool { !self.needs.is_empty() && self.needs.iter().all(|n| n.given >= n.asked) }

    pub fn view(&self, who: &str) -> wire::Intake {
        let mut best: Vec<(String, u32)> = self.points.iter().map(|(n, p)| (n.clone(), *p)).collect();
        best.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
        best.truncate(5);
        wire::Intake { number: self.number, needs: self.needs.iter().map(|n| (n.item, n.given, n.asked)).collect(), done: self.done(), people: self.people, mine: self.points.get(who).copied().unwrap_or(0), best }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::trial::*;
    use rules::person::Stack;

    #[test]
    fn a_container_fills_opens_and_the_next_is_larger() {
        let mut intake = Intake::first();
        if intake.needs.is_empty() { return }
        let (mut a, mut b) = (bare("Ines"), bare("Teo"));
        assert!(intake.give(&mut a, intake.needs[0].item, 1).is_err());
        let mut worth = vec![];
        for number in 1..=12 {
            assert_eq!(intake.number, number);
            worth.push(intake.needs.iter().map(|n| n.asked * n.item.get().value).sum::<u32>());
            let mut full = None;
            for (i, n) in intake.needs.clone().into_iter().enumerate() {
                assert!(n.asked > 0);
                for left in (1..=n.asked).rev() {
                    let c = if (i + left as usize) % 3 == 0 { &mut b } else { &mut a };
                    c.bag.fill(None);
                    c.bag[0] = Some(Stack::new(n.item, 1));
                    assert!(full.is_none());
                    let g = intake.give(c, n.item, 5).unwrap();
                    assert_eq!((g.count, c.holds(n.item)), (1, 0));
                    full = g.full;
                }
                if full.is_none() { a.bag[0] = Some(Stack::new(n.item, 1)); assert!(intake.give(&mut a, n.item, 1).unwrap_err().contains("enough")) }
            }
            let full = full.expect("it is full");
            assert_eq!((full.number, full.people, full.helped.len()), (number, number * PEOPLE, 2));
            assert!(full.helped[0].1 >= full.helped[1].1);
            let before = a.cells;
            let (thanks, _) = intake.claim(&mut a).unwrap();
            assert!(a.cells == before + thanks.cells && intake.claim(&mut a).is_none());
        }
        assert!(worth[11] > worth[0] * 2, "{worth:?}");
        assert_eq!(intake.view("Ines").mine, 0);
        let need = intake.needs[0];
        b.bag[0] = Some(Stack::new(need.item, 1));
        intake.give(&mut b, need.item, 1).unwrap();
        assert!(intake.view("Teo").mine > 0);
        intake.forget("Teo");
        assert!(intake.claim(&mut b).is_none() && intake.view("Teo").best.is_empty() && intake.needs[0].given == 1);
    }

    #[test]
    fn a_container_does_not_wait_for_what_no_longer_exists() {
        let mut intake = Intake::first();
        if intake.needs.len() < 2 { return }
        assert!(intake.renew().is_none() && intake.number == 1);
        let mut c = bare("Ines");
        let last = intake.needs.pop().unwrap();
        intake.needs.truncate(1);
        let first = intake.needs[0];
        intake.needs.push(last);
        for _ in 0..first.asked { c.bag[0] = Some(Stack::new(first.item, 1)); assert!(intake.give(&mut c, first.item, 1).unwrap().full.is_none()) }
        assert!(intake.renew().is_none());
        intake.needs.pop();
        let full = intake.renew().unwrap();
        assert_eq!((full.number, full.helped.len(), intake.number, intake.people), (1, 1, 2, PEOPLE));
        assert!(intake.claim(&mut c).is_some() && intake.done() == 0.0);
        intake.needs.clear();
        assert!(intake.renew().is_none() && !intake.needs.is_empty() && intake.number == 2);
    }
}

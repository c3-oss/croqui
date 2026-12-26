//! A character, as it is saved and as its owner sees it.

use crate::content::{Bonus, ClassId, ItemId, MapId, Quality, QuestId, SkillId, Slot, TradeId};
use crate::numbers::{BAG, BAR, STASH};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Stack {
    pub item: ItemId,
    pub count: u16,
    #[serde(default = "plain")] pub quality: Quality,
    /// Found bonuses, and the words that name them.
    #[serde(default)] pub extra: Vec<Bonus>,
    #[serde(default)] pub words: [Option<u16>; 2],
    /// Who made it.
    #[serde(default)] pub maker: Option<String>,
    /// 0 is new, 100 is worn out.
    #[serde(default)] pub wear: u8,
}
fn plain() -> Quality { Quality::Plain }

impl Stack {
    pub fn new(item: ItemId, count: u16) -> Stack { Stack { item, count, quality: Quality::Plain, extra: vec![], words: [None; 2], maker: None, wear: 0 } }
    /// Whether two stacks are the same thing and may be put together.
    pub fn joins(&self, other: &Stack) -> bool { self.item == other.item && self.quality == other.quality && self.extra == other.extra && self.maker == other.maker && self.wear == other.wear && self.item.get().stack > 1 }
    pub fn weight(&self) -> f32 { self.item.get().weight * f32::from(self.count) }
    pub fn name(&self) -> String {
        let (all, item) = (&crate::content().affixes, self.item.get());
        let word = |i: usize| self.words[i].and_then(|w| all.get(w as usize)).map(|a| a.word.as_str());
        // "Stock prod" goes on in small letters behind a word, "Long Barrel" keeps its own.
        let small = || if item.name.chars().skip(1).any(char::is_uppercase) { item.name.clone() } else { item.name.to_lowercase() };
        let mut name = word(0).map_or_else(|| item.name.clone(), |w| format!("{w} {}", small()));
        if let Some(w) = word(1) { name = format!("{name} {w}") }
        name
    }
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Progress { /** The step that waits and how much of it is done. */ On { step: u8, count: u16 }, /** Unix seconds when it ended. */ Done { at: u64 } }

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Character {
    pub name: String,
    pub class: ClassId,
    /// Which of the sheets of the class.
    pub body: u8,
    pub level: u8,
    /// Towards the next level.
    pub xp: u32,
    /// Might, reflex, grit, wit.
    pub attributes: [u16; 4],
    pub points: u16,
    pub skill_points: u16,
    pub skills: Vec<(SkillId, u8)>,
    pub bar: [Option<SkillId>; BAR],
    pub cells: u32,
    pub bag: Vec<Option<Stack>>,
    pub worn: Vec<Option<Stack>>,
    pub stash: Vec<Option<Stack>>,
    pub trades: BTreeMap<TradeId, u32>,
    pub quests: BTreeMap<QuestId, Progress>,
    /// Quest shown on the screen.
    #[serde(default)] pub follows: Option<QuestId>,
    pub flags: BTreeMap<String, i32>,
    pub map: MapId,
    pub at: [f32; 2],
    pub life: f32,
    pub charge: f32,
    /// The hold where one wakes up.
    pub home: MapId,
    #[serde(default)] pub seen: Vec<MapId>,
    #[serde(default)] pub played: u32,
    #[serde(default)] pub deaths: u32,
}

impl Character {
    pub fn new(name: String, class: ClassId, body: u8, map: MapId, at: [f32; 2]) -> Character {
        let k = class.get();
        let mut c = Character {
            name, class, body, level: 1, xp: 0, attributes: k.attributes, points: 0, skill_points: 1, skills: vec![], bar: [None; BAR], cells: 12,
            bag: vec![None; BAG], worn: vec![None; Slot::ALL.len()], stash: vec![None; STASH], trades: BTreeMap::new(), quests: BTreeMap::new(), follows: None, flags: BTreeMap::new(),
            map, at, life: 1.0, charge: 1.0, home: map, seen: vec![map], played: 0, deaths: 0,
        };
        for &g in &k.gear { if let Some(s) = crate::numbers::slot_of(g.get().kind) { c.worn[s as usize] = Some(Stack::new(g, 1)) } }
        for (i, s) in k.bag.iter().enumerate() { c.bag[i] = Some(Stack::new(s.0, s.1)) }
        let sheet = crate::numbers::sheet(&c);
        (c.life, c.charge) = (sheet.get(crate::content::Stat::Life), sheet.get(crate::content::Stat::Charge));
        c
    }
    pub fn rank(&self, skill: SkillId) -> u8 { self.skills.iter().find(|s| s.0 == skill).map_or(0, |s| s.1) }
    pub fn weight(&self) -> f32 { self.bag.iter().chain(&self.worn).flatten().map(Stack::weight).sum() }
    pub fn holds(&self, item: ItemId) -> u32 { self.bag.iter().flatten().filter(|s| s.item == item).map(|s| u32::from(s.count)).sum() }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::content::{Stat, content};
    use crate::numbers::{sheet, slot_of};

    #[test]
    fn everyone_starts_whole_and_dressed() {
        for class in ClassId::all() {
            let (c, k) = (Character::new("Ines".into(), class, 0, MapId(0), [1.0, 2.0]), class.get());
            assert!(k.gear.iter().all(|g| c.worn[slot_of(g.get().kind).unwrap() as usize].as_ref().is_some_and(|s| s.item == *g)), "{}", k.id);
            assert!(k.bag.iter().all(|s| c.holds(s.0) >= u32::from(s.1)) && c.bag.len() == BAG && c.stash.len() == STASH);
            assert_eq!((c.life, c.charge), (sheet(&c).get(Stat::Life), sheet(&c).get(Stat::Charge)));
            assert!(c.weight() < sheet(&c).get(Stat::Carry), "{} can hardly walk", k.id);
        }
    }

    #[test]
    fn only_the_same_things_join() {
        let of = |stack: bool| ItemId::all().find(|i| (i.get().stack > 1) == stack).unwrap();
        let (pile, one) = (Stack::new(of(true), 3), Stack::new(of(false), 1));
        assert!(pile.joins(&Stack { count: 1, ..pile.clone() }) && !one.joins(&one.clone()) && !pile.joins(&one));
        for other in [Stack { wear: 1, ..pile.clone() }, Stack { quality: Quality::Fine, ..pile.clone() }, Stack { maker: Some("Bram".into()), ..pile.clone() }, Stack { extra: vec![Bonus(Stat::Life, 1.0)], ..pile.clone() }] { assert!(!pile.joins(&other)) }
        assert_eq!(pile.weight(), pile.item.get().weight * 3.0);
    }

    #[test]
    fn words_go_around_the_name() {
        let all = &content().affixes;
        let at = |after: bool| all.iter().position(|a| a.after == after).unwrap();
        let (a, b) = (at(false), at(true));
        let named = |item: &str, words| Stack { words, ..Stack::new(ItemId::of(item), 1) }.name();
        let both = [Some(a as u16), Some(b as u16)];
        assert_eq!(named("stock_prod", both), format!("{} stock prod {}", all[a].word, all[b].word));
        assert_eq!(named("long_barrel", both), format!("{} Long Barrel {}", all[a].word, all[b].word));
        assert_eq!((named("stock_prod", [None; 2]), named("stock_prod", [Some(u16::MAX), None])), ("Stock prod".into(), "Stock prod".into()));
    }

    #[test]
    fn a_character_comes_back_from_a_file_and_from_the_wire() {
        let mut c = Character::new("Ines".into(), ClassId(0), 1, MapId(0), [1.5, 2.5]);
        c.trades.insert(TradeId(0), 70);
        c.quests.insert(QuestId(0), Progress::On { step: 1, count: 2 });
        c.stash[3] = Some(Stack { extra: vec![Bonus(Stat::Find, 0.1)], words: [Some(0), None], maker: Some("Bram".into()), wear: 9, ..Stack::new(ItemId(0), 2) });
        assert_eq!(serde_json::from_str::<Character>(&serde_json::to_string(&c).unwrap()).unwrap(), c);
        assert_eq!(postcard::from_bytes::<Character>(&postcard::to_stdvec(&c).unwrap()).unwrap(), c);
    }
}

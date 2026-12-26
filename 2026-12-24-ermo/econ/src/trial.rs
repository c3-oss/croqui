//! Things the tests share. They use the real content, and pass over what it lacks.

use rules::Character;
use rules::content::{ClassId, Item, ItemId, MapId};
use rules::person::Stack;
use std::collections::BTreeMap;

pub fn people() -> Vec<ClassId> { ClassId::all().filter(|k| !k.get().hand).collect() }
pub fn hands() -> Vec<ClassId> { let all: Vec<ClassId> = ClassId::all().filter(|k| k.get().hand).collect(); assert!(!all.is_empty(), "no class is a hand"); all }
pub fn person(name: &str) -> Character { of_class(name, people()[0]) }
pub fn of_class(name: &str, class: ClassId) -> Character { Character::new(name.into(), class, 0, MapId(0), [0.0; 2]) }
pub fn bare(name: &str) -> Character { let mut c = person(name); c.bag.fill(None); c.worn.fill(None); c }
pub fn item(which: impl Fn(&Item) -> bool) -> Option<ItemId> { ItemId::all().find(|i| which(i.get())) }
pub fn tally<'a>(things: impl IntoIterator<Item = &'a Stack>, into: &mut BTreeMap<ItemId, i64>) { for t in things { *into.entry(t.item).or_insert(0) += i64::from(t.count) } }
pub fn owned(c: &Character) -> BTreeMap<ItemId, i64> { let mut all = BTreeMap::new(); tally(c.bag.iter().chain(&c.worn).chain(&c.stash).flatten(), &mut all); all }

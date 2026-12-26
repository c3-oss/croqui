//! The bag, what is worn and the stash.

use crate::{Res, an, attempt, no, settle};
use rules::Character;
use rules::chance::Dice;
use rules::content::{ItemId, ItemKind, Slot, Stat, Use};
use rules::numbers::{self, slot_of};
use rules::person::Stack;
use rules::wire::Place;

fn spot(c: &mut Character, at: Place) -> Res<&mut Option<Stack>> {
    match at { Place::Bag(i) => c.bag.get_mut(i as usize), Place::Worn(s) => c.worn.get_mut(s as usize), Place::Stash(i) => c.stash.get_mut(i as usize) }.ok_or_else(|| "There is no such place.".into())
}

pub fn look(c: &Character, at: Place) -> Option<&Stack> {
    match at { Place::Bag(i) => c.bag.get(i as usize), Place::Worn(s) => c.worn.get(s as usize), Place::Stash(i) => c.stash.get(i as usize) }?.as_ref()
}

fn most(item: ItemId) -> u16 { item.get().stack.max(1) }

/// How many of this thing fit in these places.
pub fn fits(places: &[Option<Stack>], thing: &Stack) -> u32 {
    let most = most(thing.item);
    places.iter().map(|p| u32::from(match p { None => most, Some(s) if s.joins(thing) => most.saturating_sub(s.count), _ => 0 })).sum()
}

/// Puts a thing on piles of its kind and then in free places. What does not fit comes back.
pub fn put(places: &mut [Option<Stack>], mut thing: Stack) -> Option<Stack> {
    let most = most(thing.item);
    for s in places.iter_mut().flatten() {
        if thing.count > 0 && s.joins(&thing) { let n = most.saturating_sub(s.count).min(thing.count); s.count += n; thing.count -= n }
    }
    for p in places.iter_mut().filter(|p| p.is_none()) {
        if thing.count == 0 { break }
        let n = most.min(thing.count);
        thing.count -= n;
        *p = Some(Stack { count: n, ..thing.clone() });
    }
    (thing.count > 0).then_some(thing)
}

/// Puts a thing in the bag. What does not fit comes back and belongs on the ground.
#[must_use]
pub fn give(c: &mut Character, thing: Stack) -> Option<Stack> { put(&mut c.bag, thing) }

/// Puts everything in the bag or nothing.
pub fn give_all(c: &mut Character, things: Vec<Stack>) -> Res {
    let mut bag = c.bag.clone();
    for t in things { if put(&mut bag, t).is_some() { return no("Your bag is full.") } }
    c.bag = bag;
    Ok(())
}

/// Takes out of one place, all of it when `count` is more.
pub fn take(c: &mut Character, at: Place, count: u16) -> Res<Stack> {
    if count == 0 { return no("Not even one?") }
    let place = spot(c, at)?;
    let Some(s) = place else { return no("There is nothing there.") };
    let out = if count >= s.count { place.take() } else { s.count -= count; Some(Stack { count, ..s.clone() }) };
    if matches!(at, Place::Worn(_)) { settle(c) }
    out.ok_or_else(|| "There is nothing there.".into())
}

/// Takes a number of one item out of the bag, the poorest first, among those that `which` accepts.
pub fn take_some(c: &mut Character, item: ItemId, count: u32, which: impl Fn(&Stack) -> bool) -> Res<Vec<Stack>> {
    if count == 0 { return no("Not even one?") }
    let mut at: Vec<usize> = (0..c.bag.len()).filter(|&i| c.bag[i].as_ref().is_some_and(|s| s.item == item && which(s))).collect();
    let held: u32 = at.iter().filter_map(|&i| c.bag[i].as_ref()).map(|s| u32::from(s.count)).sum();
    if held < count { return no(format!("You are {} {} short.", count - held, item.get().name)) }
    at.sort_by_key(|&i| c.bag[i].as_ref().map(|s| (s.extra.len(), s.quality, s.maker.is_some(), 100 - s.wear.min(100), s.count)));
    let (mut left, mut out) = (count, vec![]);
    for i in at {
        if left == 0 { break }
        let s = take(c, Place::Bag(i as u8), left.min(u32::from(u16::MAX)) as u16)?;
        left -= u32::from(s.count);
        out.push(s);
    }
    Ok(out)
}

/// Takes a number of one item out of the bag, the poorest first.
pub fn take_item(c: &mut Character, item: ItemId, count: u32) -> Res<Vec<Stack>> { take_some(c, item, count, |_| true) }

fn two_hands(s: &Stack) -> bool { let i = s.item.get(); i.kind == ItemKind::Weapon && i.weapon.as_ref().is_some_and(|w| w.two_hands) }

/// Whether someone could ever use this thing, by class alone.
pub fn suits(class: rules::content::ClassId, item: ItemId) -> bool {
    let i = item.get();
    (i.classes.is_empty() || i.classes.contains(&class)) && (i.kind != ItemKind::Weapon || i.weapon.as_ref().is_none_or(|w| class.get().weapons.contains(&w.kind)))
}

/// Whether a thing may be worn in a place, by kind, class and level.
pub fn may_wear(c: &Character, thing: &Stack, slot: Slot) -> Res {
    let item = thing.item.get();
    let right = match slot_of(item.kind) { None => return no("You cannot wear that."), Some(Slot::DeviceA) => matches!(slot, Slot::DeviceA | Slot::DeviceB), Some(s) => s == slot };
    if !right { return no("It does not go there.") }
    if !suits(c.class, thing.item) { return no(format!("That is no use to {}.", an(&c.class.get().name))) }
    if c.level < item.level { return no(format!("You are not ready for that. Level {}.", item.level)) }
    Ok(())
}

/// Wears one of what lies in the bag or the stash. What was worn takes its place there.
fn wear_from(c: &mut Character, from: Place, slot: Slot) -> Res {
    let Some(thing) = look(c, from) else { return no("There is nothing there.") };
    may_wear(c, thing, slot)?;
    attempt(c, |c| {
        let new = take(c, from, 1)?;
        let other = if two_hands(&new) { Some(Slot::Offhand) } else if slot == Slot::Offhand && c.worn[Slot::Weapon as usize].as_ref().is_some_and(two_hands) { Some(Slot::Weapon) } else { None };
        let old = c.worn[slot as usize].replace(new);
        let other = other.and_then(|o| c.worn[o as usize].take());
        let place = spot(c, from)?;
        let old = if place.is_none() { *place = old; None } else { old };
        for t in old.into_iter().chain(other) { if give(c, t).is_some() { return no("There is no room for what you take off.") } }
        settle(c);
        Ok(())
    })
}

/// Moves, splits, puts together or changes places, with every rule of what may be worn.
/// `stash` tells whether the locker is at hand.
pub fn shift(c: &mut Character, from: Place, to: Place, count: u16, stash: bool) -> Res {
    if !stash && (matches!(from, Place::Stash(_)) || matches!(to, Place::Stash(_))) { return no("Your locker is not here.") }
    spot(c, to)?;
    let Some(thing) = look(c, from).cloned() else { return no("There is nothing there.") };
    if count == 0 { return no("Not even one?") }
    if from == to { return Ok(()) }
    let there = look(c, to).cloned();
    match (from, to) {
        (Place::Worn(a), Place::Worn(b)) => { may_wear(c, &thing, b)?; c.worn.swap(a as usize, b as usize); Ok(()) }
        (_, Place::Worn(slot)) => wear_from(c, from, slot),
        (Place::Worn(slot), _) => match there {
            Some(t) if may_wear(c, &t, slot).is_ok() => wear_from(c, to, slot),
            there => attempt(c, |c| {
                let s = take(c, from, 1)?;
                if there.is_none() { *spot(c, to)? = Some(s); return Ok(()) }
                let full = if matches!(to, Place::Stash(_)) { put(&mut c.stash, s) } else { put(&mut c.bag, s) };
                if full.is_some() { no("There is no room for what you take off.") } else { Ok(()) }
            }),
        },
        _ => {
            let whole = count >= thing.count;
            match there {
                None => { let s = take(c, from, count)?; *spot(c, to)? = Some(s) }
                Some(t) if t.joins(&thing) => {
                    let n = most(t.item).saturating_sub(t.count).min(count).min(thing.count);
                    if n > 0 { take(c, from, n)?; if let Some(t) = spot(c, to)? { t.count += n } } else if !whole { return no("That pile is full.") }
                }
                Some(t) if whole => { *spot(c, from)? = Some(t); *spot(c, to)? = Some(thing) }
                Some(_) => return no("Something else is there."),
            }
            Ok(())
        }
    }
}

/// What came of using a thing.
#[derive(Clone, Debug)]
pub enum Used {
    /// One is gone. Apply this and start its rest.
    Spent(ItemId, &'static Use),
    /// One is gone and what is worn there is mended a little. Start its rest.
    Mended(ItemId, Slot, &'static Use),
    Wore(Slot), TookOff(Slot),
}

/// Kits that mend what one wears, up to their own level.
pub(crate) const KITS: [&str; 3] = ["patch_kit", "repair_kit", "master_kit"];
/// Wear that a kit takes off.
const MENDS: u8 = 25;

fn patch(c: &mut Character, at: Place, kit: ItemId, effect: &'static Use) -> Res<Used> {
    let worn = |s: &Slot| c.worn[*s as usize].as_ref().filter(|t| t.wear > 0);
    let Some(slot) = Slot::ALL.iter().copied().filter(|s| worn(s).is_some_and(|t| t.item.get().level <= kit.get().level)).max_by_key(|s| worn(s).map(|t| t.wear)) else {
        return no(if Slot::ALL.iter().any(|s| worn(s).is_some()) { "This is too simple for what you wear." } else { "Nothing you wear needs it." });
    };
    take(c, at, 1)?;
    if let Some(t) = &mut c.worn[slot as usize] { t.wear = t.wear.saturating_sub(MENDS) }
    Ok(Used::Mended(kit, slot, effect))
}

/// What a thing does when it is eaten, drunk or fitted. Look at this first to see whether it still rests.
pub fn effect(c: &Character, at: Place) -> Option<&'static Use> { look(c, at).and_then(|s| s.item.get().effect.as_ref()) }

/// Spends one of a thing, or wears it, or takes it off.
pub fn uses(c: &mut Character, at: Place) -> Res<Used> {
    let Some(thing) = look(c, at) else { return no("There is nothing there.") };
    let (id, item) = (thing.item, thing.item.get());
    if let Place::Worn(slot) = at {
        let Some(free) = c.bag.iter().position(Option::is_none) else { return no("There is no room for what you take off.") };
        return shift(c, at, Place::Bag(free as u8), 1, false).map(|()| Used::TookOff(slot));
    }
    if matches!(at, Place::Stash(_)) { return no("Take it out first.") }
    if let Some(slot) = slot_of(item.kind) {
        let free = |s: Slot| c.worn[s as usize].is_none();
        let slot = if slot == Slot::DeviceA && !free(Slot::DeviceA) && free(Slot::DeviceB) { Slot::DeviceB } else { slot };
        return wear_from(c, at, slot).map(|()| Used::Wore(slot));
    }
    let Some(effect) = &item.effect else { return no("You turn it over in your hands. Nothing.") };
    if KITS.contains(&&*item.id) { return patch(c, at, id, effect) }
    if c.level < item.level { return no(format!("You are not ready for that. Level {}.", item.level)) }
    if !suits(c.class, id) { return no(format!("That is no use to {}.", an(&c.class.get().name))) }
    take(c, at, 1)?;
    Ok(Used::Spent(id, effect))
}

/// Whether a thing may leave its owner.
pub fn may_part(thing: &Stack) -> Res { let i = thing.item.get(); if i.bound || i.kind == ItemKind::Key { no("That stays with you.") } else { Ok(()) } }

/// Takes a thing out to lie on the ground.
pub fn drop(c: &mut Character, at: Place, count: u16) -> Res<Stack> {
    if matches!(at, Place::Stash(_)) { return no("Take it out first.") }
    let Some(thing) = look(c, at) else { return no("There is nothing there.") };
    may_part(thing)?;
    take(c, at, count)
}

/// Hands a thing from the bag of one to the stash of another, all of it or nothing. Returns what changed hands.
pub fn pass(from: &mut Character, to: &mut Character, at: Place, count: u16) -> Res<Stack> {
    match at { Place::Bag(_) => {} Place::Worn(_) => return no("Take it off first."), Place::Stash(_) => return no("Take it out first.") }
    let Some(thing) = look(from, at) else { return no("There is nothing there.") };
    may_part(thing)?;
    if count == 0 { return no("Not even one?") }
    let thing = Stack { count: count.min(thing.count), ..thing.clone() };
    if fits(&to.stash, &thing) < u32::from(thing.count) { return no(format!("There is no room in the locker of {}.", to.name)) }
    take(from, at, thing.count)?;
    put(&mut to.stash, thing.clone());
    Ok(thing)
}

/// Puts piles together and in order. For the bag or the stash.
pub fn sort(places: &mut [Option<Stack>]) {
    let mut things: Vec<Stack> = places.iter().flatten().cloned().collect();
    things.sort_by(|a, b| {
        let key = |s: &Stack| { let i = s.item.get(); (order(i.kind), std::cmp::Reverse(i.tier), s.item, std::cmp::Reverse(s.quality), s.wear, s.maker.clone(), std::cmp::Reverse(s.count)) };
        key(a).cmp(&key(b))
    });
    let mut new = vec![None; places.len()];
    for t in things { if put(&mut new, t).is_some() { return } }
    places.clone_from_slice(&new);
}

fn order(k: ItemKind) -> u8 {
    use ItemKind as K;
    match k { K::Consumable => 0, K::Weapon => 1, K::Offhand => 2, K::Head | K::Body | K::Hands | K::Feet => 3, K::Pack | K::Device | K::Tool => 4, K::Commodity => 5, K::Component => 6, K::Material => 7, K::Key => 8 }
}

/// Kilos carried, and how many before it slows.
pub fn weight(c: &Character) -> (f32, f32) { (c.weight(), numbers::sheet(c).get(Stat::Carry)) }

/// What someone who wakes at home left where they fell: a quarter to a half of each pile of goods, but nothing that an open quest wants.
pub fn spill(c: &mut Character, dice: &mut Dice) -> Vec<Stack> {
    let mut out = vec![];
    for i in 0..c.bag.len() {
        let Some(s) = &c.bag[i] else { continue };
        if !matches!(s.item.get().kind, ItemKind::Material | ItemKind::Component) || may_part(s).is_err() { continue }
        let spare = c.holds(s.item).saturating_sub(crate::tale::wants(c, s.item));
        let n = ((f32::from(s.count) * dice.between(0.25, 0.5) + dice.roll() * 0.99) as u16).min(spare.min(u32::from(u16::MAX)) as u16);
        if n > 0 && let Ok(s) = take(c, Place::Bag(i as u8), n) { out.push(s) }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::trial::*;
    use rules::content::{ClassId, Quality};

    fn pile() -> ItemId { item(|i| i.stack >= 10 && i.kind == ItemKind::Material && !i.bound).expect("a material") }
    fn gear(c: &Character, which: impl Fn(&rules::content::Item) -> bool) -> Option<ItemId> { ItemId::all().find(|i| suits(c.class, *i) && which(i.get())) }

    #[test]
    fn a_fall_leaves_what_an_open_quest_wants() {
        use rules::content::{Goal, QuestId};
        let mut dice = Dice::new(2);
        for q in QuestId::all() {
            let Some((step, item, many)) = q.get().steps.iter().enumerate().find_map(|(s, t)| if let Goal::Hold(i, n) = t.goal { Some((s, i, n)) } else { None }) else { continue };
            for more in [0, 30] {
                let mut c = bare("Wick");
                for _ in 0..many + more { let _ = give(&mut c, Stack::new(item, 1)); }
                c.quests.insert(q, rules::person::Progress::On { step: (step + 1).min(q.get().steps.len() - 1) as u8, count: 0 });
                let had = c.holds(item);
                for _ in 0..20 { spill(&mut c, &mut dice); }
                let left = c.holds(item);
                assert!(left >= u32::from(many) && (more == 0) == (left == had) || !matches!(item.get().kind, ItemKind::Material | ItemKind::Component), "{}: {left} of {had}", q.get().id);
            }
        }
    }

    #[test]
    fn piles_fill_up_and_the_rest_comes_back() {
        let mut c = bare("Wick");
        let (id, most) = (pile(), pile().get().stack);
        assert_eq!(give(&mut c, Stack::new(id, most - 1)), None);
        assert_eq!(give(&mut c, Stack::new(id, 3)), None);
        assert_eq!((c.bag[0].as_ref().map(|s| s.count), c.bag[1].as_ref().map(|s| s.count)), (Some(most), Some(2)));
        let mut small = vec![None; 2];
        assert_eq!(fits(&small, &Stack::new(id, 1)), u32::from(most) * 2);
        assert_eq!(put(&mut small, Stack::new(id, most * 2 + 5)).map(|s| s.count), Some(5));
        assert!(give_all(&mut c, vec![Stack::new(id, most); 40]).is_err());
        assert_eq!(c.holds(id), u32::from(most) + 2);
    }

    #[test]
    fn splits_joins_and_changes_places() {
        let mut c = bare("Dov");
        let (id, other) = (pile(), item(|i| i.stack == 1 && !i.bound).unwrap());
        c.bag[0] = Some(Stack::new(id, 8));
        shift(&mut c, Place::Bag(0), Place::Bag(5), 3, false).unwrap();
        assert_eq!((c.bag[0].as_ref().unwrap().count, c.bag[5].as_ref().unwrap().count), (5, 3));
        shift(&mut c, Place::Bag(5), Place::Bag(0), 1, false).unwrap();
        assert_eq!((c.bag[0].as_ref().unwrap().count, c.bag[5].as_ref().unwrap().count), (6, 2));
        shift(&mut c, Place::Bag(5), Place::Bag(0), 9, false).unwrap();
        assert_eq!((c.bag[0].as_ref().unwrap().count, c.bag[5].clone()), (8, None));
        c.bag[1] = Some(Stack::new(other, 1));
        shift(&mut c, Place::Bag(0), Place::Bag(1), u16::MAX, false).unwrap();
        assert_eq!((c.bag[0].as_ref().unwrap().item, c.bag[1].as_ref().unwrap().item), (other, id));
        assert!(shift(&mut c, Place::Bag(1), Place::Bag(0), 2, false).is_err());
        assert!(shift(&mut c, Place::Bag(1), Place::Stash(0), 2, false).is_err());
        shift(&mut c, Place::Bag(1), Place::Stash(0), 2, true).unwrap();
        assert_eq!(c.stash[0].as_ref().unwrap().count, 2);
        for (from, to, n) in [(Place::Bag(39), Place::Bag(0), 1), (Place::Bag(200), Place::Bag(0), 1), (Place::Bag(0), Place::Bag(200), 1), (Place::Bag(0), Place::Bag(2), 0)] { assert!(shift(&mut c, from, to, n, true).is_err()) }
    }

    #[test]
    fn two_hands_and_the_offhand_exclude_each_other() {
        for class in ClassId::all() {
            let mut c = of_class("Pilar", class);
            c.level = 30;
            c.bag.fill(None);
            c.worn.fill(None);
            let two = gear(&c, |i| i.weapon.as_ref().is_some_and(|w| w.two_hands) && i.kind == ItemKind::Weapon);
            let (Some(two), Some(off)) = (two, gear(&c, |i| i.kind == ItemKind::Offhand)) else { continue };
            (c.bag[0], c.bag[1]) = (Some(Stack::new(two, 1)), Some(Stack::new(off, 1)));
            let worn = |c: &Character, s: Slot| c.worn[s as usize].as_ref().map(|s| s.item);
            uses(&mut c, Place::Bag(1)).unwrap();
            uses(&mut c, Place::Bag(0)).unwrap();
            assert_eq!((worn(&c, Slot::Weapon), worn(&c, Slot::Offhand), c.holds(off)), (Some(two), None, 1));
            let at = c.bag.iter().position(Option::is_some).unwrap() as u8;
            uses(&mut c, Place::Bag(at)).unwrap();
            assert_eq!((worn(&c, Slot::Weapon), worn(&c, Slot::Offhand), c.holds(two)), (None, Some(off), 1));
            let filler = item(|i| i.stack == 1 && !i.bound).unwrap();
            let old = Stack::new(two, 1);
            for b in &mut c.bag { if b.is_none() { *b = Some(Stack::new(filler, 1)) } }
            let at = c.bag.iter().position(|b| b.as_ref() == Some(&old)).unwrap() as u8;
            uses(&mut c, Place::Bag(at)).unwrap();
            assert_eq!(c.bag[at as usize].as_ref().map(|s| s.item), Some(off));
        }
    }

    #[test]
    fn gear_asks_for_class_and_level_and_a_place() {
        let mut c = bare("Yusra");
        if let Some(high) = gear(&c, |i| i.level > 5 && slot_of(i.kind) == Some(Slot::Body)) {
            c.bag[0] = Some(Stack::new(high, 1));
            assert!(uses(&mut c, Place::Bag(0)).unwrap_err().contains("Level"));
            c.level = 30;
            assert!(shift(&mut c, Place::Bag(0), Place::Worn(Slot::Head), 1, false).is_err());
            assert!(matches!(uses(&mut c, Place::Bag(0)), Ok(Used::Wore(Slot::Body))));
            assert!(matches!(uses(&mut c, Place::Worn(Slot::Body)), Ok(Used::TookOff(Slot::Body))));
        }
        c.level = 30;
        if let Some(other) = ItemId::all().find(|i| slot_of(i.get().kind).is_some() && !suits(c.class, *i)) { c.bag[3] = Some(Stack::new(other, 1)); assert!(uses(&mut c, Place::Bag(3)).is_err()) }
        if let Some(d) = gear(&c, |i| i.kind == ItemKind::Device) {
            c.bag.fill(None);
            for i in 0..3 { c.bag[i] = Some(Stack::new(d, 1)) }
            assert!(matches!(uses(&mut c, Place::Bag(0)), Ok(Used::Wore(Slot::DeviceA))));
            assert!(matches!(uses(&mut c, Place::Bag(1)), Ok(Used::Wore(Slot::DeviceB))));
            shift(&mut c, Place::Worn(Slot::DeviceA), Place::Worn(Slot::DeviceB), 1, false).unwrap();
            uses(&mut c, Place::Bag(2)).unwrap();
            assert_eq!(c.holds(d), 1);
        }
    }

    #[test]
    fn bound_things_stay_and_medicine_goes() {
        let mut c = bare("Anselm");
        if let Some(k) = item(|i| i.kind == ItemKind::Key || i.bound) { c.bag[0] = Some(Stack::new(k, 1)); assert!(drop(&mut c, Place::Bag(0), 1).is_err()) }
        if let Some(m) = gear(&c, |i| i.effect.is_some() && i.kind == ItemKind::Consumable && i.level <= 1) {
            c.bag[1] = Some(Stack::new(m, 2));
            assert!(matches!(uses(&mut c, Place::Bag(1)), Ok(Used::Spent(i, _)) if i == m));
            assert_eq!(drop(&mut c, Place::Bag(1), 9).unwrap().count, 1);
            assert!(uses(&mut c, Place::Bag(1)).is_err());
        }
    }

    #[test]
    fn a_kit_mends_the_most_worn_thing_it_is_good_for() {
        let (Some(kit), mut c) = (ItemId::find("patch_kit"), person("Ama")) else { return };
        let Some(high) = gear(&c, |i| i.level > kit.get().level && slot_of(i.kind) == Some(Slot::Head)) else { return };
        let Some(low) = gear(&c, |i| i.level <= kit.get().level && slot_of(i.kind) == Some(Slot::Body)) else { return };
        c.worn.fill(None);
        c.bag[0] = Some(Stack::new(kit, 5));
        assert!(uses(&mut c, Place::Bag(0)).unwrap_err().contains("needs"));
        c.worn[Slot::Head as usize] = Some(Stack { wear: 90, ..Stack::new(high, 1) });
        assert!(uses(&mut c, Place::Bag(0)).unwrap_err().contains("simple"));
        c.worn[Slot::Body as usize] = Some(Stack { wear: 40, ..Stack::new(low, 1) });
        for left in [15, 0] { assert!(matches!(uses(&mut c, Place::Bag(0)), Ok(Used::Mended(_, Slot::Body, _)))); assert_eq!(c.worn[Slot::Body as usize].as_ref().unwrap().wear, left) }
        assert!(uses(&mut c, Place::Bag(0)).is_err());
        assert_eq!((c.holds(kit), c.worn[Slot::Head as usize].as_ref().unwrap().wear), (3, 90));
    }

    #[test]
    fn a_thing_passes_whole_or_not_at_all() {
        let (mut a, mut b) = (bare("Porter Nine"), bare("Ines"));
        let (id, most) = (pile(), pile().get().stack);
        a.bag[0] = Some(Stack { maker: Some("Bram".into()), ..Stack::new(id, 8) });
        assert_eq!(pass(&mut a, &mut b, Place::Bag(0), 3).unwrap().count, 3);
        assert_eq!((a.holds(id), b.stash[0].clone().unwrap().count, b.stash[0].clone().unwrap().maker), (5, 3, Some("Bram".into())));
        for (at, n) in [(Place::Bag(0), 0), (Place::Bag(1), 1), (Place::Bag(99), 1), (Place::Worn(Slot::Head), 1), (Place::Stash(0), 1)] { assert!(pass(&mut a, &mut b, at, n).is_err()) }
        b.stash.fill(Some(Stack::new(id, most)));
        b.stash[7] = Some(Stack { count: most - 4, ..a.bag[0].clone().unwrap() });
        let before = (a.clone(), b.clone());
        assert!(pass(&mut a, &mut b, Place::Bag(0), 5).unwrap_err().contains("Ines"));
        assert_eq!((&a, &b), (&before.0, &before.1));
        assert_eq!(pass(&mut a, &mut b, Place::Bag(0), 4).unwrap().count, 4);
        assert_eq!(b.stash[7].as_ref().unwrap().count, most);
        b.stash[0] = None;
        assert_eq!(pass(&mut a, &mut b, Place::Bag(0), u16::MAX).unwrap().count, 1);
        assert_eq!(a.holds(id), 0);
        b.stash[0] = None;
        for k in ItemId::all().filter(|i| i.get().bound || i.get().kind == ItemKind::Key) { a.bag[0] = Some(Stack::new(k, 1)); assert!(pass(&mut a, &mut b, Place::Bag(0), 1).is_err() && a.holds(k) == 1 && b.stash[0].is_none()) }
    }

    #[test]
    fn nothing_is_lost_whatever_one_does() {
        let mut dice = Dice::new(5);
        for class in ClassId::all() {
            let mut c = of_class("Hollis", class);
            c.level = 15;
            let all: Vec<ItemId> = ItemId::all().collect();
            for _ in 0..45 { let i = *dice.pick(&all); let mut s = Stack::new(i, 1 + dice.below(i.get().stack as usize) as u16); s.quality = *dice.pick(Quality::ALL); let _ = put(&mut c.bag, s.clone()).and_then(|s| put(&mut c.stash, s)); }
            let before = owned(&c);
            for step in 0..4000 {
                let place = |dice: &mut Dice| match dice.below(3) { 0 => Place::Worn(*dice.pick(Slot::ALL)), 1 => Place::Stash(dice.below(82) as u8), _ => Place::Bag(dice.below(42) as u8) };
                let (a, b, n) = (place(&mut dice), place(&mut dice), dice.below(30) as u16);
                let was = c.clone();
                let done = match dice.below(10) { 0 => { sort(&mut c.bag); true } 1 => { sort(&mut c.stash); true } 2 if slot_of(look(&c, a).map_or(ItemKind::Key, |s| s.item.get().kind)).is_some() => uses(&mut c, a).is_ok(), _ => shift(&mut c, a, b, n, dice.roll() < 0.8).is_ok() };
                assert!(done || was == c, "a refusal changed something at step {step}");
                assert_eq!(owned(&c), before, "step {step}, {a:?} to {b:?}");
                for (i, s) in c.worn.iter().enumerate() { if let Some(s) = s { assert_eq!(s.count, 1); may_wear(&c, s, Slot::ALL[i]).unwrap() } }
                assert!(!(c.worn[Slot::Weapon as usize].as_ref().is_some_and(two_hands) && c.worn[Slot::Offhand as usize].is_some()) || was.worn == c.worn);
            }
        }
    }
}

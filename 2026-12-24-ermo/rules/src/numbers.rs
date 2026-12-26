//! The arithmetic of the game: levels, what a person can do, and how blows land.

use crate::content::{Bonus, DamageKind, Effect, Quality, SkillId, Slot, Stat, content};
use crate::person::Character;

pub const TOP: u8 = 30;
pub const TOP_TRADE: u8 = 20;
pub const BAG: usize = 40;
pub const STASH: usize = 80;
pub const BAR: usize = 8;
/// Characters of one account: people, hands, and hands awake at once.
pub const PEOPLE: usize = 3;
pub const HANDS: usize = 10;
pub const AWAKE: usize = 3;
/// Charge that a hand loses each second outside a hold.
pub const DRAIN: f32 = 0.1;
/// How many times longer a node takes a hand than a person.
pub const HAND_PACE: f32 = 3.0;
/// Levels below its own down to which a hand finds everything, levels below from which it finds `SCRAPS`, and that share.
pub const EASY: u8 = 4;
pub const BENEATH: u8 = 10;
pub const SCRAPS: f32 = 0.25;
/// Share that an exchange and a stall keep.
pub const FEE: f32 = 0.04;
/// What an exchange adds instead when a hand buys: the handling charge.
pub const HAND_FEE: f32 = 0.25;
/// Seconds in a day of the game. It starts at 06:00.
pub const DAY: f32 = 24.0 * 60.0;
/// Seconds that the silence of 04:10 lasts.
pub const ELEVEN: f32 = 11.0;
/// Seconds that the fallen wait for help.
pub const DOWN: f32 = 20.0;

/// Experience to go from one level to the next.
pub fn need(level: u8) -> u32 { let l = f64::from(level); (60.0 * l.powf(1.9) + 40.0 * l) as u32 }
pub fn trade_need(level: u8) -> u32 { 30 + u32::from(level) * u32::from(level) * 14 }
/// Level of a trade from all its experience.
pub fn trade_level(mut xp: u32) -> u8 { let mut l = 1; while l < TOP_TRADE && xp >= trade_need(l) { xp -= trade_need(l); l += 1 } l }

/// Share of what there is to find that a hand finds with prey of a level.
pub fn hand_finds(level: u8, prey: u8) -> f32 {
    let below = level.saturating_sub(prey).clamp(EASY, BENEATH) - EASY;
    1.0 - (1.0 - SCRAPS) * f32::from(below) / f32::from(BENEATH - EASY)
}

/// How life, damage and rewards of creatures grow from their numbers at level one.
pub fn grown(base: f32, level: u8) -> f32 { base * 1.115f32.powi(i32::from(level.max(1)) - 1) }

/// Share of a blow that armour stops, against someone of a level.
pub fn stopped(armor: f32, level: u8) -> f32 { let a = armor.max(0.0); (a / (a + 40.0 + 12.0 * f32::from(level))).min(0.75) }

/// Everything a person is once gear, skills and attributes are added.
#[derive(Clone, Debug, PartialEq)]
pub struct Sheet { pub stats: [f32; Stat::ALL.len()], pub damage: [f32; 2], pub harm: DamageKind, pub speed: f32, pub reach: f32 }

impl Sheet {
    pub fn get(&self, s: Stat) -> f32 { self.stats[s as usize] }
    pub fn resist(&self, kind: DamageKind) -> f32 {
        let s = match kind { DamageKind::Fire => Stat::ResistFire, DamageKind::Shock => Stat::ResistShock, DamageKind::Toxin => Stat::ResistToxin, DamageKind::Cold => Stat::ResistCold, _ => return 0.0 };
        self.get(s).clamp(-0.5, 0.75)
    }
}

/// How much a quality adds to the numbers of a thing, and to its price.
pub fn worth(q: Quality) -> (f32, f32) { match q { Quality::Scrap => (0.75, 0.4), Quality::Plain => (1.0, 1.0), Quality::Sound => (1.12, 1.8), Quality::Fine => (1.25, 3.2), Quality::Master => (1.4, 6.0), Quality::Named => (1.5, 9.0) } }

pub fn sheet(c: &Character) -> Sheet {
    let class = c.class.get();
    let level = f32::from(c.level);
    let mut s = [0.0f32; Stat::ALL.len()];
    let mut add = |Bonus(stat, amount): &Bonus, times: f32| s[*stat as usize] += amount * times;
    for (i, stat) in [Stat::Might, Stat::Reflex, Stat::Grit, Stat::Wit].into_iter().enumerate() { add(&Bonus(stat, f32::from(c.attributes[i])), 1.0) }
    for (skill, rank) in &c.skills { for b in &skill.get().always { add(b, f32::from(*rank)) } }
    let (mut damage, mut harm, mut speed, mut reach) = ([2.0, 4.0], DamageKind::Blunt, 1.4, 1.2);
    for t in c.worn.iter().flatten() {
        let (item, times) = (t.item.get(), worth(t.quality).0 * if t.wear >= 100 { 0.5 } else { 1.0 });
        for b in &item.bonus { add(b, times) }
        for b in &t.extra { add(b, 1.0) }
        if let Some(w) = &item.weapon { if item.kind == crate::content::ItemKind::Weapon { (damage, harm, speed, reach) = (w.damage.map(|d| d * times), w.harm, w.speed, w.reach) } }
    }
    let at = |s: &[f32], k: Stat| s[k as usize];
    let [might, reflex, grit, wit] = [Stat::Might, Stat::Reflex, Stat::Grit, Stat::Wit].map(|k| at(&s, k));
    let mut more = |k: Stat, v: f32| s[k as usize] += v;
    more(Stat::Life, class.life[0] + class.life[1] * (level - 1.0) + grit * 4.0);
    more(Stat::Charge, class.charge[0] + class.charge[1] * (level - 1.0) + wit * 2.0);
    more(Stat::LifeRegen, 0.6 + grit * 0.03);
    more(Stat::ChargeRegen, 1.6 + wit * 0.05);
    more(Stat::Armor, grit * 1.0);
    more(Stat::Damage, (if reach > 3.0 { reflex } else { might }) * 0.012 + wit * 0.004);
    more(Stat::CritChance, 0.05 + reflex * 0.002);
    more(Stat::CritDamage, 0.6);
    more(Stat::AttackSpeed, reflex * 0.002);
    more(Stat::Carry, 40.0 + might * 1.5);
    more(Stat::Light, 6.0);
    more(Stat::MoveSpeed, 0.0);
    for (k, least) in [(Stat::Life, 1.0), (Stat::Charge, 0.0)] { s[k as usize] = s[k as usize].max(least) }
    Sheet { stats: s, damage, harm, speed, reach }
}

/// Metres a second of someone who carries this much.
pub fn pace(s: &Sheet, weight: f32) -> f32 {
    let load = weight / s.get(Stat::Carry).max(1.0);
    4.6 * (1.0 + s.get(Stat::MoveSpeed)).clamp(0.4, 1.8) * if load > 1.0 { (1.6 - load * 0.6).max(0.35) } else { 1.0 }
}

/// Radius of a person, in metres, for `Map::walk`.
pub const BODY: f32 = 0.35;
/// Factor on the pace over ground that slows feet.
pub const MIRE: f32 = 0.72;

/// Factor on the pace from what clings to somebody.
pub fn hurry(effects: impl Iterator<Item = (Effect, f32)>) -> f32 {
    let or = |power: f32, usual: f32| if power == 0.0 { usual } else { power };
    effects.map(|(e, p)| match e { Effect::Slow => 1.0 - or(p, 0.3), Effect::Chill => 1.0 - or(p, 0.25), Effect::Haste => 1.0 + or(p, 0.25), Effect::Root | Effect::Stun => 0.0, _ => 1.0 }).product::<f32>().clamp(0.0, 1.8)
}

/// Wind-up and recovery of a skill for somebody, in seconds. The free strike keeps the beat of the weapon. `haste` is the power of `Effect::Haste`, or 0.
pub fn beat(s: &Sheet, skill: SkillId, strike: bool, haste: f32) -> (f32, f32) {
    let k = skill.get();
    let quick = (1.0 + s.get(Stat::AttackSpeed) + haste).clamp(0.5, 2.5);
    if !strike { return (k.windup / quick, k.recover / quick) }
    let (whole, share) = (1.0 / (s.speed.max(0.2) * quick), k.windup / (k.windup + k.recover).max(0.05));
    (whole * share, whole * (1.0 - share))
}

/// Attributes and skills that a level brings.
pub const POINTS: u16 = 4;

pub fn slot_of(kind: crate::content::ItemKind) -> Option<Slot> {
    use crate::content::ItemKind as K;
    Some(match kind { K::Weapon => Slot::Weapon, K::Offhand => Slot::Offhand, K::Head => Slot::Head, K::Body => Slot::Body, K::Hands => Slot::Hands, K::Feet => Slot::Feet, K::Pack => Slot::Pack, K::Device => Slot::DeviceA, K::Tool => Slot::Tool, _ => return None })
}

/// Price of one more unit when an exchange holds `stock` and thinks `fair` is enough.
pub fn price(value: u32, stock: f32, fair: u32) -> f32 { value as f32 * ((fair.max(1) as f32 + 4.0) / (stock.max(0.0) + 4.0)).powf(0.6).clamp(0.35, 3.0) }

/// Every item that may drop as gear between two levels. What stands above tier four is only made by people.
pub fn gear(levels: [u8; 2]) -> impl Iterator<Item = crate::content::ItemId> {
    crate::content::ItemId::all().filter(move |i| { let i = &content().items[i.0 as usize]; slot_of(i.kind).is_some() && !i.bound && i.tier < 5 && (levels[0]..=levels[1]).contains(&i.level) })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::content::{ClassId, ItemId, ItemKind, MapId};
    use crate::person::Stack;

    fn someone(level: u8) -> Character { let mut c = Character::new("Ines".into(), ClassId(0), 0, MapId(0), [0.0; 2]); c.level = level; c }

    #[test]
    fn a_hand_finds_less_with_prey_far_below() {
        let of_ten = |below: u8| hand_finds(20, 20 - below);
        assert!((0..=EASY).all(|b| of_ten(b) == 1.0) && (BENEATH..20).all(|b| of_ten(b) == SCRAPS));
        assert_eq!((5..10).map(of_ten).collect::<Vec<_>>(), [0.875, 0.75, 0.625, 0.5, 0.375]);
        assert_eq!((hand_finds(3, 30), hand_finds(1, 1)), (1.0, 1.0));
    }

    #[test]
    fn trades_climb_by_their_own_steps() {
        let mut all = 0;
        for l in 1..TOP_TRADE { assert_eq!((trade_level(all), trade_level(all + trade_need(l) - 1)), (l, l)); all += trade_need(l) }
        assert_eq!((trade_level(all), trade_level(u32::MAX)), (TOP_TRADE, TOP_TRADE));
        assert!((1..TOP).all(|l| grown(10.0, l + 1) > grown(10.0, l)) && grown(10.0, 0) == 10.0);
    }

    #[test]
    fn armour_never_stops_everything() {
        for level in 1..=TOP {
            assert_eq!((stopped(-5.0, level), stopped(0.0, level)), (0.0, 0.0));
            assert!((1..500).all(|a| { let (less, more) = (stopped(a as f32 - 1.0, level), stopped(a as f32, level)); less <= more && more <= 0.75 }));
        }
        assert!(stopped(100.0, 30) < stopped(100.0, 5));
    }

    #[test]
    fn better_things_are_worth_more_and_give_more() {
        let all: Vec<_> = Quality::ALL.iter().map(|q| worth(*q)).collect();
        assert!(all.windows(2).all(|w| w[0].0 < w[1].0 && w[0].1 < w[1].1) && worth(Quality::Plain) == (1.0, 1.0));
    }

    #[test]
    fn what_is_worn_counts() {
        for i in ItemId::all().filter(|i| slot_of(i.get().kind).is_some()) {
            let mut c = someone(20);
            c.worn.fill(None);
            let bare = sheet(&c);
            let mut with = |quality, wear| { c.worn[slot_of(i.get().kind).unwrap() as usize] = Some(Stack { quality, wear, ..Stack::new(i, 1) }); sheet(&c) };
            let (plain, fine, worn) = (with(Quality::Plain, 0), with(Quality::Fine, 0), with(Quality::Plain, 100));
            assert!(plain != bare, "{} does nothing", i.get().id);
            assert_eq!(with(Quality::Plain, 99), plain);
            if i.get().kind == ItemKind::Weapon { assert!(fine.damage[1] > plain.damage[1] && worn.damage[1] < plain.damage[1] && plain.reach == i.get().weapon.as_ref().unwrap().reach, "{}", i.get().id) }
        }
    }

    #[test]
    fn a_load_slows_and_never_stops() {
        let s = sheet(&someone(10));
        let carry = s.get(Stat::Carry);
        assert_eq!(pace(&s, 0.0), pace(&s, carry));
        assert!(pace(&s, carry * 1.5) < pace(&s, carry) && pace(&s, carry * 50.0) > 1.0);
        assert_eq!((hurry([].into_iter()), hurry([(Effect::Haste, 0.5), (Effect::Root, 0.0)].into_iter())), (1.0, 0.0));
        assert!(hurry([(Effect::Slow, 0.0), (Effect::Chill, 0.0)].into_iter()) < 0.7 && hurry([(Effect::Haste, 9.0)].into_iter()) <= 1.8);
    }

    #[test]
    fn a_strike_keeps_the_beat_of_the_weapon() {
        for class in ClassId::all() {
            let c = Character::new("Ines".into(), class, 0, MapId(0), [0.0; 2]);
            let s = sheet(&c);
            let (a, b) = beat(&s, class.get().strike, true, 0.0);
            assert!((1.0 / (a + b) - s.speed * (1.0 + s.get(Stat::AttackSpeed))).abs() < 0.01, "{}", class.get().id);
            assert!(beat(&s, class.get().strike, true, 0.5).0 < a);
        }
    }

    #[test]
    fn prices_follow_the_stock_within_limits() {
        for fair in [1, 20, 200] {
            assert!((0..900).all(|s| price(100, s as f32, fair) >= price(100, s as f32 + 1.0, fair)));
            assert!((price(100, fair as f32, fair) - 100.0).abs() < 0.01 && price(100, 0.0, fair) <= 300.0 && price(100, 1e9, fair) >= 35.0);
        }
    }

    #[test]
    fn found_gear_leaves_the_best_to_makers() {
        let all: Vec<ItemId> = gear([1, TOP]).collect();
        assert!(all.iter().all(|i| i.get().tier < 5 && !i.get().bound && slot_of(i.get().kind).is_some()));
        assert!(gear([1, 1]).count() > 5 && ItemId::all().any(|i| i.get().tier == 5 && slot_of(i.get().kind).is_some()));
    }
}

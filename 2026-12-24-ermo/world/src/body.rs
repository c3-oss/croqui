//! Bodies of people and creatures: their numbers, what clings to them and what they are doing.

use crate::Key;
use crate::mind::Mind;
use rules::content::{Act, ClassId, DamageKind, Effect, Family, Monster, MonsterId, SkillId, Stat};
use rules::numbers::{self, Sheet};
use rules::wire::{Cling, Doing, Eid};
use rules::{STEP, TICKS};

pub const EFFECTS: usize = Effect::ALL.len();
const HARMS: usize = DamageKind::ALL.len();

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Side { People, Wild }
impl Side { pub fn other(self) -> Side { match self { Side::People => Side::Wild, Side::Wild => Side::People } } }

/// What decides a fight, whoever has it.
#[derive(Clone, Debug)]
pub struct Nums {
    pub armor: f32,
    pub resist: [f32; HARMS],
    /// Damage of the weapon, or 1 to 1 for creatures, whose skills say plain damage.
    pub damage: [f32; 2],
    pub harm: DamageKind,
    /// Factor on what one deals.
    pub might: f32,
    /// Added to that factor for one kind.
    pub kinds: [f32; HARMS],
    pub crit: f32,
    pub crit_damage: f32,
    /// Metres a second, when calm and when in a hurry.
    pub pace: [f32; 2],
    pub life_regen: f32,
    pub charge_regen: f32,
    pub on_hit: f32,
    /// Share taken off every rest.
    pub cooldown: f32,
    pub healing: f32,
    /// Blows a second and reach of the weapon.
    pub speed: f32,
    pub reach: f32,
    pub light: f32,
}

impl Nums {
    pub fn person(s: &Sheet, weight: f32) -> Nums {
        let mut kinds = [0.0; HARMS];
        for (k, stat) in [(DamageKind::Fire, Stat::FireDamage), (DamageKind::Shock, Stat::ShockDamage), (DamageKind::Toxin, Stat::ToxinDamage), (DamageKind::Cold, Stat::ColdDamage)] { kinds[k as usize] = s.get(stat) }
        let mut resist = [0.0; HARMS];
        for k in DamageKind::ALL { resist[*k as usize] = s.resist(*k) }
        let pace = numbers::pace(s, weight);
        Nums {
            armor: s.get(Stat::Armor), resist, damage: s.damage, harm: s.harm, might: 1.0 + s.get(Stat::Damage), kinds, crit: s.get(Stat::CritChance).clamp(0.0, 0.75), crit_damage: s.get(Stat::CritDamage),
            pace: [pace; 2], life_regen: s.get(Stat::LifeRegen), charge_regen: s.get(Stat::ChargeRegen), on_hit: s.get(Stat::LifeOnHit), cooldown: s.get(Stat::Cooldown).clamp(0.0, 0.5), healing: 1.0 + s.get(Stat::Healing),
            speed: s.speed, reach: s.reach, light: s.get(Stat::Light),
        }
    }
    pub fn creature(m: &Monster, level: u8) -> Nums {
        let mut resist = [0.0; HARMS];
        for (k, r) in &m.resists { resist[*k as usize] = r.clamp(-1.0, 0.95) }
        Nums {
            armor: m.armor, resist, damage: [1.0, 1.0], harm: DamageKind::Blunt, might: numbers::grown(1.0, level), kinds: [0.0; HARMS], crit: 0.0, crit_damage: 0.0,
            pace: m.speed, life_regen: 0.0, charge_regen: 0.0, on_hit: 0.0, cooldown: 0.0, healing: 1.0, speed: 1.0, reach: 1.0, light: 0.0,
        }
    }
}

/// One thing that clings, from one source.
#[derive(Clone, Copy, Debug)]
pub struct Stuck { pub effect: Effect, pub power: f32, pub left: f32, pub by: Eid, pub key: Option<Key> }

/// Everything that clings, with the sums that others ask for.
#[derive(Clone, Debug)]
pub struct Clings {
    all: Vec<Stuck>,
    power: [f32; EFFECTS],
    pub bits: u32,
    /// How often stun and root came lately, and seconds until that is forgotten.
    nerve: [(u8, f32); 2],
}

fn wounds(e: Effect) -> bool { matches!(e, Effect::Burn | Effect::Poison | Effect::Bleed) }
/// Power when the content says none.
fn usual(e: Effect) -> f32 {
    match e {
        Effect::Chill | Effect::Weak | Effect::Haste | Effect::Fury => 0.25,
        Effect::Slow | Effect::Guard => 0.3,
        Effect::Shocked | Effect::Exposed | Effect::Marked | Effect::Shield => 0.2,
        Effect::Burn | Effect::Poison | Effect::Bleed => 1.0,
        Effect::Regen => 0.01,
        Effect::Fed => 1.0,
        Effect::Warm => 0.25,
        _ => 1.0,
    }
}

impl Default for Clings { fn default() -> Clings { Clings { all: vec![], power: [0.0; EFFECTS], bits: 0, nerve: [(0, 0.0); 2] } } }

impl Clings {
    pub fn has(&self, e: Effect) -> bool { self.bits & 1 << e as u32 != 0 }
    pub fn power(&self, e: Effect) -> f32 { self.power[e as usize] }
    pub fn source(&self, e: Effect) -> Option<Eid> { self.all.iter().filter(|s| s.effect == e).max_by(|a, b| a.left.total_cmp(&b.left)).map(|s| s.by) }

    /// One entry for each effect: wounds add up, of the rest the strongest counts.
    pub fn list(&self) -> Vec<Cling> {
        Effect::ALL.iter().filter(|e| self.has(**e)).map(|&effect| {
            let strongest = self.all.iter().filter(|s| s.effect == effect).max_by(|a, b| a.power.total_cmp(&b.power).then(a.left.total_cmp(&b.left)));
            let left = if wounds(effect) { self.all.iter().filter(|s| s.effect == effect).map(|s| s.left).fold(0.0, f32::max) } else { strongest.map_or(0.0, |s| s.left) };
            Cling { effect, power: self.power(effect), left }
        }).collect()
    }

    fn count(&mut self) {
        (self.power, self.bits) = ([0.0; EFFECTS], 0);
        for s in &self.all {
            let p = &mut self.power[s.effect as usize];
            *p = if wounds(s.effect) { *p + s.power } else { p.max(s.power) };
            self.bits |= 1 << s.effect as u32;
        }
    }

    /// Seconds that a stun or a root really lasts: half as long each time within ten seconds, and the fourth not at all.
    fn hold(&mut self, e: Effect, seconds: f32) -> f32 {
        let n = &mut self.nerve[usize::from(e == Effect::Root)];
        let share = [1.0, 0.5, 0.25].get(n.0 as usize).copied().unwrap_or(0.0);
        if share > 0.0 { *n = (n.0 + 1, 10.0) }
        seconds * share
    }

    /// Returns whether it took hold.
    pub fn add(&mut self, mut s: Stuck, boss: bool) -> bool {
        if s.power == 0.0 { s.power = usual(s.effect) }
        if matches!(s.effect, Effect::Stun | Effect::Root) {
            s.left = self.hold(s.effect, s.left);
        }
        if boss && matches!(s.effect, Effect::Stun | Effect::Root | Effect::Silence) { s.left *= 0.25 }
        if matches!(s.effect, Effect::Slow | Effect::Chill | Effect::Weak) { s.power = s.power.min(0.8) }
        if s.left <= 0.0 { return false }
        if wounds(s.effect) {
            // One wound of a kind from each source, and five at most.
            if let Some(old) = self.all.iter_mut().find(|o| o.effect == s.effect && o.by == s.by) { (old.power, old.left) = (old.power.max(s.power), old.left.max(s.left)) }
            else {
                if self.all.iter().filter(|o| o.effect == s.effect).count() >= 5 { let i = (0..self.all.len()).filter(|&i| self.all[i].effect == s.effect).min_by(|&a, &b| self.all[a].power.total_cmp(&self.all[b].power)); if let Some(i) = i { if self.all[i].power >= s.power { return false } self.all.swap_remove(i); } }
                self.all.push(s);
            }
        } else if matches!(s.effect, Effect::Taunted | Effect::Marked) {
            self.all.retain(|o| o.effect != s.effect);
            self.all.push(s);
        } else {
            if self.all.iter().any(|o| o.effect == s.effect && o.power >= s.power && o.left >= s.left) { return true }
            self.all.retain(|o| !(o.effect == s.effect && o.power <= s.power && o.left <= s.left));
            self.all.push(s);
        }
        self.count();
        true
    }

    pub fn end(&mut self, e: Effect) { if self.has(e) { self.all.retain(|s| s.effect != e); self.count() } }
    pub fn clear(&mut self, keep: impl Fn(Effect) -> bool) { self.all.retain(|s| keep(s.effect)); self.count() }

    /// Takes a blow on the shield. Returns what goes through.
    pub fn absorb(&mut self, amount: f32) -> f32 {
        if !self.has(Effect::Shield) { return amount }
        let mut left = amount;
        for s in self.all.iter_mut().filter(|s| s.effect == Effect::Shield) { let take = s.power.min(left); s.power -= take; left -= take }
        self.all.retain(|s| s.effect != Effect::Shield || s.power > 0.5);
        self.count();
        left
    }

    /// Lets time pass.
    pub fn pass(&mut self) {
        for n in &mut self.nerve { if n.1 > 0.0 { n.1 -= STEP; if n.1 <= 0.0 { *n = (0, 0.0) } } }
        if self.all.is_empty() { return }
        for s in &mut self.all { s.left -= STEP }
        if self.all.iter().any(|s| s.left <= 0.0) { self.all.retain(|s| s.left > 0.0); self.count() }
    }
    pub fn wounds(&self) -> impl Iterator<Item = &Stuck> { self.all.iter().filter(|s| wounds(s.effect)) }

    pub fn hurry(&self) -> f32 {
        if self.bits & (1 << Effect::Slow as u32 | 1 << Effect::Chill as u32 | 1 << Effect::Haste as u32 | 1 << Effect::Root as u32 | 1 << Effect::Stun as u32) == 0 { return 1.0 }
        numbers::hurry(Effect::ALL.iter().filter(|e| self.has(**e)).map(|e| (*e, self.power(*e))))
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Stage { Windup, Slide, Hold, Recover }

/// A skill in progress.
#[derive(Clone, Debug)]
pub struct Deed {
    pub skill: SkillId,
    pub rank: u8,
    pub acts: &'static [Act],
    /// The act that comes next.
    pub next: usize,
    pub aim: [f32; 2],
    pub target: Option<Eid>,
    pub stage: Stage,
    /// Seconds left of the stage.
    pub left: f32,
    pub recover: f32,
}

/// A movement that one does not walk: a dash, or a push.
#[derive(Clone, Debug)]
pub struct Slide { pub dx: f32, pub dy: f32, pub speed: f32, pub left: f32, pub dash: bool, pub hit: Vec<Eid>, pub act: Option<&'static Act> }

/// A beam that is on.
#[derive(Clone, Debug)]
pub struct Ray { pub act: &'static Act, pub angle: f32, pub turn: f32, pub left: f32, pub beat: f32 }

/// What others are told about a person.
#[derive(Clone, Debug)]
pub struct Card { pub name: String, pub class: ClassId, pub body: u8, pub agent: bool, /** Whose hand it is. */ pub of: Option<String> }

pub struct Body {
    pub id: Eid,
    pub x: f32,
    pub y: f32,
    pub face: u8,
    /// Radius that blows meet, and radius that walls meet.
    pub r: f32,
    pub foot: f32,
    pub flies: bool,
    pub family: Family,
    pub level: u8,
    pub side: Side,
    pub boss: bool,
    pub life: f32,
    pub top: f32,
    pub charge: f32,
    pub full: f32,
    pub nums: Nums,
    pub clings: Clings,
    pub deed: Option<Deed>,
    pub slide: Option<Slide>,
    pub ray: Option<Ray>,
    /// Step from which each skill can be used again.
    pub rests: Vec<(SkillId, u32)>,
    pub doing: Doing,
    /// Seconds until a body on the ground goes away, or a person wakes at home.
    pub ends: f32,
    /// Steps since the last blow, given or taken.
    pub calm: u32,
    /// Whom one hurt last, or who hurt one: what helpers go for.
    pub prey: Option<Eid>,
    /// Step at which a person last walked.
    pub stepped: u32,
    pub key: Option<Key>,
    /// A hand: away from a hold its charge only falls.
    pub robot: bool,
    /// A hand with neither a cell nor the means to buy one: a hold charges it for nothing.
    pub broke: bool,
    /// Who brought it down, and whether that is a name of its own.
    pub bane: Option<(String, bool)>,
    pub card: Option<Box<Card>>,
    pub mind: Option<Box<Mind>>,
    /// As it was last told: x, y, face, doing, life, effects. And the frame when that changed.
    pub shown: (f32, f32, u8, Doing, u8, u32),
    pub changed: u32,
    pub remade: u32,
    /// Step until which nothing chooses or hurts somebody who has just arrived and has not moved yet.
    pub spared: u32,
    pub gone: bool,
}

impl Body {
    pub fn alive(&self) -> bool { !self.gone && !matches!(self.doing, Doing::Dead | Doing::Down) }
    pub fn person(&self) -> bool { self.key.is_some() }
    pub fn kind(&self) -> Option<MonsterId> { self.mind.as_ref().map(|m| m.kind) }
    /// Whether it cannot choose to move: `Now.stuck` for people.
    pub fn stuck(&self) -> bool {
        !self.alive() || self.slide.is_some() || self.ray.is_some() || self.clings.bits & (1 << Effect::Stun as u32 | 1 << Effect::Root as u32) != 0
            || self.deed.as_ref().is_some_and(|d| d.stage != Stage::Recover || !self.person())
    }
    pub fn share(&self) -> f32 { (self.life / self.top.max(1.0)).clamp(0.0, 1.0) }
    pub fn far(&self, x: f32, y: f32) -> f32 { (self.x - x).hypot(self.y - y) }
    /// Seconds until a skill can be used again.
    pub fn rest(&self, skill: SkillId, now: u32) -> f32 { self.rests.iter().find(|r| r.0 == skill).map_or(0.0, |r| r.1.saturating_sub(now) as f32 / TICKS as f32) }
    pub fn tire(&mut self, skill: SkillId, seconds: f32, now: u32) {
        self.rests.retain(|r| r.0 != skill && r.1 > now);
        let steps = (seconds * TICKS as f32).round() as u32;
        if steps > 0 { self.rests.push((skill, now + steps)) }
    }
    /// How much faster it acts: haste less chill.
    pub fn quick(&self) -> f32 { self.clings.power(Effect::Haste) - self.clings.power(Effect::Chill) }
    /// Metres a step.
    pub fn stride(&self, run: bool) -> f32 { self.nums.pace[usize::from(run)] * self.clings.hurry() * STEP * if self.spent() { 0.5 } else { 1.0 } }
    /// A hand without charge: it walks at half speed and has only its strike.
    pub fn spent(&self) -> bool { self.robot && self.charge <= 0.0 }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn stuck(effect: Effect, power: f32, left: f32, by: Eid) -> Stuck { Stuck { effect, power, left, by, key: None } }

    #[test]
    fn stun_wears_off_with_use() {
        let mut c = Clings::default();
        let mut whole = 0.0;
        for _ in 0..10 { if c.add(stuck(Effect::Stun, 0.0, 2.0, 1), false) { whole += c.list()[0].left; c.end(Effect::Stun) } }
        assert!((whole - 3.5).abs() < 0.01, "{whole}");
        for _ in 0..11 * TICKS { c.pass() }
        assert!(c.add(stuck(Effect::Stun, 0.0, 2.0, 1), false));
        assert_eq!(c.list()[0].left, 2.0);
    }

    #[test]
    fn a_short_strong_haste_leaves_the_long_weak_one() {
        let mut c = Clings::default();
        c.add(stuck(Effect::Haste, 0.05, 600.0, 1), false);
        c.add(stuck(Effect::Haste, 0.25, 1.0, 1), false);
        assert_eq!(c.power(Effect::Haste), 0.25);
        for _ in 0..TICKS + 1 { c.pass() }
        assert_eq!(c.power(Effect::Haste), 0.05);
    }

    #[test]
    fn wounds_add_up_to_five_sources() {
        let mut c = Clings::default();
        for by in 0..9 { c.add(stuck(Effect::Poison, 2.0, 4.0, by), false); c.add(stuck(Effect::Poison, 1.0, 6.0, by), false); }
        assert_eq!(c.power(Effect::Poison), 10.0);
        assert_eq!(c.list().len(), 1);
    }

    #[test]
    fn a_shield_takes_blows_first() {
        let mut c = Clings::default();
        c.add(stuck(Effect::Shield, 30.0, 9.0, 1), false);
        assert_eq!(c.absorb(20.0), 0.0);
        assert_eq!(c.absorb(20.0), 10.0);
        assert!(!c.has(Effect::Shield));
    }
}

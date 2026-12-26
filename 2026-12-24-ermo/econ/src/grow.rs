//! Levels, attributes, skills and the bar.

use crate::{Res, no, pay, settle};
use rules::Character;
use rules::content::{SkillId, Stat};
use rules::numbers::{self, BAR, POINTS, TOP};

/// Adds experience. Returns the new level when there is one, with life and charge full again.
pub fn xp(c: &mut Character, amount: u32) -> Option<u8> {
    let before = c.level;
    if c.level >= TOP { c.xp = 0; return None }
    c.xp = c.xp.saturating_add(amount);
    while c.level < TOP && c.xp >= numbers::need(c.level) {
        c.xp -= numbers::need(c.level);
        c.level += 1;
        c.points += POINTS;
        c.skill_points += 1;
    }
    if c.level == TOP { c.xp = 0 }
    if c.level == before { return None }
    heal(c);
    Some(c.level)
}

pub fn heal(c: &mut Character) { let s = numbers::sheet(c); (c.life, c.charge) = (s.get(Stat::Life), s.get(Stat::Charge)) }

/// Someone wakes at home: a tenth of the level is lost, never the level. Returns how much. `bag::spill` tells what stayed behind.
pub fn fall(c: &mut Character) -> u32 {
    let lost = if c.level >= TOP { 0 } else { (numbers::need(c.level) / 10).min(c.xp) };
    c.xp -= lost;
    c.deaths += 1;
    lost
}

/// Spends a point on might, reflex, grit or wit, from 0 to 3.
pub fn raise(c: &mut Character, attribute: u8) -> Res {
    let Some(a) = c.attributes.get_mut(attribute as usize) else { return no("There is no such thing in you.") };
    if c.points == 0 { return no("You have nothing to spend. Live a little longer.") }
    *a += 1;
    c.points -= 1;
    Ok(())
}

/// Whether a skill is used, and not only had.
pub fn active(skill: SkillId) -> bool { !skill.get().acts.is_empty() }

/// Whether the next rank of a skill can be learned now.
pub fn may_learn(c: &Character, skill: SkillId) -> Res {
    let s = skill.get();
    if skill == c.class.get().strike { return no("You have known that since you could stand.") }
    if s.class != Some(c.class) { return no(format!("Nobody can teach that to {}.", crate::an(&c.class.get().name))) }
    if c.rank(skill) >= s.ranks { return no("There is nothing more to learn there.") }
    if c.level < s.level { return no(format!("Not yet. Level {}.", s.level)) }
    if let Some(n) = s.needs && c.rank(n) == 0 { return no(format!("Learn {} first.", n.get().name)) }
    if c.skill_points == 0 { return no("You have no skill points left.") }
    Ok(())
}

/// Learns a rank. A new skill takes a free place on the bar.
pub fn learn(c: &mut Character, skill: SkillId) -> Res {
    may_learn(c, skill)?;
    c.skill_points -= 1;
    match c.skills.iter_mut().find(|s| s.0 == skill) {
        Some(s) => s.1 += 1,
        None => {
            c.skills.push((skill, 1));
            if active(skill) && !c.bar.contains(&Some(skill)) && let Some(p) = c.bar.iter_mut().find(|b| b.is_none()) { *p = Some(skill) }
        }
    }
    settle(c);
    Ok(())
}

/// Cells it costs to start over. Free up to level 5.
pub fn respec_cost(c: &Character) -> u32 { if c.level <= 5 { 0 } else { u32::from(c.level) * u32::from(c.level) } }

/// Gives every spent point back.
pub fn respec(c: &mut Character) -> Res<u32> {
    let base = c.class.get().attributes;
    let spent: u16 = c.attributes.iter().zip(base).map(|(a, b)| a.saturating_sub(b)).sum();
    let ranks: u16 = c.skills.iter().map(|s| u16::from(s.1)).sum();
    if spent == 0 && ranks == 0 { return no("There is nothing to undo.") }
    let cost = respec_cost(c);
    pay(c, cost)?;
    c.points += spent;
    c.skill_points += ranks;
    c.attributes = base;
    c.skills.clear();
    let strike = c.class.get().strike;
    for b in &mut c.bar { if *b != Some(strike) { *b = None } }
    settle(c);
    Ok(cost)
}

/// Puts a skill on the bar or clears a place. A skill that is already there changes places.
pub fn bar(c: &mut Character, at: u8, skill: Option<SkillId>) -> Res {
    let at = at as usize;
    if at >= BAR { return no("There is no such place.") }
    if let Some(s) = skill {
        if s != c.class.get().strike && c.rank(s) == 0 { return no("You do not know how.") }
        if !active(s) { return no("That one is always with you.") }
        if let Some(was) = c.bar.iter().position(|b| *b == Some(s)) { c.bar[was] = c.bar[at] }
    }
    c.bar[at] = skill;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::trial::*;
    use rules::content::ClassId;

    #[test]
    fn levels_bring_points_up_to_the_top() {
        let mut c = person("Ines");
        assert_eq!(xp(&mut c, numbers::need(1) - 1), None);
        c.life = 1.0;
        assert_eq!(xp(&mut c, 1), Some(2));
        assert_eq!((c.points, c.skill_points, c.xp), (POINTS, 2, 0));
        assert!(c.life > 1.0);
        assert_eq!(xp(&mut c, u32::MAX), Some(TOP));
        assert_eq!((c.points, c.skill_points, c.xp), (POINTS * 29, 30, 0));
        assert_eq!((xp(&mut c, 50), fall(&mut c)), (None, 0));
    }

    #[test]
    fn a_fall_costs_a_tenth_and_no_level() {
        let mut c = person("Teo");
        c.level = 5;
        c.xp = numbers::need(5) - 1;
        assert_eq!(fall(&mut c), numbers::need(5) / 10);
        c.xp = 3;
        assert_eq!((fall(&mut c), c.xp, c.level, c.deaths), (3, 0, 5, 2));
    }

    #[test]
    fn every_skill_of_a_class_can_be_learned_in_order_and_undone() {
        for class in ClassId::all() {
            let mut c = of_class("Bram", class);
            let fresh = c.clone();
            let mine: Vec<SkillId> = SkillId::all().filter(|s| s.get().class == Some(class) && *s != class.get().strike).collect();
            if mine.is_empty() { continue }
            assert!(mine.iter().filter(|s| s.get().level > 1).all(|s| learn(&mut c, *s).is_err()));
            if let Some(other) = SkillId::all().find(|s| s.get().class.is_some_and(|k| k != class)) { assert!(learn(&mut c, other).is_err()) }
            c.level = TOP;
            c.skill_points = 500;
            c.points = 10;
            for _ in 0..mine.len() { for s in &mine { let _ = learn(&mut c, *s); } }
            for s in &mine { assert_eq!(c.rank(*s), s.get().ranks, "{} cannot be learned", s.get().id) }
            for _ in 0..10 { raise(&mut c, 2).unwrap() }
            assert!(raise(&mut c, 2).is_err() && raise(&mut c, 9).is_err());
            assert!(respec(&mut c).is_err());
            c.cells = 5000;
            respec(&mut c).unwrap();
            assert_eq!((c.points, c.skill_points, c.attributes, c.skills.len()), (10, 500, fresh.attributes, 0));
            assert!(respec(&mut c).is_err() && c.bar.iter().flatten().all(|s| *s == class.get().strike));
        }
    }

    #[test]
    fn the_bar_holds_each_skill_once() {
        let class = ClassId(0);
        let mut c = of_class("Sun-hee", class);
        (c.level, c.skill_points) = (TOP, 40);
        for s in SkillId::all().filter(|s| s.get().class == Some(class)) { let _ = learn(&mut c, s); }
        let known: Vec<SkillId> = c.bar.iter().flatten().copied().collect();
        assert!(known.iter().all(|s| active(*s)));
        if let [a, b, ..] = known[..] {
            let (at, bt) = (c.bar.iter().position(|s| *s == Some(a)).unwrap(), c.bar.iter().position(|s| *s == Some(b)).unwrap());
            bar(&mut c, at as u8, Some(b)).unwrap();
            assert_eq!((c.bar[at], c.bar[bt]), (Some(b), Some(a)));
            bar(&mut c, at as u8, None).unwrap();
            assert!(!c.bar.contains(&Some(b)) && bar(&mut c, 8, None).is_err());
        }
        if let Some(s) = SkillId::all().find(|s| s.get().class.is_some_and(|k| k != class)) { assert!(bar(&mut c, 0, Some(s)).is_err()) }
    }
}

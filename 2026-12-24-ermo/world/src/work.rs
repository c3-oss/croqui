//! What takes time with the hands, and what the end of a fight leaves behind.

use crate::people::TOUCH;
use crate::zone::{Event, What};
use crate::{Key, World, voices};
use econ::{bag, grow, make, tale};
use rules::content::{Effect, NodeId, RecipeId};
use rules::numbers::grown;
use rules::wire::{Doing, Down, Eid, News, Tone};
use rules::{STEP, dist};

/// Metres within which a crew shares.
pub const SHARE: f32 = 30.0;
/// Seconds that loot is only for its owner, and that it lies there.
const MINE: f32 = 40.0;
const LIES: f32 = 150.0;

#[derive(Clone, Debug)]
pub enum Work {
    Craft { recipe: RecipeId, count: u16, left: f32 },
    Gather { who: Eid, node: NodeId, left: f32 },
    Raise { who: Eid, left: f32 },
}

impl World {
    pub fn begin_work(&mut self, key: Key, work: Work) {
        self.halt(key, None);
        let Some(p) = self.people.get_mut(&key) else { return };
        p.work = Some(work);
        if let Some(b) = self.body(key) { if b.deed.is_none() { b.doing = Doing::Work } }
    }

    /// Ends the work in hand.
    pub fn halt(&mut self, key: Key, why: Option<&str>) {
        let Some(p) = self.people.get_mut(&key) else { return };
        let Some(w) = p.work.take() else { return };
        if let Some(b) = self.body(key) { if b.doing == Doing::Work { b.doing = Doing::Stand } }
        if let Work::Craft { recipe, .. } = w { self.out.push((key, Down::Working { recipe, left: 0, seconds: 0.0 })) }
        if let Some(why) = why { self.note(key, why, Tone::Bad) }
    }

    /// Whether a station of a kind is at hand.
    fn station_near(&self, key: Key, station: rules::content::StationId) -> bool {
        self.whose(key).is_some_and(|(_, z, a)| { let b = &z.bodies[a]; z.things.iter().any(|t| matches!(t.what, What::Station { station: s } if s == station) && t.far(b.x, b.y) <= TOUCH + 0.5) })
    }

    pub fn craft(&mut self, key: Key, recipe: RecipeId, count: u16) -> Result<(), String> {
        let r = self.may_craft(key, recipe);
        if let Err(why) = &r { self.note(key, why.clone(), Tone::Bad); return r }
        let count = count.clamp(1, 999).min(make::most(&self.people[&key].c, recipe));
        let seconds = make::seconds(&self.people[&key].c, recipe);
        self.begin_work(key, Work::Craft { recipe, count, left: seconds });
        self.out.push((key, Down::Working { recipe, left: count, seconds }));
        Ok(())
    }
    fn may_craft(&self, key: Key, recipe: RecipeId) -> Result<(), String> {
        let station = recipe.get().station;
        if !self.upright(key) { return Err("You are in no state for that.".into()) }
        if !self.station_near(key, station) { return Err(format!("There is no {} here.", station.get().name.to_lowercase())) }
        make::may_craft(&self.people[&key].c, recipe, station)
    }

    /// One step of the work in hand.
    pub fn labour(&mut self, key: Key) {
        let Some(p) = self.people.get_mut(&key) else { return };
        let Some(w) = &mut p.work else { return };
        let (Work::Craft { left, .. } | Work::Gather { left, .. } | Work::Raise { left, .. }) = w;
        *left -= STEP;
        let (done, w) = (*left <= 0.0, w.clone());
        let Some((_, z, a)) = self.whose(key) else { return };
        let b = &z.bodies[a];
        if !b.alive() || b.slide.is_some() || b.clings.has(Effect::Stun) { return self.halt(key, None) }
        if b.doing == Doing::Stand { let b = self.body(key).unwrap(); b.doing = Doing::Work } else if b.doing != Doing::Work { return self.halt(key, None) }
        if !done { return }
        match w {
            Work::Raise { who, .. } => {
                self.halt(key, None);
                let Some((_, z, a)) = self.whose(key) else { return };
                let (x, y) = (z.bodies[a].x, z.bodies[a].y);
                let zone = self.people[&key].zone;
                let z = &mut self.zones[zone];
                if let Some(t) = z.find(who) { if z.bodies[t].far(x, y) <= TOUCH + 0.5 { z.raise(t, 0.35, Some(key)); } }
            }
            Work::Gather { who, node, .. } => self.reap(key, who, node),
            Work::Craft { recipe, count, .. } => {
                if let Err(why) = self.may_craft(key, recipe) { return self.halt(key, Some(&why)) }
                let Some(made) = ({ let mut dice = self.dice.clone(); let m = self.alter(key, |c| make::craft(c, recipe, recipe.get().station, &mut dice)); self.dice = dice; m }) else { return };
                let made = match made { Ok(m) => m, Err(why) => return self.halt(key, Some(&why)) };
                if let Some(p) = self.people.get_mut(&key) { p.note_down(|l| *l.made.entry(made.thing.item).or_default() += u32::from(made.thing.count)) }
                self.wear(key, make::Strain::Work);
                self.out.push((key, Down::Worked { recipe, made: made.thing.clone(), xp: made.xp }));
                self.taught(key, recipe.get().trade, made.xp);
                self.happen(key, tale::Event::Make(made.thing.item, made.thing.count));
                self.check(key);
                let seconds = make::seconds(&self.people[&key].c, recipe);
                if count > 1 && self.may_craft(key, recipe).is_ok() {
                    if let Some(p) = self.people.get_mut(&key) { p.work = Some(Work::Craft { recipe, count: count - 1, left: seconds }) }
                    self.out.push((key, Down::Working { recipe, left: count - 1, seconds }));
                } else { self.halt(key, None) }
            }
        }
    }

    fn reap(&mut self, key: Key, who: Eid, node: NodeId) {
        let tick = self.tick;
        let zone = self.people[&key].zone;
        let back = tick + self.seconds(node.get().respawn);
        let Some(t) = self.zones[zone].thing_mut(who) else { return self.halt(key, None) };
        let What::Node { left, back: when, .. } = &mut t.what else { return self.halt(key, None) };
        if *left == 0 { return self.halt(key, Some("Somebody else took the last of it.")) }
        *left -= 1;
        let more = *left;
        if more == 0 { *when = back }
        t.remade = tick;
        let mut dice = self.dice.clone();
        let got = self.alter(key, |c| make::gather(c, node, &mut dice));
        self.dice = dice;
        let Some(Ok(got)) = got else { return self.halt(key, None) };
        self.wear(key, make::Strain::Work);
        let eid = self.people[&key].eid;
        if got.haul.cells > 0 { self.alter(key, |c| econ::earn(c, got.haul.cells)); self.news(key, News::Took { who: eid, item: None, count: 0, cells: got.haul.cells }) }
        for s in got.haul.things {
            let (item, whole) = (s.item, s.count);
            let rest = self.alter(key, |c| bag::give(c, s)).flatten();
            let n = whole - rest.as_ref().map_or(0, |r| r.count);
            if n > 0 { if let Some(p) = self.people.get_mut(&key) { p.note_down(|l| *l.gained.entry(item).or_default() += u32::from(n)) } }
            if n > 0 { self.news(key, News::Took { who: eid, item: Some(item), count: n, cells: 0 }) }
            if let Some(r) = rest { self.lay(key, r, Some(key), LIES) }
        }
        self.taught(key, node.get().trade, got.xp);
        self.happen(key, tale::Event::Gather(node));
        self.check(key);
        let whole = make::gather_seconds(&self.people[&key].c, node);
        match self.people.get_mut(&key) { Some(p) if more > 0 && p.work.is_some() => p.work = Some(Work::Gather { who, node, left: whole }), _ => self.halt(key, None) }
    }

    fn wear(&mut self, key: Key, how: make::Strain) {
        let Some(p) = self.people.get_mut(&key) else { return };
        // The gear of a hand wears at half the rate.
        if p.robot && self.dice.roll() < 0.5 { return }
        let Some(slot) = make::strain(&mut p.c, how, &mut self.dice) else { return };
        let name = p.c.worn[slot as usize].as_ref().map(|s| s.name()).unwrap_or_default();
        self.sync_and_push(key);
        self.note(key, format!("{name} is worn out. It does half of what it did."), Tone::Bad);
    }
    fn sync_and_push(&mut self, key: Key) { self.alter(key, |_| ()); }

    /// What a zone reports.
    pub fn answer_for(&mut self, zone: usize, e: Event) {
        match e {
            Event::Tell { key, news } => self.news(key, news),
            Event::Strain { key, hurt } => {
                if hurt && self.people.get(&key).is_some_and(|p| matches!(p.work, Some(Work::Craft { .. } | Work::Gather { .. }))) { self.halt(key, None) }
                self.wear(key, if hurt { make::Strain::Hurt } else { make::Strain::Strike });
            }
            Event::Fell { key } => { self.shut(key); self.halt(key, None); { let line = voices::down(&mut self.dice); self.note(key, line, Tone::Bad) } }
            Event::Risen { key, by } => {
                let name = by.and_then(|b| self.people.get(&b)).map(|p| p.c.name.clone());
                if let Some(n) = name { self.note(key, format!("{n} got you up."), Tone::Good) }
                if let Some(b) = by.filter(|b| *b != key) { let level = self.people.get(&b).map_or(1, |p| p.c.level); self.gain(b, rules::numbers::need(level) / 200 + 5) }
            }
            Event::Home { key } => self.wake_at_home(key),
            Event::Slain { monster, level, named, boss, x, y, by } => self.spoils(zone, monster, level, named, boss, [x, y], by),
        }
    }

    /// Experience, loot and quests for those who brought something down.
    fn spoils(&mut self, zone: usize, monster: rules::content::MonsterId, level: u8, named: bool, boss: bool, at: [f32; 2], by: Vec<(Key, f32)>) {
        let m = monster.get();
        let whole: f32 = by.iter().map(|b| b.1).sum::<f32>().max(1.0);
        // Crews count as one, and someone alone is a crew of one.
        let mut groups: Vec<(Vec<Key>, f32)> = vec![];
        for (key, part) in by {
            if !self.people.contains_key(&key) { continue }
            if let Some(g) = groups.iter_mut().find(|g| g.0.contains(&key)) { g.1 += part; continue }
            let crew = self.people[&key].crew;
            let near = |k: &Key| self.people.get(k).is_some_and(|q| q.zone == zone && dist(q.c.at[0], q.c.at[1], at[0], at[1]) <= SHARE);
            let mut all: Vec<Key> = self.people.iter().filter(|(k, q)| **k != key && crew.is_some() && q.crew == crew && near(k)).map(|p| *p.0).collect();
            if near(&key) { all.push(key) }
            if !all.is_empty() { groups.push((all, part)) }
        }
        for (all, part) in groups {
            let share = if boss { 1.0 } else { (part / whole * 2.0).min(1.0) };
            if part / whole < 0.02 { continue }
            let fair = 0.4 + 0.6 / all.len() as f32;
            for key in all {
                let Some(p) = self.people.get_mut(&key) else { continue };
                let over = f32::from(p.c.level) - f32::from(level) - 3.0;
                let xp = grown(m.xp as f32, level) * fair * share * (1.0 - 0.1 * over).clamp(0.1, 1.0) * if named { 4.0 } else { 1.0 };
                if let Some(j) = &mut p.job { j.fell(monster) }
                let thin = u32::from(make::finds(&p.c, level) < 1.0);
                p.note_down(|l| { *l.slain.entry(monster).or_default() += 1; l.finds += 1; l.thin += thin });
                let (find, class) = (p.sheet.get(rules::content::Stat::Find), p.c.class);
                let mut cells = 0;
                let mut things = vec![];
                let rolls = if named { 3 } else { 1 };
                for _ in 0..rolls {
                    if !boss && !named && self.dice.roll() > fair * share { continue }
                    let haul = make::spoils(&p.c, m.loot, level, find, &mut self.dice);
                    cells += haul.cells;
                    things.extend(haul.things);
                }
                if named && self.dice.roll() < make::finds(&p.c, level) && !things.iter().any(|t| rules::numbers::slot_of(t.item.get().kind).is_some()) { things.extend(make::gear([level.saturating_sub(2).max(1), level + 1], find + 0.12, Some(class), &mut self.dice)) }
                let (free, ends) = (self.tick + self.seconds(MINE), self.tick + self.seconds(LIES));
                let z = &mut self.zones[zone];
                let spread = if boss { 3.0 } else { 1.0 };
                if cells > 0 { let p = z.beside(at[0], at[1], spread); z.put(p[0], p[1], What::Loot { thing: None, cells, owner: Some(key), free, ends }); }
                for t in make::heap(things) { let p = z.beside(at[0], at[1], spread); z.put(p[0], p[1], What::Loot { thing: Some(t), cells: 0, owner: Some(key), free, ends }); }
                self.gain(key, xp.round() as u32);
                self.happen(key, tale::Event::Slay(monster));
            }
        }
    }

    /// Whether somebody can use this skill at all, for the list of an agent.
    pub fn active(skill: rules::content::SkillId) -> bool { grow::active(skill) }
}

//! Crews of up to five.

use crate::{Key, World};
use rules::content::{ClassId, MapId};
use rules::wire::{self, Down, Mate, Tone};
use rules::TICKS;
use serde::{Deserialize, Serialize};

const MOST: usize = 5;
/// Seconds that the place of somebody who left is kept.
const KEPT: u32 = 600;

#[derive(Clone, Debug, Serialize, Deserialize)]
struct Fellow { name: String, #[serde(skip)] key: Option<Key>, class: ClassId, level: u8, map: MapId, at: [f32; 2], #[serde(skip)] since: u32 }

/// The first of them leads.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Crew { all: Vec<Fellow>, #[serde(skip)] told: Vec<Mate> }

impl Crew {
    /// Brings the numbers of a saved crew into their limits.
    pub fn renew(&mut self) {
        self.all.truncate(MOST);
        for f in &mut self.all { f.level = f.level.clamp(1, rules::numbers::TOP); if !f.at.iter().all(|v| (0.0..1e5).contains(v)) { f.at = [0.0; 2] } }
    }
}

impl World {
    fn fellow(&self, key: Key) -> Option<Fellow> { let p = self.people.get(&key)?; Some(Fellow { name: p.c.name.clone(), key: Some(key), class: p.c.class, level: p.c.level, map: p.c.map, at: p.c.at, since: self.tick }) }

    pub fn crew(&mut self, key: Key, what: wire::Crew) {
        let Some(p) = self.people.get(&key) else { return };
        let (name, mine) = (p.c.name.clone(), p.crew);
        match what {
            wire::Crew::Invite { name: who } => {
                let Some(other) = self.find(&who).filter(|o| *o != key) else { return self.note(key, "Nobody by that name is about.", Tone::Bad) };
                if self.people[&other].crew.is_some() { return self.note(key, format!("{who} already has a crew."), Tone::Bad) }
                if mine.is_some_and(|c| self.crews[&c].all.len() >= MOST) { return self.note(key, "Five is a crew. Six is a crowd.", Tone::Bad) }
                let until = self.tick + 60 * TICKS;
                self.people.get_mut(&other).unwrap().invited = Some((key, until));
                self.hear(other, format!("{name} asks you to join their crew."));
                self.out.push((other, Down::Invited { by: name }));
                self.note(key, format!("You asked {}.", self.people[&other].c.name.clone()), Tone::Plain);
            }
            wire::Crew::Accept => {
                let Some((by, until)) = self.people.get_mut(&key).and_then(|p| p.invited.take()) else { return };
                if until < self.tick || mine.is_some() || !self.people.contains_key(&by) { return self.note(key, "That was a while ago.", Tone::Bad) }
                let crew = match self.people[&by].crew {
                    Some(c) => c,
                    None => {
                        let c = self.crews.keys().next_back().map_or(1, |c| c + 1);
                        let lead = self.fellow(by).unwrap();
                        self.crews.insert(c, Crew { all: vec![lead], told: vec![] });
                        self.people.get_mut(&by).unwrap().crew = Some(c);
                        c
                    }
                };
                if self.crews[&crew].all.len() >= MOST { return self.note(key, "They are five already.", Tone::Bad) }
                let me = self.fellow(key).unwrap();
                self.crews.get_mut(&crew).unwrap().all.push(me);
                self.people.get_mut(&key).unwrap().crew = Some(crew);
                self.crew_note(crew, &format!("{name} joined the crew."));
                self.gather_mates(crew);
            }
            wire::Crew::Refuse => { if let Some((by, _)) = self.people.get_mut(&key).and_then(|p| p.invited.take()) { self.note(by, format!("{name} would rather not."), Tone::Plain) } }
            wire::Crew::Leave => if let Some(c) = mine { self.dismiss_from(c, &name) },
            wire::Crew::Remove { name: who } => {
                let Some(c) = mine else { return };
                if self.crews[&c].all.first().is_none_or(|f| f.key != Some(key)) { return self.note(key, "That is for whoever leads.", Tone::Bad) }
                self.dismiss_from(c, &who);
            }
        }
    }

    fn crew_note(&mut self, crew: u32, text: &str) { for k in self.crew_keys(crew) { self.note(k, text, Tone::Plain) } }
    fn crew_keys(&self, crew: u32) -> Vec<Key> { self.crews.get(&crew).map(|c| c.all.iter().filter_map(|f| f.key).collect()).unwrap_or_default() }

    fn dismiss_from(&mut self, crew: u32, name: &str) {
        let Some(c) = self.crews.get_mut(&crew) else { return };
        let Some(i) = c.all.iter().position(|f| f.name.eq_ignore_ascii_case(name)) else { return };
        let gone = c.all.remove(i);
        self.crew_note(crew, &format!("{} left the crew.", gone.name));
        if let Some(k) = gone.key {
            if let Some(p) = self.people.get_mut(&k) { p.crew = None }
            self.note(k, "You are on your own again.", Tone::Plain);
            self.out.push((k, Down::Crew { people: vec![] }));
            self.crew_changed(k);
        }
        if self.crews[&crew].all.len() < 2 {
            for k in self.crew_keys(crew) { if let Some(p) = self.people.get_mut(&k) { p.crew = None } self.out.push((k, Down::Crew { people: vec![] })); self.crew_changed(k) }
            self.crews.remove(&crew);
        } else { self.gather_mates(crew) }
    }

    /// Tells the eyes of a crew who belongs to it.
    fn gather_mates(&mut self, crew: u32) { for k in self.crew_keys(crew) { self.crew_changed(k); } self.tell_all(crew) }

    /// Somebody came into a map or a crew: their mates know them there.
    pub fn crew_changed(&mut self, key: Key) {
        let Some(p) = self.people.get(&key) else { return };
        let crew = p.crew;
        let keys = crew.map(|c| self.crew_keys(c)).unwrap_or_default();
        for k in keys.iter().chain(std::iter::once(&key)) {
            let Some(q) = self.people.get(k) else { continue };
            let mates: Vec<Key> = if *k == key && crew.is_none() { vec![] } else { keys.iter().filter(|m| *m != k).copied().collect() };
            let redo: Vec<_> = self.people.iter().filter(|(_, o)| o.zone == q.zone).map(|(k, o)| (*k, o.eid)).collect();
            if let Some(v) = self.zones[q.zone].viewers.iter_mut().find(|v| v.key == *k) && v.mates != mates {
                v.redo.extend(redo.iter().filter(|(k, _)| v.mates.contains(k) != mates.contains(k)).map(|r| r.1));
                v.mates = mates;
            }
        }
    }

    /// The crews as they are now, for the next run of the world. Everybody is absent in it, and has as long to come back as after leaving.
    pub fn lasting_crews(&self) -> Vec<Crew> {
        self.crews.values().map(|c| Crew { all: c.all.iter().map(|f| Fellow { key: None, since: 0, ..f.key.and_then(|k| self.fellow(k)).unwrap_or_else(|| f.clone()) }).collect(), told: vec![] }).collect()
    }

    /// Somebody who had a crew comes back to it.
    pub fn rejoin(&mut self, key: Key) {
        let Some(me) = self.fellow(key) else { return };
        let Some((&c, crew)) = self.crews.iter_mut().find(|(_, c)| c.all.iter().any(|f| f.key.is_none() && f.name == me.name)) else { return };
        if let Some(f) = crew.all.iter_mut().find(|f| f.name == me.name) { *f = me }
        self.people.get_mut(&key).unwrap().crew = Some(c);
        self.gather_mates(c);
    }

    pub fn part_from_crew(&mut self, key: Key) {
        let tick = self.tick;
        let Some(crew) = self.people.get_mut(&key).and_then(|p| p.crew.take()) else { return };
        let me = self.fellow(key);
        if let Some(c) = self.crews.get_mut(&crew) { if let (Some(f), Some(me)) = (c.all.iter_mut().find(|f| f.key == Some(key)), me) { *f = Fellow { key: None, since: tick, ..me } } }
        if self.crew_keys(crew).is_empty() { self.crews.remove(&crew); } else { self.gather_mates(crew) }
    }

    pub fn mates(&self, crew: u32) -> Vec<Mate> {
        let Some(c) = self.crews.get(&crew) else { return vec![] };
        c.all.iter().map(|f| match f.key.and_then(|k| self.whose(k)) {
            Some((p, z, a)) => { let b = &z.bodies[a]; Mate { name: f.name.clone(), class: f.class, level: p.c.level, life: (b.share() * 255.0) as u8, charge: (b.charge / b.full.max(1.0) * 255.0) as u8, map: p.c.map, at: [b.x.round(), b.y.round()], online: true } }
            None => Mate { name: f.name.clone(), class: f.class, level: f.level, life: 0, charge: 0, map: f.map, at: f.at, online: false },
        }).collect()
    }

    pub fn tell_crew(&mut self, key: Key) { if let Some(c) = self.people.get(&key).and_then(|p| p.crew) { let people = self.mates(c); self.out.push((key, Down::Crew { people })) } }

    fn tell_all(&mut self, crew: u32) {
        let people = self.mates(crew);
        for k in self.crew_keys(crew) { self.out.push((k, Down::Crew { people: people.clone() })) }
        if let Some(c) = self.crews.get_mut(&crew) { c.told = people }
    }

    /// Once a second: where everybody is, when that changed, and who has been gone for too long.
    pub fn mind_crews(&mut self) {
        let old = self.tick.saturating_sub(KEPT * TICKS);
        for c in self.crews.keys().copied().collect::<Vec<_>>() {
            if let Some(name) = self.crews[&c].all.iter().find(|f| f.key.is_none() && f.since < old).map(|f| f.name.clone()) { self.dismiss_from(c, &name); continue }
            if self.mates(c) != self.crews[&c].told { self.tell_all(c) }
        }
    }
}

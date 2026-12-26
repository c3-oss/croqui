//! Errands: what the world does for somebody step by step, by the same rules as a hand on the mouse.

use crate::body::Side;
use crate::cast::hostile;
use crate::glance::{Errand, Glance, Kind, Near, Ready, State, Talk, Task, Way};
use crate::path::size;
use crate::work::Work;
use crate::zone::{What, Zone};
use crate::{BODY, HERE, Key, World};
use econ::{make, tale};
use rules::content::{Act, Aim, Effect, MapId, MonsterId, SkillId};
use rules::numbers::need;
use rules::wire::{Doing, Eid, Up};
use rules::{TICKS, dist};
use std::collections::VecDeque;

/// How far somebody goes for whatever there is to gather.
const FAR: f32 = 60.0;
/// Seconds that work waits for prey.
const PATIENCE: u32 = 90;
/// Steps of a fight without a new wound after which one goes closer, and after which one lets it be.
const CLOSER: u32 = 8 * TICKS;
const VAIN: u32 = 20 * TICKS;

pub struct Job {
    pub errand: Errand,
    state: State,
    note: String,
    way: Vec<[f32; 2]>,
    goal: [f32; 2],
    /// Steps without getting anywhere, and times that the way was looked for in vain.
    stuck: u32,
    vain: u32,
    kills: u16,
    /// The work was begun.
    begun: bool,
    /// Prey that cannot be reached.
    skip: Vec<Eid>,
    /// Whom it is about at the moment.
    who: Option<Eid>,
    wait: u32,
    /// Seconds without any prey.
    idle: u32,
    /// Whom it fights, the least life that the other had, and since when.
    foe: Option<(Eid, f32, u32)>,
}

impl Job {
    pub fn new(errand: Errand) -> Job { Job { errand, state: State::Going, note: String::new(), way: vec![], goal: [f32::MAX; 2], stuck: 0, vain: 0, kills: 0, begun: false, skip: vec![], who: None, wait: 0, idle: 0, foe: None } }
    /// Whether it goes on, and why it failed.
    pub fn outcome(&self) -> (bool, Option<String>) { (self.state == State::Going, (self.state == State::Failed).then(|| self.note.clone())) }
    pub fn done(&self) -> bool { self.state == State::Done }
    /// Whether something stands in its way, such as those who are after it.
    pub fn blocked(&self) -> bool { self.state != State::Done && self.vain > 1 }
    pub fn fights(&self) -> bool { self.state == State::Going && matches!(self.errand, Errand::Fight { .. } | Errand::Hunt { .. }) }
    pub fn picks(&self) -> bool { matches!(self.errand, Errand::PickUp { .. }) }
    /// What it could not reach.
    pub fn left_out(&self) -> &[Eid] { &self.skip }
    /// What it was about, if one thing.
    pub fn whom(&self) -> Option<Eid> { match self.errand { Errand::Reach { who } | Errand::Fight { who } | Errand::Gather { who: Some(who) } | Errand::PickUp { who: Some(who) } => Some(who), _ => self.who } }
    /// Whether it waits for prey, and the step of the last wound.
    pub fn waits(&self) -> bool { self.idle > 0 }
    pub fn wounded(&self) -> u32 { self.foe.map_or(0, |f| f.2) }
    /// Steps since a foe was last hurt more than before.
    fn unhurt(&mut self, who: Eid, share: f32, now: u32) -> u32 {
        match &mut self.foe {
            Some(f) if f.0 == who && share >= f.1 => now.wrapping_sub(f.2),
            f => { *f = Some((who, share, now)); 0 }
        }
    }
    /// Something fell to the one who has this errand.
    pub fn fell(&mut self, monster: MonsterId) { if let Errand::Hunt { monster: m, .. } = &self.errand { if m.is_none_or(|m| m == monster) { self.kills += 1 } } }
}

#[derive(PartialEq)]
enum Walk { There, Going, NoWay }

impl Zone {
    /// The way out of a gap that the squares of `Ways` call closed though a body fits into it. Empty when there is none near.
    fn squeeze(&self, at: [f32; 2], size: u8) -> Vec<[f32; 2]> {
        const STEP: f32 = 0.2;
        const REACH: i32 = 60;
        const WIDE: i32 = REACH * 2 + 1;
        let place = |i: i32| [at[0] + (i % WIDE - REACH) as f32 * STEP, at[1] + (i / WIDE - REACH) as f32 * STEP];
        let first = REACH * WIDE + REACH;
        let mut from = vec![-1; (WIDE * WIDE) as usize];
        from[first as usize] = first;
        let mut next = VecDeque::from([first]);
        while let Some(i) = next.pop_front() {
            if self.ways.free(place(i), size) {
                let mut way = vec![place(i)];
                let mut i = i;
                while from[i as usize] != i { i = from[i as usize]; way.push(place(i)) }
                way.reverse();
                return way;
            }
            let (x, y) = (i % WIDE, i / WIDE);
            for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)] {
                let j = (y + dy) * WIDE + x + dx;
                if !(0..WIDE).contains(&(x + dx)) || !(0..WIDE).contains(&(y + dy)) || from[j as usize] >= 0 { continue }
                let [u, v] = place(j);
                if self.map.fits(u, v, BODY) { from[j as usize] = i; next.push_back(j) }
            }
        }
        vec![]
    }
}

impl World {
    pub fn end_errand(&mut self, key: Key, why: &str) { if let Some(j) = self.people.get_mut(&key).and_then(|p| p.job.as_mut()) && j.state == State::Going { (j.state, j.note) = (State::Failed, why.into()) } }
    fn done(&mut self, key: Key, note: impl Into<String>) { if let Some(j) = self.people.get_mut(&key).and_then(|p| p.job.as_mut()) { (j.state, j.note) = (State::Done, note.into()) } }
    fn job(&mut self, key: Key) -> Option<&mut Job> { self.people.get_mut(&key)?.job.as_mut() }

    pub fn begin_errand(&mut self, key: Key, errand: Errand) -> Result<(), String> {
        let Some((p, z, _)) = self.whose(key) else { return Err("Nobody has this key.".into()) };
        let here = p.c.map;
        let say = matches!(errand, Errand::Say { .. } | Errand::Stop);
        let aside = say || matches!(errand, Errand::Drink);
        if !say && !self.upright(key) { return Err("You are down. Somebody has to get you up, or you give up and wake at home.".into()) }
        // What is done at once.
        let now = match &errand {
            Errand::Answer { answer } => {
                let Some(t) = &p.talk else { return Err("Nobody is talking to you.".into()) };
                if *answer as usize >= t.answers.len() { return Err(format!("There are {} answers.", t.answers.len())) }
                let a = *answer;
                Some(if self.reply(key, a) { Ok(()) } else { Err(self.last_word(key)) })
            }
            Errand::Say { on, text } => { let (on, text) = (*on, text.clone()); self.heed(key, Up::Say { on, text }); Some(Ok(())) }
            Errand::Skill { skill, x, y, target } => {
                if World::knows(&p.c, *skill).is_none() { return Err("You do not know how.".into()) }
                let (s, at, t) = (*skill, [*x, *y], *target);
                if !at.iter().all(|v| v.is_finite()) { return Err("That is nowhere.".into()) }
                self.want(key, s, at, t);
                Some(Ok(()))
            }
            Errand::Touch => Some(self.touch(key, HERE)),
            Errand::Drink => { let r = self.drink_up(key); Some(if r { Ok(()) } else { Err(self.why_dry(key)) }) }
            Errand::Stop => { self.halt(key, None); if let Some(p) = self.people.get_mut(&key) { p.job = None } return Ok(()) }
            Errand::Go { x, y } => { if !(x.is_finite() && y.is_finite()) || *x < 0.0 || *y < 0.0 || *x > z.map.w as f32 || *y > z.map.h as f32 { return Err("That is off the map.".into()) } None }
            Errand::Place { name } => { if z.map.place(name).is_none() { return Err(format!("There is no place called {name} here.")) } None }
            Errand::Travel { to } => { if *to == here { return Err("You are there.".into()) } self.gate(key, *to)?; None }
            Errand::Reach { who } | Errand::Follow { who } | Errand::Fight { who } | Errand::Talk { who } | Errand::Help { who } | Errand::Gather { who: Some(who) } | Errand::PickUp { who: Some(who) } => {
                if let (Errand::Gather { .. }, Some(why)) = (&errand, self.beset(key)) { return Err(why) }
                if z.find(*who).is_none() && z.thing(*who).is_none() { return Err("There is nothing with that number here.".into()) }
                None
            }
            Errand::Work { recipe, .. } => {
                let s = recipe.get().station;
                if !z.things.iter().any(|t| matches!(t.what, What::Station { station } if station == s)) { return Err(format!("There is no {} on this map.", s.get().name.to_lowercase())) }
                make::may_craft(&p.c, *recipe, s)?;
                None
            }
            Errand::Gather { who: None } => { if let Some(why) = self.beset(key) { return Err(why) } None }
            Errand::Hunt { .. } | Errand::PickUp { who: None } => None,
        };
        let mut job = Job::new(errand);
        if let Some(r) = now { r?; job.state = State::Done }
        else { self.halt(key, None) }
        // What is said or drunk along the way does not take the place of work.
        if let Some(p) = self.people.get_mut(&key) { if !(aside && p.shift.as_ref().is_some_and(|r| r.shift.state == State::Going)) { p.job = Some(job) } }
        Ok(())
    }
    fn last_word(&self, key: Key) -> String { self.people.get(&key).and_then(|p| p.heard.back().cloned()).unwrap_or_default() }

    pub fn drink_up(&mut self, key: Key) -> bool {
        let Some((p, z, a)) = self.whose(key) else { return false };
        let b = &z.bodies[a];
        World::medicine(&p.c, b.top - b.life).is_some_and(|at| self.consume(key, at))
    }

    /// Why somebody who is played by an agent, without work, cannot bend down now: those who are after them.
    fn beset(&self, key: Key) -> Option<String> {
        let p = self.people.get(&key)?;
        if p.hand != crate::Hand::Agent || p.shift.as_ref().is_some_and(|r| r.shift.state == State::Going) { return None }
        let (_, z, a) = self.whose(key)?;
        let b = &z.bodies[a];
        if z.safe(b.x, b.y) { return None }
        let after: Vec<&str> = z.near(b.x, b.y, 9.0).into_iter().filter_map(|i| z.bodies[i].mind.as_ref().filter(|m| z.bodies[i].alive() && m.target == Some(b.id) && m.owner.is_none())).map(|m| m.kind.get().name.as_str()).collect();
        let first = after.first()?;
        Some(if after.len() == 1 { format!("A {first} is after you: fight or go.") } else { format!("{} creatures are after you, {first} among them: fight or go.", after.len()) })
    }

    fn why_dry(&self, key: Key) -> String {
        let p = &self.people[&key];
        if World::medicine(&p.c, 0.0).is_none() { return "There is nothing in the bag that heals.".into() }
        self.last_word(key)
    }

    /// The gate of this map that is the first on the shortest way to another.
    pub fn gate(&self, key: Key, to: MapId) -> Result<usize, String> {
        let p = &self.people[&key];
        let open = |z: usize, i: usize| self.zones[z].map.portals[i].needs.as_ref().is_none_or(|f| tale::flag(&p.c, f) != 0);
        let mut queue: VecDeque<(usize, Option<usize>)> = VecDeque::from([(p.zone, None)]);
        let mut seen = vec![p.zone];
        while let Some((z, first)) = queue.pop_front() {
            for (i, q) in self.zones[z].map.portals.iter().enumerate() {
                let Some(&next) = self.at.get(&q.to) else { continue };
                if seen.contains(&next) || !open(z, i) { continue }
                let first = first.or(Some(i));
                if q.to == to { return Ok(first.unwrap()) }
                seen.push(next);
                queue.push_back((next, first));
            }
        }
        Err(format!("There is no open way to {}.", to.get().name))
    }

    /// One step towards a point.
    fn stride(&mut self, key: Key, to: [f32; 2], close: f32) -> Walk {
        let Some((_, z, a)) = self.whose(key) else { return Walk::NoWay };
        let b = &z.bodies[a];
        let at = [b.x, b.y];
        if dist(at[0], at[1], to[0], to[1]) <= close { return Walk::There }
        if b.stuck() { return Walk::Going }
        let pace = b.stride(true);
        let s = size(BODY);
        let zone = self.people[&key].zone;
        let free = self.searches > 0;
        let j = self.people.get_mut(&key).unwrap().job.as_mut().unwrap();
        if dist(j.goal[0], j.goal[1], to[0], to[1]) > 1.0 || j.way.is_empty() || j.stuck > 12 {
            if j.vain > 4 { return Walk::NoWay }
            let z = &mut self.zones[zone];
            if z.ways.open(at, to, s) && j.stuck <= 12 { (j.way, j.goal) = (vec![to], to) }
            else {
                if !free { return Walk::Going }
                self.searches -= 1;
                let mut out = if z.ways.free(at, s) { vec![] } else { z.squeeze(at, s) };
                let (way, there) = z.ways.find(out.last().copied().unwrap_or(at), to, close.max(0.5), s, 200_000, true);
                let way = if way.is_empty() { way } else { out.extend(way); out };
                if !there || way.is_empty() { j.vain += 1; if way.is_empty() { return if j.vain > 4 { Walk::NoWay } else { Walk::Going } } }
                if j.stuck > 12 { j.vain += 1 }
                (j.way, j.goal) = (way, to);
            }
            j.stuck = 0;
        }
        while j.way.len() > 1 && dist(j.way[0][0], j.way[0][1], at[0], at[1]) < 0.3 { j.way.remove(0); }
        let p = j.way[0];
        let d = dist(p[0], p[1], at[0], at[1]);
        if d < 0.12 { j.way.clear(); j.vain += 1; return Walk::Going }
        let f = (d / pace.max(0.01)).min(1.0) / d;
        self.stroll(key, (p[0] - at[0]) * f, (p[1] - at[1]) * f);
        let Some((_, z, a)) = self.whose(key) else { return Walk::Going };
        let moved = dist(z.bodies[a].x, z.bodies[a].y, at[0], at[1]);
        if let Some(j) = self.job(key) { if moved < pace * 0.2 { j.stuck += 1 } else { j.stuck = j.stuck.saturating_sub(1); if moved > pace * 0.8 && j.stuck == 0 { j.vain = 0 } } }
        Walk::Going
    }

    /// One step of the errand in hand.
    pub fn toil(&mut self, key: Key) {
        let Some(j) = self.people.get_mut(&key).and_then(|p| p.job.as_mut()) else { return };
        if j.state != State::Going { return }
        if j.wait > 0 { j.wait -= 1; return }
        let errand = j.errand.clone();
        let Some((p, z, a)) = self.whose(key) else { return };
        let b = &z.bodies[a];
        if !b.alive() { return self.end_errand(key, "You are down.") }
        let (x, y) = (b.x, b.y);
        let body = |who: Eid| z.find(who).map(|i| (z.bodies[i].x, z.bodies[i].y, z.bodies[i].r));
        match errand {
            Errand::Go { x, y } => {
                let to = z.ways.within([b.x, b.y], [x, y], size(BODY), 16).unwrap_or([x, y]);
                self.walk_out(key, to, 0.4);
            }
            Errand::Place { name } => {
                let Some(q) = z.map.place(&name) else { return self.end_errand(key, "That place is on another map.") };
                let g = q.area;
                let to = z.ways.within([x, y], [g[0] + g[2] / 2.0, g[1] + g[3] / 2.0], size(BODY), 16).unwrap_or([g[0], g[1]]);
                self.walk_out(key, to, (g[2].min(g[3]) / 2.0 - 0.5).clamp(0.5, 1.5));
            }
            Errand::Reach { who } => match (body(who), z.thing(who)) {
                (Some((u, v, r)), _) => self.walk_out(key, [u, v], r + 1.2),
                (_, Some(t)) => { let near = t.far(x, y); let to = [t.x, t.y]; if near < 1.3 || self.approach(key, to) { self.done(key, "") } }
                _ => self.end_errand(key, "It is gone."),
            },
            Errand::Follow { who } => match body(who) { Some((u, v, _)) => { if dist(u, v, x, y) > 3.0 && self.stride(key, [u, v], 2.0) == Walk::NoWay { self.end_errand(key, "There is no way to them.") } } None => self.end_errand(key, "They are not here any more.") },
            Errand::Travel { to } => {
                if p.c.map == to { return self.done(key, format!("This is {}.", to.get().name)) }
                match self.gate(key, to) {
                    Err(why) => self.end_errand(key, &why),
                    Ok(i) => {
                        let g = self.zones[self.people[&key].zone].map.portals[i].area;
                        let z = &self.zones[self.people[&key].zone];
                        let to = [x.clamp(g[0] + 0.4, g[0] + g[2] - 0.4), y.clamp(g[1] + 0.4, g[1] + g[3] - 0.4)];
                        let to = z.ways.within([x, y], to, size(BODY), 8).unwrap_or(to);
                        if self.stride(key, to, 0.1) == Walk::NoWay { self.end_errand(key, "There is no way there on foot.") }
                    }
                }
            }
            Errand::Fight { who } => match z.find(who) {
                Some(i) if z.bodies[i].alive() && z.bodies[i].side != Side::People => self.fight(key, who),
                Some(i) if z.bodies[i].doing == Doing::Dead => self.done(key, "It is down."),
                None => self.done(key, "It is gone."),
                _ => self.end_errand(key, "They are on your side."),
            },
            Errand::Hunt { monster, count } => {
                let j = self.people.get(&key).and_then(|p| p.job.as_ref()).unwrap();
                if j.kills >= count { let n = j.kills; return self.done(key, format!("{n} down.")) }
                let keep = j.who.and_then(|w| z.find(w)).filter(|&i| z.bodies[i].alive() && z.bodies[i].side == Side::Wild);
                // Whatever is upon them comes first.
                let near = z.foes(Side::People, x, y, 7.0).into_iter().filter(|&i| z.bodies[i].mind.as_ref().is_some_and(|m| m.target == Some(b.id)) && !j.skip.contains(&z.bodies[i].id) && !p.shift.as_ref().is_some_and(|r| r.leaves_be(z.bodies[i].id))).min_by(|&i, &k| z.bodies[i].far(x, y).total_cmp(&z.bodies[k].far(x, y)));
                // A hand at work goes for what it can take on, and for what pays best when nothing is named. An agent that asks for one hunt gets the nearest.
                let works = p.shift.as_ref().is_some_and(|r| r.shift.state == State::Going);
                let mut any = false;
                let next = near.or(keep).or_else(|| {
                    let mut all: Vec<(f32, usize)> = (0..z.bodies.len()).filter(|&i| { let q = &z.bodies[i]; q.alive() && q.side == Side::Wild && monster.is_none_or(|m| q.kind() == Some(m)) && !q.boss && !j.skip.contains(&q.id) && !p.shift.as_ref().is_some_and(|r| r.leaves_be(q.id)) }).map(|i| (z.bodies[i].far(x, y), i)).collect();
                    any = !all.is_empty();
                    all.sort_by(|p, q| p.0.total_cmp(&q.0));
                    if works && monster.is_none() { return z.best_prey(a, &p.c, &all) }
                    all.into_iter().map(|f| f.1).find(|&i| !works || z.takes_on(a, i))
                });
                match next {
                    None if works && j.idle > PATIENCE => self.end_errand(key, if any { "What there is to hunt here is too much for it." } else { "Nothing of that kind is about." }),
                    None => { let j = self.job(key).unwrap(); (j.note, j.wait, j.idle) = ("Nothing of that kind is about. Waiting.".into(), TICKS, j.idle + 1) }
                    Some(i) => { let who = z.bodies[i].id; let j = self.job(key).unwrap(); (j.who, j.idle) = (Some(who), 0); j.note = format!("{} of {count}", j.kills); self.fight(key, who) }
                }
            }
            Errand::Gather { who } => {
                if let Some(why) = self.beset(key) { self.halt(key, None); return self.end_errand(key, &why) }
                if p.work.is_some() { return }
                let mine = self.people[&key].job.as_ref().and_then(|j| j.who).or(who);
                let pick = |id: Eid| z.thing(id).and_then(|t| if let What::Node { left, node, .. } = t.what { Some((t.id, [t.x, t.y], left, node, t.far(x, y))) } else { None });
                let node = match mine { Some(id) => pick(id), None => z.things.iter().filter_map(|t| pick(t.id)).filter(|n| n.2 > 0 && n.4 < FAR && make::may_gather(&p.c, n.3).is_ok() && z.guarded(a, n.1) <= crate::shift::GUARDED).min_by(|a, b| a.4.total_cmp(&b.4)) };
                let Some((id, at, left, _, far)) = node else {
                    let mut above: Vec<String> = z.things.iter().filter_map(|t| pick(t.id)).filter(|n| n.4 < FAR && make::may_gather(&p.c, n.3).is_err()).map(|n| { let n = n.3.get(); format!("{} needs {} {}", n.name, n.trade.get().name, n.level) }).collect();
                    above.sort();
                    above.dedup();
                    let why = format!("Within {FAR:.0} m there is nothing that you can work in peace{}{}.", if above.is_empty() { "" } else { ": " }, above.join(", "));
                    return self.end_errand(key, &why);
                };
                if left == 0 { return if who.is_some() || self.people[&key].job.as_ref().is_some_and(|j| j.who.is_some()) { self.done(key, "It is empty.") } else { self.end_errand(key, "It is empty.") } }
                self.job(key).unwrap().who = Some(id);
                if (far <= 1.4 || self.approach(key, at)) && let Err(why) = self.touch(key, id) { self.end_errand(key, &why) }
            }
            Errand::Work { recipe, count } => {
                if p.work.is_some() { return }
                if self.people[&key].job.as_ref().is_some_and(|j| j.begun) { return self.done(key, "") }
                let s = recipe.get().station;
                let near = z.things.iter().filter(|t| matches!(t.what, What::Station { station } if station == s)).min_by(|a, b| a.far(x, y).total_cmp(&b.far(x, y))).map(|t| ([t.x, t.y], t.far(x, y)));
                let Some((at, far)) = near else { return self.end_errand(key, "There is no such station here.") };
                if far > 1.4 && !self.approach(key, at) { return }
                match self.craft(key, recipe, count) { Ok(()) => self.job(key).unwrap().begun = true, Err(why) => self.end_errand(key, &why) }
            }
            Errand::Talk { who } => {
                let Some((to, far)) = z.thing(who).map(|t| ([t.x, t.y], t.far(x, y))) else { return self.end_errand(key, "They are not here.") };
                if far > 1.7 && !self.approach(key, to) { return }
                match self.touch(key, who) { Ok(()) => self.done(key, ""), Err(why) => self.end_errand(key, &why) }
            }
            Errand::PickUp { who } => {
                let spare = &self.people[&key].job.as_ref().unwrap().skip;
                let list = z.things.iter().enumerate().filter(|(i, t)| matches!(t.what, What::Loot { .. }) && z.may_see(*i, key, &[]) && !spare.contains(&t.id) && if let Some(w) = who { t.id == w } else { dist(t.x, t.y, x, y) < 14.0 });
                let next = list.min_by(|a, b| dist(a.1.x, a.1.y, x, y).total_cmp(&dist(b.1.x, b.1.y, x, y))).map(|(_, t)| (t.id, [t.x, t.y]));
                let Some((id, at)) = next else { return self.done(key, "") };
                match self.stride(key, at, 1.0) {
                    Walk::There => { if !self.pick(key, id) { self.end_errand(key, "There is no room in your bag.") } else if who.is_some() { self.done(key, "") } }
                    // One thing out of reach does not keep them from the others.
                    Walk::NoWay if who.is_none() => { let j = self.job(key).unwrap(); j.skip.push(id); (j.vain, j.stuck) = (0, 0); j.way.clear() }
                    Walk::NoWay => self.end_errand(key, "There is no way to it."),
                    Walk::Going => {}
                }
            }
            Errand::Help { who } => {
                let Some(i) = z.find(who) else { return self.end_errand(key, "They are not here any more.") };
                let q = &z.bodies[i];
                let (up, at) = (q.doing != Doing::Down, [q.x, q.y]);
                if up { return self.done(key, "They are up.") }
                if matches!(self.people[&key].work, Some(Work::Raise { .. })) { return }
                match self.stride(key, at, 1.4) { Walk::There => if let Err(why) = self.touch(key, who) { self.end_errand(key, &why) }, Walk::NoWay => self.end_errand(key, "There is no way to them."), Walk::Going => {} }
            }
            Errand::Answer { .. } | Errand::Say { .. } | Errand::Skill { .. } | Errand::Touch | Errand::Drink | Errand::Stop => self.done(key, ""),
        }
    }

    fn walk_out(&mut self, key: Key, to: [f32; 2], close: f32) { match self.stride(key, to, close) { Walk::There => self.done(key, ""), Walk::NoWay => self.end_errand(key, "There is no way there on foot."), Walk::Going => {} } }

    /// Towards something that stands in its own way, such as a counter. True when one is as near as one gets.
    fn approach(&mut self, key: Key, at: [f32; 2]) -> bool {
        let Some((_, z, a)) = self.whose(key) else { return false };
        let to = z.ways.within([z.bodies[a].x, z.bodies[a].y], at, size(BODY), 10).unwrap_or(at);
        match self.stride(key, to, 0.2) { Walk::NoWay => { self.end_errand(key, "There is no way to it."); false } Walk::There => true, Walk::Going => false }
    }

    /// The nearest creature that is after somebody and close, unless they are safe here.
    pub fn upon(&self, key: Key, spare: &[Eid]) -> Option<Eid> {
        let (_, z, a) = self.whose(key)?;
        let b = &z.bodies[a];
        if z.safe(b.x, b.y) { return None }
        let after = |q: &crate::body::Body| q.alive() && q.mind.as_ref().is_some_and(|m| m.target == Some(b.id) && m.owner.is_none()) && !spare.contains(&q.id);
        z.near(b.x, b.y, 9.0).into_iter().map(|i| &z.bodies[i]).filter(|q| after(q)).min_by(|p, q| p.far(b.x, b.y).total_cmp(&q.far(b.x, b.y))).map(|q| q.id)
    }

    /// An agent takes seconds to think. Whoever has no errand meanwhile and is attacked fights back. The errand that ended
    /// stays as it is.
    pub fn stand_guard(&mut self, key: Key) {
        let Some(p) = self.people.get_mut(&key) else { return };
        if p.hand != crate::Hand::Agent { return }
        let busy = p.work.is_some() || p.job.as_ref().is_some_and(|j| j.state == State::Going) || p.shift.as_ref().is_some_and(|r| r.shift.state == State::Going);
        let was = p.guard.take();
        if busy { return }
        let Some(who) = self.upon(key, &[]) else { return };
        if was.is_none() { self.hear(key, "You are attacked and fight back.".into()) }
        let mine = was.filter(|j| j.state == State::Going && j.whom() == Some(who)).unwrap_or_else(|| Job::new(Errand::Fight { who }));
        let p = self.people.get_mut(&key).unwrap();
        let ended = p.job.replace(mine);
        self.toil(key);
        if let Some(p) = self.people.get_mut(&key) { p.guard = std::mem::replace(&mut p.job, ended) }
    }

    /// One step of a fight: heal, dodge, strike, come closer.
    fn fight(&mut self, key: Key, who: Eid) {
        let tick = self.tick;
        let danger = self.danger(key, 3.0);
        let share = self.body(key).map_or(1.0, |b| b.share());
        if share < 0.45 && tick % 10 == key % 10 && self.drink_up(key) { return }
        let mut dice = self.dice.clone();
        let Some(theirs) = self.whose(key).and_then(|(_, z, _)| z.find(who).map(|t| z.bodies[t].share())) else { return };
        let vain = self.job(key).map_or(0, |j| j.unhurt(who, theirs, tick));
        if vain > VAIN { return self.let_be(key, who, "It takes no harm: something is between them, or it heals.") }
        let Some((p, z, a)) = self.whose(key) else { return };
        let Some(t) = z.find(who) else { return };
        let (b, q) = (&z.bodies[a], &z.bodies[t]);
        let (x, y, tx, ty) = (b.x, b.y, q.x, q.y);
        if b.stuck() { return }
        // Out of the circle before it closes.
        let roll = SkillId::find("roll");
        if let Some(d) = danger.iter().find(|d| d[3] < 0.7 && dist(d[0], d[1], x, y) < d[2] + 0.4) && let Some(roll) = roll && b.rest(roll, z.now) == 0.0 && b.charge >= roll.get().cost[0] && dice.roll() < 0.75 {
            let (dx, dy) = if dist(d[0], d[1], x, y) > 0.2 { (x - d[0], y - d[1]) } else { (y - ty, tx - x) };
            let l = dx.hypot(dy).max(0.1);
            return self.want(key, roll, [x + dx / l * 4.0, y + dy / l * 4.0], None);
        }
        let gap = q.far(x, y) - q.r;
        let (sees, sheltered) = (z.map.sees(x, y, tx, ty), z.safe(x, y));
        let strike = p.c.class.get().strike;
        let long = if strike.get().acts.iter().any(|a| matches!(a, Act::Shoot { .. })) { p.sheet.reach * 0.85 } else { p.sheet.reach + b.r - 0.15 };
        let long = if vain > CLOSER { long.min(3.0) } else { long };
        // Whoever shoots steps back between two shots, if there is room behind.
        let pace = b.stride(true);
        let back = (long > 4.0 && sees && gap < 3.5 && b.deed.is_none()).then(|| z.room_behind(a, [tx, ty])).flatten();
        if sees && b.deed.is_none() && !sheltered && (vain <= CLOSER || gap <= long) {
            // Away from a hold a hand without cells keeps the charge that carries it home.
            let keeps = if p.robot && !z.hold && crate::shift::cell(&p.c).is_none() { b.full * crate::shift::LOW } else { 6.0 };
            let ready = |s: SkillId| { let k = s.get(); let cost = k.cost[0] + k.cost[1] * f32::from(p.c.rank(s).max(1) - 1); b.rest(s, z.now) == 0.0 && b.charge >= cost + keeps && !b.clings.has(Effect::Silence) };
            let fits = |s: SkillId| {
                let k = s.get();
                if !hostile(&k.acts) { return k.aim == Aim::Own && k.acts.iter().any(|a| matches!(a, Act::Give { .. } | Act::Heal { .. })) && share > 0.5 && gap < 8.0 || share < 0.6 && k.acts.iter().any(|a| matches!(a, Act::Heal { amount, .. } if *amount > 0.0)) }
                if k.acts.iter().any(|a| matches!(a, Act::Hack { .. })) { return gap < k.range && q.family == rules::content::Family::Stale && !q.boss && q.level <= b.level + 2 }
                gap < k.range * 0.9
            };
            let list: Vec<SkillId> = p.c.bar.iter().flatten().copied().filter(|s| *s != strike && Some(*s) != roll && World::knows(&p.c, *s).is_some() && ready(*s) && fits(*s)).collect();
            let use_one = !list.is_empty() && dice.roll() < 0.25;
            let skill = if use_one { Some(*dice.pick(&list)) } else if gap <= long && b.rest(strike, z.now) == 0.0 { Some(strike) } else { None };
            let me = b.id;
            self.dice = dice;
            if let Some(s) = skill { let target = if s.get().aim == Aim::Target && !hostile(&s.get().acts) { Some(me) } else { Some(who) }; return self.want(key, s, [tx, ty], target) }
        }
        if let Some(to) = back {
            let far = dist(x, y, to[0], to[1]).max(0.01);
            self.stroll(key, (to[0] - x) / far * pace, (to[1] - y) / far * pace);
            return;
        }
        if (gap > long * 0.9 || !sees || sheltered) && self.stride(key, [tx, ty], 0.3) == Walk::NoWay {
            self.let_be(key, who, "There is no way to it.");
        }
    }

    /// Ends a fight that leads to nothing. Who hunts goes for another.
    fn let_be(&mut self, key: Key, who: Eid, why: &str) {
        if let Some(r) = self.people.get_mut(&key).and_then(|p| p.shift.as_mut()) { r.give_up(who) }
        match self.job(key) {
            Some(j) if matches!(j.errand, Errand::Hunt { .. }) => { j.skip.push(who); (j.who, j.vain, j.wait) = (None, 0, TICKS / 2); j.way.clear() }
            _ => self.end_errand(key, why),
        }
    }

    /// Blows and burning ground that are about to hurt near somebody: x, y, radius and seconds.
    fn danger(&self, key: Key, spare: f32) -> Vec<[f32; 4]> {
        let Some((_, z, a)) = self.whose(key) else { return vec![] };
        let (x, y) = (z.bodies[a].x, z.bodies[a].y);
        let mut out: Vec<[f32; 4]> = z.later.iter().filter(|l| l.blow.side == Side::Wild).filter_map(|l| if let Act::Blast { radius, .. } = l.act { Some([l.x, l.y, *radius, l.left]) } else { None }).collect();
        out.extend(z.grounds.iter().filter(|g| g.blow.side == Side::Wild).map(|g| [g.x, g.y, g.radius, 0.0]));
        for i in z.near(x, y, 20.0) {
            let b = &z.bodies[i];
            let Some(d) = b.deed.as_ref().filter(|d| b.side == Side::Wild && d.stage == crate::body::Stage::Windup) else { continue };
            for act in d.acts {
                match act {
                    Act::Blast { radius, .. } | Act::Field { radius, .. } => { let at = if matches!(d.skill.get().aim, Aim::Own | Aim::Way) { [b.x, b.y] } else { d.aim }; out.push([at[0], at[1], *radius, d.left]) }
                    Act::Strike { reach, .. } => out.push([b.x, b.y, reach + b.r, d.left]),
                    Act::Shoot { width, .. } | Act::Beam { width, .. } => { let far = b.far(x, y); let l = b.far(d.aim[0], d.aim[1]).max(0.1); out.push([b.x + (d.aim[0] - b.x) / l * far, b.y + (d.aim[1] - b.y) / l * far, width + 0.4, d.left]) }
                    Act::Dash { power, distance, .. } if *power > 0.0 => { let l = b.far(d.aim[0], d.aim[1]).max(0.1); let far = b.far(x, y).min(distance.abs()); out.push([b.x + (d.aim[0] - b.x) / l * far, b.y + (d.aim[1] - b.y) / l * far, b.r + 0.5, d.left]) }
                    _ => {}
                }
            }
        }
        out.retain(|d| dist(d[0], d[1], x, y) < d[2] + spare);
        out
    }

    pub fn describe(&self, key: Key) -> Option<Glance> {
        let (p, z, a) = self.whose(key)?;
        let b = &z.bodies[a];
        let (x, y, c) = (b.x, b.y, &p.c);
        let hidden = z.viewers.iter().find(|v| v.key == key).map(|v| v.hidden.clone()).unwrap_or_default();
        let round = |v: f32| (v * 10.0).round() / 10.0;
        let mut around = vec![];
        for i in z.near(x, y, crate::sight::VIEW) {
            let q = &z.bodies[i];
            if i == a || q.clings.has(Effect::Hidden) && q.side == Side::Wild { continue }
            let doing = match q.doing { Doing::Dead => "dead".into(), Doing::Down => "down, needs help".into(), Doing::Act { skill, .. } => format!("uses {}", skill.get().name), Doing::Work => "at work".into(), Doing::Rest => "at rest".into(), Doing::Walk | Doing::Run => "on the move".into(), Doing::Stand => "stands".into() };
            let (kind, name, what) = match (&q.card, &q.mind) {
                (Some(n), _) => (Kind::Person, n.name.clone(), n.class.get().name.clone()),
                (_, Some(m)) if q.side == Side::People => (Kind::Helper, m.kind.get().name.clone(), "fights for people".into()),
                (_, Some(m)) => (Kind::Creature, m.named.clone().map_or_else(|| m.kind.get().name.clone(), |n| format!("{n} ({})", m.kind.get().name)), if q.boss { "a boss".into() } else { m.kind.get().note.clone() }),
                _ => continue,
            };
            around.push(Near { id: q.id, kind, name, note: format!("{what}; {doing}"), at: [round(q.x), round(q.y)], distance: round(q.far(x, y)), level: q.level, life: round(q.share() * 10.0) / 10.0, hostile: q.side == Side::Wild && q.alive(), after_me: q.mind.as_ref().is_some_and(|m| m.target == Some(b.id)), effects: q.clings.list().iter().map(|e| e.effect).collect() });
        }
        for (i, t) in z.things.iter().enumerate() {
            let d = dist(t.x, t.y, x, y);
            if t.gone || d > crate::sight::VIEW && !matches!(t.what, What::Npc { .. } | What::Station { .. }) || !z.may_see(i, key, &hidden) { continue }
            let (kind, name, note) = match &t.what {
                What::Npc { npc, .. } => { let n = npc.get(); let sign = tale::mark(c, *npc, self.now).map(|m| match m { tale::Mark::Waits => ", waits for something from you", tale::Mark::News => ", has something new", tale::Mark::Ends => ", can end a task of yours" }).unwrap_or(""); (Kind::Npc, n.name.clone(), format!("{}{sign}", n.title)) }
                What::Node { node, left, .. } => { let n = node.get(); (Kind::Node, n.name.clone(), if *left == 0 { "empty for now".into() } else { format!("{} {}, {left} left", n.trade.get().name, n.level) }) }
                What::Station { station } => (Kind::Station, station.get().name.clone(), "a place to make things".into()),
                What::Portal { .. } => continue,
                What::Loot { thing: Some(s), .. } => (Kind::Loot, s.name(), format!("{} on the ground", s.count)),
                What::Loot { cells, .. } => (Kind::Loot, econ::cells_of(*cells), "on the ground".into()),
            };
            around.push(Near { id: t.id, kind, name, note, at: [round(t.x), round(t.y)], distance: round(d), level: 0, life: 1.0, hostile: false, after_me: false, effects: vec![] });
        }
        around.sort_by(|a, b| a.distance.total_cmp(&b.distance));
        let strike = c.class.get().strike;
        let skills = std::iter::once(strike).chain(SkillId::find("roll")).chain(c.skills.iter().map(|s| s.0).filter(|s| World::active(*s))).map(|s| { let (k, rank) = (s.get(), c.rank(s).max(1)); Ready { skill: s, name: k.name.clone(), note: k.note.clone(), rank, range: if s == strike { p.sheet.reach } else { k.range }, cost: k.cost[0] + k.cost[1] * f32::from(rank - 1), rest: b.rest(s, z.now) } }).collect();
        let quests = c.quests.keys().filter_map(|q| { let (_, done, of) = tale::progress(c, *q)?; let rules::person::Progress::On { step, .. } = c.quests[q] else { return None }; let s = &q.get().steps[step as usize]; let place = if s.place.is_empty() { String::new() } else { format!(", at {}", s.place) }; let map = s.map.map(|m| format!(" ({}{place})", m.get().name)).unwrap_or_default(); Some(format!("{}: {} {done}/{of}{map}", q.get().name, s.text)) }).collect();
        let mut bag: std::collections::BTreeMap<_, u16> = Default::default();
        for s in c.bag.iter().flatten() { let n = bag.entry(s.item).or_insert(0); *n = n.saturating_add(s.count) }
        Some(Glance {
            name: c.name.clone(), class: c.class, level: c.level, xp: [c.xp, need(c.level)], map: z.map.id, place: z.map.places.iter().find(|q| !q.label.is_empty() && rules::map::within(&q.area, x, y)).map(|q| q.label.clone()).unwrap_or_default(),
            at: [round(x), round(y)], hour: self.hour_words(), life: [b.life.round(), b.top.round()], charge: [b.charge.round(), b.full.round()], cells: c.cells, weight: [round(c.weight()), round(p.sheet.get(rules::content::Stat::Carry))],
            down: (b.doing == Doing::Down).then_some(b.ends.max(0.0)), effects: b.clings.list().iter().map(|e| (e.effect, round(e.left))).collect(), skills, around, danger: self.danger(key, 1.0),
            ways: z.things.iter().filter_map(|t| if let What::Portal { index } = t.what { let q = &z.map.portals[index]; Some(Way { to: q.to, name: q.label.clone(), at: [t.x, t.y], distance: round(t.far(x, y)), open: q.needs.as_ref().is_none_or(|f| tale::flag(c, f) != 0) }) } else { None }).collect(),
            places: z.map.places.iter().map(|q| (q.name.clone(), q.label.clone(), [q.area[0] + q.area[2] / 2.0, q.area[1] + q.area[3] / 2.0])).collect(), crew: p.crew.map(|c| self.mates(c)).unwrap_or_default(),
            talk: p.talk.as_ref().map(|t| Talk { npc: t.npc, name: t.npc.get().name.clone(), says: t.says.clone(), answers: t.answers.clone() }), desk: p.desk.map(|d| d.0), bag: bag.into_iter().collect(), quests, heard: p.heard.iter().cloned().collect(),
            task: p.job.as_ref().map(|j| Task { errand: j.errand.clone(), state: j.state, note: j.note.clone() }),
        })
    }
}

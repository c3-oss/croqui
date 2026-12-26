//! One map that lives: bodies, things, what flies and what burns, and the order of a step.

use crate::Key;
use crate::body::{Body, Clings, Nums, Side, Stage};
use crate::cast::{Blow, Ground, Later, Shot, Snare};
use crate::mind::Mind;
use crate::path::Ways;
use crate::sight::Viewer;
use rules::chance::Dice;
use rules::content::{DamageKind, Effect, Family, MapKind, MonsterId, NodeId, NpcId, StationId};
use rules::map::within;
use rules::numbers::{BODY, DOWN, DRAIN, MIRE, grown};
use rules::person::Stack;
use rules::wire::{Doing, Eid, News};
use rules::{CELL, Map, STEP, TICKS, dist, facing};
use std::collections::HashMap;
use std::f32::consts::TAU;

/// Seconds that the dead lie in view.
const LIES: f32 = 5.0;
/// Metres around a person in which creatures live.
const WARM: f32 = 44.0;
/// Steps without a blow given or taken after which a fight is over.
const PEACE: u32 = 5 * TICKS;

/// What happened in a zone that concerns characters. The world answers after each step.
#[derive(Debug)]
pub enum Event {
    Slain { monster: MonsterId, level: u8, named: bool, boss: bool, x: f32, y: f32, by: Vec<(Key, f32)> },
    Fell { key: Key },
    /// Got up by somebody.
    Risen { key: Key, by: Option<Key> },
    /// Nobody came in time.
    Home { key: Key },
    /// A blow given, or taken.
    Strain { key: Key, hurt: bool },
    Tell { key: Key, news: News },
}

#[derive(Clone, Debug)]
pub enum What {
    Npc { npc: NpcId, face: u8 },
    Node { node: NodeId, look: u8, left: u8, /** Step at which it is full again. */ back: u32 },
    Station { station: StationId },
    Portal { index: usize },
    /// `free` is the step from which anybody may take it, `ends` the one at which it goes.
    Loot { thing: Option<Stack>, cells: u32, owner: Option<Key>, free: u32, ends: u32 },
}

#[derive(Clone, Debug)]
pub struct Thing {
    pub id: Eid,
    pub x: f32,
    pub y: f32,
    pub what: What,
    /// Edges of what stands there, to measure how near one is.
    pub edges: [f32; 4],
    pub remade: u32,
    pub gone: bool,
}

impl Thing {
    pub fn far(&self, x: f32, y: f32) -> f32 {
        let e = &self.edges;
        (e[0] - x).max(x - e[2]).max(0.0).hypot((e[1] - y).max(y - e[3]).max(0.0))
    }
}

/// Members of one place of `Map::spawns` that wait to come back.
struct Den { home: Vec<[f32; 2]>, waits: Vec<(u32, usize)> }

pub struct Zone {
    pub map: Map,
    pub hold: bool,
    pub level: [u8; 2],
    pub ways: Ways,
    wet: Vec<bool>,
    pub bodies: Vec<Body>,
    index: HashMap<Eid, usize>,
    pub things: Vec<Thing>,
    pub viewers: Vec<Viewer>,
    pub shots: Vec<Shot>,
    pub grounds: Vec<Ground>,
    pub snares: Vec<Snare>,
    pub later: Vec<Later>,
    pub news: Vec<(f32, f32, News)>,
    pub events: Vec<Event>,
    dens: Vec<Den>,
    pub dice: Dice,
    pub now: u32,
    /// Seconds left of the silence.
    pub frozen: f32,
    /// Step of the last line that a creature said.
    pub spoke: u32,
    pub radios: Vec<[f32; 2]>,
    last: Eid,
    cells: Vec<Vec<u32>>,
    /// Somebody came since the cells were filled.
    loose: bool,
    pub shelf: Vec<Vec<u32>>,
    pub sorted: bool,
    pub across: usize,
    warm: Vec<bool>,
    /// Step of the last frames.
    pub framed: u32,
    slept: Option<u32>,
    /// Who hurt whom with what, and how much.
    #[cfg(test)]
    pub ledger: Vec<(Eid, Eid, Option<rules::content::SkillId>, f32)>,
}

impl Zone {
    pub fn new(map: Map, seed: u32, now: u32) -> Zone {
        let info = map.id.get();
        let across = (map.w as f32 / CELL).ceil() as usize;
        let count = across * (map.h as f32 / CELL).ceil() as usize;
        let wet = map.cells().unwrap_or_default().iter().map(|&m| map.ground.materials.get(m as usize).is_some_and(|n| n.contains("water") || n == "silt")).collect();
        let mut z = Zone {
            hold: info.kind == MapKind::Hold, level: info.level, ways: Ways::new(&map), wet, bodies: vec![], index: HashMap::new(), things: vec![], viewers: vec![], shots: vec![], grounds: vec![], snares: vec![],
            later: vec![], news: vec![], events: vec![], dens: vec![], dice: Dice::new(seed), now, frozen: 0.0, spoke: 0, radios: map.props.iter().filter(|p| p.0.get().id.contains("radio")).map(|p| [p.1, p.2]).collect(), last: 0, cells: vec![vec![]; count], loose: false, shelf: vec![vec![]; count], sorted: false, across,
            warm: vec![false; count], framed: now, slept: Some(now), map,
            #[cfg(test)]
            ledger: vec![],
        };
        z.furnish();
        z.people_the_dens();
        z
    }

    pub fn id(&mut self) -> Eid { self.last += 1; self.last }
    pub fn find(&self, id: Eid) -> Option<usize> { self.index.get(&id).copied() }
    pub fn thing(&self, id: Eid) -> Option<&Thing> { self.things.iter().find(|t| t.id == id && !t.gone) }
    pub fn thing_mut(&mut self, id: Eid) -> Option<&mut Thing> { self.things.iter_mut().find(|t| t.id == id && !t.gone) }
    pub fn safe(&self, x: f32, y: f32) -> bool { self.hold || self.map.safe.iter().any(|s| within(s, x, y)) }
    pub fn wet(&self, x: f32, y: f32) -> bool { x >= 0.0 && y >= 0.0 && (x as usize) < self.map.w && self.wet.get(y as usize * self.map.w + x as usize).copied().unwrap_or(false) }
    pub fn say(&mut self, x: f32, y: f32, news: News) { self.news.push((x, y, news)) }

    /// Puts what the map lists on the ground: people, nodes, stations and ways.
    fn furnish(&mut self) {
        let stand = |x: f32, y: f32, blocks: &[[f32; 4]], mirror: bool| blocks.iter().map(|b| if mirror { [b[1], b[0], b[3], b[2]] } else { *b }).fold([x, y, x, y], |e, b| [e[0].min(x + b[0]), e[1].min(y + b[1]), e[2].max(x + b[2]), e[3].max(y + b[3])]);
        let mut list = vec![];
        for (npc, x, y, face) in &self.map.npcs { list.push((*x, *y, What::Npc { npc: *npc, face: *face & 7 }, [*x, *y, *x, *y])) }
        for (node, x, y) in &self.map.nodes {
            let n = node.get();
            let prop = self.map.props.iter().filter(|p| n.props.contains(&p.0)).map(|p| (dist(p.1, p.2, *x, *y), p)).filter(|p| p.0 < 1.5).min_by(|a, b| a.0.total_cmp(&b.0)).map(|p| p.1);
            // Without a prop of the map the client draws what `shown` says.
            let (id, at, mirror) = prop.map_or_else(|| { let (id, m) = n.shown(*x, *y); (id, [*x, *y], m) }, |q| (q.0, [q.1, q.2], q.3 == 1));
            let look = n.props.iter().position(|q| *q == id).unwrap_or(0);
            let edges = stand(at[0], at[1], &id.get().blocks, mirror);
            list.push((*x, *y, What::Node { node: *node, look: look as u8, left: n.charges.max(1), back: 0 }, edges));
        }
        for (station, x, y) in &self.map.stations {
            let prop = self.map.props.iter().find(|p| p.0 == station.get().prop && dist(p.1, p.2, *x, *y) < 1.5);
            list.push((*x, *y, What::Station { station: *station }, stand(*x, *y, &station.get().prop.get().blocks, prop.is_some_and(|p| p.3 == 1))));
        }
        for (index, p) in self.map.portals.iter().enumerate() { let a = p.area; list.push((a[0] + a[2] / 2.0, a[1] + a[3] / 2.0, What::Portal { index }, [a[0], a[1], a[0] + a[2], a[1] + a[3]])) }
        for (x, y, what, edges) in list { let id = self.id(); self.things.push(Thing { id, x, y, what, edges, remade: 0, gone: false }) }
    }

    pub fn put(&mut self, x: f32, y: f32, what: What) -> Eid {
        let id = self.id();
        self.things.push(Thing { id, x, y, what, edges: [x, y, x, y], remade: self.now, gone: false });
        self.sorted = false;
        id
    }

    /// Where somebody who arrives can stand without standing in somebody else.
    pub fn footing(&self, at: [f32; 2]) -> [f32; 2] {
        let gate = |p: [f32; 2]| self.map.portals.iter().any(|q| p[0] >= q.area[0] - 0.4 && p[1] >= q.area[1] - 0.4 && p[0] <= q.area[0] + q.area[2] + 0.4 && p[1] <= q.area[1] + q.area[3] + 0.4);
        let free = |p: [f32; 2]| !self.bodies.iter().any(|b| b.person() && !b.gone && b.far(p[0], p[1]) < 0.8);
        if free(at) { return at }
        [1.0f32, 2.0, 3.0].iter().flat_map(|d| (0..8).map(move |i| (i as f32 * TAU / 8.0, *d))).map(|(a, d)| [at[0] + a.cos() * d, at[1] + a.sin() * d])
            .find(|p| free(*p) && !gate(*p) && self.map.fits(p[0], p[1], 0.3) && self.map.sees(at[0], at[1], p[0], p[1])).unwrap_or(at)
    }

    /// A free point near another, for what falls to the ground.
    pub fn beside(&mut self, x: f32, y: f32, spread: f32) -> [f32; 2] {
        for _ in 0..12 {
            let (a, d) = (self.dice.between(0.0, TAU), self.dice.between(0.25, 1.0) * spread);
            let p = [x + a.cos() * d, y + a.sin() * d];
            if self.map.fits(p[0], p[1], 0.3) && self.map.sees(x, y, p[0], p[1]) { return p }
        }
        [x, y]
    }

    // Who comes and goes.

    pub fn add(&mut self, b: Body) -> usize {
        self.index.insert(b.id, self.bodies.len());
        self.bodies.push(b);
        self.loose = true;
        self.bodies.len() - 1
    }

    pub fn blank(&mut self, x: f32, y: f32, nums: Nums, side: Side, family: Family, level: u8) -> Body {
        Body {
            id: self.id(), x, y, face: self.dice.below(8) as u8, r: BODY, foot: BODY, flies: false, family, level, side, boss: false, life: 1.0, top: 1.0, charge: 0.0, full: 0.0, nums, clings: Clings::default(),
            deed: None, slide: None, ray: None, rests: vec![], doing: Doing::Stand, ends: 0.0, calm: 1000, prey: None, stepped: 0, key: None, robot: false, broke: false, bane: None, card: None, mind: None, shown: (0.0, 0.0, 0, Doing::Stand, 0, 0),
            changed: self.now, remade: self.now, spared: 0, gone: false,
        }
    }

    /// Makes a creature. `home` is where it returns to.
    pub fn hatch(&mut self, monster: MonsterId, level: u8, at: [f32; 2], side: Side) -> usize {
        let m = monster.get();
        let nums = Nums::creature(m, level);
        let mut b = self.blank(at[0], at[1], nums, side, m.family, level);
        (b.r, b.foot, b.flies, b.boss) = (m.radius * m.scale, (m.radius * m.scale).min(1.4), m.flies, m.brain == rules::content::Brain::Boss);
        b.top = grown(m.life, level);
        b.life = b.top;
        b.mind = Some(Box::new(Mind::new(monster, at, self.now, &mut self.dice)));
        self.add(b)
    }

    fn people_the_dens(&mut self) {
        for d in 0..self.map.spawns.len() {
            let s = self.map.spawns[d].clone();
            let mut den = Den { home: vec![], waits: vec![] };
            let mut left = s.count;
            while left > 0 {
                let n = (s.pack[0] + self.dice.below((s.pack[1].max(s.pack[0]) - s.pack[0] + 1) as usize) as u8).clamp(1, left);
                left -= n;
                den.home.push(self.spot(&s.area, s.monster, 20).unwrap_or([s.area[0] + s.area[2] / 2.0, s.area[1] + s.area[3] / 2.0]));
                for _ in 0..n { den.waits.push((self.now, den.home.len() - 1)) }
            }
            self.dens.push(den);
        }
        self.fill(false);
    }

    /// A point of an area where a creature fits.
    fn spot(&mut self, area: &[f32; 4], monster: MonsterId, tries: u32) -> Option<[f32; 2]> {
        let m = monster.get();
        let r = (m.radius * m.scale).min(1.4) + 0.1;
        (0..tries).map(|_| [self.dice.between(area[0], area[0] + area[2]), self.dice.between(area[1], area[1] + area[3])]).collect::<Vec<_>>().into_iter().find(|p| self.map.fits(p[0], p[1], r) && !self.safe(p[0], p[1]))
    }

    fn watched(&self, p: [f32; 2]) -> bool { self.viewers.iter().filter_map(|v| self.find(v.eid)).any(|i| { let b = &self.bodies[i]; let d = b.far(p[0], p[1]); d < 16.0 || d < 27.0 && self.map.sees(b.x, b.y, p[0], p[1]) }) }

    /// Brings back those whose time has come, where nobody looks.
    fn fill(&mut self, shy: bool) {
        for d in 0..self.dens.len() {
            let due: Vec<usize> = (0..self.dens[d].waits.len()).filter(|&i| self.dens[d].waits[i].0 <= self.now).collect();
            for i in due.into_iter().rev() {
                let group = self.dens[d].waits[i].1;
                let (monster, area) = (self.map.spawns[d].monster, self.map.spawns[d].area);
                let mut home = self.dens[d].home[group];
                let alone = !self.bodies.iter().any(|b| b.alive() && b.mind.as_ref().is_some_and(|m| m.den == Some((d, group))));
                if alone && let Some(p) = self.spot(&area, monster, 6) { home = p; self.dens[d].home[group] = p }
                let near = [home[0] - 2.5, home[1] - 2.5, 5.0, 5.0];
                let Some(at) = self.spot(&near, monster, 12).or_else(|| self.spot(&area, monster, 12)) else { self.dens[d].waits[i].0 = self.now + 10 * TICKS; continue };
                if shy && self.watched(at) { self.dens[d].waits[i].0 = self.now + 4 * TICKS; continue }
                self.dens[d].waits.swap_remove(i);
                let m = monster.get();
                let span = self.map.spawns[d].level.unwrap_or(self.level);
                let low = span[0].clamp(m.level[0], m.level[1]);
                let high = span[1].clamp(low, m.level[1]);
                let level = low + self.dice.below((high - low + 1) as usize) as u8;
                let a = self.hatch(monster, level, at, Side::Wild);
                self.bodies[a].mind.as_mut().unwrap().den = Some((d, group));
                self.name(a);
            }
        }
    }

    /// Someone of a den died.
    pub fn grieve(&mut self, den: (usize, usize)) {
        let wait = self.map.spawns[den.0].respawn * self.dice.between(0.85, 1.2);
        self.dens[den.0].waits.push((self.now + (wait * TICKS as f32) as u32, den.1));
    }

    // The step.

    /// Whether nobody looks and nothing has to move.
    pub fn sleeps(&self) -> bool { self.viewers.is_empty() }

    /// Lets the time that passed without people show.
    fn wake(&mut self, since: u32) {
        let long = self.now - since > 15 * TICKS;
        self.later.clear();
        self.shots.clear();
        self.grounds.clear();
        self.snares.clear();
        self.news.clear();
        for b in &mut self.bodies {
            if b.person() { continue }
            if !b.alive() { b.gone = true; continue }
            let m = b.mind.as_mut().unwrap();
            if m.owner.is_some() { b.gone = true; continue }
            if long { [b.x, b.y] = m.home; b.renew(); (b.deed, b.ray, b.slide) = (None, None, None) }
        }
        self.sweep();
        self.fill(false);
    }

    pub fn step(&mut self, now: u32) {
        self.now = now;
        if self.sleeps() { self.slept.get_or_insert(now); return }
        if let Some(since) = self.slept.take() { self.wake(since) }
        self.ways.tick(now);
        self.sort();
        for a in 0..self.bodies.len() { self.live(a) }
        for a in 0..self.bodies.len() {
            let b = &self.bodies[a];
            if b.mind.is_none() || !b.alive() || self.still(a) { continue }
            if self.warm[self.cell(b.x, b.y)] || b.mind.as_ref().unwrap().busy() { self.mind(a) }
        }
        self.part();
        self.fly();
        self.burn();
        self.spring();
        self.fall_due();
        if now % (TICKS / 2) == 0 { self.fill(true); self.refresh() }
        self.frozen = (self.frozen - STEP).max(0.0);
        self.sweep();
        if self.loose { self.sort() }
    }

    /// The silence of 04:10 begins: stale ones stop, and forget what they were about to do.
    pub fn quiet(&mut self, seconds: f32) {
        self.frozen = seconds;
        for b in self.bodies.iter_mut().filter(|b| b.family == Family::Stale && b.alive()) { (b.deed, b.ray, b.slide, b.doing) = (None, None, None, Doing::Stand) }
    }

    /// A stale machine during the silence.
    pub fn still(&self, a: usize) -> bool { self.frozen > 0.0 && self.bodies[a].family == Family::Stale }

    fn cell(&self, x: f32, y: f32) -> usize { let c = |v: f32, top: usize| ((v / CELL).max(0.0) as usize).min(top - 1); c(y, self.cells.len() / self.across) * self.across + c(x, self.across) }

    fn sort(&mut self) {
        self.loose = false;
        for c in &mut self.cells { c.clear() }
        self.warm.fill(false);
        let (across, down) = (self.across as i32, (self.cells.len() / self.across) as i32);
        for a in 0..self.bodies.len() {
            let (c, person) = (self.cell(self.bodies[a].x, self.bodies[a].y), self.bodies[a].person());
            self.cells[c].push(a as u32);
            if person {
                let (x, y, n) = (c as i32 % across, c as i32 / across, (WARM / CELL).ceil() as i32);
                for v in (y - n).max(0)..=(y + n).min(down - 1) { for u in (x - n).max(0)..=(x + n).min(across - 1) { self.warm[(v * across + u) as usize] = true } }
            }
        }
        if !self.sorted {
            self.sorted = true;
            for c in &mut self.shelf { c.clear() }
            for t in 0..self.things.len() { let c = self.cell(self.things[t].x, self.things[t].y); self.shelf[c].push(t as u32) }
        }
    }

    /// Cells that touch a circle.
    pub fn round(&self, x: f32, y: f32, r: f32) -> impl Iterator<Item = usize> + use<> {
        let (across, down) = (self.across, self.cells.len() / self.across);
        let c = |v: f32, top: usize| ((v / CELL).max(0.0) as usize).min(top - 1);
        let (x0, x1, y0, y1) = (c(x - r, across), c(x + r, across), c(y - r, down), c(y + r, down));
        (y0..=y1).flat_map(move |j| (x0..=x1).map(move |i| j * across + i))
    }

    pub fn crowd(&self, cell: usize) -> &[u32] { &self.cells[cell] }

    /// Bodies whose edge is within a distance, with a little to spare for what moved in this step.
    pub fn near(&self, x: f32, y: f32, r: f32) -> Vec<usize> {
        let mut out = vec![];
        for c in self.round(x, y, r + 3.0) { for &a in &self.cells[c] { if let Some(b) = self.bodies.get(a as usize) { if !b.gone && b.far(x, y) - b.r <= r { out.push(a as usize) } } } }
        out
    }
    /// Those of them that somebody of a side can hurt.
    /// A point two metres off that is farther from a foe than here, straight back or to one side, and brings one no nearer to
    /// others.
    pub fn room_behind(&self, a: usize, from: [f32; 2]) -> Option<[f32; 2]> {
        let b = &self.bodies[a];
        let l = dist(b.x, b.y, from[0], from[1]).max(0.1);
        let (dx, dy) = ((b.x - from[0]) / l, (b.y - from[1]) / l);
        let near: Vec<[f32; 2]> = self.near(b.x, b.y, 9.0).into_iter().map(|i| &self.bodies[i]).filter(|q| q.alive() && q.side != b.side).map(|q| [q.x, q.y]).collect();
        let worst = |x: f32, y: f32| near.iter().map(|q| dist(q[0], q[1], x, y)).fold(9.0f32, f32::min);
        let here = worst(b.x, b.y);
        [0.0f32, 0.6, -0.6, 1.1, -1.1].iter().filter_map(|t| {
            let (s, c) = t.sin_cos();
            let to = [b.x + (dx * c - dy * s) * 2.0, b.y + (dx * s + dy * c) * 2.0];
            let free = self.ways.line([b.x, b.y], to, crate::path::size(crate::BODY)) && !self.map.portals.iter().any(|p| { let g = p.area; to[0] > g[0] - 1.0 && to[0] < g[0] + g[2] + 1.0 && to[1] > g[1] - 1.0 && to[1] < g[1] + g[3] + 1.0 });
            (free && worst(to[0], to[1]) > here + 0.3).then(|| (worst(to[0], to[1]), to))
        }).max_by(|a, b| a.0.total_cmp(&b.0)).map(|m| m.1)
    }

    pub fn foes(&self, side: Side, x: f32, y: f32, r: f32) -> Vec<usize> {
        let mut list = self.near(x, y, r);
        list.retain(|&a| { let b = &self.bodies[a]; b.side != side && b.alive() && b.spared <= self.now && !(b.side == Side::People && self.safe(b.x, b.y)) });
        list
    }
    pub fn friends(&self, side: Side, x: f32, y: f32, r: f32) -> Vec<usize> { let mut list = self.near(x, y, r); list.retain(|&a| self.bodies[a].side == side && self.bodies[a].alive()); list }

    /// What every body goes through, whoever moves it.
    fn live(&mut self, a: usize) {
        let now = self.now;
        let b = &mut self.bodies[a];
        match b.doing {
            Doing::Dead => { b.ends -= STEP; if b.ends <= 0.0 { b.gone = true } return }
            Doing::Down => { let before = b.ends; b.ends -= STEP; if b.ends <= 0.0 && before > 0.0 && let Some(key) = b.key { self.events.push(Event::Home { key }) } return }
            _ => {}
        }
        if self.still(a) { return }
        let b = &mut self.bodies[a];
        if b.person() && b.doing == Doing::Run && now.wrapping_sub(b.stepped) > 3 { b.doing = Doing::Stand }
        b.clings.pass();
        b.calm = b.calm.saturating_add(1);
        let c = &b.clings;
        let life = b.nums.life_regen + c.power(Effect::Regen) + if b.calm > PEACE { c.power(Effect::Fed) } else { 0.0 };
        if b.life < b.top && life > 0.0 { b.life = (b.life + life * STEP).min(b.top) }
        if b.robot && !self.hold { b.charge = (b.charge - DRAIN * STEP).max(0.0) } else if b.charge < b.full && (!b.robot || b.broke) { b.charge = (b.charge + b.nums.charge_regen * STEP).min(b.full) }
        if b.clings.has(Effect::Stun) {
            b.ray = None;
            if b.deed.as_ref().is_some_and(|d| d.stage != Stage::Slide) { b.deed = None }
            if !matches!(b.doing, Doing::Stand) { b.doing = Doing::Stand }
        }
        if (now + b.id) % (TICKS / 2) == 0 && b.clings.wounds().next().is_some() { self.fester(a) }
        if !self.bodies[a].alive() { return }
        if self.bodies[a].slide.is_some() { self.slide(a) }
        if self.bodies[a].ray.is_some() { self.shine(a) }
        if self.bodies[a].deed.is_some() { self.act_on(a) }
    }

    /// Wounds of half a second.
    fn fester(&mut self, a: usize) {
        let list: Vec<_> = self.bodies[a].clings.wounds().copied().collect();
        for (effect, harm) in [(Effect::Burn, DamageKind::Fire), (Effect::Poison, DamageKind::Toxin), (Effect::Bleed, DamageKind::Pierce)] {
            let mut most: Option<(Eid, Option<Key>, f32)> = None;
            let mut sum = 0.0;
            for s in list.iter().filter(|s| s.effect == effect) { sum += s.power; if most.is_none_or(|m| s.power > m.2) { most = Some((s.by, s.key, s.power)) } }
            let (Some((by, key, _)), b) = (most, &self.bodies[a]) else { continue };
            let resist = if harm == DamageKind::Pierce { 0.0 } else { b.nums.resist[harm as usize] };
            let worse = if effect == Effect::Bleed && b.family == Family::Beast && !b.person() { 1.5 } else { 1.0 };
            let guard = 1.0 - b.clings.power(Effect::Guard).min(1.0);
            if b.alive() {
                let amount = sum * 0.5 * worse * (1.0 - resist) * guard;
                #[cfg(test)]
                self.ledger.push((by, self.bodies[a].id, None, amount));
                self.wound(a, amount, harm, false, by, key)
            }
        }
    }

    /// Walks a person one step. Returns whether they moved.
    pub fn walk(&mut self, a: usize, dx: f32, dy: f32) -> bool {
        let b = &self.bodies[a];
        if b.stuck() { return false }
        let long = b.stride(true) * if self.map.heavy(b.x, b.y) { MIRE } else { 1.0 };
        let (x, y) = self.map.walk(b.x, b.y, dx * long, dy * long, BODY);
        let b = &mut self.bodies[a];
        let moved = x != b.x || y != b.y;
        (b.x, b.y, b.face, b.doing, b.stepped) = (x, y, facing(dx, dy), Doing::Run, self.now);
        moved
    }

    /// Moves a creature by itself, or through the air.
    pub fn shift(&mut self, a: usize, dx: f32, dy: f32) -> f32 {
        let b = &self.bodies[a];
        let (x, y) = if b.flies {
            let ok = |x: f32, y: f32| x > 1.0 && y > 1.0 && x < self.map.w as f32 - 1.0 && y < self.map.h as f32 - 1.0 && (self.map.walkable(x, y) || self.map.clear(x, y));
            if ok(b.x + dx, b.y + dy) { (b.x + dx, b.y + dy) } else if ok(b.x + dx, b.y) { (b.x + dx, b.y) } else if ok(b.x, b.y + dy) { (b.x, b.y + dy) } else { (b.x, b.y) }
        } else { self.map.walk(b.x, b.y, dx, dy, b.foot) };
        // Whoever hunts stays outside of a safe place.
        if b.side == Side::Wild && b.mind.as_ref().is_some_and(|m| m.mood == crate::mind::Mood::Hunt) && self.safe(x, y) && !self.safe(b.x, b.y) { return 0.0 }
        let moved = b.far(x, y);
        (self.bodies[a].x, self.bodies[a].y) = (x, y);
        moved
    }

    /// Keeps creatures apart from each other and from people.
    fn part(&mut self) {
        for a in 0..self.bodies.len() {
            let b = &self.bodies[a];
            if b.mind.is_none() || !b.alive() || b.slide.as_ref().is_some_and(|s| s.dash) || b.nums.pace[1] == 0.0 || self.still(a) { continue }
            let (mut px, mut py) = (0.0f32, 0.0f32);
            for c in self.round(b.x, b.y, b.r + 2.2) {
                for &o in &self.cells[c] {
                    let o = o as usize;
                    if o == a { continue }
                    let Some(q) = self.bodies.get(o) else { continue };
                    if !q.alive() || q.flies != b.flies { continue }
                    let room = (b.r + q.r) * if q.person() { 0.95 } else { 1.0 };
                    let (dx, dy) = (b.x - q.x, b.y - q.y);
                    let d2 = dx * dx + dy * dy;
                    if d2 >= room * room { continue }
                    let d = d2.sqrt();
                    // The heavier one gives way less, and a person never does.
                    let share = if q.person() || q.nums.pace[1] == 0.0 { 1.0 } else { q.r / (q.r + b.r) };
                    let (ux, uy) = if d > 0.01 { (dx / d, dy / d) } else { let t = b.id as f32 * 2.4; (t.cos(), t.sin()) };
                    px += ux * (room - d) * share;
                    py += uy * (room - d) * share;
                }
            }
            let long = px.hypot(py);
            if long < 0.004 { continue }
            let most = long.min(0.22) / long;
            self.shift(a, px * most, py * most);
        }
    }

    /// Nodes that fill up again and things that lay too long.
    fn refresh(&mut self) {
        let now = self.now;
        let mut moved = false;
        for t in &mut self.things {
            match &mut t.what {
                What::Node { node, left, back, .. } if *back > 0 && *back <= now => { (*left, *back) = (node.get().charges.max(1), 0); t.remade = now }
                What::Loot { ends, .. } if *ends <= now => { t.gone = true; moved = true }
                What::Loot { free, .. } if *free > 0 && *free <= now => { *free = 0; t.remade = now }
                _ => {}
            }
        }
        if moved { self.tidy() }
    }
    pub fn tidy(&mut self) { self.things.retain(|t| !t.gone); self.sorted = false; self.sort() }

    fn sweep(&mut self) {
        if !self.bodies.iter().any(|b| b.gone) { return }
        let mut a = 0;
        while a < self.bodies.len() {
            if !self.bodies[a].gone { a += 1; continue }
            self.index.remove(&self.bodies[a].id);
            self.bodies.swap_remove(a);
            if let Some(b) = self.bodies.get(a) { self.index.insert(b.id, a); }
        }
        self.sort();
    }

    /// Takes a body out at once.
    pub fn remove(&mut self, id: Eid) { if let Some(a) = self.find(id) { self.bodies[a].gone = true; self.sweep() } }

    // Falling and rising.

    /// Takes life. The blow has been counted already.
    pub fn wound(&mut self, a: usize, amount: f32, harm: DamageKind, crit: bool, by: Eid, key: Option<Key>) {
        let now = self.now;
        let b = &mut self.bodies[a];
        if !b.alive() || b.spared > now { return }
        let through = b.clings.absorb(amount);
        let stopped = amount <= 0.0 || through < amount * 0.5;
        // A blow that tells a number takes at least one.
        let real = if through <= 0.0 { 0.0 } else { through.max(1.0).min(b.life) };
        b.life -= real;
        if b.calm > 15 * TICKS { b.bane = None }
        b.calm = 0;
        let (x, y, who, mine) = (b.x, b.y, b.id, b.key);
        self.say(x, y, News::Hit { who, by: Some(by), amount: real.round() as i32, kind: harm, crit, stopped });
        if let Some(key) = mine { self.events.push(Event::Strain { key, hurt: true }) }
        self.resent(a, by, key, real);
        // A cloud may outlast who made it: then it was the last one who struck.
        if mine.is_some() && let Some(m) = self.find(by).and_then(|i| self.bodies[i].mind.as_ref()) { let who = (m.named.clone().unwrap_or_else(|| m.kind.get().name.clone()), m.named.is_some()); self.bodies[a].bane = Some(who) }
        if self.bodies[a].life < 0.5 { self.topple(a) }
    }
    /// Where one is out of here soonest: the way to a hold, or any other way.
    pub fn gate(&self, at: [f32; 2]) -> [f32; 2] {
        let mid = |p: &rules::map::Portal| [p.area[0] + p.area[2] / 2.0, p.area[1] + p.area[3] / 2.0];
        self.map.portals.iter().min_by(|p, q| { let far = |p: &rules::map::Portal| { let m = mid(p); (m[0] - at[0]).hypot(m[1] - at[1]) + if p.to.get().kind == MapKind::Hold { 0.0 } else { 1e4 } }; far(p).total_cmp(&far(q)) }).map_or(self.map.start, mid)
    }
    /// Words for where something is: near a place that has a name, if there is one.
    pub fn whereabouts(&self, x: f32, y: f32) -> Option<String> {
        let far = |p: &rules::map::Place| { let [u, v, w, h] = p.area; (u - x).max(x - u - w).max(0.0).hypot((v - y).max(y - v - h).max(0.0)) };
        let p = self.map.places.iter().filter(|p| !p.label.is_empty() && far(p) < 40.0).min_by(|p, q| far(p).total_cmp(&far(q)))?;
        Some(format!("near {}", p.label.strip_prefix("The ").map_or(p.label.clone(), |l| format!("the {l}"))))
    }

    pub fn topple(&mut self, a: usize) {
        let b = &mut self.bodies[a];
        if !b.alive() { return }
        (b.life, b.deed, b.slide, b.ray) = (0.0, None, None, None);
        let (x, y, who) = (b.x, b.y, b.id);
        if let Some(key) = b.key {
            b.clings.clear(|e| matches!(e, Effect::Fed | Effect::Warm));
            (b.doing, b.ends) = (Doing::Down, DOWN);
            self.events.push(Event::Fell { key });
        } else {
            b.clings.clear(|_| false);
            (b.doing, b.ends) = (Doing::Dead, LIES);
            let m = b.mind.as_mut().unwrap();
            let (den, by) = (m.den.take(), std::mem::take(&mut m.hurt));
            if !m.called { self.events.push(Event::Slain { monster: m.kind, level: b.level, named: m.named.is_some(), boss: b.boss, x, y, by }) }
            if let Some(d) = den { self.grieve(d) }
        }
        self.say(x, y, News::Dies { who });
        for b in &mut self.bodies { if let Some(m) = &mut b.mind { m.forgive(who) } }
    }

    /// Gets somebody up with a share of their life.
    pub fn raise(&mut self, a: usize, share: f32, by: Option<Key>) -> bool {
        let b = &mut self.bodies[a];
        if b.doing != Doing::Down || b.ends <= 0.0 { return false }
        (b.doing, b.life) = (Doing::Stand, (b.top * share).max(1.0));
        let (who, x, y) = (b.id, b.x, b.y);
        b.clings.add(crate::body::Stuck { effect: Effect::Guard, power: 0.5, left: 3.0, by: who, key: None }, false);
        if let Some(key) = b.key { self.events.push(Event::Risen { key, by }) }
        self.say(x, y, News::Rises { who });
        true
    }

    pub fn blow(&self, a: usize, skill: rules::content::SkillId, rank: u8, reach: Option<f32>) -> Blow {
        let b = &self.bodies[a];
        let fury = (1.0 + b.clings.power(Effect::Fury)) * (1.0 - b.clings.power(Effect::Weak));
        let mut nums = b.nums.clone();
        nums.might *= fury;
        // Skills count in seconds of the weapon, the free strike in blows. Wounds always count in seconds.
        let beat = if b.person() && reach.is_some() { nums.speed } else { 1.0 };
        if b.person() && reach.is_none() { nums.damage = nums.damage.map(|d| d * b.nums.speed) }
        let key = b.key.or_else(|| b.mind.as_ref().and_then(|m| m.owner).and_then(|o| o.1));
        Blow { by: b.id, key, side: b.side, skill, level: b.level, rank: rank.max(1), nums, person: b.person(), reach, beat }
    }
}

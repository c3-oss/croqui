//! What each client hears: only what is near it, and only what changed.

use crate::Key;
use crate::body::Side;
use crate::zone::{What, Zone};
use rules::content::Quality;
use rules::wire::{Doing, Down, Eid, Frame, Intro, News, Now, Seen};
use rules::{TICKS, dist};

/// Metres at which something comes into view, and at which it is lost.
pub const VIEW: f32 = 24.0;
const LOST: f32 = 27.0;

pub struct Viewer {
    pub key: Key,
    pub eid: Eid,
    /// In order.
    known: Vec<Eid>,
    fields: Vec<u32>,
    /// Last step that was walked.
    pub ack: u32,
    last: Option<(u32, Now)>,
    told: u32,
    pub mates: Vec<Key>,
    /// Npcs that are not there for this character, and ways that are shut.
    pub hidden: Vec<Eid>,
    pub shut: Vec<Eid>,
    /// To be introduced again.
    pub redo: Vec<Eid>,
}

impl Viewer {
    pub fn new(key: Key, eid: Eid) -> Viewer { Viewer { key, eid, known: vec![], fields: vec![], ack: 0, last: None, told: 0, mates: vec![], hidden: vec![], shut: vec![], redo: vec![] } }
    /// The next frame tells everything.
    pub fn renew(&mut self) { self.known.clear(); self.fields.clear(); self.last = None }
}

impl Zone {
    fn introduce(&self, a: usize, v: &Viewer) -> Option<Box<Intro>> {
        let b = &self.bodies[a];
        if let (Some(c), Some(key)) = (&b.card, b.key) { return Some(Box::new(Intro::Player { name: c.name.clone(), class: c.class, body: c.body, level: b.level, crew: v.mates.contains(&key), agent: c.agent, of: c.of.clone() })) }
        let m = b.mind.as_ref()?;
        if b.side == Side::People && let Some((owner, _)) = m.owner {
            let of = self.find(owner).and_then(|o| self.bodies[o].card.as_ref()).map(|c| c.name.clone()).unwrap_or_default();
            return Some(Box::new(Intro::Helper { kind: m.kind, level: b.level, of }));
        }
        Some(Box::new(Intro::Monster { kind: m.kind, level: b.level, named: m.named.clone(), boss: b.boss }))
    }

    fn present(&self, t: usize, v: &Viewer) -> Option<Box<Intro>> {
        let t = &self.things[t];
        Some(Box::new(match &t.what {
            What::Npc { npc, .. } => Intro::Npc { npc: *npc },
            What::Node { node, look, left, .. } => Intro::Node { node: *node, look: *look, left: *left },
            What::Station { station } => Intro::Station { station: *station },
            What::Portal { index } => Intro::Portal { to: self.map.portals[*index].to, open: !v.shut.contains(&t.id) },
            What::Loot { thing: Some(s), .. } => Intro::Loot { item: Some(s.item), quality: s.quality, name: s.name(), count: s.count, cells: 0 },
            What::Loot { thing: None, cells, .. } => Intro::Loot { item: None, quality: Quality::Plain, name: if *cells == 1 { "1 cell".into() } else { format!("{cells} cells") }, count: 1, cells: *cells },
        }))
    }

    /// Whether somebody may see and take a thing now.
    pub fn may_see(&self, t: usize, key: Key, hidden: &[Eid]) -> bool {
        let t = &self.things[t];
        match &t.what { What::Loot { owner: Some(o), free, .. } => *o == key || *free == 0, What::Npc { .. } => !hidden.contains(&t.id), _ => true }
    }

    pub fn state(&self, a: usize) -> Now {
        let b = &self.bodies[a];
        let rests = b.rests.iter().filter(|r| r.1 > self.now).map(|r| (r.0, (r.1 - self.now) as f32 / TICKS as f32)).collect();
        Now { x: b.x, y: b.y, life: b.life, charge: b.charge, rests, effects: b.clings.list(), down: (b.doing == Doing::Down).then_some(b.ends.max(0.0)), stuck: b.stuck() }
    }

    /// Frames and news for everybody who looks.
    pub fn frames(&mut self, out: &mut Vec<(Key, Down)>) {
        // What changes between two steps bears the number of the step before, whose frame may have gone out.
        let (now, before) = (self.now, self.framed);
        self.framed = now;
        for b in &mut self.bodies {
            let life = if b.life <= 0.0 { 0 } else { (b.share() * 255.0).round().max(1.0) as u8 };
            let shown = (b.x, b.y, b.face, b.doing, life, b.clings.bits);
            if shown != b.shown { (b.shown, b.changed) = (shown, now) }
        }
        let mut viewers = std::mem::take(&mut self.viewers);
        let news = std::mem::take(&mut self.news);
        for v in &mut viewers {
            let Some(me) = self.find(v.eid) else { continue };
            let (x, y) = (self.bodies[me].x, self.bodies[me].y);
            let mut frame = Frame { tick: now, ack: v.ack, me: self.state(me), seen: vec![], gone: vec![] };
            let mut view: Vec<Eid> = Vec::with_capacity(v.known.len() + 8);
            for c in self.round(x, y, LOST) {
                for &a in self.crowd(c) {
                    let b = &self.bodies[a as usize];
                    let d = b.far(x, y);
                    if d > LOST { continue }
                    let known = v.known.binary_search(&b.id).is_ok();
                    if !known && d > VIEW { continue }
                    view.push(b.id);
                    let anew = !known || b.remade >= before || v.redo.contains(&b.id);
                    if anew || b.changed == now {
                        let s = &b.shown;
                        frame.seen.push(Seen { id: b.id, x: s.0, y: s.1, face: s.2, doing: s.3, life: s.4, effects: s.5, intro: if anew { self.introduce(a as usize, v) } else { None } });
                    }
                }
                for &t in &self.shelf[c] {
                    let q = &self.things[t as usize];
                    if q.gone || dist(q.x, q.y, x, y) > LOST || !self.may_see(t as usize, v.key, &v.hidden) { continue }
                    view.push(q.id);
                    if v.known.binary_search(&q.id).is_err() || q.remade >= before || v.redo.contains(&q.id) {
                        let face = if let What::Npc { face, .. } = q.what { face } else { 0 };
                        frame.seen.push(Seen { id: q.id, x: q.x, y: q.y, face, doing: Doing::Stand, life: 255, effects: 0, intro: self.present(t as usize, v) });
                    }
                }
            }
            view.sort_unstable();
            frame.gone = v.known.iter().copied().filter(|k| view.binary_search(k).is_err()).collect();
            v.known = view;
            v.redo.clear();

            let mut told: Vec<News> = news.iter().filter(|n| dist(n.0, n.1, x, y) <= LOST).map(|n| n.2.clone()).collect();
            // Fields that are new to this one, whether they began now or before.
            let mut fields = vec![];
            let lies = self.grounds.iter().map(|g| (g.id, g.blow.skill, g.x, g.y, g.radius, g.left)).chain(self.snares.iter().map(|s| (s.id, s.blow.skill, s.x, s.y, s.trigger, s.left)));
            for (id, skill, fx, fy, radius, seconds) in lies {
                if dist(fx, fy, x, y) > LOST + radius { continue }
                fields.push(id);
                if !v.fields.contains(&id) { told.push(News::Field { id, skill, x: fx, y: fy, radius, seconds }) }
            }
            v.fields = fields;

            let same = v.last.as_ref().is_some_and(|l| l.0 == frame.ack && l.1 == frame.me);
            if !same || !frame.seen.is_empty() || !frame.gone.is_empty() || now - v.told >= TICKS {
                (v.last, v.told) = (Some((frame.ack, frame.me.clone())), now);
                out.push((v.key, Down::Frame(frame)));
            }
            if !told.is_empty() { out.push((v.key, Down::News(told))) }
        }
        self.viewers = viewers;
    }
}

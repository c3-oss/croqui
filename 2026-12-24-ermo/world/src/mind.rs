//! What creatures want: whom they hunt, how each kind moves, and when they strike.

use crate::Key;
use crate::body::{Body, Side, Stage};
use crate::cast::{hostile, tempo};
use crate::path::size;
use crate::zone::Zone;
use rules::chance::Dice;
use rules::content::{Act, Aim, Brain, Effect, Family, MonsterId, Trick, Who};
use rules::wire::{Doing, Eid, News};
use rules::{STEP, TICKS, ahead, dist, facing};
use std::f32::consts::TAU;

const LEASH: f32 = 28.0;
/// How far from home it runs after somebody while neither has hurt the other for a while.
const CHASE: f32 = 18.0;
const WHILE: u32 = 4 * TICKS;
/// The hall of a boss that fights: whoever lives outside of it stays out.
const HALL: f32 = 18.0;
/// How far from its lair a boss follows somebody, and where it turns back while it still fights.
const LEASH_BOSS: f32 = 24.0;
const DRAWN: f32 = 16.0;
/// How far a calm boss notices somebody: whoever comes nearer begins the fight.
const COURT: f32 = 14.0;
/// Steps for which one who keeps away steps back.
const BACK: u32 = 6 * TICKS / 5;
/// With so many after somebody, others notice them only within this share of their sight.
const CROWDED: (usize, f32) = (3, 0.4);
/// So many aim at one person from further than so many meters at the same moment. The others wait for their turn.
const AIMING: (usize, f32) = (2, 3.0);
/// The share of life below which an ordinary creature calls others.
const CALLS: f32 = 0.6;
/// One in so many has a name.
const NAMED: f32 = 1.0 / 25.0;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Mood { Calm, Hunt, Return }

/// Something that goes on for longer than a thought.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Plan { None, /** Goes in to strike. */ In { until: u32 }, /** Goes to a point and thinks again there. */ To { at: [f32; 2], until: u32 } }

pub struct Mind {
    pub kind: MonsterId,
    pub home: [f32; 2],
    pub den: Option<(usize, usize)>,
    pub named: Option<String>,
    /// Called by somebody: it gives nothing when it falls, and calls nobody.
    pub called: bool,
    pub hacked: bool,
    pub owner: Option<(Eid, Option<Key>)>,
    /// Step at which it goes away or goes back. Zero is never.
    pub ends: u32,
    pub target: Option<Eid>,
    pub mood: Mood,
    threat: Vec<(Eid, f32)>,
    /// What each person did to it.
    pub hurt: Vec<(Key, f32)>,
    next: u32,
    breath: u32,
    go: Option<[f32; 2]>,
    run: bool,
    way: Vec<[f32; 2]>,
    lead: ([f32; 2], u32),
    plan: Plan,
    /// Which way round it goes.
    turn: f32,
    unseen: u32,
    stuck: u32,
    phase: usize,
    last: Option<rules::content::SkillId>,
    /// People that a boss counts for in life and blows.
    crowd: f32,
    /// Until then it does not step back.
    brave: u32,
}

impl Mind {
    pub fn new(kind: MonsterId, home: [f32; 2], now: u32, dice: &mut Dice) -> Mind {
        Mind {
            kind, home, den: None, named: None, called: false, hacked: false, owner: None, ends: 0, target: None, mood: Mood::Calm, threat: vec![], hurt: vec![], next: now + dice.below(10) as u32, breath: 0, go: None, run: false,
            way: vec![], lead: ([0.0; 2], 0), plan: Plan::None, turn: if dice.roll() < 0.5 { 1.0 } else { -1.0 }, unseen: 0, stuck: 0, phase: 0, last: None, crowd: 1.0, brave: 0,
        }
    }
    #[cfg(test)]
    pub fn sleep(&mut self) { (self.next, self.breath) = (u32::MAX, u32::MAX) }
    pub fn busy(&self) -> bool { self.mood != Mood::Calm || self.owner.is_some() }
    pub fn threaten(&mut self, who: Eid, key: Option<Key>, amount: f32) {
        match self.threat.iter_mut().find(|t| t.0 == who) { Some(t) => t.1 += amount, None => self.threat.push((who, amount)) }
        if let Some(key) = key { match self.hurt.iter_mut().find(|h| h.0 == key) { Some(h) => h.1 += amount, None => self.hurt.push((key, amount)) } }
        if self.mood == Mood::Calm { self.mood = Mood::Hunt }
    }
    pub fn forgive(&mut self, who: Eid) { self.threat.retain(|t| t.0 != who); if self.target == Some(who) { self.target = None } }
    pub fn taunt(&mut self, who: Eid, key: Option<Key>) {
        let most = self.threat.iter().map(|t| t.1).fold(0.0, f32::max);
        self.forgive(who);
        self.threaten(who, key, most * 1.3 + 5.0);
        self.target = Some(who);
        self.next = 0;
    }
    pub fn forget(&mut self) { (self.mood, self.target, self.plan, self.go, self.phase, self.unseen) = (Mood::Calm, None, Plan::None, None, 0, 0); self.threat.clear(); self.hurt.clear(); self.way.clear() }
    pub fn serve(&mut self, who: Eid, key: Option<Key>, ends: u32, hacked: bool) { self.forget(); (self.owner, self.ends, self.hacked) = (Some((who, key)), ends, hacked) }
}

/// Life and blows of a boss before so many people.
fn company(people: f32) -> (f32, f32) { (1.0 + 0.75 * (people - 1.0).max(0.0), 1.0 + 0.65 * (people - 1.0).max(0.0).sqrt()) }

impl Body {
    /// Whole again, and as strong as before anybody came.
    pub fn renew(&mut self) {
        let Some(m) = &mut self.mind else { return };
        if self.boss {
            (self.top, self.nums.might, m.crowd) = (rules::numbers::grown(m.kind.get().life, self.level), rules::numbers::grown(1.0, self.level), 1.0);
            self.clings.clear(|_| false);
        }
        self.life = self.top;
        m.last = None;
        m.forget();
    }
}

fn helps(acts: &[Act]) -> bool { !hostile(acts) && acts.iter().any(|a| matches!(a, Act::Heal { amount, who: Who::Friends, .. } if *amount > 0.0)) }

impl Zone {
    /// Gives a new creature a name now and then.
    pub fn name(&mut self, a: usize) {
        let m = self.bodies[a].mind.as_ref().unwrap().kind.get();
        if self.bodies[a].level < 2 || matches!(m.brain, Brain::Swarm | Brain::Boss) || self.dice.roll() >= NAMED { return }
        self.crown(a);
    }
    pub fn crown(&mut self, a: usize) {
        let family = self.bodies[a].family;
        let d = &mut self.dice;
        let name = match family {
            Family::Person => format!("{} {}", d.pick(&["Harlan", "Yusuf", "Greta", "Tomas", "Ilse", "Marek", "Oona", "Piers", "Salma", "Viktor", "Ruth", "Emeka"]), d.pick(&["Dray", "Kessel", "Amadi", "Boyle", "Strand", "Lindqvist", "Moreau", "Tan", "Whitlock", "Osei", "Varga", "Crane"])),
            Family::Stale => format!("{} {}-{}", d.pick(&["Unit", "Asset", "Lot", "Route"]), 2 + d.below(97), 100 + d.below(900)),
            Family::Beast => d.pick(&["Old Threepence", "Doorstep", "The Widow's Dog", "Nine Lives Left", "Sunday", "Bad Penny", "Limps", "Whistle", "Grandfather", "The Quiet One"]).to_string(),
            Family::Glass => d.pick(&["Chandelier", "The Bride", "First Frost", "Cathedral", "Good Morning", "The Neighbor", "Sings at Night", "Windowpane"]).to_string(),
        };
        let gift = [(Effect::Haste, 0.2), (Effect::Guard, 0.2), (Effect::Fury, 0.2), (Effect::Regen, 0.01)][d.below(4)];
        let b = &mut self.bodies[a];
        (b.top, b.life) = (b.top * 3.0, b.top * 3.0);
        b.nums.might *= 1.25;
        let power = if gift.0 == Effect::Regen { gift.1 * b.top } else { gift.1 };
        b.clings.add(crate::body::Stuck { effect: gift.0, power, left: 1e7, by: b.id, key: None }, false);
        b.remade = self.now;
        b.mind.as_mut().unwrap().named = Some(name);
    }

    /// Somebody was hurt or hindered by somebody.
    pub fn resent(&mut self, t: usize, by: Eid, key: Option<Key>, amount: f32) {
        let who = self.bodies[t].id;
        if by == who { return }
        if self.bodies[t].side == Side::People { let b = &mut self.bodies[t]; if b.person() && b.prey.is_none() { b.prey = Some(by) } }
        if let Some(i) = self.find(by) { if self.bodies[i].side != self.bodies[t].side { self.bodies[i].prey = Some(who) } else { return } }
        let Some(m) = &mut self.bodies[t].mind else { return };
        let calm = m.mood != Mood::Hunt;
        m.threaten(by, key, amount.max(1.0));
        m.unseen = 0;
        if calm && self.find(by).is_some() { self.notice(t, by, true) }
    }

    /// Those who fight near a healer turn to the healer a little.
    pub fn envy(&mut self, x: f32, y: f32, by: Eid, key: Option<Key>, amount: f32) {
        let list: Vec<usize> = self.near(x, y, 15.0).into_iter().filter(|&i| { let b = &self.bodies[i]; b.side == Side::Wild && b.alive() && b.mind.as_ref().is_some_and(|m| m.mood == Mood::Hunt) }).collect();
        let part = amount / list.len().max(1) as f32;
        for i in list { self.bodies[i].mind.as_mut().unwrap().threaten(by, None, part); if let Some(k) = key { let m = self.bodies[i].mind.as_mut().unwrap(); if !m.hurt.iter().any(|h| h.0 == k) { m.hurt.push((k, part)) } } }
    }

    /// A creature begins to hunt, tells its pack and may say so.
    pub fn notice(&mut self, a: usize, foe: Eid, tell: bool) {
        let now = self.now;
        let wait = self.dice.between(0.2, 0.6);
        let b = &mut self.bodies[a];
        b.clings.end(Effect::Hidden);
        let (x, y, who, side) = (b.x, b.y, b.id, b.side);
        let m = b.mind.as_mut().unwrap();
        m.threaten(foe, None, 1.0);
        (m.mood, m.next, m.plan, m.unseen, m.go) = (Mood::Hunt, now, Plan::None, 0, None);
        if m.target.is_none() { m.target = Some(foe) }
        m.breath = m.breath.max(now + (wait * TICKS as f32) as u32);
        let (den, kind) = (m.den, m.kind.get());
        // An attendant always has something to say, the others now and then, and never two at once.
        let polite = kind.id == "attendant";
        let mut lines: Vec<&str> = kind.lines.iter().map(String::as_str).collect();
        if polite { lines.extend(crate::voices::attendants()) }
        if !lines.is_empty() && now - self.spoke > 5 * TICKS && (polite || self.dice.roll() < 0.34 || self.bodies[a].boss) {
            self.spoke = now;
            let text = self.dice.pick(&lines).to_string();
            self.say(x, y, News::Line { who, text });
        }
        if !tell { return }
        for i in self.near(x, y, 9.0) {
            let b = &self.bodies[i];
            if i != a && b.side == side && b.alive() && den.is_some() && b.mind.as_ref().is_some_and(|m| m.den == den && m.mood == Mood::Calm) { self.notice(i, foe, false) }
        }
    }

    /// Whether a boss fights where somebody stands, and this creature neither lives there nor was called. Who was wounded
    /// from in there may come: nobody shoots out of a hall for nothing.
    fn barred(&self, a: usize, t: usize) -> bool {
        let (b, q) = (&self.bodies[a], &self.bodies[t]);
        let Some(m) = b.mind.as_ref().filter(|m| !b.boss && !m.called && b.side == Side::Wild && b.life >= b.top * 0.99) else { return false };
        self.bodies.iter().any(|o| o.boss && o.alive() && o.mind.as_ref().is_some_and(|l| l.mood == Mood::Hunt && q.far(l.home[0], l.home[1]) < HALL && dist(l.home[0], l.home[1], m.home[0], m.home[1]) > HALL))
    }

    /// How many are after somebody.
    fn hunters(&self, t: usize) -> usize {
        let q = &self.bodies[t];
        self.near(q.x, q.y, 20.0).into_iter().filter(|&i| { let b = &self.bodies[i]; b.side != q.side && b.alive() && b.mind.as_ref().is_some_and(|m| m.mood == Mood::Hunt && m.target == Some(q.id)) }).count()
    }

    /// The nearest foe that a creature can see.
    fn look(&self, a: usize) -> Option<Eid> {
        let b = &self.bodies[a];
        let m = b.mind.as_ref().unwrap().kind.get();
        let sight = if m.brain == Brain::Ambush && b.side == Side::Wild && b.mind.as_ref().unwrap().mood == Mood::Calm { m.sight.min(6.0) } else { m.sight } * if b.clings.has(Effect::Dark) { 0.4 } else { 1.0 };
        let (fx, fy) = ahead(b.face);
        self.foes(b.side, b.x, b.y, sight * 1.25).into_iter().filter_map(|i| {
            let q = &self.bodies[i];
            let d = q.far(b.x, b.y);
            let mut far = sight;
            if q.clings.has(Effect::Hidden) { far = 1.5 }
            if q.clings.has(Effect::Dark) || q.person() && q.nums.light < 3.0 { far *= 0.5 } else if q.nums.light > 10.0 { far *= 1.25 }
            if (q.x - b.x) * fx + (q.y - b.y) * fy < -0.2 * d && b.mind.as_ref().unwrap().mood == Mood::Calm { far *= 0.5 }
            if b.boss && b.mind.as_ref().unwrap().mood == Mood::Calm { far = far.min(COURT) }
            // Who has enough to do already is left alone unless they come close.
            if d <= far && d > far * CROWDED.1 && b.side == Side::Wild && !b.boss && b.mind.as_ref().unwrap().mood == Mood::Calm && self.hunters(i) >= CROWDED.0 { return None }
            (d <= far.max(1.5) && self.map.sees(b.x, b.y, q.x, q.y) && !self.barred(a, i)).then_some((d, q.id))
        }).min_by(|a, b| a.0.total_cmp(&b.0)).map(|t| t.1)
    }

    /// One step of a creature that is awake.
    pub fn mind(&mut self, a: usize) {
        let now = self.now;
        let b = &self.bodies[a];
        let m = b.mind.as_ref().unwrap();
        if m.ends > 0 && now >= m.ends { return self.dismiss(a) }
        if b.slide.is_some() || b.ray.is_some() || b.clings.has(Effect::Stun) { return }
        if let Some(d) = &b.deed {
            // A flying one moves over its mark while it takes aim.
            if b.flies && d.stage == Stage::Windup && d.skill.get().aim == Aim::Point && d.left > STEP {
                let f = STEP / d.left;
                let (dx, dy) = ((d.aim[0] - b.x) * f, (d.aim[1] - b.y) * f);
                self.shift(a, dx, dy);
            }
            return;
        }
        if now >= m.next { self.think(a) }
        self.tread(a);
    }

    /// The time of a helper is over.
    fn dismiss(&mut self, a: usize) {
        let now = self.now;
        let b = &mut self.bodies[a];
        let (x, y, id) = (b.x, b.y, b.id);
        let m = b.mind.as_mut().unwrap();
        if !m.hacked { b.gone = true; self.say(x, y, News::Burst { look: "smoke".into(), x, y, size: 1.0 }); return }
        let was = m.owner.take();
        m.forget();
        (m.ends, m.hacked) = (0, false);
        (b.side, b.remade, b.deed, b.ray, b.doing) = (Side::Wild, now, None, None, Doing::Stand);
        b.clings.end(Effect::Hacked);
        for b in &mut self.bodies { if let Some(m) = &mut b.mind { m.forgive(id) } }
        if let Some((owner, _)) = was && self.find(owner).is_some() { self.notice(a, owner, false) }
    }

    /// Moves towards where it wants to be.
    fn tread(&mut self, a: usize) {
        let b = &self.bodies[a];
        let m = b.mind.as_ref().unwrap();
        let Some(go) = m.go else {
            if matches!(b.doing, Doing::Walk | Doing::Run) { self.bodies[a].doing = Doing::Stand }
            return;
        };
        let run = m.run;
        let long = b.stride(run);
        let d = b.far(go[0], go[1]);
        if d < 0.05 || long <= 0.0 { let b = &mut self.bodies[a]; b.mind.as_mut().unwrap().go = None; if matches!(b.doing, Doing::Walk | Doing::Run) { b.doing = Doing::Stand } return }
        let step = long.min(d);
        let (dx, dy) = ((go[0] - b.x) / d * step, (go[1] - b.y) / d * step);
        let moved = self.shift(a, dx, dy);
        let b = &mut self.bodies[a];
        b.face = facing(dx, dy);
        b.doing = if run { Doing::Run } else { Doing::Walk };
        let m = b.mind.as_mut().unwrap();
        if moved < step * 0.3 { m.stuck += 1; if m.stuck % 4 == 0 { m.next = 0 } } else { m.stuck = m.stuck.saturating_sub(1) }
        if step >= d { m.go = None; m.next = m.next.min(self.now + 1) }
    }

    /// Sets the next point on the way to somewhere. False when there is no way.
    fn head(&mut self, a: usize, to: [f32; 2], who: Option<Eid>, run: bool) -> bool {
        let b = &self.bodies[a];
        let at = [b.x, b.y];
        let (flies, s) = (b.flies, size(b.foot));
        let go = if flies || self.ways.line(at, to, s) { Some(to) }
            else if let Some(p) = who.and_then(|w| self.ways.toward(w, to, at, s)) { Some(p) }
            else {
                let now = self.now;
                let m = self.bodies[a].mind.as_mut().unwrap();
                while m.way.first().is_some_and(|p| dist(p[0], p[1], at[0], at[1]) < 0.4) { m.way.remove(0); }
                if m.way.is_empty() || dist(m.lead.0[0], m.lead.0[1], to[0], to[1]) > 2.0 || now > m.lead.1 + 3 * TICKS {
                    if self.dice.roll() < 0.3 || m.way.is_empty() {
                        let (way, there) = self.ways.find(at, to, 0.6, s, 2500, false);
                        let m = self.bodies[a].mind.as_mut().unwrap();
                        (m.way, m.lead) = (way, (to, now));
                        if !there && m.way.is_empty() { m.go = None; return false }
                    }
                }
                self.bodies[a].mind.as_ref().unwrap().way.first().copied()
            };
        let m = self.bodies[a].mind.as_mut().unwrap();
        (m.go, m.run) = (go, run);
        go.is_some()
    }

    fn think(&mut self, a: usize) {
        let now = self.now;
        let b = &self.bodies[a];
        let m = b.mind.as_ref().unwrap();
        let k = m.kind.get();
        let (x, y, id) = (b.x, b.y, b.id);
        let (mood, lair) = (m.mood, m.home);
        if let Some((owner, _)) = m.owner { return self.assist(a, owner) }
        self.bodies[a].mind.as_mut().unwrap().next = now + if mood == Mood::Calm { 9 } else { 4 } + id % 2;
        match mood {
            Mood::Calm => {
                if let Some(foe) = self.look(a) { return self.notice(a, foe, true) }
                let b = &mut self.bodies[a];
                if b.life < b.top { b.life = (b.life + b.top * 0.02).min(b.top) }
                let m = b.mind.as_mut().unwrap();
                let far = dist(x, y, m.home[0], m.home[1]);
                if k.brain == Brain::Ambush && !m.called && far < 3.0 {
                    m.go = None;
                    if b.doing == Doing::Stand { b.doing = Doing::Rest }
                    if !b.clings.has(Effect::Hidden) { b.clings.add(crate::body::Stuck { effect: Effect::Hidden, power: 1.0, left: 1e7, by: id, key: None }, false); }
                    return;
                }
                if k.speed[0] <= 0.0 || m.go.is_some() { return }
                // It strolls now and then, and not far.
                if far > 7.0 { let home = m.home; self.head(a, home, None, false); }
                else if self.dice.roll() < 0.09 {
                    let (t, d, home) = (self.dice.between(0.0, TAU), self.dice.between(1.0, 5.0), self.bodies[a].mind.as_ref().unwrap().home);
                    let to = [home[0] + t.cos() * d, home[1] + t.sin() * d];
                    let b = &self.bodies[a];
                    if (b.flies || self.ways.line([x, y], to, size(b.foot))) && !self.safe(to[0], to[1]) { self.head(a, to, None, false); }
                }
            }
            Mood::Return => {
                let home = lair;
                let b = &mut self.bodies[a];
                b.life = (b.life + b.top * 0.08).min(b.top);
                let m = b.mind.as_mut().unwrap();
                let far = dist(x, y, home[0], home[1]);
                m.unseen += 1;
                if far < 2.0 || k.speed[1] <= 0.0 || m.unseen > 60 { return b.renew() }
                self.head(a, home, None, true);
            }
            Mood::Hunt => self.hunt(a),
        }
    }

    fn give_up(&mut self, a: usize) {
        let m = self.bodies[a].mind.as_mut().unwrap();
        m.forget();
        m.mood = Mood::Return;
    }

    /// Whom it goes for now.
    fn choose(&mut self, a: usize) -> Option<usize> {
        let b = &self.bodies[a];
        let (x, y, side, boss) = (b.x, b.y, b.side, b.boss);
        let m = b.mind.as_ref().unwrap();
        let brain = m.kind.get().brain;
        let held = b.clings.source(Effect::Taunted).filter(|_| b.clings.has(Effect::Taunted));
        let fair = |i: usize| { let q = &self.bodies[i]; q.alive() && !self.barred(a, i) && q.side != side && q.spared <= self.now && !self.safe(q.x, q.y) && !(q.clings.has(Effect::Hidden) && q.far(x, y) > 2.5) };
        if let Some(t) = held.and_then(|t| self.find(t)).filter(|&t| fair(t)) { return Some(t) }
        let mut best: Option<(f32, usize)> = None;
        let mut lost = vec![];
        for &(who, threat) in &m.threat {
            let Some(i) = self.find(who).filter(|&i| fair(i)) else { lost.push(who); continue };
            let q = &self.bodies[i];
            let d = q.far(x, y);
            if d > 40.0 { lost.push(who); continue }
            let mut score = (threat + 2.0) / (1.0 + d * 0.06);
            if m.target == Some(who) { score *= 1.25 }
            if brain == Brain::Pack && self.lonely(i) { score *= 2.0 }
            if brain == Brain::Stampede { score *= 1.0 + q.nums.light * 0.1 }
            if best.is_none_or(|b| score > b.0) { best = Some((score, i)) }
        }
        let m = self.bodies[a].mind.as_mut().unwrap();
        m.threat.retain(|t| !lost.contains(&t.0));
        // A boss remembers about five seconds.
        if boss { for t in &mut m.threat { t.1 *= 0.96 } }
        best.map(|b| b.1)
    }

    /// Far from friends who are there, or badly hurt.
    fn lonely(&self, t: usize) -> bool {
        let q = &self.bodies[t];
        if q.share() < 0.34 { return true }
        let others = self.near(q.x, q.y, 25.0).into_iter().filter(|&i| i != t && self.bodies[i].person() && self.bodies[i].alive()).map(|i| self.bodies[i].far(q.x, q.y)).fold(f32::MAX, f32::min);
        others > 6.0 && others < 100.0
    }

    fn hunt(&mut self, a: usize) {
        let now = self.now;
        let target = self.choose(a);
        let b = &self.bodies[a];
        let (x, y, boss) = (b.x, b.y, b.boss);
        let m = b.mind.as_ref().unwrap();
        let k = m.kind.get();
        let (home, away) = (m.home, dist(x, y, m.home[0], m.home[1]));
        if away > if boss { LEASH_BOSS + 6.0 } else if b.calm < WHILE { LEASH } else { CHASE } && !m.called { return self.give_up(a) }
        let Some(t) = target.or_else(|| self.look(a).and_then(|t| self.find(t))) else { return self.give_up(a) };
        let q = &self.bodies[t];
        let (tx, ty, who) = (q.x, q.y, q.id);
        let outside = boss && dist(tx, ty, home[0], home[1]) > LEASH_BOSS;
        let gap = (q.far(x, y) - q.r - b.r).max(0.0);
        let sees = self.map.sees(x, y, tx, ty);
        if boss { self.boss(a) }
        let m = self.bodies[a].mind.as_mut().unwrap();
        m.target = Some(who);
        // One that keeps its post does not wait for ever for somebody it cannot reach.
        let beyond = k.brain == Brain::Sentinel && gap > k.skills.iter().map(|t| t.far).fold(0.0, f32::max);
        // A boss does not forget a fight because somebody stands behind cover for a while.
        m.unseen = if outside { m.unseen + 8 } else if sees && !beyond { 0 } else { m.unseen + 1 };
        if m.unseen > if boss { 200 } else { 50 } { return self.give_up(a) }
        // One that was drawn away from its lair goes back, and whoever wants it has to come along.
        if boss && m.plan == Plan::None && away > DRAWN && k.speed[1] > 0.0 { m.plan = Plan::To { at: [home[0] + (x - home[0]) * 0.4, home[1] + (y - home[1]) * 0.4], until: now + 5 * TICKS } }
        if self.strike(a, t, gap, sees) { return }
        self.dance(a, k.brain, t, gap, sees);
        let b = &mut self.bodies[a];
        if b.mind.as_ref().unwrap().go.is_none() && b.deed.is_none() { b.face = facing(tx - b.x, ty - b.y) }
        let _ = now;
    }

    /// Phases of a boss, and its life in company.
    fn boss(&mut self, a: usize) {
        let now = self.now;
        let b = &self.bodies[a];
        let (x, y, who, share) = (b.x, b.y, b.id, b.share());
        let people = self.near(x, y, 28.0).into_iter().filter(|&i| self.bodies[i].person()).count() as f32;
        let m = b.mind.as_ref().unwrap();
        let k = m.kind.get();
        if people > m.crowd {
            let ((life, blows), (old_life, old_blows)) = (company(people), company(m.crowd));
            let b = &mut self.bodies[a];
            (b.top, b.life, b.nums.might) = (b.top * life / old_life, b.life * life / old_life, b.nums.might * blows / old_blows);
            b.mind.as_mut().unwrap().crowd = people;
        }
        let phase = self.bodies[a].mind.as_ref().unwrap().phase;
        let Some(p) = k.phases.get(phase).filter(|p| share < p.below) else { return };
        let m = self.bodies[a].mind.as_mut().unwrap();
        m.phase += 1;
        m.breath = now + TICKS;
        if !p.says.is_empty() { self.spoke = now; self.say(x, y, News::Line { who, text: p.says.clone() }) }
        self.say(x, y, News::Burst { look: "ring".into(), x, y, size: 4.0 });
        let blow = self.blow(a, k.skills[0].skill, 1, None);
        self.cling(a, &p.gives, &blow, 0.0);
    }

    /// Those of its group that are about the same prey.
    fn mates(&self, a: usize, who: Eid) -> Vec<usize> {
        let b = &self.bodies[a];
        let kind = b.kind();
        self.near(b.x, b.y, 14.0).into_iter().filter(|&i| i != a && self.bodies[i].kind() == kind && self.bodies[i].alive() && self.bodies[i].mind.as_ref().is_some_and(|m| m.target == Some(who))).collect()
    }

    /// Uses a skill when there is one to use.
    fn strike(&mut self, a: usize, t: usize, gap: f32, sees: bool) -> bool {
        let now = self.now;
        let b = &self.bodies[a];
        let m = b.mind.as_ref().unwrap();
        let k = m.kind.get();
        if now < m.breath { return false }
        let q = &self.bodies[t];
        let who = q.id;
        match k.brain {
            Brain::Swarm if self.mates(a, who).into_iter().filter(|&i| self.bodies[i].deed.is_some()).count() >= 4 => return false,
            Brain::Pack if !matches!(m.plan, Plan::In { .. }) => return false,
            _ => {}
        }
        let aims = |i: usize, gap: f32| { let o = &self.bodies[i]; !o.boss && gap > AIMING.1 && o.mind.as_ref().is_some_and(|m| !matches!(m.kind.get().brain, Brain::Swarm | Brain::Stampede)) };
        if aims(a, gap) && self.near(q.x, q.y, 18.0).into_iter().filter(|&i| i != a && self.bodies[i].side == b.side && self.bodies[i].deed.as_ref().is_some_and(|d| d.stage != Stage::Recover && d.target == Some(who)) && aims(i, self.bodies[i].far(q.x, q.y) - q.r - self.bodies[i].r)).count() >= AIMING.0 { return false }
        let silent = b.clings.has(Effect::Silence);
        let tricks: Vec<&'static Trick> = k.skills.iter().chain(k.phases.iter().take(m.phase).flat_map(|p| &p.skills)).collect();
        let mut fit: Vec<(&Trick, f32)> = vec![];
        for (i, trick) in tricks.iter().enumerate() {
            let s = trick.skill.get();
            if silent && i > 0 { break }
            if b.rest(trick.skill, now) > 0.0 || gap < trick.near - 0.05 || gap > trick.far { continue }
            if !sees && s.aim != Aim::Own { continue }
            if b.clings.has(Effect::Root) && s.acts.iter().any(|a| matches!(a, Act::Dash { .. })) { continue }
            if b.boss && s.acts.iter().any(|a| if let Act::Dash { distance, .. } = a { let l = b.far(q.x, q.y).max(0.1); dist(b.x + (q.x - b.x) / l * distance, b.y + (q.y - b.y) / l * distance, m.home[0], m.home[1]) > LEASH_BOSS - 2.0 } else { false }) { continue }
            if helps(&s.acts) && !self.friends(b.side, b.x, b.y, s.range.max(6.0)).iter().any(|&i| self.bodies[i].share() < 0.7) { continue }
            if s.acts.iter().any(|a| matches!(a, Act::Summon { .. })) && (m.called || !b.boss && b.share() > CALLS || self.near(b.x, b.y, 26.0).into_iter().filter(|&i| self.bodies[i].alive() && self.bodies[i].mind.as_ref().is_some_and(|m| m.called)).count() as f32 >= if b.boss { m.crowd + 1.0 } else { 2.0 }) { continue }
            // Out of life on purpose only when it is worth it.
            if s.acts.iter().any(|a| matches!(a, Act::Heal { amount, .. } if *amount < -1.0)) && gap > 0.9 { continue }
            // A boss does not begin a fight with a charge.
            if b.boss && m.last.is_none() && s.acts.iter().any(|a| matches!(a, Act::Dash { .. })) { continue }
            fit.push((trick, trick.weight * if m.last == Some(trick.skill) { 0.45 } else { 1.0 }));
        }
        let whole: f32 = fit.iter().map(|f| f.1).sum();
        if whole <= 0.0 { return false }
        let mut roll = self.dice.roll() * whole;
        let trick = fit.iter().find(|f| { roll -= f.1; roll <= 0.0 }).unwrap_or(&fit[0]).0;
        self.launch(a, trick.skill, t);
        // Those who stampede do it together.
        if k.brain == Brain::Stampede && trick.skill.get().acts.iter().any(|a| matches!(a, Act::Dash { .. })) {
            for i in self.mates(a, who) {
                let b = &self.bodies[i];
                let gap = b.far(self.bodies[t].x, self.bodies[t].y) - b.r - self.bodies[t].r;
                if b.deed.is_none() && b.slide.is_none() && b.rest(trick.skill, now) == 0.0 && gap >= trick.near * 0.6 && gap <= trick.far + 2.0 && !b.clings.has(Effect::Stun) { self.launch(i, trick.skill, t) }
            }
        }
        true
    }

    fn launch(&mut self, a: usize, skill: rules::content::SkillId, t: usize) {
        let q = &self.bodies[t];
        let (aim, who) = ([q.x, q.y], q.id);
        let time = tempo(skill, self.bodies[a].quick());
        self.begin(a, skill, 1, aim, Some(who), time);
        let wait = self.dice.between(0.3, 0.9);
        let wait = self.now + ((time.0 + time.1 + wait) * TICKS as f32) as u32;
        let brain = self.bodies[a].mind.as_ref().unwrap().kind.get().brain;
        let m = self.bodies[a].mind.as_mut().unwrap();
        (m.last, m.breath, m.go) = (Some(skill), wait, None);
        if matches!(brain, Brain::Pack | Brain::Stampede | Brain::Skirmish | Brain::Caster | Brain::Hover) { m.plan = Plan::None }
    }

    /// How each kind moves about its prey between blows.
    fn dance(&mut self, a: usize, brain: Brain, t: usize, gap: f32, sees: bool) {
        let now = self.now;
        let (q, b) = (&self.bodies[t], &self.bodies[a]);
        let (to, who, at, tr) = ([q.x, q.y], q.id, [b.x, b.y], q.r + b.r);
        let m = b.mind.as_ref().unwrap();
        let k = m.kind.get();
        if k.speed[1] <= 0.0 || b.clings.has(Effect::Root) { return }
        let tricks = || k.skills.iter().chain(k.phases.iter().take(m.phase).flat_map(|p| &p.skills));
        let close = (tricks().map(|t| t.far).fold(f32::MAX, f32::min) * 0.7).clamp(0.15, 6.0);
        let angle = (at[1] - to[1]).atan2(at[0] - to[0]);
        let ring = |turn: f32, d: f32| [to[0] + (angle + turn).cos() * (d + tr), to[1] + (angle + turn).sin() * (d + tr)];
        // A plan that is under way.
        if let Plan::To { at: p, until } = m.plan {
            if now < until && dist(at[0], at[1], p[0], p[1]) > 0.5 && m.stuck < 6 { self.head(a, p, None, true); return }
            let m = self.bodies[a].mind.as_mut().unwrap();
            (m.plan, m.stuck) = (Plan::None, 0);
        }
        let m = self.bodies[a].mind.as_ref().unwrap();
        let turn = m.turn;
        match brain {
            Brain::Rush | Brain::Boss => self.close_in(a, to, who, gap, close),
            Brain::Ambush => {
                // Another one keeps the prey busy: round to its back.
                let busy = !self.mates(a, who).is_empty();
                let (fx, fy) = ahead(self.bodies[t].face);
                let behind = [to[0] - fx * (tr + 1.0), to[1] - fy * (tr + 1.0)];
                if busy && gap > 2.5 && self.ways.line(to, behind, 0) { if !self.head(a, behind, None, true) { self.close_in(a, to, who, gap, close) } } else { self.close_in(a, to, who, gap, close) }
            }
            Brain::Pack => {
                if let Plan::In { until } = m.plan { if now < until { return self.close_in(a, to, who, gap, close) } self.bodies[a].mind.as_mut().unwrap().plan = Plan::None }
                let mates = self.mates(a, who);
                let inside = mates.iter().filter(|&&i| self.bodies[i].deed.is_some() || matches!(self.bodies[i].mind.as_ref().unwrap().plan, Plan::In { .. })).count();
                let ready = self.bodies[a].mind.as_ref().unwrap().breath <= now;
                let room = if self.lonely(t) { 99 } else if mates.len() >= 3 { 2 } else { 1 };
                if ready && inside < room && (gap < 9.0 || mates.is_empty()) && self.dice.roll() < 0.3 { self.bodies[a].mind.as_mut().unwrap().plan = Plan::In { until: now + 3 * TICKS }; return self.close_in(a, to, who, gap, close) }
                if gap > 8.0 || !sees { return self.close_in(a, to, who, gap, 5.0) }
                // Round the prey, each on its own side of it.
                let crowd = mates.iter().map(|&i| { let q = &self.bodies[i]; let d = (q.y - to[1]).atan2(q.x - to[0]) - angle; let d = d.sin().atan2(d.cos()); if d.abs() < 0.9 { -d.signum() } else { 0.0 } }).sum::<f32>();
                let way = if crowd != 0.0 { crowd.signum() } else { turn };
                let p = ring(way * 0.5, 4.6 + (self.bodies[a].id % 3) as f32 * 0.6);
                let free = self.ways.line(at, p, size(self.bodies[a].foot));
                if free { self.head(a, p, None, false); if gap < 3.2 { self.bodies[a].mind.as_mut().unwrap().run = true } }
                else { let m = self.bodies[a].mind.as_mut().unwrap(); (m.turn, m.go) = (-turn, None); if gap > 5.5 { self.close_in(a, to, who, gap, 4.5) } }
            }
            Brain::Swarm => {
                let acting = self.mates(a, who).into_iter().filter(|&i| self.bodies[i].deed.is_some()).count();
                if acting >= 4 && gap < 2.5 { let p = ring(turn * 0.7, 1.8); if self.ways.line(at, p, size(self.bodies[a].foot)) { self.head(a, p, None, true); return } }
                self.close_in(a, to, who, gap, close)
            }
            Brain::Skirmish | Brain::Caster => {
                let (low, high, flee) = if brain == Brain::Caster { (6.0, 9.0, 3.5) } else { (6.0, 10.0, 4.0) };
                if !sees || gap > high { return self.close_in(a, to, who, gap, low + 1.0) }
                let restless = self.dice.roll() < 0.08;
                if now >= m.brave && (gap < flee || restless) {
                    let friends: Vec<[f32; 2]> = if brain == Brain::Caster { self.friends(self.bodies[a].side, at[0], at[1], 10.0).into_iter().filter(|&i| i != a && self.bodies[i].kind() != self.bodies[a].kind()).map(|i| [self.bodies[i].x, self.bodies[i].y]).collect() } else { vec![] };
                    let s = size(self.bodies[a].foot);
                    let home = self.bodies[a].mind.as_ref().unwrap().home;
                    let mut best: Option<(f32, [f32; 2])> = None;
                    for i in -5..=5 {
                        for d in [low + 0.5, high - 1.0] {
                            let p = ring(i as f32 * 0.35, d);
                            if !self.ways.line(at, p, s) || !self.map.sees(p[0], p[1], to[0], to[1]) || dist(p[0], p[1], home[0], home[1]) > LEASH - 4.0 || self.safe(p[0], p[1]) { continue }
                            // Behind a friend is a good place.
                            let cover = friends.iter().filter(|f| { let (u, v) = (p[0] - to[0], p[1] - to[1]); let l = u.hypot(v).max(0.1); let along = ((f[0] - to[0]) * u + (f[1] - to[1]) * v) / l; let off = ((f[0] - to[0]) * v - (f[1] - to[1]) * u).abs() / l; along > 0.5 && along < l && off < 2.0 }).count() as f32;
                            let score = cover * 2.0 - dist(at[0], at[1], p[0], p[1]) * 0.25 - (i as f32).abs() * 0.05 + self.dice.roll() * 1.2;
                            if best.is_none_or(|b| score > b.0) { best = Some((score, p)) }
                        }
                    }
                    if let Some((_, p)) = best { self.bodies[a].mind.as_mut().unwrap().plan = Plan::To { at: p, until: now + BACK }; if gap < flee { self.bodies[a].mind.as_mut().unwrap().brave = now + BACK + 4 * TICKS } self.head(a, p, None, true); return }
                }
                self.bodies[a].mind.as_mut().unwrap().go = None;
            }
            Brain::Hover => {
                if gap > 7.0 { return self.close_in(a, to, who, gap, 2.0) }
                // Drifts above the prey, never quite still.
                let p = ring(turn * 0.8, 1.6);
                self.head(a, p, None, gap > 4.0);
                if self.dice.roll() < 0.04 { self.bodies[a].mind.as_mut().unwrap().turn = -turn }
            }
            Brain::Sentinel => {
                let far = k.skills.iter().map(|t| t.far).fold(0.0, f32::max);
                let home = self.bodies[a].mind.as_ref().unwrap().home;
                if (gap > far * 0.9 || !sees) && dist(at[0], at[1], home[0], home[1]) < 12.0 { self.close_in(a, to, who, gap, far * 0.7); self.bodies[a].mind.as_mut().unwrap().run = false }
                else { self.bodies[a].mind.as_mut().unwrap().go = None }
            }
            Brain::Stampede => {
                let charge = k.skills.iter().filter(|t| t.skill.get().acts.iter().any(|a| matches!(a, Act::Dash { .. }))).map(|t| self.bodies[a].rest(t.skill, now)).fold(f32::MAX, f32::min);
                // Lines up at a distance while the next charge comes, and runs through to get there.
                if charge < 2.5 {
                    if gap > 9.0 || !sees { return self.close_in(a, to, who, gap, 7.0) }
                    if gap < 5.0 {
                        let s = size(self.bodies[a].foot);
                        for t in [0.0, 0.6, -0.6, 1.2, -1.2, 2.4, 3.1] { let p = ring(t * turn, 7.0); if self.ways.line(at, p, s) { self.bodies[a].mind.as_mut().unwrap().plan = Plan::To { at: p, until: now + 2 * TICKS }; self.head(a, p, None, true); return } }
                    }
                    self.bodies[a].mind.as_mut().unwrap().go = None;
                } else { self.close_in(a, to, who, gap, close) }
            }
        }
    }

    /// Comes to within a distance of somebody.
    fn close_in(&mut self, a: usize, to: [f32; 2], who: Eid, gap: f32, close: f32) {
        if gap <= close && self.map.sees(self.bodies[a].x, self.bodies[a].y, to[0], to[1]) { self.bodies[a].mind.as_mut().unwrap().go = None; return }
        let b = &self.bodies[a];
        let d = b.far(to[0], to[1]).max(0.01);
        // Someone of one's own in the way: step round.
        let (ux, uy) = ((to[0] - b.x) / d, (to[1] - b.y) / d);
        let ahead = [b.x + ux * (b.r + 0.6), b.y + uy * (b.r + 0.6)];
        let (id, side, turn, r, x, y, s) = (b.id, b.side, b.mind.as_ref().unwrap().turn, b.r, b.x, b.y, size(b.foot));
        if gap < 4.0 && self.near(ahead[0], ahead[1], 0.1).into_iter().any(|i| { let q = &self.bodies[i]; q.id != id && q.id != who && q.side == side && q.alive() && q.deed.is_some() }) {
            let p = [x + (ux * 0.4 - uy * turn) * (r + 1.0), y + (uy * 0.4 + ux * turn) * (r + 1.0)];
            if self.ways.line([x, y], p, s) { let m = self.bodies[a].mind.as_mut().unwrap(); (m.go, m.run) = (Some(p), true); return }
        }
        if !self.head(a, to, Some(who), true) { self.bodies[a].mind.as_mut().unwrap().unseen += 3 }
    }

    /// A helper follows its owner and goes for what the owner fights.
    fn assist(&mut self, a: usize, owner: Eid) {
        let now = self.now;
        let b = &self.bodies[a];
        let (x, y, side) = (b.x, b.y, b.side);
        self.bodies[a].mind.as_mut().unwrap().next = now + 4;
        let Some(o) = self.find(owner) else { let m = self.bodies[a].mind.as_mut().unwrap(); m.ends = now.max(1); return };
        let (ox, oy) = (self.bodies[o].x, self.bodies[o].y);
        let far = dist(x, y, ox, oy);
        if far > 24.0 { let p = self.beside(ox, oy, 2.0); let b = &mut self.bodies[a]; (b.x, b.y) = (p[0], p[1]); b.mind.as_mut().unwrap().forgive(owner); return }
        let fair = |i: usize| self.bodies[i].alive() && self.bodies[i].side != side && self.bodies[i].far(ox, oy) < 16.0 && !self.bodies[i].clings.has(Effect::Hidden);
        let prey = self.bodies[o].prey.and_then(|t| self.find(t)).filter(|&t| fair(t));
        let prey = prey.or_else(|| self.foes(side, ox, oy, 11.0).into_iter().filter(|&i| fair(i) && self.bodies[i].mind.as_ref().is_some_and(|m| m.mood == Mood::Hunt)).min_by(|&p, &q| self.bodies[p].far(x, y).total_cmp(&self.bodies[q].far(x, y))));
        if let Some(t) = prey {
            let q = &self.bodies[t];
            let (tx, ty, gap) = (q.x, q.y, (q.far(x, y) - q.r - self.bodies[a].r).max(0.0));
            let sees = self.map.sees(x, y, tx, ty);
            let brain = self.bodies[a].mind.as_ref().unwrap().kind.get().brain;
            let who = q.id;
            let m = self.bodies[a].mind.as_mut().unwrap();
            m.target = Some(who);
            if brain == Brain::Pack && m.plan == Plan::None { m.plan = Plan::In { until: now + 3 * TICKS } }
            if self.strike(a, t, gap, sees) { return }
            self.dance(a, brain, t, gap, sees);
            let b = &mut self.bodies[a];
            if b.mind.as_ref().unwrap().go.is_none() && b.deed.is_none() { b.face = facing(tx - b.x, ty - b.y) }
            return;
        }
        self.bodies[a].mind.as_mut().unwrap().target = None;
        // One that flies rests beside its owner on the screen, not over the head.
        if self.bodies[a].flies {
            let at = [[ox - 1.4, oy + 0.6], [ox + 0.6, oy - 1.4]].into_iter().find(|p| self.map.walkable(p[0], p[1])).unwrap_or([ox, oy]);
            if dist(x, y, at[0], at[1]) > 0.4 { self.head(a, at, None, far > 6.0); }
            return;
        }
        if far > 3.0 { self.head(a, [ox, oy], Some(owner), far > 6.0); } else { self.bodies[a].mind.as_mut().unwrap().go = None }
    }
}

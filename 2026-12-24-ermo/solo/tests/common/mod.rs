//! Somebody who plays through the messages alone, as a client does.
#![allow(dead_code)]

#[path = "../../../client/src/path.rs"]
mod path;

use path::Ways;
use rules::content::{Aim, Deed, Desk, Effect, Goal, ItemId, ItemKind, LootId, MapId, NodeId, NpcId, Page, QuestId, RecipeId};
use rules::person::Progress;
use rules::wire::{Doing, Down, Eid, Frame, Intro, News, Now, Person, Place, Seen, Up, VERSION};
use rules::{Character, Map, TICKS, content, dist};
use ermo_solo::Solo;
use std::collections::{BTreeMap, HashMap, VecDeque};

/// The moment at which the tests begin, in Unix seconds.
pub const DAWN: u64 = 1_800_000_000;

pub fn maps() -> Vec<Map> {
    let folder = std::env::var("MAPS").unwrap_or_else(|_| concat!(env!("CARGO_MANIFEST_DIR"), "/../maps/out").into());
    content().maps.iter().map(|m| Map::read(&std::fs::read_to_string(format!("{folder}/{}.json", m.id)).unwrap()).unwrap()).collect()
}
pub fn hello() -> Up { Up::Hello { version: VERSION, mark: content().mark, token: None } }

pub struct Player {
    pub solo: Solo,
    pub maps: Vec<Map>,
    pub ways: HashMap<MapId, Ways>,
    pub now: u64,
    pub ticks: u32,
    pub people: Vec<Person>,
    pub refused: Vec<String>,
    pub notes: Vec<String>,
    pub me: Option<Character>,
    pub map: MapId,
    pub eid: Eid,
    pub body: Now,
    pub seen: BTreeMap<Eid, Seen>,
    pub talk: Option<(NpcId, Vec<String>)>,
    pub desk: Option<Desk>,
    pub seq: u32,
    pub way: VecDeque<[f32; 2]>,
    /// Reads a clock around every step, for whoever measures.
    pub clock: Option<fn() -> f64>,
    pub spent: Vec<f64>,
    /// Blows that were seen, given and taken.
    pub blows: u32,
}

impl Player {
    pub fn new(maps: Vec<Map>, saved: Option<&str>) -> Player {
        let solo = Solo::new(maps.clone(), saved, 7, DAWN).unwrap();
        let mut p = Player { solo, maps, ways: HashMap::new(), now: DAWN, ticks: 0, people: vec![], refused: vec![], notes: vec![], me: None, map: MapId(0), eid: 0, body: Now::default(), seen: BTreeMap::new(), talk: None, desk: None, seq: 0, way: VecDeque::new(), clock: None, spent: vec![], blows: 0 };
        p.tell(hello());
        p
    }

    pub fn tell(&mut self, up: Up) { self.solo.tell(up); self.hear() }
    pub fn enter(&mut self, name: &str) { self.tell(Up::Enter { name: name.into() }); assert!(self.me.as_ref().is_some_and(|c| c.name == name), "{:?}", self.refused) }
    pub fn c(&self) -> &Character { self.me.as_ref().expect("somebody plays") }
    pub fn at(&self) -> [f32; 2] { [self.body.x, self.body.y] }

    fn hear(&mut self) {
        for down in self.solo.take() {
            match down {
                Down::Open { people, .. } => { self.people = people; self.me = None; self.seen.clear() }
                Down::Refused { why } => self.refused.push(why),
                Down::Note { text, .. } => self.notes.push(text),
                Down::Enter { map, me, at, .. } => { (self.map, self.eid, self.body.x, self.body.y) = (map, me, at[0], at[1]); self.seen.clear(); self.way.clear(); self.talk = None; self.desk = None }
                Down::Me(c) => self.me = Some(*c),
                Down::Frame(Frame { me, seen, gone, .. }) => {
                    self.body = me;
                    for id in gone { self.seen.remove(&id); }
                    for mut s in seen { if s.intro.is_none() { s.intro = self.seen.get(&s.id).and_then(|o| o.intro.clone()) } self.seen.insert(s.id, s); }
                }
                Down::Talk { npc, answers, .. } => self.talk = Some((npc, answers)),
                Down::Desk { desk, .. } => self.desk = Some(desk),
                Down::News(n) => self.blows += n.iter().filter(|n| matches!(n, News::Hit { .. })).count() as u32,
                Down::Shut => (self.talk, self.desk) = (None, None),
                _ => {}
            }
        }
    }

    pub fn step(&mut self) {
        self.ticks += 1;
        if self.ticks % TICKS == 0 { self.now += 1 }
        let start = self.clock.map(|c| c());
        self.solo.step(self.now);
        if let (Some(c), Some(s)) = (self.clock, start) { self.spent.push(c() - s) }
        self.hear();
    }
    pub fn wait(&mut self, seconds: f32) { for _ in 0..(seconds * TICKS as f32) as u32 { self.step() } }

    /// Closes the page and opens it again from the save.
    pub fn reload(&mut self) {
        let (saved, name) = (self.solo.save(), self.me.as_ref().map(|c| c.name.clone()));
        self.solo = Solo::new(self.maps.clone(), Some(&saved), u64::from(self.ticks), self.now).unwrap();
        self.tell(hello());
        if let Some(n) = name { self.enter(&n) }
    }

    /// One step of a way to a place. True when it is near.
    fn toward(&mut self, to: [f32; 2], near: f32) -> bool {
        let at = self.at();
        if dist(at[0], at[1], to[0], to[1]) <= near { self.way.clear(); return true }
        if self.way.back().is_none_or(|l| dist(l[0], l[1], to[0], to[1]) > near + 1.0) {
            let map = self.maps.iter().find(|m| m.id == self.map).unwrap();
            self.way = self.ways.entry(map.id).or_insert_with(|| Ways::new(map, 0.36)).find(map, at, to, near * 0.8, 400_000).into();
        }
        while self.way.front().is_some_and(|w| dist(at[0], at[1], w[0], w[1]) < 0.3) { self.way.pop_front(); }
        let Some(w) = self.way.front() else { return true };
        let (dx, dy) = (w[0] - at[0], w[1] - at[1]);
        let l = dx.hypot(dy).max(0.01);
        self.seq += 1;
        self.tell(Up::Step { seq: self.seq, dx: (dx / l * 100.0) as i8, dy: (dy / l * 100.0) as i8 });
        false
    }
    /// Walks there and strikes at whatever comes near. False when the time is over.
    pub fn go(&mut self, to: [f32; 2], near: f32, seconds: u32) -> bool {
        for _ in 0..seconds * TICKS { if !self.fight(5.0) && self.toward(to, near) { return true } self.step() }
        false
    }

    /// Strikes at the nearest creature within a distance, and minds the wounds. False when there is none.
    pub fn fight(&mut self, far: f32) -> bool {
        if self.body.down.is_some() { return true }
        let (at, c) = (self.at(), self.me.clone().unwrap());
        if self.body.life < rules::numbers::sheet(&c).get(rules::content::Stat::Life) * 0.6 && self.ticks % TICKS == 0 {
            let medicine = c.bag.iter().position(|s| s.as_ref().is_some_and(|s| s.item.get().effect.as_ref().is_some_and(|e| e.life > 0.0 && !e.gives.iter().any(|g| g.effect == Effect::Fed))));
            if let Some(i) = medicine { self.tell(Up::Use { at: Place::Bag(i as u8) }) }
        }
        let map = self.maps.iter().find(|m| m.id == self.map).unwrap();
        let prey = self.seen.values().filter(|s| matches!(s.intro.as_deref(), Some(Intro::Monster { .. })) && s.doing != Doing::Dead).map(|s| (dist(at[0], at[1], s.x, s.y), s)).filter(|s| s.0 < far && map.sees(at[0], at[1], s.1.x, s.1.y)).min_by(|a, b| a.0.total_cmp(&b.0));
        let Some((d, s)) = prey else { return false };
        let (id, x, y, strike) = (s.id, s.x, s.y, c.class.get().strike);
        let reach = if strike.get().aim == Aim::Target || strike.get().range > 3.0 { strike.get().range * 0.8 } else { 1.4 };
        if d > reach { self.toward([x, y], reach * 0.9); } else { self.way.clear(); if self.ticks % 4 == 0 { self.tell(Up::Do { skill: strike, x, y, target: Some(id) }) } }
        true
    }

    /// Talks to somebody until a deed for the quest is done or nobody has more to say.
    pub fn talk_to(&mut self, npc: NpcId, quest: QuestId) -> bool {
        let Some(at) = self.maps.iter().find(|m| m.id == self.map).unwrap().npcs.iter().find(|n| n.0 == npc).map(|n| [n.1, n.2]) else { return false };
        if !self.go(at, 1.8, 90) { return false }
        self.wait(0.1);
        let Some(who) = self.seen.values().find(|s| matches!(s.intro.as_deref(), Some(Intro::Npc { npc: n }) if *n == npc)).map(|s| s.id) else { return false };
        let before = self.c().quests.get(&quest).cloned();
        self.tell(Up::Touch { who });
        for _ in 0..16 {
            let Some((n, answers)) = self.talk.clone() else { break };
            if answers.is_empty() { break }
            self.tell(Up::Answer { answer: self.next_answer(n, &answers, quest) });
            self.wait(0.2);
            if self.c().quests.get(&quest).cloned() != before { break }
        }
        self.tell(Up::Close);
        self.wait(0.2);
        self.c().quests.get(&quest).cloned() != before
    }
    /// The answer that is the fewest pages away from a deed for the quest.
    fn next_answer(&self, npc: NpcId, answers: &[String], quest: QuestId) -> u8 {
        let talk = &npc.get().talk;
        let does = |a: &rules::content::Answer| a.deeds.iter().any(|d| matches!(d, Deed::Start(q) | Deed::Advance(q) if *q == quest));
        let far = |to: &str| {
            let (mut seen, mut line) = (vec![to.to_string()], VecDeque::from([(to.to_string(), 1)]));
            while let Some((id, n)) = line.pop_front() {
                let Some(p) = talk.iter().find(|p| p.id == id) else { continue };
                if p.answers.iter().any(does) { return n }
                for t in p.answers.iter().filter_map(|a| a.to.clone()) { if !seen.contains(&t) { seen.push(t.clone()); line.push_back((t, n + 1)) } }
            }
            99
        };
        let page = |p: &&Page| answers.iter().all(|t| p.answers.iter().any(|a| a.text == *t));
        let Some(p) = talk.iter().find(page) else { return 0 };
        answers.iter().enumerate().min_by_key(|(_, t)| p.answers.iter().filter(|a| a.text == **t).map(|a| if does(a) { 0 } else { a.to.as_ref().map_or(99, |t| far(t)) }).min()).map_or(0, |a| a.0 as u8)
    }

    /// Walks to another map through the way between them.
    pub fn cross(&mut self, to: MapId) -> bool {
        if self.map == to { return true }
        let Some(a) = self.maps.iter().find(|m| m.id == self.map).unwrap().portals.iter().find(|p| p.to == to).map(|p| p.area) else { return false };
        for _ in 0..180 * TICKS { if !self.fight(4.0) { self.toward([a[0] + a[2] / 2.0, a[1] + a[3] / 2.0], 0.1); } self.step(); if self.map == to { return true } }
        false
    }

    /// Does what the waiting step of a quest asks for, or a part of it. True when the step is over.
    pub fn pursue(&mut self, quest: QuestId) -> bool {
        let Some(Progress::On { step, .. }) = self.c().quests.get(&quest).cloned() else { return false };
        let s = &quest.get().steps[usize::from(step)];
        let over = |p: &Player| !matches!(p.c().quests.get(&quest), Some(Progress::On { step: n, .. }) if *n == step);
        if self.body.down.is_some() { self.tell(Up::GiveUp); self.wait(1.0); return false }
        if let Goal::Talk(npc) = &s.goal { let home = self.maps.iter().find(|m| m.npcs.iter().any(|n| n.0 == *npc)).unwrap().id; return self.cross(home) && self.talk_to(*npc, quest) && over(self) }
        let (map, place) = match &s.goal { Goal::Reach(m, p) | Goal::Listen(m, p) | Goal::Touch(m, p) => (*m, p.clone()), _ => (s.map.unwrap_or(self.map), s.place.clone()) };
        if !self.cross(map) { return false }
        match &s.goal {
            Goal::Hold(item, _) => return self.gather(*item) && over(self),
            Goal::Make(item, n) => return self.make(*item, *n) && over(self),
            Goal::Sell(_) => {
                let goods: Vec<ItemId> = self.c().bag.iter().flatten().filter(|s| matches!(s.item.get().kind, ItemKind::Material | ItemKind::Commodity) && !s.item.get().bound).flat_map(|s| vec![s.item; s.count.into()]).collect();
                if goods.is_empty() { return self.cross(MapId::of("verge")) && self.gather(ItemId::of("scrap_iron")) && false }
                self.open_desk("odile", "Buy and sell.");
                for item in goods { self.tell(Up::Trade { item, count: 1, buy: false }); self.wait(0.2); if over(self) { break } }
                return over(self)
            }
            _ => {}
        }
        let Some(a) = self.maps.iter().find(|m| m.id == map).unwrap().place(&place).map(|p| p.area) else { return false };
        let mid = [a[0] + a[2] / 2.0, a[1] + a[3] / 2.0];
        if let Goal::Slay(kind, _) = &s.goal {
            // Around the place, wherever some of them live.
            let den = self.maps.iter().find(|m| m.id == map).unwrap().spawns.iter().filter(|s| s.monster == *kind).map(|s| [s.area[0] + s.area[2] / 2.0, s.area[1] + s.area[3] / 2.0]).min_by(|p, q| dist(p[0], p[1], mid[0], mid[1]).total_cmp(&dist(q[0], q[1], mid[0], mid[1])));
            let to = den.unwrap_or(mid);
            for _ in 0..30 * TICKS {
                if over(self) { return true }
                if !self.fight(16.0) { self.toward(to, 3.0); }
                self.step()
            }
            return over(self)
        }
        if !self.go(mid, 1.0, 120) { return false }
        self.tell(Up::Touch { who: 0 });
        self.wait(0.5);
        over(self)
    }

    /// Makes a thing at its station, and buys what is missing for it.
    fn make(&mut self, item: ItemId, count: u16) -> bool {
        let recipe = content().recipes.iter().position(|r| r.gives.0 == item).map(|i| RecipeId(i as u16)).unwrap();
        for t in &recipe.get().takes {
            let missing = u32::from(t.1 * count).saturating_sub(self.holds(t.0));
            if missing > 0 { self.open_desk("odile", "Buy and sell."); self.tell(Up::Trade { item: t.0, count: missing as u16, buy: true }); self.wait(0.2) }
        }
        let Some(at) = self.maps.iter().find(|m| m.id == self.map).unwrap().stations.iter().find(|s| s.0 == recipe.get().station).map(|s| [s.1, s.2]) else { return false };
        if !self.go(at, 1.8, 60) { return false }
        self.tell(Up::Craft { recipe, count });
        self.wait(recipe.get().seconds * f32::from(count) + 1.0);
        true
    }
    /// Walks to somebody and opens their desk with the answer that says so.
    pub fn open_desk(&mut self, npc: &str, answer: &str) {
        let npc = NpcId::of(npc);
        let at = self.maps.iter().find(|m| m.id == self.map).unwrap().npcs.iter().find(|n| n.0 == npc).map(|n| [n.1, n.2]).unwrap();
        assert!(self.go(at, 1.8, 60));
        self.wait(0.1);
        let who = self.seen.values().find(|s| matches!(s.intro.as_deref(), Some(Intro::Npc { npc: n }) if *n == npc)).unwrap().id;
        self.tell(Up::Touch { who });
        for _ in 0..4 {
            let Some((_, answers)) = self.talk.clone() else { break };
            let i = answers.iter().position(|a| a == answer);
            self.tell(Up::Answer { answer: i.unwrap_or(0) as u8 });
            if i.is_some() { break }
        }
        assert!(self.desk.is_some(), "{:?}", self.talk);
    }

    /// Works at the nearest node that gives a thing and is not empty. True when some of it is in the bag.
    fn gather(&mut self, item: ItemId) -> bool {
        let (at, before) = (self.at(), self.holds(item));
        fn holds(table: LootId, item: ItemId, chance: f32) -> bool { table.get().rolls.iter().any(|r| r.chance * chance > 0.2 && (r.item == Some(item) || r.table.is_some_and(|t| holds(t, item, r.chance * chance)))) }
        let c = self.c().clone();
        let gives = |n: &NodeId| holds(n.get().loot, item, 1.0) && econ::make::may_gather(&c, *n).is_ok();
        let empty: Vec<[f32; 2]> = self.seen.values().filter(|s| matches!(s.intro.as_deref(), Some(Intro::Node { left: 0, .. }))).map(|s| [s.x, s.y]).collect();
        let Some(to) = self.maps.iter().find(|m| m.id == self.map).unwrap().nodes.iter().filter(|n| gives(&n.0) && !empty.contains(&[n.1, n.2])).map(|n| [n.1, n.2]).min_by(|p, q| dist(p[0], p[1], at[0], at[1]).total_cmp(&dist(q[0], q[1], at[0], at[1]))) else { return false };
        if !self.go(to, 1.6, 60) { return false }
        self.wait(0.1);
        let Some(who) = self.seen.values().find(|s| matches!(s.intro.as_deref(), Some(Intro::Node { node, .. }) if gives(node)) && dist(s.x, s.y, to[0], to[1]) < 0.5).map(|s| s.id) else { return false };
        self.tell(Up::Touch { who });
        for _ in 0..12 * TICKS { self.step(); if self.holds(item) > before || self.body.life < 1.0 { break } }
        self.holds(item) > before
    }

    /// The quest of the story that waits: the first that is not done.
    pub fn next_quest(&self) -> Option<QuestId> { QuestId::all().filter(|q| ["prologue", "one"].contains(&q.get().act.as_str())).min_by_key(|q| (matches!(self.c().quests.get(q), Some(Progress::Done { .. })), q.get().act != "prologue", q.get().id.clone())) }

    /// Goes on with the story for a while: takes the next quest or does the next step.
    pub fn play(&mut self) {
        let Some(q) = self.next_quest() else { return self.wait(1.0) };
        if self.c().quests.contains_key(&q) { if !self.pursue(q) { self.wait(0.5) } return }
        let giver = NpcId::all().find(|n| n.get().talk.iter().flat_map(|p| &p.answers).flat_map(|a| &a.deeds).any(|d| matches!(d, Deed::Start(s) if *s == q))).unwrap();
        let home = self.maps.iter().find(|m| m.npcs.iter().any(|n| n.0 == giver)).unwrap().id;
        if !(self.cross(home) && self.talk_to(giver, q)) { self.wait(0.5) }
    }

    pub fn holds(&self, item: ItemId) -> u32 { self.c().holds(item) }
}

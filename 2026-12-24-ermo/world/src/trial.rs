//! Trials of the whole simulation, on small maps made here and on the real ones when they are there.

use crate::body::{Side, Stage};
use crate::zone::{What, Zone};
use crate::{Errand, Hand, Key, State, World};
use rules::chance::Dice;
use rules::content::{Act, Aim, Brain, ClassId, DamageKind, Effect, Family, ItemId, MapId, MapKind, MonsterId, NodeId, SkillId};
use rules::person::Stack;
use rules::wire::{Crew, Down, Eid, Intro, News, Place, Seen, Up};
use rules::{Character, Map, STEP, TICKS, dist};
use std::collections::BTreeMap;

const NOON: f32 = 12.0 * 3600.0;

/// An open map of dry ground, with whatever else is written in `more`.
pub fn field(kind: MapKind, w: usize, h: usize, more: &str) -> Map { plot(kind, 0, w, h, more) }
fn plot(kind: MapKind, nth: usize, w: usize, h: usize, more: &str) -> Map {
    rules::content();
    let id = MapId::all().filter(|m| m.get().kind == kind).nth(nth).expect("a map of this kind");
    let cells = "AAAA".repeat((w * h).div_ceil(3));
    assert_eq!(w * h % 3, 0);
    Map::read(&format!(
        r##"{{"id":"{}","w":{w},"h":{h},"ground":{{"materials":["dirt","mud"],"cells":"{cells}","slow":["mud"]}},"props":[],"start":[{},{}],"sky":{{"ambient":"#111111","key":"#ffffff","fog":"#222222","haze":0.0,"grade":["#000000","#888888","#ffffff"]}}{}{more}}}"##,
        name(id), w as f32 / 2.0, h as f32 / 2.0, if more.contains("\"portals\"") { "" } else { r#","portals":[]"# }
    )).unwrap()
}
fn name(id: MapId) -> String { id.get().id.clone() }

fn real(which: &str) -> Option<Map> { Map::read(&std::fs::read_to_string(format!("{}/../maps/out/{which}.json", env!("CARGO_MANIFEST_DIR"))).ok()?).ok() }
fn all_real() -> Vec<Map> { rules::content(); ["halfway", "verge", "cinder", "fulfilment", "white", "choir", "glasswood", "lowwater", "relay", "tether"].iter().filter_map(|m| real(m)).collect() }

fn class(name: &str) -> ClassId { ClassId::find(name).unwrap() }
fn skill(name: &str) -> SkillId { SkillId::find(name).unwrap() }
fn monster(name: &str) -> MonsterId { MonsterId::find(name).unwrap() }

/// Somebody who knows everything their class can.
pub(crate) fn hero(name: &str, of: &str, level: u8) -> Character {
    let mut c = Character::new(name.into(), class(of), 0, MapId(0), [0.0; 2]);
    c.level = level;
    let all: Vec<SkillId> = SkillId::all().filter(|s| s.get().class == Some(c.class) && *s != c.class.get().strike).collect();
    for s in all { c.skills.push((s, 2)) }
    for (i, s) in c.skills.clone().iter().filter(|s| econ::grow::active(s.0)).take(rules::numbers::BAR).enumerate() { c.bar[i] = Some(s.0) }
    let sheet = rules::numbers::sheet(&c);
    (c.life, c.charge) = (sheet.get(rules::content::Stat::Life), sheet.get(rules::content::Stat::Charge));
    c
}

/// Milliseconds that this thread has worked. The clock on the wall also counts what other programs do.
fn worked() -> f64 {
    #[repr(C)]
    struct Time { seconds: i64, nanos: i64 }
    unsafe extern "C" { fn clock_gettime(which: i32, time: *mut Time) -> i32; }
    let which = if cfg!(target_os = "macos") { 16 } else { 3 };
    let mut t = Time { seconds: 0, nanos: 0 };
    assert_eq!(unsafe { clock_gettime(which, &mut t) }, 0);
    t.seconds as f64 * 1000.0 + t.nanos as f64 / 1e6
}

struct Play { w: World, now: u64, out: Vec<(Key, Down)> }

impl Play {
    fn new(maps: Vec<Map>) -> Play { Play::seeded(maps, 7) }
    /// Another seed is another world: creatures stand elsewhere from the first step.
    fn seeded(maps: Vec<Map>, seed: u64) -> Play { let mut w = World::new(maps, None, seed, 1_000); w.set_hour(NOON); Play { w, now: 1_000, out: vec![] } }
    fn on(map: Map) -> Play { Play::new(vec![map]) }
    /// Puts a character at a point of the first map.
    fn put(&mut self, mut c: Character, at: [f32; 2]) -> Key { (c.map, c.at) = (self.w.zones[0].map.id, at); self.w.enter(c, Hand::Person) }
    fn run(&mut self, steps: u32) { for _ in 0..steps { self.now += u64::from(self.w.tick % TICKS == 0); self.w.step(self.now); let mut o = self.w.take(); self.out.append(&mut o) } }
    fn zone(&mut self) -> &mut Zone { &mut self.w.zones[0] }
    fn at(&self, key: Key) -> [f32; 2] { self.w.stands(key).unwrap() }
    fn eid(&self, key: Key) -> Eid { self.w.people[&key].eid }
    fn life(&self, key: Key) -> f32 { let (_, z, a) = self.w.whose(key).unwrap(); z.bodies[a].life }
    /// A creature that stands where it is put.
    fn beast(&mut self, kind: MonsterId, level: u8, at: [f32; 2]) -> Eid { let z = self.zone(); let a = z.hatch(kind, level, at, Side::Wild); z.bodies[a].id }
    /// The same without a will of its own: it never thinks.
    fn dummy(&mut self, kind: MonsterId, level: u8, at: [f32; 2]) -> Eid { let id = self.beast(kind, level, at); self.hold(id); id }
    fn hold(&mut self, id: Eid) { let z = self.zone(); let a = z.find(id).unwrap(); z.bodies[a].mind.as_mut().unwrap().sleep() }
    fn of(&mut self, id: Eid) -> &mut crate::body::Body { let z = self.zone(); let a = z.find(id).unwrap(); &mut z.bodies[a] }
    fn news(&self, key: Key) -> Vec<News> { self.out.iter().filter(|o| o.0 == key).flat_map(|o| if let Down::News(n) = &o.1 { n.clone() } else { vec![] }).collect() }
    fn notes(&self, key: Key) -> Vec<String> { self.out.iter().filter(|o| o.0 == key).filter_map(|o| if let Down::Note { text, .. } = &o.1 { Some(text.clone()) } else { None }).collect() }
    fn full(&mut self, key: Key) { if let Some(b) = self.w.body(key) { (b.life, b.charge) = (b.top, b.full); b.rests.clear() } }
}

// Walking.

#[test]
fn steps_agree_with_a_client() {
    let walls = r#","walls":[[20,18,26,19],[30,20,31,30],[12,12,14,30],[22,24,24,26],[25,30,40,30.5]]"#;
    let mut map = field(MapKind::Field, 48, 48, walls);
    for i in 0..map.mire.len() { map.mire[i] = i % 48 > 30 }
    let ahead = map.clone();
    let mut p = Play::on(map);
    let key = p.put(hero("Wick", "warden", 3), [24.0, 21.0]);
    p.run(2);
    let sheet = rules::numbers::sheet(&p.w.people[&key].c);
    let pace = rules::numbers::pace(&sheet, p.w.people[&key].c.weight());
    let mut dice = Dice::new(5);
    let [mut x, mut y] = p.at(key);
    let mut way = (100i8, 0i8);
    let mut far = 0.0;
    for seq in 1..=4000u32 {
        if dice.roll() < 0.06 { let a = dice.between(0.0, std::f32::consts::TAU); way = ((a.cos() * 100.0) as i8, (a.sin() * 100.0) as i8) }
        let long = (f32::from(way.0) / 100.0).hypot(f32::from(way.1) / 100.0);
        let f = pace * STEP * if ahead.heavy(x, y) { rules::numbers::MIRE } else { 1.0 } / long.max(1.0) / 100.0;
        (x, y) = ahead.walk(x, y, f32::from(way.0) * f, f32::from(way.1) * f, crate::BODY);
        p.w.tell(key, Up::Step { seq, dx: way.0, dy: way.1 });
        let q = p.at(key);
        far = f32::max(far, dist(x, y, q[0], q[1]));
        p.run(1);
    }
    assert!(far < 0.02, "the server is {far} m from the prediction");
    p.run(2);
    let ack = p.out.iter().rev().find_map(|o| if let Down::Frame(f) = &o.1 { Some(f.ack) } else { None });
    assert_eq!(ack, Some(4000));
}

#[test]
fn a_flood_of_steps_goes_no_faster() {
    let mut p = Play::on(field(MapKind::Field, 120, 30, ""));
    let key = p.put(hero("Wick", "warden", 3), [6.0, 15.0]);
    p.run(2);
    let mut seq = 0;
    for _ in 0..100 { for _ in 0..10 { seq += 1; p.w.tell(key, Up::Step { seq, dx: 100, dy: 0 }) } p.run(1) }
    let pace = rules::numbers::pace(&p.w.people[&key].sheet, p.w.people[&key].c.weight());
    let far = p.at(key)[0] - 6.0;
    assert!(far < 5.0 * pace * 1.2 + 4.0, "{far} m in five seconds at {pace}");
}

// Timing.

#[test]
fn a_blow_can_be_walked_out_of() {
    for flees in [false, true] {
        let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
        let key = p.put(hero("Wick", "outrider", 5), [30.0, 30.0]);
        let kind = MonsterId::all().find(|m| m.get().skills.iter().any(|t| { let s = t.skill.get(); s.windup >= 0.45 && matches!(s.acts.first(), Some(Act::Strike { .. })) })).expect("a creature that swings slowly");
        let id = p.dummy(kind, 5, [31.4, 30.0]);
        p.run(2);
        let s = kind.get().skills.iter().find(|t| { let s = t.skill.get(); s.windup >= 0.45 && matches!(s.acts.first(), Some(Act::Strike { .. })) }).unwrap().skill;
        let who = p.eid(key);
        let z = p.zone();
        let a = z.find(id).unwrap();
        z.begin(a, s, 1, [30.0, 30.0], Some(who), (s.get().windup, s.get().recover));
        let before = p.life(key);
        if flees { p.w.tell(key, Up::Do { skill: skill("roll"), x: 24.0, y: 30.0, target: None }) }
        for seq in 0..20 { if flees { p.w.tell(key, Up::Step { seq, dx: -100, dy: 0 }) } p.run(1) }
        assert_eq!(p.life(key) < before, !flees, "flees: {flees}, {} -> {}", before, p.life(key));
        assert!(p.news(key).iter().any(|n| matches!(n, News::Warns { .. })));
    }
}

#[test]
fn the_roll_is_untouchable_while_it_begins() {
    let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
    let key = p.put(hero("Wick", "breaker", 5), [30.0, 30.0]);
    p.run(2);
    p.w.tell(key, Up::Do { skill: skill("roll"), x: 36.0, y: 30.0, target: None });
    p.run(1);
    let b = p.w.body(key).unwrap();
    assert!(b.clings.power(Effect::Guard) >= 1.0);
    p.run(8);
    let b = p.w.body(key).unwrap();
    assert!(b.clings.power(Effect::Guard) < 1.0);
    assert!(p.at(key)[0] > 33.0);
}

#[test]
fn what_is_asked_too_soon_waits_a_moment() {
    let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
    let key = p.put(hero("Wick", "warden", 5), [30.0, 30.0]);
    p.run(2);
    let strike = skill("warden_strike");
    let count = |p: &Play| p.news(key).iter().filter(|n| matches!(n, News::Lands { skill, .. } if *skill == strike)).count();
    let (up, down) = rules::numbers::beat(&p.w.people[&key].sheet, strike, true, 0.0);
    p.w.tell(key, Up::Do { skill: strike, x: 31.0, y: 30.0, target: None });
    let whole = ((up + down) * 20.0) as u32;
    p.run(whole.saturating_sub(4));
    p.w.tell(key, Up::Do { skill: strike, x: 31.0, y: 30.0, target: None });
    p.run(whole + 6);
    assert_eq!(count(&p), 2);
    p.run(20);
    assert_eq!(count(&p), 2, "nothing goes on by itself");
}

// Skills.

/// Uses each active skill of each class among dummies and friends, and looks for what each of its acts should do.
#[test]
fn every_act_does_what_it_says() {
    let mut seen: BTreeMap<&'static str, u32> = BTreeMap::new();
    for class in ClassId::all() {
        for s in SkillId::all().filter(|s| s.get().class == Some(class)).chain([skill("roll")]) {
            let k = s.get();
            if s != class.get().strike && s != skill("roll") && !econ::grow::active(s) { continue }
            for act in &k.acts {
                let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
                let key = p.put(hero("Wick", rules_name(class), 12), [30.0, 30.0]);
                let friend = p.put(hero("Mara", "medic", 12), [30.0, 31.5]);
                let near = if k.range > 3.0 { 3.4 } else { 1.7 };
                let stale = MonsterId::all().find(|m| m.get().family == Family::Stale && m.get().brain != Brain::Boss && !m.get().flies && m.get().speed[1] > 0.0 && m.get().radius < 0.7).unwrap();
                let foe = p.dummy(stale, 12, [30.0 + near, 30.0]);
                let other = p.dummy(stale, 12, [30.0 + near + 0.4, 31.6]);
                p.run(2);
                for id in [foe, other] { let b = p.of(id); (b.top, b.life) = (1e6, 1e6) }
                for k in [key, friend] { p.full(k); let b = p.w.body(k).unwrap(); b.life = b.top * 0.5 }
                let raises = matches!(act, Act::Raise { .. });
                if raises { let who = p.eid(friend); let z = p.zone(); let a = z.find(who).unwrap(); z.topple(a) }
                let (before, mate, start) = (p.life(key), p.life(friend), p.at(key));
                let from = [p.of(foe).x, p.of(foe).y];
                let target = if k.aim == Aim::Target { Some(if crate::cast::hostile(&k.acts) { foe } else { p.eid(friend) }) } else { None };
                p.w.tell(key, Up::Do { skill: s, x: from[0], y: from[1], target });
                let mut worst = 0.0f32;
                let mut clung = 0u32;
                let mut helped = 0u32;
                let mut turned = false;
                let mut called = false;
                for _ in 0..140 {
                    p.run(1);
                    let b = p.of(foe);
                    if !k.acts.iter().any(|a| matches!(a, Act::Push { .. })) { (b.x, b.y, b.slide) = (from[0], from[1], None) }
                    worst = worst.max(b.top - b.life);
                    clung |= b.clings.bits;
                    turned |= b.side == Side::People;
                    helped |= p.w.body(friend).unwrap().clings.bits | p.w.body(key).unwrap().clings.bits;
                    called |= p.zone().bodies.iter().any(|b| b.mind.as_ref().is_some_and(|m| m.called));
                }
                let news = p.news(key);
                let has = |list: u32, gives: &[rules::content::Given]| gives.iter().all(|g| list & 1 << g.effect as u32 != 0);
                let (what, ok) = match act {
                    Act::Strike { gives, .. } => ("strike", worst > 0.0 && has(clung, gives)),
                    Act::Shoot { gives, .. } => ("shoot", worst > 0.0 && has(clung, gives) && news.iter().any(|n| matches!(n, News::Shot { .. }))),
                    Act::Blast { power, gives, .. } => ("blast", (*power <= 0.0 || worst > 0.0) && has(clung, gives)),
                    Act::Field { power, heals, who, gives, .. } => ("field", news.iter().any(|n| matches!(n, News::Field { .. })) && if *who == rules::content::Who::Foes { (*power <= 0.0 || worst > 0.0) && has(clung, gives) } else { *heals <= 0.0 || p.life(key) > before || p.life(friend) > mate || k.range > 0.0 }),
                    Act::Dash { .. } => ("dash", { let q = p.at(key); dist(q[0], q[1], start[0], start[1]) > 0.5 }),
                    Act::Heal { amount, .. } => ("heal", *amount < 0.0 || p.life(key) > before || p.life(friend) > mate),
                    Act::Give { gives, who, .. } => ("give", turned || has(if *who == rules::content::Who::Foes { clung } else { helped }, gives)),
                    Act::Push { .. } => ("push", { let b = p.of(foe); b.far(from[0], from[1]) > 0.3 }),
                    Act::Chain { .. } => ("chain", worst > 0.0 && news.iter().any(|n| matches!(n, News::Chain { points, .. } if points.len() == 3)) && p.of(other).life < 1e6),
                    Act::Beam { .. } => ("beam", worst > 0.0 && news.iter().any(|n| matches!(n, News::Beam { .. }))),
                    Act::Summon { .. } => ("summon", called),
                    Act::Trap { .. } => ("trap", worst > 0.0 || news.iter().any(|n| matches!(n, News::Field { .. }))),
                    Act::Hack { .. } => ("hack", turned),
                    Act::Raise { .. } => ("raise", p.w.upright(friend)),
                };
                *seen.entry(what).or_default() += 1;
                assert!(ok, "{} of {}: worst {worst}, clung {clung:b}, helped {helped:b}, foe at {:?}, notes {:?}", what, k.name, { let b = p.of(foe); [b.x, b.y] }, p.notes(key));
            }
        }
    }
    assert_eq!(seen.len(), 14, "{seen:?}");
}
fn rules_name(c: ClassId) -> &'static str { &c.get().id }

#[test]
fn every_creature_lands_each_of_its_skills() {
    for kind in MonsterId::all() {
        let m = kind.get();
        for trick in m.skills.iter().chain(m.phases.iter().flat_map(|p| &p.skills)) {
            let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
            let key = p.put(hero("Wick", "warden", 20), [30.0, 30.0]);
            let gap = (trick.near + trick.far.min(trick.near + 6.0)) / 2.0 * 0.8 + trick.near * 0.2;
            let id = p.dummy(kind, m.level[0], [30.0 + gap + m.radius * m.scale + crate::BODY, 30.0]);
            p.run(2);
            p.w.body(key).unwrap().top = 1e6;
            p.w.body(key).unwrap().life = 1e6;
            let who = p.eid(key);
            let z = p.zone();
            let a = z.find(id).unwrap();
            let time = crate::cast::tempo(trick.skill, 0.0);
            z.begin(a, trick.skill, 1, [30.0, 30.0], Some(who), time);
            let (mut clung, mut least) = (0, 1e6f32);
            for _ in 0..((time.0 + time.1) * 20.0) as u32 + 120 { p.run(1); let b = p.w.body(key).unwrap(); clung |= b.clings.bits; least = least.min(b.life) }
            assert!(p.news(key).iter().any(|n| matches!(n, News::Lands { skill, .. } if *skill == trick.skill)), "{} never landed {}", m.name, trick.skill.get().name);
            if crate::cast::hostile(&trick.skill.get().acts) { let b = p.w.body(key).unwrap(); assert!(least < 1e6 || clung != 0 || b.far(30.0, 30.0) > 0.2 || matches!(trick.skill.get().acts[0], Act::Trap { .. } | Act::Shoot { .. }) || matches!(trick.skill.get().acts[0], Act::Dash { distance, .. } if distance < 0.0), "{} did nothing with {}", m.name, trick.skill.get().name) }
        }
    }
}

#[test]
fn shock_hurts_machines_and_water_more() {
    let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
    let key = p.put(hero("Wick", "operator", 10), [30.0, 30.0]);
    p.run(2);
    let stale = MonsterId::all().find(|m| m.get().resists.iter().any(|r| *r.0 == DamageKind::Shock && *r.1 < 0.0)).expect("a machine that fears shock");
    let id = p.dummy(stale, 10, [33.0, 30.0]);
    let who = p.eid(key);
    let mut sums = [0.0f32; 2];
    for (i, sum) in sums.iter_mut().enumerate() {
        let z = p.zone();
        let (a, t) = (z.find(who).unwrap(), z.find(id).unwrap());
        if i == 1 { z.bodies[t].nums.resist = [0.0; DamageKind::ALL.len()] }
        let mut blow = z.blow(a, skill("operator_arc"), 1, None);
        blow.nums.crit = 0.0;
        z.bodies[t].top = 1e6;
        for _ in 0..400 { z.bodies[t].life = 1e6; z.hit(t, &blow, 1.0, Some(DamageKind::Shock), &[]); *sum += z.bodies[t].top - z.bodies[t].life }
    }
    assert!(sums[0] > sums[1] * 1.05, "{sums:?}");
}

// Creatures.

#[test]
fn a_pack_surrounds_and_goes_in_by_turns() {
    let kind = MonsterId::all().find(|m| m.get().brain == Brain::Pack).unwrap();
    let mut p = Play::on(field(MapKind::Field, 72, 72, ""));
    let key = p.put(hero("Wick", "warden", 20), [36.0, 36.0]);
    let ids: Vec<Eid> = (0..5).map(|i| p.beast(kind, kind.get().level[0], [42.0 + i as f32 * 0.8, 35.0 + i as f32 * 0.5])).collect();
    p.run(1);
    let who = p.eid(key);
    for id in &ids { let z = p.zone(); let a = z.find(*id).unwrap(); z.notice(a, who, false) }
    let (mut crowded, mut spread, mut struck, mut looks) = (0, 0.0f32, 0, 0);
    let mut landed = 0;
    for t in 0..600 {
        { let b = p.w.body(key).unwrap(); b.top = 1e6; b.life = 1e6 }
        p.run(1);
        let z = p.zone();
        let me = &z.bodies[z.find(who).unwrap()];
        let (x, y) = (me.x, me.y);
        let mut busy = 0;
        let mut angles = vec![];
        for id in &ids {
            let b = &z.bodies[z.find(*id).unwrap()];
            if b.deed.as_ref().is_some_and(|d| d.stage != Stage::Recover) { busy += 1 }
            angles.push((b.y - y).atan2(b.x - x));
            for o in &ids { if o != id { let q = &z.bodies[z.find(*o).unwrap()]; if q.far(b.x, b.y) < (q.r + b.r) * 0.6 { crowded += 1 } } }
        }
        struck = struck.max(busy);
        if t > 160 { angles.sort_by(f32::total_cmp); let gap = angles.windows(2).map(|w| w[1] - w[0]).chain([angles[0] + std::f32::consts::TAU - angles[4]]).fold(0.0, f32::max); spread += gap; looks += 1 }
        landed = p.news(key).iter().filter(|n| matches!(n, News::Lands { who, .. } if ids.contains(who))).count();
    }
    assert!(landed > 5, "they only struck {landed} times");
    assert!(struck <= 3, "{struck} at once on somebody who is alone");
    assert!(crowded < 60, "they stood in each other for {crowded} steps");
    assert!(spread / (looks as f32) < 4.2, "the widest way out was {} on average", spread / looks as f32);
}

#[test]
fn those_who_keep_away_keep_away_and_everybody_comes_home() {
    for brain in [Brain::Skirmish, Brain::Caster, Brain::Rush, Brain::Swarm, Brain::Ambush, Brain::Hover, Brain::Stampede, Brain::Sentinel] {
        let Some(kind) = MonsterId::all().find(|m| m.get().brain == brain) else { continue };
        let mut p = Play::on(field(MapKind::Field, 96, 48, ""));
        let key = p.put(hero("Wick", "warden", 20), [20.0, 24.0]);
        let id = p.beast(kind, kind.get().level[0], [25.0, 24.0]);
        p.run(1);
        let mut gaps = vec![];
        let mut hits = 0;
        for t in 0..500 {
            { let b = p.w.body(key).unwrap(); b.top = 1e6; b.life = 1e6 }
            p.run(1);
            let me = p.at(key);
            if t > 100 && p.zone().find(id).is_some() { gaps.push(p.of(id).far(me[0], me[1])) }
        }
        hits += p.news(key).iter().filter(|n| matches!(n, News::Lands { who, .. } if *who == id)).count();
        assert!(hits > 0, "{brain:?} never struck");
        let middle = gaps.iter().sum::<f32>() / gaps.len().max(1) as f32;
        match brain { Brain::Skirmish | Brain::Caster => assert!(middle > 4.0, "{brain:?} stood at {middle}"), Brain::Rush | Brain::Swarm => assert!(middle < 4.0, "{brain:?} stood at {middle}"), _ => {} }
        // The prey goes far away.
        if p.zone().find(id).is_none() { continue }
        let gone = p.w.leave(key);
        assert!(gone.is_some());
        let far = p.put(hero("Mara", "warden", 20), [60.0, 24.0]);
        p.run(500);
        let z = p.zone();
        let b = &z.bodies[z.find(id).unwrap()];
        assert!(b.far(25.0, 24.0) < 9.0, "{brain:?} is still {} from home", b.far(25.0, 24.0));
        assert!(b.life > b.top * 0.99);
        let _ = far;
    }
}

#[test]
fn creatures_find_the_way_round_a_wall() {
    let mut p = Play::on(field(MapKind::Field, 60, 60, r#","walls":[[30,20,31,36]]"#));
    let key = p.put(hero("Wick", "warden", 20), [27.0, 28.0]);
    let kind = MonsterId::all().find(|m| m.get().brain == Brain::Rush && !m.get().flies).unwrap();
    let id = p.beast(kind, 1, [33.0, 28.0]);
    p.run(1);
    let who = p.eid(key);
    let z = p.zone();
    let a = z.find(id).unwrap();
    z.resent(a, who, Some(key), 50.0);
    let mut near = f32::MAX;
    for _ in 0..500 { { let b = p.w.body(key).unwrap(); b.top = 1e6; b.life = 1e6 } p.run(1); let me = p.at(key); near = near.min(p.of(id).far(me[0], me[1])) }
    assert!(near < 2.6, "it came to {near}");
}

#[test]
fn nobody_can_be_held_for_good() {
    let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
    let key = p.put(hero("Wick", "warden", 20), [30.0, 30.0]);
    p.run(1);
    let mut held = 0;
    for t in 0..400 {
        if t % 20 == 0 { p.w.body(key).unwrap().clings.add(crate::body::Stuck { effect: Effect::Stun, power: 1.0, left: 1.0, by: 9999, key: None }, false); }
        held += u32::from(p.w.body(key).unwrap().clings.has(Effect::Stun));
        p.run(1);
    }
    assert!(held <= 2 * 36 + 4, "held for {held} of 400 steps");
}

#[test]
fn taunts_and_holds() {
    let mut p = Play::on(field(MapKind::Hold, 60, 60, ""));
    let key = p.put(hero("Wick", "warden", 20), [30.0, 30.0]);
    let id = p.beast(monster("stray"), 1, [32.0, 30.0]);
    p.run(200);
    assert_eq!(p.life(key), p.w.body(key).unwrap().top);
    p.w.tell(key, Up::Do { skill: skill("warden_strike"), x: 32.0, y: 30.0, target: None });
    p.run(30);
    assert!(p.zone().find(id).is_some());

    let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
    let (a, b) = (p.put(hero("Wick", "warden", 20), [30.0, 30.0]), p.put(hero("Mara", "medic", 20), [36.0, 30.0]));
    let id = p.beast(monster("stray"), 1, [33.0, 30.0]);
    p.run(1);
    let (warden, medic) = (p.eid(a), p.eid(b));
    { let z = p.zone(); let i = z.find(id).unwrap(); z.resent(i, medic, Some(b), 500.0) }
    p.run(5);
    assert_eq!(p.of(id).mind.as_ref().unwrap().target, Some(medic));
    { let z = p.zone(); let (i, o) = (z.find(id).unwrap(), z.find(warden).unwrap()); let blow = z.blow(o, skill("warden_hold"), 1, None); z.cling(i, &[rules::content::Given { effect: Effect::Taunted, power: 1.0, seconds: 4.0 }], &blow, 0.0) }
    p.run(6);
    assert_eq!(p.of(id).mind.as_ref().unwrap().target, Some(warden));
}

#[test]
fn a_den_fills_again_out_of_sight() {
    let mut p = Play::on(field(MapKind::Field, 120, 60, r#","spawns":[{"monster":"stray","area":[10,10,12,40],"count":6,"pack":[2,3],"respawn":4}]"#));
    let key = p.put(hero("Wick", "warden", 20), [20.0, 30.0]);
    p.run(2);
    assert_eq!(p.zone().bodies.len(), 7);
    let all: Vec<Eid> = p.zone().bodies.iter().filter(|b| b.mind.is_some()).map(|b| b.id).collect();
    for id in all { let z = p.zone(); let a = z.find(id).unwrap(); z.topple(a) }
    p.run(400);
    assert_eq!(p.zone().bodies.iter().filter(|b| b.alive() && b.mind.is_some()).count(), 0, "somebody came back under the eyes of a person");
    let c = p.w.leave(key).unwrap();
    p.put(c, [90.0, 30.0]);
    p.run(500);
    assert_eq!(p.zone().bodies.iter().filter(|b| b.alive() && b.mind.is_some()).count(), 6);
}

// Loot, death, ways.

#[test]
fn loot_is_its_owners_for_a_while() {
    let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
    let (a, b) = (p.put(hero("Wick", "warden", 3), [30.0, 30.0]), p.put(hero("Mara", "medic", 3), [30.0, 34.0]));
    p.run(1);
    let mut xp = 0;
    for _ in 0..40 {
        let id = p.dummy(monster("stray"), 3, [33.0, 30.0]);
        let who = p.eid(a);
        let z = p.zone();
        let i = z.find(id).unwrap();
        z.wound(i, 1e6, DamageKind::Blunt, false, who, Some(a));
        p.run(1);
        xp += p.news(a).iter().filter(|n| matches!(n, News::Xp { .. })).count();
        p.out.clear();
    }
    assert!(xp >= 40);
    p.run(4);
    let sees = |p: &Play, key: Key| p.w.zones[0].things.iter().enumerate().filter(|(i, t)| matches!(t.what, What::Loot { .. }) && p.w.zones[0].may_see(*i, key, &[])).count();
    let (mine, theirs) = (sees(&p, a), sees(&p, b));
    assert!(mine > 5 && theirs == 0, "{mine} and {theirs}");
    p.run(41 * TICKS);
    assert!(sees(&p, b) > 0);
    let id = p.w.zones[0].things.iter().find(|t| matches!(t.what, What::Loot { thing: Some(_), .. })).unwrap().id;
    let before: u32 = p.w.people[&b].c.bag.iter().flatten().map(|s| u32::from(s.count)).sum();
    assert!(p.w.pick(b, id));
    assert!(p.w.people[&b].c.bag.iter().flatten().map(|s| u32::from(s.count)).sum::<u32>() > before);
    p.run(200 * TICKS);
    assert_eq!(sees(&p, a), 0);
}

#[test]
fn falling_getting_up_and_waking_at_home() {
    let maps = vec![field(MapKind::Field, 60, 60, ""), field(MapKind::Hold, 60, 60, "")];
    let (wild, hold) = (maps[0].id, maps[1].id);
    let mut p = Play::new(maps);
    let mut c = hero("Wick", "warden", 5);
    (c.home, c.xp) = (hold, 100);
    let key = p.put(c, [30.0, 30.0]);
    let mate = p.put(hero("Mara", "medic", 5), [31.0, 30.0]);
    p.run(1);
    let fall = |p: &mut Play| { let who = p.eid(key); let z = p.zone(); let a = z.find(who).unwrap(); z.topple(a) };
    fall(&mut p);
    p.run(1);
    assert!(!p.w.upright(key));
    let who = p.eid(key);
    p.w.tell(mate, Up::Touch { who });
    p.run(70);
    assert!(p.w.upright(key), "{:?}", p.notes(mate));
    assert!(p.life(key) > 5.0);
    // Who leaves while down is still down on coming back.
    fall(&mut p);
    p.run(100);
    let c = p.w.leave(key).unwrap();
    let key = p.w.enter(c, Hand::Person);
    p.run(1);
    assert!(!p.w.upright(key));
    let left = p.w.glance(key).unwrap().down.unwrap();
    assert!((13.0..16.1).contains(&left), "{left}");
    p.run(17 * TICKS);
    let c = p.w.character(key).unwrap();
    assert_eq!((c.map, c.deaths), (hold, 1));
    assert!(p.w.upright(key));
    assert_ne!(wild, hold);
}

#[test]
fn portals_carry_and_flags_hold_them_shut() {
    rules::content();
    let ids: Vec<MapId> = MapId::all().filter(|m| m.get().kind == MapKind::Field).collect();
    let (a, b) = (name(ids[0]), name(ids[1]));
    let one = plot(MapKind::Field, 0, 60, 60, &format!(r#","portals":[{{"to":"{b}","area":[50,28,2,4],"arrive":[5,9],"label":"East"}},{{"to":"{b}","area":[10,28,2,4],"arrive":[5,9],"label":"West","needs":"key"}}]"#));
    let two = plot(MapKind::Field, 1, 60, 60, &format!(r#","portals":[{{"to":"{a}","area":[2,8,1,2],"arrive":[47,30],"label":"Back"}}]"#));
    let mut p = Play::new(vec![one, two]);
    let key = p.put(hero("Wick", "warden", 5), [30.0, 30.0]);
    p.run(2);
    assert!(p.w.errand(key, Errand::Go { x: 11.0, y: 30.0 }).is_ok());
    p.run(200);
    assert_eq!(p.w.character(key).unwrap().map, ids[0]);
    assert!(p.notes(key).iter().any(|n| n.contains("shut")));
    assert!(p.w.errand(key, Errand::Travel { to: ids[1] }).is_ok());
    p.out.clear();
    p.run(400);
    assert_eq!(p.w.character(key).unwrap().map, ids[1]);
    let order: Vec<&Down> = p.out.iter().map(|o| &o.1).skip_while(|d| !matches!(d, Down::Enter { .. })).collect();
    assert!(matches!(order[1], Down::Me(_)));
    assert_eq!(p.w.zones[0].bodies.len(), 0);
    assert_eq!(p.w.glance(key).unwrap().task.unwrap().state, State::Done);
}

// What clients hear.

#[test]
fn frames_add_up_to_the_truth() {
    let mut p = Play::on(field(MapKind::Field, 120, 60, r#","spawns":[{"monster":"stray","area":[10,10,100,40],"count":30,"pack":[2,3],"respawn":10}],"nodes":[],"walls":[[40,20,41,40]]"#));
    let keys: Vec<Key> = (0..6).map(|i| p.put(hero(&format!("P{i}"), ["warden", "medic", "outrider"][i % 3], 6), [20.0 + i as f32 * 12.0, 30.0])).collect();
    let mut views: Vec<BTreeMap<Eid, (Seen, Intro)>> = vec![BTreeMap::new(); keys.len()];
    let mut dice = Dice::new(3);
    let mut bytes = 0usize;
    for t in 0..2400u32 {
        for k in &keys {
            if t % 100 == 0 { let to = [dice.between(4.0, 116.0), dice.between(4.0, 56.0)]; let _ = p.w.errand(*k, if dice.roll() < 0.5 { Errand::Go { x: to[0], y: to[1] } } else { Errand::Hunt { monster: None, count: 3 } }); }
        }
        p.run(1);
        for (key, down) in std::mem::take(&mut p.out) {
            let v = &mut views[keys.iter().position(|k| *k == key).unwrap()];
            match down {
                Down::Enter { .. } => v.clear(),
                Down::Frame(f) => {
                    bytes += 24 + f.seen.len() * 16;
                    for g in f.gone { assert!(v.remove(&g).is_some(), "{g} was never there") }
                    for mut s in f.seen { let intro = s.intro.take().map(|i| *i).or_else(|| v.get(&s.id).map(|o| o.1.clone())).expect("an introduction"); v.insert(s.id, (s, intro)); }
                }
                _ => {}
            }
        }
        if t % 2 == 0 && p.w.tick % rules::PACE == 0 {
            for (i, k) in keys.iter().enumerate() {
                let at = p.at(*k);
                let me = p.eid(*k);
                let z = &p.w.zones[0];
                for b in z.bodies.iter().filter(|b| b.far(at[0], at[1]) < 23.9) { let s = &views[i].get(&b.id).unwrap_or_else(|| panic!("{} is missing at {t}", b.id)).0; assert_eq!((s.x, s.y, s.doing), (b.x, b.y, b.doing), "{} at {t}, me {me}", b.id) }
                for id in views[i].keys() { assert!(z.find(*id).is_some() || z.thing(*id).is_some(), "{id} is a ghost") }
            }
        }
    }
    println!("{} bytes a second for each", bytes / 120 / keys.len());
}

#[test]
fn a_change_of_hands_is_seen_at_once() {
    for odd in 0..2 {
        let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
        let (a, b) = (p.put(hero("Wick", "warden", 3), [30.0, 30.0]), p.put(hero("Mara", "medic", 3), [30.0, 34.0]));
        p.run(4 + odd);
        p.out.clear();
        p.w.hand(a, Hand::Agent);
        p.run(2);
        let who = p.eid(a);
        assert!(p.out.iter().any(|o| o.0 == b && matches!(&o.1, Down::Frame(f) if f.seen.iter().any(|s| s.id == who && matches!(s.intro.as_deref(), Some(Intro::Player { agent: true, .. }))))), "after {odd}");
    }
}

#[test]
fn crews_share_and_talk() {
    let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
    let (a, b, c) = (p.put(hero("Wick", "warden", 3), [30.0, 30.0]), p.put(hero("Mara", "medic", 3), [30.0, 34.0]), p.put(hero("Oda", "burner", 3), [34.0, 34.0]));
    p.w.tell(a, Up::Crew(Crew::Invite { name: "mara".into() }));
    p.w.tell(b, Up::Crew(Crew::Accept));
    p.run(2);
    assert!(matches!(p.out.iter().rev().find(|o| o.0 == b && matches!(o.1, Down::Crew { .. })), Some((_, Down::Crew { people })) if people.len() == 2));
    p.out.clear();
    let id = p.dummy(monster("stray"), 3, [33.0, 30.0]);
    let who = p.eid(a);
    let z = p.zone();
    let i = z.find(id).unwrap();
    z.wound(i, 1e6, DamageKind::Blunt, false, who, Some(a));
    p.run(2);
    let xp = |p: &Play, k: Key| p.news(k).iter().find_map(|n| if let News::Xp { amount } = n { Some(*amount) } else { None });
    assert_eq!(xp(&p, a), xp(&p, b));
    assert!(xp(&p, a).is_some() && xp(&p, c).is_none());
    p.out.clear();
    p.w.tell(a, Up::Say { on: rules::wire::Channel::Crew, text: "here".into() });
    p.w.tell(c, Up::Say { on: rules::wire::Channel::Crew, text: "me too".into() });
    p.run(1);
    let heard = |p: &Play, k: Key| p.out.iter().filter(|o| o.0 == k && matches!(o.1, Down::Said { .. })).count();
    assert_eq!((heard(&p, a), heard(&p, b), heard(&p, c)), (1, 1, 0));
    p.out.clear();
    for _ in 0..50 { p.w.tell(c, Up::Say { on: rules::wire::Channel::World, text: "spam".into() }) }
    assert!({ p.run(1); heard(&p, a) } <= 2);
    // Somebody who leaves the world keeps the place.
    let gone = p.w.leave(b).unwrap();
    p.run(20);
    assert!(p.w.glance(a).unwrap().crew.iter().any(|m| m.name == "Mara" && !m.online));
    let b = p.w.enter(gone, Hand::Agent);
    p.run(2);
    assert!(p.w.glance(b).unwrap().crew.iter().all(|m| m.online));
    p.w.tell(a, Up::Crew(Crew::Leave));
    p.run(2);
    assert!(p.w.glance(b).unwrap().crew.is_empty());
}

#[test]
fn ten_past_four() {
    let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
    let key = p.put(hero("Wick", "warden", 20), [30.0, 30.0]);
    let stale = MonsterId::all().find(|m| m.get().family == Family::Stale && m.get().brain == Brain::Rush).unwrap();
    let id = p.beast(stale, stale.get().level[0], [33.0, 30.0]);
    p.w.set_hour(4.0 * 3600.0 + 590.0);
    p.run(20);
    assert!(p.out.iter().any(|o| matches!(o.1, Down::Eleven { .. })));
    p.run(10);
    let at = [p.of(id).x, p.of(id).y];
    let life = p.life(key);
    p.run(180);
    assert_eq!(at, [p.of(id).x, p.of(id).y]);
    assert!(p.life(key) >= life);
    p.run(100);
    assert!(p.life(key) < life || at != [p.of(id).x, p.of(id).y], "it never woke");
}

#[test]
fn work_takes_time_and_breaks_when_one_walks() {
    rules::content();
    let recipe = rules::content::RecipeId::all().filter(|r| econ::make::may_craft(&stocked(*r), *r, r.get().station).is_ok()).min_by_key(|r| r.0).expect("a recipe for beginners");
    let station = recipe.get().station;
    let node = NodeId::all().find(|n| econ::make::may_gather(&stocked(recipe), *n).is_ok()).expect("a node for beginners");
    let mut p = Play::on(field(MapKind::Field, 60, 60, &format!(r#","stations":[["{}",30,30]],"nodes":[["{}",36,30]]"#, station.get().id, node.get().id)));
    let key = p.put(stocked(recipe), [30.0, 31.2]);
    p.run(2);
    let made = |p: &Play| p.out.iter().filter(|o| matches!(o.1, Down::Worked { .. })).count();
    let whole = (econ::make::seconds(&p.w.people[&key].c, recipe) * 20.0) as u32;
    p.w.tell(key, Up::Craft { recipe, count: 2 });
    p.run(whole / 2);
    p.w.tell(key, Up::Step { seq: 1, dx: 0, dy: 100 });
    p.run(whole * 3);
    assert_eq!(made(&p), 0, "walking did not break it");
    let what = recipe.get().gives.0;
    let had = p.w.people[&key].c.holds(what);
    p.out.clear();
    p.w.tell(key, Up::Craft { recipe, count: 2 });
    p.run(4);
    p.w.tell(key, Up::Do { skill: skill("warden_strike"), x: 40.0, y: 31.2, target: None });
    p.run(whole.max(30));
    assert!(matches!(p.out.iter().rev().find(|o| matches!(o.1, Down::Working { .. })), Some((_, Down::Working { left: 0, .. }))), "nobody told that a blow broke the work");
    assert_eq!(made(&p), 0);
    p.w.tell(key, Up::Craft { recipe, count: 2 });
    p.run(whole * 2 + 10);
    assert_eq!(made(&p), 2, "{:?}", p.notes(key));
    assert_eq!(p.w.people[&key].c.holds(what), had + 2 * u32::from(recipe.get().gives.1));
    p.w.errand(key, Errand::Gather { who: None }).unwrap();
    let charges = u32::from(node.get().charges.max(1));
    p.run(((econ::make::gather_seconds(&p.w.people[&key].c, node) * charges as f32 + 8.0) * 20.0) as u32);
    let got = p.news(key).iter().filter(|n| matches!(n, News::TradeXp { trade, .. } if *trade == node.get().trade)).count() as u32;
    assert!(got >= charges, "{got} of {charges}: {:?}", p.w.glance(key).unwrap().task);
    let left = p.w.zones[0].things.iter().find_map(|t| if let What::Node { left, .. } = t.what { Some(left) } else { None });
    assert_eq!(left, Some(0));
    p.run((node.get().respawn * 20.0) as u32 + 20);
    let left = p.w.zones[0].things.iter().find_map(|t| if let What::Node { left, .. } = t.what { Some(left) } else { None });
    assert_eq!(left.map(u32::from), Some(charges));
}
/// Somebody with what a recipe takes, three times.
fn stocked(r: rules::content::RecipeId) -> Character {
    let mut c = hero("Wick", "warden", 5);
    c.bag.fill(None);
    c.cells = 1000;
    for s in &r.get().takes { let _ = econ::bag::give(&mut c, Stack::new(s.0, s.1 * 3)); }
    c
}

#[test]
fn bosses_change_grow_with_company_and_mend_alone() {
    for kind in MonsterId::all().filter(|m| m.get().brain == Brain::Boss) {
        let m = kind.get();
        let mut p = Play::on(field(MapKind::Field, 96, 96, ""));
        let keys: Vec<Key> = (0..4).map(|i| p.put(hero(&format!("P{i}"), ["warden", "medic", "burner", "outrider"][i], 20), [46.0 + i as f32 * 2.0, 40.0])).collect();
        let id = p.beast(kind, m.level[0], [48.0, 48.0]);
        p.run(1);
        let whole = p.of(id).top;
        let hold = |p: &mut Play| for k in &keys { if let Some(b) = p.w.body(*k) { (b.top, b.life) = (1e6, 1e6) } };
        for _ in 0..60 { hold(&mut p); p.run(1) }
        assert!((p.of(id).top / whole - 3.25).abs() < 0.01, "{} has {} of {whole}", m.name, p.of(id).top);
        for phase in &m.phases {
            let b = p.of(id);
            b.life = b.top * (phase.below - 0.02);
            for _ in 0..160 { hold(&mut p); let b = p.of(id); b.life = b.life.max(b.top * (phase.below - 0.03)); p.run(1) }
            if !phase.says.is_empty() { assert!(p.news(keys[0]).iter().any(|n| matches!(n, News::Line { text, .. } if *text == phase.says)), "{} never said {}", m.name, phase.says) }
        }
        let landed = p.news(keys[0]).iter().filter(|n| matches!(n, News::Lands { who, .. } if *who == id)).count();
        assert!(landed >= 3, "{} landed {landed}", m.name);
        for k in &keys { p.w.leave(*k); }
        p.put(hero("Mara", "medic", 20), [8.0, 8.0]);
        p.run(600);
        let b = p.of(id);
        assert!((b.top - whole).abs() < 1.0 && b.life == b.top, "{} is left with {} of {whole}", m.name, b.life);
    }
}

#[test]
fn a_thing_goes_to_another_character_or_stays() {
    use crate::Other;
    let mut p = Play::on(field(MapKind::Hold, 60, 60, ""));
    let (a, b) = (p.put(stocked(rules::content::RecipeId(0)), [30.0, 30.0]), p.put(hero("Mara", "medic", 5), [32.0, 30.0]));
    p.run(2);
    let thing = p.w.character(a).unwrap().bag[0].clone().unwrap();
    assert!(p.w.pass(a, Place::Bag(0), 1, Other::Here(b)).is_err(), "away from the lockers");
    p.w.people.get_mut(&a).unwrap().desk = Some((rules::content::Desk::Stash, None));
    let mut away = hero("Oda", "burner", 5);
    away.stash.fill(Some(Stack::new(thing.item, thing.item.get().stack.max(1))));
    let before = p.w.character(a).unwrap().clone();
    assert!(p.w.pass(a, Place::Bag(0), 1, Other::Away(&mut away)).unwrap_err().contains("no room"));
    assert!(p.w.pass(a, Place::Worn(rules::content::Slot::Body), 1, Other::Here(b)).is_err() && p.w.pass(a, Place::Bag(35), 1, Other::Here(b)).is_err() && p.w.pass(a, Place::Bag(0), 1, Other::Here(a)).is_err());
    assert_eq!(p.w.character(a).unwrap().bag, before.bag);
    away.stash.fill(None);
    p.w.pass(a, Place::Bag(0), 1, Other::Away(&mut away)).unwrap();
    p.w.pass(a, Place::Bag(0), 1, Other::Here(b)).unwrap();
    let kept = |c: &Character| c.stash.iter().flatten().filter(|s| s.item == thing.item).map(|s| u32::from(s.count)).sum::<u32>();
    assert_eq!((kept(&away), kept(p.w.character(b).unwrap())), (1, 1));
    assert_eq!(p.w.character(a).unwrap().holds(thing.item) + 2, before.holds(thing.item));
}

/// The same, in what somebody of that level has found by then.
fn dressed(name: &str, of: &str, level: u8) -> Character { outfit(name, of, level, 0) }

/// The same with other luck in what it wears.
fn outfit(name: &str, of: &str, level: u8, luck: u32) -> Character {
    let mut c = hero(name, of, level);
    // The points of their levels go into what the class is best at, and the rest into grit.
    let mut grown = Character::new(name.into(), c.class, 0, c.map, [0.0; 2]);
    while grown.level < level { let need = rules::numbers::need(grown.level); econ::grow::xp(&mut grown, need); }
    let best = (0..4).max_by_key(|&i| (c.class.get().attributes[i], 4 - i)).unwrap();
    c.points = grown.points;
    for i in 0..c.points { let _ = econ::grow::raise(&mut c, if i % 5 < 3 { best as u8 } else { 2 }); }
    let trade = (u32::from(level) * 6 / 10).clamp(1, 20) as u8;
    for t in rules::content::TradeId::all() { c.trades.insert(t, (1..trade).map(rules::numbers::trade_need).sum()); }
    let mut dice = Dice::new(u32::from(level) * 31 + u32::from(c.class.0) + luck * 1009);
    for _ in 0..1500 {
        let Some(t) = econ::make::gear([1, level], 0.0, Some(c.class), &mut dice) else { continue };
        let Some(slot) = rules::numbers::slot_of(t.item.get().kind) else { continue };
        if econ::bag::may_wear(&c, &t, slot).is_ok() && c.worn[slot as usize].as_ref().is_none_or(|w| w.item.get().level < t.item.get().level) { c.worn[slot as usize] = Some(t) }
    }
    econ::grow::heal(&mut c);
    c
}

#[test]
fn a_porter_fetches_what_was_handed_to_it() {
    use crate::{Order, State};
    let Some(map) = real("halfway") else { return println!("the map is not there yet") };
    let mut p = Play::on(map);
    let mut c = dressed("Crate", "porter", 5);
    let rag = ItemId::find("rag").unwrap();
    let iron = ItemId::find("scrap_iron").unwrap();
    c.stash.fill(None);
    for i in 0..20 { c.stash[i] = Some(Stack::new(if i < 2 { rag } else { iron }, if i < 2 { rag } else { iron }.get().stack)) }
    let has = |c: &Character, i: ItemId| c.bag.iter().chain(&c.stash).flatten().filter(|s| s.item == i).map(|s| u32::from(s.count)).sum::<u32>();
    let (rags, irons) = (has(&c, rag), has(&c, iron));
    c.at = p.w.zones[0].map.start;
    let at = c.at;
    let k = p.put(c, at);
    p.run(1);
    p.w.work(k, plan(vec![Order::Fetch { item: Some(rag) }], Some(1))).unwrap();
    p.run(60 * TICKS);
    let c = p.w.character(k).unwrap();
    assert_eq!((p.w.shift(k).unwrap().state, c.holds(rag), c.holds(iron)), (State::Done, rags, 0), "{:?}", p.w.shift(k));
    p.w.work(k, plan(vec![Order::Fetch { item: None }], Some(1))).unwrap();
    p.run(60 * TICKS);
    let c = p.w.character(k).unwrap();
    let carry = rules::numbers::sheet(c).get(rules::content::Stat::Carry);
    assert!(c.holds(iron) > 0 && c.weight() <= carry + 0.01, "{} of {carry}", c.weight());
    assert_eq!((has(c, rag), has(c, iron)), (rags, irons));
    // An empty locker is waited at, and does not end the work.
    p.w.people.get_mut(&k).unwrap().c.stash.fill(None);
    p.w.work(k, plan(vec![Order::Fetch { item: None }, Order::Charge], None)).unwrap();
    p.run(600 * TICKS);
    let s = p.w.shift(k).unwrap();
    assert!(s.state == State::Going && s.round >= 10, "{s:?}");
}

fn plan(orders: Vec<crate::Order>, rounds: Option<u16>) -> crate::Plan { crate::Plan { orders, rounds, hours: None } }

#[test]
fn a_hand_away_from_a_hold_lives_on_cells() {
    let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
    let (hand, person) = (p.put(hero("Crate", "porter", 5), [30.0, 30.0]), p.put(hero("Mara", "medic", 5), [40.0, 30.0]));
    p.w.owner(hand, Some("Mara".into()));
    p.run(2);
    assert!(p.out.iter().any(|(k, d)| *k == person && matches!(d, Down::Frame(f) if f.seen.iter().any(|s| matches!(s.intro.as_deref(), Some(Intro::Player { of: Some(o), .. }) if o == "Mara")))), "nobody was told whose hand it is");
    let charge = |p: &Play| { let (_, z, a) = p.w.whose(hand).unwrap(); z.bodies[a].charge };
    let before = charge(&p);
    p.run(100 * TICKS);
    assert!((before - charge(&p) - 10.0).abs() < 0.2, "{before} came to {}", charge(&p));
    let pace = |p: &Play| { let (_, z, a) = p.w.whose(hand).unwrap(); z.bodies[a].stride(true) };
    let (whole, eid) = (pace(&p), p.eid(hand));
    let i = p.zone().find(eid).unwrap();
    p.zone().bodies[i].charge = 0.0;
    assert!((pace(&p) * 2.0 - whole).abs() < 1e-4);
    let other = p.w.character(hand).unwrap().skills.iter().map(|s| s.0).find(|s| econ::grow::active(*s)).unwrap();
    p.w.tell(hand, Up::Do { skill: other, x: 31.0, y: 30.0, target: None });
    p.run(2);
    assert!(p.zone().bodies[i].deed.is_none(), "it had more than its strike");
    p.w.tell(hand, Up::Do { skill: skill("porter_strike"), x: 31.0, y: 30.0, target: None });
    p.run(2);
    assert!(p.zone().bodies[i].deed.is_some(), "it had no strike");
    p.run(40);
    let at = p.w.character(hand).unwrap().bag.iter().position(|s| s.as_ref().is_some_and(|s| s.item == ItemId::find("warm_cell").unwrap())).expect("a hand begins with cells");
    p.w.tell(hand, Up::Use { at: Place::Bag(at as u8) });
    p.run(2);
    assert!(charge(&p) > 5.0 && (pace(&p) - whole).abs() < 1e-4);
    // In a hold it comes back by itself only to those who have neither a cell nor the price of one.
    for (cells, bag, back) in [(0, false, true), (0, true, false), (500, false, false)] {
        let mut p = Play::on(field(MapKind::Hold, 60, 60, ""));
        let mut c = hero("Crate", "porter", 5);
        (c.charge, c.cells) = (0.0, cells);
        if !bag { c.bag.fill(None) }
        let k = p.put(c, [30.0, 30.0]);
        p.run(20 * TICKS);
        assert_eq!(charge_of(&p, k) > 20.0, back, "{cells} cells, a warm one: {bag}, charge {}", charge_of(&p, k));
    }
}

fn charge_of(p: &Play, k: Key) -> f32 { let (_, z, a) = p.w.whose(k).unwrap(); z.bodies[a].charge }

/// A hand in a hold of the real maps, with nothing but what it wears.
fn employed(p: &mut Play, name: &str, of: &str, level: u8, cells: u32) -> Key {
    let mut c = dressed(name, of, level);
    let map = p.w.zones[0].map.id;
    (c.map, c.home, c.cells) = (map, map, cells);
    c.bag.fill(None);
    c.stash.fill(None);
    let k = p.w.enter(c, Hand::Agent);
    p.run(2);
    assert!(p.w.character(k).is_some(), "{name} is not in {} after two steps: {:?}", map.get().name, p.out.iter().rev().take(6).collect::<Vec<_>>());
    k
}

/// Runs work to its end, at most so many seconds.
fn finish(p: &mut Play, k: Key, orders: Vec<crate::Order>, rounds: Option<u16>, seconds: u32) -> (crate::Shift, crate::Tally) {
    p.w.report(k);
    p.w.work(k, plan(orders, rounds)).unwrap();
    for _ in 0..seconds { p.run(TICKS); p.out.clear(); if p.w.shift(k).unwrap().state != crate::State::Going { break } }
    (p.w.shift(k).unwrap(), p.w.report(k).unwrap())
}
fn holds() -> Vec<Map> { all_real().into_iter().filter(|m| m.id.get().kind == MapKind::Hold).collect() }

#[test]
fn a_limit_is_kept_and_is_no_failure() {
    use crate::{Order, Plan, State};
    let Some(map) = real("halfway") else { return println!("the map is not there yet") };
    let rag = ItemId::find("rag").unwrap();
    let id = map.id;
    let mut p = Play::on(map);
    let k = employed(&mut p, "Crate", "porter", 10, 500);
    for bad in [0.0, -1.0, f32::NAN, f32::INFINITY] {
        for o in [Order::Buy { item: rag, count: 1, most: Some(bad) }, Order::Sell { item: None, keep: 0, least: Some(bad) }] { assert!(p.w.work(k, Plan { orders: vec![o], rounds: None, hours: None }).is_err(), "{bad}") }
    }
    let quote = |p: &Play, n: u16, buy: bool| p.w.exchanges[&id].quote(rag, n, buy, true).unwrap() as f32 / f32::from(n);
    // Too dear: nothing is bought, and after two rounds there was nothing to do.
    let (s, t) = finish(&mut p, k, vec![Order::Buy { item: rag, count: 40, most: Some(0.5) }], None, 200);
    assert_eq!((s.state, s.round, t.spent, p.w.character(k).unwrap().holds(rag)), (State::Failed, 2, 0, 0), "{}", s.note);
    assert!(s.note.contains("for two rounds") && s.note.contains("limit 0.5"), "{}", s.note);
    assert!(t.left_out.iter().any(|(why, n)| why.starts_with("Rags stand at ") && why.ends_with(", limit 0.5") && *n == 2), "{:?}", t.left_out);
    // The price climbs with each one that is bought: it takes as many as the limit allows, on average.
    let most = quote(&p, 12, true) + 0.02;
    let (s, t) = finish(&mut p, k, vec![Order::Buy { item: rag, count: 200, most: Some(most) }], Some(1), 200);
    let n = p.w.character(k).unwrap().holds(rag);
    assert!(s.state == State::Done && (12..200).contains(&n) && t.spent as f32 <= most * n as f32 + 0.01, "{n} for {} at {most}: {}", t.spent, s.note);
    // The same for a sale.
    let (s, t) = finish(&mut p, k, vec![Order::Sell { item: Some(rag), keep: 0, least: Some(9.0) }], None, 200);
    assert_eq!((s.state, t.earned, p.w.character(k).unwrap().holds(rag)), (State::Failed, 0, n), "{}", s.note);
    assert!(s.note.contains("Rags stand at") && s.note.contains("limit 9.0"), "{}", s.note);
    let _ = econ::bag::give(&mut p.w.people.get_mut(&k).unwrap().c, Stack::new(rag, 60));
    let before = p.w.character(k).unwrap().holds(rag);
    let least = quote(&p, 10, false) - 0.02;
    let (s, t) = finish(&mut p, k, vec![Order::Sell { item: Some(rag), keep: 0, least: Some(least) }], Some(1), 200);
    let gone = before - p.w.character(k).unwrap().holds(rag);
    assert!(s.state == State::Done && (10..before).contains(&gone) && t.earned as f32 >= least * gone as f32 - 0.01, "{gone} of {before} for {} at {least}: {}", t.earned, s.note);
    // A list that finds other work goes on beside a limit that is never met.
    let (s, _) = finish(&mut p, k, vec![Order::Buy { item: rag, count: 999, most: Some(0.5) }, Order::Buy { item: ItemId::find("warm_cell").unwrap(), count: 1, most: None }, Order::Sell { item: Some(ItemId::find("warm_cell").unwrap()), keep: 0, least: None }], Some(4), 400);
    assert!(s.round > 2 || s.note.contains("lost cells"), "{} rounds: {}", s.round, s.note);
}

#[test]
fn a_hand_pays_for_its_charge_when_it_can() {
    use crate::{Order, State};
    rules::content();
    let warm = ItemId::find("warm_cell").unwrap();
    for map in holds() {
        let id = map.id;
        let name = &id.get().name;
        let mut p = Play::on(map);
        let k = employed(&mut p, "Crate", "porter", 5, 200);
        let full = p.w.whose(k).map(|(_, z, a)| z.bodies[a].full).unwrap();
        let empty = |p: &mut Play| p.w.body(k).unwrap().charge = 0.0;
        let needs = (full / crate::shift::CELL).ceil() as u32;
        // Out of the bag.
        let _ = econ::bag::give(&mut p.w.people.get_mut(&k).unwrap().c, Stack::new(warm, 5));
        empty(&mut p);
        let (s, t) = finish(&mut p, k, vec![Order::Charge], Some(1), 120);
        assert_eq!((s.state, t.spent), (State::Done, 0), "{name}: {}", s.note);
        assert!((1..=needs).contains(&t.used[&warm]) && charge_of(&p, k) > full - 60.0, "{name}: {:?}, charge {} of {full}", t.used, charge_of(&p, k));
        // Bought here, with the charge for handling.
        p.w.people.get_mut(&k).unwrap().c.bag.fill(None);
        empty(&mut p);
        let price = p.w.exchanges[&id].quote(warm, 1, true, true).unwrap();
        let (s, t) = finish(&mut p, k, vec![Order::Charge], Some(1), 240);
        assert!(s.state == State::Done && t.spent >= u64::from(price) && t.handling > 0 && t.used[&warm] >= 1 && charge_of(&p, k) > full - 60.0, "{name}: {t:?}, {}", s.note);
        // For nothing, with neither.
        p.w.people.get_mut(&k).unwrap().c.cells = 0;
        p.w.people.get_mut(&k).unwrap().c.bag.fill(None);
        empty(&mut p);
        p.run(TICKS);
        let (s, t) = finish(&mut p, k, vec![Order::Charge], Some(1), 240);
        assert!(s.state == State::Done && t.spent == 0 && t.used.is_empty() && charge_of(&p, k) > full * 0.9, "{name}: {t:?}, {}", s.note);
    }
}

/// Whatever a hand holds and owns, a hold gives it charge again.
#[test]
fn no_hand_is_stuck_without_charge() {
    use crate::Order;
    let (warm, iron) = (ItemId::find("warm_cell").unwrap(), ItemId::find("scrap_iron").unwrap());
    for map in holds() {
        for of in ["porter", "fitter", "lookout"] {
            for cells in [0, 1, 6, 9, 500] {
                for stocked in [true, false] {
                    let id = map.id;
                    let mut p = Play::on(map.clone());
                    let k = employed(&mut p, "Crate", of, 1, cells);
                    if !stocked { p.w.exchanges.get_mut(&id).unwrap().shelves.retain(|s| s.item != warm) }
                    p.w.body(k).unwrap().charge = 0.0;
                    p.run(TICKS);
                    let (s, _) = finish(&mut p, k, vec![Order::Charge], Some(1), 300);
                    assert!(charge_of(&p, k) > 30.0, "{of} in {} with {cells} cells, cells on the shelf: {stocked}: charge {}, {}", id.get().name, charge_of(&p, k), s.note);
                }
            }
        }
    }
    // A full bag has no room for a cell. It says so, and what is sold or handed over makes room.
    let Some(map) = real("halfway") else { return };
    let mut p = Play::on(map);
    let k = employed(&mut p, "Crate", "fitter", 1, 100);
    p.w.people.get_mut(&k).unwrap().c.bag.fill(Some(Stack::new(iron, iron.get().stack)));
    p.w.body(k).unwrap().charge = 0.0;
    p.run(TICKS);
    let (_, t) = finish(&mut p, k, vec![Order::Charge], Some(1), 300);
    assert!(t.left_out.contains_key("Charging: it has no room for a cell."), "{t:?}");
    finish(&mut p, k, vec![Order::Sell { item: Some(iron), keep: 0, least: None }, Order::Charge], Some(1), 600);
    assert!(charge_of(&p, k) > 30.0, "{}", charge_of(&p, k));
}

#[test]
fn a_hand_has_its_gear_mended() {
    use crate::{Order, State};
    for map in holds() {
        let name = map.id.get().name.clone();
        let mut p = Play::on(map);
        let k = employed(&mut p, "Spool", "fitter", 10, 5000);
        let wear = |p: &mut Play| for s in p.w.people.get_mut(&k).unwrap().c.worn.iter_mut().flatten() { s.wear = 40 };
        let worn = |p: &Play| p.w.character(k).unwrap().worn.iter().flatten().map(|s| u32::from(s.wear)).sum::<u32>();
        wear(&mut p);
        let bill = econ::make::bill(p.w.character(k).unwrap(), None);
        let (s, t) = finish(&mut p, k, vec![Order::Mend], Some(1), 240);
        assert_eq!((s.state, worn(&p), t.spent), (State::Done, 0, u64::from(bill.cells)), "{name}: {} {t:?}", s.note);
        // Parts of the bag make it cheaper, and are gone.
        wear(&mut p);
        let parts: Vec<ItemId> = p.w.character(k).unwrap().worn.iter().flatten().filter_map(|s| rules::content().recipes.iter().find(|r| r.gives.0 == s.item)).flat_map(|r| r.takes.iter().map(|t| t.0)).collect();
        for i in parts.iter().take(12) { let _ = econ::bag::give(&mut p.w.people.get_mut(&k).unwrap().c, Stack::new(*i, i.get().stack.min(9))); }
        let count = |p: &Play| parts.iter().map(|i| p.w.character(k).unwrap().holds(*i)).sum::<u32>();
        let had = count(&p);
        let (s, t) = finish(&mut p, k, vec![Order::Mend], Some(1), 240);
        assert!(s.state == State::Done && worn(&p) == 0 && t.spent < u64::from(bill.cells) && count(&p) < had, "{name}: {} for {} before, {had} parts and {} now, {}", t.spent, bill.cells, count(&p), s.note);
        // Without the means it goes on in worn gear and says so.
        wear(&mut p);
        let c = &mut p.w.people.get_mut(&k).unwrap().c;
        c.bag.fill(None);
        c.cells = 0;
        let (s, t) = finish(&mut p, k, vec![Order::Mend, Order::Fetch { item: None }], Some(1), 240);
        assert!(s.state == State::Done && worn(&p) > 0 && t.left_out.keys().any(|w| w.starts_with("Mending: ")), "{name}: {} {:?}", s.note, t.left_out);
    }
}

#[test]
fn the_gear_of_a_hand_wears_at_half_the_rate() {
    let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
    let keys = [p.put(dressed("Mara", "warden", 10), [20.0, 30.0]), p.put(dressed("Crate", "porter", 10), [40.0, 30.0])];
    let worn = |p: &Play, k: Key| p.w.character(k).unwrap().worn.iter().flatten().map(|s| u32::from(s.wear)).sum::<u32>();
    let before = keys.map(|k| worn(&p, k));
    // Few enough that nothing is worn out before the end.
    for _ in 0..40 { for key in keys { for _ in 0..50 { p.zone().events.push(crate::zone::Event::Strain { key, hurt: true }) } } p.run(1) }
    let [person, hand] = [0, 1].map(|i| (worn(&p, keys[i]) - before[i]) as f32);
    assert!(person > 60.0 && (0.35..0.65).contains(&(hand / person)), "a hand wore {hand}, a person {person}");
}

#[test]
fn two_empty_rounds_end_the_work() {
    use crate::{Order, State};
    let Some(map) = real("halfway") else { return println!("the map is not there yet") };
    let item = |n: &str| ItemId::find(n).unwrap();
    let mut p = Play::on(map);
    let k = employed(&mut p, "Spool", "fitter", 5, 0);
    // One round sells what there is, the next two find nothing.
    let _ = econ::bag::give(&mut p.w.people.get_mut(&k).unwrap().c, Stack::new(item("rag"), 10));
    let (s, t) = finish(&mut p, k, vec![Order::Sell { item: Some(item("rag")), keep: 0, least: None }], None, 200);
    assert_eq!((s.state, s.round), (State::Failed, 3), "{}", s.note);
    assert_eq!(s.note, "There was nothing left to do in the whole list for two rounds.");
    assert_eq!(t.left_out, BTreeMap::from([("Selling: it had no Rags to sell.".to_string(), 2)]));
    assert_eq!(t.stopped.as_deref(), Some(s.note.as_str()));
    // What each order says when it had nothing to do.
    let rows = [
        (Order::Sell { item: None, keep: 0, least: None }, "Selling: it had nothing to sell."),
        (Order::HandOver { to: "Mara".into(), item: None }, "Handing over: it had nothing to give."),
        (Order::HandOver { to: "Mara".into(), item: Some(item("rag")) }, "Handing over: it had no Rags to give."),
        (Order::Mend, "Mending: nothing that it wears is worn."),
        (Order::Fetch { item: None }, "Fetching: its locker was empty."),
        (Order::Make { recipe: rules::content::RecipeId::find("iron_bar").unwrap(), count: 0 }, "Iron bar: "),
    ];
    for s in p.w.people.get_mut(&k).unwrap().c.worn.iter_mut().flatten() { s.wear = 0 }
    for (order, says) in rows {
        let (s, t) = finish(&mut p, k, vec![order], Some(1), 200);
        assert!(s.state == State::Done && t.left_out.len() == 1 && t.left_out.keys().all(|w| w.starts_with(says)), "{says} {:?} {}", t.left_out, s.note);
    }
    // A bag that is full already.
    let _ = econ::bag::give(&mut p.w.people.get_mut(&k).unwrap().c, Stack::new(item("scrap_iron"), 40));
    for (order, says) in [(Order::Gather { node: None, item: None, count: None, until: 1 }, "Gathering: the bag was "), (Order::Hunt { monster: None, until: 1 }, "Hunting: the bag was ")] {
        let (s, t) = finish(&mut p, k, vec![order], None, 100);
        assert!(s.state == State::Failed && s.note.contains("for two rounds") && t.left_out.iter().all(|(w, n)| w.starts_with(says) && *n == 2), "{says} {:?} {}", t.left_out, s.note);
    }
}

/// The report says who brought a hand down and where, and so does the note that ends its work.
#[test]
fn three_falls_are_told_with_their_makers() {
    use crate::{Order, State};
    let maps: Vec<Map> = ["halfway", "verge"].iter().filter_map(|m| real(m)).collect();
    if maps.len() < 2 { return println!("the maps are not there yet") }
    let mut p = Play::new(maps);
    let k = employed(&mut p, "Crate", "porter", 10, 0);
    let verge = MapId::find("verge").unwrap();
    p.w.report(k);
    p.w.work(k, plan(vec![Order::Travel { to: verge }, Order::Gather { node: None, item: None, count: None, until: 90 }], None)).unwrap();
    for by in ["stray", "stray", "courier"] {
        let mut left = 300;
        while !(p.w.character(k).unwrap().map == verge && p.w.upright(k)) && left > 0 { p.run(TICKS); left -= 1 }
        p.run(3 * TICKS);
        let zone = p.w.people[&k].zone;
        let me = p.w.people[&k].eid;
        let z = &mut p.w.zones[zone];
        let a = z.find(me).unwrap();
        let at = [z.bodies[a].x + 1.0, z.bodies[a].y];
        let foe = z.hatch(monster(by), 1, at, Side::Wild);
        let id = z.bodies[foe].id;
        let a = z.find(me).unwrap();
        z.wound(a, 1e6, DamageKind::Pierce, false, id, None);
        p.run(25 * TICKS);
    }
    let (s, t) = (p.w.shift(k).unwrap(), p.w.report(k).unwrap());
    assert_eq!((s.state, t.falls, t.fell.values().sum::<u32>()), (State::Failed, 3, 3), "{} {:?}", s.note, t.fell);
    assert!(s.note.starts_with("It fell three times in a row, twice to a Stray and once to a Courier, "), "{}", s.note);
    assert!(t.fell.keys().filter(|w| w.starts_with("Stray, ")).count() >= 1 && t.fell.keys().any(|w| w.starts_with("Courier, ")), "{:?}", t.fell);
}

/// A container that waited only for goods which are gone from the world opens when the world is loaded.
#[test]
fn a_container_opens_on_load() {
    let mut p = Play::on(field(MapKind::Hold, 60, 60, ""));
    let k = p.put(hero("Mara", "medic", 5), [30.0, 30.0]);
    p.run(2);
    let (item, ..) = p.w.intake.view("Mara").needs[0];
    p.w.people.get_mut(&k).unwrap().c.bag[0] = Some(Stack::new(item, 1));
    p.w.tell(k, Up::Supply { item, count: 1 });
    p.run(1);
    let c = p.w.leave(k).unwrap();
    let mut saved = p.w.save();
    let intake = saved.intake.as_mut().unwrap();
    let first = intake.number;
    intake.needs.retain(|n| n.item == item);
    intake.needs[0].asked = intake.needs[0].given;
    let mut w = World::new(vec![field(MapKind::Hold, 60, 60, "")], Some(saved), 7, 2_000);
    assert_eq!(w.intake.view("Mara").number, first + 1);
    assert!(w.exchanges.values().all(|e| e.cheer > 0.0));
    let cells = c.cells;
    let k = w.enter(c, Hand::Person);
    assert!(w.character(k).unwrap().cells > cells);
    assert!(w.take().iter().any(|(_, d)| matches!(d, Down::Note { text, .. } if text.starts_with("A container opened while you were away."))));
}

#[test]
fn work_ends_with_a_plain_reason() {
    use crate::{Order, Plan, State};
    let place = |n: &str| Order::Place { name: n.into() };
    let ends = |p: &mut Play, k: Key, seconds: u32| { p.run(seconds * TICKS); let s = p.w.shift(k).unwrap(); (s.state, s.note, s.round) };
    let mut p = Play::on(field(MapKind::Hold, 60, 60, r##","places":[{"name":"A","area":[10,10,4,4]},{"name":"B","area":[40,40,4,4]}]"##));
    let k = p.put(hero("Crate", "porter", 5), [30.0, 30.0]);
    p.run(1);
    for bad in [Plan { orders: vec![], rounds: None, hours: None }, plan(vec![Order::Charge; 13], None), plan(vec![Order::Charge], Some(0)), Plan { orders: vec![Order::Charge], rounds: None, hours: Some(f32::NAN) }, plan(vec![Order::Gather { node: None, item: None, count: None, until: 0 }], None)] { assert!(p.w.work(k, bad).is_err()) }
    p.w.work(k, plan(vec![place("A"), place("B")], Some(2))).unwrap();
    assert_eq!(ends(&mut p, k, 90), (State::Done, "Every round is done.".into(), 2));
    assert_eq!(p.w.report(k).unwrap().rounds, 2);
    assert_eq!(p.w.report(k).unwrap(), crate::Tally::default());
    p.w.work(k, plan(vec![Order::Charge], None)).unwrap();
    assert!(ends(&mut p, k, 5).1.contains("nothing left"));
    p.w.work(k, plan(vec![place("Nowhere")], None)).unwrap();
    assert!(ends(&mut p, k, 30).1.contains("no place called Nowhere"));
    p.w.work(k, Plan { orders: vec![place("A"), place("B")], rounds: None, hours: Some(0.01) }).unwrap();
    assert_eq!(ends(&mut p, k, 40).0, State::Done);
    p.w.work(k, plan(vec![place("A"), place("B")], None)).unwrap();
    p.run(20);
    // It can be kept and taken up again, and neither speaking nor drinking ends it.
    p.w.errand(k, Errand::Say { on: rules::wire::Channel::Near, text: "On my way.".into() }).unwrap();
    let _ = econ::bag::give(&mut p.w.people.get_mut(&k).unwrap().c, Stack::new(ItemId::find("bandage").unwrap(), 2));
    p.w.body(k).unwrap().life *= 0.5;
    p.w.errand(k, Errand::Drink).unwrap();
    let why = p.w.errand(k, Errand::Drink).unwrap_err();
    assert!(why.contains("not yet, ") && why.contains("seconds"), "{why}");
    assert!(matches!(p.w.people[&k].job.as_ref().map(|j| &j.errand), Some(Errand::Place { .. })), "the errand of the work is gone");
    let kept = p.w.shift(k).unwrap();
    assert_eq!(kept.state, State::Going);
    let c = p.w.leave(k).unwrap();
    let k = p.w.enter(c, Hand::Agent);
    p.w.resume(k, kept).unwrap();
    p.run(60 * TICKS);
    assert!(p.w.shift(k).unwrap().round > 0);
    p.w.errand(k, Errand::Stop).unwrap();
    assert_eq!(ends(&mut p, k, 1).0, State::Failed);
}

#[test]
fn work_goes_on_after_a_fall_but_not_after_three() {
    use crate::{Order, State};
    if all_real().len() < 10 { return println!("the maps are not there yet") }
    let mut p = Play::new(all_real());
    let mut c = hero("Crate", "porter", 20);
    (c.map, c.home) = (MapId::find("halfway").unwrap(), MapId::find("halfway").unwrap());
    let k = p.w.enter(c, Hand::Agent);
    p.run(1);
    let lowwater = MapId::find("lowwater").unwrap();
    // Two maps away, there and back.
    p.w.work(k, plan(vec![Order::Travel { to: MapId::find("tether").unwrap() }, Order::Travel { to: MapId::find("halfway").unwrap() }], None)).unwrap();
    for fall in 1..=3 {
        let mut left = 400 * TICKS;
        while p.w.character(k).unwrap().map != lowwater && left > 0 { p.run(TICKS); left -= TICKS }
        assert!(left > 0, "it did not go on after {} falls: {:?}", fall - 1, p.w.shift(k));
        let (_, zone, a) = { let (q, _, a) = p.w.whose(k).unwrap(); ((), q.zone, a) };
        p.w.zones[zone].wound(a, 1e6, DamageKind::Blunt, false, 0, None);
        p.run(40 * TICKS);
        assert!(p.w.upright(k), "nobody woke it");
    }
    let s = p.w.shift(k).unwrap();
    assert_eq!((s.state, s.falls), (State::Failed, 3));
    assert!(s.note.contains("three times"));
    assert_eq!(p.w.report(k).unwrap().falls, 3);
}

#[test]
fn a_hand_travels_over_several_maps() {
    use crate::{Order, State};
    let maps = all_real();
    if maps.len() < 10 { return println!("the maps are not there yet") }
    let (from, to) = (MapId::find("halfway").unwrap(), MapId::find("tether").unwrap());
    let (mut there, mut falls) = (0, 0);
    for seed in 0..6 {
        let mut p = Play::seeded(maps.clone(), seed);
        let mut c = dressed("Crate", "lookout", 18);
        (c.map, c.home) = (from, from);
        let k = p.w.enter(c, Hand::Agent);
        p.run(1);
        p.w.work(k, plan(vec![Order::Travel { to }], Some(1))).unwrap();
        let mut left = 900;
        while p.w.shift(k).unwrap().state == State::Going && left > 0 { p.run(TICKS); left -= 1 }
        let s = p.w.shift(k).unwrap();
        assert_eq!(s.state == State::Done, p.w.character(k).unwrap().map == to, "{s:?}");
        there += u32::from(s.state == State::Done);
        falls += p.w.character(k).unwrap().deaths;
    }
    println!("two maps on, {there} of 6 worlds, {falls} falls");
    assert!(there >= 4);
}

#[test]
fn radios_and_attendants_speak_one_at_a_time() {
    let Some(map) = real("halfway") else { return println!("the map is not there yet") };
    let mut p = Play::on(map);
    let r = p.w.zones[0].radios[0];
    let at = p.w.zones[0].ways.within(p.w.zones[0].map.start, r, 1, 14).unwrap();
    let (near, far) = (p.put(hero("Mara", "medic", 5), at), p.put(hero("Oda", "medic", 5), [r[0] + 30.0, r[1] + 30.0]));
    let told = |p: &Play, k: Key| p.out.iter().filter_map(|o| match &o.1 { Down::Said { who, text, from: None, .. } if o.0 == k && who.starts_with("Radio") => Some(text.clone()), _ => None }).collect::<Vec<_>>();
    p.run(20 * 60 * TICKS);
    let all = told(&p, near);
    println!("a radio said {all:?} in twenty minutes");
    assert!(told(&p, far).is_empty() && all.len() <= 7 && all.windows(2).all(|w| w[0] != w[1]));
    // Around 04:10 there is nothing.
    p.out.clear();
    p.w.people.get_mut(&near).unwrap().tuned = 0;
    p.w.set_hour(4.0 * 3600.0 + 545.0);
    while p.w.hour() < 4.0 * 3600.0 + 1310.0 { p.run(1) }
    assert!(told(&p, near).is_empty());

    let mut p = Play::on(field(MapKind::Field, 60, 60, ""));
    p.put(hero("Mara", "medic", 20), [30.0, 30.0]);
    p.run(6 * TICKS);
    for i in 0..5 { p.beast(monster("attendant"), 13, [36.0 + i as f32, 30.0]); }
    p.run(3 * TICKS);
    assert_eq!(p.out.iter().filter(|o| matches!(&o.1, Down::News(n) if n.iter().any(|n| matches!(n, News::Line { .. })))).count(), 1);
}

/// Who gets through Low Water alone, and at what cost.
#[test]
#[ignore = "prints a table"]
fn who_crosses_low_water() {
    use crate::{Order, State};
    rules::content();
    let to = MapId::find("tether").unwrap();
    for of in ["porter", "fitter", "lookout", "warden", "breaker", "outrider", "operator", "medic", "burner"] {
        for level in [2, 7, 13, 16, 20, 25, 30] {
            let c = dressed("Crate", of, level);
            let sheet = rules::numbers::sheet(&c);
            let get = |s| sheet.get(s);
            use rules::content::Stat::*;
            let (mut across, mut falls, mut slain, mut time) = (0, 0, 0, 0);
            for seed in 0..10 {
                let mut p = Play::seeded(["halfway", "lowwater", "tether"].iter().filter_map(|m| real(m)).collect(), seed);
                let mut c = c.clone();
                (c.map, c.home) = (MapId::find("halfway").unwrap(), MapId::find("halfway").unwrap());
                let k = p.w.enter(c, Hand::Agent);
                p.run(1);
                p.w.work(k, plan(vec![Order::Travel { to }], Some(1))).unwrap();
                let mut left = 900;
                while p.w.shift(k).unwrap().state == State::Going && left > 0 { p.run(TICKS); left -= 1 }
                across += u32::from(p.w.character(k).unwrap().map == to);
                if left == 0 { let q = &p.w.people[&k]; println!("  {of} L{level} of world {seed} does not get on: {} {:?}, {}, {:?}", q.c.map.get().name, p.at(k), q.shift.as_ref().unwrap().shift.note, q.job.as_ref().map(|j| (&j.errand, j.outcome()))) }
                falls += p.w.character(k).unwrap().deaths;
                time += 900 - left;
                slain += p.w.people[&k].tally.slain.values().sum::<u32>();
            }
            println!("{of:9} L{level:2} life {:4.0} armor {:3.0} blow {:3.0}-{:3.0} x{:.2} every {:.1}/s reach {:4.1}: {across} of 10 across, {falls} falls, {slain} slain, {} s", get(Life), get(Armor), sheet.damage[0], sheet.damage[1], 1.0 + get(Damage), sheet.speed, sheet.reach, time / 10);
        }
    }
}

/// What an hour of work brings and costs: `HOURS=n` for the hours of each row. One JSON object a line, all numbers for one hand
/// and one hour.
#[test]
#[ignore = "prints a table"]
fn what_hands_earn() {
    use crate::{Order, State};
    let maps = all_real();
    if maps.len() < 10 { return println!("the maps are not there yet") }
    let hours = std::env::var("HOURS").ok().and_then(|h| h.parse().ok()).unwrap_or(4u32);
    let map = |n: &str| MapId::find(n).unwrap();
    // How full the bag gets before the way home.
    let until = std::env::var("WORLDS").ok().and_then(|u| u.parse().ok()).unwrap_or(40);
    // SEED is the first of the hours, so that a long row can run in parts.
    let from = std::env::var("SEED").ok().and_then(|n| n.parse().ok()).unwrap_or(0u32);
    // ONLY=hunt-lookout-10 picks rows by work, hands, level and map.
    let only = std::env::var("ONLY").unwrap_or_default();
    for (work, crew) in [("hunt", &["lookout"][..]), ("hunt", &["porter", "lookout", "fitter"]), ("hunt", &["porter"]), ("hunt", &["fitter"]), ("gather", &["fitter"]), ("gather", &["porter"])] {
        for (level, hold, field) in [(1, "halfway", "verge"), (5, "halfway", "verge"), (10, "halfway", "cinder"), (15, "tether", "lowwater"), (20, "tether", "white"), (10, "halfway", "verge"), (15, "halfway", "cinder"), (20, "tether", "lowwater"), (20, "halfway", "cinder"), (15, "halfway", "verge"), (20, "halfway", "verge"), (5, "halfway", "cinder"), (10, "tether", "lowwater"), (15, "halfway", "fulfilment"), (20, "halfway", "fulfilment"), (25, "tether", "white"), (25, "halfway", "fulfilment"), (25, "tether", "lowwater"), (25, "halfway", "cinder"), (18, "tether", "lowwater"), (18, "halfway", "cinder"), (18, "halfway", "fulfilment"), (22, "tether", "lowwater"), (22, "halfway", "cinder"), (22, "halfway", "fulfilment"), (22, "tether", "white")] {
            if !format!("{work}-{}-{level}-{field}", crew.join("+")).contains(&only) { continue }
            let (hold, field) = (map(hold), map(field));
            // Seconds upon the road, in fights, at rest, on the ground and at work.
            let (mut road, mut fight, mut rest, mut down, mut busy) = (0u32, 0u32, 0u32, 0u32, 0u32);
            let (mut fights, mut charge, mut wear, mut ended) = (0u32, 0.0f32, 0u32, vec![]);
            let mut sum = crate::Tally::default();
            let mut said = BTreeMap::<String, u32>::new();
            let mut paid = BTreeMap::<&str, u32>::new();
            for hour in from..from + hours {
                let mut p = Play::seeded(maps.clone(), u64::from(hour) + 1);
                let keys: Vec<Key> = crew.iter().enumerate().map(|(i, of)| {
                    let name = ["Crate", "Wick", "Spool"][i];
                    // A new hand has what it is made with.
                    let mut c = if level == 1 { Character::new(name.into(), class(of), 0, hold, p.w.zones[p.w.at[&hold]].map.start) } else { outfit(name, of, level, hour) };
                    (c.map, c.home) = (hold, hold);
                    // Found gear comes worn, and its first bill is not a cost of the hour.
                    for t in c.worn.iter_mut().flatten() { t.wear = 0 }
                    if level > 1 { c.cells = 300; for n in ["warm_cell", "bandage"] { let _ = econ::bag::give(&mut c, Stack::new(ItemId::find(n).unwrap(), 6)); } }
                    p.w.enter(c, Hand::Agent)
                }).collect();
                p.run(2);
                for (i, k) in keys.iter().enumerate().skip(1) { p.w.tell(keys[0], Up::Crew(Crew::Invite { name: ["Crate", "Wick", "Spool"][i].into() })); p.w.tell(*k, Up::Crew(Crew::Accept)); p.run(2) }
                let task = if work == "hunt" { Order::Hunt { monster: MonsterId::find("stray").filter(|_| level == 1), until } } else { Order::Gather { node: None, item: None, count: None, until } };
                let list = vec![Order::Travel { to: field }, task, Order::Travel { to: hold }, Order::Sell { item: None, keep: 0, least: None }, Order::Mend, Order::Buy { item: ItemId::find("bandage").unwrap(), count: if level < 5 { 3 } else { 6 }, most: None }, Order::Charge, Order::Buy { item: ItemId::find("warm_cell").unwrap(), count: if level < 5 { 1 } else { 3 }, most: None }];
                for k in &keys { p.w.work(*k, plan(list.clone(), None)).unwrap() }
                let worn = |p: &Play, k: Key| p.w.character(k).unwrap().worn.iter().flatten().map(|t| u32::from(t.wear)).sum::<u32>();
                let before: u32 = keys.iter().map(|k| worn(&p, *k)).sum();
                let mut last: Vec<(f32, u32)> = keys.iter().map(|k| { let (_, z, a) = p.w.whose(*k).unwrap(); (z.bodies[a].charge, 9) }).collect();
                let tell = std::env::var("TELL").is_ok();
                let mut tail = vec![std::collections::VecDeque::<String>::new(); keys.len()];
                for second in 0..3600 {
                    for _ in 0..TICKS {
                        let before = keys.iter().map(|k| { let q = &p.w.people[k]; (q.tally.spent, q.shift.as_ref().unwrap().shift.order) }).collect::<Vec<_>>();
                        p.run(1);
                        for (k, (had, order)) in keys.iter().zip(before) {
                            let more = p.w.people[k].tally.spent - had;
                            if more > 0 { *paid.entry(match &list[order] { Order::Mend => "mending", Order::Buy { item, .. } if item.get().id == "bandage" => "bandages", _ => "charge" }).or_default() += more as u32 }
                        }
                    }
                    p.out.clear();
                    for (i, k) in keys.iter().enumerate() {
                        let (q, z, a) = p.w.whose(*k).unwrap();
                        let s = &q.shift.as_ref().unwrap().shift;
                        let (now, quiet) = (z.bodies[a].charge, last[i].1);
                        charge += (last[i].0 - now).max(0.0);
                        let foe = p.w.upon(*k, &[]).is_some();
                        if tell {
                            // The last half minute before each fall.
                            let b = &z.bodies[a];
                            let foes: Vec<usize> = z.near(b.x, b.y, 16.0).into_iter().filter(|&i| z.bodies[i].alive() && z.bodies[i].mind.as_ref().is_some_and(|m| m.target == Some(b.id))).collect();
                            let row = format!("{second:4} {:.0},{:.0} life {:.2} charge {:.0} risk {:.2} {} | {}", b.x, b.y, b.share(), b.charge, z.risk(a, &foes), s.note, foes.iter().map(|&i| { let q = &z.bodies[i]; format!("{} L{} {:.0}m {:.1}", q.mind.as_ref().unwrap().kind.get().id, q.level, q.far(b.x, b.y), q.share()) }).collect::<Vec<_>>().join(", "));
                            let alive = b.alive();
                            tail[i].push_back(row);
                            if tail[i].len() > 30 { tail[i].pop_front(); }
                            if !alive && tail[i].len() > 1 { println!("  {} of world {hour} falls in {}\n    {}", q.c.name, z.map.id.get().name, tail[i].iter().cloned().collect::<Vec<_>>().join("\n    ")); tail[i].clear() }
                            if !alive { tail[i].clear() }
                        }
                        if foe && quiet > 4 { fights += 1 }
                        last[i] = (now, if foe { 0 } else { quiet + 1 });
                        if s.state != State::Going { continue }
                        *said.entry(s.note.split([',', '.', ':']).next().unwrap_or("").to_string()).or_default() += 1;
                        *if !z.bodies[a].alive() { &mut down } else if foe { &mut fight } else if s.note.starts_with("Rests") || s.note.starts_with("Restores") { &mut rest } else if s.note.starts_with("Travels") || s.note.starts_with("On the way") { &mut road } else { &mut busy } += 1;
                    }
                }
                wear += keys.iter().map(|k| worn(&p, *k)).sum::<u32>().saturating_sub(before);
                for k in &keys { let s = p.w.shift(*k).unwrap(); if s.state != State::Going { let c = p.w.character(*k).unwrap(); ended.push(format!("{} s, {} {:.1?}: {}", 28800 - s.left as u32, c.map.get().id, p.at(*k), s.note)) } sum.add(p.w.report(*k).unwrap()) }
            }
            let n = (hours as usize * crew.len()) as f32;
            let per = |v: f32| (v / n * 10.0).round() / 10.0;
            let list = |m: &std::collections::BTreeMap<ItemId, u32>| format!("{{{}}}", m.iter().map(|(i, c)| format!("\"{}\": {}", i.get().id, per(*c as f32))).collect::<Vec<_>>().join(", "));
            let worth = |m: &std::collections::BTreeMap<ItemId, u32>| per(m.iter().map(|(i, c)| i.get().value as f32 * *c as f32).sum());
            let cost = |what: &str| per(paid.get(what).copied().unwrap_or(0) as f32);
            let said = said.iter().filter(|w| w.1 / hours > 20).map(|(w, s)| format!("{w} {}", per(*s as f32))).collect::<Vec<_>>();
            println!("{{\"work\": \"{work}\", \"who\": \"{}\", \"hands\": {}, \"level\": {level}, \"map\": \"{}\", \"hours\": {n}, \"fights\": {}, \"slain\": {}, \"falls\": {}, \"rounds\": {}, \"earned\": {}, \"spent\": {}, \"back\": {:.2}, \"paid\": {{\"charge\": {}, \"mending\": {}, \"bandages\": {}}}, \"handling\": {}, \"worth_gained\": {}, \"worth_lost\": {}, \"charge\": {}, \"wear\": {}, \"seconds\": {{\"road\": {}, \"fight\": {}, \"rest\": {}, \"down\": {}, \"busy\": {}}}, \"used\": {}, \"sold\": {}, \"gained\": {}, \"notes\": {said:?}, \"left_out\": {:?}, \"fell\": {:?}, \"ended\": {ended:?}}}", crew.join(" "), crew.len(), field.get().id, per(fights as f32), per(sum.slain.values().sum::<u32>() as f32), per(sum.falls as f32), per(sum.rounds as f32), per(sum.earned as f32), per(sum.spent as f32), sum.spent as f32 / sum.earned.max(1) as f32, cost("charge"), cost("mending"), cost("bandages"), per(sum.handling as f32), worth(&sum.gained), worth(&sum.lost), per(charge), per(wear as f32), per(road as f32), per(fight as f32), per(rest as f32), per(down as f32), per(busy as f32), list(&sum.used), list(&sum.sold), list(&sum.gained), sum.left_out, sum.fell);
        }
    }
}

/// The best that a bag brings from one hold to another: how many, and the cells before and after. No road, no falls.
fn cargo(w: &World, from: MapId, to: MapId, item: ItemId, purse: u32, hand: bool) -> Option<(u16, u32, u32)> {
    let (a, b) = (w.exchanges.get(&from)?, w.exchanges.get(&to)?);
    let most = (u32::from(item.get().stack.max(1)) * 30).min(400) as u16;
    (1..=most).filter_map(|n| Some((n, a.quote(item, n, true, hand)?, b.quote(item, n, false, hand)?))).filter(|q| q.1 <= purse).max_by_key(|q| i64::from(q.2) - i64::from(q.1))
}

/// What a cargo between two holds earns by the prices alone, for a hand and for a person. A table to read, not a trial.
#[test]
#[ignore]
fn what_a_cargo_earns() {
    let p = Play::new(all_real());
    let holds: Vec<MapId> = p.w.exchanges.keys().copied().collect();
    for purse in [300, 3000] {
        for (from, to) in holds.iter().flat_map(|a| holds.iter().map(move |b| (*a, *b))).filter(|(a, b)| a != b) {
            let mut rows: Vec<(i64, i64, ItemId, (u16, u32, u32))> = ItemId::all().filter_map(|i| {
                let (h, m) = (cargo(&p.w, from, to, i, purse, true)?, cargo(&p.w, from, to, i, purse, false)?);
                Some((i64::from(h.2) - i64::from(h.1), i64::from(m.2) - i64::from(m.1), i, h))
            }).collect();
            rows.sort_by_key(|r| -r.0);
            let good = rows.iter().filter(|r| r.0 > 0).count();
            println!("{} to {} with {purse} cells: {good} of {} goods earn a hand something, {} a person", from.get().id, to.get().id, rows.len(), rows.iter().filter(|r| r.1 > 0).count());
            for r in rows.iter().take(4) { println!("    {:18} hand {:5} ({} for {}, sold for {})   person {:5}", r.2.get().id, r.0, r.3.0, r.3.1, r.3.2, r.1) }
        }
    }
}

/// What `Zone::risk` says of a fight and what it costs: share of life lost, seconds and falls. A table to read, not a trial.
#[test]
#[ignore]
fn what_a_fight_costs() {
    let rows: &[(u8, &str, u8, usize)] = &[(1, "stray", 1, 1), (1, "stray", 1, 2), (1, "stray", 2, 1), (1, "stray", 2, 2), (1, "courier", 2, 1), (1, "collector", 3, 1), (5, "stray", 3, 2), (5, "stray", 5, 3), (5, "collector", 5, 1), (5, "lienman", 5, 1), (10, "collector", 7, 2), (10, "raker", 10, 1), (10, "compactor", 10, 1), (10, "cinderhound", 9, 2), (20, "bleached", 18, 1), (20, "tracker", 18, 1), (20, "attendant", 14, 1), (20, "wader", 14, 1)];
    rules::content();
    for of in ["fitter", "porter", "lookout"] {
        for &(level, kind, high, count) in rows {
            let Some(kind) = MonsterId::find(kind) else { continue };
            let (mut said, mut lost, mut seconds, mut falls) = (0.0, 0.0, 0, 0);
            for seed in 1..=12u64 {
                let mut p = Play::seeded(vec![field(MapKind::Field, 60, 60, "")], seed);
                let mut c = if level == 1 { Character::new("Spool".into(), class(of), 0, MapId(0), [0.0; 2]) } else { dressed("Spool", of, level) };
                for s in c.bag.iter_mut() { if s.as_ref().is_some_and(|s| s.item.get().id == "bandage") { *s = None } }
                (c.map, c.at) = (p.w.zones[0].map.id, [30.0, 30.0]);
                let k = p.w.enter(c, Hand::Agent);
                p.run(1);
                let ids: Vec<Eid> = (0..count).map(|i| p.beast(kind, high, [36.0, 30.0 + i as f32 * 1.5])).collect();
                let me = p.eid(k);
                let z = p.zone();
                let foes: Vec<usize> = ids.iter().filter_map(|i| z.find(*i)).collect();
                said += z.risk(z.find(me).unwrap(), &foes);
                for i in &ids { let a = z.find(*i).unwrap(); z.notice(a, me, false) }
                let top = p.life(k);
                for _ in 0..120 {
                    p.run(TICKS);
                    if !p.w.upright(k) || !ids.iter().any(|i| p.zone().find(*i).is_some_and(|a| p.w.zones[0].bodies[a].alive())) { break }
                    seconds += 1;
                }
                falls += u32::from(!p.w.upright(k));
                lost += 1.0 - p.life(k).max(0.0) / top;
            }
            println!("{of:8} L{level:2} against {count} {:12} L{high:2}: said {:.2}, lost {:.2}, {:3} s, {falls} of 12 falls", kind.get().id, said / 12.0, lost / 12.0, seconds / 12);
        }
    }
}

/// What `build_hand` of the server names as the first work of each model. It costs nothing that a new hand has not got.
fn first_errand(of: &str, sells: bool) -> Vec<crate::Order> {
    use crate::Order;
    let map = |n: &str| MapId::find(n).unwrap();
    let away = |item, keep| if sells { Order::Sell { item, keep, least: None } } else { Order::HandOver { to: "Mara".into(), item } };
    let mut all = vec![Order::Travel { to: map("verge") }, if of == "lookout" { Order::Hunt { monster: MonsterId::find("stray"), until: 40 } } else { Order::Gather { node: None, item: None, count: None, until: 15 } }, Order::Travel { to: map("halfway") }];
    if of != "lookout" { all.extend([Order::Make { recipe: rules::content::RecipeId::find("bandage").unwrap(), count: 0 }, away(ItemId::find("bandage"), 2)]) }
    all.extend([away(None, 0), Order::Charge]);
    all
}

/// Three of four rounds come home, and nobody falls more than once in twenty minutes.
#[test]
fn the_first_errand_of_each_model_works() {
    if real("halfway").is_none() || real("verge").is_none() { return println!("the maps are not there yet") }
    rules::content();
    for of in ["lookout", "fitter", "porter"] {
        for sells in [true, false] {
            let (rounds, falls, cells, rows) = first_work(of, 1, &first_errand(of, sells), 3);
            println!("{of}, sells: {sells}: {rounds} rounds, {falls} falls, {cells} cells in three times twenty minutes {rows:?}");
            assert!(falls <= 1 && rounds >= 6 && rounds >= falls * 3 && (cells > 150 || !sells), "{of}, sells: {sells}: {rounds} rounds, {falls} falls, {cells} cells: {rows:?}");
            assert!(rows.iter().all(|r| !r.contains(" min: ")), "work ended: {rows:?}");
        }
    }
}

/// The first twenty minutes of new hands on the Verge, each in worlds of its own: rounds that came home, falls and cells.
fn first_work(of: &str, level: u8, orders: &[crate::Order], worlds: u64) -> (u32, u32, u32, Vec<String>) {
    use crate::State;
    let maps: Vec<Map> = ["halfway", "verge"].iter().filter_map(|m| real(m)).collect();
    let (mut rounds, mut falls, mut cells, mut rows) = (0, 0, 0, vec![]);
    let from = std::env::var("SEED").ok().and_then(|n| n.parse().ok()).unwrap_or(1u64);
    for seed in from..from + worlds {
        let mut p = Play::seeded(maps.clone(), seed);
        let hold = MapId::find("halfway").unwrap();
        let mut c = Character::new("Spool".into(), class(of), 0, hold, p.w.zones[p.w.at[&hold]].map.start);
        while c.level < level { let need = rules::numbers::need(c.level); econ::grow::xp(&mut c, need); }
        econ::grow::heal(&mut c);
        c.home = hold;
        let k = p.w.enter(c, Hand::Agent);
        p.run(2);
        let before = p.w.character(k).unwrap().cells;
        let mut owner = hero("Mara", "medic", 1);
        p.w.work(k, plan(orders.to_vec(), None)).unwrap();
        let (mut last, mut spent, tell) = (String::new(), BTreeMap::<String, u32>::new(), std::env::var("TELL").is_ok());
        for second in 0..1200 {
            for _ in 0..TICKS {
                p.run(1);
                for (k, up) in p.w.asks() { let Up::Pass { at, count, .. } = up else { panic!("{up:?} was asked for") }; owner.stash.fill(None); let _ = p.w.pass(k, at, count, crate::Other::Away(&mut owner)); }
            }
            p.out.clear();
            let s = p.w.shift(k).unwrap();
            if s.state != State::Going { break }
            let word = s.note.split([',', '.']).next().unwrap_or("").to_string();
            let word = if word.starts_with("Gathers") && p.w.people[&k].work.is_none() { "Walks to a node".into() } else { word };
            *spent.entry(word.clone()).or_default() += 1;
            if tell && seed == from && word != last { let c = p.w.character(k).unwrap(); println!("  {second:4} {word} {} {:.0?}", c.map.get().id, p.at(k)); last = word }
        }
        if tell { println!("  {spent:?}") }
        let (s, t, c) = (p.w.shift(k).unwrap(), p.w.report(k).unwrap(), p.w.character(k).unwrap());
        let sum = |m: &BTreeMap<ItemId, u32>| m.values().sum::<u32>();
        rows.push(format!("{}r {}f {}c L{} got {} handed {} lost {} slain {}{}", s.round, t.falls, c.cells as i64 - i64::from(before), c.level, sum(&t.gained), sum(&t.handed), sum(&t.lost), t.slain.values().sum::<u32>(), if s.state == State::Going { String::new() } else { format!(" ({} min: {})", (28800.0 - s.left) as u32 / 60, s.note) }));
        (rounds, falls, cells) = (rounds + u32::from(s.round), falls + t.falls, cells + c.cells.saturating_sub(before));
    }
    (rounds, falls, cells, rows)
}

/// What a beginner's hand earns in twenty minutes with each of many lists. A table to read, not a trial: ONLY=fitter-2- picks rows by model, level and list.
#[test]
#[ignore]
fn which_first_list_earns_most() {
    use crate::Order;
    let map = |n: &str| MapId::find(n).unwrap();
    rules::content();
    let worlds = std::env::var("WORLDS").ok().and_then(|h| h.parse().ok()).unwrap_or(12u64);
    let only = std::env::var("ONLY").unwrap_or_default();
    let mut lists: Vec<(String, Vec<Order>)> = vec![];
    for until in [10, 12, 15, 18, 20, 30] { lists.push((format!("gather {until}%"), vec![Order::Gather { node: None, item: None, count: None, until }])) }
    for (item, counts) in [("dented_tin", vec![2, 4, 6, 8, 12]), ("copper_wire", vec![6, 12]), ("rag", vec![8, 16]), ("scrap_iron", vec![10]), ("bittergrass", vec![8, 16])] {
        for n in counts { lists.push((format!("gather {item} x{n}"), vec![Order::Gather { node: None, item: ItemId::find(item), count: Some(n), until: 90 }])) }
    }
    for until in [10, 20, 30, 40, 60] { lists.push((format!("hunt stray {until}%"), vec![Order::Hunt { monster: MonsterId::find("stray"), until }])) }
    for until in [20, 30, 40, 50] { lists.push((format!("hunt any {until}%"), vec![Order::Hunt { monster: None, until }])) }
    let tins = |n| Order::Gather { node: None, item: ItemId::find("dented_tin"), count: Some(n), until: 90 };
    lists.push(("tins x4 and hunt stray 20%".into(), vec![tins(4), Order::Hunt { monster: MonsterId::find("stray"), until: 20 }]));
    lists.push(("tins x4 and hunt stray 40%".into(), vec![tins(4), Order::Hunt { monster: MonsterId::find("stray"), until: 40 }]));
    let some = |id: &str, n| Order::Gather { node: None, item: ItemId::find(id), count: Some(n), until: 90 };
    let bandage = rules::content::RecipeId::find("bandage").unwrap();
    let (make, sell) = (Order::Make { recipe: bandage, count: 0 }, Order::Sell { item: ItemId::find("bandage"), keep: 2, least: None });
    lists.push(("gather tins x4 and rags x8".into(), vec![tins(4), some("rag", 8)]));
    lists.push(("gather 15% and make bandage".into(), vec![Order::Gather { node: None, item: None, count: None, until: 15 }, Order::Travel { to: map("halfway") }, make.clone(), sell.clone()]));
    lists.push(("gather tins x4 and make bandage".into(), vec![tins(4), Order::Travel { to: map("halfway") }, make.clone(), sell.clone()]));
    lists.push(("gather rags and grass and make bandage".into(), vec![some("rag", 8), some("bittergrass", 4), Order::Travel { to: map("halfway") }, make, sell]));
    for of in ["lookout", "fitter", "porter"] {
        for level in 1..=3 {
            for (name, work) in &lists {
                if !only.split(',').any(|o| format!("{of}-{level}-{name}-").contains(o)) { continue }
                let mut all = vec![Order::Travel { to: map("verge") }];
                all.extend(work.iter().cloned());
                all.extend([Order::Travel { to: map("halfway") }, Order::Sell { item: None, keep: 0, least: None }, Order::Charge]);
                let (rounds, falls, cells, rows) = first_work(of, level, &all, worlds);
                let (n, ended) = (worlds as f32, rows.iter().filter(|r| r.contains(" min: ")).count());
                let mut each: Vec<i64> = rows.iter().filter_map(|r| r.split("f ").nth(1)?.split('c').next()?.parse().ok()).collect();
                each.sort_unstable();
                println!("{of:8} L{level} {name:40} {:5.0} cells, middle {:4}, worst {:4}, best {:4}, {:4.1} rounds, {:.2} falls, {ended} ended", cells as f32 / n, each[each.len() / 2], each[0], each[each.len() - 1], rounds as f32 / n, falls as f32 / n);
            }
        }
    }
}

/// The three goods that earn most on a road at the prices of the moment, within a purse. Food stays out: `Sell` without a name keeps it.
fn basket(w: &World, from: MapId, to: MapId, mut purse: u32, hand: bool) -> Vec<(ItemId, u16)> {
    let mut all: Vec<(ItemId, u16)> = vec![];
    while all.len() < 3 {
        let best = ItemId::all().filter(|i| i.get().kind != rules::content::ItemKind::Consumable && all.iter().all(|a| a.0 != *i)).filter_map(|i| cargo(w, from, to, i, purse, hand).map(|q| (i, q))).max_by_key(|(_, q)| i64::from(q.2) - i64::from(q.1));
        let Some((i, q)) = best.filter(|(_, q)| q.2 > q.1) else { break };
        purse -= q.1;
        all.push((i, q.0));
    }
    all
}

/// Traders who set out once an hour, there and back, with what the prices of the hour favour. A table to read, not a trial.
#[test]
#[ignore]
fn what_a_trader_earns() {
    use crate::{Order, State};
    let maps = all_real();
    let worlds = std::env::var("WORLDS").ok().and_then(|h| h.parse().ok()).unwrap_or(4u64);
    let hours = std::env::var("HOURS").ok().and_then(|h| h.parse().ok()).unwrap_or(4u32);
    for (level, a, b) in [(10, "halfway", "tether"), (20, "halfway", "tether"), (20, "tether", "relay")] {
        for of in ["porter", "lookout", "breaker"] {
            let (mut net, mut falls, mut notes, mut time) = (vec![], 0, BTreeMap::<String, u32>::new(), 0);
            let hand = of != "breaker";
            let (a, b) = (MapId::find(a).unwrap(), MapId::find(b).unwrap());
            for seed in 1..=worlds {
                let mut p = Play::seeded(maps.clone(), seed);
                let mut c = dressed("Crate", of, level);
                (c.map, c.home, c.cells) = (a, a, 1000);
                let k = p.w.enter(c, Hand::Agent);
                p.run(2);
                let mut row = vec![];
                for _ in 0..hours {
                    let before = p.w.character(k).unwrap().cells;
                    let mut list = vec![];
                    for (from, to) in [(a, b), (b, a)] {
                        list.extend(basket(&p.w, from, to, before * 4 / 5, hand).into_iter().map(|(item, count)| Order::Buy { item, count, most: None }));
                        list.extend([Order::Travel { to }, Order::Sell { item: None, keep: 0, least: None }]);
                    }
                    p.w.work(k, plan(list, Some(1))).unwrap();
                    for _ in 0..3600 { p.run(TICKS); p.out.clear(); time += u32::from(p.w.shift(k).unwrap().state == State::Going) }
                    let s = p.w.shift(k).unwrap();
                    if s.state != State::Done { *notes.entry(s.note).or_default() += 1; if p.w.character(k).unwrap().map != a { p.w.work(k, plan(vec![Order::Travel { to: a }], Some(1))).unwrap(); p.run(TICKS * 900); p.out.clear() } }
                    row.push(i64::from(p.w.character(k).unwrap().cells) - i64::from(before));
                }
                falls += p.w.character(k).unwrap().deaths;
                net.push(row);
            }
            let n = f64::from(hours) * worlds as f64;
            let sum: i64 = net.iter().flatten().sum();
            println!("{of} L{level} {}-{}: {:.0} cells a round, {:.1} falls, {:.0} s | {net:?} | {notes:?}", a.get().id, b.get().id, sum as f64 / n, f64::from(falls) / n, f64::from(time) / n);
        }
    }
}

/// A trade that loses cells is named with its prices, and after the second round in a row nothing more is bought.
#[test]
fn a_hand_does_not_trade_itself_poor() {
    use crate::{Order, State};
    let Some(map) = real("halfway") else { return println!("the maps are not there yet") };
    let rag = ItemId::find("rag").unwrap();
    let trade = vec![Order::Buy { item: rag, count: 20, most: None }, Order::Sell { item: Some(rag), keep: 0, least: None }];
    let mut p = Play::new(vec![map]);
    let start = |p: &mut Play, name: &str, orders: Vec<Order>| {
        let mut c = dressed(name, "porter", 10);
        (c.map, c.cells) = (MapId::find("halfway").unwrap(), 500);
        let k = p.w.enter(c, Hand::Agent);
        p.run(2);
        p.w.work(k, plan(orders, None)).unwrap();
        k
    };
    let k = start(&mut p, "Crate", trade.clone());
    let mut left = 600;
    while p.w.shift(k).unwrap().state == State::Going && left > 0 { p.run(TICKS); left -= 1 }
    let (s, t, c) = (p.w.shift(k).unwrap(), p.w.report(k).unwrap(), p.w.character(k).unwrap());
    println!("{} | {:?} | {} cells", s.note, t.losses, c.cells);
    assert_eq!((s.state, s.round, t.losses.len()), (State::Failed, 2, 2));
    assert!(s.note.starts_with("Two rounds in a row lost cells") && s.note.contains("bought at") && s.note.contains("sold at"), "{}", s.note);
    assert!(c.cells > 350);
    assert_eq!(t.stopped.as_deref(), Some(s.note.as_str()));
}

/// A hand that nobody in a hold has met finds each desk that work needs.
#[test]
fn a_new_hand_finds_every_desk() {
    use crate::Order;
    rules::content();
    let rag = ItemId::find("rag").unwrap();
    for map in holds() {
        let name = map.id.get().name.clone();
        for (order, desk) in [(Order::Sell { item: None, keep: 0, least: None }, "somebody who buys"), (Order::Mend, "somebody who mends"), (Order::Fetch { item: None }, "the lockers")] {
            let mut p = Play::on(map.clone());
            let k = employed(&mut p, "Spool", "fitter", 1, 0);
            let c = &mut p.w.people.get_mut(&k).unwrap().c;
            (c.bag[0], c.stash[0]) = (Some(Stack::new(rag, 20)), Some(Stack::new(rag, 20)));
            for s in c.worn.iter_mut().flatten() { s.wear = 1 }
            let (s, _) = finish(&mut p, k, vec![order], Some(1), 300);
            assert_eq!(s.note, "Every round is done.", "{name} has no {desk} for a new hand");
        }
    }
}

/// Three hands work for an hour on the real maps: one gathers and hands over, one trades between holds, one hunts.
#[test]
fn an_hour_of_three_hands_at_work() {
    use crate::{Order, Other, State};
    let maps = all_real();
    if maps.len() < 10 { return println!("the maps are not there yet") }
    let map = |n: &str| MapId::find(n).unwrap();
    let item = |n: &str| ItemId::find(n).unwrap();
    let seed = std::env::var("SEED").ok().and_then(|s| s.parse().ok()).unwrap_or(1);
    let mut p = Play::seeded(maps, seed);
    let (halfway, verge, tether) = (map("halfway"), map("verge"), map("tether"));
    let mut owner = hero("Mara", "medic", 9);
    owner.stash.fill(None);
    let plans = [
        ("Spool", "fitter", 6, vec![Order::Travel { to: verge }, Order::Gather { node: None, item: None, count: None, until: 30 }, Order::Travel { to: halfway }, Order::HandOver { to: "Mara".into(), item: None }, Order::Charge]),
        ("Crate", "porter", 20, vec![Order::Buy { item: item("rag"), count: 40, most: None }, Order::Travel { to: tether }, Order::Sell { item: Some(item("rag")), keep: 0, least: None }, Order::Charge, Order::Travel { to: halfway }]),
        ("Wick", "lookout", 8, vec![Order::Travel { to: verge }, Order::Hunt { monster: None, until: 25 }, Order::Travel { to: halfway }, Order::Sell { item: None, keep: 0, least: None }, Order::Charge]),
    ];
    let keys: Vec<Key> = plans.into_iter().map(|(name, of, level, orders)| {
        let mut c = dressed(name, of, level);
        (c.map, c.home, c.cells) = (halfway, halfway, 400);
        let k = p.w.enter(c, Hand::Agent);
        p.w.owner(k, Some("Mara".into()));
        p.w.work(k, plan(orders, None)).unwrap();
        k
    }).collect();
    let (mut passes, mut refused) = (0, 0);
    let mut last = vec![String::new(); 3];
    for step in 0..3600 * TICKS {
        p.run(1);
        for (k, up) in p.w.asks() {
            let Up::Pass { to, at, count } = up else { panic!("{up:?} was asked for") };
            assert_eq!(to, "Mara");
            if p.w.pass(k, at, count, Other::Away(&mut owner)).is_ok() { passes += 1 } else { refused += 1 }
        }
        p.out.clear();
        if step % 100 == 0 && std::env::var("TELL").is_ok() {
            for (i, k) in keys.iter().enumerate() {
                let s = p.w.shift(*k).unwrap();
                let (q, z, a) = p.w.whose(*k).unwrap();
                let b = &z.bodies[a];
                let now = format!("{} round {} order {}: {} {} ({:.0},{:.0}) life {:.0}/{:.0} pace {:.1} foes {}", ["Spool", "Crate", "Wick"][i], s.round, s.order, s.note, q.c.map.get().id, b.x, b.y, b.life, b.top, b.stride(true) / rules::STEP, z.near(b.x, b.y, 14.0).into_iter().filter(|&f| z.bodies[f].mind.as_ref().is_some_and(|m| m.target == Some(b.id))).count());
                if now != last[i] { println!("{:5} s {now}", step / TICKS); last[i] = now }
            }
        }
    }
    println!("{passes} stacks were handed over, {refused} refused");
    for (i, k) in keys.iter().enumerate() {
        let (s, t, c) = (p.w.shift(*k).unwrap(), p.w.report(*k).unwrap(), p.w.character(*k).unwrap().clone());
        let named = |m: &std::collections::BTreeMap<ItemId, u32>| m.iter().map(|(i, n)| format!("{n} {}", i.get().name)).collect::<Vec<_>>().join(", ");
        println!("{}: {:?} after {} rounds, {:?} left, {} | gained {} | sold {} | handed {} | lost {} | earned {} spent {} | {} slain, {} falls, met {:?}, left out {:?}, bag {:?}", c.name, s.state, s.round, s.left, s.note, named(&t.gained), named(&t.sold), named(&t.handed), named(&t.lost), t.earned, t.spent, t.slain.values().sum::<u32>(), t.falls, t.met, t.left_out, c.bag.iter().flatten().map(|s| format!("{} {} w{} {:.1} kg pays {}", s.count, s.name(), s.wear, s.weight(), econ::market::shop_pays(s, s.count))).collect::<Vec<_>>());
        assert_eq!(i64::from(c.cells), 400 + t.earned as i64 - t.spent as i64, "the cells of {} do not add up", c.name);
        // The road may cost the trader three falls, and the trade may not pay. Anything else that ends its work is a fault.
        if i == 1 { assert!(!t.sold.is_empty() && (s.state == State::Going || s.note.contains("three times") || s.note.contains("short") || s.note.contains("lost cells")), "{}: {}", c.name, s.note) } else { assert!(s.state == State::Going && s.round > 0, "{} at round {}: {}", c.name, s.round, s.note) }
        if i == 0 { for (item, n) in &t.handed { assert_eq!(owner.stash.iter().flatten().filter(|s| s.item == *item).map(|s| u32::from(s.count)).sum::<u32>(), *n) } assert!(!t.handed.is_empty()) }
    }
}

#[test]
fn trade_at_the_desks() {
    let Some(map) = real("halfway") else { return println!("the map is not there yet") };
    let mut p = Play::on(map);
    let mut c = hero("Wick", "warden", 5);
    c.cells = 5000;
    for q in rules::content::QuestId::all() { c.quests.insert(q, rules::person::Progress::Done { at: 1 }); }
    let start = p.w.zones[0].map.start;
    let key = p.put(c, start);
    p.run(2);
    let mut seen = std::collections::BTreeSet::new();
    let npcs: Vec<(Eid, rules::content::NpcId)> = p.w.zones[0].things.iter().filter_map(|t| if let What::Npc { npc, .. } = t.what { Some((t.id, npc)) } else { None }).collect();
    for (who, npc) in npcs {
        for answer in 0..30u8 {
            if p.w.errand(key, Errand::Talk { who }).is_err() { break }
            for _ in 0..90 { p.run(TICKS); if p.w.glance(key).unwrap().task.unwrap().state != State::Going { break } }
            let g = p.w.glance(key).unwrap();
            assert!(!g.task.as_ref().unwrap().note.contains("no way") && !g.task.as_ref().unwrap().note.contains("reach"), "{}: {:?}", npc.get().name, g.task);
            if g.talk.is_none() { break }
            // Two answers deep.
            for a in [answer / 5, answer % 5] { if p.w.glance(key).unwrap().desk.is_none() { p.w.tell(key, Up::Answer { answer: a }); p.run(2) } }
            let Some(desk) = p.w.glance(key).unwrap().desk else { continue };
            seen.insert(format!("{desk:?}"));
            let before = p.w.character(key).unwrap().clone();
            match desk {
                rules::content::Desk::Exchange => {
                    let item = p.out.iter().rev().find_map(|o| if let Down::Exchange { rows } = &o.1 { rows.first().map(|r| r.item) } else { None }).expect("prices");
                    p.w.tell(key, Up::Trade { item, count: 1, buy: true });
                    p.run(1);
                    assert_eq!(p.w.character(key).unwrap().holds(item), before.holds(item) + 1, "{:?}", p.notes(key));
                    p.w.tell(key, Up::Trade { item, count: 1, buy: false });
                    p.run(1);
                    assert!(p.w.character(key).unwrap().cells < before.cells, "a round trip costs");
                }
                rules::content::Desk::Shop => if let Some(item) = npc.get().sells.first().copied() { p.w.tell(key, Up::Buy { item, count: 1 }); p.run(1); assert!(p.w.character(key).unwrap().cells < before.cells, "{:?}", p.notes(key)) },
                rules::content::Desk::Stash => { let i = before.bag.iter().position(|s| s.is_some()).unwrap() as u8; p.w.tell(key, Up::Move { from: Place::Bag(i), to: Place::Stash(0), count: 0 }); p.run(1) }
                rules::content::Desk::Stalls => assert!(p.out.iter().any(|o| matches!(o.1, Down::Offers { .. }))),
                rules::content::Desk::Intake => assert!(p.out.iter().any(|o| matches!(o.1, Down::Intake(_)))),
                _ => {}
            }
            p.w.tell(key, Up::Close);
        }
    }
    println!("desks that opened: {seen:?}");
    for d in ["Exchange", "Stalls", "Shop", "Stash", "Repair", "Intake"] { assert!(seen.contains(d), "{d} never opened: {seen:?}") }
}

#[test]
fn a_full_container_thanks_everybody_who_helped() {
    let mut p = Play::on(field(MapKind::Hold, 60, 60, ""));
    let (a, b) = (p.put(hero("Wick", "warden", 5), [30.0, 30.0]), p.put(hero("Mara", "medic", 5), [32.0, 30.0]));
    p.run(2);
    let first = p.w.intake.view("Wick").number;
    let away = p.w.leave(b).unwrap();
    let mut helper = away.clone();
    for (n, (item, one, two)) in p.w.intake.view("Wick").needs.into_iter().enumerate() {
        // Nothing is given yet: the larger one is what they ask for.
        let mut left = one.max(two);
        // Mara brings a little of the first thing and goes.
        if n == 0 { helper.bag.fill(None); helper.bag[0] = Some(Stack::new(item, 1)); let k = p.w.enter(helper.clone(), Hand::Person); p.w.tell(k, Up::Supply { item, count: 1 }); p.run(1); helper = p.w.leave(k).unwrap(); left -= 1 }
        while left > 0 {
            let some = left.min(u32::from(item.get().stack.max(1))) as u16;
            p.w.people.get_mut(&a).unwrap().c.bag[0] = Some(Stack::new(item, some));
            p.w.tell(a, Up::Supply { item, count: some });
            left -= u32::from(some);
        }
    }
    p.run(2);
    assert_eq!(p.w.intake.view("Wick").number, first + 1, "{:?}", p.notes(a));
    assert!(p.notes(a).iter().any(|n| n.starts_with("They thank you")), "{:?}", p.notes(a));
    assert!(p.w.exchanges.values().all(|e| e.cheer > 0.0));
    let cells = helper.cells;
    let k = p.w.enter(helper, Hand::Person);
    p.run(1);
    assert!(p.w.character(k).unwrap().cells > cells, "{:?}", p.notes(k));
}

/// One of each class, new to the world, hunts in the first field for twenty minutes.
#[test]
fn beginners_get_by() {
    let Some(map) = real("verge") else { return println!("the map is not there yet") };
    for class in ClassId::all() {
        let mut p = Play::on(map.clone());
        let map = p.w.zones[0].map.id;
        let mut c = Character::new("Wick".into(), class, 0, map, p.w.zones[0].map.start);
        c.home = map;
        let mut key = p.w.enter(c, Hand::Agent);
        let (mut falls, mut fell) = (0, false);
        let mut kills = 0;
        for t in 0..1200 {
            let g = p.w.glance(key).unwrap();
            if g.down.is_some() { if !fell { falls += 1; fell = true; p.w.tell(key, Up::GiveUp); } }
            else {
                fell = false;
                let idle = g.task.as_ref().is_none_or(|t| t.state != State::Going);
                if g.life[0] < g.life[1] * 0.4 && !g.around.iter().any(|n| n.after_me) { let _ = p.w.errand(key, Errand::Stop); }
                else if idle && g.life[0] > g.life[1] * 0.8 {
                    let low = MonsterId::all().filter(|m| m.get().level[0] <= g.level + 1).collect::<Vec<_>>();
                    let near = g.around.iter().any(|n| n.kind == crate::Kind::Loot);
                    let stray = low.into_iter().find(|m| m.get().id == "stray");
                    let _ = p.w.errand(key, if near { Errand::PickUp { who: None } } else { Errand::Hunt { monster: stray, count: 1 } });
                }
                let c = &p.w.people[&key].c;
                if c.points > 0 { let main = (0..4).max_by_key(|&a| class.get().attributes[a]).unwrap(); p.w.heed(key, Up::Raise { attribute: main as u8 }) }
                let c = &p.w.people[&key].c;
                if c.skill_points > 0 { let list: Vec<SkillId> = SkillId::all().filter(|s| s.get().class == Some(class)).collect(); for s in list { p.w.heed(key, Up::Learn { skill: s }); } let c = p.w.people.get_mut(&key).unwrap(); for (i, s) in c.c.skills.clone().iter().filter(|s| econ::grow::active(s.0)).take(rules::numbers::BAR).enumerate() { c.c.bar[i] = Some(s.0) } }
            }
            if t == 600 { let c = p.w.leave(key).unwrap(); key = p.w.enter(c, Hand::Agent) }
            p.run(TICKS);
            kills += p.news(key).iter().filter(|n| matches!(n, News::Xp { .. })).count();
            p.out.clear();
        }
        let c = p.w.character(key).unwrap();
        println!("{}: {kills} kills, level {} with {} cells and {} things, fell {falls} times in twenty minutes", class.get().name, c.level, c.cells, c.bag.iter().flatten().count());
        assert!(c.level >= 2, "{} learned nothing", class.get().name);
    }
}

// Things are neither made nor lost.

#[test]
fn things_change_hands_and_none_is_lost() {
    let map = field(MapKind::Hold, 30, 30, "");
    let mut p = Play::on(map);
    let keys: Vec<Key> = (0..8).map(|i| { let mut c = hero(&format!("P{i}"), "warden", 5); c.cells = 1000; for k in 0..10 { c.bag[k + 6] = Some(Stack::new(ItemId(((i * 13 + k * 7) % ItemId::all().count()) as u16), 1 + (k % 3) as u16)) } p.put(c, [10.0 + i as f32, 15.0]) }).collect();
    p.run(2);
    let count = |p: &Play| {
        let mut all: BTreeMap<ItemId, u32> = BTreeMap::new();
        let mut cells = 0u64;
        for q in p.w.people.values() { cells += u64::from(q.c.cells); for s in q.c.bag.iter().chain(&q.c.worn).flatten() { *all.entry(s.item).or_default() += u32::from(s.count) } }
        for t in &p.w.zones[0].things { if let What::Loot { thing, cells: n, .. } = &t.what { cells += u64::from(*n); if let Some(s) = thing { *all.entry(s.item).or_default() += u32::from(s.count) } } }
        (all, cells)
    };
    let before = count(&p);
    let mut dice = Dice::new(11);
    for _ in 0..3000 {
        let k = *dice.pick(&keys);
        let bag = rules::numbers::BAG as u8;
        match dice.below(4) {
            0 => p.w.tell(k, Up::Drop { at: Place::Bag(dice.below(bag as usize) as u8), count: 1 + dice.below(3) as u16 }),
            1 => p.w.tell(k, Up::Move { from: Place::Bag(dice.below(bag as usize) as u8), to: Place::Bag(dice.below(bag as usize) as u8), count: 1 + dice.below(3) as u16 }),
            2 => { let list: Vec<Eid> = p.w.zones[0].things.iter().map(|t| t.id).collect(); if !list.is_empty() { let who = *dice.pick(&list); let _ = p.w.touch(k, who); } }
            _ => p.w.tell(k, Up::Sort),
        }
        p.run(1);
    }
    assert_eq!(before, count(&p));
}

// The real world.

/// Twenty of all classes play for an hour, by errands and by random messages.
#[test]
fn an_hour_with_twenty() {
    let maps = all_real();
    if maps.len() < 3 { return println!("the maps are not there yet") }
    let classes: Vec<ClassId> = ClassId::all().collect();
    // `SEED=n` plays another hour.
    let seed: u32 = std::env::var("SEED").ok().and_then(|s| s.parse().ok()).unwrap_or(99);
    let mut p = Play::seeded(maps, seed.into());
    let hold = MapId::find("halfway").unwrap();
    let wilds: Vec<MapId> = p.w.zones.iter().map(|z| z.map.id).filter(|m| m.get().kind != MapKind::Hold).collect();
    let mut dice = Dice::new(seed);
    let mut keys = vec![];
    for i in 0..20 {
        let level = [1u8, 3, 6, 10, 15, 20][i % 6];
        let mut c = hero(&format!("Bot{i}"), rules_name(classes[i % classes.len()]), level);
        (c.map, c.home, c.cells) = (if i % 5 == 0 { hold } else { *dice.pick(&wilds) }, hold, 500);
        c.at = p.w.zones[p.w.at[&c.map]].map.start;
        let key = p.w.enter(c, if i % 2 == 0 { Hand::Agent } else { Hand::Person });
        keys.push(key);
    }
    let (mut slain, mut falls, mut made, mut taught, mut talked) = (0, 0, 0, 0, 0);
    let mut worst: Vec<(f64, u32)> = vec![];
    let begun = worked();
    let steps = 3600 * TICKS;
    for t in 0..steps {
        for i in 0..keys.len() {
            if (t as usize + i * 7) % 100 != 0 { continue }
            let k = keys[i];
            if t % 12_000 < 100 && dice.roll() < 0.3 { let c = p.w.leave(k).unwrap(); keys[i] = p.w.enter(c, Hand::Agent); continue }
            let g = p.w.glance(k).unwrap();
            if g.down.is_some() { if dice.roll() < 0.3 { p.w.tell(k, Up::GiveUp) } continue }
            if g.talk.is_some() { let _ = p.w.errand(k, Errand::Answer { answer: dice.below(4) as u8 }); talked += 1; continue }
            if g.task.as_ref().is_some_and(|t| t.state == State::Going) && dice.roll() < 0.93 { continue }
            let pick = |kind: crate::Kind, dice: &mut Dice| { let l: Vec<Eid> = g.around.iter().filter(|n| n.kind == kind).map(|n| n.id).collect(); if l.is_empty() { None } else { Some(*dice.pick(&l)) } };
            let e = match dice.below(13) {
                0..=2 => Errand::Hunt { monster: None, count: 1 + dice.below(4) as u16 },
                3 => Errand::Gather { who: None },
                4 => Errand::PickUp { who: None },
                5 => match pick(crate::Kind::Npc, &mut dice) { Some(who) => Errand::Talk { who }, None => Errand::PickUp { who: None } },
                6 => Errand::Travel { to: *dice.pick(&wilds) },
                7 => if g.map.get().kind == MapKind::Hold { Errand::Travel { to: *dice.pick(&wilds) } } else { Errand::Hunt { monster: None, count: 2 } },
                8 => { let r = rules::content::RecipeId(dice.below(rules::content().recipes.len()) as u16); Errand::Work { recipe: r, count: 2 } }
                9 => { let q = dice.pick(&g.places).clone(); Errand::Place { name: q.0 } }
                10 => match pick(crate::Kind::Person, &mut dice) { Some(who) => Errand::Follow { who }, None => Errand::Drink },
                11 => {
                    let bar: Vec<SkillId> = g.skills.iter().map(|s| s.skill).collect();
                    for _ in 0..20 { let s = *dice.pick(&bar); let x = g.at[0] + dice.between(-9.0, 9.0); p.w.tell(k, Up::Do { skill: s, x, y: g.at[1] + dice.between(-9.0, 9.0), target: g.around.first().map(|n| n.id) }); }
                    let n = dice.below(rules::numbers::BAG) as u8;
                    p.w.tell(k, Up::Use { at: Place::Bag(n) });
                    p.w.tell(k, Up::Drop { at: Place::Bag(dice.below(rules::numbers::BAG) as u8), count: 1 });
                    p.w.tell(k, Up::Sort);
                    continue;
                }
                _ => { let other = g.around.iter().find(|n| n.kind == crate::Kind::Person).map(|n| n.name.clone()).unwrap_or_default(); p.w.tell(k, Up::Crew(Crew::Invite { name: other })); p.w.tell(k, Up::Crew(if dice.roll() < 0.8 { Crew::Accept } else { Crew::Leave })); continue }
            };
            let _ = p.w.errand(k, e);
        }
        let one = worked();
        p.run(1);
        worst.push((worked() - one, t));
        if worst.len() > 400 { worst.sort_by(|a, b| b.0.total_cmp(&a.0)); worst.truncate(6) }
        for (_, d) in std::mem::take(&mut p.out) {
            match d { Down::News(l) => for n in l { match n { News::Dies { .. } => slain += 1, News::TradeXp { .. } => taught += 1, _ => {} } }, Down::Worked { .. } => made += 1, Down::Frame(f) if f.me.down.is_some_and(|d| d >= rules::numbers::DOWN - 0.12) => falls += 1, _ => {} }
        }
        if t % 200 == 0 {
            for z in &p.w.zones {
                let mut ids = std::collections::HashSet::new();
                for b in &z.bodies {
                    assert!(b.x.is_finite() && b.y.is_finite() && b.life.is_finite() && b.charge.is_finite() && b.life >= 0.0 && b.life <= b.top + 0.01, "a broken body in {}", z.map.id.get().name);
                    assert!(b.x >= 0.0 && b.y >= 0.0 && b.x <= z.map.w as f32 && b.y <= z.map.h as f32);
                    assert!(ids.insert(b.id));
                    assert_eq!(z.find(b.id).map(|a| z.bodies[a].id), Some(b.id));
                    if b.person() { assert!(z.map.walkable(b.x, b.y), "{} stands in a wall of {} at {} {}", b.card.as_ref().unwrap().name, z.map.id.get().name, b.x, b.y) }
                }
                assert!(z.shots.len() < 500 && z.grounds.len() < 200 && z.things.len() < 3000, "{} shots, {} fields, {} things", z.shots.len(), z.grounds.len(), z.things.len());
            }
            for q in p.w.people.values() { assert!(p.w.zones[q.zone].find(q.eid).is_some()) }
        }
    }
    let levels: Vec<u8> = keys.iter().map(|k| p.w.character(*k).unwrap().level).collect();
    println!("{slain} deaths were heard, {falls} falls, {made} things made, {taught} lessons in trades, {talked} answers; levels {levels:?}; {:.3} ms a step, the worst {:.1?}", (worked() - begun) / f64::from(steps), { worst.sort_by(|a, b| b.0.total_cmp(&a.0)); &worst[..6] });
    assert!(slain > 100 && falls > 0);
    let saved = p.w.save();
    let again = World::new(all_real(), Some(saved), 1, p.now);
    assert!((again.save().clock - p.w.save().clock).abs() < 1e-6);
}

/// Prints how long a step takes in a full hold and in five big fights. Runs in release: `cargo test --release -- --ignored --nocapture`.
#[test]
#[ignore]
fn how_long_a_step_takes() {
    let tell = |what: &str, p: &mut Play, each: &mut dyn FnMut(&mut Play, u32)| {
        let mut times: Vec<f64> = vec![];
        for t in 0..1200 { each(p, t); let one = worked(); p.run(1); times.push(worked() - one); p.out.clear() }
        times.sort_by(f64::total_cmp);
        let mean = times.iter().sum::<f64>() / times.len() as f64;
        println!("{what}: {mean:.2} ms a step, 99 of 100 below {:.2}, the worst {:.2}", times[times.len() * 99 / 100], times[times.len() - 1]);
        times[times.len() * 99 / 100]
    };
    let mut dice = Dice::new(1);
    let classes: Vec<ClassId> = ClassId::all().collect();

    let mut p = Play::on(real("halfway").unwrap_or_else(|| field(MapKind::Hold, 120, 120, "")));
    let keys: Vec<Key> = (0..200).map(|i| { let at = p.w.zones[0].map.start; let at = [at[0] + dice.between(-14.0, 14.0), at[1] + dice.between(-14.0, 14.0)]; let c = hero(&format!("P{i}"), rules_name(classes[i % 6]), 10); p.put(c, at) }).collect();
    let mut ways = vec![(0i8, 0i8); 200];
    let hold = tell("200 people in one hold, all walking", &mut p, &mut |p, t| for (i, k) in keys.iter().enumerate() {
        if (t as usize + i) % 30 == 0 { let a = (i as f32 * 2.4 + t as f32).sin() * 3.1; ways[i] = ((a.cos() * 100.0) as i8, (a.sin() * 100.0) as i8) }
        p.w.tell(*k, Up::Step { seq: t, dx: ways[i].0, dy: ways[i].1 });
    });

    let mut p = Play::on(field(MapKind::Field, 180, 180, r#","walls":[[60,20,61,70],[90,90,120,91],[30,120,31,150]]"#));
    let kinds: Vec<MonsterId> = MonsterId::all().filter(|m| m.get().brain != Brain::Boss).collect();
    let mut keys = vec![];
    for g in 0..5 {
        let mid = [30.0 + (g % 3) as f32 * 55.0, 40.0 + (g / 3) as f32 * 70.0];
        for i in 0..5 { let c = hero(&format!("G{g}{i}"), rules_name(classes[i % 6]), 20); let at = [mid[0] + i as f32, mid[1]]; let k = p.put(c, at); keys.push(k) }
        for i in 0..60 { let a = i as f32 * 0.7; let id = p.beast(kinds[(i * 3 + g) % kinds.len()], 5, [mid[0] + a.cos() * (6.0 + (i % 7) as f32), mid[1] + a.sin() * (6.0 + (i % 7) as f32)]); let b = p.of(id); (b.top, b.life) = (1e5, 1e5) }
    }
    p.run(1);
    let (mut busy, mut blows) = (0usize, 0usize);
    let fight = tell("five groups of five, each among 60 creatures", &mut p, &mut |p, t| for (i, k) in keys.iter().enumerate() {
        p.full(*k);
        if t % 40 == 0 { let _ = p.w.errand(*k, Errand::Hunt { monster: None, count: 50 }); }
        if i == 0 { let z = &p.w.zones[0]; busy += z.bodies.iter().filter(|b| b.alive() && b.mind.as_ref().is_some_and(|m| m.mood == crate::mind::Mood::Hunt)).count(); blows += z.bodies.iter().filter(|b| b.deed.is_some()).count() }
    });
    println!("on average {} creatures hunted and {} bodies were in the middle of a skill", busy / 1200, blows / 1200);
    assert!(busy / 1200 > 200, "that was no fight: {} hunted", busy / 1200);
    assert!(hold < 25.0 && fight < 25.0, "too slow: {hold} and {fight}");
}

/// Everything on the real maps can be touched from where one can walk to.
#[test]
fn everything_is_within_reach() {
    let mut bad = vec![];
    for map in all_real() {
        let z = Zone::new(map, 1, 1);
        let s = crate::path::size(crate::BODY);
        for t in &z.things {
            let what = match &t.what { What::Npc { npc, .. } => npc.get().name.clone(), What::Node { node, .. } => node.get().name.clone(), What::Station { station } => station.get().name.clone(), What::Portal { index } => format!("the way to {}", z.map.portals[*index].to.get().name), What::Loot { .. } => continue };
            let mid = [(t.edges[0] + t.edges[2]) / 2.0, (t.edges[1] + t.edges[3]) / 2.0];
            let near = (0..64).filter_map(|i| { let a = i as f32 * 0.0982; (0..14).map(|d| [mid[0] + a.cos() * d as f32 * 0.4, mid[1] + a.sin() * d as f32 * 0.4]).filter(|p| z.ways.within(z.map.start, *p, s, 0) == Some(*p)).map(|p| t.far(p[0], p[1])).min_by(f32::total_cmp) }).min_by(f32::total_cmp);
            if near.is_none_or(|d| d > crate::people::TOUCH - 0.3) { bad.push(format!("{}: {what} at {:.1} {:.1}, {near:?}", z.map.id.get().id, t.x, t.y)) }
        }
    }
    for b in &bad { println!("OUT OF REACH {b}") }
    assert!(bad.is_empty(), "{} things are out of reach", bad.len());
}

/// Agents do by errands what people do by hand.
#[test]
fn an_agent_gets_about() {
    let maps = all_real();
    if maps.iter().all(|m| m.id != MapId::find("verge").unwrap()) || maps.len() < 2 { return println!("the maps are not there yet") }
    let mut p = Play::new(maps);
    let hold = MapId::find("halfway").unwrap();
    let mut c = hero("Ada", "outrider", 6);
    (c.map, c.home, c.at) = (hold, hold, [0.0; 2]);
    let key = p.w.enter(c, Hand::Agent);
    p.run(2);
    let g = p.w.glance(key).unwrap();
    let npc = g.around.iter().find(|n| n.kind == crate::Kind::Npc).expect("somebody to talk to").clone();
    p.w.errand(key, Errand::Talk { who: npc.id }).unwrap();
    p.run(60 * TICKS);
    let g = p.w.glance(key).unwrap();
    assert!(g.talk.is_some() || g.task.as_ref().is_some_and(|t| t.note.contains("nothing to say")), "{:?}", g.task);
    let to = MapId::find("verge").unwrap();
    if let Err(why) = p.w.errand(key, Errand::Travel { to }) { return println!("no way to the verge: {why}") }
    p.run(180 * TICKS);
    assert_eq!(p.w.character(key).unwrap().map, to, "{:?} at {:?}", p.w.glance(key).unwrap().task, p.at(key));
    p.w.errand(key, Errand::Hunt { monster: None, count: 2 }).unwrap();
    p.run(240 * TICKS);
    let g = p.w.glance(key).unwrap();
    println!("{:?}; life {:?}; {} things in the bag; last heard {:?}", g.task, g.life, g.bag.len(), g.heard.iter().rev().take(4).collect::<Vec<_>>());
    let c = p.w.character(key).unwrap();
    assert!(c.xp > 0 || c.level > 6 || c.deaths > 0);
    let open: Vec<NodeId> = NodeId::all().filter(|n| econ::make::may_gather(c, *n).is_ok()).collect();
    if open.is_empty() { return }
    let learned = |c: &Character| c.trades.values().sum::<u32>();
    let before = learned(c);
    if !p.w.upright(key) || p.w.character(key).unwrap().map != to { return }
    p.w.errand(key, Errand::Gather { who: None }).unwrap();
    p.run(240 * TICKS);
    assert!(learned(p.w.character(key).unwrap()) > before || !p.w.upright(key), "{:?}", p.w.glance(key).unwrap().task);
}

/// Everybody near hears a hand begin its work, run low and take a cell.
#[test]
fn a_hand_is_heard() {
    use crate::Order;
    let Some(verge) = real("verge") else { return println!("the map is not there yet") };
    let mut p = Play::on(verge);
    let k = employed(&mut p, "Spool", "fitter", 20, 0);
    let _ = econ::bag::give(&mut p.w.people.get_mut(&k).unwrap().c, Stack::new(ItemId::find("warm_cell").unwrap(), 1));
    let heard = |p: &Play, cue: &str| p.news(k).iter().filter(|n| matches!(n, News::Burst { look, .. } if look == cue)).count();
    p.out.clear();
    p.w.work(k, plan(vec![Order::Gather { node: None, item: None, count: None, until: 90 }], None)).unwrap();
    p.run(TICKS);
    assert_eq!((heard(&p, "hand_rises"), heard(&p, "hand_low")), (1, 0));
    let b = p.w.body(k).unwrap();
    b.charge = b.full * crate::shift::LOW - 1.0;
    p.run(3 * TICKS);
    assert_eq!((heard(&p, "hand_low"), heard(&p, "cell_in")), (1, 1));
}

/// What a job asks for stays with the hand when it sells or hands over all it has.
#[test]
fn a_hand_keeps_what_its_jobs_ask_for() {
    use crate::{Order, State};
    let Some(map) = real("halfway") else { return println!("the map is not there yet") };
    let mut p = Play::on(map);
    let k = employed(&mut p, "Crate", "porter", 5, 200);
    let tin = ItemId::find("dented_tin").unwrap();
    let c = &mut p.w.people.get_mut(&k).unwrap().c;
    let job = rules::content::QuestId::find("w_tins").unwrap();
    let rules::content::Goal::Hold(_, asked) = job.get().steps[0].goal else { panic!("the job is another one now") };
    c.quests.insert(job, rules::person::Progress::On { step: 0, count: 0 });
    let _ = econ::bag::give(c, Stack::new(tin, asked + 5));
    let (s, t) = finish(&mut p, k, vec![Order::Sell { item: None, keep: 0, least: None }], Some(1), 200);
    assert_eq!((s.state, p.w.character(k).unwrap().holds(tin), t.rounds), (State::Done, u32::from(asked), 0), "{}", s.note);
    assert!(t.left_out.contains_key(&format!("Selling: it kept {asked} Dented tin for {}.", job.get().name)), "{:?}", t.left_out);
    p.w.work(k, plan(vec![Order::HandOver { to: "Mara".into(), item: None }], Some(1))).unwrap();
    p.run(30 * TICKS);
    assert!(p.w.asks().is_empty() && p.w.character(k).unwrap().holds(tin) == u32::from(asked), "{}", p.w.shift(k).unwrap().note);
}

/// The number of a purchase is the most: a list buys what the purse and the bag allow. One purchase alone is all or nothing.
#[test]
fn a_hand_buys_what_it_can_pay() {
    use crate::{Order, State};
    let Some(map) = real("halfway") else { return println!("the map is not there yet") };
    let mut p = Play::on(map);
    let rag = ItemId::find("rag").unwrap();
    let buy = Order::Buy { item: rag, count: 999, most: None };
    let k = employed(&mut p, "Crate", "porter", 5, 40);
    let (s, _) = finish(&mut p, k, vec![buy.clone()], Some(1), 120);
    assert!(s.state == State::Failed && s.note.contains("short") | s.note.contains("left") && p.w.character(k).unwrap().holds(rag) == 0, "{}", s.note);
    let (s, _) = finish(&mut p, k, vec![buy.clone(), Order::Charge], Some(1), 120);
    let c = p.w.character(k).unwrap();
    assert!(s.state == State::Done && c.holds(rag) > 5 && c.cells < 5, "{} rags, {} cells: {}", c.holds(rag), c.cells, s.note);
    // Nothing for two rounds ends it.
    let (s, t) = finish(&mut p, k, vec![buy, Order::Charge], None, 120);
    assert!(s.state == State::Failed && s.note.contains("nothing left") && t.left_out.keys().any(|w| w.contains("short")), "{}, {:?}", s.note, t.left_out);
}

/// The nearest shop may not have it.
#[test]
fn a_hand_goes_to_the_one_who_sells_it() {
    use crate::{Order, State};
    let Some(map) = real("halfway") else { return println!("the map is not there yet") };
    let mut p = Play::on(map);
    let rifle = ItemId::find("nail_rifle").unwrap();
    let k = employed(&mut p, "Crate", "lookout", 5, 400);
    let b = p.w.body(k).unwrap();
    (b.x, b.y) = (108.0, 60.0);
    let (s, _) = finish(&mut p, k, vec![Order::Buy { item: rifle, count: 1, most: None }], Some(1), 120);
    assert!(s.state == State::Done && p.w.character(k).unwrap().holds(rifle) == 1, "{}", s.note);
}

/// A weapon that is better than the one in hand is not sold with the rest, and an empty hand takes it up before it hunts.
#[test]
fn a_hand_keeps_its_best_weapon() {
    use crate::Order;
    use rules::content::Slot;
    let Some(map) = real("halfway") else { return println!("the map is not there yet") };
    let mut p = Play::on(map);
    let (rag, arm) = (ItemId::find("rag").unwrap(), Slot::Weapon as usize);
    let k = employed(&mut p, "Crate", "lookout", 5, 0);
    let c = &mut p.w.people.get_mut(&k).unwrap().c;
    let mine = c.worn[arm].take().expect("a lookout has a weapon");
    (c.bag[0], c.bag[1]) = (Some(mine.clone()), Some(Stack::new(rag, 5)));
    let (_, t) = finish(&mut p, k, vec![Order::Sell { item: None, keep: 0, least: None }, Order::Sell { item: None, keep: 0, least: None }], Some(1), 120);
    let c = p.w.character(k).unwrap();
    assert!(c.holds(rag) == 0 && c.holds(mine.item) == 1 && t.left_out.keys().any(|w| w.contains("better than what it has in hand")), "{:?}", t.left_out);
    p.w.work(k, plan(vec![Order::Hunt { monster: None, until: 90 }], None)).unwrap();
    p.run(TICKS);
    assert_eq!(p.w.character(k).unwrap().worn[arm].as_ref().map(|w| w.item), Some(mine.item));
}

/// A creature that is after a hand and cannot be reached does not hold it for ever.
#[test]
fn a_hand_leaves_what_it_cannot_reach() {
    use crate::Order;
    let Some(verge) = real("verge") else { return println!("the map is not there yet") };
    let mut p = Play::on(verge);
    let k = employed(&mut p, "Kite", "lookout", 5, 0);
    let z = p.zone();
    let size = crate::path::size(crate::BODY);
    // A place outside with a solid spot three or four metres off, behind which nobody is seen.
    let (at, wall) = z.things.iter().filter(|t| matches!(t.what, What::Node { .. }) && !z.safe(t.x, t.y)).filter_map(|t| z.ways.nearest([t.x, t.y], size, 12)).find_map(|at| {
        (0..32).map(|i| { let (s, c) = (i as f32 * std::f32::consts::FRAC_PI_8).sin_cos(); let d = if i < 16 { 3.0 } else { 4.0 }; [at[0] + c * d, at[1] + s * d] }).find(|q| !z.map.fits(q[0], q[1], 0.4) && !z.map.sees(at[0], at[1], q[0], q[1])).map(|q| (at, q))
    }).expect("no wall in The Verge");
    let b = p.w.body(k).unwrap();
    (b.x, b.y) = (at[0], at[1]);
    let me = p.eid(k);
    let id = p.beast(monster("collector"), 4, wall);
    p.w.work(k, plan(vec![Order::Hunt { monster: MonsterId::find("stray"), until: 90 }], None)).unwrap();
    let mut far = 0.0f32;
    for t in 0..90 * TICKS {
        let b = p.of(id);
        (b.x, b.y, b.life) = (wall[0], wall[1], b.top);
        if t % TICKS == 0 { let i = p.zone().find(id).unwrap(); p.zone().notice(i, me, false) }
        p.full(k);
        p.run(1);
        let (_, z, a) = p.w.whose(k).unwrap();
        far = far.max(z.bodies[a].far(at[0], at[1]));
        if far > 12.0 { break }
    }
    assert!(far > 12.0, "it stands {far} m from where it began: {:?}", p.w.shift(k).map(|s| s.note.clone()));
}

/// A crew goes on after the world was saved and begun again, for those who come back within ten minutes.
#[test]
fn a_crew_outlasts_a_restart() {
    let ground = || field(MapKind::Field, 60, 60, "");
    let mut p = Play::on(ground());
    let keys = [("Crate", 20.0), ("Wick", 22.0), ("Spool", 24.0)].map(|(n, x)| p.put(hero(n, "medic", 5), [x, 30.0]));
    p.run(2);
    for (k, name) in [(keys[1], "Wick"), (keys[2], "Spool")] { p.w.tell(keys[0], Up::Crew(Crew::Invite { name: name.into() })); p.w.tell(k, Up::Crew(Crew::Accept)); p.run(2) }
    let kept = serde_json::to_string(&p.w.save()).unwrap();
    // A save from before crews were kept opens too.
    let mut old: serde_json::Value = serde_json::from_str(&kept).unwrap();
    assert_eq!(old.as_object_mut().unwrap().remove("crews").unwrap().as_array().unwrap().len(), 1);
    assert!(World::new(vec![ground()], Some(serde_json::from_value(old).unwrap()), 7, 2_000).crews.is_empty());
    let back = keys.map(|k| p.w.character(k).unwrap().clone());
    let mut again = Play::on(ground());
    again.w = World::new(vec![ground()], Some(serde_json::from_str(&kept).unwrap()), 7, 2_000);
    again.run(60 * TICKS);
    let [a, b, late] = back;
    let (a, b) = (again.w.enter(a, Hand::Agent), again.w.enter(b, Hand::Person));
    again.run(2);
    let crew = again.w.people[&a].crew.expect("the first has no crew");
    assert_eq!(again.w.people[&b].crew, Some(crew));
    assert_eq!(again.w.mates(crew).iter().map(|m| (m.name.as_str(), m.online)).collect::<Vec<_>>(), [("Crate", true), ("Wick", true), ("Spool", false)]);
    again.run(600 * TICKS);
    let late = again.w.enter(late, Hand::Agent);
    again.run(2);
    assert!(again.w.people[&late].crew.is_none() && again.w.mates(crew).len() == 2);
}

/// Who hunts by itself at a level where a crew pays hears of it.
#[test]
fn a_lone_hunter_hears_of_crews() {
    use crate::Order;
    let maps = all_real();
    if maps.len() < 10 { return println!("the maps are not there yet") }
    let mut p = Play::seeded(maps, 1);
    let hunt = Order::Hunt { monster: None, until: 40 };
    let [low, one, two] = [("Crate", 12), ("Wick", 18), ("Spool", 18)].map(|(name, level)| {
        let mut c = dressed(name, "lookout", level);
        (c.map, c.home) = (MapId::find("cinder").unwrap(), MapId::find("halfway").unwrap());
        c.at = [12.0, 88.0];
        p.w.enter(c, Hand::Agent)
    });
    p.run(2);
    let there = MapId::find("lowwater");
    assert_eq!([low, one, two].map(|k| p.w.together(k, &hunt)), [None, there, there]);
    p.w.work(one, plan(vec![hunt.clone()], None)).unwrap();
    p.run(TICKS);
    assert_eq!(p.w.report(one).unwrap().together.as_deref(), Some("Low Water"));
    p.w.tell(one, Up::Crew(Crew::Invite { name: "Spool".into() }));
    p.w.tell(two, Up::Crew(Crew::Accept));
    p.run(2);
    assert_eq!([one, two].map(|k| p.w.together(k, &hunt)), [None, None]);
}

/// What a hand buys for somebody else is no trade that loses.
#[test]
fn goods_handed_over_are_no_loss() {
    use crate::{Order, Other, State};
    let Some(map) = real("halfway") else { return println!("the map is not there yet") };
    let mut p = Play::on(map);
    let rag = ItemId::find("rag").unwrap();
    let k = employed(&mut p, "Crate", "porter", 5, 400);
    let mut owner = hero("Mara", "medic", 1);
    p.w.report(k);
    p.w.work(k, plan(vec![Order::Buy { item: rag, count: 5, most: None }, Order::HandOver { to: "Mara".into(), item: Some(rag) }, Order::Sell { item: None, keep: 0, least: None }], Some(4))).unwrap();
    for _ in 0..400 * TICKS {
        p.run(1);
        for (k, up) in p.w.asks() { let Up::Pass { at, count, .. } = up else { panic!("{up:?} was asked for") }; owner.stash.fill(None); p.w.pass(k, at, count, Other::Away(&mut owner)).unwrap(); }
        if p.w.shift(k).unwrap().state != State::Going { break }
    }
    let (s, t) = (p.w.shift(k).unwrap(), p.w.report(k).unwrap());
    assert!(s.state == State::Done && t.losses.is_empty() && t.handed[&rag] == 20, "{}, {:?}, {:?}", s.note, t.losses, t.handed);
}

/// A list that names no map leads to a field that suits the hand, and on ground that it has outgrown it learns of a better one.
#[test]
fn a_hand_finds_its_own_ground() {
    use crate::{Order, State};
    let maps = all_real();
    if maps.len() < 10 { return println!("the maps are not there yet") }
    let (hold, verge) = (MapId::find("halfway").unwrap(), MapId::find("verge").unwrap());
    let hunt = || Order::Hunt { monster: None, until: 1 };
    for (of, level) in [("lookout", 1), ("lookout", 12), ("lookout", 15), ("lookout", 20), ("fitter", 1), ("porter", 12)] {
        let mut p = Play::seeded(maps.clone(), 3);
        let mut c = dressed("Crate", of, level);
        (c.map, c.home) = (hold, hold);
        let k = p.w.enter(c, Hand::Agent);
        p.run(2);
        let work = if of == "lookout" { hunt() } else { Order::Gather { node: None, item: None, count: None, until: 5 } };
        p.w.work(k, plan(vec![work, Order::Sell { item: None, keep: 0, least: None }], Some(1))).unwrap();
        let list = p.w.shift(k).unwrap().plan.orders.clone();
        let (Order::Travel { to }, Order::Travel { to: back }) = (&list[0], &list[2]) else { panic!("{list:?}") };
        let own = if level == 1 { *to == verge } else { of != "lookout" || *to != verge };
        assert!(list.len() == 4 && *back == hold && own, "{of} {level} goes to {}", to.get().name);
    }
    let mut p = Play::seeded(maps, 3);
    let mut c = dressed("Crate", "lookout", 12);
    (c.map, c.home) = (hold, hold);
    let k = p.w.enter(c, Hand::Agent);
    p.run(2);
    p.w.report(k);
    p.w.work(k, plan(vec![Order::Travel { to: verge }, Order::Hunt { monster: None, until: 10 }], Some(1))).unwrap();
    for _ in 0..900 * TICKS { p.run(1); if p.w.shift(k).unwrap().state != State::Going { break } }
    let t = p.w.report(k).unwrap();
    assert!(t.finds > 0 && t.thin * 2 > t.finds && t.better.as_deref() == Some("Cinder"), "{} of {}, {:?}", t.thin, t.finds, t.better);
}

/// Where hands of each level would go, for the eye.
#[test]
#[ignore = "prints a table"]
fn where_hands_go() {
    use crate::Order;
    let only = std::env::var("ONLY").unwrap_or_default();
    let maps = all_real();
    for (hold, of, work) in [("halfway", "lookout", "hunt"), ("tether", "lookout", "hunt"), ("halfway", "porter", "hunt"), ("halfway", "fitter", "gather"), ("halfway", "porter", "gather"), ("tether", "porter", "gather")] {
        for level in [1, 5, 8, 10, 12, 15, 17, 20, 22, 25] {
            if !format!("{hold}-{of}-{work}-{level}-").contains(&only) { continue }
            let (mut to, mut sums) = (BTreeMap::<&str, u32>::new(), [0.0f32; 6]);
            for luck in 0..4 {
                let mut p = Play::seeded(maps.clone(), u64::from(luck) + 1);
                let mut c = outfit("Crate", of, level, luck);
                (c.map, c.home) = (MapId::find(hold).unwrap(), MapId::find(hold).unwrap());
                let k = p.w.enter(c, Hand::Agent);
                p.run(2);
                let order = if work == "hunt" { Order::Hunt { monster: None, until: 40 } } else { Order::Gather { node: None, item: None, count: None, until: 40 } };
                let (q, z, a) = p.w.whose(k).unwrap();
                for (sum, m) in sums.iter_mut().zip(["verge", "cinder", "lowwater", "fulfilment", "white", "glasswood"]) { *sum += p.w.zones[p.w.at[&MapId::find(m).unwrap()]].yields(&q.c, &z.bodies[a], &order) / 4.0 }
                *to.entry(p.w.ground_for(k, &order).map_or("nowhere", |m| m.get().name.as_str())).or_default() += 1;
            }
            println!("{hold:8} {of:8} {work:6} L{level:2}: verge {:.2} cinder {:.2} lowwater {:.2} fulfilment {:.2} white {:.2} glasswood {:.2} {to:?}", sums[0], sums[1], sums[2], sums[3], sums[4], sums[5]);
        }
    }
}

/// Nobody bends down with something at their back.
#[test]
fn nobody_gathers_in_a_fight() {
    use crate::State;
    let Some(verge) = real("verge") else { return println!("the map is not there yet") };
    let mut p = Play::on(verge);
    let k = employed(&mut p, "Spool", "fitter", 5, 0);
    // The start of the map is a safe place, so it begins beside the first node outside.
    let z = p.zone();
    let at = z.things.iter().filter(|t| matches!(t.what, What::Node { .. }) && !z.safe(t.x, t.y)).map(|t| [t.x, t.y]).min_by(|a, b| a[0].total_cmp(&b[0])).unwrap();
    let at = z.ways.nearest(at, crate::path::size(crate::BODY), 12).unwrap();
    let b = p.w.body(k).unwrap();
    (b.x, b.y) = (at[0], at[1]);
    p.w.errand(k, Errand::Gather { who: None }).unwrap();
    p.run(2);
    let me = p.eid(k);
    let id = p.beast(monster("stray"), 1, [at[0] + 2.0, at[1]]);
    let i = p.zone().find(id).unwrap();
    p.zone().notice(i, me, false);
    p.run(3);
    let (going, why) = p.w.people[&k].job.as_ref().unwrap().outcome();
    assert!(!going && why.as_ref().is_some_and(|w| w.contains("after you") && w.contains("Stray") && w.ends_with("fight or go.")), "{why:?}");
    assert!(p.w.errand(k, Errand::Gather { who: None }).is_err());
    assert_eq!(p.w.shift(k).map(|s| s.state == State::Going), None);
}

/// A fight that wounds nobody: who shoots goes closer, and later lets it be.
#[test]
fn a_fight_without_a_wound_ends() {
    let Some(verge) = real("verge") else { return println!("the map is not there yet") };
    let mut p = Play::on(verge);
    let k = employed(&mut p, "Crate", "lookout", 5, 0);
    let z = p.zone();
    let at = z.things.iter().filter(|t| matches!(t.what, What::Node { .. }) && !z.safe(t.x, t.y)).map(|t| [t.x, t.y]).min_by(|a, b| a[0].total_cmp(&b[0])).unwrap();
    let at = z.ways.nearest(at, crate::path::size(crate::BODY), 12).unwrap();
    for q in &mut z.bodies { if q.side == Side::Wild { q.gone = true } }
    let b = p.w.body(k).unwrap();
    (b.x, b.y) = (at[0], at[1]);
    let to = (0..16).map(|i| { let (s, c) = (i as f32 * std::f32::consts::FRAC_PI_8).sin_cos(); [at[0] + c * 9.0, at[1] + s * 9.0] }).find(|q| p.zone().map.fits(q[0], q[1], 0.6) && p.zone().map.sees(at[0], at[1], q[0], q[1])).unwrap();
    let id = p.dummy(monster("courier"), 3, to);
    p.w.errand(k, Errand::Fight { who: id }).unwrap();
    let mut close = f32::MAX;
    for _ in 0..40 * TICKS {
        let b = p.of(id);
        (b.life, b.x, b.y) = (b.top, to[0], to[1]);
        p.full(k);
        p.run(1);
        let (_, z, a) = p.w.whose(k).unwrap();
        close = close.min(z.bodies[a].far(to[0], to[1]));
        if !p.w.people[&k].job.as_ref().is_some_and(|j| j.outcome().0) { break }
    }
    let end = p.w.people[&k].job.as_ref().and_then(|j| j.outcome().1);
    assert!(close < 5.0 && end.as_deref().is_some_and(|e| e.starts_with("It takes no harm")), "{close}, {end:?}");
}

/// A list that cannot be done is refused, and one that did nothing says so.
#[test]
fn a_hand_says_what_came_of_its_work() {
    use crate::Order;
    let Some(map) = real("halfway") else { return println!("the map is not there yet") };
    let mut p = Play::on(map);
    let k = employed(&mut p, "Crate", "porter", 1, 0);
    let recipe = rules::content::RecipeId::all().find(|r| r.get().level > 3).unwrap();
    let why = p.w.work(k, plan(vec![Order::Make { recipe, count: 0 }], Some(1))).unwrap_err();
    assert!(why.contains(" needs ") && why.contains(", and it has 1."), "{why}");
    let (s, _) = finish(&mut p, k, vec![Order::Sell { item: None, keep: 0, least: None }], Some(1), 60);
    assert_eq!(s.note, "Every round is done, but nothing came of the last one. Selling: it had nothing to sell.");
}

/// Somebody asked for eight of a good, not for a kind of place.
#[test]
fn a_hand_gathers_so_many_of_a_good() {
    use crate::{Order, State};
    let (Some(verge), Some(halfway)) = (real("verge"), real("halfway")) else { return println!("the maps are not there yet") };
    let item = |n: &str| ItemId::find(n).unwrap();
    let mut p = Play::on(verge);
    let k = employed(&mut p, "Spool", "fitter", 5, 0);
    let tin = ItemId::all().find(|i| i.get().name == "Dented tin").unwrap();
    let ask = |item, count| Order::Gather { node: None, item: Some(item), count, until: 90 };
    let (s, t) = finish(&mut p, k, vec![ask(tin, Some(8))], Some(1), 1500);
    let holds = p.w.character(k).unwrap().holds(tin);
    println!("{holds} after {:.0} s: {:?}", 28800.0 - s.left, t.gained);
    assert!(s.state == State::Done && holds >= 8, "{holds}: {}", s.note);
    let (s, t) = finish(&mut p, k, vec![ask(tin, Some(8))], Some(1), 60);
    assert!(s.state == State::Done && t.left_out.keys().any(|w| w.contains("Dented tin already")), "{:?}, {}", t.left_out, s.note);
    let (s, _) = finish(&mut p, k, vec![ask(item("bandage"), Some(1))], Some(1), 60);
    assert!(s.state == State::Failed && s.note.starts_with("Nothing here gives Bandage"), "{}", s.note);
    let mut p = Play::on(halfway);
    let k = employed(&mut p, "Spool", "fitter", 5, 0);
    let (s, _) = finish(&mut p, k, vec![ask(tin, None)], Some(1), 60);
    assert!(s.note.starts_with("Nothing here gives Dented tin. It comes from ") && s.note.contains("Luggage"), "{}", s.note);
    assert!(crate::Shift::new(plan(vec![Order::Gather { node: None, item: None, count: Some(3), until: 50 }], None)).is_err());
}

/// Narrow gaps on The Verge that hands were stuck in.
#[test]
fn a_hand_gets_out_of_a_narrow_gap() {
    let Some(map) = real("verge") else { return println!("the map is not there yet") };
    for at in [[76.5, 92.2], [90.9, 106.7]] {
        let mut p = Play::on(map.clone());
        if !p.zone().map.fits(at[0], at[1], crate::BODY) || p.zone().ways.free(at, crate::path::size(crate::BODY)) { println!("{at:?} is no gap any more"); continue }
        let k = p.put(dressed("Wick", "lookout", 15), at);
        p.run(2);
        let b = p.w.body(k).unwrap();
        (b.x, b.y) = (at[0], at[1]);
        p.w.errand(k, Errand::Go { x: 70.0, y: 96.0 }).unwrap();
        for _ in 0..60 { if p.w.people[&k].job.as_ref().is_some_and(|j| j.outcome().0) { p.run(TICKS) } }
        let end = p.w.people[&k].job.as_ref().map(|j| j.outcome());
        assert_eq!(end, Some((false, None)), "from {at:?} it got to {:?}", p.at(k));
    }
}

//! The hand and the feet of the client against the real world, over a line that is slow, uneven and loses words.
//! `LINE_SAYS=1 cargo test -p ermo-client --test line -- --nocapture` tells of every correction.

use ermo::crowd::Crowd;
use ermo::feet::Feet;
use ermo::hand::{Controls, Hand as Fist, Press, Sight, ground_way, speed};
use ermo::path::{Spot, Ways};
use rules::chance::chance;
use rules::content::{ClassId, MapId, SkillId};
use rules::wire::{Down, Now, Up};
use rules::{Character, Map, numbers};
use std::collections::VecDeque;
use world::{Hand, World};

/// A way for words, in order like TCP: a lost one comes later, and those behind it wait.
struct Way<T> { lag: f64, waver: f64, loss: f32, on: VecDeque<(f64, T)>, last: f64, n: i32 }
impl<T> Way<T> {
    fn new([lag, waver, loss]: [f64; 3]) -> Way<T> { Way { lag, waver, loss: loss as f32, on: VecDeque::new(), last: 0.0, n: 0 } }
    fn put(&mut self, what: T, now: f64) {
        self.n += 1;
        let lost = if chance(self.n, 5, 71) < self.loss { self.lag * 2.0 + 0.2 } else { 0.0 };
        self.last = (now + self.lag + self.waver * f64::from(chance(self.n, 9, 13)) + lost).max(self.last);
        self.on.push_back((self.last, what));
    }
    fn take(&mut self, now: f64) -> Option<T> { if self.on.front()?.0 <= now { self.on.pop_front().map(|w| w.1) } else { None } }
}

#[derive(Debug, Default)]
struct Tally { fixes: u32, metres: f32, longest: f32, blows: u32, hurt: u32, near: f32, down: bool, jumps: u32 }

fn map(name: &str) -> Map {
    let path = format!("{}/../maps/out/{name}.json", env!("CARGO_MANIFEST_DIR"));
    rules::content();
    assert!(MapId::find(name).is_some(), "the content knows no map {name}");
    Map::read(&std::fs::read_to_string(&path).unwrap_or_else(|e| panic!("{path}: {e}"))).unwrap_or_else(|e| panic!("{path}: {e}"))
}

/// Somebody plays in a hurry by keys: runs, strikes, rolls and casts, for so many seconds.
fn hurry(class: &str, line: [f64; 3], seconds: f64, seed: i32) -> Tally {
    let ground = map("verge");
    let class = ClassId::of(class);
    let mut world = World::new(vec![ground.clone()], None, seed as u64, 1_800_000_000);
    let mut c = Character::new("Wick".into(), class, 0, ground.id, [36.0, 106.0]);
    c.bar[1] = Some(class.get().strike);
    c.bar[2] = SkillId::all().find(|s| s.get().class == Some(class) && s.get().level <= 1 && *s != class.get().strike && s.get().windup > 0.0);
    // The server refuses what nobody has learned, so the bar must not hold it.
    c.skills = c.bar.iter().flatten().map(|s| (*s, 1)).collect();
    let key = world.enter(c, Hand::Person);

    let (mut up, mut down) = (Way::new(line), Way::new(line));
    let (mut feet, mut hand, mut crowd, mut ways) = (Feet::new([36.0, 106.0]), Fist::default(), Crowd::default(), Ways::new(&ground, numbers::BODY));
    let (mut me, mut word, mut word_at, mut id): (Option<Box<Character>>, Now, f64, u32) = (None, Now::default(), 0.0, 0);
    let part = |n: i32, k: i32| chance(n + seed * 1000, k, 23);
    let says = std::env::var("LINE_SAYS").is_ok();
    let mut t = Tally::default();
    // The clock of the server does not beat with that of the client.
    let (mut now, mut beat, mut n, mut next, mut walk, mut frame, mut before, mut life) = (10.0f64, 10.013, 0, 11.0, [0.0f32; 2], 0, 0u32, 0.0);
    let from = now;
    while now < from + seconds {
        // A picture each 16 ms or so, and now and then a long one.
        frame += 1;
        let dt = 0.013 + 0.007 * f64::from(part(frame, 1)) + if part(frame, 2) < 0.004 { 0.18 } else { 0.0 };
        now += dt;
        while beat <= now {
            while let Some(u) = up.take(beat) { world.tell(key, u) }
            world.step(1_800_000_000 + beat as u64);
            for (k, d) in world.take() { if k == key { down.put(d, beat) } }
            beat += 0.05 + 0.002 * f64::from(part((beat * 20.0) as i32, 3) - 0.5);
        }
        while let Some(d) = down.take(now) {
            match d {
                Down::Enter { me, at, .. } => { (feet, hand, id) = (Feet::new(at), Fist::default(), me); crowd.clear() }
                Down::Me(c) => me = Some(c),
                Down::Frame(f) => {
                    crowd.hear(&f, id, now);
                    let held = numbers::hurry(f.me.effects.iter().map(|c| (c.effect, c.power))) == 0.0 || f.me.down.is_some();
                    feet.meant(f.tick, now);
                    feet.stuck = held;
                    let (fixes, fixed) = (feet.fixes, feet.fixed[0]);
                    feet.hear(&ground, [f.me.x, f.me.y], f.ack, held, now);
                    if feet.fixes > fixes && says {
                        println!("  {:7.3} s: off by {:.2} m, swing {:?}, dashes {}, held {held}, server stuck {}, rooted for {:.3} s", now - from, feet.fixed[0] - fixed, hand.swing.map(|s| (s.skill.get().id.as_str(), ((now - s.from) * 1000.0) as i32)), feet.dashing(), f.me.stuck, hand.rooted - now);
                    }
                    if f.me.life < life - 0.5 { t.hurt += 1 }
                    t.down |= f.me.down.is_some();
                    (life, word, word_at) = (f.me.life, f.me, now);
                }
                _ => {}
            }
        }
        let Some(me) = &me else { continue };
        if t.down { break }
        let sheet = numbers::sheet(me);
        feet.speed = speed(me, &sheet, &word);
        let mut c = Controls { walk, ground: [feet.at[0] + 3.0, feet.at[1]], ..Default::default() };
        let foe = crowd.all.values().filter(|b| b.foe()).min_by(|a, b| away(a.at, feet.at).total_cmp(&away(b.at, feet.at)));
        if let Some(b) = foe && away(b.at, feet.at) < 9.0 { (c.ground, c.over) = (b.at, Some(b.id)); if away(b.at, feet.at) < 6.0 { t.near += dt as f32 } }
        if now > next {
            n += 1;
            next = now + 0.25 + f64::from(part(n, 11)) * 0.6;
            let side = |k: i32| { let v = part(n, k); if v < 0.35 { -1.0 } else if v > 0.65 { 1.0 } else { 0.0 } };
            walk = if part(n, 12) < 0.85 { [side(13), side(14)] } else { [0.0; 2] };
            // Not too far from where the foes are.
            let off = [feet.at[0] - 41.0, feet.at[1] - 111.0];
            if off[0].hypot(off[1]) > 14.0 { walk = [(off[1] - off[0]).signum(), -(off[0] + off[1]).signum()] }
            c.walk = walk;
            let hit = Press { down: true, hit: true, up: false };
            match part(n, 15) { v if v < 0.45 => c.skills[1] = hit, v if v < 0.6 => c.roll = true, v if v < 0.75 => c.skills[2] = hit, _ => {} }
        }
        let s = Sight { map: &ground, crowd: &crowd, me, sheet: &sheet, now: &word, now_at: word_at, rests: &[0.0; 3], id, unix: 0 };
        hand.hear(&c, &s, &mut feet, now);
        let mut ups: Vec<Up> = std::mem::take(&mut hand.out);
        for _ in 0..10 {
            if !feet.due(now) { break }
            let way = hand.way(&c, &s, &mut ways, &feet, now);
            if let Some(u) = feet.step(&ground, way, now) { ups.push(u) }
        }
        t.blows += ups.iter().filter(|u| matches!(u, Up::Do { .. })).count() as u32;
        for u in ups { up.put(u, now) }
        let was = crowd.all.values().map(|b| (b.id, b.at)).collect::<std::collections::HashMap<_, _>>();
        crowd.flow(now, dt as f32, id);
        for b in crowd.all.values().filter(|b| b.id != id && b.moves() && b.alive()) { if let Some(o) = was.get(&b.id) && away(b.at, *o) / (dt as f32) > 16.0 { t.jumps += 1 } }
        feet.ease(dt as f32);
        if feet.fixes < before { before = 0 }
        before = before.max(feet.fixes);
    }
    (t.fixes, t.metres, t.longest) = (feet.fixes, feet.fixed[0], feet.fixed[1]);
    t
}

fn away(a: Spot, b: Spot) -> f32 { (a[0] - b[0]).hypot(a[1] - b[1]) }

#[test]
fn a_slow_line_does_not_pull_one_back() {
    for (name, line, most) in [("at home", [0.001, 0.002, 0.0], 10.0), ("80 ms", [0.04, 0.015, 0.02], 16.0), ("150 ms", [0.075, 0.02, 0.02], 32.0)] {
        let mut all = Tally::default();
        let mut seconds = 0.0;
        for class in ["warden", "breaker", "outrider", "operator", "burner", "medic"] {
            for seed in 1..=3 {
                let t = hurry(class, line, 60.0, seed);
                println!("{name:8} {class:9} {seed}: {t:?}");
                all = Tally { fixes: all.fixes + t.fixes, metres: all.metres + t.metres, longest: all.longest.max(t.longest), blows: all.blows + t.blows, hurt: all.hurt + t.hurt, near: all.near + t.near, down: false, jumps: all.jumps + t.jumps };
                seconds += 60.0;
            }
        }
        println!("{name}, {seconds:.0} s: {all:?}");
        assert!(all.blows > 100 && all.near > 60.0, "nobody fought: {all:?}");
        assert!(all.metres < most, "{name}: pulled back {} metres in {seconds} s, at most {most} are allowed", all.metres);
    }
}

/// Walks a round of eight seconds by keys on a line at home, so many pictures a second. Where the client and the server stand then.
fn round(pictures: f64) -> [Spot; 2] {
    let ground = map("halfway");
    let mut world = World::new(vec![ground.clone()], None, 1, 1_800_000_000);
    let start = [ground.start[0], ground.start[1]];
    let key = world.enter(Character::new("Wick".into(), ClassId::of("warden"), 0, ground.id, start), Hand::Person);
    let (mut feet, mut pace) = (Feet::new(start), None);
    // One instant after each beat of the server, so that no picture falls on a beat.
    let (mut beat, mut n) = (10.0, 0);
    loop {
        n += 1;
        let t = f64::from(n) / pictures;
        let now = 10.003 + t;
        while beat <= now { world.step(1_800_000_000); beat += 0.05 }
        for (k, d) in world.take() {
            if k != key { continue }
            match d {
                Down::Enter { at, .. } => feet = Feet::new(at),
                Down::Me(me) => pace = Some(speed(&me, &numbers::sheet(&me), &Now::default())),
                Down::Frame(f) => { feet.meant(f.tick, now); feet.hear(&ground, [f.me.x, f.me.y], f.ack, false, now) }
                _ => {}
            }
        }
        if let Some(p) = pace { feet.speed = p }
        // The keys change where a picture falls at every pace.
        let way = match (t + 0.001) as u32 { 2 | 3 => [1.0, 0.0], 4 | 5 => [0.0, 1.0], 6 | 7 => [-1.0, 0.0], 8 | 9 => [1.0, -1.0], _ => [0.0; 2] };
        while feet.due(now) { let w = if way == [0.0; 2] { way } else { ground_way(way[0], way[1]) }; if let Some(u) = feet.step(&ground, w, now) { world.tell(key, u) } }
        if t > 12.0 { let b = world.body(key).map(|b| [b.x, b.y]).expect("somebody"); assert!(away(b, start) > 2.0, "nobody walked: {b:?}"); return [feet.at, b] }
    }
}

#[test]
fn few_pictures_lead_to_the_same_place() {
    let ends = [60.0, 15.0, 5.0].map(round);
    println!("{ends:?}");
    for [here, there] in ends {
        assert!(away(here, there) < 0.02, "client and server parted: {ends:?}");
        assert!(away(here, ends[0][0]) < 0.3, "the pace of pictures changes the way: {ends:?}");
    }
}

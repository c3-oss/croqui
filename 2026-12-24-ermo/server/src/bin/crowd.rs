//! Fills a running server with people who walk out of Halfway and fight in the Verge, each on a line of its own.
//! `cargo run --release -p ermo-server --bin crowd -- [people] [seconds] [address]`

use rules::chance::Dice;
use rules::content::{ClassId, MapId, content};
use rules::wire::{Channel, Down, Eid, Frame, Intro, News, Seen, Up, VERSION, open, pack};
use rules::{Map, dist};
use std::collections::{HashMap, VecDeque};
use std::io::{ErrorKind, Read, Write};
use std::net::TcpStream;
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use tungstenite::{Message, WebSocket};

static BYTES: AtomicU64 = AtomicU64::new(0);
static FRAMES: AtomicU64 = AtomicU64::new(0);
static LATE: AtomicU64 = AtomicU64::new(0);
static BLOWS: AtomicU64 = AtomicU64::new(0);
static FALLS: AtomicU64 = AtomicU64::new(0);
static OUTSIDE: AtomicU64 = AtomicU64::new(0);

fn get(address: &str, path: &str) -> Option<String> {
    let mut s = TcpStream::connect(address).ok()?;
    write!(s, "GET {path} HTTP/1.0\r\nHost: {address}\r\n\r\n").ok()?;
    let mut all = String::new();
    s.read_to_string(&mut all).ok()?;
    all.split_once("\r\n\r\n").map(|(_, b)| b.to_string())
}

/// Steps from every half metre of a map to one place.
struct Field { w: usize, far: Vec<u32> }
impl Field {
    fn new(map: &Map, x: f32, y: f32) -> Field {
        let (w, h) = (map.w * 2, map.h * 2);
        let fits: Vec<bool> = (0..w * h).map(|i| map.fits((i % w) as f32 / 2.0 + 0.25, (i / w) as f32 / 2.0 + 0.25, 0.4)).collect();
        let mut far = vec![u32::MAX; w * h];
        let from = (y * 2.0) as usize * w + (x * 2.0) as usize;
        let Some(start) = (0..w * h).filter(|&i| fits[i]).min_by_key(|&i| (i % w).abs_diff(from % w) + (i / w).abs_diff(from / w)) else { return Field { w, far } };
        far[start] = 0;
        let mut queue = VecDeque::from([start]);
        while let Some(i) = queue.pop_front() {
            for n in [i.wrapping_sub(1), i + 1, i.wrapping_sub(w), i + w] { if n < w * h && fits[n] && far[n] == u32::MAX && (n % w).abs_diff(i % w) < 2 { far[n] = far[i] + 1; queue.push_back(n) } }
        }
        Field { w, far }
    }
    /// The way down from here, or none at the end of it.
    fn way(&self, x: f32, y: f32) -> Option<(f32, f32)> {
        let (i, j) = ((x * 2.0) as i32, (y * 2.0) as i32);
        let at = |u: i32, v: i32| if u < 0 || v < 0 || u as usize >= self.w { u32::MAX } else { self.far.get(v as usize * self.w + u as usize).copied().unwrap_or(u32::MAX) };
        let here = at(i, j);
        let (u, v) = (-3..=3).flat_map(|v| (-3..=3).map(move |u| (i + u, j + v))).min_by_key(|(u, v)| at(*u, *v))?;
        if here < 3 || at(u, v) == u32::MAX { return None }
        Some((u as f32 / 2.0 + 0.25 - x, v as f32 / 2.0 + 0.25 - y))
    }
}

/// Maps and ways that all share.
struct Atlas { address: String, maps: Mutex<HashMap<MapId, Arc<Map>>>, fields: Mutex<HashMap<(MapId, usize), Arc<Field>>> }
impl Atlas {
    fn map(&self, id: MapId) -> Option<Arc<Map>> {
        let mut maps = self.maps.lock().unwrap();
        if let Some(m) = maps.get(&id) { return Some(m.clone()) }
        let m = Arc::new(Map::read(&get(&self.address, &format!("/maps/{}.json", id.get().id))?).map_err(|e| eprintln!("{}: {e}", id.get().id)).ok()?);
        maps.insert(id, m.clone());
        Some(m)
    }
    /// The way to one of the goals of a map: its gates first, then where creatures live.
    fn field(&self, map: &Map, n: usize, x: f32, y: f32) -> Arc<Field> { self.fields.lock().unwrap().entry((map.id, n)).or_insert_with(|| Arc::new(Field::new(map, x, y))).clone() }
}

fn say(line: &mut WebSocket<TcpStream>, up: Up) -> Option<()> { line.send(Message::binary(pack(&up))).ok() }

#[derive(Default)]
struct Bot { me: Eid, map: Option<Arc<Map>>, now: Frame, seen: HashMap<Eid, Seen>, down: bool }
impl Bot {
    fn hear(&mut self, d: Down, atlas: &Atlas) {
        match d {
            Down::Enter { map, me, at, .. } => { *self = Bot { me, map: atlas.map(map), ..Default::default() }; (self.now.me.x, self.now.me.y) = (at[0], at[1]) }
            Down::Frame(f) => {
                for g in &f.gone { self.seen.remove(g); }
                for s in &f.seen { let mut s = s.clone(); if s.intro.is_none() { s.intro = self.seen.get_mut(&s.id).and_then(|o| o.intro.take()) } self.seen.insert(s.id, s); }
                if f.me.down.is_some() && !self.down { FALLS.fetch_add(1, Relaxed); }
                self.down = f.me.down.is_some();
                self.now = f;
            }
            Down::News(all) => { BLOWS.fetch_add(all.iter().filter(|n| matches!(n, News::Hit { by: Some(b), .. } if *b == self.me)).count() as u64, Relaxed); }
            _ => {}
        }
    }
    fn near(&self, pick: impl Fn(&Intro) -> bool) -> Option<(&Seen, f32)> {
        self.seen.values().filter(|s| s.life > 0 && s.intro.as_ref().is_some_and(|i| pick(i))).map(|s| (s, dist(s.x, s.y, self.now.me.x, self.now.me.y))).min_by(|a, b| a.1.total_cmp(&b.1))
    }
}

fn live(n: usize, run: u32, atlas: &Atlas, seconds: u64) -> Option<()> {
    // A system keeps a short queue of new connections, so nobody arrives at the same instant.
    std::thread::sleep(Duration::from_millis(5 * n as u64));
    let stream = TcpStream::connect(&atlas.address).map_err(|e| eprintln!("{n} could not connect: {e}")).ok()?;
    stream.set_nodelay(true).ok()?;
    let mut line = tungstenite::client(format!("ws://{}/ws", atlas.address), stream).ok()?.0;
    let name = format!("c{run:x} {n}");
    let mut dice = Dice::new(n as u32 + 1);
    let people: Vec<ClassId> = ClassId::all().filter(|c| !c.get().hand).collect();
    let class = people[dice.below(people.len())];
    say(&mut line, Up::Hello { version: VERSION, mark: content().mark, token: None })?;
    say(&mut line, Up::Register { name: name.clone(), pass: "one of the crowd".into() })?;
    loop {
        if let Message::Binary(b) = line.read().ok()? {
            match open::<Down>(&b)? {
                Down::Open { people, .. } if people.is_empty() => say(&mut line, Up::Make { name: name.clone(), class, body: 0 })?,
                Down::Open { .. } => break,
                Down::Refused { why } => { eprintln!("{name}: {why}"); return None }
                _ => {}
            }
        }
    }
    say(&mut line, Up::Enter { name })?;
    line.get_ref().set_read_timeout(Some(Duration::from_millis(2))).ok()?;
    let (start, mut last) = (Instant::now(), Instant::now());
    let (mut bot, mut seq, mut goal, mut turn) = (Bot::default(), 0u32, 0, 0);
    let (verge, strike) = (MapId::find("verge"), class.get().strike);
    let (mut beat, mut side) = (0u32, (0.0, 0.0));
    while start.elapsed().as_secs() < seconds {
        beat += 1;
        let (x, y) = (bot.now.me.x, bot.now.me.y);
        let mut way = None;
        if let Some(map) = bot.map.clone() {
            if beat % 20 == 0 && Some(map.id) == verge { OUTSIDE.fetch_add(1, Relaxed); }
            if bot.down { if beat % 40 == 0 { say(&mut line, Up::GiveUp)? } }
            else if let Some((foe, far)) = bot.near(|i| matches!(i, Intro::Monster { .. })).filter(|f| f.1 < 11.0) {
                let range = strike.get().range.max(1.4);
                if far > range * 0.8 { way = Some((foe.x - x, foe.y - y)) }
                if far < range + 0.6 && beat % 5 == 0 { let (id, fx, fy) = (foe.id, foe.x, foe.y); say(&mut line, Up::Do { skill: strike, x: fx, y: fy, target: Some(id) })? }
            } else {
                let gate = map.portals.iter().position(|p| Some(p.to) == verge);
                if let Some(g) = gate {
                    let a = map.portals[g].area;
                    way = atlas.field(&map, g, a[0] + a[2] / 2.0, a[1] + a[3] / 2.0).way(x, y).or(Some((a[0] + a[2] / 2.0 - x, a[1] + a[3] / 2.0 - y)));
                    if beat % 20 == 0 { if let Some((p, _)) = bot.near(|i| matches!(i, Intro::Portal { to, .. } if Some(*to) == verge)).filter(|p| p.1 < 6.0) { let who = p.id; say(&mut line, Up::Touch { who })? } }
                } else if !map.spawns.is_empty() {
                    if beat >= turn { (goal, turn) = (dice.below(map.spawns.len().min(12)), beat + 400) }
                    let a = map.spawns[goal].area;
                    way = atlas.field(&map, map.portals.len() + goal, a[0] + a[2] / 2.0, a[1] + a[3] / 2.0).way(x, y);
                    if way.is_none() { turn = 0 }
                }
                // Nobody walks in a perfect line.
                if beat % 30 == 0 { side = (dice.between(-0.4, 0.4), dice.between(-0.4, 0.4)) }
                way = way.map(|(u, v)| (u + side.0, v + side.1));
            }
        }
        if let Some((u, v)) = way { let l = u.hypot(v).max(0.01); seq += 1; say(&mut line, Up::Step { seq, dx: (u / l * 100.0) as i8, dy: (v / l * 100.0) as i8 })? }
        if dice.roll() < 0.0005 { say(&mut line, Up::Say { on: Channel::Near, text: "Anyone here?".into() })? }
        let next = start + Duration::from_millis(50) * beat;
        while Instant::now() < next {
            match line.read() {
                Ok(Message::Binary(b)) => {
                    BYTES.fetch_add(b.len() as u64, Relaxed);
                    let d = open::<Down>(&b)?;
                    if matches!(d, Down::Frame(_)) {
                        FRAMES.fetch_add(1, Relaxed);
                        if last.elapsed() > Duration::from_millis(250) { LATE.fetch_add(1, Relaxed); }
                        last = Instant::now();
                    }
                    bot.hear(d, atlas);
                }
                Err(tungstenite::Error::Io(e)) if matches!(e.kind(), ErrorKind::WouldBlock | ErrorKind::TimedOut) => {}
                Ok(_) => {}
                Err(_) => return None,
            }
        }
    }
    Some(())
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let number = |i: usize, usual: usize| args.get(i).map_or(usual, |a| a.parse().expect("a number"));
    let (people, seconds) = (number(0, 200), number(1, 60) as u64);
    let address = args.get(2).cloned().unwrap_or(format!("127.0.0.1:{}", ermo_server::PORT));
    let run = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).expect("a clock").as_secs() as u32 & 0xffff;
    let atlas = Arc::new(Atlas { address: address.clone(), maps: Mutex::default(), fields: Mutex::default() });
    let crowd: Vec<_> = (0..people).map(|n| {
        let atlas = atlas.clone();
        std::thread::Builder::new().stack_size(512 << 10).spawn(move || live(n, run, &atlas, seconds)).expect("a thread")
    }).collect();
    let stayed = crowd.into_iter().map(|t| t.join().ok().flatten()).filter(Option::is_some).count();
    let each = |n: u64| n as f64 / seconds as f64 / people as f64;
    println!("{stayed} of {people} stayed for {seconds} s: {:.1} frames and {:.1} KB a second each, {} gaps over 250 ms", each(FRAMES.load(Relaxed)), each(BYTES.load(Relaxed)) / 1024.0, LATE.load(Relaxed));
    println!("{:.0}% of the time in the Verge, {} blows, {} falls", 100.0 * each(OUTSIDE.load(Relaxed)), BLOWS.load(Relaxed), FALLS.load(Relaxed));
    println!("server: {}", get(&address, "/status").unwrap_or("gone".into()));
}

//! Ten minutes of play on every map, mixed into memory from the real places, creatures and skills. It writes numbers, about 1 MB a map.
//! `ERMO_PLAY=<folder> cargo test --release -p ermo-sound --test play -- --ignored --nocapture`, then `audio/make/play.py <folder>`.
//! With `ERMO_PLAY=-` it prints them, and `play.py --take <folder>` reads that. `ERMO_MAPS=verge,choir` and `ERMO_SECONDS=120` ask for less.

use ermo_sound::list::{Beast, LIST, beast, files_for, find, hum, step, tread};
use ermo_sound::{MAPS, Mood, Sound, Stand, Volumes, files_of, stands, warns};
use serde_json::Value;
use std::collections::{BTreeMap, HashMap};
use std::fmt::Write;
use std::path::{Path, PathBuf};

const RATE: usize = 48000;
const PICTURE: usize = RATE / 60;
const DT: f32 = 1.0 / 60.0;
type Spot = [f32; 2];

fn home() -> PathBuf { Path::new(env!("CARGO_MANIFEST_DIR")).join("..") }
fn read(path: &str) -> Value { serde_json::from_str(&std::fs::read_to_string(home().join(path)).unwrap()).unwrap() }
fn folder(path: &str, key: &str) -> Vec<Value> { let mut all: Vec<_> = std::fs::read_dir(home().join(path)).unwrap().flatten().map(|f| f.path()).filter(|f| f.extension().is_some_and(|e| e == "json")).collect(); all.sort(); all.iter().flat_map(|f| { let v: Value = serde_json::from_str(&std::fs::read_to_string(f).unwrap()).unwrap(); v[key].as_array().cloned().unwrap_or_default() }).collect() }
fn num(v: &Value) -> f32 { v.as_f64().unwrap_or(0.0) as f32 }
fn word(v: &Value) -> &str { v.as_str().unwrap_or("") }
fn list(v: &Value) -> &[Value] { v.as_array().map_or(&[], |a| a) }
fn away(a: Spot, b: Spot) -> f32 { (a[0] - b[0]).hypot(a[1] - b[1]) }
fn pan(at: Spot, here: Spot) -> f32 { ((at[0] - here[0] - (at[1] - here[1])) / 14.0).clamp(-1.0, 1.0) }

struct Dice(u32);
impl Dice {
    fn roll(&mut self) -> f32 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 17; self.0 ^= self.0 << 5; self.0 as f32 / u32::MAX as f32 }
    fn from(&mut self, a: f32, b: f32) -> f32 { a + (b - a) * self.roll() }
    /// Whether something that comes every so many seconds comes in this picture.
    fn every(&mut self, seconds: f32) -> bool { self.roll() < DT / seconds }
}

struct Skill { id: String, near: f32, far: f32, weight: f32, windup: f32, recover: f32, sound: String, harm: String, beam: f32 }
#[derive(Clone, Copy, PartialEq)]
enum Does { Calm, Comes, Raises(usize, f32), Rests(f32) }
struct Foe { kind: usize, at: Spot, to: Spot, does: Does, life: f32, walked: f32, told: f32, swung: f32, awake: bool, fast: f32 }
struct Kind { id: String, speed: [f32; 2], radius: f32, sight: f32, life: f32, boss: bool, family: String, skills: Vec<Skill> }
enum Stop { Node(String), Foes(usize), Talk, Craft(String), Read }

/// Everything one map needs, and the ears that go through it.
struct Play { s: Sound, map: String, now: f32, here: Spot, log: String, asked: BTreeMap<(String, i32, i32), usize>, dice: Dice, later: Vec<(f32, String, f32, Option<Spot>)>, danger: f32, hurt: f32 }
impl Play {
    fn say(&mut self, name: &str, loud: f32, at: Option<Spot>) { self.at(name, loud, at, 0.04) }
    fn at(&mut self, name: &str, loud: f32, at: Option<Spot>, spread: f32) {
        if name.is_empty() { return }
        let (p, far) = at.map_or((0.0, 0.0), |a| (pan(a, self.here), away(a, self.here)));
        assert!(ermo_sound::known(name), "{name}");
        self.s.play(name, loud, p, far, spread);
        let many = self.asked.len();
        let i = *self.asked.entry((name.into(), (loud * 20.0).round() as i32, (far / 2.0).round() as i32)).or_insert(many);
        writeln!(self.log, "{:.3}\t{name}\t{loud:.2}\t{p:.2}\t{far:.1}\t{i}", self.now).unwrap();
    }
    fn after(&mut self, wait: f32, name: &str, loud: f32, at: Option<Spot>) { self.later.push((self.now + wait, name.into(), loud, at)) }
}

/// Eight bands from 30 Hz to 12 kHz, for `play.py` too.
const EDGES: [f32; 9] = [30.0, 90.0, 180.0, 355.0, 710.0, 1400.0, 2800.0, 5600.0, 11900.0];
const LONG: usize = 2048;

/// Energy in the bands every 50 ms, of one channel at half the rate.
#[derive(Default)]
struct Ear { wait: Vec<f32>, heard: Vec<[f32; 8]> }
impl Ear {
    fn hear(&mut self, x: impl Iterator<Item = [f32; 2]>) {
        let x: Vec<f32> = x.map(|v| (v[0] + v[1]) / 2.0).collect();
        self.wait.extend(x.chunks(2).map(|c| c.iter().sum::<f32>() / 2.0));
        while self.wait.len() >= LONG { self.heard.push(bands(&self.wait[..LONG])); self.wait.drain(..RATE / 40); }
    }
}
fn bands(x: &[f32]) -> [f32; 8] {
    let (mut re, mut im): (Vec<f32>, Vec<f32>) = (x.iter().enumerate().map(|(i, v)| v * (0.5 - 0.5 * (std::f32::consts::TAU * i as f32 / LONG as f32).cos())).collect(), vec![0.0; LONG]);
    for i in 0..LONG { let j = i.reverse_bits() >> (usize::BITS - LONG.trailing_zeros()); if i < j { re.swap(i, j) } }
    let mut half = 1;
    while half < LONG {
        for k in 0..half {
            let (s, c) = (-std::f32::consts::PI * k as f32 / half as f32).sin_cos();
            for i in (k..LONG).step_by(half * 2) {
                let j = i + half;
                let (r, m) = (re[j] * c - im[j] * s, re[j] * s + im[j] * c);
                (re[j], im[j], re[i], im[i]) = (re[i] - r, im[i] - m, re[i] + r, im[i] + m);
            }
        }
        half *= 2;
    }
    let mut out = [0.0; 8];
    for k in 1..LONG / 2 {
        let hz = k as f32 * RATE as f32 / 2.0 / LONG as f32;
        if let Some(b) = (0..8).find(|&b| hz >= EDGES[b] && hz < EDGES[b + 1]) { out[b] += (re[k] * re[k] + im[k] * im[k]) / (LONG * LONG) as f32 / 0.1875 }
    }
    out
}

fn studio(names: impl Iterator<Item = String>) -> Sound {
    let mut s = Sound::studio(RATE as f32);
    for name in names { if let Ok(b) = std::fs::read(home().join(format!("audio/{name}.ogg"))) { s.load(&name, b) } }
    while s.waits() > 0 { s.tick() }
    s
}

fn play(map_id: &str, turn: usize, seconds: f32, out: &Path) {
    let map = read(&format!("maps/out/{map_id}.json"));
    let props: HashMap<String, Value> = folder("content/props", "props").into_iter().map(|p| (word(&p["id"]).to_string(), p)).collect();
    let all: HashMap<String, Value> = folder("content/monsters", "skills").into_iter().map(|p| (word(&p["id"]).to_string(), p)).collect();
    let kinds: Vec<Kind> = folder("content/monsters", "monsters").iter().map(|m| Kind {
        id: word(&m["id"]).into(), speed: [num(&m["speed"][0]), num(&m["speed"][1])], radius: num(&m["radius"]), sight: num(&m["sight"]), life: num(&m["life"]), boss: !list(&m["phases"]).is_empty(), family: word(&m["family"]).into(),
        skills: list(&m["skills"]).iter().filter_map(|k| { let s = all.get(word(&k["skill"]))?; let beam = list(&s["acts"]).iter().find(|a| a["do"] == "beam").map_or(0.0, |a| num(&a["seconds"])); Some(Skill { id: word(&s["id"]).into(), near: num(&k["near"]), far: num(&k["far"]), weight: k["weight"].as_f64().unwrap_or(1.0) as f32, windup: num(&s["windup"]), recover: num(&s["recover"]), sound: word(&s["sound"]).into(), harm: word(&s["acts"][0]["harm"]).into(), beam }) }).collect() }).collect();
    let class = &["warden", "breaker", "outrider", "burner", "medic", "fitter", "lookout", "operator", "porter"][turn % 9];
    let kit: Vec<Value> = folder("content/skills", "skills").into_iter().filter(|s| s["class"] == **class && !word(&s["sound"]).is_empty()).take(6).collect();

    // The loops of the place.
    let mut loops: Vec<(Spot, &'static str)> = vec![];
    for (i, p) in list(&map["props"]).iter().enumerate() {
        let Some(k) = props.get(word(&p[0])) else { continue };
        let lamp = |f: &str| list(&k["lamps"]).iter().any(|l| l["flicker"] == *f);
        let fx = |f: &[&str]| list(&k["fx"]).iter().any(|l| f.contains(&word(&l["kind"])));
        for n in stands(Stand { sound: word(&k["sound"]), fails: lamp("failing"), burns: lamp("fire") || fx(&["fire"]), smokes: fx(&["embers", "black_smoke", "big_fire"]), sparks: fx(&["sparks"]), seed: i as u32 }) { if !n.is_empty() { loops.push(([num(&p[1]), num(&p[2])], n)) } }
    }
    for l in list(&map["lamps"]) { if l["flicker"] == "failing" { loops.push(([num(&l["at"][0]), num(&l["at"][1])], "tube")) } else if l["flicker"] == "fire" { loops.push(([num(&l["at"][0]), num(&l["at"][1])], "fire")) } }
    for f in list(&map["fx"]) { let n = match word(&f["kind"]) { "fire" => "fire", "sparks" => "spark", "embers" | "black_smoke" | "big_fire" => "heap", _ => continue }; loops.push(([num(&f["at"][0]), num(&f["at"][1])], n)) }

    // The ground, one byte a metre in base64.
    let (w, h) = (num(&map["w"]) as usize, num(&map["h"]) as usize);
    let (mut cells, mut bits, mut have) = (vec![], 0u32, 0);
    for c in word(&map["ground"]["cells"]).bytes() { let v = match c { b'A'..=b'Z' => c - b'A', b'a'..=b'z' => c - b'a' + 26, b'0'..=b'9' => c - b'0' + 52, b'+' => 62, b'/' => 63, _ => break }; bits = bits << 6 | u32::from(v); have += 6; if have >= 8 { have -= 8; cells.push((bits >> have) as u8) } }
    if map_id != "lowwater" { for y in (0..h).step_by(4) { for x in (0..w).step_by(4) { if word(&map["ground"]["materials"][usize::from(cells[y * w + x])]).ends_with("water") { loops.push(([x as f32 + 0.5, y as f32 + 0.5], "water")) } } } }
    let ground = |at: Spot| { let (x, y) = ((at[0].max(0.0) as usize).min(w - 1), (at[1].max(0.0) as usize).min(h - 1)); word(&map["ground"]["materials"][cells.get(y * w + x).map_or(0, |c| usize::from(*c))]) };

    // Where one goes.
    let mut stops: Vec<(Spot, Stop)> = vec![];
    for n in list(&map["nodes"]) { stops.push(([num(&n[1]), num(&n[2])], Stop::Node(word(&n[0]).into()))) }
    for (i, s) in list(&map["spawns"]).iter().enumerate() { stops.push(([num(&s["area"][0]) + num(&s["area"][2]) / 2.0, num(&s["area"][1]) + num(&s["area"][3]) / 2.0], Stop::Foes(i))) }
    for n in list(&map["npcs"]).iter().take(12) { stops.push(([num(&n[1]), num(&n[2])], Stop::Talk)) }
    for n in list(&map["stations"]) { stops.push(([num(&n[1]), num(&n[2])], Stop::Craft(word(&n[0]).into()))) }
    for n in list(&map["notes"]) { stops.push(([num(&n[1]), num(&n[2])], Stop::Read)) }
    let trades: HashMap<String, String> = list(&read("content/nodes.json")["nodes"]).iter().map(|n| (word(&n["id"]).to_string(), word(&n["trade"]).to_string())).collect();

    let hold = list(&map["spawns"]).is_empty();
    let inside = map["sky"]["inside"].as_bool().unwrap_or(false);
    let start = [num(&map["start"][0]), num(&map["start"][1])];
    let mut p = Play { s: studio(files_for(map_id).into_iter()), map: map_id.into(), now: 0.0, here: start, log: String::new(), asked: BTreeMap::new(), dice: Dice(0x51f1_5e2d ^ (turn as u32 + 1) * 7919), later: vec![], danger: 0.0, hurt: 0.0 };
    p.s.stems();
    let mut foes: Vec<Foe> = vec![];
    let mut others: Vec<(Spot, Spot, f32)> = (0..if hold { 3 } else { 1 }).map(|_| (start, start, 0.0)).collect();
    let (mut goal, mut busy, mut act): (Option<usize>, f32, f32) = (None, 0.0, 0.0);
    let (mut seen, mut walked, mut life, mut beat, mut beams) = (vec![-900.0f32; stops.len()], 0.0f32, 1.0f32, 0.0f32, Vec::<(Spot, f32, &'static str)>::new());
    let (mut ears, mut loud): ([Ear; 6], Vec<[f32; 2]>) = Default::default();
    let mut block = [[0.0f32; 2]; PICTURE];
    let mut near_log = String::new();

    for i in 0..(seconds * 60.0) as usize {
        p.now = i as f32 * DT;
        let now = p.now;
        let hour = (20.0 + now / 60.0) % 24.0;
        let silence = (hour - 4.0 - 10.0 / 60.0) * 60.0;
        let eleven = (0.0..11.0).contains(&silence);
        let fighting = foes.iter().any(|f| f.awake);

        // Oneself.
        let mut moves = false;
        if now > busy {
            if fighting {
                let f = foes.iter_mut().filter(|f| f.awake).min_by(|a, b| away(a.at, p.here).total_cmp(&away(b.at, p.here))).unwrap();
                let far = away(f.at, p.here);
                if far > 1.9 && kit.iter().all(|k| num(&k["range"]) < 4.0) { let l = far.max(0.1); p.here = [p.here[0] + (f.at[0] - p.here[0]) / l * 4.6 * DT, p.here[1] + (f.at[1] - p.here[1]) / l * 4.6 * DT]; moves = true }
                else if now > act && !kit.is_empty() && far < 9.0 {
                    let k = &kit[if p.dice.roll() < 0.62 { 0 } else { (p.dice.roll() * kit.len() as f32) as usize % kit.len() }];
                    act = now + num(&k["windup"]) + num(&k["recover"]) + p.dice.from(0.05, 0.3);
                    p.say(word(&k["sound"]), 1.0, None);
                    let crit = p.dice.roll() < 0.12;
                    f.life -= if crit { 26.0 } else { 13.0 };
                    let (at, kind) = (f.at, &kinds[f.kind]);
                    let land = num(&k["windup"]).max(0.12);
                    let harm = word(&k["acts"][0]["harm"]);
                    if matches!(harm, "" | "blunt" | "pierce") { p.after(land, match &*kind.family { "stale" => "hit/metal", "glass" => "hit/glass", _ => "hit/flesh" }, if crit { 1.2 } else { 0.9 }, Some(at)) } else if harm == "shock" { p.after(land, "shock/hit", 0.8, Some(at)) }
                    if crit { p.after(land, "hit/crit", 1.0, Some(at)) }
                    if p.dice.roll() < 0.55 { p.after(land + 0.03, beast(&kind.id, Beast::Hurt), 0.8, Some(at)) }
                }
                if p.dice.every(9.0) { p.say("roll", 1.0, None) }
            } else {
                if goal.is_none() { goal = (0..stops.len()).filter(|&i| now - seen[i] > if matches!(stops[i].1, Stop::Foes(_)) { 90.0 } else { 240.0 }).min_by(|&a, &b| away(stops[a].0, p.here).total_cmp(&away(stops[b].0, p.here))) }
                if let Some(g) = goal {
                    let far = away(stops[g].0, p.here);
                    if far > 1.4 { p.here = [p.here[0] + (stops[g].0[0] - p.here[0]) / far * 4.6 * DT, p.here[1] + (stops[g].0[1] - p.here[1]) / far * 4.6 * DT]; moves = true }
                    else {
                        (goal, seen[g]) = (None, now);
                        let rest = p.dice.from(0.6, 3.5);
                        match &stops[g].1 {
                            Stop::Node(id) => {
                                let trade = trades.get(id).map_or("", String::as_str);
                                let name = if id.contains("glass") || id.contains("mirror") { "gather/glass" } else { match trade { "foundry" => "gather/dig", "tailoring" | "chemistry" => "gather/cut", _ => "gather/pry" } };
                                for k in 0..5 { p.after(0.95 * (k + 1) as f32, name, 0.8, None) }
                                for k in 0..2 { p.after(5.2 + 0.3 * k as f32, ["pick/metal", "pick/cloth", "pick/wood", "pick/glass"][(p.dice.0 >> 7) as usize % 4], 0.8, None) }
                                busy = now + 5.6 + rest;
                            }
                            Stop::Craft(id) => { let name = format!("craft/{id}"); p.say("ui/drawer_open", 1.0, None); for k in 0..5 { p.after(2.0 + 0.95 * k as f32, &name, 0.8, None) } p.after(7.0, "work_done", 0.8, None); p.after(9.0, "ui/drawer_close", 1.0, None); busy = now + 9.0 + rest }
                            Stop::Talk => { p.say("ui/drawer_open", 1.0, None); for k in 1..4 { p.after(2.2 * k as f32, "ui/click", 1.0, None) } if p.dice.roll() < 0.4 { p.after(6.8, "ui/quest", 0.9, None) }
                                if p.dice.roll() < 0.4 { for k in 0..3 { p.after(7.5 + 0.7 * k as f32, "cell/many", 1.0, None) } } busy = now + 8.0 + rest }
                            Stop::Read => { p.say("ui/page", 1.0, None); busy = now + 5.0 + rest }
                            Stop::Foes(_) => busy = now + rest,
                        }
                        if p.dice.roll() < 0.12 { let t = busy - now; p.after(t, "ui/drawer_open", 1.0, None); for k in 0..4 { p.after(t + 0.8 + 0.6 * k as f32, if k % 2 == 0 { "ui/hover" } else { "drop/thing" }, 1.0, None) } p.after(t + 3.6, "ui/drawer_close", 1.0, None); busy += 4.0 }
                    }
                }
            }
        }
        if moves { walked += 4.6 * DT; if walked > 1.2 { walked = 0.0; let name = step(ground(p.here)); p.at(name, 0.8, None, 0.08) } }

        // Foes come into being where one comes near.
        for (g, (at, what)) in stops.iter().enumerate() {
            let Stop::Foes(s) = what else { continue };
            let s = &map["spawns"][*s];
            if away(*at, p.here) > 30.0 || foes.len() > 7 || (seen[g] < -1.0 && seen[g] > -800.0) || seen[g] >= 0.0 && now - seen[g] < 90.0 { continue }
            seen[g] = -500.0;
            let Some(kind) = kinds.iter().position(|k| s["monster"] == *k.id) else { continue };
            for _ in 0..(num(&s["count"]) as usize).clamp(1, 4) { let a = [num(&s["area"][0]) + num(&s["area"][2]) * p.dice.roll(), num(&s["area"][1]) + num(&s["area"][3]) * p.dice.roll()]; foes.push(Foe { kind, at: a, to: a, does: Does::Calm, life: (kinds[kind].life * 1.6).clamp(60.0, 900.0), walked: 0.0, told: -99.0, swung: -99.0, awake: false, fast: 0.0 }) }
        }
        let awake = foes.iter().filter(|f| f.awake).count();
        let mut near = 0.0;
        for i in 0..foes.len() {
            let k = &kinds[foes[i].kind];
            let far = away(foes[i].at, p.here);
            if !foes[i].awake && far < k.sight.min(9.0) && awake < 4 { foes[i].awake = true; foes[i].does = Does::Comes }
            let f = &mut foes[i];
            f.fast = 0.0;
            let mut to = None;
            match f.does {
                Does::Calm => { if away(f.at, f.to) > 0.3 { to = Some((f.to, k.speed[0])) } else if p.dice.every(5.0) { f.to = [f.at[0] + p.dice.from(-3.0, 3.0), f.at[1] + p.dice.from(-3.0, 3.0)] } }
                Does::Comes => {
                    let fit: Vec<usize> = (0..k.skills.len()).filter(|&s| (k.skills[s].near..=k.skills[s].far).contains(&far)).collect();
                    if !fit.is_empty() && p.dice.every(0.5) {
                        let mut left = p.dice.roll() * fit.iter().map(|&s| k.skills[s].weight).sum::<f32>();
                        let s = *fit.iter().find(|&&s| { left -= k.skills[s].weight; left <= 0.0 }).unwrap_or(&fit[0]);
                        f.does = Does::Raises(s, now + k.skills[s].windup);
                        if k.skills[s].windup >= 0.3 { let at = f.at; p.say(warns(&k.id, &k.skills[s].id), 0.8, Some(at)) }
                    } else if far > 1.3 { to = Some((p.here, k.speed[1].min(5.0))) }
                }
                Does::Raises(s, until) => if now > until {
                    let (s, at) = (&k.skills[s], f.at);
                    (f.does, f.swung) = (Does::Rests(now + s.recover + p.dice.from(0.5, 1.4)), now);
                    p.say(if s.sound.is_empty() { beast(&k.id, Beast::Strike) } else { &s.sound }, 1.0, Some(at));
                    if s.beam > 0.0 { beams.push((at, now + s.beam, "beam")) }
                    if p.dice.roll() < 0.4 && far < s.far + 1.0 {
                        if matches!(&*s.harm, "" | "blunt" | "pierce") { p.after(0.08, "hit/flesh", 0.9, None) } else if s.harm == "shock" { p.after(0.08, "shock/hit", 0.8, None) }
                        if p.dice.roll() < 0.55 { p.after(0.11, "player/hurt", 0.9, None) }
                        (p.hurt, life) = ((p.hurt + 0.35).min(1.0), (life - 0.07).max(0.12));
                    }
                },
                Does::Rests(until) => if now > until { f.does = Does::Comes },
            }
            if let Some((t, v)) = to { let l = away(t, f.at).max(0.01); f.at = [f.at[0] + (t[0] - f.at[0]) / l * v * DT, f.at[1] + (t[1] - f.at[1]) / l * v * DT]; f.fast = v; f.walked += v * DT }
            let (at, told, fast) = (f.at, f.told, f.fast);
            if f.fast > 0.5 || now - f.swung < 4.0 { near += (1.0 - far / 13.0).max(0.0) * if k.boss { 1.6 } else { 0.8 } }
            if f.walked > 0.35 + k.radius * 0.9 { f.walked = 0.0; if far < 17.0 { let name = tread(&k.id, ground(at)); p.at(name, 0.65, Some(at), 0.08) } }
            if far < 14.0 && fast < 1.0 && p.dice.roll() < DT * 0.07 { p.say(beast(&k.id, Beast::Idle), 0.8, Some(at)) }
            if far < 9.0 && fast > 1.0 && now - told > 14.0 { foes[i].told = now; p.say(beast(&k.id, Beast::Notice), 0.8, Some(at)) }
            let hum = hum(&k.id);
            if far < 30.0 && !hum.is_empty() { p.s.around(hum, far, pan(at, p.here)) }
        }
        for f in foes.extract_if(.., |f| f.life <= 0.0) {
            p.after(0.15, beast(&kinds[f.kind].id, Beast::Die), 1.0, Some(f.at));
            p.after(0.5, "body/fall", 0.7, Some(f.at));
            p.after(1.4, "cell/one", 0.8, None);
            p.after(1.8, "pick/cloth", 0.8, None);
            busy = now + 2.0;
        }
        foes.retain(|f| f.awake || away(f.at, p.here) < 45.0);

        // Others.
        for o in &mut others {
            let far = away(o.0, o.1);
            if far < 0.5 { if p.dice.every(4.0) || away(o.0, p.here) > 24.0 { o.1 = [p.here[0] + p.dice.from(-14.0, 14.0), p.here[1] + p.dice.from(-14.0, 14.0)] } continue }
            o.0 = [o.0[0] + (o.1[0] - o.0[0]) / far * 4.6 * DT, o.0[1] + (o.1[1] - o.0[1]) / far * 4.6 * DT];
            o.2 += 4.6 * DT;
            let (at, stepped) = (o.0, o.2 > 1.2);
            if stepped { o.2 = 0.0; if away(at, p.here) < 17.0 { p.at(step(ground(at)), 0.65, Some(at), 0.08) } }
        }
        let [rats, crows] = match map_id { "halfway" | "relay" => [2, 2], "tether" | "lowwater" => [3, 3], "verge" => [0, 5], "cinder" => [2, 3], "white" => [0, 2], _ => [0, 0] }.map(|n| n as f32);
        let round = |p: &mut Play, a: f32, b: f32| { let (d, w) = (p.dice.from(a, b), p.dice.from(0.0, std::f32::consts::TAU)); Some([p.here[0] + d * w.cos(), p.here[1] + d * w.sin()]) };
        if rats > 0.0 && p.dice.every(110.0 / rats) { let at = round(&mut p, 3.0, 9.0); p.say("rat/scurry", 0.6, at); if p.dice.roll() < 0.25 { p.say("rat/squeak", 0.6, at) } }
        if crows > 0.0 && p.dice.every(140.0 / crows) { let at = round(&mut p, 3.0, 10.0); p.say("crow/wings", 0.8, at); if p.dice.roll() < 0.45 { p.say("crow/call", 0.7, at) } }
        if crows > 0.0 && p.dice.every(150.0 / crows) { let at = round(&mut p, 6.0, 30.0); p.say("crow/call", 0.8, at) }
        if crows > 0.0 && p.dice.every(120.0 / crows) { let at = round(&mut p, 4.0, 10.0); p.say("crow/peck", 0.5, at) }

        // One's body and what the server tells.
        life = (life + DT * if fighting { 0.004 } else { 0.05 }).min(1.0);
        let low = (1.0 - life / 0.3).clamp(0.0, 1.0);
        if low > 0.0 && now - beat > 1.05 - low * 0.35 { beat = now; p.say("player/heartbeat", 0.4 + low * 0.6, None) }
        if (now - 171.0).abs() < DT / 2.0 { p.say("player/level", 1.0, None) }
        if now > 60.0 && ((now - 60.0) % 190.0) < DT { p.say(if now < 200.0 { "ui/quest" } else { "ui/quest_done" }, 0.9, None) }
        if p.dice.every(150.0) { p.say("ui/message", 1.0, None) }
        for (_, name, loud, at) in p.later.extract_if(.., |l| l.0 <= now).collect::<Vec<_>>() { p.say(&name, loud, at) }

        p.hurt = (p.hurt - DT * 1.6).max(0.0);
        let to = (near + p.hurt * 0.4).min(1.0);
        p.danger += (to - p.danger) * (1.0 - (-DT * if to > p.danger { 2.0 } else { 0.25 }).exp());
        let map = p.map.clone();
        p.s.scene(Mood { map: &map, danger: if hold { p.danger * 0.3 } else { p.danger }, hour, inside, eleven });
        for (at, n) in &loops { let far = away(*at, p.here); if far < 40.0 { p.s.around(n, far, pan(*at, p.here)) } }
        beams.retain(|b| b.1 > now);
        for (i, b) in beams.iter().enumerate() { p.s.bed(9000 + i as u64, b.2, (1.0 - away(b.0, p.here) / 18.0).max(0.0), pan(b.0, p.here)) }
        if i % 60 == 0 {
            let mut best: BTreeMap<&str, f32> = BTreeMap::new();
            for (at, n) in &loops { let far = away(*at, p.here); if find(&format!("loop/{n}")).is_some_and(|e| far < LIST[e].reach) { let b = best.entry(n).or_insert(99.0); *b = b.min(far) } }
            writeln!(near_log, "{now:.0}\t{:.2}\t{}\t{:.0}\t{:.0}\t{}", p.danger, foes.iter().filter(|f| f.awake).count(), p.here[0], p.here[1], best.iter().map(|(n, d)| format!("{n}:{d:.0}")).collect::<Vec<_>>().join(" ")).unwrap();
        }
        p.s.tick();
        p.s.render(&mut block);
        if i % 60 == 0 { loud.push([0.0; 2]) }
        let l = loud.last_mut().unwrap();
        for v in block.iter().flatten() { *l = [l[0] + v * v / (RATE * 2) as f32, l[1].max(v.abs())] }
        let six = p.s.stems();
        for (k, e) in ears.iter_mut().enumerate() { e.hear(six.iter().map(|s| s[k])) }
    }

    // Each sound that was asked for, alone and as far away.
    let mut alone = vec![[0f32; 8]; p.asked.len()];
    let mut s = studio(p.asked.keys().flat_map(|k| files_of(&k.0)));
    s.volumes(Volumes { music: 0.0, ambience: 0.0, ..Volumes::default() });
    s.stems();
    for ((name, loud, far), i) in &p.asked {
        s.play(name, *loud as f32 / 20.0, 0.0, *far as f32 * 2.0, 0.0);
        let mut own = Ear::default();
        for _ in 0..90 { s.tick(); s.render(&mut block); own.hear(s.stems().into_iter().map(|v| [v[0][0] + v[1][0], v[0][1] + v[1][1]])) }
        for h in &own.heard { for (a, b) in alone[*i].iter_mut().zip(h) { *a = a.max(*b) } }
        for _ in 0..75 { s.tick(); s.render(&mut block); s.stems(); } // long enough for what is marked as seldom
    }
    // Half decibels above -120, one byte each.
    let half = |v: f32| ((10.0 * v.max(1e-12).log10() + 120.0) * 2.0).round().clamp(0.0, 255.0) as u8;
    let frames = ears.iter().map(|e| e.heard.len()).min().unwrap_or(0);
    let tell = |end: &str, bytes: &[u8]| {
        if out != Path::new("-") { return std::fs::write(out.join(format!("{map_id}.{end}")), bytes).unwrap() }
        let mut hex = String::with_capacity(bytes.len() * 2);
        for b in bytes { write!(hex, "{b:02x}").unwrap() }
        println!("play {map_id}.{end} {hex}");
    };
    tell("bands", &(0..frames).flat_map(|f| ears.iter().flat_map(move |e| e.heard[f].map(half))).collect::<Vec<_>>());
    tell("alone", &alone.into_iter().flatten().map(half).collect::<Vec<_>>());
    tell("loud", loud.iter().map(|l| format!("{:.2} {:.2}\n", 10.0 * l[0].max(1e-12).log10(), 20.0 * l[1].max(1e-6).log10())).collect::<String>().as_bytes());
    tell("tsv", p.log.as_bytes());
    tell("near.tsv", near_log.as_bytes());
    println!("{map_id}: {class}, {} events, {} loops stand there", p.log.lines().count(), loops.len());
}

#[test]
#[ignore = "takes minutes and writes files"]
fn ten_minutes_of_every_map() {
    let Some(out) = std::env::var_os("ERMO_PLAY").map(PathBuf::from) else { return };
    if out != Path::new("-") { std::fs::create_dir_all(&out).unwrap() }
    let (only, seconds) = (std::env::var("ERMO_MAPS").unwrap_or_default(), std::env::var("ERMO_SECONDS").ok().and_then(|s| s.parse().ok()).unwrap_or(600.0));
    for (turn, map) in MAPS.iter().enumerate() { if only.is_empty() || only.split(',').any(|o| o == *map) { play(map, turn, seconds, &out) } }
}

//! What one hears for everything that happens. `ERMO_HEARD=1 cargo test -p ermo-sound --test heard` writes it to `audio/heard.md`.

use ermo_sound::list::{Beast, LIST, beast, files_for, find, hum};
use ermo_sound::scene::place;
use ermo_sound::{MAPS, feels, files_of, known, warns};
use serde_json::Value;
use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::fmt::Write;
use std::path::{Path, PathBuf};

/// What the client plays by itself, and when.
const EVENTS: [(&str, &str); 43] = [
    ("a foot of one's own, by the ground", "step/asphalt"), ("a Hand's foot", "hand/step"), ("one is hit", "player/hurt"), ("somebody else is hit", "human/hurt"), ("a Hand is hit", "hand/hurt"),
    ("a blow stopped by a shield", "shield/block"), ("a heavy blow", "hit/crit"), ("life runs out", "player/heartbeat"), ("one falls", "player/down"), ("one gets up again", "player/rise"),
    ("somebody dies", "human/die"), ("a Hand goes down", "hand/down"), ("a level", "player/level"), ("a level of a trade", "trade_level"), ("a quest begins", "ui/quest"), ("a quest is done", "ui/quest_done"),
    ("a page is read", "ui/page"), ("a warm cell is taken", "cell/one"), ("many cells, buying and selling", "cell/many"), ("a Hand takes a cell", "cell_in"), ("things are mended", "gear_mended"),
    ("a Hand runs low", "hand_low"), ("a Hand wakes", "hand_rises"), ("a limit stops a sale", "sale_stopped"), ("something is made", "work_done"),
    ("the interface refuses", "ui/deny"), ("a click", "ui/click"), ("the pointer comes over something", "ui/hover"), ("a list or a page turns", "ui/switch"), ("a window opens", "ui/drawer_open"), ("a window closes", "ui/drawer_close"),
    ("a message", "ui/message"), ("a skill is learned", "ui/skill"), ("a paper is stamped", "ui/stamp"), ("a pile is divided", "ui/print"), ("a thing is put down", "drop/thing"), ("something is put on", "ui/equip_cloth"),
    ("04:10 begins", "world/eleven_on"), ("04:10 is over", "world/eleven_off"), ("a rat runs", "rat/scurry"), ("a rat squeaks", "rat/squeak"), ("a crow calls", "crow/call"), ("a crow flies up", "crow/wings"),
];
/// Things one picks up, uses and works at; the client sorts them (`client/src/ears.rs`).
const THINGS: [(&str, &str); 17] = [
    ("one passes from one map into another", "world/gate"), ("one eats", "use/eat"), ("one drinks", "use/drink"), ("a bandage or a salve", "wound_bound"), ("a dose from the clinic", "injector/heal"),
    ("metal is picked up", "pick/metal"), ("cloth, food or a plant is picked up", "pick/cloth"), ("glass is picked up", "pick/glass"), ("paper is picked up", "pick/paper"), ("wood is picked up", "pick/wood"), ("a liquid is picked up", "pick/liquid"),
    ("work at a wreck, a lamp, a sign, a rack", "gather/pry"), ("work at slag, a seam, a burnt car", "gather/dig"), ("work at reeds, luggage, plants, plastic", "gather/cut"), ("work at glass", "gather/glass"), ("work in water", "gather/water"),
    ("a crow pecks", "crow/peck"),
];
const FEELS: [&str; 13] = ["burn", "bleed", "poison", "chill", "slow", "root", "stun", "shocked", "weak", "exposed", "silence", "marked", "dark"];
const VOICES: [(Beast, &str); 7] = [(Beast::Idle, "calm"), (Beast::Notice, "notices"), (Beast::Step, "steps"), (Beast::Windup, "warns"), (Beast::Strike, "strikes"), (Beast::Hurt, "is hurt"), (Beast::Die, "dies")];

fn home() -> PathBuf { Path::new(env!("CARGO_MANIFEST_DIR")).join("..") }
fn folder(path: &str, key: &str) -> Vec<Value> { let mut all: Vec<_> = std::fs::read_dir(home().join(path)).unwrap().flatten().map(|f| f.path()).filter(|f| f.extension().is_some_and(|e| e == "json")).collect(); all.sort(); all.iter().flat_map(|f| { let v: Value = serde_json::from_str(&std::fs::read_to_string(f).unwrap()).unwrap(); v[key].as_array().cloned().unwrap_or_default() }).collect() }
fn word(v: &Value) -> &str { v.as_str().unwrap_or("") }

/// The parts of every cue, the one that counts first: a loud one, and a voice before a hint.
fn cues() -> HashMap<String, Vec<String>> {
    std::fs::read_to_string(home().join("audio/cues.txt")).unwrap().lines().filter(|l| !l.starts_with('#')).filter_map(|l| l.split_once('=')).map(|(n, parts)| {
        let mut all: Vec<(f32, String)> = parts.split_whitespace().map(|p| {
            let name = &p[..p.find(['@', '*', '~', ':']).unwrap_or(p.len())];
            let loud: f32 = p.split_once('*').map_or(1.0, |(_, r)| r[..r.find(['@', '~', ':']).unwrap_or(r.len())].parse().unwrap());
            (20.0 * loud.log10() + LIST[find(name).unwrap()].level, name.to_string())
        }).collect();
        all.sort_by(|a, b| b.0.total_cmp(&a.0));
        (n.trim().to_string(), all.into_iter().map(|a| a.1).collect())
    }).collect()
}
fn main_part(cues: &HashMap<String, Vec<String>>, name: &str) -> String { cues.get(name).map_or(name.to_string(), |p| p[0].clone()) }

#[test]
fn a_warning_is_nothing_else_of_the_same_creature() {
    let (cues, skills) = (cues(), folder("content/monsters", "skills"));
    let by: HashMap<&str, &Value> = skills.iter().map(|s| (word(&s["id"]), s)).collect();
    let mut wrong = vec![];
    for m in folder("content/monsters", "monsters") {
        let kind = word(&m["id"]);
        if beast(kind, Beast::Die).is_empty() { continue }
        let own: Vec<&Value> = m["skills"].as_array().into_iter().flatten().filter_map(|k| by.get(word(&k["skill"])).copied()).collect();
        let mut other: BTreeMap<String, String> = VOICES.iter().filter(|v| v.0 != Beast::Windup).map(|v| (main_part(&cues, beast(kind, v.0)), v.1.to_string())).collect();
        for s in &own { let name = word(&s["sound"]); if !name.is_empty() { other.insert(main_part(&cues, name), format!("does {}", word(&s["id"]))); } }
        for s in &own {
            if s["windup"].as_f64().unwrap_or(0.0) < 0.3 { continue }
            let (id, warning) = (word(&s["id"]), warns(kind, word(&s["id"])));
            if !warning.starts_with("warn/") { wrong.push(format!("{kind}: {id} has no warning of its own")); continue }
            if let Some(o) = other.get(&main_part(&cues, warning)) { wrong.push(format!("{kind}: {id} warns with {}, which is also heard when it {o}", main_part(&cues, warning))) }
        }
    }
    assert!(wrong.is_empty(), "{}", wrong.join("\n"));
}

#[test]
fn signs_are_not_shared() {
    let (cues, texts) = (cues(), std::fs::read_to_string(home().join("audio/cues.txt")).unwrap());
    let mut by: BTreeMap<String, &str> = BTreeMap::new();
    for (event, sound) in EVENTS { assert!(known(sound), "{event}: {sound}"); let part = main_part(&cues, sound); if let Some(o) = by.insert(part.clone(), event) { panic!("{part} is heard for {o} and for {event}") } }
    for (event, sound) in THINGS { assert!(known(sound), "{event}: {sound}"); let part = main_part(&cues, sound); if let Some(o) = by.insert(part.clone(), event) { panic!("{part} is heard for {o} and for {event}") } }
    for e in FEELS { let part = main_part(&cues, feels(e)); assert!(!by.contains_key(&part), "{e} sounds like: {}", by[&part]) }
    // What the skills of the player and of creatures play is none of the signs that tell of oneself.
    for s in folder("content/skills", "skills").iter().chain(&folder("content/monsters", "skills")) {
        let sound = word(&s["sound"]);
        if sound.is_empty() { continue }
        let part = main_part(&cues, sound);
        // A drawer half as fast is no drawer of the interface any more.
        if texts.lines().any(|l| l.split_once('=').is_some_and(|(n, p)| n.trim() == sound && p.split_whitespace().any(|p| p.starts_with(&part) && p.split_once('~').is_some_and(|(_, v)| v[..v.find(['@', '*', ':']).unwrap_or(v.len())].parse::<f32>().unwrap() <= 0.7)))) { continue }
        if ["player/", "ui/", "hand/"].iter().any(|f| part.starts_with(f)) && by.contains_key(&part) { panic!("{} sounds like: {}", word(&s["id"]), by[&part]) }
    }
}

/// The list would be wrong if it named a sound that no code asks for.
#[test]
fn somebody_plays_what_the_list_names() {
    let code: String = ["client/src", "world/src", "sound/src"].iter().flat_map(|d| std::fs::read_dir(home().join(d)).unwrap().flatten()).filter_map(|f| std::fs::read_to_string(f.path()).ok()).collect();
    let words = std::fs::read_to_string(home().join("ui/src/state.rs")).unwrap();
    let silent: Vec<_> = EVENTS.iter().chain(&THINGS).filter(|(_, n)| !code.contains(&format!("\"{n}\"")) && !n.strip_prefix("ui/").is_some_and(|w| words.contains(&format!("\"{w}\"")))).collect();
    assert!(silent.is_empty(), "nobody plays {silent:?}");
}

#[test]
fn every_effect_on_oneself_is_known() { for e in FEELS { assert!(known(feels(e)), "{e}") } }

#[test]
fn it_is_written_down() {
    if std::env::var_os("ERMO_HEARD").is_none() { return }
    let cues = cues();
    let say = |name: &str| if name.is_empty() { "–".to_string() } else { cues.get(name).map_or(format!("`{name}`"), |p| { let mut seen = BTreeSet::new(); format!("`{name}` ({})", p.iter().filter(|x| seen.insert(x.as_str())).cloned().collect::<Vec<_>>().join(", ")) }) };
    let mut out = String::from("# What one hears\n\nWritten by `ERMO_HEARD=1 cargo test -p ermo-sound --test heard`. The names are lines of `audio/names.txt`; those with parts in brackets are cues of `audio/cues.txt`.\n\n## Events\n\n| When | Sound |\n| --- | --- |\n");
    for (event, sound) in EVENTS { writeln!(out, "| {event} | {} |", say(sound)).unwrap() }
    for (event, sound) in THINGS { writeln!(out, "| {event} | {} |", say(sound)).unwrap() }
    for e in FEELS { writeln!(out, "| {e} begins on oneself | {} |", say(feels(e))).unwrap() }
    for s in folder("content", "stations") { writeln!(out, "| work at the {} | {} |", word(&s["name"]).to_lowercase(), say(&format!("craft/{}", word(&s["id"])))).unwrap() }
    out.push_str("\n## Skills\n\n| Class | Skill | Sound |\n| --- | --- | --- |\n");
    for s in folder("content/skills", "skills") { writeln!(out, "| {} | {} | {} |", word(&s["class"]), word(&s["name"]), say(word(&s["sound"]))).unwrap() }
    let skills = folder("content/monsters", "skills");
    let by: HashMap<&str, &Value> = skills.iter().map(|s| (word(&s["id"]), s)).collect();
    out.push_str("\n## Creatures\n");
    for m in folder("content/monsters", "monsters") {
        let kind = word(&m["id"]);
        if beast(kind, Beast::Die).is_empty() { continue }
        let hum = hum(kind);
        writeln!(out, "\n### {}\n\n{}{}\n\n| Skill | Warning | Seconds | Blow |\n| --- | --- | --- | --- |", word(&m["name"]), VOICES.iter().filter(|v| v.0 != Beast::Windup && v.0 != Beast::Strike).map(|v| format!("{}: {}", v.1, say(beast(kind, v.0)))).collect::<Vec<_>>().join("; "), if hum.is_empty() { String::new() } else { format!("; always: `loop/{hum}`") }).unwrap();
        for s in m["skills"].as_array().into_iter().flatten().filter_map(|k| by.get(word(&k["skill"]))) {
            let up = s["windup"].as_f64().unwrap_or(0.0);
            let blow = word(&s["sound"]);
            writeln!(out, "| {} | {} | {up} | {} |", word(&s["id"]), if up < 0.3 { "–".into() } else { say(warns(kind, word(&s["id"]))) }, say(if blow.is_empty() { beast(kind, Beast::Strike) } else { blow })).unwrap();
        }
    }
    std::fs::write(home().join("audio/heard.md"), out).unwrap();
}

/// A file is fetched only for the maps that its line names, so a sound that is used elsewhere would stay silent there.
#[test]
fn every_map_loads_what_it_lets_hear() {
    let skills = folder("content/monsters", "skills");
    let by: HashMap<&str, &Value> = skills.iter().map(|s| (word(&s["id"]), s)).collect();
    let monsters: HashMap<String, Value> = folder("content/monsters", "monsters").into_iter().map(|m| (word(&m["id"]).to_string(), m)).collect();
    let props: HashMap<String, Value> = folder("content/props", "props").into_iter().map(|m| (word(&m["id"]).to_string(), m)).collect();
    let mut wrong: BTreeMap<String, BTreeSet<String>> = BTreeMap::new();
    for map in MAPS {
        let have: BTreeSet<String> = files_for(map).into_iter().collect();
        let mut asks = |name: &str, who: &str| {
            let files = if known(name) { files_of(name) } else { files_of(&format!("loop/{name}")) };
            for f in files { if !have.contains(&f) { let e = LIST[ermo_sound::list::file(&f).unwrap().0].name; wrong.entry(format!("{e} in {map}")).or_default().insert(who.to_string()); } }
        };
        let m: Value = serde_json::from_str(&std::fs::read_to_string(home().join(format!("maps/out/{map}.json"))).unwrap()).unwrap();
        for s in place(map).spots { asks(s.name, "the place") }
        for s in m["stations"].as_array().into_iter().flatten() { asks(&format!("craft/{}", word(&s[0])), "a station") }
        let kinds: BTreeSet<&str> = m["props"].as_array().unwrap().iter().map(|p| word(&p[0])).collect();
        for k in kinds { if let Some(p) = props.get(k) && !word(&p["sound"]).is_empty() { asks(word(&p["sound"]), k) } }
        let mut here: Vec<&str> = m["spawns"].as_array().into_iter().flatten().map(|s| word(&s["monster"])).collect();
        let mut done = BTreeSet::new();
        while let Some(kind) = here.pop() {
            let Some(k) = monsters.get(kind) else { continue };
            if !done.insert(kind) { continue }
            for v in VOICES { asks(beast(kind, v.0), kind) }
            asks(hum(kind), kind);
            let all = k["skills"].as_array().into_iter().flatten().chain(k["phases"].as_array().into_iter().flatten().flat_map(|p| p["skills"].as_array().into_iter().flatten()));
            for s in all.filter_map(|s| by.get(word(&s["skill"]))) {
                asks(warns(kind, word(&s["id"])), word(&s["id"]));
                asks(word(&s["sound"]), word(&s["id"]));
                // Whoever is called needs its voice too.
                for a in s["acts"].as_array().into_iter().flatten() { if let Some(m) = a["monster"].as_str() { here.push(m) } }
            }
        }
        for s in folder("content/skills", "skills") { asks(word(&s["sound"]), word(&s["id"])) }
        for (event, sound) in EVENTS.into_iter().chain(THINGS) { asks(sound, event) }
        for e in FEELS { asks(feels(e), e) }
    }
    assert!(wrong.is_empty(), "{}", wrong.iter().map(|(w, who)| format!("{w}: {}", who.iter().cloned().collect::<Vec<_>>().join(", "))).collect::<Vec<_>>().join("\n"));
}

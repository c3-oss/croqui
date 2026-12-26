//! Plays small scenes into memory with the real files of `audio/`.
//! `ERMO_WAV=<folder> cargo test -p ermo-sound --test scenes -- --ignored` also writes them down as WAV.

use ermo_sound::list::{Beast, LIST, beast, files_for, find, hum, step};
use ermo_sound::{Mood, Sound, Volumes, cues, files_of, known};
use std::collections::BTreeSet;
use std::path::{Path, PathBuf};

const RATE: usize = 48000;
const PICTURE: usize = RATE / 60;
type Heard = Vec<[f32; 2]>;

fn home() -> PathBuf { Path::new(env!("CARGO_MANIFEST_DIR")).join("..") }
fn bytes(name: &str) -> Option<Vec<u8>> { std::fs::read(home().join(format!("audio/{name}.ogg"))).ok() }

/// A place with everything it needs, opened.
fn at(map: &str) -> Sound {
    let mut s = Sound::studio(RATE as f32);
    for name in files_for(map) { if let Some(b) = bytes(&name) { s.load(&name, b) } }
    while s.waits() > 0 { s.tick() }
    s
}
/// Runs a scene for some seconds. `each` is called before every picture with the seconds so far.
fn run(s: &mut Sound, seconds: f32, mut each: impl FnMut(&mut Sound, f32)) -> Heard {
    let mut all = Vec::new();
    let mut block = [[0.0f32; 2]; PICTURE];
    for i in 0..(seconds * 60.0) as usize { each(s, i as f32 / 60.0); s.tick(); s.render(&mut block); all.extend_from_slice(&block) }
    all
}
fn mood(map: &str) -> Mood<'_> { Mood { map, hour: 14.0, ..Mood::default() } }
/// Whether a moment falls in this picture.
fn now(t: f32, at: f32) -> bool { (t - at).abs() < 0.5 / 60.0 }
fn every(t: f32, gap: f32, from: f32) -> bool { let turn = |t: f32| ((t - from) / gap + 1e-3).floor(); t >= from - 1e-4 && turn(t) > turn(t - 1.0 / 60.0) }

fn db(x: &[[f32; 2]]) -> f32 { 10.0 * (x.iter().map(|s| (s[0] * s[0] + s[1] * s[1]) / 2.0).sum::<f32>() / x.len() as f32).max(1e-12).log10() }
fn top(x: &[[f32; 2]]) -> f32 { x.iter().flatten().fold(0.0, |a, b| a.max(b.abs())) }
/// The share above a few kilohertz, as the level of its slope against the level of the sound.
fn bright(x: &[[f32; 2]]) -> f32 { db(&x.windows(2).map(|w| [w[1][0] - w[0][0], w[1][1] - w[0][1]]).collect::<Heard>()) - db(x) }

#[test]
fn every_file_of_the_catalogue_is_there() {
    let missing: Vec<String> = LIST.iter().flat_map(|e| e.files()).filter(|f| bytes(f).is_none_or(|b| b.len() < 200 || !b.starts_with(b"OggS"))).collect();
    assert!(missing.is_empty(), "missing: {missing:?}");
    let heavy: Vec<String> = LIST.iter().flat_map(|e| e.files()).filter(|f| bytes(f).is_some_and(|b| b.len() > 2_000_000)).collect();
    assert!(heavy.is_empty(), "over 2 MB: {heavy:?}");
}

#[test]
fn steps_and_skills_open_before_loops() {
    let mut s = Sound::studio(RATE as f32);
    s.first("rifle_shot");
    for name in files_for("halfway").iter().rev() { if let Some(b) = bytes(name) { s.load(name, b) } }
    let (all, began) = (s.waits(), std::time::Instant::now());
    let (mut steps, mut pictures) = (0, 0);
    while s.waits() > 0 {
        s.scene(mood("halfway"));
        for (i, near) in ["fire", "generator", "strip_light", "radio"].iter().enumerate() { s.around(near, 2.0 + i as f32, 0.0) }
        s.tick();
        pictures += 1;
        if steps == 0 && s.has("step/asphalt") { steps = pictures; assert!(s.has("gun/rifle") && !s.has("loop/fire") && !s.has("loop/generator")) }
    }
    println!("{all} files: steps after {steps} pictures, all after {pictures} and {:.2} s", began.elapsed().as_secs_f32());
    assert!(steps > 0 && s.has("loop/fire"));
}

#[test]
fn a_cue_is_ready_when_all_its_parts_are() {
    let mut s = Sound::studio(RATE as f32);
    let open = |s: &mut Sound, name: &str| { s.load(name, bytes(name).unwrap()); while s.waits() > 0 { s.tick() } };
    assert!(!s.ready("bite") && !s.ready("step/dirt") && !s.ready("never heard of"));
    open(&mut s, "dog/growl_2");
    assert!(s.ready("dog/growl") && s.ready("dog/growl_2") && !s.ready("dog/growl_1") && !s.ready("bite"));
    open(&mut s, "lamprey/bite_1");
    assert!(!s.ready("bite"));
    open(&mut s, "dog/bark_1");
    assert!(s.ready("bite"));
    assert_eq!(files_of("bite").iter().filter(|f| f.starts_with("dog/bark_") || f.starts_with("lamprey/bite_")).count(), files_of("bite").len());
    assert_eq!(files_of("loop/fire"), ["loop/fire"]);
    for name in cues() { let mut s = Sound::studio(RATE as f32); for f in files_of(name) { s.load(&f, bytes(&f).unwrap()) } while s.waits() > 0 { s.tick() } assert!(s.ready(name), "{name}") }
}

/// Every value of a `"sound": "..."` in a folder of JSON files.
fn asked(folder: &Path, into: &mut BTreeSet<String>) {
    for f in std::fs::read_dir(folder).into_iter().flatten().flatten().map(|f| f.path()) {
        if f.is_dir() { asked(&f, into); continue }
        if f.extension().is_none_or(|e| e != "json") { continue }
        let text = std::fs::read_to_string(&f).unwrap_or_default();
        for rest in text.split("\"sound\"").skip(1) {
            if let Some(v) = rest.trim_start().strip_prefix(':').and_then(|r| r.trim_start().strip_prefix('"')).and_then(|r| r.split('"').next()) && !v.is_empty() { into.insert(v.to_string()); }
        }
    }
}
#[test]
fn the_content_asks_for_nothing_unknown() {
    let mut names = BTreeSet::new();
    asked(&home().join("content"), &mut names);
    let unknown: Vec<&String> = names.iter().filter(|n| !known(n) && find(&format!("loop/{n}")).is_none()).collect();
    assert!(unknown.is_empty(), "without a cue or a loop: {unknown:?}");
}

#[test]
fn a_fight_never_clips_and_stays_above_the_place() {
    let mut s = at("cinder");
    let alone = run(&mut s, 8.0, |s, _| s.scene(mood("cinder")));
    let fight = run(&mut s, 8.0, |s, t| {
        s.scene(Mood { danger: 1.0, ..mood("cinder") });
        for (i, name) in ["rifle_shot", "flashover", "hammer_drop", "swing_heavy", "collapse", "flame_long"].iter().enumerate() { if every(t, 0.9, 0.15 * i as f32) { s.play(name, 1.0, i as f32 / 3.0 - 0.8, 2.0 + i as f32, 0.05) } }
        s.around("tracks", 6.0, 0.4);
    });
    assert!(top(&fight) <= 0.8401 && top(&alone) <= 0.8401);
    assert!(db(&alone) > -48.0, "the place is {} dB", db(&alone));
    assert!(db(&fight) > db(&alone) + 9.0, "a fight is {} dB over {}", db(&fight), db(&alone));
}

#[test]
fn far_is_quiet_and_dull() {
    let mut s = at("white");
    s.volumes(Volumes { music: 0.0, ambience: 0.0, ..Volumes::default() });
    let mut shot = |metres: f32| run(&mut s, 2.5, |s, t| { s.scene(mood("white")); if now(t, 0.1) { s.play("gun/rifle_1", 1.0, 0.0, metres, 0.0) } });
    let (near, far, out) = (shot(1.0), shot(40.0), shot(61.0));
    assert!(db(&near) > db(&far) + 12.0, "{} and {}", db(&near), db(&far));
    assert!(bright(&near) > bright(&far) + 4.0, "{} and {}", bright(&near), bright(&far));
    assert!(db(&out) < db(&far) - 10.0);
}

#[test]
fn a_growl_warns_before_the_bite() {
    let mut s = at("verge");
    s.volumes(Volumes { music: 0.0, ..Volumes::default() });
    let place = run(&mut s, 6.0, |s, _| s.scene(mood("verge")));
    s.volumes(Volumes { music: 0.0, ambience: 0.0, ..Volumes::default() });
    run(&mut s, 2.0, |s, _| s.scene(mood("verge")));
    for metres in [2.0, 9.0] {
        let growl = run(&mut s, 3.0, |s, t| { s.scene(mood("verge")); if now(t, 0.0) { s.play(beast("stray", Beast::Windup), 0.8, 0.3, metres, 0.0) } });
        let (growl, place) = (db(&growl[..RATE * 6 / 5]), db(&place[RATE * 3..]));
        println!("{metres} m: {growl:.1} dB, the place {place:.1} dB");
        assert!(growl > place - 3.0, "{growl} at {metres} m, the place is {place}");
    }
}

#[test]
fn machines_hold_their_breath_for_eleven_seconds() {
    let mut s = at("choir");
    let sound = run(&mut s, 24.0, |s, t| {
        s.scene(Mood { eleven: (8.0..19.0).contains(&t), hour: 4.2, inside: true, ..mood("choir") });
        s.around("server", 2.0, 0.3);
        s.around("choir", 5.0, -0.3);
        if every(t, 0.5, 9.0) { s.play("machine/servo", 1.0, 0.0, 3.0, 0.0) }
    });
    let part = |a: f32, b: f32| &sound[(a * RATE as f32) as usize..(b * RATE as f32) as usize];
    assert!(db(part(12.0, 18.5)) < db(part(4.0, 7.9)) - 14.0, "{} after {}", db(part(12.0, 18.5)), db(part(4.0, 7.9)));
    assert!(top(part(8.0, 8.4)) > 4.0 * top(part(14.0, 18.5)), "the click is not heard");
    assert!(db(part(21.0, 24.0)) > db(part(12.0, 18.5)) + 10.0, "the machines do not come back");
}

#[test]
fn danger_turns_the_music() {
    let mut s = at("verge");
    s.volumes(Volumes { ambience: 0.0, effects: 0.0, ..Volumes::default() });
    let calm = run(&mut s, 30.0, |s, _| s.scene(mood("verge")));
    let danger = run(&mut s, 12.0, |s, _| s.scene(Mood { danger: 1.0, ..mood("verge") }));
    let (calm, danger) = (&calm[RATE * 12..], &danger[RATE * 3..]);
    assert!(db(calm) > -55.0 && db(danger) > -50.0, "{} and {}", db(calm), db(danger));
    let step = calm.windows(2).chain(danger.windows(2)).map(|w| (w[1][0] - w[0][0]).abs()).fold(0.0, f32::max);
    assert!(step < 0.2, "a jump of {step}");
}

/// Writes the scenes down, to be measured by `audio/make/scenes.py`.
#[test]
#[ignore = "writes files"]
fn scenes_on_paper() {
    let Some(folder) = std::env::var_os("ERMO_WAV").map(PathBuf::from) else { return };
    std::fs::create_dir_all(&folder).unwrap();
    let write = |name: &str, x: &Heard| {
        let mut out = b"RIFF".to_vec();
        let size = (x.len() * 4) as u32;
        out.extend((36 + size).to_le_bytes()); out.extend(b"WAVEfmt "); out.extend(16u32.to_le_bytes()); out.extend(1u16.to_le_bytes()); out.extend(2u16.to_le_bytes());
        out.extend((RATE as u32).to_le_bytes()); out.extend((RATE as u32 * 4).to_le_bytes()); out.extend(4u16.to_le_bytes()); out.extend(16u16.to_le_bytes()); out.extend(b"data"); out.extend(size.to_le_bytes());
        for v in x.iter().flatten() { out.extend(((v * 32767.0) as i16).to_le_bytes()) }
        std::fs::write(folder.join(format!("{name}.wav")), out).unwrap();
        println!("{name}: {:.1} dB, top {:.2}", db(x), top(x));
    };
    let only = std::env::var("ERMO_SCENES").unwrap_or_default();
    let wanted = |name: &str| only.is_empty() || only.split(',').any(|o| name.contains(o));
    let quiet = Volumes { music: 0.0, ..Volumes::default() };

    if wanted("title") { write("title", &run(&mut at("title"), 60.0, |s, _| s.scene(mood("title")))) }
    let grounds = [("halfway", "asphalt", "generator"), ("verge", "grass", "sprinkler"), ("cinder", "gravel", "fire"), ("lowwater", "water", "pump"), ("fulfilment", "metal", "conveyor"), ("tether", "wood", "container"), ("white", "snow", "mirror"), ("relay", "snow", "beacon"), ("glasswood", "glass", "glass"), ("choir", "metal", "server")];
    for (map, ground, prop) in grounds {
        let inside = map == "fulfilment" || map == "choir";
        let (walk, song) = (format!("walk_{map}"), format!("song_{map}"));
        if wanted(&walk) {
            let mut s = at(map);
            s.volumes(quiet);
            write(&walk, &run(&mut s, 24.0, |s, t| {
                s.scene(Mood { inside, ..mood(map) });
                if t > 6.0 && every(t, 0.36, 6.0) { s.play(step(ground), 0.8, 0.0, 0.0, 0.05) }
                s.around(prop, (t - 15.0).abs() + 1.5, (t - 15.0) / 9.0);
            }));
        }
        if wanted(&song) { write(&song, &run(&mut at(map), 80.0, |s, t| s.scene(Mood { inside, danger: if (30.0..55.0).contains(&t) { 1.0 } else { 0.0 }, ..mood(map) }))) }
    }
    if wanted("fight") {
        let foes = [("verge", ["stray", "collector", "lienman"], "rotor"), ("cinder", ["raker", "compactor", "cinderhound"], "tracks"), ("lowwater", ["wader", "lamprey", "attendant"], "water"), ("fulfilment", ["tote", "picker", "raker"], "conveyor"), ("white", ["bleached", "tracker", "adjuster"], "beam"), ("glasswood", ["glassdeer", "bloomed", "unlit"], "glass"), ("choir", ["splice", "adjuster", "attendant"], "choir")];
        let kits: [[&str; 4]; 4] = [["swing_heavy", "hammer_drop", "ground_crack", "roll"], ["flame_short", "dart", "bottle", "flame_long"], ["rifle_shot", "rifle_shot", "trap_set", "rifle_volley"], ["swing_blunt", "arc", "slam", "live_wire"]];
        for (k, (map, kinds, bed)) in foes.into_iter().enumerate() {
            let (mut s, kit) = (at(map), kits[k % 4]);
            write(&format!("fight_{map}"), &run(&mut s, 24.0, |s, t| {
                s.scene(Mood { danger: ((t - 3.0) / 4.0).clamp(0.0, 1.0), inside: map == "fulfilment" || map == "choir", ..mood(map) });
                if t < 4.0 { return }
                for (i, kind) in kinds.iter().enumerate() {
                    let (metres, pan, lag) = (2.0 + 2.0 * i as f32, i as f32 * 0.7 - 0.7, 4.0 + 0.61 * i as f32);
                    if every(t, 0.31, lag) { s.play(beast(kind, Beast::Step), 0.65, pan, metres, 0.06) }
                    if every(t, 2.7, lag) { s.play(beast(kind, Beast::Windup), 1.0, pan, metres, 0.05) }
                    if every(t, 2.7, lag + 0.8) { s.play(beast(kind, Beast::Strike), 1.0, pan, metres, 0.05); s.play("human/hurt", 0.8, 0.0, 0.0, 0.03) }
                    if every(t, 1.9, lag + 0.5) { s.play(beast(kind, Beast::Hurt), 0.8, pan, metres, 0.05); s.play("hit/flesh", 1.0, pan, metres, 0.08) }
                    if every(t, 7.0, lag + 5.0) { s.play(beast(kind, Beast::Die), 1.0, pan, metres, 0.05); s.play("cell/many", 1.0, pan, metres, 0.03) }
                    if !hum(kind).is_empty() { s.around(hum(kind), metres, pan) }
                }
                if every(t, 0.55, 4.3) { s.play(kit[(t / 0.55) as usize % 4], 1.0, 0.0, 0.0, 0.05) }
                s.around(bed, 6.0, 0.3);
            }));
        }
    }
    if wanted("eleven") {
        for map in ["halfway", "choir", "verge"] {
            write(&format!("eleven_{map}"), &run(&mut at(map), 28.0, |s, t| { s.scene(Mood { eleven: (9.0..20.0).contains(&t), hour: 4.2, inside: map == "choir", ..mood(map) }); s.around("server", 3.0, 0.4); s.around("generator", 9.0, -0.4); s.around("radio", 5.0, 0.0) }));
        }
    }
    if wanted("cues") {
        for (file, folder) in [("cues_player", "content/skills"), ("cues_monsters", "content/monsters")] {
            let mut s = Sound::studio(RATE as f32);
            for e in LIST.iter().filter(|e| !e.streams()) { for f in e.files() { if let Some(b) = bytes(&f) { s.load(&f, b) } } }
            while s.waits() > 0 { s.tick() }
            let mut all: BTreeSet<String> = BTreeSet::new();
            asked(&home().join(folder), &mut all);
            for name in all { write(&format!("{file}/{name}").replace('/', "."), &run(&mut s, 4.0, |s, t| { s.scene(mood("lab")); if now(t, 0.1) { s.play(&name, 1.0, 0.0, 0.0, 0.0) } })) }
        }
    }
}

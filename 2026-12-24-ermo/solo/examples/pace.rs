//! What a step costs with one person, who starts at every named place of every map, walks to the next and fights on the way.
//! `cargo run --release -p ermo-solo --example pace`, and for the browser `node solo/examples/pace.mjs`.

#[path = "../tests/common/mod.rs"]
mod common;

use common::{DAWN, Player};
use ermo_solo::Solo;
use rules::content::{ClassId, ItemId, QuestId, SkillId};
use rules::person::Progress;
use rules::wire::Up;
use rules::{Map, TICKS};
use serde_json::{Value, json};
use std::sync::Mutex;

#[cfg(target_arch = "wasm32")]
mod host {
    #[link(wasm_import_module = "host")]
    unsafe extern "C" { fn clock() -> f64; fn say(at: *const u8, len: usize); }
    pub fn now() -> f64 { unsafe { clock() } }
    pub fn tell(text: &str) { unsafe { say(text.as_ptr(), text.len()) } }
}
#[cfg(not(target_arch = "wasm32"))]
mod host {
    pub fn now() -> f64 { use std::time::Instant; static START: std::sync::OnceLock<Instant> = std::sync::OnceLock::new(); START.get_or_init(Instant::now).elapsed().as_secs_f64() * 1e3 }
    pub fn tell(text: &str) { println!("{text}") }
}

static MAPS: Mutex<Vec<Map>> = Mutex::new(vec![]);

fn timed<T>(f: impl FnOnce() -> T) -> (f64, T) { let start = host::now(); let t = f(); (host::now() - start, t) }
fn changed(saved: &str, f: impl FnOnce(&mut Value)) -> String { let mut v = serde_json::from_str(saved).unwrap(); f(&mut v); v.to_string() }

fn run(seconds: u32) {
    let maps = MAPS.lock().unwrap().clone();
    let mut p = Player::new(maps.clone(), None);
    for name in ["Sorrel", "Tansy", "Juno"] { p.tell(Up::Make { name: name.into(), class: ClassId::of("warden"), body: 0 }) }
    let one = p.solo.save();
    host::tell("| Map | places | steps | blows | mean | half | 99 of 100 | slowest | slowest, the lower of two runs |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- |");
    let mut end = String::new();
    for m in &maps {
        let (mut first, mut lower, mut blows, mut there) = (vec![], vec![], 0, 0);
        for (i, q) in m.places.iter().enumerate() {
            let middle = |q: &rules::map::Place| [q.area[0] + q.area[2] / 2.0, q.area[1] + q.area[3] / 2.0];
            let (from, to) = (middle(q), middle(&m.places[(i + 1) % m.places.len()]));
            // So strong that nothing there ends the walk.
            let saved = changed(&one, |v| { let c = &mut v["people"][0]["person"]; (c["map"], c["at"], c["level"], c["attributes"], c["life"]) = (json!(m.id.get().id), json!(from), json!(30), json!([400, 60, 999, 10]), json!(1e6)) });
            // The same steps twice: what is slow in only one of the runs is the machine.
            let [a, b] = [0, 1].map(|_| {
                let mut p = Player::new(maps.clone(), Some(&saved));
                p.enter("Sorrel");
                let near = p.map == m.id && rules::dist(p.at()[0], p.at()[1], from[0], from[1]) < 10.0;
                p.clock = Some(host::now);
                p.go(to, 2.0, seconds);
                while p.ticks < seconds * TICKS { p.fight(5.0); p.step() }
                end = p.solo.save();
                (p.spent, p.blows, near)
            });
            assert!(a.0.len() == b.0.len() && a.1 == b.1, "both runs are the same");
            lower.extend(a.0.iter().zip(&b.0).map(|(a, b)| a.min(*b)));
            first.extend(a.0);
            (blows, there) = (blows + a.1, there + u32::from(a.2));
        }
        first.sort_by(f64::total_cmp);
        let at = |q: f64| first[((first.len() - 1) as f64 * q) as usize];
        host::tell(&format!("| {} | {there} of {} | {} | {blows} | {:.3} | {:.3} | {:.3} | {:.3} | {:.3} |", m.id.get().id, m.places.len(), first.len(), first.iter().sum::<f64>() / first.len() as f64, at(0.5), at(0.99), at(1.0), lower.iter().copied().fold(0.0, f64::max)));
    }
    // Three people at the end of the story, with full bags.
    let gear: Vec<ItemId> = ItemId::all().filter(|i| rules::numbers::slot_of(i.get().kind).is_some()).collect();
    let mut dice = rules::chance::Dice::new(7);
    let full = changed(&end, |v| for i in 0..3 {
        let mut c: rules::Character = world::saves::somebody(v["people"][i]["person"].clone()).unwrap().0;
        for s in c.bag.iter_mut().chain(&mut c.stash).chain(&mut c.worn) { *s = Some(econ::make::found(*dice.pick(&gear), rules::content::Quality::Fine, &mut dice)) }
        for q in QuestId::all() { c.quests.insert(q, Progress::Done { at: DAWN }); }
        for i in 0..200 { c.flags.insert(format!("some_flag_{i}"), 1); }
        c.skills = SkillId::all().filter(|s| s.get().class == Some(c.class)).map(|s| (s, 1)).collect();
        v["people"][i]["person"] = world::saves::value(&c);
    });
    for (what, saved) in [("a new game", &one), ("after these walks", &end), ("three people at the end, bags full", &full)] {
        let (opened, mut s) = timed(|| Solo::new(maps.clone(), Some(saved), 7, DAWN).unwrap());
        let list = timed(|| Solo::people(saved).unwrap()).0;
        let mut saves: Vec<f64> = (0..20).map(|_| timed(|| s.save()).0).collect();
        saves.sort_by(f64::total_cmp);
        let away = timed(|| s.step(DAWN + 30 * 86_400)).0;
        host::tell(&format!("{what}: {} KB, new {opened:.1} ms, people {list:.2} ms, save {:.2} ms, the slowest {:.2}, a month away {away:.1} ms", saved.len() / 1024, saves[10], saves[19]));
    }
}

/// Room for a text that the host writes.
#[unsafe(no_mangle)]
pub extern "C" fn room(len: usize) -> *mut u8 { Box::leak(vec![0u8; len].into_boxed_slice()).as_mut_ptr() }
/// # Safety
/// `at` and `len` come from `room`.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn map(at: *const u8, len: usize) {
    std::panic::set_hook(Box::new(|e| host::tell(&e.to_string())));
    let text = std::str::from_utf8(unsafe { std::slice::from_raw_parts(at, len) }).unwrap();
    let (ms, m) = timed(|| Map::read(text).unwrap());
    host::tell(&format!("{} read in {ms:.1} ms", m.id.get().id));
    MAPS.lock().unwrap().push(m);
}
#[unsafe(no_mangle)]
pub extern "C" fn pace(seconds: u32) { run(seconds) }

fn main() {
    if cfg!(target_arch = "wasm32") { return }
    *MAPS.lock().unwrap() = common::maps();
    run(std::env::var("SECONDS").map_or(30, |s| s.parse().unwrap()));
}

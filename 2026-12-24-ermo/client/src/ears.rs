//! The mixer, and a tally of what was asked of it.

use rules::Map;
use rules::content::Flicker;
use sound::{Sound, Stand};
use std::collections::BTreeMap;
use std::ops::{Deref, DerefMut};

pub struct Ears {
    sound: Sound,
    /// How often each name was asked for, for whoever plays without a device.
    pub asked: Option<BTreeMap<String, u32>>,
}

impl Deref for Ears { type Target = Sound; fn deref(&self) -> &Sound { &self.sound } }
impl DerefMut for Ears { fn deref_mut(&mut self) -> &mut Sound { &mut self.sound } }
impl Default for Ears { fn default() -> Self { Ears { sound: Sound::new(), asked: None } } }

impl Ears {
    /// Mixes into memory and counts.
    pub fn studio(rate: f32) -> Ears { Ears { sound: Sound::studio(rate), asked: Some(BTreeMap::new()) } }
    fn count(&mut self, name: &str) { if let Some(all) = &mut self.asked && !name.is_empty() { *all.entry(name.into()).or_default() += 1 } }
    pub fn play(&mut self, name: &str, volume: f32, pan: f32, distance: f32, spread: f32) { self.count(name); self.sound.play(name, volume, pan, distance, spread) }
    pub fn bed(&mut self, id: u64, name: &str, near: f32, pan: f32) { self.count(&looped(name)); self.sound.bed(id, name, near, pan) }
    pub fn around(&mut self, name: &str, distance: f32, pan: f32) { self.count(&looped(name)); self.sound.around(name, distance, pan) }
    /// Names that were asked for and that nobody knows, and those that are known but not here.
    pub fn missing(&self) -> [Vec<&str>; 2] {
        let all = || self.asked.iter().flatten().map(|a| a.0.as_str());
        [all().filter(|n| !sound::known(n)).collect(), all().filter(|n| sound::list::find(n).is_some() && !self.sound.has(n)).collect()]
    }
}

fn looped(name: &str) -> String { if sound::list::find(name).is_some() || name.is_empty() { name.into() } else { format!("loop/{name}") } }

/// The name in the catalogue for a word of the interface.
pub fn face(word: &str) -> String {
    match word {
        "press" => "ui/click", "tab" => "ui/switch", "open" => "ui/drawer_open", "close" => "ui/drawer_close", "refuse" => "ui/deny",
        "place" => "drop/thing", "lift" => "pick/cloth", "wear" => "ui/equip_cloth", "split" => "ui/print",
        "buy" | "sell" => "cell/many", "coin" => "cell/one", "craft" => "ui/stamp", "crafted" => "work_done", "learn" => "ui/skill", "level" => "player/level", "invite" => "ui/message",
        // The relays of the place are heard at that moment.
        "power_on" | "power_off" => return String::new(),
        w => return format!("ui/{w}"),
    }.into()
}

/// The loops that each thing of a map lets hear, with their places. Worth doing once, when the map comes.
pub fn stands(map: &Map) -> Vec<([f32; 2], &'static str)> {
    let mut all = vec![];
    for (i, (prop, x, y, _)) in map.props.iter().enumerate() {
        let p = prop.get();
        let (lamp, fx) = (|f: Flicker| p.lamps.iter().any(|l| l.flicker == f), |f: &[&str]| p.fx.iter().any(|e| f.contains(&&*e.kind)));
        let stand = Stand { sound: &p.sound, fails: lamp(Flicker::Failing), burns: lamp(Flicker::Fire) || fx(&["fire"]), smokes: fx(&["embers", "black_smoke", "big_fire"]), sparks: fx(&["sparks"]), seed: i as u32 };
        all.extend(sound::stands(stand).into_iter().filter(|n| !n.is_empty()).map(|n| ([*x, *y], n)));
    }
    for l in &map.lamps { match l.flicker { Flicker::Failing => all.push(([l.at[0], l.at[1]], "tube")), Flicker::Fire => all.push(([l.at[0], l.at[1]], "fire")), _ => {} } }
    for f in &map.fx { match &*f.kind { "fire" => all.push(([f.at[0], f.at[1]], "fire")), "sparks" => all.push(([f.at[0], f.at[1]], "spark")), "embers" | "black_smoke" | "big_fire" => all.push(([f.at[0], f.at[1]], "heap")), _ => {} } }
    // The ambience of Low Water has its own.
    if map.id.get().id != "lowwater" && let Ok(cells) = map.cells() {
        let wet = |i: usize| cells.get(i).and_then(|c| map.ground.materials.get(usize::from(*c))).is_some_and(|m| m.ends_with("water"));
        for y in (0..map.h).step_by(4) { for x in (0..map.w).step_by(4) { if wet(y * map.w + x) { all.push(([x as f32 + 0.5, y as f32 + 0.5], "water")) } } }
    }
    all
}

/// What a thing sounds like when it is picked up.
pub fn pick(item: &str) -> &'static str {
    let has = |words: &[&str]| words.iter().any(|w| item.contains(w));
    if has(&["cell", "coil", "still", "sprayer", "pistol", "rifle"]) { "pick/metal" }
    else if has(&["glass", "bottle", "jar", "vial", "lens", "mirror", "tincture", "salve", "purge", "dose", "ampoule", "syringe", "fibre"]) { "pick/glass" }
    else if has(&["paper", "receipt", "label", "form", "card", "letter", "photo", "notice", "route_log", "claim", "tag"]) && !has(&["stag"]) { "pick/paper" }
    else if has(&["wood", "plank", "stick", "bark", "branch", "thorn", "antler", "crate"]) || item == "char" { "pick/wood" }
    else if has(&["water", "fuel", "diesel", "oil", "broth", "stew", "acid", "fluid", "coolant", "solvent", "resin", "brine", "refrigerant", "coffee"]) { "pick/liquid" }
    else if has(&["rag", "hide", "wool", "cloth", "coat", "jacket", "hat", "glove", "tape", "meat", "leather", "blanket", "bandage", "reed", "grass", "foam", "rubber", "webbing", "cord", "sack", "pack", "vest", "suit", "harness", "sole", "shoe", "wader", "bread", "jerky", "fish", "long_table", "tallow", "insulation", "plastic", "salt"]) { "pick/cloth" }
    else { "pick/metal" }
}

/// What a thing sounds like when it is used up.
pub fn used(item: &str) -> &'static str {
    let has = |words: &[&str]| words.iter().any(|w| item.contains(w));
    if has(&["cell"]) { "use/cell" }
    else if has(&["dose", "ampoule"]) { "injector/heal" }
    else if has(&["bandage", "salve"]) { "wound_bound" }
    else if has(&["kit"]) { "gear_mended" }
    else if has(&["stew", "bread", "meat", "fish", "tin_", "soup", "jerky", "table"]) { "use/eat" }
    else { "use/drink" }
}

/// What work at a node sounds like, by its trade.
pub fn work(trade: &str, node: &str) -> &'static str {
    match trade {
        _ if node.contains("glass") || node.contains("mirror") => "gather/glass",
        _ if node.contains("fish") || node.contains("pool") => "gather/water",
        "foundry" => "gather/dig",
        "tailoring" | "chemistry" => "gather/cut",
        _ => "gather/pry",
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_name_that_the_code_asks_for_is_in_the_catalogue() {
        for w in ui::SOUNDS { assert!(w.starts_with("power") || sound::known(&face(w)), "{w}") }
        for text in [include_str!("show.rs"), include_str!("app.rs"), include_str!("fauna.rs")] {
            for name in text.split('"').skip(1).step_by(2).filter(|n| n.split_once('/').is_some_and(|(a, b)| !b.is_empty() && sound::list::LIST.iter().any(|e| e.name.starts_with(&format!("{a}/"))) && b.chars().all(|c| c.is_ascii_lowercase() || c == '_'))) { assert!(sound::known(name) || sound::known(&looped(name)), "{name}") }
        }
        let c = rules::content::content();
        for k in &c.skills { assert!(k.sound.is_empty() || sound::known(&k.sound), "{} asks for {}", k.id, k.sound) }
        for p in &c.props { assert!(p.sound.is_empty() || sound::known(&looped(&p.sound)), "{} asks for {}", p.id, p.sound) }
        for i in &c.items { assert!(sound::known(pick(&i.id)) && sound::known(used(&i.id)), "{}", i.id) }
        for n in &c.nodes { assert!(sound::known(work(&n.trade.get().id, &n.id))) }
        for (item, how) in [("coil_rifle", "pick/metal"), ("bandage", "pick/cloth"), ("cell_pack", "pick/metal"), ("reed_coffee", "pick/liquid"), ("orchard_coat", "pick/cloth"), ("cracked_tablet", "pick/metal")] { assert_eq!(pick(item), how) }
        for (item, how) in [("reed_coffee", "use/drink"), ("jerky", "use/eat"), ("bandage", "wound_bound"), ("clinic_dose", "injector/heal"), ("warm_cell", "use/cell")] { assert_eq!(used(item), how) }
        for s in &c.stations { assert!(sound::known(&format!("craft/{}", s.id)), "{}", s.id) }
    }
}

//! Reads all the content and every map, and lists what is wrong and what has no picture: `cargo run -p ermo-rules --bin check`.
//! `ERMO_CONTENT` and `MAPS` name other folders than `content` and `maps/out`, and `ERMO_TRY` goes before `ERMO_CONTENT` in a dev build.

use ermo_rules::content::*;
use ermo_rules::{Map, content};
use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};
use std::{env, fs};

fn files(folder: &Path, out: &mut Vec<(String, String)>) {
    for p in fs::read_dir(folder).into_iter().flatten().flatten().map(|e| e.path()) {
        if p.is_dir() { files(&p, out) } else if p.extension().is_some_and(|e| e == "json") { out.push((p.display().to_string(), fs::read_to_string(&p).unwrap_or_default())) }
    }
}

/// Names of the pictures and animations in a sheet. `None` when there is no such sheet.
fn drawn(art: &Path, sheet: &str) -> Option<BTreeSet<String>> {
    let v: serde_json::Value = serde_json::from_str(&fs::read_to_string(art.join(format!("{sheet}.json"))).ok()?).ok()?;
    art.join(format!("{sheet}.webp")).exists().then(|| ["names", "anims"].iter().filter_map(|k| v[k].as_object()).flat_map(|o| o.keys().cloned()).collect())
}

/// Grounds that the renderer can hold for one map.
const GROUNDS: usize = 16;

fn list(what: &str, of: impl IntoIterator<Item = String>) {
    let all: Vec<String> = of.into_iter().collect();
    if !all.is_empty() { println!("{what} ({}): {}", all.len(), all.join(", ")) }
}

fn main() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
    let folder = |name: &str, usual: &str| env::var_os(name).map_or_else(|| root.join(usual), PathBuf::from);
    let (art, maps) = (root.join("art"), folder("MAPS", "maps/out"));
    let mut all = vec![];
    let own = folder(if cfg!(debug_assertions) && env::var_os("ERMO_TRY").is_some() { "ERMO_TRY" } else { "ERMO_CONTENT" }, "content");
    files(&own, &mut all);
    // The rules read the same folder, which may be newer than this program.
    // SAFETY: nothing else runs yet.
    if cfg!(debug_assertions) { unsafe { env::set_var("ERMO_TRY", &own) } }
    all.sort();
    let (_, mut faults) = Content::read(all.iter().map(|(a, b)| (a.as_str(), b.as_str())));
    let c = content();
    let mut sheets: BTreeMap<String, Option<BTreeSet<String>>> = BTreeMap::new();
    // A whole sheet that is missing is named once, single pictures by themselves.
    let (mut missing, mut holes, mut unseen) = (BTreeSet::new(), BTreeSet::new(), BTreeSet::new());
    let mut want = |sheet: &str, frame: Option<&str>| -> bool {
        if sheet.is_empty() { return true }
        let there = sheets.entry(sheet.to_string()).or_insert_with(|| drawn(&art, sheet));
        if there.is_none() { missing.insert(sheet.to_string()); }
        there.as_ref().is_none_or(|t| frame.is_none_or(|f| t.contains(f)))
    };
    let mut undrawn = BTreeSet::new();
    for p in PropId::all() { let q = p.get(); if !want(&q.sheet, Some(&q.frame)) { undrawn.insert(p); } }
    for m in &c.monsters { want(&m.sheet, None); }
    for k in &c.classes { for s in &k.sheets { want(s, None); } }
    let icons = c.items.iter().map(|i| &i.icon).chain(c.skills.iter().map(|s| &s.icon)).chain(c.trades.iter().map(|t| &t.icon));
    for i in icons { if let Some((pack, name)) = i.rsplit_once('/') { if !want(&format!("icons/{pack}"), Some(name)) { holes.insert(format!("icons/{i}")); } } }
    for n in &c.npcs { if drawn(&art, &n.sheet).is_none() { unseen.insert(format!("{} ({})", n.id, n.sheet)); } }
    let faces = c.npcs.iter().map(|n| if n.portrait.is_empty() { format!("ui/portraits/{}", n.id) } else { n.portrait.clone() }).chain(c.classes.iter().map(|k| format!("ui/portraits/class_{}", k.id)));
    let faceless: Vec<String> = faces.filter(|f| !art.join(format!("{f}.webp")).exists()).map(|f| f.trim_start_matches("ui/portraits/").to_string()).collect();
    let mut grounds = BTreeSet::new();

    let mut say = |t: String| faults.push(t);
    for p in PropId::all() {
        for k in &p.get().casts { if k.at[0] >= k.at[2] || k.at[1] >= k.at[3] || k.from < 0.0 || k.from >= k.to || k.to > 40.0 { say(format!("props/{}: throws a shadow from {:?}, {} to {} m high", p.get().id, k.at, k.from, k.to)) } }
    }
    for n in &c.npcs {
        for s in &n.again { if s.chars().count() > 160 { say(format!("npcs/{}: a line of {} letters", n.id, s.chars().count())) } }
        for p in &n.talk {
            if mute(p) { say(format!("npcs/{}: page {} can stand without an answer", n.id, p.id)) }
            if p.says.is_empty() || p.says.len() > 3 { say(format!("npcs/{}: page {:?} has {} lines", n.id, p.id, p.says.len())) }
            for s in &p.says { if s.chars().count() > 160 { say(format!("npcs/{}: a line of {} letters", n.id, s.chars().count())) } }
            for a in &p.answers { if let Some(to) = &a.to { if !n.talk.iter().any(|q| q.id == *to) { say(format!("npcs/{}: no page called {to}", n.id)) } } }
        }
    }
    for q in &c.quests { if q.steps.is_empty() { say(format!("quests/{}: no steps", q.id)) } }
    let made = |m: MapId| fs::read_to_string(maps.join(format!("{}.json", m.get().id))).ok().and_then(|t| Map::read(&t).ok());
    for q in &c.quests {
        for step in &q.steps {
            let (Goal::Reach(m, p) | Goal::Listen(m, p) | Goal::Touch(m, p)) = &step.goal else { continue };
            if made(*m).is_some_and(|m| m.place(p).is_none()) { say(format!("quests/{}: {} has no place called {p}", q.id, m.get().id)) }
        }
    }
    let met: std::collections::HashSet<u16> = c.maps.iter().filter_map(|m| made(MapId::of(&m.id))).flat_map(|m| m.npcs.into_iter().map(|n| n.0.0)).collect();
    if c.maps.iter().all(|m| made(MapId::of(&m.id)).is_some()) { for n in NpcId::all() { if !met.contains(&n.0) { say(format!("npcs/{}: stands in no map", n.get().id)) } } }
    for m in &c.maps {
        let path = maps.join(format!("{}.json", m.id));
        let Ok(text) = fs::read_to_string(&path) else { say(format!("maps/{}: not made yet", m.id)); continue };
        match Map::read(&text) {
            Err(e) => say(format!("maps/{}: {e}", m.id)),
            Ok(map) => {
                if map.ground.materials.len() > GROUNDS { say(format!("maps/{}: {} grounds, and the renderer holds {GROUNDS}", m.id, map.ground.materials.len())) }
                if !map.fits(map.start[0], map.start[1], 0.35) { say(format!("maps/{}: nobody fits at the start", m.id)) }
                for g in map.ground.materials.iter().filter(|g| !["void", "water", "deep_water"].contains(&&***g)) { if !art.join(format!("ground/{g}.webp")).exists() { grounds.insert(format!("ground/{g}")); } }
                let mut holes: BTreeMap<PropId, (usize, [f32; 2])> = BTreeMap::new();
                let nodes = map.nodes.iter().map(|(n, x, y)| (n.get().shown(*x, *y).0, *x, *y));
                for (p, x, y) in map.props.iter().map(|p| (p.0, p.1, p.2)).chain(nodes) { if undrawn.contains(&p) { holes.entry(p).or_insert((0, [x, y])).0 += 1 } }
                for (p, (n, at)) in holes { say(format!("maps/{}: {} has no picture in {}, {n} times, first at {:.0}, {:.0}", m.id, p.get().id, p.get().sheet, at[0], at[1])) }
                for p in &map.portals {
                    let there = maps.join(format!("{}.json", p.to.get().id));
                    if let Some(there) = fs::read_to_string(there).ok().and_then(|t| Map::read(&t).ok()) {
                        if !there.fits(p.arrive[0], p.arrive[1], 0.35) { say(format!("maps/{}: nobody fits where the way to {} arrives", m.id, p.to.get().id)) }
                    }
                }
                // Everywhere that matters can be reached on foot.
                let reach = reach(&map);
                let at = |x: f32, y: f32| (-4..=4).any(|j| (-4..=4).any(|i| { let (u, v) = ((x * 2.0) as i32 + i, (y * 2.0) as i32 + j); u >= 0 && v >= 0 && u < (map.w * 2) as i32 && v < (map.h * 2) as i32 && reach[v as usize * map.w * 2 + u as usize] }));
                for (n, x, y, _) in &map.npcs { if !at(*x, *y) { say(format!("maps/{}: nobody can reach {}", m.id, n.get().id)) } }
                for (n, x, y) in &map.nodes { if !at(*x, *y) { say(format!("maps/{}: nobody can reach the {} at {x}, {y}", m.id, n.get().id)) } }
                for (n, x, y) in &map.stations { if !at(*x, *y) { say(format!("maps/{}: nobody can reach {}", m.id, n.get().id)) } }
                for p in &map.portals { if !at(p.area[0] + p.area[2] / 2.0, p.area[1] + p.area[3] / 2.0) { say(format!("maps/{}: nobody can reach the way to {}", m.id, p.to.get().id)) } }
                for s in &map.spawns { if !at(s.area[0] + s.area[2] / 2.0, s.area[1] + s.area[3] / 2.0) && !at(s.area[0] + 1.0, s.area[1] + 1.0) { say(format!("maps/{}: {} appears where nobody walks, at {:?}", m.id, s.monster.get().id, s.area)) } }
            }
        }
    }
    println!("{} items, {} recipes, {} skills, {} monsters, {} people, {} quests, {} props, {} maps", c.items.len(), c.recipes.len(), c.skills.len(), c.monsters.len(), c.npcs.len(), c.quests.len(), c.props.len(), c.maps.len());
    list("sheets without a picture", missing.into_iter().chain(grounds));
    list("props without a picture in their sheet", undrawn.iter().map(|p| format!("{} ({})", p.get().id, p.get().sheet)));
    list("icons without a picture", holes);
    list("people without a sheet", unseen);
    list("without a portrait", faceless);
    for f in &faults { println!("fault: {f}") }
    std::process::exit(i32::from(!faults.is_empty()));
}

/// Whether some mix of true and false over the conditions of a page leaves nothing to answer. `not` turns a condition round.
fn mute(p: &Page) -> bool {
    let mut atoms: Vec<String> = vec![];
    let rows: Vec<Vec<(usize, bool)>> = p.answers.iter().map(|a| a.when.iter().map(|w| {
        let (mut w, mut yes) = (w, true);
        while let When::Not(n) = w { (w, yes) = (n, !yes) }
        let k = format!("{w:?}");
        let i = atoms.iter().position(|x| *x == k).unwrap_or_else(|| { atoms.push(k); atoms.len() - 1 });
        (i, yes)
    }).collect()).collect();
    if rows.iter().any(Vec::is_empty) { return false }
    if atoms.len() > 20 { return true }
    (0u32..1 << atoms.len()).any(|m| !rows.iter().any(|r| r.iter().all(|&(i, yes)| (m >> i & 1 == 1) == yes)))
}

fn reach(m: &Map) -> Vec<bool> {
    let (w, h) = (m.w * 2, m.h * 2);
    let mut seen = vec![false; w * h];
    let mut queue = vec![((m.start[0] * 2.0) as usize, (m.start[1] * 2.0) as usize)];
    while let Some((x, y)) = queue.pop() {
        if x >= w || y >= h || seen[y * w + x] || !m.fits(x as f32 / 2.0 + 0.25, y as f32 / 2.0 + 0.25, 0.35) { continue }
        seen[y * w + x] = true;
        queue.extend([(x + 1, y), (x.wrapping_sub(1), y), (x, y + 1), (x, y.wrapping_sub(1))]);
    }
    seen
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_page_needs_an_answer_for_everybody() {
        let page = |answers: Vec<Vec<When>>| Page { id: "ask".into(), when: vec![], says: vec![], answers: answers.into_iter().map(|when| Answer { text: "Yes.".into(), when, deeds: vec![], to: None }).collect() };
        let (kept, not) = (|| When::Hand(true), |w: When| When::Not(Box::new(w)));
        assert!(mute(&page(vec![])) && mute(&page(vec![vec![kept()]])) && mute(&page(vec![vec![kept()], vec![not(kept()), When::Level(3)]])));
        assert!(!mute(&page(vec![vec![]])) && !mute(&page(vec![vec![kept()], vec![not(kept())]])) && !mute(&page(vec![vec![kept()], vec![not(not(kept()))], vec![]])));
    }
}

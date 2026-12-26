//! Saves are JSON with the names of things, so that content may change between versions.
//! What no longer exists is dropped, with a note for whoever lost it.

use crate::{Lying, Shift, Tally};
use rules::content::{Affix, ClassId, ItemId, MapId, QuestId, SkillId, Slot, Stat, TradeId};
use rules::numbers::{self, BAG, BAR, STASH, TOP};
use rules::person::{Progress, Stack};
use rules::{Character, content};
use serde::{Deserialize, Serialize, de::DeserializeOwned};
use serde_json::{Map, Value, json};

/// What is known of a hand besides its character.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Log { /** Since its agent last asked. */ pub tally: Tally, /** Work that goes on when the server comes back. */ pub shift: Option<Shift>, /** What it last did, in a few words. */ pub did: String }

fn affixes() -> &'static [Affix] { &content().affixes }

/// The words of a found thing are numbers in memory and names in the file.
fn words(v: &mut Value, turn: &impl Fn(&Value) -> Value) {
    match v {
        Value::Array(a) => a.iter_mut().for_each(|c| words(c, turn)),
        Value::Object(o) => {
            if o.contains_key("item") { if let Some(Value::Array(w)) = o.get_mut("words") { w.iter_mut().for_each(|w| *w = turn(w)); } }
            o.values_mut().for_each(|c| words(c, turn));
        }
        _ => {}
    }
}
fn to_names(v: &mut Value) { words(v, &|w| w.as_u64().and_then(|n| affixes().get(n as usize)).map_or(Value::Null, |a| json!(a.word))) }
fn to_numbers(v: &mut Value) { words(v, &|w| w.as_str().and_then(rules::content::affix).map_or(Value::Null, |i| json!(i))) }

pub fn value<T: Serialize>(t: &T) -> Value {
    let mut v = serde_json::to_value(t).expect("plain data");
    to_names(&mut v);
    v
}
pub fn text<T: Serialize>(t: &T) -> String { value(t).to_string() }
pub fn write(c: &Character) -> String { text(c) }

fn list<'a>(o: &'a mut Map<String, Value>, name: &str) -> &'a mut Vec<Value> {
    let v = o.entry(name).or_insert(Value::Null);
    if !v.is_array() { *v = json!([]) }
    v.as_array_mut().expect("a list")
}
fn plain(id: &str) -> String { id.replace('_', " ") }

/// Reads a character, whatever became of the content since.
pub fn person(data: &str) -> Result<(Character, Vec<String>), String> { somebody(serde_json::from_str(data).map_err(|e| format!("The saved character makes no sense: {e}"))?) }
pub fn somebody(mut v: Value) -> Result<(Character, Vec<String>), String> {
    to_numbers(&mut v);
    let mut notes = vec![];
    let mut c = match serde_json::from_value::<Character>(v.clone()) { Ok(c) => c, Err(_) => mended(v, &mut notes)? };
    settle(&mut c, &mut notes);
    Ok((c, notes))
}

fn mended(v: Value, notes: &mut Vec<String>) -> Result<Character, String> {
    let Value::Object(mut o) = v else { return Err("The saved character makes no sense".into()) };
    let word = |o: &Map<String, Value>, k: &str| o.get(k).and_then(Value::as_str).unwrap_or_default().to_string();
    let class = ClassId::find(&word(&o, "class")).ok_or_else(|| format!("Nobody is a {} any more", plain(&word(&o, "class"))))?;
    for place in ["bag", "worn", "stash"] {
        for t in list(&mut o, place).iter_mut().filter(|t| !t.is_null()) {
            if serde_json::from_value::<Stack>(t.clone()).is_ok() { continue }
            notes.push(format!("{} is no longer made. Yours is gone", plain(t["item"].as_str().unwrap_or("something"))));
            *t = Value::Null;
        }
    }
    let mut back = 0;
    list(&mut o, "skills").retain(|s| {
        let (name, rank) = (s[0].as_str().unwrap_or_default(), s[1].as_u64().unwrap_or(0));
        let there = SkillId::find(name).is_some();
        if !there { back = rank.saturating_add(back); notes.push(format!("Nobody teaches {} any more. You have {rank} points back", plain(name))) }
        there
    });
    if back > 0 { let points = o.get("skill_points").and_then(Value::as_u64).unwrap_or(0).saturating_add(back).min(MOST.into()); o.insert("skill_points".into(), json!(points)); }
    for s in list(&mut o, "bar").iter_mut() { if s.as_str().is_none_or(|n| SkillId::find(n).is_none()) { *s = Value::Null } }
    list(&mut o, "bar").resize(BAR, Value::Null);
    if let Some(Value::Object(t)) = o.get_mut("trades") { t.retain(|k, _| TradeId::find(k).is_some()) }
    if let Some(Value::Object(q)) = o.get_mut("quests") { q.retain(|k, _| { let there = QuestId::find(k).is_some(); if !there { notes.push(format!("Nobody asks for {} any more", plain(k))) } there }) }
    if QuestId::find(&word(&o, "follows")).is_none() { o.insert("follows".into(), Value::Null); }
    list(&mut o, "seen").retain(|m| m.as_str().is_some_and(|m| MapId::find(m).is_some()));
    let first = first_map();
    if MapId::find(&word(&o, "home")).is_none() { o.insert("home".into(), json!(first)); }
    if MapId::find(&word(&o, "map")).is_none() {
        let old = word(&o, "map");
        if !old.is_empty() { notes.push(format!("There is no way to {} any more. You woke up in {}", plain(&old), first.get().name)); }
        o.insert("map".into(), json!(first));
        o.insert("at".into(), json!([0.0, 0.0]));
    }
    // What the file does not say, or says in a way that no longer fits, is as in someone new.
    let new = Character::new(word(&o, "name"), class, 0, first, [0.0, 0.0]);
    let mut whole = serde_json::to_value(&new).expect("plain data");
    for (key, value) in o {
        let Some(old) = whole.get(&key).cloned() else { continue };
        whole[&key] = value;
        if serde_json::from_value::<Character>(whole.clone()).is_err() { whole[&key] = old; notes.push(format!("Your {} could not be read and started over", plain(&key))) }
    }
    serde_json::from_value(whole).map_err(|e| format!("The saved character makes no sense: {e}"))
}

pub fn first_map() -> MapId { MapId::find("halfway").unwrap_or(MapId(0)) }

/// Points and attributes of one kind. Nobody comes near it by playing.
const MOST: u16 = 999;

/// Sizes and limits that content or code may have changed, or a hand in the file.
fn settle(c: &mut Character, notes: &mut Vec<String>) {
    let mut left: Vec<Stack> = vec![];
    for (place, size) in [(&mut c.bag, BAG), (&mut c.worn, Slot::ALL.len()), (&mut c.stash, STASH)] {
        if place.len() > size { left.extend(place.drain(size..).flatten()) }
        place.resize(size, None);
        for t in place.iter_mut() {
            let Some(s) = t else { continue };
            econ::make::trim(s);
            let pile = s.item.get().stack.max(1);
            if s.count > pile { left.push(Stack { count: s.count - pile, ..s.clone() }); s.count = pile }
            if s.count == 0 { *t = None }
        }
    }
    for t in left {
        let name = t.name();
        if econ::bag::put(&mut c.bag, t).and_then(|t| econ::bag::put(&mut c.stash, t)).is_some() { notes.push(format!("There was no room left for {name}")) }
    }
    c.quests.retain(|q, p| {
        let fine = match p { Progress::On { step, .. } => (*step as usize) < q.get().steps.len(), Progress::Done { .. } => true };
        if !fine { notes.push(format!("{} changed. You can take it again", q.get().name)) }
        fine
    });
    if c.follows.is_some_and(|q| !c.quests.contains_key(&q)) { c.follows = None }
    let (mut back, mut known) = (0u16, vec![]);
    c.skills.retain_mut(|(s, rank)| {
        if known.contains(s) { return false }
        known.push(*s);
        let top = s.get().ranks;
        if *rank > top { back = back.saturating_add(u16::from(*rank - top)); *rank = top }
        *rank > 0
    });
    c.skill_points = c.skill_points.saturating_add(back).min(MOST);
    c.points = c.points.min(MOST);
    c.attributes = c.attributes.map(|a| a.min(MOST));
    c.level = c.level.clamp(1, TOP);
    c.xp = if c.level == TOP { 0 } else { c.xp.min(numbers::need(TOP)) };
    if usize::from(c.body) >= c.class.get().sheets.len().max(1) { c.body = 0 }
    (c.played, c.deaths) = (c.played.min(u32::MAX / 2), c.deaths.min(u32::MAX / 2));
    if !c.at.iter().all(|v| (0.0..1e5).contains(v)) { c.at = [0.0; 2] }
    let sheet = numbers::sheet(c);
    for (n, most) in [(&mut c.life, sheet.get(Stat::Life)), (&mut c.charge, sheet.get(Stat::Charge))] { *n = if n.is_nan() { most } else { n.clamp(0.0, most) } }
}

/// Reads the state of the world. Whatever holds a name that is gone goes with it.
pub fn world<T: DeserializeOwned>(mut v: Value) -> Result<(T, Vec<String>), String> {
    to_numbers(&mut v);
    refund(&mut v);
    let mut notes = vec![];
    loop {
        let why = match serde_json::from_value::<T>(v.clone()) { Ok(t) => return Ok((t, notes)), Err(e) => e.to_string() };
        // Every kind of name fails with the same words, from `ids!`.
        let Some(name) = why.split_once(" called \"").and_then(|(_, r)| r.split_once('"')).map(|(n, _)| n.to_string()) else { return Err(why) };
        let before = v.clone();
        if prune(&mut v, &name) || v == before { return Err(why) }
        notes.push(format!("{name} is gone from the content, and what named it from the world"));
    }
}

/// Reads what lies on the ground for somebody. `None` when the thing or the map is gone.
pub fn lying(v: Value) -> Option<Lying> {
    let (mut l, _) = world::<Lying>(v).ok()?;
    econ::make::trim(&mut l.thing);
    l.thing.count = l.thing.count.min(l.thing.item.get().stack.max(1));
    (l.thing.count > 0).then_some(l)
}

/// Reads what is known of a hand. Work that names something gone is over.
pub fn log(data: &str) -> Option<Log> {
    let v: Value = serde_json::from_str(data).ok()?;
    let orders = v["shift"]["plan"]["orders"].as_array().map_or(0, Vec::len);
    let (mut log, _) = world::<Log>(v).ok()?;
    if log.shift.as_ref().is_some_and(|s| s.plan.orders.len() != orders) {
        (log.shift, log.tally.stopped) = (None, Some("Something in its orders no longer exists.".into()));
    }
    Some(log)
}

/// Whoever paid in advance for a thing that is gone gets the cells back.
fn refund(v: &mut Value) {
    for stalls in v.get_mut("stalls").and_then(Value::as_array_mut).into_iter().flatten().filter_map(|s| s.get_mut(1)) {
        let owed: Vec<(String, u64)> = stalls["asks"].as_array().into_iter().flatten().filter(|a| a["thing"]["item"].as_str().is_some_and(|i| ItemId::find(i).is_none()))
            .filter_map(|a| Some((a["who"].as_str()?.to_string(), a["price"].as_u64()?.saturating_mul(a["thing"]["count"].as_u64()?)))).collect();
        for (who, cells) in owed {
            let had = stalls["boxes"][&who]["cells"].as_u64().unwrap_or(0);
            if stalls["boxes"][&who].is_null() { stalls["boxes"][&who] = json!({ "cells": 0, "things": [] }) }
            stalls["boxes"][&who]["cells"] = json!(had.saturating_add(cells));
        }
    }
}

/// Takes out the smallest element that names a thing. Says whether the parent has to do it. People may be called anything.
fn prune(v: &mut Value, name: &str) -> bool {
    let is = |v: &Value| v.as_str() == Some(name);
    match v {
        Value::Array(a) if a.iter().all(Value::is_string) => { a.retain(|c| !is(c)); false }
        Value::Array(a) => { if a.iter().any(is) { return true } a.retain_mut(|c| !prune(c, name)); false }
        Value::Object(o) => {
            let people = o.values().all(|b| b.get("things").is_some() && b.get("cells").is_some());
            if !people { o.remove(name); }
            let mut gone = false;
            for (key, c) in o.iter_mut() { if !["who", "maker", "name", "points", "owed"].contains(&key.as_str()) { gone |= is(c) || prune(c, name) } }
            gone && !people
        }
        _ => false,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Saved, World};

    fn someone() -> Character { Character::new("Wick".into(), ClassId(0), 0, first_map(), [3.0, 4.0]) }

    #[test]
    fn what_is_gone_is_dropped_with_a_note() {
        let mut v = serde_json::to_value(someone()).unwrap();
        v["bag"][3] = json!({ "item": "a_thing_of_old", "count": 2 });
        v["skills"] = json!([["an_old_trick", 3]]);
        v["bar"][1] = json!("an_old_trick");
        v["map"] = json!("a_drowned_place");
        v["trades"] = json!({ "alchemy": 40 });
        v["cells"] = json!(77);
        v["new_field_of_the_future"] = json!(1);
        v.as_object_mut().unwrap().remove("deaths");
        let (c, notes) = person(&v.to_string()).unwrap();
        assert_eq!((c.name.as_str(), c.cells, c.skill_points, c.map), ("Wick", 77, 4, first_map()));
        assert!(c.bag[3].is_none() && c.bar[1].is_none() && c.trades.is_empty() && c.skills.is_empty());
        assert_eq!(notes.len(), 3, "{notes:?}");
        assert!(notes.iter().any(|n| n.contains("a thing of old")));
    }

    #[test]
    fn a_character_comes_back_the_same() {
        let mut c = someone();
        c.xp = 12;
        c.flags.insert("cold_door".into(), 1);
        assert_eq!(person(&write(&c)).unwrap(), (c, vec![]));
    }

    #[test]
    fn a_word_that_has_a_new_name_stays_on_its_thing() {
        let mut c = someone();
        c.worn[0] = Some(Stack::new(ItemId(0), 1));
        for (old, new) in affixes().iter().flat_map(|a| a.was.iter().map(|w| (w.as_str(), a.word.as_str()))).chain([("Overwound", "Warm")]) {
            let mut v = serde_json::to_value(&c).unwrap();
            v["worn"][0]["words"] = json!([old, "a word that never was"]);
            let (back, notes) = person(&v.to_string()).unwrap();
            let [Some(word), None] = back.worn[0].as_ref().unwrap().words else { panic!("{old}: {:?}", back.worn[0]) };
            assert_eq!((affixes()[usize::from(word)].word.as_str(), notes.len()), (new, 0), "{old}");
        }
    }

    /// Every kind of number and word in a save, each in turn as something that no game writes.
    #[test]
    fn nothing_in_a_save_breaks_or_holds_the_world() {
        const NOW: u64 = 1_800_000_000;
        let map = crate::trial::field(rules::content::MapKind::Hold, 60, 60, "");
        let baton = json!({ "item": "road_baton", "count": 1, "extra": [["life", 3.0]], "words": [affixes()[0].word, null], "maker": "Wick", "wear": 3 });
        let mut c = serde_json::to_value(someone()).unwrap();
        (c["map"], c["home"], c["at"], c["bag"][30], c["worn"][0], c["stash"][0]) = (json!(map.id), json!(map.id), json!([30.0, 30.0]), baton.clone(), baton.clone(), baton.clone());
        (c["flags"]["down"], c["trades"]["foundry"], c["points"]) = (json!(4), json!(50), json!(2));
        c["skills"] = json!([[ClassId(0).get().strike, 1]]);
        c["quests"][&QuestId(0).get().id] = json!({ "On": { "step": 0, "count": 0 } });
        let mut w = value(&World::new(vec![map.clone()], None, 7, NOW).save());
        let lot = |id: u64, who: &str| json!({ "id": id, "who": who, "thing": baton, "price": 5, "until": NOW + 9000, "turned": 1, "account": 1, "since": NOW - 9000 });
        w["stalls"] = json!([[map.id, { "next": 4, "offers": [lot(1, "Wick")], "asks": [lot(2, "Dov")], "boxes": { "Wick": { "cells": 2, "things": [baton] } }, "kept": 1 }]]);
        w["town"] = json!({ "day": NOW / 86_400, "sold": [{ "account": 1, "item": "road_baton", "name": "Road baton", "by": "odile", "cells": 5 }] });
        (w["intake"]["points"], w["intake"]["owed"]) = (json!({ "Wick": 5 }), json!({ "Wick": { "cells": 5, "xp": 5 } }));
        let fellow = |n: &str| json!({ "name": n, "class": ClassId(0), "level": 3, "map": map.id, "at": [30.0, 30.0] });
        w["crews"] = json!([{ "all": [fellow("Wick"), fellow("Dov")] }]);
        let whole = json!({ "person": c, "world": w, "lies": { "map": map.id, "at": [30.0, 30.0], "thing": baton, "left": 60.0 } });

        fn leaves(v: &Value, at: &str, kind: &str, out: &mut std::collections::BTreeMap<String, String>) {
            match v {
                Value::Array(a) => for (i, c) in a.iter().enumerate() { leaves(c, &format!("{at}/{i}"), &format!("{kind}/*"), out) },
                Value::Object(o) => for (k, c) in o { leaves(c, &format!("{at}/{k}"), &format!("{kind}/{k}"), out) },
                Value::Null | Value::Bool(_) => {}
                _ => { out.entry(kind.into()).or_insert(at.into()); }
            }
        }
        let live = |v: &Value| {
            let lies = lying(v["lies"].clone());
            let Ok((c, _)) = somebody(v["person"].clone()) else { return };
            let saved = world::<Saved>(v["world"].clone()).ok().map(|s| s.0);
            let mut w = World::new(vec![map.clone()], saved, 7, NOW);
            w.away(NOW - 90_000, NOW);
            let key = w.enter(c, crate::Hand::Person);
            w.account(key, 1);
            w.lay_out(key, lies.into_iter().collect());
            for i in 0..21 { w.step(NOW + i) }
            w.eleven();
            assert!(world::<Saved>(value(&w.save())).is_ok_and(|s| s.1.is_empty()), "the world can be read again");
            for l in w.lift(key) { assert_eq!(lying(value(&l)), Some(l)) }
            let mut c = w.leave(key).unwrap();
            c.played = 0;
            assert_eq!(somebody(value(&c)).unwrap(), (c, vec![]), "and so can the person");
        };
        live(&whole);
        let mut places = Default::default();
        leaves(&whole, "", "", &mut places);
        assert!(places.len() > 80, "{}", places.len());
        let numbers = [json!(0), json!(-1), json!(0.5), json!(255), json!(65535), json!(u32::MAX), json!(i64::MIN), json!(u64::MAX), json!(1e30), json!(-1e30), json!(1e300)];
        let words = [json!(""), json!("\u{202e}x\n<b>".repeat(2000)), json!("__proto__")];
        let (say, hear) = std::sync::mpsc::channel();
        std::thread::scope(|s| {
            s.spawn(|| { let say = say; for (kind, at) in &places {
                for odd in if whole.pointer(at).unwrap().is_number() { &numbers[..] } else { &words[..] } {
                    let mut v = whole.clone();
                    *v.pointer_mut(at).unwrap() = odd.clone();
                    say.send(format!("{kind} = {}", odd.to_string().chars().take(30).collect::<String>())).unwrap();
                    live(&v);
                }
            } });
            let mut last = String::new();
            loop {
                match hear.recv_timeout(std::time::Duration::from_secs(60)) {
                    Ok(now) => last = now,
                    Err(std::sync::mpsc::RecvTimeoutError::Timeout) => { eprintln!("held for ever: {last}"); std::process::exit(1) }
                    Err(_) => return eprintln!("the last one: {last}"),
                }
            }
        });
    }

    /// The server reads its people through this too.
    #[test]
    fn a_thing_with_impossible_words_harms_nobody() {
        let whole = numbers::sheet(&someone());
        for stat in ["life", "grit", "wit", "charge", "carry", "move_speed", "damage"] {
            for n in [-1e6, 1e6, 1e300, -1e300] {
                let mut v = serde_json::to_value(someone()).unwrap();
                v["worn"][1] = json!({ "item": "road_baton", "count": 1, "extra": [[stat, n]] });
                let (c, notes) = person(&v.to_string()).unwrap();
                let sheet = numbers::sheet(&c);
                assert!(notes.is_empty() && Stat::ALL.iter().all(|s| sheet.get(*s).is_finite()) && sheet.get(Stat::Life) >= 1.0 && sheet.get(Stat::Life) < whole.get(Stat::Life) + 500.0, "{stat} {n}");
            }
        }
        // Without the limits of a save there is still somebody who can stand.
        let mut c = someone();
        c.worn[1] = Some(Stack { extra: vec![rules::content::Bonus(Stat::Grit, f32::NEG_INFINITY), rules::content::Bonus(Stat::Life, f32::INFINITY)], ..Stack::new(ItemId(0), 1) });
        assert_eq!(numbers::sheet(&c).get(Stat::Life), 1.0);
        // Too much on one pile is spread, and nobody is robbed.
        let salt = ItemId::all().find(|i| i.get().stack >= 10 && c.holds(*i) == 0).unwrap();
        let mut v = serde_json::to_value(someone()).unwrap();
        v["bag"][20] = json!({ "item": salt, "count": salt.get().stack * 2 + 1 });
        assert_eq!(person(&v.to_string()).unwrap().0.holds(salt), u32::from(salt.get().stack) * 2 + 1);
    }

    #[test]
    fn a_field_that_makes_no_sense_starts_over() {
        let mut v = serde_json::to_value(someone()).unwrap();
        v["life"] = Value::Null;
        v["bag"] = json!("nothing");
        let (c, notes) = person(&v.to_string()).unwrap();
        assert!(c.life > 0.0 && c.bag.len() == BAG);
        assert!(notes.iter().any(|n| n.contains("life")), "{notes:?}");
        v["class"] = json!("astronaut");
        assert!(person(&v.to_string()).is_err());
    }

    #[test]
    fn the_world_loses_only_what_named_something_gone() {
        #[derive(serde::Deserialize, Debug)]
        struct Offer { id: u64, #[allow(dead_code)] thing: Thing }
        #[derive(serde::Deserialize, Debug)]
        struct Thing { #[allow(dead_code)] of: MapId }
        #[derive(serde::Deserialize, Debug)]
        struct Saved { offers: Vec<Offer>, stock: std::collections::BTreeMap<MapId, u32>, needs: Vec<(MapId, u32)>, seen: Vec<MapId> }
        let here = first_map().get().id.clone();
        let v = json!({ "offers": [{ "id": 1, "thing": { "of": "gone" } }, { "id": 2, "thing": { "of": here } }], "stock": { "gone": 1, here.clone(): 2 }, "needs": [["gone", 4], [here, 5]], "seen": ["gone", here] });
        let (s, notes) = world::<Saved>(v).unwrap();
        assert_eq!((s.offers.len(), s.offers[0].id, s.stock.len(), s.needs.len(), s.seen.len(), notes.len()), (1, 2, 1, 1, 1, 1));
        assert!(world::<Saved>(json!({ "offers": 3 })).is_err());
    }

    #[test]
    fn stalls_give_back_what_was_paid_for_a_thing_that_is_gone() {
        let here = first_map().get().id.clone();
        let salt = ItemId::all().next().unwrap().get().id.clone();
        let lot = |id: u64, who: &str, item: &str| json!({ "id": id, "who": who, "thing": { "item": item, "count": 3 }, "price": 5, "until": 9 });
        let v = json!({ "clock": 7.5, "stalls": [[here, { "next": 4, "offers": [lot(1, "moonstone", &salt), lot(2, "Dov", "moonstone")], "asks": [lot(3, "Wick", "moonstone")], "boxes": { "moonstone": { "cells": 2, "things": [] } }, "kept": 1 }]] });
        let (s, notes) = world::<crate::Saved>(v).unwrap();
        let back = serde_json::to_value(&s).unwrap()["stalls"][0][1].clone();
        assert_eq!((s.clock, notes.len(), back["offers"].as_array().unwrap().len(), back["asks"].as_array().unwrap().len()), (7.5, 1, 1, 0));
        assert_eq!((&back["offers"][0]["who"], &back["boxes"]["moonstone"]["cells"], &back["boxes"]["Wick"]["cells"]), (&json!("moonstone"), &json!(2), &json!(15)));
    }

    #[test]
    fn exchanges_and_the_intake_keep_all_but_a_thing_that_is_gone() {
        use ::econ::{intake::Intake, market::Exchange};
        let exchanges: Vec<Exchange> = MapId::all().filter_map(Exchange::open).collect();
        let before = crate::Saved { clock: 7.5, exchanges, stalls: vec![], intake: Some(Intake::first()), crews: vec![], town: Default::default() };
        let mut v = serde_json::to_value(&before).unwrap();
        v["exchanges"][0]["shelves"][1]["item"] = json!("moonstone");
        v["intake"]["needs"][0]["item"] = json!("moonstone");
        // Someone may be called like a thing.
        v["intake"]["points"] = json!({ "moonstone": 40, "Wick": 3 });
        let (after, notes) = world::<crate::Saved>(v).unwrap();
        let (mut shelves, mut needs) = (before.exchanges[0].shelves.clone(), before.intake.unwrap().needs);
        shelves.remove(1);
        needs.remove(0);
        let intake = after.intake.unwrap();
        assert_eq!((after.clock, notes.len(), after.exchanges.len()), (7.5, 1, before.exchanges.len()));
        assert_eq!((&after.exchanges[0].shelves, &after.exchanges[1..], &intake.needs), (&shelves, &before.exchanges[1..], &needs));
        assert_eq!((intake.points.get("moonstone"), intake.points.get("Wick")), (Some(&40), Some(&3)));
    }
}

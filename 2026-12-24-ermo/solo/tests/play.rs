//! The whole game through its messages, on the real maps.

mod common;
use common::{DAWN, Player, hello, maps};
use rules::content::{ClassId, ItemId, MapId};
use rules::person::{Progress, Stack};
use rules::wire::{Down, Place, Stalls, Up};
use serde_json::{Value, json};
use ermo_solo::Solo;

fn make(p: &mut Player, name: &str, class: &str) { p.tell(Up::Make { name: name.into(), class: ClassId::of(class), body: 0 }) }
fn names(p: &Player) -> Vec<&str> { p.people.iter().map(|p| p.name.as_str()).collect() }
/// A save after a change by hand.
fn changed(saved: &str, f: impl FnOnce(&mut Value)) -> String { let mut v = serde_json::from_str(saved).unwrap(); f(&mut v); v.to_string() }
fn refused(p: &mut Player, up: Up) -> String { p.refused.clear(); p.tell(up); assert_eq!(p.refused.len(), 1); p.refused.remove(0) }
/// A game with one person who stands somewhere and carries something.
fn someone(map: &str, at: [f32; 2], bag: Vec<Stack>) -> String {
    let mut p = Player::new(maps(), None);
    make(&mut p, "Sorrel", "outrider");
    let bag: Vec<Value> = bag.iter().map(|s| serde_json::to_value(s).unwrap()).collect();
    changed(&p.solo.save(), |v| { let c = &mut v["people"][0]["person"]; (c["map"], c["at"], c["home"]) = (json!(map), json!(at), json!("halfway")); for (i, s) in bag.into_iter().enumerate() { c["bag"][i] = s } })
}
#[test]
fn a_whole_visit() {
    let mut p = Player::new(maps(), None);
    assert!(p.people.is_empty() && p.refused.is_empty());
    make(&mut p, "  Sorrel ", "outrider");
    assert_eq!((names(&p), p.people[0].map), (vec!["Sorrel"], MapId::of("halfway")));
    p.enter("Sorrel");
    p.wait(1.0);
    let start = p.at();
    assert!(p.go([start[0] + 4.0, start[1] + 2.0], 0.5, 10) && rules::dist(p.at()[0], p.at()[1], start[0], start[1]) > 3.0);

    // Lays something down and takes it up again.
    let (i, item) = p.c().bag.iter().enumerate().find_map(|(i, s)| Some((i, s.as_ref()?.item))).unwrap();
    let had = p.holds(item);
    p.tell(Up::Drop { at: Place::Bag(i as u8), count: 1 });
    p.wait(0.5);
    assert_eq!(p.holds(item), had - 1);
    let who = p.seen.values().find(|s| matches!(s.intro.as_deref(), Some(rules::wire::Intro::Loot { item: Some(l), .. }) if *l == item)).expect("it lies there").id;
    p.tell(Up::Touch { who });
    p.wait(0.5);
    assert_eq!(p.holds(item), had);

    let at = p.at();
    p.tell(Up::Leave);
    assert!(p.me.is_none() && names(&p) == ["Sorrel"]);
    p.wait(1.0);
    assert!(p.solo.take().is_empty(), "nobody plays, nobody hears");
    p.tell(Up::Enter { name: " SORREL".into() });
    p.wait(0.2);
    assert!(rules::dist(p.at()[0], p.at()[1], at[0], at[1]) < 0.5 && p.holds(item) == had, "{:?} {at:?}, {} of {had}", p.at(), p.holds(item));
    // The line is opened anew in the middle of the game.
    p.tell(hello());
    assert!(p.me.is_none() && names(&p) == ["Sorrel"]);
    p.tell(Up::Forget { name: "Sorrel".into() });
    assert!(p.people.is_empty() && p.refused.is_empty());
}

#[test]
fn three_people_and_no_fourth() {
    let mut p = Player::new(maps(), None);
    for n in ["Sorrel", "Tansy", "Juno"] { make(&mut p, n, "breaker"); }
    assert_eq!(names(&p), ["Sorrel", "Tansy", "Juno"]);
    let class = ClassId::of("breaker");
    let new = |name: &str| Up::Make { name: name.into(), class, body: 0 };
    assert_eq!(refused(&mut p, new("Reed")), "There is room for 3 people");
    p.tell(Up::Forget { name: "tansy".into() });
    assert_eq!(names(&p), ["Sorrel", "Juno"]);
    for (up, why) in [
        (new("SORREL"), "already goes by"), (new("x"), "2 to 16"), (new("Joss"), "in the valley"), (Up::Make { name: "Reed".into(), class, body: 200 }, "looks like that"),
        (Up::Make { name: "Reed".into(), class: ClassId::of("porter"), body: 0 }, "need a server"), (Up::Enter { name: "Tansy".into() }, "Nobody of yours"), (Up::Forget { name: "Tansy".into() }, "Nobody of yours"),
        (Up::Login { name: "Reed".into(), pass: "a long night".into() }, "no accounts"), (Up::Register { name: "Reed".into(), pass: "a long night".into() }, "no accounts"), (Up::Logout, "no accounts"),
        (Up::AgentKey, "need a server"), (Up::Rest { name: "Reed".into() }, "need a server"), (Up::Pass { to: "Juno".into(), at: Place::Bag(0), count: 1 }, "Enter the world"),
    ] { let said = refused(&mut p, up.clone()); assert!(said.contains(why), "{up:?}: {said}") }
    // Messages of the game before anybody plays do nothing.
    p.tell(Up::Sort);
    assert!(p.refused.is_empty() && p.notes.is_empty());
}

#[test]
fn things_go_from_one_person_to_another_at_the_lockers() {
    let mut p = Player::new(maps(), None);
    for n in ["Sorrel", "Tansy"] { make(&mut p, n, "breaker"); }
    p.enter("Sorrel");
    let (i, thing) = p.c().bag.iter().enumerate().find_map(|(i, s)| Some((i, s.clone()?))).unwrap();
    let pass = |to: &str| Up::Pass { to: to.into(), at: Place::Bag(i as u8), count: 1 };
    p.tell(pass("Tansy"));
    assert!(p.notes.last().unwrap().contains("lockers"));
    p.open_desk("petra", "Open mine.");
    for to in ["Reed", "Sorrel"] { p.notes.clear(); p.tell(pass(to)); assert_eq!(p.notes.len(), 1, "{to}"); }
    let had = p.holds(thing.item);
    p.tell(pass("tansy"));
    p.wait(0.5);
    assert_eq!(p.holds(thing.item), had - 1);
    p.reload();
    p.tell(Up::Leave);
    p.enter("Tansy");
    assert_eq!(p.c().stash.iter().flatten().filter(|s| s.item == thing.item).map(|s| s.count).sum::<u16>(), 1);
}

#[test]
fn a_save_comes_back_the_same_to_the_last_byte() {
    let mut p = Player::new(maps(), None);
    for n in ["Sorrel", "Tansy"] { make(&mut p, n, "medic"); }
    p.enter("Tansy");
    for _ in 0..90 { p.play(); if p.ticks > 90 * rules::TICKS { break } }
    let saved = p.solo.save();
    let mut again = Solo::new(maps(), Some(&saved), 99, p.now).unwrap();
    assert_eq!(again.save(), saved);
    assert_eq!(Solo::people(&saved).unwrap().0, { again.tell(hello()); let Some(Down::Open { people, .. }) = again.take().pop() else { panic!() }; people });
}

#[test]
fn a_save_with_an_unknown_item_opens_with_a_note() {
    rules::content();
    let rag = ItemId::of("rag");
    let saved = changed(&someone("halfway", [60.0, 60.0], vec![Stack::new(rag, 4), Stack::new(rag, 3)]), |v| {
        v["people"][0]["person"]["bag"][1]["item"] = json!("moonstone");
        v["world"]["exchanges"][0]["shelves"][0]["item"] = json!("moonstone");
    });
    // The note waits until somebody reads it, also over saves in which nobody plays.
    let mut p = Player::new(maps(), Some(&Solo::new(maps(), Some(&saved), 1, DAWN).unwrap().save()));
    p.enter("Sorrel");
    assert_eq!(p.holds(rag), 4);
    p.wait(1.0);
    assert!(p.notes.iter().any(|n| n == "moonstone is no longer made. Yours is gone") && p.notes.iter().any(|n| n.starts_with("Some things are no longer made")), "{:?}", p.notes);
    p.notes.clear();
    p.reload();
    p.wait(1.0);
    assert!(!p.notes.iter().any(|n| n.contains("no longer made")), "told once: {:?}", p.notes);
}

#[test]
fn what_cannot_be_read_is_kept_or_refused() {
    let saved = someone("halfway", [60.0, 60.0], vec![]);
    let refuse = |s: &str| { let why = Solo::new(maps(), Some(s), 1, DAWN).err().unwrap(); assert_eq!(Solo::people(s).err(), Some(why.clone())); why };
    assert!(refuse(&changed(&saved, |v| v["ermo"] = json!(2))).contains("newer version"));
    for s in ["", "{}", "[1,2]", &saved[..saved.len() / 2], &changed(&saved, |v| v["people"] = json!(3))] { assert!(refuse(s).contains("damaged")) }
    let mut some = maps();
    some.pop();
    assert!(Solo::new(some, None, 1, DAWN).err().unwrap().contains("missing"));

    // Somebody of a class that is gone, and a world that makes no sense: both stay in the save.
    let odd = changed(&saved, |v| { v["people"][0]["person"]["class"] = json!("astronaut"); v["world"]["exchanges"] = json!("none") });
    let mut s = Solo::new(maps(), Some(&odd), 1, DAWN).unwrap();
    assert_eq!(Solo::people(&odd).unwrap(), (vec![], 1), "one cannot be read, and the world is not a person");
    let kept = Solo::new(maps(), Some(&s.save()), 1, DAWN).unwrap().save();
    assert_eq!(Solo::people(&kept).unwrap(), (vec![], 1));
    assert!(kept.contains("astronaut") && kept.contains("\"exchanges\":\"none\""));
    let back = changed(&kept, |v| for a in v["aside"].as_array_mut().unwrap() { if a["person"].is_object() { a["person"]["class"] = json!("outrider") } });
    let (people, lost) = Solo::people(&back).unwrap();
    assert_eq!((people[0].name.as_str(), lost), ("Sorrel", 0));
}

/// Runs in a thread of its own, so that a loop without an end is a fault and not a wait.
fn in_time<T: Send + 'static>(what: String, job: impl FnOnce() -> T + Send + 'static) -> T {
    let (say, hear) = std::sync::mpsc::channel();
    std::thread::spawn(move || say.send(job()));
    hear.recv_timeout(std::time::Duration::from_secs(60)).unwrap_or_else(|e| panic!("{what}: {e}"))
}

#[test]
fn no_number_in_a_save_holds_the_page_or_breaks_it() {
    let saved = someone("halfway", [60.0, 60.0], vec![]);
    let worn = |stat: &str| json!({ "item": "road_baton", "count": 1, "extra": [[stat, -1_000_000]] });
    let mut all: Vec<(&str, Value)> = ["life", "grit", "wit", "charge"].iter().map(|s| ("/people/0/person/worn/0", worn(s))).collect();
    all.extend([("/world/exchanges/0/clock", json!(1e30)), ("/world/exchanges/0/clock", json!(1e300)), ("/world/clock", json!(1e300)), ("/world/clock", json!(-1e300)), ("/when", json!(0)), ("/when", json!(u64::MAX)), ("/people/0/person/life", json!(1e300)), ("/people/0/person/at", json!([1e30, -1e30]))]);
    for (at, odd) in all {
        let bad = changed(&saved, |v| *v.pointer_mut(at).unwrap() = odd.clone());
        let what = format!("{at} = {odd}");
        in_time(what.clone(), move || {
            let mut p = Player::new(maps(), Some(&bad));
            p.enter("Sorrel");
            p.wait(2.0);
            assert!(p.body.life >= 0.0 && p.body.life.is_finite(), "{what}");
            let mut p = Player::new(maps(), Some(&p.solo.save()));
            p.enter("Sorrel");
            p.wait(1.0);
            assert!(!p.notes.iter().any(|n| n.contains("could not be read") || n.contains("start over")), "{what}: {:?}", p.notes);
        });
    }
}

#[test]
fn no_time_holds_the_page() {
    let saved = someone("halfway", [60.0, 60.0], vec![]);
    for (then, now) in [(DAWN, 0), (0, DAWN), (DAWN, u64::MAX), (u64::MAX, 0), (u64::MAX, u64::MAX)] {
        let saved = saved.clone();
        in_time(format!("{then} to {now}"), move || {
            let mut s = Solo::new(maps(), Some(&saved), 1, then).unwrap();
            for t in [then, now, now.saturating_add(20), then, now] { s.step(t) }
            Solo::new(maps(), Some(&s.save()), 1, now).unwrap().step(then);
        });
    }
}

#[test]
fn names_that_break_the_rules_are_made_to_fit() {
    let wrong = ["", "Sorrel", " sorrel", "\u{202e}<b>Tansy</b>", "a name that goes on for ever and ever", "!", "SORREL", "a name that goes on, too"];
    let one: Value = serde_json::from_str(&someone("halfway", [60.0, 60.0], vec![])).unwrap();
    let saved = changed(&one.to_string(), |v| v["people"] = wrong.iter().map(|n| { let mut p = v["people"][0].clone(); p["person"]["name"] = json!(n); p }).collect());
    let mut p = Player::new(maps(), Some(&saved));
    let all: Vec<String> = names(&p).iter().map(|n| n.to_string()).collect();
    assert_eq!(all, ["Outrider", "Sorrel", "sorrel 2", "bTansyb", "a name that goes", "Outrider 2", "SORREL 3", "a name that go 2"]);
    assert_eq!(Solo::people(&saved).unwrap().0.iter().map(|p| &p.name).collect::<Vec<_>>(), all.iter().collect::<Vec<_>>());
    for (n, was) in all.iter().zip(wrong) {
        p.notes.clear();
        p.enter(n);
        p.wait(0.5);
        assert_eq!(p.notes.iter().any(|t| *t == format!("The name in the save could not stay. You go by {n} now")), n != was, "{n}: {:?}", p.notes);
        p.tell(Up::Leave);
    }
    for n in &all { p.tell(Up::Forget { name: n.clone() }) }
    assert!(p.people.is_empty() && p.refused.is_empty(), "{:?}", p.refused);
}

#[test]
fn what_one_dropped_by_falling_lies_there_after_a_reload() {
    rules::content();
    let ore = ItemId::all().find(|i| i.get().kind == rules::content::ItemKind::Material && i.get().stack >= 10 && !i.get().bound).unwrap();
    let verge = MapId::of("verge");
    let grave = { let mut p = Player::new(maps(), Some(&someone("halfway", [60.0, 60.0], vec![]))); p.enter("Sorrel"); assert!(p.cross(verge)); p.wait(0.5); p.at() };
    let down = changed(&someone("verge", grave, vec![]), |v| { let c = &mut v["people"][0]["person"]; (c["life"], c["flags"]["down"], c["attributes"]) = (json!(0.0), json!(5), json!([300, 60, 300, 10])); c["bag"][9] = json!({ "item": ore, "count": 10 }) });
    let mut p = Player::new(maps(), Some(&down));
    p.enter("Sorrel");
    p.wait(0.5);
    p.tell(Up::GiveUp);
    p.wait(1.0);
    let left = p.holds(ore);
    assert!(p.map == MapId::of("halfway") && (1..10).contains(&left) && p.notes.iter().any(|n| n.ends_with("What you dropped is still out there.")), "{left}: {:?}", p.notes);
    // Over a reload, over somebody else who plays, and over a save while nobody does.
    make(&mut p, "Tansy", "medic");
    p.reload();
    p.tell(Up::Leave);
    p.enter("Tansy");
    p.reload();
    p.tell(Up::Leave);
    let lost = changed(&p.solo.save(), |v| v["people"][0]["lies"][0]["thing"]["item"] = json!("moonstone"));
    let mut p = Player::new(maps(), Some(&p.solo.save()));
    p.enter("Sorrel");
    assert!(p.cross(verge));
    for _ in 0..3 {
        p.go(grave, 1.5, 60);
        p.wait(0.2);
        let Some(who) = p.seen.values().find(|s| matches!(s.intro.as_deref(), Some(rules::wire::Intro::Loot { item: Some(i), .. }) if *i == ore)).map(|s| s.id) else { break };
        p.tell(Up::Touch { who });
        p.wait(0.5);
    }
    assert_eq!(p.holds(ore), 10, "every piece is back, once");
    let lies = |p: &mut Player| serde_json::from_str::<Value>(&p.solo.save()).unwrap()["people"][0]["lies"].as_array().unwrap().len();
    assert_eq!(lies(&mut p), 0);
    // It stays for twenty minutes of the world.
    let mut p = Player::new(maps(), Some(&down));
    p.enter("Sorrel");
    p.tell(Up::GiveUp);
    p.wait(2.0);
    let far = changed(&p.solo.save(), |v| v["people"][0]["lies"][0]["left"] = json!(3.0));
    let mut p = Player::new(maps(), Some(&far));
    p.enter("Sorrel");
    assert_eq!(lies(&mut p), 1);
    p.cross(verge);
    p.wait(5.0);
    assert_eq!(lies(&mut p), 0);
    // What is no longer made is told.
    let mut p = Player::new(maps(), Some(&lost));
    p.enter("Sorrel");
    p.wait(0.5);
    assert!(p.notes.iter().any(|n| n == "Some of what you dropped is no longer made. It is gone"), "{:?}", p.notes);
}

#[test]
fn a_client_may_write_a_key_of_its_own() {
    let saved = someone("halfway", [60.0, 60.0], vec![]);
    let marked = saved.replacen('{', "{\"release\":7,", 1);
    assert_eq!(Solo::people(&marked), Solo::people(&saved));
    assert_eq!(Solo::new(maps(), Some(&marked), 1, DAWN).unwrap().save(), saved);
}

#[test]
fn trade_goes_on_while_nobody_is_there() {
    rules::content();
    let made = Stack { maker: Some("Sorrel".into()), ..Stack::new(ItemId::of("road_baton"), 1) };
    let price = econ::market::usual(&made);
    let mut p = Player::new(maps(), Some(&someone("halfway", [60.0, 60.0], vec![made.clone(), made])));
    p.enter("Sorrel");
    p.wait(1.0);
    p.open_desk("odile", "The stalls.");
    for i in 0..2 { p.tell(Up::Stalls(Stalls::Offer { at: Place::Bag(i), count: 1, price })) }
    p.wait(1.0);
    let waits = |p: &Player| p.notes.iter().find(|n| n.contains(" for you at the stalls of Halfway")).cloned();
    // A minute without a step is no time. An hour is: the town buys one of a kind on each day.
    for (hours, sold) in [(2, 1), (30, 2)] {
        p.notes.clear();
        p.now = DAWN + hours * 3600;
        p.reload();
        p.wait(1.0);
        let cells: u64 = waits(&p).expect("somebody bought it").split(' ').next().unwrap().parse().unwrap();
        let one = u64::from(price) - u64::from(price) * 40 / 1000;
        assert!(cells.abs_diff(one * sold) <= sold, "{cells} cells for {sold} at {price}");
    }
}

#[test]
fn prices_come_back_while_nobody_is_there() {
    let stock = |s: &str| serde_json::from_str::<Value>(s).unwrap()["world"]["exchanges"][0]["shelves"][0]["stock"].as_u64().unwrap();
    let saved = someone("halfway", [60.0, 60.0], vec![]);
    let usual = stock(&saved);
    let full = changed(&saved, |v| v["world"]["exchanges"][0]["shelves"][0]["stock"] = json!(usual * 3));
    let after = |hours: u64| stock(&Solo::new(maps(), Some(&full), 1, DAWN + hours * 3600).unwrap().save());
    assert_eq!(after(0), usual * 3);
    assert!(after(1) < usual * 3 && after(1) > usual && after(24).abs_diff(usual) <= 1, "{usual}: {} after an hour, {} after a day", after(1), after(24));
    // The same with the page open and hidden.
    let mut s = Solo::new(maps(), Some(&full), 1, DAWN).unwrap();
    s.step(DAWN + 86_400);
    assert!(stock(&s.save()).abs_diff(usual) <= 1);
}

/// Ten minutes of the story, or `MINUTES` of it, with a save every ten seconds and a new page every other minute.
#[test]
fn ten_minutes_of_the_story_with_saves_in_between() {
    let mut p = Player::new(maps(), None);
    make(&mut p, "Sorrel", "outrider");
    p.enter("Sorrel");
    let (mut saves, mut pages, mut most) = (0, 0, 0);
    let minutes: u32 = std::env::var("MINUTES").map_or(10, |m| m.parse().unwrap());
    while p.ticks < minutes * 60 * rules::TICKS {
        p.play();
        if p.ticks / 200 > saves { saves = p.ticks / 200; let s = p.solo.save(); most = most.max(s.len()); assert_eq!(Solo::people(&s).unwrap().0.len(), 1) }
        if p.ticks / 2400 > pages {
            pages = p.ticks / 2400;
            let before = p.c().clone();
            p.reload();
            let c = p.c();
            assert_eq!((&c.quests, c.cells, &c.bag, &c.worn, c.level, c.xp, &c.flags), (&before.quests, before.cells, &before.bag, &before.worn, before.level, before.xp, &before.flags));
        }
    }
    let done: Vec<&str> = p.c().quests.iter().filter(|q| matches!(q.1, Progress::Done { .. })).map(|q| q.0.get().id.as_str()).collect();
    println!("{pages} pages, saves of {most} bytes, level {}, {} falls, done: {done:?}", p.c().level, p.c().deaths);
    assert!(["p1_lift", "p2_lawns", "p3_shoe", "p4_cold", "p5_dark"].iter().all(|q| done.contains(q)), "the prologue is over by then: {done:?}, {:?}", p.c().quests);
}

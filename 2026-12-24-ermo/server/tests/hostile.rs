//! What a stranger may send: noise, wrong numbers, too much of it. And a server that is killed.

mod common;
use common::{Client, Mcp, Room, Server, with_key};
use rules::content::{ClassId, Desk, ItemId, MapId, QuestId, RecipeId, SkillId, Slot};
use rules::numbers::{BAG, STASH};
use rules::person::Stack;
use rules::wire::{Channel, Crew, Down, Eid, Place, Stalls, Up, VERSION, pack};
use rules::{Character, Map, content};
use serde_json::{Value, json};
use std::path::Path;
use std::time::{Duration, Instant};
use tungstenite::Message;
use world::{Hand, Key, World};

struct Dice(u64);
impl Dice {
    fn next(&mut self) -> u64 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; self.0 }
    fn below(&mut self, n: usize) -> usize { (self.next() >> 11) as usize % n.max(1) }
    fn one<T: Copy>(&mut self, of: &[T]) -> T { of[self.below(of.len())] }
    fn count(&mut self) -> u16 { let n = self.below(12) as u16; self.one(&[0, 1, 1, 2, n, n, 99, 1000, u16::MAX]) }
    fn price(&mut self) -> u32 { let n = self.below(60) as u32; self.one(&[0, 1, n, n, n, 65_537, u32::MAX / 2, u32::MAX]) }
    fn number(&mut self, near: f32) -> f32 { let by = self.below(400) as f32 / 20.0 - 10.0; self.one(&[near + by, near + by, near + by, 0.0, -1.0, 1e4, f32::MAX, f32::MIN_POSITIVE, f32::NAN, f32::INFINITY, f32::NEG_INFINITY]) }
    fn place(&mut self) -> Place { let (b, s, n) = (self.below(BAG + 3) as u8, self.below(STASH + 3) as u8, self.next() as u8); let worn = self.one(Slot::ALL); self.one(&[Place::Bag(b), Place::Bag(b), Place::Worn(worn), Place::Stash(s), Place::Bag(n), Place::Stash(n)]) }
    fn words(&mut self) -> String { self.one(&["", " ", "Wren 1", "wren 2", "nobody", "\u{202e}\u{0}\n\t", "«»", "' OR 1=1 --", "🧊🧊🧊🧊🧊🧊🧊🧊🧊🧊🧊🧊🧊🧊🧊🧊🧊🧊🧊", "İİİİİİİİİİİİİİİİİİ"]).into() }
    fn id<T>(&mut self, make: fn(u16) -> T, n: usize) -> T { make(self.below(n) as u16) }

    /// Anything that somebody who is in the world could send.
    fn up(&mut self, at: [f32; 2], seen: &[Eid]) -> Up {
        let c = content();
        let who = if seen.is_empty() || self.below(8) == 0 { self.next() as u32 } else { self.one(seen) };
        let item = self.id(ItemId, c.items.len());
        let (x, y) = (self.number(at[0]), self.number(at[1]));
        match self.below(40) {
            0..=2 => Up::Step { seq: self.next() as u32, dx: self.next() as i8, dy: self.next() as i8 },
            3 => Up::Face { x, y },
            4 | 5 => Up::Do { skill: self.id(SkillId, c.skills.len()), x, y, target: (self.below(3) > 0).then_some(who) },
            6 => self.one(&[Up::Stop, Up::GiveUp, Up::Sort, Up::Halt, Up::Respec, Up::Close].each_ref()).clone(),
            7..=11 => Up::Touch { who },
            12 => Up::Say { on: self.one(&[Channel::Near, Channel::Hold, Channel::Crew, Channel::World]), text: self.words() },
            13 => Up::Learn { skill: self.id(SkillId, c.skills.len()) },
            14 => Up::Raise { attribute: self.next() as u8 % 6 },
            15 => { let skill = self.id(SkillId, c.skills.len()); Up::Bar { at: self.next() as u8 % 12, skill: (self.below(3) > 0).then_some(skill) } }
            16..=18 => Up::Move { from: self.place(), to: self.place(), count: self.count() },
            19 | 20 => Up::Use { at: self.place() },
            21 => Up::Drop { at: self.place(), count: self.count() },
            22 => Up::Craft { recipe: self.id(RecipeId, c.recipes.len()), count: self.count() },
            23..=27 => Up::Answer { answer: self.below(7) as u8 },
            28 => Up::Buy { item, count: self.count() },
            29 => Up::Sell { at: self.place(), count: self.count() },
            30 => { let at = self.place(); Up::Mend { at: (self.below(2) > 0).then_some(at) } }
            31 | 32 => Up::Trade { item, count: self.count(), buy: self.below(2) > 0 },
            33..=35 => {
                let (at, count, price, id, page) = (self.place(), self.count(), self.price(), self.below(40) as u64, self.count());
                Up::Stalls(match self.below(8) { 0 => Stalls::Look { item: (self.below(2) > 0).then_some(item), page }, 1 => Stalls::Mine, 2 => Stalls::Offer { at, count, price }, 3 => Stalls::Ask { item, count, price }, 4 => Stalls::Buy { id, count }, 5 => Stalls::Fill { id, count }, 6 => Stalls::Cancel { id }, _ => Stalls::Collect })
            }
            36 => Up::Supply { item, count: self.count() },
            37 => { let quest = self.id(QuestId, c.quests.len()); if self.below(2) > 0 { Up::Follow { quest: Some(quest) } } else { Up::Drop_ { quest } } }
            38 => Up::Pass { to: self.words(), at: self.place(), count: self.count() },
            _ => { let name = self.words(); Up::Crew(match self.below(5) { 0 | 1 => Crew::Invite { name }, 2 => Crew::Accept, 3 => Crew::Leave, _ => Crew::Remove { name } }) }
        }
    }
}

/// Somebody with a bit of everything, beside somebody of a hold.
fn rich(dice: &mut Dice, n: usize, map: MapId, at: [f32; 2]) -> Character {
    let classes: Vec<ClassId> = ClassId::all().filter(|c| !c.get().hand).collect();
    let mut c = Character::new(format!("Wren {n}"), classes[n % classes.len()], 0, map, at);
    (c.level, c.points, c.skill_points, c.cells) = (12, 30, 12, 20_000);
    for i in 0..BAG - 8 { let item = dice.id(ItemId, content().items.len()); c.bag[i] = Some(Stack::new(item, (1 + dice.below(9) as u16).min(item.get().stack.max(1)))) }
    c
}

/// The real maps, thousands of messages of every kind, and nothing gives way.
#[test]
fn the_world_takes_anything() {
    let folder = Path::new(env!("CARGO_MANIFEST_DIR")).join("../maps/out");
    let maps: Vec<Map> = MapId::all().filter_map(|m| Map::read(&std::fs::read_to_string(folder.join(format!("{}.json", m.get().id))).ok()?).ok()).collect();
    if maps.is_empty() { return }
    let holds: Vec<(MapId, Vec<[f32; 2]>)> = maps.iter().filter(|m| m.npcs.len() > 3).map(|m| (m.id, m.npcs.iter().map(|n| [n.1, n.2 + 1.0]).collect())).collect();
    let rounds: usize = std::env::var("FUZZ").ok().and_then(|n| n.parse().ok()).unwrap_or(3000);
    let mut dice = Dice(std::env::var("SEED").ok().and_then(|n| n.parse().ok()).unwrap_or(0x2037_1224));
    let mut w = World::new(maps, None, 7, 1_800_000_000);
    let mut all: Vec<(Key, Vec<Eid>)> = vec![];
    let (mut desks, mut sent) = (Vec::<Desk>::new(), 0);
    for round in 0..rounds {
        // Somebody comes in, or goes and comes back elsewhere.
        if round % 60 == 0 {
            let (map, spots) = holds[dice.below(holds.len())].clone();
            let at = dice.one(&spots);
            if all.len() >= 12 { let (key, _) = all.remove(0); let c = w.leave(key).expect("it was there"); sound(&c); assert!(w.leave(key).is_none()) }
            let c = rich(&mut dice, round / 60, map, at);
            all.push((w.enter(c, Hand::Person), vec![]));
        }
        for (key, seen) in &all {
            let at = w.character(*key).map_or([0.0; 2], |c| c.at);
            for _ in 0..4 { let up = dice.up(at, seen); w.tell(*key, up); sent += 1 }
        }
        w.tell(dice.next() as Key, Up::Sort);
        w.step(1_800_000_000 + round as u64 / 20);
        for (key, down) in w.take() {
            let Some((_, seen)) = all.iter_mut().find(|a| a.0 == key) else { continue };
            match down {
                Down::Enter { .. } => seen.clear(),
                Down::Frame(f) => { seen.retain(|s| !f.gone.contains(s)); for s in f.seen { if !seen.contains(&s.id) { seen.push(s.id) } } }
                Down::Desk { desk, .. } if !desks.contains(&desk) => desks.push(desk),
                _ => {}
            }
        }
        if round % 100 == 0 { for (key, _) in &all { sound(w.character(*key).unwrap()) } }
    }
    println!("{sent} messages, desks {desks:?}");
    assert!(desks.len() >= 3, "it got as far as {desks:?}");
    let saved = serde_json::to_string(&w.save()).unwrap();
    let back: world::Saved = serde_json::from_str(&saved).expect("a world that can be read again");
    assert_eq!(serde_json::to_string(&back).unwrap(), saved);
}

fn sound(c: &Character) {
    assert!(c.at.iter().all(|v| v.is_finite()) && c.life.is_finite() && c.charge.is_finite(), "{c:?}");
    assert!((c.bag.len(), c.stash.len(), c.worn.len()) == (BAG, STASH, Slot::ALL.len()) && c.cells < 1 << 30, "{} cells", c.cells);
    for s in c.bag.iter().chain(&c.stash).chain(&c.worn).flatten() { assert!(s.count > 0 && s.count <= s.item.get().stack.max(1), "{} × {}", s.count, s.item.get().id) }
}

fn faults(server: &Server) -> u64 { serde_json::from_slice::<Value>(&server.get("/status", &[]).2).unwrap()["faults"].as_u64().unwrap() }

#[test]
fn noise_on_a_line_ends_the_line_and_nothing_else() {
    let room = Room::new("noise");
    let mut server = Server::start(&room);
    let mut dice = Dice(77);
    let mut good = Client::arrive(&server, "Tansy", ClassId(0));
    let ended = |c: &mut Client| { let end = Instant::now() + Duration::from_secs(8); while c.line.read().is_ok() { assert!(Instant::now() < end, "the line stays open") } };
    // Before the first word: accounts, orders and noise.
    for up in [Up::Enter { name: "Tansy".into() }, Up::AgentKey, Up::Login { name: "Tansy".into(), pass: "a long night".into() }] {
        let mut c = server.client();
        c.send(Up::Hello { version: VERSION + 1, mark: content().mark, token: None });
        assert!(c.refusal().contains("version"));
        c.send(up);
        assert!(c.refusal().contains("version"));
    }
    for n in 0..40 {
        let mut c = server.client();
        let bytes: Vec<u8> = (0..1 + dice.below(300)).map(|_| dice.next() as u8).collect();
        let _ = c.line.send(match n % 4 { 0 => Message::text("hello"), 1 => Message::binary(vec![0u8; 5000]), _ => Message::binary(bytes) });
        // What happens to make sense is only refused.
        if n % 4 < 2 { ended(&mut c) }
    }
    // Whole messages with one byte changed, from somebody who plays.
    let mut c = Client::arrive(&server, "Juno", ClassId(1));
    for n in 0..400 {
        let mut bytes = pack(&dice.up([60.0, 60.0], &[]));
        if n % 2 == 0 { let at = dice.below(bytes.len()); bytes[at] = dice.next() as u8 }
        if c.line.send(Message::binary(bytes)).is_err() || !c.line.can_write() {
            c = server.client();
            c.send(Up::Login { name: "Juno".into(), pass: "a long night".into() });
            c.people();
            c.enter("Juno");
        }
        std::thread::sleep(Duration::from_millis(9));
    }
    // Too fast.
    let mut c = server.client();
    c.register("Bracken");
    for _ in 0..200 { if c.line.send(Message::binary(pack(&Up::Leave))).is_err() { break } }
    ended(&mut c);
    good.send(Up::Say { on: Channel::Near, text: "still here".into() });
    good.until(|d| matches!(d, Down::Said { text, .. } if text == "still here").then_some(()));
    assert_eq!(faults(&server), 0);
    server.stop();
}

#[test]
fn an_agent_with_or_without_sessions_keeps_its_hand_and_its_place() {
    let room = Room::new("limits");
    let mut server = Server::start(&room);
    let (_c, key) = with_key(&server, "Sorrel");
    let mut m = Mcp::open(&server, key.clone());
    m.fine("build_hand", json!({ "name": "Marrow", "model": "porter" }));
    let bearer = format!("Bearer {key}");
    let ask = |id: u32, name: &str, arguments: Value| {
        let body = json!({ "jsonrpc": "2.0", "id": id, "method": "tools/call", "params": { "name": name, "arguments": arguments, "_meta": { "io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientInfo": { "name": "test", "version": "0" }, "io.modelcontextprotocol/clientCapabilities": {} } } });
        server.post(&[("Authorization", &bearer), ("MCP-Protocol-Version", "2026-07-28"), ("Mcp-Method", "tools/call"), ("Mcp-Name", name)], &body)
    };
    let (code, _, body) = ask(1, "use_hand", json!({ "name": "Marrow" }));
    assert!(code == 200 && body.contains("You drive Marrow now"), "{code} {body}");
    let (code, _, body) = ask(2, "inventory", json!({}));
    assert!(code == 200 && body.contains("Warm cell"), "the hand is still in use: {body}");
    let (_, _, body) = ask(3, "rest_hand", json!({}));
    assert!(body.contains("at rest"), "{body}");
    assert!(m.bad("look", json!({})).contains("Choose a hand first"), "a session has a hand of its own");

    // Wrong shapes of every tool, and numbers that no hand needs.
    m.fine("use_hand", json!({ "name": "Marrow" }));
    let tools = m.call("tools/list", json!({}));
    let mut dice = Dice(5);
    for t in tools["tools"].as_array().unwrap() {
        let name = t["name"].as_str().unwrap();
        if ["wait", "rest_hand", "use_hand"].contains(&name) { continue }
        std::thread::sleep(Duration::from_millis(120));
        let fields: Vec<&String> = t["inputSchema"]["properties"].as_object().map(|p| p.keys().collect()).unwrap_or_default();
        let mut odd = serde_json::Map::new();
        for f in fields { odd.insert(f.clone(), dice.one(&[&json!(-1), &json!(1e300), &json!("x".repeat(3000)), &json!([[]]), &json!(u32::MAX), &json!(null), &json!("«»\u{0}")]).clone()); }
        let body = json!({ "jsonrpc": "2.0", "id": 900, "method": "tools/call", "params": { "name": name, "arguments": odd } });
        let (code, _, said) = server.post(&[("Authorization", &bearer), ("Mcp-Session-Id", m.session()), ("MCP-Protocol-Version", "2025-06-18")], &body);
        assert!(code < 500 && code != 429, "{name}: {code} {said}");
    }
    // A name that a tool does not know is refused, or the hand would hunt anything.
    let body = json!({ "jsonrpc": "2.0", "id": 901, "method": "tools/call", "params": { "name": "fight", "arguments": { "creature": "stray" } } });
    let said = server.post(&[("Authorization", &bearer), ("Mcp-Session-Id", m.session()), ("MCP-Protocol-Version", "2025-06-18")], &body).2;
    assert!(said.contains("unknown field `creature`") && said.contains("`kind`"), "{said}");
    assert_eq!(server.ask("POST", "/mcp", &[("Authorization", &bearer), ("Content-Type", "application/json"), ("Accept", "application/json, text/event-stream")], &format!("{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"{}\"}}", "x".repeat(80_000))).0, 413);
    assert!(server.ask("POST", "/mcp", &[("Authorization", &bearer), ("Content-Type", "application/json"), ("Accept", "application/json, text/event-stream")], &"[".repeat(60_000)).0 < 500);

    let codes: Vec<u16> = (0..120).map(|i| ask(100 + i, "hands", json!({})).0).collect();
    assert!(codes.contains(&429) && codes[0] == 200, "{codes:?}");
    assert_eq!(faults(&server), 0);
    server.stop();
}

/// Things go from one to the other while the server is killed again and again.
#[test]
fn a_server_that_is_killed_loses_moments_and_never_half_of_a_deal() {
    let room = Room::new("killed");
    let mut dice = Dice(11);
    let mut server = Server::start(&room);
    let (c, key) = with_key(&server, "Sorrel");
    drop(c);
    let mut m = Mcp::open(&server, key.clone());
    for n in ["Marrow", "Tin"] { m.fine("build_hand", json!({ "name": n, "model": "porter" })); }
    let warm = |text: &str| -> u32 { text.lines().filter(|l| l.contains("Warm cell")).map(|l| l.split('×').nth(1).map_or(1, |n| n.trim().parse().unwrap())).sum() };
    let count = |m: &mut Mcp| -> [u32; 2] { ["Marrow", "Tin"].map(|n| { m.fine("use_hand", json!({ "name": n })); warm(&m.fine("inventory", json!({}))) }) };
    let first = count(&mut m);
    let all = first[0] + first[1];
    assert!(all > 1, "{first:?}");
    drop(m);
    for round in 0..8 {
        {
            let mut m = Mcp::open(&server, key.clone());
            let now = count(&mut m);
            assert_eq!(now[0] + now[1], all, "round {round}: {now:?}");
            let (from, to) = if now[0] > 0 && dice.below(3) > 0 || now[1] == 0 { ("Marrow", "Tin") } else { ("Tin", "Marrow") };
            m.fine("use_hand", json!({ "name": from }));
            // What lies in the stash comes back to the bag first, or there is nothing to give.
            let _ = m.tool("work", json!({ "orders": [{ "do": "fetch", "what": "warm cell" }, { "do": "hand_over", "what": "warm cell", "to": to }], "rounds": 1 }));
            std::thread::sleep(Duration::from_millis(dice.below(1500) as u64));
        }
        server.kill();
        assert!(room.0.join("ermo.sqlite").exists());
        server = Server::start(&room);
    }
    let now = count(&mut Mcp::open(&server, key));
    assert_eq!(now[0] + now[1], all, "{now:?}");
    server.stop();
}

/// A file as an older server left it: things, places and work that are gone, and a table without what came later.
#[test]
fn an_old_file_opens() {
    let room = Room::new("old");
    let mut server = Server::start(&room);
    let mut c = server.client();
    c.register("Tansy");
    c.make("Tansy", ClassId(0));
    c.make("Bracken", ClassId(1));
    server.stop();
    let db = rusqlite::Connection::open(room.0.join("ermo.sqlite")).unwrap();
    let old: String = db.query_row("SELECT data FROM characters WHERE low = 'tansy'", [], |r| r.get(0)).unwrap();
    let mut v: Value = serde_json::from_str(&old).unwrap();
    v["bag"][0] = json!({ "item": "a_thing_of_old", "count": 2 });
    v["cells"] = json!(321);
    v["map"] = json!("a_drowned_place");
    v["quests"] = json!({ "an_old_favor": { "on": { "step": 0, "count": 0 } } });
    for later in ["follows", "seen", "played", "deaths"] { v.as_object_mut().unwrap().remove(later); }
    db.execute("UPDATE characters SET data = ?1 WHERE low = 'tansy'", [v.to_string()]).unwrap();
    // Somebody of a class that is gone does not keep the others from their list.
    db.execute("UPDATE characters SET data = replace(data, '\"class\":', '\"class\":\"astronaut\",\"was\":') WHERE low = 'bracken'", []).unwrap();
    db.execute("INSERT OR REPLACE INTO world (one, data) VALUES (1, ?1)", [json!({ "clock": 12345.0, "exchanges": [], "stalls": [] }).to_string()]).unwrap();
    db.execute_batch("DROP TABLE aside; DROP TABLE names; DROP INDEX people;").unwrap();
    drop(db);

    let mut server = Server::start(&room);
    let mut c = server.client();
    c.send(Up::Login { name: "tansy".into(), pass: "a long night".into() });
    let people = c.people();
    assert_eq!(people.iter().map(|p| p.name.as_str()).collect::<Vec<_>>(), ["Tansy"]);
    c.send(Up::Enter { name: "Tansy".into() });
    let (mut me, mut notes) = (None, vec![]);
    c.within(5, |d| { match d { Down::Me(c) => me = Some(c), Down::Note { text, .. } => notes.push(text), _ => {} } (me.is_some() && notes.len() >= 3).then_some(()) });
    let me = me.unwrap();
    assert_eq!((me.cells, me.map.get().id.as_str()), (321, "halfway"));
    assert!(me.bag[0].is_none() && me.quests.is_empty());
    for lost in ["a thing of old", "a drowned place", "an old favor"] { assert!(notes.iter().any(|n| n.contains(lost)), "{lost}: {notes:?}") }
    server.stop();

    // A file that a newer server wrote is left alone.
    let db = rusqlite::Connection::open(room.0.join("ermo.sqlite")).unwrap();
    db.execute_batch("PRAGMA user_version = 99;").unwrap();
    drop(db);
    assert!(Server::refuses(&room));
}

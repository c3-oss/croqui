//! Paints every screen off screen, with made-up data, into `.build/look/ui_*.png`.
//!
//! `cargo run -p ermo-ui --example panels -- [names…] [--size 1920x1080] [--ppp 1]`

use egui::epaint::{ImageData, Primitive};
use egui::{Color32, Event, PointerButton, Pos2, Rect, TextureId, Vec2, pos2, vec2};
use ermo_ui::*;
use rules::content::{ClassId, DamageKind, Desk, Effect, ItemId, MapId, MonsterId, NodeId, NoteId, NpcId, Print, Quality, QuestId, RecipeId, SkillId, Slot, Stat, StationId, TradeId};
use rules::person::{Character, Progress, Stack};
use rules::wire::{Channel, Cling, Intake, Intro, Mate, Now, Offer, Person, Tone};
use std::collections::HashMap;
use std::path::PathBuf;
use std::sync::Arc;

fn root() -> PathBuf { PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..") }

/// A picture of the window, and the textures it is made of.
struct Raster { textures: HashMap<TextureId, (usize, usize, Vec<Color32>)> }

impl Raster {
    fn take(&mut self, d: &egui::TexturesDelta) {
        for (id, delta) in d.set.iter().flat_map(|(id, all)| all.iter().map(|d| (*id, d))) {
            let ImageData::Color(i) = &delta.image;
            let [w, h] = i.resolution();
            match delta.pos {
                None => { self.textures.insert(id, (w, h, i.pixels().to_vec())); }
                Some([x, y]) => if let Some(t) = self.textures.get_mut(&id) { for r in 0..h { let to = (y + r) * t.0 + x; t.2[to..to + w].copy_from_slice(&i.pixels()[r * w..(r + 1) * w]) } },
            }
        }
    }
    fn paint(&self, out: &mut [[f32; 3]], w: usize, h: usize, ppp: f32, prims: &[egui::ClippedPrimitive]) {
        for c in prims {
            let Primitive::Mesh(m) = &c.primitive else { continue };
            let Some((tw, th, tex)) = self.textures.get(&m.texture_id) else { eprintln!("a texture is missing: {:?}", m.texture_id); continue };
            let clip = [c.clip_rect.min.x * ppp, c.clip_rect.min.y * ppp, c.clip_rect.max.x * ppp, c.clip_rect.max.y * ppp].map(|v| v.round());
            let (cx0, cy0, cx1, cy1) = (clip[0].clamp(0.0, w as f32) as i32, clip[1].clamp(0.0, h as f32) as i32, clip[2].clamp(0.0, w as f32) as i32, clip[3].clamp(0.0, h as f32) as i32);
            for t in m.indices.as_chunks::<3>().0 {
                let v = [0, 1, 2].map(|i| m.vertices[t[i] as usize]);
                let p = v.map(|v| (v.pos.x * ppp, v.pos.y * ppp));
                let area = (p[1].0 - p[0].0) * (p[2].1 - p[0].1) - (p[2].0 - p[0].0) * (p[1].1 - p[0].1);
                if area.abs() < 1e-6 { continue }
                let xs = p.map(|q| q.0);
                let ys = p.map(|q| q.1);
                let x0 = (xs.iter().copied().fold(f32::MAX, f32::min).floor() as i32).max(cx0);
                let x1 = (xs.iter().copied().fold(f32::MIN, f32::max).ceil() as i32).min(cx1);
                let y0 = (ys.iter().copied().fold(f32::MAX, f32::min).floor() as i32).max(cy0);
                let y1 = (ys.iter().copied().fold(f32::MIN, f32::max).ceil() as i32).min(cy1);
                // Pixels on a shared edge belong to one of the two triangles.
                let own = |a: (f32, f32), b: (f32, f32)| { let (dx, dy) = if area > 0.0 { (b.0 - a.0, b.1 - a.1) } else { (a.0 - b.0, a.1 - b.1) }; dy < 0.0 || dy == 0.0 && dx > 0.0 };
                let owns = [own(p[1], p[2]), own(p[2], p[0]), own(p[0], p[1])];
                let col = v.map(|v| v.color.to_array().map(f32::from));
                for y in y0..y1 { for x in x0..x1 {
                    let q = (x as f32 + 0.5, y as f32 + 0.5);
                    let e = |a: (f32, f32), b: (f32, f32)| ((b.0 - a.0) * (q.1 - a.1) - (b.1 - a.1) * (q.0 - a.0)) / area;
                    let k = [e(p[1], p[2]), e(p[2], p[0]), e(p[0], p[1])];
                    if k.iter().zip(owns).any(|(k, own)| *k < 0.0 || *k == 0.0 && !own) { continue }
                    let u = k[0] * v[0].uv.x + k[1] * v[1].uv.x + k[2] * v[2].uv.x;
                    let s = k[0] * v[0].uv.y + k[1] * v[1].uv.y + k[2] * v[2].uv.y;
                    let (fx, fy) = ((u * *tw as f32 - 0.5).clamp(0.0, *tw as f32 - 1.0), (s * *th as f32 - 0.5).clamp(0.0, *th as f32 - 1.0));
                    let (ix, iy) = (fx as usize, fy as usize);
                    let (ax, ay) = (fx - ix as f32, fy - iy as f32);
                    let (jx, jy) = ((ix + 1).min(tw - 1), (iy + 1).min(th - 1));
                    let g = [tex[iy * tw + ix], tex[iy * tw + jx], tex[jy * tw + ix], tex[jy * tw + jx]].map(|c| c.to_array().map(f32::from));
                    let sample = |i: usize| (g[0][i] * (1.0 - ax) + g[1][i] * ax) * (1.0 - ay) + (g[2][i] * (1.0 - ax) + g[3][i] * ax) * ay;
                    let tint = |i: usize| k[0] * col[0][i] + k[1] * col[1][i] + k[2] * col[2][i];
                    let a = sample(3) * tint(3) / 65025.0;
                    let o = &mut out[y as usize * w + x as usize];
                    for i in 0..3 { o[i] = sample(i) * tint(i) / 255.0 + o[i] * (1.0 - a) }
                } }
            }
        }
    }
}

fn png(path: &std::path::Path) -> Option<(usize, usize, Vec<[f32; 3]>)> {
    let mut r = png::Decoder::new(std::io::BufReader::new(std::fs::File::open(path).ok()?)).read_info().ok()?;
    let mut b = vec![0; r.output_buffer_size()?];
    let i = r.next_frame(&mut b).ok()?;
    let n = i.color_type.samples();
    Some((i.width as usize, i.height as usize, b[..i.buffer_size()].chunks_exact(n).map(|p| [f32::from(p[0]), f32::from(p[1.min(n - 1)]), f32::from(p[2.min(n - 1)])]).collect()))
}

/// A picture of the world from `.build/look/world.png` behind the interface, or plain noise.
fn ground(w: usize, h: usize) -> Vec<[f32; 3]> {
    if let Some((pw, ph, p)) = png(&root().join(".build/look/world.png")) {
        let k = (pw as f32 / w as f32).min(ph as f32 / h as f32);
        let (ox, oy) = ((pw as f32 - w as f32 * k) / 2.0, (ph as f32 - h as f32 * k) / 2.0);
        return (0..w * h).map(|i| p[((oy + (i / w) as f32 * k) as usize).min(ph - 1) * pw + ((ox + (i % w) as f32 * k) as usize).min(pw - 1)]).collect();
    }
    (0..w * h).map(|i| { let (x, y) = ((i % w) as f32, (i / w) as f32); let t = ((x * 0.02).sin() + (y * 0.031).cos() + ((x + y) * 0.11).sin() * 0.3) * 6.0; [62.0 + t, 60.0 + t, 48.0 + t * 0.7] }).collect()
}

fn thing(id: &str, count: u16) -> Stack { Stack::new(ItemId::of(id), count) }
/// A found thing with the words before and behind its name, as the game could give them.
fn good(id: &str, quality: Quality, words: [&str; 2], wear: u8) -> Stack {
    let mut s = thing(id, 1);
    s.quality = quality;
    s.wear = wear;
    for (i, w) in words.into_iter().enumerate().filter(|w| !w.1.is_empty()) {
        let n = rules::content::affix(w).unwrap_or_else(|| panic!("no word is {w}"));
        let a = &rules::content().affixes[usize::from(n)];
        assert!(a.after == (i == 1) && a.kinds.contains(&s.item.get().kind), "{id} is never called {w}");
        s.words[i] = Some(n);
        s.extra.push(rules::content::Bonus(a.bonus, (a.amount[0] + a.amount[1]) / 2.0));
    }
    if quality == Quality::Master { s.maker = Some("Odile Marr".into()) }
    s
}

fn someone() -> Character {
    let mut c = Character::new("Marrow".into(), ClassId::of("warden"), 0, MapId::of("halfway"), [40.0, 40.0]);
    (c.level, c.xp, c.points, c.skill_points, c.cells, c.played, c.deaths) = (13, 4310, 3, 2, 1864, 15 * 3600, 7);
    c.attributes = [24, 14, 22, 9];
    c.skills = ["warden_ram", "warden_pull", "warden_plate", "warden_slam", "warden_footing"].iter().enumerate().map(|(i, s)| (SkillId::of(s), [3, 2, 2, 1, 1][i])).collect();
    for (i, s) in ["warden_ram", "warden_pull", "warden_slam"].iter().enumerate() { c.bar[i] = Some(SkillId::of(s)) }
    c.bar[3] = SkillId::find("warden_hold");
    let bag = [
        thing("bandage", 14), thing("clinic_dose", 2), thing("warm_cell", 9), thing("cell_pack", 1), thing("tin_stew", 4), thing("fish_skewer", 3), good("stock_prod", Quality::Fine, ["Overbuilt", "to be returned"], 12), good("fire_axe", Quality::Sound, ["Practiced", ""], 40),
        good("tarp_coat", Quality::Master, ["Waxed", ""], 4), good("diver_hood", Quality::Plain, ["", ""], 71), good("lineman_gloves", Quality::Sound, ["", "of the Substation"], 0), good("hand_dynamo", Quality::Fine, ["", ""], 0), good("kiln_hammer", Quality::Named, ["Smoldering", "of the Engine Room"], 0), good("wool_hat", Quality::Scrap, ["", ""], 88),
        thing("scrap_iron", 46), thing("copper_wire", 31), thing("rag", 12), thing("spent_cell", 6), thing("rubber_waste", 18), thing("bearing", 3), thing("servo", 1), thing("melted_plastic", 22), thing("delivery_receipt", 1), thing("iron_bar", 8), thing("valve", 2), thing("filter", 5), thing("patch_kit", 1), thing("diesel", 4),
    ];
    c.bag = bag.into_iter().map(Some).collect();
    c.bag.insert(16, None);
    c.bag.insert(24, None);
    c.bag.resize(rules::numbers::BAG, None);
    for (slot, s) in [(Slot::Head, good("welding_mask", Quality::Sound, ["", ""], 22)), (Slot::Body, good("tire_vest", Quality::Fine, ["Reinforced", ""], 35)), (Slot::Hands, good("work_gloves", Quality::Plain, ["", ""], 93))] { c.worn[slot as usize] = Some(s) }
    if let Some(Some(w)) = c.worn.first_mut() { w.wear = 30 }
    for (i, s) in ["scrap_iron", "steel_plate", "reed", "lens", "motor", "sealed_canister", "salt", "blanket"].iter().enumerate() { c.stash[i * 3] = Some(thing(s, 9 + i as u16 * 7)) }
    c.stash[4] = Some(good("ram_hammer", Quality::Fine, ["", ""], 0));
    for (i, t) in TradeId::all().enumerate() { c.trades.insert(t, [2600, 340, 900, 40, 5200, 0, 120, 0, 0, 0][i.min(9)]); }
    for (q, p) in [("p1_lift", None), ("p2_lawns", None), ("p3_shoe", None), ("a1_eleven", None), ("a1_parts", Some((1, 2))), ("a1_route", Some((2, 0))), ("w_tins", Some((0, 3))), ("w_lamps", Some((2, 1)))] { c.quests.insert(QuestId::of(q), p.map_or(Progress::Done { at: 1 }, |(step, count)| Progress::On { step, count })); }
    c.follows = Some(QuestId::of("a1_parts"));
    c.seen = ["halfway", "verge", "lowwater", "cinder"].iter().map(|m| MapId::of(m)).collect();
    c
}

/// Between two maps, before or after the plan of the next one came.
fn on_the_way(id: &str, there: bool) -> View {
    let map = std::fs::read_to_string(root().join(format!("maps/out/{id}.json"))).ok().and_then(|t| rules::Map::read(&t).ok()).map(Arc::new).filter(|_| there);
    let at = map.as_ref().map_or([0.0; 2], |m| m.start);
    View { stage: Stage::Loading, link: Link::On, loading: Loading { map: Some(MapId::of(id)), done: if there { 0.62 } else { 0.02 }, what: "ground".into() }, clock: Dated { at: 0.0, what: 77000.0 }, map, at, me: Some(Box::new(someone())), ..View::default() }
}

/// The story of a quest among lines of other kinds.
fn told(v: &mut View) {
    v.log.clear();
    for (t, text, tone) in [(3.0, "Took 6 scrap iron", Tone::Loot), (9.0, "+38 cells", Tone::Good), (9.4, "The can holds four cups. Someone has scratched the level of each on the outside, and initials beside the third.", Tone::Quest), (9.4, "Pour it into the generator", Tone::Quest)] { v.log.push(Dated { at: t, what: Line { text: text.into(), tone, counts: false } }) }
}

fn world(size: Vec2, ppp: f32) -> View {
    let me = someone();
    let sheet = rules::numbers::sheet(&me);
    let text = std::fs::read_to_string(root().join("maps/out/halfway.json")).expect("the map of halfway");
    let map = Arc::new(rules::Map::read(&text).expect("a good map"));
    let at = map.npcs.iter().find(|n| n.0.get().id == "ines").map_or([40.0, 40.0], |n| [n.1 + 3.0, n.2 + 3.0]);
    let mut v = View { stage: Stage::Play, link: Link::On, can_quit: true, account: Some("marrow".into()), online: 143, unix: 1_800_000_000, pace: (120.0, 24.0), id: 1, at, face: 0.4, now_at: 9.0, ..View::default() };
    v.now = Now { x: at[0], y: at[1], life: sheet.get(Stat::Life) * 0.68, charge: sheet.get(Stat::Charge) * 0.46, rests: vec![(SkillId::of("warden_pull"), 4.2)], effects: vec![], down: None, stuck: false };
    v.clock = Dated { at: 9.0, what: 21.4 * 3600.0 };
    let to = |x: f32, y: f32, up: f32| { let k = 46.0 * ppp; let (dx, dy) = (x - at[0], y - at[1]); [size.x / 2.0 + (dx - dy) * k * 0.9, size.y / 2.0 + (dx + dy) * k * 0.45 - up * k] };
    let mut put = |id: u32, what: Intro, dx: f32, dy: f32, tall: f32, life: f32| { let q = [at[0] + dx, at[1] + dy]; v.things.push(Thing { id, what, at: q, head: to(q[0], q[1], tall), foot: to(q[0], q[1], 0.0), life, effects: 0, fallen: false, cast: None }) };
    put(1, Intro::Player { name: "Marrow".into(), class: ClassId::of("warden"), body: 0, level: 13, crew: false, agent: false, of: None }, 0.0, 0.0, 1.9, 0.68);
    put(2, Intro::Player { name: "Teasel".into(), class: ClassId::of("medic"), body: 1, level: 12, crew: true, agent: false, of: None }, 1.8, -2.4, 1.9, 0.9);
    put(3, Intro::Npc { npc: NpcId::of("ines") }, -3.0, -3.0, 1.9, 1.0);
    let (model, of) = ClassId::find("lookout").map_or((ClassId::of("operator"), None), |c| (c, Some("Corvid".to_string())));
    put(4, Intro::Player { name: "Sill".into(), class: model, body: 0, level: 21, crew: false, agent: true, of }, -5.0, 2.0, 1.9, 1.0);
    if let Some(c) = ClassId::find("porter") { put(5, Intro::Player { name: "Bolt".into(), class: c, body: 0, level: 9, crew: true, agent: true, of: Some("Marrow".into()) }, 3.4, 1.6, 1.9, 0.8) }
    v.map = Some(map);
    v.me = Some(Box::new(me));
    v.crew = [("Marrow", "warden", 13, 173, "halfway", true), ("Teasel", "medic", 12, 230, "halfway", true), ("Osk", "burner", 14, 61, "verge", true), ("Linnet", "outrider", 11, 0, "verge", false)].iter().map(|m| Mate { name: m.0.into(), class: ClassId::of(m.1), level: m.2, life: m.3, charge: 255, map: MapId::of(m.4), at, online: m.5 }).collect();
    if let Some(class) = ClassId::find("porter") { v.crew.insert(2, Mate { name: "Bolt".into(), class, level: 9, life: 204, charge: 34, map: MapId::of("halfway"), at: [at[0] + 3.4, at[1] + 1.6], online: true }) }
    for (t, on, who, text) in [(4.0, Channel::Hold, "Bram", "Cold boxes at the exchange are down to 210. Tether pays double."), (5.0, Channel::Crew, "Teasel", "I have eight bandages, take four"), (7.0, Channel::Near, "Marrow", "found a [#coil_rifle] behind the pump house"), (8.5, Channel::World, "Corvid", "anyone for the shift lead at nine?")] { v.said.push(Dated { at: t, what: Said { on, who: who.into(), text: text.into() } }) }
    for (t, text, tone) in [(5.0, "Took 6 scrap iron", Tone::Loot), (6.5, "Foraging 9: +14", Tone::Trade), (8.0, "It is out of reach.", Tone::Bad), (9.0, "+38 cells", Tone::Good)] { v.log.push(Dated { at: t, what: Line { text: text.into(), tone, counts: false } }) }
    v
}

fn fight(v: &mut View, size: Vec2, ppp: f32) {
    let at = v.at;
    let to = |x: f32, y: f32, up: f32| { let k = 46.0 * ppp; let (dx, dy) = (x - at[0], y - at[1]); [size.x / 2.0 + (dx - dy) * k * 0.9, size.y / 2.0 + (dx + dy) * k * 0.45 - up * k] };
    v.things.retain(|t| t.id < 3);
    let foes = [("cinderhound", 2.0, 1.0, 0.4, None), ("cinderhound", 3.4, -0.6, 1.0, None), ("raker", -1.8, 2.6, 0.8, Some("Raker Nine, Unpaid"))];
    for (i, (k, dx, dy, life, named)) in foes.into_iter().enumerate() { let q = [at[0] + dx, at[1] + dy]; v.things.push(Thing { id: 10 + i as u32, what: Intro::Monster { kind: MonsterId::of(k), level: 14 + i as u8 * 2, named: named.map(Into::into), boss: false }, at: q, head: to(q[0], q[1], 1.4), foot: to(q[0], q[1], 0.0), life, effects: 1 << Effect::Burn as u32, fallen: false, cast: None }) }
    for (i, (item, q, count)) in [("bearing", Quality::Plain, 2), ("coil_rifle", Quality::Fine, 1), ("scrap_iron", Quality::Plain, 6), ("tarp_coat", Quality::Named, 1)].into_iter().enumerate() { let p = [at[0] + 1.0 + i as f32 * 0.5, at[1] - 1.6 - i as f32 * 0.2]; v.things.push(Thing { id: 30 + i as u32, what: Intro::Loot { item: Some(ItemId::of(item)), quality: q, name: ItemId::of(item).get().name.clone(), count, cells: 0 }, at: p, head: to(p[0], p[1], 0.4), foot: to(p[0], p[1], 0.0), life: 1.0, effects: 0, fallen: false, cast: None }) }
    v.target = Some(12);
    v.now.effects = vec![Cling { effect: Effect::ALL[0], power: 1.0, left: 5.0 }, Cling { effect: Effect::Haste, power: 1.0, left: 12.0 }, Cling { effect: Effect::Shield, power: 40.0, left: 82.0 }];
    for (i, (who, amount, crit, mine)) in [(10, 48, false, true), (10, 131, true, true), (12, 36, false, false), (1, 22, false, false), (1, -40, false, true)].into_iter().enumerate() { v.floats.push(Dated { at: 9.3 + i as f64 * 0.13, what: Float { who, since: 9.3 + i as f64 * 0.13, amount, kind: if i == 2 { DamageKind::Fire } else { DamageKind::Blunt }, crit, stopped: false, mine } }) }
    v.bubbles.push(Dated { at: 8.0, what: Bubble { who: 2, text: "Behind the wall, now. It counts to three before it lands.".into() } });
}

/// Everything as long and as much as the game allows: names of sixteen letters, a bag without a free slot, five digits.
fn full(v: &mut View) {
    const WHO: [&str; 4] = ["MargueriteWomack", "Wilhelmina Womak", "Bartholomew Mumm", "Maximilian Wormw"];
    let far = MapId::all().max_by_key(|m| m.get().name.len()).expect("a map");
    let mut long: Vec<ItemId> = ItemId::all().collect();
    long.sort_by_key(|i| std::cmp::Reverse(i.get().name.len()));
    let me = v.me.as_mut().expect("someone");
    (me.name, me.cells, me.home, me.level, me.xp, me.played, me.deaths) = (WHO[0].into(), 98_765, far, 38, 61_234, 1234 * 3600, 1204);
    for (i, b) in me.bag.iter_mut().enumerate() { let item = long[i % long.len()]; *b = Some(Stack { count: item.get().stack.max(1), wear: if item.get().stack > 1 { 0 } else { 97 }, ..Stack::new(item, 1) }) }
    for (i, b) in me.stash.iter_mut().enumerate() { let item = long[(i * 7) % long.len()]; *b = Some(Stack::new(item, item.get().stack.max(1))) }
    let wordy = |q: &QuestId| q.get().steps.iter().map(|s| s.text.len()).max().unwrap_or(0);
    let mut all: Vec<QuestId> = QuestId::all().collect();
    all.sort_by_key(|q| std::cmp::Reverse(wordy(q)));
    for q in all.iter().take(12) { let step = (0..q.get().steps.len()).max_by_key(|i| q.get().steps[*i].text.len()).unwrap_or(0); me.quests.insert(*q, Progress::On { step: step as _, count: 0 }); }
    me.follows = Some(all[0]);
    v.online = 98_765;
    for (i, m) in v.crew.iter_mut().enumerate() { m.name = WHO[i % 4].into(); m.map = far }
    if let Some(m) = v.crew.first_mut() { m.name = WHO[0].into() }
    for t in &mut v.things { if let Intro::Player { name, of, .. } = &mut t.what { *name = WHO[1].into(); if of.is_some() { *of = Some(WHO[2].into()) } } }
    for (i, p) in v.people.iter_mut().enumerate() { (p.name, p.cells, p.played, p.map) = (WHO[i % 4].into(), 98_765, 12_345 * 3600, far) }
    for (i, s) in v.said.iter_mut().enumerate() { s.what.who = WHO[i % 4].into() }
    let text = "Worked 12 rounds, then stopped: Two rounds in a row lost cells, so it stopped buying. The last one paid 98765 cells for 60 sealed canisters at Halfway and sold them for 91204 at Tether.";
    for p in v.people.iter_mut().filter(|p| p.class.get().hand) { p.did = text.into() }
}

struct Shot { name: &'static str, view: View, open: Vec<Panel>, does: Vec<Do> }
enum Do { Hover(&'static str), Click(&'static str), Right(&'static str), Key(egui::Key), Drag(&'static str, &'static str), Type(&'static str), Finger, Hold(egui::Modifiers), Wait(f64) }

fn shots(size: Vec2, ppp: f32) -> Vec<Shot> {
    use Do::*;
    let base = || world(size, ppp);
    let shot = |name, view, open: &[Panel], does| Shot { name, view, open: open.to_vec(), does };
    let with = |f: &dyn Fn(&mut View)| { let mut v = base(); f(&mut v); v };
    let desk = |d: Desk, npc: &str, f: &dyn Fn(&mut View)| { let mut v = base(); v.opened = 1; v.open = Some(Open::Desk { desk: d, npc: NpcId::find(npc) }); f(&mut v); v };
    let people = |v: &mut View| { v.people = [("Marrow", "warden", 13, "halfway", 1864, 54000), ("Teasel", "medic", 6, "verge", 212, 20000), ("Osk", "burner", 22, "tether", 9120, 220_000)].iter().map(|p| Person { name: p.0.into(), class: ClassId::of(p.1), body: 0, level: p.2, map: MapId::of(p.3), cells: p.4, played: p.5, awake: false, did: String::new() }).collect() };
    let hands = |v: &mut View| {
        let p = |name: &str, class: &str, level, map: &str, awake, did: &str, cells| Some(Person { name: name.into(), class: ClassId::find(class)?, body: 0, level, map: MapId::of(map), cells, played: 40_000, awake, did: did.into() });
        v.people.extend([
            p("Bolt", "porter", 9, "verge", true, "Walking to Halfway with 42 steel tubes.", 310), p("Rivet", "fitter", 7, "verge", true, "Stripping meters. The bag is half full.", 84), p("Wick", "lookout", 11, "halfway", false, "Stopped at noon: the job was done.", 1220),
            p("Crate", "porter", 3, "tether", false, "", 12), p("Shim", "fitter", 5, "halfway", false, "Stopped: no charge left, and no cell to buy.", 0),
        ].into_iter().flatten());
    };
    let rates = |v: &mut View| {
        let goods: Vec<ItemId> = rules::content().exchanges.iter().find(|e| e.map == MapId::of("halfway")).map(|e| e.goods.iter().map(|g| g.item).collect()).unwrap_or_default();
        let _ = &goods;
        let mut desk = econ::market::Exchange::open(MapId::of("halfway")).expect("halfway has an exchange");
        desk.advance(30.0);
        v.rates = desk.rows(false);
        v.rates_of = Some(MapId::of("halfway"));
        v.seen_rates = rules::content().exchanges.iter().filter_map(|e| Some((e.map, econ::market::Exchange::open(e.map)?.rows(false)))).collect();
        for r in &v.rates { v.prices.insert(r.item, (0..24).map(|t| (t as f64 * 0.4, (r.buy as f32 * (1.0 + (t as f32 * 0.5).sin() * 0.12 + r.trend * (t as f32 - 24.0) / 24.0)).max(1.0) as u32)).collect()); }
    };
    let offers = |v: &mut View| {
        let o = |id, who: &str, thing, price, left| Offer { id, who: who.into(), thing, price, left };
        v.offers = Offers { rows: vec![o(1, "Corvid", good("coil_rifle", Quality::Fine, ["Wired", "that hums"], 0), 640, 41.0), o(2, "Teasel", thing("clinic_dose", 12), 18, 12.0), o(3, "Osk", good("plate_jacket", Quality::Master, ["Padded", ""], 0), 910, 3.0), o(4, "Linnet", thing("steel_plate", 40), 22, 60.0), o(5, "Bram", good("hand_dynamo", Quality::Sound, ["", ""], 8), 160, 22.0), o(6, "Osk", thing("diesel", 20), 31, 70.0)], asks: vec![o(9, "Bram", thing("servo", 6), 44, 30.0), o(10, "Corvid", thing("bearing", 30), 7, 55.0)], page: 0, pages: 3 };
        v.mine = Mine { rows: vec![o(20, "Marrow", thing("scrap_iron", 80), 4, 33.0)], asks: vec![o(21, "Marrow", thing("motor", 2), 95, 20.0)], cells: 320, things: vec![thing("lens", 2)], town: "Corrie Pell bought your Pocket radio for 40 cells. Today the town still buys 3 pieces of handmade gear from you, 1 of a kind, for 2460 cells in all.".into() };
    };
    let title = || View { stage: Stage::Title, link: Link::On, can_quit: true, online: 143, ..View::default() };
    // The shortest and the longest note of every print.
    let notes = |print: Print, short: &'static str, long: &'static str| {
        let mut all: Vec<NoteId> = NoteId::all().filter(|n| n.get().print == print).collect();
        all.sort_by_key(|n| n.get().text.len());
        let (a, b) = (all.first().copied(), all.last().copied().filter(|b| all.first() != Some(b)));
        [(short, a), (long, b)].into_iter().filter_map(|(name, n)| { let n = n?; Some(shot(name, with(&|v| { v.opened = 1; v.open = Some(Open::Note(n)); v.note = Some(n) }), &[], vec![Wait(3.4)])) }).collect::<Vec<_>>()
    };
    let edges = |v: &mut View| {
        let mut put = |id: u32, name: &str, x: f32, y: f32| v.things.push(Thing { id, what: Intro::Player { name: name.into(), class: ClassId::of("burner"), body: 0, level: 9, crew: false, agent: false, of: None }, at: v.at, head: [x * ppp, y * ppp], foot: [x * ppp, (y + 90.0) * ppp], life: 1.0, effects: 0, fallen: false, cast: None });
        let (w, h) = (size.x / ppp, size.y / ppp);
        put(70, "Orrin Vale", w - 250.0, 40.0); put(71, "Halloran", w - 330.0, 70.0); put(72, "Under the map", w - 100.0, 90.0); put(73, "By the quest", w - 170.0, 262.0);
        put(74, "Behind the crew", 90.0, 90.0); put(75, "In the talk", 130.0, h - 260.0); put(76, "At the bar", w / 2.0 - 60.0, h - 60.0); put(77, "On the edge", w - 290.0, 118.0);
    };
    let leaves = |v: &mut View| {
        let ids: Vec<NoteId> = NoteId::all().take(3).collect();
        for (i, n) in ids.iter().enumerate() { v.notes.push(Leaf { note: *n, head: [size.x * 0.5 + (i as f32 * 90.0 + 90.0) * ppp, size.y * 0.56], read: i == 1, over: false }) }
        if let (Some(me), Some(l)) = (v.thing(1).map(|t| [t.foot[0] + 6.0, t.head[1] + 50.0 * ppp]), v.notes.last_mut()) { l.head = me }
        v.note = ids.last().copied();
        v.place = Some("Fill the can at the fuel drums".into());
    };
    let alone = |n: usize, f: &dyn Fn(&mut Alone)| { let mut v = View { stage: Stage::People, can_quit: false, ..title() }; people(&mut v); v.people.truncate(n); let mut a = Alone::default(); f(&mut a); v.alone = Some(a); v };
    let mut all = vec![
        shot("title", title(), &[], vec![]),
        shot("edges", with(&edges), &[], vec![]),
        shot("edges_bag", with(&edges), &[Panel::Bag], vec![]),
        shot("leaves", with(&leaves), &[], vec![]),
        shot("register", View { refused: Some(Dated { at: 10.3, what: "That name is taken.".into() }), ..title() }, &[], vec![Click("title/tabs/1"), Click("account"), Type("marrow")]),
        shot("lost", View { link: Link::Lost("This program and the server are of different days. Get the new one.".into()), ..title() }, &[], vec![Click("account"), Type("marrow"), Click("pass"), Type("longenough"), Click("title/go")]),
        shot("remembered", View { remembered: true, ..title() }, &[], vec![]),
        shot("people", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v }, &[], vec![]),
        shot("hands", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); hands(&mut v); v }, &[], vec![Click("people/hand/0"), Click("people/rest")]),
        shot("letting", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); hands(&mut v); v }, &[], vec![Click("people/hand/4"), Click("people/let go"), Click("people/word"), Type("Shi")]),
        shot("forget", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); hands(&mut v); v }, &[], vec![Click("people/forget"), Click("people/name"), Type("Marr")]),
        shot("newcomer", with(&|v| { if let Some(m) = &mut v.me { m.quests.clear(); m.follows = None; m.skills.clear() } }), &[Panel::Journal], vec![]),
        shot("newcomer_skills", with(&|v| { if let Some(m) = &mut v.me { m.quests.clear(); m.follows = None; m.skills.clear(); m.bar = Default::default() } }), &[Panel::Skills], vec![]),
        shot("connect", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); hands(&mut v); v.agent = Some(AgentKey { key: "k-2f81-9c40-77ab-made-up".into(), address: "https://example.invalid/mcp".into() }); v }, &[], vec![Click("people/agent")]),
        shot("walkers", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); for (x, (c, b)) in v.people.iter_mut().zip([("warden", 1), ("operator", 0), ("outrider", 1)]) { (x.class, x.body) = (ClassId::of(c), b) } v }, &[], vec![]),
        shot("walkers_more", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); for (x, (c, b)) in v.people.iter_mut().zip([("breaker", 1), ("warden", 0), ("burner", 0)]) { (x.class, x.body) = (ClassId::of(c), b) } hands(&mut v); v }, &[], vec![Click("person/1"), Click("hand/0")]),
        shot("hand_fitter", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); hands(&mut v); v }, &[], vec![Click("hand/1")]),
        shot("hand_lookout", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); hands(&mut v); v }, &[], vec![Click("hand/2")]),
        shot("make_warden_m", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(1); v }, &[], vec![Click("people/new"), Click("class/warden")]),
        shot("make_warden_f", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(1); v }, &[], vec![Click("people/new"), Click("class/warden"), Click("make/body on")]),
        shot("make_breaker_m", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(1); v }, &[], vec![Click("people/new"), Click("class/breaker")]),
        shot("make_breaker_f", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(1); v }, &[], vec![Click("people/new"), Click("class/breaker"), Click("make/body on")]),
        shot("make_outrider_m", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(1); v }, &[], vec![Click("people/new"), Click("class/outrider")]),
        shot("make_outrider_f", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(1); v }, &[], vec![Click("people/new"), Click("class/outrider"), Click("make/body on")]),
        shot("make_operator_m", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(1); v }, &[], vec![Click("people/new"), Click("class/operator")]),
        shot("make_operator_f", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(1); v }, &[], vec![Click("people/new"), Click("class/operator"), Click("make/body on")]),
        shot("make_burner_m", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(1); v }, &[], vec![Click("people/new"), Click("class/burner")]),
        shot("make_burner_f", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(1); v }, &[], vec![Click("people/new"), Click("class/burner"), Click("make/body on")]),
        shot("make_medic_m", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(1); v }, &[], vec![Click("people/new"), Click("class/medic")]),
        shot("make_medic_f", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(1); v }, &[], vec![Click("people/new"), Click("class/medic"), Click("make/body on")]),
        shot("maker", { let mut v = View { stage: Stage::People, ..title() }; people(&mut v); v.people.truncate(2); v }, &[], vec![Click("people/new"), Click("class/burner"), Click("make/name"), Type("Osk")]),
        shot("loading", on_the_way("cinder", true), &[], vec![]),
        shot("loading_halfway", on_the_way("halfway", true), &[], vec![]),
        shot("loading_white", on_the_way("white", true), &[], vec![]),
        shot("loading_relay", on_the_way("relay", true), &[], vec![]),
        shot("portrait_talk", with(&|v| { v.opened = 1; v.open = Some(Open::Talk { npc: NpcId::of("dov"), says: vec!["Everything on the left works. Everything on the right was on the left once.".into()], answers: vec!["Show me.".into(), "Why only one boot?".into(), "Just looking.".into()], more: false }) }), &[], vec![]),
        shot("loading_verge", on_the_way("verge", true), &[], vec![]),
        shot("loading_first", on_the_way("relay", false), &[], vec![]),
        shot("full_people", { let mut v = View { stage: Stage::People, me: base().me, ..title() }; people(&mut v); hands(&mut v); let more = v.people[3..].to_vec(); v.people.extend(more); full(&mut v); v }, &[], vec![Click("people/hand/3")]),
        shot("full_walk", with(&|v| { v.said.push(Dated { at: 9.0, what: Said { on: Channel::World, who: "x".into(), text: "Whoever left forty sealed canisters in the crossing by the third pump: they are safe, they are dry, and they are not free any more. Ask at the stalls in Tether before the night does.".into() } }); full(v) }), &[], vec![]),
        shot("full_fight", with(&|v| { fight(v, size, ppp); full(v); let k = MonsterId::all().max_by_key(|k| k.get().name.len()).expect("one"); for t in &mut v.things { if let Intro::Monster { kind, named, .. } = &mut t.what { (*kind, *named) = (k, None) } } }), &[], vec![]),
        shot("full_bag", with(&full), &[Panel::Bag, Panel::Character], vec![Click("Bag/bag/3")]),
        shot("full_skills", with(&full), &[Panel::Skills], vec![]),
        shot("full_journal", with(&full), &[Panel::Journal], vec![]),
        shot("full_crew", with(&|v| { v.invited = Some(Dated { at: 8.0, what: "Wilhelmina Womak".into() }); full(v) }), &[Panel::Crew], vec![]),
        shot("full_trades", with(&|v| { full(v); let r = RecipeId::all().max_by_key(|r| r.get().gives.0.get().name.len()).expect("one"); v.work = Some(Dated { at: 9.0, what: Work { recipe: r, left: 104, seconds: 3.0 } }) }), &[Panel::Trades], vec![]),
        shot("full_shop", desk(Desk::Shop, "ines", &|v| { full(v); if let Some(n) = NpcId::all().max_by_key(|n| n.get().sells.len()) { v.open = Some(Open::Desk { desk: Desk::Shop, npc: Some(n) }) } }), &[], vec![]),
        shot("full_stash", desk(Desk::Stash, "", &|v| { people(v); hands(v); full(v) }), &[], vec![Click("Bag/bag/14")]),
        shot("full_mend", desk(Desk::Repair, "", &full), &[], vec![]),
        shot("full_board", desk(Desk::Board, "", &|v| { full(v); if let Some(m) = &mut v.me { m.quests.clear(); m.follows = None } }), &[], vec![]),
        shot("full_exchange", desk(Desk::Exchange, "bram", &|v| { rates(v); full(v); for r in &mut v.rates { (r.stock, r.buy, r.sell) = (98_765, 12_345, 11_111) } }), &[], vec![]),
        shot("full_stalls", desk(Desk::Stalls, "", &|v| { offers(v); full(v); let mut long: Vec<ItemId> = ItemId::all().collect(); long.sort_by_key(|i| std::cmp::Reverse(i.get().name.len())); v.offers.rows = (0..50).map(|i| Offer { id: 100 + i, who: if i == 2 { "MargueriteWomack".into() } else { "Wilhelmina Womak".into() }, thing: Stack::new(long[i as usize], long[i as usize].get().stack), price: 98_765, left: 71.0 }).collect(); (v.offers.page, v.offers.pages) = (1, 4) }), &[], vec![Click("choose/103")]),
        shot("full_stalls_mine", desk(Desk::Stalls, "", &|v| { offers(v); full(v); v.mine.cells = 98_765; for o in v.mine.rows.iter_mut().chain(&mut v.mine.asks) { o.price = 98_765; o.thing.item = ItemId::all().max_by_key(|i| i.get().name.len()).expect("one") } v.mine.things = vec![thing("lens", 2); 9] }), &[], vec![Click("Stalls/tabs/2"), Right("Bag/bag/3")]),
        shot("full_intake", desk(Desk::Intake, "", &|v| { full(v); let mut long: Vec<ItemId> = ItemId::all().collect(); long.sort_by_key(|i| std::cmp::Reverse(i.get().name.len())); v.intake = Some(Intake { number: 12_345, needs: long.iter().take(8).map(|i| (*i, 12_345, 98_765)).collect(), done: 0.13, people: 98_765, mine: 98_765, best: ["MargueriteWomack", "Wilhelmina Womak", "Bartholomew Mumm", "Maximilian Wormw"].iter().map(|w| ((*w).to_string(), 98_765)).collect() }) }), &[], vec![]),
        shot("full_talk", with(&|v| { full(v); let (n, page) = NpcId::all().flat_map(|n| n.get().talk.iter().map(move |p| (n, p))).max_by_key(|(_, p)| p.says.iter().map(String::len).sum::<usize>() + p.answers.iter().map(|a| a.text.len()).sum::<usize>()).expect("a talk"); v.opened = 1; v.open = Some(Open::Talk { npc: n, says: page.says.clone(), answers: page.answers.iter().map(|a| a.text.clone()).collect(), more: false }) }), &[], vec![]),
        shot("full_menu", with(&|v| { full(v); let (n, page) = NpcId::all().flat_map(|n| n.get().talk.iter().map(move |p| (n, p))).max_by_key(|(_, p)| p.answers.len()).expect("one"); v.opened = 1; v.open = Some(Open::Talk { npc: n, says: page.says.clone(), answers: page.answers.iter().map(|a| a.text.clone()).collect(), more: false }) }), &[], vec![]),
        shot("seen_talk", with(&|v| { v.opened = 1; v.open = Some(Open::Talk { npc: NpcId::of("ines"), says: vec!["(She does not look up from the gauge.)".into(), "It drinks nine cups a night. (She taps the glass.) Tonight it had seven.".into()], answers: vec!["I can carry a can.".into(), "(Leave her with it.)".into()], more: false }) }), &[], vec![]),
        shot("full_talker", with(&|v| { full(v); let n = NpcId::all().max_by_key(|n| n.get().name.len() + n.get().title.len()).expect("one"); v.opened = 1; v.open = Some(Open::Talk { npc: n, says: vec!["Well?".into()], answers: vec!["Nothing.".into()], more: false }) }), &[], vec![]),
        shot("full_chart", with(&full), &[Panel::Chart], vec![]),
        shot("full_tip", with(&|v| if let Some(m) = &mut v.me { m.bag[5] = Some(good("kiln_hammer", Quality::Master, ["Smoldering", "of the Engine Room"], 97)); m.worn[0] = Some(good("kiln_hammer", Quality::Named, ["Smoldering", "of the Engine Room"], 40)) }), &[Panel::Bag], vec![Hover("Bag/bag/5")]),
        shot("place_panels", with(&|v| if let Some(m) = v.map.clone() { if let Some(p) = m.places.iter().filter(|p| !p.label.is_empty()).max_by_key(|p| p.label.len()) { v.at = [p.area[0] + 0.5, p.area[1] + 0.5] } }), &[Panel::Journal, Panel::Bag], vec![Wait(1.0)]),
        shot("place_wide", base(), &[Panel::Help], vec![Wait(1.0)]),
        shot("level_panels", with(&|v| { v.banner("Level 14".into(), "4 attribute points, 1 skill point".into(), Tone::Good, 9.6) }), &[Panel::Character], vec![]),
        shot("level_day", with(&|v| { v.banner("Level 14".into(), "4 attribute points, 1 skill point".into(), Tone::Good, 9.6) }), &[], vec![]),
        shot("fight_day", with(&|v| fight(v, size, ppp)), &[], vec![Hold(egui::Modifiers::ALT)]),
        shot("walk", base(), &[], vec![]),
        shot("fight", with(&|v| fight(v, size, ppp)), &[], vec![Hold(egui::Modifiers::ALT)]),
        // Four people strike seven animals, all within a second.
        shot("herd", with(&|v| {
            let at = v.at;
            v.floats.clear();
            v.things.retain(|t| !matches!(t.what, Intro::Monster { .. }));
            for i in 0..7u32 {
                let (x, y) = (size.x * (0.40 + 0.035 * (i % 4) as f32), size.y * (0.36 + 0.07 * (i / 4) as f32));
                v.things.push(Thing { id: 40 + i, what: Intro::Monster { kind: MonsterId::of("bleached"), level: 12, named: None, boss: false }, at, head: [x, y], foot: [x, y + size.y * 0.06], life: 0.7, effects: 0, fallen: false, cast: None });
                for by in 0..4u32 { v.hear(&rules::wire::Down::News(vec![rules::wire::News::Hit { who: 40 + i, by: Some(if by == 0 && i < 2 { v.id } else { 90 + by }), amount: 11 + (i * 7 + by * 13) as i32, kind: DamageKind::Fire, crit: by == 0, stopped: false }]), 9.6 + 0.09 * f64::from(by)); }
            }
        }), &[], vec![]),
        shot("boss_phase", with(&|v| { fight(v, size, ppp); v.things.push(Thing { id: 40, what: Intro::Monster { kind: MonsterId::of("foreman"), level: 16, named: None, boss: true }, at: v.at, head: [size.x * 0.6, size.y * 0.3], foot: [size.x * 0.6, size.y * 0.5], life: 0.57, effects: 3, fallen: false, cast: MonsterId::of("foreman").get().skills.first().map(|s| (s.skill, 0.6, 0.8)) }); v.target = Some(40); v.banner("Charging".into(), String::new(), Tone::Bad, 9.0) }), &[], vec![]),
        shot("boss", with(&|v| { fight(v, size, ppp); v.things.push(Thing { id: 40, what: Intro::Monster { kind: MonsterId::of("foreman"), level: 16, named: None, boss: true }, at: v.at, head: [size.x * 0.6, size.y * 0.3], foot: [size.x * 0.6, size.y * 0.5], life: 0.57, effects: 3, fallen: false, cast: MonsterId::of("foreman").get().skills.first().map(|s| (s.skill, 0.6, 0.8)) }); v.target = Some(40); v.cast = Some(Cast { label: "Getting Teasel up".into(), done: 0.4, left: 1.2 }) }), &[], vec![]),
        shot("bag", base(), &[Panel::Bag, Panel::Character], vec![Hover("bag/6")]),
        shot("drag", base(), &[Panel::Bag], vec![Drag("bag/9", "bag/30")]),
        shot("wear", base(), &[Panel::Bag], vec![Right("bag/9")]),
        shot("split", base(), &[Panel::Bag], vec![Hover("bag/14"), Hold(egui::Modifiers::SHIFT), Click("bag/14")]),
        shot("skills", base(), &[Panel::Skills], vec![Hover("warden_slam")]),
        shot("journal", base(), &[Panel::Journal], vec![]),
        shot("trades", with(&|v| v.work = Some(Dated { at: 9.0, what: Work { recipe: RecipeId::of("bandage"), left: 4, seconds: 3.0 } })), &[Panel::Trades], vec![]),
        shot("line", with(&|v| { let p = NpcId::of("carrier").get().talk.iter().find(|p| p.id == "line").expect("the end of the story"); v.opened = 1; v.open = Some(Open::Talk { npc: NpcId::of("carrier"), says: p.says.clone(), answers: p.answers.iter().map(|a| a.text.clone()).collect(), more: false }) }), &[], vec![]),
        shot("many", base(), &[Panel::Trades], vec![Click("Trades/find"), Type("refrig"), Click("Trades/recipe/refrigerator")]),
        shot("many_back", base(), &[Panel::Trades], vec![Click("Trades/find"), Type("refrig"), Click("Trades/recipe/refrigerator"), Click("Trades/takes/0")]),
        shot("station_gear", with(&|v| { rates(v); v.opened = 1; v.open = Some(Open::Station(StationId::all().next().expect("a station"))) }), &[], vec![Click("Trades/recipe/fire_axe")]),
        shot("station", with(&|v| { rates(v); v.opened = 1; v.open = Some(Open::Station(StationId::all().next().expect("a station"))) }), &[], vec![]),
        shot("poor", desk(Desk::Exchange, "bram", &|v| { rates(v); v.me.as_mut().unwrap().cells = 4 }), &[], vec![]),
        shot("exchange", desk(Desk::Exchange, "bram", &rates), &[], vec![Click("Exchange/search"), Type("steel"), Click("row/steel_plate")]),
        shot("stalls", desk(Desk::Stalls, "", &offers), &[], vec![Hover("lot/1")]),
        shot("stalls_mine", desk(Desk::Stalls, "", &offers), &[], vec![Click("Stalls/tabs/2")]),
        shot("shop", desk(Desk::Shop, "ines", &|v| if let Some(n) = NpcId::all().find(|n| !n.get().sells.is_empty()) { v.open = Some(Open::Desk { desk: Desk::Shop, npc: Some(n) }) }), &[], vec![]),
        shot("stash", desk(Desk::Stash, "", &|v| { people(v); hands(v) }), &[], vec![Click("Bag/bag/14"), Click("Stash/heir on"), Click("Stash/heir on")]),
        shot("mend", desk(Desk::Repair, "", &|_| {}), &[], vec![]),
        shot("respec", desk(Desk::Respec, "", &|_| {}), &[], vec![]),
        shot("board", desk(Desk::Board, "", &|_| {}), &[], vec![]),
        shot("intake", desk(Desk::Intake, "", &|v| v.intake = Some(Intake { number: 12, needs: vec![(ItemId::of("steel_plate"), 420, 600), (ItemId::of("battery_bank"), 18, 60), (ItemId::of("insulation"), 200, 200), (ItemId::of("scrap_iron"), 1200, 2000)], done: 0.58, people: 31, mine: 140, best: vec![("Osk".into(), 910), ("Corvid".into(), 640), ("Teasel".into(), 210)] })), &[], vec![]),
        shot("talk", with(&|v| { v.opened = 1; v.open = Some(Open::Talk { npc: NpcId::of("ines"), says: vec!["Three answers? Do any two of them match?".into(), "Or do I pay for diesel by the opinion?".into()], answers: vec!["Odile says nobody could buy it. Bram says eighty kilos each. Nkechi says pork.".into(), "Ask me tomorrow.".into(), "What is it that you burn in there?".into()], more: false }) }), &[], vec![Hover("answer/1")]),
        shot("settings", base(), &[Panel::Settings], vec![]),
        shot("settings_picture", base(), &[Panel::Settings], vec![Click("Settings/tabs/1")]),
        shot("settings_keys", base(), &[Panel::Settings], vec![Click("Settings/tabs/2"), Click("key/3")]),
        shot("help", base(), &[Panel::Help], vec![]),
        shot("chart", with(&|v| if let Some(m) = &mut v.me { m.follows = Some(QuestId::of("a1_route")) }), &[Panel::Chart], vec![]),
        shot("plan", base(), &[Panel::Chart], vec![Click("Chart/tabs/1")]),
        shot("overlay", with(&|v| v.settings.overlay = true), &[], vec![]),
        shot("crew", with(&|v| v.invited = Some(Dated { at: 8.0, what: "Corvid".into() })), &[Panel::Crew], vec![]),
        shot("menu", base(), &[], vec![Key(egui::Key::Escape)]),
        shot("alone_offer", View { can_alone: true, can_quit: false, ..title() }, &[], vec![]),
        shot("alone_wait", View { stage: Stage::Title, ..alone(0, &|_| {}) }, &[], vec![]),
        shot("alone_people", alone(3, &|_| {}), &[], vec![]),
        shot("alone_loose", alone(2, &|a| (a.loose, a.back) = (true, true)), &[], vec![]),
        shot("alone_waits", alone(1, &|a| (a.waits, a.back) = (true, true)), &[], vec![]),
        shot("alone_make", alone(0, &|a| a.back = true), &[], vec![Click("make/name"), Type("Osk")]),
        shot("alone_make_loose", alone(0, &|a| a.loose = true), &[], vec![]),
        shot("alone_elsewhere", alone(0, &|a| a.door = Door::Elsewhere), &[], vec![]),
        shot("alone_unread", alone(0, &|a| a.door = Door::Unread("This game was saved by a newer version. Load the page again".into())), &[], vec![]),
        shot("alone_stopped", alone(0, &|a| (a.door, a.before, a.back) = (Door::Stopped, true, true)), &[], vec![]),
        shot("alone_stopped_new", alone(0, &|a| (a.door, a.stays) = (Door::Stopped, true)), &[], vec![Click("door/start over")]),
        shot("alone_held", alone(0, &|a| (a.door, a.held, a.loose) = (Door::Elsewhere, true, true)), &[], vec![]),
        shot("alone_before", alone(3, &|a| (a.before, a.unread, a.back) = (true, 1, true)), &[], vec![]),
        shot("alone_before_loose", alone(2, &|a| (a.before, a.unread, a.loose) = (true, 2, true)), &[], vec![]),
        shot("alone_make_before", alone(0, &|a| (a.before, a.unread, a.back) = (true, 2, true)), &[], vec![]),
        shot("alone_asks_before", { let mut v = alone(1, &|a| (a.before, a.unread) = (true, 1)); let people = v.people.clone(); if let Some(a) = &mut v.alone { a.brought = Some(Brought { name: String::new(), people, unread: 2 }) } v }, &[], vec![]),
        shot("alone_anew", alone(0, &|a| a.door = Door::Unread("The saved game is damaged".into())), &[], vec![Click("door/start over")]),
        shot("alone_asks", { let mut v = alone(3, &|_| {}); let people = v.people[..2].to_vec(); if let Some(a) = &mut v.alone { a.brought = Some(Brought { name: "ermo-2026-12-25.json".into(), people, unread: 0 }); a.stays = true } v }, &[], vec![]),
        shot("alone_menu", with(&|v| (v.alone, v.can_quit) = (Some(Alone::default()), false)), &[], vec![Key(egui::Key::Escape)]),
        shot("alone_help", with(&|v| v.alone = Some(Alone::default())), &[Panel::Help], vec![]),
        shot("alone_stalls", { let mut v = desk(Desk::Stalls, "", &offers); v.alone = Some(Alone::default()); v.mine.asks.clear(); v }, &[], vec![Click("Stalls/tabs/1")]),
        shot("alone_play", with(&|v| { v.alone = Some(Alone { loose: true, ..Alone::default() }); v.crew.clear() }), &[], vec![]),
        shot("alone_down", with(&|v| { v.alone = Some(Alone::default()); v.crew.clear(); v.now.life = 0.0; v.now.down = Some(16.0) }), &[], vec![]),
        shot("agent", with(&|v| v.agent = Some(AgentKey { key: "k-2f81-9c40-77ab-made-up".into(), address: "https://example.invalid/mcp".into() })), &[Panel::Agent], vec![]),
        shot("chat", base(), &[], vec![Key(egui::Key::Enter), Type("eight bearings for a servo")]),
        shot("told", with(&told), &[], vec![]),
        shot("fingers", base(), &[], vec![Do::Finger]),
        shot("fingers_more", base(), &[], vec![Do::Finger, Do::Click("keys/more"), Do::Finger]),
        shot("told_day", with(&told), &[], vec![]),
        shot("told_late", with(&told), &[], vec![Wait(9.0)]),
        shot("down_panels", with(&|v| { v.now.life = 0.0; v.now.down = Some(16.0) }), &[], vec![Key(egui::Key::J), Key(egui::Key::I)]),
        shot("blow", with(&|v| { v.now.life = 60.0; v.hurt = Some(v.now_at) }), &[], vec![]),
        shot("weak", with(&|v| { v.now.life = 60.0; v.hurt = None }), &[], vec![]),
        shot("down", with(&|v| { v.now.life = 0.0; v.now.down = Some(16.0) }), &[], vec![]),
        shot("silence", with(&|v| { v.clock = Dated { at: 9.0, what: 4.0 * 3600.0 + 600.0 }; v.eleven = Some(Dated { at: 5.6, what: Some("Your parcel is with us. Your parcel is with us. Who signed".into()) }) }), &[], vec![]),
        shot("level", with(&|v| v.banners.push(Dated { at: 9.6, what: Banner { title: "Level 14".into(), under: "A point for a skill and three for attributes".into(), tone: Tone::Good } })), &[], vec![]),
        shot("node", with(&|v| { let at = v.at; v.settings.names = Names::Everyone; v.things.push(Thing { id: 60, what: Intro::Node { node: NodeId::all().next().expect("a node"), look: 0, left: 3 }, at: [at[0] + 1.0, at[1] + 1.0], head: [size.x * 0.5, size.y * 0.56], foot: [size.x * 0.5, size.y * 0.6], life: 1.0, effects: 0, fallen: false, cast: None }); v.over = Some(60) }), &[], vec![Wait(2.0)]),
        shot("spent", with(&|v| { let at = v.at; v.settings.names = Names::Everyone; v.things.push(Thing { id: 60, what: Intro::Node { node: NodeId::all().next().expect("a node"), look: 0, left: 0 }, at: [at[0] + 1.0, at[1] + 1.0], head: [size.x * 0.5, size.y * 0.56], foot: [size.x * 0.5, size.y * 0.6], life: 1.0, effects: 0, fallen: false, cast: None }); v.over = Some(60) }), &[], vec![Wait(2.0)]),
    ];
    for (print, short, long) in [(Print::Paper, "note_paper", "note_paper_long"), (Print::Board, "note_board", "note_board_long"), (Print::Wall, "note_wall", "note_wall_long"), (Print::Screen, "note_screen", "note_screen_long"), (Print::Receipt, "note_receipt", "note_receipt_long"), (Print::Underwriter, "note_underwriter", "note_underwriter_long"), (Print::Attendant, "note_attendant", "note_attendant_long"), (Print::Sight, "note_sight", "note_sight_long")] { all.extend(notes(print, short, long)) }
    for (name, id) in [("note_wall_twice", "tether_this_way_up"), ("note_wall_ashore", "tether_bunk"), ("note_wall_glass", "lowwater_glass"), ("note_wall_bench", "relay_bench"), ("note_signed_1", "halfway_signed_1"), ("note_signed_2", "halfway_signed_2"), ("note_signed_3", "halfway_signed_3")] {
        if let Some(n) = NoteId::find(id) { all.push(shot(name, with(&|v| { v.opened = 1; v.open = Some(Open::Note(n)); v.note = Some(n) }), &[], vec![Wait(3.4)])) }
    }
    all
}

fn main() {
    rules::content();
    let args: Vec<String> = std::env::args().skip(1).collect();
    let after = |k: &str| args.iter().position(|a| a == k).and_then(|i| args.get(i + 1)).cloned();
    let size = after("--size").and_then(|s| { let (a, b) = s.split_once('x')?; Some(vec2(a.parse().ok()?, b.parse().ok()?)) }).unwrap_or(vec2(1920.0, 1080.0));
    let ppp: f32 = after("--ppp").and_then(|s| s.parse().ok()).unwrap_or(1.0);
    let tag = after("--tag").unwrap_or_default();
    let names: Vec<&String> = args.iter().enumerate().filter(|(i, a)| !a.starts_with("--") && !(*i > 0 && args[i - 1].starts_with("--"))).map(|x| x.1).collect();
    let out = root().join(".build/look");
    std::fs::create_dir_all(&out).expect("a folder for the pictures");
    let back = ground(size.x as usize, size.y as usize);
    let list = shots(size, ppp);
    let list = std::sync::Mutex::new(list.into_iter().filter(|s| names.is_empty() || names.iter().any(|n| *n == s.name)).collect::<Vec<_>>());
    std::thread::scope(|scope| {
        let (list, back, out, tag) = (&list, &back, &out, &tag);
        for _ in 0..3 { scope.spawn(move || loop { let Some(s) = list.lock().expect("nobody fell").pop() else { break }; picture(s, size, ppp, back, &out.join(format!("ui_{tag}")).to_string_lossy()) }); }
    });
}

fn picture(shot: Shot, size: Vec2, ppp: f32, back: &[[f32; 3]], out: &str) {
    let ctx = egui::Context::default();
    let mut ui = Interface::new(&ctx);
    for p in &shot.open { ui.open(*p) }
    let mut raster = Raster { textures: HashMap::new() };
    let mut view = shot.view;
    let mut time = 10.0;
    let held = std::cell::Cell::new(egui::Modifiers::NONE);
    let mut last = None;
    let mut run = |ui: &mut Interface, view: &mut View, raster: &mut Raster, events: Vec<Event>, step: f64| {
        time += step;
        let mut input = egui::RawInput { screen_rect: Some(Rect::from_min_size(Pos2::ZERO, size / ctx.pixels_per_point())), time: Some(time), events, focused: true, max_texture_side: Some(8192), ..Default::default() };
        input.viewports.entry(egui::ViewportId::ROOT).or_default().native_pixels_per_point = Some(ppp);
        let mut wishes = vec![];
        let mut o = ctx.run_ui(input, |root| wishes = ui.show(root.ctx(), view));
        raster.take(&o.textures_delta);
        o.textures_delta.clear();
        for w in wishes { match w {
            Wish::Fetch(path) => { let b = std::fs::read(root().join("art").join(&path)).ok(); ui.give(&ctx, &path, b.as_deref()) }
            Wish::Settings(s) => view.settings = *s,
            Wish::Tell(up) => println!("{}: {up:?}", shot.name),
            _ => {}
        } }
        last = Some((o.shapes, o.pixels_per_point));
    };
    for _ in 0..6 { run(&mut ui, &mut view, &mut raster, vec![], 0.0) }
    // Pictures are here now, not on their way.
    ctx.clear_animations();
    let find = |ui: &Interface, name: &str| { let r = ui.hot().iter().find(|h| h.0.ends_with(name)).or_else(|| ui.hot().iter().find(|h| h.0.contains(name))).map(|h| h.1.center()); if r.is_none() { eprintln!("{}: nothing is called {name}: {:?}", shot.name, ui.hot().iter().map(|h| &h.0).collect::<Vec<_>>()) } r.unwrap_or(pos2(5.0, 5.0)) };
    let button = |pos, button, pressed| Event::PointerButton { pos, button, pressed, modifiers: held.get() };
    for d in &shot.does { run(&mut ui, &mut view, &mut raster, vec![], 0.02); match d {
        Do::Hover(n) => { let q = find(&ui, n); run(&mut ui, &mut view, &mut raster, vec![Event::PointerMoved(q)], 0.02) }
        Do::Click(n) | Do::Right(n) => { let q = find(&ui, n); let b = if matches!(d, Do::Right(_)) { PointerButton::Secondary } else { PointerButton::Primary }; run(&mut ui, &mut view, &mut raster, vec![Event::PointerMoved(q)], 0.02); run(&mut ui, &mut view, &mut raster, vec![button(q, b, true)], 0.02); run(&mut ui, &mut view, &mut raster, vec![button(q, b, false)], 0.02) }
        Do::Drag(a, b) => { let (a, b) = (find(&ui, a), find(&ui, b)); run(&mut ui, &mut view, &mut raster, vec![Event::PointerMoved(a)], 0.02); run(&mut ui, &mut view, &mut raster, vec![button(a, PointerButton::Primary, true)], 0.02); for i in 1..=4 { run(&mut ui, &mut view, &mut raster, vec![Event::PointerMoved(a + (b - a) * (i as f32 / 4.0))], 0.02) } }
        Do::Key(k) => { run(&mut ui, &mut view, &mut raster, vec![Event::Key { key: *k, physical_key: None, pressed: true, repeat: false, modifiers: Default::default() }], 0.02); run(&mut ui, &mut view, &mut raster, vec![Event::Key { key: *k, physical_key: None, pressed: false, repeat: false, modifiers: Default::default() }], 0.02) }
        Do::Finger => run(&mut ui, &mut view, &mut raster, vec![Event::Touch { device_id: egui::TouchDeviceId(1), id: egui::TouchId(1), phase: egui::TouchPhase::Start, pos: egui::pos2(5.0, 5.0), force: None }], 0.02),
        Do::Hold(m) => { held.set(*m); run(&mut ui, &mut view, &mut raster, vec![Event::ModifiersChanged(*m)], 0.02) }
        Do::Type(t) => run(&mut ui, &mut view, &mut raster, vec![Event::Text((*t).into())], 0.02),
        Do::Wait(t) => run(&mut ui, &mut view, &mut raster, vec![], *t),
    } }
    for _ in 0..3 { run(&mut ui, &mut view, &mut raster, vec![], 0.05) }
    let Some((shapes, k)) = last else { return };
    let prims = ctx.tessellate(shapes, k);
    let (w, h) = (size.x as usize, size.y as usize);
    let mut px = if view.stage == Stage::Play { back.to_vec() } else { vec![[0.0; 3]; w * h] };
    if shot.name.ends_with("_day") { for c in px.iter_mut().flatten() { *c = (*c * 2.0 + 90.0).min(225.0) } }
    raster.paint(&mut px, w, h, k, &prims);
    let bytes: Vec<u8> = px.iter().flat_map(|p| p.map(|v| v.round().clamp(0.0, 255.0) as u8)).collect();
    let path = format!("{out}{}.png", shot.name);
    let mut e = png::Encoder::new(std::io::BufWriter::new(std::fs::File::create(&path).expect("a file")), w as u32, h as u32);
    e.set_color(png::ColorType::Rgb);
    e.set_compression(png::Compression::Fast);
    e.write_header().and_then(|mut w| w.write_image_data(&bytes)).expect("a picture");
}

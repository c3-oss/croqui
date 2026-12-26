//! Draws a place of a map off screen, with whatever is drawn already and boxes for the rest:
//! `cargo run -p ermo-paint --example still -- halfway 48 52 out.png --size 2560x1600 --zoom 1.2 --scale 0.75`. `--detail 0` is the plainest light. `--figures 1` measures how people stand out, `--hour 7.5` sets the time `--hand 1` gives the first one a light, `--cast 1` leaves that one alone in the place and `--count 1` skips the measuring. `--bodies` puts creatures in chosen poses, see `bodies`.
//! `--tour places.txt` draws one picture for each line of a file, each line with the words and flags of its own.
//! `--bursts explosion:3:0.2:50:100;...` shows bursts: the size, the seconds since they began (at most `--count` sixtieths) and the place. `--jets 50:100:53:100;...` are jets of flame from one place to another.
//! `--rays heat:50:100:58:100:0.7:0.6;laser:...` draws the strip of a beam and the beam over it: from, to, width of the strip, width of the beam (without it only the strip).
//! `--reliefs 0` leaves the reliefs out, as a slow line shows a place first.
//! `--casts trial.json` tries other `casts` for props: `{"mirror_tower_base": [{"at": [-2.7, -2.7, 2.7, 2.7], "to": 13.2, "round": true}]}`.
//! Without a place it is where one arrives, without a file it is `.build/look/paint_<map>.png`. `corner` is a made scene with every kind of light, `sparks` shows every particle, `crowd` is a fight that is too big.

use ermo_paint::*;
use std::path::{Path, PathBuf};

fn root() -> PathBuf { Path::new(env!("CARGO_MANIFEST_DIR")).join("..") }
fn file(path: &str) -> Vec<u8> { std::fs::read(root().join(path)).unwrap_or_default() }

struct Stage { p: Painter, s: Scene, seed: u32, bare: bool }
impl Stage {
    fn chance(&mut self) -> f32 { self.seed = self.seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223); (self.seed >> 9) as f32 / 8_388_608.0 }
    /// A sheet of the game, or nothing when it is not made yet.
    fn sheet(&mut self, path: &str) -> Option<SheetId> {
        let json = String::from_utf8(file(&format!("{path}.json"))).ok().filter(|j| !j.is_empty())?;
        match self.p.add_sheet(path, file(&format!("{path}.webp")), if self.bare { vec![] } else { file(&format!("{path}.relief.webp")) }, &json) { Ok(id) => Some(id), Err(e) => { eprintln!("{e}"); None } }
    }
    fn put(&mut self, sheet: Option<SheetId>, name: &str, x: f32, y: f32) -> Option<&mut Sprite> {
        let id = sheet?;
        let Some(f) = self.p.sheet(id).still(name, self.s.time as f32) else { eprintln!("no {name} in {}", self.p.sheet(id).name); return None };
        self.s.sprites.push(Sprite::at(id, f, x, y));
        self.s.sprites.last_mut()
    }
    fn body(&mut self, sheet: Option<SheetId>, anim: &str, facing: u8, t: f32, x: f32, y: f32) { if let Some(id) = sheet { let pose = self.p.sheet(id).pose(anim, facing, t); self.s.sprites.push(Sprite::body(id, pose, x, y)) } }
    /// Boxes and people made here, for places where the real pictures are missing.
    fn blocks(&mut self) -> SheetId {
        let (color, relief, json) = made();
        self.p.add_sheet("made", color, relief, &json).expect("the made sheet reads")
    }
    fn ground(&mut self, names: &[&str], w: u32, h: u32, f: impl Fn(f32, f32) -> u8) {
        let materials = names.iter().map(|n| Material::named(n, file(&format!("art/ground/{n}.webp")), if self.bare { vec![] } else { file(&format!("art/ground/{n}.relief.webp")) }).glowing(file(&format!("art/ground/{n}.glow.webp")))).collect();
        let cells: Vec<u8> = (0..w * h).map(|i| f((i % w) as f32 + 0.5, (i / w) as f32 + 0.5)).collect();
        self.p.set_ground(materials, w, h, &cells).expect("the ground is right");
    }
}

/// Boxes of several sizes, a post and a person, drawn from their shapes in the projection of the game.
fn made() -> (Vec<u8>, Vec<u8>, String) {
    const W: usize = 2048; const H: usize = 1024; const TOP: f32 = 5.0;
    let mut color = vec![0u8; W * H * 4];
    let mut deep = vec![[0.0f32; 4]; W * H];
    let mut frames = vec![];
    let mut names = vec![];
    // Name, half sizes, height, whether round, tone, glow of its front.
    let things: [(&str, f32, f32, f32, bool, [f32; 3], f32); 6] = [("crate", 0.5, 0.5, 0.9, false, [120.0, 96.0, 70.0], 0.0), ("counter", 1.6, 0.45, 1.05, false, [105.0, 110.0, 108.0], 0.0), ("wall", 2.4, 0.2, 3.0, false, [128.0, 122.0, 112.0], 0.0), ("post", 0.09, 0.09, 4.0, true, [92.0, 90.0, 90.0], 0.0), ("person", 0.23, 0.16, 1.78, true, [112.0, 92.0, 78.0], 0.0), ("screen", 0.55, 0.12, 1.7, false, [70.0, 150.0, 160.0], 1.0)];
    let mut left = 4usize;
    for (name, hx, hy, tall, round, tone, glow) in things {
        let (w, h) = (((hx + hy) * 160.0) as usize + 12, ((hx + hy) * 80.0 + tall * RISE) as usize + 12);
        let foot = (w as f32 / 2.0, h as f32 - (hx + hy) * 40.0 - 6.0);
        names.push(format!("\"{name}\":{}", frames.len()));
        frames.push(format!("[{left},4,{w},{h},{},{}]", foot.0, foot.1));
        for j in 0..h { for i in 0..w {
            // The first height, from the top, at which the line of sight is inside the thing.
            let (sx, sy) = (i as f32 + 0.5 - foot.0, j as f32 + 0.5 - foot.1);
            let mut z = tall;
            while z > 0.0 {
                let (x, y) = unproject(sx, sy, z);
                let slim = if name == "person" { if z > 1.52 { 0.5 } else if z > 1.42 { 0.35 } else if z < 0.85 { 0.72 } else { 1.0 } } else { 1.0 };
                let (u, v) = (x / (hx * slim), y / (hy * slim));
                let inside = if round { u * u + v * v <= 1.0 } else { u.abs() <= 1.0 && v.abs() <= 1.0 };
                if inside {
                    let n = if z >= tall - 0.004 { [0.0, 0.0] } else if round { let l = (u * u + v * v).sqrt().max(0.01); [u / l * 0.95, v / l * 0.95] } else if u > v { [0.97, 0.0] } else { [0.0, 0.97] };
                    let k = ((j + 4) * W + left + i) * 4;
                    let grain = (((x * 7.0).floor() + (z * 5.0).floor() * 3.0 + (y * 7.0).floor()) as i32).rem_euclid(3) as f32 * 0.07 + 0.86;
                    let skin = if name == "person" && z > 1.45 { [168.0, 126.0, 104.0] } else if name == "person" && z < 0.85 { [66.0, 70.0, 78.0] } else { tone };
                    for c in 0..3 { color[k + c] = (skin[c] * grain) as u8 }
                    color[k + 3] = 255;
                    deep[k / 4] = [n[0], n[1], z / TOP, if glow > 0.0 && n[1] > 0.5 && z > 0.8 { 1.0 } else { 0.0 }];
                    break;
                }
                z -= 0.004;
            }
        } }
        left += w + 6;
    }
    let (rw, rh) = (W / 2, H / 2);
    let mut relief = vec![0u8; rw * rh * 4 * 3];
    for plane in 0..4 { for j in 0..rh { for i in 0..rw {
        let mut v = 0.0; let mut n = 0.0;
        for (a, b) in [(0, 0), (1, 0), (0, 1), (1, 1)] { let k = (j * 2 + b) * W + i * 2 + a; if color[k * 4 + 3] > 0 { v += deep[k][plane]; n += 1.0 } }
        let v = if n > 0.0 { v / n } else { 0.0 };
        let byte = if plane < 2 { 127.5 + v * 127.5 } else { v * 255.0 } as u8;
        for c in 0..3 { relief[((plane * rh + j) * rw + i) * 3 + c] = byte }
    } } }
    let pack = |px: &[u8], w: usize, h: usize, kind| { let mut out = vec![]; image_webp::WebPEncoder::new(&mut out).encode(px, w as u32, h as u32, kind).expect("encodes"); out };
    (pack(&color, W, H, image_webp::ColorType::Rgba8), pack(&relief, rw, rh * 4, image_webp::ColorType::Rgb8), format!("{{\"size\":[{W},{H}],\"zmax\":{TOP},\"frames\":[{}],\"names\":{{{}}}}}", frames.join(","), names.join(",")))
}

/// A street corner out of made things: every kind of light, wet ground, water, a fire, a fight.
fn corner(g: &mut Stage) {
    let made = g.blocks();
    g.ground(&["concrete_wet", "mud", "water", "asphalt", "void"], 48, 48, |x, y| if x > 30.0 && y > 20.0 && y < 30.0 { 2 } else if (x - 24.0).abs() < 3.0 { 3 } else if x < 17.0 && y > 27.0 { 4 } else if y < 19.0 || x + y > 58.0 { 1 } else { 0 });
    let s = &mut g.s;
    s.time = 7.3;
    s.camera = Camera { x: 24.0, y: 24.0, zoom: 1.0, shake: 0.0 };
    s.sky = Sky { rain: 0.6, wet: 0.75, haze: 0.8, wind: [1.4, -0.6], ..Sky::default() };
    for (x, y) in [(20.0, 21.0), (28.0, 27.0)] { s.lamps.push(Lamp::new(x + 0.2, y + 0.2, 3.9, hex("ffb066"), 8.5)); s.matter.push(Matter::post(x, y, 0.09, 4.0)) }
    s.lamps.push(Lamp { power: 0.8, ..Lamp::new(26.0, 20.7, 1.3, hex("48d8e0"), 4.0) });
    s.lamps.push(Lamp { aim: 2.2, spread: 0.35, power: 1.2, ..Lamp::new(25.2, 22.2, 1.4, hex("dfe8ff"), 9.0) });
    s.emitters.push(Emitter::new(EmitterKind::Fire, 21.0, 25.0, 0.0, 1.0));
    s.emitters.push(Emitter::new(EmitterKind::Steam, 28.6, 22.0, 0.0, 1.0));
    s.marks.push(Mark { shape: Shape::Cone { radius: 3.4, aim: 1.6, spread: 0.6 }, x: 26.6, y: 23.4, color: hex("ff4a2a"), fill: 0.6, fade: 1.0 });
    s.marks.push(Mark { shape: Shape::Ring { radius: 0.5 }, x: 23.0, y: 24.6, color: hex("8fe0c8"), fill: 0.0, fade: 0.8 });
    s.reveal = Some(Reveal { x: 23.0, y: 24.6, radius: 2.2, amount: 1.0 });
    for (n, x, y) in [("post", 20.0, 21.0), ("post", 28.0, 27.0), ("wall", 22.5, 19.4), ("wall", 27.4, 19.4), ("screen", 26.0, 20.4), ("counter", 21.4, 22.6), ("crate", 19.0, 23.6), ("crate", 19.7, 24.4), ("wall", 24.4, 26.4), ("crate", 29.2, 24.2)] { g.put(Some(made), n, x, y); }
    for (x, y, hx, hy, h) in [(22.5, 19.4, 2.4, 0.2, 3.0), (27.4, 19.4, 2.4, 0.2, 3.0), (26.0, 20.4, 0.55, 0.12, 1.7), (21.4, 22.6, 1.6, 0.45, 1.05), (19.0, 23.6, 0.5, 0.5, 0.9), (19.7, 24.4, 0.5, 0.5, 0.9), (24.4, 26.4, 2.4, 0.2, 3.0), (29.2, 24.2, 0.5, 0.5, 0.9)] { g.s.matter.push(Matter::wall(x - hx, y - hy, x + hx, y + hy, h)) }
    for (x, y) in [(23.0, 24.6), (25.2, 22.4), (21.3, 21.8), (26.6, 23.4), (22.4, 26.8), (30.6, 25.2)] { let i = g.p.sheet(made).named("person").expect("a person"); g.s.sprites.push(Sprite { behind: f32::from(u8::from(x < 21.5)), ..Sprite::body(made, (i, false), x, y) }) }
}

/// Every kind of particle and burst, in rows.
fn sparks(g: &mut Stage) {
    g.ground(&["asphalt", "mud"], 48, 48, |x, _| u8::from(x > 24.0));
    g.s.time = 9.0;
    g.s.camera = Camera { x: 24.0, y: 24.0, zoom: 1.0, shake: 0.0 };
    g.s.sky = Sky { wet: 0.2, haze: 0.4, ..Sky::default() };
    let at = |i: usize| { let (a, b) = ((i % 7) as f32 * 2.5 - 7.5, (i / 7) as f32 * 2.7 - 6.6); (24.0 + a * std::f32::consts::FRAC_1_SQRT_2 + b * 1.0, 24.0 - a * std::f32::consts::FRAC_1_SQRT_2 + b * 1.0) };
    for (i, &k) in EmitterKind::ALL.iter().enumerate() { let (x, y) = at(i); g.s.emitters.push(Emitter::new(k, x, y, 0.2, 1.0)) }
}
/// More than a big fight has: what the painter has to manage at 60 pictures a second.
fn crowd(g: &mut Stage) {
    map(g, "halfway", None, 7, &serde_json::Value::Null);
    let made = g.blocks();
    let person = g.p.sheet(made).named("person").expect("a person");
    let (cx, cy) = (g.s.camera.x, g.s.camera.y);
    g.s.sprites.truncate(150); g.s.lamps.truncate(20);
    while g.s.sprites.len() < 400 { let (x, y) = (cx + (g.chance() - 0.5) * 22.0, cy + (g.chance() - 0.5) * 22.0); g.s.sprites.push(Sprite::body(made, (person, false), x, y)) }
    while g.s.lamps.len() < 60 { let (x, y, k) = (cx + (g.chance() - 0.5) * 20.0, cy + (g.chance() - 0.5) * 20.0, g.chance()); g.s.lamps.push(Lamp::new(x, y, 1.0 + k * 2.0, hex(if k < 0.5 { "ff9a50" } else { "70b8ff" }), 5.0 + k * 3.0)) }
    for i in 0..30 { let (x, y) = (cx + (g.chance() - 0.5) * 18.0, cy + (g.chance() - 0.5) * 18.0); g.s.emitters.push(Emitter::new(EmitterKind::ALL[i % EmitterKind::ALL.len()], x, y, 0.1, 1.5)) }
}

/// A place of a real map, with the props that are drawn and boxes for those that are not.
fn map(g: &mut Stage, name: &str, at: Option<(f32, f32)>, people: usize, casts: &serde_json::Value) {
    use serde_json::Value;
    use std::collections::HashMap;
    let read = |p: &str| -> Value { serde_json::from_slice(&file(p)).unwrap_or(Value::Null) };
    let num = |v: &Value| v.as_f64().unwrap_or(0.0) as f32;
    let list = |v: &Value| v.as_array().cloned().unwrap_or_default();
    let m = read(&format!("maps/out/{name}.json"));
    let (w, h) = (num(&m["w"]) as u32, num(&m["h"]) as u32);
    let names: Vec<String> = list(&m["ground"]["materials"]).iter().filter_map(|v| v.as_str().map(String::from)).collect();
    let cells = base64(m["ground"]["cells"].as_str().expect("a map with ground"));
    g.ground(&names.iter().map(String::as_str).collect::<Vec<_>>(), w, h, |x, y| cells[y as usize * w as usize + x as usize]);
    let at = at.unwrap_or((num(&m["start"][0]), num(&m["start"][1])));
    let sky = &m["sky"];
    let word = |k: &str| sky[k].as_str().unwrap_or("#808080").to_string();
    let grade: Vec<String> = list(&sky["grade"]).iter().map(|v| v.as_str().unwrap_or("#808080").to_string()).collect();
    let number = |k: &str, or: f32| sky[k].as_f64().map_or(or, |v| v as f32);
    let ash = number("ash", 0.0);
    g.s.sky = Sky { rain: number("rain", 0.0), ash: if name == "relay" { 0.0 } else { ash }, snow: if name == "relay" { ash } else { 0.0 }, dust: number("dust", 0.0), wind: [num(&sky["wind"][0]), num(&sky["wind"][1])], wet: number("wet", 0.0), inside: sky["inside"].as_bool().unwrap_or(false), spores: if name == "glasswood" { 0.6 } else { 0.0 }, ..Sky::of(&word("ambient"), &word("key"), &word("fog"), number("haze", 0.4), [&grade[0], &grade[1], &grade[2]], number("saturation", 1.0)) };
    for (to, p) in g.s.sky.roofs.iter_mut().zip(list(&m["places"]).iter().filter(|p| p["dry"].as_bool() == Some(true))) { *to = std::array::from_fn(|i| num(&p["area"][i])) }
    g.s.camera = Camera { x: at.0, y: at.1, zoom: 1.0, shake: 0.0 };
    g.s.time = 12.0;
    g.s.reveal = Some(Reveal { x: at.0, y: at.1, radius: 2.2, amount: 1.0 });
    let mut props: HashMap<String, Value> = HashMap::new();
    for f in std::fs::read_dir(root().join("content/props")).expect("props").flatten() { for p in list(&read(&format!("content/props/{}", f.file_name().to_string_lossy()))["props"]) { props.insert(p["id"].as_str().unwrap_or("").into(), p); } }
    let mut sheets: HashMap<String, Option<SheetId>> = HashMap::new();
    let made = g.blocks();
    let person = g.p.sheet(made).named("person").expect("a person");
    let lamp = |l: &Value, x: f32, y: f32, mirror: bool| { let a = [num(&l["at"][0]), num(&l["at"][1])]; let (dx, dy) = if mirror { (a[1], a[0]) } else { (a[0], a[1]) }; Lamp { power: l["power"].as_f64().unwrap_or(1.0) as f32, flicker: Flicker::named(l["flicker"].as_str().unwrap_or("")), ..Lamp::new(x + dx, y + dy, num(&l["at"][2]), hex(l["color"].as_str().unwrap_or("#ffffff")), num(&l["radius"])) } };
    let fx = |e: &Value, x: f32, y: f32, mirror: bool| { let a = [num(&e["at"][0]), num(&e["at"][1])]; let (dx, dy) = if mirror { (a[1], a[0]) } else { (a[0], a[1]) }; let kind = EmitterKind::named(e["kind"].as_str().unwrap_or("")); if kind.is_none() { eprintln!("unknown fx {}", e["kind"]) } kind.map(|k| Emitter { light: 0.0, ..Emitter::new(k, x + dx, y + dy, num(&e["at"][2]), e["size"].as_f64().unwrap_or(1.0) as f32) }) };
    let mut missing: HashMap<String, usize> = HashMap::new();
    for p in list(&m["props"]) {
        let (id, x, y, mirror) = (p[0].as_str().unwrap_or(""), num(&p[1]), num(&p[2]), num(&p[3]) > 0.5);
        if (x - at.0).abs() + (y - at.1).abs() > 48.0 { continue }
        let Some(prop) = props.get(id) else { *missing.entry(format!("prop {id}")).or_default() += 1; continue };
        let path = format!("art/{}", prop["sheet"].as_str().unwrap_or(""));
        let sheet = *sheets.entry(path.clone()).or_insert_with(|| g.sheet(&path));
        let flat = prop["flat"].as_bool().unwrap_or(false);
        let tall = num(&prop["tall"]);
        let frame = sheet.and_then(|s| g.p.sheet(s).still(prop["frame"].as_str().unwrap_or(""), 12.0).map(|f| (s, f)));
        let blocks: Vec<[f32; 4]> = list(&prop["blocks"]).iter().map(|b| { let v = [0, 1, 2, 3].map(|i| num(&b[i])); if mirror { [v[1], v[0], v[3], v[2]] } else { v } }).collect();
        match frame {
            Some((s, f)) => g.s.sprites.push(Sprite { mirror, flat, veil: !flat, sway: num(&prop["sway"]), ..Sprite::at(s, f, x, y) }),
            None => {
                *missing.entry(path).or_default() += 1;
                let i = g.p.sheet(made).named("crate").expect("a crate");
                if tall > 0.0 && tall < 3.0 { for b in &blocks { let k = (b[2] - b[0]).min(b[3] - b[1]).clamp(0.2, 3.0); g.s.sprites.push(Sprite { scale: k, ..Sprite::at(made, i, x + (b[0] + b[2]) / 2.0, y + (b[1] + b[3]) / 2.0) }) } }
            }
        }
        let casts = list(if casts[id].is_array() { &casts[id] } else { &prop["casts"] });
        if tall > 0.0 { for b in &blocks { g.s.matter.push(Matter::wall(x + b[0], y + b[1], x + b[2], y + b[3], tall).casting(prop["high"].as_f64().filter(|_| casts.is_empty()).map_or(tall, |h| h as f32))) } }
        for c in &casts { let v = [0, 1, 2, 3].map(|i| num(&c["at"][i])); let v = if mirror { [v[1], v[0], v[3], v[2]] } else { v }; g.s.matter.push(Matter::cast(x + v[0], y + v[1], x + v[2], y + v[3], num(&c["from"]), num(&c["to"]), c["round"].as_bool().unwrap_or(false))) }
        for l in list(&prop["lamps"]) { g.s.lamps.push(lamp(&l, x, y, mirror)) }
        for e in list(&prop["fx"]) { g.s.emitters.extend(fx(&e, x, y, mirror)) }
    }
    // Nothing stands where these are, so the air around them must not shine.
    for l in list(&m["lamps"]) { g.s.lamps.push(Lamp { air: 0.0, ..lamp(&l, 0.0, 0.0, false) }) }
    for e in list(&m["fx"]) { g.s.emitters.extend(fx(&e, 0.0, 0.0, false)) }
    let mut missing: Vec<_> = missing.into_iter().collect();
    missing.sort();
    println!("{} sprites, {} lamps, {} emitters, {} walls; missing {missing:?}", g.s.sprites.len(), g.s.lamps.len(), g.s.emitters.len(), g.s.matter.len());
    // Light and dark people and creatures, and stand-ins made here for whoever is not drawn yet.
    let cast: Vec<Option<SheetId>> = ["people/warden_m", "beasts/stray", "people/burner_f", "beasts/adjuster", "people/breaker_m", "beasts/stray_b", "people/medic_m"].iter().map(|p| g.sheet(&format!("art/{p}"))).collect();
    for i in 0..people.min(cast.len()) {
        let mut place = at;
        // Nobody stands inside a wall.
        while i > 0 && (place == at || g.s.matter.iter().any(|m| (place.0 - m.x).abs() < m.hx + 0.4 && (place.1 - m.y).abs() < m.hy + 0.4)) { place = (at.0 + (g.chance() - 0.5) * 13.0, at.1 + (g.chance() - 0.5) * 13.0) }
        let (x, y) = place;
        let n = g.s.sprites.len();
        g.body(cast[i], if i % 2 == 0 { "idle" } else { "walk" }, (i * 3 % 8) as u8, i as f32 * 0.37, x, y);
        if g.s.sprites.len() == n { g.s.sprites.push(Sprite::body(made, (person, false), x, y)) }
        if i == 0 { if let Some(s) = g.s.sprites.last_mut() { s.behind = 1.0 } }
    }
}
/// Creatures in chosen poses: `beasts/stray:run:5:0.3:48.5:52;people/porter:idle:1:0:50:51` is sheet, animation, facing, seconds, x, y and scale.
/// Each brings the scale, lamps and effects that `content/monsters` gives to its sheet.
fn bodies(g: &mut Stage, all: &str) {
    use serde_json::Value;
    let num = |v: &Value| v.as_f64().unwrap_or(0.0) as f32;
    let list = |v: &Value| v.as_array().cloned().unwrap_or_default();
    let kinds: Vec<Value> = std::fs::read_dir(root().join("content/monsters")).expect("monsters").flatten().flat_map(|f| list(&serde_json::from_slice::<Value>(&std::fs::read(f.path()).unwrap_or_default()).unwrap_or(Value::Null)["monsters"])).collect();
    for b in all.split(';').filter(|b| !b.is_empty()) {
        let part: Vec<&str> = b.split(':').collect();
        let n = |i: usize, or: f32| part.get(i).and_then(|v| v.parse().ok()).unwrap_or(or);
        let (anim, facing, x, y) = (part.get(1).copied().unwrap_or("idle"), n(2, 1.0) as u8, n(4, g.s.camera.x), n(5, g.s.camera.y));
        let kind = kinds.iter().find(|k| k["sheet"].as_str().is_some_and(|s| part[0].strip_prefix(s).is_some_and(|rest| matches!(rest, "" | "_b" | "_c"))));
        let scale = n(6, kind.and_then(|k| k["scale"].as_f64()).unwrap_or(1.0) as f32);
        let sheet = g.sheet(&format!("art/{}", part[0]));
        let before = g.s.sprites.len();
        g.body(sheet, anim, facing, n(3, 0.0), x, y);
        if let Some(s) = g.s.sprites.get_mut(before) { s.scale = scale; if anim == "die" { (s.layer, s.shadow) = (-1, 0.4) } }
        let Some(kind) = kind.filter(|_| anim != "die") else { continue };
        let (si, c) = (std::f32::consts::FRAC_PI_4 * f32::from(facing)).sin_cos();
        let turn = |at: &Value| (x + num(&at[0]) * c - num(&at[1]) * si, y + num(&at[0]) * si + num(&at[1]) * c, num(&at[2]));
        for l in list(&kind["lamps"]) { let (x, y, z) = turn(&l["at"]); g.s.lamps.push(Lamp { power: l["power"].as_f64().unwrap_or(1.0) as f32, flicker: Flicker::named(l["flicker"].as_str().unwrap_or("")), shadow: 0.6, ..Lamp::new(x, y, z * scale, hex(l["color"].as_str().unwrap_or("#ffffff")), num(&l["radius"])) }) }
        for e in list(&kind["fx"]) { let (x, y, z) = turn(&e["at"]); if let Some(k) = EmitterKind::named(e["kind"].as_str().unwrap_or("")) { g.s.emitters.push(Emitter { light: 0.0, ..Emitter::new(k, x, y, z, e["size"].as_f64().unwrap_or(1.0) as f32) }) } }
    }
}
fn base64(s: &str) -> Vec<u8> {
    let value = |c: u8| match c { b'A'..=b'Z' => c - b'A', b'a'..=b'z' => c - b'a' + 26, b'0'..=b'9' => c - b'0' + 52, b'+' => 62, b'/' => 63, _ => 64 };
    let bits: Vec<u8> = s.bytes().map(value).filter(|&v| v < 64).collect();
    bits.chunks(4).flat_map(|c| { let v = c.iter().fold(0u32, |a, &b| a << 6 | u32::from(b)) << (6 * (4 - c.len())); [(v >> 16) as u8, (v >> 8) as u8, v as u8].into_iter().take(c.len() * 3 / 4) }).collect()
}

fn ease(a: f32, b: f32, x: f32) -> f32 { let t = ((x - a) / (b - a)).clamp(0.0, 1.0); t * t * (3.0 - 2.0 * t) }
fn daylight(h: f32) -> f32 { ease(5.6, 8.6, h) * (1.0 - ease(17.6, 20.4, h)) }
/// The light of an hour, as the game has it.
fn at_hour(sky: &mut Sky, h: f32) {
    let day = daylight(h);
    let low = ease(4.8, 6.6, h) * (1.0 - ease(7.4, 9.6, h)) + ease(16.4, 18.2, h) * (1.0 - ease(19.0, 20.8, h));
    let round = ((h - 6.0) / 12.0).clamp(0.0, 1.0);
    let tint = |c: Rgb, dark: f32| { let t = day.max(low * 0.6); std::array::from_fn(|i| c[i] * ([0.72, 0.88, 1.16][i] * dark * (1.0 - t) + (1.0 + ([1.35, 0.92, 0.6][i] - 1.0) * low * 0.7) * t)) };
    (sky.ambient, sky.key, sky.fog) = (tint(sky.ambient, 0.5), tint(sky.key, 0.32), tint(sky.fog, 0.55));
    (sky.key_from, sky.key_height) = if day > 0.0 { (2.5 + round * 2.4, 0.32 + 0.5 * (round * std::f32::consts::PI).sin()) } else { (4.1, 0.75) };
    sky.key_soft = 0.45 + 0.3 * (1.0 - day);
}

/// How much brighter each person is than the ground around the feet, from the same moment with and without them.
fn figures(g: &mut Stage) {
    let light = |p: &[u8]| { let l = |v: u8| (f32::from(v) / 255.0).powf(2.2); l(p[0]) * 0.2126 + l(p[1]) * 0.7152 + l(p[2]) * 0.0722 };
    let people: Vec<usize> = g.s.sprites.iter().enumerate().filter(|(_, s)| s.rim > 0.0).map(|(i, _)| i).collect();
    g.p.quality.grain = false;
    let sky = g.s.sky;
    (g.s.sky.rain, g.s.sky.snow, g.s.sky.ash, g.s.sky.dust, g.s.sky.spores) = (0.0, 0.0, 0.0, 0.0, 0.0);
    let shot = |g: &mut Stage| { for _ in 0..8 { g.p.draw(&g.s, None) } g.p.read() };
    let with = shot(g);
    for &i in &people { g.s.sprites[i].flash = [0.0, 1.0, 0.0, 1.0] }
    let mask = shot(g);
    for &i in &people { (g.s.sprites[i].flash, g.s.sprites[i].fade) = ([0.0; 4], 0.0) }
    let without = shot(g);
    let eye = g.p.view(&g.s.camera);
    let mut least = f32::MAX;
    for &i in &people {
        g.s.sprites[i].fade = 1.0;
        let (x, y) = eye.to_screen(g.s.sprites[i].x, g.s.sprites[i].y, 0.0);
        let m = PX * eye.scale();
        let (mut figure, mut ground) = ((0.0, 0.0), (0.0, 0.0));
        for v in (y - 2.0 * m) as i32..(y + 0.5 * m) as i32 { for u in (x - m) as i32..(x + m) as i32 {
            if u < 0 || v < 0 || u >= with.w as i32 || v >= with.h as i32 { continue }
            let k = (v as u32 * with.w + u as u32) as usize * 4;
            let (dx, dy) = ((u as f32 - x) / m, (v as f32 - y) / m);
            if mask.px[k + 1] > with.px[k + 1].saturating_add(40) && mask.px[k + 1] > mask.px[k].saturating_add(40) { if dx.abs() < 0.6 { figure = (figure.0 + light(&with.px[k..]), figure.1 + 1.0) } continue }
            let r = dx.hypot(dy * 2.0);
            if (0.45..0.9).contains(&r) { ground = (ground.0 + light(&without.px[k..]), ground.1 + 1.0) }
        } }
        if figure.1 < 700.0 * eye.scale() || ground.1 < 300.0 { continue }
        let (figure, ground, pixels) = (figure.0 / figure.1, ground.0 / ground.1, figure.1);
        let ratio = figure / f32::max(ground, 1e-5);
        least = least.min(ratio.max(1.0 / ratio));
        println!("{:>7.3} {ratio:>6.2}  {} {}", ground, g.p.sheet(g.s.sprites[i].sheet).name, pixels);
    }
    println!("light of the ground, how many times brighter the figure is, who; the least contrast is {least:.2}");
    g.s.sky = sky;
    g.p.quality.grain = true;
}

/// Draws the same moment with several files of shaders in turn, so that whoever else uses the GPU disturbs all of them alike. `-` stands for the shaders of the build. `--shaders file.wgsl` draws with others.
fn against(g: &mut Stage, files: &str, rounds: usize, count: usize) {
    if !cfg!(debug_assertions) { panic!("only a dev build reads shaders from files") }
    let files: Vec<&str> = files.split(',').collect();
    let mut all: Vec<Vec<Vec<(&str, f32)>>> = vec![vec![]; files.len()];
    let start = g.s.time;
    for _ in 0..rounds { for (file, all) in files.iter().zip(&mut all) {
        // Nothing else runs in this program while it reads the name.
        unsafe { if *file == "-" { std::env::remove_var("PAINT_WGSL") } else { std::env::set_var("PAINT_WGSL", file) } }
        #[cfg(debug_assertions)]
        g.p.reshade();
        g.s.time = start;
        for i in 0..count + 6 { g.p.draw(&g.s, None); g.s.time += 1.0 / 60.0; let t = g.p.times(); if i >= 6 { all.push(t) } }
    } }
    for (file, all) in files.iter().zip(&all) {
        let middle = |mut v: Vec<f32>| { v.sort_by(f32::total_cmp); (v[0], v[v.len() / 4], v[v.len() / 2]) };
        let whole = middle(all.iter().map(|t| t.iter().map(|t| t.1).sum()).collect());
        let passes: Vec<String> = (0..all[0].len()).map(|k| (all[0][k].0, middle(all.iter().map(|t| t[k].1).collect()).1)).filter(|p| p.1 > 0.1).map(|(n, ms)| format!("{n} {ms:.2}")).collect();
        println!("{:16} least {:6.2} quarter {:6.2} middle {:6.2} | {}", Path::new(file).file_name().map_or("-".into(), |f| f.to_string_lossy()), whole.0, whole.1, whole.2, passes.join(", "));
    }
}

fn main() {
    let mut args: Vec<String> = std::env::args().skip(1).collect();
    let Some(i) = args.iter().position(|a| a == "--tour") else { return run(args) };
    let list: Vec<String> = args.drain(i..(i + 2).min(args.len())).collect();
    let text = std::fs::read_to_string(list.get(1).expect("--tour names a file")).expect("a list of places");
    for line in text.lines().filter(|l| !l.trim().is_empty()) { println!("{line}"); run(line.split_whitespace().map(String::from).chain(args.iter().cloned()).collect()) }
}
fn run(args: Vec<String>) {
    let (mut words, mut flags) = (vec![], std::collections::HashMap::new());
    let mut args = args.into_iter();
    while let Some(a) = args.next() { if let Some(f) = a.strip_prefix("--") { flags.insert(f.to_string(), args.next().unwrap_or_default()); } else { words.push(a) } }
    let name = words.first().map_or("corner", |s| s);
    let place: Vec<f32> = words.iter().skip(1).filter_map(|a| a.parse().ok()).collect();
    let at = place.first().copied().zip(place.get(1).copied());
    let flag = |f: &str, or: f32| flags.get(f).and_then(|v| v.parse().ok()).unwrap_or(or);
    let (w, h) = flags.get("size").and_then(|s| s.split_once('x')).and_then(|(w, h)| Some((w.parse().ok()?, h.parse().ok()?))).unwrap_or((1920, 1080));
    // Nothing else runs yet.
    if let Some(file) = flags.get("shaders") { unsafe { std::env::set_var("PAINT_WGSL", file) } }
    let instance = wgpu::Instance::new(wgpu::InstanceDescriptor::new_without_display_handle());
    let p = pollster::block_on(Painter::new(&instance, None, w, h)).expect("a GPU");
    let mut g = Stage { p, s: Scene::default(), seed: 9, bare: flags.get("reliefs").is_some_and(|v| v == "0") };
    g.p.quality.auto = false;
    g.p.quality.scale = flag("scale", 1.0);
    g.p.quality.detail = [Detail::Low, Detail::Normal, Detail::High][(flag("detail", 2.0) as usize).min(2)];
    match name { "corner" => corner(&mut g), "sparks" => sparks(&mut g), "crowd" => crowd(&mut g), _ => map(&mut g, name, at, flag("cast", 7.0) as usize, &flags.get("casts").and_then(|f| serde_json::from_slice(&std::fs::read(f).ok()?).ok()).unwrap_or_default()) }
    g.s.camera.zoom = flag("zoom", 1.0);
    if let Some(all) = flags.get("bodies") { bodies(&mut g, all) }
    let start = std::time::Instant::now();
    g.p.finish_loading();
    let loaded = start.elapsed();
    for e in g.p.complaints() { eprintln!("{e}") }
    // Light bounces from picture to picture, so the last of several is the one to look at.
    for b in 0..8 { g.p.draw(&g.s, None); g.s.time += 1.0 / 60.0; if b == 0 { g.s.bursts.clear() } }
    g.p.wait();
    if let Some(h) = flags.get("hour").and_then(|h| h.parse().ok()) { if !g.s.sky.inside { at_hour(&mut g.s.sky, h) } }
    if flags.contains_key("hand") {
        let day = flags.get("hour").and_then(|h| h.parse().ok()).map_or(0.0, daylight) * f32::from(!g.s.sky.inside);
        let c = g.s.camera;
        g.s.lamps.push(Lamp { power: 0.5 * (1.0 - 0.7 * day), shadow: 0.7, air: 0.0, ..Lamp::new(c.x + 0.9, c.y + 0.9, 2.3, hex("#ffdcae"), 9.0) });
    }
    g.p.measure();
    if flags.contains_key("timeline") { for _ in 0..3 { g.p.draw(&g.s, None); println!("{}", g.p.timeline().iter().map(|(n, a, b)| format!("{n} {a:.2}-{b:.2}")).collect::<Vec<_>>().join(", ")) } }
    if let Some(files) = flags.get("against") { against(&mut g, files, flag("rounds", 5.0) as usize, flag("count", 24.0) as usize); return }
    // Others use this GPU too, so the quickest of many pictures tells what a pass costs.
    let mut best: Vec<(&str, f32)> = vec![];
    let (mut whole, mut cpu) = (f32::MAX, f32::MAX);
    let count = flag("count", 30.0) as u32;
    let bursts: Vec<(u32, Burst)> = flags.get("bursts").map_or("", |s| s).split(';').filter_map(|b| {
        let mut w = b.split(':');
        let kind = BurstKind::named(w.next()?)?;
        let v: Vec<f32> = w.filter_map(|v| v.parse().ok()).collect();
        Some(((v[1] * 60.0) as u32 + 1, Burst::new(kind, v[2], v[3], 0.4, v[0]).to(v[2] + 1.0, v[3], 0.4)))
    }).collect();
    if let Some(all) = flags.get("rays") { for j in all.split(';') {
        let v: Vec<f32> = j.split(':').skip(1).filter_map(|v| v.parse().ok()).collect();
        let (dx, dy) = (v[2] - v[0], v[3] - v[1]);
        let heat = j.starts_with("heat");
        let color = if heat { [1.0, 0.42, 0.1] } else { [0.5, 0.95, 0.9] };
        g.s.marks.push(Mark { shape: Shape::Line { length: dx.hypot(dy), width: v[4], aim: dy.atan2(dx) }, x: v[0], y: v[1], color: hex("ff4a2a"), fill: 0.0, fade: 1.0 });
        if v.len() > 5 { g.s.beams.push(Beam { kind: if heat { BeamKind::Heat } else { BeamKind::Laser }, from: [v[0], v[1], 2.0], to: [v[2], v[3], 1.2], width: v[5], color, power: 1.0 }) }
    } }
    if let Some(all) = flags.get("jets") { for j in all.split(';') { let v: Vec<f32> = j.split(':').filter_map(|v| v.parse().ok()).collect(); g.s.beams.push(Beam { kind: BeamKind::Flame, from: [v[0], v[1], 1.0], to: [v[2], v[3], 0.6], width: 0.9, color: [1.0; 3], power: 1.0 }) } }
    for left in (1..=count).rev() {
        g.s.bursts = bursts.iter().filter(|b| b.0 == left).map(|b| b.1).collect();
        let before = std::time::Instant::now();
        g.p.draw(&g.s, None);
        cpu = cpu.min(before.elapsed().as_secs_f32() * 1e3);
        g.s.time += 1.0 / 60.0;
        let t = g.p.times();
        whole = whole.min(t.iter().map(|t| t.1).sum());
        if best.is_empty() { best = t } else { for (b, t) in best.iter_mut().zip(t) { b.1 = b.1.min(t.1) } }
    }
    println!("{} · {w} x {h} · {whole:.2} ms on the GPU, {:.2} by its quickest parts: {} · {cpu:.2} ms on the CPU · loaded in {loaded:.0?}", g.p.about, best.iter().map(|t| t.1).sum::<f32>(), best.iter().map(|t| format!("{} {:.2}", t.0, t.1)).collect::<Vec<_>>().join(", "));
    let shot = g.p.read();
    if flags.contains_key("figures") { figures(&mut g) }
    let out = words.iter().find(|a| a.ends_with(".png")).map_or_else(|| root().join(format!(".build/look/paint_{name}.png")), PathBuf::from);
    if let Some(dir) = out.parent() { std::fs::create_dir_all(dir).expect("a folder for pictures") }
    let mut e = png::Encoder::new(std::io::BufWriter::new(std::fs::File::create(&out).expect("a file")), shot.w, shot.h);
    e.set_color(png::ColorType::Rgba);
    e.write_header().and_then(|mut e| e.write_image_data(&shot.px)).expect("a picture");
    println!("{}", out.display());
}

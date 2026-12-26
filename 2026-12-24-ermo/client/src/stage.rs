//! Turns a map, its crowd and its hour into a scene for the renderer.

use crate::art::Art;
use crate::clay::Clay;
use crate::crowd::{Body, Pose};
use crate::path::Spot;
use crate::show::{Show, family};
use paint::{Emitter, EmitterKind, Lamp, Mark, Matter, Painter, Reveal, Rgb, Scene, Shape, SheetId, Sprite, View, hex};
use rules::content::{Effect, Emits, Family, Flicker as Kind, Goal, PropId, Quality, QuestId};
use rules::person::Progress;
use rules::wire::{Doing, Eid, Intro};
use rules::{Map, chance};
use std::collections::{HashMap, HashSet};
use std::sync::Arc;

pub struct Placed { pub prop: PropId, pub x: f32, pub y: f32, pub mirror: bool, seed: u32, /** Nothing stops feet under it and it hangs above heads. */ roof: bool, thin: bool }

/// A picture that the pointer can hit.
#[derive(Clone, Copy, Debug)]
pub struct Hit { pub id: Eid, pub sheet: SheetId, pub frame: u32, pub mirror: bool, pub foot: [f32; 2], pub scale: f32, pub head: [f32; 2], pub depth: f32, pub clay: bool }

/// `whole` waits for the end of the quest, not only for the touch.
struct Emptied { at: usize, full: PropId, empty: PropId, after: Vec<(QuestId, u8)>, whole: bool }

pub struct Stage {
    pub map: Arc<Map>,
    pub placed: Vec<Placed>,
    /// Props that look otherwise to whoever has done something in the place of their name: `<id>_empty`, or `<id>_lit` at the end of the quest.
    emptied: Vec<Emptied>,
    cells: Vec<u8>,
    roofs: HashMap<usize, f32>,
    pub hits: Vec<Hit>,
    /// Seconds since the client started when lightning struck last, and when it strikes next.
    bolt: (f64, f64),
    /// Where the shadow of one metre ends, by day and by the moon.
    sun: Spot,
    /// Where one stands. Foes near it are marked.
    here: Spot,
    /// How clearly one's own place is marked.
    pub ring: f32,
    /// How strongly one's own figure warns of a mark that lies over it.
    pub alarm: f32,
}

/// Light, sound and motion that belong to a moment of the day.
#[derive(Clone, Copy, Debug)]
pub struct Moment { pub now: f64, pub dt: f32, /** 0 to 24. */ pub hour: f32, /** Seconds into the silence of 04:10. */ pub silence: Option<f32>, pub steady: bool }

fn step(a: f32, b: f32, x: f32) -> f32 { let t = ((x - a) / (b - a)).clamp(0.0, 1.0); t * t * (3.0 - 2.0 * t) }
fn mix(a: Rgb, b: Rgb, t: f32) -> Rgb { std::array::from_fn(|i| a[i] + (b[i] - a[i]) * t) }
fn times(a: Rgb, b: Rgb) -> Rgb { std::array::from_fn(|i| a[i] * b[i]) }

/// How bright a lamp is now. Pictures that glow and the light around them follow the same number.
pub fn flicker(kind: Kind, m: &Moment, seed: u32) -> f32 {
    let noise = |n: u32| chance::chance(n as i32, seed as i32 & 0xffff, 17);
    if let Some(s) = m.silence {
        // Every lamp stumbles at the click, and then what never holds still does.
        if s < 0.55 || s > rules::numbers::ELEVEN - 0.3 { return if noise((m.now * 24.0) as u32) > 0.5 { 1.25 } else { 0.1 } }
        return 1.0;
    }
    if m.steady { return 1.0 }
    let t = m.now + f64::from(noise(1)) * 50.0;
    let wave = |f: f64| (t * f).sin() as f32;
    match kind {
        Kind::Steady => 1.0,
        Kind::Fire => 0.84 + 0.08 * wave(9.1) + 0.05 * wave(17.3) + 0.05 * wave(5.3) * wave(23.0),
        Kind::Failing => { let (slow, fast) = (noise((t * 0.9) as u32), noise((t * 21.0) as u32 ^ 77)); if slow > 0.42 { 1.0 - 0.06 * fast } else if fast > 0.45 { 0.75 } else { 0.06 } }
        Kind::Strobe => { let p = t.fract() as f32; if p < 0.05 || (0.12..0.17).contains(&p) { 1.6 } else { 0.0 } }
        Kind::Pulse => 0.3 + 0.7 * (0.5 + 0.5 * wave(2.2)),
        Kind::Beacon => 0.04 + 1.3 * (0.5 + 0.5 * wave(2.6)).powi(6),
    }
}

/// 0 at night and 1 in the middle of the day.
pub fn daylight(h: f32) -> f32 { step(5.6, 8.6, h) * (1.0 - step(17.6, 20.4, h)) }

/// What the pointer is on. Amber belongs to the quest.
const OVER: Rgb = [0.80, 0.86, 0.84];

/// How near it is to the middle of the day.
fn noon(h: f32) -> f32 { step(8.0, 12.0, h) * (1.0 - step(14.0, 17.5, h)) }

/// The air of a map at an hour. The day never gets further than a dull evening.
pub fn sky(map: &Map, m: &Moment) -> paint::Sky {
    let s = &map.sky;
    let snows = map.id.get().id == "relay";
    let of = paint::Sky::of(&s.ambient, &s.key, &s.fog, s.haze, [&s.grade[0], &s.grade[1], &s.grade[2]], s.saturation);
    let (ambient, key, fog) = (of.ambient, of.key, of.fog);
    let h = m.hour;
    let day = daylight(h);
    let low = step(4.8, 6.6, h) * (1.0 - step(7.4, 9.6, h)) + step(16.4, 18.2, h) * (1.0 - step(19.0, 20.8, h));
    let night = 1.0 - day;
    let mut roofs = [[0.0; 4]; 8];
    for (to, p) in roofs.iter_mut().zip(map.places.iter().filter(|p| p.dry)) { *to = p.area }
    let base = paint::Sky { rain: s.rain, ash: if snows { 0.0 } else { s.ash }, snow: if snows { s.ash } else { 0.0 }, dust: s.dust, wind: s.wind, wet: s.wet, inside: s.inside, roofs, ..of };
    if s.inside { return paint::Sky { ambient, key, key_from: 3.9, key_height: 1.1, key_soft: 0.9, ..base } }
    let cold = [0.72, 0.88, 1.16];
    let warm = [1.35, 0.92, 0.6];
    let round = (h - 6.0) / 12.0;
    let dim = 1.15 - key.iter().copied().fold(0.0, f32::max).min(1.0);
    let noon = noon(h) * dim * if snows { 0.4 } else { 1.0 };
    let tint = |c: Rgb, dark: f32, high: f32| mix(times(c, cold).map(|v| v * dark), times(c, mix([1.0; 3], warm, low * 0.7)).map(|v| v * (1.0 + high * noon)), day.max(low * 0.6));
    paint::Sky {
        ambient: tint(ambient, 0.5, 0.45), key: tint(key, 0.32, 0.9), fog: tint(fog, 0.55, 0.3),
        // The sun goes round behind the viewer's left shoulder; the moon stands still.
        key_from: if day > 0.0 { 2.5 + round.clamp(0.0, 1.0) * 2.4 } else { 4.1 },
        key_height: if day > 0.0 { 0.32 + 0.3 * (round.clamp(0.0, 1.0) * std::f32::consts::PI).sin() } else { 0.75 },
        key_soft: 0.45 + 0.3 * night,
        ..base
    }
}

pub fn loot_color(q: Quality) -> Rgb { hex(match q { Quality::Scrap => "#8a8a82", Quality::Plain => "#ddd6c2", Quality::Sound => "#90cc7c", Quality::Fine => "#79b4ec", Quality::Master => "#f0bd44", Quality::Named => "#f4834a" }) }

fn emitter(kind: &str) -> Option<EmitterKind> { EmitterKind::named(match kind { "vapour" | "vapor" => "steam", "frost_breath" => "frost", k => k }) }

/// Which sheet and frame shows a body, and at what scale.
pub struct Look { pub sheet: SheetId, pub frame: u32, pub mirror: bool, pub scale: f32, pub clay: bool }

/// Names of the sheets of a body, the main one first.
pub fn sheets(what: &Intro) -> [String; 3] {
    match what {
        Intro::Player { class, body, .. } => { let all = &class.get().sheets; [all.get(*body as usize).or(all.first()).cloned().unwrap_or_default(), String::new(), String::new()] }
        Intro::Monster { kind, .. } | Intro::Helper { kind, .. } => { let s = &kind.get().sheet; [s.clone(), format!("{s}_b"), format!("{s}_c")] }
        Intro::Npc { npc } => [npc.get().sheet.clone(), String::new(), String::new()],
        _ => Default::default(),
    }
}

/// What to play when a sheet lacks an animation. A creature that runs somebody over has a picture for it.
fn instead(name: &str, blow: bool, beast: bool) -> &'static [&'static str] { match name { "cast" if blow && !beast => &["cast", "attack"], "run" if blow && beast => &["charge", "run", "walk"], "cast" => &["special", "cast", "attack"], "shoot" => &["shoot", "attack"], "attack" => &["attack", "special"], "run" => &["run", "charge", "walk"], "work" => &["work", "cast"], "rest" => &["rest"], "walk" => &["walk", "run"], "die" => &["die"], "hit" => &["hit"], _ => &["idle"] } }

pub fn look(b: &Body, art: &mut Art, painter: &Painter, clay: &Clay, now: f64, hold: Option<f64>) -> Look {
    let names = sheets(&b.what);
    let scale = b.monster().map_or(1.0, |m| m.get().scale) * if matches!(&b.what, Intro::Monster { named: Some(_), boss: false, .. }) { 1.12 } else { 1.0 };
    let now = hold.unwrap_or(now);
    let mut first = art.sheet(&names[0]).filter(|s| painter.ready(*s));
    // A sibling that stands on its own is another coat of the same creature; one that does not holds more moves.
    let mut more = [None; 2];
    for (n, name) in names[1..].iter().enumerate() {
        let Some(s) = (!name.is_empty() && art.has(name)).then(|| art.sheet(name)).flatten().filter(|s| painter.ready(*s)) else { continue };
        if painter.sheet(s).anim("idle").is_none() { more[n] = Some(s) } else if b.id as usize % 3 == n + 1 { first = Some(s) }
    }
    // Whoever has a name of his own may have a coat of his own.
    if matches!(&b.what, Intro::Monster { named: Some(_), .. }) {
        let name = format!("{}_n", names[0]);
        if art.has(&name) && let Some(s) = art.sheet(&name).filter(|s| painter.ready(*s)) { first = Some(s) }
    }
    let Some(first) = first else {
        let (sheet, tall) = match (&b.what, family(b)) { (Intro::Loot { .. }, _) => (clay.sack, 1.0), (Intro::Node { .. } | Intro::Station { .. } | Intro::Portal { .. }, _) => (clay.thing, 1.0), (_, Family::Beast) => (clay.beast, b.height() / 0.85), (_, Family::Stale) => (clay.machine, b.height() / 1.2), _ => (clay.person, b.height() / 1.76) };
        let (frame, mirror) = painter.sheet(sheet).pose("idle", b.eighth(), 0.0);
        return Look { sheet, frame, mirror, scale: tall, clay: true };
    };
    let boss = b.monster().is_some();
    let drawn = |n: &'static str| [Some(first), more[0], more[1]].into_iter().flatten().find_map(|s| painter.sheet(s).anim(n).map(|a| (s, n, *a)));
    // A skill may have a picture of its own, named like it without the first word. One whose blow lands at its very end is only
    // the wind-up, and then the feet go on.
    let own = b.swing.filter(|s| now < s.ends() && b.alive() && !matches!(b.doing, Doing::Down)).and_then(|s| { let id = s.skill.get().id.as_str(); let name = id.split_once('_').map_or(id, |w| w.1); if ["run", "walk", "idle", "hit", "die"].contains(&name) { return None } Some((s, drawn(name)?)) });
    let mut whole = false;
    let (pose, found) = match own {
        Some((s, f)) if f.2.hit < 1.0 || now < s.lands() => { whole = true; (Pose::Blow(f.1, s), Some(f)) }
        _ => {
            let pose = b.pose_in(now, b.swing.filter(|_| own.is_none()));
            let list = match pose { Pose::Blow(n, _) => instead(n, true, boss), Pose::Clock(n, _) | Pose::Feet(n, _) => instead(n, false, boss) };
            (pose, list.iter().find_map(|n| drawn(n)))
        }
    };
    let Some((sheet, name, a)) = found else { let (frame, mirror) = painter.sheet(first).pose("idle", b.eighth(), now as f32); return Look { sheet: first, frame, mirror, scale, clay: false } };
    let at = |i: u32| a.step(b.eighth(), i);
    let (frame, mirror) = match pose {
        Pose::Clock(_, t) => a.pose(b.eighth(), t),
        Pose::Feet(_, far) => {
            let metres = if a.metres > 0.0 { a.metres } else { stride(b, name) * a.seconds() };
            if b.monster().is_some_and(|m| m.get().flies) { a.pose(b.eighth(), (now - b.came) as f32) } else { at(((far / metres.max(0.1)).rem_euclid(1.0) * a.n as f32) as u32) }
        }
        Pose::Blow(_, s) => { let hit = if a.hit > 0.0 { a.hit } else { match name { "shoot" => 0.33, "attack" | "cast" if !boss => 0.5, _ => 0.45 } }; at((if whole { s.whole(now, hit) } else { s.done(now, hit) } * a.n as f32) as u32) }
    };
    Look { sheet, frame, mirror, scale, clay: false }
}

fn stride(b: &Body, anim: &str) -> f32 { match b.monster() { Some(m) => m.get().speed[usize::from(anim == "run")].max(0.3), None => if anim == "run" { 4.5 } else { 1.5 } } }

impl Stage {
    pub fn new(map: Arc<Map>) -> Stage {
        let cells = map.cells().unwrap_or_default();
        let placed: Vec<Placed> = map.props.iter().enumerate().map(|(i, (prop, x, y, m))| {
            let p = prop.get();
            Placed { prop: *prop, x: *x, y: *y, mirror: *m == 1, seed: (i as u32).wrapping_mul(2_654_435_761), roof: p.blocks.is_empty() && !p.flat && (p.id.contains("deck") || p.fx.iter().any(|f| f.at[2] > 4.5) && p.lamps.iter().any(|l| l.at[2] > 4.0)), thin: p.blocks.iter().all(|b| (b[2] - b[0]).max(b[3] - b[1]) < 0.75) }
        }).collect();
        let emptied = placed.iter().enumerate().filter_map(|(i, p)| {
            let id = &p.prop.get().id;
            let (empty, whole) = PropId::find(&format!("{id}_empty")).map(|e| (e, false)).or_else(|| PropId::find(&format!("{id}_lit")).map(|e| (e, true)))?;
            let after: Vec<(QuestId, u8)> = QuestId::all().flat_map(|q| q.get().steps.iter().enumerate().filter(|(_, s)| matches!(&s.goal, Goal::Touch(m, place) if *m == map.id && *place == p.prop.get().id)).map(move |(n, _)| (q, n as u8)).collect::<Vec<_>>()).collect();
            (!after.is_empty()).then_some(Emptied { at: i, full: p.prop, empty, after, whole })
        }).collect();
        Stage { map, placed, emptied, cells, roofs: HashMap::new(), hits: vec![], bolt: (-9.0, 20.0), sun: [0.0; 2], here: [0.0; 2], ring: 1.0, alarm: 0.0 }
    }

    pub fn ground(&self, x: f32, y: f32) -> &str {
        if x < 0.0 || y < 0.0 || x as usize >= self.map.w || y as usize >= self.map.h { return "void" }
        self.cells.get(y as usize * self.map.w + x as usize).and_then(|c| self.map.ground.materials.get(*c as usize)).map_or("dirt", String::as_str)
    }
    /// Metres that a body stands under water here.
    pub fn depth(&self, x: f32, y: f32) -> f32 { match self.ground(x, y) { "water" => 0.42, "deep_water" => 1.2, "algae_floor" | "silt" => 0.1, "mud" | "snow_ash" => 0.05, _ => 0.0 } }

    /// Sheets of the map and the metres to the nearest thing that needs each, the nearest first.
    pub fn sheets(&self, at: Spot) -> Vec<(f32, String)> {
        let mut near: HashMap<&str, f32> = HashMap::new();
        for p in &self.placed { let d = (p.x - at[0]).hypot(p.y - at[1]); near.entry(&p.prop.get().sheet).and_modify(|n| *n = n.min(d)).or_insert(d); }
        for (n, x, y) in &self.map.nodes { let (p, _) = n.get().shown(*x, *y); let d = (x - at[0]).hypot(y - at[1]); near.entry(&p.get().sheet).and_modify(|n| *n = n.min(d)).or_insert(d); }
        for (n, x, y, _) in &self.map.npcs { let d = (x - at[0]).hypot(y - at[1]); near.entry(&n.get().sheet).and_modify(|n| *n = n.min(d)).or_insert(d); }
        let mut all: Vec<(f32, String)> = near.into_iter().map(|(n, d)| (d, n.to_string())).collect();
        for s in &self.map.spawns {
            let ([x, y, w, h], n) = (s.area, &s.monster.get().sheet);
            let d = (x - at[0]).max(at[0] - x - w).max(0.0).hypot((y - at[1]).max(at[1] - y - h).max(0.0));
            all.extend([n.clone(), format!("{n}_b"), format!("{n}_c")].map(|n| (d, n)));
        }
        all.sort_by(|a, b| a.0.total_cmp(&b.0));
        all
    }

    /// Shows each prop as this person has left it.
    pub fn left_by(&mut self, me: &rules::Character) {
        for e in &self.emptied {
            let done = e.after.iter().any(|(q, n)| match me.quests.get(q) { Some(Progress::On { step, .. }) => step > n && !e.whole, Some(Progress::Done { .. }) => true, None => false });
            self.placed[e.at].prop = if done { e.empty } else { e.full };
        }
    }

    /// Ground that throws the light of effects back.
    pub fn pale(&self, at: Spot) -> bool { matches!(self.ground(at[0], at[1]), "salt" | "salt_cracked" | "brine_crust" | "snow_ash" | "epoxy_frost") }

    pub fn used(&self) -> HashSet<String> { let mut all: HashSet<String> = self.placed.iter().map(|p| p.prop.get().sheet.clone()).collect(); all.extend(self.map.nodes.iter().map(|(n, x, y)| n.get().shown(*x, *y).0.get().sheet.clone())); all.insert("props/decals".into()); all }

    fn prop(&self, scene: &mut Scene, view: &View, prop: PropId, (x, y, mirror): (f32, f32, bool), seed: u32, art: &mut Art, painter: &Painter, m: &Moment, clay: &Clay) -> Option<Sprite> {
        let p = prop.get();
        let reach = p.lamps.iter().map(|l| l.radius).fold(4.0, f32::max) + 14.0;
        // A tall thing beyond the edge still throws its shadow into the picture.
        let high = p.casts.iter().map(|c| c.to).fold(p.high.unwrap_or(p.tall).max(p.tall), f32::max);
        let falls = || { let n = (self.sun[0].hypot(self.sun[1]) * high / 12.0).ceil().max(1.0); (1..=n as u32).any(|i| { let k = high * i as f32 / n; view.sees(x + self.sun[0] * k, y + self.sun[1] * k, 10.0) }) };
        if !view.sees(x, y, reach.max(high * 1.3 + 4.0)) && (p.blocks.is_empty() && p.casts.is_empty() || !falls()) { return None }
        let place = |at: &[f32; 3]| if mirror { [x + at[1], y + at[0], at[2]] } else { [x + at[0], y + at[1], at[2]] };
        let sheet = art.sheet(&p.sheet);
        let mut glow = 1.0;
        for (i, l) in p.lamps.iter().enumerate() {
            let k = flicker(l.flicker, m, seed ^ i as u32);
            if i == 0 { glow = k }
            if k < 0.02 { continue }
            let at = place(&l.at);
            if !view.sees(at[0], at[1], l.radius + at[2]) { continue }
            let mut lamp = Lamp::new(at[0], at[1], at[2], hex(&l.color), l.radius);
            lamp.power = l.power * k;
            // No glow in the air where the lamp itself has no picture.
            if sheet.is_none() { lamp.air = 0.0 }
            scene.lamps.push(lamp);
        }
        // Whatever has a speaker clicks on with the silence.
        if m.silence.is_some_and(|s| s > 0.55) && ["phone_booth", "speaker", "road_sign"].iter().any(|n| p.id.contains(n)) {
            let mut lamp = Lamp::new(x + 0.3, y + 0.3, p.tall.clamp(1.0, 3.0) * 0.8, hex("#b8e6dc"), 4.5);
            lamp.power = 0.8;
            scene.lamps.push(lamp);
            glow = 1.8;
        }
        for (i, f) in p.fx.iter().enumerate() { fx(scene, view, f, place(&f.at), seed ^ (i as u32 + 1) * 7919, !p.lamps.is_empty()) }
        if p.tall > 0.0 { for b in &p.blocks {
            let [a, b, c, d] = if mirror { [b[1], b[0], b[3], b[2]] } else { *b };
            let m = if c - a < 0.75 && d - b < 0.75 { Matter::post(x + (a + c) / 2.0, y + (b + d) / 2.0, ((c - a) + (d - b)) / 4.0, p.tall) } else { Matter::wall(x + a, y + b, x + c, y + d, p.tall) };
            scene.matter.push(m.casting(if p.casts.is_empty() { p.high.unwrap_or(p.tall) } else { p.tall }));
        } }
        for c in &p.casts {
            let [a, b, d, e] = if mirror { [c.at[1], c.at[0], c.at[3], c.at[2]] } else { c.at };
            scene.matter.push(Matter::cast(x + a, y + b, x + d, y + e, c.from, c.to, c.round));
        }
        let Some(sheet) = sheet else {
            if p.flat || !art.missing(&p.sheet) || p.blocks.is_empty() { return None }
            let all = p.blocks.iter().fold([f32::MAX, f32::MAX, f32::MIN, f32::MIN], |a, b| [a[0].min(b[0]), a[1].min(b[1]), a[2].max(b[2]), a[3].max(b[3])]);
            let (frame, scale) = clay.boxed(all[2] - all[0], all[3] - all[1], p.tall);
            return Some(Sprite { mirror, scale, tint: [0.3; 3], ..Sprite::at(clay.boxes, frame, x, y) });
        };
        let book = painter.sheet(sheet);
        let frame = book.still(&p.frame, m.now as f32)?;
        let f = book.frame(frame);
        if !view.sees(x, y, f.w.max(f.h) / paint::PX + 0.5) { return None }
        Some(Sprite { mirror, sway: p.sway, glow, flat: p.flat, veil: !p.flat, ..Sprite::at(sheet, frame, x, y) })
    }

    /// Fills the lists of the scene with everything that stands on the map.
    pub fn build(&mut self, scene: &mut Scene, view: &View, me: Eid, here: Spot, art: &mut Art, painter: &Painter, clay: &Clay, m: &Moment) {
        let (s, mut under) = (&scene.sky, vec![]);
        let long = if s.inside { 0.0 } else { (1.0 / s.key_height.max(0.1).tan()).min(3.0) };
        (self.sun, self.here) = ([-s.key_from.cos() * long, -s.key_from.sin() * long], here);
        for i in 0..self.placed.len() {
            let p = &self.placed[i];
            let Some(mut s) = self.prop(scene, view, p.prop, (p.x, p.y, p.mirror), p.seed, art, painter, m, clay) else { continue };
            if p.roof {
                let hides = covers(painter, view, &s, here, 1.0) || covers(painter, view, &s, here, 0.2);
                let to = if hides { 0.12 } else { 1.0 };
                let now = self.roofs.entry(i).or_insert(to);
                *now += (to - *now).clamp(-m.dt * 3.5, m.dt * 3.5);
                s.fade = *now;
                if hides { under.push(i) }
            }
            // What lies flat gives way to the foot of what stands on it.
            s.layer = i8::from(p.thin && !s.flat);
            scene.sprites.push(s);
        }
        for (i, l) in self.map.lamps.iter().enumerate() {
            if !view.sees(l.at[0], l.at[1], l.radius + l.at[2]) { continue }
            let mut lamp = Lamp::new(l.at[0], l.at[1], l.at[2], hex(&l.color), l.radius);
            lamp.power = l.power * flicker(l.flicker, m, 9000 + i as u32) * if self.map.sky.inside { 1.0 } else { 1.0 - 0.3 * noon(m.hour) };
            // Nothing shows where it hangs, so there is no glow in the air either.
            lamp.air = 0.0;
            scene.lamps.push(lamp);
        }
        for (i, f) in self.map.fx.iter().enumerate() { fx(scene, view, f, f.at, 5000 + i as u32, false) }
        scene.reveal = Some(Reveal { x: here[0], y: here[1], radius: 2.2, amount: 1.0 });
        let _ = me;
    }

    /// Draws a body, its lamps and what clings to it. Gives back where its head and foot are in the window.
    pub fn body(&mut self, scene: &mut Scene, view: &View, me: Eid, b: &Body, art: &mut Art, painter: &Painter, clay: &Clay, m: &Moment, over: bool, target: bool, hold: Option<f64>, light: Option<f32>) -> Option<([f32; 2], [f32; 2])> {
        let [x, y] = b.at;
        let tall = b.height();
        let point = |z: f32| { let p = view.to_screen(x, y, z); [p.0, p.1] };
        let (mut head, foot) = (point(tall + 0.15), point(0.0));
        if !view.sees(x, y, tall * 1.2 + 6.0) { return None }
        let now = m.now;
        let seed = b.id.wrapping_mul(40_503);
        match &b.what {
            Intro::Portal { open, .. } => { let k = 0.5 + 0.5 * (now * 2.0).sin() as f32; scene.marks.push(Mark { shape: Shape::Ring { radius: 1.1 + 0.15 * k }, x, y, color: if *open { [0.9, 0.68, 0.32] } else { [0.5, 0.2, 0.15] }, fill: 0.0, fade: 0.35 + 0.35 * k + if over { 0.3 } else { 0.0 } }); return Some((point(1.9), foot)) }
            Intro::Station { .. } => { if over { scene.marks.push(Mark { shape: Shape::Ring { radius: 1.0 }, x, y, color: OVER, fill: 0.0, fade: 0.6 }) } return Some((point(1.7), foot)) }
            Intro::Node { node, left, .. } => {
                let (prop, mirror) = node.get().shown(x, y);
                let Some(mut s) = self.prop(scene, view, prop, (x, y, mirror), seed, art, painter, m, clay) else { return Some((head, foot)) };
                if *left == 0 { s.tint = [0.45; 3]; s.glow = 0.0 } else if chance::chance((now * 0.4) as i32, b.id as i32, 3) > 0.35 {
                    let mut e = Emitter::new(EmitterKind::Glints, x, y, 0.5, 0.35);
                    (e.seed, e.power, e.light, e.tint) = (seed, 0.35, 0.0, [1.0, 0.85, 0.55]);
                    scene.emitters.push(e);
                }
                if over { s.outline = [OVER[0], OVER[1], OVER[2], 0.4]; s.tint = [1.15, 1.15, 1.12] }
                s.veil = false;
                self.hits.push(hit(b.id, &s, view, head, false));
                scene.sprites.push(s);
                return Some((head, foot));
            }
            Intro::Loot { item, quality, .. } => {
                let color = if item.is_some() { loot_color(*quality) } else { hex("#e8c25a") };
                let t = ((now - b.came) as f32 / 0.45).min(1.0);
                let z = (t * std::f32::consts::PI).sin() * 0.9 * (1.0 - t * 0.3);
                let picture = item.and_then(|i| { let (pack, name) = i.get().icon.rsplit_once('/')?; let sheet = art.sheet(&format!("icons/{pack}"))?; if !painter.ready(sheet) { return None } let book = painter.sheet(sheet); let f = book.named(name)?; Some(Sprite { scale: 46.0 / book.frame(f).h.max(1.0), ..Sprite::at(sheet, f, x, y) }) });
                let mut s = picture.unwrap_or_else(|| Sprite::at(clay.sack, painter.sheet(clay.sack).pose("idle", 1, 0.0).0, x, y));
                (s.z, s.shadow, s.rim, s.veil, s.layer) = (z, 0.8, 0.8, false, 1);
                let shine = 0.25 + 0.55 * f32::from(u8::from(over)) + 0.12 * (now * 2.4 + f64::from(seed % 7)).sin() as f32;
                s.outline = [color[0], color[1], color[2], shine];
                let rich = *quality >= Quality::Fine;
                let mut l = Lamp::new(x, y, 0.35 + z, color, if rich { 2.6 } else { 1.3 });
                (l.power, l.shadow, l.air) = (if rich { 0.55 } else { 0.22 }, 0.0, 0.0);
                scene.lamps.push(l);
                if rich { scene.beams.push(paint::Beam { kind: paint::BeamKind::Laser, from: [x, y, 0.1], to: [x, y, if *quality >= Quality::Master { 3.2 } else { 1.8 }], width: 0.05, color, power: 0.5 + 0.2 * (now * 3.0).sin() as f32 }) }
                self.hits.push(hit(b.id, &s, view, [foot[0], foot[1] - 24.0 * view.scale()], true));
                scene.sprites.push(s);
                return Some((point(0.5), foot));
            }
            _ => {}
        }

        let k = look(b, art, painter, clay, now, hold);
        let fade = b.fade(now) * if b.has(Effect::Hidden) { 0.35 } else { 1.0 };
        let flies = b.monster().is_some_and(|m| m.get().flies);
        let mut s = Sprite::body(k.sheet, (k.frame, k.mirror), x, y);
        (s.scale, s.fade) = (k.scale, fade);
        // Whoever has no picture yet is a dark shape.
        if k.clay { (s.tint, s.fade, s.rim) = ([0.12; 3], fade * 0.55, 0.0) }
        if target || light.is_some() && matches!(&b.what, Intro::Player { crew, .. } if *crew || b.id == me) { s.behind = 1.0 }
        // A blow moves the body a little, and it comes back.
        let hurt = (now - b.struck) as f32;
        if hurt < 0.25 { let push = 0.13 * (1.0 - hurt / 0.25).powi(2); s.x += b.knock[0] * push; s.y += b.knock[1] * push }
        // One sees the own blow through the blows of others.
        let (white, long) = if b.id == me { (0.03, 0.08) } else { (0.06, 0.13) };
        let lit = (now - b.flashed) as f32;
        // It gives light of its own, which is more by night.
        if lit < long { s.flash = [0.6, 0.56, 0.5, white * (0.5 + 0.5 * daylight(m.hour)) * (1.0 - lit / long)] }
        let wet = if flies { 0.0 } else { self.depth(x, y) * if b.died.is_some() { 0.4 } else { 1.0 } };
        s.sink = wet;
        // Who lies on the ground has the name just above.
        let tall = if b.monster().is_none() { tall.min(painter.sheet(k.sheet).zmax + 0.2) } else { tall };
        head = point(tall + 0.15 - wet);
        if wet > 0.3 && b.died.is_none() { let mut e = Emitter::new(EmitterKind::Wake, x, y, 0.0, 0.7 + b.girth()); (e.seed, e.power) = (seed, 0.3 + (b.speed / 4.0).min(1.0) * 0.7); scene.emitters.push(e) }
        if let Some(d) = b.died { let t = (now - d) as f32; s.rim = 0.5 * (1.0 - t / 2.0).max(0.0); s.glow = (1.0 - t * 1.5).max(0.0); s.shadow = 0.4; s.layer = -1; if k.clay { s.scale *= 1.0 - 0.45 * (t * 3.0).min(1.0) } }
        if b.has(Effect::Chill) { s.tint = [0.7, 0.9, 1.15] }
        if b.has(Effect::Poison) { s.tint = [0.8, 1.05, 0.65] }
        let foe = b.foe();
        if over && b.died.is_none() { s.outline = if foe { [0.72, 0.09, 0.04, 0.7] } else { [OVER[0], OVER[1], OVER[2], 0.6] } }
        let alarm = if b.id == me { self.alarm } else { 0.0 };
        // White at the height of the beat, red below: the marks and many machines are orange themselves.
        let hot = [1.3, 0.15 + 1.1 * alarm * alarm, 0.05 + 1.05 * alarm * alarm];
        if alarm > 0.0 { (s.outline, s.behind) = ([hot[0], hot[1], hot[2], 0.5 + 0.5 * alarm], 1.0) }
        if let Some(l) = b.monster().map(|m| m.get()) {
            let stale = l.family == Family::Stale;
            let still = m.silence.is_some() && stale;
            let (c, si) = rules::ahead(b.eighth());
            let turn = |at: &[f32; 3]| [x + at[0] * c - at[1] * si, y + at[0] * si + at[1] * c, at[2]];
            if b.died.is_none() {
                for (i, p) in l.lamps.iter().enumerate() {
                    let at = turn(&p.at);
                    let mut lamp = Lamp::new(at[0], at[1], at[2] * k.scale, hex(&p.color), p.radius);
                    lamp.power = p.power * fade * if still { 0.6 } else { flicker(p.flicker, m, seed ^ i as u32) };
                    lamp.shadow = 0.6;
                    scene.lamps.push(lamp);
                }
                if !still { for (i, f) in l.fx.iter().enumerate() { fx(scene, view, f, turn(&f.at), seed ^ (i as u32 + 3) * 77, true) } }
            } else if stale && b.died.is_some_and(|d| now - d < 8.0) { let mut e = Emitter::new(EmitterKind::Smoke, x, y, 0.3, 0.6); (e.seed, e.power) = (seed, 0.6); scene.emitters.push(e) }
        }
        if b.died.is_none() {
            let mut cling = |kind: EmitterKind, z: f32, size: f32, light: f32| { let mut e = Emitter::new(kind, x, y, z, size); (e.seed, e.light) = (seed ^ kind as u32, light); scene.emitters.push(e) };
            if b.has(Effect::Burn) { cling(EmitterKind::Fire, tall * 0.25, 0.6, 0.6) }
            if b.has(Effect::Poison) { cling(EmitterKind::Flies, tall * 0.7, 0.4, 0.0) }
            if b.has(Effect::Shocked) || b.has(Effect::Stun) || b.has(Effect::Hacked) { cling(EmitterKind::Arcs, tall * 0.4, 0.4 + b.girth() * 0.4, 0.3) }
            if b.has(Effect::Regen) { cling(EmitterKind::Heal, 0.1, 0.5, 0.0) }
            let mut ring = |color: Rgb, r: f32, fade: f32| scene.marks.push(Mark { shape: Shape::Ring { radius: b.girth() + r }, x, y, color, fill: 0.0, fade });
            if b.has(Effect::Marked) { ring([1.0, 0.3, 0.1], 0.35, 0.6 + 0.3 * (now * 6.0).sin() as f32) }
            if b.has(Effect::Shield) || b.has(Effect::Guard) { ring([0.45, 0.7, 0.95], 0.25, 0.55) }
            if b.has(Effect::Taunted) { ring([0.9, 0.6, 0.2], 0.15, 0.35) }
            // Fur and rust are the colours of the ground, so a foe is hard to find by its shape alone.
            let far = (x - self.here[0]).hypot(y - self.here[1]);
            if foe && far < 15.0 && !b.has(Effect::Hidden) && !b.has(Effect::Marked) { ring([0.78, 0.16, 0.08], 0.12, 0.42 * ((15.0 - far) / 4.0).min(1.0) * fade) }
        }
        if let Some(r) = light && b.alive() {
            let r = if b.has(Effect::Dark) { r / 3.0 } else { r };
            // Held high and towards the viewer, so that the ground is lit and the one who carries it is not burnt out.
            let (c, si) = rules::ahead(b.eighth());
            let hand = b.hand();
            let mut l = Lamp::new(x + c * 0.5 + 0.55, y + si * 0.5 + 0.55, 2.3, hex(if hand { "#7fb070" } else { "#ffdcae" }), if hand { 2.6 } else { r });
            (l.power, l.shadow, l.air) = (if hand { 0.4 } else { 0.5 } * (1.0 - 0.7 * if self.map.sky.inside { 0.0 } else { daylight(m.hour) }), 0.7, 0.0);
            scene.lamps.push(l);
        }
        // A faint ring says who one is, clearer where others stand close.
        if b.id == me && b.alive() && !matches!(b.doing, Doing::Down) {
            let (radius, color, fade) = if alarm > 0.0 { (0.42 + 0.16 * alarm, hot, 0.5 + 0.5 * alarm) } else { (0.42, [0.62, 0.72, 0.7], self.ring) };
            scene.marks.push(Mark { shape: Shape::Ring { radius }, x: s.x, y: s.y, color, fill: 0.0, fade });
        }
        if matches!(b.doing, Doing::Down) { scene.marks.push(Mark { shape: Shape::Ring { radius: 0.9 + 0.1 * (now * 4.0).sin() as f32 }, x, y, color: [1.0, 0.25, 0.15], fill: 0.0, fade: 0.8 }) }
        if !k.clay { let f = painter.sheet(k.sheet).frame(k.frame); let up = f.foot.1 * k.scale * view.scale(); if flies || b.monster().is_some() { head[1] = head[1].min(foot[1] - up.min(tall * paint::RISE * view.scale() * 1.5)) } }
        if b.died.is_none() { self.hits.push(hit(b.id, &s, view, head, k.clay)) }
        // Whoever dashes leaves a trail.
        let fast = b.going[0].hypot(b.going[1]);
        if fast > 0.1 && b.speed > 8.0 && b.died.is_none() && !flies && !k.clay { for i in 1..=2 {
            let back = i as f32 * 0.42 / fast;
            scene.sprites.push(Sprite { x: s.x - b.going[0] * back, y: s.y - b.going[1] * back, fade: 0.2 / i as f32 * fade, veil: true, shadow: 0.0, glow: 0.0, rim: 0.0, behind: 0.0, outline: [0.0; 4], tint: [1.5, 1.6, 1.75], ..s });
        } }
        // What is not wholly there lies over the finished light, or it would cover what is behind it.
        s.veil = s.fade < 0.99;
        scene.sprites.push(s);
        Some((head, foot))
    }

    /// Stains and things in the air.
    pub fn litter(&self, scene: &mut Scene, view: &View, show: &Show, art: &mut Art, painter: &Painter, now: f64) {
        for s in &show.stains {
            if now < s.born || !view.sees(s.at[0], s.at[1], 3.0) { continue }
            let Some(p) = PropId::find(&s.name) else { continue };
            let Some(sheet) = art.sheet(&p.get().sheet).filter(|i| painter.ready(*i)) else { continue };
            let Some(frame) = painter.sheet(sheet).named(&p.get().frame) else { continue };
            let age = (now - s.born) as f32;
            let mut d = Sprite::decal(sheet, frame, s.at[0], s.at[1], s.turn);
            (d.scale, d.fade) = (s.scale * (0.6 + 0.4 * (age / 0.25).min(1.0)), ((s.lasts - age) / 8.0).clamp(0.0, 1.0));
            scene.sprites.push(d);
        }
        for (name, at, z, size, seed) in show.thrown(now) {
            let Some(p) = PropId::find(name) else { continue };
            let Some(sheet) = art.sheet(&p.get().sheet).filter(|i| painter.ready(*i)) else { continue };
            let Some(frame) = painter.sheet(sheet).still(&p.get().frame, 0.0) else { continue };
            scene.sprites.push(Sprite { z, scale: size, mirror: ((now * 9.0) as u32 + seed) % 2 == 0, shadow: 0.7, veil: false, ..Sprite::at(sheet, frame, at[0], at[1]) });
        }
    }

    /// Far lightning over maps where it rains: how bright it is now.
    pub fn lightning(&mut self, now: f64, steady: bool) -> f32 {
        if self.map.sky.rain < 0.3 || self.map.sky.inside || steady { return 0.0 }
        if now > self.bolt.1 { self.bolt = (now, now + 45.0 + f64::from(chance::chance(now as i32, 3, 8)) * 90.0) }
        let t = (now - self.bolt.0) as f32;
        if t > 0.9 { 0.0 } else { ((1.0 - t / 0.12).max(0.0) + (1.0 - (t - 0.22).abs() / 0.1).max(0.0) * 0.7 + 0.15 * (1.0 - t / 0.9)) * 0.6 }
    }
}

fn hit(id: Eid, s: &Sprite, view: &View, head: [f32; 2], clay: bool) -> Hit { let f = view.to_screen(s.x, s.y, s.z); Hit { id, sheet: s.sheet, frame: s.frame, mirror: s.mirror, foot: [f.0, f.1], scale: s.scale * view.scale(), head, depth: s.x + s.y, clay } }

/// Whether the picture of a prop lies over a point at some height above a place.
fn covers(painter: &Painter, view: &View, s: &Sprite, at: Spot, z: f32) -> bool {
    let p = view.to_screen(at[0], at[1], z);
    let h = hit(0, s, view, [0.0; 2], false);
    s.x + s.y > at[0] + at[1] - 14.0 && under(painter, &h, [p.0, p.1])
}

/// Whether a window pixel is on a picture, by its alpha.
pub fn under(painter: &Painter, h: &Hit, p: [f32; 2]) -> bool {
    let f = painter.sheet(h.sheet).frame(h.frame);
    let (dx, dy) = ((p[0] - h.foot[0]) / h.scale, (p[1] - h.foot[1]) / h.scale);
    let (x, y) = (if h.mirror { f.foot.0 - dx } else { f.foot.0 + dx }, f.foot.1 + dy);
    x >= 0.0 && y >= 0.0 && x < f.w && y < f.h && painter.pick(h.sheet, h.frame, x, y)
}

fn fx(scene: &mut Scene, view: &View, f: &Emits, at: [f32; 3], seed: u32, lit: bool) {
    let Some(kind) = emitter(&f.kind) else { return };
    if !view.sees(at[0], at[1], at[2] + 6.0 + f.size) { return }
    let mut e = Emitter::new(kind, at[0], at[1], at[2], f.size);
    e.seed = seed;
    if lit { e.light = 0.0 }
    scene.emitters.push(e);
}

#[cfg(test)]
mod tests {
    use super::*;
    use rules::content::{MapId, MonsterId, content};

    fn moment(hour: f32, silence: Option<f32>, steady: bool) -> Moment { Moment { now: 3.3, dt: 0.016, hour, silence, steady } }

    #[test]
    fn lamps_stumble_at_the_click_and_then_hold_still() {
        let all = [Kind::Steady, Kind::Fire, Kind::Failing, Kind::Strobe, Kind::Pulse, Kind::Beacon];
        for k in all {
            assert_eq!(flicker(k, &moment(4.2, Some(4.0), false), 5), 1.0);
            assert_eq!(flicker(k, &moment(4.2, None, true), 5), 1.0);
        }
        let stumbles = (0..40).map(|i| flicker(Kind::Steady, &Moment { now: f64::from(i) * 0.05, ..moment(4.2, Some(0.2), false) }, 5)).fold([9.0f32, 0.0], |a, v| [a[0].min(v), a[1].max(v)]);
        assert!(stumbles[0] < 0.3 && stumbles[1] > 1.0, "{stumbles:?}");
    }

    #[test]
    fn a_creature_that_runs_somebody_over_is_shown_charging() {
        assert_eq!(instead("run", true, true)[0], "charge");
        assert_eq!(instead("run", false, true)[0], "run");
        assert_eq!(instead("run", true, false)[0], "run");
        assert_eq!(instead("cast", true, false)[0], "cast");
        assert_eq!(instead("cast", true, true)[0], "special");
    }

    #[test]
    fn everything_that_the_content_names_can_be_drawn() {
        let mut lost = std::collections::BTreeSet::new();
        for p in PropId::all() { for f in &p.get().fx { if emitter(&f.kind).is_none() { lost.insert(format!("{}: {}", p.get().id, f.kind)); } } }
        for m in MonsterId::all() { for f in &m.get().fx { if emitter(&f.kind).is_none() { lost.insert(format!("{}: {}", m.get().id, f.kind)); } } }
        assert!(content().mark != 0 && lost.is_empty(), "{lost:#?}");
    }

    #[test]
    fn the_first_container_is_empty_for_whoever_cut_its_seal() {
        content();
        let (id, q) = (rules::content::MapId::of("tether"), QuestId::of("a2_hum"));
        let path = concat!(env!("CARGO_MANIFEST_DIR"), "/../maps/out/tether.json");
        let map = Map::read(&std::fs::read_to_string(path).unwrap_or_else(|e| panic!("{path}: {e}"))).unwrap_or_else(|e| panic!("{path}: {e}"));
        let mut stage = Stage::new(map.into());
        let mut me = rules::Character::new("Wick".into(), rules::content::ClassId::all().next().unwrap(), 0, id, [10.0, 10.0]);
        let seal = q.get().steps.iter().position(|s| matches!(&s.goal, Goal::Touch(_, p) if p == "container_open")).expect("a step that cuts the seal") as u8;
        let mut empty = |p: Option<Progress>| { me.quests.clear(); if let Some(p) = p { me.quests.insert(q, p); } stage.left_by(&me); stage.placed.iter().filter(|p| p.prop.get().id == "container_open_empty").count() };
        // Others are empty from the first day on.
        let n = empty(None);
        assert_eq!([empty(None), empty(Some(Progress::On { step: seal, count: 0 })), empty(Some(Progress::On { step: seal + 1, count: 0 })), empty(Some(Progress::Done { at: 1 }))], [n, n, n + 1, n + 1]);
    }

    #[test]
    fn nights_are_darker_than_days_and_never_black() {
        for id in MapId::all() {
            let path = format!("{}/../maps/out/{}.json", env!("CARGO_MANIFEST_DIR"), id.get().id);
            let map = Map::read(&std::fs::read_to_string(&path).unwrap_or_else(|e| panic!("{path}: {e}"))).unwrap_or_else(|e| panic!("{path}: {e}"));
            let light = |h: f32| { let s = sky(&map, &moment(h, None, false)); assert!(s.ambient.iter().chain(&s.key).chain(&s.fog).all(|v| v.is_finite() && *v >= 0.0)); (0..3).map(|i| s.ambient[i] + s.key[i]).sum::<f32>() };
            let (noon, night) = (light(12.0), light(2.0));
            assert!(if map.sky.inside { (noon - night).abs() < 1e-5 } else { night < noon && night > noon * 0.15 }, "{}: {noon} by day, {night} by night", id.get().id);
        }
    }
}

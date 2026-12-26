//! The mixer, the ambience and the music.
//!
//! ```no_run
//! # fn fetch(_: &str) -> Vec<u8> { vec![] }
//! use ermo_sound::{self as sound, Mood, Sound};
//! let mut sound = Sound::new();
//! for name in sound::list::files_for("verge") { sound.load(&name, fetch(&format!("/audio/{name}.ogg"))) }
//! for name in ["rifle_shot", "roll"] { sound.first(name) } // What one's class does opens before the rest.
//! sound.wake(); // On the web: inside the first click or key.
//! // Every picture:
//! sound.scene(Mood { map: "verge", danger: 0.2, hour: 21.5, inside: false, eleven: false });
//! sound.around("generator", 9.0, -0.4); // For each prop with a `sound` in reach.
//! sound.play(sound::list::step("asphalt"), 1.0, 0.0, 0.0, 0.05);
//! sound.play("rifle_shot", 1.0, 0.3, 6.0, 0.04); // The `sound` of a skill.
//! sound.tick();
//! ```

pub mod bank;
pub mod list;
pub mod mix;
pub mod scene;

pub use list::{Beast, Bus, Stand, beast, files_for, hum, stands, step, tread};
pub use scene::{MAPS, Mood, Volumes};

use bank::{Bank, File, Flow, Take};
use cpal::traits::{DeviceTrait, HostTrait, StreamTrait};
use list::{LIST, file, find};
use mix::{Loop, Mixer, Order, Shot, Told};
use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::f32::consts::FRAC_PI_4;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, LazyLock, Mutex};
use std::time::Duration;

/// A piece of a cue: a sound, the seconds it waits, its loudness, its pitch and how long a loop lasts.
struct Part { entry: usize, wait: f32, loud: f32, pitch: f32, lasts: f32 }
static CUES: LazyLock<HashMap<&'static str, Vec<Part>>> = LazyLock::new(|| {
    include_str!("../../audio/cues.txt").lines().filter(|l| !l.starts_with('#')).filter_map(|l| l.split_once('=')).map(|(name, parts)| (name.trim(), parts.split_whitespace().map(|p| {
        let end = p.find(['@', '*', '~', ':']).unwrap_or(p.len());
        let mut part = Part { entry: find(&p[..end]).unwrap_or_else(|| panic!("no sound {p}")), wait: 0.0, loud: 1.0, pitch: 1.0, lasts: 0.0 };
        let mut rest = &p[end..];
        while !rest.is_empty() {
            let end = rest[1..].find(['@', '*', '~', ':']).map_or(rest.len(), |i| i + 1);
            let v = rest[1..end].parse().unwrap();
            match rest.as_bytes()[0] { b'@' => part.wait = v, b'*' => part.loud = v, b'~' => part.pitch = v, _ => part.lasts = v }
            rest = &rest[end..];
        }
        part
    }).collect())).collect()
});

/// The names of the cues, which `play` takes like any other.
pub fn cues() -> impl Iterator<Item = &'static str> { CUES.keys().copied() }
/// Whether `play` knows a name.
pub fn known(name: &str) -> bool { find(name).is_some() || CUES.contains_key(name) || file(name).is_some() }

/// What a creature lets hear before it uses a skill: the cue `warn/<skill>`, or the common sound of its wind-up.
pub fn warns(kind: &str, skill: &str) -> &'static str { cue(&format!("warn/{skill}")).unwrap_or_else(|| beast(kind, Beast::Windup)) }
/// What one hears when an effect such as `poison` begins on oneself: the cue `feel/<effect>`. Empty when it is silent.
pub fn feels(effect: &str) -> &'static str { cue(&format!("feel/{effect}")).unwrap_or("") }
fn cue(name: &str) -> Option<&'static str> { CUES.get_key_value(name).map(|c| *c.0) }

/// The files of a name or of every part of a cue, each once, as in `files_for`. None for what `play` does not know.
pub fn files_of(name: &str) -> Vec<String> {
    if let Some(entry) = find(name) { return LIST[entry].files().collect() }
    let Some(parts) = CUES.get(name) else { return file(name).map(|_| name.to_string()).into_iter().collect() };
    let entries: BTreeSet<usize> = parts.iter().map(|p| p.entry).collect();
    entries.into_iter().flat_map(|e| LIST[e].files()).collect()
}

fn gain(db: f32) -> f32 { 10f32.powf(db / 20.0) }

#[derive(Default)]
struct Inbox { orders: Vec<Order>, told: Told }
struct Device { inbox: Arc<Mutex<Inbox>>, broken: Arc<AtomicBool>, _stream: cpal::Stream }
enum Out { None, Device(Device), Studio(Box<Mixer>) }

/// Two long recordings on their way to the mixer.
struct Stream { line: u32, entries: [usize; 2], flows: [Flow; 2], sent: u64, done: bool }
struct Wanted { entry: usize, near: f32, pan: f32, loud: f32, age: u8 }
#[derive(Default, Clone)]
struct Now { map: String, danger: f32, hour: f32, inside: bool, eleven: bool }

/// Everything that sounds. Make one, `load` files into it, `wake` it, and call `tick` every picture.
pub struct Sound {
    out: Out,
    rate: f32,
    bank: Bank,
    takes: Vec<Vec<Option<Arc<Take>>>>,
    files: HashMap<usize, File>,
    /// When each take of an entry was last heard, by a count of all that was played.
    last: Vec<Vec<u64>>,
    /// The entry's last start, in seconds.
    begun: Vec<f64>,
    count: u64,
    orders: Vec<Order>,
    told: Told,
    noise: u32,
    now: Now,
    volumes: Volumes,
    beds: BTreeMap<u64, Wanted>,
    near: BTreeMap<usize, (f32, f32, f32)>,
    weather: Option<Stream>,
    song: Option<Stream>,
    lines: u32,
    rest: f64,
    drift: ([f32; 2], f64),
    spots: Vec<f64>,
    aims: [Option<[f32; 2]>; 2],
    retry: u32,
}

impl Default for Sound { fn default() -> Self { Sound::new() } }

const AROUND: u64 = 1 << 48;
const LINE: u64 = 1 << 49;
/// Seconds between two of a kind that is marked as seldom.
const SELDOM: f64 = 2.5;

impl Sound {
    /// Without a device. Files can be loaded at once.
    pub fn new() -> Sound {
        Sound { out: Out::None, rate: 48000.0, bank: Bank::default(), takes: LIST.iter().map(|e| vec![None; e.takes.max(1) as usize]).collect(), files: HashMap::new(), last: LIST.iter().map(|e| vec![0; e.takes.max(1) as usize]).collect(), begun: vec![-9.0; LIST.len()], count: 0, orders: vec![], told: Told::default(), noise: 0x2f6e_2b17, now: Now::default(), volumes: Volumes::default(), beds: BTreeMap::new(), near: BTreeMap::new(), weather: None, song: None, lines: 0, rest: 0.0, drift: ([1.0; 2], 0.0), spots: vec![], aims: [None; 2], retry: 0 }
    }

    /// One that mixes into memory, for tests and for `render`.
    pub fn studio(rate: f32) -> Sound { let mut s = Sound::new(); s.rate = rate; s.out = Out::Studio(Box::new(Mixer::new(rate))); s.settle(); s }

    /// Opens the device. Browsers allow it only inside a click or a key, so call it there, as often as you like.
    pub fn wake(&mut self) -> bool {
        if matches!(self.out, Out::None) && let Some((device, rate)) = Device::open() { self.rate = rate; self.out = Out::Device(device); self.settle() }
        self.awake()
    }
    pub fn awake(&self) -> bool { !matches!(self.out, Out::None) }

    /// Tells a new mixer what it has to know.
    fn settle(&mut self) {
        (self.weather, self.song, self.aims, self.told, self.rest) = (None, None, [None; 2], Told::default(), 1.5);
        self.drift.1 = 0.0;
        self.orders = vec![Order::Volumes(self.volumes), Order::Room(scene::place(&self.now.map).room), Order::Roof(f32::from(u8::from(self.now.inside)))];
        self.spots.clear();
    }

    /// Takes the bytes of `/audio/<name>.ogg`. The name may come with its folder and ending. Unknown names are ignored.
    pub fn load(&mut self, name: &str, bytes: impl Into<Arc<[u8]>>) {
        let name = name.trim_start_matches('/').trim_start_matches("audio/").trim_end_matches(".ogg");
        let Some((entry, take)) = file(name) else { return };
        let bytes = File(bytes.into());
        if LIST[entry].streams() { self.files.insert(entry, bytes); } else if self.takes[entry][take].is_none() { self.bank.push(entry, take, bytes) }
    }
    /// Whether some take of a name can sound already.
    pub fn has(&self, name: &str) -> bool { find(name).is_some_and(|i| self.holds(i)) }
    /// Whether all of a name, or every part of a cue, can sound already. False for what `play` does not know.
    pub fn ready(&self, name: &str) -> bool {
        if let Some(parts) = CUES.get(name) && find(name).is_none() { return parts.iter().all(|p| self.holds(p.entry)) }
        self.has(name) || file(name).is_some_and(|(entry, take)| self.takes[entry][take].is_some())
    }
    fn holds(&self, entry: usize) -> bool { self.files.contains_key(&entry) || self.takes[entry].iter().any(Option::is_some) }
    /// Opens waiting files for `budget`. `tick` spends 3 ms a picture on it: call this too while the picture is dark or a page loads.
    pub fn prepare(&mut self, budget: Duration) { for (entry, take, sound) in self.bank.work(budget) { self.takes[entry][take] = Some(sound) } }
    /// Opens a name or a cue before others, such as the skills of one's class. It may be said before the files come.
    pub fn first(&mut self, name: &str) {
        if let Some(entry) = find(name) { self.bank.hurry(entry) }
        for p in CUES.get(name).into_iter().flatten() { self.bank.hurry(p.entry) }
    }
    /// Files that wait to be opened.
    pub fn waits(&self) -> usize { self.bank.waits() }

    pub fn volumes(&mut self, v: Volumes) { if v != self.volumes { self.volumes = v; self.orders.push(Order::Volumes(v)) } }

    /// Plays a name of `names.txt`, one of its takes (`step/dirt_2`) or a cue of `cues.txt`.
    /// `volume` is 1 for what the catalogue says, `pan` goes from -1 to 1, `distance` is in metres and `spread` is how far the pitch may stray, such as 0.05.
    pub fn play(&mut self, name: &str, volume: f32, pan: f32, distance: f32, spread: f32) {
        let pitch = 1.0 + spread * (self.chance() * 2.0 - 1.0);
        if let Some(entry) = find(name) { self.start(entry, None, volume, pan, distance, pitch, 0.0, 0.0) }
        else if let Some(parts) = CUES.get(name) { for p in parts { self.start(p.entry, None, volume * p.loud, pan, distance, pitch * p.pitch, p.wait, p.lasts) } }
        else if let Some((entry, take)) = file(name) { self.start(entry, Some(take), volume, pan, distance, pitch, 0.0, 0.0) }
    }

    /// Keeps a loop sounding in a place: call it every picture with the same `id`. `near` is 1 beside it and 0 out of hearing.
    /// Another name under the same id fades over. An id that is not named for some pictures fades away.
    pub fn bed(&mut self, id: u64, name: &str, near: f32, pan: f32) {
        let Some(entry) = Self::looped(name) else { return };
        self.beds.insert(id, Wanted { entry, near: near.clamp(0.0, 1.0), pan, loud: 1.0, age: 0 });
    }

    /// The same for the many props of a map: call it every picture for each one in hearing, with its `sound`, its metres and its pan.
    /// Those that share a sound become one, as loud as the nearest and a little more.
    pub fn around(&mut self, name: &str, distance: f32, pan: f32) {
        let Some(entry) = Self::looped(name) else { return };
        let g = (1.0 - distance / LIST[entry].reach.max(1.0)).max(0.0).powi(2);
        if g <= 0.0 { return }
        let n = self.near.entry(entry).or_default();
        *n = (n.0.max(g), n.1 + g * pan, n.2 + g);
    }
    fn looped(name: &str) -> Option<usize> { find(name).or_else(|| find(&format!("loop/{name}"))).filter(|&i| LIST[i].takes == 0 && !LIST[i].streams()) }

    /// Where the listener is and how things stand.
    pub fn scene(&mut self, mood: Mood) {
        if mood.map != self.now.map { self.enter(mood.map) }
        if mood.inside != self.now.inside { self.orders.push(Order::Roof(f32::from(u8::from(mood.inside)))) }
        if mood.eleven != self.now.eleven {
            self.now.eleven = mood.eleven;
            if mood.eleven { self.orders.push(Order::Hush) }
            let name = if mood.eleven { "world/eleven_on" } else { "world/eleven_off" };
            for (wait, pan, metres, loud) in [(0.0, 0.0, 0.0, 1.0), (0.07, -0.7, 14.0, 0.9), (0.13, 0.8, 22.0, 0.9), (0.24, -0.2, 34.0, 0.9)] { if let Some(e) = find(name) { self.start(e, None, loud, pan, metres, 1.0, wait, 0.0) } }
        }
        (self.now.danger, self.now.hour, self.now.inside) = (mood.danger.clamp(0.0, 1.0), mood.hour, mood.inside);
    }

    fn enter(&mut self, map: &str) {
        for s in [self.weather.take(), self.song.take()].into_iter().flatten() { self.orders.push(Order::Aim { line: s.line, gains: [0.0; 2], seconds: 2.5, close: true }) }
        self.now.map = map.to_string();
        self.aims = [None; 2];
        self.orders.push(Order::Room(scene::place(map).room));
        self.rest = self.told.seconds + if map == "title" { 0.3 } else { 4.0 };
        self.spots.clear();
    }

    fn chance(&mut self) -> f32 { self.noise ^= self.noise << 13; self.noise ^= self.noise >> 17; self.noise ^= self.noise << 5; self.noise as f32 / u32::MAX as f32 }

    fn sides(pan: f32) -> [f32; 2] { let a = (pan.clamp(-1.0, 1.0) * 0.85 + 1.0) * FRAC_PI_4; [a.cos() * 1.35, a.sin() * 1.35].map(|v| v.min(1.0)) }
    fn wet(&self, entry: usize, far: f32) -> f32 { let room = scene::place(&self.now.map).room; room.wet * if LIST[entry].rings { 0.7 + far } else { 0.25 + 0.4 * far } }

    fn start(&mut self, entry: usize, take: Option<usize>, volume: f32, pan: f32, distance: f32, pitch: f32, wait: f32, lasts: f32) {
        let e = &LIST[entry];
        if e.streams() || (e.machine && self.now.eleven) || !self.awake() { return }
        let far = if e.reach > 0.0 { distance.max(0.0) / e.reach } else { 0.0 };
        if far >= 1.0 { return }
        let begins = self.told.seconds + f64::from(wait);
        if e.seldom && (begins - self.begun[entry]).abs() < SELDOM { return }
        let mut ready: Vec<usize> = (0..self.takes[entry].len()).filter(|&i| self.takes[entry][i].is_some()).collect();
        if ready.is_empty() { self.bank.hurry(entry); return }
        // One of the half that was not heard for the longest time.
        ready.sort_by_key(|&i| self.last[entry][i]);
        let half = ready.len().div_ceil(2);
        let pick = take.unwrap_or(ready[(self.chance() * half as f32) as usize % half]);
        self.count += 1;
        self.last[entry][pick] = self.count;
        self.begun[entry] = begins;
        let Some(take) = self.takes[entry][pick].clone() else { return };
        let loud = gain(e.level) * volume * (1.0 - far).powi(2) * (0.9 + self.chance() * 0.2);
        let shot = Shot { take, step: pitch.clamp(0.25, 4.0), sides: Self::sides(pan).map(|s| s * loud), cutoff: 17000.0 * 24f32.powf(-far) * if e.common() && e.bus == Bus::Effects { 0.45 + 0.55 * self.chance() } else { 1.0 }, wet: if e.bus == Bus::Interface { 0.0 } else { self.wet(entry, far) }, bus: e.bus, rank: e.rank, close: e.rank >= 5 && distance < 9.0 && e.bus == Bus::Effects, machine: e.machine, wait: (wait * self.rate) as u32, lasts: if lasts > 0.0 { (lasts * self.rate) as u32 } else { u32::MAX } };
        self.orders.push(Order::Shot(shot));
    }

    /// Once a picture: opens some of what was loaded, reads the long recordings ahead, and hands everything to the mixer.
    pub fn tick(&mut self) {
        self.prepare(Duration::from_millis(3));
        match &mut self.out {
            Out::None => { self.beds.clear(); self.near.clear(); return }
            Out::Device(d) => {
                if d.broken.load(Ordering::Relaxed) {
                    self.retry += 1;
                    if self.retry > 90 { self.retry = 0; if let Some((device, rate)) = Device::open() { self.rate = rate; self.out = Out::Device(device); self.settle() } }
                    self.orders.clear();
                    return;
                }
                if let Ok(inbox) = d.inbox.lock() { self.told = inbox.told }
            }
            Out::Studio(m) => self.told = m.told(),
        }
        self.weather();
        self.song();
        self.spots();
        self.loops();
        let orders = std::mem::take(&mut self.orders);
        match &mut self.out {
            Out::Device(d) => if let Ok(mut inbox) = d.inbox.lock() { if inbox.orders.len() < 4000 { inbox.orders.extend(orders) } },
            Out::Studio(m) => for o in orders { m.order(o) },
            Out::None => {}
        }
    }

    /// Fills `out` from a studio.
    pub fn render(&mut self, out: &mut [[f32; 2]]) { if let Out::Studio(m) = &mut self.out { m.fill(out) } }
    /// What a studio mixed since the last call, apart: effects, interface, loops, weather, music, echo. As loud as in the mix, before the limiter.
    pub fn stems(&mut self) -> Vec<[[f32; 2]; 6]> { if let Out::Studio(m) = &mut self.out { std::mem::take(m.tap.get_or_insert_default()) } else { vec![] } }
    /// Voices that sound now.
    pub fn voices(&self) -> usize { self.told.voices }

    fn loops(&mut self) {
        for (entry, (best, pan, sum)) in std::mem::take(&mut self.near) {
            let loud = (sum / best).sqrt().min(1.4);
            self.beds.insert(AROUND | entry as u64, Wanted { entry, near: best.sqrt(), pan: pan / sum, loud, age: 0 });
        }
        if self.now.eleven && let Some(entry) = find("loop/line") { self.beds.insert(LINE, Wanted { entry, near: 1.0, pan: 0.0, loud: 1.0, age: 0 }); }
        self.beds.retain(|_, b| { b.age += 1; b.age < 12 });
        let mut all = vec![];
        for (&id, b) in &self.beds {
            let e = &LIST[b.entry];
            let Some(take) = &self.takes[b.entry][0] else { self.bank.hurry(b.entry); continue };
            if b.near <= 0.0 || (e.machine && self.now.eleven) { continue }
            let loud = gain(e.level) * b.near * b.near * b.loud;
            all.push(Loop { id, take: take.clone(), sides: Self::sides(b.pan).map(|s| s * loud), cutoff: 17000.0 * 24f32.powf(b.near - 1.0), wet: self.wet(b.entry, 1.0 - b.near) * 0.5, from: (id.wrapping_mul(0x9e37_79b9_7f4a_7c15) >> 40) as f32 / 16_777_216.0 * 0.6 });
        }
        all.sort_by(|a, b| (b.sides[0] + b.sides[1]).total_cmp(&(a.sides[0] + a.sides[1])));
        all.truncate(14);
        self.orders.push(Order::Loops(all));
    }

    fn open(&mut self, names: [String; 2], loops: bool, bus: Bus) -> Option<Stream> {
        let entries = [find(&names[0])?, find(&names[1])?];
        let files = [self.files.get(&entries[0])?.clone(), self.files.get(&entries[1])?.clone()];
        self.lines += 1;
        self.orders.push(Order::Open { line: self.lines, bus });
        Some(Stream { line: self.lines, entries, flows: files.map(|f| Flow::new(f, loops, self.rate)), sent: 0, done: false })
    }

    /// Reads a stream ahead of the ears.
    fn feed(&mut self, s: &mut Stream) {
        let played = self.told.lines.iter().find(|l| l.0 == s.line).map_or(0, |l| l.1);
        let ahead = |s: &Stream| s.sent.saturating_sub(played) as f32 / self.rate;
        let turns = if ahead(s) < 1.0 { 5 } else { 1 };
        for _ in 0..turns {
            if s.done || ahead(s) > 3.0 { break }
            let n = (self.rate * 0.2) as usize;
            let mut parts = [vec![[0.0f32; 2]; n], vec![[0.0f32; 2]; n]];
            let more = [s.flows[0].read(&mut parts[0]), s.flows[1].read(&mut parts[1])];
            let part: Vec<[f32; 4]> = parts[0].iter().zip(&parts[1]).map(|(a, b)| [a[0], a[1], b[0], b[1]]).collect();
            s.sent += n as u64;
            s.done = !more[0] && !more[1];
            self.orders.push(Order::Feed { line: s.line, part });
        }
    }

    fn weather(&mut self) {
        let map = self.now.map.clone();
        if self.weather.is_none() && MAPS.contains(&map.as_str()) { self.weather = self.open([format!("amb/{map}_a"), format!("amb/{map}_b")], true, Bus::Ambience); self.aims[0] = None }
        let Some(mut s) = self.weather.take() else { return };
        self.feed(&mut s);
        let clock = self.told.seconds;
        let mut slow = 6.0;
        if clock >= self.drift.1 { self.drift = ([0.62 + 0.38 * self.chance(), 0.45 + 0.55 * self.chance()], clock + 14.0 + 16.0 * f64::from(self.chance())); slow = 11.0 }
        let aims = [0, 1].map(|k| { let e = &LIST[s.entries[k]]; if e.machine && self.now.eleven { 0.0 } else { gain(e.level) * self.drift.0[k] * if self.now.eleven { 0.3 } else { 1.0 } } });
        if self.aims[0] != Some(aims) {
            let first = self.aims[0].is_none();
            self.orders.push(Order::Aim { line: s.line, gains: aims, seconds: if first { 3.0 } else if self.now.eleven { 0.12 } else { slow }, close: false });
            self.aims[0] = Some(aims);
        }
        self.weather = Some(s);
    }

    /// A piece plays, then the place is alone for a minute or two. A fight brings the piece back at once.
    fn song(&mut self) {
        let map = self.now.map.clone();
        let (clock, danger) = (self.told.seconds, self.now.danger);
        if self.song.is_none() && !self.now.eleven && (clock >= self.rest || (danger > 0.45 && clock >= self.rest - 60.0)) {
            let names = if map == "title" { ["music/title".to_string(), "music/title".to_string()] } else { [format!("music/{map}_calm"), format!("music/{map}_danger")] };
            self.song = self.open(names, false, Bus::Music);
            self.aims[1] = None;
        }
        let Some(mut s) = self.song.take() else { return };
        self.feed(&mut s);
        let d = (danger * 20.0).round() / 20.0;
        let (up, down) = if map == "title" { (0.0, 1.0) } else { (((d - 0.15) / 0.6).clamp(0.0, 1.0) * FRAC_PI_4 * 2.0).sin_cos() };
        let aims = if self.now.eleven { [0.0; 2] } else { [down.max(0.25 * up) * gain(LIST[s.entries[0]].level), up * gain(LIST[s.entries[1]].level)] };
        if s.done { self.rest = clock + if map == "title" { 12.0 } else { 70.0 + 70.0 * f64::from(self.chance()) } }
        if self.aims[1] != Some(aims) || s.done {
            let rises = self.aims[1].is_none_or(|a| aims[1] > a[1]);
            self.orders.push(Order::Aim { line: s.line, gains: aims, seconds: if self.now.eleven { 0.15 } else if rises { 1.2 } else { 4.0 }, close: s.done });
            self.aims[1] = Some(aims);
        }
        if !s.done { self.song = Some(s) }
    }

    fn spots(&mut self) {
        let clock = self.told.seconds;
        let all = scene::place(&self.now.map).spots;
        if self.spots.len() != all.len() { self.spots = all.iter().map(|s| clock + 2.0 + f64::from(s.every * self.chance())).collect() }
        for (i, s) in all.iter().enumerate() {
            if clock < self.spots[i] { continue }
            self.spots[i] = clock + f64::from(s.every * (0.35 + 1.3 * self.chance()));
            let dark = self.now.hour >= 19.0 || self.now.hour < 6.0;
            if self.now.danger > 0.4 || self.now.eleven || (s.night && !dark) { continue }
            let (metres, pan, pitch) = (s.from + (s.to - s.from) * self.chance(), self.chance() * 1.8 - 0.9, 0.93 + self.chance() * 0.14);
            if let Some(e) = find(s.name) { self.start(e, None, 1.0, pan, metres, pitch, 0.0, 0.0) }
        }
    }
}

/// Whether the stream is lost. The device also reports what it goes on after, an overload even from the thread of the sound.
fn ends(kind: cpal::ErrorKind) -> bool { !matches!(kind, cpal::ErrorKind::Xrun | cpal::ErrorKind::DeviceChanged | cpal::ErrorKind::RealtimeDenied) }

impl Device {
    fn open() -> Option<(Device, f32)> {
        let device = cpal::default_host().default_output_device()?;
        let config: cpal::StreamConfig = device.default_output_config().ok()?.into();
        let (channels, rate) = (config.channels as usize, config.sample_rate as f32);
        let (inbox, broken) = (Arc::new(Mutex::new(Inbox::default())), Arc::new(AtomicBool::new(false)));
        let (own, fault, mut mixer) = (inbox.clone(), broken.clone(), Mixer::new(rate));
        let (mut orders, mut block) = (Vec::new(), vec![[0.0f32; 2]; 256]);
        let stream = device.build_output_stream::<f32, _, _>(config, move |out: &mut [f32], _| {
            // The picture never makes the sound wait.
            if let Ok(mut inbox) = own.try_lock() { std::mem::swap(&mut inbox.orders, &mut orders); inbox.told = mixer.told() }
            for o in orders.drain(..) { mixer.order(o) }
            for part in out.chunks_mut(channels * 256) {
                let n = part.len() / channels;
                mixer.fill(&mut block[..n]);
                for (frame, s) in part.chunks_mut(channels).zip(&block) {
                    for (i, v) in frame.iter_mut().enumerate() { *v = match (channels, i) { (1, _) => (s[0] + s[1]) / 2.0, (_, 0 | 1) => s[i], _ => 0.0 } }
                }
            }
        }, move |e| if ends(e.kind()) { eprintln!("sound: {e}"); fault.store(true, Ordering::Relaxed) }, None).ok()?;
        stream.play().ok()?;
        Some((Device { inbox, broken, _stream: stream }, rate))
    }
}

#[cfg(test)]
mod tests {
    use cpal::ErrorKind::*;

    #[test]
    fn an_overload_does_not_end_the_sound() {
        assert!([Xrun, DeviceChanged, RealtimeDenied].into_iter().all(|k| !super::ends(k)));
        assert!([DeviceNotAvailable, StreamInvalidated, BackendError, Other].into_iter().all(super::ends));
    }
}

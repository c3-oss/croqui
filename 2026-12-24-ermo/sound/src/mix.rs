//! What runs beside the device: voices, loops, long recordings, the echo of the room and the limiter.

use crate::bank::Take;
use crate::list::Bus;
use crate::scene::{Room, Volumes};
use std::collections::VecDeque;
use std::f32::consts::TAU;
use std::sync::Arc;

const BLOCK: usize = 64;
const VOICES: usize = 36;
/// Brings a mix at the levels of the catalogue up to the limiter.
const MAKE: f32 = 3.2;
type Pair = [f32; 2];

/// A sound that starts now.
pub struct Shot { pub take: Arc<Take>, pub step: f32, pub sides: Pair, pub cutoff: f32, pub wet: f32, pub bus: Bus, pub rank: u8, pub close: bool, pub machine: bool, /** Moments before it starts. */ pub wait: u32, /** Moments it lasts at most. */ pub lasts: u32 }
/// A loop as it should be now.
#[derive(Clone)]
pub struct Loop { pub id: u64, pub take: Arc<Take>, pub sides: Pair, pub cutoff: f32, pub wet: f32, pub from: f32 }

pub enum Order {
    Shot(Shot),
    /// Every loop that sounds. The others fade away.
    Loops(Vec<Loop>),
    /// Two long recordings that run together.
    Open { line: u32, bus: Bus },
    Feed { line: u32, part: Vec<[f32; 4]> },
    /// The levels to reach, and in how many seconds. The line goes when it ends in silence.
    Aim { line: u32, gains: Pair, seconds: f32, close: bool },
    Room(Room),
    Volumes(Volumes),
    /// Under a roof, from 0 to 1.
    Roof(f32),
    /// Cuts what machines are saying.
    Hush,
}

/// What the mixer tells back.
#[derive(Clone, Copy, Default)]
pub struct Told { pub seconds: f64, /** Lines and the moments they have played. */ pub lines: [(u32, u64); 6], pub voices: usize }

struct Voice { shot: Shot, left: u32, place: f64, low: [Pair; 2], fade: f32 }
struct Bed { now: Loop, place: f64, gain: Pair, low: Pair, gone: bool }
struct Line { id: u32, bus: Bus, queue: VecDeque<Vec<[f32; 4]>>, at: usize, left: usize, played: u64, gains: Pair, aims: Pair, slope: f32, close: bool, dry: f32 }

pub struct Mixer {
    rate: f32, voices: Vec<Voice>, beds: Vec<Bed>, lines: Vec<Line>, volumes: Volumes, open: [f32; 4], roof: f32, roof_aim: f32, roof_low: Pair,
    echo: Echo, fight: f32, limit: Limit, dc: Pair, clock: f64,
    /// The parts of the mix, kept for whoever measures.
    pub tap: Option<Vec<[Pair; 6]>>,
}

fn pole(hz: f32, rate: f32) -> f32 { 1.0 - (-TAU * hz.min(rate * 0.45) / rate).exp() }
fn slider(v: f32) -> f32 { v.clamp(0.0, 1.0).powi(2) }

impl Mixer {
    pub fn new(rate: f32) -> Mixer { Mixer { rate, voices: Vec::with_capacity(VOICES + 1), beds: vec![], lines: vec![], volumes: Volumes::default(), open: [0.0; 4], roof: 0.0, roof_aim: 0.0, roof_low: [0.0; 2], echo: Echo::new(rate), fight: 0.0, limit: Limit::new(rate), dc: [0.0; 2], clock: 0.0, tap: None } }

    pub fn told(&self) -> Told {
        let mut lines = [(0, 0); 6];
        for (to, l) in lines.iter_mut().zip(&self.lines) { *to = (l.id, l.played) }
        Told { seconds: self.clock, lines, voices: self.voices.len() }
    }

    pub fn order(&mut self, order: Order) {
        match order {
            Order::Shot(shot) => {
                if self.voices.len() >= VOICES {
                    let worth = |rank: u8, sides: Pair, part: f32| f32::from(rank) + 10.0 * (sides[0].max(sides[1]) * (1.0 - part * 0.8)).max(1e-5).log10() * 0.2;
                    let worst = self.voices.iter().enumerate().map(|(i, v)| (i, worth(v.shot.rank, v.shot.sides, v.place as f32 / v.shot.take.len() as f32))).min_by(|a, b| a.1.total_cmp(&b.1));
                    match worst { Some((i, w)) if w < worth(shot.rank, shot.sides, 0.0) => { self.voices.swap_remove(i); } _ => return }
                }
                self.voices.push(Voice { left: shot.lasts, shot, place: 0.0, low: [[0.0; 2]; 2], fade: 1.0 });
            }
            Order::Loops(all) => {
                for b in &mut self.beds { b.gone = true }
                for l in all {
                    match self.beds.iter_mut().find(|b| b.now.id == l.id && Arc::ptr_eq(&b.now.take, &l.take)) {
                        Some(b) => { b.now = l; b.gone = false }
                        None => { let place = f64::from(l.from) * l.take.len() as f64; self.beds.push(Bed { now: l, place, gain: [0.0; 2], low: [0.0; 2], gone: false }) }
                    }
                }
            }
            Order::Open { line, bus } => self.lines.push(Line { id: line, bus, queue: VecDeque::new(), at: 0, left: 0, played: 0, gains: [0.0; 2], aims: [0.0; 2], slope: 1.0, close: false, dry: 0.0 }),
            Order::Feed { line, part } => if let Some(l) = self.lines.iter_mut().find(|l| l.id == line) { l.left += part.len(); l.queue.push_back(part) },
            Order::Aim { line, gains, seconds, close } => if let Some(l) = self.lines.iter_mut().find(|l| l.id == line) { l.aims = gains; l.slope = (gains[0] - l.gains[0]).abs().max((gains[1] - l.gains[1]).abs()).max(1e-3) / (seconds.max(0.01) * self.rate); l.close = close },
            Order::Room(room) => self.echo.set(room, self.rate),
            Order::Volumes(v) => self.volumes = v,
            Order::Roof(r) => self.roof_aim = r,
            Order::Hush => for v in &mut self.voices { if v.shot.machine { v.fade = 0.9985 } },
        }
    }

    pub fn fill(&mut self, out: &mut [Pair]) { for part in out.chunks_mut(BLOCK) { self.block(part) } }

    fn block(&mut self, out: &mut [Pair]) {
        let n = out.len();
        let dt = n as f32 / self.rate;
        let (mut fx, mut ui, mut amb, mut music, mut wet) = ([[0.0f32; 2]; BLOCK], [[0.0f32; 2]; BLOCK], [[0.0f32; 2]; BLOCK], [[0.0f32; 2]; BLOCK], [[0.0f32; 2]; BLOCK]);

        let mut near = 0.0f32;
        self.voices.retain_mut(|v| {
            let from = (v.shot.wait as usize).min(n);
            v.shot.wait -= from as u32;
            if from == n { return true }
            let (s, k) = (&v.shot, pole(v.shot.cutoff, self.rate));
            let step = f64::from(s.take.rate / self.rate * s.step);
            let bus = if s.bus == Bus::Interface { &mut ui } else { &mut fx };
            let mut gain = 1.0;
            for i in from..n {
                if v.left == 0 && v.fade >= 1.0 { v.fade = 0.9999 }
                v.left = v.left.saturating_sub(1);
                if v.fade < 1.0 { v.fade *= 0.9985; gain = v.fade }
                for side in 0..2 {
                    let x = s.take.at(side, v.place) * s.sides[side] * gain;
                    v.low[0][side] += (x - v.low[0][side]) * k;
                    v.low[1][side] += (v.low[0][side] - v.low[1][side]) * k;
                    let y = v.low[1][side];
                    bus[i][side] += y;
                    wet[i][side] += y * s.wet;
                    if s.close { near += y * y }
                }
                v.place += step;
            }
            v.place < s.take.len() as f64 && v.fade > 0.001
        });

        let ease = 1.0 - (-dt / 0.18).exp();
        self.beds.retain_mut(|b| {
            let (take, k) = (&b.now.take, pole(b.now.cutoff, self.rate));
            let step = f64::from(take.rate / self.rate);
            let blend = (f64::from(take.rate) * 0.6).min(take.len() as f64 * 0.3);
            let turn = take.len() as f64 - blend;
            let from = b.gain;
            for side in 0..2 { let aim = if b.gone { 0.0 } else { b.now.sides[side] }; b.gain[side] += (aim - b.gain[side]) * ease }
            for i in 0..n {
                let t = i as f32 / n as f32;
                let part = (b.place / blend) as f32;
                for side in 0..2 {
                    let mut x = take.at(side, b.place);
                    if part < 1.0 { let (up, down) = (part * TAU / 4.0).sin_cos(); x = x * up + take.at(side, b.place + turn) * down }
                    b.low[side] += (x - b.low[side]) * k;
                    let y = b.low[side] * (from[side] + (b.gain[side] - from[side]) * t);
                    amb[i][side] += y;
                    wet[i][side] += y * b.now.wet;
                }
                b.place += step;
                if b.place >= turn { b.place -= turn }
            }
            !b.gone || b.gain[0].max(b.gain[1]) > 0.0002
        });

        let mut weather = [[0.0f32; 2]; BLOCK];
        for l in &mut self.lines {
            let bus = if l.bus == Bus::Music { &mut music } else { &mut weather };
            for v in bus.iter_mut().take(n) {
                // A line that is about to run dry leaves softly and comes back softly.
                let full = f32::from(u8::from(l.left > 2048 || (l.close && l.left > 0)));
                l.dry += (full - l.dry) * 0.002;
                for k in 0..2 { l.gains[k] += (l.aims[k] - l.gains[k]).clamp(-l.slope, l.slope) }
                let Some(part) = l.queue.front() else { continue };
                let s = part[l.at];
                let g = [l.gains[0] * l.dry, l.gains[1] * l.dry];
                v[0] += s[0] * g[0] + s[2] * g[1];
                v[1] += s[1] * g[0] + s[3] * g[1];
                l.at += 1;
                l.left -= 1;
                l.played += 1;
                if l.at == part.len() { l.queue.pop_front(); l.at = 0 }
            }
        }
        self.lines.retain(|l| !(l.close && (l.left == 0 || l.gains[0] + l.gains[1] < 0.0002)));

        // A roof takes the top and a third of the weather.
        self.roof += (self.roof_aim - self.roof) * (1.0 - (-dt / 0.35).exp());
        let k = pole(900.0 * 18f32.powf(1.0 - self.roof), self.rate);
        let away = 1.0 - 0.45 * self.roof;

        // Blows close by push the weather and the music back for a moment.
        let near = (near / (2 * n) as f32).sqrt();
        self.fight += (near - self.fight) * (1.0 - (-dt / if near > self.fight { 0.02 } else { 0.9 }).exp());
        let push = 1.0 / (1.0 + (self.fight * 14.0).min(1.3));
        let push_music = 1.0 / (1.0 + (self.fight * 6.0).min(0.35));

        let v = self.volumes;
        let aims = [slider(v.master), slider(v.effects), slider(v.ambience), slider(v.music)];
        let ease = 1.0 - (-1.0 / (0.05 * self.rate)).exp();
        for i in 0..n {
            for (o, a) in self.open.iter_mut().zip(aims) { *o += (a - *o) * ease }
            let [master, effects, ambience, song] = self.open;
            let ring = self.echo.next([wet[i][0] * effects, wet[i][1] * effects]);
            let mut s = [0.0; 2];
            for side in 0..2 {
                self.roof_low[side] += (weather[i][side] - self.roof_low[side]) * k;
                let x = fx[i][side] * effects + ui[i][side] * effects + ring[side] + (amb[i][side] * effects + self.roof_low[side] * away * ambience) * push + music[i][side] * song * push_music;
                self.dc[side] += (x - self.dc[side]) * 0.0008;
                s[side] = (x - self.dc[side]) * master * MAKE;
            }
            if let Some(tap) = &mut self.tap {
                let k = master * MAKE;
                tap.push([0, 1, 2, 3, 4, 5].map(|n| [0, 1].map(|side| k * match n { 0 => fx[i][side] * effects, 1 => ui[i][side] * effects, 2 => amb[i][side] * effects * push, 3 => self.roof_low[side] * away * ambience * push, 4 => music[i][side] * song * push_music, _ => ring[side] })));
            }
            out[i] = self.limit.next(s);
        }
        self.clock += f64::from(dt);
    }
}

/// Eight delays that feed one another.
struct Echo { lines: [Vec<f32>; 8], at: [usize; 8], back: [f32; 8], back_aim: [f32; 8], low: [f32; 8], damp: f32 }
impl Echo {
    fn new(rate: f32) -> Echo {
        let lines = [0.0297, 0.0371, 0.0411, 0.0437, 0.0533, 0.0617, 0.0719, 0.0831].map(|s: f32| vec![0.0; (s * rate) as usize | 1]);
        Echo { lines, at: [0; 8], back: [0.0; 8], back_aim: [0.0; 8], low: [0.0; 8], damp: 0.3 }
    }
    fn set(&mut self, room: Room, rate: f32) {
        for (a, l) in self.back_aim.iter_mut().zip(&self.lines) { *a = 10f32.powf(-3.0 * l.len() as f32 / rate / room.decay.max(0.1)) }
        self.damp = pole(room.damp, rate);
    }
    fn next(&mut self, into: Pair) -> Pair {
        let mut x = [0.0; 8];
        for i in 0..8 {
            self.back[i] += (self.back_aim[i] - self.back[i]) * 0.0001;
            self.low[i] += (self.lines[i][self.at[i]] - self.low[i]) * self.damp;
            x[i] = self.low[i] * self.back[i];
        }
        let out = [x[0] - x[2] + x[4] - x[6], x[1] - x[3] + x[5] - x[7]];
        for gap in [1, 2, 4] { for i in 0..8 { if i & gap == 0 { let (a, b) = (x[i], x[i + gap]); x[i] = a + b; x[i + gap] = a - b } } }
        for i in 0..8 {
            self.lines[i][self.at[i]] = x[i] * 0.353_553_4 + into[i & 1] * 0.5;
            self.at[i] = (self.at[i] + 1) % self.lines[i].len();
        }
        out
    }
}

/// Looks five milliseconds ahead and never lets a peak through.
struct Limit { late: VecDeque<Pair>, least: VecDeque<(u64, f32)>, gains: VecDeque<f32>, sum: f64, hold: f32, now: u64, ahead: usize, back: f32 }
const TOP: f32 = 0.84;
impl Limit {
    fn new(rate: f32) -> Limit { let ahead = (rate * 0.005) as usize; Limit { late: VecDeque::from(vec![[0.0; 2]; ahead]), least: VecDeque::with_capacity(ahead + 2), gains: VecDeque::from(vec![1.0; ahead]), sum: ahead as f64, hold: 1.0, now: 0, ahead, back: 1.0 - (-1.0 / (0.12 * rate)).exp() } }
    fn next(&mut self, s: Pair) -> Pair {
        let need = (TOP / s[0].abs().max(s[1].abs()).max(1e-9)).min(1.0);
        while self.least.back().is_some_and(|l| l.1 >= need) { self.least.pop_back(); }
        self.least.push_back((self.now, need));
        while self.least.front().is_some_and(|l| l.0 + (self.ahead as u64) < self.now) { self.least.pop_front(); }
        self.now += 1;
        let least = self.least.front().map_or(1.0, |l| l.1);
        self.hold = if least < self.hold { least } else { self.hold + (least - self.hold) * self.back };
        self.sum += f64::from(self.hold) - f64::from(self.gains.pop_front().unwrap_or(1.0));
        self.gains.push_back(self.hold);
        self.late.push_back(s);
        let s = self.late.pop_front().unwrap_or_default();
        let g = (self.sum / self.ahead as f64) as f32;
        [s[0] * g, s[1] * g].map(|v| v.clamp(-TOP, TOP))
    }
}

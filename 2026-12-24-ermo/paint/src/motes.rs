//! Particles. Where each one is follows from a seed and its age, so nothing has to be simulated or warmed up.

use crate::scene::*;
use bytemuck::{Pod, Zeroable};
use std::f32::consts::TAU;

#[repr(C)]
#[derive(Clone, Copy, Debug, Pod, Zeroable)]
pub struct Mote { pub spot: [f32; 4], pub way: [f32; 4], pub tone: [f32; 4], pub how: [f32; 4] }

const SOFT: f32 = 0.0; const PUFF: f32 = 1.0; const FLAME: f32 = 2.0; const STREAK: f32 = 3.0; const RING: f32 = 4.0; const SHARD: f32 = 5.0;
const DROP: f32 = 6.0; const BOLT: f32 = 7.0; const RAY: f32 = 8.0; const STAR: f32 = 9.0; const FOAM: f32 = 10.0; const ROPE: f32 = 11.0;
const BLAST: f32 = 12.0; const SCORCH: f32 = 13.0;
/// Lit by what is around, or giving its own light.
const LIT: f32 = 0.0; const OWN: f32 = 1.0;
/// A ring with its own light, drawn fine.
const FINE: f32 = 2.0;
const FALL: f32 = 9.8;

/// How wide a strip on the ground looks that runs this way, against one that faces the viewer.
fn strip(d: [f32; 4]) -> f32 {
    let (x, y) = project(d[0], d[1], 0.0);
    6400.0 * d[0].hypot(d[1]) / x.hypot(y).max(1.0) / PX
}

pub fn hash(a: u32, b: u32) -> f32 {
    let mut v = a.wrapping_mul(0x9e37_79b1) ^ b.wrapping_mul(0x85eb_ca77).rotate_left(11);
    v ^= v >> 15; v = v.wrapping_mul(0x2c1b_3c6d); v ^= v >> 12; v = v.wrapping_mul(0x297a_2d39); v ^= v >> 15;
    (v >> 8) as f32 / 16_777_216.0
}
fn step(a: f32, b: f32, x: f32) -> f32 { let t = ((x - a) / (b - a)).clamp(0.0, 1.0); t * t * (3.0 - 2.0 * t) }
fn mul(a: Rgb, b: Rgb) -> Rgb { [a[0] * b[0], a[1] * b[1], a[2] * b[2]] }
fn times(a: Rgb, k: f32) -> Rgb { a.map(|v| v * k) }

/// How bright a lamp is at a moment.
pub fn flicker(how: Flicker, time: f64, seed: u32) -> f32 {
    let own = f64::from(hash(seed, 1)) * 50.0;
    let t = time + own;
    let wave = |f: f64| (t * f).sin() as f32;
    match how {
        Flicker::Steady => 1.0,
        Flicker::Fire => 0.84 + 0.08 * wave(9.1) + 0.05 * wave(17.3) + 0.05 * wave(5.3) * wave(23.0),
        Flicker::Failing => {
            let (slow, fast) = (hash(seed, (t * 0.9) as u32), hash(seed ^ 77, (t * 21.0) as u32));
            if slow > 0.42 { 1.0 - 0.06 * fast } else if fast > 0.45 { 0.75 } else { 0.06 }
        }
        Flicker::Strobe => { let p = t.fract() as f32; if p < 0.05 || (0.12..0.17).contains(&p) { 1.6 } else { 0.0 } }
        Flicker::Pulse => 0.3 + 0.7 * (0.5 + 0.5 * wave(2.2)),
        Flicker::Beacon => 0.04 + 1.3 * (0.5 + 0.5 * wave(2.6)).powi(6),
    }
}

#[derive(Default)]
pub struct Motes { live: Vec<(Burst, f64, u32)>, count: u32, pub list: Vec<Mote>, pub lamps: Vec<Lamp>, /** Big fires: x, y, z and size. */ pub heat: Vec<[f32; 4]> }

struct Pen<'a> { list: &'a mut Vec<Mote>, lamps: &'a mut Vec<Lamp>, heat: &'a mut Vec<[f32; 4]>, time: f64, wind: [f32; 2] }

/// One particle of a stream: its number, a seed of this life, and its age from 0 to 1.
fn stream(time: f64, seed: u32, n: u32, life: f32, mut f: impl FnMut(u32, u32, f32)) {
    for i in 0..n {
        let own = life * (0.75 + 0.5 * hash(seed, i * 3 + 1));
        let t = time / f64::from(own) + f64::from(hash(seed, i * 3 + 2)) + 100.0;
        f(i, seed ^ i.wrapping_mul(7919) ^ (t.floor() as u64 as u32).wrapping_mul(104_729), t.fract() as f32);
    }
}

impl Pen<'_> {
    fn put(&mut self, kind: f32, at: [f32; 3], size: f32, way: [f32; 4], tone: Rgb, a: f32, age: f32, seed: u32, own: f32) {
        self.list.push(Mote { spot: [at[0], at[1], at[2], size], way, tone: [tone[0], tone[1], tone[2], a], how: [kind, age, hash(seed, 991), own] });
    }
    fn dot(&mut self, kind: f32, at: [f32; 3], size: f32, tone: Rgb, a: f32, age: f32, seed: u32, own: f32) { self.put(kind, at, size, [0.0, 0.0, 0.0, hash(seed, 990) * TAU], tone, a, age, seed, own) }
    fn lamp(&mut self, at: [f32; 3], color: Rgb, radius: f32, power: f32, how: Flicker) { if power > 0.0 { self.lamps.push(Lamp { power, flicker: how, ..Lamp::new(at[0], at[1], at[2], color, radius) }) } }
    /// Smoke that rises, grows and bends with the wind.
    fn plume(&mut self, e: &Emitter, n: f32, life: f32, rise: f32, from: f32, to: f32, lean: f32, tone: Rgb, a: f32) {
        let (s, w) = (e.size, self.wind);
        stream(self.time, e.seed, (n * e.power).ceil() as u32, life, |_, r, age| {
            let blow = age * age * life * lean;
            let wide = s * (0.12 + 0.35 * age);
            let at = [e.x + (hash(r, 1) - 0.5) * wide + w[0] * blow, e.y + (hash(r, 2) - 0.5) * wide + w[1] * blow, e.z + rise * s * age.powf(0.8)];
            self.dot(PUFF, at, s * (from + (to - from) * age.sqrt()), mul(tone, e.tint), a * step(0.0, 0.12, age) * step(1.0, 0.45, age), age, r, LIT);
        });
    }
    fn embers(&mut self, e: &Emitter, n: f32, wide: f32, rise: f32) {
        let w = self.wind;
        stream(self.time, e.seed ^ 5, (n * e.power) as u32, 2.2, |_, r, age| {
            let curl = |k: u32| ((age * (3.0 + 5.0 * hash(r, k)) + hash(r, k + 9) * TAU).sin()) * 0.22 * age;
            let at = [e.x + (hash(r, 1) - 0.5) * wide + curl(3) + w[0] * age * age * 1.6, e.y + (hash(r, 2) - 0.5) * wide + curl(4) + w[1] * age * age * 1.6, e.z + 0.2 + rise * age * (0.5 + hash(r, 5))];
            let hot = step(1.0, 0.35, age) * (0.6 + 0.4 * hash(r, (self.time * 14.0) as u32));
            self.dot(SOFT, at, 0.014 + 0.02 * hash(r, 6), mul([3.2, 0.95, 0.16], times(e.tint, hot)), 1.0, age, r, OWN);
        });
    }
    /// Flung things that fall and bounce once: a place after `t` seconds, and the speed there.
    fn flung(at: [f32; 3], v: [f32; 3], t: f32, drag: f32) -> ([f32; 3], [f32; 3]) {
        let k = (1.0 - (-drag * t).exp()) / drag;
        let land = (v[2] + (v[2] * v[2] + 2.0 * FALL * at[2].max(0.0)).sqrt()) / FALL;
        let (z, vz) = if t < land { (at[2] + v[2] * t - FALL * t * t / 2.0, v[2] - FALL * t) } else { let (up, u) = ((FALL * land - v[2]) * 0.32, t - land); ((up * u - FALL * u * u / 2.0).max(0.0), up - FALL * u) };
        ([at[0] + v[0] * k, at[1] + v[1] * k, z.max(0.01)], [v[0], v[1], vz])
    }

    fn emitter(&mut self, e: &Emitter) {
        let (s, t, at) = (e.size, self.time, [e.x, e.y, e.z]);
        let w = self.wind;
        let area = |r: u32| { let (a, d) = (hash(r, 1) * TAU, hash(r, 2).sqrt() * s); (e.x + a.cos() * d, e.y + a.sin() * d) };
        let flame = |k: u32| hash(e.seed, 40 + k);
        match e.kind {
            EmitterKind::Fire => {
                for k in 0..4u32 { let (a, d) = (flame(k) * TAU, if k == 0 { 0.0 } else { 0.13 * s }); self.put(FLAME, [e.x + a.cos() * d, e.y + a.sin() * d, e.z], s * [0.3, 0.2, 0.23, 0.17][k as usize], [0.0; 4], e.tint, e.power.min(1.0), 0.0, e.seed ^ (k * 77), OWN) }
                self.embers(e, 9.0, 0.3 * s, 1.7 * s.max(0.7));
                self.plume(e, 5.0, 2.6, 2.6, 0.14, 0.55, 0.5, [0.13, 0.12, 0.12], 0.3);
                self.lamp([e.x, e.y, e.z + 0.75 * s], mul([1.0, 0.4, 0.11], e.tint), 6.0 * s.sqrt(), 1.1 * e.power * e.light, Flicker::Fire);
            }
            EmitterKind::BigFire => {
                for k in 0..9u32 { let (a, d) = (flame(k) * TAU, 0.8 * s * flame(k + 20).sqrt()); self.put(FLAME, [e.x + a.cos() * d, e.y + a.sin() * d, e.z], s * (0.42 + 0.34 * flame(k + 30)) * (1.15 - 0.45 * d / s), [0.0; 4], e.tint, e.power.min(1.0), 0.0, e.seed ^ (k * 131), OWN) }
                self.embers(e, 34.0, 1.5 * s, 4.2 * s);
                self.plume(&Emitter { z: e.z + 1.4 * s, ..*e }, 18.0, 4.6, 5.4, 0.45, 1.7, 0.62, [0.05, 0.045, 0.045], 0.72);
                self.lamp([e.x, e.y, e.z + 1.3 * s], mul([1.0, 0.38, 0.09], e.tint), 12.0 * s.sqrt(), 1.7 * e.power * e.light, Flicker::Fire);
                self.heat.push([e.x, e.y, e.z + 1.6 * s, 1.7 * s]);
            }
            EmitterKind::Smoke => self.plume(e, 12.0, 3.6, 3.2, 0.14, 0.85, 0.55, [0.32, 0.31, 0.3], 0.42),
            EmitterKind::BlackSmoke => self.plume(e, 22.0, 5.2, 6.5, 0.32, 1.7, 0.7, [0.045, 0.04, 0.04], 0.82),
            EmitterKind::Steam => self.plume(e, 11.0, 1.7, 1.9, 0.08, 0.6, 0.35, [0.75, 0.8, 0.82], 0.3),
            EmitterKind::Breath => {
                let beat = ((t / 3.3 + f64::from(hash(e.seed, 7))).fract() * 3.3) as f32;
                for k in 0..4u32 { let age = (beat - k as f32 * 0.12) / 1.2; if (0.0..1.0).contains(&age) { self.dot(PUFF, [e.x + w[0] * age * 0.3 + 0.1 * age, e.y + w[1] * age * 0.3 + 0.1 * age, e.z + 0.12 * age], s * (0.05 + 0.2 * age), times(e.tint, 0.8), 0.22 * step(1.0, 0.1, age), age, e.seed ^ k, LIT) } }
            }
            EmitterKind::Frost => stream(t, e.seed, (9.0 * e.power) as u32, 4.0, |_, r, age| {
                let a = hash(r, 1) * TAU; let d = s * (0.2 + 0.9 * age);
                self.dot(PUFF, [e.x + a.cos() * d, e.y + a.sin() * d, e.z + 0.1], s * (0.3 + 0.4 * age), mul([0.62, 0.75, 0.85], e.tint), 0.16 * step(0.0, 0.2, age) * step(1.0, 0.4, age), age, r, LIT);
            }),
            EmitterKind::Sparks => {
                let turn = (t * 1.1 + f64::from(hash(e.seed, 3))).floor();
                let since = ((t * 1.1 + f64::from(hash(e.seed, 3))).fract() / 1.1) as f32;
                if hash(e.seed, turn as u32) < 0.45 * e.power + 0.1 {
                    let r = e.seed ^ (turn as u32).wrapping_mul(31);
                    self.sparks(at, [0.0, 0.0, 0.4], s, 16, since, r, e.tint);
                    self.lamp(at, mul([1.0, 0.72, 0.4], e.tint), 3.5, 1.6 * step(0.22, 0.0, since) * e.light, Flicker::Steady);
                }
            }
            EmitterKind::Embers => self.embers(e, 16.0, 0.9 * s, 2.0 * s),
            EmitterKind::Drips => stream(t, e.seed, (3.0 * e.power).ceil() as u32, 1.9, |_, r, age| {
                let (x, y) = (e.x + (hash(r, 1) - 0.5) * 0.3 * s, e.y + (hash(r, 2) - 0.5) * 0.3 * s);
                let land = (2.0 * e.z.max(0.05) / FALL).sqrt() / 1.9;
                if age < land { let u = age * 1.9; self.put(STREAK, [x, y, e.z - FALL * u * u / 2.0], 0.012, [0.0, 0.0, 0.1 + u * 0.12, 0.0], [0.7, 0.8, 0.85], 0.7, age, r, LIT) }
                else if age < land + 0.3 { let k = (age - land) / 0.3; self.dot(FOAM, [x, y, 0.01], 0.22, [0.5, 0.55, 0.6], 0.5, k, r, LIT) }
            }),
            EmitterKind::Poison => {
                let tone = mul([0.24, 0.36, 0.06], e.tint);
                stream(t, e.seed, (16.0 * e.power) as u32, 3.4, |_, r, age| { let (x, y) = area(r); self.dot(PUFF, [x + w[0] * age * 0.4, y + w[1] * age * 0.4, e.z + 0.15 + 0.5 * age], 0.45 + 0.5 * age, tone, 0.3 * step(0.0, 0.25, age) * step(1.0, 0.5, age), age, r, LIT) });
                stream(t, e.seed ^ 9, (10.0 * e.power) as u32, 1.8, |_, r, age| { let (x, y) = area(r); self.dot(SOFT, [x, y, e.z + 0.05 + 0.9 * age], 0.022, mul([0.35, 0.75, 0.1], e.tint), 1.0, age, r, OWN) });
            }
            EmitterKind::Spores => stream(t, e.seed, (7.0 * s * e.power) as u32, 7.0, |i, r, age| {
                let (x, y) = area(r);
                let sway = |k: u32| ((t as f32 * (0.3 + 0.4 * hash(r, k))) + hash(r, k + 3) * TAU).sin() * 0.4;
                let tone = if i % 4 == 0 { [0.5, 0.25, 1.0] } else { [0.1, 0.8, 0.7] };
                self.dot(SOFT, [x + sway(5), y + sway(6), e.z + 0.15 + 1.9 * age * (0.4 + hash(r, 8))], 0.018 + 0.02 * hash(r, 9), mul(tone, times(e.tint, 1.2 * step(0.0, 0.2, age) * step(1.0, 0.7, age))), 1.0, age, r, OWN);
            }),
            EmitterKind::Dust => stream(t, e.seed, (3.0 * s * e.power).ceil() as u32, 6.0, |_, r, age| {
                let (x, y) = area(r);
                self.dot(PUFF, [x + w[0] * age * 3.0, y + w[1] * age * 3.0, e.z + 0.35], 0.8 + 0.8 * age, mul([0.42, 0.34, 0.24], e.tint), 0.12 * step(0.0, 0.3, age) * step(1.0, 0.6, age), age, r, LIT);
            }),
            EmitterKind::Ash => stream(t, e.seed, (9.0 * s * e.power) as u32, 6.0, |_, r, age| {
                let (x, y) = area(r);
                let sway = ((age * 9.0) + hash(r, 4) * TAU).sin() * 0.25;
                self.dot(DROP, [x + sway + w[0] * age * 3.0, y - sway + w[1] * age * 3.0, e.z + 5.5 * (1.0 - age)], 0.012 + 0.012 * hash(r, 5), times(e.tint, 0.4), 0.8, age, r, LIT);
            }),
            EmitterKind::Mist => stream(t, e.seed, (3.5 * s * e.power).ceil() as u32, 9.0, |_, r, age| {
                let (x, y) = area(r);
                self.dot(PUFF, [x + w[0] * age * 2.0, y + w[1] * age * 2.0, e.z + 0.2], 1.1 + 0.9 * hash(r, 4), mul([0.5, 0.55, 0.58], e.tint), 0.13 * step(0.0, 0.3, age) * step(1.0, 0.6, age), age, r, LIT);
            }),
            EmitterKind::Heal => {
                stream(t, e.seed, (9.0 * e.power) as u32, 1.5, |_, r, age| { let a = hash(r, 1) * TAU; let d = 0.42 * s; self.dot(STAR, [e.x + a.cos() * d, e.y + a.sin() * d, e.z + 0.1 + 1.5 * age], 0.07 + 0.05 * hash(r, 3), mul([0.35, 1.0, 0.5], times(e.tint, step(0.0, 0.2, age) * step(1.0, 0.5, age))), 1.0, age, r, OWN) });
                self.lamp([e.x, e.y, e.z + 0.8], mul([0.3, 1.0, 0.5], e.tint), 2.6, 0.45 * e.light, Flicker::Pulse);
            }
            EmitterKind::Flies => for k in 0..(9.0 * e.power) as u32 {
                let f = |n: u32| (t * f64::from(1.3 + 3.0 * hash(e.seed ^ k, n))).sin() as f32 * (0.2 + 0.5 * hash(e.seed ^ k, n + 7));
                self.dot(DROP, [e.x + f(1) * s, e.y + f(2) * s, e.z + 0.5 + f(3) * 0.4], 0.012, [0.02; 3], 0.9, 0.0, k, LIT);
            },
            EmitterKind::Glints => stream(t, e.seed, (6.0 * s * e.power).ceil() as u32, 2.4, |i, r, age| {
                let (x, y) = area(r);
                let on = (age * std::f32::consts::PI).sin().powi(4);
                self.dot(STAR, [x, y, e.z + 0.1 + 0.7 * hash(r, 4)], 0.09 + 0.08 * hash(r, 5), mul(if i % 5 == 0 { [0.6, 0.4, 1.0] } else { [0.3, 1.0, 0.92] }, times(e.tint, on)), 1.0, age, r, OWN);
            }),
            EmitterKind::Arcs => {
                let beat = (t * 13.0) as u32;
                for k in 0..(3.0 * e.power).ceil() as u32 {
                    let r = e.seed ^ beat.wrapping_mul(17) ^ k.wrapping_mul(5077);
                    if hash(r, 1) > 0.55 { continue }
                    let p = |n: u32| { let a = hash(r, n) * TAU; [e.x + a.cos() * s * 0.8, e.y + a.sin() * s * 0.8, e.z + 0.1 + 1.6 * hash(r, n + 1) * s.max(0.6)] };
                    self.bolt(p(2), p(4), 0.13, mul([0.5, 0.75, 1.0], e.tint), r);
                }
                self.lamp([e.x, e.y, e.z + 0.8], mul([0.45, 0.7, 1.0], e.tint), 3.4 * s.max(0.7), 0.9 * hash(e.seed, beat) * e.light, Flicker::Steady);
            }
            EmitterKind::Wake => stream(t, e.seed, 3, 1.7, |_, r, age| self.dot(FOAM, [e.x, e.y, e.z - 0.18], s * (0.45 + 0.6 * age), [0.5, 0.58, 0.55], 0.55 * e.power, age, r, LIT)),
        }
    }

    fn sparks(&mut self, at: [f32; 3], way: [f32; 3], size: f32, n: u32, t: f32, r: u32, tint: Rgb) {
        for i in 0..n {
            let q = r ^ i.wrapping_mul(6151);
            let life = 0.28 + 0.5 * hash(q, 1);
            if t > life { continue }
            let (a, v) = (hash(q, 2) * TAU, (1.4 + 3.4 * hash(q, 3)) * size.sqrt());
            let v = [a.cos() * v + way[0] * 4.0, a.sin() * v + way[1] * 4.0, (0.6 + 3.2 * hash(q, 4)) * size.sqrt() + way[2] * 2.0];
            let (p, u) = Self::flung(at, v, t, 1.2);
            let hot = 1.0 - t / life;
            self.put(STREAK, p, 0.012, [u[0] * 0.035, u[1] * 0.035, u[2] * 0.035, 0.0], mul([4.0, 1.9 * hot + 0.4, 0.9 * hot * hot], times(tint, hot.sqrt() * 1.4)), 1.0, t / life, q, OWN);
        }
    }
    fn shards(&mut self, at: [f32; 3], way: [f32; 3], size: f32, n: u32, t: f32, life: f32, r: u32, tone: Rgb, big: f32) {
        for i in 0..n {
            let q = r ^ i.wrapping_mul(4099);
            let own = life * (0.6 + 0.4 * hash(q, 1));
            if t > own { continue }
            let (a, v) = (hash(q, 2) * TAU, (0.6 + 2.4 * hash(q, 3)) * size.sqrt());
            let (p, u) = Self::flung(at, [a.cos() * v + way[0] * 2.2, a.sin() * v + way[1] * 2.2, 1.0 + 3.0 * hash(q, 4) * size.sqrt()], t, 1.5);
            let still = p[2] < 0.02 && u[2].abs() < 1.0;
            self.put(SHARD, p, big * (0.4 + hash(q, 5)), [0.0, 0.0, 0.0, hash(q, 6) * TAU + if still { 0.0 } else { t * (hash(q, 7) - 0.5) * 24.0 }], tone, step(own, own * 0.75, t), if still { 0.0 } else { t }, q, LIT);
        }
    }
    fn drops(&mut self, at: [f32; 3], way: [f32; 3], size: f32, n: u32, t: f32, r: u32, tone: Rgb) {
        for i in 0..n {
            let q = r ^ i.wrapping_mul(8069);
            let (a, v) = (hash(q, 2) * TAU, (0.3 + 1.5 * hash(q, 3)) * size.sqrt());
            let far = 1.0 + 2.6 * hash(q, 8);
            let (p, u) = Self::flung(at, [a.cos() * v + way[0] * far, a.sin() * v + way[1] * far, 0.4 + 2.2 * hash(q, 4)], t, 0.8);
            if p[2] <= 0.011 || t > 0.9 { continue }
            self.put(STREAK, p, (0.018 + 0.028 * hash(q, 5)) * size.sqrt(), [u[0] * 0.03, u[1] * 0.03, u[2] * 0.03, 0.0], tone, 0.95, t, q, LIT);
        }
    }
    fn puffs(&mut self, at: [f32; 3], way: [f32; 3], size: f32, n: u32, t: f32, life: f32, r: u32, tone: Rgb, a: f32, own: f32) {
        for i in 0..n {
            let q = r ^ i.wrapping_mul(3571);
            let age = t / (life * (0.6 + 0.4 * hash(q, 1)));
            if age >= 1.0 { continue }
            let (b, d) = (hash(q, 2) * TAU, size * (0.12 + 0.55 * hash(q, 3)) * age.powf(0.45));
            let far = size * age.powf(0.5) * 0.9;
            self.dot(PUFF, [at[0] + b.cos() * d + way[0] * far + self.wind[0] * age * age * life * 0.4, at[1] + b.sin() * d + way[1] * far + self.wind[1] * age * age * life * 0.4, at[2] + size * 0.7 * age * hash(q, 4)], size * (0.16 + 0.42 * age.sqrt()), tone, a * step(0.0, 0.06, age) * (1.0 - age).powf(1.3), age, q, own);
        }
    }
    fn bolt(&mut self, from: [f32; 3], to: [f32; 3], wide: f32, tone: Rgb, r: u32) { self.put(BOLT, from, wide, [to[0] - from[0], to[1] - from[1], to[2] - from[2], 0.0], tone, 1.0, 0.0, r, OWN) }

    fn jet(&mut self, b: &Beam, d: [f32; 3]) {
        let long = (d[0] * d[0] + d[1] * d[1] + d[2] * d[2]).sqrt().max(0.01);
        let on = |k: f32| [b.from[0] + d[0] * k, b.from[1] + d[1] * k, b.from[2] + d[2] * k];
        let (time, power) = (self.time, b.power.min(1.0));
        stream(time, 4177, (18.0 + 8.0 * long).min(72.0) as u32, 0.34 + 0.05 * long, |_, r, age| {
            let go = 1.0 - (1.0 - age).powf(1.6);
            let wide = b.width * 0.5 * (0.14 + 0.86 * go) * (0.6 + 0.6 * hash(r, 1));
            let off = |k: u32| (hash(r, k) - 0.5) * b.width * 0.5 * go;
            let p = on(go * (1.0 - 0.5 * b.width / long).max(0.5));
            let way = d.map(|v| v / long * wide * (1.2 + 4.0 * (1.0 - go) * (1.0 - go)));
            self.put(BLAST, [p[0] + off(2), p[1] + off(3), p[2] + off(4) + 0.4 * b.width * age * age], wide, [way[0], way[1], way[2] + 0.3 * wide, 0.0], b.color, 0.9 * power * step(0.0, 0.05, age), 0.02 + 0.68 * age, r, OWN);
        });
        stream(time, 611, 7, 0.7, |_, r, age| {
            let p = on(0.3 + 0.9 * age);
            let off = |k: u32| (hash(r, k) - 0.5) * b.width * (0.4 + age);
            self.dot(SOFT, [p[0] + off(2), p[1] + off(3), p[2] + off(4) + 0.5 * age * age], 0.016 + 0.014 * hash(r, 5), mul([3.2, 1.1, 0.2], times(b.color, power * (1.0 - age))), 1.0, age, r, OWN);
        });
        self.dot(SOFT, b.from, 0.07, mul([1.6, 0.8, 0.3], times(b.color, power)), 1.0, 0.0, 9, OWN);
        for k in [0.3, 0.9] { self.lamp(on(k), mul([1.0, 0.45, 0.13], b.color), 3.5 + b.width, 0.8 * power, Flicker::Fire) }
    }

    /// Returns whether it is still going.
    fn burst(&mut self, b: &Burst, t: f32, r: u32) -> bool {
        let (at, s) = ([b.x, b.y, b.z], b.size);
        let d = [b.to[0] - b.x, b.to[1] - b.y, b.to[2] - b.z];
        let long = (d[0] * d[0] + d[1] * d[1] + d[2] * d[2]).sqrt();
        let way = if long > 0.01 { d.map(|v| v / long) } else { [0.0; 3] };
        let fade = |life: f32| (1.0 - t / life).max(0.0);
        let tone = |c: Rgb| mul(c, b.tint);
        match b.kind {
            BurstKind::Muzzle => {
                let on = fade(0.075);
                if on > 0.0 {
                    self.dot(SOFT, at, 0.2 * s, tone(times([5.0, 2.9, 1.0], on)), 1.0, 0.0, r, OWN);
                    for i in 0..4u32 { let k = 0.35 + 0.55 * hash(r, i); let j = |n| (hash(r, i * 5 + n) - 0.5) * 0.5; self.put(STREAK, [at[0] + way[0] * k * s, at[1] + way[1] * k * s, at[2] + way[2] * k * s], 0.05 * s, [-(way[0] + j(1)) * k * s, -(way[1] + j(2)) * k * s, -(way[2] + j(3)) * k * s, 0.0], tone(times([5.0, 2.6, 0.7], on)), 1.0, 0.0, r, OWN) }
                    self.lamp(at, tone([1.0, 0.68, 0.3]), 6.0, 2.4 * on, Flicker::Steady);
                }
                self.puffs(at, way, 0.35 * s, 3, t, 0.5, r, [0.4; 3], 0.22, LIT);
                t < 0.5
            }
            BurstKind::Sparks => { self.sparks(at, way, s, (16.0 * s.sqrt()) as u32 + 4, t, r, b.tint); self.lamp(at, tone([1.0, 0.7, 0.35]), 2.6, 1.2 * fade(0.16), Flicker::Steady); t < 0.8 }
            BurstKind::Embers => { self.sparks(at, [way[0] * 0.3, way[1] * 0.3, 0.5], s, 10, t * 0.45, r, tone([0.8, 0.5, 0.2])); t < 1.8 }
            BurstKind::Blood => { self.drops(at, way, s, 20, t, r, tone([0.2, 0.008, 0.006])); self.puffs(at, times(way, 0.6), 0.5 * s, 4, t, 0.35, r, tone([0.24, 0.012, 0.01]), 0.5, LIT); t < 0.9 }
            BurstKind::Oil => { self.drops(at, way, s, 14, t, r, tone([0.014, 0.012, 0.01])); self.shards(at, way, s, 5, t, 1.2, r, [0.2, 0.19, 0.18], 0.035); self.sparks(at, way, s * 0.6, 7, t, r, [1.0; 3]); t < 1.2 }
            BurstKind::Dust => { self.puffs(at, way, 0.9 * s, 9, t, 1.0, r, tone([0.4, 0.34, 0.26]), 0.42, LIT); t < 1.0 }
            BurstKind::Glass => { self.shards(at, way, s, 24, t, 1.7, r, tone([0.4, 0.75, 0.75]), 0.045); self.dot(STAR, at, 0.5 * s, tone(times([0.4, 1.0, 0.95], fade(0.14))), 1.0, 0.0, r, OWN); t < 1.7 }
            BurstKind::Frost => { self.puffs(at, way, s, 9, t, 1.1, r, tone([0.65, 0.8, 0.92]), 0.42, LIT); self.shards(at, way, s, 10, t, 0.9, r, tone([0.75, 0.9, 1.0]), 0.03); self.lamp(at, tone([0.5, 0.8, 1.0]), 3.0, 0.8 * fade(0.3), Flicker::Steady); t < 1.1 }
            BurstKind::Smoke => { self.puffs(at, way, 1.3 * s, 11, t, 2.2, r, tone([0.22, 0.21, 0.2]), 0.6, LIT); t < 2.2 }
            BurstKind::Steam => { self.puffs(at, way, s, 9, t, 1.2, r, tone([0.75, 0.8, 0.82]), 0.4, LIT); t < 1.2 }
            BurstKind::Ring => { let age = t / 0.33; if age < 1.0 { self.dot(RING, [at[0], at[1], 0.02], s, tone(times([1.0, 0.92, 0.8], 1.0 - age)), 0.25 * (1.0 - age), age.sqrt(), r, OWN) } self.puffs([at[0], at[1], 0.08], [0.0; 3], s, 10, t, 0.8, r, [0.38, 0.33, 0.27], 0.22, LIT); t < 0.8 }
            BurstKind::Heal => {
                for i in 0..14u32 { let q = r ^ (i * 911); let age = t / (0.7 + 0.5 * hash(q, 1)); if age < 1.0 { let a = hash(q, 2) * TAU; self.dot(STAR, [at[0] + a.cos() * 0.4 * s, at[1] + a.sin() * 0.4 * s, at[2] + 1.6 * age], 0.09 + 0.07 * hash(q, 3), tone(times([0.4, 1.2, 0.55], 1.0 - age)), 1.0, age, q, OWN) } }
                let age = t / 0.6; if age < 1.0 { self.dot(RING, [at[0], at[1], 0.02], 0.9 * s, tone(times([0.3, 1.0, 0.45], 1.0 - age)), 0.1, age, r, OWN) }
                self.lamp([at[0], at[1], at[2] + 0.9], tone([0.35, 1.0, 0.5]), 3.2, 0.9 * fade(0.9), Flicker::Steady);
                t < 1.2
            }
            BurstKind::Arc => {
                let on = fade(0.26);
                if on > 0.0 { for k in 0..3 { self.bolt(at, b.to, (0.1 + 0.12 * k as f32) * s, tone(times([0.55, 0.8, 1.2], 1.6 * on)), r ^ k) } for p in [at, b.to] { self.lamp(p, tone([0.5, 0.75, 1.0]), 5.0, 1.8 * on, Flicker::Steady) } }
                self.sparks(b.to, [0.0; 3], 0.6 * s, 8, t, r, tone([0.4, 0.8, 1.6]));
                t < 0.7
            }
            BurstKind::Tracer => {
                let time = (long / 95.0).max(0.05);
                let k = t / time;
                if k < 1.0 { let l = long.min(2.6); let p = (k * long).min(long - l * 0.5); self.put(STREAK, [at[0] + way[0] * p, at[1] + way[1] * p, at[2] + way[2] * p], 0.022 * s, [way[0] * l * 0.5, way[1] * l * 0.5, way[2] * l * 0.5, 0.0], tone([5.0, 3.0, 1.1]), 1.0, 0.0, r, OWN) }
                k < 1.0
            }
            BurstKind::Explosion => {
                if t >= 6.0 { return false }
                self.dot(SCORCH, [at[0], at[1], 0.015], 1.05 * s, tone(times([1.1, 0.24, 0.03], fade(1.4).powi(2))), 0.8 * step(0.0, 0.1, t) * step(6.0, 3.0, t), t, r, LIT);
                self.dot(SOFT, [at[0], at[1], at[2] + 0.3], 0.42 * s, tone(times([6.0, 4.8, 3.2], fade(0.08).sqrt())), 1.0, 0.0, r, OWN);
                // One body of fire stands in the middle, and the tongues grow out of it.
                for (i, big) in [1.0f32, 0.55, 0.9, 0.4, 0.5, 0.33].into_iter().enumerate() {
                    let q = r ^ (i as u32 + 1).wrapping_mul(2741);
                    let age = t / (0.4 + 0.32 * big);
                    if age >= 1.0 { continue }
                    let (y, x) = ((i as f32 + 0.5 * hash(q, 1)) * TAU * 0.382 + hash(r, 5) * TAU).sin_cos();
                    let go = 1.0 - (1.0 - age).powi(3);
                    let (far, up) = (s * (0.4 + 0.6 * big) * (0.35 + 0.65 * go), s * (0.25 + 0.7 * hash(q, 3)) * big * go);
                    let wide = 0.27 * s * (0.35 + 0.65 * big) * (0.6 + 0.4 * go);
                    let from = far * (0.05 + 0.35 * age);
                    self.put(BLAST, [at[0] + x * from, at[1] + y * from, at[2] * (1.0 - go) + 0.2 * wide + 0.25 * s * go * age], wide, [x * (far - from), y * (far - from), up, 0.0], b.tint, 0.95, age, q, OWN);
                }
                for i in 0..4u32 {
                    let q = r ^ i.wrapping_mul(1543);
                    let age = t / (0.46 + 0.14 * hash(q, 1));
                    if age >= 1.0 { continue }
                    let (y, x) = ((i as f32 + hash(q, 2)) * TAU / 3.0).sin_cos();
                    let (d, go) = (if i == 0 { 0.0 } else { 0.2 * s }, 1.0 - (1.0 - age).powi(4));
                    let wide = s * (0.2 + 0.14 * hash(q, 3)) * (0.5 + 0.5 * go);
                    self.put(BLAST, [at[0] + x * d * go, at[1] + y * d * go, at[2] + s * (0.05 + 0.25 * hash(q, 4)) * go], wide, [0.0, 0.0, 0.7 * wide, 0.0], b.tint, 0.95, 0.75 * age, q, OWN);
                }
                for i in 0..11u32 {
                    let q = r ^ 7 ^ i.wrapping_mul(3571);
                    let age = (t - 0.14 - 0.2 * hash(q, 1)) / (1.5 + 0.9 * hash(q, 2));
                    if !(0.0..1.0).contains(&age) { continue }
                    let (y, x) = (hash(q, 3) * TAU).sin_cos();
                    let (d, blow) = (s * (0.1 + 0.5 * hash(q, 4)) * (1.0 - (1.0 - age).powi(4)), 0.5 * age + 1.7 * age * age);
                    self.dot(PUFF, [at[0] + x * d + self.wind[0] * blow, at[1] + y * d + self.wind[1] * blow, at[2] + s * (0.3 + 0.25 * hash(q, 7)) + s * (0.6 + 0.9 * hash(q, 5)) * age.powf(0.7)], s * (0.2 + 0.4 * age.sqrt()) * (0.7 + 0.6 * hash(q, 6)), [0.045, 0.04, 0.037], 0.85 * step(0.0, 0.05, age) * step(1.0, 0.35, age), age, q, LIT);
                }
                self.puffs([at[0], at[1], 0.1], [0.0; 3], 1.4 * s, 6, t, 0.9, r ^ 11, [0.17, 0.13, 0.09], 0.35, LIT);
                for i in 0..26u32 {
                    let q = r ^ i.wrapping_mul(4099);
                    let life = 1.1 + 0.9 * hash(q, 1);
                    if t > life { continue }
                    let ((y, x), v) = ((hash(q, 2) * TAU).sin_cos(), (1.6 + 4.2 * hash(q, 3)) * s.sqrt());
                    let (p, u) = Self::flung([at[0], at[1], 0.15], [x * v, y * v, (0.8 + 2.4 * hash(q, 4)) * s.sqrt()], t, 1.3);
                    let still = p[2] < 0.02 && u[2].abs() < 1.0;
                    self.put(SHARD, p, 0.03 + 0.09 * hash(q, 5).powi(2), [0.0, 0.0, 0.0, hash(q, 6) * TAU + if still { 0.0 } else { t * (hash(q, 7) - 0.5) * 20.0 }], [0.02, 0.016, 0.013], step(life, life * 0.75, t), 0.0, q, LIT);
                }
                let age = t / 0.4; if age < 1.0 { self.dot(RING, [at[0], at[1], 0.02], 1.35 * s, tone(times([0.8, 0.5, 0.25], 1.0 - age)), 0.1, age.sqrt(), r, FINE) }
                self.sparks([at[0], at[1], at[2] + 0.2], [0.0, 0.0, 0.6], 2.2 * s, 34, t * 0.8, r, b.tint);
                self.lamp([at[0], at[1], at[2] + 0.9], tone([1.0, 0.52, 0.18]), 4.5 * s.max(1.0), 3.0 * fade(0.5).powi(2), Flicker::Steady);
                if t < 0.9 { self.heat.push([at[0], at[1], at[2] + 0.8, 1.4 * s * fade(0.9)]) }
                true
            }
            BurstKind::Splash => { self.drops([at[0], at[1], at[2].max(0.05)], [0.0, 0.0, 0.6], 1.4 * s, 18, t, r, [0.4, 0.48, 0.46]); for k in 0..2 { let age = (t - 0.15 * k as f32) / 0.8; if (0.0..1.0).contains(&age) { self.dot(FOAM, [at[0], at[1], at[2]], 0.75 * s, [0.55, 0.62, 0.6], 0.7, age, r ^ k, LIT) } } t < 1.0 }
            BurstKind::Poison => { self.puffs(at, way, 1.2 * s, 12, t, 1.5, r, tone([0.26, 0.4, 0.06]), 0.55, LIT); t < 1.5 }
            BurstKind::Spores => { for i in 0..26u32 { let q = r ^ (i * 733); let age = t / (0.9 + 0.8 * hash(q, 1)); if age < 1.0 { let a = hash(q, 2) * TAU; let d = s * age.powf(0.4) * (0.3 + 0.9 * hash(q, 3)); self.dot(SOFT, [at[0] + a.cos() * d, at[1] + a.sin() * d, at[2] + 0.8 * age * hash(q, 4)], 0.03, tone(times(if i % 4 == 0 { [0.7, 0.35, 1.3] } else { [0.15, 1.1, 0.95] }, 1.0 - age)), 1.0, age, q, OWN) } } t < 1.7 }
            BurstKind::Scrap => { self.shards(at, way, s, 16, t, 1.6, r, tone([0.2, 0.18, 0.16]), 0.055); self.sparks(at, way, s, 12, t, r, [1.0; 3]); t < 1.6 }
            BurstKind::Rise => {
                for i in 0..22u32 { let q = r ^ (i * 577); let age = (t - 0.35 * hash(q, 5)) / (0.6 + 0.5 * hash(q, 1)); if (0.0..1.0).contains(&age) { let a = hash(q, 2) * TAU; self.put(STREAK, [at[0] + a.cos() * 0.55 * s, at[1] + a.sin() * 0.55 * s, at[2] + 2.4 * age * s], 0.014, [0.0, 0.0, 0.5 * s, 0.0], tone(times([2.4, 1.8, 0.8], (1.0 - age) * step(0.0, 0.2, age))), 1.0, age, q, OWN) } }
                let age = t / 0.7; if age < 1.0 { self.dot(RING, [at[0], at[1], 0.02], 1.4 * s, tone(times([1.4, 1.0, 0.45], 1.0 - age)), 0.1, age.sqrt(), r, OWN) }
                self.lamp([at[0], at[1], at[2] + 1.0], tone([1.0, 0.8, 0.42]), 5.0, 1.5 * fade(1.3), Flicker::Steady);
                t < 1.5
            }
        }
    }
}

/// Keeps the light that many blows throw on one place together below a limit. One alone may be brighter.
fn temper(lamps: &mut [Lamp]) {
    let all: Vec<_> = lamps.iter().map(|l| (l.x, l.y, l.radius, l.power)).collect();
    for l in lamps {
        let sum: f32 = all.iter().map(|&(x, y, r, p)| p * (1.0 - (x - l.x).hypot(y - l.y) / r.max(0.1)).max(0.0)).sum();
        let most = l.power.max(1.0);
        if sum > most { l.power *= most / sum }
    }
}

impl Motes {
    /// Fills the lists for a scene, back to front.
    pub fn gather(&mut self, scene: &Scene, view: &View) {
        for b in &scene.bursts { self.count += 1; self.live.push((*b, scene.time, self.count.wrapping_mul(2_654_435_761))) }
        self.list.clear(); self.lamps.clear(); self.heat.clear();
        let mut pen = Pen { list: &mut self.list, lamps: &mut self.lamps, heat: &mut self.heat, time: scene.time, wind: scene.sky.wind };
        for e in &scene.emitters { if view.sees(e.x, e.y, 14.0) { pen.emitter(e) } }
        let fires = pen.lamps.len();
        self.live.retain(|(b, start, r)| { let t = (scene.time - start) as f32; t >= 0.0 && pen.burst(b, t, *r) });
        for b in &scene.beams {
            let d = [b.to[0] - b.from[0], b.to[1] - b.from[1], b.to[2] - b.from[2], 0.0];
            if b.kind == BeamKind::Flame { pen.jet(b, [d[0], d[1], d[2]]); continue }
            // What is wider than a bullet kills as far as it is bright: its body fills the strip that announced it.
            let broad = b.width > 0.3 && matches!(b.kind, BeamKind::Laser | BeamKind::Heat);
            let (kind, wide, k, own) = match b.kind { BeamKind::Laser | BeamKind::Heat if broad => (RAY, b.width * 1.5 * strip(d), 1.3, OWN), BeamKind::Laser => (RAY, b.width * 2.4, 1.6, OWN), BeamKind::Heat => (RAY, b.width * 3.0, 3.6, OWN), BeamKind::Arc => (BOLT, b.width * 4.0, 1.4, OWN), BeamKind::Rope => (ROPE, b.width * 0.5, 1.0, LIT), BeamKind::Flame => unreachable!() };
            pen.put(kind, b.from, wide, d, times(b.color, k * b.power), 1.0, 0.0, (b.from[0] * 31.0) as i32 as u32, own);
            if broad { pen.put(RAY, b.from, b.width * 2.4 * strip(d), d, times(b.color, 0.14 * b.power), 1.0, 0.0, (b.from[1] * 31.0) as i32 as u32, own) }
            if kind != ROPE { for p in [0.08f32, 0.5, 0.97] { pen.lamp([b.from[0] + d[0] * p, b.from[1] + d[1] * p, b.from[2] + d[2] * p], b.color, 2.6, 0.5 * b.power, Flicker::Steady) } }
        }
        temper(&mut self.lamps[fires..]);
        self.list.retain(|m| (m.how[3] == LIT || m.tone[..3].iter().any(|&v| v > 0.001)) && view.sees(m.spot[0], m.spot[1], 2.0 + m.spot[2].abs() + m.spot[3] * 3.0));
        let key = |m: &Mote| if [RING, FOAM, SCORCH].contains(&m.how[0]) { -1e6 } else { m.spot[0] + m.spot[1] + m.spot[2] * 0.8 };
        self.list.sort_by(|a, b| key(a).total_cmp(&key(b)));
    }
    /// Forgets what was playing, for a change of map.
    pub fn clear(&mut self) { self.live.clear() }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn everything_plays_and_ends() {
        let view = View { camera: Camera::default(), w: 1600.0, h: 1000.0 };
        for &kind in EmitterKind::ALL {
            let scene = Scene { emitters: vec![Emitter::new(kind, 0.0, 0.0, 1.0, 1.0)], ..Default::default() };
            let mut m = Motes::default();
            let some = (0..60).any(|i| { m.gather(&Scene { time: i as f64 * 0.17, ..scene.clone() }, &view); assert!(m.list.iter().all(|p| p.spot.iter().chain(&p.tone).chain(&p.way).all(|v| v.is_finite())), "{}", kind.name()); !m.list.is_empty() });
            assert!(some, "{} shows nothing", kind.name());
            assert_eq!(EmitterKind::named(kind.name()), Some(kind));
        }
        for &kind in BurstKind::ALL {
            let mut m = Motes::default();
            m.gather(&Scene { bursts: vec![Burst::new(kind, 0.0, 0.0, 1.0, 1.0).to(3.0, 0.0, 1.0)], ..Default::default() }, &view);
            assert!(!m.live.is_empty());
            m.gather(&Scene { time: 0.03, ..Default::default() }, &view);
            assert!(!m.list.is_empty(), "{} shows nothing", kind.name());
            m.gather(&Scene { time: 9.0, ..Default::default() }, &view);
            assert!(m.live.is_empty() && m.list.is_empty(), "{} never ends", kind.name());
        }
    }
}

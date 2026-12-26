//! Pictures of noise that every shader samples. They repeat without a seam.

use crate::sheet::Pixels;

pub const SIZE: usize = 256;

fn hash(x: usize, y: usize, s: u32) -> f32 {
    let mut v = (x as u32).wrapping_mul(0x9e37_79b1) ^ (y as u32).wrapping_mul(0x85eb_ca77) ^ s.wrapping_mul(0xc2b2_ae3d);
    v ^= v >> 15; v = v.wrapping_mul(0x2c1b_3c6d); v ^= v >> 12; v = v.wrapping_mul(0x297a_2d39); v ^= v >> 15;
    (v >> 8) as f32 / 16_777_216.0
}
fn lattice(x: f32, y: f32, n: usize, s: u32) -> f32 {
    let (i, j) = (x.floor(), y.floor());
    let (f, g) = (x - i, y - j);
    let (f, g) = (f * f * f * (f * (f * 6.0 - 15.0) + 10.0), g * g * g * (g * (g * 6.0 - 15.0) + 10.0));
    let at = |a: usize, b: usize| hash((i as usize + a) % n, (j as usize + b) % n, s);
    let (top, low) = (at(0, 0) + (at(1, 0) - at(0, 0)) * f, at(0, 1) + (at(1, 1) - at(0, 1)) * f);
    top + (low - top) * g
}
fn each(f: impl Fn(f32, f32) -> f32) -> Vec<f32> { (0..SIZE * SIZE).map(|i| f((i % SIZE) as f32 / SIZE as f32, (i / SIZE) as f32 / SIZE as f32)).collect() }
fn layers(first: usize, octaves: u32, s: u32, shape: impl Fn(f32) -> f32) -> Vec<f32> {
    each(|x, y| (0..octaves).map(|o| { let n = first << o; shape(lattice(x * n as f32, y * n as f32, n, s + o)) * 0.5f32.powi(o as i32) }).sum())
}
/// Spreads values so that any threshold `t` keeps the share `t` of them.
fn even(v: Vec<f32>) -> Vec<u8> {
    let mut order: Vec<usize> = (0..v.len()).collect();
    order.sort_by(|&a, &b| v[a].total_cmp(&v[b]));
    let mut out = vec![0; v.len()];
    for (rank, i) in order.into_iter().enumerate() { out[i] = (rank * 255 / (v.len() - 1)) as u8 }
    out
}
fn woven(planes: [Vec<u8>; 4]) -> Pixels { Pixels { w: SIZE as u32, h: SIZE as u32, px: (0..SIZE * SIZE).flat_map(|i| [planes[0][i], planes[1][i], planes[2][i], planes[3][i]]).collect() } }

/// Noise without clumps: ranks every pixel of a small tile by filling the largest gap that is left.
fn blue() -> Vec<u8> {
    const N: usize = 64;
    const R: i32 = 7;
    let bump: Vec<f32> = (0..(2 * R + 1) * (2 * R + 1)).map(|i| { let (x, y) = (i % (2 * R + 1) - R, i / (2 * R + 1) - R); (-(x * x + y * y) as f32 / 4.2).exp() }).collect();
    let mut full: Vec<f32> = (0..N * N).map(|i| hash(i % N, i / N, 5) * 0.02).collect();
    let mut rank = vec![0u8; N * N];
    for r in 0..N * N {
        let i = (0..N * N).min_by(|&a, &b| full[a].total_cmp(&full[b])).expect("a pixel is left");
        rank[i] = (r * 256 / (N * N)) as u8;
        full[i] = 1e9;
        for (k, b) in bump.iter().enumerate() {
            let (dx, dy) = (k as i32 % (2 * R + 1) - R, k as i32 / (2 * R + 1) - R);
            full[(i as i32 / N as i32 + dy).rem_euclid(N as i32) as usize * N + (i as i32 % N as i32 + dx).rem_euclid(N as i32) as usize] += b;
        }
    }
    (0..SIZE * SIZE).map(|i| rank[(i / SIZE % N) * N + i % SIZE % N]).collect()
}
/// Rounded hollows of many sizes, where water gathers.
fn hollows() -> Vec<f32> {
    let bowls: Vec<[f32; 6]> = (0..54).map(|k| { let r = |n| hash(k, n, 91); let (s, c) = (r(3) * std::f32::consts::PI).sin_cos(); [r(0), r(1), 0.02 + 0.034 * r(2) * r(2), c, s, 0.6 + 0.9 * r(4)] }).collect();
    each(|x, y| bowls.iter().map(|b| {
        let near = |v: f32| v - v.round();
        let (dx, dy) = (near(x - b[0]), near(y - b[1]));
        let (u, v) = ((dx * b[3] + dy * b[4]) / b[2], (dy * b[3] - dx * b[4]) / (b[2] * 0.68));
        b[5] * (-(u * u + v * v) * 0.5).exp()
    }).sum::<f32>() + lattice(x * 8.0, y * 8.0, 8, 61) * 0.02)
}
/// Clouds, finer clouds, grain, hollows; then the slope of waves in two channels, their height, and caustics.
pub fn layers_of_noise() -> [Pixels; 2] {
    let clouds = woven([
        even(layers(16, 4, 11, |v| v)), even(layers(32, 3, 23, |v| v)),
        blue(),
        even(hollows()),
    ]);
    let sines: Vec<[f32; 4]> = (0..44).map(|k| { let r = |n| hash(k, n, 77); let n = 5.0 + r(0) * r(0) * 40.0; let a = r(1) * std::f32::consts::TAU; [(a.cos() * n).round(), (a.sin() * n).round(), r(2) * std::f32::consts::TAU, 1.0 / n.powf(0.85)] }).collect();
    let surge = |x: f32, y: f32| sines.iter().map(|s| { let v = ((s[0] * x + s[1] * y) * std::f32::consts::TAU + s[2]).sin(); (v * 0.5 + 0.5).powf(1.6) * s[3] }).sum::<f32>();
    let high = each(surge);
    let slope = |dx: usize, dy: usize| -> Vec<f32> { (0..SIZE * SIZE).map(|i| { let (x, y) = (i % SIZE, i / SIZE); high[(y + dy) % SIZE * SIZE + (x + dx) % SIZE] - high[(y + SIZE - dy) % SIZE * SIZE + (x + SIZE - dx) % SIZE] }).collect() };
    let (sx, sy) = (slope(1, 0), slope(0, 1));
    let most = sx.iter().chain(&sy).fold(0.0f32, |m, v| m.max(v.abs()));
    let byte = |v: &[f32]| v.iter().map(|s| (127.5 - s / most * 127.0) as u8).collect();
    let waves = woven([byte(&sx), byte(&sy), even(high), even(layers(16, 2, 53, |v| 1.0 - (v * 2.0 - 1.0).abs().sqrt()))]);
    [clouds, waves]
}

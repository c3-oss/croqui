//! Plain clay figures that stand in for pictures that are not there yet.

use paint::{Painter, SheetId};

type V = [f32; 3];
/// Ellipsoids: middle and half sizes, in metres, for something that faces `+x`.
type Form = &'static [(V, V)];

const PERSON: Form = &[([0.0, 0.12, 0.42], [0.1, 0.1, 0.44]), ([0.0, -0.12, 0.42], [0.1, 0.1, 0.44]), ([0.0, 0.0, 1.1], [0.17, 0.25, 0.36]), ([0.04, 0.29, 1.08], [0.09, 0.08, 0.32]), ([0.04, -0.29, 1.08], [0.09, 0.08, 0.32]), ([0.03, 0.0, 1.62], [0.12, 0.1, 0.14]), ([-0.2, 0.0, 1.15], [0.1, 0.18, 0.25])];
const BEAST: Form = &[([0.0, 0.0, 0.55], [0.48, 0.18, 0.2]), ([0.55, 0.0, 0.72], [0.18, 0.1, 0.12]), ([0.3, 0.13, 0.25], [0.07, 0.06, 0.28]), ([0.3, -0.13, 0.25], [0.07, 0.06, 0.28]), ([-0.36, 0.13, 0.25], [0.07, 0.06, 0.28]), ([-0.36, -0.13, 0.25], [0.07, 0.06, 0.28])];
const MACHINE: Form = &[([0.0, 0.0, 0.75], [0.4, 0.34, 0.4]), ([0.36, 0.0, 0.95], [0.1, 0.12, 0.08]), ([0.0, 0.4, 0.3], [0.32, 0.08, 0.3]), ([0.0, -0.4, 0.3], [0.32, 0.08, 0.3])];
const THING: Form = &[([0.0, 0.0, 0.42], [0.62, 0.62, 0.55])];
const SACK: Form = &[([0.0, 0.0, 0.12], [0.2, 0.17, 0.14]), ([0.03, 0.02, 0.27], [0.06, 0.06, 0.07])];

#[derive(Clone, Copy)]
pub struct Clay { pub person: SheetId, pub beast: SheetId, pub machine: SheetId, pub thing: SheetId, pub sack: SheetId, pub boxes: SheetId }

const TALL: f32 = 2.0;
const W: usize = 192;
const H: usize = 288;

fn sculpt(form: Form) -> (Vec<u8>, Vec<u8>, String) {
    let (cols, w, h) = (5, W * 5, H);
    let mut color = vec![0u8; w * h * 4];
    let mut relief = vec![[0.5f32, 0.5, 0.0, 0.0]; w * h];
    for (d, facing) in [1u8, 0, 7, 6, 5].into_iter().enumerate().take(cols) {
        let (s, c) = (f32::from(facing) * std::f32::consts::FRAC_PI_4).sin_cos();
        for py in 0..H { for px in 0..W {
            let (gx, gy) = paint::unproject(px as f32 - W as f32 / 2.0, py as f32 - (H as f32 - 48.0), 0.0);
            // The eye is 30 degrees above the ground, towards +x+y.
            let look = [0.612, 0.612, 0.5];
            let turn = |v: V| [v[0] * c + v[1] * s, v[1] * c - v[0] * s, v[2]];
            let (o, r) = (turn([gx, gy, 0.0]), turn(look));
            let mut best: Option<(f32, V)> = None;
            for (m, a) in form {
                let p: V = std::array::from_fn(|i| (o[i] - m[i]) / a[i]);
                let q: V = std::array::from_fn(|i| r[i] / a[i]);
                let dot = |a: V, b: V| a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
                let (qa, qb, qc) = (dot(q, q), dot(p, q), dot(p, p) - 1.0);
                let e = qb * qb - qa * qc;
                if e < 0.0 { continue }
                let t = (-qb + e.sqrt()) / qa;
                if best.is_some_and(|b| b.0 > t) { continue }
                let n: V = std::array::from_fn(|i| (p[i] + q[i] * t) / a[i]);
                let long = dot(n, n).sqrt();
                best = Some((t, n.map(|v| v / long)));
            }
            let Some((t, n)) = best else { continue };
            let i = py * w + d * W + px;
            let z = look[2] * t;
            let shade = (0.62 + 0.38 * n[2]) * (0.75 + 0.25 * (z / 0.5).min(1.0));
            for (k, v) in [118.0, 112.0, 104.0].into_iter().enumerate() { color[i * 4 + k] = (v * shade) as u8 }
            color[i * 4 + 3] = 255;
            relief[i] = [0.5 + (n[0] * c - n[1] * s) / 2.0, 0.5 + (n[0] * s + n[1] * c) / 2.0, (z / TALL).clamp(0.0, 1.0), 0.0];
        } }
    }
    let (rw, rh) = (w / 2, h / 2);
    let mut grey = Vec::with_capacity(rw * rh * 4);
    for plane in 0..4 { for y in 0..rh { for x in 0..rw { grey.push((relief[y * 2 * w + x * 2][plane] * 255.0) as u8) } } }
    let frames: Vec<[usize; 6]> = (0..5).map(|d| [d * W, 0, W, H, W / 2, H - 48]).collect();
    let json = serde_json::json!({"size": [w, h], "zmax": TALL, "frames": frames, "anims": {"idle": {"first": 0, "n": 1, "dirs": 5, "fps": 1, "loop": true}}});
    (webp(&color, w, h, image_webp::ColorType::Rgba8), webp(&grey, rw, rh * 4, image_webp::ColorType::L8), json.to_string())
}

/// Boxes of clay: along x, along y and up, in metres.
const BOXES: [V; 8] = [[1.0, 1.0, 0.8], [1.0, 1.0, 2.0], [4.0, 0.3, 0.9], [0.3, 4.0, 0.9], [4.0, 0.3, 2.6], [0.3, 4.0, 2.6], [4.0, 2.0, 1.5], [2.0, 4.0, 1.5]];

fn boxes() -> (Vec<u8>, Vec<u8>, String) {
    let size = |b: &V| ((((b[0] + b[1]) / 2.0) * 160.0) as usize + 8, (((b[0] + b[1]) / 2.0) * 80.0 + b[2] * paint::RISE) as usize + 8);
    let (w, h) = BOXES.iter().map(size).fold((0, 0), |a, s| (a.0 + s.0.div_ceil(4) * 4, a.1.max(s.1)));
    let h = h.div_ceil(4) * 4;
    let (mut color, mut relief) = (vec![0u8; w * h * 4], vec![[0.5f32, 0.5, 0.0, 0.0]; w * h]);
    let (mut frames, mut left) = (vec![], 0);
    for b in &BOXES {
        let (bw, bh) = size(b);
        let foot = (bw as f32 / 2.0, bh as f32 - 4.0 - (b[0] + b[1]) / 4.0 * 80.0);
        frames.push([left as f32, 0.0, bw as f32, bh as f32, foot.0, foot.1]);
        for py in 0..bh { for px in 0..bw {
            let (sx, sy) = (px as f32 + 0.5 - foot.0, py as f32 + 0.5 - foot.1);
            // The lid, or else the lower of the two faces towards the viewer, seen as heights on the line of sight.
            let (lx, ly) = paint::unproject(sx, sy, b[2]);
            let (gx, gy) = paint::unproject(sx, sy, 0.0);
            let climb = |to: f32, from: f32| (to - from) / (paint::RISE / 80.0);
            let lid = lx.abs() <= b[0] / 2.0 && ly.abs() <= b[1] / 2.0;
            let (zx, zy) = (climb(b[0] / 2.0, gx), climb(b[1] / 2.0, gy));
            let hit = if lid { Some((b[2], [0.0, 0.0], 1.0)) } else {
                [(zx, [1.0, 0.0], 0.55), (zy, [0.0, 1.0], 0.75)].into_iter().filter(|(z, ..)| (0.0..=b[2]).contains(z)).find(|(z, n, _)| { let (x, y) = paint::unproject(sx, sy, *z); if n[0] > 0.0 { y.abs() <= b[1] / 2.0 + 0.01 } else { x.abs() <= b[0] / 2.0 + 0.01 } })
            };
            let Some((z, n, shade)) = hit else { continue };
            let i = py * w + left + px;
            for (k, v) in [112.0, 107.0, 100.0].into_iter().enumerate() { color[i * 4 + k] = (v * shade * (0.7 + 0.3 * (z / 0.4).min(1.0))) as u8 }
            color[i * 4 + 3] = 255;
            relief[i] = [0.5 + n[0] / 2.0, 0.5 + n[1] / 2.0, z / 3.0, 0.0];
        } }
        left += bw.div_ceil(4) * 4;
    }
    let (rw, rh) = (w / 2, h / 2);
    let mut grey = Vec::with_capacity(rw * rh * 4);
    for plane in 0..4 { for y in 0..rh { for x in 0..rw { grey.push((relief[y * 2 * w + x * 2][plane] * 255.0) as u8) } } }
    (webp(&color, w, h, image_webp::ColorType::Rgba8), webp(&grey, rw, rh * 4, image_webp::ColorType::L8), serde_json::json!({"size": [w, h], "zmax": 3.0, "frames": frames}).to_string())
}

fn webp(px: &[u8], w: usize, h: usize, kind: image_webp::ColorType) -> Vec<u8> { let mut out = vec![]; let _ = image_webp::WebPEncoder::new(&mut out).encode(px, w as u32, h as u32, kind); out }

impl Clay {
    /// The box that is most like something of this size, and the scale to draw it at.
    pub fn boxed(&self, x: f32, y: f32, tall: f32) -> (u32, f32) {
        let (x, y, tall) = (x.max(0.2), y.max(0.2), tall.max(0.3));
        let far = |b: &V| { let k = (x + y) / (b[0] + b[1]); ((b[0] / b[1]).ln() - (x / y).ln()).abs() + ((b[2] * k).ln() - tall.ln()).abs() * 0.6 };
        let i = (0..BOXES.len()).min_by(|a, b| far(&BOXES[*a]).total_cmp(&far(&BOXES[*b]))).unwrap_or(0);
        (i as u32, (x + y) / (BOXES[i][0] + BOXES[i][1]))
    }
    pub fn new(painter: &mut Painter) -> Clay {
        let mut add = |name: &str, form: Form| { let (color, relief, json) = sculpt(form); painter.add_sheet(name, color, relief, &json).expect("clay holds") };
        let (person, beast, machine, thing, sack) = (add("clay/person", PERSON), add("clay/beast", BEAST), add("clay/machine", MACHINE), add("clay/thing", THING), add("clay/sack", SACK));
        let (color, relief, json) = boxes();
        Clay { person, beast, machine, thing, sack, boxes: painter.add_sheet("clay/boxes", color, relief, &json).expect("clay holds") }
    }
}

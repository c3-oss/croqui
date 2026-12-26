//! Shadows of the small lamps: around each lamp, how far away and how high is what stands in the way.

use std::f32::consts::{PI, TAU};

/// Directions around a lamp.
pub const ROW: usize = 512;

/// A box or a post as light meets it.
#[derive(Clone, Copy)]
pub struct Block { pub at: [f32; 2], pub half: [f32; 2], pub turn: [f32; 2], pub round: bool, pub height: f32 }

/// Where a ray leaves a block; both are in the directions of the block.
fn exit(b: &Block, from: [f32; 2], way: [f32; 2]) -> Option<f32> {
    if b.round {
        let r = b.half[0].max(b.half[1]);
        let along = -(from[0] * way[0] + from[1] * way[1]);
        let off = from[0] * from[0] + from[1] * from[1] - along * along;
        let e = along + (r * r - off).max(0.0).sqrt();
        return (off < r * r && e > 0.0).then_some(e);
    }
    let (mut near, mut far) = (f32::MIN, f32::MAX);
    for k in 0..2 {
        if way[k].abs() < 1e-6 { if from[k].abs() > b.half[k] { return None } continue }
        let (a, c) = ((-b.half[k] - from[k]) / way[k], (b.half[k] - from[k]) / way[k]);
        near = near.max(a.min(c));
        far = far.min(a.max(c));
    }
    (far > near.max(0.0)).then_some(far)
}

/// Fills one row: distance and height of the nearest thing, then of the one that casts the longest shadow of the others.
pub fn fill(lamp: [f32; 4], blocks: &[Block], out: &mut [[f32; 4]]) {
    out.fill([1e3, 0.0, 1e3, -1e3]);
    let mut put = |k: usize, d: f32, h: f32| {
        let o = &mut out[k];
        let (mut d, mut h) = (d, h);
        if d < o[0] { (d, h, o[0], o[1]) = (o[0], o[1], d, h) }
        if d < 999.0 && (h - lamp[2]) / d > (o[3] - lamp[2]) / o[2] { (o[2], o[3]) = (d, h) }
    };
    for b in blocks {
        let (dx, dy) = (lamp[0] - b.at[0], lamp[1] - b.at[1]);
        let r = if b.round { b.half[0].max(b.half[1]) } else { b.half[0].hypot(b.half[1]) };
        let gap = dx.hypot(dy);
        if gap - r > lamp[3] { continue }
        let from = [dx * b.turn[0] + dy * b.turn[1], dy * b.turn[0] - dx * b.turn[1]];
        // From the middle of a block, how deep the lamp sits under its nearest side.
        let deep = if b.round { r - gap } else { (b.half[0] - from[0].abs()).min(b.half[1] - from[1].abs()) };
        // What holds a lamp lets its light out on the near side.
        let free = if deep <= 0.0 { 0.0 } else if b.half[0].min(b.half[1]) < 0.3 { continue } else { (deep * 2.2).max(0.9) };
        let (first, n) = if gap <= r { (0, ROW) } else {
            let (mid, wide) = ((-dy).atan2(-dx), (r / gap).asin());
            let k = |a: f32| (a / TAU + 0.5) * ROW as f32;
            let first = k(mid - wide).floor();
            (first as i32, (k(mid + wide).ceil() - first) as usize)
        };
        for k in first..first + n as i32 {
            let a = (k as f32 + 0.5) / ROW as f32 * TAU - PI;
            let (s, c) = a.sin_cos();
            let way = [c * b.turn[0] + s * b.turn[1], s * b.turn[0] - c * b.turn[1]];
            if let Some(e) = exit(b, from, way) { if e > free { put(k.rem_euclid(ROW as i32) as usize, e, b.height) } }
        }
    }
}

/// Directions that a soft edge reaches to each side.
const SIDE: usize = 5;
/// Rows as the shaders read them: distance of the first thing, of whatever is nearest around that direction, of the second thing, and both heights in one number.
pub fn pack(row: &[[f32; 4]], out: &mut [[f32; 4]]) {
    let high = |h: f32| (h * 32.0).round().clamp(0.0, 4095.0);
    for (k, o) in out.iter_mut().enumerate() {
        let near = (0..=2 * SIDE).map(|j| row[(k + ROW + j - SIDE) % ROW][0]).fold(f32::MAX, f32::min);
        let r = row[k];
        *o = [r[0], near, r[2], high(r[1]) + 4096.0 * high(r[3])];
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_wall_is_met_where_it_stands() {
        let wall = Block { at: [3.0, 0.0], half: [0.2, 1.0], turn: [1.0, 0.0], round: false, height: 2.0 };
        let post = Block { at: [0.0, -2.0], half: [0.5, 0.5], turn: [1.0, 0.0], round: true, height: 1.0 };
        let mut row = vec![[0.0; 4]; ROW];
        fill([0.0, 0.0, 1.5, 9.0], &[wall, post], &mut row);
        let to = |a: f32| row[((a / TAU + 0.5) * ROW as f32) as usize % ROW];
        assert!((to(0.0)[0] - 3.2).abs() < 0.01 && to(0.0)[1] == 2.0);
        assert!((to(-PI / 2.0)[0] - 2.5).abs() < 0.01);
        assert!(to(PI / 2.0)[0] > 999.0 && to(3.0)[0] > 999.0);
        // Turned by a quarter, the wall shows its narrow side.
        let turned = Block { turn: [0.0, 1.0], ..wall };
        fill([0.0, 0.0, 1.5, 9.0], &[turned], &mut row);
        assert!((row[ROW / 2][0] - 4.0).abs() < 0.01);
        let mut packed = row.clone();
        pack(&row, &mut packed);
        assert_eq!(packed[ROW / 2][3] % 4096.0 / 32.0, 2.0);
        let edge = (0..ROW).find(|&k| row[k][0] < 999.0).expect("the wall is there");
        assert!(packed[edge - 5][1] < 9.0 && packed[edge - 6][1] > 999.0, "the soft edge knows of the wall");
    }
    #[test]
    fn a_lamp_lights_past_what_holds_it() {
        let shed = Block { at: [0.0, 0.0], half: [2.0, 2.0], turn: [1.0, 0.0], round: false, height: 2.0 };
        let mut row = vec![[0.0; 4]; ROW];
        fill([1.9, 0.0, 1.5, 9.0], &[shed], &mut row);
        assert!(row[ROW / 2][0] > 999.0, "out through the near side");
        assert!((row[0][0] - 3.9).abs() < 0.1, "not through the shed");
    }
}

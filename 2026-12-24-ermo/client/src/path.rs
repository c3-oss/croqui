//! Ways around things: A* over the corners of the fine squares, then a string pulled tight.

use rules::Map;
use rules::map::FINE;
use std::cmp::Ordering;
use std::collections::BinaryHeap;

pub type Spot = [f32; 2];
const UNIT: f32 = 1.0 / FINE as f32;
const SIDES: [(i32, i32, f32); 8] = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)];

#[derive(PartialEq)]
struct Next { f: f32, at: u32 }
impl Eq for Next {}
impl Ord for Next { fn cmp(&self, o: &Next) -> Ordering { o.f.total_cmp(&self.f).then(o.at.cmp(&self.at)) } }
impl PartialOrd for Next { fn partial_cmp(&self, o: &Next) -> Option<Ordering> { Some(self.cmp(o)) } }

/// Where a body of one size fits, and the notes of the search, kept from one to the next.
pub struct Ways { w: i32, h: i32, r: f32, fits: Vec<bool>, cost: Vec<f32>, from: Vec<u32>, seen: Vec<u32>, round: u32 }

impl Ways {
    pub fn new(map: &Map, r: f32) -> Ways {
        let (w, h) = ((map.w * FINE + 1) as i32, (map.h * FINE + 1) as i32);
        let n = (w * h) as usize;
        let fits = (0..n as i32).map(|i| map.fits((i % w) as f32 * UNIT, (i / w) as f32 * UNIT, r)).collect();
        Ways { w, h, r, fits, cost: vec![0.0; n], from: vec![0; n], seen: vec![0; n], round: 0 }
    }
    fn index(&self, x: i32, y: i32) -> Option<usize> { (x >= 0 && y >= 0 && x < self.w && y < self.h).then(|| (y * self.w + x) as usize) }
    fn open(&self, x: i32, y: i32) -> bool { self.index(x, y).is_some_and(|i| self.fits[i]) }
    fn spot(&self, i: u32) -> Spot { [(i as i32 % self.w) as f32 * UNIT, (i as i32 / self.w) as f32 * UNIT] }

    /// Whether one can walk straight from a place to another.
    pub fn straight(&self, map: &Map, a: Spot, b: Spot) -> bool {
        let n = ((a[0] - b[0]).hypot(a[1] - b[1]) / 0.2).ceil().max(1.0);
        (1..=n as usize).all(|i| { let t = i as f32 / n; map.fits(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, self.r) })
    }

    /// The nearest corner where a body fits, around a place that may be pressed against a wall.
    fn enter(&self, map: &Map, p: Spot) -> Option<usize> {
        let (cx, cy) = ((p[0] / UNIT).round() as i32, (p[1] / UNIT).round() as i32);
        let mut best: Option<(f32, usize)> = None;
        for y in cy - 3..=cy + 3 { for x in cx - 3..=cx + 3 {
            if !self.open(x, y) { continue }
            let (sx, sy) = (x as f32 * UNIT, y as f32 * UNIT);
            let far = (sx - p[0]).hypot(sy - p[1]) + if self.straight(map, p, [sx, sy]) { 0.0 } else { 4.0 };
            if best.is_none_or(|b| far < b.0) { best = Some((far, (y * self.w + x) as usize)) }
        } }
        best.map(|b| b.1)
    }

    /// Turning points from a place until `near` metres from another. When there is no way it ends as close as one can get.
    /// `reach` limits how many corners are looked at.
    pub fn find(&mut self, map: &Map, a: Spot, b: Spot, near: f32, reach: usize) -> Vec<Spot> {
        let far = (a[0] - b[0]).hypot(a[1] - b[1]);
        if far <= near { return vec![] }
        let end = { let t = (far - near) / far; [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t] };
        if self.straight(map, a, end) { return vec![end] }
        let Some(start) = self.enter(map, a) else { return vec![] };
        self.round += 1;
        let guess = |s: Spot| { let (u, v) = ((s[0] - b[0]).abs(), (s[1] - b[1]).abs()); (u.max(v) + 0.414 * u.min(v) - near).max(0.0) };
        let mut heap = BinaryHeap::new();
        let first = guess(self.spot(start as u32));
        (self.cost[start], self.from[start], self.seen[start]) = (0.0, u32::MAX, self.round);
        heap.push(Next { f: first, at: start as u32 });
        let (mut best, mut looked, mut there) = ((first, start), 0, false);
        while let Some(Next { f, at }) = heap.pop() {
            let i = at as usize;
            let left = guess(self.spot(at));
            if f > self.cost[i] + left + 0.001 { continue }
            if left < best.0 { best = (left, i) }
            if left <= UNIT * 0.5 { there = true; break }
            looked += 1;
            if looked > reach { break }
            let (x, y) = (at as i32 % self.w, at as i32 / self.w);
            for (dx, dy, long) in SIDES {
                if !self.open(x + dx, y + dy) || dx != 0 && dy != 0 && !(self.open(x + dx, y) && self.open(x, y + dy)) { continue }
                let j = ((y + dy) * self.w + x + dx) as usize;
                let cost = self.cost[i] + long * UNIT;
                if self.seen[j] == self.round && self.cost[j] <= cost { continue }
                (self.cost[j], self.from[j], self.seen[j]) = (cost, at, self.round);
                heap.push(Next { f: cost + guess(self.spot(j as u32)), at: j as u32 });
            }
        }
        let (mut way, mut at) = (vec![], best.1 as u32);
        while at != u32::MAX { way.push(self.spot(at)); at = self.from[at as usize] }
        way.reverse();
        if there && near < UNIT && way.last().is_some_and(|l| self.straight(map, *l, b)) { way.push(b) }
        self.pull(map, a, way)
    }

    fn pull(&self, map: &Map, a: Spot, way: Vec<Spot>) -> Vec<Spot> {
        let (mut out, mut at, mut i) = (vec![], a, 0);
        while i < way.len() {
            // Look far first, by halves, so that long ways do not cost their square.
            let mut j = i;
            let mut hop = (way.len() - 1 - i).min(64);
            while hop > 0 { if j + hop < way.len() && self.straight(map, at, way[j + hop]) { j += hop } else { hop /= 2 } }
            out.push(way[j]);
            at = way[j];
            i = j + 1;
        }
        out
    }
}

#[cfg(test)]
pub mod tests {
    use super::*;

    /// A field with a wall across it and one gap.
    pub fn field(walls: &str) -> Map {
        use std::fmt::Write;
        let mut cells = String::new();
        for _ in 0..40 * 40 / 3 { cells.push_str("AAAA") }
        let _ = write!(cells, "AA==");
        let id = &rules::content().maps[0].id;
        Map::read(&format!(r##"{{"id":"{id}","w":40,"h":40,"ground":{{"materials":["dirt"],"cells":"{cells}"}},"props":[],"walls":{walls},"portals":[],"start":[5,5],"sky":{{"ambient":"#111111","key":"#111111","fog":"#111111","haze":0.5,"grade":["#000000","#808080","#ffffff"]}}}}"##)).unwrap()
    }

    fn walk(map: &Map, mut p: Spot, way: &[Spot]) -> Spot {
        for t in way {
            for _ in 0..400 {
                let (dx, dy) = (t[0] - p[0], t[1] - p[1]);
                let far = dx.hypot(dy);
                if far < 0.02 { break }
                let s = 0.23f32.min(far) / far;
                p = map.walk(p[0], p[1], dx * s, dy * s, 0.35).into();
            }
        }
        p
    }

    #[test]
    fn it_finds_the_gap_and_pulls_the_string() {
        let map = field("[[20, 0, 21, 30], [20, 31, 21, 40]]");
        let mut w = Ways::new(&map, 0.35);
        let way = w.find(&map, [5.0, 5.0], [35.0, 6.0], 0.0, 100_000);
        assert!(way.len() <= 5, "{way:?}");
        let end = walk(&map, [5.0, 5.0], &way);
        assert!((end[0] - 35.0).hypot(end[1] - 6.0) < 0.1, "{end:?} by {way:?}");
        assert_eq!(w.find(&map, [5.0, 5.0], [15.0, 9.0], 0.0, 100_000).len(), 1);
    }

    #[test]
    fn it_stops_near_what_cannot_be_entered() {
        let map = field("[[18, 18, 22, 22]]");
        let mut w = Ways::new(&map, 0.35);
        let end = walk(&map, [5.0, 5.0], &w.find(&map, [5.0, 5.0], [20.0, 20.0], 0.0, 100_000));
        assert!((end[0] - 20.0).hypot(end[1] - 20.0) < 3.6, "{end:?}");
        let end = walk(&map, [5.0, 20.0], &w.find(&map, [5.0, 20.0], [35.0, 20.0], 2.0, 100_000));
        assert!((end[0] - 35.0).hypot(end[1] - 20.0) < 2.3, "{end:?}");
        assert!(w.find(&map, [5.0, 5.0], [6.0, 5.0], 1.5, 100).is_empty());
    }
}

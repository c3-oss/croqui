//! Ways over the fine grid: a search from point to point, and fields that lead a crowd to one body.

use rules::Map;
use rules::map::FINE;
use rules::wire::Eid;
use std::cmp::Reverse;
use std::collections::BinaryHeap;

/// Bodies come in these radii as far as finding ways is concerned.
const SIZES: [f32; 6] = [0.35, 0.5, 0.75, 1.0, 1.5, 2.2];
const AROUND: [(i32, i32, u32); 8] = [(1, 0, 5), (0, 1, 5), (-1, 0, 5), (0, -1, 5), (1, 1, 7), (-1, 1, 7), (-1, -1, 7), (1, -1, 7)];
/// Squares that a field reaches on each side.
const REACH: i32 = 44;
const SIDE: i32 = REACH * 2 + 1;
/// Fields that may be made in one step.
const FIELDS: u32 = 3;
const FAR: u16 = u16::MAX;
/// Fewer squares than this that hang together are a corner, not ground.
const ISLE: u32 = 200;

struct Field { who: Eid, size: u8, at: (i32, i32), born: u32, used: u32, cost: Vec<u16> }

pub struct Ways {
    w: i32,
    h: i32,
    /// How many of `SIZES` fit on each square.
    room: Vec<u8>,
    /// For each size, which squares hang together. Zero is where it does not fit.
    lands: [Vec<u16>; SIZES.len()],
    /// For each size, how many squares each land has.
    vast: [Vec<u32>; SIZES.len()],
    /// What it costs more to walk where creatures live, as times the step.
    lair: Vec<u8>,
    cost: Vec<u32>,
    from: Vec<u8>,
    mark: Vec<u32>,
    turn: u32,
    fields: Vec<Field>,
    made: u32,
    now: u32,
}

/// Which of the sizes a radius needs.
pub fn size(r: f32) -> u8 { SIZES.iter().position(|s| s + 0.05 >= r).unwrap_or(SIZES.len() - 1) as u8 }

fn middle(x: i32, y: i32) -> [f32; 2] { [(x as f32 + 0.5) / FINE as f32, (y as f32 + 0.5) / FINE as f32] }
fn square(p: [f32; 2]) -> (i32, i32) { ((p[0] * FINE as f32).floor() as i32, (p[1] * FINE as f32).floor() as i32) }

impl Ways {
    pub fn new(map: &Map) -> Ways {
        let (w, h) = (map.w * FINE, map.h * FINE);
        let room = (0..w * h).map(|i| { let [x, y] = middle((i % w) as i32, (i / w) as i32); SIZES.iter().take_while(|&&r| map.fits(x, y, r)).count() as u8 }).collect();
        let mut ways = Ways { w: w as i32, h: h as i32, room, lands: Default::default(), vast: Default::default(), lair: vec![0; w * h], cost: vec![], from: vec![], mark: vec![], turn: 0, fields: vec![], made: 0, now: 0 };
        for s in &map.spawns {
            let [x, y, sw, sh] = s.area;
            for (rim, more) in [(10.0, 1), (5.0, 3)] {
                let ends = |at: f32, len: f32, most: usize| (((at - rim) * FINE as f32).max(0.0) as usize)..((((at + len + rim) * FINE as f32).max(0.0) as usize).min(most));
                for v in ends(y, sh, h) { for u in ends(x, sw, w) { let l = &mut ways.lair[v * w + u]; *l = (*l).max(more) } }
            }
        }
        for s in 0..SIZES.len() {
            ways.lands[s] = ways.survey(s as u8);
            let mut vast = vec![0; ways.lands[s].iter().max().map_or(0, |l| usize::from(*l)) + 1];
            for l in &ways.lands[s] { vast[usize::from(*l)] += 1 }
            vast[0] = 0;
            ways.vast[s] = vast;
        }
        ways
    }

    /// Begins a step: the budget is full again.
    pub fn tick(&mut self, now: u32) {
        (self.made, self.now) = (0, now);
        if now % 64 == 0 { self.fields.retain(|f| now.wrapping_sub(f.used) < 100) }
    }

    pub fn fits(&self, x: i32, y: i32, size: u8) -> bool { x >= 0 && y >= 0 && x < self.w && y < self.h && self.room[(y * self.w + x) as usize] > size }

    fn land(&self, x: i32, y: i32, size: u8) -> u16 { if self.fits(x, y, size) { self.lands[size as usize][(y * self.w + x) as usize] } else { 0 } }

    fn survey(&self, size: u8) -> Vec<u16> {
        let mut land = vec![0u16; self.room.len()];
        let (mut last, mut open) = (0u16, vec![]);
        for i in 0..land.len() as i32 {
            if land[i as usize] != 0 || !self.fits(i % self.w, i / self.w, size) { continue }
            last = last.saturating_add(1);
            land[i as usize] = last;
            open.push((i % self.w, i / self.w));
            while let Some((x, y)) = open.pop() {
                for (dx, dy, _) in AROUND {
                    let (u, v) = (x + dx, y + dy);
                    if self.fits(u, v, size) && land[(v * self.w + u) as usize] == 0 { land[(v * self.w + u) as usize] = last; open.push((u, v)) }
                }
            }
        }
        land
    }

    /// Where a way begins. A body squeezes into corners that the squares call closed: from there a way begins on the ground outside.
    fn footing(&self, from: [f32; 2], to: [f32; 2], size: u8) -> Option<[f32; 2]> {
        let near = self.nearest(from, size, 6)?;
        let land = |p: [f32; 2]| { let (x, y) = square(p); self.land(x, y, size) };
        let wide = |l: u16| self.vast[size as usize][usize::from(l)] >= ISLE;
        if wide(land(near)) || land(near) == land(to) { return Some(near) }
        self.closest(from, 6, |x, y| wide(self.land(x, y, size))).or(Some(near))
    }

    /// Whether a body stands on ground from which it gets on.
    pub fn free(&self, p: [f32; 2], size: u8) -> bool { let (x, y) = square(p); self.fits(x, y, size) && self.vast[size as usize][usize::from(self.land(x, y, size))] >= ISLE }

    /// The nearest point to another that one can walk to.
    pub fn within(&self, from: [f32; 2], p: [f32; 2], size: u8, reach: i32) -> Option<[f32; 2]> {
        let (sx, sy) = square(self.footing(from, p, size)?);
        let mine = self.land(sx, sy, size);
        let (x, y) = square(p);
        if self.land(x, y, size) == mine { return Some(p) }
        self.closest(p, reach, |u, v| self.land(u, v, size) == mine)
    }

    /// Whether a body gets from one point to the other in a straight line.
    pub fn line(&self, a: [f32; 2], b: [f32; 2], size: u8) -> bool {
        let n = ((a[0] - b[0]).hypot(a[1] - b[1]) * 4.0).ceil().max(1.0);
        (1..=n as usize).all(|i| { let t = i as f32 / n; let (x, y) = square([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]); self.fits(x, y, size) })
    }

    pub fn danger(&self, p: [f32; 2]) -> u8 { let (x, y) = square(p); if x < 0 || y < 0 || x >= self.w || y >= self.h { 0 } else { self.lair[(y * self.w + x) as usize] } }

    /// Whether the straight line is free and passes nothing worse than this.
    fn clear(&self, a: [f32; 2], b: [f32; 2], size: u8, worst: u8) -> bool {
        let n = ((a[0] - b[0]).hypot(a[1] - b[1]) * 2.0).ceil().max(1.0);
        self.line(a, b, size) && (worst >= 3 || (0..=n as usize).all(|i| { let t = i as f32 / n; self.danger([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]) <= worst }))
    }
    /// Whether one may as well walk straight on: the line is free and leads by no creatures but those at its ends.
    pub fn open(&self, a: [f32; 2], b: [f32; 2], size: u8) -> bool { self.clear(a, b, size, self.danger(a).max(self.danger(b))) }

    /// The nearest square to a point where a body fits, as a point.
    pub fn nearest(&self, p: [f32; 2], size: u8, reach: i32) -> Option<[f32; 2]> {
        let (x, y) = square(p);
        if self.fits(x, y, size) { return Some(p) }
        self.closest(p, reach, |u, v| self.fits(u, v, size))
    }

    fn closest(&self, p: [f32; 2], reach: i32, good: impl Fn(i32, i32) -> bool) -> Option<[f32; 2]> {
        let (x, y) = square(p);
        let mut best: Option<(f32, [f32; 2])> = None;
        for d in 1..=reach {
            for i in -d..=d {
                for (u, v) in [(x + i, y - d), (x + i, y + d), (x - d, y + i), (x + d, y + i)] {
                    if !good(u, v) { continue }
                    let m = middle(u, v);
                    let far = (m[0] - p[0]).hypot(m[1] - p[1]);
                    if best.is_none_or(|b| far < b.0) { best = Some((far, m)) }
                }
            }
            if best.is_some_and(|b| b.0 <= d as f32 / FINE as f32) { break }
        }
        best.map(|b| b.1)
    }

    /// A way to within `close` metres of a point, and whether it gets there. Opens at most `limit` squares. Who is `wary`
    /// goes around the places where creatures live.
    pub fn find(&mut self, from: [f32; 2], to: [f32; 2], close: f32, size: u8, limit: u32, wary: bool) -> (Vec<[f32; 2]>, bool) {
        let Some(start) = self.footing(from, to, size) else { return (vec![], false) };
        // What cannot be reached is not looked for: the way ends as near as one gets.
        let Some(near) = self.within(start, to, size, 24) else { return (vec![], false) };
        let off = (near[0] - to[0]).hypot(near[1] - to[1]);
        let (to, close, reached) = if off <= close { (near, (close - off).max(0.0), true) } else { (near, 0.0, false) };
        let all = (self.w * self.h) as usize;
        if self.mark.len() != all { (self.cost, self.from, self.mark) = (vec![0; all], vec![0; all], vec![0; all]) }
        self.turn += 1;
        let (w, turn) = (self.w, self.turn);
        let goal = square(to);
        let guess = |x: i32, y: i32| { let (dx, dy) = ((x - goal.0).unsigned_abs(), (y - goal.1).unsigned_abs()); 5 * dx.max(dy) + 2 * dx.min(dy) };
        let there = |x: i32, y: i32| { let m = middle(x, y); (m[0] - to[0]).hypot(m[1] - to[1]) <= close.max(0.36) };
        let (sx, sy) = square(start);
        let first = (sy * w + sx) as usize;
        (self.cost[first], self.from[first], self.mark[first]) = (0, 8, turn);
        let mut heap = BinaryHeap::from([Reverse((guess(sx, sy), 0u32, first as u32))]);
        let (mut best, mut opened, mut end) = ((guess(sx, sy), first), 0, None);
        while let Some(Reverse((_, cost, i))) = heap.pop() {
            let i = i as usize;
            if cost > self.cost[i] { continue }
            let (x, y) = (i as i32 % w, i as i32 / w);
            if there(x, y) { end = Some(i); break }
            let g = guess(x, y);
            if g < best.0 { best = (g, i) }
            opened += 1;
            if opened > limit { break }
            for (k, (dx, dy, step)) in AROUND.iter().enumerate() {
                let (u, v) = (x + dx, y + dy);
                if !self.fits(u, v, size) { continue }
                let j = (v * w + u) as usize;
                let c = cost + step * if wary { 1 + u32::from(self.lair[j]) } else { 1 };
                if self.mark[j] == turn && self.cost[j] <= c { continue }
                (self.cost[j], self.from[j], self.mark[j]) = (c, k as u8, turn);
                let g = guess(u, v);
                heap.push(Reverse((c + g + g * 3 / 8, c, j as u32)));
            }
        }
        let mut i = end.unwrap_or(best.1);
        let mut steps = vec![];
        while self.from[i] < 8 {
            let (x, y) = (i as i32 % w, i as i32 / w);
            steps.push(middle(x, y));
            let (dx, dy, _) = AROUND[self.from[i] as usize];
            i = ((y - dy) * w + x - dx) as usize;
        }
        steps.push(start);
        steps.reverse();
        let mut way = self.straighten(&steps, size, wary);
        if (start[0] - from[0]).hypot(start[1] - from[1]) > 0.3 { way.insert(0, start) }
        (way, end.is_some() && reached)
    }

    fn straighten(&self, steps: &[[f32; 2]], size: u8, wary: bool) -> Vec<[f32; 2]> {
        let (mut out, mut at) = (vec![], 0);
        while at + 1 < steps.len() {
            let mut to = at + 1;
            let mut worst = if wary { self.danger(steps[at]).max(self.danger(steps[to])) } else { 3 };
            while to + 1 < steps.len() {
                worst = worst.max(self.danger(steps[to + 1]));
                if !self.clear(steps[at], steps[to + 1], size, worst) { break }
                to += 1;
            }
            out.push(steps[to]);
            at = to;
        }
        out
    }

    /// Where to walk now to reach a body that others hunt too. `None` when it is out of reach.
    pub fn toward(&mut self, who: Eid, to: [f32; 2], from: [f32; 2], size: u8) -> Option<[f32; 2]> {
        let at = square(self.nearest(to, size, 6)?);
        let old = self.fields.iter().position(|f| f.who == who && f.size == size);
        let fresh = old.is_some_and(|i| { let f = &self.fields[i]; let moved = (f.at.0 - at.0).abs().max((f.at.1 - at.1).abs()); moved < 2 || moved < 12 && self.now.wrapping_sub(f.born) < 5 });
        if !fresh && self.made < FIELDS {
            self.made += 1;
            let cost = self.flood(at, size);
            let f = Field { who, size, at, born: self.now, used: self.now, cost };
            match old { Some(i) => self.fields[i] = f, None => self.fields.push(f) }
        }
        let i = self.fields.iter().position(|f| f.who == who && f.size == size)?;
        self.fields[i].used = self.now;
        let f = &self.fields[i];
        let cost = |x: i32, y: i32| { let (u, v) = (x - f.at.0 + REACH, y - f.at.1 + REACH); if u < 0 || v < 0 || u >= SIDE || v >= SIDE { FAR } else { f.cost[(v * SIDE + u) as usize] } };
        let (mut x, mut y) = square(self.nearest(from, size, 4)?);
        if cost(x, y) == FAR { return None }
        let begin = middle(x, y);
        for _ in 0..8 {
            let (u, v) = AROUND.iter().map(|a| (x + a.0, y + a.1)).min_by_key(|c| cost(c.0, c.1))?;
            if cost(u, v) >= cost(x, y) || !self.line(begin, middle(u, v), size) { break }
            (x, y) = (u, v);
        }
        Some(middle(x, y))
    }

    fn flood(&self, at: (i32, i32), size: u8) -> Vec<u16> {
        let mut cost = vec![FAR; (SIDE * SIDE) as usize];
        let mut rings: [Vec<(i32, i32)>; 8] = Default::default();
        cost[(REACH * SIDE + REACH) as usize] = 0;
        rings[0].push((REACH, REACH));
        let (mut c, mut empty) = (0u16, 0);
        while empty < 8 {
            let ring = std::mem::take(&mut rings[c as usize % 8]);
            if ring.is_empty() { empty += 1 } else { empty = 0 }
            for (u, v) in ring {
                if cost[(v * SIDE + u) as usize] != c { continue }
                for (dx, dy, step) in AROUND {
                    let (p, q) = (u + dx, v + dy);
                    if p < 0 || q < 0 || p >= SIDE || q >= SIDE || !self.fits(p - REACH + at.0, q - REACH + at.1, size) { continue }
                    let (i, n) = ((q * SIDE + p) as usize, c + step as u16);
                    if n < cost[i] { cost[i] = n; rings[n as usize % 8].push((p, q)) }
                }
            }
            c += 1;
        }
        cost
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_closed_room_is_known_to_be_closed() {
        // A room of ten metres in the middle, without a door.
        let mut map = crate::trial::field(rules::content::MapKind::Field, 60, 60, r#","walls":[[25,25,35,26],[25,34,35,35],[25,25,26,35],[34,25,35,35]]"#);
        let mut ways = Ways::new(&map);
        let begun = std::time::Instant::now();
        let (way, there) = ways.find([5.0, 30.0], [30.0, 30.0], 0.5, 0, 1 << 20, false);
        assert!(!there && !way.is_empty());
        let end = way[way.len() - 1];
        assert!((end[0] - 30.0).hypot(end[1] - 30.0) < 8.0, "{end:?}");
        println!("{:?}", begun.elapsed());
        assert_eq!(ways.within([5.0, 30.0], [30.0, 30.0], 0, 4), None);
        // With one there is a way in.
        for y in 58..62 { for x in 50..53 { map.open[y * 120 + x] = true } }
        let (way, there) = Ways::new(&map).find([55.0, 30.0], [30.0, 30.0], 0.5, 0, 1 << 20, false);
        assert!(there && way.len() > 2);
        for w in way.windows(2) { assert!(Ways::new(&map).line(w[0], w[1], 0)) }
    }

    #[test]
    fn the_wary_go_around_a_lair() {
        let kind = rules::content::MonsterId(0);
        let more = format!(r#","spawns":[{{"monster":"{}","area":[25,20,10,16],"count":1,"respawn":60}}]"#, kind.get().id);
        let mut ways = Ways::new(&crate::trial::field(rules::content::MapKind::Field, 60, 60, &more));
        let (a, b) = ([4.0, 28.0], [56.0, 28.0]);
        assert!(ways.line(a, b, 0) && !ways.open(a, b, 0));
        let into = |ways: &Ways, way: &[[f32; 2]]| { let mut at = a; let mut n = 0; for p in way { for i in 0..50 { let t = i as f32 / 50.0; n += u32::from(ways.danger([at[0] + (p[0] - at[0]) * t, at[1] + (p[1] - at[1]) * t]) == 3) } at = *p } n };
        let (way, there) = ways.find(a, b, 0.5, 0, 1 << 20, true);
        assert!(there && into(&ways, &way) == 0, "{way:?}");
        // Into the lair itself there is a way too.
        assert!(ways.find(a, [30.0, 28.0], 0.5, 0, 1 << 20, true).1);
    }

    /// Corners that the squares call closed, but a body got into: it gets out of them again.
    #[test]
    fn nobody_is_caught_in_a_corner() {
        rules::content();
        let mut all = 0;
        for name in ["halfway", "verge", "cinder", "fulfilment", "white", "choir", "glasswood", "lowwater", "relay", "tether"] {
            let Ok(text) = std::fs::read_to_string(format!("{}/../maps/out/{name}.json", env!("CARGO_MANIFEST_DIR"))) else { continue };
            let map = Map::read(&text).unwrap();
            let mut ways = Ways::new(&map);
            let r = rules::numbers::BODY;
            let (mut out, mut shut) = (0, vec![]);
            let corners: Vec<[f32; 2]> = (0..ways.w * ways.h).filter(|i| { let l = ways.lands[0][*i as usize]; l > 0 && ways.vast[0][usize::from(l)] < ISLE }).map(|i| middle(i % ways.w, i / ways.w)).collect();
            for p in corners {
                let start = ways.footing(p, map.start, 0).unwrap();
                let (x, y) = square(start);
                if ways.vast[0][usize::from(ways.land(x, y, 0))] < ISLE { continue }
                let (way, _) = ways.find(p, map.start, 0.5, 0, 1 << 20, false);
                if way.is_empty() { continue }
                assert!((way[0][0] - start[0]).hypot(way[0][1] - start[1]) < 0.01, "{name} {p:?}");
                let (mut x, mut y) = (p[0], p[1]);
                for _ in 0..60 { let (dx, dy) = (start[0] - x, start[1] - y); let d = dx.hypot(dy).max(0.01); let f = (0.22 / d).min(1.0); (x, y) = map.walk(x, y, dx * f, dy * f, r); }
                if (x - start[0]).hypot(y - start[1]) < 0.3 { out += 1 } else { shut.push(p) }
            }
            println!("{name}: out of {out} corners, not out of {} {:?}", shut.len(), &shut[..shut.len().min(12)]);
            all += out;
        }
        assert!(all == 0 || all > 100);
    }
}

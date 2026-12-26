//! The character's own walking, ahead of the server and corrected by it.

use crate::path::Spot;
use rules::wire::Up;
use rules::{Map, STEP, numbers};
use std::collections::VecDeque;

/// A step that was sent and not yet acknowledged.
#[derive(Clone, Copy, Debug)]
struct Step { seq: u32, dx: i8, dy: i8, speed: f32, sent: f64 }

/// A dash that is played before the server tells of it, with the metres that are left of it.
#[derive(Clone, Copy, Debug)]
struct Dash { way: Spot, speed: f32, left: f32, from: f64 }

#[derive(Clone, Debug)]
pub struct Feet {
    /// Where the last step ended and where it began.
    pub at: Spot,
    was: Spot,
    /// When the last step was made.
    clock: f64,
    /// Standing, and when that was last seen.
    rests: bool,
    asked: f64,
    seq: u32,
    steps: VecDeque<Step>,
    /// What is still to be hidden of the last corrections.
    off: Spot,
    dash: Option<Dash>,
    /// Until when the server may still be behind a dash.
    trust: f64,
    /// Metres a second without what the ground does.
    pub speed: f32,
    /// The server lets no step move one now.
    pub stuck: bool,
    /// Seconds to the server and back.
    pub lag: f32,
    /// Between the clock of the server and that of the client, as the quickest frames show it.
    apart: Option<f64>,
    /// When the last frame would have come at the best.
    word: f64,
    /// How many corrections were seen, their metres and the longest, for checks.
    pub fixes: u32,
    pub fixed: [f32; 2],
}

/// Steps that are made up for after a slow picture. The server lets twelve come at once.
const MISSED: f64 = 10.0;

impl Feet {
    pub fn new(at: Spot) -> Feet { Feet { at, was: at, clock: 0.0, rests: true, asked: 0.0, seq: 0, steps: VecDeque::new(), off: [0.0; 2], dash: None, trust: 0.0, speed: 4.6, stuck: false, lag: 0.1, apart: None, word: 0.0, fixes: 0, fixed: [0.0; 2] } }

    fn pace(&self, map: &Map, p: Spot, speed: f32) -> f32 { speed * STEP * if map.heavy(p[0], p[1]) { numbers::MIRE } else { 1.0 } }
    fn walked(&self, map: &Map, p: Spot, s: &Step) -> Spot {
        let far = self.pace(map, p, s.speed) / 100.0;
        map.walk(p[0], p[1], f32::from(s.dx) * far, f32::from(s.dy) * far, numbers::BODY).into()
    }

    /// Metres of free way ahead, at most `most`.
    pub fn room(&self, map: &Map, way: Spot, most: f32) -> f32 {
        let (mut p, mut far) = (self.at, 0.0);
        while far < most - 0.001 {
            let q: Spot = map.walk(p[0], p[1], way[0] * 0.2, way[1] * 0.2, numbers::BODY).into();
            let step = (q[0] - p[0]).hypot(q[1] - p[1]);
            if step < 0.06 { break }
            (p, far) = (q, far + step);
        }
        far
    }

    /// Metres of the next step here.
    pub fn stride(&self, map: &Map) -> f32 { self.pace(map, self.at, self.speed) }
    pub fn dashing(&self) -> bool { self.dash.is_some() }
    pub fn dash(&mut self, way: Spot, speed: f32, metres: f32, from: f64) { self.dash = Some(Dash { way, speed, left: metres, from }); self.trust = from + f64::from(metres / speed.max(1.0) + self.lag) + 0.15 }

    /// Whether it is time for another step. After a rest the first one comes at once.
    pub fn due(&self, now: f64) -> bool { if self.rests { now > self.asked } else { now - self.clock >= f64::from(STEP) - 1e-6 } }
    fn tick(&mut self, now: f64) {
        // From the last picture on, so that this one already shows the move.
        let last = if self.rests { self.asked } else { self.clock };
        self.clock = if now - last > f64::from(STEP) * MISSED || self.rests && self.dash.is_some() { now } else if self.rests { last } else { last + f64::from(STEP) };
        (self.was, self.asked) = (self.at, now);
    }

    /// Walks along a vector of length 1 or less, and says what to tell the server.
    pub fn step(&mut self, map: &Map, way: Spot, now: f64) -> Option<Up> {
        self.tick(now);
        // Step for step what the server does.
        if let Some(d) = &mut self.dash && self.clock >= d.from - 1e-6 {
            let far = (d.speed * STEP).min(d.left);
            let to: Spot = map.walk(self.at[0], self.at[1], d.way[0] * far, d.way[1] * far, numbers::BODY).into();
            d.left -= far;
            if d.left <= 0.001 || (to[0] - self.at[0]).hypot(to[1] - self.at[1]) < far * 0.3 { self.dash = None }
            (self.at, self.rests) = (to, false);
            return None;
        }
        let (dx, dy) = ((way[0] * 100.0).round() as i8, (way[1] * 100.0).round() as i8);
        self.rests = (dx, dy) == (0, 0) || self.stuck;
        if self.rests { return None }
        self.seq += 1;
        let s = Step { seq: self.seq, dx, dy, speed: self.speed, sent: now };
        self.at = self.walked(map, self.at, &s);
        self.steps.push_back(s);
        if self.steps.len() > 60 { self.steps.pop_front(); }
        Some(Up::Step { seq: s.seq, dx, dy })
    }

    /// When a frame would have come if nothing had held it up. After a lost piece several old ones come at once.
    pub fn meant(&mut self, tick: u32, now: f64) -> f64 {
        let (then, was) = (f64::from(tick) * f64::from(STEP), self.apart);
        // Slowly upwards, because clocks drift and ways grow longer.
        let apart = was.map_or(now - then, |a| (a + 0.0005).min(now - then));
        self.apart = Some(if was.is_some_and(|a| now - then - a > 3.0) { now - then } else { apart });
        self.word = self.apart.unwrap_or(0.0) + then;
        self.word
    }

    /// The word of the server: where one stands after the step `ack`.
    pub fn hear(&mut self, map: &Map, at: Spot, ack: u32, stuck: bool, now: f64) {
        while let Some(s) = self.steps.front().filter(|s| s.seq <= ack) {
            if s.seq == ack { let took = (now - s.sent) as f32; self.lag = (self.lag + (took - self.lag) * if took < self.lag { 0.4 } else { 0.03 }).clamp(0.0, 1.5) }
            self.steps.pop_front();
        }
        self.seq = self.seq.max(ack);
        let word = if self.apart.is_some() { self.word.clamp(now - 1.0, now) } else { now };
        if word < self.trust && (at[0] - self.at[0]).hypot(at[1] - self.at[1]) < 14.0 { return }
        let mut p = at;
        if !stuck { for s in &self.steps { p = self.walked(map, p, s) } }
        let (ex, ey) = (self.at[0] - p[0], self.at[1] - p[1]);
        let wrong = ex.hypot(ey);
        if wrong < 0.004 { return }
        if wrong > 0.05 { self.fixes += 1; self.fixed = [self.fixed[0] + wrong, self.fixed[1].max(wrong)] }
        self.at = p;
        if wrong > 4.0 { (self.was, self.off) = (p, [0.0; 2]); return }
        self.was = [self.was[0] - ex, self.was[1] - ey];
        self.off = [self.off[0] + ex, self.off[1] + ey];
    }

    /// Lets the corrections fade. Once a picture.
    pub fn ease(&mut self, dt: f32) { let k = (-dt * 11.0).exp(); self.off = [self.off[0] * k, self.off[1] * k] }

    /// Where the character is in this picture.
    pub fn shown(&self, now: f64) -> Spot {
        let t = ((now - self.clock) / f64::from(STEP)).clamp(0.0, 1.0) as f32;
        [self.was[0] + (self.at[0] - self.was[0]) * t + self.off[0], self.was[1] + (self.at[1] - self.was[1]) * t + self.off[1]]
    }

    /// Stands somewhere else, all at once.
    pub fn put(&mut self, at: Spot) { (self.at, self.was, self.off, self.dash, self.trust) = (at, at, [0.0; 2], None, 0.0); self.steps.clear() }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::path::tests::field;

    /// A server that hears each step after a while and answers after the same while.
    fn play(slow_server: f32, away: u32) -> (Feet, Spot, f32) {
        let map = field("[[20, 0, 21, 30]]");
        let (mut f, mut there) = (Feet::new([15.0, 15.0]), [15.0f32, 15.0]);
        let (mut up, mut down): (VecDeque<(u32, Up)>, VecDeque<(u32, Spot, u32)>) = Default::default();
        let (mut ack, mut jump, mut last) = (0, 0.0f32, f.shown(0.0));
        for i in 0..1200u32 {
            let now = f64::from(i) / 120.0 + 1.0;
            if i < 1000 { while f.due(now) { let a = i as f32 / 200.0; if let Some(u) = f.step(&map, [a.cos(), a.sin()], now) { up.push_back((i + away, u)) } } }
            while up.front().is_some_and(|u| u.0 <= i) {
                if let Some((_, Up::Step { seq, dx, dy })) = up.pop_front() { let k = 4.6 * STEP / 100.0 * slow_server; there = map.walk(there[0], there[1], f32::from(dx) * k, f32::from(dy) * k, numbers::BODY).into(); ack = seq }
            }
            if i % 12 == 0 { down.push_back((i + away, there, ack)) }
            while down.front().is_some_and(|d| d.0 <= i) { let d = down.pop_front().unwrap(); f.hear(&map, d.1, d.2, false, now) }
            f.ease(1.0 / 120.0);
            let s = f.shown(now);
            jump = jump.max((s[0] - last[0]).hypot(s[1] - last[1]));
            last = s;
        }
        (f, there, jump)
    }

    #[test]
    fn a_frame_that_was_held_up_belongs_to_the_past() {
        let mut f = Feet::new([0.0; 2]);
        for t in 0..40 { let now = 7.0 + f64::from(t) * 0.1; assert!((f.meant(t * 2, now + f64::from(t % 3) * 0.01) - now).abs() < 0.005) }
        // Four frames at once: the oldest is 0.3 s late.
        for t in 40..44 { assert!((f.meant(t * 2, 11.3) - (7.0 + f64::from(t) * 0.1)).abs() < 0.005) }
        // Another server, or one that began again.
        assert!((f.meant(3, 40.0) - 40.0).abs() < 0.005 || (f.meant(5, 40.1) - 40.1).abs() < 0.005);
    }

    #[test]
    fn the_same_rules_need_no_corrections() {
        let (f, there, jump) = play(1.0, 10);
        assert_eq!(f.fixes, 0);
        assert!((f.at[0] - there[0]).hypot(f.at[1] - there[1]) < 0.01);
        assert!(jump < 4.6 / 120.0 * 1.3, "a jump of {jump}");
        assert!(f.lag > 0.1 && f.lag < 0.35, "{}", f.lag);
    }

    #[test]
    fn a_slower_server_is_followed_without_jumps() {
        let (f, there, jump) = play(0.8, 10);
        assert!(f.fixes > 5);
        assert!((f.at[0] - there[0]).hypot(f.at[1] - there[1]) < 0.01);
        assert!(jump < 0.12, "a jump of {jump}");
    }

    #[test]
    fn slow_pictures_do_not_make_slow_feet() {
        let map = field("[]");
        let mut f = Feet::new([10.0, 10.0]);
        for i in 0..=10 { let now = 5.0 + f64::from(i) * 0.25; while f.due(now) { f.step(&map, [1.0, 0.0], now); } }
        assert!((f.at[0] - 10.0 - 2.5 * 4.6).abs() < 0.3, "{:?}", f.at);
    }

    #[test]
    fn a_first_step_shows_in_its_own_picture() {
        let map = field("[]");
        for stood in 100..112 {
            let mut f = Feet::new([10.0, 10.0]);
            let at = |i: i32| 3.0 + f64::from(i) / 120.0;
            for i in 0..stood { while f.due(at(i)) { assert!(f.step(&map, [0.0; 2], at(i)).is_none()) } }
            let now = at(stood);
            assert!(f.due(now) && f.step(&map, [1.0, 0.0], now).is_some() && !f.due(now));
            assert!((f.shown(now)[0] - 10.0 - 4.6 / 120.0).abs() < 0.001, "{:?}", f.shown(now));
        }
    }

    #[test]
    fn stops_and_starts_win_no_steps() {
        let map = field("[]");
        for turn in 1..9 {
            let (mut f, mut sent) = (Feet::new([10.0, 10.0]), 0);
            for i in 0..1200 { let now = 3.0 + f64::from(i) / 120.0; while f.due(now) { let x = if i / turn % 2 == 0 { 1.0 } else { 0.0 }; sent += u32::from(f.step(&map, [x, 0.0], now).is_some()) } }
            assert!(sent <= 201, "{sent} steps in ten seconds, turning each {turn}");
        }
    }

    #[test]
    fn a_dash_is_not_taken_back() {
        let map = field("[]");
        let mut f = Feet::new([10.0, 10.0]);
        f.dash([1.0, 0.0], 14.0, 3.5, 1.0);
        let mut now = 1.0;
        while now < 1.4 { while f.due(now) { f.step(&map, [0.0; 2], now); } f.hear(&map, [10.0, 10.0], 0, true, now); now += 0.01 }
        assert!((f.at[0] - 13.5).abs() < 0.01, "{:?}", f.at);
        f.hear(&map, [13.4, 10.0], 0, false, 2.0);
        assert!((f.at[0] - 13.4).abs() < 0.01);
    }
}

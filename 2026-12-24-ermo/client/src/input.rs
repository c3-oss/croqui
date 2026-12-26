//! What hands did since the last picture, whichever window it came from.

use ui::egui::{Event, Key, Modifiers, MouseWheelSource, MouseWheelUnit, PointerButton, Pos2, RawInput, Rect, TouchDeviceId, TouchId, TouchPhase, Vec2, ViewportInfo, pos2, vec2};

/// Places are in pixels of the window until [`Hands::take`].
#[derive(Default)]
pub struct Hands { events: Vec<Event>, pub mods: Modifiers, pub at: Pos2, finger: Option<u64>, away: bool, told: Modifiers }

impl Hands {
    pub fn push(&mut self, e: Event) { self.events.push(e) }
    pub fn to(&mut self, x: f32, y: f32) { self.at = pos2(x, y); self.events.push(Event::PointerMoved(self.at)) }
    pub fn button(&mut self, button: PointerButton, pressed: bool) { self.events.push(Event::PointerButton { pos: self.at, button, pressed, modifiers: self.mods }) }
    pub fn gone(&mut self) { self.events.push(Event::PointerGone) }
    pub fn wheel(&mut self, unit: MouseWheelUnit, delta: Vec2) { self.events.push(Event::MouseWheel { unit, delta, phase: TouchPhase::Move, source: MouseWheelSource::Unknown, modifiers: self.mods }) }
    pub fn text(&mut self, text: &str) { let t: String = text.chars().filter(|c| !c.is_control() && !('\u{f700}'..='\u{f8ff}').contains(c)).collect(); if !t.is_empty() { self.events.push(Event::Text(t)) } }
    pub fn key(&mut self, key: Key, physical: Option<Key>, pressed: bool, repeat: bool) { self.events.push(Event::Key { key, physical_key: physical, pressed, repeat, modifiers: self.mods }) }
    /// The first finger is the pointer. What the others do is for [`Fingers`].
    pub fn touch(&mut self, id: u64, phase: TouchPhase, x: f32, y: f32) {
        self.events.push(Event::Touch { device_id: TouchDeviceId(0), id: TouchId(id), phase, pos: pos2(x, y), force: None });
        match phase {
            TouchPhase::Start if self.finger.is_none() => { self.finger = Some(id); self.to(x, y); self.button(PointerButton::Primary, true) }
            TouchPhase::Move if self.finger == Some(id) => self.to(x, y),
            TouchPhase::End | TouchPhase::Cancel if self.finger == Some(id) => { self.finger = None; self.button(PointerButton::Primary, false); self.gone() }
            _ => {}
        }
    }
    pub fn focus(&mut self, on: bool) { self.away = !on; self.mods = Modifiers::NONE; self.events.push(Event::WindowFocused(on)) }

    /// `native` is what the screen has of pixels for each point, and `zoom` what the interface makes of it.
    pub fn take(&mut self, w: u32, h: u32, native: f32, zoom: f32) -> RawInput {
        let ppp = native * zoom;
        let mut events = std::mem::take(&mut self.events);
        if self.told != self.mods { self.told = self.mods; events.insert(0, Event::ModifiersChanged(self.mods)) }
        for e in &mut events {
            match e {
                Event::PointerMoved(p) => *p = (p.to_vec2() / ppp).to_pos2(),
                Event::PointerButton { pos, .. } | Event::Touch { pos, .. } => *pos = (pos.to_vec2() / ppp).to_pos2(),
                Event::MouseWheel { unit: MouseWheelUnit::Point, delta, .. } => *delta /= native,
                _ => {}
            }
        }
        let mut raw = RawInput { screen_rect: Some(Rect::from_min_size(Pos2::ZERO, vec2(w as f32, h as f32) / ppp)), max_texture_side: Some(4096), events, focused: !self.away, ..RawInput::default() };
        raw.viewports.insert(raw.viewport_id, ViewportInfo { native_pixels_per_point: Some(native), focused: Some(!self.away), ..ViewportInfo::default() });
        raw
    }
}

/// How far a finger may slip, in points, and still have tapped.
const SLIP: f32 = 14.0;

/// All fingers on the glass, in the order in which they came: where each went down and where it is.
#[derive(Default)]
pub struct Fingers { down: Vec<(TouchId, Pos2, Pos2, bool)> }

impl Fingers {
    /// Where fingers beside the first one tapped, and how far the first two moved apart, as a factor.
    /// On a `button` a tap counts as soon as the finger is down, and elsewhere when it lifts, because it may be a pinch.
    pub fn read(&mut self, events: &[Event], button: impl Fn(Pos2) -> bool) -> (Vec<Pos2>, f32) {
        let (mut taps, mut apart) = (vec![], 1.0);
        for e in events {
            let Event::Touch { id, phase, pos, .. } = e else { continue };
            let at = self.down.iter().position(|f| f.0 == *id);
            let span = |f: &[(TouchId, Pos2, Pos2, bool)]| f[0].2.distance(f[1].2).max(20.0);
            match (phase, at) {
                (TouchPhase::Start, None) if !self.down.is_empty() && button(*pos) => taps.push(*pos),
                (TouchPhase::Start, None) => self.down.push((*id, *pos, *pos, self.down.is_empty())),
                (TouchPhase::Move, Some(n)) => {
                    let before = (self.down.len() > 1).then(|| span(&self.down));
                    self.down[n].2 = *pos;
                    // A finger that leads and one that taps are no pinch.
                    if let Some(b) = before && n < 2 && self.down[..2].iter().all(|f| f.1.distance(f.2) > SLIP) { apart *= span(&self.down) / b }
                }
                (TouchPhase::End, Some(n)) => { let f = self.down.remove(n); if !f.3 && f.1.distance(*pos) <= SLIP { taps.push(*pos) } }
                (TouchPhase::Cancel, Some(n)) => { self.down.remove(n); }
                _ => {}
            }
        }
        (taps, apart)
    }
}

/// The key of a place on the keyboard, by the name that browsers and winit give it.
pub fn named(code: &str) -> Option<Key> { Key::from_name(code.strip_prefix("Key").or_else(|| code.strip_prefix("Digit")).or_else(|| code.strip_prefix("Numpad").filter(|n| n.len() == 1)).unwrap_or(code)) }

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_second_finger_taps_or_pinches() {
        let (mut h, mut f) = (Hands::default(), Fingers::default());
        h.touch(1, TouchPhase::Start, 100.0, 100.0);
        h.touch(2, TouchPhase::Start, 300.0, 100.0);
        h.touch(2, TouchPhase::End, 304.0, 100.0);
        let raw = h.take(800, 600, 1.0, 1.0);
        assert_eq!(f.read(&raw.events, |_| false), (vec![pos2(304.0, 100.0)], 1.0));
        assert_eq!(raw.events.iter().filter(|e| matches!(e, Event::PointerButton { .. })).count(), 1);
        h.touch(3, TouchPhase::Start, 300.0, 100.0);
        for i in 1..=10 { let i = i as f32 * 10.0; h.touch(1, TouchPhase::Move, 100.0 - i, 100.0); h.touch(3, TouchPhase::Move, 300.0 + i, 100.0) }
        h.touch(3, TouchPhase::End, 400.0, 100.0);
        h.touch(1, TouchPhase::End, 0.0, 100.0);
        let (taps, apart) = f.read(&h.take(800, 600, 1.0, 1.0).events, |_| false);
        assert!(taps.is_empty() && (1.6..1.8).contains(&apart), "{apart}");
        // On the bar it does not wait for the finger to lift, and lifting is no second tap.
        let bar = |p: Pos2| p.y > 500.0;
        h.touch(1, TouchPhase::Start, 100.0, 100.0);
        h.touch(4, TouchPhase::Start, 400.0, 560.0);
        assert_eq!(f.read(&h.take(800, 600, 1.0, 1.0).events, bar).0, [pos2(400.0, 560.0)]);
        h.touch(4, TouchPhase::End, 400.0, 560.0);
        h.touch(1, TouchPhase::End, 100.0, 100.0);
        assert_eq!(f.read(&h.take(800, 600, 1.0, 1.0).events, bar), (vec![], 1.0));
    }

    #[test]
    fn keys_have_names_and_places_become_points() {
        assert_eq!((named("KeyW"), named("Digit3"), named("Space"), named("ArrowUp"), named("Numpad7")), (Some(Key::W), Some(Key::Num3), Some(Key::Space), Some(Key::ArrowUp), Some(Key::Num7)));
        let mut h = Hands::default();
        h.to(1280.0, 720.0);
        let raw = h.take(2560, 1440, 1.0, 2.0);
        assert!(matches!(raw.events[0], Event::PointerMoved(p) if p == pos2(640.0, 360.0)), "{:?}", raw.events);
    }
}

//! The window, on a desk or in a page, and the keys, the pointer and the clock that come with it.

use crate::app::App;
use crate::input::{Hands, named};
use crate::{say, shelf};
use paint::{Painter, wgpu};
use std::cell::RefCell;
use std::collections::HashMap;
use std::rc::Rc;
use std::sync::Arc;
use ui::Cursor;
use ui::egui::{Event, ImeEvent, Modifiers, MouseWheelUnit, PointerButton, TouchPhase, vec2};
use winit::application::ApplicationHandler;
use winit::event::{ElementState, Ime, KeyEvent, MouseButton, MouseScrollDelta, WindowEvent};
use winit::event_loop::{ActiveEventLoop, ControlFlow};
use winit::keyboard::{Key as Logical, PhysicalKey};
use winit::window::{CursorIcon, CustomCursor, Fullscreen, Window, WindowId};

#[cfg(not(target_arch = "wasm32"))]
pub fn clock() -> f64 { static START: std::sync::OnceLock<std::time::Instant> = std::sync::OnceLock::new(); START.get_or_init(std::time::Instant::now).elapsed().as_secs_f64() }
#[cfg(target_arch = "wasm32")]
pub fn clock() -> f64 { web_sys::window().and_then(|w| w.performance()).map_or(0.0, |p| p.now() / 1000.0) }

pub struct Shell { app: App, window: Option<Arc<Window>>, painter: Rc<RefCell<Option<Result<Painter, String>>>>, hands: Hands, size: (u32, u32), shapes: Option<HashMap<&'static str, CustomCursor>>, cursor: Cursor, covered: bool, typing: bool, full: bool, #[cfg_attr(not(target_os = "macos"), allow(dead_code))] beat: f64, #[cfg_attr(not(target_os = "macos"), allow(dead_code))] turn: f64 }

/// The pictures of the pointer, cut from the skin.
fn shapes(app: &App, events: &ActiveEventLoop, native: f32) -> Option<HashMap<&'static str, CustomCursor>> {
    let (note, picture) = (app.skin.get("ui/skin.json")?, app.skin.get("ui/skin.webp")?);
    let note: serde_json::Value = serde_json::from_slice(note).ok()?;
    let mut d = image_webp::WebPDecoder::new(std::io::Cursor::new(picture)).ok()?;
    let (w, _) = d.dimensions();
    if !d.has_alpha() { return None }
    let mut px = vec![0; d.output_buffer_size()?];
    d.read_image(&mut px).ok()?;
    // Windows and X11 count the pixels of a pointer in those of the screen; the others in points.
    let one = if cfg!(any(target_os = "macos", target_arch = "wasm32")) { 1.0 } else { native };
    let mut all = HashMap::new();
    for name in ["point", "attack", "talk", "take", "work", "gate", "wait"] {
        let i = note["names"][format!("cursor_{name}")].as_u64()? as usize;
        let f: [usize; 6] = std::array::from_fn(|k| note["frames"][i][k].as_u64().unwrap_or(0) as usize);
        let side = (36.0 * one).round() as usize;
        let step = f[2] as f32 / side as f32;
        let mut out = Vec::with_capacity(side * side * 4);
        for y in 0..side { for x in 0..side {
            let (mut sum, mut n) = ([0u32; 4], 0);
            for v in (y as f32 * step) as usize..(((y + 1) as f32 * step).ceil() as usize).min(f[3]) { for u in (x as f32 * step) as usize..(((x + 1) as f32 * step).ceil() as usize).min(f[2]) {
                let p = &px[((f[1] + v) * w as usize + f[0] + u) * 4..][..4];
                for k in 0..3 { sum[k] += u32::from(p[k]) * u32::from(p[3]) }
                (sum[3], n) = (sum[3] + u32::from(p[3]), n + 1);
            } }
            let a = sum[3].max(1);
            out.extend([(sum[0] / a) as u8, (sum[1] / a) as u8, (sum[2] / a) as u8, (sum[3] / n.max(1)) as u8]);
        } }
        let hot = |v: usize| ((v as f32 / step) as u16).min(side as u16 - 1);
        all.insert(name, events.create_custom_cursor(CustomCursor::from_rgba(out, side as u16, side as u16, hot(f[4]), hot(f[5])).ok()?));
    }
    Some(all)
}

impl Shell {
    pub fn new(host: &str) -> Shell { Shell::of(App::new(host, true)) }
    pub fn of(app: App) -> Shell { Shell { app, window: None, painter: Rc::default(), hands: Hands::default(), size: (0, 0), shapes: None, cursor: Cursor::Arrow, covered: false, typing: false, full: false, beat: BEAT, turn: 0.0 } }

    fn key(&mut self, e: &KeyEvent) {
        let pressed = e.state == ElementState::Pressed;
        let place = match e.physical_key { PhysicalKey::Code(c) => named(&format!("{c:?}")), PhysicalKey::Unidentified(_) => None };
        let letter = match &e.logical_key { Logical::Character(c) => named(&c.to_uppercase()), Logical::Named(n) => named(&format!("{n:?}")), _ => None };
        let command = self.hands.mods.command || self.hands.mods.ctrl;
        if pressed && command && !cfg!(target_arch = "wasm32") {
            use ui::egui::Key;
            match letter { Some(Key::C) => return self.hands.push(Event::Copy), Some(Key::X) => return self.hands.push(Event::Cut), Some(Key::V) => { let t = shelf::pasted(); if !t.is_empty() { self.hands.push(Event::Paste(t)) } return } _ => {} }
        }
        // Keys mean their place on the keyboard, except in shortcuts.
        if let Some(k) = if command { letter.or(place) } else { place.or(letter) } { self.hands.key(k, place, pressed, e.repeat) }
        if pressed && !command && let Some(t) = &e.text { self.hands.text(t) }
    }

    fn picture(&mut self, events: &ActiveEventLoop) {
        let Some(window) = self.window.clone() else { return };
        let painter = self.painter.clone();
        let mut painter = painter.borrow_mut();
        let Some(Ok(painter)) = &mut *painter else { return };
        if self.size.0 == 0 || self.size.1 == 0 { return }
        if painter.size() != self.size { painter.resize(self.size.0, self.size.1) }
        painter.quality.scale = self.app.view.settings.picture;
        // WebGL never gets the finest light.
        painter.quality.detail = match self.app.view.settings.detail { ui::Detail::Low => paint::Detail::Low, ui::Detail::High if !painter.about.starts_with("Gl") => paint::Detail::High, _ => paint::Detail::Normal };
        let native = window.scale_factor() as f32;
        // The window has buttons and keys of its own for this.
        let full = window.fullscreen().is_some();
        if full != self.full { self.full = full; self.app.full(full) }
        #[cfg(target_arch = "wasm32")]
        { crate::page::hear(&mut self.hands); if let Some((name, text)) = crate::page::brought() { self.app.bring(name, text) } }
        let raw = self.hands.take(self.size.0, self.size.1, native, self.app.ctx.zoom_factor());
        let told = self.app.picture(painter, raw, clock());
        if self.shapes.is_none() && self.app.skin.len() == 2 { self.shapes = Some(shapes(&self.app, events, native).unwrap_or_default()); self.point(&window) }
        if let Some(c) = told.cursor { self.cursor = c; self.point(&window) }
        if let Some(on) = told.fullscreen { window.set_fullscreen(on.then_some(Fullscreen::Borderless(None))) }
        if let Some(text) = told.copy { shelf::copy(&text) }
        #[cfg(target_arch = "wasm32")]
        {
            if let Some(text) = told.save { crate::page::give(&text) }
            if told.bring { crate::page::pick() }
        }
        for url in told.open { open(&url) }
        let typing = told.typing.is_some();
        if typing != self.typing { self.typing = typing; window.set_ime_allowed(typing) }
        #[cfg(target_arch = "wasm32")]
        crate::page::tell(&mut self.app, painter, typing, native, clock());
        if told.quit { events.exit() }
    }

    /// Asks for the next picture when the screen and the GPU can take it, and leaves the loop free until then.
    /// Other programs may see a click first and question the window many times before they pass it on.
    /// The loop answers once a round, so a round must not be as long as a picture.
    #[cfg(target_os = "macos")]
    fn next_picture(&self, events: &ActiveEventLoop) {
        let (Some(w), Some(Ok(p))) = (&self.window, &mut *self.painter.borrow_mut()) else { return };
        let left = self.turn - clock();
        if left <= 0.0 && p.free() { events.set_control_flow(ControlFlow::Wait); w.request_redraw() }
        else { events.set_control_flow(ControlFlow::wait_duration(std::time::Duration::from_secs_f64(left.max(0.001)))) }
    }

    fn point(&self, window: &Window) {
        let name = match self.cursor { Cursor::Text => return window.set_cursor(CursorIcon::Text), Cursor::Grab => return window.set_cursor(CursorIcon::Grabbing), Cursor::Hand => return window.set_cursor(CursorIcon::Pointer), Cursor::Arrow => "point", Cursor::Attack => "attack", Cursor::Talk => "talk", Cursor::Take => "take", Cursor::Work | Cursor::Raise => "work", Cursor::Enter => "gate", Cursor::Refuse => "wait" };
        match self.shapes.as_ref().and_then(|s| s.get(name)) { Some(c) => window.set_cursor(c.clone()), None => window.set_cursor(match self.cursor { Cursor::Attack => CursorIcon::Crosshair, Cursor::Refuse => CursorIcon::NotAllowed, Cursor::Arrow => CursorIcon::Default, _ => CursorIcon::Pointer }) }
    }
}

/// Seconds between two pictures of a screen that does not tell.
const BEAT: f64 = 1.0 / 60.0;
fn beat(window: &Window) -> f64 { window.current_monitor().and_then(|m| m.refresh_rate_millihertz()).map_or(BEAT, |r| 1000.0 / f64::from(r.max(24_000))) }

impl ApplicationHandler for Shell {
    fn resumed(&mut self, events: &ActiveEventLoop) {
        if self.window.is_some() { return }
        events.set_control_flow(ControlFlow::Wait);
        let how = Window::default_attributes().with_title("ermo");
        #[cfg(not(target_arch = "wasm32"))]
        let how = how.with_inner_size(winit::dpi::LogicalSize::new(1440, 860)).with_min_inner_size(winit::dpi::LogicalSize::new(640, 400)).with_fullscreen(self.app.view.settings.fullscreen.then_some(Fullscreen::Borderless(None)));
        // The click that brings the window to the front does not strike.
        #[cfg(target_os = "macos")]
        let how = winit::platform::macos::WindowAttributesExtMacOS::with_accepts_first_mouse(how, false);
        // A size here would become a fixed style on the canvas, which has to follow the page.
        #[cfg(target_arch = "wasm32")]
        let how = winit::platform::web::WindowAttributesExtWebSys::with_canvas(how, crate::page::canvas());
        let window = match events.create_window(how) { Ok(w) => Arc::new(w), Err(e) => { say(&format!("There is no window: {e}")); return events.exit() } };
        let size = window.inner_size();
        self.beat = beat(&window);
        (self.window, self.size) = (Some(window.clone()), (size.width, size.height));
        let (painter, about) = (self.painter.clone(), window.clone());
        let open = async move {
            let instance = wgpu::util::new_instance_with_webgpu_detection(wgpu::InstanceDescriptor::new_with_display_handle(Box::new(Display(about.clone())))).await;
            let made = match instance.create_surface(window.clone()) { Ok(s) => Painter::new(&instance, Some(s), size.width.max(1), size.height.max(1)).await, Err(e) => Err(e.to_string()) };
            match &made { Ok(p) => say(&p.about), Err(e) => say(e) }
            #[cfg(target_arch = "wasm32")]
            if let Err(e) = &made { crate::page::veil(None, &format!("This browser cannot draw the game: {e}")) }
            *painter.borrow_mut() = Some(made);
            about.request_redraw();
        };
        #[cfg(not(target_arch = "wasm32"))]
        { pollster::block_on(open); self.app.sound.wake(); }
        #[cfg(target_arch = "wasm32")]
        wasm_bindgen_futures::spawn_local(open);
    }

    fn about_to_wait(&mut self, events: &ActiveEventLoop) {
        // A covered window draws nothing and still answers the server.
        if self.covered { self.app.idle(clock()); events.set_control_flow(ControlFlow::wait_duration(std::time::Duration::from_millis(50))) }
        #[cfg(target_os = "macos")]
        if !self.covered { self.next_picture(events) }
    }

    fn window_event(&mut self, events: &ActiveEventLoop, _: WindowId, event: WindowEvent) {
        match event {
            WindowEvent::CloseRequested => events.exit(),
            WindowEvent::Resized(s) => { self.size = (s.width, s.height); self.beat = self.window.as_deref().map_or(BEAT, beat) }
            WindowEvent::Moved(_) => self.beat = self.window.as_deref().map_or(BEAT, beat),
            WindowEvent::Occluded(on) => { self.covered = on && !cfg!(target_arch = "wasm32"); if !self.covered { events.set_control_flow(ControlFlow::Wait); if let Some(w) = &self.window { w.request_redraw() } } }
            WindowEvent::ModifiersChanged(m) => { let s = m.state(); self.hands.mods = Modifiers { alt: s.alt_key(), ctrl: s.control_key(), shift: s.shift_key(), mac_cmd: cfg!(target_os = "macos") && s.super_key(), command: if cfg!(target_os = "macos") { s.super_key() } else { s.control_key() || cfg!(target_arch = "wasm32") && s.super_key() } } }
            WindowEvent::Focused(on) => self.hands.focus(on),
            WindowEvent::KeyboardInput { event, is_synthetic, .. } => if !(is_synthetic && event.state == ElementState::Pressed) { self.app.sound.wake(); self.key(&event) },
            WindowEvent::Ime(Ime::Commit(text)) => self.hands.push(Event::Ime(ImeEvent::Commit(text))),
            WindowEvent::Ime(Ime::Preedit(text, _)) => self.hands.push(Event::Ime(ImeEvent::Preedit { text, active_range_chars: None })),
            WindowEvent::CursorMoved { position, .. } => self.hands.to(position.x as f32, position.y as f32),
            WindowEvent::CursorLeft { .. } => self.hands.gone(),
            WindowEvent::MouseInput { state, button, .. } => {
                let button = match button { MouseButton::Left => PointerButton::Primary, MouseButton::Right => PointerButton::Secondary, MouseButton::Middle => PointerButton::Middle, MouseButton::Back => PointerButton::Extra1, MouseButton::Forward => PointerButton::Extra2, MouseButton::Other(_) => return };
                self.app.sound.wake();
                self.hands.button(button, state == ElementState::Pressed);
            }
            WindowEvent::MouseWheel { delta, .. } => match delta { MouseScrollDelta::LineDelta(x, y) => self.hands.wheel(MouseWheelUnit::Line, vec2(x, y)), MouseScrollDelta::PixelDelta(p) => self.hands.wheel(MouseWheelUnit::Point, vec2(p.x as f32, p.y as f32)) },
            WindowEvent::Touch(t) => {
                self.app.sound.wake();
                let phase = match t.phase { winit::event::TouchPhase::Started => TouchPhase::Start, winit::event::TouchPhase::Moved => TouchPhase::Move, winit::event::TouchPhase::Ended => TouchPhase::End, winit::event::TouchPhase::Cancelled => TouchPhase::Cancel };
                self.hands.touch(t.id, phase, t.location.x as f32, t.location.y as f32);
            }
            WindowEvent::RedrawRequested => {
                if let Some(Err(_)) = &*self.painter.borrow() { return events.exit() }
                self.picture(events);
                // The wait for the screen comes after a picture and before the clicks for the next one.
                #[cfg(not(any(target_arch = "wasm32", target_os = "macos")))]
                if let Some(Ok(p)) = &mut *self.painter.borrow_mut() && !self.covered { p.wait_for_screen() }
                self.turn = (self.turn + self.beat).max(clock());
                if let Some(w) = &self.window && !self.covered && !cfg!(target_os = "macos") { w.request_redraw() }
            }
            _ => {}
        }
    }
}

#[cfg(target_arch = "wasm32")]
fn open(url: &str) { if let Some(w) = web_sys::window() { let _ = w.open_with_url_and_target_and_features(url, "_blank", "noopener"); } }
#[cfg(not(target_arch = "wasm32"))]
fn open(url: &str) {
    if !(url.starts_with("https://") || url.starts_with("http://")) { return }
    let how = if cfg!(windows) { "explorer" } else if cfg!(target_os = "macos") { "open" } else { "xdg-open" };
    let _ = std::process::Command::new(how).arg(url).spawn();
}

/// The window owns the handle of the display it is on.
#[derive(Debug)]
struct Display(Arc<Window>);
impl wgpu::rwh::HasDisplayHandle for Display { fn display_handle(&self) -> Result<wgpu::rwh::DisplayHandle<'_>, wgpu::rwh::HandleError> { self.0.display_handle() } }

//! The page around the client: its canvas, its veil, and a real text field, so that passwords, accents and pasting work as anywhere else.

use crate::app::App;
use crate::input::{Hands, named};
use paint::Painter;
use rules::wire::Intro;
use std::cell::{Cell, RefCell};
use ui::egui::{Event, ImeEvent, Modifiers};
use wasm_bindgen::prelude::*;
use wasm_bindgen_futures::{JsFuture, spawn_local};
use web_sys::{Blob, BlobPropertyBag, ClipboardEvent, CompositionEvent, Element, FocusOptions, HtmlAnchorElement, HtmlCanvasElement, HtmlInputElement, InputEvent, KeyboardEvent, Url, window};
use winit::platform::web::EventLoopExtWebSys;

enum Said { Event(Event), Key(String, String, bool, bool, Modifiers) }

thread_local! {
    static SAID: RefCell<Vec<Said>> = const { RefCell::new(vec![]) };
    static LIFTED: Cell<bool> = const { Cell::new(false) };
    static TOLD: Cell<f64> = const { Cell::new(0.0) };
    /// The field that asks for a file, and the name and the text of the one that was chosen.
    static PICKER: RefCell<Option<HtmlInputElement>> = const { RefCell::new(None) };
    static BROUGHT: RefCell<Option<(String, String)>> = const { RefCell::new(None) };
    /// The address of the last file that was given out.
    static GIVEN: RefCell<Option<String>> = const { RefCell::new(None) };
}

/// Bytes of a file beyond which it is not looked at.
const LARGE: f64 = 2e7;

#[wasm_bindgen]
extern "C" { #[wasm_bindgen(js_name = veil)] fn page_veil(share: JsValue, words: &str); }

fn find(id: &str) -> Option<Element> { window()?.document()?.get_element_by_id(id) }
pub fn canvas() -> Option<HtmlCanvasElement> { find("ermo")?.dyn_into().ok() }
fn field() -> Option<HtmlInputElement> { find("field")?.dyn_into().ok() }
fn say(e: Event) { SAID.with_borrow_mut(|s| s.push(Said::Event(e))) }

/// Shows how far loading is, or without a share why it cannot go on. Without words as well, the page is older than what is online.
pub fn veil(share: Option<f32>, words: &str) { page_veil(share.map_or(JsValue::NULL, |s| JsValue::from_f64(f64::from(s))), words) }

pub fn listen<E: wasm_bindgen::convert::FromWasmAbi + 'static>(to: &web_sys::EventTarget, what: &str, f: impl FnMut(E) + 'static) {
    let hear = Closure::<dyn FnMut(E)>::new(f);
    let _ = to.add_event_listener_with_callback(what, hear.as_ref().unchecked_ref());
    hear.forget();
}

fn mods(e: &KeyboardEvent) -> Modifiers { Modifiers { alt: e.alt_key(), ctrl: e.ctrl_key(), shift: e.shift_key(), mac_cmd: false, command: e.ctrl_key() || e.meta_key() } }

/// What the page says about the program in its head.
fn meta(name: &str) -> Option<String> { window()?.document()?.query_selector(&format!("meta[name={name}]")).ok()??.get_attribute("content") }

/// When this page was made, in Unix seconds, or 0 if it does not tell.
pub fn release() -> u64 { meta("ermo-release").and_then(|m| m.trim().parse().ok()).unwrap_or(0) }

#[wasm_bindgen(start)]
pub fn start() {
    console_error_panic_hook::set_once();
    // A worker that only decodes pictures loads the same program and has no page.
    if window().is_none() { return }
    std::panic::set_hook(Box::new(|why| { console_error_panic_hook::hook(why); veil(None, "Something broke. Load this page again.") }));
    if let Some(field) = field() {
        for (what, down) in [("keydown", true), ("keyup", false)] {
            listen(&field, what, move |e: KeyboardEvent| {
                if e.is_composing() { return }
                let m = mods(&e);
                // The field keeps nothing, so whatever moves in the text is told to the game.
                if m.command && matches!(e.key().as_str(), "c" | "v" | "x" | "r") { return }
                if e.key().chars().count() > 1 && e.key() != "Dead" && e.key() != "Unidentified" || m.command { e.prevent_default() }
                SAID.with_borrow_mut(|s| s.push(Said::Key(e.key(), e.code(), down, e.repeat(), m)));
            });
        }
        let own = field.clone();
        listen(&field, "input", move |e: InputEvent| {
            if e.is_composing() { return }
            let text = own.value();
            own.set_value("");
            if !text.is_empty() { say(Event::Text(text)) }
        });
        listen(&field, "compositionupdate", |e: CompositionEvent| say(Event::Ime(ImeEvent::Preedit { text: e.data().unwrap_or_default(), active_range_chars: None })));
        let own = field.clone();
        listen(&field, "compositionend", move |e: CompositionEvent| { own.set_value(""); say(Event::Ime(ImeEvent::Commit(e.data().unwrap_or_default()))) });
    }
    if let Some(doc) = window().and_then(|w| w.document()) {
        listen(&doc, "paste", |e: ClipboardEvent| if let Some(t) = e.clipboard_data().and_then(|d| d.get_data("text").ok()) { e.prevent_default(); if !t.is_empty() { say(Event::Paste(t)) } });
        listen(&doc, "copy", |e: ClipboardEvent| { e.prevent_default(); say(Event::Copy) });
        listen(&doc, "cut", |e: ClipboardEvent| { e.prevent_default(); say(Event::Cut) });
    }
    veil(Some(0.0), "Lighting the lamps");
    let home = meta("ermo-home").unwrap_or_default();
    let app = if home == "here" { App::alone("", true) } else { let mut a = App::new("", true); a.view.can_alone = home == "server"; a };
    match winit::event_loop::EventLoop::new() { Ok(l) => l.spawn_app(crate::window::Shell::of(app)), Err(e) => veil(None, &e.to_string()) }
}

/// Hands the player a file.
pub fn give(text: &str) {
    let Some(d) = window().and_then(|w| w.document()) else { return };
    let (how, parts) = (BlobPropertyBag::new(), js_sys::Array::of1(&text.into()));
    how.set_type("application/json");
    let Ok(url) = Blob::new_with_str_sequence_and_options(&parts, &how).and_then(|b| Url::create_object_url_with_blob(&b)) else { return };
    if let Some(a) = d.create_element("a").ok().and_then(|a| a.dyn_into::<HtmlAnchorElement>().ok()) {
        let day = js_sys::Date::new_0();
        a.set_href(&url);
        a.set_download(&format!("ermo-{}-{:02}-{:02}.json", day.get_full_year(), day.get_month() + 1, day.get_date()));
        a.click();
    }
    if let Some(old) = GIVEN.replace(Some(url)) { let _ = Url::revoke_object_url(&old); }
}

/// Asks the player for a file.
pub fn pick() {
    let Some(i) = window().and_then(|w| w.document()).and_then(|d| d.create_element("input").ok()).and_then(|i| i.dyn_into::<HtmlInputElement>().ok()) else { return };
    i.set_type("file");
    i.set_accept(".json,application/json");
    let own = i.clone();
    listen(&i, "change", move |_: web_sys::Event| {
        let Some(f) = own.files().and_then(|f| f.get(0)) else { return };
        spawn_local(async move {
            let text = if f.size() > LARGE { None } else { JsFuture::from(f.text()).await.ok().and_then(|t| t.as_string()) };
            BROUGHT.set(Some((f.name(), text.unwrap_or_default())));
        });
    });
    i.click();
    PICKER.set(Some(i));
}
pub fn brought() -> Option<(String, String)> { BROUGHT.take() }

/// Gives what the field heard to the game.
pub fn hear(hands: &mut Hands) {
    for s in SAID.take() { match s {
        Said::Event(e) => hands.push(e),
        Said::Key(key, code, down, repeat, m) => {
            hands.mods = m;
            let (letter, place) = (named(&key.to_uppercase()).or_else(|| named(&key)), named(&code));
            if let Some(k) = if m.command { letter.or(place) } else { place.or(letter) } { hands.key(k, place, down, repeat) }
        }
    } }
}

/// Focus alone would make the browser scroll to the field.
fn take_focus(e: &web_sys::HtmlElement) { let how = FocusOptions::new(); how.set_prevent_scroll(true); let _ = e.focus_with_options(&how); }

/// Keeps the page in step with the game after a picture.
pub fn tell(app: &mut App, painter: &Painter, typing: bool, native: f32, now: f64) {
    let on = window().and_then(|w| w.document()).and_then(|d| d.active_element()).is_some_and(|a| a.id() == "field");
    if let (true, Some(f)) = (typing && !on, field()) { f.set_value(""); take_focus(&f) }
    if let (true, Some(c)) = (!typing && on, canvas()) { take_focus(&c) }
    if !LIFTED.get() {
        if app.front(painter, now) { LIFTED.set(true); veil(Some(1.0), "") }
        else { veil(Some(1.0 - 1.0 / (1.0 + now as f32 * 0.4)), "Lighting the lamps") }
    }
    if now - TOLD.get() < 0.25 { return }
    TOLD.set(now);
    let Some(c) = canvas() else { return };
    let set = |k: &str, v: &str| { let _ = c.set_attribute(k, v); };
    if LIFTED.get() { set("data-page", &app.page()) }
    set("data-gpu", painter.about.as_str());
    let v = &app.view;
    set("data-map", v.map.as_ref().map_or("", |m| m.id.get().id.as_str()));
    set("data-at", &format!("{:.2} {:.2}", v.at[0], v.at[1]));
    set("data-life", &format!("{:.0} {:.0}", v.now.life, v.me.as_ref().map_or(0.0, |m| rules::numbers::sheet(m).get(rules::content::Stat::Life))));
    set("data-said", &app.said());
    set("data-step", &app.first.told());
    if let Some(n) = &app.net.near { set("data-kept", &n.kept().map_or("no".into(), |n| n.to_string())) }
    let k = app.ctx.zoom_factor();
    let hot: Vec<serde_json::Value> = app.ui.hot().iter().map(|(n, r)| serde_json::json!([n, (r.min.x * k).round(), (r.min.y * k).round(), (r.width() * k).round(), (r.height() * k).round()])).collect();
    set("data-hot", &serde_json::Value::from(hot).to_string());
    let seen: Vec<serde_json::Value> = v.things.iter().filter(|t| t.id != v.id).map(|t| {
        let (kind, name) = match &t.what { Intro::Player { name, .. } => ("player", name.clone()), Intro::Monster { kind, .. } | Intro::Helper { kind, .. } => ("monster", kind.get().id.clone()), Intro::Npc { npc } => ("npc", npc.get().id.clone()), Intro::Node { node, .. } => ("node", node.get().id.clone()), Intro::Station { station, .. } => ("station", station.get().id.clone()), Intro::Loot { .. } => ("loot", String::new()), Intro::Portal { .. } => ("portal", String::new()) };
        serde_json::json!([t.id, kind, name, ((t.head[0] + t.foot[0]) / 2.0 / native).round(), ((t.head[1] + t.foot[1] * 2.0) / 3.0 / native).round(), (((t.at[0] - v.at[0]).hypot(t.at[1] - v.at[1])) * 10.0).round() / 10.0])
    }).collect();
    set("data-seen", &serde_json::Value::from(seen).to_string());
    if let Some(m) = &v.me { set("data-me", &serde_json::json!({ "level": m.level, "xp": m.xp, "cells": m.cells, "bag": m.bag.iter().flatten().map(|s| (s.item.get().id.clone(), s.count)).collect::<Vec<_>>() }).to_string()) }
}

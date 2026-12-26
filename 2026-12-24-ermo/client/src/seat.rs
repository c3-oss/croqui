//! Which page has the game: one at a time. And what the browser is asked for besides.

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Seat { Asked, Mine, Other }

#[cfg(not(target_arch = "wasm32"))]
mod place {
    use super::Seat;
    pub fn ask(_: bool) {}
    pub fn state() -> Seat { Seat::Mine }
    pub fn leave() {}
    pub fn hold() {}
    pub fn held() -> bool { false }
    pub fn stay() {}
    pub fn chance() -> u64 { std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_nanos() as u64) }
}

#[cfg(target_arch = "wasm32")]
mod place {
    use super::Seat;
    use crate::near;
    use js_sys::{Function, Object, Promise, Reflect};
    use std::cell::{Cell, RefCell};
    use wasm_bindgen::prelude::*;
    use web_sys::{BroadcastChannel, Event, MessageEvent, window};

    /// The lock, and the channel on which one page calls another. A full store has no room for a call.
    const GAME: &str = "ermo.game";
    const CALL: &str = "call";
    const HOLD: &str = "hold";
    /// Milliseconds that another page gets to keep the game before it is taken from it.
    const PATIENCE: i32 = 2000;
    /// Milliseconds until what another page has written can be read here.
    const SETTLE: i32 = 250;

    thread_local! {
        static SEAT: Cell<Seat> = const { Cell::new(Seat::Asked) };
        /// Counts the questions: an answer to an older one no longer counts.
        static TURN: Cell<u32> = const { Cell::new(0) };
        /// Lets the lock go.
        static FREE: RefCell<Option<Function>> = const { RefCell::new(None) };
        static HEARS: Cell<bool> = const { Cell::new(false) };
        static LINE: RefCell<Option<BroadcastChannel>> = const { RefCell::new(None) };
        /// Whether this page has called and has no answer yet.
        static CALLS: Cell<bool> = const { Cell::new(false) };
        static HELD: Cell<bool> = const { Cell::new(false) };
    }

    #[wasm_bindgen]
    extern "C" {
        type Locks;
        #[wasm_bindgen(method, catch)]
        fn request(this: &Locks, name: &str, how: &Object, then: &JsValue) -> Result<Promise, JsValue>;
    }
    /// Browsers have them only in pages that came over a safe line.
    fn locks() -> Option<Locks> { Reflect::get(window()?.navigator().as_ref(), &"locks".into()).ok().filter(JsValue::is_object).map(JsCast::unchecked_into) }

    fn later(ms: i32, f: impl FnOnce() + 'static) { if let Some(w) = window() { let _ = w.set_timeout_with_callback_and_timeout_and_arguments_0(Closure::once_into_js(f).unchecked_ref(), ms); } }
    fn sit(turn: u32, wait: i32) { if wait == 0 { mine() } else { later(wait, move || if TURN.get() == turn { mine() }) } }
    fn mine() { CALLS.set(false); SEAT.set(Seat::Mine) }
    fn say(what: &str) { LINE.with_borrow(|l| if let Some(l) = l { let _ = l.post_message(&what.into()); }) }

    fn request(how: &str, turn: u32, wait: i32) {
        let Some(locks) = locks() else { return };
        let what = Object::new();
        if !how.is_empty() { let _ = Reflect::set(&what, &how.into(), &JsValue::TRUE); }
        let then = Closure::once_into_js(move |lock: JsValue| -> JsValue {
            if TURN.get() != turn { return JsValue::UNDEFINED }
            if lock.is_null() { SEAT.set(Seat::Other); return JsValue::UNDEFINED }
            sit(turn, wait);
            Promise::new(&mut |go, _| FREE.set(Some(go))).into()
        });
        // It is refused when another page takes the lock, and where the browser gives none.
        let lost = Closure::once_into_js(move |_: JsValue| if TURN.get() == turn { if SEAT.get() == Seat::Mine { SEAT.set(Seat::Other) } else { sit(turn, 0) } });
        match locks.request(GAME, &what, &then) { Ok(p) => { let _ = Reflect::get(&p, &"catch".into()).ok().and_then(|c| c.dyn_into::<Function>().ok()).map(|c| c.call1(&p, &lost)); } Err(_) => sit(turn, 0) }
    }

    fn hear() {
        if HEARS.replace(true) { return }
        let (Some(w), Some(d)) = (window(), window().and_then(|w| w.document())) else { return };
        crate::page::listen(&w, "pagehide", |_: Event| near::farewell());
        let doc = d.clone();
        crate::page::listen(&d, "visibilitychange", move |_: Event| if doc.hidden() { near::farewell() });
        let Ok(line) = BroadcastChannel::new(GAME) else { return };
        crate::page::listen(&line, "message", |e: MessageEvent| match e.data().as_string().as_deref() {
            Some(CALL) => near::called(),
            Some(HOLD) if CALLS.get() => { leave(); HELD.set(true) }
            _ => {}
        });
        LINE.set(Some(line));
    }

    /// Asks for the game: only if no other page has it, or by calling it from there.
    pub fn ask(call: bool) {
        hear();
        leave();
        let turn = TURN.get();
        SEAT.set(Seat::Asked);
        let bare = locks().is_none();
        CALLS.set(call || bare);
        if call || bare { say(CALL) }
        // Without locks whoever comes last has it.
        if bare { return sit(turn, SETTLE) }
        request(if call { "" } else { "ifAvailable" }, turn, if call { SETTLE } else { 0 });
        // A page that sleeps does not answer.
        if call { later(PATIENCE, move || if TURN.get() == turn && FREE.with_borrow(Option::is_none) && SEAT.get() == Seat::Asked { request("steal", turn, SETTLE) }) }
    }
    pub fn state() -> Seat { SEAT.get() }
    /// Tells the page that called that the game cannot leave this one.
    pub fn hold() { say(HOLD) }
    /// Whether the other page answered so.
    pub fn held() -> bool { HELD.get() }
    pub fn leave() {
        CALLS.set(false);
        HELD.set(false);
        TURN.set(TURN.get() + 1);
        SEAT.set(Seat::Other);
        if let Some(go) = FREE.take() { let _ = go.call0(&JsValue::NULL); }
    }
    /// Asks the browser not to clear what is kept here.
    pub fn stay() { if let Some(w) = window() { let _ = w.navigator().storage().persist(); } }
    pub fn chance() -> u64 { (js_sys::Math::random() * 9e15) as u64 }
}

pub use place::*;

//! The line to the server, or to the world in this program.

use crate::near::Near;
use crate::slots::{Memory, Shelf};
use rules::wire::{Down, Up, open, pack};
use std::collections::VecDeque;

#[cfg(target_arch = "wasm32")]
mod line {
    use js_sys::{ArrayBuffer, Uint8Array};
    use std::cell::RefCell;
    use std::collections::VecDeque;
    use std::rc::Rc;
    use wasm_bindgen::{JsCast, closure::Closure};
    use web_sys::{BinaryType, MessageEvent, WebSocket, window};

    pub struct Line { socket: Option<WebSocket>, inbox: Rc<RefCell<VecDeque<Vec<u8>>>>, _hear: Closure<dyn FnMut(MessageEvent)> }
    impl Line {
        pub fn open(_: &str) -> Line {
            let inbox = Rc::new(RefCell::new(VecDeque::new()));
            let own = inbox.clone();
            let hear = Closure::<dyn FnMut(MessageEvent)>::new(move |e: MessageEvent| if let Ok(b) = e.data().dyn_into::<ArrayBuffer>() { own.borrow_mut().push_back(Uint8Array::new(&b).to_vec()) });
            let socket = WebSocket::new(&format!("{}/ws", origin().replacen("http", "ws", 1))).ok();
            if let Some(s) = &socket { s.set_binary_type(BinaryType::Arraybuffer); s.set_onmessage(Some(hear.as_ref().unchecked_ref())) }
            Line { socket, inbox, _hear: hear }
        }
        fn state(&self) -> u16 { self.socket.as_ref().map_or(WebSocket::CLOSED, |s| s.ready_state()) }
        pub fn alive(&self) -> bool { self.state() <= WebSocket::OPEN }
        pub fn ready(&self) -> bool { self.state() == WebSocket::OPEN }
        pub fn send(&mut self, bytes: Vec<u8>) { if let Some(s) = &self.socket { let _ = s.send_with_u8_array(&bytes); } }
        pub fn hear(&mut self) -> Option<Vec<u8>> { self.inbox.borrow_mut().pop_front() }
    }
    impl Drop for Line { fn drop(&mut self) { if let Some(s) = &self.socket { s.set_onmessage(None); let _ = s.close(); } } }

    fn origin() -> String { window().and_then(|w| w.location().origin().ok()).unwrap_or_default() }
}

#[cfg(not(target_arch = "wasm32"))]
mod line {
    use std::io::ErrorKind;
    use std::net::TcpStream;
    use std::sync::Arc;
    use std::sync::atomic::{AtomicU8, Ordering::Relaxed};
    use std::sync::mpsc::{Receiver, Sender, TryRecvError, channel};
    use std::time::Duration;
    use tungstenite::{Error, Message};

    pub struct Line { out: Sender<Vec<u8>>, inbox: Receiver<Vec<u8>>, state: Arc<AtomicU8> }

    fn talk(host: &str, out: &Receiver<Vec<u8>>, inbox: &Sender<Vec<u8>>, state: &AtomicU8) -> Option<()> {
        let stream = TcpStream::connect(host).ok()?;
        stream.set_nodelay(true).ok()?;
        let mut line = tungstenite::client(format!("ws://{host}/ws"), stream).ok()?.0;
        line.get_ref().set_read_timeout(Some(Duration::from_millis(2))).ok()?;
        state.store(1, Relaxed);
        loop {
            loop {
                match out.try_recv() { Ok(bytes) => line.send(Message::binary(bytes)).ok()?, Err(TryRecvError::Empty) => break, Err(_) => return None }
            }
            match line.read() {
                Ok(Message::Binary(b)) => inbox.send(b.to_vec()).ok()?,
                Ok(_) => {}
                Err(Error::Io(e)) if matches!(e.kind(), ErrorKind::WouldBlock | ErrorKind::TimedOut) => {}
                Err(_) => return None,
            }
        }
    }

    impl Line {
        pub fn open(host: &str) -> Line {
            let ((out, from), (to, inbox), state) = (channel(), channel(), Arc::new(AtomicU8::new(0)));
            let (own, host) = (state.clone(), host.to_string());
            std::thread::spawn(move || { let _ = talk(&host, &from, &to, &own); own.store(2, Relaxed) });
            Line { out, inbox, state }
        }
        pub fn alive(&self) -> bool { self.state.load(Relaxed) < 2 }
        pub fn ready(&self) -> bool { self.state.load(Relaxed) == 1 }
        pub fn send(&mut self, bytes: Vec<u8>) { let _ = self.out.send(bytes); }
        pub fn hear(&mut self) -> Option<Vec<u8>> { self.inbox.try_recv().ok() }
    }
}

use line::Line;

/// A far server felt from a near one: seconds added to each way, how much they waver, and the share of messages that are lost once.
/// What comes after a lost one waits for it, as on any TCP line.
#[derive(Clone, Copy, Debug, Default)]
pub struct Far { pub lag: f64, pub waver: f64, pub loss: f32 }
impl Far {
    fn due(&self, now: f64, last: f64, n: u32) -> f64 {
        let part = |k: i32| f64::from(rules::chance::chance(n as i32, k, 61));
        let lost = if part(1) < f64::from(self.loss) { self.lag * 2.0 + 0.03 } else { 0.0 };
        last.max(now + self.lag + self.waver * part(2) + lost)
    }
}

pub struct Net {
    host: String,
    /// The world in this program, which then stands in the place of a server.
    pub near: Option<Near>,
    line: Option<Line>,
    again: f64,
    pub far: Far,
    count: u32,
    late_out: VecDeque<(f64, Vec<u8>)>,
    late_in: VecDeque<(f64, Vec<u8>)>,
}

#[cfg(target_arch = "wasm32")]
use crate::page::release;
#[cfg(not(target_arch = "wasm32"))]
fn release() -> u64 { 0 }

impl Net {
    fn new(host: &str, line: Option<Line>, near: Option<Near>) -> Net { Net { host: host.into(), near, line, again: 0.0, far: Far::default(), count: 0, late_out: VecDeque::new(), late_in: VecDeque::new() } }
    pub fn open(host: &str) -> Net { Net::new(host, Some(Line::open(host)), None) }
    /// A game without a server. It is kept on this machine, or forgotten.
    pub fn near(keep: bool) -> Net { Net::new("", None, Some(Near::open(if keep { Box::new(Shelf) } else { Box::new(Memory::default()) }, release()))) }
    pub fn ready(&self) -> bool { self.near.as_ref().map_or_else(|| self.line.as_ref().is_some_and(Line::ready), Near::ready) }

    pub fn send(&mut self, up: &Up, now: f64) {
        if !self.ready() { return }
        if let Some(n) = &mut self.near { return n.tell(up.clone()) }
        let Some(line) = &mut self.line else { return };
        if self.far.lag > 0.0 { self.count += 1; let due = self.far.due(now, self.late_out.back().map_or(0.0, |m| m.0), self.count); self.late_out.push_back((due, pack(up))) } else { line.send(pack(up)) }
    }

    pub fn hear(&mut self, now: f64) -> Option<Down> {
        if let Some(n) = &mut self.near { return n.hear() }
        let line = self.line.as_mut()?;
        while self.late_out.front().is_some_and(|m| m.0 <= now) { let m = self.late_out.pop_front()?; line.send(m.1) }
        while let Some(b) = line.hear() { self.count += 1; let due = self.far.due(now, self.late_in.back().map_or(0.0, |m| m.0), self.count); self.late_in.push_back((due, b)) }
        while self.late_in.front().is_some_and(|m| m.0 <= now) {
            let bytes = self.late_in.pop_front()?.1;
            match open(&bytes) { Some(down) => return Some(down), None => crate::say(&format!("a message of {} bytes that this version cannot read", bytes.len())) }
        }
        None
    }

    /// Opens a new line some seconds after the last one broke. True at the moment it does.
    pub fn mend(&mut self, now: f64) -> bool {
        let Some(line) = &mut self.line else { return false };
        if line.alive() { self.again = now + 1.0; return false }
        if now < self.again { return false }
        (*line, self.again) = (Line::open(&self.host), now + 3.0);
        self.late_out.clear();
        self.late_in.clear();
        true
    }
}

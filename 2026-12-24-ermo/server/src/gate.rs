//! How much one address or one agent may ask for. This machine may open anything.

use axum::http::HeaderMap;
use axum::extract::connect_info::Connected;
use axum::serve::{IncomingStream, Listener};
use std::collections::HashMap;
use std::hash::Hash;
use std::io;
use std::net::{IpAddr, SocketAddr};
use std::pin::Pin;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::{Arc, Mutex, MutexGuard};
use std::task::{Context, Poll};
use std::time::{Duration, Instant};
use tokio::io::{AsyncRead, AsyncWrite, ReadBuf};
use tokio::net::{TcpListener, TcpStream};
use tokio::time::Sleep;

/// People who play from one address, and connections of any kind.
const LINES: u32 = 40;
const SOCKETS: u32 = 256;
/// In an hour, from one address.
const ACCOUNTS: usize = 12;
const WRONG: usize = 60;
const HOUR: Duration = Duration::from_secs(3600);
/// A connection on which nothing moves for so long is closed. Lines and streams of events say something every 20 seconds.
const QUIET: Duration = Duration::from_secs(75);

/// What an agent may ask in a second and at once, and how many answers it may wait for.
const ASKS: Rate = Rate { each: 10.0, most: 60.0 };
const SESSIONS: Rate = Rate { each: 0.1, most: 20.0 };
const OPEN: u32 = 24;

#[derive(Default)]
struct Place { lines: u32, sockets: u32, accounts: Vec<Instant>, wrong: Vec<Instant> }

struct Rate { each: f32, most: f32 }
struct Purse { left: f32, at: Instant }
impl Purse {
    fn new(rate: &Rate) -> Purse { Purse { left: rate.most, at: Instant::now() } }
    fn take(&mut self, rate: &Rate) -> bool {
        self.left = (self.left + self.at.elapsed().as_secs_f32() * rate.each).min(rate.most);
        self.at = Instant::now();
        if self.left < 1.0 { return false }
        self.left -= 1.0;
        true
    }
}
struct Caller { asks: Purse, sessions: Purse, open: u32 }

pub struct Gate { /** Whether a proxy says where people come from. */ proxy: bool, told: AtomicBool, places: Mutex<HashMap<String, Place>>, agents: Mutex<HashMap<i64, Caller>> }

/// Something open that counts until it is dropped.
pub struct Pass { gate: Arc<Gate>, of: Open }
enum Open { Line(String), Socket(String), Ask(i64) }
impl Drop for Pass {
    fn drop(&mut self) {
        match &self.of {
            Open::Line(from) => if let Some(p) = self.gate.places().get_mut(from) { p.lines -= 1 },
            Open::Socket(from) => if let Some(p) = self.gate.places().get_mut(from) { p.sockets -= 1 },
            Open::Ask(account) => if let Some(c) = lock(&self.gate.agents).get_mut(account) { c.open -= 1 },
        }
    }
}

fn lock<K: Eq + Hash, V>(m: &Mutex<HashMap<K, V>>) -> MutexGuard<'_, HashMap<K, V>> { m.lock().unwrap_or_else(|e| e.into_inner()) }
fn lately(times: &mut Vec<Instant>) -> usize { times.retain(|t| t.elapsed() < HOUR); times.len() }

/// Whoever has one address of the new kind has all that share its first half.
fn name(ip: IpAddr) -> String {
    match ip.to_canonical() {
        ip if ip.is_loopback() => String::new(),
        IpAddr::V6(v6) => { let s = v6.segments(); format!("{:x}:{:x}:{:x}:{:x}::", s[0], s[1], s[2], s[3]) }
        v4 => v4.to_string(),
    }
}

impl Gate {
    pub fn new(proxy: bool) -> Gate { Gate { proxy, told: AtomicBool::new(false), places: Mutex::default(), agents: Mutex::default() } }
    fn places(&self) -> MutexGuard<'_, HashMap<String, Place>> { lock(&self.places) }

    /// The last address that the proxy added is the only one it saw itself.
    pub fn from(&self, at: SocketAddr, headers: &HeaderMap) -> String {
        let told = headers.get("x-forwarded-for").and_then(|v| v.to_str().ok()).and_then(|v| v.rsplit(',').next()).map(str::trim);
        if !self.proxy {
            if told.is_some() && at.ip().is_loopback() && !self.told.swap(true, Relaxed) { eprintln!("gate: a proxy on this machine names addresses, and PROXY is not 1: nobody who comes through it has limits") }
            return name(at.ip());
        }
        told.and_then(|t| t.parse().ok()).map_or_else(|| name(at.ip()), name)
    }

    pub fn pass(self: &Arc<Gate>, from: &str) -> Option<Pass> {
        let mut places = self.places();
        places.retain(|_, p| p.lines + p.sockets > 0 || lately(&mut p.accounts) + lately(&mut p.wrong) > 0);
        let p = places.entry(from.to_string()).or_default();
        if p.lines >= LINES && !from.is_empty() { return None }
        p.lines += 1;
        Some(Pass { gate: self.clone(), of: Open::Line(from.to_string()) })
    }

    /// Behind a proxy every connection has the same address, and counting them is up to the proxy.
    fn socket(self: &Arc<Gate>, at: SocketAddr) -> Option<Pass> {
        let from = name(at.ip());
        let mut places = self.places();
        let p = places.entry(from.clone()).or_default();
        if p.sockets >= SOCKETS && !from.is_empty() && !self.proxy { return None }
        p.sockets += 1;
        Some(Pass { gate: self.clone(), of: Open::Socket(from) })
    }

    pub fn register(&self, from: &str) -> bool {
        if from.is_empty() { return true }
        let mut places = self.places();
        let p = places.entry(from.to_string()).or_default();
        if lately(&mut p.accounts) >= ACCOUNTS { return false }
        p.accounts.push(Instant::now());
        true
    }

    /// Whether an address may still try passwords, whatever the names it tries them on.
    pub fn may_try(&self, from: &str) -> bool { from.is_empty() || self.places().get_mut(from).is_none_or(|p| lately(&mut p.wrong) < WRONG) }
    pub fn wrong(&self, from: &str) { if !from.is_empty() { self.places().entry(from.to_string()).or_default().wrong.push(Instant::now()) } }

    /// One request of the agent of an account. `fresh` when it opens a session.
    pub fn ask(self: &Arc<Gate>, account: i64, fresh: bool) -> Option<Pass> {
        let mut agents = lock(&self.agents);
        agents.retain(|_, c| c.open > 0 || c.sessions.at.elapsed() < HOUR || c.asks.at.elapsed() < HOUR);
        let c = agents.entry(account).or_insert_with(|| Caller { asks: Purse::new(&ASKS), sessions: Purse::new(&SESSIONS), open: 0 });
        if c.open >= OPEN || !c.asks.take(&ASKS) || fresh && !c.sessions.take(&SESSIONS) { return None }
        c.open += 1;
        Some(Pass { gate: self.clone(), of: Open::Ask(account) })
    }

    pub fn lines(&self) -> u32 { self.places().values().map(|p| p.lines).sum() }
}

/// Takes connections in, so many for each address, and closes those on which nothing moves.
pub struct Door { pub listener: TcpListener, pub gate: Arc<Gate> }
impl Listener for Door {
    type Io = Socket;
    type Addr = SocketAddr;
    async fn accept(&mut self) -> (Socket, SocketAddr) {
        loop {
            let (stream, at) = Listener::accept(&mut self.listener).await;
            let Some(pass) = self.gate.socket(at) else { continue };
            let _ = stream.set_nodelay(true);
            return (Socket { stream, quiet: Box::pin(tokio::time::sleep(QUIET)), _pass: pass }, at);
        }
    }
    fn local_addr(&self) -> io::Result<SocketAddr> { self.listener.local_addr() }
}

/// The other end of a connection.
#[derive(Clone, Copy)]
pub struct At(pub SocketAddr);
impl Connected<IncomingStream<'_, Door>> for At { fn connect_info(s: IncomingStream<'_, Door>) -> At { At(*s.remote_addr()) } }

pub struct Socket { stream: TcpStream, quiet: Pin<Box<Sleep>>, _pass: Pass }
impl Socket {
    fn mind<T>(&mut self, cx: &mut Context, done: Poll<io::Result<T>>) -> Poll<io::Result<T>> {
        if done.is_ready() { self.quiet.as_mut().reset(tokio::time::Instant::now() + QUIET); return done }
        self.quiet.as_mut().poll(cx).map(|()| Err(io::ErrorKind::TimedOut.into()))
    }
}
impl AsyncRead for Socket {
    fn poll_read(mut self: Pin<&mut Self>, cx: &mut Context, buf: &mut ReadBuf) -> Poll<io::Result<()>> { let done = Pin::new(&mut self.stream).poll_read(cx, buf); self.mind(cx, done) }
}
impl AsyncWrite for Socket {
    fn poll_write(mut self: Pin<&mut Self>, cx: &mut Context, buf: &[u8]) -> Poll<io::Result<usize>> { let done = Pin::new(&mut self.stream).poll_write(cx, buf); self.mind(cx, done) }
    fn poll_write_vectored(mut self: Pin<&mut Self>, cx: &mut Context, bufs: &[io::IoSlice]) -> Poll<io::Result<usize>> { let done = Pin::new(&mut self.stream).poll_write_vectored(cx, bufs); self.mind(cx, done) }
    fn is_write_vectored(&self) -> bool { self.stream.is_write_vectored() }
    fn poll_flush(mut self: Pin<&mut Self>, cx: &mut Context) -> Poll<io::Result<()>> { Pin::new(&mut self.stream).poll_flush(cx) }
    fn poll_shutdown(mut self: Pin<&mut Self>, cx: &mut Context) -> Poll<io::Result<()>> { Pin::new(&mut self.stream).poll_shutdown(cx) }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn one_address_opens_only_so_much() {
        let g = Arc::new(Gate::new(false));
        let mut open: Vec<Pass> = (0..LINES).map(|_| g.pass("10.0.0.7").unwrap()).collect();
        assert!(g.pass("10.0.0.7").is_none() && g.pass("10.0.0.8").is_some());
        open.pop();
        assert!(g.pass("10.0.0.7").is_some());
        assert_eq!((0..50).filter(|_| g.register("10.0.0.7")).count(), ACCOUNTS);
        assert!((0..100).all(|_| g.pass("").is_some() && g.register("")));
        let far: SocketAddr = "10.0.0.7:5000".parse().unwrap();
        let open: Vec<Pass> = std::iter::from_fn(|| g.socket(far)).collect();
        assert_eq!(open.len(), SOCKETS as usize);
        drop(open);
        assert!(g.socket(far).is_some());
    }

    #[test]
    fn wrong_passwords_count_for_the_address_whatever_the_name() {
        let g = Gate::new(false);
        for _ in 0..WRONG { assert!(g.may_try("10.0.0.7")); g.wrong("10.0.0.7") }
        assert!(!g.may_try("10.0.0.7") && g.may_try("10.0.0.8"));
        for _ in 0..WRONG * 2 { g.wrong("") }
        assert!(g.may_try(""));
    }

    #[test]
    fn an_agent_asks_only_so_much() {
        let g = Arc::new(Gate::new(false));
        let open: Vec<Pass> = std::iter::from_fn(|| g.ask(1, false)).collect();
        assert_eq!(open.len(), OPEN as usize);
        assert!(g.ask(2, false).is_some(), "others go on");
        drop(open);
        assert_eq!((0..200).filter(|_| g.ask(1, false).is_some()).count(), ASKS.most as usize - OPEN as usize);
        assert_eq!((0..50).filter(|_| g.ask(3, true).is_some()).count(), SESSIONS.most as usize);
    }

    #[test]
    fn only_a_proxy_is_believed() {
        let at = "203.0.113.9:5000".parse().unwrap();
        let of = |proxy, told: &str| { let mut h = HeaderMap::new(); h.insert("x-forwarded-for", told.parse().unwrap()); Gate::new(proxy).from(at, &h) };
        assert_eq!((of(false, "1.1.1.1, 198.51.100.4"), of(true, "1.1.1.1, 198.51.100.4"), of(true, "nobody")), ("203.0.113.9".into(), "198.51.100.4".into(), "203.0.113.9".into()));
        assert_eq!((of(true, "2001:db8:1:2:3::4"), of(true, "::ffff:198.51.100.4"), of(true, "::1")), ("2001:db8:1:2::".into(), "198.51.100.4".into(), String::new()));
    }
}

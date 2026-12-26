//! One WebSocket for each client: accounts first, then the world.

use crate::House;
use crate::game::{Row, Viewer};
use crate::ledger::{Kept, Ledger};
use axum::extract::ws::{Message, WebSocket};
use futures_util::{SinkExt, StreamExt};
use rules::Character;
use rules::wire::{Down, Person, Tone, Up, VERSION, open, pack};
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::time::{Duration, Instant};
use tokio::sync::Notify;
use tokio::sync::mpsc::{UnboundedSender, unbounded_channel};
use world::account::sane;

/// Everything that leaves goes through here, so that what waits is always counted.
#[derive(Clone)]
pub struct Wire { out: UnboundedSender<Option<Vec<u8>>>, waiting: Arc<AtomicUsize>, sent: Arc<AtomicUsize> }
impl Wire {
    pub fn say(&self, down: &Down) {
        let bytes = pack(down);
        self.waiting.fetch_add(bytes.len(), Relaxed);
        self.sent.fetch_add(bytes.len(), Relaxed);
        let _ = self.out.send(Some(bytes));
    }
    pub fn waiting(&self) -> usize { self.waiting.load(Relaxed) }
    #[cfg(test)]
    pub fn loose() -> (Wire, tokio::sync::mpsc::UnboundedReceiver<Option<Vec<u8>>>) { let (out, inbox) = unbounded_channel(); (Wire { out, waiting: Arc::default(), sent: Arc::default() }, inbox) }
    #[cfg(test)]
    pub fn drained(&self) { self.waiting.store(0, Relaxed) }
    pub fn close(&self) { let _ = self.out.send(None); }
}

/// More than a client ever sends, even catching up after a pause.
const MESSAGES_A_SECOND: u32 = 120;
/// A client that says nothing, not even that it is there, is gone.
const PING: Duration = Duration::from_secs(20);
const DEAF: Duration = Duration::from_secs(50);
/// How often somebody at the list of characters hears how the hands are doing.
const LOOK: Duration = Duration::from_secs(2);
/// And how often at most somebody who plays does.
const GLANCE: Duration = Duration::from_secs(10);

/// Where a client comes from and the address under which it found the server.
pub struct Guest { pub from: String, pub address: String }

pub async fn welcome(socket: WebSocket, house: House, guest: Guest) {
    let (mut sink, mut stream) = socket.split();
    let (out, mut inbox) = unbounded_channel::<Option<Vec<u8>>>();
    let waiting = Arc::new(AtomicUsize::new(0));
    let line = Wire { out, waiting: waiting.clone(), sent: house.sent.clone() };
    let mut writer = tokio::spawn(async move {
        let mut ping = tokio::time::interval(PING);
        loop {
            let mut next = tokio::select! {
                m = inbox.recv() => m,
                _ = ping.tick() => { if !matches!(tokio::time::timeout(PING, sink.send(Message::Ping(Default::default()))).await, Ok(Ok(()))) { return } continue }
            };
            // Everything that is ready leaves in one go.
            loop {
                let Some(Some(bytes)) = next else { let _ = tokio::time::timeout(Duration::from_secs(2), sink.send(Message::Close(None))).await; return };
                let n = bytes.len();
                let fed = tokio::time::timeout(PING, sink.feed(Message::Binary(bytes.into()))).await;
                waiting.fetch_sub(n, Relaxed);
                if !matches!(fed, Ok(Ok(()))) { return }
                next = match inbox.try_recv() { Ok(m) => Some(m), Err(_) => break };
            }
            if !matches!(tokio::time::timeout(PING, sink.flush()).await, Ok(Ok(()))) { return }
        }
    });

    let seat = house.seats.fetch_add(1, Relaxed) as u64;
    let called = Arc::new(Notify::new());
    let mut visit = Visit { house, seat, guest, greeted: false, account: None, row: None, shown: vec![], turn: 0, told: None, line: line.clone(), called: called.clone() };
    let (mut second, mut count) = (Instant::now(), 0);
    let (mut look, mut heard) = (tokio::time::interval(LOOK), tokio::time::Instant::now());
    loop {
        let message = tokio::select! {
            _ = &mut writer => break,
            _ = called.notified() => { visit.displaced().await; continue }
            _ = look.tick() => { visit.look().await; continue }
            message = tokio::time::timeout_at(heard + DEAF, stream.next()) => message,
        };
        let Ok(Some(Ok(message))) = message else { break };
        heard = tokio::time::Instant::now();
        if second.elapsed() > Duration::from_secs(1) { (second, count) = (Instant::now(), 0) }
        count += 1;
        if count > MESSAGES_A_SECOND { visit.tell(Down::Refused { why: "Too many messages at once".into() }); break }
        match message {
            Message::Binary(bytes) => match open::<Up>(&bytes) { Some(up) => visit.hear(up).await, None if visit.greeted => break, None => { visit.tell(Down::Refused { why: OLD.into() }); break } },
            Message::Text(_) | Message::Close(_) => break,
            Message::Ping(_) | Message::Pong(_) => {}
        }
    }
    visit.go(true).await;
    line.close();
}

const OLD: &str = "Not the version of the server. Load the page again";

struct Account { id: i64, name: String, token: String }
struct Visit { house: House, seat: u64, guest: Guest, greeted: bool, account: Option<Account>, row: Option<Row>, /** The list that the client has. */ shown: Vec<Person>, /** What the hands were doing when somebody who plays last heard of it. */ turn: u64, told: Option<Instant>, line: Wire, called: Arc<Notify> }

impl Visit {
    fn tell(&self, down: Down) { self.line.say(&down) }

    /// Ledger work happens outside the network threads, a few passwords at a time.
    async fn ledger<R: Send + 'static>(&self, slow: bool, job: impl FnOnce(&Ledger) -> R + Send + 'static) -> R {
        let _turn = if slow { Some(self.house.passwords.acquire().await.expect("never closed")) } else { None };
        let ledger = self.house.ledger.clone();
        tokio::task::spawn_blocking(move || job(&ledger)).await.expect("the ledger answers")
    }

    async fn hear(&mut self, up: Up) {
        if !matches!(up, Up::Hello { .. } | Up::Register { .. } | Up::Login { .. } | Up::Logout | Up::Make { .. } | Up::Forget { .. } | Up::Enter { .. } | Up::Leave | Up::Rest { .. } | Up::AgentKey | Up::Pass { .. }) {
            if let (Some(row), Some(up)) = (self.row, sane(up)) { let seat = self.seat; self.house.game.run(move |t| t.tell(row, seat, up)) }
            return
        }
        if let Err(why) = self.desk(up).await { self.tell(Down::Refused { why }) }
    }

    async fn desk(&mut self, up: Up) -> Result<(), String> {
        match up {
            Up::Hello { version, mark, token } => {
                let online = self.house.game.ask(|t| t.stays.len() as u32).await;
                self.tell(Down::Welcome { version: VERSION, mark: rules::content().mark, online });
                // Numbers of things only mean the same with the same content.
                self.greeted = version == VERSION && mark == rules::content().mark;
                if !self.greeted { return Err(OLD.into()) }
                let Some(token) = token else { return Ok(()) };
                let t = token.clone();
                return match self.ledger(false, move |l| l.resume(&t)).await? { Some((id, name)) => self.opened(id, name, Some(token)).await, None => { self.tell(Down::Closed); Ok(()) } };
            }
            _ if !self.greeted => return Err(OLD.into()),
            Up::Register { name, pass } => {
                if !self.house.gate.register(&self.guest.from) { return Err("Too many new accounts from there. Try again later".into()) }
                let (id, name) = self.ledger(true, move |l| l.sign_up(&name, &pass)).await?;
                return self.opened(id, name, None).await;
            }
            Up::Login { name, pass } => {
                let from = self.guest.from.clone();
                if !self.house.gate.may_try(&from) { return Err("Too many wrong passwords from there. Try again later".into()) }
                let (id, name) = self.ledger(true, move |l| l.sign_in(&name, &pass, &from)).await.inspect_err(|_| self.house.gate.wrong(&self.guest.from))?;
                return self.opened(id, name, None).await;
            }
            _ => {}
        }
        let account = self.account.as_ref().map(|a| a.id).ok_or("Open an account first")?;
        match up {
            Up::Logout => {
                self.go(false).await;
                if let Some(a) = self.account.take() { self.ledger(false, move |l| l.close_session(&a.token)).await }
                self.tell(Down::Closed);
            }
            Up::Make { name, class, body } => {
                let (map, at) = (self.house.start.0, self.house.start.1);
                self.ledger(false, move |l| l.make(account, &name, class, body, |name| Character::new(name, class, body, map, at))).await?;
                self.house.game.run(move |t| t.changed(account));
                self.list().await?;
            }
            Up::Forget { name } => {
                let (row, class, name) = self.ledger(false, move |l| { let k = l.character(account, &name)?; l.may_forget(account, k.person.class)?; Ok::<_, String>((k.row, k.person.class, k.person.name)) }).await?;
                if self.row == Some(row) { self.go(false).await }
                self.house.game.ask(move |t| t.forget(row)).await?;
                let of = self.ledger(false, move |l| { l.forget(account, row)?; l.first(account) }).await?;
                self.house.game.run(move |t| { t.clear(name); t.changed(account); if !class.get().hand { t.belong(account, of) } });
                self.list().await?;
            }
            Up::Enter { name } => {
                let kept = self.ledger(false, move |l| l.character(account, &name)).await?;
                if kept.person.class.get().hand { return Err(format!("{} is a hand. Hands are driven by an agent: make a key and give it to yours", kept.person.name)) }
                self.go(false).await;
                (self.row, self.turn, self.told) = (Some(kept.row), 0, None);
                let viewer = Viewer::new(self.seat, self.line.clone(), self.called.clone());
                self.house.game.run(move |t| t.open(kept, viewer));
            }
            Up::Leave => { self.go(false).await; self.list().await? }
            Up::Rest { name } => {
                let kept = self.ledger(false, move |l| l.character(account, &name)).await?;
                self.house.game.ask(move |t| t.rest(kept.row, "You sent it to rest.")).await;
                self.list().await?;
            }
            Up::AgentKey => {
                let key = self.ledger(false, move |l| l.new_key(account)).await?;
                self.house.game.run(move |t| t.new_key(account));
                self.tell(Down::AgentKey { key, address: format!("{}/mcp", self.guest.address) });
            }
            Up::Pass { to, at, count } => {
                let (Some(row), seat) = (self.row, self.seat) else { return Err("Enter the world first".into()) };
                let done = match self.ledger(false, move |l| l.character(account, &to)).await {
                    Ok(to) => self.house.game.ask(move |t| if t.seated(row, seat) { t.pass(row, at, count, to) } else { Ok(()) }).await,
                    Err(why) => Err(why),
                };
                if let Err(text) = done { self.tell(Down::Note { text, kind: Tone::Bad }) }
            }
            _ => {}
        }
        Ok(())
    }

    async fn go(&mut self, broken: bool) {
        let Some(row) = self.row.take() else { return };
        let seat = self.seat;
        self.house.game.ask(move |t| t.quit(row, seat, broken)).await;
    }

    /// The same character was opened somewhere else.
    async fn displaced(&mut self) {
        let Some(row) = self.row else { return };
        let seat = self.seat;
        if self.house.game.ask(move |t| t.seated(row, seat)).await { return }
        self.row = None;
        self.tell(Down::Refused { why: "This character was opened somewhere else".into() });
        let _ = self.list().await;
    }

    async fn opened(&mut self, id: i64, name: String, token: Option<String>) -> Result<(), String> {
        self.go(false).await;
        let token = match token { Some(t) => t, None => self.ledger(false, move |l| l.open_session(id)).await? };
        self.account = Some(Account { id, name, token });
        self.list().await
    }

    async fn cards(&self, account: i64) -> Result<Vec<Person>, String> {
        let all: Vec<Kept> = self.ledger(false, move |l| l.all(account)).await?;
        Ok(self.house.game.ask(move |t| all.into_iter().map(|k| t.card(k)).collect()).await)
    }

    async fn list(&mut self) -> Result<(), String> {
        // A client that gets a list goes to its front door.
        let Some(a) = self.account.as_ref().filter(|_| self.row.is_none()) else { return Ok(()) };
        let (account, token, people) = (a.name.clone(), a.token.clone(), self.cards(a.id).await?);
        self.shown.clone_from(&people);
        self.tell(Down::Open { account, token, people });
        Ok(())
    }

    /// Somebody at the list sees what the hands are doing, and somebody who plays hears when it changes.
    async fn look(&mut self) {
        let Some(id) = self.account.as_ref().map(|a| a.id) else { return };
        if self.row.is_none() {
            if self.cards(id).await.is_ok_and(|now| now != self.shown) { let _ = self.list().await; }
        } else if self.told.is_none_or(|t| t.elapsed() > GLANCE) {
            let turn = self.house.game.ask(move |t| t.turn(id)).await;
            if turn == self.turn { return }
            let Ok(people) = self.cards(id).await else { return };
            (self.turn, self.told) = (turn, Some(Instant::now()));
            self.tell(Down::People { people });
        }
    }
}

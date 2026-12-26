//! The real server on plain maps, and clients that reach it the way browsers and agents do.
#![allow(dead_code)]

use rules::content::{ClassId, MonsterId, NodeId, NpcId, StationId};
use rules::wire::{Down, Eid, Frame, Intro, Person, Seen, Up, VERSION, open, pack};
use rules::{Character, content};
use serde_json::{Value, json};
use std::collections::HashMap;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::TcpStream;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::time::{Duration, Instant};
use tungstenite::{Message, WebSocket};

/// Flat ground with the ways of `maps/ways.json`. Dogs and something to gather near the start of the Verge.
pub fn plain_maps(folder: &Path) {
    let ways: Value = serde_json::from_str(include_str!("../../../maps/ways.json")).unwrap();
    std::fs::create_dir_all(folder).unwrap();
    for (id, m) in ways.as_object().unwrap() {
        let (w, h) = (m["size"][0].as_u64().unwrap() as usize, m["size"][1].as_u64().unwrap() as usize);
        let n = w * h;
        let cells = "A".repeat(n / 3 * 4) + ["", "AA==", "AAA="][n % 3];
        let portals: Vec<Value> = m["ways"].as_object().unwrap().iter().map(|(to, p)| {
            // The arrival is on the other side, as in the real maps.
            let mut v = json!({ "to": to, "area": p["area"], "arrive": ways[to]["ways"][id]["arrive"], "label": to });
            if let Some(n) = p.get("needs") { v["needs"] = n.clone() }
            v
        }).collect();
        let start = if id == "halfway" { json!([60.0, 60.0]) } else { m["ways"].as_object().unwrap().values().next().unwrap()["arrive"].clone() };
        let mut map = json!({ "id": id, "w": w, "h": h, "ground": { "materials": ["asphalt"], "cells": cells }, "props": [], "portals": portals, "start": start,
            "sky": { "ambient": "#223", "key": "#445", "fog": "#111", "haze": 0.2, "grade": ["#000", "#888", "#fff"] } });
        if id == "halfway" {
            map["npcs"] = NpcId::all().filter(|n| ["ines", "odile", "petra", "teo", "dov", "bram"].contains(&n.get().id.as_str())).enumerate().map(|(i, n)| json!([n, 62.0 + 3.0 * i as f32, 57.0, 1])).collect();
            map["stations"] = StationId::all().enumerate().map(|(i, s)| json!([s, 50.0 + 2.0 * i as f32, 66.0])).collect();
        }
        if id == "verge" {
            map["spawns"] = MonsterId::find("stray").map(|m| json!({ "monster": m, "area": [20.0, 90.0, 8.0, 12.0], "count": 4, "respawn": 5.0 })).into_iter().collect();
            map["nodes"] = NodeId::all().filter(|n| n.get().level <= 1).take(3).enumerate().map(|(i, n)| json!([n, 14.0, 92.0 + 3.0 * i as f32])).collect();
        }
        std::fs::write(folder.join(format!("{id}.json")), map.to_string()).unwrap();
    }
}

/// A folder of its own that goes away with the test.
pub struct Room(pub PathBuf);
impl Room {
    pub fn new(name: &str) -> Room {
        let r = Room(std::env::temp_dir().join(format!("ermo-{name}-{}", std::process::id())));
        let _ = std::fs::remove_dir_all(&r.0);
        plain_maps(&r.0.join("maps"));
        for d in ["web", "art/ground", "audio"] { std::fs::create_dir_all(r.0.join(d)).unwrap() }
        r
    }
}
impl Drop for Room { fn drop(&mut self) { let _ = std::fs::remove_dir_all(&self.0); } }

pub struct Server { child: Child, pub address: String }
impl Server {
    fn command(room: &Room) -> Command {
        let at = |p: &str| room.0.join(p);
        let mut c = Command::new(env!("CARGO_BIN_EXE_ermo-server"));
        c.envs([("HOST", "127.0.0.1"), ("PORT", "0"), ("SEED", "7")]).env("DATA", at("ermo.sqlite")).env("MAPS", at("maps")).env("WEB", at("web")).env("ART", at("art")).env("AUDIO", at("audio"));
        c
    }
    /// Whether it ends at once instead of opening.
    pub fn refuses(room: &Room) -> bool { !Server::command(room).stdout(Stdio::null()).stderr(Stdio::null()).status().unwrap().success() }
    pub fn start(room: &Room) -> Server {
        let mut child = Server::command(room).stdout(Stdio::piped()).spawn().unwrap();
        let mut line = String::new();
        BufReader::new(child.stdout.take().unwrap()).read_line(&mut line).unwrap();
        Server { child, address: line.trim().split("http://").nth(1).expect("the server started").to_string() }
    }
    /// SIGTERM, and a clean end.
    pub fn stop(&mut self) {
        Command::new("kill").arg(self.child.id().to_string()).status().unwrap();
        assert!(self.child.wait().unwrap().success());
    }
    /// Without a word before.
    pub fn kill(&mut self) { self.child.kill().unwrap(); self.child.wait().unwrap(); }
    pub fn client(&self) -> Client {
        let stream = TcpStream::connect(&self.address).unwrap();
        stream.set_read_timeout(Some(Duration::from_secs(10))).unwrap();
        let mut c = Client { line: tungstenite::client(format!("ws://{}/ws", self.address), stream).unwrap().0, view: View::default() };
        c.send(Up::Hello { version: VERSION, mark: content().mark, token: None });
        c.until(|d| matches!(d, Down::Welcome { .. }).then_some(()));
        c
    }
    /// Status, headers and body of one HTTP request.
    pub fn ask(&self, method: &str, path: &str, headers: &[(&str, &str)], body: &str) -> (u16, String, Vec<u8>) {
        let mut stream = TcpStream::connect(&self.address).unwrap();
        stream.set_read_timeout(Some(Duration::from_secs(40))).unwrap();
        let extra: String = headers.iter().map(|(k, v)| format!("{k}: {v}\r\n")).collect();
        write!(stream, "{method} {path} HTTP/1.0\r\nHost: {}\r\nContent-Length: {}\r\n{extra}\r\n{body}", self.address, body.len()).unwrap();
        let (mut all, mut buffer) = (vec![], [0; 4096]);
        // An event stream may stay open after its answer.
        while let Ok(n @ 1..) = stream.read(&mut buffer) {
            all.extend_from_slice(&buffer[..n]);
            if all.ends_with(b"\n\n") && all.windows(9).any(|w| w == b"\"jsonrpc\"") { break }
        }
        let cut = all.windows(4).position(|w| w == b"\r\n\r\n").unwrap();
        let head = String::from_utf8_lossy(&all[..cut]).to_lowercase();
        (head.split(' ').nth(1).unwrap().parse().unwrap(), head, all[cut + 4..].to_vec())
    }
    pub fn get(&self, path: &str, headers: &[(&str, &str)]) -> (u16, String, Vec<u8>) { self.ask("GET", path, headers, "") }
    pub fn post(&self, headers: &[(&str, &str)], body: &Value) -> (u16, String, String) {
        let mut all = vec![("Content-Type", "application/json"), ("Accept", "application/json, text/event-stream")];
        all.extend(headers);
        let (code, head, body) = self.ask("POST", "/mcp", &all, &body.to_string());
        (code, head, String::from_utf8_lossy(&body).into_owned())
    }
}
impl Drop for Server { fn drop(&mut self) { let _ = self.child.kill(); let _ = self.child.wait(); } }

/// What a client knows of its surroundings, from frames alone.
#[derive(Default)]
pub struct View { pub me: Eid, pub last: Frame, pub seen: HashMap<Eid, Seen> }
impl View {
    fn hear(&mut self, d: &Down) {
        match d {
            Down::Enter { me, .. } => *self = View { me: *me, ..Default::default() },
            Down::Frame(f) => {
                for g in &f.gone { self.seen.remove(g); }
                for s in &f.seen { let mut s = s.clone(); if s.intro.is_none() { s.intro = self.seen.get_mut(&s.id).and_then(|o| o.intro.take()) } self.seen.insert(s.id, s); }
                self.last = f.clone();
            }
            _ => {}
        }
    }
    pub fn find(&self, pick: impl Fn(&Intro) -> bool) -> Option<&Seen> {
        let d = |s: &Seen| rules::dist(s.x, s.y, self.last.me.x, self.last.me.y);
        self.seen.values().filter(|s| s.life > 0 && s.intro.as_ref().is_some_and(|i| pick(i))).min_by(|a, b| d(a).total_cmp(&d(b)))
    }
}

pub struct Client { pub line: WebSocket<TcpStream>, pub view: View }
impl Client {
    pub fn send(&mut self, up: Up) { self.line.send(Message::binary(pack(&up))).unwrap() }
    pub fn hear(&mut self) -> Down {
        loop {
            if let Message::Binary(b) = self.line.read().unwrap() { let d = open(&b).expect("a whole message"); self.view.hear(&d); return d }
        }
    }
    pub fn until<T>(&mut self, pick: impl FnMut(Down) -> Option<T>) -> T { self.within(10, pick).expect("the server never said it") }
    pub fn within<T>(&mut self, seconds: u64, mut pick: impl FnMut(Down) -> Option<T>) -> Option<T> {
        let end = Instant::now() + Duration::from_secs(seconds);
        while Instant::now() < end { if let Some(t) = pick(self.hear()) { return Some(t) } }
        None
    }
    pub fn people(&mut self) -> Vec<Person> { self.until(|d| match d { Down::Open { people, .. } => Some(people), Down::Refused { why } => panic!("{why}"), _ => None }) }
    pub fn refusal(&mut self) -> String { self.until(|d| if let Down::Refused { why } = d { Some(why) } else { None }) }
    pub fn register(&mut self, name: &str) -> String {
        self.send(Up::Register { name: name.into(), pass: "a long night".into() });
        self.until(|d| match d { Down::Open { token, people, .. } => { assert!(people.is_empty()); Some(token) } Down::Refused { why } => panic!("{why}"), _ => None })
    }
    pub fn make(&mut self, name: &str, class: ClassId) -> Vec<Person> { self.send(Up::Make { name: name.into(), class, body: 0 }); self.people() }
    pub fn key(&mut self) -> String { self.send(Up::AgentKey); self.until(|d| match d { Down::AgentKey { key, .. } => Some(key), Down::Refused { why } => panic!("{why}"), _ => None }) }
    pub fn enter(&mut self, name: &str) -> Character {
        self.send(Up::Enter { name: name.into() });
        self.until(|d| match d { Down::Me(c) => Some(*c), Down::Refused { why } => panic!("{why}"), _ => None })
    }
    /// One character in the world, from nothing.
    pub fn arrive(server: &Server, name: &str, class: ClassId) -> Client {
        let mut c = server.client();
        c.register(name);
        c.make(name, class);
        c.enter(name);
        c
    }
}

/// An account with one person and the key for its agent.
pub fn with_key(server: &Server, name: &str) -> (Client, String) {
    let mut c = server.client();
    c.register(name);
    c.make(name, ClassId::of("breaker"));
    let key = c.key();
    (c, key)
}

pub struct Mcp<'a> { server: &'a Server, key: String, session: String, last: u32, pub guide: String }
impl Mcp<'_> {
    pub fn session(&self) -> &str { &self.session }
    pub fn call(&mut self, method: &str, params: Value) -> Value {
        self.last += 1;
        let key = format!("Bearer {}", self.key);
        let mut headers = vec![("Authorization", key.as_str()), ("MCP-Protocol-Version", "2025-06-18")];
        if !self.session.is_empty() { headers.push(("Mcp-Session-Id", &self.session)) }
        let (code, head, body) = self.server.post(&headers, &json!({ "jsonrpc": "2.0", "id": self.last, "method": method, "params": params }));
        assert_eq!(code, 200, "{body}");
        if let Some(s) = head.lines().find_map(|l| l.strip_prefix("mcp-session-id: ")) { self.session = s.trim().to_string() }
        let line = body.lines().map(|l| l.strip_prefix("data:").unwrap_or(l).trim()).find(|l| l.contains("\"jsonrpc\"")).unwrap_or_else(|| panic!("no answer in {body}"));
        serde_json::from_str::<Value>(line).unwrap()["result"].clone()
    }
    pub fn open(server: &Server, key: String) -> Mcp<'_> {
        let mut m = Mcp { server, key, session: String::new(), last: 0, guide: String::new() };
        let hello = m.call("initialize", json!({ "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": { "name": "test", "version": "0" } }));
        assert_eq!(hello["serverInfo"]["name"], "ermo");
        m.guide = hello["instructions"].as_str().unwrap().to_string();
        let key = format!("Bearer {}", m.key);
        server.post(&[("Authorization", &key), ("Mcp-Session-Id", &m.session), ("MCP-Protocol-Version", "2025-06-18"), ("Connection", "close")], &json!({ "jsonrpc": "2.0", "method": "notifications/initialized" }));
        m
    }
    /// The text of a tool that works.
    pub fn fine(&mut self, name: &str, arguments: Value) -> String { let (text, bad) = self.tool(name, arguments); assert!(!bad, "{name}: {text}"); text }
    /// The text of a tool that refuses.
    pub fn bad(&mut self, name: &str, arguments: Value) -> String { let (text, bad) = self.tool(name, arguments); assert!(bad, "{name}: {text}"); text }
    /// The text of a tool, and whether it is an error.
    pub fn tool(&mut self, name: &str, arguments: Value) -> (String, bool) {
        let r = self.call("tools/call", json!({ "name": name, "arguments": arguments }));
        (r["content"][0]["text"].as_str().unwrap_or_else(|| panic!("{r}")).to_string(), r["isError"].as_bool().unwrap_or(false))
    }
}

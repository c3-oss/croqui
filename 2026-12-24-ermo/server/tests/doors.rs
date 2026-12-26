//! Accounts, saves, files and origins.

mod common;
use common::{Client, Room, Server};
use rules::content;
use rules::content::ClassId;
use rules::wire::{Down, Up, VERSION};
use std::net::TcpStream;
use std::time::{Duration, Instant};
use tungstenite::Message;
use tungstenite::client::IntoClientRequest;

#[test]
fn an_account_outlives_the_server() {
    let room = Room::new("account");
    let mut server = Server::start(&room);
    let mut c = server.client();
    c.send(Up::Enter { name: "Sorrel".into() });
    assert_eq!(c.refusal(), "Open an account first");
    let token = c.register("Tansy");
    let people = c.make("Sorrel", ClassId(0));
    assert_eq!((people[0].name.as_str(), people[0].level, people[0].map.get().id.as_str()), ("Sorrel", 1, "halfway"));
    let me = c.enter("sorrel");
    assert_eq!((me.name.as_str(), me.at), ("Sorrel", [60.0, 60.0]));

    let mut thief = server.client();
    thief.register("Juno");
    thief.send(Up::Enter { name: "Sorrel".into() });
    assert_eq!(thief.refusal(), "Nobody of yours has that name");
    thief.send(Up::Make { name: "SORREL".into(), class: ClassId(0), body: 0 });
    assert_eq!(thief.refusal(), "Someone already goes by that name");

    server.stop();
    let mut server = Server::start(&room);
    let mut c = server.client();
    let hello = |token: &str| Up::Hello { version: VERSION, mark: content().mark, token: Some(token.into()) };
    c.send(hello(&token));
    assert_eq!(c.people()[0].name, "Sorrel");
    c.send(Up::Logout);
    c.until(|d| matches!(d, Down::Closed).then_some(()));
    c.send(hello(&token));
    c.until(|d| match d { Down::Closed => Some(()), Down::Open { .. } => panic!("the old token still opens it"), _ => None });
    c.send(Up::Login { name: "tansy".into(), pass: "a long night".into() });
    assert_eq!(c.people().len(), 1);
    c.send(Up::Forget { name: "Sorrel".into() });
    assert!(c.people().is_empty());
    server.stop();
}

#[test]
fn a_second_login_takes_over() {
    let room = Room::new("twice");
    let mut server = Server::start(&room);
    let mut a = Client::arrive(&server, "Tansy", ClassId(1));
    let mut b = server.client();
    b.send(Up::Login { name: "Tansy".into(), pass: "a long night".into() });
    b.people();
    b.send(Up::Forget { name: "Tansy".into() });
    assert_eq!(b.refusal(), "That character is still out there");
    b.enter("Tansy");
    assert_eq!(a.refusal(), "This character was opened somewhere else");
    assert_eq!(a.people().len(), 1, "the first one is back at the list");
    a.enter("Tansy");
    assert_eq!(b.refusal(), "This character was opened somewhere else");
    a.send(Up::Leave);
    a.people();
    let (_, _, body) = server.get("/status", &[]);
    assert_eq!(serde_json::from_slice::<serde_json::Value>(&body).unwrap()["online"], 0);
    server.stop();
}

#[test]
fn only_known_pages_and_versions_may_connect() {
    let room = Room::new("origin");
    let mut server = Server::start(&room);
    for (origin, welcome) in [("https://elsewhere.example", false), ("http://localhost:4240", true), ("http://127.0.0.1", true), ("http://localhost.example", false)] {
        let mut request = format!("ws://{}/ws", server.address).into_client_request().unwrap();
        request.headers_mut().insert("Origin", origin.parse().unwrap());
        assert_eq!(tungstenite::client(request, TcpStream::connect(&server.address).unwrap()).is_ok(), welcome, "{origin}");
    }
    let mut old = server.client();
    old.send(Up::Hello { version: VERSION, mark: 1, token: None });
    assert!(old.refusal().contains("Not the version"));
    old.send(Up::Register { name: "Tansy".into(), pass: "a long night".into() });
    assert!(old.refusal().contains("Not the version"));
    for noise in [vec![200, 1, 2], vec![0; 4000]] {
        let mut c = server.client();
        c.line.send(Message::binary(noise)).unwrap();
        let end = Instant::now() + Duration::from_secs(5);
        while c.line.read().is_ok() { assert!(Instant::now() < end, "noise keeps the line open") }
    }
    server.stop();
}

#[test]
fn files_come_with_marks_and_only_from_their_folders() {
    let room = Room::new("files");
    let text = "alert(1);".repeat(300);
    std::fs::write(room.0.join("web/index.html"), "<!DOCTYPE html>").unwrap();
    std::fs::write(room.0.join("web/ermo.js"), &text).unwrap();
    std::fs::write(room.0.join("art/ground/asphalt.webp"), [7u8; 5000]).unwrap();
    std::fs::write(room.0.join("audio/cut.py"), "secret").unwrap();
    let mut server = Server::start(&room);

    let (code, head, body) = server.get("/", &[]);
    assert_eq!((code, &body[..]), (200, &b"<!DOCTYPE html>"[..]));
    assert!(head.contains("content-type: text/html") && head.contains("frame-ancestors 'none'") && head.contains("nosniff"), "{head}");

    let (_, head, body) = server.get("/ermo.js", &[("Accept-Encoding", "gzip, br")]);
    assert!(head.contains("content-encoding: br") && head.contains(&format!("x-size: {}", text.len())) && body.len() < 200, "{head}");
    let tag = head.lines().find_map(|l| l.strip_prefix("etag: ")).unwrap().to_string();
    assert_eq!(server.get("/ermo.js", &[("Accept-Encoding", "br"), ("If-None-Match", &tag)]).0, 304);
    assert_eq!(server.get("/ermo.js", &[("If-None-Match", &tag)]).2.len(), text.len(), "another form has another tag");

    let list: serde_json::Value = serde_json::from_slice(&server.get("/files.json", &[]).2).unwrap();
    let mark = list["art/ground/asphalt.webp"].as_str().unwrap();
    assert!(list["maps/halfway.json"].is_string() && list["audio/cut.py"].is_null());
    let (_, head, body) = server.get(&format!("/art/ground/asphalt.webp?v={mark}"), &[]);
    assert!(head.contains("image/webp") && head.contains("immutable") && body.len() == 5000, "{head}");
    assert!(server.get("/art/ground/asphalt.webp?v=old", &[]).1.contains("no-cache"));
    let (code, head, body) = server.get("/art/ground/asphalt.webp", &[("Range", "bytes=4990-")]);
    assert_eq!((code, body.len()), (206, 10), "{head}");
    assert_eq!(server.get("/art/ground/asphalt.webp", &[("Range", "bytes=9000-")]).0, 416);
    assert_eq!(server.get("/maps/halfway.json", &[]).0, 200);
    for p in ["/audio/cut.py", "/../ermo.sqlite", "/art/../ermo.sqlite", "/art/%2e%2e/ermo.sqlite", "/art/ground", "/art//ground/asphalt.webp", "/nothing.html"] { assert_eq!(server.get(p, &[]).0, 404, "{p}") }
    assert_eq!(server.ask("POST", "/index.html", &[], "x").0, 405);
    server.stop();
}

//! A full evening on the real maps, by hand: `cargo test --release -p ermo-server --test crowd -- --ignored --nocapture`.
#![cfg(unix)]

mod common;

use common::{Room, Server};
use std::process::Command;

/// `PEOPLE` for `SECONDS`, 200 for 120 when left out.
#[test]
#[ignore = "takes minutes and the whole machine"]
fn everybody_stays() {
    let number = |name: &str, usual: u32| std::env::var(name).ok().and_then(|v| v.parse().ok()).unwrap_or(usual);
    let (people, seconds) = (number("PEOPLE", 200), number("SECONDS", 120));
    let room = Room::new("crowd");
    let maps = room.0.join("maps");
    std::fs::remove_dir_all(&maps).unwrap();
    std::os::unix::fs::symlink(concat!(env!("CARGO_MANIFEST_DIR"), "/../maps/out"), &maps).unwrap();
    let mut server = Server::start(&room);
    let run = Command::new(env!("CARGO_BIN_EXE_crowd")).args([people.to_string(), seconds.to_string(), server.address.clone()]).output().unwrap();
    let (said, wrong) = (String::from_utf8_lossy(&run.stdout), String::from_utf8_lossy(&run.stderr));
    println!("{said}{wrong}");
    assert!(said.contains(&format!("{people} of {people} stayed")) && said.contains("\"faults\":0"));
    server.stop();
}

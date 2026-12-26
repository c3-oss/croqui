//! Playing through sockets, in the real simulation on plain maps.

mod common;
use common::{Client, Room, Server};
use rules::content::ClassId;
use rules::wire::{Channel, Down, Intro, News, Up};
use std::time::{Duration, Instant};

/// Walks one step at a time, as a client does, and reads what comes meanwhile.
fn walk(c: &mut Client, seq: &mut u32, to: (f32, f32), near: f32, seconds: u64) -> bool {
    let end = Instant::now() + Duration::from_secs(seconds);
    let mut next = Instant::now();
    while Instant::now() < end {
        let (dx, dy) = (to.0 - c.view.last.me.x, to.1 - c.view.last.me.y);
        let l = dx.hypot(dy);
        if l < near { return true }
        *seq += 1;
        c.send(Up::Step { seq: *seq, dx: (dx / l * 100.0) as i8, dy: (dy / l * 100.0) as i8 });
        next += Duration::from_millis(50);
        while Instant::now() < next { c.hear(); }
    }
    false
}

#[test]
fn people_walk_see_and_hear_each_other_and_wake_where_they_left() {
    let room = Room::new("walk");
    let mut server = Server::start(&room);
    let mut a = Client::arrive(&server, "Tansy", ClassId(0));
    let mut b = Client::arrive(&server, "Juno", ClassId(1));
    a.until(|d| matches!(d, Down::Frame(_)).then_some(()));
    let sees = |c: &mut Client, who: &str| { let end = Instant::now() + Duration::from_secs(5); while Instant::now() < end { c.hear(); if c.view.find(|i| matches!(i, Intro::Player { name, .. } if name == who)).is_some() { return true } } false };
    assert!(sees(&mut a, "Juno") && sees(&mut b, "Tansy"));

    let mut seq = 0;
    assert!(walk(&mut a, &mut seq, (66.0, 64.0), 0.5, 10), "{:?}", a.view.last.me);
    a.until(|d| matches!(d, Down::Frame(f) if f.ack == seq).then_some(()));
    let at = (a.view.last.me.x, a.view.last.me.y);
    b.send(Up::Say { on: Channel::Near, text: "Good evening".into() });
    assert_eq!(a.until(|d| if let Down::Said { who, text, .. } = d { Some((who, text)) } else { None }), ("Juno".into(), "Good evening".into()));

    server.stop();
    let mut server = Server::start(&room);
    let mut a = server.client();
    a.send(Up::Login { name: "Tansy".into(), pass: "a long night".into() });
    a.people();
    let me = a.enter("Tansy");
    assert!(rules::dist(me.at[0], me.at[1], at.0, at.1) < 0.5, "{:?} {at:?}", me.at);
    server.stop();
}

#[test]
fn a_broken_line_leaves_the_body_standing_for_a_moment() {
    let room = Room::new("linger");
    let mut server = Server::start(&room);
    let mut a = Client::arrive(&server, "Tansy", ClassId(0));
    a.until(|d| matches!(d, Down::Frame(_)).then_some(()));
    let me = a.view.me;
    drop(a);
    std::thread::sleep(Duration::from_millis(500));
    let mut a = server.client();
    a.send(Up::Login { name: "Tansy".into(), pass: "a long night".into() });
    a.people();
    a.enter("Tansy");
    assert_eq!(a.view.me, me, "it is the same stay");
    a.until(|d| matches!(d, Down::Frame(_)).then_some(()));
    server.stop();
}

#[test]
fn the_way_to_the_verge_and_a_fight_there() {
    let room = Room::new("fight");
    let mut server = Server::start(&room);
    let mut c = Client::arrive(&server, "Tansy", ClassId(0));
    c.until(|d| matches!(d, Down::Frame(_)).then_some(()));
    let mut seq = 0;
    let end = Instant::now() + Duration::from_secs(40);
    let start = c.view.me;
    while c.view.me == start || c.view.last.tick == 0 { assert!(Instant::now() < end, "the gate leads nowhere"); walk(&mut c, &mut seq, (115.0, 60.0), 0.3, 1); }
    let strike = ClassId(0).get().strike;
    let end = Instant::now() + Duration::from_secs(60);
    let (mut hits, mut dead) = (0, false);
    while !dead {
        assert!(Instant::now() < end, "{hits} hits, and nothing fell");
        let foe = c.view.find(|i| matches!(i, Intro::Monster { .. })).map(|s| (s.id, s.x, s.y));
        match foe {
            None => { walk(&mut c, &mut seq, (24.0, 96.0), 0.5, 1); }
            Some((id, x, y)) => {
                walk(&mut c, &mut seq, (x, y), 1.2, 1);
                c.send(Up::Do { skill: strike, x, y, target: Some(id) });
                let me = c.view.me;
                c.within(1, |d| { if let Down::News(all) = &d { for n in all { match n { News::Hit { by: Some(b), .. } if *b == me => hits += 1, News::Dies { who } if *who == id => dead = true, _ => {} } } } None::<()> });
            }
        }
        if c.view.last.me.down.is_some() { c.send(Up::GiveUp); break }
    }
    assert!(hits > 0);
    server.stop();
}

//! What a press may and may not do, and what every window must keep: the character in sight and letters that can be read.

use egui::{Event, Pos2, RawInput, Rect, Vec2, pos2, vec2};
use ermo_ui::{Interface, Panel, state::*};
use rules::content::{ClassId, DamageKind, Desk, Effect, Goal, ItemId, MapId, NoteId, NpcId, Print, QuestId};
use rules::person::{Progress, Stack};
use rules::wire::{Down, Intro, News, Now, Person, Place, Rate, Stalls as Market, Tone, Up};

/// One line of the last picture: its letters in pixels, where it lies, and what it says.
type Written = (f32, Rect, String);
struct Table { ctx: egui::Context, ui: Interface, view: View, size: Vec2, time: f64, told: Vec<Up>, kept: Vec<Keep>, walks: Vec<[f32; 2]>, pressed: Vec<Action>, /** The smallest letters of the last picture, in pixels, and what they say. */ least: (f32, String), written: Vec<Written> }

fn small(s: &egui::Shape, zoom: f32, least: &mut (f32, String)) {
    match s {
        egui::Shape::Vec(all) => for s in all { small(s, zoom, least) },
        egui::Shape::Text(t) if !t.galley.text().trim().is_empty() => for part in &t.galley.job.sections { let px = part.format.font_id.size * zoom; if px < least.0 { *least = (px, t.galley.text().into()) } },
        _ => {}
    }
}

fn written(s: &egui::Shape, zoom: f32, out: &mut Vec<Written>) {
    match s {
        egui::Shape::Vec(all) => for s in all { written(s, zoom, out) },
        egui::Shape::Text(t) => out.push((t.galley.job.sections.iter().map(|p| p.format.font_id.size * zoom).fold(99.0, f32::min), s.visual_bounding_rect(), t.galley.text().into())),
        _ => {}
    }
}

impl Table {
    fn new(size: Vec2, view: impl FnOnce() -> View) -> Table {
        let ctx = egui::Context::default();
        let ui = Interface::new(&ctx);
        let mut t = Table { ctx, ui, view: view(), size, time: 1.0, told: vec![], kept: vec![], walks: vec![], pressed: vec![], least: (99.0, String::new()), written: vec![] };
        for _ in 0..3 { t.turn(vec![]) }
        t
    }
    fn turn(&mut self, events: Vec<Event>) {
        self.time += 0.05;
        let input = RawInput { screen_rect: Some(Rect::from_min_size(Pos2::ZERO, self.size / self.ctx.zoom_factor())), time: Some(self.time), events, focused: true, ..RawInput::default() };
        let (ui, view, mut out) = (&mut self.ui, &self.view, vec![]);
        let mut o = self.ctx.run_ui(input, |u| out = ui.show(u.ctx(), view));
        o.textures_delta.clear();
        self.least = (99.0, String::new());
        self.written.clear();
        for c in &o.shapes { small(&c.shape, self.ctx.zoom_factor(), &mut self.least); written(&c.shape, self.ctx.zoom_factor(), &mut self.written) }
        for w in out { match w { Wish::Tell(up) => self.told.push(up), Wish::Walk(to) => self.walks.push(to), Wish::Press(a) => self.pressed.push(a), Wish::Keep(k) => self.kept.push(k), _ => {} } }
    }
    fn has(&self, name: &str) -> bool { self.ui.hot().iter().any(|h| h.0 == name) }
    fn point(&mut self, at: Pos2) { for _ in 0..2 { self.turn(vec![Event::PointerMoved(at)]) } }
    fn click(&mut self, name: &str) {
        let at = self.ui.hot().iter().find(|h| h.0 == name).unwrap_or_else(|| panic!("nothing is called {name}: {:?}", self.ui.hot().iter().map(|h| &h.0).collect::<Vec<_>>())).1.center();
        self.point(at);
        for pressed in [true, false] { self.turn(vec![Event::PointerButton { pos: at, button: egui::PointerButton::Primary, pressed, modifiers: Default::default() }]) }
        self.turn(vec![]);
    }
    fn write(&mut self, s: &str) { self.turn(vec![Event::Text(s.into())]); self.turn(vec![]) }
    fn key(&mut self, key: egui::Key) { for pressed in [true, false] { self.turn(vec![Event::Key { key, physical_key: None, pressed, repeat: false, modifiers: Default::default() }]) } }
}

const WINDOW: Vec2 = vec2(1920.0, 1080.0);
const PANELS: [Panel; 11] = [Panel::Bag, Panel::Character, Panel::Skills, Panel::Journal, Panel::Trades, Panel::Crew, Panel::Chart, Panel::Help, Panel::Menu, Panel::Settings, Panel::Agent];

fn one(name: &str, class: &str, awake: bool) -> Person { rules::content(); Person { name: name.into(), class: ClassId::of(class), body: 0, level: 4, map: MapId::of("halfway"), cells: 10, played: 60, awake, did: String::new() } }
fn door(people: Vec<Person>) -> View { View { stage: Stage::People, link: Link::On, account: Some("made up".into()), people, ..View::default() } }
fn house() -> View { door(vec![one("Marrow", "warden", false), one("Bolt", "porter", true), one("Shim", "fitter", false)]) }
fn inside() -> View {
    let text = std::fs::read_to_string(concat!(env!("CARGO_MANIFEST_DIR"), "/../maps/out/halfway.json")).expect("the map of halfway");
    let map = std::sync::Arc::new(rules::Map::read(&text).expect("a good map"));
    let mut me = rules::Character::new("Marrow".into(), ClassId::of("warden"), 0, map.id, [40.0, 40.0]);
    me.bag[0] = Some(Stack::new(rules::content::ItemId::of("scrap_iron"), 9));
    View { stage: Stage::Play, link: Link::On, map: Some(map), me: Some(Box::new(me)), id: 1, at: [40.0, 40.0], ..house() }
}

#[test]
fn a_hand_goes_only_when_its_name_is_typed() {
    let mut t = Table::new(WINDOW, house);
    t.click("people/hand/1");
    t.click("people/let go");
    t.click("people/word");
    t.write("Shi");
    t.click("people/let go now");
    assert_eq!(t.told, []);
    t.click("people/word");
    t.write("m");
    t.click("people/let go now");
    assert_eq!(t.told, [Up::Forget { name: "Shim".into() }]);
}

#[test]
fn enter_in_a_field_walks_nobody_out() {
    let mut t = Table::new(WINDOW, house);
    t.click("people/hand/1");
    t.click("people/let go");
    t.click("people/word");
    t.write("Shim");
    t.key(egui::Key::Enter);
    assert_eq!(t.told, []);
}

#[test]
fn people_walk_and_hands_do_not() {
    let mut t = Table::new(WINDOW, house);
    t.click("people/hand/0");
    t.click("people/enter");
    assert_eq!(t.told, [Up::Enter { name: "Marrow".into() }]);
    assert!(!t.has("people/person/1"), "a hand stands among the people");
}

#[test]
fn only_a_hand_that_is_awake_is_sent_to_rest() {
    let mut t = Table::new(WINDOW, house);
    t.click("people/hand/1");
    assert!(!t.has("people/rest"));
    t.click("people/hand/0");
    t.click("people/rest");
    t.click("people/rest");
    assert_eq!(t.told, [Up::Rest { name: "Bolt".into() }], "asking again while it sits down says nothing");
}

#[test]
fn three_people_leave_no_room_for_another() {
    let mut t = Table::new(WINDOW, || door(vec![one("A1", "warden", false), one("B2", "medic", false), one("C3", "burner", false), one("Bolt", "porter", false)]));
    assert!(!t.has("people/new"));
    t.view.people.remove(0);
    t.turn(vec![]);
    t.click("people/new");
    assert!(t.has("make/class/warden") || t.has("class/warden") || t.ui.hot().iter().any(|h| h.0.ends_with("warden")));
    assert!(!t.ui.hot().iter().any(|h| h.0.ends_with("porter")), "a hand can be chosen as a person");
}

#[test]
fn the_key_of_an_agent_leaves_with_the_account() {
    let mut v = house();
    v.hear(&Down::AgentKey { key: "made-up".into(), address: "https://example.invalid/mcp".into() }, 1.0);
    assert!(v.agent.is_some());
    v.hear(&Down::Closed, 2.0);
    assert!(v.agent.is_none());
}

#[test]
fn things_are_handed_over_at_the_lockers() {
    let mut t = Table::new(WINDOW, || View { opened: 1, open: Some(Open::Desk { desk: Desk::Stash, npc: None }), ..inside() });
    t.click("Bag/bag/0");
    t.click("Stash/hand over");
    t.key(egui::Key::Enter);
    assert_eq!(t.told, [Up::Pass { to: "Bolt".into(), at: Place::Bag(0), count: 9 }]);
}

#[test]
fn no_panel_covers_the_character() {
    for size in [WINDOW, vec2(1440.0, 900.0), vec2(1280.0, 720.0), vec2(2560.0, 1080.0)] {
        for p in PANELS {
            let mut t = Table::new(size, inside);
            t.ui.open(p);
            for _ in 0..3 { t.turn(vec![]) }
            assert!(t.has(&format!("{p:?}/close")), "{p:?} is not open");
            // The camera puts the character in the middle of what is free.
            let at = t.ui.free().map_or(size / 2.0, |r| r.center().to_vec2()) / t.ctx.pixels_per_point();
            t.point(pos2(at.x, at.y));
            assert!(!t.ui.holds_pointer(&t.ctx), "{p:?} covers the character at {size:?}");
        }
    }
}

#[test]
fn letters_have_thirteen_pixels_everywhere() {
    for size in [WINDOW, vec2(1440.0, 900.0), vec2(1280.0, 720.0)] {
        for scale in [0.8, 1.0, 1.5] {
            let with = |mut v: View| { v.settings.scale = scale; v };
            for front in [with(house()), with(View { stage: Stage::Title, link: Link::On, ..View::default() })] {
                let t = Table::new(size, || front);
                assert!(t.least.0 > 12.9 && t.least.0 < 99.0, "{:?} at {size:?}, scale {scale}", t.least);
            }
            for p in PANELS {
                let mut t = Table::new(size, || with(inside()));
                t.ui.open(p);
                for _ in 0..3 { t.turn(vec![]) }
                assert!(t.least.0 > 12.9 && t.least.0 < 99.0, "{p:?}: {:?} at {size:?}, scale {scale}", t.least);
            }
        }
    }
}

#[test]
fn a_hand_built_meanwhile_shows_up_at_the_lockers() {
    let mut t = Table::new(WINDOW, || View { opened: 1, open: Some(Open::Desk { desk: Desk::Stash, npc: None }), ..inside() });
    let mut people = t.view.people.clone();
    people.push(one("Crate", "porter", false));
    t.view.hear(&Down::People { people }, 2.0);
    assert_eq!(t.view.stage, Stage::Play);
    t.turn(vec![]);
    t.click("Stash/heir back");
    t.click("Bag/bag/0");
    t.click("Stash/hand over");
    t.key(egui::Key::Enter);
    assert_eq!(t.told, [Up::Pass { to: "Crate".into(), at: Place::Bag(0), count: 9 }]);
}

fn reads(n: NoteId) -> View { View { opened: 1, open: Some(Open::Note(n)), note: Some(n), ..inside() } }

#[test]
fn a_note_is_put_down_without_a_word_to_the_server() {
    rules::content();
    for n in NoteId::all() {
        for how in 0..3 {
            let mut t = Table::new(WINDOW, || reads(n));
            assert_eq!(t.ui.reading(), Some(n));
            assert!(!t.ui.holds_keys(&t.ctx), "nobody can walk away from {}", n.get().id);
            match how { 0 => t.key(egui::Key::Escape), 1 => t.click("Note/close"), _ => { t.view.open = None; t.turn(vec![]) } }
            assert_eq!((t.ui.reading(), &t.told), (None, &vec![]), "{} in way {how}", n.get().id);
            t.view.opened += 1;
            t.view.open = Some(Open::Note(n));
            t.turn(vec![]);
            assert_eq!(t.ui.reading(), Some(n), "it opens a second time");
        }
    }
}

#[test]
fn every_note_can_be_read_in_every_window() {
    rules::content();
    for size in [WINDOW, vec2(1440.0, 900.0), vec2(1280.0, 720.0), vec2(2560.0, 1080.0)] {
        for n in NoteId::all() {
            let mut t = Table::new(size, || reads(n));
            for _ in 0..12 { t.turn(vec![]) }
            let room = size / t.ctx.pixels_per_point();
            let close = t.ui.hot().iter().find(|h| h.0 == "Note/close").expect("a way to put it down").1;
            assert!(close.max.y < room.y - 100.0, "{} is too long for {size:?}: it ends at {} of {}", n.get().id, close.max.y, room.y);
            t.point((room / 2.0).to_pos2());
            assert!(!t.ui.holds_pointer(&t.ctx), "{} covers the character at {size:?}", n.get().id);
            if n.get().print == Print::Attendant { continue }
            let bare = |s: &str| s.split_whitespace().collect::<String>().to_uppercase();
            let text = n.get().text.replace("{name}", "Marrow").replace("{locker}", "nobody").replace("{days}", "1");
            assert!(!text.contains('{'), "{}", n.get().id);
            let (px, at, _) = t.written.iter().find(|w| bare(&w.2) == bare(&text)).unwrap_or_else(|| panic!("{} is not on its sheet", n.get().id));
            assert!(*px > 15.9, "{} has letters of {px} pixels at {size:?}", n.get().id);
            assert!(at.min.x > 0.0 && at.min.y > 0.0 && at.max.x < room.x / 2.0, "{} leaves its half of the window: {at:?}", n.get().id);
        }
    }
}

#[test]
fn names_keep_clear_of_the_plates() {
    let mut t = Table::new(WINDOW, inside);
    let mut seen = 0;
    for x in (20..1920).step_by(50) {
        for y in (20..1080).step_by(45) {
            t.view.things = vec![Thing { id: 9, what: Intro::Player { name: "Somebody Else".into(), class: ClassId::of("medic"), body: 0, level: 5, crew: false, agent: false, of: None }, at: [40.0, 40.0], head: [x as f32, y as f32], foot: [x as f32, y as f32 + 80.0], life: 1.0, effects: 0, fallen: false, cast: None }];
            t.turn(vec![]);
            let Some(at) = t.written.iter().find(|w| w.2 == "Somebody Else").map(|w| w.1) else { continue };
            seen += 1;
            for (name, r) in t.ui.hot().iter().filter(|h| !h.0.starts_with("keys")) { assert!(!r.shrink(1.0).intersects(at), "{name} at {r:?} covers a name at {at:?}") }
        }
    }
    assert!(seen > 500, "only {seen} names were shown");
}

#[test]
fn a_door_without_a_line_says_so_and_takes_no_name() {
    let why = "This program and the server are of different days. Get the new one.";
    let mut t = Table::new(WINDOW, || View { stage: Stage::Title, link: Link::On, ..View::default() });
    for lost in [true, false] {
        t.view.link = if lost { Link::Lost(why.into()) } else { Link::On };
        t.ui = Interface::new(&t.ctx);
        for _ in 0..3 { t.turn(vec![]) }
        t.click("title/account");
        t.write("marrow");
        t.click("title/pass");
        t.write("long enough");
        t.click("title/go");
        t.click("title/pass");
        t.key(egui::Key::Enter);
        if lost { assert_eq!(t.told, []); assert!(t.written.iter().any(|w| w.2 == why && w.1.max.y < 800.0), "nothing beside the button") } else { assert_eq!(t.told.len(), 1) }
    }
}

#[test]
fn the_line_of_keys_names_what_the_key_does() {
    let mut t = Table::new(WINDOW, inside);
    let says = |t: &Table, s: &str| t.written.iter().any(|w| w.2 == s);
    t.view.note = NoteId::all().next();
    t.turn(vec![]);
    assert!(says(&t, "Read"));
    t.view.place = Some("Fill the can".into());
    t.turn(vec![]);
    assert!(says(&t, "Fill the can") && !says(&t, "Read"));
    t.view.things.push(Thing { id: 9, what: Intro::Player { name: "Osk".into(), class: ClassId::of("medic"), body: 0, level: 5, crew: true, agent: false, of: None }, at: [41.0, 40.0], head: [900.0, 500.0], foot: [900.0, 580.0], life: 0.0, effects: 0, fallen: true, cast: None });
    t.view.near = Some(9);
    t.turn(vec![]);
    assert!(says(&t, "Get Osk up") && !says(&t, "Fill the can"));
    // It names what the key takes, not what lies nearest.
    (t.view.place, t.view.note) = (None, None);
    let ines = rules::content::NpcId::of("ines");
    t.view.things.push(Thing { id: 10, what: Intro::Npc { npc: ines }, at: [42.5, 40.0], life: 1.0, fallen: false, ..t.view.things[0].clone() });
    t.view.near = Some(10);
    t.turn(vec![]);
    assert!(says(&t, "Talk to Ines Calder"));
}

#[test]
fn the_ground_of_the_plan_leads_a_click_to_its_place() {
    let mut t = Table::new(WINDOW, inside);
    t.ui.open(Panel::Chart);
    t.turn(vec![]);
    t.click("Chart/tabs/1");
    let ground = t.ui.hot().iter().find(|h| h.0 == "Chart/ground").expect("the ground").1;
    let (w, h) = t.view.map.as_ref().map(|m| (m.w as f32, m.h as f32)).unwrap();
    let scale = ground.width() / (w + h);
    // `x` runs to the lower right and `y` to the lower left, from the upper corner.
    let at = |x: f32, y: f32| ground.center() + vec2((x - w / 2.0) - (y - h / 2.0), ((x - w / 2.0) + (y - h / 2.0)) / 2.0) * scale;
    let mut walked = vec![];
    for (x, y) in [(40.0, 40.0), (52.0, 47.0)] {
        t.point(at(x, y));
        for pressed in [true, false] { t.turn(vec![Event::PointerButton { pos: at(x, y), button: egui::PointerButton::Primary, pressed, modifiers: Default::default() }]); walked.append(&mut t.walks) }
    }
    assert!(walked.iter().any(|q| rules::dist(q[0], q[1], 40.0, 40.0) < 1.0) || walked.iter().any(|q| rules::dist(q[0], q[1], 52.0, 47.0) < 1.0), "{walked:?}");
}

#[test]
fn what_is_told_stands_longer_than_the_errand() {
    let mut t = Table::new(WINDOW, inside);
    let (told, quest) = ("The can holds four cups.", QuestId::of("p1_lift"));
    let errand = quest.get().steps[1].text.clone();
    t.view.me.as_mut().unwrap().quests.insert(quest, Progress::On { step: 1, count: 0 });
    let now = t.time;
    for text in [told, &errand] { t.view.note(text.into(), Tone::Quest, now) }
    let mut stands = |after: f64| { t.time = now + after; t.turn(vec![]); [told, &errand].map(|x| t.written.iter().any(|w| w.2 == x)) };
    assert_eq!([stands(1.0), stands(9.0), stands(30.0)], [[true, true], [true, false], [true, false]]);
    // Whoever has read it and walks on is done with it.
    t.view.at = [44.0, 40.0];
    let mut stands = |after: f64| { t.time = now + after; t.turn(vec![]); t.written.iter().any(|w| w.2 == told) };
    stands(31.0);
    assert!(!stands(33.0));
}

#[test]
fn the_plan_of_a_place_shows_on_the_way_there() {
    let map = inside().map;
    let gate = map.as_ref().unwrap().portals.iter().map(|p| if p.label.is_empty() { p.to.get().name.clone() } else { p.label.clone() }).next().expect("a way out");
    for there in [false, true] {
        let t = Table::new(WINDOW, || View { stage: Stage::Loading, loading: Loading { map: Some(MapId::of("halfway")), done: 0.4, what: String::new() }, map: map.clone().filter(|_| there), ..inside() });
        assert_eq!(t.written.iter().any(|w| w.2 == gate), there, "{gate}");
    }
}

/// A window on its side, one that stands, and a phone.
const ODD: [Vec2; 3] = [vec2(1000.0, 500.0), vec2(820.0, 1180.0), vec2(844.0, 390.0)];

#[test]
fn every_button_can_be_reached_in_odd_windows() {
    for size in ODD {
        let t = Table::new(size, inside);
        let room = Rect::from_min_size(Pos2::ZERO, size / t.ctx.zoom_factor());
        let named = |n: &str| t.ui.hot().iter().filter(|h| h.0.starts_with(n)).map(|h| h.1).collect::<Vec<_>>();
        let (buttons, map) = (named("buttons/"), named("small map/ground"));
        assert_eq!((buttons.len(), map.len()), (9, 1), "{size:?}");
        let ball = if room.height() < 500.0 { 122.0 } else { 182.0 };
        let dial = Rect::from_min_max(room.max - Vec2::splat(ball), room.max);
        for b in buttons { assert!(room.contains_rect(b) && !b.intersects(dial) && !b.intersects(map[0]), "{b:?} at {size:?}") }
    }
}

#[test]
fn a_panel_keeps_its_controls_inside_in_odd_windows() {
    for size in ODD {
        for p in PANELS {
            let mut t = Table::new(size, inside);
            t.ui.open(p);
            for _ in 0..3 { t.turn(vec![]) }
            let low = size.y / t.ctx.zoom_factor();
            for (name, at) in t.ui.hot().iter().filter(|h| h.0.starts_with(&format!("{p:?}/"))) { assert!(at.bottom() <= low, "{name} at {at:?} in {size:?}") }
        }
    }
}

#[test]
fn fingers_get_no_keys() {
    let mut t = Table::new(vec2(844.0, 390.0), inside);
    assert!(t.written.iter().any(|w| w.2 == "Enter"));
    t.turn(vec![Event::Touch { device_id: egui::TouchDeviceId(1), id: egui::TouchId(1), phase: egui::TouchPhase::Start, pos: pos2(300.0, 200.0), force: None }]);
    t.turn(vec![]);
    assert!(!t.written.iter().any(|w| w.2 == "Enter" || w.2 == "Walk"));
    for name in ["keys/map", "keys/roll"] { assert!(t.ui.hot().iter().any(|h| h.0 == name && h.1.height() > 40.0), "{name}") }
    t.click("keys/roll");
    assert!(t.pressed.contains(&Action::Roll));
    t.view.settings.hints = false;
    t.turn(vec![]);
    assert!(t.has("keys/roll"));
}

#[test]
fn nothing_lies_on_a_control_before_the_game_in_odd_windows() {
    for size in ODD {
        let three = || View { can_quit: true, ..door(vec![one("Marrow", "warden", false), one("Teasel", "operator", false), one("Osk", "burner", false), one("Bolt", "porter", true)]) };
        let own = |n: usize, loose| { let mut v = View { alone: Some(Alone { back: true, loose, before: true, unread: 2, ..Alone::default() }), ..three() }; v.people.truncate(n); v };
        for (view, all) in [(three(), "people/"), (View { can_quit: true, ..door(vec![]) }, "make/"), (own(3, true), "people/"), (own(1, false), "people/"), (own(0, true), "make/"), (View { can_alone: true, can_quit: true, stage: Stage::Title, ..door(vec![]) }, "title/")] {
            let t = Table::new(size, || view);
            let room = Rect::from_min_size(Pos2::ZERO, size / t.ctx.zoom_factor());
            let hot: Vec<_> = t.ui.hot().iter().filter(|h| h.0.starts_with(all)).collect();
            assert!(hot.len() > 8, "{hot:?}");
            for (i, a) in hot.iter().enumerate() {
                assert!(room.contains_rect(a.1), "{a:?} at {size:?}");
                for b in &hot[i + 1..] { assert!(!a.1.shrink(1.0).intersects(b.1), "{a:?} and {b:?} at {size:?}") }
            }
        }
    }
}

#[test]
fn a_thin_window_holds_the_front_door_of_a_game_alone() {
    for size in [vec2(500.0, 900.0), vec2(390.0, 844.0), vec2(600.0, 640.0), vec2(1024.0, 768.0), vec2(2560.0, 1440.0)] {
        for (n, before, unread) in [(0, false, 0), (0, true, 2), (1, false, 0), (1, true, 1), (3, false, 0), (3, true, 2)] {
            let mut people = vec![one("Marrow", "warden", false), one("Teasel", "operator", false), one("Osk", "burner", false)];
            people.truncate(n);
            let t = Table::new(size, || View { alone: Some(Alone { back: true, before, unread, ..Alone::default() }), ..door(people) });
            assert_eq!(t.ui.hot().iter().any(|h| h.0.ends_with("/before")), before);
            let room = Rect::from_min_size(Pos2::ZERO, size / t.ctx.zoom_factor());
            let hot = t.ui.hot();
            for (i, a) in hot.iter().enumerate() {
                assert!(room.contains_rect(a.1), "{a:?} at {size:?}");
                for b in &hot[i + 1..] { assert!(!a.1.shrink(1.0).intersects(b.1), "{a:?} and {b:?} at {size:?}") }
                // Words of one thing lie on no other. A button and a card hold their own, and a list hides what lies outside of it.
                for w in t.written.iter().filter(|w| n > 0 && !a.1.expand(8.0).contains_rect(w.1)) { assert!(!a.1.shrink(4.0).intersects(w.1.shrink(4.0)), "{} on {a:?} at {size:?}", w.2) }
            }
        }
    }
}

#[test]
fn alone_nothing_speaks_of_a_server_or_of_others() {
    let alone = |v: View| View { alone: Some(Alone { back: false, ..Alone::default() }), ..v };
    let one = || vec![one("Marrow", "warden", false)];
    let mut said = vec![];
    for (view, open) in [(door(vec![]), None), (door(one()), None), (inside(), None), (View { now: Now { down: Some(9.0), ..Now::default() }, ..inside() }, None)].into_iter().chain([Panel::Help, Panel::Menu, Panel::Settings].map(|p| (inside(), Some(p)))) {
        let mut t = Table::new(WINDOW, || alone(view));
        if let Some(p) = open { t.ui.open(p); t.turn(vec![]); t.turn(vec![]) }
        if open == Some(Panel::Settings) { t.click("Settings/tabs/2") }
        said.extend(t.written.iter().map(|w| w.2.clone()));
        assert!(!t.has("buttons/Crew") && !t.has("chat/talk"));
        for key in [egui::Key::Enter, egui::Key::P] { if t.view.stage == Stage::Play { t.key(key) } }
        assert!(!t.ui.hot().iter().any(|h| h.0.starts_with("Crew/") || h.0.starts_with("chat/")));
    }
    let mut t = Table::new(WINDOW, || alone(door(vec![])));
    for class in ["warden", "breaker", "outrider", "operator", "burner", "medic"] { t.click(&format!("make/class/{class}")); said.extend(t.written.iter().map(|w| w.2.clone())) }
    assert!(said.len() > 200);
    for s in said { assert!(!s.contains("Password")); for word in ["server", "account", "agent", "sign in", "sign out", "crew", "anyone can", "others", "hands of", "people in the world", "friend", "everyone who"] { assert!(!s.to_lowercase().contains(word), "{s}") } }
}

#[test]
fn alone_the_stalls_sell_and_ask_for_nothing() {
    let mut t = Table::new(WINDOW, || View { alone: Some(Alone::default()), opened: 1, open: Some(Open::Desk { desk: Desk::Stalls, npc: None }), ..inside() });
    assert!(!t.has("Stalls/tabs/2") && !t.written.iter().any(|w| w.2 == "Asked for"));
    t.click("Stalls/tabs/1");
    t.turn(vec![]);
    assert!(!t.has("Stalls/wanted") && t.has("Bag/bag/0"));
    t.click("Bag/bag/0");
    t.turn(vec![]);
    t.told.clear();
    t.click("Stalls/place");
    assert!(matches!(t.told[..], [Up::Stalls(Market::Offer { .. })]), "{:?}", t.told);
}

#[test]
fn a_file_takes_the_place_of_a_game_only_after_a_question() {
    let mut t = Table::new(WINDOW, || View { alone: Some(Alone::default()), ..door(vec![one("Marrow", "warden", false)]) });
    t.click("people/open file");
    t.click("people/save file");
    assert_eq!(std::mem::take(&mut t.kept), [Keep::Open, Keep::Save]);
    t.view.alone.as_mut().unwrap().brought = Some(Brought { name: "ermo.json".into(), people: vec![one("Teasel", "medic", false)], unread: 0 });
    t.turn(vec![]);
    t.turn(vec![]);
    for name in ["Teasel, level 4", "Marrow, level 4", "ermo.json"] { assert!(t.written.iter().any(|w| w.2 == name), "{name}") }
    // What lies under the question cannot be pressed.
    t.click("people/enter");
    assert_eq!(t.told, []);
    t.click("ask/keep");
    t.click("ask/open it");
    assert_eq!(t.kept, [Keep::Take(false), Keep::Take(true)]);
}

#[test]
fn a_game_that_stopped_the_page_is_tried_again_only_by_a_click() {
    let mut t = Table::new(WINDOW, || View { alone: Some(Alone { door: Door::Stopped, before: true, ..Alone::default() }), ..door(vec![]) });
    for name in ["again", "before", "save file", "open file", "start over"] { t.click(&format!("door/{name}")) }
    assert_eq!(t.kept, [Keep::Again, Keep::Before, Keep::Save, Keep::Open]);
    t.click("door/yes");
    assert_eq!(t.kept.last(), Some(&Keep::Anew));
    // The game from before comes back only after a question, too.
    t.view.alone.as_mut().unwrap().brought = Some(Brought { name: String::new(), people: vec![one("Teasel", "medic", false)], unread: 1 });
    t.turn(vec![]);
    t.turn(vec![]);
    for name in ["The game from before", "Teasel, level 4; 1 that cannot be read", "A game that cannot be read"] { assert!(t.written.iter().any(|w| w.2 == name), "{name}") }
    t.click("ask/open it");
    assert_eq!(t.kept.last(), Some(&Keep::Take(true)));
    // Another door has nothing to try again.
    let t = Table::new(WINDOW, || View { alone: Some(Alone { door: Door::Unread("It is damaged".into()), ..Alone::default() }), ..door(vec![]) });
    assert!(t.has("door/start over") && !t.has("door/again") && !t.has("door/before"));
}

#[test]
fn a_shop_leaves_its_buttons_free_beside_the_bag() {
    rules::content();
    let seller = rules::content::NpcId::all().find(|n| !n.get().sells.is_empty());
    for size in ODD {
        let t = Table::new(size, || View { opened: 1, open: Some(Open::Desk { desk: Desk::Shop, npc: seller }), ..inside() });
        let bag = t.ui.hot().iter().filter(|h| h.0.starts_with("Bag/")).map(|h| h.1.left()).fold(f32::MAX, f32::min);
        let shop: Vec<_> = t.ui.hot().iter().filter(|h| h.0.starts_with("Shop/") && h.0 != "Shop/handle").collect();
        assert!(bag < 2000.0 && shop.len() > 2, "{shop:?}");
        for (name, at) in shop { assert!(at.right() < bag, "{name} at {at:?} in {size:?}") }
    }
}

#[test]
fn going_down_shuts_what_is_open_and_the_way_back_lies_free() {
    for size in [WINDOW, ODD[0], ODD[1], ODD[2]] {
        let mut t = Table::new(size, || View { opened: 1, open: Some(Open::Desk { desk: Desk::Stash, npc: None }), ..inside() });
        assert!(t.has("Bag/close") && t.has("Stash/close"));
        t.view.now.down = Some(16.0);
        for _ in 0..2 { t.turn(vec![]) }
        assert!(!t.has("Bag/close") && !t.has("Stash/close"));
        assert_eq!(t.told, [Up::Close]);
        t.click("fallen/give up");
        assert_eq!(t.told, [Up::Close, Up::GiveUp]);
    }
}

#[test]
fn large_words_stand_where_no_panel_lies() {
    for (size, open) in [(WINDOW, vec![Panel::Journal, Panel::Bag]), (WINDOW, vec![Panel::Help]), (vec2(1280.0, 720.0), vec![Panel::Trades]), (ODD[0], vec![Panel::Character])] {
        let mut t = Table::new(size, inside);
        for p in &open { t.ui.open(*p) }
        t.turn(vec![]);
        let now = t.time;
        t.view.banner("Somewhere With a Name".into(), String::new(), Tone::Good, now);
        for _ in 0..8 { t.turn(vec![]) }
        let at = t.written.iter().find(|w| w.2.eq_ignore_ascii_case("Somewhere With a Name")).unwrap_or_else(|| panic!("no words beside {open:?} at {size:?}")).1;
        for (name, r) in t.ui.hot().iter().filter(|h| open.iter().any(|p| h.0.starts_with(&format!("{p:?}/")))) { assert!(!r.intersects(at), "{name} at {r:?} lies on {at:?}, {size:?}") }
    }
}

#[test]
fn a_second_banner_waits_for_the_first() {
    let mut t = Table::new(WINDOW, inside);
    let now = t.time;
    for title in ["Parts List", "Level 5"] { t.view.banner(title.into(), String::new(), Tone::Good, now) }
    let mut says = |after: f64| { t.time = now + after; t.turn(vec![]); ["PARTS LIST", "LEVEL 5"].map(|x| t.written.iter().any(|w| w.2 == x)) };
    assert_eq!([says(1.0), says(4.0), says(9.0)], [[true, false], [false, true], [false, false]]);
}

#[test]
fn the_wheel_turns_the_list_first_and_then_the_panel() {
    let mut t = Table::new(ODD[2], || View { opened: 1, open: Some(Open::Desk { desk: Desk::Exchange, npc: None }), ..inside() });
    t.view.rates = ItemId::all().take(30).map(|i| Rate { item: i, stock: 9, buy: 3, sell: 2, trend: 0.0 }).collect();
    for _ in 0..3 { t.turn(vec![]) }
    let top = |t: &Table, n: &str| t.ui.hot().iter().find(|h| h.0 == n).map(|h| h.1.top());
    let first = format!("Exchange/row/{}", t.view.rates.iter().map(|r| r.item.get()).min_by_key(|i| i.name.clone()).unwrap().id);
    let at = t.ui.hot().iter().find(|h| h.0 == first).expect("a good").1.center() + vec2(0.0, 30.0);
    t.point(at);
    let search = top(&t, "Exchange/search");
    let turn = |t: &mut Table, by: f32| for _ in 0..6 { t.turn(vec![Event::MouseWheel { unit: egui::MouseWheelUnit::Point, delta: vec2(0.0, by), phase: egui::TouchPhase::Move, source: egui::MouseWheelSource::Unknown, modifiers: Default::default() }]) };
    turn(&mut t, -20.0);
    assert_eq!(top(&t, "Exchange/search"), search, "the panel moved with its list");
    assert_ne!(top(&t, &first), Some(at.y - 46.5));
    for _ in 0..12 { turn(&mut t, -200.0) }
    assert_ne!(top(&t, "Exchange/search"), search, "the panel stays when the list has ended");
}

#[test]
fn every_answer_of_a_long_talk_is_in_view() {
    let (npc, page) = NpcId::all().flat_map(|n| n.get().talk.iter().map(move |p| (n, p))).max_by_key(|(_, p)| p.answers.len()).unwrap();
    for size in [WINDOW, vec2(1280.0, 720.0)] {
        let mut t = Table::new(size, || View { opened: 1, open: Some(Open::Talk { npc, says: page.says.clone(), answers: page.answers.iter().take(8).map(|a| a.text.clone()).collect(), more: false }), ..inside() });
        t.turn(vec![]);
        let hot = t.ui.hot();
        let low = hot.iter().filter(|h| h.0.starts_with("Talk/answer/")).map(|h| h.1.bottom()).fold(0.0, f32::max);
        assert_eq!(hot.iter().filter(|h| h.0.starts_with("Talk/answer/")).count(), 8, "{size:?} {hot:?} {page:?}");
        assert!(low < size.y / t.ctx.zoom_factor() - 140.0, "an answer ends at {low} in {size:?}");
        t.click("Talk/answer/7");
        assert_eq!(t.told, [Up::Answer { answer: 7 }]);
    }
}

#[test]
fn everybody_has_one_number_that_grows() {
    let mut v = View { id: 1, ..View::default() };
    let blow = |v: &mut View, who, by, amount, crit, now| v.hear(&Down::News(vec![News::Hit { who, by: Some(by), amount, kind: DamageKind::Fire, crit, stopped: false }]), now);
    let hit = |v: &mut View, who, amount, crit, now| blow(v, who, 1, amount, crit, now);
    let all = |v: &View| v.floats.iter().map(|f| (f.what.who, f.what.amount, f.what.crit)).collect::<Vec<_>>();
    for n in 0..4 { hit(&mut v, 7, 2, false, 10.0 + 0.3 * f64::from(n)) }
    blow(&mut v, 7, 2, 50, true, 10.95);
    assert_eq!(all(&v), [(7, 8, false)], "somebody else's blow is left out");
    hit(&mut v, 7, 30, true, 11.0);
    assert_eq!(all(&v), [(7, 38, true)]);
    blow(&mut v, 9, 2, 50, true, 11.0);
    blow(&mut v, 9, 3, 5, false, 11.2);
    assert_eq!(all(&v)[1], (9, 55, false), "the large number is for one's own");
    v.floats.remove(1);
    hit(&mut v, 8, 2, false, 11.0);
    hit(&mut v, 7, 2, false, 12.0);
    for n in 0..2 { hit(&mut v, 1, 3, false, 12.0 + 0.1 * f64::from(n)) }
    assert_eq!(all(&v), [(8, 2, false), (7, 2, false), (1, 6, false)]);
    assert_eq!(v.hurt, Some(12.1));
    hit(&mut v, 1, -20, false, 13.0);
    assert_eq!(v.hurt, Some(12.1), "healing is no blow");
}

#[test]
fn every_answer_of_every_page_is_in_view() {
    for (size, high) in [(vec2(1280.0, 720.0), 1.0), (vec2(1920.0, 1080.0), 1.0)] {
        let mut t = Table::new(size, inside);
        for n in &rules::content().npcs {
            for page in &n.talk {
                t.view.opened += 1;
                t.view.open = Some(Open::Talk { npc: NpcId::of(&n.id), says: page.says.clone(), answers: page.answers.iter().map(|a| a.text.clone()).collect(), more: false });
                t.turn(vec![]);
                let floor = size.y / t.ctx.pixels_per_point() - 124.0;
                for i in 0..page.answers.len() {
                    let at = t.ui.hot().iter().find(|h| h.0 == format!("Talk/answer/{i}")).unwrap_or_else(|| panic!("{}/{}: no answer {i}", n.id, page.id)).1;
                    assert!(at.height() > 25.0 && at.bottom() <= floor + high, "{}/{} at {size:?}: answer {i} ends at {} of {floor}", n.id, page.id, at.bottom());
                }
            }
        }
    }
}

#[test]
fn the_menu_goes_when_one_walks_off() {
    let mut t = Table::new(WINDOW, inside);
    t.ui.open(Panel::Menu);
    t.turn(vec![]);
    assert!(t.ui.hot().iter().any(|h| h.0.starts_with("Menu/")));
    t.view.at = [44.0, 40.0];
    t.turn(vec![]);
    t.turn(vec![]);
    assert!(!t.ui.hot().iter().any(|h| h.0.starts_with("Menu/")));
}

#[test]
fn quest_lines_give_way_to_loot_and_a_done_quest_to_the_next() {
    let mut t = Table::new(WINDOW, inside);
    let story: Vec<_> = rules::content::QuestId::all().filter(|q| q.get().act != "work" && !q.get().steps.is_empty()).take(2).collect();
    let me = t.view.me.as_mut().unwrap();
    me.quests.insert(story[0], rules::person::Progress::Done { at: 0 });
    me.quests.insert(story[1], rules::person::Progress::On { step: 0, count: 0 });
    me.follows = Some(story[0]);
    t.turn(vec![]);
    t.turn(vec![]);
    let line = t.ui.hot().iter().find(|h| h.0 == "tracker/open").expect("the next quest stands on the screen").1;
    let at = (line.center().to_vec2() * t.ctx.pixels_per_point()).to_pos2();
    t.point(line.center());
    assert!(t.ui.holds_pointer(&t.ctx));
    t.view.things.push(Thing { id: 9, what: Intro::Loot { item: None, quality: rules::content::Quality::Plain, name: "cells".into(), count: 1, cells: 155 }, at: [41.0, 40.0], head: [at.x, at.y - 20.0], foot: [at.x, at.y], life: 1.0, effects: 0, fallen: false, cast: None });
    t.point(line.center());
    assert!(!t.has("tracker/open") && !t.ui.holds_pointer(&t.ctx));
}

#[test]
fn an_act_ends_with_a_card_and_the_hint_names_who_carries_on() {
    let mut t = Table::new(WINDOW, inside);
    let me = t.view.me.as_mut().unwrap();
    me.level = 12;
    for q in QuestId::all().filter(|q| ["prologue", "one"].contains(&q.get().act.as_str()) && q.get().id != "a1_minutes") { me.quests.insert(q, Progress::Done { at: 0 }); }
    let (now, last) = (t.time, QuestId::of("a1_minutes"));
    t.view.hear(&rules::wire::Down::News(vec![rules::wire::News::Quest { quest: last, done: true }]), now);
    let titles: Vec<&str> = t.view.banners.iter().map(|b| b.what.title.as_str()).collect();
    assert_eq!(titles, ["Forty Thousand of What", "I. Eleven Seconds"]);
    assert!(t.view.banners[1].what.under.contains("II. Cold Chain"));
    t.view.me.as_mut().unwrap().quests.insert(last, Progress::Done { at: 0 });
    t.turn(vec![]);
    t.turn(vec![]);
    let said: Vec<&str> = t.written.iter().map(|w| w.2.as_str()).filter(|w| w.contains("asks for you")).collect();
    assert!(!said.is_empty() && said.iter().all(|w| *w == "Corrie Pell asks for you"), "{said:?}");
}

#[test]
fn what_is_picked_up_keeps_its_whole_name() {
    let mut t = Table::new(WINDOW, inside);
    let item = ItemId::of("pocket_radio");
    t.view.things.push(Thing { id: 9, what: Intro::Loot { item: Some(item), quality: rules::content::Quality::Named, name: "Annotated pocket radio".into(), count: 1, cells: 0 }, at: [41.0, 40.0], head: [900.0, 500.0], foot: [900.0, 520.0], life: 1.0, effects: 0, fallen: false, cast: None });
    let (now, me) = (t.time, t.view.id);
    t.view.hear(&rules::wire::Down::News(vec![rules::wire::News::Took { who: me, item: Some(item), count: 1, cells: 0 }]), now);
    assert!(t.view.log.iter().any(|l| l.what.text == "Annotated pocket radio"), "{:?}", t.view.log);
}

#[test]
fn an_accent_in_the_middle_of_a_name_takes_no_letter_away() {
    let mut t = Table::new(WINDOW, || View { stage: Stage::People, link: Link::On, ..View::default() });
    let ime = |t: &mut Table, e: egui::ImeEvent| { t.turn(vec![Event::Ime(e)]); t.turn(vec![]) };
    t.click("make/name");
    t.write("Joo~ Luis");
    for _ in 0..6 { t.key(egui::Key::ArrowLeft) }
    for (bare, whole) in [("~", "\u{e3}"), ("\u{b4}", "\u{e9}")] {
        ime(&mut t, egui::ImeEvent::Preedit { text: bare.into(), active_range_chars: None });
        ime(&mut t, egui::ImeEvent::Commit(whole.into()));
    }
    t.told.clear();
    t.click("make/go");
    assert!(matches!(&t.told[..], [Up::Make { name, .. }] if name == "Jo\u{e3}\u{e9}o Luis"), "{:?}", t.told);
}

#[test]
fn skills_rest_at_a_desk() {
    let at = Table::new(WINDOW, || View { opened: 1, open: Some(Open::Desk { desk: Desk::Exchange, npc: None }), ..inside() });
    assert!(at.ui.deals());
    assert!(!Table::new(WINDOW, inside).ui.deals());
}

#[test]
fn a_drumming_finger_casts_nothing_after_a_talk() {
    let mut t = Table::new(WINDOW, || View { opened: 1, open: Some(Open::Desk { desk: Desk::Exchange, npc: None }), ..inside() });
    t.ui.close_all();
    t.view.open = None;
    for n in 0..16 { if n % 8 == 7 { t.key(egui::Key::Num2) } else { t.turn(vec![]) } }
    assert!(t.ui.deals(), "0.9 s after the end, 0.05 s after a press");
    for _ in 0..12 { t.turn(vec![]) }
    assert!(!t.ui.deals());
    t.key(egui::Key::Num2);
    assert!(!t.ui.deals(), "a press begins no rest");
}

#[test]
fn a_finger_strikes_once_and_when_it_goes_down() {
    let mut t = Table::new(vec2(1000.0, 500.0), || { let mut v = inside(); v.me.as_mut().unwrap().bar[1] = Some(rules::content::SkillId::all().next().unwrap()); v });
    let touch = |phase, pos| Event::Touch { device_id: egui::TouchDeviceId(0), id: egui::TouchId(1), phase, pos, force: None };
    let press = |pos, pressed| Event::PointerButton { pos, button: egui::PointerButton::Primary, pressed, modifiers: Default::default() };
    t.turn(vec![touch(egui::TouchPhase::Start, pos2(500.0, 200.0))]);
    t.turn(vec![touch(egui::TouchPhase::End, pos2(500.0, 200.0))]);
    let at = t.ui.hot().iter().find(|h| h.0 == "bar/bar/1").unwrap_or_else(|| panic!("{:?}", t.ui.hot())).1.center();
    t.turn(vec![touch(egui::TouchPhase::Start, at), Event::PointerMoved(at), press(at, true)]);
    assert_eq!(t.pressed, [Action::Skill(1)]);
    t.turn(vec![]);
    t.turn(vec![touch(egui::TouchPhase::End, at), press(at, false), Event::PointerGone]);
    t.turn(vec![]);
    assert_eq!(t.pressed, [Action::Skill(1)]);
}

#[test]
fn a_person_goes_only_when_the_name_is_typed() {
    for size in [WINDOW, ODD[0], ODD[1], ODD[2]] {
        let mut t = Table::new(size, house);
        t.click("people/forget");
        t.click("people/name");
        t.write("Marro");
        t.click("people/forget now");
        assert_eq!(t.told, []);
        t.click("people/name");
        t.write("w");
        t.key(egui::Key::Enter);
        assert_eq!(t.told, []);
        t.click("people/forget now");
        assert_eq!(t.told, [Up::Forget { name: "Marrow".into() }]);
    }
}

#[test]
fn somebody_without_an_errand_is_told_who_has_one() {
    let mut t = Table::new(WINDOW, inside);
    t.click("news/work");
    assert!(t.has("Chart/ground"), "the plan shows where they stand");
    t.ui.close_all();
    let q = QuestId::of("p1_lift");
    t.view.me.as_mut().unwrap().quests.insert(q, Progress::On { step: 0, count: 0 });
    t.turn(vec![]);
    assert!(!t.has("news/work"));
}

#[test]
fn side_work_does_not_hide_who_carries_the_story_on() {
    let mut t = Table::new(WINDOW, inside);
    let work = QuestId::all().find(|q| q.get().act == "work" && !q.get().steps.is_empty()).unwrap();
    let me = t.view.me.as_mut().unwrap();
    me.quests.insert(work, Progress::On { step: 0, count: 0 });
    me.follows = Some(work);
    t.turn(vec![]);
    assert!(t.has("news/work") && t.has("tracker/open"));
}

#[test]
fn no_note_leaves_an_odd_window() {
    rules::content();
    for size in ODD {
        for n in NoteId::all() {
            let mut t = Table::new(size, || reads(n));
            for _ in 0..12 { t.turn(vec![]) }
            let room = size / t.ctx.pixels_per_point();
            let close = t.ui.hot().iter().find(|h| h.0 == "Note/close").expect("a way to put it down").1;
            assert!(close.max.y < room.y, "{} is too long for {size:?}: it ends at {} of {}", n.get().id, close.max.y, room.y);
            let bare = |s: &str| s.split_whitespace().collect::<String>().to_uppercase();
            let Some((px, at, _)) = t.written.iter().find(|w| bare(&w.2) == bare(&n.get().text)) else { continue };
            assert!(*px > 12.9 && at.min.x > 0.0 && at.min.y > 0.0 && at.max.x < room.x, "{} at {size:?}: {px} pixels, {at:?}", n.get().id);
        }
    }
}

#[test]
fn the_slot_shows_what_the_key_takes() {
    let mut t = Table::new(WINDOW, inside);
    let give = |id: &str, count: u16| Some(Stack::new(ItemId::of(id), count));
    let mut me = t.view.me.as_deref().unwrap().clone();
    let food = ItemId::all().find(|i| i.get().effect.as_ref().is_some_and(|u| u.gives.iter().any(|g| g.effect == Effect::Fed) && u.life > 0.0)).unwrap();
    me.bag = vec![give("bandage", 7), Some(Stack::new(food, 3))];
    t.view.me = Some(Box::new(me.clone()));
    let first = remedy(&me, &t.view.rests, true, t.time).unwrap();
    assert_eq!(first.1, 0.0);
    let taken = me.bag[first.0].as_mut().unwrap();
    taken.count -= 1;
    t.view.hear(&Down::Me(Box::new(me.clone())), t.time);
    let next = remedy(&me, &t.view.rests, true, t.time).unwrap();
    assert!(next.0 != first.0 && next.1 == 0.0, "the other sort is ready");
}

#[test]
fn a_find_for_an_errand_is_counted() {
    let mut t = Table::new(WINDOW, inside);
    let mut me = t.view.me.as_deref().unwrap().clone();
    let (q, item, of) = QuestId::all().find_map(|q| if let Some(Goal::Hold(i, n)) = q.get().steps.first().map(|s| &s.goal) && *n > 1 { Some((q, *i, *n)) } else { None }).unwrap();
    me.bag.retain(|s| s.as_ref().is_none_or(|s| s.item != item));
    me.quests.insert(q, Progress::On { step: 0, count: 0 });
    t.view.me = Some(Box::new(me.clone()));
    let who = t.view.id;
    t.view.hear(&Down::News(vec![News::Took { who, item: Some(item), count: 1, cells: 0 }]), t.time);
    me.bag.push(Some(Stack::new(item, 1)));
    t.view.hear(&Down::Me(Box::new(me)), t.time + 0.1);
    let name = &item.get().name;
    assert_eq!(t.view.log.iter().filter(|l| l.what.text.starts_with(name.as_str()) && l.age(t.time) < 1.0).map(|l| l.what.text.clone()).collect::<Vec<_>>(), [format!("{name}, 1 of {of}")]);
}

#[test]
fn what_is_said_keeps_clear_of_the_plates() {
    for size in [WINDOW, vec2(844.0, 390.0), vec2(820.0, 1180.0)] {
        for (x, y) in [(0.7, 0.2), (0.5, 0.1), (0.1, 0.3), (0.95, 0.5)] {
            let mut t = Table::new(size, inside);
            t.view.things = vec![Thing { id: 9, what: Intro::Player { name: "Somebody Else".into(), class: ClassId::of("medic"), body: 0, level: 5, crew: false, agent: false, of: None }, at: [40.0, 40.0], head: [size.x * x, size.y * y], foot: [size.x * x, size.y * y + 60.0], life: 1.0, effects: 0, fallen: false, cast: None }];
            t.view.bubble(9, "Behind the wall, now. It counts to three before it lands.".into(), 1.1);
            for _ in 0..8 { t.turn(vec![]) }
            let at = t.written.iter().find(|w| w.2.starts_with("Behind the wall")).expect("words").1;
            for (name, r) in t.ui.hot().iter().filter(|h| !h.0.starts_with("keys")) { assert!(!r.shrink(1.0).intersects(at), "{name} at {r:?} covers what is said at {at:?} in {size:?}") }
        }
    }
}

#[test]
fn the_map_knows_where_dropped_things_lie() {
    let mut t = Table::new(WINDOW, inside);
    let halfway = MapId::of("halfway");
    let frame = |x: f32, down: Option<f32>| Down::Frame(rules::wire::Frame { me: Now { x, y: 30.0, down, ..Now::default() }, ..Default::default() });
    t.view.hear(&frame(20.0, Some(20.0)), t.time);
    t.view.hear(&frame(60.0, None), t.time);
    assert!(t.view.grave(t.time).is_none(), "nothing was dropped yet");
    t.view.hear(&Down::Note { text: "What you dropped is still out there.".into(), kind: Tone::Bad }, t.time);
    assert_eq!(t.view.grave(t.time), Some((halfway, [20.0, 30.0])));
    assert!(t.view.grave(t.time + 1300.0).is_none());
    t.view.hear(&frame(21.0, None), t.time);
    assert!(t.view.grave(t.time).is_none(), "one stands on it");
}

#[test]
fn a_phone_brings_the_row_of_buttons_out_when_asked() {
    let mut t = Table::new(vec2(844.0, 390.0), inside);
    t.turn(vec![Event::Touch { device_id: egui::TouchDeviceId(1), id: egui::TouchId(1), phase: egui::TouchPhase::Start, pos: pos2(300.0, 200.0), force: None }]);
    t.turn(vec![]);
    assert!(!t.has("buttons/Bag"));
    t.click("keys/more");
    t.turn(vec![]);
    assert!(t.has("buttons/Bag"));
    t.click("buttons/Bag");
    t.turn(vec![]);
    assert!(t.has("Bag/close"));
}

#[test]
fn a_refusal_is_told_once_while_it_is_on_the_screen() {
    let mut t = Table::new(WINDOW, inside);
    let count = |t: &Table| t.view.log.iter().filter(|l| l.what.text == "Safe ground.").count();
    for i in 0..5 { t.view.note("Safe ground.".into(), Tone::Bad, t.time + f64::from(i)) }
    assert_eq!(count(&t), 1);
    t.view.note("Safe ground.".into(), Tone::Bad, t.time + 30.0);
    assert_eq!(count(&t), 2);
    for i in 0..2 { t.view.note("Took 1 rag".into(), Tone::Plain, t.time + f64::from(i)) }
    assert_eq!(t.view.log.iter().filter(|l| l.what.text == "Took 1 rag").count(), 2);
}

#[test]
fn an_amount_can_be_typed_and_a_search_begins_anew() {
    let mut t = Table::new(WINDOW, || View { opened: 1, open: Some(Open::Desk { desk: Desk::Exchange, npc: None }), ..inside() });
    t.view.rates = ["rag", "bandage", "scrap_iron"].map(|i| Rate { item: ItemId::of(i), stock: 90, buy: 6, sell: 4, trend: 0.0 }).to_vec();
    for _ in 0..3 { t.turn(vec![]) }
    let write = |t: &mut Table, field: &str, words: &str| { t.click(field); t.turn(vec![]); t.turn(vec![Event::Text(words.into())]); t.turn(vec![]) };
    write(&mut t, "Exchange/count/2", "16");
    assert!(t.written.iter().any(|w| w.2.starts_with("Buy for ")) && t.written.iter().any(|w| w.2 == "16"), "{:?}", t.written);
    write(&mut t, "Exchange/search", "rag");
    assert!(!t.has("Exchange/row/bandage"));
    write(&mut t, "Exchange/count/2", "3");
    write(&mut t, "Exchange/search", "band");
    assert!(t.has("Exchange/row/bandage") && !t.has("Exchange/row/rag"));
}

#[test]
fn a_search_at_the_exchange_goes_over_all_shelves() {
    let mut t = Table::new(WINDOW, || View { opened: 1, open: Some(Open::Desk { desk: Desk::Exchange, npc: None }), ..inside() });
    t.view.rates = ["bandage", "scrap_iron"].map(|i| Rate { item: ItemId::of(i), stock: 90, buy: 6, sell: 4, trend: 0.0 }).to_vec();
    t.turn(vec![]);
    t.click("Exchange/shelves/2");
    t.turn(vec![]);
    assert!(!t.has("Exchange/row/bandage"));
    t.click("Exchange/search");
    t.write("band");
    assert!(t.has("Exchange/row/bandage"));
}

#[test]
fn one_click_in_the_bag_offers_at_ones_own_stall() {
    let desk = |n| View { opened: n, open: Some(Open::Desk { desk: Desk::Stalls, npc: None }), ..inside() };
    let mut t = Table::new(WINDOW, || desk(1));
    t.click("Stalls/tabs/2");
    t.turn(vec![]);
    assert!(t.has("Bag/bag/0"), "the bag lies beside the stall");
    t.click("Bag/bag/0");
    t.turn(vec![]);
    assert!(t.has("Stalls/price"), "{:?}", t.ui.hot().iter().map(|h| &h.0).collect::<Vec<_>>());
    // The button names what the stalls pay: they round their share of 4% down.
    t.click("Stalls/price");
    t.write("21");
    assert!(t.written.iter().any(|w| w.2 == "Sell for 182"), "{:?}", t.written.iter().filter(|w| w.2.starts_with("Sell")).collect::<Vec<_>>());
    t.ui.close_all();
    t.view.open = None;
    for _ in 0..3 { t.turn(vec![]) }
    assert!(!t.has("Bag/bag/0"));
    t.view = desk(2);
    for _ in 0..3 { t.turn(vec![]) }
    assert!(t.has("Bag/bag/0"), "and again when the stall opens on the same page");
    t.told.clear();
    for _ in 0..320 { t.turn(vec![]) }
    assert_eq!(t.told.len(), 1, "asks for news once in 16 s: {:?}", t.told);
}

#[test]
fn choosing_a_class_asks_for_no_sheet_of_the_world() {
    let ctx = egui::Context::default();
    let mut ui = Interface::new(&ctx);
    let (mut asked, mut given): (Vec<String>, usize) = (vec![], 0);
    // Pictures come only from the sixth round on.
    for i in 0..12 {
        let input = RawInput { screen_rect: Some(Rect::from_min_size(Pos2::ZERO, WINDOW)), time: Some(f64::from(i)), ..Default::default() };
        let mut out = vec![];
        ctx.run_ui(input, |root| out = ui.show(root.ctx(), &door(vec![]))).textures_delta.clear();
        asked.extend(out.into_iter().filter_map(|w| if let Wish::Fetch(path) = w { Some(path) } else { None }));
        if i > 5 { for path in &asked[given..] { ui.give(&ctx, path, std::fs::read(format!("{}/../art/{path}", env!("CARGO_MANIFEST_DIR"))).ok().as_deref()) } given = asked.len() }
    }
    assert!(asked.iter().any(|p| p.starts_with("figures/")), "{asked:?}");
    assert!(!asked.iter().any(|p| p.starts_with("people/")), "{asked:?}");
}

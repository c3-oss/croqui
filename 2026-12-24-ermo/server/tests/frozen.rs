//! Hands at work on the real Verge, at the places where some of them once stood still for good.
//! `SEEDS=20 cargo test --release -p ermo-server --test frozen -- --nocapture` tries more worlds.

use rules::content::{ClassId, ItemId, MapId, MonsterId};
use rules::person::Stack;
use rules::{Character, Map, TICKS};
use world::{Hand, Order, Plan, State, World};

const SPOTS: [[f32; 2]; 3] = [[119.0, 92.0], [140.0, 88.0], [114.0, 89.0]];
const MINUTES: u32 = 10;
/// Seconds within two meters while neither life nor the bag changes.
const LONG: u32 = 90;

#[test]
fn no_hunter_stands_still_for_long() {
    rules::content();
    let read = |id: &str| Map::read(&std::fs::read_to_string(format!("{}/../maps/out/{id}.json", env!("CARGO_MANIFEST_DIR"))).unwrap()).unwrap();
    let seeds: u64 = std::env::var("SEEDS").ok().and_then(|s| s.parse().ok()).unwrap_or(3);
    let mut stood = vec![];
    for seed in 1..=seeds {
        for spot in SPOTS {
            let verge = MapId::of("verge");
            let mut w = World::new(vec![read("halfway"), read("verge")], None, seed, 1_000);
            let mut kite = Character::new("Kite".into(), ClassId::of("lookout"), 0, verge, spot);
            (kite.level, kite.home) = (5, MapId::of("halfway"));
            *kite.bag.iter_mut().find(|b| b.is_none()).unwrap() = Some(Stack::new(ItemId::of("warm_cell"), 10));
            let key = w.enter(kite, Hand::Agent);
            w.step(1_000);
            let orders = vec![Order::Hunt { monster: Some(MonsterId::of("stray")), until: 90 }, Order::Travel { to: MapId::of("halfway") }, Order::Sell { item: None, keep: 0, least: None }, Order::Travel { to: verge }];
            w.work(key, Plan { orders, rounds: None, hours: None }).unwrap();
            let (mut place, mut since, mut long, mut before) = (spot, 0, 0, (0, 0, 0, 0, 0));
            for t in 0..MINUTES * 60 {
                for _ in 0..TICKS { w.step(1_000 + u64::from(t)); w.take(); }
                let Some(g) = w.glance(key) else { break };
                let c = w.character(key).unwrap();
                let now = (c.xp, c.cells, c.bag.iter().flatten().map(|s| u32::from(s.count)).sum::<u32>(), g.life[0] as u32, u32::from(g.down.is_some()));
                if (g.at[0] - place[0]).hypot(g.at[1] - place[1]) > 2.0 || now != before { (place, since, before) = (g.at, t, now) }
                long = long.max(t - since);
                if w.shift(key).is_none_or(|s| s.state != State::Going) { break }
            }
            println!("seed {seed} from {spot:?}: {long} s at one place at most, level {}, {} cells, {:?}", w.character(key).unwrap().level, w.character(key).unwrap().cells, w.shift(key).map(|s| (s.round, s.note)));
            if long > LONG { stood.push((seed, spot, long, place)) }
        }
    }
    assert!(stood.is_empty(), "{stood:?}");
}

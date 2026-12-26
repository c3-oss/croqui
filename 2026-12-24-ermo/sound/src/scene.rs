//! What each map sounds like when nothing happens: its room, and the small things that sound now and then.

pub const MAPS: [&str; 10] = ["halfway", "verge", "cinder", "lowwater", "fulfilment", "tether", "white", "relay", "glasswood", "choir"];

/// The echo of a place.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Room { /** Seconds to fall by 60 dB. */ pub decay: f32, /** How much of a sound that rings goes in. */ pub wet: f32, /** Hertz above which the echo is dull. */ pub damp: f32 }

/// A sound that comes by itself.
#[derive(Clone, Copy, Debug)]
pub struct Spot { pub name: &'static str, /** Seconds between two, on average. */ pub every: f32, /** Metres. */ pub from: f32, pub to: f32, /** Only from dusk to dawn. */ pub night: bool }

pub struct Place { pub room: Room, pub spots: &'static [Spot] }

const fn spot(name: &'static str, every: f32, from: f32, to: f32) -> Spot { Spot { name, every, from, to, night: false } }
const fn night(name: &'static str, every: f32, from: f32, to: f32) -> Spot { Spot { name, every, from, to, night: true } }

pub fn place(map: &str) -> Place {
    let (decay, wet, damp, spots): (f32, f32, f32, &'static [Spot]) = match map {
        "halfway" => (1.9, 0.30, 2600.0, const { &[spot("world/drip", 5.0, 3.0, 14.0), spot("world/clang", 34.0, 12.0, 30.0), spot("world/creak", 28.0, 6.0, 20.0), spot("world/voices", 26.0, 8.0, 18.0), spot("world/far_truck", 95.0, 20.0, 50.0), night("world/far_dog", 70.0, 20.0, 45.0), spot("world/thunder", 140.0, 0.0, 0.0)] }),
        "verge" => (0.9, 0.10, 2200.0, const { &[spot("world/creak", 22.0, 6.0, 20.0), spot("world/sprinkler", 24.0, 8.0, 18.0), night("world/far_dog", 40.0, 20.0, 50.0), spot("world/far_truck", 120.0, 30.0, 60.0)] }),
        "cinder" => (1.1, 0.12, 1800.0, const { &[spot("world/settle", 13.0, 6.0, 28.0), spot("world/clang", 26.0, 10.0, 32.0), spot("world/creak", 35.0, 8.0, 22.0), spot("world/far_dog", 110.0, 30.0, 55.0)] }),
        "lowwater" => (2.4, 0.28, 2400.0, const { &[spot("world/drip", 4.0, 3.0, 15.0), spot("world/bubbles", 14.0, 4.0, 16.0), spot("world/creak", 24.0, 6.0, 22.0), spot("world/far_horn", 150.0, 30.0, 70.0), spot("world/thunder", 170.0, 0.0, 0.0)] }),
        "fulfilment" => (3.2, 0.36, 3000.0, const { &[spot("world/relay_trip", 11.0, 5.0, 24.0), spot("world/clang", 30.0, 10.0, 34.0), spot("world/ice", 34.0, 6.0, 26.0), spot("world/drip", 19.0, 4.0, 14.0), spot("world/far_horn", 160.0, 30.0, 70.0)] }),
        "tether" => (1.7, 0.22, 2300.0, const { &[spot("world/creak", 12.0, 6.0, 24.0), spot("world/cable", 17.0, 5.0, 20.0), spot("world/clang", 40.0, 12.0, 34.0), spot("world/far_horn", 75.0, 30.0, 80.0), spot("world/voices", 38.0, 8.0, 18.0), spot("world/thunder", 190.0, 0.0, 0.0)] }),
        "white" => (2.6, 0.10, 3600.0, const { &[spot("world/ice", 26.0, 6.0, 30.0), spot("world/far_cattle", 85.0, 25.0, 55.0)] }),
        "relay" => (1.5, 0.16, 2600.0, const { &[spot("world/cable", 9.0, 4.0, 20.0), spot("world/creak", 30.0, 8.0, 24.0), spot("world/relay_trip", 22.0, 5.0, 18.0), spot("world/voices", 48.0, 8.0, 18.0), spot("world/thunder", 200.0, 0.0, 0.0)] }),
        "glasswood" => (3.6, 0.34, 4200.0, const { &[spot("world/ice", 12.0, 5.0, 26.0), spot("glass/chime", 10.0, 5.0, 24.0), spot("world/far_deer", 90.0, 25.0, 55.0)] }),
        "choir" => (5.0, 0.42, 3200.0, const { &[spot("world/relay_trip", 6.0, 4.0, 24.0), spot("world/cable", 24.0, 6.0, 22.0)] }),
        _ => (1.5, 0.12, 2600.0, &[]),
    };
    Place { room: Room { decay, wet, damp }, spots }
}

/// What the ears should know of a moment. Send it whenever something in it changes, or every picture.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Mood<'a> {
    /// The id of the map, or `title` for the screen before the game.
    pub map: &'a str,
    /// 0 is calm, 1 is a fight for life. The mixer eases it.
    pub danger: f32,
    /// 0 to 24.
    pub hour: f32,
    /// Under a roof: the weather is dull and further away.
    pub inside: bool,
    /// The eleven seconds of 04:10. The mixer plays both clicks and holds the machines.
    pub eleven: bool,
}

/// The four sliders of the settings, 0 to 1.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Volumes { pub master: f32, pub music: f32, pub effects: f32, pub ambience: f32 }
impl Default for Volumes { fn default() -> Self { Volumes { master: 0.8, music: 0.7, effects: 0.9, ambience: 0.8 } } }

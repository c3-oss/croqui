//! What a moment shows. The game fills a [`Scene`] for every picture and hands it to [`Painter::draw`](crate::Painter::draw).
//!
//! Places are in metres (`x` down-right, `y` down-left, `z` up), angles in radians from `+x` towards `+y`,
//! times in seconds. Colours are linear light; [`hex`] turns `#rrggbb` into them.

use std::f32::consts::{FRAC_1_SQRT_2, TAU};

pub type Rgb = [f32; 3];
pub type Rgba = [f32; 4];

/// Pixels of a sheet in a metre, across the screen.
pub const PX: f32 = 160.0 * FRAC_1_SQRT_2;
/// Reference pixels from the top to the bottom of the window at zoom 1.
pub const TALL: f32 = 1530.0;
/// Reference pixels that one metre of height takes on the screen.
pub const RISE: f32 = 97.98;

/// Reference pixels of a place, before camera and window.
pub fn project(x: f32, y: f32, z: f32) -> (f32, f32) { ((x - y) * 80.0, (x + y) * 40.0 - z * RISE) }
/// The place at height `z` that shows at reference pixels `(sx, sy)`.
pub fn unproject(sx: f32, sy: f32, z: f32) -> (f32, f32) { let (d, s) = (sx / 80.0, (sy + z * RISE) / 40.0); ((s + d) / 2.0, (s - d) / 2.0) }

/// Linear light of `#rrggbb` or `rrggbb`. Anything else is black.
pub fn hex(s: &str) -> Rgb {
    let v = u32::from_str_radix(s.trim_start_matches('#'), 16).unwrap_or(0);
    [v >> 16, v >> 8, v].map(|c| linear((c & 255) as f32 / 255.0))
}
pub fn linear(c: f32) -> f32 { if c <= 0.04045 { c / 12.92 } else { ((c + 0.055) / 1.055).powf(2.4) } }

/// The middle of the picture on the ground. `zoom` goes from 0.75 (far) to 1.5 (near), `shake` is in metres.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Camera { pub x: f32, pub y: f32, pub zoom: f32, pub shake: f32 }
impl Default for Camera { fn default() -> Self { Camera { x: 0.0, y: 0.0, zoom: 1.0, shake: 0.0 } } }

/// A camera and a window: goes between metres and window pixels.
#[derive(Clone, Copy, Debug)]
pub struct View { pub camera: Camera, pub w: f32, pub h: f32 }
impl View {
    /// Window pixels for each reference pixel.
    pub fn scale(&self) -> f32 { self.h / TALL * self.camera.zoom }
    pub fn to_screen(&self, x: f32, y: f32, z: f32) -> (f32, f32) {
        let ((sx, sy), (cx, cy), s) = (project(x, y, z), project(self.camera.x, self.camera.y, 0.0), self.scale());
        ((sx - cx) * s + self.w / 2.0, (sy - cy) * s + self.h / 2.0)
    }
    /// The ground under a window pixel, or the place at height `z` that shows there.
    pub fn to_ground(&self, px: f32, py: f32, z: f32) -> (f32, f32) {
        let ((cx, cy), s) = (project(self.camera.x, self.camera.y, 0.0), self.scale());
        unproject((px - self.w / 2.0) / s + cx, (py - self.h / 2.0) / s + cy, z)
    }
    /// Whether something `margin` metres around a place can show in the window.
    pub fn sees(&self, x: f32, y: f32, margin: f32) -> bool {
        let ((px, py), m) = (self.to_screen(x, y, 0.0), margin * PX * self.scale());
        px > -m && py > -m && px < self.w + m && py < self.h + m
    }
}

/// Weather, light from beyond the lamps, and the development of the film.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Sky {
    /// Light that comes from everywhere.
    pub ambient: Rgb,
    /// Light that comes from one side and casts long shadows, such as a low sun behind dust.
    pub key: Rgb,
    /// Where the key light comes from, and how high it stands (radians above the ground).
    pub key_from: f32, pub key_height: f32,
    /// How soft its shadows are, 0 to 1. Below 0.6 it is a sun: signs, trees and what else stands on a post throw their outline.
    pub key_soft: f32,
    /// Colour of the fog, how much of it is in a metre of air, and the height in metres where it has thinned out.
    pub fog: Rgb, pub fog_density: f32, pub fog_height: f32,
    /// How much the air shows the light of lamps, 0 to 1.
    pub haze: f32,
    /// Amounts of what falls or floats, 0 to 1.
    pub rain: f32, pub ash: f32, pub snow: f32, pub dust: f32, pub spores: f32,
    /// Metres a second along `x` and `y`.
    pub wind: [f32; 2],
    /// How wet the ground is: 0 dry, 0.5 dark and shiny, 1 puddles everywhere.
    pub wet: f32,
    /// Lightning or a far flash, 0 to 1. Brightens ambient and key for as long as it is given.
    pub flash: f32,
    pub grade: Grade,
    /// A roof is overhead: no rain or ash falls, and no shadow of clouds passes.
    pub inside: bool,
    /// Rooms whose roof is not drawn: corner and size in metres. Neither rain, snow nor ash falls there.
    pub roofs: [[f32; 4]; 8],
}

/// Applied after exposure, in the order of the fields. `lift`, `gamma` and `gain` colour shadows, middle and lights around `[1.0; 3]` (`lift` around `[0.0; 3]`).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Grade { pub exposure: f32, pub lift: Rgb, pub gamma: Rgb, pub gain: Rgb, pub saturation: f32, pub contrast: f32, pub vignette: f32, pub grain: f32 }
impl Default for Grade { fn default() -> Self { Grade { exposure: 1.0, lift: [0.0; 3], gamma: [1.0; 3], gain: [1.0; 3], saturation: 1.0, contrast: 1.0, vignette: 0.35, grain: 0.35 } } }

impl Default for Sky {
    fn default() -> Self {
        Sky {
            ambient: [0.055, 0.068, 0.085], key: [0.16, 0.17, 0.19], key_from: 3.6, key_height: 0.7, key_soft: 0.6,
            fog: [0.045, 0.055, 0.065], fog_density: 0.02, fog_height: 2.5, haze: 0.4, rain: 0.0, ash: 0.0, snow: 0.0, dust: 0.0, spores: 0.0,
            wind: [0.8, -0.4], wet: 0.0, flash: 0.0, grade: Grade::default(), inside: false, roofs: [[0.0; 4]; 8],
        }
    }
}

impl Sky {
    /// The air of a map from its `#rrggbb` words: ambient, key and fog, how hazy it is, and the colours that its shadows, middle and lights lean to. Weather, wind, `wet` and `inside` are set on the result.
    pub fn of(ambient: &str, key: &str, fog: &str, haze: f32, grade: [&str; 3], saturation: f32) -> Sky {
        let shown = |s: &str| { let v = u32::from_str_radix(s.trim_start_matches('#'), 16).unwrap_or(0x80_8080); [v >> 16, v >> 8, v].map(|c| (c & 255) as f32 / 255.0) };
        let lean = |c: Rgb, much: f32| { let mean = (c[0] + c[1] + c[2]) / 3.0 + 0.001; c.map(|v| 1.0 + (v / mean - 1.0) * much) };
        // Shade keeps some blue of its own, so that warm maps do not turn into a single brown.
        let cool = |c: Rgb| { let l = c[0] * 0.3 + c[1] * 0.55 + c[2] * 0.15; [c[0] * 0.65 + l * 0.27, c[1] * 0.65 + l * 0.34, c[2] * 0.65 + l * 0.5] };
        let [low, mid, high] = grade.map(shown);
        Sky {
            ambient: cool(hex(ambient)).map(|v| v * 1.9), key: hex(key).map(|v| v * 1.25), fog: hex(fog).map(|v| v * 0.8), haze, fog_density: 0.006 + 0.045 * haze * haze, fog_height: 1.6 + 1.6 * haze,
            grade: Grade { lift: low.map(|v| v * 0.22), gamma: lean(mid, 0.3), gain: lean(high, 0.4), saturation, ..Grade::default() }, ..Sky::default()
        }
    }
}

/// A sheet that was added to the painter.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct SheetId(pub u32);

/// One picture of a sheet somewhere in the world. Start from [`Sprite::at`] or [`Sprite::decal`].
#[derive(Clone, Copy, Debug)]
pub struct Sprite {
    pub sheet: SheetId, pub frame: u32,
    /// Where the foot is. `z` lifts the whole picture and leaves its shadow on the ground.
    pub x: f32, pub y: f32, pub z: f32,
    pub mirror: bool,
    pub scale: f32,
    /// Lies on the ground, under everything that stands. Frames named `puddle_*` mirror what is behind them.
    pub flat: bool,
    /// Turns a flat picture around its foot, along the ground.
    pub turn: f32,
    /// Multiplies the colour. Values over 1 brighten.
    pub tint: Rgb,
    /// Covers the picture with a colour that shines, by the fourth value. White at 0.6 is a hit.
    pub flash: Rgba,
    /// 0 is gone, 1 is there.
    pub fade: f32,
    /// Multiplies the light that the sheet gives of its own.
    pub glow: f32,
    /// A line around the silhouette, by the fourth value. Shines in the dark.
    pub outline: Rgba,
    /// Metres under water or snow. What is below is hidden.
    pub sink: f32,
    /// How much it bends with the wind, 0 to 1.
    pub sway: f32,
    /// How dark the shadows at its feet and under the key light are, 0 to 1. Buildings and other props take 0 and use [`Matter`].
    pub shadow: f32,
    /// Light on its edges that keeps people and creatures readable in the dark, 0 to 1.
    pub rim: f32,
    /// Opens where it stands between the viewer and [`Scene::reveal`], and leaves what is behind it intact when `fade` is below 1.
    pub veil: bool,
    /// How clearly it shows as a line behind a wall: 1 for the player, the party and the target, 0 for everybody else. Takes the colour of `outline` if there is one.
    pub behind: f32,
    /// Settles ties with what stands at the same place: higher is nearer to the viewer.
    pub layer: i8,
}
impl Sprite {
    /// Something that stands on the ground.
    pub fn at(sheet: SheetId, frame: u32, x: f32, y: f32) -> Sprite {
        Sprite { sheet, frame, x, y, z: 0.0, mirror: false, scale: 1.0, flat: false, turn: 0.0, tint: [1.0; 3], flash: [0.0; 4], fade: 1.0, glow: 1.0, outline: [0.0; 4], sink: 0.0, sway: 0.0, shadow: 0.0, rim: 0.0, veil: true, behind: 0.0, layer: 0 }
    }
    /// A person or a creature: casts a shadow, keeps a bright edge and does not turn transparent.
    pub fn body(sheet: SheetId, (frame, mirror): (u32, bool), x: f32, y: f32) -> Sprite { Sprite { mirror, shadow: 1.0, rim: 0.5, veil: false, ..Sprite::at(sheet, frame, x, y) } }
    /// Something painted on the ground, under everything that stands.
    pub fn decal(sheet: SheetId, frame: u32, x: f32, y: f32, turn: f32) -> Sprite { Sprite { flat: true, turn, veil: false, ..Sprite::at(sheet, frame, x, y) } }
}

/// How a lamp behaves by itself.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Flicker { #[default] Steady, Failing, Fire, Strobe, Pulse, Beacon }
impl Flicker { pub fn named(s: &str) -> Flicker { match s { "failing" => Flicker::Failing, "fire" => Flicker::Fire, "strobe" => Flicker::Strobe, "pulse" => Flicker::Pulse, "beacon" => Flicker::Beacon, _ => Flicker::Steady } } }

/// A light at a point. `radius` is where it ends, `power` 1 is a street lamp.
#[derive(Clone, Copy, Debug)]
pub struct Lamp {
    pub x: f32, pub y: f32, pub z: f32,
    pub color: Rgb, pub radius: f32, pub power: f32,
    /// How dark the shadows that it casts are, 0 to 1.
    pub shadow: f32,
    pub flicker: Flicker,
    /// Where a beam points and half of its opening. An opening of `PI` or more shines all around.
    pub aim: f32, pub spread: f32,
    /// How much of it one sees as a glow in the air and a streak in puddles. 0 for a light without a visible source.
    pub air: f32,
}
impl Lamp {
    pub fn new(x: f32, y: f32, z: f32, color: Rgb, radius: f32) -> Lamp { Lamp { x, y, z, color, radius, power: 1.0, shadow: 1.0, flicker: Flicker::Steady, aim: 0.0, spread: TAU, air: 1.0 } }
}

/// What stops, bounces or gives light, seen from above. It is not drawn; walls, crates and people in the way of a lamp have one.
#[derive(Clone, Copy, Debug)]
pub struct Matter {
    /// Middle, and half of the size.
    pub x: f32, pub y: f32, pub hx: f32, pub hy: f32,
    pub turn: f32, pub round: bool,
    /// Metres from the ground to its top. What is lower than a lamp casts a short shadow.
    pub height: f32,
    /// Metres to the top of what throws its shadow by day: a crane or a tower rises far above the roof that one looks at. The same as `height` where nobody sets it.
    pub high: f32,
    /// Metres to its underside: a beam or a tank on legs leaves the ground below it in the sun.
    pub low: f32,
    /// Throws the shadow of the sun and does nothing else.
    pub shade: bool,
    /// Part of the light that it gives back, by colour.
    pub skin: Rgb,
    /// Light that it gives: a shop window, a burning ridge, a row of tubes. Fills an area where a [`Lamp`] is a point.
    pub glow: Rgb,
}
impl Matter {
    pub fn wall(x0: f32, y0: f32, x1: f32, y1: f32, height: f32) -> Matter { Matter { x: (x0 + x1) / 2.0, y: (y0 + y1) / 2.0, hx: (x1 - x0).abs() / 2.0, hy: (y1 - y0).abs() / 2.0, turn: 0.0, round: false, height, high: height, low: 0.0, shade: false, skin: [0.22, 0.21, 0.2], glow: [0.0; 3] } }
    pub fn post(x: f32, y: f32, r: f32, height: f32) -> Matter { Matter { round: true, ..Matter::wall(x - r, y - r, x + r, y + r, height) } }
    pub fn lit(self, glow: Rgb) -> Matter { Matter { glow, ..self } }
    pub fn casting(self, high: f32) -> Matter { Matter { high, ..self } }
    /// A part of something tall that throws its own shadow by day, from `low` to `high`. A prop that has one throws neither its outline nor more than `height` of its blocks.
    pub fn cast(x0: f32, y0: f32, x1: f32, y1: f32, low: f32, high: f32, round: bool) -> Matter { Matter { low, high, round, shade: true, ..Matter::wall(x0, y0, x1, y1, 0.0) } }
}

macro_rules! kinds {
    ($(#[$doc:meta])* $name:ident { $($(#[$how:meta])* $kind:ident = $word:literal),* $(,)? }) => {
        $(#[$doc])* #[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)] pub enum $name { $($(#[$how])* $kind),* }
        impl $name {
            pub const ALL: &[$name] = &[$($name::$kind),*];
            pub fn named(s: &str) -> Option<$name> { match s { "frost_breath" => $name::named("frost"), "vapour" => $name::named("steam"), $($word => Some($name::$kind),)* _ => None } }
            pub fn name(self) -> &'static str { match self { $($name::$kind => $word),* } }
        }
    };
}
kinds! {
    /// What keeps coming out of a place.
    EmitterKind {
        Fire = "fire",
        /// A pile or a car that burns. Brings its own smoke, embers and shimmering air.
        BigFire = "big_fire",
        Smoke = "smoke",
        /// Thick and dark, leans with the wind.
        BlackSmoke = "black_smoke",
        Steam = "steam",
        /// Falls in fits, as from a broken cable.
        Sparks = "sparks",
        Embers = "embers",
        /// The breath of a person in the cold.
        Breath = "breath",
        /// Cold air that creeps along the ground.
        Frost = "frost",
        Drips = "drips",
        /// Poison that lies low. `size` is its radius.
        Poison = "poison",
        /// Slow lights that drift. `size` is the radius of the area.
        Spores = "spores",
        /// `size` is the radius of the area.
        Dust = "dust",
        /// `size` is the radius of the area.
        Ash = "ash",
        /// Low fog over an area of radius `size`.
        Mist = "mist",
        Heal = "heal",
        Flies = "flies",
        /// Glass that glows and turns over a deposit of Keepsake.
        Glints = "glints",
        /// Electricity that runs over a body of radius `size`.
        Arcs = "arcs",
        /// Foam and rings on water, as around something that wades.
        Wake = "wake",
    }
}
kinds! {
    /// What happens once.
    BurstKind {
        Muzzle = "muzzle",
        Sparks = "sparks",
        Embers = "embers",
        Blood = "blood",
        /// Dark oil and scrap, from a machine.
        Oil = "oil",
        Dust = "dust",
        Glass = "glass",
        Frost = "frost",
        Smoke = "smoke",
        Steam = "steam",
        /// A ring that runs along the ground to `size` metres.
        Ring = "ring",
        Heal = "heal",
        /// Lightning from the place to `to`.
        Arc = "arc",
        /// A bullet from the place to `to`.
        Tracer = "tracer",
        Explosion = "explosion",
        Splash = "splash",
        Poison = "poison",
        Spores = "spores",
        Scrap = "scrap",
        /// Light that rises around a body: a level, a finished work.
        Rise = "rise",
    }
}

/// Something that keeps burning, smoking or dripping. Give it in every scene while it lasts, with the same `seed`.
#[derive(Clone, Copy, Debug)]
pub struct Emitter {
    pub kind: EmitterKind,
    pub x: f32, pub y: f32, pub z: f32,
    /// 1 is a barrel fire, a chimney, a person. For areas it is the radius in metres.
    pub size: f32,
    /// How much comes out, 0 to 1 or more.
    pub power: f32,
    pub seed: u32,
    /// Multiplies its colours.
    pub tint: Rgb,
    /// Light that it gives to what is around, for kinds that shine. 0 when a [`Lamp`] is already there.
    pub light: f32,
}
impl Emitter {
    pub fn new(kind: EmitterKind, x: f32, y: f32, z: f32, size: f32) -> Emitter { Emitter { kind, x, y, z, size, power: 1.0, seed: (x * 97.0).to_bits() ^ (y * 89.0).to_bits().rotate_left(13), tint: [1.0; 3], light: 1.0 } }
}

/// Something that happens once. Give it in one scene only; the painter plays it to the end.
#[derive(Clone, Copy, Debug)]
pub struct Burst {
    pub kind: BurstKind,
    pub x: f32, pub y: f32, pub z: f32,
    /// Where it goes: the end of an arc or tracer, the side to which blood and sparks fly.
    pub to: [f32; 3],
    /// 1 is a hit on a person. For rings and explosions it is the radius in metres.
    pub size: f32,
    pub tint: Rgb,
}
impl Burst {
    pub fn new(kind: BurstKind, x: f32, y: f32, z: f32, size: f32) -> Burst { Burst { kind, x, y, z, to: [x, y, z], size, tint: [1.0; 3] } }
    pub fn to(self, x: f32, y: f32, z: f32) -> Burst { Burst { to: [x, y, z], ..self } }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum BeamKind { Laser, Heat, Arc, Rope, /** A jet of burning stuff, as wide as `width` where it ends. */ Flame }
/// A line that lasts as long as it is given: a sight, a welding ray, a cable.
#[derive(Clone, Copy, Debug)]
pub struct Beam { pub kind: BeamKind, pub from: [f32; 3], pub to: [f32; 3], /** Metres. */ pub width: f32, pub color: Rgb, pub power: f32 }

#[derive(Clone, Copy, Debug)]
pub enum Shape { Circle { radius: f32 }, /** Only the edge. */ Ring { radius: f32 }, /** `spread` is half of the opening. */ Cone { radius: f32, aim: f32, spread: f32 }, /** Starts at the place. */ Line { length: f32, width: f32, aim: f32 } }
/// A warning or a chosen spot on the ground.
#[derive(Clone, Copy, Debug)]
pub struct Mark {
    pub shape: Shape, pub x: f32, pub y: f32, pub color: Rgb,
    /// 0 when it appears, 1 when the blow lands. The shape fills up with it. Rings do not fill.
    pub fill: f32,
    pub fade: f32,
}

/// Numbers beyond the world that change the whole picture, 0 to 1.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Screen {
    /// Red edges.
    pub hurt: f32,
    /// The colour leaves the picture.
    pub fallen: f32,
    /// Frost on the edges.
    pub cold: f32,
    /// A bad signal: lines that slip, for the silence at 04:10 and for machines that reach into a head.
    pub static_: f32,
    /// Black, for passing from a map to another.
    pub dark: f32,
}

/// The character that must stay visible. What is nearer to the viewer and higher than about 1.2 m dissolves in a soft ellipse of `radius` metres, by `amount`.
#[derive(Clone, Copy, Debug)]
pub struct Reveal { pub x: f32, pub y: f32, pub radius: f32, pub amount: f32 }

#[derive(Clone, Debug, Default)]
pub struct Scene {
    /// Seconds since the client started. Everything that moves by itself follows it.
    pub time: f64,
    pub camera: Camera,
    pub sky: Sky,
    pub reveal: Option<Reveal>,
    /// In any order.
    pub sprites: Vec<Sprite>,
    pub lamps: Vec<Lamp>,
    pub matter: Vec<Matter>,
    pub emitters: Vec<Emitter>,
    pub bursts: Vec<Burst>,
    pub beams: Vec<Beam>,
    pub marks: Vec<Mark>,
    pub screen: Screen,
}
impl Scene {
    /// Empties the lists and keeps their room, the camera, the sky and the screen.
    pub fn clear(&mut self) { self.sprites.clear(); self.lamps.clear(); self.matter.clear(); self.emitters.clear(); self.bursts.clear(); self.beams.clear(); self.marks.clear(); }
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Surface {
    /// Soil, asphalt, floor.
    Dry,
    /// Water of this many metres over a bed that shows through in the shallows.
    Water { depth: f32, color: Rgb },
    /// Nothing: the ground ends here.
    Void,
}
/// One material of a map's ground. The files are those of `art/ground`; empty ones give a plain colour.
#[derive(Clone, Debug)]
pub struct Material {
    pub name: String,
    pub color: Vec<u8>, pub relief: Vec<u8>,
    /// Light that the ground gives by itself, in colour on black.
    pub glow: Vec<u8>,
    pub surface: Surface,
    /// Metres that one picture covers.
    pub span: f32,
    /// How freely the picture is turned and shifted so that it is not seen to repeat: 1 for soil, 0 for tiles and planks.
    pub loose: f32,
    /// How ragged its borders are, in metres.
    pub ragged: f32,
    /// How well it holds puddles, 0 to 1.
    pub pools: f32,
    pub tint: Rgb,
}
impl Material {
    /// Guesses surface, looseness and borders from the name: `void`, `water` and `deep_water` need no files; concrete, tiles, planks and grates are laid straight.
    pub fn named(name: &str, color: Vec<u8>, relief: Vec<u8>) -> Material {
        let has = |words: &[&str]| words.iter().any(|w| name.contains(w));
        let laid = has(&["concrete", "tile", "plank", "epoxy", "raised", "cables", "grate", "slab", "deck", "brick", "paving", "panel", "steel", "carpet", "furrows"]);
        let surface = match name { "void" => Surface::Void, n if n.contains("water") => Surface::Water { depth: if n.contains("deep") { 2.5 } else { 0.6 }, color: [0.018, 0.045, 0.038] }, _ => Surface::Dry };
        Material { name: name.into(), color, relief, glow: vec![], surface, span: 8.0, loose: if laid { 0.0 } else { 1.0 }, ragged: if laid { 0.12 } else { 0.7 }, pools: if has(&["sand", "salt", "snow", "grass", "carpet", "grate"]) { 0.15 } else if has(&["_wet", "mud", "silt", "algae", "brine"]) { 0.4 } else { 1.0 }, tint: [1.0; 3] }
    }
    pub fn glowing(self, glow: Vec<u8>) -> Material { Material { glow, ..self } }
}

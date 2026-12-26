//! A map as `maps/out/<id>.json` tells it, and the ground that feet find in it.

use crate::content::{Emits, Lamp, MapId, MonsterId, NodeId, NoteId, NpcId, PropId, StationId};
use base64::Engine;
use serde::Deserialize;

/// Squares of walking ground in a metre.
pub const FINE: usize = 2;

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Map {
    pub id: MapId,
    pub w: usize,
    pub h: usize,
    pub ground: Ground,
    /// Name, x, y, and 1 when mirrored on the screen, else 0.
    pub props: Vec<(PropId, f32, f32, u8)>,
    #[serde(default)] pub lamps: Vec<Lamp>,
    #[serde(default)] pub fx: Vec<Emits>,
    /// Rectangles that stop people besides those of props: x0, y0, x1, y1.
    #[serde(default)] pub walls: Vec<[f32; 4]>,
    #[serde(default)] pub spawns: Vec<Spawn>,
    #[serde(default)] pub nodes: Vec<(NodeId, f32, f32)>,
    #[serde(default)] pub notes: Vec<(NoteId, f32, f32)>,
    #[serde(default)] pub npcs: Vec<(NpcId, f32, f32, u8)>,
    #[serde(default)] pub stations: Vec<(StationId, f32, f32)>,
    pub portals: Vec<Portal>,
    pub start: [f32; 2],
    /// Named rectangles: x, y, w, h.
    #[serde(default)] pub places: Vec<Place>,
    /// Rectangles without fighting. A hold is safe everywhere.
    #[serde(default)] pub safe: Vec<[f32; 4]>,
    pub sky: Sky,
    #[serde(default)] pub music: String,
    #[serde(default)] pub ambience: Vec<String>,
    /// Filled by `ready`: whether each fine square can be walked, and whether shots fly over it.
    #[serde(skip)] pub open: Vec<bool>,
    #[serde(skip)] pub clear: Vec<bool>,
    /// Whether each square metre slows feet.
    #[serde(skip)] pub mire: Vec<bool>,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Ground {
    /// Names under `art/ground`, or `void`, or water: `water`, `deep_water`.
    pub materials: Vec<String>,
    /// Base64 of `w * h` bytes, row by row, each the number of a material.
    pub cells: String,
    /// Materials that stop feet.
    #[serde(default)] pub solid: Vec<String>,
    /// Materials that slow feet.
    #[serde(default)] pub slow: Vec<String>,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Spawn {
    pub monster: MonsterId,
    /// x, y, w, h.
    pub area: [f32; 4],
    pub count: u8,
    /// Size of the groups.
    #[serde(default = "alone")] pub pack: [u8; 2],
    /// Seconds.
    pub respawn: f32,
    /// Levels of the creatures here, inside the range of their kind. The whole range when absent.
    #[serde(default)] pub level: Option<[u8; 2]>,
}
fn alone() -> [u8; 2] { [1, 1] }

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Portal { pub to: MapId, pub area: [f32; 4], pub arrive: [f32; 2], pub label: String, /** Flag that opens it. */ #[serde(default)] pub needs: Option<String> }
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Place { pub name: String, /** Shown when one walks in. */ #[serde(default)] pub label: String, pub area: [f32; 4], /** Has a roof that is not drawn: no rain or ash falls here. */ #[serde(default)] pub dry: bool }

/// How the air looks. Colours are `#rrggbb`, amounts 0 to 1.
#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Sky {
    pub ambient: String,
    /// The faint light that comes from one side.
    pub key: String,
    pub fog: String,
    pub haze: f32,
    #[serde(default)] pub rain: f32,
    /// Ash or snow that falls.
    #[serde(default)] pub ash: f32,
    #[serde(default)] pub dust: f32,
    #[serde(default)] pub wind: [f32; 2],
    #[serde(default)] pub wet: f32,
    /// Shadows, middle and lights of the grading.
    pub grade: [String; 3],
    #[serde(default = "full")] pub saturation: f32,
    #[serde(default)] pub inside: bool,
}
fn full() -> f32 { 1.0 }

pub fn within(a: &[f32; 4], x: f32, y: f32) -> bool { x >= a[0] && y >= a[1] && x < a[0] + a[2] && y < a[1] + a[3] }

impl Map {
    pub fn read(text: &str) -> Result<Map, String> { crate::content(); let mut m: Map = serde_json::from_str(text).map_err(|e| e.to_string())?; m.ready()?; Ok(m) }

    fn ready(&mut self) -> Result<(), String> {
        let cells = self.cells()?;
        let (fw, fh) = (self.w * FINE, self.h * FINE);
        let is = |list: &[String], m: u8| self.ground.materials.get(m as usize).is_some_and(|n| list.contains(n) || n == "void" || n == "deep_water");
        let mut open = vec![true; fw * fh];
        let mut clear = vec![true; fw * fh];
        for y in 0..fh { for x in 0..fw { if is(&self.ground.solid, cells[y / FINE * self.w + x / FINE]) { open[y * fw + x] = false } } }
        let mut stop = |r: [f32; 4], tall: bool| {
            let f = |v: f32, top: usize| (v * FINE as f32).round().clamp(0.0, top as f32) as usize;
            for y in f(r[1], fh)..f(r[3], fh) { for x in f(r[0], fw)..f(r[2], fw) { open[y * fw + x] = false; if tall { clear[y * fw + x] = false } } }
        };
        for (prop, x, y, mirror) in &self.props {
            let p = prop.get();
            for b in &p.blocks { let [a, b, c, d] = if *mirror == 1 { [b[1], b[0], b[3], b[2]] } else { *b }; stop([x + a, y + b, x + c, y + d], p.tall > 1.2) }
        }
        for w in &self.walls { stop(*w, true) }
        self.mire = cells.iter().map(|m| self.ground.materials.get(*m as usize).is_some_and(|n| self.ground.slow.contains(n))).collect();
        (self.open, self.clear) = (open, clear);
        Ok(())
    }

    /// The material of each square metre.
    pub fn cells(&self) -> Result<Vec<u8>, String> {
        let c = base64::engine::general_purpose::STANDARD.decode(&self.ground.cells).map_err(|e| e.to_string())?;
        if c.len() == self.w * self.h { Ok(c) } else { Err(format!("the ground has {} squares and the map {}", c.len(), self.w * self.h)) }
    }

    fn at(&self, list: &[bool], x: f32, y: f32) -> bool {
        let (i, j) = ((x * FINE as f32).floor(), (y * FINE as f32).floor());
        i >= 0.0 && j >= 0.0 && (i as usize) < self.w * FINE && (j as usize) < self.h * FINE && list[j as usize * self.w * FINE + i as usize]
    }
    pub fn walkable(&self, x: f32, y: f32) -> bool { self.at(&self.open, x, y) }
    pub fn clear(&self, x: f32, y: f32) -> bool { self.at(&self.clear, x, y) }

    /// Whether the ground here slows feet: `numbers::MIRE` is by how much.
    pub fn heavy(&self, x: f32, y: f32) -> bool { x >= 0.0 && y >= 0.0 && (x as usize) < self.w && (y as usize) < self.h && self.mire[y as usize * self.w + x as usize] }

    /// Whether a body fits here.
    pub fn fits(&self, x: f32, y: f32, r: f32) -> bool { let d = r * 0.75; self.walkable(x, y) && [(r, 0.0), (-r, 0.0), (0.0, r), (0.0, -r), (d, d), (-d, d), (d, -d), (-d, -d)].iter().all(|o| self.walkable(x + o.0, y + o.1)) }

    /// One step that slides along walls. The server and the clients run this same code.
    pub fn walk(&self, x: f32, y: f32, dx: f32, dy: f32, r: f32) -> (f32, f32) {
        if !self.fits(x, y, r) { let (nx, ny) = (x + dx, y + dy); return if self.walkable(nx, ny) { (nx, ny) } else { (x, y) } }
        if self.fits(x + dx, y + dy, r) { return (x + dx, y + dy) }
        // Round a corner before giving up one of the axes.
        let long = dx.hypot(dy);
        for turn in [0.5f32, -0.5, 0.95, -0.95] { let (s, c) = turn.sin_cos(); let (u, v) = ((dx * c - dy * s) * c, (dx * s + dy * c) * c); if u.hypot(v) > long * 0.3 && self.fits(x + u, y + v, r) { return (x + u, y + v) } }
        if self.fits(x + dx, y, r) { return (x + dx, y) }
        if self.fits(x, y + dy, r) { return (x, y + dy) }
        (x, y)
    }

    /// Whether nothing tall stands between two points.
    pub fn sees(&self, ax: f32, ay: f32, bx: f32, by: f32) -> bool {
        let n = ((ax - bx).hypot(ay - by) * 3.0).ceil().max(1.0);
        (1..n as usize).all(|i| { let t = i as f32 / n; self.clear(ax + (bx - ax) * t, ay + (by - ay) * t) })
    }
    pub fn place(&self, name: &str) -> Option<&Place> { self.places.iter().find(|p| p.name == name) }
}

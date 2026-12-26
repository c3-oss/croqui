//! Sheets: frames and animations by name, and the decoding of their pictures.

use serde::Deserialize;
use std::collections::HashMap;

/// A rectangle of the sheet and the pixel of it where the thing touches the ground.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Frame { pub x: f32, pub y: f32, pub w: f32, pub h: f32, pub foot: (f32, f32) }

#[derive(Clone, Copy, Debug, Deserialize, PartialEq)]
pub struct Anim { pub first: u32, pub n: u32, #[serde(default = "one")] pub dirs: u32,  #[serde(default = "ten")] pub fps: f32, #[serde(default, rename = "loop")] pub looped: bool, /** Ground covered by one turn of a walk or a run, 0 when not given. */ #[serde(default)] pub metres: f32, /** Share of the animation at which the blow lands, 0 when not given. */ #[serde(default)] pub hit: f32 }
fn one() -> u32 { 1 }
fn ten() -> f32 { 10.0 }
impl Anim {
    pub fn seconds(&self) -> f32 { self.n as f32 / self.fps }
    /// The frame at a moment, and whether it is mirrored. What does not loop stays on its last frame.
    pub fn pose(&self, facing: u8, seconds: f32) -> (u32, bool) {
        let i = (seconds.max(0.0) * self.fps) as u32;
        self.step(facing, if self.looped { i % self.n.max(1) } else { i })
    }
    /// The frame of one step of it, the last one at the most, and whether it is mirrored.
    pub fn step(&self, facing: u8, i: u32) -> (u32, bool) {
        let (row, mirror) = match self.dirs { 5 => side(facing), 8 => (u32::from(1u8.wrapping_sub(facing) & 7), false), _ => (0, false) };
        (self.first + row * self.n + i.min(self.n.max(1) - 1), mirror)
    }
}
/// Which of the five drawn sides shows a facing, and whether it is mirrored.
pub fn side(facing: u8) -> (u32, bool) { [(1, false), (0, false), (1, true), (2, true), (3, true), (4, false), (3, false), (2, false)][usize::from(facing & 7)] }

#[derive(Deserialize)]
struct Raw { size: [u32; 2], zmax: f32, #[serde(default)] lift: Option<f32>, frames: Vec<[f32; 6]>, #[serde(default)] names: HashMap<String, u32>, #[serde(default)] anims: HashMap<String, Anim> }

/// What a sheet holds. Known as soon as it is added, before its picture has arrived. `lift` is how far dark paint is raised at night when somebody wears it: 1 for people, less for what lurks or is as large as a car.
#[derive(Clone, Debug, Default)]
pub struct Sheet { pub name: String, pub size: [u32; 2], pub zmax: f32, pub lift: f32, pub frames: Vec<Frame>, pub names: HashMap<String, u32>, pub anims: HashMap<String, Anim> }
impl Sheet {
    pub fn read(name: &str, json: &str) -> Result<Sheet, String> {
        let raw: Raw = serde_json::from_str(json).map_err(|e| format!("{name}: {e}"))?;
        let frames = raw.frames.iter().map(|&[x, y, w, h, a, b]| Frame { x, y, w, h, foot: (a, b) }).collect::<Vec<_>>();
        let last = frames.len() as u32;
        let wide = frames.iter().map(|f| f.w).sum::<f32>() / last.max(1) as f32;
        if let Some((n, _)) = raw.names.iter().find(|n| *n.1 >= last) { return Err(format!("{name}: {n} has no frame")) }
        if let Some((n, _)) = raw.anims.iter().find(|(_, a)| a.n == 0 || a.first + a.n * a.dirs > last) { return Err(format!("{name}: {n} runs past the last frame")) }
        Ok(Sheet { name: name.into(), size: raw.size, zmax: raw.zmax, lift: raw.lift.unwrap_or(if wide > 200.0 { 0.55 } else { 1.0 }).clamp(0.2, 2.0), frames, names: raw.names, anims: raw.anims })
    }
    pub fn frame(&self, i: u32) -> Frame { self.frames.get(i as usize).copied().unwrap_or_default() }
    /// What stands in for a relief that has not come yet: each frame upright over its foot and turned to the viewer, at an eighth of the size.
    pub(crate) fn upright(&self) -> Pixels {
        let [w, h] = self.size.map(|v| v.div_ceil(8).max(1));
        let mut px = [191u8, 191, 0, 0].repeat((w * h) as usize);
        for f in &self.frames {
            for y in (f.y / 8.0) as u32..((f.y + f.h) / 8.0).ceil().min(h as f32) as u32 {
                let high = ((f.y + f.foot.1 - (y as f32 + 0.5) * 8.0) / crate::scene::RISE / self.zmax.max(0.01) * 255.0) as u8;
                for x in (f.x / 8.0) as u32..((f.x + f.w) / 8.0).ceil().min(w as f32) as u32 { px[((y * w + x) * 4 + 2) as usize] = high }
            }
        }
        Pixels { w, h, px }
    }
    pub fn named(&self, name: &str) -> Option<u32> { self.names.get(name).copied() }
    pub fn anim(&self, name: &str) -> Option<&Anim> { self.anims.get(name) }
    /// The frame of an animation, or of `idle` when the sheet lacks it, or the first one.
    pub fn pose(&self, anim: &str, facing: u8, seconds: f32) -> (u32, bool) { self.anim(anim).or_else(|| self.anim("idle")).map_or((0, false), |a| a.pose(facing, seconds)) }
    /// A name or a looped animation, for props that may be either.
    pub fn still(&self, name: &str, seconds: f32) -> Option<u32> { self.named(name).or_else(|| self.anim(name).map(|a| a.pose(1, seconds).0)) }
}

/// Four bytes a pixel.
#[derive(Clone, Debug, Default)]
pub struct Pixels { pub w: u32, pub h: u32, pub px: Vec<u8> }

/// Reads a WebP file as straight RGBA.
pub fn decode(bytes: &[u8]) -> Result<Pixels, String> {
    let mut d = image_webp::WebPDecoder::new(std::io::Cursor::new(bytes)).map_err(|e| e.to_string())?;
    let (w, h) = d.dimensions();
    let mut px = vec![0; d.output_buffer_size().ok_or("too large")?];
    d.read_image(&mut px).map_err(|e| e.to_string())?;
    if !d.has_alpha() { px = px.as_chunks::<3>().0.iter().flat_map(|p| [p[0], p[1], p[2], 255]).collect() }
    Ok(Pixels { w, h, px })
}

/// One bit for each pixel that is there, and the greatest height in each square of eight by eight.
#[derive(Clone, Debug, Default)]
pub struct Mask { pub(crate) w: u32, pub(crate) h: u32, pub(crate) bits: Vec<u64>, pub(crate) high: Vec<u8> }
impl Mask {
    pub fn of(p: &Pixels) -> Mask {
        let mut bits = vec![0u64; (p.w as usize * p.h as usize).div_ceil(64)];
        for (i, c) in p.px.as_chunks::<4>().0.iter().enumerate() { if c[3] > 110 { bits[i / 64] |= 1 << (i % 64) } }
        Mask { w: p.w, h: p.h, bits, high: vec![] }
    }
    /// Takes the heights from a relief, which may be smaller than the colours.
    pub fn raise(&mut self, relief: &Pixels) {
        let wide = self.w.div_ceil(8);
        self.high = vec![0; (wide * self.h.div_ceil(8)) as usize];
        for (i, c) in relief.px.as_chunks::<4>().0.iter().enumerate() {
            let (x, y) = (i as u32 % relief.w * self.w / relief.w, i as u32 / relief.w * self.h / relief.h);
            let o = &mut self.high[(y / 8 * wide + x / 8) as usize];
            *o = c[2].max(*o);
        }
    }
    /// Height near a pixel that is there, as a share of the highest of the sheet.
    pub fn high(&self, x: f32, y: f32) -> Option<f32> {
        if !self.at(x, y) { return None }
        self.high.get((y as u32 / 8 * self.w.div_ceil(8) + x as u32 / 8) as usize).map(|&h| f32::from(h) / 255.0)
    }
    pub fn at(&self, x: f32, y: f32) -> bool {
        if x < 0.0 || y < 0.0 || x >= self.w as f32 || y >= self.h as f32 { return false }
        let i = y as usize * self.w as usize + x as usize;
        self.bits[i / 64] >> (i % 64) & 1 == 1
    }
}

/// Colour times alpha, so that filtering leaves no edge.
pub fn premultiply(p: &mut Pixels) { for c in p.px.as_chunks_mut::<4>().0 { let a = u32::from(c[3]); if a < 255 { for v in &mut c[..3] { *v = ((u32::from(*v) * a + 127) / 255) as u8 } } } }

/// Four grey planes, stacked from top to bottom, as the four channels of one picture.
pub fn weave(p: &Pixels) -> Pixels {
    let (w, h) = (p.w as usize, p.h as usize / 4);
    let mut px = vec![0; w * h * 4];
    for plane in 0..4 { let from = &p.px[plane * w * h * 4..][..w * h * 4]; for (to, c) in px.as_chunks_mut::<4>().0.iter_mut().zip(from.as_chunks::<4>().0) { to[plane] = c[0] } }
    Pixels { w: w as u32, h: h as u32, px }
}

/// Half the size in each direction.
pub fn half(p: &Pixels) -> Pixels {
    let (w, h) = ((p.w / 2).max(1) as usize, (p.h / 2).max(1) as usize);
    let (pw, ph) = (p.w as usize, p.h as usize);
    let mut px = Vec::with_capacity(w * h * 4);
    for y in 0..h { let (a, b) = (y * 2 * pw * 4, (y * 2 + 1).min(ph - 1) * pw * 4); for x in 0..w { let (l, r) = (x * 8, (x * 2 + 1).min(pw - 1) * 4); for c in 0..4 { px.push(((u32::from(p.px[a + l + c]) + u32::from(p.px[a + r + c]) + u32::from(p.px[b + l + c]) + u32::from(p.px[b + r + c]) + 2) / 4) as u8) } } }
    Pixels { w: w as u32, h: h as u32, px }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn webp(w: u32, h: u32, alpha: bool, f: impl Fn(u32, u32) -> [u8; 4]) -> Vec<u8> {
        let px: Vec<u8> = (0..w * h).flat_map(|i| { let c = f(i % w, i / w); if alpha { c.to_vec() } else { c[..3].to_vec() } }).collect();
        let mut out = vec![];
        image_webp::WebPEncoder::new(&mut out).encode(&px, w, h, if alpha { image_webp::ColorType::Rgba8 } else { image_webp::ColorType::Rgb8 }).unwrap();
        out
    }

    #[test]
    fn frames_and_poses_follow_the_contract() {
        let s = Sheet::read("dog", r#"{"size":[64,32],"zmax":1.5,"frames":[[0,0,8,8,4,7],[8,0,8,8,4,7],[16,0,8,8,4,7],[24,0,8,8,4,7],[32,0,8,8,4,7],[40,0,8,8,4,7],[48,0,8,8,4,7],[56,0,8,8,4,7],[0,8,8,8,4,7],[8,8,8,8,4,7]],"names":{"bone":3},"anims":{"idle":{"first":0,"n":2,"dirs":5,"fps":4,"loop":true}}}"#).unwrap();
        assert_eq!(s.pose("idle", 1, 0.0), (0, false));
        assert_eq!(s.pose("idle", 0, 0.3), (3, false));
        assert_eq!(s.pose("idle", 2, 0.3), (3, true));
        assert_eq!(s.pose("walk", 5, 0.5), (8, false));
        assert_eq!(s.still("bone", 9.0), Some(3));
        assert_eq!(s.frame(9).foot, (4.0, 7.0));
        assert!(Sheet::read("x", r#"{"size":[1,1],"zmax":1,"frames":[],"names":{"a":0}}"#).is_err());
    }

    #[test]
    fn eight_drawn_sides_are_never_mirrored() {
        let sheet = |dirs: u32| { let frames = vec!["[0,0,8,8,4,7]"; 2 * dirs as usize].join(","); Sheet::read("van", &format!(r#"{{"size":[8,8],"zmax":1,"frames":[{frames}],"anims":{{"idle":{{"first":0,"n":2,"dirs":{dirs},"fps":10,"loop":true}}}}}}"#)).unwrap() };
        let (one, five, eight) = (sheet(1), sheet(5), sheet(8));
        for (row, facing) in [1, 0, 7, 6, 5, 4, 3, 2].into_iter().enumerate() {
            assert_eq!(eight.pose("idle", facing, 0.1), (row as u32 * 2 + 1, false));
            assert_eq!(one.pose("idle", facing, 0.1), (1, false));
            if row < 5 { assert_eq!(five.pose("idle", facing, 0.1), eight.pose("idle", facing, 0.1)) } else { assert!(five.pose("idle", facing, 0.1).1) }
        }
        assert_eq!(eight.anims["idle"].step(2, 9), (15, false));
    }

    #[test]
    fn pictures_decode_and_weave() {
        let c = decode(&webp(6, 4, true, |x, y| [x as u8 * 40, y as u8 * 60, 9, if x == 2 { 0 } else { 255 }])).unwrap();
        let m = Mask::of(&c);
        assert_eq!((c.w, c.h), (6, 4));
        assert!(m.at(1.5, 1.5) && !m.at(2.5, 1.5) && !m.at(6.0, 0.0) && !m.at(-0.1, 0.0));
        let r = weave(&decode(&webp(3, 8, false, |_, y| [y as u8 / 2 * 50 + 10; 4])).unwrap());
        assert_eq!((r.w, r.h, &r.px[..4]), (3, 2, &[10u8, 60, 110, 160][..]));
    }
}

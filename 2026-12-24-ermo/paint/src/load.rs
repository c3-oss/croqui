//! Decodes pictures away from the frame: in threads on a desktop, in a worker in a browser, and between frames where there is no worker.

use crate::sheet::{Mask, Pixels, decode, half, premultiply, weave};
use crate::scene::linear;
use std::borrow::Cow;

/// Sides of the pictures of the ground.
pub const SOIL: u32 = 1024;
pub const SOIL_MIPS: u32 = 7;

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Goal { Sheet(u32), Soil { layer: u32, round: u32 }, /** The relief of a sheet whose colours came first. */ Relief(u32), /** The same for a ground. */ Bumps { layer: u32, round: u32 } }
pub struct Order { pub goal: Goal, pub color: Vec<u8>, pub relief: Vec<u8>, /** The glow of a ground, or the frames of a sheet as four numbers of two bytes each. */ pub more: Vec<u8> }
/// Pictures with their smaller copies, ready for the GPU.
pub struct Done { pub color: Vec<Picture>, pub relief: Vec<Picture>, pub mask: Mask, pub mean: [f32; 3], pub hue: [f32; 3] }
/// A picture that waits here, or outside in the memory of the page, from where it comes in slices.
pub enum Picture { Here(Pixels), #[cfg(target_arch = "wasm32")] Outside { w: u32, h: u32, px: js_sys::Uint8Array } }
impl Picture {
    pub fn size(&self) -> (u32, u32) { match self { Picture::Here(p) => (p.w, p.h), #[cfg(target_arch = "wasm32")] Picture::Outside { w, h, .. } => (*w, *h) } }
    pub fn part(&self, from: usize, to: usize) -> Cow<'_, [u8]> { match self { Picture::Here(p) => Cow::Borrowed(&p.px[from..to]), #[cfg(target_arch = "wasm32")] Picture::Outside { px, .. } => Cow::Owned(px.subarray(from as u32, to as u32).to_vec()) } }
}

fn mean(p: &Pixels, weigh: bool) -> [f32; 3] {
    let (mut sum, mut all) = ([0.0f32; 3], 1e-6);
    for c in p.px.as_chunks::<4>().0.iter().step_by(37) {
        let v = [0, 1, 2].map(|i| linear(f32::from(c[i]) / 255.0));
        let w = if weigh { v[0].max(v[1]).max(v[2]) } else { 1.0 };
        for i in 0..3 { sum[i] += v[i] * w }
        all += w;
    }
    sum.map(|v| v / all)
}
/// How bright the paint of a sheet is, where it is not empty. White patches count only as far as they are lit in the dark, see `skin_of` in the shaders.
fn paint_of(p: &Pixels) -> f32 {
    let all: Vec<f32> = p.px.as_chunks::<4>().0.iter().step_by(37).filter(|c| c[3] > 200).map(|c| { let [r, g, b] = [0, 1, 2].map(|i| linear(f32::from(c[i]) / 255.0)); r * 0.25 + g * 0.64 + b * 0.11 }).collect();
    let mean = |most: f32| all.iter().map(|v| v.min(most)).sum::<f32>() / all.len().max(1) as f32;
    (0..4).fold(mean(1.0), |m, _| mean(3.5 * m))
}
fn fit(p: Pixels, side: u32) -> Pixels {
    if (p.w, p.h) == (side, side) || p.w == 0 { return p }
    let mut px = Vec::with_capacity((side * side * 4) as usize);
    for y in 0..side { for x in 0..side {
        let (u, v) = ((x as f32 + 0.5) * p.w as f32 / side as f32 - 0.5, (y as f32 + 0.5) * p.h as f32 / side as f32 - 0.5);
        let (i, j) = (u.floor(), v.floor());
        let at = |a: f32, b: f32, c: usize| f32::from(p.px[(((j + b).rem_euclid(p.h as f32)) as usize * p.w as usize + (i + a).rem_euclid(p.w as f32) as usize) * 4 + c]);
        for c in 0..4 { let (f, g) = (u - i, v - j); px.push(((at(0.0, 0.0, c) * (1.0 - f) + at(1.0, 0.0, c) * f) * (1.0 - g) + (at(0.0, 1.0, c) * (1.0 - f) + at(1.0, 1.0, c) * f) * g + 0.5) as u8) }
    } }
    Pixels { w: side, h: side, px }
}
fn chain(p: Pixels, n: u32) -> Vec<Pixels> { let mut all = vec![p]; for _ in 1..n { let next = half(&all[all.len() - 1]); all.push(next) } all }

/// The files of the forge hold color divided by alpha once too often, so that edges are nearly white. Beams and halos were tuned as they are:
/// they glow, or as long as no relief says so, nothing in their frame is solid.
fn calm(p: &mut Pixels, relief: Option<&Pixels>, frames: &[u8]) {
    let table: Vec<f32> = (0..256).map(|a| (a as f32 / 255.0).powf(0.65)).collect();
    let (w, h) = (p.w as usize, p.h as usize);
    let whole = [[0, 0, w, h]];
    let parts: Vec<[usize; 4]> = if relief.is_some() { whole.to_vec() } else { frames.as_chunks::<8>().0.iter().map(|b| [0, 2, 4, 6].map(|i| usize::from(u16::from_le_bytes([b[i], b[i + 1]])))).collect() };
    for [x, y, across, down] in parts {
        let (ends, rows) = ((x + across).min(w), y.min(h)..(y + down).min(h));
        if x >= ends { continue }
        let row = |y: usize| (y * w + x) * 4..(y * w + ends) * 4;
        if relief.is_none() && !rows.clone().any(|y| p.px[row(y)].as_chunks::<4>().0.iter().any(|c| c[3] > 249)) { continue }
        for y in rows { for (i, c) in p.px[row(y)].as_chunks_mut::<4>().0.iter_mut().enumerate() {
            let a = usize::from(c[3]);
            if a == 0 || a == 255 || relief.is_some_and(|r| r.px.get((y / 2 * r.w as usize + (x + i) / 2) * 4 + 3).is_some_and(|&g| g > 25)) { continue }
            for v in &mut c[..3] { *v = (f32::from(*v) * table[a]) as u8 }
        } }
    }
}

pub fn make(o: Order) -> Result<Done, String> {
    let relief = if o.relief.is_empty() { None } else { Some(weave(&decode(&o.relief)?)) };
    let all = |p: Vec<Pixels>| p.into_iter().map(Picture::Here).collect::<Vec<_>>();
    let bumps = |r: Option<Pixels>| r.map_or(vec![], |r| all(chain(fit(r, SOIL / 2), SOIL_MIPS - 1)));
    match o.goal {
        Goal::Relief(_) => {
            let relief = relief.ok_or("a relief without a picture")?;
            let mut mask = Mask { w: relief.w * 2, h: relief.h * 2, ..Mask::default() };
            mask.raise(&relief);
            Ok(Done { color: vec![], relief: all(vec![relief]), mask, mean: [0.0; 3], hue: [0.0; 3] })
        }
        Goal::Bumps { .. } => Ok(Done { color: vec![], relief: bumps(relief), mask: Mask::default(), mean: [0.0; 3], hue: [0.0; 3] }),
        Goal::Sheet(_) => {
            let mut color = decode(&o.color)?;
            let (mut mask, bright) = (Mask::of(&color), paint_of(&color));
            if let Some(r) = &relief { mask.raise(r) }
            calm(&mut color, relief.as_ref(), &o.more);
            premultiply(&mut color);
            Ok(Done { color: all(vec![color]), relief: all(relief.into_iter().collect()), mask, mean: [bright; 3], hue: [0.0; 3] })
        }
        Goal::Soil { .. } => {
            let color = decode(&o.color)?;
            let middle = mean(&color, false);
            let mut color = fit(color, SOIL);
            let mut hue = [0.0; 3];
            for c in color.px.as_chunks_mut::<4>().0 { c[3] = 0 }
            if !o.more.is_empty() {
                let glow = decode(&o.more)?;
                hue = mean(&glow, true);
                let top = hue.iter().fold(1e-4f32, |m, &v| m.max(v));
                hue = hue.map(|v| v / top);
                for (c, g) in color.px.as_chunks_mut::<4>().0.iter_mut().zip(fit(glow, SOIL).px.as_chunks::<4>().0) { c[3] = g[0].max(g[1]).max(g[2]) }
            }
            Ok(Done { color: all(chain(color, SOIL_MIPS)), relief: bumps(relief), mask: Mask::default(), mean: middle, hue })
        }
    }
}

#[cfg(not(target_arch = "wasm32"))]
pub struct Loader { orders: std::sync::mpsc::Sender<Order>, done: std::sync::mpsc::Receiver<(Goal, Result<Done, String>)>, pub waiting: usize }
#[cfg(not(target_arch = "wasm32"))]
impl Default for Loader {
    fn default() -> Self {
        use std::sync::{Arc, Mutex, mpsc::{channel, sync_channel}};
        // Pictures are large once they are decoded, so only a few wait for their turn.
        let ((orders, inbox), (outbox, done)) = (channel::<Order>(), sync_channel(2));
        let inbox = Arc::new(Mutex::new(inbox));
        for _ in 0..2 {
            let (inbox, outbox) = (inbox.clone(), outbox.clone());
            std::thread::spawn(move || loop {
                let Ok(o) = inbox.lock().expect("no reader panics while it waits").recv() else { return };
                if outbox.send((o.goal, make(o))).is_err() { return }
            });
        }
        Loader { orders, done, waiting: 0 }
    }
}
#[cfg(not(target_arch = "wasm32"))]
impl Loader {
    pub fn ask(&mut self, o: Order) { self.waiting += 1; let _ = self.orders.send(o); }
    pub fn next(&mut self) -> Option<(Goal, Result<Done, String>)> { let d = self.done.try_recv().ok(); if d.is_some() { self.waiting -= 1 } d }
    /// Waits for the next picture, if any is on its way.
    pub fn wait(&mut self) -> Option<(Goal, Result<Done, String>)> { if self.waiting == 0 { return None } self.waiting -= 1; self.done.recv().ok() }
}

#[cfg(target_arch = "wasm32")]
pub use page::Loader;

/// The worker, `web/pictures.js`, runs the same program as the page and calls [`page::ermo_pictures`].
#[cfg(target_arch = "wasm32")]
mod page {
    use super::{Done, Goal, Order, Picture, make};
    use crate::sheet::Mask;
    use js_sys::{Array, Float32Array, Uint8Array};
    use std::{cell::RefCell, collections::VecDeque, rc::Rc};
    use wasm_bindgen::{JsCast, JsValue, closure::Closure, prelude::wasm_bindgen};
    use web_sys::{MessageEvent, Worker, WorkerOptions, WorkerType};

    #[wasm_bindgen]
    extern "C" {
        type Program;
        #[wasm_bindgen(method, getter)]
        fn url(this: &Program) -> String;
        #[wasm_bindgen(thread_local_v2, js_namespace = import, js_name = meta)]
        static PROGRAM: Program;
    }

    /// Orders that the worker has at once.
    const AHEAD: usize = 2;

    /// Numbers first, then the bytes of every picture, the mask and its heights. A list of one word is what went wrong.
    #[wasm_bindgen]
    pub fn ermo_pictures(kind: u8, color: Vec<u8>, relief: Vec<u8>, more: Vec<u8>) -> Array {
        let goal = match kind { 0 => Goal::Sheet(0), 1 => Goal::Soil { layer: 0, round: 0 }, 2 => Goal::Relief(0), _ => Goal::Bumps { layer: 0, round: 0 } };
        let out = Array::new();
        match make(Order { goal, color, relief, more }) {
            Err(e) => { out.push(&JsValue::from_str(&e)); }
            Ok(d) => {
                let mut head = vec![d.color.len() as f32, d.mask.w as f32, d.mask.h as f32];
                head.extend(d.mean); head.extend(d.hue);
                let all: Vec<Picture> = d.color.into_iter().chain(d.relief).collect();
                for p in &all { let (w, h) = p.size(); head.extend([w as f32, h as f32]) }
                out.push(&Float32Array::from(&head[..]));
                for p in all { let (w, h) = p.size(); out.push(&Uint8Array::from(&*p.part(0, (w * h * 4) as usize))); }
                out.push(&Uint8Array::from(bytemuck::cast_slice::<u64, u8>(&d.mask.bits)));
                out.push(&Uint8Array::from(&d.mask.high[..]));
            }
        }
        out
    }
    fn read(from: &Array) -> Result<Done, String> {
        if let Some(e) = from.get(0).as_string() { return Err(e) }
        let head = from.get(0).dyn_into::<Float32Array>().map_err(|_| "the worker said something else")?.to_vec();
        let bytes = |i: usize| from.get(i as u32).unchecked_into::<Uint8Array>();
        let mut all: Vec<Picture> = head[9..].as_chunks::<2>().0.iter().enumerate().map(|(i, s)| Picture::Outside { w: s[0] as u32, h: s[1] as u32, px: bytes(i + 1) }).collect();
        let n = all.len();
        let bits = bytes(n + 1).to_vec().as_chunks::<8>().0.iter().map(|b| u64::from_le_bytes(*b)).collect();
        let relief = all.split_off(head[0] as usize);
        Ok(Done { color: all, relief, mask: Mask { w: head[1] as u32, h: head[2] as u32, bits, high: bytes(n + 2).to_vec() }, mean: [head[3], head[4], head[5]], hue: [head[6], head[7], head[8]] })
    }

    struct Hand { worker: Worker, said: Rc<RefCell<VecDeque<Option<Array>>>>, _ears: [Closure<dyn FnMut(MessageEvent)>; 2] }
    impl Hand {
        fn hire() -> Result<Hand, JsValue> {
            let kind = WorkerOptions::new();
            kind.set_type(WorkerType::Module);
            // It lies beside the program, which need not be the folder of the page.
            let url = PROGRAM.with(|p| p.url());
            let worker = Worker::new_with_options(&format!("{}/pictures.js", url.rsplit_once('/').map_or(".", |u| u.0)), &kind)?;
            let said = Rc::new(RefCell::new(VecDeque::new()));
            let (a, b) = (said.clone(), said.clone());
            let ears = [Closure::<dyn FnMut(MessageEvent)>::new(move |e: MessageEvent| a.borrow_mut().push_back(e.data().dyn_into::<Array>().ok())), Closure::<dyn FnMut(MessageEvent)>::new(move |_| b.borrow_mut().push_back(None))];
            worker.set_onmessage(Some(ears[0].as_ref().unchecked_ref()));
            worker.set_onerror(Some(ears[1].as_ref().unchecked_ref()));
            worker.post_message(&Array::of1(&wasm_bindgen::module()))?;
            Ok(Hand { worker, said, _ears: ears })
        }
        fn give(&self, o: &Order) -> Result<(), JsValue> { self.worker.post_message(&Array::of4(&match o.goal { Goal::Sheet(_) => 0, Goal::Soil { .. } => 1, Goal::Relief(_) => 2, Goal::Bumps { .. } => 3 }.into(), &Uint8Array::from(&o.color[..]), &Uint8Array::from(&o.relief[..]), &Uint8Array::from(&o.more[..]))) }
    }

    pub struct Loader { hand: Option<Hand>, orders: VecDeque<Order>, given: usize, pub waiting: usize }
    impl Default for Loader { fn default() -> Self { Loader { hand: Hand::hire().ok(), orders: VecDeque::new(), given: 0, waiting: 0 } } }
    impl Loader {
        pub fn ask(&mut self, o: Order) { self.waiting += 1; self.orders.push_back(o) }
        pub fn next(&mut self) -> Option<(Goal, Result<Done, String>)> {
            if let Some(hand) = &self.hand {
                let said = hand.said.borrow_mut().pop_front();
                match said {
                    // It answers in the order in which it was asked.
                    Some(Some(a)) => { let o = self.orders.pop_front()?; self.given -= 1; self.waiting -= 1; return Some((o.goal, read(&a))) }
                    None if self.orders.iter().skip(self.given).take(AHEAD - self.given).all(|o| hand.give(o).is_ok()) => { self.given = self.orders.len().min(AHEAD); return None }
                    // No worker here, or it has gone: the page does it all by itself.
                    _ => { hand.worker.terminate(); (self.hand, self.given) = (None, 0) }
                }
            }
            let o = self.orders.pop_front()?;
            self.waiting -= 1;
            Some((o.goal, make(o)))
        }
    }
}

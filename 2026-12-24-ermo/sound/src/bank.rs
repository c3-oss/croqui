//! Recordings in Ogg Vorbis, opened a little at a time so that no picture waits for them.

use crate::list::LIST;
use std::collections::{BTreeSet, VecDeque};
use std::sync::Arc;
use std::time::Duration;
use symphonia::core::codecs::audio::AudioDecoder;
use symphonia::core::formats::probe::Hint;
use symphonia::core::formats::{FormatReader, TrackType};
use symphonia::core::io::MediaSourceStream;
use web_time::Instant;

/// The bytes of a file, shared.
#[derive(Clone)]
pub struct File(pub Arc<[u8]>);
impl AsRef<[u8]> for File { fn as_ref(&self) -> &[u8] { &self.0 } }

/// A whole recording: a list for each side, or a single one for both.
#[derive(Clone, Default)]
pub struct Take { pub rate: f32, pub sides: Vec<Vec<i16>> }

impl Take {
    pub fn len(&self) -> usize { self.sides.first().map_or(0, Vec::len) }
    pub fn is_empty(&self) -> bool { self.len() == 0 }

    /// What the recording holds between its points, on a curve through the four around it.
    pub fn at(&self, side: usize, place: f64) -> f32 {
        let all = &self.sides[side.min(self.sides.len() - 1)];
        let (i, t) = (place as usize, place.fract() as f32);
        let get = |i: usize| all.get(i).map_or(0.0, |&v| f32::from(v) / 32768.0);
        curve(if i == 0 { get(0) } else { get(i - 1) }, get(i), get(i + 1), get(i + 2), t)
    }
}

fn curve(a: f32, b: f32, c: f32, d: f32, t: f32) -> f32 {
    let (e, f) = ((c - a) * 0.5, (d - b) * 0.5);
    ((2.0 * (b - c) + e + f) * t + 3.0 * (c - b) - 2.0 * e - f) * t * t + e * t + b
}

/// A file on its way from Vorbis to numbers.
pub struct Reader { file: Box<dyn FormatReader>, decoder: Box<dyn AudioDecoder>, pub rate: f32, pub part: Vec<Vec<f32>> }

impl Reader {
    pub fn new(bytes: File) -> Option<Reader> {
        let source = MediaSourceStream::new(Box::new(std::io::Cursor::new(bytes)), Default::default());
        let file = symphonia::default::get_probe().probe(&Hint::new(), source, Default::default(), Default::default()).ok()?;
        let params = file.default_track(TrackType::Audio)?.codec_params.as_ref()?.audio()?.clone();
        let decoder = symphonia::default::get_codecs().make_audio_decoder(&params, &Default::default()).ok()?;
        Some(Reader { file, decoder, rate: params.sample_rate? as f32, part: vec![] })
    }
    /// Reads the next piece into `part`. False when there is none.
    pub fn go_on(&mut self) -> bool {
        let Ok(Some(packet)) = self.file.next_packet() else { return false };
        match self.decoder.decode(&packet) { Ok(sound) => sound.copy_to_vecs_planar(&mut self.part), Err(_) => self.part.iter_mut().for_each(Vec::clear) }
        true
    }
}

struct Waiting { entry: usize, take: usize, file: File, turn: (u8, usize) }

/// Files that become takes: single sounds before loops, what was asked for before the rest, short ones before long ones.
#[derive(Default)]
pub struct Bank { files: Vec<Waiting>, open: Option<(usize, usize, Reader, Take)>, asked: BTreeSet<usize> }

impl Bank {
    pub fn push(&mut self, entry: usize, take: usize, file: File) {
        let e = &LIST[entry];
        let lane = match (e.takes == 0, self.asked.contains(&entry)) {
            (false, true) => 0,
            (false, false) => if e.common() { 1 } else { 2 },
            (true, true) => 3,
            (true, false) => 4,
        };
        self.files.push(Waiting { entry, take, turn: (lane, file.0.len()), file });
    }
    /// Brings an entry before others of its kind, also when its files come later.
    pub fn hurry(&mut self, entry: usize) {
        if !self.asked.insert(entry) { return }
        for f in self.files.iter_mut().filter(|f| f.entry == entry) { f.turn.0 = if LIST[entry].takes == 0 { 3 } else { 0 } }
    }
    pub fn waits(&self) -> usize { self.files.len() + usize::from(self.open.is_some()) }

    /// Works until `budget` is spent, a piece at the least. The answer is every recording that became whole, with its entry and its take.
    pub fn work(&mut self, budget: Duration) -> Vec<(usize, usize, Arc<Take>)> {
        let mut whole = vec![];
        if self.waits() == 0 { return whole }
        let began = Instant::now();
        loop {
            if let Some((_, _, reader, take)) = &mut self.open {
                if reader.go_on() {
                    take.sides.resize(reader.part.len().max(take.sides.len()), vec![]);
                    for (all, new) in take.sides.iter_mut().zip(&reader.part) { all.extend(new.iter().map(|v| (v * 32767.0) as i16)) }
                } else if let Some((entry, number, _, take)) = self.open.take() && !take.is_empty() { whole.push((entry, number, Arc::new(take))) }
            } else {
                let Some(i) = (0..self.files.len()).min_by_key(|&i| self.files[i].turn) else { return whole };
                let f = self.files.swap_remove(i);
                self.open = Reader::new(f.file).map(|r| { let rate = r.rate; (f.entry, f.take, r, Take { rate, sides: vec![] }) });
            }
            if began.elapsed() >= budget { return whole }
        }
    }
}

/// Seconds in which the end of a loop runs into its start.
pub const BLEND: f32 = 2.0;

/// A long recording read while it sounds, at the rate of the device. A loop never ends.
pub struct Flow { file: File, reader: Option<Reader>, loops: bool, rate: f32, raw: VecDeque<[f32; 2]>, place: f64, out: VecDeque<[f32; 2]>, tail: Vec<[f32; 2]>, turns: u32 }

impl Flow {
    pub fn new(file: File, loops: bool, rate: f32) -> Flow { Flow { reader: Reader::new(file.clone()), file, loops, rate, raw: VecDeque::new(), place: 0.0, out: VecDeque::new(), tail: vec![], turns: 0 } }
    pub fn over(&self) -> bool { self.reader.is_none() && self.out.is_empty() }

    /// Adds `into.len()` moments to `into`. False when the recording ended before that.
    pub fn read(&mut self, into: &mut [[f32; 2]]) -> bool {
        let blend = (BLEND * self.rate) as usize;
        let hold = if self.loops { blend } else { 0 };
        while self.out.len() < into.len() + hold && self.reader.is_some() { self.more(blend) }
        for v in into.iter_mut() { match self.out.pop_front() { Some(s) => { v[0] += s[0]; v[1] += s[1] } None => return false } }
        true
    }

    fn more(&mut self, blend: usize) {
        let Some(r) = &mut self.reader else { return };
        let going = r.go_on();
        if going && let Some(left) = r.part.first() { let right = r.part.get(1).unwrap_or(left); self.raw.extend(left.iter().zip(right).map(|(&l, &r)| [l, r])) }
        let step = f64::from(r.rate / self.rate);
        while self.place + 3.0 < self.raw.len() as f64 {
            let (i, t) = (self.place as usize, self.place.fract() as f32);
            let mut s = [0, 1].map(|k| curve(self.raw[i.saturating_sub(1)][k], self.raw[i][k], self.raw[i + 1][k], self.raw[i + 2][k], t));
            if let Some(old) = self.tail.pop() {
                let part = 1.0 - self.tail.len() as f32 / blend as f32;
                let (up, down) = (part * std::f32::consts::FRAC_PI_2).sin_cos();
                s = [s[0] * up + old[0] * down, s[1] * up + old[1] * down];
            }
            self.out.push_back(s);
            self.place += step;
        }
        let used = (self.place as usize).saturating_sub(1);
        if used > 0 { self.raw.drain(..used); self.place -= used as f64 }
        if going { return }
        self.reader = None;
        if self.loops && self.out.len() > blend {
            self.tail = self.out.split_off(self.out.len() - blend).into_iter().rev().collect();
            self.raw.clear();
            self.place = 0.0;
            self.turns += 1;
            self.reader = Reader::new(self.file.clone());
        }
    }
}

//! What comes as files: sheets, ground, sounds, maps and pictures of the interface.

use crate::files::Files;
use paint::{Material, Painter, SheetId};
use rules::Map;
use std::collections::{HashMap, HashSet, VecDeque};
use std::sync::Arc;

enum Sheet { Coming([Option<Vec<u8>>; 3]), /** Its relief is still to come. */ Bare(SheetId), There(SheetId), Missing }

/// What was read for the rest of the client.
pub enum News { Map(String, Result<Box<Map>, String>), Picture(String, Option<Vec<u8>>), Sound(String, Vec<u8>) }

pub struct Art {
    files: Files,
    /// Path and mark of everything the server has. `None` until the list came.
    list: Option<HashMap<String, String>>,
    /// Asked for before the list came.
    early: Vec<String>,
    sheets: HashMap<String, Sheet>,
    grounds: HashMap<String, [Option<Arc<Vec<u8>>>; 3]>,
    /// What the map that is being entered cannot do without: sheets and grounds.
    needs: Vec<String>,
    needed: usize,
    land: Option<Arc<Map>>,
    laid: bool,
    /// The map that is being entered.
    road: String,
    /// What stands in sight, and what lives there. Pictures go before their reliefs, and the first before the second.
    first: HashSet<String>,
    second: HashSet<String>,
    sounds: HashSet<String>,
    /// Sounds that go with the first pictures.
    soon: HashSet<String>,
    /// Sheets of the map that are far off, the nearest first.
    rest: Vec<String>,
    news: VecDeque<News>,
    /// Pictures of the interface that were asked for.
    pictures: HashSet<String>,
    /// Whether the small picture of the title is still to come.
    small: bool,
    /// Sounds that are on their way.
    singing: usize,
    pub what: String,
}

const PARTS: [&str; 3] = [".json", ".webp", ".relief.webp"];

impl Art {
    pub fn new(host: &str) -> Art {
        let mut files = Files::new(host);
        files.want("/files.json");
        Art { files, list: None, early: vec![], sheets: HashMap::new(), grounds: HashMap::new(), needs: vec![], needed: 0, land: None, laid: false, road: String::new(), first: HashSet::new(), second: HashSet::new(), sounds: HashSet::new(), soon: HashSet::new(), rest: vec![], news: VecDeque::new(), pictures: HashSet::new(), small: false, singing: 0, what: String::new() }
    }

    /// Asks again what there is: new files may have come since.
    pub fn refresh(&mut self) { if !self.files.plain() { self.files.want("/files.json") } }

    fn ask(&mut self, path: &str) -> bool {
        let Some(list) = &self.list else { self.early.push(path.into()); return true };
        let Some(mark) = list.get(path) else { return false };
        self.files.want(format!("/{path}?v={mark}"));
        if path.starts_with("audio/") { self.singing += 1 }
        true
    }

    /// Wants a sheet such as `props/verge` and says where it is, if it is there.
    pub fn sheet(&mut self, name: &str) -> Option<SheetId> {
        match self.sheets.get(name) {
            Some(Sheet::There(id) | Sheet::Bare(id)) => return Some(*id),
            Some(_) => return None,
            None => {}
        }
        if name.is_empty() || self.list.is_none() { return None }
        if PARTS[..2].iter().all(|p| self.list.as_ref().is_some_and(|l| l.contains_key(&format!("art/{name}{p}")))) {
            let mut parts = [None, None, None];
            for (i, p) in PARTS.iter().enumerate() { if !self.ask(&format!("art/{name}{p}")) { parts[i] = Some(vec![]) } }
            self.sheets.insert(name.into(), Sheet::Coming(parts));
        } else { self.sheets.insert(name.into(), Sheet::Missing); }
        None
    }
    pub fn has(&self, name: &str) -> bool { self.list.as_ref().is_some_and(|l| l.contains_key(&format!("art/{name}.json"))) }
    /// Whether nothing more will come of a sheet.
    pub fn missing(&self, name: &str) -> bool { matches!(self.sheets.get(name), Some(Sheet::Missing)) }
    pub fn known(&self) -> bool { self.list.is_some() }

    pub fn map(&mut self, id: &str) { self.refresh(); self.land = None; self.laid = false; self.needs.clear(); self.needed = 0; self.rest.clear(); self.road = id.into(); self.ahead(id) }
    pub fn ahead(&mut self, id: &str) {
        let path = format!("maps/{id}.json");
        // A server may have a newer map than its last list says.
        if !self.files.plain() { self.files.want(format!("/{path}")) } else if !self.ask(&path) { self.lost(&path) }
    }
    /// Begins with what somebody who enters a map will see.
    pub fn begin(&mut self, map: &Map, first: &[String], second: &[String]) {
        let grounds = map.ground.materials.iter().filter(|m| !bare(m));
        self.first = grounds.clone().map(|m| format!("ground/{m}")).chain(first.iter().cloned()).collect();
        self.second = second.iter().cloned().collect();
        for m in grounds { self.ground(m) }
        for s in first.iter().chain(second) { self.sheet(s); }
        self.files.mix();
    }
    /// Wants a sheet with the first ones.
    pub fn front(&mut self, name: &str) { if self.first.insert(name.into()) { self.files.mix() } self.sheet(name); }
    fn ground(&mut self, m: &str) {
        if bare(m) || self.grounds.contains_key(m) { return }
        let mut parts = [None, None, None];
        for (i, p) in [".webp", ".relief.webp", ".glow.webp"].iter().enumerate() { if !self.ask(&format!("art/ground/{m}{p}")) || self.list.is_none() { parts[i] = Some(Arc::default()) } }
        self.grounds.insert(m.into(), parts);
    }
    pub fn picture(&mut self, path: &str) { if self.pictures.insert(path.into()) && !self.ask(&format!("art/{path}")) { self.news.push_back(News::Picture(path.into(), None)) } }
    /// Fetches the title: first the small picture that the page showed while the program came, which the browser still has, then the real one.
    pub fn title(&mut self) { self.small = true; self.files.want("/title.webp"); self.picture("ui/title.webp") }
    pub fn titled(&self) -> bool { !self.small }
    pub fn sound(&mut self, name: &str) { if self.sounds.insert(name.into()) { self.ask(&format!("audio/{name}.ogg")); } }
    /// Fetches a sound before all others.
    pub fn sooner(&mut self, name: &str) { if self.soon.insert(name.into()) { self.files.mix() } self.sound(name) }

    /// Lays a map out. It waits for its ground and for the pictures of `first`.
    pub fn enter(&mut self, map: Arc<Map>, [first, second, rest]: [Vec<String>; 3]) {
        self.begin(&map, &first, &second);
        self.needs = map.ground.materials.iter().filter(|m| !bare(m)).map(|m| format!("ground/{m}")).chain(first).collect();
        self.needed = self.needs.len();
        self.rest = rest;
        self.land = Some(map);
        self.laid = false;
    }

    /// Puts what is still far off in order again, the nearest first. Nothing happens when all is here.
    pub fn nearer(&mut self, order: impl FnOnce() -> Vec<String>) {
        if self.rest.is_empty() { return }
        let order = order();
        self.rest.sort_by_key(|s| order.iter().position(|o| o == s).unwrap_or(usize::MAX));
    }

    fn settled(&self, need: &str) -> bool {
        if let Some(g) = need.strip_prefix("ground/") { return self.grounds.get(g).is_none_or(|p| p[0].is_some() && p[2].is_some()) }
        !matches!(self.sheets.get(need), Some(Sheet::Coming(_)))
    }
    /// Whether everything in sight is here, with its relief.
    pub fn whole(&self, painter: &Painter) -> bool {
        painter.loading() == 0 && self.first.iter().chain(&self.second).all(|n| match n.strip_prefix("ground/") {
            Some(g) => self.grounds.get(g).is_none_or(|p| p[1].is_some()),
            None => !matches!(self.sheets.get(n), Some(Sheet::Coming(_) | Sheet::Bare(_))),
        })
    }

    /// Share of what the map needs that is here, 0 to 1.
    pub fn done(&self, painter: &Painter) -> f32 {
        if !self.laid && self.land.is_none() { return 0.0 }
        let waits = self.needs.iter().filter(|n| !self.settled(n)).count() + self.needs.iter().filter(|n| matches!(self.sheets.get(*n), Some(Sheet::There(id) | Sheet::Bare(id)) if !painter.ready(*id))).count();
        let all = self.needed.max(1) as f32;
        if waits == 0 && self.laid { 1.0 } else { ((all - waits as f32) / all * 0.98).clamp(0.02, 0.98) }
    }
    /// Files that are to be seen and are not here yet. What is still far off does not count.
    pub fn unseen(&self) -> usize { self.files.left() - self.singing }
    pub fn left(&self) -> usize { self.files.left() + self.rest.len() }

    /// Takes in what arrived. Once a picture.
    pub fn pump(&mut self, painter: &mut Painter) -> Vec<News> {
        while self.laid && !self.rest.is_empty() && self.unseen() < 6 && painter.loading() < 3 { let s = self.rest.remove(0); self.sheet(&s); }
        self.files.send(|p| rank(p, &self.road, &self.first, &self.second, &self.soon));
        for _ in 0..12 {
            let Some((path, got)) = self.files.take() else { break };
            self.took(&path, got, painter);
        }
        if let Some(map) = &self.land && !self.laid && self.needs.iter().filter(|n| n.starts_with("ground/")).all(|n| self.settled(n)) {
            let materials = map.ground.materials.iter().map(|m| {
                let part = |i: usize| self.grounds.get(m).and_then(|g| g[i].as_ref()).map(|b| b.to_vec()).unwrap_or_default();
                Material::named(m, part(0), part(1)).glowing(part(2))
            }).collect();
            if let Err(e) = map.cells().and_then(|cells| painter.set_ground(materials, map.w as u32, map.h as u32, &cells)) { crate::say(&e) }
            self.laid = true;
        }
        self.news.drain(..).collect()
    }

    fn took(&mut self, path: &str, got: Result<Vec<u8>, String>, painter: &mut Painter) {
        let path = path.split('?').next().unwrap_or(path).trim_start_matches('/');
        self.what = path.rsplit('/').next().unwrap_or(path).split('.').next().unwrap_or("").replace('_', " ");
        if path == "files.json" {
            match got.and_then(|b| serde_json::from_slice::<HashMap<String, String>>(&b).map_err(|e| e.to_string())) {
                Ok(list) => {
                    // What was missing may be there by now.
                    self.sheets.retain(|_, s| !matches!(s, Sheet::Missing));
                    self.list = Some(list);
                    for p in std::mem::take(&mut self.early) { if !self.ask(&p) { self.lost(&p) } }
                }
                Err(e) => {
                    crate::say(&e);
                    if self.list.is_some() { return }
                    // The browser had kept the page, and the folder of its program has made way for a newer one.
                    #[cfg(target_arch = "wasm32")]
                    if self.files.plain() && e.starts_with("404") { crate::page::veil(None, ""); return }
                    self.files.want("/files.json");
                }
            }
            return;
        }
        if let Some(name) = path.strip_prefix("maps/") {
            let name = name.trim_end_matches(".json");
            let map = got.and_then(|b| String::from_utf8(b).map_err(|e| e.to_string())).and_then(|t| Map::read(&t));
            self.news.push_back(News::Map(name.into(), map.map(Box::new)));
            return;
        }
        if path == "title.webp" { if std::mem::take(&mut self.small) && let Ok(b) = got { self.news.push_back(News::Picture("ui/title.webp".into(), Some(b))) } return }
        if path == "art/ui/title.webp" { self.small = false }
        if let Err(e) = &got { crate::say(e) }
        let bytes = got.ok();
        if let Some(name) = path.strip_prefix("audio/") { self.singing = self.singing.saturating_sub(1); if let Some(b) = bytes { self.news.push_back(News::Sound(name.trim_end_matches(".ogg").into(), b)) } return }
        let Some(art) = path.strip_prefix("art/") else { return };
        if let Some(g) = art.strip_prefix("ground/") {
            let (name, part) = if let Some(n) = g.strip_suffix(".relief.webp") { (n, 1) } else if let Some(n) = g.strip_suffix(".glow.webp") { (n, 2) } else { (g.trim_end_matches(".webp"), 0) };
            let Some(slot) = self.grounds.get_mut(name) else { return };
            let bytes = Arc::new(bytes.unwrap_or_default());
            if part == 1 && self.laid && !bytes.is_empty() { painter.ground_relief(name, bytes.to_vec()) }
            slot[part] = Some(bytes);
            return;
        }
        let split = if let Some(n) = art.strip_suffix(".relief.webp") { Some((n, 2)) } else if let Some(n) = art.strip_suffix(".webp") { Some((n, 1)) } else { art.strip_suffix(".json").map(|n| (n, 0)) };
        if let Some((name, part)) = split && let Some(sheet @ (Sheet::Coming(_) | Sheet::Bare(_))) = self.sheets.get_mut(name) {
            let bytes = bytes.unwrap_or_default();
            match sheet {
                Sheet::Bare(id) => { if !bytes.is_empty() { painter.add_relief(*id, bytes) } *sheet = Sheet::There(*id) }
                Sheet::Coming(parts) => {
                    parts[part] = Some(bytes);
                    let enough = parts[2].is_some() || self.first.contains(name) || self.second.contains(name);
                    let ([Some(json), Some(color), relief], true) = (&mut *parts, enough) else { return };
                    let made = if json.is_empty() || color.is_empty() { Err(format!("{name} is not whole")) } else {
                        let relief = match relief.take() { Some(r) if r.is_empty() => Some(flat(json)), r => r };
                        let bare = relief.is_none();
                        painter.add_sheet(name, std::mem::take(color), relief.unwrap_or_default(), &String::from_utf8_lossy(json)).map(|id| if bare { Sheet::Bare(id) } else { Sheet::There(id) })
                    };
                    *sheet = made.unwrap_or_else(|e| { crate::say(&e); Sheet::Missing });
                }
                _ => {}
            }
            return;
        }
        self.news.push_back(News::Picture(art.into(), bytes));
    }

    fn lost(&mut self, path: &str) {
        if let Some(art) = path.strip_prefix("art/") { self.news.push_back(News::Picture(art.into(), None)) }
        if let Some(map) = path.strip_prefix("maps/") { self.news.push_back(News::Map(map.trim_end_matches(".json").into(), Err(format!("there is no {path}")))) }
    }

    /// Forgets the sheets that a new map does not use, so that memory does not grow from road to road.
    pub fn keep(&mut self, used: &HashSet<String>, painter: &mut Painter) {
        self.sheets.retain(|name, s| match s { Sheet::There(id) | Sheet::Bare(id) if !used.contains(name) && name.starts_with("props/") => { painter.drop_sheet(*id); false } _ => true });
    }
}

/// What goes first over a slow line: the map that is entered, the interface, what is in sight, what lives there, other maps, what is far off, sounds, music.
fn rank(path: &str, road: &str, first: &HashSet<String>, second: &HashSet<String>, soon: &HashSet<String>) -> u8 {
    let path = path.trim_start_matches('/');
    let name = |p: &str| p.split(['.', '?']).next().unwrap_or(p).to_string();
    if let Some(s) = path.strip_prefix("audio/") { return if soon.contains(&name(s)) { 2 } else if s.starts_with("music/") { 9 } else if s.starts_with("amb/") || s.starts_with("loop/") { 8 } else { 7 } }
    if let Some(m) = path.strip_prefix("maps/") { return if name(m) == road { 0 } else { 4 } }
    let Some(art) = path.strip_prefix("art/") else { return 0 };
    let (sheet, relief) = (name(art), u8::from(art.contains(".relief.")));
    if first.contains(&sheet) { 2 + relief * 2 } else if second.contains(&sheet) { 3 + relief * 2 } else if ["props/", "people/", "beasts/", "ground/"].iter().any(|k| art.starts_with(k)) { 6 } else { 1 }
}

/// Ground without a picture.
fn bare(m: &str) -> bool { m == "void" || m.ends_with("water") }

/// Icons have no relief of their own: they lie flat and face the viewer.
fn flat(json: &[u8]) -> Vec<u8> {
    let [w, h] = serde_json::from_slice::<serde_json::Value>(json).ok().and_then(|v| Some([v["size"][0].as_u64()? / 2, v["size"][1].as_u64()? / 2])).unwrap_or([1, 1]).map(|v| v.max(1) as usize);
    let planes: Vec<u8> = [178u8, 178, 12, 0].iter().flat_map(|v| std::iter::repeat_n(*v, w * h)).collect();
    let mut out = vec![];
    let _ = image_webp::WebPEncoder::new(&mut out).encode(&planes, w as u32, h as u32 * 4, image_webp::ColorType::L8);
    out
}

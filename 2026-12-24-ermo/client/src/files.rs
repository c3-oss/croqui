//! Files over HTTP, many at a time: from the server, or from any host of plain files.

use std::collections::VecDeque;

/// What arrives for a path, or why it does not.
pub type Got = (String, Result<Vec<u8>, String>);

/// `art/verge.relief.webp?v=0a1b` is `art/verge.relief.0a1b.webp` on a host of plain files, so that every version has an address of its own.
#[cfg(any(target_arch = "wasm32", test))]
fn named(path: &str) -> String {
    match path.split_once("?v=").and_then(|(file, mark)| Some((file.rsplit_once('.')?, mark))) { Some(((name, kind), mark)) => format!("{name}.{mark}.{kind}"), None => path.into() }
}

#[cfg(target_arch = "wasm32")]
mod work {
    use super::{Got, named};
    use std::collections::VecDeque;
    use js_sys::{Object, Promise, Reflect, Uint8Array};
    use std::cell::{Cell, RefCell};
    use std::rc::Rc;
    use wasm_bindgen::{JsCast, JsValue, prelude::wasm_bindgen};
    use wasm_bindgen_futures::{JsFuture, spawn_local};
    use web_sys::{Response, window};

    #[wasm_bindgen]
    extern "C" {
        #[wasm_bindgen(catch)]
        fn fetch(address: &str, how: &Object) -> Result<Promise, JsValue>;
        type Program;
        #[wasm_bindgen(method, getter)]
        fn url(this: &Program) -> String;
        #[wasm_bindgen(thread_local_v2, js_namespace = import, js_name = meta)]
        static PROGRAM: Program;
        #[wasm_bindgen(js_name = AbortController)]
        type Cord;
        #[wasm_bindgen(constructor, js_class = "AbortController")]
        fn new() -> Cord;
        #[wasm_bindgen(method, getter)]
        fn signal(this: &Cord) -> JsValue;
        #[wasm_bindgen(method)]
        fn abort(this: &Cord);
        type Stream;
        #[wasm_bindgen(method, js_name = getReader)]
        fn reader(this: &Stream) -> Reader;
        type Reader;
        #[wasm_bindgen(method)]
        fn read(this: &Reader) -> Promise;
    }

    /// Pieces that came in so far, on all requests. A slow line hands out one file after another, so the silence of one alone means nothing.
    type Heard = Rc<Cell<u64>>;

    /// Seconds in which nothing comes in at all before a request is given up. They are counted, not read from a clock, so that sleep is no silence.
    const SILENCE: u32 = 10;

    async fn once(address: &str, cache: &str, heard: &Heard) -> Result<Vec<u8>, String> {
        let (how, cord, over) = (Object::new(), Rc::new(Cord::new()), Rc::new(Cell::new(false)));
        let _ = Reflect::set(&how, &"cache".into(), &cache.into());
        let _ = Reflect::set(&how, &"signal".into(), &cord.signal());
        let (line, ended, ear) = (cord, over.clone(), heard.clone());
        spawn_local(async move {
            let (mut still, mut had) = (0, ear.get());
            while still < SILENCE {
                nap(1000).await;
                if ended.get() { return }
                (still, had) = (if ear.get() == had { still + 1 } else { 0 }, ear.get());
            }
            line.abort();
        });
        let got = whole(address, &how, heard).await;
        over.set(true);
        got
    }

    async fn whole(address: &str, how: &Object, heard: &Heard) -> Result<Vec<u8>, String> {
        let lost = |_| format!("no answer for {address}");
        let said = JsFuture::from(fetch(address, how).map_err(lost)?).await.map_err(lost)?.dyn_into::<Response>().map_err(lost)?;
        heard.set(heard.get() + 1);
        if !said.ok() { return Err(format!("{} for {address}", said.status())) }
        let body = Reflect::get(&said, &"body".into()).map_err(lost)?;
        let (mut all, reader) = (vec![], if body.is_null() { return Ok(vec![]) } else { body.unchecked_into::<Stream>().reader() });
        loop {
            let piece = JsFuture::from(reader.read()).await.map_err(lost)?;
            heard.set(heard.get() + 1);
            let Ok(bytes) = Reflect::get(&piece, &"value".into()).map_err(lost)?.dyn_into::<Uint8Array>() else { return Ok(all) };
            let old = all.len();
            all.resize(old + bytes.length() as usize, 0);
            bytes.copy_to(&mut all[old..]);
        }
    }

    async fn nap(ms: i32) { let _ = JsFuture::from(Promise::new(&mut |done, _| if let Some(w) = window() { let _ = w.set_timeout_with_callback_and_timeout_and_arguments_0(&done, ms); })).await; }

    /// What the browser has of a file that never changes at its address is right, however old. Later tries go past it: it may have kept a refusal.
    /// A host that refuses is asked three times, a line without an answer for longer.
    async fn get(address: &str, fixed: bool, heard: &Heard) -> Result<Vec<u8>, String> {
        let mut got = once(address, if fixed { "force-cache" } else { "default" }, heard).await;
        for (n, ms) in [300, 1500, 3000, 6000, 12000].into_iter().enumerate() {
            if got.as_ref().map_or_else(|why| n > 1 && !why.starts_with("no answer"), |_| true) { break }
            nap(ms).await;
            got = once(address, "reload", heard).await;
        }
        got
    }

    /// `beside` is the folder of the program, and `place` that of the marked files, where they are plain ones.
    pub struct Work { done: Rc<RefCell<VecDeque<Got>>>, heard: Heard, beside: String, place: Option<String> }
    impl Work {
        pub fn new(_: &str) -> Work {
            let url = PROGRAM.with(|p| p.url());
            let place = window().and_then(|w| w.document()).and_then(|d| d.query_selector("meta[name=ermo-assets]").ok()?).and_then(|m| m.get_attribute("content")).filter(|p| !p.is_empty());
            Work { done: Rc::default(), heard: Rc::default(), beside: url[..url.rfind('/').map_or(0, |n| n + 1)].into(), place }
        }
        pub fn plain(&self) -> bool { self.place.is_some() }
        pub fn want(&mut self, path: String) {
            let (done, heard, file, marked) = (self.done.clone(), self.heard.clone(), path.trim_start_matches('/'), path.contains("?v="));
            let address = match &self.place { Some(place) if marked => format!("{place}/{}", named(file)), _ => format!("{}{file}", self.beside) };
            // Among plain files the folder of the program has its content in its name too.
            let fixed = marked || self.plain();
            spawn_local(async move { let got = get(&address, fixed, &heard).await; done.borrow_mut().push_back((path, got)) });
        }
        pub fn take(&mut self) -> Option<Got> { self.done.borrow_mut().pop_front() }
    }
}

#[cfg(not(target_arch = "wasm32"))]
mod work {
    use super::Got;
    use std::io::{BufRead, BufReader, Read, Write};
    use std::net::TcpStream;
    use std::sync::mpsc::{Receiver, Sender, channel};
    use std::sync::{Arc, Mutex};
    use std::time::Duration;

    type Talk = BufReader<TcpStream>;

    fn call(host: &str) -> std::io::Result<Talk> {
        let s = TcpStream::connect(host)?;
        s.set_nodelay(true)?;
        s.set_read_timeout(Some(Duration::from_secs(20)))?;
        Ok(BufReader::new(s))
    }

    /// The status, the body, and whether the line can be used again.
    fn ask(talk: &mut Talk, host: &str, path: &str) -> std::io::Result<(u16, Vec<u8>, bool)> {
        let bad = || std::io::Error::other("an answer that is not HTTP");
        write!(talk.get_mut(), "GET {path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: ermo\r\nAccept: */*\r\n\r\n")?;
        let mut line = String::new();
        talk.read_line(&mut line)?;
        let status = line.split(' ').nth(1).and_then(|s| s.trim().parse().ok()).ok_or_else(bad)?;
        let (mut size, mut pieces, mut stays) = (None, false, true);
        loop {
            line.clear();
            if talk.read_line(&mut line)? == 0 { return Err(bad()) }
            let Some((name, value)) = line.trim_end().split_once(':') else { break };
            let (name, value) = (name.to_ascii_lowercase(), value.trim().to_ascii_lowercase());
            match &*name { "content-length" => size = value.parse().ok(), "transfer-encoding" => pieces = value.contains("chunked"), "connection" => stays = !value.contains("close"), _ => {} }
        }
        let mut body = vec![];
        if pieces {
            loop {
                line.clear();
                talk.read_line(&mut line)?;
                let n = usize::from_str_radix(line.trim().split(';').next().unwrap_or(""), 16).map_err(|_| bad())?;
                let from = body.len();
                body.resize(from + n, 0);
                talk.read_exact(&mut body[from..])?;
                line.clear();
                talk.read_line(&mut line)?;
                if n == 0 { break }
            }
        } else if let Some(n) = size { body.resize(n, 0); talk.read_exact(&mut body)? } else { talk.read_to_end(&mut body)?; stays = false }
        Ok((status, body, stays))
    }

    fn get(kept: &mut Option<Talk>, host: &str, path: &str) -> Result<Vec<u8>, String> {
        let mut why = String::new();
        for _ in 0..3 {
            let mut talk = match kept.take() { Some(t) => t, None => match call(host) { Ok(t) => t, Err(e) => { why = e.to_string(); std::thread::sleep(Duration::from_millis(300)); continue } } };
            match ask(&mut talk, host, path) {
                Ok((status, body, stays)) => { if stays { *kept = Some(talk) } return if status == 200 { Ok(body) } else { Err(format!("{status} for {path}")) } }
                Err(e) => why = e.to_string(),
            }
        }
        Err(format!("{why} for {path}"))
    }

    pub struct Work { ask: Sender<String>, done: Receiver<Got> }
    impl Work {
        pub fn new(host: &str) -> Work {
            let ((ask, wants), (tell, done)) = (channel::<String>(), channel());
            let wants = Arc::new(Mutex::new(wants));
            for _ in 0..6 {
                let (wants, tell, host) = (wants.clone(), tell.clone(), host.to_string());
                std::thread::spawn(move || {
                    let mut kept = None;
                    loop {
                        let Ok(path) = wants.lock().unwrap().recv() else { return };
                        let got = get(&mut kept, &host, &path);
                        if tell.send((path, got)).is_err() { return }
                    }
                });
            }
            Work { ask, done }
        }
        pub fn plain(&self) -> bool { false }
        pub fn want(&mut self, path: String) { let _ = self.ask.send(path); }
        pub fn take(&mut self) -> Option<Got> { self.done.try_recv().ok() }
    }
}

/// How many are asked for at once: what a browser keeps open, and a few that stand behind them.
const MOST: usize = 10;
/// From this rank on files go together.
pub const FREE: u8 = 6;

pub struct Files { work: work::Work, waiting: VecDeque<String>, flying: Vec<(String, u8)>, mixed: bool }

impl Files {
    pub fn new(host: &str) -> Files { Files { work: work::Work::new(host), waiting: VecDeque::new(), flying: vec![], mixed: false } }
    pub fn want(&mut self, path: impl Into<String>) { let path = path.into(); if !self.waiting.contains(&path) { self.waiting.push_back(path) } self.mixed = true }
    /// Whether they are plain files that stay as they are while the page is open.
    pub fn plain(&self) -> bool { self.work.plain() }
    pub fn left(&self) -> usize { self.waiting.len() + self.flying.len() }
    /// To be said when ranks have changed.
    pub fn mix(&mut self) { self.mixed = true }
    /// Sends for what waits, the lowest rank first. Once a picture. Whatever flies together shares the line, so a rank below `FREE` waits until those before it are here.
    pub fn send(&mut self, rank: impl Fn(&str) -> u8) {
        if self.flying.len() >= MOST || self.waiting.is_empty() { return }
        if std::mem::take(&mut self.mixed) { self.waiting.make_contiguous().sort_by_cached_key(|p| rank(p)) }
        while self.flying.len() < MOST && let Some(p) = self.waiting.front() {
            let r = rank(p).min(FREE);
            if self.flying.iter().any(|f| f.1 < r) { return }
            if let Some(p) = self.waiting.pop_front() { self.flying.push((p.clone(), r)); self.work.want(p) }
        }
    }
    pub fn take(&mut self) -> Option<Got> { let g = self.work.take()?; if let Some(n) = self.flying.iter().position(|f| f.0 == g.0) { self.flying.swap_remove(n); } Some(g) }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{Read, Write};

    #[test]
    fn files_come_whole_in_pieces_or_not_at_all() {
        let door = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let host = door.local_addr().unwrap().to_string();
        std::thread::spawn(move || for s in door.incoming() {
            let mut s = s.unwrap();
            std::thread::spawn(move || {
                let mut all = vec![];
                let mut b = [0u8; 512];
                while let Ok(n @ 1..) = s.read(&mut b) {
                    all.extend(&b[..n]);
                    while let Some(end) = all.windows(4).position(|w| w == b"\r\n\r\n") {
                        let head = String::from_utf8(all.drain(..end + 4).collect()).unwrap();
                        let said: &[u8] = match head.split(' ').nth(1).unwrap() { "/a" => b"HTTP/1.1 200 OK\r\nContent-Length: 3\r\n\r\nabc", "/b" => b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n2\r\nde\r\n1\r\nf\r\n0\r\n\r\n", _ => b"HTTP/1.1 404 No\r\nContent-Length: 0\r\n\r\n" };
                        s.write_all(said).unwrap();
                    }
                }
            });
        });
        let mut f = Files::new(&host);
        for p in ["/a", "/b", "/c", "/a"] { f.want(p) }
        f.send(|_| 0);
        let mut got = vec![];
        while f.left() > 0 { match f.take() { Some(g) => got.push(g), None => std::thread::sleep(std::time::Duration::from_millis(5)) } }
        got.sort_by(|a, b| a.0.cmp(&b.0));
        assert_eq!(got.iter().map(|g| g.1.clone().unwrap_or_default()).collect::<Vec<_>>(), [&b"abc"[..], b"def", b""], "what waits already is asked for once");
        assert!(got[2].1.is_err());
    }

    #[test]
    fn a_plain_file_has_its_mark_in_its_name() {
        assert_eq!(["art/verge.relief.webp?v=0a1b", "maps/halfway.json?v=ff", "title.webp"].map(named), ["art/verge.relief.0a1b.webp", "maps/halfway.ff.json", "title.webp"]);
    }

    #[test]
    fn what_is_needed_first_goes_first() {
        let mut f = Files::new("127.0.0.1:1");
        for n in 0..MOST + 3 { f.want(format!("/{n}")) }
        f.want("/map");
        let rank = |p: &str| if p == "/map" { 0 } else if p.len() < 3 { 1 } else { FREE + 1 };
        let flies = |f: &Files| f.flying.iter().map(|f| f.0.clone()).collect::<Vec<_>>();
        f.send(rank);
        assert_eq!(flies(&f), ["/map"]);
        while f.take().is_none() { std::thread::sleep(std::time::Duration::from_millis(5)) }
        f.send(rank);
        assert_eq!(flies(&f), (0..10).map(|n| format!("/{n}")).collect::<Vec<_>>());
    }
}

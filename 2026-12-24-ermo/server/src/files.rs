//! Pictures, sounds, maps and the browser client over HTTP.

use crate::House;
use axum::body::{Body, Bytes};
use axum::extract::State;
use axum::http::{HeaderMap, HeaderValue, StatusCode, Uri, header};
use axum::response::{IntoResponse, Response};
use std::collections::{BTreeMap, HashMap};
use std::fs::Metadata;
use std::io::{SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::sync::Mutex;
use std::time::{Duration, Instant, UNIX_EPOCH};
use tokio::io::{AsyncReadExt, AsyncSeekExt};
use tokio_util::io::ReaderStream;

/// Where things are, and the small forms of the ones that shrink.
pub struct Files { pub web: PathBuf, pub art: PathBuf, pub audio: PathBuf, pub maps: PathBuf, small: Mutex<HashMap<(PathBuf, Way), (String, Bytes)>>, list: Mutex<Option<(Instant, [Bytes; 3])>> }

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
enum Way { Plain, Gzip, Brotli }
impl Way {
    fn name(self) -> &'static str { match self { Way::Plain => "identity", Way::Gzip => "gzip", Way::Brotli => "br" } }
    /// The best one that a browser takes.
    fn of(headers: &HeaderMap) -> Way {
        let takes = headers.get(header::ACCEPT_ENCODING).and_then(|v| v.to_str().ok()).unwrap_or_default();
        let has = |name: &str| takes.split(',').any(|t| { let mut p = t.split(';'); p.next().map(str::trim) == Some(name) && !p.any(|q| ["q=0", "q=0.0"].contains(&q.trim())) });
        if has("br") { Way::Brotli } else if has("gzip") { Way::Gzip } else { Way::Plain }
    }
}

/// Type of a file, and whether it shrinks. Others are not served.
fn kind(path: &str) -> Option<(&'static str, bool)> {
    Some(match path.rsplit_once('.')?.1 {
        "html" => ("text/html; charset=utf-8", true),
        "js" => ("text/javascript; charset=utf-8", true),
        "css" => ("text/css; charset=utf-8", true),
        "json" => ("application/json", true),
        "wasm" => ("application/wasm", true),
        "txt" => ("text/plain; charset=utf-8", true),
        "svg" => ("image/svg+xml", true),
        "webp" => ("image/webp", false),
        "png" => ("image/png", false),
        "jpg" => ("image/jpeg", false),
        "ico" => ("image/x-icon", false),
        "ogg" | "opus" => ("audio/ogg", false),
        "mp3" => ("audio/mpeg", false),
        "m4a" => ("audio/mp4", false),
        "wav" => ("audio/wav", false),
        "woff2" => ("font/woff2", false),
        "ttf" => ("font/ttf", true),
        _ => return None,
    })
}

/// Only plain names, so that no path leads out of its folder.
fn safe(path: &str) -> bool { path.split('/').all(|part| !part.is_empty() && !part.starts_with('.') && part.bytes().all(|b| b.is_ascii_alphanumeric() || b"._-".contains(&b))) }

fn mark(m: &Metadata) -> String {
    let when = m.modified().ok().and_then(|t| t.duration_since(UNIX_EPOCH).ok()).unwrap_or_default();
    format!("{:x}{:x}", when.as_micros() as u64, m.len())
}

/// Quality of Brotli for what is asked for now, for the client, and for the client once there is time.
const QUICK: i32 = 5;
const HARD: i32 = 9;
const BEST: i32 = 11;

fn brotli(bytes: &[u8], quality: i32) -> std::io::Result<Vec<u8>> {
    let mut out = vec![];
    brotli::BrotliCompress(&mut &bytes[..], &mut out, &brotli::enc::BrotliEncoderParams { quality, lgwin: 22, size_hint: bytes.len(), ..Default::default() })?;
    Ok(out)
}

fn shrink(bytes: &[u8], way: Way, hard: bool) -> std::io::Result<Vec<u8>> {
    match way {
        Way::Plain => Ok(bytes.to_vec()),
        Way::Gzip => { let mut w = flate2::write::GzEncoder::new(vec![], flate2::Compression::new(if hard { 9 } else { 6 })); w.write_all(bytes)?; w.finish() }
        Way::Brotli => brotli(bytes, if hard { HARD } else { QUICK }),
    }
}

impl Files {
    pub fn new(web: PathBuf, art: PathBuf, audio: PathBuf, maps: PathBuf) -> Files { Files { web, art, audio, maps, small: Mutex::default(), list: Mutex::default() } }

    fn find(&self, path: &str) -> Option<PathBuf> {
        if !safe(path) { return None }
        Some(match path.split_once('/') {
            Some(("art", rest)) => self.art.join(rest),
            Some(("audio", rest)) => self.audio.join(rest),
            Some(("maps", rest)) => self.maps.join(rest),
            _ => self.web.join(path),
        })
    }

    fn small(&self, path: &Path, way: Way, mark: &str) -> std::io::Result<Bytes> {
        let at = (path.to_path_buf(), way);
        let lock = || self.small.lock().unwrap_or_else(|e| e.into_inner());
        if let Some((m, b)) = lock().get(&at) { if m == mark { return Ok(b.clone()) } }
        let hard = path.extension().is_some_and(|e| e == "wasm" || e == "js");
        let bytes = Bytes::from(shrink(&std::fs::read(path)?, way, hard)?);
        lock().insert(at, (mark.to_string(), bytes.clone()));
        Ok(bytes)
    }

    /// Shrinks the client before the first person asks for it, and then as far as it goes, which takes a while.
    pub fn warm(&self) {
        let client: Vec<PathBuf> = std::fs::read_dir(&self.web).into_iter().flatten().flatten().map(|e| e.path()).filter(|p| p.extension().is_some_and(|e| e == "wasm" || e == "js")).collect();
        for p in &client { if let Ok(m) = p.metadata() { for way in [Way::Brotli, Way::Gzip] { let _ = self.small(p, way, &mark(&m)); } } }
        for p in client {
            let Some((was, best)) = p.metadata().ok().map(|m| mark(&m)).zip(std::fs::read(&p).and_then(|b| brotli(&b, BEST)).ok()) else { continue };
            if p.metadata().is_ok_and(|m| mark(&m) == was) { self.small.lock().unwrap_or_else(|e| e.into_inner()).insert((p, Way::Brotli), (was, best.into())); }
        }
    }

    /// Every path that a client may ask for, with a mark that changes when the file does.
    fn list(&self, way: Way) -> Bytes {
        let mut last = self.list.lock().unwrap_or_else(|e| e.into_inner());
        if let Some((when, b)) = &*last { if when.elapsed() < Duration::from_secs(5) { return b[way as usize].clone() } }
        fn walk(folder: &Path, name: &str, out: &mut BTreeMap<String, String>) {
            for e in std::fs::read_dir(folder).into_iter().flatten().flatten() {
                let file = e.file_name().to_string_lossy().into_owned();
                let name = format!("{name}/{file}");
                if !safe(&file) { continue }
                match e.metadata() { Ok(m) if m.is_dir() => walk(&e.path(), &name, out), Ok(m) if kind(&file).is_some() => { out.insert(name, mark(&m)); } _ => {} }
            }
        }
        let mut all = BTreeMap::new();
        for (folder, name) in [(&self.art, "art"), (&self.audio, "audio"), (&self.maps, "maps")] { walk(folder, name, &mut all) }
        let plain = serde_json::to_vec(&all).expect("plain data");
        let forms = [Way::Plain, Way::Gzip, Way::Brotli].map(|w| Bytes::from(shrink(&plain, w, false).unwrap_or_default()));
        let form = forms[way as usize].clone();
        *last = Some((Instant::now(), forms));
        form
    }
}

/// The page asks for it first and the program a little later, so it holds for that long.
pub async fn list(State(house): State<House>, headers: HeaderMap) -> Response {
    let (files, way) = (house.files.clone(), Way::of(&headers));
    let body = tokio::task::spawn_blocking(move || files.list(way)).await.unwrap_or_default();
    let mut r = ([(header::CONTENT_TYPE, "application/json"), (header::CACHE_CONTROL, "max-age=30"), (header::VARY, "Accept-Encoding")], body).into_response();
    if way != Way::Plain { r.headers_mut().insert(header::CONTENT_ENCODING, HeaderValue::from_static(way.name())); }
    r
}

/// First and last byte of `bytes=a-b`, for the players of sound that ask for pieces.
fn piece(headers: &HeaderMap, size: u64) -> Option<Result<(u64, u64), ()>> {
    let (a, b) = headers.get(header::RANGE)?.to_str().ok()?.strip_prefix("bytes=")?.split_once('-')?;
    if b.contains(',') { return None }
    let (from, to) = match (a.trim().parse::<u64>().ok(), b.trim().parse::<u64>().ok()) { (Some(a), Some(b)) => (a, b.min(size.saturating_sub(1))), (Some(a), None) => (a, size.saturating_sub(1)), (None, Some(n)) => (size.saturating_sub(n), size.saturating_sub(1)), _ => return None };
    Some(if from <= to && to < size { Ok((from, to)) } else { Err(()) })
}

const POLICY: &str = "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; media-src 'self' blob:; connect-src 'self' ws: wss:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'";

pub async fn serve(State(house): State<House>, uri: Uri, headers: HeaderMap) -> Response {
    let path = match uri.path().trim_start_matches('/') { "" => "index.html", p => p };
    let gone = |words: &'static str| (StatusCode::NOT_FOUND, words).into_response();
    let Some(((kind, shrinks), file)) = kind(path).zip(house.files.find(path)) else { return gone("There is nothing here") };
    let Ok(meta) = tokio::fs::metadata(&file).await else { return gone(if path == "index.html" { "The browser client is not built yet: make web" } else { "There is nothing here" }) };
    if !meta.is_file() { return gone("There is nothing here") }
    let mark = mark(&meta);
    let way = if shrinks && meta.len() > 512 { Way::of(&headers) } else { Way::Plain };
    let tag = format!("\"{mark}{}\"", match way { Way::Plain => "", Way::Gzip => "g", Way::Brotli => "b" });
    let kept = uri.query().is_some_and(|q| q.split('&').any(|p| p.strip_prefix("v=").is_some_and(|v| v == mark)));
    let mut r = Response::builder()
        .header(header::ETAG, &tag)
        .header(header::CACHE_CONTROL, if kept { "public, max-age=31536000, immutable" } else { "no-cache" })
        .header(header::X_CONTENT_TYPE_OPTIONS, "nosniff");
    if shrinks { r = r.header(header::VARY, "Accept-Encoding") }
    if headers.get(header::IF_NONE_MATCH).and_then(|v| v.to_str().ok()).is_some_and(|v| v.split(',').any(|t| t.trim().trim_start_matches("W/") == tag || t.trim() == "*")) { return done(r.status(StatusCode::NOT_MODIFIED).body(Body::empty())) }
    // `x-size` is what comes out once it is unpacked, for whoever shows the progress.
    r = r.header(header::CONTENT_TYPE, HeaderValue::from_static(kind)).header("x-size", meta.len());
    if path == "index.html" { r = r.header(header::CONTENT_SECURITY_POLICY, POLICY).header(header::REFERRER_POLICY, "no-referrer") }
    if way != Way::Plain {
        let files = house.files.clone();
        let small = tokio::task::spawn_blocking(move || files.small(&file, way, &mark)).await;
        return match small { Ok(Ok(b)) => done(r.header(header::CONTENT_ENCODING, way.name()).body(Body::from(b))), _ => StatusCode::INTERNAL_SERVER_ERROR.into_response() };
    }
    let Ok(mut open) = tokio::fs::File::open(&file).await else { return gone("There is nothing here") };
    r = r.header(header::ACCEPT_RANGES, "bytes");
    match piece(&headers, meta.len()) {
        Some(Err(())) => done(r.status(StatusCode::RANGE_NOT_SATISFIABLE).header(header::CONTENT_RANGE, format!("bytes */{}", meta.len())).body(Body::empty())),
        Some(Ok((from, to))) => {
            if open.seek(SeekFrom::Start(from)).await.is_err() { return StatusCode::INTERNAL_SERVER_ERROR.into_response() }
            let n = to - from + 1;
            done(r.status(StatusCode::PARTIAL_CONTENT).header(header::CONTENT_RANGE, format!("bytes {from}-{to}/{}", meta.len())).header(header::CONTENT_LENGTH, n).body(Body::from_stream(ReaderStream::with_capacity(open.take(n), 1 << 16))))
        }
        None => done(r.header(header::CONTENT_LENGTH, meta.len()).body(Body::from_stream(ReaderStream::with_capacity(open, 1 << 16)))),
    }
}

fn done(r: Result<Response, axum::http::Error>) -> Response { r.unwrap_or_else(|_| StatusCode::INTERNAL_SERVER_ERROR.into_response()) }

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Read;

    #[test]
    fn paths_stay_inside() {
        for p in ["art/ground/asphalt.webp", "index.html", "maps/halfway.json"] { assert!(safe(p), "{p}") }
        for p in ["../Cargo.toml", "art/../../x.json", "art//x.json", ".git/x.json", "art/%2e%2e/x.json", "", "art/", "a\\b.json"] { assert!(!safe(p), "{p}") }
        assert!(kind("audio/cut.py").is_none() && kind("ermo.sqlite").is_none());
    }

    #[test]
    fn what_shrinks_comes_back_whole() {
        let text = "{\"salt\": 12}".repeat(400);
        let (b, g) = (shrink(text.as_bytes(), Way::Brotli, false).unwrap(), shrink(text.as_bytes(), Way::Gzip, true).unwrap());
        assert!(b.len() < 200 && g.len() < 200);
        let (mut one, mut two) = (String::new(), String::new());
        brotli::Decompressor::new(&b[..], 4096).read_to_string(&mut one).unwrap();
        flate2::read::GzDecoder::new(&g[..]).read_to_string(&mut two).unwrap();
        assert!(one == text && two == text);
    }

    #[test]
    fn the_best_way_that_is_taken() {
        let of = |t: &str| { let mut h = HeaderMap::new(); h.insert(header::ACCEPT_ENCODING, t.parse().unwrap()); Way::of(&h) };
        assert_eq!((of("gzip, deflate, br;q=0.9"), of("gzip"), of("br;q=0, gzip"), of("")), (Way::Brotli, Way::Gzip, Way::Gzip, Way::Plain));
    }
}

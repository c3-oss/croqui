//! Accounts, saves, sockets, files and agents.

mod agent;
mod door;
mod files;
mod game;
mod gate;
mod ledger;
mod roads;

use axum::extract::{ConnectInfo, DefaultBodyLimit, State, WebSocketUpgrade};
use axum::http::{HeaderMap, StatusCode, header};
use axum::response::{IntoResponse, Response};
use axum::{Json, Router, middleware, routing::get};
use files::Files;
use game::Game;
use gate::{At, Door, Gate};
use ledger::Ledger;
use roads::Roads;
use rmcp::transport::streamable_http_server::{StreamableHttpServerConfig, StreamableHttpService, session::local::LocalSessionManager};
use rules::Map;
use rules::content::MapId;
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::time::{Duration, Instant};
use tokio::sync::Semaphore;
use world::{World, saves};

pub const PORT: u16 = 4240;

/// What every connection shares.
#[derive(Clone)]
pub(crate) struct House {
    game: Game,
    ledger: Arc<Ledger>,
    files: Arc<Files>,
    gate: Arc<Gate>,
    roads: Arc<Roads>,
    /// The hand that the agent of an account drives when its protocol has no sessions.
    using: Arc<Mutex<HashMap<i64, agent::Using>>>,
    /// Work that a direct order ended, to go on with.
    broken: Arc<Mutex<HashMap<world::Key, world::Shift>>>,
    /// Few passwords at a time: each costs 19 MB.
    passwords: Arc<Semaphore>,
    seats: Arc<AtomicUsize>,
    sent: Arc<AtomicUsize>,
    hosts: Arc<Vec<String>>,
    /// Where new people arrive.
    start: (MapId, [f32; 2]),
    since: Instant,
}

fn setting<T: std::str::FromStr>(name: &str, usual: T) -> T {
    match std::env::var(name) { Ok(v) => v.parse().unwrap_or_else(|_| panic!("{name}={v} makes no sense")), Err(_) => usual }
}

/// Every map of the content that is in the folder.
fn maps(folder: &Path) -> Vec<Map> {
    MapId::all().filter_map(|id| {
        let path = folder.join(format!("{}.json", id.get().id));
        let read = std::fs::read_to_string(&path).map_err(|e| e.to_string()).and_then(|t| Map::read(&t));
        read.map_err(|e| eprintln!("maps: {}: {e}", path.display())).ok()
    }).collect()
}

pub async fn run() -> Result<(), Box<dyn std::error::Error>> {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..");
    let root = root.canonicalize().unwrap_or(root);
    let (host, port) = (setting("HOST", "127.0.0.1".to_string()), setting("PORT", PORT));
    let data = setting("DATA", root.join(".build/ermo.sqlite").display().to_string());
    if let Some(folder) = Path::new(&data).parent() { std::fs::create_dir_all(folder)? }
    let ledger = Arc::new(Ledger::open(&data)?);
    let files = Arc::new(Files::new(setting("WEB", root.join(".build/web")), setting("ART", root.join("art")), setting("AUDIO", root.join("audio")), setting("MAPS", root.join("maps/out"))));

    let maps = maps(&files.maps);
    let first = saves::first_map();
    let start = maps.iter().find(|m| m.id == first).map(|m| m.start).ok_or_else(|| format!("There is no map of {} in {}: make maps", first.get().name, files.maps.display()))?;
    let roads = Arc::new(Roads::new(&maps));
    let saved = match ledger.world()? {
        None => None,
        Some(v) => match saves::world(v) {
            Ok((s, notes)) => { for n in notes { eprintln!("ledger: {n}") } Some(s) }
            Err(why) => { eprintln!("ledger: the saved world cannot be read and is kept aside: {why}"); ledger.set_aside()?; None }
        },
    };
    let mut seed = [0; 8];
    getrandom::fill(&mut seed).map_err(|e| e.to_string())?;
    let many = maps.len();
    let game = Game::start(World::new(maps, saved, setting("SEED", u64::from_ne_bytes(seed)), game::unix()), roads.clone(), ledger.clone());

    // Names under which browsers and agents may reach this server, besides this machine's own.
    let mut hosts: Vec<String> = ["localhost", "127.0.0.1", "[::1]"].map(String::from).into();
    hosts.extend(setting("PUBLIC", String::new()).split(',').map(str::trim).filter(|h| !h.is_empty()).map(String::from));
    let gate = Arc::new(Gate::new(setting("PROXY", 0u8) > 0));
    let house = House { game: game.clone(), ledger, files: files.clone(), gate: gate.clone(), roads, using: Arc::default(), broken: Arc::default(), passwords: Arc::new(Semaphore::new(3)), seats: Arc::new(AtomicUsize::new(1)), sent: Arc::default(), hosts: Arc::new(hosts.clone()), start: (first, start), since: Instant::now() };
    std::thread::spawn(move || files.warm());

    let mut config = StreamableHttpServerConfig::default();
    config.allowed_hosts = hosts;
    config.max_request_body_bytes = 1 << 16;
    let inside = house.clone();
    let mut sessions = LocalSessionManager::default();
    // An agent gives work, goes away and comes back for the report.
    sessions.session_config.keep_alive = Some(Duration::from_secs(2 * 3600));
    let mcp = StreamableHttpService::new(move || Ok(agent::Agent::new(inside.clone())), Arc::new(sessions), config);
    let agents = Router::new().nest_service("/mcp", mcp).layer(middleware::from_fn_with_state(house.clone(), agent::guard));

    let app = Router::new().route("/ws", get(knock)).route("/status", get(status)).route("/files.json", get(files::list)).fallback(get(files::serve)).merge(agents).layer(DefaultBodyLimit::max(1 << 16)).with_state(house);
    let listener = tokio::net::TcpListener::bind((host.as_str(), port)).await?;
    println!("ermo, {many} maps: http://{}", listener.local_addr()?);
    axum::serve(Door { listener, gate }, app.into_make_service_with_connect_info::<At>()).with_graceful_shutdown(async move {
        #[cfg(unix)]
        let mut term = tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate()).expect("signals");
        #[cfg(unix)]
        tokio::select! { _ = tokio::signal::ctrl_c() => {}, _ = term.recv() => {} }
        #[cfg(not(unix))]
        let _ = tokio::signal::ctrl_c().await;
        let kept = tokio::time::timeout(Duration::from_secs(10), async { game.ask(|t| t.close()).await.await }).await;
        if !matches!(kept, Ok(Ok(()))) { eprintln!("ledger: the last save did not end"); std::process::exit(1) }
        // Open connections would hold the server for as long as they like.
        tokio::time::sleep(Duration::from_millis(100)).await;
        std::process::exit(0);
    }).await?;
    Ok(())
}

async fn knock(State(house): State<House>, ConnectInfo(At(at)): ConnectInfo<At>, headers: HeaderMap, upgrade: WebSocketUpgrade) -> Response {
    let said = |name| headers.get(name).and_then(|v| v.to_str().ok()).map(str::to_string);
    // Browsers always say where a page came from. Other programs say nothing.
    let origin = said(header::ORIGIN);
    if let Some(origin) = &origin {
        let host = origin.split_once("://").map_or(origin.as_str(), |(_, h)| h);
        let name = if host.starts_with('[') { host.split_inclusive(']').next().unwrap_or(host) } else { host.split(':').next().unwrap_or(host) };
        if !house.hosts.iter().any(|h| h == name || h == host) { return StatusCode::FORBIDDEN.into_response() }
    }
    let from = house.gate.from(at, &headers);
    let Some(pass) = house.gate.pass(&from) else { return (StatusCode::TOO_MANY_REQUESTS, "Too many lines from there").into_response() };
    let scheme = if origin.is_some_and(|o| o.starts_with("https:")) { "https" } else { "http" };
    let guest = door::Guest { from, address: format!("{scheme}://{}", said(header::HOST).unwrap_or_else(|| "127.0.0.1".into())) };
    upgrade.max_message_size(2048).max_frame_size(2048).on_upgrade(move |socket| async move { door::welcome(socket, house, guest).await; drop(pass) })
}

async fn status(State(house): State<House>) -> Json<serde_json::Value> {
    let (sent, lines, up) = (house.sent.load(Relaxed), house.gate.lines(), house.since.elapsed().as_secs());
    Json(house.game.ask(move |t| {
        let mut spent: Vec<f32> = t.spent.iter().copied().collect();
        spent.sort_by(f32::total_cmp);
        let at = |q: f32| spent.get((spent.len() as f32 * q) as usize).copied().unwrap_or_default();
        serde_json::json!({
            "up": up, "ticks": t.ticks, "online": t.world.online(), "agents": t.stays.values().filter(|s| s.papers.is_some()).count(), "lines": lines,
            "step_ms": { "p50": at(0.5), "p99": at(0.99), "max": spent.last() }, "sent": sent, "faults": t.faults,
            "version": rules::wire::VERSION, "content": format!("{:x}", rules::content().mark),
        })
    }).await)
}

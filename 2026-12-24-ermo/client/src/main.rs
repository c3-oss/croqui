#[cfg(not(target_arch = "wasm32"))]
fn main() -> Result<(), winit::error::EventLoopError> {
    let mut args = std::env::args().skip(1).filter(|a| !a.is_empty());
    let host = args.next().unwrap_or_else(|| "127.0.0.1:4240".into());
    if host.starts_with('-') || args.next().is_some() {
        eprintln!("Opens Ermo in a window.\n\n    ermo [HOST:PORT]    the server, 127.0.0.1:4240 when left out");
        std::process::exit(2);
    }
    let host = host.trim_start_matches("http://").trim_end_matches('/');
    winit::event_loop::EventLoop::new()?.run_app(&mut ermo::window::Shell::new(host))
}

#[cfg(target_arch = "wasm32")]
fn main() {}

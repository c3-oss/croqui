//! The client: the same program in a window and in a browser.

pub mod app;
pub mod art;
pub mod clay;
pub mod crowd;
pub mod ears;
pub mod fauna;
pub mod feet;
pub mod files;
pub mod hand;
pub mod input;
pub mod near;
pub mod net;
#[cfg(target_arch = "wasm32")]
pub mod page;
pub mod path;
pub mod seat;
pub mod shelf;
pub mod show;
pub mod slots;
pub mod stage;
pub mod window;

/// Words for the console.
#[cfg(not(target_arch = "wasm32"))]
pub fn say(words: &str) { println!("{words}") }
#[cfg(target_arch = "wasm32")]
pub fn say(words: &str) { web_sys::console::log_1(&words.into()) }

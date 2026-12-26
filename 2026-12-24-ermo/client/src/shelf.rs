//! The few things the client keeps between visits, and the clipboard.

#[cfg(target_arch = "wasm32")]
mod place {
    use web_sys::{Storage, window};
    fn shelf() -> Option<Storage> { window()?.local_storage().ok()? }
    pub fn get(name: &str) -> Option<String> { shelf()?.get_item(name).ok()? }
    /// False when the store is full or may not be used.
    pub fn put(name: &str, text: &str) -> bool { shelf().is_some_and(|s| if text.is_empty() { s.remove_item(name) } else { s.set_item(name, text) }.is_ok()) }
    pub fn read(name: &str) -> Option<String> { get(&format!("ermo-{name}")) }
    pub fn write(name: &str, text: &str) { put(&format!("ermo-{name}"), text); }
    pub fn copy(text: &str) { if let Some(w) = window() { let _ = w.navigator().clipboard().write_text(text); } }
    pub fn pasted() -> String { String::new() }
}

#[cfg(not(target_arch = "wasm32"))]
mod place {
    use std::path::PathBuf;

    fn folder() -> Option<PathBuf> {
        let var = |n: &str| std::env::var_os(n).filter(|v| !v.is_empty()).map(PathBuf::from);
        if let Some(p) = var("ERMO_HOME") { return Some(p) }
        if cfg!(windows) { return Some(var("APPDATA")?.join("ermo")) }
        if cfg!(target_os = "macos") { return Some(var("HOME")?.join("Library/Application Support/ermo")) }
        Some(var("XDG_CONFIG_HOME").or_else(|| Some(var("HOME")?.join(".config")))?.join("ermo"))
    }
    pub fn get(name: &str) -> Option<String> { std::fs::read_to_string(folder()?.join(name)).ok() }
    pub fn read(name: &str) -> Option<String> { get(name) }
    pub fn write(name: &str, text: &str) { put(name, text); }
    pub fn put(name: &str, text: &str) -> bool {
        let Some(folder) = folder() else { return false };
        let path = folder.join(name);
        if text.is_empty() { return std::fs::remove_file(path).is_ok() }
        let _ = std::fs::create_dir_all(&folder);
        let mut how = std::fs::OpenOptions::new();
        how.write(true).create(true).truncate(true);
        #[cfg(unix)]
        std::os::unix::fs::OpenOptionsExt::mode(&mut how, 0o600);
        how.open(path).and_then(|mut f| std::io::Write::write_all(&mut f, text.as_bytes())).is_ok()
    }
    pub fn copy(text: &str) { if let Ok(mut c) = arboard::Clipboard::new() { let _ = c.set_text(text); } }
    pub fn pasted() -> String { arboard::Clipboard::new().and_then(|mut c| c.get_text()).unwrap_or_default() }
}

pub use place::*;

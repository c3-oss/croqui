//! Lists the files of `content/` for the crate to carry.

use std::{env, fs, path::Path};

fn gather(folder: &Path, out: &mut Vec<String>) {
    println!("cargo:rerun-if-changed={}", folder.display());
    let Ok(read) = fs::read_dir(folder) else { return };
    for p in read.flatten().map(|e| e.path()) {
        if p.is_dir() { gather(&p, out) } else if p.extension().is_some_and(|e| e == "json") { println!("cargo:rerun-if-changed={}", p.display()); out.push(p.display().to_string()) }
    }
}

fn main() {
    println!("cargo:rerun-if-env-changed=ERMO_CONTENT");
    let root = env::var("ERMO_CONTENT").map_or_else(|_| Path::new(&env::var("CARGO_MANIFEST_DIR").unwrap()).join("../content"), Into::into);
    let mut files = vec![];
    gather(&root, &mut files);
    assert!(!files.is_empty(), "there is no content in {}", root.display());
    files.sort();
    let lines: String = files.iter().map(|f| format!("    ({:?}, include_str!({f:?})),\n", f.rsplit("content/").next().unwrap())).collect();
    fs::write(Path::new(&env::var("OUT_DIR").unwrap()).join("files.rs"), format!("pub static FILES: &[(&str, &str)] = &[\n{lines}];\n")).unwrap();
}

// Writes `design/credits/code.md`: the crates by others inside the browser program and the desktop client, with their licenses.
// `node tools/crates.mjs [--check]`; with `--check` it only says whether the file fits `Cargo.lock`.

import { execFileSync } from "node:child_process"
import { existsSync, readFileSync, readdirSync, writeFileSync } from "node:fs"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"

const root = fileURLToPath(new URL("..", import.meta.url)), file = join(root, "design/credits/code.md")
const cargo = (...words) => execFileSync("cargo", words, { cwd: root, encoding: "utf8", maxBuffer: 1 << 28, stdio: ["ignore", "pipe", "inherit"] })
const inside = (target) => new Set(cargo("tree", "--locked", "-p", "ermo-client", "-e", "normal,no-proc-macro", "--target", target, "--prefix", "none", "--format", "{p}").split("\n").map((l) => l.split(" ").slice(0, 2).join(" ")))
const browser = inside("wasm32-unknown-unknown"), desktop = new Set(["aarch64-apple-darwin", "x86_64-apple-darwin", "x86_64-pc-windows-msvc", "x86_64-unknown-linux-gnu"].flatMap((t) => [...inside(t)]))
const crates = JSON.parse(cargo("metadata", "--locked", "--format-version", "1")).packages.filter((p) => p.source).map((p) => ({ ...p, key: `${p.name} v${p.version}` })).filter((p) => browser.has(p.key) || desktop.has(p.key)).sort((a, b) => a.key < b.key ? -1 : 1)

// Where a crate offers several licenses, it is used under the first of these.
const ORDER = ["Unlicense", "Apache-2.0", "MIT", "Zlib", "ISC", "BSL-1.0", "Unicode-3.0", "MPL-2.0"]
const used = (p) => p.license.replaceAll("/", " OR ").split(" AND ").map((part) => {
    const offered = part.replace(/[()]/g, "").split(" OR ").map((l) => l.trim().replace(" WITH LLVM-exception", ""))
    const one = ORDER.find((l) => offered.includes(l))
    if (!one) throw new Error(`${p.key} is under ${p.license}, which nobody has read yet`)
    return one
})
const texts = (p, name) => readdirSync(dirname(p.manifest_path)).filter((f) => name.test(f)).sort().map((f) => readFileSync(join(dirname(p.manifest_path), f), "utf8").replaceAll("\r", ""))
const under = (l) => crates.filter((p) => used(p).includes(l))
const plain = (t) => t.split("\n").map((l) => l.trimEnd()).join("\n").trim()

/// Every line of a crate that names who holds the rights, or its authors where it brings no such line.
function holders(p, l) {
    const own = texts(p, new RegExp(`^(licen[sc]e|copying|copyright)([-._]?${l.split("-")[0]})?(\\.(md|txt))?$`, "i"))
    const lines = [...new Set(own.flatMap((t) => t.split("\n")).map((s) => s.trim()).filter((s) => /^(copyright|©) /i.test(s) && !/^copyright (notice|holder|license|and )|[{[]yyyy/i.test(s)).map((s) => s.replace(/ or$/, "")))]
    return lines.length ? lines.join("; ") : p.authors.length ? `by ${p.authors.map((a) => a.replace(/ *<[^>]*>/, "")).join(", ")}` : "no name given"
}
/// The text of a license as one of the crates brings it, without the lines that `holders` tells.
function text(l, name) {
    const found = under(l).flatMap((p) => texts(p, name)).map(plain).find((t) => t.length > 400)
    if (!found) throw new Error(`no crate brings the text of ${l}`)
    return found.split("\n").filter((s) => !/^(copyright \(c\)|copyright ©|copyright \d)/i.test(s.trim())).join("\n").replace(/\n{3,}/g, "\n\n").trim()
}

const WORDS = { "Apache-2.0": /^licen[sc]e[-_.]apache(\.(md|txt))?$/i, MIT: /^licen[sc]e[-_.]mit(\.(md|txt))?$|^licen[sc]e(\.(md|txt))?$/i, Zlib: /^licen[sc]e([-_.]zlib)?(\.(md|txt))?$/i, ISC: /^licen[sc]e(\.(md|txt))?$/i, "Unicode-3.0": /^licen[sc]e(\.(md|txt))?$/i }
const NAMED = ["MIT", "Zlib", "ISC", "Unicode-3.0"]
const toolchain = readFileSync(join(root, "rust-toolchain.toml"), "utf8").match(/channel = "([^"]+)"/)[1]
const notices = under("Apache-2.0").flatMap((p) => texts(p, /^notice/i).map((t) => `**${p.name}**\n\n\`\`\`text\n${plain(t)}\n\`\`\``))
const row = (p) => `| [${p.name}](${p.repository ?? `https://crates.io/crates/${p.name}`}) | ${p.version} | ${p.license} | ${[browser.has(p.key) && "browser", desktop.has(p.key) && "desktop"].filter(Boolean).join(", ")} |`

const out = `# Code by others in the programs

The browser program and the desktop client are built from the crates below and from the standard library of Rust ${toolchain}
([source](https://github.com/rust-lang/rust), MIT OR Apache-2.0). None of them is changed. The page of a crate with its source is
\`https://crates.io/crates/<name>/<version>\`. Where several licenses are offered, the crate is used here under the first one of this
order: ${ORDER.join(", ")}. \`tools/crates.mjs\` writes this list from \`Cargo.lock\`.

| Crate | Version | License | In |
| --- | --- | --- | --- |
${crates.map(row).join("\n")}

## Source of the crates under the Mozilla Public License 2.0

${under("MPL-2.0").map((p) => `- ${p.name} ${p.version}: <https://crates.io/api/v1/crates/${p.name}/${p.version}/download>, also in <${p.repository}>`).join("\n")}

They are used unchanged. The license is at <https://mozilla.org/MPL/2.0/>.

${NAMED.filter((l) => under(l).length).map((l) => `## ${l}\n\n${under(l).map((p) => `- ${p.name}: ${holders(p, l)}`).join("\n")}\n\n\`\`\`text\n${text(l, WORDS[l])}\n\`\`\``).join("\n\n")}

## Apache-2.0

${notices.length ? `${notices.join("\n\n")}\n\n` : ""}\`\`\`text
${text("Apache-2.0", WORDS["Apache-2.0"])}
\`\`\`
`

if (process.argv.includes("--check")) {
    const fits = existsSync(file) && readFileSync(file, "utf8") === out
    console.log(fits ? `ok   ${crates.length} crates by others are named` : "FAIL design/credits/code.md does not fit Cargo.lock: make crates")
    process.exit(fits ? 0 : 1)
}
writeFileSync(file, out)
console.log(`design/credits/code.md: ${crates.length} crates, ${(out.length / 1000).toFixed(0)} KB`)

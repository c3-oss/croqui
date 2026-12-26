// Writes the game as plain files, for hosts that run no program of ours.
// `node tools/site.mjs site [address]` writes the page to `.build/site`, with pictures, sounds and maps unless they lie at the address.
// `node tools/site.mjs assets [address]` writes what lies there to `.build/assets`, with what the last two versions at the address need.

import { createHash } from "node:crypto"
import { constants } from "node:fs"
import { copyFile, mkdir, readFile, readdir, rmdir, stat, unlink, writeFile } from "node:fs/promises"
import { dirname, join } from "node:path"
import { fileURLToPath, pathToFileURL } from "node:url"

const root = fileURLToPath(new URL("..", import.meta.url))
const SOURCES = { art: join(root, "art"), audio: join(root, "audio"), maps: process.env.MAPS ?? join(root, "maps/out") }
const BUILT = join(root, ".build/web")
// Versions that keep their files at the address: the new one and two before it, for pages that are still open.
const KEPT = 3
// After an upload some addresses are still empty for two or three minutes. So often, and so many seconds apart, is asked.
const TRIES = 8, PAUSE = 30

const digest = (bytes) => createHash("sha256").update(bytes).digest("hex").slice(0, 10)
const named = (path, mark) => path.replace(/\.(\w+)$/, `.${mark}.$1`)
const there = (path) => stat(path).then(() => true, () => false)

async function walk(folder, name = "") {
    const all = await readdir(folder, { withFileTypes: true })
    return (await Promise.all(all.map((e) => e.isDirectory() ? walk(join(folder, e.name), `${name}${e.name}/`) : [`${name}${e.name}`]))).flat()
}
async function many(list, work) { const left = [...list]; await Promise.all(Array.from({ length: 16 }, async () => { while (left.length) await work(left.pop()) })) }

/// What the program may ask for: path, mark and source of each file.
async function assets() {
    const all = []
    for (const [name, folder] of Object.entries(SOURCES)) for (const file of await walk(folder)) if (/^(?!make\/)[\w./-]+\.(json|ogg|webp)$/.test(file)) all.push({ path: `${name}/${file}`, from: join(folder, file) })
    await many(all, async (a) => { a.mark = digest(await readFile(a.from)) })
    return all.sort((a, b) => a.path < b.path ? -1 : 1)
}

/// Copies files and removes from the folder what is not among them. A copy shares its place on the disk where the disk can do that.
async function lay(folder, copies, texts) {
    const wanted = new Set([...copies.keys(), ...texts.keys()])
    await mkdir(folder, { recursive: true })
    for (const old of await walk(folder)) if (!wanted.has(old)) {
        await unlink(join(folder, old))
        for (let up = dirname(old); up !== "."; up = dirname(up)) if (!await rmdir(join(folder, up)).then(() => true, () => false)) break
    }
    await many(copies, async ([to, from]) => { await mkdir(dirname(join(folder, to)), { recursive: true }); await copyFile(from, join(folder, to), constants.COPYFILE_FICLONE) })
    await many(texts, async ([to, text]) => { await mkdir(dirname(join(folder, to)), { recursive: true }); await writeFile(join(folder, to), text) })
}

/// The page for a host of plain files. `beside` lies in the folder `mark`, so that a browser never mixes two versions of the program.
// The script of the page cannot say that it is missing itself: a browser may keep a page longer than its folder is online.
const GONE = `addEventListener("error", ({ target }) => { if (target.localName === "img") target.replaceWith(target.alt); if (target.localName !== "script") return; const veil = document.getElementById("veil"); veil.className = "stopped"; veil.querySelector("p").textContent = veil.dataset.gone }, true)`

export function page(html, { mark, beside, size, place, release = Math.floor(Date.now() / 1000) }) {
    const put = (from, to) => { if (!html.includes(from)) throw new Error(`web/index.html has no ${from}`); html = html.replace(from, () => to) }
    const far = /^https?:/.test(place) ? new URL(place).origin : ""
    const policy = `default-src 'self'; script-src 'self' 'wasm-unsafe-eval' 'sha256-${createHash("sha256").update(GONE).digest("base64")}'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; media-src 'self' blob:; connect-src 'self' ${far}`.trim() + "; base-uri 'none'; form-action 'none'"
    put(`<meta charset="utf-8">`, `<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="${policy}">\n<meta name="referrer" content="no-referrer">${far && `\n<link rel="preconnect" crossorigin href="${far}">`}`)
    put(`name="ermo-home" content="server"`, `name="ermo-home" content="here"`)
    put(`name="ermo-assets" content=""`, `name="ermo-assets" content="${place}"`)
    put(`<title>`, `<!-- When this page was made. A page opens no save of a later one. -->\n<meta name="ermo-release" content="${release}">\n<title>`)
    put(`<script type="module"`, `<script>${GONE}</script>\n<script type="module"`)
    put(`src="start.js"`, `src="start.js" data-size="${size}"`)
    return html.replace(/(href|src)="([\w.]+)"/g, (all, how, file) => beside.includes(file) ? `${how}="${mark}/${file}"` : all)
}

/// The versions at an address, the newest first.
async function releases(address) {
    const said = await fetch(`${address}/releases.json`, { cache: "no-store" })
    if (!said.ok) throw new Error(`${said.status} for ${address}/releases.json`)
    const all = await said.json()
    if (!all.every((r) => r.files.every((f) => /^(art|audio|maps)(\/\w[\w.-]*)+$/.test(f)))) throw new Error(`${address}/releases.json names files that are not ours`)
    return all
}

async function patient(work) {
    for (let left = TRIES - 1; ; left--) try { return await work() } catch (why) {
        if (!left) throw why
        console.log(`${why.message}\nAsking again in ${PAUSE} seconds, ${left} times at most`)
        await new Promise((done) => setTimeout(done, PAUSE * 1000))
    }
}

async function writeSite(address) {
    const all = await assets()
    if (address) await patient(async () => {
        const has = new Set((await releases(address)).flatMap((r) => r.files)), missing = all.filter((a) => !has.has(named(a.path, a.mark)))
        if (missing.length) throw new Error(`${missing.length} of ${all.length} files of this version are not at ${address}, ${missing[0].path} for one. Bring them there first: make assets ASSETS=${address}, then the upload as in design/TECH.md`)
    })
    const beside = new Map([...["ermo.js", "ermo_bg.wasm"].map((f) => [f, join(BUILT, f)]), ...["start.js", "pictures.js", "title.webp", "name.webp"].map((f) => [f, join(root, "web", f)])])
    const list = JSON.stringify(Object.fromEntries(all.map((a) => [a.path, a.mark])))
    const mark = digest(Buffer.concat([...await Promise.all([...beside.values()].map((f) => readFile(f))), Buffer.from(list)]))
    const html = page(await readFile(join(root, "web/index.html"), "utf8"), { mark, beside: [...beside.keys(), "files.json"], size: (await stat(beside.get("ermo_bg.wasm"))).size, place: address || "." })
    const copies = new Map([...beside].map(([to, from]) => [`${mark}/${to}`, from]))
    copies.set("icon.png", join(root, "web/icon.png")).set("credits.txt", join(BUILT, "credits.txt"))
    if (!address) for (const a of all) copies.set(named(a.path, a.mark), a.from)
    await lay(join(root, ".build/site"), copies, new Map([["index.html", html], [`${mark}/files.json`, list]]))
    await tell(".build/site")
}

async function writeAssets(address) {
    const folder = join(root, ".build/assets")
    const all = await assets()
    const copies = new Map(all.map((a) => [named(a.path, a.mark), a.from]))
    const now = { mark: digest([...copies.keys()].join("\n")), files: [...copies.keys()] }
    const kept = [now, ...(address ? await patient(() => releases(address)) : []).filter((r) => r.mark !== now.mark)].slice(0, KEPT)
    const older = [...new Set(kept.flatMap((r) => r.files))].filter((f) => !copies.has(f))
    const texts = new Map([["releases.json", JSON.stringify(kept)], ["_headers", HEADERS]])
    await many(older, async (file) => {
        const mine = join(folder, file), bytes = await there(mine) ? await readFile(mine) : Buffer.from(await fetch(`${address}/${file}`).then((said) => { if (!said.ok) throw new Error(`${said.status} for ${file}`); return said.arrayBuffer() }))
        if (digest(bytes) !== file.split(".").at(-2)) throw new Error(`${file} is not what its name says`)
        texts.set(file, bytes)
    })
    await lay(folder, copies, texts)
    console.log(`version ${now.mark}, ${all.length} files, and ${older.length} that ${kept.length - 1} older versions need`)
    await tell(".build/assets")
}

// Every address holds one content for good, except the list of versions.
const HEADERS = `/*
  Access-Control-Allow-Origin: *
  X-Content-Type-Options: nosniff
${Object.keys(SOURCES).map((name) => `/${name}/*\n  Cache-Control: public, max-age=31536000, immutable\n`).join("")}`

async function tell(folder) {
    const files = await walk(join(root, folder)), sizes = await Promise.all(files.map((f) => stat(join(root, folder, f)).then((s) => s.size)))
    console.log(`${folder}: ${files.length} files, ${(sizes.reduce((a, b) => a + b, 0) / 1e6).toFixed(1)} MB, the largest ${(Math.max(...sizes) / 1e6).toFixed(1)} MB`)
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) {
    const [what, address = ""] = process.argv.slice(2)
    const work = { site: writeSite, assets: writeAssets }[what]
    if (!work || address && !/^https?:\/\/[^/]+(\/[\w-]+)*$/.test(address)) { console.error("node tools/site.mjs site|assets [https://address without a slash at the end]"); process.exit(2) }
    await work(address).catch((why) => { console.error(why.message); process.exit(1) })
}

// A host of plain files that knows nothing of the game: types, gzip and ten minutes of cache, as GitHub Pages sends them.
// `node check/host.mjs [port]` serves `.build/site` until it is stopped.

import { readFile } from "node:fs/promises"
import { createServer } from "node:http"
import { extname, join } from "node:path"
import { fileURLToPath, pathToFileURL } from "node:url"
import { gzipSync } from "node:zlib"

const KINDS = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".json": "application/json", ".wasm": "application/wasm", ".txt": "text/plain; charset=utf-8", ".webp": "image/webp", ".png": "image/png", ".ogg": "audio/ogg" }

/// Serves a folder beneath `under`. `instead` replaces files by text, or by null for none, and `asked` is every address somebody wanted, with the answer. A request that `mute`
/// is true for gets none.
export async function host(folder, { under = "", headers = {}, instead = {}, mute = () => false, port = 0 } = {}) {
    const asked = [], small = new Map()
    const server = createServer(async ({ url, method }, answer) => {
        const path = new URL(url, "http://host").pathname
        if (mute(path)) return
        const file = path.startsWith(`${under}/`) ? path.slice(under.length + 1) || "index.html" : null
        const kind = KINDS[extname(file ?? "")]
        const bytes = file === null || file.split("/").includes("..") ? null : file in instead ? instead[file] && Buffer.from(instead[file]) : await readFile(join(folder, file)).catch(() => null)
        asked.push([path, bytes === null ? 404 : 200])
        if (bytes === null || !kind || !["GET", "HEAD"].includes(method)) { answer.writeHead(404, headers).end(); return }
        const shrinks = /text|json|wasm/.test(kind)
        if (shrinks && !small.get(file)?.bytes.equals(bytes)) small.set(file, { bytes, gzip: gzipSync(bytes) })
        answer.writeHead(200, { "Content-Type": kind, "Cache-Control": "max-age=600", ...(shrinks && { "Content-Encoding": "gzip" }), ...headers }).end(shrinks ? small.get(file).gzip : bytes)
    })
    await new Promise((done) => server.listen(port, "127.0.0.1", done))
    return { url: `http://127.0.0.1:${server.address().port}${under}`, asked, close: () => new Promise((done) => { server.close(done); server.closeAllConnections() }) }
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) {
    const { url } = await host(fileURLToPath(new URL("../.build/site", import.meta.url)), { under: "/2026-12-24-ermo", port: Number(process.argv[2] ?? 4242) })
    console.log(`${url}/`)
}

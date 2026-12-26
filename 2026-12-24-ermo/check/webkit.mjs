// Plays in the engine of Safari, in a window that stays off the screen: on a server at two sizes, and the plain files of `make site`.
// `node check/webkit.mjs [folder for pictures]`

import { spawn } from "node:child_process"
import { mkdir } from "node:fs/promises"
import { join } from "node:path"
import { tied } from "./browser.mjs"
import { root, serve } from "./game.mjs"
import { host } from "./host.mjs"

if (process.platform !== "darwin") { console.log("ok   webkit: only a Mac has it"); process.exit(0) }
const pictures = process.argv[2]
if (pictures) await mkdir(pictures, { recursive: true })
const server = await serve(), site = await host(process.env.SITE ?? join(root, ".build/site"), { under: "/2026-12-24-ermo" })
let failed = 0
try {
    for (const [url, width, height] of [[server.url, 1500, 850], [server.url, 900, 1000], [site.url, 1280, 800]]) {
        const safari = tied(spawn(join(root, ".build/webkit"), [`${url}/`, width, height, join(root, "check/webkit.js"), ...(pictures ? [join(pictures, `webkit-${width}.png`)] : [])].map(String), { stdio: ["ignore", "pipe", "ignore"] }))
        let words = ""
        safari.stdout.on("data", (piece) => { words += piece })
        const code = await new Promise((done) => safari.once("close", done))
        console.log(words.trimEnd())
        if (code !== 0 || !words.includes("ok") || words.includes("FAIL")) failed++
    }
} finally { await server.close(); await site.close() }
process.exit(failed ? 1 : 0)

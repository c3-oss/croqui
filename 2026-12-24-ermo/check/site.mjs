// Plays the plain files of `make site` in a Chrome without a window: a new person, a walk, a fight, and the person is still there after a reload.
// With WebGPU everything comes from one folder, with WebGL 2 pictures, sounds and maps come from a second host. A site that was made with
// ASSETS is played as it is, with files from the real address.
// `node check/site.mjs [folder for pictures] [webgpu|webgl]`

import { readFile, readdir, stat } from "node:fs/promises"
import { join } from "node:path"
import { page as write } from "../tools/site.mjs"
import { browse } from "./browser.mjs"
import { Hand, ledger, nap, root } from "./game.mjs"
import { host } from "./host.mjs"

const args = process.argv.slice(2), kinds = ["webgpu", "webgl"].filter((k) => !args.some((a) => /^web/.test(a)) || args.includes(k))
const pictures = args.find((a) => !/^web(gpu|gl)$/.test(a))
const site = process.env.SITE ?? join(root, ".build/site"), under = "/2026-12-24-ermo"
const mark = (await readdir(site)).find((f) => /^[0-9a-f]{10}$/.test(f))
const real = (await readFile(join(site, "index.html"), "utf8")).match(/name="ermo-assets" content="(https:[^"]+)"/)?.[1]
const map = async (id) => JSON.parse(await readFile(join(process.env.MAPS ?? join(root, "maps/out"), `${id}.json`), "utf8"))
const [halfway, verge] = [await map("halfway"), await map("verge")]
const failed = []

/// The page as it is for another host of pictures, sounds and maps.
async function apart(place) {
    const beside = await readdir(join(site, mark)), { length } = await readFile(join(site, mark, "ermo_bg.wasm"))
    return write(await readFile(join(root, "web/index.html"), "utf8"), { mark, beside, size: length, place })
}

for (const kind of kinds) {
    const book = ledger(`site ${kind}`), { check } = book, gl = kind === "webgl", far = gl && !real
    let swallowed = 0
    const needed = /\/art\/props\/halfway_market\.[0-9a-f]{10}\.webp$/, mute = (path) => needed.test(path) && !swallowed++
    const shelf = far ? await host(site, { headers: { "Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=31536000, immutable" }, mute }) : null
    const home = await host(site, { under, instead: far ? { "index.html": await apart(shelf.url) } : {} })
    const chrome = await browse(["--enable-unsafe-webgpu"])
    try {
        const watch = `window.pieces = 0; window.idle = 0; window.steps = []; { const Own = Worker; window.Worker = class extends Own { constructor(...how) { super(...how); this.addEventListener("message", ({ data }) => data ? pieces++ : idle++); this.addEventListener("error", () => idle++) } } }
            addEventListener("DOMContentLoaded", () => new MutationObserver(() => steps.push(Number(document.getElementById("line").getAttribute("aria-valuenow")))).observe(document.getElementById("line"), { attributeFilter: ["aria-valuenow"] }))`
        const page = await chrome.open(`${home.url}/`, { width: 1600, height: 900, before: watch + (gl ? `; Object.defineProperty(Navigator.prototype, "gpu", { get: () => undefined })` : "") })
        const hand = new Hand(page, book, pictures && join(pictures, kind))
        const play = (id) => page.until(`document.getElementById("ermo").dataset.map === "${id}" && document.getElementById("ermo").dataset.page === "play"`, 120)

        check("the people of this browser are the first page", await hand.on("people", 90), await hand.at("page"))
        const gpu = await hand.at("gpu")
        check(gl ? "WebGL draws it" : "WebGPU draws it", gl ? /gl/i.test(gpu) && !/webgpu/i.test(gpu) : /webgpu/i.test(gpu), gpu)
        const steps = await page.run("steps")
        check("the veil shows how much of the program is here", steps.some((s) => s > 0 && s < 40), steps.slice(0, 5).join(" "))
        await nap(1200)
        await hand.shot("door")
        await hand.press("people/new", 2)
        check("somebody can be made", await hand.press("make/class/warden", 10))
        await hand.fill("make/name", "Sorrel")
        await hand.press("make/go")
        check("who was made is on the list", await hand.find("people/enter", 10))
        await hand.press("people/enter")
        if (!check("the world opens", await play("halfway"), await hand.at("page"))) continue
        if (far) check("a picture without an answer is asked for again", swallowed > 1 && shelf.asked.some(([path]) => needed.test(path)), `${swallowed} requests`)
        await nap(2500)
        await hand.shot("play")

        const from = await hand.place()
        await hand.key("d", "KeyD", 700)
        const to = await hand.place()
        check("the character walks where the key says", (to[0] - from[0]) - (to[1] - from[1]) > 1.5, `${from} to ${to}`)
        await nap(1500)

        const [gx, gy, gw, gh] = halfway.portals.find((p) => p.to === "verge").area
        await hand.walk(gx + gw / 2, gy + gh / 2, halfway, undefined, 1)
        if (!check("the gate leads to the Verge", await play("verge"), await hand.at("map"))) continue
        await nap(2000)
        const { xp } = await hand.json("me"), [x, y, w, h] = verge.spawns[0].area
        await hand.walk(x + w / 2, y + h / 2, verge, undefined, 6)
        let blows = 0
        const learned = async () => { const me = await hand.json("me"); return me.xp > xp || me.level > 1 }
        for (const end = Date.now() + 90000; Date.now() < end && !await learned();) {
            const [foe] = await hand.seen("monster")
            if (!foe) { await nap(400); continue }
            await hand.click(foe[3], foe[4], { hold: 700 })
            if (++blows === 6) await hand.shot("fight")
        }
        check("a fight is won", await learned(), `${blows} blows, life ${await hand.at("life")}`)
        await hand.rest()

        const kept = Number(await hand.at("kept"))
        check("the browser keeps the game", await page.until(`Number(document.getElementById("ermo").dataset.kept) > ${kept}`, 25), await hand.at("kept"))
        const was = await hand.json("me")
        check("a worker unpacks the pictures", await page.run("pieces > 0 && idle === 0"), `${await page.run("pieces")} and ${await page.run("idle")} refusals`)
        const assets = () => page.loads().filter((l) => /\/(art|audio|maps)\//.test(l.url)), before = assets().length, wanted = new Set(assets().filter((l) => l.whole).map((l) => l.url))
        await page.call("Page.reload")
        check("the person is there after a reload", await hand.on("people", 60) && await hand.find("people/enter", 15))
        await hand.press("people/enter")
        check("and stands on the same map", await play(await hand.at("map") || "verge") && await hand.at("map") === "verge", await hand.at("map"))
        await nap(1500)
        const now = await hand.json("me")
        check("with everything it had", now && now.level === was.level && now.xp === was.xp && now.cells === was.cells && JSON.stringify(now.bag) === JSON.stringify(was.bag), `level ${now?.level}, ${now?.xp} experience, ${now?.cells} cells, ${now?.bag.length} things`)
        await hand.shot("again")
        const later = assets().slice(before).filter((l) => wanted.has(l.url)), again = later.filter((l) => !l.kept)
        check("the second visit takes its pictures from the browser", later.length > 50 && again.length === 0, `${later.length}, ${again.length} of them over the line, ${before - wanted.size} were still on their way before`)

        const lost = [...[...home.asked, ...(shelf?.asked ?? [])].filter(([, status]) => status !== 200).map(([path]) => path), ...page.loads().filter((l) => l.status >= 400).map((l) => l.url)]
        check("every address is inside the folder and has an answer", lost.length === 0, lost.slice(0, 4).join(", "))
        if (shelf || real) check("the page's own host gives the program alone", !home.asked.some(([path]) => /\/(art|audio|maps)\//.test(path)) && assets().every((l) => l.url.startsWith(`${real ?? shelf.url}/`)), `${home.asked.length} requests there, ${assets().length} at ${real ?? "the second host"}`)
        check("nothing went wrong on the page", page.problems.length === 0, page.problems.slice(0, 4).join(" | "))
        if (gl) continue
        await page.close()

        const html = await readFile(join(site, "index.html"), "utf8")
        check("the page says when it was made", Math.abs(html.match(/name="ermo-release" content="(\d+)"/)?.[1] - (await stat(join(site, "index.html"))).mtimeMs / 1000) < 60)
        for (const [what, instead] of [["whose folder is gone", { "index.html": html.replaceAll(mark, "0123456789") }], ["whose list is gone", { [`${mark}/files.json`]: null }]]) {
            const old = await host(site, { under, instead }), late = await chrome.open(`${old.url}/`)
            check(`a page ${what} asks to be loaded again`, await late.until(`document.querySelector("#veil.stopped p")?.textContent.startsWith("There is a new version")`, 20), await late.run(`document.querySelector("#veil p")?.textContent`))
            await nap(3000)
            const asked = old.asked.filter(([path]) => path.endsWith("files.json")).length
            check(`and a page ${what} does not ask for ever`, asked < 8, `${asked} times for the list`)
            await late.close(); await old.close()
        }
    } finally {
        failed.push(...book.failed)
        await chrome.close()
        await home.close()
        await shelf?.close()
    }
}
process.exit(failed.length ? 1 : 0)

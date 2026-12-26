// Plays from the first page to a fight, a craft and a sale, in a Chrome without a window.
// `node check/play.mjs [folder for pictures] [--webgl]`

import { browse } from "./browser.mjs"
import { Hand, agent, ledger, nap, serve } from "./game.mjs"

const args = process.argv.slice(2)
const webgl = args.includes("--webgl")
const book = ledger(webgl ? "webgl" : "webgpu")
const { check } = book
const server = await serve()
const chrome = await browse(["--enable-unsafe-webgpu"])
try {
    // Whatever the page sends to the speakers leaves its loudest point here.
    const listen = `window.heard = 0; const send = AudioBuffer.prototype.copyToChannel; AudioBuffer.prototype.copyToChannel = function (data, ...rest) { for (let i = 0; i < data.length; i += 16) window.heard = Math.max(window.heard, Math.abs(data[i])); return send.call(this, data, ...rest) };`
    // Shaders that only one of the compilers takes leave a black window and no word in the console.
    const complain = `window.complaints = []; if (window.GPUAdapter) { const ask = GPUAdapter.prototype.requestDevice; GPUAdapter.prototype.requestDevice = async function (...how) { const device = await ask.apply(this, how); device.addEventListener("uncapturederror", (e) => complaints.push(e.error.message)); return device } };`
    // The key of an agent is only drawn, so it is read from the line.
    const watch = `window.keys = []; const Line = WebSocket; window.WebSocket = class extends Line { constructor(...how) { super(...how); this.addEventListener("message", async ({ data }) => { const bytes = data instanceof Blob ? await data.arrayBuffer() : data; const found = new TextDecoder("latin1").decode(bytes).match(/ermo_[0-9a-f]{48}/); if (found) keys.push(found[0]) }) } };`
    const page = await chrome.open(`${server.url}/`, { before: listen + complain + watch + (webgl ? `Object.defineProperty(Navigator.prototype, "gpu", { get: () => undefined })` : "") })
    const hand = new Hand(page, book, args.find((a) => !a.startsWith("--")))

    check("the title appears", await hand.on("title", 90))
    check("the veil is lifted", await page.until(`!document.getElementById("veil") || document.getElementById("veil").classList.contains("lifted")`, 10))
    const gpu = await hand.at("gpu")
    check(webgl ? "WebGL draws it" : "WebGPU draws it", webgl ? /gl/i.test(gpu) && !/webgpu/i.test(gpu) : /webgpu/i.test(gpu), gpu)
    const complaints = async () => { const all = await page.run("complaints"); check("the GPU has no complaint", all.length === 0, all[0]?.split("\n").slice(0, 2).join(" ") ?? "") }
    await complaints()

    // The page stays where it is while the hidden field takes the keyboard, in windows of any shape.
    await hand.press("title/tabs/1", 15)
    for (const [width, height] of [[1000, 500], [820, 1180], [1920, 1080], [1280, 720]]) {
        await page.call("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false })
        await nap(400)
        const places = new Set()
        for (const [name] of await hand.hot(/^title\/(account|pass|again)$/)) {
            await hand.press(name)
            await hand.write("x")
            places.add(await page.run(`(() => { const r = document.getElementById("ermo").getBoundingClientRect(); return [r.x, r.y, r.width, r.height, scrollX, scrollY, document.scrollingElement.scrollTop].join(" ") })()`))
            await hand.key("Backspace")
        }
        check(`a window of ${width} by ${height} is full and still while one types`, places.size === 1 && places.has(`0 0 ${width} ${height} 0 0 0`), [...places].join(", "))
    }

    if (!await hand.join("Wren", "warden", { pictures: true })) throw new Error("nobody got into the world")
    check("the server counts one", (await server.status()).online === 1)
    await nap(2500)
    await hand.shot("play")
    check("something is heard", await page.until("window.heard > 0.005", 8))

    const from = await hand.place()
    await hand.key("d", "KeyD", 700)
    const to = await hand.place()
    check("the character walks where the key says", (to[0] - from[0]) - (to[1] - from[1]) > 1.5, `${from} to ${to}`)
    await nap(500)
    const rest = await hand.place()
    check("the server agrees with where it stopped", Math.hypot(rest[0] - to[0], rest[1] - to[1]) < 1)
    // For a moment after the walking keys the left button strikes.
    await nap(1500)
    await hand.click(420, 430)
    await nap(1300)
    const walked = await hand.place()
    check("a click on the ground is a place to walk to", Math.hypot(walked[0] - rest[0], walked[1] - rest[1]) > 1, `${rest} to ${walked}`)

    await hand.key("Enter")
    await hand.write("Água no feijão")
    await hand.key("Enter")
    check("words with accents are heard", await page.until(`document.getElementById("ermo").dataset.said?.includes("Água no feijão")`, 6))
    for (const [key, code, name] of [["i", "KeyI", "Bag"], ["k", "KeyK", "Skills"], ["c", "KeyC", "Character"], ["j", "KeyJ", "Journal"], ["t", "KeyT", "Trades"], ["p", "KeyP", "Crew"], ["m", "KeyM", "Chart"]]) {
        await hand.key(key, code)
        await nap(350)
        check(`${code} opens ${name}`, (await hand.panels()).includes(name), (await hand.panels()).join(", "))
        await hand.shot(name.toLowerCase())
        await hand.key(key, code)
        await nap(150)
    }
    check("the panels close again", (await hand.panels()).length === 0)
    await hand.key("Tab")
    await nap(350)
    await hand.shot("overlay")
    await hand.key("Tab")

    const [npc] = await hand.seen("npc")
    if (check("somebody of the hold is in view", npc)) {
        await hand.click(npc[3], npc[4])
        check(`${npc[2]} talks`, await hand.find(/^Talk\/answer/, 15))
        await nap(400)
        await hand.shot("talk")
        await hand.key("Escape")
    }

    const pace = await page.run(`new Promise((done) => { let n = 0; const start = performance.now(); const next = () => { n++; performance.now() - start < 3000 ? requestAnimationFrame(next) : done(n / 3) }; next() })`)
    console.log(`     ${pace.toFixed(0)} pictures each second`)
    await page.call("Page.reload")
    check("the browser remembers the account", await hand.on("people", 60))

    await hand.press("people/agent", 15)
    await hand.press("Agent/new", 5)
    if (check("the front door makes a key", await page.until("keys.length", 6))) {
        await nap(400)
        await hand.shot("key")
        await hand.press("Agent/close", 3)
        const drive = await agent(server.url, await page.run("keys.at(-1)"))
        await drive("build_hand", { name: "Marrow", model: "porter" })
        await drive("use_hand", { name: "Marrow" })
        const work = await drive("work", { orders: [{ do: "travel", to: "verge" }, { do: "gather", until: 50 }, { do: "travel", to: "halfway" }, { do: "hand_over" }] })
        check("a hand goes to work", work.includes("at work"), work.split("\n")[0])
        check("the front door shows the hand", await hand.find("people/hand/0", 8))
        await hand.press("people/hand/0")
        await nap(400)
        await hand.shot("hands")
        await hand.press("people/rest", 4)
        const gone = await (async () => { for (const end = Date.now() + 14000; Date.now() < end; await nap(300)) if (!(await hand.hot("people/rest")).length) return true; return false })()
        check("it goes to rest when its person says so", gone && /at rest/.test(await drive("hands")))
        await hand.press("people/person/0", 3)
    }
    await hand.press("people/enter", 15)
    check("and the character is where it was", await hand.on("play", 60))
    await complaints()
    check("nothing went wrong on the page", page.problems.length === 0)
    page.problems.slice(0, 12).forEach((p) => console.log(`     ${p}`))
    check("nothing went wrong in the world", (await server.status()).faults === 0)
} finally {
    await chrome.close()
    await server.close()
}
process.exit(book.failed.length ? 1 : 0)

// A server of its own for each check, and a hand that plays the page through its real interface.

import { spawn } from "node:child_process"
import { mkdtemp, mkdir, rm, writeFile } from "node:fs/promises"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { fileURLToPath } from "node:url"
import { tied } from "./browser.mjs"

export const root = fileURLToPath(new URL("..", import.meta.url))
export const nap = (ms) => new Promise((done) => setTimeout(done, ms))

export async function serve() {
    const home = await mkdtemp(join(tmpdir(), "ermo-"))
    const child = tied(spawn(process.env.SERVER ?? join(root, "target/release/ermo-server"), { env: { ...process.env, HOST: "127.0.0.1", PORT: "0", DATA: join(home, "ermo.sqlite"), SEED: "7" }, stdio: ["ignore", "pipe", "inherit"] }))
    const url = await new Promise((done, fail) => {
        let text = ""
        child.stdout.on("data", (piece) => { text += piece; const found = text.match(/http:\/\/\S+/); if (found) done(found[0]) })
        child.once("exit", (code) => fail(new Error(`the server left with ${code}`)))
    })
    return {
        url, home,
        status: () => fetch(`${url}/status`).then((r) => r.json()),
        async close() { const gone = new Promise((done) => child.once("exit", done)); child.kill(); await gone; await rm(home, { recursive: true, force: true }) },
    }
}

/// Collects what holds and what does not.
export function ledger(name) {
    const failed = []
    return {
        failed,
        check(what, fine, more = "") { console.log(`${fine ? "ok  " : "FAIL"} ${name}: ${what}${more ? ` (${more})` : ""}`); if (!fine) failed.push(what); return Boolean(fine) },
    }
}

/// An agent with the key of an account, on the address that the page shows.
export async function agent(url, key) {
    let id = 0
    const headers = { "Content-Type": "application/json", Accept: "application/json, text/event-stream", Authorization: `Bearer ${key}`, "MCP-Protocol-Version": "2025-06-18" }
    const call = async (method, params) => {
        const answer = await fetch(`${url}/mcp`, { method: "POST", headers, body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method, params }) })
        headers["Mcp-Session-Id"] ??= answer.headers.get("mcp-session-id")
        const line = (await answer.text()).split("\n").find((l) => l.includes('"jsonrpc"'))
        return JSON.parse(line.replace(/^data:/, "")).result
    }
    await call("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "check", version: "0" } })
    await fetch(`${url}/mcp`, { method: "POST", headers, body: JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) })
    return async (name, args = {}) => { const { content, isError } = await call("tools/call", { name, arguments: args }); if (isError) throw new Error(`${name}: ${content[0].text}`); return content[0].text }
}

const NUMBERS = { Enter: 13, Tab: 9, Escape: 27, Shift: 16, Alt: 18, " ": 32, Backspace: 8 }

export class Hand {
    constructor(page, book, pictures) { Object.assign(this, { page, book, pictures }) }

    /// One attribute that the client keeps on its canvas.
    at(name) { return this.page.run(`document.getElementById("ermo").dataset[${JSON.stringify(name)}] ?? ""`) }
    async json(name) { return JSON.parse(await this.at(name) || "null") }
    on(name, limit = 20) { return this.page.until(`document.getElementById("ermo").dataset.page === ${JSON.stringify(name)}`, limit) }
    async place() { return (await this.at("at")).split(" ").map(Number) }

    /// The controls of the last picture whose names fit.
    async hot(fits) { const all = await this.json("hot") ?? []; return all.filter(([name]) => fits instanceof RegExp ? fits.test(name) : name === fits) }
    async find(fits, limit = 6) {
        for (const end = Date.now() + limit * 1000; Date.now() < end; await nap(80)) { const [one] = await this.hot(fits); if (one) return one }
        return null
    }

    /// Waits until the client has told of a picture that knows everything done so far, and for two more: a panel takes no
    /// clicks in the picture after its first. Without it a key overtakes a click where pictures are slow.
    told() { return this.page.run(`new Promise((done) => { const next = requestAnimationFrame, o = new MutationObserver(() => { o.disconnect(); next(() => next(done)) }); o.observe(document.getElementById("ermo"), { attributeFilter: ["data-hot"] }); setTimeout(done, 5000) })`) }
    /// Waits until the feet rest, so that what is in view stays under the pointer.
    async stands(limit = 6) {
        let before = ""
        for (const end = Date.now() + limit * 1000; Date.now() < end;) { const now = await this.at("at"); if (now === before) return; before = now; await this.told() }
    }

    async point(x, y) { this.where = [x, y]; await this.page.call("Input.dispatchMouseEvent", { type: "mouseMoved", x, y, buttons: 0 }); await nap(50) }
    async click(x, y, { button = "left", hold = 50 } = {}) {
        await this.point(x, y)
        const buttons = button === "left" ? 1 : 2
        await this.page.call("Input.dispatchMouseEvent", { type: "mousePressed", x, y, button, buttons, clickCount: 1 })
        await nap(hold)
        await this.page.call("Input.dispatchMouseEvent", { type: "mouseReleased", x, y, button, buttons: 0, clickCount: 1 })
        await this.told()
    }
    /// Presses a control by its name. Says whether it was there.
    async press(fits, limit = 6, how) {
        const one = await this.find(fits, limit)
        if (!one) return false
        const [, x, y, w, h] = one
        await this.click(x + w / 2, y + h / 2, how)
        return true
    }
    async key(key, code, hold = 45) {
        const text = key.length === 1 ? key : key === "Enter" ? "\r" : undefined
        const windowsVirtualKeyCode = NUMBERS[key] ?? key.toUpperCase().charCodeAt(0)
        await this.page.call("Input.dispatchKeyEvent", { type: text ? "keyDown" : "rawKeyDown", key, code: code ?? key, text, windowsVirtualKeyCode })
        await nap(hold)
        await this.page.call("Input.dispatchKeyEvent", { type: "keyUp", key, code: code ?? key, windowsVirtualKeyCode })
        await this.told()
    }
    async write(text) { await this.page.call("Input.insertText", { text }); await this.told() }
    async fill(fits, text) { const there = await this.press(fits); if (there) await this.write(text); return there }

    /// Keeps a picture. A picture counts when it has many colours: a black window passes every other check.
    async shot(name) {
        const png = await this.page.shot()
        if (this.pictures) { await mkdir(this.pictures, { recursive: true }); await writeFile(join(this.pictures, `${name}.png`), png) }
        const colours = await this.page.run(`(async () => {
            const picture = await createImageBitmap(new Blob([Uint8Array.from(atob("${png.toString("base64")}"), (c) => c.charCodeAt(0))]))
            const c = new OffscreenCanvas(picture.width, picture.height).getContext("2d")
            c.drawImage(picture, 0, 0)
            return new Set(new Uint32Array(c.getImageData(0, 0, picture.width, picture.height).data.buffer)).size
        })()`)
        return this.book.check(`the picture "${name}" is drawn`, colours > 200, `${colours} colours`)
    }

    /// The panels that are open. Each has a knob that closes it.
    async panels() { return (await this.hot(/^[A-Z][a-z]+\/close$/)).map(([name]) => name.split("/")[0]) }
    async close() { for (let n = 0; n < 6 && (await this.panels()).length; n++) { await this.press(/^[A-Z][a-z]+\/close$/, 1) } }

    /// An account and a character, from the first page to the world.
    async join(name, look = "warden", { pictures = false } = {}) {
        const { check } = this.book
        if (!check("the title appears", await this.on("title", 90))) return false
        await this.press("title/tabs/1", 15)
        if (pictures) { await nap(1200); await this.shot("title") }
        let filled = true
        for (const [field, text] of [["account", `${name} account`.slice(0, 16)], ["pass", "a long night"], ["again", "a long night"]]) filled = await this.fill(`title/${field}`, text) && filled
        check("the account has a name and a password", filled)
        if (pictures) await this.shot("account")
        await this.press("title/go")
        if (!check("the account opens", await this.on("people", 20))) { await this.shot("refused"); return false }
        await this.press("people/new", 2)
        check(`somebody can be made, and there is a ${look}`, await this.press(`make/class/${look}`, 10))
        await this.fill("make/name", name)
        await nap(700)
        if (pictures) await this.shot("make")
        await this.press("make/go")
        check("who was made is on the list", await this.find("people/enter", 10))
        if (pictures) { await nap(700); await this.shot("people") }
        await this.press("people/enter")
        return check("the world opens", await this.on("play", 120))
    }

    /// Walks to a place of the map by a click on the plan in the chart. Gives up on feet that stand still for eight seconds.
    async walk(x, y, { w, h }, limit = 240, near = 2) {
        if (!(await this.panels()).includes("Chart")) await this.key("m", "KeyM")
        await this.press("Chart/tabs/1", 4)
        const ground = await this.find("Chart/ground", 4)
        if (!ground) return false
        const [, left, top, wide, high] = ground
        const scale = wide / (w + h), [dx, dy] = [x - w / 2, y - h / 2]
        await this.click(left + wide / 2 + (dx - dy) * scale, top + high / 2 + (dx + dy) * scale / 2)
        await this.key("m", "KeyM")
        await this.rest()
        let [before, moved] = ["", Date.now()]
        for (const end = Date.now() + limit * 1000; Date.now() < end && Date.now() - moved < 8000; await nap(200)) {
            const [px, py] = await this.place()
            if (Math.hypot(px - x, py - y) < near) return true
            if (`${px} ${py}` !== before) [before, moved] = [`${px} ${py}`, Date.now()]
        }
        return false
    }

    /// What one carries of a thing.
    async holds(item) { return ((await this.json("me"))?.bag ?? []).filter(([id]) => id === item).reduce((n, [, count]) => n + count, 0) }

    /// What is in view and fits, nearest first: `[id, kind, name, x, y, distance]`.
    async seen(kind, name = /./) { return (await this.json("seen") ?? []).filter((s) => (!kind || s[1] === kind) && name.test(s[2])).sort((a, b) => a[5] - b[5]) }

    /// Leaves the pointer in a corner where nothing lies under it.
    async rest() { await this.point(4, 4) }
}

// Plays the site in a browser without a window: main.mjs <site> [folder with the stills of the app]
import { writeFile } from "node:fs/promises"
import { browse, serve } from "./browser.mjs"

const [site, stills] = process.argv.slice(2)
const STYLES = ["maquete", "garoa", "masmorra", "parque", "metropole", "neon", "ermo", "hotel", "espectro", "portatil", "nanquim"]
const CITIES = ["jundiai", "rio", "brasilia", "salvador"]
const wait = (seconds) => new Promise((done) => setTimeout(done, seconds * 1000))
let failed = 0
const expect = (pass, claim) => {
    console.log((pass ? "ok    " : "FALHA ") + claim)
    if (!pass) failed++
}

const server = await serve(site, stills)
const chrome = await browse()
const ready = "['open', 'still'].includes(document.getElementById('garoa')?.dataset.state) || !!document.querySelector('.failed')"

// Counts what the page plays and keeps what it records.
const SPY = `
window.loops = []; window.files = []
window.Worker = class extends Worker { constructor(...a) { super(...a); this.addEventListener("message", ({ data }) => data.sides && loops.push({ loop: data.loop, seconds: data.sides[0].length / 48000, peak: data.sides[0].reduce((m, x) => Math.max(m, Math.abs(x)), 0) })) } }
window.AudioContext = class extends AudioContext { constructor(...a) { super(...a); window.audio = this } }
const click = HTMLAnchorElement.prototype.click
HTMLAnchorElement.prototype.click = function () { if (this.download) fetch(this.href).then((r) => r.blob()).then((b) => files.push({ name: this.download, type: b.type, size: b.size })); else click.call(this) }
window.shown = () => Object.fromEntries([...document.querySelectorAll("#controls canvas")].map((c) => [c.dataset.name, c.getBoundingClientRect().toJSON()]))
`

async function visit(query, options, trouble = "") {
    const page = await chrome.open("about:blank", options)
    await page.call("Page.addScriptToEvaluateOnNewDocument", { source: SPY + trouble })
    await page.call("Page.navigate", { url: server.url + query })
    await page.until(ready)
    page.press = async (key, modifiers = 0) => {
        const text = key.length === 1 ? key : undefined
        await page.call("Input.dispatchKeyEvent", { type: "keyDown", key, text, modifiers })
        await page.call("Input.dispatchKeyEvent", { type: "keyUp", key, modifiers })
        await wait(0.15)
    }
    page.mouse = (type, x, y, more = {}) => page.call("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1, ...more })
    page.kept = async (name) => JSON.parse((await page.run("localStorage.getItem('garoa')")) ?? "{}")[name]
    page.whole = () => page.problems.length === 0 || console.log(page.problems.join("\n"))
    return page
}

// MARK: Pictures

const views = [...STYLES.map((name, style) => ({ name, style, city: "" })), ...CITIES.map((name) => ({ name, style: 1, city: name }))]
const compare = async (page, name) => page.run(`(async () => {
    const read = async (src) => {
        const image = new Image()
        image.src = src
        await image.decode()
        const c = Object.assign(document.createElement("canvas"), { width: image.width, height: image.height }).getContext("2d")
        c.drawImage(image, 0, 0)
        return c.getImageData(0, 0, image.width, image.height).data
    }
    const web = await read(shot), app = ${stills ? `await read("stills/${name}.png")` : "web"}
    let [far, sum, square] = [0, 0, 0]
    for (let i = 0; i < web.length; i += 4) {
        if ([0, 1, 2].some((k) => Math.abs(web[i + k] - app[i + k]) > 24)) far++
        sum += web[i + 1]
        square += web[i + 1] ** 2
    }
    const n = web.length / 4
    return { far: far / n, spread: Math.sqrt(square / n - (sum / n) ** 2) }
})()`)
await Promise.all([0, 1, 2].map(async () => {
    for (let view; (view = views.shift()); ) {
        const page = await visit(`?still=0&place=0&size=1280x720&style=${view.style}&city=${view.city}`)
        const { far, spread } = await compare(page, view.name).catch(() => ({ far: 1, spread: 0 }))
        expect(page.whole() && spread > 12 && far < 0.05, `${view.name} is drawn${stills ? ` as in the app, ${(far * 100).toFixed(1)}% of its pixels differ` : ""}`)
        await page.close()
    }
}))

// MARK: Visit

const page = await visit("", { width: 1280, height: 800, density: 2 })
const shown = () => page.run("shown()")
expect("menu" in await shown() && !("bar" in await shown()), "the piece opens on its menu")
await page.press("ArrowDown")
await page.press("ArrowDown")
await page.press("ArrowRight")
await wait(2)
expect((await page.kept("town")) === 2, "the menu changes the city and remembers it")
await page.press("ArrowLeft")
await page.press("ArrowDown")
await page.press("ArrowRight")
await wait(1.5)
expect((await page.kept("style")) === 2, "the menu changes the style and remembers it")
await page.press("Escape")
expect("menu" in await shown(), "the opening menu stays until something is chosen")
for (let i = 0; i < 3; i++) await page.press("ArrowUp")
await page.press("Enter")
await wait(0.3)
const open = await shown()
expect("bar" in open && "map" in open && !("menu" in open), "exploring brings the bar and the small map")
expect(Object.values(open).every((r) => r.x >= 0 && r.y >= 0 && r.right <= 1280 && r.bottom <= 800) && open.bar.width > 500, "the controls fit the window")
const slot = { x: open.bar.x + open.bar.width / 2, y: open.bar.y + 14 }
await page.mouse("mouseMoved", slot.x, slot.y, { button: "none" })
await wait(0.3)
expect("note" in await shown(), "a slot tells its name under the pointer")
await page.mouse("mousePressed", slot.x, slot.y)
await page.mouse("mouseReleased", slot.x, slot.y)
await wait(1.5)
expect([6, 7].includes(await page.kept("style")), "a click on a slot changes the style")
expect(/^(url|image-set|-webkit-image-set)/.test(await page.run("document.getElementById('garoa').style.cursor")), "the pointer wears the style")
await page.press("t")
expect((await page.kept("tube")) === 0, "T switches the tube off, also for the next visit")
await page.press("t")
for (const key of ["]", "c", "C", "g", "q", "e", "l", "l", "4", "m", "m", "n", "n", "h", "h", " "]) await page.press(key)
await page.mouse("mousePressed", 600, 300)
for (let x = 600; x > 400; x -= 20) await page.mouse("mouseMoved", x, 320)
await page.mouse("mouseReleased", 400, 320)
await page.call("Input.dispatchMouseEvent", { type: "mouseWheel", x: 500, y: 300, deltaX: 0, deltaY: 120 })
expect(page.whole(), "keys, dragging and the wheel move the city")
await page.press("r")
await wait(3)
expect("badge" in await shown(), "a recording shows its time")
await page.press("r")
expect(await page.until("files.length === 1", 10), `a recording ends as a file, ${JSON.stringify(await page.run("files[0]"))}`)
await page.until("loops.length >= 8", 30)
const loops = await page.run("loops")
expect(loops.length >= 8 && loops.every((l) => l.seconds > 15 && l.peak > 0.01 && l.peak <= 1), `${loops.length} loops of music and places are made in the browser`)
expect(await page.run("audio.state") === "running", "the sound plays")
expect(page.whole(), "the visit ends without an error")
await page.close()

// MARK: Hands

for (const [name, width, height] of [["upright", 390, 844], ["lying", 844, 390]]) {
    const phone = await visit("?style=1", { width, height, density: 3, touch: true })
    const touch = async (type, ...points) => phone.call("Input.dispatchTouchEvent", { type, touchPoints: points.map(([x, y], id) => ({ x, y, id })) })
    const tap = async (x, y) => {
        await touch("touchStart", [x, y])
        await touch("touchEnd")
        await wait(0.4)
    }
    const { menu } = await phone.run("shown()")
    await tap(menu.x + 60, menu.y + 32)
    const now = await phone.run("shown()")
    expect("bar" in now && Object.values(now).every((r) => r.x >= -0.5 && r.y >= -0.5 && r.right <= width + 0.5 && r.bottom <= height + 0.5), `a phone held ${name} opens with a tap and shows every control`)
    await touch("touchStart", [width / 2 - 40, height / 2 - 30], [width / 2 + 40, height / 2 - 30])
    for (let d = 40; d < 90; d += 10) await touch("touchMove", [width / 2 - d, height / 2 - 30], [width / 2 + d, height / 2 - 30])
    await touch("touchEnd")
    await wait(0.5)
    if (stills) await writeFile(`${stills}/phone-${name}.png`, await phone.shot())
    expect(phone.whole(), `two fingers zoom on a phone held ${name}`)
    await phone.close()
}

// MARK: Trouble

await Promise.all([
    async () => {
        const page = await visit("", { width: 900, height: 600 })
        // Observers answer in the order they were made, so this one sees what the page leaves on the canvas.
        await page.run(`window.lights = []; new ResizeObserver(() => {
            const c = Object.assign(document.createElement("canvas"), { width: 32, height: 32 }).getContext("2d")
            c.drawImage(document.getElementById("city"), 0, 0, 32, 32)
            lights.push(c.getImageData(0, 0, 32, 32).data.reduce((sum, x, i) => sum + (i % 4 < 3 ? x : 0), 0) / 3072)
        }).observe(document.getElementById("garoa"))`)
        for (let i = 1; i <= 8; i++) {
            await page.call("Emulation.setDeviceMetricsOverride", { width: 900 + i * 20, height: 600 + i * 10, deviceScaleFactor: 1, mobile: false })
            await wait(0.15)
        }
        const [lights, wide] = await page.run("[lights, document.getElementById('city').width]")
        expect(lights.length > 7 && lights.every((light) => light > 15) && wide === 1060 && page.whole(), "the city stays in sight while the window changes size")
        await page.close()
    },
    async () => {
        const page = await visit("", {}, "WebGL2RenderingContext.prototype.checkFramebufferStatus = () => 0")
        await wait(1.5)
        expect(await page.run("!document.getElementById('lobby').hidden && document.querySelector('.failed p').textContent.startsWith('A cidade não abriu') && audio.state === 'closed'"), "a city that cannot be drawn says so and keeps quiet")
        await page.close()
    },
    async () => {
        const page = await visit("?style=1", {}, `
            const post = Worker.prototype.postMessage
            let asked = 0
            Worker.prototype.postMessage = function (job) { post.call(this, asked++ ? job : { ...job, loop: 9999 }) }`)
        expect(await page.until("loops.length === 4", 30) && page.whole(), "a loop that fails is made again")
        await page.close()
    },
].map((check) => check()))

await chrome.close()
server.close()
console.log(failed ? `${failed} falharam` : "tudo certo")
process.exit(failed ? 1 : 0)

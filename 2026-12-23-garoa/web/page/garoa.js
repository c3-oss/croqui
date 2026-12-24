import { makeGL } from "./gl.js"
import { open } from "./host.js"
import { makeSound } from "./sound.js"
import { makeLobby } from "./lobby.js"

const STYLES = ["maquete", "garoa", "masmorra", "parque", "metropole", "neon", "ermo", "hotel", "espectro", "portatil", "nanquim"]
// The order is the one of `Event` in Source/Page.swift.
const [TAKES, HOVER, LEAVE, PRESS, SLIDE, LIFT, HOLD, GRAB, DRAG, SWIVEL, RELEASE, APPROACH, SCROLL, ZOOM, FORGET, STARTED, RECORDING] = Array(17).keys()
const REACH = 14

const root = document.getElementById("garoa")
const canvas = document.getElementById("city")
const controls = document.getElementById("controls")
const wishes = new URLSearchParams(location.search)
const touch = matchMedia("(pointer: coarse)").matches
const small = touch && Math.min(screen.width, screen.height) < 600
const stand = document.documentElement.requestFullscreen ?? document.documentElement.webkitRequestFullscreen
const films = ["video/mp4;codecs=avc1.640033,mp4a.40.2", "video/mp4;codecs=hvc1.1.6.L183.B0,mp4a.40.2", "video/webm;codecs=vp9,opus", "video/mp4", "video/webm"]
    .filter((type) => canvas.captureStream && window.MediaRecorder?.isTypeSupported(type))
/// Ends when the city can no longer be drawn.
const over = new AbortController()

let city = null
let gl = null
let sound = null
let ink = null
/// Pixels of the screen in a point, and in a pixel of the controls.
let density = 1
let unit = 2

const memory = () => city.memory
const words = (at, length) => new TextDecoder().decode(new Uint8Array(city.memory.buffer, at, length))

// MARK: What stays between visits

const KEY = "garoa"
const kept = (() => {
    try { return JSON.parse(localStorage.getItem(KEY)) ?? {} } catch { return {} }
})()

function keep(name, value) {
    kept[name] = value
    try { localStorage.setItem(KEY, JSON.stringify(kept)) } catch {}
}

function chosen() {
    const wish = wishes.get("style")
    if (wish) {
        const plain = wish.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "")
        const at = /^\d+$/.test(plain) ? Number(plain) : STYLES.indexOf(plain)
        if (at >= 0 && at < STYLES.length) return at - 1
    }
    return Math.min(STYLES.length - 1, Math.max(0, kept.style ?? 1)) - 1
}

// MARK: Pictures for the city

function draw(width, height, paint) {
    const page = document.createElement("canvas")
    Object.assign(page, { width, height })
    const c = page.getContext("2d", { willReadFrequently: true })
    paint(c)
    return c.getImageData(0, 0, width, height)
}

function sign(name, note, size) {
    const face = (weight, em) => `${weight} ${em}px "Avenir Next Condensed", "Roboto Condensed", "Barlow Condensed", "Arial Narrow", "Liberation Sans Narrow", sans-serif`
    const probe = document.createElement("canvas").getContext("2d")
    const [big, little] = [size * 1.5, size * 0.72]
    const wide = [[name, face(600, big)], [note, face(500, little)]].map(([text, font]) => {
        probe.font = font
        return probe.measureText(text).width
    })
    const pad = size * 0.95
    const [tall, low] = [big * 1.366, little * 1.366]
    const width = Math.ceil(Math.max(...wide) + pad * 2)
    const height = Math.ceil(tall + low + pad * 0.95)
    return draw(width, height, (c) => {
        const box = (inset, radius) => {
            c.beginPath()
            c.roundRect(inset, inset, width - inset * 2, height - inset * 2, radius)
        }
        c.fillStyle = "rgb(14 41 107)"
        box(0, size * 0.22)
        c.fill()
        c.strokeStyle = "rgb(255 255 255 / 0.9)"
        c.lineWidth = Math.max(1, size * 0.055)
        box(size * 0.2, size * 0.1)
        c.stroke()
        c.fillStyle = "rgb(255 255 255 / 0.86)"
        c.font = face(500, little)
        c.fillText(note, pad, height - pad * 0.52 - little * 0.366)
        c.fillStyle = "white"
        c.font = face(600, big)
        c.fillText(name, pad, height - pad * 0.44 - low * 0.94 - big * 0.366)
    })
}

function strokes(points, counts, line, width, height, hard) {
    const image = draw(width, height, (c) => {
        Object.assign(c, { strokeStyle: "rgb(247 245 237)", lineWidth: line, lineJoin: "miter", miterLimit: 3 })
        let at = 0
        for (const count of counts) {
            c.beginPath()
            for (let i = 0; i < count; i++, at += 2) c.lineTo(points[at], points[at + 1])
            c.stroke()
        }
    })
    if (hard) for (let i = 3; i < image.data.length; i += 4) image.data[i] = image.data[i] > 127 ? 255 : 0
    return image
}

/// Premultiplied words of 0xAARRGGBB, as the city keeps its pictures, into a picture of the page.
function picture(at, width, height) {
    const pixels = new Uint32Array(city.memory.buffer, at, width * height)
    const image = new ImageData(width, height)
    pixels.forEach((p, i) => {
        const a = p >>> 24
        if (!a) return
        for (let k = 0; k < 3; k++) image.data[i * 4 + k] = (((p >> (16 - k * 8)) & 255) * 255) / a
        image.data[i * 4 + 3] = a
    })
    const made = document.createElement("canvas")
    Object.assign(made, { width, height })
    made.getContext("2d").putImageData(image, 0, 0)
    return made
}

const pictures = {
    page_sign(name, nameLength, note, noteLength, size, out) {
        ink = sign(words(name, nameLength), words(note, noteLength), size)
        new Int32Array(city.memory.buffer, out, 2).set([ink.width, ink.height])
    },
    page_strokes(points, counts, count, line, width, height, hard) {
        const lengths = new Int32Array(city.memory.buffer, counts, count)
        const total = lengths.reduce((sum, n) => sum + n, 0)
        ink = strokes(new Float32Array(city.memory.buffer, points, total * 2), lengths, line, width, height, hard)
    },
    page_ink(at) {
        const { data } = ink
        const out = new Uint32Array(city.memory.buffer, at, data.length / 4)
        for (let i = 0; i < out.length; i++) {
            const a = data[i * 4 + 3]
            const part = (k) => Math.round((data[i * 4 + k] * a) / 255)
            out[i] = ((a << 24) | (part(0) << 16) | (part(1) << 8) | part(2)) >>> 0
        }
    },
}

// MARK: Controls

const panels = new Map()

function place({ view, x, y }) {
    const scale = unit / density
    view.style.cssText = `left:${x * scale}px;top:${y * scale}px;width:${view.width * scale}px;height:${view.height * scale}px`
}

const desk = {
    page_size(width, height) { Object.assign(canvas, { width, height }) },
    page_panel(name, length, at, width, height, x, y) {
        const key = words(name, length)
        const view = picture(at, width, height)
        view.dataset.name = key
        const old = panels.get(key)
        if (old) old.view.replaceWith(view)
        else controls.append(view)
        const panel = { view, x, y }
        panels.set(key, panel)
        place(panel)
    },
    page_clear(name, length) {
        const key = words(name, length)
        panels.get(key)?.view.remove()
        panels.delete(key)
    },
    page_pointer(at, width, height, x, y) {
        if (touch) return
        const small = picture(at, width, height)
        const enlarge = (scale) => {
            const large = document.createElement("canvas")
            Object.assign(large, { width: Math.round(width * scale), height: Math.round(height * scale) })
            const c = large.getContext("2d")
            c.imageSmoothingEnabled = false
            c.drawImage(small, 0, 0, large.width, large.height)
            return `url(${large.toDataURL()})`
        }
        const hot = [x, y].map((n) => Math.round((n * unit) / density)).join(" ")
        root.style.cursor = `${enlarge(unit / density)} ${hot}, auto`
        // Where the browser knows how, the pointer is as sharp as the screen.
        if (density > 1) root.style.cursor = `image-set(${enlarge(unit)} ${density}x) ${hot}, auto`
    },
    page_keep: (name, length, value) => keep(words(name, length), value),
    page_full() {
        const leave = document.exitFullscreen ?? document.webkitExitFullscreen
        if (document.fullscreenElement ?? document.webkitFullscreenElement) leave.call(document)
        else Promise.resolve(stand?.call(document.documentElement)).catch(() => {})
    },
    page_record: (on) => (on ? record() : tape?.stop()),
}

// MARK: Recording

let tape = null

function record() {
    if (!films.length || tape) return
    // A picture of H.264 holds 36,864 blocks of 16 pixels a side, less than a 5K screen.
    const blocks = Math.ceil(canvas.width / 16) * Math.ceil(canvas.height / 16)
    const film = films.find((type) => blocks <= 36864 || !type.includes("avc1")) ?? films[0]
    const stream = canvas.captureStream(60)
    const ears = sound.context.createMediaStreamDestination()
    sound.bus.connect(ears)
    for (const track of ears.stream.getAudioTracks()) stream.addTrack(track)
    const pieces = []
    let broken = false
    const made = new MediaRecorder(stream, { mimeType: film, videoBitsPerSecond: Math.min(40e6, canvas.width * canvas.height * 9), audioBitsPerSecond: 192e3 })
    made.ondataavailable = ({ data }) => { if (data.size) pieces.push(data) }
    made.onerror = ({ error }) => {
        broken = true
        console.error(error)
    }
    made.onstop = () => {
        tape = null
        if (!over.signal.aborted) city.handle(RECORDING, 0, 0, 0)
        sound.bus.disconnect(ears)
        stream.getTracks().forEach((track) => track.stop())
        if (broken) return
        const now = new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString()
        const link = document.createElement("a")
        link.href = URL.createObjectURL(new Blob(pieces, { type: film }))
        link.download = `garoa ${now.slice(0, 10)} ${now.slice(11, 19).replaceAll(":", ".")}.${film.includes("mp4") ? "mp4" : "webm"}`
        link.click()
        setTimeout(() => URL.revokeObjectURL(link.href), 60e3)
    }
    made.start(1000)
    tape = made
    city.handle(RECORDING, 1, 0, 0)
}

// MARK: Hands

/// Fingers and buttons that are down, by number.
const hands = new Map()
let mode = null
let spread = 0
let last = { time: -1e9, x: 0, y: 0 }

const middle = () => {
    const all = [...hands.values()]
    return { x: all.reduce((sum, p) => sum + p.x, 0) / all.length, y: all.reduce((sum, p) => sum + p.y, 0) / all.length }
}
const apart = () => {
    const [a, b] = [...hands.values()]
    return Math.hypot(a.x - b.x, a.y - b.y)
}
/// Sends a place of the page to the controls, in their own pixels.
const tell = (event, e) => city.handle(event, Math.floor((e.clientX * density) / unit), Math.floor((e.clientY * density) / unit), e.pointerType === "touch" ? (REACH * density) / unit : 0)
/// The same place counted from the middle of the view, with y up.
const spot = (x, y) => [x - innerWidth / 2, innerHeight / 2 - y]

function down(e) {
    sound.wake()
    root.focus({ preventScroll: true })
    // The first finger of a gesture finds no other, unless the page missed one going up.
    if (e.isPrimary && hands.size) forget()
    root.setPointerCapture(e.pointerId)
    hands.set(e.pointerId, { x: e.clientX, y: e.clientY, far: false })
    city.handle(HOLD, 1, 0, 0)
    if (hands.size === 2 && (mode === "grab" || mode === "tap")) {
        if (mode === "tap") city.handle(LEAVE, 0, 0, 0)
        mode = "pinch"
        spread = apart()
        return
    }
    if (hands.size > 1) return
    const under = tell(TAKES, e)
    if (e.button === 0 && under) {
        // A finger presses when it leaves, so it can slide off a control it did not mean.
        mode = e.pointerType === "touch" && under === 1 ? "tap" : "press"
        return void tell(mode === "tap" ? HOVER : PRESS, e)
    }
    mode = e.button === 2 || (e.button === 0 && e.altKey) ? "turn" : e.button === 0 ? "grab" : null
    if (mode) city.handle(GRAB, mode === "turn" ? 1 : 0, 0, 0)
}

function move(e) {
    const hand = hands.get(e.pointerId)
    if (!hand) return void (e.pointerType !== "touch" && tell(HOVER, e))
    const before = middle()
    const [dx, dy] = [e.clientX - hand.x, e.clientY - hand.y]
    Object.assign(hand, { x: e.clientX, y: e.clientY })
    hand.sum = (hand.sum ?? 0) + Math.hypot(dx, dy)
    if (hand.sum > 8) hand.far = true
    if (mode === "press") tell(SLIDE, e)
    else if (mode === "tap") tell(HOVER, e)
    else if (mode === "turn") city.handle(SWIVEL, dx, 0, 0)
    else if (mode === "grab") city.handle(DRAG, dx, dy, 0)
    else if (mode === "pinch") {
        const [now, wide] = [middle(), apart()]
        city.handle(DRAG, now.x - before.x, now.y - before.y, 0)
        if (wide > 10) city.handle(ZOOM, ...spot(now.x, now.y), spread / wide)
        spread = Math.max(10, wide)
    }
}

function up(e) {
    sound.wake()
    const hand = hands.get(e.pointerId)
    if (!hand) return
    hands.delete(e.pointerId)
    if (hands.size > 1) return void (spread = apart())
    // The finger that stays goes on moving the city.
    if (hands.size) return void (mode === "pinch" && (mode = "grab"))
    const was = mode
    if (was === "tap" && e.type === "pointerup") tell(PRESS, e)
    rest()
    if (was === "grab" && !hand.far) {
        const twice = e.timeStamp - last.time < 350 && Math.hypot(e.clientX - last.x, e.clientY - last.y) < 24
        if (twice) city.handle(APPROACH, ...spot(e.clientX, e.clientY), 0)
        last = twice ? { time: -1e9, x: 0, y: 0 } : { time: e.timeStamp, x: e.clientX, y: e.clientY }
    }
}

function rest() {
    city.handle(HOLD, 0, 0, 0)
    if (mode === "tap") city.handle(LEAVE, 0, 0, 0)
    if (mode === "press" || mode === "tap") city.handle(LIFT, 0, 0, 0)
    if (mode === "grab" || mode === "turn" || mode === "pinch") city.handle(RELEASE, 0, 0, 0)
    mode = null
}

/// Lets go of every key and finger, for when the page may miss their end.
function forget() {
    city.handle(FORGET, 0, 0, 0)
    keys.clear()
    if (hands.size) rest()
    hands.clear()
}

function wheel(e) {
    e.preventDefault()
    const at = spot(e.clientX, e.clientY)
    const steps = e.deltaMode === 1 ? 30 : e.deltaMode === 2 ? 300 : 1
    const [dx, dy] = [e.deltaX * steps, e.deltaY * steps]
    // Trackpads report three units for each pixel, wheels a multiple of 120 for each notch.
    // A page that is zoomed in rounds the units, but still moves by whole pixels of the screen.
    const [loss, pixels] = [Math.abs(e.wheelDeltaY + 3 * e.deltaY), e.deltaY * devicePixelRatio]
    const smooth = e.wheelDeltaY ? loss === 0 || (loss < 3 && Math.abs(pixels - Math.round(pixels)) < 1e-4) : e.deltaMode === 0
    if (e.ctrlKey) city.handle(ZOOM, ...at, Math.exp(Math.max(-40, Math.min(40, dy)) * 0.01))
    else if (e.metaKey || e.altKey) city.handle(ZOOM, ...at, Math.exp(dy * 0.008))
    else if (smooth || !dy) city.handle(SCROLL, -dx, -dy, 0)
    else city.handle(ZOOM, ...at, Math.exp(Math.max(-120, Math.min(120, dy)) * 0.0018))
}

const NAMES = { ArrowLeft: "left", ArrowRight: "right", ArrowUp: "up", ArrowDown: "down", Enter: "enter", Escape: "escape" }

/// What each key that is down was called when it went down. Shift may give it another name before it goes up.
const keys = new Map()

function spell(name) {
    const at = city.scratch()
    return new TextEncoder().encodeInto(name, new Uint8Array(city.memory.buffer, at, 64)).written
}

function listen() {
    const on = (target, name, hear) => target.addEventListener(name, hear, { passive: false, signal: over.signal })
    on(root, "pointerdown", down)
    on(root, "pointermove", move)
    on(root, "pointerup", up)
    on(root, "pointercancel", up)
    on(root, "pointerleave", () => city.handle(LEAVE, 0, 0, 0))
    on(root, "contextmenu", (e) => e.preventDefault())
    on(root, "wheel", wheel)
    let scale = 1
    on(root, "gesturestart", (e) => {
        e.preventDefault()
        scale = 1
    })
    on(root, "gesturechange", (e) => {
        e.preventDefault()
        if (hands.size) return
        city.handle(ZOOM, ...spot(e.clientX, e.clientY), scale / e.scale)
        scale = e.scale
    })
    on(window, "keydown", (e) => {
        // A Mac does not tell when a key goes up while Command is down.
        if (e.key === "Meta") forget()
        if (e.metaKey || e.ctrlKey || e.altKey || e.isComposing) return
        sound.wake()
        const name = (e.repeat && keys.get(e.code)) || (NAMES[e.key] ?? e.key.toLowerCase())
        keys.set(e.code, name)
        if (city.key(spell(name), (e.shiftKey ? 1 : 0) | (e.repeat ? 4 : 0))) e.preventDefault()
    })
    on(window, "keyup", (e) => {
        city.unkey(spell(keys.get(e.code) ?? NAMES[e.key] ?? e.key.toLowerCase()))
        keys.delete(e.code)
    })
    on(window, "blur", forget)
    on(document, "visibilitychange", () => {
        forget()
        if (tape) return
        if (document.hidden) sound.context.suspend().catch(() => {})
        else if (navigator.userActivation?.hasBeenActive ?? true) sound.wake()
    })
}

// MARK: Size

/// A new size waits here for the next picture, because the canvas goes black when it changes.
let size = null

function fit() {
    if (!size) return
    const [width, height] = size
    size = null
    density = width / innerWidth
    const wide = (n) => width / n >= 250
    unit = touch ? Math.max(1, Math.round(1.5 * density)) : city.unit(width, height)
    while (touch && unit > 1 && !wide(unit)) unit--
    city.resize(width, height, innerWidth, innerHeight, unit)
    panels.forEach(place)
}

function watch() {
    const measure = (entry) => {
        const about = [innerWidth, innerHeight].map((n) => Math.round(n * devicePixelRatio))
        const box = entry?.devicePixelContentBoxSize?.[0]
        const exact = box ? [box.inlineSize, box.blockSize] : about
        // A browser that pretends to be another screen tells the size of its own here.
        size = exact.every((n, i) => Math.abs(n - about[i]) < 3) ? exact : about
    }
    measure()
    fit()
    const observer = new ResizeObserver(([entry]) => measure(entry))
    try { observer.observe(root, { box: "device-pixel-content-box" }) } catch { observer.observe(root) }
    // The window may go to a screen of another density and keep its size in points.
    const follow = () => matchMedia(`(resolution: ${devicePixelRatio}dppx)`).addEventListener("change", () => {
        measure()
        follow()
    }, { once: true })
    follow()
}

// MARK: Opening

const breath = () => new Promise((done) => requestAnimationFrame(() => setTimeout(done)))

/// Fetches the module and tells how much of it has come.
async function fetchModule(progress) {
    const response = await fetch(new URL("garoa.wasm", import.meta.url))
    if (!response.ok) throw new Error(`garoa.wasm: ${response.status}`)
    const weight = Number(root.dataset.weight) || 8e6
    let come = 0
    const counted = response.body.pipeThrough(new TransformStream({
        transform(piece, out) {
            come += piece.length
            progress(Math.min(1, come / weight))
            out.enqueue(piece)
        },
    }))
    return WebAssembly.compileStreaming(new Response(counted, { headers: { "Content-Type": "application/wasm" } }))
}

async function start() {
    const lobby = makeLobby()
    const style = chosen()
    const fail = (error, text = "A cidade não abriu. Recarregue a página para tentar de novo.") => {
        if (over.signal.aborted) return
        if (error) console.error(error)
        over.abort()
        if (tape) tape.stop()
        sound?.context.close().catch(() => {})
        root.dataset.state = "failed"
        lobby.fail(text)
    }
    try {
        const shaders = fetch(new URL("garoa.glsl", import.meta.url)).then((response) => response.text())
        gl = makeGL(canvas, await shaders, memory)
        if (!gl) return fail(null, "Este navegador não consegue desenhar a cidade. Ela precisa de WebGL 2 com cores de ponto flutuante.")
        canvas.addEventListener("webglcontextlost", (e) => {
            e.preventDefault()
            fail(new Error("context lost"), "A placa de vídeo soltou a cidade. Recarregue a página para voltar.")
        })
        lobby.say("baixando a cidade")
        const module = await fetchModule((share) => lobby.step(share * 0.45))
        sound = makeSound(module, small, (ready) => city.handle(STARTED, ready, 0, 0))
        city = await open(module, { ...gl.imports, ...pictures, ...desk, ...sound.imports(memory) })
        const town = city.find(spell(wishes.get("city") ?? ""), kept.town ?? 1)
        // The first pictures of the city come from code that runs before `open` returns.
        const steps = [
            ["traçando avenidas e rios", () => city.build(small, touch, !!stand, films.length > 0)],
            [`erguendo ${style < 0 ? "a maquete" : STYLES[style + 1]}`, () => city.raise(town, style)],
            ["soltando os carros", () => city.warm(town, wishes.has("still") ? wishes.get("clock") ?? 60 : 40)],
        ]
        for (const [i, [text, work]] of steps.entries()) {
            lobby.say(text)
            await breath()
            work()
            lobby.step(0.5 + i * 0.1)
        }
        lobby.say("acendendo os postes")
        for (let share = gl.readiness(); share < 1; share = gl.readiness()) {
            lobby.step(0.7 + share * 0.3)
            await new Promise((done) => setTimeout(done, 40))
        }
        lobby.step(1)
        city.open(town, style, kept.tube ?? 1, kept.music ?? 0.75, kept.ambience ?? 0.75, wishes.has("tour"))
        if (wishes.has("still")) return still(town, style)
        watch()
        listen()
        let latest = 0
        const loop = (now) => {
            if (over.signal.aborted) return
            requestAnimationFrame(loop)
            // Fast screens show every other picture.
            if (now - latest < 9.5) return
            latest = now
            try {
                fit()
                city.frame(now / 1000)
            } catch (error) { fail(error) }
        }
        requestAnimationFrame(loop)
        await breath()
        await breath()
        if (over.signal.aborted) return
        lobby.leave()
        root.dataset.state = "open"
        root.focus({ preventScroll: true })
    } catch (error) { fail(error) }

    /// One view and nothing else, for comparisons with the app.
    function still(town, style) {
        const number = (name, other) => Number(wishes.get(name) ?? other)
        const [width, height] = (wishes.get("size") ?? "1280x720").split("x").map(Number)
        const [x = 0, z = 0, zoom = 0, turns = 0] = (wishes.get("still") || "0").split(",").map(Number)
        canvas.style.cssText = `width:${width}px;height:${height}px`
        city.resize(width, height, width, height, 2)
        Object.assign(canvas, { width, height })
        city.still(town, number("place", -1), x, z, zoom, turns, number("hour", 16.2), number("garoa", 0), number("tilt", 0), number("clock", 60), style, number("tube", 1))
        window.shot = canvas.toDataURL("image/png")
        root.dataset.state = "still"
        lobby.leave()
    }
}

start()

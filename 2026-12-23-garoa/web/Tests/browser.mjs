import { spawn } from "node:child_process"
import { createServer } from "node:http"
import { readFile, mkdtemp, rm } from "node:fs/promises"
import { tmpdir } from "node:os"
import { extname, join } from "node:path"

const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".wasm": "application/wasm", ".jpg": "image/jpeg", ".png": "image/png", ".glsl": "text/plain" }

/// Serves a folder, and another one under `stills/`.
export async function serve(root, stills) {
    const server = createServer(async (request, response) => {
        let path = decodeURIComponent(new URL(request.url, "http://x").pathname)
        if (path.endsWith("/")) path += "index.html"
        try {
            const body = await readFile(stills && path.startsWith("/stills/") ? join(stills, path.slice(8)) : join(root, path))
            response.writeHead(200, { "Content-Type": TYPES[extname(path)] ?? "application/octet-stream" }).end(body)
        } catch { response.writeHead(404).end() }
    })
    await new Promise((done) => server.listen(0, "127.0.0.1", done))
    return { url: `http://127.0.0.1:${server.address().port}/`, close: () => server.close() }
}

/// Opens a Chrome without a window. CHROME tells where it is.
export async function browse(flags = []) {
    const binary = process.env.CHROME ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    const home = await mkdtemp(join(tmpdir(), "garoa-"))
    const chrome = spawn(binary, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${home}`, "--no-first-run", "--mute-audio", "--autoplay-policy=no-user-gesture-required", ...flags, "about:blank"], { stdio: ["ignore", "ignore", "pipe"] })
    const address = await new Promise((done, fail) => {
        let text = ""
        chrome.stderr.on("data", (piece) => {
            text += piece
            const found = text.match(/ws:\/\/\S+/)
            if (found) done(found[0])
        })
        chrome.on("exit", () => fail(new Error(text)))
    })
    const socket = new WebSocket(address)
    await new Promise((done) => socket.addEventListener("open", done))
    let last = 0
    const calls = new Map()
    const hears = new Set()
    socket.addEventListener("message", ({ data }) => {
        const message = JSON.parse(data)
        if (message.id) {
            const { done, fail } = calls.get(message.id)
            calls.delete(message.id)
            message.error ? fail(new Error(message.error.message)) : done(message.result)
        } else hears.forEach((hear) => hear(message))
    })
    const send = (method, params = {}, sessionId) => new Promise((done, fail) => {
        calls.set(++last, { done, fail })
        socket.send(JSON.stringify({ id: last, method, params, sessionId }))
    })
    return {
        async open(url, { width = 1280, height = 720, density = 1, touch = false } = {}) {
            const { targetId } = await send("Target.createTarget", { url: "about:blank" })
            const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true })
            const call = (method, params) => send(method, params, sessionId)
            const problems = []
            const log = []
            hears.add(({ method, params, sessionId: from }) => {
                if (from !== sessionId) return
                if (method === "Runtime.exceptionThrown") problems.push(params.exceptionDetails.exception?.description ?? params.exceptionDetails.text)
                if (method === "Runtime.consoleAPICalled") (params.type === "error" ? problems : log).push(params.args.map((a) => a.value ?? a.description).join(" "))
                if (method === "Log.entryAdded" && params.entry.level === "error") problems.push(`${params.entry.text} ${params.entry.url ?? ""}`)
            })
            await call("Runtime.enable")
            await call("Log.enable")
            await call("Page.enable")
            await call("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: density, mobile: touch })
            if (touch) await call("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 })
            await call("Page.navigate", { url })
            const run = async (expression) => {
                const { result, exceptionDetails } = await call("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true })
                if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text)
                return result.value
            }
            return {
                call, run, problems, log,
                async until(expression, limit = 60) {
                    const end = Date.now() + limit * 1000
                    while (Date.now() < end) {
                        if (await run(expression).catch(() => false)) return true
                        await new Promise((done) => setTimeout(done, 100))
                    }
                    return false
                },
                shot: async () => Buffer.from((await call("Page.captureScreenshot", { format: "png" })).data, "base64"),
                close: () => send("Target.closeTarget", { targetId }),
            }
        },
        async close() {
            const gone = new Promise((done) => chrome.once("exit", done))
            // It may leave before it answers.
            send("Browser.close").catch(() => {})
            await gone
            await rm(home, { recursive: true, force: true })
        },
    }
}

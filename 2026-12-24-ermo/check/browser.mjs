import { spawn } from "node:child_process"
import { mkdtemp, rm } from "node:fs/promises"
import { tmpdir } from "node:os"
import { join } from "node:path"

/// Ends a process with this one, also when this one is interrupted.
const ours = new Set()
process.once("exit", () => ours.forEach((child) => child.kill()))
for (const signal of ["SIGINT", "SIGTERM", "SIGHUP"]) process.once(signal, () => process.exit(1))
export function tied(child) { ours.add(child); child.once("exit", () => ours.delete(child)); return child }

// Opens a Chrome without a window. CHROME tells where it is.
export async function browse(flags = []) {
    const binary = process.env.CHROME ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    const home = await mkdtemp(join(tmpdir(), "ermo-chrome-"))
    const chrome = tied(spawn(binary, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${home}`, "--no-first-run", "--mute-audio", "--autoplay-policy=no-user-gesture-required", ...flags, "about:blank"], { stdio: ["ignore", "ignore", "pipe"] }))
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
    // Without this a Chrome that ran out of memory leaves everybody waiting.
    const left = new Promise((done) => chrome.once("exit", () => { calls.forEach(({ fail }) => fail(new Error("Chrome has gone"))); calls.clear(); done() }))
    const send = (method, params = {}, sessionId) => new Promise((done, fail) => {
        if (chrome.exitCode !== null || chrome.signalCode !== null) return fail(new Error("Chrome has gone"))
        calls.set(++last, { done, fail })
        socket.send(JSON.stringify({ id: last, method, params, sessionId }))
    })
    return {
        async open(url, { width = 1280, height = 720, density = 1, touch = false, before = "" } = {}) {
            const { targetId } = await send("Target.createTarget", { url: "about:blank" })
            const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true })
            const call = (method, params) => send(method, params, sessionId)
            const problems = [], log = [], loads = new Map(), kept = new Set(), sent = new Map()
            hears.add(({ method, params, sessionId: from }) => {
                if (from !== sessionId) return
                if (method === "Network.requestWillBeSent") sent.set(params.requestId, [params.request.url, Date.now()])
                if (method === "Network.dataReceived" && loads.has(params.requestId)) { const l = loads.get(params.requestId); l.came += params.dataLength; l.pieces.push(Date.now()) }
                if (method === "Network.loadingFailed") loads.set(params.requestId, { url: sent.get(params.requestId)?.[0] ?? "", status: 0, kept: false, bytes: 0, came: 0, pieces: [], from: sent.get(params.requestId)?.[1], ...loads.get(params.requestId), at: Date.now(), whole: false, why: params.errorText })
                if (method === "Network.responseReceived") loads.set(params.requestId, { from: sent.get(params.requestId)?.[1], by: params.response.protocol, came: 0, pieces: [], whole: null, url: params.response.url, status: params.response.status, kept: kept.has(params.requestId) || Boolean(params.response.fromDiskCache || params.response.fromPrefetchCache), bytes: 0, at: Date.now() })
                if (method === "Network.requestServedFromCache") kept.add(params.requestId)
                if (method === "Network.loadingFinished" && loads.has(params.requestId)) Object.assign(loads.get(params.requestId), { bytes: params.encodedDataLength, at: Date.now(), whole: true })
                if (method === "Runtime.exceptionThrown") problems.push(params.exceptionDetails.exception?.description ?? params.exceptionDetails.text)
                if (method === "Runtime.consoleAPICalled") (params.type === "error" ? problems : log).push(params.args.map((a) => a.value ?? a.description).join(" "))
                if (method === "Log.entryAdded" && params.entry.level === "error") problems.push(`${params.entry.text} ${params.entry.url ?? ""}`)
            })
            await call("Runtime.enable")
            await call("Log.enable")
            await call("Page.enable")
            await call("Network.enable")
            await call("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: density, mobile: touch })
            if (touch) await call("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 })
            if (before) await call("Page.addScriptToEvaluateOnNewDocument", { source: before })
            await call("Page.navigate", { url })
            const run = async (expression) => {
                const { result, exceptionDetails } = await call("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true })
                if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text)
                return result.value
            }
            return {
                call, run, problems, log,
                /// Every answer so far: address, status, whether the browser had it already, bytes over the line, time, and in `whole` whether all of it came: null while it still comes.
                loads: () => [...loads.values()],
                /// What was asked for and has no answer yet: address and time.
                awaited: () => [...sent].filter(([id]) => !loads.has(id)).map(([, s]) => s),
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
            // It may leave before it answers, or never leave.
            send("Browser.close").catch(() => {})
            const late = setTimeout(() => chrome.kill("SIGKILL"), 3000)
            await left
            clearTimeout(late)
            socket.close()
            await rm(home, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 })
        },
    }
}

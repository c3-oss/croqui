// Makes the loops of a style in workers and plays them.

const RATE = 48000

/// A small device makes one loop at a time and keeps only the style on the screen.
export function makeSound(module, small, start) {
    const styles = small ? 1 : 2
    const limit = small ? 1 : Math.max(1, Math.min(4, (navigator.hardwareConcurrency ?? 2) - 1))
    const Context = window.AudioContext ?? window.webkitAudioContext
    const context = new Context({ sampleRate: RATE, latencyHint: "interactive" })
    // What a recording hears. The ticks of the controls go around it.
    const bus = context.createGain()
    bus.connect(context.destination)
    const ticker = context.createGain()
    ticker.connect(context.destination)

    // Loops go by their place in the score: three for each style, then the two kinds of rain.
    const loops = new Map()
    const decks = new Map()
    const jobs = []
    const workers = []
    let recent = []
    let ticking = null

    function make(loop) {
        if (loops.has(loop)) return loops.get(loop)
        const made = new Promise((done, fail) => jobs.push({ loop, done, fail }))
        made.catch(() => loops.delete(loop))
        loops.set(loop, made)
        hire()
        return made
    }

    function hire() {
        while (jobs.length && workers.length < limit) {
            const worker = new Worker(new URL("synth.js", import.meta.url), { type: "module" })
            workers.push(worker)
            const next = () => {
                const job = jobs.shift()
                if (!job) {
                    // A worker without work gives its memory back.
                    worker.terminate()
                    workers.splice(workers.indexOf(worker), 1)
                    return
                }
                const lose = (message) => {
                    console.warn(message)
                    worker.terminate()
                    workers.splice(workers.indexOf(worker), 1)
                    job.fail(new Error(message))
                    hire()
                }
                worker.onmessage = ({ data: { sides, error } }) => {
                    if (error) return lose(error)
                    const buffer = context.createBuffer(2, sides[0].length, RATE)
                    sides.forEach((side, i) => buffer.copyToChannel(side, i))
                    job.done(buffer)
                    next()
                }
                worker.onerror = (event) => {
                    event.preventDefault()
                    lose(event.message ?? "synth.js did not load")
                }
                worker.postMessage({ module, loop: job.loop })
            }
            next()
        }
    }

    async function play(style, rain) {
        const set = [style * 3, style * 3 + 1, style * 3 + 2, rain]
        recent = [...recent.filter((other) => other.style !== style), { style, set }].slice(-styles)
        const wanted = new Set(recent.flatMap((other) => other.set))
        for (let i = jobs.length - 1; i >= 0; i--) if (!wanted.has(jobs[i].loop)) jobs.splice(i, 1)[0].fail(new Error("dropped"))
        for (const loop of loops.keys()) if (!wanted.has(loop)) loops.delete(loop)
        let ready = null
        for (let tries = 0; !ready && tries < 2; tries++) {
            ready = await Promise.all(set.map(make)).catch(() => null)
            if (recent.at(-1).style !== style || decks.has(style)) return
        }
        if (!ready) return
        const deck = ready.map((buffer) => {
            const [source, gain] = [context.createBufferSource(), context.createGain()]
            Object.assign(source, { buffer, loop: true })
            gain.gain.value = 0
            source.connect(gain).connect(bus)
            source.start()
            return { source, gain }
        })
        decks.set(style, deck)
        start(style)
    }

    function drop(style) {
        for (const { source, gain } of decks.get(style) ?? []) {
            source.stop()
            gain.disconnect()
        }
        decks.delete(style)
    }

    return {
        context,
        bus,
        /// Browsers keep quiet until the first touch or key.
        wake() { if (context.state !== "running") context.resume().catch(() => {}) },
        imports: (memory) => ({
            sound_play: (style, rain) => { play(style, rain) },
            sound_drop: drop,
            sound_levels(style, at) {
                const levels = new Float32Array(memory().buffer, at, 4)
                decks.get(style)?.forEach(({ gain }, i) => gain.gain.setTargetAtTime(levels[i], context.currentTime, 0.015))
            },
            sound_tick(at, count, level) {
                if (context.state !== "running") return
                const buffer = context.createBuffer(1, count, RATE)
                buffer.copyToChannel(new Float32Array(memory().buffer, at, count).slice(), 0)
                ticking?.stop()
                ticking = context.createBufferSource()
                ticking.buffer = buffer
                ticker.gain.value = level
                ticking.connect(ticker)
                ticking.start()
            },
        }),
    }
}

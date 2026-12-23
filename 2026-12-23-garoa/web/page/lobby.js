// What is on the screen while the city is being built: drizzle, the title and a few words.

export function makeLobby() {
    const lobby = document.getElementById("lobby")
    const sky = lobby.querySelector("canvas")
    const [log, bar] = [lobby.querySelector("ol"), lobby.querySelector("[role=progressbar]")]
    const steps = 24
    bar.replaceChildren(...Array.from({ length: steps }, () => document.createElement("i")))

    const c = sky.getContext("2d")
    const drops = Array.from({ length: 90 }, () => ({ x: Math.random(), y: Math.random(), pace: 0.5 + Math.random() * 0.6 }))
    let running = !matchMedia("(prefers-reduced-motion: reduce)").matches
    let before = performance.now()
    let failed = false
    let leaving = 0

    function rain(now) {
        const [width, height] = [Math.ceil(innerWidth / 3), Math.ceil(innerHeight / 3)]
        if (sky.width !== width || sky.height !== height) Object.assign(sky, { width, height })
        const dt = Math.min(0.1, (now - before) / 1000)
        before = now
        c.clearRect(0, 0, width, height)
        for (const drop of drops) {
            drop.y += dt * drop.pace
            drop.x -= dt * drop.pace * 0.12
            if (drop.y > 1) Object.assign(drop, { x: Math.random() * 1.1, y: -0.05 })
            c.fillStyle = drop.pace > 0.85 ? "#5c6f9b" : "#33415f"
            for (let i = 0; i < 4; i++) c.fillRect(Math.round(drop.x * width - i / 3), Math.round(drop.y * height + i * 2), 1, 2)
        }
        if (running) requestAnimationFrame(rain)
    }
    rain(before)

    return {
        say(text) {
            const line = document.createElement("li")
            line.textContent = text
            log.append(line)
            while (log.children.length > 4) log.firstChild.remove()
        },
        step(share) {
            bar.setAttribute("aria-valuenow", Math.round(share * 100))
            ;[...bar.children].forEach((mark, i) => mark.classList.toggle("on", i < Math.round(share * steps)))
        },
        leave() {
            if (failed) return
            lobby.classList.add("gone")
            leaving = setTimeout(() => {
                running = false
                lobby.hidden = true
            }, 900)
        },
        fail(text) {
            failed = true
            clearTimeout(leaving)
            lobby.hidden = false
            lobby.classList.remove("gone")
            lobby.classList.add("failed")
            lobby.querySelector("p").textContent = text
        },
    }
}

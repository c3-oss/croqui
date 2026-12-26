// Runs inside the page: from the first page to the world, in the engine of Safari.
const said = []
const check = (what, fine, more = "") => { said.push(`${fine ? "ok  " : "FAIL"} webkit ${innerWidth}: ${what}${more ? ` (${more})` : ""}`); return Boolean(fine) }
const nap = (t) => new Promise((done) => setTimeout(done, t))
while (!document.getElementById("ermo")) await nap(50)
const canvas = document.getElementById("ermo"), field = document.getElementById("field")
const problems = []
addEventListener("error", (e) => problems.push(e.message))
const until = async (what, limit = 12000) => { for (const end = performance.now() + limit; performance.now() < end; await nap(60)) { if (what()) return true } return false }
const on = (name, limit) => until(() => canvas.dataset.page === name, limit)
const fits = (name, want) => want instanceof RegExp ? want.test(name) : name === want
const hot = (want) => JSON.parse(canvas.dataset.hot || "[]").find(([name]) => fits(name, want))
const mouse = (kind, x, y, more) => new PointerEvent(kind, { clientX: x, clientY: y, screenX: x, screenY: y, bubbles: true, cancelable: true, pointerId: 1, pointerType: "mouse", isPrimary: true, view: window, ...more })
const move = (x, y) => canvas.dispatchEvent(mouse("pointermove", x, y, { button: -1, coalescedEvents: [mouse("pointermove", x, y, { button: -1 })] }))
const click = async (x, y) => {
    move(x, y)
    await nap(70)
    canvas.dispatchEvent(mouse("pointerdown", x, y, { button: 0, buttons: 1 }))
    await nap(60)
    canvas.dispatchEvent(mouse("pointerup", x, y, { button: 0, buttons: 0 }))
    await nap(110)
}
const press = async (want, limit = 6000) => {
    if (!await until(() => hot(want), limit)) return false
    const [, x, y, w, h] = hot(want)
    await click(x + w / 2, y + h / 2)
    return true
}
const key = async (key, code = key, hold = 40) => {
    const at = document.activeElement
    at.dispatchEvent(new KeyboardEvent("keydown", { key, code, bubbles: true, cancelable: true }))
    await nap(hold)
    at.dispatchEvent(new KeyboardEvent("keyup", { key, code, bubbles: true, cancelable: true }))
    await nap(80)
}
const write = async (text) => { field.value = text; field.dispatchEvent(new InputEvent("input", { bubbles: true, data: text, inputType: "insertText" })); await nap(120) }
const still = () => { const r = canvas.getBoundingClientRect(); return [r.x, r.y, r.width, r.height, scrollX, scrollY].join(" ") }

// The plain files of `make site` begin with the people of this browser.
const here = document.querySelector("meta[name=ermo-home]").content === "here"
const name = `Sable ${innerWidth}`, places = new Set()
if (!check(here ? "the first page appears" : "the title appears", await on(here ? "people" : "title", 60000), canvas.dataset.page)) return said.join("\n")
if (here) await press("people/new", 3000)
else {
    await press("title/tabs/1", 15000)
    check("the account is a field", await press("title/account"))
    await write(name)
    places.add(still())
    for (const field of ["pass", "again"]) { check(`the field "${field}" takes words`, await press(`title/${field}`)); await write("a long night"); places.add(still()) }
    await press("title/go")
    check("the account opens", await on("people", 20000))
}
check("somebody can be made", await press("make/class/outrider", 10000))
await press("make/name")
await write(name)
places.add(still())
check("the page is full and still while one types", places.size === 1 && places.has(`0 0 ${innerWidth} ${innerHeight} 0 0`), [...places].join(", "))
await press("make/go")
check("who was made is on the list", await press("people/enter", 10000))
check("the world opens", await on("play", 90000), canvas.dataset.page)
await nap(2500)
const at = () => canvas.dataset.at.split(" ").map(Number)
const from = at()
await key("d", "KeyD", 700)
const to = at()
check("the character walks", (to[0] - from[0]) - (to[1] - from[1]) > 1.2, `${from} to ${to}`)
const pace = await new Promise((done) => { let n = 0; const start = performance.now(); const next = () => { n++; performance.now() - start < 2000 ? requestAnimationFrame(next) : done(n / 2) }; next() })
said.push(`     ${pace.toFixed(0)} pictures each second in ${canvas.width} by ${canvas.height}, ${canvas.dataset.gpu}`)
check("nothing went wrong on the page", problems.length === 0, problems.slice(0, 5).join(", "))
return said.join("\n")

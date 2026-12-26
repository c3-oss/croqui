const canvas = document.getElementById("ermo"), veil = document.getElementById("veil")
const line = document.getElementById("line"), words = veil.querySelector("p")
// Share of the wait that is the program itself. The rest is pictures.
const PROGRAM = 0.4
let shown = 0

function show(share, text) {
    shown = Math.max(shown, share)
    line.firstElementChild.style.transform = `scaleX(${shown})`
    line.setAttribute("aria-valuenow", Math.round(shown * 100))
    if (text) words.textContent = text
}
function lift() {
    if (veil.classList.contains("lifted") || veil.classList.contains("stopped")) return
    show(1)
    veil.classList.add("lifted")
    setTimeout(() => veil.remove(), 900)
    canvas.focus({ preventScroll: true })
}
function stop(why) {
    veil.classList.remove("lifted")
    veil.classList.add("stopped")
    words.textContent = why || veil.dataset.gone
    if (!veil.isConnected) document.body.append(veil)
}

// For the game: veil(0.5, "words") while it loads, veil(1) when it draws, veil(null, "why") when it cannot, veil(null) when the page is too old.
window.veil = (share, text) => {
    if (share === null || share === undefined) stop(text)
    else if (share >= 1) lift()
    else if (!veil.classList.contains("stopped")) show(PROGRAM + share * (1 - PROGRAM), text)
}
new MutationObserver((_, eye) => { if (canvas.dataset.page) { eye.disconnect(); lift() } }).observe(canvas, { attributeFilter: ["data-page"] })

for (const kind of ["contextmenu", "gesturestart", "gesturechange", "dragstart", "selectstart"]) addEventListener(kind, (e) => { if (e.target.id !== "field" && !veil.contains(e.target)) e.preventDefault() }, { passive: false })
addEventListener("touchmove", (e) => e.preventDefault(), { passive: false })
addEventListener("wheel", (e) => { if (e.ctrlKey || e.target === canvas) e.preventDefault() }, { passive: false })
// Phones scroll a fixed page to show the field above the keyboard.
addEventListener("scroll", () => scrollTo(0, 0))

// The program and its list lie beside this script. What they list may lie elsewhere, with its mark in the name.
const beside = (name) => new URL(name, import.meta.url)
const place = document.querySelector("meta[name=ermo-assets]").content
// Among plain files the folder of the program is named after its content, so what the browser has of it is right.
const cache = place ? "force-cache" : "default"
const address = (path, mark) => place ? `${place}/${path.replace(/\.(\w+)$/, `.${mark}.$1`)}` : `${path}?v=${mark}`

// What the title shows comes ahead, at the addresses where the program will ask for it.
const marks = fetch(beside("files.json"), { cache }).then((said) => said.json()).catch(() => ({}))
async function ahead(...names) {
    const all = await marks
    for (const path of names.map((name) => `art/ui/${name}`)) if (all[path]) fetch(address(path, all[path]), { cache: "force-cache" }).then((said) => said.arrayBuffer()).catch(() => {})
}
ahead("skin.json", "skin.webp", "logo.json", "logo.webp")

async function program() {
    const said = await fetch(beside("ermo_bg.wasm"), { cache })
    if (!said.ok) throw new Error(`the server answered ${said.status}`)
    const size = Number(said.headers.get("x-size") ?? document.querySelector("script[data-size]")?.dataset.size)
    let come = 0
    const count = new TransformStream({
        transform(piece, out) { come += piece.length; if (size) show(come / size * PROGRAM); out.enqueue(piece) },
        // Large, so not before the program is through.
        flush() { ahead("title.webp") },
    })
    return new Response(said.body.pipeThrough(count), { headers: { "content-type": "application/wasm" } })
}

// Imported here, so that the page can say when it does not come.
Promise.all([import("./ermo.js"), program()]).then(([{ default: start }, wasm]) => start({ module_or_path: wasm })).catch(async (why) => {
    // The event loop of the game leaves through an exception that is not a fault.
    if (String(why).includes("Using exceptions for control flow")) return
    console.error(why)
    // The page came out of the browser, and its folder is no longer online.
    if (place && await fetch(import.meta.url, { method: "HEAD", cache: "reload" }).then((said) => said.status === 404, () => false)) stop()
    else stop(`The game could not start: ${why.message ?? why}`)
})

// One of each class, through the interface: buys, makes, sells, walks out and fights. Keeps pictures.
// `node check/look.mjs [folder for pictures] [--webgl] [class ...]`

import { browse } from "./browser.mjs"
import { Hand, ledger, nap, serve } from "./game.mjs"

const args = process.argv.slice(2), webgl = args.includes("--webgl")
const [pictures, ...only] = args.filter((a) => a !== "--webgl")
const classes = ["warden", "breaker", "outrider", "operator", "burner", "medic"].filter((c) => !only.length || only.includes(c))
const server = await serve()
const chrome = await browse(["--enable-unsafe-webgpu"])
const maps = Object.fromEntries(await Promise.all(["halfway", "verge"].map(async (id) => [id, await (await fetch(`${server.url}/maps/${id}.json`)).json()])))
const { halfway, verge } = maps
const failed = []

/// Clicks on somebody or something in view until a control appears.
async function use(hand, kind, name, then) {
    for (let n = 0; n < 3; n++) {
        await hand.stands()
        const [one] = await hand.seen(kind, name)
        if (!one) { await nap(500); continue }
        // Something small may lie on it, such as a note to read, so each try aims elsewhere.
        if (await hand.press("Note/close", 0.3)) await nap(300)
        await hand.click(one[3] + [0, -24, 24][n], one[4] + [0, 10, -10][n])
        const there = await hand.find(then, 12)
        if (there) return there
    }
    console.log(`     ${name} did not answer: ${JSON.stringify({ at: await hand.place(), near: (await hand.seen()).slice(0, 6), hot: (await hand.hot(/^[A-Z]/)).slice(0, 6) })}`)
    await hand.shot(`stuck-${kind}`)
    return null
}

/// Talks to the clerk until the prices are open.
async function exchange(hand) {
    const [, x, y] = halfway.npcs.find(([id]) => id === "odile")
    await hand.walk(x, y + 2, halfway, undefined, 3)
    if (!await use(hand, "npc", /odile/, /^(Talk\/answer\/0|Exchange\/buy)$/)) return false
    for (let n = 0; n < 4 && !(await hand.panels()).includes("Exchange"); n++) { await hand.press("Talk/answer/0", 3); await nap(700) }
    return Boolean(await hand.find("Exchange/buy", 3))
}

async function trade(hand, item, count, way) {
    await hand.fill("Exchange/search", item.name)
    await nap(400)
    const there = await hand.press(`Exchange/row/${item.id}`, 4)
    for (let n = 0; n < count; n++) {
        const { cells } = await hand.json("me")
        for (let tries = 0, dealt = false; tries < 3 && !dealt; tries++) {
            await hand.press(`Exchange/${way}`, 2)
            for (const end = Date.now() + 5000; !dealt && Date.now() < end; await nap(100)) dealt = (await hand.json("me")).cells !== cells
        }
    }
    await hand.press("Exchange/search", 1)
    for (let n = 0; n < item.name.length; n++) await hand.key("Backspace", undefined, 10)
    return there
}

try {
    for (const look of classes) {
        const book = ledger(look), { check } = book
        const page = await chrome.open(`${server.url}/?${look}`, { width: 1600, height: 900, before: "try { localStorage.clear() } catch {}" + (webgl ? `; Object.defineProperty(Navigator.prototype, "gpu", { get: () => undefined })` : "") })
        const hand = new Hand(page, book, pictures)
        const shot = (what) => hand.shot(`${look}-${what}`)
        try {
            if (!await hand.join(`Wren ${look}`.slice(0, 14), look)) continue
            await nap(2500)
            await shot("hold")

            const had = await hand.holds("bandage")
            if (check("the exchange opens", await exchange(hand))) {
                check("rags are on the shelf", await trade(hand, { id: "rag", name: "Rags" }, 2, "buy"))
                check("so is bittergrass", await trade(hand, { id: "bittergrass", name: "Bittergrass" }, 1, "buy"))
                await shot("exchange")
                check("both are in the bag", await hand.holds("rag") >= 2 && await hand.holds("bittergrass") >= 1, await hand.at("me"))
            }
            await hand.close()

            const [, bx, by] = halfway.stations.find(([id]) => id === "workbench")
            check("the workbench is a walk away", await hand.walk(bx, by + 1.5, halfway, undefined, 4))
            if (check("the workbench opens", await use(hand, "station", /workbench/, /^Trades\/(make|recipe)/))) {
                await hand.press("Trades/recipe/bandage", 4)
                await shot("bench")
                await hand.press("Trades/make", 3)
                for (let n = 0; n < 40 && await hand.holds("bandage") <= had; n++) await nap(250)
                check("a bandage is made", await hand.holds("bandage") > had, `${had} before, ${await hand.holds("bandage")} after`)
            }
            await hand.close()

            const cells = (await hand.json("me"))?.cells ?? 0
            if (check("the exchange opens again", await exchange(hand))) {
                await trade(hand, { id: "bandage", name: "Bandage" }, 1, "sell")
                check("the bandage is sold", (await hand.json("me")).cells > cells, `${cells} to ${(await hand.json("me")).cells} cells`)
            }
            await hand.close()

            const gate = halfway.portals.find((p) => p.to === "verge").area
            await hand.walk(gate[0] + gate[2] / 2, gate[1] + gate[3] / 2, halfway, undefined, 1)
            const out = await page.until(`document.getElementById("ermo").dataset.map === "verge" && document.getElementById("ermo").dataset.page === "play"`, 60)
            if (!check("the gate leads to the Verge", out, await hand.at("map"))) continue
            await nap(2000)
            await shot("verge")

            const xp = (await hand.json("me")).xp
            const [x, y, w, h] = verge.spawns[0].area
            const walked = hand.walk(x + w / 2, y + h / 2, verge, undefined, 6)
            check("strays are where the map says", await walked || (await hand.seen("monster")).length > 0)
            let struck = 0
            for (const end = Date.now() + 60000; Date.now() < end;) {
                const [foe] = await hand.seen("monster")
                if (!foe) { await nap(400); continue }
                await hand.point(foe[3], foe[4])
                await hand.click(foe[3], foe[4], struck % 4 === 3 ? { button: "right", hold: 90 } : { hold: 700 })
                if (++struck === 6) await shot("fight")
                const me = await hand.json("me")
                if (struck > 8 && (me.xp > xp || me.level > 1)) break
            }
            const me = await hand.json("me")
            check("something was learned out there", me.xp > xp || me.level > 1, `${struck} blows, ${xp} to ${me.xp} experience, life ${await hand.at("life")}`)
            await hand.rest()
            await shot("after")
            check("nothing went wrong on the page", page.problems.length === 0, page.problems.slice(0, 3).join(" | "))
        } finally { failed.push(...book.failed.map((f) => `${look}: ${f}`)); await page.close() }
    }
    if ((await server.status()).faults) failed.push("the world had faults")
} finally {
    await chrome.close()
    await server.close()
}
console.log(failed.length ? failed.map((f) => `FAIL ${f}`).join("\n") : "ok   everybody bought, made, sold and fought")
process.exit(failed.length ? 1 : 0)

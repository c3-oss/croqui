// Runs pace.rs as wasm in Node: node solo/examples/pace.mjs [program.wasm] [seconds from each place]
import { readFile, readdir } from "node:fs/promises"
const root = new URL("../../", import.meta.url)
const [program = new URL("target/wasm32-unknown-unknown/web/examples/pace.wasm", root), seconds = "30"] = process.argv.slice(2)
let inside
const text = (at, len) => new TextDecoder().decode(new Uint8Array(inside.memory.buffer, at, len))
const { instance } = await WebAssembly.instantiate(await readFile(program), { host: { clock: () => performance.now(), say: (at, len) => console.log(text(at, len)) } })
inside = instance.exports
const folder = process.env.MAPS ? new URL(`file://${process.env.MAPS}/`) : new URL("maps/out/", root)
for (const name of (await readdir(folder)).filter((n) => n.endsWith(".json"))) {
  const bytes = await readFile(new URL(name, folder))
  const at = inside.room(bytes.length)
  new Uint8Array(inside.memory.buffer, at, bytes.length).set(bytes)
  inside.map(at, bytes.length)
}
inside.pace(Number(seconds))
console.log(`${Math.round(inside.memory.buffer.byteLength / 1048576)} MB of memory`)

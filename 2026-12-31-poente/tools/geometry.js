import { readFile, writeFile, mkdir } from 'node:fs/promises'
import { Texture } from 'three/webgpu'
import {
  buildRoom,
  windowBounds,
  lampPosition,
  sunPosition,
} from '../src/room.js'
globalThis.self = globalThis
globalThis.createImageBitmap = async () => ({})
const room = await buildRoom(
  async (path) => new Uint8Array(await readFile('public/' + path)).buffer,
  () => new Texture(),
)
const contents = []
for (const { geometry: g, material: m } of room.children) {
  const attrs = g.attributes
  const index = new Uint32Array(g.index.array)
  const data = [
    new Uint32Array([
      attrs.position.count,
      index.length,
      Number(m.name === 'lamp'),
      Number(m.name === 'linen'),
    ]),
    attrs.position.array,
    attrs.normal.array,
    index,
  ]
  contents.push(...data.map((v) => Buffer.from(v.buffer)))
}
await mkdir('.bake', { recursive: true })
await writeFile('.bake/scene', Buffer.concat(contents))
await writeFile(
  '.bake/lights.json',
  JSON.stringify({ windowBounds, lampPosition, sunPosition }),
)
console.log(
  room.children.length,
  'batches',
  contents.reduce((s, v) => s + v.length, 0),
  'bytes',
)

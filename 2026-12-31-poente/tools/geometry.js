import { readFile, writeFile, mkdir } from 'node:fs/promises'
import { Texture } from 'three/webgpu'
import { buildRoom, loadModels } from '../src/room.js'
import {
  homes,
  gardenWindow,
  streetWindow,
  lampPosition,
  sunPosition,
} from '../src/block.js'
globalThis.self = globalThis
globalThis.createImageBitmap = async () => ({})
const read = async (path) =>
  new Uint8Array(await readFile('public/' + path)).buffer
const pieces = await loadModels(read)
for (const [id, home] of homes.entries()) {
  const room = await buildRoom(read, () => new Texture(), id, pieces)
  const contents = []
  for (const { geometry: g, material: m } of room.children) {
    const attrs = g.attributes
    const index = new Uint32Array(g.index.array)
    const albedo = m.color
      .clone()
      .multiplyScalar(m.map ? 0.43 : 0.63)
      .toArray()
    const data = [
      new Uint32Array([
        attrs.position.count,
        index.length,
        Number(m.name === 'lamp'),
        Number(m.name === 'linen'),
      ]),
      new Float32Array(albedo),
      attrs.position.array,
      attrs.normal.array,
      index,
    ]
    contents.push(...data.map((v) => Buffer.from(v.buffer)))
  }
  const dir = '.bake/' + id
  await mkdir(dir, { recursive: true })
  await writeFile(dir + '/scene', Buffer.concat(contents))
  await writeFile(
    dir + '/lights.json',
    JSON.stringify({
      gardenWindow,
      streetWindow,
      lampPosition,
      sunPosition: sunPosition.map((v, i) => (i === 1 ? v : v * home.side)),
    }),
  )
  console.log(
    home.name,
    room.children.length,
    'batches',
    contents.reduce((s, v) => s + v.length, 0),
    'bytes',
  )
}

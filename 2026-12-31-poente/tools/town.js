// Write the town as plain triangles for tools/ambient.py.
import { readFile, writeFile, mkdir } from 'node:fs/promises'
import * as T from 'three/webgpu'
import {
  globeHeight,
  homes,
  lampposts,
  porchLight,
  sunPosition,
  world,
} from '../src/block.js'
import { grid } from '../src/ambient.js'
import { buildings } from '../src/ground.js'
import { street } from '../src/street.js'

globalThis.self = globalThis
globalThis.createImageBitmap = async () => ({})
// The signs and flowers are drawn on a canvas. Their shape is enough here.
const pen = new Proxy(function () {}, {
  get: (_, key) => (key === Symbol.toPrimitive ? () => 0 : pen),
  set: () => true,
  apply: () => pen,
})
globalThis.document = {
  createElement: () => ({ getContext: () => pen, style: {} }),
}
const read = async (path) =>
  new Uint8Array(await readFile('public/' + path)).buffer
const load = (path) => Object.assign(new T.Texture(), { name: path })
const town = await street(read, load, new T.Texture())
// From far away every tree uses its light crown.
town.follow(1e4, 1e4)
town.group.updateMatrixWorld(true)

const triangles = [],
  kinds = [],
  materials = []
const a = new T.Vector3(),
  matrix = new T.Matrix4(),
  centre = new T.Vector3()
town.group.traverseVisible((mesh) => {
  const m = mesh.material
  if (!mesh.isMesh || m.transparent || mesh.userData.skip) return
  const { index, attributes } = mesh.geometry
  const leafy = Boolean(m.thicknessColorNode)
  const kind = materials.length
  materials.push({
    color: m.color.toArray(),
    map: m.map?.name.startsWith('surfaces') ? m.map.name : null,
    scan: Boolean(m.map) && !m.map.name.startsWith('surfaces'),
    coat: m.userData.coat ?? 0,
    leafy,
    bloom: m.userData.bloom ?? false,
  })
  const count = mesh.isInstancedMesh ? mesh.count : 1
  for (let n = 0; n < count; n++) {
    matrix.copy(mesh.matrixWorld)
    if (mesh.isInstancedMesh) {
      const local = new T.Matrix4()
      mesh.getMatrixAt(n, local)
      matrix.multiply(local)
    }
    const step = leafy ? 6 : 3
    for (let i = 0; i < index.count; i += step) {
      centre.set(0, 0, 0)
      const corners = []
      for (let k = 0; k < step; k++) {
        a.fromBufferAttribute(attributes.position, index.getX(i + k))
        a.applyMatrix4(matrix)
        corners.push(a.clone())
        centre.addScaledVector(a, 1 / step)
      }
      for (const p of corners) {
        // Shrink each card of leaves to the area that its leaves cover.
        if (leafy) p.lerp(centre, 0.34)
        triangles.push(p.x, p.y, p.z)
      }
      kinds.push(...Array(step / 3).fill(kind))
    }
  }
})
await mkdir('.bake/town', { recursive: true })
await writeFile('.bake/town/triangles', new Float32Array(triangles))
await writeFile('.bake/town/kinds', new Uint16Array(kinds))
await writeFile(
  '.bake/town/town.json',
  JSON.stringify({
    grid,
    sun: sunPosition,
    lights: [
      ...homes.map((h) => {
        const { x, z } = world(porchLight[0], porchLight[2], h)
        return [x, porchLight[1], z, 1.85]
      }),
      ...lampposts.map(([x, z]) => [x, globeHeight, z, 3.8]),
    ],
    materials,
    solids: [
      ...homes.map(({ x, z }) => [x - 3.46, z - 3.36, x + 3.46, z + 3.36, 3.3]),
      ...buildings,
    ],
  }),
)
const sizes = new Map()
for (const k of kinds) sizes.set(k, (sizes.get(k) ?? 0) + 1)
console.log(kinds.length, 'triangles', materials.length, 'materials')
if (process.argv.includes('-v'))
  for (const [k, n] of [...sizes].sort((p, q) => q[1] - p[1]).slice(0, 16))
    console.log(n, JSON.stringify(materials[k]))

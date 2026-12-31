import { test } from 'node:test'
import assert from 'node:assert/strict'
import { statSync } from 'node:fs'
import { models } from './src/room.js'
import { walk, start } from './src/walk.js'

test('walking speed is independent of heading and frame rate', () => {
  for (const fps of [20, 60, 120]) {
    const p = { ...start }
    for (let i = 0; i < fps / 2; i++) walk(p, 1, 1, 1 / fps)
    assert.ok(Math.abs(Math.hypot(p.x - start.x, p.z - start.z) - 0.86) < 1e-6)
  }
})
test('furniture blocks movement and the wall lets the player slide', () => {
  for (const [x, z, limit] of [
    [-0.37, 1, 0.14],
    [2, 1, 0.12],
    [0.27, -1.4, -1.75],
    [2.1, -1.8, -2.48],
  ]) {
    const p = { x, z, yaw: 0 }
    for (let i = 0; i < 90; i++) walk(p, 0, 1, 1 / 30)
    assert.ok(Math.abs(p.z - limit) < 0.01, JSON.stringify(p))
  }
  const p = { x: 3, z: 1, yaw: 0 }
  for (let i = 0; i < 30; i++) walk(p, 1, 1, 1 / 30)
  assert.ok(p.x < 3.1 && p.z < 0)
})
test('all models and lighting data are local', () => {
  for (const name of [...models.map((m) => m + '.glb'), 'light.bin']) {
    assert.ok(statSync('./public/' + name).size > 1024)
  }
})

test('the complete room matches the baked vertex data', async () => {
  const { readFile } = await import('node:fs/promises')
  const { Texture } = await import('three/webgpu')
  const { buildRoom } = await import('./src/room.js')
  // GLTFLoader only needs image handles for this geometry check.
  globalThis.self = globalThis
  globalThis.createImageBitmap = async () => ({})
  const room = await buildRoom(
    async (path) => new Uint8Array(await readFile('public/' + path)).buffer,
    (path) => {
      assert.ok(statSync('public/' + path).size)
      return new Texture()
    },
  )
  let count = 0
  for (const mesh of room.children) {
    mesh.geometry.computeBoundingSphere()
    assert.ok(mesh.geometry.boundingSphere.radius < 6)
    count += mesh.geometry.attributes.position.count
  }
  assert.equal(statSync('public/light.bin').size, 4 * count)
})

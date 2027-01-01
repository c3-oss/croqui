import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, statSync } from 'node:fs'
import { grid } from './src/ambient.js'
import { models } from './src/room.js'
import { walk, start } from './src/walk.js'

import {
  areas,
  bandstand,
  benches,
  heightAt,
  homes,
  makeState,
  houseAt,
  world,
  interact,
  animateDoors,
  nearestAction,
  doorsOpen,
} from './src/block.js'
import { plants } from './src/street.js'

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
  for (const name of [
    ...[...models, ...plants].map((m) => m + '.glb'),
    ...homes.map((h, i) => 'light' + (i || '') + '.bin'),
  ]) {
    assert.ok(statSync('./public/' + name).size > 1024)
  }
})

test('the light grid covers every place outdoors that a visitor can reach', () => {
  const light = readFileSync('public/ambient.bin')
  const [nx, nz, ny] = grid.size
  assert.equal(light.length, nx * nz * ny * 16)
  for (const [x0, z0, x1, z1] of areas) {
    assert.ok(x0 > grid.x && x1 < grid.x + nx * grid.step)
    assert.ok(z0 > grid.z && z1 < grid.z + nz * grid.step)
  }
  // At eye height, the sky reaches the street, the lookout and the square.
  for (const [x, z] of [
    [0, 10.5],
    [-28, 10.5],
    [44, 10.5],
    [35.5, 30],
  ]) {
    const column = Math.round((x - grid.x) / grid.step),
      row = Math.round((z - grid.z) / grid.step)
    const at = ((2 * nz + row) * nx + column) * 4
    assert.ok(light[at + 1] > 40 && light[at + 3] > 20, `${x}, ${z}`)
  }
})

test('the complete room matches the baked vertex data', async () => {
  const { readFile } = await import('node:fs/promises')
  const { Texture } = await import('three/webgpu')
  const { buildRoom, loadModels } = await import('./src/room.js')
  // GLTFLoader only needs image handles for this geometry check.
  globalThis.self = globalThis
  globalThis.createImageBitmap = async () => ({})
  const pieces = await loadModels(
    async (path) => new Uint8Array(await readFile('public/' + path)).buffer,
  )
  for (const id of homes.keys()) {
    const room = await buildRoom(
      async (path) => new Uint8Array(await readFile('public/' + path)).buffer,
      (path) => {
        assert.ok(statSync('public/' + path).size)
        return new Texture()
      },
      id,
      pieces,
    )
    let count = 0
    for (const mesh of room.children) {
      mesh.geometry.computeBoundingSphere()
      assert.ok(mesh.geometry.boundingSphere.radius < 6)
      count += mesh.geometry.attributes.position.count
    }
    assert.equal(statSync('public/light' + (id || '') + '.bin').size, 4 * count)
  }
})

test('walk from each room to the street and back through its hinged door', () => {
  for (const [i, h] of homes.entries()) {
    const states = makeState()
    const p = { ...world(1.97, 1.97, h), yaw: h.side === 1 ? Math.PI : 0 }
    const go = (n) => {
      for (let tick = 0; tick < n; tick++) walk(p, 0, 1, 1 / 60, states)
    }
    const use = () => {
      const target = nearestAction(p, states)
      assert.equal(target?.kind, 'door')
      assert.equal(target.i, i)
      interact(p, states, target)
      for (let k = 0; k < 45; k++) animateDoors(states, p, 1 / 60)
    }
    go(100)
    assert.equal(houseAt(p), i, 'closed door blocks passage')
    use()
    assert.equal(states[i].angle, doorsOpen)
    go(85)
    assert.equal(houseAt(p), -1)
    p.yaw += Math.PI
    use()
    assert.equal(states[i].angle, 0)
    p.yaw -= Math.PI
    go(175)
    assert.ok(Math.abs(p.z - 10.5) < 1)
    p.yaw += Math.PI
    go(250)
    assert.equal(houseAt(p), -1)
    use()
    assert.equal(states[i].angle, -doorsOpen)
    go(57)
    assert.equal(houseAt(p), i)
  }
})

test('the street joins the lookout, the square, the bandstand and the lane', () => {
  const p = { x: 0, z: 10.5, yaw: -Math.PI / 2 }
  const reach = (arrived) => {
    for (let i = 0; i < 2400 && !arrived(); i++) walk(p, 0, 1, 1 / 60, [], true)
    assert.ok(arrived(), JSON.stringify(p))
  }
  reach(() => p.x > 45)
  reach(() => heightAt(p.x, p.z) === bandstand.floor)
  for (let i = 0; i < 300; i++) walk(p, 0, 1, 1 / 60)
  assert.equal(heightAt(p.x, p.z), bandstand.floor, 'the railing holds')
  p.yaw = Math.PI / 2
  reach(() => p.x < 35.5)
  p.yaw = 0
  reach(() => p.z < -14)
  p.yaw = Math.PI
  reach(() => p.z > 35)
  p.yaw = 0
  reach(() => p.z < 10.5)
  p.yaw = Math.PI / 2
  reach(() => p.x < -33)
})

test('no walk leaves the town', () => {
  let seed = 86
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  for (const [x, z] of [
    [0, 10.5],
    [-30, 10.5],
    [35.5, 30],
    [45, 10.5],
  ]) {
    const p = { x, z, yaw: 0 }
    for (let i = 0; i < 9000; i++) {
      if (i % 40 === 0) p.yaw = random() * 2 * Math.PI
      walk(p, 0, 1, 1 / 30, [], true)
      assert.ok(
        areas.some(([a, b, c, d]) => p.x > a && p.x < c && p.z > b && p.z < d),
        JSON.stringify(p),
      )
      assert.equal(houseAt(p), -1, 'closed doors keep the visitor outside')
    }
  }
})

test('sit on each bench and stand up with room to walk', () => {
  const states = makeState()
  for (const [x, z, yaw] of benches) {
    const p = { x: x - Math.sin(yaw) * 1.2, z: z - Math.cos(yaw) * 1.2 }
    p.yaw = yaw + Math.PI
    const sit = nearestAction(p, states)
    assert.equal(sit?.kind, 'sit')
    interact(p, states, sit)
    assert.deepEqual([p.x, p.z, p.yaw], [x, z, yaw])
    const up = nearestAction(p, states)
    assert.equal(up.kind, 'stand')
    interact(p, states, up)
    assert.equal(p.seat, null)
    const from = { ...p }
    for (let i = 0; i < 30; i++) walk(p, 0, 1, 1 / 60)
    assert.ok(Math.hypot(p.x - from.x, p.z - from.z) > 0.8, JSON.stringify(p))
  }
})

test('a door stops before closing through the player', () => {
  const states = makeState()
  states[0].angle = doorsOpen
  const p = { x: 1.8, z: 3.22 }
  for (let i = 0; i < 100; i++) animateDoors(states, p, 1 / 60)
  assert.ok(states[0].angle > 0)
  p.z = 1.8
  for (let i = 0; i < 100; i++) animateDoors(states, p, 1 / 60)
  assert.equal(states[0].angle, 0)
})

test('the television and lamps are independent, with actions limited by range', () => {
  const states = makeState()
  const p = { x: -0.78, z: 1.37, yaw: Math.PI }
  interact(p, states, nearestAction(p, states))
  assert.equal(states[0].tv, true)
  const a = { x: 1.2, z: -1.62, yaw: 0 }
  interact(a, states, nearestAction(a, states))
  assert.equal(states[0].lamp, false)
  assert.equal(states[1].lamp, true)
  assert.equal(nearestAction({ x: 5, z: 10, yaw: 0 }, states), null)
})

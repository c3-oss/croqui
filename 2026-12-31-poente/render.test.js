import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  DirectionalLight,
  PerspectiveCamera,
  Scene,
  Vector3,
} from 'three/webgpu'
import { roomVisibility } from './src/windows.js'
import { resolution } from './src/resolution.js'
import { meadow } from './src/plants.js'
import { SunShadow } from './src/sun.js'
import { exposureMeter, grid } from './src/ambient.js'
import { homes, porchLight, world } from './src/block.js'
import { lawnMap, region } from './src/ground.js'

test('turning toward the jacarandas or the sun keeps the same exposure', () => {
  const meter = exposureMeter(readFileSync('public/ambient.bin').buffer)
  const street = { x: -3, z: 9.1 }
  const exposure = meter(street)
  for (const yaw of [-2.32, 1.23, 2.19])
    for (const pitch of [-0.6, 0, 0.65])
      assert.equal(meter({ ...street, yaw, pitch }), exposure)
  assert.ok(meter({ x: -31, z: 10.5 }) < exposure)
})

test('walking across probe boundaries changes exposure continuously', () => {
  const [nx, nz] = grid.size
  const data = new Uint8Array(nx * nz * 4 * grid.size[2])
  for (let i = 0; i < data.length / 4; i++) {
    const x = i % nx,
      z = Math.floor(i / nx) % nz
    data.fill(x < 40 && z < 40 ? 90 : 150, 4 * i, 4 * i + 3)
  }
  const meter = exposureMeter(data.buffer)
  for (const axis of ['x', 'z']) {
    const at = (position) =>
      meter({
        x: grid.x + 36 * grid.step,
        z: grid.z + 36 * grid.step,
        [axis]: grid[axis] + position * grid.step,
      })
    assert.ok(at(37) > at(42))
    for (let i = 37; i <= 42; i += 0.5)
      assert.ok(Math.abs(at(i + 1e-5) - at(i - 1e-5)) < 1e-4)
  }
})

test('each porch casts warmer light by the door than on the garden path', () => {
  const light = readFileSync('public/ambient.bin')
  const [nx, nz] = grid.size
  const layer = Math.round(
    2 * Math.log2(1 + (porchLight[1] - grid.low) / grid.rise),
  )
  function warmth(x, z) {
    const i = Math.round((x - grid.x) / grid.step)
    const j = Math.round((z - grid.z) / grid.step)
    const start = 4 * (i + nx * (j + nz * layer))
    return light[start] - light[start + 2]
  }
  for (const home of homes) {
    const { x, z } = world(porchLight[0], porchLight[2], home)
    const atDoor = warmth(x, z)
    assert.ok(atDoor > 0 && atDoor > warmth(x, z + home.side * 1.7), home.name)
  }
})

test('grass roots stay on level ground at the lookout', () => {
  const { data, width, height } = lawnMap().image
  const cover = (x, z) =>
    data[
      Math.floor(((z - region.z) * height) / region.d) * width +
        Math.floor(((x - region.x) * width) / region.w)
    ]
  assert.equal(cover(-37, 10.5), 0)
  assert.equal(cover(44, 8.64), 255)
})

test('a room stays visible across its threshold and through either window', () => {
  const camera = new PerspectiveCamera(20, 1, 0.04, 620)
  const rooms = roomVisibility()
  for (const [id, home] of homes.entries()) {
    function sees(x, z, towardX, towardZ, open = false) {
      const player = world(x, z, home)
      const aim = world(towardX, towardZ, home)
      camera.position.set(player.x, 1.48, player.z)
      camera.lookAt(aim.x, 1.48, aim.z)
      camera.updateMatrixWorld()
      rooms.update(camera)
      return rooms.visible(id, player, open)
    }
    assert.ok(sees(1.97, 3.25, 1.97, 8, true))
    assert.ok(sees(1.97, 3.27, 1.97, 8, true))
    assert.ok(sees(-1, 6, -1, 0))
    assert.ok(sees(-5, -0.8, 0, -0.8))
    assert.ok(sees(1.97, 6, 1.97, 0, true))
    assert.ok(!sees(1.97, 6, 1.97, 0))
    assert.ok(!sees(1.97, 6, 1.97, 8, true))
  }
})

test('grass patches use fixed roots on the lawn and drop out of range', () => {
  const map = lawnMap()
  const { data, width, height } = map.image
  const { group, update } = meadow(map, region, false)
  update(44, 8.64)
  const nearby = group.children.filter((mesh) => mesh.visible)
  assert.ok(nearby.length > 0 && nearby.length < group.children.length)
  for (const { geometry } of group.children) {
    const roots = geometry.attributes.root
    assert.equal(geometry.instanceCount, roots.count)
    for (let i = 0; i < roots.count; i++) {
      const x = roots.getX(i),
        z = roots.getY(i)
      const col = Math.floor(((x - region.x) * width) / region.w)
      const row = Math.floor(((z - region.z) * height) / region.d)
      assert.ok(data[row * width + col], 'root on paving at ' + x + ', ' + z)
    }
  }
  update(-31, 10.5)
  assert.ok(group.children.every((mesh) => !mesh.visible))
  update(44, 8.64)
  assert.ok(nearby.every((mesh) => mesh.visible))
})

test('a swinging door updates the nearest shadow until it comes to rest', () => {
  const sun = new DirectionalLight()
  const scene = new Scene()
  scene.add(sun)
  const shadows = new SunShadow(sun, new Vector3(22, 0, 10.5))
  const eye = new Vector3(1.97, 1.48, 2)
  shadows.follow(eye, false, false)
  function redraw(settled, moving) {
    for (const { lamp } of shadows.parts) lamp.shadow.needsUpdate = false
    shadows.follow(eye, settled, moving)
    return shadows.parts.map(({ lamp }) => lamp.shadow.needsUpdate)
  }
  assert.deepEqual(redraw(false, true), [true, false, false])
  assert.deepEqual(redraw(true, true), [true, true, false])
  assert.deepEqual(redraw(false, false), [false, false, false])
})

test('steady 30 fps keeps its resolution and short stalls do not lower it', () => {
  const adjust = resolution()
  for (let i = 0; i < 128; i++)
    assert.equal(adjust(i === 8 ? 260 : 1000 / 30), undefined)
  for (let i = 0; i < 31; i++) assert.equal(adjust(50), undefined)
  assert.equal(adjust(50), 0.85)
  for (let i = 0; i < 128; i++) assert.equal(adjust(1000 / 30), undefined)
  for (let i = 0; i < 127; i++) assert.equal(adjust(1000 / 60), undefined)
  assert.equal(adjust(1000 / 60), 1)
})

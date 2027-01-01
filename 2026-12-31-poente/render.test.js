import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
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

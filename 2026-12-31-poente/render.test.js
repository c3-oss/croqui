import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { exposureMeter, grid } from './src/ambient.js'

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

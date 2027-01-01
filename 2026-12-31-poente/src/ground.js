import * as T from 'three/webgpu'
import {
  benches,
  homes,
  lane,
  lawnAt,
  square,
  street,
  terrainAt,
  trees,
} from './block.js'
import { litter } from './plants.js'

const pi = Math.PI
export const region = { x: -60, z: -22, w: 134, d: 72 }

// A map of the lawns, at eight texels per metre, for the blades of grass.
export function lawnMap() {
  const scale = 8,
    w = region.w * scale,
    h = region.d * scale
  const data = new Uint8Array(w * h)
  for (let j = 0; j < h; j++)
    for (let i = 0; i < w; i++) {
      const x = region.x + (i + 0.5) / scale,
        z = region.z + (j + 0.5) / scale
      data[j * w + i] = 255 * lawnAt(x, z)
    }
  for (const [x, z, s] of trees) {
    const r = 1.5 * s * scale
    for (let j = -r; j <= r; j++)
      for (let i = -r; i <= r; i++) {
        const u = Math.round((x - region.x) * scale + i),
          v = Math.round((z - region.z) * scale + j)
        if (i * i + j * j < r * r && u >= 0 && v >= 0 && u < w && v < h)
          data[v * w + u] = 0
      }
  }
  const t = new T.DataTexture(data, w, h, T.RedFormat)
  t.minFilter = t.magFilter = T.LinearFilter
  t.needsUpdate = true
  return t
}

// How much of the sky each place on the ground sees, two texels per metre.
// Crowns, walls and eaves close part of it. The ambient light reads this map.
export function skyMap() {
  const scale = 2,
    w = region.w * scale,
    h = region.d * scale
  const open = new Float32Array(w * h).fill(1)
  const shade = (x, z, reach, amount, shape = (t) => (1 - t * t) ** 2) => {
    const r = reach * scale,
      cx = (x - region.x) * scale,
      cz = (z - region.z) * scale
    for (let j = Math.max(0, Math.floor(cz - r)); j < Math.min(h, cz + r); j++)
      for (
        let i = Math.max(0, Math.floor(cx - r));
        i < Math.min(w, cx + r);
        i++
      ) {
        const t = Math.hypot(i + 0.5 - cx, j + 0.5 - cz) / r
        if (t < 1) open[j * w + i] *= 1 - amount * shape(t)
      }
  }
  for (const [x, z, s] of trees) shade(x, z, 17 * s, 0.72)
  const wall = (x0, z0, x1, z1, reach, amount) => {
    for (let j = 0; j < h; j++)
      for (let i = 0; i < w; i++) {
        const x = region.x + (i + 0.5) / scale,
          z = region.z + (j + 0.5) / scale
        const d = Math.hypot(
          Math.max(x0 - x, 0, x - x1),
          Math.max(z0 - z, 0, z - z1),
        )
        if (d < reach) open[j * w + i] *= 1 - amount * (1 - d / reach) ** 1.6
      }
  }
  for (const { x, z } of homes)
    wall(x - 3.4, z - 3.3, x + 3.4, z + 3.3, 3.4, 0.5)
  wall(41, -13, 72, -6.5, 5, 0.5)
  wall(41, 27.5, 72, 34, 5, 0.5)
  for (const [x0, x1] of [
    [25, 31.7],
    [39.3, 46],
  ]) {
    wall(x0, -17, x1, -6.4, 4.4, 0.5)
    wall(x0, 27.4, x1, 38, 4.4, 0.5)
  }
  wall(73, 5, 80, 16, 4.5, 0.5)
  wall(51.4, 7.4, 57.6, 13.6, 1.6, 0.35)
  const t = new T.DataTexture(
    Uint8Array.from(open, (v) => 255 * v),
    w,
    h,
    T.RedFormat,
  )
  t.minFilter = t.magFilter = T.LinearFilter
  t.needsUpdate = true
  return t
}

function terrain(material) {
  const axis = (from, to, step, a, b) => {
    const v = []
    for (let x = from; x < to; x += x >= a && x < b ? step : step * 3) v.push(x)
    return [...v, to]
  }
  const xs = axis(-330, 260, 2.4, -72, 96),
    zs = axis(-250, 270, 2.4, -36, 60)
  const position = [],
    uv = [],
    index = []
  for (const z of zs)
    for (const x of xs) {
      position.push(x, terrainAt(x, z), z)
      uv.push(x / material.userData.span, z / material.userData.span)
    }
  const n = xs.length
  for (let j = 0; j + 1 < zs.length; j++)
    for (let i = 0; i + 1 < n; i++) {
      const a = j * n + i
      index.push(a, a + n, a + 1, a + 1, a + n, a + n + 1)
    }
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.Float32BufferAttribute(position, 3))
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2))
  g.setAttribute(
    'color',
    new T.BufferAttribute(new Float32Array(position.length).fill(1), 3),
  )
  g.setIndex(index)
  g.computeVertexNormals()
  const mesh = new T.Mesh(g, material)
  mesh.receiveShadow = true
  return mesh
}

// A flat sheet with the texture laid out in world coordinates.
export function sheet(b, m, x0, z0, x1, z1, y, turn = false) {
  const g = new T.PlaneGeometry(x1 - x0, z1 - z0).rotateX(-pi / 2)
  const { position, uv } = g.attributes
  const x = (x0 + x1) / 2,
    z = (z0 + z1) / 2,
    size = m.userData.span
  for (let i = 0; i < uv.count; i++) {
    const u = (position.getX(i) + x) / size,
      v = (position.getZ(i) + z) / size
    turn ? uv.setXY(i, v, -u) : uv.setXY(i, u, -v)
  }
  b.add(m, g, x, y, z)
}

export function ground(group, b, mat, random) {
  const { from, to } = street
  group.add(terrain(mat.lawn))
  // The street, its pavements and the kerb of separate granite blocks.
  sheet(b, mat.asphalt, from, 8.33, to, 12.67, -0.058)
  const kerb = (x, z, along, tone) =>
    b.box(
      mat.stone,
      x,
      -0.045,
      z,
      along ? 0.97 : 0.145,
      0.115,
      along ? 0.145 : 0.97,
      0,
      0,
      tone,
    )
  const tone = () => 0.62 + random() * 0.45
  for (const z of [8.35, 12.65])
    for (let x = from + 0.5; x < 32.6; x++) kerb(x, z, true, tone())
  for (const z of [7.65, 13.35])
    b.box(mat.pavement, 6.3, -0.068, z, 52.2, 0.101, 1.33)
  for (const z of [6.9, 14.1]) b.box(mat.stone, 6.3, -0.07, z, 52.2, 0.11, 0.1)
  // The lane to the chapel is paved with granite setts.
  const left = lane.x - 2.15,
    right = lane.x + 2.15
  sheet(b, mat.setts, left, lane.from - 1, right, lane.to + 1, -0.054)
  for (let z = lane.from - 0.5; z < lane.to + 1; z++) {
    if (z < 8.2 || z > 12.8) kerb(left - 0.05, z, false, tone())
    kerb(right + 0.05, z, false, tone())
  }
  for (const [a, c] of [
    [lane.from - 1, 8.28],
    [12.72, lane.to + 1],
  ])
    b.box(mat.pavement, 32.5, -0.066, (a + c) / 2, 1.5, 0.101, c - a)
  // Portuguese mosaic covers the square and the lookout.
  sheet(b, mat.mosaic, right + 0.1, -6.4, 71.6, 27.4, -0.018)
  sheet(b, mat.mosaic, -34.5, 1.2, from, 19.8, -0.024, true)
  b.box(mat.stone, from - 0.03, -0.05, 10.5, 0.15, 0.09, 4.4)

  // Beds with a stone edge around every lawn of the square.
  const beds = []
  for (const sx of [-1, 1])
    for (const sz of [-1, 1]) {
      const shape = new T.Shape()
      const outerX = sx < 0 ? square.x - 40.9 : 68.1 - square.x
      const r = 6.6,
        a0 = Math.asin(1.7 / r),
        a1 = Math.acos(1.7 / r)
      const at = (a) => [Math.cos(a) * r, Math.sin(a) * r]
      shape.moveTo(outerX, 1.7)
      shape.lineTo(...at(a0))
      for (let i = 1; i <= 16; i++)
        shape.lineTo(...at(a0 + ((a1 - a0) * i) / 16))
      shape.lineTo(1.7, 14.6)
      shape.lineTo(outerX, 14.6)
      shape.closePath()
      beds.push({ shape, sx, sz })
    }
  for (const { shape, sx, sz } of beds) {
    const points = shape.getPoints()
    const place = (p) => [square.x + sx * p.x, square.z + sz * p.y]
    const earth = new T.ShapeGeometry(shape)
    const p = earth.attributes.position
    for (let i = 0; i < p.count; i++) {
      const [x, z] = place({ x: p.getX(i), y: p.getY(i) })
      p.setXYZ(i, x, 0.012, z)
      earth.attributes.normal.setXYZ(i, 0, 1, 0)
      earth.attributes.uv.setXY(
        i,
        x / mat.lawn.userData.span,
        z / mat.lawn.userData.span,
      )
    }
    if (sx * sz > 0) {
      const ix = earth.index.array
      for (let i = 0; i < ix.length; i += 3)
        [ix[i], ix[i + 1]] = [ix[i + 1], ix[i]]
    }
    b.add(mat.lawn, earth)
    points.forEach((point, i) => {
      const [x0, z0] = place(point),
        [x1, z1] = place(points[(i + 1) % points.length])
      const length = Math.hypot(x1 - x0, z1 - z0)
      if (length < 0.01) return
      b.box(
        mat.stone,
        (x0 + x1) / 2,
        0.03,
        (z0 + z1) / 2,
        length + 0.1,
        0.15,
        0.13,
        -Math.atan2(z1 - z0, x1 - x0),
        0,
        0.92,
      )
    })
  }
  // Benches stand on paving inside the beds.
  for (const [x, z] of benches)
    if (x > 40) b.cylinder(mat.stone, x, 0.008, z, 1.72, 1.74, 0.05, 40, 1.05)

  // A stone ring holds the earth around each tree on the pavement.
  for (const [x, z] of trees) {
    if (lawnAt(x, z) || x < -24 || z < -12) continue
    const soil = new T.CircleGeometry(0.4, 24).rotateX(-pi / 2)
    b.add(mat.lawn, soil, x, 0.006, z, 0, 0.4)
    const ring = [
      [0.37, -0.02],
      [0.37, 0.026],
      [0.45, 0.026],
      [0.465, 0.014],
      [0.465, -0.02],
    ]
    b.lathe(mat.stone, x, 0, z, ring, 28, 0.95)
  }

  // Storm drains.
  for (const side of [-1, 1])
    for (const x of [-15, -5, 4, 14, 26]) {
      const z = 10.5 + side * 1.93
      b.box(mat.dark, x, -0.053, z, 0.64, 0.011, 0.338)
      for (let i = 0; i < 14; i++)
        b.box(mat.iron, x - 0.291 + i * 0.045, -0.046, z, 0.026, 0.016, 0.306)
      for (const sign of [-1, 1])
        b.box(mat.iron, x, -0.044, z + sign * 0.144, 0.642, 0.016, 0.029)
    }
  group.add(litter(petals(random)))
}

function surfaceAt(x, z) {
  if (x < -34.4 || z < -6 || z > 27) return null
  if (homes.some((h) => Math.abs(x - h.x) < 3.5 && Math.abs(z - h.z) < 3.8))
    return null
  if (Math.hypot(x - square.x, z - square.z) < 4.4) return null
  if (lawnAt(x, z)) return -0.055
  if (x > 37.7) return -0.012
  if (x > 33.35) return -0.045
  if (x < street.from) return -0.018
  if (z > 8.42 && z < 12.58) return -0.052
  return -0.01
}

function petals(random) {
  const spots = []
  const violet = [0xa98fd0, 0x957abf, 0xbda6dc, 0x84699f, 0xc6b2de]
  const dry = [0xa8742c, 0x846323, 0x6e4626, 0xc99a48, 0x8d7a3a]
  const pick = (list) => list[Math.floor(random() * list.length)]
  const drop = (x, z, size, color) => {
    const y = surfaceAt(x, z)
    if (y !== null) spots.push([x, y, z, size, random() * 2 * pi, color])
  }
  for (const [x, z, s, bloom] of trees) {
    const reach = 13 * s
    for (let i = 0; i < 2100 * bloom; i++) {
      const a = random() * 2 * pi,
        r = reach * random() ** 0.72 * (random() < 0.12 ? 1.6 : 1)
      drop(
        x + Math.cos(a) * r,
        z + Math.sin(a) * r,
        0.017 + random() * 0.019,
        pick(violet),
      )
    }
    for (let i = 0; i < 90; i++) {
      const a = random() * 2 * pi,
        r = reach * Math.sqrt(random()) * 1.2
      drop(
        x + Math.cos(a) * r,
        z + Math.sin(a) * r,
        0.016 + random() * 0.03,
        pick(dry),
      )
    }
  }
  // The wind sweeps them against the kerbs.
  for (let i = 0; i < 4200; i++) {
    const side = random() < 0.5 ? -1 : 1
    const x = street.from + random() * 53
    const thick = Math.sin(x * 0.9) * Math.sin(x * 0.37 + side) + 0.5
    if (random() > thick) continue
    const z = 10.5 + side * (2.06 - random() ** 3 * 0.75)
    drop(x, z, 0.016 + random() * 0.018, pick(random() < 0.72 ? violet : dry))
  }
  return spots
}

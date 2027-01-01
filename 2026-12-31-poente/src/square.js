import * as T from 'three/webgpu'
import { batch, tileSlope } from './batch.js'
import {
  bandstand,
  benches,
  chapel,
  globeHeight,
  lampposts,
  lane,
} from './block.js'
import { sheet } from './ground.js'
import { curtain } from './materials.js'

const pi = Math.PI
const globe = new T.MeshBasicMaterial({ color: new T.Color(3.1, 2.1, 1.15) })

export function square(group, b, mat, glass, random) {
  for (const spot of benches) bench(b, mat, ...spot)
  for (const [x, z] of lampposts) lamppost(b, mat, x, z)
  coreto(b, mat)
  lookout(b, mat, random)
  church(group, mat, glass, random)
  townhouses(group, mat, glass, random)
}

// Wooden slats on cast iron.
function bench(b, mat, x, z, yaw) {
  const sin = Math.sin(yaw),
    cos = Math.cos(yaw)
  // Local X runs along the seat and local Z points forwards.
  const at = (u, y, v) => [x + cos * u - sin * v, y, z - sin * u - cos * v]
  const green = 0.42
  for (let i = 0; i < 5; i++)
    b.box(
      mat.oak,
      ...at(0, 0.43 + (i === 0 ? -0.008 : 0), 0.19 - i * 0.096),
      1.62,
      0.028,
      0.082,
      yaw,
      0,
      green + i * 0.02,
    )
  for (let i = 0; i < 4; i++)
    b.box(
      mat.oak,
      ...at(0, 0.56 + i * 0.1, -0.235 - i * 0.03),
      1.62,
      0.078,
      0.026,
      yaw,
      0,
      green + i * 0.03,
    )
  for (const u of [-0.68, 0.68]) {
    b.box(mat.iron, ...at(u, 0.21, 0.17), 0.045, 0.42, 0.05, yaw)
    b.box(mat.iron, ...at(u, 0.45, -0.27), 0.045, 0.9, 0.05, yaw)
    b.box(mat.iron, ...at(u, 0.4, -0.04), 0.045, 0.045, 0.5, yaw)
    b.box(mat.iron, ...at(u, 0.64, -0.03), 0.05, 0.035, 0.46, yaw)
    b.box(mat.iron, ...at(u, 0.53, 0.18), 0.04, 0.22, 0.04, yaw)
  }
}

function lamppost(b, mat, x, z) {
  b.lathe(
    mat.iron,
    x,
    0,
    z,
    [
      [0.2, 0],
      [0.2, 0.12],
      [0.15, 0.17],
      [0.13, 0.5],
      [0.165, 0.55],
      [0.09, 0.66],
      [0.062, 0.9],
      [0.052, 2.5],
      [0.075, 2.55],
      [0.05, 2.62],
      [0.042, 3.02],
      [0.12, 3.1],
      [0.13, 3.14],
      [0.001, 3.15],
    ],
    18,
  )
  b.add(globe, new T.SphereGeometry(0.19, 24, 16), x, globeHeight, z)
  b.lathe(
    mat.iron,
    x,
    0,
    z,
    [
      [0.14, 3.45],
      [0.1, 3.52],
      [0.03, 3.56],
      [0.02, 3.66],
      [0.001, 3.68],
    ],
    14,
  )
}

// The bandstand in the middle of the square.
function coreto(b, mat) {
  const { x, z, radius, floor } = bandstand
  const sides = 8
  const corner = (i, r) => {
    const a = ((i + 0.5) / sides) * 2 * pi
    return [x + Math.cos(a) * r, z + Math.sin(a) * r]
  }
  const prism = (m, r0, r1, y0, y1, tone = 1) => {
    const g = new T.CylinderGeometry(r1, r0, y1 - y0, sides, 1, false, pi / 8)
    const { position, normal, uv } = g.attributes
    for (let i = 0; i < uv.count; i++)
      normal.getY(i) > 0.9
        ? uv.setXY(
            i,
            position.getX(i) / (m.userData.span || 1),
            position.getZ(i) / (m.userData.span || 1),
          )
        : uv.setXY(
            i,
            (uv.getX(i) * 2 * pi * r0) / (m.userData.span || 1),
            position.getY(i) / (m.userData.span || 1),
          )
    b.add(m, g, x, (y0 + y1) / 2, z, 0, tone)
  }
  const edge = radius / Math.cos(pi / 8)
  prism(mat.stone, edge + 0.06, edge + 0.06, -0.05, 0.1, 0.8)
  prism(mat.white, edge - 0.08, edge - 0.08, 0.1, floor - 0.1)
  prism(mat.stone, edge, edge, floor - 0.1, floor - 0.004, 1.05)
  prism(mat.checker, edge - 0.12, edge - 0.12, floor - 0.01, floor)
  // Steps towards the street.
  for (let i = 0; i < 3; i++) {
    const h = (floor / 4) * (3 - i)
    b.box(
      mat.stone,
      x - radius - 0.15 - i * 0.3,
      h / 2,
      z,
      0.34,
      h,
      1.76,
      0,
      0,
      1 - i * 0.06,
    )
  }
  for (const s of [-1, 1])
    b.box(mat.white, x - radius - 0.42, 0.24, z + s * 0.97, 0.94, 0.52, 0.19)
  const post = radius * 0.985
  for (let i = 0; i < sides; i++) {
    const [px, pz] = corner(i, post)
    b.lathe(
      mat.iron,
      px,
      floor,
      pz,
      [
        [0.085, 0],
        [0.085, 0.16],
        [0.055, 0.2],
        [0.043, 0.85],
        [0.062, 0.9],
        [0.04, 0.95],
        [0.034, 2.3],
        [0.07, 2.36],
        [0.05, 2.42],
        [0.1, 2.55],
        [0.1, 2.6],
      ],
      12,
    )
    const [qx, qz] = corner(i + 1, post)
    const length = Math.hypot(qx - px, qz - pz),
      turn = -Math.atan2(qz - pz, qx - px)
    const mx = (px + qx) / 2,
      mz = (pz + qz) / 2
    b.box(mat.iron, mx, floor + 2.63, mz, length, 0.09, 0.07, turn)
    // Cast-iron brackets and a scalloped fringe under the roof.
    for (let k = 1; k < 12; k++) {
      const t = k / 12,
        drop = 0.1 + 0.14 * Math.abs(t - 0.5) * 2
      b.box(
        mat.iron,
        px + (qx - px) * t,
        floor + 2.59 - drop / 2,
        pz + (qz - pz) * t,
        0.018,
        drop,
        0.014,
        turn,
      )
      b.add(
        mat.iron,
        new T.TorusGeometry(0.042, 0.008, 5, 10),
        px + (qx - px) * t,
        floor + 2.55 - drop,
        pz + (qz - pz) * t,
        turn,
      )
    }
    if (i === 3) continue
    for (const y of [0.12, 0.88])
      b.box(mat.iron, mx, floor + y, mz, length, 0.035, 0.04, turn)
    for (let k = 1; k < 17; k++) {
      const t = k / 17
      const bx = px + (qx - px) * t,
        bz = pz + (qz - pz) * t
      b.box(mat.iron, bx, floor + 0.5, bz, 0.014, 0.76, 0.014, turn)
      if (k % 2)
        b.add(
          mat.iron,
          new T.TorusGeometry(0.058, 0.007, 5, 12),
          bx,
          floor + 0.7,
          bz,
          turn,
        )
    }
  }
  // The roof rises in two curves, like a bell, and carries a lantern.
  const profile = [
    [3.95, 0],
    [3.55, 0.22],
    [2.85, 0.5],
    [2.1, 0.82],
    [1.35, 1.24],
    [0.82, 1.66],
    [0.66, 1.84],
  ]
  const roof = []
  for (let i = 0; i < sides; i++)
    for (let k = 0; k + 1 < profile.length; k++) {
      const quad = [
        [i, k],
        [i + 1, k],
        [i, k + 1],
        [i, k + 1],
        [i + 1, k],
        [i + 1, k + 1],
      ].map(([side, level]) => {
        const a = ((side + 0.5) / sides) * 2 * pi
        const [r, y] = profile[level]
        return [Math.cos(a) * r, y, Math.sin(a) * r]
      })
      for (const t of [0, 3])
        roof.push(...quad[t], ...quad[t + 2], ...quad[t + 1])
    }
  const shell = new T.BufferGeometry()
  shell.setAttribute('position', new T.Float32BufferAttribute(roof, 3))
  shell.computeVertexNormals()
  shell.setAttribute(
    'uv',
    new T.BufferAttribute(new Float32Array((roof.length / 3) * 2), 2),
  )
  const copper = mat.plain(0x587869, {
    roughness: 0.55,
    metalness: 0.25,
    side: T.DoubleSide,
  })
  b.add(copper, shell, x, floor + 2.68, z)
  for (let i = 0; i < sides; i++)
    for (let k = 0; k + 1 < profile.length; k++) {
      const a = ((i + 0.5) / sides) * 2 * pi
      const [r0, y0] = profile[k],
        [r1, y1] = profile[k + 1]
      const rib = new T.CylinderGeometry(
        0.026,
        0.026,
        Math.hypot(r1 - r0, y1 - y0) + 0.03,
        6,
      )
      rib.rotateZ(Math.atan2(r0 - r1, y1 - y0))
      b.add(
        copper,
        rib.translate((r0 + r1) / 2, (y0 + y1) / 2 + 0.01, 0),
        x,
        floor + 2.68,
        z,
        -a,
        0.85,
      )
    }
  prism(mat.white, 0.6, 0.6, floor + 4.46, floor + 4.9)
  b.add(
    copper,
    new T.ConeGeometry(0.86, 0.62, sides, 1, false, pi / 8),
    x,
    floor + 5.18,
    z,
  )
  b.lathe(
    mat.brass,
    x,
    floor + 5.4,
    z,
    [
      [0.05, 0],
      [0.03, 0.15],
      [0.1, 0.25],
      [0.1, 0.31],
      [0.02, 0.4],
      [0.012, 0.8],
      [0.001, 0.82],
    ],
    12,
  )
  // A boarded ceiling.
  for (let i = 0; i < 26; i++) {
    const v = -3.5 + i * 0.28
    const half = Math.min(3.5, 3.5 * 1.41 - Math.abs(v))
    b.box(
      mat.oak,
      x,
      floor + 2.7,
      z + v,
      half * 2,
      0.02,
      0.272,
      0,
      0,
      0.9 + (i % 3) * 0.08,
    )
  }
}

// A balustrade at the end of the street, above the valley.
function lookout(b, mat, random) {
  const west = -34.1
  const run = (x0, z0, x1, z1) => {
    const length = Math.hypot(x1 - x0, z1 - z0)
    const turn = -Math.atan2(z1 - z0, x1 - x0)
    const x = (x0 + x1) / 2,
      z = (z0 + z1) / 2
    b.box(mat.white, x, 0.1, z, length, 0.3, 0.3, turn)
    b.box(mat.white, x, 0.93, z, length + 0.06, 0.11, 0.33, turn)
    b.box(mat.white, x, 0.85, z, length, 0.06, 0.24, turn)
    const count = Math.round(length / 0.235)
    for (let i = 0; i < count; i++) {
      const t = (i + 0.5) / count
      b.lathe(
        mat.white,
        x0 + (x1 - x0) * t,
        0.25,
        z0 + (z1 - z0) * t,
        [
          [0.065, 0],
          [0.065, 0.05],
          [0.035, 0.08],
          [0.078, 0.22],
          [0.066, 0.31],
          [0.03, 0.45],
          [0.032, 0.5],
          [0.06, 0.54],
          [0.06, 0.58],
        ],
        10,
        0.88 + random() * 0.2,
      )
    }
  }
  const pier = (x, z) => {
    b.box(mat.white, x, 0.45, z, 0.46, 1.1, 0.46)
    b.box(mat.white, x, 1.03, z, 0.56, 0.09, 0.56)
  }
  const stops = [1.3, 4.9, 8.6, 12.4, 16.1, 19.7]
  for (let i = 0; i + 1 < stops.length; i++)
    run(west, stops[i] + 0.2, west, stops[i + 1] - 0.2)
  for (const z of stops) pier(west, z)
  for (const z of [1.3, 19.7]) {
    for (const [p, q] of [
      [west, -29.4],
      [-29.4, -24.7],
      [-24.7, -20.1],
    ])
      run(p + 0.2, z, q - 0.2, z)
    for (const x of [-29.4, -24.7]) pier(x, z)
  }
  // Retaining wall below the terrace.
  b.box(mat.brick, west - 0.02, -1.55, 10.5, 0.5, 3, 18.9)
  for (const z of [1.3, 19.7]) b.box(mat.brick, -27, -0.55, z, 14.4, 1, 0.4)
}

const arch = (w, h, x = 0, y = 0) => {
  const p = new T.Path()
  p.moveTo(x - w / 2, y)
  p.lineTo(x + w / 2, y)
  p.lineTo(x + w / 2, y + h - w / 2)
  p.absarc(x, y + h - w / 2, w / 2, 0, pi, false)
  p.lineTo(x - w / 2, y)
  return p
}
function extrude(b, m, shape, depth, x, y, z, tone = 1) {
  const g = new T.ExtrudeGeometry(shape, {
    depth,
    bevelEnabled: false,
    curveSegments: 20,
  })
  const uv = g.attributes.uv,
    size = m.userData.span || 1
  for (let i = 0; i < uv.count; i++)
    uv.setXY(i, uv.getX(i) / size, uv.getY(i) / size)
  b.add(m, g, x, y, z, 0, tone)
}

// The chapel looks down the street into the setting sun.
function church(group, mat, glass, random) {
  const house = new T.Group()
  house.position.set(chapel.x - 3, 0, chapel.z)
  house.rotation.y = -pi / 2
  group.add(house)
  const b = batch(house)
  const wall = mat.wall(0xf7efe0, { height: 7 }),
    trim = mat.wall(0xd9a441, { height: 99 }),
    door = mat.wood(0x35617a)
  const body = new T.Shape()
  body.moveTo(-3.6, 0)
  body.lineTo(3.6, 0)
  body.lineTo(3.6, 6.6)
  // Volutes of the gable.
  body.bezierCurveTo(3.5, 7.5, 2.5, 7.1, 2.2, 7.9)
  body.bezierCurveTo(1.9, 8.7, 1.2, 8.3, 0.75, 9.1)
  body.lineTo(-0.75, 9.1)
  body.bezierCurveTo(-1.2, 8.3, -1.9, 8.7, -2.2, 7.9)
  body.bezierCurveTo(-2.5, 7.1, -3.5, 7.5, -3.6, 6.6)
  body.closePath()
  body.holes.push(
    arch(1.9, 3.3, 0, 0.45),
    arch(1, 2, -1.75, 4.25),
    arch(1, 2, 1.75, 4.25),
  )
  const round = new T.Path()
  round.absarc(0, 7.35, 0.52, 0, 2 * pi, false)
  body.holes.push(round)
  extrude(b, wall, body, 0.5, 0, 0, -0.5)
  const moulding = (w, h, x, y, t) => {
    const ring = new T.Shape(arch(w + t * 2, h + t, x, y).getPoints(20))
    ring.holes.push(arch(w, h, x, y))
    extrude(b, trim, ring, 0.1, 0, 0, -0.02)
  }
  moulding(1.9, 3.3, 0, 0.45, 0.2)
  for (const x of [-1.75, 1.75]) {
    moulding(1, 2, x, 4.25, 0.13)
    b.box(trim, x, 4.19, 0.04, 1.36, 0.12, 0.22)
    b.add(glass, new T.PlaneGeometry(1, 2), x, 5.25, -0.24)
    b.add(mat.dark, new T.PlaneGeometry(1.3, 2.4), x, 5.2, -0.46)
    for (const u of [-0.17, 0.17])
      b.box(door, x + u, 5.2, -0.2, 0.045, 1.95, 0.05)
    for (let k = 0; k < 4; k++)
      b.box(door, x, 4.55 + k * 0.42, -0.2, 1, 0.045, 0.05)
  }
  const eye = new T.Shape()
  eye.absarc(0, 7.35, 0.66, 0, 2 * pi, false)
  eye.holes.push(round)
  extrude(b, trim, eye, 0.1, 0, 0, -0.02)
  b.add(glass, new T.CircleGeometry(0.52, 28), 0, 7.35, -0.2)
  b.add(mat.dark, new T.CircleGeometry(0.6, 28), 0, 7.35, -0.4)
  // One leaf of the door stands open. Candles burn at the end of the nave.
  const leaf = new T.Shape(arch(1.9, 3.3).getPoints(20))
  const half = (s) => {
    const points = leaf.getPoints().filter((p) => p.x * s >= -0.001)
    points.push(new T.Vector2(0, 3.3), new T.Vector2(0, 0))
    const c = points
      .reduce((a, p) => a.add(p), new T.Vector2())
      .divideScalar(points.length)
    points.sort(
      (p, q) =>
        Math.atan2(p.y - c.y, p.x - c.x) - Math.atan2(q.y - c.y, q.x - c.x),
    )
    return new T.Shape(points)
  }
  extrude(b, door, half(-1), 0.07, 0, 0.45, -0.3)
  for (let i = 0; i < 4; i++)
    b.box(door, -0.48, 0.95 + i * 0.64, -0.215, 0.62, 0.5, 0.03, 0, 0, 0.82)
  const open = new T.ExtrudeGeometry(half(1), {
    depth: 0.07,
    bevelEnabled: false,
  })
  open.translate(-0.95, 0, 0).rotateY(1.9)
  b.add(door, open, 0.95, 0.45, -0.3)
  const nave = new T.MeshBasicNodeMaterial({ color: 0x120a05 })
  const gold = new T.MeshBasicNodeMaterial({
    color: new T.Color(1.5, 0.72, 0.22),
  })
  const flame = new T.MeshBasicNodeMaterial({ color: new T.Color(16, 8, 2.4) })
  b.box(nave, 0, 2.2, -9.2, 7, 4.6, 0.1)
  for (const x of [-3.5, 3.5]) b.box(nave, x, 2.2, -4.8, 0.1, 4.6, 8.7)
  b.box(nave, 0, 4.5, -4.8, 7, 0.1, 8.7)
  sheet(b, mat.checker, -3.5, -9, 3.5, 0, 0.45)
  extrude(
    b,
    gold,
    new T.Shape(arch(1.7, 2.7).getPoints(20)),
    0.05,
    0,
    1.25,
    -9.1,
  )
  b.box(mat.white, 0, 0.95, -8.6, 2.6, 1, 0.7)
  for (let i = 0; i < 9; i++) {
    const x = -1.2 + i * 0.3
    b.cylinder(mat.white, x, 1.6, -8.5, 0.025, 0.025, 0.3, 8)
    b.add(
      flame,
      new T.SphereGeometry(0.035, 8, 8).scale(0.7, 1.7, 0.7),
      x,
      1.81,
      -8.5,
    )
  }
  for (let r = 0; r < 6; r++)
    for (const s of [-1, 1]) {
      b.box(
        mat.oak,
        s * 1.75,
        0.88,
        -1.9 - r * 0.95,
        2.2,
        0.05,
        0.36,
        0,
        0,
        0.55,
      )
      b.box(mat.oak, s * 1.75, 1.08, -2.1 - r * 0.95, 2.2, 0.5, 0.04, 0, 0, 0.5)
    }
  // Cornices, pilasters, the nave behind and its roof.
  for (const [y, h, d] of [
    [6.55, 0.16, 0.24],
    [6.72, 0.1, 0.34],
    [0.22, 0.44, 0.14],
  ])
    b.box(y < 1 ? mat.stone : trim, 0, y, 0.03, 7.3, h, d)
  for (const x of [-3.42, 3.42]) {
    b.box(trim, x, 3.4, 0.05, 0.42, 6.2, 0.16)
    b.box(trim, x, 6.36, 0.07, 0.56, 0.16, 0.24)
  }
  b.box(trim, 0, 9.14, -0.22, 1.9, 0.14, 0.7)
  b.box(mat.stone, 0, 9.7, -0.22, 0.11, 1.1, 0.11)
  b.box(mat.stone, 0, 9.86, -0.22, 0.62, 0.11, 0.11)
  for (const x of [-3.5, 3.5]) b.box(wall, x, 3, -7.5, 0.4, 6, 14)
  b.box(wall, 0, 3, -14.4, 7.2, 6, 0.3)
  for (const s of [-1, 1]) {
    const slope = Math.atan(1.7 / 3.7)
    b.add(
      mat.tile,
      tileSlope(4.25, 14.2, slope, random),
      0,
      7.72,
      -7.6,
      s > 0 ? 0 : pi,
    )
    b.box(mat.dark, s * 1.9, 6.78, -7.6, 4.2, 0.05, 14, 0, -s * slope)
  }
  for (const s of [-1, 1]) tower(b, mat, wall, trim, s * 4.85, random)
  // Wide steps in front of the door.
  for (let i = 0; i < 3; i++)
    b.box(
      mat.stone,
      0,
      0.45 - 0.075 - i * 0.15,
      0.55 + i * 0.36,
      8.6 + i * 0.5,
      0.15,
      1.1 + i * 0.1,
      0,
      0,
      1 - i * 0.05,
    )
  b.finish()
}

function tower(b, mat, wall, trim, x, random) {
  const w = 2.5
  const side = new T.Shape()
  side.moveTo(-w / 2, 0)
  side.lineTo(w / 2, 0)
  side.lineTo(w / 2, 10)
  side.lineTo(-w / 2, 10)
  side.closePath()
  side.holes.push(arch(0.95, 1.9, 0, 7.4))
  for (let i = 0; i < 4; i++) {
    const g = new T.ExtrudeGeometry(side, {
      depth: 0.28,
      bevelEnabled: false,
      curveSegments: 16,
    })
    g.attributes.uv.array.forEach((v, k, all) => (all[k] = v / 2.7))
    b.add(
      wall,
      g.translate(0, 0, w / 2 - 0.28).rotateY((i * pi) / 2),
      x,
      0,
      -w / 2 + 0.16,
    )
  }
  const z = -w / 2 + 0.16
  for (const [y, h, grow] of [
    [0.3, 0.6, 0.1],
    [6.72, 0.22, 0.3],
    [6.55, 0.12, 0.16],
    [10, 0.2, 0.42],
    [9.84, 0.12, 0.22],
  ])
    b.box(y < 1 ? mat.stone : trim, x, y, z, w + grow, h, w + grow)
  for (const u of [-1, 1])
    for (const v of [-1, 1]) {
      b.box(
        trim,
        x + (u * (w - 0.28)) / 2,
        8.3,
        z + (v * (w - 0.28)) / 2,
        0.34,
        2.9,
        0.34,
      )
      b.lathe(
        mat.stone,
        x + u * 1.2,
        10.1,
        z + v * 1.2,
        [
          [0.13, 0],
          [0.16, 0.08],
          [0.06, 0.16],
          [0.12, 0.34],
          [0.05, 0.55],
          [0.001, 0.8],
        ],
        12,
      )
    }
  b.box(mat.dark, x, 7.3, z, w - 0.5, 0.08, w - 0.5)
  // The bell.
  b.lathe(
    mat.brass,
    x,
    7.95,
    z,
    [
      [0.34, 0],
      [0.33, 0.05],
      [0.25, 0.16],
      [0.2, 0.36],
      [0.16, 0.48],
      [0.06, 0.54],
      [0.001, 0.55],
    ],
    24,
    0.5,
  )
  b.box(mat.oak, x, 8.58, z, 2.2, 0.16, 0.16, 0, 0, 0.5)
  // A small bell-shaped roof of tiles under a weathercock.
  const dome = [
    [1.52, 0],
    [1.3, 0.24],
    [1, 0.52],
    [0.78, 0.9],
    [0.56, 1.35],
    [0.28, 1.72],
    [0.12, 1.95],
  ]
  const g = new T.LatheGeometry(
    dome.map(([r, y]) => new T.Vector2(r, y)),
    4,
    pi / 4,
  )
  b.add(mat.tile, g.toNonIndexed(), x, 10.1, z, 0, 0.9)
  b.lathe(
    mat.brass,
    x,
    12,
    z,
    [
      [0.06, 0],
      [0.13, 0.12],
      [0.03, 0.24],
      [0.018, 0.9],
      [0.001, 0.92],
    ],
    10,
  )
  b.box(mat.iron, x, 12.72, z, 0.42, 0.14 + random() * 0.01, 0.015, 0.7)
}

// Terraced houses of a town in the hills: plain walls, tall windows and
// painted frames straight onto the pavement. Their doors stay closed.
const paints = [
  0xf4ddb0, 0xe9b692, 0xbfd3d6, 0xf5ecdc, 0xe6c873, 0xc9d6b0, 0xe3a78f,
  0xd9cfe0,
]
const trims = [0x2f5a73, 0x7a2f24, 0x35594a, 0x5b3a27, 0x86632c, 0x2f4a5c]
function townhouses(group, mat, glass, random) {
  const lit = curtain(1.5),
    dim = curtain(0.02)
  let n = 0
  // x, z, direction that the facades face, and the length of the row
  const rows = [
    [41, -6.5, 0, 30.4],
    [71.4, 27.5, pi, 30.4],
    [31.75, -6.4, pi / 2, 9.9],
    [39.3, -16.3, -pi / 2, 9.9],
    [31.75, 37.3, pi / 2, 10.2],
    [39.3, 27.4, -pi / 2, 9.9],
    [72.2, -6.2, -pi / 2, 10.4],
    [72.2, 16.8, -pi / 2, 10.4],
    [lane.x - 4.1, -16.6, 0, 8.2],
    [lane.x + 4.1, 37.6, pi, 8.2],
  ]
  for (const [x, z, yaw, length] of rows) {
    const row = new T.Group()
    row.position.set(x, 0, z)
    row.rotation.y = yaw
    group.add(row)
    const b = batch(row)
    const count = Math.max(1, Math.round(length / 6.4))
    for (let i = 0; i < count; i++) {
      const width = length / count
      townhouse(
        b,
        mat,
        glass,
        lit,
        dim,
        (i + 0.5) * width,
        width,
        n++,
        count === 1,
        random,
      )
    }
    b.finish()
  }
}

function townhouse(b, mat, glass, lit, dim, x, w, n, tall, random) {
  const floors = tall || n % 5 === 2 ? 2 : 1
  const storey = 3.55
  const h = floors * storey + 0.55
  const wall = mat.wall(paints[(n * 4 + 1) % paints.length], { height: h }),
    trim = mat.wood(trims[(n * 5 + 2) % trims.length]),
    white = mat.white
  // Openings as x, bottom, width and height. One of them is the door.
  const bays = Math.max(3, Math.round(w / 1.95))
  const openings = []
  const entry = n % bays
  for (let f = 0; f < floors; f++)
    for (let i = 0; i < bays; i++) {
      const u = -w / 2 + ((i + 0.5) * w) / bays
      const isDoor = f === 0 && i === entry
      openings.push({
        u,
        y: f * storey + (isDoor ? 0.12 : f ? 0.35 : 0.98),
        w: isDoor ? 1.06 : 0.98,
        h: isDoor ? 2.72 : f ? 2.25 : 1.86,
        door: isDoor,
        balcony: f > 0,
      })
    }
  const face = new T.Shape()
  face.moveTo(-w / 2, 0)
  face.lineTo(w / 2, 0)
  face.lineTo(w / 2, h)
  face.lineTo(-w / 2, h)
  face.closePath()
  for (const o of openings) {
    const hole = new T.Path()
    hole.moveTo(o.u - o.w / 2, o.y)
    hole.lineTo(o.u + o.w / 2, o.y)
    hole.lineTo(o.u + o.w / 2, o.y + o.h - 0.16)
    hole.quadraticCurveTo(
      o.u,
      o.y + o.h + 0.14,
      o.u - o.w / 2,
      o.y + o.h - 0.16,
    )
    hole.closePath()
    face.holes.push(hole)
  }
  extrude(b, wall, face, 0.34, x, 0, -0.34)
  for (const s of [-1, 1])
    b.box(wall, x + s * (w / 2 - 0.09), h / 2, -3.6, 0.18, h, 6.6)
  b.box(wall, x, h / 2, -6.9, w, h, 0.18)
  b.box(mat.stone, x, 0.3, 0.02, w, 0.6, 0.08, 0, 0, 0.8 + random() * 0.3)
  for (const s of [-1, 1])
    b.box(white, x + s * (w / 2 - 0.14), h / 2, 0.025, 0.28, h, 0.07)
  for (const o of openings) {
    const u = x + o.u
    for (const s of [-1, 1])
      b.box(
        trim,
        u + s * (o.w / 2 + 0.06),
        o.y + o.h / 2,
        0.02,
        0.13,
        o.h,
        0.11,
      )
    b.box(trim, u, o.y + o.h + 0.03, 0.02, o.w + 0.25, 0.14, 0.11)
    b.box(trim, u, o.y + o.h + 0.13, 0.05, o.w + 0.38, 0.055, 0.18)
    if (o.door) {
      for (const s of [-1, 1]) {
        b.box(
          trim,
          u + s * 0.265,
          o.y + 1.1,
          -0.16,
          0.52,
          2.2,
          0.06,
          0,
          0,
          0.82,
        )
        for (let k = 0; k < 3; k++)
          b.box(
            trim,
            u + s * 0.265,
            o.y + 0.42 + k * 0.68,
            -0.12,
            0.36,
            0.5,
            0.03,
            0,
            0,
            1.05,
          )
      }
      b.add(glass, new T.PlaneGeometry(1.04, 0.5), u, o.y + 2.46, -0.16)
      b.box(mat.dark, u, o.y + 2.45, -0.3, 1.1, 0.6, 0.02)
      b.add(
        mat.brass,
        new T.SphereGeometry(0.035, 12, 8),
        u + 0.07,
        o.y + 1.02,
        -0.1,
      )
      b.box(mat.stone, u, 0.06, 0.14, 1.4, 0.14, 0.42)
      continue
    }
    const on = (n * 7 + Math.round(o.u * 3) + (o.balcony ? 2 : 0)) % 4 === 0
    b.add(
      on ? lit : dim,
      new T.PlaneGeometry(o.w + 0.1, o.h + 0.2),
      u,
      o.y + o.h / 2,
      -0.32,
    )
    b.add(glass, new T.PlaneGeometry(o.w, o.h), u, o.y + o.h / 2, -0.15)
    b.box(trim, u, o.y + o.h / 2, -0.14, 0.055, o.h, 0.05)
    for (const t of [0.36, 0.7])
      b.box(trim, u, o.y + o.h * t, -0.14, o.w, 0.045, 0.05)
    if (o.balcony) {
      b.box(mat.stone, u, o.y - 0.09, 0.24, o.w + 0.56, 0.12, 0.62)
      for (const y of [0.1, 0.92])
        b.box(mat.iron, u, o.y + y, 0.5, o.w + 0.48, 0.03, 0.03)
      for (let k = 0; k <= 11; k++)
        b.box(
          mat.iron,
          u - (o.w + 0.46) / 2 + (k * (o.w + 0.46)) / 11,
          o.y + 0.5,
          0.5,
          0.014,
          0.84,
          0.014,
        )
      for (const s of [-1, 1])
        b.box(
          mat.iron,
          u + (s * (o.w + 0.46)) / 2,
          o.y + 0.92,
          0.27,
          0.03,
          0.03,
          0.48,
        )
    } else b.box(white, u, o.y - 0.05, 0.05, o.w + 0.34, 0.1, 0.24)
    // Louvred shutters, folded back or half closed.
    const ajar = (n + Math.round(o.u * 5)) % 3
    for (const s of [-1, 1]) {
      if (ajar === 0 && s > 0) continue
      const swing = ajar === 1 ? 0.24 : 0.08
      const cx = u + s * (o.w / 2 + 0.28),
        turn = s * swing
      b.box(
        trim,
        cx,
        o.y + o.h / 2 - 0.03,
        0.1,
        0.5,
        o.h - 0.12,
        0.04,
        turn,
        0,
        0.75,
      )
      for (let k = 0; k < 16; k++)
        b.box(
          trim,
          cx,
          o.y + 0.16 + (k * (o.h - 0.42)) / 15,
          0.122,
          0.4,
          0.052,
          0.03,
          turn,
          0,
          1.1,
        )
    }
  }
  const band = (y, height, depth) =>
    b.box(white, x, y, 0.06, w + 0.02, height, depth)
  if (floors > 1) band(storey + 0.02, 0.13, 0.2)
  if (n % 3 === 1) {
    // A parapet with an ornament hides the roof.
    band(h - 0.42, 0.16, 0.34)
    band(h - 0.28, 0.1, 0.46)
    b.box(wall, x, h + 0.34, -0.17, w, 0.8, 0.28)
    band(h + 0.76, 0.1, 0.36)
    for (const s of [-1, 0, 1])
      b.lathe(
        mat.stone,
        x + s * (w / 2 - 0.25),
        h + 0.8,
        -0.16,
        [
          [0.12, 0],
          [0.15, 0.06],
          [0.07, 0.12],
          [0.17, 0.3],
          [0.13, 0.42],
          [0.03, 0.52],
          [0.05, 0.6],
          [0.001, 0.68],
        ],
        14,
      )
  } else {
    band(h - 0.14, 0.14, 0.3)
    band(h - 0.02, 0.1, 0.5)
  }
  const slope = 0.44
  const ridge = h + Math.tan(slope) * 3.55
  for (const s of [-1, 1]) {
    const parapet = n % 3 === 1 && s > 0
    b.add(
      mat.tile,
      tileSlope(parapet ? 3.65 : 4.35, w, slope, random),
      x,
      ridge + 0.1,
      -3.5,
      s > 0 ? -pi / 2 : pi / 2,
    )
  }
  const loft = new T.Shape()
  loft.moveTo(-3.5, 0)
  loft.lineTo(3.5, 0)
  loft.lineTo(0, ridge - h)
  loft.closePath()
  for (const s of [-1, 1]) {
    const g = new T.ExtrudeGeometry(loft, { depth: 0.16, bevelEnabled: false })
    g.attributes.uv.array.forEach((v, k, all) => (all[k] = v / 2.7))
    b.add(wall, g.rotateY(pi / 2), x + s * (w / 2 - 0.09) - 0.08, h, -3.5)
  }
  b.box(mat.dark, x, h - 0.02, -3.5, w - 0.3, 0.04, 6.6)
}

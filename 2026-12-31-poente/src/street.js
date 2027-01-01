import * as T from 'three/webgpu'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { batch, canvasMap, paint, tileSlope } from './batch.js'
import {
  homes,
  hinge,
  porchLight,
  porchPot,
  fenceSections,
  fenceAt,
  world,
  trees,
  distantTrees,
  terrainAt,
  poles,
  square as plaza,
} from './block.js'
import { ground, lawnMap, region } from './ground.js'
import { createMaterials } from './materials.js'
import { forest, meadow, undergrowth } from './plants.js'
import { square } from './square.js'

export const plants = [
  'jacaranda_tree',
  'shrub_02',
  'fern_02',
  'flower_empodium',
]
const pi = Math.PI

function numberSign(number) {
  const map = canvasMap(256, 156, (ctx) => {
    ctx.fillStyle = '#16323d'
    ctx.fillRect(0, 0, 256, 156)
    ctx.strokeStyle = '#efe2c6'
    ctx.lineWidth = 5
    ctx.strokeRect(10, 10, 236, 136)
    ctx.fillStyle = ctx.strokeStyle
    ctx.font = 'bold 122px Georgia'
    ctx.textAlign = 'center'
    ctx.fillText(number, 128, 119)
  })
  return paint(0xffffff, { map, roughness: 0.28 })
}
// Hand-painted letters on weathered boards above the corner shop.
function shopSign(text) {
  const map = canvasMap(1400, 240, (ctx, w, h) => {
    ctx.fillStyle = '#e9dcb9'
    ctx.fillRect(0, 0, w, h)
    ctx.strokeStyle = '#8a3324'
    ctx.lineWidth = 12
    ctx.strokeRect(22, 22, w - 44, h - 44)
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.font = 'bold 128px Georgia'
    ctx.fillStyle = '#2c4a52'
    ctx.fillText(text, w / 2 + 6, h / 2 + 12)
    ctx.fillStyle = '#9c3a27'
    ctx.fillText(text, w / 2, h / 2 + 6)
    for (let i = 0; i < 900; i++) {
      ctx.fillStyle = `rgba(90,70,45,${(i % 7) * 0.02})`
      ctx.fillRect((i * 7919) % w, (i * 104729) % h, 2 + (i % 46), 1 + (i % 3))
    }
  })
  return paint(0xffffff, { map, roughness: 0.7 })
}

export async function street(read, texture, sky) {
  const group = new T.Group()
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  const vegetation = await Promise.all(
    plants.map(
      async (name) =>
        (await loader.parseAsync(await read(name + '.glb'), '')).scene,
    ),
  )
  const doors = []
  const mat = createMaterials(texture)
  const glass = mat.glass(sky)
  const outdoors = batch(group)
  const { box, add, cylinder } = outdoors
  let state = 98
  const rand = () => (state = (state * 16807) % 2147483647) / 2147483647
  ground(group, outdoors, mat, rand)
  const { white, brick, tile, oak, iron, brass: metal, dark, pavement } = mat
  const lantern = new T.MeshBasicMaterial({
    color: new T.Color(7.2, 3.35, 1.15),
  })
  // Brick walls between the gardens and the fields behind them.
  const garden = (x0, z0, x1, z1, height = 1.5) => {
    const w = Math.abs(x1 - x0) || 0.2,
      d = Math.abs(z1 - z0) || 0.2
    const x = (x0 + x1) / 2,
      z = (z0 + z1) / 2
    box(brick, x, height / 2 - 0.12, z, w, height, d)
    box(white, x, height - 0.1, z, w + 0.08, 0.07, d + 0.08)
  }
  garden(-20, -6.1, 31.6, -6.1)
  garden(-20, 27.1, 31.6, 27.1)
  garden(-20, -6.1, -20, 6.72)
  garden(-20, 14.28, -20, 27.1)
  for (const [x, z] of poles) {
    cylinder(oak, x, 3.35, z, 0.08, 0.126, 6.75, 16, 0.62)
    box(oak, x, 6.12, z, 0.125, 0.135, 1.63, 0, 0, 0.55)
    for (const d of [-0.64, 0, 0.64])
      cylinder(dark, x, 6.25, z + d, 0.05, 0.06, 0.15, 10)
    cylinder(mat.stone, x, 0.02, z, 0.17, 0.2, 0.12, 14, 0.8)
  }
  for (let j = 1; j < poles.length; j++)
    for (const dz of [-0.64, 0, 0.64]) {
      const [a, z] = poles[j - 1],
        b = poles[j][0]
      const path = new T.CatmullRomCurve3([
        new T.Vector3(a, 6.33, z + dz),
        new T.Vector3(a * 0.75 + b * 0.25, 5.8 + dz * 0.05, z + dz),
        new T.Vector3((a + b) * 0.5, 5.63 + dz * 0.06, z + dz),
        new T.Vector3(a * 0.25 + b * 0.75, 5.8 + dz * 0.05, z + dz),
        new T.Vector3(b, 6.33, z + dz),
      ])
      add(dark, new T.TubeGeometry(path, 24, 0.011, 5))
    }
  for (const [id, home] of homes.entries()) {
    const house = new T.Group()
    house.position.set(home.x, 0, home.z)
    house.rotation.y = home.side === 1 ? 0 : pi
    group.add(house)
    const wall = mat.wall(home.paint),
      trim = mat.wood(home.trim)
    const { box, add, cylinder, lathe, finish } = batch(house)
    // Full-depth walls, with real cut-outs at both windows and the doorway.
    box(wall, 0, 1.59, -3.28, 6.9, 3.22, 0.15)
    box(wall, 3.38, 1.59, 0, 0.15, 3.22, 6.42)
    for (const [z, y, d, h] of [
      [-2.86, 1.59, 0.68, 3.22],
      [2.07, 1.59, 2.26, 3.22],
      [-0.79, 0.235, 3.46, 0.49],
      [-0.79, 2.99, 3.46, 0.42],
    ])
      box(wall, -3.38, y, z, 0.15, h, d)
    for (const [a, b, low, high] of [
      [-3.45, -2.55, 0, 3.2],
      [-2.55, 0.17, 0, 1.24],
      [-2.55, 0.17, 2.6, 3.2],
      [0.17, 1.4, 0, 3.2],
      [1.4, 2.54, 2.26, 3.2],
      [2.54, 3.45, 0, 3.2],
    ])
      box(wall, (a + b) / 2, (low + high) / 2, 3.28, b - a, high - low, 0.15)
    box(brick, 0, -0.105, 0, 6.95, 0.19, 6.84)
    const pane = (x, y, z, w, h, turn) =>
      add(glass, new T.PlaneGeometry(w, h), x, y, z, turn)
    pane(-1.19, 1.92, 3.27, 2.66, 1.32, 0)
    pane(-3.365, 1.63, -0.79, 3.4, 2.25, -pi / 2)
    for (const x of [-3.33, 3.33]) box(white, x, 1.57, 3.37, 0.205, 3.14, 0.105)
    for (const x of [-2.55, 0.17]) box(white, x, 1.92, 3.37, 0.106, 1.48, 0.13)
    for (const y of [1.22, 2.61]) box(white, -1.19, y, 3.38, 2.93, 0.099, 0.19)
    // Recessed louvres, individual blades in a painted frame.
    for (const x of [-2.93, 0.55]) {
      box(dark, x, 1.93, 3.365, 0.57, 1.39, 0.021)
      for (const sign of [-1, 1]) {
        box(trim, x + sign * 0.257, 1.93, 3.404, 0.064, 1.39, 0.079)
        box(trim, x, 1.93 + sign * 0.66, 3.404, 0.47, 0.07, 0.079)
      }
      for (let j = 0; j < 19; j++)
        add(
          trim,
          new T.BoxGeometry(0.46, 0.072, 0.016).rotateX(-0.65),
          x,
          1.345 + j * 0.065,
          3.411,
          0,
          0.95 + 0.08 * Math.sin(27 * j + id),
        )
    }
    box(white, -1.19, 0.548, 3.615, 3.2, 0.12, 0.455)
    box(brick, -1.19, 0.211, 3.58, 3.13, 0.58, 0.4)
    for (const x of [1.34, 2.6]) box(white, x, 1.16, 3.35, 0.119, 2.32, 0.152)
    box(white, 1.97, 2.32, 3.35, 1.38, 0.12, 0.152)
    const plaque = numberSign(home.number)
    box(trim, 1.97, 2.63, 4.38, 0.46, 0.288, 0.094)
    add(plaque, new T.PlaneGeometry(0.44, 0.268), 1.97, 2.63, 4.433)
    // Opal glass in a brass fitting, below the porch ceiling.
    const [lx, ly, lz] = porchLight
    cylinder(iron, lx, ly + 0.134, lz, 0.135, 0.078, 0.078, 20)
    cylinder(metal, lx, ly + 0.087, lz, 0.09, 0.104, 0.027, 20)
    add(
      lantern,
      new T.SphereGeometry(0.12, 24, 14).scale(1, 0.91, 1),
      lx,
      ly,
      lz,
    )
    for (const x of [1.06, 2.88]) {
      box(trim, x, 1.34, 3.85, 0.095, 2.68, 0.095)
      box(white, x, 0.133, 3.85, 0.164, 0.3, 0.164)
      for (const y of [0.298, 2.544])
        box(white, x, y, 3.85, 0.175, 0.042, 0.175)
      box(white, x, 2.611, 3.85, 0.218, 0.094, 0.218)
    }
    box(white, 1.97, 2.686, 3.87, 2.1, 0.135, 1.11)
    add(tile, tileSlope(1.2, 2.2, 0.2, rand), 1.97, 2.89, 3.34, -pi / 2)
    // Gables, clay tiles laid one by one, a vent and a chimney.
    const rise = [1.14, 1.47, 1.34, 1.07, 1.3, 1.2, 1.1, 1.42][id]
    const slope = Math.atan(rise / 3.46)
    const run = 3.94 / Math.cos(slope)
    box(white, 0, 3.187, 0, 7.45, 0.122, 7.19)
    for (const sign of [-1, 1]) {
      const shape = new T.Shape()
      shape.moveTo(-3.46, 0)
      shape.lineTo(3.46, 0)
      shape.lineTo(0, rise)
      shape.closePath()
      const gable = new T.ExtrudeGeometry(shape, {
        depth: 0.093,
        bevelEnabled: false,
      })
      gable.attributes.uv.array.forEach((v, i, all) => (all[i] = v / 2.7))
      add(wall, gable, 0, 3.23, sign * 3.32)
      const middle = [sign * 1.92, 3.25 + rise * 0.445]
      box(dark, ...middle, 0, run, 0.06, 7.64, 0, -sign * slope)
      add(
        tile,
        tileSlope(run, 7.7, slope, rand),
        sign * 0.02,
        3.31 + rise,
        0,
        sign > 0 ? 0 : pi,
      )
      box(
        white,
        middle[0],
        middle[1] - 0.06,
        3.86,
        run,
        0.17,
        0.1,
        0,
        -sign * slope,
      )
      box(
        trim,
        middle[0],
        middle[1] + 0.045,
        3.88,
        run,
        0.05,
        0.13,
        0,
        -sign * slope,
      )
      // Rafters show under the eaves.
      for (let i = 0; i < 11; i++)
        box(
          trim,
          sign * 3.62,
          3.245,
          -3.4 + i * 0.68,
          0.62,
          0.085,
          0.075,
          0,
          -sign * slope,
          0.8,
        )
    }
    for (let i = 0; i < 19; i++) {
      const cap = new T.CylinderGeometry(0.125, 0.14, 0.46, 12, 1, true, 0, pi)
      const shade = 0.72 + rand() * 0.42
      add(
        tile,
        cap
          .rotateZ(pi / 2)
          .rotateY(pi / 2)
          .rotateX(0.035),
        (rand() - 0.5) * 0.02,
        3.345 + rise,
        -3.66 + i * 0.407,
        0,
        shade,
      )
    }
    box(brick, 2.11, 3.98, -1.79, 0.57, 1.54, 0.62)
    box(white, 2.11, 4.75, -1.79, 0.72, 0.134, 0.77)
    box(dark, 2.11, 4.83, -1.79, 0.42, 0.05, 0.46)
    box(trim, 0, 3.62, 3.39, 0.68, 0.436, 0.088)
    for (let i = 0; i < 5; i++)
      box(white, 0, 3.47 + i * 0.074, 3.44, 0.57, 0.033, 0.04)
    if (home.number === 26) {
      const board = shopSign('ARMAZÉM  POENTE')
      box(oak, -1.19, 2.98, 3.47, 3.34, 0.56, 0.06, 0, 0, 0.6)
      add(board, new T.PlaneGeometry(3.24, 0.5), -1.19, 2.98, 3.505)
    }
    // Rolled metal gutter, swan neck and shoe at the foot of the wall.
    for (const edge of [-1, 1]) {
      const x = edge * 3.54
      const y = 3.28 + rise - 3.94 * Math.tan(slope)
      const lip = edge * 3.983
      add(
        iron,
        new T.CylinderGeometry(0.072, 0.072, 7.68, 12).rotateX(pi / 2),
        lip,
        y,
        0,
      )
      const bends = [
        [lip, y, 2.94],
        [lip, y - 0.14, 2.94],
        [x, 2.75, 2.94],
        [x, 2.6, 2.94],
        [x, 0.26, 2.94],
        [x, 0.16, 2.94],
        [x + edge * 0.13, 0.055, 2.94],
      ].map((p) => new T.Vector3(...p))
      const pipe = new T.CatmullRomCurve3(bends)
      add(iron, new T.TubeGeometry(pipe, 42, 0.044, 10, false))
      for (const h of [0.31, 1.66, 2.55]) {
        box(iron, x - edge * 0.045, h, 2.94, 0.092, 0.021, 0.131)
        cylinder(metal, x, h, 2.94, 0.049, 0.049, 0.032, 12, 0.56)
      }
    }
    // Plinth, meter conduit and glass dial.
    for (const [a, b] of [
      [-3.45, 1.38],
      [2.56, 3.45],
    ]) {
      box(brick, (a + b) / 2, 0.092, 3.357, b - a, 0.2, 0.045)
      box(white, (a + b) / 2, 0.205, 3.365, b - a, 0.026, 0.055)
    }
    cylinder(iron, 2.96, 2.38, 3.382, 0.016, 0.016, 1.42, 10)
    add(
      white,
      new T.CylinderGeometry(0.068, 0.068, 0.025, 24).rotateX(pi / 2),
      2.96,
      1.54,
      3.472,
    )
    box(dark, 2.96, 1.55, 3.487, 0.093, 0.026, 0.006)
    // An earthenware planter beside the step, with a rolled rim.
    const [pot, potZ] = porchPot(id)
    lathe(
      tile,
      pot,
      -0.06,
      potZ,
      [
        [0.114, 0],
        [0.125, 0.02],
        [0.166, 0.248],
        [0.18, 0.25],
        [0.181, 0.294],
        [0.158, 0.302],
        [0.142, 0.26],
      ],
      28,
      0.88,
    )
    cylinder(dark, pot, 0.208, potZ, 0.149, 0.147, 0.018)
    const gate = fenceAt(home)
    for (const [a, b] of fenceSections) {
      const count = Math.ceil((b - a) / 0.159)
      for (let i = 0; i <= count; i++) {
        const x = a + ((b - a) * i) / count
        const lean = (rand() - 0.5) * 0.03,
          tone = 0.78 + rand() * 0.28,
          drop = rand() * 0.025
        box(mat.picket, x, 0.38 - drop, gate, 0.108, 0.93, 0.03, 0, lean, tone)
        box(
          mat.picket,
          x - lean * 0.46,
          0.845 - drop,
          gate,
          0.0764,
          0.0764,
          0.03,
          0,
          pi / 4,
          tone,
        )
      }
      for (const y of [0.205, 0.693])
        box(trim, (a + b) / 2, y, gate - 0.053, b - a, 0.071, 0.059)
      for (const x of [a, b]) box(trim, x, 0.47, gate, 0.16, 1.09, 0.154)
    }
    box(trim, 0.978, 1.064, gate, 0.395, 0.256, 0.34)
    add(plaque, new T.PlaneGeometry(0.19, 0.115), 0.978, 0.996, gate + 0.176)
    box(dark, 0.978, 1.08, gate + 0.171, 0.279, 0.034, 0.018)
    box(dark, 0.978, 1.21, gate, 0.46, 0.05, 0.42)
    box(
      pavement,
      1.97,
      -0.057,
      (gate + 3.36) / 2,
      1.52,
      0.094,
      gate - 3.36 + 0.26,
    )
    box(oak, 1.97, 0.002, 3.305, 1.18, 0.014, 0.34)
    // A brass bell push beside the jamb and a weather cap on the meter box.
    box(metal, 1.195, 1.29, 3.37, 0.072, 0.136, 0.033)
    add(iron, new T.SphereGeometry(0.018, 12, 8), 1.195, 1.29, 3.387)
    box(iron, 2.96, 1.68, 3.43, 0.27, 0.021, 0.15)
    box(iron, 2.96, 1.5, 3.42, 0.24, 0.34, 0.11)
    finish()
    const door = new T.Group()
    door.position.set(hinge.x, 0, hinge.z)
    const leaf = batch(door)
    leaf.box(oak, -0.57, 1.131, 0, 1.14, 2.255, 0.075)
    for (const side of [-1, 1]) {
      // A keyhole below the knob and moulding around each raised panel.
      leaf.box(iron, -1, 0.974, side * 0.079, 0.012, 0.034, 0.006)
      for (const y of [0.59, 1.66])
        for (const x of [-0.82, -0.32]) {
          leaf.box(oak, x, y, side * 0.043, 0.416, 0.912, 0.03, 0, 0, 1.25)
          leaf.box(oak, x, y, side * 0.06, 0.357, 0.85, 0.016)
          for (const sign of [-1, 1]) {
            leaf.box(
              oak,
              x + sign * 0.19,
              y,
              side * 0.065,
              0.021,
              0.89,
              0.03,
              0,
              0,
              1.41,
            )
            leaf.box(
              oak,
              x,
              y + sign * 0.435,
              side * 0.065,
              0.36,
              0.021,
              0.03,
              0,
              0,
              1.41,
            )
          }
        }
      leaf.box(metal, -1, 1.04, side * 0.055, 0.086, 0.25, 0.042)
      leaf.add(
        metal,
        new T.SphereGeometry(0.056, 20, 16),
        -1,
        1.06,
        side * 0.112,
      )
    }
    leaf.finish()
    house.add(door)
    doors.push(door)
  }
  square(group, outdoors, mat, glass, rand)
  outdoors.finish()
  // Shrubs, ferns and flowers around the houses and in the beds of the square.
  const placements = []
  const plant = (kind, variant, x, y, z, scale) =>
    placements.push([
      kind,
      variant,
      x,
      y,
      z,
      rand() * 2 * pi,
      scale,
      0.9 + 0.25 * rand(),
    ])
  for (const h of homes) {
    for (let i = 0; i < 8; i++) {
      const { x, z } = world(-2.53 + i * 0.38, 3.614, h)
      plant(2, i, x, 0.594, z, 0.73)
      plant(3, i, x, 0.602, z + 0.115 * h.side, 1.51)
    }
    for (let i = 0; i < 10; i++) {
      const { x, z } = world(
        (i < 5 ? -3.99 : 3.96) + (rand() - 0.5) * 0.3,
        -2.9 + 1.25 * (i % 5),
        h,
      )
      plant(1, i, x, -0.1, z, 0.65 + rand() * 0.55)
      if (i % 2) plant(2, i, x + 0.3, -0.09, z + 0.4, 0.75)
    }
    for (let i = 0; i < 24; i++) {
      const at = -4.5 + i * 0.235 + (rand() - 0.5) * 0.1
      const { x, z } = world(at, fenceAt(h) - 0.38 - rand() * 0.3, h)
      plant(3, i, x, -0.091, z, 1.3 + rand() * 0.6)
      if (i % 4 === 0) plant(2, i, x, -0.091, z, 0.82)
    }
  }
  for (let i = 0; i < 150; i++) {
    const a = (i / 150) * 2 * pi
    const cos = Math.cos(a) * 7.15,
      sin = Math.sin(a) * 7.15
    if (Math.abs(cos) < 2.15 || Math.abs(sin) < 2.15) continue
    const x = plaza.x + cos,
      z = plaza.z + sin
    plant(3, i, x, 0, z, 1.35 + rand() * 0.5)
    if (i % 5 === 0)
      plant(1, i, x + cos * 0.11, 0, z + sin * 0.11, 0.6 + rand() * 0.3)
    if (i % 3 === 0) plant(2, i, x + cos * 0.06, 0, z + sin * 0.06, 0.8)
  }
  for (const z of [-3.6, 24.6])
    for (let x = 41.6; x < 67.6; x += 0.85)
      if (Math.abs(x - plaza.x) > 2.1)
        plant(
          1,
          Math.round(x * 3),
          x,
          0,
          z + (rand() - 0.5) * 0.3,
          0.62 + rand() * 0.25,
        )
  // Scrub along the brow of the hill below the lookout.
  for (let i = 0; i < 46; i++) {
    const x = -35.4 - rand() * 9,
      z = -6 + rand() * 33
    plant(
      rand() < 0.6 ? 1 : 2,
      i,
      x,
      terrainAt(x, z) - 0.05,
      z,
      0.8 + rand() * 0.9,
    )
  }
  for (const [id, h] of homes.entries()) {
    const { x, z } = world(...porchPot(id), h)
    plant(2, id, x, 0.211, z, 1.48)
    plant(3, id, x, 0.216, z, 2.3)
  }
  const shrubs = undergrowth(vegetation, placements)
  group.add(shrubs.group)
  const touch = globalThis.matchMedia?.('(pointer: coarse)').matches
  const grass = meadow(lawnMap(), region, touch)
  group.add(grass.group)
  const slopes = []
  for (let i = 0; i < 62; i++) {
    const x = -74 - rand() ** 1.3 * 170,
      z = -120 + rand() * 260
    slopes.push([x, z, 0.26 + rand() * 0.26, rand() < 0.16 ? 0.8 : 0])
  }
  const grove = forest(
    vegetation[0],
    trees.map(([x, z, s, bloom]) => [x, z, s, bloom, x > 40 ? 0 : -0.1]),
    [...distantTrees, ...slopes].map(([x, z, s, bloom]) => [
      x,
      z,
      s,
      bloom,
      terrainAt(x, z) - 0.1,
    ]),
    rand,
  )
  group.add(grove.group)
  function follow(x, z) {
    grass.update(x, z)
    shrubs.update(x, z)
    return grove.update(x, z)
  }
  return { group, doors, follow }
}

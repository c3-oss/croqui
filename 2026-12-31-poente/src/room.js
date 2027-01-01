import { homes, lampPosition, streetWindow } from './block.js'
import * as T from 'three/webgpu'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'

export const models = [
  'sofa_02',
  'mid_century_lounge_chair',
  'coffee_table_round_01',
  'potted_plant_01',
  'potted_plant_02',
  'vintage_wooden_drawer_01',
  'television_02',
  'book_encyclopedia_set_01',
  'boombox',
  'antique_ceramic_vase_01',
  'chess_set',
  'side_table_01',
  'throw_pillows_01',
  'painted_wooden_table',
  'painted_wooden_chair_01',
  'painted_wooden_cabinet',
  'vintage_day_bed',
  'vintage_grandfather_clock_01',
  'wooden_bookshelf_worn',
  'WoodenTable_01',
  'Rockingchair_01',
  'vintage_suitcase',
  'Camera_01',
  'vintage_oil_lamp',
  'potted_plant_04',
  'wine_bottles_01',
  'electric_stove',
  'ceiling_fan',
  'pot_enamel_01',
]
const pi = Math.PI

export async function loadModels(read) {
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  return await Promise.all(
    models.map(
      async (name) =>
        (await loader.parseAsync(await read(name + '.glb'), '')).scene,
    ),
  )
}

export async function buildRoom(read, loadTexture, index = 0, pieces = null) {
  pieces ??= await loadModels(read)
  const room = new T.Group()
  const home = homes[index]
  const surfaces = new Map()
  const textures = new Map()
  function tex(name, color = true) {
    if (textures.has(name)) return textures.get(name)
    const t = loadTexture('surfaces/' + name)
    if (color) t.colorSpace = T.SRGBColorSpace
    t.wrapS = t.wrapT = T.RepeatWrapping
    t.anisotropy = 8
    textures.set(name, t)
    return t
  }
  function material(color, options = {}) {
    return new T.MeshStandardMaterial({ color, roughness: 0.78, ...options })
  }
  function surface(type, color, roughness, strength) {
    return material(color, {
      map: tex(type + '-Diffuse.webp'),
      normalMap: tex(type + '-nor_gl.webp', false),
      normalScale: new T.Vector2(strength, strength),
      roughnessMap: tex(type + '-Rough.webp', false),
      roughness,
    })
  }
  const wood = surface('wood', 0xe8af7b, 0.78, 0.72)
  const dark = wood.clone()
  dark.color.set(0x996952)
  const plaster = surface('wall', 0xfff6ec, 1, 0.3)
  plaster.name = 'plaster'
  const ceiling = plaster.clone()
  ceiling.color.set(0xded3c0)
  const green = plaster.clone()
  green.color.set(home.wall)
  // The kitchen and the shop have cement tiles. The other rooms have parquet.
  const tiled = index === 5 || index === 7
  const floor = tiled
    ? surface('ladrilho', 0xffffff, 0.52, 0.7)
    : surface(
        'floor',
        [0xeecaa2, 0xd6ae88, 0xe0d0c1, 0xc59e74, 0xe2c09a, 0, 0xcfa27c][index],
        0.5,
        1.1,
      )
  floor.name = 'floor'
  const cream = material(0xefe0c4)
  const gold = material(0xd39b57, { metalness: 0.52, roughness: 0.36 })
  const brass = material(0x99632d, { metalness: 0.44, roughness: 0.4 })
  const black = material(0x241913)
  // Batch static geometry in world space. The baker reads this same vertex order.
  function add(g, m, x = 0, y = 0, z = 0, ry = 0, rz = 0) {
    g.rotateZ(rz).rotateY(ry).translate(x, y, z)
    if (!surfaces.has(m)) surfaces.set(m, [])
    surfaces.get(m).push(g)
  }
  function box(m, x, y, z, w, h, d, angle = 0, step = 0.18) {
    const n = (v) => Math.max(1, Math.ceil(v / step))
    const g = new T.BoxGeometry(w, h, d, n(w), n(h), n(d))
    const uv = g.attributes.uv
    const normal = g.attributes.normal
    for (let i = 0; i < uv.count; i++) {
      const horizontal = normal.getY(i) !== 0
      const width = normal.getX(i) ? d : w,
        height = horizontal ? d : h
      const scale = m === wood || m === dark ? 1.2 : 2.6
      const u = (uv.getX(i) * width) / scale,
        v = (uv.getY(i) * height) / scale
      uv.setXY(i, u + x + z, v + y)
    }
    add(g, m, x, y, z, angle)
  }
  function cylinder(m, x, y, z, rt, rb, h, tilt = 0, turn = 0) {
    add(
      new T.CylinderGeometry(rt, rb, h, 32, Math.ceil(h / 0.12)),
      m,
      x,
      y,
      z,
      turn,
      tilt,
    )
  }
  function plane(m, x, y, z, w, h, rotY, rotX = 0, repeat = 1, step = 0.052) {
    const g = new T.PlaneGeometry(
      w,
      h,
      Math.ceil(w / step),
      Math.ceil(h / step),
    )
    const uv = g.attributes.uv
    for (let i = 0; i < uv.count; i++)
      uv.setXY(i, uv.getX(i) * repeat, uv.getY(i) * repeat)
    add(g.rotateX(rotX), m, x, y, z, rotY)
  }
  function place(id, x, y, z, angle = 0, scale = 1) {
    const o = pieces[id].clone()
    o.position.set(x, y, z)
    o.rotation.y = angle
    o.scale.setScalar(scale)
    o.updateMatrixWorld(true)
    o.traverse((child) => {
      if (!child.isMesh) return
      const g = child.geometry.clone()
      if (!g.attributes.uv)
        g.setAttribute(
          'uv',
          new T.BufferAttribute(
            new Float32Array(g.attributes.position.count * 2),
            2,
          ),
        )
      // Expand quantized GLB attributes before applying the model transform.
      for (const key of ['position', 'normal', 'uv']) {
        const a = g.attributes[key],
          b = new T.Float32BufferAttribute(
            new Float32Array(a.count * a.itemSize),
            a.itemSize,
          )
        for (let i = 0; i < a.count; i++)
          a.itemSize === 2
            ? b.setXY(i, a.getX(i), a.getY(i))
            : b.setXYZ(i, a.getX(i), a.getY(i), a.getZ(i))
        g.setAttribute(key, b)
      }
      for (const key of Object.keys(g.attributes))
        if (!['position', 'normal', 'uv'].includes(key)) g.deleteAttribute(key)
      g.applyMatrix4(child.matrixWorld)
      add(g, child.material)
    })
  }
  // Oak parquet, lime plaster, picture rails and a recessed garden window.
  plane(floor, 0, 0, 0, 6.6, 6.4, 0, -pi / 2, tiled ? 8 : 2.45, 0.035)
  plane(ceiling, 0, 3.12, 0, 6.6, 6.4, 0, pi / 2, 2)
  // A half-height walnut lining under the paper. The bookcase covers the
  // right hand side of the living room wall.
  if ([0, 2, 4].includes(index)) {
    green.name = 'wallpaper'
    const right = index === 0 ? 1.86 : 3.3
    const w = right + 3.3
    const middle = right - w / 2
    box(dark, middle, 0.56, -3.19, w, 0.8, 0.02)
    const boards = Math.round(w / 0.16)
    for (let i = 0; i < boards; i++) {
      const x = -3.3 + ((i + 0.5) * w) / boards
      box(wood, x, 0.55, -3.174, w / boards - 0.005, 0.77, 0.018)
    }
    box(dark, middle, 0.945, -3.17, w, 0.069, 0.06)
    box(wood, middle, 0.987, -3.16, w, 0.023, 0.08)
  }
  plane(green, 0, 1.56, -3.2, 6.6, 3.12, 0, 0, 1.65)
  const [left, right, bottom, top, front] = streetWindow
  function panel(a, b, c, d) {
    plane(
      plaster,
      (a + b) / 2,
      (c + d) / 2,
      front,
      b - a,
      d - c,
      pi,
      0,
      Math.max(b - a, d - c) / 2.6,
    )
  }
  panel(-3.3, left, 0, 3.12)
  panel(left, right, 0, bottom)
  panel(left, right, top, 3.12)
  panel(right, 1.4, 0, 3.12)
  panel(1.4, 2.54, 2.26, 3.12)
  panel(2.54, 3.3, 0, 3.12)
  for (let i = 0; i <= 4; i++)
    box(
      wood,
      left + ((right - left) * i) / 4,
      (bottom + top) / 2,
      front + 0.05,
      0.049,
      top - bottom,
      0.18,
    )
  for (const y of [bottom, 2.18, top])
    box(
      wood,
      (left + right) / 2,
      y,
      front + 0.05,
      right - left + 0.09,
      0.048,
      0.19,
    )
  box(
    cream,
    (left + right) / 2,
    bottom - 0.025,
    front,
    right - left + 0.19,
    0.064,
    0.28,
  )

  plane(plaster, 3.3, 1.56, 0, 6.4, 3.12, -pi / 2, 0, 1.65)
  for (const [z, y, w, h] of [
    [-2.86, 1.56, 0.68, 3.12],
    [2.07, 1.56, 2.26, 3.12],
    [-0.79, 0.24, 3.46, 0.48],
    [-0.79, 2.95, 3.46, 0.34],
  ]) {
    plane(plaster, -3.3, y, z, w, h, pi / 2)
  }
  for (const [y, t, d, m] of [
    [0.07, 0.14, 0.04, wood],
    [0.155, 0.028, 0.05, dark],
    [3.04, 0.12, 0.09, cream],
    [2.96, 0.035, 0.046, cream],
    [3.1, 0.05, 0.17, cream],
  ]) {
    for (const s of [-1, 1]) {
      if (s === 1 && y < 1) {
        box(m, -0.95, y, 3.2 - d / 2, 4.7, t, d)
        box(m, 2.92, y, 3.2 - d / 2, 0.76, t, d)
      } else box(m, 0, y, s * (3.2 - d / 2), 6.61, t + 0.004, d)
      box(m, s * (3.3 - d / 2), y, 0, d, t, 6.4)
    }
  }
  for (const z of [-2.52, -1.37, -0.21, 0.94]) {
    box(wood, -3.32, 1.63, z, 0.195, 2.39, 0.071)
    box(cream, -3.21, 1.63, z, 0.035, 2.38, 0.042)
  }
  for (const y of [0.48, 2.19, 2.78])
    box(wood, -3.32, y, -0.79, 0.19, 0.069, 3.55)
  box(wood, -3.23, 0.45, -0.79, 0.39, 0.068, 3.78)
  for (let i = 0; i < 10; i++) {
    const g = new T.BoxGeometry(0.072, 0.009, 3.43, 1, 1, 22)
    add(g.rotateZ(0.23), wood, -3.15, 2.735 - i * 0.059, -0.79)
  }
  for (const z of [-2.35, -1.41, -0.16, 0.77])
    cylinder(dark, -3.15, 2.47, z, 0.004, 0.004, 0.61)
  cylinder(brass, -3.01, 2.87, -0.79, 0.021, 0.021, 4.27, pi / 2, pi / 2)
  const linen = material(0xfde5bc, { side: T.DoubleSide })
  linen.name = 'linen'
  for (const s of [-1, 1]) {
    const g = new T.PlaneGeometry(1, 1, 110, 54),
      a = g.attributes.position
    for (let i = 0; i < a.count; i++) {
      const u = a.getX(i) + 0.5,
        v = a.getY(i) + 0.5
      const wave = u * 42 + 0.3 * Math.sin(u * 8 + v * 4)
      a.setXYZ(
        i,
        -3.025 +
          (0.054 + 0.024 * (1 - v)) * Math.cos(wave) +
          0.016 * Math.cos(wave * 2.08),
        0.052 + 2.79 * v + 0.021 * (1 - v) * Math.sin(wave),
        -0.79 +
          s * (2.1 - u * (0.71 + 0.18 * (1 - v) + 0.045 * Math.cos(v * 5))),
      )
    }
    g.computeVertexNormals()
    add(g, linen)
    for (let i = 0; i < 8; i++)
      add(
        new T.TorusGeometry(0.034, 0.004, 8, 18).rotateY(pi / 2),
        gold,
        -3.01,
        2.864,
        -0.79 + s * (2.1 - i * 0.1),
      )
  }
  const inks = [
    0x84412c, 0x30423c, 0xb8864a, 0x6e261b, 0xceae7d, 0x44412b, 0x292728,
    0x995335,
  ].map((c) => material(c))
  let state = 19
  const random = () => (state = (state * 16807) % 2147483647) / 2147483647
  // The seating group.
  if (!tiled)
    plane(
      material(
        [0xb79786, 0x849987, 0xcbab81, 0x9497a4, 0xa98d93, 0, 0x8c9a91][index],
        { map: tex('rug.webp'), roughness: 1, name: 'rug' },
      ),
      -0.15,
      0.012,
      -0.65,
      3.88,
      2.39,
      0,
      -pi / 2,
      1,
      0.03,
    )
  if (index === 0) {
    place(0, -0.4, 0, -2.44, 0, 1.39)
    place(1, 2.04, 0.003, -0.57, -1.96, 0.95)
    place(2, -0.37, 0.013, -0.72, 0, 0.99)
    place(10, -0.37, 0.501, -0.72, 0.21, 0.87)
    place(12, -0.97, 0.403, -2.54, 0.24, 0.89)
  } else if (index === 1) {
    // Library with a writing desk, facing reading chairs and an old clock.
    place(18, -0.15, 0, -2.78)
    place(18, -1.57, 0, -2.78)
    place(17, 2.6, 0, -2.78, 0, 0.98)
    place(1, 1.68, 0, -0.63, -1.38)
    place(20, -1.75, -0.09, -0.68, 1.29, 1.08)
    place(2, -0.06, 0.012, -0.71, 0, 0.75)
    place(23, -0.06, 0.38, -0.7, 0.2, 0.48)
    place(19, 2.84, 0, 1.31, -pi / 2, 1.24)
    place(8, 2.84, 0.68, 1.36, -pi / 2)
    for (const x of [-2.1, -0.65])
      for (const y of [0.54, 1.01, 1.5]) books(x, y, -2.73)
  } else if (index === 2) {
    place(13, -0.32, 0.012, -0.57, 0, 0.86)
    for (const z of [-1.49, 0.35])
      for (const x of [-0.95, 0.3])
        place(14, x, 0.014, z, z > 0 ? pi + 0.08 : -0.06)
    place(9, -0.31, 0.837, -0.58, 0, 0.78)
    place(25, -1.12, 0.837, -0.53, 0.05, 0.71)
    place(15, -0.26, 0, -2.74, 0, 1.16)
    place(8, -0.21, 1.37, -2.74, 0, 0.88)
    place(17, 2.48, 0, -2.78)
    place(20, 2.49, -0.095, 0.23, -1.7)
  } else if (index === 4) {
    // Bedroom, with a suitcase that nobody has unpacked.
    place(16, -0.32, 0, -2.56, 0, 1.1)
    place(12, -0.95, 0.52, -2.62, 0.3, 0.86)
    place(15, 2.78, 0, -1.29, -pi / 2, 1.3)
    place(9, 2.83, 1.53, -1.6, 0, 0.9)
    place(23, 2.8, 1.53, -0.92, 0.4, 0.6)
    place(17, 2.6, 0, -2.78, 0, 0.98)
    place(21, 0.13, 0.014, -0.78, 0.38)
    place(27, -0.3, 3.12, -0.6, 0.5)
    place(20, -1.75, -0.09, -0.68, 1.29, 1.08)
  } else if (index === 5) {
    place(13, -0.32, 0, -0.57, 0, 0.86)
    for (const z of [-1.49, 0.35])
      for (const x of [-0.95, 0.3]) place(14, x, 0, z, z > 0 ? pi - 0.11 : 0.09)
    place(9, -0.66, 0.824, -0.6, 0.4, 0.66)
    place(23, 0.16, 0.824, -0.5, 0, 0.5)
    for (const x of [-2, -0.05]) place(15, x, 0, -2.74, 0, 1.16)
    place(25, -1.97, 1.37, -2.76, 0, 0.7)
    place(24, 0.08, 1.37, -2.74, 0, 1.2)
    place(18, 2.86, 0, 1.18, -pi / 2)
    for (const y of [0.54, 1.01, 1.5]) tins(2.86, y, 0.7, pi / 2)
    place(26, -1.02, 0, -2.81)
    place(28, -1.13, 0.858, -2.88, 0.7)
    place(27, -0.32, 3.12, -0.57, 0.3)
  } else if (index === 6) {
    // Records on the shelves and two chairs in front of the boombox.
    place(18, -0.15, 0, -2.78)
    place(18, -1.57, 0, -2.78)
    for (const x of [-2.1, -0.65])
      for (const y of [0.54, 1.01, 1.5]) records(x, y, -2.74)
    place(1, 1.68, 0, -0.63, -1.38)
    place(1, -1.72, 0, -0.6, 1.5)
    place(2, -0.06, 0.012, -0.71, 0, 0.75)
    place(5, 2.72, 0, 1.2, -pi / 2)
    place(8, 2.74, 1.087, 1.2, -pi / 2, 1.1)
    place(3, 2.5, 0, -2.5, 1.1, 1.05)
  } else if (index === 7) {
    // The corner shop: a counter in front of shelves of bottles and tins.
    for (const x of [-0.15, -1.57]) place(18, x, 0, -2.78)
    place(25, -1.6, 1.01, -2.76, 0, 0.85)
    place(25, -0.1, 1.5, -2.76, pi, 0.85)
    for (const [x, y] of [
      [-2.06, 0.54],
      [-0.66, 0.54],
      [-0.66, 1.01],
      [-2.06, 1.5],
    ])
      tins(x, y, -2.76)
    for (const z of [-1.12, 0.33]) {
      place(18, 2.86, 0, z, -pi / 2)
      for (const y of [0.54, 1.01, 1.5]) tins(2.86, y, z - 0.48, pi / 2)
    }
    place(27, -0.4, 3.12, 0.3, 0.1)
    place(19, -0.9, 0, -0.9, 0, 1.24)
    place(24, -1.66, 0.681, -0.92, 0.6, 1.2)
    place(9, -0.12, 0.681, -0.95, 0, 0.62)
    crate(-2.2, 0, 0.2, 0.1)
    crate(-2.16, 0.33, 0.24, -0.12)
    crate(-1.62, 0, 0.38, 0.7)
  } else {
    place(16, -0.32, 0, -2.56, 0, 1.1)
    place(19, -1.93, 0, -0.41, pi / 2, 1.24)
    place(22, -1.85, 0.681, -0.46, 1.3, 1.35)
    place(24, -1.86, 0.68, 0.38, 0, 1.3)
    place(23, -1.88, 0.68, -1.28, 0, 0.63)
    place(14, -1.07, 0.012, -0.46, -pi / 2 - 0.12)
    place(21, 0.13, 0.014, -0.78, 0.38)
    place(15, 2.78, 0, -1.29, -pi / 2, 1.3)
    place(9, 2.83, 1.53, -1.18)
    place(20, 1.56, -0.09, 0.15, -1.08)
  }
  function books(x, y, z) {
    for (let k = 0; k < 16; k++) {
      const h = 0.22 + 0.08 * random()
      box(
        inks[Math.floor(random() * inks.length)],
        x + k * 0.062,
        y + h / 2,
        z,
        0.06,
        h,
        0.19,
      )
      box(gold, x + k * 0.062, y + 0.058, z + 0.097, 0.059, 0.008, 0.003)
    }
  }
  // Two rows of tins with paper labels, along X or along Z.
  function tins(x, y, z, turn = 0) {
    for (let k = 0; k < 11; k++)
      for (const row of [-0.055, 0.055]) {
        if (random() < 0.12) continue
        const r = 0.034 + random() * 0.014,
          h = 0.1 + random() * 0.1
        const u = k * 0.098,
          v = row + (random() - 0.5) * 0.02
        const px = turn ? x + v : x + u,
          pz = turn ? z + u : z + v
        cylinder(gold, px, y + h / 2, pz, r, r, h)
        cylinder(
          inks[Math.floor(random() * inks.length)],
          px,
          y + h / 2,
          pz,
          r + 0.001,
          r + 0.001,
          h * 0.8,
        )
      }
  }
  function records(x, y, z) {
    for (let k = 0; k < 74; k++)
      box(
        inks[Math.floor(random() * inks.length)],
        x + k * 0.0134,
        y + 0.157,
        z + random() * 0.012,
        0.0112,
        0.314,
        0.314,
        0,
        0.32,
      )
  }
  function crate(x, y, z, turn) {
    const cos = Math.cos(turn),
      sin = Math.sin(turn)
    const part = (u, h, v, w, t, d) =>
      box(
        wood,
        x + cos * u + sin * v,
        y + h,
        z - sin * u + cos * v,
        w,
        t,
        d,
        turn,
      )
    for (const s of [-1, 1]) {
      for (let k = 0; k < 3; k++) {
        part(0, 0.06 + k * 0.1, s * 0.16, 0.5, 0.082, 0.014)
        part(s * 0.25, 0.06 + k * 0.1, 0, 0.014, 0.082, 0.32)
      }
      for (const t of [-1, 1])
        part(s * 0.23, 0.16, t * 0.145, 0.035, 0.31, 0.025)
    }
    for (let k = -2; k <= 2; k++) part(0, 0.014, k * 0.064, 0.5, 0.012, 0.056)
  }
  if (index === 0) place(3, -2.37, 0.012, -2.16, 0.35, 1.3)
  if (index !== 3 && index !== 7) {
    place(11, -2.46, 0, 0.58, 0.14, 1.14)
    if (index === 0) place(4, -2.47, 0.625, 0.58, 1.2, 0.81)
    else place(24, -2.44, 0.625, 0.58, 0, 1.65)
  }
  // The brass reading light and its pleated silk shade.
  const [lx, ly, lz] = lampPosition
  cylinder(black, lx, 0.036, lz, 0.21, 0.24, 0.072)
  cylinder(brass, lx, 0.083, lz, 0.08, 0.2, 0.029)
  cylinder(gold, lx, 0.807, lz, 0.014, 0.021, 1.51)
  cylinder(brass, lx, 1.35, lz, 0.05, 0.033, 0.13)
  const silk = material(0xffcc88, { side: T.DoubleSide })
  silk.name = 'lamp'
  const shade = new T.CylinderGeometry(0.228, 0.354, 0.439, 144, 6, true)
  const pos = shade.attributes.position
  for (let i = 0; i < pos.count; i++)
    if ((i % 145) % 2 === 0)
      pos.setXYZ(i, pos.getX(i) * 1.037, pos.getY(i), pos.getZ(i) * 1.037)
  shade.computeVertexNormals()
  add(shade, silk, lx, ly, lz)
  for (const [y, r] of [
    [1.36, 0.36],
    [1.8, 0.232],
  ])
    add(new T.TorusGeometry(r, 0.007, 6, 84).rotateX(pi / 2), brass, lx, y, lz)
  // Built-in bookcase. Vary the bindings and grouping on each shelf.
  if (index === 0) {
    box(dark, 2.56, 1.28, -3.16, 1.37, 2.48, 0.06)
    for (const x of [1.89, 3.23]) box(wood, x, 1.28, -2.947, 0.065, 2.56, 0.48)
    for (let i = 0; i <= 6; i++) {
      const y = 0.135 + i * 0.4
      box(wood, 2.56, y, -2.94, 1.34, 0.044, 0.48)
      if (i === 6) break
      if (i === 2) {
        place(8, 2.48, y + 0.022, -2.925, 0, 0.73)
        continue
      }
      if (i === 3) {
        place(7, 2.04, y + 0.022, -2.86, 0, 1.3)
        continue
      }
      for (let x = 1.96; x < 3.09;) {
        const w = 0.033 + random() * 0.05,
          h = 0.198 + random() * 0.138,
          z = -2.891 + random() * 0.062
        box(
          inks[Math.floor(random() * inks.length)],
          x + w / 2,
          y + 0.022 + h / 2,
          z,
          w,
          h,
          0.204,
        )
        for (const dy of [0.04, h - 0.025, h - 0.04])
          box(
            gold,
            x + w / 2,
            y + dy + 0.022,
            z + 0.103,
            w * 0.89,
            0.005,
            0.002,
          )
        x += w + 0.003 + (random() < 0.1 ? 0.12 : 0)
      }
    }
  }
  // Framed paintings in local wall coordinates.
  function picture(id, x, y, z, width, height, angle = 0) {
    const offset = (u, v, depth) => [
      x + Math.cos(angle) * u + Math.sin(angle) * depth,
      y + v,
      z - Math.sin(angle) * u + Math.cos(angle) * depth,
    ]
    plane(
      material(0xeee2ce, { map: tex(id + '.jpg') }),
      ...offset(0, 0, 0.048),
      width,
      height,
      angle,
    )
    for (const [inset, t, m, d] of [
      [0.045, 0.089, dark, 0.063],
      [0.077, 0.016, wood, 0.084],
      [0.012, 0.018, gold, 0.081],
      [-0.003, 0.008, brass, 0.069],
    ]) {
      for (const s of [-1, 1]) {
        box(
          m,
          ...offset(0, s * (height / 2 + inset), d / 2),
          width + inset * 2 + t,
          t,
          d,
          angle,
        )
        box(
          m,
          ...offset(s * (width / 2 + inset), 0, d / 2),
          t,
          height + inset * 2,
          d,
          angle,
        )
      }
    }
  }
  if (![1, 6, 7].includes(index))
    picture(
      [11396, 0, 10796, 10496, 11396, 10796][index],
      -0.39,
      index === 0 ? 1.919 : 2.22,
      -3.2,
      index === 0 ? 1.8 : 1.36,
      index === 0 ? 1.075 : 0.94,
    )
  if (![3, 4, 7].includes(index))
    picture(10496, 3.3, 1.8, -0.5, 1.24, 0.87, -pi / 2)
  picture(10796, -3.3, 1.77, 2.11, 0.96, 0.68, pi / 2)
  if (index === 0) {
    place(5, -0.62, 0, 2.59, pi, 1)
    place(6, -0.79, 1.087, 2.64, pi + 0.05, 1.72)
    place(9, -0.02, 1.088, 2.6, 0, 0.9)
  } else {
    place(19, -1.3, 0, 2.7, pi)
    place(index === 3 ? 8 : 24, -1.28, 0.55, 2.67, pi)
  }
  // The leaf is a separate moving object.

  for (const x of [1.34, 2.6]) box(wood, x, 1.15, 3.13, 0.116, 2.3, 0.115)
  box(wood, 1.97, 2.32, 3.13, 1.38, 0.12, 0.115)
  for (const [mat, gs] of surfaces) {
    const mesh = new T.Mesh(mergeGeometries(gs), mat)
    mesh.castShadow = mat !== floor
    mesh.receiveShadow = true
    room.add(mesh)
  }
  return room
}

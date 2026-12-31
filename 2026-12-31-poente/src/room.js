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
]
export const sunPosition = [-10, 3.18, 7.15]
export const lampPosition = [1.23, 1.58, -2.54]
export const windowBounds = [-3.3, 0.48, 2.78, -2.52, 0.94]
const pi = Math.PI

export async function buildRoom(read, loadTexture) {
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  const pieces = await Promise.all(
    models.map(
      async (name) =>
        (await loader.parseAsync(await read(name + '.glb'), '')).scene,
    ),
  )
  const room = new T.Group()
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
  const wood = surface('wood', 0xe8af7b, 0.86, 0.42)
  const dark = wood.clone()
  dark.color.set(0x996952)
  const plaster = surface('wall', 0xfff6ec, 1, 0.45)
  const green = plaster.clone()
  green.color.set(0xabb6a0)
  const floor = surface('floor', 0xf7d5ab, 0.71, 0.7)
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
  plane(floor, 0, 0, 0, 6.6, 6.4, 0, -pi / 2, 2.45, 0.035)
  plane(plaster, 0, 3.12, 0, 6.6, 6.4, 0, pi / 2, 2)
  plane(green, 0, 1.56, -3.2, 6.6, 3.12, 0, 0, 1.65)
  plane(plaster, 0, 1.56, 3.2, 6.6, 3.12, pi, 0, 1.65)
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
      box(m, 0, y, s * (3.2 - d / 2), 6.61, t + 0.004, d)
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
  // The seating group.
  plane(
    material(0xab8773, { map: tex('rug.webp'), roughness: 1 }),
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
  place(0, -0.4, 0, -2.44, 0, 1.39)
  place(1, 2.04, 0.003, -0.57, -1.96, 0.95)
  place(2, -0.37, 0.013, -0.72, 0, 0.99)
  place(10, -0.37, 0.501, -0.72, 0.21, 0.87)
  place(3, -2.37, 0.012, -2.16, 0.35, 1.3)
  place(11, -2.46, 0, 0.58, 0.14, 1.14)
  place(4, -2.47, 0.625, 0.58, 1.2, 0.81)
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
  const inks = [
    0x84412c, 0x30423c, 0xb8864a, 0x6e261b, 0xceae7d, 0x44412b, 0x292728,
    0x995335,
  ].map((c) => material(c))
  let state = 19
  const random = () => (state = (state * 16807) % 2147483647) / 2147483647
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
        box(gold, x + w / 2, y + dy + 0.022, z + 0.103, w * 0.89, 0.005, 0.002)
      x += w + 0.003 + (random() < 0.1 ? 0.12 : 0)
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
  picture(11396, -0.39, 1.919, -3.2, 1.8, 1.075)
  picture(10496, 3.3, 1.8, -0.5, 1.24, 0.87, -pi / 2)
  picture(10796, -3.3, 1.77, 2.11, 0.96, 0.68, pi / 2)
  place(5, -0.62, 0, 2.59, pi, 1)
  place(6, -0.79, 1.087, 2.64, pi + 0.05, 1.72)
  place(9, -0.02, 1.088, 2.6, 0, 0.9)
  // Recessed door and surround.
  box(dark, 1.97, 1.128, 3.173, 1.29, 2.256, 0.05)
  for (const x of [1.34, 2.6]) box(wood, x, 1.15, 3.13, 0.116, 2.3, 0.115)
  box(wood, 1.97, 2.32, 3.13, 1.38, 0.12, 0.115)
  for (const y of [0.59, 1.66])
    for (const x of [1.724, 2.216]) {
      box(wood, x, y, 3.128, 0.404, 0.91, 0.049)
      box(dark, x, y, 3.095, 0.355, 0.848, 0.03)
    }
  add(new T.SphereGeometry(0.058, 24, 16), gold, 1.52, 1.06, 3.026)
  box(brass, 1.52, 1.03, 3.08, 0.077, 0.192, 0.064)
  for (const [mat, gs] of surfaces) {
    const mesh = new T.Mesh(mergeGeometries(gs), mat)
    mesh.castShadow = mat !== floor
    mesh.receiveShadow = true
    room.add(mesh)
  }
  return room
}

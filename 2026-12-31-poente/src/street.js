import * as T from 'three/webgpu'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import {
  homes,
  hinge,
  fenceSections,
  fenceAt,
  world,
  trees,
  poles,
  bounds,
} from './block.js'

export const plants = [
  'jacaranda_tree',
  'shrub_02',
  'fern_02',
  'flower_empodium',
]
const pi = Math.PI
const paint = (color, options = {}) =>
  new T.MeshStandardMaterial({ color, roughness: 0.8, ...options })
function batch(parent) {
  const buckets = new Map()
  function add(m, g, x, y, z, rot = 0) {
    g.rotateY(rot).translate(x, y, z)
    if (m.userData.patina) {
      const position = g.attributes.position
      const tone = []
      for (let i = 0; i < position.count; i++) {
        const height = position.getY(i),
          x = position.getX(i),
          z = position.getZ(i)
        const fade = Math.min(1, Math.max(0.32, 0.32 + height * 1.45))
        const eave = 1 - 0.42 * Math.max(0, 1 - Math.abs(3.2 - height) / 0.64)
        const c = fade * eave * (0.94 + 0.055 * Math.sin(x * 13 + z * 4))
        tone.push(c, c, c * 0.98)
      }
      g.setAttribute('color', new T.Float32BufferAttribute(tone, 3))
      m.vertexColors = true
    }
    if (!g.index)
      g.setIndex(
        Array.from({ length: g.attributes.position.count }, (_, i) => i),
      )
    if (!buckets.has(m)) buckets.set(m, [])
    buckets.get(m).push(g)
  }
  function box(m, x, y, z, w, h, d, angle = 0, tilt = 0) {
    const g = new T.BoxGeometry(w, h, d, 1, h > 1 ? 8 : 1, 1)
    const { uv, normal } = g.attributes
    const size = m.userData.span || 1.6
    for (let i = 0; i < uv.count; i++) {
      const width = normal.getX(i) ? d : w,
        height = normal.getY(i) ? d : h
      uv.setXY(
        i,
        (x + z + uv.getX(i) * width) / size,
        (y + uv.getY(i) * height) / size,
      )
    }
    add(m, g.rotateZ(tilt), x, y, z, angle)
  }
  function finish() {
    for (const [mat, geos] of buckets) {
      const obj = new T.Mesh(mergeGeometries(geos), mat)
      obj.castShadow = !mat.transparent && !mat.isMeshBasicMaterial
      obj.receiveShadow = true
      parent.add(obj)
    }
  }
  return { box, add, finish }
}
function canvasMap(w, h, draw) {
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  draw(canvas.getContext('2d'))
  const map = new T.CanvasTexture(canvas)
  map.colorSpace = T.SRGBColorSpace
  return map
}
function numberSign(number) {
  const map = canvasMap(256, 156, (ctx) => {
    ctx.fillStyle = '#183c49'
    ctx.fillRect(0, 0, 256, 156)
    ctx.strokeStyle = '#f4e7c9'
    ctx.lineWidth = 5
    ctx.strokeRect(10, 10, 236, 136)
    ctx.fillStyle = ctx.strokeStyle
    ctx.font = 'bold 122px Georgia'
    ctx.textAlign = 'center'
    ctx.fillText(number, 128, 119)
  })
  return paint(0xffffff, { map })
}

export async function street(read, texture) {
  const group = new T.Group()
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  const vegetation = await Promise.all(
    plants.map(
      async (name) =>
        (await loader.parseAsync(await read(name + '.glb'), '')).scene,
    ),
  )
  const doors = []
  const { box, add, finish } = batch(group)
  let state = 98
  const rand = () => (state = (state * 16807) % 2147483647) / 2147483647
  function pbr(file, span, color) {
    function load(suffix) {
      const t = texture('surfaces/' + file + '-' + suffix + '.webp')
      if (suffix === 'Diffuse') t.colorSpace = T.SRGBColorSpace
      t.wrapS = t.wrapT = T.RepeatWrapping
      t.anisotropy = 4
      return t
    }
    const m = paint(color, {
      map: load('Diffuse'),
      normalMap: load('nor_gl'),
      roughnessMap: load('Rough'),
      roughness: 1,
    })
    m.userData.span = span
    return m
  }
  const lawn = pbr('grass_ground', 4.1, 0xb0d28e),
    road = pbr('asphalt_02', 4.7, 0xa2a5aa)
  const pavement = pbr('concrete_pavement_02', 2.1, 0xe5dacf),
    tile = pbr('clay_roof_tiles_02', 3.4, 0xcfb9a8)
  const brick = pbr('brick_wall_005', 2.5, 0xc6ada0),
    stucco = pbr('wall', 2.7, 0xffffff)
  const oak = pbr('wood', 1.15, 0xa07043),
    white = stucco.clone(),
    doorWood = oak.clone()
  white.color.set(0xffedd4)
  doorWood.color.set(0xc48d5b)
  white.userData.patina = true
  const dark = paint(0x282320, { metalness: 0.44 }),
    metal = paint(0xe0ae5b, { roughness: 0.28, metalness: 0.62 })
  const lantern = new T.MeshBasicMaterial({
    color: new T.Color(3.7, 1.62, 0.55),
  })
  const shade = new T.MeshBasicMaterial({
    map: canvasMap(128, 128, (ctx) => {
      const g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64)
      g.addColorStop(0, '#190e05dd')
      g.addColorStop(0.5, '#190e056d')
      g.addColorStop(1, '#190e0500')
      ctx.fillStyle = g
      ctx.fillRect(0, 0, 128, 128)
    }),
    transparent: true,
    depthWrite: false,
  })
  function shadow(x, z, w, d, y = -0.073) {
    add(shade, new T.PlaneGeometry(w, d).rotateX(-pi / 2), x, y, z)
  }
  box(lawn, 7, -0.24, 10, 90, 0.32, 85)
  box(road, 7, -0.084, 10.5, 62, 0.058, 4.35)
  for (const z of [7.65, 13.35]) {
    box(pavement, 7, -0.068, z, 62, 0.101, 1.41)
    const curb = z < 10 ? 8.35 : 12.65
    for (let x = -17; x < 34; x++)
      box(white, x, -0.05, curb, 0.985, 0.11, 0.135)
  }
  // Storm drains, kerb shadows and windblown leaves.
  const iron = paint(0x473d32, { metalness: 0.34, roughness: 0.68 })
  const litter = [0xab7323, 0x846323, 0x694023, 0xe2a844].map((c) =>
    paint(c, { side: T.DoubleSide }),
  )
  let noise = 145
  const next = () => (noise = (noise * 16807) % 2147483647) / 2147483647
  for (const side of [-1, 1]) {
    const edge = 10.5 + side * 2.055
    for (const x of [-5, 4, 14, 20]) {
      const z = edge - side * 0.127
      box(dark, x, -0.053, z, 0.64, 0.011, 0.338)
      for (let i = 0; i < 14; i++)
        box(iron, x - 0.291 + i * 0.045, -0.044, z, 0.026, 0.016, 0.306)
      for (const sign of [-1, 1])
        box(iron, x, -0.041, z + sign * 0.144, 0.642, 0.016, 0.029)
    }
    for (let i = 0; i < 650; i++) {
      const x = next() * 30 - 8,
        z = edge - side * next() ** 3 * (0.4 + Math.sin(x * 2) ** 2)
      const len = 0.018 + next() * 0.052
      const leaf = new T.CircleGeometry(len, 6)
        .scale(0.45, 1, 1)
        .rotateX(-pi / 2)
      leaf.attributes.position.setY(0, 0.009)
      add(
        litter[Math.floor(next() * 4)],
        leaf,
        x,
        -0.052 + next() * 0.003,
        z,
        next() * pi,
      )
    }
  }
  // Grass at the path edges. Each blade bends along its own growth direction.
  const blades = [],
    tints = []
  for (let i = 0; i < 41000; i++) {
    const x = rand() * 34 - 10,
      z = rand() * 35 - 7
    if (z > 6.95 && z < 14.05) continue
    if (
      homes.some((h) => {
        const dx = (x - h.x) * h.side,
          dz = (z - h.z) * h.side
        return (
          (Math.abs(dx) < 3.48 && Math.abs(dz) < 3.4) ||
          (Math.abs(dx - 1.97) < 0.75 && dz > 3.18)
        )
      })
    )
      continue
    const k = rand() * 0.62 + 0.4
    for (let j = 0; j < 3; j++) {
      const a = rand() * pi * 2,
        c = Math.cos(a),
        s = Math.sin(a),
        h = 0.038 + rand() * 0.103
      blades.push(
        x - 0.011 * c,
        -0.085,
        z - 0.011 * s,
        x + 0.011 * c,
        -0.085,
        z + 0.011 * s,
        x + 0.055 * s,
        h - 0.08,
        z + 0.055 * c,
      )
      tints.push(
        0.06,
        0.073,
        0.016,
        0.065,
        0.078,
        0.015,
        k * 0.36,
        k * 0.43,
        k * 0.092,
      )
    }
  }
  const tuft = new T.BufferGeometry()
  tuft.setAttribute('position', new T.Float32BufferAttribute(blades, 3))
  tuft.setAttribute('color', new T.Float32BufferAttribute(tints, 3))
  tuft.computeVertexNormals()
  const grass = new T.Mesh(
    tuft,
    new T.MeshLambertMaterial({ vertexColors: true, side: T.DoubleSide }),
  )
  grass.receiveShadow = true
  group.add(grass)
  // A low perimeter wall marks the ends of the lane.
  for (const x of [bounds[0], bounds[2]]) {
    box(brick, x, 0.38, 10.5, 0.22, 0.93, 33.3)
    box(white, x, 0.87, 10.5, 0.29, 0.073, 33.3)
  }
  for (const z of [bounds[1], bounds[3]]) {
    box(brick, 7, 0.63, z, 30, 1.48, 0.18)
    box(white, 7, 1.39, z, 30, 0.084, 0.24)
  }
  for (const [x, z] of poles) {
    add(oak, new T.CylinderGeometry(0.08, 0.126, 6.75, 16), x, 3.35, z)
    box(oak, x, 6.12, z, 0.125, 0.135, 1.63)
    for (const d of [-0.64, 0, 0.64])
      add(dark, new T.CylinderGeometry(0.05, 0.06, 0.15, 10), x, 6.25, z + d)
    shadow(x, z, 1.55, 1, -0.015)
  }
  for (let j = 1; j < poles.length; j++)
    for (const dz of [-0.64, 0, 0.64]) {
      const [a, z] = poles[j - 1],
        b = poles[j][0]
      const path = new T.CatmullRomCurve3([
        new T.Vector3(a, 6.33, z + dz),
        new T.Vector3((a + b) * 0.5, 5.63, z + dz),
        new T.Vector3(b, 6.33, z + dz),
      ])
      add(dark, new T.TubeGeometry(path, 24, 0.013, 5), 0, 0, 0)
    }
  for (const [id, home] of homes.entries()) {
    const house = new T.Group()
    house.position.set(home.x, 0, home.z)
    house.rotation.y = home.side === 1 ? 0 : pi
    group.add(house)
    const wall = stucco.clone(),
      trim = oak.clone()
    wall.color.set(home.paint)
    trim.color.set(home.trim)
    wall.userData.patina = trim.userData.patina = true
    const { box, add, finish } = batch(house)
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
    for (const x of [-3.33, 3.33]) box(white, x, 1.57, 3.37, 0.205, 3.14, 0.105)
    for (const x of [-2.55, 0.17]) box(white, x, 1.92, 3.37, 0.106, 1.48, 0.13)
    for (const y of [1.22, 2.61]) box(white, -1.19, y, 3.38, 2.93, 0.099, 0.19)
    for (const x of [-2.93, 0.55]) {
      box(trim, x, 1.93, 3.387, 0.57, 1.39, 0.071)
      for (let j = 0; j < 19; j++)
        box(trim, x, 1.345 + j * 0.064, 3.428, 0.483, 0.041, 0.04)
    }
    box(white, -1.19, 0.548, 3.615, 3.2, 0.12, 0.455)
    box(brick, -1.19, 0.211, 3.58, 3.13, 0.58, 0.4)
    for (const x of [1.34, 2.6]) box(white, x, 1.16, 3.35, 0.119, 2.32, 0.152)
    box(white, 1.97, 2.32, 3.35, 1.38, 0.12, 0.152)
    const plaque = numberSign(home.number)
    box(trim, 1.97, 2.63, 4.38, 0.46, 0.288, 0.094)
    add(plaque, new T.PlaneGeometry(0.44, 0.268), 1.97, 2.63, 4.433)
    box(dark, 1.97, 2.713, 3.405, 0.226, 0.323, 0.17)
    box(lantern, 1.97, 2.71, 3.496, 0.163, 0.247, 0.05)
    box(dark, 1.97, 2.89, 3.45, 0.31, 0.059, 0.32)
    for (const x of [1.06, 2.88]) {
      box(trim, x, 1.34, 3.85, 0.095, 2.68, 0.095)
      box(white, x, 0.133, 3.85, 0.164, 0.3, 0.164)
      for (const y of [0.298, 2.544])
        box(white, x, y, 3.85, 0.175, 0.042, 0.175)
      box(white, x, 2.611, 3.85, 0.218, 0.094, 0.218)
    }
    box(white, 1.97, 2.686, 3.87, 2.1, 0.135, 1.11)
    box(tile, 1.97, 2.817, 3.87, 1.19, 0.114, 2.21, pi / 2, 0.126)
    // Gables, terracotta eaves, ridge cap, a vent and chimney.
    const rise = [1.14, 1.47, 1.34, 1.07][id]
    const slope = Math.atan(rise / 3.46)
    box(white, 0, 3.187, 0, 7.45, 0.122, 7.19)
    for (const sign of [-1, 1]) {
      const shape = new T.Shape()
      shape.moveTo(-3.46, 0)
      shape.lineTo(3.46, 0)
      shape.lineTo(0, rise)
      shape.closePath()
      add(
        wall,
        new T.ExtrudeGeometry(shape, { depth: 0.093, bevelEnabled: false }),
        0,
        3.23,
        sign * 3.32,
      )
      box(
        tile,
        sign * 1.92,
        3.25 + rise * 0.445,
        0,
        3.95 / Math.cos(slope),
        0.162,
        7.69,
        0,
        -sign * slope,
      )
      box(
        white,
        sign * 1.92,
        3.21 + rise * 0.445,
        3.87,
        3.98 / Math.cos(slope),
        0.18,
        0.108,
        0,
        -sign * slope,
      )
      box(
        trim,
        sign * 1.92,
        3.31 + rise * 0.445,
        3.89,
        3.98 / Math.cos(slope),
        0.06,
        0.139,
        0,
        -sign * slope,
      )
    }
    add(
      tile,
      new T.CylinderGeometry(0.133, 0.133, 7.92, 16).rotateX(pi / 2),
      0,
      3.29 + rise,
      0,
    )
    box(brick, 2.11, 3.98, -1.79, 0.57, 1.54, 0.62)
    box(white, 2.11, 4.75, -1.79, 0.72, 0.134, 0.77)
    box(trim, 0, 3.62, 3.39, 0.68, 0.436, 0.088)
    for (let i = 0; i < 5; i++)
      box(white, 0, 3.47 + i * 0.074, 3.44, 0.57, 0.033, 0.04)
    const gate = fenceAt(home)
    for (const edge of [-1, 1]) {
      const x = edge * 3.436
      box(white, x, 1.525, 2.94, 0.072, 3.08, 0.072)
      for (const y of [0.25, 1.85, 2.95])
        box(dark, x, y, 2.94, 0.089, 0.026, 0.086)
    }
    for (const [a, b] of fenceSections) {
      const count = Math.ceil((b - a) / 0.159)
      for (let i = 0; i <= count; i++) {
        const x = a + ((b - a) * i) / count
        box(white, x, 0.38, gate, 0.112, 0.93, 0.046)
        box(white, x, 0.845, gate, 0.079, 0.079, 0.046, 0, pi / 4)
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
    finish()
    const door = new T.Group()
    door.position.set(hinge.x, 0, hinge.z)
    const leaf = batch(door)
    leaf.box(oak, -0.57, 1.131, 0, 1.14, 2.255, 0.075)
    for (const side of [-1, 1]) {
      for (const y of [0.59, 1.66])
        for (const x of [-0.82, -0.32]) {
          leaf.box(doorWood, x, y, side * 0.043, 0.416, 0.912, 0.03)
          leaf.box(oak, x, y, side * 0.06, 0.357, 0.85, 0.016)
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
  finish()
  // Keep the transforms of each compressed mesh, but strip nursery spacing.
  const instances = new Map()
  function plant(species, variant, x, y, z, scale) {
    const root = vegetation[species].children[variant]
    if (!instances.has(root)) instances.set(root, [])
    const pose = new T.Object3D()
    pose.position.set(x, y, z)
    pose.rotation.y = rand() * 2 * pi
    pose.scale.set(
      scale,
      scale * (species === 0 ? 1.32 : 0.92 + 0.2 * rand()),
      scale,
    )
    pose.updateMatrix()
    instances.get(root).push(pose.matrix)
  }
  for (const [x, z, s] of trees) {
    plant(0, 0, x, -0.111, z, s)
    shadow(x, z, 4.7, 4.7)
  }
  for (const h of homes) {
    for (let i = 0; i < 8; i++) {
      const { x, z } = world(-2.53 + i * 0.38, 3.614, h)
      plant(2, i % 4, x, 0.594, z, 0.73)
      plant(3, i % 5, x, 0.602, z + 0.115 * h.side, 1.51)
    }
    for (let i = 0; i < 6; i++) {
      const { x, z } = world(i < 3 ? -3.99 : 3.96, -2.54 + 2.25 * (i % 3), h)
      plant(1, i % 4, x, -0.1, z, 0.75 + rand() * 0.47)
      shadow(x, z, 2.6, 2.6)
    }
    for (let i = 0; i < 12; i++) {
      const { x, z } = world(-4.28 + i * 0.419, fenceAt(h) - 0.51, h)
      plant(3, i % 5, x, -0.091, z, 1.54)
      if (i % 3 === 0) plant(2, i % 4, x, -0.091, z, 0.82)
    }
  }
  for (const [root, poses] of instances) {
    root.updateWorldMatrix(true, true)
    const offset = new T.Matrix4().makeTranslation(
      -root.position.x,
      0,
      -root.position.z,
    )
    root.traverse((obj) => {
      if (!obj.isMesh) return
      const material = obj.material.alphaTest
        ? new T.MeshLambertMaterial({
            map: obj.material.map,
            alphaTest: 0.29,
            side: T.DoubleSide,
          })
        : obj.material
      const mesh = new T.InstancedMesh(obj.geometry, material, poses.length)
      poses.forEach((m, i) =>
        mesh.setMatrixAt(
          i,
          m.clone().multiply(offset).multiply(obj.matrixWorld),
        ),
      )
      mesh.castShadow = mesh.receiveShadow = true
      if (mesh.material.alphaTest) {
        mesh.material.alphaTest = 0.29
        mesh.material.color.multiplyScalar(1.26)
      }
      group.add(mesh)
    })
  }
  return { group, doors }
}

import * as T from 'three/webgpu'
import {
  Fn,
  attribute,
  cameraPosition,
  float,
  hash,
  mix,
  normalLocal,
  positionGeometry,
  positionLocal,
  positionView,
  positionPrevious,
  positionWorld,
  texture,
  transformNormalToView,
  uniform,
  uv,
  varying,
  vec2,
  vec3,
} from 'three/tsl'
import { canvasMap } from './batch.js'
import { lit } from './ambient.js'

const pi = Math.PI
const block = (x, z) => Math.floor(x / 24) + ' ' + (z > 10.5)
// The wind reads two clocks. The earlier one lets the temporal filter follow
// a leaf from the previous frame.
export const clock = uniform(0)
export const clockBefore = uniform(0)

const breeze = (p, t, height, flutter) => {
  const gust = t.mul(0.63).add(p.x.mul(0.13)).add(p.z.mul(0.09)).sin()
  const calm = gust.mul(0.5).add(0.62)
  const roll = t.mul(1.27).add(p.x.mul(0.43)).add(p.y.mul(0.35)).sin()
  const turn = t.mul(1.01).add(p.z.mul(0.51)).add(p.y.mul(0.27)).cos()
  const tremble = t
    .mul(5.3)
    .add(p.dot(vec3(3.1, 4.7, 2.3)))
    .sin()
  return vec3(roll.mul(0.9).add(0.35), tremble.mul(0.16), turn.mul(0.6))
    .mul(calm)
    .mul(height)
    .add(vec3(0.5, 0.7, 0.4).mul(tremble).mul(flutter).mul(calm))
}
function sway(height, flutter) {
  return Fn(() => {
    const p = positionLocal.toVar()
    positionPrevious.assign(p.add(breeze(p, clockBefore, height(p), flutter)))
    return p.add(breeze(p, clock, height(p), flutter))
  })()
}

// Bend the normal of a card by the relief of its picture. The normals of a
// crown follow its volume, so both sides of a card keep the same one.
function relief(detail, normal) {
  return Fn(() => {
    const n = varying(normal).normalize().toVar()
    const q0 = positionView.dFdx(),
      q1 = positionView.dFdy(),
      s0 = uv().dFdx(),
      s1 = uv().dFdy()
    const a = q1.cross(n),
      b = n.cross(q0)
    const t = a.mul(s0.x).add(b.mul(s1.x)).toVar(),
      u = a.mul(s0.y).add(b.mul(s1.y)).toVar()
    const size = t.dot(t).max(u.dot(u)).max(1e-12).inverseSqrt()
    return n
      .add(t.mul(size).mul(detail.x))
      .add(u.mul(size).mul(detail.y))
      .normalize()
  })()
}
// The slope of a picture, taking bright parts as high.
function slope(map, strength) {
  const step = 1 / 160
  const level = (x, y) =>
    texture(map, uv().add(vec2(x, y))).rgb.dot(vec3(0.3, 0.5, 0.2))
  return vec2(
    level(-step, 0).sub(level(step, 0)),
    level(0, -step).sub(level(0, step)),
  ).mul(strength)
}

// Light passes through a leaf and takes its colour from it.
export function foliage(map, options = {}) {
  const {
    tint = [1, 1, 1],
    glow = 0.5,
    cut = 0.3,
    height = (p) => p.y.max(0).mul(0.009),
    flutter = 0.006,
    normal = transformNormalToView(normalLocal),
    scan = null,
    bump = null,
    roughness = 0.62,
  } = options
  const m = new T.MeshSSSNodeMaterial({ side: T.DoubleSide, roughness })
  const leaf = texture(map, uv())
  const color = leaf.rgb.mul(attribute('color', 'vec3')).mul(vec3(...tint))
  m.colorNode = color
  m.emissiveNode = color.mul(0.024)
  m.opacityNode = leaf.a
  m.alphaTest = cut
  m.specularIntensity = 0.22
  lit(m)
  const detail = scan?.normalMap
    ? texture(scan.normalMap, uv()).xy.mul(2).sub(1).mul(1.3)
    : bump
      ? slope(map, bump)
      : vec2(0)
  m.normalNode = relief(detail, normal)
  if (scan?.roughnessMap)
    m.roughnessNode = texture(scan.roughnessMap, uv()).g.mul(0.9)
  m.thicknessColorNode = color.mul(vec3(1.45, 1.5, 0.5)).mul(glow)
  m.thicknessDistortionNode = float(0.25)
  m.thicknessAmbientNode = float(0.14)
  m.thicknessAttenuationNode = float(1)
  m.thicknessPowerNode = float(5)
  m.thicknessScaleNode = float(1.5)
  m.positionNode = sway(height, flutter)
  return m
}

function geometry({ position, normal, uv, color, index }) {
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.Float32BufferAttribute(position, 3))
  g.setAttribute('normal', new T.Float32BufferAttribute(normal, 3))
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2))
  g.setAttribute('color', new T.Float32BufferAttribute(color, 3))
  g.setIndex(index)
  return g
}
const empty = () => ({ position: [], normal: [], uv: [], color: [], index: [] })

// The scan has three leaves on one card. Cut them apart: u, v, width, height,
// and whether the stem is on the right.
const leaves = [
  [0.16, 0.0, 0.84, 0.47, false],
  [0.0, 0.3, 0.42, 0.42, false],
  [0.23, 0.56, 0.77, 0.44, true],
]

// Rebuild the crown from the positions of the cards in the model. Each leaf
// points outwards and droops. Its normal follows the volume of the crown, and
// its colour darkens towards the trunk.
function crown(mesh, options, random) {
  const { density, size, bare, flowers: clusters = 0, bunch = 1 } = options
  mesh.geometry.computeBoundingBox()
  const source = mesh.geometry.attributes.position
  const centre = new T.Vector3(),
    spots = []
  const v = new T.Vector3()
  for (let i = 0; i + 3 < source.count; i += 4) {
    const spot = new T.Vector3()
    for (let k = 0; k < 4; k++)
      spot.add(
        v.fromBufferAttribute(source, i + k).applyMatrix4(mesh.matrixWorld),
      )
    spot.multiplyScalar(0.25)
    if (spot.y < bare) continue
    spots.push(spot)
    centre.add(spot)
  }
  centre.divideScalar(spots.length)
  const box = new T.Box3().setFromPoints(spots)
  const radius = box.getSize(new T.Vector3()).multiplyScalar(0.5)
  const out = empty(),
    flowers = empty()
  const axis = new T.Vector3(),
    side = new T.Vector3(),
    face = new T.Vector3(),
    dome = new T.Vector3(),
    at = new T.Vector3()
  const spread = (s) => (random() + random() + random() - 1.5) * s
  function card(
    target,
    o,
    along,
    across,
    length,
    width,
    n,
    [u, v, w, h, flip],
    c,
  ) {
    const base = target.position.length / 3
    for (const [s, t] of [
      [0, -0.5],
      [0, 0.5],
      [1, -0.5],
      [1, 0.5],
    ]) {
      target.position.push(
        o.x + along.x * s * length + across.x * t * width,
        o.y + along.y * s * length + across.y * t * width - s * length * 0.1,
        o.z + along.z * s * length + across.z * t * width,
      )
      target.normal.push(n.x, n.y, n.z)
      target.uv.push(u + (flip ? 1 - s : s) * w, v + (t + 0.5) * h)
      const k = 0.82 + s * 0.24
      target.color.push(c[0] * k, c[1] * k, c[2] * k)
    }
    target.index.push(base, base + 1, base + 2, base + 2, base + 1, base + 3)
  }
  const depthOf = (spot) =>
    Math.min(1, dome.copy(spot).sub(centre).divide(radius).length())
  // Draw the outside first. It hides most of the cards behind it.
  spots.sort((a, b) => depthOf(b) - depthOf(a))
  for (const spot of spots) {
    const depth = depthOf(spot)
    dome.normalize()
    const count = Math.floor(density) + (random() < density % 1 ? 1 : 0)
    for (let k = 0; k < count; k++) {
      at.copy(spot)
      at.x += spread(1.9)
      // Keep the lowest leaves above the ceilings that the crown reaches.
      at.y = Math.max(at.y + spread(1.25), bare + 1)
      at.z += spread(1.9)
      axis
        .set(spread(1.3), spread(0.7) - 0.14, spread(1.3))
        .addScaledVector(dome, 0.75)
        .normalize()
      side.set(spread(1), spread(1), spread(1)).cross(axis).normalize()
      face.crossVectors(axis, side)
      if (face.dot(dome) < 0) face.negate()
      face.multiplyScalar(0.95).addScaledVector(dome, 0.55)
      face.y += 0.12
      face.normalize()
      const shade = 0.7 + 0.3 * depth ** 2
      const warm = random()
      const tone = shade * (0.82 + random() * 0.42)
      const leaf = leaves[Math.floor(random() * 3)]
      const length = size * (0.75 + random() * 0.5)
      card(out, at, axis, side, length, length * 0.58, face, leaf, [
        tone * (0.86 + warm * 0.34),
        tone * (1 + warm * 0.08),
        tone * (0.78 + warm * 0.1),
      ])
    }
    // Panicles of flowers stand at the tips of the branches.
    if (depth > 0.6 && dome.y > -0.75)
      for (let k = 0; k < clusters; k++) {
        at.copy(spot).addScaledVector(dome, 0.9)
        at.x += spread(2.2)
        at.y += spread(1.3)
        at.z += spread(2.2)
        axis.copy(dome).multiplyScalar(0.7)
        axis.x += spread(0.9)
        axis.y += 0.35 + spread(0.6)
        axis.z += spread(0.9)
        axis.normalize()
        for (let turn = 0; turn < 2; turn++) {
          face.set(spread(1.3), spread(1.3), spread(1.3))
          face.addScaledVector(dome, 0.6).normalize()
          side.set(spread(1), spread(1), spread(1)).cross(axis).normalize()
          const length = (0.65 + random() * 0.52) * bunch
          const tone = (0.72 + random() * 0.4) * (0.75 + 0.25 * depth)
          card(
            flowers,
            at,
            axis,
            side,
            length,
            length * 0.82,
            face,
            [0, 0, 1, 1, false],
            [tone, tone, tone],
          )
        }
      }
  }
  return { leaves: geometry(out), flowers: geometry(flowers) }
}

// A loose panicle of trumpet-shaped jacaranda flowers, with its stem at the left.
function panicle() {
  let seed = 31
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  return canvasMap(512, 512, (ctx) => {
    ctx.strokeStyle = '#5b5436'
    ctx.lineWidth = 3
    const bells = []
    for (let i = 0; i < 150; i++) {
      const t = 0.1 + 0.86 * random()
      const open = Math.sin(Math.min(1, t * 1.25) * pi) * 0.4 + 0.06
      const y = 256 + (random() * 2 - 1) * open * 512
      const x = t * 490
      ctx.beginPath()
      ctx.moveTo(x - 60, 256)
      ctx.lineTo(x, y)
      ctx.stroke()
      bells.push([x, y])
    }
    ctx.fillStyle = '#5b5436'
    ctx.fillRect(0, 252, 430, 7)
    for (const [x, y] of bells) {
      const size = 12 + random() * 12
      ctx.save()
      ctx.translate(x, y)
      ctx.rotate(random() * 2 * pi)
      const hue = 248 + random() * 20,
        light = 44 + 30 * random() ** 1.3
      const g = ctx.createLinearGradient(-size, 0, size, 0)
      g.addColorStop(0, `hsl(${hue - 8} 24% ${light - 20}%)`)
      g.addColorStop(1, `hsl(${hue + 6} 33% ${light + 7}%)`)
      ctx.fillStyle = g
      ctx.beginPath()
      ctx.ellipse(-size * 0.3, 0, size, size * 0.36, 0, 0, 2 * pi)
      ctx.fill()
      for (let k = 0; k < 5; k++) {
        ctx.beginPath()
        const a = (k / 5) * 2 * pi
        ctx.ellipse(
          size * 0.62 + Math.cos(a) * size * 0.25,
          Math.sin(a) * size * 0.42,
          size * 0.34,
          size * 0.27,
          a,
          0,
          2 * pi,
        )
        ctx.fill()
      }
      ctx.restore()
    }
  })
}

// Two levels of detail share one list of trees. The nearest trees use the
// dense crown.
export function forest(source, trees, backdrop, random) {
  const group = new T.Group()
  source.updateWorldMatrix(true, true)
  const root = source.children[0]
  const origin = new T.Matrix4().makeTranslation(
    -root.position.x - 0.35,
    0,
    -root.position.z,
  )
  const wood = [],
    crowns = []
  let leafMap, sparse
  root.traverse((mesh) => {
    if (!mesh.isMesh) return
    if (!mesh.material.name.includes('leaves')) {
      wood.push(mesh)
      return
    }
    leafMap = mesh.material.map
    leafMap.anisotropy = 4
    const look = (far) =>
      foliage(leafMap, {
        tint: [0.52, 0.73, 0.46],
        glow: 0.8,
        cut: far ? 0.4 : 0.32,
        scan: mesh.material,
      })
    const cluster = panicle()
    const bloom = foliage(cluster, {
      tint: [1, 0.95, 1.05],
      cut: 0.35,
      bump: 1.6,
    })
    bloom.userData.bloom = true
    bloom.thicknessColorNode = texture(cluster, uv()).rgb.mul(
      vec3(1.05, 0.75, 1.1),
    )
    // A jacaranda in full bloom has few leaves.
    for (const far of [false, true])
      for (const flowers of [0, far ? 4 : 6]) {
        const density = (far ? 2.2 : 6.4) * (flowers ? 0.5 : 1)
        const g = crown(
          mesh,
          {
            density,
            size: far ? 1.75 : 1.08,
            bare: 8.6,
            flowers,
            bunch: far ? 1.2 : 1,
          },
          random,
        )
        crowns.push({ ...g, look: look(far), bloom })
      }
    sparse = crown(
      mesh,
      { density: 0.9, size: 3.1, bare: 4, flowers: 2 },
      random,
    )
  })
  const stand = ([x, z, s, bloom, y = -0.1]) => {
    const pose = new T.Object3D()
    pose.position.set(x, y, z)
    pose.rotation.y = random() * 2 * pi
    pose.scale.set(s, s * 1.3, s)
    pose.updateMatrix()
    return { matrix: pose.matrix.multiply(origin), x, z, bloom }
  }
  const poses = trees.map(stand)
  // Instances that stay in place, so the camera can leave them out.
  const place = (geometry, material, some, local) => {
    if (!some.length) return
    const mesh = new T.InstancedMesh(geometry, material, some.length)
    some.forEach((p, i) =>
      mesh.setMatrixAt(i, local ? p.matrix.clone().multiply(local) : p.matrix),
    )
    mesh.castShadow = mesh.receiveShadow = true
    group.add(mesh)
    return mesh
  }
  for (const part of wood) {
    const material = lit(new T.MeshStandardNodeMaterial())
    material.copy(part.material)
    material.color.setScalar(1.35)
    material.positionNode = sway((p) => p.y.max(0).mul(0.009), 0)
    for (const name of new Set(poses.map((p) => block(p.x, p.z))))
      place(
        part.geometry,
        material,
        poses.filter((p) => block(p.x, p.z) === name),
        part.matrixWorld,
      )
  }
  // Trees in the distance have a trunk and a sparse crown. They stay in place,
  // and each side of the town can leave the picture as a whole.
  const trunk = wood.find((part) => part.material.name.includes('trunk'))
  const sides = new Map()
  for (const spot of backdrop) {
    const [x, z] = spot
    const side =
      x < -34 ? 'w' + Math.floor(z / 60) : x > 84 ? 'e' : z < 0 ? 'n' : 's'
    if (!sides.has(side)) sides.set(side, [])
    sides.get(side).push(stand(spot))
  }
  for (const list of sides.values()) {
    place(trunk.geometry, trunk.material, list, trunk.matrixWorld)
    place(sparse.leaves, crowns[2].look, list)
    place(
      sparse.flowers,
      crowns[2].bloom,
      list.filter((p) => p.bloom > 0.5),
    )
  }
  // A whole row used to share a draw call, including every crown behind
  // the camera. Keep each tree in place so both eye and shadow can cull it.
  const sets = []
  crowns.forEach((c, level) => {
    const some = poses.filter((p) => Number(p.bloom > 0.5) === level % 2)
    const add = (g, m) => {
      for (const p of some) {
        const mesh = place(g, m, [p])
        mesh.computeBoundingSphere()
        mesh.boundingSphere.radius += 0.5 // allow for the wind
        sets.push({ p, mesh, far: level >= 2 })
      }
    }
    add(c.leaves, c.look)
    if (c.flowers.index.count) add(c.flowers, c.bloom)
  })
  let last = null
  function update(x, z) {
    if (last && Math.hypot(x - last[0], z - last[1]) < 4) return false
    last = [x, z]
    let changed = false
    for (const { p, mesh, far } of sets) {
      const distant = Math.hypot(p.x - x, p.z - z) >= 23
      const visible = distant === far
      if (mesh.visible !== visible) changed = true
      mesh.visible = visible
    }
    return changed
  }
  return { group, update }
}

// Scanned shrubs, ferns and flowers, instanced by mesh and by stretch of the
// town, so that the camera and the distance can leave most of them out.
export function undergrowth(species, placements) {
  const group = new T.Group()
  const instances = new Map()
  for (const [kind, variant, x, y, z, turn, scale, stretch] of placements) {
    const root = species[kind].children[variant % species[kind].children.length]
    const key = root.uuid + block(x, z)
    if (!instances.has(key)) instances.set(key, { root, poses: [] })
    const pose = new T.Object3D()
    pose.position.set(x, y, z)
    pose.rotation.y = turn
    pose.scale.set(scale, scale * stretch, scale)
    pose.updateMatrix()
    instances.get(key).poses.push(pose.matrix)
  }
  const looks = new Map()
  for (const { root, poses } of instances.values()) {
    root.updateWorldMatrix(true, true)
    const offset = new T.Matrix4().makeTranslation(
      -root.position.x,
      0,
      -root.position.z,
    )
    root.traverse((part) => {
      if (!part.isMesh) return
      const g = part.geometry
      if (!g.attributes.color)
        g.setAttribute(
          'color',
          new T.BufferAttribute(
            new Float32Array(g.attributes.position.count * 3).fill(1),
            3,
          ),
        )
      if (!looks.has(part.material))
        looks.set(
          part.material,
          foliage(part.material.map, {
            tint: [1.6, 1.62, 1.3],
            glow: 0.4,
            height: (p) => p.y.max(0).mul(0.012),
            flutter: 0.003,
            normal: transformNormalToView(
              normalLocal.add(vec3(0, 0.6, 0)).normalize(),
            ),
          }),
        )
      const mesh = new T.InstancedMesh(
        g,
        looks.get(part.material),
        poses.length,
      )
      poses.forEach((m, i) =>
        mesh.setMatrixAt(
          i,
          m.clone().multiply(offset).multiply(part.matrixWorld),
        ),
      )
      mesh.castShadow = mesh.receiveShadow = true
      mesh.computeBoundingSphere()
      mesh.userData.skip = true
      group.add(mesh)
    })
  }
  return {
    group,
    update(x, z) {
      for (const mesh of group.children) {
        const { center, radius } = mesh.boundingSphere
        mesh.visible = Math.hypot(center.x - x, center.z - z) < radius + 34
      }
    },
  }
}

// Scatter only on the lawns. Each cell shares the blade geometry and has
// its own roots and bounds, so bare pavement costs no grass vertices.
export function meadow(lawn, region, coarse) {
  const reach = 8.5,
    density = coarse ? 69 : 145,
    blades = 6
  const out = empty()
  let seed = 5
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  for (let b = 0; b < blades; b++) {
    const a = (b / blades) * 2 * pi + random() * 1.4,
      lean = 0.11 + random() * 0.47,
      height = 0.65 + random() * 0.35,
      x0 = (random() - 0.5) * 1.1,
      z0 = (random() - 0.5) * 1.1
    const base = out.position.length / 3
    const tone = 0.8 + random() * 0.4
    for (const [t, w] of [
      [0, 1],
      [0, -1],
      [0.5, 0.82],
      [0.5, -0.82],
      [1, 0],
    ]) {
      const bend = lean * t * t
      out.position.push(
        x0 + Math.cos(a) * bend - Math.sin(a) * w * 0.037,
        height * t * (1 - lean * 0.25 * t),
        z0 + Math.sin(a) * bend + Math.cos(a) * w * 0.037,
      )
      out.normal.push(Math.cos(a) * 0.45, 0.85, Math.sin(a) * 0.45)
      out.uv.push(w, t)
      out.color.push(tone, tone, tone)
    }
    out.index.push(
      base,
      base + 1,
      base + 2,
      base + 2,
      base + 1,
      base + 3,
      base + 2,
      base + 3,
      base + 4,
    )
  }
  const m = new T.MeshSSSNodeMaterial({ side: T.DoubleSide, roughness: 0.55 })
  m.specularIntensity = 0.25
  lit(m)
  const tuft = varying(vec3(), 'tuft')
  const bladeNormal = varying(vec3(), 'bladeNormal')
  m.positionNode = Fn(() => {
    const root = attribute('root', 'vec3')
    const spot = root.xy
    const id = root.z
    const d = spot.sub(cameraPosition.xz).length()
    const fade = d.smoothstep(reach * 0.65, reach * 0.98).oneMinus()
    const size = hash(id.add(3001)).mul(0.18).add(0.135)
    const patch = spot.x
      .mul(0.9)
      .sin()
      .mul(spot.y.mul(0.7).cos())
      .mul(0.34)
      .add(1)
    const grow = size.mul(patch).mul(fade)
    // Blades in tall patches reach higher without spreading over the path.
    const spread = grow.min(0.225).mul(0.78)
    const turn = hash(id.add(517)).mul(2 * pi)
    const c = turn.cos(),
      s = turn.sin(),
      g = positionGeometry
    const p = vec3(
      spot.x.add(g.x.mul(c).sub(g.z.mul(s)).mul(spread)),
      g.y.mul(grow).add(spot.x.step(40.5).mix(-0.095, 0.008)),
      spot.y.add(g.x.mul(s).add(g.z.mul(c)).mul(spread)),
    ).toVar()
    // The light follows the same rotation as the tuft.
    const n = normalLocal
    bladeNormal.assign(
      transformNormalToView(
        vec3(
          n.x.mul(c).sub(n.z.mul(s)),
          n.y.add(0.48),
          n.x.mul(s).add(n.z.mul(c)),
        ),
      ),
    )
    tuft.assign(vec3(hash(id.add(77)), g.y, patch))
    const bend = g.y.mul(g.y).mul(grow).mul(0.1)
    positionPrevious.assign(p.add(breeze(p, clockBefore, bend, 0)))
    return p.add(breeze(p, clock, bend, 0))
  })()
  const dry = tuft.x.smoothstep(0.81, 1).mul(0.78)
  const fresh = mix(vec3(0.105, 0.22, 0.046), vec3(0.31, 0.41, 0.105), tuft.x)
  const color = mix(fresh, vec3(0.47, 0.385, 0.17), dry)
    .mul(tuft.y.mul(1.09).add(0.3))
    .mul(tuft.z)
    .mul(attribute('color', 'vec3'))
  m.colorNode = color
  m.normalNode = bladeNormal.normalize()
  m.thicknessColorNode = color.mul(vec3(1.5, 1.45, 0.45)).mul(0.6)
  m.thicknessDistortionNode = float(0.2)
  m.thicknessAmbientNode = float(0.3)
  m.thicknessAttenuationNode = float(1)
  m.thicknessPowerNode = float(4)
  m.thicknessScaleNode = float(1.6)
  const base = geometry(out)
  const { width, height, data } = lawn.image
  const dx = region.w / width,
    dz = region.d / height
  const cell = 4
  const cells = new Map()
  const rate = density * dx * dz
  for (let j = 0; j < height; j++) {
    for (let i = 0; i < width; i++) {
      if (!data[j * width + i]) continue
      const x = region.x + i * dx,
        z = region.z + j * dz
      const key = Math.floor(x / cell) + ' ' + Math.floor(z / cell)
      if (!cells.has(key)) cells.set(key, [])
      const roots = cells.get(key)
      for (let n = Math.floor(rate + random()); n > 0; n--)
        roots.push(
          x + random() * dx,
          z + random() * dz,
          Math.floor(random() * 1e7),
        )
    }
  }
  const group = new T.Group()
  for (const roots of cells.values()) {
    if (!roots.length) continue
    const g = new T.InstancedBufferGeometry()
    g.setIndex(base.index)
    for (const [name, attr] of Object.entries(base.attributes))
      g.setAttribute(name, attr)
    g.setAttribute(
      'root',
      new T.InstancedBufferAttribute(new Float32Array(roots), 3),
    )
    g.instanceCount = roots.length / 3
    const mesh = new T.Mesh(g, m)
    const x = (Math.floor(roots[0] / cell) + 0.5) * cell
    const z = (Math.floor(roots[1] / cell) + 0.5) * cell
    g.boundingSphere = new T.Sphere(
      new T.Vector3(x, 0, z),
      cell * Math.SQRT1_2 + 0.5,
    )
    mesh.receiveShadow = true
    mesh.userData.skip = true
    group.add(mesh)
  }
  return {
    group,
    update(x, z) {
      for (const mesh of group.children) {
        const { center, radius } = mesh.geometry.boundingSphere
        mesh.visible = Math.hypot(center.x - x, center.z - z) < reach + radius
      }
    },
  }
}

// Petals and dry leaves on the ground, thickest under each tree in bloom.
export function litter(spots) {
  const petal = new T.CircleGeometry(1, 5).scale(0.55, 1, 1).rotateX(-pi / 2)
  petal.attributes.position.setY(0, 0.28)
  petal.computeVertexNormals()
  const m = lit(
    new T.MeshStandardNodeMaterial({ side: T.DoubleSide, roughness: 0.75 }),
  )
  const mesh = new T.InstancedMesh(petal, m, spots.length)
  const pose = new T.Object3D(),
    tone = new T.Color()
  spots.forEach(([x, y, z, size, turn, color], i) => {
    pose.position.set(x, y, z)
    pose.rotation.set((turn % 0.5) - 0.25, turn, (turn % 0.37) - 0.18)
    pose.scale.setScalar(size)
    pose.updateMatrix()
    mesh.setMatrixAt(i, pose.matrix)
    mesh.setColorAt(i, tone.set(color))
  })
  mesh.receiveShadow = true
  mesh.frustumCulled = false
  mesh.userData.skip = true
  return mesh
}

import * as T from 'three/webgpu'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { lit } from './ambient.js'

const pi = Math.PI
export const paint = (color, options = {}) =>
  lit(new T.MeshStandardNodeMaterial({ color, roughness: 0.8, ...options }))

export function canvasMap(w, h, draw) {
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  draw(canvas.getContext('2d'), w, h)
  const map = new T.CanvasTexture(canvas)
  map.colorSpace = T.SRGBColorSpace
  map.anisotropy = 8
  return map
}

// Collect small parts by material and merge them into one mesh for each.
export function batch(parent, name = '') {
  const buckets = new Map()
  function add(m, g, x = 0, y = 0, z = 0, rot = 0, tone = 1) {
    g.rotateY(rot).translate(x, y, z)
    for (const key of Object.keys(g.attributes))
      if (!['position', 'normal', 'uv', 'color'].includes(key))
        g.deleteAttribute(key)
    if (m.vertexColors && !g.attributes.color)
      g.setAttribute(
        'color',
        new T.BufferAttribute(
          new Float32Array(g.attributes.position.count * 3).fill(tone),
          3,
        ),
      )
    if (!g.index)
      g.setIndex(
        Array.from({ length: g.attributes.position.count }, (_, i) => i),
      )
    if (!buckets.has(m)) buckets.set(m, [])
    buckets.get(m).push(g)
  }
  function box(m, x, y, z, w, h, d, angle = 0, tilt = 0, tone = 1) {
    const g = new T.BoxGeometry(w, h, d)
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
    add(m, g.rotateZ(tilt), x, y, z, angle, tone)
  }
  function cylinder(m, x, y, z, top, bottom, h, sides = 20, tone = 1) {
    const g = new T.CylinderGeometry(top, bottom, h, sides)
    const size = m.userData.span || 1.6
    const { uv } = g.attributes
    for (let i = 0; i < uv.count; i++)
      uv.setXY(
        i,
        (uv.getX(i) * bottom * 2 * pi) / size,
        (y + uv.getY(i) * h) / size,
      )
    add(m, g, x, y, z, 0, tone)
  }
  // Turn a profile of [radius, height] pairs around the vertical axis.
  function lathe(m, x, y, z, profile, sides = 20, tone = 1) {
    const points = profile.map(([r, h]) => new T.Vector2(r, h))
    add(m, new T.LatheGeometry(points, sides), x, y, z, 0, tone)
  }
  function finish() {
    for (const [mat, geos] of buckets) {
      const obj = new T.Mesh(mergeGeometries(geos), mat)
      obj.castShadow = !mat.transparent && !mat.isMeshBasicMaterial
      obj.receiveShadow = true
      obj.name = name
      parent.add(obj)
    }
    buckets.clear()
  }
  return { box, add, cylinder, lathe, finish }
}

// One slope of clay tiles. Each course overlaps the one below it, and the
// tiles differ a little in place and colour as they do on an old roof.
// The slope descends along +X from the ridge at the origin.
export function tileSlope(run, length, angle, random) {
  const pitch = 0.205,
    course = 0.345,
    size = 0.43,
    arc = 5
  const columns = Math.round(length / pitch),
    rows = Math.ceil(run / course)
  const position = [],
    normal = [],
    uv = [],
    color = [],
    index = []
  const cos = Math.cos(angle),
    sin = Math.sin(angle)
  for (let c = 0; c < columns; c++) {
    const wander = (random() - 0.5) * 0.02
    for (let r = 0; r < rows; r++) {
      const z = (c + 0.5) * (length / columns) - length / 2 + wander
      const s0 = Math.min(r * course, run - size + 0.1) + random() * 0.018
      const lift = 0.012 + random() * 0.012
      const skew = (random() - 0.5) * 0.024
      const old = random()
      const shade = 0.66 + random() * 0.5 - (old < 0.12 ? 0.3 : 0)
      const tint = [
        shade,
        shade * (0.95 + old * 0.09),
        shade * (0.9 + old * 0.18),
      ]
      const u0 = random(),
        v0 = random()
      const base = position.length / 3
      for (let end = 0; end < 2; end++)
        for (let k = 0; k <= arc; k++) {
          const a = (k / arc) * pi
          const radius = end ? 0.101 : 0.086
          const s = s0 + end * size
          const height = Math.sin(a) * radius * 0.8 + lift + end * 0.028
          position.push(
            s * cos + height * sin,
            -s * sin + height * cos,
            z - Math.cos(a) * radius + end * skew,
          )
          normal.push(Math.sin(a) * sin, Math.sin(a) * cos, -Math.cos(a))
          uv.push(u0 + (k / arc) * 0.07, v0 + end * 0.13)
          const grime = end ? 1 : 0.55
          color.push(tint[0] * grime, tint[1] * grime, tint[2] * grime)
        }
      for (let k = 0; k < arc; k++) {
        const a = base + k,
          b = a + arc + 1
        index.push(a, a + 1, b, b, a + 1, b + 1)
      }
      // The open lower edge shows the dark hollow under the tile.
      if (r === rows - 1) {
        const centre = position.length / 3
        for (let k = 0; k <= arc; k++) {
          const from = (base + arc + 1 + k) * 3
          position.push(position[from], position[from + 1], position[from + 2])
          normal.push(cos, -sin, 0)
          uv.push(u0, v0)
          color.push(0.1, 0.085, 0.07)
        }
        for (let k = 1; k < arc; k++)
          index.push(centre, centre + k + 1, centre + k)
      }
    }
  }
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.Float32BufferAttribute(position, 3))
  g.setAttribute('normal', new T.Float32BufferAttribute(normal, 3))
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2))
  g.setAttribute('color', new T.Float32BufferAttribute(color, 3))
  g.setIndex(index)
  return g
}

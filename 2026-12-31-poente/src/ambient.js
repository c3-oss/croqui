import * as T from 'three/webgpu'
import {
  float,
  mix,
  normalWorld,
  pmremTexture,
  positionWorld,
  reflectVector,
  roughness,
  texture3D,
  vec3,
} from 'three/tsl'

// Light that arrives from the sky and from sunlit surfaces, measured at points
// of a grid over the town. The layers are closer together near the ground.
export const grid = {
  x: -36,
  z: -18,
  step: 0.75,
  size: [160, 76, 8],
  low: 0.12,
  rise: 1.2,
}
// The brightest value that the file can hold.
export const ceiling = 4

// The file has four blocks. The first holds the mean light and the open share
// of the sky. The others say how the light of each colour leans along X, Y, Z.
export function createAmbient(data, environment, open) {
  const [nx, nz, ny] = grid.size
  const bytes = nx * nz * ny * 4
  if (data.byteLength !== bytes * 4) throw Error('Invalid ambient data')
  const mean = new Uint8Array(data, 0, bytes)
  const maps = [0, 1, 2, 3].map((i) => {
    const t = new T.Data3DTexture(
      new Uint8Array(data, i * bytes, bytes),
      nx,
      nz,
      ny,
    )
    t.minFilter = t.magFilter = T.LinearFilter
    t.needsUpdate = true
    return t
  })
  // Read a little in front of the surface, outside the wall behind it.
  const at = (normal) => {
    const p = positionWorld.add(normal.mul(0.5))
    const layer = p.y.sub(grid.low).div(grid.rise).max(0).add(1).log2().mul(2)
    return vec3(
      p.x.sub(grid.x).div(grid.step).add(0.5).div(nx),
      p.z.sub(grid.z).div(grid.step).add(0.5).div(nz),
      layer.add(0.5).div(ny),
    )
  }
  // Nothing outside the grid closes the sky.
  const inside = (uvw) => {
    const edge = uvw.xy.sub(0.5).abs()
    return edge.x.max(edge.y).smoothstep(0.47, 0.5).oneMinus()
  }
  class TownLight extends T.LightingNode {
    static get type() {
      return 'TownLight'
    }
    setup(builder) {
      const uvw = at(normalWorld).toVar()
      const [first, x, y, z] = maps.map((map) => texture3D(map, uvw).level(0))
      const lean = (v) => v.rgb.mul(4).sub(2)
      const light = first.rgb.pow(2).mul(ceiling)
      const near = light.mul(
        lean(x)
          .mul(normalWorld.x)
          .add(lean(y).mul(normalWorld.y))
          .add(lean(z).mul(normalWorld.z))
          .add(1)
          .max(0.06),
      )
      const free = vec3(...open[0]).add(
        vec3(...open[1])
          .mul(normalWorld.x)
          .add(vec3(...open[2]).mul(normalWorld.y))
          .add(vec3(...open[3]).mul(normalWorld.z)),
      )
      const here = inside(uvw)
      // The eye gets used to the blue of the shade, and so does the film.
      const shade = mix(free.max(0), near, here).toVar()
      const level = shade.dot(vec3(0.3, 0.55, 0.15))
      builder.context.irradiance.addAssign(mix(vec3(level), shade, 0.62))
      const sky = mix(float(1), first.a, here)
      builder.context.radiance.addAssign(
        pmremTexture(environment, reflectVector, roughness).rgb.mul(
          sky.mul(1.25).min(1),
        ),
      )
    }
  }
  // The mean light around a point, for the exposure of the camera.
  function meter(px, py, pz) {
    const i = Math.round((px - grid.x) / grid.step),
      j = Math.round((pz - grid.z) / grid.step),
      k = Math.round(
        2 * Math.log2(Math.max(0, (py - grid.low) / grid.rise) + 1),
      )
    if (i < 0 || j < 0 || i >= nx || j >= nz) return 1
    const at = ((Math.min(k, ny - 1) * nz + j) * nx + i) * 4
    const [r, g, b] = [0, 1, 2].map((c) => (mean[at + c] / 255) ** 2 * ceiling)
    return 0.3 * r + 0.55 * g + 0.15 * b
  }
  return { light: new TownLight(), meter }
}

let light = null
export const setAmbient = (node) => (light = node)
// Use the grid in place of the plain environment.
export function lit(material) {
  material.setupEnvironment = () => light
  return material
}

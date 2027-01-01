import * as T from 'three/webgpu'
import {
  Fn,
  cameraPosition,
  equirectUV,
  float,
  frontFacing,
  materialColor,
  materialRoughness,
  mix,
  normalWorld,
  positionWorld,
  reflectVector,
  texture,
  uniform,
  uv,
  vec2,
  vec3,
} from 'three/tsl'
import { paint } from './batch.js'
import { lit } from './ambient.js'

// The materials outdoors. Each one repeats a scan, and a second, much larger
// sample of the same image hides the repetition.
export function createMaterials(load) {
  function map(file, suffix, color) {
    const t = load('surfaces/' + file + '-' + suffix + '.webp')
    if (color) t.colorSpace = T.SRGBColorSpace
    t.wrapS = t.wrapT = T.RepeatWrapping
    t.anisotropy = 12
    return t
  }
  const grime = map('wall', 'Rough')
  function pbr(file, span, color, options = {}) {
    const m = paint(color, {
      map: map(file, 'Diffuse', true),
      normalMap: map(file, 'nor_gl'),
      roughnessMap: map(file, 'Rough'),
      roughness: 1,
      vertexColors: true,
      ...options,
    })
    m.userData.span = span
    return m
  }
  // Uneven tone over a few metres, read from the plaster scan.
  const broad = (p, scale) =>
    texture(grime, p.mul(scale)).r.add(
      texture(grime, p.mul(scale * 3.7).add(0.37)).r.mul(0.5),
    )
  function ground(file, span, color, { vary = 0.5, worn = 0 } = {}) {
    const m = pbr(file, span, color)
    const tone = broad(positionWorld.xz, 0.043).sub(0.95).mul(vary).add(1)
    const far = texture(m.map, positionWorld.xz.mul(0.19 / span).yx).rgb
    const level = far
      .dot(vec3(0.3, 0.5, 0.2))
      .div(0.16)
      .clamp(0.6, 1.5)
    m.colorNode = materialColor.mul(tone).mul(mix(float(1), level, 0.35))
    m.roughnessNode = materialRoughness
      .mul(tone.oneMinus().mul(worn).add(1))
      .clamp(0.12, 1)
    return m
  }
  function road() {
    const m = ground('asphalt_02', 4.7, 0xd0bca1, { vary: 0.55, worn: 0.8 })
    const p = positionWorld
    const grit = broad(p.xz, 0.39).sub(0.95)
    const edge = p.z.sub(10.5).abs().add(grit.mul(0.48))
    const dust = edge.smoothstep(1.58, 2.22)
    // Tyres polish the aggregate, with a slight drift along the street.
    const drift = p.x.mul(0.29).sin().mul(0.11)
    const track = edge
      .sub(drift)
      .sub(0.77)
      .abs()
      .smoothstep(0.1, 0.48)
      .oneMinus()
    m.colorNode = m.colorNode
      .mul(track.mul(-0.19).add(1))
      .add(vec3(0.074, 0.048, 0.027).mul(dust))
    m.roughnessNode = m.roughnessNode
      .mul(track.mul(-0.27).add(1))
      .add(dust.mul(0.12))
      .min(1)
    return m
  }
  // Painted plaster: splashes near the ground, streaks below sills and eaves.
  function wall(color, { height = 3.2 } = {}) {
    const m = pbr('wall', 2.7, color)
    m.normalScale.set(0.55, 0.55)
    m.userData.coat = 0.42
    const p = positionWorld
    const along = p.x.add(p.z)
    const cloud = broad(vec2(along, p.y), 0.11)
    const streak = texture(grime, vec2(along.mul(0.83), p.y.mul(0.045))).r
    const foot = p.y.add(cloud.sub(0.95).mul(1.14)).smoothstep(-0.12, 0.94)
    const salt = cloud.mul(0.45).add(streak.mul(0.6)).smoothstep(0.72, 0.98)
    const leach = p.y.smoothstep(0, 1.08).oneMinus().mul(salt)
    const eave = p.y
      .smoothstep(height - 1.5, height)
      .mul(streak.smoothstep(0.42, 0.78))
    const faded = mix(
      vec3(1),
      vec3(1.07, 1.05, 1.01),
      cloud.sub(0.7).clamp(0, 1),
    )
    // The scan is darker than limewash. Keep its stains and lift the paint.
    const coat = mix(
      vec3(0.42, 0.405, 0.37),
      texture(m.map, uv()).rgb.mul(1.7),
      0.5,
    )
    m.colorNode = uniform(m.color)
      .mul(coat)
      .mul(faded)
      .mul(cloud.sub(0.95).mul(0.47).add(1))
      .mul(mix(vec3(1), vec3(0.48, 0.52, 0.38), leach))
      .mul(mix(vec3(0.46, 0.38, 0.29), vec3(1), foot))
      .mul(mix(vec3(1), vec3(0.58, 0.52, 0.44), eave.mul(0.93)))
    return m
  }
  function wood(color, options) {
    return pbr('wood', 1.15, color, options)
  }
  function plain(color, options) {
    return paint(color, { vertexColors: true, ...options })
  }
  // Old window glass reflects the sky and bends the reflection a little.
  function glass(sky) {
    const m = new T.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      side: T.DoubleSide,
      fog: false,
    })
    const ripple = vec3(
      positionWorld.y.mul(7).add(positionWorld.x.mul(3)).sin(),
      positionWorld.x.add(positionWorld.z).mul(6).sin(),
      positionWorld.y.mul(4).cos(),
    ).mul(0.012)
    const ray = reflectVector.add(ripple).normalize()
    const view = cameraPosition.sub(positionWorld).normalize()
    const fresnel = view
      .dot(normalWorld)
      .abs()
      .oneMinus()
      .pow(5)
      .mul(0.92)
      .add(0.08)
    // From inside, the glass reflects a dim room.
    const outside = frontFacing.select(1, 0)
    m.colorNode = mix(
      vec3(0.07, 0.05, 0.035),
      texture(sky, equirectUV(ray)).level(1.5).rgb.min(9),
      outside,
    )
    const rim = uv().sub(0.5).abs()
    const haze = rim.x
      .max(rim.y)
      .smoothstep(0.36, 0.5)
      .mul(texture(grime, uv()).r)
    m.opacityNode = fresnel.add(outside.mul(0.05)).add(haze.mul(0.13)).min(1)
    return m
  }
  const picket = wood(0xede6d5)
  const grain = texture(picket.map, uv().yx).rgb
  const damp = positionWorld.y
    .add(broad(positionWorld.xz, 0.54).mul(0.2))
    .smoothstep(0.12, 0.49)
  picket.colorNode = mix(
    grain,
    vec3(0.61, 0.57, 0.48),
    damp.mul(0.52).add(0.24),
  )
  picket.normalScale.set(0.38, 0.38)
  picket.userData.coat = 0.45
  return {
    picket,
    pbr,
    wall,
    wood,
    plain,
    glass,
    lawn: ground('grass_ground', 3.3, 0xc3d68f, { vary: 0.6 }),
    asphalt: road(),
    pavement: ground('concrete_pavement_02', 2.1, 0xd9cfc4, { vary: 0.5 }),
    mosaic: ground('calcada', 3.1, 0xffffff, { vary: 0.35 }),
    setts: ground('paralelepipedo', 2.15, 0xffffff, { vary: 0.4, worn: 0.6 }),
    checker: ground('ladrilho', 0.84, 0xffffff, { vary: 0.3 }),
    tile: pbr('clay_roof_tiles_02', 3.4, 0xffd9c0),
    brick: pbr('brick_wall_005', 2.5, 0xe0c6b8),
    white: wall(0xf6ecdc),
    stone: wall(0xa79c8c, { height: 99 }),
    oak: wood(0xb98a60),
    iron: plain(0x22201d, { metalness: 0.55, roughness: 0.52 }),
    brass: plain(0xe0ae5b, { metalness: 0.75, roughness: 0.3 }),
    dark: plain(0x171412, { roughness: 0.95 }),
  }
}

// A pleated curtain behind the glass of houses that stay closed. Some rooms
// behind them already have the light on.
export function curtain(warm) {
  const m = lit(
    new T.MeshStandardNodeMaterial({ roughness: 1, side: T.DoubleSide }),
  )
  const fold = uv().x.mul(61).add(uv().y.mul(2).sin()).sin().mul(0.2).add(0.8)
  m.colorNode = vec3(0.55, 0.5, 0.42).mul(fold)
  m.emissiveNode = Fn(() => {
    const up = uv().y.smoothstep(-0.2, 1.1)
    return vec3(1, 0.52, 0.2).mul(fold.pow(2)).mul(up).mul(warm)
  })()
  return m
}

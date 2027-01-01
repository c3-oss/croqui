import * as T from 'three/webgpu'
import {
  Fn,
  If,
  Loop,
  float,
  vec3,
  vec4,
  uniform,
  uv,
  screenUV,
  cameraPosition,
  cameraWorldMatrix,
  cameraProjectionMatrixInverse,
  getViewPosition,
  reflectVector,
  positionWorld,
  roughness,
  metalness,
  diffuseColor,
  mix,
  normalWorld,
  pmremTexture,
  hash,
  instanceIndex,
  time,
  varying,
} from 'three/tsl'
import { lampPosition } from './block.js'

// Follow the reflected ray to the walls of the room. It can find either window,
// with the sky behind it, or the lamp. The normal and the roughness of the
// material decide how sharp each of them looks on leather, varnish or brass.
export function roomReflection(local, basis, environment, lamp) {
  return Fn(() => {
    const ray = reflectVector.mul(basis).toVar()
    const soft = roughness.pow(2)
    const sky = pmremTexture(environment, reflectVector, roughness).rgb
    const pane = (t, across, up, halfWidth, halfHeight) => {
      const blur = soft.mul(t).mul(0.7).add(0.02)
      const edge = across.abs().sub(halfWidth).max(up.abs().sub(halfHeight))
      return edge
        .smoothstep(blur.negate(), blur)
        .oneMinus()
        .mul(t.smoothstep(0, 0.17))
    }
    const t = local.x.add(3.3).div(ray.x.negate().max(0.01))
    const a = local.add(ray.mul(t))
    const blinds = a.y.smoothstep(2.05, 2.3).mul(0.6).oneMinus()
    const garden = pane(t, a.z.add(0.79), a.y.sub(1.63), 1.3, 1.1)
      .mul(ray.x.negate().smoothstep(0.02, 0.2))
      .mul(blinds)
    const s = float(3.2).sub(local.z).div(ray.z.max(0.01))
    const b = local.add(ray.mul(s))
    const front = pane(s, b.x.add(1.19), b.y.sub(1.92), 1.33, 0.66).mul(
      ray.z.smoothstep(0.02, 0.2),
    )
    const toLamp = vec3(...lampPosition).sub(local)
    const along = toLamp.dot(ray).max(0)
    const miss = toLamp.sub(ray.mul(along)).length()
    const spread = soft.mul(along).mul(0.9).add(0.04)
    const bulb = miss
      .smoothstep(0.26, spread.mul(1.6).add(0.3))
      .oneMinus()
      .mul(float(0.3).div(spread.add(0.3)).pow(2))
    const walls = vec3(0.15, 0.125, 0.1).mul(ray.y.mul(0.35).add(0.75))
    const light = walls
      .mul(garden.max(front).oneMinus())
      .add(sky.mul(garden.max(front)))
      .add(vec3(4.2, 2.1, 0.75).mul(bulb).mul(lamp))
    const view = cameraPosition.sub(positionWorld).normalize()
    const graze = view.dot(normalWorld).abs().oneMinus().pow(5)
    const base = mix(vec3(0.04), diffuseColor.rgb, metalness)
    const gloss = roughness.oneMinus().max(0.04)
    return light.mul(base.add(gloss.sub(base).max(0).mul(graze)))
  })()
}

// How much of the sun that enters by the garden window reaches a point.
function beam(p) {
  const hit = p.add(vec3(-1, 0.318, 0.715).mul(p.x.add(3.3)))
  // The uprights and the slats break the sunbeam in the same places as
  // the garden window. Soften the gaps farther from the glass.
  const frame = hit.z.add(1.37).abs().min(hit.z.add(0.21).abs())
  const penumbra = p.x.add(3.3).max(0).mul(0.013).add(0.018)
  const clear = frame.smoothstep(0.014, penumbra.add(0.04))
  const upper = hit.y.smoothstep(2.15, 2.23)
  const slats = hit.y
    .sub(2.735)
    .mul((2 * Math.PI) / 0.059)
    .cos()
    .mul(-0.29)
    .add(0.56)
  const edge = hit.z
    .add(0.79)
    .abs()
    .sub(1.22)
    .max(hit.y.sub(1.63).abs().sub(1.12))
  return edge
    .smoothstep(-0.17, 0.13)
    .oneMinus()
    .mul(clear)
    .mul(mix(1, slats, upper))
    .mul(p.x.smoothstep(-3.3, -3.06))
    .mul(p.x.smoothstep(1.9, 3.3).oneMinus())
}

// Integrate sunlit air from the eye to the visible surface, limiting the
// volume to the garden window. Jitter hides the boundaries between samples.
export function shafts(depth, origin, jitter, inside) {
  return Fn(() => {
    const view = getViewPosition(screenUV, depth, cameraProjectionMatrixInverse)
    const dir = cameraWorldMatrix.mul(vec4(view, 0)).xyz
    const step = dir.normalize().mul(dir.length().min(8).div(18))
    const air = float(0).toVar()
    If(inside.greaterThan(0), () => {
      Loop(18, ({ i }) => {
        const p = cameraPosition.sub(origin).add(step.mul(float(i).add(jitter)))
        air.addAssign(beam(p))
      })
    })
    const glare = dir
      .normalize()
      .dot(vec3(-0.785, 0.25, 0.56))
      .max(0)
      .pow(4)
    return vec3(1, 0.687, 0.337)
      .mul(air)
      .mul(step.length())
      .mul(glare.mul(0.108).add(0.03))
  })()
}

// Dust that drifts through the same light. It shows only inside the beam.
export function dust(origin) {
  const m = new T.SpriteNodeMaterial({
    transparent: true,
    depthWrite: false,
    blending: T.AdditiveBlending,
    fog: false,
  })
  const id = float(instanceIndex)
  const roll = (k) => hash(id.add(k))
  const box = vec3(5.2, 2.7, 5.4)
  const drift = vec3(
    roll(11).sub(0.5).mul(0.03),
    roll(23).mul(-0.012).sub(0.004),
    roll(37).sub(0.5).mul(0.03),
  ).mul(time)
  const wander = vec3(
    time.mul(0.31).add(roll(41).mul(6.3)).sin(),
    time.mul(0.23).add(roll(43).mul(6.3)).sin(),
    time.mul(0.27).add(roll(47).mul(6.3)).cos(),
  ).mul(0.05)
  const local = vec3(roll(1), roll(2), roll(3))
    .mul(box)
    .add(drift)
    .mod(box)
    .add(vec3(-3.25, 0.15, -2.9))
    .add(wander)
  m.positionNode = local.add(origin)
  m.scaleNode = roll(5).pow(3).mul(0.0042).add(0.0016)
  const light = varying(beam(local))
  const twinkle = time.mul(roll(61).add(0.5)).add(roll(67).mul(6.3)).sin()
  m.colorNode = vec3(1, 0.72, 0.4)
    .mul(light)
    .mul(twinkle.mul(0.4).add(0.6))
    .mul(3.4)
  m.opacityNode = uv().sub(0.5).length().smoothstep(0.2, 0.5).oneMinus()
  const motes = new T.Sprite(m)
  motes.count = 900
  motes.frustumCulled = false
  return motes
}

export function television(group, scene) {
  const geometry = new T.PlaneGeometry(0.582, 0.441, 36, 28)
  const p = geometry.attributes.position
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i),
      y = p.getY(i)
    p.setZ(i, 0.014 * (1 - (x / 0.292) ** 2) + 0.01 * (1 - (y / 0.222) ** 2))
  }
  const canvas = document.createElement('canvas')
  canvas.width = 480
  canvas.height = 360
  const ctx = canvas.getContext('2d')
  const bars = [
    '#eee9dc',
    '#e6d041',
    '#6ed3cd',
    '#60bc5d',
    '#c35ab5',
    '#cb553f',
    '#344da0',
    '#1b191b',
  ]
  bars.forEach((c, i) => {
    ctx.fillStyle = c
    ctx.fillRect(i * 60, 0, 60, 360)
  })
  ctx.fillStyle = '#151414'
  ctx.fillRect(0, 252, 480, 60)
  ctx.fillStyle = '#edeae6'
  ctx.textAlign = 'center'
  ctx.font = 'bold 32px monospace'
  ctx.fillText('CANAL  06', 240, 293)
  for (let i = 0; i < 360; i += 3) {
    ctx.fillStyle = '#24151977'
    ctx.fillRect(0, i, 480, 1)
  }
  const map = new T.CanvasTexture(canvas)
  map.colorSpace = T.SRGBColorSpace
  const crt = new T.Mesh(
    geometry,
    new T.MeshBasicMaterial({ map, color: new T.Color(1.65, 1.79, 2) }),
  )
  crt.position.set(-0.8, 1.505, 2.438)
  crt.rotation.y = Math.PI + 0.05
  const spill = new T.PointLight(0xabdaff, 1.32, 2.85)
  group.add(crt)
  // Hiding the room must not change the scene's light list and recompile
  // all outdoor shaders. The screen still controls the intensity.
  spill.position.set(-0.79, 1.53, 2.14)
  group.localToWorld(spill.position)
  scene.add(spill)
  return (on) => {
    crt.visible = on
    spill.intensity = on ? 1.32 : 0
  }
}

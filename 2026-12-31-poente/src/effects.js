import * as T from 'three/webgpu'
import {
  Fn,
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
  normalWorld,
} from 'three/tsl'

// Soft-edged window in the reflection ray. Use the perturbed material normal
// and roughness, so leather, varnish and brass have different highlights.
export function windowReflection(local, side) {
  const ray = reflectVector.mul(vec3(side, 1, side))
  const t = local.x.add(3.3).div(ray.x.negate().max(0.01))
  const hit = local.add(ray.mul(t))
  const blur = roughness.pow(2).mul(t).mul(0.68).add(0.025)
  const distance = hit.z
    .add(0.79)
    .abs()
    .sub(1.64)
    .max(hit.y.sub(1.61).abs().sub(1.09))
  const panel = t
    .smoothstep(0, 0.17)
    .mul(distance.smoothstep(blur.negate(), blur).oneMinus())
  const grazing = cameraPosition
    .sub(positionWorld)
    .normalize()
    .dot(normalWorld)
    .abs()
    .oneMinus()
    .pow(4)
  return vec3(0.89, 0.93, 1)
    .mul(panel)
    .mul(ray.x.negate().smoothstep(0.02, 0.22))
    .mul(roughness.mul(0.91).oneMinus().pow(2))
    .mul(grazing.mul(0.35).add(0.076))
}

// Integrate sunlit air from the eye to the visible surface, limiting the
// volume to the garden window. Jitter hides the boundaries between samples.
export function shafts(depth, origin, jitter) {
  return Fn(() => {
    const view = getViewPosition(screenUV, depth, cameraProjectionMatrixInverse)
    const dir = cameraWorldMatrix.mul(vec4(view, 0)).xyz
    const step = dir.normalize().mul(dir.length().min(8).div(18))
    const air = float(0).toVar()
    Loop(18, ({ i }) => {
      const p = cameraPosition.sub(origin).add(step.mul(float(i).add(jitter)))
      const hit = p.add(vec3(-1, 0.318, 0.715).mul(p.x.add(3.3)))
      const edge = hit.z
        .add(0.79)
        .abs()
        .sub(1.13)
        .max(hit.y.sub(1.41).abs().sub(0.89))
      const weight = edge.smoothstep(-0.17, 0.13).oneMinus()
      air.addAssign(
        weight
          .mul(p.x.smoothstep(-3.3, -3.06))
          .mul(p.x.smoothstep(1.9, 3.3).oneMinus()),
      )
    })
    const glare = dir
      .normalize()
      .dot(vec3(-0.785, 0.25, 0.56))
      .max(0)
      .pow(4)
    return vec3(1, 0.687, 0.337)
      .mul(air)
      .mul(step.length())
      .mul(glare.mul(0.083).add(0.021))
  })()
}

export function television(group) {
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
  spill.position.set(-0.79, 1.53, 2.14)
  group.add(crt, spill)
  return (on) => {
    crt.visible = on
    spill.intensity = on ? 1.32 : 0
  }
}

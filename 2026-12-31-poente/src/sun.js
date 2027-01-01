import * as T from 'three/webgpu'
import { Fn, float, mix, positionWorld, shadow, uniform } from 'three/tsl'

const up = new T.Vector3(0, 1, 0)
// Shadow maps centred on the visitor. The first one covers a room at less than
// a centimetre per texel. The last one covers the whole neighbourhood and is
// drawn once. The others are drawn again only after enough movement.
const levels = [
  { span: 7.4, size: 2048, slack: 1.1, normalBias: 0.008, radius: 2.6 },
  { span: 25, size: 2048, slack: 5, normalBias: 0.03, radius: 1.6 },
  { span: 96, size: 4096, slack: Infinity, normalBias: 0.08, radius: 1 },
]

export class SunShadow extends T.ShadowBaseNode {
  static get type() {
    return 'SunShadow'
  }
  constructor(light, centre) {
    super(light)
    this.wide = centre
    this.parts = levels.map((level) => {
      const lamp = new T.Object3D()
      lamp.target = new T.Object3D()
      lamp.castShadow = true
      const s = (lamp.shadow = light.shadow.clone())
      s.mapSize.set(level.size, level.size)
      s.normalBias = level.normalBias
      s.radius = level.radius
      s.autoUpdate = false
      s.needsUpdate = true
      Object.assign(s.camera, {
        left: -level.span,
        right: level.span,
        top: level.span,
        bottom: -level.span,
        near: 1,
        far: 320,
      })
      s.camera.updateProjectionMatrix()
      return {
        ...level,
        lamp,
        node: shadow(lamp, s),
        centre: uniform(new T.Vector3(1e6, 0, 0)),
      }
    })
    this.axis = new T.Matrix4().lookAt(
      light.position,
      light.target.position,
      up,
    )
    this.back = this.axis.clone().invert()
    this.right = uniform(new T.Vector3().setFromMatrixColumn(this.axis, 0))
    this.above = uniform(new T.Vector3().setFromMatrixColumn(this.axis, 1))
    light.parent.add(...this.parts.flatMap((p) => [p.lamp, p.lamp.target]))
  }
  // Follow the visitor in whole texels so that edges do not shimmer.
  follow(point, force, doorMoved) {
    for (const part of this.parts) {
      const wide = part.slack === Infinity
      const goal = wide ? this.wide : point
      const moved = part.centre.value.distanceTo(goal)
      // A swinging door needs a fresh close shadow. Refresh the street
      // cascade once it comes to rest.
      const refresh = (force && !wide) || (doorMoved && part === this.parts[0])
      if (moved <= (wide ? 0 : part.slack) && !refresh) continue
      const texel = (2 * part.span) / part.size
      const p = goal.clone().applyMatrix4(this.back)
      p.x = Math.round(p.x / texel) * texel
      p.y = Math.round(p.y / texel) * texel
      p.applyMatrix4(this.axis)
      part.centre.value.copy(wide ? goal : p)
      part.lamp.target.position.copy(p)
      part.lamp.position
        .setFromMatrixColumn(this.axis, 2)
        .multiplyScalar(160)
        .add(p)
      part.lamp.updateMatrixWorld()
      part.lamp.target.updateMatrixWorld()
      part.lamp.shadow.needsUpdate = true
    }
  }
  setup() {
    return Fn((builder) => {
      this.setupShadowPosition(builder)
      const lit = float(1).toVar()
      for (const part of [...this.parts].reverse()) {
        const d = positionWorld.sub(part.centre)
        const edge = d.dot(this.right).abs().max(d.dot(this.above).abs())
        const inside = edge.smoothstep(part.span * 0.84, part.span * 0.97)
        lit.assign(mix(part.node, lit, inside))
      }
      return lit
    })()
  }
}

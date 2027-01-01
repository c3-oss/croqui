import * as T from 'three/webgpu'
import {
  Fn,
  equirectDirection,
  equirectUV,
  float,
  fog,
  mix,
  mx_noise_float,
  normalWorldGeometry,
  positionWorld,
  cameraPosition,
  texture,
  vec2,
  vec3,
  vec4,
} from 'three/tsl'
import { sky } from 'three/addons/objects/SkyMesh.js'
import { sunPosition } from './block.js'

export const sunDirection = new T.Vector3(...sunPosition).normalize()
const sun = vec3(...sunDirection.toArray())
const towardSun = sun.xz.normalize()

// Roundoff on the solar meridian can put the cosine outside [-1, 1].
// A negative base in pow then draws a bright line across the sky.
function sunFacing(direction) {
  const horizontal = direction.xz
  const length = horizontal.length().max(1e-6)
  return horizontal.dot(towardSun).div(length).mul(0.5).add(0.5).saturate()
}

// Ridges as a sum of waves around the horizon. Whole frequencies close the circle.
function ridge(azimuth, base, waves) {
  let h = float(base)
  for (const [frequency, height, phase] of waves)
    h = h.add(azimuth.mul(frequency).add(phase).sin().mul(height))
  return h
}
const serra = (azimuth) => [
  ridge(azimuth, 0.082, [
    [3, 0.021, 0.4],
    [7, 0.013, 2.1],
    [13, 0.0065, 4.4],
    [29, 0.0024, 1.1],
    [67, 0.0009, 0.3],
  ]),
  ridge(azimuth, 0.05, [
    [4, 0.014, 3.3],
    [9, 0.0085, 0.2],
    [19, 0.0042, 5.1],
    [43, 0.0015, 2.2],
    [101, 0.0006, 2.9],
  ]),
  ridge(azimuth, 0.022, [
    [5, 0.0085, 1.2],
    [14, 0.0045, 2.6],
    [37, 0.0021, 0.7],
    [89, 0.0009, 3.9],
    [211, 0.0006, 1.7],
  ]),
]

// The colour of the air between the eye and the horizon.
export const haze = Fn(([direction]) => {
  const facing = sunFacing(direction)
  return mix(vec3(0.3, 0.33, 0.38), vec3(0.98, 0.57, 0.27), facing.pow(3))
})

// The mountains that close the view. Each ridge fades into the haze behind it.
function mountains(direction, air) {
  const azimuth = direction.z.atan(direction.x)
  // The noise does not close the circle. Its seam lies behind the chapel.
  const turn = direction.z.atan(direction.x.negate())
  const facing = sunFacing(direction).oneMinus()
  const light = mix(
    vec3(0.035, 0.047, 0.03),
    vec3(0.27, 0.21, 0.085),
    facing.pow(1.5),
  )
  // Against the sun the slopes are plain silhouettes.
  const relief = facing.mul(0.85).add(0.15)
  let color = air
  serra(azimuth).forEach((height, i) => {
    const veil = [0.74, 0.46, 0.15][i]
    // Spurs run down each slope, and trees roughen its outline.
    const canopy = mx_noise_float(
      vec2(turn.mul([210, 300, 420][i]), direction.y.mul([330, 520, 760][i])),
    )
    const edge = direction.y
      .sub(height)
      .sub(canopy.mul([0.0005, 0.0012, 0.0034][i]))
    const spur = mx_noise_float(
      vec2(
        turn.mul([19, 24, 31][i]).add(edge.mul([46, 58, 70][i])),
        edge.mul([30, 38, 44][i]),
      ),
    )
    const wood = spur.mul(1.3).add(canopy.mul(0.8)).mul(relief).add(1).max(0.12)
    const mist = edge
      .negate()
      .div(0.05)
      .clamp(0, 1)
      .mul(0.15)
      .add(veil)
      .add(
        spur
          .mul([0.04, 0.05, 0.05][i])
          .add(canopy.mul([0.01, 0.02, 0.04][i]))
          .mul(relief),
      )
    color = mix(
      mix(light.mul(wood), haze(direction), mist.min(1)),
      color,
      edge.smoothstep(-0.0007, 0.0007),
    )
  })
  return color
}

function atmosphere(direction) {
  const air = sky(direction)
  air.sunPosition.value.copy(sunDirection)
  air.rayleigh.value = 1.9
  air.mieCoefficient.value = 0.0105
  air.mieDirectionalG.value = 0.79
  air.showSunDisc.value = 0
  air.cloudCoverage.value = 0.43
  air.cloudDensity.value = 0.42
  air.cloudScale.value = 0.00031
  air.cloudElevation.value = 0.45
  air.cloudSpeed.value = 0
  // Late light: gold around the sun, rose opposite it, and a deeper zenith.
  const facing = sunFacing(direction)
  const low = direction.y
    .max(0)
    .mul(mix(-4.6, -2.7, facing))
    .exp()
  const warm = mix(vec3(1.02, 0.84, 0.82), vec3(1.3, 0.72, 0.36), facing)
  const color = air.rgb
    .mul(1.5)
    .mul(
      mix(
        vec3(0.86, 0.93, 1.02),
        warm,
        low.mul(0.85).add(facing.pow(8).mul(0.15)),
      ),
    )
  return color.div(
    color
      .dot(vec3(0.3, 0.5, 0.2))
      .div(1.7)
      .add(1),
  )
}

// Draw the sky once. The background, reflections, fog and ambient light read it.
export function createSky(renderer, scene) {
  const bake = (width, color) => {
    const target = new T.RenderTarget(width, width / 2, {
      type: T.HalfFloatType,
      depthBuffer: false,
      generateMipmaps: true,
      minFilter: T.LinearMipmapLinearFilter,
      wrapS: T.RepeatWrapping,
    })
    const quad = new T.QuadMesh(new T.NodeMaterial())
    quad.material.fragmentNode = vec4(color.min(24), 1)
    renderer.setRenderTarget(target)
    quad.render(renderer)
    quad.material.dispose()
    return target
  }
  const { toneMapping } = renderer
  renderer.toneMapping = T.NoToneMapping
  const around = equirectDirection()
  const air = bake(3072, atmosphere(around))
  const target = bake(
    1024,
    mountains(
      around,
      texture(air.texture, equirectUV(around)).level(1).rgb,
    ).mul(vec3(1.1, 1, 0.86)),
  )
  renderer.setRenderTarget(null)
  renderer.toneMapping = toneMapping

  target.texture.mapping = T.EquirectangularReflectionMapping
  const pmrem = new T.PMREMGenerator(renderer)
  const environment = pmrem.fromEquirectangular(target.texture).texture
  scene.environment = environment

  const direction = normalWorldGeometry.normalize()
  const clouds = texture(air.texture, equirectUV(direction)).level(0).rgb
  const disc = direction.dot(sun)
  const glow = vec3(1, 0.62, 0.27).mul(
    disc.max(0).pow(700).mul(3.4).add(disc.max(0).pow(38).mul(0.5)),
  )
  const sphere = disc.smoothstep(0.99992, 0.99995).mul(vec3(46, 27, 10))
  // A camera-centred mesh gives the velocity pass the same translation as
  // the eye. Only rotation should move a point on the horizon.
  const material = new T.MeshBasicNodeMaterial({
    side: T.BackSide,
    fog: false,
    depthWrite: false,
  })
  material.colorNode = vec4(
    mountains(direction, clouds.add(glow).add(sphere)),
    1,
  )
  const dome = new T.Mesh(new T.SphereGeometry(550, 32, 32), material)
  scene.add(dome)
  const ray = positionWorld.sub(cameraPosition)
  const distance = ray.length()
  // Haze gathers in the valley and thins out above the roofs.
  const density = positionWorld.y.mul(-0.045).exp().clamp(0.35, 1.5).mul(0.0027)
  const veil = distance.sub(4).max(0).mul(density).negate().exp().oneMinus()
  scene.fogNode = fog(haze(ray.div(distance)), veil.mul(0.97))
  return { environment, panorama: target, dome }
}

import * as T from 'three/webgpu'
import { bloom } from 'three/addons/tsl/display/BloomNode.js'
import {
  uv,
  positionWorld,
  cameraPosition,
  attribute,
  diffuseColor,
  uniform,
  vec3,
  vec4,
  pass,
  screenUV,
  hash,
  screenCoordinate,
} from 'three/tsl'
import { buildRoom, sunPosition } from './room.js'

export async function createView(canvas) {
  const renderer = new T.WebGPURenderer({
    canvas,
    antialias: true,
    powerPreference: 'high-performance',
  })
  await renderer.init()
  canvas.dataset.backend = renderer.backend.isWebGPUBackend
    ? 'WebGPU'
    : 'WebGL 2'
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.18
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFShadowMap
  const scene = new T.Scene()
  const camera = new T.PerspectiveCamera(62, 1, 0.028, 65)
  const tl = new T.TextureLoader(),
    images = []
  function texture(path) {
    let t
    images.push(
      new Promise((resolve, reject) => {
        t = tl.load('./' + path, resolve, undefined, reject)
      }),
    )
    return t
  }
  async function read(file) {
    const res = await fetch('./' + file)
    if (!res.ok) throw Error(file)
    return res.arrayBuffer()
  }
  const park = texture('surfaces/park.jpg')
  park.mapping = T.EquirectangularReflectionMapping
  park.colorSpace = T.SRGBColorSpace
  scene.background = park
  scene.backgroundIntensity = 4
  scene.backgroundRotation.y = 1.4
  const [room, data] = await Promise.all([
    buildRoom(read, texture),
    read('light.bin'),
  ])
  await Promise.all(images)
  scene.add(room)
  const lamp = uniform(1)
  let offset = 0
  for (const mesh of room.children) {
    const { geometry, material } = mesh
    const size = geometry.attributes.position.count * 4
    geometry.setAttribute(
      'baked',
      new T.BufferAttribute(new Uint8Array(data, offset, size), 4, true),
    )
    offset += size
    const node = new T.MeshStandardNodeMaterial()
    node.copy(material)
    const light = attribute('baked', 'vec4').pow(2).mul(4)
    const lit = light.rgb.add(vec3(1, 0.492, 0.155).mul(light.a).mul(lamp))
    node.emissiveNode = diffuseColor.rgb.mul(lit.mul(1.07))
    if (material.name === 'lamp') {
      const pleat = uv()
        .x.mul(72 * Math.PI * 2)
        .cos()
        .mul(0.19)
        .add(0.81)
      const glow = uv().y.sub(0.48).mul(2).pow(2).mul(-0.48).add(1)
      node.emissiveNode = node.emissiveNode
        .mul(0.5)
        .add(vec3(2.7, 1.15, 0.32).mul(lamp).mul(glow).mul(pleat))
    }
    if (material.name === 'linen') {
      const folds = uv()
        .x.mul(42)
        .add(uv().x.mul(8).add(uv().y.mul(4)).sin().mul(0.3))
      node.emissiveNode = vec3(1, 0.78, 0.53).mul(
        folds.cos().mul(0.36).add(0.77),
      )
      node.colorNode = vec3(0.08, 0.057, 0.035)
    }
    if (!mesh.castShadow) {
      // Approximate the wide, soft window glint across the floor finish.
      const eye = cameraPosition
      const ray = positionWorld.sub(eye).mul(vec3(1, -1, 1))
      const atWindow = positionWorld.add(
        ray.mul(positionWorld.x.add(3.3).div(ray.x.negate().max(0.01))),
      )
      const sheen = atWindow.z
        .add(0.79)
        .abs()
        .smoothstep(1.25, 2.65)
        .oneMinus()
        .mul(atWindow.y.smoothstep(0.16, 0.7))
        .mul(atWindow.y.smoothstep(2.25, 3.3).oneMinus())
      node.emissiveNode = node.emissiveNode.add(
        vec3(0.095, 0.093, 0.081).mul(sheen),
      )
    }
    mesh.material = node
  }
  if (offset !== data.byteLength) throw Error('Invalid light data')
  const sun = new T.DirectionalLight(0xffd899, 11)
  sun.position.fromArray(sunPosition)
  sun.castShadow = true
  Object.assign(sun.shadow.camera, {
    left: -4.7,
    right: 4.7,
    top: 5,
    bottom: -3,
    near: 4,
    far: 20,
  })
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.normalBias = 0.009
  sun.shadow.bias = -0.00013
  sun.shadow.radius = 4.8
  sun.shadow.autoUpdate = false
  sun.shadow.needsUpdate = true
  scene.add(sun)
  // Extend the roof beyond the interior seam to stop sunlight leaking over the cornice.
  const roof = new T.Mesh(
    new T.BoxGeometry(6.88, 0.15, 6.65),
    new T.MeshBasicMaterial(),
  )
  roof.position.y = 3.205
  roof.castShadow = true
  scene.add(roof)
  scene.add(new T.HemisphereLight(0xfff3e7, 0xc2977a, 0.22))
  const pipeline = new T.RenderPipeline(renderer)
  const beauty = pass(scene, camera)
  const color = beauty.getTextureNode()
  const vignette = screenUV.sub(0.5).length().pow(2).mul(-0.72).add(1.04)
  const grain = hash(screenCoordinate.x.add(screenCoordinate.y.mul(16384)))
    .sub(0.5)
    .mul(0.019)
  const glow = bloom(color, 0.18, 0.55, 0.98)
  pipeline.outputNode = vec4(
    color.rgb.add(glow.rgb).mul(vignette).mul(grain.add(1)).add(0.004),
    1,
  )
  function resize() {
    const w = innerWidth,
      h = innerHeight
    camera.aspect = w / h
    camera.fov = w < h ? 78 : 61
    camera.updateProjectionMatrix()
    renderer.setPixelRatio(
      Math.min(devicePixelRatio, 1.7, Math.sqrt(2500000 / (w * h))),
    )
    renderer.setSize(w, h, false)
  }
  resize()
  window.addEventListener('resize', resize)
  return {
    camera,
    lamp,
    draw: () => pipeline.render(),
    ready: () => renderer.backend.device?.queue.onSubmittedWorkDone(),
  }
}

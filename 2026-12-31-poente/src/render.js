import * as T from 'three/webgpu'
import { bloom } from 'three/addons/tsl/display/BloomNode.js'
import {
  uv,
  positionWorld,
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
import { buildRoom, loadModels } from './room.js'
import { homes, sunPosition, houseAt } from './block.js'
import { street } from './street.js'
import { shafts, windowReflection, television } from './effects.js'

export async function createView(canvas, states) {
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
  const cache = new Map()
  function texture(path) {
    if (cache.has(path)) return cache.get(path)
    let t
    images.push(
      new Promise((resolve, reject) => {
        t = tl.load('./' + path, resolve, undefined, reject)
      }),
    )
    cache.set(path, t)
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
  scene.backgroundIntensity = 1.72
  scene.backgroundRotation.y = 1.4
  scene.fog = new T.FogExp2(0xe6c395, 0.011)
  const [pieces, block, lighting] = await Promise.all([
    loadModels(read),
    street(read, texture),
    Promise.all(homes.map((h, i) => read('light' + (i || '') + '.bin'))),
  ])
  scene.add(block.group)
  const rooms = [],
    lamps = [],
    openings = []
  for (const [id, home] of homes.entries()) {
    const room = await buildRoom(read, texture, id, pieces)
    const data = lighting[id]
    room.position.set(home.x, 0, home.z)
    room.rotation.y = home.side === 1 ? 0 : Math.PI
    const local = positionWorld
      .sub(vec3(home.x, 0, home.z))
      .mul(vec3(home.side, 1, home.side))
    scene.add(room)
    room.renderOrder = -1
    rooms.push(room)
    const lamp = uniform(1),
      opening = uniform(0)
    lamps.push(lamp)
    openings.push(opening)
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
      node.aoNode = light.g.mul(0.22).add(0.055).min(0.37)
      const lightFromDoor = local
        .sub(vec3(1.97, 1.2, 3.26))
        .length()
        .mul(-1.15)
        .exp()
        .mul(opening)
      node.emissiveNode = diffuseColor.rgb.mul(
        lit.mul(1.11).add(vec3(1.05, 1.23, 1.42).mul(lightFromDoor)),
      )
      if (material.normalMap || material.metalness > 0.2)
        node.emissiveNode = node.emissiveNode.add(
          windowReflection(local, home.side).mul(light.g.mul(1.65).min(0.84)),
        )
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
          folds.cos().mul(0.36).add(0.616),
        )
        node.colorNode = vec3(0.08, 0.057, 0.035)
      }
      if (material.name === 'rug') {
        const warp = uv()
          .x.mul(3300)
          .sin()
          .mul(uv().y.mul(2000).cos())
          .mul(0.079)
          .add(1)
        node.emissiveNode = node.emissiveNode.mul(warp)
        if (id < 2) {
          const underTable = local.x
            .add(id ? 0.06 : 0.37)
            .pow(2)
            .add(local.z.add(0.72).pow(2))
            .smoothstep(0.05, id ? 0.44 : 0.66)
          node.emissiveNode = node.emissiveNode.mul(
            underTable.mul(0.47).add(0.53),
          )
        }
      }
      mesh.material = node
    }
    if (offset !== data.byteLength) throw Error('Invalid light data')
  }
  await Promise.all(images)
  const setTV = television(rooms[0])
  const sun = new T.DirectionalLight(0xffd19a, 9.6)
  sun.castShadow = true
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.autoUpdate = false
  sun.shadow.bias = -0.000055
  scene.add(sun, sun.target)
  scene.add(new T.HemisphereLight(0xe4edff, 0xf5c798, 1.89))
  const torch = new T.SpotLight(0xffedc6, 0, 13, 0.426, 0.6, 1.5)
  torch.castShadow = true
  torch.shadow.mapSize.set(1024, 1024)
  torch.shadow.camera.near = 0.08
  torch.shadow.normalBias = 0.014
  torch.shadow.bias = -0.0003
  torch.target.position.set(0, -0.035, -1)
  torch.position.set(0.125, -0.16, -0.06)
  camera.add(torch, torch.target)
  scene.add(camera)
  const shaftOrigin = uniform(new T.Vector3())
  let zone = -2
  function update(player, torchOn) {
    const inside = houseAt(player)
    const home = homes[inside]
    if (zone !== inside) {
      zone = inside
      const span = home ? 7.1 : 24
      sun.target.position.set(home?.x ?? 7, 1.45, home?.z ?? 10.5)
      sun.position
        .fromArray(sunPosition)
        .multiplyScalar(3.2)
        .add(sun.target.position)
      Object.assign(sun.shadow.camera, {
        left: -span,
        right: span,
        top: span,
        bottom: -span,
        near: 1,
        far: 82,
      })
      sun.shadow.camera.updateProjectionMatrix()
      sun.shadow.normalBias = home ? 0.006 : 0.022
      sun.shadow.radius = home ? 3.45 : 1.85
      sun.shadow.needsUpdate = true
      shaftOrigin.value.set(home?.x ?? 100, 0, home?.side === 1 ? home.z : 100)
    }
    torch.intensity = torchOn ? 12 : 0
    torch.shadow.autoUpdate = torchOn
    setTV(states[0].tv)
    for (const [i, state] of states.entries()) {
      const door = block.doors[i]
      if (door.rotation.y !== state.angle) {
        door.rotation.y = state.angle
        sun.shadow.needsUpdate = true
      }
      lamps[i].value = +state.lamp
      openings[i].value = Math.abs(Math.sin(state.angle))
      rooms[i].visible =
        i === inside || inside === -1 || Math.abs(state.angle) > 0.01
    }
    const distance = Math.min(
      ...homes.map((h) =>
        Math.max(
          Math.abs(player.x - h.x) - 3.3,
          Math.abs(player.z - h.z) - 3.2,
        ),
      ),
    )
    const t = T.MathUtils.smoothstep(distance, -0.35, 1.55)
    renderer.toneMappingExposure = 1.24 - t * 0.38
  }
  const pipeline = new T.RenderPipeline(renderer)
  const beauty = pass(scene, camera)
  const color = beauty.getTextureNode()
  const vignette = screenUV.sub(0.5).length().pow(2).mul(-0.72).add(1.04)
  const grain = hash(screenCoordinate.x.add(screenCoordinate.y.mul(16384)))
    .sub(0.5)
    .mul(0.019)
  const sunlitAir = shafts(
    beauty.getTextureNode('depth').r,
    shaftOrigin,
    grain.div(0.019).add(0.5),
  )
  const glow = bloom(color, 0.19, 0.51, 1.08)
  pipeline.outputNode = vec4(
    color.rgb
      .add(sunlitAir)
      .add(glow.rgb)
      .mul(vignette)
      .mul(grain.add(1))
      .add(0.002),
    1,
  )
  function resize() {
    const w = innerWidth,
      h = innerHeight
    camera.aspect = w / h
    camera.fov = w < h ? 78 : 61
    camera.updateProjectionMatrix()
    renderer.setPixelRatio(
      Math.min(devicePixelRatio, 1.55, Math.sqrt(1920000 / (w * h))),
    )
    renderer.setSize(w, h, false)
  }
  resize()
  window.addEventListener('resize', resize)
  return {
    camera,
    update,
    draw: () => pipeline.render(),
    ready: () => renderer.backend.device?.queue.onSubmittedWorkDone(),
  }
}

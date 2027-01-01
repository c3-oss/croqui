import * as T from 'three/webgpu'
import { bloom } from 'three/addons/tsl/display/BloomNode.js'
import { ao } from 'three/addons/tsl/display/GTAONode.js'
import { traa } from 'three/addons/tsl/display/TRAANode.js'
import {
  uv,
  positionWorld,
  attribute,
  diffuseColor,
  uniform,
  vec3,
  vec4,
  pass,
  mrt,
  mix,
  output,
  velocity,
  materialColor,
  screenUV,
  hash,
  screenCoordinate,
  time,
} from 'three/tsl'
import { buildRoom, loadModels } from './room.js'
import { homes, houseAt } from './block.js'
import { clock, clockBefore } from './plants.js'
import { createSky, sunDirection } from './sky.js'
import { street } from './street.js'
import { SunShadow } from './sun.js'
import { shafts, roomReflection, television } from './effects.js'

export async function createView(canvas, states) {
  const renderer = new T.WebGPURenderer({
    canvas,
    antialias: false,
    powerPreference: 'high-performance',
  })
  await renderer.init()
  canvas.dataset.backend = renderer.backend.isWebGPUBackend
    ? 'WebGPU'
    : 'WebGL 2'
  renderer.toneMapping = T.AgXToneMapping
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFShadowMap
  const scene = new T.Scene()
  const camera = new T.PerspectiveCamera(62, 1, 0.04, 620)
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
  const { environment, panorama } = createSky(renderer, scene)
  scene.environmentIntensity = 1.3
  const [pieces, block, lighting] = await Promise.all([
    loadModels(read),
    street(read, texture, panorama),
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
      mesh.userData.fine =
        size > 4 * 7000 && !['', 'plaster', 'linen'].includes(material.name)
      const node = new T.MeshStandardNodeMaterial()
      node.copy(material)
      // The bake holds the ambient light of the rooms. The sky lights the rest.
      node.envNode = vec3(0)
      if (material.name === 'plaster')
        // Limewash keeps the colour of the paint and a little of the stains.
        node.colorNode = mix(
          vec3(0.34, 0.32, 0.285),
          materialColor.div(material.color).mul(1.25),
          0.55,
        ).mul(material.color)
      const light = attribute('baked', 'vec4').pow(2).mul(4)
      const lit = light.rgb.add(vec3(1, 0.492, 0.155).mul(light.a).mul(lamp))
      const lightFromDoor = local
        .sub(vec3(1.97, 1.2, 3.26))
        .length()
        .mul(-1.15)
        .exp()
        .mul(opening)
      node.emissiveNode = diffuseColor.rgb.mul(
        lit.mul(1.28).add(vec3(1.05, 1.23, 1.42).mul(lightFromDoor)),
      )
      node.emissiveNode = node.emissiveNode.add(
        roomReflection(local, home.side, environment, lamp).mul(
          light.g.mul(2.2).add(light.a.mul(0.8)).min(1),
        ),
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
  const sun = new T.DirectionalLight(0xffbf80, 11.5)
  sun.position.copy(sunDirection).multiplyScalar(100)
  sun.castShadow = true
  sun.shadow.bias = -0.00006
  scene.add(sun, sun.target)
  const shadows = new SunShadow(sun, new T.Vector3(22, 0, 10.5))
  sun.shadow.shadowNode = shadows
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
  const inRoom = uniform(0)
  const gaze = new T.Vector3()
  let zone = -2
  function update(player, torchOn) {
    const inside = houseAt(player)
    const home = homes[inside]
    let redraw = false
    if (zone !== inside) {
      zone = inside
      redraw = true
      shaftOrigin.value.set(home?.x ?? 100, 0, home?.side === 1 ? home.z : 100)
      inRoom.value = home ? 1 : 0
    }
    if (block.follow(player.x, player.z)) redraw = true
    torch.intensity = torchOn ? 12 : 0
    torch.shadow.autoUpdate = torchOn
    setTV(states[0].tv)
    for (const [i, state] of states.entries()) {
      const door = block.doors[i]
      if (door.rotation.y !== state.angle) {
        door.rotation.y = state.angle
        redraw = true
      }
      lamps[i].value = +state.lamp
      openings[i].value = Math.abs(Math.sin(state.angle))
      rooms[i].visible =
        i === inside || inside === -1 || Math.abs(state.angle) > 0.01
      // From afar, the window shows the walls, the curtains, the lamp and simpler
      // furniture.
      const near = Math.hypot(player.x - homes[i].x, player.z - homes[i].z) < 15
      for (const mesh of rooms[i].children)
        mesh.visible = near || !mesh.userData.fine
    }
    shadows.follow(camera.position, redraw)
    const distance = Math.min(
      ...homes.map((h) =>
        Math.max(
          Math.abs(player.x - h.x) - 3.3,
          Math.abs(player.z - h.z) - 3.2,
        ),
      ),
    )
    const t = T.MathUtils.smoothstep(distance, -0.35, 1.55)
    // Like an eye, close down a little when the sun is in the picture.
    const glare = Math.max(0, camera.getWorldDirection(gaze).dot(sunDirection))
    renderer.toneMappingExposure = (1.5 - t * 0.6) * (1 - 0.44 * t * glare ** 3)
  }
  const pipeline = new T.RenderPipeline(renderer)
  const beauty = pass(scene, camera, { samples: 0 })
  beauty.setMRT(mrt({ output, velocity }))
  const depth = beauty.getTextureNode('depth')
  // Contact shadows, strongest where little direct light arrives.
  const occlusion = ao(depth, null, camera)
  occlusion.resolutionScale = 0.5
  occlusion.radius.value = 0.55
  occlusion.thickness.value = 0.7
  occlusion.samples.value = 12
  occlusion.useTemporalFiltering = true
  const lit = beauty.getTextureNode('output')
  const bright = lit.rgb.dot(vec3(0.3, 0.55, 0.15)).smoothstep(0.35, 2.2)
  const contact = mix(
    occlusion.getTextureNode().sample(screenUV).r.pow(1.25),
    1,
    bright.mul(0.75),
  )
  const shaded = vec4(lit.rgb.mul(contact).min(40), 1)
  const color = traa(shaded, depth, beauty.getTextureNode('velocity'), camera)
  const vignette = screenUV.sub(0.5).length().pow(2).mul(-0.62).add(1.04)
  const seed = screenCoordinate.x.add(screenCoordinate.y.mul(16384))
  const grain = hash(seed.add(time.mul(60).floor().mul(7919)))
    .sub(0.5)
    .mul(0.02)
  const sunlitAir = shafts(depth.r, shaftOrigin, hash(seed)).mul(inRoom)
  const glow = bloom(color, 0.16, 0.6, 1.6)
  // A little more contrast and warmth in the highlights, as on reversal film.
  const exposed = color.rgb.add(sunlitAir).add(glow.rgb).mul(vignette)
  const luma = exposed.dot(vec3(0.27, 0.67, 0.06))
  const graded = mix(vec3(luma), exposed, 1.16)
    .max(0)
    .mul(vec3(1.07, 1, 0.89))
  pipeline.outputNode = vec4(graded.mul(grain.add(1)).add(0.0012), 1)
  let detail = 1
  function resize() {
    const w = innerWidth,
      h = innerHeight
    camera.aspect = w / h
    camera.fov = w < h ? 78 : 61
    camera.updateProjectionMatrix()
    renderer.setPixelRatio(
      Math.min(devicePixelRatio, 1.55, Math.sqrt(1920000 / (w * h))) * detail,
    )
    renderer.setSize(w, h, false)
  }
  resize()
  window.addEventListener('resize', resize)
  return {
    scene,
    sun,
    renderer,
    camera,
    update,
    draw(dt) {
      clockBefore.value = clock.value
      clock.value += dt
      pipeline.render()
    },
    // Trade resolution for frame rate on slower hardware.
    setDetail(value) {
      detail = value
      resize()
    },
    ready: () => renderer.backend.device?.queue.onSubmittedWorkDone(),
    async capture(frames) {
      const size = renderer.getDrawingBufferSize(new T.Vector2())
      const target = new T.RenderTarget(size.x, size.y)
      renderer.setRenderTarget(target)
      for (let i = 0; i < frames; i++) {
        await new Promise(requestAnimationFrame)
        this.draw(0.004)
        await this.ready()
      }
      renderer.setRenderTarget(null)
      const data = await renderer.readRenderTargetPixelsAsync(
        target,
        0,
        0,
        size.x,
        size.y,
      )
      target.dispose()
      return { data, width: size.x, height: size.y }
    },
  }
}

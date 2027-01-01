import * as T from 'three/webgpu'
import { bloom } from 'three/addons/tsl/display/BloomNode.js'
import { ao } from 'three/addons/tsl/display/GTAONode.js'
import { ssr } from 'three/addons/tsl/display/SSRNode.js'
import TRAANode from 'three/addons/tsl/display/TRAANode.js'
import {
  Fn,
  screenSize,
  texture as sampleMap,
  uv,
  vec2,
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
  sample,
  normalView,
  roughness,
  packNormalToRGB,
  unpackRGBToNormal,
  getViewPosition,
  cameraProjectionMatrixInverse,
  convertToTexture,
  materialColor,
  materialRoughness,
  screenUV,
  hash,
  screenCoordinate,
} from 'three/tsl'
import { buildRoom, loadModels, models } from './room.js'
import { createAmbient, setAmbient } from './ambient.js'
import { roomVisibility } from './windows.js'
import { wallpaper } from './wallpaper.js'
import { homes, houseAt, lampPosition } from './block.js'
import openSky from './open.json'
import { clock, clockBefore } from './plants.js'
import { createSky, sunDirection } from './sky.js'
import { plants, street } from './street.js'
import { SunShadow } from './sun.js'
import { dust, shafts, roomReflection, television } from './effects.js'

// Full-pixel jitter resolves edges during a walk. Once the camera rests,
// narrow the sample pattern so fine blades stop blinking in and out.
class FilmAA extends TRAANode {
  jitter = 1

  setViewOffset(width, height) {
    super.setViewOffset(width / this.jitter, height / this.jitter)
  }
}

const nextFrame = () => new Promise((resolve) => requestAnimationFrame(resolve))

export async function createView(canvas, states, progress) {
  progress(4, 'Iniciando a imagem')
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
  const files = models.length + plants.length + homes.length + 1
  let loaded = 0
  async function read(file) {
    const res = await fetch('./' + file)
    if (!res.ok) throw Error(file)
    const data = await res.arrayBuffer()
    progress(8 + 24 * (++loaded / files), 'Carregando a vila')
    return data
  }
  progress(7, 'Preparando o céu')
  const { environment, panorama, dome } = createSky(renderer, scene)
  const [pieces, block, lighting, ambient] = await Promise.all([
    loadModels(read),
    street(read, texture, panorama.texture),
    Promise.all(homes.map((h, i) => read('light' + (i || '') + '.bin'))),
    read('ambient.bin'),
  ])
  const { light: townLight, meter } = createAmbient(
    ambient,
    environment,
    openSky,
  )
  setAmbient(townLight)
  scene.add(block.group)
  const paper = wallpaper()
  const weaveMap = texture('surfaces/wall-Rough.webp')
  const rooms = [],
    lamps = [],
    openings = []
  for (const [id, home] of homes.entries()) {
    progress(34 + 12 * (id / homes.length), 'Montando as casas')
    await nextFrame()
    const room = await buildRoom(read, texture, id, pieces)
    const data = lighting[id]
    room.position.set(home.x, 0, home.z)
    room.rotation.y = home.side === 1 ? 0 : Math.PI
    // Keep positions and orientations out of the generated shader source.
    // All eight interiors can share the same compiled programs.
    const basis = uniform(new T.Vector3(home.side, 1, home.side))
    const local = positionWorld.sub(uniform(room.position)).mul(basis)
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
        size > 4 * 7000 &&
        !['', 'floor', 'plaster', 'wallpaper', 'linen'].includes(material.name)
      const node = new T.MeshStandardNodeMaterial()
      node.copy(material)
      // The bake holds the ambient light of the rooms. The sky lights the rest.
      node.envNode = vec3(0)
      const paint = uniform(material.color)
      if (material.name === 'plaster')
        // Limewash keeps the colour of the paint and a little of the stains.
        node.colorNode = mix(
          vec3(0.34, 0.32, 0.285),
          materialColor.div(paint).mul(1.25),
          0.55,
        ).mul(paint)
      if (material.name === 'wallpaper') {
        const print = sampleMap(paper, local.xy.mul(1.42)).rgb
        const wear = materialColor.div(paint).mul(0.75).add(0.77)
        node.colorNode = print.mul(paint).mul(wear)
        node.normalScale.multiplyScalar(0.4)
      }
      const light = attribute('baked', 'vec4').pow(2).mul(4)
      // Light escapes through the two rims. At a distance most of the
      // lamp contribution is indirect and loses the shape of the shade.
      const delta = local.sub(vec3(...lampPosition))
      const distance = delta.length()
      const slope = delta.y.abs().div(distance.max(0.001))
      const rim = delta.y.greaterThan(0).select(0.65, 0.5)
      const cone = slope.sub(rim).smoothstep(-0.11, 0.11)
      const spread = mix(
        mix(0.36, 2.48, cone),
        1,
        distance.smoothstep(1.1, 2.7),
      )
      const lit = light.rgb
        .mul(vec3(0.44, 0.53, 0.72))
        .add(vec3(1, 0.454, 0.138).mul(light.a).mul(lamp).mul(spread))
      const lightFromDoor = local
        .sub(vec3(1.97, 1.2, 3.26))
        .length()
        .mul(-1.15)
        .exp()
        .mul(opening)
      node.emissiveNode = diffuseColor.rgb.mul(
        lit.mul(1.08).add(vec3(1.05, 1.23, 1.42).mul(lightFromDoor)),
      )
      node.emissiveNode = node.emissiveNode.add(
        roomReflection(local, basis, environment, lamp).mul(
          light.g.mul(2.2).add(light.a.mul(0.8)).min(1),
        ),
      )
      if (material.name === 'lamp') {
        const pleat = uv()
          .x.mul(72 * Math.PI * 2)
          .cos()
          .mul(0.19)
          .add(0.81)
        const glow = uv().y.sub(0.48).mul(2).pow2().mul(-0.78).add(1)
        const silk = sampleMap(weaveMap, uv().mul(vec2(2, 0.55)))
          .r.mul(0.32)
          .add(0.8)
        node.emissiveNode = node.emissiveNode
          .mul(0.5)
          .add(vec3(3.65, 1.68, 0.51).mul(lamp).mul(glow).mul(pleat).mul(silk))
      }
      if (material.name === 'linen') {
        const folds = uv()
          .x.mul(42)
          .add(uv().x.mul(8).add(uv().y.mul(4)).sin().mul(0.3))
        // A thicker hem and the sill cut out some of the transmitted light.
        const u = uv().x,
          v = uv().y
        const hem = v
          .smoothstep(0.022, 0.029)
          .mul(v.smoothstep(0.962, 0.972).oneMinus())
        const edge = u
          .smoothstep(0.014, 0.022)
          .mul(u.smoothstep(0.976, 0.984).oneMinus())
        const fibre = sampleMap(weaveMap, uv().mul(vec2(0.72, 2.6))).r
        const sky = v
          .smoothstep(0.06, 0.3)
          .mul(v.smoothstep(0.75, 1).oneMinus())
        const sheer = folds
          .cos()
          .mul(0.34)
          .add(0.61)
          .mul(fibre.mul(0.48).add(0.69))
          .mul(hem.mul(edge).mul(0.42).add(0.58))
          .mul(u.mul(0.65).add(0.45))
        node.emissiveNode = mix(
          vec3(0.15, 0.115, 0.09),
          vec3(0.91, 0.69, 0.45),
          sky,
        ).mul(sheer)
        node.colorNode = vec3(0.095, 0.075, 0.049)
      }
      if (material.name === 'floor') {
        // Worn varnish along the skirting, a satin reflection in the middle.
        const border = local.x
          .abs()
          .sub(3.3)
          .max(local.z.abs().sub(3.2))
          .negate()
        const polish = border.smoothstep(0, 0.38)
        node.roughnessNode = materialRoughness.mul(mix(1.5, 0.84, polish))
        node.emissiveNode = node.emissiveNode.mul(mix(0.72, 1, polish))
      }
      if (material.name === 'rug') {
        const threads = uv().mul(vec2(3300, 2000))
        const footprint = threads.fwidth()
        const detail = footprint.x.max(footprint.y).smoothstep(1, 3).oneMinus()
        const weave = threads.x.sin().mul(threads.y.cos()).mul(0.079)
        node.emissiveNode = node.emissiveNode.mul(weave.mul(detail).add(1))
        if (id < 2) {
          const underTable = local.x
            .add(id ? 0.06 : 0.37)
            .pow2()
            .add(local.z.add(0.72).pow2())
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
  progress(46, 'Aplicando texturas')
  await Promise.all(images)
  progress(48, 'Preparando a luz')
  const setTV = television(rooms[0], scene)
  const sun = new T.DirectionalLight(0xffbd79, 12.8)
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
  const motes = dust(shaftOrigin)
  scene.add(motes)
  const windows = roomVisibility()
  let zone = -2
  function update(player, torchOn) {
    const inside = houseAt(player)
    const home = homes[inside]
    windows.update(camera)
    let doorMoved = false
    let redraw = false
    if (zone !== inside) {
      zone = inside
      shaftOrigin.value.set(home?.x ?? 100, 0, home?.side === 1 ? home.z : 100)
      inRoom.value = home?.side === 1 ? 1 : 0
      motes.visible = home?.side === 1
    }
    if (block.follow(player.x, player.z)) redraw = true
    torch.intensity = torchOn ? 12 : 0
    torch.shadow.autoUpdate = torchOn
    setTV(states[0].tv)
    for (const [i, state] of states.entries()) {
      const door = block.doors[i]
      if (door.rotation.y !== state.angle) {
        door.rotation.y = state.angle
        doorMoved = true
        if (state.angle === state.target) redraw = true
      }
      lamps[i].value = +state.lamp
      openings[i].value = Math.abs(Math.sin(state.angle))
      rooms[i].visible = windows.visible(
        i,
        player,
        Math.abs(state.angle) > 0.01,
      )
      // From afar, the window shows the walls, the curtains, the lamp and simpler
      // furniture.
      const near = Math.hypot(player.x - homes[i].x, player.z - homes[i].z) < 15
      for (const mesh of rooms[i].children)
        if (mesh.userData.fine) mesh.visible = near
    }
    dome.position.copy(camera.position)
    shadows.follow(camera.position, redraw, doorMoved)
    const distance = Math.min(
      ...homes.map((h) =>
        Math.max(
          Math.abs(player.x - h.x) - 3.3,
          Math.abs(player.z - h.z) - 3.2,
        ),
      ),
    )
    const t = T.MathUtils.smoothstep(distance, -0.35, 1.55)
    exposureGoal = T.MathUtils.lerp(1.5, meter(player), t)
  }
  const exposure = uniform(1)
  let exposureGoal = 1
  const pipeline = new T.RenderPipeline(renderer)
  const beauty = pass(scene, camera, { samples: 0 })
  const cut = uniform(true)
  const lastPosition = new T.Vector3()
  const lastRotation = new T.Quaternion()
  beauty.setMRT(
    mrt({
      output,
      // On a cut, point outside the previous frame so TRAA rejects it.
      velocity: cut.select(vec2(4), velocity),
      surface: vec4(packNormalToRGB(normalView), roughness),
    }),
  )
  const surface = beauty.getTextureNode('surface')
  const motion = beauty.getTextureNode('velocity')
  beauty.getTexture('surface').type = T.UnsignedByteType
  const depth = beauty.getTextureNode('depth')
  // Depth differences across blades and leaves give unstable normals. Use
  // the surface normals and keep the occlusion samples fixed between frames.
  const normal = sample((at) => unpackRGBToNormal(surface.sample(at).rgb))
  const occlusion = ao(depth, normal, camera)
  occlusion.resolutionScale = 0.5
  occlusion.radius.value = 0.55
  occlusion.thickness.value = 0.7
  occlusion.samples.value = 12
  const lit = beauty.getTextureNode('output')
  const bright = lit.rgb.dot(vec3(0.3, 0.55, 0.15)).smoothstep(0.35, 2.2)
  const contact = mix(
    occlusion.getTextureNode().sample(screenUV).r.pow(1.25),
    1,
    bright.mul(0.75),
  )
  // Reflections of what the picture already shows, on varnish, tiles and stone.
  // Phones do without them.
  function reflections() {
    const gloss = surface.a
    const mirror = ssr(lit, depth, normal, {
      roughnessNode: gloss,
      reflectNonMetals: true,
      camera,
    })
    mirror.resolutionScale = 0.5
    mirror.maxDistance.value = 2.6
    mirror.thickness.value = 0.12
    mirror.quality.value = 0.4
    mirror.maxLuminance.value = 6
    const eye = getViewPosition(
      screenUV,
      depth.r,
      cameraProjectionMatrixInverse,
    ).normalize()
    const graze = eye.dot(normal).negate().clamp(0, 1).oneMinus().pow(5)
    const fresnel = graze
      .mul(gloss.oneMinus().max(0.04).sub(0.04).max(0))
      .add(0.04)
      .mul(gloss.smoothstep(0.42, 0.82).oneMinus())
    return mirror.rgb.sub(vec3(0.15, 0.125, 0.1).mul(mirror.a)).mul(fresnel)
  }
  const touch = matchMedia('(pointer: coarse)').matches
  const reflected = touch ? vec3(0) : reflections()
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches
  const shutter = still ? 0 : 0.33
  // Half-resolution contact shadows and reflections can straddle a
  // silhouette. They have no surface to land on in the sky.
  const surfaceLight = lit.rgb.mul(contact).add(reflected)
  const shaded = depth.r.equal(1).select(lit.rgb, surfaceLight)
  const color = new FilmAA(
    convertToTexture(vec4(shaded.clamp(0, 40), 1)),
    depth,
    motion,
    camera,
  )
  color.useSubpixelCorrection = false
  const seed = screenCoordinate.x.add(screenCoordinate.y.mul(16384))
  const noise = (k) => hash(seed.add(k * 7919)).sub(0.5)
  const sunlitAir = shafts(depth.r, shaftOrigin, hash(seed), inRoom)
  const glow = bloom(color, 0.26, 0.6, 1.12)
  // A soft threshold: a hard one draws a ring around the sun.
  glow.smoothWidth.value = 2.4
  const pipelineColor = Fn(() => {
    // The lens: a little sharpness back after the antialiasing, and colours
    // that part towards the corners.
    const frame = color.getTextureNode()
    const pixel = screenSize.reciprocal()
    const away = screenUV.sub(0.5)
    const split = away.mul(away.dot(away)).mul(0.0026)
    const at = (x, y) =>
      frame.sample(screenUV.add(pixel.mul(vec2(x, y)))).rgb.toVar()
    const c = at(0, 0)
    c.r.assign(frame.sample(screenUV.add(split)).r)
    c.b.assign(frame.sample(screenUV.sub(split)).b)
    const near = [at(-1, 0), at(1, 0), at(0, -1), at(0, 1)]
    const mean = near[0].add(near[1]).add(near[2]).add(near[3]).mul(0.25)
    const low = near.reduce((a, b) => a.min(b), c).mul(0.95)
    const high = near.reduce((a, b) => a.max(b), c).mul(1.03)
    const sharp = c.add(c.sub(mean).mul(0.24)).clamp(low, high).toVar()
    // A shutter that stays open for a third of the frame.
    const moved = motion
      .sample(screenUV)
      .xy.mul(vec2(0.5, -0.5))
      .mul(cut.select(0, shutter))
      .clamp(pixel.mul(-6), pixel.mul(6))
      .toVar()
    const trail = vec3(0).toVar()
    for (let i = 0; i < 6; i++)
      trail.addAssign(frame.sample(screenUV.add(moved.mul(i / 5 - 0.5))).rgb)
    sharp.assign(
      mix(sharp, trail.div(6), moved.mul(screenSize).length().smoothstep(1, 3)),
    )
    // The film: light spreads red around the highlights, shadows deepen and
    // the grain shows most in the middle tones.
    const vignette = away.dot(away).mul(-0.85).add(1.06)
    const halation = glow.rgb.mul(vec3(1.45, 0.78, 0.46))
    const light = sharp
      .add(sunlitAir)
      .add(halation)
      .mul(vignette)
      .mul(exposure)
      .mul(vec3(1.035, 1, 0.955))
      .max(0.00001)
      .toVar()
    // Bend the brightness alone, so that the shade keeps its colour.
    const weights = vec3(0.27, 0.67, 0.06)
    light.mulAssign(light.dot(weights).div(0.18).pow(0.16))
    // A cool toe keeps some colour in the shade beneath the trees.
    light.addAssign(vec3(0.0022, 0.0033, 0.0048))
    const luma = light.dot(weights)
    // Film loses colour in the dark.
    const rich = luma.smoothstep(0, 0.14).mul(0.34).add(0.72)
    const grain = vec3(noise(0), noise(1), noise(2))
      .mul(0.35)
      .add(noise(3).mul(0.8))
      .mul(luma.add(0.02).pow(-0.25).mul(0.017).min(0.038))
    return vec4(mix(vec3(luma), light, rich).max(0).mul(grain.add(1)), 1)
  })()
  pipeline.outputNode = pipelineColor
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
  function ready(loading = false) {
    if (renderer.backend.isWebGPUBackend)
      return renderer.backend.device.queue.onSubmittedWorkDone()
    if (loading) return waitForGL()
  }
  // Only fence the loading frames. Poll without a synchronous pixel readback.
  async function waitForGL() {
    const gl = renderer.getContext()
    const fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0)
    if (!fence) throw Error('Could not fence the loading frame')
    gl.flush()
    try {
      let status
      while ((status = gl.clientWaitSync(fence, 0, 0)) === gl.TIMEOUT_EXPIRED)
        await nextFrame()
      if (status === gl.WAIT_FAILED)
        throw Error('Could not finish the loading frame')
    } finally {
      gl.deleteSync(fence)
    }
  }
  // Compile against the same attachments as the beauty pass. Include objects
  // hidden by the opening view, especially the other side of the front door.
  async function prepare() {
    const saved = []
    scene.traverse((object) => {
      saved.push([object, object.visible, object.frustumCulled])
      object.visible = true
      object.frustumCulled = false
    })
    const target = renderer.getRenderTarget()
    const mrt = renderer.getMRT()
    try {
      beauty.setSize(4, 4)
      renderer.setRenderTarget(beauty.renderTarget)
      renderer.setMRT(beauty.getMRT())
      await renderer.compileAsync(scene, camera, null, ({ loaded, total }) => {
        progress(48 + (40 * loaded) / total, 'Iluminando a vila')
      })
      // Some drivers finish linking and uploading only on the first draw.
      progress(89, 'Preparando a rua')
      await nextFrame()
      renderer.setRenderTarget(target)
      renderer.setMRT(mrt)
      // Running the complete pipeline also prepares the per-pass uniforms.
      renderer.setSize(96, 54, false)
      pipeline.render()
      await ready(true)
    } finally {
      renderer.setRenderTarget(target)
      renderer.setMRT(mrt)
      resize()
      // The warm-up drew both tree detail levels and every room.
      // Discard those shadows, including the normally static outer map.
      for (const { lamp } of shadows.parts) lamp.shadow.needsUpdate = true
      for (const [object, visible, culled] of saved) {
        object.visible = visible
        object.frustumCulled = culled
      }
    }
  }
  resize()
  window.addEventListener('resize', resize)
  return {
    scene,
    prepare,
    panorama,
    sun,
    renderer,
    camera,
    update,
    draw(dt) {
      const travel = lastPosition.distanceTo(camera.position)
      const turn = lastRotation.angleTo(camera.quaternion)
      cut.value = travel > 1 || turn > 0.4
      const moving = travel > 0.0001 || turn > 0.0001
      color.jitter = moving ? 1 : Math.max(0.12, color.jitter * 0.7)
      lastPosition.copy(camera.position)
      lastRotation.copy(camera.quaternion)
      const pace = dt && !cut.value ? 1 - Math.exp(-dt * 2.2) : 1
      exposure.value += (exposureGoal - exposure.value) * pace
      clockBefore.value = clock.value
      clock.value += dt
      pipeline.render()
    },
    // Trade resolution for frame rate on slower hardware.
    setDetail(value) {
      detail = value
      resize()
    },
    ready,
  }
}

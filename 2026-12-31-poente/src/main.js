import {
  makeState,
  houseAt,
  homes,
  nearestAction,
  interact,
  heightAt,
  places,
  stand,
  animateDoors,
} from './block.js'
import { start, walk, clamp } from './walk.js'

const $ = (selector) => document.querySelector(selector)
const canvas = $('canvas'),
  enter = $('#enter'),
  dialog = $('dialog'),
  stick = $('#stick')
const player = { ...start }
const states = makeState()
const actionButton = $('#action'),
  torch = $('#torch'),
  outside = $('#outside')
let torchOn = false,
  currentLocation = -2,
  currentPlace = '',
  activeLabel = ''
function updateHUD() {
  const location = houseAt(player)
  const place =
    places.find(
      ([, x, z, u, v]) =>
        player.x > x && player.x < u && player.z > z && player.z < v,
    )?.[0] ?? 'Rua dos Jacarandás'
  if (currentLocation !== location || currentPlace !== place) {
    currentLocation = location
    currentPlace = place
    const house = homes[location]
    $('#where').textContent = house
      ? 'Nº ' + house.number + '  ·  ' + house.name
      : place
    bulb.hidden = !house
  }
  if (location >= 0)
    bulb.setAttribute('aria-pressed', String(states[location].lamp))
  const label = playing ? nearestAction(player, states)?.label : ''
  if (activeLabel !== label) {
    activeLabel = label
    actionButton.hidden = !label
    $('#action span').textContent = label || ''
    $('#aim').classList.toggle('active', !!label)
  }
}
function use() {
  if (!playing) return
  const action = nearestAction(player, states)
  if (!action) return
  interact(player, states, action)
  dirty = true
  updateHUD()
}
actionButton.onclick = use
canvas.addEventListener('click', () => {
  if (document.pointerLockElement === canvas) use()
})
torch.onclick = () => {
  torchOn = !torchOn
  torch.setAttribute('aria-pressed', String(torchOn))
  dirty = true
}
outside.onclick = (e) => {
  Object.assign(player, { x: -3, z: 9.1, yaw: -2.32, pitch: 0, seat: null })
  dirty = true
  enterRoom(e.pointerType === 'touch' || coarse.matches)
}

const keys = new Set()
const coarse = matchMedia('(any-pointer: coarse)')
let view,
  playing = false,
  dirty = true,
  lookId,
  stickId,
  prevX,
  prevY,
  dx = 0,
  dz = 0,
  timer
function tip(text) {
  clearTimeout(timer)
  $('#tip').textContent = text
  $('#tip').classList.add('show')
  timer = setTimeout(() => $('#tip').classList.remove('show'), 4000)
}
function clearMovement() {
  keys.clear()
  lookId = stickId = undefined
  dx = dz = 0
  stick.firstElementChild.style.transform = ''
}
function pause() {
  if (!playing) return
  playing = false
  clearMovement()
  document.exitPointerLock?.()
  document.body.classList.remove('playing')
  $('main').hidden = false
  $('#pause').hidden = stick.hidden = true
  $('#tip').classList.remove('show')
  enter.firstElementChild.textContent = 'Continuar'
  outside.textContent = 'Ir para a rua'
  updateHUD()
}
function enterRoom(touch) {
  if (!view || enter.disabled) return
  playing = true
  document.body.dataset.started = true
  dirty = true
  document.body.classList.add('playing')
  $('main').hidden = true
  $('#pause').hidden = false
  stick.hidden = !touch
  canvas.focus()
  updateHUD()
  const initial = player.x === start.x && player.z === start.z
  if (touch) tip('Arraste para olhar · Toque na ação para usar')
  else {
    tip(
      initial
        ? 'WASD para andar · Vire-se e use E na porta ao lado da TV'
        : 'WASD para andar · E para interagir · Esc para pausar',
    )
    if (canvas.requestPointerLock) {
      Promise.resolve()
        .then(() => canvas.requestPointerLock())
        .catch(() => tip('Clique e arraste para olhar ao redor'))
    } else tip('Clique e arraste para olhar ao redor')
  }
}
enter.onclick = (e) => enterRoom(e.pointerType === 'touch' || coarse.matches)
$('#pause').onclick = pause
let lockedAt = 0
document.addEventListener('pointerlockchange', () => {
  lockedAt = performance.now()
  document.body.classList.toggle(
    'locked',
    document.pointerLockElement === canvas,
  )
  if (document.pointerLockElement !== canvas) pause()
})
window.addEventListener('blur', pause)
$('#help').onclick = () => {
  pause()
  dialog.showModal()
}
const bulb = $('#bulb')
bulb.disabled = true
bulb.onclick = () => {
  const id = houseAt(player)
  if (id < 0) return
  states[id].lamp = !states[id].lamp
  updateHUD()
  dirty = true
}
const full = $('#full')
full.hidden = !document.fullscreenEnabled
full.onclick = async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen()
    else await document.documentElement.requestFullscreen()
  } catch {
    tip('Tela cheia indisponível')
  }
}
window.addEventListener('keydown', (e) => {
  if (dialog.open || e.altKey || e.ctrlKey || e.metaKey) return
  if (!e.repeat) {
    if (e.code === 'Escape') pause()
    if (e.code === 'KeyE') use()
    if (e.code === 'KeyT') torch.click()
    if (e.code === 'KeyL') bulb.click()
    if (e.code === 'KeyF') full.click()
    if (e.code === 'KeyR') {
      Object.assign(player, start, { seat: null })
      dirty = true
    }
  }
  if (playing) {
    keys.add(e.code)
    if (e.code.startsWith('Arrow')) e.preventDefault()
  }
})
window.addEventListener('keyup', (e) => keys.delete(e.code))
function look(x, y) {
  player.yaw -= x
  player.pitch = clamp(player.pitch - y, -1.48, 1.48)
  dirty = true
}
document.addEventListener('mousemove', (e) => {
  // Some window systems warp the pointer to the viewport centre on lock.
  if (
    !playing ||
    document.pointerLockElement !== canvas ||
    performance.now() - lockedAt < 120
  )
    return
  if (Math.abs(e.movementX) > 320 || Math.abs(e.movementY) > 320) return
  look(e.movementX * 0.002, e.movementY * 0.002)
})
canvas.onpointerdown = (e) => {
  if (!playing || document.pointerLockElement) return
  canvas.setPointerCapture(e.pointerId)
  lookId = e.pointerId
  prevX = e.clientX
  prevY = e.clientY
}
canvas.onpointermove = (e) => {
  if (lookId !== e.pointerId || document.pointerLockElement) return
  look((e.clientX - prevX) * 0.005, (e.clientY - prevY) * 0.005)
  prevX = e.clientX
  prevY = e.clientY
}
canvas.onlostpointercapture = () => {
  lookId = undefined
}
stick.onpointerdown = (e) => {
  stick.setPointerCapture(e.pointerId)
  stickId = e.pointerId
  stick.onpointermove(e)
}
stick.onpointermove = (e) => {
  if (stickId !== e.pointerId) return
  const r = stick.getBoundingClientRect()
  const x = e.clientX - r.left - r.width / 2,
    y = e.clientY - r.top - r.height / 2
  const size = Math.max(36, Math.hypot(x, y))
  dx = x / size
  dz = -y / size
  stick.firstElementChild.style.transform =
    'translate(' + dx * 36 + 'px,' + -dz * 36 + 'px)'
}
stick.onlostpointercapture = () => {
  dx = dz = 0
  stickId = undefined
  stick.firstElementChild.style.transform = ''
}
let eye = 1.48
function draw(dt = 0) {
  const goal = player.seat ? 1.16 : 1.48 + heightAt(player.x, player.z)
  eye += (goal - eye) * (dt ? 1 - Math.exp(-dt * 9) : 1)
  view.camera.position.set(player.x, eye, player.z)
  view.camera.rotation.set(player.pitch, player.yaw, 0, 'YXZ')
  view.camera.updateMatrixWorld()
  view.update(player, torchOn)
  view.draw(dt)
  dirty = false
}
let time = 0,
  pending = false,
  still = 0,
  drawn = 0,
  detail = 1,
  slow = 0
// Lower the resolution in steps while the picture stays below 40 frames a second.
function pace(now) {
  const gap = now - drawn
  drawn = now
  if (gap > 400 || detail <= 0.5) return
  slow = slow * 0.96 + (gap > 25 ? 0.04 : 0)
  if (slow < 0.72) return
  detail = Math.max(0.5, detail - 0.15)
  slow = 0
  view.setDetail(detail)
}
function tick(now) {
  const dt = Math.min((now - time) / 1000, 0.06)
  time = now
  if (playing) {
    const axis = (a, b) => Number(keys.has(a)) - Number(keys.has(b))
    const x = dx + axis('KeyD', 'KeyA'),
      z = dz + axis('KeyW', 'KeyS')
    const h = axis('ArrowRight', 'ArrowLeft'),
      v = axis('ArrowDown', 'ArrowUp')
    if (h || v) look(h * 1.7 * dt, v * 1.35 * dt)
    if ((x || z) && player.seat) stand(player)
    if (x || z) {
      walk(
        player,
        x,
        z,
        dt,
        states,
        keys.has('ShiftLeft') || keys.has('ShiftRight'),
      )
      dirty = true
    }
  }
  if (playing && animateDoors(states, player, dt)) dirty = true
  if (dirty) updateHUD()
  // The leaves keep moving during the walk. On the menu, a few more frames
  // settle the picture and then it rests.
  still = dirty || playing ? 0 : still + 1
  if (document.body.dataset.started && still < 40 && !pending) {
    draw(dt)
    if (playing) pace(now)
    const completion = view.ready()
    if (completion) {
      pending = true
      completion.finally(() => {
        pending = false
      })
    }
  }
  requestAnimationFrame(tick)
}
function progress(value, label) {
  const percent = Math.floor(value)
  const bar = $('#progress')
  if (bar.value !== percent) {
    bar.value = percent
    $('#percent').textContent = percent + '%'
  }
  const stage = $('#stage')
  if (stage.textContent !== label) stage.textContent = label
}

async function init() {
  const { createView } = await import('./render.js')
  view = await createView(canvas, states, progress)
  window.addEventListener('resize', () => {
    dirty = true
  })
  view.camera.position.set(player.x, eye, player.z)
  view.camera.rotation.set(player.pitch, player.yaw, 0, 'YXZ')
  view.camera.updateMatrixWorld()
  view.update(player, false)
  await view.prepare()
  progress(92, 'Acendendo a sala')
  await new Promise(requestAnimationFrame)
  draw()
  await view.ready(true)
  progress(97, 'Ajustando a câmera')
  await new Promise(requestAnimationFrame)
  draw()
  await view.ready(true)
  progress(100, 'Tudo pronto')
  await new Promise(requestAnimationFrame)
  $('#loading').hidden = true
  $('#choices').hidden = false
  document.body.dataset.ready = true
  enter.disabled = outside.disabled = bulb.disabled = torch.disabled = false
  updateHUD()
  if (import.meta.env.DEV) {
    const tools = await import('./capture.js')
    window.poente = { player, states, view, draw, ...tools }
  }
  requestAnimationFrame(tick)
}
init().catch((error) => {
  console.error(error)
  $('#loading').hidden = true
  $('#retry').hidden = false
  $('#error').hidden = false
  $('#error').textContent =
    'Não foi possível carregar a sala. Confira a conexão e a aceleração gráfica do navegador.'
})

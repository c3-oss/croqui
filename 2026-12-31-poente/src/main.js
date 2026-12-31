import {
  makeState,
  houseAt,
  homes,
  nearestAction,
  interact,
  animateDoors,
} from './block.js'
import { createView } from './render.js'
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
  activeLabel = ''
function updateHUD() {
  const location = houseAt(player)
  if (currentLocation !== location) {
    currentLocation = location
    const house = homes[location]
    $('#where').textContent = house
      ? 'Nº ' + house.number + '  ·  ' + house.name
      : 'Rua dos Jacarandás'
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
  Object.assign(player, { x: -3, z: 9.1, yaw: -2.32, pitch: 0 })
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
      Object.assign(player, start)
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
function draw() {
  view.camera.position.set(player.x, 1.48, player.z)
  view.camera.rotation.set(player.pitch, player.yaw, 0, 'YXZ')
  view.update(player, torchOn)
  view.draw()
  dirty = false
}
let time = 0,
  pending = false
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
  if (dirty && !pending) {
    draw()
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
async function init() {
  view = await createView(canvas, states)
  window.addEventListener('resize', () => {
    dirty = true
  })
  draw()
  await view.ready()
  document.body.dataset.ready = true
  enter.disabled = outside.disabled = bulb.disabled = torch.disabled = false
  updateHUD()
  enter.firstElementChild.textContent = 'Entrar na sala'
  requestAnimationFrame(tick)
}
init().catch((error) => {
  console.error(error)
  enter.hidden = true
  $('#error').hidden = false
  $('#error').textContent =
    'Não foi possível carregar a sala. Confira a conexão e a aceleração gráfica do navegador.'
})

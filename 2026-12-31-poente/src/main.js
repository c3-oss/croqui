import { createView } from './render.js'
import { start, walk, clamp } from './walk.js'

const $ = (selector) => document.querySelector(selector)
const canvas = $('canvas'),
  enter = $('#enter'),
  dialog = $('dialog'),
  stick = $('#stick')
const player = { ...start }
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
}
function enterRoom(touch) {
  if (!view || enter.disabled) return
  playing = true
  document.body.classList.add('playing')
  $('main').hidden = true
  $('#pause').hidden = false
  stick.hidden = !touch
  canvas.focus()
  if (touch) tip('Arraste à direita para olhar ao redor')
  else {
    tip('WASD para andar · Mouse para olhar · Esc para pausar')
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
  view.lamp.value = 1 - view.lamp.value
  bulb.setAttribute('aria-pressed', String(!!view.lamp.value))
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
      walk(player, x, z, dt)
      dirty = true
    }
  }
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
  view = await createView(canvas)
  window.addEventListener('resize', () => {
    dirty = true
  })
  draw()
  await view.ready()
  document.body.dataset.ready = true
  enter.disabled = bulb.disabled = false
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

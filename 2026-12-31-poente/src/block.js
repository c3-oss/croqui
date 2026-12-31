// Houses face local +Z. Each house stores its own door angle and lights.
export const homes = [
  {
    number: 21,
    name: 'Sala de estar',
    x: 0,
    z: 0,
    side: 1,
    paint: 0xe9c79b,
    trim: 0x436659,
    wall: 0xa3af9a,
  },
  {
    number: 23,
    name: 'Biblioteca',
    x: 12,
    z: -0.8,
    side: 1,
    paint: 0x97b5b0,
    trim: 0x6c3825,
    wall: 0xc18a65,
  },
  {
    number: 22,
    name: 'Sala de jantar',
    x: 3,
    z: 21,
    side: -1,
    paint: 0xd68d6a,
    trim: 0x425860,
    wall: 0x8eaba6,
  },
  {
    number: 24,
    name: 'Ateliê',
    x: 15,
    z: 21.75,
    side: -1,
    paint: 0xe5c374,
    trim: 0x80452f,
    wall: 0xd6bd92,
  },
]
export const hinge = { x: 2.54, z: 3.22, width: 1.14 }
export const lampPosition = [1.23, 1.58, -2.54]
export const sunPosition = [-10, 3.18, 7.15]
export const gardenWindow = [-3.3, 0.48, 2.78, -2.52, 0.94]
export const streetWindow = [-2.55, 0.17, 1.24, 2.6, 3.2]
export const local = (p, h) => ({
  x: (p.x - h.x) * h.side,
  z: (p.z - h.z) * h.side,
})
export const world = (x, z, h) => ({ x: h.x + x * h.side, z: h.z + z * h.side })
export function houseAt(p) {
  return homes.findIndex(
    (h) => Math.abs(p.x - h.x) < 3.35 && Math.abs(p.z - h.z) < 3.26,
  )
}
export const makeState = () =>
  homes.map(() => ({ angle: 0, target: 0, lamp: true, tv: false }))

export const trees = [
  [-7, -3.5, 0.39],
  [-7.58, 7.6, 0.31],
  [5.96, 4.83, 0.32],
  [6.22, -5.4, 0.31],
  [18.8, 5.3, 0.35],
  [-4.6, 15.3, 0.36],
  [9.12, 16.45, 0.3],
  [20.77, 16.1, 0.32],
  [9, 26, 0.31],
  [-11, 13, 0.39],
  [22.6, 9, 0.5],
  [-5, -8, 0.54],
  [2, -8, 0.42],
  [14, -8, 0.37],
  [19, 28, 0.51],
  [1, 29.5, 0.47],
]
export const poles = [
  [-5.4, 7.45],
  [8.4, 7.45],
  [20.7, 7.45],
]
export const bounds = [-8, -6, 22, 27]
export const fenceSections = [
  [-4.7, 1.12],
  [2.83, 4.7],
]
export const fenceAt = (h) => h.side * (h.side > 0 ? 6.85 - h.z : 14.15 - h.z)
export const doorsOpen = Math.PI * 0.53
export function nearestAction(player, states) {
  const facingX = -Math.sin(player.yaw),
    facingZ = -Math.cos(player.yaw)
  let best = null,
    score = Infinity
  function offer(i, kind, label, x, z, reach) {
    const p = world(x, z, homes[i])
    const dx = p.x - player.x,
      dz = p.z - player.z,
      d = Math.hypot(dx, dz)
    const dot = (dx * facingX + dz * facingZ) / Math.max(0.001, d)
    if (d > reach || (d > 0.78 && dot < 0.37)) return
    const cost = d - dot * 0.5
    if (cost < score) {
      score = cost
      best = { i, kind, label }
    }
  }
  homes.forEach((home, i) => {
    const { angle, lamp, tv, target } = states[i]
    const doorLabel = target ? 'Fechar porta' : 'Abrir porta'
    offer(i, 'door', doorLabel, 1.97, hinge.z, 2.05)
    if (angle)
      offer(
        i,
        'door',
        doorLabel,
        hinge.x - Math.cos(angle),
        hinge.z + Math.sin(angle),
        1.42,
      )
    if (houseAt(player) !== i) return
    offer(
      i,
      'lamp',
      lamp ? 'Apagar luminária' : 'Acender luminária',
      lampPosition[0],
      lampPosition[2],
      2.05,
    )
    if (!i) offer(i, 'tv', tv ? 'Desligar TV' : 'Ligar TV', -0.79, 2.42, 1.95)
  })
  return best
}
export function interact(player, states, action) {
  if (!action) return
  const { kind, i } = action,
    s = states[i]
  if (kind === 'door') {
    s.target = s.target
      ? 0
      : (local(player, homes[i]).z < hinge.z ? 1 : -1) * doorsOpen
  } else s[kind] = !s[kind]
}
export function leafPoint(angle, p) {
  const x = -Math.cos(angle),
    z = Math.sin(angle)
  const along = Math.min(
    hinge.width,
    Math.max(0, (p.x - hinge.x) * x + (p.z - hinge.z) * z),
  )
  return { x: hinge.x + along * x, z: hinge.z + along * z }
}
export function animateDoors(states, player, dt) {
  let changed = false
  states.forEach((s, i) => {
    if (s.angle === s.target) return
    const p = local(player, homes[i])
    const delta = s.target - s.angle,
      step = Math.min(dt * 3, 0.12, Math.abs(delta))
    const next =
      Math.abs(delta) <= step ? s.target : s.angle + Math.sign(delta) * step
    const closest = leafPoint(next, p)
    if (Math.hypot(p.x - closest.x, p.z - closest.z) < 0.25) return
    s.angle = next
    changed = true
  })
  return changed
}

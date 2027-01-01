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
  {
    number: 19,
    name: 'Quarto',
    x: -13,
    z: -0.4,
    side: 1,
    paint: 0xd9b7ae,
    trim: 0x5c6f78,
    wall: 0xb4a7ad,
  },
  {
    number: 20,
    name: 'Cozinha',
    x: -9,
    z: 21.4,
    side: -1,
    paint: 0xa9bd9a,
    trim: 0x7a4a34,
    wall: 0xd8cfae,
  },
  {
    number: 25,
    name: 'Sala de música',
    x: 24,
    z: -0.3,
    side: 1,
    paint: 0xdcae6f,
    trim: 0x3f5a52,
    wall: 0x8f6f66,
  },
  {
    number: 26,
    name: 'Armazém',
    x: 27,
    z: 21.2,
    side: -1,
    paint: 0x8fb0bd,
    trim: 0x8a3f2c,
    wall: 0xb9c2a4,
  },
]
export const hinge = { x: 2.54, z: 3.22, width: 1.14 }
export const porchPot = (id) => [id % 2 ? 0.64 : 3.12, 4.11]
export const porchLight = [1.97, 2.45, 3.84]
export const globeHeight = 3.31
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

// x, z, scale and how much of the crown is in bloom.
export const trees = [
  [-7, -3.5, 0.39, 0.25],
  [-6.1, 7.95, 0.29, 0.9],
  [5.96, 4.83, 0.32, 0.5],
  [6.22, -5.1, 0.31, 0],
  [18.3, 7.95, 0.3, 0.95],
  [18, -4.6, 0.3, 0.1],
  [-18.2, -3.6, 0.34, 0.3],
  [-22.6, -2.6, 0.34, 0.8],
  [30.2, 5.2, 0.33, 0.6],
  [-3.1, 15.4, 0.34, 0.15],
  [9.1, 13.05, 0.3, 0.85],
  [9, 25.6, 0.31, 0],
  [21, 13.05, 0.28, 0.6],
  [21, 25.4, 0.34, 0.2],
  [-13.4, 13.05, 0.29, 0.95],
  [-15.6, 24.6, 0.35, 0.1],
  [-2.8, 25.4, 0.33, 0.4],
  // The lookout, the square and the lane to the chapel.
  [-21.8, 18.2, 0.33, 1],
  [44.2, 1.4, 0.39, 1],
  [44.4, 20.2, 0.37, 0.9],
  [63.4, 0.9, 0.38, 0.95],
  [63.2, 20.4, 0.39, 1],
  [53.8, -2.7, 0.33, 0.75],
  [54.3, 23.9, 0.34, 0.8],
  [31.9, 29.4, 0.33, 0.7],
  [39, -9.6, 0.33, 0.8],
]
// Trees beyond the walls. Nobody can reach them.
export const distantTrees = []
{
  let seed = 7
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  const ring = [
    [-19, 30, -12, -34, 15],
    [-19, 30, 33, 56, 15],
    [41, 78, -22, -40, 9],
    [41, 78, 43, 62, 9],
    [88, 118, -30, 52, 15],
  ]
  for (const [left, right, near, far, count] of ring)
    for (let i = 0; i < count; i++)
      distantTrees.push([
        left + ((i + random()) / count) * (right - left),
        near + random() * (far - near),
        0.34 + random() * 0.2,
        random() < 0.3 ? random() : 0,
      ])
}
export const poles = [
  [-19, 7.3],
  [-5, 7.3],
  [8.4, 7.3],
  [20.7, 7.3],
  [31.9, 7.3],
]
// The visitor stays inside these overlapping rectangles: x, z, u, v.
export const areas = [
  [-20, -6, 32.2, 27],
  [-34, 1.5, -19, 19.5],
  [31, -16, 39.8, 37],
  [39, -6, 71, 27],
]
export const places = [
  ['Mirante', -60, -99, -19.6, 99],
  ['Rua da Capela', 31.9, -99, 39.1, 99],
  ['Praça do Poente', 39.1, -99, 99, 99],
]
export const street = { z: 10.5, from: -20, to: 33.35 }
export const lane = { x: 35.5, from: -16, to: 37 }
export const square = { x: 54.5, z: 10.5 }
export const bandstand = { x: 54.5, z: 10.5, radius: 3.1, floor: 0.54 }
// Steps on the west side of the bandstand lead up from the axis of the street.
export function heightAt(x, z) {
  const dx = x - bandstand.x,
    dz = z - bandstand.z
  if (Math.hypot(dx, dz) < bandstand.radius) return bandstand.floor
  if (Math.abs(dz) < 0.86 && dx < 0) {
    const out = -dx - bandstand.radius + 0.14
    return bandstand.floor * Math.max(0, 1 - Math.max(0, out) / 0.9)
  }
  return 0
}
// Benches: x, z and the direction that a seated visitor faces.
export const benches = [
  [-31.9, 7.3, Math.PI / 2],
  [-31.9, 13.5, Math.PI / 2],
  [47.1, 5.6, Math.PI / 2 + 0.5],
  [47.1, 15.4, Math.PI / 2 - 0.5],
  [61.9, 5.6, Math.PI / 2],
  [61.9, 15.4, Math.PI / 2],
  [54.5, 1.3, Math.PI],
  [54.5, 19.7, 0],
]
export const lampposts = [
  [-29.4, 4.1],
  [-29.4, 16.9],
  [41.2, 6.9],
  [41.2, 14.1],
  [49.3, 4.3],
  [49.3, 16.7],
  [59.7, 4.3],
  [59.7, 16.7],
  [67.9, 6.9],
  [67.9, 14.1],
]
export const chapel = { x: 76, z: 10.5 }
// Walls and furniture outdoors, in world coordinates: x, z, u, v.
export const solids = [
  [-20.12, 1.2, -19.88, 6.72],
  [-20.12, 14.28, -19.88, 19.8],
  ...benches.map(([x, z, yaw]) => {
    const turned = Math.abs(Math.sin(yaw)) > 0.7
    const w = turned ? 0.3 : 0.86,
      d = turned ? 0.86 : 0.3
    return [x - w, z - d, x + w, z + d]
  }),
]
// The ground falls away beyond the lookout and rises gently everywhere else.
const ramp = (v, a, b) => {
  const t = Math.min(1, Math.max(0, (v - a) / (b - a)))
  return t * t * (3 - 2 * t)
}
export function terrainAt(x, z) {
  const roll =
    Math.sin(x * 0.043 + 1.3) * Math.cos(z * 0.037) * 2.4 +
    Math.sin(x * 0.019 - z * 0.023) * 4.2
  const west = ramp(-x, 34.6, 150)
  const far = Math.max(-28 - z, z - 50, x - 92, 0)
  const rise = ramp(far, 0, 130)
  return (
    -0.095 -
    west * 24 -
    ramp(-x, 34.6, 39) * 2.2 +
    roll * (west + rise * 0.8) +
    rise * 7
  )
}
// Where grass grows, from 0 to 1.
export function lawnAt(x, z) {
  if (x < -34.8) return 1
  const inside = (a, b, c, d) => x > a && x < c && z > b && z < d
  const path = (dz) => Math.abs(z - square.z - dz) < 1.7
  // The square: beds between the paths that meet at the bandstand.
  if (inside(40.9, -4.1, 68.1, 25.1)) {
    const dx = x - square.x,
      dz = z - square.z
    if (Math.hypot(dx, dz) < 6.6) return 0
    if (Math.abs(dx) < 1.7 || path(0)) return 0
    if (benches.some(([a, b]) => Math.hypot(a - x, b - z) < 1.75)) return 0
    return 1
  }
  if (x > 31.7 || x < -19.8) return 0
  if (z > 6.85 && z < 14.15) return 0
  for (const h of homes) {
    const p = local({ x, z }, h)
    if (Math.abs(p.x) < 3.5 && Math.abs(p.z) < 3.46) return 0
    if (Math.abs(p.x - 1.97) < 0.8 && p.z > 3 && p.z < fenceAt(h) + 0.5)
      return 0
    if (p.x > -2.85 && p.x < 0.46 && p.z > 3 && p.z < 3.86) return 0
  }
  return inside(-19.8, -6, 31.7, 27) ? 1 : 0
}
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
  if (player.seat) return { kind: 'stand', label: 'Levantar' }
  for (const seat of benches) {
    const dx = seat[0] - player.x,
      dz = seat[1] - player.z,
      d = Math.hypot(dx, dz)
    const dot = (dx * facingX + dz * facingZ) / Math.max(0.001, d)
    if (d < 1.9 && dot > 0.3 && d - dot * 0.5 < score) {
      score = d - dot * 0.5
      best = { kind: 'sit', label: 'Sentar no banco', seat }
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
  const { kind, i, seat } = action
  if (kind === 'sit') {
    Object.assign(player, { seat, x: seat[0], z: seat[1], yaw: seat[2] })
    player.pitch = 0.02
    return
  }
  if (kind === 'stand') return stand(player)
  const s = states[i]
  if (kind === 'door') {
    s.target = s.target
      ? 0
      : (local(player, homes[i]).z < hinge.z ? 1 : -1) * doorsOpen
  } else s[kind] = !s[kind]
}
// Leave the bench on the side that it faces.
export function stand(player) {
  const [x, z, yaw] = player.seat
  player.seat = null
  player.x = x - Math.sin(yaw) * 0.72
  player.z = z - Math.cos(yaw) * 0.72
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

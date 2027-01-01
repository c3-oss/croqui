import {
  areas,
  bandstand,
  lampposts,
  solids,
  trees,
  poles,
  porchPot,
  homes,
  fenceSections,
  fenceAt,
  leafPoint,
  local,
  world,
} from './block.js'
export const start = { x: 1.06, z: 2.28, yaw: 0.405, pitch: -0.066 }
const radius = 0.215
const walls = [
  [-3.46, -3.34, 3.46, -3.2],
  [-3.46, -3.2, -3.05, 3.34],
  [3.3, -3.2, 3.46, 3.34],
  [-3.4, 3.13, 1.4, 3.36],
  [2.54, 3.13, 3.4, 3.36],
  [-2.85, 3.34, 0.43, 3.83],
]
// Furniture in each house, in local coordinates.
const layouts = [
  [
    [-1.65, -3.1, 0.86, -1.96],
    [1.54, -1.12, 2.62, -0.09],
    [1.84, -3.2, 3.28, -2.69],
    [-1.49, 2.08, 0.25, 3.1],
  ],
  [
    [-2.29, -3.18, 0.55, -2.46],
    [2.26, -3, 2.93, -2.5],
    [1.1, -1.16, 2.24, -0.11],
    [-2.25, -1.08, -1.32, -0.23],
    [2.4, 0.12, 3.3, 2.49],
  ],
  [
    [-1.35, -1.05, 0.71, -0.08],
    [-1.02, -3.12, 0.47, -2.32],
    [2.14, -3, 2.85, -2.49],
    [2.06, -0.22, 2.9, 0.69],
    ...[-1.49, 0.35].flatMap((z) =>
      [-0.95, 0.3].map((x) => [x - 0.22, z - 0.27, x + 0.22, z + 0.27]),
    ),
  ],
  [
    [-1.42, -3.08, 0.81, -2.12],
    [-2.34, -1.54, -1.52, 0.73],
    [-1.39, -0.75, -0.79, -0.16],
    [-0.69, -1.19, 0.92, -0.36],
    [2.34, -2.09, 3.19, -0.46],
    [1.17, -0.26, 2.01, 0.55],
  ],
  [
    [-1.42, -3.08, 0.81, -2.12],
    [2.34, -2.09, 3.19, -0.46],
    [2.26, -3, 2.93, -2.5],
    [-0.69, -1.19, 0.92, -0.36],
    [-2.25, -1.08, -1.32, -0.23],
  ],
  [
    [-1.35, -1.05, 0.71, -0.08],
    [-2.73, -3.12, 0.68, -2.32],
    [2.44, 0.47, 3.3, 1.89],
    ...[-1.49, 0.35].flatMap((z) =>
      [-0.95, 0.3].map((x) => [x - 0.22, z - 0.27, x + 0.22, z + 0.27]),
    ),
  ],
  [
    [-2.29, -3.18, 0.55, -2.46],
    [1.1, -1.16, 2.24, -0.11],
    [-2.28, -1.13, -1.14, -0.08],
    [2.24, 0.33, 3.3, 2.07],
    [2.2, -2.8, 2.8, -2.2],
  ],
  [
    [-2.29, -3.18, 0.55, -2.46],
    [2.44, -1.83, 3.3, 1.04],
    [-2.03, -1.31, 0.24, -0.49],
    [-2.5, -0.02, -1.3, 0.68],
  ],
]
export const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v))
export function walk(p, right, forward, dt, states = [], running = false) {
  const speed =
    ((running ? 3.55 : 1.72) * dt) / Math.max(1, Math.hypot(right, forward))
  const sin = Math.sin(p.yaw),
    cos = Math.cos(p.yaw)
  const steps = Math.max(1, Math.ceil(speed / 0.12))
  for (let step = 0; step < steps; step++) {
    p.x += (speed * (cos * right - sin * forward)) / steps
    p.z -= (speed * (sin * right + cos * forward)) / steps
    collide(p, states)
  }
}
function push(p, x, z, r = 0) {
  const dx = p.x - x,
    dz = p.z - z,
    d = Math.hypot(dx, dz)
  if (d > 0 && d < radius + r) {
    p.x = x + (dx * (radius + r)) / d
    p.z = z + (dz * (radius + r)) / d
  }
}
function box(p, x, z, u, v) {
  push(p, clamp(p.x, x, u), clamp(p.z, z, v))
}
function collide(player, states) {
  for (const [x, z, s] of trees) push(player, x, z, s * 0.95)
  for (const [x, z] of poles) push(player, x, z, 0.125)
  for (const [x, z] of lampposts) push(player, x, z, 0.16)
  for (const wall of solids) box(player, ...wall)
  aroundBandstand(player)
  homes.forEach((home, i) => {
    const p = local(player, home)
    if (Math.abs(p.x) > 5.3 || p.z < -4 || p.z > 8.45) return
    const end = fenceAt(home)
    push(p, 1.06, 3.85, 0.078)
    push(p, 2.88, 3.85, 0.078)
    push(p, ...porchPot(i), 0.18)
    push(p, 0.978, end, 0.2)
    for (const [a, b] of fenceSections) box(p, a, end - 0.06, b, end + 0.06)
    for (const wall of walls) box(p, ...wall)
    for (const rect of layouts[i]) box(p, ...rect)
    if (i !== 3 && i !== 7) box(p, -2.82, 0.27, -2.11, 0.9)
    if (i > 0) box(p, -2.2, 2.36, -0.39, 3.04)
    if (i === 0) {
      push(p, -0.37, -0.72, 0.65)
      push(p, -2.37, -2.16, 0.32)
    }
    if (i === 1 || i === 6) push(p, -0.06, -0.71, 0.49)
    push(p, 1.23, -2.54, 0.32)
    const q = leafPoint(states[i]?.angle ?? 0, p)
    push(p, q.x, q.z, 0.048)
    Object.assign(player, world(p.x, p.z, home))
  })
  contain(player)
}
// Railings close the bandstand except at the steps.
function aroundBandstand(p) {
  const dx = p.x - bandstand.x,
    dz = p.z - bandstand.z,
    d = Math.hypot(dx, dz)
  if (dx < 0 && Math.abs(dz) < 0.64) return
  const inner = bandstand.radius - 0.32 - radius,
    outer = bandstand.radius + 0.06 + radius
  if (d <= inner || d >= outer) return
  const goal = d < bandstand.radius - 0.14 ? inner : outer
  p.x = bandstand.x + (dx / d) * goal
  p.z = bandstand.z + (dz / d) * goal
}
function contain(p) {
  let best = null,
    shortest = Infinity
  for (const [a, b, c, d] of areas) {
    const x = clamp(p.x, a + radius, c - radius),
      z = clamp(p.z, b + radius, d - radius)
    const distance = Math.hypot(x - p.x, z - p.z)
    if (distance < shortest) {
      shortest = distance
      best = [x, z]
    }
  }
  ;[p.x, p.z] = best
}

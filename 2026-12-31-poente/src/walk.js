export const start = { x: 1.06, z: 2.28, yaw: 0.405, pitch: -0.066 }
const radius = 0.215
const obstacles = [
  [-1.65, -3.1, 0.86, -1.96], // sofa
  [1.54, -1.12, 2.62, -0.09], // chair
  [1.84, -3.2, 3.28, -2.69], // shelves
  [-1.49, 2.08, 0.25, 3.1], // dresser
  [-2.82, 0.27, -2.11, 0.9], // plant stand
]
const round = [
  [-0.37, -0.72, 0.65],
  [-2.37, -2.16, 0.32],
  [1.23, -2.54, 0.32],
]
export const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v))
export function walk(p, right, forward, dt) {
  const speed = (1.72 * dt) / Math.max(1, Math.hypot(right, forward))
  const sin = Math.sin(p.yaw),
    cos = Math.cos(p.yaw)
  p.x += speed * (cos * right - sin * forward)
  p.z -= speed * (sin * right + cos * forward)
  function push(x, z, r = 0) {
    const dx = p.x - x,
      dz = p.z - z,
      d = Math.hypot(dx, dz)
    if (d > 0 && d < radius + r) {
      p.x = x + (dx * (radius + r)) / d
      p.z = z + (dz * (radius + r)) / d
    }
  }
  for (const [x, z, u, v] of obstacles) push(clamp(p.x, x, u), clamp(p.z, z, v))
  for (const [x, z, r] of round) push(x, z, r)
  p.x = clamp(p.x, -2.77, 3.3 - radius)
  p.z = clamp(p.z, -3.2 + radius, 3.07 - radius)
}

// WebGPU can finish just after a display refresh. In that case each draw
// spans two refreshes even when reducing the pixel count buys no time.
// Judge a run of frames together and leave headroom around 30 fps.
export function resolution() {
  const scales = [1, 0.85, 0.7, 0.55, 0.5]
  let level = 0,
    frames = 0,
    elapsed = 0,
    fast = 0
  return (gap) => {
    if (gap <= 0 || gap > 400) return
    elapsed += Math.min(gap, 90)
    if (++frames < 32) return
    const mean = elapsed / frames
    frames = elapsed = 0
    fast = mean < 19 ? fast + 1 : 0
    if (mean > 36 && level < scales.length - 1) level++
    else if (fast >= 4 && level > 0) level--
    else return
    fast = 0
    return scales[level]
  }
}

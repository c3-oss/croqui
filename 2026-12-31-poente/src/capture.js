import * as T from 'three/webgpu'

// Draw some frames and read the last one, for the pictures in the README.
// Only the development server loads this file.
export async function capture({ renderer, draw, ready }, frames) {
  const size = renderer.getDrawingBufferSize(new T.Vector2())
  const target = new T.RenderTarget(size.x, size.y)
  renderer.setRenderTarget(target)
  for (let i = 0; i < frames; i++) {
    await new Promise(requestAnimationFrame)
    draw(0.004)
    await ready()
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
}

// Save the sky as 32 rows of 64 colours, from the zenith down, for
// tools/ambient.py. It needs WebGPU, which reads the rows from the bottom.
export async function sky({ renderer, panorama }) {
  const { width, height } = panorama
  const data = await renderer.readRenderTargetPixelsAsync(
    panorama,
    0,
    0,
    width,
    height,
  )
  const row = data.length / height,
    side = height / 32
  const out = new Float32Array(32 * 64 * 3)
  for (let y = 0; y < height; y++)
    for (let x = 0; x < width; x++) {
      const at = (31 - Math.floor(y / side)) * 64 + Math.floor(x / side)
      for (let k = 0; k < 3; k++)
        out[at * 3 + k] +=
          T.DataUtils.fromHalfFloat(data[y * row + x * 4 + k]) / side ** 2
    }
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([out]))
  link.download = 'sky.bin'
  link.click()
  return out
}

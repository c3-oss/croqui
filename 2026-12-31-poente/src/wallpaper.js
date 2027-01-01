import { RepeatWrapping } from 'three/webgpu'
import { canvasMap } from './batch.js'

// A half-drop repeat, with two sizes of the same printed sprig.
export function wallpaper() {
  const map = canvasMap(512, 512, (ctx) => {
    ctx.fillStyle = '#d3c6a6'
    ctx.fillRect(0, 0, 512, 512)
    const stem = '#817e57'
    function leaf(x, y, turn, size) {
      ctx.save()
      ctx.translate(x, y)
      ctx.rotate(turn)
      ctx.scale(size, size)
      ctx.beginPath()
      ctx.moveTo(0, 0)
      ctx.bezierCurveTo(8, -21, 30, -7, 45, -18)
      ctx.bezierCurveTo(28, 6, 18, 7, 0, 0)
      ctx.fillStyle = turn < 0 ? '#7b795a' : '#939060'
      ctx.fill()
      ctx.beginPath()
      ctx.moveTo(0, 0)
      ctx.quadraticCurveTo(16, -5, 34, -10)
      ctx.stroke()
      ctx.restore()
    }
    function flower(x, y, size) {
      ctx.save()
      ctx.translate(x, y)
      ctx.scale(size, size)
      for (let i = 0; i < 8; i++) {
        ctx.rotate(Math.PI / 4)
        ctx.fillStyle = i % 2 ? '#a96e51' : '#af7559'
        ctx.beginPath()
        ctx.ellipse(0, 13, 7, 12, 0.23, 0, 2 * Math.PI)
        ctx.fill()
      }
      ctx.fillStyle = '#e4bb70'
      ctx.beginPath()
      ctx.arc(0, 0, 7, 0, 2 * Math.PI)
      ctx.fill()
      ctx.stroke()
      ctx.restore()
    }
    function sprig(x, y, scale, side) {
      ctx.save()
      ctx.translate(x, y)
      ctx.scale(scale * side, scale)
      ctx.strokeStyle = stem
      ctx.lineWidth = 2
      ctx.beginPath()
      ctx.moveTo(-10, 108)
      ctx.bezierCurveTo(72, 23, -52, 8, -5, -77)
      ctx.moveTo(16, 58)
      ctx.quadraticCurveTo(10, 24, -58, 9)
      ctx.moveTo(0, 6)
      ctx.quadraticCurveTo(0, -32, 55, -42)
      ctx.stroke()
      leaf(6, 86, -0.2, 1.25)
      leaf(14, 71, 4, 0.85)
      leaf(12, 29, -0.56, 1.4)
      leaf(-12, 25, 3.3, 0.96)
      leaf(-4, -2, 4.03, 1.15)
      leaf(-15, -36, 4.23, 1.1)
      leaf(14, -22, -0.91, 0.92)
      leaf(27, -32, 0.68, 0.88)
      flower(-5, -77, 1.25)
      flower(55, -42, 0.78)
      flower(-58, 9, 0.62)
      ctx.restore()
    }
    for (let i = 0; i < 2; i++) {
      const x = 128 + i * 256
      sprig(x, x, 1, 1)
      sprig(x, 512 - x, 0.54, -1)
    }
  })
  map.wrapS = map.wrapT = RepeatWrapping
  return map
}

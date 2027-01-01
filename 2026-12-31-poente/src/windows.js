import { Box3, Frustum, Matrix4, Vector3 } from 'three/webgpu'
import {
  gardenWindow,
  hinge,
  homes,
  local,
  streetWindow,
  world,
} from './block.js'

// The two window planes and the open doorway are the only sightlines into
// a house. Include the depth of the reveals and a margin for camera jitter.
function openings(h) {
  const point = (x, y, z) => {
    const p = world(x, z, h)
    return new Vector3(p.x, y, p.z)
  }
  const [a, b, low, high, front] = streetWindow
  const [side, sill, top, left, right] = gardenWindow
  const box = (p, q) => new Box3().setFromPoints([p, q]).expandByScalar(0.2)
  return {
    front: box(point(a, low, front), point(b, high, front)),
    side: box(point(side, sill, left), point(side, top, right)),
    door: box(
      point(hinge.x - hinge.width, 0, hinge.z),
      point(hinge.x, 2.26, hinge.z),
    ),
  }
}

const windows = homes.map(openings)
export function roomVisibility() {
  const frustum = new Frustum()
  const matrix = new Matrix4()
  return {
    update(camera) {
      matrix.multiplyMatrices(
        camera.projectionMatrix,
        camera.matrixWorldInverse,
      )
      frustum.setFromProjectionMatrix(matrix, camera.coordinateSystem)
    },
    visible(i, player, open) {
      const { x, z } = local(player, homes[i])
      if (Math.abs(x) < 3.6 && Math.abs(z) < 3.6) return true
      const w = windows[i]
      return (
        (z >= 3.2 &&
          (frustum.intersectsBox(w.front) ||
            (open && frustum.intersectsBox(w.door)))) ||
        (x <= -3.3 && frustum.intersectsBox(w.side))
      )
    },
  }
}

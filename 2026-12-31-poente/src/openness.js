import { Fn, mix, positionWorld, texture, vec2 } from 'three/tsl'
import { region, skyMap } from './ground.js'

let map
// The share of the sky that lights a surface, from 0 to 1. Crowns stop
// closing the sky a few metres up.
export function openness() {
  map ??= skyMap()
  return Fn(() => {
    const p = positionWorld
    const at = p.xz.sub(vec2(region.x, region.z)).div(vec2(region.w, region.d))
    const ground = texture(map, at).r
    return mix(ground, 1, p.y.smoothstep(2.4, 9.5))
  })()
}

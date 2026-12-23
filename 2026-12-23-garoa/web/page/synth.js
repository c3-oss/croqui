// Makes one loop at a time, away from the picture.
import { open } from "./host.js"

let city = null

onmessage = async ({ data: { module, loop } }) => {
    try {
        city ??= await open(module)
        const count = city.synthesize(loop)
        const sides = [0, 1].map((right) => {
            const at = city.side(right)
            return new Float32Array(city.memory.buffer, at, count).slice()
        })
        postMessage({ loop, sides }, sides.map((side) => side.buffer))
    } catch (error) { postMessage({ loop, error: String(error) }) }
}

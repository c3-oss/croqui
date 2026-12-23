import Foundation
import Metal
import simd

/// Colour maths and lookup tables for the pixel-art styles.
enum Palette {
    /// Colours from dark to light: count, lightness, chroma at both ends and the middle, hue in degrees.
    static func ramp(_ n: Int, _ l: (Float, Float), _ c: (Float, Float, Float), _ h: (Float, Float)) -> [P3] {
        (0..<n).map { i in
            let t = Float(i) / Float(n - 1)
            let chroma = t < 0.5 ? mix(c.0, c.1, t * 2) : mix(c.1, c.2, t * 2 - 1)
            return rgb(mix(l.0, l.1, t), chroma, mix(h.0, h.1, t))
        }
    }

    static func rgb(_ l: Float, _ c: Float, _ degrees: Float) -> P3 {
        let (a, b) = (c * cosf(degrees * .pi / 180), c * sinf(degrees * .pi / 180))
        let p = l + 0.3963377774 * a + 0.2158037573 * b
        let q = l - 0.1055613458 * a - 0.0638541728 * b
        let r = l - 0.0894841775 * a - 1.2914855480 * b
        let (x, y, z) = (p * p * p, q * q * q, r * r * r)
        let red = 4.0767416621 * x - 3.3077115913 * y + 0.2309699292 * z
        let green = -1.2684380046 * x + 2.6097574011 * y - 0.3413193965 * z
        let blue = -0.0041960863 * x - 0.7034186147 * y + 1.7076147010 * z
        func encode(_ v: Float) -> Float { v <= 0.0031308 ? max(0, v) * 12.92 : min(1, 1.055 * powf(v, 1 / 2.4) - 0.055) }
        return P3(encode(red), encode(green), encode(blue))
    }

    static func lab(_ c: P3) -> P3 {
        func decode(_ v: Float) -> Float { v <= 0.04045 ? v / 12.92 : powf((v + 0.055) / 1.055, 2.4) }
        let (r, g, b) = (decode(c.x), decode(c.y), decode(c.z))
        let l = cbrtf(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
        let m = cbrtf(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
        let s = cbrtf(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
        let light = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
        let a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
        let d = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
        return P3(light, a, d)
    }

    static let side = 48

    /// Nearest palette colour for every cell of an sRGB cube.
    static func cube(_ colors: [P3], _ gpu: MTLDevice) -> MTLTexture {
        let n = side
        let spec = MTLTextureDescriptor()
        spec.textureType = .type3D
        spec.pixelFormat = .rgba8Unorm
        (spec.width, spec.height, spec.depth) = (n, n, n)
        spec.usage = .shaderRead
        let texture = gpu.makeTexture(descriptor: spec)!
        let labs = colors.map { lab($0) * P3(1.15, 1, 1) }
        var bytes = [SIMD4<UInt8>](repeating: .zero, count: n * n * n)
        bytes.withUnsafeMutableBufferPointer { cells in
            nonisolated(unsafe) let cells = cells
            DispatchQueue.concurrentPerform(iterations: n) { z in
                for y in 0..<n {
                    for x in 0..<n {
                        let c = P3(Float(x), Float(y), Float(z)) / Float(n - 1)
                        var best = c
                        if !labs.isEmpty {
                            let target = lab(c) * P3(1.15, 1, 1)
                            var least = Float.infinity
                            for (i, known) in labs.enumerated() {
                                let d = simd_distance_squared(known, target)
                                if d < least { (least, best) = (d, colors[i]) }
                            }
                        }
                        cells[(z * n + y) * n + x] = SIMD4(UInt8(best.x * 255 + 0.5), UInt8(best.y * 255 + 0.5), UInt8(best.z * 255 + 0.5), 255)
                    }
                }
            }
        }
        texture.replace(region: MTLRegionMake3D(0, 0, 0, n, n, n), mipmapLevel: 0, slice: 0, withBytes: bytes, bytesPerRow: n * 4, bytesPerImage: n * n * 4)
        return texture
    }
}

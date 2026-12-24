import Foundation
import Metal
import simd

/// A city in one style, ready to be drawn.
final class World: @unchecked Sendable {
    let city: City
    let life: Life
    let vertices, indices: MTLBuffer
    let parts: [Part]
    let meshes: [Prop: (vertices: MTLBuffer, indices: MTLBuffer, count: Int)]
    /// Everything that repeats and stands still, one square of the city after the other.
    let planted: [(Prop, (buffer: MTLBuffer, parts: [Part]))]
    let heights, lamps, sheet, shine: MTLTexture
    /// Painted tile, repeat and share of original colour for every surface style.
    let covers: [P4]
    let triangles: Int
    /// Between these heights stands everything a shadow can fall on.
    let floor, top: Float

    init(_ kit: Kit, _ town: Town, _ gpu: MTLDevice) {
        city = City(kit, town)
        life = Life(city)
        func buffer<T: BitwiseCopyable>(_ values: [T]) -> MTLBuffer {
            values.withUnsafeBytes { gpu.makeBuffer(bytes: $0.baseAddress!, length: $0.count, options: .storageModeShared)! }
        }
        let grouped = city.b.tiled(60)
        vertices = buffer(city.b.vertices)
        indices = buffer(grouped.indices)
        parts = grouped.parts
        var total = grouped.indices.count / 3
        var meshes: [Prop: (vertices: MTLBuffer, indices: MTLBuffer, count: Int)] = [:]
        var planted: [(Prop, (buffer: MTLBuffer, parts: [Part]))] = []
        for prop in Prop.common + Prop.shared + kit.extras {
            let mesh = World.model(prop, kit)
            if mesh.indices.isEmpty { continue }
            meshes[prop] = (buffer(mesh.vertices), buffer(mesh.indices), mesh.indices.count)
            guard prop != .signal, prop != .kite, let list = city.props[prop], !list.isEmpty else { continue }
            // Sprites and leaves reach a little past their models.
            let radius = 1.5 * mesh.vertices.map { simd_length(P3($0.x, $0.y, $0.z)) }.max()!
            let grouped = World.tiled(list, 60, radius)
            planted.append((prop, (buffer(grouped.list), grouped.parts)))
            total += list.count * mesh.indices.count / 3
        }
        (self.meshes, self.planted, triangles) = (meshes, planted, total)
        let tiles = parts + planted.flatMap(\.1.parts)
        (floor, top) = (tiles.map(\.lo.y).min()!, tiles.map(\.hi.y).max()!)
        heights = Bake.heights(city, gpu)
        lamps = Bake.lamps(city, gpu)
        (sheet, shine) = Bake.tiles(kit.tiles, gpu)
        covers = Style.allCases.map { style in kit.covers[style].map { P4(Float($0.layer), $0.w, $0.h, $0.keep) } ?? P4(-1, 1, 1, 0) }
        city.b = Builder()
    }

    /// The model of a prop in a style. Styles without shared ones of their own take the common shape.
    static func model(_ prop: Prop, _ kit: Kit) -> Builder {
        let own = kit.mesh(prop)
        return own.indices.isEmpty && Prop.shared.contains(prop) ? Props.mesh(prop) : own
    }

    /// Sorts what is planted by squares of a size, so the ones out of sight can be skipped.
    private static func tiled(_ list: [Instance], _ size: Float, _ radius: Float) -> (list: [Instance], parts: [Part]) {
        var groups: [SIMD2<Int32>: [Instance]] = [:]
        for one in list { groups[SIMD2<Int32>(Int32((one.place.x / size).rounded(.down)), Int32((one.place.z / size).rounded(.down))), default: []].append(one) }
        var order: [Instance] = []
        order.reserveCapacity(list.count)
        var parts: [Part] = []
        for (_, some) in groups.sorted(by: { $0.key.y == $1.key.y ? $0.key.x < $1.key.x : $0.key.y < $1.key.y }) {
            var tile = Part(lo: P3(repeating: 1e9), hi: P3(repeating: -1e9), first: order.count, count: some.count)
            for one in some {
                let (p, r) = (P3(one.place.x, one.place.y, one.place.z), P3(repeating: radius * one.tint.w))
                (tile.lo, tile.hi) = (simd_min(tile.lo, p - r), simd_max(tile.hi, p + r))
            }
            parts.append(tile)
            order += some
        }
        return (order, parts)
    }
}

/// Maps computed once from the finished city, all covering 700 × 700 units.
enum Bake {
    private static func texture<T>(_ gpu: MTLDevice, _ n: Int, _ format: MTLPixelFormat, _ values: [T], mips: Bool = false) -> MTLTexture {
        let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: n, height: n, mipmapped: mips)
        let t = gpu.makeTexture(descriptor: spec)!
        values.withUnsafeBytes { t.replace(region: MTLRegionMake2D(0, 0, n, n), mipmapLevel: 0, withBytes: $0.baseAddress!, bytesPerRow: n * MemoryLayout<T>.stride) }
        return t
    }

    static func heights(_ city: City, _ gpu: MTLDevice) -> MTLTexture {
        let n = 512
        let k = Float(n) / 700
        var map = [Float](repeating: 0, count: n * n)
        for (r, h) in city.masses {
            let (x0, x1) = (max(0, Int((r.x0 + 350) * k)), min(n - 1, Int((r.x1 + 350) * k)))
            let (z0, z1) = (max(0, Int((r.z0 + 350) * k)), min(n - 1, Int((r.z1 + 350) * k)))
            if x0 > x1 || z0 > z1 { continue }
            for z in z0...z1 { for x in x0...x1 { map[z * n + x] = max(map[z * n + x], h) } }
        }
        for _ in 0..<2 {
            for vertical in [false, true] {
                var out = map
                for a in 0..<n {
                    for c in 0..<n {
                        var sum: Float = 0
                        for d in -3...3 {
                            let e = min(n - 1, max(0, c + d))
                            sum += vertical ? map[e * n + a] : map[a * n + e]
                        }
                        out[vertical ? c * n + a : a * n + c] = sum / 7
                    }
                }
                map = out
            }
        }
        return texture(gpu, n, .r16Float, map.map { Float16($0) })
    }

    static func lamps(_ city: City, _ gpu: MTLDevice) -> MTLTexture {
        let n = 1400
        let k = Float(n) / 700
        var map = [P4](repeating: .zero, count: n * n)
        for g in city.glows {
            let r = g.radius * k
            let (cx, cz) = ((g.x + 350) * k, (g.z + 350) * k)
            let (x0, x1) = (max(0, Int(cx - r)), min(n - 1, Int(cx + r)))
            let (z0, z1) = (max(0, Int(cz - r)), min(n - 1, Int(cz + r)))
            if x0 > x1 || z0 > z1 { continue }
            let color = P4(powf(max(g.color.x, 0), 2), powf(max(g.color.y, 0), 2), powf(max(g.color.z, 0), 2), 0) * 2.2
            for z in z0...z1 {
                for x in x0...x1 {
                    let d = simd_length_squared(P2(Float(x) - cx, Float(z) - cz)) / (r * r)
                    if d < 1 { map[z * n + x] += color * (1 - d) * (1 - d) }
                }
            }
        }
        return texture(gpu, n, .rgba16Float, map.map { SIMD4<Float16>(Float16($0.x), Float16($0.y), Float16($0.z), 1) })
    }

    static func noise(_ gpu: MTLDevice, _ queue: MTLCommandQueue) -> MTLTexture {
        let n = 256
        var random = Random(25)
        var map = [Float](repeating: 0, count: n * n)
        var weight: Float = 0.5
        for octave in 2...6 {
            let m = 1 << octave
            let grid = (0..<(m * m)).map { _ in random.unit() }
            for z in 0..<n {
                for x in 0..<n {
                    let (u, v) = (Float(x) / Float(n) * Float(m), Float(z) / Float(n) * Float(m))
                    let (i, j) = (Int(u), Int(v))
                    let (a, c) = (smooth(0, 1, u - Float(i)), smooth(0, 1, v - Float(j)))
                    func g(_ p: Int, _ q: Int) -> Float { grid[(q % m) * m + p % m] }
                    map[z * n + x] += weight * mix(mix(g(i, j), g(i + 1, j), a), mix(g(i, j + 1), g(i + 1, j + 1), a), c)
                }
            }
            weight *= 0.5
        }
        let t = texture(gpu, n, .r16Float, map.map { Float16($0) }, mips: true)
        let command = queue.makeCommandBuffer()!
        let blit = command.makeBlitCommandEncoder()!
        blit.generateMipmaps(for: t)
        blit.endEncoding()
        command.commit()
        return t
    }

    /// Colours and lights of painted tiles, one layer each. Smaller levels keep whole pixels of sprites.
    static func tiles(_ tiles: [Tile], _ gpu: MTLDevice) -> (MTLTexture, MTLTexture) {
        let spec = MTLTextureDescriptor()
        spec.textureType = .type2DArray
        (spec.width, spec.height, spec.arrayLength, spec.mipmapLevelCount) = (Tile.side, Tile.side, max(1, tiles.count), 7)
        spec.pixelFormat = .rgba8Unorm
        let (sheet, shine) = (gpu.makeTexture(descriptor: spec)!, gpu.makeTexture(descriptor: spec)!)
        for (layer, tile) in tiles.enumerated() {
            let k = Tile.side / tile.n
            let solid = tile.cover.allSatisfy { $0 == 1 }
            var side = Tile.side
            var (color, light) = ([P4](), [P4]())
            for y in 0..<side {
                for x in 0..<side {
                    let i = y / k * tile.n + x / k
                    color.append(P4(tile.color[i], tile.cover[i]))
                    light.append(P4(tile.shine[i], 1))
                }
            }
            for level in 0..<7 {
                let region = MTLRegionMake2D(0, 0, side, side)
                for (texture, values) in [(sheet, color), (shine, light)] {
                    let bytes = values.map { v in SIMD4<UInt8>(clamping: SIMD4<Int32>((simd_clamp(v, .zero, .one) * 255).rounded(.toNearestOrEven))) }
                    texture.replace(region: region, mipmapLevel: level, slice: layer, withBytes: bytes, bytesPerRow: side * 4, bytesPerImage: side * side * 4)
                }
                if side == 1 { break }
                let half = side / 2
                func shrink(_ from: [P4], _ whole: Bool) -> [P4] {
                    (0..<(half * half)).map { i in
                        let (x, y) = (i % half * 2, i / half * 2)
                        let four = [from[y * side + x], from[y * side + x + 1], from[(y + 1) * side + x], from[(y + 1) * side + x + 1]]
                        if whole {
                            let seen = four.filter { $0.w > 0.3 }
                            return seen.count < 2 ? .zero : seen.sorted { simd_reduce_add($0) < simd_reduce_add($1) }[seen.count / 2]
                        }
                        return (four[0] + four[1] + four[2] + four[3]) / 4
                    }
                }
                (color, light, side) = (shrink(color, !solid), shrink(light, false), half)
            }
        }
        return (sheet, shine)
    }
}

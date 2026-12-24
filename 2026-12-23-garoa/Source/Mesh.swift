import Foundation
import simd

/// Surface styles. The renderer exposes the same values to Garoa.metal.
enum Style: UInt8, CaseIterable {
    case plain, punched, ribbon, curtain, balcony, brise, fins, brick, mural, holes
    case arches, porthole, tile, concrete, led, clock, paulista, paving, grass, water
    case asphalt, neon, beacon, leaf, paint, head, tail, signal, lantern, pitch
    case shop, shed, glassroof, seats, flag, jet, flood, shutter, stained, stripe
    case brickhome, pool, flower
    /// Painted tile, the same without a shadow, and a standing picture that faces the view.
    case sheet, paper, sprite
    /// Beach, waves that break on it and the paving of Copacabana. Their coordinates run along the shore and across it.
    case sand, surf, waves

    var painted: Bool { self == .sheet || self == .paper }
    /// Walls whose texture coordinates count windows.
    var windowed: Bool {
        switch self {
        case .punched, .ribbon, .curtain, .balcony, .brise, .fins, .arches, .brickhome, .shop, .shutter, .glassroof: true
        default: false
        }
    }
}

struct Skin {
    var style = Style.plain
    var fw: Float = 0.8
    var fh: Float = 0.62
    /// Variation of a wall, or the layer of a painted tile.
    var seed: UInt8 = 0
    var vary: UInt8 = 0

    init(_ style: Style = .plain, _ fw: Float = 0.8, _ fh: Float = 0.62, seed: UInt8 = 0) {
        self.style = style
        self.fw = fw
        self.fh = fh
        self.seed = seed
    }

    /// Tile `layer` painted over every `w` × `h` units.
    static func tile(_ layer: Int, _ w: Float, _ h: Float? = nil, vary: UInt8 = 0, _ style: Style = .sheet) -> Skin {
        var skin = Skin(style, w, h ?? w, seed: UInt8(layer))
        skin.vary = vary
        return skin
    }

    func cells(_ w: Float, _ h: Float, _ coarse: Float) -> P2 {
        let k = style.windowed ? coarse : 1
        return style == .plain ? P2(1, 1) : P2(max(1, (w / fw / k).rounded()), max(1, (h / fh / k).rounded()))
    }

    /// Texture coordinates of a surface measured in map units.
    func spread(_ uv: [P2]) -> [P2] { style.painted ? uv.map { $0 / P2(fw, fh) } : uv }
}

struct Vertex {
    var x, y, z: Float
    var normal: UInt32
    var color: UInt32
    var u, v: Float
    var meta: UInt32
}

struct Instance {
    var place: P4
    var tint: P4
    var extra: P4

    init(_ x: Float, _ y: Float, _ z: Float, yaw: Float = 0, tint: P3 = P3(1, 1, 1), scale: Float = 1, extra: P4 = .zero) {
        place = P4(x, y, z, yaw)
        self.tint = P4(tint, scale)
        self.extra = extra
    }
}

/// Square piece of the city that is drawn or skipped as a whole.
struct Part {
    var lo, hi: P3
    var first, count: Int
}

final class Builder {
    private(set) var vertices: [Vertex] = []
    private(set) var indices: [UInt32] = []
    private var basis = matrix_identity_float3x3
    private var origin = P3.zero
    /// How many times wider and taller windows are than in the real city.
    var coarse: Float = 1

    // MARK: Local frames

    func frame(_ local: simd_float3x3, _ at: P3, _ body: () -> Void) {
        let saved = (basis, origin)
        origin = basis * at + origin
        basis = basis * local
        body()
        (basis, origin) = saved
    }

    func at(_ x: Float, _ y: Float, _ z: Float, yaw: Float = 0, scale: Float = 1, _ body: () -> Void) {
        let c = cosf(yaw) * scale
        let s = sinf(yaw) * scale
        frame(simd_float3x3(P3(c, 0, -s), P3(0, scale, 0), P3(s, 0, c)), P3(x, y, z), body)
    }

    func world(_ x: Float, _ y: Float, _ z: Float) -> P3 { basis * P3(x, y, z) + origin }

    // MARK: Primitives

    private func vertex(_ p: P3, _ n: P3, _ c: P3, _ uv: P2, _ meta: UInt32) -> UInt32 {
        let q = basis * p + origin
        let m = simd_normalize(basis * n)
        func snorm(_ x: Float) -> UInt32 { UInt32(UInt8(bitPattern: Int8((clamp(x, -1, 1) * 127).rounded()))) }
        func unorm(_ x: Float) -> UInt32 { UInt32((clamp(x) * 255).rounded()) }
        let normal = snorm(m.x) | snorm(m.y) << 8 | snorm(m.z) << 16
        let color = unorm(c.x) | unorm(c.y) << 8 | unorm(c.z) << 16 | 255 << 24
        vertices.append(Vertex(x: q.x, y: q.y, z: q.z, normal: normal, color: color, u: uv.x, v: uv.y, meta: meta))
        return UInt32(vertices.count - 1)
    }

    private func meta(_ s: Skin, _ cells: P2 = P2(1, 1)) -> UInt32 {
        UInt32(s.style.rawValue) | UInt32(s.seed) << 8 | UInt32(s.style.painted ? Float(s.vary) : min(255, cells.x)) << 16 | UInt32(min(255, cells.y)) << 24
    }

    func quad(
        _ a: P3, _ b: P3, _ c: P3, _ d: P3, _ color: P3, _ skin: Skin = Skin(),
        uv: [P2] = [P2(0, 0), P2(1, 0), P2(1, 1), P2(0, 1)], normals: [P3]? = nil, cells: P2 = P2(1, 1)
    ) {
        let m = meta(skin, cells)
        var flat = simd_cross(b - a, d - a)
        if simd_length_squared(flat) < 1e-12 { flat = simd_cross(c - b, d - b) }
        if simd_length_squared(flat) < 1e-12 { return }
        let n = normals ?? [flat, flat, flat, flat]
        let i0 = vertex(a, n[0], color, uv[0], m)
        let i1 = vertex(b, n[1], color, uv[1], m)
        let i2 = vertex(c, n[2], color, uv[2], m)
        let i3 = vertex(d, n[3], color, uv[3], m)
        indices += [i0, i1, i2, i0, i2, i3]
    }

    func tri(
        _ a: P3, _ b: P3, _ c: P3, _ color: P3, _ skin: Skin = Skin(),
        uv: [P2] = [P2(0, 0), P2(1, 0), P2(0.5, 1)], normals: [P3]? = nil
    ) {
        let m = meta(skin)
        let flat = simd_cross(b - a, c - a)
        if simd_length_squared(flat) < 1e-12 { return }
        let n = normals ?? [flat, flat, flat]
        let i0 = vertex(a, n[0], color, uv[0], m)
        let i1 = vertex(b, n[1], color, uv[1], m)
        let i2 = vertex(c, n[2], color, uv[2], m)
        indices += [i0, i1, i2]
    }

    /// Vertical wall. Outlines run counter-clockwise seen from above, and
    /// window grids snap to whole cells.
    func wall(_ a: P2, _ b: P2, _ y0: Float, _ y1: Float, _ color: P3, _ skin: Skin = Skin()) {
        let n = skin.cells(simd_distance(a, b), y1 - y0, coarse)
        quad(
            P3(a.x, y0, a.y), P3(b.x, y0, b.y), P3(b.x, y1, b.y), P3(a.x, y1, a.y), color, skin,
            uv: [P2(0, 0), P2(n.x, 0), n, P2(0, n.y)], cells: n)
    }

    /// Box centered on x, z with its base at y. `front` covers the ±z faces.
    func box(
        _ x: Float, _ y: Float, _ z: Float, _ w: Float, _ h: Float, _ d: Float, _ color: P3, _ skin: Skin = Skin(),
        front: Skin? = nil, top: P3? = nil, roof: Skin = Skin(), open: Bool = false, under: Bool = false
    ) {
        let a = P2(x - w / 2, z + d / 2)
        let b = P2(x + w / 2, z + d / 2)
        let c = P2(x + w / 2, z - d / 2)
        let e = P2(x - w / 2, z - d / 2)
        wall(a, b, y, y + h, color, front ?? skin)
        wall(b, c, y, y + h, color, skin)
        wall(c, e, y, y + h, color, front ?? skin)
        wall(e, a, y, y + h, color, skin)
        if !open { slab(Rect(e.x, e.y, b.x, b.y), y + h, top ?? color, roof) }
        if under { quad(P3(e.x, y, e.y), P3(c.x, y, c.y), P3(b.x, y, b.y), P3(a.x, y, a.y), color) }
    }

    /// Horizontal rectangle whose uv carries local coordinates.
    func slab(_ r: Rect, _ y: Float, _ color: P3, _ skin: Skin = Skin()) {
        quad(
            P3(r.x0, y, r.z1), P3(r.x1, y, r.z1), P3(r.x1, y, r.z0), P3(r.x0, y, r.z0), color, skin,
            uv: skin.spread([P2(r.x0, r.z1), P2(r.x1, r.z1), P2(r.x1, r.z0), P2(r.x0, r.z0)]))
    }

    /// Block between a bottom and a top rectangle. `faces` is +z, +x, -z, -x.
    func taper(
        _ low: Rect, _ high: Rect, _ y0: Float, _ y1: Float, _ color: P3, _ skin: Skin = Skin(),
        faces: [Skin]? = nil, top: P3? = nil, roof: Skin = Skin()
    ) {
        func ring(_ r: Rect, _ y: Float) -> [P3] { [P3(r.x0, y, r.z1), P3(r.x1, y, r.z1), P3(r.x1, y, r.z0), P3(r.x0, y, r.z0)] }
        let b = ring(low, y0)
        let t = ring(high, y1)
        for i in 0..<4 {
            let j = (i + 1) % 4
            let s = faces?[i] ?? skin
            let n = s.cells(simd_distance(b[i], b[j]), simd_distance(b[i], t[i]), coarse)
            quad(b[i], b[j], t[j], t[i], color, s, uv: [P2(0, 0), P2(n.x, 0), n, P2(0, n.y)], cells: n)
        }
        if high.w > 0.01 && high.d > 0.01 { slab(high, y1, top ?? color, roof) }
    }

    /// Extruded outline, counter-clockwise from above.
    func prism(
        _ pts: [P2], _ y0: Float, _ y1: Float, _ color: P3, _ skin: Skin = Skin(), top: P3? = nil, roof: Skin = Skin(),
        rounded: Bool = false, open: Bool = false
    ) {
        let count = pts.count
        func normal(_ i: Int) -> P3 {
            let p = pts[(i + count - 1) % count]
            let q = pts[(i + 1) % count]
            return P3(-(q.y - p.y), 0, q.x - p.x)
        }
        var run: Float = 0
        let rows = skin.cells(1, y1 - y0, coarse).y
        for i in 0..<count {
            let a = pts[i]
            let b = pts[(i + 1) % count]
            let w = simd_distance(a, b)
            if w < 1e-4 { continue }
            let u0 = run / skin.fw
            let u1 = (run + w) / skin.fw
            let ns: [P3]? = rounded ? [normal(i), normal((i + 1) % count), normal((i + 1) % count), normal(i)] : nil
            quad(
                P3(a.x, y0, a.y), P3(b.x, y0, b.y), P3(b.x, y1, b.y), P3(a.x, y1, a.y), color, skin,
                uv: [P2(u0, 0), P2(u1, 0), P2(u1, rows), P2(u0, rows)], normals: ns, cells: P2(255, rows))
            run += w
        }
        if !open { cap(pts, y1, top ?? color, roof) }
    }

    /// Fills an outline by ear clipping.
    func cap(_ pts: [P2], _ y: Float, _ color: P3, _ skin: Skin = Skin()) {
        func area(_ a: P2, _ b: P2, _ c: P2) -> Float { (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x) }
        var ring = Array(pts.indices)
        let up = P3(0, 1, 0)
        while ring.count > 2 {
            var clipped = false
            for k in ring.indices {
                let i = ring[(k + ring.count - 1) % ring.count]
                let j = ring[k]
                let l = ring[(k + 1) % ring.count]
                let (a, b, c) = (pts[i], pts[j], pts[l])
                if area(a, b, c) > 1e-7 { continue }
                let blocked = ring.contains { q in
                    guard q != i, q != j, q != l else { return false }
                    let p = pts[q]
                    return area(a, b, p) < 0 && area(b, c, p) < 0 && area(c, a, p) < 0
                }
                if blocked { continue }
                tri(P3(a.x, y, a.y), P3(b.x, y, b.y), P3(c.x, y, c.y), color, skin, uv: skin.spread([a, b, c]), normals: [up, up, up])
                ring.remove(at: k)
                clipped = true
                break
            }
            if !clipped { break }
        }
    }

    func cylinder(
        _ x: Float, _ y: Float, _ z: Float, _ r0: Float, _ r1: Float, _ h: Float, _ color: P3, _ skin: Skin = Skin(),
        n: Int = 16, top: P3? = nil, roof: Skin = Skin(), open: Bool = false, faceted: Bool = false
    ) {
        let cells = skin.cells(tau * r0, h, coarse)
        let slope = (r0 - r1) / h
        for i in 0..<n {
            let a = -Float(i) / Float(n) * tau
            let b = -Float(i + 1) / Float(n) * tau
            let ca = P3(cosf(a), 0, sinf(a))
            let cb = P3(cosf(b), 0, sinf(b))
            let foot = P3(x, y, z)
            let head = P3(x, y + h, z)
            let u0 = Float(i) / Float(n) * cells.x
            let u1 = Float(i + 1) / Float(n) * cells.x
            let na = ca + P3(0, slope, 0)
            let nb = cb + P3(0, slope, 0)
            quad(
                foot + ca * r0, foot + cb * r0, head + cb * r1, head + ca * r1, color, skin,
                uv: [P2(u0, 0), P2(u1, 0), P2(u1, cells.y), P2(u0, cells.y)], normals: faceted ? nil : [na, nb, nb, na],
                cells: cells)
            if r1 > 0.001 && !open {
                let up = P3(0, 1, 0)
                tri(
                    head, head + ca * r1, head + cb * r1, top ?? color, roof,
                    uv: roof.spread([P2(x, z), P2(x + ca.x * r1, z + ca.z * r1), P2(x + cb.x * r1, z + cb.z * r1)]), normals: [up, up, up])
            }
        }
    }

    /// Half ellipsoid with ground radii rx, rz and height h.
    func dome(
        _ x: Float, _ y: Float, _ z: Float, _ rx: Float, _ h: Float, _ rz: Float, _ color: P3, _ skin: Skin = Skin(),
        n: Int = 24, rows: Int = 7
    ) {
        func unit(_ i: Int, _ j: Int) -> P3 {
            let a = -Float(i) / Float(n) * tau
            let e = Float(j) / Float(rows) * .pi / 2
            return P3(cosf(a) * cosf(e), sinf(e), sinf(a) * cosf(e))
        }
        let center = P3(x, y, z)
        let radius = P3(rx, h, rz)
        for j in 0..<rows {
            for i in 0..<n {
                let q = [unit(i, j), unit(i + 1, j), unit(i + 1, j + 1), unit(i, j + 1)]
                let p = q.map { center + $0 * radius }
                let (u, v) = (Float(i), Float(j))
                quad(
                    p[0], p[1], p[2], p[3], color, skin, uv: [P2(u, v), P2(u + 1, v), P2(u + 1, v + 1), P2(u, v + 1)],
                    normals: q.map { $0 / radius })
            }
        }
    }

    /// Pitched roof with its ridge along x. `hip` pulls the ridge ends inward.
    func gable(
        _ x: Float, _ y: Float, _ z: Float, _ w: Float, _ h: Float, _ d: Float, _ color: P3, _ skin: Skin = Skin(),
        ends: P3? = nil, hip: Float = 0, turned: Bool = false
    ) {
        if turned {
            at(x, y, z, yaw: .pi / 2) { gable(0, 0, 0, d, h, w, color, skin, ends: ends, hip: hip) }
            return
        }
        let (x0, x1, z0, z1) = (x - w / 2, x + w / 2, z - d / 2, z + d / 2)
        let run = hypotf(h, d / 2)
        let a = P3(x0 + hip, y + h, z)
        let b = P3(x1 - hip, y + h, z)
        let uv = skin.spread([P2(0, 0), P2(w, 0), P2(w - hip, run), P2(hip, run)])
        quad(P3(x0, y, z1), P3(x1, y, z1), b, a, color, skin, uv: uv)
        quad(P3(x1, y, z0), P3(x0, y, z0), a, b, color, skin, uv: uv)
        let side = hip > 0 ? color : (ends ?? color)
        let cover = hip > 0 ? skin : Skin()
        let end = cover.spread([P2(0, 0), P2(d, 0), P2(d / 2, run)])
        tri(P3(x1, y, z1), P3(x1, y, z0), b, side, cover, uv: end)
        tri(P3(x0, y, z0), P3(x0, y, z1), a, side, cover, uv: end)
    }

    /// Barrel vault running along x.
    func vault(
        _ x: Float, _ y: Float, _ z: Float, _ w: Float, _ h: Float, _ d: Float, _ color: P3, _ skin: Skin = Skin(),
        ends: P3? = nil, end: Skin = Skin(), n: Int = 14
    ) {
        let half = d / 2
        for i in 0..<n {
            let a = Float(i) / Float(n) * .pi
            let b = Float(i + 1) / Float(n) * .pi
            let pa = P2(sinf(a) * h, cosf(a) * half)
            let pb = P2(sinf(b) * h, cosf(b) * half)
            let na = P3(0, pa.x / (h * h), pa.y / (half * half))
            let nb = P3(0, pb.x / (h * h), pb.y / (half * half))
            let va = Float(i) / Float(n) * (h + half) * 1.4
            let vb = Float(i + 1) / Float(n) * (h + half) * 1.4
            let (x0, x1) = (x - w / 2, x + w / 2)
            quad(
                P3(x0, y + pa.x, z + pa.y), P3(x1, y + pa.x, z + pa.y), P3(x1, y + pb.x, z + pb.y), P3(x0, y + pb.x, z + pb.y),
                color, skin, uv: skin.spread([P2(0, va), P2(w, va), P2(w, vb), P2(0, vb)]), normals: [na, na, nb, nb])
            tri(P3(x1, y, z), P3(x1, y + pb.x, z + pb.y), P3(x1, y + pa.x, z + pa.y), ends ?? color, end, uv: [P2(0, 0), P2(pb.y, pb.x), P2(pa.y, pa.x)], normals: [P3(1, 0, 0), P3(1, 0, 0), P3(1, 0, 0)])
            tri(P3(x0, y, z), P3(x0, y + pa.x, z + pa.y), P3(x0, y + pb.x, z + pb.y), ends ?? color, end, uv: [P2(0, 0), P2(pa.y, pa.x), P2(pb.y, pb.x)], normals: [P3(-1, 0, 0), P3(-1, 0, 0), P3(-1, 0, 0)])
        }
    }

    /// Square bar between two points.
    func beam(_ p: P3, _ q: P3, _ t: Float, _ color: P3, _ skin: Skin = Skin(), end: Float? = nil) {
        if simd_distance(p, q) < 1e-4 { return }
        let f = simd_normalize(q - p)
        let side = simd_normalize(abs(f.y) > 0.95 ? simd_cross(f, P3(1, 0, 0)) : simd_cross(f, P3(0, 1, 0)))
        let up = simd_cross(side, f)
        func ring(_ o: P3, _ r: Float) -> [P3] {
            let (s, u) = (side * (r / 2), up * (r / 2))
            return [o - s - u, o + s - u, o + s + u, o - s + u]
        }
        let a = ring(p, t)
        let b = ring(q, end ?? t)
        for i in 0..<4 {
            let j = (i + 1) % 4
            quad(a[j], a[i], b[i], b[j], color, skin)
        }
        quad(b[3], b[2], b[1], b[0], color, skin)
        quad(a[0], a[1], a[2], a[3], color, skin)
    }

    /// Four-legged lattice mast. Colors repeat bottom to top.
    func lattice(_ x: Float, _ y: Float, _ z: Float, _ r0: Float, _ r1: Float, _ h: Float, _ n: Int, _ t: Float, _ colors: [P3], _ skin: Skin = Skin()) {
        func level(_ k: Int) -> [P3] {
            let f = Float(k) / Float(n)
            let s = mix(r0, r1, powf(f, 0.75))
            let yy = y + h * f
            return [P3(x - s, yy, z - s), P3(x + s, yy, z - s), P3(x + s, yy, z + s), P3(x - s, yy, z + s)]
        }
        for k in 0..<n {
            let a = level(k)
            let b = level(k + 1)
            let c = colors[k % colors.count]
            for i in 0..<4 {
                let j = (i + 1) % 4
                beam(a[i], b[i], t, c, skin)
                beam(a[i], b[j], t * 0.6, c, skin)
                beam(a[j], b[i], t * 0.6, c, skin)
                beam(b[i], b[j], t * 0.6, c, skin)
            }
        }
    }

    /// Picture standing at the origin of a prop, `wide` pixels of a painted layer across, `density` pixels per unit.
    /// Its layer holds the frames of a walk side by side, seen from the front and, below, from the back. One that `loops` moves even at rest.
    func sprite(_ layer: Int, wide: Int = 16, density: Float, frames: Int = 1, turns: Bool = false, y: Float = 0, loops: Bool = false) {
        let (w, h) = (Float(wide) / density / 2, 32 / density)
        let m = UInt32(Style.sprite.rawValue) | UInt32(layer) << 8 | UInt32(frames | (64 / wide) << 4 | (loops ? 128 : 0)) << 16 | UInt32(turns ? 2 : 1) << 24
        let up = P3(0, 1, 0)
        let base = UInt32(vertices.count)
        for (x, v) in [(-w, 0), (w, 0), (w, 1), (-w, 1)] as [(Float, Float)] { _ = vertex(P3(x, h * v, y), up, P3(1, 1, 1), P2(x > 0 ? 1 : 0, v), m) }
        indices += [base, base + 1, base + 2, base, base + 2, base + 3]
    }

    /// Flat ribbon following a path, used by decks and paths.
    func ribbon(_ path: [P3], _ width: Float, _ thickness: Float, _ color: P3, _ skin: Skin = Skin(), sides: P3? = nil) {
        func across(_ i: Int) -> P3 {
            let d = path[min(i + 1, path.count - 1)] - path[max(i - 1, 0)]
            return simd_normalize(P3(-d.z, 0, d.x)) * (width / 2)
        }
        for i in 0..<(path.count - 1) {
            let (l0, r0) = (path[i] - across(i), path[i] + across(i))
            let (l1, r1) = (path[i + 1] - across(i + 1), path[i + 1] + across(i + 1))
            quad(r0, r1, l1, l0, color, skin, uv: skin.spread([P2(r0.x, r0.z), P2(r1.x, r1.z), P2(l1.x, l1.z), P2(l0.x, l0.z)]))
            if thickness > 0 {
                let drop = P3(0, -thickness, 0)
                quad(r0 + drop, r1 + drop, r1, r0, sides ?? color)
                quad(l1 + drop, l0 + drop, l0, l1, sides ?? color)
                quad(l0 + drop, l1 + drop, r1 + drop, r0 + drop, sides ?? color)
            }
        }
    }

    /// Hands over each triangle of another mesh and copies those that are accepted.
    func take(_ other: Builder, _ accept: (Vertex, Vertex, Vertex) -> Bool) {
        for t in stride(from: 0, to: other.indices.count, by: 3) {
            let corners = (0..<3).map { other.vertices[Int(other.indices[t + $0])] }
            guard accept(corners[0], corners[1], corners[2]) else { continue }
            let base = UInt32(vertices.count)
            vertices += corners
            indices += [base, base + 1, base + 2]
        }
    }

    /// Groups triangles into square parts so hidden parts can be skipped.
    func tiled(_ size: Float) -> (indices: [UInt32], parts: [Part]) {
        var groups: [SIMD2<Int32>: [Int]] = [:]
        for t in stride(from: 0, to: indices.count, by: 3) {
            let (a, b, c) = (vertices[Int(indices[t])], vertices[Int(indices[t + 1])], vertices[Int(indices[t + 2])])
            let key = SIMD2<Int32>(Int32(((a.x + b.x + c.x) / 3 / size).rounded(.down)), Int32(((a.z + b.z + c.z) / 3 / size).rounded(.down)))
            groups[key, default: []].append(t)
        }
        var order: [UInt32] = []
        order.reserveCapacity(indices.count)
        var parts: [Part] = []
        for (_, list) in groups.sorted(by: { $0.key.y == $1.key.y ? $0.key.x < $1.key.x : $0.key.y < $1.key.y }) {
            var tile = Part(lo: P3(repeating: 1e9), hi: P3(repeating: -1e9), first: order.count, count: list.count * 3)
            for t in list {
                for k in 0..<3 {
                    let v = vertices[Int(indices[t + k])]
                    tile.lo = simd_min(tile.lo, P3(v.x, v.y, v.z))
                    tile.hi = simd_max(tile.hi, P3(v.x, v.y, v.z))
                    order.append(indices[t + k])
                }
            }
            parts.append(tile)
        }
        return (order, parts)
    }
}

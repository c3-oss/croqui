import Foundation
import simd

/// Hills, shores and the buildings that several cities share.
/// Outlines run counter-clockwise from above, and a shore has the water on its right.
extension City {
    // MARK: Lines

    /// Smooth line through points.
    static func curve(_ points: [P2], _ steps: Int = 6) -> [P2] {
        var out: [P2] = []
        for k in 0..<(points.count - 1) {
            let (p0, p1, p2, p3) = (points[max(0, k - 1)], points[k], points[k + 1], points[min(points.count - 1, k + 2)])
            for i in 0..<steps {
                let t = Float(i) / Float(steps)
                let c = (p2 - p0) * t
                let d = (2 * p0 - 5 * p1 + 4 * p2 - p3) * (t * t)
                let e = (3 * p1 - p0 - 3 * p2 + p3) * (t * t * t)
                out.append((2 * p1 + c + d + e) * 0.5)
            }
        }
        return out + [points[points.count - 1]]
    }

    /// The same line some units to its right.
    static func beside(_ line: [P2], _ distance: Float) -> [P2] {
        line.indices.map { i in
            let d = simd_normalize(line[min(i + 1, line.count - 1)] - line[max(i - 1, 0)])
            return line[i] + P2(-d.y, d.x) * distance
        }
    }

    static func inside(_ outline: [P2], _ x: Float, _ z: Float) -> Bool {
        var odd = false
        for i in outline.indices {
            let (a, c) = (outline[i], outline[(i + 1) % outline.count])
            if (a.y > z) != (c.y > z) && x < (c.x - a.x) * (z - a.y) / (c.y - a.y) + a.x { odd.toggle() }
        }
        return odd
    }

    // MARK: Water

    /// Ground on a hole of the plan: its top, and a wall down to the water.
    func land(_ outline: [P2], down: Float = 3, y: Float = 0, _ color: P3 = Paint.asphalt, _ skin: Skin = Skin(.asphalt), wall: P3 = hex(0xA9A498)) {
        b.prism(outline, y - down, y, wall, Skin(.concrete), top: color, roof: skin)
    }

    /// Straight river in a hole of the plan: water, grass banks on its long sides, and rails and piers of the bridges over it.
    func stream(_ r: Rect, level: Float = -2.2, _ water: Int = 0x4E6A5C, bank: P3 = Paint.grass * 0.9, slope: Float = 1.8) {
        b.slab(r, level, hex(water), Skin(.water))
        let alongX = r.w > r.d
        func side(_ a: P3, _ c: P3, _ into: P3) {
            let k = P3(0, level, 0) + into * slope
            let up = Array(repeating: simd_normalize(P3(into.x, 0.8, into.z)), count: 4)
            b.quad(c, a, a + k, c + k, bank, Skin(.grass), normals: up)
            b.quad(a, c, c + k, a + k, bank, Skin(.grass), normals: up)
        }
        if alongX {
            side(P3(r.x0, 0, r.z0), P3(r.x1, 0, r.z0), P3(0, 0, 1))
            side(P3(r.x0, 0, r.z1), P3(r.x1, 0, r.z1), P3(0, 0, -1))
        } else {
            side(P3(r.x0, 0, r.z0), P3(r.x0, 0, r.z1), P3(1, 0, 0))
            side(P3(r.x1, 0, r.z0), P3(r.x1, 0, r.z1), P3(-1, 0, 0))
        }
        for bridge in town.bridges where bridge.hits(r) {
            for s in [-1, 1] as [Float] {
                if alongX { b.box(bridge.cx + s * (bridge.w / 2 - 0.15), 0, r.cz, 0.3, 0.6, r.d + 2, hex(0xBDB6AA)) } else { b.box(r.cx, 0, bridge.cz + s * (bridge.d / 2 - 0.15), r.w + 2, 0.6, 0.3, hex(0xBDB6AA)) }
            }
            if alongX { b.box(bridge.cx, level - 0.4, r.cz, bridge.w * 0.8, -level, 1, hex(0xA9A498)) } else { b.box(r.cx, level - 0.4, bridge.cz, 1, -level, bridge.d * 0.8, hex(0xA9A498)) }
        }
    }

    /// Strip between the shifts `a` and `c` of a line, at heights `ya` and `yc`. Its texture runs along it and from 0 to 1 across.
    func strip(_ line: [P2], _ a: Float, _ ya: Float, _ c: Float, _ yc: Float, _ color: P3, _ skin: Skin) {
        let (near, far) = (City.beside(line, a), City.beside(line, c))
        var run: Float = 0
        for i in 0..<(line.count - 1) {
            let next = run + simd_distance(line[i], line[i + 1])
            let (p, q, r, s) = (P3(far[i].x, yc, far[i].y), P3(far[i + 1].x, yc, far[i + 1].y), P3(near[i + 1].x, ya, near[i + 1].y), P3(near[i].x, ya, near[i].y))
            b.quad(p, q, r, s, color, skin, uv: [P2(run, 1), P2(next, 1), P2(next, 0), P2(run, 0)])
            run = next
        }
    }

    /// Sand from a line down to the water, `width` across, with the waves that reach it.
    func beach(_ line: [P2], width: Float = 11, level: Float = -0.9, sand: Int = 0xE6D3A7, water: Int = 0x2E7F8C, surf: Float = 9, parasols: Float = 0.3, people: Float = 0.5) {
        let color = hex(sand)
        strip(line, 0, 0.1, width * 0.7, -0.02, color, Skin(.sand))
        strip(line, width * 0.7, -0.02, width + 2, level - 0.3, color * 0.86, Skin(.sand))
        strip(line, width - 1.4, level + 0.05, width + surf, level + 0.03, hex(water), Skin(.surf))
        for i in 0..<(line.count - 1) {
            let (p, q) = (line[i], line[i + 1])
            let long = simd_distance(p, q)
            let out = (City.beside([p, q], 1)[0] - p)
            for _ in 0..<Int(long * parasols + random.unit()) {
                let spot = mix(p, q, random.unit()) + out * random.range(width * 0.16, width * 0.66)
                add(.parasol, Instance(spot.x, 0.06, spot.y, yaw: random.range(0, tau), tint: hex(random.pick([0xE23B2E, 0xF2C230, 0x2F8FD0, 0x3EA55A, 0xEDE9DF, 0xE2632B])), scale: random.range(0.9, 1.1)))
            }
            if random.unit() < long * people * 0.12 {
                let spot = mix(p, q, 0.5) + out * width * 0.4
                plaza(Rect(spot.x - 3, spot.y - 3, spot.x + 3, spot.y + 3), 8, still: random.chance(0.6), y: 0.05)
            }
        }
    }

    /// Course that boats take over and over.
    func sailing(_ line: [P2], _ y: Float, _ prop: Prop, speed: Float = 1, every: Float = 60, colors: [Int] = [0xF4F1E8]) {
        let points = City.curve(line).map { P3($0.x, y, $0.y) }
        let long = zip(points, points.dropFirst()).reduce(0) { $0 + simd_distance($1.0, $1.1) }
        routes.append(Route(points: points, traffic: max(1.01, long / every) / long, prop: prop, speed: speed, colors: colors))
    }

    // MARK: Ways

    /// Avenue with traffic both ways along a line. A `deck` lifts it on a slab this thick.
    func drive(_ line: [P3], _ width: Float = 5, traffic: Float = 0.13, buses: Bool = true, deck: Float = 0, lamps: Bool = true) {
        let flat = line.map { P2($0.x, $0.z) }
        func moved(_ off: Float) -> [P3] { zip(City.beside(flat, off), line).map { P3($0.x, $1.y, $0.y) } }
        let up = P3(0, 0.03, 0)
        b.ribbon(line.map { $0 + up }, width, deck, Paint.asphalt, Skin(.asphalt), sides: hex(0xA9A498))
        b.ribbon(line.map { $0 + up * 1.6 }, 0.09, 0, hex(0xD9A93A))
        let lanes = max(1, Int((width / 2 - 0.3) / 1.12))
        for k in 0..<lanes {
            let off = 0.3 + (Float(k) + 0.5) * 1.12
            routes.append(Route(points: moved(off), traffic: traffic, buses: buses && k == lanes - 1))
            routes.append(Route(points: moved(-off).reversed(), traffic: traffic, buses: buses && k == lanes - 1))
        }
        guard lamps else { return }
        var (run, side) = (Float(4), Float(1))
        for i in 0..<(line.count - 1) {
            let long = simd_distance(line[i], line[i + 1])
            while run < long {
                let p = mix(line[i], line[i + 1], run / long)
                let d = simd_normalize(line[i + 1] - line[i])
                let across = P3(-d.z, 0, d.x) * side
                add(.lamp, Instance(p.x + across.x * (width / 2 + 0.3), p.y, p.z + across.z * (width / 2 + 0.3), yaw: atan2f(across.x, across.z), scale: 1.1))
                light(p.x, p.z, 7, P3(1, 0.76, 0.46) * 0.75)
                run += 8.5
                side = -side
            }
            run -= long
        }
    }

    /// Paved way for people along a line.
    func promenade(_ line: [P2], _ a: Float, _ c: Float, y: Float = 0.14, _ color: P3 = Paint.sidewalk, _ skin: Skin = Skin(.paving), people: Int = 1) {
        strip(line, a, y, c, y, color, skin)
        for off in [a, c] { strip(line, off, off == a ? y - 0.3 : y, off, off == a ? y : y - 0.3, color * 0.9, Skin()) }
        let middle = City.beside(line, (a + c) / 2)
        for k in stride(from: 0, to: middle.count - 3, by: 3) {
            for _ in 0..<people { walks.append((P3(middle[k].x, y, middle[k].y), P3(middle[k + 3].x, y, middle[k + 3].y))) }
        }
    }

    // MARK: Hills

    /// Hill of green, with bare rock between two shares of its height. The higher the `power`, the steeper its sides.
    func hill(
        _ cx: Float, _ cz: Float, _ rx: Float, _ rz: Float, _ h: Float, _ seed: Float, colors: [Int] = [0x4C6E3C, 0x557843, 0x466638],
        rock: ClosedRange<Float>? = nil, stone: [Int] = [0x8C8378, 0x7E766C, 0x968C80], power: Float = 0, trees: Int = 0, n: Int = 30, rings: Int = 9
    ) {
        func p(_ i: Int, _ j: Int) -> P3 {
            let a = -Float(i % n) / Float(n) * tau
            let t = Float(j) / Float(rings)
            let bump = 1 + 0.13 * sinf(a * 3 + seed) + 0.09 * sinf(a * 7 + seed * 2)
            let slope = power > 0 ? 1 - powf(t, power) : 0.5 + 0.5 * cosf(t * .pi)
            let y = h * slope * (1 + 0.09 * sinf(a * 5 + t * 9 + seed) * (power > 0 ? t : 1)) * (1 - 0.16 * abs(sinf(a * 4 + seed)) * sinf(t * .pi))
            return P3(cx + cosf(a) * rx * t * bump, t >= 1 ? -0.3 : y, cz + sinf(a) * rz * t * bump)
        }
        for j in 0..<rings {
            for i in 0..<n {
                let bare = rock.map { $0.contains(p(i, j).y / h) || $0.contains(p(i, j + 1).y / h) } ?? false
                let color = hex(random.pick(bare ? stone : colors))
                b.quad(p(i, j + 1), p(i + 1, j + 1), p(i + 1, j), p(i, j), color, Skin(bare ? .concrete : .leaf))
            }
        }
        for _ in 0..<trees {
            let (i, j) = (random.int(0, n - 1), random.int(1, rings - 1))
            let at = mix(p(i, j), p(i + 1, j + 1), random.unit())
            if !(rock?.contains(at.y / h) ?? false) { tree(at.x, at.z, y: at.y - 0.15, size: 1.2) }
        }
    }

    // MARK: Buildings

    /// Words standing on the ground, read from +z.
    func lettering(_ text: String, _ x: Float, _ y: Float, _ z: Float, size: Float, _ color: P3, _ skin: Skin = Skin(.flood), yaw: Float = 0) {
        let line = Pixel.text(text)
        guard let low = line.points.map(\.y).max() else { return }
        b.at(x, y, z, yaw: yaw) {
            for p in line.points { b.box((Float(p.x) - Float(line.width - 1) / 2) * size, Float(low - p.y) * size, 0, size, size, size * 0.8, color, skin, under: true) }
        }
    }

    /// Old townhouse with tall windows, a white cornice and a tiled roof.
    func townhouse(_ r: Rect, _ floors: Int, _ color: P3, y: Float = 0.14, trim: P3 = hex(0xF2EDE1), roof: Int = 0xA8654C) {
        let h = Float(floors) * 1.05
        b.box(r.cx, y, r.cz, r.w, h, r.d, color, Skin(.arches, 0.72, 1.05, seed: random.byte()))
        b.box(r.cx, y, r.cz, r.w + 0.04, 0.22, r.d + 0.04, trim * 0.85)
        for p in [P2(r.x0, r.z0), P2(r.x1, r.z0), P2(r.x0, r.z1), P2(r.x1, r.z1)] { b.box(p.x, y, p.y, 0.16, h, 0.16, trim) }
        b.box(r.cx, y + h, r.cz, r.w + 0.24, 0.13, r.d + 0.24, trim, under: true)
        let turned = r.d > r.w
        b.gable(r.cx, y + h + 0.13, r.cz, r.w + 0.3, r.short * 0.26, r.d + 0.3, hex(roof) * random.range(0.9, 1.1), Skin(.tile), ends: color, hip: r.short * 0.4, turned: turned)
        mass(r, y + h)
    }

    /// Colonial church whose front, `width` across, looks towards +z. Its spires are round when `domed`.
    func church(_ x: Float, _ z: Float, yaw: Float = 0, y: Float = 0.14, width: Float = 6, depth: Float = 12, height: Float = 5, towers: Int = 2, _ color: P3 = hex(0xF3EEE2), trim: P3 = hex(0xCDBB95), spire: P3 = hex(0xE9E3D3), roof: Int = 0xA8654C, domed: Bool = true) {
        b.at(x, y, z, yaw: yaw) {
            let nave = width * (towers > 0 ? 0.56 : 1)
            b.box(0, 0, -depth / 2, nave + 0.8, height * 0.72, depth, color, Skin(.arches, 1.5, height * 0.72, seed: 41))
            b.gable(0, height * 0.72, -depth / 2, nave + 1.2, nave * 0.34, depth, hex(roof), Skin(.tile), ends: color, turned: true)
            b.box(0, 0, 0.1, nave, height, 0.9, color, Skin(.arches, nave / 3, height / 2, seed: 42))
            b.box(0, 0, 0.56, nave * 0.2, height * 0.34, 0.06, hex(0x5A3A26))
            b.box(0, height, 0.1, nave + 0.2, 0.18, 1.1, trim, under: true)
            // Curved gable of three steps and its cross.
            for (k, w) in [0.86, 0.56, 0.28].enumerated() as EnumeratedSequence<[Float]> { b.box(0, height + 0.18 + Float(k) * nave * 0.11, 0.1, nave * w, nave * 0.12, 0.7, color, top: trim) }
            let peak = height + 0.2 + nave * 0.34
            b.beam(P3(0, peak, 0.1), P3(0, peak + 0.9, 0.1), 0.1, trim)
            b.beam(P3(-0.27, peak + 0.6, 0.1), P3(0.27, peak + 0.6, 0.1), 0.1, trim)
            let side = width * 0.22
            for s in (towers == 2 ? [-1, 1] : towers == 1 ? [1] : []) as [Float] {
                let cx = s * (nave / 2 + side / 2)
                b.box(cx, 0, 0, side, height, side, color, Skin(.arches, side, height / 2, seed: 43))
                b.box(cx, height, 0, side + 0.24, 0.18, side + 0.24, trim, under: true)
                b.box(cx, height + 0.18, 0, side * 0.9, side * 1.2, side * 0.9, color, Skin(.arches, side * 0.9, side * 1.2, seed: 44))
                b.box(cx, height + 0.18 + side * 1.2, 0, side * 1.08, 0.14, side * 1.08, trim, under: true)
                let top = height + 0.32 + side * 1.2
                if domed {
                    b.dome(cx, top, 0, side * 0.46, side * 0.75, side * 0.46, spire, n: 10, rows: 5)
                    b.beam(P3(cx, top + side * 0.7, 0), P3(cx, top + side * 1.2, 0), 0.08, trim)
                } else {
                    b.taper(Rect(cx - side * 0.46, -side * 0.46, cx + side * 0.46, side * 0.46), Rect(cx - 0.04, -0.04, cx + 0.04, 0.04), top, top + side * 1.6, spire, Skin(.tile))
                }
            }
        }
        let p = P2(x - sinf(yaw) * depth / 2, z - cosf(yaw) * depth / 2)
        let reach = max(width, depth) / 2 * (abs(sinf(yaw * 2)) > 0.3 ? 0.8 : 1)
        mass(abs(cosf(yaw)) > 0.7 ? Rect(p.x - width / 2, p.y - reach, p.x + width / 2, p.y + reach) : Rect(p.x - reach, p.y - width / 2, p.x + reach, p.y + width / 2), height)
    }

    /// Outline of a stadium: `square` goes from 1, an ellipse, towards 0, a rectangle.
    static func oval(_ c: P2, _ rx: Float, _ rz: Float, square: Float = 0.62, n: Int = 72) -> [P2] {
        (0..<n).map { i in
            let a = -Float(i) / Float(n) * tau
            let (s, k) = (sinf(a), cosf(a))
            return c + P2(copysignf(powf(abs(k), square), k) * rx, copysignf(powf(abs(s), square), s) * rz)
        }
    }

    /// Football field along x with its lines and goals, 20 by 12 units of play.
    func pitch(_ c: P2, y: Float = 0.2, scale: Float = 1) {
        let line = hex(0xEDEBE2)
        b.at(c.x, y, c.y, scale: scale) {
            func mark(_ x0: Float, _ z0: Float, _ x1: Float, _ z1: Float) { b.slab(Rect(x0, z0, x1, z1), 0.03, line) }
            for z in [-6, 6] as [Float] { mark(-10, z - 0.06, 10, z + 0.06) }
            for x in [-10, 0, 10] as [Float] { mark(x - 0.06, -6, x + 0.06, 6) }
            for s in [-1, 1] as [Float] {
                mark(min(s * 7, s * 7 + 0.12), -3, max(s * 7, s * 7 + 0.12), 3)
                for z in [-3, 3] as [Float] { mark(min(s * 7, s * 10), z - 0.06, max(s * 7, s * 10), z + 0.06) }
                b.box(s * 10.1, 0.03, 0, 0.08, 0.9, 1.8, line)
            }
            for i in 0..<20 {
                let (a, e) = (Float(i) / 20 * tau, Float(i + 1) / 20 * tau)
                b.beam(P3(cosf(a) * 1.9, 0, sinf(a) * 1.9), P3(cosf(e) * 1.9, 0, sinf(e) * 1.9), 0.1, line)
            }
        }
    }

    /// Stadium around a pitch: grass of radii `rx`, `rz` inside `rows` of seats, and a roof over the outer share of them.
    func stadium(_ c: P2, _ rx: Float = 12.4, _ rz: Float = 7.8, rows: Int = 9, seats: [Int], square: Float = 0.62, wall: P3 = hex(0xDCD3BF), _ skin: Skin = Skin(.arches, 1.4, 3), roof: Float = 0, cover: P3 = hex(0xE9E7E0), y: Float = 0.14) {
        func ring(_ e: Float) -> [P2] { City.oval(c, rx + e, rz + e, square: square) }
        b.cap(ring(0), y + 0.06, hex(0x4E9440), Skin(.pitch))
        pitch(c, y: y + 0.06)
        let (deep, rise): (Float, Float) = (0.85, 0.56)
        for k in 0..<rows {
            let (inner, outer) = (ring(Float(k) * deep), ring(Float(k + 1) * deep))
            let h = y + 0.4 + Float(k) * rise
            for i in 0..<72 {
                let j = (i + 1) % 72
                b.quad(P3(inner[j].x, h - rise, inner[j].y), P3(inner[i].x, h - rise, inner[i].y), P3(inner[i].x, h, inner[i].y), P3(inner[j].x, h, inner[j].y), hex(0xBDB6AA))
                b.quad(P3(outer[i].x, h, outer[i].y), P3(outer[j].x, h, outer[j].y), P3(inner[j].x, h, inner[j].y), P3(inner[i].x, h, inner[i].y), hex(seats[(i / 9) % seats.count]), Skin(.seats), uv: [P2(0, 0), P2(3, 0), P2(3, 2), P2(0, 2)])
            }
        }
        let (edge, top) = (Float(rows) * deep, y + 0.4 + Float(rows) * rise)
        b.prism(ring(edge), y, top, wall, skin, rounded: true, open: true)
        if roof > 0 {
            let (out, lip) = (ring(edge + 0.7), ring(edge * (1 - roof)))
            let high = top + 1.6
            for i in 0..<72 {
                let j = (i + 1) % 72
                let (p, q, r, s) = (P3(out[i].x, high, out[i].y), P3(out[j].x, high, out[j].y), P3(lip[j].x, high + 0.5, lip[j].y), P3(lip[i].x, high + 0.5, lip[i].y))
                b.quad(p, q, r, s, cover)
                b.quad(s, r, q, p, cover * 0.7)
                b.quad(P3(out[i].x, high - 0.3, out[i].y), P3(out[j].x, high - 0.3, out[j].y), q, p, cover)
                if i % 3 == 0 { b.beam(P3(out[i].x, y, out[i].y), p, 0.28, wall) }
            }
        } else {
            for q in [P2(-1, -1), P2(1, -1), P2(-1, 1), P2(1, 1)] {
                let p = c + q * P2(rx + edge * 0.8, rz + edge * 0.8)
                b.lattice(p.x, y, p.y, 0.5, 0.3, top + 7, 8, 0.1, [hex(0xC9C9C4)])
                b.box(p.x, y + top + 7, p.y, 2.6, 1.5, 0.5, hex(0xFFFBEA), Skin(.neon))
            }
        }
        light(c.x - rx / 2, c.y, 14, P3(0.95, 1, 0.9) * 0.95)
        light(c.x + rx / 2, c.y, 14, P3(0.95, 1, 0.9) * 0.95)
        mass(Rect(c.x - rx - edge, c.y - rz - edge, c.x + rx + edge, c.y + rz + edge), 2)
    }
}

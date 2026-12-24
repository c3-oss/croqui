import Foundation
import simd

extension Cartridge {
    static let espectro = Cartridge(
        name: "espectro", note: "duas cores por bloco", lines: 384,
        colors: [0x000000, 0x0000D7, 0xD70000, 0xD700D7, 0x00D700, 0x00D7D7, 0xD7D700, 0xD7D7D7, 0x0000FF, 0xFF0000, 0xFF00FF, 0x00FF00, 0x00FFFF, 0xFFFF00, 0xFFFFFF].map(hex),
        guise: Guise(
            grade: P4(1.5, 0.9, 1.5, 0.36), line: P4(0, 1, 1, 0.5), shade: P4(0, 1, 0.5, 0.3),  water: P4(0.02, 0.12, 0.5, 0.95),
            display: P4(0, 0.12, 0, 1), pattern: P4(4, 0, 0, 0)),
        kit: Espectro.self,
        weather: { a in
            a.fog = P3(0.002, 0.002, 0.006)
            a.mist = 0
            a.sunColor = P3(1.7, 1.7, 1.7) - P3(0.9, 0.7, 0.2) * a.night
            a.sky = P3(0.95, 0.95, 1.0) - P3(0.45, 0.35, 0.1) * a.night
            a.ground = P3(0.7, 0.7, 0.75) - P3(0.3, 0.25, 0.05) * a.night
            a.exposure = 0.85
        })
}

/// Everything in cubes, the landmarks too, over a black ground where giant ants roam.
final class Espectro: Kit {
    override var crowd: Float { 120 }

    private static let ants = [Prop.own(0), Prop.own(1)], lift = Prop.own(2), spikes = Prop.own(3), wizard = Prop.own(4)
    override var extras: [Prop] { (0..<5).map(Prop.own) }

    private let unit: Float = 2
    private var lifts: [(P3, P3)] = []
    private var balls: [P3] = []

    private static let inks = [0x2040FF, 0xFF2020, 0xFF30FF, 0x20FF20, 0x20FFFF, 0xFFFF20, 0xFFFFFF].map(hex)

    // MARK: Pictures

    private enum Art: Int { case top, dots, lines, window, brick, leaf, road, floor, grass, sea, arch, hat, wizard }

    private static func pattern(_ rows: [String], _ on: Int = 0xFFFFFF, _ off: Int = 0x000000) -> Tile {
        Tile(rows.count, off) { t in for (y, row) in rows.enumerated() { for (x, c) in row.enumerated() where c == "#" { t.dot(x, y, hex(on)) } } }
    }

    override var tiles: [Tile] {
        let ink: [Character: Ink] = ["k": Ink(color: 0x000000), "r": .dye(0xFFFFFF)]
        let legs = [["..kr..rk..", ".krr..rrk.", ".kkk..kkk."], ["...krrk...", "...krrk...", "...kkkk..."]]
        let hat = Tile.figure(["...kkkk...", "..krrrrk..", "..krrrrk..", "krrrrrrrrk", ".kkkkkkkk.", "..krkkrk..", "..krrrrk..", "...kkkk...", ".krrrrrrk.", "krkrrrrkrk", "krkrkkrkrk", "kkkrrrrkkk"], legs: legs, ink)
        let wizard = Tile.figure([".....kk...", "....krrk..", "...krkrk..", "...krrrk..", "..krrkrrk.", ".kkkkkkkk.", "..krkkrk..", "..krrrrk..", "..krkkrk..", ".krkrrkrk.", ".krrkkrrk.", "krrrrrrrrk", "krkrrrrkrk", "krrrrrrrrk"], ink)
        return [
            Self.pattern(["########", "########", "########", "########", "########", "########", "########", "......#."].map { String($0.dropLast()) + "." }),
            Self.pattern([".......#", "#.#.#.##", ".#.#.#.#", "#.#.#.##", ".#.#.#.#", "#.#.#.##", ".#.#.#.#", "........"]),
            Self.pattern(["........", "...#...#", "...#...#", "...#...#", "...#...#", "...#...#", "...#...#", "........"]),
            Self.pattern(["########", "#......#", "#.####.#", "#.####.#", "#......#", "#.####.#", "#......#", "########"]),
            Self.pattern(["........", "###.####", "###.####", "###.####", "........", "#######.", "#######.", "#######."]),
            Self.pattern(["####.###", "########", "#.######", "######.#", "########", "###.####", "########", ".#####.#"]),
            Self.pattern(["................", "................", "................", "...#............", "................", "................", "................", "................", "................", "................", "................", "...........#....", "................", "................", "................", "................"], 0x5878FF, 0x000008),
            Self.pattern(["########", "#.......", "#.......", "#.......", "#...#...", "#.......", "#.......", "#......."], 0xC838FF, 0x000008),
            Self.pattern(["........", "........", ".#.#....", "..#.....", "........", "........", "........", "........"], 0x10D010, 0x000800),
            Self.pattern(["..##....", ".#..#..#", "#....##.", "........", "....##..", "#..#..#.", ".##....#", "........"], 0x20D8FF, 0x000890),
            Self.pattern(["########", "########", "##....##", "#......#", "#......#", "#......#", "#......#", "#......#"]),
            hat, wizard,
        ]
    }

    override var covers: [Style: Cover] {
        [.asphalt: Cover(Art.road.rawValue, 4), .paving: Cover(Art.floor.rawValue, 4), .paulista: Cover(Art.floor.rawValue, 4), .grass: Cover(Art.grass.rawValue, 4), .pitch: Cover(Art.grass.rawValue, 4), .water: Cover(Art.sea.rawValue, 3), .pool: Cover(Art.sea.rawValue, 3)]
    }

    private func skin(_ art: Art, _ size: Float = 2) -> Skin { .tile(art.rawValue, size) }
    private func ink() -> P3 { city.random.pick(Self.inks) }

    /// Block of cubes with a pattern for each direction it faces.
    private func cubes(_ x: Float, _ y: Float, _ z: Float, _ w: Float, _ h: Float, _ d: Float, _ c: P3, _ art: Art? = nil, under: Bool = false) {
        b.box(x, y, z, w, h, d, c, art == .window || art == .arch ? skin(art!) : skin(.lines, 4), front: art.map { skin($0) } ?? skin(.dots, 4), top: c, roof: skin(.top), under: under)
    }

    // MARK: Landmarks

    override func landmarks() {
        let real = city.b
        let draft = Builder()
        city.b = draft
        city.town.build(city)
        city.b = real

        struct Cell { var color = P3.zero, count: Float = 0, glass: Float = 0 }
        let size: Float = 1.2
        var cells: [SIMD3<Int32>: Cell] = [:]
        b.take(draft) { p, q, r in
            if max(p.y, q.y, r.y) < 0.4 { return true }
            let (o, u, v) = (P3(p.x, p.y, p.z), P3(q.x - p.x, q.y - p.y, q.z - p.z), P3(r.x - p.x, r.y - p.y, r.z - p.z))
            let across = simd_cross(u, v)
            guard simd_length(across) > 1e-5 else { return false }
            let inward = simd_normalize(across) * -0.12
            let n = max(1, Int((max(simd_length(u), simd_length(v), simd_distance(u, v)) / (size * 0.6)).rounded(.up)))
            let color = P3(Float(p.color & 255), Float(p.color >> 8 & 255), Float(p.color >> 16 & 255)) / 255
            let glass: Float = Style(rawValue: UInt8(p.meta & 255))?.windowed == true ? 1 : 0
            for i in 0...n {
                for j in 0...(n - i) {
                    let at = o + u * (Float(i) / Float(n)) + v * (Float(j) / Float(n)) + inward
                    let key = SIMD3<Int32>(Int32((at.x / size).rounded(.down)), Int32((at.y / size).rounded(.down)), Int32((at.z / size).rounded(.down)))
                    cells[key, default: Cell()].color += color
                    cells[key, default: Cell()].count += 1
                    cells[key, default: Cell()].glass += glass
                }
            }
            return false
        }

        /// Ink and window of each cube, so equal neighbours share a face.
        var kinds: [SIMD3<Int32>: Int] = [:]
        for (key, cell) in cells {
            let c = cell.color / cell.count
            let grey = Cartridge.light(c)
            let vivid = simd_clamp(P3(repeating: grey) + (c - P3(repeating: grey)) * 2.2, P3.zero, P3(1, 1, 1)) / max(0.25, c.max())
            let best = Self.inks.indices.min { simd_distance_squared(Self.inks[$0], vivid) < simd_distance_squared(Self.inks[$1], vivid) }!
            kinds[key] = best * 2 + (cell.glass > cell.count * 0.5 ? 1 : 0)
        }
        let order = kinds.keys.sorted { ($0.y, $0.z, $0.x) < ($1.y, $1.z, $1.x) }
        for (way, along) in [(SIMD3<Int32>(0, 1, 0), SIMD3<Int32>(1, 0, 0)), (SIMD3(0, 0, 1), SIMD3(1, 0, 0)), (SIMD3(0, 0, -1), SIMD3(1, 0, 0)), (SIMD3(1, 0, 0), SIMD3(0, 0, 1)), (SIMD3(-1, 0, 0), SIMD3(0, 0, 1))] {
            func shows(_ key: SIMD3<Int32>, _ kind: Int) -> Bool { kinds[key] == kind && kinds[key &+ way] == nil }
            for key in order {
                let kind = kinds[key]!
                if !shows(key, kind) || shows(key &- along, kind) { continue }
                var end = key
                while shows(end &+ along, kind) { end = end &+ along }
                let (lo, hi) = (P3(Float(key.x), Float(key.y), Float(key.z)) * size, P3(Float(end.x + 1), Float(end.y + 1), Float(end.z + 1)) * size)
                let color = Self.inks[kind / 2]
                let glass = kind % 2 == 1
                if way.y == 1 {
                    b.slab(Rect(lo.x, lo.z, hi.x, hi.z), hi.y, color, skin(.top, size))
                } else if way.z != 0 {
                    let z = way.z > 0 ? hi.z : lo.z
                    b.wall(P2(way.z > 0 ? lo.x : hi.x, z), P2(way.z > 0 ? hi.x : lo.x, z), lo.y, hi.y, color, glass ? skin(.window, size * 2) : skin(.dots, size * 3))
                } else {
                    let x = way.x > 0 ? hi.x : lo.x
                    b.wall(P2(x, way.x > 0 ? hi.z : lo.z), P2(x, way.x > 0 ? lo.z : hi.z), lo.y, hi.y, color, glass ? skin(.window, size * 2) : skin(.lines, size * 3))
                }
            }
        }
    }

    // MARK: Streets

    override func street(_ road: Road, _ crossings: [(Float, Float)]) {
        for part in cutInterval(road.from, road.to, crossings.map { ($0.0 - $0.1 - 0.4, $0.0 + $0.1 + 0.4) }) where part.1 - part.0 > 4 {
            for a in stride(from: part.0 + 1, to: part.1 - 2, by: road.major ? 4 : 8) { for z in road.ways { b.slab(road.alongX ? Rect(a, z - 0.25, a + 1.5, z + 0.25) : Rect(z - 0.25, a, z + 0.25, a + 1.5), 0.02, hex(road.major ? 0xFFFF20 : 0x2040FF)) } }
        }
        city.along(road, crossings, road.major ? 9 : 14) { p, q, yaw in
            plant(.lamp, p.x, p.y, yaw: yaw, tint: ink())
            city.light(q.x, q.y, 6, P3(0.8, 0.8, 1))
        }
        city.sidewalks(road)
    }

    // MARK: Blocks

    override func block(_ r: Rect, _ zone: District, _ far: Bool) {
        b.box(r.cx, 0, r.cz, r.w, 0.14, r.d, hex(0x9020C0), top: white, roof: skin(.floor, 4))
        if r.short < 5.5 { return scatter(r.grown(-1), Int(r.w * r.d * 0.03)) { x, z in tree(x, z) } }
        if zone == .butanta || city.random.chance(0.06) { return wood(r.grown(-0.8)) }
        if r.short > 13 && city.town.clearance(r) > 14 && city.random.chance(0.1) { return city.random.chance(0.5) ? maze(r.grown(-1.2)) : castle(r.grown(-1.2)) }
        city.lots(r.grown(-0.7), max(6.5, City.lot(zone) * 1.05)) { lot in
            let (_, height) = city.rise(lot, zone)
            let (w, d) = (max(1, Float(Int((lot.w - 0.7) / unit))) * unit, max(1, Float(Int((lot.d - 0.7) / unit))) * unit)
            let body = Rect(lot.cx - w / 2, lot.cz - d / 2, lot.cx + w / 2, lot.cz + d / 2)
            let h = max(1, (height / unit).rounded()) * unit
            let c = ink()
            city.mass(body, h * 0.7)
            if h < 5 {
                switch city.random.int(0, 4) {
                case 0: stairs(body, c)
                case 1: gate(body, 4, c)
                case 2: field(body, c)
                case 3: wood(body)
                default: hut(body, h, c)
                }
                return
            }
            switch city.random.int(0, 8) {
            case 0: ziggurat(body, h, c)
            case 1: gate(body, h, c)
            case 2: stilts(body, h, c)
            case 3: stairs(body, c, h)
            case 4: stack(body, h, c)
            default: keep(body, h, c)
            }
        }
    }

    private func hut(_ r: Rect, _ h: Float, _ c: P3) {
        cubes(r.cx, 0.14, r.cz, r.w, h, r.d, c, .arch)
        if r.short >= 4 { cubes(r.cx, 0.14 + h, r.cz, r.w - 2, 2, r.d - 2, c) }
    }

    /// Tower of cubes with a band of windows every other floor and something on the roof.
    private func keep(_ r: Rect, _ h: Float, _ c: P3) {
        let art: Art? = city.random.pick([Art.window, Art.window, Art.brick, nil, nil])
        cubes(r.cx, 0.14, r.cz, r.w, h, r.d, c, art)
        let y = 0.14 + h
        switch city.random.int(0, 4) {
        case 0:
            for i in stride(from: r.x0 + 1, to: r.x1, by: 4) { for z in [r.z0 + 1, r.z1 - 1] { cubes(i, y, z, 2, 2, 2, c) } }
        case 1:
            let over = r.grown(-min(2, r.short / 2 - 1))
            cubes(over.cx, y, over.cz, over.w, 2, over.d, c)
            cubes(over.cx, y + 2, over.cz, 2, 4, 2, c)
        case 2: lifts.append((P3(r.cx, y + 1, r.cz), c))
        case 3: balls.append(P3(r.cx, y, r.cz))
        default: for (x, z) in [(r.x0 + 1, r.z0 + 1), (r.x1 - 1, r.z0 + 1), (r.x0 + 1, r.z1 - 1), (r.x1 - 1, r.z1 - 1)] { cubes(x, y, z, 2, 2, 2, c) }
        }
    }

    private func ziggurat(_ r: Rect, _ h: Float, _ c: P3) {
        var (y, step): (Float, Rect) = (0.14, r)
        while step.short > 1 && y < h {
            let tall = max(2, ((h / max(1, r.short / 4)) / unit).rounded() * unit)
            cubes(step.cx, y, step.cz, step.w, tall, step.d, c)
            y += tall
            step = step.grown(-1)
        }
    }

    private func gate(_ r: Rect, _ h: Float, _ c: P3) {
        let wide = r.w >= r.d
        for s in [-1, 1] as [Float] {
            wide ? cubes(r.cx + s * (r.w / 2 - 1), 0.14, r.cz, 2, h - 2, r.d, c, .brick) : cubes(r.cx, 0.14, r.cz + s * (r.d / 2 - 1), r.w, h - 2, 2, c, .brick)
        }
        cubes(r.cx, h - 1.86, r.cz, r.w, 2, r.d, c, under: true)
        if r.short >= 4 { cubes(r.cx, h + 0.14, r.cz, 2, 2, 2, c) }
    }

    private func stilts(_ r: Rect, _ h: Float, _ c: P3) {
        let foot = min(4, h * 0.4)
        for x in [r.x0 + 0.5, r.x1 - 0.5] { for z in [r.z0 + 0.5, r.z1 - 0.5] { b.box(x, 0.14, z, 1, foot, 1, white, skin(.lines, 1), front: skin(.dots, 1)) } }
        cubes(r.cx, 0.14 + foot, r.cz, r.w, ((h - foot) / 2).rounded() * 2, r.d, c, .window, under: true)
        balls.append(P3(r.cx, 0.14, r.cz))
    }

    private func stairs(_ r: Rect, _ c: P3, _ h: Float = 6) {
        let n = max(2, Int(r.w / unit))
        for k in 0..<n {
            let tall = max(1, (h * Float(n - k) / Float(n) / 1).rounded())
            cubes(r.x0 + (Float(k) + 0.5) * r.w / Float(n), 0.14, r.cz, r.w / Float(n), tall, r.d, k % 2 == 0 ? c : white)
        }
    }

    /// Blocks of several sizes piled up.
    private func stack(_ r: Rect, _ h: Float, _ c: P3) {
        var y: Float = 0.14
        while y < h {
            let tall = city.random.pick([2, 2, 4] as [Float])
            let k = city.random.pick([0, 0, -1] as [Float])
            let g = r.short > 3 ? r.grown(k) : r
            cubes(g.cx, y, g.cz, g.w, tall, g.d, c, city.random.pick([Art.window, .brick, nil]), under: true)
            y += tall
        }
    }

    private func field(_ r: Rect, _ c: P3) {
        for x in stride(from: r.x0 + 1, to: r.x1, by: 4) { for z in stride(from: r.z0 + 1, to: r.z1, by: 4) { city.random.chance(0.4) ? plant(Self.spikes, x, z, y: 0.14, tint: c) : cubes(x, 0.14, z, 2, city.random.pick([2, 2, 4]), 2, c) } }
    }

    private func castle(_ r: Rect) {
        let c = ink()
        let g = Rect(r.x0 + 1, r.z0 + 1, r.x0 + 1 + Float(Int((r.w - 2) / 2)) * 2, r.z0 + 1 + Float(Int((r.d - 2) / 2)) * 2)
        for (x, z) in [(g.x0 + 1, g.z0 + 1), (g.x1 - 1, g.z0 + 1), (g.x0 + 1, g.z1 - 1), (g.x1 - 1, g.z1 - 1)] {
            cubes(x, 0.14, z, 4, 8, 4, c, .brick)
            for (i, j) in [(-1, -1), (1, -1), (-1, 1), (1, 1)] as [(Float, Float)] { b.box(x + i * 1.5, 8.14, z + j * 1.5, 1, 1, 1, white, skin(.lines, 1), front: skin(.dots, 1)) }
        }
        for z in [g.z0 + 1, g.z1 - 1] { cubes(g.cx, 0.14, z, g.w - 6, 4, 2, c); for x in stride(from: g.x0 + 4, to: g.x1 - 3, by: 2) { b.box(x, 4.14, z, 1, 1, 1, white, skin(.lines, 1), front: skin(.dots, 1)) } }
        for x in [g.x0 + 1, g.x1 - 1] { cubes(x, 0.14, g.cz, 2, 4, g.d - 6, c); for z in stride(from: g.z0 + 4, to: g.z1 - 3, by: 2) { b.box(x, 4.14, z, 1, 1, 1, white, skin(.lines, 1), front: skin(.dots, 1)) } }
        ziggurat(Rect(g.cx - 3, g.cz - 3, g.cx + 3, g.cz + 3), 12, ink())
        balls.append(P3(g.cx + 5, 0.14, g.cz + 1))
        city.mass(g, 6)
    }

    private func maze(_ r: Rect) {
        let c = ink()
        let (nx, nz) = (Int(r.w / 2), Int(r.d / 2))
        for i in 0..<nx {
            for j in 0..<nz {
                let rim = i == 0 || j == 0 || i == nx - 1 || j == nz - 1
                let gap = (i == nx / 2 && j == nz - 1) || (j == nz / 2 && i == nx - 1)
                let inner = i % 2 == 0 && j % 2 == 0 || (i % 2 == 0 || j % 2 == 0) && city.random.chance(0.45)
                if !gap && (rim || inner) { cubes(r.x0 + Float(i) * 2 + 1, 0.14, r.z0 + Float(j) * 2 + 1, 2, rim ? 4 : 2, 2, c, rim ? .brick : nil) }
            }
        }
        for _ in 0..<3 { plant(Self.wizard, r.x0 + Float(city.random.int(1, max(1, nx / 2 - 1))) * 4 - 1, r.z0 + Float(city.random.int(1, max(1, nz / 2 - 1))) * 4 - 1, y: 0.14, tint: hex(0xFFFF20)) }
    }

    private func tree(_ x: Float, _ z: Float) { plant(city.random.pick([Prop.roundTree, .wideTree, .tallTree]), x, z, y: 0.14) }

    private func wood(_ r: Rect) {
        b.slab(r, 0.16, white, skin(.grass, 4))
        for x in stride(from: r.x0 + 1.4, to: r.x1 - 1, by: 3) { for z in stride(from: r.z0 + 1.4, to: r.z1 - 1, by: 3) where city.random.chance(0.6) { tree(x, z) } }
    }

    // MARK: Motion

    override func emit(_ t: Float, _ put: (Prop, Instance) -> Void) {
        for n in 0..<18 {
            let road = city.town.avenues[n % city.town.avenues.count]
            let side: Float = n % 2 == 0 ? 1 : -1
            for k in 0..<5 {
                let s = wrap(t * (2.2 + Float(n % 3) * 0.5) * side + Float(k) * 5 + Float(n * 71), 560) - 280
                let edge = road.center + side * (road.half + 2.6)
                let p = road.alongX ? P2(s, edge) : P2(edge, s)
                if city.town.taken(p.x, p.y) || city.town.sea?(p.x, p.y) == true { continue }
                let yaw: Float = road.alongX ? (side > 0 ? 0 : .pi) : (side > 0 ? -.pi / 2 : .pi / 2)
                put(Self.ants[Int(t * 5 + Float(k)) & 1], Instance(p.x, 0.14, p.y, yaw: yaw, tint: Self.inks[[1, 5, 2, 3][n % 4]], scale: 1.5))
            }
        }
        for (n, (p, c)) in lifts.enumerated() { put(Self.lift, Instance(p.x, p.y + (sinf(t * 0.8 + Float(n)) + 1) * 2, p.z, tint: c)) }
        for (n, p) in balls.enumerated() { put(Self.spikes, Instance(p.x, p.y + abs(sinf(t * 1.9 + Float(n) * 1.3)) * 2.4, p.z, tint: Self.inks[n % 7])) }
    }

    // MARK: Models

    override func mesh(_ prop: Prop) -> Builder {
        let m = Builder()
        let dye = Skin(.paint)
        let (green, black) = (hex(0x20FF20), P3(0.01, 0.01, 0.02))
        func cube(_ x: Float, _ y: Float, _ z: Float, _ w: Float, _ h: Float, _ d: Float, _ c: P3, _ art: Art = .dots) {
            m.box(x, y, z, w, h, d, c, .tile(art == .dots ? Art.lines.rawValue : art.rawValue, 2), front: .tile(art.rawValue, 2), roof: .tile(Art.top.rawValue, 2), under: true)
        }
        switch prop {
        case .roundTree:
            m.box(0, 0, 0, 0.5, 1, 0.5, hex(0xFF2020))
            cube(0, 1, 0, 2, 2, 2, green, .leaf)
        case .wideTree:
            m.box(0, 0, 0, 0.5, 1, 0.5, hex(0xFF2020))
            cube(0, 1, 0, 2.6, 1, 2.6, green, .leaf)
            cube(0, 2, 0, 1.4, 1, 1.4, green, .leaf)
        case .tallTree:
            m.box(0, 0, 0, 0.5, 0.8, 0.5, hex(0xFF2020))
            for (y, w) in [(0.8, 2), (1.8, 1.4), (2.8, 0.8)] as [(Float, Float)] { cube(0, y, 0, w, 1, w, green, .leaf) }
        case .palm:
            m.box(0, 0, 0, 0.5, 3, 0.5, hex(0xFFFF20))
            m.box(0, 3, 0, 2.6, 0.5, 0.6, green, under: true)
            m.box(0, 3, 0, 0.6, 0.5, 2.6, green, under: true)
        case .lamp:
            m.box(0, 0, 0, 0.35, 2, 0.35, white)
            m.box(0, 2, 0, 0.9, 0.9, 0.9, white, Skin(.lantern), top: white, roof: Skin(.lantern), under: true)
        case .signal:
            m.box(0, 0, 0, 0.3, 1.4, 0.3, white)
            m.box(0, 1.4, 0, 0.7, 1.1, 0.5, white, Skin(.signal))
        case .stall:
            m.box(0, 0, 0, 1.4, 1, 1, white, .tile(Art.arch.rawValue, 1.4, 1))
            m.box(0, 1, 0, 1.9, 0.5, 1.5, hex(0xFF30FF), under: true)
        case Self.ants[0], Self.ants[1]:
            let gait: Float = prop == Self.ants[0] ? 0.18 : -0.18
            m.box(-0.75, 0.4, 0, 0.85, 0.65, 0.75, white, dye, under: true)
            m.box(0, 0.45, 0, 0.55, 0.4, 0.45, white, dye, under: true)
            m.box(0.6, 0.45, 0, 0.6, 0.55, 0.6, white, dye, under: true)
            for z in [-0.18, 0.18] as [Float] { m.box(0.91, 0.72, z, 0.04, 0.16, 0.16, black); m.beam(P3(0.8, 0.95, z), P3(1.25, 1.35, z * 2.4), 0.12, white, dye) }
            for (k, x) in ([-0.25, 0, 0.25] as [Float]).enumerated() {
                for s in [-1, 1] as [Float] {
                    let swing = x * 2 + (k % 2 == 0 ? gait : -gait) * s
                    m.beam(P3(x, 0.6, s * 0.2), P3(x + swing * 0.5, 0.95, s * 0.75), 0.14, white, dye)
                    m.beam(P3(x + swing * 0.5, 0.95, s * 0.75), P3(x + swing, 0, s * 1.1), 0.14, white, dye)
                }
            }
        case Self.lift: cube(0, 0, 0, 2, 1, 2, white)
        case Self.spikes:
            m.box(0, 0.35, 0, 0.9, 0.9, 0.9, white, dye, under: true)
            for v in [P3(1, 0, 0), P3(-1, 0, 0), P3(0, 0, 1), P3(0, 0, -1), P3(0, 1, 0), P3(0, -1, 0)] { m.beam(P3(0, 0.8, 0) + v * 0.4, P3(0, 0.8, 0) + v * 0.85, 0.4, white, end: 0.04) }
        case .person: m.sprite(Art.hat.rawValue, density: 7, frames: 2, turns: false)
        case Self.wizard: m.sprite(Art.wizard.rawValue, density: 7)
        case .umbrella: m.box(0, 2.1, 0, 1.3, 0.3, 1.3, white, dye, under: true)
        case .car, .van, .moto:
            let long: Float = prop == .moto ? 0.7 : 1.5
            m.box(0, 0.1, 0, long, 0.42, prop == .moto ? 0.35 : 0.8, white, dye)
            if prop != .moto { m.box(prop == .van ? -0.2 : -0.1, 0.52, 0, prop == .van ? 1.1 : 0.7, 0.42, 0.7, black, top: white, roof: dye) } else { m.box(-0.1, 0.52, 0, 0.3, 0.45, 0.35, white) }
            m.box(long / 2, 0.2, 0, 0.05, 0.2, 0.3, white, Skin(.head))
        case .bus:
            m.box(0, 0.1, 0, 3, 1, 0.9, white, dye)
            m.box(0, 0.5, 0, 2.8, 0.35, 0.94, black)
        case .train:
            m.box(0, 0.1, 0, 4.4, 1.3, 1.1, white, dye)
            for x in [-1.6, -0.55, 0.55, 1.6] as [Float] { m.box(x, 0.6, 0, 0.7, 0.45, 1.14, black) }
        case .helicopter:
            m.box(0.1, 0, 0, 1.3, 0.9, 0.9, white, dye, under: true)
            m.box(0.6, 0.3, 0, 0.4, 0.4, 0.94, black)
            m.box(-1.2, 0.4, 0, 1.4, 0.3, 0.3, white, dye, under: true)
        case .rotor: for k in 0..<2 { m.at(0, 0, 0, yaw: Float(k) * .pi / 2) { m.box(0, 1, 0, 3, 0.15, 0.35, white, under: true) } }
        case .plane:
            // Saucer built of slabs.
            for (y, w, c) in [(-0.6, 3.2, 0xFF30FF), (0, 6.4, 0x20FFFF), (0.7, 4.4, 0x20FFFF)] as [(Float, Float, Int)] { m.box(0, y, 0, w, 0.7, w * 0.62, hex(c), under: true); m.box(0, y, 0, w * 0.62, 0.7, w, hex(c), under: true) }
            m.box(0, 1.4, 0, 2, 1.2, 2, hex(0xFFFF20), Skin(.neon), top: hex(0xFFFF20))
            for (x, z) in [(2.9, 0), (-2.9, 0), (0, 2.9), (0, -2.9)] as [(Float, Float)] { m.box(x, 0.15, z, 0.7, 0.4, 0.7, hex(0xFF2020), Skin(.beacon), under: true) }
        default: break
        }
        return m
    }

    override func cast(_ prop: Prop, _ instance: Instance, _ t: Float) -> (Prop, Instance)? {
        var i = instance
        let color = Self.inks[Int(wrap(i.extra.y * 1.7, 1) * 7) % 7]
        switch prop {
        case .person:
            if wrap(i.extra.y * 0.37, 1) > 0.6 { return nil }
            i.tint = P4(color, 1)
        case .car, .van, .moto:
            if !chosen(i, 0.55) { return nil }
            i.tint = P4(color, i.tint.w * 1.25)
        case .bus, .train, .helicopter, .umbrella: i.tint = P4(color, i.tint.w * 1.1)
        case .kite, .vulture, .capybara: return nil
        default: break
        }
        return (prop, i)
    }
}

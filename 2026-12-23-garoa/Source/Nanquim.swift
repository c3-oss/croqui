import Foundation
import simd

extension Cartridge {
    static let nanquim = Cartridge(
        name: "nanquim", note: "um bit, preto ou papel", lines: 496,
        colors: [0x1B1E2C, 0xF1E9D2].map(hex),
        guise: Guise(
            grade: P4(1.2, 0.62, 0, 0.72), line: P4(0, 1, 1, 0.5), shade: P4(0, 0.35, 0.4, 0),  water: P4(0.03, 0.03, 0.03, 0.95), display: P4(0, 0, 0, 0), pattern: P4(8, 0, 0, 1)),
        kit: Nanquim.self,
        weather: { a in
            a.fog *= 0.8
            a.mist *= 0.3
            a.sunColor = max(a.sunColor, P3(repeating: 0.85) * a.night)
            a.sky = max(a.sky * 1.3, P3(repeating: 0.3))
            a.ground = max(a.ground * 1.3, P3(repeating: 0.22))
            a.exposure = mix(a.exposure, 0.85, a.night)
        })
}

/// The town as an engraver would have drawn it in 1900: townhouses, trams, carriages, gas lamps and coffee fields.
final class Nanquim: Kit {
    override var coarse: Float { 1.6 }
    override var crowd: Float { 130 }
    override var headlights: Bool { false }

    private static let lady = Prop.own(0), smoke = Prop.own(1), boat = Prop.own(2), coffee = Prop.own(3), statue = Prop.own(4), pole = Prop.own(5), bandstand = Prop.own(6), well = Prop.own(7)
    override var extras: [Prop] { (0..<8).map(Prop.own) }

    private var stacks: [P3] = []
    private var special = 0
    private let (black, grey) = (hex(0x101010), hex(0x8A8A8A))

    // MARK: Pictures

    private enum Art: Int { case cobble, flags, lawn, sea, slates, arched, pediment, bricks, plain, door, arcade, planks, iron, soil, man, lady }

    private static func plate(_ rows: [String], _ back: Int = 0xFFFFFF) -> Tile {
        Tile(rows.count, back) { t in for (y, row) in rows.enumerated() { for (x, c) in row.enumerated() where c == "#" { t.dot(x, y, hex(0x0A0A0A)) } } }
    }

    override var tiles: [Tile] {
        func sparse(_ n: Int, _ marks: [(Int, Int, Int, Int)]) -> Tile { Tile(n, 0xFFFFFF) { t in for (x, y, w, h) in marks { t.box(x, y, w, h, 0x0A0A0A) } } }
        func window(_ rows: [String]) -> Tile {
            var t = Self.plate(rows)
            t.shine = t.shine.indices.map { i in (4..<12).contains(i % 16) && (4..<13).contains(i / 16) && t.color[i].x < 0.1 ? P3(1, 0, 0.37) : .zero }
            return t
        }
        // Sidewalks stay the colour of paper in the shade too, between the ink of the streets and of the walls.
        let flags = Tile(32) { t in
            t.neon(0, 0, 32, 32, 0xFFFFFF)
            for (x, y) in [(4, 3), (22, 11), (10, 20), (27, 28)] { t.box(x, y, 3, 1, 0x0A0A0A) }
        }
        let ink: [Character: Ink] = ["#": Ink(color: 0x060606), "o": Ink(color: 0xFFFFFF)]
        let man = Tile.figure(
            ["...####...", "...####...", "...####...", ".########.", "...#oo#...", "...#oo#...", "....##....", "..######..", ".########.", ".###oo###.", ".#.#oo#.##", ".#.####.##", ".o.####.o#", "...####..#"],
            back: ["...####...", "...####...", "...####...", ".########.", "...####...", "...#oo#...", "....##....", "..######..", ".########.", ".########.", ".#.####.##", ".#.####.##", ".o.####.o#", "...####..#"],
            legs: [["...#..#..#", "...#..#..#", "..##..##.."], ["....##...#", "....##...#", "....###..."]], ink)
        let lady = Tile.figure(
            [".....####.....", "...##oo#o##...", "..#oo#oo#oo#..", ".#oo#ooo#ooo#.", "##############", "......#..#....", ".....###.#....", "....#####.....", ".....#oo##....", ".....#oo##....", "......###.....", ".....#oo##....", "....#oooo##...", ".....#oo#.....", ".....####.....", "....#oooo#....", "...#oo#oo#....", "...#oo#ooo#...", "..#oo#oo#o#...", "..#oo#oo#oo#..", "..##########.."],
            legs: [[]], ink)
        return [
            sparse(32, [(3, 4, 3, 1), (2, 5, 1, 2), (20, 9, 3, 1), (19, 10, 1, 2), (9, 20, 3, 1), (8, 21, 1, 2), (26, 27, 3, 1), (25, 28, 1, 2)]),
            flags,
            sparse(32, [(4, 5, 1, 2), (6, 4, 1, 3), (8, 5, 1, 2), (20, 14, 1, 2), (22, 13, 1, 3), (11, 24, 1, 2), (13, 23, 1, 3), (27, 28, 1, 2)]),
            sparse(32, [(2, 3, 9, 1), (13, 4, 5, 1), (18, 10, 10, 1), (5, 15, 12, 1), (22, 20, 7, 1), (1, 26, 6, 1), (12, 27, 11, 1)]),
            Self.plate(["########", "...#....", "...#....", "...#....", "########", ".......#", ".......#", ".......#"]),
            window(["################", "................", ".....######.....", "....########....", "...###.##.###...", "...###.##.###...", "...##########...", "...###.##.###...", "...###.##.###...", "...###.##.###...", "...##########...", "..############..", "..#.#.#..#.#.#..", "..#.#.#..#.#.#..", "..############..", "................"]),
            window(["################", "#.#.#.#.#.#.#.#.", "................", ".......##.......", ".....##..##.....", "...##......##...", "...##########...", "....##.##.##....", "....##.##.##....", "....########....", "....##.##.##....", "....##.##.##....", "....########....", "...##########...", "................", "................"]),
            window(["################", "......#.......#.", "......#.......#.", "################", "..############..", "..#..######..#..", "####.##..##.####", "...#.##..##.#...", "...#.######.#...", "####.##..##.####", "..#..##..##..#..", "..#..######..#..", "################", "......#.......#.", "......#.......#.", "################"]),
            window(["################", "................", "................", "....########....", "....#......#....", "....#.####.#....", "....#.####.#....", "....#......#....", "....#.####.#....", "....#.####.#....", "....#......#....", "....########....", "...##########...", "................", "................", "................"]),
            Self.plate(["################", "################", "................", ".######..######.", ".#....#..######.", ".#.##.#..##..##.", ".#.##.#..##..##.", ".#....#..##..##.", ".######..######.", ".#.##.#..######.", ".#.##.#..##..##.", ".#.##.#..##..##.", ".#....#..##..##.", ".######..######.", "################", "#..#..#..#..#..#"]),
            Self.plate(["################", "................", "....########....", "..############..", ".##############.", ".##############.", ".##############.", ".##############.", ".##############.", ".##############.", ".##############.", ".##############.", ".##############.", ".##############.", ".##############.", "################"]),
            Self.plate(["#...#...", "#...#...", "#...#...", "#...####", "#...#...", "#...#...", "####...#", "#...#..."]),
            Self.plate(["########", "#..##..#", "#.#..#.#", "##....##", "##....##", "#.#..#.#", "#..##..#", "########"]),
            sparse(16, [(0, 2, 16, 1), (0, 7, 9, 1), (4, 12, 12, 1)]),
            man, lady,
        ]
    }

    override var covers: [Style: Cover] {
        var all = Kit.cover([.punched, .balcony, .brickhome, .arches], Cover(Art.arched.rawValue, 1, 1))
        for style in [.ribbon, .brise, .fins, .shop] as [Style] { all[style] = Cover(Art.pediment.rawValue, 1, 1) }
        for style in [.curtain, .holes, .shutter] as [Style] { all[style] = Cover(Art.plain.rawValue, 1, 1) }
        for style in [.tile, .shed] as [Style] { all[style] = Cover(Art.slates.rawValue, 1.4) }
        all[.brick] = Cover(Art.plain.rawValue, 2.8)
        all[.asphalt] = Cover(Art.cobble.rawValue, 5)
        all[.paving] = Cover(Art.flags.rawValue, 5)
        all[.paulista] = Cover(Art.flags.rawValue, 5)
        all[.grass] = Cover(Art.lawn.rawValue, 5)
        all[.pitch] = Cover(Art.lawn.rawValue, 5)
        all[.water] = Cover(Art.sea.rawValue, 6)
        all[.pool] = Cover(Art.sea.rawValue, 6)
        return all
    }

    private func skin(_ art: Art, _ w: Float = 2.8, _ h: Float? = nil) -> Skin { .tile(art.rawValue, w, h) }

    // MARK: Streets

    override func street(_ road: Road, _ crossings: [(Float, Float)]) {
        if road.major {
            let shift = road.split ? road.median - 0.8 : 0
            for part in cutInterval(road.from, road.to, []) where part.1 - part.0 > 3 {
                for z in [-2.1 - shift, -1.2 - shift, 1.2 + shift, 2.1 + shift] { b.slab(road.alongX ? Rect(part.0, road.center + z - 0.08, part.1, road.center + z + 0.08) : Rect(road.center + z - 0.08, part.0, road.center + z + 0.08, part.1), 0.02, white) }
            }
            for side in [-1.65 - shift, 1.65 + shift] { b.beam(road.alongX ? P3(road.from, 4.3, road.center + side) : P3(road.center + side, 4.3, road.from), road.alongX ? P3(road.to, 4.3, road.center + side) : P3(road.center + side, 4.3, road.to), 0.07, black) }
        }
        city.along(road, crossings, road.major ? 7 : 12) { p, q, yaw in
            if road.major && city.random.chance(0.45) { return plant(Self.pole, p.x, p.y, yaw: yaw) }
            plant(.lamp, p.x, p.y, yaw: yaw)
            city.light(q.x, q.y, 6, P3(1, 0.9, 0.7))
        }
        city.sidewalks(road)
    }

    // MARK: Blocks

    override func block(_ r: Rect, _ zone: District, _ far: Bool) {
        b.box(r.cx, 0, r.cz, r.w, 0.14, r.d, white, roof: skin(.flags, 5))
        if r.short < 5.5 { return trees(r.grown(-1), 0.06) }
        if zone == .butanta || (far && city.random.chance(0.55)) { return farm(r.grown(-0.6)) }
        if city.random.chance(0.05) { return square(r.grown(-0.6)) }
        let limit = city.town.clearance(r)
        if r.short > 13 && limit > 11 && city.random.chance(0.14) {
            special += 1
            switch special % 4 {
            case 0: return church(r.grown(-1))
            case 1: return market(r.grown(-1))
            case 2: return theatre(r.grown(-1.2))
            default: return gasworks(r.grown(-1))
            }
        }
        city.lots(r.grown(-0.8), max(5.6, City.lot(zone) * 0.95)) { lot in
            let (kind, height) = city.rise(lot, zone)
            switch kind {
            case .house, .brick: city.random.chance(0.6) ? villa(lot) : townhouse(lot, 5.6)
            case .shed: works(lot)
            case .parking, .crane: trees(lot.grown(-0.8), 0.08)
            case .shop: townhouse(lot, 5.6)
            default: townhouse(lot, min(16.8, max(5.6, height * 0.8)))
            }
        }
    }

    private func trees(_ r: Rect, _ density: Float) {
        scatter(r, Int(r.w * r.d * density)) { x, z in plant(city.random.pick([Prop.roundTree, .roundTree, .wideTree, .tallTree, .palm]), x, z, y: 0.14, yaw: city.random.range(0, tau), scale: city.random.range(0.8, 1.2)) }
    }

    private func chimney(_ x: Float, _ z: Float, _ y: Float, _ h: Float, _ smoking: Float) {
        b.box(x, y, z, 0.7, h, 0.5, white, skin(.bricks, 1.4))
        b.box(x, y + h, z, 0.9, 0.18, 0.7, white, under: true)
        for s in [-0.2, 0.2] as [Float] { b.box(x + s, y + h + 0.18, z, 0.2, 0.4, 0.2, black) }
        if city.random.chance(smoking) { stacks.append(P3(x, y + h + 0.7, z)) }
    }

    /// Doors and shops below, tall windows above, a cornice and a steep roof with dormers.
    private func townhouse(_ lot: Rect, _ h: Float) {
        let r = lot.grown(-0.22)
        let floors = max(2, Int((h / 2.8).rounded()))
        let y: Float = 0.14
        let art = city.random.pick([Art.arched, .arched, .pediment, .pediment, .bricks, .plain])
        let top = y + Float(floors) * 2.8
        b.box(r.cx, y, r.cz, r.w, 2.8, r.d, white, skin(city.random.chance(0.6) ? .door : .arcade), open: true)
        b.box(r.cx, y + 2.7, r.cz, r.w + 0.3, 0.22, r.d + 0.3, white, under: true)
        b.box(r.cx, y + 2.8, r.cz, r.w, top - y - 2.8, r.d, white, skin(art), open: true)
        b.box(r.cx, top, r.cz, r.w + 0.6, 0.35, r.d + 0.6, white, under: true)
        city.mass(r, top)
        let up = top + 0.35
        let rise = min(2.4, r.short * 0.4)
        switch city.random.int(0, 3) {
        case 0, 1: // mansard
            let g = r.grown(-rise * 0.35)
            b.taper(r, g, up, up + rise, white, skin(.slates, 1.4), roof: skin(.flags, 5))
            for x in stride(from: r.x0 + 1.4, to: r.x1 - 0.8, by: 2.8) { dormer(x, r.z1 - 0.35, up, false) }
            for z in stride(from: r.z0 + 1.4, to: r.z1 - 0.8, by: 2.8) { dormer(r.x1 - 0.35, z, up, true) }
            chimney(g.x0 + 0.6, g.cz, up + rise, 1.3, 0.12)
            for z in [g.z0, g.z1] { b.beam(P3(g.x0, up + rise + 0.3, z), P3(g.x1, up + rise + 0.3, z), 0.08, black) }
        case 2: // hipped
            b.gable(r.cx, up, r.cz, r.w + 0.5, rise * 1.1, r.d + 0.5, white, skin(.slates, 1.4), hip: min(r.w, r.d) * 0.3, turned: r.d > r.w)
            chimney(r.cx + r.w * 0.2, r.cz - r.d * 0.15, up + rise * 0.3, rise + 0.9, 0.12)
        default: // balustrade with urns
            merlons(r.grown(0.1), up, 0.32, 0.9, white)
            b.box(r.cx, up + 0.36, r.z1, r.w + 0.2, 0.16, 0.36, white, under: true)
            b.box(r.x1, up + 0.36, r.cz, 0.36, 0.16, r.d + 0.2, white, under: true)
            b.gable(r.cx, up, r.z1 - 0.2, min(3, r.w * 0.5), 1.5, 0.5, white, turned: true)
            chimney(r.cx, r.z0 + 0.8, up, 1.6, 0.12)
        }
        if city.random.chance(0.22) && r.short > 4 { // corner turret
            b.cylinder(r.x1 - 0.3, y + 2.8, r.z1 - 0.3, 1.1, 1.1, top - y - 1.4, white, skin(.plain, 1.7, 2.8), n: 10)
            b.cylinder(r.x1 - 0.3, top + 1.4, r.z1 - 0.3, 1.35, 1.35, 0.25, white, n: 10)
            city.random.chance(0.5) ? b.cylinder(r.x1 - 0.3, top + 1.65, r.z1 - 0.3, 1.3, 0.04, 2.8, white, skin(.slates, 1.4), n: 10) : b.dome(r.x1 - 0.3, top + 1.65, r.z1 - 0.3, 1.25, 1.7, 1.25, white, n: 10, rows: 4)
            b.beam(P3(r.x1 - 0.3, top + 3.2, r.z1 - 0.3), P3(r.x1 - 0.3, top + 5.4, r.z1 - 0.3), 0.1, black)
        }
        if city.random.chance(0.4) { for k in 0..<Int(r.w / 0.5) { b.taper(Rect(r.x0 + Float(k) * 0.5, r.z1, r.x0 + Float(k) * 0.5 + 0.5, r.z1 + 1), Rect(r.x0 + Float(k) * 0.5, r.z1, r.x0 + Float(k) * 0.5 + 0.5, r.z1 + 0.05), 1.8, 2.5, k % 2 == 0 ? black : white) } }
    }

    private func dormer(_ x: Float, _ z: Float, _ y: Float, _ turned: Bool) {
        b.at(x, y, z, yaw: turned ? .pi / 2 : 0) {
            b.box(0, 0.2, -0.2, 0.9, 1, 0.8, white)
            b.box(0, 0.35, 0.21, 0.5, 0.7, 0.03, black)
            b.gable(0, 1.2, -0.2, 1.15, 0.45, 1, white, turned: true)
        }
    }

    private func villa(_ lot: Rect) {
        let r = lot.grown(-0.3)
        fence(r, 0.14, 0.9, 1.3, black, post: 0.1)
        b.slab(r, 0.16, white, skin(.lawn, 5))
        let g = r.grown(-r.short * 0.2)
        b.box(g.cx, 0.14, g.cz, g.w, 2.8, g.d, white, skin(.pediment))
        b.gable(g.cx, 2.94, g.cz, g.w + 0.8, g.short * 0.42, g.d + 0.8, white, skin(.slates, 1.4), turned: g.d > g.w)
        b.box(g.cx, 2.2, g.z1 + 0.7, g.w * 0.7, 0.18, 1.4, white, under: true)
        for x in [-0.33, 0, 0.33] as [Float] { b.box(g.cx + x * g.w, 0.14, g.z1 + 1.3, 0.16, 2.1, 0.16, white) }
        chimney(g.cx + g.w * 0.28, g.cz, 2.9, g.short * 0.42 + 0.7, 0.2)
        plant(.palm, r.x1 - 0.7, r.z1 - 0.8, y: 0.16)
        plant(.roundTree, r.x0 + 0.8, r.z0 + 0.8, y: 0.16, scale: 0.8)
        city.mass(g, 3)
    }

    private func works(_ lot: Rect) {
        let r = lot.grown(-0.4)
        b.box(r.cx, 0.14, r.cz, r.w, 2.8, r.d, white, skin(.bricks), open: true)
        let n = max(2, Int(r.w / 2.2))
        for k in 0..<n {
            let x0 = r.x0 + Float(k) * r.w / Float(n)
            b.taper(Rect(x0, r.z0, x0 + r.w / Float(n), r.z1), Rect(x0, r.z0, x0 + 0.04, r.z1), 2.94, 4.4, white, skin(.slates, 1.4))
        }
        let h = city.random.range(8, 12)
        b.box(r.x1 - 1, 0.14, r.z0 + 1, 1.6, 3.6, 1.6, white, skin(.bricks))
        b.cylinder(r.x1 - 1, 3.7, r.z0 + 1, 0.62, 0.42, h - 3.6, white, skin(.bricks, 1.4), n: 10, top: black)
        b.cylinder(r.x1 - 1, h, r.z0 + 1, 0.6, 0.6, 0.3, white, n: 10, top: black)
        stacks.append(P3(r.x1 - 1, h + 0.5, r.z0 + 1))
        city.mass(r, 3)
    }

    private func church(_ r: Rect) {
        square(r)
        let (w, d) = (min(6, r.w * 0.45), min(12, r.d * 0.75))
        let x = r.cx
        let z = r.cz - 0.6
        b.box(x, 0.14, z, w, 5.6, d, white, skin(.arched))
        b.gable(x, 5.74, z, w + 0.6, w * 0.55, d + 0.6, white, skin(.slates, 1.4), turned: true)
        b.box(x, 0.14, z + d / 2 + 0.6, 2.8, 11.2, 2.8, white, skin(.arched))
        b.box(x, 11.3, z + d / 2 + 0.6, 3.2, 0.35, 3.2, white, under: true)
        b.cylinder(x, 8.6, z + d / 2 + 2.02, 0.01, 0.01, 0.01, black, n: 4)
        spire(Rect(x - 1.5, z + d / 2 - 0.9, x + 1.5, z + d / 2 + 2.1), 11.65, 5, white, skin(.slates, 1.4))
        b.beam(P3(x, 16.4, z + d / 2 + 0.6), P3(x, 18.2, z + d / 2 + 0.6), 0.14, black)
        b.beam(P3(x - 0.5, 17.5, z + d / 2 + 0.6), P3(x + 0.5, 17.5, z + d / 2 + 0.6), 0.14, black)
        city.mass(Rect(x - w / 2, z - d / 2, x + w / 2, z + d / 2), 7)
    }

    /// Iron and glass halls side by side.
    private func market(_ r: Rect) {
        let n = max(1, Int(r.d / 5.5))
        for k in 0..<n {
            let z = r.z0 + (Float(k) + 0.5) * r.d / Float(n)
            b.box(r.cx, 0.14, z, r.w, 2.8, r.d / Float(n) - 0.3, white, skin(.arcade), open: true)
            b.box(r.cx, 2.9, z, r.w + 0.4, 0.25, r.d / Float(n) - 0.1, white, under: true)
            b.vault(r.cx, 3.15, z, r.w, 2.3, r.d / Float(n) - 0.5, white, skin(.iron, 1.6), ends: white, n: 10)
            b.box(r.cx, 5.3, z, r.w * 0.8, 0.5, 0.9, white)
        }
        city.mass(r, 4)
        city.plaza(Rect(r.x0, r.z1, r.x1, r.z1 + 0.8), 5)
    }

    private func theatre(_ r: Rect) {
        for k in 0..<4 { let g = r.grown(-Float(k) * 0.35); b.box(g.cx, 0.14 + Float(k) * 0.25, g.cz, g.w, 0.25, g.d, white) }
        let g = r.grown(-2.4)
        b.box(g.cx, 1.1, g.cz, g.w, 5.6, g.d, white, skin(.arched))
        for x in stride(from: g.x0 + 0.4, through: g.x1 - 0.3, by: 1.5) { b.cylinder(x, 1.1, g.z1 + 1.1, 0.3, 0.25, 5.3, white, n: 8) }
        b.box(g.cx, 6.4, g.cz + 0.8, g.w + 0.5, 0.6, g.d + 2, white, under: true)
        b.gable(g.cx, 7, g.cz + 0.8, g.w + 0.5, 1.9, g.d + 2, white, skin(.slates, 1.4), turned: true)
        b.cylinder(g.cx, 7.6, g.cz - 0.6, g.short * 0.26, g.short * 0.26, 1.6, white, skin(.plain, 1.4, 1.6), n: 14)
        b.dome(g.cx, 9.2, g.cz - 0.6, g.short * 0.28, g.short * 0.3, g.short * 0.28, white, n: 14, rows: 5)
        for x in [r.x0 + 1, r.x1 - 1] { plant(Self.statue, x, r.z1 - 0.9, y: 0.6) }
        city.plaza(Rect(r.x0, r.z1 - 1, r.x1, r.z1), 6, y: 0.6)
        city.mass(g, 7)
    }

    private func gasworks(_ r: Rect) {
        fence(r, 0.14, 1, 1.6, black)
        let radius = min(r.w, r.d) * 0.3
        for (x, k) in [(-0.22, 1), (0.27, 0.75)] as [(Float, Float)] {
            let (cx, q) = (r.cx + x * r.w, radius * k)
            b.cylinder(cx, 0.14, r.cz, q, q, 5 * k, white, skin(.planks, 2.8), n: 18, top: white)
            b.dome(cx, 0.14 + 5 * k, r.cz, q, 0.8, q, white, n: 18, rows: 2)
            for a in 0..<8 {
                let (u, v) = (Float(a) * tau / 8, Float(a + 1) * tau / 8)
                let (p, s) = (P3(cx + cosf(u) * (q + 0.4), 0, r.cz + sinf(u) * (q + 0.4)), P3(cx + cosf(v) * (q + 0.4), 0, r.cz + sinf(v) * (q + 0.4)))
                b.beam(p, p + P3(0, 8 * k, 0), 0.2, black)
                for y in [4, 8] as [Float] { b.beam(p + P3(0, y * k, 0), s + P3(0, y * k, 0), 0.12, black) }
            }
        }
        works(Rect(r.x0 + 0.5, r.z0 + 0.3, r.x1 - 0.5, r.z0 + r.d * 0.16 + 1))
        city.mass(r.grown(-2), 4)
    }

    private func square(_ r: Rect) {
        b.slab(r, 0.16, white, skin(.lawn, 5))
        for a in 0..<4 { b.at(r.cx, 0, r.cz, yaw: Float(a) * .pi / 2 + .pi / 4) { b.slab(Rect(1.5, -0.6, r.short * 0.62, 0.6), 0.17, white, skin(.flags, 5)) } }
        fence(r, 0.14, 0.8, 1.6, black, post: 0.1)
        if special % 4 != 0 || city.random.chance(0.4) { plant(Self.bandstand, r.cx, r.cz, y: 0.16) }
        scatter(r.grown(-1), Int(r.w * r.d * 0.05)) { x, z in if hypotf(x - r.cx, z - r.cz) > r.short * 0.34 { plant(city.random.pick([Prop.roundTree, .palm, .tallTree]), x, z, y: 0.16, scale: city.random.range(0.8, 1.2)) } }
        city.plaza(r.grown(-2), 7)
    }

    /// Coffee in rows around a farmhouse.
    private func farm(_ r: Rect) {
        b.slab(r, 0.16, white, skin(.soil, 4))
        let yard = Rect(r.cx - 3.4, r.cz - 3.4, r.cx + 3.4, r.cz + 3.4)
        for z in stride(from: r.z0 + 1, to: r.z1 - 0.5, by: 1.9) { for x in stride(from: r.x0 + 1, to: r.x1 - 0.5, by: 1.5) where !yard.contains(x, z) { plant(Self.coffee, x, z, y: 0.16, yaw: city.random.range(0, tau), scale: city.random.range(0.85, 1.15)) } }
        if r.short > 9 {
            villa(yard)
            plant(Self.well, r.cx + 4.2, r.cz + 1, y: 0.16)
        }
        city.plaza(r.grown(-1), 3)
    }

    // MARK: Motion

    override func emit(_ t: Float, _ put: (Prop, Instance) -> Void) {
        for (n, p) in stacks.enumerated() {
            for k in 0..<4 {
                let a = wrap(t * 0.17 + Float(k) / 4 + Float(n) * 0.23, 1)
                put(Self.smoke, Instance(p.x + a * 2.6 + sinf(a * 6 + Float(n)) * 0.3, p.y + a * 3.6, p.z - a, scale: 0.25 + a * 0.8))
            }
        }
        for n in 0..<(city.town.channel == nil ? 0 : 9) {
            let (way, water): (Float, _) = (n % 2 == 0 ? 1 : -1, city.town.channel!)
            let s = wrap(t * (1.1 + Float(n % 3) * 0.3) * way + Float(n) * 66, 590) - 295
            put(Self.boat, Instance(s, water.y + sinf(t * 1.2 + Float(n)) * 0.08, water.z + way * 3.4, yaw: way > 0 ? 0 : .pi, scale: 1.3))
        }
        for n in 0..<5 {
            let s = wrap(t * 1.3 + Float(n) * 117, 560) - 280
            put(.helicopter, Instance(s, 25 + Float(n % 3) * 5 + sinf(t * 0.4 + Float(n)) * 1.2, Float(n * 89 % 380) - 180, scale: 1.7))
        }
    }

    // MARK: Models

    override func mesh(_ prop: Prop) -> Builder {
        let m = Builder()
        func wheel(_ x: Float, _ z: Float, _ r: Float) {
            for k in 0..<8 { let (a, c) = (Float(k) * tau / 8, Float(k + 1) * tau / 8); m.beam(P3(x + cosf(a) * r, r + sinf(a) * r, z), P3(x + cosf(c) * r, r + sinf(c) * r, z), 0.09, black) }
            for k in 0..<2 { let a = Float(k) * .pi / 2 + 0.4; m.beam(P3(x - cosf(a) * r, r - sinf(a) * r, z), P3(x + cosf(a) * r, r + sinf(a) * r, z), 0.05, black) }
        }
        func horse(_ x: Float, _ z: Float) {
            m.box(x, 0.55, z, 0.85, 0.42, 0.34, black)
            m.beam(P3(x + 0.35, 0.8, z), P3(x + 0.65, 1.25, z), 0.24, black)
            m.box(x + 0.78, 1.1, z, 0.36, 0.2, 0.2, black)
            for (i, j) in [(-0.33, -0.11), (0.33, -0.11), (0.28, 0.11), (-0.28, 0.11)] as [(Float, Float)] { m.beam(P3(x + i, 0.6, z + j), P3(x + i * 1.2, 0, z + j), 0.1, black) }
            m.beam(P3(x - 0.42, 0.9, z), P3(x - 0.62, 0.45, z), 0.1, black)
        }
        switch prop {
        case .roundTree:
            m.beam(.zero, P3(0.05, 1.1, 0), 0.2, black)
            for (x, y, z, r) in [(0, 1.0, 0, 0.85), (0.5, 0.9, 0.35, 0.55), (-0.45, 1.05, 0.25, 0.55)] as [(Float, Float, Float, Float)] { m.dome(x, y, z, r, r * 1.05, r, white, n: 8, rows: 3); m.cylinder(x, y - r * 0.4, z, r * 0.55, r, r * 0.4, grey, n: 8) }
        case .wideTree:
            m.beam(.zero, P3(0, 1.4, 0), 0.24, black)
            for (x, y, r) in [(0, 1.5, 1.2), (0.3, 2.1, 0.7)] as [(Float, Float, Float)] { m.dome(x, y, 0, r, r * 0.55, r, white, n: 9, rows: 3); m.cylinder(x, y - 0.25, 0, r * 0.6, r, 0.25, grey, n: 9) }
        case .tallTree:
            m.beam(.zero, P3(0, 0.6, 0), 0.18, black)
            m.cylinder(0, 0.5, 0, 0.45, 0.42, 1.6, white, n: 8)
            m.cylinder(0, 2.1, 0, 0.42, 0.03, 1.4, white, n: 8)
        case .palm:
            m.beam(.zero, P3(0.1, 3, 0), 0.17, white)
            for k in 0..<8 { let a = Float(k) * tau / 8; m.beam(P3(0.1, 3, 0), P3(0.1 + cosf(a) * 0.6, 3.3, sinf(a) * 0.6), 0.14, black); m.beam(P3(0.1 + cosf(a) * 0.6, 3.3, sinf(a) * 0.6), P3(0.1 + cosf(a) * 1.15, 2.7, sinf(a) * 1.15), 0.14, black, end: 0.04) }
        case Self.coffee: m.dome(0, 0, 0, 0.55, 0.75, 0.55, grey, n: 7, rows: 3)
        case .lamp:
            m.box(0, 0, 0, 0.3, 0.3, 0.3, black)
            m.beam(P3(0, 0.3, 0), P3(0, 2.2, 0), 0.11, black)
            m.box(0, 1.9, 0, 0.6, 0.07, 0.07, black)
            m.taper(Rect(-0.14, -0.14, 0.14, 0.14), Rect(-0.24, -0.24, 0.24, 0.24), 2.2, 2.7, white, Skin(.lantern))
            m.taper(Rect(-0.3, -0.3, 0.3, 0.3), Rect(-0.05, -0.05, 0.05, 0.05), 2.7, 3, black)
        case Self.pole:
            m.beam(.zero, P3(0, 4.6, 0), 0.16, black)
            m.beam(P3(0, 4.3, 0), P3(0, 4.3, -3.6), 0.09, black)
            m.beam(P3(0, 3.6, 0), P3(0, 4.3, -1), 0.07, black)
        case .signal:
            m.beam(.zero, P3(0, 1.8, 0), 0.12, black)
            m.box(0, 1.5, 0, 0.35, 0.5, 0.2, white, Skin(.signal))
        case .stall:
            for p in [P2(-0.7, -0.5), P2(0.7, -0.5), P2(0.7, 0.5), P2(-0.7, 0.5)] { m.beam(P3(p.x, 0, p.y), P3(p.x, 1.4, p.y), 0.08, black) }
            for k in 0..<6 { m.taper(Rect(-0.9 + Float(k) * 0.3, -0.7, -0.6 + Float(k) * 0.3, 0.8), Rect(-0.9 + Float(k) * 0.3, -0.05, -0.6 + Float(k) * 0.3, 0.05), 1.35, 1.8, k % 2 == 0 ? black : white) }
            m.box(0, 0.2, 0, 1.3, 0.5, 0.7, white, .tile(Art.planks.rawValue, 1.4))
        case Self.bandstand:
            m.cylinder(0, 0, 0, 1.9, 1.9, 0.6, white, .tile(Art.planks.rawValue, 1.4), n: 8, faceted: true)
            for k in 0..<8 { let a = Float(k) * tau / 8; m.beam(P3(cosf(a) * 1.7, 0.6, sinf(a) * 1.7), P3(cosf(a) * 1.7, 2.6, sinf(a) * 1.7), 0.12, black) }
            m.cylinder(0, 2.6, 0, 2.1, 0.5, 1.1, white, .tile(Art.slates.rawValue, 1.4), n: 8, faceted: true)
            m.cylinder(0, 3.7, 0, 0.5, 0.03, 0.8, black, n: 8)
        case Self.statue:
            m.box(0, 0, 0, 0.9, 1.1, 0.9, white)
            m.box(0, 1.1, 0, 0.36, 0.9, 0.3, white)
            m.box(0, 2, 0, 0.24, 0.26, 0.24, white)
            m.beam(P3(0.15, 1.8, 0), P3(0.6, 2.2, 0), 0.13, white)
        case Self.well:
            m.cylinder(0, 0, 0, 0.6, 0.6, 0.6, white, .tile(Art.bricks.rawValue, 1.4), n: 10, top: black)
            for x in [-0.55, 0.55] as [Float] { m.beam(P3(x, 0.5, 0), P3(x, 1.7, 0), 0.1, black) }
            m.gable(0, 1.7, 0, 1.5, 0.5, 1, white, .tile(Art.slates.rawValue, 1.4))
        case Self.smoke: m.dome(0, 0, 0, 1, 0.9, 1, white, Skin(.paint), n: 8, rows: 3)
        case Self.boat:
            m.taper(Rect(-1.2, -0.3, 1.1, 0.3), Rect(-1.5, -0.5, 1.6, 0.5), 0, 0.55, white, .tile(Art.planks.rawValue, 1.4), top: grey)
            m.beam(P3(0, 0.5, 0), P3(0, 3.7, 0), 0.11, black)
            for s in [1, -1] as [Float] {
                let (a, c, e) = (P3(0.1, 0.9, 0), P3(1.4, 0.9, 0.1 * s), P3(0.05, 3.5, 0))
                m.tri(s > 0 ? a : c, s > 0 ? c : a, e, white)
                let (p, q) = (P3(-1.4, 0.8, 0.1 * s), P3(-0.1, 0.8, 0))
                m.tri(s > 0 ? p : q, s > 0 ? q : p, P3(-0.05, 3.3, 0), white)
            }
        case .car: // carriage and pair
            for z in [-0.42, 0.42] as [Float] { wheel(-0.75, z, 0.42); wheel(0.15, z, 0.32) }
            m.box(-0.35, 0.5, 0, 0.95, 0.75, 0.66, white)
            for z in [-0.34, 0.34] as [Float] { m.box(-0.35, 0.85, z, 0.4, 0.3, 0.02, black) }
            m.box(0.3, 0.6, 0, 0.3, 0.25, 0.5, black)
            m.box(0.3, 0.85, 0, 0.18, 0.5, 0.22, black)
            m.box(0.3, 1.35, 0, 0.16, 0.26, 0.16, black)
            horse(1.35, 0)
        case .van: // cart
            for z in [-0.42, 0.42] as [Float] { wheel(-0.35, z, 0.42) }
            m.box(-0.35, 0.5, 0, 1.3, 0.35, 0.66, white, .tile(Art.planks.rawValue, 1.4), top: grey)
            for (x, z) in [(-0.7, -0.1), (-0.3, 0.12), (0.05, -0.08)] as [(Float, Float)] { m.dome(x, 0.85, z, 0.26, 0.32, 0.24, white, n: 6, rows: 2) }
            horse(1.15, 0)
        case .moto: // high-wheel bicycle
            wheel(0.15, 0, 0.5)
            wheel(-0.45, 0, 0.16)
            m.beam(P3(0.1, 1.05, 0), P3(-0.45, 0.2, 0), 0.07, black)
            m.box(0, 1.05, 0, 0.2, 0.5, 0.24, black)
            m.box(0, 1.55, 0, 0.16, 0.18, 0.16, white)
            m.box(0, 1.73, 0, 0.2, 0.1, 0.2, black)
        case .bus: // tram
            m.box(0, 0.12, 0, 2.6, 0.2, 0.8, black)
            m.box(0, 0.32, 0, 3.1, 0.5, 0.86, white)
            for x in stride(from: Float(-1.5), to: 1.6, by: 0.5) { for z in [-0.4, 0.4] as [Float] { m.box(x, 0.8, z, 0.08, 0.75, 0.06, black) } }
            for x in stride(from: Float(-1.25), to: 1.3, by: 0.5) { m.box(x, 0.8, 0, 0.24, 0.5, 0.5, black) }
            m.box(0, 1.55, 0, 3.4, 0.14, 1, white, under: true)
            m.box(0, 1.69, 0, 2.4, 0.2, 0.55, white)
            m.beam(P3(0.3, 1.9, 0), P3(-0.8, 3.5, 0), 0.07, black)
        case .train:
            m.box(0, 0.1, 0, 4.2, 0.25, 0.9, black)
            m.box(0, 0.35, 0, 4.4, 1, 1, white, .tile(Art.planks.rawValue, 2))
            for x in stride(from: Float(-1.7), to: 1.8, by: 0.68) { m.box(x, 0.75, 0, 0.4, 0.4, 1.03, black) }
            m.vault(0, 1.35, 0, 4.6, 0.35, 1.15, white, n: 6)
        case .helicopter: // balloon
            m.dome(0, 2.5, 0, 1.35, 1.4, 1.35, white, n: 12, rows: 5)
            m.cylinder(0, 1.1, 0, 0.35, 1.35, 1.4, white, n: 12)
            for k in 0..<6 { let a = Float(k) * tau / 6; m.beam(P3(cosf(a) * 1.36, 2.5, sinf(a) * 1.36), P3(cosf(a) * 0.95, 3.5, sinf(a) * 0.95), 0.09, black); m.beam(P3(cosf(a) * 1.36, 2.5, sinf(a) * 1.36), P3(cosf(a) * 0.3, 0.3, sinf(a) * 0.3), 0.06, black) }
            m.box(0, -0.2, 0, 0.7, 0.5, 0.7, white, .tile(Art.planks.rawValue, 1.4), top: black, under: true)
        case .plane: // airship
            for (x, r, next, q) in [(-6, 0.3, -3.5, 1.5), (-3.5, 1.5, 2, 1.8), (2, 1.8, 5, 1.1), (5, 1.1, 6.2, 0.05)] as [(Float, Float, Float, Float)] {
                m.frame(simd_float3x3(P3(0, 1, 0), P3(1, 0, 0), P3(0, 0, -1)), P3(x, 0, 0)) { m.cylinder(0, 0, 0, r, q, next - x, white, n: 14) }
            }
            for x in [-3.5, -1, 1.5, 3.5] as [Float] { for k in 0..<10 { let (a, c) = (Float(k) * tau / 10, Float(k + 1) * tau / 10); let r: Float = x == 3.5 ? 1.5 : x == -3.5 ? 1.52 : 1.76; m.beam(P3(x, cosf(a) * r, sinf(a) * r), P3(x, cosf(c) * r, sinf(c) * r), 0.09, black) } }
            m.box(0.3, -2.9, 0, 2.4, 0.6, 0.7, white, under: true)
            m.box(0.3, -2.65, 0, 2, 0.22, 0.73, black)
            for x in [-0.6, 1.2] as [Float] { m.beam(P3(x, -2.3, 0), P3(x, -1.5, 0), 0.08, black) }
            m.box(-5.2, -1.4, 0, 1.4, 2.8, 0.1, white)
            m.box(-5.2, -0.05, 0, 1.4, 0.1, 2.9, white, under: true)
        case .person: m.sprite(Art.man.rawValue, density: 9.5, frames: 2, turns: true)
        case Self.lady: m.sprite(Art.lady.rawValue, density: 9.5)
        case .umbrella:
            m.beam(P3(0, 0.8, 0), P3(0, 2.1, 0), 0.05, black)
            m.cylinder(0, 1.95, 0, 0.7, 0.04, 0.4, black, n: 8)
        default: return Props.mesh(prop)
        }
        return m
    }

    override func cast(_ prop: Prop, _ instance: Instance, _ t: Float) -> (Prop, Instance)? {
        var i = instance
        switch prop {
        case .person:
            if !chosen(i, 0.6) { return nil }
            i.tint = P4(1, 1, 1, 1)
            return (wrap(i.extra.y * 0.61, 1) < 0.42 ? Self.lady : .person, i)
        case .car, .van:
            if !chosen(i, 0.22) { return nil }
            i.tint.w *= 1.15
        case .moto: if !chosen(i, 0.4) { return nil }
        case .bus: i.tint.w *= 1.2
        case .helicopter, .rotor: return nil
        default: break
        }
        return (prop, i)
    }
}

import Foundation
import simd

extension Cartridge {
    static let neon = Cartridge(
        name: "neon", note: "noite eterna no asfalto molhado", lines: 216,
        colors: ramp(9, (0.07, 0.56), (0.03, 0.09, 0.12), (280, 304)) + ramp(8, (0.30, 0.92), (0.15, 0.26, 0.08), (335, 352)) + ramp(9, (0.16, 0.95), (0.04, 0.13, 0.08), (222, 194))
            + ramp(5, (0.14, 0.50), (0.05, 0.12, 0.13), (262, 264)) + ramp(4, (0.38, 0.66), (0.15, 0.23, 0.19), (12, 20)) + ramp(3, (0.70, 0.95), (0.15, 0.16, 0.10), (70, 100)) + ramp(5, (0.26, 0.72), (0.05, 0.12, 0.13), (62, 78)) + [P3(1, 1, 1)],
        guise: Guise(
            grade: P4(1.15, 0.45, 1.45, 0.05), tint: P4(0.94, 0.98, 1.1, 0), ink: P4(0.004, 0.002, 0.02, 0.85), line: P4(1, 0, 0.95, 1.8), shade: P4(0, 1, 1.8, 1.9),  water: P4(0.01, 0.05, 0.10, 0.8), display: P4(0, 0.1, 0.2, 0), pattern: P4(8, 0, 0.85, 0)),
        kit: Neon.self,
        weather: { a in
            let day = 1 - a.night
            a.sunColor = P3(0.52, 0.10, 0.44) * (0.8 + 0.6 * day)
            a.sky = P3(0.055, 0.170, 0.260) * (1 + 0.6 * day)
            a.ground = P3(0.110, 0.050, 0.200) * (1 + 0.6 * day)
            a.fog = P3(0.050, 0.028, 0.105) * (1 + day)
            a.sun = simd_normalize(P3(-0.85, 0.30, 0.42))
            (a.night, a.homes, a.offices, a.exposure) = (1, 0.36, 0.5, 1.12)
        })
}

/// A vertical city: stacked megatowers, hives of modules, bridges, signs and lanes of flying cars over wet streets.
final class Neon: Kit {
    override var coarse: Float { 1.3 }
    override var crowd: Float { 120 }

    private static let spinner = Prop.own(0), punk = Prop.own(1), dish = Prop.own(2), vending = Prop.own(3), steam = Prop.own(4)
    override var extras: [Prop] { (0..<5).map(Prop.own) }

    private var towers: [(Rect, Float)] = []
    private var vents: [P3] = []
    private var special = 0

    // MARK: Pictures

    private enum Art: Int { case street, deck, hive, ribs, columns, module, rust, signA, signB, signC, gold, coat, punk, screen }

    private static func sign(_ back: Int, _ ink: Int, _ seed: UInt64) -> Tile {
        Tile(64, back) { t in
            var random = Random(seed)
            t.neon(0, 0, 2, 64, ink)
            t.neon(14, 0, 2, 64, ink)
            for column in 0..<4 {
                t.neon(column * 16, 0, 1, 64, ink)
                for row in 0..<5 {
                    let (x, y) = (column * 16 + 4, row * 13 + 2)
                    for _ in 0..<4 {
                        if random.chance(0.5) { t.neon(x + random.int(0, 2), y + random.int(0, 8), random.int(4, 8), 1, ink) } else { t.neon(x + random.int(0, 8), y + random.int(0, 3), 1, random.int(4, 7), ink) }
                    }
                    t.neon(x, y + (row % 2) * 9, 9, 1, ink)
                }
            }
        }
    }

    override var tiles: [Tile] {
        func windows(_ wall: Int, _ step: (Int, Int), _ size: (Int, Int), _ lights: [Int], _ share: Float, _ seed: UInt64, _ more: (inout Tile) -> Void = { _ in }) -> Tile {
            Tile(64, wall) { t in
                var random = Random(seed)
                more(&t)
                for y in stride(from: 0, to: 64, by: step.1) {
                    for x in stride(from: 0, to: 64, by: step.0) {
                        if random.chance(share) { t.neon(x + 1, y + 1, size.0, size.1, random.pick(lights)) } else { t.box(x + 1, y + 1, size.0, size.1, 0x0A0A14) }
                    }
                }
            }
        }
        // Wet streets glow a little, so they stand out from the black of roofs and walls.
        let street = Tile(32) { t in
            t.neon(0, 0, 32, 32, 0x102846)
            t.patches(0.4, 4)
            t.grain(0.2)
            t.box(0, 0, 32, 1, 0x0A0A10)
            t.box(0, 0, 1, 32, 0x0A0A10)
        }
        let deck = Tile(32, 0x262834) { t in
            t.courses(16, 16, joint: 0x12131A, 0.15)
            for y in stride(from: 3, to: 32, by: 4) { for x in stride(from: 3, to: 32, by: 4) { t.dot(x, y, hex(0x3A3D4E)) } }
        }
        let hive = windows(0x1C1C2A, (4, 5), (2, 2), [0x38E0F0, 0x38E0F0, 0xF040A0, 0xFFB050, 0xFFE0A0, 0x6080FF], 0.6, 21) { t in for y in stride(from: 0, to: 64, by: 20) { t.box(0, y, 64, 2, 0x343448) } }
        let ribs = Tile(32, 0x22222E) { t in
            for x in stride(from: 0, to: 32, by: 8) { t.box(x, 0, 3, 32, 0x363648); t.box(x + 3, 0, 1, 32, 0x0C0C14) }
            t.neon(0, 8, 32, 1, 0x30D8F0)
            t.box(0, 9, 32, 2, 0x0C0C14)
            for x in [5, 21] { t.neon(x, 20, 2, 2, 0xFF4070) }
        }
        let columns = Tile(32, 0x12141E) { t in
            var random = Random(8)
            for x in stride(from: 0, to: 32, by: 4) {
                t.box(x, 0, 1, 32, 0x2E3040)
                for y in stride(from: 0, to: 32, by: 3) where random.chance(0.35) { t.neon(x + 1, y, 3, 2, random.pick([0x2090C0, 0x3050C0, 0x40E0E8, 0x8040D0])) }
            }
        }
        let module = Tile(32, 0x4A4652) { t in
            t.grain(0.12)
            t.frame(0, 0, 32, 32, 0x1A1820)
            t.neon(5, 7, 12, 11, 0xFFC070)
            t.box(10, 7, 1, 11, 0x1A1820)
            t.box(5, 12, 12, 1, 0x1A1820)
            t.box(21, 14, 8, 7, 0x7A7884)
            for y in [16, 18] { t.box(22, y, 6, 1, 0x2A2832) }
            t.box(3, 21, 16, 2, 0x8A3048)
            t.box(1, 26, 30, 1, 0x2A2832)
            for y in [23, 25, 28] { t.box(24, y, 2, 2, 0x6A4030) }
        }
        let rust = Tile(32, 0x4A3530) { t in
            for x in stride(from: 0, to: 32, by: 4) { t.box(x, 0, 2, 32, 0x5E443A) }
            t.grain(0.2)
            t.specks(60, [0x7A4A30, 0x2A2024])
        }
        let gold = windows(0x5A4420, (4, 4), (3, 2), [0xFFC860, 0xFFE0A0, 0xF0A840], 0.8, 31) { t in for x in stride(from: 0, to: 64, by: 16) { t.box(x, 0, 3, 64, 0x7A6030) } }
        let ink: [Character: Ink] = ["k": Ink(color: 0x0C0A14), "r": .dye(0x8A8A98), "R": .dye(0x50505C), "s": Ink(color: 0xC89880), "c": .glow(0x40F0FF), "m": .glow(0xFF40B0), "p": Ink(color: 0x2A2A3C), "g": .glow(0xB0FF50)]
        let coat = Tile.figure(
            ["..kkkk..", ".kkkkkk.", ".kccccm.", ".kssss..", ".rrrrrr.", "rrrRrrrr", "rrrRrrrr", "rRrRrrRr", "sRrRrrRs", ".rrRrrr.", ".rrRrrr.", ".rrRrrr.", ".rr..rr."],
            back: ["..kkkk..", ".kkkkkk.", ".kkkkkk.", ".kkkkk..", ".rrrrrr.", "rrrrrrrr", "rrRRRRrr", "rRrrrrRr", "sRrrrrRs", ".rrrrrr.", ".rrRRrr.", ".rrRRrr.", ".rr..rr."],
            legs: [[".pp..pp.", ".kk..kk."], ["..pppp..", "..kkkk.."]], ink)
        let punk = Tile.figure(
            ["...mm...", "...mm...", "..smms..", ".sckcks.", ".ssssss.", "..ssss..", ".rrRRrr.", "srrRRrrs", "s.rRRr.s", "s.rrrr.s", "..gggg.."],
            back: ["...mm...", "...mm...", "..smms..", ".ssmmss.", ".ssmmss.", "..ssss..", ".rrrrrr.", "srrRRrrs", "s.rRRr.s", "s.rrrr.s", "..gggg.."],
            legs: [[".pp..pp.", ".pp..pp.", ".pp..pp.", ".mm..mm."], ["..pppp..", "..pppp..", "..pppp..", "..mmmm.."]], ink)
        let screen = Tile(32, 0x180828) { t in
            for y in 0..<32 { t.neon(0, y, 32, 1, y % 3 == 0 ? 0x30104A : 0x80207A) }
            for (y, w) in [(5, 8), (6, 14), (7, 18), (8, 20), (9, 22), (10, 22), (11, 20), (12, 18), (13, 14), (14, 8)] { t.neon(16 - w / 2, y, w, 1, 0xFFE8F0) }
            t.neon(11, 6, 10, 8, 0x30D8F0)
            t.neon(14, 7, 4, 6, 0x080010)
            for y in [20, 23, 26] { t.neon(5, y, y == 23 ? 14 : 22, 1, 0xFFE050) }
        }
        return [street, deck, hive, ribs, columns, module, rust, Self.sign(0x180814, 0xFF3890, 3), Self.sign(0x061418, 0x30F0F0, 5), Self.sign(0x181004, 0xFFC040, 9), gold, coat, punk, screen]
    }

    override var covers: [Style: Cover] {
        var all = Kit.cover(Kit.facades, Cover(Art.hive.rawValue, 9, 9))
        for style in [.curtain, .fins] as [Style] { all[style] = Cover(Art.columns.rawValue, 8, 8) }
        all[.arches] = Cover(Art.gold.rawValue, 6, 6)
        all[.shop] = Cover(Art.module.rawValue)
        for style in [.concrete, .brick, .shed, .tile] as [Style] { all[style] = Cover(Art.ribs.rawValue, 5, keep: 0.25) }
        all[.plain] = Cover(Art.deck.rawValue, 4, keep: 0.8)
        all[.asphalt] = Cover(Art.street.rawValue, 5)
        all[.paving] = Cover(Art.deck.rawValue, 5)
        all[.paulista] = Cover(Art.deck.rawValue, 5)
        all[.grass] = Cover(Art.deck.rawValue, 5)
        all[.brickhome] = Cover(Art.module.rawValue)
        return all
    }

    private func skin(_ art: Art, _ w: Float = 8, _ h: Float? = nil) -> Skin { .tile(art.rawValue, w, h) }
    private let tubes = [0xFF2E88, 0x20E8F0, 0x8848FF, 0xFFB030, 0x40FF90]
    private func tube() -> P3 { hex(city.random.pick(tubes)) }

    // MARK: Streets

    override func street(_ road: Road, _ crossings: [(Float, Float)]) {
        let (one, two) = (hex(0xFF2E88), hex(0x20C8E8))
        for part in cutInterval(road.from, road.to, crossings.map { ($0.0 - $0.1 - 0.4, $0.0 + $0.1 + 0.4) }) where part.1 - part.0 > 3 {
            for side in [-1, 1] as [Float] {
                let z = road.center + side * (road.half - 0.12)
                let r = road.alongX ? Rect(part.0, z - 0.07, part.1, z + 0.07) : Rect(z - 0.07, part.0, z + 0.07, part.1)
                b.slab(r, 0.03, side > 0 ? one : two, Skin(.neon))
            }
            if road.major { for a in stride(from: part.0 + 1, to: part.1 - 1, by: 3) { b.slab(road.alongX ? Rect(a, road.center - 0.06, a + 1.2, road.center + 0.06) : Rect(road.center - 0.06, a, road.center + 0.06, a + 1.2), 0.03, hex(0xFFE0A0), Skin(.neon)) } }
        }
        city.along(road, crossings, road.major ? 9 : 12) { p, q, yaw in
            plant(.lamp, p.x, p.y, yaw: yaw, tint: tube())
            city.light(q.x, q.y, 7, tube() * 0.9)
            if city.random.chance(0.12) { vents.append(P3(q.x, 0.05, q.y)) }
        }
        city.sidewalks(road)
    }

    // MARK: Blocks

    override func block(_ r: Rect, _ zone: District, _ far: Bool) {
        b.box(r.cx, 0, r.cz, r.w, 0.14, r.d, hex(0x3A3C4C), roof: skin(.deck, 5))
        if r.short < 5.5 { return market(r.grown(-0.6), 0.14) }
        let limit = City.clearance(r)
        if limit > 30 && r.short > 14 && city.random.chance(0.16) {
            special += 1
            return special % 3 == 0 ? refinery(r) : pyramid(r)
        }
        let inner = r.grown(-0.9)
        if zone == .butanta || city.random.chance(0.06) { return market(inner, 0.14) }
        city.lots(inner, City.lot(zone) * 1.15) { lot in
            let (kind, height) = city.rise(lot, zone)
            let h = min(max(height * 1.45, height + 2), max(height, City.clearance(lot) * 1.05))
            switch kind {
            case .house, .shop, .brick, .shed: h > 9 ? hive(lot, h) : city.random.chance(0.35) ? market(lot, 0.17) : hive(lot, min(max(h, 4), max(3, City.clearance(lot))))
            case .parking: market(lot, 0.17)
            case .old, .home: city.random.chance(0.5) ? hive(lot, h) : mega(lot, h)
            default: mega(lot, h)
            }
        }
    }

    /// Volumes of different widths stacked with glowing gaps between them.
    private func mega(_ lot: Rect, _ h: Float) {
        let r = lot.grown(-min(1, lot.short * 0.13))
        let wall = city.random.pick([Art.hive, .hive, .columns, .gold])
        let glow = tube()
        city.mass(r, h)
        towers.append((r, h))
        b.box(r.cx, 0.14, r.cz, r.w * 0.86, 1.4, r.d * 0.86, white, skin(.ribs, 5))
        var y: Float = 1.54
        var k = 0
        while y < h - 0.5 {
            let tall = min(h - y, city.random.range(2.6, 6.5))
            let p = r.grown(k == 0 ? 0 : -r.short * city.random.range(0, 0.2))
            let (dx, dz) = (city.random.range(-0.06, 0.06) * r.w, city.random.range(-0.06, 0.06) * r.d)
            let body = Rect(p.x0 + dx, p.z0 + dz, p.x1 + dx, p.z1 + dz)
            b.box(body.cx, y, body.cz, body.w, tall, body.d, white, skin(k % 3 == 2 ? .ribs : wall, k % 3 == 2 ? 5 : 9), top: hex(0x2A2C3A), under: true)
            for (x, z) in [(body.x0, body.z1), (body.x1, body.z1), (body.x1, body.z0), (body.x0, body.z0)] { b.box(x, y, z, 0.34, tall + 0.3, 0.34, hex(0x34364A)) }
            if city.random.chance(0.55) { b.box(body.cx, y + tall - 0.16, body.cz, body.w + 0.1, 0.16, body.d + 0.1, glow, Skin(.neon), top: hex(0x2A2C3A)) }
            if city.random.chance(0.5) { b.box(body.x1 + 0.35, y, mix(body.z0, body.z1, 0.25), 0.7, tall * 0.9, 0.7, white, skin(.rust, 3), under: true) }
            if city.random.chance(0.35) { b.box(mix(body.x0, body.x1, 0.7), y + tall * 0.3, body.z1 + 0.4, body.w * 0.36, tall * 0.45, 0.9, white, skin(.module, 1.7, 1.7), top: hex(0x3A3C4C), under: true) }
            y += tall
            k += 1
            if y < h - 1 {
                b.box(r.cx, y, r.cz, r.w * 0.6, 0.5, r.d * 0.6, glow, Skin(.neon))
                y += 0.5
            }
        }
        signs(r, h)
        crown(r.grown(-r.short * 0.18), h)
    }

    private func signs(_ r: Rect, _ h: Float) {
        if h < 7 { return }
        let art = city.random.pick([Art.signA, .signB, .signC])
        let tall = min(h * 0.5, 9)
        let y = h * city.random.range(0.25, 0.45)
        if city.random.chance(0.6) { b.box(r.x1 + 0.2, y, r.z1 + 0.6, 0.24, tall, 1.3, white, skin(art, 5.2, 6), under: true) }
        if city.random.chance(0.45) { b.box(r.x0 - 0.6, y + 1, r.z1 + 0.2, 1.3, tall * 0.8, 0.24, white, skin(city.random.pick([.signA, .signB, .signC]), 5.2, 6), under: true) }
        if city.random.chance(0.3) {
            let (w, d) = (r.w * 0.72, r.d * 0.72)
            let screen = city.random.chance(0.5) ? Skin(.led, 0.42, 0.42) : skin(.screen, w, w * 0.8)
            if city.random.chance(0.5) { b.box(r.cx, y + 1, r.z1 + 0.25, w, w * 0.8, 0.2, hex(0x101018), Skin(), front: screen, under: true) } else { b.box(r.x1 + 0.25, y + 1, r.cz, 0.2, d * 0.8, d, hex(0x101018), screen, front: Skin(), under: true) }
        }
    }

    private func crown(_ r: Rect, _ h: Float) {
        if r.short < 1.2 { return }
        switch city.random.int(0, 3) {
        case 0:
            for _ in 0..<4 {
                let (x, z, tall) = (city.random.range(r.x0, r.x1), city.random.range(r.z0, r.z1), city.random.range(1.5, 5))
                b.beam(P3(x, h, z), P3(x, h + tall, z), 0.12, hex(0x505468))
                b.box(x, h + tall, z, 0.2, 0.2, 0.2, hex(0xFF2A1A), Skin(.beacon))
            }
        case 1:
            b.cylinder(r.cx, h, r.cz, r.short * 0.5, r.short * 0.56, 0.4, hex(0x34364A), n: 14, top: hex(0x20222E))
            b.cylinder(r.cx, h + 0.4, r.cz, r.short * 0.44, r.short * 0.44, 0.03, tube(), Skin(.neon), n: 14, top: hex(0x20222E))
            city.helipads.append(P3(r.cx, h + 0.45, r.cz))
        case 2:
            plant(Self.dish, r.cx, r.cz, y: h, scale: min(1.6, r.short * 0.3))
        default:
            b.box(r.cx, h, r.cz, r.w * 0.7, 1.3, r.d * 0.7, white, skin(.ribs, 5), top: hex(0x20222E))
            for x in [r.cx - r.w * 0.2, r.cx + r.w * 0.2] { b.cylinder(x, h + 1.3, r.cz, 0.5, 0.5, 0.4, hex(0x4A4C60), n: 8, top: hex(0x101018)) }
        }
        if city.random.chance(0.25) {
            let w = min(4.2, r.w)
            for x in [-0.4, 0.4] as [Float] { b.beam(P3(r.cx + x * w, h, r.cz), P3(r.cx + x * w, h + 1.6, r.cz), 0.12, hex(0x505468)) }
            b.box(r.cx, h + 1.5, r.cz, w, 1.6, 0.2, hex(0x101018), Skin(), front: skin(city.random.pick([.signA, .signB, .signC]), 6, 6), under: true)
        }
    }

    /// Living modules piled up at uneven heights, with ledges, awnings and tanks.
    private func hive(_ lot: Rect, _ h: Float) {
        let r = lot.grown(-0.35)
        let (nx, nz) = (max(1, Int(r.w / 2.3)), max(1, Int(r.d / 2.3)))
        let size = P2(r.w / Float(nx), r.d / Float(nz))
        city.mass(r, h * 0.85)
        if h > 9 { towers.append((r, h * 0.8)) }
        for i in 0..<nx {
            for j in 0..<nz {
                let floors = max(1, Int(h * city.random.range(0.6, 1) / 1.7))
                let c = P2(r.x0 + (Float(i) + 0.5) * size.x, r.z0 + (Float(j) + 0.5) * size.y)
                var y: Float = 0.17
                var floor = 0
                while floor < floors {
                    let run = min(floors - floor, city.random.int(1, 3))
                    let (ox, oz) = (city.random.range(-0.25, 0.25), city.random.range(-0.25, 0.25))
                    let tone = hex(city.random.pick([0xFFFFFF, 0xC8D0E8, 0xE8C0C0, 0xB8E0D8, 0xE8D8A8]))
                    b.box(c.x + ox, y, c.y + oz, size.x, Float(run) * 1.7, size.y, tone, skin(.module, size.x, 1.7), top: hex(0x3A3844), under: true)
                    if city.random.chance(0.2) && (i == nx - 1 || j == nz - 1) { b.box(c.x + ox + (i == nx - 1 ? size.x * 0.5 : 0), y + 0.1, c.y + oz + (j == nz - 1 ? size.y * 0.5 : 0), 1.1, 0.1, 1.1, tube(), Skin(.neon), under: true) }
                    y += Float(run) * 1.7
                    floor += run
                }
                switch city.random.int(0, 4) {
                case 0: b.cylinder(c.x, y, c.y, 0.5, 0.5, 0.8, hex(0x3A5878), n: 8, top: hex(0x506E90))
                case 1: b.beam(P3(c.x, y, c.y), P3(c.x, y + 2.4, c.y), 0.09, hex(0x606478))
                case 2: b.box(c.x, y, c.y, 1, 0.5, 0.8, hex(0x54586A))
                default: break
                }
            }
        }
        signs(r, h * 0.8)
    }

    /// Stalls under coloured awnings between vending machines.
    private func market(_ r: Rect, _ y: Float) {
        for x in stride(from: r.x0 + 1, to: r.x1 - 0.6, by: 2.5) {
            for z in stride(from: r.z0 + 1, to: r.z1 - 0.6, by: 2.8) where city.random.chance(0.8) {
                city.random.chance(0.22) ? plant(Self.vending, x, z, y: y) : plant(.stall, x, z, y: y, tint: tube(), scale: 1.1)
                if city.random.chance(0.5) { city.light(x, z, 4, tube() * 0.8) }
            }
        }
        city.plaza(r.grown(-0.4), Int(r.w * r.d * 0.1), y: y + 0.02)
    }

    /// Terraced pyramid full of golden windows.
    private func pyramid(_ r: Rect) {
        let g = r.grown(-1.2)
        let h = min(26, g.short * 1.5)
        b.taper(g, g.grown(-g.short * 0.3), 0.14, h * 0.75, white, skin(.gold, 9))
        let top = g.grown(-g.short * 0.3)
        b.box(top.cx, h * 0.75, top.cz, top.w, 0.5, top.d, tube(), Skin(.neon), top: hex(0x2A2C3A))
        b.box(top.cx, h * 0.75 + 0.5, top.cz, top.w * 0.8, h * 0.18, top.d * 0.8, white, skin(.columns, 8), top: hex(0x20222E))
        for a in 0..<4 {
            b.at(g.cx, 0.14, g.cz, yaw: Float(a) * .pi / 2) {
                let half = (a % 2 == 0 ? g.d : g.w) / 2
                b.beam(P3(0, 0, half - 0.2), P3(0, h * 0.74, half - g.short * 0.3), 1.5, hex(0x3A3044), skin(.ribs, 4))
            }
        }
        for x in [-0.25, 0.25] as [Float] { b.beam(P3(g.cx + x * top.w, h * 0.93, g.cz), P3(g.cx + x * top.w, h * 1.12, g.cz), 0.16, hex(0x606478)); b.box(g.cx + x * top.w, h * 1.12, g.cz, 0.24, 0.24, 0.24, hex(0xFF2A1A), Skin(.beacon)) }
        city.mass(g, h * 0.6)
    }

    private func refinery(_ r: Rect) {
        let g = r.grown(-1)
        for x in stride(from: g.x0 + 1.6, to: g.x1 - 1, by: 3.6) {
            for z in stride(from: g.z0 + 1.6, to: g.z1 - 1, by: 3.6) {
                let h = city.random.range(3, 15)
                let k = city.random.range(0.5, 1.3)
                b.cylinder(x, 0.14, z, k, k * 0.86, h, hex(0x4A4656), skin(.rust, 3), n: 10, top: hex(0x20222E))
                for level in stride(from: Float(2), to: h, by: 3) { b.cylinder(x, level, z, k + 0.16, k + 0.16, 0.14, tube(), Skin(.neon), n: 10, open: true) }
                if h > 11 { b.cylinder(x, h + 0.14, z, 0.4, 0.1, 1.6, hex(0xFF9030), Skin(.neon), n: 6) }
                b.beam(P3(x, h * 0.5, z), P3(min(x + 3.6, g.x1), h * 0.5, z), 0.24, hex(0x54505E))
                b.beam(P3(x, h * 0.35, z), P3(x, h * 0.35, min(z + 3.6, g.z1)), 0.24, hex(0x54505E))
            }
        }
        city.mass(g, 6)
    }

    /// Bridges between towers that face each other.
    override func finish() {
        var built = 0
        for (i, (p, h)) in towers.enumerated() where h > 12 && built < 170 {
            for (q, k) in towers[(i + 1)...] where k > 12 {
                let (x0, x1, z0, z1) = (max(p.x0, q.x0), min(p.x1, q.x1), max(p.z0, q.z0), min(p.z1, q.z1))
                let level = min(h, k) * city.random.range(0.45, 0.8)
                let span: Rect
                if x1 - x0 > 1.8 && z0 - z1 > 0.8 && z0 - z1 < 11 { span = Rect((x0 + x1) / 2 - 0.7, z1 - 0.3, (x0 + x1) / 2 + 0.7, z0 + 0.3) } else if z1 - z0 > 1.8 && x0 - x1 > 0.8 && x0 - x1 < 11 { span = Rect(x1 - 0.3, (z0 + z1) / 2 - 0.7, x0 + 0.3, (z0 + z1) / 2 + 0.7) } else { continue }
                if city.random.chance(0.45) || City.landmarks.contains(where: { $0.hits(span) }) { continue }
                b.box(span.cx, level, span.cz, span.w, 1.1, span.d, white, skin(.columns, 6), top: hex(0x34364A), under: true)
                b.box(span.cx, level - 0.12, span.cz, span.w, 0.12, span.d, hex(0x20E8F0), Skin(.neon), under: true)
                built += 1
                break
            }
        }
    }

    // MARK: Motion

    override func emit(_ t: Float, _ put: (Prop, Instance) -> Void) {
        let lanes: [(Bool, Float, Float, Float)] = [
            (true, 2, 15, 1), (true, -3, 19, -1), (true, -100, 24, 1), (true, -98, 28, -1), (true, 60, 22, 1), (true, 122, 26, -1), (true, -44, 32, 1), (true, 151, 18, 1), (true, 240, 24, -1),
            (false, 23, 21, 1), (false, 26, 26, -1), (false, -26, 23, 1), (false, 66, 29, -1), (false, -100, 20, 1), (false, 128, 25, -1), (false, 186, 21, 1), (false, -206, 26, 1),
        ]
        for (n, (alongX, at, y, way)) in lanes.enumerated() {
            for k in 0..<34 {
                let gap = Float((k * 37 + n * 11) % 17) * 0.55
                let s = wrap(t * (13 + Float(n % 4) * 1.6) * way + Float(k) * 17.6 + gap, 600) - 300
                let sway = sinf(t * 0.7 + Float(k * 3 + n)) * 0.25
                let p = alongX ? P3(s, y + sway + Float(k % 3) * 1.5, at) : P3(at, y + sway + Float(k % 3) * 1.5, s)
                let yaw: Float = alongX ? (way > 0 ? 0 : .pi) : (way > 0 ? -.pi / 2 : .pi / 2)
                put(Self.spinner, Instance(p.x, p.y, p.z, yaw: yaw, tint: hex(tubes[(k + n) % tubes.count]), scale: 1.25))
            }
        }
        for (n, p) in vents.enumerated() {
            for k in 0..<3 {
                let a = wrap(t * 0.35 + Float(k) / 3 + Float(n) * 0.21, 1)
                put(Self.steam, Instance(p.x + sinf(a * 4 + Float(n)) * 0.3, p.y + a * 2.6, p.z, tint: P3(0.34, 0.30, 0.48) * (1 - a * 0.5), scale: 0.15 + a * 0.5))
            }
        }
    }

    // MARK: Models

    override func mesh(_ prop: Prop) -> Builder {
        let m = Builder()
        let (steel, dark) = (hex(0x4A4C60), hex(0x14141E))
        switch prop {
        case .roundTree, .wideTree, .tallTree, .palm:
            // Holograms of trees over a projector.
            let tall: Float = prop == .palm ? 2.6 : prop == .tallTree ? 2.8 : 2
            m.cylinder(0, 0, 0, 0.3, 0.2, 0.25, steel, n: 6)
            m.beam(P3(0, 0.2, 0), P3(0, tall * 0.5, 0), 0.07, hex(0x20C8E8), Skin(.neon))
            let tone = hex(prop == .wideTree ? 0x9030D0 : 0x10A8A0)
            for k in 0..<4 {
                let (a, r) = (Float(k) / 4, [0.5, 0.85, 0.7, 0.35][k] as Float)
                for i in 0..<6 { let (p, q) = (Float(i) * tau / 6, Float(i + 1) * tau / 6); m.beam(P3(cosf(p) * r, tall * (0.45 + a * 0.6), sinf(p) * r), P3(cosf(q) * r, tall * (0.45 + a * 0.6), sinf(q) * r), 0.07, tone, Skin(.neon)) }
            }
        case .lamp:
            m.box(0, 0, 0, 0.2, 2.6, 0.2, steel)
            m.box(0, 0.5, -0.13, 0.1, 2, 0.08, white, Skin(.lantern))
            m.beam(P3(0, 2.55, 0), P3(0, 2.7, -0.9), 0.1, steel)
            m.box(0, 2.62, -0.8, 0.14, 0.07, 0.6, white, Skin(.lantern), under: true)
        case .signal:
            m.box(0, 0, 0, 0.14, 2, 0.14, steel)
            m.box(0, 1.4, 0, 0.4, 0.6, 0.12, white, Skin(.signal))
        case .stall:
            for p in [P2(-0.8, -0.6), P2(0.8, -0.6), P2(0.8, 0.6), P2(-0.8, 0.6)] { m.beam(P3(p.x, 0, p.y), P3(p.x, 1.3, p.y), 0.08, steel) }
            m.taper(Rect(-1, -0.8, 1, 0.9), Rect(-1, -0.8, 1, -0.7), 1.25, 1.7, hex(0x5A3048))
            m.box(0, 0, 0.1, 1.5, 0.6, 0.7, hex(0x3A3440), top: hex(0x8A6A50))
            m.box(0, 1.2, 0.86, 1.8, 0.14, 0.08, white, Skin(.lantern), under: true)
            m.box(0, 0.62, 0.1, 1.1, 0.14, 0.3, hex(0xFFA840), Skin(.neon))
        case Self.vending:
            m.box(0, 0, 0, 0.9, 1.6, 0.7, hex(0x3A2848), .tile(Art.screen.rawValue, 0.9, 1.6))
        case Self.dish:
            m.box(0, 0, 0, 0.8, 0.8, 0.8, steel)
            m.frame(simd_float3x3(P3(0.8, 0.6, 0), P3(-0.6, 0.8, 0), P3(0, 0, 1)), P3(0, 1, 0)) { m.cylinder(0, 0, 0, 0.3, 1.7, 0.6, hex(0x5A5C74), n: 12, top: hex(0x34364A)); m.beam(P3(0, 0.5, 0), P3(0, 1.6, 0), 0.1, hex(0xFF2E88), Skin(.neon)) }
        case Self.steam: m.dome(0, 0, 0, 1, 0.9, 1, white, Skin(.paint), n: 7, rows: 3)
        case .car, .van, .moto, Self.spinner:
            let long: Float = prop == .moto ? 0.6 : prop == .van ? 1.3 : 1.15
            let w: Float = prop == .moto ? 0.2 : 0.52
            m.box(0, 0.16, 0, long, 0.05, w + 0.1, white, Skin(.lantern), under: true)
            m.taper(Rect(-long / 2, -w / 2, long / 2, w / 2), Rect(-long * 0.42, -w * 0.4, long * 0.24, w * 0.4), 0.21, prop == .van ? 0.62 : 0.46, hex(0x3A3C50), top: hex(0x50526C))
            m.box(0.06, 0.3, 0, long * 0.5, 0.12, w * 0.92, dark)
            m.box(long / 2, 0.2, 0, 0.06, 0.1, w * 0.9, hex(0xE8F8FF), Skin(.head))
            m.box(-long / 2, 0.22, 0, 0.06, 0.1, w * 0.9, hex(0xFF1030), Skin(.tail))
            if prop == Self.spinner { for z in [-0.34, 0.34] as [Float] { m.box(-0.36, 0.2, z, 0.4, 0.22, 0.16, steel); m.box(-0.58, 0.24, z, 0.06, 0.13, 0.13, hex(0x60C0FF), Skin(.neon)) } }
        case .bus:
            m.box(0, 0.14, 0, 2.8, 0.05, 0.7, white, Skin(.lantern), under: true)
            m.box(0, 0.19, 0, 2.7, 0.74, 0.62, hex(0x343648), top: hex(0x4A4C62))
            m.box(0, 0.44, 0, 2.5, 0.26, 0.64, hex(0x40C8E0), Skin(.neon))
            m.box(1.37, 0.25, 0, 0.04, 0.12, 0.5, white, Skin(.head))
            m.box(-1.37, 0.25, 0, 0.04, 0.12, 0.5, hex(0xFF1030), Skin(.tail))
        case .train:
            m.taper(Rect(-2.35, -0.5, 2.35, 0.5), Rect(-2.3, -0.32, 2.3, 0.32), 0.2, 1.05, hex(0x3E4058), top: hex(0x54587A))
            m.box(0, 0.12, 0, 4.7, 0.08, 1.06, white, Skin(.lantern), under: true)
            m.box(0, 0.5, 0, 4.4, 0.22, 0.94, hex(0xFFD890), Skin(.neon))
        case .helicopter:
            m.taper(Rect(-0.9, -0.4, 0.9, 0.4), Rect(-0.5, -0.28, 0.3, 0.28), 0.2, 0.7, hex(0x20243A), top: hex(0x3A4060))
            m.box(0, 0.12, 0, 1.6, 0.08, 0.86, hex(0x4080FF), Skin(.neon), under: true)
            m.box(0, 0.7, 0, 0.16, 0.14, 0.6, hex(0xFF2030), Skin(.beacon))
            for z in [-0.6, 0.6] as [Float] { m.cylinder(-0.3, 0.2, z, 0.3, 0.3, 0.2, steel, n: 8, top: hex(0x60C0FF), roof: Skin(.neon)) }
        case .plane:
            let hull = hex(0x3A3650)
            for (x, r, next, q) in [(-5, 0.4, -3, 1.5), (-3, 1.5, 2.6, 1.7), (2.6, 1.7, 5, 0.3)] as [(Float, Float, Float, Float)] {
                m.frame(simd_float3x3(P3(0, 1, 0), P3(1, 0, 0), P3(0, 0, -1)), P3(x, 0, 0)) { m.cylinder(0, 0, 0, r, q, next - x, hull, n: 14) }
            }
            for s in [-1, 1] as [Float] { m.box(-0.3, -0.75, s * 1.62, 4.6, 1.5, 0.1, dark, Skin(.led, 0.3, 0.3), under: true); m.box(-4.4, -0.1, s * 1.1, 1.2, 0.12, 1.6, hull, under: true) }
            m.box(-4.4, 0.4, 0, 1.2, 1.7, 0.14, hull)
            m.box(0, -2.2, 0, 1.8, 0.6, 0.8, steel, under: true)
            for x in [-3, 0, 3] as [Float] { m.box(x, 1.6, 0, 0.2, 0.2, 0.2, hex(0xFF2A1A), Skin(.beacon)) }
        case .person: m.sprite(Art.coat.rawValue, density: 14, frames: 2, turns: true)
        case Self.punk: m.sprite(Art.punk.rawValue, density: 14, frames: 2, turns: true)
        case .umbrella:
            m.beam(P3(0, 0.6, 0), P3(0, 1.15, 0), 0.04, hex(0x60F0FF), Skin(.neon))
            m.cylinder(0, 1.05, 0, 0.5, 0.05, 0.22, hex(0x2A2C40), n: 8)
            m.cylinder(0, 1, 0, 0.52, 0.5, 0.06, hex(0x30E8F0), Skin(.neon), n: 8, open: true)
        default: break
        }
        return m
    }

    override func cast(_ prop: Prop, _ instance: Instance, _ t: Float) -> (Prop, Instance)? {
        var i = instance
        switch prop {
        case .person:
            i.tint = P4(max(P3(i.tint.x, i.tint.y, i.tint.z), P3(repeating: 0.3)), i.tint.w)
            return (wrap(i.extra.y * 0.61, 1) < 0.3 ? Self.punk : .person, i)
        case .car, .van, .bus, .moto: i.tint = P4(hex(tubes[Int(wrap(i.extra.y * 1.7, 1) * 5) % 5]), i.tint.w * 1.08)
        case .helicopter: i.tint.w = 1.5
        case .plane:
            i.place.y *= 0.75
            i.tint.w = 1.7
        case .rotor, .kite, .vulture, .capybara: return nil
        default: break
        }
        return (prop, i)
    }
}

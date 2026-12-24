import Foundation
import simd

extension Cartridge {
    static let masmorra = Cartridge(
        name: "masmorra", note: "pedra, breu e tochas", lines: 432,
        colors: ramp(14, (0.05, 0.80), (0.006, 0.016, 0.02), (60, 82)) + ramp(10, (0.10, 0.62), (0.025, 0.06, 0.06), (42, 72)) + ramp(9, (0.12, 0.56), (0.06, 0.18, 0.17), (24, 30))
            + ramp(8, (0.35, 0.93), (0.10, 0.15, 0.09), (45, 95)) + ramp(7, (0.12, 0.48), (0.012, 0.028, 0.03), (130, 112)) + ramp(6, (0.12, 0.55), (0.02, 0.04, 0.03), (265, 250)),
        guise: Guise(
            grade: P4(1.1, 0.5, 0.82, 0.05), ink: P4(0, 0, 0, 0.9), line: P4(0.35, 0, 1, 1.2), shade: P4(0, 0.5, 1, 0.8), flame: P4(0.95, 0.60, 0.30, 0.95), water: P4(0.03, 0.045, 0.05, 0.8), display: P4(0, 0, 0.3, 0)),
        kit: Masmorra.self,
        weather: { a in
            a.sunColor = (a.sunColor * 0.4 + P3(repeating: light(a.sunColor)) * 0.6) * P3(0.50, 0.52, 0.60)
            a.sunColor = max(a.sunColor, P3(0.40, 0.46, 0.62))
            a.sky = P3(0.90, 0.95, 1.10) * max(light(a.sky) * 0.6, 0.22)
            a.ground = P3(1, 0.9, 0.8) * max(light(a.ground) * 0.6, 0.14)
            a.fog = P3(0.004, 0.003, 0.003)
            a.night = max(a.night, 0.85)
            (a.homes, a.offices, a.exposure) = (0.24, 0.16, 1.75)
        })
}

/// A Gothic town: keeps with pinnacles, chapels, timber houses and graves, on flagstones between torches.
final class Masmorra: Kit {
    override var coarse: Float { 2.3 }
    override var crowd: Float { 110 }
    override var headlights: Bool { false }

    private static let torch = Prop.own(0), brazier = Prop.own(1), grave = Prop.own(2), cross = Prop.own(3), barrel = Prop.own(4), crate = Prop.own(5)
    private static let skeleton = Prop.own(6), knight = Prop.own(7), wings = Prop.own(8), wingsUp = Prop.own(9), stump = Prop.own(10), candle = Prop.own(11)
    override var extras: [Prop] { (0..<12).map(Prop.own) }

    // MARK: Pictures

    private enum Art: Int { case stone, lancet, slate, thatch, timber, flags, dirt, grass, planks, slit, rose, iron, monk, bones, knight, flame, bat, door }

    override var tiles: [Tile] {
        let stone = Tile(32, 0x7D7466) { t in
            t.patches(0.16, 4)
            t.courses(16, 8, joint: 0x3A342D, 0.2)
            t.grain(0.09)
            t.crack(0x4A4239, 12, 3)
        }
        let lancet = Tile(32, 0x7D7466) { t in
            t.courses(16, 8, joint: 0x3A342D, 0.18)
            t.grain(0.08)
            for (y, w) in [(3, 2), (4, 4), (5, 6), (6, 8), (7, 10)] { t.box(16 - w / 2 - 2, y, w + 4, 1, 0x9A8F7C) }
            t.box(9, 8, 14, 21, 0x9A8F7C)
            t.box(8, 28, 16, 2, 0xA89C86)
            for (y, w) in [(5, 2), (6, 4), (7, 6), (8, 8)] { t.pane(16 - w / 2, y, w, 1, 0x2B2620) }
            t.pane(11, 9, 10, 19, 0x2B2620)
            t.box(15, 6, 2, 22, 0x5D5346)
            t.box(11, 15, 10, 1, 0x5D5346)
            t.box(11, 21, 10, 1, 0x5D5346)
        }
        let slate = Tile(32, 0x5E6270) { t in
            t.courses(8, 4, joint: 0x2C2E38, 0.24, light: 0.3)
            t.grain(0.08)
        }
        let thatch = Tile(32, 0x8A6E3E) { t in
            var random = Random(4)
            for x in 0..<32 { let k = random.range(0.7, 1.2); for y in 0..<32 { t.dot(x, y, hex(0x8A6E3E) * k * (y % 11 == 0 ? 0.55 : 1)) } }
            t.grain(0.12)
        }
        let timber = Tile(32, 0xA8977A) { t in
            t.patches(0.12, 4)
            t.grain(0.05)
            for x in [0, 15] { t.box(x, 0, 3, 32, 0x33241A) }
            for y in [0, 29] { t.box(0, y, 32, 3, 0x33241A) }
            for i in 0..<13 { t.box(18 + i, 28 - i * 2, 2, 3, 0x33241A) }
            t.box(5, 8, 8, 11, 0x33241A)
            t.pane(6, 9, 6, 9, 0x4A3A22)
            t.box(8, 9, 1, 9, 0x33241A)
            t.box(6, 13, 6, 1, 0x33241A)
        }
        let flags = Tile(32, 0x5C5449) { t in
            t.patches(0.2, 4)
            var random = Random(9)
            for (x, y, w, h) in [(0, 0, 14, 10), (14, 0, 18, 7), (14, 7, 9, 12), (23, 7, 9, 9), (0, 10, 14, 9), (0, 19, 10, 13), (10, 19, 13, 13), (23, 16, 9, 16)] {
                let k = random.range(0.75, 1.2)
                for j in y..<(y + h) { for i in x..<(x + w) { t.color[j * 32 + i] *= k } }
                t.box(x, y, w, 1, 0x2A2520)
                t.box(x, y, 1, h, 0x2A2520)
                t.box(x + 2, y + 1, w - 4, 1, 0x756B5C)
            }
            t.grain(0.12)
        }
        let dirt = Tile(64, 0x4A3B2B) { t in
            t.patches(0.3, 8)
            t.grain(0.14)
            t.specks(90, [0x6B5B48, 0x2C231A, 0x7A6B58])
        }
        let grass = Tile(64, 0x3E3D22) { t in
            t.patches(0.3, 8)
            t.grain(0.25)
            t.specks(140, [0x59562E, 0x2A2816, 0x6B6238])
        }
        let planks = Tile(32, 0x5A4028) { t in
            var random = Random(6)
            for k in 0..<4 {
                let shade = random.range(0.75, 1.2)
                for y in (k * 8)..<(k * 8 + 8) { for x in 0..<32 { t.color[y * 32 + x] *= shade } }
                t.box(0, k * 8, 32, 1, 0x20160E)
            }
            t.grain(0.12)
        }
        let slit = Tile(32, 0x7D7466) { t in
            t.courses(16, 8, joint: 0x3A342D, 0.2)
            t.grain(0.09)
            t.box(14, 8, 5, 15, 0x9A8F7C)
            t.pane(15, 9, 3, 13, 0x1D1915)
        }
        let rose = Tile(32, 0x7D7466) { t in
            t.courses(16, 8, joint: 0x3A342D, 0.18)
            for y in 0..<32 {
                for x in 0..<32 {
                    let (dx, dy) = (Float(x) - 15.5, Float(y) - 15.5)
                    let (r, a) = (hypotf(dx, dy), atan2f(dy, dx))
                    if r < 14 { t.dot(x, y, hex(0x9A8F7C)) }
                    if r < 12 && (r < 3 || abs(sinf(a * 4)) > 0.3) && abs(r - 7) > 0.8 { t.neon(x, y, 1, 1, [0xB3261E, 0x2B4C9B, 0xD08A24, 0x3C7A3A][Int((a + .pi) * 1.27) % 4]) }
                }
            }
        }
        let iron = Tile(32, 0x3B3A3D) { t in
            t.courses(16, 16, joint: 0x1C1B1E, 0.12)
            for x in [3, 12, 19, 28] { for y in [3, 12, 19, 28] { t.box(x, y, 2, 2, 0x6B686C) } }
            t.specks(40, [0x6B3A22, 0x55301E])
        }
        let cloth: [Character: Ink] = ["k": Ink(color: 0x0B0908), "r": .dye(0xC8C8C8), "R": .dye(0x808080), "o": .glow(0xFFB040), "s": Ink(color: 0xB08A68), "w": Ink(color: 0xD8CFB4), "W": Ink(color: 0x8E8468), "i": Ink(color: 0xA7ABB2), "I": Ink(color: 0x6C7078), "g": Ink(color: 0xDCE0E6), "b": Ink(color: 0x6B4424), "f": .glow(0xFF8A20), "y": .glow(0xFFE070), "e": .glow(0xE03010)]
        let monk = Tile.figure(
            ["...kkkk...", "..krrrrk..", ".krrrrrrk.", ".krkkkkrk.", ".krkokork.", ".krrkkrrk.", "krrrrrrrrk", "krRrrrrRrk", "krRrrrrRrk", "krskrrkskk", ".kkrrrrk..", "..krRrrk..", "..krRrrk..", ".krrRrrrk.", ".krRrrRrk."],
            back: ["...kkkk...", "..krrrrk..", ".krrrrrrk.", ".krrRRrrk.", ".krrRRrrk.", ".krrrrrrk.", "krrrrrrrrk", "krRrRRrRrk", "krRrRRrRrk", "krRrRRrRrk", ".kkrRRrk..", "..krRrrk..", "..krRrrk..", ".krrRrrrk.", ".krRrrRrk."],
            legs: [[".krrrrrrk.", "..kk..kk.."], [".krrrrrrk.", "...kkkk..."]], cloth)
        let bones = Tile.figure(
            ["...www....", "..wwwww...", "..wkwkw...", "..wwwww...", "...wkw....", "....w.....", ".wwwwwww.g", ".w.WwW.w.g", ".w..w..w.g", ".w.WwW.wwg", ".w..w...b.", "..wwwww..."],
            back: ["...www....", "..wwwww...", "..wwwww...", "..WwwwW...", "...www....", "....w.....", ".wwwwwww.g", ".w.WwW.w.g", ".w.WwW.w.g", ".w.WwW.wwg", ".w..w...b.", "..wwwww..."],
            legs: [["...w.w....", "...w..w...", "...w..w...", "..ww..ww.."], ["...w.w....", "..w..w....", "..w...w...", ".ww...ww.."]], cloth)
        let knight = Tile.figure(
            ["....kkk....", "...kiiik...", "...kikkk...", "...kiiik...", ".kkkiiikkk.", ".kIriiirIkg", ".kIrrrrrIkg", ".kIrrrrrIkg", ".kkrrrrrkig", "..krrrrrkkb", "..kiirriik."],
            back: ["....kkk....", "...kiiik...", "...kiiik...", "...kIiIk...", ".kkkrrrkkk.", ".kIrrrrrIkg", ".kIrRRRrIkg", ".kIrRRRrIkg", ".kkrRRRrkig", "..krRRRrkkb", "..krrrrrrk."],
            legs: [["..kiikiik..", "..kIIkIIk..", "..kIIkIIk..", "..kkkkkkk.."], ["..kiikiik..", ".kIIk.kIIk.", ".kIIk..kIk.", ".kkk...kkk."]], cloth)
        let flame = Tile(64) { t in
            let shapes = [["..y...", ".ffy..", ".fyf..", "ffyyf.", "fyyyf.", ".fyyf.", "..ff.."], ["...y..", "..yf..", ".ffyf.", ".fyyf.", "ffyyf.", "fyyff.", ".fff.."], [".y....", ".fy...", ".fyff.", "ffyyf.", ".fyyff", ".fyyf.", "..ff.."], ["......", "..f.y.", ".fyf..", ".fyyf.", "ffyyf.", ".fyyf.", "..ff.."]]
            for (k, shape) in shapes.enumerated() { t.draw(shape, k * 16 + 5, 25, cloth) }
        }
        let bat = Tile(64) { t in
            t.draw(["k......kk......k", "kk....kkkk....kk", "kkkk..kekek.kkkk", "kkkkkkkkkkkkkkkk", ".kkkkkkkkkkkkkk.", "..kk.kkkkkk.kk..", "......kkkk......"], 0, 24, cloth)
            t.draw(["......kkkk......", ".....kekek......", "..kkkkkkkkkkkk..", ".kkkkkkkkkkkkkk.", "kkkk.kkkkkk.kkkk", "kk....kkkk....kk", "k......kk......k"], 16, 24, cloth)
        }
        let door = Tile(32, 0x7D7466) { t in
            t.courses(16, 8, joint: 0x3A342D, 0.18)
            for (y, w) in [(6, 8), (7, 12), (8, 14)] { t.box(16 - w / 2, y, w, 1, 0x9A8F7C) }
            t.box(7, 9, 18, 23, 0x9A8F7C)
            t.box(9, 9, 14, 23, 0x4A2E1B)
            for x in stride(from: 9, to: 23, by: 3) { t.box(x, 9, 1, 23, 0x24160D) }
            for y in [13, 24] { t.box(9, y, 14, 2, 0x1A1A1C) }
        }
        return [stone, lancet, slate, thatch, timber, flags, dirt, grass, planks, slit, rose, iron, monk, bones, knight, flame, bat, door]
    }

    override var covers: [Style: Cover] {
        var all = Kit.cover(Kit.facades, Cover(Art.lancet.rawValue, 1, 2, keep: 0.35))
        all.merge(Kit.cover(Kit.walls, Cover(Art.stone.rawValue, 3, keep: 0.45))) { $1 }
        all[.plain] = Cover(Art.stone.rawValue, 3, keep: 0.7)
        all[.flood] = Cover(Art.stone.rawValue, 3, keep: 1)
        all[.tile] = Cover(Art.slate.rawValue, 3)
        all[.shed] = Cover(Art.slate.rawValue, 3)
        all[.asphalt] = Cover(Art.dirt.rawValue, 8)
        all[.paving] = Cover(Art.flags.rawValue, 4)
        all[.paulista] = Cover(Art.flags.rawValue, 4)
        all[.grass] = Cover(Art.grass.rawValue, 8)
        all[.pitch] = Cover(Art.grass.rawValue, 8)
        all[.seats] = Cover(Art.stone.rawValue, 3)
        all[.stained] = Cover(Art.rose.rawValue, 1)
        all[.led] = Cover(Art.lancet.rawValue, 4, 8)
        return all
    }

    private func skin(_ art: Art, _ w: Float = 3, _ h: Float? = nil) -> Skin { .tile(art.rawValue, w, h, vary: city.random.byte()) }

    // MARK: Streets

    override func street(_ road: Road, _ crossings: [(Float, Float)]) {
        city.along(road, crossings, road.major ? 9 : 13) { p, q, _ in
            plant(Self.torch, p.x, p.y)
            city.light(q.x, q.y, 6, P3(1, 0.6, 0.25) * 0.8)
        }
        if road.half >= 7 {
            for x in stride(from: road.from + 4, to: road.to - 4, by: 13) where !crossings.contains(where: { abs($0.0 - x) < $0.1 + 2 }) {
                let z = road.center + (road.split ? 2 : 0)
                plant(Self.brazier, x, z, y: 0.02, scale: 1.3)
                city.light(x, z, 8, P3(1, 0.6, 0.25))
            }
        }
        city.sidewalks(road)
    }

    // MARK: Blocks

    override func block(_ r: Rect, _ zone: District, _ far: Bool) {
        b.box(r.cx, 0, r.cz, r.w, 0.14, r.d, hex(0x9A948A), skin(.stone), roof: skin(.flags, 4))
        if r.short < 5.5 {
            if !far { graves(r.grown(-0.6)) }
            return
        }
        let inner = r.grown(-0.9)
        b.slab(inner, 0.17, white, skin(zone == .europa || zone == .butanta || zone == .morumbi ? .grass : .dirt, 8))
        if zone == .butanta || city.random.chance(far ? 0.1 : 0.13) { return graveyard(inner) }
        city.lots(inner, City.lot(zone) * 1.12) { lot in
            let (kind, height) = city.rise(lot, zone)
            switch kind {
            case .parking, .shed: ruin(lot)
            case .crane: height > 9 ? broken(lot, height) : ruin(lot)
            case .house, .shop, .brick: homes(lot)
            default: height > 10 ? keep(lot, height * 1.05) : height > 6.5 ? hall(lot, height) : homes(lot)
            }
            if !far && lot.short > 5 { clutter(lot) }
        }
    }

    private func clutter(_ lot: Rect) {
        for p in [P2(lot.x0 + 0.3, lot.z1 - 0.3), P2(lot.x1 - 0.3, lot.z1 - 0.3)] where city.random.chance(0.4) {
            plant(city.random.pick([Self.barrel, Self.crate, Self.stump, .tallTree]), p.x, p.y, y: 0.17, yaw: city.random.range(0, 6))
        }
    }

    private let shades = [0xFFFFFF, 0xE8DCC8, 0xCFCFD8, 0xD8C0A8, 0xB8B4AC]

    /// Tower in stepped tiers with buttresses, under a spire or battlements.
    private func keep(_ lot: Rect, _ h: Float) {
        let tone = hex(city.random.pick(shades)) * city.random.range(0.85, 1.05)
        var r = lot.grown(-min(1.1, lot.short * 0.15))
        if r.w > r.d * 1.5 { r = Rect(r.x0, r.z0, r.x0 + r.d * 1.5, r.z1) } else if r.d > r.w * 1.5 { r = Rect(r.x0, r.z1 - r.w * 1.5, r.x1, r.z1) }
        city.mass(r, h)
        b.taper(r.grown(0.35), r, 0.17, 1.9, tone * 0.9, skin(.stone))
        b.box(r.cx, 0.17, r.z1 + 0.2, 1.7, 2.6, 0.5, tone, skin(.door, 1.7, 2.6))
        let tiers = h > 17 ? 3 : 2
        var y: Float = 1.9
        for k in 0..<tiers {
            let top = 1.9 + (h - 1.9) * Float(k + 1) / Float(tiers) * (k == tiers - 1 ? 1 : 0.94)
            b.box(r.cx, y, r.cz, r.w, top - y, r.d, tone, skin(k == 0 ? .slit : .lancet, k == 0 ? 2.4 : 1.8, k == 0 ? 3.2 : 3.2))
            b.box(r.cx, top - 0.3, r.cz, r.w + 0.4, 0.35, r.d + 0.4, tone * 1.15, skin(.stone), under: true)
            let size = max(0.5, r.short * 0.13)
            for (x, z) in [(r.x0, r.z0), (r.x1, r.z0), (r.x1, r.z1), (r.x0, r.z1)] {
                b.box(x, y, z, size * 1.5, (top - y) * 0.86, size * 1.5, tone * 0.95, skin(.stone))
                spire(Rect(x - size * 0.8, z - size * 0.8, x + size * 0.8, z + size * 0.8), y + (top - y) * 0.86, size * 3.4, white, skin(.slate))
            }
            y = top
            if k < tiers - 1 { r = r.grown(-max(0.35, r.short * 0.12)) }
        }
        switch city.random.int(0, 3) {
        case 0, 1:
            spire(r.grown(0.15), y, r.short * city.random.range(1.3, 1.9), white, skin(.slate))
            b.beam(P3(r.cx, y + r.short * 1.2, r.cz), P3(r.cx, y + r.short * 1.9 + 1.3, r.cz), 0.13, hex(0x5A5148))
        case 2:
            merlons(r.grown(0.3), y, 0.6, 1.15, tone * 1.1, skin(.stone))
            let core = r.grown(-r.short * 0.25)
            b.box(core.cx, y, core.cz, core.w, 1.4, core.d, tone, skin(.stone))
            spire(core.grown(0.2), y + 1.4, core.short * 0.9, white, skin(.slate))
        default:
            merlons(r.grown(0.3), y, 0.6, 1.15, tone * 1.1, skin(.stone))
            plant(Self.brazier, r.cx, r.cz, y: y, scale: 1.8)
        }
    }

    /// Chapel with a steep nave, buttresses, a rose window and a small spire.
    private func hall(_ lot: Rect, _ h: Float) {
        let tone = hex(city.random.pick(shades)) * city.random.range(0.85, 1.05)
        let r = lot.grown(-min(1, lot.short * 0.16))
        let turned = r.d > r.w
        let wall = h * 0.55
        city.mass(r, h)
        b.box(r.cx, 0.17, r.cz, r.w, wall, r.d, tone, skin(.lancet, 1.8, wall))
        b.gable(r.cx, 0.17 + wall, r.cz, r.w + 0.3, r.short * 0.8, r.d + 0.3, white, skin(.slate), ends: tone, turned: turned)
        let n = max(2, Int((turned ? r.d : r.w) / 1.9))
        for k in 0...n {
            let t = Float(k) / Float(n)
            for side in [-1, 1] as [Float] {
                let (x, z) = turned ? (r.cx + side * (r.w / 2 + 0.2), mix(r.z0, r.z1, t)) : (mix(r.x0, r.x1, t), r.cz + side * (r.d / 2 + 0.2))
                b.box(x, 0.17, z, 0.45, wall * 0.8, 0.45, tone * 0.9, skin(.stone))
                spire(Rect(x - 0.27, z - 0.27, x + 0.27, z + 0.27), 0.17 + wall * 0.8, 1.1, tone)
            }
        }
        let size = min(1.8, r.short * 0.5)
        for side in [-1, 1] as [Float] {
            if turned {
                b.box(r.cx, 0.17 + wall * 0.72, r.cz + side * r.d / 2, size, size, 0.12, white, skin(.rose, size))
                b.box(r.cx, 0.17, r.cz + side * r.d / 2, 1.5, wall * 0.66, 0.3, tone, skin(.door, 1.5, wall * 0.66))
            } else {
                b.box(r.cx + side * r.w / 2, 0.17 + wall * 0.72, r.cz, 0.12, size, size, white, skin(.rose, size))
                b.box(r.cx + side * r.w / 2, 0.17, r.cz, 0.3, wall * 0.66, 1.5, tone, skin(.door, 1.5, wall * 0.66))
            }
        }
        let top = 0.17 + wall + r.short * 0.8
        b.box(r.cx, top - 1.2, r.cz, 0.9, 1.9, 0.9, tone, skin(.slit, 1, 1.9))
        spire(Rect(r.cx - 0.6, r.cz - 0.6, r.cx + 0.6, r.cz + 0.6), top + 0.7, 2.6, white, skin(.slate))
    }

    /// Timber houses whose upper floor leans over the street, under steep thatch or slate.
    private func homes(_ lot: Rect) {
        let along = lot.w > lot.d
        let n = max(1, Int(((along ? lot.w : lot.d) / 3.6).rounded()))
        for k in 0..<n {
            let (a, c) = (Float(k) / Float(n), Float(k + 1) / Float(n))
            let cell = along ? Rect(mix(lot.x0, lot.x1, a), lot.z0, mix(lot.x0, lot.x1, c), lot.z1) : Rect(lot.x0, mix(lot.z0, lot.z1, a), lot.x1, mix(lot.z0, lot.z1, c))
            if city.random.chance(0.07) { ruin(cell); continue }
            var r = cell.grown(-0.35)
            if r.short < 1.2 { continue }
            r = Rect(r.x0, max(r.z0, r.z1 - 4.6), min(r.x1, r.x0 + 4.6), r.z1)
            let (low, high) = (city.random.range(1.1, 1.5), city.random.chance(0.6) ? city.random.range(1.3, 1.7) : 0)
            let tone = hex(city.random.pick([0xFFFFFF, 0xF0DCC0, 0xD8C8B8, 0xE8C8A0]))
            b.box(r.cx, 0.17, r.cz, r.w - 0.3, low, r.d - 0.3, tone, skin(.stone))
            b.box(r.cx - r.w * 0.2, 0.17, r.z1 - 0.12, 0.8, 1, 0.1, white, skin(.planks, 1))
            var y = 0.17 + low
            if high > 0 {
                b.box(r.cx, y, r.cz, r.w, high, r.d, tone, skin(.timber, 1.7, high), under: true)
                y += high
            }
            let turned = city.random.chance(0.5)
            let rise = (turned ? r.w : r.d) * city.random.range(0.6, 0.8)
            b.gable(r.cx, y, r.cz, r.w + 0.4, rise, r.d + 0.4, white, skin(city.random.chance(0.55) ? .thatch : .slate), ends: tone * 0.7, turned: turned)
            city.mass(r, y + rise * 0.6)
            b.box(r.cx + r.w * 0.25, y, r.cz - r.d * 0.22, 0.5, rise + 0.5, 0.5, tone * 0.9, skin(.stone))
            if city.random.chance(0.3) { plant(Self.candle, r.x1 + 0.1, r.z1 + 0.1, y: y - 0.4) }
        }
    }

    /// Walls without a roof, broken at different heights, over rubble.
    private func ruin(_ lot: Rect) {
        let r = lot.grown(-0.6)
        if r.short < 1.4 { return }
        for (p, q) in [(P2(r.x0, r.z1), P2(r.x1, r.z1)), (P2(r.x1, r.z1), P2(r.x1, r.z0)), (P2(r.x1, r.z0), P2(r.x0, r.z0)), (P2(r.x0, r.z0), P2(r.x0, r.z1))] {
            let n = max(2, Int(simd_distance(p, q) / 0.9))
            for k in 0..<n {
                let h = city.random.range(0.2, 2.6)
                let c = mix(p, q, (Float(k) + 0.5) / Float(n))
                let run = simd_distance(p, q) / Float(n)
                let flat = abs(p.y - q.y) < 0.01
                b.box(c.x, 0.17, c.y, flat ? run : 0.45, h, flat ? 0.45 : run, hex(0xC8BCA8), skin(.stone))
            }
        }
        scatter(r.grown(-0.4), Int(r.w * r.d * 0.35)) { x, z in b.box(x, 0.17, z, 0.5, city.random.range(0.15, 0.5), 0.4, hex(0xB0A490), skin(.stone)) }
        if city.random.chance(0.5) { plant(Self.brazier, r.cx, r.cz) }
    }

    /// Keep that lost its upper floors.
    private func broken(_ lot: Rect, _ h: Float) {
        let r = lot.grown(-min(1.1, lot.short * 0.15))
        let tone = hex(0xB8AC98)
        city.mass(r, h * 0.7)
        b.box(r.cx, 0.17, r.cz, r.w, h * 0.45, r.d, tone, skin(.slit, 2.4, 3.2))
        let n = 4
        for i in 0..<n {
            for j in 0..<n where i == 0 || j == 0 || i == n - 1 || j == n - 1 {
                let k = city.random.range(0.1, 1) * h * 0.4 * (i + j < n ? 1.2 : 0.6)
                b.box(mix(r.x0, r.x1, (Float(i) + 0.5) / Float(n)), 0.17 + h * 0.45, mix(r.z0, r.z1, (Float(j) + 0.5) / Float(n)), r.w / Float(n), k, r.d / Float(n), tone, skin(.stone))
            }
        }
        scatter(lot.grown(-0.2), 14) { x, z in b.box(x, 0.17, z, 0.6, city.random.range(0.2, 0.7), 0.5, tone, skin(.stone)) }
    }

    private func graves(_ r: Rect) {
        scatter(r, Int(r.w * r.d * 0.12)) { x, z in plant(city.random.pick([Self.grave, .roundTree, Self.stump]), x, z, yaw: city.random.range(-0.2, 0.2)) }
    }

    private func graveyard(_ r: Rect) {
        b.slab(r, 0.19, white, skin(.grass, 8))
        fence(r, 0.17, 1.1, 1.6, hex(0x2B2A2E))
        for x in stride(from: r.x0 + 1, to: r.x1 - 0.8, by: 1.5) {
            for z in stride(from: r.z0 + 1.2, to: r.z1 - 1, by: 2.1) where city.random.chance(0.72) {
                plant(city.random.chance(0.7) ? Self.grave : Self.cross, x, z, yaw: city.random.range(-0.15, 0.15), scale: city.random.range(0.85, 1.2))
                if city.random.chance(0.08) { b.slab(Rect(x - 0.4, z + 0.3, x + 0.4, z + 1.5), 0.2, hex(0x0A0706)) }
            }
        }
        for _ in 0..<Int(r.w * r.d / 45) { plant(city.random.pick([.roundTree, .wideTree, .tallTree]), city.random.range(r.x0 + 1, r.x1 - 1), city.random.range(r.z0 + 1, r.z1 - 1), yaw: city.random.range(0, 6), scale: 1.2) }
        let c = Rect(r.cx - 1.3, r.cz - 1.6, r.cx + 1.3, r.cz + 1.6)
        b.box(c.cx, 0.17, c.cz, c.w, 2.2, c.d, white, skin(.stone), front: skin(.door, 2.6, 2.2))
        b.gable(c.cx, 2.37, c.cz, c.w + 0.4, 1.5, c.d + 0.4, white, skin(.slate), ends: hex(0xB8AC98), turned: true)
        plant(Self.brazier, c.cx - 2, c.z1 + 0.8)
        plant(Self.brazier, c.cx + 2, c.z1 + 0.8)
        city.light(r.cx, c.z1 + 1, 6, P3(1, 0.6, 0.25))
        city.plaza(r.grown(-1), 9)
    }

    // MARK: Models

    override func mesh(_ prop: Prop) -> Builder {
        let m = Builder()
        let (wood, bark, iron) = (hex(0x5A4028), hex(0x4A3E34), hex(0x2E2D31))
        func branch(_ from: P3, _ way: P3, _ thick: Float, _ depth: Int, _ seed: Int) {
            let to = from + way
            m.beam(from, to, thick, bark, end: thick * 0.6)
            if depth == 0 { return }
            for k in 0..<3 {
                let a = Float(seed * 7 + k * 2) * 1.05 + Float(depth)
                let turn = P3(cosf(a) * 0.62, 0.42 + 0.2 * Float(k % 2), sinf(a) * 0.62) * simd_length(way) * 0.86
                branch(mix(from, to, 0.62 + 0.19 * Float(k)), turn, thick * 0.55, depth - 1, seed + k + 1)
            }
        }
        switch prop {
        case .roundTree: branch(.zero, P3(0.1, 1.5, 0), 0.26, 3, 1)
        case .wideTree: branch(.zero, P3(-0.15, 1.2, 0.1), 0.32, 3, 4)
        case .tallTree, .palm: branch(.zero, P3(0.05, 2.1, 0.05), 0.24, 2, 8)
        case .lamp, Self.torch:
            m.beam(.zero, P3(0, 1.7, 0), 0.14, wood)
            m.box(0, 1.6, 0, 0.3, 0.16, 0.3, iron)
            m.sprite(Art.flame.rawValue, density: 9, frames: 4, y: 1.7, loops: true)
        case Self.brazier:
            for a in 0..<3 { m.beam(P3(cosf(Float(a) * 2.1) * 0.4, 0, sinf(Float(a) * 2.1) * 0.4), P3(0, 0.7, 0), 0.09, iron) }
            m.cylinder(0, 0.6, 0, 0.2, 0.45, 0.3, iron, n: 8, top: hex(0xFF7A20), roof: Skin(.neon))
            m.sprite(Art.flame.rawValue, density: 7, frames: 4, y: 0.8, loops: true)
        case Self.candle:
            m.beam(.zero, P3(0.3, 0, 0.3), 0.07, iron)
            m.box(0.3, -0.35, 0.3, 0.2, 0.3, 0.2, hex(0xFFB050), Skin(.neon), top: iron, under: true)
        case Self.grave:
            m.box(0, 0, 0, 0.62, 0.7, 0.16, hex(0x8A8578))
            m.box(0, 0.7, 0, 0.4, 0.16, 0.16, hex(0x8A8578))
            m.box(0, 0, 0.75, 0.7, 0.09, 1.1, hex(0x3A2F22))
        case Self.cross:
            m.box(0, 0, 0, 0.7, 0.2, 0.5, hex(0x7A7568))
            m.box(0, 0.2, 0, 0.18, 1.2, 0.18, hex(0x9A9486))
            m.box(0, 0.9, 0, 0.72, 0.18, 0.18, hex(0x9A9486), under: true)
        case Self.barrel:
            m.cylinder(0, 0, 0, 0.26, 0.34, 0.35, wood, n: 8, open: true)
            m.cylinder(0, 0.35, 0, 0.34, 0.26, 0.35, wood * 1.1, n: 8, top: wood * 0.6)
            m.cylinder(0, 0.3, 0, 0.36, 0.36, 0.09, iron, n: 8, open: true)
        case Self.crate:
            m.box(0, 0, 0, 0.7, 0.6, 0.7, wood * 1.2)
            m.box(0.2, 0.6, 0.1, 0.5, 0.45, 0.5, wood)
        case Self.stump:
            m.cylinder(0, 0, 0, 0.4, 0.3, 0.5, bark, n: 7, top: hex(0x8A7050))
            m.beam(P3(0, 0.5, 0), P3(0.3, 1.1, 0.4), 0.09, wood)
            m.box(0.3, 1, 0.42, 0.1, 0.25, 0.36, hex(0x9AA0A8), under: true)
        case .signal:
            m.beam(.zero, P3(0, 2.3, 0), 0.14, wood)
            m.beam(P3(0, 2.2, 0), P3(0.8, 2.2, 0), 0.12, wood)
            m.box(0.75, 1.3, 0, 0.42, 0.7, 0.42, iron, under: true)
            m.box(0.75, 1.45, 0, 0.44, 0.35, 0.44, white, Skin(.signal), under: true)
        case .stall:
            for p in [P2(-0.8, -0.6), P2(0.8, -0.6), P2(0.8, 0.6), P2(-0.8, 0.6)] { m.beam(P3(p.x, 0, p.y), P3(p.x, 1.3, p.y), 0.09, wood) }
            m.taper(Rect(-1, -0.8, 1, 0.9), Rect(-1, -0.8, 1, -0.7), 1.2, 1.7, white, Skin(.paint))
            m.box(0, 0, 0.1, 1.5, 0.6, 0.7, wood)
            for (x, c) in [(-0.45, 0x9A2A20), (0, 0xC0A060), (0.45, 0x5A7038)] as [(Float, Int)] { m.box(x, 0.6, 0.1, 0.34, 0.16, 0.5, hex(c)) }
        case .car, .van:
            horse(m, 0.62)
            for x in [-0.95, -0.25] as [Float] { for z in [-0.34, 0.34] as [Float] { m.at(x, 0.26, z, yaw: 0) { wheel(m, 0.27, wood * 0.7) } } }
            m.box(-0.6, 0.3, 0, 1.15, 0.3, 0.6, wood, top: hex(0x9A7C3A))
            if prop == .van { m.vault(-0.6, 0.6, 0, 1.15, 0.5, 0.64, hex(0xB8AC90), ends: hex(0x2A211A)) } else { m.box(-0.62, 0.6, 0, 0.9, 0.25, 0.48, hex(0xA08648)) }
            m.beam(P3(-0.05, 0.4, 0), P3(0.4, 0.42, 0), 0.07, wood)
        case .bus:
            horse(m, 1.15)
            horse(m, 0.35)
            m.box(-0.85, 0.35, 0, 1.4, 0.85, 0.72, hex(0x1E1A1E), top: hex(0x2B2529))
            m.box(-0.85, 1.2, 0, 1.55, 0.08, 0.84, hex(0x6A5030))
            m.box(-0.85, 0.7, 0, 0.6, 0.34, 0.75, hex(0xE09030), Skin(.neon))
            for x in [-1.35, -0.35] as [Float] { for z in [-0.4, 0.4] as [Float] { m.at(x, 0.32, z) { wheel(m, 0.33, wood) } } }
            m.box(-0.12, 0.9, 0.4, 0.12, 0.2, 0.12, hex(0xFFB050), Skin(.neon), under: true)
        case .moto:
            horse(m, 0)
            m.box(-0.05, 0.62, 0, 0.2, 0.42, 0.26, white, Skin(.paint))
            m.box(-0.05, 1.02, 0, 0.17, 0.18, 0.17, hex(0x9A9EA6))
            m.beam(P3(0, 0.7, 0.2), P3(0.7, 1.2, 0.2), 0.05, wood)
        case .person: m.sprite(Art.monk.rawValue, density: 11, frames: 2, turns: true)
        case Self.skeleton: m.sprite(Art.bones.rawValue, density: 11, frames: 2, turns: true)
        case Self.knight: m.sprite(Art.knight.rawValue, density: 11, frames: 2, turns: true)
        case .vulture: m.sprite(Art.bat.rawValue, density: 14, frames: 2, loops: true)
        case .capybara:
            m.box(0, 0.12, 0, 0.7, 0.26, 0.24, hex(0x3A3230))
            m.box(0.42, 0.3, 0, 0.26, 0.2, 0.2, hex(0x3A3230))
            m.box(0.5, 0.38, 0, 0.06, 0.05, 0.16, hex(0xFF3010), Skin(.neon))
            for q in [P2(-0.28, -0.08), P2(0.28, -0.08), P2(0.28, 0.08), P2(-0.28, 0.08)] { m.box(q.x, 0, q.y, 0.07, 0.14, 0.07, hex(0x241E1C)) }
        case .train:
            m.box(0, 0.35, 0, 4.2, 0.9, 1, white, .tile(Art.iron.rawValue, 1.4))
            m.gable(0, 1.25, 0, 4.3, 0.55, 1.2, hex(0x2A282C), ends: hex(0x2A282C))
            m.box(0, 0.65, 0, 3.4, 0.3, 1.03, hex(0xE08028), Skin(.neon))
            for x in [-1.6, -0.6, 0.6, 1.6] as [Float] { for z in [-0.5, 0.5] as [Float] { m.at(x, 0.26, z) { wheel(m, 0.27, iron) } } }
        case Self.wings, Self.wingsUp:
            let up: Float = prop == Self.wingsUp ? 1 : -0.35
            let (hide, sail) = (hex(0x5A1E1A), hex(0x7E2C22))
            m.beam(P3(-1.6, 0, 0), P3(1.4, 0.1, 0), 0.75, hide, end: 0.5)
            m.beam(P3(1.3, 0.15, 0), P3(2.5, 0.75, 0), 0.36, hide, end: 0.26)
            m.box(2.8, 0.6, 0, 0.8, 0.36, 0.42, hide)
            m.box(2.95, 0.86, 0, 0.12, 0.1, 0.46, hex(0xFFC030), Skin(.neon))
            m.beam(P3(-1.6, 0, 0), P3(-3.6, 0.3, 0), 0.36, hide, end: 0.08)
            for s in [-1, 1] as [Float] {
                let (a, c, d, e) = (P3(0.9, 0.2, s * 0.3), P3(0.5, 0.3 + up * 1.4, s * 2.4), P3(-0.9, 0.2 + up * 1.7, s * 4.2), P3(-1.2, 0.1, s * 0.3))
                for q in [[a, c, d, e], [e, d, c, a]] { m.quad(q[0], q[1], q[2], q[3], sail) }
                m.beam(a, c, 0.16, hide)
                m.beam(c, d, 0.12, hide)
            }
        default: break
        }
        return m
    }

    private func wheel(_ m: Builder, _ r: Float, _ color: P3) {
        for k in 0..<4 {
            let a = Float(k) * .pi / 4
            m.beam(P3(cosf(a) * r, sinf(a) * r, 0), P3(-cosf(a) * r, -sinf(a) * r, 0), 0.1, color)
        }
    }

    private func horse(_ m: Builder, _ x: Float) {
        let coat = hex(0x6A4A30)
        m.box(x, 0.3, 0, 0.6, 0.28, 0.24, coat)
        m.beam(P3(x + 0.24, 0.5, 0), P3(x + 0.44, 0.84, 0), 0.17, coat)
        m.box(x + 0.52, 0.74, 0, 0.27, 0.15, 0.14, coat)
        for q in [P2(-0.24, -0.07), P2(0.24, -0.07), P2(0.24, 0.07), P2(-0.24, 0.07)] { m.box(x + q.x, 0, q.y, 0.08, 0.32, 0.08, coat * 0.7) }
        m.beam(P3(x - 0.3, 0.52, 0), P3(x - 0.42, 0.2, 0), 0.08, hex(0x2A1C12))
    }

    override func cast(_ prop: Prop, _ instance: Instance, _ t: Float) -> (Prop, Instance)? {
        var i = instance
        switch prop {
        case .person:
            let kind = wrap(i.extra.y * 0.37, 1)
            return (kind < 0.42 ? .person : kind < 0.75 ? Self.skeleton : Self.knight, i)
        case .car, .van:
            if !chosen(i, 0.4) { return nil }
            i.tint.w *= 1.15
        case .bus: i.tint.w *= 1.1
        case .moto: if !chosen(i, 0.7) { return nil }
        case .helicopter: return (.vulture, i)
        case .rotor, .umbrella, .kite: return nil
        case .plane:
            i.tint.w = 2.2
            i.place.y *= 0.7
            return (wrap(t * 1.6, 1) < 0.5 ? Self.wings : Self.wingsUp, i)
        default: break
        }
        return (prop, i)
    }
}

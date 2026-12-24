import Foundation
import simd

extension Cartridge {
    static let metropole = Cartridge(
        name: "metrópole", note: "terra batida em lotes", lines: 432,
        colors: ramp(9, (0.10, 0.97), (0, 0.004, 0), (250, 250)) + ramp(8, (0.20, 0.82), (0.04, 0.075, 0.06), (52, 82)) + ramp(5, (0.24, 0.60), (0.06, 0.11, 0.10), (152, 138))
            + ramp(6, (0.16, 0.76), (0.05, 0.12, 0.07), (268, 222)) + ramp(4, (0.30, 0.64), (0.10, 0.18, 0.15), (28, 32)) + ramp(4, (0.60, 0.94), (0.11, 0.15, 0.11), (72, 102)) + ramp(7, (0.26, 0.66), (0.055, 0.085, 0.08), (56, 68)),
        guise: Guise(
            grade: P4(1.05, 0.55, 1.12, 0.10), ink: P4(0, 0, 0, 0.95), line: P4(0.45, 0, 0.7, 0.6), shade: P4(5, 0.8, 0.4, 0.3),  water: P4(0.02, 0.09, 0.22, 0.95), display: P4(0, 0, 0, 0), pattern: P4(2, 0, 0, 0)),
        kit: Metropole.self,
        weather: { a in
            a.fog = P3(0.42, 0.30, 0.16) * light(a.fog) * 0.8
            a.sky = max(a.sky * P3(1.1, 1, 0.8), P3(0.085, 0.085, 0.105))
            a.mist *= 0.2
        })
}

/// A city planned from above: square lots on bare earth, zones waiting for buildings, power lines, factories and arcologies.
final class Metropole: Kit {
    override var coarse: Float { 1.7 }
    override var crowd: Float { 0 }

    private static let smoke = Prop.own(0), pylon = Prop.own(1), dish = Prop.own(2), blades = [Prop.own(3), Prop.own(4), Prop.own(5)], tank = Prop.own(6), pines = Prop.own(7), pine = Prop.own(8)
    override var extras: [Prop] { (0..<9).map(Prop.own) }

    private var stacks: [P3] = []
    private var mills: [P3] = []
    private var special = 0

    // MARK: Pictures

    private enum Art: Int { case earth, road, plate, teal, brick, marble, stone, blue, bands, peach, green, homes, commerce, industry, lawn, sea, roof, metal, arco, dome }

    override var tiles: [Tile] {
        /// Façade with one window every `step` pixels, some of them lit even by day.
        func front(_ wall: Int, _ joint: Int, _ glass: [Int], _ size: (Int, Int), _ step: (Int, Int), seed: UInt64, _ more: (inout Tile) -> Void = { _ in }) -> Tile {
            Tile(32, wall) { t in
                var random = Random(seed)
                for y in stride(from: 0, to: 32, by: step.1) { t.box(0, y + step.1 - 1, 32, 1, joint) }
                more(&t)
                for y in stride(from: 0, to: 32, by: step.1) {
                    for x in stride(from: 0, to: 32, by: step.0) { t.pane(x + (step.0 - size.0) / 2, y + 1, size.0, size.1, random.pick(glass)) }
                }
            }
        }
        let earth = Tile(32, 0x8E5E34) { t in
            t.specks(170, [0x7C4F2A, 0x9E6C3E, 0x86582F])
            t.box(0, 0, 32, 1, 0x6E4524)
            t.box(0, 0, 1, 32, 0x6E4524)
        }
        let road = Tile(32, 0x5E6066) { t in t.specks(60, [0x56585E, 0x686A70]) }
        let plate = Tile(32, 0x9A9CA0) { t in
            t.box(0, 0, 32, 1, 0x7C7E84)
            t.box(0, 0, 1, 32, 0x7C7E84)
            t.box(1, 1, 31, 1, 0xB2B4B8)
        }
        let teal = front(0x1E6E6A, 0x0E3E40, [0x2FA8A0, 0x2FA8A0, 0x2FA8A0, 0x2FA8A0, 0x1C7E7C, 0x8CE0D0, 0xF4E070], (3, 2), (4, 4), seed: 2)
        let brick = front(0xA8402C, 0x7C2A1C, [0x2A3850, 0x2A3850, 0x2A3850, 0x2A3850, 0x2A3850, 0xF8D860], (2, 2), (4, 4), seed: 3)
        let marble = front(0xE4E4E0, 0xB4B4B4, [0x303848, 0x303848, 0x303848, 0x303848, 0x48587A, 0xF4E070], (2, 3), (4, 4), seed: 4) { t in for x in stride(from: 0, to: 32, by: 4) { t.box(x, 0, 1, 32, 0xFFFFFF) } }
        let stone = front(0x8A6A48, 0x6A4E32, [0x2E2418, 0x2E2418, 0x2E2418, 0x2E2418, 0xF8D048, 0x584430], (2, 2), (4, 4), seed: 5) { t in for x in stride(from: 0, to: 32, by: 16) { t.box(x, 0, 2, 32, 0xA88860) } }
        let blue = front(0x2C58B0, 0x1C3C80, [0x3A78D8, 0x3A78D8, 0x3A78D8, 0x3A78D8, 0x3A78D8, 0x68A8F0, 0x2450A0, 0xD0E8FF], (4, 3), (4, 4), seed: 6)
        let bands = front(0xB8B4A8, 0x8E8A80, [0x38485C, 0x38485C, 0x38485C, 0x38485C, 0x28344A, 0xF4E070], (4, 2), (4, 4), seed: 7)
        let peach = front(0xE0A880, 0xB47C58, [0x6A3830, 0x6A3830, 0xF8E890], (2, 2), (4, 4), seed: 8) { t in for x in stride(from: 0, to: 32, by: 8) { t.box(x, 0, 1, 32, 0xF4CCA8) } }
        let green = front(0x3E6E48, 0x264A30, [0x9CD8A0, 0x1C3424, 0x1C3424, 0xF4E070], (3, 2), (4, 4), seed: 9)
        func zone(_ a: Int, _ c: Int) -> Tile {
            Tile(16, a) { t in
                for i in 0..<16 { t.dot(i, i, hex(c)); t.dot(i, (i + 8) % 16, hex(c)) }
                t.frame(0, 0, 16, 16, c)
            }
        }
        let lawn = Tile(32, 0x4E8A34) { t in
            t.specks(150, [0x3F7A2A, 0x5E9C40])
            t.box(0, 0, 32, 1, 0x3A6E28)
            t.box(0, 0, 1, 32, 0x3A6E28)
        }
        let sea = Tile(32, 0x1C48A0) { t in
            t.specks(70, [0x2458B8, 0x183E8C])
            for (x, y) in [(3, 4), (19, 9), (9, 17), (26, 22), (14, 28)] { t.box(x, y, 3, 1, 0x90B8F0) }
        }
        let roof = Tile(16, 0xE0E0E0) { t in t.courses(4, 4, joint: 0xA0A0A0, 0.06) }
        let metal = Tile(16, 0xC8C8C8) { t in for x in stride(from: 0, to: 16, by: 4) { t.box(x, 0, 1, 16, 0x8E8E8E) } }
        let arco = Tile(32, 0x3A3448) { t in
            t.courses(8, 8, joint: 0x1C1828, 0.15)
            var random = Random(12)
            for y in stride(from: 2, to: 32, by: 8) { for x in stride(from: 1, to: 32, by: 4) { t.neon(x, y, 2, 2, random.pick([0xF8D048, 0xF86838, 0x58E0C0, 0x201C2C, 0x201C2C])) } }
        }
        let dome = Tile(16, 0x78C8D8) { t in
            t.frame(0, 0, 16, 16, 0xE8F8FF)
            t.box(2, 2, 5, 1, 0xD0F4FF)
            t.box(2, 2, 1, 5, 0xD0F4FF)
        }
        return [earth, road, plate, teal, brick, marble, stone, blue, bands, peach, green, zone(0x3E9A3A, 0x2A7228), zone(0x3A68C8, 0x264A98), zone(0xD8B030, 0xA07C18), lawn, sea, roof, metal, arco, dome]
    }

    private static let fronts: [Art] = [.teal, .brick, .marble, .stone, .blue, .bands, .peach, .green]

    override var covers: [Style: Cover] {
        var all: [Style: Cover] = [:]
        for (style, art) in [(.punched, .stone), (.balcony, .peach), (.brise, .bands), (.fins, .marble), (.ribbon, .bands), (.curtain, .blue), (.brickhome, .brick), (.arches, .marble), (.shop, .bands), (.shutter, .metal)] as [(Style, Art)] {
            all[style] = Cover(art.rawValue, 5, 5, keep: style == .punched ? 0.35 : 0)
        }
        all[.asphalt] = Cover(Art.road.rawValue, 4)
        all[.paving] = Cover(Art.plate.rawValue, 4)
        all[.paulista] = Cover(Art.plate.rawValue, 4)
        all[.grass] = Cover(Art.lawn.rawValue, 4)
        all[.pitch] = Cover(Art.lawn.rawValue, 4)
        all[.water] = Cover(Art.sea.rawValue, 8)
        all[.pool] = Cover(Art.sea.rawValue, 8)
        all[.tile] = Cover(Art.roof.rawValue, 2, keep: 0.9)
        all[.shed] = Cover(Art.metal.rawValue, 2, keep: 0.8)
        return all
    }

    private func skin(_ art: Art, _ w: Float = 8, _ h: Float? = nil) -> Skin { .tile(art.rawValue, w, h, vary: city.random.byte()) }
    private func front() -> Skin { skin(city.random.pick(Self.fronts)) }

    // MARK: Streets and lines

    override func street(_ road: Road, _ crossings: [(Float, Float)]) {
        let yellow = hex(0xF0D040)
        for part in cutInterval(road.from, road.to, crossings.map { ($0.0 - $0.1 - 0.6, $0.0 + $0.1 + 0.6) }) where part.1 - part.0 > 3 {
            for a in stride(from: part.0 + 0.5, to: part.1 - 1, by: 2.6) {
                for lane in road.split ? road.ways : road.major ? [-0.12, 0.12] : [0] as [Float] {
                    let (z, w) = (road.split ? lane : road.center + lane * (road.half > 5 ? 8 : 1), Float(0.14))
                    b.slab(road.alongX ? Rect(a, z - w / 2, a + 1.4, z + w / 2) : Rect(z - w / 2, a, z + w / 2, a + 1.4), 0.02, road.half > 5 ? white : yellow)
                }
            }
            for side in [-1, 1] as [Float] {
                let z = road.center + side * (road.half - 0.15)
                b.slab(road.alongX ? Rect(part.0, z - 0.09, part.1, z + 0.09) : Rect(z - 0.09, part.0, z + 0.09, part.1), 0.018, hex(0xB8BAC0))
            }
        }
        if road.major && road.half == 4 { line(road, crossings) }
        city.along(road, crossings, 14) { _, q, _ in city.light(q.x, q.y, 6, P3(1, 0.85, 0.6) * 0.7) }
    }

    /// Pylons and sagging wires beside an avenue.
    private func line(_ road: Road, _ crossings: [(Float, Float)]) {
        let edge = road.center + road.half + 0.55
        var last: P3?
        for a in stride(from: road.from + 4, to: road.to - 2, by: 12.5) {
            let p = road.alongX ? P3(a, 0.14, edge) : P3(edge, 0.14, a)
            if city.town.taken(p.x, p.z) || crossings.contains(where: { abs($0.0 - a) < $0.1 + 0.4 }) { continue }
            plant(Self.pylon, p.x, p.z, y: 0.14, yaw: road.alongX ? 0 : .pi / 2)
            if let q = last, simd_distance(p, q) < 28 {
                for side in [-0.75, 0.75] as [Float] {
                    let off = road.alongX ? P3(0, 5.1, side) : P3(side, 5.1, 0)
                    for k in 0..<5 {
                        func sag(_ t: Float) -> P3 { mix(q, p, t) + off - P3(0, 4 * t * (1 - t) * 0.9, 0) }
                        b.beam(sag(Float(k) / 5), sag(Float(k + 1) / 5), 0.07, hex(0x201820))
                    }
                }
            }
            last = p
        }
    }

    // MARK: Blocks

    override func block(_ r: Rect, _ zone: District, _ far: Bool) {
        b.box(r.cx, 0, r.cz, r.w, 0.14, r.d, hex(0x7A5230), roof: .tile(Art.earth.rawValue, 4))
        if r.short < 5.5 { return scatter(r.grown(-0.8), Int(r.w * r.d * 0.05)) { x, z in plant(Self.pines, x, z, y: 0.14, scale: city.random.range(0.8, 1.2)) } }
        let limit = city.town.clearance(r)
        let remote = far || zone == .outskirts || zone == .butanta || zone == .morumbi
        if limit > 26 && r.short > 13 && (remote || zone == .bras) && city.random.chance(0.34) {
            special += 1
            switch special % 6 {
            case 0: return plantPower(r)
            case 1: return arcology(r, 0)
            case 2: return arcology(r, 1)
            case 3: return arcology(r, 2)
            case 4: return arcology(r, 3)
            default: return windFarm(r)
            }
        }
        if zone == .butanta || city.random.chance(0.05) { return park(r) }
        let inner = r.grown(-0.95)
        city.lots(inner, City.lot(zone) * 1.05) { lot in
            let (kind, height) = city.rise(lot, zone)
            if city.random.chance(remote ? 0.3 : 0.1) { return empty(lot, kind) }
            switch kind {
            case .house, .brick: suburb(lot)
            case .shed, .parking: factory(lot)
            case .crane: site(lot, height)
            case .shop: height > 5 || lot.short > 5 ? store(lot) : suburb(lot)
            default: height > 9 ? tower(lot, height * 1.08) : flats(lot, height)
            }
        }
    }

    private func pad(_ r: Rect, _ art: Art = .plate) -> Rect {
        b.slab(r.grown(-0.12), 0.17, white, .tile(art.rawValue, 4))
        return r.grown(-min(0.55, r.short * 0.1))
    }

    private func empty(_ lot: Rect, _ kind: City.Kind) {
        if city.random.chance(0.35) { return scatter(lot.grown(-0.6), Int(lot.w * lot.d * 0.09)) { x, z in plant(Self.pines, x, z, y: 0.14, scale: city.random.range(0.8, 1.3)) } }
        let art: Art = kind == .shed || kind == .parking || kind == .crane ? .industry : kind == .office || kind == .glass || kind == .shop ? .commerce : .homes
        b.slab(lot.grown(-0.2), 0.16, white, .tile(art.rawValue, 2))
    }

    private func roofTop(_ r: Rect, _ y: Float) {
        b.box(r.cx, y, r.cz, r.w + 0.12, 0.3, r.d + 0.12, hex(0xD0CCC0), top: hex(0x8E8A84))
        if r.short < 2 { return }
        b.box(r.cx - r.w * 0.2, y + 0.3, r.cz, r.w * 0.32, 0.8, r.d * 0.36, hex(0xA8A49C), top: hex(0x6E6A66))
        if city.random.chance(0.5) { b.cylinder(r.cx + r.w * 0.22, y + 0.3, r.cz + r.d * 0.16, 0.5, 0.5, 0.9, hex(0xC84830), n: 8, top: hex(0xE07048)) } else { b.box(r.cx + r.w * 0.22, y + 0.3, r.cz - r.d * 0.16, 0.7, 0.45, 0.7, hex(0xE8E4DC)) }
    }

    /// One of seven tower shapes on a square plan.
    private func tower(_ lot: Rect, _ h: Float) {
        var r = pad(lot)
        if r.w > r.d * 1.35 { r = Rect(r.x0, r.z0, r.x0 + r.d * 1.35, r.z1) } else if r.d > r.w * 1.35 { r = Rect(r.x0, r.z0, r.x1, r.z0 + r.w * 1.35) }
        city.mass(r, h)
        let (y, wall) = (Float(0.17), front())
        let (cx, cz) = (r.cx, r.cz)
        func mast(_ at: Float, _ tall: Float) {
            b.beam(P3(cx, at, cz), P3(cx, at + tall, cz), 0.2, hex(0xE8E4DC), end: 0.1)
            b.box(cx, at + tall, cz, 0.28, 0.28, 0.28, hex(0xFF2818), Skin(.beacon))
        }
        switch city.random.int(0, 6) {
        case 0: // three setbacks and a crown
            var top = y
            for (k, share) in ([0.5, 0.8, 1] as [Float]).enumerated() {
                b.box(cx, top, cz, r.w, h * share - top, r.d, white, wall)
                b.box(cx, h * share - 0.25, cz, r.w + 0.2, 0.3, r.d + 0.2, hex(0xE8E0CC), top: hex(0x9A948A))
                top = h * share
                if k < 2 { r = r.grown(-r.short * 0.13) }
            }
            spire(r.grown(-0.2), h, r.short * 0.8, hex(city.random.pick([0x3E8E7A, 0xC8A040, 0x4A5A78])))
            mast(h + r.short * 0.7, 2.2)
        case 1: // twins on a shared base
            b.box(cx, y, cz, r.w, 2, r.d, white, skin(.bands), top: hex(0x9A948A))
            for s in [-1, 1] as [Float] {
                let tall = s < 0 ? h : h * 0.86
                b.box(cx + s * r.w * 0.26, 2.1, cz, r.w * 0.4, tall - 2.1, r.d * 0.7, white, wall, top: hex(0x8E8A84))
                b.box(cx + s * r.w * 0.26, tall, cz, r.w * 0.3, 0.6, r.d * 0.5, hex(0xC8C4BC))
            }
            b.box(cx, h * 0.55, cz, r.w * 0.3, 1, r.d * 0.3, hex(0xE8E4DC), under: true)
        case 2: // drum with a dome
            let radius = r.short * 0.48
            b.cylinder(cx, y, cz, radius, radius, h - radius * 0.6, white, wall, n: 18)
            b.cylinder(cx, h - radius * 0.6, cz, radius * 1.06, radius * 1.06, 0.3, hex(0xE8E4DC), n: 18, top: hex(0x9A948A))
            b.dome(cx, h - radius * 0.6 + 0.3, cz, radius * 0.8, radius * 0.7, radius * 0.8, white, .tile(Art.dome.rawValue, 1), n: 16, rows: 4)
        case 3: // slab under a slanted glass roof
            b.box(cx, y, cz, r.w, h * 0.84, r.d, white, wall)
            b.taper(r, Rect(r.x0, r.z0, r.x0 + r.w * 0.12, r.z1), y + h * 0.84, h + 1.2, hex(0x9CC8E0), skin(.dome, 1.4))
        case 4: // chamfered plan
            let e = r.short * 0.26
            b.prism([P2(r.x0 + e, r.z1), P2(r.x1 - e, r.z1), P2(r.x1, r.z1 - e), P2(r.x1, r.z0 + e), P2(r.x1 - e, r.z0), P2(r.x0 + e, r.z0), P2(r.x0, r.z0 + e), P2(r.x0, r.z1 - e)], y, h, white, wall, top: hex(0x8E8A84))
            b.cylinder(cx, h, cz, r.short * 0.3, r.short * 0.3, 0.8, hex(0xC8C4BC), n: 12)
            mast(h + 0.8, 3)
        case 5: // cross
            b.box(cx, y, cz, r.w, h * 0.88, r.d * 0.45, white, wall, top: hex(0x8E8A84))
            b.box(cx, y, cz, r.w * 0.45, h, r.d, white, wall, top: hex(0x8E8A84))
            b.box(cx, h, cz, r.w * 0.3, 0.8, r.d * 0.4, hex(0xC84830))
        default: // plain slab with a coloured core
            b.box(cx, y, cz, r.w, h, r.d, white, wall)
            b.box(r.x1 + 0.02, y, cz, 0.5, h + 0.9, r.d * 0.26, hex(city.random.pick([0xC84830, 0x3A68C8, 0xE8B838, 0xE8E4DC])))
            roofTop(r, y + h)
        }
    }

    private func flats(_ lot: Rect, _ h: Float) {
        let r = pad(lot)
        b.box(r.cx, 0.17, r.cz, r.w, h, r.d, white, front())
        city.mass(r, h)
        roofTop(r, 0.17 + h)
    }

    private func store(_ lot: Rect) {
        let r = pad(lot)
        let h = city.random.range(1.8, 3.4)
        b.box(r.cx, 0.17, r.cz, r.w, h, r.d, white, front(), top: hex(0x9A948A))
        b.box(r.cx, 0.17 + h, r.z1 - 0.1, r.w * 0.7, 0.9, 0.2, hex(city.random.pick([0xE83828, 0x2F6FD8, 0xF4C22C])), under: true)
        for k in 0..<3 { b.box(mix(r.x0 + 0.8, r.x1 - 0.8, Float(k) / 2), 0.17 + h, r.cz - 0.4, 0.6, 0.4, 0.6, hex(0xD8D4CC)) }
        city.mass(r, h)
    }

    /// Rows of small houses, each with its lawn.
    private func suburb(_ lot: Rect) {
        let (nx, nz) = (max(1, Int((lot.w / 2.7).rounded())), max(1, Int((lot.d / 2.7).rounded())))
        for i in 0..<nx {
            for j in 0..<nz {
                let r = Rect(mix(lot.x0, lot.x1, Float(i) / Float(nx)), mix(lot.z0, lot.z1, Float(j) / Float(nz)), mix(lot.x0, lot.x1, Float(i + 1) / Float(nx)), mix(lot.z0, lot.z1, Float(j + 1) / Float(nz)))
                b.slab(r.grown(-0.08), 0.17, white, .tile(Art.lawn.rawValue, 4))
                if city.random.chance(0.12) { plant(Self.pines, r.cx, r.cz, y: 0.17, scale: 0.9); continue }
                let body = r.grown(-r.short * 0.19)
                let wall = hex(city.random.pick([0xF4F0E4, 0xE8D0A0, 0xC8D8E8, 0xE8B8A0, 0xF4F0E4]))
                b.box(body.cx, 0.17, body.cz, body.w, 1, body.d, wall)
                for x in [-0.25, 0.25] as [Float] { b.box(body.cx + x * body.w, 0.45, body.z1, 0.3, 0.35, 0.06, hex(0x2A3850)); b.box(body.x1, 0.45, body.cz + x * body.d, 0.06, 0.35, 0.3, hex(0x2A3850)) }
                b.gable(body.cx, 1.17, body.cz, body.w + 0.3, body.short * 0.42, body.d + 0.3, hex(city.random.pick([0xC83C28, 0x8A4A2C, 0x3E5E9A, 0x4A7A4A, 0x707078])), .tile(Art.roof.rawValue, 2), ends: wall, turned: city.random.chance(0.5))
                if city.random.chance(0.6) { plant(Self.pine, r.x1 - 0.3, r.z1 - 0.3, y: 0.17, scale: 0.8) }
            }
        }
        city.mass(lot, 1.2)
    }

    private func factory(_ lot: Rect) {
        let r = pad(lot)
        b.box(r.cx - r.w * 0.12, 0.17, r.cz, r.w * 0.7, 2.2, r.d * 0.9, hex(0xB8A890), skin(.metal, 2))
        let n = max(2, Int(r.w * 0.7 / 1.7))
        for k in 0..<n {
            let x0 = r.cx - r.w * 0.47 + Float(k) * r.w * 0.7 / Float(n)
            b.taper(Rect(x0, r.cz - r.d * 0.45, x0 + r.w * 0.7 / Float(n), r.cz + r.d * 0.45), Rect(x0, r.cz - r.d * 0.45, x0 + 0.03, r.cz + r.d * 0.45), 2.37, 3.3, hex(0x8E9298), skin(.metal, 2))
        }
        for z in [r.z0 + 0.8, r.z1 - 0.8] {
            let h = city.random.range(5, 8)
            b.cylinder(r.x1 - 0.6, 0.17, z, 0.55, 0.4, h, hex(0xC8C0B4), n: 10, top: hex(0x201C1C))
            for y in [0.72, 0.9] as [Float] { b.cylinder(r.x1 - 0.6, 0.17 + h * y, z, 0.5, 0.48, h * 0.08, hex(0xD83828), n: 10, open: true) }
            stacks.append(P3(r.x1 - 0.6, 0.3 + h, z))
        }
        b.cylinder(r.x1 - 0.8, 0.17, r.cz, 0.9, 0.9, 1.5, hex(0xE8E4DC), n: 12, top: hex(0xC8C4BC))
        city.mass(r, 3)
    }

    private func site(_ lot: Rect, _ h: Float) {
        let r = lot.grown(-0.6)
        b.slab(lot.grown(-0.2), 0.16, hex(0xC89858))
        for k in 0..<max(2, Int(h * 0.4 / 1.4)) {
            let y = 0.17 + Float(k) * 1.4
            for x in stride(from: r.x0 + 0.2, through: r.x1, by: (r.w - 0.4) / 2) { for z in stride(from: r.z0 + 0.2, through: r.z1, by: (r.d - 0.4) / 2) { b.box(x, y, z, 0.24, 1.4, 0.24, hex(0xE8A030)) } }
            b.box(r.cx, y + 1.3, r.cz, r.w, 0.14, r.d, hex(0xB0A898), under: true)
        }
    }

    private func park(_ r: Rect) {
        let g = r.grown(-0.7)
        b.slab(g, 0.17, white, .tile(Art.lawn.rawValue, 4))
        b.cylinder(g.cx, 0.17, g.cz, 2, 2, 0.35, hex(0xD8D4CC), n: 12, top: hex(0x3A70D0), roof: Skin(.pool))
        b.beam(P3(g.cx, 0.4, g.cz), P3(g.cx, 2, g.cz), 0.3, white, Skin(.jet))
        for a in 0..<4 { b.at(g.cx, 0, g.cz, yaw: Float(a) * .pi / 2) { b.slab(Rect(2, -0.4, g.short / 2, 0.4), 0.18, hex(0xD8C8A0)) } }
        scatter(g.grown(-0.6), Int(g.w * g.d * 0.07)) { x, z in if hypotf(x - g.cx, z - g.cz) > 3 && abs(x - g.cx) > 0.9 && abs(z - g.cz) > 0.9 { plant(Self.pines, x, z, y: 0.17, scale: city.random.range(0.8, 1.2)) } }
    }

    // MARK: Large works

    private func plantPower(_ r: Rect) {
        let g = pad(r.grown(-0.8))
        for (x, z) in [(-0.27, -0.24), (0.24, -0.27)] as [(Float, Float)] {
            let c = P2(g.cx + x * g.w, g.cz + z * g.d)
            for (k, k2, y0, y1) in [(1, 0.74, 0, 0.45), (0.74, 0.66, 0.45, 0.72), (0.66, 0.74, 0.72, 1)] as [(Float, Float, Float, Float)] { b.cylinder(c.x, 0.17 + y0 * 9, c.y, 3.2 * k, 3.2 * k2, (y1 - y0) * 9, hex(0xD0CCC4), n: 18, top: hex(0x504C4C), open: y1 < 1) }
            b.cylinder(c.x, 8, c.y, 2.36, 2.38, 0.5, hex(0xD83828), n: 18, open: true)
            for q in [-0.8, 0.8] as [Float] { stacks.append(P3(c.x + q, 9.3, c.y)) }
        }
        b.box(g.cx - g.w * 0.1, 0.17, g.cz + g.d * 0.26, g.w * 0.6, 3, g.d * 0.3, hex(0xB0A08C), skin(.metal, 2), top: hex(0x8A8680))
        for k in 0..<3 { b.cylinder(g.cx + g.w * 0.3, 0.17, g.cz + g.d * (0.12 + 0.14 * Float(k)), 1, 1, 1.8, hex(0xE8E4DC), n: 12, top: hex(0xC84830)) }
        city.mass(g, 5)
    }

    private func windFarm(_ r: Rect) {
        let g = r.grown(-0.9)
        b.slab(g, 0.17, white, .tile(Art.lawn.rawValue, 4))
        for x in [0.22, 0.78] as [Float] { for z in [0.2, 0.75] as [Float] {
            let p = P3(mix(g.x0, g.x1, x), 0.17, mix(g.z0, g.z1, z))
            b.cylinder(p.x, p.y, p.z, 0.34, 0.18, 8, hex(0xF0F0F0), n: 8)
            b.box(p.x, 8, p.z + 0.2, 0.5, 0.5, 1.1, hex(0xE0E0E0), under: true)
            mills.append(P3(p.x, 8.3, p.z + 0.85))
        } }
        plant(Self.dish, g.cx, g.cz, y: 0.17, scale: 1.4)
        plant(Self.tank, g.cx + g.w * 0.05, g.z1 - 1.6, y: 0.17)
    }

    /// Self-contained city under one roof, in four designs.
    private func arcology(_ r: Rect, _ kind: Int) {
        let g = pad(r.grown(-0.8))
        let (x, z, s) = (g.cx, g.cz, g.short * 0.47)
        let wall = Skin.tile(Art.arco.rawValue, 5)
        switch kind {
        case 0: // stepped fortress
            var y: Float = 0.17
            for (k, h) in [(1, 5), (0.82, 6), (0.6, 6), (0.36, 7)] as [(Float, Float)] {
                b.cylinder(x, y, z, s * k, s * k * 0.94, h, hex(0xE0C8D8), wall, n: 8, top: hex(0x5A5268), faceted: true)
                b.cylinder(x, y + h - 0.5, z, s * k, s * k, 0.5, hex(0xD8A038), n: 8, open: true, faceted: true)
                y += h
            }
            for a in 0..<4 { let q = Float(a) * .pi / 2 + .pi / 4; b.cylinder(x + cosf(q) * s * 0.9, 0.17, z + sinf(q) * s * 0.9, 0.9, 0.7, 13, hex(0x8A7E98), n: 8, top: hex(0xF86838), roof: Skin(.neon)) }
            b.beam(P3(x, y, z), P3(x, y + 5, z), 0.3, hex(0xE8E4DC))
            b.box(x, y + 5, z, 0.5, 0.5, 0.5, hex(0xFF2818), Skin(.beacon))
        case 1: // garden terraces under glass
            var y: Float = 0.17
            for k in 0..<5 {
                let radius = s * (1 - Float(k) * 0.15)
                b.cylinder(x, y, z, radius, radius, 2.7, hex(0xF0ECE0), skin(.marble), n: 14, top: hex(0x4E8A34), roof: .tile(Art.lawn.rawValue, 4))
                for t in 0..<(14 - k * 2) { let a = Float(t) / Float(14 - k * 2) * tau; plant(Self.pine, x + cosf(a) * radius * 0.92, z + sinf(a) * radius * 0.92, y: y + 2.7, scale: 1.1) }
                y += 2.7
            }
            b.dome(x, y, z, s * 0.4, s * 0.55, s * 0.4, white, .tile(Art.dome.rawValue, 1), n: 16, rows: 6)
        case 2: // bent horns
            b.cylinder(x, 0.17, z, s, s * 0.72, 4, hex(0x584868), wall, n: 12, top: hex(0x2E2638))
            for a in 0..<5 {
                let q = Float(a) * tau / 5
                var p = P3(x + cosf(q) * s * 0.66, 4, z + sinf(q) * s * 0.66)
                for k in 0..<7 {
                    let lean = P3(cosf(q + Float(k) * 0.35), 0, sinf(q + Float(k) * 0.35)) * (0.5 - Float(k) * 0.12)
                    let next = p + lean + P3(0, 2.6, 0)
                    b.beam(p, next, 2.1 - Float(k) * 0.26, hex(0x4A3C5C), wall, end: 1.84 - Float(k) * 0.26)
                    p = next
                }
                b.box(p.x, p.y, p.z, 0.5, 0.5, 0.5, hex(0xC850F0), Skin(.neon))
            }
            b.dome(x, 4, z, s * 0.42, 9, s * 0.42, hex(0x7A5A90), wall, n: 12, rows: 6)
        default: // dome on engines
            for a in 0..<6 { let q = Float(a) * tau / 6; b.cylinder(x + cosf(q) * s * 0.7, 0.17, z + sinf(q) * s * 0.7, 1.4, 0.8, 3.4, hex(0x9A9CA4), n: 10, top: hex(0x504C58)) }
            b.cylinder(x, 3.4, z, s * 0.86, s, 2.4, hex(0xE8E8F0), wall, n: 18)
            b.cylinder(x, 5.8, z, s, s, 0.7, hex(0xE8E8F0), n: 18, top: hex(0xB8BAC4))
            b.dome(x, 6.5, z, s * 0.92, s * 1.05, s * 0.92, white, .tile(Art.dome.rawValue, 1), n: 18, rows: 7)
            for k in 0..<3 { b.box(x + Float(k - 1) * 2.2, 6.5, z, 1.4, 3 + Float(k % 2) * 3, 1.4, white, skin(.teal)) }
            b.beam(P3(x, 6.4 + s, z), P3(x, 11.5 + s, z), 0.3, hex(0xE8E4DC))
        }
        city.mass(g, 14)
    }

    override func finish() {
        for p in [P2(-88, 45), P2(140, -120), P2(-120, 140), P2(170, 20)] where !city.town.taken(p.x, p.y) && city.town.dry(p.x, p.y) { plant(Self.tank, p.x, p.y, scale: 1.3) }
    }

    // MARK: Motion

    override func emit(_ t: Float, _ put: (Prop, Instance) -> Void) {
        for (k, p) in stacks.enumerated() {
            for n in 0..<5 {
                let a = wrap(t * 0.22 + Float(n) / 5 + Float(k) * 0.13, 1)
                put(Self.smoke, Instance(p.x + a * 3.4, p.y + a * 4.6, p.z - a * 1.5, tint: P3(repeating: mix(0.55, 0.85, a)), scale: 0.45 + a * 1.1))
            }
        }
        for (k, p) in mills.enumerated() { put(Self.blades[Int(t * 9 + Float(k)) % 3], Instance(p.x, p.y, p.z)) }
    }

    // MARK: Models

    override func mesh(_ prop: Prop) -> Builder {
        let m = Builder()
        let (steel, dark) = (hex(0x9A9CA4), hex(0x2A2830))
        func pine(_ x: Float, _ z: Float, _ k: Float) {
            m.cylinder(x, 0, z, 0.5 * k, 0.32 * k, 0.75 * k, hex(0x2A6A2A), n: 6)
            m.cylinder(x, 0.6 * k, z, 0.48 * k, 0.02, 1.2 * k, hex(0x3A8234), n: 6)
        }
        switch prop {
        case .roundTree, .wideTree, .tallTree, .palm, Self.pines:
            pine(0, 0, 1.25); pine(0.62, 0.3, 0.95); pine(-0.35, 0.6, 0.85)
        case Self.pine: pine(0, 0, 1)
        case Self.smoke: m.dome(0, 0, 0, 1, 1, 1, white, Skin(.paint), n: 8, rows: 3)
        case Self.pylon:
            m.lattice(0, 0, 0, 0.42, 0.14, 5.4, 4, 0.13, [hex(0xB8BAC4)])
            m.box(0, 4.9, 0, 0.16, 0.16, 1.9, hex(0xB8BAC4))
        case Self.blades[0], Self.blades[1], Self.blades[2]:
            let turn = Float(Self.blades.firstIndex(of: prop)!) * 0.7
            for k in 0..<3 { let a = Float(k) * tau / 3 + turn; m.beam(.zero, P3(cosf(a) * 3.4, sinf(a) * 3.4, 0), 0.34, white, end: 0.12) }
        case Self.dish:
            m.box(0, 0, 0, 1.4, 1, 1.4, steel)
            m.beam(P3(0, 1, 0), P3(0, 2, 0), 0.3, steel)
            m.frame(simd_float3x3(P3(0.8, 0.6, 0), P3(-0.6, 0.8, 0), P3(0, 0, 1)), P3(0, 2, 0)) { m.cylinder(0, 0, 0, 0.3, 1.9, 0.7, hex(0xF0F0F0), n: 14, top: hex(0xC8CCD8)); m.beam(P3(0, 0.6, 0), P3(0, 1.7, 0), 0.1, dark) }
        case Self.tank:
            for q in [P2(-0.8, -0.8), P2(0.8, -0.8), P2(0.8, 0.8), P2(-0.8, 0.8)] { m.beam(P3(q.x, 0, q.y), P3(q.x * 0.7, 3.4, q.y * 0.7), 0.17, steel) }
            m.cylinder(0, 3.2, 0, 1.3, 1.3, 1.5, hex(0x7AB0D8), n: 12)
            m.cylinder(0, 4.7, 0, 1.4, 0.1, 0.8, hex(0xD83828), n: 12)
        case .lamp, .signal, .stall, .kite, .capybara, .umbrella, .person, .vulture: break
        case .car, .van, .moto:
            m.box(0, 0.05, 0, 1.15, 0.26, 0.56, white, Skin(.paint))
            m.box(-0.08, 0.31, 0, 0.56, 0.2, 0.48, dark, top: P3(1, 1, 1), roof: Skin(.paint))
            m.box(0.58, 0.12, 0, 0.04, 0.1, 0.44, hex(0xFFF8D0), Skin(.head))
            m.box(-0.58, 0.12, 0, 0.04, 0.1, 0.44, hex(0xC01818), Skin(.tail))
        case .bus:
            m.box(0, 0.08, 0, 2.7, 0.75, 0.66, hex(0xF4C830), top: hex(0xF8DC70))
            m.box(0, 0.42, 0, 2.5, 0.24, 0.68, dark)
            m.box(1.36, 0.2, 0, 0.04, 0.12, 0.5, hex(0xFFF8D0), Skin(.head))
        case .train:
            m.box(0, 0.15, 0, 4.6, 1, 1, hex(0xD8DCE4), top: hex(0x9A9CA4))
            m.box(0, 0.55, 0, 4.3, 0.32, 1.03, dark)
            m.box(0, 0.3, 0, 4.62, 0.14, 1.03, white, Skin(.paint))
        case .helicopter:
            m.box(0.1, 0.3, 0, 1.1, 0.5, 0.56, hex(0xE83828))
            m.box(0.5, 0.42, 0, 0.4, 0.3, 0.58, dark)
            m.beam(P3(-0.4, 0.6, 0), P3(-1.6, 0.7, 0), 0.18, hex(0xE83828))
            m.box(-1.6, 0.6, 0, 0.2, 0.44, 0.08, hex(0xF4F0E4))
        case .rotor: for k in 0..<2 { m.at(0, 0, 0, yaw: Float(k) * .pi / 2) { m.box(0, 0.92, 0, 2.8, 0.03, 0.14, hex(0xE8E8E8), under: true) } }
        case .plane: return Props.mesh(.plane)
        default: break
        }
        return m
    }

    override func cast(_ prop: Prop, _ instance: Instance, _ t: Float) -> (Prop, Instance)? {
        var i = instance
        switch prop {
        case .car, .van, .moto:
            if prop == .moto || !chosen(i, 0.5) { return nil }
            i.tint = P4(hex([0xE83828, 0x2F6FD8, 0xF4F4F0, 0xF4C830, 0x38A048, 0x383840][Int(wrap(i.extra.y * 1.7, 1) * 6) % 6]), i.tint.w * 1.15)
        case .plane: i.tint.w *= 1.3
        default: break
        }
        return (prop, i)
    }
}

import Foundation
import simd

extension Cartridge {
    static let parque = Cartridge(
        name: "parque", note: "gramado e tinta fresca", lines: 464,
        colors: ramp(10, (0.12, 0.99), (0.01, 0.008, 0), (250, 240)) + ramp(10, (0.26, 0.90), (0.08, 0.17, 0.15), (146, 122)) + ramp(7, (0.28, 0.88), (0.06, 0.09, 0.07), (58, 85))
            + ramp(7, (0.28, 0.88), (0.10, 0.17, 0.07), (260, 232)) + ramp(6, (0.30, 0.78), (0.11, 0.21, 0.12), (26, 34)) + ramp(6, (0.50, 0.95), (0.12, 0.18, 0.13), (58, 102))
            + ramp(5, (0.40, 0.88), (0.12, 0.17, 0.07), (350, 2)) + ramp(4, (0.35, 0.78), (0.11, 0.15, 0.08), (300, 312)) + ramp(4, (0.38, 0.86), (0.07, 0.10, 0.07), (188, 196)),
        guise: Guise(
            grade: P4(1.08, 0.2, 1.42, 0.03), ink: P4(0, 0, 0, 0.5), line: P4(0.25, 0, 0.6, 0.7), shade: P4(0, 0.7, 0.4, 0),  water: P4(0.05, 0.22, 0.42, 0.9), display: P4(0, 0, 0, 0)),
        kit: Parque.self,
        weather: { a in
            a.sunColor = a.sunColor * 0.7 + P3(0.95, 0.85, 0.65) * light(a.sunColor) * 0.3
            a.sky = max(a.sky * 1.1, P3(0.20, 0.25, 0.42))
            a.ground = max(a.ground * 1.2, P3(0.17, 0.17, 0.24))
            a.fog = P3(0.20, 0.42, 0.62) * max(0.25, light(a.fog))
            a.night *= 0.7
            a.mist *= 0.2
        })
}

/// An amusement park: raised lawns with coasters, wheels, tents, ponds and stalls, and paths full of visitors.
final class Parque: Kit {
    override var coarse: Float { 2 }
    override var crowd: Float { 130 }

    private static let coach = [Prop.own(0), Prop.own(1), Prop.own(2)], wheel = [Prop.own(3), Prop.own(4), Prop.own(5), Prop.own(6)], ship = (7..<12).map(Prop.own)
    private static let gondola = Prop.own(12), horses = Prop.own(13), twist = Prop.own(14), lift = Prop.own(15), monorail = Prop.own(16), swan = Prop.own(17)
    private static let bench = Prop.own(18), bin = Prop.own(19), flowers = Prop.own(20), balloon = Prop.own(21), burger = Prop.own(22), cone = Prop.own(23), soda = Prop.own(24), kiosk = Prop.own(25), holder = Prop.own(26), flag = Prop.own(27), topiary = Prop.own(28)
    override var extras: [Prop] { (0..<29).map(Prop.own) }

    /// Closed track with the time each point is reached.
    private struct Track {
        var points: [P3]
        var times: [Float]
        var tint: P3
    }
    private var tracks: [Track] = []
    private var wheels: [(P3, Float, Float, P3)] = []
    private var ships: [(P3, Float)] = []
    private var spinners: [(Prop, P3, Float, P3)] = []
    private var drops: [(P3, Float)] = []
    private var loose: [P3] = []

    // MARK: Pictures

    private enum Art: Int { case lawn, path, earth, brick, plaster, shingle, planks, metal, hedge, flowers, tent, glass, guest, holder }

    override var tiles: [Tile] {
        let lawn = Tile(64, 0x4C9A2E) { t in
            for y in 0..<64 { for x in 0..<64 where (x / 16 + y / 16) % 2 == 0 { t.color[y * 64 + x] *= 1.13 } }
            for y in 0..<64 { for x in 0..<64 where (x + y) % 8 == 0 { t.color[y * 64 + x] *= 0.93 } }
            t.specks(50, [0x63B53C, 0x3E8526])
        }
        let path = Tile(32, 0xA39C94) { t in
            for y in stride(from: 0, to: 32, by: 16) { for x in stride(from: 0, to: 32, by: 16) {
                t.box(x, y, 16, 1, 0x7E776F)
                t.box(x, y, 1, 16, 0x7E776F)
                t.box(x + 1, y + 1, 15, 1, 0xB9B2A9)
            } }
            t.specks(20, [0x948D85, 0xB0A9A0])
        }
        let earth = Tile(32, 0x8A5A2E) { t in
            for y in 0..<32 { for x in 0..<32 where (y + (x / 5) % 3) % 7 < 2 { t.color[y * 32 + x] *= 0.78 } }
            t.grain(0.08)
        }
        let brick = Tile(32, 0xB5482E) { t in
            t.courses(8, 4, joint: 0xD8B090, 0.1)
            t.box(7, 7, 18, 19, 0xF4EAD0)
            t.pane(9, 9, 14, 15, 0x3E6E9E)
            t.box(15, 9, 2, 15, 0xF4EAD0)
            t.box(9, 15, 14, 2, 0xF4EAD0)
            t.box(10, 10, 4, 1, 0x9CC8E8)
            t.box(6, 25, 20, 2, 0xFFFFFF)
        }
        let plaster = Tile(32, 0xF4ECD8) { t in
            t.box(0, 30, 32, 2, 0xC9BC9C)
            t.box(3, 7, 5, 17, 0x3F7A4E)
            t.box(24, 7, 5, 17, 0x3F7A4E)
            for y in stride(from: 8, to: 24, by: 2) { t.box(3, y, 5, 1, 0x2F5E3C); t.box(24, y, 5, 1, 0x2F5E3C) }
            t.box(8, 6, 16, 19, 0xFFFFFF)
            t.pane(9, 7, 14, 16, 0x4678A8)
            t.box(15, 7, 2, 16, 0xFFFFFF)
            t.box(9, 14, 14, 1, 0xFFFFFF)
            t.box(7, 25, 18, 3, 0xD8483C)
        }
        let shingle = Tile(16, 0xE8E8E8) { t in t.courses(4, 4, joint: 0x909090, 0.08, light: 0.05) }
        let planks = Tile(16, 0xF0F0F0) { t in
            for x in stride(from: 0, to: 16, by: 4) { t.box(x, 0, 1, 16, 0xB0B0B0); t.box(x + 1, 0, 1, 16, 0xFFFFFF) }
        }
        let metal = Tile(16, 0xDADADA) { t in for x in stride(from: 0, to: 16, by: 4) { t.box(x, 0, 2, 16, 0xA8A8A8) } }
        let hedge = Tile(32, 0x2E7A24) { t in
            t.grain(0.22)
            t.specks(120, [0x49A236, 0x1F5A1A, 0x5DB544])
        }
        let flowers = Tile(32, 0x5C3A20) { t in
            t.grain(0.1)
            for y in stride(from: 1, to: 32, by: 4) { for x in stride(from: (y / 4) % 2 * 2, to: 32, by: 4) {
                t.dot(x, y + 1, hex(0x3E9A2E))
                t.box(x, y, 2, 2, [0xF23C3C, 0xF8D838, 0xF47AC0, 0xFFFFFF][(x / 8 + y / 8) % 4])
            } }
        }
        let tent = Tile(16, 0xFFFFFF) { t in
            t.box(0, 0, 8, 16, 0xFFFFFF)
            t.box(8, 0, 8, 16, 0x707070)
        }
        let glass = Tile(32, 0x7FB4D8) { t in
            for y in stride(from: 0, to: 32, by: 8) {
                for x in stride(from: 0, to: 32, by: 8) {
                    t.pane(x + 1, y + 1, 7, 7, (x / 8 + y / 8) % 3 == 0 ? 0x5C98C4 : 0x78AED2)
                    t.box(x + 2, y + 2, 2, 1, 0xC4E4F6)
                }
                t.box(0, y, 32, 1, 0xF4F4F4)
            }
            for x in stride(from: 0, to: 32, by: 8) { t.box(x, 0, 1, 32, 0xF4F4F4) }
        }
        let ink: [Character: Ink] = ["h": Ink(color: 0x4A2E18), "H": Ink(color: 0xE8C050), "s": Ink(color: 0xF0B888), "k": Ink(color: 0x201810), "r": .dye(), "R": .dye(0xB0B0B0), "j": Ink(color: 0x2F4C8C), "J": Ink(color: 0x22386A), "b": .dye(), "w": Ink(color: 0xFFFFFF)]
        let front = ["..hhhh..", ".hhhhhh.", ".hsksks.", ".ssssss.", "..ssss..", ".rrrrrr.", "rrrrrrrR", "srrrrrRs", "srrrrrRs", ".rrrrrR."]
        let back = ["..hhhh..", ".hhhhhh.", ".hhhhhh.", ".hhhhhh.", "..ssss..", ".rrrrrr.", "rrrrrrrR", "srrrrrRs", "srrrrrRs", ".rrrrrR."]
        let legs = [[".jjjjjJ.", ".jj..JJ.", ".jj..JJ.", ".kk..kk."], [".jjjjjJ.", "..jjJJ..", "..jjJJ..", "..kkkk.."]]
        let guest = Tile.figure(front, back: back, legs: legs, ink)
        let float = ["......bbbb..", ".....bwbbbb.", ".....bwbbbb.", ".....bbbbbb.", "......bbbb..", ".......bb...", ".......w....", ".......w....", ".......w...."]
        func holding(_ rows: [String]) -> [String] { float + rows.map { $0 + "...." }.enumerated().map { $0.offset < 7 ? String($0.element.prefix(8)) + "...." : $0.element } }
        let holder = Tile.figure(holding(front), back: holding(back), legs: legs.map { $0.map { $0 + "...." } }, ink)
        return [lawn, path, earth, brick, plaster, shingle, planks, metal, hedge, flowers, tent, glass, guest, holder]
    }

    override var covers: [Style: Cover] {
        var all = Kit.cover(Kit.facades, Cover(Art.plaster.rawValue, 1, 1, keep: 0.5))
        for style in [.curtain, .ribbon] as [Style] { all[style] = Cover(Art.glass.rawValue, 2, 2) }
        all[.brickhome] = Cover(Art.brick.rawValue)
        all[.shutter] = Cover(Art.planks.rawValue, 1, 1, keep: 0.8)
        all[.tile] = Cover(Art.shingle.rawValue, 1.6, keep: 0.9)
        all[.shed] = Cover(Art.metal.rawValue, 1.6, keep: 0.8)
        all[.asphalt] = Cover(Art.path.rawValue, 4)
        all[.paving] = Cover(Art.path.rawValue, 4)
        all[.paulista] = Cover(Art.path.rawValue, 4)
        all[.grass] = Cover(Art.lawn.rawValue, 16)
        all[.pitch] = Cover(Art.lawn.rawValue, 8)
        return all
    }

    private func skin(_ art: Art, _ w: Float = 2, _ h: Float? = nil) -> Skin { .tile(art.rawValue, w, h, vary: city.random.byte()) }
    private let brights = [0xE8372C, 0x2F6FD8, 0xF4C22C, 0x2FA64A, 0xE86AA8, 0x8A4BC8, 0xF2862A, 0x28B4B8]
    private func bright() -> P3 { hex(city.random.pick(brights)) }

    // MARK: Paths

    override func street(_ road: Road, _ crossings: [(Float, Float)]) {
        city.along(road, crossings, road.major ? 6 : 8) { p, q, yaw in
            switch city.random.int(0, 5) {
            case 0, 1:
                plant(.lamp, p.x, p.y, yaw: yaw)
                city.light(q.x, q.y, 6, P3(1, 0.9, 0.7) * 0.8)
            case 2, 3: plant(Self.bench, p.x, p.y, y: 0.02, yaw: yaw)
            case 4: plant(Self.bin, p.x, p.y, y: 0.02)
            default: plant(Self.flowers, p.x, p.y, y: 0.02, yaw: yaw)
            }
        }
        if road.half >= 7 {
            b.beam(P3(road.from, 5.2, road.center), P3(road.to, 5.2, road.center), 0.7, hex(0xE8E8E8))
            for x in stride(from: road.from + 3, to: road.to, by: 9) where !crossings.contains(where: { abs($0.0 - x) < $0.1 }) { b.box(x, road.split ? -1.4 : 0, road.center, 0.6, road.split ? 6.6 : 5.2, 0.6, hex(0xD0D0D0)) }
        }
        city.sidewalks(road)
    }

    // MARK: Blocks

    override func block(_ r: Rect, _ zone: District, _ far: Bool) {
        b.box(r.cx, 0, r.cz, r.w, 0.14, r.d, hex(0xC8C0B6), roof: skin(.path, 4))
        let lawn = r.grown(r.short < 6 ? -0.6 : -1.25)
        if lawn.short < 1.2 { return }
        let y: Float = city.random.chance(0.4) ? 1.3 : 0.65
        b.box(lawn.cx, 0.14, lawn.cz, lawn.w, y - 0.14, lawn.d, white, .tile(Art.earth.rawValue, 3), roof: .tile(Art.lawn.rawValue, 16))
        if lawn.short < 5 { return border(lawn, y) }
        let limit = city.town.clearance(r)
        if lawn.short > 10 && city.random.chance(far ? 0.35 : 0.42) { return coaster(lawn.grown(-1), y, limit) }
        city.lots(lawn.grown(-0.5), 8.5) { lot in self.ride(lot, y, zone, city.town.clearance(lot)) }
        edge(lawn, y)
    }

    private func border(_ r: Rect, _ y: Float) {
        scatter(r.grown(-0.5), Int(r.w * r.d * 0.16)) { x, z in city.random.chance(0.4) ? plant(Self.flowers, x, z, y: y, yaw: city.random.range(0, 3)) : city.tree(x, z, y: y, size: 0.9, bloom: 0.2) }
    }

    private func edge(_ r: Rect, _ y: Float) {
        for x in stride(from: r.x0 + 0.7, to: r.x1, by: 2.6) { for z in [r.z0 + 0.5, r.z1 - 0.5] where city.random.chance(0.55) { city.tree(x, z, y: y, size: 0.85, bloom: 0.12) } }
        for z in stride(from: r.z0 + 0.7, to: r.z1, by: 2.6) { for x in [r.x0 + 0.5, r.x1 - 0.5] where city.random.chance(0.55) { city.tree(x, z, y: y, size: 0.85, bloom: 0.12) } }
    }

    private func ride(_ lot: Rect, _ y: Float, _ zone: District, _ limit: Float) {
        let (x, z, s) = (lot.cx, lot.cz, lot.short)
        var kinds: [(Int, Float)] = [(0, 1.2), (1, 1.4), (5, 1.8), (6, 1.2), (7, 0.9), (8, 1.3), (9, 2.2)]
        if s > 5.5 { kinds += [(2, 1.1), (3, 0.9), (10, 0.9)] }
        if limit > 11 && s > 5 { kinds += [(4, 2.4), (11, 0.8), (12, 3)] }
        city.plaza(lot.grown(-0.5), 4, y: y + 0.03)
        switch city.random.weighted(kinds) {
        case 0: carousel(x, y, z, min(3, s * 0.42))
        case 1:
            spinners.append((Self.twist, P3(x, y, z), 1.1, bright()))
            b.cylinder(x, y, z, min(3.2, s * 0.45), min(3.2, s * 0.45), 0.25, hex(0xD8D0C4), n: 16, top: hex(0xB8A890))
        case 2: bigTop(lot, y)
        case 3:
            ships.append((P3(x, y, z), city.random.range(0, 9)))
            for side in [-1, 1] as [Float] { for foot in [-2.2, 2.2] as [Float] { b.beam(P3(x + foot, y, z + side * 1.1), P3(x, y + 4.6, z + side * 1.1), 0.28, hex(0xE8372C)) } }
            b.beam(P3(x, y + 4.6, z - 1.3), P3(x, y + 4.6, z + 1.3), 0.34, hex(0xF4C22C))
            b.box(x, y, z, 5, 0.2, 2.6, hex(0xB8A890))
        case 4: bigWheel(x, y, z, min(limit * 0.42, city.random.range(4.5, 6.8)))
        case 5: gardens(lot, y)
        case 6: pond(lot, y)
        case 7: maze(lot, y)
        case 8: stalls(lot, y)
        case 9: cottage(lot, y)
        case 10: castle(lot, y, min(limit, 9))
        case 11: dropTower(x, y, z, min(limit * 1.1, city.random.range(13, 21)))
        default: tower(lot, y, min(limit, city.random.range(8, 15)))
        }
    }

    // MARK: Rides

    /// Two laps of track, high outside and low inside, with a chain lift, drops and humps.
    private func coaster(_ r: Rect, _ y: Float, _ limit: Float) {
        let top = max(4.5, min(limit * 0.95, city.random.range(8.5, 14)))
        let wooden = city.random.chance(0.35)
        let (rail, frame) = wooden ? (hex(0xD8B078), hex(0xC09058)) : (bright(), city.random.chance(0.5) ? white * 0.95 : bright())
        let n = 104
        let phase = city.random.range(0, 1)
        var points: [P3] = []
        for i in 0..<n {
            let t = Float(i) / Float(n)
            let a = (t * 2 + phase) * tau
            let inner = smooth(0.42, 0.56, t) * (1 - smooth(0.90, 1, t))
            let k = mix(1, 0.52, inner) * (1 + 0.05 * sinf(a * 3))
            // A squared circle follows the block.
            let (c, s) = (cosf(a), sinf(a))
            let square = 1 / powf(powf(abs(c), 4) + powf(abs(s), 4), 0.25)
            var h: Float = 1.1
            if t < 0.10 { h = 1.1 } else if t < 0.30 { h = mix(1.1, top, smooth(0.10, 0.30, t)) } else if t < 0.40 { h = mix(top, 1.3, smooth(0.31, 0.40, t)) } else {
                let fall = mix(0.72, 0.18, (t - 0.40) / 0.6)
                h = 1.2 + top * fall * powf(max(0, sinf((t - 0.40) / 0.6 * .pi * 4)), 1.2)
            }
            points.append(P3(r.cx + c * square * k * (r.w / 2 - 0.4), y + h, r.cz + s * square * k * (r.d / 2 - 0.4)))
        }
        for i in 0..<n {
            let (p, q) = (points[i], points[(i + 1) % n])
            let across = simd_normalize(P3(-(q - p).z, 0, (q - p).x)) * 0.34
            for side in [-1, 1] as [Float] { b.beam(p + across * side, q + across * side, 0.15, rail) }
            b.beam(p - across * 1.2 + P3(0, -0.12, 0), p + across * 1.2 + P3(0, -0.12, 0), 0.13, frame)
            b.beam(p + P3(0, -0.32, 0), q + P3(0, -0.32, 0), wooden ? 0.12 : 0.26, frame)
            let tall = p.y - y - 0.3
            if i % (wooden ? 2 : 4) == 0 && tall > 0.3 {
                if wooden {
                    for side in [-1, 1] as [Float] { b.beam(P3(p.x, y, p.z) + across * side * (1.4 + tall * 0.06), p + across * side, 0.13, frame) }
                    for level in stride(from: Float(1.6), to: tall, by: 1.7) { b.beam(P3(p.x, y + level, p.z) - across * 1.5, P3(p.x, y + level, p.z) + across * 1.5, 0.1, frame) }
                } else {
                    b.beam(P3(p.x, y, p.z), p + P3(0, -0.3, 0), 0.24, frame)
                    b.box(p.x, y, p.z, 0.6, 0.12, 0.6, hex(0xA8A090))
                }
            }
        }
        // The cars climb at the pace of the chain and run down faster the lower they are.
        var times: [Float] = [0]
        for i in 0..<n {
            let t = Float(i) / Float(n)
            let v = t < 0.30 ? 2.2 : max(2.4, sqrtf(max(0, y + top + 0.6 - points[i].y) * 15))
            times.append(times[i] + simd_distance(points[i], points[(i + 1) % n]) / v)
        }
        tracks.append(Track(points: points, times: times, tint: bright()))
        let p = points[4]
        b.box(p.x, y, p.z, 2.6, 0.9, 2.6, hex(0xC8B898), top: hex(0xA89878))
        for q in [P2(-1.2, -1.2), P2(1.2, -1.2), P2(1.2, 1.2), P2(-1.2, 1.2)] { b.box(p.x + q.x, y + 0.9, p.z + q.y, 0.16, 1.9, 0.16, white) }
        b.gable(p.x, y + 2.8, p.z, 3.1, 1, 3.1, bright(), skin(.shingle, 1.4))
        city.mass(r.grown(-r.short * 0.2), 2)
        scatter(r.grown(-r.short * 0.18), Int(r.w * r.d * 0.045)) { x, z in city.tree(x, z, y: y, size: 0.8, bloom: 0.15) }
        for _ in 0..<2 { stall(city.random.pick([Self.burger, Self.cone, Self.soda, Self.kiosk]), r.cx + city.random.range(-2, 2), y, r.cz + city.random.range(-2, 2)) }
        city.plaza(r.grown(-r.short * 0.3), 7, y: y + 0.03)
    }

    private func bigWheel(_ x: Float, _ y: Float, _ z: Float, _ radius: Float) {
        let hub = P3(x, y + radius + 0.9, z)
        wheels.append((hub, radius, city.random.range(0, 1), bright()))
        for side in [-0.9, 0.9] as [Float] { for foot in [-0.45, 0.45] as [Float] { b.beam(P3(x + foot * radius, y, z + side * 1.2), hub + P3(0, 0, side), 0.3, hex(0xF0F0F0)) } }
        b.beam(hub - P3(0, 0, 1.1), hub + P3(0, 0, 1.1), 0.5, hex(0xF4C22C))
        b.box(x, y, z, radius * 1.1, 0.3, 3, hex(0xB8A890))
        city.light(x, z, radius * 1.4, P3(1, 0.5, 0.8) * 0.7)
    }

    private func carousel(_ x: Float, _ y: Float, _ z: Float, _ r: Float) {
        let tint = bright()
        b.cylinder(x, y, z, r, r, 0.3, hex(0xE8D8B0), n: 16, top: hex(0xC8A878))
        b.cylinder(x, y + 0.3, z, 0.6, 0.6, 2.3, hex(0xF4C22C), n: 8)
        b.cylinder(x, y + 2.5, z, r + 0.2, r + 0.2, 0.45, tint, .tile(Art.tent.rawValue, 0.8), n: 16, open: true)
        b.cylinder(x, y + 2.95, z, r + 0.2, 0.05, 1.5, tint, .tile(Art.tent.rawValue, 1.3, 9), n: 16)
        b.beam(P3(x, y + 4.3, z), P3(x, y + 5.3, z), 0.1, white)
        spinners.append((Self.horses, P3(x, y + 0.3, z), r / 2.6, white))
        city.light(x, z, r * 2.4, P3(1, 0.8, 0.4))
    }

    private func bigTop(_ lot: Rect, _ y: Float) {
        let r = lot.grown(-0.8)
        let tint = bright()
        let stripes = { (w: Float) in Skin.tile(Art.tent.rawValue, w, 9) }
        b.box(r.cx, y, r.cz, r.w, 1.5, r.d, tint, stripes(1.6))
        b.taper(r.grown(0.3), Rect(r.cx - r.w * 0.2, r.cz - 0.1, r.cx + r.w * 0.2, r.cz + 0.1), y + 1.5, y + 1.5 + r.short * 0.55, tint, stripes(1.6))
        for x in [r.cx - r.w * 0.2, r.cx + r.w * 0.2] { plant(Self.flag, x, r.cz, y: y + 1.4 + r.short * 0.55, tint: bright()) }
        b.box(r.cx, y, r.z1, 1.6, 1.3, 0.2, hex(0x2A1A20))
        city.mass(r, y + 3)
    }

    private func dropTower(_ x: Float, _ y: Float, _ z: Float, _ h: Float) {
        let tint = bright()
        b.lattice(x, y, z, 0.7, 0.7, h, Int(h / 1.5), 0.17, [tint, white])
        b.cylinder(x, y, z, 2.2, 2.2, 0.4, hex(0xC8B898), n: 12, top: hex(0xA89878))
        b.box(x, y + h, z, 2, 0.6, 2, tint)
        spire(Rect(x - 1, z - 1, x + 1, z + 1), y + h + 0.6, 1.5, hex(0xF4C22C))
        drops.append((P3(x, y, z), h))
    }

    private func gardens(_ lot: Rect, _ y: Float) {
        let r = lot.grown(-0.7)
        b.slab(Rect(r.cx - 0.5, r.z0, r.cx + 0.5, r.z1), y + 0.02, white, .tile(Art.path.rawValue, 4))
        b.slab(Rect(r.x0, r.cz - 0.5, r.x1, r.cz + 0.5), y + 0.025, white, .tile(Art.path.rawValue, 4))
        for (sx, sz) in [(-1, -1), (1, -1), (1, 1), (-1, 1)] as [(Float, Float)] {
            let q = P2(r.cx + sx * r.w * 0.29, r.cz + sz * r.d * 0.29)
            b.box(q.x, y, q.y, r.w * 0.3, 0.22, r.d * 0.3, white, skin(.hedge), roof: skin(.flowers, 2.6))
            plant(Self.topiary, r.cx + sx * r.w * 0.46, r.cz + sz * r.d * 0.46, y: y)
        }
        b.cylinder(r.cx, y, r.cz, 1.3, 1.3, 0.4, hex(0xE8E0D0), n: 14, top: hex(0x4FB3E9), roof: Skin(.pool))
        b.cylinder(r.cx, y, r.cz, 0.25, 0.4, 1.1, hex(0xE8E0D0), n: 8)
        for k in 0..<5 { let a = Float(k) * 1.257; b.beam(P3(r.cx, y + 1.7, r.cz), P3(r.cx + cosf(a) * 0.8, y + 0.5, r.cz + sinf(a) * 0.8), 0.1, hex(0xE8F8FF), Skin(.jet)) }
    }

    private func pond(_ lot: Rect, _ y: Float) {
        let c = P2(lot.cx, lot.cz)
        func shore(_ k: Float) -> [P2] { (0..<18).map { i in let a = -Float(i) / 18 * tau; return c + P2(cosf(a) * lot.w * 0.42, sinf(a) * lot.d * 0.42) * k * (1 + 0.1 * sinf(a * 3 + c.x)) } }
        b.cap(shore(1.12), y + 0.02, hex(0xD8BC84))
        b.cap(shore(1), y + 0.05, hex(0x3FA0E0), Skin(.pool))
        for _ in 0..<3 { plant(Self.swan, c.x + city.random.range(-1.5, 1.5), c.y + city.random.range(-1.5, 1.5), y: y + 0.06, yaw: city.random.range(0, 6)) }
        for k in 0..<6 { let a = Float(k) * 1.05 + 0.4; city.tree(c.x + cosf(a) * lot.w * 0.5, c.y + sinf(a) * lot.d * 0.5, y: y, size: 0.8) }
    }

    private func maze(_ lot: Rect, _ y: Float) {
        let r = lot.grown(-0.6)
        let (nx, nz) = (max(3, Int(r.w / 1.25)), max(3, Int(r.d / 1.25)))
        let step = P2(r.w / Float(nx), r.d / Float(nz))
        for i in 0..<nx {
            for j in 0..<nz where i == 0 || j == 0 || i == nx - 1 || j == nz - 1 || (i % 2 == 0 && city.random.chance(0.85)) || (j % 2 == 0 && city.random.chance(0.3)) {
                if j == nz - 1 && i == nx / 2 { continue }
                b.box(r.x0 + (Float(i) + 0.5) * step.x, y, r.z0 + (Float(j) + 0.5) * step.y, step.x, 1, step.y, white, skin(.hedge), roof: skin(.hedge))
            }
        }
    }

    private func stall(_ prop: Prop, _ x: Float, _ y: Float, _ z: Float) {
        plant(prop, x, z, y: y, tint: bright())
        city.light(x, z, 3, P3(1, 0.8, 0.5) * 0.7)
    }

    private func stalls(_ lot: Rect, _ y: Float) {
        let r = lot.grown(-0.8)
        b.slab(r, y + 0.02, white, .tile(Art.path.rawValue, 4))
        for x in stride(from: r.x0 + 1.2, to: r.x1 - 0.8, by: 2.6) {
            for z in stride(from: r.z0 + 1.2, to: r.z1 - 0.8, by: 3.2) { stall(city.random.pick([Self.burger, Self.cone, Self.soda, Self.kiosk]), x, y, z) }
        }
    }

    private func cottage(_ lot: Rect, _ y: Float) {
        let r = lot.grown(-lot.short * 0.2)
        let h = city.random.range(1.8, 3.4)
        let brick = city.random.chance(0.4)
        let turned = r.d > r.w
        b.box(r.cx, y, r.cz, r.w, h, r.d, brick ? white : mix(white, bright(), 0.25), skin(brick ? .brick : .plaster, 1.8, 1.7), top: white)
        b.gable(r.cx, y + h, r.cz, r.w + 0.5, r.short * 0.5, r.d + 0.5, bright(), skin(.shingle, 1.5), ends: hex(0xF4ECD8), turned: turned)
        b.box(r.cx + r.w * 0.28, y + h, r.cz - r.d * 0.1, 0.5, r.short * 0.5 + 0.4, 0.5, hex(0xB5482E))
        for x in [r.x0 - 0.5, r.x1 + 0.5] { plant(Self.flowers, x, r.z1 + 0.5, y: y) }
        city.mass(r, y + h)
    }

    /// Castle with round towers, cone roofs and flags.
    private func castle(_ lot: Rect, _ y: Float, _ h: Float) {
        let r = lot.grown(-1.3)
        let (stone, roof) = (hex(0xE4DCCC), bright())
        let wall = Skin.tile(Art.planks.rawValue, 2)
        b.box(r.cx, y, r.cz, r.w, h * 0.32, r.d, stone, wall)
        merlons(r, y + h * 0.32, 0.5, 1, stone)
        let keep = r.grown(-r.short * 0.24)
        b.box(keep.cx, y, keep.cz, keep.w, h * 0.6, keep.d, stone, skin(.plaster, 1.7, 1.7))
        merlons(keep, y + h * 0.6, 0.45, 0.95, stone)
        for (x, z) in [(r.x0, r.z0), (r.x1, r.z0), (r.x1, r.z1), (r.x0, r.z1), (keep.cx, keep.cz)] {
            let tall = x == keep.cx ? h * 0.85 : h * 0.5
            b.cylinder(x, y, z, 0.75, 0.75, tall, stone, n: 10)
            b.cylinder(x, y + tall, z, 1.05, 0.03, 1.9, roof, .tile(Art.shingle.rawValue, 1.2), n: 10)
            plant(Self.flag, x, z, y: y + tall + 1.7, tint: bright())
        }
        b.box(r.cx, y, r.z1 + 0.05, 1.3, 1.4, 0.2, hex(0x4A2E18))
        city.mass(r, y + h * 0.5)
    }

    /// Tall house in storeys of different colours under a pointed roof.
    private func tower(_ lot: Rect, _ y: Float, _ h: Float) {
        var r = lot.grown(-lot.short * 0.2)
        if r.w > r.d * 1.3 { r = Rect(r.x0, r.z0, r.x0 + r.d * 1.3, r.z1) } else if r.d > r.w * 1.3 { r = Rect(r.x0, r.z0, r.x1, r.z0 + r.w * 1.3) }
        let floors = max(2, Int(h / 3.4))
        let each = h / Float(floors)
        let glazed = city.random.chance(0.3)
        for k in 0..<floors {
            let at = y + Float(k) * each
            b.box(r.cx, at, r.cz, r.w, each, r.d, glazed ? white : mix(white, bright(), 0.35), skin(glazed ? .glass : k % 2 == 0 ? .brick : .plaster, 1.7, 1.7))
            b.box(r.cx, at + each - 0.22, r.cz, r.w + 0.6, 0.26, r.d + 0.6, white, under: true)
            r = r.grown(-0.22)
        }
        spire(r.grown(0.6), y + h, r.short * 0.95, bright(), skin(.shingle, 1.5))
        plant(Self.flag, r.cx, r.cz, y: y + h + r.short * 0.9, tint: bright())
        city.mass(r, y + h)
    }

    override func finish() {
        for _ in 0..<60 { loose.append(P3(city.random.range(-230, 230), city.random.range(0, 40), city.random.range(-200, 230))) }
    }

    // MARK: Motion

    override func emit(_ t: Float, _ put: (Prop, Instance) -> Void) {
        for (n, track) in tracks.enumerated() {
            let lap = track.times[track.times.count - 1]
            for train in 0..<2 {
                for car in 0..<5 {
                    let at = wrap(t + Float(train) * lap / 2 + Float(n) * 3.7 - Float(car) * 0.16, lap)
                    var (low, high) = (0, track.times.count - 1)
                    while high - low > 1 { let middle = (low + high) / 2; if track.times[middle] <= at { low = middle } else { high = middle } }
                    let (p, q) = (track.points[low], track.points[(low + 1) % track.points.count])
                    let k = (at - track.times[low]) / max(1e-4, track.times[low + 1] - track.times[low])
                    let (c, d) = (mix(p, q, k), q - p)
                    let slope = d.y / max(0.01, hypotf(d.x, d.z))
                    put(Self.coach[slope > 0.35 ? 1 : slope < -0.35 ? 2 : 0], Instance(c.x, c.y + 0.08, c.z, yaw: atan2f(-d.z, d.x), tint: track.tint))
                }
            }
        }
        for (hub, radius, phase, tint) in wheels {
            let turn = t * 0.05 + phase
            put(Self.wheel[Int(wrap(turn * 12, 1) * 4) % 4], Instance(hub.x, hub.y, hub.z, tint: tint, scale: radius))
            for k in 0..<12 {
                let a = (turn + Float(k) / 12) * tau
                put(Self.gondola, Instance(hub.x + cosf(a) * radius, hub.y - sinf(a) * radius - 0.55, hub.z, tint: hex(brights[k % brights.count])))
            }
        }
        for (at, phase) in ships { put(Self.ship[min(4, Int((sinf(t * 1.5 + phase) * 0.5 + 0.5) * 5))], Instance(at.x, at.y + 4.6, at.z)) }
        for (prop, at, scale, tint) in spinners { put(prop, Instance(at.x, at.y, at.z, yaw: t * (prop == Self.twist ? 1.9 : 0.7), tint: tint, scale: scale)) }
        for (at, h) in drops {
            let k = wrap(t / 14 + at.x * 0.1, 1)
            put(Self.lift, Instance(at.x, at.y + 0.6 + (h - 2) * (k < 0.7 ? smooth(0.1, 0.65, k) : 1 - powf(min(1, (k - 0.7) / 0.09), 2)), at.z))
        }
        for (k, p) in loose.enumerated() { put(Self.balloon, Instance(p.x + sinf(t * 0.4 + p.y) * 2, wrap(p.y + t * 1.3, 42), p.z, tint: hex(brights[k % brights.count]))) }
        for k in 0..<4 {
            let head = wrap(t * 9 + Float(k) * 150, 600) - 300
            for car in 0..<4 { put(Self.monorail, Instance(head - Float(car) * 3.3, 5.55, 0, tint: hex(brights[k]))) }
        }
    }

    // MARK: Models

    override func mesh(_ prop: Prop) -> Builder {
        let m = Builder()
        let (steel, wood) = (hex(0xE0E0E0), hex(0x9A6A3C))
        func cone(_ y: Float, _ r: Float, _ h: Float) { m.cylinder(0, y, 0, r, 0.02, h, white, Skin(.leaf), n: 8) }
        func ball(_ y: Float, _ r: Float) { m.dome(0, y, 0, r, r, r, white, Skin(.leaf), n: 9, rows: 3); m.cylinder(0, y - r * 0.6, 0, r * 0.6, r, r * 0.6, white, Skin(.leaf), n: 9, open: true) }
        switch prop {
        case .roundTree:
            m.cylinder(0, 0, 0, 0.16, 0.13, 1, wood, n: 6, open: true)
            ball(1.6, 0.95)
        case .wideTree:
            m.cylinder(0, 0, 0, 0.15, 0.12, 0.6, wood, n: 6, open: true)
            cone(0.4, 1, 1.4); cone(1.2, 0.78, 1.3); cone(2, 0.52, 1.3)
        case .tallTree:
            m.cylinder(0, 0, 0, 0.12, 0.1, 0.5, wood, n: 6, open: true)
            m.cylinder(0, 0.4, 0, 0.35, 0.55, 1.2, white, Skin(.leaf), n: 8, open: true)
            m.cylinder(0, 1.6, 0, 0.55, 0.03, 2.3, white, Skin(.leaf), n: 8)
        case Self.topiary:
            m.cylinder(0, 0, 0, 0.3, 0.25, 0.4, hex(0xC8583C), n: 8)
            m.cylinder(0, 0.4, 0, 0.42, 0.42, 0.7, hex(0x2E8A28), .tile(Art.hedge.rawValue, 2), n: 8)
            m.dome(0, 1.1, 0, 0.42, 0.45, 0.42, hex(0x3A9A30), n: 8, rows: 3)
        case .palm: return Props.mesh(.palm)
        case .lamp:
            m.beam(.zero, P3(0, 1.8, 0), 0.1, hex(0x2E5A3A))
            m.box(0, 1.75, 0, 0.42, 0.42, 0.42, hex(0xFFF2C8), Skin(.lantern), under: true)
            m.box(0, 0, 0, 0.26, 0.3, 0.26, hex(0x2E5A3A))
        case .signal: m.beam(.zero, P3(0, 1.6, 0), 0.12, wood); for (y, yaw) in [(1.3, 0.3), (0.95, 1.6)] as [(Float, Float)] { m.at(0, y, 0, yaw: yaw) { m.box(0.35, 0, 0, 0.8, 0.26, 0.1, hex(0xF4E4B0)) } }
        case Self.bench:
            m.box(0, 0.28, 0, 1.1, 0.09, 0.4, wood)
            m.box(0, 0.36, 0.2, 1.1, 0.35, 0.08, wood)
            for x in [-0.42, 0.42] as [Float] { m.box(x, 0, 0, 0.1, 0.3, 0.34, hex(0x404848)) }
        case Self.bin:
            m.cylinder(0, 0, 0, 0.2, 0.24, 0.55, hex(0x2F7A4A), n: 8, top: hex(0x203028))
        case Self.flowers:
            m.box(0, 0, 0, 1.3, 0.24, 0.6, hex(0xD8C8A8), roof: .tile(Art.flowers.rawValue, 2.6))
            for (x, c) in [(-0.4, 0xF23C3C), (0, 0xF8D838), (0.4, 0xF47AC0)] as [(Float, Int)] { m.box(x, 0.24, 0, 0.26, 0.22, 0.3, hex(c), Skin(.flower)) }
        case Self.flag:
            m.beam(.zero, P3(0, 1.1, 0), 0.08, steel)
            for q in [[P3(0, 0.6, 0), P3(0.8, 0.8, 0), P3(0, 1.1, 0)], [P3(0, 1.1, 0), P3(0.8, 0.8, 0), P3(0, 0.6, 0)]] { m.tri(q[0], q[1], q[2], white, Skin(.paint)) }
        case Self.coach[0], Self.coach[1], Self.coach[2]:
            let tilt: Float = prop == Self.coach[1] ? 0.62 : prop == Self.coach[2] ? -0.62 : 0
            m.frame(simd_float3x3(P3(cosf(tilt), sinf(tilt), 0), P3(-sinf(tilt), cosf(tilt), 0), P3(0, 0, 1)), .zero) {
                m.box(0, 0, 0, 0.95, 0.36, 0.66, white, Skin(.paint))
                m.box(0.4, 0.3, 0, 0.16, 0.16, 0.6, white, Skin(.paint))
                for x in [-0.2, 0.18] as [Float] { for z in [-0.16, 0.16] as [Float] { m.box(x, 0.3, z, 0.16, 0.22, 0.17, hex([0xF4C22C, 0x3A8AE0, 0xE86AA8, 0x40B050][x < 0 ? (z < 0 ? 0 : 1) : (z < 0 ? 2 : 3)])); m.box(x, 0.52, z, 0.15, 0.15, 0.15, hex(0xF0B888), top: hex(0x3A2412)) } }
            }
        case Self.wheel[0], Self.wheel[1], Self.wheel[2], Self.wheel[3]:
            let turn = Float(Self.wheel.firstIndex(of: prop)!) / 4 / 12 * tau
            for k in 0..<12 {
                let (a, c) = (Float(k) / 12 * tau + turn, Float(k + 1) / 12 * tau + turn)
                for z in [-0.09, 0.09] as [Float] {
                    let (p, q) = (P3(cosf(a), -sinf(a), z), P3(cosf(c), -sinf(c), z))
                    m.beam(p, q, 0.045, white, Skin(.paint))
                    m.beam(p * P3(0.62, 0.62, 1), q * P3(0.62, 0.62, 1), 0.03, white, Skin(.paint))
                    m.beam(P3(0, 0, z), p, 0.03, white)
                }
                m.box(cosf(a), -sinf(a) - 0.03, 0, 0.07, 0.07, 0.24, hex(0xFFF0A0), Skin(.neon))
            }
        case Self.gondola:
            m.box(0, 0, 0, 0.8, 0.4, 0.8, white, Skin(.paint))
            m.box(0, 0.95, 0, 0.95, 0.14, 0.95, white, Skin(.paint))
            for q in [P2(-0.35, -0.35), P2(0.35, -0.35), P2(0.35, 0.35), P2(-0.35, 0.35)] { m.box(q.x, 0.4, q.y, 0.08, 0.55, 0.08, steel) }
        case Self.ship[0], Self.ship[1], Self.ship[2], Self.ship[3], Self.ship[4]:
            let a = (Float(Self.ship.firstIndex(of: prop)!) - 2) * 0.42
            m.frame(simd_float3x3(P3(cosf(a), sinf(a), 0), P3(-sinf(a), cosf(a), 0), P3(0, 0, 1)), .zero) {
                for z in [-0.7, 0.7] as [Float] { m.beam(.zero, P3(-1.4, -3.4, z), 0.14, hex(0xF4C22C)); m.beam(.zero, P3(1.4, -3.4, z), 0.14, hex(0xF4C22C)) }
                m.box(0, -4, 0, 3.2, 0.7, 1.4, hex(0x8A4A20), top: hex(0xD8A858))
                for s in [-1, 1] as [Float] { m.beam(P3(s * 1.5, -3.7, 0), P3(s * 2.6, -2.7, 0), 0.7, hex(0x8A4A20), end: 0.2) }
                for x in stride(from: Float(-1.2), to: 1.4, by: 0.6) { for z in [-0.35, 0.35] as [Float] { m.box(x, -3.3, z, 0.26, 0.4, 0.26, hex(Int(x * 10) % 2 == 0 ? 0xE8372C : 0x2F6FD8), top: hex(0x3A2412)) } }
            }
        case Self.horses:
            for k in 0..<8 {
                m.at(0, 0, 0, yaw: Float(k) * .pi / 4) {
                    let y: Float = k % 2 == 0 ? 0.3 : 0.6
                    m.beam(P3(0, 0, 1.9), P3(0, 2.2, 1.9), 0.07, hex(0xF4C22C))
                    m.box(0, y + 0.25, 1.9, 0.8, 0.32, 0.26, hex(k % 3 == 0 ? 0xF4F0E8 : k % 3 == 1 ? 0xC88848 : 0x5A3A28))
                    m.beam(P3(0.3, y + 0.5, 1.9), P3(0.55, y + 0.95, 1.9), 0.18, hex(k % 3 == 0 ? 0xF4F0E8 : k % 3 == 1 ? 0xC88848 : 0x5A3A28))
                    m.box(0, y + 0.55, 1.9, 0.3, 0.1, 0.32, hex(brights[k]))
                    for x in [-0.3, 0.3] as [Float] { m.box(x, y - 0.1, 1.9, 0.1, 0.36, 0.2, hex(0x5A3A28)) }
                }
            }
        case Self.twist:
            m.cylinder(0, 0.2, 0, 0.6, 0.4, 1.3, steel, n: 8)
            m.dome(0, 1.5, 0, 0.7, 0.5, 0.7, white, Skin(.paint), n: 10, rows: 3)
            for k in 0..<6 {
                m.at(0, 0, 0, yaw: Float(k) * .pi / 3) {
                    m.beam(P3(0.3, 1.4, 0), P3(2.2, 0.75 + 0.3 * Float(k % 2), 0), 0.16, steel)
                    m.cylinder(2.35, 0.45 + 0.3 * Float(k % 2), 0, 0.42, 0.55, 0.42, hex(brights[k]), n: 8, top: hex(0x402820))
                    m.box(2.35, 0.7 + 0.3 * Float(k % 2), 0, 0.24, 0.4, 0.4, hex(0xF0B888), top: hex(0x3A2412))
                }
            }
        case Self.lift:
            m.box(0, 0, 0, 2.6, 0.5, 2.6, hex(0xF4C22C))
            for k in 0..<4 { m.at(0, 0, 0, yaw: Float(k) * .pi / 2) { for x in [-0.8, 0, 0.8] as [Float] { m.box(x, 0.3, 1.3, 0.34, 0.6, 0.34, hex(brights[(k + Int(x * 2 + 2)) % 8]), top: hex(0x3A2412)) } } }
        case Self.monorail:
            m.box(0, 0, 0, 3.1, 0.95, 1.1, white, Skin(.paint), top: hex(0xF0F0F0))
            m.box(0, 0.4, 0, 2.7, 0.38, 1.13, hex(0x24384C))
            m.box(0, -0.3, 0, 2.6, 0.3, 1.0, hex(0x606060), under: true)
        case Self.swan:
            m.box(0, 0, 0, 1, 0.3, 0.6, white)
            m.beam(P3(0.45, 0.25, 0), P3(0.62, 0.95, 0), 0.16, white)
            m.box(0.72, 0.88, 0, 0.28, 0.16, 0.16, white)
            m.box(0.9, 0.88, 0, 0.12, 0.08, 0.1, hex(0xF2862A))
            m.box(-0.1, 0.3, 0, 0.3, 0.42, 0.4, hex(0xE8372C), top: hex(0x3A2412))
        case Self.balloon:
            m.dome(0, 0.7, 0, 0.42, 0.5, 0.42, white, Skin(.paint), n: 8, rows: 3)
            m.cylinder(0, 0.3, 0, 0.05, 0.42, 0.4, white, Skin(.paint), n: 8, open: true)
            m.beam(P3(0, 0.3, 0), P3(0, -0.5, 0), 0.04, white)
        case Self.burger:
            m.cylinder(0, 0, 0, 1, 1, 0.75, hex(0xE0A050), n: 14)
            m.cylinder(0, 0.75, 0, 1.12, 1.12, 0.14, hex(0x4FB030), n: 14)
            m.cylinder(0, 0.89, 0, 1.05, 1.05, 0.26, hex(0x6A3418), n: 14)
            m.cylinder(0, 1.15, 0, 1.12, 1.12, 0.1, hex(0xF8C828), n: 14)
            m.dome(0, 1.25, 0, 1.05, 0.7, 1.05, hex(0xE8A858), n: 14, rows: 4)
            m.box(0, 0.12, 0.92, 0.9, 0.5, 0.2, hex(0xFFF0C0), Skin(.lantern))
        case Self.cone:
            m.box(0, 0, 0, 1.3, 1, 1.3, white, .tile(Art.planks.rawValue, 1))
            m.box(0, 0.35, 0.62, 0.9, 0.45, 0.1, hex(0xFFF0C0), Skin(.lantern))
            m.cylinder(0, 1, 0, 0.12, 0.6, 1.2, hex(0xD89848), n: 9)
            m.dome(0, 2.15, 0, 0.72, 0.55, 0.72, hex(0xF8B0C8), n: 10, rows: 3)
            m.dome(0, 2.55, 0, 0.5, 0.6, 0.5, hex(0xFFF4E0), n: 10, rows: 3)
        case Self.soda:
            m.cylinder(0, 0, 0, 0.75, 1, 2, white, .tile(Art.tent.rawValue, 1.2, 9), n: 14, top: hex(0xF0F0F0))
            m.cylinder(0, 2, 0, 1.05, 1.05, 0.14, hex(0xF0F0F0), n: 14)
            m.beam(P3(0.2, 2.1, 0), P3(0.4, 3.1, 0), 0.16, hex(0xE8372C))
            m.box(0, 0.5, 0.8, 0.9, 0.6, 0.2, hex(0xFFF0C0), Skin(.lantern))
        case Self.kiosk, .stall:
            for p in [P2(-0.8, -0.7), P2(0.8, -0.7), P2(0.8, 0.7), P2(-0.8, 0.7)] { m.box(p.x, 0, p.y, 0.12, 1.5, 0.12, white) }
            m.box(0, 0, 0, 1.6, 0.7, 1.4, white, .tile(Art.planks.rawValue, 1))
            m.taper(Rect(-1.05, -0.95, 1.05, 0.95), Rect(-0.05, -0.05, 0.05, 0.05), 1.5, 2.4, white, prop == .stall ? Skin(.stripe, 0.5, 9) : Skin(.paint))
            for (k, x) in ([-0.5, 0, 0.5] as [Float]).enumerated() { m.box(x, 0.7, 0.3, 0.32, 0.3, 0.32, hex(brights[k + 2])) }
        case .car, .van:
            m.box(0, 0.14, 0, 1.15, 0.26, 0.6, white, Skin(.paint))
            m.box(0.36, 0.4, 0, 0.4, 0.14, 0.5, white, Skin(.paint))
            for x in [-0.36, 0.36] as [Float] { for z in [-0.3, 0.3] as [Float] { m.box(x, 0, z, 0.28, 0.28, 0.1, hex(0x282828)) } }
            for z in [-0.14, 0.14] as [Float] { m.box(-0.1, 0.36, z, 0.17, 0.26, 0.19, hex(z < 0 ? 0xF4C22C : 0x3A8AE0)); m.box(-0.1, 0.62, z, 0.16, 0.16, 0.16, hex(0xF0B888), top: hex(0x3A2412)) }
            m.box(0.58, 0.24, 0, 0.04, 0.1, 0.46, hex(0xFFF2C0), Skin(.head))
            if prop == .van { m.box(-0.1, 0.95, 0, 0.9, 0.06, 0.66, white, Skin(.stripe, 0.3, 9), roof: Skin(.paint)); for q in [P2(-0.5, -0.28), P2(0.3, -0.28), P2(0.3, 0.28), P2(-0.5, 0.28)] { m.box(q.x, 0.4, q.y, 0.05, 0.56, 0.05, steel) } }
        case .bus:
            m.box(0.95, 0.15, 0, 0.8, 0.5, 0.6, white, Skin(.paint))
            m.cylinder(1.15, 0.65, 0, 0.1, 0.16, 0.5, hex(0x303030), n: 8)
            m.box(0.7, 0.65, 0, 0.35, 0.5, 0.6, white, Skin(.paint))
            for c in [0, -1.05] as [Float] {
                m.box(c, 0.15, 0, 0.95, 0.3, 0.66, white, Skin(.paint))
                m.box(c, 1.05, 0, 1, 0.08, 0.76, hex(0xFFFFFF), Skin(.stripe, 0.3, 9), top: hex(0xF4C22C))
                for x in [-0.4, 0.4] as [Float] { m.box(c + x, 0.45, 0, 0.06, 0.6, 0.6, steel) }
                for x in [-0.15, 0.2] as [Float] { m.box(c + x, 0.4, 0, 0.18, 0.42, 0.42, hex(x < 0 ? 0xE86AA8 : 0x40B050), top: hex(0x3A2412)) }
            }
            for x in [-1.3, -0.8, -0.25, 0.25, 0.75, 1.2] as [Float] { m.box(x, 0, 0, 0.24, 0.24, 0.68, hex(0x303030)) }
        case .train:
            m.box(0, 0.25, 0, 4.4, 0.55, 1, white, Skin(.paint))
            m.box(0, 1.35, 0, 4.5, 0.12, 1.15, hex(0xF4ECD8), top: hex(0xF4ECD8))
            for x in stride(from: Float(-2), to: 2.3, by: 0.8) { m.box(x, 0.8, 0, 0.08, 0.56, 0.95, steel); m.box(x + 0.4, 0.6, 0, 0.24, 0.5, 0.6, hex(brights[Int(x * 2 + 4) % 8]), top: hex(0x3A2412)) }
            for x in [-1.6, 1.6] as [Float] { m.box(x, 0, 0, 0.9, 0.26, 0.8, hex(0x303030)) }
        case .helicopter:
            m.dome(0, 1.9, 0, 1.5, 1.6, 1.5, white, .tile(Art.tent.rawValue, 3, 9), n: 14, rows: 6)
            m.cylinder(0, 0.5, 0, 0.35, 1.5, 1.4, white, .tile(Art.tent.rawValue, 1, 9), n: 14, open: true)
            m.box(0, -0.7, 0, 0.6, 0.5, 0.6, wood)
            for q in [P2(-0.28, -0.28), P2(0.28, -0.28), P2(0.28, 0.28), P2(-0.28, 0.28)] { m.beam(P3(q.x, -0.2, q.y), P3(q.x * 1.2, 0.55, q.y * 1.2), 0.05, wood) }
        case .plane:
            m.beam(P3(-1.8, 0, 0), P3(1.4, 0, 0), 0.6, hex(0xE8372C), end: 0.7)
            m.box(-0.3, 0.75, 0, 1, 0.1, 5.4, hex(0xF4C22C), under: true)
            m.box(-0.1, -0.3, 0, 1, 0.1, 5, hex(0xF4C22C), under: true)
            m.box(-1.7, 0.1, 0, 0.5, 0.08, 1.8, hex(0xF4C22C), under: true)
            m.box(-1.75, 0.1, 0, 0.5, 0.8, 0.08, hex(0xE8372C))
            m.beam(P3(-1.9, 0, 0), P3(-4, -0.2, 0), 0.05, steel)
            m.box(-7.4, -0.7, 0, 6.8, 1.1, 0.06, hex(0xFFFFFF), Skin(.stripe, 0.8, 9), under: true)
        case .capybara:
            m.box(0, 0.05, 0, 0.5, 0.24, 0.32, white)
            m.box(0.24, 0.25, 0, 0.18, 0.2, 0.18, white)
            m.box(0.38, 0.28, 0, 0.12, 0.07, 0.12, hex(0xF2862A))
        case .kite: return Props.mesh(.kite)
        case .person: m.sprite(Art.guest.rawValue, density: 11, frames: 2, turns: true)
        case Self.holder: m.sprite(Art.holder.rawValue, density: 11, frames: 2, turns: true)
        case .umbrella:
            m.cylinder(0, 1.15, 0, 0.55, 0.02, 0.3, white, Skin(.paint), n: 8)
            m.beam(P3(0, 0.6, 0), P3(0, 1.2, 0), 0.04, steel)
        default: break
        }
        return m
    }

    override func cast(_ prop: Prop, _ instance: Instance, _ t: Float) -> (Prop, Instance)? {
        var i = instance
        switch prop {
        case .person:
            i.tint = P4(hex(brights[Int(wrap(i.extra.y * 1.7, 1) * 8) % 8]), i.tint.w)
            return (wrap(i.extra.y * 0.61, 1) < 0.14 ? Self.holder : .person, i)
        case .car, .van:
            if !chosen(i, 0.34) { return nil }
            i.tint = P4(hex(brights[Int(wrap(i.extra.y * 1.7, 1) * 8) % 8]), i.tint.w * 1.05)
        case .helicopter:
            i.tint = P4(hex(brights[Int(abs(i.tint.x) * 97) % 8]), 1.5)
            i.place.y += 3
            i.place.w = 0
        case .moto, .rotor, .vulture: return nil
        default: break
        }
        return (prop, i)
    }
}

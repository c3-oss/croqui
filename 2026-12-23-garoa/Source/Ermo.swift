import Foundation
import simd

extension Cartridge {
    static let ermo = Cartridge(
        name: "ermo", note: "poeira e ferrugem", lines: 432,
        colors: ramp(13, (0.09, 0.88), (0.012, 0.05, 0.045), (55, 82)) + ramp(7, (0.15, 0.62), (0.03, 0.10, 0.09), (38, 50)) + ramp(6, (0.18, 0.62), (0.018, 0.045, 0.045), (112, 116))
            + ramp(6, (0.12, 0.66), (0.006, 0.014, 0.01), (220, 200)) + ramp(4, (0.45, 0.86), (0.13, 0.19, 0.14), (142, 136)),
        guise: Guise(
            grade: P4(1, 0.45, 0.62, 0.05), tint: P4(1.08, 0.98, 0.82, 0), ink: P4(0.01, 0.006, 0, 0.7), line: P4(0.3, 0, 1, 1), shade: P4(0, 1.6, 0.8, 0.4),  ruin: P4(0.46, 3.4, 0, 0), water: P4(0.10, 0.115, 0.05, 0.8), display: P4(0, 0, 0.22, 0), pattern: P4(4, 0.6, 0, 0)),
        kit: Ermo.self,
        weather: { a in
            a.sunColor *= P3(1.05, 0.95, 0.75)
            a.fog = P3(1.0, 0.72, 0.42) * light(a.fog) * 0.8
            a.sky = P3(1.0, 0.92, 0.74) * light(a.sky)
            a.sunColor = max(a.sunColor, P3(0.42, 0.40, 0.42) * a.night)
            a.sky = max(a.sky, P3(0.20, 0.19, 0.20))
            a.ground = max(a.ground, P3(0.14, 0.12, 0.10))
            a.exposure *= 1.3
            a.homes *= 0.35
            a.offices *= 0.25
        })
}

/// What is left of the city: gutted towers, shacks of scrap, wrecks half under the sand and the people who stayed.
final class Ermo: Kit {
    override var coarse: Float { 1.8 }
    override var crowd: Float { 110 }

    private static let wreck = Prop.own(0), hulk = Prop.own(1), drum = Prop.own(2), toxic = Prop.own(3), tire = Prop.own(4), cow = Prop.own(5), raider = Prop.own(6), scrub = Prop.own(7), cactus = Prop.own(8), wheel = Prop.own(9), pole = Prop.own(10), corn = Prop.own(11), tower = Prop.own(12), bones = Prop.own(13), junk = Prop.own(14)
    override var extras: [Prop] { (0..<15).map(Prop.own) }

    private var herds: [(P3, Float)] = []
    private var crashed = 0

    // MARK: Pictures

    private enum Art: Int { case sand, road, holes, brick, rust, planks, floor, dry, tarp, wall, poster, drifter, raider, fire }

    override var tiles: [Tile] {
        let sand = Tile(64, 0xA8845A) { t in
            t.patches(0.22, 8)
            t.grain(0.12)
            for k in 0..<7 { t.crack(0x7A5C3C, 26, UInt64(k + 2)) }
            t.specks(80, [0xC4A070, 0x86683F, 0x6E5434])
        }
        let road = Tile(64, 0x6E675C) { t in
            t.patches(0.2, 8, 9)
            var random = Random(3)
            let islands = (0..<5).map { _ in (random.int(0, 63), random.int(0, 63), random.range(5, 13)) }
            for y in 0..<64 { for x in 0..<64 {
                for (cx, cy, r) in islands {
                    let (dx, dy) = (min(abs(x - cx), 64 - abs(x - cx)), min(abs(y - cy), 64 - abs(y - cy)))
                    if hypotf(Float(dx), Float(dy)) < r + Float((x * 7 + y * 3) % 5) - 2 { t.dot(x, y, hex(0xA8845A)) }
                }
            } }
            for k in 0..<10 { t.crack(0x3E382F, 30, UInt64(k + 40)) }
            t.grain(0.12)
        }
        let holes = Tile(64, 0x9A8E7C) { t in
            t.patches(0.18, 8, 5)
            var random = Random(6)
            for y in stride(from: 0, to: 64, by: 16) {
                t.box(0, y + 14, 64, 2, 0x746A5C)
                for x in stride(from: 0, to: 64, by: 16) {
                    let kind = random.unit()
                    if kind < 0.5 { t.box(x + 4, y + 3, 9, 9, 0x1E1812) } else if kind < 0.7 { t.pane(x + 4, y + 3, 9, 9, 0x39423E); t.box(x + 5, y + 4, 3, 3, 0x1E1812) } else if kind < 0.85 { t.box(x + 4, y + 3, 9, 9, 0x6A4C30); for k in stride(from: 0, to: 9, by: 3) { t.box(x + 4, y + 3 + k, 9, 1, 0x3E2A18) } } else { t.box(x + 3, y + 2, 11, 12, 0x1E1812) }
                    if random.chance(0.4) { for k in 0..<random.int(4, 10) { t.color[min(63, y + 12 + k) * 64 + x + 6 + random.int(0, 3)] *= 0.62 } }
                }
            }
            t.grain(0.1)
            for k in 0..<5 { t.crack(0x4E463A, 18, UInt64(k + 60)) }
        }
        let brick = Tile(32, 0x8A5038) { t in
            t.courses(8, 4, joint: 0x5A4436, 0.25)
            t.box(11, 7, 11, 12, 0x1C1410)
            t.box(10, 5, 13, 2, 0x9A8E7C)
            t.grain(0.12)
            t.specks(24, [0x2E1E16])
        }
        let rust = Tile(32, 0x8A5230) { t in
            for x in stride(from: 0, to: 32, by: 4) { t.box(x, 0, 1, 32, 0x5A3018); t.box(x + 1, 0, 1, 32, 0xA06438) }
            t.patches(0.35, 4)
            t.grain(0.14)
            t.specks(50, [0x6E7A74, 0x3E2010])
            t.box(0, 15, 32, 1, 0x3E2414)
        }
        let planks = Tile(32, 0x7A6246) { t in
            var random = Random(12)
            for k in 0..<5 { let shade = random.range(0.65, 1.2); for y in 0..<32 { for x in (k * 6)..<(k * 6 + 6) { t.color[y * 32 + x] *= shade } }; t.box(k * 6, 0, 1, 32, 0x2A2016) }
            t.grain(0.14)
            for (x, y) in [(3, 4), (15, 20), (21, 9)] { t.box(x, y, 2, 5, 0x1E1610) }
        }
        let floor = Tile(32, 0x857A6A) { t in
            t.patches(0.25, 4)
            t.grain(0.16)
            t.specks(60, [0x4E463A, 0xA39884, 0x6A4030])
        }
        let dry = Tile(64, 0x9A8048) { t in
            t.patches(0.28, 8, 4)
            t.grain(0.22)
            t.specks(170, [0xB89C58, 0x6E5C30, 0x5A5A30])
        }
        let tarp = Tile(32, 0x7E8468) { t in
            t.patches(0.25, 4)
            for x in [0, 16] { t.box(x, 0, 1, 32, 0x545A44) }
            t.box(19, 8, 7, 8, 0x8A5A40)
            t.frame(19, 8, 7, 8, 0x3A2E24)
        }
        let wall = Tile(32, 0xA89880) { t in
            for x in stride(from: 0, to: 32, by: 4) { t.box(x, 0, 2, 32, 0x9A8468) }
            t.patches(0.35, 4, 8)
            t.box(0, 26, 32, 6, 0x5E4A38)
            t.crack(0x4E4032, 20, 5)
        }
        let poster = Tile(32, 0xC4A878) { t in
            t.box(2, 3, 28, 17, 0x8E4A34)
            for (y, w) in [(6, 8), (7, 10), (8, 10), (9, 10), (10, 8), (11, 6)] { t.box(9 - w / 2, y, w, 1, 0xE0B890) }
            t.box(6, 5, 7, 2, 0x4A3420)
            for (y, w) in [(7, 12), (10, 9), (13, 12), (16, 7)] { t.box(16, y, w, 2, 0xE8D8A8) }
            t.box(4, 13, 10, 7, 0x3E5A6A)
            t.patches(0.3, 4)
            t.box(23, 14, 9, 18, 0x9A8E7C)
            t.grain(0.12)
        }
        let ink: [Character: Ink] = ["k": Ink(color: 0x1E1710), "h": Ink(color: 0x5E4A30), "s": Ink(color: 0xC09068), "r": .dye(0xB0A890), "R": .dye(0x706A58), "b": Ink(color: 0x5A4226), "g": Ink(color: 0x4A4A48), "i": Ink(color: 0x8A8A84), "m": Ink(color: 0xB04028), "p": Ink(color: 0x4E4838), "f": .glow(0xFF8020), "y": .glow(0xFFE070)]
        let drifter = Tile.figure(
            ["..hhhh...", ".hhhhhh..", "hhkkkkhh.", "..ssks...", "..bsss..g", ".rrbbrr.g", "rrrRrrrrg", "rrrRrrrsg", "sRrRrrRgg", "sRrRrrR.g", ".rrRrrr..", ".rrRrrr..", ".rR..Rr.."],
            back: ["..hhhh...", ".hhhhhh..", "hhhhhhhh.", "..hhhh...", "..bbbb..g", ".rrrrrr.g", "rrbbbbrrg", "rrbbbbrsg", "sRbbbbRgg", "sRrrrrR.g", ".rrRRrr..", ".rrRRrr..", ".rR..Rr.."],
            legs: [[".pp..pp..", ".kk..kk.."], ["..pppp...", "..kkkk..."]], ink)
        let raider = Tile.figure(
            ["...mm....", "...mm....", "..smms...", ".skkkks..", ".ssssss..", "..ssss...", ".iissii..", "ibbssbbi.", "s.bssb.si", "s.bbbb..i", "..gggg..i"],
            back: ["...mm....", "...mm....", "..smms...", ".ssmmss..", ".ssmmss..", "..ssss...", ".iissii..", "ibbbbbbi.", "s.bbbb.si", "s.bbbb..i", "..gggg..i"],
            legs: [[".pp..pp..", ".pp..pp..", ".pp..pp..", ".kk..kk.."], ["..pppp...", "..pppp...", "..pppp...", "..kkkk..."]], ink)
        let fire = Tile(64) { t in
            for (k, shape) in [["..y...", ".ffy..", ".fyf..", "ffyyf.", ".fyyf."], ["...y..", "..yf..", ".fyyf.", "ffyyf.", ".fyff."], [".y....", ".fyf..", "ffyyf.", ".fyyff", ".fyyf."], ["......", "..fy..", ".fyyf.", "ffyyf.", ".ffyf."]].enumerated() { t.draw(shape, k * 16 + 5, 27, ink) }
        }
        return [sand, road, holes, brick, rust, planks, floor, dry, tarp, wall, poster, drifter, raider, fire]
    }

    override var covers: [Style: Cover] {
        var all = Kit.cover(Kit.facades, Cover(Art.holes.rawValue, 4, 4, keep: 0.45))
        for style in [.concrete, .plain, .porthole, .mural, .led, .flood] as [Style] { all[style] = Cover(Art.floor.rawValue, 4, keep: style == .flood ? 1 : 0.85) }
        all[.brick] = Cover(Art.brick.rawValue, 3)
        all[.brickhome] = Cover(Art.brick.rawValue, 1)
        for style in [.shed, .tile, .glassroof] as [Style] { all[style] = Cover(Art.rust.rawValue, 3) }
        all[.asphalt] = Cover(Art.road.rawValue, 11)
        all[.paving] = Cover(Art.sand.rawValue, 9)
        all[.paulista] = Cover(Art.sand.rawValue, 9)
        all[.grass] = Cover(Art.dry.rawValue, 9)
        all[.pitch] = Cover(Art.dry.rawValue, 9)
        all[.seats] = Cover(Art.floor.rawValue, 4, keep: 0.5)
        return all
    }

    private func skin(_ art: Art, _ w: Float = 3, _ h: Float? = nil) -> Skin { .tile(art.rawValue, w, h, vary: city.random.byte()) }
    private var turn: Float { city.random.range(0, tau) }

    // MARK: Roads

    override func street(_ road: Road, _ crossings: [(Float, Float)]) {
        city.along(road, crossings, road.major ? 5.5 : 9) { p, q, yaw in
            switch city.random.unit() {
            case 0..<0.42:
                let s = city.random.range(-1, road.half)
                let at = road.alongX ? P2(p.x, road.center + (q.y > p.y ? -1 : 1) * s) : P2(road.center + (q.x > p.x ? -1 : 1) * s, p.y)
                plant(city.random.chance(0.88) ? Self.wreck : Self.hulk, at.x, at.y, y: 0.02, yaw: city.random.range(-0.5, 0.5) + (road.alongX ? 0 : .pi / 2), tint: hex(city.random.pick([0x8A4A2C, 0x9A6A48, 0x6E7A74, 0xA0502C, 0x7A6A50])), scale: 1.25)
            case 0.42..<0.56: plant(.lamp, p.x, p.y, yaw: yaw + city.random.range(-0.6, 0.6))
            case 0.56..<0.66: plant(Self.pole, p.x, p.y, yaw: turn)
            case 0.66..<0.74: dune(q.x, q.y, city.random.range(1.6, 3.6))
            case 0.74..<0.80: plant(Self.junk, p.x, p.y, y: 0.02, yaw: turn)
            case 0.80..<0.83:
                plant(Self.drum, p.x, p.y)
                city.light(p.x, p.y, 6, P3(1, 0.55, 0.2))
            default: plant(Self.scrub, p.x, p.y, y: 0.02, yaw: turn)
            }
        }
        if road.half >= 7 && !road.split {
            b.box((road.from + road.to) / 2, 0, road.center, road.to - road.from, 0.12, 1.2, hex(0x8A7E6C), roof: skin(.sand, 9))
        }
        if road.major && road.half < 7 { city.sidewalks(road) }
    }

    /// Low mound of sand.
    private func dune(_ x: Float, _ z: Float, _ r: Float) {
        b.dome(x, -0.05, z, r * city.random.range(1, 1.7), city.random.range(0.35, 0.8), r, white, .tile(Art.sand.rawValue, 9), n: 12, rows: 3)
    }

    // MARK: Blocks

    override func block(_ r: Rect, _ zone: District, _ far: Bool) {
        b.box(r.cx, 0, r.cz, r.w, 0.14, r.d, hex(0x8A7E6C), roof: skin(.sand, 9))
        scatter(r, Int(r.w * r.d * 0.022)) { x, z in plant(city.random.pick([Self.scrub, Self.scrub, .tallTree, Self.bones, Self.cactus]), x, z, y: 0.14, yaw: turn) }
        if r.short < 5.5 { return }
        let limit = city.town.clearance(r)
        if crashed < 3 && r.short > 14 && limit > 8 && city.random.chance(0.07) { return wreckedPlane(r) }
        if zone == .butanta || city.random.chance(0.09) { return farm(r.grown(-0.8)) }
        if city.random.chance(far ? 0.3 : 0.15) { return camp(r.grown(-0.8)) }
        city.lots(r.grown(-0.8), City.lot(zone) * 1.12) { lot in
            let (kind, height) = city.rise(lot, zone)
            if city.random.chance(far ? 0.3 : 0.1) { return rubble(lot, 1.4) }
            switch kind {
            case .house, .brick: shacks(lot)
            case .shop, .shed: city.random.chance(0.55) ? store(lot) : shacks(lot)
            case .parking: junkyard(lot)
            default: height > 5 ? shell(lot, height) : store(lot)
            }
        }
    }

    /// Tower stripped to floors and columns, with the walls that still stand and one side fallen away.
    private func shell(_ lot: Rect, _ h: Float) {
        let r = lot.grown(-min(0.9, lot.short * 0.12))
        let storey: Float = 1.75
        let (nx, nz) = (max(2, Int((r.w / 2).rounded())), max(2, Int((r.d / 2).rounded())))
        let floors = max(2, Int(h / storey))
        let step = P2(r.w / Float(nx), r.d / Float(nz))
        let tone = hex(city.random.pick([0xFFFFFF, 0xE8D8C0, 0xD0D0C8, 0xE0C0A0, 0xC8C0B0]))
        let art = city.random.chance(0.25) ? Art.brick : .holes
        let corner = P2(city.random.chance(0.5) ? 1 : 0, city.random.chance(0.6) ? 1 : 0)
        let bite = city.random.range(0.35, 1.15)
        city.mass(r, h * 0.7)
        var tall = [[Int]](repeating: [Int](repeating: 0, count: nz), count: nx)
        for i in 0..<nx {
            for j in 0..<nz {
                let away = simd_distance(P2((Float(i) + 0.5) / Float(nx), (Float(j) + 0.5) / Float(nz)), corner)
                tall[i][j] = min(floors, max(1, Int(Float(floors) * (1 - bite * max(0, 1 - away * 1.15)) + city.random.range(-1.3, 0.6))))
            }
        }
        for k in 0..<floors {
            let y = 0.17 + Float(k) * storey
            for j in 0..<nz {
                var i = 0
                while i < nx {
                    guard tall[i][j] > k else { i += 1; continue }
                    var e = i
                    while e + 1 < nx && tall[e + 1][j] > k { e += 1 }
                    let (x0, x1) = (r.x0 + Float(i) * step.x, r.x0 + Float(e + 1) * step.x)
                    let z = r.z0 + (Float(j) + 0.5) * step.y
                    b.box((x0 + x1) / 2, y + storey - 0.2, z, x1 - x0 + 0.12, 0.2, step.y + 0.12, hex(0xA09484), top: white, roof: skin(.floor, 4), under: true)
                    i = e + 1
                }
            }
            let standing = 1 - 0.55 * Float(k) / Float(floors)
            func side(_ i: Int, _ j: Int, _ x: Float, _ z: Float, _ alongX: Bool) {
                guard tall[i][j] > k else { return }
                if city.random.chance(standing) {
                    let broken = tall[i][j] == k + 1 ? city.random.range(0.35, 1) : 1
                    b.box(x, y, z, alongX ? step.x : 0.2, (storey - 0.2) * broken, alongX ? 0.2 : step.y, tone, skin(art, art == .holes ? 7.6 : 2, art == .holes ? 7 : 1.75))
                } else {
                    b.box(x - (alongX ? step.x / 2 : 0), y, z - (alongX ? 0 : step.y / 2), 0.24, storey - 0.2, 0.24, hex(0x8A7E6C))
                }
            }
            for i in 0..<nx { let x = r.x0 + (Float(i) + 0.5) * step.x; side(i, nz - 1, x, r.z1, true); side(i, 0, x, r.z0, true) }
            for j in 0..<nz { let z = r.z0 + (Float(j) + 0.5) * step.y; side(nx - 1, j, r.x1, z, false); side(0, j, r.x0, z, false) }
        }
        for i in 0..<nx { for j in 0..<nz where city.random.chance(0.5) {
            let p = P3(r.x0 + (Float(i) + city.random.unit()) * step.x, 0.17 + Float(tall[i][j]) * storey, r.z0 + (Float(j) + city.random.unit()) * step.y)
            b.beam(p, p + P3(city.random.range(-0.4, 0.4), city.random.range(0.6, 1.5), city.random.range(-0.4, 0.4)), 0.08, hex(0x5A3420))
        } }
        let fall = P2(mix(r.x0, r.x1, corner.x), mix(r.z0, r.z1, corner.y))
        rubble(Rect(fall.x - 2, fall.y - 2, fall.x + 2, fall.y + 2), 1.5 + bite)
        if h > 8 && city.random.chance(0.35) {
            b.frame(simd_float3x3(P3(0.86, 0.5, 0), P3(-0.5, 0.86, 0), P3(0, 0, 1)), P3(fall.x, 0.5, fall.y)) { b.box(0, 0, 0, 3.6, 0.25, 2.6, hex(0xA09484), top: white, roof: skin(.floor, 4), under: true) }
        }
        if city.random.chance(0.25) { plant(Self.drum, r.cx, r.cz, y: 0.17); city.light(r.cx, r.cz, 5, P3(1, 0.5, 0.2)) }
    }

    private func rubble(_ r: Rect, _ h: Float) {
        b.dome(r.cx, 0, r.cz, r.w * 0.46, h * 0.5, r.d * 0.46, hex(0xD8CCB8), .tile(Art.floor.rawValue, 4), n: 10, rows: 3)
        scatter(r.grown(-r.short * 0.12), Int(5 + r.w * r.d * 0.2)) { x, z in
            let near = 1 - min(1, hypotf(x - r.cx, z - r.cz) / (r.short * 0.55))
            b.at(x, 0.1 + near * h * 0.35, z, yaw: turn) { b.box(0, 0, 0, city.random.range(0.35, 1.1), city.random.range(0.2, 0.6), city.random.range(0.3, 0.8), hex(city.random.pick([0xA89C8A, 0x8A7E6C, 0x8A5038])), skin(.floor, 4)) }
        }
    }

    /// Huts nailed together from sheet metal, planks and tarp.
    private func shacks(_ lot: Rect) {
        let (nx, nz) = (max(1, Int((lot.w / 3.3).rounded())), max(1, Int((lot.d / 3.3).rounded())))
        for i in 0..<nx {
            for j in 0..<nz where city.random.chance(0.82) {
                let c = P2(mix(lot.x0, lot.x1, (Float(i) + 0.5) / Float(nx)), mix(lot.z0, lot.z1, (Float(j) + 0.5) / Float(nz)))
                let (w, d, h) = (city.random.range(1.8, 2.7), city.random.range(1.8, 2.7), city.random.range(1.2, 1.9))
                if city.random.chance(0.16) { tent(c.x, c.y); continue }
                b.at(c.x, 0.14, c.y, yaw: city.random.range(-0.22, 0.22)) {
                    let (p, q) = (city.random.pick([Art.rust, .planks, .rust]), city.random.pick([Art.planks, .rust, .brick]))
                    let r = Rect(-w / 2, -d / 2, w / 2, d / 2)
                    b.box(0, 0, 0, w, h, d, white, skin(p, 2), front: skin(q, 2))
                    b.taper(r.grown(0.25), Rect(r.x0 - 0.25, r.z0 - 0.25, r.x1 + 0.25, r.z0 - 0.2), h, h + 0.5, hex(0xE8DCCC), skin(city.random.chance(0.75) ? .rust : .tarp, 2.4))
                    b.box(-w * 0.12, 0, d / 2 + 0.02, 0.7, 1, 0.08, hex(0x1E1812))
                    if city.random.chance(0.4) { b.box(w * 0.3, h + 0.2, -d * 0.1, 0.8, 0.8, 0.8, hex(0xB0A488), skin(.planks, 2)) }
                    if city.random.chance(0.4) { b.beam(P3(w * 0.3, h, 0), P3(w * 0.36, h + 2, 0.1), 0.08, hex(0x4A4038)) }
                    if city.random.chance(0.3) { b.box(0, h * 0.8, d / 2 + 0.6, w * 0.8, 0.08, 1.2, white, top: white, roof: skin(.tarp, 2.4), under: true) }
                }
                if city.random.chance(0.35) { plant(city.random.pick([Self.tire, Self.junk, Self.toxic, Self.drum]), c.x + w * 0.65, c.y + d * 0.6, y: 0.14, yaw: turn) }
            }
        }
        city.mass(lot, 1.3)
        city.plaza(lot, 2, y: 0.16)
        city.light(lot.cx, lot.cz, 5, P3(1, 0.55, 0.22) * 0.8)
    }

    private func tent(_ x: Float, _ z: Float) {
        b.at(x, 0.14, z, yaw: turn) {
            b.gable(0, 0, 0, 2.4, 1.3, 1.9, hex(city.random.pick([0xFFFFFF, 0xE0C8A0, 0xC0B0A0])), skin(.tarp, 2.4), ends: hex(0x2A221A))
            b.beam(P3(1.2, 1.3, 0), P3(2, 0, 0), 0.05, hex(0x3A3026))
        }
    }

    /// Low building without a roof, its rooms open to the sky.
    private func store(_ lot: Rect) {
        let r = lot.grown(-0.4)
        let h = city.random.range(1.7, 2.6)
        b.slab(r, 0.19, white, skin(.floor, 4))
        func wall(_ p: P2, _ q: P2) {
            let n = max(1, Int(simd_distance(p, q) / 1.3))
            let flat = abs(p.y - q.y) < 0.01
            for k in 0..<n where city.random.chance(0.86) {
                let c = mix(p, q, (Float(k) + 0.5) / Float(n))
                let run = simd_distance(p, q) / Float(n)
                b.box(c.x, 0.17, c.y, flat ? run : 0.24, h * (city.random.chance(0.3) ? city.random.range(0.3, 0.9) : 1), flat ? 0.24 : run, white, skin(.wall, 2.6, h), front: skin(flat ? .holes : .wall, 7.6, 7))
            }
        }
        wall(P2(r.x0, r.z1), P2(r.x1, r.z1)); wall(P2(r.x1, r.z1), P2(r.x1, r.z0)); wall(P2(r.x1, r.z0), P2(r.x0, r.z0)); wall(P2(r.x0, r.z0), P2(r.x0, r.z1))
        if r.w > 4 { wall(P2(r.cx, r.z0), P2(r.cx, r.z1)) }
        if r.d > 5 { wall(P2(r.x0, r.cz), P2(r.x1, r.cz)) }
        scatter(r.grown(-0.7), 5) { x, z in city.random.chance(0.5) ? plant(city.random.pick([Self.junk, Self.tire, Self.bones, Self.toxic]), x, z, y: 0.19, yaw: turn) : b.box(x, 0.19, z, city.random.range(0.5, 1.2), 0.5, 0.6, hex(city.random.pick([0x6A4A30, 0x7A7A70, 0x8A5038]))) }
        if city.random.chance(0.4) {
            for x in [-1.4, 1.4] as [Float] { b.beam(P3(r.cx + x, 0.17, r.z1 + 0.2), P3(r.cx + x, 3.4, r.z1 + 0.2), 0.16, hex(0x5A4A3A)) }
            b.box(r.cx, 2.7, r.z1 + 0.2, 4.2, 2.1, 0.14, hex(0x6A5A48), front: .tile(Art.poster.rawValue, 4.2, 2.1), under: true)
        }
        city.mass(r, h)
    }

    private func junkyard(_ lot: Rect) {
        fence(lot.grown(-0.3), 0.14, 1.2, 1.5, hex(0x7A5A3A))
        scatter(lot.grown(-1), Int(lot.w * lot.d * 0.16)) { x, z in
            plant(city.random.pick([Self.wreck, Self.junk, Self.tire, Self.junk]), x, z, y: 0.14 + (city.random.chance(0.3) ? 0.5 : 0), yaw: turn, tint: hex(city.random.pick([0x8A4A2C, 0x6E7A74, 0xA0502C])), scale: 1.2)
        }
    }

    private func camp(_ r: Rect) {
        for _ in 0..<max(3, Int(r.w * r.d / 38)) { tent(city.random.range(r.x0 + 1.5, r.x1 - 1.5), city.random.range(r.z0 + 1.5, r.z1 - 1.5)) }
        plant(Self.drum, r.cx, r.cz, y: 0.14, scale: 1.3)
        plant(Self.tower, r.x0 + 1.6, r.z0 + 1.6, y: 0.14)
        city.light(r.cx, r.cz, 10, P3(1, 0.55, 0.2))
        city.plaza(r.grown(-1.5), 10, y: 0.16)
        herds.append((P3(r.cx, 0.14, r.cz), r.short * 0.35))
        fence(r, 0.14, 1.1, 1.8, hex(0x6A4A30))
        for _ in 0..<3 { dune(city.random.range(r.x0, r.x1), city.random.range(r.z0, r.z1), 2.4) }
    }

    private func farm(_ r: Rect) {
        b.slab(r, 0.16, white, skin(.dry, 9))
        fence(r, 0.14, 0.9, 1.9, hex(0x6A4A30))
        for z in stride(from: r.z0 + 1.2, to: r.z1 - 1, by: 1.5) { for x in stride(from: r.x0 + 1, to: r.cx - 0.5, by: 1.1) where city.random.chance(0.75) { plant(Self.corn, x, z, yaw: turn) } }
        herds.append((P3(mix(r.cx, r.x1, 0.5), 0.14, r.cz), r.short * 0.22))
        plant(Self.tower, r.x1 - 1.6, r.z0 + 1.6, y: 0.14)
        city.plaza(Rect(r.cx, r.z0 + 1, r.x1 - 1, r.z1 - 1), 3, y: 0.16)
    }

    /// Airliner that came down on a block.
    private func wreckedPlane(_ r: Rect) {
        crashed += 1
        let hull = hex(0xC8C0B0)
        b.slab(r.grown(-0.8), 0.16, hex(0x4A3A2C))
        b.at(r.cx, 0.4, r.cz, yaw: city.random.range(-0.5, 0.5)) {
            for (x0, x1, a, c, y) in [(-6.5, -1.2, 0.5, 1.5, 0.9), (0.4, 5, 1.5, 1.45, 0.4), (5, 7.4, 1.45, 0.5, 0.4)] as [(Float, Float, Float, Float, Float)] {
                b.frame(simd_float3x3(P3(0, 1, 0), P3(1, 0, 0), P3(0, 0, -1)), P3(x0, y, 0)) { b.cylinder(0, 0, 0, a, c, x1 - x0, hull, skin(.floor, 4), n: 12, top: hex(0x1E1812)) }
            }
            for x in stride(from: Float(-5), to: 4.6, by: 0.9) { b.box(x, 1.5, 0, 0.4, 0.3, 2.86, hex(0x241C16), under: true) }
            b.box(-6, 1.6, 0, 1.6, 3.2, 0.2, hex(0x9A4A30))
            b.frame(simd_float3x3(P3(1, 0, 0), P3(0, 0.94, 0.34), P3(0, -0.34, 0.94)), P3(1, 0.3, 4.6)) { b.box(0, 0, 0, 2.6, 0.24, 6.4, hull, skin(.floor, 4), under: true) }
            b.box(1.4, -0.3, -4.4, 2.6, 0.2, 5, hull, skin(.floor, 4), under: true)
        }
        scatter(r.grown(-1.4), 16) { x, z in plant(city.random.pick([Self.junk, Self.junk, Self.tire]), x, z, y: 0.14, yaw: turn) }
        city.plaza(r.grown(-2), 6)
    }

    override func finish() {
        let rails = city.town.trains.filter(\.wrecked)
        for x in stride(from: (rails.first?.from ?? 0) + 6, to: (rails.first?.to ?? 0) - 10, by: 9) where city.random.chance(0.7) {
            for line in rails where city.random.chance(0.6) { plant(.train, x + city.random.range(-2, 2), line.z, y: line.y, yaw: city.random.range(-0.16, 0.16), tint: hex(0x8A4A2C)) }
        }
        for _ in 0..<130 {
            let (x, z) = (city.random.range(-280, 280), city.random.range(-240, 280))
            if !city.town.taken(x, z, 3) && city.town.dry(x, z, 5) { dune(x, z, city.random.range(1.8, 4.5)) }
        }
    }

    // MARK: Motion

    override func emit(_ t: Float, _ put: (Prop, Instance) -> Void) {
        for (n, (at, radius)) in herds.enumerated() {
            for k in 0..<3 {
                let a = t * 0.05 + Float(k) * 2.1 + Float(n)
                put(Self.cow, Instance(at.x + cosf(a) * radius, at.y, at.z + sinf(a * 1.3) * radius, yaw: -atan2f(cosf(a * 1.3) * 1.3, -sinf(a)), scale: 1.2))
            }
        }
        for n in 0..<6 {
            let c = P3(Float(n * 83 % 400) - 190, 20 + Float(n % 3) * 5, Float(n * 131 % 380) - 170)
            for k in 0..<4 { let a = t * 0.22 + Float(k) * 1.57 + Float(n); put(.vulture, Instance(c.x + cosf(a) * (5 + Float(k)), c.y + sinf(a) * 1.4, c.z + sinf(a) * (5 + Float(k)), yaw: -a - .pi / 2, scale: 1.7)) }
        }
        for k in 0..<26 {
            let s = wrap(t * 2.6 + Float(k) * 23, 560) - 280
            if city.town.sea?(s, Float(k * 97 % 420) - 190) == true { continue }
            put(Self.wheel, Instance(s, 0.35 + abs(sinf(t * 2.4 + Float(k))) * 0.5, Float(k * 97 % 420) - 190, yaw: t * 2 + Float(k)))
        }
    }

    // MARK: Models

    override func mesh(_ prop: Prop) -> Builder {
        let m = Builder()
        let (bark, rust, dark) = (hex(0x6A5844), hex(0x7A4428), hex(0x1E1812))
        func branch(_ from: P3, _ way: P3, _ thick: Float, _ depth: Int, _ seed: Int) {
            let to = from + way
            m.beam(from, to, thick, bark, end: thick * 0.55)
            if depth == 0 { return }
            for k in 0..<2 {
                let a = Float(seed * 5 + k * 3) * 1.1
                branch(mix(from, to, 0.7 + 0.3 * Float(k)), P3(cosf(a) * 0.8, 0.35, sinf(a) * 0.8) * simd_length(way) * 0.7, thick * 0.55, depth - 1, seed + k + 2)
            }
        }
        switch prop {
        case .roundTree: branch(.zero, P3(0.2, 1.3, 0), 0.24, 3, 1)
        case .wideTree: branch(.zero, P3(-0.3, 1, 0.2), 0.28, 3, 5)
        case .tallTree, .palm: branch(.zero, P3(0.1, 1.9, 0.1), 0.22, 2, 9)
        case Self.scrub: for k in 0..<7 { let a = Float(k) * 0.9; m.beam(P3(cosf(a) * 0.1, 0, sinf(a) * 0.1), P3(cosf(a) * 0.5, 0.35 + 0.15 * Float(k % 3), sinf(a) * 0.5), 0.09, hex(k % 2 == 0 ? 0x8A7A44 : 0x6A6034), end: 0.03) }
        case Self.cactus:
            m.box(0, 0, 0, 0.3, 1.6, 0.3, hex(0x5E6E3E))
            m.box(0.35, 0.6, 0, 0.45, 0.24, 0.24, hex(0x5E6E3E), under: true)
            m.box(0.5, 0.7, 0, 0.24, 0.6, 0.24, hex(0x6A7A46))
            m.box(-0.38, 0.9, 0, 0.24, 0.55, 0.24, hex(0x6A7A46))
        case Self.corn: for k in 0..<3 { let a = Float(k) * 2.1; m.beam(P3(cosf(a) * 0.12, 0, sinf(a) * 0.12), P3(cosf(a) * 0.3, 0.9, sinf(a) * 0.3), 0.09, hex(0xA88C48), end: 0.04) }
        case .lamp:
            m.beam(.zero, P3(0.25, 1.9, 0), 0.1, rust)
            m.beam(P3(0.25, 1.9, 0), P3(0.75, 1.3, -0.4), 0.08, rust)
        case Self.pole:
            m.beam(.zero, P3(0.5, 3.8, 0.2), 0.17, hex(0x5E4A34))
            m.beam(P3(0.1, 3.3, -0.5), P3(0.75, 3.5, 0.9), 0.12, hex(0x5E4A34))
            m.beam(P3(0.7, 3.5, 0.8), P3(1.4, 0.4, 1.6), 0.04, dark)
        case .signal:
            m.beam(.zero, P3(-0.3, 1.5, 0), 0.1, rust)
            m.box(-0.35, 1.3, 0, 0.2, 0.5, 0.2, dark)
        case Self.drum:
            m.cylinder(0, 0, 0, 0.32, 0.32, 0.8, rust, n: 9, top: hex(0xFF7020), roof: Skin(.neon))
            m.sprite(Art.fire.rawValue, density: 9, frames: 4, y: 0.75, loops: true)
        case Self.toxic:
            for (x, z) in [(0, 0), (0.6, 0.15), (0.2, 0.6)] as [(Float, Float)] { m.cylinder(x, 0, z, 0.27, 0.27, 0.75, hex(0xB89828), n: 8, top: hex(0x4A4A20)); m.cylinder(x, 0.3, z, 0.29, 0.29, 0.16, dark, n: 8, open: true) }
            m.box(0.4, 0.02, 1, 1, 0.03, 0.7, hex(0x80FF40), Skin(.neon), top: hex(0x80FF40), roof: Skin(.neon))
        case Self.tire: for (y, x) in [(0, 0), (0.24, 0.08), (0.48, -0.05)] as [(Float, Float)] { m.cylinder(x, y, 0, 0.42, 0.42, 0.22, hex(0x2A2622), n: 10, top: dark) }
        case Self.junk:
            m.box(0, 0, 0, 1, 0.34, 0.8, hex(0x6E7A74), .tile(Art.rust.rawValue, 2))
            m.box(0.3, 0.3, 0.1, 0.5, 0.5, 0.5, hex(0x9A8A6A))
            m.beam(P3(-0.7, 0, 0.4), P3(0.3, 0.9, -0.2), 0.14, rust)
            m.beam(P3(-0.2, 0.2, -0.6), P3(0.7, 0.5, 0.6), 0.1, hex(0x8A8478))
        case Self.bones:
            m.box(0, 0, 0, 0.3, 0.24, 0.26, hex(0xD8CCAC))
            for k in 0..<4 { m.beam(P3(-0.3 - Float(k) * 0.2, 0, -0.3), P3(-0.3 - Float(k) * 0.2, 0.4, 0), 0.07, hex(0xD8CCAC)); m.beam(P3(-0.3 - Float(k) * 0.2, 0.4, 0), P3(-0.3 - Float(k) * 0.2, 0, 0.3), 0.07, hex(0xD8CCAC)) }
        case Self.wheel: for k in 0..<7 { let a = Float(k) * 0.9; m.beam(P3(cosf(a) * 0.4, sinf(a) * 0.4, 0.1), P3(cosf(a + 2) * 0.4, sinf(a + 2) * 0.4, -0.1), 0.06, hex(0x9A8450)); m.beam(P3(0, sinf(a) * 0.4, cosf(a) * 0.4), P3(0.1, sinf(a + 2) * 0.4, cosf(a + 2) * 0.4), 0.06, hex(0x7A6638)) }
        case Self.tower:
            for q in [P2(-0.9, -0.9), P2(0.9, -0.9), P2(0.9, 0.9), P2(-0.9, 0.9)] { m.beam(P3(q.x, 0, q.y), P3(q.x * 0.7, 3.6, q.y * 0.7), 0.17, hex(0x5E4A34)) }
            m.box(0, 3.5, 0, 1.8, 0.14, 1.8, hex(0x6A5238), under: true)
            m.cylinder(0, 3.64, 0, 0.8, 0.8, 1.3, white, .tile(Art.rust.rawValue, 2), n: 10, top: hex(0x5A3420))
            m.beam(P3(0.9, 0, 0), P3(0.7, 3.6, 0), 0.09, hex(0x5E4A34))
        case Self.wreck:
            m.box(0, 0.05, 0, 1.05, 0.22, 0.48, white, Skin(.paint))
            for (x, z) in [(-0.38, -0.2), (0.14, -0.2), (0.14, 0.2), (-0.38, 0.2)] as [(Float, Float)] { m.box(x, 0.27, z, 0.05, 0.2, 0.05, white, Skin(.paint)) }
            m.box(-0.12, 0.45, 0, 0.56, 0.05, 0.44, white, Skin(.paint), under: true)
            m.box(-0.12, 0.24, 0, 0.5, 0.05, 0.4, dark)
            m.frame(simd_float3x3(P3(0.6, 0.8, 0), P3(-0.8, 0.6, 0), P3(0, 0, 1)), P3(0.34, 0.27, 0)) { m.box(0.14, 0, 0, 0.36, 0.04, 0.42, white, Skin(.paint), under: true) }
            m.box(-0.34, 0, 0.27, 0.2, 0.18, 0.06, hex(0x1A1612))
        case Self.hulk:
            m.box(0, 0.1, 0, 2.8, 0.34, 0.62, white, Skin(.paint))
            m.box(0, 0.44, 0, 2.6, 0.3, 0.52, dark)
            for x in stride(from: Float(-1.35), to: 1.4, by: 0.45) { for z in [-0.29, 0.29] as [Float] { m.box(x, 0.44, z, 0.08, 0.32, 0.05, white, Skin(.paint)) } }
            m.box(-0.4, 0.76, 0, 1.9, 0.07, 0.62, white, Skin(.paint), under: true)
            m.box(1.2, 0.4, 0, 0.5, 0.3, 0.6, white, Skin(.paint))
        case Self.cow:
            let hide = hex(0x9A5A40)
            m.box(0, 0.4, 0, 0.95, 0.46, 0.42, hide)
            for z in [-0.17, 0.17] as [Float] { m.beam(P3(0.42, 0.7, z * 0.5), P3(0.66, 0.86, z), 0.17, hide); m.box(0.78, 0.74, z * 1.2, 0.3, 0.22, 0.18, hide * 0.85); m.box(0.72, 0.94, z * 1.2, 0.06, 0.12, 0.26, hex(0xD8CCAC)) }
            for q in [P2(-0.36, -0.14), P2(0.36, -0.14), P2(0.36, 0.14), P2(-0.36, 0.14)] { m.box(q.x, 0, q.y, 0.11, 0.42, 0.11, hide * 0.7) }
            m.box(-0.08, 0.86, 0, 0.5, 0.26, 0.6, hex(0x7E8468))
        case .car, .van:
            for x in [-0.42, 0.42] as [Float] { for z in [-0.32, 0.32] as [Float] { m.cylinder(x, 0.02, z, 0.2, 0.2, 0.3, hex(0x1E1A16), n: 8) } }
            m.box(0, 0.24, 0, 0.95, 0.14, 0.44, rust)
            for (p, q) in [(P3(-0.4, 0.38, -0.2), P3(-0.1, 0.85, -0.2)), (P3(-0.4, 0.38, 0.2), P3(-0.1, 0.85, 0.2)), (P3(-0.1, 0.85, -0.2), P3(0.3, 0.38, -0.2)), (P3(-0.1, 0.85, 0.2), P3(0.3, 0.38, 0.2)), (P3(-0.1, 0.85, -0.2), P3(-0.1, 0.85, 0.2))] { m.beam(p, q, 0.07, hex(0x8A8478)) }
            m.box(-0.1, 0.38, 0, 0.22, 0.32, 0.22, hex(0x5A4226))
            m.box(-0.1, 0.7, 0, 0.16, 0.15, 0.16, hex(0xC09068))
            m.box(0.5, 0.28, 0, 0.04, 0.1, 0.3, white, Skin(.head))
        case .moto:
            m.box(0, 0.16, 0, 0.6, 0.14, 0.12, rust)
            for x in [-0.28, 0.28] as [Float] { m.box(x, 0, 0, 0.24, 0.24, 0.1, hex(0x1E1A16)) }
            m.box(-0.05, 0.3, 0, 0.2, 0.34, 0.24, hex(0x3A3026))
            m.box(-0.05, 0.64, 0, 0.16, 0.16, 0.16, hex(0xB04028))
            m.box(0.32, 0.24, 0, 0.04, 0.09, 0.1, white, Skin(.head))
        case .train:
            m.box(0, 0.3, 0, 4.4, 0.95, 1, white, .tile(Art.rust.rawValue, 3), top: hex(0x6A4A34))
            m.box(0, 0.7, 0, 3.8, 0.34, 1.03, dark)
        case .stall:
            for p in [P2(-0.7, -0.5), P2(0.7, -0.5), P2(0.7, 0.5), P2(-0.7, 0.5)] { m.beam(P3(p.x, 0, p.y), P3(p.x * 1.05, 1.15 + p.x * 0.12, p.y), 0.08, hex(0x5E4A34)) }
            m.taper(Rect(-0.95, -0.7, 0.95, 0.8), Rect(-0.95, -0.7, 0.95, -0.6), 1.15, 1.5, white, .tile(Art.tarp.rawValue, 2.4))
            m.box(0, 0, 0.1, 1.3, 0.5, 0.5, hex(0x7A6246), .tile(Art.planks.rawValue, 2))
            for (x, c) in [(-0.4, 0x6E7A74), (0.1, 0xA0502C), (0.45, 0xC8B080)] as [(Float, Int)] { m.box(x, 0.5, 0.1, 0.26, 0.2, 0.3, hex(c)) }
        case .capybara:
            m.box(0, 0.1, 0, 0.6, 0.14, 0.4, hex(0x3A2A1E))
            m.beam(P3(-0.3, 0.2, 0), P3(-0.55, 0.55, 0), 0.1, hex(0x3A2A1E))
            m.beam(P3(-0.55, 0.55, 0), P3(-0.3, 0.72, 0), 0.08, hex(0x3A2A1E))
            for z in [-0.2, 0.2] as [Float] { m.box(0.42, 0.1, z * 1.2, 0.26, 0.1, 0.12, hex(0x4A3626)); for x in [-0.15, 0.1] as [Float] { m.beam(P3(x, 0.16, z), P3(x, 0, z * 2.1), 0.05, hex(0x3A2A1E)) } }
        case .vulture: return Props.mesh(.vulture)
        case .kite: return Props.mesh(.kite)
        case .person: m.sprite(Art.drifter.rawValue, density: 11, frames: 2, turns: true)
        case Self.raider: m.sprite(Art.raider.rawValue, density: 11, frames: 2, turns: true)
        default: break
        }
        return m
    }

    override func cast(_ prop: Prop, _ instance: Instance, _ t: Float) -> (Prop, Instance)? {
        var i = instance
        switch prop {
        case .person: return wrap(i.extra.y * 0.37, 1) < 0.55 ? (wrap(i.extra.y * 0.61, 1) < 0.35 ? Self.raider : .person, i) : nil
        case .car, .van:
            if !chosen(i, 0.05) { return nil }
            i.tint.w *= 1.2
        case .moto: if !chosen(i, 0.22) { return nil } else { i.tint.w *= 1.2 }
        case .bus, .train, .plane, .umbrella, .helicopter, .rotor: return nil
        default: break
        }
        return (prop, i)
    }
}

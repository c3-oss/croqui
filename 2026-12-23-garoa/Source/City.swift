import Foundation
import simd

/// Something that repeats across the city. Every style gives it a model of its own.
struct Prop: Hashable {
    var index: Int

    static let (roundTree, wideTree, tallTree, palm, lamp) = (Prop(index: 0), Prop(index: 1), Prop(index: 2), Prop(index: 3), Prop(index: 4))
    static let (signal, stall, kite, capybara, vulture) = (Prop(index: 5), Prop(index: 6), Prop(index: 7), Prop(index: 8), Prop(index: 9))
    static let (car, van, bus, moto, person) = (Prop(index: 10), Prop(index: 11), Prop(index: 12), Prop(index: 13), Prop(index: 14))
    static let (umbrella, train, helicopter, rotor, plane) = (Prop(index: 15), Prop(index: 16), Prop(index: 17), Prop(index: 18), Prop(index: 19))
    static let common = (0..<20).map(Prop.init)
    static let limit = 64

    /// A model that only one style has.
    static func own(_ n: Int) -> Prop { Prop(index: 20 + n) }
}

enum District {
    case center, paulista, jardins, europa, faria, madalena, pompeia, liberdade, ipiranga, bras, morumbi, butanta, outskirts
}

struct Road {
    var alongX: Bool
    var center, half, from, to: Float
    var major: Bool

    func rect(_ grow: Float = 0) -> Rect {
        alongX ? Rect(from, center - half - grow, to, center + half + grow) : Rect(center - half - grow, from, center + half + grow, to)
    }
}

/// Route with its own deck, such as the Minhocão or the cable-stayed bridge.
struct Route {
    var points: [P3]
    var traffic: Float
    var buses: Bool = false
}

/// Open ground where people gather.
struct Plaza {
    var area: Rect
    var y: Float
    var people: Int
    var still: Bool
}

struct Glow {
    var x, z, radius: Float
    var color: P3
}

enum Paint {
    static let concrete: [Int] = [0xD9D2C5, 0xCFC8BA, 0xBDB6AA, 0xE6E0D3, 0xA9A59C, 0xC8B9A2, 0xDAD6CC, 0xB4ADA0]
    static let tiles: [Int] = [0xB7C4BD, 0xC9B7A4, 0xD8C3A5, 0x9FB0B5, 0xD7A98C, 0xE3D3A8, 0xB98F7A, 0x8F9C8C, 0xEBE5DA, 0xD9CFBF, 0xC2705A, 0xA8B7C4]
    static let old: [Int] = [0xC9BDA6, 0xB5AA97, 0xA89C8A, 0xD6CBB5, 0x9B9287, 0xBBA98D, 0xC7A98B, 0xAFA898]
    static let frames: [Int] = [0x39434A, 0x4D5A60, 0x2F3A44, 0x5C4A3C, 0x3E5258, 0x6B7376, 0x274452]
    static let houses: [Int] = [0xF0E6D2, 0xE8B04A, 0xD96F4E, 0x7FB2A6, 0xE7C1B1, 0x86A9C7, 0xF2EAD9, 0xC94F45, 0xDCD6C8, 0xE9D9A6, 0x9DB88A, 0xEDE7DB]
    static let roofs: [Int] = [0xA8654C, 0x9A5744, 0xB4755A, 0x865242, 0xA36A54, 0x93604E]
    static let slabs: [Int] = [0xB9B4AA, 0xA7A39B, 0x9B968C, 0xC2BDB3, 0x8E8A82]
    static let sheds: [Int] = [0xA8ADAE, 0xC7C9C6, 0x8E9A9E, 0xB48A74, 0xD3D0C7]
    static let bricks: [Int] = [0xB4633F, 0xC0714A, 0xA65A3B, 0xBC6B4E, 0xC98058]
    static let leaves: [Int] = [0x4F7A3A, 0x5E8A3F, 0x3F6B38, 0x6B9145, 0x47743F, 0x7A9A4A, 0x345F35]
    static let sidewalk = hex(0xB3AEA4)
    static let asphalt = hex(0x5B5C60)
    static let grass = hex(0x7B9A4C)
}

final class City {
    static let extent: Float = 292

    let kit: Kit
    var b = Builder()
    var random = Random(1554)
    var props: [Prop: [Instance]] = [:]
    var roads: [Road] = []
    var routes: [Route] = []
    var glows: [Glow] = []
    var masses: [(Rect, Float)] = []
    var walks: [(P3, P3)] = []
    var plazas: [Plaza] = []
    var helipads: [P3] = []
    private(set) var blocks: [Rect] = []

    // MARK: Plan

    static let river = Rect(-300, 161, 300, 179)
    static let tiete = Rect(-232, -300, -214, 179)
    static let valley = Rect(12, -166, 34, -74)
    static let rail = Rect(-202, -181.5, 300, -174.5)

    static let avenues: [Road] = [
        Road(alongX: true, center: -204, half: 4, from: -300, to: 300, major: true),
        Road(alongX: true, center: -100, half: 4.5, from: -300, to: 300, major: true),
        Road(alongX: true, center: -44, half: 4, from: -300, to: 300, major: true),
        Road(alongX: true, center: 0, half: 7, from: -300, to: 300, major: true),
        Road(alongX: true, center: 60, half: 4, from: -300, to: 300, major: true),
        Road(alongX: true, center: 120, half: 5, from: -300, to: 300, major: true),
        Road(alongX: true, center: 151, half: 4, from: -300, to: 300, major: true),
        Road(alongX: true, center: 187, half: 3.5, from: -300, to: 300, major: true),
        Road(alongX: true, center: 240, half: 4, from: -300, to: 300, major: true),
        Road(alongX: false, center: -240, half: 4, from: -300, to: 300, major: true),
        Road(alongX: false, center: -206, half: 4, from: -300, to: 300, major: true),
        Road(alongX: false, center: -100, half: 4.5, from: -300, to: 300, major: true),
        Road(alongX: false, center: -26, half: 4, from: -300, to: 300, major: true),
        Road(alongX: false, center: 23, half: 5, from: -300, to: 300, major: true),
        Road(alongX: false, center: 66, half: 5, from: -300, to: 300, major: true),
        Road(alongX: false, center: 128, half: 4, from: -300, to: 300, major: true),
        Road(alongX: false, center: 186, half: 4, from: -300, to: 300, major: true),
        Road(alongX: false, center: 240, half: 4, from: -300, to: 300, major: true),
    ]

    /// Stretches of avenue carried over water, the valley and the railway.
    static let bridges: [Rect] = [
        Rect(-104.5, 154, -95.5, 184), Rect(18, 154, 28, 184), Rect(182, 154, 190, 184),
        Rect(-237, -104.5, -209, -95.5), Rect(-237, -7, -209, 7), Rect(-237, 56, -209, 64),
        Rect(12, -104.5, 34, -95.5),
    ]
        + [(-206, 4), (-100, 4.5), (-26, 4), (23, 5), (66, 5), (128, 4), (186, 4), (240, 4)].map { (c: Float, h: Float) in
            Rect(c - h, -182, c + h, -174)
        }

    static let landmarks: [Rect] = [
        Rect(-13, -27, 13, -7), Rect(-14, 7, 14, 30), Rect(31, -24, 51, -7), Rect(-62, 7, -36, 28),
        Rect(74, -25, 94, -7), Rect(103, -23, 119, -7), Rect(-86, -24, -64, -7), Rect(-64, -95.5, -31, -60),
        Rect(-53, -123, -33, -104.5), Rect(-86, -127, -58, -104.5), Rect(-20, -131, 7, -104.5), Rect(38, -146, 57, -126),
        Rect(38, -122, 58, -104.5), Rect(71, -95, 101, -48), Rect(104, -95, 124, -48), Rect(-82, -200, -30, -157),
        Rect(72, -169, 110, -139), Rect(-162, -140, -124, -108), Rect(-160, -40, -110, -7), Rect(-201, -40, -167, -7),
        Rect(-152, 34, -132, 56), Rect(-142, 69, -114, 93), Rect(33, 65, 61, 90), Rect(73, 36, 181, 126),
        Rect(84, 128, 92, 147), Rect(148, 128, 156, 147), Rect(84, 183, 92, 206), Rect(148, 183, 156, 206),
        Rect(160, 191, 236, 236), Rect(134, 208, 157, 236), Rect(-182, 191, -105, 206), Rect(-182, 208, -105, 236),
        Rect(134, -67, 182, -7), Rect(10, -168, 36, -72),
    ]

    /// Low landmarks and how much of their base a building in front may cover.
    static let views: [(Rect, Float)] = [
        (Rect(-13, -27, 13, -7), 5), (Rect(-64, -95.5, -31, -60), 8), (Rect(-20, -131, 7, -104.5), 4.5), (Rect(10, -168, 36, -72), 4),
        (Rect(71, -95, 101, -48), 5), (Rect(104, -95, 124, -48), 3.5), (Rect(-82, -200, -30, -157), 5), (Rect(72, -169, 110, -139), 4.5),
        (Rect(-162, -140, -124, -108), 5), (Rect(-196, -103.5, -70, -96.5), 6), (Rect(-160, -40, -110, -7), 5), (Rect(-201, -40, -167, -7), 5),
        (Rect(-152, 34, -132, 56), 3.5), (Rect(33, 65, 61, 90), 5), (Rect(73, 36, 181, 126), 4), (Rect(134, -67, 182, -7), 5),
    ]

    /// Tallest building on a lot that keeps every view open from the default heading, where height `h` hides `h` units of ground along -x and -z.
    static func clearance(_ r: Rect) -> Float {
        views.reduce(Float.infinity) { limit, view in
            let near = max(0, r.x0 - view.0.x1, r.z0 - view.0.z1)
            let far = min(r.x1 - view.0.x0, r.z1 - view.0.z0)
            return far - near > 1.2 ? min(limit, near + view.1) : limit
        }
    }

    static func district(_ x: Float, _ z: Float) -> District {
        if abs(x) > 246 || z > 250 || z < -212 { return .outskirts }
        if x < -210 { return .outskirts }
        if z > 183 { return x < -60 ? .butanta : .morumbi }
        if abs(z) < 30 && x > -108 && x < 132 { return .paulista }
        if z > 100 && x > -106 { return .faria }
        if z > 60 && x > -100 { return .europa }
        if z > 26 && x > -100 { return .jardins }
        if x < -96 { return z > 4 ? .madalena : .pompeia }
        if z < -130 && x > 58 { return .bras }
        if x > 128 { return .ipiranga }
        if x > 68 && z > -96 { return .liberdade }
        return .center
    }

    init(_ kit: Kit = Kit()) {
        self.kit = kit
        kit.city = self
        b.coarse = kit.coarse
        layGround()
        kit.landmarks()
        for block in blocks {
            let far = max(abs(block.cx) - 246, max(block.cz - 252, -block.cz - 214)) > 0
            kit.block(block, City.district(block.cx, block.cz), far)
        }
        for road in roads { kit.street(road, crossings(road)) }
        kit.finish()
    }

    // MARK: Ground and streets

    private func layGround() {
        let e = City.extent + 400
        let holes = [City.river, City.tiete, City.valley, City.rail].flatMap { [$0].minus(City.bridges) }
        for piece in [Rect(-e, -e, e, e)].minus(holes) { b.slab(piece, 0, Paint.asphalt, Skin(.asphalt)) }
        for bridge in City.bridges {
            b.box(bridge.cx, -0.9, bridge.cz, bridge.w, 0.88, bridge.d, hex(0xA9A498), Skin(.concrete), open: true, under: true)
        }

        let limits = City.landmarks + [Rect(-244, 155, 300, 183.5), Rect(-236, -300, -210, 183), City.rail, City.valley]
        for avenue in City.avenues {
            let lane = Rect(avenue.from, avenue.center - avenue.half + 0.5, avenue.to, avenue.center + avenue.half - 0.5)
            let area = avenue.alongX ? lane : Rect(lane.z0, lane.x0, lane.z1, lane.x1)
            let open = limits.flatMap { [$0].minus(City.bridges) }
            var cuts: [(Float, Float)] = []
            for limit in open where limit.hits(area) {
                let covered = avenue.alongX ? min(limit.z1, area.z1) - max(limit.z0, area.z0) : min(limit.x1, area.x1) - max(limit.x0, area.x0)
                if covered > 1 { cuts.append(avenue.alongX ? (limit.x0, limit.x1) : (limit.z0, limit.z1)) }
            }
            for part in cutInterval(-City.extent, City.extent, cuts) where part.1 - part.0 > 14 {
                var road = avenue
                road.from = part.0
                road.to = part.1
                roads.append(road)
            }
        }

        // Arterials split the map into large cells and local streets split those.
        let xs = [-City.extent] + City.avenues.filter { !$0.alongX }.flatMap { [$0.center - $0.half, $0.center + $0.half] } + [City.extent]
        let zs = [-City.extent] + City.avenues.filter { $0.alongX }.flatMap { [$0.center - $0.half, $0.center + $0.half] } + [City.extent]
        let water = [Rect(-237, -300, -210, 184), Rect(-300, 155, 300, 183.5)]
        var cells: [Rect] = []
        for i in stride(from: 0, to: xs.count, by: 2) {
            for j in stride(from: 0, to: zs.count, by: 2) { cells.append(Rect(xs[i], zs[j], xs[i + 1], zs[j + 1])) }
        }
        let cuts = City.landmarks.map { $0.grown(1.9) } + water + [City.rail.grown(0.8), City.valley.grown(2)]
        var streets: [Road] = []
        for cell in cells { split(cell, &streets) }
        blocks = blocks.minus(cuts).filter { $0.short > 2.4 }
        for street in streets {
            let r = street.rect()
            let crossing = cuts.filter { $0.hits(r) }.map { street.alongX ? ($0.x0, $0.x1) : ($0.z0, $0.z1) }
            for part in cutInterval(street.from, street.to, crossing) where part.1 - part.0 > 26 {
                var road = street
                road.from = part.0
                road.to = part.1
                roads.append(road)
            }
        }
    }

    private func split(_ r: Rect, _ streets: inout [Road]) {
        let zone = City.district(r.cx, r.cz)
        var target: Float = 24
        switch zone {
        case .center: target = 19
        case .europa, .faria: target = 27
        case .madalena, .bras: target = 21
        case .outskirts: target = 26
        default: target = 23
        }
        let long = max(r.w, r.d)
        if long < target * 1.45 || r.short < 5 {
            blocks.append(r)
            return
        }
        let half: Float = zone == .center ? 1.45 : 1.65
        let vertical = r.w > r.d
        let t = random.range(0.4, 0.6)
        let c = vertical ? mix(r.x0, r.x1, t) : mix(r.z0, r.z1, t)
        if vertical {
            streets.append(Road(alongX: false, center: c, half: half, from: r.z0, to: r.z1, major: false))
            split(Rect(r.x0, r.z0, c - half, r.z1), &streets)
            split(Rect(c + half, r.z0, r.x1, r.z1), &streets)
        } else {
            streets.append(Road(alongX: true, center: c, half: half, from: r.x0, to: r.x1, major: false))
            split(Rect(r.x0, r.z0, r.x1, c - half), &streets)
            split(Rect(r.x0, c + half, r.x1, r.z1), &streets)
        }
    }

    // MARK: Helpers shared with the landmarks

    func add(_ prop: Prop, _ instance: Instance) { props[prop, default: []].append(instance) }

    func mass(_ r: Rect, _ h: Float) { masses.append((r, h)) }

    func light(_ x: Float, _ z: Float, _ radius: Float, _ color: P3) { glows.append(Glow(x: x, z: z, radius: radius, color: color)) }

    func tree(_ x: Float, _ z: Float, y: Float = 0.14, size: Float = 1, bloom: Float = 0.07) {
        var color = hex(random.pick(Paint.leaves)) * random.range(0.86, 1.12)
        if random.chance(bloom) { color = hex(random.pick([0xE7B92E, 0xD986B8, 0x8E6BB8, 0xE7B92E, 0xC94B5B, 0xE8E2D8])) }
        let kind = random.weighted([(Prop.roundTree, 5), (.wideTree, 3), (.tallTree, 2)] as [(Prop, Float)])
        add(kind, Instance(x, y, z, yaw: random.range(0, tau), tint: color, scale: size * random.range(0.75, 1.2)))
    }

    func palm(_ x: Float, _ z: Float, y: Float = 0.14, size: Float = 1) {
        add(.palm, Instance(x, y, z, yaw: random.range(0, tau), tint: hex(0x5F8A3E), scale: size * random.range(0.9, 1.1)))
    }

    func grove(_ r: Rect, _ density: Float, size: Float = 1, bloom: Float = 0.07, keep: (Float, Float) -> Bool = { _, _ in true }) {
        for _ in 0..<Int(r.w * r.d * density) {
            let x = random.range(r.x0, r.x1)
            let z = random.range(r.z0, r.z1)
            if keep(x, z) { tree(x, z, size: size, bloom: bloom) }
        }
    }

    func plaza(_ r: Rect, _ people: Int, still: Bool = false, y: Float = 0.16) { plazas.append(Plaza(area: r, y: y, people: people, still: still)) }

    /// Raised curb with its paving.
    func pavement(_ r: Rect, _ skin: Skin = Skin(.paving), color: P3 = Paint.sidewalk) {
        b.box(r.cx, 0, r.cz, r.w, 0.14, r.d, hex(0x9E998F), top: color, roof: skin)
    }

    // MARK: Street furniture

    /// Centre and half width of every road that crosses this one.
    private func crossings(_ road: Road) -> [(Float, Float)] {
        roads.filter { $0.alongX != road.alongX && $0.center > road.from - 1 && $0.center < road.to + 1 && road.center > $0.from - 1 && road.center < $0.to + 1 }.map { ($0.center, $0.half) }
    }

    func street(_ road: Road, _ crossings: [(Float, Float)]) {
        let white = hex(0xD8D6CF)
        let yellow = hex(0xD9A93A)
        func strip(_ a: Float, _ z: Float, _ c: Float, _ w: Float, _ color: P3) {
            let r = road.alongX ? Rect(a, z - w / 2, c, z + w / 2) : Rect(z - w / 2, a, z + w / 2, c)
            b.slab(r, 0.02, color)
        }
        let gaps = crossings.map { ($0.0 - $0.1 - 1.7, $0.0 + $0.1 + 1.7) }
        for part in cutInterval(road.from, road.to, gaps) where part.1 - part.0 > 3 {
            if road.major {
                if road.half >= 7 {
                    let r = Rect(part.0 + 0.6, road.center - 0.8, part.1 - 0.6, road.center + 0.8)
                    b.box(r.cx, 0, r.cz, r.w, 0.16, r.d, hex(0xA39E94), top: hex(0x9A4536))
                    for x in stride(from: r.x0 + 2, to: r.x1 - 1, by: 6.5) {
                        for yaw in [0, .pi] as [Float] { add(.lamp, Instance(x, 0.16, road.center, yaw: yaw, scale: 1.25)) }
                        light(x, road.center - 4.4, 6, P3(1, 0.86, 0.66) * 0.72)
                        light(x, road.center + 4.4, 6, P3(1, 0.86, 0.66) * 0.72)
                    }
                } else {
                    strip(part.0, road.center - 0.12, part.1, 0.07, yellow)
                    strip(part.0, road.center + 0.12, part.1, 0.07, yellow)
                }
                let lanes = max(1, Int((road.half - 0.8) / 1.12))
                if lanes > 1 {
                    for k in 1..<lanes {
                        for a in stride(from: part.0 + 0.6, to: part.1 - 0.8, by: 2.4) {
                            let off = (road.half >= 7 ? 0.8 : 0.3) + Float(k) * 1.12
                            strip(a, road.center + off, a + 1, 0.07, white)
                            strip(a, road.center - off, a + 1, 0.07, white)
                        }
                    }
                }
            } else if part.1 - part.0 > 6 {
                for a in stride(from: part.0 + 0.5, to: part.1 - 0.8, by: 2.2) { strip(a, road.center, a + 0.9, 0.06, white) }
            }
        }
        for (c, h) in crossings where road.major || h > 2 {
            for side in [-1, 1] as [Float] {
                let a = c + side * (h + 0.75)
                if a < road.from + 0.5 || a > road.to - 0.5 { continue }
                for q in stride(from: road.center - road.half + 0.35, to: road.center + road.half - 0.2, by: 0.5) {
                    strip(a - 0.42, q, a + 0.42, 0.24, white)
                }
                if road.major && h > 2 {
                    let edge = road.center + side * (road.half + 0.45)
                    let yaw: Float = road.alongX ? 0 : .pi / 2
                    let p = road.alongX ? P2(a, edge) : P2(edge, a)
                    add(.signal, Instance(p.x, 0.14, p.y, yaw: yaw, extra: P4(road.alongX ? 1 : 0, c + road.center, 0, 0)))
                }
            }
        }
        if road.half < 7 {
            along(road, crossings, road.major ? 8.5 : 11) { p, q, yaw in
                add(.lamp, Instance(p.x, 0.14, p.y, yaw: yaw, scale: road.major ? 1.1 : 0.9))
                let color = road.major ? P3(1, 0.74, 0.42) : P3(1, 0.62, 0.28)
                light(q.x, q.y, road.major ? 7.5 : 6, color * (road.major ? 0.8 : 0.62))
            }
        }
        sidewalks(road)
    }

    /// Visits both sides of a street in turns, `step` units apart: the edge, a point over the road and the way across it.
    func along(_ road: Road, _ crossings: [(Float, Float)], _ step: Float, _ each: (P2, P2, Float) -> Void) {
        var flip = false
        for a in stride(from: road.from + 3, to: road.to - 2, by: step) {
            if crossings.contains(where: { abs($0.0 - a) < $0.1 + 0.8 }) { continue }
            flip.toggle()
            let side: Float = flip ? 1 : -1
            let edge = road.center + side * (road.half + 0.35)
            let p = road.alongX ? P2(a, edge) : P2(edge, a)
            let q = road.alongX ? P2(a, edge - side * 1.4) : P2(edge - side * 1.4, a)
            if City.landmarks.contains(where: { $0.grown(-1).contains(p.x, p.y) }) { continue }
            each(p, q, road.alongX ? (side > 0 ? 0 : .pi) : (side > 0 ? .pi / 2 : -.pi / 2))
        }
    }

    /// Lets people walk along both sides of an avenue.
    func sidewalks(_ road: Road) {
        guard road.major && road.half < 8 else { return }
        for side in [-1, 1] as [Float] {
            let edge = road.center + side * (road.half + 0.7)
            let a = road.alongX ? P3(road.from, 0.14, edge) : P3(edge, 0.14, road.from)
            let c = road.alongX ? P3(road.to, 0.14, edge) : P3(edge, 0.14, road.to)
            walks.append((a, c))
        }
    }

    // MARK: Blocks

    func fill(_ block: Rect, _ zone: District, _ far: Bool) {
        let alongPaulista = zone == .paulista && min(abs(block.z0 - 7), abs(block.z1 + 7)) < 1
        pavement(block, Skin(alongPaulista ? .paulista : .paving))
        if block.short < 5.5 {
            if !far { grove(block.grown(-1), 0.09, bloom: 0.2) }
            return
        }
        if zone == .butanta || (zone == .morumbi && random.chance(0.35)) || (!far && random.chance(0.035)) {
            park(block)
            return
        }
        let inner = block.grown(alongPaulista ? -1.5 : -0.95)
        b.slab(inner, 0.17, hex(zone == .europa || zone == .jardins ? 0x8C9A62 : 0xA09A8E), Skin(zone == .europa ? .grass : .paving))
        if !far { sidewalkTrees(block, zone) }
        lots(inner, City.lot(zone)) { lot in
            let (kind, height) = rise(lot, zone)
            build(kind, lot, height, far)
        }
    }

    func sidewalkTrees(_ r: Rect, _ zone: District) {
        var gap: Float = 6
        switch zone {
        case .europa: gap = 2.6
        case .jardins: gap = 3.2
        case .center, .bras, .outskirts: gap = 9
        case .madalena, .morumbi: gap = 4.5
        default: gap = 6
        }
        for z in [r.z0 + 0.45, r.z1 - 0.45] {
            var x = r.x0 + random.range(1, gap)
            while x < r.x1 - 1 {
                tree(x, z, size: 0.72)
                x += random.range(gap * 0.7, gap * 1.5)
            }
        }
        for x in [r.x0 + 0.45, r.x1 - 0.45] {
            var z = r.z0 + random.range(1, gap)
            while z < r.z1 - 1 {
                tree(x, z, size: 0.72)
                z += random.range(gap * 0.7, gap * 1.5)
            }
        }
    }

    func park(_ r: Rect) {
        b.slab(r.grown(-0.7), 0.17, Paint.grass, Skin(.grass))
        b.slab(Rect(r.x0, r.cz - 0.5, r.x1, r.cz + 0.5), 0.18, hex(0xC7B998), Skin(.paving))
        b.slab(Rect(r.cx - 0.5, r.z0, r.cx + 0.5, r.z1), 0.185, hex(0xC7B998), Skin(.paving))
        b.cylinder(r.cx, 0.14, r.cz, 2, 2, 0.08, hex(0xC7B998), n: 20, roof: Skin(.paving))
        grove(r.grown(-1.2), 0.09, size: 1.1, bloom: 0.16) { x, z in abs(x - r.cx) > 1 && abs(z - r.cz) > 1 }
        plaza(r.grown(-1), 6)
        light(r.cx, r.cz, 7, P3(1, 0.8, 0.5) * 0.7)
    }

    /// Usual side of a lot.
    static func lot(_ zone: District) -> Float {
        switch zone {
        case .paulista: 9.5
        case .faria: 11
        case .center: 6.8
        case .madalena, .ipiranga: 5
        case .europa: 7
        case .bras: 9
        default: 7.5
        }
    }

    /// Cuts a block into lots about `size` across.
    func lots(_ r: Rect, _ size: Float, _ each: (Rect) -> Void) {
        let long = max(r.w, r.d)
        if long > size * 1.5 && r.short > 2.5 {
            let t = random.range(0.38, 0.62)
            if r.w > r.d {
                let c = mix(r.x0, r.x1, t)
                lots(Rect(r.x0, r.z0, c, r.z1), size, each)
                lots(Rect(c, r.z0, r.x1, r.z1), size, each)
            } else {
                let c = mix(r.z0, r.z1, t)
                lots(Rect(r.x0, r.z0, r.x1, c), size, each)
                lots(Rect(r.x0, c, r.x1, r.z1), size, each)
            }
        } else if r.short >= 1.8 {
            each(r)
        }
    }

    enum Kind { case home, office, glass, old, house, shop, shed, brick, crane, parking }

    /// What stands on a lot and how tall it is.
    func rise(_ r: Rect, _ zone: District) -> (Kind, Float) {
        var kinds: [(Kind, Float)]
        var h: (Float, Float)
        switch zone {
        case .center:
            kinds = [(.old, 6), (.office, 3), (.home, 3), (.shop, 1.2), (.glass, 0.4), (.parking, 0.3)]
            h = (7, 19)
        case .paulista:
            kinds = [(.office, 5), (.glass, 4), (.home, 3), (.shop, 0.3), (.crane, 0.15)]
            h = (12, 26)
        case .jardins:
            kinds = [(.home, 8), (.house, 1), (.shop, 1), (.office, 0.8)]
            h = (9, 19)
        case .europa:
            kinds = [(.house, 9), (.home, 0.35)]
            h = (7, 12)
        case .faria:
            kinds = [(.glass, 7), (.office, 1.5), (.home, 2), (.crane, 0.5), (.shop, 0.7)]
            h = (12, 28)
        case .madalena:
            kinds = [(.house, 7), (.shop, 2), (.home, 2), (.crane, 0.15)]
            h = (7, 16)
        case .pompeia:
            kinds = [(.home, 5), (.house, 3), (.shop, 1.4), (.shed, 1), (.crane, 0.2)]
            h = (9, 19)
        case .liberdade:
            kinds = [(.home, 5), (.old, 2), (.shop, 2.4), (.house, 1.2), (.office, 1)]
            h = (7, 16)
        case .ipiranga:
            kinds = [(.house, 6), (.home, 2.4), (.shop, 1.5), (.shed, 1.5), (.crane, 0.2)]
            h = (8, 17)
        case .bras:
            kinds = [(.shop, 5), (.shed, 4), (.home, 1.6), (.old, 1), (.parking, 0.4)]
            h = (6, 15)
        case .morumbi, .butanta:
            kinds = [(.home, 5), (.house, 3), (.glass, 0.8)]
            h = (10, 20)
        case .outskirts:
            kinds = [(.house, 4), (.home, 4), (.shop, 2), (.shed, 1), (.brick, 1.5)]
            h = (6, 15)
        }
        let limit = City.clearance(r)
        if limit < 6.5 { kinds = [(.house, 5), (.shop, 3), (.old, 2)] }
        h = (min(h.0, max(3, limit * 0.7)), min(h.1, max(4, limit)))
        if r.short < 3.4 { kinds = kinds.filter { $0.0 == .house || $0.0 == .shop || $0.0 == .old || $0.0 == .home } }
        if kinds.isEmpty { kinds = [(.house, 1)] }
        let kind = random.weighted(kinds)
        return (kind, mix(h.0, h.1, powf(random.unit(), 1.5)))
    }

    func build(_ kind: Kind, _ r: Rect, _ h: Float, _ far: Bool = false) {
        let seed = random.byte()
        switch kind {
        case .home: home(r, h, seed, far)
        case .office, .glass: office(r, h, seed, kind == .glass, far)
        case .old: old(r, h * 0.85, seed)
        case .house: houses(r, seed, far)
        case .shop: shop(r, seed)
        case .shed: shed(r, seed)
        case .brick: brickHomes(r, 3)
        case .crane: crane(r, h)
        case .parking: parking(r)
        }
    }

    // MARK: Building types

    private func rooftop(_ r: Rect, _ y: Float, _ color: P3, _ far: Bool, pad: Bool = false) {
        let grey = hex(random.pick(Paint.slabs))
        let rim = color * 0.92
        b.box(r.cx, y, r.z1 - 0.08, r.w, 0.28, 0.16, rim)
        b.box(r.cx, y, r.z0 + 0.08, r.w, 0.28, 0.16, rim)
        b.box(r.x1 - 0.08, y, r.cz, 0.16, 0.28, r.d - 0.32, rim)
        b.box(r.x0 + 0.08, y, r.cz, 0.16, 0.28, r.d - 0.32, rim)
        if r.short < 1.8 || far { return }
        if pad && r.short > 3.6 {
            b.cylinder(r.cx, y, r.cz, 1.5, 1.5, 0.5, hex(0x8D8F8E), n: 20, top: hex(0x5C6A66))
            b.cylinder(r.cx, y + 0.5, r.cz, 1.25, 1.25, 0.02, hex(0xE4C23A), n: 20, top: hex(0xE4C23A))
            b.cylinder(r.cx, y + 0.52, r.cz, 1.12, 1.12, 0.02, hex(0x5C6A66), n: 20, top: hex(0x5C6A66))
            for x in [-0.36, 0.36] as [Float] { b.slab(Rect(r.cx + x - 0.1, r.cz - 0.55, r.cx + x + 0.1, r.cz + 0.55), y + 0.56, hex(0xF0EEE6)) }
            b.slab(Rect(r.cx - 0.3, r.cz - 0.09, r.cx + 0.3, r.cz + 0.09), y + 0.56, hex(0xF0EEE6))
            helipads.append(P3(r.cx, y + 0.56, r.cz))
            return
        }
        let cx = r.cx + random.range(-0.15, 0.15) * r.w
        let cz = r.cz + random.range(-0.15, 0.15) * r.d
        let w = r.w * random.range(0.32, 0.48)
        let d = r.d * random.range(0.32, 0.48)
        let k = random.range(0.7, 1.5)
        b.box(cx, y, cz, w, k, d, color * 0.95, top: grey)
        if random.chance(0.5) {
            b.cylinder(cx + w * 0.18, y + k, cz, 0.42, 0.42, 0.62, hex(random.pick([0x4C7FB0, 0xD8D5CC, 0xD8D5CC, 0xA9B7BE])), n: 12)
        } else {
            b.box(cx, y + k, cz, w * 0.55, 0.55, d * 0.6, grey)
        }
        for _ in 0..<random.int(1, 4) {
            let x = random.range(r.x0 + 0.5, r.x1 - 0.5)
            let z = random.range(r.z0 + 0.5, r.z1 - 0.5)
            b.box(x, y, z, 0.42, 0.34, 0.42, hex(0xCFCFCB))
        }
        if random.chance(0.35) {
            let top = P3(cx, y + k + random.range(1.6, 3.6), cz)
            b.beam(P3(cx, y + k, cz), top, 0.09, hex(0xC2503F))
            if top.y > 19 { b.box(top.x, top.y, top.z, 0.22, 0.22, 0.22, hex(0xFF2A1A), Skin(.beacon)) }
        }
    }

    private func home(_ lot: Rect, _ h: Float, _ seed: UInt8, _ far: Bool) {
        let color = hex(random.pick(random.chance(0.45) ? Paint.concrete : Paint.tiles)) * random.range(0.93, 1.05)
        let accent = hex(random.pick(Paint.tiles)) * 0.85
        var r = lot.grown(-min(0.9, lot.short * 0.14))
        if r.w > r.d * 1.7 { r = Rect(r.x0, r.z0, r.x0 + r.d * 1.6, r.z1) } else if r.d > r.w * 1.7 { r = Rect(r.x0, r.z0, r.x1, r.z0 + r.w * 1.6) }
        mass(r, h)
        let balcony = random.chance(0.45)
        let side = Skin(.punched, random.range(0.8, 1.15), 0.62, seed: seed)
        let front = balcony ? Skin(.balcony, random.range(1.4, 2.1), 0.62, seed: seed) : side
        let turned = random.chance(0.5)
        let y: Float = 1.3
        b.box(r.cx, 0.17, r.cz, r.w * 0.94, y, r.d * 0.94, color * 0.8, Skin(.shop, 1.4, 1.3, seed: seed))
        b.box(r.cx, y, r.cz, r.w, h - y, r.d, color, turned ? front : side, front: turned ? side : front, top: hex(random.pick(Paint.slabs)))
        if !far && r.short > 2.6 {
            let style = random.int(0, 3)
            if style == 0 {
                b.box(r.cx, y, r.cz, r.w * 0.24, h - y + 0.5, r.d + 0.22, accent)
            } else if style == 1 {
                b.box(r.cx, y, r.cz, r.w + 0.22, h - y + 0.4, r.d * 0.24, accent)
            } else if style == 2 && balcony {
                let n = Int((h - y) / 0.62)
                for k in stride(from: 1, to: n, by: 1) {
                    let yy = y + Float(k) * (h - y) / Float(n)
                    if turned { b.box(r.x1 + 0.2, yy, r.cz, 0.5, 0.24, r.d * 0.62, accent) } else { b.box(r.cx, yy, r.z1 + 0.2, r.w * 0.62, 0.24, 0.5, accent) }
                }
            }
        }
        rooftop(r, h, color, far)
        if !far && lot.short > 5 {
            for p in [P2(lot.x0 + 0.5, lot.z1 - 0.5), P2(lot.x1 - 0.5, lot.z0 + 0.5)] where random.chance(0.6) { tree(p.x, p.y, size: 0.7) }
            if random.chance(0.3) && lot.w - r.w > 1.6 {
                b.slab(Rect(r.x1 + 0.2, lot.cz - 1.1, lot.x1 - 0.15, lot.cz + 1.1), 0.2, hex(0x4FB3C9), Skin(.pool))
            }
        }
    }

    private func office(_ lot: Rect, _ h: Float, _ seed: UInt8, _ glass: Bool, _ far: Bool) {
        let r = lot.grown(-min(0.8, lot.short * 0.1))
        let color = hex(random.pick(glass ? Paint.frames : Paint.concrete))
        let kind: Style = glass ? .curtain : random.pick([.ribbon, .ribbon, .fins, .punched, .brise])
        let skin = Skin(kind, glass ? random.pick([0.55, 0.75, 1.1]) : 0.8, glass ? 0.7 : 0.66, seed: seed)
        mass(r, h)
        b.box(r.cx, 0.17, r.cz, r.w, 1.7, r.d, color * 0.75, Skin(.curtain, 1.2, 1.7, seed: seed), top: hex(0xA7A39B))
        let form = random.int(0, 4)
        var top = r.grown(-0.25)
        if form == 0 && h > 12 {
            let cut = h * random.range(0.6, 0.8)
            b.box(top.cx, 1.87, top.cz, top.w, cut - 1.87, top.d, color, skin, top: hex(0x9B968C))
            top = Rect(top.x0, top.z0, top.x1 - top.w * 0.24, top.z1 - top.d * 0.2)
            b.box(top.cx, cut, top.cz, top.w, h - cut, top.d, color, skin, top: hex(0x9B968C))
        } else if form == 1 && glass && r.short > 4 {
            let e = min(1.2, r.short * 0.2)
            let pts = [
                P2(top.x0 + e, top.z1), P2(top.x1 - e, top.z1), P2(top.x1, top.z1 - e), P2(top.x1, top.z0 + e),
                P2(top.x1 - e, top.z0), P2(top.x0 + e, top.z0), P2(top.x0, top.z0 + e), P2(top.x0, top.z1 - e),
            ]
            b.prism(pts, 1.87, h, color, skin, top: hex(0x9B968C))
            top = top.grown(-e * 0.6)
        } else if form == 2 && !glass {
            b.box(top.cx, 1.87, top.cz, top.w, h - 1.87, top.d, color, Skin(.concrete), front: skin, top: hex(0x9B968C))
        } else {
            b.box(top.cx, 1.87, top.cz, top.w, h - 1.87, top.d, color, skin, top: hex(0x9B968C))
        }
        if glass && !far && random.chance(0.5) {
            b.box(top.x1 - 0.5, 1.87, top.cz, 1.06, h - 1.2, top.d * 0.3, hex(random.pick([0xD9D5CB, 0x8D3B2E, 0x23323B])))
        }
        rooftop(top, h, color, far, pad: h > 15 && random.chance(0.45))
    }

    private func old(_ lot: Rect, _ h: Float, _ seed: UInt8) {
        let color = hex(random.pick(Paint.old)) * random.range(0.92, 1.06)
        let r = lot.grown(-0.12)
        mass(r, h)
        let skin = Skin(.punched, random.range(0.62, 0.85), 0.6, seed: seed)
        b.box(r.cx, 0.17, r.cz, r.w, 1.5, r.d, color * 0.82, Skin(random.chance(0.5) ? .shop : .shutter, 1.3, 1.5, seed: seed))
        let blank = random.chance(0.22)
        let a = h * (random.chance(0.5) && h > 9 ? random.range(0.66, 0.82) : 1)
        let mural = random.chance(0.16)
        b.box(r.cx, 1.67, r.cz, r.w, a - 1.67, r.d, color, blank ? (mural ? Skin(.mural, 99, 99, seed: seed) : Skin(.concrete)) : skin, front: skin, top: hex(random.pick(Paint.slabs)))
        b.box(r.cx, a, r.cz, r.w + 0.2, 0.16, r.d + 0.2, color * 1.08, under: true)
        var top = r
        if a < h && r.short > 3 {
            top = r.grown(-r.short * 0.13)
            b.box(top.cx, a + 0.16, top.cz, top.w, (h - a) * 0.55, top.d, color, skin)
            let y = a + 0.16 + (h - a) * 0.55
            top = top.grown(-r.short * 0.1)
            b.box(top.cx, y, top.cz, top.w, h - y, top.d, color, skin, top: hex(random.pick(Paint.slabs)))
        }
        rooftop(top, a < h && r.short > 3 ? h : a + 0.16, color, false)
    }

    private func houses(_ lot: Rect, _ seed: UInt8, _ far: Bool) {
        let alongX = lot.w > lot.d
        let run = alongX ? lot.w : lot.d
        let europe = City.district(lot.cx, lot.cz) == .europa
        let n = europe ? 1 : max(1, Int((run / 2.6).rounded()))
        for k in 0..<n {
            let a = Float(k) / Float(n)
            let c = Float(k + 1) / Float(n)
            let cell = alongX ? Rect(mix(lot.x0, lot.x1, a), lot.z0, mix(lot.x0, lot.x1, c), lot.z1) : Rect(lot.x0, mix(lot.z0, lot.z1, a), lot.x1, mix(lot.z0, lot.z1, c))
            let r = cell.grown(europe ? -min(1.3, cell.short * 0.2) : -0.1)
            if r.short < 0.8 { continue }
            let depth = min(r.d, r.w * 1.7)
            let body = alongX ? Rect(r.x0, r.z1 - depth, r.x1, r.z1) : r
            let h = random.range(1.3, 2.1)
            let color = hex(random.pick(Paint.houses)) * random.range(0.92, 1.04)
            let skin = Skin(.punched, 0.75, 0.7, seed: seed &+ UInt8(k))
            b.box(body.cx, 0.17, body.cz, body.w, h, body.d, color, skin, top: hex(0xA7A39B))
            mass(body, h)
            let tile = hex(random.pick(Paint.roofs)) * random.range(0.9, 1.1)
            if random.chance(0.84) {
                let turned = body.d > body.w
                let rise = body.short * 0.27
                b.gable(body.cx, 0.17 + h, body.cz, body.w + 0.24, rise, body.d + 0.24, tile, Skin(.tile), ends: color, hip: random.chance(0.45) ? body.short * 0.42 : 0, turned: turned)
            } else if !far {
                b.cylinder(body.cx, 0.17 + h, body.cz, 0.36, 0.36, 0.5, hex(0x3F78B0), n: 10)
            }
            if europe && !far {
                grove(cell.grown(-0.4), 0.11, size: 0.95) { x, z in !r.grown(0.3).contains(x, z) }
                if random.chance(0.6) && cell.d - r.d > 1.8 { b.slab(Rect(r.x0, r.z1 + 0.3, r.x0 + r.w * 0.55, cell.z1 - 0.3), 0.2, hex(0x4FB3C9), Skin(.pool)) }
            }
        }
    }

    private func shop(_ lot: Rect, _ seed: UInt8) {
        let r = lot.grown(-0.08)
        let color = hex(random.pick(Paint.houses + Paint.concrete)) * random.range(0.88, 1)
        let front = Skin(random.chance(0.45) ? .shutter : .shop, 1.5, 1.4, seed: seed)
        let floors = random.int(0, 2)
        b.box(r.cx, 0.17, r.cz, r.w, 1.4, r.d, color, front, top: hex(random.pick(Paint.slabs)))
        if floors > 0 { b.box(r.cx, 1.57, r.cz, r.w, 0.7 * Float(floors), r.d, color, Skin(.punched, 0.9, 0.7, seed: seed), top: hex(random.pick(Paint.slabs))) }
        let y = 1.57 + 0.7 * Float(floors)
        mass(r, y)
        if random.chance(0.3) {
            b.gable(r.cx, y, r.cz, r.w, r.short * 0.16, r.d, hex(random.pick(Paint.sheds)), Skin(.shed), ends: color, turned: r.d > r.w)
        } else {
            rooftop(r, y, color, false)
        }
    }

    private func shed(_ lot: Rect, _ seed: UInt8) {
        let r = lot.grown(-0.25)
        let color = hex(random.pick([0xC9C2B4, 0xB4633F, 0xD8D2C6, 0xA8624A, 0xBDB6AA]))
        let h = random.range(1.9, 2.9)
        let brick = color.x > color.z * 1.6
        b.box(r.cx, 0.17, r.cz, r.w, h, r.d, color, Skin(brick ? .brick : .shutter, brick ? 1 : 1.8, brick ? 1 : h, seed: seed))
        mass(r, h)
        let roof = hex(random.pick(Paint.sheds))
        let along = r.w > r.d
        let n = max(1, Int((max(r.w, r.d) / 2.4).rounded()))
        if random.chance(0.5) {
            for k in 0..<n {
                let a = Float(k) / Float(n)
                let c = Float(k + 1) / Float(n)
                if along {
                    let (x0, x1) = (mix(r.x0, r.x1, a), mix(r.x0, r.x1, c))
                    b.taper(Rect(x0, r.z0, x1, r.z1), Rect(x0, r.z0, x0 + 0.02, r.z1), 0.17 + h, 1.17 + h, roof, Skin(.shed), faces: [Skin(), Skin(.shed), Skin(), Skin(.glassroof, 0.6, 1)])
                } else {
                    let (z0, z1) = (mix(r.z0, r.z1, a), mix(r.z0, r.z1, c))
                    b.taper(Rect(r.x0, z0, r.x1, z1), Rect(r.x0, z0, r.x1, z0 + 0.02), 0.17 + h, 1.17 + h, roof, Skin(.shed), faces: [Skin(.shed), Skin(), Skin(.glassroof, 0.6, 1), Skin()])
                }
            }
        } else {
            b.at(r.cx, 0.17 + h, r.cz, yaw: along ? 0 : .pi / 2) { b.vault(0, 0, 0, max(r.w, r.d), r.short * 0.2, r.short, roof, Skin(.shed), ends: color) }
        }
        if random.chance(0.14) { b.cylinder(r.x0 + 0.9, 0.17, r.z0 + 0.9, 0.55, 0.36, random.range(8, 12), hex(0xB4633F), Skin(.brick, 1, 1), n: 12, top: hex(0x3A2C26)) }
    }

    /// Exposed-brick houses stacked over a shared footprint.
    func brickHomes(_ lot: Rect, _ tallest: Int) {
        let cols = max(1, Int(lot.w / 1.9))
        let rows = max(1, Int(lot.d / 1.9))
        for i in 0..<cols {
            for j in 0..<rows {
                if random.chance(0.06) { continue }
                let x = mix(lot.x0, lot.x1, (Float(i) + 0.5) / Float(cols)) + random.range(-0.16, 0.16)
                let z = mix(lot.z0, lot.z1, (Float(j) + 0.5) / Float(rows)) + random.range(-0.16, 0.16)
                var y: Float = 0.1
                var w = random.range(1.6, 2.1)
                var d = random.range(1.6, 2.1)
                let floors = random.int(1, tallest)
                for _ in 0..<floors {
                    let painted = random.chance(0.24)
                    let color = hex(random.pick(painted ? Paint.houses : Paint.bricks)) * random.range(0.88, 1.08)
                    let h = random.range(0.68, 0.82)
                    b.box(x + random.range(-0.1, 0.1), y, z + random.range(-0.1, 0.1), w, h, d, color, Skin(painted ? .punched : .brickhome, 0.95, 0.8, seed: random.byte()), top: hex(0x9E988C))
                    b.box(x, y + h - 0.05, z, w + 0.14, 0.09, d + 0.14, hex(0xA8A296), under: true)
                    y += h + 0.04
                    w *= random.range(0.86, 1.02)
                    d *= random.range(0.86, 1.02)
                }
                mass(Rect(x - 1, z - 1, x + 1, z + 1), y)
                let roof = random.unit()
                if roof < 0.42 {
                    b.cylinder(x + 0.3, y, z - 0.25, 0.34, 0.38, 0.42, hex(0x2F6FB5), n: 10, top: hex(0x3E80C6))
                } else if roof < 0.72 {
                    b.taper(Rect(x - w / 2, z - d / 2, x + w / 2, z + d / 2), Rect(x - w / 2, z - d / 2, x + w / 2, z - d / 2 + 0.02), y, y + 0.3, hex(random.pick(Paint.sheds)), Skin(.shed))
                } else {
                    for q in [P2(-0.6, -0.6), P2(0.6, -0.6), P2(0.6, 0.6), P2(-0.6, 0.6)] { b.beam(P3(x + q.x, y, z + q.y), P3(x + q.x, y + 0.42, z + q.y), 0.07, hex(0x8A8278)) }
                }
            }
        }
    }

    private func crane(_ lot: Rect, _ h: Float) {
        let r = lot.grown(-0.9)
        let floors = max(4, Int(h * 0.6 / 0.7))
        let grey = hex(0xAFA99D)
        for k in 0..<floors {
            let y = 0.17 + Float(k) * 0.7
            b.box(r.cx, y + 0.56, r.cz, r.w, 0.14, r.d, grey, under: true)
            for p in [P2(r.x0 + 0.3, r.z0 + 0.3), P2(r.x1 - 0.3, r.z0 + 0.3), P2(r.x1 - 0.3, r.z1 - 0.3), P2(r.x0 + 0.3, r.z1 - 0.3), P2(r.cx, r.z1 - 0.3), P2(r.x1 - 0.3, r.cz)] {
                b.box(p.x, y, p.y, 0.24, 0.56, 0.24, grey * 0.9)
            }
        }
        let y = Float(floors) * 0.7
        b.box(r.cx, 0.17, r.cz, r.w * 0.3, y + 0.8, r.d * 0.3, grey * 0.95, Skin(.concrete))
        mass(r, y)
        let mast = y + 7
        let orange = hex(0xE2932B)
        b.lattice(r.x0 - 0.2, 0.17, r.z0 - 0.2, 0.28, 0.28, mast, Int(mast / 1.1), 0.09, [orange])
        b.at(r.x0 - 0.2, mast, r.z0 - 0.2, yaw: random.range(-0.5, 0.2)) {
            b.beam(P3(-3, 0.3, 0), P3(10, 0.3, 0), 0.26, orange)
            b.box(-2.8, -0.5, 0, 0.9, 0.9, 0.6, grey)
            b.beam(P3(0, 0, 0), P3(0, 1.8, 0), 0.2, orange)
            b.beam(P3(0, 1.8, 0), P3(8, 0.4, 0), 0.06, orange)
            b.beam(P3(0, 1.8, 0), P3(-2.6, 0.4, 0), 0.06, orange)
            b.beam(P3(7, 0.2, 0), P3(7, -4, 0), 0.05, hex(0x333333))
            b.box(0, 1.8, 0, 0.25, 0.25, 0.25, hex(0xFF2A1A), Skin(.beacon))
        }
    }

    private func parking(_ r: Rect) {
        b.slab(r, 0.19, hex(0x7E7C78), Skin(.asphalt))
        for x in stride(from: r.x0 + 0.7, to: r.x1 - 0.4, by: 0.82) {
            for z in [r.z0 + 0.9, r.z1 - 0.9] where random.chance(0.8) {
                add(.car, Instance(x, 0.19, z, yaw: .pi / 2, tint: hex(random.pick(Traffic.colors)), scale: 1))
            }
        }
    }
}

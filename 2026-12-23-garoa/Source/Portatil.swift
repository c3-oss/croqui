import Foundation
import simd

extension Cartridge {
    static let portatil = Cartridge(
        name: "portátil", note: "quatro tons de verde", lines: 160,
        colors: [0x0D2418, 0x2C5A34, 0x7EA04A, 0xD6E09A].map(hex),
        guise: Guise(
            grade: P4(1.25, 0.8, 0.3, 0.07), tint: P4(0.92, 1.05, 0.80, 0.03), ink: P4(0, 0, 0, 1), line: P4(0.5, 0, 0.9, 0.7), shade: P4(0, 0.9, 0.4, 0), display: P4(0.24, 0, 0.06, 0), pattern: P4(4, 0, 0, 0)),
        kit: Portatil.self,
        weather: { a in
            a.fog *= 0.75
            a.mist *= 0.2
        })
}

/// A town for a small screen: tiles of eight pixels, houses the size of a lot and sprites for everyone and every tree.
final class Portatil: Kit {
    override var coarse: Float { 2.6 }
    override var crowd: Float { 130 }

    private static let sign = Prop.own(0), blooms = Prop.own(1), tuft = Prop.own(2), picket = Prop.own(3), statue = Prop.own(4), alert = Prop.own(5), bird = Prop.own(6), girl = Prop.own(7), elder = Prop.own(8), critter = Prop.own(9), stone = Prop.own(10), pine = Prop.own(11), ball = Prop.own(12)
    override var extras: [Prop] { (0..<13).map(Prop.own) }

    private var watchers: [P3] = []
    private var herd: [(P3, Float)] = []

    // MARK: Pictures

    private enum Art: Int {
        case path, lawn, high, bloom, sea, scales, slates, siding, house, front, plain, store, shop, clinic, music, plaza, ledge
        case tree, pine, boy, girl, elder, bird, critter, sign, blooms, tuft, picket, statue, alert, stone, ball
    }

    /// The four tones, from dark to light.
    private static let tones = [0x181818, 0x545454, 0xA4A4A4, 0xFFFFFF]

    private static func tile(_ rows: [String]) -> Tile {
        Tile(rows.count, tones[3]) { t in for (y, row) in rows.enumerated() { for (x, c) in row.enumerated() { t.dot(x, y, hex(tones[Int(String(c))!])) } } }
    }

    override var tiles: [Tile] {
        let ink: [Character: Ink] = ["0": Ink(color: Self.tones[0]), "1": Ink(color: Self.tones[1]), "2": Ink(color: Self.tones[2]), "3": Ink(color: Self.tones[3])]
        func picture(_ frames: [[String]], wide: Int = 16) -> Tile { Tile(64) { t in for (f, rows) in frames.enumerated() { t.draw(rows, f % (64 / wide) * wide + (wide - rows[0].count) / 2, f / (64 / wide) * 32 + 32 - rows.count, ink) } } }
        func board(_ word: String, _ back: Int, _ letter: Int) -> Tile {
            Tile(32, Self.tones[back]) { t in
                t.frame(0, 0, 32, 32, Self.tones[0])
                t.write(word, word.count > 3 ? 1 : 4, 6, 2, 4, Self.tones[letter])
            }
        }
        /// Two floors of a tower with square windows.
        func windows(_ wall: Int, _ glass: Int, _ trim: Int) -> Tile {
            Tile(16, Self.tones[wall]) { t in
                t.box(0, 15, 16, 1, Self.tones[0])
                t.box(0, 14, 16, 1, Self.tones[trim])
                for x in [1, 9] {
                    t.box(x, 3, 6, 8, Self.tones[0])
                    t.pane(x + 1, 4, 4, 6, Self.tones[glass])
                    t.box(x + 1, 4, 2, 2, Self.tones[3])
                }
            }
        }
        let house = Tile(32, Self.tones[3]) { t in
            for y in stride(from: 3, to: 32, by: 4) { t.box(0, y, 32, 1, Self.tones[2]) }
            for x in [2, 22] { t.box(x, 7, 8, 11, Self.tones[0]); t.pane(x + 1, 8, 6, 9, Self.tones[1]); t.box(x + 1, 12, 6, 1, Self.tones[3]); t.box(x + 2, 9, 2, 2, Self.tones[3]) }
            t.box(12, 11, 8, 21, Self.tones[0])
            t.box(13, 12, 6, 20, Self.tones[1])
            t.box(17, 21, 1, 2, Self.tones[3])
            t.box(0, 30, 12, 2, Self.tones[1])
            t.box(20, 30, 12, 2, Self.tones[1])
        }
        let legs = [["..0110110..", "..000.000.."], ["...01110...", "...00000..."]]
        let boy = Tile.figure(["...00000...", "..0111110..", ".011111110.", ".000000000.", ".030333030.", ".033033033.", "..0333330..", "..0011100..", ".011131110.", ".031131130.", "..0111110.."], back: ["...00000...", "..0111110..", ".011111110.", ".011111110.", ".001111100.", ".000000000.", "..0000000..", "..0011100..", ".012222210.", ".032222230.", "..0222220.."], legs: legs, ink)
        let girl = Tile.figure(["...00000...", "..0222220..", ".022222220.", ".022333220.", "02030303020", "02033333020", "02203330220", ".000222000.", ".032222230.", "..0222220..", ".022222220."], back: ["...00000...", "..0222220..", ".022222220.", ".022222220.", "02222222220", "02222222220", "02222222220", ".002222200.", ".032222230.", "..0222220..", ".022222220."], legs: [["..0330330..", "..000.000.."], ["...03330...", "...00000..."]], ink)
        let elder = Tile.figure(["...00000...", "..0333330..", ".033333330.", ".033333330.", ".030333030.", ".033033033.", "..0222220..", ".003222300.", ".033323330.", ".033323330.", ".033323330."], back: ["...00000...", "..0333330..", ".033333330.", ".022222220.", ".022222220.", ".033333330.", "..0333330..", ".003333300.", ".033333330.", ".033333330.", ".033333330."], legs: legs, ink)
        let tree = picture([["....00000000....", "..001121121100..", ".01123112321110.", ".01233213332110.", "0112321121233110", "0111211211321110", "0121132133211210", "0112333123311110", "0111121112111110", "0011211111121100", ".00111121111100.", "..000111111000..", "....00000000....", ".....012210.....", ".....011210.....", "....01111210....", "....00000000...."]])
        let pine = picture([["......0000......", ".....012110.....", ".....013110.....", "....01231110....", "...0123211110...", "...0011111100...", "....01231110....", "...0123321110...", "..012332111110..", "..001111111100..", "...0123321110...", "..012333211110..", ".01233321111110.", ".00111111111100.", "...0000000000...", "......0210......", "......0110......", "......0000......"]])
        let items = [
            ["0000000000000", "0333333333330", "0300300303030", "0333333333330", "0303003003030", "0333333333330", "0000000000000", ".....010.....", ".....010.....", ".....000....."],
            ["..00....00..", ".0330..0330.", "032130032130", "033130033130", ".0330..0330.", "..00....00..", ".1..00..1...", ".1.0330.1.1.", "..032130.1..", "..033130....", "...0330.....", "....00......"],
            [".0...00...0.", "010.0110.010", "011001100110", "011101101110", ".0111111110.", ".0111111110.", "..01100110..", "..00....00.."],
            [".00..00..00.", "033003300330", "033003300330", "000000000000", "033003300330", "000000000000", "033003300330", "033003300330", "000000000000"],
            ["...0000...", "..033320..", ".03033020.", ".03333220.", "..032220..", ".00222200.", "0332222220", "0322112210", ".00211200.", "..021120..", ".00000000.", ".03333320.", ".03222210.", ".00000000."],
            [".000000000.", "03333333330", "03330003330", "03330003330", "03330003330", "03333333330", "03330003330", "03330003330", "03333333330", ".0000300000", "....030....", ".....0....."],
            ["...0000...", ".00322200.", ".03322210.", "0332222110", "0322221110", "0111111110", ".00000000."],
            ["...0000...", ".00111100.", ".01311110.", "0111001110", "0000330000", "0333003330", ".03333320.", ".00333200.", "...0000..."],
        ].map { picture([$0]) }
        let bird = picture([
            ["....................00......", "..................00110.....", "................0012210.....", "..000.........001122210.....", ".03110......00112221100000..", "0301110000001122211112213100", "0033311111112221111122333000", "..000111111111111111000000..", ".....000111111110000........", "........00000000............"],
            ["............................", "..000.......................", ".03110....00000000000000....", "0301110000111111112221100...", "003331111111111112233100000.", "..00011111222211111223331000", ".....001122222111000000000..", ".......00112222100..........", ".........001122210..........", "...........0000000.........."],
        ], wide: 32)
        let critter = picture([
            ["00.......00.", "010.....010.", "012000000210", ".0222222220.", ".0202222020.", ".0222002220.", "..02222220.0", ".022222220.0", ".02333322010", ".023333220..", "..00000000.."],
            ["............", "00.......00.", "010.....010.", "012000000210", ".0222222220.", ".0202222020.", ".0222002220.", ".022222220.0", ".02333322010", ".023333220..", "..00.00.00.."],
        ])
        return [
            Self.tile(["33333333", "33333333", "33332333", "33333333", "33333333", "33333333", "32333333", "33333333"]),
            Self.tile(["22222222", "22322222", "22222222", "22222222", "22222232", "22222222", "22222222", "22222222"]),
            Self.tile(["12212212", "01101101", "21121121", "22222222", "21221221", "10110110", "11211211", "22222222"]),
            Self.tile(["22022222", "20302222", "03130222", "20302202", "22022030", "22220313", "22222030", "22222202"]),
            Self.tile(["11111111", "11331111", "13113113", "11111331", "11111111", "31111133", "13113311", "11331111"]),
            Self.tile(["01111110", "12222221", "12222221", "11222211", "10111101", "22100122", "22211222", "22211222"]),
            Self.tile(["22222222", "22222222", "22222222", "11111111", "22222222", "22222222", "22222222", "00000000"]),
            Self.tile(["33333333", "33333333", "33333333", "22222222", "33333333", "33333333", "33333333", "22222222"]),
            house, windows(3, 1, 2), windows(2, 1, 3), windows(1, 3, 2),
            board("LOJA", 1, 3), board("SOS", 3, 0), board("SOM", 0, 3),
            Self.tile(["33333333", "32222222", "32222222", "32222222", "32222222", "32222222", "32222222", "32222222"]),
            Self.tile(["33333333", "22222222", "11111111", "10101010", "01010101", "11111111", "00000000", "00000000"]),
            tree, pine, boy, girl, elder, bird, critter,
        ] + items
    }

    override var covers: [Style: Cover] {
        var all = Kit.cover([.punched, .balcony, .brickhome, .arches, .shutter], Cover(Art.front.rawValue, 2, 1))
        for style in [.ribbon, .brise, .fins, .shop] as [Style] { all[style] = Cover(Art.plain.rawValue, 2, 1) }
        for style in [.curtain, .holes] as [Style] { all[style] = Cover(Art.store.rawValue, 2, 1) }
        for style in [.tile, .shed, .glassroof] as [Style] { all[style] = Cover(Art.slates.rawValue, 2) }
        all[.brick] = Cover(Art.siding.rawValue, 2, keep: 0.5)
        all[.asphalt] = Cover(Art.path.rawValue, 2)
        all[.paving] = Cover(Art.plaza.rawValue, 2)
        all[.paulista] = Cover(Art.plaza.rawValue, 2)
        all[.grass] = Cover(Art.lawn.rawValue, 2)
        all[.pitch] = Cover(Art.lawn.rawValue, 2)
        all[.water] = Cover(Art.sea.rawValue, 2.4)
        all[.pool] = Cover(Art.sea.rawValue, 2.4)
        return all
    }

    private func skin(_ art: Art, _ w: Float = 2, _ h: Float? = nil) -> Skin { .tile(art.rawValue, w, h) }
    private func tone(_ n: Int) -> P3 { hex(Self.tones[n]) }

    // MARK: Paths

    override func street(_ road: Road, _ crossings: [(Float, Float)]) {
        for part in cutInterval(road.from, road.to, crossings.map { ($0.0 - $0.1 - 0.3, $0.0 + $0.1 + 0.3) }) where part.1 - part.0 > 3 {
            for side in [-1, 1] as [Float] {
                let z = road.center + side * (road.half - 0.25)
                b.slab(road.alongX ? Rect(part.0, z - 0.16, part.1, z + 0.16) : Rect(z - 0.16, part.0, z + 0.16, part.1), 0.02, tone(road.major ? 1 : 2))
            }
            if road.major { for a in stride(from: part.0 + 1, to: part.1 - 2, by: 4) { b.slab(road.alongX ? Rect(a, road.center - 0.2, a + 2, road.center + 0.2) : Rect(road.center - 0.2, a, road.center + 0.2, a + 2), 0.02, tone(2)) } }
        }
        city.along(road, crossings, road.major ? 7 : 11) { p, q, yaw in
            switch city.random.unit() {
            case 0..<0.4:
                plant(.lamp, p.x, p.y, yaw: yaw)
                city.light(q.x, q.y, 6, P3(1, 1, 1) * 0.7)
            case 0.4..<0.6: plant(Self.sign, p.x, p.y, y: 0.14)
            case 0.6..<0.85: plant(Self.blooms, p.x, p.y, y: 0.14)
            default: plant(Self.stone, p.x, p.y, y: 0.14)
            }
        }
        city.sidewalks(road)
    }

    // MARK: Blocks

    override func block(_ r: Rect, _ zone: District, _ far: Bool) {
        b.box(r.cx, 0, r.cz, r.w, 0.5, r.d, white, skin(.ledge, 2, 0.5), roof: skin(.lawn))
        let y: Float = 0.5
        if r.short < 5.5 { return rows(r.grown(-1.3), y) }
        if far && city.random.chance(0.35) { return rows(r.grown(-1.3), y) }
        if zone == .butanta || city.random.chance(0.09) { return meadow(r.grown(-0.6), y) }
        if r.short > 14 && City.clearance(r) > 9 && city.random.chance(0.16) { return gym(r.grown(-1.4), y) }
        city.lots(r.grown(-0.5), max(8, City.lot(zone) * 1.2)) { lot in
            let (kind, height) = city.rise(lot, zone)
            let body = lot.grown(-0.7)
            if body.short < 3 { return rows(body, y) }
            switch kind {
            case .crane, .parking: meadow(lot.grown(-0.3), y)
            case .house, .brick, .shed: height > 8 && city.random.chance(0.4) ? tower(body, height, y) : house(body, y)
            case .shop: shop(body, y)
            case .old: city.random.chance(0.4) && height > 6 ? pagoda(body, height, y) : height > 6 ? tower(body, height, y) : shop(body, y)
            default: height > 6 ? tower(body, height, y) : house(body, y)
            }
        }
    }

    /// Trees in straight rows, as thick as a hedge.
    private func rows(_ r: Rect, _ y: Float) {
        let (nx, nz) = (max(0, Int(r.w / 2.9)), max(0, Int(r.d / 2.9)))
        for i in 0...nx { for j in 0...nz where city.random.chance(0.9) { plant((i + j) % 7 == 0 ? Self.pine : .roundTree, nx == 0 ? r.cx : mix(r.x0, r.x1, Float(i) / Float(nx)), nz == 0 ? r.cz : mix(r.z0, r.z1, Float(j) / Float(nz)), y: y) } }
    }

    private func house(_ lot: Rect, _ y: Float) {
        let turned = city.random.chance(0.5)
        let r = Rect(lot.cx - min(lot.w, 7) / 2, lot.cz - min(lot.d, 7) / 2, lot.cx + min(lot.w, 7) / 2, lot.cz + min(lot.d, 7) / 2).grown(-0.3)
        let h: Float = city.random.chance(0.35) ? 5 : 3
        let wall = skin(.house, 5.4, 3)
        b.box(r.cx, y, r.cz, r.w, 3, r.d, white, wall, open: true)
        if h > 3 { b.box(r.cx, y + 3, r.cz, r.w, 2, r.d, white, skin(.front, 4, 2)) }
        if city.random.chance(0.75) {
            b.gable(r.cx, y + h, r.cz, r.w + 1, r.short * 0.42, r.d + 1, city.random.chance(0.5) ? tone(3) : tone(2), skin(.scales), ends: tone(3), turned: turned)
            b.box(r.cx + r.w * 0.25, y + h, r.cz - r.d * 0.2, 0.8, r.short * 0.42 + 0.7, 0.8, tone(2), top: tone(0))
        } else {
            b.box(r.cx, y + h, r.cz, r.w + 0.6, 0.6, r.d + 0.6, tone(1), roof: skin(.slates), under: true)
            b.box(r.cx, y + h + 0.6, r.cz, r.w * 0.5, 0.7, r.d * 0.5, tone(3), top: tone(2))
        }
        plant(Self.blooms, r.x1 + 0.7, r.z1 - 0.8, y: y)
        if city.random.chance(0.6) { plant(Self.sign, r.x0 + 1, r.z1 + 0.9, y: y) }
        city.mass(r, h)
    }

    private func shop(_ lot: Rect, _ y: Float) {
        let r = lot.grown(-0.2)
        let art = city.random.pick([Art.shop, .shop, .clinic, .music])
        b.box(r.cx, y, r.cz, r.w, 3.4, r.d, white, skin(.house, 5.4, 3.4), open: true)
        b.box(r.cx, y + 3.4, r.cz, r.w + 0.7, 0.8, r.d + 0.7, tone(art == .clinic ? 2 : 1), roof: skin(.slates), under: true)
        b.box(r.cx - 0.3, y + 4.2, r.cz - 0.3, r.w * 0.6, 0.8, r.d * 0.6, tone(3), top: tone(2))
        b.box(r.cx, y + 3.2, r.z1 + 0.5, min(4.6, r.w), 1.9, 0.3, white, Skin(), front: skin(art, min(4.6, r.w), 1.9), under: true)
        b.box(r.x1 + 0.5, y + 3.2, r.cz, 0.3, 1.9, min(4.6, r.d), white, skin(art, min(4.6, r.d), 1.9), front: Skin(), under: true)
        city.mass(r, 4)
        plant(Self.sign, r.x1 - 0.5, r.z1 + 1, y: y)
    }

    private func tower(_ lot: Rect, _ h: Float, _ y: Float) {
        let r = lot.grown(-0.1)
        let floors = max(2, Int((h / 2.4).rounded()))
        let top = y + 3 + Float(floors - 1) * 2.4
        let art = city.random.pick([Art.front, .front, .plain, .store])
        b.box(r.cx, y, r.cz, r.w, 3, r.d, white, skin(.house, 5.4, 3), open: true)
        b.box(r.cx, y + 2.8, r.cz, r.w + 0.5, 0.45, r.d + 0.5, tone(1), under: true)
        b.box(r.cx, y + 3, r.cz, r.w, top - y - 3, r.d, white, skin(art, 4.4, 2.4), open: true)
        b.box(r.cx, top, r.cz, r.w + 0.5, 0.5, r.d + 0.5, tone(1), roof: skin(.plaza), under: true)
        city.mass(r, top)
        let up = top + 0.5
        switch city.random.int(0, 4) {
        case 0:
            b.box(r.cx, up, r.cz, r.w * 0.5, 1.6, r.d * 0.5, white, skin(.siding), roof: skin(.slates))
            b.beam(P3(r.cx, up + 1.6, r.cz), P3(r.cx, up + 4.4, r.cz), 0.26, tone(0))
        case 1:
            b.box(r.cx, up, r.cz, 0.4, 0.8, 0.4, tone(0))
            plant(Self.ball, r.cx, r.cz, y: up + 0.7, scale: min(2, r.short * 0.3))
        case 2:
            let w = min(5.4, r.w)
            b.box(r.cx, up + 0.5, r.cz, w, 2.3, 0.4, white, Skin(), front: skin(city.random.pick([.shop, .music]), w, 2.3), under: true)
        case 3: b.gable(r.cx, up, r.cz, r.w + 0.4, r.short * 0.36, r.d + 0.4, tone(3), skin(.scales), ends: tone(2), turned: city.random.chance(0.5))
        default:
            for (x, z) in [(-0.25, -0.2), (0.25, 0.2)] as [(Float, Float)] { b.cylinder(r.cx + x * r.w, up, r.cz + z * r.d, 0.7, 0.7, 1.2, tone(2), n: 8, top: tone(3)) }
        }
    }

    /// Tiers of curved roofs that shrink as they rise.
    private func pagoda(_ lot: Rect, _ h: Float, _ y: Float) {
        var r = lot.grown(-0.9)
        let n = max(2, Int(h / 3))
        var at = y
        for _ in 0..<n {
            b.box(r.cx, at, r.cz, r.w, 2, r.d, white, skin(.front, 4, 2))
            b.taper(r.grown(1), r.grown(-0.5), at + 2, at + 3, white, skin(.scales))
            b.slab(r.grown(1), at + 1.99, tone(0))
            r = r.grown(-r.short * 0.09)
            at += 2.8
        }
        spire(r.grown(-0.2), at, 1.6, white, skin(.scales))
        b.beam(P3(r.cx, at + 1.4, r.cz), P3(r.cx, at + 4, r.cz), 0.24, tone(0))
        city.mass(lot, h * 0.8)
    }

    private func gym(_ r: Rect, _ y: Float) {
        b.slab(r, y + 0.02, white, skin(.plaza))
        let g = r.grown(-r.short * 0.17)
        b.box(g.cx, y, g.cz, g.w, 3.4, g.d, white, skin(.house, 5.4, 3.4), open: true)
        b.box(g.cx, y + 3.4, g.cz, g.w + 0.9, 0.9, g.d + 0.9, tone(1), roof: skin(.slates), under: true)
        b.cylinder(g.cx, y + 4.3, g.cz, g.short * 0.42, g.short * 0.42, 1.4, white, skin(.front, 4, 1.4), n: 16)
        b.dome(g.cx, y + 5.7, g.cz, g.short * 0.44, g.short * 0.3, g.short * 0.44, tone(2), n: 16, rows: 5)
        b.cylinder(g.cx, y + 5.6 + g.short * 0.3, g.cz, 0.6, 0.4, 0.9, tone(0), n: 8)
        for s in [-1, 1] as [Float] { plant(Self.statue, g.cx + s * 2.4, r.z1 - 1.2, y: y); plant(Self.statue, r.x1 - 1.2, g.cz + s * 2.4, y: y) }
        for x in stride(from: r.x0 + 1, to: r.x1, by: 2.9) { plant(.roundTree, x, r.z0 + 0.9, y: y) }
        city.plaza(Rect(r.x0 + 1, g.z1 + 0.5, r.x1 - 1, r.z1 - 0.5), 5, y: y)
        city.mass(g, 5)
    }

    private func meadow(_ r: Rect, _ y: Float) {
        for z in [r.z0, r.z1] { for x in stride(from: r.x0 + 1, to: r.x1, by: 2.1) where abs(x - r.cx) > 1.4 { plant(Self.picket, x, z, y: y) } }
        for x in [r.x0, r.x1] { for z in stride(from: r.z0 + 1, to: r.z1, by: 2.1) where abs(z - r.cz) > 1.4 { plant(Self.picket, x, z, y: y) } }
        let g = r.grown(-1.4)
        if g.short < 3 { return }
        let quarters = [Rect(g.x0, g.z0, g.cx - 0.9, g.cz - 0.9), Rect(g.cx + 0.9, g.z0, g.x1, g.cz - 0.9), Rect(g.x0, g.cz + 0.9, g.cx - 0.9, g.z1), Rect(g.cx + 0.9, g.cz + 0.9, g.x1, g.z1)]
        b.slab(Rect(r.x0, r.cz - 0.9, r.x1, r.cz + 0.9), y + 0.02, white, skin(.path))
        b.slab(Rect(r.cx - 0.9, r.z0, r.cx + 0.9, r.z1), y + 0.025, white, skin(.path))
        for q in quarters where q.short > 1.4 {
            switch city.random.int(0, 4) {
            case 0:
                b.slab(q, y + 0.03, tone(0))
                b.slab(q.grown(-0.25), y + 0.04, white, Skin(.pool))
            case 1: b.slab(q, y + 0.02, white, skin(.bloom))
            case 2: rows(q.grown(-1), y)
            default:
                b.slab(q, y + 0.02, white, skin(.high))
                for x in stride(from: q.x0 + 0.9, to: q.x1, by: 1.8) { for z in stride(from: q.z0 + 0.9, to: q.z1, by: 1.8) { plant(Self.tuft, x, z, y: y) } }
                herd.append((P3(q.cx, y, q.cz), q.short * 0.3))
            }
        }
        city.plaza(Rect(r.x0 + 1, r.cz - 0.7, r.x1 - 1, r.cz + 0.7), 3, y: y)
        if city.random.chance(0.6) {
            plant([Prop.person, Self.girl, Self.elder][city.random.int(0, 2)], r.cx + 0.3, r.cz + 0.3, y: y)
            watchers.append(P3(r.cx + 0.3, y + 3, r.cz + 0.3))
        }
    }

    // MARK: Motion

    override func emit(_ t: Float, _ put: (Prop, Instance) -> Void) {
        for (n, (p, radius)) in herd.enumerated() {
            let a = floorf(t * 0.4 + Float(n) * 0.37) * 2.4
            let hop = wrap(t * 0.4 + Float(n) * 0.37, 1)
            let (q, w) = (P2(cosf(a), sinf(a)), P2(cosf(a + 2.4), sinf(a + 2.4)))
            let at = mix(q, w, smooth(0, 0.35, hop)) * radius
            put(Self.critter, Instance(p.x + at.x, p.y + (hop < 0.35 ? abs(sinf(hop / 0.35 * .pi * 2)) * 0.6 : 0), p.z + at.y))
        }
        for (n, p) in watchers.enumerated() where wrap(t * 0.21 + Float(n) * 0.29, 1) < 0.3 { put(Self.alert, Instance(p.x, p.y, p.z)) }
        for n in 0..<7 {
            for k in 0..<3 {
                let s = wrap(t * 7 + Float(n) * 83 + Float(k) * 4, 600) - 300
                put(Self.bird, Instance(s, 24 + Float(n % 3) * 3 + sinf(t + Float(k)) * 0.5, Float(n * 97 % 430) - 200 + Float(k) * 3.4 + s * 0.2, scale: 0.55))
            }
        }
    }

    // MARK: Models

    override func mesh(_ prop: Prop) -> Builder {
        let m = Builder()
        let d: Float = 5
        let dye = Skin(.paint)
        switch prop {
        case .roundTree, .wideTree, .palm: m.sprite(Art.tree.rawValue, density: d)
        case .tallTree, Self.pine: m.sprite(Art.pine.rawValue, density: d)
        case .person: m.sprite(Art.boy.rawValue, density: d, frames: 2, turns: true)
        case Self.girl: m.sprite(Art.girl.rawValue, density: d, frames: 2, turns: true)
        case Self.elder: m.sprite(Art.elder.rawValue, density: d, frames: 2, turns: true)
        case Self.bird: m.sprite(Art.bird.rawValue, wide: 32, density: 3, frames: 2, loops: true)
        case Self.critter: m.sprite(Art.critter.rawValue, density: d, frames: 2, loops: true)
        case .lamp:
            m.box(0, 0, 0, 0.3, 2.8, 0.3, tone(0))
            m.box(0, 2.8, 0, 0.9, 0.8, 0.9, white, Skin(.lantern), top: tone(0))
        case .signal:
            m.box(0, 0, 0, 0.3, 1.8, 0.3, tone(0))
            m.box(0, 1.8, 0, 0.8, 1.2, 0.5, white, Skin(.signal))
        case .stall:
            m.box(0, 0, 0, 2, 1, 1, tone(2), top: tone(3))
            m.box(0, 1.9, 0, 2.4, 0.4, 1.6, tone(1), top: tone(3), under: true)
            for x in [-0.95, 0.95] as [Float] { m.box(x, 1, 0, 0.18, 0.9, 0.18, tone(0)) }
        case .umbrella:
            m.box(0, 2, 0, 0.1, 1.2, 0.1, tone(0))
            m.cylinder(0, 3, 0, 1.2, 0.06, 0.6, tone(2), n: 8)
        case .car, .van:
            for x in [-0.45, 0.45] as [Float] { m.box(x, 0, 0, 0.34, 0.34, 0.84, tone(0)) }
            m.box(0, 0.18, 0, 1.6, 0.4, 0.76, white, dye)
            m.box(-0.1, 0.58, 0, prop == .van ? 1.2 : 0.9, 0.44, 0.66, tone(0), top: white, roof: dye)
            m.box(0.81, 0.26, 0, 0.04, 0.2, 0.5, white, Skin(.head))
        case .moto:
            for x in [-0.4, 0.4] as [Float] { m.box(x, 0, 0, 0.4, 0.4, 0.14, tone(0)) }
            m.box(0, 0.35, 0, 0.6, 0.2, 0.2, tone(1))
            m.box(-0.05, 0.55, 0, 0.36, 0.6, 0.4, tone(2))
            m.box(-0.05, 1.15, 0, 0.44, 0.44, 0.44, tone(3), top: tone(0))
        case .bus:
            for x in [-1, 1] as [Float] { m.box(x, 0, 0, 0.44, 0.4, 0.98, tone(0)) }
            m.box(0, 0.2, 0, 3.1, 1.1, 0.92, tone(3), top: tone(2))
            m.box(0, 0.7, 0, 2.9, 0.36, 0.96, tone(0))
        case .train:
            m.box(0, 0.1, 0, 4.4, 1.3, 1.1, tone(2), top: tone(3))
            for x in [-1.6, -0.55, 0.55, 1.6] as [Float] { m.box(x, 0.6, 0, 0.7, 0.45, 1.14, tone(0)) }
            m.box(0, 0.3, 0, 4.42, 0.14, 1.12, tone(3))
        case .helicopter:
            // Balloon with a basket.
            m.dome(0, 1.9, 0, 1.3, 1.3, 1.3, tone(3), n: 10, rows: 4)
            m.cylinder(0, 0.7, 0, 0.4, 1.3, 1.2, tone(1), n: 10)
            m.box(0, -0.2, 0, 0.7, 0.6, 0.7, tone(0), under: true)
        case .plane: m.sprite(Art.bird.rawValue, wide: 32, density: 2, frames: 2, loops: true)
        case .kite: return Props.mesh(.kite)
        case Self.sign: m.sprite(Art.sign.rawValue, density: d)
        case Self.blooms: m.sprite(Art.blooms.rawValue, density: d)
        case Self.tuft: m.sprite(Art.tuft.rawValue, density: d)
        case Self.picket: m.sprite(Art.picket.rawValue, density: d)
        case Self.statue: m.sprite(Art.statue.rawValue, density: d)
        case Self.alert: m.sprite(Art.alert.rawValue, density: d)
        case Self.stone: m.sprite(Art.stone.rawValue, density: d)
        case Self.ball: m.sprite(Art.ball.rawValue, density: d)
        default: break
        }
        return m
    }

    override func cast(_ prop: Prop, _ instance: Instance, _ t: Float) -> (Prop, Instance)? {
        var i = instance
        switch prop {
        case .person:
            i.tint = P4(1, 1, 1, 1)
            return wrap(i.extra.y * 0.37, 1) > 0.6 ? nil : ([.person, Self.girl, Self.elder][Int(wrap(i.extra.y * 0.61, 1) * 3) % 3], i)
        case .car, .van:
            if !chosen(i, 0.4) { return nil }
            i.tint = P4(tone([1, 2, 3][Int(wrap(i.extra.y * 1.7, 1) * 3) % 3]), i.tint.w * 1.35)
        case .moto:
            if !chosen(i, 0.6) { return nil }
            i.tint.w *= 1.3
        case .rotor, .vulture, .capybara: return nil
        default: break
        }
        return (prop, i)
    }
}

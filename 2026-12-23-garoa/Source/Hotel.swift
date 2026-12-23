import Foundation
import simd

extension Cartridge {
    static let hotel = Cartridge(
        name: "hotel", note: "cor chapada e contorno preto", lines: 464,
        colors: ramp(8, (0.13, 0.99), (0.025, 0.02, 0.004), (275, 250)) + ramp(5, (0.27, 0.88), (0.05, 0.11, 0.07), (50, 78)) + ramp(5, (0.27, 0.84), (0.08, 0.17, 0.09), (18, 28))
            + ramp(5, (0.27, 0.90), (0.06, 0.14, 0.11), (155, 128)) + ramp(5, (0.27, 0.88), (0.09, 0.12, 0.06), (265, 228)) + ramp(4, (0.55, 0.95), (0.11, 0.15, 0.10), (68, 100))
            + ramp(4, (0.32, 0.86), (0.09, 0.13, 0.07), (345, 0)) + ramp(4, (0.27, 0.80), (0.08, 0.11, 0.07), (295, 305)) + ramp(4, (0.30, 0.86), (0.05, 0.09, 0.06), (200, 195)),
        guise: Guise(
            grade: P4(1.12, 0.1, 1.3, 0), tint: P4(1, 1, 1, 0.05), ink: P4(0.004, 0.003, 0.008, 1), line: P4(0.35, 0, 0.12, 0.35), shade: P4(4, 0.12, 0.2, 0),  water: P4(0.24, 0.56, 0.78, 0.95), display: P4(0, 0, 0, 0), pattern: P4(8, 0, 0, 0)),
        kit: Hotel.self,
        weather: { a in
            a.sunColor = a.sunColor * 0.55 + P3(repeating: light(a.sunColor)) * 0.2
            a.sky = max(a.sky * 1.15, P3(0.19, 0.20, 0.36))
            a.ground = max(a.ground * 1.3, P3(0.17, 0.16, 0.27))
            a.fog = max(a.fog * P3(0.45, 0.62, 0.8), P3(0.05, 0.07, 0.15))
            a.mist = 0
        })
}

/// A doll's house as large as a city: rooms without their near walls, furniture, wallpaper and guests who chat.
final class Hotel: Kit {
    override var coarse: Float { 2.2 }
    override var crowd: Float { 130 }

    private static let names = ["sofa", "bed", "table", "lamp", "pot", "tv", "shelf", "bar", "arcade", "duck", "chair", "rope", "lounger", "piano", "fridge", "jukebox", "parasol", "bubble", "guestA", "guestB", "guestC", "guestD", "ball"]
    private static func item(_ name: String) -> Prop { Prop.own(names.firstIndex(of: name)!) }
    private static let (sofa, bed, table, shade, pot, tv, shelf, bar) = (item("sofa"), item("bed"), item("table"), item("lamp"), item("pot"), item("tv"), item("shelf"), item("bar"))
    private static let (arcade, duck, chair, rope, lounger, piano, fridge, jukebox) = (item("arcade"), item("duck"), item("chair"), item("rope"), item("lounger"), item("piano"), item("fridge"), item("jukebox"))
    private static let (parasol, bubble, ball) = (item("parasol"), item("bubble"), item("ball"))
    private static let guests = [item("guestA"), item("guestB"), item("guestC"), item("guestD")]
    override var extras: [Prop] { Self.names.indices.map(Prop.own) }

    private var talkers: [P3] = []
    private let bright = [0xF04848, 0x3890F0, 0xF8C828, 0x48C068, 0xF078B8, 0x9058D8, 0xF88830, 0x38C8C8, 0xF4F4F4]
    private let pastel = [0xF4E4C0, 0xC8E0F0, 0xF4C8D0, 0xD0ECC8, 0xE0D0F0, 0xF8F0E0]
    private let tall: Float = 3.2

    // MARK: Pictures

    private enum Art: Int {
        case hall, wood, checks, pink, teal, lilac, turf, basin
        case stripes, dots, brick, damask, stars, panel, tiled, sunny
        case cream, mint, plum, coral, sky, dance
        case tower, hotel, disco, cafe, screen
        case guestA, guestB, guestC, guestD, bubble
    }

    private static func sign(_ word: String, _ back: Int, _ ink: Int, upright: Bool = false) -> Tile {
        Tile(64, back) { t in
            t.frame(0, 0, 64, 64, ink)
            upright ? t.write(word, 8, 3, 16, 2, ink, upright: true) : t.write(word, word.count > 4 ? 3 : 2, 10, word.count > 4 ? 3 : 4, 9, ink)
        }
    }

    override var tiles: [Tile] {
        func squares(_ a: Int, _ c: Int, _ joint: Int, _ size: Int = 16) -> Tile {
            Tile(32, a) { t in
                for y in stride(from: 0, to: 32, by: size) { for x in stride(from: 0, to: 32, by: size) {
                    if (x + y) / size % 2 == 1 { t.box(x, y, size, size, c) }
                    t.box(x, y, size, 1, joint)
                    t.box(x, y, 1, size, joint)
                } }
            }
        }
        /// Wallpaper over a skirting board.
        func paper(_ back: Int, _ skirting: Int, _ paint: (inout Tile) -> Void) -> Tile {
            Tile(32, back) { t in
                paint(&t)
                t.box(0, 0, 32, 1, skirting)
                t.box(0, 27, 32, 5, skirting)
                t.box(0, 27, 32, 1, 0x282430)
            }
        }
        func front(_ wall: Int, _ trim: Int, _ awning: Int?) -> Tile {
            Tile(32, wall) { t in
                t.box(0, 0, 32, 3, trim)
                t.box(0, 3, 32, 1, 0x282430)
                for x in [3, 19] {
                    t.box(x - 1, 8, 12, 18, 0x282430)
                    t.pane(x, 9, 10, 16, 0x58A8E0)
                    t.box(x + 1, 11, 2, 5, 0xC8ECFF)
                    t.box(x + 4, 9, 1, 16, 0xF8F8F8)
                    t.box(x - 1, 26, 12, 2, trim)
                    if let awning { for k in 0..<12 { t.box(x - 1 + k, 7, 1, 5, k / 2 % 2 == 0 ? awning : 0xF8F8F8) } }
                }
            }
        }
        let wood = Tile(32, 0xD09858) { t in
            for y in stride(from: 0, to: 32, by: 8) { t.box(0, y, 32, 1, 0x9A6430); t.box((y * 5) % 32, y, 1, 8, 0x9A6430); t.box((y * 5 + 16) % 32, y + 3, 7, 1, 0xBE8648) }
        }
        let turf = Tile(32, 0x68C050) { t in for y in stride(from: 0, to: 32, by: 8) { for x in stride(from: 0, to: 32, by: 8) { t.box(x + (y / 8 % 2) * 4, y + 2, 1, 2, 0x48A038); t.box(x + 2 + (y / 8 % 2) * 4, y + 3, 1, 2, 0x90DC70) } } }
        let basin = Tile(32, 0x48B8F0) { t in
            for k in stride(from: 0, to: 32, by: 8) { t.box(k, 0, 1, 32, 0x3098D8); t.box(0, k, 32, 1, 0x3098D8) }
            for (x, y) in [(3, 3), (18, 11), (10, 21), (26, 27)] { t.box(x, y, 4, 1, 0xD8F4FF) }
        }
        let stripes = paper(0xF8D8DC, 0xFFFFFF) { t in for x in stride(from: 0, to: 32, by: 8) { t.box(x, 0, 4, 32, 0xF0A8B8) } }
        let dots = paper(0x78B0E8, 0xF8F8F8) { t in for y in stride(from: 3, to: 28, by: 8) { for x in stride(from: 2, to: 32, by: 8) { t.box(x + (y / 8 % 2) * 4, y, 2, 2, 0xF8F8F8) } } }
        let brick = paper(0xD87850, 0x8A4830) { t in for y in stride(from: 0, to: 32, by: 4) { t.box(0, y, 32, 1, 0xF0C8A8); for x in stride(from: 0, to: 32, by: 8) { t.box(x + (y / 4 % 2) * 4, y, 1, 4, 0xF0C8A8) } } }
        let damask = paper(0x58A878, 0xE8D090) { t in for y in stride(from: 2, to: 28, by: 8) { for x in stride(from: 1, to: 32, by: 8) { let o = x + (y / 8 % 2) * 4; t.box(o + 1, y, 1, 5, 0x98D8A0); t.box(o, y + 1, 3, 2, 0x98D8A0) } } }
        let stars = paper(0x383078, 0x7858C8) { t in for (x, y) in [(3, 5), (13, 3), (24, 8), (8, 14), (19, 17), (29, 21), (4, 23), (14, 24)] { t.neon(x, y, 2, 2, 0xFFE878) } }
        let panel = paper(0xA86838, 0x6E3E20) { t in for x in stride(from: 0, to: 32, by: 8) { t.box(x, 0, 1, 32, 0x7A4824); t.frame(x + 2, 4, 5, 9, 0xC88850); t.frame(x + 2, 16, 5, 9, 0xC88850) } }
        let tiled = paper(0xF4F8F8, 0x48B8C8) { t in for k in stride(from: 0, to: 32, by: 4) { t.box(k, 0, 1, 32, 0xC0D8E0); t.box(0, k, 32, 1, 0xC0D8E0) }; t.box(0, 12, 32, 2, 0x48B8C8) }
        let sunny = paper(0xF8E088, 0xE88838) { t in for x in stride(from: 0, to: 32, by: 16) { t.box(x, 0, 2, 32, 0xF8F0C0); t.box(x + 7, 0, 1, 32, 0xE8C050) } }
        let dance = Tile(32, 0x202028) { t in
            let glow = [0xFF50A0, 0x40E0F0, 0xFFE048, 0x70F060, 0xA060FF]
            for y in 0..<4 { for x in 0..<4 { t.neon(x * 8 + 1, y * 8 + 1, 7, 7, glow[(x * 3 + y * 7) % 5]) } }
        }
        let screen = Tile(32, 0x181820) { t in
            t.neon(1, 1, 30, 30, 0x58B0F0)
            t.neon(1, 21, 30, 10, 0x58C860)
            t.neon(20, 5, 6, 6, 0xFFF080)
            t.neon(6, 13, 8, 10, 0xF04848)
        }

        func ink(_ hair: Int, _ skin: Int) -> [Character: Ink] {
            ["k": Ink(color: 0x201C28), "h": Ink(color: hair), "H": Ink(color: hair & 0xFEFEFE >> 1), "s": Ink(color: skin), "m": Ink(color: 0xC04848), "w": Ink(color: 0xFFFFFF), "r": .dye(0xFFFFFF), "R": .dye(0xB8B8B8), "p": Ink(color: 0x4858A0), "q": Ink(color: 0xF0F0F0), "u": Ink(color: 0xD83040), "g": Ink(color: 0xF8D048), "y": Ink(color: 0x40C8E8)]
        }
        let legs = [["...kppkkppk...", "...kppkkppk...", "...kqqkkqqk...", "...kkkkkkkk..."], ["....kppppk....", "....kppppk....", "....kqqqqk....", "....kkkkkk...."]]
        let bare = [["....ksskssk...", "....ksskssk...", "....kqqkqqk...", "....kkkkkkk..."], [".....ksssk....", ".....ksssk....", ".....kqqqk....", ".....kkkkk...."]]
        let body = ["....kkkkkk....", "...krrrrrrk...", "..krrrrrrrrk..", "..krRrrrrRrk..", "..krRrrrrRrk..", "..ksRrrrrRsk..", "...kkrrrrkk..."]
        let dress = ["....kkkkkk....", "...ksrrrrsk...", "..kskrrrrksk..", "..kskrrrrksk..", "..kkrrrrrrkk..", "..krrrrrrrrk..", "..kRRRRRRRRk.."]
        let nape = ["....kkkkkk....", "...khhhhhhk...", "..khhhhhhhhk..", "..khhhhhhhhk..", "..khhhhhhhhk..", "..khhhhhhhhk..", "..khhhhhhhhk..", "..khhhhhhhhk..", "..kshhhhhhsk..", "...kssssssk..."]
        let guestA = Tile.figure(["....kkkkkk....", "...khhhhhhk...", "..khhhhhhhhk..", "..khhhhhhhhk..", "..khsssssshk..", "..kskssssksk..", "..kskssssksk..", "..kssssssssk..", "..kssmmmsssk..", "...kssssssk..."] + body, back: nape + body, legs: legs, ink(0x7A4420, 0xF8C898))
        let guestB = Tile.figure(["...kkkkkkkk...", "..khhhhhhhhk..", ".khhhhhhhhhhk.", ".khhhssssshhk.", ".khhsssssshhk.", ".khhkssssksshk", ".khhkssssksshk", ".khhsssssshhk.", ".khhssmmsshhk.", ".khhkssssskhk."] + dress, back: ["...kkkkkkkk...", "..khhhhhhhhk..", ".khhhhhhhhhhk.", ".khhhhhhhhhhk.", ".khhhhhhhhhhk.", ".khhhhhhhhhhk.", ".khhhhhhhhhhk.", ".khhhhhhhhhhk.", ".khhhhhhhhhhk.", ".khhhhhhhhhhk."] + dress, legs: bare, ink(0xF8D050, 0xF8D0A8))
        let guestC = Tile.figure(["....kkkkkk....", "...kuuuuuuk...", "...kggggggk...", "..khhhhhhhhk..", "..khsssssshk..", "..kskssssksk..", "..kskssssksk..", "..kssssssssk..", "..ksssmmsssk..", "...kssssssk...", "....kkkkkk....", "...kuuguguk...", "..kuuuuuuuuk..", "..kukuguguuk..", "..kukuuuukuk..", "..kwkuguguwk..", "...kkggggkk..."], back: ["....kkkkkk....", "...kuuuuuuk...", "...kggggggk...", "..khhhhhhhhk..", "..khhhhhhhhk..", "..khhhhhhhhk..", "..khhhhhhhhk..", "..khhhhhhhhk..", "..kshhhhhhsk..", "...kssssssk...", "....kkkkkk....", "...kuuuuuuk...", "..kuuuuuuuuk..", "..kukuuuukuk..", "..kukuuuukuk..", "..kwkuuuukwk..", "...kkggggkk..."], legs: legs, ink(0x30201C, 0xC88858))
        let guestD = Tile.figure(["..kkkkkkkkkk..", ".khhhhhhhhhhk.", "khhhhhhhhhhhhk", "khhhhhhhhhhhhk", "khhhsssssshhhk", "khhyyyssyyyhhk", ".khykyyykyyhk.", "..kssssssssk..", "..kssmmmmssk..", "...kssssssk..."] + body, back: ["..kkkkkkkkkk..", ".khhhhhhhhhhk.", "khhhhhhhhhhhhk", "khhhhhhhhhhhhk", "khhhhhhhhhhhhk", "khhhhhhhhhhhhk", ".khhhhhhhhhhk.", "..khhhhhhhhk..", "..kshhhhhhsk..", "...kssssssk..."] + body, legs: legs, ink(0x382028, 0x8A5430))
        let bubble = Tile(64) { t in
            for (f, lines) in [[22, 14], [16, 24], [10], [26, 20]].enumerated() {
                let (x, y) = (f % 2 * 32, f / 2 * 32)
                t.box(x + 1, y + 12, 30, 13, 0x201C28)
                t.box(x + 2, y + 11, 28, 15, 0x201C28)
                t.box(x + 2, y + 12, 28, 13, 0xFFFFFF)
                t.box(x + 13, y + 25, 5, 2, 0x201C28)
                t.box(x + 14, y + 24, 3, 3, 0xFFFFFF)
                t.box(x + 15, y + 27, 1, 1, 0x201C28)
                for (k, w) in lines.enumerated() { for i in stride(from: 0, to: w, by: 1) where i % 6 != 5 { t.box(x + 3 + i, y + 14 + k * 5, 1, 2, 0x383848) } }
            }
        }
        return [
            squares(0xD4D8EC, 0xC0C4DE, 0xA4A8C8), wood, squares(0xF8F8F8, 0x383840, 0x202028, 8), squares(0xF8C8D8, 0xF0A0C0, 0xD880A0, 8), squares(0x78D0C8, 0x58B8B0, 0x3A9890, 8), squares(0xB898E0, 0xA888D4, 0x9070C0), turf, basin,
            stripes, dots, brick, damask, stars, panel, tiled, sunny,
            front(0xFFE498, 0xE04848, 0xE84848), front(0x80E0B0, 0xF8F8F8, 0x389868), front(0xA070E0, 0xF8D048, nil), front(0xFF8868, 0xF8F0E0, 0x3880C8), front(0x68B0F8, 0xF8F8F8, nil), dance,
            Self.sign("HOTEL", 0x482068, 0xFFE048, upright: true), Self.sign("HOTEL", 0xD83040, 0xFFF4D0), Self.sign("DISCO", 0x202038, 0xFF60C0), Self.sign("CAFE", 0x206848, 0xFFF4D0), screen,
            guestA, guestB, guestC, guestD, bubble,
        ]
    }

    override var covers: [Style: Cover] {
        var all: [Style: Cover] = [:]
        for (style, art) in [(.punched, .cream), (.ribbon, .sky), (.curtain, .sky), (.balcony, .coral), (.brise, .mint), (.fins, .plum), (.brickhome, .coral), (.arches, .cream), (.shop, .mint)] as [(Style, Art)] { all[style] = Cover(art.rawValue, 2, 1) }
        all[.asphalt] = Cover(Art.hall.rawValue, 5)
        all[.paving] = Cover(Art.pink.rawValue, 5)
        all[.paulista] = Cover(Art.checks.rawValue, 5)
        all[.grass] = Cover(Art.turf.rawValue, 4)
        all[.pitch] = Cover(Art.turf.rawValue, 4)
        all[.water] = Cover(Art.basin.rawValue, 5)
        all[.pool] = Cover(Art.basin.rawValue, 5)
        return all
    }

    private func skin(_ art: Art, _ w: Float = 4, _ h: Float? = nil) -> Skin { .tile(art.rawValue, w, h) }
    private func any() -> P3 { hex(city.random.pick(bright)) }

    // MARK: Corridors

    override func street(_ road: Road, _ crossings: [(Float, Float)]) {
        let (red, gold) = (hex(0xD03848), hex(0xF8D048))
        for part in cutInterval(road.from, road.to, crossings.map { ($0.0 - $0.1, $0.0 + $0.1) }) where part.1 - part.0 > 3 {
            func strip(_ a: Float, _ c: Float, _ y: Float, _ color: P3) { b.slab(road.alongX ? Rect(part.0 + 0.4, road.center + a, part.1 - 0.4, road.center + c) : Rect(road.center + a, part.0 + 0.4, road.center + c, part.1 - 0.4), y, color) }
            let w = road.half - (road.major ? 0.9 : 0.7)
            strip(-w, w, 0.02, road.major ? red : hex(0x7868B8))
            for side in [-1, 1] as [Float] { strip(side * (w - 0.35) - 0.12, side * (w - 0.35) + 0.12, 0.035, road.major ? gold : hex(0xC8B8F0)) }
        }
        city.along(road, crossings, road.major ? 2.4 : 8) { p, q, yaw in
            if road.major && city.random.chance(0.72) { return plant(Self.rope, p.x, p.y, y: 0.14, yaw: yaw) }
            switch city.random.unit() {
            case 0..<0.45:
                plant(.lamp, p.x, p.y, yaw: yaw)
                city.light(q.x, q.y, 6, P3(1, 0.8, 0.5))
            case 0.45..<0.85: plant(Self.pot, p.x, p.y, y: 0.14, tint: any())
            default: plant(Self.fridge, p.x, p.y, y: 0.14, yaw: yaw + .pi, tint: any())
            }
        }
        city.sidewalks(road)
    }

    // MARK: Blocks

    override func block(_ r: Rect, _ zone: District, _ far: Bool) {
        b.box(r.cx, 0, r.cz, r.w, 0.14, r.d, hex(0x8888B0), top: white, roof: skin(city.random.pick([.pink, .teal, .lilac]), 5))
        if r.short < 5.5 { return scatter(r.grown(-1), Int(r.w * r.d * 0.05)) { x, z in plant(city.random.pick([Prop.roundTree, .wideTree, .tallTree]), x, z, y: 0.14, tint: any()) } }
        if zone == .butanta || city.random.chance(0.05) { return garden(r.grown(-0.7)) }
        city.lots(r.grown(-0.8), max(7, City.lot(zone) * 1.15)) { lot in
            let (kind, height) = city.rise(lot, zone)
            let body = lot.grown(-0.45)
            if body.short < 3 { return plant(Self.pot, lot.cx, lot.cz, y: 0.14, tint: any(), scale: 1.4) }
            switch kind {
            case .crane, .parking: pool(body, 0.14)
            case .house, .shop, .shed, .brick: height > 9 && city.random.chance(0.4) ? doll(body, height) : room(body, 0.14)
            default: height < 6.5 ? room(body, 0.14) : city.random.chance(0.46) ? doll(body, height) : tower(body, height)
            }
        }
    }

    private struct Theme {
        var floor, paper: Art
        var wall, middle: [Prop]
    }

    private static let themes: [Theme] = [
        Theme(floor: .wood, paper: .stripes, wall: [sofa, tv, shelf, shade, pot], middle: [table, chair]),
        Theme(floor: .lilac, paper: .dots, wall: [bed, bed, shade, shelf, tv], middle: [chair]),
        Theme(floor: .checks, paper: .brick, wall: [bar, bar, fridge, jukebox], middle: [table, chair, chair]),
        Theme(floor: .pink, paper: .sunny, wall: [fridge, bar, shelf, pot], middle: [table, chair]),
        Theme(floor: .wood, paper: .panel, wall: [shelf, shelf, shelf, sofa, shade], middle: [piano, chair]),
        Theme(floor: .teal, paper: .tiled, wall: [fridge, pot, lounger], middle: [lounger, duck]),
        Theme(floor: .dance, paper: .stars, wall: [jukebox, bar, arcade], middle: [ball]),
        Theme(floor: .checks, paper: .stars, wall: [arcade, arcade, arcade, jukebox], middle: [arcade]),
        Theme(floor: .lilac, paper: .damask, wall: [sofa, piano, pot, shade], middle: [table, chair]),
        Theme(floor: .wood, paper: .damask, wall: [bed, tv, sofa, shelf], middle: [table]),
    ]

    private func guest(_ x: Float, _ z: Float, _ y: Float) {
        plant(city.random.pick(Self.guests), x, z, y: y, yaw: city.random.range(0, tau), tint: any())
        if city.random.chance(0.12) { talkers.append(P3(x, y + 2.7, z)) }
    }

    /// Room open to the sky. Its walls face inward, so the ones nearest to the view vanish.
    private func room(_ r: Rect, _ y: Float, _ theme: Theme? = nil) {
        let theme = theme ?? city.random.pick(Self.themes)
        let floor = y + 0.45
        b.box(r.cx, y, r.cz, r.w, 0.45, r.d, hex(city.random.pick(pastel)))
        let g = r.grown(-0.16)
        b.slab(g, floor + 0.01, white, skin(theme.floor))
        inward(g, floor, floor + tall, theme.paper)
        let step: Float = 2.5
        for x in stride(from: g.x0 + 1.5, to: g.x1 - 1.1, by: step) where city.random.chance(0.78) { plant(city.random.pick(theme.wall), x, g.z0 + 0.75, y: floor, tint: any()) }
        for z in stride(from: g.z0 + 3.4, to: g.z1 - 1.1, by: step) where city.random.chance(0.78) { plant(city.random.pick(theme.wall), g.x0 + 0.75, z, y: floor, yaw: .pi / 2, tint: any()) }
        if g.short > 4.6 {
            let c = P2(g.cx + 0.5, g.cz + 0.5)
            if theme.floor != .dance { b.cylinder(c.x, floor + 0.012, c.y, 1.7, 1.7, 0.03, any(), n: 14) }
            for (k, thing) in theme.middle.enumerated() { let a = Float(k) * 2.2 + 0.4; plant(thing, c.x + (k == 0 ? 0 : cosf(a) * 1.7), c.y + (k == 0 ? 0 : sinf(a) * 1.7), y: floor + 0.03, yaw: k == 0 ? 0 : -a - .pi / 2, tint: any()) }
        }
        for _ in 0..<Int(1 + g.w * g.d * (theme.floor == .dance ? 0.09 : 0.03)) { guest(city.random.range(g.x0 + 1.6, g.x1 - 0.5), city.random.range(g.z0 + 1.6, g.z1 - 0.5), floor + 0.03) }
        city.mass(r, 1)
        city.light(r.cx, r.cz, r.short * 0.7, P3(1, 0.85, 0.6) * 0.7)
    }

    private func inward(_ g: Rect, _ y0: Float, _ y1: Float, _ art: Art) {
        let paper = Skin.tile(art.rawValue, 3.2, y1 - y0, .paper)
        b.wall(P2(g.x0, g.z0), P2(g.x1, g.z0), y0, y1, white, paper)
        b.wall(P2(g.x0, g.z1), P2(g.x0, g.z0), y0, y1, white, paper)
        b.wall(P2(g.x1, g.z1), P2(g.x0, g.z1), y0, y1, white, paper)
        b.wall(P2(g.x1, g.z0), P2(g.x1, g.z1), y0, y1, white, paper)
    }

    /// Floors open on every side around a papered core, with a room on the roof.
    private func doll(_ r: Rect, _ h: Float) {
        let edge = hex(city.random.pick(pastel))
        let pitch = tall + 0.35
        let floors = max(2, Int((h / pitch).rounded()))
        let deep = min(2.1, r.short * 0.36)
        let core = r.grown(-deep)
        for k in 0..<floors {
            let y = 0.14 + Float(k) * pitch
            let (one, two) = (city.random.pick(Self.themes), city.random.pick(Self.themes))
            b.box(r.cx, y, r.cz, r.w, 0.35, r.d, edge, top: white, roof: skin(one.floor), under: k > 0)
            b.box(core.cx, y + 0.35, core.cz, core.w, tall, core.d, white, skin(two.paper, 3.2, tall), front: skin(one.paper, 3.2, tall), open: true)
            let base = y + 0.35
            for (z, yaw) in [(core.z1, 0), (core.z0, .pi)] as [(Float, Float)] {
                let out: Float = yaw == 0 ? 1 : -1
                for x in stride(from: r.x0 + 1.3, to: r.x1 - 0.8, by: 2.5) where city.random.chance(0.7) { plant(city.random.pick(one.wall), x, z + out * 0.6, y: base, yaw: yaw, tint: any()) }
                if city.random.chance(0.6) { guest(city.random.range(r.x0 + 0.6, r.x1 - 0.6), z + out * deep * 0.75, base) }
                if r.w > 6 { b.box(r.cx, base, z + out * deep / 2, 0.16, tall, deep, edge) }
            }
            for (x, yaw) in [(core.x1, .pi / 2), (core.x0, -.pi / 2)] as [(Float, Float)] {
                let out: Float = yaw > 0 ? 1 : -1
                for z in stride(from: core.z0 + 1, to: core.z1 - 0.4, by: 2.5) where city.random.chance(0.7) { plant(city.random.pick(two.wall), x + out * 0.6, z, y: base, yaw: yaw, tint: any()) }
                if city.random.chance(0.5) { guest(x + out * deep * 0.75, city.random.range(r.z0 + 0.6, r.z1 - 0.6), base) }
                b.box(x + out * deep / 2, base, core.z1 + 0.1, deep, tall, 0.16, edge)
            }
        }
        city.mass(r, h * 0.8)
        top(r, 0.14 + Float(floors) * pitch)
    }

    /// Solid block with large windows, an awning over the door and a room on the roof.
    private func tower(_ r: Rect, _ h: Float) {
        let floors = max(2, Int((h / 3).rounded()))
        let y = 0.14 + Float(floors) * 3
        let art = city.random.pick([Art.cream, .mint, .plum, .coral, .sky])
        b.box(r.cx, 0.14, r.cz, r.w, y - 0.14, r.d, white, skin(art, 3.4, 3), open: true)
        for (w, d, dx, dz) in [(2.4, 1.5, 0, r.d / 2 + 0.7), (1.5, 2.4, r.w / 2 + 0.7, 0)] as [(Float, Float, Float, Float)] {
            b.box(r.cx + dx, 2.3, r.cz + dz, w, 0.25, d, any(), top: white, under: true)
            b.slab(Rect(r.cx + dx - w / 2, r.cz + dz - d / 2, r.cx + dx + w / 2, r.cz + dz + d / 2), 0.16, hex(0xD03848))
        }
        if h > 9 && city.random.chance(0.5) { b.box(r.x1 + 0.75, y * 0.42, r.z1 - 0.5, 1.5, min(7.5, y * 0.5), 0.35, white, Skin(), front: skin(.tower, 1.5, 7.5), under: true) }
        city.mass(r, y)
        top(r, y)
    }

    private func top(_ r: Rect, _ y: Float) {
        switch city.random.unit() {
        case 0..<0.2: pool(r, y)
        case 0.2..<0.36:
            b.box(r.cx, y, r.cz, r.w, 0.45, r.d, hex(0xF8F0E0), top: white, roof: skin(.wood))
            let w = min(5.2, r.w * 0.9)
            for x in [-0.4, 0.4] as [Float] { b.box(r.cx + x * w, y + 0.45, r.cz, 0.2, 1, 0.2, hex(0x383848)) }
            b.box(r.cx, y + 1.3, r.cz, w, 2.2, 0.35, white, Skin(), front: skin(city.random.pick([.hotel, .hotel, .disco, .cafe]), w, 2.2), under: true)
            for x in [r.x0 + 0.8, r.x1 - 0.8] { plant(Self.pot, x, r.z1 - 0.8, y: y + 0.45, tint: any()) }
        case 0.36..<0.5: garden(r, y)
        default: room(r, y)
        }
    }

    private func pool(_ r: Rect, _ y: Float) {
        b.box(r.cx, y, r.cz, r.w, 0.45, r.d, hex(0xF8F8F8), top: white, roof: skin(.wood))
        let g = r.grown(-r.short * 0.24)
        b.slab(g.grown(0.22), y + 0.47, hex(0xF8F8F8))
        b.slab(g, y + 0.48, white, Skin(.pool))
        for (x, z) in [(g.x0 + 0.5, r.z0 + 0.8), (g.cx + 0.4, r.z0 + 0.8), (g.x1, r.z0 + 0.8)] { plant(Self.lounger, x, z, y: y + 0.45, tint: any()) }
        if r.short > 4 { plant(Self.parasol, r.x0 + 0.8, r.z1 - 1, y: y + 0.45, tint: any()) }
        plant(Self.duck, g.cx, g.cz, y: y + 0.42, yaw: city.random.range(0, tau), scale: city.random.pick([0.8, 0.8, 1.3, 1.8]))
        guest(r.x1 - 0.6, r.cz, y + 0.45)
        guest(g.cx - g.w * 0.25, g.z1 - 0.4, y - 0.7)
    }

    private func garden(_ r: Rect, _ y: Float = 0.14) {
        b.box(r.cx, y, r.cz, r.w, 0.45, r.d, hex(0xC08048), top: white, roof: skin(.turf))
        b.slab(Rect(r.x0, r.cz - 0.7, r.x1, r.cz + 0.7), y + 0.46, white, skin(.pink))
        b.slab(Rect(r.cx - 0.7, r.z0, r.cx + 0.7, r.z1), y + 0.465, white, skin(.pink))
        scatter(r.grown(-0.8), Int(r.w * r.d * 0.05)) { x, z in
            if abs(x - r.cx) > 1.2 && abs(z - r.cz) > 1.2 { plant(city.random.pick([Prop.roundTree, .wideTree, .tallTree, .palm]), x, z, y: y + 0.45, tint: any()) }
        }
        for _ in 0..<Int(1 + r.w * r.d * 0.012) { guest(city.random.range(r.x0 + 0.6, r.x1 - 0.6), r.cz + city.random.range(-0.5, 0.5), y + 0.47) }
        if r.short > 9 { plant(Self.duck, r.cx, r.cz, y: y + 0.45, scale: 2.6) }
    }

    // MARK: Motion

    override func emit(_ t: Float, _ put: (Prop, Instance) -> Void) {
        for (n, p) in talkers.enumerated() {
            let a = wrap(t * 0.16 + Float(n) * 0.381, 1)
            if a < 0.5 { put(Self.bubble, Instance(p.x, p.y + a * 1.6, p.z, extra: P4(0, Float(n), 0, 0))) }
        }
    }

    // MARK: Models

    override func mesh(_ prop: Prop) -> Builder {
        let m = Builder()
        let (dark, wood, cream, gold) = (hex(0x302C38), hex(0xB87840), hex(0xF8F0E0), hex(0xF8D048))
        let dye = Skin(.paint)
        func planter(_ r: Float, _ h: Float) { m.cylinder(0, 0, 0, r * 0.75, r, h, white, dye, n: 8, top: hex(0x6E4428)) }
        switch prop {
        case .roundTree:
            planter(0.5, 0.6)
            m.beam(P3(0, 0.5, 0), P3(0, 1.3, 0), 0.16, wood)
            m.dome(0, 1.75, 0, 0.8, 0.8, 0.8, hex(0x50B048), n: 9, rows: 3)
            m.cylinder(0, 1.1, 0, 0.45, 0.8, 0.65, hex(0x3A9038), n: 9)
        case .wideTree:
            planter(0.5, 0.6)
            for (y, r) in [(0.7, 0.62), (1.6, 0.5), (2.35, 0.36)] as [(Float, Float)] { m.cylinder(0, y, 0, r * 0.6, r, r * 0.6, hex(0x3A9850), n: 8); m.dome(0, y + r * 0.6, 0, r, r * 0.8, r, hex(0x58C070), n: 8, rows: 2) }
        case .tallTree:
            planter(0.5, 0.6)
            m.cylinder(0, 0.6, 0, 0.65, 0.04, 2.4, hex(0x48A858), n: 8)
            m.box(0, 2.9, 0, 0.3, 0.3, 0.3, gold)
        case .palm, Self.pot:
            planter(0.42, 0.65)
            let high: Float = prop == .palm ? 2.4 : 1
            m.beam(P3(0, 0.6, 0), P3(0.1, high, 0), 0.16, wood)
            for k in 0..<6 { let a = Float(k) * tau / 6; m.beam(P3(0.1, high, 0), P3(0.1 + cosf(a) * 0.45, high + 0.4, sinf(a) * 0.45), 0.22, hex(0x50B848)); m.beam(P3(0.1 + cosf(a) * 0.45, high + 0.4, sinf(a) * 0.45), P3(0.1 + cosf(a) * 0.85, high + 0.05, sinf(a) * 0.85), 0.2, hex(0x3A9838), end: 0.05) }
        case .lamp, Self.shade:
            m.cylinder(0, 0, 0, 0.3, 0.3, 0.1, dark, n: 8)
            m.box(0, 0.1, 0, 0.12, 1.9, 0.12, gold)
            m.cylinder(0, 1.8, 0, 0.5, 0.3, 0.6, hex(0xFFE8A0), Skin(.lantern), n: 8, top: hex(0xFFF4C8))
        case .signal:
            m.box(0, 0, 0, 0.2, 1.6, 0.2, dark)
            m.box(0, 1.5, 0, 0.6, 1, 0.3, white, Skin(.signal))
        case .stall:
            m.box(0, 0, 0, 2, 0.9, 0.9, white, dye, top: cream)
            for x in [-0.9, 0.9] as [Float] { m.box(x, 0.9, 0, 0.1, 1.2, 0.1, cream) }
            for k in 0..<5 { m.box(-0.92 + Float(k) * 0.46, 2.1, 0, 0.46, 0.25, 1.3, k % 2 == 0 ? hex(0xE84848) : cream, under: true) }
        case Self.sofa:
            m.box(0, 0.1, 0.1, 2.2, 0.45, 0.95, white, dye)
            m.box(0, 0.1, -0.4, 2.2, 1.15, 0.3, P3(0.86, 0.86, 0.86), dye)
            for x in [-1.05, 1.05] as [Float] { m.box(x, 0.1, 0.05, 0.3, 0.75, 1.05, P3(0.86, 0.86, 0.86), dye) }
            for x in [-0.45, 0.45] as [Float] { m.box(x, 0.55, 0.12, 0.84, 0.15, 0.8, white, dye) }
        case Self.bed:
            m.box(0, 0.15, 0.35, 1.7, 0.45, 2, white, dye)
            m.box(0, 0.2, -0.6, 1.75, 0.5, 0.75, cream)
            m.box(0, 0.7, -0.6, 1.2, 0.18, 0.5, white)
            m.box(0, 0, -0.98, 1.85, 1.4, 0.16, wood)
        case Self.table:
            m.box(0, 0, 0, 0.3, 0.75, 0.3, dark)
            m.cylinder(0, 0.75, 0, 0.85, 0.85, 0.12, wood, n: 10, top: hex(0xE0A860))
            m.box(-0.2, 0.87, 0.1, 0.22, 0.3, 0.22, hex(0xE84848))
            m.box(0.3, 0.87, -0.15, 0.3, 0.12, 0.3, white)
        case Self.chair:
            m.box(0, 0.1, 0, 0.8, 0.5, 0.75, white, dye)
            m.box(0, 0.6, -0.3, 0.8, 0.75, 0.18, P3(0.86, 0.86, 0.86), dye)
        case Self.tv:
            m.box(0, 0, 0, 1.8, 0.55, 0.6, wood)
            m.box(0, 0.65, 0, 1.6, 1.05, 0.25, dark, Skin(), front: .tile(Art.screen.rawValue, 1.6, 1.05))
        case Self.shelf:
            m.box(0, 0, 0, 1.7, 2.3, 0.6, wood)
            for (k, y) in ([0.15, 0.85, 1.55] as [Float]).enumerated() {
                m.box(0, y, 0.31, 1.5, 0.55, 0.02, dark)
                for i in 0..<5 { m.box(-0.58 + Float(i) * 0.28, y, 0.36, 0.2, 0.36 + 0.06 * Float((i + k) % 3), 0.1, hex(bright[(i * 2 + k * 3) % 8])) }
            }
        case Self.bar:
            m.box(0, 0, 0.1, 2.3, 1.1, 0.7, white, dye, top: cream)
            m.box(0, 0.45, 0.47, 2.1, 0.2, 0.04, cream)
            for (x, c) in [(-0.8, 0x48C068), (-0.5, 0xE84848), (-0.2, 0xF8D048), (0.7, 0x58B0F0)] as [(Float, Int)] { m.box(x, 1.1, 0, 0.16, 0.45, 0.16, hex(c)) }
        case Self.arcade:
            m.box(0, 0, -0.1, 0.95, 2.1, 0.7, white, dye)
            m.box(0, 0, 0.35, 0.95, 0.95, 0.3, white, dye, top: dark)
            m.box(0, 1.1, 0.26, 0.75, 0.6, 0.04, dark, Skin(), front: .tile(Art.screen.rawValue, 0.75, 0.6))
            m.box(0, 1.8, 0.27, 0.85, 0.22, 0.06, hex(0xFFE048), Skin(.neon))
            m.box(-0.2, 0.95, 0.35, 0.1, 0.2, 0.1, hex(0xE84848))
        case Self.fridge:
            m.box(0, 0, 0, 1, 2.1, 0.8, white, dye)
            m.box(0, 1.35, 0.41, 0.96, 0.05, 0.03, dark)
            m.box(-0.35, 0.8, 0.43, 0.08, 0.45, 0.06, cream)
        case Self.jukebox:
            m.box(0, 0, 0, 1.1, 1.2, 0.7, hex(0xC84838))
            m.vault(0, 1.2, 0, 1.1, 0.55, 0.7, hex(0xF0A030), n: 6)
            m.box(0, 0.65, 0.36, 0.85, 0.5, 0.04, hex(0xFFE890), Skin(.neon))
            for x in [-0.46, 0.46] as [Float] { m.box(x, 0.1, 0.36, 0.1, 1.1, 0.06, hex(0x60F0E0), Skin(.neon)) }
        case Self.piano:
            m.box(0, 0.6, -0.2, 1.7, 0.4, 1.3, dark, top: hex(0x484454))
            m.box(0, 0.6, 0.6, 1.7, 0.14, 0.4, dark, top: white)
            for q in [P2(-0.7, 0.6), P2(0.7, 0.6), P2(0, -0.7)] { m.box(q.x, 0, q.y, 0.16, 0.6, 0.16, dark) }
            m.box(0, 0, 1.2, 0.8, 0.5, 0.4, hex(0xD83848))
        case Self.duck:
            let yellow = hex(0xFFD830)
            m.dome(0, 0.35, 0, 0.75, 0.4, 0.55, yellow, n: 9, rows: 2)
            m.cylinder(0, 0, 0, 0.5, 0.7, 0.36, hex(0xF0B820), n: 9)
            m.beam(P3(-0.55, 0.4, 0), P3(-0.95, 0.85, 0), 0.35, yellow, end: 0.1)
            m.box(0.35, 0.65, 0, 0.6, 0.6, 0.6, yellow)
            m.box(0.78, 0.8, 0, 0.3, 0.16, 0.36, hex(0xF07020))
            for z in [-0.31, 0.31] as [Float] { m.box(0.5, 0.95, z, 0.13, 0.15, 0.03, dark) }
        case Self.rope:
            for x in [-1.1, 1.1] as [Float] { m.box(x, 0, 0, 0.14, 0.95, 0.14, gold); m.box(x, 0.95, 0, 0.24, 0.16, 0.24, gold) }
            m.beam(P3(-1.1, 0.85, 0), P3(0, 0.5, 0), 0.13, hex(0xD02840))
            m.beam(P3(0, 0.5, 0), P3(1.1, 0.85, 0), 0.13, hex(0xD02840))
        case Self.lounger:
            m.box(0, 0.25, 0.2, 0.75, 0.16, 1.3, white, dye)
            m.beam(P3(0, 0.35, -0.4), P3(0, 0.95, -0.75), 0.3, white, dye)
            m.box(0, 0, 0.2, 0.6, 0.25, 1, cream)
        case Self.parasol:
            m.box(0, 0, 0, 0.12, 2.5, 0.12, cream)
            m.cylinder(0, 2.1, 0, 1.3, 0.08, 0.6, white, dye, n: 8)
        case Self.ball:
            m.box(0, 0, 0, 0.5, 0.3, 0.5, dark)
            m.box(0, 0.3, 0, 0.1, 2.2, 0.1, dark)
            m.dome(0, 2.8, 0, 0.5, 0.5, 0.5, hex(0xE8F4FF), Skin(.neon), n: 8, rows: 3)
            m.cylinder(0, 2.35, 0, 0.2, 0.5, 0.45, hex(0x90C8F0), Skin(.neon), n: 8)
        case Self.bubble: m.sprite(Art.bubble.rawValue, wide: 32, density: 11)
        case .person, Self.guests[0]: m.sprite(Art.guestA.rawValue, density: 8.5, frames: 2, turns: true)
        case Self.guests[1]: m.sprite(Art.guestB.rawValue, density: 8.5, frames: 2, turns: true)
        case Self.guests[2]: m.sprite(Art.guestC.rawValue, density: 8.5, frames: 2, turns: true)
        case Self.guests[3]: m.sprite(Art.guestD.rawValue, density: 8.5, frames: 2, turns: true)
        case .umbrella:
            m.box(0, 1.4, 0, 0.07, 1.3, 0.07, cream)
            m.cylinder(0, 2.4, 0, 0.95, 0.06, 0.5, white, dye, n: 8)
        case .car, .van:
            let h: Float = prop == .van ? 0.6 : 0.4
            for x in [-0.4, 0.4] as [Float] { m.box(x, 0, 0, 0.3, 0.3, 0.78, dark) }
            m.box(0, 0.16, 0, 1.4, 0.36, 0.7, white, dye)
            m.box(-0.1, 0.52, 0, 0.8, h, 0.6, hex(0x90D0F8), top: white, roof: dye)
            for x in [-0.5, 0.3] as [Float] { m.box(x, 0.52, 0, 0.1, h, 0.63, white, dye) }
            m.box(0.71, 0.25, 0, 0.04, 0.16, 0.6, hex(0xFFF4B0), Skin(.head))
            m.box(-0.71, 0.25, 0, 0.04, 0.16, 0.6, hex(0xE02020), Skin(.tail))
        case .bus:
            for x in [-0.9, 0.9] as [Float] { m.box(x, 0, 0, 0.4, 0.36, 0.86, dark) }
            m.box(0, 0.18, 0, 2.8, 0.5, 0.8, hex(0xE84848))
            m.box(0, 0.68, 0, 2.7, 0.4, 0.74, hex(0x90D0F8))
            m.box(0, 1.08, 0, 2.8, 0.2, 0.8, cream)
            for x in stride(from: Float(-1.3), to: 1.4, by: 0.65) { m.box(x, 0.68, 0, 0.12, 0.4, 0.8, hex(0xE84848)) }
            m.box(1.41, 0.3, 0, 0.04, 0.18, 0.6, hex(0xFFF4B0), Skin(.head))
        case .moto:
            for x in [-0.25, 0.25] as [Float] { m.box(x, 0, 0, 0.16, 0.16, 0.44, dark) }
            m.box(0, 0.12, 0, 0.7, 0.3, 0.4, hex(0xFFD830))
            m.box(0.22, 0.4, 0, 0.34, 0.34, 0.34, hex(0xFFD830))
            m.box(0.45, 0.48, 0, 0.16, 0.1, 0.22, hex(0xF07020))
        case .train:
            for x in [-1.7, -0.6, 0.6, 1.7] as [Float] { m.box(x, 0, 0, 0.5, 0.4, 1.05, dark) }
            m.box(0, 0.3, 0, 4.4, 0.9, 1, white, dye)
            for x in [-1.5, -0.5, 0.5, 1.5] as [Float] { m.box(x, 0.65, 0, 0.6, 0.4, 1.03, hex(0x90D0F8)) }
            m.box(0, 1.2, 0, 4.6, 0.18, 1.15, cream, under: true)
        case .helicopter:
            m.dome(0.1, 0.4, 0, 0.75, 0.5, 0.5, hex(0x48C068), n: 9, rows: 3)
            m.cylinder(0.1, 0.1, 0, 0.4, 0.7, 0.3, hex(0x309048), n: 9)
            m.box(0.6, 0.45, 0, 0.35, 0.3, 0.55, hex(0x90D0F8))
            m.box(-1.1, 0.5, 0, 1.3, 0.2, 0.2, hex(0xF8D048))
            m.box(-1.7, 0.45, 0, 0.25, 0.6, 0.12, hex(0xE84848))
        case .rotor: for k in 0..<2 { m.at(0, 0, 0, yaw: Float(k) * .pi / 2) { m.box(0, 1, 0, 2.6, 0.06, 0.26, hex(0xE84848), under: true) } }
        case .plane:
            // Folded paper.
            let (nose, tail, wing) = (P3(6, 0, 0), P3(-5, 0.4, 0), P3(-5, 1, 3.8))
            for s in [1, -1] as [Float] {
                let (w, k) = (P3(wing.x, wing.y, wing.z * s), P3(-5, 1, 0.5 * s))
                m.tri(nose, s > 0 ? w : k, s > 0 ? k : w, white)
                m.tri(nose, s > 0 ? k : w, s > 0 ? w : k, hex(0xD8DCE8))
                m.tri(nose, s > 0 ? k : tail - P3(0, 1.6, 0), s > 0 ? tail - P3(0, 1.6, 0) : k, hex(0xC8CCDC))
                m.tri(nose, s > 0 ? tail - P3(0, 1.6, 0) : k, s > 0 ? k : tail - P3(0, 1.6, 0), hex(0xE8ECF4))
            }
        case .kite: return Props.mesh(.kite)
        default: break
        }
        return m
    }

    override func cast(_ prop: Prop, _ instance: Instance, _ t: Float) -> (Prop, Instance)? {
        var i = instance
        let color = hex(bright[Int(wrap(i.extra.y * 1.7, 1) * 9) % 9])
        switch prop {
        case .person:
            i.tint = P4(color, 1)
            return (Self.guests[Int(wrap(i.extra.y * 0.61, 1) * 4) % 4], i)
        case .umbrella: i.tint = P4(color, i.tint.w)
        case .car, .van:
            if !chosen(i, 0.7) { return nil }
            i.tint = P4(color, i.tint.w * 1.3)
        case .bus: i.tint.w *= 1.15
        case .moto: i.tint.w *= 1.6
        case .vulture, .capybara: return nil
        default: break
        }
        return (prop, i)
    }
}

import CoreGraphics
import Foundation

/// The city seen from straight above, turned like the picture on the screen.
struct Chart {
    enum Ground: Int { case none, land, water, park, road, landmark }

    static let (width, height) = (80, 40)
    private static let scale: Float = Float(width) / 2 / (City.extent * Float(2).squareRoot())
    nonisolated(unsafe) private static var made: [SIMD2<Int>: [Ground]] = [:]

    /// Point of the chart where a place of the city falls, for a view turned by quarters.
    static func place(_ x: Float, _ z: Float, _ quarter: Int) -> P2 {
        let yaw = .pi / 4 + Float(quarter) * .pi / 2
        return P2(Float(width) / 2 + (x * sinf(yaw) - z * cosf(yaw)) * scale, Float(height) / 2 + (x * cosf(yaw) + z * sinf(yaw)) * scale / 2)
    }

    /// Place of the city under a point of the chart.
    static func ground(_ px: Float, _ py: Float, _ quarter: Int) -> P2? {
        let yaw = .pi / 4 + Float(quarter) * .pi / 2
        let (u, v) = ((px - Float(width) / 2) / scale, (py - Float(height) / 2) / scale * 2)
        let p = P2(u * sinf(yaw) + v * cosf(yaw), v * sinf(yaw) - u * cosf(yaw))
        return max(abs(p.x), abs(p.y)) <= City.extent ? p : nil
    }

    static func quarter(_ yaw: Float) -> Int { ((Int(((yaw - .pi / 4) / (.pi / 2)).rounded()) % 4) + 4) % 4 }

    /// What each point of the chart shows, row by row.
    static func read(_ index: Int, _ quarter: Int) -> [Ground] {
        if let ready = made[SIMD2(index, quarter)] { return ready }
        let town = Town.all[index]
        var out = [Ground](repeating: .none, count: width * height)
        for y in 0..<height {
            for x in 0..<width {
                guard let p = ground(Float(x) + 0.5, Float(y) + 0.5, quarter) else { continue }
                let water = town.sea?(p.x, p.y) == true || town.water.contains { $0.grown(5).contains(p.x, p.y) }
                out[y * width + x] = water ? .water : town.parks.contains { $0.contains(p.x, p.y) } ? .park : .land
            }
        }
        func mark(_ x: Float, _ z: Float, _ kind: Ground) {
            let p = place(x, z, quarter)
            let (i, j) = (Int(p.x), Int(p.y))
            if i >= 0, j >= 0, i < width, j < height, out[j * width + i] != .none { out[j * width + i] = kind }
        }
        for road in town.avenues where road.half >= 4.5 {
            for k in stride(from: -City.extent, through: City.extent, by: 3) {
                let p = road.alongX ? P2(k, road.center) : P2(road.center, k)
                if town.sea?(p.x, p.y) != true { mark(p.x, p.y, .road) }
            }
        }
        for place in town.places { mark(place.x, place.z, .landmark) }
        made[SIMD2(index, quarter)] = out
        return out
    }
}

/// The name of the piece in tall strokes: how far each point is from the nearest one.
struct Logo {
    static let shared = Logo()
    static let pad = 7
    /// Strokes of each letter in a cell of one by three, with y down.
    static let letters: [[[P2]]] = [
        [[P2(0.95, 0.5), P2(0.55, 0), P2(0.08, 0.55), P2(0.08, 2.5), P2(0.5, 3), P2(0.95, 2.45), P2(0.95, 1.55), P2(0.45, 1.75)]],
        [[P2(0.02, 3), P2(0.5, 0), P2(0.98, 3)], [P2(0.08, 2.15), P2(0.92, 1.9)]],
        [[P2(0.1, 3), P2(0.1, 0.05), P2(0.92, 0.62), P2(0.12, 1.55), P2(0.98, 3)]],
        [[P2(0.5, 0), P2(0.95, 0.62), P2(0.95, 2.38), P2(0.5, 3), P2(0.05, 2.38), P2(0.05, 0.62), P2(0.5, 0)], [P2(0.5, 1.2), P2(0.5, 1.8)]],
        [[P2(0.02, 3), P2(0.5, 0), P2(0.98, 3)], [P2(0.08, 1.9), P2(0.92, 2.15)]],
    ]
    let width, height: Int
    private let far: [Float]

    private init() {
        let picture = Plate.title(height: 60, hard: true)
        (width, height) = (picture.width + Logo.pad * 2, picture.height + Logo.pad * 2)
        var bytes = [UInt8](repeating: 0, count: picture.width * picture.height * 4)
        CGContext(
            data: &bytes, width: picture.width, height: picture.height, bitsPerComponent: 8, bytesPerRow: picture.width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!.draw(picture, in: CGRect(x: 0, y: 0, width: picture.width, height: picture.height))
        var far = [Float](repeating: 99, count: width * height)
        for y in 0..<picture.height {
            for x in 0..<picture.width where bytes[(y * picture.width + x) * 4 + 3] > 127 {
                for dy in -6...6 {
                    for dx in -6...6 {
                        let i = (y + Logo.pad + dy) * width + x + Logo.pad + dx
                        far[i] = min(far[i], hypotf(Float(dx), Float(dy)))
                    }
                }
            }
        }
        self.far = far
    }

    func distance(_ x: Int, _ y: Int) -> Float { x >= 0 && y >= 0 && x < width && y < height ? far[y * width + x] : 99 }
    /// Which of the five letters a column belongs to.
    func letter(_ x: Int) -> Int { min(4, max(0, (x - Logo.pad) * 5 / (width - Logo.pad * 2))) }
}

/// Pictures of twelve by twelve for the maps, and the pointers.
enum Icon {
    static func color(_ mark: Character) -> Int? {
        switch mark {
        case "K": 0x181420
        case "W": 0xFFFFFF
        case "g": 0x8C8C94
        case "G": 0x55555F
        case "l": 0xC4C4CC
        case "r": 0xD8342C
        case "R": 0x8E1A1C
        case "o": 0xF08A2C
        case "y": 0xFFD84A
        case "n": 0x3E9A3C
        case "N": 0x1F5F2C
        case "b": 0x3C78D8
        case "B": 0x2A4C9C
        case "c": 0x6FD8F0
        case "p": 0xE04CC0
        case "v": 0x6A3CA8
        case "t": 0xC89A60
        case "T": 0x7A5232
        default: nil
        }
    }

    static let maps: [[String]] = [
        ["....llll....", "..llWWWWl...", ".lWWWWWWWWl.", ".gllllllllg.", "..c..c..c...", ".c..c..c..c.", "rrrrrrrrrrrr", "rGGGGGGGGGGr", "rlGlGlGlGlGr", "r..........r", "r..........r", "r..........r"],
        ["..b......b..", "..b......b..", ".bBb....bBb.", ".bBb.bb.bBb.", "bBBBbBBbBBBb", ".gGgbBBbgGg.", ".gGbBBBBbGg.", ".gyggggggyg.", ".goggyygggo.", ".gggyooyggg.", ".gGgyRRyggG.", ".gggyRRyggg."],
        [".....yyy....", ".....y......", ".....W......", "....rWr.....", "...rrWrr....", "..rrWWWrr...", ".rrWWrWWrr..", "rrWWrrrWWrr.", "WrWrWrWrWrW.", ".WrWKKKWrW..", ".WrWKKKWrW..", ".WrWKKKWrW.."],
        [".....c......", "...bbcb.....", "...bWbW..rr.", ".llbbbb..rr.", ".lGbWbW.rry.", ".llbbbb.rrr.", ".lGbWbWrryr.", ".llbbbbrrrr.", ".lGbWbWryrr.", ".llbbbbrrrr.", "TTTTTTTTTTTT", ".tttttttttt."],
        ["........pp..", ".......pppp.", ".v.....pppp.", ".v......pp..", "vvv..vvv....", "vcv..vcv....", "vvv.vvvvv.v.", "vcv.vcvcv.vv", "vvvpppppppvv", "vcv.vcvcv.vc", "vvv.vvvvv.vv", "cccccccccccc"],
        ["t..........t", "tt........tt", ".tttWWWWttt.", "...WWWWWW...", "...WGWWGW...", "...WGWWGW...", "...WWWWWW...", "....WWWW....", "....WllW....", "....WllW....", "....WGGW....", ".....WW....."],
        ["......bbbbb.", ".TTTTbWWWWWb", "TTTTTbWGWGWb", "TtttTbWWWWWb", "tGtGt.bbbbb.", "tttttb......", ".ttt........", ".yyyy.......", "yyyyyy......", "tyyyyt......", ".bbbb.......", ".b..b......."],
        ["..n......n..", "...n....n...", "....nnnn....", "...nGnnGn...", "....nnnn....", ".n...nn...n.", "..nnnnnnnn..", ".....nn.....", "..nnnnnnnn..", ".n..nnnn..n.", "n..nnnnnn..n", "....nnnn...."],
        ["..llllllll..", "..lWWWWWWl..", "..lWNNNNWl..", "..lWNnnNWl..", "..lWNnnNWl..", "..lWNNNNWl..", "..lWWWWWWl..", "..lWGWWWrl..", "..lGGGrWWl..", "..lWGWWWWl..", "..lWWWGWGl..", "..llllllll.."],
        [".....gg.....", "....gggg....", "...gyyyyg...", "...gyWWyg...", "...gyWWyg...", "....gyyg....", "....gggg....", ".....gg.....", "...gggggg...", ".....gg.....", ".....gg.....", "....gggg...."],
    ]

    static let rain = [".lll...", "lWWWll.", "WWWWWWl", ".......", "c.c.c..", ".c.c.c."]
    static let (sun, moon) = (["..y.y.y..", "...yyy...", "y.yyyyy.y", ".yyWWyyy.", "yyyWyyyyy", ".yyyyyyy.", "y.yyyyy.y", "...yyy...", "..y.y.y.."], ["...lll...", ".llWWW...", ".lWWW....", "lWWW.....", "lWWW.....", "lWWWW....", ".lWWWW..l", ".llWWWWl.", "...lll..."])

    static let arrow = ["K..........", "KK.........", "KWK........", "KWWK.......", "KWWWK......", "KWWWWK.....", "KWWWWWK....", "KWWWWWWK...", "KWWWWWWWK..", "KWWWWKKKKK.", "KWKWWK.....", "KK.KWWK....", "K..KWWK....", "....KWWK...", "....KKK...."]
    static let hand = [".....KK.......", "....KWWK......", "....KWWK......", "....KWWK......", "....KWWKKK....", "....KWWKWWKKK.", "..K.KWWKWWKWWK", ".KWKKWWWWWWWWK", ".KWWKWWWWWWWWK", "..KWWWWWWWWWWK", "...KWWWWWWWWWK", "...KWWWWWWWWK.", "....KyyyyyyyK.", "....KyyyyyyyK.", "....KKKKKKKKK."]
    static let fist = ["..............", "..............", "..............", "..............", "....KKKKKKK...", "...KWWKWWKWKK.", "..KKWWKWWKWKWK", ".KWKWWWWWWWWWK", ".KWWWWWWWWWWWK", "..KWWWWWWWWWWK", "...KWWWWWWWWWK", "...KWWWWWWWWK.", "....KyyyyyyyK.", "....KyyyyyyyK.", "....KKKKKKKKK."]
}

/// How the controls of a style are drawn.
class Face {
    static let all: [Face] = [Enamel(), Stone(), Booth(), Toolbox(), Glass(), Rust(), Bubble(), OneBit(), Pocket(), Paper()]

    /// Alphabets of the words, of the keys and of names.
    var letters: Letters { .plain }
    var keys: Letters { letters }
    var loud: Letters { .bold }
    /// Width of the border, and height of the strip on top of a window.
    var edge: Int { 4 }
    var head: Int { 0 }
    var ink: Int { 0xFFFFFF }
    var faint: Int { 0x9FB4DC }
    /// Colours of names and of the recording light, and of the shade around the view on the map.
    var strong: Int { ink }
    var alarm: Int { 0xFF4030 }
    var halo: Int { 0x000000 }
    /// Colours of `Chart.Ground` and of the frame around the current view.
    var chart: [Int?] { [nil, 0x1D3C86, 0x86B8EA, 0x3C8C6C, 0x5A7AC0, 0xFFFFFF] }
    var view: Int { 0xFFD45C }
    var pointer: (art: [String], fill: Int, line: Int, cuff: Int) { (Icon.arrow, 0xFFFFFF, 0x0E2A6B, 0xFFD45C) }

    func tone(_ color: Int) -> Int { color }
    func panel(_ c: Sheet, _ b: Box) {}
    func window(_ c: Sheet, _ b: Box) { panel(c, b) }
    func slot(_ c: Sheet, _ b: Box, _ i: Int, on: Bool, near: Bool) {}
    func cap(_ c: Sheet, _ b: Box, on: Bool) -> Int { ink }
    /// Marks a line of the menu and returns the colour of its words.
    func line(_ c: Sheet, _ b: Box, chosen: Bool) -> Int { chosen ? view : ink }
    func step(_ c: Sheet, _ b: Box, full: Bool, chosen: Bool) { c.fill(b, full ? (chosen ? view : ink) : faint, full ? 1 : 0.35) }
    func clock(_ c: Sheet, _ b: Box, _ hour: Float, _ garoa: Float) {}
    func logo(_ c: Sheet, _ logo: Logo) {}

    func word(_ c: Sheet, _ text: String, _ x: Int, _ y: Int, _ color: Int? = nil, bold: Bool = false) { c.text(text, x, y, bold ? loud : letters, color ?? ink) }

    func map(_ c: Sheet, _ b: Box, _ ground: [Chart.Ground]) {
        for y in 0..<Chart.height { for x in 0..<Chart.width { if let color = chart[ground[y * Chart.width + x].rawValue] { c.dot(b.x + x, b.y + y, color) } } }
    }

    func icon(_ c: Sheet, _ i: Int, _ x: Int, _ y: Int, on: Bool) { c.sprite(Icon.maps[i], x, y) { Icon.color($0).map(self.tone) } }
    func number(_ c: Sheet, _ i: Int, _ b: Box, _ color: Int) { c.points(Letters.tiny("\((i + 1) % 10)"), b.x + (b.w - 3) / 2, b.bottom - 6, color) }
    func rain(_ c: Sheet, _ b: Box, _ garoa: Float) { if garoa > 0.3 { c.sprite(Icon.rain, b.right - 8, b.y + (b.h - 6) / 2) { Icon.color($0).map(self.tone) } } }

    static func day(_ hour: Float) -> Bool { hour > 5.8 && hour < 18.6 }
    static func time(_ hour: Float) -> String { String(format: "%02d:%02d", Int(hour) % 24, Int((hour - hour.rounded(.down)) * 6) * 10) }
    static func light(_ color: Int) -> Float { Float((color >> 16) & 255) * 0.3 / 255 + Float((color >> 8) & 255) * 0.59 / 255 + Float(color & 255) * 0.11 / 255 }
    static func blend(_ a: Int, _ b: Int, _ t: Float) -> Int {
        [16, 8, 0].reduce(0) { sum, shift in sum | Int(Float((a >> shift) & 255) + (Float((b >> shift) & 255) - Float((a >> shift) & 255)) * clamp(t)) << shift }
    }

    /// Numbers of seven segments, four by seven.
    static func segments(_ c: Sheet, _ text: String, _ x: Int, _ y: Int, _ lit: Int, _ off: Int) {
        let shapes: [Character: Int] = ["0": 0x3F, "1": 0x06, "2": 0x5B, "3": 0x4F, "4": 0x66, "5": 0x6D, "6": 0x7D, "7": 0x07, "8": 0x7F, "9": 0x6F]
        var x = x
        for letter in text {
            guard let shape = shapes[letter] else {
                c.dot(x, y + 3, lit)
                c.dot(x, y + 7, lit)
                x += 2
                continue
            }
            for (i, b) in [Box(x + 1, y, 3, 1), Box(x + 4, y + 1, 1, 4), Box(x + 4, y + 6, 1, 4), Box(x + 1, y + 10, 3, 1), Box(x, y + 6, 1, 4), Box(x, y + 1, 1, 4), Box(x + 1, y + 5, 3, 1)].enumerated() { c.fill(b, shape >> i & 1 == 1 ? lit : off) }
            x += 6
        }
    }

    /// Hand of a clock, from the centre outwards. A full turn is one.
    static func hand(_ c: Sheet, _ x: Int, _ y: Int, _ turn: Float, _ length: Float, _ color: Int) {
        c.line(x, y, x + Int((sinf(turn * tau) * length).rounded()), y - Int((cosf(turn * tau) * length).rounded()), color)
    }
}

/// Blue enamel of the street signs.
final class Enamel: Face {
    private let (blue, deep) = (0x0E2A6B, 0x091C4C)
    override var edge: Int { 5 }
    override var ink: Int { 0xE6EEFB }
    override var strong: Int { 0xFFFFFF }

    override func panel(_ c: Sheet, _ b: Box) {
        c.fill(b, blue, 0.94)
        c.cut(b, 1)
        c.frame(b.inset(2), 0xFFFFFF, 0.9, corner: 1)
    }

    override func slot(_ c: Sheet, _ b: Box, _ i: Int, on: Bool, near: Bool) {
        c.fill(b, on ? 0xF4F7FD : deep)
        c.cut(b, 1)
        if on { c.frame(b, view, corner: 1) } else if near { c.frame(b, faint, corner: 1) }
        icon(c, i, b.x + 2, b.y + 2, on: on)
        number(c, i, b, on ? blue : faint)
    }

    override func cap(_ c: Sheet, _ b: Box, on: Bool) -> Int {
        c.fill(b, on ? view : 0xF4F7FD)
        c.fill(b.x, b.bottom - 1, b.w, 1, on ? 0xC08A1C : 0x8FA6D4)
        c.cut(b, 1)
        return blue
    }

    override func line(_ c: Sheet, _ b: Box, chosen: Bool) -> Int {
        if chosen {
            c.fill(b, 0xFFFFFF)
            c.cut(b, 1)
        }
        return chosen ? blue : ink
    }

    override func step(_ c: Sheet, _ b: Box, full: Bool, chosen: Bool) { c.fill(b, full ? (chosen ? blue : 0xFFFFFF) : chosen ? 0xB4C4E4 : 0x2C4C98) }

    override func clock(_ c: Sheet, _ b: Box, _ hour: Float, _ garoa: Float) {
        c.sprite(Face.day(hour) ? Icon.sun : Icon.moon, b.x + 2, b.y + 3) { Icon.color($0) }
        c.text(Face.time(hour), b.x + 17, b.y + 4, .bold, 0xFFFFFF)
        rain(c, b, garoa)
    }

    override func logo(_ c: Sheet, _ logo: Logo) {
        c.each(c.box, 0x061234, 0.5) { logo.distance($0 - 2, $1 - 3) < 2.5 }
        c.each(c.box, blue) { logo.distance($0, $1) < 3.1 }
        c.each(c.box, 0xF8F6EE) { logo.distance($0, $1) < 1.1 }
    }
}

/// Carved stone with bronze trim.
final class Stone: Face {
    private let (stone, light, dark, bronze, gold) = (0x2E2925, 0x5E5347, 0x0E0B09, 0x7E5F2E, 0xD8B056)
    override var letters: Letters { .serif }
    override var loud: Letters { .serif }
    override var edge: Int { 6 }
    override var ink: Int { 0xCDBE9E }
    override var faint: Int { 0x8A7A60 }
    override var chart: [Int?] { [nil, 0x5C4C3A, 0x34607E, 0x4C6238, 0xB0905A, 0xF0583A] }
    override var strong: Int { 0xD8B056 }
    override var alarm: Int { 0xE03A20 }
    override var view: Int { 0xE8C060 }
    override var pointer: (art: [String], fill: Int, line: Int, cuff: Int) { (Icon.hand, 0x9C968C, 0x120E0C, 0x8A1C14) }

    private func rock(_ c: Sheet, _ b: Box, _ base: Int) {
        c.fill(b, base)
        c.each(b, light, 0.35) { Sheet.hash($0 / 2, $1) % 100 < 9 }
        c.each(b, dark, 0.45) { Sheet.hash($0, $1 / 2 + 9) % 100 < 13 }
    }

    override func panel(_ c: Sheet, _ b: Box) {
        rock(c, b, stone)
        c.bevel(b, light, dark)
        c.frame(b.inset(2), dark)
        c.frame(b.inset(3), bronze)
        for (x, y) in [(b.x + 1, b.y + 1), (b.right - 6, b.y + 1), (b.x + 1, b.bottom - 6), (b.right - 6, b.bottom - 6)] {
            c.fill(x, y, 5, 5, dark)
            c.fill(x + 1, y + 1, 3, 3, bronze)
            c.fill(x + 1, y + 1, 2, 2, gold)
        }
    }

    override func slot(_ c: Sheet, _ b: Box, _ i: Int, on: Bool, near: Bool) {
        c.fill(b, on ? 0x6E120E : 0x100D0B)
        if on { c.each(b.inset(1), 0x9C2016) { abs($0 - b.x - 7) + abs($1 - b.y - 8) < 8 } }
        c.bevel(b, on ? gold : dark, on ? bronze : light)
        if near && !on { c.frame(b, bronze) }
        icon(c, i, b.x + 2, b.y + 2, on: on)
        number(c, i, b, on ? gold : faint)
    }

    override func cap(_ c: Sheet, _ b: Box, on: Bool) -> Int {
        c.fill(b, on ? 0x7A1610 : 0x4A4138)
        c.bevel(b, on ? 0xC04A30 : 0x7A6C5C, 0x120E0B)
        return on ? 0xFFDC8A : gold
    }

    override func word(_ c: Sheet, _ text: String, _ x: Int, _ y: Int, _ color: Int?, bold: Bool) { c.text(text, x, y, .serif, color ?? ink, shadow: 0x0A0807) }

    override func line(_ c: Sheet, _ b: Box, chosen: Bool) -> Int {
        guard chosen else { return ink }
        for x in b.x..<b.right {
            let t = 1 - abs(Float(x - b.x) / Float(b.w) * 2 - 1)
            c.fill(x, b.y, 1, b.h, 0x8A1810, min(1, t * 2.4))
            c.dot(x, b.y, gold, min(1, t * 1.6))
            c.dot(x, b.bottom - 1, gold, min(1, t * 1.6))
        }
        return 0xFFE2A0
    }

    override func step(_ c: Sheet, _ b: Box, full: Bool, chosen: Bool) {
        c.fill(b, full ? 0xA8241A : 0x161210)
        if full { c.fill(b.x, b.y, b.w, 2, 0xE05A40) }
        c.fill(b.x, b.bottom - 1, b.w, 1, dark)
    }

    private func orb(_ c: Sheet, _ x: Int, _ y: Int, _ level: Float, _ liquid: Int, _ glint: Int) {
        c.disc(x, y, 7.3, dark)
        c.disc(x, y, 6.6, bronze)
        c.disc(x, y, 5.6, 0x0C0A0A)
        let top = y + 6 - Int((level * 11).rounded())
        c.each(Box(x - 6, top, 13, y + 7 - top), liquid) { hypotf(Float($0 - x), Float($1 - y)) <= 5.6 }
        c.each(Box(x - 6, top, 13, 1), glint) { hypotf(Float($0 - x), Float($1 - y)) <= 5.6 }
        c.fill(x - 3, y - 4, 2, 2, 0xFFFFFF, 0.5)
        c.dot(x - 4, y - 2, 0xFFFFFF, 0.35)
    }

    override func clock(_ c: Sheet, _ b: Box, _ hour: Float, _ garoa: Float) {
        orb(c, b.x + 8, b.y + 7, 0.15 + 0.85 * max(0, sinf((hour - 6) / 24 * tau) * 0.5 + 0.5), 0xA01C14, 0xF07048)
        orb(c, b.right - 9, b.y + 7, garoa, 0x1E3E94, 0x70A0F0)
        let time = Face.time(hour)
        word(c, time, b.x + (b.w - Letters.serif.width(time)) / 2, b.y + 4, gold, bold: true)
    }

    override func logo(_ c: Sheet, _ logo: Logo) {
        c.each(c.box, 0x050302, 0.7) { logo.distance($0 - 1, $1 - 3) < 3.6 }
        c.each(c.box, 0x0A0706) { logo.distance($0, $1) < 3.2 }
        for y in 0..<c.height {
            let t = Float(y) / Float(c.height)
            for x in 0..<c.width where logo.distance(x, y) < 1.6 {
                let edge = logo.distance(x - 1, y - 1) > 1.6
                let base = t < 0.45 ? Face.blend(0xF4DC94, 0xB07A2C, t / 0.45) : Face.blend(0xB4401C, 0x5A0E0A, (t - 0.45) / 0.55)
                c.dot(x, y, edge ? Face.blend(base, 0xFFF4CC, 0.6) : Sheet.hash(x, y) % 9 == 0 ? Face.blend(base, 0, 0.4) : base)
            }
        }
    }
}

/// Painted wood of a ticket booth.
final class Booth: Face {
    private let (sand, light, dark, line) = (0xCDB07C, 0xF2E0B4, 0x8C6C3E, 0x4A3418)
    override var edge: Int { 4 }
    override var head: Int { 12 }
    override var ink: Int { 0x3E2812 }
    override var faint: Int { 0x8C6C3E }
    override var chart: [Int?] { [nil, 0x8ECB5A, 0x4AA4E4, 0x3E9038, 0xF0E2BC, 0xE0382C] }
    override var strong: Int { 0x9C1E1C }
    override var alarm: Int { 0xD81C1C }
    override var halo: Int { 0x4A3418 }
    override var view: Int { 0xFFFFFF }
    override var pointer: (art: [String], fill: Int, line: Int, cuff: Int) { (Icon.arrow, 0xFFE27A, 0x4A3418, 0xD8342C) }

    override func panel(_ c: Sheet, _ b: Box) {
        c.fill(b, sand)
        c.each(b, light, 0.3) { x, y in (y / 3 + x / 17) % 3 == 0 && Sheet.hash(x / 5, y) % 3 == 0 }
        c.frame(b, line)
        c.bevel(b.inset(1), light, dark)
        c.frame(b.inset(2), sand)
    }

    override func window(_ c: Sheet, _ b: Box) {
        panel(c, b)
        let strip = Box(b.x + 2, b.y + 2, b.w - 4, head)
        c.fill(strip, 0x2E8A46)
        c.bevel(strip, 0x7CCB74, 0x14542A)
        for x in stride(from: strip.x + 4, to: strip.right - 4, by: 2) { for y in stride(from: 3, to: head - 3, by: 2) { c.dot(x, strip.y + y, 0x14542A) } }
        let title = "bilheteria"
        let width = Letters.bold.width(title)
        let x = strip.x + (strip.w - width) / 2
        c.fill(x - 4, strip.y + 1, width + 8, head - 2, 0x2E8A46)
        c.text(title, x, strip.y + 2, .bold, 0xFFFFFF, shadow: 0x14542A)
    }

    // Sand on sand would hide the horns.
    override func tone(_ color: Int) -> Int { color == 0xC89A60 ? 0x8A5A2C : color }

    override func slot(_ c: Sheet, _ b: Box, _ i: Int, on: Bool, near: Bool) {
        c.fill(b, on ? 0xF8F0D8 : near ? 0xE6CC98 : 0xBC9C66)
        c.bevel(b, on ? dark : light, on ? light : dark)
        if on { c.fill(b.x + 1, b.bottom - 7, b.w - 2, 6, 0xD8342C) }
        icon(c, i, b.x + 2, b.y + 2, on: on)
        number(c, i, b, on ? 0xFFFFFF : line)
    }

    override func cap(_ c: Sheet, _ b: Box, on: Bool) -> Int {
        c.fill(b, on ? 0x2E8A46 : 0xF0DCAC)
        c.bevel(b, on ? 0x14542A : 0xFFF8E0, on ? 0x7CCB74 : 0x8C6C3E)
        return on ? 0xFFFFFF : 0x5A3A18
    }

    override func line(_ c: Sheet, _ b: Box, chosen: Bool) -> Int {
        guard chosen else { return ink }
        c.fill(b, 0xD8342C)
        c.bevel(b, 0xFF8A70, 0x8E1A1C)
        return 0xFFFFFF
    }

    override func step(_ c: Sheet, _ b: Box, full: Bool, chosen: Bool) { c.fill(b, full ? 0xFFD23C : chosen ? 0x9C1E1C : 0xAE8E58); if full { c.fill(b.x, b.bottom - 1, b.w, 1, 0xC8841C) } }

    /// A wheel that turns once a day.
    override func clock(_ c: Sheet, _ b: Box, _ hour: Float, _ garoa: Float) {
        let (x, y) = (b.x + 8, b.y + 7)
        c.line(x, y, x - 4, b.bottom - 1, line)
        c.line(x, y, x + 4, b.bottom - 1, line)
        c.each(Box(x - 6, y - 6, 13, 13), 0x7A5A30) { abs(hypotf(Float($0 - x), Float($1 - y)) - 5) < 0.5 }
        for k in 0..<8 {
            let a = (Float(k) / 8 + hour / 24) * tau
            let (px, py) = (x + Int((sinf(a) * 5.6).rounded()), y - Int((cosf(a) * 5.6).rounded()))
            c.fill(px - 1, py - 1, 2, 2, [0xD8342C, 0x3C78D8, 0xFFD23C, 0x2E8A46][k % 4])
        }
        c.text(Face.time(hour), b.x + 20, b.y + 4, .bold, ink, shadow: light)
        rain(c, b, garoa)
    }

    override func logo(_ c: Sheet, _ logo: Logo) {
        c.each(c.box, line) { logo.distance($0, $1 - 2) < 3.8 }
        c.each(c.box, 0xFFFFFF) { logo.distance($0, $1) < 3.1 }
        let colors = [0xD8342C, 0xF08A2C, 0x2E9A46, 0x3C78D8, 0xC83CA0]
        for y in 0..<c.height { for x in 0..<c.width where logo.distance(x, y) < 1.7 { c.dot(x, y, logo.distance(x, y - 1) > 1.7 ? Face.blend(colors[logo.letter(x)], 0xFFFFFF, 0.5) : colors[logo.letter(x)]) } }
    }
}

/// Grey tool palette with hard edges.
final class Toolbox: Face {
    private let (grey, dark, navy) = (0xC0C0C0, 0x707070, 0x000080)
    override var edge: Int { 4 }
    override var head: Int { 11 }
    override var ink: Int { 0x000000 }
    override var faint: Int { 0x707070 }
    override var chart: [Int?] { [nil, 0x9A6E44, 0x2858C0, 0x2E7A34, 0x303030, 0xFFE040] }
    override var strong: Int { 0x000080 }
    override var alarm: Int { 0xD00000 }
    override var view: Int { 0xFFFFFF }
    override var pointer: (art: [String], fill: Int, line: Int, cuff: Int) { (Icon.arrow, 0xFFFFFF, 0x000000, 0x808080) }

    override func panel(_ c: Sheet, _ b: Box) {
        c.fill(b, grey)
        c.frame(b, 0x000000)
        c.bevel(b.inset(1), 0xFFFFFF, dark)
    }

    override func window(_ c: Sheet, _ b: Box) {
        panel(c, b)
        c.fill(b.x + 2, b.y + 2, b.w - 4, head - 1, navy)
        let close = Box(b.x + 3, b.y + 3, 9, 8)
        c.fill(close, grey)
        c.bevel(close, 0xFFFFFF, dark)
        c.fill(close.x + 2, close.y + 3, 5, 2, 0x000000)
        let title = "prefeitura"
        c.text(title, b.x + 12 + (b.w - 12 - Letters.bold.width(title)) / 2, b.y + 4, .bold, 0xFFFFFF)
    }

    override func slot(_ c: Sheet, _ b: Box, _ i: Int, on: Bool, near: Bool) {
        c.fill(b, on ? 0xFFFFFF : near ? 0xDCDCDC : grey)
        if on { c.each(b, grey) { ($0 + $1) % 2 == 0 } }
        c.frame(b, 0x000000)
        c.bevel(b.inset(1), on ? dark : 0xFFFFFF, on ? 0xFFFFFF : dark)
        icon(c, i, b.x + 2, b.y + 2, on: on)
        number(c, i, b, on ? 0xC00000 : 0x000000)
    }

    override func cap(_ c: Sheet, _ b: Box, on: Bool) -> Int {
        c.fill(b, on ? 0xFFE040 : 0xD4D4D4)
        c.bevel(b, on ? 0x806000 : 0xFFFFFF, on ? 0xFFFFFF : 0x404040)
        return 0x000000
    }

    override func line(_ c: Sheet, _ b: Box, chosen: Bool) -> Int {
        if chosen { c.fill(b, navy) }
        return chosen ? 0xFFFFFF : 0x000000
    }

    override func step(_ c: Sheet, _ b: Box, full: Bool, chosen: Bool) {
        c.fill(b, full ? (chosen ? 0x40D040 : 0x208020) : chosen ? 0x3030A0 : 0xA0A0A0)
        if !chosen { c.fill(b.x, b.y, b.w, 1, full ? 0x70D070 : 0x808080) }
    }

    override func clock(_ c: Sheet, _ b: Box, _ hour: Float, _ garoa: Float) {
        let glass = Box(b.x + 1, b.y + 1, 32, 14)
        c.fill(glass, 0xA8B890)
        c.bevel(glass, 0x404040, 0xFFFFFF)
        Face.segments(c, Face.time(hour), glass.x + 3, glass.y + 2, 0x182010, 0x98A880)
        c.sprite(Face.day(hour) ? Icon.sun : Icon.moon, b.x + 41, b.y + 3) { $0 == "y" ? 0xC87800 : $0 == "l" ? 0x505070 : $0 == "W" ? 0xFFE040 : nil }
        if garoa > 0.3 { c.sprite(Icon.rain, b.right - 9, b.y + 4) { $0 == "c" ? 0x0000C0 : $0 == "." ? nil : 0x505050 } }
    }

    override func logo(_ c: Sheet, _ logo: Logo) {
        c.each(c.box, 0x000000) { x, y in logo.distance(x, y) < 3.1 || logo.distance(x - 1, y - 1) < 3.1 || logo.distance(x - 2, y - 2) < 3.1 }
        for y in 0..<c.height {
            let t = Float(y) / Float(c.height)
            for x in 0..<c.width where logo.distance(x, y) < 1.8 {
                // Chrome: sky above, earth below, with a hard horizon.
                let base = t < 0.5 ? Face.blend(0x2048C0, 0xF0F8FF, t * 2) : Face.blend(0x50341C, 0xE8C890, t * 2 - 1)
                c.dot(x, y, logo.distance(x - 1, y - 1) > 1.8 ? 0xFFFFFF : base)
            }
        }
    }
}

/// Dark glass with lines of light.
final class Glass: Face {
    private let (night, cyan, pink) = (0x0A0622, 0x3CE8F4, 0xFF2E8C)
    override var letters: Letters { .wide }
    override var loud: Letters { .wide }
    override var edge: Int { 5 }
    override var ink: Int { 0x9CF0F8 }
    override var faint: Int { 0x3C6C98 }
    override var chart: [Int?] { [nil, 0x1C1650, 0x1E6CC0, 0x147868, 0x4A40A8, 0xFF5CA8] }
    override var strong: Int { 0xFFFFFF }
    override var view: Int { 0xFFFFFF }
    override var pointer: (art: [String], fill: Int, line: Int, cuff: Int) { (Icon.arrow, 0x0A0622, 0x3CE8F4, 0xFF2E8C) }

    override func panel(_ c: Sheet, _ b: Box) {
        let glass = b.inset(1)
        c.fill(glass, night, 0.84)
        c.each(glass, 0x000000, 0.18) { $1 % 2 == 0 }
        c.cut(glass, 4)
        c.frame(b, cyan, 0.16, corner: 5)
        c.frame(glass, 0x1E6C98, corner: 4)
        let long = min(46, glass.w / 3)
        for (x, y, w) in [(glass.x + 4, glass.y, long), (glass.right - 4 - long, glass.bottom - 1, long)] { c.fill(x, y, w, 1, cyan) }
        c.fill(glass.right - 14, glass.y, 8, 2, pink)
        c.fill(glass.x + 6, glass.bottom - 2, 8, 2, pink)
    }

    override func slot(_ c: Sheet, _ b: Box, _ i: Int, on: Bool, near: Bool) {
        c.fill(b, on ? 0x4A0C3C : 0x140E38)
        c.frame(b, on ? pink : near ? cyan : 0x2C3C78, corner: 1)
        if on {
            c.frame(Box(b.x - 1, b.y - 1, b.w + 2, b.h + 2), pink, 0.35, corner: 2)
            c.fill(b.x + 3, b.bottom - 1, b.w - 6, 1, 0xFFFFFF)
        }
        icon(c, i, b.x + 2, b.y + 2, on: on)
        number(c, i, b, on ? 0xFFFFFF : 0x6CA0C8)
    }

    override func tone(_ color: Int) -> Int { Face.light(color) < 0.3 ? Face.blend(color, 0x8060E0, 0.45) : color }

    override func cap(_ c: Sheet, _ b: Box, on: Bool) -> Int {
        if on { c.fill(b, pink) } else { c.fill(b, 0x1A3C64, 0.8) }
        c.cut(b, 1)
        if !on { c.fill(b.x + 1, b.bottom - 1, b.w - 2, 1, 0x3C9CC0) }
        return on ? 0x1A0418 : 0xFFFFFF
    }

    override func line(_ c: Sheet, _ b: Box, chosen: Bool) -> Int {
        guard chosen else { return ink }
        for x in b.x..<b.right { c.fill(x, b.y, 1, b.h, pink, 0.85 * (1 - Float(x - b.x) / Float(b.w) * 0.8)) }
        c.fill(b.x, b.y, 2, b.h, 0xFFFFFF)
        return 0xFFFFFF
    }

    override func step(_ c: Sheet, _ b: Box, full: Bool, chosen: Bool) { for x in b.x..<b.right { for y in b.y..<b.bottom where (b.bottom - y) <= b.h { c.dot(x + (b.bottom - y) / 4, y, full ? (chosen ? 0xFFFFFF : cyan) : 0x2C3C78) } } }

    override func clock(_ c: Sheet, _ b: Box, _ hour: Float, _ garoa: Float) {
        Face.segments(c, Face.time(hour), b.x + 3, b.y + 3, 0xFF5CA8, 0x2C1448)
        // The day as a row of lights.
        for k in 0..<12 { c.fill(b.x + 37 + k * 3, b.y + 7, 2, 3, Int(hour / 2) == k ? 0xFFFFFF : Int(hour / 2) > k ? 0x2CA8C8 : 0x1C2C60) }
        if garoa > 0.3 { for k in 0..<9 { c.fill(b.x + 38 + k * 4, b.y + 2 + k * 5 % 3, 1, 2, 0x3C9CC0) } }
    }

    override func logo(_ c: Sheet, _ logo: Logo) {
        for y in 0..<c.height {
            for x in 0..<c.width {
                let d = logo.distance(x, y)
                if d < 6 { c.dot(x, y, pink, 0.42 * (1 - d / 6)) }
                if d < 1.6 { c.dot(x, y, y % 4 == 3 ? 0xC81C78 : pink) }
                if d < 0.5 { c.dot(x, y, y > c.height / 2 && y % 4 == 3 ? 0xFFA0D0 : 0xFFF0F8) }
            }
        }
        c.each(c.box, cyan, 0.8) { x, y in logo.distance(x, y) >= 1.6 && logo.distance(x - 2, y - 1) < 1.1 && logo.distance(x - 1, y) >= 1.6 }
    }
}

/// Rusted plate around an amber screen.
final class Rust: Face {
    private let (plate, amber, dark) = (0x6E4C30, 0xF2A634, 0x140C04)
    override var edge: Int { 8 }
    override var ink: Int { 0xF2A634 }
    override var faint: Int { 0x8A5818 }
    override var chart: [Int?] { [nil, 0x4A2E0C, 0x160E04, 0x6E4812, 0x9A661C, 0xFFE09A] }
    override var strong: Int { 0xFFE09A }
    override var alarm: Int { 0xFFE09A }
    override var view: Int { 0xFFD884 }
    override var pointer: (art: [String], fill: Int, line: Int, cuff: Int) { (Icon.arrow, 0xF2A634, 0x1C1006, 0x8A5818) }

    override func panel(_ c: Sheet, _ b: Box) {
        c.fill(b, plate)
        c.each(b, 0x9A5A2C, 0.8) { Sheet.hash($0 / 3, $1 / 2) % 100 < 26 && Sheet.hash($0, $1) % 3 > 0 }
        c.each(b, 0x3A2416, 0.8) { Sheet.hash($0 / 2 + 40, $1 / 3) % 100 < 16 && Sheet.hash($0, $1 + 7) % 3 > 0 }
        c.bevel(b, 0xA87C50, 0x2A190E)
        for (x, y) in [(b.x + 2, b.y + 2), (b.right - 5, b.y + 2), (b.x + 2, b.bottom - 5), (b.right - 5, b.bottom - 5)] {
            c.fill(x, y, 3, 3, 0xB4A48C)
            c.line(x, y + 2, x + 2, y, 0x3A2A1C)
            c.dot(x + 3, y + 3, 0x2A190E)
        }
        let screen = b.inset(5)
        c.fill(screen, dark)
        c.each(screen, 0x2A1A08) { $1 % 2 == 0 }
        c.cut(screen, 0)
        c.bevel(screen, 0x24140A, 0xB08858)
        for (x, y) in [(screen.x, screen.y), (screen.right - 1, screen.y), (screen.x, screen.bottom - 1), (screen.right - 1, screen.bottom - 1)] { c.dot(x, y, plate) }
    }

    /// Everything on the screen is lit by the same phosphor.
    override func tone(_ color: Int) -> Int { Face.blend(0x6A400E, 0xFFDC90, Face.light(color) * 1.15) }

    override func slot(_ c: Sheet, _ b: Box, _ i: Int, on: Bool, near: Bool) {
        if on {
            c.fill(b, amber)
            c.cut(b, 1)
            c.sprite(Icon.maps[i], b.x + 2, b.y + 2) { Icon.color($0).map { Face.light($0) > 0.62 ? 0xFFF0C0 : Face.light($0) > 0.36 ? 0x8A5210 : 0x2A1804 } }
        } else {
            c.frame(b, near ? amber : 0x5A380E, corner: 1)
            icon(c, i, b.x + 2, b.y + 2, on: on)
        }
        number(c, i, b, on ? dark : 0xB87C24)
    }

    override func cap(_ c: Sheet, _ b: Box, on: Bool) -> Int {
        c.fill(b, on ? 0xFFE09A : 0x9A6216)
        c.cut(b, 1)
        return on ? 0x3A2004 : 0x1C1004
    }

    override func line(_ c: Sheet, _ b: Box, chosen: Bool) -> Int {
        guard chosen else { return ink }
        c.fill(b, amber)
        c.each(b, 0xD88E24) { $1 % 2 == 0 }
        return 0x1C1004
    }

    override func step(_ c: Sheet, _ b: Box, full: Bool, chosen: Bool) { if full { c.fill(b, chosen ? 0x2A1804 : amber) } else { c.fill(b.x, b.bottom - 2, b.w, 2, chosen ? 0x8A5818 : 0x5A380E) } }

    /// Needle of a meter that sweeps through the day.
    override func clock(_ c: Sheet, _ b: Box, _ hour: Float, _ garoa: Float) {
        let (x, y) = (b.x + 13, b.y + 12)
        c.each(Box(x - 12, y - 11, 25, 12), 0xB87C24) { px, py in
            let d = hypotf(Float(px - x), Float(py - y))
            return abs(d - 10.5) < 0.6 || (d > 8 && d < 10.5 && Int((atan2f(Float(px - x), Float(y - py)) / .pi + 0.5) * 24.5) % 6 == 0)
        }
        Face.hand(c, x, y, (hour / 24 - 0.5) * 0.46, 9, 0xFFE09A)
        c.fill(x - 1, y, 3, 2, amber)
        c.text(Face.time(hour), b.x + 32, b.y + 4, .bold, amber)
        rain(c, b, garoa)
    }

    override func logo(_ c: Sheet, _ logo: Logo) {
        c.each(c.box, 0x120A04) { logo.distance($0 - 1, $1 - 1) < 3.5 }
        c.each(c.box, 0x3A2010) { logo.distance($0, $1) < 3 }
        for y in 0..<c.height {
            for x in 0..<c.width where logo.distance(x, y) < 1.8 {
                let worn = Sheet.hash(x / 3, y / 2) % 100
                if worn < 12 && Sheet.hash(x, y) % 4 > 0 { continue }
                c.dot(x, y, logo.distance(x - 1, y - 1) > 1.8 ? 0xE8B078 : worn < 45 ? 0xA8562A : 0xC87C40)
            }
        }
    }
}

/// White bubble with a black outline.
final class Bubble: Face {
    private let (black, blue) = (0x16161E, 0x3C7CA8)
    override var edge: Int { 5 }
    override var head: Int { 13 }
    override var ink: Int { 0x16161E }
    override var faint: Int { 0x8C96A4 }
    override var chart: [Int?] { [nil, 0xF2C8B0, 0x68B8E8, 0x86CC6C, 0xFFFFFF, 0xD8342C] }
    override var strong: Int { 0x2C6490 }
    override var alarm: Int { 0xE02020 }
    override var halo: Int { 0xFFFFFF }
    override var view: Int { 0x16161E }
    override var pointer: (art: [String], fill: Int, line: Int, cuff: Int) { (Icon.hand, 0xFFFFFF, 0x16161E, 0x3C7CA8) }

    override func panel(_ c: Sheet, _ b: Box) {
        c.fill(b, 0xFFFFFF)
        c.fill(b.x + 1, b.bottom - 3, b.w - 2, 2, 0xD4DCE4)
        c.fill(b.right - 2, b.y + 2, 1, b.h - 4, 0xE4EAF0)
        c.cut(b, 2)
        c.frame(b, black, corner: 2)
    }

    override func window(_ c: Sheet, _ b: Box) {
        panel(c, b)
        let strip = Box(b.x + 1, b.y + 1, b.w - 2, head)
        c.each(strip, blue) { x, y in y > b.y + 1 || (x > b.x + 1 && x < b.right - 2) }
        c.fill(b.x + 3, b.y + 2, b.w - 6, 1, 0x7CB4D8)
        c.fill(b.x + 1, strip.bottom, b.w - 2, 1, black)
        let title = "recepção"
        c.text(title, b.x + (b.w - Letters.bold.width(title)) / 2, b.y + 4, .bold, 0xFFFFFF)
        // The cross that every window of the house has.
        let cross = Box(b.right - 13, b.y + 3, 9, 9)
        c.fill(cross, 0xD8342C)
        c.frame(cross, black, corner: 1)
        c.cut(cross, 0)
        for k in 0..<3 { c.dot(cross.x + 3 + k, cross.y + 3 + k, 0xFFFFFF); c.dot(cross.x + 5 - k, cross.y + 3 + k, 0xFFFFFF) }
    }

    override func slot(_ c: Sheet, _ b: Box, _ i: Int, on: Bool, near: Bool) {
        c.fill(b, on ? 0xFFD23F : near ? 0xF4F8FC : 0xD8E8F0)
        if on { c.fill(b.x + 1, b.y + 1, b.w - 2, 1, 0xFFF0B0) }
        c.cut(b, 1)
        c.frame(b, on ? black : 0x8CA8B8, corner: 1)
        icon(c, i, b.x + 2, b.y + 2, on: on)
        number(c, i, b, on ? black : 0x4C6C84)
    }

    override func cap(_ c: Sheet, _ b: Box, on: Bool) -> Int {
        c.fill(b, on ? 0xFFD23F : 0xD4E2EC)
        c.fill(b.x, b.bottom - 1, b.w, 1, on ? 0xB07A10 : 0x7C98AC)
        c.cut(b, 1)
        return black
    }

    override func line(_ c: Sheet, _ b: Box, chosen: Bool) -> Int {
        if chosen {
            c.fill(b, 0xFFD23F)
            c.cut(b, 1)
            c.frame(b, black, corner: 1)
        }
        return black
    }

    override func step(_ c: Sheet, _ b: Box, full: Bool, chosen: Bool) {
        c.fill(b, full ? blue : 0xFFFFFF)
        c.frame(b, full ? black : 0xA8B4BE)
    }

    override func clock(_ c: Sheet, _ b: Box, _ hour: Float, _ garoa: Float) {
        let (x, y) = (b.x + 8, b.y + 7)
        c.disc(x, y, 7, black)
        c.disc(x, y, 6, Face.day(hour) ? 0xFFFFFF : 0xA8BCE4)
        for (dx, dy) in [(0, -5), (5, 0), (0, 5), (-5, 0)] { c.dot(x + dx, y + dy, 0x8C96A4) }
        Face.hand(c, x, y, hour - hour.rounded(.down), 5, black)
        Face.hand(c, x, y, hour / 12, 3, 0xD8342C)
        c.text(Face.time(hour), b.x + 20, b.y + 4, .bold, black)
        rain(c, b, garoa)
    }

    override func rain(_ c: Sheet, _ b: Box, _ garoa: Float) { if garoa > 0.3 { c.sprite(Icon.rain, b.right - 8, b.y + 4) { $0 == "c" ? 0x3C8CD8 : $0 == "." ? nil : 0x7C8C9C } } }

    override func logo(_ c: Sheet, _ logo: Logo) {
        c.each(c.box, black) { logo.distance($0, $1) < 4.2 || logo.distance($0, $1 - 2) < 4.2 }
        c.each(c.box, 0xFFFFFF) { logo.distance($0, $1) < 3.1 }
        for y in 0..<c.height { for x in 0..<c.width where logo.distance(x, y) < 1.6 { c.dot(x, y, logo.distance(x - 1, y - 1) > 1.6 ? 0x8CC8E8 : y > c.height * 2 / 3 ? 0x2C6490 : blue) } }
    }
}

/// Bright ink on black, one colour per cell.
final class OneBit: Face {
    private let inks = [0xFFFF00, 0x00FFFF, 0x00FF00, 0xFF00FF, 0xFFFFFF]
    override var letters: Letters { .cells(6) }
    override var loud: Letters { .cells(6) }
    override var edge: Int { 4 }
    override var ink: Int { 0xFFFFFF }
    override var faint: Int { 0x00D7D7 }
    override var chart: [Int?] { [nil, 0x0000D7, 0x00FFFF, 0x00D700, 0x000000, 0xFFFF00] }
    override var strong: Int { 0xFFFF00 }
    override var alarm: Int { 0xFF0000 }
    override var view: Int { 0xFFFFFF }
    override var pointer: (art: [String], fill: Int, line: Int, cuff: Int) { (Icon.arrow, 0xFFFF00, 0x000000, 0xFF0000) }

    private func stripes(_ c: Sheet, _ right: Int, _ y: Int, _ h: Int) {
        for (k, color) in [0xFF0000, 0xFFFF00, 0x00FF00, 0x00FFFF].enumerated() { for j in 0..<h { c.fill(right - 24 + k * 5 - (j - h) / 2 - h / 2, y + j, 5, 1, color) } }
    }

    override func panel(_ c: Sheet, _ b: Box) {
        c.fill(b, 0x000000)
        for (k, color) in [0xFF0000, 0xFFFF00, 0x00FF00, 0x00FFFF].enumerated() { c.fill(b.right - 32 + k * 8, b.y, 8, 1, color) }
    }

    override func window(_ c: Sheet, _ b: Box) {
        panel(c, b)
        c.fill(b.x, b.y, b.w, 2, 0xFFFFFF)
        c.fill(b.x, b.bottom - 2, b.w, 2, 0xFFFFFF)
        c.fill(b.x, b.y, 2, b.h, 0xFFFFFF)
        c.fill(b.right - 2, b.y, 2, b.h, 0xFFFFFF)
        c.fill(b.x + 2, b.y + 2, b.w - 4, head - 2, 0x000000)
        c.text("programa", b.x + 8, b.y + 4, .cells(8), 0xFFFFFF)
        stripes(c, b.right - 2, b.y + 2, head - 2)
        c.fill(b.right - 2, b.y, 2, head, 0xFFFFFF)
    }

    override var head: Int { 13 }

    private func ink(_ i: Int) -> Int { [0x00FFFF, 0xFF0000, 0xFFFF00, 0x00FF00, 0xFF00FF, 0xFFFF00, 0x00FFFF, 0x00FF00, 0xFFFFFF, 0xFF00FF][i] }

    override func slot(_ c: Sheet, _ b: Box, _ i: Int, on: Bool, near: Bool) {
        c.fill(b, on ? ink(i) : 0x000000)
        if near && !on { c.frame(b, 0xFFFFFF) }
        c.sprite(Icon.maps[i], b.x + 2, b.y + 2) { mark in Icon.color(mark).flatMap { Face.light($0) > 0.34 || mark == "r" || mark == "b" ? (on ? 0x000000 : self.ink(i)) : nil } }
        number(c, i, b, on ? 0x000000 : 0xFFFFFF)
    }

    override func cap(_ c: Sheet, _ b: Box, on: Bool) -> Int {
        // The colour belongs to the place on the screen, not to the key.
        let color = inks[(b.x / 40 + b.y / 11) % 4]
        c.fill(Box(b.x, b.y, b.w, b.h - 1), on ? 0xFF0000 : color)
        return on ? 0xFFFFFF : 0x000000
    }

    override func line(_ c: Sheet, _ b: Box, chosen: Bool) -> Int {
        if chosen { c.fill(b, 0xFFFF00) }
        return chosen ? 0x0000D7 : inks[(b.y / b.h) % 5]
    }

    override func step(_ c: Sheet, _ b: Box, full: Bool, chosen: Bool) { if full { c.fill(b, chosen ? 0x0000D7 : 0x00FF00) } else { c.each(b, chosen ? 0x0000D7 : 0x00D700) { ($0 + $1) % 2 == 0 && $1 % 2 == 0 } } }

    override func map(_ c: Sheet, _ b: Box, _ ground: [Chart.Ground]) {
        super.map(c, b, ground)
        c.each(b, 0x000000) { x, y in (x + y) % 2 == 0 && ground[(y - b.y) * Chart.width + x - b.x] == .land }
    }

    /// Bars that fill as the day goes by, like a tape being read.
    override func clock(_ c: Sheet, _ b: Box, _ hour: Float, _ garoa: Float) {
        c.text(Face.time(hour), b.x + 1, b.y + 1, .cells(8), 0xFFFF00)
        for k in 0..<12 { c.fill(b.x + 1 + k * 4, b.y + 10, 3, 4, Float(k) * 2 <= hour ? (k < 3 || k > 8 ? 0x0000FF : 0x00FFFF) : 0x000070) }
        if garoa > 0.3 { c.sprite(Icon.rain, b.right - 9, b.y + 4) { $0 == "." ? nil : $0 == "c" ? 0x00FFFF : 0xFFFFFF } }
    }

    override func word(_ c: Sheet, _ text: String, _ x: Int, _ y: Int, _ color: Int?, bold: Bool) { c.text(text, x, y, letters, color ?? ink) }

    override func logo(_ c: Sheet, _ logo: Logo) {
        // Strokes made of two-pixel blocks, each row of cells in its own ink.
        let near = { (x: Int, y: Int, r: Float) in logo.distance(x / 2 * 2, y / 2 * 2) < r }
        c.each(c.box, 0x000000) { near($0, $1, 4.3) }
        let bands = [0xFFFFFF, 0xFFFF00, 0xFFFF00, 0x00FFFF, 0x00FF00, 0x00FF00, 0xFF00FF, 0xFF0000, 0xFF0000, 0xFF0000]
        for y in 0..<c.height { for x in 0..<c.width where near(x, y, 2) { c.dot(x, y, bands[min(9, y / 8)]) } }
    }
}

/// Small liquid-crystal screen in four greens.
final class Pocket: Face {
    private let greens = [0x0D2418, 0x2C5A34, 0x7EA04A, 0xD6E09A]
    override var edge: Int { 6 }
    override var ink: Int { greens[0] }
    override var faint: Int { greens[2] }
    override var chart: [Int?] { [nil, greens[2], greens[0], greens[1], greens[3], greens[0]] }
    override var alarm: Int { greens[0] }
    override var halo: Int { greens[3] }
    override var view: Int { greens[0] }
    override var pointer: (art: [String], fill: Int, line: Int, cuff: Int) { (Icon.hand, 0xD6E09A, 0x0D2418, 0x7EA04A) }

    override func tone(_ color: Int) -> Int { greens[Face.light(color) < 0.2 ? 0 : Face.light(color) < 0.45 ? 1 : Face.light(color) < 0.72 ? 2 : 3] }

    override func panel(_ c: Sheet, _ b: Box) {
        c.fill(b, greens[3])
        c.cut(b, 3)
        c.frame(b, greens[0], corner: 3)
        c.frame(b.inset(2), greens[0], corner: 2)
        c.frame(b.inset(3), greens[2], corner: 2)
        for (x, y) in [(b.x + 1, b.y + 1), (b.right - 5, b.y + 1), (b.x + 1, b.bottom - 5), (b.right - 5, b.bottom - 5)] {
            c.fill(x, y, 4, 4, greens[0])
            c.fill(x + 1, y + 1, 2, 2, greens[2])
        }
    }

    override func slot(_ c: Sheet, _ b: Box, _ i: Int, on: Bool, near: Bool) {
        if on {
            c.fill(b, greens[0])
            c.cut(b, 1)
        } else if near { c.frame(b, greens[1], corner: 1) }
        // A rim keeps pale pictures on the pale screen.
        let art = Icon.maps[i].map(Array.init)
        for y in -1...12 {
            for x in -1...12 where !on && (y < 0 || y > 11 || x < 0 || x > 11 || art[y][x] == ".") {
                let touching = [(0, 1), (0, -1), (1, 0), (-1, 0)].contains { dx, dy in
                    let (u, v) = (x + dx, y + dy)
                    return u >= 0 && v >= 0 && u < 12 && v < 12 && Icon.color(art[v][u]).map { Face.light($0) >= 0.72 } == true
                }
                if touching { c.dot(b.x + 2 + x, b.y + 2 + y, greens[1]) }
            }
        }
        c.sprite(Icon.maps[i], b.x + 2, b.y + 2) { Icon.color($0).map { on && Face.light($0) < 0.45 ? self.greens[2] : self.tone($0) } }
        number(c, i, b, on ? greens[3] : greens[1])
    }

    override func cap(_ c: Sheet, _ b: Box, on: Bool) -> Int {
        c.fill(b, greens[on ? 0 : 2])
        if !on { c.fill(b.x, b.bottom - 1, b.w, 1, greens[1]) }
        c.cut(b, 1)
        return greens[on ? 3 : 0]
    }

    override func line(_ c: Sheet, _ b: Box, chosen: Bool) -> Int {
        if chosen { for k in 0..<4 { c.fill(b.x + k, b.y + (b.h - 7) / 2 + k, 1, 7 - k * 2, greens[0]) } }
        return greens[0]
    }

    override func step(_ c: Sheet, _ b: Box, full: Bool, chosen: Bool) {
        c.fill(b, full ? greens[chosen ? 0 : 1] : greens[3])
        if !full { c.frame(b, greens[2]) }
    }

    override func clock(_ c: Sheet, _ b: Box, _ hour: Float, _ garoa: Float) {
        c.sprite(Face.day(hour) ? Icon.sun : Icon.moon, b.x + 2, b.y + 3) { $0 == "." ? nil : $0 == "W" ? self.greens[2] : self.greens[0] }
        c.text(Face.time(hour), b.x + 17, b.y + 4, .bold, greens[0])
        if garoa > 0.3 { c.sprite(Icon.rain, b.right - 9, b.y + 5) { $0 == "." ? nil : $0 == "c" ? self.greens[0] : self.greens[1] } }
    }

    override func logo(_ c: Sheet, _ logo: Logo) {
        c.each(c.box, greens[0]) { logo.distance($0, $1) < 4.2 || logo.distance($0 - 1, $1 - 2) < 4 }
        c.each(c.box, greens[3]) { logo.distance($0, $1) < 3 }
        c.each(c.box, greens[1]) { logo.distance($0, $1) < 1.6 }
        c.each(c.box, greens[2]) { logo.distance($0, $1) < 1.6 && $1 < c.height / 2 && logo.distance($0 - 1, $1) < 1.2 }
    }
}

/// Printed card with double rules.
final class Paper: Face {
    private let (black, cream) = (0x1B1E2C, 0xF1E9D2)
    override var letters: Letters { .serif }
    override var loud: Letters { .serif }
    override var edge: Int { 6 }
    override var ink: Int { 0x1B1E2C }
    override var faint: Int { 0x1B1E2C }
    override var chart: [Int?] { [nil, 0xF1E9D2, 0xF1E9D2, 0xF1E9D2, 0x1B1E2C, 0x1B1E2C] }
    override var alarm: Int { 0x1B1E2C }
    override var halo: Int { 0xF1E9D2 }
    override var view: Int { 0x1B1E2C }
    override var pointer: (art: [String], fill: Int, line: Int, cuff: Int) { (Icon.hand, 0xF1E9D2, 0x1B1E2C, 0x1B1E2C) }

    override func panel(_ c: Sheet, _ b: Box) {
        c.fill(b, cream)
        c.frame(b, black)
        c.frame(b.inset(2), black)
        // The inner rule steps around a small flower in each corner.
        for (x, y) in [(b.x + 1, b.y + 1), (b.right - 6, b.y + 1), (b.x + 1, b.bottom - 6), (b.right - 6, b.bottom - 6)] {
            c.fill(x, y, 5, 5, cream)
            for (dx, dy) in [(2, 0), (0, 2), (4, 2), (2, 4), (1, 1), (3, 1), (1, 3), (3, 3)] { c.dot(x + dx, y + dy, black) }
        }
    }

    override func tone(_ color: Int) -> Int { Face.light(color) < 0.6 ? black : cream }

    override func slot(_ c: Sheet, _ b: Box, _ i: Int, on: Bool, near: Bool) {
        let (paper, print) = on ? (black, cream) : (cream, black)
        c.fill(b, paper)
        if near && !on { c.frame(b, black) }
        let art = Icon.maps[i].map(Array.init)
        for y in 0..<12 {
            for x in 0..<12 {
                let mark = art[y][x]
                guard mark != "." else { continue }
                let rim = x == 0 || y == 0 || x == 11 || y == 11 || [(0, 1), (0, -1), (1, 0), (-1, 0)].contains { art[y + $0.1][x + $0.0] == "." }
                // Grey marks inside a green body are its eyes.
                let solid = "KGRNBvTrnbp".contains(mark) && !(mark == "G" && art[y][x - 1] == "n")
                if solid || rim { c.dot(b.x + 2 + x, b.y + 2 + y, print) }
            }
        }
        number(c, i, b, print)
    }

    override func cap(_ c: Sheet, _ b: Box, on: Bool) -> Int {
        if on { c.fill(b, black) } else {
            c.fill(b.x, b.bottom - 1, b.w, 1, black)
            for x in [b.x, b.right - 1] { c.fill(x, b.bottom - 4, 1, 3, black) }
        }
        return on ? cream : black
    }

    override func line(_ c: Sheet, _ b: Box, chosen: Bool) -> Int {
        guard chosen else { return black }
        c.fill(b, black)
        c.fill(b.x + 1, b.y + 1, b.w - 2, 1, cream)
        c.fill(b.x + 1, b.bottom - 2, b.w - 2, 1, cream)
        return cream
    }

    override func step(_ c: Sheet, _ b: Box, full: Bool, chosen: Bool) {
        let (paper, print) = chosen ? (black, cream) : (cream, black)
        c.fill(b, full ? print : paper)
        if !full { c.each(b, print) { ($0 + $1) % 3 == 0 } }
    }

    override func map(_ c: Sheet, _ b: Box, _ ground: [Chart.Ground]) {
        super.map(c, b, ground)
        let at = { (x: Int, y: Int) -> Chart.Ground in x < b.x || y < b.y || x >= b.right || y >= b.bottom ? .none : ground[(y - b.y) * Chart.width + x - b.x] }
        c.each(b, black) { x, y in
            switch at(x, y) {
            case .water: (x + y) % 2 == 0
            case .park: (x + y * 2) % 4 == 0
            case .land: at(x - 1, y) == .none || at(x + 1, y) == .none
            case .landmark: true
            default: false
            }
        }
    }

    /// Pocket watch.
    override func clock(_ c: Sheet, _ b: Box, _ hour: Float, _ garoa: Float) {
        let (x, y) = (b.x + 8, b.y + 8)
        c.fill(x - 1, b.y, 3, 2, black)
        c.disc(x, y, 6.4, black)
        c.disc(x, y, 5.3, cream)
        for (dx, dy) in [(0, -4), (4, 0), (0, 4), (-4, 0)] { c.dot(x + dx, y + dy, black) }
        Face.hand(c, x, y, hour - hour.rounded(.down), 4, black)
        Face.hand(c, x, y, hour / 12, 2.4, black)
        c.text(Face.time(hour), b.x + 20, b.y + 4, .serif, black)
        if !Face.day(hour) { c.sprite(Icon.moon, b.x + 50, b.y + 3) { $0 == "." ? nil : self.black } }
        if garoa > 0.3 { c.sprite(Icon.rain, b.right - 8, b.y + 4) { $0 == "." || $0 == "W" ? nil : self.black } }
    }

    override func logo(_ c: Sheet, _ logo: Logo) {
        c.each(c.box, cream) { logo.distance($0, $1) < 4.4 || logo.distance($0 - 2, $1 - 2) < 3 }
        // Engraved shadow, then the letter.
        c.each(c.box, black) { x, y in (x + y) % 3 == 0 && logo.distance(x - 3, y - 2) < 2 }
        c.each(c.box, black) { logo.distance($0, $1) < 1.9 }
        c.each(c.box, cream) { x, y in logo.distance(x, y) < 0.6 && logo.distance(x - 1, y) > 0.6 && logo.distance(x + 1, y) < 0.6 }
    }
}

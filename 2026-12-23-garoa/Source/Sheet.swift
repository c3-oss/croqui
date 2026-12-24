import CoreGraphics
import Foundation

/// Whole-pixel rectangle, y down.
struct Box: Equatable {
    var x, y, w, h: Int

    init(_ x: Int, _ y: Int, _ w: Int, _ h: Int) { (self.x, self.y, self.w, self.h) = (x, y, w, h) }

    var right: Int { x + w }
    var bottom: Int { y + h }

    func contains(_ px: Int, _ py: Int) -> Bool { px >= x && px < right && py >= y && py < bottom }
    func inset(_ n: Int) -> Box { Box(x + n, y + n, w - n * 2, h - n * 2) }
    func moved(_ dx: Int, _ dy: Int) -> Box { Box(x + dx, y + dy, w, h) }
}

/// Alphabets of the controls. All are seven pixels tall.
enum Letters {
    case plain, bold, serif, wide
    /// The plain capitals, one every six or eight pixels.
    case cells(Int)

    typealias Line = (points: [(x: Int, y: Int)], width: Int)

    nonisolated(unsafe) private static var made: [String: Line] = [:]

    func set(_ text: String) -> Line {
        let key = "\(self) \(text)"
        if let ready = Letters.made[key] { return ready }
        let line: Line
        switch self {
        case .plain: line = Pixel.text(text)
        case .bold: line = Letters.heavy(text)
        case .serif: line = Letters.drawn(text.uppercased(), Letters.roman)
        case .wide: line = Letters.drawn(text.uppercased(), Letters.square)
        case .cells(let pitch):
            var points: [(x: Int, y: Int)] = []
            for (i, letter) in text.uppercased().enumerated() {
                let one = Pixel.text(String(letter))
                points += one.points.map { ($0.x + i * pitch + (pitch - 1 - one.width) / 2, $0.y) }
            }
            line = (points, text.count * pitch - 1)
        }
        if Letters.made.count > 600 { Letters.made.removeAll() }
        Letters.made[key] = line
        return line
    }

    func width(_ text: String) -> Int { set(text).width }

    /// Characters a text needs and the alphabet lacks.
    func missing(_ text: String) -> [Character] {
        guard case let font? = [Letters.roman, Letters.square].enumerated().first(where: { "\(self)" == ["serif", "wide"][$0.offset] })?.element else { return Pixel.missing(text) }
        return text.uppercased().filter { font[Letters.base($0)] == nil && !Pixel.missing(String($0)).isEmpty }
    }

    /// Bold letters whose strokes are too close to be thickened one by one.
    private static let broad: [Character: [UInt8]] = [
        "m": [0x7C, 0x7C, 0x04, 0x7C, 0x78, 0x04, 0x7C, 0x78], "w": [0x3C, 0x7C, 0x40, 0x3C, 0x7C, 0x40, 0x7C, 0x3C], "M": [0x7F, 0x7F, 0x06, 0x0C, 0x06, 0x7F, 0x7F], "W": [0x3F, 0x7F, 0x30, 0x18, 0x30, 0x7F, 0x3F],
    ]

    private static func heavy(_ text: String) -> Line {
        var points: [(x: Int, y: Int)] = []
        var x = 0
        for letter in text {
            if let columns = broad[letter] {
                for (i, column) in columns.enumerated() { for row in 0..<7 where column >> row & 1 == 1 { points.append((x + i, row)) } }
                x += columns.count + 1
            } else {
                let one = Pixel.text(String(letter), bold: true)
                points += one.points.map { ($0.x + x, $0.y) }
                x += one.width + 1
            }
        }
        return (points, max(0, x - 1))
    }

    /// A letter without its accent.
    static func base(_ letter: Character) -> Character { Character(String(letter).decomposedStringWithCanonicalMapping.unicodeScalars.first!) }

    private static func drawn(_ text: String, _ font: [Character: String]) -> Line {
        var points: [(x: Int, y: Int)] = []
        var x = 0
        for letter in text {
            guard let shape = font[base(letter)] else {
                let other = Pixel.text(String(letter))
                points += other.points.map { ($0.x + x, $0.y) }
                x += max(other.width, letter == " " ? 2 : 0) + 1
                continue
            }
            let rows = shape.split(separator: "/")
            for (y, row) in rows.enumerated() { for (i, dot) in row.enumerated() where dot == "#" { points.append((x + i, y)) } }
            let middle = x + rows[0].count / 2
            for mark in String(letter).decomposedStringWithCanonicalMapping.unicodeScalars.dropFirst() {
                switch mark {
                case "\u{301}": points += [(middle, -2), (middle + 1, -3)]
                case "\u{300}": points += [(middle, -2), (middle - 1, -3)]
                case "\u{302}": points += [(middle - 1, -2), (middle, -3), (middle + 1, -2)]
                case "\u{303}": points += [(middle - 2, -2), (middle - 1, -3), (middle, -2), (middle + 1, -3)]
                case "\u{327}": points += [(middle, 7), (middle - 1, 8)]
                default: break
                }
            }
            x += rows[0].count + 1
        }
        return (points, max(0, x - 1))
    }

    /// Heavy on the left and light on the right, like cut stone or old type.
    private static let roman: [Character: String] = [
        "A": "..##./..##./.#.##/.#.##/.####/#..##/#..##", "B": "####./##..#/##..#/####./##..#/##..#/####.", "C": ".####/##..#/##.../##.../##.../##..#/.###.", "D": "####./##..#/##..#/##..#/##..#/##..#/####.",
        "E": "#####/##..#/##.../####./##.../##..#/#####", "F": "#####/##..#/##.../####./##.../##.../###..", "G": ".####/##..#/##.../##.../##.##/##..#/.####", "H": "##..#/##..#/##..#/#####/##..#/##..#/##..#",
        "I": "####/.##./.##./.##./.##./.##./####", "J": ".####/..##./..##./..##./..##./#.##./.##..", "K": "##..#/##..#/##.#./###../##.#./##..#/##..#", "L": "###../##.../##.../##.../##.../##..#/#####",
        "M": "##...##/###.###/##.#.##/##.#.##/##...##/##...##/##...##", "N": "##...#/###..#/####.#/##.###/##..##/##...#/##...#", "O": ".###./##..#/##..#/##..#/##..#/##..#/.###.", "P": "####./##..#/##..#/####./##.../##.../###..",
        "Q": ".###./##..#/##..#/##..#/##..#/##.#./.##.#", "R": "####./##..#/##..#/####./##.#./##..#/##..#", "S": ".####/##..#/##.../.###./...##/#..##/####.", "T": "######/#.##.#/..##../..##../..##../..##../.####.",
        "U": "##..#/##..#/##..#/##..#/##..#/##..#/.###.", "V": "##..#/##..#/##..#/.#.#./.###./.##../..#..", "W": "##...##/##...##/##.#.##/##.#.##/##.#.##/.##.##./.#...#.", "X": "##..#/##..#/.###./..#../.###./#..##/#..##",
        "Y": "##..#/##..#/.###./..##./..##./..##./.####", "Z": "#####/#..##/..##./..#../.##../##..#/#####", "0": ".###./##..#/##..#/##..#/##..#/##..#/.###.", "1": ".##./###./.##./.##./.##./.##./####", "2": ".###./#..##/...##/..##./.#.../#...#/#####",
        "3": "####./...##/...##/.###./...##/...##/####.", "4": "...##/..###/.#.##/#..##/#####/...##/...##", "5": "#####/##.../####./...##/...##/#..##/.###.", "6": ".###./##.../##.../####./##..#/##..#/.###.", "7": "#####/#..##/...##/..##./..##./.##../.##..",
        "8": ".###./##..#/##..#/.###./##..#/##..#/.###.", "9": ".###./#..##/#..##/.####/...##/...##/.###.",
    ]

    /// Square and open, like the lettering of a machine.
    private static let square: [Character: String] = [
        "A": "######/#....#/#....#/#.####/#....#/#....#/#....#", "B": "#####./#....#/#....#/#.###./#....#/#....#/#####.", "C": "######/#...../#...../#...../#...../#...../######", "D": "#####./#....#/#....#/#....#/#....#/#....#/#####.",
        "E": "######/#...../#...../#.###./#...../#...../######", "F": "######/#...../#...../#.###./#...../#...../#.....", "G": "######/#...../#...../#..###/#....#/#....#/######", "H": "#....#/#....#/#....#/#.####/#....#/#....#/#....#", "I": "#/#/#/#/#/#/#",
        "J": "....#/....#/....#/....#/....#/#...#/#####", "K": "#...##/#..#../#.#.../##..../#.#.../#..#../#...##", "L": "#..../#..../#..../#..../#..../#..../#####", "M": "#######/#..#..#/#..#..#/#..#..#/#.....#/#.....#/#.....#", "N": "##...#/#.#..#/#.#..#/#..#.#/#..#.#/#...##/#....#",
        "O": "######/#....#/#....#/#....#/#....#/#....#/######", "P": "######/#....#/#....#/#.####/#...../#...../#.....", "Q": "######/#....#/#....#/#....#/#..#.#/#...##/######", "R": "######/#....#/#....#/#.###./#...#./#....#/#....#", "S": "######/#...../#...../######/.....#/.....#/######",
        "T": "#######/...#.../...#.../...#.../...#.../...#.../...#...", "U": "#....#/#....#/#....#/#....#/#....#/#....#/######", "V": "#....#/#....#/#....#/#....#/.#..#./.#..#./..##..", "W": "#.....#/#.....#/#.....#/#..#..#/#..#..#/#..#..#/#######", "X": "#....#/.#..#./.#..#./..##../.#..#./.#..#./#....#",
        "Y": "#....#/#....#/#....#/######/...#../...#../...#..", "Z": "######/....#./...#../..#.../.#..../#...../######", "0": "######/#....#/#...##/#.##.#/##...#/#....#/######", "1": "##/.#/.#/.#/.#/.#/.#", "2": "######/.....#/.....#/######/#...../#...../######", "3": "######/.....#/.....#/..####/.....#/.....#/######",
        "4": "#....#/#....#/#....#/######/.....#/.....#/.....#", "5": "######/#...../#...../######/.....#/.....#/######", "6": "######/#...../#...../######/#....#/#....#/######", "7": "######/.....#/.....#/....#./...#../...#../...#..", "8": "######/#....#/#....#/######/#....#/#....#/######", "9": "######/#....#/#....#/######/.....#/.....#/######",
    ]

    /// Numbers and capitals five pixels tall.
    static func tiny(_ text: String) -> Line {
        let shapes: [Character: String] = [
            "0": "###/#.#/#.#/#.#/###", "1": ".#./##./.#./.#./###", "2": "###/..#/###/#../###", "3": "###/..#/.##/..#/###", "4": "#.#/#.#/###/..#/..#", "5": "###/#../###/..#/###", "6": "###/#../###/#.#/###", "7": "###/..#/..#/.#./.#.", "8": "###/#.#/###/#.#/###", "9": "###/#.#/###/..#/###",
            ":": "./#/./#/.",
            "A": ".#./#.#/###/#.#/#.#", "B": "##./#.#/##./#.#/##.", "C": "###/#../#../#../###", "D": "##./#.#/#.#/#.#/##.", "E": "###/#../##./#../###", "F": "###/#../##./#../#..", "G": "###/#../#.#/#.#/###",
            "H": "#.#/#.#/###/#.#/#.#", "I": "#/#/#/#/#", "J": "..#/..#/..#/#.#/###", "K": "#.#/#.#/##./#.#/#.#", "L": "#../#../#../#../###", "M": "#...#/##.##/#.#.#/#...#/#...#", "N": "#..#/##.#/#.##/#..#/#..#",
            "O": "###/#.#/#.#/#.#/###", "P": "###/#.#/###/#../#..", "Q": "###/#.#/#.#/###/..#", "R": "##./#.#/##./#.#/#.#", "S": "###/#../###/..#/###", "T": "###/.#./.#./.#./.#.", "U": "#.#/#.#/#.#/#.#/###",
            "V": "#.#/#.#/#.#/#.#/.#.", "X": "#.#/#.#/.#./#.#/#.#", "Z": "###/..#/.#./#../###",
        ]
        var (points, x): ([(x: Int, y: Int)], Int) = ([], 0)
        for letter in text {
            guard let rows = shapes[letter]?.split(separator: "/") else { continue }
            for (y, row) in rows.enumerated() { for (i, dot) in row.enumerated() where dot == "#" { points.append((x + i, y)) } }
            x += rows[0].count + 1
        }
        return (points, max(0, x - 1))
    }
}

/// Small picture painted by the pixel, with transparency.
final class Sheet {
    let width, height: Int
    private var pixels: [UInt32]

    init(_ width: Int, _ height: Int) {
        (self.width, self.height) = (max(1, width), max(1, height))
        pixels = [UInt32](repeating: 0, count: self.width * self.height)
    }

    var box: Box { Box(0, 0, width, height) }

    /// Colours are 0xRRGGBB.
    func dot(_ x: Int, _ y: Int, _ color: Int, _ alpha: Float = 1) {
        guard x >= 0, y >= 0, x < width, y < height, alpha > 0 else { return }
        let i = y * width + x
        if alpha >= 1 {
            pixels[i] = 0xFF00_0000 | UInt32(color)
            return
        }
        let (a, old) = (UInt32(alpha * 256), pixels[i])
        let new = 0xFF00_0000 | UInt32(color)
        var out: UInt32 = 0
        for shift: UInt32 in [0, 8, 16, 24] { out |= min(255, (((new >> shift) & 255) * a + ((old >> shift) & 255) * (256 - a)) >> 8) << shift }
        pixels[i] = out
    }

    func fill(_ b: Box, _ color: Int, _ alpha: Float = 1) {
        for y in max(0, b.y)..<max(max(0, b.y), min(height, b.bottom)) { for x in max(0, b.x)..<max(max(0, b.x), min(width, b.right)) { dot(x, y, color, alpha) } }
    }

    func fill(_ x: Int, _ y: Int, _ w: Int, _ h: Int, _ color: Int, _ alpha: Float = 1) { fill(Box(x, y, w, h), color, alpha) }

    func erase(_ x: Int, _ y: Int) {
        guard x >= 0, y >= 0, x < width, y < height else { return }
        pixels[y * width + x] = 0
    }

    /// Outline one pixel thick. A corner of one or more leaves the ends of the sides open.
    func frame(_ b: Box, _ color: Int, _ alpha: Float = 1, corner: Int = 0) {
        fill(b.x + corner, b.y, b.w - corner * 2, 1, color, alpha)
        fill(b.x + corner, b.bottom - 1, b.w - corner * 2, 1, color, alpha)
        let top = max(1, corner)
        fill(b.x, b.y + top, 1, b.h - top * 2, color, alpha)
        fill(b.right - 1, b.y + top, 1, b.h - top * 2, color, alpha)
        for k in 1..<max(1, corner) {
            for (x, y) in [(b.x + corner - k, b.y + k), (b.right - 1 - corner + k, b.y + k), (b.x + corner - k, b.bottom - 1 - k), (b.right - 1 - corner + k, b.bottom - 1 - k)] { dot(x, y, color, alpha) }
        }
    }

    /// Cuts the four corners along a diagonal.
    func cut(_ b: Box, _ n: Int) {
        for y in 0..<n {
            for x in 0..<(n - y) {
                for (cx, cy) in [(b.x + x, b.y + y), (b.right - 1 - x, b.y + y), (b.x + x, b.bottom - 1 - y), (b.right - 1 - x, b.bottom - 1 - y)] { erase(cx, cy) }
            }
        }
    }

    /// Edges lit from the top left. Swap the colours to press it in.
    func bevel(_ b: Box, _ light: Int, _ dark: Int) {
        fill(b.x, b.y, b.w - 1, 1, light)
        fill(b.x, b.y, 1, b.h - 1, light)
        fill(b.x + 1, b.bottom - 1, b.w - 1, 1, dark)
        fill(b.right - 1, b.y + 1, 1, b.h - 1, dark)
    }

    /// Paints the points where the test passes.
    func each(_ b: Box, _ color: Int, _ alpha: Float = 1, where test: (Int, Int) -> Bool) {
        for y in b.y..<max(b.y, b.bottom) { for x in b.x..<max(b.x, b.right) where test(x, y) { dot(x, y, color, alpha) } }
    }

    /// Scatters a second colour over a surface, the same way every time.
    func grain(_ b: Box, _ color: Int, _ share: Int, _ alpha: Float = 1) { each(b, color, alpha) { Sheet.hash($0, $1) % 100 < share } }

    static func hash(_ x: Int, _ y: Int) -> Int {
        var h = UInt32(truncatingIfNeeded: x &* 374_761_393 &+ y &* 668_265_263)
        h = (h ^ (h >> 13)) &* 1_274_126_177
        return Int((h ^ (h >> 16)) & 0xFFFF)
    }

    func disc(_ cx: Int, _ cy: Int, _ r: Float, _ color: Int, _ alpha: Float = 1) {
        let n = Int(r) + 1
        each(Box(cx - n, cy - n, n * 2 + 1, n * 2 + 1), color, alpha) { hypotf(Float($0 - cx), Float($1 - cy)) <= r }
    }

    func line(_ x0: Int, _ y0: Int, _ x1: Int, _ y1: Int, _ color: Int, _ alpha: Float = 1) {
        let n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for k in 0...n { dot(x0 + Int((Float((x1 - x0) * k) / Float(n)).rounded()), y0 + Int((Float((y1 - y0) * k) / Float(n)).rounded()), color, alpha) }
    }

    func points(_ line: Letters.Line, _ x: Int, _ y: Int, _ color: Int, _ alpha: Float = 1) { for p in line.points { dot(x + p.x, y + p.y, color, alpha) } }

    /// Writes with the top of the capitals at `y` and returns the width.
    @discardableResult
    func text(_ text: String, _ x: Int, _ y: Int, _ letters: Letters, _ color: Int, shadow: Int? = nil, alpha: Float = 1) -> Int {
        let line = letters.set(text)
        if let shadow { points(line, x + 1, y + 1, shadow, alpha) }
        points(line, x, y, color, alpha)
        return line.width
    }

    /// Copies another sheet, each of its pixels `n` wide.
    func paste(_ other: Sheet, _ x: Int, _ y: Int, by n: Int) {
        for j in 0..<other.height { for i in 0..<other.width where other.pixels[j * other.width + i] >> 24 > 0 { fill(x + i * n, y + j * n, n, n, Int(other.pixels[j * other.width + i] & 0xFFFFFF)) } }
    }

    func sprite(_ rows: [String], _ x: Int, _ y: Int, _ color: (Character) -> Int?) {
        for (j, row) in rows.enumerated() { for (i, mark) in row.enumerated() { if let c = color(mark) { dot(x + i, y + j, c) } } }
    }

    var image: CGImage {
        let data = pixels.withUnsafeBytes { Data($0) }
        return CGImage(
            width: width, height: height, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
            bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue),
            provider: CGDataProvider(data: data as CFData)!, decode: nil, shouldInterpolate: false, intent: .defaultIntent)!
    }
}

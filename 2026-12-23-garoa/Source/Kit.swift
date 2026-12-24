import Foundation
import simd

/// Builds the cities of one style over their plans. This one builds the real cities.
class Kit {
    unowned var city: City!
    var b: Builder { city.b }

    /// How many times wider and taller windows are than in the real city.
    var coarse: Float { 1 }
    /// People are drawn while the short side of the view is below this many units.
    var crowd: Float { 170 }
    /// Vehicles throw light ahead of them at night.
    var headlights: Bool { true }
    /// Pictures painted on walls, ground and sprites.
    var tiles: [Tile] { [] }
    /// Pictures that take the place of the materials of the landmarks and the ground.
    var covers: [Style: Cover] { [:] }
    /// Models that only this style has.
    var extras: [Prop] { [] }

    required init() {}

    func landmarks() { city.town.build(city) }
    func block(_ r: Rect, _ zone: District, _ far: Bool) { city.fill(r, zone, far) }
    func street(_ road: Road, _ crossings: [(Float, Float)]) { city.street(road, crossings) }
    func finish() {}
    func mesh(_ prop: Prop) -> Builder { Props.mesh(prop) }

    /// Turns something that moves into what this style shows in its place, or hides it.
    func cast(_ prop: Prop, _ instance: Instance, _ t: Float) -> (Prop, Instance)? { (prop, instance) }
    /// Adds what moves only in this style.
    func emit(_ t: Float, _ put: (Prop, Instance) -> Void) {}
}

/// Painted tile that covers a material: units or windows per repeat and how much of the original colour shows.
struct Cover {
    var layer: Int
    var w, h, keep: Float

    init(_ layer: Int, _ w: Float = 1, _ h: Float? = nil, keep: Float = 0) {
        (self.layer, self.w, self.h, self.keep) = (layer, w, h ?? w, keep)
    }
}

/// Small picture for walls, ground or sprites, with x to the right and y down.
struct Tile {
    static let side = 64

    let n: Int
    var color: [P3]
    /// 1 is solid, 0 is a hole, 0.7 takes the colour of the instance and 0.45 glows.
    var cover: [Float]
    /// Window that lights up at night, a glow that never goes out and the number of the window.
    var shine: [P3]

    init(_ n: Int = 32, _ fill: Int? = nil) {
        self.n = n
        color = Array(repeating: fill.map(hex) ?? .zero, count: n * n)
        cover = Array(repeating: fill == nil ? 0 : 1, count: n * n)
        shine = Array(repeating: .zero, count: n * n)
    }

    init(_ n: Int = 32, _ fill: Int? = nil, _ paint: (inout Tile) -> Void) {
        self.init(n, fill)
        paint(&self)
    }

    private func at(_ x: Int, _ y: Int) -> Int { ((y % n + n) % n) * n + (x % n + n) % n }

    mutating func dot(_ x: Int, _ y: Int, _ c: P3) {
        color[at(x, y)] = c
        cover[at(x, y)] = 1
    }

    mutating func box(_ x: Int, _ y: Int, _ w: Int, _ h: Int, _ c: Int) {
        for j in y..<(y + max(0, h)) { for i in x..<(x + max(0, w)) { dot(i, j, hex(c)) } }
    }

    mutating func frame(_ x: Int, _ y: Int, _ w: Int, _ h: Int, _ c: Int) {
        box(x, y, w, 1, c)
        box(x, y + h - 1, w, 1, c)
        box(x, y, 1, h, c)
        box(x + w - 1, y, 1, h, c)
    }

    /// Glass that some nights lights up as one window.
    mutating func pane(_ x: Int, _ y: Int, _ w: Int, _ h: Int, _ c: Int) {
        box(x, y, w, h, c)
        let id = Float((x * 37 + y * 101 + 13) % 251) / 251
        for j in y..<(y + h) { for i in x..<(x + w) { shine[at(i, j)] = P3(1, 0, id) } }
    }

    /// Paint that glows at any hour.
    mutating func neon(_ x: Int, _ y: Int, _ w: Int, _ h: Int, _ c: Int) {
        box(x, y, w, h, c)
        for j in y..<(y + h) { for i in x..<(x + w) { shine[at(i, j)] = P3(0, 1, 0) } }
    }

    /// Gives the paint that has no light of its own a share of glow.
    mutating func light(_ amount: Float) {
        for i in shine.indices where shine[i] == .zero { shine[i].y = amount }
    }

    /// Multiplies the brightness of every pixel by a random amount.
    mutating func grain(_ amount: Float, _ seed: UInt64 = 7) {
        var random = Random(seed)
        for i in color.indices { color[i] *= 1 + random.range(-amount, amount) }
    }

    /// Soft patches of light and dark that repeat with the tile.
    mutating func patches(_ amount: Float, _ cells: Int, _ seed: UInt64 = 3) {
        var random = Random(seed)
        let grid = (0..<(cells * cells)).map { _ in random.range(-1, 1) }
        for y in 0..<n {
            for x in 0..<n {
                let (u, v) = (Float(x) / Float(n) * Float(cells), Float(y) / Float(n) * Float(cells))
                let (i, j) = (Int(u), Int(v))
                func g(_ p: Int, _ q: Int) -> Float { grid[(q % cells) * cells + p % cells] }
                let (a, c) = (smooth(0, 1, u - Float(i)), smooth(0, 1, v - Float(j)))
                color[y * n + x] *= 1 + amount * mix(mix(g(i, j), g(i + 1, j), a), mix(g(i, j + 1), g(i + 1, j + 1), a), c)
            }
        }
    }

    /// Scatters single pixels.
    mutating func specks(_ count: Int, _ colors: [Int], _ seed: UInt64 = 5) {
        var random = Random(seed)
        for _ in 0..<count { dot(random.int(0, n - 1), random.int(0, n - 1), hex(random.pick(colors))) }
    }

    /// Courses of stones or bricks with a dark joint, a lit upper edge and a shade of their own.
    mutating func courses(_ w: Int, _ h: Int, joint: Int, _ vary: Float = 0.15, light: Float = 0.12, _ seed: UInt64 = 11) {
        var random = Random(seed)
        for (row, y) in stride(from: 0, to: n, by: h).enumerated() {
            for x in stride(from: row % 2 == 0 ? 0 : -w / 2, to: n - (row % 2 == 0 ? 0 : w / 2), by: w) {
                let k = 1 + random.range(-vary, vary)
                for j in y..<(y + h) {
                    for i in x..<(x + w) {
                        let p = at(i, j)
                        if i == x || j == y + h - 1 { color[p] = hex(joint) } else { color[p] *= k * (j == y ? 1 + light : 1) }
                    }
                }
            }
        }
    }

    /// Wandering dark line.
    mutating func crack(_ c: Int, _ length: Int, _ seed: UInt64) {
        var random = Random(seed)
        var (x, y) = (random.int(0, n - 1), random.int(0, n - 1))
        let (dx, dy) = (random.chance(0.5) ? 1 : -1, random.chance(0.5) ? 1 : -1)
        for _ in 0..<length {
            dot(x, y, hex(c))
            if random.chance(0.6) { x += dx }
            if random.chance(0.6) { y += dy }
        }
    }

    /// Drawing in letters, each with its colour. "." leaves the pixel alone.
    mutating func draw(_ rows: [String], _ x: Int, _ y: Int, _ inks: [Character: Ink], mirrored: Bool = false) {
        for (j, row) in rows.enumerated() {
            for (i, letter) in (mirrored ? String(row.reversed()) : row).enumerated() {
                guard let ink = inks[letter] else { continue }
                color[at(x + i, y + j)] = hex(ink.color)
                cover[at(x + i, y + j)] = ink.cover
            }
        }
    }
}

extension Tile {
    private static let letters: [Character: [String]] = [
        "A": [".#.", "#.#", "###", "#.#", "#.#"], "B": ["##.", "#.#", "##.", "#.#", "##."], "C": [".##", "#..", "#..", "#..", ".##"],
        "D": ["##.", "#.#", "#.#", "#.#", "##."], "E": ["###", "#..", "##.", "#..", "###"], "F": ["###", "#..", "##.", "#..", "#.."],
        "H": ["#.#", "#.#", "###", "#.#", "#.#"], "I": ["###", ".#.", ".#.", ".#.", "###"], "J": ["..#", "..#", "..#", "#.#", ".#."],
        "L": ["#..", "#..", "#..", "#..", "###"], "M": ["#.#", "###", "###", "#.#", "#.#"], "O": ["###", "#.#", "#.#", "#.#", "###"],
        "S": [".##", "#..", ".#.", "..#", "##."], "T": ["###", ".#.", ".#.", ".#.", ".#."],
    ]

    /// Capital letters with dots of `w` × `h` pixels. An upright word runs down.
    mutating func write(_ word: String, _ x: Int, _ y: Int, _ w: Int, _ h: Int, _ c: Int, upright: Bool = false) {
        for (k, letter) in word.enumerated() {
            for (j, row) in Self.letters[letter]!.enumerated() {
                for (i, mark) in row.enumerated() where mark == "#" { neon(x + (upright ? i : k * 4 + i) * w, y + (upright ? k * 6 + j : j) * h, w, h, c) }
            }
        }
    }
}

struct Ink {
    var color: Int
    var cover: Float = 1

    /// Takes the colour of each instance, shaded by this grey.
    static func dye(_ grey: Int = 0xFFFFFF) -> Ink { Ink(color: grey, cover: 0.7) }
    static func glow(_ color: Int) -> Ink { Ink(color: color, cover: 0.45) }
}

// MARK: Shared shapes

extension Kit {
    var white: P3 { P3(1, 1, 1) }

    func plant(_ prop: Prop, _ x: Float, _ z: Float, y: Float = 0.16, yaw: Float = 0, tint: P3 = P3(1, 1, 1), scale: Float = 1) {
        city.add(prop, Instance(x, y, z, yaw: yaw, tint: tint, scale: scale, extra: P4(0, x * 3 + z, 0, 0)))
    }

    /// Same cover for several materials.
    static func cover(_ styles: [Style], _ cover: Cover) -> [Style: Cover] { Dictionary(uniqueKeysWithValues: styles.map { ($0, cover) }) }
    static let facades: [Style] = [.punched, .ribbon, .curtain, .balcony, .brise, .fins, .brickhome, .arches, .holes, .shop, .shutter]
    static let walls: [Style] = [.concrete, .brick, .shed, .porthole, .mural]

    /// Four-sided roof that ends in a point.
    func spire(_ r: Rect, _ y: Float, _ h: Float, _ color: P3, _ skin: Skin = Skin()) {
        b.taper(r, Rect(r.cx - 0.03, r.cz - 0.03, r.cx + 0.03, r.cz + 0.03), y, y + h, color, skin)
    }

    /// Row of small blocks around the edge of a roof.
    func merlons(_ r: Rect, _ y: Float, _ size: Float, _ step: Float, _ color: P3, _ skin: Skin = Skin()) {
        let (nx, nz) = (max(1, Int(((r.w - size) / step).rounded())), max(1, Int(((r.d - size) / step).rounded())))
        for i in 0...nx {
            let x = mix(r.x0 + size / 2, r.x1 - size / 2, Float(i) / Float(nx))
            for z in [r.z0 + size / 2, r.z1 - size / 2] { b.box(x, y, z, size, size * 1.1, size, color, skin) }
        }
        for i in 1..<max(2, nz) where nz > 1 {
            let z = mix(r.z0 + size / 2, r.z1 - size / 2, Float(i) / Float(nz))
            for x in [r.x0 + size / 2, r.x1 - size / 2] { b.box(x, y, z, size, size * 1.1, size, color, skin) }
        }
    }

    /// Posts and rails around a rectangle, with a gap in the middle of the near side.
    func fence(_ r: Rect, _ y: Float, _ h: Float, _ step: Float, _ color: P3, post: Float = 0.12, gate: Bool = true) {
        let corners = [P2(r.x0, r.z1), P2(r.x1, r.z1), P2(r.x1, r.z0), P2(r.x0, r.z0)]
        for i in 0..<4 {
            let (p, q) = (corners[i], corners[(i + 1) % 4])
            let n = max(1, Int((simd_distance(p, q) / step).rounded()))
            for k in 0..<n {
                let (s, e) = (mix(p, q, Float(k) / Float(n)), mix(p, q, Float(k + 1) / Float(n)))
                b.box(s.x, y, s.y, post, h, post, color)
                if gate && i == 0 && k == n / 2 { continue }
                for level in [0.45, 0.85] as [Float] { b.beam(P3(s.x, y + h * level, s.y), P3(e.x, y + h * level, e.y), post * 0.7, color) }
            }
        }
    }

    /// Random points of a rectangle.
    func scatter(_ r: Rect, _ count: Int, _ each: (Float, Float) -> Void) {
        for _ in 0..<max(0, count) { each(city.random.range(r.x0, r.x1), city.random.range(r.z0, r.z1)) }
    }

    /// Stable share of the vehicles of the shared traffic.
    func chosen(_ i: Instance, _ share: Float) -> Bool { wrap(i.extra.y * 7.31, 1) < share }
}

extension Tile {
    /// Layer of a walking figure: the body seen from the front and the back over each pair of legs.
    static func figure(_ front: [String], back: [String]? = nil, legs: [[String]] = [[]], wide: Int = 16, _ inks: [Character: Ink]) -> Tile {
        Tile(64) { t in
            for (f, pair) in legs.enumerated() {
                for (side, body) in [front, back ?? front].enumerated() {
                    let rows = body + pair
                    let across = rows.map(\.count).max() ?? 0
                    t.draw(rows, f * wide + (wide - across) / 2, side * 32 + 32 - rows.count, inks)
                }
            }
        }
    }
}

/// Streets and landmarks alone, for the ways and the signals that vehicles need.
final class Bare: Kit {
    override func block(_ r: Rect, _ zone: District, _ far: Bool) {}
}

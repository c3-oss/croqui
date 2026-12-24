import Foundation
import simd

extension Town {
    /// South-southeast is at the top: the lake lies behind the Congress and the wings spread to both sides of the axis.
    static let brasilia = Town(
        "Brasília", "asas do cerrado", latitude: -15.8, heading: 2,
        avenues: Road.avenues([(-240, 4), (-190, 4), (-140, 4), (-88, 4), (-55, 4), (0, 7), (58, 5), (110, 4), (160, 4), (212, 4)])
            + Road.avenues([(-250, 4), (-96, 4), (-46, 4), (3, 4), (62, 5.5), (123, 4), (173, 4), (214, 4), (262, 4)], alongX: false),
        landmarks: [
            Rect(-148, 8, -118, 52), Rect(-117, 8, -77, 52), Rect(-76, 8, -2, 52), Rect(8, 8, 40, 52), Rect(41, 8, 83, 52), Rect(84, 8, 118, 52), Rect(128, 8, 168, 52), Rect(178, 8, 209, 52),
            Rect(-148, 64, -105, 105), Rect(-104, 64, -73, 105), Rect(-72, 64, -2, 105), Rect(8, 64, 36, 105), Rect(37, 64, 55.5, 105), Rect(128, 64, 168, 105),
            Rect(-148, -50, -112, -8), Rect(-111, -50, -78, -8), Rect(-77, -50, -28, -8), Rect(-27, -50, -2, -8), Rect(8, -50, 55.5, -8),
            Rect(-148, 115, -101, 155), Rect(-91, 115, -2, 155), Rect(134, -150, 209, -60), Rect(134, 115, 209, 155),
        ],
        places: [
            Place(name: "Congresso Nacional", note: "Oscar Niemeyer · 1960", x: -104, z: 25, zoom: 60),
            Place(name: "Esplanada dos Ministérios", note: "Dezessete blocos iguais", x: -38, z: 26, zoom: 84),
            Place(name: "Catedral Metropolitana", note: "Dezesseis colunas · 1970", x: -18, z: -34, zoom: 40),
            Place(name: "Museu Nacional", note: "Complexo Cultural da República", x: 30, z: -31, zoom: 44),
            Place(name: "Teatro Nacional", note: "Cubos de Athos Bulcão", x: 20, z: 82, zoom: 42),
            Place(name: "Rodoviária do Plano Piloto", note: "Lúcio Costa · 1960", x: 62, z: 29, zoom: 50),
            Place(name: "Torre de TV", note: "Lúcio Costa · 1967", x: 91, z: 19, zoom: 66),
            Place(name: "Estádio Mané Garrincha", note: "Reaberto em 2013", x: 146, z: 82, zoom: 50),
            Place(name: "Memorial JK", note: "Inaugurado em 1981", x: 143, z: 27, zoom: 44),
            Place(name: "Praça do Cruzeiro", note: "Catedral Militar Rainha da Paz", x: 191, z: 28, zoom: 42),
            Place(name: "Parque da Cidade", note: "Aberto em 1978 · jardins de Burle Marx", x: 171, z: -105, zoom: 78),
            Place(name: "Santuário Dom Bosco", note: "Doze tons de azul", x: 115, z: -76, zoom: 32),
            Place(name: "Superquadra 308 Sul", note: "A quadra-modelo", x: 88, z: -114, zoom: 38),
            Place(name: "Igrejinha de Fátima", note: "Azulejos de Athos Bulcão · 1958", x: 85, z: -97, zoom: 24),
            Place(name: "Palácio Itamaraty", note: "O Palácio dos Arcos · 1970", x: -96, z: -31, zoom: 42),
            Place(name: "Praça dos Três Poderes", note: "Congresso, Planalto e Supremo", x: -135, z: 25, zoom: 54),
            Place(name: "Palácio do Planalto", note: "Oscar Niemeyer · 1960", x: -128, z: 82, zoom: 42),
            Place(name: "Lago Paranoá", note: "Vela e remo em pé", x: -170, z: -18, zoom: 62),
            Place(name: "Ponte JK", note: "Alexandre Chan · 2002", x: -184, z: -92, zoom: 62),
            Place(name: "Palácio da Alvorada", note: "A casa do presidente", x: -124, z: 133, zoom: 46),
            Place(name: "Universidade de Brasília", note: "O Minhocão e seus setecentos metros", x: -46, z: 133, zoom: 62),
            Place(name: "Flor do Cerrado", note: "Torre de TV Digital · 2012", x: 141, z: 168, zoom: 58),
        ],
        day: [
            .over(-20, 10, 200, 5.6, garoa: 0.1, hold: 6.5, drift: P3(-0.9, -0.6, -0.012)),
            .at("Lago Paranoá", 6.2, garoa: 0.1, drift: P3(0, 0.6, -0.012)),
            .at("Ponte JK", 6.9, drift: P3(0.7, 0, -0.012)),
            .at("Palácio da Alvorada", 7.6, drift: P3(0, 0.5, -0.012)),
            .at("Congresso Nacional", 8.6, hold: 6.4, drift: P3(-0.5, 0, -0.014)),
            .at("Palácio Itamaraty", 9.5, drift: P3(0.4, 0, -0.012)),
            .at("Catedral Metropolitana", 10.5, drift: P3(0, -0.3, -0.014)),
            .at("Superquadra 308 Sul", 11.5, drift: P3(0.3, -0.4, -0.01)),
            .at("Igrejinha de Fátima", 12.3, hold: 5, drift: P3(0.2, 0.1, -0.012)),
            .at("Parque da Cidade", 13.6, hold: 6, drift: P3(0.8, 0, -0.012)),
            .at("Universidade de Brasília", 14.6, garoa: 0.9, drift: P3(0.9, 0, -0.01)),
            .at("Rodoviária do Plano Piloto", 15.6, garoa: 0.5, drift: P3(0, 0.6, -0.012)),
            .at("Memorial JK", 16.5, drift: P3(0.3, 0.2, -0.014)),
            .at("Flor do Cerrado", 17.4, hold: 5, drift: P3(-0.5, 0, -0.01)),
            .at("Torre de TV", 18.3, hold: 6.2, drift: P3(0.4, 0.3, -0.012)),
            .at("Santuário Dom Bosco", 19.2, hold: 5, drift: P3(0.2, 0, -0.012)),
            .at("Museu Nacional", 20.2, drift: P3(0.5, 0, -0.01)),
            .at("Esplanada dos Ministérios", 21.2, hold: 5.6, drift: P3(-1.6, 0, 0)),
            .at("Congresso Nacional", 22.6, garoa: 0.6, hold: 6, drift: P3(0.4, 0, -0.012)),
            .over(-10, 10, 150, 26.4, garoa: 0.3, hold: 4.5, drift: P3(-0.8, -0.6, 0.012)),
        ],
        district: { x, z in
            if x < -148 { return .europa }
            if abs(x) > 214 || z > 207 || z < -194 { return .outskirts }
            if x < 12 { return z < -59 && z > -84 && x > -96 ? .madalena : (Int(abs(x) / 24) + Int(abs(z) / 24)) % 3 == 0 ? .butanta : .europa }
            if z < -59 && x < 40 { return .europa }
            if x < 119 && z < 0 { return .faria }
            if x < 119 && z < 107 { return .liberdade }
            return .jardins
        },
        build: { $0.brasilia() }
    ) { town in
        let wings = [Rect(12, -150, 134, -60), Rect(20, -300, 172, -150), Rect(12, 115, 134, 207), Rect(20, 207, 152, 300)]
        town.open = [Rect(-222, -300, -148, 300)]
        town.bridges = [Rect(56.5, 8, 67.5, 52)]
        town.closed = town.open + wings + [Rect(134, 165, 300, 300)]
        town.clear = town.closed
        town.core = Rect(-216, -200, 212, 207)
        town.views = [
            (Rect(8, 8, 40, 52), 3), (Rect(41, 8, 83, 52), 4), (Rect(84, 8, 118, 52), 5), (Rect(128, 8, 168, 52), 4), (Rect(178, 8, 209, 52), 4), (Rect(128, 64, 168, 105), 5),
            (Rect(8, -50, 55.5, -8), 4), (Rect(134, -150, 209, -60), 4), (Rect(134, 115, 209, 155), 3), (Rect(-148, 115, -101, 155), 4), (Rect(-91, 115, -2, 155), 3),
            // Sectors that the plan keeps low
            (Rect(-148, 157, -60, 212), 5), (Rect(68, 64, 119, 107), 12), (Rect(68, -50, 119, -8), 18), (Rect(128, -50, 212, -8), 7), (Rect(178, 64, 212, 107), 7),
        ]
        town.busy = [Rect(-120, -9, 130, 9)]
        town.thermals = [P3(186, 30, 206), P3(-60, 28, -150)]
        town.reach = Rect(-215, -205, 212, 212)
        town.parks = wings + [Rect(-76, 8, 40, 52), Rect(134, -150, 209, -60), Rect(134, 115, 300, 300), Rect(-148, 115, -101, 155), Rect(-91, 115, -2, 155)]
        town.sea = { x, z in x > farShore(z) && x < nearShore(z) }
    }
}

private let white = hex(0xF3F1EA)
private let stone = hex(0xDDD8CB)
private let grey = hex(0xB3AEA4)
private let dark = hex(0x2B3438)
private let glass = hex(0x3C5257)
private let earth = hex(0xA9694A)
private let bronze = hex(0x47564A)
private let level: Float = -0.9

private func nearShore(_ z: Float) -> Float { -156.5 - 3.6 * sinf(z * 0.045 + 1) - 2.4 * sinf(z * 0.11) }
private func farShore(_ z: Float) -> Float { -213 + 4 * sinf(z * 0.04) + 3 * sinf(z * 0.09 + 2) }

/// The Eixão at a distance from the centre: both wings of the plan sweep back from the lake.
private func spine(_ d: Float) -> Float { 62 + 40 * powf(max(d, 0) / 150, 1.7) }
private func sweep(_ d: Float) -> Float { atanf(0.4533 * powf(max(d, 0.01) / 150, 0.7)) }

extension City {
    fileprivate func brasilia() {
        grounds()
        lake()
        congress()
        esplanade()
        cathedral()
        itamaraty()
        planalto()
        supreme()
        threePowers()
        justice()
        museum()
        theatre()
        busStation()
        tvTower()
        garrincha()
        memorial()
        crossSquare()
        wing(-60, -1, 190)
        wing(115, 1, 150)
        banks()
        fatima()
        domBosco()
        goodwill()
        cityPark()
        alvorada()
        bridge()
        university()
        springs()
        digitalTower()
    }

    // MARK: Shapes

    /// Surface of revolution through radii and heights, from the foot up.
    private func lathe(_ x: Float, _ y: Float, _ z: Float, _ profile: [P2], _ color: P3, _ skin: Skin = Skin(), n: Int = 40) {
        func out(_ j: Int) -> P2 {
            let d = profile[min(j + 1, profile.count - 1)] - profile[max(j - 1, 0)]
            return P2(d.y, -d.x)
        }
        func ring(_ i: Int, _ q: P2) -> P3 {
            let a = -Float(i) / Float(n) * tau
            return P3(cosf(a) * q.x, q.y, sinf(a) * q.x)
        }
        let foot = P3(x, y, z)
        for j in 0..<(profile.count - 1) {
            for i in 0..<n {
                let (p, q, r, s) = (ring(i, profile[j]), ring(i + 1, profile[j]), ring(i + 1, profile[j + 1]), ring(i, profile[j + 1]))
                b.quad(foot + p, foot + q, foot + r, foot + s, color, skin, normals: [ring(i, out(j)), ring(i + 1, out(j)), ring(i + 1, out(j + 1)), ring(i, out(j + 1))])
            }
        }
    }

    /// Standing plate given by its height, left and right edge in rows from the foot up.
    private func plate(_ rows: [(Float, Float, Float)], _ thick: Float, _ color: P3, _ skin: Skin = Skin()) {
        let h = thick / 2
        for (low, high) in zip(rows, rows.dropFirst()) {
            let ((y, a, c), (u, e, g)) = (low, high)
            b.quad(P3(a, y, h), P3(c, y, h), P3(g, u, h), P3(e, u, h), color, skin)
            b.quad(P3(c, y, -h), P3(a, y, -h), P3(e, u, -h), P3(g, u, -h), color, skin)
            b.quad(P3(c, y, h), P3(c, y, -h), P3(g, u, -h), P3(g, u, h), color, skin)
            b.quad(P3(a, y, -h), P3(a, y, h), P3(e, u, h), P3(e, u, -h), color, skin)
        }
    }

    /// Standing band along points of x, y and half its width.
    private func band(_ line: [P3], _ thick: Float, _ color: P3, _ skin: Skin = Skin()) {
        func side(_ k: Int, _ s: Float) -> P2 {
            let d = line[min(k + 1, line.count - 1)] - line[max(k - 1, 0)]
            return P2(line[k].x, line[k].y) + simd_normalize(P2(-d.y, d.x)) * line[k].z * s
        }
        let h = thick / 2
        for k in 0..<(line.count - 1) {
            let (a, c, e, g) = (side(k, 1), side(k, -1), side(k + 1, -1), side(k + 1, 1))
            func at(_ p: P2, _ z: Float) -> P3 { P3(p.x, p.y, z) }
            b.quad(at(a, h), at(c, h), at(e, h), at(g, h), color, skin)
            b.quad(at(c, -h), at(a, -h), at(g, -h), at(e, -h), color, skin)
            b.quad(at(c, h), at(c, -h), at(e, -h), at(e, h), color, skin)
            b.quad(at(a, -h), at(a, h), at(g, h), at(g, -h), color, skin)
        }
    }

    /// Row of `n` round arches along x, centred on the origin.
    private func arches(_ n: Int, _ bay: Float, _ top: Float, _ spring: Float, _ post: Float, _ depth: Float, _ color: P3, _ skin: Skin = Skin(), rise: Float = 1) {
        let (w, h, r) = (bay * Float(n), depth / 2, (bay - post) / 2)
        for i in 0..<n {
            let c = -w / 2 + (Float(i) + 0.5) * bay
            for k in 0..<8 {
                let (a, e) = (Float(8 - k) / 8 * .pi, Float(7 - k) / 8 * .pi)
                let (p, q) = (P2(c + cosf(a) * r, spring + sinf(a) * r * rise), P2(c + cosf(e) * r, spring + sinf(e) * r * rise))
                b.quad(P3(p.x, p.y, h), P3(q.x, q.y, h), P3(q.x, top, h), P3(p.x, top, h), color, skin)
                b.quad(P3(q.x, q.y, -h), P3(p.x, p.y, -h), P3(p.x, top, -h), P3(q.x, top, -h), color, skin)
                b.quad(P3(q.x, q.y, h), P3(p.x, p.y, h), P3(p.x, p.y, -h), P3(q.x, q.y, -h), color * 0.9, skin)
            }
        }
        for i in 0...n { b.box(-w / 2 + Float(i) * bay, 0, 0, post, top, depth, color, skin) }
    }

    /// Sheet of water with a pale rim.
    private func mirror(_ r: Rect, y: Float = 0.16, _ water: Int = 0x3F7686) {
        b.box(r.cx, y - 0.1, r.cz, r.w + 0.6, 0.16, r.d + 0.6, stone)
        b.slab(r, y + 0.08, hex(water), Skin(.water))
    }

    private func lawn(_ r: Rect, _ color: P3 = Paint.grass) { b.box(r.cx, 0, r.cz, r.w, 0.14, r.d, hex(0x9E998F), top: color, roof: Skin(.grass)) }

    private func path(_ points: [P2], _ width: Float, y: Float = 0.17, _ color: P3 = hex(0xCFC4AC), _ skin: Skin = Skin(.paving), people: Bool = true) {
        let line = City.curve(points)
        b.ribbon(line.map { P3($0.x, y, $0.y) }, width, 0, color, skin)
        if people { for k in stride(from: 0, to: line.count - 3, by: 3) { walks.append((P3(line[k].x, y, line[k].y), P3(line[k + 3].x, y, line[k + 3].y))) } }
    }

    private func ipe(_ x: Float, _ z: Float, y: Float = 0.14, size: Float = 1.3, _ colors: [Int] = [0xF2C21E, 0xF2C21E, 0xEDB615, 0xF6CE3A, 0xD978B4]) {
        add(random.chance(0.6) ? .roundTree : .wideTree, Instance(x, y, z, yaw: random.range(0, tau), tint: hex(random.pick(colors)), scale: size * random.range(0.85, 1.15)))
    }

    /// Low twisted tree of the savanna.
    private func scrub(_ x: Float, _ z: Float, y: Float = 0.05) {
        add(.wideTree, Instance(x, y, z, yaw: random.range(0, tau), tint: hex(random.pick([0x7F8A42, 0x8E9148, 0x6E7D3C, 0x9A8C46])), scale: random.range(0.6, 1.05)))
    }

    /// The national flag on its mast, `w` units long.
    private func flag(_ x: Float, _ y: Float, _ z: Float, _ w: Float) {
        let (h, n) = (w * 0.7, 14)
        func spot(_ u: Float, _ v: Float, _ off: Float) -> P3 { P3(x + u * w * 0.97, y + v * h - u * u * h * 0.08, z + sinf(u * 6.5) * u * w * 0.07 + off) }
        func layer(_ color: Int, _ off: Float, _ half: (Float) -> Float) {
            for k in 0..<n {
                let (a, c) = (Float(k) / Float(n), Float(k + 1) / Float(n))
                let (p, q) = (half(a), half(c))
                if p <= 0 && q <= 0 { continue }
                let (l, m) = (max(p, 0), max(q, 0))
                b.quad(spot(a, 0.5 - l, off), spot(c, 0.5 - m, off), spot(c, 0.5 + m, off), spot(a, 0.5 + l, off), hex(color), Skin(.flood))
                b.quad(spot(c, 0.5 - m, -off), spot(a, 0.5 - l, -off), spot(a, 0.5 + l, -off), spot(c, 0.5 + m, -off), hex(color), Skin(.flood))
            }
        }
        layer(0x1E8A4A, 0.01) { _ in 0.5 }
        layer(0xF5CF2B, 0.04) { 0.42 * (1 - abs($0 * 2 - 1) / 0.86) }
        layer(0x24418E, 0.07) { u in let d = (u - 0.5) / 0.175; return d * d < 1 ? 0.25 * sqrtf(1 - d * d) : 0 }
    }

    private func mast(_ x: Float, _ z: Float, _ h: Float, _ w: Float) {
        b.beam(P3(x, 0.14, z), P3(x, h, z), 0.12, white)
        flag(x + 0.06, h - w * 0.72, z, w)
    }

    // MARK: Ground and lake

    private func grounds() {
        let green = Paint.grass * 0.97
        for r in town.closed.dropFirst() { b.slab(r, 0.03, r.x0 == 134 ? hex(0xB59A58) : green, Skin(.grass)) }
        let near = stride(from: Float(-300), through: 300, by: 6).map { P2(nearShore($0), $0) }
        let far = stride(from: Float(300), through: -300, by: -6).map { P2(farShore($0), $0) }
        b.slab(Rect(-222, -300, -148, 300), level, hex(0x2F6F8A), Skin(.water))
        land([P2(-148, 300), P2(-148, -300)] + near, y: 0.05, green, Skin(.grass), wall: hex(0xA77B55))
        land([P2(-222, 300)] + far + [P2(-222, -300)], y: 0.05, green, Skin(.grass), wall: hex(0xA77B55))
        for z in stride(from: Float(-290), to: 290, by: 3.4) {
            if random.chance(0.8) { tree(farShore(z) - random.range(2, 7), z, y: 0.05, size: 1.2) }
            if abs(z + 88) > 7 && !(z > -52 && z < 2) && random.chance(0.4) { tree(nearShore(z) + random.range(1.2, 2.4), z, y: 0.05, size: 1, bloom: 0.2) }
        }
    }

    private func lake() {
        let shore = { (a: Float, c: Float) in stride(from: a, through: c, by: 4).map { P2(nearShore($0), $0) } }
        beach(shore(-50, 0), width: 7, level: level, surf: 5, parasols: 0.5, people: 0.8)
        promenade(shore(2, 114), -3.4, -1.2, y: 0.13, people: 1)
        // Marina with its piers, and a clubhouse
        for z in [66, 76, 86, 96] as [Float] {
            let x = nearShore(z)
            b.box(x - 6, level + 0.3, z, 13, 0.3, 1.1, hex(0xA08058), Skin(.shed), under: true)
            for k in 0..<3 { for s in [-1, 1] as [Float] where random.chance(0.75) { add(.sail, Instance(x - 4 - Float(k) * 3.6, level, z + s * 2.1, yaw: .pi / 2, tint: hex(random.pick([0xF4F1E8, 0x2F6FB5, 0xC8281E])), scale: 0.72)) } }
        }
        for z in stride(from: Float(6), to: 60, by: 13) {
            let x = nearShore(z) + 2.2
            b.cylinder(x + 1.6, 0.05, z, 1.1, 1.1, 1.3, hex(0xE9DFC8), Skin(.shop, 1.2, 1.3), n: 10)
            b.cylinder(x + 1.6, 1.35, z, 2, 0.1, 1, hex(0xB08A54), Skin(.tile), n: 12)
            light(x, z, 7, P3(1, 0.8, 0.5) * 0.6)
        }
        sailing([P2(-172, -40), P2(-186, -20), P2(-196, 20), P2(-190, 60), P2(-178, 74), P2(-172, 40), P2(-176, 0), P2(-171, -30)], level, .sail, speed: 0.9, every: 26, colors: [0xF4F1E8, 0xE23B2E, 0xF2C230, 0x2F8FD0])
        sailing([P2(-176, 104), P2(-196, 120), P2(-190, 170), P2(-176, 196), P2(-172, 160), P2(-176, 124)], level, .sail, speed: 0.8, every: 34, colors: [0xF4F1E8, 0x3EA55A, 0xF2C230])
        sailing([P2(-202, -210), P2(-196, -120), P2(-201, -40), P2(-198, 40), P2(-203, 150), P2(-198, 230)], level, .ferry, speed: 1.3, every: 170, colors: [0x2F6FB5])
        // Paddlers standing on their boards
        for k in 0..<15 {
            let z = Float(k) * 4.6 - 52 + random.range(-1, 1)
            let (x, yaw) = (nearShore(z) - random.range(9, 17), random.range(0, tau))
            let color = hex(random.pick([0xF2C230, 0xE2632B, 0x3EC0B0, 0xEDE9DF, 0xD84B7C]))
            b.at(x, level + 0.03, z, yaw: yaw) {
                b.box(0, 0, 0, 1.5, 0.09, 0.42, color)
                b.beam(P3(0.18, 0.1, 0.3), P3(0.02, 0.62, 0.04), 0.035, hex(0x33383A))
            }
            add(.person, Instance(x, level + 0.12, z, yaw: yaw, tint: hex(random.pick(Life.clothes)), scale: 1.12))
        }
        for z in [-10, 24, 112, 176] as [Float] { for k in 0..<4 { add(.capybara, Instance(nearShore(z) + 1.6 + Float(k % 2) * 0.8, 0.06, z + Float(k) * 0.9, yaw: random.range(0, tau), scale: random.range(0.8, 1.15))) } }
        // Hermitage of Dom Bosco on the other side
        let p = P2(farShore(20) - 4, 20)
        b.taper(Rect(p.x - 2, p.y - 2, p.x + 2, p.y + 2), Rect(p.x - 0.03, p.y - 0.03, p.x + 0.03, p.y + 0.03), 0.05, 5, white, Skin(.flood))
        b.beam(P3(p.x, 4.8, p.y), P3(p.x, 6.4, p.y), 0.12, dark)
        b.beam(P3(p.x, 5.8, p.y - 0.4), P3(p.x, 5.8, p.y + 0.4), 0.12, dark)
        for z in stride(from: Float(-40), through: 0, by: 10) { light(nearShore(z), z, 8, P3(1, 0.85, 0.6) * 0.6) }
    }

    /// Bridge of three arches that cross over the deck from one side to the other.
    private func bridge() {
        let (x0, x1, z): (Float, Float, Float) = (-146, -222, -88)
        func deck(_ x: Float) -> Float { 0.05 + 3.8 * smooth(0, 15, x0 - x) * smooth(0, 13, x - x1) }
        let line = stride(from: x0, through: x1, by: -2).map { P3($0, deck($0), z) }
        drive(line, 8, traffic: 0.16, deck: 0.6, lamps: false)
        for s in [-1, 1] as [Float] { for (p, q) in zip(line, line.dropFirst()) { b.beam(p + P3(0, 0.25, s * 4), q + P3(0, 0.25, s * 4), 0.3, white) } }
        let steel = hex(0xF6F5F0)
        for k in 0..<3 {
            let (a, c, s) = (-155 - Float(k) * 18.4, -173.4 - Float(k) * 18.4, Float(k % 2 == 0 ? 1 : -1))
            func arch(_ t: Float) -> P3 { P3(mix(a, c, t), level + 15.6 * powf(max(0, 4 * t * (1 - t)), 0.8), z + s * mix(5.4, -5.4, t)) }
            for i in 0..<28 { b.beam(arch(Float(i) / 28), arch(Float(i + 1) / 28), 1.15, steel, Skin(.flood)) }
            for i in 0..<9 {
                let t = 0.18 + Float(i) * 0.08
                let top = arch(t)
                for e in [-1, 1] as [Float] { b.beam(P3(mix(a, c, 0.1 + Float(i) * 0.1), deck(top.x) + 0.2, z + e * 4), top, 0.09, steel, Skin(.flood)) }
            }
            for t in [0, 1] as [Float] { let p = arch(t); b.box(p.x, level - 0.6, p.z, 3, 1.3, 3, hex(0xC9C4B8), Skin(.concrete)) }
            light((a + c) / 2, z, 12, P3(0.75, 0.8, 1) * 0.8)
        }
    }

    // MARK: Three powers

    private func congress() {
        lawn(Rect(-117, 8, -77, 52))
        for r in [Rect(-91.4, 10, -80, 26.4), Rect(-91.4, 33.6, -80, 50), Rect(-116.4, 20, -107, 25.4), Rect(-116.4, 34.6, -107, 40)] { mirror(r) }
        b.slab(Rect(-92, 9, -77, 51).grown(-0.4), 0.15, hex(0x86A652), Skin(.grass))
        let marble = Skin(.flood)
        b.at(-99, 0.14, 30, yaw: .pi / 2) {
            b.box(0, 0, 0, 38, 2.2, 10.4, glass, Skin(.curtain, 0.95, 2.2, seed: 201))
            for x in stride(from: Float(-19), through: 19, by: 3.166) { for z in [-6.3, 6.3] as [Float] { b.box(x, 0, z, 0.34, 2.2, 0.5, white, marble) } }
            b.box(0, 2.2, 0, 41.4, 0.9, 14, white, marble, top: hex(0xE6E3DA), under: true)
            // Senate and Chamber
            b.dome(-12, 3.1, 0, 5.4, 3.7, 5.4, white, marble, n: 40, rows: 9)
            lathe(10.8, 3.1, 0, [P2(2.9, 0), P2(4.5, 0.42), P2(5.8, 1.2), P2(6.7, 2.3), P2(7.1, 3.7)], white, marble, n: 48)
            lathe(10.8, 3.1, 0, [P2(7.1, 3.7), P2(6.75, 3.7)], white, marble, n: 48)
            lathe(10.8, 3.1, 0, [P2(6.75, 3.7), P2(6.3, 3.2), P2(0.01, 3.05)], hex(0xD3D0C6), n: 48)
            // Twin towers joined halfway up
            for s in [-1, 1] as [Float] {
                b.box(s * 2.6, 0, -12.4, 2.7, 30, 9.2, hex(0x577069), Skin(.curtain, 0.62, 1.07, seed: 202), top: hex(0xC9C6BC))
                for z in [-17, -7.8] as [Float] { b.box(s * 2.6, 0, z, 2.95, 30.4, 0.3, white, marble) }
                b.box(s * 2.6, 30, -12.4, 1.4, 0.9, 4, stone)
                b.box(s * 2.6, 30.9, -12.4, 0.3, 0.3, 0.3, hex(0xFF2A1A), Skin(.beacon))
            }
            b.box(0, 13.4, -12.4, 2.6, 3.3, 7.4, white, marble, front: Skin(.ribbon, 0.6, 1.1, seed: 203), under: true)
            // Ramp to the terrace and the way in below it
            b.ribbon([P3(0, 3.12, 6.9), P3(0, 0.06, 21)], 4.4, 0.3, white, marble)
            for s in [-2.2, 2.2] as [Float] { b.beam(P3(s, 3.4, 6.9), P3(s, 0.3, 21), 0.26, white, marble) }
            b.box(0, 0, 7.1, 9, 1.9, 0.3, dark)
        }
        mass(Rect(-106, 9, -92, 51), 3)
        mass(Rect(-116, 26, -106.6, 34), 28)
        for z in [31.2, 28.8] as [Float] { add(.person, Instance(-78.6, 0.2, z * 1.12 - 3.6, tint: hex(0xC8281E), scale: 1.3)) }
        mast(-80.6, 28.4 - 19, 7, 2.4)
        plaza(Rect(-79.8, 9, -77.4, 51), 26)
        plaza(Rect(-104, 24, -94, 36), 12, y: 3.26)
        light(-86, 30, 16, P3(1, 0.93, 0.8) * 0.8)
        for z in [16, 44] as [Float] { light(-90, z, 12, P3(1, 0.93, 0.8) * 0.7) }
        light(-111, 30, 13, P3(1, 0.93, 0.8) * 0.7)
    }

    private func esplanade() {
        // Lawn with the ways that people have trodden into it
        let r = Rect(-76, 8, -2, 52)
        lawn(r)
        for k in 0..<12 where k % 2 == 0 { let x = -70 + Float(k) * 6; b.slab(Rect(x, 8.6, x + 6, 51.4), 0.15, hex(0x86A652), Skin(.grass)) }
        for way in [[P2(-70, 9), P2(-60, 24), P2(-52, 38), P2(-46, 51)], [P2(-30, 51), P2(-34, 34), P2(-26, 20), P2(-12, 9)], [P2(-70, 50), P2(-50, 40), P2(-32, 33), P2(-3, 28)]] { path(way, 0.8, earth, Skin(.sand)) }
        // One flag for each state
        for k in 0..<27 {
            let z = 9.5 + Float(k) * 1.58
            b.beam(P3(-74.8, 0.14, z), P3(-74.8, 4.4, z), 0.08, white)
            let (p, q) = (hex(random.pick([0x1E8A4A, 0xC8281E, 0x24418E, 0xF5CF2B, 0xF1EDE4, 0x26282A])), hex(random.pick([0xF1EDE4, 0xF5CF2B, 0x24418E])))
            for (n, c) in [p, q, p].enumerated() { b.box(-74.1, 3.3 + Float(n) * 0.34, z, 1.3, 0.34, 0.05, c, under: true) }
        }
        for _ in 0..<7 { add(.kite, Instance(random.range(-60, -10), random.range(8, 15), random.range(16, 46), tint: hex(random.pick([0xE23B2E, 0xF2C230, 0x2F8FD0, 0x3EA55A])), extra: P4(random.range(0, 9), 0, 0, 0))) }
        plaza(Rect(-62, 14, -8, 46), 60)
        for x in [-58, -36, -14] as [Float] { light(x, 30, 9, P3(0.9, 0.95, 0.8) * 0.3) }

        // Ten blocks to the north and seven to the south
        lawn(Rect(-72, 64, -2, 105))
        lawn(Rect(-77, -50, -28, -8))
        for k in 0..<10 { ministry(-68.4 + Float(k) * 7, 78.6, 1) }
        for k in 0..<7 { ministry(-73.4 + Float(k) * 7, -22.6, -1) }
        for x in stride(from: Float(-71), to: -2, by: 3.4) { if random.chance(0.75) { ipe(x, 103.6) } else { tree(x, 103.6, size: 1.2, bloom: 0) } }
        for x in stride(from: Float(-76), to: -28, by: 3.4) { if random.chance(0.4) { ipe(x, -48.6) } else { tree(x, -48.6, size: 1.3, bloom: 0) } }
    }

    /// Slab of green glass between two blank ends, with its annex away from the lawn.
    private func ministry(_ x: Float, _ z: Float, _ out: Float) {
        let marble = Skin(.flood)
        b.box(x, 0.14, z, 2.3, 8.2, 25, hex(0x9CD0B2), Skin(.brise, 0.9, 0.82, seed: 210), top: hex(0xC9C6BC))
        for s in [-1, 1] as [Float] { b.box(x, 0.14, z + s * 12.7, 2.9, 8.7, 0.5, white, marble) }
        b.box(x, 8.34, z, 2.7, 0.34, 25, white, under: true)
        for dz in [-7, 1, 8] as [Float] { b.box(x, 8.68, z + dz, 1.3, 0.55, 2.4, stone) }
        b.box(x, 0.14, z + out * 18.4, 4.6, 2.6, 6, hex(0xD9D4C8), Skin(.ribbon, 0.9, 1.3, seed: 211), top: grey)
        b.box(x, 1.4, z + out * 14.4, 1.2, 0.5, 3, white, under: true)
        mass(Rect(x - 1.4, z - 12.8, x + 1.4, z + 12.8), 8)
        b.slab(Rect(x + 1.9, z - 12.6, x + 5, z + 12.6), 0.16, Paint.asphalt, Skin(.asphalt))
        for dz in stride(from: Float(-11.6), to: 12, by: 0.95) where random.chance(0.72) { add(.car, Instance(x + 3.5, 0.17, z + dz, yaw: random.chance(0.5) ? 0 : .pi, tint: hex(random.pick(Traffic.colors)))) }
        light(x + 2, z - out * 14, 6, P3(1, 0.9, 0.7) * 0.5)
    }

    private func planalto() {
        let r = Rect(-148, 64, -105, 105)
        lawn(r)
        mirror(Rect(-144, 92.4, -111, 97.6))
        mirror(Rect(-110.6, 74, -107, 96))
        b.at(-127.5, 0.14, 83) {
            b.box(0, 0, 0, 25, 1, 9.5, dark)
            b.box(0, 1, 0, 29, 0.4, 13.6, white, Skin(.flood), under: true)
            b.box(0, 1.4, 0, 25, 4.4, 9.6, glass, Skin(.curtain, 1.05, 1.47, seed: 221))
            b.box(0, 5.8, 0, 29, 0.6, 13.6, white, Skin(.flood), top: hex(0xE2DED2), under: true)
            for k in 0..<9 { for s in [-1, 1] as [Float] { b.at(-13 + Float(k) * 3.25, 0, s * 6.8, yaw: -s * .pi / 2) { blade(5.8) } } }
            b.box(0, 6.4, 0, 12, 0.7, 5, stone)
            b.ribbon([P3(-5, 1.4, -6.6), P3(-5, 0.05, -15.4)], 3, 0.24, white, Skin(.flood))
            b.box(6, 0, -9.6, 1.6, 2.4, 2, white, Skin(.flood))
        }
        mass(Rect(-142, 76, -113, 90), 6)
        mast(-108.6, 69, 9, 3)
        for x in stride(from: Float(-146), to: -106, by: 4.6) { if random.chance(0.3) { ipe(x, 102.6) } else { tree(x, 102.6, size: 1.3, bloom: 0) } }
        for z in stride(from: Float(70), to: 102, by: 5) { palm(-146.4, z, size: 1.4) }
        plaza(Rect(-140, 65.4, -114, 69), 20)
        light(-128, 94, 15, P3(1, 0.92, 0.75) * 0.8)
        light(-128, 70, 13, P3(1, 0.92, 0.75) * 0.7)
        light(-109, 84, 9, P3(1, 0.92, 0.75) * 0.6)
    }

    /// Marble column like half a sail. It leaves the wall towards -x and stands on its tip.
    private func blade(_ h: Float) {
        plate([(0, -0.7, -0.45), (h * 0.09, -0.95, -0.1), (h * 0.2, -1.05, 0.5), (h * 0.3, -1, 0.05), (h * 0.46, -0.9, -0.36), (h * 0.7, -0.8, -0.58), (h, -0.74, -0.66)], 0.3, white, Skin(.flood))
    }

    private func supreme() {
        let r = Rect(-148, -50, -112, -8)
        pavement(r, color: stone)
        b.slab(Rect(-147, -49, -113, -36), 0.16, Paint.grass, Skin(.grass))
        b.at(-130, 0.14, -25.5) {
            b.box(0, 0, 0, 13, 0.9, 15, dark)
            b.box(0, 0.9, 0, 17.4, 0.4, 18, white, Skin(.flood), under: true)
            b.box(0, 1.3, -0.6, 12.6, 4.2, 14.4, glass, Skin(.curtain, 1.05, 1.4, seed: 222))
            b.box(0, 5.5, 0, 17.4, 0.6, 18, white, Skin(.flood), top: hex(0xE2DED2), under: true)
            for k in 0..<7 { for s in [-1, 1] as [Float] { b.at(s * 8.7, 0, -7.8 + Float(k) * 2.6, yaw: s > 0 ? .pi : 0) { blade(5.5) } } }
            b.ribbon([P3(0, 1.3, 8.8), P3(0, 0.05, 13)], 4, 0.24, white, Skin(.flood))
        }
        mass(Rect(-139, -35, -121, -16), 6)
        // Blindfolded Justice, seated with her sword
        b.at(-139.5, 0.16, -13) {
            b.box(0, 0, 0, 1.2, 0.5, 1.5, stone)
            b.box(0, 0.5, 0, 1, 1.1, 1.3, white, Skin(.flood))
            b.box(0, 1.6, -0.2, 0.8, 1.3, 0.6, white, Skin(.flood))
            b.box(0, 2.9, -0.2, 0.42, 0.55, 0.42, white, Skin(.flood))
            b.box(0, 1.6, 0.4, 1.5, 0.14, 0.2, hex(0xCFCABC))
        }
        for (x, z) in [(-140, -43), (-122, -43)] as [(Float, Float)] {
            b.cylinder(x, 0.14, z, 4.6, 4.6, 5.4, hex(0x47646C), Skin(.curtain, 0.9, 1.1, seed: 223), n: 28, top: stone)
            mass(Rect(x - 4, z - 4, x + 4, z + 4), 5)
        }
        mast(-117, -12, 8, 2.6)
        for z in stride(from: Float(-46), to: -10, by: 4.4) { palm(-146.4, z, size: 1.3); palm(-113.6, z, size: 1.3) }
        plaza(Rect(-146, -12, -114, -8.6), 30)
        light(-130, -11, 14, P3(1, 0.92, 0.75) * 0.8)
        light(-119, -26, 10, P3(1, 0.92, 0.75) * 0.6)
    }

    private func threePowers() {
        let r = Rect(-148, 8, -118, 52)
        pavement(r, color: hex(0xE4DDCD))
        for k in 0..<5 { b.slab(Rect(-147, 12.6 + Float(k) * 8, -119, 12.9 + Float(k) * 8), 0.155, hex(0xC2B9A8)) }
        for k in 0..<4 { b.slab(Rect(-141.2 + Float(k) * 6, 8.4, -140.9 + Float(k) * 6, 51.6), 0.156, hex(0xC2B9A8)) }
        // Bundle of poles under a flag as large as a house
        for k in 0..<12 {
            let a = Float(k) / 12 * tau
            b.beam(P3(-139 + cosf(a) * 1.3, 0.14, 19 + sinf(a) * 1.3), P3(-139 + cosf(a) * 0.12, 29, 19 + sinf(a) * 0.12), 0.2, hex(0xC9CCC8), Skin(.flood), end: 0.12)
        }
        b.cylinder(-139, 0.14, 19, 2.2, 2.2, 0.5, stone, n: 24)
        flag(-138.9, 22.6, 19, 8.4)
        // The two warriors
        b.box(-123.4, 0.14, 36, 2, 0.5, 4.4, stone)
        for s in [-1, 1] as [Float] {
            b.at(-123.4, 0.64, 36 + s * 0.85, yaw: .pi / 2) {
                for e in [-1, 1] as [Float] { b.beam(P3(e * 0.42, 0, 0), P3(e * 0.12, 1.9, 0), 0.16, bronze, end: 0.26) }
                plate([(1.8, -0.24, 0.24), (2.6, -0.3, 0.3), (3.5, -0.66, 0.66), (3.8, -0.5, 0.5)], 0.26, bronze)
                b.box(0, 3.8, 0, 0.3, 0.75, 0.3, bronze)
                b.beam(P3(s * -0.95, 0, 0.2), P3(s * -0.8, 5.4, 0.2), 0.1, bronze)
                b.beam(P3(s * -0.6, 3.6, 0.05), P3(s * -0.88, 2.5, 0.2), 0.14, bronze)
                b.beam(P3(s * 0.6, 3.6, 0), P3(s * 0.8, 2.7, 0), 0.14, bronze)
            }
        }
        // Museum of the city, a beam with the founder's head on it
        b.box(-121.6, 0.14, 21, 2, 2.4, 2.6, white, Skin(.flood))
        b.box(-121.6, 2.4, 21, 2.6, 2.1, 14, white, Skin(.flood), under: true)
        b.box(-120.2, 2.9, 24.6, 0.5, 0.7, 0.5, bronze)
        b.dome(-120.1, 3.5, 24.6, 0.42, 0.62, 0.46, bronze, n: 10, rows: 4)
        // Dovecote
        b.at(-127, 0.14, 45, yaw: .pi / 2) {
            for s in [-1, 1] as [Float] { b.at(s * 0.5, 0, 0) { plate([(0, -0.26, 0.26), (2.4, -0.2, 0.2), (4.6, -0.34, 0.34), (5.4, -0.2, 0.2)], 1.2, white, Skin(.flood)) } }
            b.box(0, 2.6, 0, 1, 1.2, 1.1, white, Skin(.flood), under: true)
            for y in [2.9, 3.4] as [Float] { b.box(0, y, 0.56, 0.6, 0.18, 0.04, dark) }
        }
        // Pantheon, a dove about to take off
        func wing(_ u: Float, _ side: Float, _ t: Float) -> P3 {
            let top = 1.9 + (u < 0 ? 3.6 : 2.7) * powf(abs(u), 1.9)
            let (low, high) = (P2(1.5 * sqrtf(max(0, 1 - u * u)), u * 2.7), P2(3.3 * sqrtf(max(0, 1 - powf(abs(u), 5))) * (0.62 + 0.38 * abs(u)) + 0.02, u * 6.8))
            let p = mix(low, high, powf(t, 1.7))
            return P3(-141.6 + side * p.x, 0.14 + top * t, 40.6 + p.y)
        }
        for i in 0..<20 {
            let (u, v) = (Float(i) / 10 - 1, Float(i + 1) / 10 - 1)
            b.quad(wing(v, -1, 1), wing(v, 1, 1), wing(u, 1, 1), wing(u, -1, 1), white, Skin(.flood))
            for j in 0..<5 {
                let (t, w) = (Float(j) / 5, Float(j + 1) / 5)
                b.quad(wing(v, 1, t), wing(u, 1, t), wing(u, 1, w), wing(v, 1, w), white, Skin(.flood))
                b.quad(wing(u, -1, t), wing(v, -1, t), wing(v, -1, w), wing(u, -1, w), white, Skin(.flood))
            }
        }
        mass(Rect(-144, 35, -139, 46), 3)
        b.box(-134.5, 0.14, 48.4, 1, 1.6, 1, stone)
        b.cylinder(-134.5, 1.74, 48.4, 0.34, 0.02, 1.2, hex(0xFF9A2E), Skin(.neon), n: 8)
        for (k, p) in [P2(-133, 31), P2(-129.4, 28), P2(-132, 15)].enumerated() { for i in 0..<9 { b.box(p.x + Float(i % 3) * 0.5, 0.16, p.y + Float(i / 3) * 0.6 + Float(k), 0.16, 0.12, 0.1, hex(0x6E7478)) } }
        plaza(Rect(-137, 12, -119, 50), 70)
        for (x, z) in [(-124, 36), (-139, 22), (-141, 44), (-124, 20), (-130, 12)] as [(Float, Float)] { light(x + 1, z + 1, 10, P3(1, 0.88, 0.66) * 0.7) }
    }

    private func itamaraty() {
        let r = Rect(-111, -50, -78, -8)
        pavement(r, color: stone)
        b.slab(r.grown(-1.4), 0.16, hex(0x3B6F7E), Skin(.water))
        let concrete = hex(0xE6E0D2)
        b.at(-94.5, 0.16, -31) {
            b.box(0, 0, 0, 17, 6.6, 17, glass, Skin(.curtain, 1.1, 2.2, seed: 231), top: stone)
            b.box(0, 0, 0, 20.4, 0.3, 20.4, concrete)
            for k in 0..<4 { b.at(0, 0, 0, yaw: Float(k) * .pi / 2) { b.at(0, 0, 9.95) { arches(9, 2.21, 7.1, 5.5, 0.26, 0.5, concrete, Skin(.flood)) } } }
            b.box(0, 7.1, 0, 20.4, 0.5, 20.4, concrete, Skin(.flood), top: hex(0xCFC8B8), under: true)
            b.box(0, 7.6, 0, 13, 0.16, 13, stone, top: Paint.grass, roof: Skin(.grass))
            b.box(0, 7.6, 0, 6, 1, 6, hex(0x56737B), Skin(.glassroof, 0.8, 1), top: hex(0xBFD0D2))
        }
        for q in [P2(-5, 5), P2(5, 5), P2(-5, -5), P2(5, -5), P2(0, 5.4)] { tree(-94.5 + q.x, -31 + q.y, y: 7.8, size: 0.6, bloom: 0.2) }
        mass(Rect(-105, -41, -84, -21), 8)
        b.box(-94.5, 0.1, -15, 3.4, 0.34, 13, concrete, top: hex(0xD9D2C2), roof: Skin(.paving))
        // Meteor of five marble pieces
        b.box(-86, 0.1, -14.4, 1.6, 0.3, 1.6, stone)
        for k in 0..<5 {
            b.at(-86, 2, -14.4, yaw: Float(k) / 5 * tau) {
                b.at(0, 0, 0, yaw: 0.35) { band([P3(0.24, -1.5, 0), P3(1.3, -1, 0.1), P3(1.78, 0, 0.5), P3(1.3, 1, 0.9), P3(0.3, 1.56, 0.7)], 0.86, white, Skin(.flood)) }
            }
        }
        b.dome(-86, 1.2, -14.4, 0.95, 1.5, 0.95, hex(0x4A5560), Skin(), n: 10, rows: 4)
        // Water gardens
        for (x, z, w) in [(-104, -14, 2.6), (-101, -16.4, 1.6), (-81.6, -20, 1.9), (-82, -32, 1.8), (-107, -26, 1.8), (-107.4, -38, 2), (-82, -43, 2.2), (-90, -46, 2)] as [(Float, Float, Float)] {
            b.cylinder(x, 0.1, z, w, w, 0.2, stone, n: 16, top: hex(0x6E9A48), roof: Skin(.grass))
            if w > 1.7 { palm(x, z, y: 0.3, size: 1) }
            for k in 0..<5 { b.dome(x + cosf(Float(k) * 1.3) * w * 0.6, 0.28, z + sinf(Float(k) * 1.3) * w * 0.6, 0.4, 0.4, 0.4, hex(random.pick([0x3F6B38, 0xD986B8, 0x6B9145])), Skin(.flower), n: 6, rows: 2) }
        }
        plaza(Rect(-110, -9.4, -79, -8.2), 14)
        light(-94, -18, 13, P3(1, 0.88, 0.62) * 0.9)
        light(-82, -31, 11, P3(1, 0.88, 0.62) * 0.7)
        light(-94, -31, 13, P3(1, 0.88, 0.62) * 0.7)
    }

    private func justice() {
        let r = Rect(-104, 64, -73, 105)
        lawn(r)
        mirror(Rect(-82.6, 72, -76, 94))
        let concrete = hex(0xDCD6C8)
        b.at(-92, 0.14, 83, yaw: .pi / 2) {
            b.box(0, 0, 0, 20, 6, 14, glass, Skin(.curtain, 1.1, 1.5, seed: 232), top: stone)
            for s in [-1, 1] as [Float] { b.at(0, 0, s * 8.6) { arches(8, 2.7, 6.4, 4.9, 0.36, 0.7, concrete, Skin(.flood)) } }
            for s in [-1, 1] as [Float] { for k in 0..<6 { b.box(s * 10.8, 0, -7.5 + Float(k) * 3, 0.4, 6.4, 1, concrete, Skin(.flood)) } }
            b.box(0, 6.4, 0, 22.4, 0.6, 18.4, concrete, Skin(.flood), top: hex(0xCFC8B8), under: true)
            // Gutters that pour into the pool
            for (k, y) in [2.4, 4.1, 3.2, 4.7, 2.8, 3.8].enumerated() as EnumeratedSequence<[Float]> {
                let x = -6.75 + Float(k) * 2.7
                b.ribbon([P3(x, y + 0.5, 8.4), P3(x, y + 0.42, 9.8), P3(x, y + 0.1, 10.8), P3(x, y - 0.4, 11.3)], 1.1, 0.16, white, Skin(.flood))
                for side in [-0.6, 0.6] as [Float] { b.ribbon([P3(x + side, y + 0.8, 8.4), P3(x + side, y + 0.72, 9.8), P3(x + side, y + 0.4, 10.9), P3(x + side, y - 0.3, 11.4)], 0.14, 0.5, white, Skin(.flood)) }
                b.beam(P3(x, 0.06, 11.7), P3(x, y - 0.2, 11.35), 0.5, hex(0xE4F3F6), Skin(.jet, 9, 9))
                b.cylinder(x, 0.06, 11.7, 0.8, 0.8, 0.04, hex(0xDDF0F4), n: 12)
            }
        }
        mass(Rect(-101, 72, -83, 94), 6.6)
        for z in stride(from: Float(66), to: 104, by: 5) { tree(-102.6, z, size: 1.2, bloom: 0) }
        for x in stride(from: Float(-99), to: -74, by: 4) { ipe(x, 102) }
        plaza(Rect(-100, 65, -75, 68), 14)
        light(-80, 83, 12, P3(0.85, 0.95, 1) * 0.8)
        light(-92, 97, 11, P3(1, 0.9, 0.7) * 0.6)
    }

    // MARK: Culture

    private func cathedral() {
        pavement(Rect(-27, -50, -2, -8), color: hex(0xDAD4C6))
        let c = P2(-14.5, -31)
        b.cylinder(c.x, 0.14, c.y, 10.6, 10.6, 0.3, stone, n: 48, top: hex(0x3F7F93), roof: Skin(.water))
        let shape = [P2(7.7, 0.3), P2(6.1, 2.6), P2(4.7, 5.3), P2(3.4, 8.3), P2(2.6, 11), P2(2.65, 12.6), P2(3.35, 14.4), P2(4.8, 16.6)]
        let thick: [Float] = [0.5, 0.8, 1, 1.05, 1, 0.9, 0.6, 0.1]
        let panes = [0x2E6FB0, 0x4F9AC8, 0x58A88C, 0xE8F2F2, 0xBFDDE6, 0x9A7B50, 0x3A86B8]
        func rib(_ t: Float, _ j: Int, _ off: Float = 0) -> P3 {
            let a = t / 16 * tau + 0.196
            return P3(c.x + cosf(a) * (shape[j].x + off), shape[j].y, c.y + sinf(a) * (shape[j].x + off))
        }
        for k in 0..<16 {
            let a = Float(k) / 16 * tau + 0.196
            for j in 0..<7 {
                func edge(_ j: Int, _ out: Float, _ side: Float) -> P3 { rib(Float(k), j, out * thick[j]) + P3(-sinf(a), 0, cosf(a)) * side * mix(0.3, 0.1, max(0, Float(j) - 4) / 3) }
                for (p, q) in [(P2(0.6, 1), P2(0.6, -1)), (P2(0.6, -1), P2(-0.4, -1)), (P2(-0.4, -1), P2(-0.4, 1)), (P2(-0.4, 1), P2(0.6, 1))] {
                    b.quad(edge(j, p.x, p.y), edge(j, q.x, q.y), edge(j + 1, q.x, q.y), edge(j + 1, p.x, p.y), white, Skin(.flood))
                }
            }
            for j in 0..<4 {
                for i in 0..<4 {
                    let (p, q) = (Float(k) + Float(i) / 4, Float(k) + Float(i + 1) / 4)
                    for h in 0..<2 {
                        let (u, v) = (Float(h) / 2, Float(h + 1) / 2)
                        let wave = Int((sinf(Float(j * 2 + h) * 0.9 + Float(k * 4 + i) * 0.62) + 1) * 2.4 + Float(h))
                        b.quad(mix(rib(q, j, -0.2), rib(q, j + 1, -0.2), u), mix(rib(p, j, -0.2), rib(p, j + 1, -0.2), u), mix(rib(p, j, -0.2), rib(p, j + 1, -0.2), v), mix(rib(q, j, -0.2), rib(q, j + 1, -0.2), v), hex(panes[wave % 7]), Skin(.flood))
                    }
                }
            }
        }
        b.cylinder(c.x, 10.9, c.y, 2.5, 2.5, 0.3, white, n: 24)
        b.beam(P3(c.x, 11, c.y), P3(c.x, 18.4, c.y), 0.2, white, Skin(.flood))
        b.beam(P3(c.x - 0.8, 17.2, c.y), P3(c.x + 0.8, 17.2, c.y), 0.2, white, Skin(.flood))
        mass(Rect(-20, -37, -9, -25), 9)
        // Way in under the water, watched by the four evangelists
        b.slab(Rect(-16.2, -20.6, -12.8, -11), 0.19, dark)
        b.box(-14.5, 0.14, -21, 4.4, 1.3, 1.6, white, Skin(.flood))
        for (x, z) in [(-18.2, -18.6), (-18.2, -15.6), (-18.2, -12.6), (-10.8, -15)] as [(Float, Float)] {
            b.box(x, 0.14, z, 1, 0.3, 1, stone)
            b.at(x, 0.44, z, yaw: x < -14 ? .pi / 2 : -.pi / 2) {
                plate([(0, -0.42, 0.42), (1.4, -0.34, 0.34), (2.3, -0.46, 0.46), (2.7, -0.16, 0.16)], 0.5, bronze)
                b.box(0, 2.6, 0, 0.32, 0.5, 0.34, bronze)
                b.beam(P3(0.3, 2.1, 0.1), P3(0.6, 1.3, 0.42), 0.16, bronze)
            }
        }
        // Belfry with four bells, and the egg of the baptistery
        b.at(-5, 0.14, -16.2, yaw: .pi / 4) {
            plate([(0, -0.5, 0.5), (4.6, -0.24, 0.24), (5.4, -0.7, 0.7), (6, -2.7, 2.7), (6.4, -2.8, 2.8)], 0.5, white, Skin(.flood))
            for x in [-2.2, -0.8, 0.8, 2.2] as [Float] { b.cylinder(x, 4.7, 0, 0.5, 0.2, 0.95, hex(0x6B5A3A), n: 10); b.beam(P3(x, 5.5, 0), P3(x, 6.6, 0), 0.08, dark) }
        }
        lathe(-23, 0.14, -14.6, (0...8).map { let e = (Float($0) / 8 - 0.18) / 0.82 * .pi / 2; return P2(max(0.01, cosf(e) * 2.3), 0.44 + sinf(e) * 2) }, white, Skin(.flood), n: 24)
        for x in stride(from: Float(-25), to: -3, by: 4.4) { tree(x, -47.4, size: 1.4, bloom: 0.1) }
        plaza(Rect(-26, -20, -3, -9), 46)
        light(c.x, c.y + 11, 14, P3(0.8, 0.92, 1) * 0.9)
        light(c.x + 11, c.y, 12, P3(0.8, 0.92, 1) * 0.8)
        light(-20, -13, 8, P3(1, 0.85, 0.6) * 0.6)
    }

    private func museum() {
        pavement(Rect(8, -50, 55.5, -8), color: hex(0xDDD7C9))
        let c = P2(23, -30)
        b.dome(c.x, 0.14, c.y, 11.6, 10.4, 11.6, white, Skin(.flood), n: 56, rows: 14)
        mass(Rect(14, -39, 32, -21), 8)
        // Ramp to the door and the loop that leaves the dome and comes back
        b.ribbon([P3(23, 3.1, -19.4), P3(23, 0.16, -9.4)], 3, 0.3, white, Skin(.flood))
        b.box(23, 3.1, -20, 3.4, 2, 1.6, dark)
        let loop = (0...22).map { k -> P3 in
            let a = Float(k) / 22 * 1.5 - 0.42
            let away = sinf(Float(k) / 22 * .pi)
            return P3(c.x + cosf(a) * (10 + 5.6 * away), 5.2 + 0.5 * away, c.y + sinf(a) * (10 + 5.6 * away))
        }
        b.ribbon(loop, 2, 0.5, white, Skin(.flood))
        for off in [-0.95, 0.95] as [Float] {
            let edge = City.beside(loop.map { P2($0.x, $0.z) }, off)
            for k in 0..<22 { b.beam(P3(edge[k].x, loop[k].y + 0.3, edge[k].y), P3(edge[k + 1].x, loop[k + 1].y + 0.3, edge[k + 1].y), 0.14, white, Skin(.flood)) }
        }
        for (x, z, r) in [(40, -16.4, 3.6), (31.6, -12.8, 2)] as [(Float, Float, Float)] { b.cylinder(x, 0.14, z, r + 0.3, r + 0.3, 0.14, stone, n: 32); b.cylinder(x, 0.2, z, r, r, 0.12, hex(0x3F7F93), n: 32, roof: Skin(.water)) }
        // National library
        b.box(47.6, 0.14, -30, 7, 1.2, 32, dark, Skin(.shop, 1.6, 1.2, seed: 5))
        b.box(47.6, 1.3, -30, 9, 6.2, 36, white, Skin(.punched, 1.5, 1.24, seed: 241), top: hex(0xD7D2C6), under: true)
        for z in stride(from: Float(-47), through: -13, by: 2) { b.box(52.2, 1.3, z, 0.26, 6.2, 0.3, white, Skin(.flood)) }
        b.box(47.6, 7.5, -30, 3, 0.8, 14, stone)
        mass(Rect(43, -48, 52, -12), 7)
        lettering("BIBLIOTECA NACIONAL", 47.6, 7.6, -13, size: 0.075, dark)
        for (x, z) in [(10, -12), (10, -20), (11, -46), (18, -47), (38, -46), (38, -38), (39, -28)] as [(Float, Float)] { if random.chance(0.5) { ipe(x, z) } else { palm(x, z, size: 1.4) } }
        plaza(Rect(9, -17, 42, -9), 60)
        light(23, -14, 15, P3(0.95, 0.95, 1) * 0.9)
        light(38, -24, 12, P3(0.95, 0.95, 1) * 0.7)
        light(47, -10, 9, P3(1, 0.88, 0.7) * 0.6)
    }

    private func theatre() {
        lawn(Rect(8, 64, 36, 105))
        let concrete = hex(0xCFC8BA)
        // Pyramid cut at the top: ribbed glass to the west, walls of cubes on the sides
        let foot = [P3(9.6, 0.14, 101), P3(34.6, 0.14, 95), P3(34.6, 0.14, 74), P3(9.6, 0.14, 68)]
        let peak = [P3(13.4, 11.4, 90), P3(17.6, 11.4, 88.4), P3(17.6, 11.4, 80.6), P3(13.4, 11.4, 79)]
        for i in [0, 2, 3] { b.quad(foot[i], foot[(i + 1) % 4], peak[(i + 1) % 4], peak[i], i == 3 ? glass : concrete * 0.86, Skin(i == 3 ? .glassroof : .concrete)) }
        b.quad(foot[1], foot[2], peak[2], peak[1], hex(0x3A5B74), Skin(.glassroof, 1, 1), uv: [P2(0, 0), P2(16, 0), P2(16, 14), P2(0, 14)], cells: P2(16, 14))
        b.quad(peak[0], peak[1], peak[2], peak[3], stone)
        for k in 0...9 {
            let t = Float(k) / 9
            b.beam(mix(foot[1], foot[2], t), mix(peak[1], peak[2], t) + P3(0, 0.3, 0), 0.6, white, Skin(.flood), end: 0.36)
        }
        for i in [0, 2] {
            let (a, c, e, g) = (foot[i], foot[(i + 1) % 4], peak[(i + 1) % 4], peak[i])
            let n = simd_normalize(simd_cross(c - a, g - a))
            for v in 0..<11 {
                let across = 22 - v
                for u in 0..<across where random.chance(0.95) {
                    let (s, t) = ((Float(u) + 0.5) / Float(across), (Float(v) + 0.5) / 11)
                    let p = mix(mix(a, c, s), mix(g, e, s), t)
                    let wide = simd_length(mix(c - a, e - g, t)) / Float(across)
                    let (w, h, deep) = (wide * random.pick([0.62, 0.8, 0.8]), random.pick([0.55, 0.75, 0.75]) as Float, random.pick([0.7, 1, 1.5]) as Float)
                    b.box(p.x + n.x * 0.2, p.y - h / 2, p.z + n.z * 0.2, w, h, deep, white * random.range(0.94, 1), Skin(.flood), under: true)
                }
            }
        }
        mass(Rect(11, 75, 27, 94), 8)
        for (x, z) in [(33, 67), (28, 66), (22, 65.6), (34, 102), (28, 103), (35, 98)] as [(Float, Float)] { palm(x, z, size: 1.3) }
        for x in stride(from: Float(10), to: 26, by: 3.6) { if random.chance(0.5) { ipe(x, 103.6) } else { tree(x, 103.8, size: 1.1, bloom: 0) } }
        plaza(Rect(26, 98, 35, 104), 12)
        light(34, 84, 12, P3(1, 0.85, 0.6) * 0.7)
        light(20, 100, 12, P3(1, 0.9, 0.7) * 0.8)

        // Conjunto Nacional behind its wall of signs
        pavement(Rect(37, 64, 55.5, 105))
        b.box(46, 0.14, 84, 15, 6.6, 36, hex(0xCDC6B8), Skin(.shop, 1.6, 2.2, seed: 251), top: hex(0xA9A499))
        b.box(46, 6.74, 80, 8, 1.4, 14, stone)
        let ads = [0xE23B2E, 0x2F8FD0, 0xF2C230, 0xEDE9DF, 0x3EA55A, 0xE2632B, 0x8E4BC0, 0x1FB5C4]
        var z: Float = 67
        while z < 100.4 {
            let w = min(random.pick([2.4, 3.4, 4.6]) as Float, 101 - z)
            var y: Float = 1.7
            while y < 6 {
                let h = min(random.pick([1.3, 1.9, 2.6]) as Float, 7 - y)
                b.box(53.65, y, z + w / 2, 0.3, h - 0.14, w - 0.16, hex(random.pick(ads)) * 0.92, Skin(.neon), under: true)
                y += h
            }
            z += w
        }
        for x in stride(from: Float(39.4), to: 52, by: 3) { b.box(x + 1.4, 2, 102.2, 2.7, 4, 0.3, hex(random.pick(ads)) * 0.92, Skin(.neon), under: true) }
        lettering("CONJUNTO NACIONAL", 53.4, 7.1, 84, size: 0.3, hex(0xC8281E), Skin(.neon), yaw: .pi / 2)
        mass(Rect(38.6, 66, 53.6, 102), 7)
        plaza(Rect(38, 102.8, 55, 104.8), 16)
        for z in [70, 82, 94] as [Float] { light(55, z, 9, P3(1, 0.5, 0.7) * 0.7) }
    }

    // MARK: Crossing of the axes

    private func busStation() {
        for r in [Rect(41, 8, 56.4, 52), Rect(67.6, 8, 83, 52)] { pavement(r, Skin(.asphalt), color: hex(0x77767A)) }
        let concrete = hex(0xD8D2C5)
        // Upper deck over the Eixão
        b.box(62, 3.5, 30, 25, 0.7, 43, concrete, Skin(.flood), top: hex(0x86848A), roof: Skin(.asphalt), under: true)
        for x in [50.6, 55.7, 68.3, 73.4] as [Float] { for z in stride(from: Float(10.6), through: 50, by: 5.6) { b.taper(Rect(x - 0.3, z - 0.3, x + 0.3, z + 0.3), Rect(x - 0.6, z - 0.6, x + 0.6, z + 0.6), 0.14, 3.5, concrete) } }
        for (x, z, w, d) in [(49.6, 30, 0.2, 43), (74.4, 30, 0.2, 43), (62, 8.6, 25, 0.2), (62, 51.4, 25, 0.2)] as [(Float, Float, Float, Float)] { b.box(x, 4.2, z, w, 0.5, d, white) }
        for x in [53, 71] as [Float] { b.box(x, 0.14, 30, 3.6, 2.9, 38, hex(0xC9C1B2), Skin(.shop, 1.7, 2.9, seed: 252), top: grey) }
        b.box(62, 4.2, 30, 5, 0.12, 42, stone, top: hex(0xDDD5C4), roof: Skin(.paving))
        for z in stride(from: Float(12), through: 48, by: 6) {
            b.box(62, 4.3, z, 2.6, 0.4, 1.3, stone, top: Paint.grass, roof: Skin(.grass))
            if Int(z) % 12 == 0 { ipe(62, z, y: 4.6, size: 0.8) } else { palm(62, z, y: 4.6, size: 0.8) }
        }
        for x in [52, 56.4, 67.6, 72] as [Float] {
            for z in stride(from: Float(10.4), to: 50, by: 0.86) where random.chance(0.68) { add(.car, Instance(x, 4.21, z, yaw: random.chance(0.5) ? 0 : .pi, tint: hex(random.pick(Traffic.colors)))) }
        }
        for z in stride(from: Float(14), to: 50, by: 8) { add(.stall, Instance(59.9, 4.32, z, tint: hex(random.pick([0xC8352B, 0xEDE9DF, 0x2F6FB5, 0xE8B04A])), scale: 0.8)); add(.stall, Instance(64.1, 4.32, z + 3, tint: hex(random.pick([0xC8352B, 0xEDE9DF, 0x2F6FB5, 0xE8B04A])), scale: 0.8)) }
        // Bays with their buses under thin canopies
        for (x, way) in [(79.4, 0), (44.6, Float.pi)] as [(Float, Float)] {
            for z in stride(from: Float(10), through: 50, by: 1.9) where random.chance(0.84) { add(.bus, Instance(x, 0.16, z, yaw: way + 0.32, tint: hex(random.pick([0x2F9E5A, 0xF2C230, 0x2F6FB5, 0xE2632B, 0x7B4B94])))) }
            let cx = x > 62 ? x - 2.9 : x + 2.9
            for z in stride(from: Float(13), through: 47, by: 11.3) {
                b.box(cx, 2.4, z, 2, 0.18, 9.6, white, Skin(.flood), under: true)
                for dz in [-3.4, 3.4] as [Float] { b.beam(P3(cx, 0.14, z + dz), P3(cx, 2.5, z + dz), 0.24, concrete) }
            }
            b.ribbon([P3(x > 62 ? 74.4 : 49.6, 4.2, 29), P3(x > 62 ? 74.4 + 3.4 : 49.6 - 3.4, 0.3, 29)], 1.6, 0.2, hex(0x5E6466))
        }
        mass(Rect(50, 9, 74, 51), 3)
        plaza(Rect(59.6, 9.6, 64.4, 50.4), 80, y: 4.34)
        plaza(Rect(74.8, 9, 78, 51), 46)
        plaza(Rect(46, 9, 49, 51), 34)
        for z in stride(from: Float(12), to: 52, by: 9) { light(62, z, 9, P3(1, 0.84, 0.56) * 0.75); light(79, z, 8, P3(1, 0.84, 0.56) * 0.7); light(45, z, 8, P3(1, 0.84, 0.56) * 0.6) }

        // Garden with the name of the city
        lawn(Rect(8, 8, 40, 52))
        path([P2(8.6, 30), P2(18, 26), P2(30, 32), P2(39.6, 29)], 2.2)
        path([P2(24, 8.6), P2(20, 18), P2(24, 27), P2(22, 40), P2(26, 51.6)], 1.8)
        b.box(24, 0.1, 44, 29, 0.5, 1.6, hex(0x1F5FA8), Skin(.flood), top: hex(0x2F8A4E))
        lettering("BRASÍLIA", 24, 0.6, 44, size: 0.6, hex(0xFFC928))
        for (x, z) in [(11, 12), (15, 17), (12, 22), (31, 13), (36, 18), (33, 23), (12, 36), (36, 37), (30, 38), (14, 40), (37, 11)] as [(Float, Float)] { if random.chance(0.65) { ipe(x, z, size: 1.5) } else { tree(x, z, size: 1.5, bloom: 0) } }
        plaza(Rect(10, 45, 38, 51), 34)
        light(24, 46, 13, P3(1, 0.9, 0.7) * 0.7)
        light(20, 24, 10, P3(1, 0.85, 0.6) * 0.5)
    }

    private func tvTower() {
        let r = Rect(84, 8, 118, 52)
        lawn(r)
        let c = P2(99, 25)
        b.cylinder(c.x, 0.1, c.y, 10, 10, 0.1, hex(0xCFC7B6), n: 40, roof: Skin(.paving))
        let steel = hex(0xC4C9C8)
        func corner(_ k: Int, _ r: Float, _ y: Float) -> P3 {
            let a = Float(k) / 3 * tau + .pi / 4
            return P3(c.x + cosf(a) * r, y, c.y + sinf(a) * r)
        }
        // Concrete tripod under a triangular gallery
        for k in 0..<3 {
            b.beam(corner(k, 6.8, 0.1), corner(k, 3.2, 5.6), 1.6, stone, Skin(.concrete), end: 1.1)
            b.beam(corner(k, 1, 0.1), corner(k, 5.4, 5.6), 1, stone, Skin(.concrete))
        }
        func deck(_ r: Float, _ y: Float, _ h: Float, _ color: P3, _ skin: Skin) { b.prism((0..<3).reversed().map { let p = corner($0, r, 0); return P2(p.x, p.z) }, y, y + h, color, skin, top: stone) }
        deck(8.4, 5.6, 0.4, white, Skin(.flood))
        deck(7.6, 6, 2, glass, Skin(.curtain, 0.9, 2, seed: 253))
        deck(8.4, 8, 0.4, white, Skin(.flood))
        let n = 17
        func side(_ k: Int) -> Float { mix(3.6, 0.3, powf(Float(k) / Float(n), 0.8)) }
        for k in 0..<n {
            let (y, u) = (8.4 + Float(k) * 1.8, 8.4 + Float(k + 1) * 1.8)
            for i in 0..<3 {
                b.beam(corner(i, side(k), y), corner(i, side(k + 1), u), 0.26, steel, Skin(.flood))
                b.beam(corner(i, side(k), y), corner(i + 1, side(k + 1), u), 0.13, steel, Skin(.flood))
                b.beam(corner(i + 1, side(k), y), corner(i, side(k + 1), u), 0.13, steel, Skin(.flood))
                b.beam(corner(i, side(k + 1), u), corner(i + 1, side(k + 1), u), 0.13, steel, Skin(.flood))
            }
        }
        deck(4.4, 18.6, 1.3, white, Skin(.ribbon, 0.7, 1.3, seed: 254))
        b.beam(P3(c.x, 39, c.y), P3(c.x, 48, c.y), 0.34, hex(0xD2402F), Skin(.flood), end: 0.12)
        for y in [20.4, 39, 48] as [Float] { b.box(c.x, y, c.y, 0.5, 0.5, 0.5, hex(0xFF2A1A), Skin(.beacon)) }
        mass(Rect(94, 20, 104, 30), 9)
        // Fountain
        b.cylinder(109, 0.14, 43, 7.4, 7.4, 0.4, white, n: 40, top: hex(0x3F8FA8), roof: Skin(.water))
        for (count, radius, h) in [(18, 6.2, 1.6), (12, 4, 2.8), (6, 1.8, 4.2), (1, 0, 6.4)] as [(Int, Float, Float)] {
            for k in 0..<count { let a = Float(k) / Float(count) * tau; b.cylinder(109 + cosf(a) * radius, 0.5, 43 + sinf(a) * radius, 0.3, 0.1, h, white, Skin(.jet, 9, 9), n: 6) }
        }
        // Craft fair
        b.slab(Rect(85.4, 35.6, 100, 50.6), 0.16, hex(0xCFC7B6), Skin(.paving))
        for i in 0..<6 { for j in 0..<5 { add(.stall, Instance(86.8 + Float(i) * 2.3, 0.16, 37.2 + Float(j) * 3, yaw: j % 2 == 0 ? 0 : .pi, tint: hex(random.pick([0xEDE9DF, 0x2F6FB5, 0xE8B04A, 0xC8352B, 0x3EA55A])))) } }
        for (x, z) in [(86, 11), (90, 10), (86, 17), (112, 11), (115.6, 15), (114, 22), (116, 29), (108, 10), (87, 29)] as [(Float, Float)] { if random.chance(0.45) { ipe(x, z, size: 1.5) } else { palm(x, z, size: 1.4) } }
        plaza(Rect(85.6, 36, 100, 50.4), 70)
        plaza(Rect(101, 33, 117, 36), 24, still: true)
        light(c.x + 4, c.y + 4, 12, P3(1, 0.85, 0.6) * 0.7)
        light(109, 43, 13, P3(0.5, 0.75, 1) * 1)
        light(92, 43, 11, P3(1, 0.85, 0.55) * 0.8)
    }

    private func garrincha() {
        pavement(Rect(128, 64, 168, 105))
        let c = P2(148, 84.5)
        let concrete = hex(0xE4DFD3)
        func seat(_ i: Int, _ t: Float) -> P3 {
            let a = -Float(i) / 72 * tau
            let (k, s) = (cosf(a), sinf(a))
            let low = P2(copysignf(powf(abs(k), 0.6), k) * 9.2, copysignf(powf(abs(s), 0.6), s) * 6.6)
            let p = c + mix(low, P2(k, s) * 16.4, t)
            return P3(p.x, 0.5 + 6.4 * powf(t, 1.15), p.y)
        }
        b.cylinder(c.x, 0.14, c.y, 12, 12, 0.1, hex(0x4E9440), n: 40, roof: Skin(.pitch))
        pitch(c, y: 0.26, scale: 0.78)
        for j in 0..<9 {
            for i in 0..<72 {
                let (t, u) = (Float(j) / 9, Float(j + 1) / 9)
                b.quad(seat(i, u), seat(i + 1, u), seat(i + 1, t), seat(i, t), hex((i / 6 + j / 4) % 5 == 0 ? 0xD9602E : 0xC22A22), Skin(.seats), uv: [P2(0, 0), P2(3, 0), P2(3, 2), P2(0, 2)])
            }
        }
        // Forest of columns under a flat ring
        for (radius, count) in [(18.6, 60), (17.2, 60)] as [(Float, Int)] {
            for k in 0..<count {
                let a = (Float(k) + (radius > 18 ? 0 : 0.5)) / Float(count) * tau
                b.box(c.x + cosf(a) * radius, 0.14, c.y + sinf(a) * radius, 0.42, 8.6, 0.42, concrete, Skin(.flood))
            }
        }
        b.cylinder(c.x, 0.14, c.y, 16.4, 16.4, 7, hex(0x8F8A80), Skin(.shop, 2, 3.5, seed: 255), n: 48, open: true)
        lathe(c.x, 8.7, c.y, [P2(15.4, 0), P2(19.6, 0)], concrete * 0.7, n: 64)
        lathe(c.x, 8.7, c.y, [P2(19.6, 0), P2(19.6, 1)], white, Skin(.flood), n: 64)
        lathe(c.x, 8.7, c.y, [P2(19.6, 1), P2(15.4, 1.1)], hex(0xEFECE4), Skin(.flood), n: 64)
        lathe(c.x, 8.7, c.y, [P2(15.4, 1.1), P2(11.4, 0.3)], hex(0xD5DADA), n: 64)
        lathe(c.x, 8.7, c.y, [P2(11.4, 0.2), P2(15.4, 0.9)], hex(0x9BA3A4), n: 64)
        for k in 0..<48 { let a = Float(k) / 48 * tau; b.beam(P3(c.x + cosf(a) * 15.4, 9.86, c.y + sinf(a) * 15.4), P3(c.x + cosf(a) * 11.4, 9.1, c.y + sinf(a) * 11.4), 0.16, white) }
        lathe(c.x, 8.9, c.y, [P2(11.5, 0), P2(11.5, 0.34), P2(11.1, 0.34), P2(11.1, 0)], white, Skin(.flood), n: 64)
        mass(Rect(134, 70, 162, 99), 7)
        for q in [P2(130, 66), P2(134, 66), P2(130, 70), P2(166, 66), P2(166, 70), P2(130, 103), P2(130, 99), P2(166, 103), P2(162, 103), P2(166, 99)] { ipe(q.x, q.y, size: 1.4) }
        plaza(Rect(129, 101, 167, 104.6), 50)
        light(148, 84, 16, P3(0.95, 1, 0.9))
        for (x, z) in [(148, 103), (167, 85), (131, 99)] as [(Float, Float)] { light(x, z, 12, P3(1, 0.9, 0.7) * 0.7) }
    }

    // MARK: West end

    private func memorial() {
        lawn(Rect(128, 8, 168, 52))
        let marble = Skin(.flood)
        b.taper(Rect(131, 12, 160, 31), Rect(135.5, 15.5, 155.5, 27.5), 0.14, 5, white, marble, top: hex(0xE6E2D8))
        b.dome(145.5, 5, 21.5, 4.4, 1.2, 4.4, white, marble, n: 28, rows: 5)
        b.box(145.5, 0.14, 30.6, 6, 2.5, 2, white, marble)
        b.box(145.5, 0.14, 31.62, 3, 1.9, 0.1, dark)
        b.box(145.5, 4.1, 21.5, 21.4, 0.3, 13.4, hex(0x8C9A9C), Skin(.glassroof, 1, 0.3), open: true)
        b.slab(Rect(143, 31, 148, 51.6), 0.17, stone, Skin(.paving))
        mirror(Rect(130, 34, 141.4, 50))
        mirror(Rect(149.6, 34, 166, 50))
        mass(Rect(134, 14, 157, 29), 4)
        // The founder waves from a sickle of concrete
        b.box(157, 0.2, 40, 3, 0.4, 3, stone)
        b.at(157, 0.5, 40, yaw: .pi / 5) {
            band([P3(0, 0, 0.85), P3(0, 4, 0.72), P3(0, 8.4, 0.62), P3(-0.5, 10, 0.72), P3(-1.2, 11.5, 0.86), P3(-1.3, 13.2, 1), P3(-0.5, 14.9, 1.05), P3(1, 16.1, 0.95), P3(2.8, 16.5, 0.7), P3(4.6, 16.1, 0.34), P3(5.8, 15.4, 0.04)], 1.2, white, marble)
            plate([(8.2, -0.4, 2.2), (8.7, -0.4, 2.8)], 1.3, white, marble)
            b.beam(P3(1.4, 8.7, 0), P3(1.4, 10.2, 0), 0.46, bronze, end: 0.6)
            b.beam(P3(1.4, 10.1, 0), P3(1.4, 11.5, 0), 0.66, bronze, end: 0.7)
            b.box(1.4, 11.5, 0, 0.42, 0.56, 0.42, bronze)
            b.beam(P3(1.7, 11.3, 0), P3(2.6, 12.6, 0), 0.22, bronze)
            b.beam(P3(1.1, 11.3, 0), P3(0.8, 10.2, 0.2), 0.22, bronze)
        }
        for z in stride(from: Float(12), to: 32, by: 4) { ipe(165, z, size: 1.4) }
        for x in stride(from: Float(130), to: 164, by: 4.2) { tree(x, 9.8, size: 1.3, bloom: 0) }
        plaza(Rect(142.6, 32, 148.6, 51), 26)
        light(157, 42, 11, P3(1, 0.9, 0.7) * 0.9)
        light(145, 33, 12, P3(1, 0.9, 0.7) * 0.8)
        light(135, 42, 9, P3(1, 0.9, 0.7) * 0.5)
    }

    private func crossSquare() {
        lawn(Rect(178, 8, 209, 52))
        for k in 0..<4 { b.cylinder(188, 0.14 + Float(k) * 0.3, 40, 7 - Float(k) * 1.4, 7 - Float(k) * 1.4, 0.3, stone, n: 36, roof: Skin(.paving)) }
        let wood = hex(0x5E3E28)
        b.beam(P3(188, 1.3, 40), P3(188, 11, 40), 0.55, wood)
        b.beam(P3(185.8, 8.4, 42.2), P3(190.2, 8.4, 37.8), 0.5, wood)
        path([P2(179, 51), P2(182, 46), P2(188, 40), P2(196, 33), P2(198, 28)], 1.8)
        plaza(Rect(181, 33, 195, 47), 22)
        // Military cathedral, a tent of concrete
        b.slab(Rect(186, 11, 207, 31), 0.16, hex(0xD5CEBE), Skin(.paving))
        let (left, right, top, back) = (P3(190, 0.16, 27), P3(204, 0.16, 27), P3(197, 12.6, 22), P3(197, 0.16, 11))
        b.tri(right, back, top, white, Skin(.flood))
        b.tri(back, left, top, white, Skin(.flood))
        for (p, q) in [(right, back), (left, back)] { for k in 1..<6 { let t = Float(k) / 6; b.beam(mix(p, q, t), mix(mix(p, q, t), top, 0.98), 0.34, white, Skin(.flood), end: 0.2) } }
        for k in 0..<7 {
            let (s, t) = (Float(k) / 7, Float(k + 1) / 7)
            b.quad(mix(left, right, s), mix(left, right, t), mix(mix(left, right, t), top, 0.97), mix(mix(left, right, s), top, 0.97), hex([0x2E6FB0, 0xE8B04A, 0x58A88C, 0xD96F4E, 0x4F9AC8, 0xE8F2F2, 0x3A86B8][k]) * 0.8, Skin(.flood))
        }
        for p in [left, right, back] { b.beam(p, top + P3(0, 0.6, 0), 0.8, white, Skin(.flood), end: 0.4) }
        b.beam(top, top + P3(0, 3, 0), 0.18, white, Skin(.flood))
        b.beam(top + P3(-0.7, 2.2, 0), top + P3(0.7, 2.2, 0), 0.18, white, Skin(.flood))
        mass(Rect(193, 15, 201, 26), 6)
        for (x, z) in [(181, 11), (184, 18), (181, 25), (206, 38), (203, 44), (207, 49), (198, 49), (180, 31)] as [(Float, Float)] { ipe(x, z, size: 1.6) }
        plaza(Rect(189, 27.6, 206, 31), 16)
        light(188, 41, 11, P3(1, 0.85, 0.6) * 0.7)
        light(197, 29, 11, P3(0.9, 0.95, 1) * 0.7)
    }

    // MARK: Wings

    /// Superquadras on both sides of the Eixão, between W3 and L2.
    private func wing(_ start: Float, _ way: Float, _ reach: Float) {
        func spot(_ off: Float, _ d: Float) -> P2 { P2(spine(d) + off, start + way * d) }
        for (off, width) in [(0, 11), (38, 7), (-38, 7)] as [(Float, Float)] {
            drive(stride(from: Float(0), through: reach, by: 10).map { let p = spot(off, $0); return P3(p.x, 0.06, p.y) }, width, traffic: off == 0 ? 0.15 : 0.12, buses: off != 0)
        }
        let blocks = way < 0 ? 5 : 4
        for k in 0..<blocks {
            let d = 17 + Float(k) * 35
            for side in [-1, 1] as [Float] {
                if way < 0 && k == 0 && side < 0 { continue }
                superquadra(spot(side * 20, d), way * sweep(d), k * 2 + (side > 0 ? 1 : 0) + (way > 0 ? 3 : 0), model: way < 0 && k == 1 && side > 0)
                if !(way < 0 && k == 0 && side > 0) { shops(spot(side * 20, d + 17.5), way * sweep(d + 17.5)) }
            }
        }
        // Green belt outside both avenues
        for d in stride(from: Float(3), to: min(reach, 160), by: 2.6) {
            for off in [-45, -49, 45, 49] as [Float] {
                let p = spot(off + random.range(-2, 2), d)
                if way < 0 && off > 0 && (d < 30 || (d > 112 && d < 150)) { continue }
                if p.x < 13 || !town.closed.contains(where: { $0.grown(-1).contains(p.x, p.y) }) { continue }
                if random.chance(0.16) { ipe(p.x, p.y, y: 0.04) } else if random.chance(0.7) { tree(p.x, p.y, y: 0.04, size: 1.25, bloom: 0) }
            }
            for off in [-6.6, 6.6] as [Float] where random.chance(0.6) { let p = spot(off, d); ipe(p.x, p.y, y: 0.04, size: 0.95) }
        }
        for _ in 0..<560 {
            let (d, x) = (random.range(1, 186), random.range(13, 172))
            let z = start + way * d
            guard abs(x - spine(d)) > 52, z < 164 || x < 133, town.closed.contains(where: { $0.grown(-1).contains(x, z) }) else { continue }
            if way < 0 && (Rect(105, -90, 133, -60).contains(x, z) || simd_distance(P2(x, z), P2(spine(130) + 56, -190)) < 14) { continue }
            if random.chance(0.2) { ipe(x, z, y: 0.04, size: 1.4) } else { tree(x, z, y: 0.04, size: 1.5, bloom: 0) }
        }
    }

    /// Eight slabs of six floors on pilotis in a grove.
    private func superquadra(_ c: P2, _ yaw: Float, _ kind: Int, model: Bool) {
        let plans: [[(Float, Float, Bool)]] = [
            [(-6.4, -11, false), (6.4, -11, false), (-10.8, 1, true), (-3.6, -2, true), (4, 1.6, true), (10.8, -1.4, true), (-6, 11.2, false), (6.4, 11.2, false)],
            [(-10.8, -6.4, true), (-10.8, 6.6, true), (-1.4, -10.8, false), (10.6, -7, true), (0, -3.6, false), (0.4, 3.8, false), (10.6, 6, true), (-0.6, 11.2, false)],
            [(-6.2, -10.8, false), (6.4, -8.6, false), (-6.2, -3.6, false), (6.4, -1.4, false), (-10.6, 6.6, true), (-3, 6.6, true), (4, 7.4, true), (10.8, 7.4, true)],
        ]
        let paints = [0xF1EEE6, 0xE9E3D4, 0xDCE4E2, 0xEDE4CE, 0xE2DCD0]
        let accents = [0x5F8FB4, 0x7FA88C, 0xC9A24A, 0xB56A4A, 0x8BA6B8]
        let plan = plans[model ? 0 : kind % 3]
        var taken: [Rect] = []
        b.at(c.x, 0.04, c.y, yaw: yaw) {
            b.slab(Rect(-12.8, -13.2, 12.8, 13.2), 0.015, hex(0x6A8C42), Skin(.grass))
            b.slab(Rect(-13.2, -7.4, 13.2, -5.6), 0.04, Paint.asphalt, Skin(.asphalt))
            b.slab(Rect(-0.8, -7, 0.8, 9), 0.035, hex(0xCFC4AC), Skin(.paving))
            for (n, (u, v, turned)) in plan.enumerated() {
                let (x, z) = (u * 0.88, v * 0.88)
                let (wide, deep): (Float, Float) = (turned ? 2.6 : 9.8, turned ? 9.8 : 2.6)
                taken.append(Rect(x - wide / 2, z - deep / 2, x + wide / 2, z + deep / 2))
                b.at(x, 0, z, yaw: turned ? .pi / 2 : 0, scale: 0.88) { slabBlock(hex(paints[(n + kind) % 5]), hex(accents[(n * 2 + kind) % 5]), model ? 2 : (n + kind) % 3, UInt8(truncatingIfNeeded: kind * 9 + n)) }
                let p = b.world(x, 0, z)
                mass(Rect(p.x - wide / 2, p.z - deep / 2, p.x + wide / 2, p.z + deep / 2), 4.4)
            }
            if model { gardens() } else {
                b.slab(Rect(1.4, 3, 5.6, 9.4).minus(taken.last!).first ?? Rect(1.4, 3, 2, 4), 0.03, hex(0xC8804E), Skin(.sand))
            }
            // Belt of trees all around
            for k in 0..<13 {
                let t = Float(k) * 2 - 12
                for q in [P2(t, -12.6), P2(t, 12.6), P2(-12.3, t), P2(12.3, t)] where abs(q.y + 6.5) > 1.6 && random.chance(0.88) {
                    let p = b.world(q.x + random.range(-0.4, 0.4), 0, q.y + random.range(-0.4, 0.4))
                    if random.chance(0.14) { ipe(p.x, p.z, y: 0.05, size: 1.1) } else { tree(p.x, p.z, y: 0.05, size: random.range(1.1, 1.5), bloom: 0) }
                }
            }
            for _ in 0..<(model ? 60 : 46) {
                let (x, z) = (random.range(-11, 11), random.range(-11, 11))
                if taken.contains(where: { $0.grown(0.7).contains(x, z) }) || (z > -8 && z < -5) || (model && Rect(-9, -5, 9, 8).contains(x, z) && random.chance(0.7)) { continue }
                let p = b.world(x, 0, z)
                if random.chance(0.12) { ipe(p.x, p.z, y: 0.05, size: 1.1) } else { tree(p.x, p.z, y: 0.05, size: random.range(0.95, 1.35), bloom: 0.03) }
            }
        }
        plaza(Rect(c.x - 9, c.y - 5, c.x + 9, c.y + 9), model ? 26 : 9, y: 0.08)
        for q in [P2(-6, -6), P2(7, -6), P2(0, 6)] { light(c.x + q.x, c.y + q.y, 7.5, P3(1, 0.78, 0.46) * 0.6) }
    }

    private func slabBlock(_ color: P3, _ accent: P3, _ face: Int, _ seed: UInt8) {
        for x in [-4.8, -2.4, 0, 2.4, 4.8] as [Float] { for z in [-0.95, 0.95] as [Float] { b.box(x, 0, z, 0.26, 1.1, 0.26, stone) } }
        b.box(1.2, 0, 0, 1.8, 1.1, 1.4, accent * 0.9)
        let front = [Skin(.ribbon, 0.95, 0.64, seed: seed), Skin(.balcony, 1.35, 0.64, seed: seed), Skin(.brise, 0.8, 0.64, seed: seed)][face]
        b.box(0, 1.1, 0, 11, 3.9, 2.7, color, Skin(.concrete), front: front, top: hex(0xC4BFB3), under: true)
        for x in [-5.5, 5.5] as [Float] { b.box(x, 1.05, 0, 0.24, 4.2, 3, white) }
        b.box(0, 5, 0, 11.2, 0.2, 3, white, under: true)
        b.box(0, 1.05, 0, 11.2, 0.16, 3, white, under: true)
        for x in [-2.7, 2.9] as [Float] {
            b.box(x, 1.1, 1.42, 1.1, 4, 0.2, accent)
            b.box(x, 5.2, 0, 1.7, 0.55, 1.4, stone)
        }
    }

    /// Pond with water lilies and the mushrooms of the model superquadra.
    private func gardens() {
        b.cap(City.oval(P2(0.2, 6.6), 2.1, 1.7, square: 1, n: 24), 0.06, hex(0x3F7F93), Skin(.water))
        for (x, z) in [(-0.6, 6), (0.8, 7.2), (1.1, 6.1)] as [(Float, Float)] { b.cylinder(x, 0.06, z, 0.3, 0.3, 0.03, hex(0x5E9A48), n: 8) }
        for (x, z, h) in [(-7.6, 4, 1), (-6.4, 5, 0.7), (-7.2, 6, 1.2)] as [(Float, Float, Float)] {
            b.cylinder(x, 0, z, 0.12, 0.12, h, white, n: 8)
            b.dome(x, h, z, 0.75, 0.4, 0.75, hex(0xE9E4D8), n: 14, rows: 4)
        }
        // Kindergarten behind a tiled wall
        b.box(0.4, 0, 1.6, 4.6, 1.2, 3, white, Skin(.punched, 1, 1.2, seed: 9), top: hex(0xB9B4A8))
        for k in 0..<12 { b.box(-1.7 + Float(k) * 0.4, 0.05, 3.2, 0.38, 1.05, 0.06, hex([0x2F6FB5, 0xEDE9DF, 0x7FB2D8][k % 3])) }
    }

    /// Row of small shops with awnings between two superquadras.
    private func shops(_ c: P2, _ yaw: Float) {
        b.at(c.x, 0.04, c.y, yaw: yaw) {
            b.slab(Rect(-13, -4, 13, 4), 0.02, hex(0xBDB5A5), Skin(.paving))
            b.slab(Rect(-13.4, -1.1, 13.4, 1.1), 0.045, Paint.asphalt, Skin(.asphalt))
            for s in [-1, 1] as [Float] {
                for k in 0..<4 {
                    let x = -9.3 + Float(k) * 6.2
                    b.box(x, 0, s * 2.9, 5.4, 1.9, 2, white * random.range(0.9, 1), Skin(.shop, 1.1, 1.9, seed: random.byte()), top: hex(0xB9B4A8))
                    b.box(x, 1.3, s * 1.7, 5.4, 0.12, 0.7, hex(random.pick([0xC8352B, 0x2F6FB5, 0xE8B04A, 0x3E8F5A, 0xEDE9DF, 0xE2632B])), under: true)
                    let p = b.world(x + 1, 0, s * 0.8)
                    if random.chance(0.7) { add(.car, Instance(p.x, 0.1, p.z, yaw: yaw + (s > 0 ? 0 : .pi), tint: hex(random.pick(Traffic.colors)))) }
                }
            }
        }
        plaza(Rect(c.x - 11, c.y - 2, c.x + 11, c.y + 2), 12, y: 0.1)
        for x in [-8, 0, 8] as [Float] { light(c.x + x, c.y, 6.5, P3(1, 0.82, 0.55) * 0.75) }
    }

    /// Banking sector beside the Eixão.
    private func banks() {
        pavement(Rect(29.5, -96, 54, -61))
        // Central Bank: black glass between concrete pillars
        b.box(37, 0.14, -84, 10.4, 20, 10.4, hex(0x1D262A), Skin(.curtain, 0.8, 0.9, seed: 61), top: dark)
        for q in [P2(-1, -1), P2(1, -1), P2(1, 1), P2(-1, 1)] { b.box(37 + q.x * 4.7, 0.14, -84 + q.y * 4.7, 2.1, 22, 2.1, hex(0xD5CEBF), Skin(.concrete)) }
        b.box(37, 20.14, -84, 7.4, 1.2, 7.4, grey)
        b.box(37, 0.14, -84, 14, 1.6, 14, stone, Skin(.curtain, 1.1, 1.6, seed: 62), top: hex(0xC9C2B4))
        mass(Rect(31, -90, 43, -78), 19)
        // Caixa: curved front, and three white slabs side by side
        b.prism(City.oval(P2(48.4, -69), 4.4, 6, square: 0.8, n: 32), 0.14, 15, hex(0xC9D3D6), Skin(.ribbon, 0.8, 0.75, seed: 63), top: hex(0xA9A499), rounded: true)
        b.box(48.4, 15, -69, 3, 0.9, 5, hex(0x2F6FB5))
        mass(Rect(44.5, -74, 52, -64), 14)
        for k in 0..<3 {
            let h = 10 + Float(k) * 2.4
            b.box(32.4 + Float(k) * 3.8, 0.14, -68.6, 2.9, h, 10, hex(0xE8E4DA), Skin(.fins, 0.7, 0.7, seed: 64), front: Skin(.concrete), top: hex(0xB9B4A8))
            b.box(32.4 + Float(k) * 3.8, h + 0.14, -68.6, 1.5, 0.6, 3, hex(0xF2C230))
        }
        mass(Rect(31, -73, 42, -64), 11)
        for z in stride(from: Float(-94), to: -62, by: 4) { tree(52.8, z, size: 1.1, bloom: 0.3) }
        plaza(Rect(43.4, -90, 52, -77), 22)
        light(46, -80, 11, P3(1, 0.85, 0.6) * 0.7)
        light(40, -62, 9, P3(1, 0.85, 0.6) * 0.6)
    }

    /// Little church under a sagging triangle of concrete.
    private func fatima() {
        let d: Float = 34.5
        let c = P2(spine(d) + 20, -60 - d)
        b.at(c.x, 0.05, c.y, yaw: -sweep(d)) {
            b.slab(Rect(-13, -4.2, 13, 4.2), 0.02, hex(0xD9D2C2), Skin(.paving))
            let tiles = [0x2A5CA8, 0x3A74C0]
            for i in 0..<30 {
                let (a, e) = (Float(i) / 30 * 5.1 + 3.33, Float(i + 1) / 30 * 5.1 + 3.33)
                for j in 0..<5 {
                    let (y, u) = (Float(j) * 0.56, Float(j + 1) * 0.56)
                    let (p, q) = (P2(cosf(e) * 2.5, sinf(e) * 2.5 - 0.6), P2(cosf(a) * 2.5, sinf(a) * 2.5 - 0.6))
                    b.quad(P3(p.x, y, p.y), P3(q.x, y, q.y), P3(q.x, u, q.y), P3(p.x, u, p.y), hex(tiles[(i + j) % 2]))
                    // Dove and star in turns
                    let (m, k) = (mix(p, q, 0.5) * 1.02 + P2(0, 0.012), (i + j) % 2 == 0)
                    let side = (q - p) * (k ? 0.36 : 0.2)
                    b.quad(P3(m.x - side.x, y + 0.24, m.y - side.y), P3(m.x, y + 0.08, m.y), P3(m.x + side.x, y + 0.24, m.y + side.y), P3(m.x, y + (k ? 0.36 : 0.46), m.y), white)
                }
            }
            b.cylinder(0, 2.78, -0.6, 2.5, 2.5, 0.06, white, n: 24)
            let tips = [P3(0, 4.7, 5.2), P3(5.4, 5.3, -3.6), P3(-5.4, 5.3, -3.6)]
            func roof(_ i: Int, _ j: Int, _ drop: Float) -> P3 {
                let (u, v) = (Float(i) / 8, Float(j) / 8)
                let w = 1 - u - v
                let sag = 2.2 * (1 - (u * u + v * v + w * w)) * 1.05
                return tips[0] * w + tips[1] * u + tips[2] * v - P3(0, sag + drop, 0)
            }
            for i in 0..<8 {
                for j in 0..<(8 - i) {
                    b.tri(roof(i, j, 0), roof(i + 1, j, 0), roof(i, j + 1, 0), white, Skin(.flood))
                    b.tri(roof(i, j, 0.24), roof(i, j + 1, 0.24), roof(i + 1, j, 0.24), stone)
                    if i + j < 7 {
                        b.tri(roof(i + 1, j, 0), roof(i + 1, j + 1, 0), roof(i, j + 1, 0), white, Skin(.flood))
                        b.tri(roof(i + 1, j, 0.24), roof(i, j + 1, 0.24), roof(i + 1, j + 1, 0.24), stone)
                    }
                }
                for (p, q, r, s) in [(roof(i, 0, 0.24), roof(i + 1, 0, 0.24), roof(i + 1, 0, 0), roof(i, 0, 0)), (roof(0, i + 1, 0.24), roof(0, i, 0.24), roof(0, i, 0), roof(0, i + 1, 0)), (roof(8 - i, i, 0.24), roof(7 - i, i + 1, 0.24), roof(7 - i, i + 1, 0), roof(8 - i, i, 0))] { b.quad(p, q, r, s, white, Skin(.flood)) }
            }
            for (k, tip) in tips.enumerated() {
                let foot = P3(tip.x * 0.94, 0, tip.z * 0.94)
                b.beam(foot, P3(foot.x, tip.y - 0.1, foot.z), k == 0 ? 0.5 : 0.7, white, Skin(.flood), end: 0.3)
            }
            b.beam(P3(0, 4.6, 5), P3(0, 6.2, 5), 0.1, white)
            b.beam(P3(-0.4, 5.7, 5), P3(0.4, 5.7, 5), 0.1, white)
            b.quad(P3(-0.9, 0.05, 1.86), P3(0.9, 0.05, 1.86), P3(0.9, 2.3, 1.86), P3(-0.9, 2.3, 1.86), hex(0x6A4630))
            for (x, z) in [(-10.6, 1.4), (-8, -2.6), (8.4, 1.6), (11, -2)] as [(Float, Float)] { let p = b.world(x, 0, z); ipe(p.x, p.z, y: 0.06, size: 1.3) }
        }
        mass(Rect(c.x - 3, c.y - 3, c.x + 3, c.y + 3), 3)
        plaza(Rect(c.x - 9, c.y + 1.6, c.x + 9, c.y + 4), 14, y: 0.08)
        light(c.x, c.y + 2, 9, P3(0.85, 0.92, 1) * 0.8)
    }

    private func domBosco() {
        pavement(Rect(107, -88, 131, -62), color: stone)
        let concrete = hex(0xD8D2C4)
        let blues = [0x14265E, 0x1A3474, 0x1F428C, 0x2550A0, 0x2C60B4, 0x336FC2, 0x3B7ECC, 0x468DD4, 0x549BDA, 0x5B49A6, 0x7550B4, 0x2A3A90]
        b.at(119, 0.14, -75) {
            b.box(0, 0, 0, 14.6, 8.6, 14.6, hex(0x1F428C), top: hex(0xCFCABD))
            for k in 0..<4 {
                b.at(0, 0, 0, yaw: Float(k) * .pi / 2) {
                    for i in 0..<20 {
                        for j in 0..<7 {
                            let x = -7.2 + Float(i) * 0.72
                            // Darker towards the corners, as the light inside
                            let near = min(i, 19 - i)
                            b.quad(P3(x, Float(j) * 1.16, 7.36), P3(x + 0.72, Float(j) * 1.16, 7.36), P3(x + 0.72, Float(j + 1) * 1.16, 7.36), P3(x, Float(j + 1) * 1.16, 7.36), hex(blues[near < 3 ? random.pick([9, 10, 11, 0]) : min(8, random.int(0, 4) + near / 2)]), Skin(.flood))
                        }
                    }
                    b.at(0, 0, 7.5) { arches(10, 1.48, 8.6, 7.1, 0.3, 0.5, concrete, rise: 1.7) }
                    b.box(0, 0, 7.6, 2.6, 2.8, 0.5, hex(0x6B4A2E))
                }
            }
            b.box(0, 8.6, 0, 15.6, 0.4, 15.6, concrete, top: hex(0xC9C4B6), under: true)
            b.box(0, 9, 0, 9, 0.3, 9, hex(0xBDB8AB))
        }
        b.beam(P3(128.6, 0.14, -65), P3(128.6, 9, -65), 0.3, white, Skin(.flood))
        b.beam(P3(127.4, 7.4, -65), P3(129.8, 7.4, -65), 0.3, white, Skin(.flood))
        mass(Rect(111, -83, 127, -67), 8)
        for x in stride(from: Float(109), to: 127, by: 4) { palm(x, -63.4, size: 1.2) }
        for z in stride(from: Float(-86), to: -68, by: 4.4) { tree(129.4, z, size: 1.2, bloom: 0.3) }
        plaza(Rect(108, -66.6, 127, -62.8), 20)
        light(119, -65, 12, P3(0.35, 0.5, 1) * 1.1)
        light(129, -75, 11, P3(0.35, 0.5, 1) * 1)
    }

    /// Seven-sided pyramid with a crystal on top.
    private func goodwill() {
        let c = P2(spine(130) + 56, -190)
        b.cylinder(c.x, 0.04, c.y, 11, 11, 0.1, hex(0xD5CEBE), n: 28, roof: Skin(.paving))
        b.cylinder(c.x, 0.1, c.y, 8.6, 0.5, 9.6, white, Skin(.flood), n: 7, faceted: true)
        for k in 0..<7 { let a = Float(k) / 7 * tau; b.beam(P3(c.x + cosf(a) * 8.7, 0.1, c.y + sinf(a) * 8.7), P3(c.x + cosf(a) * 0.5, 9.8, c.y + sinf(a) * 0.5), 0.34, stone) }
        b.cylinder(c.x, 9.7, c.y, 0.55, 0.02, 1.2, hex(0xBFE6F2), Skin(.neon), n: 6, faceted: true)
        mass(Rect(c.x - 5, c.y - 5, c.x + 5, c.y + 5), 5)
        for k in 0..<10 { let a = Float(k) / 10 * tau; ipe(c.x + cosf(a) * 12.4, c.y + sinf(a) * 12.4, y: 0.05) }
        light(c.x + 6, c.y + 6, 11, P3(0.9, 0.95, 1) * 0.8)
    }

    // MARK: Parks

    private func cityPark() {
        let r = Rect(134, -150, 209, -60)
        lawn(r)
        func shore(_ grow: Float) -> [P2] {
            (0..<56).map { i in
                let a = -Float(i) / 56 * tau
                let k = 1 + 0.18 * sinf(a * 2 + 0.5) + 0.1 * sinf(a * 3 + 2)
                return P2(166 + cosf(a) * (17 * k + grow), -104 + sinf(a) * (10.5 * k + grow))
            }
        }
        b.cap(shore(1.1), 0.16, hex(0xD8C79C), Skin(.sand))
        b.cap(shore(0), 0.18, hex(0x3F7F92), Skin(.water))
        sailing([P2(156, -106), P2(164, -110), P2(174, -106), P2(172, -100), P2(162, -99), P2(156, -104)], 0.18, .sail, speed: 0.4, every: 20, colors: [0xF2C230, 0xE2632B, 0xF4F1E8])
        // Track around the park
        let track = City.oval(P2(171.5, -105), 34, 41.5, square: 0.74, n: 64)
        b.ribbon((track + [track[0]]).map { P3($0.x, 0.165, $0.y) }, 2, 0, hex(0xB2432F))
        for k in stride(from: 0, to: 64, by: 4) {
            let (p, q) = (track[k], track[(k + 4) % 64])
            walks.append((P3(p.x, 0.18, p.y), P3(q.x, 0.18, q.y)))
            light(p.x, p.y, 6.5, P3(1, 0.8, 0.5) * 0.45)
        }
        path([P2(138, -88), P2(150, -86), P2(166, -88), P2(184, -84), P2(204, -88)], 1.6)
        path([P2(186, -146), P2(188, -128), P2(190, -106), P2(184, -84), P2(186, -65)], 1.6)
        // Rocket of the playground
        let rocket = P2(150, -76)
        b.cylinder(rocket.x, 0.14, rocket.y, 6.4, 6.4, 0.06, hex(0xE2C893), n: 28, roof: Skin(.sand))
        lathe(rocket.x, 2, rocket.y, [P2(0.9, 0), P2(1.35, 1.4), P2(1.45, 4), P2(1.3, 6)], white, Skin(.flood), n: 18)
        lathe(rocket.x, 2, rocket.y, [P2(1.3, 6), P2(0.95, 7.6), P2(0.01, 9.4)], hex(0xD0342A), Skin(.flood), n: 18)
        for y in [4, 6.4] as [Float] { b.cylinder(rocket.x, y, rocket.y, 1.52, 1.52, 0.5, hex(0x2F6FB5), n: 18) }
        for k in 0..<4 { b.at(rocket.x, 0.14, rocket.y, yaw: Float(k) * .pi / 2 + 0.4) { plate([(0, 2.1, 2.5), (1.8, 1.1, 2.1), (4.2, 1.1, 1.3)], 0.24, hex(0xD0342A)) } }
        for (yaw, tint) in [(0.9, 0xF2C230), (-2, 0x3EA55A)] as [(Float, Int)] { b.at(rocket.x, 0.14, rocket.y, yaw: yaw) { b.ribbon([P3(1.3, 3.4, 0), P3(3, 1.8, 0), P3(5, 0.3, 0)], 0.9, 0.2, hex(tint)) } }
        plaza(Rect(145, -81, 155, -71), 20)
        // Funfair
        let wheel = P2(198, -76)
        for s in [-0.8, 0.8] as [Float] { for e in [-3, 3] as [Float] { b.beam(P3(wheel.x + e, 0.14, wheel.y + s * 1.6), P3(wheel.x, 8, wheel.y + s), 0.26, white) } }
        for k in 0..<16 {
            let (a, e) = (Float(k) / 16 * tau, Float(k + 1) / 16 * tau)
            for s in [-0.6, 0.6] as [Float] {
                b.beam(P3(wheel.x + cosf(a) * 6.8, 8 + sinf(a) * 6.8, wheel.y + s), P3(wheel.x + cosf(e) * 6.8, 8 + sinf(e) * 6.8, wheel.y + s), 0.2, hex(0xF2C230), Skin(.flood))
                if k % 2 == 0 { b.beam(P3(wheel.x, 8, wheel.y + s), P3(wheel.x + cosf(a) * 6.8, 8 + sinf(a) * 6.8, wheel.y + s), 0.12, white) }
            }
            if k % 2 == 0 { b.box(wheel.x + cosf(a) * 6.8, 7.1 + sinf(a) * 6.8, wheel.y, 1, 0.9, 1, hex([0xE23B2E, 0x2F8FD0, 0x3EA55A, 0xE2632B][k / 2 % 4]), Skin(.flood), under: true) }
        }
        b.cylinder(187, 0.14, -71, 3, 3, 0.4, hex(0xE8B04A), n: 20)
        b.cylinder(187, 2.6, -71, 3.4, 0.1, 1.6, hex(0xD0342A), Skin(.stripe), n: 16)
        for k in 0..<8 { let a = Float(k) / 8 * tau; b.beam(P3(187 + cosf(a) * 2.6, 0.5, -71 + sinf(a) * 2.6), P3(187 + cosf(a) * 2.6, 2.7, -71 + sinf(a) * 2.6), 0.14, white) }
        plaza(Rect(184, -82, 206, -66), 34)
        // Courts and barbecue shelters
        for k in 0..<3 {
            let x = 141 + Float(k) * 9
            b.slab(Rect(x, -142, x + 7.6, -130), 0.17, hex([0xC65A3A, 0x2F6F9E, 0xE2C893][k]))
            b.slab(Rect(x + 0.4, -136.1, x + 7.2, -135.9), 0.185, white)
        }
        for (x, z) in [(176, -140), (184, -136), (196, -140), (202, -130), (200, -118), (140, -118), (143, -110)] as [(Float, Float)] { b.gable(x, 1.6, z, 3.6, 1, 3, hex(0xA8654C), Skin(.tile), hip: 1); for q in [P2(-1.4, -1.1), P2(1.4, -1.1), P2(1.4, 1.1), P2(-1.4, 1.1)] { b.beam(P3(x + q.x, 0.14, z + q.y), P3(x + q.x, 1.7, z + q.y), 0.14, hex(0x8A7458)) } }
        for _ in 0..<150 {
            let (x, z) = (random.range(136, 207), random.range(-148, -62))
            if simd_length((P2(x, z) - P2(166, -104)) / P2(25, 17)) < 1 || simd_distance(P2(x, z), rocket) < 9 || Rect(182, -86, 207, -64).contains(x, z) || Rect(139, -144, 170, -128).contains(x, z) { continue }
            if track.contains(where: { simd_distance($0, P2(x, z)) < 2.4 }) { continue }
            if random.chance(0.2) { ipe(x, z, size: 1.5) } else if x < 160 && z < -110 || x > 192 { add(.tallTree, Instance(x, 0.14, z, yaw: random.range(0, tau), tint: hex(random.pick([0x35603A, 0x3F6B38, 0x2F5634])), scale: random.range(1.5, 2.1))) } else { tree(x, z, size: 1.4, bloom: 0) }
        }
        for _ in 0..<8 { add(.kite, Instance(random.range(140, 200), random.range(8, 14), random.range(-130, -70), tint: hex(random.pick([0xE23B2E, 0xF2C230, 0x2F8FD0, 0x3EA55A, 0xEDE9DF])), extra: P4(random.range(0, 9), 0, 0, 0))) }
        plaza(Rect(140, -128, 200, -122), 30)
        light(198, -74, 12, P3(1, 0.6, 0.8) * 0.9)
        light(150, -74, 10, P3(1, 0.85, 0.6) * 0.8)
    }

    private func alvorada() {
        let r = Rect(-148, 115, -101, 155)
        lawn(r, hex(0x86A652))
        mirror(Rect(-118.6, 121.4, -111.6, 143.4))
        b.at(-126, 0.14, 132.4, yaw: .pi / 2) {
            b.box(0, 0, 0, 29.6, 0.5, 11.6, white, Skin(.flood))
            b.box(0, 0.5, 0, 26, 3.6, 7.6, hex(0x4E6E74), Skin(.curtain, 1.2, 3.6, seed: 233))
            b.box(0, 4.1, 0, 29.6, 0.5, 11, white, Skin(.flood), top: hex(0xE2DED2), under: true)
            // Columns that meet in reversed arches, apart from those of the entrance
            for k in 0..<11 where k != 5 {
                for s in [-1, 1] as [Float] {
                    b.at(-13 + Float(k) * 2.6, 0.5, s * 5.5) {
                        plate([(-0.5, -0.12, 0.12), (-0.2, -0.5, 0.5), (0.2, -1.3, 1.3), (0.5, -0.84, 0.84), (1, -0.5, 0.5), (1.8, -0.26, 0.26), (3.7, -0.07, 0.07)], 0.3, white, Skin(.flood))
                    }
                }
            }
            // Chapel rolled up like a shell
            func turn(_ i: Int) -> P3 {
                let t = Float(i) / 28
                let (a, k) = (t * tau - 2.6, 2.5 - 0.5 * t)
                return P3(-18.6 + cosf(a) * k, 1.7 + 3.2 * powf(1 - t, 1.6), sinf(a) * k * 1.15)
            }
            for i in 0..<28 {
                let (p, q) = (turn(i), turn(i + 1))
                b.quad(P3(q.x, 0, q.z), P3(p.x, 0, p.z), p, q, white, Skin(.flood))
                b.tri(P3(-18.6, 2.5, 0), q, p, white * 0.94)
            }
            let (tall, low) = (turn(0), turn(28))
            for (p, q) in [(tall, P3(-18.6, 2.5, 0)), (P3(-18.6, 2.5, 0), tall)] { b.quad(P3(p.x, 1.6, p.z), P3(q.x, 1.6, q.z), q, p, stone) }
            for (p, q) in [(tall, low), (low, tall)] { b.quad(P3(p.x, 0, p.z), P3(q.x, 0, q.z), q, p, white) }
            b.beam(P3(tall.x, 4.6, tall.z), P3(tall.x, 7, tall.z), 0.12, dark)
            b.beam(P3(tall.x - 0.45, 6.3, tall.z), P3(tall.x + 0.45, 6.3, tall.z), 0.12, dark)
            b.box(-15.4, 0, 0, 2.4, 0.5, 2.4, white)
            // Two bronze sisters on the water
            for x in [-0.7, 0.7] as [Float] { b.box(x, 0.2, 10.6, 0.7, 0.5, 0.5, bronze); b.box(x * 1.2, 0.7, 10.6, 0.34, 0.7, 0.34, bronze); b.dome(x * 1.2, 1.4, 10.6, 0.2, 0.34, 0.2, bronze, n: 8, rows: 3) }
        }
        mass(Rect(-132, 118, -120, 147), 4)
        mast(-106, 119, 8, 2.8)
        // Rheas on the lawn
        for (x, z) in [(-106, 130), (-104.6, 133), (-107, 138), (-104, 142), (-108.6, 149), (-105, 150.6), (-114, 151), (-110, 118.6)] as [(Float, Float)] {
            b.at(x, 0.14, z, yaw: random.range(0, tau)) {
                for s in [-0.08, 0.08] as [Float] { b.beam(P3(0, 0, s), P3(0, 0.5, s), 0.05, hex(0x9A8F80)) }
                for flip in [1, -1] as [Float] { b.dome(0, 0.66, 0, 0.42, 0.24 * flip, 0.26, hex(0x6E665C), n: 10, rows: 3) }
                b.beam(P3(0.32, 0.72, 0), P3(0.5, 1.3, 0), 0.07, hex(0x8A8174))
                b.box(0.56, 1.26, 0, 0.2, 0.09, 0.08, hex(0x8A8174))
            }
        }
        b.slab(Rect(-141.4, 127, -135.6, 143), 0.2, stone, Skin(.paving))
        b.slab(Rect(-140.6, 128, -136.4, 142), 0.23, hex(0x45B4CE), Skin(.pool))
        for z in stride(from: Float(117), to: 155, by: 4) { palm(-145.6, z, size: 1.5); if Int(z) % 3 != 0 { tree(-102.4, z, size: 1.3, bloom: 0.15) } }
        for x in stride(from: Float(-142), to: -104, by: 5) { if abs(x + 125) > 6 { ipe(x, 153.4, size: 1.3) }; if x < -134 || x > -118 { tree(x, 116.8, size: 1.3, bloom: 0) } }
        light(-114, 135, 15, P3(1, 0.92, 0.75) * 0.8)
        light(-120, 124, 9, P3(1, 0.92, 0.75) * 0.7)
        light(-120, 146, 9, P3(1, 0.92, 0.75) * 0.7)
    }

    private func university() {
        let r = Rect(-91, 115, -2, 155)
        lawn(r)
        // Two bent bars of ribbed concrete with a garden between them
        let line = (0...44).map { k -> P2 in let x = -88 + Float(k) * 1.9; return P2(x, 121.5 + 9 * powf((x + 46) / 42, 2)) }
        let concrete = hex(0xCFC8B9)
        for off in [0, 10.6] as [Float] {
            let (near, far) = (City.beside(line, off), City.beside(line, off + 6.6))
            b.prism(far + Array(near.reversed()), 0.14, 3.5, concrete, Skin(.brise, 0.95, 1.65, seed: 234), top: hex(0xB9B2A4))
            for (p, q) in zip(near, far) { let d = simd_normalize(q - p) * 0.4; b.beam(P3(p.x - d.x, 3.7, p.y - d.y), P3(q.x + d.x, 3.7, q.y + d.y), 0.36, white) }
            for k in stride(from: 0, to: 44, by: 2) { let p = mix(near[k], far[k + 1], 0.5); mass(Rect(p.x - 2, p.y - 3, p.x + 2, p.y + 3), 3.4) }
        }
        let middle = City.beside(line, 8.6)
        promenade(line, 7.6, 9.6, y: 0.18, people: 2)
        for k in stride(from: 1, to: 44, by: 2) { palm(middle[k].x, middle[k].y, size: 1) }
        // Round memorial like a hut, library and rectory
        let hut = P2(-46, 146.5)
        b.cylinder(hut.x, 0.14, hut.y, 7.4, 7.4, 0.1, hex(0x3F7F93), n: 36, roof: Skin(.water))
        b.cylinder(hut.x, 0.2, hut.y, 4.8, 4.8, 1.7, glass, Skin(.curtain, 1, 1.7, seed: 235), n: 32)
        lathe(hut.x, 1.7, hut.y, [P2(6.4, 0), P2(5, 1), P2(2.6, 1.9), P2(1.2, 2.5), P2(0.01, 2.6)], hex(0xDDE0DE), Skin(.shed), n: 32)
        mass(Rect(hut.x - 5, hut.y - 5, hut.x + 5, hut.y + 5), 3)
        b.box(-15, 0.14, 147.6, 17, 4.4, 9, concrete, Skin(.fins, 0.8, 1.4, seed: 236), top: grey)
        b.box(-15, 4.5, 147.6, 18, 0.4, 10, white, under: true)
        b.box(-76, 0.14, 149, 13, 3.4, 7, concrete, Skin(.brise, 0.9, 1.1, seed: 237), top: grey)
        mass(Rect(-24, 143, -6, 152), 4.6)
        mass(Rect(-82, 145, -70, 152), 3.4)
        lettering("UnB", -61, 0.2, 150, size: 0.6, hex(0x2F7FD0))
        grove(r.grown(-1.5), 0.036, size: 1.3, bloom: 0) { x, z in
            let k = 121.5 + 9 * powf((x + 46) / 42, 2)
            return (z < k - 2 || z > k + 19.4) && simd_distance(P2(x, z), hut) > 9 && !Rect(-26, 141, -4, 154).contains(x, z) && !Rect(-84, 144, -54, 154).contains(x, z)
        }
        for _ in 0..<26 { let (x, z) = (random.range(-90, -3), random.range(116, 154)); let k = 121.5 + 9 * powf((x + 46) / 42, 2); if z > k + 19.4 && simd_distance(P2(x, z), hut) > 9 && !Rect(-26, 141, -4, 154).contains(x, z) && !Rect(-84, 144, -54, 154).contains(x, z) { ipe(x, z) } }
        plaza(Rect(-68, 141, -56, 149), 24, still: true)
        for k in stride(from: 3, to: 44, by: 8) { light(middle[k].x, middle[k].y, 8, P3(1, 0.85, 0.6) * 0.7) }
        light(hut.x, hut.y, 10, P3(1, 0.85, 0.6) * 0.6)
    }

    // MARK: Savanna

    /// Swimming holes of the national park.
    private func springs() {
        let r = Rect(134, 115, 209, 155)
        b.box(r.cx, 0, r.cz, r.w, 0.12, r.d, hex(0x9E8A60), top: hex(0xA79A55), roof: Skin(.grass))
        for (p, x, z) in [(Rect(150, 128, 172, 136), 0, 0), (Rect(180, 136, 198, 144), 0, 0)] as [(Rect, Float, Float)] {
            b.box(p.cx + x, 0.1, p.cz + z, p.w + 2.6, 0.14, p.d + 2.6, hex(0xC9B48C), Skin(.concrete), roof: Skin(.paving))
            b.slab(p, 0.27, hex(0x4FB0A8), Skin(.pool))
            for k in 0..<14 { let t = Float(k) / 14 * tau; b.dome(p.cx + cosf(t) * (p.w / 2 + 1.6), 0.1, p.cz + sinf(t) * (p.d / 2 + 1.7), random.range(0.4, 0.8), random.range(0.3, 0.6), 0.5, hex(0x8C7F70), n: 7, rows: 3) }
            plaza(p.grown(1), 16, y: 0.24)
            light(p.cx, p.cz, 10, P3(0.5, 0.95, 0.9) * 0.6)
        }
        path([P2(135, 122), P2(146, 124), P2(161, 124), P2(176, 131), P2(189, 132), P2(208, 126)], 1.5, y: 0.14, earth, Skin(.sand))
        path([P2(176, 131), P2(172, 142), P2(160, 146), P2(140, 152)], 1.3, y: 0.14, earth, Skin(.sand))
        savanna(r.grown(-1.5), 110) { x, z in !Rect(146, 121, 201, 147).contains(x, z) || random.chance(0.12) && !Rect(147, 125, 175, 139).contains(x, z) && !Rect(177, 133, 201, 147).contains(x, z) }
        for k in 0..<7 { add(.capybara, Instance(176 + Float(k % 4) * 0.9, 0.14, 147.6 + Float(k / 4), yaw: random.range(0, tau), scale: random.range(0.8, 1.15))) }
    }

    /// Twisted trees, termite mounds and tufts on red earth.
    private func savanna(_ r: Rect, _ count: Int, _ keep: (Float, Float) -> Bool = { _, _ in true }) {
        for _ in 0..<count {
            let (x, z) = (random.range(r.x0, r.x1), random.range(r.z0, r.z1))
            guard keep(x, z) else { continue }
            let kind = random.unit()
            if kind < 0.62 { scrub(x, z) } else if kind < 0.72 { ipe(x, z, y: 0.05, size: 1.1) } else if kind < 0.9 { b.dome(x, 0.03, z, random.range(0.3, 0.55), random.range(0.7, 1.3), random.range(0.3, 0.55), earth * random.range(0.85, 1.05), Skin(.concrete), n: 7, rows: 3) } else {
                for k in 0..<4 { b.dome(x + cosf(Float(k) * 1.7) * 0.5, 0.03, z + sinf(Float(k) * 1.7) * 0.5, 0.3, 0.36, 0.3, hex(0xC9B45E), Skin(.leaf), n: 6, rows: 2) }
            }
        }
    }

    /// Stem of concrete with two glass buds.
    private func digitalTower() {
        let c = P2(154, 181)
        let patches = [(150, 176, 9), (166, 200, 12), (200, 178, 10), (204, 206, 13), (146, 206, 10), (228, 190, 14), (176, 226, 13)] as [(Float, Float, Float)]
        for (n, (x, z, k)) in patches.enumerated() { b.cap((0..<36).map { i in let a = -Float(i) / 36 * tau; let s = 1 + 0.2 * sinf(a * 3 + Float(n)) + 0.08 * sinf(a * 7 + Float(n)); return P2(x + cosf(a) * k * s, z + sinf(a) * k * 0.7 * s) }, 0.036 + Float(n) * 0.0012, earth, Skin(.sand)) }
        path([P2(134.6, 176), P2(140, 178), P2(146, 180), P2(154, 181)], 3, y: 0.06, earth * 0.95, Skin(.sand))
        path([P2(154, 181), P2(176, 190), P2(198, 196), P2(214, 214), P2(240, 226)], 2.4, y: 0.06, earth * 0.95, Skin(.sand), people: false)
        b.cylinder(c.x, 0.03, c.y, 9, 9, 0.12, stone, n: 40, roof: Skin(.paving))
        b.cylinder(c.x, 0.1, c.y, 5.4, 4.6, 1.6, white, Skin(.flood), n: 32)
        lathe(c.x, 0.1, c.y, [P2(2.1, 1.6), P2(1.5, 5), P2(1.25, 12), P2(1.2, 26), P2(1.5, 27)], white, Skin(.flood), n: 24)
        for (y, yaw, size) in [(12.5, 0.5, 3.3), (18, -2.2, 2.8)] as [(Float, Float, Float)] {
            b.at(c.x, y, c.y, yaw: yaw) {
                band([P3(0.6, -3.4, 0.5), P3(2.4, -2.2, 0.8), P3(4.2, -0.5, 1)], 2, white, Skin(.flood))
                lathe(4.6, -0.4, 0, [P2(1.2, -0.7), P2(size, 0), P2(size * 1.05, 0.5)], white, Skin(.flood), n: 28)
                b.dome(4.6, 0.1, 0, size, size * 0.86, size, hex(0x86B4C2), Skin(.glassroof, 1, 1), n: 24, rows: 7)
            }
        }
        b.lattice(c.x, 27, c.y, 0.9, 0.24, 15, 9, 0.16, [hex(0xD2402F), hex(0xF2EFE6)], Skin(.flood))
        for y in [27.6, 42.2] as [Float] { b.box(c.x, y, c.y, 0.5, 0.5, 0.5, hex(0xFF2A1A), Skin(.beacon)) }
        mass(Rect(c.x - 5, c.y - 5, c.x + 5, c.y + 5), 6)
        savanna(Rect(136, 167, 262, 262), 620) { x, z in simd_distance(P2(x, z), c) > 10 }
        plaza(Rect(148, 185, 160, 189), 16)
        light(154, 185, 13, P3(1, 0.9, 0.7) * 0.8)
    }
}

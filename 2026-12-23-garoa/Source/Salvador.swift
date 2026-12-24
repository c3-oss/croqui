import Foundation
import simd

extension Town {
    /// East is at the top, so the bay lies along the bottom left and the open sea along the bottom right.
    static let salvador = Town(
        "Salvador", "cidade alta, cidade baixa", latitude: -12.97, heading: 1,
        avenues: Road.avenues([(-246, 4), (-190, 4.5), (-130, 5.5), (-70, 4.5), (0, 7), (50, 4)])
            + Road.avenues([(-240, 4), (-185, 4.5), (-129, 4.5), (-73, 4.5), (-11, 4.5), (67, 4.5), (117, 4.5), (154, 4)], alongX: false),
        landmarks: [
            Rect(-180, 55.2, -134.5, 96), Rect(-123.5, 55.2, -78.5, 96), Rect(-67.5, 55.2, -16.5, 96), Rect(-5.5, 55.2, 21, 96), Rect(22, 55.2, 61.5, 96),
            Rect(72.5, 55.2, 111.5, 96), Rect(122.5, 55.2, 149, 96), Rect(-123.5, 8.2, -78.5, 45), Rect(-5.5, 8.2, 21, 45), Rect(22, 8.2, 61.5, 45),
            Rect(-123.5, -64.5, -73.5, -8.2), Rect(-73.5, -64.5, -16.5, -8.2), Rect(-67.5, -123.5, -32, -75.5), Rect(72.5, -64.5, 111.5, -8.2), Rect(-180, -64.5, -134.5, -8.2),
        ],
        places: [
            Place(name: "Elevador Lacerda", note: "Inaugurado em 1873", x: -31, z: 127, zoom: 86),
            Place(name: "Praça Tomé de Souza", note: "Palácio Rio Branco · 1919", x: -42, z: 76, zoom: 50),
            Place(name: "Mercado Modelo", note: "Antiga Alfândega · 1861", x: -39, z: 154, zoom: 46),
            Place(name: "Forte São Marcelo", note: "O umbigo da Bahia", x: 0, z: 190, zoom: 44),
            Place(name: "Comércio", note: "Porto e Plano Inclinado Gonçalves", x: -91, z: 139, zoom: 64),
            Place(name: "Terreiro de Jesus", note: "Catedral Basílica e baianas de acarajé", x: -99, z: 77, zoom: 50),
            Place(name: "Igreja de São Francisco", note: "A igreja de ouro", x: -101, z: 26, zoom: 48),
            Place(name: "Pelourinho", note: "Patrimônio mundial", x: -158, z: 75, zoom: 50),
            Place(name: "Igreja do Bonfim", note: "Colina Sagrada · 1754", x: -166, z: 158, zoom: 56),
            Place(name: "Ponta de Humaitá", note: "Forte e igreja de Monte Serrat", x: -180, z: 197, zoom: 48),
            Place(name: "Solar do Unhão", note: "Museu de Arte Moderna da Bahia", x: 35, z: 137, zoom: 52),
            Place(name: "Praça Castro Alves", note: "A praça é do povo", x: 7, z: 77, zoom: 42),
            Place(name: "Campo Grande", note: "Ao Dois de Julho · 1895", x: 41, z: 74, zoom: 44),
            Place(name: "Teatro Castro Alves", note: "José Bina Fonyat · 1967", x: 42, z: 26, zoom: 46),
            Place(name: "Corredor da Vitória", note: "Píeres sobre a baía", x: 97, z: 102, zoom: 68),
            Place(name: "Porto da Barra", note: "Mar manso da baía", x: 149, z: 127, zoom: 52),
            Place(name: "Farol da Barra", note: "Primeira luz de 1698", x: 195, z: 143, zoom: 56),
            Place(name: "Circuito Barra-Ondina", note: "Atrás do trio elétrico", x: 185, z: 75, zoom: 60),
            Place(name: "Casa de Iemanjá", note: "Rio Vermelho · 2 de fevereiro", x: 193, z: -98, zoom: 46),
            Place(name: "Dique do Tororó", note: "Orixás de Tatti Moreno · 1998", x: -45, z: -36, zoom: 50),
            Place(name: "Arena Fonte Nova", note: "Reaberta em 2013", x: -99, z: -38, zoom: 58),
            Place(name: "Casa do Comércio", note: "Avenida Tancredo Neves · 1988", x: -52, z: -104, zoom: 54),
        ],
        day: [
            .over(-20, 70, 210, 5.4, garoa: 0.1, hold: 6.5, drift: P3(-0.8, -0.9, -0.012)),
            .at("Forte São Marcelo", 6.2, drift: P3(0.5, -0.2, -0.012)),
            .at("Igreja do Bonfim", 7.1, drift: P3(0.4, -0.2, -0.012)),
            .at("Comércio", 8, drift: P3(0.7, 0, -0.01)),
            .at("Mercado Modelo", 8.8, drift: P3(0.4, 0.1, -0.012)),
            .at("Elevador Lacerda", 9.6, hold: 6.4, drift: P3(0.2, -0.5, -0.012)),
            .at("Terreiro de Jesus", 10.4, drift: P3(-0.4, 0, -0.012)),
            .at("Porto da Barra", 11.6, hold: 6, drift: P3(0.8, 0, -0.012)),
            .at("Casa de Iemanjá", 12.8, drift: P3(0, 0.5, -0.012)),
            .at("Dique do Tororó", 13.8, garoa: 0.7, hold: 6, drift: P3(0.6, 0, -0.012)),
            .at("Teatro Castro Alves", 14.8, garoa: 0.4, hold: 5, drift: P3(0.3, 0.1, -0.01)),
            .at("Corredor da Vitória", 15.8, drift: P3(0.7, 0, -0.01)),
            .at("Farol da Barra", 17.2, hold: 6.4, drift: P3(-0.4, 0.3, -0.012)),
            .at("Solar do Unhão", 17.8, drift: P3(0.4, 0.1, -0.012)),
            .at("Pelourinho", 18.6, hold: 6, drift: P3(0.3, 0.3, -0.012)),
            .at("Arena Fonte Nova", 19.8, drift: P3(0.5, 0, -0.01)),
            .at("Circuito Barra-Ondina", 21, hold: 6, drift: P3(0, -1.2, -0.004)),
            .at("Elevador Lacerda", 22.6, garoa: 0.4, hold: 6, drift: P3(0.2, -0.2, -0.012)),
            .over(-10, 80, 170, 26.4, garoa: 0.3, hold: 4.5, drift: P3(-0.6, -0.8, 0.012)),
        ],
        district: { x, z in
            if x > 121 { return .shore }
            if z > 54 || (z > 8 && x < -78) { return .colonial }
            if z > 8 { return x < -11 ? .center : .jardins }
            if z > -66 {
                if x < -190 { return .favela }
                return x < 20 ? .center : x < 67 ? .pompeia : .jardins
            }
            if z > -126 { return x < -130 ? .madalena : x < -78 ? .favela : x < 20 ? .faria : x < 72 ? .pompeia : .madalena }
            if z > -188 { return x < -130 ? .outskirts : x < -72 ? .pompeia : x < 30 ? .faria : x < 72 ? .pompeia : .favela }
            return x < -130 || x > 60 ? .favela : .outskirts
        },
        build: { $0.salvador() }
    ) { town in
        let (bay, ocean) = (Rect(-700, 96, 700, 700), Rect(160, -700, 700, 96))
        town.open = [bay, ocean]
        town.closed = town.open
        town.clear = [Rect(-700, 94, 700, 700), Rect(158.4, -700, 700, 96)]
        town.sea = { x, z in (z > 96 || x > 160) && !City.inside(shore + [P2(158, -300), P2(158, 94), P2(-300, 94)], x, z) }
        town.views = [
            (Rect(-180, 55.2, -134.5, 96), 5), (Rect(-123.5, 55.2, -78.5, 96), 4), (Rect(-67.5, 55.2, -16.5, 96), 4), (Rect(-5.5, 55.2, 61.5, 96), 4),
            (Rect(-123.5, 8.2, -78.5, 45), 4), (Rect(-5.5, 8.2, 61.5, 45), 4), (Rect(-123.5, -64.5, -16.5, -8.2), 4),
            (Rect(-67.5, -123.5, -32, -75.5), 6), (Rect(72.5, -64.5, 111.5, -8.2), 4), (Rect(-180, -64.5, -134.5, -8.2), 5),
        ]
        town.busy = [Rect(-300, -9, 160, 9)]
        town.trains = [
            Line(z: -131.2, y: 5.32, way: 1, phase: 0, cars: 4, color: 0x2F7FC0, from: -290, to: 98), Line(z: -128.8, y: 5.32, way: -1, phase: 23, cars: 4, color: 0x2F7FC0, from: -290, to: 98),
        ]
        town.thermals = [P3(-150, 20, 70), P3(120, 24, 104)]
        town.channel = (207, tide)
        town.reach = Rect(-235, -208, 216, 214)
        town.water = [Rect(-66, -56, -24, -18)]
        town.parks = [Rect(22, 55.2, 61.5, 96), Rect(72.5, -64.5, 111.5, -8.2), Rect(-73.5, -64.5, -16.5, -8.2)]
    }
}

/// Heights of the lower city and of the water around it.
private let low: Float = -15
private let tide: Float = -16.4

private let white = hex(0xF4F0E6)
private let cream = hex(0xF4E5BC)
private let stone = hex(0xB9AE9A)
private let lioz = hex(0xD8CCB2)
private let dark = hex(0x2E3234)
private let tile = 0xA8573C
private let bright: [Int] = [0xE23B2E, 0xF2C230, 0x2F8FD0, 0x3EA55A, 0xF07B2A, 0x8E4FA8, 0xEDE9DF, 0xE8609A]
private let pastel: [Int] = [0xE8B04A, 0xD96F4E, 0x7FB2A6, 0xE7A9A1, 0x86A9C7, 0xF0E2C0, 0xC9574A, 0x9DB88A, 0xE9D48A, 0x6FA7C9, 0xD98AA0, 0xEDE7DB]
private let skins: [Int] = [0x5A3A28, 0x7A4E34, 0x4A2E20, 0x93643F, 0x6A4430]

/// Water's edge of the lower city, from Itapagipe around the lighthouse to Rio Vermelho.
private let shore: [P2] =
    [P2(-300, 178), P2(-232, 180)]
    + City.curve([P2(-222, 183), P2(-210, 189), P2(-199, 197), P2(-189, 201), P2(-180, 199), P2(-174, 191), P2(-168, 181), P2(-160, 172), P2(-152, 164), P2(-146, 156)], 3)
    + [P2(-145, 152.5), P2(-71, 152.5), P2(-70, 158), P2(-31, 158), P2(-31, 148), P2(-16.5, 148), P2(-15, 146), P2(-13.6, 119)]
    + City.curve([P2(-10, 116.5), P2(-3, 115), P2(4, 117)], 3) + [P2(5, 134), P2(37, 134)]
    + City.curve([P2(38, 118), P2(44, 111), P2(56, 109.5), P2(72, 109), P2(90, 110), P2(108, 109), P2(112, 113), P2(114, 121), P2(119, 123)], 3)
    + cove + City.curve([P2(159, 131), P2(166, 135), P2(172, 143), P2(180, 151), P2(190, 152.5), P2(199, 147), P2(202, 137), P2(199, 126), P2(194, 117), P2(188, 107)], 3)
    + ocean
private let cove = City.curve([P2(121, 122.5), P2(127, 119.5), P2(135, 117.6), P2(143, 118), P2(150, 120.5), P2(156, 125.5)], 4)
private let ocean = City.curve([P2(186, 98), P2(185, 84), P2(185, 70), P2(189, 60), P2(193, 52), P2(192, 42), P2(187, 32), P2(184, 16), P2(183, 0), P2(184, -20), P2(186, -45), P2(184, -70), P2(185, -88)], 4)
    + City.curve([P2(189, -98), P2(195, -106), P2(196, -114), P2(191, -123), P2(186, -132), P2(184, -150), P2(183, -200), P2(182, -300)], 4)

/// Streets that climb the cliff, by the share of its height still ahead.
private let montanha = street([(-74, 1, 117.8), (-71.5, 1, 111), (-67.5, 0.97, 104.6), (-62, 0.88, 101.6), (-56, 0.78, 101.2), (-20, 0.15, 101.2), (-14.5, 0.04, 98.6), (-11, 0, 94.5)])
private let contorno = street([
    (-300, 1, 121), (-82, 1, 121), (-73, 1, 118.6), (-65, 1, 113.8), (-57, 1, 112), (-30, 1, 112), (-17, 1, 111), (-7, 0.96, 107), (3, 0.86, 103), (13, 0.72, 101.4), (24, 0.58, 101.2), (56, 0.15, 101.2), (63, 0.04, 98.6), (67, 0, 94.5),
])
private let ladeira = street([(117, 0, 94.5), (120.5, 0.05, 98.6), (126, 0.16, 101.2), (151, 0.82, 101.6), (159, 0.97, 104), (166, 1, 108), (173, 1, 111), (178, 1, 109), (179.5, 1, 103)])
private func street(_ points: [(Float, Float, Float)]) -> [P3] { points.map { P3($0.0, $0.1 * low, $0.2) } }

extension City {
    fileprivate func salvador() {
        ground()
        cliffs()
        lacerda()
        tomeDeSouza()
        modelo()
        saoMarcelo()
        conceicao()
        comercio()
        funicular()
        terreiro()
        saoFrancisco()
        pelourinho()
        bonfim()
        humaita()
        unhao()
        castroAlves()
        campoGrande()
        theatre()
        saoBento()
        vitoria()
        portoDaBarra()
        lighthouse()
        carnival()
        oceanSide()
        rioVermelho()
        tororo()
        fonteNova()
        casaDoComercio()
        casaBranca()
        curuzu()
        metro()
        bay()
    }

    // MARK: Shared pieces

    /// Builds in the lower city, whose roofs stay below the streets above.
    private func below(_ body: () -> Void) {
        let n = masses.count
        body()
        for i in n..<masses.count { masses[i].1 += low }
    }

    private func yard(_ r: Rect, _ color: P3 = Paint.sidewalk, _ skin: Skin = Skin(.paving)) {
        b.box(r.cx, low, r.cz, r.w, 0.14, r.d, hex(0x9E998F), top: color, roof: skin)
    }

    /// Arched opening that looks towards +z.
    private func opening(_ x: Float, _ y: Float, _ z: Float, _ w: Float, _ h: Float, _ color: P3, _ skin: Skin = Skin()) {
        let (r, s) = (w / 2, h - w / 2)
        b.quad(P3(x - r, y, z), P3(x + r, y, z), P3(x + r, y + s, z), P3(x - r, y + s, z), color, skin)
        for i in 0..<8 {
            let (a, c) = (Float(i) / 8 * Float.pi, Float(i + 1) / 8 * Float.pi)
            b.tri(P3(x, y + s, z), P3(x + cosf(a) * r, y + s + sinf(a) * r, z), P3(x + cosf(c) * r, y + s + sinf(c) * r, z), color, skin)
        }
    }

    private func disc(_ x: Float, _ y: Float, _ z: Float, _ r: Float, _ color: P3, _ skin: Skin = Skin(), n: Int = 18) {
        for i in 0..<n {
            let (a, c) = (Float(i) / Float(n) * tau, Float(i + 1) / Float(n) * tau)
            b.tri(P3(x, y, z), P3(x + cosf(a) * r, y + sinf(a) * r, z), P3(x + cosf(c) * r, y + sinf(c) * r, z), color, skin)
        }
    }

    /// Robed figure `h` tall. `arms` go from 0, down, to 1, spread, and 2, raised.
    private func figure(_ x: Float, _ y: Float, _ z: Float, _ h: Float, _ color: P3, yaw: Float = 0, arms: Float = 0, wide: Float = 0.2, _ skin: Skin = Skin(), face: P3? = nil) {
        b.at(x, y, z, yaw: yaw, scale: h) {
            b.cylinder(0, 0, 0, wide, 0.1, 0.6, color, skin, n: 10)
            b.cylinder(0, 0.52, 0, 0.09, 0.13, 0.27, color, skin, n: 10)
            b.dome(0, 0.78, 0, 0.075, 0.2, 0.075, face ?? color, skin, n: 8, rows: 4)
            let lift = arms < 1 ? mix(P3(0.2, 0.42, 0.04), P3(0.46, 0.76, 0.06), arms) : mix(P3(0.46, 0.76, 0.06), P3(0.3, 1.1, 0.04), arms - 1)
            for s in [-1, 1] as [Float] { b.beam(P3(s * 0.1, 0.75, 0), P3(s * lift.x, lift.y, lift.z), 0.075, color, skin) }
        }
    }

    /// People who stand for good, in the colours of their group.
    private func folk(_ r: Rect, _ n: Int, _ y: (Float) -> Float, _ colors: [Int]) {
        for _ in 0..<n {
            let (x, z) = (random.range(r.x0, r.x1), random.range(r.z0, r.z1))
            let h = random.range(0.34, 0.42)
            b.box(x, y(z), z, 0.17, h, 0.17, hex(random.pick(colors)))
            b.box(x, y(z) + h, z, 0.11, 0.11, 0.11, hex(random.pick(skins)))
        }
    }

    /// Baiana behind her tray of acarajé.
    private func baiana(_ x: Float, _ z: Float, y: Float = 0.17) {
        figure(x, y, z, 0.62, white, arms: 0.4, wide: 0.42, face: hex(0x5A3A28))
        b.cylinder(x, y + 0.56, z, 0.09, 0.07, 0.07, white, n: 8)
        b.box(x, y, z + 0.5, 0.8, 0.26, 0.4, white, top: hex(0xD98A3A))
        for k in 0..<3 { b.dome(x - 0.24 + Float(k) * 0.24, y + 0.26, z + 0.5, 0.09, 0.09, 0.09, hex([0xC8641E, 0xE8B04A, 0x8E3B1E][k]), n: 6, rows: 2) }
        add(.parasol, Instance(x + 0.5, y, z - 0.1, tint: hex(random.pick([0xF2C230, 0xEDE9DF, 0xE23B2E])), scale: 1.5))
    }

    /// Flag of Bahia on its pole.
    private func flag(_ x: Float, _ y: Float, _ z: Float, _ h: Float = 3, _ w: Float = 1.8) {
        b.beam(P3(x, y, z), P3(x, y + h, z), 0.08, hex(0xD9D5CB))
        let t = w * 0.66 / 4
        func bar(_ x0: Float, _ x1: Float, _ y0: Float, _ y1: Float, _ e: Float, _ c: P3) {
            b.quad(P3(x + x0, y0, z + e), P3(x + x1, y0, z + e), P3(x + x1, y1, z + e), P3(x + x0, y1, z + e), c)
            b.quad(P3(x + x1, y0, z - e), P3(x + x0, y0, z - e), P3(x + x0, y1, z - e), P3(x + x1, y1, z - e), c)
        }
        for k in 0..<4 { bar(0, w, y + h - Float(k + 1) * t, y + h - Float(k) * t, 0.01, hex(k % 2 == 0 ? 0xF4F1E8 : 0xD0241E)) }
        bar(0, w * 0.4, y + h - 2 * t, y + h, 0.02, hex(0x1F4F9E))
        b.tri(P3(x + w * 0.08, y + h - 1.7 * t, z + 0.03), P3(x + w * 0.32, y + h - 1.7 * t, z + 0.03), P3(x + w * 0.2, y + h - 0.35 * t, z + 0.03), white)
    }

    /// White balusters between two points.
    private func balustrade(_ p: P3, _ q: P3, h: Float = 0.8, _ color: P3 = white) {
        let n = max(1, Int(simd_distance(p, q) / 0.8))
        for k in 0...n { let c = mix(p, q, Float(k) / Float(n)); b.box(c.x, c.y, c.z, k % 6 == 0 ? 0.3 : 0.14, h, k % 6 == 0 ? 0.3 : 0.14, color) }
        b.beam(p + P3(0, h, 0), q + P3(0, h, 0), 0.2, color)
    }

    /// Boat at its mooring, bow towards +x.
    private func boat(_ x: Float, _ z: Float, _ yaw: Float, _ color: P3, long: Float = 2.4, cabin: Bool = false, y: Float = tide) {
        b.at(x, y, z, yaw: yaw, scale: long / 2.4) {
            b.taper(Rect(-1, -0.28, 0.8, 0.28), Rect(-1.2, -0.46, 1.35, 0.46), 0, 0.5, color, top: color)
            b.slab(Rect(-0.95, -0.3, 0.8, 0.3), 0.515, hex(0xA67C4C))
            if cabin {
                b.box(-0.2, 0.5, 0, 1.2, 0.36, 0.6, white, Skin(.ribbon, 0.5, 0.36, seed: 3))
                b.box(-0.35, 0.86, 0, 0.7, 0.24, 0.48, white)
            } else {
                for t in [-0.5, 0.1, 0.6] as [Float] { b.box(t, 0.52, 0, 0.14, 0.06, 0.7, color) }
            }
        }
    }

    /// Sailing barge of the bay with its tall sails set.
    private func saveiro(_ x: Float, _ z: Float, _ yaw: Float, _ hull: Int, sail: Int = 0xF1E6CC) {
        b.at(x, tide, z, yaw: yaw) {
            b.taper(Rect(-2, -0.4, 1.7, 0.4), Rect(-2.4, -0.7, 2.7, 0.7), 0, 0.7, hex(hull), top: hex(0x9A7448))
            b.box(-1.5, 0.7, 0, 1, 0.5, 0.8, hex(0xE9D9A6), top: hex(0x7A5532))
            b.beam(P3(0.3, 0.6, 0), P3(-0.1, 6.4, 0), 0.14, hex(0x7A5A3A))
            b.beam(P3(0.2, 1.4, 0), P3(-2.6, 1.6, 0.2), 0.09, hex(0x7A5A3A))
            for e in [0.03, -0.03] as [Float] {
                let up = Array(repeating: P3(0, 0.85, e * 14), count: 4)
                let q = [P3(0.18, 1.5, e), P3(-2.5, 1.7, 0.2 + e), P3(-1.6, 5.4, 0.15 + e), P3(0, 5.2, e)]
                if e > 0 { b.quad(q[1], q[0], q[3], q[2], hex(sail), normals: up) } else { b.quad(q[0], q[1], q[2], q[3], hex(sail), normals: up) }
                let j = [P3(0.3, 1.2, e), P3(2.6, 0.9, e), P3(0, 5, e)]
                if e > 0 { b.tri(j[0], j[1], j[2], hex(sail) * 0.9, normals: Array(up[0..<3])) } else { b.tri(j[1], j[0], j[2], hex(sail) * 0.9, normals: Array(up[0..<3])) }
            }
        }
    }

    /// Pier on piles over the water, along z.
    private func pier(_ x: Float, _ z0: Float, _ z1: Float, _ w: Float = 1.5, y: Float = tide + 1.1) {
        b.box(x, y - 0.2, (z0 + z1) / 2, w, 0.24, z1 - z0, hex(0xA98C64), Skin(.shed), roof: Skin(.shed), under: true)
        for z in stride(from: z0 + 0.6, to: z1, by: 3) { for s in [-1, 1] as [Float] { b.box(x + s * (w / 2 - 0.12), tide - 0.4, z, 0.2, y - tide + 0.8, 0.2, hex(0x7A6248)) } }
    }

    /// Rocks along the water.
    private func rocks(_ line: [P2], _ out: Float, _ n: Int, _ size: Float = 1.3, colors: [Int] = [0x6E665C, 0x7E766A, 0x5E574E]) {
        for _ in 0..<n {
            let k = random.int(0, line.count - 2)
            let p = mix(line[k], line[k + 1], random.unit()) + P2(random.range(-out, out), random.range(-out, out))
            let s = random.range(0.4, 1) * size
            b.dome(p.x, tide - 0.3, p.y, s, s * random.range(0.6, 1.1), s * random.range(0.7, 1.2), hex(random.pick(colors)), Skin(.concrete), n: 7, rows: 2)
        }
    }

    // MARK: Two levels

    private func ground() {
        for r in [Rect(-700, 96, 700, 700), Rect(160, -700, 700, 96)] { b.slab(r, tide, hex(0x237F8E), Skin(.water)) }
        land(shore + [P2(158, -300), P2(158, 94), P2(-300, 94)], down: 2.4, y: low, hex(0x6A6A6A), wall: hex(0x9C9384))
        drive(contorno, 5, deck: 0.4)
        drive(montanha, 4.4, traffic: 0.1, buses: false, deck: 0.4)
        drive(ladeira, 5, deck: 0.4)
        for line in [montanha, contorno, ladeira] {
            arcade(line)
            for off in [-1, 1] as [Float] {
                let side = City.beside(line.map { P2($0.x, $0.z) }, off * (line[0].y == low && line.count == montanha.count ? 2.35 : 2.65))
                for k in 0..<(line.count - 1) where min(line[k].y, line[k + 1].y) > low + 0.3 {
                    b.beam(P3(side[k].x, line[k].y + 0.3, side[k].y), P3(side[k + 1].x, line[k + 1].y + 0.3, side[k + 1].y), 0.42, hex(0xCFC6B4))
                }
            }
        }
    }

    /// Wall of arches that carries a street down to the lower city.
    private func arcade(_ line: [P3]) {
        let edge = City.beside(line.map { P2($0.x, $0.z) }, 2.5)
        for i in 0..<(line.count - 1) where max(line[i].y, line[i + 1].y) > low + 0.5 {
            let (p, q) = (P3(edge[i].x, line[i].y, edge[i].y), P3(edge[i + 1].x, line[i + 1].y, edge[i + 1].y))
            let n = max(1, Int((simd_distance(p, q) / 3.4).rounded()))
            for k in 0..<n {
                let (s, e) = (mix(p, q, Float(k) / Float(n)), mix(p, q, Float(k + 1) / Float(n)))
                b.quad(P3(s.x, tide, s.z), P3(e.x, tide, e.z), e, s, stone, Skin(.concrete))
                let (long, high) = (simd_distance(P2(s.x, s.z), P2(e.x, e.z)), min(s.y, e.y) - low)
                b.at((s.x + e.x) / 2, low, (s.z + e.z) / 2, yaw: atan2f(s.z - e.z, e.x - s.x)) {
                    b.box(-long / 2, 0, 0.06, 0.5, max(0.2, high), 0.3, stone * 1.12)
                    for t in 0..<4 where Float(t) * 4 + 1.6 < high {
                        let h = min(3.3, high - Float(t) * 4 - 0.6)
                        if h > 1.4 { opening(0, Float(t) * 4, 0.04, long * 0.6, h, hex(0x3E3832)) }
                        b.box(0, Float(t) * 4 + min(3.7, h + 0.3), 0.08, long, 0.2, 0.2, stone * 1.15)
                    }
                }
            }
        }
    }

    /// Point of a street above `x`, if it climbs there.
    private func climb(_ x: Float) -> P3? {
        for line in [montanha, contorno, ladeira] {
            for k in 0..<(line.count - 1) where x >= line[k].x && x < line[k + 1].x && line[k + 1].x < 164 && min(line[k].z, line[k + 1].z) > 100.5 {
                let p = mix(line[k], line[k + 1], (x - line[k].x) / (line[k + 1].x - line[k].x))
                if p.y > low + 0.4 { return p }
            }
        }
        return nil
    }

    private func cliffs() {
        var (top, foot): ([P3], [P3]) = ([], [])
        for x in stride(from: Float(-300), through: 158, by: 3) {
            top.append(P3(x, 0.02, 96))
            if let p = climb(x) { foot.append(P3(x, p.y - 0.1, max(96.05, p.z - 2.5))) } else { foot.append(P3(x, low, 104.4 + sinf(x * 0.21) * 1.2 + sinf(x * 0.07) * 0.8)) }
        }
        for k in 0...4 {
            let a = Float(k) / 4 * Float.pi / 2
            top.append(P3(160, 0.02, 96))
            foot.append(P3(160 + sinf(a) * 8, low, 96 + cosf(a) * 8))
        }
        for z in stride(from: Float(93), through: -300, by: -3) {
            top.append(P3(160, 0.02, z))
            foot.append(P3(168 + sinf(z * 0.19) * 0.7, low, z))
        }
        let rows = 6
        func p(_ i: Int, _ j: Int) -> P3 {
            let t = Float(j) / Float(rows)
            let out = P3(foot[i].x - top[i].x, 0, foot[i].z - top[i].z)
            let bulge = j == 0 || j == rows ? 0 : 0.1 * sinf(Float(i) * 0.9 + Float(j) * 2.1) + 0.07 * sinf(Float(i) * 2.3)
            return P3(top[i].x, mix(top[i].y, foot[i].y, t), top[i].z) + out * (powf(t, 1.4) + bulge)
        }
        for i in 0..<(top.count - 1) {
            for j in 0..<rows {
                let bare = sinf(Float(i) * 0.41) + sinf(Float(j) * 1.9 + Float(i) * 0.23) > 1.35
                b.quad(p(i, j + 1), p(i + 1, j + 1), p(i + 1, j), p(i, j), hex(random.pick(bare ? [0xA0714E, 0x8F6446, 0xAC7E58] : [0x4C7A3A, 0x528040, 0x487537])), Skin(bare ? .concrete : .leaf))
            }
            guard abs(top[i].x) < 230, top[i].z > -240, !(top[i].x > -49 && top[i].x < -35) else { continue }
            let deep = simd_distance(top[i], foot[i])
            for _ in 0..<(deep > 9 ? 4 : deep > 4 ? 2 : 0) where random.chance(0.8) {
                let deepest = top[i].x > 159 && top[i].z > 5 && top[i].z < 98 ? 2 : 4
                let c = mix(p(i, random.int(1, deepest)), p(i + 1, random.int(1, deepest)), random.unit())
                if random.chance(0.18) { palm(c.x, c.z, y: c.y - 0.2, size: 0.9) } else { tree(c.x, c.z, y: c.y - 0.4, size: 1.05, bloom: 0.09) }
            }
        }
        // Railing along the edge, where avenues end
        for x in [-185, -129, -73, 154] as [Float] { balustrade(P3(x - 5, 0.02, 95.6), P3(x + 5, 0.02, 95.6)) }
        for z in stride(from: Float(-230), to: 94, by: 9) where abs(z) > 8 { balustrade(P3(159.5, 0.02, z), P3(159.5, 0.02, z + 9)) }
        for z in stride(from: Float(-230), to: 94, by: 9) { palm(158.7, z + 3, y: 0.02) }
    }

    // MARK: Elevador Lacerda

    private func lacerda() {
        let (x, trim, glass): (Float, P3, P3) = (-42, hex(0xFCF6E6), hex(0x4E646C))
        func tower(_ z: Float, _ w: Float, _ d: Float, _ y1: Float, slits: Float) {
            b.box(x, low, z, w, y1 - low, d, cream, Skin(.flood))
            for (n, long, off, turned) in [(4, w, d / 2, false), (3, d, w / 2, true)] as [(Int, Float, Float, Bool)] {
                for s in [-1, 1] as [Float] {
                    for k in 0..<n {
                        let u = mix(-long / 2 + 0.3, long / 2 - 0.3, Float(k) / Float(n - 1))
                        let p = turned ? P2(x + s * off, z + u) : P2(x + u, z + s * off)
                        b.box(p.x, low, p.y, turned ? 0.5 : 0.6, y1 - low + 0.5, turned ? 0.6 : 0.5, trim, Skin(.flood))
                        guard k < n - 1 else { continue }
                        let g = (long - 0.6) / Float(n - 1)
                        let q = turned ? P2(p.x, p.y + g / 2) : P2(p.x + g / 2, p.y)
                        b.box(q.x, slits, q.y, turned ? 0.14 : g - 1.1, y1 - 1.4 - slits, turned ? g - 1.1 : 0.14, glass, Skin(.curtain, 0.7, 0.8, seed: 7))
                    }
                }
            }
            b.box(x, y1, z, w + 0.5, 0.45, d + 0.5, trim, Skin(.flood), under: true)
            b.box(x, y1 + 0.45, z, w * 0.8, 1.1, d * 0.8, cream, Skin(.flood))
            b.box(x, y1 + 1.55, z, w * 0.84, 0.25, d * 0.84, trim, Skin(.flood), under: true)
            b.box(x, y1 + 1.8, z, w * 0.5, 0.9, d * 0.5, cream, Skin(.flood), top: trim)
        }
        tower(125, 6.6, 5.4, 6.6, slits: low + 4.8)
        tower(100.6, 8.6, 7, 5.2, slits: 0.6)
        // The street that climbs the cliff goes through the rear tower
        for s in [-1, 1] as [Float] { b.at(x + s * 4.6, low * 0.54, 101.2, yaw: s * .pi / 2) { opening(0, 0, 0.32, 4.6, 4.4, hex(0x2A2622)) } }
        // Bridge
        let (z0, z1): (Float, Float) = (104, 122.3)
        let (mid, long) = ((z0 + z1) / 2, z1 - z0)
        b.box(x, -0.7, mid, 5, 0.7, long, trim, Skin(.flood), under: true)
        b.box(x, 0, mid, 4.6, 3.2, long, cream, Skin(.arches, 1.35, 3.2, seed: 11), top: hex(0xC9C1AE))
        b.box(x, 3.2, mid, 5.1, 0.35, long, trim, Skin(.flood), under: true)
        for s in [-1, 1] as [Float] {
            let e = x + s * 2.2
            for k in 0..<6 {
                let (a, c) = (mix(z0, z1, Float(k) / 6), mix(z0, z1, Float(k + 1) / 6))
                let (ya, yc) = (-0.8 - 3.2 * powf(abs(Float(k) / 3 - 1), 2), -0.8 - 3.2 * powf(abs(Float(k + 1) / 3 - 1), 2))
                b.beam(P3(e, ya - 0.3, a), P3(e, yc - 0.3, c), 0.5, trim, Skin(.flood))
                if k > 0 { b.beam(P3(e, ya, a), P3(e, -0.5, a), 0.3, trim) }
            }
        }
        lettering("ELEVADOR LACERDA", x + 2.45, 3.6, mid, size: 0.165, hex(0x24406A), yaw: .pi / 2)
        // Halls at both ends
        yard(Rect(-66, 115.4, -31, 138), hex(0xCFC5B2))
        b.box(x, low + 0.14, 125.4, 11.5, 3.8, 9.4, cream, Skin(.arches, 1.9, 3.8, seed: 12), top: hex(0xC9C1AE))
        b.box(x, low + 3.94, 125.4, 12.2, 0.4, 10.1, trim, Skin(.flood), under: true)
        b.box(x, low + 3, 130.9, 8, 0.25, 2.2, hex(0x3E5A66), under: true)
        lettering("LACERDA", x, low + 4.4, 130.1, size: 0.17, hex(0xB8281E))
        b.box(x, 0.14, 92.8, 13, 3.4, 8, cream, Skin(.arches, 1.6, 3.4, seed: 13), top: hex(0xC9C1AE))
        b.box(x, 3.54, 92.8, 13.8, 0.4, 8.8, trim, Skin(.flood), under: true)
        b.box(x, 0.14, 88.6, 5, 2.6, 0.5, glass, Skin(.curtain, 0.8, 1.3, seed: 3))
        flag(x, 9.3, 125, 3.6, 2.4)
        mass(Rect(-46, 97, -38, 104), 5)
        mass(Rect(-48, 89, -36, 96), 3)
        plaza(Rect(-62, 131, -34, 137), 60, y: low + 0.16)
        plaza(Rect(-48, 86, -36, 88.4), 26, still: true)
        for z in [127, 116] as [Float] { light(x, z, 13, P3(0.62, 0.45, 1) * 1.15) }
        light(x + 5, 121, 10, P3(1, 0.5, 0.85) * 0.8)
        light(x, 101, 9, P3(0.62, 0.45, 1))
        light(x, 87, 9, P3(1, 0.8, 0.5) * 0.8)
    }

    private func tomeDeSouza() {
        let r = Rect(-67.5, 55.2, -16.5, 96)
        pavement(r, color: hex(0xD2C8B6))
        // Palácio Rio Branco, whose dome watches the bay
        b.at(-26.4, 0.14, 84) {
            let (w, d): (Float, Float) = (16.6, 16)
            b.box(0, 0, 0, w, 2.6, d, lioz, Skin(.arches, 1.85, 2.6, seed: 21))
            b.box(0, 2.6, 0, w + 0.4, 0.3, d + 0.4, white, under: true)
            b.box(0, 2.9, 0, w - 0.3, 5, d - 0.3, white, Skin(.arches, 1.8, 2.5, seed: 22), top: hex(0xB9B4AA))
            for s in [-1, 1] as [Float] {
                for t in [-1, 1] as [Float] {
                    b.box(s * (w / 2 - 1.7), 0, t * (d / 2 - 1.7), 3.9, 8.6, 3.9, white, Skin(.arches, 1.9, 2.87, seed: 23), top: hex(0xB9B4AA))
                    b.box(s * (w / 2 - 1.7), 8.6, t * (d / 2 - 1.7), 4.3, 0.3, 4.3, lioz, under: true)
                    for q in [P2(-1.7, -1.7), P2(1.7, -1.7), P2(1.7, 1.7), P2(-1.7, 1.7)] { b.dome(s * (w / 2 - 1.7) + q.x, 8.9, t * (d / 2 - 1.7) + q.y, 0.3, 0.8, 0.3, lioz, n: 6, rows: 3) }
                }
            }
            b.box(0, 7.9, 0, w + 0.3, 0.35, d + 0.3, lioz, under: true)
            for (yaw, off) in [(0, d / 2), (Float.pi / 2, w / 2)] as [(Float, Float)] {
                b.at(0, 0, 0, yaw: yaw) {
                    b.box(0, 0, off, 6, 9.2, 1.2, white, Skin(.arches, 2, 3, seed: 24), top: lioz)
                    for x in [-2.9, -1, 1, 2.9] as [Float] { b.cylinder(x, 2.9, off + 0.8, 0.26, 0.22, 5, white, n: 8) }
                    b.box(0, 2.5, off + 0.8, 6.8, 0.4, 1, lioz, under: true)
                    b.box(0, 7.9, off + 0.7, 6.8, 0.5, 1, lioz, under: true)
                    b.gable(0, 9.2, off, 6.2, 1.5, 1.4, white, turned: false)
                }
            }
            b.cylinder(0, 7.9, 0, 4, 4, 1.9, white, Skin(.arches, 1.25, 1.9, seed: 25), n: 24)
            b.cylinder(0, 9.8, 0, 4.4, 4.4, 0.3, lioz, n: 24)
            b.dome(0, 10.1, 0, 4, 4, 4, hex(0xAEBDB8), Skin(.flood), n: 24, rows: 8)
            for k in 0..<12 {
                let a = Float(k) / 12 * tau
                let rib = (0...5).map { j -> P3 in let e = Float(j) / 5 * 1.4; return P3(cosf(a) * cosf(e) * 4.05, 10.1 + sinf(e) * 4.05, sinf(a) * cosf(e) * 4.05) }
                for j in 0..<5 { b.beam(rib[j], rib[j + 1], 0.2, white) }
            }
            b.cylinder(0, 13.9, 0, 0.9, 0.8, 1.2, white, Skin(.arches, 0.8, 1.2, seed: 26), n: 10)
            b.dome(0, 15.1, 0, 0.9, 0.9, 0.9, hex(0xAEBDB8), n: 10, rows: 4)
            b.beam(P3(0, 15.9, 0), P3(0, 17.2, 0), 0.12, lioz)
        }
        mass(Rect(-35, 76, -18, 92), 8)
        // Câmara: arcade, balconies and clock tower
        b.box(-52, 0.14, 61.6, 25, 5.4, 10, white, Skin(.punched, 2.08, 5.4, seed: 27))
        for k in 0..<11 {
            let u = -62.4 + Float(k) * 2.08
            opening(u, 0.14, 66.64, 1.4, 2.4, hex(0x4A3E34))
            b.box(u, 3.1, 66.64, 1.1, 1.7, 0.08, hex(0x3E5A52), Skin(.shutter, 1.1, 1.7))
            b.box(u, 2.95, 66.8, 1.4, 0.14, 0.5, lioz, under: true)
        }
        b.box(-52, 2.72, 66.7, 25, 0.16, 0.2, lioz)
        b.box(-52, 5.54, 61.6, 25.5, 0.24, 10.5, lioz, under: true)
        b.gable(-52, 5.78, 61.6, 26, 2.6, 11, hex(tile), Skin(.tile), hip: 4)
        b.box(-52, 0.14, 65.2, 4.4, 11, 4.4, white, Skin(.concrete))
        for y in [5.4, 8.4, 11.1] as [Float] { b.box(-52, y, 65.2, 4.9, 0.28, 4.9, lioz, under: true) }
        opening(-52, 0.14, 67.44, 1.9, 3.1, hex(0x4A3E34))
        disc(-52, 7, 67.44, 1.1, hex(0x3A3632)); disc(-52, 7, 67.47, 0.95, hex(0xFFF3D0), Skin(.lantern))
        b.beam(P3(-52, 7, 67.52), P3(-52, 7.7, 67.52), 0.09, dark); b.beam(P3(-52, 7, 67.52), P3(-51.5, 6.8, 67.52), 0.09, dark)
        for yaw in [0, .pi / 2] as [Float] { b.at(-52, 0, 65.2, yaw: yaw) { opening(0, 8.8, 2.24, 1.3, 2, hex(0x3A3632)) } }
        b.dome(-52, 11.4, 65.2, 2, 1.7, 2, white, n: 14, rows: 5)
        b.beam(P3(-52, 13, 65.2), P3(-52, 14.6, 65.2), 0.12, lioz)
        mass(Rect(-64, 57, -40, 66), 6)
        // City hall of steel and glass on stilts
        b.at(-61.6, 0.14, 83, yaw: .pi / 2) {
            for x in stride(from: Float(-10), through: 10, by: 4) { for z in [-3, 3] as [Float] { b.box(x, 0, z, 0.35, 1.7, 0.35, hex(0xE8B62E)) } }
            b.box(0, 1.7, 0, 22, 2.6, 8, hex(0x35505C), Skin(.curtain, 0.9, 1.3, seed: 8), top: hex(0xE6E3DA), under: true)
            for y in [1.6, 2.95, 4.3] as [Float] { b.box(0, y, 0, 22.4, 0.22, 8.4, white, under: true) }
            for x in stride(from: Float(-11), through: 11, by: 2) { b.box(x, 1.6, 4.25, 0.22, 2.9, 0.3, hex(0x2F6FB5)) }
            for k in 0..<5 { b.vault(-8.8 + Float(k) * 4.4, 4.5, 0, 3.6, 0.9, 8, hex(0xF1EFE8), Skin(.shed)) }
        }
        mass(Rect(-65.6, 72, -57.6, 94), 4)
        // Tomé de Souza on his pedestal
        b.box(-46, 0.17, 77, 2.2, 0.4, 2.2, lioz); b.box(-46, 0.57, 77, 1.3, 2, 1.3, lioz)
        figure(-46, 2.57, 77, 2.2, hex(0x4E5A4C), arms: 0.5)
        balustrade(P3(-67, 0.14, 95.6), P3(-49, 0.14, 95.6))
        balustrade(P3(-35, 0.14, 95.6), P3(-17, 0.14, 95.6))
        for (px, pz) in [(-54, 91), (-51, 72), (-38, 72), (-38.6, 58), (-19, 60), (-24, 60), (-29, 60), (-34, 60)] as [(Float, Float)] { palm(px, pz, size: 1.35) }
        for (px, pz) in [(-20, 66), (-26, 66), (-32, 66), (-20, 72)] as [(Float, Float)] { tree(px, pz, size: 1.3, bloom: 0.3) }
        baiana(-50, 85); baiana(-54.6, 80)
        flag(-55.4, 0.17, 73, 6, 2.4)
        plaza(Rect(-56, 68.6, -37, 87), 74)
        light(-46, 78, 13, P3(1, 0.78, 0.46) * 0.95)
        light(-27, 94, 11, P3(1, 0.75, 0.45) * 0.95)
        light(-52, 69, 9, P3(1, 0.8, 0.5) * 0.8)
        light(-14.5, 84, 8, P3(1, 0.75, 0.45) * 0.8)
    }

    // MARK: Below the elevator

    private func modelo() {
        yard(Rect(-69, 138.6, -31, 157.4), hex(0xC8BEAA))
        let (ochre, trim) = (hex(0xEBC873), white)
        below {
            b.at(-55, low + 0.14, 146.4) {
                b.box(0, 0, 0, 23, 5.4, 12, ochre, Skin(.arches, 1.92, 2.7, seed: 31))
                for y in [2.62, 5.3] as [Float] { b.box(0, y, 0, 23.3, 0.26, 12.3, trim, under: true) }
                for s in [-1, 1] as [Float] { for z in [-6, 0, 6] as [Float] { b.box(s * 11.5, 0, z, 0.7, 5.7, 0.7, trim) } }
                b.gable(0, 5.56, 0, 24, 2.7, 13, hex(tile), Skin(.tile), hip: 5)
                b.box(0, 5.56, -5.4, 6.4, 1.4, 1.6, ochre, top: trim)
                b.gable(0, 6.96, -5.4, 6.8, 1.3, 1.9, trim)
                // Rounded porch on the side of the sea
                b.cylinder(0, 0, 5, 6.2, 6.2, 3, ochre, Skin(.arches, 1.6, 3, seed: 32), n: 28, top: hex(0xC96F4E), roof: Skin(.paving))
                for k in 0...12 {
                    let a = Float(k) / 12 * Float.pi
                    b.cylinder(cosf(a) * 6.5, 0, 5 + sinf(a) * 6.5, 0.24, 0.2, 3, trim, n: 8)
                    b.box(cosf(a) * 6.4, 3.2, 5 + sinf(a) * 6.4, 0.24, 0.7, 0.24, trim)
                }
                b.cylinder(0, 2.9, 5, 6.9, 6.9, 0.3, trim, n: 28, top: hex(0xC96F4E))
                for k in 0..<5 { b.at(-3.4 + Float(k) * 1.7, 3.2, 8.4 - abs(Float(k) - 2) * 0.5) { b.cylinder(0, 0, 0, 0.05, 0.05, 1, white, n: 5); b.cylinder(0, 0.9, 0, 0.75, 0.05, 0.35, hex(bright[k]), n: 8) } }
            }
            mass(Rect(-66.5, 140, -43.5, 152), 5)
        }
        lettering("MERCADO MODELO", -55, low + 5.86, 152.7, size: 0.2, hex(0x8E2A1E))
        // Mário Cravo's fountain: two white horns over a round pool
        b.cylinder(-55, low + 0.14, 128.6, 4.2, 4.2, 0.4, stone, n: 24, top: hex(0x3FA2BE), roof: Skin(.pool))
        for s in [-1, 1] as [Float] {
            let horn = (0...8).map { k -> P3 in let t = Float(k) / 8; return P3(-55 + s * (0.7 + 2.3 * sinf(t * 2.7)), low + 0.3 + t * 6.4, 128.6 + s * 0.5) }
            for k in 0..<8 { b.beam(horn[k], horn[k + 1], mix(1.7, 0.3, Float(k) / 8), white, Skin(.flood), end: mix(1.7, 0.3, Float(k + 1) / 8)) }
        }
        for k in 0..<6 { let a = Float(k) / 6 * tau; b.cylinder(-55 + cosf(a) * 2.8, low + 0.5, 128.6 + sinf(a) * 2.8, 0.1, 0.03, 1.6, white, Skin(.jet, 9, 9), n: 6) }
        // Ramp of the market
        b.quad(P3(-31, tide - 0.3, 159.4), P3(-16.2, tide - 0.3, 159.4), P3(-16.2, low, 147.9), P3(-31, low, 147.9), hex(0xB9AE9A), Skin(.paving))
        b.quad(P3(-16.2, tide - 0.6, 159.4), P3(-16.2, tide - 0.6, 147.9), P3(-16.2, low, 147.9), P3(-16.2, tide - 0.3, 159.4), stone, Skin(.concrete))
        b.slab(Rect(-31, 136, -15.4, 147.9), low + 0.05, hex(0xBDB3A0), Skin(.paving))
        for (k, x) in [-28.6, -24, -19.4].enumerated() as EnumeratedSequence<[Float]> { boat(x, 154.6 + Float(k % 2), 1.4 + Float(k) * 0.2, hex(bright[k]), long: 3.4, y: tide + 0.35) }
        for (k, x) in [-37, -32.4, -46, -40].enumerated() as EnumeratedSequence<[Float]> { saveiro(x, 162 + Float(k % 2) * 3.6, 0.3 + Float(k) * 0.16, [0x2F6FB5, 0xC8281E, 0x2E8B57, 0xE8B04A][k], sail: [0xF1E6CC, 0xE9D9B0, 0xF1E6CC, 0xD9B98A][k]) }
        for x in [-67.6, -64, -45.6, -41, -35] as [Float] { palm(x, 156.2, y: low + 0.1, size: 1.2) }
        for (x, z) in [(-65, 119), (-65, 134), (-34, 136), (-49, 134.5), (-60, 119)] as [(Float, Float)] { palm(x, z, y: low + 0.1, size: 1.3) }
        for k in 0..<5 { baiana(-40 + Float(k % 2) * 3.4, 141 + Float(k) * 2.8, y: low + 0.16) }
        for k in 0..<6 { add(.stall, Instance(-35.6, low + 0.14, 141 + Float(k) * 2.2, yaw: .pi / 2, tint: hex(bright[k % 6]))) }
        plaza(Rect(-42.6, 139.4, -32, 156.6), 46, y: low + 0.16)
        plaza(Rect(-60, 131, -48, 137), 20, y: low + 0.16)
        light(-55, 137, 13, P3(1, 0.78, 0.42) * 1)
        light(-55, 155, 10, P3(1, 0.78, 0.42) * 0.9)
        light(-37, 148, 11, P3(1, 0.8, 0.5) * 0.9)
        light(-23, 142, 10, P3(1, 0.8, 0.5) * 0.7)
        // Marina
        for (x, long) in [(-8.6, 26), (-0.4, 30)] as [(Float, Float)] {
            pier(x, 117, 117 + long, 1.1)
            for k in 0..<5 { for s in [-1, 1] as [Float] where random.chance(0.85) { boat(x + s * 2.4, 121 + Float(k) * 5, s > 0 ? 0 : .pi, white, long: random.range(2.6, 3.6), cabin: true) } }
        }
    }

    private func saoMarcelo() {
        let c = P2(-13, 175)
        let (wall, base) = (hex(0xE6DCC6), hex(0x9A8E7C))
        rocks(City.oval(c, 11, 11, square: 1, n: 24), 1.3, 90, 1.5)
        b.cylinder(c.x, tide - 0.4, c.y, 10.6, 9.8, 2, base, Skin(.concrete), n: 40)
        b.cylinder(c.x, tide + 1.6, c.y, 9.8, 9.3, 2.5, wall, Skin(.concrete), n: 40, open: true)
        // Ring of rooms, its walk of guns and the tower in the middle
        for k in 0..<40 {
            let (a, e) = (-Float(k) / 40 * tau, -Float(k + 1) / 40 * tau)
            func at(_ t: Float, _ r: Float, _ y: Float) -> P3 { P3(c.x + cosf(t) * r, y, c.y + sinf(t) * r) }
            b.quad(at(a, 9.3, tide + 4.1), at(e, 9.3, tide + 4.1), at(e, 5.6, tide + 4.1), at(a, 5.6, tide + 4.1), hex(0xC9BCA2), Skin(.paving))
            b.quad(at(e, 5.6, tide + 1.6), at(a, 5.6, tide + 1.6), at(a, 5.6, tide + 4.1), at(e, 5.6, tide + 4.1), white, Skin(.arches, 1, 2.5, seed: 33))
            if k % 2 == 0 {
                let m = (a + e) / 2
                b.at(c.x + cosf(m) * 9, tide + 4.1, c.y + sinf(m) * 9, yaw: -m) {
                    b.box(0, 0, 0, 0.6, 0.8, 1.6, wall)
                    if k % 4 == 0 { b.beam(P3(-0.9, 0.35, 1.5), P3(0.9, 0.5, 1.5), 0.3, dark, end: 0.2) }
                }
            }
        }
        b.slab(Rect(c.x - 5.7, c.y - 5.7, c.x + 5.7, c.y + 5.7), tide + 1.62, hex(0xB5AA94), Skin(.paving))
        b.cylinder(c.x, tide + 1.6, c.y, 3.6, 3.4, 4.6, white, Skin(.arches, 1.9, 2.3, seed: 34), n: 28, top: hex(0xC9BCA2))
        b.cylinder(c.x, tide + 6.2, c.y, 3.8, 3.8, 0.3, wall, n: 28, top: hex(0xC9BCA2))
        for k in 0..<14 { let a = Float(k) / 14 * tau; b.box(c.x + cosf(a) * 3.5, tide + 6.5, c.y + sinf(a) * 3.5, 0.6, 0.6, 0.6, white) }
        b.cylinder(c.x, tide + 6.5, c.y, 1, 1, 1.6, white, n: 12); b.dome(c.x, tide + 8.1, c.y, 1.1, 0.9, 1.1, lioz, n: 12, rows: 4)
        flag(c.x, tide + 8.8, c.y, 3.4, 2.4)
        b.at(c.x + 9.4, tide, c.y + 2, yaw: .pi / 2) { opening(0, 1, 0.6, 1.5, 2.2, hex(0x4A3A2C)) }
        b.box(c.x + 12.6, tide + 0.7, c.y + 2, 6, 0.3, 1.6, hex(0xA98C64), Skin(.shed), under: true)
        boat(c.x + 13.4, c.y + 4.4, 0, hex(0xE8B04A), long: 3.4, cabin: true)
        plaza(Rect(c.x - 4.6, c.y + 6.6, c.x + 4.6, c.y + 8), 10, y: tide + 4.14)
        light(c.x, c.y, 13, P3(1, 0.74, 0.4) * 1.05)
        light(c.x + 6, c.y + 8, 9, P3(1, 0.74, 0.4) * 0.7)
    }

    private func conceicao() {
        yard(Rect(-30.6, 115.6, -14.4, 135.6), hex(0xCFC5B2))
        below { church(-22.6, 131.4, y: low + 0.14, width: 11.5, depth: 14, height: 7, lioz, trim: hex(0xEDE3CC), spire: hex(0xC9BD9F), domed: true) }
        opening(-22.6, low + 0.5, 132.55, 1.8, 3.2, hex(0x5A3A26))
        for x in [-29.4, -15.6] as [Float] { palm(x, 134, y: low + 0.1, size: 1.4) }
        plaza(Rect(-30, 133, -15, 135.4), 14, y: low + 0.16)
        light(-22, 135, 10, P3(1, 0.78, 0.46) * 0.9)
    }

    private func comercio() {
        // Old houses against the cliff, offices of the fifties towards the quay
        below {
            for r in [Rect(-229, 107.4, -200, 117), Rect(-197, 107.4, -176, 117), Rect(-173, 107.4, -150, 117), Rect(-146, 107.4, -129, 117), Rect(-126, 107.4, -109, 117), Rect(-106, 107.4, -90, 117)] {
                yard(r)
                lots(r.grown(-0.5), 5) { lot in townhouse(lot, random.int(2, r.x0 > -150 ? 4 : 3), hex(random.pick(pastel)), y: low + 0.14, roof: random.pick(Paint.roofs)) }
            }
            for r in [Rect(-146, 125, -129, 138), Rect(-126, 125, -109, 138), Rect(-106, 125, -90, 138), Rect(-87, 125, -71.5, 138)] {
                yard(r)
                lots(r.grown(-0.6), 7.4) { lot in
                    let kind = random.weighted([(.office, 5), (.old, 4), (.home, 2)] as [(Kind, Float)])
                    let h = random.range(6, 11)
                    b.at(0, low, 0) { build(kind, lot, h, true) }
                }
                for x in stride(from: r.x0 + 1, to: r.x1, by: 4) { tree(x, r.z1 - 0.3, y: low + 0.1, size: 0.8) }
            }
        }
        drive([P3(-150, low, 121.4), P3(-149.4, low, 132), P3(-147, low, 139), P3(-142, low, 141.4), P3(-76, low, 141.4), P3(-71, low, 139), P3(-69.4, low, 132), P3(-70, low, 121)], 4, traffic: 0.11, buses: false)
        // Port: sheds, cranes, containers and a liner
        for k in 0..<3 {
            let x = -84 - Float(k) * 21
            b.box(x, low, 147, 18, 3, 5, hex(0xE9DDBE), Skin(.arches, 2, 3, seed: 35))
            b.gable(x, low + 3, 147, 18.6, 1.4, 5.8, hex(0xA9684E), Skin(.tile), ends: hex(0xE9DDBE))
        }
        for (n, x) in [-98, -120, -139].enumerated() as EnumeratedSequence<[Float]> {
            b.at(x, low, 150.4) {
                let c = hex(n == 1 ? 0xE07B22 : 0x2F6FB5)
                for q in [P2(-1.6, -1.2), P2(1.6, -1.2), P2(1.6, 1.2), P2(-1.6, 1.2)] { b.beam(P3(q.x, 0, q.y), P3(q.x, 6.4, q.y), 0.34, c) }
                for z in [-1.2, 1.2] as [Float] { b.beam(P3(-1.6, 3, z), P3(1.6, 3, z), 0.24, c); b.beam(P3(-1.6, 3, z), P3(1.6, 6.4, z), 0.16, c) }
                b.box(0, 6.2, 0, 3.8, 0.5, 3, c, under: true)
                b.beam(P3(0, 6.9, -4), P3(0, 6.9, 9), 0.5, c)
                b.beam(P3(0, 6.6, 0), P3(0, 10, 0), 0.34, c)
                b.beam(P3(0, 9.9, 0), P3(0, 7.1, 8.4), 0.1, dark); b.beam(P3(0, 9.9, 0), P3(0, 7.1, -3.6), 0.1, dark)
                b.box(0, 5.6, 1.6, 1.1, 1, 1, white, Skin(.curtain, 0.5, 0.5))
                b.beam(P3(0, 6.7, 7), P3(0, 3, 7), 0.06, dark); b.box(0, 2.4, 7, 2, 0.8, 0.8, hex(0xC8281E))
            }
        }
        for _ in 0..<46 {
            let (x, z) = (-143 + Float(random.int(0, 4)) * 2.3, 143.8 + Float(random.int(0, 5)) * 1)
            for k in 0..<random.int(1, 3) { b.box(x, low + 0.02 + Float(k) * 0.86, z, 2.1, 0.84, 0.86, hex(random.pick([0xC8281E, 0x2F6FB5, 0x2E8B57, 0xE07B22, 0xD9D5CB, 0x7E3B2E])), Skin(.shed)) }
        }
        b.at(-92, tide, 158.4) {
            func deck(_ e: Float, _ x0: Float, _ x1: Float, _ w: Float) -> [P2] { [P2(x0, w), P2(x1 - 5, w), P2(x1 + e, 0), P2(x1 - 5, -w), P2(x0, -w)] }
            b.prism(deck(0, -19, 19, 2.9), 0, 1.2, hex(0x1F3F6E), top: white)
            b.prism(deck(1.6, -19.4, 19, 3.2), 1.2, 2.8, white, Skin(.porthole, 0.8, 0.8), top: hex(0xC9A87C))
            for k in 0..<4 { b.prism(deck(0, -17.4 + Float(k) * 0.9, 12 - Float(k) * 2.2, 2.7 - Float(k) * 0.16), 2.8 + Float(k), 3.8 + Float(k), white, Skin(.balcony, 0.9, 1, seed: 36), top: hex(0xDDD6C6)) }
            b.slab(Rect(-9, -1.2, -4, 1.2), 6.86, hex(0x45B4CE), Skin(.pool))
            b.taper(Rect(-13.4, -1, -10.6, 1), Rect(-13.8, -0.8, -11.6, 0.8), 6.8, 9.4, hex(0xD0241E), top: dark)
            b.box(4, 6.8, 0, 2.6, 1, 4.6, white, Skin(.ribbon, 0.6, 1))
            b.beam(P3(3, 7.8, 0), P3(3, 10, 0), 0.14, white)
        }
        for x in stride(from: Float(-140), to: -72, by: 11) { light(x, 148, 9, P3(1, 0.8, 0.5) * 0.7); light(x, 131, 9, P3(1, 0.8, 0.5) * 0.35) }
        light(-92, 158, 12, P3(1, 0.85, 0.6) * 0.8)
    }

    /// Plano Inclinado Gonçalves: two yellow cars that balance each other between the two cities.
    private func funicular() {
        let (yellow, blue) = (hex(0xF0D27A), hex(0x2F4F8E))
        func station(_ y: Float, _ z: Float) {
            b.at(-84, y, z) {
                b.box(0, 0, 0, 8.6, 3, 5, yellow, top: hex(0xC9C1AE))
                for x in [-3.7, -1.25, 1.25, 3.7] as [Float] { b.box(x, 0, 2.6, 0.7, 3, 0.4, yellow * 1.04); b.box(x, 0, 2.62, 0.74, 0.5, 0.44, blue) }
                for x in [-2.5, 0, 2.5] as [Float] { b.box(x, 0, 2.52, 1.6, 2.3, 0.06, dark) }
                b.box(0, 2.6, 3, 9.2, 0.24, 1.5, yellow * 1.05, under: true)
                for (k, w) in [8.8, 5, 2.6].enumerated() as EnumeratedSequence<[Float]> { b.box(0, 3 + Float(k) * 0.42, 2.3, w, 0.44, 0.5, yellow * 1.04) }
                for x in [-3.9, 3.9] as [Float] { b.box(x, 3, 2.3, 0.5, 0.9, 0.6, yellow * 1.04) }
            }
        }
        station(0.14, 92.4)
        yard(Rect(-89, 107, -76, 117.4), hex(0xCFC5B2))
        station(low + 0.14, 112.6)
        lettering("PLANO GONÇALVES", -84, low + 4.6, 115.1, size: 0.095, blue)
        for (n, x) in [-86, -82].enumerated() as EnumeratedSequence<[Float]> {
            let (p, q) = (P3(x, 0.1, 95.4), P3(x, low + 0.6, 110))
            for s in [-0.9, 0.9] as [Float] { b.beam(p + P3(s, 0, 0), q + P3(s, 0, 0), 0.24, hex(0x6A6258)) }
            for k in 0..<14 { let c = mix(p, q, Float(k) / 14); b.box(c.x, c.y - 0.2, c.z, 2.3, 0.2, 0.34, hex(0x9A8E7C)) }
            for k in 1..<4 { let c = mix(p, q, Float(k) / 4); b.box(c.x, low, c.z, 2, c.y - low - 0.2, 0.6, stone, Skin(.concrete)) }
            let c = mix(p, q, n == 0 ? 0.3 : 0.62)
            b.box(c.x, c.y - 0.3, c.z + 0.2, 2.1, 0.9, 2.6, hex(0x3A3632))
            b.box(c.x, c.y + 0.6, c.z + 0.2, 2.3, 2, 2.9, hex(0xF2C230), Skin(.curtain, 0.8, 2, seed: 9), top: hex(0xE6E0D0))
            b.box(c.x, c.y + 0.6, c.z + 0.2, 2.36, 0.8, 2.96, hex(0xF2C230))
        }
        plaza(Rect(-88, 115.4, -80, 117), 10, y: low + 0.16)
        light(-84, 116, 8, P3(1, 0.8, 0.45) * 0.8)
        light(-84, 96, 7, P3(1, 0.8, 0.45) * 0.8)
    }

    // MARK: Old town

    private func terreiro() {
        let r = Rect(-123.5, 55.2, -78.5, 96)
        pavement(r, color: hex(0xCBC1AE))
        // Catedral Basílica: a wide front of pale stone with two stubby towers
        b.at(-104.4, 0.14, 71.6, yaw: .pi / 2) {
            b.box(0, 0, -9, 14.6, 7.4, 17, white, Skin(.arches, 2.4, 3.7, seed: 51))
            b.gable(0, 7.4, -9, 15.2, 3.4, 17.4, hex(tile), Skin(.tile), ends: white, turned: true)
            b.box(0, 0, 0, 16, 8.6, 1.8, lioz, Skin(.concrete))
            for x in [-7.6, -4.6, -1.7, 1.7, 4.6, 7.6] as [Float] { b.box(x, 0, 0.95, 0.7, 8.6, 0.4, lioz * 1.1) }
            for y in [4.3, 8.6] as [Float] { b.box(0, y, 0.1, 16.5, 0.35, 2.4, lioz * 1.12, under: true) }
            for (x, w, h) in [(0, 2.1, 3.6), (-3.15, 1.6, 2.9), (3.15, 1.6, 2.9), (-6.1, 1.3, 2.6), (6.1, 1.3, 2.6)] as [(Float, Float, Float)] {
                opening(x, 0, 0.93, w, h, hex(0x4A3222))
                opening(x, 5.2, 0.93, w * 0.8, 2.3, hex(0x3A4A50))
            }
            for (k, w) in [8.4, 6, 3.4].enumerated() as EnumeratedSequence<[Float]> { b.box(0, 8.95 + Float(k) * 1.1, 0.2, w, 1.1, 1.2, lioz, top: lioz * 1.12) }
            for s in [-1, 1] as [Float] {
                disc(s * 4.4, 9.6, 0.86, 1, lioz * 1.14); disc(s * 4.4, 9.6, 0.88, 0.5, lioz * 0.8)
                b.box(s * 6.3, 8.95, 0, 3.4, 2.7, 2.8, lioz, Skin(.arches, 1.7, 2.7, seed: 52))
                b.box(s * 6.3, 11.65, 0, 3.8, 0.3, 3.2, lioz * 1.12, under: true)
                b.taper(Rect(s * 6.3 - 1.7, -1.4, s * 6.3 + 1.7, 1.4), Rect(s * 6.3 - 0.1, -0.1, s * 6.3 + 0.1, 0.1), 11.95, 14.2, lioz * 0.96)
            }
            opening(0, 9.4, 0.84, 1.1, 1.9, hex(0x6A5A44))
            b.beam(P3(0, 12.2, 0.2), P3(0, 14.2, 0.2), 0.18, lioz); b.beam(P3(-0.6, 13.5, 0.2), P3(0.6, 13.5, 0.2), 0.18, lioz)
            for k in 0..<3 { b.box(0, 0, 1.6 + Float(k) * 0.4, 15, 0.42 - Float(k) * 0.14, 0.5, lioz * 0.95) }
        }
        mass(Rect(-122, 64, -103.6, 79.4), 8)
        // Medical school, the first of the country
        b.at(-105, 0.14, 88.4, yaw: .pi / 2) {
            let (wall, trim) = (hex(0xE8C9A8), white)
            b.box(0, 0, -8, 13.4, 5, 16, wall, Skin(.arches, 1.9, 2.5, seed: 53))
            for y in [2.5, 5] as [Float] { b.box(0, y, -8, 13.8, 0.25, 16.4, trim, under: true) }
            b.gable(0, 5.25, -8, 14.2, 2, 16.8, hex(tile), Skin(.tile), hip: 4, turned: true)
            b.box(0, 0, 0.3, 5.4, 5.6, 0.8, trim, Skin(.arches, 1.8, 2.8, seed: 54))
            for x in [-2.5, -0.9, 0.9, 2.5] as [Float] { b.cylinder(x, 0, 0.95, 0.24, 0.2, 5.2, trim, n: 8) }
            b.gable(0, 5.6, 0.4, 6.2, 1.5, 1.2, trim)
        }
        mass(Rect(-121, 82, -105, 95), 5)
        church(-117.4, 61.4, width: 6, depth: 6, height: 5, hex(0xF0DFA8), spire: hex(0xE9E3D3))
        for (k, x) in [-112.4, -107.6, -102.8, -98.2].enumerated() as EnumeratedSequence<[Float]> { townhouse(Rect(x, 56, x + 4.4, 61.6), [3, 2, 3, 2][k], hex([0xC9574A, 0x7FB2A6, 0xE8B04A, 0x86A9C7][k])) }
        church(-89, 63, width: 8.4, depth: 7, height: 6, white, trim: hex(0xC9A86A), spire: hex(0xDCD4C2))
        for (k, x) in [-83.8].enumerated() as EnumeratedSequence<[Float]> { townhouse(Rect(x, 56, x + 4.6, 62), 3 - k, hex(0xE7A9A1)) }
        // Square: iron fountain, mosaic, palms, capoeira and acarajé
        let c = P2(-90.6, 76.4)
        for k in 0..<36 {
            let (a, e) = (-Float(k) / 36 * tau, -Float(k + 1) / 36 * tau)
            func at(_ t: Float, _ q: Float) -> P3 { P3(c.x + cosf(t) * q, 0.18, c.y + sinf(t) * q) }
            b.quad(at(a, 7.4), at(e, 7.4), at(e, 4), at(a, 4), white, Skin(.waves), uv: [P2(-a * 7, 1), P2(-e * 7, 1), P2(-e * 7, 0), P2(-a * 7, 0)])
        }
        b.cylinder(c.x, 0.17, c.y, 3, 3, 0.5, stone, n: 24, top: hex(0x4FA6BC), roof: Skin(.pool))
        let bronze = hex(0x3F5A4C)
        b.cylinder(c.x, 0.5, c.y, 0.6, 0.35, 1.5, bronze, n: 12); b.cylinder(c.x, 1.9, c.y, 0.3, 1.7, 0.4, bronze, n: 16, top: hex(0x4FA6BC), roof: Skin(.pool))
        b.cylinder(c.x, 2.2, c.y, 0.3, 0.2, 1.2, bronze, n: 10); b.cylinder(c.x, 3.3, c.y, 0.2, 0.9, 0.3, bronze, n: 14)
        figure(c.x, 3.6, c.y, 1.5, bronze, arms: 1.4)
        for k in 0..<4 { let a = Float(k) * .pi / 2 + 0.78; b.cylinder(c.x + cosf(a) * 1.7, 0.6, c.y + sinf(a) * 1.7, 0.09, 0.03, 1.5, white, Skin(.jet, 9, 9), n: 6) }
        for (x, z) in [(-100, 67), (-81, 67), (-100, 86.6), (-81, 84)] as [(Float, Float)] {
            b.cylinder(x, 0.14, z, 2, 2, 0.3, lioz, n: 16, top: Paint.grass, roof: Skin(.grass))
            palm(x, z, y: 0.3, size: 1.7); tree(x + 0.9, z + 0.7, y: 0.3, size: 0.8, bloom: 0.5)
        }
        for (x, z) in [(-96, 88), (-92.6, 90.4), (-81.6, 73)] as [(Float, Float)] { baiana(x, z) }
        plaza(Rect(-100, 65, -80, 86), 74)
        roda(-95.6, 83.4, 0.17)
        balustrade(P3(-103, 0.14, 95.6), P3(-89.4, 0.14, 95.6))
        light(c.x, c.y, 13, P3(1, 0.78, 0.46) * 0.95)
        light(-101, 72, 10, P3(1, 0.8, 0.5) * 0.9)
        light(-102, 89, 8, P3(1, 0.8, 0.5) * 0.8)
        light(-89, 65, 8, P3(1, 0.8, 0.5) * 0.7)
    }

    /// Circle of capoeira with two players in white.
    private func roda(_ x: Float, _ z: Float, _ y: Float) {
        for k in 0..<18 {
            let a = Float(k) / 18 * tau
            let p = P2(x + cosf(a) * 1.7, z + sinf(a) * 1.7)
            folk(Rect(p.x - 0.05, p.y - 0.05, p.x + 0.05, p.y + 0.05), 1, { _ in y }, k % 3 == 0 ? [0xF2C230] : [0xEDEBE2])
            if k < 3 { b.beam(P3(p.x, y, p.y), P3(p.x + 0.12, y + 0.9, p.y + 0.1), 0.05, hex(0x7A5532)) }
        }
        figure(x - 0.35, y, z, 0.5, white, yaw: 1.2, arms: 1)
        b.at(x + 0.4, y, z, yaw: 0.5) { b.beam(P3(0, 0.05, 0), P3(0.1, 0.3, 0), 0.1, white); b.beam(P3(0.1, 0.3, 0), P3(-0.5, 0.52, 0.1), 0.07, white); b.beam(P3(0.1, 0.3, 0), P3(0.3, 0.6, 0), 0.07, white) }
    }

    private func saoFrancisco() {
        let r = Rect(-123.5, 8.2, -78.5, 45)
        pavement(r, color: hex(0xC9BEA9))
        church(-103.4, 36.4, width: 15.4, depth: 26, height: 8.6, white, trim: hex(0xC79E62), spire: hex(0x9FC0CC), domed: false)
        b.at(-103.4, 0.14, 37.1) {
            // Sandstone portals and scrolls
            for (x, w, h) in [(0, 2, 4), (-2.8, 1.4, 3.1), (2.8, 1.4, 3.1)] as [(Float, Float, Float)] {
                b.box(x, 0, 0, w + 0.7, h + 0.7, 0.2, hex(0xC79E62)); opening(x, 0, 0.12, w, h, hex(0x4E6A48))
            }
            for s in [-1, 1] as [Float] { disc(s * 3.4, 9.7, 0, 1, hex(0xC79E62)); disc(s * 3.4, 9.7, 0.03, 0.5, white) }
            disc(0, 9.8, 0.06, 0.8, hex(0xC79E62)); disc(0, 9.8, 0.1, 0.45, hex(0x3A4A50))
        }
        // Third Order: a front carved all over
        let ochre = hex(0xC9975A)
        b.box(-86.4, 0.14, 23.8, 11, 6, 20, white, Skin(.arches, 2.2, 3, seed: 56))
        b.gable(-86.4, 6.14, 23.8, 11.6, 2.4, 20.6, hex(tile), Skin(.tile), ends: white, turned: true)
        b.at(-86.4, 0.14, 34.2) {
            b.box(0, 0, 0, 9.4, 7, 1, ochre, Skin(.concrete))
            for y in [3.3, 7] as [Float] { b.box(0, y, 0.1, 9.9, 0.35, 1.4, ochre * 1.14, under: true) }
            for x in [-4.4, -2.4, 2.4, 4.4] as [Float] { b.box(x, 0, 0.55, 0.6, 7, 0.4, ochre * 1.12) }
            for _ in 0..<120 {
                let (x, y) = (random.range(-4, 4), random.range(3.8, 6.8))
                b.box(x, y, 0.55, random.range(0.16, 0.42), random.range(0.14, 0.36), random.range(0.1, 0.36), ochre * random.range(0.86, 1.2))
            }
            opening(0, 0, 0.53, 1.8, 2.9, hex(0x2E5A44)); opening(-3.3, 0, 0.53, 1.1, 2.3, hex(0x2E5A44)); opening(3.3, 0, 0.53, 1.1, 2.3, hex(0x2E5A44))
            figure(0, 4, 0.7, 1.9, lioz)
            for (k, w) in [8.4, 6.2, 4, 1.9].enumerated() as EnumeratedSequence<[Float]> {
                b.box(0, 7.35 + Float(k) * 0.72, 0, w, 0.72, 0.8, ochre * (1 + Float(k % 2) * 0.1), top: ochre * 0.7)
                for s in [-1, 1] as [Float] { b.dome(s * w / 2, 7.35 + Float(k) * 0.72, 0.1, 0.42, 0.9, 0.42, ochre * 1.12, n: 7, rows: 3) }
            }
            b.beam(P3(0, 10.2, 0), P3(0, 12.2, 0), 0.2, ochre); b.beam(P3(-0.6, 11.5, 0), P3(0.6, 11.5, 0), 0.2, ochre)
        }
        // Cloister lined with blue tiles
        let (x0, x1, z0, z1): (Float, Float, Float, Float) = (-122.5, -112, 10, 35)
        for q in [Rect(x0, z0, x0 + 2.6, z1), Rect(x0, z0, x1, z0 + 3), Rect(x0, z1 - 3, x1, z1)] {
            b.box(q.cx, 0.14, q.cz, q.w, 4.6, q.d, white, Skin(.arches, 1.5, 2.3, seed: 57))
            b.gable(q.cx, 4.74, q.cz, q.w + 0.5, 0.9, q.d + 0.5, hex(tile), Skin(.tile), hip: 1, turned: q.d > q.w)
        }
        b.slab(Rect(x0 + 2.6, z0 + 3, x1, z1 - 3), 0.18, Paint.grass, Skin(.grass))
        for z in stride(from: z0 + 3.6, to: z1 - 4, by: 2) { b.box(x0 + 2.66, 0.2, z + 0.6, 0.1, 1.1, 1.5, hex(0x3E74B8)); b.box(x0 + 2.72, 0.5, z + 0.6, 0.06, 0.5, 0.8, hex(0xDCE8F2)) }
        for x in stride(from: x0 + 3.4, to: x1 - 1, by: 2) { b.box(x + 0.6, 0.2, z0 + 3.06, 1.5, 1.1, 0.1, hex(0x3E74B8)); b.box(x + 0.6, 0.5, z0 + 3.12, 0.8, 0.5, 0.06, hex(0xDCE8F2)) }
        b.cylinder((x0 + x1 + 2.6) / 2, 0.18, 22.5, 1.2, 1.2, 0.7, stone, n: 12, roof: Skin(.pool))
        mass(Rect(-109, 11, -96, 37), 8); mass(Rect(-92, 14, -81, 34), 6)
        // Stone cross of the square
        for k in 0..<3 { b.box(-103.4, 0.14 + Float(k) * 0.3, 42, 2.8 - Float(k) * 0.7, 0.3, 2.8 - Float(k) * 0.7, stone) }
        b.beam(P3(-103.4, 1, 42), P3(-103.4, 5.6, 42), 0.4, lioz); b.beam(P3(-104.8, 4.4, 42), P3(-102, 4.4, 42), 0.4, lioz)
        plaza(Rect(-119, 38.4, -80, 44.4), 40)
        for x in [-119, -112, -94, -80.4] as [Float] { palm(x, 41.6, size: 1.35) }
        baiana(-93, 40.4)
        light(-103.4, 40.6, 12, P3(1, 0.78, 0.44)); light(-86.4, 37, 9, P3(1, 0.74, 0.4)); light(-116, 22, 8, P3(1, 0.85, 0.6) * 0.6)
    }

    private func pelourinho() {
        let r = Rect(-180, 55.2, -134.5, 96)
        let peak: Float = 6.4
        func rise(_ z: Float) -> Float { mix(peak, 0.14, clamp((z - 63) / 30)) }
        let cobble = hex(0x94897A)
        for (z0, z1) in [(r.z0, 63), (63, 93), (93, r.z1)] as [(Float, Float)] {
            let (y0, y1) = (rise(z0), rise(z1))
            b.quad(P3(r.x0, y1, z1), P3(r.x1, y1, z1), P3(r.x1, y0, z0), P3(r.x0, y0, z0), cobble, Skin(.paving), uv: [P2(r.x0, z1), P2(r.x1, z1), P2(r.x1, z0), P2(r.x0, z0)])
            b.quad(P3(r.x1, 0, z1), P3(r.x1, 0, z0), P3(r.x1, y0, z0), P3(r.x1, y1, z1), stone, Skin(.concrete))
            b.quad(P3(r.x0, 0, z0), P3(r.x0, 0, z1), P3(r.x0, y1, z1), P3(r.x0, y0, z0), stone, Skin(.concrete))
        }
        b.quad(P3(r.x1, 0, r.z0), P3(r.x0, 0, r.z0), P3(r.x0, peak, r.z0), P3(r.x1, peak, r.z0), stone, Skin(.concrete))
        // Top of the slope: the blue house of Jorge Amado between its neighbours
        let top: [(Float, Float, Int, Int)] = [
            (-179.4, 4.6, 3, 0xE8B04A), (-174.6, 4.4, 2, 0xE7A9A1), (-170, 4.6, 3, 0x9DB88A), (-158, 5.4, 3, 0xF0D98A), (-152.4, 4.4, 2, 0xD96F4E), (-147.8, 4.4, 3, 0xEDE7DB), (-143.2, 4.2, 2, 0x7FB2A6), (-138.8, 4, 3, 0xD98AA0),
        ]
        for (x, w, floors, c) in top { townhouse(Rect(x, 56.2, x + w, 62), floors, hex(c), y: peak) }
        let blue = hex(0x3F7FC4)
        townhouse(Rect(-165.2, 56, -158.4, 64), 5, blue, y: peak, trim: white)
        for x in [-163.6, -161.8, -160] as [Float] { opening(x, peak, 64.05, 1.1, 1.9, hex(0x2E3A44)); b.box(x, peak + 2.05, 64.2, 1.5, 0.12, 0.5, white, under: true); b.box(x, peak + 4.2, 64.2, 1.5, 0.12, 0.5, white, under: true) }
        // West side: houses that step down and the blue church of the Rosário
        let side: [(Float, Float, Int, Int)] = [(63.4, 4.4, 3, 0xD96F4E), (68, 4.2, 3, 0xF0E2C0), (84.8, 4.2, 3, 0xE8B04A), (89.2, 4.6, 2, 0xC9574A)]
        for (z, d, floors, c) in side { townhouse(Rect(-179.4, z, -172.6, z + d), floors, hex(c), y: rise(z + d) - 0.1) }
        church(-171.4, 78.4, yaw: .pi / 2, y: rise(83), width: 10.6, depth: 8, height: 7, hex(0x5E9ED6), trim: white, spire: hex(0xF0E9D6), domed: true)
        b.at(-170.7, rise(83), 78.4, yaw: .pi / 2) {
            for x in [0, -1.9, 1.9] as [Float] { b.box(x, 0, 0, 1.5, x == 0 ? 3.4 : 2.7, 0.16, white); opening(x, 0, 0.1, 1.05, x == 0 ? 2.9 : 2.2, hex(0x2E5A44)) }
            for x in [-1.7, 0, 1.7] as [Float] { b.box(x, 4.1, 0, 1.3, 2.2, 0.14, white); opening(x, 4.2, 0.1, 0.9, 1.8, hex(0x3A4A50)) }
        }
        // Far side of the triangle, seen from the back
        for k in 0..<6 {
            let t = Float(k) / 6
            let (x, z) = (mix(-156, -147, t), mix(66, 91.6, t))
            let (w, h) = (Float(4.4), Float([2, 3, 2, 3, 2, 3][k]) * 1.05)
            let color = hex([0x86A9C7, 0xE8B04A, 0xE7A9A1, 0x9DB88A, 0xEDE7DB, 0xD96F4E][k])
            b.at(x, rise(z + 2) - 0.1, z, yaw: 0.34) {
                b.box(2.6, 0, 0, 5.2, h, w, color, Skin(.arches, 0.86, 1.05, seed: random.byte()))
                for y in [0, h] { b.box(2.6, y, 0, 5.4, 0.16, w + 0.12, white, under: true) }
                b.gable(2.6, h + 0.16, 0, 5.6, 1.2, w + 0.3, hex(random.pick(Paint.roofs)), Skin(.tile), ends: color, turned: true)
            }
            mass(Rect(x, z - 2, x + 5, z + 2), rise(z) + h)
            guard k > 0 else { continue }
            let back = Rect(x + 6.6, z - 2.2, -135.4, z + 1.9)
            townhouse(back, [2, 1, 2, 1, 2, 1][k], hex(pastel[(k * 5 + 1) % 12]), y: rise(back.z1) - 0.1)
        }
        // Drum parade in green, yellow, red and black
        let drum: [Int] = [0x2E9E4F, 0xF2C230, 0xD0241E]
        for row in 0..<8 {
            for k in 0..<5 {
                let (x, z) = (-166.2 + Float(k) * 1.5 + Float(row) * 0.5, 71 + Float(row) * 1.9)
                let y = rise(z)
                b.box(x, y, z - 0.2, 0.34, 0.84, 0.26, hex((k + row) % 3 == 0 ? 0xF2C230 : 0xF4F1E8)); b.box(x, y + 0.84, z - 0.2, 0.22, 0.24, 0.22, hex(skins[(k * 3 + row) % skins.count]), top: hex(drum[(k + row) % 3]))
                for j in 0..<3 { b.cylinder(x, y + 0.12 + Float(j) * 0.13, z + 0.28, 0.33, 0.33, 0.13, hex(drum[j]), n: 10, top: hex(0xF6F0E0)) }
            }
        }
        for (x, z, c) in [(-166.6, 69, 0x2E9E4F), (-163.4, 69, 0xF2C230), (-160.2, 69, 0xD0241E)] as [(Float, Float, Int)] {
            b.beam(P3(x, rise(z), z), P3(x, rise(z) + 2.6, z), 0.07, hex(0x7A5532))
            for e in [0.02, -0.02] as [Float] { let y = rise(z) + 1.2; let q = [P3(x, y, z + e), P3(x + 1.5, y, z + e), P3(x + 1.5, y + 1.3, z + e), P3(x, y + 1.3, z + e)]; e > 0 ? b.quad(q[0], q[1], q[2], q[3], hex(c)) : b.quad(q[1], q[0], q[3], q[2], hex(c)) }
        }
        for z in stride(from: Float(66), to: 94, by: 2) { plaza(Rect(-169, z, mix(-158, -150, (z - 66) / 28), z + 1.6), 5, y: rise(z + 0.8)) }
        // Bunting from side to side
        for (n, z) in [70, 86].enumerated() as EnumeratedSequence<[Float]> {
            let (p, q) = (P3(-171, rise(z) + 5.6, z), P3(mix(-154.4, -148, Float(n)), rise(z) + 3.4, z + 2))
            for k in 0..<18 {
                let t = Float(k) / 18
                let c = mix(p, q, t) - P3(0, sinf(t * .pi) * 1.5, 0)
                b.tri(c, c + P3(0.35, -0.6, 0), c + P3(0.7, 0, 0), hex(bright[k % 6])); b.tri(c + P3(0.7, 0, 0), c + P3(0.35, -0.6, 0), c, hex(bright[k % 6]))
            }
        }
        for (x, z) in [(-168.6, 74), (-158.6, 68.4), (-151, 88), (-168, 90)] as [(Float, Float)] { b.beam(P3(x, rise(z), z), P3(x, rise(z) + 2.2, z), 0.1, dark); b.box(x, rise(z) + 2.2, z, 0.32, 0.45, 0.32, hex(0xFFE2B0), Skin(.lantern)) }
        baiana(-155.4, 80, y: rise(81)); baiana(-166.8, 88.4, y: rise(89.4))
        balustrade(P3(-179.4, 0.14, 95.6), P3(-135, 0.14, 95.6))
        light(-158, 68, 13, P3(1, 0.76, 0.46) * 2.4); light(-161, 80, 13, P3(1, 0.76, 0.46) * 1.7); light(-156, 89, 11, P3(1, 0.76, 0.46) * 1.2); light(-171, 78, 11, P3(1, 0.78, 0.5) * 1.8)
        folk(Rect(-177, 82, -153, 94), 70, { rise($0) }, bright); folk(Rect(-172, 66, -158, 70), 24, { rise($0) }, bright)
    }

    // MARK: Itapagipe

    private func bonfim() {
        // Hill with its wall, ramp and stairs
        let (hall, top) = (Rect(-196, 126.5, -160, 158), low + 6)
        b.taper(Rect(hall.x0 - 6, hall.z0 - 3, hall.x1 + 6, hall.z1 + 8), hall, low, top - 0.8, hex(0x5E8A42), Skin(.leaf), top: hex(0x5E8A42))
        b.box(hall.cx, top - 1, hall.cz, hall.w, 1, hall.d, white, top: hex(0xD2C8B6), roof: Skin(.paving))
        for k in 0..<14 { let t = Float(k) / 14; b.box(-178, mix(top, low, t) - 0.46, 158.3 + t * 8, 9 + t * 3, 0.46, 0.7, lioz) }
        for s in [-1, 1] as [Float] { b.beam(P3(-178 + s * 4.8, top + 0.3, 158), P3(-178 + s * 6.4, low + 0.4, 166), 0.5, white) }
        below {
            church(-178, 149, y: top, width: 14, depth: 19, height: 8, white, trim: hex(0xE0C98C), spire: hex(0xF1EAD6), domed: true)
        }
        b.at(-178, top, 150) {
            for (x, w, h) in [(0, 1.8, 3.4), (-2.4, 1.3, 2.7), (2.4, 1.3, 2.7)] as [(Float, Float, Float)] { b.box(x, 0, 0, w + 0.5, h + 0.4, 0.14, hex(0xE0C98C)); opening(x, 0, 0.1, w, h, hex(0x3E6A8E)) }
            for x in [-2.4, 0, 2.4] as [Float] { b.box(x, 4.6, 0, 1.7, 2.6, 0.14, hex(0xE0C98C)); opening(x, 4.7, 0.1, 1.2, 2.2, hex(0x3E5A72)) }
        }
        // Parish houses on both sides
        for (n, r) in [Rect(-194.6, 131, -188.4, 146), Rect(-167.6, 131, -161.4, 146)].enumerated() { below { townhouse(r, 2, hex(n == 0 ? 0xF0D98A : 0xBFD8E6), y: top) } }
        // Railings covered with ribbons
        let rail = [P3(hall.x1 - 0.4, top, hall.z0 + 4), P3(hall.x1 - 0.4, top, hall.z1 - 0.4), P3(-172.8, top, hall.z1 - 0.4)]
        for (p, q) in [(rail[1], rail[0]), (rail[2], rail[1]), (P3(hall.x0 + 0.4, top, hall.z1 - 0.4), P3(-183.2, top, hall.z1 - 0.4))] {
            let n = Int(simd_distance(p, q) / 0.24)
            let d = simd_normalize(q - p)
            b.beam(p + P3(0, 1.3, 0), q + P3(0, 1.3, 0), 0.12, dark); b.beam(p + P3(0, 0.4, 0), q + P3(0, 0.4, 0), 0.1, dark)
            for k in 0..<n {
                let c = p + d * (Float(k) * 0.24)
                if k % 10 == 0 { b.box(c.x, top, c.z, 0.2, 1.6, 0.2, white) }
                let (h, w) = (random.range(0.5, 1), d * 0.17)
                let color = hex(random.pick([0xE23B2E, 0xF2C230, 0x2F8FD0, 0x3EA55A, 0xF07B2A, 0xE8609A, 0xF4F1E8, 0x8E4FA8, 0x6FC4E0]))
                b.quad(P3(c.x, top + 1.3 - h, c.z), P3(c.x, top + 1.3 - h, c.z) + w, P3(c.x, top + 1.34, c.z) + w, P3(c.x, top + 1.34, c.z), color)
                b.quad(P3(c.x, top + 1.3 - h, c.z) + w, P3(c.x, top + 1.3 - h, c.z), P3(c.x, top + 1.34, c.z), P3(c.x, top + 1.34, c.z) + w, color)
            }
        }
        for x in [-193, -187, -169, -163] as [Float] { palm(x, 155, y: top, size: 1.7) }
        for x in [-190, -184, -172, -166] as [Float] { palm(x, 164.4, y: low + 1, size: 1.5) }
        for (x, c) in [(-186, 0xF2C230), (-170, 0xE23B2E)] as [(Float, Int)] { add(.stall, Instance(x, top, 154.4, tint: hex(c))) }
        baiana(-190, 152.4, y: top); baiana(-165.4, 152, y: top)
        plaza(Rect(-187, 151.4, -169, 157), 44, y: top + 0.02)
        light(-178, 154, 13, P3(1, 0.82, 0.46) * 1.15); light(-178, 164, 10, P3(1, 0.8, 0.5) * 0.7)
        for x in [-190, -166] as [Float] { light(x, 152, 8, P3(1, 0.8, 0.5) * 0.7) }
        // Square and green around the hill, and the road to the point
        b.cap(City.curve([P2(-214, 187), P2(-205, 192), P2(-198, 196), P2(-189, 199.6), P2(-181, 198), P2(-175.6, 190), P2(-169.6, 180.6), P2(-161.6, 171.4), P2(-153.6, 163.4), P2(-153.6, 125), P2(-160, 124), P2(-205, 124), P2(-205, 162), P2(-226, 164), P2(-226, 180)], 2), low + 0.03, hex(0x7FA04E), Skin(.grass))
        yard(Rect(-193, 166.6, -163, 172), hex(0xD2C8B6))
        drive([P3(-149.6, low + 0.05, 122), P3(-150.4, low + 0.05, 152), P3(-154.6, low + 0.05, 159.4), P3(-163, low + 0.05, 167.4), P3(-171.6, low + 0.05, 176), P3(-177, low + 0.05, 183), P3(-182, low + 0.05, 184.6)], 4, traffic: 0.1, buses: false, lamps: false)
        for (x, z) in [(-201, 131), (-201, 140), (-201, 150), (-156, 130), (-156.4, 142), (-157, 152), (-200, 160), (-205, 166), (-172, 175), (-165, 173.6), (-183, 176)] as [(Float, Float)] { tree(x, z, y: low, size: 1.4, bloom: 0.3) }
        plaza(Rect(-190, 167, -166, 171.6), 26, y: low + 0.16)
        // Low houses of the peninsula
        below {
            for r in [Rect(-229, 125, -207, 142), Rect(-229, 146, -206, 162)] {
                yard(r)
                lots(r.grown(-0.6), 5) { lot in b.at(0, low, 0) { build(random.chance(0.8) ? .house : .shop, lot, 3, true) } }
            }
        }
        for _ in 0..<36 { tree(random.range(-228, -204), random.range(163, 176), y: low, size: 1.2) }
    }

    private func humaita() {
        // Fort of Monte Serrat: low walls and six round turrets
        let c = P2(-203, 176)
        b.cylinder(c.x, low, c.y, 11, 8.6, 1.8, hex(0x5E8A42), Skin(.leaf), n: 24)
        let ring = (0..<6).map { k -> P2 in let a = -Float(k) / 6 * tau + 0.3; return c + P2(cosf(a), sinf(a)) * 7 }
        b.prism(ring, low + 1.6, low + 5, white, Skin(.concrete), top: hex(0xC9BCA2), roof: Skin(.paving))
        for p in ring {
            b.cylinder(p.x, low + 1.6, p.y, 1.5, 1.4, 4.4, white, n: 12)
            b.cylinder(p.x, low + 6, p.y, 1.6, 1.6, 0.25, stone, n: 12)
            b.dome(p.x, low + 6.25, p.y, 1.4, 1.2, 1.4, white, n: 12, rows: 4)
            b.box(p.x, low + 7.4, p.y, 0.3, 0.4, 0.3, stone)
        }
        b.box(c.x, low + 5, c.y, 6, 1.8, 4.4, white, Skin(.arches, 1.5, 1.8, seed: 61)); b.gable(c.x, low + 6.8, c.y, 6.6, 1.3, 5, hex(tile), Skin(.tile), hip: 1.6)
        flag(c.x - 2.6, low + 6.6, c.y - 2, 3.4, 2)
        // Point with its little church, monastery and light
        yard(Rect(-195, 187, -180, 196), hex(0xCFC5B2))
        below { church(-189.6, 192, y: low + 0.14, width: 5.4, depth: 7, height: 3.4, towers: 1, white, trim: lioz, spire: white) }
        b.box(-189.6, low + 0.14, 193.4, 5, 2, 2, white, Skin(.arches, 1.66, 2, seed: 62)); b.gable(-189.6, low + 2.14, 193.4, 5.4, 0.7, 2.4, hex(tile), Skin(.tile))
        below { townhouse(Rect(-186.2, 186.4, -181, 191), 2, white, y: low + 0.14) }
        b.cylinder(-181, low, 195.4, 0.9, 0.6, 5.4, white, n: 12); b.cylinder(-181, low + 2, 195.4, 0.86, 0.76, 1.2, hex(0xC8281E), n: 12)
        b.cylinder(-181, low + 5.4, 195.4, 0.9, 0.9, 0.2, dark, n: 12); b.cylinder(-181, low + 5.6, 195.4, 0.45, 0.45, 0.7, hex(0xFFE6A0), Skin(.lantern), n: 8); b.dome(-181, low + 6.3, 195.4, 0.55, 0.5, 0.55, hex(0xC8281E), n: 8, rows: 3)
        rocks([P2(-214, 187), P2(-204, 195), P2(-196, 200), P2(-188, 202), P2(-179, 200), P2(-173, 192)], 1.6, 60)
        for (x, z) in [(-194, 195), (-185, 194.6), (-178.6, 190), (-196, 186), (-191, 181)] as [(Float, Float)] { palm(x, z, y: low, size: 1.4) }
        plaza(Rect(-194, 194.6, -183, 197.4), 26, still: true, y: low + 0.1)
        for k in 0..<5 { boat(-170 + Float(k) * 4.4, 189 - Float(k) * 4 + random.range(-1, 1), random.range(0, 1), hex(bright[k])) }
        sands(City.curve([P2(-173.4, 190), P2(-168, 181), P2(-160, 172), P2(-152, 164), P2(-147, 157.4)], 3), width: 8, parasols: 0.7, people: 0.8)
        light(-189, 195, 10, P3(1, 0.78, 0.46) * 0.9); light(c.x + 4, c.y + 6, 11, P3(1, 0.78, 0.46) * 0.8); light(-181, 197, 7, P3(1, 0.9, 0.6))
    }

    /// Sand along a line of the lower city, narrow at its ends, with parasols, people and surf.
    private func sands(_ line: [P2], width: Float, parasols: Float, people: Float, surf: Float = 7) {
        let color = hex(0xEAD7AC)
        var run: [Float] = [0]
        for i in 1..<line.count { run.append(run[i - 1] + simd_distance(line[i - 1], line[i])) }
        let total = run[line.count - 1]
        let side = City.beside(line, 1)
        let wide = run.map { width * mix(0.1, 1, smooth(0, min(14, total * 0.3), min($0, total - $0))) }
        func at(_ i: Int, _ share: Float, _ more: Float, _ y: Float) -> P3 { let q = line[i] + (side[i] - line[i]) * (wide[i] * share + more); return P3(q.x, y, q.y) }
        func band(_ a: (Float, Float, Float), _ c: (Float, Float, Float), _ color: P3, _ skin: Skin) {
            for i in 0..<(line.count - 1) {
                b.quad(at(i, c.0, c.1, c.2), at(i + 1, c.0, c.1, c.2), at(i + 1, a.0, a.1, a.2), at(i, a.0, a.1, a.2), color, skin, uv: [P2(run[i], 1), P2(run[i + 1], 1), P2(run[i + 1], 0), P2(run[i], 0)])
            }
        }
        band((0, -0.4, low + 0.12), (0.7, 0, tide + 0.5), color, Skin(.sand))
        band((0.7, 0, tide + 0.5), (1, 1.6, tide - 0.2), color * 0.88, Skin(.sand))
        band((1, -0.8, tide + 0.05), (1, surf, tide + 0.03), hex(0x3A9AA2), Skin(.surf))
        for i in 0..<(line.count - 1) where wide[i] > width * 0.5 {
            let long = run[i + 1] - run[i]
            for _ in 0..<Int(long * parasols + random.unit()) {
                let t = random.range(0.1, 0.64)
                let c = mix(at(i, t, 0, mix(low + 0.12, tide + 0.5, t / 0.7)), at(i + 1, t, 0, mix(low + 0.12, tide + 0.5, t / 0.7)), random.unit())
                add(.parasol, Instance(c.x, c.y, c.z, yaw: random.range(0, tau), tint: hex(random.pick(bright)), scale: random.range(1, 1.25)))
            }
            for t in [0.2, 0.5] as [Float] where random.unit() < long * people * 0.2 {
                let c = at(i, t, 0, mix(low + 0.12, tide + 0.5, t / 0.7))
                plaza(Rect(c.x - 2.4, c.z - 1, c.x + 2.4, c.z + 1), 7, still: random.chance(0.6), y: c.y)
            }
        }
    }

    // MARK: From the center to Vitória

    private func unhao() {
        yard(Rect(5.4, 110, 36.6, 133.7), hex(0xCBBFA8))
        let blue = hex(0x3E6A9E)
        below {
            townhouse(Rect(17, 111.6, 31.6, 121), 4, white, y: low + 0.14)
            church(10.4, 121.4, y: low + 0.14, width: 5.4, depth: 8, height: 3.8, towers: 1, white, trim: lioz, spire: white)
        }
        for k in 0..<9 { b.box(18.6 + Float(k) * 1.45, low + 2.5, 121.06, 0.7, 1.3, 0.08, blue, Skin(.shutter, 0.7, 1.3)) }
        b.box(24.3, low + 0.14, 122.2, 3, 1.6, 2.4, white, top: hex(0xCBBFA8)); for k in 0..<5 { b.box(24.3, low + 0.14, 123.6 + Float(k) * 0.4, 3, 1.4 - Float(k) * 0.28, 0.4, lioz) }
        // Sheds of the old mill by the water
        for (r, h) in [(Rect(18, 127.4, 35.6, 132), 2.6), (Rect(6.4, 128, 12.6, 132.6), 2.2)] as [(Rect, Float)] {
            b.box(r.cx, low + 0.14, r.cz, r.w, h, r.d, white, Skin(.arches, 1.75, h, seed: 63))
            b.gable(r.cx, low + 0.14 + h, r.cz, r.w + 0.6, 1.5, r.d + 0.6, hex(tile), Skin(.tile), ends: white)
        }
        pier(15.4, 133, 149, 2.2)
        b.box(15.4, tide + 1.14, 149.6, 6, 0.2, 4, hex(0xA98C64), Skin(.shed), roof: Skin(.shed), under: true)
        for (k, x) in [13.4, 17.4].enumerated() as EnumeratedSequence<[Float]> { boat(x + (k == 0 ? -2 : 2), 141 + Float(k) * 3, .pi / 2, k == 0 ? white : hex(0x2F6FB5), long: 3.2, cabin: true) }
        // Jazz at dusk
        b.box(12.6, low + 0.14, 125.2, 4.6, 0.5, 2.6, dark)
        for (k, x) in [11, 12.4, 13.8].enumerated() as EnumeratedSequence<[Float]> { figure(x, low + 0.64, 125, 0.55, hex([0xC8281E, 0x2B2E33, 0xF2C230][k]), arms: 0.7, face: hex(0x5A3A28)) }
        for x in [10.4, 14.8] as [Float] { b.beam(P3(x, low, 124), P3(x, low + 2.8, 124), 0.12, dark); b.box(x, low + 2.6, 124.2, 0.4, 0.4, 0.3, hex(0xE070FF), Skin(.neon)) }
        b.beam(P3(10.4, low + 2.7, 124), P3(14.8, low + 2.7, 124), 0.14, dark)
        // Sculptures along the shore
        b.cap([P2(38.6, 116), P2(45, 109.8), P2(57, 108.6), P2(73, 108), P2(73, 103.6), P2(38.6, 103.6)], low + 0.04, Paint.grass, Skin(.grass))
        for (k, x) in stride(from: Float(41), to: 62, by: 5).enumerated() {
            let z: Float = 107.4 - (k == 0 ? 0 : 1)
            let c = hex([0xD0241E, 0xF2C230, 0x2B2E33, 0x2F6FB5, 0xD0241E][k % 5])
            switch k % 3 {
            case 0: b.beam(P3(x, low, z), P3(x + 1.4, low + 3, z), 0.5, c); b.beam(P3(x + 1.4, low + 3, z), P3(x + 2, low, z), 0.5, c)
            case 1: b.at(x, low + 1.6, z) { b.dome(0, 0, 0, 0.9, 0.9, 0.9, c, n: 12, rows: 4); b.cylinder(0, -1.6, 0, 0.3, 0.9, 1.6, c, n: 12) }
            default: b.box(x, low, z, 0.7, 2.8, 0.7, c); b.box(x + 0.5, low + 1.6, z, 1.6, 0.6, 0.6, c)
            }
        }
        for (x, z) in [(7, 113), (14.6, 112), (34.6, 113), (34.6, 124), (7, 125.6)] as [(Float, Float)] { palm(x, z, y: low + 0.1, size: 1.35) }
        plaza(Rect(9, 126.6, 17, 128), 26, still: true, y: low + 0.16)
        plaza(Rect(16.6, 124.4, 34, 127), 20, y: low + 0.16)
        plaza(Rect(13, 148, 18, 151), 8, still: true, y: tide + 1.36)
        light(12.6, 126, 8, P3(1, 0.5, 0.95)); light(24, 123, 11, P3(1, 0.78, 0.46)); light(27, 133, 9, P3(1, 0.78, 0.46) * 0.8)
        rocks([P2(39, 116), P2(46, 111.4), P2(60, 110), P2(76, 109.8), P2(92, 110.6), P2(110, 110.4)], 1.4, 80)
    }

    private func castroAlves() {
        let r = Rect(-5.5, 55.2, 21, 96)
        pavement(r, color: hex(0xCFC5B3))
        // The poet, arm stretched towards the bay
        for k in 0..<3 { b.box(4, 0.14 + Float(k) * 0.35, 85, 5 - Float(k) * 1.2, 0.35, 5 - Float(k) * 1.2, stone * (1 + Float(k) * 0.08)) }
        b.taper(Rect(3, 84, 5, 86), Rect(3.3, 84.3, 4.7, 85.7), 1.19, 6.6, lioz, Skin(.concrete), top: lioz)
        b.box(4, 6.6, 85, 1.9, 0.3, 1.9, lioz, under: true)
        let bronze = hex(0x566A5A)
        b.at(4, 6.9, 85, yaw: 0.4) {
            for s in [-0.2, 0.2] as [Float] { b.box(s, 0, 0, 0.32, 1.5, 0.36, bronze) }
            b.taper(Rect(-0.5, -0.3, 0.5, 0.3), Rect(-0.6, -0.3, 0.6, 0.3), 1.1, 2.6, bronze)
            b.dome(0, 2.7, 0, 0.36, 0.7, 0.36, bronze, n: 9, rows: 4)
            b.beam(P3(0.5, 2.4, 0), P3(1.1, 3.4, 1.5), 0.3, bronze); b.beam(P3(-0.5, 2.4, 0), P3(-1.6, 1.9, 0.5), 0.3, bronze)
        }
        for (x, z) in [(1.8, 87.2), (6.2, 87.2)] as [(Float, Float)] { figure(x, 0.5, z, 1.5, bronze, arms: 0.3) }
        // Cinema with its marquee, and a tower of the forties on the corner
        let wall = hex(0xE9D3A6)
        b.box(14, 0.14, 63.6, 13, 5.6, 14, wall, Skin(.punched, 1.6, 2.8, seed: 65), top: hex(0xB9B4AA))
        b.box(14, 0.14, 70.8, 13.4, 6.6, 1, white)
        for x in [8, 10.4, 17.6, 20] as [Float] { b.box(x, 0.14, 71.4, 0.8, 7.2, 0.5, white) }
        b.box(14, 3.3, 71.36, 6.2, 2.9, 0.14, hex(0x2E3A44), Skin(.curtain, 0.8, 0.9, seed: 3))
        for x in [11.8, 14, 16.2] as [Float] { b.box(x, 0.14, 71.36, 1.6, 2.3, 0.16, dark, Skin(.curtain, 0.8, 1.1, seed: 4)) }
        b.box(14, 2.6, 72.4, 10.6, 0.4, 2.4, hex(0xB8281E), under: true)
        lettering("GLAUBER ROCHA", 14, 3.05, 73.3, size: 0.13, hex(0xFFE2A0), Skin(.neon))
        lettering("CINE", 14, 6.8, 70.9, size: 0.26, hex(0xD0241E), Skin(.neon))
        mass(Rect(7.5, 57, 20.5, 71), 6)
        b.box(-0.6, 0.14, 62.6, 8.6, 3, 12.6, lioz, Skin(.arches, 2.1, 3, seed: 66))
        b.box(-0.6, 3.14, 62.6, 8.2, 9.8, 12.2, hex(0xE6DCC8), Skin(.punched, 1, 0.98, seed: 67), top: hex(0xB9B4AA))
        for x in [-4.8, -2.7, -0.6, 1.5, 3.6] as [Float] { b.box(x, 3.14, 68.8, 0.36, 10.2, 0.3, white) }
        for z in [56.6, 59.6, 62.6, 65.6, 68.6] as [Float] { b.box(3.6, 3.14, z, 0.3, 10.2, 0.36, white) }
        b.box(-0.6, 12.94, 62.6, 9, 0.4, 13, white, under: true); b.box(-0.6, 13.34, 64, 4.4, 1.8, 5, hex(0xE6DCC8), top: white)
        mass(Rect(-4.7, 56.5, 3.5, 68.7), 12)
        balustrade(P3(-5, 0.14, 95.6), P3(20.6, 0.14, 95.6))
        for (x, z) in [(-3, 92), (11, 92), (18.4, 92), (18.4, 80), (-3.6, 78)] as [(Float, Float)] { palm(x, z, size: 1.4) }
        for (x, z) in [(15, 86), (11, 80), (-2.6, 72.6)] as [(Float, Float)] { tree(x, z, size: 1.3, bloom: 0.5) }
        for k in 0..<3 { add(.stall, Instance(12 + Float(k) * 2.4, 0.14, 89.6, tint: hex(bright[k]))) }
        plaza(Rect(-4.6, 74, 20, 91), 60)
        light(4, 86, 11, P3(1, 0.8, 0.5) * 0.9); light(14, 74, 10, P3(1, 0.72, 0.4)); light(-1, 72, 7, P3(1, 0.8, 0.5) * 0.7); light(16, 90, 8, P3(1, 0.8, 0.5) * 0.7)
    }

    private func campoGrande() {
        let (r, c) = (Rect(22, 55.2, 61.5, 96), P2(41.8, 76))
        pavement(r)
        b.slab(r.grown(-1.2), 0.17, Paint.grass, Skin(.grass))
        let path = hex(0xD3C4A2)
        for k in 0..<4 {
            let a = Float(k) * .pi / 4
            let d = P3(cosf(a), 0, sinf(a)) * (k % 2 == 0 ? 19 : 25)
            b.ribbon([P3(c.x, 0.19, c.y) - d, P3(c.x, 0.19, c.y) + d], 1.8, 0, path, Skin(.paving))
        }
        b.cylinder(c.x, 0.1, c.y, 9.4, 9.4, 0.1, path, n: 32, roof: Skin(.paving))
        // Column of the Caboclo
        let (marble, bronze) = (hex(0xE9E2D2), hex(0x6A8A76))
        for k in 0..<4 { b.cylinder(c.x, 0.2 + Float(k) * 0.32, c.y, 5.2 - Float(k) * 0.6, 5.2 - Float(k) * 0.6, 0.32, marble * (0.9 + Float(k) * 0.03), n: 8, faceted: true) }
        b.box(c.x, 1.48, c.y, 3.6, 2.6, 3.6, marble, Skin(.concrete)); b.box(c.x, 4.08, c.y, 4.2, 0.35, 4.2, marble, under: true)
        b.box(c.x, 4.43, c.y, 2.4, 1.3, 2.4, marble); b.box(c.x, 5.73, c.y, 2.8, 0.25, 2.8, marble, under: true)
        for q in [P2(-1, -1), P2(1, -1), P2(1, 1), P2(-1, 1)] {
            figure(c.x + q.x * 2.7, 1.48, c.y + q.y * 2.7, 1.9, bronze, yaw: atan2f(q.x, q.y), arms: 0.5)
            b.dome(c.x + q.x * 1.6, 4.43, c.y + q.y * 1.6, 0.6, 0.8, 0.6, bronze, n: 8, rows: 3)
            b.beam(P3(c.x + q.x * 4.4, 0.6, c.y + q.y * 4.4), P3(c.x + q.x * 4.4, 4.4, c.y + q.y * 4.4), 0.14, bronze); b.dome(c.x + q.x * 4.4, 4.3, c.y + q.y * 4.4, 0.34, 0.6, 0.34, hex(0xFFF0C8), Skin(.lantern), n: 8, rows: 3)
        }
        b.cylinder(c.x, 5.98, c.y, 0.95, 0.75, 7.4, bronze, n: 16)
        for y in [6, 8.2, 10.6] as [Float] { b.cylinder(c.x, y, c.y, 1.12, 1.12, 0.3, hex(0xC9A84E), n: 16) }
        b.cylinder(c.x, 13.3, c.y, 0.8, 1.35, 0.8, hex(0xC9A84E), n: 12); b.box(c.x, 14.1, c.y, 2.4, 0.3, 2.4, bronze, under: true)
        b.at(c.x, 14.4, c.y, yaw: 0.6) {
            b.beam(P3(-1, 0.2, 0.3), P3(1, 0.35, 0.3), 0.5, bronze); b.beam(P3(1, 0.35, 0.3), P3(1.5, 0.9, 0.3), 0.3, bronze)
            figure(0, 0.3, 0, 2.9, bronze, arms: 0.8, wide: 0.13)
            for k in 0..<5 { let a = Float(k) * 0.5 - 1; b.beam(P3(0, 3, 0), P3(sinf(a) * 0.7, 3 + cosf(a) * 0.9, 0), 0.14, hex(0xC9A84E)) }
            b.beam(P3(1.2, 3.4, 0.3), P3(0.2, 0.2, 0.5), 0.12, hex(0xC9A84E))
        }
        grove(r.grown(-2.4), 0.075, size: 1.45, bloom: 0.2) { x, z in
            let q = P2(x, z) - c
            return simd_length(q) > 11 && abs(q.x) > 1.8 && abs(q.y) > 1.8 && abs(abs(q.x) - abs(q.y)) > 1.8 && !(q.x > 0 && q.y > 0 && simd_length(q) < 16)
        }
        for k in 0..<12 { let a = Float(k) / 12 * tau + 0.26; b.box(c.x + cosf(a) * 8.6, 0.2, c.y + sinf(a) * 8.6, 1.2, 0.36, 0.5, hex(0x8A6244)) }
        balustrade(P3(23, 0.14, 95.6), P3(61, 0.14, 95.6))
        for (x, k) in [(27, 0), (56, 3)] as [(Float, Int)] { add(.stall, Instance(x, 0.17, 93, tint: hex(bright[k]))) }
        plaza(Rect(c.x - 8, c.y - 8, c.x + 8, c.y + 8), 46)
        plaza(Rect(24, 91, 60, 95), 18)
        light(c.x, c.y + 3, 13, P3(1, 0.82, 0.54)); for q in [P2(28, 62), P2(56, 62), P2(28, 90), P2(56, 90)] { light(q.x, q.y, 9, P3(1, 0.8, 0.5) * 0.6) }
    }

    /// Block between a lower and an upper ring of four corners, both from the near left and counter-clockwise.
    private func solid(_ low: [P3], _ high: [P3], _ color: P3, _ skin: Skin = Skin(), top: P3? = nil, under: P3? = nil) {
        for i in 0..<4 {
            let j = (i + 1) % 4
            b.quad(low[i], low[j], high[j], high[i], color, skin)
        }
        b.quad(high[0], high[1], high[2], high[3], top ?? color, Skin(.concrete))
        b.quad(low[3], low[2], low[1], low[0], under ?? color)
    }

    private func theatre() {
        let r = Rect(22, 8.2, 61.5, 45)
        pavement(r, color: hex(0xC9C1B0))
        let pale = hex(0xE3DCCB)
        b.at(46, 0.14, 24) {
            // The hall is a wedge that leans over the glass foyer
            solid(
                [P3(-10.5, 4.6, 9), P3(10.5, 4.6, 9), P3(9, 0, -13.5), P3(-9, 0, -13.5)], [P3(-13.6, 13.4, 13), P3(13.6, 13.4, 13), P3(9, 7, -13.5), P3(-9, 7, -13.5)],
                pale, Skin(.concrete), top: hex(0xC9C4B8), under: pale * 0.8)
            for k in 0...8 {
                let t = Float(k) / 8 * 2 - 1
                b.beam(P3(t * 10.5, 4.6, 9.05), P3(t * 13.6, 13.4, 13.05), 0.42, white)
                b.beam(P3(t * 13.4, 13.5, 13), P3(t * 8.8, 7.1, -13.5), 0.3, hex(0xB9B4A8))
            }
            b.beam(P3(-13.8, 13.4, 13.1), P3(13.8, 13.4, 13.1), 0.5, white)
            b.box(0, 0, -11, 13, 11.6, 6.4, pale * 0.95, Skin(.concrete), top: hex(0xB9B4AA))
            b.box(0, 0.1, 12, 30, 3.9, 9.4, hex(0x33464E), Skin(.curtain, 1.4, 3.9, seed: 71))
            for x in stride(from: Float(-14.4), through: 14.5, by: 3.6) { b.box(x, 0.1, 17, 0.36, 4, 0.36, white) }
            b.box(0, 4, 12, 32, 0.5, 11.4, white, under: true)
            for k in 0..<3 { b.box(0, 0, 17.2 + Float(k) * 0.5, 16, 0.33 - Float(k) * 0.11, 0.6, white * 0.95) }
        }
        lettering("TEATRO CASTRO ALVES", 46, 4.7, 41.3, size: 0.17, hex(0x26343A))
        mass(Rect(35, 11, 57, 36), 9)
        // Concha Acústica: a shell and its fan of steps
        let c = P2(29.6, 15.4)
        for k in 0..<7 {
            let (r0, r1, y) = (4.6 + Float(k) * 1.25, 5.85 + Float(k) * 1.25, 0.2 + Float(k) * 0.42)
            for i in 0..<10 {
                let (a, e) = (mix(-0.15, .pi * 0.72, Float(i) / 10), mix(-0.15, .pi * 0.72, Float(i + 1) / 10))
                func at(_ t: Float, _ q: Float, _ h: Float) -> P3 { P3(c.x + cosf(t) * q * 0.62, h, c.y + sinf(t) * q * 1.25) }
                b.quad(at(e, r1, y), at(a, r1, y), at(a, r0, y), at(e, r0, y), hex(k % 2 == 0 ? 0xCFC6B4 : 0xC24A34))
                b.quad(at(a, r1, 0), at(e, r1, 0), at(e, r1, y), at(a, r1, y), hex(0xB5AC9A))
                b.quad(at(e, r1, y), at(a, r1, y), at(a, r1, 0), at(e, r1, 0), hex(0xB5AC9A))
            }
        }
        b.at(28.2, 0.14, 12.6, yaw: 0.35) { b.box(0, 0, 0, 7, 0.6, 4.4, dark); b.at(0, 0.6, -2) { b.dome(0, 0, 0, 3.8, 4.4, 2.6, white, Skin(.concrete), n: 18, rows: 5) } }
        for x in [25, 34.4, 57.6, 60] as [Float] { palm(x, 43.4, size: 1.3) }
        for z in stride(from: Float(11), to: 31, by: 5) { tree(60, z, size: 1.2, bloom: 0.2) }
        for z in [32, 37] as [Float] { tree(25, z, size: 1.4, bloom: 0.3) }
        plaza(Rect(24, 41.6, 60, 44.4), 50)
        light(46, 42.4, 14, P3(1, 0.8, 0.5)); light(34, 42, 9, P3(1, 0.8, 0.5) * 0.7); light(58, 40, 9, P3(1, 0.8, 0.5) * 0.7); light(30, 18, 9, P3(0.9, 0.4, 1) * 0.8)
    }

    private func saoBento() {
        let r = Rect(-5.5, 8.2, 21, 45)
        pavement(r, color: hex(0xC9BEA9))
        let wall = hex(0xEFE3C8)
        church(3, 37, width: 12.6, depth: 27, height: 7.6, wall, trim: white, spire: hex(0xE3D6B8), domed: true)
        b.box(3, 0.14, 19, 12, 5.8, 7, wall, Skin(.arches, 2, 2.9, seed: 73)); b.gable(3, 5.94, 19, 12.4, 2, 7.4, hex(tile), Skin(.tile), ends: wall)
        b.cylinder(3, 6.4, 19, 3.6, 3.6, 2.8, white, Skin(.arches, 1.5, 2.8, seed: 74), n: 24); b.cylinder(3, 9.2, 19, 4, 4, 0.3, lioz, n: 24)
        b.dome(3, 9.5, 19, 3.7, 3.9, 3.7, hex(0xC9D3CE), Skin(.flood), n: 24, rows: 7)
        b.cylinder(3, 13.2, 19, 0.8, 0.7, 1.2, white, n: 10); b.dome(3, 14.4, 19, 0.8, 0.8, 0.8, hex(0xC9D3CE), n: 10, rows: 3); b.beam(P3(3, 15, 19), P3(3, 16.4, 19), 0.12, lioz)
        for (q, turned) in [(Rect(10.6, 10, 20, 14.4), false), (Rect(16, 14.4, 20, 38), true), (Rect(10.6, 33.6, 16, 38), false)] {
            b.box(q.cx, 0.14, q.cz, q.w, 4.8, q.d, wall, Skin(.arches, 1.5, 2.4, seed: 75))
            b.gable(q.cx, 4.94, q.cz, q.w + 0.6, 1.4, q.d + 0.6, hex(tile), Skin(.tile), hip: 1.6, turned: turned)
            mass(q, 5)
        }
        b.slab(Rect(10.6, 14.4, 16, 33.6), 0.18, Paint.grass, Skin(.grass)); tree(13, 20, size: 1.2); tree(13.4, 28, size: 1.2)
        for x in [-4, 10.4, 19.4] as [Float] { palm(x, 42, size: 1.4) }
        plaza(Rect(-4.6, 39, 20, 44.4), 24)
        light(3, 40, 11, P3(1, 0.78, 0.46) * 0.9)
    }

    private func vitoria() {
        let r = Rect(72.5, 55.2, 111.5, 96)
        pavement(r)
        b.slab(r.grown(-1), 0.17, Paint.grass, Skin(.grass))
        b.slab(Rect(72.5, 71.6, 111.5, 77.4), 0.19, hex(0xBFB5A3), Skin(.paving))
        for x in stride(from: Float(74), to: 111, by: 3.4) { for z in [71.4, 77.6] as [Float] { add(.wideTree, Instance(x, 0.14, z, yaw: x, tint: hex(random.pick([0x3F6B38, 0x47743F, 0x4F7A3A])), scale: 1.65)) } }
        walks.append((P3(73, 0.2, 74.5), P3(111, 0.2, 74.5)))
        // Mansions that became museums
        for (x, w, c) in [(82, 15, 0xF4EFE2), (102, 13, 0xE9C97E)] as [(Float, Float, Int)] {
            let color = hex(c)
            b.box(x, 0.17, 62.6, w, 4.4, 9, color, Skin(.arches, 1.7, 2.2, seed: 77))
            b.box(x, 4.57, 62.6, w + 0.5, 0.3, 9.5, white, under: true); b.gable(x, 4.87, 62.6, w + 0.8, 1.9, 9.8, hex(tile), Skin(.tile), hip: 3)
            for k in 0..<5 { b.cylinder(x - 3.2 + Float(k) * 1.6, 0.17, 68.2, 0.2, 0.18, 4.2, white, n: 8) }
            b.box(x, 4.3, 67.9, 8, 0.4, 1.8, white, under: true)
            mass(Rect(x - w / 2, 58, x + w / 2, 67), 5)
        }
        // Towers over the bay, each with its cable car and pier
        for (n, (x, h)) in ([(79.4, 22), (91.8, 27), (104.2, 20)] as [(Float, Float)]).enumerated() {
            let (glass, accent) = (hex([0xE9E6DC, 0xDFE6E4, 0xEFE7D8][n]), hex([0x7A4A34, 0x3E6A78, 0xB4633F][n]))
            b.box(x, 0.17, 87.4, 10.4, 1.5, 12, white, Skin(.curtain, 1.4, 1.5, seed: 5), top: hex(0xC9B898))
            b.box(x, 1.67, 86.4, 7.6, h, 7.6, glass, Skin(.balcony, 1.9, 0.9, seed: UInt8(78 + n)), top: hex(0xBDB6AA))
            b.box(x, 1.67, 86.4, 2.2, h + 1.8, 7.9, accent); b.box(x, 1.67, 86.4, 7.9, h + 0.8, 1.6, accent * 0.9)
            b.box(x, h + 1.67, 86.4, 5, 1.4, 4.4, white, Skin(.ribbon, 0.8, 1.4), top: hex(0xBDB6AA))
            b.slab(Rect(x - 3.4, 91.2, x + 1.4, 92.9), 1.7, hex(0x45B4CE), Skin(.pool))
            mass(Rect(x - 3.8, 82.6, x + 3.8, 90.2), h)
            let (p, q) = (P3(x, 0.2, 95.6), P3(x, tide + 1.4, 111))
            for s in [-0.55, 0.55] as [Float] { b.beam(p + P3(s, 0, 0), q + P3(s, 0, 0), 0.2, hex(0xD9D5CB)) }
            for k in 1..<4 { let c = mix(p, q, Float(k) / 4); b.box(c.x, low - 1, c.z, 0.5, c.y - low + 0.9, 0.5, stone) }
            let c = mix(p, q, [0.55, 0.25, 0.75][n])
            b.box(c.x, c.y, c.z, 1.5, 1.4, 1.7, hex(bright[n]), Skin(.curtain, 0.7, 1.4, seed: 9), top: white)
            pier(x, 109, 125, 1.6)
            b.box(x, tide + 1.12, 127, 7, 0.22, 4.4, hex(0xA98C64), Skin(.shed), roof: Skin(.shed), under: true)
            for k in 0..<3 { add(.parasol, Instance(x - 2.2 + Float(k) * 2, tide + 1.34, 127.6, tint: hex([0xF4F1E8, 0xF2C230, 0x2F8FD0][n]), scale: 1.5)) }
            boat(x + 4.6, 119, .pi / 2, white, long: 4.4, cabin: true); if n != 1 { boat(x - 3.4, 121, -.pi / 2, white, long: 3.2, cabin: true) }
            plaza(Rect(x - 3, 125.4, x + 3, 128.6), 7, still: true, y: tide + 1.36)
            light(x, 126, 8, P3(1, 0.85, 0.6) * 0.7); light(x, 93, 8, P3(1, 0.85, 0.6) * 0.7)
        }
        light(92, 74, 12, P3(1, 0.8, 0.5) * 0.7); light(80, 74, 10, P3(1, 0.8, 0.5) * 0.6); light(104, 74, 10, P3(1, 0.8, 0.5) * 0.6)
    }

    // MARK: Barra

    private func portoDaBarra() {
        // White church on the hill over the beach
        let r = Rect(122.5, 55.2, 149, 96)
        pavement(r)
        b.slab(r.grown(-1), 0.17, Paint.grass, Skin(.grass)); b.slab(Rect(126, 84, 147, 95), 0.19, hex(0xD2C8B6), Skin(.paving))
        church(136, 86, width: 9, depth: 15, height: 5.8, white, trim: hex(0xE3D9C2), spire: white)
        for (x, z) in [(126, 82), (146, 82), (128.6, 92), (143.6, 92)] as [(Float, Float)] { palm(x, z, size: 1.5) }
        for (k, x) in [123.8, 129, 141.4, 144.8].enumerated() as EnumeratedSequence<[Float]> { townhouse(Rect(x, 57, x + (k == 3 ? 3.6 : 4.6), 63), 2 + k % 2, hex(pastel[k + 3])) }
        grove(Rect(123, 64, 131, 82), 0.06, size: 1.3); grove(Rect(141, 64, 148, 82), 0.06, size: 1.3)
        balustrade(P3(123, 0.14, 95.6), P3(148.6, 0.14, 95.6))
        plaza(Rect(127, 87, 146, 95), 18); light(136, 90, 11, P3(1, 0.82, 0.54) * 0.9)
        // Hotels and houses behind the sand
        let row = Rect(120, 106.4, 150, 113.4)
        yard(row)
        below { lots(row.grown(-0.4), 5.4) { lot in townhouse(lot, random.int(2, 3), hex(random.pick(pastel)), y: low + 0.14) } }
        sands(cove, width: 10, parasols: 1.1, people: 1)
        promenade(cove, -3.8, -0.4, y: low + 0.2, hex(0xD6CDBB), people: 2)
        let edge = City.beside(cove, -0.5)
        for k in 0..<(edge.count - 1) { balustrade(P3(edge[k].x, low + 0.2, edge[k].y), P3(edge[k + 1].x, low + 0.2, edge[k + 1].y), h: 0.6) }
        for k in stride(from: 1, to: edge.count, by: 3) { palm(edge[k].x, edge[k].y - 3, y: low, size: 1.35); light(edge[k].x, edge[k].y + 1, 8, P3(1, 0.85, 0.6) * 0.7) }
        for _ in 0..<17 { boat(random.range(124, 153), random.range(133, 143), random.range(-0.5, 0.9), hex(random.pick(bright)), long: random.range(2, 3)) }
        // Forts at both ends
        for (c, k, turn) in [(P2(114.6, 116.4), Float(4.6), Float(0.4)), (P2(160.6, 125.4), 5.6, 0.1)] {
            let ring = (0..<7).map { i -> P2 in let a = -Float(i) / 7 * tau + turn; return c + P2(cosf(a), sinf(a)) * k }
            b.prism(ring, low - 1, low + 3, white, Skin(.concrete), top: hex(0xC9BCA2), roof: Skin(.paving))
            b.prism(ring.map { c + ($0 - c) * 1.04 }, low + 2.2, low + 2.5, stone, open: true)
            for i in 0..<7 { let (p, q) = (ring[i], ring[(i + 1) % 7]); b.beam(P3(p.x, low + 3.3, p.y), P3(q.x, low + 3.3, q.y), 0.6, white) }
            for i in [0, 5] { b.cylinder(ring[i].x, low + 2.4, ring[i].y, 0.6, 0.6, 1.7, white, n: 8); b.dome(ring[i].x, low + 4.1, ring[i].y, 0.7, 0.7, 0.7, white, n: 8, rows: 3) }
            b.box(c.x - k * 0.2, low + 3, c.y - k * 0.2, k * 0.9, 1.7, k * 0.6, white, Skin(.arches, 1.3, 1.7, seed: 81)); b.gable(c.x - k * 0.2, low + 4.7, c.y - k * 0.2, k * 0.96, 0.9, k * 0.68, hex(tile), Skin(.tile), hip: 0.8)
            light(c.x + 2, c.y + 4, 9, P3(1, 0.78, 0.46) * 0.9)
        }
        flag(162, low + 3, 124, 3.4, 2)
        rocks([P2(156, 128), P2(160, 133), P2(167, 137.4)], 1, 16)
    }

    private func lighthouse() {
        let c = P2(187, 136)
        let green = hex(0x6E9A48)
        b.cap(City.oval(c - P2(1, 0.6), 13.4, 14.4, square: 0.9, n: 40), low + 0.06, green, Skin(.grass))
        b.cap([P2(164, 131), P2(171, 139), P2(176, 146), P2(198, 146), P2(200, 132), P2(196, 121), P2(189, 109.6), P2(182, 112.6), P2(170, 115.6), P2(160, 112), P2(154, 109), P2(152, 115), P2(158, 122)], low + 0.03, hex(0xC9BEA9), Skin(.paving))
        b.cylinder(c.x, low, c.y, 13, 11.4, 1.4, green, Skin(.grass), n: 32, top: green, roof: Skin(.grass))
        rocks(City.curve([P2(168, 138), P2(175, 147), P2(183, 153.4), P2(191, 154), P2(200, 148), P2(203.4, 137), P2(200, 125), P2(195, 116.4)], 3), 1.7, 120, 1.7)
        // Star of stone with its courtyard
        func star(_ e: Float) -> [P2] { (0..<12).map { k in let a = -Float(k) / 12 * tau + 0.26; return c + P2(cosf(a), sinf(a)) * ((k % 2 == 0 ? 10.4 : 6.9) + e) } }
        let (base, top) = (low + 1.2, low + 4.8)
        b.prism(star(0), base, top, hex(0xE2DACA), Skin(.concrete), top: hex(0xBFB39C), roof: Skin(.paving))
        b.prism(star(0.14), top - 0.7, top - 0.4, stone, open: true)
        let rim = star(-0.3)
        for k in 0..<12 { let (p, q) = (rim[k], rim[(k + 1) % 12]); b.beam(P3(p.x, top + 0.3, p.y), P3(q.x, top + 0.3, q.y), 0.7, white) }
        for k in stride(from: 0, to: 12, by: 4) { b.cylinder(rim[k].x, top, rim[k].y, 0.7, 0.7, 1.7, white, n: 8); b.dome(rim[k].x, top + 1.7, rim[k].y, 0.8, 0.8, 0.8, white, n: 8, rows: 3) }
        for (r, turned) in [(Rect(c.x - 6, c.y - 5.6, c.x + 4, c.y - 2.8), false), (Rect(c.x - 6.4, c.y - 2.8, c.x - 3.6, c.y + 4.6), true)] {
            b.box(r.cx, top, r.cz, r.w, 2, r.d, white, Skin(.arches, 1.4, 2, seed: 83)); b.gable(r.cx, top + 2, r.cz, r.w + 0.5, 1.1, r.d + 0.5, hex(tile), Skin(.tile), hip: 1, turned: turned)
        }
        // Tower with black bands
        let (foot, high, t) = (top, Float(15), P2(c.x + 0.4, c.y + 0.6))
        b.box(t.x, foot, t.y, 5, 1.2, 5, white, Skin(.concrete))
        func radius(_ y: Float) -> Float { mix(2, 1.3, y / high) }
        for k in 0..<7 {
            let (a, e) = (Float(k) / 7 * high, Float(k + 1) / 7 * high)
            b.cylinder(t.x, foot + 1 + a, t.y, radius(a), radius(e), e - a, k % 2 == 0 ? white : hex(0x1E2022), k % 2 == 0 ? Skin(.flood) : Skin(), n: 24)
        }
        let peak = foot + 1 + high
        b.cylinder(t.x, peak, t.y, 1.9, 1.9, 0.3, white, n: 20)
        for k in 0..<12 { let a = Float(k) / 12 * tau; b.beam(P3(t.x + cosf(a) * 1.8, peak + 0.3, t.y + sinf(a) * 1.8), P3(t.x + cosf(a) * 1.8, peak + 1.1, t.y + sinf(a) * 1.8), 0.09, dark) }
        b.cylinder(t.x, peak + 1.05, t.y, 1.86, 1.86, 0.09, dark, n: 20)
        b.cylinder(t.x, peak + 0.3, t.y, 1, 1, 1.9, hex(0xFFE9A8), Skin(.lantern), n: 12)
        for k in 0..<6 { let a = Float(k) / 6 * tau; b.beam(P3(t.x + cosf(a) * 1.03, peak + 0.3, t.y + sinf(a) * 1.03), P3(t.x + cosf(a) * 1.03, peak + 2.2, t.y + sinf(a) * 1.03), 0.12, dark) }
        b.dome(t.x, peak + 2.2, t.y, 1.25, 1.1, 1.25, dark, n: 14, rows: 4); b.beam(P3(t.x, peak + 3.2, t.y), P3(t.x, peak + 4.6, t.y), 0.1, dark)
        flag(c.x - 5, top + 2.6, c.y + 6, 3.6, 2.2)
        opening(c.x + 1.2, base, c.y + 9.3, 1.6, 2.4, hex(0x4A3222))
        for (x, z) in [(175.6, 128), (174.6, 137), (197.4, 128), (196, 121), (178, 146), (184, 121)] as [(Float, Float)] { palm(x, z, y: low + 0.1, size: 1.6) }
        plaza(Rect(178, 146.4, 194, 150.6), 60, still: true, y: low + 0.12)
        plaza(Rect(174, 113, 190, 122), 60, y: low + 0.1)
        for k in 0..<4 { add(.stall, Instance(176 + Float(k) * 3, low, 116, tint: hex(bright[k]))) }
        baiana(188.4, 116, y: low + 0.05); baiana(191.6, 118, y: low + 0.05)
        mass(Rect(c.x - 1, c.y - 1, c.x + 1, c.y + 1), 4)
        light(c.x, c.y + 6, 15, P3(1, 0.8, 0.5) * 1.1); light(c.x + 8, c.y, 11, P3(1, 0.8, 0.5) * 0.8); light(182, 118, 11, P3(1, 0.82, 0.54) * 0.8)
    }

    /// Two sound trucks and their crowds on the seafront avenue.
    private func carnival() {
        drive([P3(172, low, 101), P3(172, low, 6)], 8.4, traffic: 0, lamps: false)
        for z in stride(from: Float(10), to: 100, by: 9) { add(.lamp, Instance(176.8, low, z, yaw: .pi / 2, scale: 1.2)); light(173, z, 9, P3(1, 0.8, 0.5) * 0.8) }
        let groups: [[Int]] = [[0xF2C230, 0xF2C230, 0x2E9E4F], [0xE8609A, 0xE8609A, 0xF4F1E8], [0x2F8FD0, 0x2F8FD0, 0xF4F1E8], [0xD0241E, 0xF07B2A], bright]
        for (n, z) in [76, 33].enumerated() as EnumeratedSequence<[Float]> {
            let color = hex(n == 0 ? 0xE8327A : 0xF07B2A)
            b.at(172, low, z, yaw: .pi / 2) {
                for x in stride(from: Float(-5), through: 5, by: 1.7) { for s in [-1, 1] as [Float] { b.box(x, 0, s * 1.05, 0.7, 0.7, 0.4, hex(0x151515)) } }
                b.box(-0.4, 0.6, 0, 11.4, 0.5, 2.7, color)
                b.box(-0.4, 1.1, 0, 11, 2.5, 2.6, hex(0x22242A), top: hex(0x3A3632))
                for s in [-1, 1] as [Float] {
                    for i in 0..<9 { for j in 0..<2 where abs(i - 4) > 1 { b.at(-4.9 + Float(i) * 1.13, 1.75 + Float(j) * 1.15, s * 1.32, yaw: s > 0 ? 0 : .pi) { disc(0, 0, 0, 0.45, hex(0x6A6E76), n: 10); disc(0, 0, 0.02, 0.2, hex(0x15171A), n: 8) } } }
                    b.box(-0.4, 3.5, s * 1.3, 11.4, 0.3, 0.24, color, Skin(.neon)); b.box(-0.4, 4.5, s * 1.3, 11, 0.12, 0.12, white)
                }
                b.box(6.2, 0.5, 0, 1.6, 2.1, 2.5, color, top: white); b.box(6.95, 1.5, 0, 0.16, 0.8, 2.1, dark)
                // Band on the roof under an arch of lights
                for (k, x) in [-3.6, -1.6, 0.4, 2.2, 3.8].enumerated() as EnumeratedSequence<[Float]> { figure(x, 3.6, Float(k % 2) * 0.8 - 0.3, 0.95, hex(bright[(k + n * 2) % 8]), yaw: .pi / 2, arms: 1.6, wide: 0.13, face: hex(skins[k])) }
                b.cylinder(-4.6, 3.6, 0, 0.5, 0.5, 0.6, hex(0xD0241E), n: 10, top: white)
                for x in [-5.4, 4.8] as [Float] { for s in [-1.1, 1.1] as [Float] { b.beam(P3(x, 3.6, s), P3(x, 6.4, s), 0.18, hex(0xC9CDCC)) }; b.beam(P3(x, 6.4, -1.1), P3(x, 6.4, 1.1), 0.18, hex(0xC9CDCC)) }
                for s in [-1.1, 1.1] as [Float] { b.beam(P3(-5.4, 6.4, s), P3(4.8, 6.4, s), 0.2, hex(0xC9CDCC)); for k in 0..<8 { b.box(-4.9 + Float(k) * 1.34, 6.05, s, 0.3, 0.3, 0.3, hex(bright[k]), Skin(.neon)) } }
            }
            lettering(n == 0 ? "AXÉ" : "FOLIA", 173.5, low + 1.3, z + 0.4, size: n == 0 ? 0.24 : 0.16, hex(0xFFE24A), Skin(.neon), yaw: .pi / 2)
            // Roped block around the truck
            folk(Rect(168.6, z - 18, 175.6, z - 7.6), 270, { _ in low + 0.06 }, groups[n]); folk(Rect(168.6, z + 6.6, 175.6, z + 18), 270, { _ in low + 0.06 }, groups[n + 2])
            for x in [168.5, 170.2, 174, 175.6] as [Float] { folk(Rect(x - 0.3, z - 7.4, x + 0.3, z + 6.6), 16, { _ in low + 0.06 }, groups[n]) }
            for s in [168.2, 175.9] as [Float] { b.beam(P3(s, low + 0.4, z - 18.4), P3(s, low + 0.4, z + 18.4), 0.07, hex(0xF4F1E8)) }
            light(172, z - 9, 11, (n == 0 ? P3(1, 0.3, 0.8) : P3(1, 0.6, 0.2)) * 1.2); light(174, z + 8, 11, (n == 0 ? P3(0.4, 0.5, 1) : P3(0.4, 1, 0.6)))
            plaza(Rect(168.6, z - 18, 175.6, z - 8), 40, still: true, y: low + 0.06)
        }
        folk(Rect(177, 12, 180.4, 98), 190, { _ in low + 0.2 }, bright); folk(Rect(168.4, 52, 176, 57), 30, { _ in low + 0.06 }, bright)
        // Stands of the camarotes against the slope
        for (k, z) in stride(from: Float(15), to: 92, by: 13).enumerated() {
            let c = hex(bright[k % 6])
            for j in 0..<3 {
                let y = low + 0.1 + Float(j) * 1.9
                b.box(165.8, y, z, 3.4, 0.26, 11.4, hex(0xD9D5CB), under: true)
                b.box(167.46, y + 0.26, z, 0.14, 0.6, 11.4, j == 1 ? white : c)
                for e in [-5.6, -1.9, 1.9, 5.6] as [Float] { b.box(167.3, y, z + e, 0.2, 1.9, 0.2, hex(0xC9CDCC)) }
                folk(Rect(166.4, z - 5.4, 167.2, z + 5.4), 9, { _ in y + 0.26 }, bright)
            }
            b.box(165.8, low + 5.8, z, 3.8, 0.24, 11.8, c, Skin(.stripe), under: true); b.box(167.7, low + 5.86, z, 0.16, 0.3, 11.4, hex(0xFFE9B0), Skin(.neon))
            light(168, z, 8, P3(1, 0.8, 0.9) * 0.7)
        }
    }

    private func oceanSide() {
        drive([P3(172, low, 2), P3(172, low, -300)], 5.4, traffic: 0.14)
        let near = ocean.filter { $0.y > -300 }
        promenade(near, -5.4, -0.4, y: low + 0.2, hex(0xD6CDBB))
        for k in stride(from: 2, to: near.count, by: 2) where abs(near[k].y) < 235 { if near[k].y > -95 || near[k].y < -131 { palm(near[k].x - 1.8, near[k].y, y: low + 0.1, size: random.range(1.3, 1.8)) }; if k % 4 == 0 { light(near[k].x - 3, near[k].y, 9, P3(1, 0.8, 0.5) * 0.6) } }
        func part(_ a: Float, _ c: Float) -> [P2] { near.filter { $0.y <= a && $0.y >= c } }
        for (a, c) in [(97, 64), (30, -92), (-133, -240)] as [(Float, Float)] { sands(part(a, c), width: 9, parasols: 0.45, people: 0.6, surf: 9) }
        rocks(part(66, 28).map { $0 + P2(1.6, 0) }, 1.6, 40, 1.6)
        // Hill of the Cristo
        b.at(0, low, 0) { hill(186, 47, 8.4, 13, 6.4, 3, colors: [0x5B8A40, 0x6A9A48, 0x4F7D3A], n: 28, rings: 8) }
        let y = low + 6
        b.cylinder(186, y - 0.6, 47, 2.6, 2.4, 0.9, stone, n: 16, top: hex(0xD2C8B6)); b.box(186, y + 0.3, 47, 1.5, 2, 1.5, hex(0x9CC4CC), Skin(.curtain, 0.75, 1))
        figure(186, y + 2.3, 47, 5, hex(0xFBF8F0), yaw: 0.8, arms: 0.35, wide: 0.17, Skin(.flood))
        for q in [P2(180, 40), P2(181, 55), P2(190, 38), P2(183, 36), P2(191.4, 57)] { palm(q.x, q.y, y: low + 0.6, size: 1.6) }
        plaza(Rect(184, 48.6, 188.4, 50.6), 8, still: true, y: y - 0.3)
        light(187, 49, 9, P3(1, 0.95, 0.8))
        for _ in 0..<6 { add(.kite, Instance(random.range(186, 198), random.range(-3, 3), random.range(-80, 90), tint: hex(random.pick(bright)), extra: P4(random.range(0, 9), 0, 0, 0))) }
    }

    private func rioVermelho() {
        yard(Rect(176.4, -134, 189, -94), hex(0xCFC5B2))
        rocks(ocean.filter { $0.y < -94 && $0.y > -130 }.map { $0 + P2(1, 0) }, 1.5, 70, 1.6)
        let blue = hex(0x5BA7DC)
        // House of the fishermen's offerings
        b.at(185, low + 0.14, -111, yaw: .pi / 2) {
            b.box(0, 0, -2.4, 8, 3, 5, white); b.box(0, 0, -2.4, 8.1, 0.7, 5.1, blue)
            b.gable(0, 3, -2.4, 8.8, 1.9, 5.8, hex(tile), Skin(.tile), ends: white)
            b.box(0, 3, 0.1, 4.4, 0.6, 0.6, white); b.gable(0, 3.6, 0.1, 4.6, 1.4, 0.7, white); disc(0, 4.1, 0.46, 0.42, blue)
            for x in [-2.6, 0, 2.6] as [Float] { opening(x, 0, 0.13, x == 0 ? 1.6 : 1, x == 0 ? 2.4 : 1.8, hex(0x2F6FB5)) }
            for x in stride(from: Float(-3.4), through: 3.5, by: 0.7) { b.box(x, 2.5, 0.14, 0.4, 0.3, 0.06, blue) }
        }
        // The mermaid and the baskets of flowers
        b.dome(190.6, low - 0.4, -106, 2.2, 2, 2, hex(0x7E766A), Skin(.concrete), n: 10, rows: 3)
        b.at(190.6, low + 1.5, -106, yaw: 0.9) {
            let skin = hex(0xEAF2F2)
            b.beam(P3(0, 0.3, 0), P3(1.4, 0.2, 0.2), 0.7, blue, end: 0.36); b.beam(P3(1.4, 0.2, 0.2), P3(2, 1, 0.2), 0.36, blue, end: 0.14)
            for s in [-0.5, 0.5] as [Float] { b.beam(P3(1.95, 0.9, 0.2), P3(2.4, 1.5, 0.2 + s), 0.26, blue, end: 0.1) }
            b.cylinder(0, 0.4, 0, 0.36, 0.42, 1.2, skin, Skin(.flood), n: 10); b.dome(0, 1.7, 0, 0.3, 0.6, 0.3, skin, Skin(.flood), n: 9, rows: 4)
            b.cylinder(-0.1, 0.8, -0.1, 0.44, 0.34, 1.3, hex(0x2A2420), n: 8)
            b.beam(P3(0.3, 1.4, 0.1), P3(0.8, 1.9, 0.5), 0.16, skin, Skin(.flood)); b.cylinder(0.8, 1.9, 0.5, 0.26, 0.26, 0.06, hex(0xCFE6EE), n: 10)
        }
        for _ in 0..<16 {
            let (x, z) = (random.range(186.4, 189), random.range(-119, -103))
            b.cylinder(x, low + 0.14, z, 0.26, 0.36, 0.26, hex(0xB08A54), n: 8, top: hex(random.pick([0xF4F1E8, 0xE8609A, 0xF2C230, 0x8FC4E8])))
            b.dome(x, low + 0.38, z, 0.32, 0.26, 0.32, hex(random.pick([0xF4F1E8, 0xE8609A, 0xF2C230])), Skin(.flower), n: 7, rows: 2)
        }
        folk(Rect(186, -122, 188.8, -100), 90, { _ in low + 0.14 }, [0xF4F1E8, 0xF4F1E8, 0x8FC4E8, 0xDCE8F2]); folk(Rect(177, -118, 180, -100), 50, { _ in low + 0.14 }, [0xF4F1E8, 0xF4F1E8, 0x8FC4E8])
        for (k, z) in [-117.6, -114, -98.6, -95].enumerated() as EnumeratedSequence<[Float]> { boat(192 - Float(k % 2) * 1.4, z, 0.2, hex([0xF2C230, 0x2F8FD0, 0xE23B2E, 0x3EA55A][k]), long: 3, y: low - 0.2) }
        for k in 0..<7 {
            let (x, z) = (198.4 + Float(k % 3) * 3.4, -130 + Float(k) * 6.4)
            boat(x, z, 0.4, hex(bright[k]), long: 3.2)
            for j in 0..<3 { b.dome(x - 0.7 + Float(j) * 0.6, tide + 0.5, z - Float(j) * 0.2, 0.36, 0.4, 0.36, hex([0xF4F1E8, 0xE8609A, 0xF2C230][j]), Skin(.flower), n: 7, rows: 2) }
        }
        below { church(180.6, -95, y: low + 0.14, width: 6, depth: 8, height: 4.2, towers: 1, hex(0xF3EEDF), trim: blue, spire: white, domed: false) }
        // Tables of the square
        for i in 0..<4 { for j in 0..<4 { add(.parasol, Instance(178 + Float(i) * 2.6, low + 0.14, -132 + Float(j) * 2.6, tint: hex((i + j) % 2 == 0 ? 0xF2C230 : 0xD0241E), scale: 1.6)) } }
        baiana(178.4, -121, y: low + 0.16); baiana(181.6, -120.4, y: low + 0.16)
        plaza(Rect(177, -133, 188, -120), 60, still: true, y: low + 0.16)
        light(187, -111, 11, P3(0.6, 0.8, 1) * 0.9); light(182, -126, 11, P3(1, 0.78, 0.46)); light(191, -106, 8, P3(0.6, 0.85, 1)); light(180, -100, 9, P3(1, 0.8, 0.5) * 0.7)
    }

    // MARK: Inland

    private func tororo() {
        let (r, c) = (Rect(-73.5, -64.5, -16.5, -8.2), P2(-45, -36.6))
        pavement(r)
        b.slab(r.grown(-0.9), 0.17, Paint.grass, Skin(.grass))
        func rim(_ e: Float) -> [P2] {
            (0..<64).map { i in
                let a = -Float(i) / 64 * tau
                let k = 1 + 0.07 * sinf(a * 3 + 0.8) + 0.05 * sinf(a * 5 + 2)
                return c + P2(cosf(a) * (21 * k + e), sinf(a) * (19 * k + e))
            }
        }
        b.cap(rim(1), 0.18, stone * 1.1); b.cap(rim(0), 0.2, hex(0x3F7A72), Skin(.water))
        let track = rim(3)
        b.ribbon((track + [track[0]]).map { P3($0.x, 0.186, $0.y) }, 1.9, 0, hex(0xC98A6A), Skin(.paving))
        for k in stride(from: 0, to: 64, by: 4) { let (p, q) = (track[k], track[(k + 4) % 64]); walks.append((P3(p.x, 0.2, p.y), P3(q.x, 0.2, q.y))); add(.lamp, Instance(p.x, 0.16, p.y, scale: 0.9)); light(p.x, p.y, 7, P3(1, 0.8, 0.5) * 0.55) }
        // Eight orixás in a ring over the water: robe, crown and what they carry
        let gods: [(Int, Int, Int)] = [(0xF6F3EA, 0xC9CDCC, 0), (0x7FC4EC, 0xDCE8F2, 1), (0xF2C230, 0xE8B04A, 1), (0x24489E, 0x9AA0A6, 2), (0x2E9E8E, 0x7FD0C0, 3), (0xD0241E, 0xF4F1E8, 4), (0x9A6AC0, 0xD9C0E8, 0), (0xC2563A, 0xE8A070, 2)]
        for (k, (robe, metal, tool)) in gods.enumerated() {
            let a = Float(k) / 8 * tau + 0.39
            let p = c + P2(cosf(a), sinf(a)) * 13
            b.cylinder(p.x, 0.2, p.y, 1.8, 1.5, 0.35, hex(0xCFC8BA), n: 14)
            let face = atan2f(cosf(a), sinf(a))
            figure(p.x, 0.55, p.y, 5, hex(robe), yaw: face, arms: [0.5, 0.75, 0.6, 1.2, 0.8, 1.35, 0.45, 1.1][k], wide: 0.3, Skin(.flood), face: hex(0x5A3A28))
            b.at(p.x, 0.55, p.y, yaw: face, scale: 5) {
                b.cylinder(0, 0.93, 0, 0.08, 0.13, 0.12, hex(metal), Skin(.flood), n: 10)
                b.cylinder(0, 0.18, 0, 0.265, 0.25, 0.04, hex(metal), n: 10); b.cylinder(0, 0.5, 0, 0.13, 0.12, 0.05, hex(metal), n: 10)
                switch tool {
                case 0: b.beam(P3(0.38, 0, 0.1), P3(0.38, 1.25, 0.1), 0.03, hex(metal)); for y in [0.8, 1, 1.2] as [Float] { b.cylinder(0.38, y, 0.1, 0.11, 0.02, 0.06, hex(metal), n: 9) }
                case 1: b.at(0.44, 0.84, 0.08) { disc(0, 0, 0, 0.12, hex(metal), Skin(.flood), n: 12); disc(0, 0, 0.01, 0.07, hex(0xF4F8FA), n: 10) }
                case 2: b.beam(P3(0.44, 0.7, 0.1), P3(0.56, 1.25, 0.16), 0.05, hex(metal), end: 0.02); b.beam(P3(0.38, 0.8, 0.1), P3(0.52, 0.76, 0.1), 0.04, hex(metal))
                case 3: for j in 0..<6 { let (s, e) = (Float(j) / 6 * 2.2 - 1.1, Float(j + 1) / 6 * 2.2 - 1.1); b.beam(P3(0.3 + cosf(s) * 0.3, 0.75 + sinf(s) * 0.4, 0.1), P3(0.3 + cosf(e) * 0.3, 0.75 + sinf(e) * 0.4, 0.1), 0.03, hex(metal)) }
                default: for s in [-1, 1] as [Float] { b.beam(P3(s * 0.44, 0.6, 0.06), P3(s * 0.5, 1.16, 0.06), 0.03, hex(metal)); b.box(s * 0.49, 1.02, 0.06, 0.26, 0.1, 0.03, hex(metal)) }
                }
            }
            light(p.x, p.y, 5, P3(1, 0.9, 0.7) * 0.8)
        }
        for k in 0..<9 { let a = Float(k) / 8 * tau; let q: Float = k == 8 ? 0 : 4; b.cylinder(c.x + cosf(a) * q, 0.2, c.y + sinf(a) * q, 0.24, 0.05, k == 8 ? 6 : 3, white, Skin(.jet, 9, 9), n: 7) }
        light(c.x, c.y, 11, P3(0.5, 0.8, 1) * 0.9)
        // Four more on the banks
        for (x, z, robe) in [(-70, -14, 0x6FBF5E), (-20, -14, 0xE8609A), (-70, -60.4, 0x4E8F5E), (-20.6, -60, 0xF2C230)] as [(Float, Float, Int)] {
            b.box(x, 0.17, z, 1.4, 0.8, 1.4, lioz); figure(x, 0.97, z, 2.8, hex(robe), yaw: 0.8, arms: 0.8, wide: 0.28, Skin(.flood), face: hex(0x5A3A28))
        }
        for q in [P2(-60, -44), P2(-57, -30), P2(-33, -24), P2(-31, -46), P2(-47, -23.4)] {
            b.at(q.x, 0.2, q.y, yaw: q.x) { b.dome(0, 0, 0, 0.8, 0.5, 0.5, white, n: 10, rows: 3); b.beam(P3(0.6, 0.3, 0), P3(0.9, 1.3, 0), 0.2, white); b.box(1.05, 1.2, 0, 0.4, 0.2, 0.2, white); b.box(1.3, 1.22, 0, 0.16, 0.12, 0.14, hex(0xF07B2A)) }
        }
        grove(r.grown(-2), 0.075, size: 1.4, bloom: 0.2) { x, z in simd_length((P2(x, z) - c) / P2(27.4, 25.4)) > 1 }
        for (x, z) in [(-66, -11.4), (-52, -11), (-36, -11), (-24, -11.4), (-19, -28), (-19, -44)] as [(Float, Float)] { palm(x, z, size: 1.5) }
        plaza(Rect(-60, -13.6, -30, -10), 26)
    }

    private func fonteNova() {
        let (r, c) = (Rect(-123.5, -64.5, -73.5, -8.2), P2(-99, -37))
        pavement(r)
        func ring(_ e: Float) -> [P2] { City.oval(c, 12.6 + e, 8 + e, square: 0.66) }
        let y: Float = 0.2
        b.cap(ring(0.6), y, hex(0x4E9440), Skin(.pitch)); pitch(c, y: y)
        // Two tiers that leave the side of the lake open
        let (first, last) = (7, 65)
        var rows: [(Float, Float, Float)] = []
        for k in 0..<13 {
            let (n, low) = (Float(k), k < 6)
            rows.append(low ? (n * 0.8, n * 0.8 + 0.8, 0.7 + n * 0.45) : (n * 0.8 + 0.1, n * 0.8 + 0.9, 0.88 + n * 0.62))
        }
        let seats = [0x2F5FB0, 0xC8281E, 0xEDEBE2]
        for (n, (a, e, h)) in rows.enumerated() {
            let (inner, outer) = (ring(a + 0.6), ring(e + 0.6))
            let foot = n == 0 ? y : n == 6 ? 3.2 : rows[n - 1].2
            for i in first..<last {
                b.quad(P3(inner[i + 1].x, foot, inner[i + 1].y), P3(inner[i].x, foot, inner[i].y), P3(inner[i].x, h, inner[i].y), P3(inner[i + 1].x, h, inner[i + 1].y), hex(n == 6 ? 0xE9E7E0 : 0xBDB6AA))
                b.quad(P3(outer[i].x, h, outer[i].y), P3(outer[i + 1].x, h, outer[i + 1].y), P3(inner[i + 1].x, h, inner[i + 1].y), P3(inner[i].x, h, inner[i].y), hex(seats[(i / 5 + n / 6) % 3]), Skin(.seats), uv: [P2(0, 0), P2(3, 0), P2(3, 2), P2(0, 2)])
            }
            for i in [first, last] {
                let q = [P3(inner[i].x, 0, inner[i].y), P3(outer[i].x, 0, outer[i].y), P3(outer[i].x, h, outer[i].y), P3(inner[i].x, h, inner[i].y)]
                b.quad(q[0], q[1], q[2], q[3], hex(0xD9D5CB)); b.quad(q[1], q[0], q[3], q[2], hex(0xD9D5CB))
            }
        }
        let top: Float = 8.9
        let (wall, out, lip) = (ring(11.2), ring(12), ring(4.4))
        for i in first..<last {
            let j = i + 1
            func lift(_ k: Int) -> Float { k % 2 == 0 ? 0.5 : 0 }
            b.quad(P3(wall[i].x, 0.14, wall[i].y), P3(wall[j].x, 0.14, wall[j].y), P3(wall[j].x, top - 0.6, wall[j].y), P3(wall[i].x, top - 0.6, wall[i].y), hex(0xE3E0D8), Skin(.fins, 1.2, 2.1, seed: 91), uv: [P2(Float(i) * 1.6, 0), P2(Float(j) * 1.6, 0), P2(Float(j) * 1.6, 4), P2(Float(i) * 1.6, 4)], cells: P2(255, 4))
            let q = [P3(out[i].x, top + lift(i), out[i].y), P3(out[j].x, top + lift(j), out[j].y), P3(lip[j].x, top + 2 + lift(j), lip[j].y), P3(lip[i].x, top + 2 + lift(i), lip[i].y)]
            b.quad(q[0], q[1], q[2], q[3], hex(0xF6F5F0), Skin(.flood)); b.quad(q[3], q[2], q[1], q[0], hex(0xD9D7D0))
            b.beam(q[3], q[2], 0.3, white)
            if i % 2 == 0 { b.beam(P3(out[i].x, 0.14, out[i].y), q[0], 0.34, white); b.beam(q[0], q[3], 0.2, hex(0xC9CDCC)) }
        }
        lettering("FONTE NOVA", -99, 0.2, -11.8, size: 0.38, hex(0x24489E))
        for x in stride(from: Float(-121), to: -76, by: 5) { tree(x, -62, size: 1.2); if abs(x + 99) > 14 { palm(x, -11.4, size: 1.3) } }
        plaza(Rect(-121, -17.6, -76, -13), 60)
        mass(Rect(-120, -56, -90, -18), 5)
        light(-105, -37, 15, P3(0.95, 1, 0.9)); light(-93, -37, 15, P3(0.95, 1, 0.9)); light(-108, -13, 12, P3(1, 0.85, 0.6) * 0.8); light(-94, -13, 12, P3(1, 0.85, 0.6) * 0.8); light(-82, -14, 9, P3(1, 0.85, 0.6) * 0.6)
    }

    private func casaDoComercio() {
        let r = Rect(-67.5, -123.5, -32, -75.5)
        pavement(r, color: hex(0xC9C1B0))
        b.slab(r.grown(-1.4), 0.17, Paint.grass, Skin(.grass)); b.slab(Rect(-62, -92, -38, -76.4), 0.19, hex(0xD2C8B6), Skin(.paving))
        // Two concrete shafts carry glass blocks that grow with the height
        let (frame, glass, concrete) = (hex(0xC96A35), hex(0x3E5E6A), hex(0xCFC6B4))
        b.at(-50, 0.17, -100) {
            for x in [-6.4, 6.4] as [Float] { b.box(x, 0, 0, 3.2, 22.6, 7.4, concrete, Skin(.concrete), top: hex(0xB4AC9C)); b.box(x, 22.6, 0, 2, 1.2, 4, concrete) }
            b.box(0, 0, 0, 9.4, 3.6, 8, glass, Skin(.curtain, 1.2, 1.8, seed: 93), top: concrete)
            for (y, h, w, d) in [(5, 4, 17.4, 10.4), (10, 4.4, 22, 12.6), (15.4, 5, 26.6, 14.8)] as [(Float, Float, Float, Float)] {
                b.box(0, y, 0, w, h, d, glass, Skin(.curtain, 0.9, 1, seed: 94), top: hex(0xD9D2C2), under: true)
                for (yaw, long, off) in [(0, w, d / 2), (Float.pi / 2, d, w / 2)] as [(Float, Float, Float)] {
                    for s in [0, Float.pi] as [Float] {
                        b.at(0, 0, 0, yaw: yaw + s) {
                            for e in [y, y + h] { b.beam(P3(-long / 2, e, off + 0.2), P3(long / 2, e, off + 0.2), 0.5, frame) }
                            let n = Int((long / 4.2).rounded())
                            for k in 0...n {
                                let u = mix(-long / 2, long / 2, Float(k) / Float(n))
                                b.beam(P3(u, y, off + 0.2), P3(u, y + h, off + 0.2), 0.34, frame)
                                if k < n { let v = u + long / Float(n); b.beam(P3(u, y, off + 0.2), P3(v, y + h, off + 0.2), 0.26, frame); b.beam(P3(v, y, off + 0.2), P3(u, y + h, off + 0.2), 0.26, frame) }
                            }
                        }
                    }
                }
            }
            b.beam(P3(-6.4, 23.8, 0), P3(-6.4, 28, 0), 0.16, hex(0xC2503F)); b.box(-6.4, 28, 0, 0.24, 0.24, 0.24, hex(0xFF2A1A), Skin(.beacon))
        }
        lettering("CASA DO COMÉRCIO", -50, 0.2, -77, size: 0.19, hex(0x8E3B1E))
        mass(Rect(-60, -107, -40, -93), 14)
        for x in stride(from: Float(-65), to: -33, by: 4.4) { palm(x, -80, size: 1.35); tree(x, -121.4, size: 1.2, bloom: 0.2) }
        for z in stride(from: Float(-118), to: -92, by: 5) { tree(-65.4, z, size: 1.2, bloom: 0.2); tree(-34, z, size: 1.2, bloom: 0.2) }
        plaza(Rect(-61, -91, -39, -78), 40)
        light(-50, -90, 13, P3(1, 0.8, 0.5)); light(-60, -80, 9, P3(1, 0.8, 0.5) * 0.7); light(-40, -80, 9, P3(1, 0.8, 0.5) * 0.7)
    }

    /// Terreiro da Casa Branca: white houses on a wooded slope and the stone boat of Oxum.
    private func casaBranca() {
        let r = Rect(72.5, -64.5, 111.5, -8.2)
        pavement(r)
        b.slab(r.grown(-0.9), 0.17, Paint.grass, Skin(.grass))
        let steps: [(Rect, Float)] = [(Rect(74, -63, 110, -24), 1.6), (Rect(76, -62, 108, -33), 3.2), (Rect(79, -61, 105, -43), 4.8)]
        for (q, y) in steps { b.taper(q.grown(1.2), q, y - 1.6, y, hex(0x5E8A42), Skin(.leaf), top: hex(0x6E9A48), roof: Skin(.grass)) }
        func house(_ x: Float, _ y: Float, _ z: Float, _ w: Float, _ d: Float, _ h: Float = 2.2) {
            b.box(x, y, z, w, h, d, white, Skin(.punched, 1.3, h, seed: 95)); b.box(x, y, z, w + 0.06, 0.5, d + 0.06, hex(0x6FA7C9))
            b.gable(x, y + h, z, w + 0.8, d * 0.24, d + 0.8, hex(tile), Skin(.tile), ends: white)
        }
        house(92, 4.8, -52, 17, 9, 3); house(82.6, 3.2, -38, 7, 5); house(100, 3.2, -38, 8, 5); house(79, 1.6, -28.4, 5, 4.4)
        for k in 0..<12 { b.box(92, mix(0.1, 4.6, Float(k) / 11), mix(-20, -44, Float(k) / 11), 2.6, 0.3, 2.3, lioz) }
        // Boat of Oxum
        b.at(92, 0.17, -14.6) {
            b.cylinder(0, 0, 0, 5.4, 5.4, 0.3, lioz, n: 24, top: hex(0x4FA6BC), roof: Skin(.pool))
            func hull(_ e: Float) -> [P2] { [P2(-3.6, 0.7), P2(-2.4, 1.3), P2(1.6, 1.3), P2(4.4, 0), P2(1.6, -1.3), P2(-2.4, -1.3), P2(-3.6, -0.7)].map { $0 * e } }
            b.prism(hull(0.86), 0.2, 0.8, hex(0xE0A21E)); b.prism(hull(1), 0.8, 1.5, hex(0xF2C230)); b.prism(hull(1.06), 1.5, 1.75, white, top: hex(0xC79A5A))
            b.beam(P3(4.2, 1.6, 0), P3(5.2, 2.9, 0), 0.3, hex(0xF2C230), end: 0.12)
            figure(-0.4, 1.7, 0, 2.2, hex(0xF6D65A), arms: 0.6, wide: 0.28, face: hex(0x5A3A28))
        }
        // Sacred trees tied with white cloth, and strings of paper flags
        for (x, z, y) in [(78.6, -50, 4.8), (105.6, -52, 4.8), (106, -30, 1.6), (88, -31, 1.6)] as [(Float, Float, Float)] {
            b.cylinder(x, y, z, 0.9, 0.55, 4, hex(0x6A5140), n: 9); b.cylinder(x, y + 1.3, z, 0.95, 0.85, 0.8, white, n: 9)
            for q in [P3(0, 4.6, 0), P3(1.7, 4, 0.8), P3(-1.6, 4.2, 0.6), P3(0.3, 4.1, -1.6)] { b.dome(x + q.x, y + q.y - 0.8, z + q.z, 2.1, 1.7, 2.1, hex(random.pick([0x3F6B38, 0x47743F, 0x345F35])), Skin(.leaf), n: 10, rows: 3) }
        }
        for (p, q) in [(P3(80, 6.6, -44), P3(104, 6.6, -44)), (P3(84, 3.6, -24), P3(100, 3.6, -24))] {
            for k in 0..<30 {
                let t = Float(k) / 30
                let c = mix(p, q, t) - P3(0, sinf(t * .pi) * 0.9, 0)
                b.quad(c + P3(0, -0.55, 0), c + P3(0.55, -0.55, 0), c + P3(0.55, 0, 0), c, k % 3 == 0 ? hex(0x8FC4E8) : white)
            }
            for e in [p, q] { b.beam(P3(e.x, 0, e.z), e, 0.14, hex(0x7A5532)) }
        }
        grove(r.grown(-2), 0.03, size: 1.5, bloom: 0.1) { x, z in (x < 75 || x > 109) || (z > -23 && simd_length(P2(x, z) - P2(92, -14.6)) > 8) }
        for q in [P2(84, -47), P2(101, -47), P2(96, -34)] { tree(q.x, q.y, y: q.y < -40 ? 4.8 : 3.2, size: 1.3) }
        folk(Rect(86, -47, 98, -44.6), 26, { _ in 4.8 }, [0xF4F1E8]); plaza(Rect(84, -22, 100, -10), 16)
        mass(Rect(83, -57, 101, -47), 7)
        light(92, -45, 11, P3(1, 0.82, 0.54) * 0.9); light(92, -15, 9, P3(1, 0.85, 0.5) * 0.8); light(82, -34, 8, P3(1, 0.8, 0.5) * 0.6)
    }

    /// Curuzu: terraces of brick and painted houses under the colours of the Ilê Aiyê.
    private func curuzu() {
        let r = Rect(-180, -64.5, -134.5, -8.2)
        pavement(r, color: hex(0xA79C8C))
        for (z0, z1, y) in [(-63.6, -46, 7), (-46, -30, 3.6)] as [(Float, Float, Float)] {
            b.box(r.cx, 0.14, (z0 + z1) / 2, r.w - 1.6, y, z1 - z0, hex(0xA98F78), Skin(.concrete), top: hex(0x9E9484), roof: Skin(.paving))
            for _ in 0..<18 { b.dome(random.range(r.x0 + 2, r.x1 - 2), y * random.range(0.1, 0.7), z1 + 0.1, random.range(0.6, 1.3), 0.8, 0.5, hex(0x4C7A3A), Skin(.leaf), n: 7, rows: 2) }
            b.at(0, y, 0) { brickHomes(Rect(r.x0 + 1.4, z0 + 0.8, r.x1 - 1.4, z1 - 3.4), 3) }
        }
        brickHomes(Rect(-178.6, -28, -160, -11), 3)
        for (k, x) in stride(from: Float(-178), to: -137, by: 5.2).enumerated() {
            for (z, y) in [(-48.4, 7.14), (-32.4, 3.74)] as [(Float, Float)] {
                let c = hex(pastel[(k * 5 + (y > 5 ? 2 : 0)) % pastel.count])
                let h: Float = k % 3 == 0 ? 3 : 2.1
                b.box(x + 2, y, z, 4.6, h, 3.4, c, Skin(.punched, 1.15, 1, seed: UInt8(k)), top: hex(0xA8A296))
                if k % 2 == 0 { b.cylinder(x + 1, y + h, z - 0.6, 0.5, 0.56, 0.7, hex(0x2F6FB5), n: 10, top: hex(0x3E80C6)) } else { b.gable(x + 2, y + h, z, 4.8, 0.8, 3.7, hex(random.pick(Paint.roofs)), Skin(.tile), ends: c) }
            }
        }
        for (z, y0, y1) in [(-29, 0.14, 3.74), (-45, 3.74, 7.14)] as [(Float, Float, Float)] { for k in 0..<9 { b.box(-157.4, y0, z + 3.4 - Float(k) * 0.4, 2.2, (y1 - y0) * Float(k + 1) / 9, 0.42, lioz) } }
        // Hall in yellow, red, black and white
        b.box(-147, 0.14, -19, 18, 8.4, 12, hex(0xF2C230), Skin(.punched, 1.5, 2.1, seed: 97), top: hex(0xB9B4AA))
        for (k, c) in [0xD0241E, 0x1E1E20, 0xF4F1E8, 0xD0241E, 0x1E1E20].enumerated() { b.box(-154.6 + Float(k) * 3.8, 0.14, -12.9, 1.5, 8.8, 0.3, hex(c)); b.box(-137.9, 0.14, -23.6 + Float(k) * 2.3, 0.3, 8.8, 0.9, hex(c)) }
        b.box(-147, 8.54, -19, 18.6, 0.4, 12.6, hex(0x1E1E20), under: true)
        lettering("ILÊ AIYÊ", -147, 9, -13.4, size: 0.32, hex(0xF2C230), Skin(.neon))
        mass(Rect(-156, -25, -138, -13), 8)
        folk(Rect(-156, -11.8, -138, -9.4), 60, { _ in 0.14 }, [0xF2C230, 0xD0241E, 0x1E1E20, 0xF4F1E8]); plaza(Rect(-178, -11, -138, -9), 20)
        for (x, z) in [(-158, -24), (-159, -14)] as [(Float, Float)] { tree(x, z, size: 1.4, bloom: 0) }
        light(-147, -11, 11, P3(1, 0.75, 0.4)); light(-168, -30, 10, P3(1, 0.65, 0.3) * 0.7); light(-160, -47, 10, P3(1, 0.65, 0.3) * 0.7); light(-145, -40, 10, P3(1, 0.65, 0.3) * 0.7)
    }

    private func metro() {
        let (z, y): (Float, Float) = (-130, 5.3)
        b.box(-95, y - 0.7, z, 400, 0.7, 5, hex(0xCFC8BA), under: true)
        for s in [-1, 1] as [Float] { b.box(-95, y, z + s * 2.4, 400, 0.4, 0.2, hex(0xDAD6CC)) }
        for x in stride(from: Float(-286), to: 100, by: 9) where !town.avenues.contains(where: { !$0.alongX && abs($0.center - x) < $0.half + 0.8 }) { b.box(x, 0, z, 0.9, y - 1.2, 0.9, hex(0xBDB6AA)); b.box(x, y - 1.2, z, 1, 0.5, 3.6, hex(0xBDB6AA), under: true) }
        for (x, long) in [(-50, 26), (96, 24)] as [(Float, Float)] {
            for s in [-1, 1] as [Float] { b.box(x, y - 0.4, z + s * 3.5, long, 0.6, 2, hex(0xC9C1B0), under: true); for k in 0..<5 { b.box(x - long / 2 + 1 + Float(k) * (long - 2) / 4, 0, z + s * 4.2, 0.6, y + 3, 0.6, white) } }
            b.at(x, y + 2.8, z) { b.vault(0, 0, 0, long + 2, 2.6, 10, hex(0xEDEFEE), Skin(.shed), ends: hex(0x4E6470)) }
            plaza(Rect(x - long / 2 + 1, z + 2.8, x + long / 2 - 1, z + 4), 14, still: true, y: y + 0.22)
            light(x, z + 4, 10, P3(0.8, 0.95, 1) * 0.8)
        }
        b.box(108.6, 0.14, z, 2, y + 3, 9, white, Skin(.curtain, 1.5, 2.1, seed: 99), top: white); b.box(110, 2.9, z, 2, 0.3, 6, hex(0x2F6FB5), under: true)
    }

    private func bay() {
        sailing([P2(-120, 172), P2(-74, 176), P2(-38, 176), P2(-28, 198), P2(-66, 208), P2(-126, 200), P2(-134, 184)], tide, .sail, speed: 0.8, every: 34, colors: [0xC8281E, 0x2F6FB5, 0xE8B04A, 0xF4F1E8, 0x2E8B57])
        sailing([P2(26, 204), P2(28, 172), P2(62, 146), P2(104, 146), P2(122, 164), P2(92, 192), P2(54, 208)], tide, .sail, speed: 0.9, every: 30, colors: [0xF4F1E8, 0x2F6FB5, 0xC8281E, 0xF4F1E8])
        sailing([P2(204, 100), P2(206, 40), P2(205, -40), P2(207, -110), P2(206, -200)], tide, .sail, speed: 1, every: 46)
        sailing([P2(-136, 158), P2(-138, 172), P2(-146, 204), P2(-150, 262)], tide, .ferry, speed: 1.4, every: 60, colors: [0x2F6FB5])
        sailing([P2(-40, 162), P2(-46, 178), P2(-42, 206), P2(-30, 262)], tide, .ferry, speed: 2, every: 70, colors: [0xF07B2A])
        for (x, z, yaw, k) in [(-26, 192, 0.5, 0), (12, 168, -0.4, 1), (-48, 184, 0.7, 2), (30, 188, 0.2, 3)] as [(Float, Float, Float, Int)] { saveiro(x, z, yaw, [0x2F6FB5, 0xC8281E, 0x2E8B57, 0xE8B04A][k], sail: [0xF1E6CC, 0xF4F1E8, 0xEBD6A8, 0xF1E6CC][k]) }
        // Freighters waiting for the port
        for (x, z, c) in [(70, 200, 0xA33A2C), (-96, 190, 0x2B4A6E)] as [(Float, Float, Int)] {
            b.at(x, tide, z, yaw: 0.24) {
                b.prism([P2(-13, 2.6), P2(10, 2.6), P2(14, 0), P2(10, -2.6), P2(-13, -2.6)], 0, 2.4, hex(c), top: hex(0x8A6A5A))
                for k in 0..<5 { for j in 0..<2 { b.box(-6 + Float(k) * 3.2, 2.4, Float(j) * 2.2 - 1.1, 3, 1 + Float((k * 3 + j) % 3) * 0.9, 2, hex([0xC8281E, 0x2F6FB5, 0xE8B04A, 0x2E8B57, 0xE07B22][(k + j) % 5]), Skin(.shed)) } }
                b.box(-10.6, 2.4, 0, 3, 4, 4.4, white, Skin(.ribbon, 0.8, 1)); b.cylinder(-11.4, 6.4, 0, 0.7, 0.6, 1.6, hex(c), n: 10, top: dark)
            }
        }
    }
}

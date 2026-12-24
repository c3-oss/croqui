import Foundation
import simd

extension Town {
    fileprivate static let (river, tiete) = (Rect(-300, 161, 300, 179), Rect(-232, -300, -214, 179))
    fileprivate static let valley = Rect(12, -166, 34, -74)
    fileprivate static let rail = Rect(-202, -181.5, 300, -174.5)

    static let saoPaulo = Town(
        "São Paulo", "terra da garoa", latitude: -23.55,
        avenues: [
            Road.avenues([(-204, 4), (-100, 4.5), (-44, 4), (0, 7), (60, 4), (120, 5), (151, 4), (187, 3.5), (240, 4)]),
            Road.avenues([(-240, 4), (-206, 4), (-100, 4.5), (-26, 4), (23, 5), (66, 5), (128, 4), (186, 4), (240, 4)], alongX: false),
        ].flatMap { $0 },
        landmarks: [
            Rect(-13, -27, 13, -7), Rect(-14, 7, 14, 30), Rect(31, -24, 51, -7), Rect(-62, 7, -36, 28),
            Rect(74, -25, 94, -7), Rect(103, -23, 119, -7), Rect(-86, -24, -64, -7), Rect(-64, -95.5, -31, -60),
            Rect(-53, -123, -33, -104.5), Rect(-86, -127, -58, -104.5), Rect(-20, -131, 7, -104.5), Rect(38, -146, 57, -126),
            Rect(38, -122, 58, -104.5), Rect(71, -95, 101, -48), Rect(104, -95, 124, -48), Rect(-82, -200, -30, -157),
            Rect(72, -169, 110, -139), Rect(-162, -140, -124, -108), Rect(-160, -40, -110, -7), Rect(-201, -40, -167, -7),
            Rect(-152, 34, -132, 56), Rect(-142, 69, -114, 93), Rect(33, 65, 61, 90), Rect(73, 36, 181, 126),
            Rect(84, 128, 92, 147), Rect(148, 128, 156, 147), Rect(84, 183, 92, 206), Rect(148, 183, 156, 206),
            Rect(160, 191, 236, 236), Rect(134, 208, 157, 236), Rect(-182, 191, -105, 206), Rect(-182, 208, -105, 236),
            Rect(134, -67, 182, -7), Rect(10, -168, 36, -72),
        ],
        places: [
            Place(name: "MASP", note: "Lina Bo Bardi · 1968", x: 1, z: -12, zoom: 46),
            Place(name: "Avenida Paulista", note: "Conjunto Nacional · 1956", x: -46, z: 3, zoom: 66),
            Place(name: "Edifício Fiesp", note: "Rino Levi · 1979", x: 38, z: -18, zoom: 58),
            Place(name: "Torre da Gazeta", note: "Avenida Paulista", x: 77, z: -26, zoom: 78),
            Place(name: "Edifício Copan", note: "Oscar Niemeyer · 1966", x: -51, z: -82, zoom: 58),
            Place(name: "Edifício Itália", note: "Franz Heep · 1965", x: -53, z: -121, zoom: 66),
            Place(name: "Theatro Municipal", note: "Ramos de Azevedo · 1911", x: -6, z: -116, zoom: 46),
            Place(name: "Vale do Anhangabaú", note: "Viaduto do Chá · Santa Ifigênia", x: 23, z: -124, zoom: 62),
            Place(name: "Altino Arantes", note: "O antigo Banespão · 1947", x: 39, z: -138, zoom: 74),
            Place(name: "Catedral da Sé", note: "Marco zero da cidade", x: 82, z: -74, zoom: 58),
            Place(name: "Liberdade", note: "Rua Galvão Bueno", x: 113, z: -68, zoom: 40),
            Place(name: "Estação da Luz", note: "Inaugurada em 1901", x: -58, z: -174, zoom: 56),
            Place(name: "Mercadão", note: "Mercado Municipal · 1933", x: 89, z: -153, zoom: 48),
            Place(name: "Minhocão", note: "Elevado João Goulart · 1971", x: -112, z: -98, zoom: 54),
            Place(name: "Memorial da América Latina", note: "Oscar Niemeyer · 1989", x: -142, z: -123, zoom: 50),
            Place(name: "Sesc Pompeia", note: "Lina Bo Bardi · 1982", x: -189, z: -30, zoom: 60),
            Place(name: "Pacaembu", note: "Inaugurado em 1940", x: -135, z: -23, zoom: 50),
            Place(name: "Feira livre", note: "Vila Madalena", x: -139, z: 42, zoom: 28),
            Place(name: "Instituto Tomie Ohtake", note: "Ruy Ohtake · 2001", x: -133, z: 77, zoom: 56),
            Place(name: "Hotel Unique", note: "Ruy Ohtake · 2002", x: 46, z: 74, zoom: 42),
            Place(name: "Parque Ibirapuera", note: "Inaugurado em 1954", x: 124, z: 80, zoom: 92),
            Place(name: "Museu do Ipiranga", note: "Tommaso Bezzi · 1895", x: 158, z: -38, zoom: 58),
            Place(name: "Ponte Estaiada", note: "Octávio Frias de Oliveira · 2008", x: 112, z: 152, zoom: 82),
            Place(name: "Paraisópolis", note: "Zona sul", x: 184, z: 214, zoom: 58),
            Place(name: "Raia Olímpica", note: "Cidade Universitária", x: -140, z: 208, zoom: 64),
            Place(name: "Pico do Jaraguá", note: "1.135 metros", x: -256, z: -72, zoom: 90),
        ],
        day: [
            .over(10, -40, 190, 5.55, garoa: 0.2, hold: 6.5, drift: P3(-0.9, -0.9, -0.012)),
            .at("Estação da Luz", 6.5, garoa: 0.12, drift: P3(0.6, 0, -0.012)),
            .at("Mercadão", 7.2, drift: P3(-0.4, 0.4, -0.012)),
            .at("Altino Arantes", 7.8, drift: P3(0.3, 0.3, 0)),
            .at("Vale do Anhangabaú", 8.3, drift: P3(0, 1.4, 0)),
            .at("Catedral da Sé", 8.9, drift: P3(0, -0.5, -0.014)),
            .at("Edifício Copan", 9.6, drift: P3(0.7, 0, -0.01)),
            .at("Minhocão", 10.2, hold: 5, drift: P3(-2.6, 0, 0)),
            .at("Sesc Pompeia", 10.9, drift: P3(0.4, 0.2, -0.012)),
            .at("Pacaembu", 13.4, drift: P3(0.4, 0.4, -0.01)),
            .at("Feira livre", 14.1, garoa: 0.1, hold: 4.6, drift: P3(0, 0.7, -0.01)),
            .at("MASP", 14.9, garoa: 1, hold: 7, drift: P3(0.35, 0, -0.016)),
            .at("Avenida Paulista", 15.6, garoa: 0.55, hold: 4.8, drift: P3(-1.4, 0, 0)),
            .at("Parque Ibirapuera", 16.4, hold: 6.4, drift: P3(1, 0.2, -0.014)),
            .at("Museu do Ipiranga", 17.1, hold: 5, drift: P3(0, 0.6, -0.008)),
            .at("Paraisópolis", 17.7, hold: 5.4, drift: P3(-0.9, 0, 0)),
            .at("Ponte Estaiada", 18.5, hold: 6.6, drift: P3(0.5, -0.2, -0.014)),
            .at("Hotel Unique", 19.4, hold: 4.8, drift: P3(0.3, 0.1, -0.014)),
            .at("Edifício Fiesp", 20.1, hold: 5.2, drift: P3(0.7, 0, 0.004)),
            .at("MASP", 20.8, hold: 5.4, drift: P3(-0.4, 0, -0.012), turn: 0),
            .at("Liberdade", 21.7, garoa: 0.2, hold: 5.4, drift: P3(0, -0.8, -0.006)),
            .at("Edifício Copan", 23.2, garoa: 0.85, hold: 6, drift: P3(0.6, 0, -0.01)),
            .over(30, -60, 150, 26.6, garoa: 0.5, hold: 4.5, drift: P3(-0.8, -0.6, 0.012)),
        ],
        district: { x, z in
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
        },
        build: { $0.saoPaulo() }
    ) { town in
        town.open = [river, tiete, valley, rail]
        // Stretches of avenue carried over water, the valley and the railway.
        town.bridges = [
            Rect(-104.5, 154, -95.5, 184), Rect(18, 154, 28, 184), Rect(182, 154, 190, 184),
            Rect(-237, -104.5, -209, -95.5), Rect(-237, -7, -209, 7), Rect(-237, 56, -209, 64),
            Rect(12, -104.5, 34, -95.5),
        ]
            + [(-206, 4), (-100, 4.5), (-26, 4), (23, 5), (66, 5), (128, 4), (186, 4), (240, 4)].map { (c: Float, h: Float) in
                Rect(c - h, -182, c + h, -174)
            }
        town.closed = [Rect(-244, 155, 300, 183.5), Rect(-236, -300, -210, 183), rail, valley]
        town.clear = [Rect(-237, -300, -210, 184), Rect(-300, 155, 300, 183.5), rail.grown(0.8), valley.grown(2)]
        town.views = [
            (Rect(-13, -27, 13, -7), 5), (Rect(-64, -95.5, -31, -60), 8), (Rect(-20, -131, 7, -104.5), 4.5), (Rect(10, -168, 36, -72), 4),
            (Rect(71, -95, 101, -48), 5), (Rect(104, -95, 124, -48), 3.5), (Rect(-82, -200, -30, -157), 5), (Rect(72, -169, 110, -139), 4.5),
            (Rect(-162, -140, -124, -108), 5), (Rect(-196, -103.5, -70, -96.5), 6), (Rect(-160, -40, -110, -7), 5), (Rect(-201, -40, -167, -7), 5),
            (Rect(-152, 34, -132, 56), 3.5), (Rect(33, 65, 61, 90), 5), (Rect(73, 36, 181, 126), 4), (Rect(134, -67, 182, -7), 5),
        ]
        town.busy = [Rect(-300, -9, 300, 9)]
        town.trains = [
            Line(z: 156.4, y: 0.13, way: 1, phase: 0, cars: 8, color: 0xC8281E), Line(z: 157.8, y: 0.13, way: -1, phase: 31, cars: 8, color: 0xC8281E),
            Line(z: -176.7, y: -2.14, way: 1, phase: 12, cars: 7, color: 0x1F5FA8, from: -196, wrecked: true),
            Line(z: -179.3, y: -2.14, way: -1, phase: 40, cars: 7, color: 0xC8281E, from: -196, wrecked: true),
        ]
        town.thermals = [P3(30, 27, 172), P3(-196, 24, -60)]
        town.channel = (170, -1.35)
        town.flights = [
            (true, 2, 15, 1), (true, -3, 19, -1), (true, -100, 24, 1), (true, -98, 28, -1), (true, 60, 22, 1), (true, 122, 26, -1), (true, -44, 32, 1), (true, 151, 18, 1), (true, 240, 24, -1),
            (false, 23, 21, 1), (false, 26, 26, -1), (false, -26, 23, 1), (false, 66, 29, -1), (false, -100, 20, 1), (false, 128, 25, -1), (false, 186, 21, 1), (false, -206, 26, 1),
        ]
        town.water = [river, tiete]
        town.parks = [Rect(73, 36, 181, 126), Rect(-292, -120, -246, -24), valley, Rect(134, -67, 182, -7)]
    }
}

private let white = hex(0xEDE9DF)
private let stone = hex(0xCFC5B0)
private let grey = hex(0xB3AEA4)
private let dark = hex(0x2E363A)
private let copper = hex(0x7FA593)

extension City {
    fileprivate func saoPaulo() {
        masp()
        trianon()
        fiesp()
        conjuntoNacional()
        gazeta()
        rosas()
        tower()
        copan()
        italia()
        republica()
        municipal()
        altino()
        martinelli()
        anhangabau()
        cathedral()
        liberdade()
        luz()
        mercadao()
        memorial()
        minhocao()
        pacaembu()
        pompeia()
        feira()
        ohtake()
        unique()
        ibirapuera()
        estaiada()
        paraisopolis()
        usp()
        ipiranga()
        rivers()
        jaragua()
    }

    // MARK: Paulista

    private func masp() {
        let red = hex(0xCB2118)
        let concrete = hex(0xB5B0A6)
        pavement(Rect(-13, -27, 13, -7), Skin(.paulista))
        b.slab(Rect(-12, -25, 12, -9), 0.17, hex(0xA9A498), Skin(.paving))
        b.at(0, 0.14, -17) {
            b.box(0, 3.3, 0, 23.4, 0.55, 8.6, concrete, Skin(.concrete), under: true)
            b.box(0, 3.85, 0, 23.1, 2.9, 8.3, hex(0x3A4448), Skin(.curtain, 0.52, 2.9, seed: 41))
            b.box(0, 6.75, 0, 23.4, 0.5, 8.6, concrete, Skin(.concrete), top: hex(0xC6C1B6))
            for z in [-5.1, 5.1] as [Float] {
                for x in [-12.4, 12.4] as [Float] { b.box(x, 0, z, 1.25, 8.6, 1.5, red, Skin(.flood)) }
                b.box(0, 7.5, z, 23.55, 1.1, 1.5, red, Skin(.flood), top: red, roof: Skin(.flood), under: true)
            }
            b.box(-6.5, 0, 0, 1.2, 3.3, 1.2, hex(0x8A9AA0), Skin(.curtain, 0.6, 3.3))
            for k in 0..<7 { b.box(6.2 + Float(k) * 0.42, 0, 0, 0.42, 3.2 - Float(k) * 0.44, 1.5, red * 0.9) }
            for x in stride(from: Float(-9), to: 10, by: 2.6) {
                let p = b.world(x, 0.05, 2.9)
                add(.stall, Instance(p.x, p.y, p.z, tint: hex(random.pick([0xC8352B, 0xEDE9DF, 0x2F6FB5, 0xE8B04A])), scale: 0.8))
            }
        }
        b.box(0, 0.14, -25.6, 23, 0.9, 1.1, concrete, Skin(.concrete), top: hex(0x5E8A3F))
        mass(Rect(-12, -21, 12, -13), 5)
        plaza(Rect(-11.5, -23, 11.5, -8), 70)
        light(0, -17, 15, P3(1, 0.35, 0.22) * 0.75)
        light(0, -9, 10, P3(1, 0.9, 0.75) * 0.5)
    }

    private func trianon() {
        let r = Rect(-14, 7, 14, 30)
        pavement(r, Skin(.paulista))
        b.slab(Rect(-12.6, 8.6, 12.6, 28.8), 0.18, Paint.grass * 0.85, Skin(.grass))
        for x in [-6, 0, 6] as [Float] { b.slab(Rect(x - 0.45, 7, x + 0.45, 30), 0.19, hex(0xCDBE9C), Skin(.paving)) }
        b.slab(Rect(-13, 18, 13, 19), 0.2, hex(0xCDBE9C), Skin(.paving))
        grove(Rect(-12, 9, 12, 28), 0.34, size: 1.5, bloom: 0.03) { x, z in abs(z - 18.5) > 0.9 }
        plaza(Rect(-12, 18, 12, 19), 10)
    }

    private func fiesp() {
        let r = Rect(31, -24, 51, -7)
        pavement(r, Skin(.paulista))
        b.box(41, 0.14, -15.4, 17, 2.4, 13.6, hex(0x40494C), Skin(.curtain, 1, 2.4, seed: 9))
        let led = Skin(.led, 0.44, 0.44)
        let side = Skin(.fins, 0.6, 0.66, seed: 12)
        b.taper(Rect(33, -21.6, 49, -8.8), Rect(33.6, -21.2, 48.4, -17), 2.54, 28, hex(0x3C4245), faces: [led, side, led, side], top: hex(0x55595A))
        b.box(41, 28, -19.1, 8, 1.2, 2.6, hex(0x4A5052))
        mass(Rect(33, -21, 49, -10), 24)
        light(41, -6, 13, P3(1, 0.25, 0.5) * 0.6)
        plaza(Rect(32, -9, 50, -7.4), 14)
    }

    private func conjuntoNacional() {
        let r = Rect(-62, 7, -36, 28)
        pavement(r, Skin(.paulista))
        b.box(-49, 0.14, 17.6, 24, 3.4, 18, hex(0xD5CFC1), Skin(.shop, 1.5, 3.4, seed: 77), top: hex(0xB2432F))
        b.box(-49, 3.54, 17.6, 24.6, 0.5, 18.6, white, under: true)
        b.dome(-42.5, 4.04, 21, 3.2, 2, 3.2, hex(0xD8D5CC), Skin(.glassroof, 1.5, 1.5), n: 20, rows: 5)
        b.box(-50, 4.04, 13.6, 21, 18, 6.4, hex(0xC9C4B8), Skin(.concrete), front: Skin(.ribbon, 0.75, 0.68, seed: 31), top: hex(0x9B968C))
        for x in stride(from: Float(-60), through: -40, by: 2.5) { b.box(x, 4.04, 13.6, 0.22, 18.1, 6.8, hex(0xB3AEA2)) }
        b.box(-50, 22.04, 13.6, 7, 1.1, 4, grey)
        b.box(-50, 23.14, 13.6, 7.4, 2.4, 4.6, dark, Skin(.clock, 99, 99))
        mass(Rect(-61, 9, -37, 26), 4)
        mass(Rect(-60, 10, -40, 17), 22)
        light(-49, 5, 12, P3(1, 0.85, 0.65) * 0.5)
        plaza(Rect(-61, 7.2, -37, 8.4), 22)
    }

    private func gazeta() {
        pavement(Rect(74, -25, 94, -7), Skin(.paulista))
        for k in 0..<7 { b.box(84, 0.14, -9.2 - Float(k) * 0.35 - 0.6, 13, 0.24 * Float(k + 1), 0.35, hex(0xA9A399)) }
        b.box(84, 0.14, -17.6, 17, 2.4, 11, hex(0x8F8A80), Skin(.curtain, 1.1, 2.4, seed: 8))
        b.box(84, 2.54, -17.6, 15, 16, 9.6, hex(0xC3BAA8), Skin(.concrete), front: Skin(.fins, 0.7, 0.66, seed: 5), top: hex(0x9B968C))
        b.box(84, 18.54, -17.6, 8, 1.4, 6, hex(0xA9A399))
        let amber = hex(0xF0C24A)
        b.lattice(84, 19.9, -17.6, 2.1, 0.3, 22, 13, 0.2, [amber, amber, hex(0xF2EFE6)], Skin(.flood))
        b.beam(P3(84, 41.8, -17.6), P3(84, 46, -17.6), 0.16, white, Skin(.flood))
        for y in [31, 41.8, 46] as [Float] { b.box(84, y, -17.6, 0.5, 0.5, 0.5, hex(0xFF2A1A), Skin(.beacon)) }
        mass(Rect(76, -23, 92, -12), 18)
        light(84, -10, 9, P3(1, 0.8, 0.4) * 0.6)
        plaza(Rect(77, -12, 91, -8), 40, still: true, y: 0.9)
    }

    private func rosas() {
        let r = Rect(103, -23, 119, -7)
        pavement(r, Skin(.paulista))
        b.slab(r.grown(-1), 0.18, Paint.grass, Skin(.grass))
        let cream = hex(0xE8DCC2)
        b.box(108.5, 0.14, -13, 7, 2.3, 5, cream, Skin(.arches, 0.95, 1.15, seed: 3))
        b.taper(Rect(104.8, -15.7, 112.2, -10.3), Rect(105.8, -14.7, 111.2, -11.3), 2.44, 3.7, hex(0x5E6670), Skin(.tile), top: hex(0x6C747C))
        b.box(106.2, 2.4, -10.6, 0.5, 1, 0.5, cream)
        for x in stride(from: Float(114), to: 118, by: 0.8) {
            for z in stride(from: Float(-15), to: -8.6, by: 0.8) {
                b.dome(x, 0.16, z, 0.26, 0.4, 0.26, hex(random.pick([0xD9466B, 0xE8E2D8, 0xC72C41, 0xE7A3B8])), Skin(.flower), n: 6, rows: 2)
            }
        }
        b.box(112, 0.14, -20.2, 12, 23, 5, hex(0x2B4652), Skin(.curtain, 0.7, 0.7, seed: 66), top: hex(0x7C8388))
        mass(Rect(106, -22.6, 118, -18), 23)
        mass(Rect(105, -15, 112, -10), 3)
        plaza(Rect(113, -17, 118.4, -8), 8)
    }

    private func tower() {
        pavement(Rect(-86, -24, -64, -7), Skin(.paulista))
        build(.office, Rect(-85, -22, -76.5, -9), 17)
        b.box(-70.5, 0.14, -15.5, 10, 13, 10, hex(0x8E979A), Skin(.ribbon, 0.8, 0.68, seed: 90), top: hex(0x9B968C))
        mass(Rect(-75, -20, -66, -11), 13)
        let red = hex(0xD2402F)
        b.lattice(-70.5, 13.1, -15.5, 3.1, 0.34, 27, 14, 0.24, [red, hex(0xF2EFE6)], Skin(.flood))
        b.beam(P3(-70.5, 40, -15.5), P3(-70.5, 45, -15.5), 0.18, white, Skin(.flood))
        for y in [27, 40, 45] as [Float] { b.box(-70.5, y, -15.5, 0.5, 0.5, 0.5, hex(0xFF2A1A), Skin(.beacon)) }
        light(-70, -8, 9, P3(1, 0.35, 0.25) * 0.5)
    }

    // MARK: Center

    private func copan() {
        pavement(Rect(-64, -95.5, -31, -60))
        let n = 56
        func line(_ off: Float) -> [P2] {
            (0...n).map { i in
                let t = Float(i) / Float(n)
                let x = mix(-14.5, 14.5, t)
                let z = -5.2 * sinf(t * tau)
                let slope = -5.2 * tau / 29 * cosf(t * tau)
                return P2(x, z) + simd_normalize(P2(-slope, 1)) * off
            }
        }
        let front = line(2.6)
        let back = Array(line(-2.6).reversed())
        let concrete = hex(0xDDD6C8)
        b.at(-47.5, 0.14, -78) {
            b.box(0, 0, 0, 31, 1.7, 17, hex(0x9A9488), Skin(.shop, 1.5, 1.7, seed: 21), top: hex(0xA9A499))
            for (side, skin) in [(front, Skin(.brise, 1.1, 0.72, seed: 50)), (back, Skin(.brise, 1.1, 0.72, seed: 51))] {
                for i in 0..<n {
                    func normal(_ k: Int) -> P3 {
                        let d = side[min(k + 1, n)] - side[max(k - 1, 0)]
                        return P3(-d.y, 0, d.x)
                    }
                    let (p, q) = (side[i], side[i + 1])
                    let u0 = Float(i) / Float(n) * 32
                    let u1 = Float(i + 1) / Float(n) * 32
                    b.quad(
                        P3(p.x, 1.7, p.y), P3(q.x, 1.7, q.y), P3(q.x, 25, q.y), P3(p.x, 25, p.y), concrete, skin,
                        uv: [P2(u0, 0), P2(u1, 0), P2(u1, 25), P2(u0, 25)], normals: [normal(i), normal(i + 1), normal(i + 1), normal(i)], cells: P2(255, 25))
                }
            }
            b.wall(front[n], back[0], 1.7, 25, concrete, Skin(.concrete))
            b.wall(back[n], front[0], 1.7, 25, concrete, Skin(.concrete))
            b.cap(front + back, 25, hex(0xB9B2A5))
            for t in [0.16, 0.38, 0.62, 0.84] as [Float] {
                let x = mix(-14.5, 14.5, t)
                b.box(x, 25, -5.2 * sinf(t * tau), 2.6, 1.4, 1.8, hex(0xC9C1B2))
            }
        }
        mass(Rect(-62, -84, -33, -72), 22)
        build(.old, Rect(-63, -94.5, -50, -87.5), 11)
        build(.old, Rect(-49, -94.5, -32, -88.5), 13)
        light(-47, -68, 10, P3(1, 0.75, 0.45) * 0.7)
        plaza(Rect(-62, -69, -33, -61), 34)
        grove(Rect(-62, -66, -33, -61), 0.06)
    }

    private func italia() {
        pavement(Rect(-53, -123, -33, -104.5))
        func lens(_ a: Float, _ d: Float) -> [P2] {
            (0..<44).map { i in
                let t = -Float(i) / 44 * tau
                let c = cosf(t)
                let s = sinf(t)
                return P2(copysignf(powf(abs(c), 0.8), c) * a, copysignf(powf(abs(s), 0.9), s) * d)
            }
        }
        b.at(-43, 0.14, -113.5) {
            let shell = hex(0xB59C80)
            b.box(-6.4, 0, 2.4, 5, 8, 11, shell * 0.95, Skin(.punched, 0.8, 0.62, seed: 4), top: grey)
            b.box(6.4, 0, 2.4, 5, 8, 11, shell * 0.95, Skin(.punched, 0.8, 0.62, seed: 5), top: grey)
            b.prism(lens(7.2, 4.3), 0, 34, shell, Skin(.fins, 0.62, 0.72, seed: 45), top: hex(0xA59C90), rounded: true)
            b.prism(lens(7.6, 4.6), 33.2, 34, shell * 1.05, rounded: true)
            b.prism(lens(5.6, 3.2), 34, 36.2, hex(0x3B4448), Skin(.curtain, 0.6, 2.2, seed: 2), top: hex(0x8D877C), rounded: true)
            b.prism(lens(5.9, 3.5), 36.2, 36.5, hex(0xFFD9A0), Skin(.neon), top: hex(0x8D877C), rounded: true)
            b.beam(P3(0, 36.5, 0), P3(0, 40.5, 0), 0.16, white)
            b.box(0, 40.5, 0, 0.4, 0.4, 0.4, hex(0xFF2A1A), Skin(.beacon))
        }
        mass(Rect(-50, -118, -36, -109), 33)
        plaza(Rect(-52, -107, -34, -105), 14)
    }

    private func republica() {
        let r = Rect(-86, -127, -58, -104.5)
        pavement(r)
        b.slab(r.grown(-1.2), 0.18, Paint.grass, Skin(.grass))
        b.ribbon([P3(-85, 0.2, -106), P3(-76, 0.2, -112), P3(-70, 0.2, -113), P3(-59, 0.2, -106)], 1.4, 0, hex(0xCDBE9C), Skin(.paving))
        let blob = (0..<22).map { i -> P2 in
            let a = -Float(i) / 22 * tau
            return P2(-73, -109.6) + P2(cosf(a) * 4.2, sinf(a) * 1.9) * (1 + 0.18 * sinf(a * 3))
        }
        b.cap(blob, 0.22, hex(0x47705E), Skin(.water))
        b.box(-72, 0.14, -121, 19, 3.6, 5, hex(0xE3C27A), Skin(.arches, 1, 1.8, seed: 13), top: grey)
        b.box(-72, 0.14, -121, 5, 4.6, 5.8, hex(0xE8CB88), Skin(.arches, 1, 2.3, seed: 14), top: grey)
        b.gable(-72, 4.74, -121, 5.2, 1, 6, hex(0x8F4A38), Skin(.tile), ends: hex(0xE8CB88), turned: true)
        mass(Rect(-81, -123, -63, -119), 3)
        grove(Rect(-85, -118, -59, -105.6), 0.13, size: 1.25) { x, z in simd_distance(P2(x, z), P2(-73, -109.6)) > 5 }
        plaza(Rect(-84, -117, -60, -106), 26)
        light(-72, -112, 12, P3(1, 0.75, 0.42) * 0.7)
    }

    private func municipal() {
        pavement(Rect(-20, -131, 7, -104.5))
        let sand = hex(0xDCC49A)
        let trim = hex(0xEAD9B6)
        b.at(-6.5, 0.14, -118.5) {
            for k in 0..<4 { b.box(0, 0, 10.4 - Float(k) * 0.35, 12, 0.18 * Float(k + 1), 0.7, trim) }
            b.box(0, 0, 0, 17.4, 5, 18, sand, Skin(.arches, 1.15, 2.5, seed: 11), top: hex(0xB4AC9C))
            b.box(0, 5, 0, 18, 0.4, 18.6, trim, under: true)
            for x in [-7.4, 7.4] as [Float] {
                b.box(x, 0, 8.4, 3.6, 6, 3, sand * 1.03, Skin(.arches, 1.2, 3, seed: 17))
                b.gable(x, 6, 8.4, 3.8, 1, 3.2, trim, turned: true)
                b.box(x, 7, 8.9, 0.4, 1, 0.4, copper)
            }
            for k in 0..<8 {
                let x = mix(-4.8, 4.8, Float(k) / 7)
                b.cylinder(x, 1.4, 9.35, 0.23, 0.2, 3.4, trim, n: 10)
            }
            b.box(0, 4.8, 9.3, 11, 0.7, 1.4, trim, under: true)
            b.box(0, 5.4, 4.6, 11.5, 2.4, 6.4, sand, Skin(.arches, 1.1, 2.4, seed: 18))
            b.vault(0, 7.8, 4.6, 11.9, 1.9, 6.8, copper, Skin(.shed), ends: sand)
            b.box(0, 5.4, -4, 10.5, 5, 8, sand * 0.96, Skin(.punched, 1.4, 2.5, seed: 19))
            b.gable(0, 10.4, -4, 11, 1.8, 8.5, copper * 0.95, Skin(.shed), hip: 3)
        }
        mass(Rect(-15, -128, 2, -110), 6)
        for x in [-18.6, -16.8, 3.6, 5.4] as [Float] { for z in [-126, -119, -112, -107] as [Float] { palm(x, z, size: 1.15) } }
        light(-6.5, -106, 12, P3(1, 0.72, 0.36) * 0.9)
        light(-17, -118, 7, P3(1, 0.72, 0.36) * 0.6)
        light(5, -118, 7, P3(1, 0.72, 0.36) * 0.6)
        plaza(Rect(-18, -108, 5, -105), 24)
    }

    private func altino() {
        pavement(Rect(38, -146, 57, -126))
        let shell = hex(0xECE6D9)
        func tierSkin(_ s: UInt8) -> Skin { Skin(.punched, 0.62, 0.68, seed: s) }
        b.at(47.5, 0.14, -136) {
            b.box(0, 0, 0, 14.5, 3, 15, shell * 0.92, Skin(.arches, 1.4, 3, seed: 60), top: grey)
            let tiers: [(Float, Float, Float)] = [(12, 3, 14), (10, 14, 21), (7.8, 21, 27), (5.8, 27, 31), (4, 31, 33.6)]
            for (i, tier) in tiers.enumerated() {
                let (w, y0, y1) = tier
                b.box(0, y0, 0, w, y1 - y0, w, shell, tierSkin(UInt8(61 + i)))
                for x in [-1, 1] as [Float] {
                    b.box(x * w * 0.24, y0, 0, 0.36, y1 - y0 + 0.3, w + 0.24, shell * 1.04)
                    b.box(0, y0, x * w * 0.24, w + 0.24, y1 - y0 + 0.3, 0.36, shell * 1.04)
                }
                b.box(0, y1, 0, w + 0.14, 0.24, w + 0.14, shell * 1.05, under: true)
            }
            b.box(0, 27.3, 0, 6.6, 0.2, 6.6, hex(0xF4E6C8), Skin(.neon))
            b.cylinder(0, 33.8, 0, 1.5, 1.35, 2.4, shell, Skin(.arches, 0.8, 2.4, seed: 70), n: 16)
            b.cylinder(0, 36.2, 0, 1.55, 0.3, 1.1, shell * 1.04, n: 16)
            b.beam(P3(0, 37.2, 0), P3(0, 43.4, 0), 0.15, white)
            b.quad(P3(0.1, 40.6, 0), P3(4, 40.6, 0), P3(4, 43.1, 0), P3(0.1, 43.1, 0), white, Skin(.flag))
            b.quad(P3(4, 40.6, -0.02), P3(0.1, 40.6, -0.02), P3(0.1, 43.1, -0.02), P3(4, 43.1, -0.02), white, Skin(.flag), uv: [P2(1, 0), P2(0, 0), P2(0, 1), P2(1, 1)])
            b.box(0, 43.4, 0, 0.36, 0.36, 0.36, hex(0xFF2A1A), Skin(.beacon))
        }
        mass(Rect(41, -142, 54, -130), 22)
        light(47.5, -127, 9, P3(1, 0.8, 0.5) * 0.7)
    }

    private func martinelli() {
        pavement(Rect(38, -122, 58, -104.5))
        let rose = hex(0xC98F7E)
        b.at(48, 0.14, -113.2) {
            b.box(0, 0, 0, 16, 2.6, 14, hex(0x8E7A70), Skin(.shop, 1.4, 2.6, seed: 30))
            for x in [-5.6, 0, 5.6] as [Float] { b.box(x, 2.6, 0.6, 4.6, 15.4, 12.6, rose, Skin(.punched, 0.66, 0.62, seed: UInt8(31 + Int(x + 6))), top: grey) }
            b.box(0, 2.6, -2, 15.6, 15, 8, rose * 0.9, Skin(.punched, 0.66, 0.62, seed: 39), top: grey)
            b.box(0, 18, 0, 16.4, 0.3, 13.8, hex(0xE4CDB8), under: true)
            b.taper(Rect(-7.8, -6.4, 7.8, 6.6), Rect(-6.6, -5.2, 6.6, 5.4), 18.3, 20.4, hex(0x7D6E6A), Skin(.punched, 1, 1.05, seed: 37), top: hex(0xA8683F))
            b.box(-1.5, 20.4, -0.6, 7, 2.4, 5, hex(0xE0B7A2), Skin(.arches, 0.9, 1.2, seed: 38))
            b.gable(-1.5, 22.8, -0.6, 7.6, 1.2, 5.6, hex(0xA34C33), Skin(.tile), hip: 2)
            for x in [-5.6, 4.4] as [Float] { b.dome(x, 20.4, 3.4, 0.7, 0.7, 0.7, hex(0x5E8A3F), Skin(.leaf), n: 8, rows: 3) }
        }
        mass(Rect(40, -120, 56, -107), 18)
        plaza(Rect(39, -106.4, 57, -104.8), 16)
    }

    private func basin(_ r: Rect, _ depth: Float, _ inset: Float, _ color: P3, _ skin: Skin) {
        let i = r.grown(-inset)
        let (a, c) = ([P2(r.x0, r.z0), P2(r.x1, r.z0), P2(r.x1, r.z1), P2(r.x0, r.z1)], [P2(i.x0, i.z0), P2(i.x1, i.z0), P2(i.x1, i.z1), P2(i.x0, i.z1)])
        for k in 0..<4 {
            let j = (k + 1) % 4
            b.quad(P3(a[k].x, 0, a[k].y), P3(c[k].x, -depth, c[k].y), P3(c[j].x, -depth, c[j].y), P3(a[j].x, 0, a[j].y), color, skin, uv: [P2(0, 1), P2(0, 0), P2(1, 0), P2(1, 1)])
        }
    }

    private func anhangabau() {
        let v = Town.valley
        let depth: Float = 4.2
        basin(v, depth, 2.4, Paint.grass * 0.95, Skin(.grass))
        b.slab(v.grown(-2.4), -depth, hex(0xC9C1B2), Skin(.paving))
        for z in stride(from: v.z0 + 8, to: v.z1 - 6, by: 9.5) where abs(z + 100) > 7 && abs(z + 146) > 5 {
            b.slab(Rect(v.cx - 2.6, z - 2, v.cx + 2.6, z + 2), -depth + 0.05, hex(0x54707A), Skin(.pool))
            for x in [-1.6, 0, 1.6] as [Float] {
                b.cylinder(v.cx + x, -depth + 0.05, z, 0.14, 0.02, 1.7, white, Skin(.jet, 9, 9), n: 6)
            }
            for x in [v.x0 + 4, v.x1 - 4] { tree(x, z + 3.4, y: -depth, size: 1.05, bloom: 0.25) }
            light(v.cx, z, 7, P3(0.7, 0.55, 1) * 0.45)
        }
        for z in stride(from: v.z0 + 2, to: v.z1, by: 3.6) where abs(z + 100) > 6 {
            tree(v.x0 + 1.1, z, y: -1.6, size: 0.9)
            tree(v.x1 - 1.1, z + 1.2, y: -1.6, size: 0.9)
        }
        plaza(Rect(v.x0 + 3, v.z0 + 4, v.x1 - 3, -106), 70, y: -depth)
        plaza(Rect(v.x0 + 3, -94, v.x1 - 3, v.z1 - 4), 24, y: -depth)

        // Viaduto do Chá
        let deck = hex(0xD8D0BF)
        for z in [-104.6, -95.4] as [Float] {
            b.box(23, -0.9, z, 22, 1.7, 0.3, deck, Skin(.concrete), under: true)
            for x in stride(from: Float(12.5), through: 33.5, by: 3) { b.box(x, 0.8, z, 0.34, 0.5, 0.5, deck) }
        }
        for x in [16.5, 29.5] as [Float] { b.box(x, -depth, -100, 1.6, depth - 0.8, 8, deck * 0.95, Skin(.concrete)) }
        for s in [-1, 1] as [Float] {
            for k in 0..<10 {
                let a = Float(k) / 10 * .pi
                let c = Float(k + 1) / 10 * .pi
                let z = -100 + s * 4.2
                b.beam(P3(23 - cosf(a) * 5.7, -depth + sinf(a) * 3.2, z), P3(23 - cosf(c) * 5.7, -depth + sinf(c) * 3.2, z), 0.5, deck * 0.95)
            }
        }

        // Viaduto Santa Ifigênia
        let iron = hex(0xE0B23C)
        let z: Float = -146
        b.box(23, -0.25, z, 25, 0.35, 5, hex(0xB9AF9C), top: hex(0xA79E90), roof: Skin(.paulista), under: true)
        for s in [-2.4, 2.4] as [Float] {
            b.box(23, 0.72, z + s, 25, 0.08, 0.08, iron)
            for x in stride(from: Float(10.8), to: 35.4, by: 0.6) { b.box(x, 0.1, z + s, 0.06, 0.66, 0.06, iron) }
            for x in stride(from: Float(12), to: 35, by: 5.4) {
                b.beam(P3(x, 0.1, z + s), P3(x, 2.2, z + s), 0.1, iron)
                b.box(x, 2.2, z + s, 0.34, 0.34, 0.34, hex(0xFFE0A8), Skin(.lantern))
            }
            func arch(_ t: Float, _ lift: Float) -> P3 { P3(mix(13.4, 32.6, t), -depth + 0.4 + sinf(t * .pi) * (3.2 - lift), z + s) }
            for k in 0..<18 {
                let (a, c) = (Float(k) / 18, Float(k + 1) / 18)
                b.beam(arch(a, 0), arch(c, 0), 0.22, iron)
                b.beam(arch(a, 0.7), arch(c, 0.7), 0.16, iron)
                b.beam(arch(a, 0.7), arch(c, 0), 0.08, iron)
                b.beam(arch(a, 0), P3(arch(a, 0).x, -0.2, z + s), 0.1, iron)
            }
        }
        light(23, z, 9, P3(1, 0.75, 0.35) * 0.7)
        plaza(Rect(11, z - 1.8, 35, z + 1.8), 22, y: 0.12)
    }

    private func cathedral() {
        let r = Rect(71, -95, 101, -48)
        pavement(r)
        let wall = hex(0xC4BCAC)
        let trim = hex(0xD8D0BF)
        b.at(86, 0.14, -82.5) {
            for k in 0..<6 { b.box(0, 0, 12.6 - Float(k) * 0.3, 15 - Float(k) * 0.3, 0.16 * Float(k + 1), 2, hex(0xB8B1A3)) }
            b.box(0, 0, -1.5, 7, 9, 23, wall, Skin(.arches, 1.5, 4.5, seed: 80))
            b.gable(0, 9, -1.5, 7.4, 2.6, 23.2, copper * 0.86, Skin(.shed), ends: wall, turned: true)
            b.box(0, 0, -1.5, 13, 5.6, 20, wall, Skin(.arches, 1.6, 5.6, seed: 81), top: hex(0x9C968A))
            b.box(0, 0, -4.5, 18, 8.4, 6, wall, Skin(.arches, 1.5, 4.2, seed: 82))
            b.gable(0, 8.4, -4.5, 18.2, 2.2, 6.4, copper * 0.86, Skin(.shed), ends: wall)
            for z in stride(from: Float(-10), through: 7, by: 2.5) where abs(z + 4.5) > 3.3 {
                for s in [-1, 1] as [Float] {
                    b.box(s * 6.8, 0, z, 0.8, 6, 0.6, trim)
                    b.cylinder(s * 6.8, 6, z, 0.34, 0, 1.7, trim, n: 4, faceted: true)
                    b.beam(P3(s * 6.8, 5.8, z), P3(s * 3.5, 8, z), 0.24, trim)
                }
            }
            b.cylinder(0, 0, -13, 3.5, 3.5, 7.4, wall, Skin(.arches, 1.5, 3.7, seed: 83), n: 12)
            b.cylinder(0, 7.4, -13, 3.7, 0, 2.4, copper * 0.86, Skin(.shed), n: 12)

            b.cylinder(0, 9, -4.5, 3.5, 3.4, 3.8, trim, Skin(.arches, 1.1, 3.8, seed: 84), n: 8, faceted: true)
            b.cylinder(0, 12.8, -4.5, 3.8, 3.8, 0.35, trim, n: 8, faceted: true)
            b.dome(0, 13.15, -4.5, 3.4, 4.3, 3.4, copper, n: 8, rows: 7)
            b.cylinder(0, 17.2, -4.5, 0.8, 0.7, 1.5, trim, Skin(.arches, 0.8, 1.5), n: 8)
            b.cylinder(0, 18.7, -4.5, 0.85, 0, 1.6, copper, n: 8)

            // West front between the towers
            b.box(0, 0, 10, 6.4, 10.4, 2.2, wall, Skin(.concrete))
            b.gable(0, 10.4, 10, 6.6, 3, 2.4, copper * 0.86, ends: trim, turned: true)
            b.quad(P3(-1.9, 5.6, 11.16), P3(1.9, 5.6, 11.16), P3(1.9, 9.4, 11.16), P3(-1.9, 9.4, 11.16), hex(0x51596B), Skin(.stained))
            for (i, x) in ([0, -4.7, 4.7] as [Float]).enumerated() {
                let w: Float = i == 0 ? 1.5 : 0.95
                let h: Float = i == 0 ? 3.4 : 2.6
                b.quad(P3(x - w, 0.95, 11.62), P3(x + w, 0.95, 11.62), P3(x + w, h, 11.62), P3(x - w, h, 11.62), hex(0x4B342A))
                b.tri(P3(x - w, h, 11.62), P3(x + w, h, 11.62), P3(x, h + w * 1.5, 11.62), hex(0x4B342A))
                b.beam(P3(x - w, 0.95, 11.66), P3(x - w, h, 11.66), 0.22, trim)
                b.beam(P3(x + w, 0.95, 11.66), P3(x + w, h, 11.66), 0.22, trim)
                b.beam(P3(x - w, h, 11.66), P3(x, h + w * 1.6, 11.66), 0.22, trim)
                b.beam(P3(x + w, h, 11.66), P3(x, h + w * 1.6, 11.66), 0.22, trim)
            }
            for x in [-4.9, 4.9] as [Float] {
                b.box(x, 0, 9.6, 3.9, 14, 3.9, wall, Skin(.arches, 1.3, 4.66, seed: 86))
                b.box(x, 14, 9.6, 4.2, 0.4, 4.2, trim, under: true)
                b.box(x, 14.4, 9.6, 3.2, 3.6, 3.2, trim, Skin(.arches, 1, 3.6, seed: 87))
                for q in [P2(-1.7, -1.7), P2(1.7, -1.7), P2(1.7, 1.7), P2(-1.7, 1.7)] {
                    b.box(x + q.x, 14, 9.6 + q.y, 0.6, 3.4, 0.6, trim)
                    b.cylinder(x + q.x, 17.4, 9.6 + q.y, 0.42, 0, 2.1, trim, n: 4, faceted: true)
                }
                b.cylinder(x, 18, 9.6, 1.75, 0, 9.5, trim * 0.97, n: 8, faceted: true)
                for k in 1..<6 {
                    let t = Float(k) / 6
                    b.cylinder(x, 18 + 9.5 * t, 9.6, 1.75 * (1 - t) + 0.14, 1.75 * (1 - t) + 0.05, 0.18, trim * 1.04, n: 8)
                }
                b.beam(P3(x, 27.3, 9.6), P3(x, 28.8, 9.6), 0.12, dark)
                b.beam(P3(x - 0.4, 28.3, 9.6), P3(x + 0.4, 28.3, 9.6), 0.12, dark)
            }
        }
        mass(Rect(79, -95, 93, -71), 9)
        for z in stride(from: Float(-67), to: -49, by: 3.4) { for x in [76, 79, 93, 96] as [Float] { palm(x, z, size: 1.5) } }
        b.cylinder(86, 0.14, -58, 0.8, 0.8, 0.8, hex(0xBFB7A8), n: 6, faceted: true)
        b.slab(Rect(80.5, -55, 91.5, -51), 0.2, hex(0x54707A), Skin(.pool))
        plaza(Rect(73, -69, 99, -49.5), 85)
        light(86, -66, 15, P3(1, 0.8, 0.5) * 0.85)
        light(86, -86, 15, P3(1, 0.74, 0.42) * 0.6)
    }

    private func liberdade() {
        let r = Rect(104, -95, 124, -48)
        pavement(Rect(r.x0, r.z0, 111.2, r.z1))
        pavement(Rect(116.8, r.z0, r.x1, r.z1))
        let red = hex(0xC8281E)
        for z in stride(from: r.z0 + 1, to: r.z1 - 2, by: 5.6) {
            for (x0, x1) in [(104.5, 110), (118, 123.5)] as [(Float, Float)] {
                let lot = Rect(x0, z, x1, z + 5.3)
                let h = random.pick(x0 > 114 ? [1.3, 1.9, 2.5] : [2.6, 4, 5.4, 8, 10.6]) as Float
                let color = hex(random.pick([0xEDE4D3, 0xC9B7A4, 0xE3B96A, 0xB85C48, 0x8FB0A8, 0xE7C1B1, 0x7F98B4]))
                b.box(lot.cx, 0.14, lot.cz, lot.w, 1.4, lot.d, hex(0x6A2F28), Skin(.shop, 1.3, 1.4, seed: random.byte()))
                b.box(lot.cx, 1.54, lot.cz, lot.w, h, lot.d, color, Skin(.punched, 0.8, 0.66, seed: random.byte()), top: grey)
                b.box(lot.cx, 1.5, lot.cz, lot.w + 0.7, 0.14, lot.d, red, under: true)
                if h < 6 {
                    b.gable(lot.cx, 1.54 + h, lot.cz, lot.w + 0.7, 1.1, lot.d + 0.5, hex(0x46505A), Skin(.tile), hip: 1.3)
                    b.beam(P3(lot.cx - 1.6, 2.7 + h, lot.cz), P3(lot.cx + 1.6, 2.7 + h, lot.cz), 0.2, hex(0x333B42))
                } else {
                    b.box(lot.cx, 1.54 + h, lot.cz, 2, 1, 2, color * 0.9)
                }
                mass(lot, h + 1.5)
            }
        }
        for z in [-51.5, -76] as [Float] {
            for x in [110.6, 117.4] as [Float] {
                b.cylinder(x, 0.1, z, 0.36, 0.3, 6.4, red, n: 12)
                b.cylinder(x, 0.1, z, 0.46, 0.46, 0.6, dark, n: 12)
            }
            b.box(114, 4.9, z, 8, 0.4, 0.42, red, under: true)
            b.box(114, 6.3, z, 9.4, 0.45, 0.62, red, under: true)
            b.taper(Rect(108.9, z - 0.45, 119.1, z + 0.45), Rect(108.4, z - 0.4, 119.6, z + 0.4), 6.75, 7.05, dark)
            b.box(114, 5.3, z, 0.8, 1, 0.3, hex(0x33251E))
        }
        for z in stride(from: r.z0 + 3, to: r.z1 - 1, by: 4.2) {
            for s in [-1, 1] as [Float] {
                let x = 114 + s * 3.2
                b.beam(P3(x, 0.1, z), P3(x, 3.4, z), 0.13, red)
                b.beam(P3(x, 3.1, z), P3(x - s * 1, 3.3, z), 0.1, red)
                for q in [P3(x - s * 1, 2.95, z), P3(x - s * 0.45, 2.75, z), P3(x + s * 0.35, 2.95, z)] {
                    b.at(q.x, q.y - 0.27, q.z) {
                        b.dome(0, 0.27, 0, 0.27, 0.27, 0.27, hex(0xFFE7C2), Skin(.lantern), n: 8, rows: 3)
                        b.cylinder(0, 0, 0, 0.13, 0.27, 0.27, hex(0xFFE7C2), Skin(.lantern), n: 8, open: true)
                    }
                }
            }
            light(114, z, 5, P3(1, 0.42, 0.24) * 0.6)
        }
        plaza(Rect(111.4, r.z0 + 1, 116.6, r.z1 - 1), 60, y: 0.02)
    }

    private func luz() {
        let brick = hex(0xC47B54)
        let sand = hex(0xE3CFA4)
        let slate = hex(0x6A6F74)
        pavement(Rect(-82, -173.4, -30, -157))
        pavement(Rect(-82, -200, -30, -182.6))
        b.at(-56, 0.14, -167.5) {
            b.box(0, 0, 0, 40, 4.4, 6.4, brick, Skin(.arches, 1.3, 2.2, seed: 100), top: slate)
            b.box(0, 4.4, 0, 40.4, 0.3, 6.8, sand, under: true)
            b.gable(0, 4.7, 0, 40, 1.5, 6.6, slate, Skin(.tile), hip: 1.6)
            for x in stride(from: Float(-18), through: 18, by: 4) { b.box(x, 0, 0, 0.34, 4.5, 6.8, sand) }
            for x in [-19, 19] as [Float] {
                b.box(x, 0, 0, 5, 6, 7.6, brick, Skin(.arches, 1.25, 3, seed: 101))
                b.box(x, 6, 0, 5.3, 0.3, 7.9, sand, under: true)
                b.taper(Rect(x - 2.6, -3.9, x + 2.6, 3.9), Rect(x - 0.5, -1.6, x + 0.5, 1.6), 6.3, 9, slate, Skin(.tile))
            }
            b.box(-4, 0, 0.4, 10, 6.4, 7.8, brick, Skin(.arches, 1.4, 3.2, seed: 102))
            b.box(-4, 6.4, 0.4, 10.4, 0.3, 8.2, sand, under: true)
            b.taper(Rect(-9, -3.4, 1, 4.2), Rect(-7, -1.8, -1, 2.6), 6.7, 9.2, slate, Skin(.tile))
            b.cylinder(-4, 9.2, 0.4, 1.1, 0.9, 1, sand, n: 8)
            b.dome(-4, 10.2, 0.4, 1, 1, 1, slate, n: 8, rows: 4)

            // Clock tower
            b.box(5.2, 0, 2.6, 3.2, 15, 3.2, brick, Skin(.arches, 1.6, 3, seed: 103))
            for s in [-1, 1] as [Float] { b.box(5.2 + s * 1.5, 0, 4.1, 0.4, 15, 0.4, sand) }
            b.box(5.2, 15, 2.6, 3.7, 0.4, 3.7, sand, under: true)
            b.box(5.2, 15.4, 2.6, 3.3, 3, 3.3, sand)
            b.at(5.2, 16.9, 2.6) {
                for k in 0..<4 {
                    b.at(0, 0, 0, yaw: Float(k) * .pi / 2) {
                        b.at(0, 0, 1.68) {
                            for i in 0..<20 {
                                let (a, c) = (Float(i) / 20 * tau, Float(i + 1) / 20 * tau)
                                b.tri(.zero, P3(cosf(a), sinf(a), 0) * 1.15, P3(cosf(c), sinf(c), 0) * 1.15, hex(0xFFF3D6), Skin(.lantern))
                            }
                            b.beam(P3(0, 0, 0.06), P3(0.1, 0.9, 0.06), 0.1, dark)
                            b.beam(P3(0, 0, 0.06), P3(-0.55, 0.2, 0.06), 0.12, dark)
                        }
                    }
                }
            }
            b.box(5.2, 18.4, 2.6, 3.8, 0.35, 3.8, sand, under: true)
            for q in [P2(-1.5, -1.5), P2(1.5, -1.5), P2(1.5, 1.5), P2(-1.5, 1.5)] { b.cylinder(5.2 + q.x, 18.75, 2.6 + q.y, 0.4, 0, 1.6, sand, n: 4, faceted: true) }
            b.taper(Rect(3.7, 1.1, 6.7, 4.1), Rect(5.1, 2.5, 5.3, 2.7), 18.75, 23, slate, Skin(.tile))
        }
        // Train shed
        let steel = hex(0xA9B4B4)
        b.vault(-56, 2.6, -178, 38, 4.4, 10.4, steel, Skin(.glassroof, 1, 1), ends: hex(0x7E8A8C), end: Skin(.glassroof))
        for z in [-183.1, -172.9] as [Float] { b.box(-56, -2, z, 38, 4.7, 0.3, brick, Skin(.arches, 1.6, 4.7, seed: 104)) }
        for x in [-75, -37] as [Float] {
            for k in 0..<14 {
                let (a, c) = (Float(k) / 14 * .pi, Float(k + 1) / 14 * .pi)
                b.beam(P3(x, 2.6 + sinf(a) * 4.5, -178 + cosf(a) * 5.3), P3(x, 2.6 + sinf(c) * 4.5, -178 + cosf(c) * 5.3), 0.3, hex(0x5C6A6C))
            }
        }
        mass(Rect(-76, -183, -36, -164), 5)

        // Pinacoteca and Jardim da Luz
        b.slab(Rect(-81, -199, -50, -183.6), 0.18, Paint.grass * 0.95, Skin(.grass))
        b.ribbon([P3(-81, 0.2, -191), P3(-66, 0.2, -188), P3(-50, 0.2, -192)], 1.2, 0, hex(0xCDBE9C), Skin(.paving))
        b.ribbon([P3(-66, 0.21, -199), P3(-65, 0.21, -184)], 1.2, 0, hex(0xCDBE9C), Skin(.paving))
        b.cylinder(-73, 0.16, -195, 2.6, 2.6, 0.06, hex(0x47705E), n: 18, roof: Skin(.water))
        grove(Rect(-80, -198, -51, -184.5), 0.14, size: 1.5, bloom: 0.1) { x, z in simd_distance(P2(x, z), P2(-73, -195)) > 3.2 }
        plaza(Rect(-80, -192, -51, -187), 18)
        b.box(-40.4, 0.14, -191.4, 17, 4, 13, hex(0xB9674A), Skin(.arches, 1.5, 2, seed: 110), top: hex(0x9B968C))
        for x in [-45, -40.4, -35.8] as [Float] { b.gable(x, 4.14, -191.4, 3.4, 0.9, 9, hex(0xAFC4C6), Skin(.glassroof), ends: hex(0x8FA3A6), turned: true) }
        b.box(-40.4, 0.14, -184.6, 6, 4.8, 1.4, hex(0xC47B54), Skin(.arches, 1.4, 2.4, seed: 111))
        mass(Rect(-49, -198, -32, -185), 4)
        light(-56, -161, 13, P3(1, 0.72, 0.4) * 0.9)
        light(-72, -162, 9, P3(1, 0.72, 0.4) * 0.7)
        plaza(Rect(-80, -163, -32, -158), 46)
        for x in stride(from: Float(-79), to: -31, by: 6) { palm(x, -158.6, size: 1.2) }
    }

    private func mercadao() {
        pavement(Rect(72, -169, 110, -139))
        let ochre = hex(0xE0BE82)
        let trim = hex(0xF0DDB4)
        b.at(91, 0.14, -154) {
            b.box(0, 0, 0, 31, 3.8, 21, ochre, Skin(.arches, 1.7, 3.8, seed: 120), top: hex(0xB5AE9F))
            b.box(0, 3.8, 0, 31.5, 0.35, 21.5, trim, under: true)
            for x in [-9.6, -4.8, 0, 4.8, 9.6] as [Float] {
                b.box(x, 4.15, 0, 3.4, 1, 15, trim, Skin(.glassroof, 0.7, 1))
                b.gable(x, 5.15, 0, 3.8, 1, 15.4, hex(0xAFC4C6), Skin(.glassroof), ends: trim, turned: true)
            }
            for x in [-14, 14] as [Float] {
                for z in [-9, 9] as [Float] {
                    b.box(x, 0, z, 4.8, 5.6, 4.8, ochre * 1.03, Skin(.arches, 1.5, 5.6, seed: 121))
                    b.box(x, 5.6, z, 5.2, 0.3, 5.2, trim, under: true)
                    b.dome(x, 5.9, z, 2.3, 2, 2.3, hex(0x8C9C94), n: 16, rows: 5)
                    b.cylinder(x, 7.7, z, 0.36, 0.3, 0.8, trim, n: 8)
                }
            }
            b.box(0, 0, 10.6, 6.6, 5.4, 1.2, trim, Skin(.concrete))
            b.gable(0, 5.4, 10.6, 6.8, 1.1, 1.4, trim, turned: true)
            b.quad(P3(-1.6, 1.4, 11.24), P3(1.6, 1.4, 11.24), P3(1.6, 4.6, 11.24), P3(-1.6, 4.6, 11.24), hex(0x51596B), Skin(.stained))
        }
        mass(Rect(76, -164, 106, -143), 4.5)
        light(91, -141, 13, P3(1, 0.75, 0.42) * 0.9)
        light(75, -154, 9, P3(1, 0.75, 0.42) * 0.6)
        for x in stride(from: Float(75), to: 88, by: 2) { add(.stall, Instance(x, 0.14, -140.6, tint: hex(random.pick([0xD9466B, 0x3E8F5A, 0xE8B04A, 0xE2632B])), scale: 0.8)) }
        plaza(Rect(73, -142, 109, -139.4), 44)
    }

    // MARK: West

    private func minhocao() {
        let deck = hex(0xA9A498)
        let y: Float = 3.7
        let path = [P3(-201, 0.06, -100), P3(-196, 0.5, -100), P3(-184, y, -100), P3(-82, y, -100), P3(-70, 0.5, -100), P3(-65, 0.06, -100)]
        b.ribbon(path, 7, 0.55, Paint.asphalt, Skin(.asphalt), sides: deck)
        for s in [-3.5, 3.5] as [Float] {
            for k in 0..<(path.count - 1) {
                let (p, q) = (path[k], path[k + 1])
                b.quad(P3(p.x, p.y - 0.5, p.z + s), P3(q.x, q.y - 0.5, q.z + s), P3(q.x, q.y + 0.5, q.z + s), P3(p.x, p.y + 0.5, p.z + s), deck, Skin(.concrete))
                b.quad(P3(q.x, q.y - 0.5, q.z + s - 0.14), P3(p.x, p.y - 0.5, p.z + s - 0.14), P3(p.x, p.y + 0.5, p.z + s - 0.14), P3(q.x, q.y + 0.5, q.z + s - 0.14), deck, Skin(.concrete))
                b.quad(P3(p.x, p.y + 0.5, p.z + s), P3(q.x, q.y + 0.5, q.z + s), P3(q.x, q.y + 0.5, q.z + s - 0.14), P3(p.x, p.y + 0.5, p.z + s - 0.14), deck)
            }
        }
        b.slab(Rect(-184, -100.08, -82, -99.92), y + 0.03, hex(0xD9A93A))
        for x in stride(from: Float(-180), through: -84, by: 8) where abs(x + 100) > 6 {
            b.box(x, 0, -100, 0.9, 2.7, 1.6, deck, x.truncatingRemainder(dividingBy: 3) == 0 ? Skin(.shutter, 2, 2.7) : Skin(.mural, 99, 99, seed: random.byte()))
            b.taper(Rect(x - 0.45, -100.8, x + 0.45, -99.2), Rect(x - 0.6, -103, x + 0.6, -97), 2.7, 3.2, deck)
        }
        for x in stride(from: Float(-180), to: -84, by: 6) {
            for s in [-1, 1] as [Float] { add(.lamp, Instance(x, y, -100 + s * 3.3, yaw: s > 0 ? 0 : .pi, scale: 0.8)) }
            light(x, -100, 6, P3(1, 0.62, 0.28) * 0.5)
        }
        routes.append(Route(points: path.map { $0 + P3(0, 0, 0.85) }, traffic: 0.16))
        routes.append(Route(points: path.map { $0 + P3(0, 0, 2.3) }, traffic: 0.13))
        routes.append(Route(points: path.reversed().map { $0 + P3(0, 0, -0.85) }, traffic: 0.16))
        routes.append(Route(points: path.reversed().map { $0 + P3(0, 0, -2.3) }, traffic: 0.13))
    }

    private func pacaembu() {
        let r = Rect(-160, -40, -110, -7)
        pavement(r)
        b.slab(r.grown(-1), 0.18, Paint.grass, Skin(.grass))
        let c = P2(-135, -25)
        func ring(_ e: Float) -> [P2] {
            (0..<72).map { i in
                let a = -Float(i) / 72 * tau
                let (s, k) = (sinf(a), cosf(a))
                return c + P2(copysignf(powf(abs(k), 0.62), k) * (13 + e), copysignf(powf(abs(s), 0.62), s) * (7.6 + e))
            }
        }
        b.cap(ring(0), 0.2, hex(0x4E9440), Skin(.pitch))
        let seats = [0xE8B72E, 0x2F6FB5, 0xD9682B, 0x3E8F5A, 0xE8E4DA].map(hex)
        for k in 0..<7 {
            let (inner, outer) = (ring(Float(k) * 0.85), ring(Float(k + 1) * 0.85))
            let y = 0.5 + Float(k) * 0.52
            for i in 0..<72 {
                let j = (i + 1) % 72
                let color = seats[(i / 9) % seats.count]
                b.quad(P3(inner[j].x, y - 0.52, inner[j].y), P3(inner[i].x, y - 0.52, inner[i].y), P3(inner[i].x, y, inner[i].y), P3(inner[j].x, y, inner[j].y), hex(0xBDB6AA))
                b.quad(P3(outer[i].x, y, outer[i].y), P3(outer[j].x, y, outer[j].y), P3(inner[j].x, y, inner[j].y), P3(inner[i].x, y, inner[i].y), color, Skin(.seats), uv: [P2(0, 0), P2(3, 0), P2(3, 2), P2(0, 2)])
            }
        }
        b.prism(ring(5.95), 0.14, 3.75, hex(0xDCD3BF), Skin(.arches, 1.4, 3.6, seed: 130), rounded: true, open: true)
        let line = hex(0xEDEBE2)
        func mark(_ x0: Float, _ z0: Float, _ x1: Float, _ z1: Float) { b.slab(Rect(c.x + x0, c.y + z0, c.x + x1, c.y + z1), 0.23, line) }
        for z in [-6, 6] as [Float] { mark(-10, z - 0.06, 10, z + 0.06) }
        for x in [-10, 0, 10] as [Float] { mark(x - 0.06, -6, x + 0.06, 6) }
        for s in [-1, 1] as [Float] {
            mark(min(s * 7, s * 7 + 0.12), -3, max(s * 7, s * 7 + 0.12), 3)
            for z in [-3, 3] as [Float] { mark(min(s * 7, s * 10), z - 0.06, max(s * 7, s * 10), z + 0.06) }
            b.box(c.x + s * 10.1, 0.23, c.y, 0.08, 0.9, 1.8, white)
        }
        for i in 0..<20 {
            let (a, e) = (Float(i) / 20 * tau, Float(i + 1) / 20 * tau)
            b.beam(P3(c.x + cosf(a) * 1.9, 0.2, c.y + sinf(a) * 1.9), P3(c.x + cosf(e) * 1.9, 0.2, c.y + sinf(e) * 1.9), 0.1, line)
        }
        b.box(-135, 0.14, -10.6, 17, 5, 2.6, hex(0xE6DDCA), Skin(.concrete), top: grey)
        for x in stride(from: Float(-142), through: -128, by: 2) { b.box(x, 0.14, -9.2, 0.7, 4.4, 0.5, white) }
        for x in stride(from: Float(-141), through: -129, by: 2) { b.quad(P3(x - 0.6, 0.3, -9.28), P3(x + 0.6, 0.3, -9.28), P3(x + 0.6, 4, -9.28), P3(x - 0.6, 4, -9.28), hex(0x4A5254)) }
        for q in [P2(-154, -37), P2(-116, -37), P2(-154, -11), P2(-116, -11)] {
            b.lattice(q.x, 0.14, q.y, 0.5, 0.3, 12, 8, 0.1, [hex(0xC9C9C4)])
            b.box(q.x, 12.1, q.y, 2.6, 1.5, 0.5, hex(0xFFFBEA), Skin(.neon))
        }
        for x in stride(from: Float(-130), through: -140, by: -10) { light(x, -25, 14, P3(0.95, 1, 0.9) * 0.95) }
        mass(Rect(-154, -38, -116, -12), 2)
        grove(Rect(-159, -39, -111, -8), 0.06) { x, z in !Rect(-156, -40, -114, -8).contains(x, z) }
        plaza(Rect(-146, -8.8, -124, -7.2), 14)
    }

    private func pompeia() {
        let r = Rect(-201, -40, -167, -7)
        pavement(r)
        let concrete = hex(0xB1ABA0)
        let brick = hex(0xB0603F)
        b.box(-174, 0.14, -30.5, 8.6, 21, 8, concrete, Skin(.holes, 2.1, 2.6, seed: 140), top: hex(0x9B968C))
        b.box(-191, 0.14, -28.6, 6.4, 24, 6.4, concrete * 0.97, Skin(.concrete), front: Skin(.punched, 1.6, 1.7, seed: 141), top: hex(0x9B968C))
        b.box(-174, 21.1, -30.5, 9, 0.5, 8.4, concrete * 1.05, under: true)
        for (k, y) in ([5.4, 10.4, 15.4, 20] as [Float]).enumerated() {
            let from = P3(-188, y, -28.9)
            let spread: Float = k % 2 == 0 ? 2.6 : 1.4
            for s in [-1, 1] as [Float] {
                let to = P3(-178.2, y, -30.5 + s * spread)
                b.beam(from, to, 0.95, concrete * 1.04, Skin(.concrete))
            }
        }
        b.cylinder(-197.6, 0.14, -36.6, 1.7, 1.5, 27, concrete, Skin(.concrete, 1, 1.4), n: 18, top: dark)
        for y in stride(from: Float(2), to: 27, by: 1.5) { b.cylinder(-197.6, y, -36.6, 1.86, 1.76, 0.3, concrete * 1.06, n: 18) }
        for (i, x) in ([-196.4, -190, -178, -171.6] as [Float]).enumerated() {
            b.box(x, 0.14, -15.4, 6, 2.6, 13.6, brick, Skin(.brick, 1, 1), front: Skin(.arches, 1.5, 2.6, seed: UInt8(142 + i)))
            b.gable(x, 2.74, -15.4, 6.3, 1.7, 14, hex(0xA85A3E), Skin(.tile), ends: brick, turned: true)
            b.box(x, 4.3, -15.4, 1.2, 0.36, 11, hex(0xAFC4C6), Skin(.glassroof))
        }
        b.slab(Rect(-186.6, -24, -181.4, -7), 0.17, hex(0x8D857A), Skin(.paving))
        b.slab(Rect(-200, -26, -168, -23), 0.18, hex(0xA9774C), Skin(.stripe))
        mass(Rect(-178, -34, -170, -27), 20)
        mass(Rect(-194, -32, -188, -25), 23)
        mass(Rect(-200, -22, -169, -9), 3)
        plaza(Rect(-186, -23, -182, -8), 22)
        plaza(Rect(-199, -25.6, -169, -23.4), 24)
        light(-184, -15, 10, P3(1, 0.62, 0.3) * 0.8)
        light(-180, -26, 9, P3(1, 0.62, 0.3) * 0.6)
    }

    private func memorial() {
        let r = Rect(-162, -140, -124, -108)
        pavement(r)
        b.slab(r.grown(-0.8), 0.17, hex(0xCFCBC2), Skin(.paving))
        // Mão, with the red map in its palm
        let concrete = hex(0xC9C3B7)
        let red = hex(0xC2201A)
        b.at(-132.5, 0.17, -114.5, yaw: 0.35) {
            b.taper(Rect(-0.8, -0.35, 0.8, 0.35), Rect(-1.4, -0.4, 1.4, 0.4), 0, 3.6, concrete, Skin(.concrete))
            let fingers: [(Float, Float, Float)] = [(-1.15, 0.35, 3.1), (-0.42, 0.1, 3.7), (0.35, -0.12, 3.6), (1.08, -0.34, 2.9)]
            for (x, lean, length) in fingers {
                b.beam(P3(x, 3.5, 0), P3(x - lean, 3.5 + length, -0.25), 0.62, concrete, Skin(.concrete), end: 0.42)
            }
            b.beam(P3(1.2, 1.9, 0), P3(2.8, 4, 0.1), 0.66, concrete, Skin(.concrete), end: 0.42)
            for (x, y, w, h) in [(-0.1, 2.9, 1.1, 0.7), (0.15, 2.2, 0.9, 0.8), (0.2, 1.4, 0.55, 0.9), (0.15, 0.2, 0.2, 1.3)] as [(Float, Float, Float, Float)] { b.box(x, y, 0.4, w, h, 0.12, red) }
        }
        b.vault(-152, 0.17, -130, 9, 7, 13, white, ends: hex(0x2E3A42), end: Skin(.glassroof, 1, 1), n: 20)
        for (i, z) in ([-133, -125.4, -119] as [Float]).enumerated() {
            let d: Float = i == 0 ? 9.5 : 6.4
            b.vault(-137, 0.17, z + (i == 0 ? -1.2 : 0), 10, i == 0 ? 4.6 : 3, d, white, ends: hex(0x2E3A42), end: Skin(.glassroof, 1, 1), n: 18)
        }
        b.box(-152, 0.17, -114, 12, 2.2, 4.4, hex(0x32444E), Skin(.curtain, 0.7, 2.2, seed: 150), top: white)
        b.slab(Rect(-146, -121, -143, -110), 0.2, hex(0x54707A), Skin(.pool))
        for z in stride(from: Float(-138), to: -110, by: 4) { palm(-125.4, z, size: 1.1) }
        plaza(Rect(-146, -118, -127, -109), 34)
        light(-134, -115, 11, P3(1, 0.86, 0.66) * 0.8)
        light(-151, -121, 12, P3(1, 0.86, 0.66) * 0.7)
    }

    private func feira() {
        let r = Rect(-152, 34, -132, 56)
        pavement(Rect(r.x0, r.z0, -145.4, r.z1))
        pavement(Rect(-138.6, r.z0, r.x1, r.z1))
        for z in stride(from: r.z0 + 0.4, to: r.z1 - 2, by: 3.6) {
            for (x0, x1) in [(-151.8, -146.4), (-137.6, -132.2)] as [(Float, Float)] {
                let color = hex(random.pick(Paint.houses))
                let h = random.range(1.5, 2.6)
                b.box((x0 + x1) / 2, 0.14, z + 1.7, x1 - x0, h, 3.4, color, Skin(random.chance(0.6) ? .mural : .shutter, random.chance(0.6) ? 99 : 1.5, 99, seed: random.byte()), front: Skin(.punched, 0.9, 0.9))
                b.gable((x0 + x1) / 2, 0.14 + h, z + 1.7, x1 - x0 + 0.2, 0.8, 3.6, hex(random.pick(Paint.roofs)), Skin(.tile), ends: color)
                mass(Rect(x0, z, x1, z + 3.4), h)
            }
        }
        let tents = [0xC8352B, 0x2F6FB5, 0xE8B04A, 0x3E8F5A, 0xE2632B, 0xD9466B]
        for z in stride(from: r.z0 + 1, to: r.z1, by: 1.55) {
            for x in [-144.1, -139.9] as [Float] { add(.stall, Instance(x, 0.02, z, yaw: .pi / 2, tint: hex(random.pick(tents)), scale: 1)) }
        }
        plaza(Rect(-142.9, r.z0, -141.1, r.z1), 46, y: 0.02)
        light(-142, 40, 7, P3(1, 0.62, 0.3) * 0.6)
        light(-142, 50, 7, P3(1, 0.62, 0.3) * 0.6)
    }

    private func ohtake() {
        pavement(Rect(-142, 69, -114, 93))
        let magenta = hex(0xB8256F)
        let violet = hex(0x5B2C83)
        let blue = hex(0x2F5E9E)
        b.at(-129, 0.14, 79.5) {
            b.box(0, 0, 0, 12, 24, 9, hex(0x35506E), Skin(.curtain, 0.62, 0.7, seed: 160), top: hex(0x8D9194))
            func swell(_ y: Float, _ phase: Float) -> Float { 1.1 * sinf(y * 0.26 + phase) }
            for (s, color, phase) in [(-1, magenta, 0), (1, violet, 2.2)] as [(Float, P3, Float)] {
                for k in 0..<24 {
                    let (y0, y1) = (Float(k), Float(k + 1))
                    let (a, c) = (s * 5 + swell(y0, phase), s * 5 + swell(y1, phase))
                    for z in [-4.75, 4.75] as [Float] {
                        let p = [P3(a - 1.6, y0, z), P3(a + 1.6, y0, z), P3(c + 1.6, y1, z), P3(c - 1.6, y1, z)]
                        if z > 0 { b.quad(p[0], p[1], p[2], p[3], color) } else { b.quad(p[1], p[0], p[3], p[2], color) }
                        b.quad(P3(a + 1.6, y0, z), P3(a + 1.6, y0, z - copysignf(0.6, z)), P3(c + 1.6, y1, z - copysignf(0.6, z)), P3(c + 1.6, y1, z), color * 0.9)
                    }
                }
            }
            b.box(0, 24, 0, 6, 1.6, 5, magenta)
        }
        for (i, color) in [violet, magenta, blue].enumerated() {
            let z = 86.4 + Float(i) * 1.9
            let h = 5.2 - Float(i) * 1.3
            var pts: [P2] = []
            for k in 0...26 { pts.append(P2(mix(-140, -116, Float(k) / 26), z + 0.8 * sinf(Float(k) * 0.62 + Float(i) * 1.7))) }
            let outline = pts + pts.reversed().map { P2($0.x, 85 + Float(i) * 0.6) }
            b.prism(outline, 0.14, h, color, top: color * 0.8)
        }
        mass(Rect(-135, 75, -123, 84), 23)
        mass(Rect(-140, 85, -116, 90), 4)
        light(-128, 91, 11, P3(1, 0.35, 0.75) * 0.8)
        plaza(Rect(-140, 91, -116, 92.6), 10)
    }

    private func unique() {
        let r = Rect(33, 65, 61, 90)
        pavement(r)
        b.slab(r.grown(-1), 0.18, Paint.grass, Skin(.grass))
        b.slab(Rect(34, 79, 60, 90), 0.19, hex(0x8D857A), Skin(.paving))
        let patina = hex(0x64806F)
        let (half, top, depth): (Float, Float, Float) = (12, 8.6, 5.6)
        func keel(_ x: Float) -> Float { 0.35 + 7.6 * (x / half) * (x / half) }
        b.at(47, 0.14, 74.5) {
            let n = 40
            for k in 0..<n {
                let (x0, x1) = (mix(-half, half, Float(k) / Float(n)), mix(-half, half, Float(k + 1) / Float(n)))
                let (y0, y1) = (keel(x0), keel(x1))
                let u: Float = 0.92
                let skin = Skin(.porthole, 1, 1, seed: 170)
                b.quad(P3(x0, y0, depth / 2), P3(x1, y1, depth / 2), P3(x1, top, depth / 2), P3(x0, top, depth / 2), patina, skin, uv: [P2(x0 * u, y0 * u), P2(x1 * u, y1 * u), P2(x1 * u, top * u), P2(x0 * u, top * u)])
                b.quad(P3(x1, y1, -depth / 2), P3(x0, y0, -depth / 2), P3(x0, top, -depth / 2), P3(x1, top, -depth / 2), patina, skin, uv: [P2(x1 * u, y1 * u), P2(x0 * u, y0 * u), P2(x0 * u, top * u), P2(x1 * u, top * u)])
                b.quad(P3(x0, y0, -depth / 2), P3(x1, y1, -depth / 2), P3(x1, y1, depth / 2), P3(x0, y0, depth / 2), hex(0x6B4A33))
            }
            b.slab(Rect(-half, -depth / 2, half, depth / 2), top, hex(0x9A7B58), Skin(.stripe))
            for x in [-half - 0.35, half + 0.35] { b.box(x, 0, 0, 0.7, top + 0.5, depth + 0.8, hex(0xD9D3C6), Skin(.concrete)) }
            b.slab(Rect(-9, -1.6, 0, 1.2), top + 0.04, hex(0xC1121F), Skin(.pool))
            b.box(5, top, -0.4, 6, 1.4, 3.6, hex(0x36424A), Skin(.curtain, 0.8, 1.4, seed: 171))
            for x in [-8, -5, -2] as [Float] { b.cylinder(x, top + 0.55, 2.1, 0.55, 0, 0.3, hex(0xF2EAD9), n: 8) }
        }
        mass(Rect(35, 72, 59, 77), 7)
        for x in [36, 40, 54, 58] as [Float] { palm(x, 82, size: 1.2) }
        plaza(Rect(36, 80, 58, 88), 16)
        light(47, 79, 12, P3(1, 0.7, 0.42) * 0.9)
    }

    // MARK: Ibirapuera

    private func ibirapuera() {
        let r = Rect(73, 36, 181, 126)
        pavement(r)
        b.slab(r.grown(-1.4), 0.16, Paint.grass, Skin(.grass))
        let sand = hex(0xCFBE9A)
        var blocked: [(P2, Float)] = []
        func keep(_ x: Float, _ z: Float, _ radius: Float) { blocked.append((P2(x, z), radius)) }

        // Lakes
        func lake(_ c: P2, _ a: Float, _ d: Float, _ phase: Float) {
            let n = 56
            func edge(_ grow: Float) -> [P2] {
                (0..<n).map { i in
                    let t = -Float(i) / Float(n) * tau
                    let k: Float = 1 + 0.16 * sinf(t * 2 + phase) + 0.12 * sinf(t * 3 + phase * 2) + 0.05 * sinf(t * 5)
                    return c + P2(cosf(t) * (a * k + grow), sinf(t) * (d * k + grow))
                }
            }
            b.cap(edge(1.5), 0.17, sand, Skin(.paving))
            b.cap(edge(0.35), 0.18, hex(0x5C7440), Skin(.grass))
            b.cap(edge(0), 0.2, hex(0x3E6A66), Skin(.water))
            for k in stride(from: Float(-1), through: 1, by: 0.25) { keep(c.x + k * a * 0.95, c.y, d * sqrtf(1 - k * k * 0.7) * 1.2 + 2) }
        }
        lake(P2(146, 60), 24, 10, 0.6)
        lake(P2(112, 52), 12, 6.4, 2.4)
        b.cylinder(141, 0.18, 62, 2.4, 2, 0.35, Paint.grass, n: 14, roof: Skin(.grass))
        tree(141, 62, y: 0.4, size: 1.3)
        tree(140, 61, y: 0.4, size: 1)
        for k in 0..<9 {
            let x = 151 + Float(k) * 1.5
            b.cylinder(x, 0.2, 57, 0.18, 0.02, 3.6 + 1.6 * sinf(Float(k) / 8 * .pi), white, Skin(.jet, 9, 9), n: 6)
        }
        light(156, 58, 9, P3(0.5, 0.7, 1) * 0.6)

        // Obelisco
        b.taper(Rect(160, 39, 176, 55), Rect(164, 43, 172, 51), 0.16, 1.1, Paint.grass, Skin(.grass))
        b.box(168, 1.1, 47, 5.4, 0.5, 5.4, hex(0xD8D2C4))
        b.taper(Rect(166.6, 45.6, 169.4, 48.4), Rect(167.2, 46.2, 168.8, 47.8), 1.6, 24, hex(0xEEEADF), Skin(.flood))
        b.taper(Rect(167.2, 46.2, 168.8, 47.8), Rect(167.99, 46.99, 168.01, 47.01), 24, 25.4, hex(0xEEEADF), Skin(.flood))
        keep(168, 47, 10)
        light(168, 47, 11, P3(1, 0.88, 0.7) * 0.9)

        // Monumento às Bandeiras
        let granite = hex(0xB3A796)
        b.slab(Rect(75, 38, 99, 50), 0.18, hex(0xB9B2A5), Skin(.paving))
        b.at(87, 0.18, 43.6) {
            b.box(0, 0, 0, 19, 0.5, 5, granite * 0.94)
            b.box(1.5, 0.5, 0, 15, 0.7, 3.4, granite)
            for (k, z) in [(0, -0.7), (1, 0.7)] as [(Int, Float)] {
                let x = -6.5 + Float(k) * 0.7
                b.box(x, 1.2, z, 2.4, 1.1, 0.8, granite)
                for q in [-0.8, 0.8] as [Float] { b.box(x + q, 0.5, z, 0.36, 1, 0.5, granite) }
                b.beam(P3(x - 1, 2.1, z), P3(x - 1.8, 3.2, z), 0.6, granite)
                b.box(x - 2, 3, z, 0.9, 0.44, 0.44, granite)
                b.beam(P3(x + 0.2, 2.2, z), P3(x + 0.1, 3.5, z), 0.55, granite)
                b.box(x + 0.1, 3.5, z, 0.4, 0.42, 0.4, granite)
            }
            for k in 0..<9 {
                let x = -3.6 + Float(k) * 1.02
                for z in [-0.85, 0.15, 1] as [Float] where !(k > 6 && z > 0.9) {
                    let h = 1.5 + 0.35 * sinf(Float(k) * 2.1 + z * 3)
                    b.beam(P3(x + 0.35, 1.1, z), P3(x - 0.1, 1.1 + h, z), 0.62, granite * (0.95 + 0.08 * sinf(Float(k) * 5 + z)))
                    b.box(x - 0.18, 1.1 + h, z, 0.4, 0.44, 0.4, granite)
                }
            }
            b.taper(Rect(5.6, -1, 8.6, 1), Rect(5, -1.4, 9.8, 1.4), 1.2, 2.9, granite)
        }
        keep(87, 43, 13)
        light(87, 46, 10, P3(1, 0.8, 0.55) * 0.8)
        plaza(Rect(76, 46.6, 98, 49.6), 12)

        // Marquise, a free-form canopy joining the pavilions
        let canopy: [[P3]] = [
            [P3(97, 0, 80), P3(103, 0, 86), P3(112, 0, 90), P3(122, 0, 93), P3(131, 0, 99), P3(137, 0, 108)],
            [P3(112, 0, 90), P3(114, 0, 100), P3(108, 0, 109)],
            [P3(122, 0, 93), P3(131, 0, 88), P3(140, 0, 86)],
        ]
        for (i, path) in canopy.enumerated() {
            let y: Float = 1.75 - Float(i) * 0.012
            b.ribbon(path.map { $0 + P3(0, y, 0) }, 6.4, 0.34, white, sides: hex(0xD8D3C8))
            for p in path {
                b.cylinder(p.x, y - 0.34, p.z, 3.5, 3.5, 0.345, white, n: 24)
                keep(p.x, p.z, 5)
            }
            for k in 0..<(path.count - 1) {
                let (p, q) = (path[k], path[k + 1])
                let side = simd_normalize(P3(-(q - p).z, 0, (q - p).x)) * 2.4
                for t in [0.2, 0.7] as [Float] {
                    for s in [-1, 1] as [Float] {
                        let o = mix(p, q, t) + side * s
                        b.cylinder(o.x, 0.16, o.z, 0.13, 0.13, 1.4, white, n: 8)
                    }
                }
                keep((p.x + q.x) / 2, (p.z + q.z) / 2, 5)
                plaza(Rect(min(p.x, q.x) - 2, min(p.z, q.z) - 2, max(p.x, q.x) + 2, max(p.z, q.z) + 2), 8)
            }
        }

        // Oca
        b.dome(91, 0.16, 74, 9.2, 5.2, 9.2, white, n: 48, rows: 12)
        for k in 0..<30 {
            let a = Float(k) / 30 * tau
            b.at(91 + cosf(a) * 9.02, 0.16, 74 + sinf(a) * 9.02, yaw: -a + .pi / 2) { b.dome(0, 0.35, 0, 0.42, 0.5, 0.36, hex(0x26323A), n: 10, rows: 3) }
        }
        keep(91, 74, 11)
        light(91, 74, 14, P3(1, 0.88, 0.7) * 0.7)

        // Auditório with its red tongue
        b.at(96, 0.16, 113, yaw: 0) {
            b.quad(P3(-5, 0, 6), P3(5, 0, 6), P3(5, 8.4, 6), P3(-5, 8.4, 6), white)
            b.quad(P3(5, 0, 6), P3(5, 0.05, -12), P3(5, 0.1, -12), P3(5, 8.4, 6), white)
            b.quad(P3(-5, 0.05, -12), P3(-5, 0, 6), P3(-5, 8.4, 6), P3(-5, 0.1, -12), white)
            b.quad(P3(-5, 8.4, 6), P3(5, 8.4, 6), P3(5, 0.1, -12), P3(-5, 0.1, -12), white)
            b.quad(P3(-1.3, 0, 6.05), P3(1.3, 0, 6.05), P3(1.3, 2.4, 6.05), P3(-1.3, 2.4, 6.05), dark)
            let red = hex(0xD3161B)
            let tongue = [P3(0, 2.5, 6.1), P3(0.2, 3, 7.6), P3(-0.5, 2.6, 9.2), P3(-1.6, 3.4, 10.4), P3(-2.4, 5, 10.9), P3(-2, 6.4, 10.4)]
            let widths: [Float] = [3.4, 3.2, 3, 2.6, 1.7, 0.3]
            for k in 0..<(tongue.count - 1) {
                let (p, q) = (tongue[k], tongue[k + 1])
                let (a, c) = (P3(widths[k] / 2, 0, 0), P3(widths[k + 1] / 2, 0, 0))
                b.quad(p - a, p + a, q + c, q - c, red)
                b.quad(p + a - P3(0, 0.12, 0), p - a - P3(0, 0.12, 0), q - c - P3(0, 0.12, 0), q + c - P3(0, 0.12, 0), red)
            }
        }
        for z in stride(from: Float(102), through: 120, by: 5) { keep(96, z, 8) }
        light(96, 121, 9, P3(1, 0.4, 0.3) * 0.7)

        // Bienal
        b.at(151, 0.16, 113) {
            b.box(0, 0, 0, 46, 1.4, 9.4, hex(0x3B474C), Skin(.curtain, 1.2, 1.4, seed: 180))
            b.box(0, 1.4, 0, 48, 0.3, 10.4, white, under: true)
            b.box(0, 1.7, 0, 47.4, 3.4, 9.8, hex(0x5D7078), Skin(.curtain, 0.8, 1.7, seed: 181), top: hex(0xC6C1B6))
            b.box(0, 5.1, 0, 48, 0.4, 10.4, white, top: hex(0xD8D3C8), under: true)
            for x in stride(from: Float(-23.6), through: 23.6, by: 3.4) { b.box(x, 1.7, 0, 0.16, 3.4, 10.3, white) }
        }
        for x in stride(from: Float(128), through: 174, by: 6) { keep(x, 113, 8) }
        mass(Rect(127, 108, 175, 118), 5)

        // Planetário
        b.cylinder(160, 0.16, 88, 6.4, 6.4, 0.5, hex(0xCFCAC0), n: 32)
        b.cylinder(160, 0.66, 88, 3.4, 5.6, 1, hex(0x5C6A70), n: 32)
        b.cylinder(160, 1.66, 88, 5.6, 5.2, 0.3, white, n: 32)
        b.dome(160, 1.96, 88, 4.6, 3.4, 4.6, hex(0xBFC6C8), n: 32, rows: 8)
        keep(160, 88, 8)

        // Pavilhão Japonês
        b.box(127, 0.16, 72.5, 6, 1.4, 3.4, hex(0xE4DAC4), Skin(.shop, 1, 1.4, seed: 3))
        b.gable(127, 1.56, 72.5, 7.6, 1.3, 5, hex(0x4B4F52), Skin(.tile), hip: 1.6)
        keep(127, 72.5, 5)

        // Paths, joggers and trees
        let paths: [[P3]] = [
            [P3(74, 0, 58), P3(92, 0, 60), P3(106, 0, 64), P3(122, 0, 66), P3(136, 0, 76), P3(156, 0, 76), P3(180, 0, 72)],
            [P3(76, 0, 90), P3(92, 0, 90), P3(100, 0, 98), P3(120, 0, 112), P3(122, 0, 125)],
            [P3(174, 0, 76), P3(172, 0, 94), P3(166, 0, 104), P3(146, 0, 104), P3(136, 0, 78)],
            [P3(102, 0, 37), P3(103, 0, 62), P3(112, 0, 78), P3(121, 0, 88)],
            [P3(176, 0, 60), P3(174, 0, 76), P3(180, 0, 100)],
        ]
        for path in paths {
            var fine: [P3] = []
            for k in 0..<(path.count - 1) {
                let (p0, p1, p2, p3) = (path[max(0, k - 1)], path[k], path[k + 1], path[min(path.count - 1, k + 2)])
                for i in 0..<6 {
                    let t = Float(i) / 6
                    let a = 2 * p1
                    let c = (p2 - p0) * t
                    let d = (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                    let e = (3 * p1 - p0 - 3 * p2 + p3) * t * t * t
                    fine.append((a + c + d + e) * 0.5)
                }
            }
            fine.append(path[path.count - 1])
            b.ribbon(fine.map { $0 + P3(0, 0.175, 0) }, 1.8, 0, sand, Skin(.paving))
            for k in 0..<(fine.count - 1) {
                keep(fine[k].x, fine[k].z, 1.4)
                if k % 3 == 0 && k + 3 < fine.count { walks.append((fine[k] + P3(0, 0.18, 0), fine[k + 3] + P3(0, 0.18, 0))) }
                if k % 5 == 2 {
                    add(.lamp, Instance(fine[k].x + 1.1, 0.16, fine[k].z, scale: 0.8))
                    light(fine[k].x, fine[k].z, 6, P3(1, 0.78, 0.5) * 0.55)
                }
            }
        }
        grove(r.grown(-2.5), 0.088, size: 1.45, bloom: 0.12) { x, z in !blocked.contains { simd_distance($0.0, P2(x, z)) < $0.1 } }
        plaza(Rect(104, 66, 124, 86), 40)
        plaza(Rect(150, 72, 174, 82), 30)
    }

    // MARK: South and the rivers

    private func estaiada() {
        let concrete = hex(0xD2CCBF)
        let center = P3(120, 0, 158.6)
        let height: Float = 36
        func leg(_ s: Float, _ y: Float) -> P3 {
            let cross: Float = 15
            let x = y < cross ? mix(10, 0.9, y / cross) : mix(-0.9, -9, (y - cross) / (height - cross))
            return center + P3(s * x, y, 0)
        }
        for s in [-1, 1] as [Float] {
            b.beam(leg(s, 0), leg(s, 15), 2.1, concrete, Skin(.flood), end: 1.8)
            b.beam(leg(s, 15), leg(s, height), 1.8, concrete, Skin(.flood), end: 1.2)
            b.box(leg(s, 0).x, -0.5, center.z, 3.4, 1, 3, concrete * 0.9)
            let tip = leg(s, height)
            b.box(tip.x, tip.y, tip.z, 0.6, 0.6, 0.6, hex(0xFF2A1A), Skin(.beacon))
        }
        b.box(center.x, 14, center.z, 4, 2, 1.7, concrete, Skin(.flood), under: true)

        let cable = hex(0xF0C020)
        for s in [-1, 1] as [Float] {
            let (p0, m, p2) = (P2(120 + s * 32, 128), P2(120 + s * 3, 158.6), P2(120 + s * 32, 206))
            let c = P2(2 * m.x - (p0.x + p2.x) / 2, 2 * m.y - (p0.y + p2.y) / 2)
            let n = 44
            func point(_ t: Float) -> P3 {
                let q = p0 * ((1 - t) * (1 - t)) + c * (2 * t * (1 - t)) + p2 * (t * t)
                let y = 5.4 * smooth(0, 0.3, t) * (1 - smooth(0.74, 1, t)) + 0.05
                return P3(q.x, y, q.y)
            }
            let path = (0...n).map { point(Float($0) / Float(n)) }
            b.ribbon(path, 5, 0.6, Paint.asphalt, Skin(.asphalt), sides: concrete)
            for side in [-1, 1] as [Float] {
                for k in 0..<n {
                    let (p, q) = (path[k], path[k + 1])
                    let f = simd_normalize(q - p)
                    let off = P3(-f.z, 0, f.x) * side * 2.45
                    b.beam(p + off + P3(0, 0.2, 0), q + off + P3(0, 0.2, 0), 0.4, concrete)
                }
            }
            for k in [5, 9, 35, 39] { b.box(path[k].x, 0, path[k].z, 1.2, max(0.2, path[k].y - 0.5), 1.2, concrete * 0.94, Skin(.concrete)) }
            for k in 1...17 {
                let f = Float(k) / 17
                for dir in [-1, 1] as [Float] {
                    let t = 0.5 + dir * (0.035 + f * 0.245)
                    let deck = point(t)
                    let ahead = simd_normalize(point(t + 0.01) - point(t - 0.01))
                    let across = P3(-ahead.z, 0, ahead.x) * 2.45
                    let anchor = leg(-s, mix(18.5, height - 0.8, f))
                    for e in [-1, 1] as [Float] { b.beam(deck + across * e + P3(0, 0.3, 0), anchor, 0.11, cable, Skin(.flood)) }
                }
            }
            routes.append(Route(points: path.enumerated().map { k, p in
                let f = simd_normalize(path[min(k + 1, n)] - path[max(k - 1, 0)])
                return p + P3(-f.z, 0, f.x) * 1.15
            }, traffic: 0.15, buses: true))
            routes.append(Route(points: path.enumerated().map { k, p in
                let f = simd_normalize(path[min(k + 1, n)] - path[max(k - 1, 0)])
                return p - P3(-f.z, 0, f.x) * 1.15
            }, traffic: 0.13))
            for t in stride(from: Float(0.1), through: 0.9, by: 0.1) {
                let p = point(t)
                light(p.x, p.z, 6, P3(1, 0.8, 0.5) * 0.45)
            }
        }
        light(120, 158, 14, P3(0.7, 0.5, 1) * 0.7)
        for r in [Rect(84, 128, 92, 147), Rect(148, 128, 156, 147), Rect(84, 191, 92, 206), Rect(148, 191, 156, 206)] { mass(r, 0.1) }
    }

    private func paraisopolis() {
        let r = Rect(160, 191, 236, 236)
        b.slab(r, 0.06, hex(0x9A8F80), Skin(.paving))
        // Alleys split the hillside into uneven clusters
        var x = r.x0 + 0.5
        while x < r.x1 - 3 {
            let w = random.range(6.4, 9.6)
            var z = r.z0 + 0.5
            while z < r.z1 - 3 {
                let d = random.range(6.4, 10.4)
                let lot = Rect(x, z, min(x + w - 0.9, r.x1), min(z + d - 0.8, r.z1))
                if lot.short > 1.6 { brickHomes(lot, 4) }
                z += d
            }
            walks.append((P3(x + w - 0.45, 0.08, r.z0), P3(x + w - 0.45, 0.08, r.z1)))
            light(x + w, random.range(r.z0, r.z1), 7, P3(1, 0.6, 0.26) * 0.7)
            light(x + w, random.range(r.z0, r.z1), 7, P3(1, 0.6, 0.26) * 0.7)
            x += w
        }
        for _ in 0..<9 { add(.kite, Instance(random.range(r.x0, r.x1), random.range(8, 14), random.range(r.z0, r.z1), tint: hex(random.pick([0xE23B2E, 0xF2C230, 0x2F8FD0, 0x3EA55A, 0xEDE9DF])), extra: P4(random.range(0, 9), 0, 0, 0))) }

        // Neighboring tower with a pool on each balcony
        let q = Rect(134, 208, 157, 236)
        pavement(q)
        b.slab(q.grown(-0.8), 0.18, Paint.grass, Skin(.grass))
        let shell = hex(0xEFEAE0)
        for (cx, cz, floors) in [(141, 216, 11), (149, 227, 9)] as [(Float, Float, Int)] {
            b.box(cx, 0.18, cz, 7, Float(floors) * 1.7 + 1, 7, shell, Skin(.balcony, 1.6, 0.85, seed: 190), top: grey)
            for k in 0..<floors {
                let y = 1.4 + Float(k) * 1.7
                let e: Float = k % 2 == 0 ? 1.1 : 0
                b.box(cx + 4.4, y, cz + 1.4 - e * 2, 2.4, 0.6, 3, shell, under: true)
                b.slab(Rect(cx + 3.6, cz + 0.2 - e * 2, cx + 5.4, cz + 2.6 - e * 2), y + 0.61, hex(0x4FB3C9), Skin(.pool))
                b.box(cx + 1.4 - e * 2, y, cz + 4.4, 3, 0.6, 2.4, shell, under: true)
                b.slab(Rect(cx + 0.2 - e * 2, cz + 3.6, cx + 2.6 - e * 2, cz + 5.4), y + 0.61, hex(0x4FB3C9), Skin(.pool))
            }
            mass(Rect(cx - 3.5, cz - 3.5, cx + 3.5, cz + 3.5), Float(floors) * 1.7)
        }
        b.slab(Rect(136, 226, 143, 233), 0.2, hex(0x4FB3C9), Skin(.pool))
        b.slab(Rect(150, 210, 155.5, 220), 0.2, hex(0xB2583C), Skin(.plain))
        b.box(152.7, 0.2, 215, 5.4, 0.45, 0.05, white)
        grove(q.grown(-1), 0.05, size: 1.1) { x, z in x < 137 || z < 211 }
        b.box(158.6, 0.14, 222, 0.3, 1.6, 28, hex(0xD9D3C6), Skin(.concrete))
    }

    private func usp() {
        let lane = Rect(-182, 191, -105, 206)
        b.slab(lane, 0.12, Paint.grass, Skin(.grass))
        b.slab(lane.grown(-2.4), 0.16, hex(0xBFB79F), Skin(.paving))
        b.slab(lane.grown(-3.4), 0.2, hex(0x3C6B72), Skin(.water))
        for x in stride(from: Float(-176), to: -110, by: 3) { for z in [196.6, 198.5, 200.4] as [Float] { b.box(x, 0.2, z, 0.16, 0.1, 0.16, hex(0xE2932B)) } }
        for (x, z) in [(-160, 195.5), (-139, 197.6), (-124, 199.4)] as [(Float, Float)] {
            b.taper(Rect(x - 2.2, z - 0.09, x + 2.2, z + 0.09), Rect(x - 2.6, z - 0.14, x + 2.6, z + 0.14), 0.2, 0.42, white)
            for k in 0..<4 {
                let px = x - 1.2 + Float(k) * 0.8
                b.box(px, 0.42, z, 0.2, 0.34, 0.2, hex(0xC8352B))
                b.beam(P3(px, 0.5, z - 1.1), P3(px + 0.3, 0.5, z + 1.1), 0.05, dark)
            }
        }
        for x in stride(from: Float(-181), to: -106, by: 3.4) { tree(x, 192.2, size: 0.9) }

        let r = Rect(-182, 208, -105, 236)
        pavement(r)
        b.slab(r.grown(-0.8), 0.17, Paint.grass, Skin(.grass))
        // FAU: a blind concrete box on folded pillars
        let concrete = hex(0xB7B0A3)
        b.at(-126, 0.17, 221) {
            b.box(0, 0, 0, 20, 2, 11, hex(0x3A4448), Skin(.curtain, 1.1, 2, seed: 200))
            b.box(0, 2.2, 0, 25, 3.6, 16, concrete, Skin(.concrete), top: hex(0x8FA0A2), roof: Skin(.glassroof), under: true)
            for x in stride(from: Float(-11), through: 11, by: 5.5) {
                for z in [-7.4, 7.4] as [Float] { b.taper(Rect(x - 0.12, z - 0.12, x + 0.12, z + 0.12), Rect(x - 1.5, z - 0.4, x + 1.5, z + 0.4), 0, 2.2, concrete) }
            }
        }
        mass(Rect(-138, 213, -114, 229), 5)
        // Torre do Relógio
        b.cylinder(-160, 0.17, 220, 6, 6, 0.1, hex(0x54707A), n: 28, roof: Skin(.pool))
        b.box(-160.7, 0.17, 220, 0.5, 15, 2.6, concrete, Skin(.concrete))
        b.box(-159.2, 0.17, 220, 0.5, 15, 2.6, concrete, Skin(.concrete))
        for y in stride(from: Float(2), to: 14, by: 2) { b.box(-159.95, y, 220, 1, 0.4, 1.6, concrete * 0.9) }
        b.box(-159.95, 12.4, 220, 1.4, 1.8, 1.8, hex(0xFFF3D6), Skin(.lantern))
        grove(r.grown(-1.5), 0.06, size: 1.3, bloom: 0.16) { x, z in !Rect(-141, 211, -111, 231).contains(x, z) && simd_distance(P2(x, z), P2(-160, 220)) > 8 }
        plaza(Rect(-154, 210, -142, 234), 18)
    }

    private func ipiranga() {
        let r = Rect(134, -67, 182, -7)
        pavement(r)
        b.slab(r.grown(-1), 0.17, Paint.grass, Skin(.grass))
        let ochre = hex(0xE9CF97)
        let trim = hex(0xF6EAC9)
        let slate = hex(0x8C7A6C)
        b.at(158, 0.17, -56) {
            b.box(0, 0, 0, 38, 0.7, 9, trim * 0.92)
            b.box(0, 0.7, 0, 36, 4.2, 6, ochre, Skin(.arches, 1.35, 2.1, seed: 210), top: slate)
            b.box(0, 4.9, 0, 36.4, 0.35, 6.4, trim, under: true)
            for s in [-1, 1] as [Float] {
                b.box(s * 16.6, 0.7, 0, 5, 5.2, 8.4, ochre, Skin(.arches, 1.25, 2.6, seed: 211))
                b.box(s * 16.6, 5.9, 0, 5.4, 0.35, 8.8, trim, under: true)
                b.taper(Rect(s * 16.6 - 2.4, -4, s * 16.6 + 2.4, 4), Rect(s * 16.6 - 1.2, -2.6, s * 16.6 + 1.2, 2.6), 6.25, 7.4, slate, Skin(.tile))
            }
            b.box(0, 0.7, 0.6, 10.6, 6, 9, ochre, Skin(.arches, 1.3, 3, seed: 212))
            b.box(0, 6.7, 0.6, 11, 0.4, 9.4, trim, under: true)
            for k in 0..<6 { b.cylinder(-4 + Float(k) * 1.6, 0.7, 5.7, 0.26, 0.23, 5.4, trim, n: 10) }
            b.box(0, 6.1, 5.5, 9.6, 0.6, 1, trim, under: true)
            b.gable(0, 6.7, 5.4, 9.8, 1.5, 1.4, trim, turned: true)
            b.box(0, 7.1, 0, 8, 1.6, 6.4, ochre, Skin(.arches, 1.3, 1.6, seed: 213))
            b.taper(Rect(-4.2, -3.4, 4.2, 3.4), Rect(-2, -1.4, 2, 1.4), 8.7, 10.2, slate, Skin(.tile))
            for x in stride(from: Float(-17), through: 17, by: 2.8) { b.box(x, 5.25, 3, 0.3, 0.7, 0.3, trim) }
            for k in 0..<5 { b.box(0, 0, 5.4 + Float(4 - k) * 0.4, 8, 0.15 * Float(k + 1), 0.5, trim * 0.95) }
        }
        mass(Rect(140, -60, 176, -52), 6)

        // Parterres
        let sand = hex(0xDCCDA6)
        b.slab(Rect(139, -48.6, 177, -10), 0.18, sand, Skin(.paving))
        for side in [-1, 1] as [Float] {
            for k in 0..<3 {
                let z = -47 + Float(k) * 11.4
                let x = 158 + side * 11.4
                let bed = Rect(x - 6.4, z, x + 6.4, z + 9.6)
                b.box(bed.cx, 0.18, bed.cz, bed.w, 0.42, bed.d, hex(0x3F6B38), Skin(.leaf), top: hex(0x47743F), roof: Skin(.grass))
                b.box(bed.cx, 0.18, bed.cz, bed.w - 1, 0.44, bed.d - 1, Paint.grass, roof: Skin(.grass))
                for i in 0..<18 {
                    let a = Float(i) / 18 * tau
                    let p = P2(bed.cx + cosf(a) * 3.8, bed.cz + sinf(a) * 2.9)
                    b.dome(p.x, 0.6, p.y, 0.5, 0.5, 0.5, hex(random.pick([0xD9466B, 0xE7B92E, 0x8E6BB8])), Skin(.flower), n: 6, rows: 2)
                }
                for q in [P2(-5.4, -3.8), P2(5.4, -3.8), P2(5.4, 3.8), P2(-5.4, 3.8)] { b.cylinder(bed.cx + q.x, 0.18, bed.cz + q.y, 0.5, 0.06, 2.6, hex(0x35603A), Skin(.leaf), n: 8) }
            }
        }
        b.slab(Rect(155.4, -46, 160.6, -17), 0.24, hex(0x4E8790), Skin(.pool))
        for z in stride(from: Float(-44), to: -17, by: 3) { b.cylinder(158, 0.24, z, 0.16, 0.02, 2, white, Skin(.jet, 9, 9), n: 6) }
        // Monumento à Independência
        b.box(158, 0.18, -12.6, 10, 1.2, 4.6, hex(0xC9C1B2), Skin(.concrete))
        b.box(158, 1.38, -12.6, 5, 2, 2.8, hex(0xD8D0BF))
        for k in 0..<7 { b.beam(P3(155.8 + Float(k) * 0.72, 3.3, -12.4), P3(155.7 + Float(k) * 0.72, 4.5 + 0.3 * sinf(Float(k) * 2), -12.4), 0.42, hex(0x5B5A48)) }
        for z in stride(from: Float(-64), to: -9, by: 4) {
            palm(136.4, z, size: 1.4)
            palm(179.6, z, size: 1.4)
        }
        light(158, -48, 14, P3(1, 0.78, 0.42) * 0.95)
        light(145, -52, 9, P3(1, 0.78, 0.42) * 0.7)
        light(171, -52, 9, P3(1, 0.78, 0.42) * 0.7)
        light(158, -30, 14, P3(1, 0.86, 0.6) * 0.5)
        plaza(Rect(140, -49, 176, -47.4), 24)
        plaza(Rect(150.6, -46, 154, -12), 14)
        plaza(Rect(162, -46, 165, -12), 14)
    }

    private func rivers() {
        let water = hex(0x55604A)
        let bank = Paint.grass * 0.9
        let level: Float = -2.4
        let e = City.extent + 400
        // Pinheiros, Tietê and the water leaving their meeting point
        b.slab(Rect(-e, 161, e, 179), level, water, Skin(.water))
        b.slab(Rect(-232, -e, -214, 161), level, water, Skin(.water))
        func side(_ a: P3, _ c: P3, _ into: P3) {
            let k = P3(0, level, 0) + into * 2.2
            b.quad(c, a, a + k, c + k, bank, Skin(.grass), normals: Array(repeating: simd_normalize(P3(into.x, 0.8, into.z)), count: 4))
            b.quad(a, c, c + k, a + k, bank, Skin(.grass), normals: Array(repeating: simd_normalize(P3(into.x, 0.8, into.z)), count: 4))
        }
        side(P3(-214, 0, 161), P3(300, 0, 161), P3(0, 0, 1))
        side(P3(-300, 0, 161), P3(-232, 0, 161), P3(0, 0, 1))
        side(P3(-300, 0, 179), P3(300, 0, 179), P3(0, 0, -1))
        side(P3(-214, 0, -300), P3(-214, 0, 161), P3(-1, 0, 0))
        side(P3(-232, 0, -300), P3(-232, 0, 161), P3(1, 0, 0))

        // Verges, cycle path and the commuter line
        b.slab(Rect(-210, 155, 300, 161), 0.05, bank, Skin(.grass))
        b.slab(Rect(-210, 179, 300, 183.5), 0.05, bank, Skin(.grass))
        b.slab(Rect(-210, 159.5, 300, 160.6), 0.08, hex(0xB2432F))
        b.slab(Rect(-210, 155.6, 300, 158.6), 0.09, hex(0x8D857A), Skin(.concrete))
        for z in [156.4, 157.8] as [Float] { b.slab(Rect(-210, z - 0.06, 300, z + 0.06), 0.13, hex(0x5B5550)) }
        for x in stride(from: Float(-205), to: 290, by: 9) {
            b.beam(P3(x, 0, 155.4), P3(x, 3.1, 155.4), 0.13, hex(0x8F9490))
            b.beam(P3(x, 3, 155.4), P3(x, 3, 158), 0.09, hex(0x8F9490))
        }
        b.beam(P3(-205, 2.9, 157.1), P3(290, 2.9, 157.1), 0.035, hex(0x3A3A3A))
        for x in stride(from: Float(-190), to: 280, by: 46) where abs(x - 120) > 30 {
            b.lattice(x, 0, 181.4, 1.1, 0.4, 15, 8, 0.13, [hex(0xB9BDBA)])
            for y in [10.5, 12.5, 14.5] as [Float] { b.beam(P3(x, y, 178.6), P3(x, y, 184.2), 0.14, hex(0xB9BDBA)) }
            let next = x + 46
            if next < 280 && abs(next - 120) > 30 {
                for y in [10.4, 12.4, 14.4] as [Float] {
                    for z in [178.7, 184.1] as [Float] {
                        for k in 0..<6 {
                            let (a, c) = (Float(k) / 6, Float(k + 1) / 6)
                            func sag(_ t: Float) -> P3 { P3(mix(x, next, t), y - 4 * t * (1 - t) * 1.6, z) }
                            b.beam(sag(a), sag(c), 0.045, hex(0x4A4A48))
                        }
                    }
                }
            }
        }
        for x in stride(from: Float(-200), to: 285, by: 5) {
            if town.bridges.contains(where: { $0.grown(1).contains(x, 180) }) || (abs(x - 120) < 36) { continue }
            tree(x, 182.8, y: 0.05, size: 0.9)
            if random.chance(0.35) { palm(x + 2, 159.1, y: 0.05, size: 0.85) }
        }
        for _ in 0..<16 {
            let cx = random.pick([-60, 40, 92, 150, 226]) as Float
            add(.capybara, Instance(cx + random.range(-5, 5), 0.06, random.range(180, 182), yaw: random.range(0, tau), scale: random.range(0.8, 1.15)))
        }
        for bridge in town.bridges where bridge.cz > 150 || bridge.x1 < -200 {
            let across = bridge.cz > 150
            for s in [-1, 1] as [Float] {
                if across { b.box(bridge.cx + s * (bridge.w / 2 - 0.15), 0, bridge.cz, 0.3, 0.6, bridge.d, hex(0xBDB6AA)) } else { b.box(bridge.cx, 0, bridge.cz + s * (bridge.d / 2 - 0.15), bridge.w, 0.6, 0.3, hex(0xBDB6AA)) }
            }
            for k in [0.36, 0.64] as [Float] {
                if across { b.box(bridge.cx, level - 0.4, mix(bridge.z0, bridge.z1, k), bridge.w * 0.8, -level, 1.2, hex(0xA9A498)) } else { b.box(mix(bridge.x0, bridge.x1, k), level - 0.4, bridge.cz, 1.2, -level, bridge.d * 0.8, hex(0xA9A498)) }
            }
        }

        // Railway cutting
        let cut = Town.rail
        for piece in [Rect(cut.x0, cut.z0, cut.x1, cut.z1)].minus(town.bridges) {
            b.slab(piece, -2.2, hex(0x7D766C), Skin(.concrete))
            b.wall(P2(piece.x0, piece.z0), P2(piece.x1, piece.z0), -2.2, 0, hex(0xA39D91), Skin(.concrete))
            b.wall(P2(piece.x1, piece.z1), P2(piece.x0, piece.z1), -2.2, 0, hex(0xA39D91), Skin(.concrete))
            for z in [-179.7, -178.9, -177.1, -176.3] as [Float] { b.slab(Rect(piece.x0, z - 0.06, piece.x1, z + 0.06), -2.14, hex(0x4E4A46)) }
            for x in stride(from: piece.x0 + 2, to: piece.x1, by: 8) where !(x > -76 && x < -36) {
                b.beam(P3(x, -2.2, -181), P3(x, 1.6, -181), 0.12, hex(0x8F9490))
                b.beam(P3(x, 1.5, -181), P3(x, 1.5, -175), 0.08, hex(0x8F9490))
            }
        }
    }

    private func jaragua() {
        // Pico do Jaraguá and the first ridge of the Cantareira
        hill(-276, -82, 30, 38, 25, 1)
        hill(-282, -150, 34, 42, 16, 3)
        hill(-280, -18, 26, 34, 12, 5)
        hill(-210, -268, 46, 34, 17, 7)
        let red = hex(0xD2402F)
        b.lattice(-276, 24.4, -82, 0.8, 0.2, 12, 8, 0.16, [red, white], Skin(.flood))
        b.lattice(-271, 21.5, -88, 0.7, 0.2, 9, 6, 0.16, [white, red], Skin(.flood))
        for p in [P3(-276, 36.4, -82), P3(-271, 30.5, -88)] { b.box(p.x, p.y, p.z, 0.6, 0.6, 0.6, hex(0xFF2A1A), Skin(.beacon)) }
    }
}

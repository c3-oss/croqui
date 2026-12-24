import Foundation
import simd

extension Town {
    /// Southwest is at the top, so the Serra do Japi closes the view.
    static let jundiai = Town(
        "Jundiaí", "terra da uva", latitude: -23.19, heading: 2,
        avenues: Road.avenues([(-204, 5.5), (-132, 5.5), (-66, 4), (0, 7), (56, 4), (108, 4), (186, 4), (240, 4)])
            + Road.avenues([(-236, 4), (-170, 4.5), (-104, 4), (-40, 4), (28, 5), (92, 4), (156, 4.5), (222, 4)], alongX: false),
        landmarks: [
            Rect(-35, 61, 22, 103), Rect(-99, 61, -74, 92), Rect(-72, 61, -45, 103), Rect(34, 61, 62, 92),
            Rect(97, 113, 150, 145), Rect(-35, 113, 22, 146), Rect(-99, 113, -45, 145), Rect(34, 113, 87, 145),
            Rect(-165, -61, -109, -8), Rect(34, -125, 87, -71), Rect(-35, -125, 22, -71), Rect(-99, -125, -45, -71),
            Rect(97, -125, 150, -71), Rect(162, -125, 190, -96), Rect(161.5, -61, 217, -8), Rect(34, 191, 151, 235),
            Rect(-165, 191, -45, 235), Rect(161.5, 191, 217, 235), Rect(34, -61, 87, -8), Rect(-35, 191, 22, 235),
        ],
        places: [
            Place(name: "Catedral do Desterro", note: "Marco zero · 1651", x: -8, z: 78, zoom: 48),
            Place(name: "Avenida Nove de Julho", note: "Às margens do Córrego do Mato", x: -3, z: 0, zoom: 40),
            Place(name: "Teatro Polytheama", note: "Inaugurado em 1911", x: -86, z: 78, zoom: 36),
            Place(name: "Solar do Barão", note: "Barão de Jundiaí · 1862", x: -58, z: 82, zoom: 42),
            Place(name: "Mosteiro de São Bento", note: "Fundado em 1668", x: 48, z: 77, zoom: 40),
            Place(name: "Ponte Torta", note: "Ponte dos Bondes · 1888", x: 119, z: 128, zoom: 34),
            Place(name: "Estação de Jundiaí", note: "São Paulo Railway · 1867", x: -6, z: 137, zoom: 50),
            Place(name: "Espaço Expressa", note: "Oficinas da Companhia Paulista", x: -72, z: 128, zoom: 54),
            Place(name: "Complexo Argos", note: "Tecelagem de 1913", x: 60, z: 127, zoom: 52),
            Place(name: "Parque da Uva", note: "Festa da Uva desde 1934", x: -137, z: -34, zoom: 56),
            Place(name: "Estádio Jayme Cintra", note: "Casa do Paulista · 1957", x: 189, z: -34, zoom: 54),
            Place(name: "Paço Municipal", note: "Araken Martinho · 1988", x: 60, z: -100, zoom: 50),
            Place(name: "Jardim Botânico", note: "Aos pés do Paço", x: -6, z: -96, zoom: 54),
            Place(name: "Sesc Jundiaí", note: "Inaugurado em 2015", x: -72, z: -98, zoom: 52),
            Place(name: "Bolão", note: "Ginásio Nicolino de Lucca · 1953", x: 123, z: -98, zoom: 52),
            Place(name: "Mesquita de Jundiaí", note: "Inaugurada em 1989", x: 176, z: -111, zoom: 38),
            Place(name: "Parque da Cidade", note: "À beira da represa", x: 92, z: 213, zoom: 74),
            Place(name: "JundiaíShopping", note: "Na Nove de Julho desde 2012", x: 60, z: -30, zoom: 56),
            Place(name: "Maxi Shopping", note: "Na Antônio Frederico Ozanan", x: -7, z: 214, zoom: 54),
            Place(name: "Vinhedos do Caxambu", note: "Uva niágara e vinho", x: -104, z: 213, zoom: 64),
            Place(name: "Serra do Japi", note: "Reserva da biosfera", x: 6, z: -206, zoom: 120),
        ],
        day: [
            .over(-4, 24, 200, 5.6, garoa: 0.2, hold: 6.5, drift: P3(-0.9, -0.9, -0.012)),
            .at("Estação de Jundiaí", 6.5, garoa: 0.12, drift: P3(0.6, 0, -0.012)),
            .at("Vinhedos do Caxambu", 7.3, drift: P3(0.8, 0, -0.012)),
            .at("Espaço Expressa", 8.1, drift: P3(0.5, 0.1, -0.01)),
            .at("Catedral do Desterro", 9, drift: P3(0, -0.4, -0.014)),
            .at("Teatro Polytheama", 9.8, drift: P3(0.5, 0, -0.01)),
            .at("Ponte Torta", 10.6, hold: 5, drift: P3(0.3, 0.2, -0.014)),
            .at("Parque da Cidade", 11.8, hold: 6, drift: P3(1, 0, -0.012)),
            .at("Maxi Shopping", 12.6, drift: P3(-0.5, 0, -0.01)),
            .at("Complexo Argos", 13.4, drift: P3(-0.5, 0, -0.01)),
            .at("Jardim Botânico", 14.4, garoa: 0.9, hold: 6, drift: P3(0.5, 0, -0.012)),
            .at("Paço Municipal", 15.4, garoa: 0.4, drift: P3(0.3, 0.2, -0.012)),
            .at("Serra do Japi", 16.6, hold: 6.4, drift: P3(-1.4, 0, -0.012)),
            .at("Parque da Uva", 17.6, drift: P3(0.5, 0, -0.012)),
            .at("Bolão", 18.4, hold: 5, drift: P3(-0.4, 0.2, -0.008)),
            .at("Sesc Jundiaí", 19.2, hold: 5, drift: P3(0.4, 0.1, -0.012)),
            .at("JundiaíShopping", 19.7, drift: P3(0.5, 0, -0.01)),
            .at("Estádio Jayme Cintra", 20.2, drift: P3(0.4, 0.3, -0.01)),
            .at("Avenida Nove de Julho", 21, garoa: 0.2, hold: 5.4, drift: P3(-1.6, 0, 0)),
            .at("Catedral do Desterro", 22.4, garoa: 0.8, hold: 6, drift: P3(0.3, 0, -0.012)),
            .over(0, 20, 150, 26.4, garoa: 0.5, hold: 4.5, drift: P3(-0.8, -0.6, 0.012)),
        ],
        district: { x, z in
            if z > 178 { return abs(x) < 170 ? .madalena : .outskirts }
            if z > 108 { return .bras }
            if z > 52 { return x > -108 && x < 96 ? .center : .pompeia }
            if z < -138 { return .bras }
            if abs(z) < 34 && abs(x) < 172 { return .jardins }
            return z < -62 || abs(x) > 172 ? .ipiranga : .pompeia
        },
        build: { $0.jundiai() }
    ) { town in
        let (river, creek) = (Rect(-300, 164, 300, 174), Rect(117, 113, 123, 145))
        for i in town.avenues.indices where town.avenues[i].half == 7 { (town.avenues[i].median, town.avenues[i].margin) = (2.4, 1.2) }
        town.open = [river, creek] + City.mato(town.avenues)
        town.bridges = [(-170, 4.5), (-40, 4), (28, 5), (156, 4.5)].map { (c: Float, h: Float) in Rect(c - h, 145, c + h, 182) }
        town.closed = [Rect(-300, 146, 300, 181.5), Rect(-300, -300, 300, -213)]
        town.clear = town.closed
        town.core = Rect(-240, -214, 232, 250)
        town.views = [
            (Rect(-35, 61, 22, 103), 5), (Rect(-99, 61, -74, 92), 4), (Rect(-72, 61, -45, 103), 3), (Rect(34, 61, 62, 92), 3.5), (Rect(97, 113, 150, 145), 3),
            (Rect(-35, 113, 22, 146), 4), (Rect(-99, 113, -45, 145), 4), (Rect(34, 113, 87, 145), 5), (Rect(-165, -61, -109, -8), 4), (Rect(34, -125, 87, -71), 5),
            (Rect(-35, -125, 22, -71), 4), (Rect(-99, -125, -45, -71), 5), (Rect(97, -125, 150, -71), 5), (Rect(162, -125, 190, -96), 5), (Rect(161.5, -61, 217, -8), 5),
            (Rect(34, -61, 87, -8), 4), (Rect(-35, 191, 22, 235), 4), (Rect(-99, -6, 87, 2.4), 0.6),
        ]
        town.busy = [Rect(-300, -9, 300, 9)]
        town.trains = [
            Line(z: 152.2, y: 0.13, way: 1, phase: 0, cars: 6, color: 0x8A2336, wrecked: true), Line(z: 154.6, y: 0.13, way: -1, phase: 31, cars: 6, color: 0x8A2336, wrecked: true),
            Line(z: 157.4, y: 0.13, way: -1, phase: 12, cars: 14, color: 0x4A4E50, wrecked: true),
        ]
        town.thermals = [P3(-60, 34, -236), P3(170, 26, 178)]
        town.channel = (169, -1.4)
        town.flights = [
            (true, 2, 15, 1), (true, -3, 20, -1), (true, -132, 18, 1), (true, -129, 23, -1), (true, -204, 20, 1), (true, 57, 26, -1), (true, 109, 22, 1), (true, 187, 20, -1),
            (false, 28, 24, 1), (false, 31, 28, -1), (false, -104, 25, 1), (false, -40, 30, -1), (false, 92, 22, 1), (false, 157, 26, -1), (false, -171, 21, 1),
        ]
        town.reach = Rect(-250, -214, 240, 240)
        town.water = [Rect(-300, 167, 300, 171), Rect(-300, -1, 300, 1), Rect(56, 204, 128, 222)]
        town.parks = [Rect(-300, -300, 300, -214), Rect(-35, -125, 22, -71), Rect(34, 191, 151, 235), Rect(-165, 191, -45, 235), Rect(161.5, 191, 217, 235), Rect(-165, -61, -109, -8)]
    }
}

private let white = hex(0xF0ECE2)
private let grey = hex(0xB3AEA4)
private let dark = hex(0x2E363A)
private let sand = hex(0xCDBE9C)
private let brick = hex(0xB4633F)

extension City {
    fileprivate func jundiai() {
        cathedral()
        polytheama()
        solar()
        monastery()
        station()
        workshops()
        argos()
        crookedBridge()
        grapePark()
        townHall()
        garden()
        sesc()
        bolao()
        mosque()
        jaymeCintra()
        noveDeJulho()
        jundiaiShopping()
        maxiShopping()
        reservoir()
        vineyards()
        railway()
        motorways()
        japi()
    }

    // MARK: Center

    private func cathedral() {
        let r = Rect(-35, 61, 22, 103)
        pavement(r)
        let (cream, trim, slate) = (hex(0xE9DDBF), hex(0xF7F0DD), hex(0x6B6F72))
        b.at(-16, 0.14, 84) {
            // Nave, aisles and transept
            b.box(0, 0, -10.5, 8, 7.4, 21, cream, Skin(.arches, 1.6, 3.7, seed: 61))
            b.gable(0, 7.4, -10.5, 8.6, 3.2, 21, slate, Skin(.tile), ends: cream, turned: true)
            for s in [-1, 1] as [Float] {
                b.box(s * 5.4, 0, -10.5, 3, 4.4, 20, cream, Skin(.arches, 1.5, 4.4, seed: 62), top: slate)
                b.quad(P3(s * 4, 5.6, s > 0 ? -0.5 : -20.5), P3(s * 4, 5.6, s > 0 ? -20.5 : -0.5), P3(s * 7.1, 4.4, s > 0 ? -20.5 : -0.5), P3(s * 7.1, 4.4, s > 0 ? -0.5 : -20.5), slate, Skin(.tile))
                b.quad(P3(s * 7.1, 4.4, s > 0 ? -0.5 : -20.5), P3(s * 7.1, 4.4, s > 0 ? -20.5 : -0.5), P3(s * 4, 5.6, s > 0 ? -20.5 : -0.5), P3(s * 4, 5.6, s > 0 ? -0.5 : -20.5), slate, Skin(.tile))
                for z in stride(from: Float(-19), to: -1, by: 3) {
                    b.box(s * 7, 0, z, 0.8, 4.8, 0.5, trim)
                    b.cylinder(s * 7, 4.8, z, 0.3, 0, 0.9, trim, n: 4, faceted: true)
                }
            }
            b.box(0, 0, -17, 17, 6.8, 5, cream, Skin(.arches, 1.6, 3.4, seed: 63))
            b.gable(0, 6.8, -17, 17.2, 2.6, 5.4, slate, Skin(.tile), ends: cream)
            // Front: a portal, a rose and two towers with spires
            b.box(0, 0, 0.4, 7.4, 9, 1.4, cream, Skin(.arches, 2.4, 4.5, seed: 64))
            b.gable(0, 9, 0.4, 7.4, 3.4, 1.5, trim, ends: cream, turned: true)
            b.gable(0, 2.6, 1.2, 3, 1.9, 0.7, trim, turned: true)
            b.box(0, 0, 1.2, 1.7, 2.9, 0.5, hex(0x5A3A26))
            for i in 0..<16 {
                let (a, c) = (Float(i) / 16 * tau, Float(i + 1) / 16 * tau)
                b.tri(P3(0, 6.7, 1.16), P3(cosf(a) * 1.25, 6.7 + sinf(a) * 1.25, 1.16), P3(cosf(c) * 1.25, 6.7 + sinf(c) * 1.25, 1.16), hex(0x6E7FA8), Skin(.stained), uv: [P2(0.5, 0.5), P2(0.5 + cosf(a) / 2, 0.5 + sinf(a) / 2), P2(0.5 + cosf(c) / 2, 0.5 + sinf(c) / 2)])
            }
            for s in [-1, 1] as [Float] {
                b.box(s * 5.2, 0, 0.2, 3.2, 12.6, 3.2, cream, Skin(.arches, 1.6, 4.2, seed: 65))
                for (x, z) in [(-1.6, -1.4), (1.6, -1.4), (-1.6, 1.8), (1.6, 1.8)] as [(Float, Float)] {
                    b.box(s * 5.2 + x, 0, z, 0.5, 12.8, 0.5, trim)
                    b.cylinder(s * 5.2 + x, 12.8, z, 0.36, 0, 1.7, trim, n: 4, faceted: true)
                }
                for y in [4.2, 8.4, 12.6] as [Float] { b.box(s * 5.2, y, 0.2, 3.6, 0.24, 3.6, trim, under: true) }
                b.cylinder(s * 5.2, 12.8, 0.2, 1.7, 0.05, 7.4, hex(0x7C868A), Skin(.tile), n: 8, faceted: true)
                b.beam(P3(s * 5.2, 20, 0.2), P3(s * 5.2, 21.6, 0.2), 0.12, trim)
                b.beam(P3(s * 5.2 - 0.45, 21, 0.2), P3(s * 5.2 + 0.45, 21, 0.2), 0.12, trim)
            }
            for k in 0..<4 { b.box(0, 0, 2 + Float(3 - k) * 0.4, 9 + Float(3 - k) * 0.6, 0.14 * Float(k + 1), 0.5, trim * 0.92) }
        }
        mass(Rect(-24, 62, -8, 85), 9)

        // Praça Governador Pedro de Toledo
        b.slab(Rect(-34, 88, 21, 102), 0.17, hex(0xC9C1B0), Skin(.paving))
        for (x, z) in [(-28, 95), (-15, 97), (-2, 95), (12, 95)] as [(Float, Float)] {
            b.cylinder(x, 0.14, z, 3.4, 3.4, 0.24, trim * 0.85, n: 20, top: Paint.grass, roof: Skin(.grass))
            for k in 0..<3 { tree(x + cosf(Float(k) * 2.1) * 1.9, z + sinf(Float(k) * 2.1) * 1.9, y: 0.3, size: 1.3, bloom: 0.35) }
        }
        b.cylinder(-8.6, 0.16, 92, 1.7, 1.7, 0.4, trim, n: 16, roof: Skin(.pool))
        b.cylinder(-8.6, 0.5, 92, 0.12, 0.03, 1.6, white, Skin(.jet, 9, 9), n: 6)
        // Marco zero
        b.box(-22, 0.17, 91.4, 1, 0.9, 1, hex(0x8F8A80), Skin(.concrete), top: hex(0xC8A24A))
        for x in stride(from: Float(-33), to: 21, by: 9) { palm(x, 101.6, size: 1.2) }
        for (k, x) in [-0.5, 5.5, 11, 17].enumerated() as EnumeratedSequence<[Float]> { townhouse(Rect(x, 62.5, x + 4.8, 72), 2 + k % 2, hex([0xE8B04A, 0xEDE7DB, 0x7FB2A6, 0xD96F4E][k])) }
        plaza(Rect(-33, 88, 20, 101), 60)
        plaza(Rect(0, 74, 20, 86), 14)
        grove(Rect(1, 75, 20, 86), 0.05, size: 1.2, bloom: 0.3)
        light(-16, 88, 14, P3(1, 0.78, 0.46) * 0.95)
        light(6, 94, 11, P3(1, 0.8, 0.5) * 0.7)
        light(-29, 95, 9, P3(1, 0.8, 0.5) * 0.7)
    }

    private func polytheama() {
        let r = Rect(-99, 61, -74, 92)
        pavement(r)
        let shell = hex(0xDDE3E6)
        b.at(-86.5, 0.14, 84) {
            // Bare brick hall behind a plaster front
            b.box(0, 0, -11.5, 17, 7.6, 19, hex(0xCDB79C), Skin(.arches, 2.6, 3.8, seed: 71), top: hex(0x9B968C))
            b.gable(0, 7.6, -11.5, 17.6, 2.8, 19.4, hex(0x9AA2A4), Skin(.shed), ends: hex(0xCDB79C), turned: true)
            b.box(0, 0, -20, 12, 11, 4.4, hex(0xC4AC90), Skin(.brick, 1, 1), top: hex(0x9B968C))
            b.box(0, 0, -1.2, 18.4, 6.6, 2.2, shell, Skin(.concrete))
            for x in [-8.6, -4.6, 4.6, 8.6] as [Float] {
                b.box(x, 0, 0.1, 1, 8, 0.7, white)
                b.box(x, 8, 0.1, 1.5, 0.3, 1.1, white, under: true)
                b.dome(x, 8.3, 0.1, 0.42, 0.8, 0.42, white, n: 8, rows: 4)
            }
            b.box(0, 6.6, -1.2, 18.8, 0.35, 2.6, white, under: true)
            // Curved pediment
            let arc = (0...12).map { k -> P2 in let a = Float(k) / 12 * .pi; return P2(cosf(a) * 4.4, sinf(a) * 2.7) }
            for k in 0..<12 {
                b.quad(P3(arc[k + 1].x, 6.9, 0.1), P3(arc[k].x, 6.9, 0.1), P3(arc[k].x, 6.9 + arc[k].y, 0.1), P3(arc[k + 1].x, 6.9 + arc[k + 1].y, 0.1), shell)
                b.beam(P3(arc[k].x, 6.9 + arc[k].y, 0.1), P3(arc[k + 1].x, 6.9 + arc[k + 1].y, 0.1), 0.34, white)
            }
            b.box(0, 9.5, 0.1, 0.5, 1.1, 0.5, white)
            for x in [-6.6, -2.3, 0, 2.3, 6.6] as [Float] {
                b.box(x, 0, 0, 1.3, 2.8, 0.2, hex(0x4A2E22))
                b.box(x, 3.8, 0, 1.3, 1.9, 0.2, hex(0x2C3A40), Skin(.curtain, 0.5, 0.5, seed: 5))
            }
            b.box(0, 3.1, 0.9, 12, 0.24, 1.9, hex(0x4A5052), under: true)
        }
        lettering("POLYTHEAMA", -86.5, 3.55, 86.1, size: 0.2, hex(0xFFE2A0), Skin(.neon))
        mass(Rect(-95, 62, -78, 84), 8)
        plaza(Rect(-98, 86.2, -75, 91.4), 34)
        light(-86, 88, 12, P3(1, 0.75, 0.4) * 0.9)
        for x in [-97.4, -75.6] as [Float] { for z in [66, 74, 82, 90] as [Float] { palm(x, z, size: 1.1) } }
    }

    private func solar() {
        let r = Rect(-72, 61, -45, 103)
        pavement(r)
        let (cream, green) = (hex(0xF1E8D2), hex(0x4E7A5C))
        // Eleven openings on the street, two wings and the garden behind
        b.box(-58.5, 0.14, 96.6, 22, 3.4, 6.4, cream, Skin(.arches, 2, 3.4, seed: 81))
        b.box(-58.5, 3.54, 96.6, 22.5, 0.2, 6.9, white, under: true)
        b.gable(-58.5, 3.74, 96.6, 23, 1.9, 7.4, hex(0xA8654C), Skin(.tile), hip: 3.2)
        b.box(-58.5, 0.14, 99.9, 1.5, 2.7, 0.14, green)
        for k in 0..<11 where k != 5 { b.box(-68.5 + Float(k) * 2, 1, 99.9, 0.95, 1.7, 0.1, green, Skin(.shutter, 0.95, 1.7)) }
        for x in [-68.6, -48.4] as [Float] {
            b.box(x, 0.14, 85, 4.2, 3, 17, cream, Skin(.arches, 1.9, 3, seed: 82))
            b.gable(x, 3.14, 85, 4.8, 1.2, 17.4, hex(0xA8654C), Skin(.tile), hip: 1.6, turned: true)
        }
        mass(Rect(-70, 93.4, -47, 99.8), 4)
        b.slab(Rect(-66, 63, -51, 93), 0.17, Paint.grass, Skin(.grass))
        b.slab(Rect(-59.3, 63, -57.7, 93), 0.19, sand, Skin(.paving))
        b.slab(Rect(-66, 77.2, -51, 78.8), 0.19, sand, Skin(.paving))
        for (x, z) in [(-62.6, 71), (-54.4, 71), (-62.6, 85), (-54.4, 85)] as [(Float, Float)] {
            b.cylinder(x, 0.17, z, 2.6, 2.6, 0.34, hex(0x47743F), Skin(.leaf), n: 18, top: hex(0x9A5744))
            for k in 0..<10 { b.dome(x + cosf(Float(k) * 0.63) * 1.7, 0.5, z + sinf(Float(k) * 0.63) * 1.7, 0.42, 0.42, 0.42, hex(random.pick([0xE23B2E, 0xF2C230, 0xE7A3B8])), Skin(.flower), n: 6, rows: 2) }
            tree(x, z, y: 0.4, size: 0.8, bloom: 0)
        }
        // Red footbridge over the pond
        b.cylinder(-58.5, 0.18, 78, 2.4, 2.4, 0.06, hex(0x5B7F62), n: 20, roof: Skin(.water))
        let arch = (0...8).map { k -> P3 in P3(-61.6 + Float(k) * 0.775, 0.3 + sinf(Float(k) / 8 * .pi) * 0.7, 78) }
        b.ribbon(arch, 1, 0.12, hex(0xB8281E))
        for z in [77.5, 78.5] as [Float] { for k in 0..<8 { b.beam(arch[k] + P3(0, 0.6, z - 78), arch[k + 1] + P3(0, 0.6, z - 78), 0.09, hex(0xC8281E)); b.beam(arch[k] + P3(0, 0, z - 78), arch[k] + P3(0, 0.6, z - 78), 0.07, hex(0xC8281E)) } }
        for z in [64.5, 91] as [Float] { palm(-64.6, z, size: 1.5); palm(-52.4, z, size: 1.5) }
        plaza(Rect(-65, 64, -52, 92), 12)
        plaza(Rect(-70, 100.4, -47, 102.6), 10)
        light(-58, 100, 10, P3(1, 0.8, 0.5) * 0.7)
        light(-58, 78, 9, P3(1, 0.85, 0.6) * 0.6)
    }

    private func monastery() {
        let r = Rect(34, 61, 62, 92)
        pavement(r)
        church(41, 86, width: 8.4, depth: 20, height: 6.4, towers: 1, hex(0xF4EFE2), trim: hex(0xD8C79C), spire: hex(0xC9B68A), domed: false)
        let wall = hex(0xF1EBDD)
        for (rect, turned) in [(Rect(47, 63.5, 61, 68), false), (Rect(47, 80, 61, 84.5), false), (Rect(56.5, 68, 61, 80), true)] {
            b.box(rect.cx, 0.14, rect.cz, rect.w, 3.6, rect.d, wall, Skin(.arches, 1.4, 1.8, seed: 91))
            b.gable(rect.cx, 3.74, rect.cz, rect.w + 0.6, 1.3, rect.d + 0.6, hex(0xA8654C), Skin(.tile), ends: wall, hip: 1.8, turned: turned)
            mass(rect, 4)
        }
        b.slab(Rect(47.5, 68.4, 56, 79.6), 0.18, Paint.grass, Skin(.grass))
        b.cylinder(51.8, 0.18, 74, 1, 1, 0.5, hex(0xB9B2A3), n: 12, roof: Skin(.pool))
        for q in [P2(49, 70), P2(54.6, 70), P2(49, 78), P2(54.6, 78)] { b.cylinder(q.x, 0.18, q.y, 0.5, 0.06, 2.8, hex(0x35603A), Skin(.leaf), n: 8) }
        plaza(Rect(35, 87.6, 61, 91.4), 16)
        for x in stride(from: Float(48), to: 61, by: 4) { tree(x, 88, size: 1.1, bloom: 0.3) }
        light(41, 89, 10, P3(1, 0.8, 0.5) * 0.7)
    }

    // MARK: Railway and mills

    private func railway() {
        let bed = Rect(-300, 150.6, 300, 159)
        b.slab(Rect(-300, 146, 300, 164), 0.05, Paint.grass * 0.9, Skin(.grass))
        b.slab(Rect(-300, 174, 300, 181.5), 0.05, Paint.grass * 0.9, Skin(.grass))
        b.slab(bed, 0.09, hex(0x857C70), Skin(.concrete))
        for z in [152.2, 154.6, 157.4] as [Float] {
            for s in [-0.3, 0.3] as [Float] { b.slab(Rect(-300, z + s - 0.05, 300, z + s + 0.05), 0.13, hex(0x5B5550)) }
        }
        for x in stride(from: Float(-286), to: 290, by: 9) {
            b.beam(P3(x, 0, 159.2), P3(x, 3.1, 159.2), 0.13, hex(0x8F9490))
            b.beam(P3(x, 3, 159.2), P3(x, 3, 151.6), 0.09, hex(0x8F9490))
        }
        for z in [152.2, 154.6] as [Float] { b.beam(P3(-286, 2.9, z), P3(286, 2.9, z), 0.035, dark) }
        stream(Rect(-300, 164, 300, 174), 0x5A6A54)
        for x in stride(from: Float(-280), to: 285, by: 4.6) {
            if town.bridges.contains(where: { $0.grown(1).contains(x, 178) }) { continue }
            tree(x, 176.6, y: 0.05, size: 1)
            if random.chance(0.6) { tree(x + 2, 162, y: 0.05, size: 0.9) }
        }
        for _ in 0..<18 {
            let cx = random.pick([-120, -72, 60, 118, 190]) as Float
            add(.capybara, Instance(cx + random.range(-5, 5), 0.06, random.range(174.4, 176), yaw: random.range(0, tau), scale: random.range(0.8, 1.15)))
        }
    }

    private func station() {
        pavement(Rect(-35, 113, 22, 146))
        let (yellow, trim, tile) = (hex(0xDDB36A), hex(0xF2E6C6), hex(0x8E5140))
        b.box(-6, 0.14, 141, 40, 3.2, 5, yellow, Skin(.arches, 1.7, 3.2, seed: 101))
        for x in stride(from: Float(-25), through: 13, by: 3.8) { b.box(x, 0.14, 141, 0.3, 3.3, 5.3, trim) }
        b.gable(-6, 3.34, 141, 41, 2, 6.2, tile, Skin(.tile), hip: 2.6)
        b.box(-6, 0.14, 141, 11, 4.8, 6, yellow * 1.03, Skin(.arches, 1.8, 2.4, seed: 102))
        b.gable(-6, 4.94, 141, 11.8, 2.4, 6.8, tile, Skin(.tile), hip: 2.2)
        b.box(-6, 6.4, 144, 2.6, 1.8, 0.7, trim)
        b.gable(-6, 8.2, 144, 2.8, 0.9, 0.9, tile, turned: true)
        // Platform canopy on iron brackets
        b.box(-6, 0.05, 148.4, 58, 0.5, 4.2, hex(0xA9A399), Skin(.concrete), top: hex(0xC9C1B0), roof: Skin(.paving))
        for x in stride(from: Float(-33), through: 21, by: 4.5) {
            b.beam(P3(x, 0.5, 147.6), P3(x, 3.1, 147.6), 0.16, hex(0x33503E))
            b.beam(P3(x, 2.4, 147.6), P3(x, 3.1, 149.6), 0.1, hex(0x33503E))
        }
        b.box(-6, 3.1, 148.4, 57, 0.16, 4.6, hex(0x8C7A6C), Skin(.shed), roof: Skin(.shed), under: true)
        // Iron footbridge over the tracks
        for z in [149.6, 160.4] as [Float] { b.lattice(17, 0.1, z, 0.7, 0.7, 5, 4, 0.12, [hex(0x5C4038)]) }
        b.box(17, 5.1, 155, 1.8, 0.2, 13, hex(0x6A4A40), under: true)
        for x in [16.1, 17.9] as [Float] { b.lattice(x, 5.2, 155, 0.02, 0.02, 0.9, 1, 0.1, [hex(0x5C4038)]); b.box(x, 5.9, 155, 0.1, 0.1, 13, hex(0x5C4038)) }
        for k in 0..<10 { b.box(18.8 + Float(k) * 0.4, 4.7 - Float(k) * 0.5, 149.6, 0.45, 0.3, 1.5, hex(0x6A4A40), under: true) }
        mass(Rect(-26, 138, 14, 144), 4)

        b.slab(Rect(-34, 114, 21, 136.6), 0.17, hex(0xC2B9A8), Skin(.paving))
        for x in [-27, -13, 1, 15] as [Float] {
            b.box(x, 0.14, 126, 8, 0.3, 8, trim * 0.85, top: Paint.grass, roof: Skin(.grass))
            tree(x - 1.6, 126, y: 0.4, size: 1.3, bloom: 0.4)
            tree(x + 2, 124.4, y: 0.4, size: 1.1)
        }
        for (k, x) in stride(from: Float(-34), to: 18, by: 6.6).enumerated() { townhouse(Rect(x, 114.4, x + 6, 119.4), 1 + (k * 7) % 3, hex(random.pick(Paint.houses))) }
        plaza(Rect(-33, 131, 20, 137), 40)
        plaza(Rect(-32, 146.6, 20, 149.4), 34, still: true, y: 0.56)
        light(-6, 137, 13, P3(1, 0.75, 0.4) * 0.85)
        for x in [-26, 14] as [Float] { light(x, 148, 9, P3(1, 0.8, 0.5) * 0.7) }
    }

    private func workshops() {
        let r = Rect(-99, 113, -45, 145)
        pavement(r, Skin(.paving), color: hex(0xA79C8C))
        // Repair sheds of the Companhia Paulista
        for k in 0..<4 {
            let z = 139.4 - Float(k) * 6
            b.box(-78, 0.14, z, 38, 4.2, 5.8, hex(0xB9734F), Skin(.arches, 2, 4.2, seed: 111))
            b.gable(-78, 4.34, z, 38.6, 1.9, 6.1, hex(0x9A7466), Skin(.tile), ends: brick)
            b.box(-78, 5.7, z, 34, 0.7, 1.3, hex(0x6A7476), Skin(.glassroof, 0.8, 0.7))
            for x in stride(from: Float(-96), through: -60, by: 4) { b.box(x, 0.14, z + 2.95, 0.4, 4.3, 0.24, hex(0xE0CBA4)) }
        }
        mass(Rect(-97, 118, -59, 142), 5)
        b.cylinder(-54, 0.14, 118.6, 1.2, 0.8, 15, brick, Skin(.brick, 1, 1), n: 14, top: dark)
        b.cylinder(-54, 14.6, 118.6, 1.1, 1.1, 0.5, hex(0xD8C49C), n: 14)
        // Water tank and two engines of the museum
        for q in [P2(-1, -1), P2(1, -1), P2(1, 1), P2(-1, 1)] { b.beam(P3(-49.6 + q.x, 0.14, 119 + q.y), P3(-49.6 + q.x * 0.8, 6, 119 + q.y * 0.8), 0.2, hex(0x4A5A60)) }
        b.cylinder(-49.6, 6, 119, 1.9, 1.9, 2.6, hex(0x8E4A34), Skin(.shed), n: 16, top: hex(0x5C6A6C))
        for (z, tint) in [(141.4, 0x1F2A2C), (137.2, 0x2F4F7A)] as [(Float, Int)] { engine(-52, z, hex(tint)) }
        for z in [141.4, 137.2] as [Float] { for s in [-0.3, 0.3] as [Float] { b.slab(Rect(-58, z + s - 0.05, -45.6, z + s + 0.05), 0.2, hex(0x5B5550)) } }
        for (x, z) in [(-57, 114.6), (-88, 115), (-80, 115), (-72, 115), (-64, 115), (-47, 131), (-56, 129)] as [(Float, Float)] { tree(x, z, size: 1.3) }
        plaza(Rect(-58, 122, -46, 135), 26)
        light(-52, 130, 11, P3(1, 0.8, 0.5) * 0.7)
        light(-78, 143.6, 10, P3(1, 0.72, 0.4) * 0.6)
        light(-94, 143.6, 9, P3(1, 0.72, 0.4) * 0.6)
    }

    /// Steam engine with its tender, facing -x.
    private func engine(_ x: Float, _ z: Float, _ color: P3) {
        b.at(x, 0.2, z) {
            b.frame(simd_float3x3(P3(0, 1, 0), P3(-1, 0, 0), P3(0, 0, 1)), P3(1.2, 1.15, 0)) { b.cylinder(0, 0, 0, 0.55, 0.55, 4, color, n: 12, top: hex(0x8A8278)) }
            b.box(1.7, 0.5, 0, 1.5, 1.7, 1.3, color, Skin(.punched, 0.7, 0.8), top: hex(0x9A3328), under: true)
            b.box(-0.6, 0.3, 0, 5.4, 0.34, 1.1, hex(0x7A2A20), under: true)
            b.cylinder(-2.1, 1.6, 0, 0.16, 0.24, 0.8, dark, n: 10)
            b.dome(-0.6, 1.62, 0, 0.3, 0.4, 0.3, hex(0xC8A24A), n: 10, rows: 3)
            for dx in [-2, -1, 0, 1, 2] as [Float] { b.box(dx, 0, 0, 0.6, 0.6, 1, hex(0x33302E)) }
            b.box(4, 0.3, 0, 2.4, 1.2, 1.2, color, top: hex(0x26282A), under: true)
            for dx in [3.3, 4.7] as [Float] { b.box(dx, 0, 0, 0.5, 0.5, 1, hex(0x33302E)) }
        }
    }

    private func argos() {
        pavement(Rect(34, 113, 87, 145))
        let (plaster, trim) = (hex(0xDDBE84), hex(0xEFE0BD))
        b.box(60, 0.14, 138.6, 48, 7.2, 9, plaster, Skin(.arches, 1.9, 2.4, seed: 121), top: hex(0x9B968C))
        for y in [2.5, 4.9, 7.3] as [Float] { b.box(60, y, 138.6, 48.4, 0.2, 9.4, trim, under: true) }
        b.box(41, 0.14, 139.4, 5.4, 12, 9.4, plaster * 1.03, Skin(.arches, 1.8, 2.4, seed: 122), top: hex(0x9B968C))
        b.box(41, 12.14, 139.4, 5.9, 0.35, 9.9, trim, under: true)
        b.box(41, 12.5, 139.4, 3.2, 2.2, 3.2, plaster, Skin(.clock, 99, 99))
        // Weaving hall under sawtooth skylights
        b.box(63, 0.14, 124, 42, 3.4, 18, hex(0xC98A5A), Skin(.brick, 1, 1))
        for k in 0..<10 {
            let x = 42 + Float(k) * 4.2
            b.taper(Rect(x, 115, x + 4.2, 133), Rect(x, 115, x + 0.02, 133), 3.54, 5.2, hex(0xA8654C), Skin(.tile), faces: [Skin(.brick, 1, 1), Skin(.tile), Skin(.brick, 1, 1), Skin(.glassroof, 0.6, 1)])
        }
        b.cylinder(37.6, 0.14, 118, 1.3, 0.85, 17, brick, Skin(.brick, 1, 1), n: 14, top: dark)
        b.cylinder(37.6, 16.6, 118, 1.2, 1.2, 0.6, hex(0xD8C49C), n: 14)
        lettering("ARGOS", 66, 8.6, 143, size: 0.42, hex(0x8A2A20))
        mass(Rect(36, 115, 84, 143), 6)
        plaza(Rect(35, 143.4, 86, 144.8), 18)
        for x in [48, 60, 72] as [Float] { light(x, 144.4, 9, P3(1, 0.75, 0.42) * 0.7) }
    }

    private func crookedBridge() {
        let r = Rect(97, 113, 150, 145)
        for side in [Rect(97, 113, 116.6, 145), Rect(123.4, 113, 150, 145)] {
            pavement(side)
            b.slab(side.grown(-0.8), 0.17, Paint.grass, Skin(.grass))
        }
        let (x0, x1, level): (Float, Float, Float) = (117, 123, -2.2)
        // Rio Guapeva between walls
        b.slab(Rect(x0, 113, x1, 145), level, hex(0x5F6B52), Skin(.water))
        for (a, c) in [(P2(x0, 145), P2(x0, 113)), (P2(x1, 113), P2(x1, 145)), (P2(x1, 145), P2(x0, 145)), (P2(x0, 113), P2(x1, 113))] { b.wall(c, a, level, 0.14, hex(0x9C968B), Skin(.concrete)) }
        // The bridge: a brick arch whose ends turn aside
        let clay = hex(0xC27A4A)
        let n = 22
        func rim(_ t: Float) -> P2 { P2(120 - cosf(t * .pi) * 4.4, level + 0.2 + sinf(t * .pi) * 5) }
        func road(_ x: Float) -> Float { 4 + 0.5 * cosf((x - 120) / 9 * .pi / 2) }
        func lean(_ x: Float) -> Float { 128 + powf(abs(x - 120) / 11, 2) * 3.4 * (x > 120 ? 1 : -1) }
        for s in [-1, 1] as [Float] {
            let off = s * 1.5
            func face(_ p: P3, _ q: P3, _ r: P3, _ u: P3) { if s > 0 { b.quad(p, q, r, u, clay, Skin(.brick), uv: [P2(p.x, p.y), P2(q.x, q.y), P2(r.x, r.y), P2(u.x, u.y)]) } else { b.quad(q, p, u, r, clay, Skin(.brick), uv: [P2(q.x, q.y), P2(p.x, p.y), P2(u.x, u.y), P2(r.x, r.y)]) } }
            for k in 0..<n {
                let (p, q) = (rim(Float(k) / Float(n)), rim(Float(k + 1) / Float(n)))
                face(P3(p.x, p.y, lean(p.x) + off), P3(q.x, q.y, lean(q.x) + off), P3(q.x, road(q.x), lean(q.x) + off), P3(p.x, road(p.x), lean(p.x) + off))
            }
            for side in [-1, 1] as [Float] {
                for k in 0..<6 {
                    let (a, c) = (120 + side * (4.4 + Float(k) * 1.1), 120 + side * (5.5 + Float(k) * 1.1))
                    let (p, q) = (min(a, c), max(a, c))
                    face(P3(p, 0.1, lean(p) + off), P3(q, 0.1, lean(q) + off), P3(q, road(q) + 0.05, lean(q) + off), P3(p, road(p) + 0.05, lean(p) + off))
                }
            }
        }
        for k in 0..<n {
            let (p, q) = (rim(Float(k) / Float(n)), rim(Float(k + 1) / Float(n)))
            b.quad(P3(q.x, q.y, lean(q.x) + 1.5), P3(p.x, p.y, lean(p.x) + 1.5), P3(p.x, p.y, lean(p.x) - 1.5), P3(q.x, q.y, lean(q.x) - 1.5), clay * 0.75, Skin(.brick), uv: [P2(q.x, 3), P2(p.x, 3), P2(p.x, 0), P2(q.x, 0)])
        }
        for x in [109, 131] as [Float] { b.box(x, 0.1, lean(x), 0.7, road(x) + 0.2, 3.4, clay, Skin(.brick, 1, 1)) }
        let deck = (0...20).map { k -> P3 in let x = 109 + Float(k) * 1.1; return P3(x, road(x) + 0.06, lean(x)) }
        b.ribbon(deck, 3, 0, hex(0xB98A64), Skin(.brick))
        for off in [-1.4, 1.4] as [Float] {
            for k in stride(from: 0, to: 20, by: 2) { b.beam(deck[k] + P3(0, 0, off), deck[k] + P3(0, 0.8, off), 0.08, dark) }
            for k in 0..<20 { b.beam(deck[k] + P3(0, 0.75, off), deck[k + 1] + P3(0, 0.75, off), 0.06, dark) }
        }
        mass(Rect(109, 125, 131, 131), 2)
        light(120, 133, 10, P3(1, 0.66, 0.3) * 1)
        light(112, 125, 8, P3(1, 0.66, 0.3) * 0.8)
        light(128, 125, 8, P3(1, 0.66, 0.3) * 0.8)

        b.ribbon(City.curve([P2(98, 138), P2(106, 136), P2(110, 126), P2(108, 114)]).map { P3($0.x, 0.19, $0.y) }, 1.6, 0, sand, Skin(.paving))
        b.ribbon(City.curve([P2(149, 120), P2(138, 122), P2(131, 131), P2(134, 144)]).map { P3($0.x, 0.19, $0.y) }, 1.6, 0, sand, Skin(.paving))
        grove(r.grown(-2), 0.05, size: 1.3, bloom: 0.25) { x, z in (x < 105 || x > 135) && !(z > 124 && x < 135) && abs(x - 108) > 2 }
        plaza(Rect(98, 134, 112, 142), 14)
        plaza(Rect(130, 116, 148, 126), 14)
    }

    // MARK: Hill of the grapes, town hall and sports

    /// Rows of vines on wires, along x.
    private func vines(_ r: Rect, _ step: Float, height: (Float) -> Float = { _ in 0.16 }, grapes: Float = 0.5) {
        for z in stride(from: r.z0 + step / 2, to: r.z1, by: step) {
            let y = height(z)
            b.box(r.cx, y + 0.34, z, r.w, 0.36, 0.5, hex(random.pick([0x5E8A3F, 0x4F7A3A, 0x6B9145])), Skin(.leaf), top: hex(0x6F9A48), roof: Skin(.leaf), under: true)
            for x in stride(from: r.x0, through: r.x1, by: 3) { b.box(x, y, z, 0.1, 0.8, 0.1, hex(0x8A7458)) }
            for x in stride(from: r.x0 + 0.7, to: r.x1, by: 1.3) where random.chance(grapes) {
                let pale = random.chance(0.35)
                for side in [-0.27, 0.27] as [Float] { b.dome(x + random.range(-0.3, 0.3), y + 0.3, z + side, 0.13, 0.2, 0.13, hex(pale ? 0xC9D67A : 0x5A2A6E), Skin(.flower), n: 6, rows: 2) }
            }
        }
    }

    private func grapePark() {
        let r = Rect(-165, -61, -109, -8)
        pavement(r)
        // Slope of vines under the pavilions
        let (low, high) = (Rect(-164, -60, -110, -14), Rect(-162, -58, -112, -32))
        b.taper(low, high, 0.14, 4, Paint.grass, Skin(.grass), top: hex(0xB9B09F), roof: Skin(.paving))
        vines(Rect(-157, -30.5, -117, -17), 1.7, height: { z in mix(4, 0.14, (z + 32) / 18) }, grapes: 0.8)
        lettering("FESTA DA UVA", -137, 1.3, -15.6, size: 0.5, hex(0x6E3A8C))
        for (k, x) in [-151, -137, -123].enumerated() as EnumeratedSequence<[Float]> {
            b.box(x, 4, -46, 13, 2.6, 17, hex(0x46545A), Skin(.curtain, 1.2, 2.6, seed: UInt8(131 + k)))
            b.at(x, 6.6, -46, yaw: .pi / 2) { b.vault(0, 0, 0, 19, 3, 13.8, hex(0xEEF0EE), Skin(.shed), ends: hex(0x46545A), end: Skin(.glassroof)) }
            for z in [-55, -37] as [Float] { for s in [-6.6, 6.6] as [Float] { b.beam(P3(x + s, 4, z), P3(x + s, 6.7, z), 0.4, white) } }
        }
        mass(Rect(-158, -55, -116, -37), 9)
        // Pergola by the street, and a bunch of grapes as tall as a house
        for x in stride(from: Float(-163), through: -146, by: 2.4) { b.box(x, 0.14, -10.4, 0.3, 2.4, 0.3, hex(0xC9C1B2)); b.box(x, 2.5, -10.4, 0.24, 0.3, 3.4, hex(0xD8D2C4), under: true) }
        for (row, count) in [4, 5, 4, 3, 2, 1].enumerated() {
            for i in 0..<count {
                let a = Float(i) / Float(count) * tau + Float(row)
                let spread = count > 1 ? Float(count) * 0.24 : 0
                let c = P3(-124 + cosf(a) * spread, 5.4 - Float(row) * 0.86, -10.6 + sinf(a) * spread)
                for flip in [1, -1] as [Float] { b.dome(c.x, c.y, c.z, 0.62, 0.62 * flip, 0.62, hex(0x6E3A8C), n: 10, rows: 4) }
            }
        }
        b.beam(P3(-124, 5.8, -10.6), P3(-123.7, 7.2, -10.6), 0.2, hex(0x6A5140))
        for s in [-1, 1] as [Float] { b.quad(P3(-124, 6.4, -10.6), P3(-124 + s * 1.7, 6.9, -9.9), P3(-124 + s * 2.1, 6.3, -10.6), P3(-124 + s * 1.4, 6, -11.3), hex(0x5E8A3F)); b.quad(P3(-124 + s * 1.4, 6, -11.3), P3(-124 + s * 2.1, 6.3, -10.6), P3(-124 + s * 1.7, 6.9, -9.9), P3(-124, 6.4, -10.6), hex(0x4F7A3A)) }
        for x in stride(from: Float(-144), to: -128, by: 2.1) { add(.stall, Instance(x, 0.14, -10.6, tint: hex(random.pick([0x6E3A8C, 0xE8B04A, 0x3E8F5A, 0xEDE9DF])), scale: 0.85)) }
        for (x, z) in [(-163, -16), (-111, -16), (-163, -26), (-111, -27), (-163, -38), (-111, -40)] as [(Float, Float)] { tree(x, z, y: 0.14, size: 1.3) }
        plaza(Rect(-160, -35.8, -114, -33.4), 26, y: 4.02)
        plaza(Rect(-146, -13, -112, -9), 44)
        light(-137, -34, 15, P3(1, 0.85, 0.6) * 0.7)
        light(-124, -11, 9, P3(0.9, 0.6, 1) * 0.6)
        light(-138, -11, 9, P3(1, 0.8, 0.5) * 0.7)
    }

    private func townHall() {
        let r = Rect(34, -125, 87, -71)
        pavement(r)
        b.taper(r.grown(-1), Rect(40, -121, 82, -84), 0.14, 3.4, Paint.grass, Skin(.grass), top: hex(0xBDB5A6), roof: Skin(.paving))
        let (concrete, y) = (hex(0xC4B79E), Float(3.4))
        // Two blocks side by side and a glazed court between them
        for z in [-108.8, -97.4] as [Float] {
            b.box(61, y, z, 27, 9.6, 5, concrete, Skin(.concrete), front: Skin(.ribbon, 0.9, 1.2, seed: 141), top: hex(0xA39C8E))
            for k in 0...8 { b.box(61, y + Float(k) * 1.2 - 0.1, z, 27.2, 0.26, 5.5, concrete * 1.04, under: true) }
        }
        b.box(61, y, -103.1, 26, 9.4, 6.4, hex(0x56707A), Skin(.curtain, 0.9, 1.2, seed: 142), top: hex(0x9FB6BA), roof: Skin(.glassroof))
        for k in 0..<7 {
            let x = 50.6 + Float(k) * 3.45
            b.taper(Rect(x - 1.2, -104.6, x + 1.2, -101.6), Rect(x - 0.03, -103.13, x + 0.03, -103.07), y + 9.4, y + 11, hex(0x9FC0C6), Skin(.glassroof, 0.6, 0.8))
        }
        for x in [45.4, 76.6] as [Float] {
            b.box(x, y, -103.1, 4.2, 12, 17.4, concrete, Skin(.concrete), top: hex(0xA39C8E))
            // Half-moon windows
            for level in 0..<4 {
                for (z, face) in [(-94.38, Float(1))] as [(Float, Float)] {
                    let cy = y + 1.9 + Float(level) * 2.4
                    for k in 0..<10 {
                        let (a, c) = (Float(k) / 10 * .pi, Float(k + 1) / 10 * .pi)
                        b.tri(P3(x, cy, z), P3(x + cosf(a) * 0.86, cy + sinf(a) * 0.86 * face, z), P3(x + cosf(c) * 0.86, cy + sinf(c) * 0.86, z), hex(0xD07A3A))
                        b.tri(P3(x, cy - 0.12, z), P3(x + cosf(c) * 0.86, cy - 0.12 - sinf(c) * 0.86, z), P3(x + cosf(a) * 0.86, cy - 0.12 - sinf(a) * 0.86, z), dark)
                    }
                }
            }
        }
        for level in 0..<4 { for z in [-109.6, -103.1, -96.6] as [Float] { b.box(78.72, y + 1.2 + Float(level) * 2.4, z, 0.06, 1.3, 1.6, dark) } }
        b.box(61, y, -94, 9, 1.9, 2.4, concrete * 1.05, Skin(.curtain, 1.1, 1.9, seed: 143), top: hex(0xA39C8E))
        mass(Rect(44, -112, 79, -94.5), 13)
        for k in 0..<7 { b.box(61, 0.14 + Float(k) * 0.46, -73.4 - Float(k) * 1.5, 7, 0.46, 1.6, hex(0xCFC8BA)) }
        for (k, x) in [51.6, 53.4, 55.2].enumerated() as EnumeratedSequence<[Float]> {
            b.beam(P3(x, y, -88), P3(x, y + 7, -88), 0.12, hex(0xD8D5CC))
            let c = [hex(0x2E8B57), hex(0x1F5FA8), hex(0xC8281E)][k]
            b.quad(P3(x, y + 5.6, -88), P3(x + 1.7, y + 5.6, -88), P3(x + 1.7, y + 6.9, -88), P3(x, y + 6.9, -88), c)
            b.quad(P3(x + 1.7, y + 5.6, -88.02), P3(x, y + 5.6, -88.02), P3(x, y + 6.9, -88.02), P3(x + 1.7, y + 6.9, -88.02), c)
        }
        for (x, z) in [(42, -87), (45, -90), (79, -87), (76, -89), (42, -117), (80, -117), (70, -87)] as [(Float, Float)] { tree(x, z, y: y, size: 1.2, bloom: 0.2) }
        for x in stride(from: Float(37), to: 86, by: 5) where abs(x - 61) > 6 { tree(x, -73.6, size: 1.3, bloom: 0.2) }
        plaza(Rect(48, -92, 74, -86), 26, y: y + 0.02)
        light(61, -90, 13, P3(1, 0.82, 0.55) * 0.8)
        light(61, -74, 9, P3(1, 0.8, 0.5) * 0.6)
    }

    private func garden() {
        let r = Rect(-35, -125, 22, -71)
        pavement(r)
        b.slab(r.grown(-0.9), 0.17, Paint.grass, Skin(.grass))
        func shore(_ grow: Float) -> [P2] {
            (0..<48).map { i in
                let a = -Float(i) / 48 * tau
                let k = 1 + 0.16 * sinf(a * 2 + 1) + 0.09 * sinf(a * 5)
                return P2(-8 + cosf(a) * (15 * k + grow), -92 + sinf(a) * (8.6 * k + grow))
            }
        }
        b.cap(shore(1), 0.18, hex(0xC9BC97), Skin(.paving))
        b.cap(shore(0), 0.2, hex(0x4B7A66), Skin(.water))
        for (x, z) in [(-14, -88), (-11.4, -86.6), (-12.4, -90), (0.6, -94), (2.4, -92.6)] as [(Float, Float)] { b.dome(x, 0.1, z, random.range(0.7, 1.2), random.range(0.6, 0.9), 0.8, hex(0xB48A74), n: 9, rows: 3) }
        b.cylinder(-3, 0.2, -90, 0.12, 0.03, 2.4, white, Skin(.jet, 9, 9), n: 6)
        // Rocks with a waterfall
        for (x, z, w, h) in [(-24, -107, 6, 4.4), (-19, -110, 7, 5.6), (-13, -109, 6, 3.6)] as [(Float, Float, Float, Float)] { hill(x, z, w, w * 0.8, h, x, colors: [0x4F7A3A, 0x5E8A3F], rock: 0.15...0.75, stone: [0x7E766C, 0x8C8378], n: 14, rings: 5) }
        for k in 0..<5 { b.quad(P3(-20.6 + Float(k) * 0.7, 0.2, -101.8), P3(-20 + Float(k) * 0.7, 0.2, -101.8), P3(-20 + Float(k) * 0.7, 4.2, -106), P3(-20.6 + Float(k) * 0.7, 4.2, -106), white, Skin(.jet, 9, 9)) }
        // Glasshouse
        b.at(11, 0.17, -112) {
            b.box(0, 0, 0, 15, 2.6, 8, hex(0xBFD6D8), Skin(.glassroof, 0.8, 1.3), top: white)
            b.vault(0, 2.6, 0, 15, 3, 8, hex(0xBFD6D8), Skin(.glassroof, 1, 1), ends: hex(0xBFD6D8), end: Skin(.glassroof))
            for x in stride(from: Float(-7.5), through: 7.5, by: 2.5) { b.beam(P3(x, 0, 4.05), P3(x, 2.7, 4.05), 0.12, white) }
        }
        mass(Rect(3.5, -116, 18.5, -108), 4)
        // Flower beds in rings
        for (k, tint) in [0xE23B2E, 0xF2C230, 0x8E6BB8, 0xEDE9DF].enumerated() {
            let radius = 1.4 + Float(k) * 1.1
            for i in 0..<Int(radius * 7) {
                let a = Float(i) / Float(Int(radius * 7)) * tau
                b.dome(12 + cosf(a) * radius, 0.18, -83 + sinf(a) * radius, 0.4, 0.42, 0.4, hex(tint), Skin(.flower), n: 6, rows: 2)
            }
        }
        let paths = [[P2(-34, -78), P2(-20, -78), P2(-4, -79), P2(4, -82)], [P2(20, -90), P2(11, -93), P2(10, -104), P2(-2, -106), P2(-10, -103)], [P2(-30, -124), P2(-31, -100), P2(-28, -84), P2(-20, -78)], [P2(17, -72), P2(18, -84), P2(11, -93)]]
        for path in paths {
            let line = City.curve(path)
            b.ribbon(line.map { P3($0.x, 0.185, $0.y) }, 1.7, 0, sand, Skin(.paving))
            for k in stride(from: 0, to: line.count - 3, by: 3) { walks.append((P3(line[k].x, 0.19, line[k].y), P3(line[k + 3].x, 0.19, line[k + 3].y))) }
        }
        for (x, z) in [(-27, -82), (-23.6, -81), (-31, -90), (-25, -98), (7.6, -98), (9, -89), (-14, -80.6), (-9, -80.4), (4.6, -84.6)] as [(Float, Float)] { palm(x, z, size: 1.7) }
        grove(Rect(-33, -123, 20, -73), 0.045, size: 1.4, bloom: 0.2) { x, z in
            simd_length((P2(x, z) - P2(-8, -92)) / P2(20, 13)) > 1 && !Rect(2, -118, 20, -106).contains(x, z) && simd_distance(P2(x, z), P2(12, -83)) > 6 && !Rect(-29, -114, -8, -100).contains(x, z)
        }
        plaza(Rect(-30, -80, 4, -77), 26)
        light(-8, -80, 12, P3(1, 0.82, 0.55) * 0.6)
        light(11, -106, 10, P3(0.8, 1, 0.85) * 0.6)
    }

    private func sesc() {
        let r = Rect(-99, -125, -45, -71)
        pavement(r)
        b.slab(r.grown(-1), 0.17, Paint.grass, Skin(.grass))
        // Glazed drum on a long base
        b.box(-73, 0.17, -108, 44, 3.6, 18, hex(0xD8D2C6), Skin(.ribbon, 1.2, 1.8, seed: 151), top: hex(0xB9B4A8))
        let c = P2(-80, -104)
        let drum = City.oval(c, 13.4, 10.6, square: 1)
        b.prism(drum, 0.17, 9.4, hex(0x4C7480), Skin(.curtain, 1.1, 1.55, seed: 152), top: hex(0xD8D5CC), rounded: true)
        for y in [3.2, 6.3, 9.4] as [Float] { b.prism(City.oval(c, 14, 11.2, square: 1), y, y + 0.32, white, rounded: true) }
        for k in 0..<36 { let a = Float(k) / 36 * tau; b.box(c.x + cosf(a) * 13.9, 3.5, c.y + sinf(a) * 11.1, 0.22, 5.9, 0.22, hex(0xD9682B)) }
        b.box(-58, 3.77, -108, 14, 5, 14, hex(0xE2632B), Skin(.concrete), front: Skin(.brise, 1, 0.8, seed: 153), top: hex(0xB9B4A8))
        for k in 0..<4 { b.box(-63 + Float(k) * 3.4, 8.77, -108, 2.2, 0.6, 10, hex(0x35505A), Skin(.glassroof, 0.8, 0.6)) }
        mass(Rect(-94, -115, -51, -95), 9)
        // Pools and court
        let blue = hex(0x45B4CE)
        b.slab(Rect(-96, -90, -66, -75), 0.2, hex(0xDDD6C6), Skin(.paving))
        b.slab(Rect(-94, -88, -76, -80), 0.23, blue, Skin(.pool))
        b.cap(City.oval(P2(-70.6, -83), 3.4, 4.6, square: 1, n: 28), 0.23, blue, Skin(.pool))
        for z in [-85.4, -82.8] as [Float] { b.slab(Rect(-94, z - 0.05, -76, z + 0.05), 0.25, hex(0x1F6FB5)) }
        for x in stride(from: Float(-95), to: -67, by: 2.2) { add(.parasol, Instance(x, 0.2, -77.4, yaw: random.range(0, tau), tint: hex(random.pick([0xE2632B, 0xEDE9DF, 0xF2C230])))) }
        b.slab(Rect(-62, -90, -48, -75), 0.2, hex(0x2F6F9E))
        b.slab(Rect(-61, -89, -49, -76), 0.21, hex(0xC65A3A))
        for (x0, z0, x1, z1) in [(-61, -82.6, -49, -82.4), (-61, -89, -60.8, -76), (-49.2, -89, -49, -76), (-61, -89, -49, -88.8), (-61, -76.2, -49, -76)] as [(Float, Float, Float, Float)] { b.slab(Rect(x0, z0, x1, z1), 0.22, white) }
        lettering("SESC", -56, 5, -100.7, size: 0.4, white, Skin(.neon))
        for x in stride(from: Float(-97), to: -46, by: 5) { tree(x, -73, size: 1.1, bloom: 0.2); tree(x, -122, size: 1.4) }
        plaza(Rect(-96, -93.6, -48, -91), 40)
        plaza(Rect(-95, -79, -67, -76), 20, still: true)
        light(-80, -92, 14, P3(1, 0.85, 0.6) * 0.8)
        light(-85, -84, 9, P3(0.5, 0.9, 1) * 0.8)
        light(-55, -83, 8, P3(1, 0.95, 0.85) * 0.7)
    }

    private func bolao() {
        let r = Rect(97, -125, 150, -71)
        pavement(r)
        let (concrete, c) = (hex(0xCFC8BA), P2(115, -104))
        // Ribbed dome over a ring of windows
        b.cylinder(c.x, 0.14, c.y, 14.6, 14.6, 3.6, hex(0xE4DCC8), Skin(.arches, 1.9, 3.6, seed: 161), n: 48, top: concrete)
        b.cylinder(c.x, 3.74, c.y, 15.3, 15.3, 0.5, white, n: 48)
        b.dome(c.x, 4.2, c.y, 14.2, 7.2, 14.2, hex(0xD5D8D6), Skin(.concrete), n: 48, rows: 9)
        for k in 0..<24 {
            let a = Float(k) / 24 * tau
            let rib = (0...8).map { j -> P3 in let e = Float(j) / 8 * .pi / 2; return P3(c.x + cosf(a) * cosf(e) * 14.3, 4.2 + sinf(e) * 7.3, c.y + sinf(a) * cosf(e) * 14.3) }
            for j in 0..<8 { b.beam(rib[j], rib[j + 1], 0.24, white) }
            b.beam(P3(c.x + cosf(a) * 16.4, 0.14, c.y + sinf(a) * 16.4), P3(c.x + cosf(a) * 14.6, 4.4, c.y + sinf(a) * 14.6), 0.5, concrete)
        }
        b.cylinder(c.x, 11.2, c.y, 1.8, 1.6, 0.9, hex(0x4A5A60), Skin(.glassroof, 0.6, 0.9), n: 16, top: white)
        mass(Rect(103, -115, 127, -93), 8)
        // Athletics track, pool and tennis courts
        b.cap(City.oval(P2(125.5, -80.6), 21, 7.8, square: 0.8), 0.17, hex(0xB8553A))
        b.cap(City.oval(P2(125.5, -80.6), 17.4, 4.6, square: 0.8), 0.19, hex(0x4E9440), Skin(.pitch))
        for e in [18.6, 19.8] as [Float] { let ring = City.oval(P2(125.5, -80.6), e, e - 13.2, square: 0.8); for k in ring.indices { let (p, q) = (ring[k], ring[(k + 1) % ring.count]); b.beam(P3(p.x, 0.18, p.y), P3(q.x, 0.18, q.y), 0.07, white) } }
        b.slab(Rect(134, -121, 148, -96), 0.17, hex(0xDDD6C6), Skin(.paving))
        b.slab(Rect(136, -119, 146, -99), 0.2, hex(0x45B4CE), Skin(.pool))
        for x in stride(from: Float(138), to: 146, by: 2) { b.slab(Rect(x - 0.05, -119, x + 0.05, -99), 0.22, white) }
        for x in [99, 131.6] as [Float] { for z in stride(from: Float(-122), to: -90, by: 5) { tree(x, z, size: 1.2, bloom: 0.2) } }
        plaza(Rect(100, -91, 146, -88.8), 30)
        light(115, -90, 13, P3(1, 0.85, 0.6) * 0.8)
        light(126, -80, 14, P3(0.95, 1, 0.9) * 0.8)
        light(141, -108, 10, P3(0.5, 0.9, 1) * 0.8)
    }

    private func mosque() {
        let r = Rect(162, -125, 190, -96)
        pavement(r)
        let (wall, gold, green) = (hex(0xF3EFE3), hex(0xD9B24A), hex(0x4E8F6A))
        b.box(176, 0.14, -112, 15, 5.6, 15, wall, Skin(.arches, 1.9, 2.8, seed: 171), top: hex(0xD8D2C4))
        for y in [0.14, 5.5] as [Float] { b.box(176, y, -112, 15.5, 0.36, 15.5, green, under: true) }
        for k in 0..<8 { for (x, z) in [(168.9 + Float(k) * 2.03, -104.5), (183.5, -119.1 + Float(k) * 2.03)] as [(Float, Float)] { b.taper(Rect(x - 0.4, z - 0.12, x + 0.4, z + 0.12), Rect(x - 0.05, z - 0.05, x + 0.05, z + 0.05), 5.86, 6.7, wall) } }
        b.cylinder(176, 5.86, -112, 4.8, 4.8, 1.6, wall, Skin(.arches, 1.2, 1.6, seed: 172), n: 24)
        b.dome(176, 7.46, -112, 5, 4.8, 5, gold, n: 28, rows: 8)
        b.beam(P3(176, 12, -112), P3(176, 13.8, -112), 0.16, gold)
        b.cylinder(176, 13.8, -112, 0.3, 0.3, 0.3, gold, n: 8)
        // Two minarets of different heights
        for (x, z, h) in [(167, -103.6, 17), (185, -103.6, 11.5)] as [(Float, Float, Float)] {
            b.box(x, 0.14, z, 2.4, 3.4, 2.4, wall, Skin(.arches, 1.2, 3.4, seed: 173))
            b.cylinder(x, 3.54, z, 1, 0.86, h - 6, wall, n: 14)
            b.cylinder(x, h - 2.6, z, 1.5, 1.5, 0.4, green, n: 14)
            b.cylinder(x, h - 2.2, z, 0.8, 0.8, 1.6, wall, Skin(.arches, 0.8, 1.6, seed: 174), n: 14)
            b.dome(x, h - 0.6, z, 0.95, 1.6, 0.95, gold, n: 14, rows: 6)
            b.beam(P3(x, h + 0.9, z), P3(x, h + 2, z), 0.1, gold)
            light(x, z + 3, 6, P3(0.6, 1, 0.75) * 0.6)
        }
        b.box(176, 0.14, -103.9, 4.4, 4, 1.4, green, Skin(.arches, 4.4, 4, seed: 175), top: wall)
        mass(Rect(168.5, -119.5, 183.5, -104.5), 7)
        for x in stride(from: Float(164), to: 190, by: 4) { palm(x, -97.6, size: 1.3) }
        plaza(Rect(164, -102, 188, -98.4), 18)
        light(176, -101, 11, P3(1, 0.85, 0.55) * 0.8)
    }

    private func jaymeCintra() {
        let r = Rect(161.5, -61, 217, -8)
        pavement(r)
        b.slab(r.grown(-1), 0.17, Paint.grass, Skin(.grass))
        stadium(P2(189, -35), rows: 8, seats: [0xC8281E, 0xEDEBE2, 0x26282A], wall: hex(0xDDD8CC), Skin(.concrete))
        b.box(189, 0.14, -11.6, 26, 5, 4, hex(0xE8E4DA), Skin(.ribbon, 1.2, 1.6, seed: 181), top: hex(0x9B968C))
        lettering("PAULISTA F.C.", 189, 5.2, -10, size: 0.34, hex(0xC8281E))
        grove(r.grown(-2), 0.04, size: 1.2) { x, z in simd_length((P2(x, z) - P2(189, -35)) / P2(25, 20)) > 1.05 && z < -16 }
        plaza(Rect(165, -14, 214, -9), 34)
        light(189, -10, 11, P3(1, 0.85, 0.6) * 0.7)
    }

    // MARK: Avenida Nove de Julho

    /// The stream between the two ways, from one crossing avenue to the next.
    fileprivate static func mato(_ avenues: [Road]) -> [Rect] {
        cutInterval(-City.extent, City.extent, avenues.filter { !$0.alongX }.map { ($0.center - $0.half - 1.6, $0.center + $0.half + 1.6) }).map { Rect($0.0, -1.35, $0.1, 1.35) }
    }

    private func noveDeJulho() {
        let avenue = roads.filter { $0.half == 7 }
        let (green, stone, wood, level) = (hex(0x2E8B47), hex(0x8D8474), hex(0xA08058), Float(-1.2))
        func rail(_ p: P2, _ q: P2, _ y: Float) {
            let n = max(1, Int(simd_distance(p, q) / 1.6))
            for h in [0.42, 0.78] as [Float] { b.beam(P3(p.x, y + h, p.y), P3(q.x, y + h, q.y), h > 0.5 ? 0.12 : 0.05, green) }
            for k in 0...n { let c = mix(p, q, Float(k) / Float(n)); b.box(c.x, y, c.y, 0.11, 0.8, 0.11, green) }
        }
        func wall(_ p: P2, _ q: P2, _ out: P3) {
            let (a, c, k) = (P3(p.x, 0.16, p.y), P3(q.x, 0.16, q.y), P3(0, level - 0.16, 0))
            let long = simd_distance(p, q)
            b.quad(a + k, c + k, c, a, stone, Skin(.brick), uv: [P2(0, 0), P2(long, 0), P2(long, 1.36), P2(0, 1.36)], normals: Array(repeating: out, count: 4))
        }
        for reach in City.mato(town.avenues) {
            b.slab(reach, level, hex(0x5E6E58), Skin(.water))
            wall(P2(reach.x0, reach.z0), P2(reach.x1, reach.z0), P3(0, 0, 1))
            wall(P2(reach.x1, reach.z1), P2(reach.x0, reach.z1), P3(0, 0, -1))
            wall(P2(reach.x0, reach.z1), P2(reach.x0, reach.z0), P3(1, 0, 0))
            wall(P2(reach.x1, reach.z0), P2(reach.x1, reach.z1), P3(-1, 0, 0))
            for s in [-1, 1] as [Float] {
                b.box(reach.cx, 0, s * 1.83, reach.w, 0.16, 0.96, hex(0xB9B3A6), top: Paint.grass, roof: Skin(.grass))
                for (n, x) in stride(from: reach.x0 + 2, to: reach.x1 - 1, by: 3.4).enumerated() where (n % 2 == 0) == (s > 0) { palm(x + random.range(-0.4, 0.4), s * 1.95, y: 0.16, size: 1.25) }
            }
            for x in [reach.x0, reach.x1] { rail(P2(x, -1.35), P2(x, 1.35), 0.02) }
        }
        // Wooden decks over the water, with a crossing at each end
        for x in [-72, -12, 6, 60, 124] as [Float] {
            let (long, y) = (x == -72 || x == 60 ? Float(10) : 6, Float(0.3))
            b.box(x, y - 0.3, 0, long, 0.3, 4, wood * 0.8, top: wood, roof: Skin(.shed), under: true)
            for s in [-1, 1] as [Float] {
                rail(P2(x - long / 2 + 1.4, s * 1.95), P2(x + long / 2 - 1.4, s * 1.95), y)
                rail(P2(x + s * long / 2, -1.95), P2(x + s * long / 2, 1.95), y)
                for z in stride(from: Float(2.7), to: 5.8, by: 0.5) { b.slab(Rect(x + long / 2 - 1.2, s * z - 0.12, x + long / 2 - 0.4, s * z + 0.12), 0.02, hex(0xD8D6CF)) }
            }
            plaza(Rect(x - long / 2 + 0.5, -1.5, x + long / 2 - 0.5, 1.5), Int(long), still: true, y: y)
            light(x, 0, 6, P3(1, 0.8, 0.5) * 0.7)
        }
        // Cycle path on one side and a lawn on the other
        for road in avenue {
            b.slab(Rect(road.from, -6.94, road.to, -5.86), 0.025, hex(0xB4453A))
            for x in stride(from: road.from + 1, to: road.to - 1, by: 2.4) { b.slab(Rect(x, -6.44, x + 1, -6.36), 0.03, hex(0xE0B040)) }
            for part in cutInterval(road.from, road.to, crossings(road).map { ($0.0 - $0.1 - 1.6, $0.0 + $0.1 + 1.6) }) where part.1 - part.0 > 3 {
                b.box((part.0 + part.1) / 2, 0, 6.45, part.1 - part.0, 0.14, 1.1, hex(0xB9B3A6), top: Paint.grass, roof: Skin(.grass))
                for x in stride(from: part.0 + 2, to: part.1 - 1, by: 5) { tree(x, 6.5, size: 1, bloom: 0.35) }
            }
        }
    }

    private func jundiaiShopping() {
        let r = Rect(34, -61, 87, -8)
        pavement(r)
        b.slab(r.grown(-1), 0.17, hex(0xC9C1B0), Skin(.paving))
        let (cream, stone, glass, red) = (hex(0xE9E2D2), hex(0xC7B593), hex(0x4F7F92), hex(0xD8262E))
        // Shops around a gallery with a glass roof
        b.box(60, 0.17, -39, 44, 7.6, 34, cream, Skin(.concrete), top: hex(0xC9C5BA))
        for y in [2.6, 5.2, 7.5] as [Float] { b.box(60, y, -39, 44.3, 0.26, 34.3, stone, under: true) }
        b.vault(62, 7.77, -40, 34, 2.6, 7, glass, Skin(.glassroof, 1.1, 1.1), ends: glass, end: Skin(.glassroof, 1, 1))
        for x in stride(from: Float(45), to: 80, by: 3.4) { b.vault(x, 7.8, -40, 0.24, 2.75, 7.3, white, n: 14) }
        // Parking on the roof at the back
        b.box(60, 7.77, -51, 43, 0.5, 9.4, hex(0x8E8B84), top: hex(0x7E7C78), roof: Skin(.asphalt))
        for x in stride(from: Float(40.4), to: 80.4, by: 0.95) { for z in [-53.8, -48.4] as [Float] where random.chance(0.72) { add(.car, Instance(x, 8.27, z, yaw: .pi / 2, tint: hex(random.pick(Traffic.colors)))) } }
        // Anchors and the glazed entrance on the avenue
        b.box(45, 0.17, -21, 15, 9.4, 6, stone, Skin(.concrete), top: hex(0xB9AD94))
        b.box(76, 0.17, -21, 13, 8.6, 6, stone, Skin(.concrete), top: hex(0xB9AD94))
        for (x, w) in [(45, 13), (76, 11)] as [(Float, Float)] { b.box(x, 0.17, -17.9, w, 2.4, 0.3, hex(0x35505A), Skin(.shop, 1.3, 2.4, seed: 201)); b.box(x, 2.7, -17.4, w + 1, 0.24, 1.6, white, under: true) }
        b.box(41.6, 5, -17.9, 3.4, 3, 0.3, red, Skin(.led, 0.5, 0.5)); b.box(47.6, 5, -17.9, 5.6, 3, 0.3, hex(0x2C6FB0), Skin(.led, 0.5, 0.5)); b.box(76, 4.6, -17.9, 8, 3, 0.3, hex(0xF0B030), Skin(.led, 0.5, 0.5))
        let front = (0...14).map { k -> P2 in let t = Float(k) / 14; return P2(53 + t * 16, -18 + sinf(t * .pi) * 3) }
        b.prism([P2(53, -24)] + front + [P2(69, -24)], 0.17, 9, glass, Skin(.curtain, 1, 1.4, seed: 202), top: white)
        b.prism([P2(52.4, -24)] + front.map { $0 + P2(0, 0.9) } + [P2(69.6, -24)], 9, 9.7, white)
        b.prism([P2(53.5, -18)] + front.map { $0 + P2(0, 2.6) } + [P2(68.5, -18)], 3, 3.34, white)
        for x in [55.5, 61, 66.5] as [Float] { b.cylinder(x, 0.17, -13.6 - abs(x - 61) * 0.12, 0.18, 0.18, 2.9, white, n: 8) }
        lettering("JUNDIAÍSHOPPING", 61, 9.8, -16.2, size: 0.24, red, Skin(.neon))
        mass(Rect(38, -56, 82, -18), 8.6)
        // Christmas: a bow over the door and a tree full of lights
        b.at(61, 6.4, -14.2) {
            for s in [-1, 1] as [Float] {
                b.taper(Rect(s > 0 ? 0.2 : -2.4, -0.2, s > 0 ? 2.4 : -0.2, 0.2), Rect(s > 0 ? 0.2 : -2.4, -0.2, s > 0 ? 2.4 : -0.2, 0.2), -0.7, 0.9, red, faces: Array(repeating: Skin(.neon), count: 4), top: red)
                b.beam(P3(s * 0.2, -0.2, 0), P3(s * 1.5, -2.3, 0), 0.4, red, Skin(.neon))
            }
            b.box(0, -0.5, 0.1, 0.8, 1.1, 0.6, hex(0xF2C230), Skin(.neon))
        }
        b.cylinder(49, 0.17, -12.6, 0.2, 0.2, 0.8, hex(0x5A3A26), n: 8)
        for (y, q) in [(0.8, 1.9), (2.1, 1.5), (3.3, 1.05)] as [(Float, Float)] { b.cylinder(49, y, -12.6, q, 0.1, 2, hex(0x2A6A3C), n: 12) }
        for k in 0..<34 { let (t, a) = (Float(k) / 34, Float(k) * 2.4); b.box(49 + cosf(a) * 1.75 * (1 - t), 1 + t * 3.9, -12.6 + sinf(a) * 1.75 * (1 - t), 0.2, 0.2, 0.2, hex([0xF2C230, 0xE23B2E, 0xEDE9DF][k % 3]), Skin(.neon)) }
        b.box(49, 5.2, -12.6, 0.46, 0.46, 0.46, hex(0xF8D860), Skin(.neon))
        // Gardens along the avenue
        for (x0, x1) in [(35, 45), (70, 86)] as [(Float, Float)] {
            b.slab(Rect(x0, -15, x1, -9.4), 0.2, Paint.grass, Skin(.grass))
            for x in stride(from: x0 + 1, to: x1, by: 3) { palm(x, -11.2, y: 0.2, size: 1.4) }
        }
        for z in stride(from: Float(-58), to: -20, by: 4) { tree(35.6, z, size: 1.1); tree(85.4, z, size: 1.1) }
        plaza(Rect(46, -15.6, 72, -9), 54)
        light(61, -12, 13, P3(1, 0.9, 0.72) * 0.9)
        light(45, -15, 8, P3(1, 0.85, 0.6) * 0.8)
        light(76, -15, 8, P3(1, 0.85, 0.6) * 0.8)
    }

    // MARK: Outskirts

    private func maxiShopping() {
        let r = Rect(-35, 191, 22, 235)
        pavement(r)
        let (graphite, bronze, orange, ice) = (hex(0x565B62), hex(0x8E8071), hex(0xF26A21), hex(0xDDF4F4))
        b.slab(r.grown(-1), 0.17, hex(0x84827C), Skin(.asphalt))
        b.box(-7, 0.17, 206, 50, 6.4, 24, hex(0xCFC9BC), Skin(.concrete), top: hex(0xBDB8AC))
        b.box(-7, 5.4, 206, 50.3, 1.3, 24.3, graphite, under: true)
        for k in 0..<5 { b.box(-24 + Float(k) * 8.4, 6.7, 203, 4.6, 0.9, 12, hex(0x4F7F92), Skin(.glassroof, 0.9, 0.9)) }
        for _ in 0..<9 { b.box(random.range(-29, 14), 6.7, random.range(212, 215), 1.6, 0.9, 1.4, hex(0xA9A59A)) }
        // Entrance: a dark frame, a bronze panel with the name and tall glass between white fins
        b.box(-9, 0.17, 219.6, 27, 9.2, 4.4, graphite, top: graphite * 0.85)
        b.box(-15.2, 0.6, 221.9, 12, 8, 0.3, bronze)
        b.box(-1.6, 0.4, 221.9, 11, 7.6, 0.24, hex(0x3E5F70), Skin(.curtain, 1, 1.5, seed: 211))
        for x in stride(from: Float(-6.6), to: 3.8, by: 0.92) { b.box(x, 0.3, 222.2, 0.13, 4.6, 0.3, white) }
        b.box(-9, 9, 222.2, 27.6, 0.5, 1.6, graphite, under: true)
        b.box(-9, 8.86, 222.9, 27, 0.14, 0.14, hex(0xF4F6FF), Skin(.neon))
        b.box(-8.4, 0.4, 222.2, 0.14, 8.4, 0.14, hex(0xF4F6FF), Skin(.neon))
        lettering("MAXI", -15.4, 4, 222.3, size: 0.4, ice, Skin(.neon))
        lettering("JUNDIAÍ", -15.2, 1.4, 222.3, size: 0.24, orange, Skin(.neon))
        b.at(-11.4, 7.5, 222.4) { for k in 0..<4 { let a = Float(k) * .pi / 2; b.tri(P3(0, 0, 0), P3(cosf(a) * 0.9, sinf(a) * 0.9, 0), P3(cosf(a + .pi / 2) * 0.9, sinf(a + .pi / 2) * 0.9, 0), orange, Skin(.neon)) } }
        for (x, w, c) in [(-27.4, 8, 0xC8281E), (9, 7, 0x2C6FB0), (15.6, 4.4, 0xE8B02E)] as [(Float, Float, Int)] {
            b.box(x, 0.17, 218.1, w, 2.4, 0.3, hex(0x35505A), Skin(.shop, 1.3, 2.4, seed: 212))
            b.box(x, 3, 218.1, w * 0.7, 1.5, 0.3, hex(c), Skin(.led, 0.5, 0.5))
        }
        b.box(18.2, 1.2, 206, 0.4, 5.4, 9, bronze)
        lettering("MAXI", 18.6, 2.6, 206, size: 0.3, ice, Skin(.neon), yaw: .pi / 2)
        mass(Rect(-32, 194, 18, 221), 7.5)
        // Car park with a sign on a post
        for z in [225.6, 230.6] as [Float] {
            for x in stride(from: Float(-32.6), to: 20, by: 1.05) where abs(x + 6) > 3 {
                b.slab(Rect(x - 0.54, z - 0.9, x - 0.48, z + 0.9), 0.19, white)
                if random.chance(0.74) { add(.car, Instance(x, 0.19, z, yaw: .pi / 2, tint: hex(random.pick(Traffic.colors)))) }
            }
        }
        for x in stride(from: Float(-32), to: 21, by: 5.2) { tree(x, 228.1, size: 0.9, bloom: 0.1); tree(x, 233.4, size: 0.9) }
        b.box(19.6, 0.17, 232.6, 1.4, 8.4, 0.5, graphite)
        b.box(19.6, 6.2, 232.9, 1.3, 2, 0.2, orange, Skin(.neon))
        plaza(Rect(-20, 222.8, 4, 224.6), 34)
        plaza(Rect(-10, 225, -2, 233), 10)
        light(-9, 225, 13, P3(0.95, 0.95, 1) * 0.9)
        light(-26, 222, 8, P3(1, 0.8, 0.55) * 0.7)
        light(12, 222, 8, P3(1, 0.8, 0.55) * 0.7)
    }

    private func reservoir() {
        let r = Rect(34, 191, 151, 235)
        pavement(r)
        b.slab(r.grown(-0.9), 0.17, Paint.grass, Skin(.grass))
        func shore(_ grow: Float) -> [P2] {
            (0..<72).map { i in
                let a = -Float(i) / 72 * tau
                let k = 1 + 0.12 * sinf(a * 3 + 0.6) + 0.08 * sinf(a * 5 + 2)
                return P2(92 + cosf(a) * (43 * k + grow), 212 + sinf(a) * (12.5 * k + grow))
            }
        }
        b.cap(shore(1.2), 0.18, hex(0xD8C79C), Skin(.sand))
        b.cap(shore(0), 0.2, hex(0x3F7F92), Skin(.water))
        let track = shore(3.4)
        b.ribbon((track + [track[0]]).map { P3($0.x, 0.185, $0.y) }, 1.7, 0, hex(0xB2432F))
        for k in stride(from: 0, to: 72, by: 4) {
            let (p, q) = (track[k], track[(k + 4) % 72])
            walks.append((P3(p.x, 0.2, p.y), P3(q.x, 0.2, q.y)))
            add(.lamp, Instance(p.x, 0.16, p.y, scale: 0.9))
            light(p.x, p.y, 7, P3(1, 0.8, 0.5) * 0.55)
        }
        // Pier, boats and kiosks
        b.box(70, 0.2, 205, 1.6, 0.4, 9, hex(0xA08058), Skin(.shed), under: true)
        for k in 0..<4 { b.taper(Rect(72 + Float(k) * 2, 205, 74 + Float(k) * 2 - 0.6, 205.7), Rect(71.8 + Float(k) * 2, 204.9, 74.2 + Float(k) * 2 - 0.6, 205.8), 0.2, 0.5, hex(random.pick([0xE23B2E, 0xF2C230, 0x2F8FD0]))) }
        sailing([P2(60, 214), P2(84, 208), P2(116, 212), P2(122, 217), P2(96, 218), P2(66, 217)], 0.2, .sail, speed: 0.7, every: 34)
        for (x, z) in [(46, 196), (112, 194.6), (138, 230)] as [(Float, Float)] {
            b.cylinder(x, 0.17, z, 2, 2, 2, hex(0xC9A87C), Skin(.shop, 1.3, 2), n: 12)
            b.cylinder(x, 2.17, z, 3.2, 0.1, 1.7, hex(0xB08A54), Skin(.tile), n: 14)
        }
        for _ in 0..<12 { add(.kite, Instance(random.range(44, 140), random.range(8, 14), random.range(196, 230), tint: hex(random.pick([0xE23B2E, 0xF2C230, 0x2F8FD0, 0x3EA55A, 0xEDE9DF])), extra: P4(random.range(0, 9), 0, 0, 0))) }
        for _ in 0..<9 { add(.capybara, Instance(random.range(120, 134), 0.19, random.range(224, 228), yaw: random.range(0, tau), scale: random.range(0.8, 1.15))) }
        grove(r.grown(-2), 0.055, size: 1.4, bloom: 0.22) { x, z in simd_length((P2(x, z) - P2(92, 212)) / P2(53, 19)) > 1.05 }
        plaza(Rect(40, 194, 60, 200), 26)
        plaza(Rect(118, 224, 146, 232), 26)
    }

    private func vineyards() {
        for (r, home) in [(Rect(-165, 191, -45, 235), P2(-104, 198)), (Rect(161.5, 191, 217, 235), P2(204, 199))] {
            b.slab(r, 0.1, hex(0xA98A5C), Skin(.grass))
            b.box(r.cx, 0, r.cz, r.w, 0.12, r.d, hex(0x9A7F58), open: true)
            for part in r.grown(-1.5).minus(Rect(home.x - 13, home.y - 8, home.x + 13, home.y + 9)) {
                for piece in part.w > 60 ? [Rect(part.x0, part.z0, part.cx - 1.6, part.z1), Rect(part.cx + 1.6, part.z0, part.x1, part.z1)] : [part] where piece.short > 3 { vines(piece.grown(-0.6), 2.2, height: { _ in 0.12 }) }
            }
            // Farmhouse with a veranda, cellar and barrels
            let yard = Rect(home.x - 12, home.y - 7, home.x + 12, home.y + 8)
            b.slab(yard, 0.13, hex(0xB99A6C), Skin(.sand))
            b.box(home.x - 4, 0.13, home.y - 2, 9, 2.2, 6, hex(0xF0E6D2), Skin(.punched, 1.3, 2.2, seed: 191))
            b.gable(home.x - 4, 2.33, home.y - 2, 9.8, 1.8, 6.8, hex(0xA8654C), Skin(.tile), ends: hex(0xF0E6D2), hip: 1.4)
            b.box(home.x - 4, 2, home.y + 2.2, 9.4, 0.14, 2.6, hex(0x9A5744), Skin(.tile), roof: Skin(.tile), under: true)
            for k in 0..<4 { b.beam(P3(home.x - 8 + Float(k) * 2.7, 0.13, home.y + 3.2), P3(home.x - 8 + Float(k) * 2.7, 2, home.y + 3.2), 0.18, hex(0x5A7A9A)) }
            b.box(home.x + 6.4, 0.13, home.y - 2.6, 7, 2.4, 5, brick, Skin(.brick, 1, 1))
            b.gable(home.x + 6.4, 2.53, home.y - 2.6, 7.6, 1.5, 5.6, hex(0x9A5744), Skin(.tile), ends: brick)
            for k in 0..<4 { b.cylinder(home.x + 3.8 + Float(k) * 1.2, 0.13, home.y + 1.2, 0.42, 0.42, 0.9, hex(0x7A5532), n: 10, top: hex(0x9A7448)) }
            for q in [P2(-11, 6), P2(11, 6), P2(-11, -5), P2(1.6, -6)] { tree(home.x + q.x, home.y + q.y, size: 1.5, bloom: 0) }
            mass(Rect(home.x - 9, home.y - 5, home.x + 10, home.y + 1), 3)
            plaza(yard.grown(-2), 8)
            light(home.x, home.y + 3, 9, P3(1, 0.75, 0.42) * 0.7)
        }
    }

    private func motorways() {
        // Flyover across the Anhanguera
        let y: Float = 3.9
        for s in [-1, 1] as [Float] { b.box(156 + s * 2.75, 0, -132, 0.2, 0.2, 12, hex(0xBDB6AA)) }
        let path = [P3(156, 0.04, -165), P3(156, 0.6, -160), P3(156, y, -145), P3(156, y, -119), P3(156, 0.6, -104), P3(156, 0.04, -99)]
        drive(path, 5.4, traffic: 0.14, deck: 0.6, lamps: false)
        for z in [-141, -123] as [Float] { b.box(156, 0, z, 4, y - 0.6, 1, hex(0xA9A498), Skin(.concrete)) }
        for s in [-1, 1] as [Float] { for k in 0..<5 { b.beam(path[k] + P3(s * 2.7, 0.35, 0), path[k + 1] + P3(s * 2.7, 0.35, 0), 0.3, hex(0xBDB6AA)) } }
        // Signs over the lanes
        for (x, z) in [(-60, -132), (70, -132), (-120, -204), (110, -204)] as [(Float, Float)] {
            for s in [-1, 1] as [Float] { b.beam(P3(x, 0, z + s * 6.2), P3(x, 4.4, z + s * 6.2), 0.22, hex(0x8F9490)) }
            b.beam(P3(x, 4.4, z - 6.2), P3(x, 4.4, z + 6.2), 0.22, hex(0x8F9490))
            for s in [-1, 1] as [Float] { b.box(x, 3.6, z + s * 3, 0.16, 1.7, 4, hex(0x1F6B45), under: true); b.box(x + 0.1, 4.6, z + s * 3, 0.04, 0.24, 2.6, white); b.box(x + 0.1, 4, z + s * 3, 0.04, 0.24, 1.8, white) }
        }
    }

    private func japi() {
        b.slab(Rect(-420, -420, 420, -213), 0.04, hex(0x6C8A48), Skin(.grass))
        let deep = [0x41683A, 0x47703A, 0x3E6436]
        for (x, z, rx, rz, h, seed) in [
            (-262, -262, 60, 44, 20, 2), (-190, -270, 62, 50, 27, 5), (-112, -278, 66, 56, 33, 1), (-34, -272, 64, 52, 29, 8), (40, -282, 70, 60, 36, 3),
            (122, -274, 62, 54, 28, 6), (196, -268, 58, 48, 24, 4), (262, -262, 54, 42, 18, 9), (-76, -240, 40, 26, 13, 7), (82, -238, 42, 25, 14, 2.5), (166, -238, 34, 22, 10, 4.5), (-160, -238, 36, 24, 11, 6.5),
        ] as [(Float, Float, Float, Float, Float, Float)] { hill(x, z, rx, rz, h, seed, colors: deep, trees: Int(rx * rz / 14), n: 48, rings: 14) }
        for _ in 0..<420 { tree(random.range(-285, 285), random.range(-226, -214), y: 0, size: 1.4, bloom: 0.08) }
    }
}

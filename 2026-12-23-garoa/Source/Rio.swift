import Foundation
import simd

extension Town {
    fileprivate static let (ocean, atlantic, bay, inlet) = (Rect(-700, 152, 700, 700), Rect(160, -700, 700, 152), Rect(-700, -700, 160, -160), Rect(62, -160, 160, -72))
    /// Where the sand begins: Ipanema from west to east, Copacabana from south to north and Botafogo from east to west.
    fileprivate static let ipanema = City.curve([P2(-104, 166), P2(-50, 168.5), P2(20, 168), P2(90, 166), P2(136, 166)])
    fileprivate static let copacabana = City.curve([P2(181, 126), P2(175.5, 100), P2(171.5, 60), P2(170.5, 20), P2(172, -20), P2(176, -46), P2(182, -64)])
    fileprivate static let botafogo = City.curve([P2(97, -121), P2(95, -108), P2(89, -98), P2(80, -92.5), P2(71.6, -94), P2(66.6, -102), P2(65.6, -114)])
    fileprivate static let coast: [P2] = [
        [P2(-700, 176), P2(-236, 176), P2(-205, 171), P2(-186, 178), P2(-160, 180), P2(-134, 177), P2(-114, 170)], ipanema,
        [P2(146, 169), P2(150, 180), P2(160, 184), P2(170, 178), P2(171, 167), P2(177, 157), P2(189, 154), P2(197, 145), P2(195, 133), P2(187, 127)], copacabana,
        [P2(188, -70), P2(189, -82), P2(180, -92), P2(166, -91), P2(160, -84), P2(160, 152), P2(-700, 152)],
    ].flatMap { $0 }
    fileprivate static let urca: [P2] = [
        [P2(62, -72), P2(160, -72), P2(160, -84), P2(152, -88), P2(148, -94.6), P2(150, -101), P2(156.4, -105), P2(159, -114), P2(159, -128), P2(151, -140), P2(136, -143), P2(121, -136), P2(108, -128), P2(100, -125)], botafogo,
        [P2(67, -130), P2(70, -144), P2(70, -160), P2(62, -160)],
    ].flatMap { $0 }
    fileprivate static let runway = Rect(-14, -207, 54, -160)

    /// North is at the top: the ocean on the near sides, the bay on the far one and the Redeemer over the lagoon.
    static let rio = Town(
        "Rio de Janeiro", "cidade maravilhosa", latitude: -22.9, heading: 0,
        avenues: Road.avenues([(-128, 5), (-66, 4), (0, 7), (56, 4), (112, 4.5)])
            + Road.avenues([(-206, 4), (-148, 4), (-96, 4), (-46, 4), (4, 4), (56, 4), (104, 4.5), (142, 4)], alongX: false),
        landmarks: [
            Rect(-91, -96, -1, -8), Rect(-126, -121.5, -101, -72), Rect(-91, -121.5, -51, -97), Rect(-201, -121.5, -127, -72), Rect(-201, -61, -153, -8),
            Rect(-201, 8, -101, 152), Rect(-41, 9, -1, 51), Rect(-91, 61, -1, 106), Rect(-91, 118, -1, 151),
            Rect(9, 9, 98, 106), Rect(109.5, 61, 137, 106), Rect(147, -54, 160, -9), Rect(9, -61, 51, -8),
            Rect(9, -88, 51, -71), Rect(9, -121.5, 51, -90), Rect(-41, -121.5, -1, -97.5), Rect(-201, -160, -153, -134),
            Rect(-143, -160, -101, -134), Rect(-91, -160, -51, -134), Rect(-41, -160, -1, -134), Rect(9, -160, 51, -134),
        ],
        places: [
            Place(name: "Cristo Redentor", note: "Corcovado · 1931", x: -90, z: -102, zoom: 92),
            Place(name: "Pão de Açúcar", note: "Bondinho desde 1912", x: 108, z: -132, zoom: 84),
            Place(name: "Praia de Copacabana", note: "Calçadão de pedra portuguesa", x: 174, z: 34, zoom: 62),
            Place(name: "Copacabana Palace", note: "Inaugurado em 1923", x: 156, z: -32, zoom: 46),
            Place(name: "Forte de Copacabana", note: "Inaugurado em 1914", x: 184, z: 141, zoom: 42),
            Place(name: "Pedra do Arpoador", note: "Aplausos ao pôr do sol", x: 155, z: 172, zoom: 44),
            Place(name: "Praia de Ipanema", note: "Posto 9", x: 34, z: 168, zoom: 56),
            Place(name: "Morro Dois Irmãos", note: "Vidigal e Leblon", x: -146, z: 134, zoom: 92),
            Place(name: "Hipódromo da Gávea", note: "Jockey Club · 1926", x: -46, z: 134, zoom: 56),
            Place(name: "Lagoa Rodrigo de Freitas", note: "Uma volta de 7,5 km", x: 54, z: 58, zoom: 88),
            Place(name: "Jardim Botânico", note: "Fundado em 1808", x: -48, z: 82, zoom: 56),
            Place(name: "Parque Lage", note: "Escola de Artes Visuais", x: -22, z: 28, zoom: 42),
            Place(name: "Vista Chinesa", note: "Floresta da Tijuca · 1903", x: -131, z: 25, zoom: 50),
            Place(name: "Maracanã", note: "Inaugurado em 1950", x: -178, z: -36, zoom: 54),
            Place(name: "Sambódromo", note: "Oscar Niemeyer · 1984", x: -166, z: -86, zoom: 56),
            Place(name: "Central do Brasil", note: "Relógio de 1943", x: -170, z: -116, zoom: 50),
            Place(name: "Museu do Amanhã", note: "Santiago Calatrava · 2015", x: -122, z: -180, zoom: 58),
            Place(name: "Igreja da Candelária", note: "Inaugurada em 1898", x: -73, z: -150, zoom: 46),
            Place(name: "Ilha Fiscal", note: "O último baile do Império · 1889", x: -78, z: -191, zoom: 40),
            Place(name: "Praça XV", note: "Paço Imperial e barcas", x: -21, z: -148, zoom: 44),
            Place(name: "Theatro Municipal", note: "Inaugurado em 1909", x: 24, z: -106, zoom: 42),
            Place(name: "Catedral Metropolitana", note: "Edgar de Oliveira da Fonseca", x: -24, z: -112, zoom: 46),
            Place(name: "Arcos da Lapa", note: "Aqueduto da Carioca · 1750", x: 20, z: -82, zoom: 46),
            Place(name: "Escadaria Selarón", note: "Jorge Selarón · 1990", x: -12, z: -74, zoom: 34),
            Place(name: "Palácio do Catete", note: "Sede da República até 1960", x: 28, z: -34, zoom: 48),
            Place(name: "MAM", note: "Affonso Eduardo Reidy", x: 30, z: -148, zoom: 44),
            Place(name: "Santos Dumont", note: "Aeroporto de 1936", x: 20, z: -186, zoom: 58),
            Place(name: "Enseada de Botafogo", note: "Veleiros diante do Pão de Açúcar", x: 82, z: -112, zoom: 60),
        ],
        day: [
            .over(-6, -8, 236, 5.5, garoa: 0.15, hold: 6.5, drift: P3(-0.8, -0.8, -0.012)),
            .at("Pão de Açúcar", 6.4, hold: 6, drift: P3(0.6, 0, -0.012)),
            .at("Enseada de Botafogo", 7.2, drift: P3(0.6, 0.1, -0.012)),
            .at("Praça XV", 8, drift: P3(-0.4, -0.3, -0.01)),
            .at("Museu do Amanhã", 8.8, drift: P3(0, -0.6, -0.01)),
            .at("Theatro Municipal", 9.6, hold: 5, drift: P3(0.4, 0, -0.012)),
            .at("Escadaria Selarón", 10.4, hold: 5, drift: P3(-0.4, 0, -0.012)),
            .at("Cristo Redentor", 11.4, hold: 7, drift: P3(0.5, -0.4, -0.014)),
            .at("Jardim Botânico", 12.6, garoa: 0.7, drift: P3(0.8, 0, -0.012)),
            .at("Parque Lage", 13.6, garoa: 0.3, hold: 5, drift: P3(0.3, 0.2, -0.012)),
            .at("Lagoa Rodrigo de Freitas", 14.6, hold: 6, drift: P3(0.8, 0.3, -0.012)),
            .at("Praia de Copacabana", 15.6, hold: 6, drift: P3(0, -1.4, -0.006)),
            .at("Maracanã", 16.6, drift: P3(0.4, 0.3, -0.01)),
            .at("Praia de Ipanema", 17.4, hold: 5.6, drift: P3(-1.4, 0, -0.006)),
            .at("Pedra do Arpoador", 18.1, hold: 5.6, drift: P3(-0.4, 0.3, -0.012)),
            .at("Morro Dois Irmãos", 18.8, hold: 5.4, drift: P3(0.6, 0, -0.01)),
            .at("Arcos da Lapa", 20, drift: P3(-0.7, 0, -0.01)),
            .at("Sambódromo", 21.4, hold: 6.4, drift: P3(-1, 0, -0.01)),
            .at("Cristo Redentor", 23, garoa: 0.2, hold: 6, drift: P3(0.3, 0.2, -0.014)),
            .over(0, 0, 190, 26.4, garoa: 0.4, hold: 4.5, drift: P3(-0.8, -0.6, 0.012)),
        ],
        district: { x, z in
            if abs(x) > 208 { return .outskirts }
            if z < -61 { return .center }
            if x > 99 || z > 108 { return .shore }
            if z < 8 { return x > 60 ? .pompeia : .ipiranga }
            return .madalena
        },
        build: { $0.rio() }
    ) { town in
        town.open = [ocean, atlantic, bay, inlet]
        town.closed = [Rect(-300, 152, 300, 300), Rect(160, -300, 300, 300), Rect(-300, -300, 300, -160), Rect(62, -160, 160, -72), Rect(-300, 60, -201, 152)]
        town.clear = town.closed
        town.views = [
            (Rect(-91, -80, -10, -8), 12), (Rect(-201, -121.5, -127, -72), 1), (Rect(-201, -61, -153, -8), 5), (Rect(-41, 9, -1, 51), 4), (Rect(-91, 61, -1, 106), 4),
            (Rect(-91, 118, -1, 151), 4), (Rect(9, 9, 98, 106), 1.5), (Rect(147, -54, 160, -9), 3), (Rect(9, -61, 51, -8), 4), (Rect(66, -150, 100, -88), 2),
            (Rect(100, -124, 164, -84), 4), (Rect(109.5, 61, 137, 106), 4),
        ]
        town.busy = [Rect(-300, -9, 300, 9)]
        town.trains = [
            Line(z: -135.6, y: 0.15, way: 1, phase: 4, cars: 3, color: 0x2A9DA8, from: -198, to: 50), Line(z: -137.4, y: 0.15, way: -1, phase: 23, cars: 3, color: 0x2A9DA8, from: -198, to: 50),
            Line(z: -102.6, y: 0.15, way: 1, phase: 9, cars: 7, color: 0x1F6FB5, from: -290, to: -150, wrecked: true), Line(z: -104.6, y: 0.15, way: -1, phase: 33, cars: 7, color: 0x1F6FB5, from: -290, to: -150, wrecked: true),
        ]
        town.thermals = [P3(-128, 48, 138), P3(140, 52, -118)]
        town.channel = (192, -0.85)
        town.flights = [
            (true, 2, 17, 1), (true, -3, 22, -1), (true, -128, 24, 1), (true, -126, 28, -1), (true, 57, 24, -1), (true, 113, 19, 1), (true, 158, 17, -1),
            (false, 4, 22, 1), (false, 7, 27, -1), (false, 57, 24, 1), (false, 105, 20, -1), (false, 143, 23, 1), (false, 162, 18, -1), (false, -96, 24, 1), (false, -206, 21, -1),
        ]
        town.reach = Rect(-226, -214, 214, 214)
        town.sea = { x, z in
            guard ocean.contains(x, z) || atlantic.contains(x, z) || bay.contains(x, z) || inlet.contains(x, z) else { return false }
            return !City.inside(coast, x, z) && !City.inside(urca, x, z) && !runway.contains(x, z) && !Rect(-136, -207, -108, -160).contains(x, z)
        }
        town.water = [Rect(24, 28, 84, 88)]
        town.parks = [Rect(-91, -96, -1, -8), Rect(-126, -121.5, -101, -72), Rect(-300, 8, -101, 178), Rect(-91, 61, -1, 151), Rect(-41, 9, -1, 51), Rect(9, 9, 98, 106), Rect(104, -146, 166, -76), Rect(9, -160, 51, -134)]
    }
}

private let white = hex(0xF2EEE4)
private let stone = hex(0xD2C8B4)
private let concrete = hex(0xBDB5A8)
private let dark = hex(0x2C3438)
private let copper = hex(0x6FA08C)
private let gold = hex(0xDDB44A)
private let clay = 0xA8654C
private let sea = 0x2B7D90
private let level: Float = -0.9
private let forest = [0x3F6B38, 0x47763C, 0x3A6234, 0x4F7D40]
private let party = [0xE23B2E, 0xF2C230, 0x2F8FD0, 0x3EA55A, 0xD94F9A, 0xE2762B, 0x7A4FB0]

/// Mountain drawn from its profile: shares of its height at shares of its reach, with the summit leaning off the centre.
private struct Peak {
    var x, z, rx, rz, h, seed: Float
    var lean: P2
    var shape: [P2]

    init(_ x: Float, _ z: Float, _ rx: Float, _ rz: Float, _ h: Float, seed: Float, lean: P2 = P2(0, 0), _ shape: [P2]) {
        (self.x, self.z, self.rx, self.rz, self.h, self.seed, self.lean) = (x, z, rx, rz, h, seed, lean)
        self.shape = City.curve(shape, 5)
    }

    private func bump(_ a: Float) -> Float { 1 + 0.06 * sinf(a * 3 + seed) + 0.04 * sinf(a * 7 + seed * 2) }

    private func rise(_ a: Float, _ t: Float) -> Float {
        let s = clamp(t)
        var k = 1
        while k < shape.count - 1 && shape[k].x < s { k += 1 }
        let (p, q) = (shape[k - 1], shape[k])
        return h * mix(p.y, q.y, clamp((s - p.x) / max(1e-4, q.x - p.x))) * (1 - 0.1 * abs(sinf(a * 4 + seed)) * sinf(s * .pi))
    }

    func at(_ a: Float, _ t: Float) -> P3 { P3(x + lean.x * (1 - t) + cosf(a) * rx * t * bump(a), rise(a, t), z + lean.y * (1 - t) + sinf(a) * rz * t * bump(a)) }

    func normal(_ a: Float, _ t: Float) -> P3 {
        if t < 0.03 { return P3(0, 1, 0) }
        let n = simd_cross(at(a + 0.03, t) - at(a - 0.03, t), at(a, min(1, t + 0.03)) - at(a, t - 0.03))
        return simd_normalize(n.y < 0 ? -n : n)
    }

    /// Angle and share of the reach over a point of the ground.
    private func find(_ px: Float, _ pz: Float) -> (Float, Float)? {
        func off(_ t: Float) -> (Float, Float) {
            let d = P2((px - x - lean.x * (1 - t)) / rx, (pz - z - lean.y * (1 - t)) / rz)
            let a = atan2f(d.y, d.x)
            return (a, simd_length(d) / bump(a) - t)
        }
        if abs(px - x) > rx * 1.12 || abs(pz - z) > rz * 1.12 || off(1).1 >= 0 { return nil }
        var (low, high): (Float, Float) = (0, 1)
        for _ in 0..<11 { let t = (low + high) / 2; if off(t).1 > 0 { low = t } else { high = t } }
        return (off(high).0, high)
    }

    func y(_ px: Float, _ pz: Float) -> Float { find(px, pz).map { rise($0.0, $0.1) } ?? 0 }
    func normal(over px: Float, _ pz: Float) -> P3 { find(px, pz).map { normal($0.0, $0.1) } ?? P3(0, 1, 0) }
}

private let corcovado = Peak(-50, -48, 39.5, 37, 55, seed: 1.3, lean: P2(11, -4), [P2(0, 1), P2(0.13, 0.985), P2(0.23, 0.83), P2(0.37, 0.58), P2(0.56, 0.31), P2(0.78, 0.11), P2(1, 0)])
private let santa = Peak(-19, -81, 19, 15, 10, seed: 2.2, [P2(0, 1), P2(0.3, 0.92), P2(0.6, 0.62), P2(0.85, 0.2), P2(1, 0)])
private let sugarloaf = Peak(137, -121, 17.4, 16.6, 47, seed: 4, lean: P2(1.6, -1.6), [P2(0, 1), P2(0.18, 0.985), P2(0.4, 0.92), P2(0.6, 0.78), P2(0.77, 0.56), P2(0.9, 0.26), P2(1, 0)])
private let urcaHill = Peak(108, -110, 13.6, 12.6, 20, seed: 0.6, lean: P2(-1, 1), [P2(0, 1), P2(0.3, 0.97), P2(0.55, 0.85), P2(0.78, 0.53), P2(0.92, 0.2), P2(1, 0)])
private let elder = Peak(-147, 144, 31, 24, 50, seed: 3.1, lean: P2(9, -6), [P2(0, 1), P2(0.13, 0.97), P2(0.3, 0.86), P2(0.48, 0.65), P2(0.66, 0.38), P2(0.84, 0.13), P2(1, 0)])
private let younger = Peak(-121, 122, 19, 15, 31, seed: 5.2, lean: P2(5, -4), [P2(0, 1), P2(0.16, 0.97), P2(0.36, 0.86), P2(0.56, 0.6), P2(0.76, 0.26), P2(1, 0)])
private let hump: [P2] = [P2(0, 1), P2(0.2, 0.94), P2(0.45, 0.68), P2(0.7, 0.34), P2(0.88, 0.1), P2(1, 0)]
private let tijuca = [
    Peak(-168, 44, 33, 33, 27, seed: 1, hump), Peak(-120, 34, 18, 24, 14, seed: 2.5, hump), Peak(-160, 92, 38, 30, 24, seed: 6, hump), Peak(-114, 80, 12, 22, 9, seed: 3.6, hump),
]
private let cantagalo = Peak(123, 83, 13.4, 22, 18, seed: 2, hump)

extension City {
    fileprivate func rio() {
        waters()
        cristo()
        santaTeresa()
        arcos()
        metropolitana()
        municipal()
        candelaria()
        amanha()
        port()
        pracaXV()
        ilhaFiscal()
        santosDumont()
        mam()
        central()
        sapucai()
        maracana()
        providencia()
        oldTown()
        botafogo()
        bondinho()
        shores()
        palace()
        fort()
        arpoador()
        lagoa()
        botanical()
        parqueLage()
        jockey()
        catete()
        cantagaloHill()
        doisIrmaos()
        tijucaForest()
        horizon()
    }

    // MARK: Mountains

    /// Weathered granite with dark stains of water.
    private func granite(_ i: Int, _ j: Int, _ seed: Float) -> P3 {
        let (u, v) = (Float(i), Float(j))
        let broad = 0.5 + 0.3 * sinf(u * 0.37 + seed) * sinf(v * 0.55 + u * 0.11 + seed) + 0.2 * sinf(u * 0.13 + v * 0.31 + seed * 3)
        let stain = smooth(0.5, 0.95, sinf(u * 1.31 + seed * 5) * sinf(u * 0.47 + seed)) * smooth(-0.7, 0.4, sinf(v * 0.23 + u * 0.7))
        let ledge: Float = sinf(v * 1.9 + sinf(u * 0.21 + seed) * 2.6) > 0.86 ? 0.95 : 1
        return mix(hex(0x867A6B), hex(0xBBAE9C), clamp(broad)) * mix(1, 0.68, stain) * ledge * random.range(0.98, 1.02)
    }

    /// Bare granite where it is steep and forest elsewhere.
    private func mountain(_ p: Peak, n: Int = 72, rings: Int = 18, bare: Float = 0.6, crown: Float = 1.1) {
        for j in 0..<rings {
            for i in 0..<n {
                let k = [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)].map { (-Float($0.0 % n) / Float(n) * tau, Float($0.1) / Float(rings)) }
                let (q, normals) = (k.map { p.at($0.0, $0.1) }, k.map { p.normal($0.0, $0.1) })
                let steep = (normals[0].y + normals[1].y + normals[2].y + normals[3].y) / 4 + 0.07 * sinf(Float(i) * 0.9 + p.seed) * sinf(Float(j) * 1.1 + Float(i) * 0.3)
                let naked = steep < bare && q[3].y / p.h > 0.07 && q[3].y / p.h < crown
                let green = mix(hex(0x36602F), hex(0x4B7A3C), 0.5 + 0.5 * sinf(Float(i) * 0.5 + p.seed) * sinf(Float(j) * 0.9 + Float(i) * 0.17))
                b.quad(q[0], q[1], q[2], q[3], naked ? granite(i, j, p.seed) : green, Skin(naked ? .sand : .leaf), normals: normals)
            }
        }
    }

    private func ground(_ peaks: [Peak], _ x: Float, _ z: Float) -> Float { peaks.reduce(0) { max($0, $1.y(x, z)) } }

    /// Trees over the slopes that are not bare.
    private func canopy(_ peaks: [Peak], _ r: Rect, _ count: Int, bare: Float = 0.6, size: Float = 1.35, bloom: Float = 0.02, keep: (Float, Float, Float) -> Bool = { _, _, _ in true }) {
        for _ in 0..<count {
            let (x, z) = (random.range(r.x0, r.x1), random.range(r.z0, r.z1))
            guard let p = peaks.max(by: { $0.y(x, z) < $1.y(x, z) }) else { return }
            let y = p.y(x, z)
            if y > 0.3 && (p.normal(over: x, z).y > bare - 0.02 || random.chance(0.05)) && keep(x, y, z) { tree(x, z, y: y - 0.2, size: size, bloom: bloom) }
        }
    }

    /// Homes of brick and paint piled on a slope.
    private func hillside(_ peaks: [Peak], _ r: Rect, step: Float = 2.2, painted: Float = 0.35, below: Float, keep: (Float, Float) -> Bool = { _, _ in true }) {
        for z0 in stride(from: r.z0, to: r.z1, by: step) {
            for x0 in stride(from: r.x0, to: r.x1, by: step) {
                let (x, z) = (x0 + random.range(-0.35, 0.35), z0 + random.range(-0.35, 0.35))
                let base = ground(peaks, x, z)
                if base < 0.25 || base > below || random.chance(0.07) || !keep(x, z) { continue }
                let low = min(base, ground(peaks, x + 1, z + 1)) - 0.3
                var y = base
                var side = P2(random.range(1.6, 2.15), random.range(1.6, 2.15))
                for k in 0..<random.int(1, 3) {
                    let paint = random.chance(painted)
                    let color = hex(random.pick(paint ? Paint.houses + [0x3F9AC0, 0xE8743A, 0x5DB075] : Paint.bricks)) * random.range(0.9, 1.08)
                    let h = random.range(0.7, 0.85)
                    let foot = k == 0 ? low : y
                    b.box(x + random.range(-0.12, 0.12), foot, z + random.range(-0.12, 0.12), side.x, y + h - foot, side.y, color, Skin(paint ? .punched : .brickhome, 0.95, 0.8, seed: random.byte()), top: hex(0xA39D92))
                    y += h + 0.03
                    side *= random.range(0.84, 1)
                }
                let roof = random.unit()
                if roof < 0.45 {
                    b.cylinder(x + 0.3, y, z - 0.2, 0.33, 0.37, 0.42, hex(0x2F6FB5), n: 8, top: hex(0x3E80C6))
                } else if roof < 0.7 {
                    b.taper(Rect(x - side.x / 2, z - side.y / 2, x + side.x / 2, z + side.y / 2), Rect(x - side.x / 2, z - side.y / 2, x + side.x / 2, z - side.y / 2 + 0.02), y, y + 0.3, hex(random.pick(Paint.sheds)), Skin(.shed))
                }
                if random.chance(0.25) { light(x, z, 4.5, P3(1, 0.72, 0.4) * 0.7) }
            }
        }
    }

    /// Smooth surface over closed rings of points.
    private func skinned(_ rings: [[P3]], _ color: P3, _ skin: Skin = Skin()) {
        let (n, centers) = (rings[0].count, rings.map { $0.reduce(P3(0, 0, 0), +) / Float($0.count) })
        func normal(_ j: Int, _ i: Int) -> P3 {
            let along = rings[min(j + 1, rings.count - 1)][i] - rings[max(j - 1, 0)][i]
            let v = simd_cross(rings[j][(i + 1) % n] - rings[j][(i + n - 1) % n], along)
            if simd_length(v) < 1e-6 { return P3(0, 1, 0) }
            return simd_normalize(simd_dot(v, rings[j][i] - centers[j]) < 0 ? -v : v)
        }
        for j in 0..<(rings.count - 1) {
            for i in 0..<n {
                let k = [(j, i), (j, (i + 1) % n), (j + 1, (i + 1) % n), (j + 1, i)]
                var (q, normals) = (k.map { rings[$0.0][$0.1] }, k.map { normal($0.0, $0.1) })
                let out = q[0] + q[2] - centers[j] - centers[j + 1]
                if simd_dot(simd_cross(q[1] - q[0], q[2] - q[0]) + simd_cross(q[2] - q[0], q[3] - q[0]), out) < 0 { q.reverse(); normals.reverse() }
                b.quad(q[0], q[1], q[2], q[3], color, skin, normals: normals)
            }
        }
    }

    private func blob(_ c: P3, _ r: P3, _ color: P3, _ skin: Skin = Skin()) {
        for up in [1, -1] as [Float] { b.dome(c.x, c.y, c.z, r.x, r.y * up, r.z, color, skin, n: 16, rows: 5) }
    }

    /// Shape drawn in x and y, counter-clockwise from +z, with a thickness.
    private func plate(_ pts: [P2], _ z0: Float, _ z1: Float, _ color: P3, _ skin: Skin = Skin()) {
        for i in 1..<(pts.count - 1) {
            b.tri(P3(pts[0].x, pts[0].y, z1), P3(pts[i].x, pts[i].y, z1), P3(pts[i + 1].x, pts[i + 1].y, z1), color, skin)
            b.tri(P3(pts[0].x, pts[0].y, z0), P3(pts[i + 1].x, pts[i + 1].y, z0), P3(pts[i].x, pts[i].y, z0), color, skin)
        }
        for i in pts.indices {
            let (p, q) = (pts[i], pts[(i + 1) % pts.count])
            b.quad(P3(q.x, q.y, z1), P3(p.x, p.y, z1), P3(p.x, p.y, z0), P3(q.x, q.y, z0), color, skin)
        }
    }

    private func lawn(_ r: Rect, _ inset: Float = 0.9) {
        pavement(r)
        b.slab(r.grown(-inset), 0.17, Paint.grass, Skin(.grass))
    }

    // MARK: Corcovado

    private func cristo() {
        lawn(Rect(-91, -96, -1, -8))
        mountain(corcovado, n: 120, rings: 28, bare: 0.44, crown: 0.985)
        let summit: Float = 54.2
        // Cog railway from Cosme Velho
        let track = City.curve((0...12).map { k in let t = Float(k) / 12; return P2(mix(1.25, 3.4, t), mix(0.97, 0.1, powf(t, 0.85))) }, 5).map { corcovado.at($0.x, $0.y) + P3(0, 0.4, 0) }
        b.ribbon(track, 1.7, 0.6, hex(0xA08A6C), Skin(.sand), sides: hex(0x8A7A66))
        for s in [-0.34, 0.34] as [Float] {
            let rail = zip(City.beside(track.map { P2($0.x, $0.z) }, s), track).map { P3($0.x, $1.y + 0.07, $0.y) }
            for (p, q) in zip(rail, rail.dropFirst()) { b.beam(p, q, 0.08, hex(0x54483E)) }
        }
        let long = zip(track, track.dropFirst()).reduce(0) { $0 + simd_distance($1.0, $1.1) }
        routes.append(Route(points: (track + track.reversed()).map { $0 + P3(0, 0.06, 0) }, traffic: 1.02 / (2 * long), prop: .bus, speed: 2.2, colors: [0xC8281E]))
        canopy([corcovado], Rect(-91, -88, -8, -9), 2100, bare: 0.44, size: 1.3, bloom: 0.015) { x, y, z in y < 52.5 && simd_distance(P2(x, z), P2(-39, -52)) > 7 && !track.contains { simd_distance(P2($0.x, $0.z), P2(x, z)) < 1.9 } }
        grove(Rect(-90, -20, -2, -9), 0.1, size: 1.4, bloom: 0.05) { x, z in corcovado.y(x, z) < 0.2 && !track.contains { simd_distance(P2($0.x, $0.z), P2(x, z)) < 2 } }
        grove(Rect(-24, -64, -2, -20), 0.12, size: 1.4, bloom: 0.05) { x, z in corcovado.y(x, z) < 0.2 }
        grove(Rect(-90, -95, -40, -70), 0.08, size: 1.4, bloom: 0.03) { x, z in corcovado.y(x, z) < 0.2 }

        // Lookout with its parapet and stairs
        let (x, z) = (corcovado.x + corcovado.lean.x, corcovado.z + corcovado.lean.y)
        b.cylinder(x, summit - 7, z, 5.2, 5.7, 5.6, hex(0xA0927F), Skin(.brick, 1.6, 0.8), n: 28)
        b.cylinder(x, summit - 1.5, z, 6, 6, 1.7, hex(0xCFC6B6), Skin(.concrete), n: 28, top: hex(0xD8CFBF), roof: Skin(.paving))
        for k in 0..<28 { let (a, c) = (Float(k) / 28 * tau, Float(k + 1) / 28 * tau); b.beam(P3(x + cosf(a) * 5.9, summit + 0.75, z + sinf(a) * 5.9), P3(x + cosf(c) * 5.9, summit + 0.75, z + sinf(c) * 5.9), 0.22, white); b.box(x + cosf(a) * 5.9, summit + 0.2, z + sinf(a) * 5.9, 0.16, 0.6, 0.16, white) }
        for k in 0..<14 { let a = Float(k) / 14 * tau; b.box(x + cosf(a) * 5.9, summit + 0.86, z + sinf(a) * 5.9, 0.26, 0.26, 0.26, hex(0xFFE2A0), Skin(.neon)) }
        plaza(Rect(x - 4, z - 4, x + 4, z + 4), 44, still: true, y: summit + 0.22)

        let (soap, fold, flood) = (hex(0xF1EDE1), hex(0xD5CFBF), Skin(.flood))
        b.at(x, summit + 0.2, z, yaw: .pi / 4, scale: 1.6) {
            b.box(0, 0, 0, 3.7, 0.4, 3.6, hex(0x8D8478))
            b.taper(Rect(-1.6, -1.5, 1.6, 1.5), Rect(-1.35, -1.25, 1.35, 1.25), 0.4, 3.1, hex(0x9A9184), Skin(.concrete))
            b.box(0, 3.1, 0, 3.2, 0.3, 3, hex(0x8D8478), under: true)
            b.at(0, 3.4, 0) {
                // Robe in pleats, gathered at the waist
                let body = [P3(0, 1.72, 1.42), P3(0.6, 1.6, 1.3), P3(3, 1.42, 1.18), P3(5.6, 1.3, 1.08), P3(7, 1.34, 1.06), P3(8.6, 1.56, 1.04), P3(9.7, 1.62, 0.98), P3(10.4, 1.3, 0.84), P3(10.9, 0.62, 0.56), P3(11.3, 0.46, 0.46)]
                func girth(_ y: Float) -> P2 {
                    var k = 1
                    while k < body.count - 1 && body[k].x < y { k += 1 }
                    let t = clamp((y - body[k - 1].x) / (body[k].x - body[k - 1].x))
                    return P2(mix(body[k - 1].y, body[k].y, t), mix(body[k - 1].z, body[k].z, t))
                }
                func skin(_ a: Float, _ y: Float, _ out: Float = 0) -> P3 {
                    let (g, pleat) = (girth(y), 1 + 0.055 * smooth(8.6, 3, y) * sinf(a * 13 + y * 0.22) + out)
                    return P3(cosf(a) * g.x * pleat, y, sinf(a) * g.y * pleat)
                }
                skinned((0...24).map { j in (0..<72).map { skin(Float($0) / 72 * tau, Float(j) * 11.3 / 24) } }, soap, flood)
                // Mantle across the chest
                for band in 0..<4 {
                    let edge = (0...10).map { k -> (P3, P3) in
                        let t = Float(k) / 10
                        let (a, y) = (mix(0.5, 2.75, t), mix(9.7, 5.4, powf(t, 0.9)) - Float(band) * 0.42)
                        return (skin(a, y, 0.1 - Float(band) * 0.012), skin(a, y - 0.42, 0.045))
                    }
                    let cloth = band % 2 == 0 ? soap : hex(0xE3DDCE)
                    for (p, q) in zip(edge, edge.dropFirst()) { b.quad(p.0, p.1, q.1, q.0, cloth, flood); b.quad(q.0, q.1, p.1, p.0, cloth, flood) }
                }
                // Sleeves that fall from the open arms
                for s in [-1, 1] as [Float] {
                    let arm = City.curve([P2(0.3, 7.3), P2(1.2, 7.5), P2(2.4, 8), P2(3.8, 8.5), P2(5.2, 8.88), P2(6.3, 9.08)], 6)
                    let rings = arm.map { p -> [P3] in
                        let (t, top) = (p.x / 6.3, 10.72 - 0.078 * p.x)
                        let low = p.y + 0.09 * sinf(p.x * 5.4)
                        return (0..<28).map { k in
                            let a = Float(k) / 28 * tau
                            let droop = max(0, -cosf(a))
                            return P3(s * p.x, (top + low) / 2 + cosf(a) * (top - low) / 2, sinf(a) * mix(0.94, 0.54, t) * (1 + 0.16 * droop * sinf(p.x * 5.4)))
                        }
                    }
                    let cuff = rings[rings.count - 1]
                    let middle = cuff.reduce(P3(0, 0, 0), +) / 28
                    skinned(rings + [cuff.map { mix($0, middle, 0.3) }, cuff.map { mix($0, middle, 0.95) }], soap, flood)
                    blob(P3(s * 6.75, 9.72, 0), P3(0.6, 0.24, 0.3), soap, flood)
                    blob(P3(s * 7.4, 9.76, 0), P3(0.5, 0.32, 0.14), soap, flood)
                    b.beam(P3(s * 7.1, 9.9, 0.04), P3(s * 7.3, 10.3, 0.08), 0.14, soap, flood)
                }
                // Face, beard and long hair
                blob(P3(0, 12.08, 0.2), P3(0.52, 0.8, 0.58), soap, flood)
                blob(P3(0, 12.36, -0.12), P3(0.7, 0.78, 0.68), fold, flood)
                blob(P3(0, 11.5, -0.36), P3(0.68, 1, 0.42), fold, flood)
                for s in [-1, 1] as [Float] { blob(P3(s * 0.56, 11.72, 0.08), P3(0.23, 1, 0.36), fold, flood); blob(P3(s * 0.2, 12.2, 0.66), P3(0.11, 0.05, 0.08), hex(0xBDB6A7), flood) }
                blob(P3(0, 11.62, 0.36), P3(0.38, 0.44, 0.34), fold, flood)
                b.beam(P3(0, 12.34, 0.7), P3(0, 12.02, 0.78), 0.07, soap, flood, end: 0.13)
            }
        }
        light(x, z + 8, 14, P3(1, 0.95, 0.85))
        light(-20, -14, 10, P3(1, 0.8, 0.5) * 0.6)
        light(-70, -14, 10, P3(1, 0.8, 0.5) * 0.6)
    }

    // MARK: Lapa and Santa Teresa

    private func santaTeresa() {
        mountain(santa, n: 40, rings: 9, bare: 0.2)
        // Two hundred steps of tiles
        let tiles = [0xD8281E, 0xC8201A, 0xE23B2E, 0xF2C230, 0x2E9A57, 0x2F6FB5, 0xD8281E, 0xEFEAE0]
        let (z, run, rise): (Float, Float, Float) = (-71.5, 0.86, 0.42)
        for k in 0..<20 {
            let (x, y) = (-2.4 - Float(k) * run, Float(k + 1) * rise)
            b.box(x, 0, z, run, y, 4.6, hex(0xB23A2C), top: hex(0xC96A58))
            for m in 0..<9 {
                let zm = z - 2.3 + Float(m) * 4.6 / 9
                b.quad(P3(x + run / 2 + 0.02, y - rise, zm + 0.5), P3(x + run / 2 + 0.02, y - rise, zm), P3(x + run / 2 + 0.02, y, zm), P3(x + run / 2 + 0.02, y, zm + 0.5), hex(tiles[(k * 3 + m * (k % 3 + 1)) % tiles.count]))
            }
            for s in [-1, 1] as [Float] {
                b.box(x, 0, z + s * 2.6, run + 0.01, y + 0.75, 0.55, hex(k % 4 == 1 ? 0xE2A92B : 0xC8281E), top: hex(0xE8C24A))
                if k % 3 == 1 { b.dome(x, y + 0.75, z + s * 2.6, 0.34, 0.5, 0.34, hex(random.pick([0x4F8A3F, 0x5E9A48])), Skin(.leaf), n: 7, rows: 3) }
            }
            if k % 3 == 0 { add(.person, Instance(x, y, z + random.range(-1.8, 1.8), yaw: random.range(0, tau), tint: hex(random.pick(Life.clothes)), scale: 1.12)) }
        }
        for k in 0..<5 { light(-4 - Float(k) * 3.6, z, 6, P3(1, 0.72, 0.4) * 0.9) }
        // Houses beside the steps and up the hill
        let paints = [0xE8B04A, 0x7FB2A6, 0xD96F4E, 0xEDE7DB, 0x86A9C7, 0xE7C1B1, 0x9DB88A]
        for (k, x) in stride(from: Float(-4.6), through: -18, by: -4.4).enumerated() { townhouse(Rect(x - 2, -79.4, x + 2, -74.9), 2, hex(paints[k % paints.count]), y: santa.y(x, -76) - 0.3) }
        let homes = [P2(-15.6, -86.2), P2(-26.2, -84.6), P2(-26.2, -79.4), P2(-9.6, -93.4), P2(-35.4, -87), P2(-35.6, -80)]
        for (k, q) in homes.enumerated() { townhouse(Rect(q.x - 2, q.y - 1.8, q.x + 2, q.y + 1.8), 1 + k % 2, hex(paints[(k * 3 + 1) % paints.count]), y: max(0.1, santa.y(q.x, q.y) - 0.7)) }
        // Convent of Santa Teresa
        church(-20.5, -80.6, y: 9.2, width: 4.2, depth: 6.4, height: 3, towers: 1, hex(0xF6F2E7), domed: false)
        let tram = tramway().map { P2($0.x, $0.z) }
        canopy([santa], Rect(-38, -96, -2, -66), 130, bare: 0.2, size: 1.05, bloom: 0.2) { x, y, z in z < -75.4 && abs(x + 20.5) > 3.4 && !(homes + tram).contains { simd_distance($0, P2(x, z)) < 3.3 } }
        for x in stride(from: Float(-3.4), to: -11, by: -3.4) { palm(x, -67.6, y: 0.14, size: 1.1) }
        for k in 0..<16 { tree(-10.4 - Float(k) * 0.62, -67.6 + random.range(-0.6, 1.4), y: 0.1, size: random.range(0.8, 1.3) + Float(k) * 0.05, bloom: 0.25) }
    }

    /// Rails of the tram over the aqueduct and up the hill.
    private func tramway() -> [P3] {
        let climb = City.curve([P2(-3, -83), P2(-7, -83.6), P2(-10.5, -86.5), P2(-14, -90.5), P2(-21, -91.5), P2(-28, -89), P2(-31.6, -83), P2(-30.4, -76), P2(-26, -71), P2(-21.6, -66)])
        return (0...8).map { P3(50 - Float($0) * 6.5, 10.54, -83) } + climb.enumerated().map { k, p in P3(p.x, mix(10.54, max(0.4, santa.y(p.x, p.y) + 0.45), smooth(0, 10, Float(k))), p.y) }
    }

    /// Wall along x with a row of round arches between two heights.
    private func arcade(_ x0: Float, _ x1: Float, _ n: Int, _ z: Float, _ y0: Float, _ y1: Float, pier: Float, thick: Float, _ color: P3) {
        let step = (x1 - x0) / Float(n)
        let r = (step - pier) / 2
        let spring = y1 - 0.45 - r
        for k in 0...n { b.box(x0 + Float(k) * step, y0, z, pier, y1 - y0, thick, color) }
        for k in 0..<n {
            let c = x0 + (Float(k) + 0.5) * step
            for i in 0..<10 {
                let (a, e) = (.pi * (1 - Float(i) / 10), .pi * (1 - Float(i + 1) / 10))
                let (p, q) = (P2(c + cosf(a) * r, spring + sinf(a) * r), P2(c + cosf(e) * r, spring + sinf(e) * r))
                let (f, g) = (z + thick / 2, z - thick / 2)
                b.quad(P3(p.x, p.y, f), P3(q.x, q.y, f), P3(q.x, y1, f), P3(p.x, y1, f), color)
                b.quad(P3(q.x, q.y, g), P3(p.x, p.y, g), P3(p.x, y1, g), P3(q.x, y1, g), color)
                b.quad(P3(q.x, q.y, f), P3(p.x, p.y, f), P3(p.x, p.y, g), P3(q.x, q.y, g), color * 0.86)
            }
        }
    }

    private func arcos() {
        let r = Rect(9, -88, 51, -71)
        pavement(r)
        let (lime, z, y0, y1): (P3, Float, Float, Float) = (hex(0xF3EFE4), -83, 5, 10.2)
        arcade(-1.4, 9.8, 1, z, 0, 10.2, pier: 1.5, thick: 2.2, lime)
        arcade(9.8, 49.8, 10, z, 0.1, y0, pier: 1.15, thick: 2.4, lime)
        arcade(9.8, 49.8, 10, z, y0 + 0.35, y1, pier: 0.95, thick: 2, lime)
        b.box(29.8, y0, z, 40.6, 0.35, 2.7, lime * 0.94, under: true)
        b.box(24, y1, z, 52.4, 0.3, 2.9, lime * 0.94, under: true)
        for s in [-1.36, 1.36] as [Float] { b.box(24, y1 + 0.3, z + s, 52.4, 0.5, 0.16, lime) }
        for s in [-0.9, -0.26, 0.26, 0.9] as [Float] { b.box(24, y1 + 0.3, z + s, 52, 0.05, 0.08, hex(0x5B5550)) }
        mass(Rect(9.8, -84, 49.8, -82), 7)
        for x in stride(from: Float(12), to: 50, by: 6) { light(x, z + 3, 7, P3(1, 0.84, 0.55)) }
        // The yellow tram climbs on to Santa Teresa
        let path = tramway()
        b.ribbon(Array(path.dropFirst(8)), 2.3, 0.5, hex(0x9A9184), Skin(.paving), sides: hex(0xB9AF9E))
        for s in [-0.58, 0.58] as [Float] {
            let line = zip(City.beside(path.map { P2($0.x, $0.z) }, s), path).map { P3($0.x, $1.y + 0.03, $0.y) }
            routes.append(Route(points: s > 0 ? line : line.reversed(), traffic: 0.03, prop: .bus, speed: 1.7, colors: [0xF2B91E]))
        }

        b.slab(Rect(10, -80.6, 50, -71.6), 0.17, hex(0xD3CABA), Skin(.paving))
        for x in stride(from: Float(12), to: 50, by: 5.2) { palm(x, -73.2, size: 1.5) }
        for x in [15, 25, 35, 45] as [Float] { b.cylinder(x, 0.14, -77.4, 1.8, 1.8, 0.3, stone, n: 16, top: Paint.grass, roof: Skin(.grass)); tree(x, -77.4, y: 0.4, size: 1.1, bloom: 0.4) }
        for x in [19, 21.4, 23.8, 39, 41.4] as [Float] { add(.stall, Instance(x, 0.14, -75, tint: hex(random.pick(party)), scale: 0.9)) }
        plaza(Rect(10, -80, 50, -72), 56)
    }

    private func metropolitana() {
        let r = Rect(-41, -121.5, -1, -97.5)
        pavement(r)
        let (c, grey) = (P2(-28, -109.4), hex(0xB7AFA2))
        func radius(_ y: Float) -> Float { mix(11.4, 4.6, powf(y / 17.4, 0.86)) }
        for k in 0..<15 {
            let y = Float(k) * 1.16
            b.cylinder(c.x, 0.14 + y, c.y, radius(y), radius(y + 1.16) + 0.16, 1.16, grey * (k % 2 == 0 ? 1 : 0.95), Skin(.punched, 0.9, 1.16, seed: 71), n: 44, top: grey * 1.08)
        }
        b.cylinder(c.x, 17.5, c.y, 4.9, 4.9, 0.4, white, n: 40, top: hex(0xC9C2B4))
        // Stained glass from the floor to the cross of the roof
        let glass = [0x2FA05A, 0xE2A92B, 0xC8281E, 0x2F6FD0, 0xE2762B, 0x3EB0C0]
        for side in 0..<4 {
            let a = Float(side) * .pi / 2
            let (out, across) = (P3(cosf(a), 0, sinf(a)), P3(sinf(a), 0, -cosf(a)))
            func p(_ k: Int, _ s: Float) -> P3 { let y = Float(k) * 0.87; return P3(c.x, 0.2 + y, c.y) + out * (radius(y) + 0.22) + across * (s * mix(1.7, 1.1, Float(k) / 20)) }
            for k in 0..<20 {
                for m in 0..<3 {
                    let (l, h) = (Float(m) * 2 / 3 - 1, Float(m + 1) * 2 / 3 - 1)
                    b.quad(p(k, l), p(k, h), p(k + 1, h), p(k + 1, l), hex(glass[(k * 2 + m * 3 + side) % glass.count]), Skin(.lantern))
                }
            }
            b.box(c.x + out.x * 2.3, 17.9, c.y + out.z * 2.3, side % 2 == 0 ? 4.4 : 1.3, 0.1, side % 2 == 0 ? 1.3 : 4.4, hex(0xDDEBEE), Skin(.neon))
            b.box(c.x + out.x * 11.6, 0.14, c.y + out.z * 11.6, side % 2 == 0 ? 1.6 : 4.4, 2.2, side % 2 == 0 ? 4.4 : 1.6, white)
        }
        mass(Rect(c.x - 8, c.y - 8, c.x + 8, c.y + 8), 12)
        // Open bell tower
        for q in [P2(-0.6, -0.6), P2(0.6, -0.6), P2(0.6, 0.6), P2(-0.6, 0.6)] { b.box(-13.6 + q.x, 0.14, -101.6 + q.y, 0.3, 9, 0.3, concrete) }
        for y in [3, 6, 8.8] as [Float] { b.box(-13.6, y, -101.6, 1.7, 0.3, 1.7, concrete, under: true) }
        b.dome(-13.6, 6.5, -101.6, 0.5, 0.9, 0.5, hex(0x7A6A3E), n: 10, rows: 4)
        // Oil company in a cube with hanging gardens
        b.at(-8, 0.14, -113) {
            b.box(0, 0, 0, 7, 3, 7, dark, Skin(.curtain, 0.8, 1, seed: 72))
            for (k, cut) in [0, 1, 2, 0, 1].enumerated() {
                let y = 3 + Float(k) * 2.6
                b.box(0, y, 0, 11.6, 0.35, 11.6, concrete, under: true)
                if cut != 1 { b.box(-2.9, y + 0.35, 0, 5.4, 2.25, 11, hex(0x7A8488), Skin(.brise, 0.8, 0.75, seed: 73)) }
                if cut != 2 { b.box(2.9, y + 0.35, 0, 5.4, 2.25, 11, hex(0x7A8488), Skin(.brise, 0.8, 0.75, seed: 74)) }
                b.box(cut == 1 ? -2.9 : 2.9, y + 0.35, 4.9, 5, 0.8, 1.2, hex(0x5E8A3F), Skin(.leaf))
                b.box(4.9, y + 0.35, 0, 1.2, 0.8, 10, hex(0x5E8A3F), Skin(.leaf))
                for q in [P2(-5.2, 5.2), P2(5.2, 5.2), P2(5.2, -5.2)] { b.box(q.x, y, q.y, 0.7, 2.6, 0.7, concrete) }
            }
            b.box(0, 16, 0, 11.6, 0.5, 11.6, concrete, top: hex(0x9B968C), under: true)
        }
        mass(Rect(-13, -118, -3, -108), 15)
        for x in stride(from: Float(-39), to: -2, by: 4.6) { tree(x, -98.8, size: 1, bloom: 0.2) }
        plaza(Rect(-38, -100.6, -3, -98.2), 26)
        light(c.x, c.y + 13, 12, P3(1, 0.85, 0.6) * 0.8)
        light(-8, -105, 9, P3(1, 0.85, 0.6) * 0.7)
    }

    private func municipal() {
        let r = Rect(9, -121.5, 51, -90)
        pavement(r)
        b.slab(Rect(9.6, -97.4, 50.4, -90.4), 0.17, hex(0xE0D7C6), Skin(.paving))
        let (cream, trim) = (hex(0xE7DBC2), hex(0xF6F0E1))
        b.at(24, 0.14, -99.4) {
            b.box(0, 0, -9.4, 17, 7.4, 17, cream, Skin(.arches, 1.7, 3.7, seed: 51), top: hex(0x9DB3A6))
            for y in [3.5, 7.2] as [Float] { b.box(0, y, -9.4, 17.6, 0.35, 17.6, trim, under: true) }
            b.box(0, 7.5, -14, 12, 3.4, 9, cream * 0.96, Skin(.concrete))
            b.gable(0, 10.9, -14, 12.6, 2, 9.6, copper, Skin(.tile), ends: cream, hip: 3)
            // Loggia of columns over the stairs
            b.box(0, 0, 0, 10.6, 3.4, 2.4, cream, Skin(.arches, 2.1, 3.4, seed: 52))
            b.box(0, 3.4, 0.2, 11.2, 0.35, 2.8, trim, under: true)
            for k in 0..<6 { b.cylinder(-4.6 + Float(k) * 1.84, 3.75, 1.1, 0.3, 0.26, 3.4, hex(0xC98F72), n: 10); b.box(-4.6 + Float(k) * 1.84, 7.1, 1.1, 0.7, 0.2, 0.7, gold) }
            b.box(0, 7.25, 0.2, 11.2, 0.6, 2.8, trim, under: true)
            b.box(0, 7.85, -0.4, 10.4, 0.9, 1.6, cream)
            for k in 0..<5 { b.box(0, 0, 3.6 - Float(k) * 0.42, 8 + Float(4 - k) * 0.6, 0.16 * Float(k + 1), 0.44, trim * 0.94) }
            // Round pavilions with copper domes
            for s in [-1, 1] as [Float] {
                b.cylinder(s * 7, 0, -0.6, 2.5, 2.5, 7.4, cream, Skin(.arches, 1.3, 3.7, seed: 53), n: 18)
                b.cylinder(s * 7, 7.4, -0.6, 2.8, 2.8, 0.4, trim, n: 20)
                b.cylinder(s * 7, 7.8, -0.6, 2.1, 2.1, 1.4, cream, Skin(.arches, 0.9, 1.4, seed: 54), n: 18)
                b.dome(s * 7, 9.2, -0.6, 2.3, 2.5, 2.3, copper, n: 18, rows: 6)
                for k in 0..<9 { let a = Float(k) / 9 * tau; for j in 0..<4 { let (e, f) = (Float(j) / 4 * .pi / 2, Float(j + 1) / 4 * .pi / 2); b.beam(P3(s * 7 + cosf(a) * cosf(e) * 2.33, 9.2 + sinf(e) * 2.53, -0.6 + sinf(a) * cosf(e) * 2.33), P3(s * 7 + cosf(a) * cosf(f) * 2.33, 9.2 + sinf(f) * 2.53, -0.6 + sinf(a) * cosf(f) * 2.33), 0.13, gold) } }
                b.cylinder(s * 7, 11.6, -0.6, 0.34, 0.2, 0.8, gold, n: 8)
                b.dome(s * 7, 12.4, -0.6, 0.3, 0.4, 0.3, gold, n: 8, rows: 3)
            }
            // The golden eagle
            b.dome(0, 8.7, -5, 3.6, 3, 3.6, copper, n: 24, rows: 6)
            b.box(0, 11.5, -5, 1, 0.6, 1, trim)
            b.beam(P3(0, 12.1, -5.2), P3(0, 13.5, -4.8), 0.6, gold, Skin(.flood), end: 0.4)
            for s in [-1, 1] as [Float] { plate((s > 0 ? [P2(0.1, 12.5), P2(1.5, 13.2), P2(2.7, 14.8), P2(1.2, 14.1), P2(0.1, 13.4)] : [P2(-0.1, 13.4), P2(-1.2, 14.1), P2(-2.7, 14.8), P2(-1.5, 13.2), P2(-0.1, 12.5)]), -5.15, -4.9, gold, Skin(.flood)) }
        }
        mass(Rect(15, -116, 33, -99), 8)
        // Cinelândia: library, city hall and the bar on the corner
        b.box(42.4, 0.14, -101, 12, 5.6, 8, hex(0xEDE6D4), Skin(.arches, 1.5, 2.8, seed: 55), top: hex(0x9DB3A6))
        b.box(42.4, 5.74, -101, 12.5, 0.35, 8.5, trim, under: true)
        b.gable(42.4, 6.1, -97.2, 5, 1.4, 0.8, trim, ends: trim)
        for x in [37.4, 47.4] as [Float] { b.box(x, 6.1, -98.6, 1.8, 1.6, 1.8, hex(0xEDE6D4), Skin(.arches, 0.9, 1.6, seed: 56)); b.dome(x, 7.7, -98.6, 1.05, 1.5, 1.05, copper, n: 12, rows: 4) }
        for k in 0..<5 { b.cylinder(39.6 + Float(k) * 1.4, 0.14, -96.4, 0.24, 0.22, 5.4, trim, n: 8) }
        mass(Rect(36, -105, 48, -97), 6)
        build(.old, Rect(36.6, -120.6, 43, -107), 13)
        build(.office, Rect(43.6, -120.6, 50.4, -107), 18)
        b.box(12, 0.14, -103, 4.4, 9, 9, hex(0xF0C85A), Skin(.punched, 0.8, 0.75, seed: 57), top: hex(0x9B968C))
        for x in stride(from: Float(12), to: 50, by: 5) { palm(x, -91.6, size: 1.5) }
        for x in stride(from: Float(10.6), to: 15, by: 1.3) { for z in [-96.6, -95.2] as [Float] { add(.parasol, Instance(x, 0.16, z, tint: hex(0xF2C230), scale: 0.9)) } }
        plaza(Rect(11, -96, 50, -91), 50)
        light(24, -95, 13, P3(1, 0.8, 0.48))
        light(42, -94, 10, P3(1, 0.8, 0.5) * 0.8)
        light(24, -104, 10, P3(1, 0.85, 0.55) * 0.6)
    }

    // MARK: Old port and the bay front

    /// Strip of the light rail in front of the old town.
    private func rails(_ r: Rect) {
        b.slab(Rect(r.x0, -138.4, r.x1, -134.6), 0.145, Paint.grass, Skin(.grass))
        for z in [-135.6, -137.4] as [Float] { for s in [-0.3, 0.3] as [Float] { b.slab(Rect(r.x0, z + s - 0.05, r.x1, z + s + 0.05), 0.16, hex(0x6B6560)) } }
    }

    private func candelaria() {
        let r = Rect(-91, -160, -51, -134)
        pavement(r)
        rails(r)
        let (wall, trim) = (hex(0xF1ECE0), hex(0x9E968A))
        b.at(-71, 0.14, -143) {
            b.box(0, 0, -6.4, 9.6, 6.4, 12.8, wall, Skin(.arches, 1.6, 3.2, seed: 31), top: hex(0xBDB5A8))
            b.box(0, 0, -7.6, 14.4, 5.4, 5.6, wall, Skin(.arches, 1.6, 2.7, seed: 32), top: hex(0xBDB5A8))
            b.box(0, 0, 0, 6.6, 7.6, 1.4, wall, Skin(.arches, 2.2, 3.8, seed: 33))
            b.gable(0, 7.6, 0, 7, 2, 1.6, trim * 1.2, ends: wall)
            for x in [-3.2, -1.1, 1.1, 3.2] as [Float] { b.box(x, 0, 0.74, 0.34, 7.6, 0.2, trim) }
            for x in [-2.15, 0, 2.15] as [Float] { b.box(x, 0, 0.72, 1, 2.5, 0.14, hex(0x4A3528)) }
            for y in [3.7, 7.5] as [Float] { b.box(0, y, 0, 7, 0.26, 1.7, trim * 1.15, under: true) }
            for s in [-1, 1] as [Float] {
                b.box(s * 4.9, 0, 0, 3, 9.4, 3, wall, Skin(.arches, 1.5, 3.1, seed: 34))
                for (x, z) in [(-1.4, 1.4), (1.4, 1.4), (1.4, -1.4)] as [(Float, Float)] { b.box(s * 4.9 + x, 0, z, 0.3, 9.4, 0.3, trim) }
                for y in [3.7, 7.5, 9.4] as [Float] { b.box(s * 4.9, y, 0, 3.4, 0.26, 3.4, trim * 1.15, under: true) }
                b.taper(Rect(s * 4.9 - 1.3, -1.3, s * 4.9 + 1.3, 1.3), Rect(s * 4.9 - 0.75, -0.75, s * 4.9 + 0.75, 0.75), 9.66, 10.8, wall)
                b.dome(s * 4.9, 10.8, 0, 0.9, 1.5, 0.9, trim * 1.1, n: 12, rows: 5)
                b.beam(P3(s * 4.9, 12.2, 0), P3(s * 4.9, 13.5, 0), 0.12, gold)
            }
            // Dome of white stone from Lisbon
            b.box(0, 6.4, -7.6, 7.2, 1, 7.2, wall)
            b.cylinder(0, 7.4, -7.6, 3.1, 3.1, 2.6, wall, Skin(.arches, 1.2, 2.6, seed: 35), n: 24)
            for k in 0..<8 { let a = (Float(k) + 0.5) / 8 * tau; b.box(cosf(a) * 3.3, 7.4, -7.6 + sinf(a) * 3.3, 0.5, 3.4, 0.5, trim * 1.15) }
            b.cylinder(0, 10, -7.6, 3.4, 3.4, 0.35, trim * 1.15, n: 24)
            b.dome(0, 10.35, -7.6, 3.05, 4, 3.05, hex(0xDAD5CA), n: 24, rows: 8)
            b.cylinder(0, 14.2, -7.6, 0.8, 0.7, 1.3, wall, Skin(.arches, 0.6, 1.3, seed: 36), n: 12)
            b.dome(0, 15.5, -7.6, 0.8, 0.8, 0.8, trim, n: 12, rows: 4)
            b.beam(P3(0, 16.2, -7.6), P3(0, 17.4, -7.6), 0.12, gold)
        }
        mass(Rect(-78, -157, -64, -143), 7)
        // Bank turned into a cultural centre, with its glass dome
        b.box(-56.6, 0.14, -148, 9.4, 6.4, 13, hex(0xD9CDB4), Skin(.arches, 1.5, 3.2, seed: 37), top: hex(0xB9B0A0))
        b.box(-56.6, 6.5, -148, 9.9, 0.35, 13.5, trim * 1.2, under: true)
        b.dome(-56.6, 6.8, -148, 3, 2, 3, hex(0x9FC0C6), Skin(.glassroof, 1, 1), n: 18, rows: 5)
        mass(Rect(-61, -154, -52, -142), 6)
        build(.glass, Rect(-90.4, -159.4, -83, -151), 21)
        build(.office, Rect(-90.4, -150.4, -83.4, -143.4), 14)
        for x in [-86, -82, -62.6] as [Float] { palm(x, -140.6, size: 1.6) }
        plaza(Rect(-81, -141.6, -63, -139), 28)
        light(-71, -140, 13, P3(1, 0.82, 0.52))
        light(-57, -140, 9, P3(1, 0.8, 0.5) * 0.7)
    }

    private func amanha() {
        let r = Rect(-143, -160, -101, -134)
        pavement(r)
        rails(r)
        // Pier with its reflecting pools
        let pier = Rect(-136, -207, -108, -160)
        b.box(pier.cx, -3, pier.cz, pier.w, 3.14, pier.d, hex(0xA9A498), Skin(.concrete), top: hex(0xDDD8CC), roof: Skin(.paving))
        for x in [-133.3, -110.7] as [Float] { b.slab(Rect(x - 1.6, -204, x + 1.6, -168), 0.17, hex(0x4FB8C4), Skin(.pool)) }
        b.slab(Rect(-127, -206, -117, -200), 0.17, hex(0x4FB8C4), Skin(.pool))
        let shell = hex(0xF4F4F0)
        b.at(-122, 0.14, -183) {
            func wide(_ z: Float) -> Float { 6 * powf(max(0, 1 - powf(abs(z - 0.5) / 23.6, 2.2)), 0.7) + 0.15 }
            func high(_ z: Float) -> Float { 5.6 + smooth(4, 23, z) * 2.4 + smooth(-6, -22, z) * 0.9 }
            let n = 46
            for k in 0..<n {
                let (z, e) = (mix(24, -23, Float(k) / Float(n)), mix(24, -23, Float(k + 1) / Float(n)))
                for s in [-1, 1] as [Float] {
                    func q(_ a: P3, _ c: P3, _ d: P3, _ f: P3, _ color: P3, _ skin: Skin = Skin()) { if s > 0 { b.quad(a, c, d, f, color, skin) } else { b.quad(c, a, f, d, color, skin) } }
                    let inside = z < 14 && e > -16
                    q(P3(s * wide(z), high(z) - 0.7, z), P3(s * wide(e), high(e) - 0.7, e), P3(0, high(e) + 0.3, e), P3(0, high(z) + 0.3, z), shell)
                    let foot = inside ? Float(0) : high(z) - 1.9
                    let next = inside ? Float(0) : high(e) - 1.9
                    q(P3(s * wide(z) * 0.62, foot, z), P3(s * wide(e) * 0.62, next, e), P3(s * wide(e), high(e) - 0.7, e), P3(s * wide(z), high(z) - 0.7, z), inside ? hex(0x5F7C86) : shell * 0.92, inside ? Skin(.curtain, 1, 1, seed: 21) : Skin())
                    if !inside { q(P3(0, foot, z), P3(0, next, e), P3(s * wide(e) * 0.62, next, e), P3(s * wide(z) * 0.62, foot, z), shell * 0.8) }
                }
                // Wings that follow the sun
                if k % 2 == 1 && k < n - 2 {
                    for s in [-1, 1] as [Float] {
                        let tip = P3(s * (wide(z) + 1.5), high(z) + 0.7, z - 0.7)
                        b.quad(P3(s * 0.5, high(z) + 0.5, z), tip, tip + P3(0, 0.12, -0.8), P3(s * 0.5, high(z) + 1.5, z - 0.8), hex(0xDDE3E4))
                        b.quad(P3(s * 0.5, high(z) + 1.5, z - 0.8), tip + P3(0, 0.12, -0.8), tip, P3(s * 0.5, high(z) + 0.5, z), hex(0xDDE3E4))
                        b.beam(P3(s * 0.4, high(z) + 0.4, z), tip, 0.2, white)
                    }
                }
            }
            b.beam(P3(0, high(23) + 0.4, 24), P3(0, high(-22) + 0.4, -23), 0.5, white)
            for z in stride(from: Float(-14), through: 13, by: 3) { for s in [-1, 1] as [Float] { b.beam(P3(s * wide(z) * 0.7, 0, z), P3(s * wide(z), high(z) - 0.8, z - 1), 0.24, white) } }
            b.box(0, 0, 14, 6.8, 4.4, 0.2, hex(0x8FB6C0), Skin(.lantern))
        }
        mass(Rect(-126, -198, -118, -170), 5)
        for z in stride(from: Float(-200), to: -164, by: 9) { light(-122, z, 9, P3(0.8, 0.95, 1) * 0.8); for x in [-129, -115] as [Float] { palm(x, z + 3, size: 0.9) } }
        plaza(Rect(-131, -206, -113, -161), 50)
        // Museum of art: a palace and its modern neighbour under one wave of concrete
        b.box(-138.4, 0.14, -148, 6.4, 6, 9, hex(0xEFE4C8), Skin(.arches, 1.3, 2, seed: 22), top: hex(0xA9A399))
        b.box(-138.4, 6.1, -148, 6.8, 0.3, 9.4, white, under: true)
        b.box(-129.8, 0.14, -148, 6.4, 7, 9, hex(0xCFE0E2), Skin(.curtain, 0.6, 1.1, seed: 23), top: hex(0xA9A399))
        func wave(_ x: Float, _ z: Float) -> P3 { P3(x, 8.6 + 0.55 * sinf(x * 1.1) + 0.4 * sinf(z * 0.9 + x * 0.4), z) }
        for i in 0..<18 {
            for j in 0..<6 {
                let (x, z) = (-142.8 + Float(i), -153.4 + Float(j) * 1.8)
                let q = [wave(x, z + 1.8), wave(x + 1, z + 1.8), wave(x + 1, z), wave(x, z)]
                b.quad(q[0], q[1], q[2], q[3], white)
                b.quad(q[3] - P3(0, 0.3, 0), q[2] - P3(0, 0.3, 0), q[1] - P3(0, 0.3, 0), q[0] - P3(0, 0.3, 0), white * 0.75)
            }
        }
        for x in [-141, -136, -131.6, -127] as [Float] { for z in [-152, -144.6] as [Float] { b.beam(P3(x, 6, z), P3(x, 8.6, z), 0.22, white) } }
        mass(Rect(-142, -153, -126, -143), 6)
        // Square with its column
        b.cylinder(-113, 0.14, -147, 2.6, 2.6, 0.5, stone, n: 20)
        b.cylinder(-113, 0.6, -147, 0.6, 0.46, 6, stone, n: 12)
        b.beam(P3(-113, 6.6, -147), P3(-113, 8, -147), 0.5, hex(0x5E7A6C), end: 0.3)
        lettering("RIO", -113, 0.2, -141.6, size: 0.42, hex(0x1F8FD0), Skin(.neon))
        for (x, z) in [(-121, -143), (-104, -143), (-121, -154), (-104, -154), (-104, -148.6)] as [(Float, Float)] { palm(x, z, size: 1.6) }
        plaza(Rect(-123, -158, -102, -140), 60)
        light(-113, -147, 13, P3(1, 0.85, 0.6) * 0.8)
        light(-134, -141, 10, P3(1, 0.85, 0.6) * 0.8)
        // Cruise ship at the quay
        b.at(-150, level, -181) {
            let hull = [P2(-3, 19), P2(3, 19), P2(3, -13), P2(1.6, -18), P2(0, -21), P2(-1.6, -18), P2(-3, -13)]
            b.prism(hull, 0, 3, hex(0xF6F5F1), top: hex(0xC9B08A))
            b.prism(hull.map { $0 * P2(1.01, 1.003) }, 0, 0.7, hex(0x1F3F6E), open: true)
            for k in 0..<4 { b.box(0, 3 + Float(k) * 0.95, 2 + Float(k) * 0.9, 5.4 - Float(k) * 0.3, 0.95, 29 - Float(k) * 3.4, hex(0xF6F5F1), Skin(.balcony, 0.9, 0.95, seed: 24), top: hex(0xDDD8CC)) }
            b.slab(Rect(-1.4, 6, 1.4, 11), 6.86, hex(0x45B4CE), Skin(.pool))
            b.taper(Rect(-1, 8, 1, 12), Rect(-0.8, 9.6, 0.8, 12.4), 6.8, 9.6, hex(0xC8281E))
        }
    }

    private func port() {
        let r = Rect(-201, -160, -153, -134)
        pavement(r, Skin(.concrete), color: hex(0xB5ADA0))
        rails(r)
        // Warehouses under painted walls
        for (k, x) in [-194, -162].enumerated() as EnumeratedSequence<[Float]> {
            b.box(x, 0.14, -146, 12, 4.2, 10, hex(0xC9B49A), Skin(.mural, 99, 99, seed: UInt8(k * 60 + 40)))
            b.gable(x, 4.34, -146, 12.6, 1.8, 10.6, hex(0xA8ADAE), Skin(.shed), ends: hex(0xB9734F), turned: true)
            mass(Rect(x - 6, -151, x + 6, -141), 4)
        }
        // Ferris wheel
        let (c, radius) = (P3(-178, 11, -146.4), Float(9.2))
        for s in [-0.8, 0.8] as [Float] {
            for k in 0..<36 {
                let (a, e) = (Float(k) / 36 * tau, Float(k + 1) / 36 * tau)
                b.beam(c + P3(cosf(a) * radius, sinf(a) * radius, s), c + P3(cosf(e) * radius, sinf(e) * radius, s), 0.24, white, Skin(.neon))
                if k % 2 == 0 { b.beam(c + P3(0, 0, s), c + P3(cosf(a) * radius, sinf(a) * radius, s), 0.07, white) }
            }
            for x in [-4.4, 4.4] as [Float] { b.beam(P3(c.x + x, 0.14, c.z + s * 3), c + P3(0, 0, s * 1.6), 0.5, white) }
        }
        for k in 0..<18 { let a = Float(k) / 18 * tau; b.box(c.x + cosf(a) * (radius + 0.1), c.y + sinf(a) * (radius + 0.1) - 0.6, c.z, 0.9, 1, 1.1, hex(party[k % party.count]), Skin(.curtain, 0.9, 1), under: true) }
        b.dome(c.x, c.y, c.z + 0.9, 0.8, 0.8, 0.5, hex(0xE2762B), n: 12, rows: 3)
        plaza(Rect(-187, -141.4, -169, -139), 30)
        light(-178, -142, 12, P3(0.9, 0.7, 1) * 0.8)
        // Ship and cranes
        b.at(-180, level, -170) {
            b.prism([P2(-20, 3), P2(17, 3), P2(23, 0), P2(17, -3), P2(-20, -3)], 0, 2.8, hex(0x8E2F28), top: hex(0x6B6560))
            for x in stride(from: Float(-10), to: 16, by: 3.1) { for z in [-1.9, 0, 1.9] as [Float] { for k in 0..<random.int(1, 4) { b.box(x, 2.8 + Float(k) * 1.15, z, 2.9, 1.1, 1.7, hex(random.pick([0xC8452E, 0x2F6FB5, 0xE2A92B, 0x3E8F5A, 0xD8D5CC, 0x7A4A3A])), Skin(.shed)) } } }
            b.box(-15.6, 2.8, 0, 4.4, 5.4, 5, white, Skin(.ribbon, 0.8, 0.9, seed: 25), under: true)
        }
        for x in [-195, -186] as [Float] {
            for q in [P2(-1.6, -1.6), P2(1.6, -1.6), P2(1.6, 1.6), P2(-1.6, 1.6)] { b.beam(P3(x + q.x, 0.14, -156 + q.y), P3(x + q.x, 9, -156 + q.y), 0.4, hex(0x2F7FB5)) }
            b.beam(P3(x, 9, -151), P3(x, 9, -173), 0.8, hex(0x2F7FB5))
            b.beam(P3(x, 9, -156), P3(x, 13, -156), 0.4, hex(0x2F7FB5))
            b.beam(P3(x, 13, -156), P3(x, 9.3, -172), 0.14, hex(0x2F7FB5))
        }
    }

    private func pracaXV() {
        let r = Rect(-41, -160, -1, -134)
        pavement(r)
        rails(r)
        // Palace of the viceroys around its courtyard
        let (wall, frame) = (hex(0xF5F1E6), hex(0x9A8468))
        for (rect, turned) in [(Rect(-39, -145, -21, -140), false), (Rect(-39, -155, -21, -150.4), false), (Rect(-39, -150.4, -34.6, -145), true), (Rect(-25.4, -150.4, -21, -145), true)] {
            b.box(rect.cx, 0.14, rect.cz, rect.w, 4.2, rect.d, wall, Skin(.arches, 1.5, 2.1, seed: 11))
            b.box(rect.cx, 4.34, rect.cz, rect.w + 0.4, 0.2, rect.d + 0.4, frame, under: true)
            b.gable(rect.cx, 4.54, rect.cz, rect.w + 0.7, 1.3, rect.d + 0.7, hex(clay), Skin(.tile), ends: wall, hip: 1.8, turned: turned)
        }
        for x in stride(from: Float(-39), through: -21, by: 3) { b.box(x, 0.14, -139.94, 0.34, 4.3, 0.14, frame) }
        b.box(-30, 4.3, -142.4, 7, 2.2, 5.2, wall, Skin(.arches, 1.4, 2.2, seed: 12))
        b.gable(-30, 6.5, -142.4, 7.6, 1.3, 5.8, hex(clay), Skin(.tile), hip: 1.8)
        mass(Rect(-39, -155, -21, -140), 5)
        // Fountain with a pyramid, where boats once took their water
        b.box(-13, 0.14, -145, 3, 2.6, 3, hex(0xCFC2A6), Skin(.concrete))
        b.box(-13, 2.74, -145, 3.5, 0.3, 3.5, frame, under: true)
        b.taper(Rect(-13.9, -145.9, -12.1, -144.1), Rect(-13.1, -145.1, -12.9, -144.9), 3.04, 6, hex(0xCFC2A6), Skin(.concrete))
        b.cylinder(-13, 0.14, -145, 3, 3, 0.3, stone, n: 20, roof: Skin(.pool))
        // Ferry station
        b.box(-9, 0.14, -156.4, 14, 3.4, 5, hex(0xE7C98A), Skin(.arches, 1.6, 3.4, seed: 13), top: hex(0xB9B0A0))
        b.box(-9, 3.5, -156.4, 14.5, 0.3, 5.5, white, under: true)
        b.box(-9, 3.8, -155, 2.6, 3, 2.6, hex(0xE7C98A), Skin(.arches, 1.3, 1.5, seed: 14))
        b.gable(-9, 6.8, -155, 3.2, 1.4, 3.2, copper, Skin(.tile), hip: 1.4)
        for x in [-28, -18] as [Float] { b.box(x, -0.7, -165.4, 2.4, 0.8, 11, hex(0xA08058), Skin(.shed), under: true) }
        lettering("BARCAS", -9, 3.9, -153.4, size: 0.2, hex(0x1F5FA8))
        for (k, line) in [[P2(-23, -168), P2(-26, -184), P2(-44, -204), P2(-60, -240)], [P2(-52, -240), P2(-36, -206), P2(-20, -186), P2(-14.6, -169)]].enumerated() { sailing(line, level, .ferry, speed: 1.6, every: 70, colors: [k == 0 ? 0x1F6FB5 : 0xE2762B]) }
        add(.ferry, Instance(-23, level, -165, yaw: .pi / 2, tint: hex(0x1F6FB5)))
        for (x, z) in [(-17, -141), (-5, -141), (-4, -148), (-18, -151)] as [(Float, Float)] { tree(x, z, size: 1.4, bloom: 0.2) }
        for x in stride(from: Float(-38), to: -2, by: 5) { palm(x, -159, size: 1.2) }
        plaza(Rect(-20, -153, -2, -139.4), 50)
        light(-13, -146, 13, P3(1, 0.8, 0.5) * 0.8)
        light(-30, -138, 10, P3(1, 0.8, 0.5) * 0.7)
    }

    private func ilhaFiscal() {
        let c = P2(-76, -187)
        land((0..<20).map { k in let a = -Float(k) / 20 * tau; return c + P2(cosf(a) * 12, sinf(a) * 8.6) }, y: 0.1, Paint.grass, Skin(.grass))
        let (green, trim) = (hex(0xA6D4BC), hex(0xF6F1E0))
        b.at(c.x, 0.1, c.y, scale: 1.3) {
            b.box(0, 0, 0, 13, 3.6, 4.4, green, Skin(.arches, 1.1, 3.6, seed: 15), top: hex(0x8E9A9E))
            for x in stride(from: Float(-6.3), through: 6.3, by: 1.05) { for z in [-2.1, 2.1] as [Float] { b.box(x, 3.6, z, 0.5, 0.6, 0.3, trim) } }
            b.box(0, 0, 0.4, 4, 5, 4.8, green, Skin(.arches, 1.3, 2.5, seed: 16))
            b.gable(0, 5, 0.4, 4.2, 1.8, 5, hex(0x5E6F78), Skin(.tile), ends: green, turned: true)
            b.box(0, 5, -0.6, 2, 3.6, 2, green, Skin(.arches, 1, 1.8, seed: 17))
            b.taper(Rect(-1.1, -1.7, 1.1, 0.5), Rect(-0.04, -0.64, 0.04, -0.56), 8.6, 12, hex(0x5E6F78), Skin(.tile))
            for s in [-1, 1] as [Float] {
                b.cylinder(s * 6.4, 0, 2.1, 0.9, 0.9, 4.8, green, Skin(.arches, 0.9, 2.4, seed: 18), n: 10)
                b.cylinder(s * 6.4, 4.8, 2.1, 1.1, 0.03, 2.6, hex(0x5E6F78), Skin(.tile), n: 10)
                b.cylinder(s * 2.1, 5, 2.7, 0.34, 0.34, 1.4, trim, n: 8)
                b.cylinder(s * 2.1, 6.4, 2.7, 0.42, 0.02, 1.2, hex(0x5E6F78), n: 8)
            }
            b.box(0, 0, 2.86, 1.2, 2, 0.1, hex(0x5A3A26))
        }
        mass(Rect(c.x - 8, c.y - 3, c.x + 8, c.y + 3), 5)
        for a in stride(from: Float(0), to: tau, by: 0.7) { palm(c.x + cosf(a) * 10.8, c.y + sinf(a) * 7.2, y: 0.1, size: 1.2) }
        plaza(Rect(c.x - 7, c.y + 4, c.x + 7, c.y + 6.6), 16, y: 0.12)
        light(c.x, c.y + 4, 11, P3(1, 0.85, 0.55))
    }

    private func santosDumont() {
        let r = Town.runway
        b.box(r.cx, -3, r.cz, r.w, 3.08, r.d, hex(0xA9A498), Skin(.concrete), top: Paint.grass * 0.95, roof: Skin(.grass))
        b.slab(Rect(-13, -204, 53, -194), 0.12, hex(0x4C4E53), Skin(.asphalt))
        b.slab(Rect(-10, -186, 50, -168), 0.12, hex(0x8D8B86), Skin(.concrete))
        for x in [-2, 40] as [Float] { b.slab(Rect(x - 2, -195, x + 2, -185), 0.125, hex(0x4C4E53), Skin(.asphalt)) }
        for x in stride(from: Float(-6), to: 47, by: 5) { b.slab(Rect(x, -199.2, x + 2.8, -198.8), 0.14, white) }
        for x in [-12, 48.4] as [Float] { for z in stride(from: Float(-203), to: -195, by: 1.3) { b.slab(Rect(x, z, x + 3.4, z + 0.7), 0.14, white) } }
        for x in stride(from: Float(-12), to: 54, by: 4) { for z in [-204.4, -193.6] as [Float] { b.box(x, 0.1, z, 0.2, 0.22, 0.2, hex(0xFFE2A0), Skin(.neon)) } }
        // Terminal on its row of columns and the tower
        b.box(20, 0.14, -165, 46, 2.2, 5, hex(0x8FA6AC), Skin(.curtain, 1.1, 2.2, seed: 5))
        b.box(20, 2.34, -165, 47, 2, 6, hex(0xEDE8DC), Skin(.ribbon, 1.1, 1, seed: 6), top: hex(0xC9C4B8), under: true)
        for x in stride(from: Float(-2.6), through: 43, by: 2.4) { b.box(x, 0.14, -161.9, 0.34, 2.2, 0.34, white) }
        b.box(-8, 0.14, -165, 2.4, 9, 2.4, hex(0xEDE8DC), Skin(.concrete))
        b.taper(Rect(-9.3, -166.3, -6.7, -163.7), Rect(-9.9, -166.9, -6.1, -163.1), 9.14, 10.8, hex(0x3E5A66), Skin(.curtain, 0.6, 1.6), top: white)
        b.box(-8, 10.9, -165, 0.3, 1.4, 0.3, hex(0xFF2A1A), Skin(.beacon))
        lettering("SANTOS DUMONT", 20, 4.4, -162.4, size: 0.24, hex(0x1F5FA8), Skin(.neon))
        mass(Rect(-3, -168, 43, -162), 4)
        for (x, tint) in [(4, 0xF2C230), (17, 0x2F6FB5), (30, 0xE2632B)] as [(Float, Int)] {
            add(.plane, Instance(x, 0.95, -176, yaw: -.pi / 2, scale: 0.95))
            b.box(x + 2.6, 0.12, -170.6, 1.4, 0.8, 3, hex(tint))
        }
        add(.plane, Instance(38, 0.95, -199, yaw: 0, scale: 0.95))
        for x in [4, 20, 36] as [Float] { light(x, -172, 12, P3(1, 0.92, 0.75) * 0.8) }
        for x in [40, 46, 52] as [Float] { helipads.append(P3(x, 0.16, -182)) }
    }

    private func mam() {
        let r = Rect(9, -160, 51, -134)
        lawn(r, 0.6)
        rails(r)
        // Garden of waves
        for k in 0..<9 {
            let z = -146.6 + Float(k) * 0.9
            let line = (0...14).map { i -> P3 in let x = 10 + Float(i) * 1.5; return P3(x, 0.19, z + sinf(x * 0.6) * 0.8) }
            b.ribbon(line, 0.9, 0, k % 2 == 0 ? hex(0x9DBE5E) : hex(0x5F8A3C), Skin(.grass))
        }
        // Gallery hung between ribs of concrete
        let rib = hex(0xC4BBAB)
        b.box(27, 2.4, -154, 32, 0.4, 8.4, rib, under: true)
        b.box(27, 2.8, -154, 32, 2.6, 8, hex(0x6F8A92), Skin(.curtain, 1, 2.6, seed: 9), top: hex(0xD3CBBC))
        b.box(27, 5.4, -154, 33, 0.35, 8.8, rib, under: true)
        for x in stride(from: Float(11.4), through: 42.6, by: 2.6) {
            for s in [-1, 1] as [Float] {
                b.beam(P3(x, 0.14, -154 + s * 3.6), P3(x, 6.6, -154 + s * 6), 0.42, rib)
                b.beam(P3(x, 0.4, -154 + s * 3.7), P3(x, 2.5, -154 + s * 2.6), 0.3, rib)
            }
            b.beam(P3(x, 6.5, -160), P3(x, 6.5, -148), 0.42, rib)
        }
        b.box(15, 0.14, -154, 8, 2.3, 6, hex(0xA9774F), Skin(.brick, 1, 1))
        mass(Rect(11, -158, 43, -150), 4)
        // Memorial to the soldiers of the Second World War
        b.box(46.6, 0.14, -146, 7.4, 0.7, 8, hex(0xD8D0C0), roof: Skin(.paving))
        for x in [45.8, 47.4] as [Float] { b.beam(P3(x, 0.8, -147), P3(x, 9.4, -147), 0.6, white, Skin(.flood)) }
        for k in 0..<6 { let (x, e) = (44 + Float(k) * 0.87, 44 + Float(k + 1) * 0.87); func arc(_ x: Float) -> Float { 9.7 - powf((x - 46.6) / 2.6, 2) * 0.7 }; b.beam(P3(x, arc(x), -147), P3(e, arc(e), -147), 0.9, white, Skin(.flood)) }
        for x in stride(from: Float(33), to: 43, by: 2.4) { palm(x, -142, size: 2) }
        for (x, z) in [(12, -141), (18, -140), (25, -141), (30, -146), (36, -146.6), (41, -145)] as [(Float, Float)] { tree(x, z, size: 1.3, bloom: 0.5) }
        plaza(Rect(11, -147.6, 42, -139.6), 34)
        light(27, -148, 14, P3(1, 0.85, 0.6) * 0.8)
        light(46.6, -143, 8, P3(1, 0.9, 0.7) * 0.9)
    }

    // MARK: North zone

    private func central() {
        pavement(Rect(-201, -121.5, -127, -72))
        b.slab(Rect(-300, -106.6, -151, -100.6), 0.1, hex(0x857C70), Skin(.concrete))
        for z in [-102.6, -104.6] as [Float] { for s in [-0.3, 0.3] as [Float] { b.slab(Rect(-300, z + s - 0.05, -151, z + s + 0.05), 0.16, hex(0x5B5550)) } }
        let (wall, trim) = (hex(0xDCD2BC), hex(0xF0E9D8))
        // Clock tower in steps
        b.box(-168, 0.14, -115, 52, 5, 10, wall, Skin(.fins, 1.2, 1.7, seed: 61), top: hex(0xA9A399))
        b.box(-168, 5.14, -115, 52.5, 0.4, 10.5, trim, under: true)
        for x in [-189, -183, -177, -155, -149] as [Float] { b.gable(x, 5.54, -115, 4, 1.1, 7, hex(0x9FB8BE), Skin(.glassroof, 0.8, 1), ends: trim, turned: true) }
        b.box(-166, 5.5, -115, 11, 12, 8, wall, Skin(.fins, 0.9, 0.9, seed: 62), top: hex(0xA9A399))
        b.box(-166, 17.5, -115, 8, 5.4, 6.6, wall, Skin(.fins, 0.9, 0.9, seed: 63), top: hex(0xA9A399))
        b.box(-166, 22.9, -115, 6.4, 5, 5.8, trim, top: hex(0xA9A399))
        b.box(-166, 27.9, -115, 4.6, 1.2, 4.2, wall)
        b.box(-166, 29.1, -115, 2.6, 1.2, 2.4, wall)
        b.beam(P3(-166, 30.3, -115), P3(-166, 34, -115), 0.16, hex(0xC2503F))
        b.box(-166, 34, -115, 0.3, 0.3, 0.3, hex(0xFF2A1A), Skin(.beacon))
        for turned in [false, true] {
            b.at(-166, 25.4, -115, yaw: turned ? .pi / 2 : 0) {
                let z: Float = turned ? 3.24 : 2.94
                for k in 0..<24 {
                    let (a, c) = (Float(k) / 24 * tau, Float(k + 1) / 24 * tau)
                    b.tri(P3(0, 0, z), P3(cosf(a) * 2.1, sinf(a) * 2.1, z), P3(cosf(c) * 2.1, sinf(c) * 2.1, z), hex(0xFFF4DA), Skin(.lantern))
                    if k % 2 == 0 { b.beam(P3(cosf(a) * 1.7, sinf(a) * 1.7, z + 0.04), P3(cosf(a) * 2, sinf(a) * 2, z + 0.04), 0.14, dark) }
                }
                b.beam(P3(0, 0, z + 0.06), P3(0.9, 0.7, z + 0.06), 0.2, dark)
                b.beam(P3(0, 0, z + 0.06), P3(-0.5, 1.6, z + 0.06), 0.15, dark)
            }
        }
        mass(Rect(-194, -120, -142, -110), 6)
        mass(Rect(-171, -119, -161, -111), 20)
        for z in [-101.2, -106] as [Float] { b.box(-176, 0.14, z, 46, 0.4, 1, hex(0xC2BAAB)) }
        b.box(-176, 3.4, -103.6, 44, 0.2, 7, hex(0x9AA2A4), Skin(.shed), roof: Skin(.shed), under: true)
        for x in stride(from: Float(-196), through: -154, by: 6) { for z in [-101, -106.2] as [Float] { b.beam(P3(x, 0.14, z), P3(x, 3.4, z), 0.2, hex(0x5E6A6C)) } }
        plaza(Rect(-150, -119, -128, -101), 50)
        for (x, z) in [(-146, -105), (-139, -105), (-132, -105), (-146, -118), (-132, -118)] as [(Float, Float)] { tree(x, z, size: 1.4, bloom: 0.2) }
        light(-166, -108, 12, P3(1, 0.85, 0.55) * 0.8)
        light(-138, -110, 11, P3(1, 0.8, 0.5) * 0.7)
    }

    private func sapucai() {
        let (x0, x1): (Float, Float) = (-190, -128)
        b.slab(Rect(x0 - 10, -87.6, x1, -82.4), 0.17, hex(0xE9E4D8), Skin(.concrete))
        // Grandstands, high on the far side and low on the near one
        let seats = [0x3E8F5A, 0xE9E4D8, 0xD94F9A, 0xF2C230, 0x2F8FD0]
        for (k, x) in stride(from: x0, to: x1 - 6, by: 8.9).enumerated() {
            let r = (x + 0.4, x + 8.3)
            for j in 0..<9 {
                let (z, y) = (-88.8 - Float(j) * 0.86, 1.2 + Float(j) * 0.62)
                b.box((r.0 + r.1) / 2, y - 0.62, z, r.1 - r.0, 0.62, 0.05, concrete)
                b.quad(P3(r.0, y, z), P3(r.1, y, z), P3(r.1, y, z - 0.86), P3(r.0, y, z - 0.86), hex(seats[(k + j / 3) % seats.count]), Skin(.seats), uv: [P2(0, 0), P2(9, 0), P2(9, 2), P2(0, 2)])
            }
            b.quad(P3(r.1, 0.14, -88.8), P3(r.1, 0.14, -96.5), P3(r.1, 6.2, -96.5), P3(r.1, 0.6, -88.8), concrete, Skin(.concrete))
            b.box((r.0 + r.1) / 2, 0.14, -96.8, 7.9, 6.6, 0.5, concrete, Skin(.concrete))
            for j in 0..<5 {
                let (z, y) = (-81.4 + Float(j) * 0.9, 0.9 + Float(j) * 0.56)
                b.quad(P3(r.0, y, z + 0.9), P3(r.1, y, z + 0.9), P3(r.1, y, z), P3(r.0, y, z), hex(seats[(k * 2 + j / 2) % seats.count]), Skin(.seats), uv: [P2(0, 0), P2(9, 0), P2(9, 2), P2(0, 2)])
            }
            b.quad(P3(r.1, 0.14, -76.9), P3(r.1, 0.14, -81.4), P3(r.1, 0.6, -81.4), P3(r.1, 3.2, -76.9), concrete, Skin(.concrete))
            b.box((r.0 + r.1) / 2, 0.14, -76.6, 7.9, 3.4, 0.4, hex(0xD8D0C0), Skin(.fins, 1.8, 3.4, seed: 64))
            for dx in stride(from: r.0 + 0.4, through: r.1, by: 1.8) { b.beam(P3(dx, 0.14, -75.2), P3(dx, 3.5, -76.6), 0.34, concrete * 1.06) }
        }
        mass(Rect(x0, -97, x1, -92), 5)
        for _ in 0..<520 {
            let (x, near) = (random.range(x0 + 1, x1 - 4), random.chance(0.3))
            let j = Float(random.int(0, near ? 4 : 8))
            add(.person, Instance(x, near ? 0.9 + j * 0.56 : 1.2 + j * 0.62, near ? -80.9 + j * 0.9 : -89.2 - j * 0.86, yaw: near ? .pi : 0, tint: hex(random.pick(Life.clothes)), scale: 1.1))
        }
        // Arch of the Apoteose
        let arch = hex(0xF0ECE2)
        for s in [-1, 1] as [Float] {
            var last: P3?
            for k in 0...16 {
                let a = Float(k) / 16 * .pi
                let p = P3(-196.4, 0.2 + sinf(a) * 11 * (1 - 0.18 * cosf(a)), -85 + s * (3.5 - cosf(a) * 3.5))
                if let last { b.beam(last, p, mix(0.75, 1.3, Float(k) / 16), arch, Skin(.flood), end: mix(0.75, 1.3, Float(k + 1) / 16)) }
                last = p
            }
        }
        // Three floats and the wings between them
        for (k, x) in [-180, -161, -142].enumerated() as EnumeratedSequence<[Float]> {
            let (main, second) = (hex([0xF2C230, 0xD94F9A, 0x2F8FD0][k]), hex([0xE23B2E, 0x7A4FB0, 0x3EA55A][k]))
            b.at(x, 0.17, -85) {
                b.box(0, 0.1, 0, 7.6, 1, 3.4, main, Skin(.flood), top: second)
                b.box(-0.6, 1.1, 0, 5, 0.9, 2.6, second, Skin(.flood), top: main)
                b.box(-1.2, 2, 0, 2.8, 0.8, 1.8, main, Skin(.flood))
                for i in 0..<13 {
                    let a = Float(i) / 12 * .pi
                    let tip = P3(-1.6 + cosf(a) * 3.1, 2.7 + sinf(a) * 3.7, -0.4)
                    b.beam(P3(-1.6, 2.7, -0.4), tip, 0.2, i % 2 == 0 ? main : second, Skin(.neon), end: 0.6)
                    b.dome(tip.x, tip.y, tip.z, 0.42, 0.42, 0.3, i % 2 == 0 ? white : gold, Skin(.neon), n: 8, rows: 3)
                }
                b.beam(P3(-1.6, 2.7, 0.1), P3(-1.6, 4.4, 0.1), 0.9, gold, Skin(.flood), end: 0.5)
                b.dome(-1.6, 4.4, 0.1, 0.42, 0.6, 0.42, hex(0x9A6A4A), n: 10, rows: 4)
                for dx in [2.4, 3.2] as [Float] { for dz in [-1, 0, 1] as [Float] { b.cylinder(dx, 1.1, dz, 0.4, 0.02, 0.9, dx + dz > 2.6 ? gold : white, Skin(.neon), n: 6) } }
                for dx in stride(from: Float(-3.4), through: 3.4, by: 0.85) { b.box(dx, 0.4, 1.72, 0.3, 0.3, 0.06, gold, Skin(.neon)) }
            }
            for row in 0..<9 { for col in 0..<6 { add(.person, Instance(x + 6 + Float(row) * 0.95, 0.18, -87 + Float(col) * 0.8, yaw: .pi, tint: row % 3 == 0 ? main : second, scale: 1.25)) } }
        }
        lettering("SAPUCAÍ", -134, 0.3, -73.4, size: 0.34, hex(0xD94F9A), Skin(.neon))
        plaza(Rect(-200, -74.8, -140, -72.6), 40)
        plaza(Rect(-200, -91, -192, -79), 20)
        for x in stride(from: Float(-196), to: -126, by: 9) { light(x, -85, 12, P3(1, 0.95, 0.85) * 0.8) }
    }

    private func maracana() {
        let r = Rect(-201, -61, -153, -8)
        pavement(r)
        let c = P2(-178, -37)
        stadium(c, 13, 9.4, rows: 9, seats: [0xF2C230, 0x2F6FB5, 0xF2EEE4, 0x2F6FB5, 0xF2C230, 0x3E8F5A, 0xF2EEE4, 0x2F6FB5], square: 0.86, wall: hex(0xCFC7B8), Skin(.fins, 1.6, 2.6, seed: 45), roof: 0.56, cover: hex(0xF4F3EF))
        // Rings of the stands and the ramps
        for y in [2, 3.9] as [Float] { b.prism(City.oval(c, 21.4, 17.8, square: 0.86), y, y + 0.3, white, rounded: true, open: true) }
        for s in [-1, 1] as [Float] {
            let ramp = (0...8).map { k -> P3 in let t = Float(k) / 8; return P3(c.x + s * mix(3, 15, t), mix(3.4, 0.2, t), c.y + mix(17.6, 23, sinf(t * .pi / 2))) }
            b.ribbon(ramp, 2.4, 0.4, hex(0xC9C1B2), Skin(.paving), sides: hex(0xB5ADA0))
        }
        // The small gymnasium
        b.cylinder(-160, 0.14, -15.6, 5.4, 5.4, 2.6, hex(0xCFC7B8), Skin(.fins, 1, 2.6, seed: 46), n: 28)
        b.dome(-160, 2.74, -15.6, 5.8, 2.2, 5.8, white, n: 28, rows: 5)
        mass(Rect(-164, -20, -156, -12), 3)
        b.box(-178, 0.14, -13.6, 1.4, 1.6, 1.4, stone)
        b.beam(P3(-178, 1.7, -13.6), P3(-178, 3.6, -13.6), 0.5, hex(0x6A5A3A))
        b.beam(P3(-178, 3.3, -13.6), P3(-177.4, 4.7, -13.6), 0.24, hex(0x6A5A3A))
        b.dome(-177.4, 4.7, -13.6, 0.3, 0.5, 0.3, gold, n: 8, rows: 3)
        lettering("MARACANÃ", -178, 0.2, -10.4, size: 0.42, hex(0x1F5FA8))
        for x in stride(from: Float(-199), to: -166, by: 5) where abs(x + 178) > 11 { tree(x, -11, size: 1.2, bloom: 0.1) }
        for z in stride(from: Float(-58), to: -20, by: 6) { tree(-155, z, size: 1.2) }
        plaza(Rect(-199, -18, -167, -9), 60)
        light(-178, -14, 13, P3(1, 0.9, 0.7) * 0.8)
        light(-160, -10, 9, P3(1, 0.85, 0.6) * 0.7)
    }

    /// Hill of the first favela.
    private func providencia() {
        let r = Rect(-126, -121.5, -101, -72)
        lawn(r)
        let peaks = [Peak(-113.5, -88, 11.8, 15, 9, seed: 1, hump), Peak(-114, -109, 11, 12, 4.4, seed: 4, hump)]
        for p in peaks { mountain(p, n: 40, rings: 8, bare: 0.1) }
        hillside([peaks[0]], Rect(-125, -98, -102, -73), painted: 0.5, below: 8.4)
        canopy([peaks[1]], r, 90, bare: 0.1, size: 1.2)
        grove(r.grown(-1.4), 0.09, size: 1.2, bloom: 0.02) { x, z in ground(peaks, x, z) < 0.2 }
        // Chapel at the top
        b.box(-113.5, 8.4, -88, 2.4, 2.4, 3.2, white, Skin(.arches, 1.2, 2.4, seed: 121))
        b.gable(-113.5, 10.8, -88, 2.8, 1.2, 3.6, hex(0x3F7FC0), Skin(.tile), ends: white, turned: true)
    }

    /// Streets of townhouses and the coffee house of the mirrors.
    private func oldTown() {
        let r = Rect(-91, -121.5, -51, -97)
        pavement(r)
        b.slab(Rect(r.x0, -111.4, r.x1, -107.8), 0.17, hex(0x8E8577), Skin(.paving))
        let paints = [0xE8B04A, 0x7FB2A6, 0xD96F4E, 0xEDE7DB, 0x86A9C7, 0xE7C1B1, 0x9DB88A, 0xC9849B]
        for (row, z) in [(-121, -111.8), (-107.4, -98)].enumerated() as EnumeratedSequence<[(Float, Float)]> {
            var x: Float = -90.4
            while x < -63.5 {
                let w = random.range(3.4, 4.6)
                let tea = row == 0 && x > -80 && x < -76
                townhouse(Rect(x, z.0, x + w, z.1), tea ? 3 : random.int(2, 4), hex(tea ? 0xF3EAD2 : paints[random.int(0, paints.count - 1)]), y: 0.14)
                if tea { b.box(x + w / 2, 0.14, z.1 + 0.1, w - 0.4, 2.8, 0.4, hex(0x4E7A64), Skin(.shop, 1.2, 2.6), top: gold); b.box(x + w / 2, 2.9, z.1 + 0.6, w, 0.16, 1.4, hex(0x4E7A64), under: true) }
                x += w + 0.06
            }
        }
        build(.office, Rect(-61.6, -121, -52, -112), 15)
        build(.glass, Rect(-61.6, -107, -52, -98), 17)
        for x in stride(from: Float(-88), to: -63, by: 4.4) { add(.lamp, Instance(x, 0.14, -108.2)); light(x, -109.6, 6, P3(1, 0.76, 0.44) * 0.8) }
        for x in stride(from: Float(-86), to: -64, by: 3.1) { add(.parasol, Instance(x, 0.17, -110.6, tint: hex(random.pick([0xE23B2E, 0xF2C230, 0x2E9A57])), scale: 0.95)) }
        plaza(Rect(-90, -111.2, -52, -108), 60)
        for x in stride(from: Float(-88), to: -52, by: 6) { tree(x, -97.3, size: 0.9, bloom: 0.3) }
    }

    // MARK: Sugarloaf and Botafogo

    private func botafogo() {
        land(Town.urca, y: 0.02, Paint.grass, Skin(.grass))
        beach(Town.botafogo, width: 5, level: level, water: sea, surf: 3, parasols: 0.12, people: 0.5)
        promenade(Town.botafogo, -2.6, 0, y: 0.12, people: 1)
        for k in 0..<30 { let (x, z) = (random.range(73, 94), random.range(-138, -108)); if City.inside(Town.urca, x, z) || k % 9 == 0 { continue }; add(.sail, Instance(x, level, z, yaw: random.range(-0.5, 0.5) + 0.6, tint: hex(random.pick([0xF4F1E8, 0x2F5E9E, 0xC8281E, 0xF4F1E8])), scale: random.range(0.6, 0.85))) }
        // Marina da Glória
        for z in [-154, -148, -142] as [Float] {
            b.box(75, -0.7, z, 12, 0.75, 0.8, hex(0xB8A07A), Skin(.shed), under: true)
            for x in stride(from: Float(72), to: 81, by: 2) { b.taper(Rect(x - 0.5, z + 0.7, x + 0.5, z + 3.2), Rect(x - 0.6, z + 0.6, x + 0.6, z + 3.8), level, level + 0.7, white, top: hex(random.pick([0xB89A6A, 0x2F5E9E, 0xF1EDE4]))) }
        }
        sailing([P2(80, -132), P2(88, -150), P2(100, -168), P2(84, -176), P2(74, -166), P2(78, -140)], level, .sail, speed: 0.8, every: 40)
        // Lawns between the avenue and the sand
        for x in stride(from: Float(65), to: 104, by: 5) { palm(x, -75.4, y: 0.05, size: 1.7) }
        for x in stride(from: Float(66), to: 100, by: 4) { tree(x, -80 + sinf(x) * 1.6, y: 0.05, size: 1.2, bloom: 0.25) }
        for z in stride(from: Float(-156), to: -100, by: 6) { palm(64, z, y: 0.05, size: 1.5) }
        plaza(Rect(64, -84, 100, -74), 26, y: 0.06)
        for x in [70, 84, 98] as [Float] { light(x, -82, 11, P3(1, 0.8, 0.5) * 0.7) }
        for p in [P2(93, -104), P2(84, -91), P2(72, -91), P2(64, -103)] { light(p.x, p.y, 10, P3(1, 0.82, 0.52) * 0.8) }
        light(65, -120, 9, P3(1, 0.8, 0.5) * 0.7)
        light(65, -146, 9, P3(1, 0.8, 0.5) * 0.7)
        // Red beach, its houses and the military school
        beach(City.curve([P2(159, -85.6), P2(152, -88), P2(148, -94.6), P2(150, -101), P2(156.4, -105)]), width: 4, level: level, sand: 0xDDAF80, water: sea, surf: 2.4, parasols: 0.4, people: 0.8)
        b.box(112, 0.05, -82, 18, 4, 5, hex(0xE8C79A), Skin(.arches, 1.4, 2, seed: 88), top: hex(0xB9B0A0))
        b.gable(112, 4.05, -82, 18.8, 1.6, 5.8, hex(clay), Skin(.tile), hip: 2.4)
        mass(Rect(103, -85, 121, -79), 4)
        for (x, z) in [(99, -88), (102, -92), (124, -75), (116, -75), (106, -75), (146, -77), (152, -78), (141, -90), (126, -92), (121, -96)] as [(Float, Float)] { tree(x, z, y: 0.05, size: 1.4, bloom: 0.2) }
        plaza(Rect(125, -88, 145, -77), 40, y: 0.06)
        light(138, -86, 12, P3(1, 0.82, 0.5) * 0.8)
    }

    private func bondinho() {
        mountain(sugarloaf, n: 110, rings: 26, bare: 0.72, crown: 0.965)
        mountain(urcaHill, n: 80, rings: 15, bare: 0.62, crown: 0.93)
        canopy([sugarloaf], Rect(117, -140, 157, -102), 420, bare: 0.72, size: 0.95)
        canopy([urcaHill], Rect(93, -124, 124, -96), 420, bare: 0.62, size: 1.05) { x, y, z in simd_distance(P2(x, z), P2(107, -109)) > 5.6 }
        for _ in 0..<150 { let a = random.range(0, tau); let p = sugarloaf.at(a, random.range(0.93, 1.05)); if City.inside(Town.urca, p.x, p.z) { tree(p.x, p.z, y: 0, size: 1.2) } }
        let (base, middle, top) = (P3(133, 0.05, -82), P3(107, 19.4, -109), P3(138.6, 46.2, -122.6))
        // Stations
        b.box(base.x, base.y, base.z, 7, 3, 5, white, Skin(.curtain, 1, 1.5, seed: 81), top: hex(0xC9C2B4))
        b.box(base.x, base.y + 3, base.z, 8, 0.4, 6, hex(0xC8281E), under: true)
        for (p, w) in [(middle, Float(8.6)), (top, Float(6.4))] {
            b.cylinder(p.x, p.y - 2, p.z, w * 0.66, w * 0.62, 2.3, hex(0xB5AA9A), Skin(.concrete), n: 20, top: hex(0xD6CEBF), roof: Skin(.paving))
            b.box(p.x - w * 0.12, p.y + 0.3, p.z - w * 0.12, w * 0.6, 2, w * 0.5, white, Skin(.curtain, 0.9, 1, seed: 82), top: hex(0xDDD8CC))
            b.box(p.x - w * 0.12, p.y + 2.3, p.z - w * 0.12, w * 0.74, 0.3, w * 0.64, white, under: true)
            plaza(Rect(p.x - w * 0.42, p.z + w * 0.14, p.x + w * 0.42, p.z + w * 0.44), 20, still: true, y: p.y + 0.32)
            for k in 0..<12 { let a = Float(k) / 12 * tau; b.box(p.x + cosf(a) * w * 0.6, p.y + 0.5, p.z + sinf(a) * w * 0.6, 0.26, 0.26, 0.26, hex(0xFFE2A0), Skin(.neon)) }
            light(p.x, p.z + 2, 8, P3(1, 0.85, 0.6))
            for q in [P2(-0.5, 0.2), P2(0.5, -0.2)] { palm(p.x + q.x * w, p.z + q.y * w, y: p.y + 0.2, size: 0.8) }
        }
        b.cylinder(middle.x - 4.6, middle.y - 1.6, middle.z + 4.6, 2, 2, 1.7, hex(0x8D8F8E), n: 18, top: hex(0x5C6A66))
        helipads.append(P3(middle.x - 4.6, middle.y + 0.1, middle.z + 4.6))
        light(140, -108, 18, P3(1, 0.86, 0.66) * 0.45)
        light(108, -98, 14, P3(1, 0.86, 0.66) * 0.4)
        b.beam(P3(top.x, top.y + 2.4, top.z), P3(top.x, top.y + 5.4, top.z), 0.14, hex(0xC2503F))
        b.box(top.x, top.y + 5.4, top.z, 0.3, 0.3, 0.3, hex(0xFF2A1A), Skin(.beacon))
        // Cables and cars
        for (p, q, sag) in [(base + P3(0, 4, 0), middle + P3(0, 3.4, 0), Float(1.4)), (middle + P3(0, 3.4, 0), top + P3(0, 3.2, 0), Float(2))] {
            let across = simd_normalize(P3(-(q - p).z, 0, (q - p).x)) * 1
            for s in [-1, 1] as [Float] {
                let line = (0...16).map { k -> P3 in let t = Float(k) / 16; return mix(p, q, t) - P3(0, sinf(t * .pi) * sag, 0) + across * s }
                for (a, c) in zip(line, line.dropFirst()) { b.beam(a, c, 0.11, hex(0x3A4044)) }
                let long = zip(line, line.dropFirst()).reduce(0) { $0 + simd_distance($1.0, $1.1) }
                routes.append(Route(points: s > 0 ? line : line.reversed(), traffic: 1.6 / long, prop: .cabin, speed: 1.3, colors: [0xF2EEE4, 0xF2C230]))
            }
        }
    }

    // MARK: Beaches

    private func waters() {
        b.slab(Rect(-700, -700, 700, 700), level, hex(sea), Skin(.water))
        b.wall(P2(62, -160), P2(-700, -160), -3, 0, hex(0xA9A498), Skin(.concrete))
        land(Town.coast, y: 0.01, Paint.sidewalk, Skin(.paving))
        // Streets that reach the avenue by the sea
        for (x, half) in [(-96, 4), (-46, 4), (4, 4), (56, 4), (104, 4.5), (142, 4)] as [(Float, Float)] { b.slab(Rect(x - half, 151, x + half, across(City.beside(Town.ipanema, -7), x: x)), 0.02, Paint.asphalt, Skin(.asphalt)) }
        let flipped = City.beside(Town.copacabana, -7).map { P2($0.y, $0.x) }
        for (z, half) in [(-66, 4), (0, 7), (56, 4), (112, 4.5)] as [(Float, Float)] { b.slab(Rect(159.5, z - half, z < -60 ? 172 : across(flipped, x: z), z + half), 0.02, Paint.asphalt, Skin(.asphalt)) }
        b.cap([P2(-300, 176), P2(-201, 170), P2(-201, 150), P2(-300, 150)], 0.02, Paint.grass, Skin(.grass))
    }

    /// Side of a line at one of its coordinates.
    private func across(_ line: [P2], x: Float) -> Float {
        for (p, q) in zip(line, line.dropFirst()) where min(p.x, q.x) <= x && max(p.x, q.x) >= x { return mix(p.y, q.y, (x - p.x) / (q.x - p.x)) }
        return line[0].y
    }

    /// Sidewalks between the last blocks and the avenue by the sea.
    private func waterfront() {
        let south = City.beside(Town.ipanema, -11.9)
        for (a, c) in [(-91, -51), (-41, -1), (9, 51), (61, 98.5), (109.5, 134)] as [(Float, Float)] {
            let front = (0...8).map { k -> P2 in let x = mix(a, c, Float(k) / 8); return P2(x, across(south, x: x)) }
            b.prism(front + [P2(c, 151.8), P2(a, 151.8)], 0, 0.14, hex(0x9E998F), top: Paint.sidewalk, roof: Skin(.paving))
            for p in front.dropLast() { tree(p.x + 1.5, p.y - 1, size: 0.9, bloom: 0.1) }
        }
        let flipped = City.beside(Town.copacabana, -11.9).map { P2($0.y, $0.x) }
        for (a, c) in [(-61, -8), (8, 51), (61, 106.5), (117.5, 124)] as [(Float, Float)] {
            let front = (0...8).map { k -> P2 in let z = mix(c, a, Float(k) / 8); return P2(across(flipped, x: z), z) }
            b.prism(front + [P2(159.8, a), P2(159.8, c)], 0, 0.14, hex(0x9E998F), top: Paint.sidewalk, roof: Skin(.paving))
        }
    }

    /// Kiosk of the promenade with its tables.
    private func kiosk(_ p: P2) {
        b.cylinder(p.x, 0.14, p.y, 0.8, 0.8, 1.2, hex(0xF1EDE4), Skin(.shop, 1, 1.2), n: 10)
        b.cylinder(p.x, 1.34, p.y, 1.5, 0.1, 0.6, hex(random.pick([0xE2762B, 0x2F8F6A, 0xD8D2C4])), n: 12)
        for k in 0..<3 { add(.parasol, Instance(p.x + cosf(Float(k) * 2.1) * 2, 0.14, p.y + sinf(Float(k) * 2.1) * 1.6, tint: hex(random.pick([0xF2C230, 0xE23B2E])), scale: 0.9)) }
        light(p.x, p.y, 5, P3(1, 0.8, 0.5) * 0.8)
    }

    /// Lifeguard post with its number.
    private func post(_ p: P2, _ n: Int, yaw: Float) {
        b.at(p.x, 0, p.y, yaw: yaw) {
            b.box(0, 0, 0, 1.7, 2.4, 1.7, white, Skin(.concrete))
            b.box(0, 2.4, 0, 2.6, 1.3, 2.4, hex(0x4F8FA6), Skin(.curtain, 0.7, 1.3), under: true)
            b.box(0, 3.7, 0, 3, 0.25, 2.8, white, under: true)
            b.beam(P3(1, 3.9, 0), P3(1, 5.6, 0), 0.08, white)
            b.quad(P3(1, 4.9, 0), P3(2, 4.9, 0), P3(2, 5.6, 0), P3(1, 5.6, 0), hex(0xE23B2E))
        }
        lettering("POSTO \(n)", p.x + sinf(yaw) * 0.9, 1, p.y + cosf(yaw) * 0.9, size: 0.055, hex(0xC8281E), yaw: yaw)
    }

    /// Net between two posts, with players around it.
    private func net(_ p: P2, yaw: Float) {
        b.at(p.x, 0.02, p.y, yaw: yaw) {
            for x in [-1.6, 1.6] as [Float] { b.beam(P3(x, 0, 0), P3(x, 1.1, 0), 0.08, hex(0xE2762B)) }
            for y in [0.62, 0.8, 0.98] as [Float] { b.beam(P3(-1.6, y, 0), P3(1.6, y, 0), 0.05, white) }
            for (x0, z0, x1, z1) in [(-1.7, -2.6, 1.7, -2.5), (-1.7, 2.5, 1.7, 2.6), (-1.7, -2.6, -1.6, 2.6), (1.6, -2.6, 1.7, 2.6)] as [(Float, Float, Float, Float)] { b.slab(Rect(x0, z0, x1, z1), 0.07, hex(0x2F6FB5)) }
        }
        plaza(Rect(p.x - 1.8, p.y - 1.8, p.x + 1.8, p.y + 1.8), 5, y: 0.04)
    }

    private func surfer(_ x: Float, _ z: Float, _ yaw: Float) {
        b.at(x, level + 0.16, z, yaw: yaw) { b.taper(Rect(-0.8, -0.17, 0.8, 0.17), Rect(-0.86, -0.2, 0.92, 0.2), 0, 0.08, hex(random.pick([0xF2C230, 0xF6F3EA, 0xE2632B, 0x3EB0C0]))) }
        add(.person, Instance(x, level + 0.24, z, yaw: yaw, tint: hex(0x23282E), scale: 1.15))
    }

    private func shores() {
        // One avenue by the sea, from the cliffs of the west to Leme
        let road = City.curve([P2(-226, 164), P2(-200, 165), P2(-180, 172.4), P2(-158, 174.6), P2(-134, 171.6), P2(-116, 163.6)])
            + City.beside(Town.ipanema, -8).dropLast() + City.curve([P2(136, 158), P2(150, 154.6), P2(162, 145), P2(170, 133), P2(173, 124)]).dropLast() + City.beside(Town.copacabana, -8).dropFirst(2)
        drive(road.map { P3($0.x, 0.02, $0.y) }, 6.6, traffic: 0.1)
        waterfront()

        let (ipanema, copacabana) = (Town.ipanema, Town.copacabana)
        for (line, skin) in [(ipanema, Skin(.paving)), (copacabana, Skin(.waves))] {
            strip(line, -4.6, 0.1, -3.7, 0.1, hex(0xB2563F), Skin())
            promenade(line, -3.7, 0, hex(0xE4DFD3), skin, people: 3)
            beach(line, width: 13, level: level, sand: 0xEBDCB4, water: sea, surf: 9, parasols: 1, people: 1)
        }
        // Lozenges of Ipanema
        let middle = City.beside(ipanema, -1.85)
        for (p, q) in zip(middle, middle.dropFirst()) {
            for k in 0..<Int(simd_distance(p, q) / 1.3) {
                let c = mix(p, q, Float(k) * 1.3 / simd_distance(p, q))
                for s in [-1, 1] as [Float] { let e = c + P2(k % 2 == 0 ? 0 : 0.2, s * 0.85); b.quad(P3(e.x - 0.55, 0.16, e.y), P3(e.x, 0.16, e.y + 0.55), P3(e.x + 0.55, 0.16, e.y), P3(e.x, 0.16, e.y - 0.55), hex(0x35373A)) }
            }
        }
        for k in stride(from: 1, to: ipanema.count - 1, by: 2) {
            let p = City.beside(ipanema, 1.4)[k]
            palm(p.x, p.y, y: 0.02, size: 1.3)
            if k % 6 == 1 { kiosk(City.beside(ipanema, -1.6)[k]) }
        }
        for k in stride(from: 1, to: copacabana.count - 1, by: 2) {
            let p = City.beside(copacabana, 1.4)[k]
            palm(p.x, p.y, y: 0.02, size: 1.4)
            if k % 6 == 3 { kiosk(City.beside(copacabana, 2.6)[k]) }
        }
        for (n, x) in [(12, -78), (11, -34), (10, 4), (9, 38), (8, 84)] as [(Int, Float)] { post(P2(x, across(ipanema, x: x) + 2.4), n, yaw: 0) }
        let flipped = copacabana.map { P2($0.y, $0.x) }
        for (n, z) in [(6, 104), (5, 70), (4, 32), (3, -8), (2, -38)] as [(Int, Float)] { post(P2(across(flipped, x: z) + 2.4, z), n, yaw: .pi / 2) }
        for x in [-66, -58, -20, -8, 22, 30, 52, 60, 100, 108] as [Float] { net(P2(x, across(ipanema, x: x) + 5.4), yaw: .pi / 2) }
        for z in [114, 90, 82, 50, 44, 18, 10, -18, -28] as [Float] { net(P2(across(flipped, x: z) + 5.6, z), yaw: 0) }
        boulders([P2(-106, 169), P2(-107, 174), P2(-108, 179), P2(139, 169), P2(140, 174), P2(141, 179.4), P2(184, 126.4), P2(189, 127.4), P2(184.6, -66), P2(189, -67), P2(193.6, -68)], 1.5)
        // Football between makeshift goals
        for p in [P2(-90, across(ipanema, x: -90) + 5), P2(76, across(ipanema, x: 76) + 5)] {
            for s in [-1, 1] as [Float] { b.beam(P3(p.x + s * 5, 0, p.y - 1), P3(p.x + s * 5, 0.9, p.y - 1), 0.1, white); b.beam(P3(p.x + s * 5, 0, p.y + 1), P3(p.x + s * 5, 0.9, p.y + 1), 0.1, white); b.beam(P3(p.x + s * 5, 0.9, p.y - 1), P3(p.x + s * 5, 0.9, p.y + 1), 0.1, white) }
            plaza(Rect(p.x - 5, p.y - 2.4, p.x + 5, p.y + 2.4), 12, y: 0.04)
        }
        for _ in 0..<14 { surfer(random.range(118, 146), random.range(181, 189), random.range(-0.5, 0.5) + .pi / 2) }
        for _ in 0..<8 { surfer(random.range(-60, 90), random.range(182, 187), .pi / 2 + random.range(-0.4, 0.4)) }
        for _ in 0..<8 { let z = random.range(-30, 100); surfer(across(flipped, x: z) + random.range(16, 21), z, random.range(-0.4, 0.4)) }
        for _ in 0..<12 { add(.kite, Instance(random.range(-90, 120), random.range(8, 15), random.range(168, 178), tint: hex(random.pick(party)), extra: P4(random.range(0, 9), 0, 0, 0))) }
        for z in stride(from: Float(-56), to: 124, by: 9) { let x = across(flipped, x: z); light(x + 4, z, 10, P3(1, 0.9, 0.68) * 0.75) }
        for x in stride(from: Float(-100), to: 136, by: 9) { light(x, across(ipanema, x: x) + 4, 10, P3(1, 0.9, 0.68) * 0.75) }
        sailing([P2(190, 60), P2(204, 90), P2(214, 40), P2(208, -20), P2(196, 0), P2(188, 40)], level, .sail, speed: 0.9, every: 60)
        sailing([P2(-40, 196), P2(20, 204), P2(90, 198), P2(110, 210), P2(20, 220), P2(-50, 210)], level, .sail, speed: 0.9, every: 60, colors: [0xF4F1E8, 0xF2C230])
        sailing([P2(230, 180), P2(190, 214), P2(100, 232), P2(-20, 240)], level, .ferry, speed: 1.8, every: 120, colors: [0xE2762B])
    }

    private func palace() {
        let r = Rect(147, -54, 160, -9)
        pavement(r)
        let (stucco, trim) = (hex(0xF7F2E6), hex(0xE2D6BE))
        // The front looks at the sea
        b.at(153, 0.14, -38, yaw: .pi / 2) {
            b.box(0, 0, 0, 27, 3, 11, stucco, Skin(.arches, 1.8, 3, seed: 91), top: hex(0xD8D0C0))
            b.box(0, 3, 0, 27.6, 0.3, 11.6, trim, under: true)
            b.box(0, 3.3, -0.6, 17, 7.6, 8.4, stucco, Skin(.punched, 1.15, 1.25, seed: 92), top: hex(0xC9C1B2))
            for s in [-1, 1] as [Float] { b.box(s * 9.6, 3.3, -0.4, 5.6, 6.2, 9, stucco, Skin(.punched, 1.15, 1.25, seed: 93), top: hex(0xC9C1B2)); b.box(s * 9.6, 9.5, -0.4, 6.1, 0.35, 9.5, trim, under: true); b.box(s * 9.6, 9.85, -0.4, 4.8, 0.5, 8, stucco) }
            b.box(0, 10.9, -0.6, 17.6, 0.4, 9, trim, under: true)
            b.box(0, 11.3, -0.4, 9, 1.1, 7, stucco, Skin(.punched, 1, 1.1, seed: 94), top: hex(0xC9C1B2))
            for x in [-5.4, -1.8, 1.8, 5.4] as [Float] { b.box(x, 3.3, 3.7, 0.5, 7.6, 0.3, trim) }
            b.box(0, 2.6, 6.2, 7, 0.24, 2.4, hex(0xC8A24A), under: true)
            b.beam(P3(0, 12.4, 0), P3(0, 14.6, 0), 0.1, white)
        }
        mass(Rect(148, -51, 158, -25), 9)
        lettering("COPACABANA PALACE", 158.9, 3.6, -38, size: 0.13, hex(0xC8A24A), Skin(.neon), yaw: .pi / 2)
        // The pool
        b.slab(Rect(148, -23.6, 159, -10), 0.17, hex(0xE6DCC6), Skin(.paving))
        b.slab(Rect(150, -21.6, 156.4, -12), 0.2, hex(0x45B4CE), Skin(.pool))
        for z in stride(from: Float(-22), to: -11, by: 1.9) { for x in [148.9, 157.8] as [Float] { add(.parasol, Instance(x, 0.17, z, tint: hex(0xF1EDE4))) } }
        for (x, z) in [(159, -52), (159, -46), (159, -30), (159, -24)] as [(Float, Float)] { palm(x, z, size: 1.7) }
        plaza(Rect(148.4, -23, 159, -10.6), 18, still: true, y: 0.18)
        light(160, -38, 13, P3(1, 0.85, 0.55))
        light(153, -17, 9, P3(0.5, 0.9, 1) * 0.8)
    }

    private func fort() {
        let c = P2(185, 141)
        b.cap(City.oval(c, 11, 11.6, square: 0.9, n: 28).map { P2(min($0.x, 194.6), $0.y) }, 0.06, Paint.grass, Skin(.grass))
        let shell = hex(0xE6DECB)
        // Casemate and its armoured domes
        let block = City.oval(P2(188, 142.6), 6.6, 8, square: 0.7, n: 32)
        b.prism(block, 0.05, 2.4, shell, Skin(.concrete), top: hex(0xCFC6B2), rounded: true)
        b.prism(City.oval(P2(188, 142.6), 5, 6.2, square: 0.7, n: 32), 2.4, 3.1, shell, top: hex(0xBDB4A0), rounded: true)
        for (x, z, s, yaw) in [(189, 146, 1, -0.7), (188, 139, 0.75, 0.2)] as [(Float, Float, Float, Float)] {
            b.at(x, 3.1, z, yaw: yaw, scale: s) {
                b.dome(0, 0, 0, 2.5, 1.5, 2.5, hex(0x6A7468), Skin(.concrete), n: 20, rows: 5)
                for dz in [-0.6, 0.6] as [Float] { b.beam(P3(1.4, 0.6, dz), P3(5.8, 1.1, dz), 0.44, hex(0x4A5248), end: 0.32) }
            }
        }
        mass(Rect(183, 136, 193, 149), 2)
        // Café under the trees and the gate
        b.box(177, 0.05, 135.6, 3, 2.6, 5, shell, Skin(.arches, 1.4, 2.6, seed: 95), top: hex(clay))
        for k in 0..<6 { add(.parasol, Instance(180.4 + Float(k % 2) * 1.8, 0.06, 131.4 + Float(k / 2) * 2, tint: hex(0xF1EDE4), scale: 1.1)) }
        for (x, z) in [(178, 146), (180, 150), (184, 151.4), (176, 141), (184, 131), (190, 131.6)] as [(Float, Float)] { palm(x, z, y: 0.05, size: 1.3) }
        b.beam(P3(182, 0, 144), P3(182, 6, 144), 0.12, white)
        for s in [Float(0), -0.02] { let q = [P3(182, 4.6, 144 + s), P3(184.4, 4.6, 144 + s), P3(184.4, 6, 144 + s), P3(182, 6, 144 + s)]; if s == 0 { b.quad(q[0], q[1], q[2], q[3], hex(0x2E9A57)) } else { b.quad(q[3], q[2], q[1], q[0], hex(0x2E9A57)) } }
        b.quad(P3(182.4, 5.3, 144.03), P3(183.2, 4.8, 144.03), P3(184, 5.3, 144.03), P3(183.2, 5.8, 144.03), hex(0xF2C230))
        plaza(Rect(177, 130, 184, 148), 24, y: 0.07)
        light(185, 134, 10, P3(1, 0.82, 0.52) * 0.8)
        light(180, 146, 9, P3(1, 0.82, 0.52) * 0.7)
        boulders([P2(196, 140), P2(196, 147), P2(192, 152), P2(186, 154.6), P2(179, 156.6)], 1.6)
        // Fishermen's boats at the end of Copacabana
        for k in 0..<5 { b.at(184.6 + Float(k) * 0.5, 0.05, 123 - Float(k) * 2, yaw: 0.2) { b.taper(Rect(-1.4, -0.4, 1.4, 0.4), Rect(-1.8, -0.55, 1.9, 0.55), 0, 0.6, hex(party[k]), top: hex(0xD8C79C)) } }
    }

    /// Rounded rocks awash.
    private func boulders(_ spots: [P2], _ size: Float) {
        for p in spots { for _ in 0..<3 { let r = size * random.range(0.6, 1.2); b.dome(p.x + random.range(-1.4, 1.4), level - 0.1, p.y + random.range(-1.4, 1.4), r * 1.2, r * random.range(0.7, 1.1), r, hex(random.pick([0x9A8D7E, 0x8A7E70, 0xA89A88])), Skin(.sand), n: 10, rows: 4) } }
    }

    private func arpoador() {
        let table: [P2] = [P2(0, 1), P2(0.4, 0.97), P2(0.66, 0.8), P2(0.84, 0.42), P2(1, 0)]
        for p in [Peak(159, 174, 11, 8, 4.4, seed: 2, table), Peak(152, 172, 6, 6, 2.6, seed: 5, table), Peak(166, 170, 5.6, 6, 2.8, seed: 3, table)] {
            for j in 0..<9 {
                for i in 0..<30 {
                    let q = [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)].map { p.at(-Float($0.0 % 30) / 30 * tau, Float($0.1) / 9) }
                    b.quad(q[0], q[1], q[2], q[3], granite(i * 2, j * 2, 2) * P3(1.12, 1.05, 0.96), Skin(.sand), normals: q.map { p.normal($0.x, $0.z) })
                }
            }
        }
        boulders([P2(150, 180), P2(155, 184), P2(162, 184.6), P2(169, 180), P2(172, 172), P2(173, 164)], 1.8)
        plaza(Rect(154.6, 171.6, 163, 176.4), 46, still: true, y: 4.26)
        plaza(Rect(141, 153, 156, 164), 26, y: 0.05)
        b.cap([P2(140, 165.4), P2(147, 167), P2(152, 164), P2(166, 162), P2(170, 154), P2(166, 149), P2(152, 160)], 0.05, Paint.grass, Skin(.grass))
        for _ in 0..<26 { tree(random.range(146, 168), random.range(159, 165), y: 0.05, size: 1.1, bloom: 0.2) }
        for (x, z) in [(148, 166), (151, 163), (146, 163.6)] as [(Float, Float)] { palm(x, z, y: 0.05, size: 1.5) }
        light(158, 166, 11, P3(1, 0.8, 0.5) * 0.8)
        light(158, 176, 9, P3(1, 0.85, 0.6) * 0.6)
    }

    // MARK: Lagoon and gardens

    private func lagoa() {
        lawn(Rect(9, 9, 98, 106))
        func bank(_ grow: Float) -> [P2] {
            (0..<96).map { i in
                let a = -Float(i) / 96 * tau
                let k = 1 + 0.07 * sinf(a * 2 + 0.6) + 0.055 * sinf(a * 3 - 1) + 0.025 * sinf(a * 7)
                return P2(53 + cosf(a) * (37 * k + grow), 57 + sinf(a) * (40.5 * k + grow))
            }
        }
        b.cap(bank(1), 0.18, hex(0xB9B09F), Skin(.concrete))
        b.cap(bank(0), 0.2, hex(0x3A7F86), Skin(.water))
        let track = bank(2.6)
        b.ribbon((track + [track[0]]).map { P3($0.x, 0.19, $0.y) }, 1.7, 0, hex(0xA9553F))
        for k in stride(from: 0, to: 96, by: 4) {
            let (p, q) = (track[k], track[(k + 4) % 96])
            for _ in 0..<2 { walks.append((P3(p.x, 0.2, p.y), P3(q.x, 0.2, q.y))) }
            add(.lamp, Instance(p.x, 0.16, p.y, scale: 1))
            light(p.x, p.y, 8, P3(1, 0.8, 0.5) * 0.7)
        }
        func wet(_ x: Float, _ z: Float, _ m: Float) -> Bool { City.inside(bank(m), x, z) }
        grove(Rect(11, 11, 96, 104), 0.085, size: 1.3, bloom: 0.09) { x, z in !wet(x, z, 4) }
        let edge = bank(5)
        for k in stride(from: 1, to: 96, by: 5) where Rect(11, 11, 96, 104).contains(edge[k].x, edge[k].y) { palm(edge[k].x, edge[k].y, size: 1.7) }
        // Club on its island
        b.cap(City.oval(P2(31, 66), 7, 4.4, square: 1, n: 28), 0.24, Paint.grass, Skin(.grass))
        b.box(20.6, 0.1, 66, 8, 0.4, 1.2, hex(0xC9C1B2), under: true)
        b.box(30, 0.24, 65.4, 7, 1.8, 3, white, Skin(.ribbon, 0.9, 0.9, seed: 97), top: hex(clay))
        for x in [26, 34.6, 36] as [Float] { palm(x, 67.4, y: 0.24, size: 1.1) }
        // Rowing lanes and the crews
        for (k, line) in [P3(70, 40, 0.5), P3(66, 52, 0.42), P3(44, 82, 0.1), P3(56, 86, 0.05)].enumerated() {
            b.at(line.x, 0.22, line.y, yaw: line.z) {
                b.taper(Rect(-3.4, -0.12, 3.4, 0.12), Rect(-3.8, -0.18, 3.8, 0.18), 0, 0.2, hex([0xE23B2E, 0xF6F3EA, 0x26282A, 0xF2C230][k]))
                for i in 0..<4 { let x = -2.1 + Float(i) * 1.4; for s in [-1, 1] as [Float] { b.beam(P3(x, 0.25, 0), P3(x - 0.5, 0.05, s * 1.7), 0.05, hex(0xD8C79C)); b.box(x - 0.52, 0.02, s * 1.75, 0.16, 0.05, 0.4, white) } }
            }
            for i in 0..<4 { let x = -2.1 + Float(i) * 1.4; add(.person, Instance(line.x + cosf(line.z) * x, 0.26, line.y - sinf(line.z) * x, yaw: line.z, tint: hex([0xC8281E, 0x1F1F22, 0x1F1F22, 0xF2C230][k]), scale: 0.95)) }
        }
        // Swans to pedal
        b.box(80.4, 0.2, 76, 6, 0.36, 1.4, hex(0xA08058), Skin(.shed), under: true)
        for (x, z, yaw) in [(76, 73.6, 0.4), (76.4, 78.4, -0.3), (73, 76, 2.8), (68, 71, 1.2), (71, 82, 4), (63, 76, 2.1), (60, 68, 5.4), (24, 48, 0.8), (29, 53, 3.6)] as [(Float, Float, Float)] {
            b.at(x, 0.2, z, yaw: yaw, scale: 1.35) {
                b.dome(0, 0, 0, 1.05, 0.62, 0.62, hex(0xF8F6F0), n: 12, rows: 4)
                b.beam(P3(0.8, 0.2, 0), P3(1.2, 1.3, 0), 0.24, hex(0xF8F6F0))
                b.beam(P3(1.15, 1.35, 0), P3(1.6, 1.25, 0), 0.26, hex(0xF8F6F0), end: 0.16)
                b.beam(P3(1.58, 1.25, 0), P3(1.85, 1.18, 0), 0.14, hex(0xE2762B))
                b.box(-0.2, 0.5, 0, 0.8, 0.3, 0.8, hex([0xD94F9A, 0x2F8FD0, 0xF2C230][Int(x) % 3]))
            }
        }
        // Capybaras at the edge
        for k in 0..<7 { let p = bank(-0.6 + Float(k % 3) * 1.3)[8 + k]; add(.capybara, Instance(p.x, 0.2, p.y, yaw: random.range(0, tau), scale: 1.5)) }
        // Christmas tree afloat
        let (tx, tz): (Float, Float) = (48, 58)
        b.cylinder(tx, 0.2, tz, 5.6, 5.6, 0.7, hex(0x55646E), n: 24)
        b.cylinder(tx, 0.9, tz, 4.7, 0.2, 14, hex(0x2F6B45), Skin(.leaf), n: 24)
        for k in 0..<13 {
            let (y, r) = (1.2 + Float(k) * 1.05, 4.85 * (1 - Float(k) / 13.6))
            for i in 0..<20 where (i + k) % 2 == 0 || k % 3 == 0 {
                let a = (Float(i) + Float(k) * 0.4) / 20 * tau
                b.box(tx + cosf(a) * r, y, tz + sinf(a) * r, 0.34, 0.34, 0.34, hex([0xF2C230, 0xE23B2E, 0x5FD0E8, 0xF6F3EA][(k + i / 5) % 4]), Skin(.neon), under: true)
            }
        }
        b.dome(tx, 15, tz, 0.7, 0.9, 0.7, gold, Skin(.neon), n: 8, rows: 3)
        light(tx, tz, 16, P3(0.5, 1, 0.65))
        mass(Rect(tx - 2, tz - 2, tx + 2, tz + 2), 9)
        // Kiosks, courts, skaters and the helipad
        for (x, z) in [(17, 26), (90, 88), (16, 90), (91, 24), (60, 101.6)] as [(Float, Float)] { kiosk(P2(x, z)) }
        b.slab(Rect(82, 96, 93, 103), 0.19, hex(0x2F6F9E)); b.slab(Rect(82.6, 96.6, 92.4, 102.4), 0.2, hex(0xC65A3A)); b.slab(Rect(87.4, 96.6, 87.6, 102.4), 0.21, white)
        b.cylinder(90, 0.17, 14, 2.4, 2.4, 0.1, hex(0x8D8F8E), n: 24, top: hex(0x5C6A66))
        helipads.append(P3(90, 0.3, 14))
        sailing([P2(40, 34), P2(56, 30), P2(72, 34), P2(74, 48), P2(60, 44), P2(42, 42)], 0.2, .sail, speed: 0.5, every: 50)
        for x in [20, 88] as [Float] { plaza(Rect(x - 6, 92, x + 6, 103), 22) }
        plaza(Rect(12, 11, 34, 22), 22)
        plaza(Rect(80, 11, 96, 24), 16)
    }

    private func botanical() {
        let r = Rect(-91, 61, -1, 106)
        lawn(r)
        let path = hex(0xD8C7A0)
        b.slab(Rect(r.x0, 82.3, r.x1, 85.7), 0.185, path, Skin(.sand))
        for x in [-52, -20] as [Float] { b.slab(Rect(x - 1.1, r.z0, x + 1.1, r.z1), 0.18, path, Skin(.sand)) }
        // Avenue of imperial palms
        for x in stride(from: Float(-88), to: -2, by: 4.3) where abs(x + 52) > 3 { for z in [81.2, 86.8] as [Float] { palm(x, z, size: 2.7) } }
        // Fountain of the muses
        b.cylinder(-52, 0.17, 84, 3.4, 3.4, 0.5, hex(0x5A6A5E), n: 24, roof: Skin(.pool))
        for (r0, y) in [(1.7, 1.8), (1.1, 2.9), (0.6, 3.8)] as [(Float, Float)] { b.cylinder(-52, y - 1.1, 84, 0.3, 0.24, 1.1, hex(0x4E6256), n: 10); b.cylinder(-52, y, 84, r0 * 0.6, r0, 0.25, hex(0x4E6256), n: 18, roof: Skin(.pool)) }
        b.cylinder(-52, 4, 84, 0.12, 0.03, 1.4, white, Skin(.jet, 9, 9), n: 6)
        // Lake of giant water lilies
        let lake = (0..<40).map { i -> P2 in let a = -Float(i) / 40 * tau; let k = 1 + 0.14 * sinf(a * 2) + 0.08 * sinf(a * 5); return P2(-33 + cosf(a) * 11 * k, 96 + sinf(a) * 5.4 * k) }
        b.cap(lake, 0.2, hex(0x3E6E5C), Skin(.water))
        for _ in 0..<44 {
            let (x, z, s) = (random.range(-43, -23), random.range(91, 101), random.range(0.5, 0.95))
            if !City.inside(lake, x, z) || !City.inside(lake, x + s, z + s) || !City.inside(lake, x - s, z - s) { continue }
            b.cylinder(x, 0.21, z, s, s * 1.06, 0.12, hex(0x6F9A3E), n: 12, top: hex(0x8DB84E))
            if random.chance(0.3) { b.dome(x + s * 0.7, 0.3, z + s * 0.7, 0.24, 0.32, 0.24, hex(0xE88FB4), Skin(.flower), n: 7, rows: 2) }
        }
        // Glasshouse of orchids
        b.at(-76, 0.17, 71) {
            b.cylinder(0, 0, 0, 5, 5, 2.6, hex(0xBFD6D8), Skin(.glassroof, 0.8, 1.3), n: 8, faceted: true)
            b.cylinder(0, 2.6, 0, 5.3, 2, 2, hex(0xBFD6D8), Skin(.glassroof, 0.8, 1), n: 8, faceted: true)
            b.cylinder(0, 4.6, 0, 2, 0.1, 1.2, white, n: 8, faceted: true)
            b.box(-7.4, 0, 0, 6, 2.2, 4, hex(0xBFD6D8), Skin(.glassroof, 0.8, 1.1), top: white)
            b.box(7.4, 0, 0, 6, 2.2, 4, hex(0xBFD6D8), Skin(.glassroof, 0.8, 1.1), top: white)
        }
        mass(Rect(-86, 68, -66, 74), 3)
        // Gate of the old powder mill
        b.box(-9, 0.17, 70, 9, 4, 1.6, hex(0xEFE6CF), Skin(.arches, 3, 4, seed: 98))
        b.gable(-9, 4.17, 70, 9.6, 1.6, 2, white, ends: white)
        for (k, tint) in [0xE23B2E, 0xF2C230, 0x8E6BB8].enumerated() {
            for i in 0..<14 { let a = Float(i) / 14 * tau; b.dome(-66 + cosf(a) * (1.2 + Float(k) * 1.1), 0.18, 97 + sinf(a) * (1.2 + Float(k) * 1.1), 0.42, 0.42, 0.42, hex(tint), Skin(.flower), n: 6, rows: 2) }
        }
        grove(r.grown(-1.6), 0.095, size: 1.5, bloom: 0.08) { x, z in
            abs(z - 84) > 4.4 && abs(x + 52) > 2.2 && abs(x + 20) > 2.2 && !Rect(-88, 66, -64, 77).contains(x, z) && !Rect(-46, 89, -20, 103).contains(x, z) && simd_distance(P2(x, z), P2(-66, 97)) > 5 && !Rect(-15, 67, -3, 76).contains(x, z)
        }
        for k in 0..<4 { walks.append((P3(-88, 0.2, 83.4 + Float(k) * 0.4), P3(-4, 0.2, 83.4 + Float(k) * 0.4))) }
        plaza(Rect(-88, 82.6, -4, 85.4), 40)
        for x in stride(from: Float(-84), to: -4, by: 14) { light(x, 84, 8, P3(1, 0.82, 0.55) * 0.5) }
        light(-76, 76, 9, P3(0.8, 1, 0.85) * 0.6)
    }

    private func parqueLage() {
        let r = Rect(-41, 9, -1, 51)
        lawn(r)
        let (wall, trim) = (hex(0xE9D7AE), hex(0xF8F2E2))
        // Mansion around its pool
        let court = Rect(-27.4, 22.4, -14.6, 33.6)
        for rect in [Rect(-32, 33.6, -10, 37.6), Rect(-32, 18.4, -10, 22.4), Rect(-32, 22.4, -27.4, 33.6), Rect(-14.6, 22.4, -10, 33.6)] {
            b.box(rect.cx, 0.17, rect.cz, rect.w, 5, rect.d, wall, Skin(.arches, 1.7, 2.5, seed: 101))
            b.box(rect.cx, 5.17, rect.cz, rect.w + 0.3, 0.3, rect.d + 0.3, trim, top: hex(0xC46A48), roof: Skin(.tile), under: true)
        }
        for (rect, grow) in [(Rect(-32, 18.4, -10, 37.6), Float(0)), (court, 0.4)] {
            let q = rect.grown(grow)
            for (x, z, w, d) in [(q.cx, q.z0, q.w, 0.3), (q.cx, q.z1, q.w, 0.3), (q.x0, q.cz, 0.3, q.d), (q.x1, q.cz, 0.3, q.d)] as [(Float, Float, Float, Float)] { b.box(x, 5.47, z, w, 0.7, d, trim) }
        }
        for (x, z) in [(-31, 19.4), (-11, 19.4), (-31, 36.6), (-11, 36.6)] as [(Float, Float)] { b.box(x, 5.4, z, 2.8, 2.2, 2.8, wall, Skin(.arches, 1.3, 2, seed: 104)); b.gable(x, 7.6, z, 3.4, 1.2, 3.4, hex(0xC46A48), Skin(.tile), hip: 1.6) }
        b.slab(court, 0.2, hex(0xE0D5BC), Skin(.paving))
        b.slab(Rect(-24.6, 24.8, -17.4, 31.2), 0.24, hex(0x2FA59A), Skin(.pool))
        for x in stride(from: court.x0 + 0.6, through: court.x1, by: 1.95) { b.cylinder(x, 0.2, court.z0 + 1, 0.2, 0.18, 4.4, trim, n: 8) }
        // Portico
        b.box(-21, 0.17, 38.8, 8, 3.8, 2.6, wall, Skin(.arches, 2.6, 3.8, seed: 102), top: trim)
        for k in 0..<5 { b.cylinder(-24.6 + Float(k) * 1.8, 0.17, 40.4, 0.26, 0.23, 3.8, trim, n: 8) }
        b.box(-21, 3.97, 39.6, 8.6, 0.4, 2.4, trim, under: true)
        mass(Rect(-32, 18.4, -10, 37.6), 4)
        b.slab(Rect(-22.6, 40.6, -19.4, 50.2), 0.19, hex(0xD8C7A0), Skin(.sand))
        b.cylinder(-21, 0.17, 45, 2.4, 2.4, 0.4, stone, n: 18, roof: Skin(.pool))
        b.cylinder(-21, 0.5, 45, 0.1, 0.03, 1.5, white, Skin(.jet, 9, 9), n: 6)
        for z in [42, 48.6] as [Float] { for x in [-25, -17] as [Float] { palm(x, z, size: 2.2) } }
        // Grotto and paths into the forest
        for (x, z) in [(-37, 40), (-35.6, 37.6), (-38, 36.6)] as [(Float, Float)] { b.dome(x, 0.1, z, 1.8, 1.9, 1.5, hex(0x8C8378), Skin(.sand), n: 10, rows: 4) }
        grove(r.grown(-1.4), 0.2, size: 1.6, bloom: 0.03) { x, z in !Rect(-34.4, 16.6, -7.6, 41.4).contains(x, z) && !(z > 38 && abs(x + 21) < 5.4) }
        plaza(Rect(-26.6, 23.4, -15.4, 32.8), 30, still: true, y: 0.22)
        plaza(Rect(-28, 41, -14, 50), 18)
        light(-21, 28, 10, P3(0.7, 1, 0.9) * 0.7)
        light(-21, 42, 10, P3(1, 0.8, 0.5) * 0.8)
    }

    private func jockey() {
        let r = Rect(-91, 118, -1, 151)
        lawn(r)
        let c = P2(-46, 137)
        for (e, color, skin) in [(Float(0), hex(0x6FA044), Style.pitch), (-3.6, hex(0xF0ECE2), .plain), (-3.8, hex(0xB98A5C), .sand), (-6.6, hex(0xF0ECE2), .plain), (-6.8, hex(0x86AC52), .grass)] as [(Float, P3, Style)] {
            b.cap(City.oval(c, 41.6 + e, 12.4 + e, square: 0.82, n: 80), 0.19 + abs(e) * 0.004, color, Skin(skin))
        }
        // White stands with their marquees
        for (x, w) in [(-72, 18), (-49, 22), (-26, 18)] as [(Float, Float)] {
            b.box(x, 0.17, 120.6, w, 3.6, 3.4, hex(0xF3EDDD), Skin(.arches, 1.6, 1.8, seed: 103), top: hex(0xD8D0C0))
            for k in 0..<4 { b.box(x, 0.17, 122.6 + Float(k) * 0.6, w, 1.8 - Float(k) * 0.4, 0.62, stone, top: hex(0xC9B894), roof: Skin(.seats)) }
            b.quad(P3(x - w / 2, 5.4, 125), P3(x + w / 2, 5.4, 125), P3(x + w / 2, 4.6, 119), P3(x - w / 2, 4.6, 119), white)
            b.quad(P3(x + w / 2, 5.1, 125), P3(x - w / 2, 5.1, 125), P3(x - w / 2, 4.4, 119), P3(x + w / 2, 4.4, 119), white * 0.8)
            b.quad(P3(x - w / 2, 5.1, 125), P3(x + w / 2, 5.1, 125), P3(x + w / 2, 5.4, 125), P3(x - w / 2, 5.4, 125), hex(0xC8281E))
            for dx in stride(from: x - w / 2 + 1, through: x + w / 2, by: 4) { b.beam(P3(dx, 1.6, 122.4), P3(dx, 5, 123.6), 0.18, white) }
            plaza(Rect(x - w / 2, 125, x + w / 2, 126), 14, still: true)
        }
        mass(Rect(-82, 119, -16, 123), 3)
        // A race on the far straight
        for k in 0..<9 {
            let p = c + P2(-14 + Float(k) * 1.9 + Float(k % 2) * 0.7, 6.5 + Float(k * 5 % 3) * 0.75)
            b.at(p.x, 0.22, p.y, scale: 1.15) {
                b.box(0, 0.42, 0, 1, 0.4, 0.34, hex([0x6A4226, 0x8A5A34, 0x3A2A20][k % 3]), under: true)
                b.beam(P3(0.45, 0.7, 0), P3(0.85, 1.15, 0), 0.24, hex([0x6A4226, 0x8A5A34, 0x3A2A20][k % 3]))
                for x in [-0.4, 0.4] as [Float] { b.beam(P3(x, 0.45, 0.1), P3(x * 1.5, 0, 0.1), 0.1, dark); b.beam(P3(x, 0.45, -0.1), P3(x * 1.2, 0, -0.1), 0.1, dark) }
                b.box(-0.05, 0.82, 0, 0.3, 0.42, 0.26, hex(party[k % party.count]))
            }
        }
        b.box(-18, 0.2, 146.6, 5, 2.2, 0.4, dark, Skin(.led, 0.44, 0.44))
        for x in stride(from: Float(-88), to: -2, by: 5) { tree(x, 150, size: 1.1, bloom: 0.2) }
        for (x, z) in [(-88.6, 120), (-85, 121), (-12, 120), (-8, 121.6), (-4, 120)] as [(Float, Float)] { tree(x, z, size: 1.4, bloom: 0.1) }
        for q in [P2(-60, 137), P2(-46, 138), P2(-32, 136)] { b.cap(City.oval(q, 4, 1.8, square: 1, n: 20), 0.225, hex(0x4B8A7A), Skin(.water)); tree(q.x + 4.6, q.y, size: 0.9) }
        for x in [-76, -58, -40, -22] as [Float] { light(x, 127, 13, P3(1, 0.92, 0.72) * 0.75); light(x, 146, 11, P3(1, 0.92, 0.72) * 0.6) }
    }

    private func catete() {
        let r = Rect(9, -61, 51, -8)
        lawn(r)
        let (rose, marble) = (hex(0xCFA98C), hex(0xEDE4D2))
        b.at(30, 0.14, -17) {
            b.box(0, 0, 0, 20, 2.8, 11, hex(0xB9AFA0), Skin(.arches, 1.8, 2.8, seed: 111))
            b.box(0, 2.8, 0, 20.4, 0.3, 11.4, marble, under: true)
            b.box(0, 3.1, 0, 20, 5.8, 11, rose, Skin(.arches, 1.8, 2.9, seed: 112), top: hex(0xA9A399))
            for x in stride(from: Float(-10), through: 10, by: 3.6) { for z in [-5.5, 5.5] as [Float] { b.box(x, 3.1, z, 0.44, 5.8, 0.3, marble) } }
            for y in [5.9, 8.9] as [Float] { b.box(0, y, 0, 20.5, 0.34, 11.5, marble, under: true) }
            b.box(0, 9.24, 0, 19.4, 0.8, 10.4, marble, top: hex(0xA9A399))
            b.box(0, 10, 0, 6, 1, 4, hex(0x9FC0C6), Skin(.glassroof, 0.8, 1))
            b.box(0, 0, 5.7, 3, 2.6, 0.3, hex(0x4A3528))
            // Eagles along the parapet
            for x in [-9.4, -4.7, 0, 4.7, 9.4] as [Float] {
                b.box(x, 10, 5, 0.7, 0.5, 0.7, marble)
                b.beam(P3(x, 10.5, 5), P3(x, 11.5, 5.2), 0.4, hex(0x5A4A32), end: 0.26)
                for s in [-1, 1] as [Float] { plate(s > 0 ? [P2(x + 0.1, 10.8), P2(x + 1.2, 11.2), P2(x + 1.6, 12.2), P2(x + 0.1, 11.5)] : [P2(x - 0.1, 11.5), P2(x - 1.6, 12.2), P2(x - 1.2, 11.2), P2(x - 0.1, 10.8)], 4.9, 5.05, hex(0x5A4A32)) }
            }
        }
        mass(Rect(20, -22, 40, -12), 9)
        // Garden behind, with its lake and palms
        b.slab(Rect(29, -60, 31, -23), 0.19, hex(0xD8C7A0), Skin(.sand))
        b.cap(City.curve([P2(18, -40), P2(26, -36), P2(42, -40), P2(44, -48), P2(34, -46), P2(20, -50), P2(14, -46), P2(18, -40)]).dropLast(), 0.21, hex(0x3C7C86), Skin(.water))
        b.box(30, 0.2, -43, 2.4, 0.5, 9, hex(0xC9C1B2), under: true)
        for z in stride(from: Float(-58), to: -24, by: 4) { for x in [26.8, 33.2] as [Float] where abs(z + 42) > 5 { palm(x, z, size: 2.1) } }
        grove(r.grown(-1.6), 0.09, size: 1.5, bloom: 0.06) { x, z in !(z > -25 && x > 17 && x < 43) && !(z > -52 && z < -34) && abs(x - 30) > 5 }
        plaza(Rect(12, -10.6, 49, -8.6), 26)
        plaza(Rect(14, -58, 46, -26), 24)
        light(30, -9, 13, P3(1, 0.82, 0.52) * 0.9)
        light(30, -42, 13, P3(1, 0.82, 0.55) * 0.6)
    }

    // MARK: Hills of the south and the forest

    private func cantagaloHill() {
        lawn(Rect(109.5, 61, 137, 106))
        mountain(cantagalo, n: 48, rings: 12, bare: 0.42)
        hillside([cantagalo], Rect(111, 66, 136, 105), painted: 0.55, below: 14) { x, z in x + z > 205 || z > 90 }
        canopy([cantagalo], Rect(110, 62, 136, 105), 160, bare: 0.42) { x, y, z in !(x + z > 203 || z > 89) || y > 14.4 }
        // Lift between the avenue and the hill
        for x in [113, 115.4] as [Float] { b.box(x, 0.14, 104, 1.7, 13.4, 1.7, hex(0xDDE5E6), Skin(.curtain, 0.85, 1, seed: 113)); b.box(x, 13.5, 104, 1.9, 0.4, 1.9, hex(0xE2762B)) }
        b.box(114.2, 12.4, 104, 5, 0.3, 2.6, white, under: true)
        b.beam(P3(115, 12.5, 103), P3(119, 12.4, 91), 1.1, white)
        light(114, 105, 8, P3(1, 0.8, 0.5) * 0.8)
    }

    private func doisIrmaos() {
        mountain(elder, n: 100, rings: 26, bare: 0.52, crown: 0.95)
        mountain(younger, n: 76, rings: 20, bare: 0.52, crown: 0.94)
        let slope = Peak(-120, 146, 20, 13, 15, seed: 2, lean: P2(-4, -2), hump)
        mountain(slope, n: 48, rings: 10, bare: 0.2)
        func home(_ x: Float, _ z: Float) -> Bool { slope.y(x, z) > ground([elder, younger], x, z) + 0.4 && z > 136 }
        hillside([slope], Rect(-141, 132, -101, 160.5), painted: 0.5, below: 14.6, keep: home)
        canopy([elder, younger, slope], Rect(-180, 106, -102, 172), 900, bare: 0.52, bloom: 0.015) { x, y, z in !home(x, z) && y < 47 }
        light(-138, 158, 20, P3(1, 0.86, 0.68) * 0.4)
        light(-114, 130, 14, P3(1, 0.86, 0.68) * 0.35)
        light(-116, 158, 12, P3(1, 0.7, 0.36) * 0.8)
        light(-122, 164, 12, P3(1, 0.7, 0.36) * 0.8)
        // Round hotel and the lookout of Leblon
        b.cylinder(-191, 0.05, 157, 7, 7, 1.6, white, n: 32)
        b.cylinder(-191, 1.65, 157, 4.8, 4.8, 21, hex(0x4C6470), Skin(.curtain, 0.9, 1, seed: 114), n: 32, top: hex(0x9B968C))
        for k in 0...7 { b.cylinder(-191, 1.6 + Float(k) * 3, 157, 5, 5, 0.22, hex(0xB9C2C4), n: 32) }
        b.cylinder(-172, 0, 178, 2.4, 2.6, 1.6, hex(0xB5AA9A), Skin(.concrete), n: 16, top: hex(0xD6CEBF))
        boulders([P2(-186, 180), P2(-178, 181), P2(-168, 182), P2(-158, 182), P2(-148, 181), P2(-138, 179), P2(-128, 176.6), P2(-118, 173)], 1.9)
        // Wings in the wind
        for (k, line) in [[P2(-196, 130), P2(-176, 168), P2(-150, 186), P2(-120, 184), P2(-104, 172)], [P2(-210, 150), P2(-188, 180), P2(-160, 194), P2(-128, 190), P2(-100, 176)]].enumerated() {
            let run = City.curve(line)
            for (i, share) in [0.2, 0.52, 0.84].enumerated() {
                let p = run[Int(Double(run.count - 1) * share)]
                glider(P3(p.x, 44 - Float(i) * 9 + Float(k) * 5, p.y), yaw: 0.5 - Float(i) * 0.4, party[(k * 3 + i) % party.count])
            }
        }
    }

    private func glider(_ p: P3, yaw: Float, _ tint: Int) {
        b.at(p.x, p.y, p.z, yaw: yaw, scale: 1.4) {
            for s in [-1, 1] as [Float] {
                let q = [P3(1.1, 0, 0), P3(-0.7, 0.34, s * 2.6), P3(-0.9, 0.3, s * 2.4), P3(-0.5, 0.1, 0)]
                for w in [q, q.reversed()] { b.quad(w[0], w[1], w[2], w[3], hex(tint) * (s > 0 ? 1 : 0.88)) }
                b.beam(P3(0.1, -0.7, 0), P3(0, 0.1, s * 1.2), 0.04, dark)
            }
            b.beam(P3(0.5, -0.6, 0), P3(-0.9, -0.55, 0), 0.24, dark)
        }
    }

    private func tijucaForest() {
        lawn(Rect(-201, 8, -101, 152))
        b.slab(Rect(-300, 60, -201, 178), 0.05, hex(forest[0]), Skin(.grass))
        for p in tijuca { mountain(p, n: 56, rings: 12, bare: 0.3) }
        let region = Rect(-200, 10, -102, 118)
        let vista = P2(-119, 34)
        let fall = (0...9).map { tijuca[1].at(0.86, 0.36 + Float($0) * 0.071) }
        canopy(tijuca, region, 2500, bare: 0.3, size: 1.5, bloom: 0.02) { x, _, z in
            let d = P2(x, z) - vista
            return simd_length(d) > 7.6 && !(d.x + d.y > 0 && abs(d.x - d.y) < 9 && simd_length(d) < 13) && !fall.contains { simd_distance(P2($0.x, $0.z), P2(x, z)) < 2.6 }
        }
        grove(region, 0.09, size: 1.4, bloom: 0.02) { x, z in self.ground(tijuca + [elder, younger], x, z) < 0.3 }
        // Chinese pavilion with bamboo eaves
        let top: Float = 13.4
        b.cylinder(vista.x, top - 4, vista.y, 7, 6.4, 4.3, hex(0xB5AA9A), Skin(.concrete), n: 18, top: hex(0xD6CEBF), roof: Skin(.paving))
        b.at(vista.x, top + 0.3, vista.y, scale: 1.6) {
            let (jade, red) = (hex(0x3E8F78), hex(0xC8452E))
            for k in 0..<6 { let a = Float(k) / 6 * tau; b.beam(P3(cosf(a) * 2.6, 0, sinf(a) * 2.6), P3(cosf(a) * 2.6, 3.2, sinf(a) * 2.6), 0.3, red, Skin(.flood)) }
            for (r0, r1, y, h) in [(3.8, 2.2, 3.1, 1.1), (2.7, 0.2, 5, 1.7)] as [(Float, Float, Float, Float)] {
                b.cylinder(0, y, 0, r0, r1, h, jade, Skin(.tile), n: 6, faceted: true)
                b.cylinder(0, y - 0.1, 0, r0, r0, 0.14, gold, n: 6, faceted: true)
                for k in 0..<6 { let a = Float(k) / 6 * tau; b.beam(P3(cosf(a) * r0, y, sinf(a) * r0), P3(cosf(a) * (r0 + 0.8), y + 0.7, sinf(a) * (r0 + 0.8)), 0.24, gold, end: 0.1) }
            }
            b.cylinder(0, 4.2, 0, 1.8, 1.8, 0.9, red, Skin(.lantern), n: 6, faceted: true)
            for k in 0..<12 { let a = Float(k) / 12 * tau; b.box(cosf(a) * 4, 0.1, sinf(a) * 4, 0.2, 0.3, 0.2, hex(0xFFE2A0), Skin(.neon)) }
            b.cylinder(0, 6.6, 0, 0.24, 0.04, 1.2, gold, n: 8)
        }
        plaza(Rect(-123.4, 30, -114.6, 38.6), 22, still: true, y: top + 0.34)
        light(-119, 36, 10, P3(1, 0.8, 0.5) * 0.9)
        // Waterfall and its pool
        for (p, q) in zip(fall, fall.dropFirst()) {
            let across = P3(0.65, 0, -0.76) * 0.95
            let up = P3(0.2, 0.4, 0.2)
            for (k, tint) in [0xE4F1F4, 0xFFFFFF, 0xD3E8EE].enumerated() { let (l, r) = (across * (Float(k) * 2 / 3 - 1), across * (Float(k + 1) * 2 / 3 - 1)); b.quad(q + l + up, q + r + up, p + r + up, p + l + up, hex(tint)) }
        }
        for (k, p) in fall.enumerated() { for s in [-1, 1] as [Float] where (k + Int(s)) % 3 != 0 { let c = p + P3(0.65, 0, -0.76) * s * random.range(1.4, 2.4); b.dome(c.x, c.y - 0.5, c.z, random.range(0.8, 1.7), random.range(0.8, 1.7), random.range(0.8, 1.5), hex(random.pick([0x8C8378, 0x7E766C, 0x9A9086])), Skin(.sand), n: 8, rows: 3) } }
        let foot = fall[9]
        b.cap(City.oval(P2(foot.x + 1.8, foot.z + 1.8), 3.6, 3, square: 1, n: 24), 0.2, hex(0x3C8C8E), Skin(.water))
        // Flat-topped rock over the ocean, in the haze
        mountain(Peak(-236, 142, 34, 30, 62, seed: 2.4, [P2(0, 0.97), P2(0.24, 1), P2(0.33, 0.9), P2(0.4, 0.62), P2(0.62, 0.3), P2(0.84, 0.08), P2(1, 0)]), n: 48, rings: 16, bare: 0.6)
        mountain(Peak(-214, 108, 30, 28, 34, seed: 5.4, hump), n: 40, rings: 10, bare: 0.5)
        canopy([Peak(-214, 108, 30, 28, 34, seed: 5.4, hump)], Rect(-244, 80, -202, 136), 260, bare: 0.5, size: 1.5)
    }

    // MARK: Across the water

    private func horizon() {
        // Rock of Leme
        mountain(Peak(178, -79, 10.5, 11, 13, seed: 1.8, [P2(0, 1), P2(0.3, 0.94), P2(0.6, 0.72), P2(0.85, 0.32), P2(1, 0)]), n: 44, rings: 10, bare: 0.66, crown: 0.8)
        canopy([Peak(178, -79, 10.5, 11, 13, seed: 1.8, [P2(0, 1), P2(0.3, 0.94), P2(0.6, 0.72), P2(0.85, 0.32), P2(1, 0)])], Rect(168, -90, 188, -68), 90, bare: 0.66, size: 1)
        b.beam(P3(178, 12.6, -79), P3(178, 17, -79), 0.12, white)
        boulders([P2(189, -72), P2(190, -80), P2(184, -90), P2(161, -112), P2(161, -128), P2(153, -141), P2(137, -145)], 1.8)
        // Long bridge over the bay
        let deck = [P3(-300, 5, -222), P3(-200, 5, -224), P3(-110, 6, -230), P3(-60, 11, -234), P3(-10, 13, -236), P3(40, 11, -236), P3(90, 6, -236), P3(200, 5, -238), P3(330, 5, -240)]
        drive(deck, 5, traffic: 0.12, deck: 1, lamps: false)
        for (p, q) in zip(deck, deck.dropFirst()) {
            let n = Int(simd_distance(p, q) / 13)
            for k in 0..<n { let c = mix(p, q, (Float(k) + 0.5) / Float(n)); b.box(c.x, level - 1, c.z, 1.6, c.y - level, 3.4, hex(0xC9C4B8)) }
        }
        // Hills of the far shore and islands off the beach
        for (x, z, r, h, s) in [(-40, -300, 60, 20, 1), (60, -306, 60, 28, 3), (150, -300, 54, 22, 5), (230, -290, 50, 30, 2), (-150, -310, 60, 16, 4)] as [(Float, Float, Float, Float, Float)] { hill(x, z, r, r * 0.6, h, s, colors: forest) }
        for (x, z, r, h) in [(-34, 238, 14, 8), (-8, 246, 9, 5), (24, 242, 11, 6.5)] as [(Float, Float, Float, Float)] {
            let p = Peak(x, z, r, r * 0.6, h, seed: x, [P2(0, 1), P2(0.4, 0.9), P2(0.75, 0.5), P2(1, 0)])
            mountain(p, n: 28, rings: 7, bare: 0.8)
        }
    }
}

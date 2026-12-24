import Foundation
import simd

/// Meshes for everything that repeats. Vehicles and animals face +x.
enum Props {
    static func mesh(_ prop: Prop) -> Builder {
        let b = Builder()
        switch prop {
        case .roundTree: tree(b, trunk: 1.1, [(0, 1.55, 0, 0.95, 0.9), (0.5, 1.3, 0.3, 0.62, 0.58), (-0.4, 1.35, -0.4, 0.6, 0.55)])
        case .wideTree: tree(b, trunk: 1.2, [(0, 1.65, 0, 1.25, 0.62), (0.7, 1.45, -0.4, 0.8, 0.5), (-0.7, 1.5, 0.45, 0.85, 0.52)])
        case .tallTree: tree(b, trunk: 1, [(0, 1.45, 0, 0.72, 0.85), (0.1, 2.25, 0.05, 0.56, 0.75), (-0.05, 2.95, 0, 0.32, 0.5)])
        case .palm: palm(b)
        case .lamp:
            let steel = hex(0x5E6466)
            b.beam(P3(0, 0, 0), P3(0, 1.9, 0), 0.07, steel)
            b.beam(P3(0, 1.88, 0), P3(0, 2.02, -0.62), 0.055, steel)
            b.box(0, 1.98, -0.72, 0.13, 0.06, 0.32, hex(0xFFE2B0), Skin(.lantern), top: steel, under: true)
        case .signal:
            let steel = hex(0x3B3F40)
            b.beam(P3(0, 0, 0), P3(0, 1.5, 0), 0.07, steel)
            b.box(0, 1.35, 0, 0.17, 0.5, 0.17, steel)
            b.box(0, 1.5, 0, 0.2, 0.2, 0.2, P3(1, 1, 1), Skin(.signal))
        case .stall:
            for p in [P2(-0.6, -0.5), P2(0.6, -0.5), P2(0.6, 0.5), P2(-0.6, 0.5)] { b.beam(P3(p.x, 0, p.y), P3(p.x, 1.05, p.y), 0.05, hex(0x8D8D88)) }
            b.gable(0, 1.05, 0, 1.5, 0.34, 1.3, P3(1, 1, 1), Skin(.stripe), ends: P3(1, 1, 1))
            b.box(0, 0, 0.12, 1.2, 0.48, 0.6, hex(0xE3DCCB), top: hex(0xD98A3A))
            for (x, c) in [(-0.4, 0x4F9A45), (0, 0xD8392B), (0.4, 0xF0B72E)] as [(Float, Int)] { b.box(x, 0.48, 0.12, 0.3, 0.1, 0.45, hex(c)) }
        case .kite:
            let c = P3(1, 1, 1)
            for z in [0, 0.01] as [Float] {
                let q = [P3(0, 0, z), P3(0.42, 0.55, z), P3(0, 0.95, z), P3(-0.42, 0.55, z)]
                if z > 0 { b.quad(q[0], q[1], q[2], q[3], c, Skin(.paint)) } else { b.quad(q[3], q[2], q[1], q[0], c, Skin(.paint)) }
            }
            for k in 0..<6 {
                let (a, e) = (Float(k) * 0.28, Float(k + 1) * 0.28)
                b.beam(P3(0.14 * sinf(a * 3), -a, 0), P3(0.14 * sinf(e * 3), -e, 0), 0.06, c, Skin(.paint))
            }
            b.beam(P3(0, 0.4, 0), P3(3, -11, 2.4), 0.02, hex(0xEDE9DF))
        case .capybara:
            let fur = hex(0x7A5532)
            b.box(0, 0.09, 0, 0.36, 0.2, 0.18, fur)
            b.box(0.23, 0.18, 0, 0.17, 0.13, 0.12, fur * 0.92)
            for q in [P2(-0.13, -0.06), P2(0.13, -0.06), P2(0.13, 0.06), P2(-0.13, 0.06)] { b.box(q.x, 0, q.y, 0.05, 0.1, 0.05, fur * 0.7) }
        case .vulture:
            let c = hex(0x1B1B1D)
            b.box(0, 0, 0, 0.42, 0.08, 0.1, c, under: true)
            for s in [-1, 1] as [Float] {
                let q = [P3(-0.12, 0.05, 0), P3(0.14, 0.05, 0), P3(0.04, 0.16, s * 0.75), P3(-0.12, 0.16, s * 0.75)]
                b.quad(q[0], q[1], q[2], q[3], c)
                b.quad(q[3], q[2], q[1], q[0], c)
            }
        case .car: car(b, length: 1.02, height: 0.33, cabin: (-0.36, 0.2), wagon: false)
        case .van: car(b, length: 1.12, height: 0.42, cabin: (-0.5, 0.3), wagon: true)
        case .bus: bus(b)
        case .moto:
            b.box(0, 0.07, 0, 0.44, 0.12, 0.08, P3(1, 1, 1), Skin(.paint))
            for x in [-0.18, 0.18] as [Float] { b.box(x, 0, 0, 0.13, 0.13, 0.05, hex(0x151515)) }
            b.box(-0.02, 0.18, 0, 0.13, 0.22, 0.15, hex(0x2C3036))
            b.box(0, 0.4, 0, 0.12, 0.12, 0.12, P3(1, 1, 1), Skin(.paint))
            b.box(-0.2, 0.19, 0, 0.18, 0.19, 0.19, hex(0xD63A2C))
            b.box(0.23, 0.13, 0, 0.03, 0.06, 0.06, P3(1, 1, 1), Skin(.head))
            b.box(-0.3, 0.14, 0, 0.03, 0.05, 0.06, hex(0x801010), Skin(.tail))
        case .person:
            b.box(0, 0, 0.035, 0.05, 0.16, 0.05, hex(0x2F3542))
            b.box(0, 0, -0.035, 0.05, 0.16, 0.05, hex(0x2F3542))
            b.box(0, 0.16, 0, 0.08, 0.16, 0.14, P3(1, 1, 1), Skin(.paint))
            b.box(0, 0.33, 0, 0.075, 0.09, 0.075, hex(0x9A6A4A), top: hex(0x2A1D16))
        case .umbrella:
            b.beam(P3(0, 0.2, 0), P3(0, 0.52, 0), 0.015, hex(0x333333))
            b.cylinder(0, 0.46, 0, 0.25, 0, 0.1, P3(1, 1, 1), Skin(.paint), n: 8)
        case .train:
            let steel = hex(0xC9CDCC)
            b.box(0, 0.18, 0, 4.7, 0.78, 0.92, steel, front: Skin(.ribbon, 0.5, 0.78, seed: 9), top: hex(0x9EA3A4), under: true)
            b.box(0, 0.2, 0, 4.72, 0.17, 0.95, P3(1, 1, 1), Skin(.paint))
            b.box(0, 0.96, 0, 2, 0.12, 0.6, hex(0x7F8586))
            for x in [-1.6, 1.6] as [Float] { b.box(x, 0, 0, 0.9, 0.2, 0.7, hex(0x25282A)) }
            b.box(2.36, 0.34, 0, 0.02, 0.1, 0.7, P3(1, 1, 1), Skin(.head))
        case .helicopter:
            let c = P3(1, 1, 1)
            b.dome(0.1, 0.42, 0, 0.62, 0.34, 0.34, c, Skin(.paint), n: 12, rows: 4)
            b.box(0, 0.24, 0, 0.9, 0.2, 0.5, c, Skin(.paint), under: true)
            b.box(0.42, 0.34, 0, 0.4, 0.22, 0.46, hex(0x1E2A33))
            b.beam(P3(-0.4, 0.5, 0), P3(-1.6, 0.62, 0), 0.2, c, Skin(.paint), end: 0.09)
            b.box(-1.6, 0.6, 0, 0.2, 0.36, 0.04, c, Skin(.paint))
            b.beam(P3(0, 0.7, 0), P3(0, 0.92, 0), 0.07, hex(0x333333))
            for z in [-0.26, 0.26] as [Float] { b.beam(P3(-0.45, 0.05, z), P3(0.5, 0.05, z), 0.05, hex(0x333333)) }
            b.box(-1.62, 0.98, 0, 0.09, 0.09, 0.09, hex(0xFF2A1A), Skin(.beacon))
            b.box(0.5, 0.2, 0, 0.1, 0.08, 0.1, P3(1, 1, 1), Skin(.head))
        case .rotor:
            for k in 0..<4 { b.at(0, 0, 0, yaw: Float(k) * .pi / 2) { b.box(0.72, 0.92, 0, 1.4, 0.02, 0.09, hex(0x25282A), under: true) } }
        case .plane: plane(b)
        case .sail:
            b.taper(Rect(-1.1, -0.24, 1.1, 0.24), Rect(-1.4, -0.36, 1.5, 0.36), 0, 0.34, P3(1, 1, 1), Skin(.paint), top: hex(0x9A7A54))
            b.beam(P3(0.15, 0.3, 0), P3(0.15, 3.5, 0), 0.07, hex(0x8A7A64))
            for z in [0.02, -0.02] as [Float] {
                let q = [P3(0.1, 0.62, z), P3(-1.35, 0.7, z), P3(0.1, 3.4, z), P3(1.4, 0.55, z)]
                if z > 0 { b.tri(q[1], q[0], q[2], hex(0xF6F3EA)); b.tri(q[0], q[3], q[2], hex(0xEDE8DA)) } else { b.tri(q[0], q[1], q[2], hex(0xF6F3EA)); b.tri(q[3], q[0], q[2], hex(0xEDE8DA)) }
            }
        case .ferry:
            b.taper(Rect(-3.4, -0.9, 3.2, 0.9), Rect(-3.8, -1.1, 4, 1.1), 0, 0.7, P3(1, 1, 1), Skin(.paint), top: hex(0xB9B4A6))
            b.box(-0.2, 0.7, 0, 5.8, 0.8, 1.8, hex(0xF1EFE8), Skin(.ribbon, 0.5, 0.8, seed: 7), under: true)
            b.box(-0.2, 1.5, 0, 6.2, 0.1, 2, hex(0xD8D5CC), under: true)
            b.box(1.7, 1.6, 0, 1.2, 0.6, 1.2, hex(0xF1EFE8), Skin(.ribbon, 0.5, 0.6, seed: 7))
            b.cylinder(-1.4, 1.6, 0, 0.3, 0.26, 0.9, P3(1, 1, 1), Skin(.paint), n: 10, top: hex(0x26282A))
        case .cabin:
            b.beam(P3(0, 0, 0), P3(0, -1, 0), 0.08, hex(0x4A5052))
            b.box(0, -2, 0, 2, 1, 1.1, hex(0x3E5A66), Skin(.curtain, 0.5, 1, seed: 5), top: P3(1, 1, 1), roof: Skin(.paint), under: true)
            b.box(0, -2.05, 0, 2.06, 0.3, 1.16, P3(1, 1, 1), Skin(.paint), under: true)
        case .parasol:
            b.beam(P3(0, 0, 0), P3(0, 0.62, 0), 0.03, hex(0xE8E4DA))
            b.cylinder(0, 0.5, 0, 0.48, 0.02, 0.2, P3(1, 1, 1), Skin(.paint), n: 10)
            b.box(0.5, 0.03, 0.2, 0.62, 0.05, 0.24, hex(0xEDE9DF))
        default: break
        }
        return b
    }

    private static func tree(_ b: Builder, trunk: Float, _ crowns: [(Float, Float, Float, Float, Float)]) {
        b.cylinder(0, 0, 0, 0.12, 0.08, trunk, hex(0x6A5140), n: 5, open: true)
        for (x, y, z, r, h) in crowns { blob(b, P3(x, y, z), P3(r, h, r)) }
    }

    private static func blob(_ b: Builder, _ c: P3, _ r: P3) {
        let (n, m) = (8, 5)
        func unit(_ i: Int, _ j: Int) -> P3 {
            let a = -Float(i % n) / Float(n) * tau + Float(j) * 0.35
            let e = (Float(j) / Float(m) - 0.5) * .pi
            let k = 1 + 0.1 * sinf(Float(i % n) * 2.4 + Float(j) * 1.9)
            return P3(cosf(a) * cosf(e), sinf(e), sinf(a) * cosf(e)) * (j == 0 || j == m ? 1 : k)
        }
        for j in 0..<m {
            for i in 0..<n {
                let q = [unit(i, j), unit(i + 1, j), unit(i + 1, j + 1), unit(i, j + 1)]
                b.quad(c + q[0] * r, c + q[1] * r, c + q[2] * r, c + q[3] * r, P3(1, 1, 1), Skin(.leaf), normals: q)
            }
        }
    }

    private static func palm(_ b: Builder) {
        b.cylinder(0, 0, 0, 0.13, 0.08, 3.1, hex(0xA49A88), n: 7, open: true)
        b.cylinder(0, 3.05, 0, 0.1, 0.06, 0.42, hex(0x7C9A4C), n: 7, open: true)
        for k in 0..<11 {
            b.at(0, 3.42, 0, yaw: Float(k) / 11 * tau + (k % 2 == 0 ? 0 : 0.2)) {
                let lift: Float = k % 2 == 0 ? 0.34 : 0.08
                let p = [P3(0, 0, 0), P3(0.45, lift, 0), P3(0.9, lift * 0.75, 0), P3(1.24, lift * 0.2 - 0.34, 0)]
                let w: [Float] = [0.05, 0.17, 0.14, 0.02]
                for i in 0..<3 {
                    let (a, c) = (P3(0, 0, w[i]), P3(0, 0, w[i + 1]))
                    b.quad(p[i] + a, p[i + 1] + c, p[i + 1] - c, p[i] - a, P3(1, 1, 1), Skin(.leaf))
                    b.quad(p[i] - a, p[i + 1] - c, p[i + 1] + c, p[i] + a, P3(1, 1, 1) * 0.8, Skin(.leaf))
                }
            }
        }
    }

    private static func car(_ b: Builder, length: Float, height: Float, cabin: (Float, Float), wagon: Bool) {
        let (h, w) = (length / 2, Float(0.44))
        let base: Float = 0.06
        let waist = base + height * 0.5
        b.box(0, base, 0, length, waist - base, w, P3(1, 1, 1), Skin(.paint))
        let glass = hex(0x1C262C)
        b.taper(
            Rect(cabin.0, -w / 2 + 0.02, cabin.1, w / 2 - 0.02), Rect(cabin.0 + (wagon ? 0.03 : 0.12), -w / 2 + 0.06, cabin.1 - 0.14, w / 2 - 0.06),
            waist, base + height, glass, top: P3(1, 1, 1), roof: Skin(.paint))
        for x in [-h * 0.6, h * 0.6] { b.box(x, 0, 0, 0.19, 0.17, w + 0.02, hex(0x131415)) }
        for z in [-0.15, 0.15] as [Float] {
            b.box(h, base + 0.07, z, 0.03, 0.06, 0.1, P3(1, 1, 1), Skin(.head))
            b.box(-h, base + 0.08, z, 0.03, 0.06, 0.1, hex(0x801010), Skin(.tail))
        }
    }

    private static func bus(_ b: Builder) {
        b.box(0, 0.09, 0, 2.7, 0.62, 0.56, hex(0xE9E7E0), front: Skin(.ribbon, 0.34, 0.62, seed: 3), top: hex(0xDAD7CE))
        b.box(0, 0.09, 0, 2.72, 0.22, 0.58, P3(1, 1, 1), Skin(.paint))
        b.box(-1.05, 0.09, 0, 0.62, 0.64, 0.575, P3(1, 1, 1), Skin(.paint))
        b.box(1.345, 0.34, 0, 0.03, 0.3, 0.5, hex(0x1C262C))
        b.box(1.35, 0.63, 0, 0.03, 0.07, 0.36, hex(0xFFB43A), Skin(.neon))
        b.box(0.2, 0.71, 0, 0.7, 0.09, 0.36, hex(0xBFC2C0))
        for x in [-0.85, 0.85] as [Float] { b.box(x, 0, 0, 0.26, 0.24, 0.58, hex(0x131415)) }
        for z in [-0.2, 0.2] as [Float] {
            b.box(1.36, 0.15, z, 0.03, 0.07, 0.1, P3(1, 1, 1), Skin(.head))
            b.box(-1.37, 0.18, z, 0.03, 0.1, 0.07, hex(0x801010), Skin(.tail))
        }
    }

    private static func plane(_ b: Builder) {
        let body = hex(0xF1F1EE)
        b.at(0, 0, 0) {
            for k in 0..<12 {
                let (a, c) = (Float(k) / 12 * tau, Float(k + 1) / 12 * tau)
                func ring(_ x: Float, _ r: Float, _ t: Float) -> P3 { P3(x, sinf(t) * r, cosf(t) * r) }
                let stations: [(Float, Float)] = [(-4.6, 0.12), (-2.6, 0.52), (3.4, 0.55), (4.3, 0.36), (4.8, 0.05)]
                for i in 0..<(stations.count - 1) {
                    let (p, q) = (stations[i], stations[i + 1])
                    b.quad(ring(p.0, p.1, a), ring(q.0, q.1, a), ring(q.0, q.1, c), ring(p.0, p.1, c), body, normals: [ring(0, 1, a), ring(0, 1, a), ring(0, 1, c), ring(0, 1, c)])
                }
            }
            for s in [-1, 1] as [Float] {
                func fin(_ q: [P3], _ c: P3) {
                    b.quad(q[0], q[1], q[2], q[3], c)
                    b.quad(q[3], q[2], q[1], q[0], c)
                }
                fin([P3(-0.6, -0.15, s * 0.4), P3(1.2, -0.15, s * 0.4), P3(-1.1, 0.12, s * 4.6), P3(-1.7, 0.12, s * 4.6)], hex(0xC9CCCB))
                fin([P3(-4.4, 0.2, 0), P3(-3.6, 0.2, 0), P3(-4.4, 0.26, s * 1.6), P3(-4.8, 0.26, s * 1.6)], hex(0xC9CCCB))
                b.box(0.4, -0.55, s * 1.6, 1, 0.42, 0.42, hex(0xB9BDBC), under: true)
                b.box(-1.4, 0.1, s * 4.6, 0.12, 0.12, 0.12, hex(0xFF2A1A), Skin(.beacon))
                b.box(1.2, -0.2, s * 0.6, 0.1, 0.12, 0.2, P3(1, 1, 1), Skin(.head))
            }
            b.quad(P3(-4.7, 0.2, 0.03), P3(-3.4, 0.3, 0.03), P3(-4.3, 1.9, 0.03), P3(-4.9, 1.9, 0.03), hex(0xE2632B))
            b.quad(P3(-4.9, 1.9, -0.03), P3(-4.3, 1.9, -0.03), P3(-3.4, 0.3, -0.03), P3(-4.7, 0.2, -0.03), hex(0xE2632B))
        }
    }
}

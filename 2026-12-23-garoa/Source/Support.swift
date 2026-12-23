import Foundation
import simd

typealias P2 = SIMD2<Float>
typealias P3 = SIMD3<Float>
typealias P4 = SIMD4<Float>

let tau = Float.pi * 2

func mix(_ a: Float, _ b: Float, _ t: Float) -> Float { a + (b - a) * t }
func mix(_ a: P2, _ b: P2, _ t: Float) -> P2 { a + (b - a) * t }
func mix(_ a: P3, _ b: P3, _ t: Float) -> P3 { a + (b - a) * t }
func clamp(_ x: Float, _ a: Float = 0, _ b: Float = 1) -> Float { min(b, max(a, x)) }
func smooth(_ a: Float, _ b: Float, _ x: Float) -> Float {
    let t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)
}
func smoother(_ x: Float) -> Float {
    let t = clamp(x)
    return t * t * t * (t * (t * 6 - 15) + 10)
}
func wrap(_ x: Float, _ n: Float) -> Float { x - (x / n).rounded(.down) * n }

func hex(_ value: Int) -> P3 {
    P3(Float((value >> 16) & 255), Float((value >> 8) & 255), Float(value & 255)) / 255
}
func linear(_ value: Int) -> P3 {
    let c = hex(value)
    return P3(powf(c.x, 2.2), powf(c.y, 2.2), powf(c.z, 2.2))
}

struct Random {
    private var state: UInt64

    init(_ seed: UInt64) { state = seed &* 0x9E37_79B9_7F4A_7C15 | 1 }

    mutating func bits() -> UInt64 {
        state &+= 0x9E37_79B9_7F4A_7C15
        var z = state
        z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
        z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
        return z ^ (z >> 31)
    }
    mutating func unit() -> Float { Float(bits() >> 40) / Float(1 << 24) }
    mutating func range(_ a: Float, _ b: Float) -> Float { a + (b - a) * unit() }
    mutating func int(_ a: Int, _ b: Int) -> Int { a + Int(bits() % UInt64(b - a + 1)) }
    mutating func chance(_ p: Float) -> Bool { unit() < p }
    mutating func pick<T>(_ list: [T]) -> T { list[Int(bits() % UInt64(list.count))] }
    mutating func byte() -> UInt8 { UInt8(truncatingIfNeeded: bits()) }
    mutating func weighted<T>(_ list: [(T, Float)]) -> T {
        var x = unit() * list.reduce(0) { $0 + $1.1 }
        for (value, weight) in list {
            x -= weight
            if x <= 0 { return value }
        }
        return list[list.count - 1].0
    }
}

/// Ground rectangle: x runs southeast and z runs southwest.
struct Rect {
    var x0, z0, x1, z1: Float

    init(_ x0: Float, _ z0: Float, _ x1: Float, _ z1: Float) {
        self.x0 = x0
        self.z0 = z0
        self.x1 = x1
        self.z1 = z1
    }

    var w: Float { x1 - x0 }
    var d: Float { z1 - z0 }
    var cx: Float { (x0 + x1) / 2 }
    var cz: Float { (z0 + z1) / 2 }
    var short: Float { min(w, d) }

    func grown(_ m: Float) -> Rect { Rect(x0 - m, z0 - m, x1 + m, z1 + m) }
    func hits(_ o: Rect) -> Bool { x0 < o.x1 && x1 > o.x0 && z0 < o.z1 && z1 > o.z0 }
    func contains(_ x: Float, _ z: Float) -> Bool { x >= x0 && x <= x1 && z >= z0 && z <= z1 }

    func minus(_ cut: Rect) -> [Rect] {
        guard hits(cut) else { return [self] }
        var out: [Rect] = []
        let a = max(z0, cut.z0)
        let b = min(z1, cut.z1)
        if cut.z0 > z0 { out.append(Rect(x0, z0, x1, cut.z0)) }
        if cut.z1 < z1 { out.append(Rect(x0, cut.z1, x1, z1)) }
        if cut.x0 > x0 { out.append(Rect(x0, a, cut.x0, b)) }
        if cut.x1 < x1 { out.append(Rect(cut.x1, a, x1, b)) }
        return out
    }
}

extension Array where Element == Rect {
    func minus(_ cuts: [Rect]) -> [Rect] {
        cuts.reduce(self) { pieces, cut in pieces.flatMap { $0.minus(cut) } }
    }
}

/// Removes intervals from a...b and returns what is left.
func cutInterval(_ a: Float, _ b: Float, _ cuts: [(Float, Float)]) -> [(Float, Float)] {
    cuts.reduce([(a, b)]) { parts, cut in
        parts.flatMap { part -> [(Float, Float)] in
            if cut.1 <= part.0 || cut.0 >= part.1 { return [part] }
            var out: [(Float, Float)] = []
            if cut.0 > part.0 { out.append((part.0, cut.0)) }
            if cut.1 < part.1 { out.append((cut.1, part.1)) }
            return out
        }
    }
}

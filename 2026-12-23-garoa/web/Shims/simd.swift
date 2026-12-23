/// The part of Apple's simd that the piece uses.

@inlinable @inline(__always) public func simd_dot(_ a: SIMD2<Float>, _ b: SIMD2<Float>) -> Float { a.x * b.x + a.y * b.y }
@inlinable @inline(__always) public func simd_dot(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> Float { a.x * b.x + a.y * b.y + a.z * b.z }
@inlinable @inline(__always) public func simd_length_squared(_ a: SIMD2<Float>) -> Float { simd_dot(a, a) }
@inlinable @inline(__always) public func simd_length_squared(_ a: SIMD3<Float>) -> Float { simd_dot(a, a) }
@inlinable @inline(__always) public func simd_length(_ a: SIMD2<Float>) -> Float { simd_dot(a, a).squareRoot() }
@inlinable @inline(__always) public func simd_length(_ a: SIMD3<Float>) -> Float { simd_dot(a, a).squareRoot() }
@inlinable @inline(__always) public func simd_distance(_ a: SIMD2<Float>, _ b: SIMD2<Float>) -> Float { simd_length(a - b) }
@inlinable @inline(__always) public func simd_distance(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> Float { simd_length(a - b) }
@inlinable @inline(__always) public func simd_distance_squared(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> Float { simd_length_squared(a - b) }
@inlinable @inline(__always) public func simd_normalize(_ a: SIMD2<Float>) -> SIMD2<Float> { a * (1 / simd_length(a)) }
@inlinable @inline(__always) public func simd_normalize(_ a: SIMD3<Float>) -> SIMD3<Float> { a * (1 / simd_length(a)) }
@inlinable @inline(__always) public func simd_cross(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> SIMD3<Float> {
    SIMD3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x)
}
@inlinable @inline(__always) public func min(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> SIMD3<Float> { a.replacing(with: b, where: b .< a) }
@inlinable @inline(__always) public func max(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> SIMD3<Float> { a.replacing(with: b, where: b .> a) }
@inlinable @inline(__always) public func simd_min(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> SIMD3<Float> { min(a, b) }
@inlinable @inline(__always) public func simd_max(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> SIMD3<Float> { max(a, b) }
@inlinable @inline(__always) public func simd_clamp(_ x: SIMD3<Float>, _ low: SIMD3<Float>, _ high: SIMD3<Float>) -> SIMD3<Float> { x.clamped(lowerBound: low, upperBound: high) }
@inlinable @inline(__always) public func simd_clamp(_ x: SIMD4<Float>, _ low: SIMD4<Float>, _ high: SIMD4<Float>) -> SIMD4<Float> { x.clamped(lowerBound: low, upperBound: high) }
@inlinable @inline(__always) public func simd_reduce_add(_ a: SIMD4<Float>) -> Float { a.x + a.y + a.z + a.w }
@inlinable @inline(__always) public func abs(_ a: SIMD3<Float>) -> SIMD3<Float> { a.replacing(with: -a, where: a .< 0) }

@frozen public struct simd_float3x3 {
    public var columns: (SIMD3<Float>, SIMD3<Float>, SIMD3<Float>)

    @inlinable public init(_ a: SIMD3<Float>, _ b: SIMD3<Float>, _ c: SIMD3<Float>) { columns = (a, b, c) }

    @inlinable @inline(__always) public static func * (m: simd_float3x3, v: SIMD3<Float>) -> SIMD3<Float> {
        m.columns.0 * v.x + m.columns.1 * v.y + m.columns.2 * v.z
    }
    @inlinable public static func * (m: simd_float3x3, n: simd_float3x3) -> simd_float3x3 {
        simd_float3x3(m * n.columns.0, m * n.columns.1, m * n.columns.2)
    }
}

public let matrix_identity_float3x3 = simd_float3x3(SIMD3(1, 0, 0), SIMD3(0, 1, 0), SIMD3(0, 0, 1))

@frozen public struct simd_float4x4 {
    public var columns: (SIMD4<Float>, SIMD4<Float>, SIMD4<Float>, SIMD4<Float>)

    @inlinable public init(_ a: SIMD4<Float>, _ b: SIMD4<Float>, _ c: SIMD4<Float>, _ d: SIMD4<Float>) { columns = (a, b, c, d) }
    @inlinable public init(rows r: [SIMD4<Float>]) {
        self = simd_float4x4(r[0], r[1], r[2], r[3]).transpose
    }

    @inlinable public var transpose: simd_float4x4 {
        let (a, b, c, d) = columns
        return simd_float4x4(SIMD4(a.x, b.x, c.x, d.x), SIMD4(a.y, b.y, c.y, d.y), SIMD4(a.z, b.z, c.z, d.z), SIMD4(a.w, b.w, c.w, d.w))
    }

    @inlinable public subscript(i: Int) -> SIMD4<Float> {
        switch i {
        case 0: columns.0
        case 1: columns.1
        case 2: columns.2
        default: columns.3
        }
    }

    @inlinable public static func * (m: simd_float4x4, v: SIMD4<Float>) -> SIMD4<Float> {
        m.columns.0 * v.x + m.columns.1 * v.y + m.columns.2 * v.z + m.columns.3 * v.w
    }
}

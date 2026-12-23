/// The part of Foundation, Dispatch and Core Graphics that the piece uses. The real one weighs more than the whole city.
@_exported import WASILibc

public typealias CGFloat = Double
public typealias CFData = Data

public struct Data {
    public let bytes: [UInt8]
    public init(_ raw: UnsafeRawBufferPointer) { bytes = Array(raw) }
}

public struct CGRect {
    public let x, y, width, height: Int
    public init(x: Int, y: Int, width: Int, height: Int) { (self.x, self.y, self.width, self.height) = (x, y, width, height) }
}

public struct CGColorSpace {
    public static let sRGB = "sRGB"
    public init?(name: String) {}
}

public enum CGImageAlphaInfo: UInt32 { case premultipliedLast = 1, premultipliedFirst = 2 }
public enum CGColorRenderingIntent { case defaultIntent }

public struct CGBitmapInfo: OptionSet {
    public let rawValue: UInt32
    public init(rawValue: UInt32) { self.rawValue = rawValue }
    public static let byteOrder32Little = CGBitmapInfo(rawValue: 2 << 12)
}

public final class CGDataProvider {
    let data: Data
    public init?(data: CFData) { self.data = data }
}

/// Picture with one 0xAARRGGBB word per pixel, first row on top.
public final class CGImage {
    public let width, height: Int
    public let pixels: [UInt32]

    public init(width: Int, height: Int, pixels: [UInt32]) { (self.width, self.height, self.pixels) = (width, height, pixels) }

    public convenience init?(
        width: Int, height: Int, bitsPerComponent: Int, bitsPerPixel: Int, bytesPerRow: Int, space: CGColorSpace, bitmapInfo: CGBitmapInfo,
        provider: CGDataProvider, decode: UnsafePointer<CGFloat>?, shouldInterpolate: Bool, intent: CGColorRenderingIntent
    ) {
        self.init(width: width, height: height, pixels: provider.data.bytes.withUnsafeBytes { Array($0.bindMemory(to: UInt32.self)) })
    }
}

/// Copies a picture into memory as red, green, blue and alpha.
public final class CGContext {
    private let data: UnsafeMutableRawPointer

    public init?(data: UnsafeMutableRawPointer?, width: Int, height: Int, bitsPerComponent: Int, bytesPerRow: Int, space: CGColorSpace, bitmapInfo: UInt32) { self.data = data! }

    public func draw(_ image: CGImage, in rect: CGRect) {
        for (i, p) in image.pixels.enumerated() {
            data.storeBytes(of: p & 0xFF00_FF00 | (p >> 16) & 0xFF | (p & 0xFF) << 16, toByteOffset: i * 4, as: UInt32.self)
        }
    }
}

extension String {
    /// Knows whole numbers, plain or filled with zeros.
    public init(format: String, _ values: Int...) { self = String.filled(format, values) }

    private static func filled(_ format: String, _ values: [Int]) -> String {
        var (out, rest, next) = ("", format[...], 0)
        while let mark = rest.firstIndex(of: "%"), let end = rest[mark...].firstIndex(of: "d") {
            let width = Int(rest[rest.index(after: mark)..<end]) ?? 0
            let digits = String(values[next])
            out += rest[..<mark] + String(repeating: "0", count: Swift.max(0, width - digits.count)) + digits
            rest = rest[rest.index(after: end)...]
            next += 1
        }
        return out + rest
    }

    /// Splits the accented letters of Portuguese into letter and mark.
    public var decomposedStringWithCanonicalMapping: String {
        var out = String.UnicodeScalarView()
        for scalar in unicodeScalars {
            if let parts = String.parts[scalar] { out.append(contentsOf: parts) } else { out.append(scalar) }
        }
        return String(out)
    }

    private static let parts: [Unicode.Scalar: [Unicode.Scalar]] = {
        let marks: [(Unicode.Scalar, String, String)] = [
            ("\u{301}", "aeiouAEIOU", "áéíóúÁÉÍÓÚ"), ("\u{300}", "aA", "àÀ"), ("\u{302}", "aeoAEO", "âêôÂÊÔ"), ("\u{303}", "aoAO", "ãõÃÕ"), ("\u{327}", "cC", "çÇ"),
        ]
        return Dictionary(uniqueKeysWithValues: marks.flatMap { mark, plain, whole in zip(plain.unicodeScalars, whole.unicodeScalars).map { ($1, [$0, mark]) } })
    }()
}

/// The browser gives the city a single thread.
public enum DispatchQueue {
    @inlinable public static func concurrentPerform(iterations: Int, execute work: (Int) -> Void) { for i in 0..<iterations { work(i) } }
}

public final class NSLock {
    public init() {}
    public func withLock<R>(_ body: () throws -> R) rethrows -> R { try body() }
}

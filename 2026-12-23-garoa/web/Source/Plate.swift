import Bridge
import Foundation
import Metal

/// Signs and title, drawn by a canvas of the page.
enum Plate {
    private static let blue: UInt32 = 0xFF0E_296B

    static func sign(_ name: String, _ note: String, unit: CGFloat) -> CGImage {
        var size: [Int32] = [0, 0]
        text(name) { name, length in text(note) { note, more in page_sign(name, length, note, more, Float(unit), &size) } }
        return take(Int(size[0]), Int(size[1]))
    }

    static func title(height: CGFloat, hard: Bool = false) -> CGImage {
        let unit = Float(height) / 3.5
        let pitch = unit * 1.34
        let (width, tall) = (Int((pitch * 5 + unit * 0.2).rounded(.up)), Int(height.rounded(.up)))
        let edge = unit * 0.25
        var (points, counts): ([Float], [Int32]) = ([], [])
        for (i, strokes) in Logo.letters.enumerated() {
            for stroke in strokes {
                let corner = P2(edge + Float(i) * pitch, Float(tall) - Float(height) + edge)
                for point in stroke {
                    let p = corner + point * unit
                    points += [p.x, p.y]
                }
                counts.append(Int32(stroke.count))
            }
        }
        page_strokes(points, counts, Int32(counts.count), unit * 0.15, Int32(width), Int32(tall), hard ? 1 : 0)
        return take(width, tall)
    }

    private static func take(_ width: Int, _ height: Int) -> CGImage {
        CGImage(width: width, height: height, pixels: Array(unsafeUninitializedCapacity: width * height) { pixels, count in
            page_ink(pixels.baseAddress)
            count = width * height
        })
    }

    /// Street sign with one pixel per canvas pixel.
    static func pixelSign(_ name: String, _ note: String) -> CGImage {
        let (title, small) = (Pixel.text(name, bold: true), Pixel.text(note))
        let (width, height) = (max(title.width, small.width) + 17, 34)
        var pixels = [UInt32](repeating: 0, count: width * height)
        func fill(_ x: Int, _ y: Int, _ w: Int, _ h: Int, _ color: UInt32) {
            for j in y..<(y + h) { for i in x..<(x + w) { pixels[j * width + i] = color } }
        }
        fill(1, 0, width - 2, height, blue)
        fill(0, 1, width, height - 2, blue)
        for (x, y, w, h) in [(3, 2, width - 6, 1), (3, height - 3, width - 6, 1), (2, 3, 1, height - 6), (width - 3, 3, 1, height - 6)] { fill(x, y, w, h, 0xFFFF_FFFF) }
        for p in title.points { fill(p.x + 8, p.y + 8, 1, 1, 0xFFFF_FFFF) }
        for p in small.points { fill(p.x + 8, p.y + 20, 1, 1, 0xFFBD_D1F0) }
        return CGImage(width: width, height: height, pixels: pixels)
    }

    static func texture(_ image: CGImage, _ device: MTLDevice) -> MTLTexture {
        let (w, h) = (image.width, image.height)
        let texture = device.makeTexture(descriptor: .texture2DDescriptor(pixelFormat: .rgba8Unorm, width: w, height: h, mipmapped: false))!
        let bytes = image.pixels.map { $0 & 0xFF00_FF00 | ($0 >> 16) & 0xFF | ($0 & 0xFF) << 16 }
        texture.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0, withBytes: bytes, bytesPerRow: w * 4)
        return texture
    }
}

/// Lends the letters of a string to the page.
func text<R>(_ string: String, _ body: (UnsafePointer<CChar>?, Int32) -> R) -> R {
    var string = string
    return string.withUTF8 { $0.withMemoryRebound(to: CChar.self) { body($0.baseAddress, Int32($0.count)) } }
}

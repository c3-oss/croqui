import CoreText
import Metal

/// Draws captions as São Paulo street signs and the title as tall pixo strokes.
enum Plate {
    private static let blue = CGColor(srgbRed: 0.055, green: 0.16, blue: 0.42, alpha: 1)

    private static func white(_ alpha: CGFloat) -> CGColor { CGColor(srgbRed: 1, green: 1, blue: 1, alpha: alpha) }

    /// A line of text and the room it takes.
    private struct Words {
        let line: CTLine
        let width, height, descent: CGFloat

        init(_ text: String, _ font: String, _ size: CGFloat, _ color: CGColor) {
            let font = CTFontCreateWithName(font as CFString, size, nil)
            line = CTLineCreateWithAttributedString(CFAttributedStringCreate(nil, text as CFString, [kCTFontAttributeName: font, kCTForegroundColorAttributeName: color] as CFDictionary))
            var (ascent, descent, leading) = (CGFloat(0), CGFloat(0), CGFloat(0))
            width = CTLineGetTypographicBounds(line, &ascent, &descent, &leading)
            // Whole points, as AppKit sets a line.
            (height, self.descent) = (ascent.rounded() + descent.rounded(), descent.rounded())
        }

        /// `x` and `y` are the lower left corner.
        func draw(_ c: CGContext, _ x: CGFloat, _ y: CGFloat) {
            c.textPosition = CGPoint(x: x, y: y + descent)
            CTLineDraw(line, c)
        }
    }

    private static func canvas(_ width: Int, _ height: Int, _ body: (CGContext) -> Void) -> CGImage {
        let context = CGContext(
            data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        body(context)
        return context.makeImage()!
    }

    static func sign(_ name: String, _ note: String, unit: CGFloat) -> CGImage {
        let title = Words(name, "AvenirNextCondensed-DemiBold", unit * 1.5, white(1))
        let small = Words(note, "AvenirNextCondensed-Medium", unit * 0.72, white(0.86))
        let pad = unit * 0.95
        let width = ceil(max(title.width, small.width) + pad * 2)
        let height = ceil(title.height + small.height + pad * 0.95)
        return canvas(Int(width), Int(height)) { c in
            let box = CGRect(x: 0, y: 0, width: width, height: height)
            c.setFillColor(blue)
            c.addPath(CGPath(roundedRect: box, cornerWidth: unit * 0.22, cornerHeight: unit * 0.22, transform: nil))
            c.fillPath()
            c.setStrokeColor(white(0.9))
            c.setLineWidth(max(1, unit * 0.055))
            c.addPath(CGPath(roundedRect: box.insetBy(dx: unit * 0.2, dy: unit * 0.2), cornerWidth: unit * 0.1, cornerHeight: unit * 0.1, transform: nil))
            c.strokePath()
            small.draw(c, pad, pad * 0.52)
            title.draw(c, pad, pad * 0.44 + small.height * 0.94)
        }
    }

    static func title(height: CGFloat, hard: Bool = false) -> CGImage {
        let unit = height / 3.5
        let pitch = unit * 1.34
        let width = pitch * 5 + unit * 0.2
        return canvas(Int(ceil(width)), Int(ceil(height))) { c in
            c.setStrokeColor(CGColor(srgbRed: 0.97, green: 0.96, blue: 0.93, alpha: 1))
            c.setShouldAntialias(!hard)
            c.setLineWidth(unit * 0.15)
            c.setMiterLimit(3)
            for (i, strokes) in Logo.letters.enumerated() {
                for stroke in strokes {
                    c.addLines(between: stroke.map { CGPoint(x: unit * 0.25 + CGFloat(i) * pitch + CGFloat($0.x) * unit, y: height - unit * 0.25 - CGFloat($0.y) * unit) })
                    c.strokePath()
                }
            }
        }
    }

    /// Street sign with one pixel per canvas pixel.
    static func pixelSign(_ name: String, _ note: String) -> CGImage {
        let (title, small) = (Pixel.text(name, bold: true), Pixel.text(note))
        let (width, height) = (max(title.width, small.width) + 17, 34)
        return canvas(width, height) { c in
            func fill(_ x: Int, _ y: Int, _ w: Int, _ h: Int) { c.fill(CGRect(x: x, y: height - y - h, width: w, height: h)) }
            c.setFillColor(blue)
            fill(1, 0, width - 2, height)
            fill(0, 1, width, height - 2)
            c.setFillColor(white(1))
            for (x, y, w, h) in [(3, 2, width - 6, 1), (3, height - 3, width - 6, 1), (2, 3, 1, height - 6), (width - 3, 3, 1, height - 6)] { fill(x, y, w, h) }
            for p in title.points { fill(p.x + 8, p.y + 8, 1, 1) }
            c.setFillColor(CGColor(srgbRed: 0.74, green: 0.82, blue: 0.94, alpha: 1))
            for p in small.points { fill(p.x + 8, p.y + 20, 1, 1) }
        }
    }

    static func texture(_ image: CGImage, _ device: MTLDevice) -> MTLTexture {
        let (w, h) = (image.width, image.height)
        var bytes = [UInt8](repeating: 0, count: w * h * 4)
        let context = CGContext(
            data: &bytes, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        context.draw(image, in: CGRect(x: 0, y: 0, width: w, height: h))
        let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: w, height: h, mipmapped: false)
        let texture = device.makeTexture(descriptor: spec)!
        texture.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0, withBytes: bytes, bytesPerRow: w * 4)
        return texture
    }
}

extension MTLTexture {
    /// Copy of a BGRA texture the processor can read.
    var image: CGImage {
        var bytes = [UInt8](repeating: 0, count: width * height * 4)
        getBytes(&bytes, bytesPerRow: width * 4, from: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0)
        let context = CGContext(
            data: &bytes, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
            bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
        return context.makeImage()!
    }
}

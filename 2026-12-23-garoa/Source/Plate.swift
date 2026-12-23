import AppKit
import Metal

/// Draws captions as São Paulo street signs and the title as tall pixo strokes.
enum Plate {
    static let blue = NSColor(srgbRed: 0.055, green: 0.16, blue: 0.42, alpha: 1)

    private static func font(_ size: CGFloat, _ weight: NSFont.Weight) -> NSFont {
        let bold = weight.rawValue >= NSFont.Weight.semibold.rawValue
        return NSFont(name: bold ? "AvenirNextCondensed-DemiBold" : "AvenirNextCondensed-Medium", size: size) ?? .systemFont(ofSize: size, weight: weight)
    }

    private static func canvas(_ width: Int, _ height: Int, _ body: () -> Void) -> CGImage {
        let context = CGContext(
            data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = NSGraphicsContext(cgContext: context, flipped: false)
        body()
        NSGraphicsContext.restoreGraphicsState()
        return context.makeImage()!
    }

    static func sign(_ name: String, _ note: String, unit: CGFloat) -> CGImage {
        let title = NSAttributedString(string: name, attributes: [.font: font(unit * 1.5, .semibold), .foregroundColor: NSColor.white])
        let small = NSAttributedString(string: note, attributes: [.font: font(unit * 0.72, .medium), .foregroundColor: NSColor(white: 1, alpha: 0.86)])
        let pad = unit * 0.95
        let width = ceil(max(title.size().width, small.size().width) + pad * 2)
        let height = ceil(title.size().height + small.size().height + pad * 0.95)
        return canvas(Int(width), Int(height)) {
            blue.setFill()
            NSBezierPath(roundedRect: NSRect(x: 0, y: 0, width: width, height: height), xRadius: unit * 0.22, yRadius: unit * 0.22).fill()
            let line = max(1, unit * 0.055)
            let rim = NSBezierPath(roundedRect: NSRect(x: 0, y: 0, width: width, height: height).insetBy(dx: unit * 0.2, dy: unit * 0.2), xRadius: unit * 0.1, yRadius: unit * 0.1)
            rim.lineWidth = line
            NSColor(white: 1, alpha: 0.9).setStroke()
            rim.stroke()
            small.draw(at: NSPoint(x: pad, y: pad * 0.52))
            title.draw(at: NSPoint(x: pad, y: pad * 0.44 + small.size().height * 0.94))
        }
    }

    static func title(height: CGFloat, hard: Bool = false) -> CGImage {
        // Each letter lives in a 1 × 3 cell, y down.
        let letters: [[[CGPoint]]] = [
            [[(0.95, 0.5), (0.55, 0), (0.08, 0.55), (0.08, 2.5), (0.5, 3), (0.95, 2.45), (0.95, 1.55), (0.45, 1.75)].map { CGPoint(x: $0.0, y: $0.1) }],
            [[(0.02, 3), (0.5, 0), (0.98, 3)].map { CGPoint(x: $0.0, y: $0.1) }, [(0.08, 2.15), (0.92, 1.9)].map { CGPoint(x: $0.0, y: $0.1) }],
            [[(0.1, 3), (0.1, 0.05), (0.92, 0.62), (0.12, 1.55), (0.98, 3)].map { CGPoint(x: $0.0, y: $0.1) }],
            [[(0.5, 0), (0.95, 0.62), (0.95, 2.38), (0.5, 3), (0.05, 2.38), (0.05, 0.62), (0.5, 0)].map { CGPoint(x: $0.0, y: $0.1) }, [(0.5, 1.2), (0.5, 1.8)].map { CGPoint(x: $0.0, y: $0.1) }],
            [[(0.02, 3), (0.5, 0), (0.98, 3)].map { CGPoint(x: $0.0, y: $0.1) }, [(0.08, 1.9), (0.92, 2.15)].map { CGPoint(x: $0.0, y: $0.1) }],
        ]
        let unit = height / 3.5
        let pitch = unit * 1.34
        let width = pitch * 5 + unit * 0.2
        return canvas(Int(ceil(width)), Int(ceil(height))) {
            NSColor(srgbRed: 0.97, green: 0.96, blue: 0.93, alpha: 1).setStroke()
            NSGraphicsContext.current?.shouldAntialias = !hard
            for (i, strokes) in letters.enumerated() {
                for stroke in strokes {
                    let path = NSBezierPath()
                    for (k, p) in stroke.enumerated() {
                        let q = NSPoint(x: unit * 0.25 + CGFloat(i) * pitch + p.x * unit, y: height - unit * 0.25 - p.y * unit)
                        if k == 0 { path.move(to: q) } else { path.line(to: q) }
                    }
                    path.lineWidth = unit * 0.15
                    path.lineCapStyle = .butt
                    path.lineJoinStyle = .miter
                    path.miterLimit = 3
                    path.stroke()
                }
            }
        }
    }

    /// Street sign with one pixel per canvas pixel.
    static func pixelSign(_ name: String, _ note: String) -> CGImage {
        let (title, small) = (Pixel.text(name, bold: true), Pixel.text(note))
        let (width, height) = (max(title.width, small.width) + 17, 34)
        return canvas(width, height) {
            func fill(_ x: Int, _ y: Int, _ w: Int, _ h: Int) { NSRect(x: x, y: height - y - h, width: w, height: h).fill() }
            blue.setFill()
            fill(1, 0, width - 2, height)
            fill(0, 1, width, height - 2)
            NSColor(white: 1, alpha: 1).setFill()
            for (x, y, w, h) in [(3, 2, width - 6, 1), (3, height - 3, width - 6, 1), (2, 3, 1, height - 6), (width - 3, 3, 1, height - 6)] { fill(x, y, w, h) }
            for p in title.points { fill(p.x + 8, p.y + 8, 1, 1) }
            NSColor(srgbRed: 0.74, green: 0.82, blue: 0.94, alpha: 1).setFill()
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

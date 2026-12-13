import MetalKit

let device = MTLCreateSystemDefaultDevice()!
let resources = URL(fileURLWithPath: CommandLine.arguments[1])
let renderer = try Renderer(device, resources, .rgba16Float)
let w = 768
let h = 432
let desc = MTLTextureDescriptor.texture2DDescriptor(
    pixelFormat: .rgba16Float, width: w, height: h, mipmapped: false)
desc.usage = .renderTarget
desc.storageMode = .shared
let output = device.makeTexture(descriptor: desc)!

func snapshot(_ track: Soundtrack, _ seconds: Double, _ eye: Float = 0) -> [UInt16] {
    let frame = renderer.draw(output, at: seconds, score: track, headroom: 2.4, parallax: SIMD2(eye, -eye))
    frame.commit()
    frame.waitUntilCompleted()
    precondition(frame.status == .completed, frame.error?.localizedDescription ?? "Metal")
    var pixels = [UInt16](repeating: 0, count: w * h * 4)
    output.getBytes(&pixels, bytesPerRow: w * 8, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
    var low: Float16 = 3
    var high: Float16 = 0
    for i in stride(from: 0, to: pixels.count, by: 4) {
        let x = Float16(bitPattern: pixels[i + 1])
        precondition(x.isFinite && x >= 0 && x < 2.41)
        low = min(low, x)
        high = max(high, x)
    }
    precondition(high - low > 0.1)
    return pixels
}

let track = try Soundtrack(in: resources)
precondition(track.starts.last == duration)
for (i, t) in track.starts.dropLast().enumerated() {
    precondition(track.section(at: t) == i && track.clock(at: t).w == 0)
}
precondition(snapshot(track, 0) == snapshot(track, duration))
precondition(track.pulse(at: 146.05) == 0 && track.pulse(at: 160.05) > 0.8)
precondition(snapshot(track, 2, 0.65) != snapshot(track, 2, -0.65))
let count = 18
for i in 0..<count {
    let t = (Double(i) + 0.51) * duration / Double(count)
    autoreleasepool {
        let center = snapshot(track, t)
        precondition(center != snapshot(track, t + 1 / 60))
    }
}
print("Breu · \(count) trechos verificados")

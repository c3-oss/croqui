import Foundation
import Metal
import simd

nonisolated(unsafe) let gpu = MTLCreateSystemDefaultDevice()!
let resources = URL(fileURLWithPath: CommandLine.arguments[1])
let loops = resources.appendingPathComponent("Sound")
let masp = Town.all[0].place("MASP").camera
nonisolated(unsafe) let tour = Tour()

func expect(_ pass: Bool, _ claim: String) {
    print((pass ? "ok    " : "FALHA ") + claim)
    if !pass { exit(1) }
}

func shoot(_ renderer: Renderer, _ scene: Scene, _ w: Int = 640, _ h: Int = 360, look: Look = .smooth, captions: Bool = true, time: Double = 60, quiet: Bool = false) -> [UInt8] {
    let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
    spec.usage = [.renderTarget, .shaderRead]
    spec.storageMode = .shared
    let target = gpu.makeTexture(descriptor: spec)!
    if scene.town == 0 { renderer.warm(0, before: 60) }
    let command = renderer.draw(scene, time: time, captions: captions, look: look, into: [target])
    command.commit()
    command.waitUntilCompleted()
    if !quiet || command.status != .completed { expect(command.status == .completed, "frame at \(w)x\(h), \(String(format: "%.1f", scene.hour)) h, garoa \(scene.garoa), \(Cartridge.name(look.style))") }
    var bytes = [UInt8](repeating: 0, count: w * h * 4)
    target.getBytes(&bytes, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
    return bytes
}
func light(_ bytes: [UInt8]) -> (mean: Double, spread: Double) {
    let green = stride(from: 1, to: bytes.count, by: 4).map { Double(bytes[$0]) }
    let mean = green.reduce(0, +) / Double(green.count)
    return (mean, (green.reduce(0) { $0 + ($1 - mean) * ($1 - mean) } / Double(green.count)).squareRoot())
}

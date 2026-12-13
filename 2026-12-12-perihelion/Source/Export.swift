import MetalKit

func exportFrames(_ args: [String], _ gpu: MTLDevice, _ resources: URL) throws {
    guard args.count >= 5, let width = Int(args[2]), let height = Int(args[3]),
        (32...8192).contains(width), (32...8192).contains(height),
        args.dropFirst(4).allSatisfy({ Double($0).map { $0.isFinite && $0 >= 0 && $0 <= 240 } == true }),
        args[1] == "--still" || (Double(args[4]) ?? 0) >= 1
    else {
        throw NSError(
            domain: "perihelion", code: 1,
            userInfo: [
                NSLocalizedDescriptionKey:
                    "Uso: --render largura altura fps | --still largura altura segundos […] | --bench largura altura fps"
            ])
    }
    let preview = args[1] == "--still"
    let benchmark = args[1] == "--bench"
    let rate = Double(args[4])!
    let count = preview ? args.count - 4 : benchmark ? 480 : Int(rate * duration)
    let score = try Soundtrack(in: resources)
    let renderer = try Renderer(gpu, resources, .bgra8Unorm_srgb)
    let desc = MTLTextureDescriptor.texture2DDescriptor(
        pixelFormat: .bgra8Unorm_srgb,
        width: width, height: height, mipmapped: false)
    desc.usage = .renderTarget
    desc.storageMode = .shared
    let pool = (0..<4).map { _ in gpu.makeTexture(descriptor: desc)! }
    let pixels = UnsafeMutableRawPointer.allocate(byteCount: width * height * 4, alignment: 64)
    defer { pixels.deallocate() }
    var jobs: [MTLCommandBuffer] = []
    let start = CFAbsoluteTimeGetCurrent()
    var minT = 1.0
    var maxT = 0.0
    var sum = 0.0
    for n in 0..<(count + pool.count) {
        try autoreleasepool {
            let target = pool[n % pool.count]
            if n >= pool.count {
                let job = jobs.removeFirst()
                job.waitUntilCompleted()
                if let error = job.error { throw error }
                let elapsed = job.gpuEndTime - job.gpuStartTime
                minT = min(minT, elapsed)
                maxT = max(maxT, elapsed)
                sum += elapsed
                if !benchmark {
                    target.getBytes(
                        pixels, bytesPerRow: width * 4, from: MTLRegionMake2D(0, 0, width, height),
                        mipmapLevel: 0)
                    fwrite(pixels, 4, width * height, stdout)
                }
            }
            if n < count {
                let t =
                    preview
                    ? Double(args[n + 4])!
                    : benchmark ? Double(n) * duration / Double(count) : Double(n) / rate
                let job = renderer.draw(target, at: t, score: score)
                jobs.append(job)
                job.commit()
            }
            if n % 600 == 0 && n > 0 { fputs("\(n)/\(count)\n", stderr) }
        }
    }
    fputs(
        String(
            format: "%d frames in %.2fs, GPU min/mean/max %.2f / %.2f / %.2f ms\n", count,
            CFAbsoluteTimeGetCurrent() - start, minT * 1000, sum * 1000 / Double(count), maxT * 1000), stderr)
}

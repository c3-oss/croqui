import AVFoundation
import MetalKit

let duration = 120.0

struct Spectrum {
    let samples: [SIMD3<Float>]

    init(_ pcm: AVAudioPCMBuffer) {
        let left = pcm.floatChannelData![0]
        let right = pcm.floatChannelData![1]
        var low: Float = 0
        var mid: Float = 0
        var env = SIMD3<Float>.zero
        var bands = [SIMD3<Float>]()
        let n = Int(pcm.frameLength)
        for start in stride(from: -48_000, to: n, by: 240) {
            var energy = SIMD3<Float>.zero
            for k in start..<(start + 240) {
                let i = k < 0 ? k + n : k
                let s = (left[i] + right[i]) * 0.5
                low += 0.015 * (s - low)
                mid += 0.31 * (s - mid)
                let a = SIMD3(low, mid - low, s - mid)
                energy += a * a
            }
            let level = (energy / Float(240)).squareRoot() * SIMD3<Float>(2.4, 4, 14)
            for b in 0...2 { env[b] += (level[b] - env[b]) * (level[b] > env[b] ? 0.36 : 0.06) }
            if start >= 0 { bands.append(simd_min(env, SIMD3<Float>(repeating: 1.3))) }
        }
        samples = bands
    }

    func level(at t: Double) -> SIMD3<Float> {
        let p = t * 200 + 2
        let i = Int(p)
        return simd_mix(
            samples[i % samples.count], samples[(i + 1) % samples.count],
            SIMD3(repeating: Float(p - Double(i))))
    }
}

struct Frame {
    var size: SIMD4<Float>
    var clock: SIMD4<Float>
    var sound: SIMD4<Float>
    var input: SIMD4<Float>
    var camera: SIMD2<Float>
}

final class Renderer {
    let device: MTLDevice
    let queue: MTLCommandQueue
    let field: MTLComputePipelineState
    let sky, skin, motes, blades, reduce, finish: MTLRenderPipelineState
    let writeDepth, readDepth: MTLDepthStencilState
    let vertices, indices: MTLBuffer
    var hdr: MTLTexture!
    var depth: MTLTexture!
    var bloom: [MTLTexture] = []
    private let columns = 1024, rows = 256

    init(_ gpu: MTLDevice, _ resources: URL, _ output: MTLPixelFormat) throws {
        device = gpu
        queue = gpu.makeCommandQueue()!
        let source = try ["Solar.metal", "Breu.metal"].map {
            try String(contentsOf: resources.appendingPathComponent($0), encoding: .utf8)
        }.joined(separator: "\n")
        let library = try gpu.makeLibrary(source: source, options: nil)
        field = try gpu.makeComputePipelineState(function: library.makeFunction(name: "generate")!)
        func pass(
            _ vs: String, _ fs: String, depth: Bool = false, add: Bool = false,
            format: MTLPixelFormat = .rgba16Float
        ) throws -> MTLRenderPipelineState {
            let spec = MTLRenderPipelineDescriptor()
            spec.vertexFunction = library.makeFunction(name: vs)
            spec.fragmentFunction = library.makeFunction(name: fs)
            let target = spec.colorAttachments[0]!
            target.pixelFormat = format
            if depth { spec.depthAttachmentPixelFormat = .depth32Float }
            if add {
                target.isBlendingEnabled = true
                target.sourceRGBBlendFactor = .one
                target.destinationRGBBlendFactor = .one
            }
            return try gpu.makeRenderPipelineState(descriptor: spec)
        }
        sky = try pass("screenVS", "atmosphere", depth: true)
        skin = try pass("weave", "iridium", depth: true)
        motes = try pass("scatter", "spark", depth: true, add: true)
        blades = try pass("parts", "enamel", depth: true)
        reduce = try pass("screenVS", "down")
        finish = try pass("screenVS", "develop", format: output)
        let ds = MTLDepthStencilDescriptor()
        ds.isDepthWriteEnabled = true
        ds.depthCompareFunction = .lessEqual
        writeDepth = gpu.makeDepthStencilState(descriptor: ds)!
        ds.isDepthWriteEnabled = false
        readDepth = gpu.makeDepthStencilState(descriptor: ds)!
        vertices = gpu.makeBuffer(length: columns * rows * 16, options: .storageModePrivate)!
        var order = [UInt32]()
        for j in 0..<rows {
            for i in 0...columns {
                let k = UInt32(j * (columns + 1) + i)
                order.append(k)
                order.append(k + UInt32(columns + 1))
            }
            order.append(UInt32.max)
        }
        indices = gpu.makeBuffer(bytes: order, length: order.count * 4, options: .storageModeShared)!
    }

    func resize(_ width: Int, _ height: Int) {
        func texture(_ w: Int, _ h: Int, depth: Bool = false) -> MTLTexture {
            let spec = MTLTextureDescriptor.texture2DDescriptor(
                pixelFormat: depth ? .depth32Float : .rgba16Float,
                width: max(1, w), height: max(1, h), mipmapped: false)
            spec.storageMode = depth ? .memoryless : .private
            spec.usage = depth ? [.renderTarget] : [.renderTarget, .shaderRead]
            return device.makeTexture(descriptor: spec)!
        }
        hdr = texture(width, height)
        depth = texture(width, height, depth: true)
        bloom = (1...7).map { texture(width >> $0, height >> $0) }
    }

    func draw(
        _ output: MTLTexture, at seconds: Double, score: Soundtrack, headroom: Float = 1,
        input: SIMD4<Float> = .zero, parallax: SIMD2<Float> = .zero
    ) -> MTLCommandBuffer {
        let w = output.width
        let h = output.height
        if hdr?.width != w || hdr?.height != h { resize(w, h) }
        let t = seconds.truncatingRemainder(dividingBy: duration)
        let clock = score.clock(at: t)
        let beat = clock.y
        let bands = score.spectrum.level(at: t)
        var u = Frame(
            size: SIMD4(Float(w), Float(h), Float(w) / Float(h), headroom),
            clock: clock, sound: SIMD4(bands, score.pulse(at: beat)), input: input,
            camera: parallax)
        let bytes = MemoryLayout<Frame>.stride
        let command = queue.makeCommandBuffer()!
        let compute = command.makeComputeCommandEncoder()!
        compute.setComputePipelineState(field)
        compute.setBytes(&u, length: bytes, index: 0)
        compute.setBuffer(vertices, offset: 0, index: 1)
        compute.dispatchThreads(
            MTLSize(width: columns, height: rows, depth: 1),
            threadsPerThreadgroup: MTLSize(width: 32, height: 4, depth: 1))
        compute.endEncoding()

        func render(_ target: MTLTexture, depth: MTLTexture? = nil) -> MTLRenderCommandEncoder {
            let pass = MTLRenderPassDescriptor()
            pass.colorAttachments[0].texture = target
            pass.colorAttachments[0].loadAction = .dontCare
            pass.colorAttachments[0].storeAction = .store
            if let depth {
                pass.depthAttachment.texture = depth
                pass.depthAttachment.loadAction = .clear
                pass.depthAttachment.clearDepth = 1
                pass.depthAttachment.storeAction = .dontCare
            }
            return command.makeRenderCommandEncoder(descriptor: pass)!
        }
        let enc = render(hdr, depth: depth)
        enc.setVertexBytes(&u, length: bytes, index: 0)
        enc.setFragmentBytes(&u, length: bytes, index: 0)
        enc.setRenderPipelineState(sky)
        enc.setDepthStencilState(writeDepth)
        enc.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        enc.setRenderPipelineState(skin)
        enc.setVertexBuffer(vertices, offset: 0, index: 1)
        enc.drawIndexedPrimitives(
            type: .triangleStrip, indexCount: indices.length / 4, indexType: .uint32,
            indexBuffer: indices, indexBufferOffset: 0)
        enc.setRenderPipelineState(blades)
        enc.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 36, instanceCount: 1152)
        enc.setDepthStencilState(readDepth)
        enc.setRenderPipelineState(motes)
        enc.drawPrimitives(type: .point, vertexStart: 0, vertexCount: 262144)
        enc.endEncoding()
        var last = hdr!
        for target in bloom {
            let blur = render(target)
            blur.setRenderPipelineState(reduce)
            blur.setFragmentTexture(last, index: 0)
            blur.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
            blur.endEncoding()
            last = target
        }
        let post = render(output)
        post.setRenderPipelineState(finish)
        post.setFragmentBytes(&u, length: bytes, index: 0)
        post.setFragmentTexture(hdr, index: 0)
        for (i, tex) in bloom.enumerated() { post.setFragmentTexture(tex, index: i + 1) }
        post.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        post.endEncoding()
        return command
    }
}

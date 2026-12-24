/// The part of Metal that the renderer uses, on WebGL 2. The browser draws at once and in order,
/// so queues and command buffers have nothing left to do.
import Bridge
import Foundation

public enum MTLPixelFormat: Int32 { case rgba8Unorm, rgba16Float, rg32Float, depth32Float, r16Float, bgra8Unorm }
public enum MTLTextureType: Int32 { case type2D, type2DMultisample, type2DArray, type3D }
public enum MTLStorageMode { case shared, `private`, memoryless }
public enum MTLLoadAction { case dontCare, clear, load }
public enum MTLStoreAction { case dontCare, store, multisampleResolve }
public enum MTLDepthResolve { case sample0 }
public enum MTLBlendFactor { case one }
public enum MTLCompareFunction { case lessEqual }
public enum MTLPrimitiveType { case triangle, triangleStrip }
public enum MTLIndexType { case uint32 }
public enum MTLDataType { case bool }
public enum MTLWinding { case counterClockwise }
public enum MTLCullMode { case none, back }
public enum MTLDepthClipMode { case clamp }

public struct MTLResourceOptions: OptionSet {
    public let rawValue: Int
    public init(rawValue: Int) { self.rawValue = rawValue }
    public static let storageModeShared: MTLResourceOptions = []
}

public struct MTLTextureUsage: OptionSet {
    public let rawValue: Int
    public init(rawValue: Int) { self.rawValue = rawValue }
    public static let shaderRead = MTLTextureUsage(rawValue: 1)
    public static let renderTarget = MTLTextureUsage(rawValue: 2)
}

public struct MTLColorWriteMask: OptionSet {
    public let rawValue: Int
    public init(rawValue: Int) { self.rawValue = rawValue }
    public static let all = MTLColorWriteMask(rawValue: 15)
}

public struct MTLClearColor {
    var values: SIMD4<Float>
    public init(red: Double, green: Double, blue: Double, alpha: Double) { values = SIMD4(Float(red), Float(green), Float(blue), Float(alpha)) }
}

public struct MTLRegion { var width, height, depth: Int }
public func MTLRegionMake2D(_ x: Int, _ y: Int, _ width: Int, _ height: Int) -> MTLRegion { MTLRegion(width: width, height: height, depth: 1) }
public func MTLRegionMake3D(_ x: Int, _ y: Int, _ z: Int, _ width: Int, _ height: Int, _ depth: Int) -> MTLRegion { MTLRegion(width: width, height: height, depth: depth) }

// MARK: Resources

public final class MTLTextureDescriptor {
    public var textureType = MTLTextureType.type2D
    public var pixelFormat = MTLPixelFormat.rgba8Unorm
    public var (width, height, depth, arrayLength, mipmapLevelCount, sampleCount) = (1, 1, 1, 1, 1, 1)
    public var storageMode = MTLStorageMode.shared
    public var usage: MTLTextureUsage = .shaderRead

    public init() {}

    public static func texture2DDescriptor(pixelFormat: MTLPixelFormat, width: Int, height: Int, mipmapped: Bool) -> MTLTextureDescriptor {
        let spec = MTLTextureDescriptor()
        (spec.pixelFormat, spec.width, spec.height) = (pixelFormat, width, height)
        if mipmapped { spec.mipmapLevelCount = Int.bitWidth - max(width, height).leadingZeroBitCount }
        return spec
    }
}

public final class MTLTexture {
    public let width, height: Int
    /// Number zero is the canvas of the page.
    let id: Int32

    init(_ spec: MTLTextureDescriptor) {
        (width, height) = (spec.width, spec.height)
        let depth = spec.textureType == .type2DArray ? spec.arrayLength : spec.depth
        id = gl_texture(spec.pixelFormat.rawValue, spec.textureType.rawValue, Int32(width), Int32(height), Int32(depth), Int32(spec.mipmapLevelCount))
    }

    private init(canvas width: Int, _ height: Int) { (self.width, self.height, id) = (width, height, 0) }
    public static func canvas(_ width: Int, _ height: Int) -> MTLTexture { MTLTexture(canvas: width, height) }

    deinit { if id > 0 { gl_drop(id) } }

    public func replace(region r: MTLRegion, mipmapLevel level: Int, slice: Int = 0, withBytes bytes: UnsafeRawPointer, bytesPerRow: Int, bytesPerImage: Int = 0) {
        gl_replace(id, Int32(level), Int32(slice), Int32(r.width), Int32(r.height), Int32(r.depth), bytes, Int32(bytesPerRow * r.height * r.depth))
    }
}

public final class MTLBuffer {
    let id: Int32
    private let memory: UnsafeMutableRawPointer?
    private var stale = false
    /// Bytes worth sending, from the first.
    public var used: Int

    init(_ bytes: UnsafeRawPointer?, _ length: Int) {
        used = length
        memory = bytes == nil ? .allocate(byteCount: length, alignment: 16) : nil
        id = gl_buffer(bytes, Int32(length))
    }

    deinit {
        memory?.deallocate()
        gl_drop(id)
    }

    public func contents() -> UnsafeMutableRawPointer {
        stale = true
        return memory!
    }

    /// Sends what was written since the last drawing.
    func flush() {
        guard stale else { return }
        gl_fill(id, memory, Int32(used))
        stale = false
    }
}

// MARK: Pipelines

public final class MTLFunction {
    let name: String
    let art: Bool
    init(_ name: String, _ art: Bool) { (self.name, self.art) = (name, art) }
}

public final class MTLFunctionConstantValues {
    var art = false
    public init() {}
    public func setConstantValue(_ value: UnsafeRawPointer, type: MTLDataType, index: Int) { art = value.load(as: Bool.self) }
}

public final class MTLLibrary {
    /// `constants` are lines of GLSL that go in front of every shader.
    public init(constants: String) {
        var text = constants
        text.withUTF8 { $0.withMemoryRebound(to: CChar.self) { gl_constants($0.baseAddress, Int32($0.count)) } }
    }
    public func makeFunction(name: String) -> MTLFunction? { MTLFunction(name, false) }
    public func makeFunction(name: String, constantValues: MTLFunctionConstantValues) throws -> MTLFunction { MTLFunction(name, constantValues.art) }
}

public final class MTLRenderPipelineColorAttachmentDescriptor {
    public var pixelFormat = MTLPixelFormat.rgba8Unorm
    public var isBlendingEnabled = false
    public var sourceRGBBlendFactor = MTLBlendFactor.one, destinationRGBBlendFactor = MTLBlendFactor.one
    public var writeMask = MTLColorWriteMask.all
}

public final class MTLRenderPipelineDescriptor {
    public var vertexFunction, fragmentFunction: MTLFunction?
    public let colorAttachments = (0..<4).map { _ in MTLRenderPipelineColorAttachmentDescriptor() }
    public var depthAttachmentPixelFormat: MTLPixelFormat?
    public var rasterSampleCount = 1
    public init() {}
}

public final class MTLRenderPipelineState {
    let id: Int32
    init(_ spec: MTLRenderPipelineDescriptor) {
        var (vertex, fragment) = (spec.vertexFunction!.name, spec.fragmentFunction?.name ?? "")
        let first = spec.colorAttachments[0]
        let (art, add, screen) = (spec.fragmentFunction?.art ?? false, first.isBlendingEnabled, first.pixelFormat == .bgra8Unorm)
        id = vertex.withUTF8 { v in
            fragment.withUTF8 { f in
                v.withMemoryRebound(to: CChar.self) { v in
                    f.withMemoryRebound(to: CChar.self) { f in gl_pipeline(v.baseAddress, Int32(v.count), f.baseAddress, Int32(f.count), art ? 1 : 0, add ? 1 : 0, screen ? 1 : 0) }
                }
            }
        }
    }
}

public final class MTLDepthStencilDescriptor {
    public var depthCompareFunction = MTLCompareFunction.lessEqual
    public var isDepthWriteEnabled = false
    public init() {}
}

public final class MTLDepthStencilState {
    let writes: Bool
    init(_ writes: Bool) { self.writes = writes }
}

// MARK: Drawing

public final class MTLAttachmentDescriptor {
    public var texture, resolveTexture: MTLTexture?
    public var loadAction = MTLLoadAction.dontCare
    public var storeAction = MTLStoreAction.store
    public var clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 1)
    public var clearDepth = 1.0
    public var depthResolveFilter = MTLDepthResolve.sample0
}

public final class MTLRenderPassDescriptor {
    public let colorAttachments = (0..<4).map { _ in MTLAttachmentDescriptor() }
    public let depthAttachment = MTLAttachmentDescriptor()
    public init() {}
}

public final class MTLRenderCommandEncoder {
    init(_ pass: MTLRenderPassDescriptor) {
        let colors = pass.colorAttachments
        let attachments = colors.map { $0.texture?.id ?? 0 } + colors.map { $0.resolveTexture?.id ?? 0 } + [pass.depthAttachment.texture?.id ?? 0, pass.depthAttachment.resolveTexture?.id ?? 0]
        let clears = colors[0].loadAction == .clear || pass.depthAttachment.loadAction == .clear
        gl_begin(attachments, clears ? 1 : colors[0].loadAction == .load ? 2 : 0, colors.flatMap { a in (0..<4).map { a.clearColor.values[$0] } })
    }

    public func endEncoding() { gl_end() }
    public func setRenderPipelineState(_ state: MTLRenderPipelineState) { gl_use(state.id) }
    public func setDepthStencilState(_ state: MTLDepthStencilState) { gl_depth(state.writes ? 1 : 0) }
    public func setDepthClipMode(_ mode: MTLDepthClipMode) {}
    public func setDepthBias(_ bias: Float, slopeScale: Float, clamp: Float) { gl_bias(slopeScale, clamp) }
    public func setFrontFacing(_ winding: MTLWinding) {}
    public func setCullMode(_ mode: MTLCullMode) { gl_cull(mode == .back ? 1 : 0) }
    public func setVertexBytes(_ bytes: UnsafeRawPointer, length: Int, index: Int) { gl_uniform(Int32(index), bytes, Int32(length)) }
    public func setFragmentBytes(_ bytes: UnsafeRawPointer, length: Int, index: Int) { gl_uniform(Int32(index), bytes, Int32(length)) }
    public func setFragmentTexture(_ texture: MTLTexture, index: Int) { gl_bind(Int32(index), texture.id) }
    public func setVertexBuffer(_ buffer: MTLBuffer, offset: Int, index: Int) {
        buffer.flush()
        gl_stream(Int32(index), buffer.id, Int32(offset))
    }
    public func drawPrimitives(type: MTLPrimitiveType, vertexStart: Int, vertexCount: Int, instanceCount: Int = 0) { gl_draw(type == .triangleStrip ? 1 : 0, Int32(vertexCount), Int32(instanceCount)) }
    public func drawIndexedPrimitives(type: MTLPrimitiveType, indexCount: Int, indexType: MTLIndexType, indexBuffer: MTLBuffer, indexBufferOffset: Int, instanceCount: Int = 0) {
        gl_indexed(Int32(indexCount), indexBuffer.id, Int32(indexBufferOffset), Int32(instanceCount))
    }
}

public final class MTLBlitCommandEncoder {
    public func generateMipmaps(for texture: MTLTexture) { gl_mipmaps(texture.id) }
    public func endEncoding() {}
}

public final class MTLCommandBuffer {
    public func makeRenderCommandEncoder(descriptor: MTLRenderPassDescriptor) -> MTLRenderCommandEncoder? { MTLRenderCommandEncoder(descriptor) }
    public func makeBlitCommandEncoder() -> MTLBlitCommandEncoder? { MTLBlitCommandEncoder() }
    public func commit() {}
}

public final class MTLCommandQueue {
    public func makeCommandBuffer() -> MTLCommandBuffer? { MTLCommandBuffer() }
}

public final class MTLDevice {
    public init() {}
    public func makeCommandQueue() -> MTLCommandQueue? { MTLCommandQueue() }
    public func makeBuffer(length: Int, options: MTLResourceOptions) -> MTLBuffer? { MTLBuffer(nil, length) }
    public func makeBuffer(bytes: UnsafeRawPointer, length: Int, options: MTLResourceOptions) -> MTLBuffer? { MTLBuffer(bytes, length) }
    public func makeTexture(descriptor: MTLTextureDescriptor) -> MTLTexture? { MTLTexture(descriptor) }
    public func makeRenderPipelineState(descriptor: MTLRenderPipelineDescriptor) throws -> MTLRenderPipelineState { MTLRenderPipelineState(descriptor) }
    public func makeDepthStencilState(descriptor: MTLDepthStencilDescriptor) -> MTLDepthStencilState? { MTLDepthStencilState(descriptor.isDepthWriteEnabled) }
}

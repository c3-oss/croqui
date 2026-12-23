import CoreGraphics
import Metal
import simd

/// Puts together the pictures of the teaser.
final class Projector {
    private struct Slice { var span, shape: P4 }
    /// How far the edge of a slice leans, for each unit of height.
    static let slant: Float = 0.5

    private let renderer: Renderer
    private let slice, stamp: MTLRenderPipelineState
    private var views: [Int: (view: View, take: Int)] = [:]
    /// A whole picture, before it is cut to its part of the screen.
    private var sheet: MTLTexture?
    private var plates: [CGImage: MTLTexture] = [:]

    init(_ renderer: Renderer) throws {
        self.renderer = renderer
        func pipeline(_ fragment: String, blends: Bool) throws -> MTLRenderPipelineState {
            let spec = MTLRenderPipelineDescriptor()
            spec.vertexFunction = renderer.library.makeFunction(name: "screenVS")
            spec.fragmentFunction = renderer.library.makeFunction(name: fragment)
            let target = spec.colorAttachments[0]!
            target.pixelFormat = .bgra8Unorm
            target.isBlendingEnabled = blends
            (target.sourceRGBBlendFactor, target.destinationRGBBlendFactor) = (.one, .oneMinusSourceAlpha)
            return try renderer.device.makeRenderPipelineState(descriptor: spec)
        }
        slice = try pipeline("sliceFS", blends: false)
        stamp = try pipeline("stampFS", blends: true)
    }

    /// Draws a frame and returns the work the GPU still has to finish.
    func draw(_ picture: Teaser.Picture, time: Double, tube: Float, into target: MTLTexture) -> [MTLCommandBuffer] {
        var work: [MTLCommandBuffer] = []
        func send(_ command: MTLCommandBuffer) {
            command.commit()
            work.append(command)
        }
        let whole = picture.layers.count == 1 && picture.layers[0].span.w >= 1
        if !whole && (sheet?.width != target.width || sheet?.height != target.height) {
            let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: target.width, height: target.height, mipmapped: false)
            (spec.storageMode, spec.usage) = (.private, [.renderTarget, .shaderRead])
            sheet = renderer.device.makeTexture(descriptor: spec)
        }
        for (i, layer) in picture.layers.enumerated() {
            var kept = views[layer.view] ?? (View(), layer.take)
            if kept.take != layer.take { kept.view.cut() }
            kept.take = layer.take
            views[layer.view] = kept
            send(renderer.draw(layer.scene, time: time, captions: true, look: Look(style: layer.style, tube: tube), fade: picture.fade, view: kept.view, into: [whole ? target : sheet!]))
            if whole { continue }
            let command = renderer.queue.makeCommandBuffer()!
            let unit = Float(max(1, target.height / 432))
            var part = Slice(span: layer.span, shape: P4(unit * 4, Projector.slant, layer.rim ? unit * 2 : 0, 0))
            encode(command, slice, target, clear: i == 0) { e in
                e.setFragmentBytes(&part, length: MemoryLayout<Slice>.stride, index: 1)
                e.setFragmentTexture(sheet!, index: 0)
            }
            send(command)
        }
        if !picture.stamps.isEmpty || picture.layers.isEmpty {
            let command = renderer.queue.makeCommandBuffer()!
            if picture.layers.isEmpty { encode(command, nil, target, clear: true) }
            for item in picture.stamps where item.opacity > 0 {
                let plate = plates[item.image] ?? Plate.texture(item.image, renderer.device)
                if plates.count > 200 { plates.removeAll() }
                plates[item.image] = plate
                var place = P4(Float(item.x), Float(item.y), Float(item.unit), item.opacity)
                let (left, top) = (max(0, item.x), max(0, item.y))
                let (right, bottom) = (min(target.width, item.x + plate.width * item.unit), min(target.height, item.y + plate.height * item.unit))
                guard right > left, bottom > top else { continue }
                encode(command, stamp, target, clear: false) { e in
                    e.setScissorRect(MTLScissorRect(x: left, y: top, width: right - left, height: bottom - top))
                    e.setFragmentBytes(&place, length: MemoryLayout<P4>.stride, index: 1)
                    e.setFragmentTexture(plate, index: 0)
                }
            }
            send(command)
        }
        return work
    }

    private func encode(_ command: MTLCommandBuffer, _ state: MTLRenderPipelineState?, _ target: MTLTexture, clear: Bool, _ more: (MTLRenderCommandEncoder) -> Void = { _ in }) {
        let spec = MTLRenderPassDescriptor()
        spec.colorAttachments[0].texture = target
        spec.colorAttachments[0].loadAction = clear ? .clear : .load
        spec.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 1)
        spec.colorAttachments[0].storeAction = .store
        let e = command.makeRenderCommandEncoder(descriptor: spec)!
        if let state {
            e.setRenderPipelineState(state)
            more(e)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        }
        e.endEncoding()
    }
}

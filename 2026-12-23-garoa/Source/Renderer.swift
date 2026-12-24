import Foundation
import Metal
import simd

struct Frame {
    var view, sunView: simd_float4x4
    var right, up, fwd: P4
    var sun, sunColor, sky, ground, fog: P4
    var haze, size, clock, lit, look, post, caption, drift, screen, lap, area, past, turn: P4
}

struct LightPool {
    var place, shape, color: P4
}

/// Where each layer of a pixel-art picture falls on the screen.
private struct Placing {
    var front, back, mix: P4
}

/// Textures one picture is drawn through.
private final class Canvas {
    let width, height: Int
    let pixel: Bool
    let msColor, msNormal, msAlbedo, msDepth, color, normal, albedo, depth, occluded, mirrored, bounced, merged, blocks, picture: MTLTexture
    let downs, ups: [MTLTexture]

    init(_ device: MTLDevice, _ w: Int, _ h: Int, pixel: Bool) {
        (width, height, self.pixel) = (w, h, pixel)
        func make(_ w: Int, _ h: Int, _ format: MTLPixelFormat, samples: Int = 1, mips: Bool = false) -> MTLTexture {
            let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: max(1, w), height: max(1, h), mipmapped: mips)
            if samples > 1 {
                spec.textureType = .type2DMultisample
                spec.sampleCount = samples
                spec.storageMode = .memoryless
                spec.usage = .renderTarget
            } else {
                spec.storageMode = .private
                spec.usage = [.renderTarget, .shaderRead]
            }
            return device.makeTexture(descriptor: spec)!
        }
        let half = pixel ? 1 : 2
        let (aw, ah) = pixel ? (w, h) : (1, 1)
        msColor = make(w, h, .rgba16Float, samples: 4)
        msNormal = make(w, h, .rgba8Unorm, samples: 4)
        msAlbedo = make(aw, ah, .rgba8Unorm, samples: 4)
        msDepth = make(w, h, .depth32Float, samples: 4)
        color = make(w, h, .rgba16Float, mips: pixel)
        normal = make(w, h, .rgba8Unorm)
        albedo = make(aw, ah, .rgba8Unorm)
        depth = make(w, h, .depth32Float)
        occluded = make(w / half, h / half, .rg32Float)
        mirrored = make(w / half, h / half, .rgba16Float)
        bounced = make(pixel ? w / 2 : 1, pixel ? h / 2 : 1, .rgba16Float)
        merged = make(w, h, .rgba16Float)
        blocks = make(aw / 8, ah / 8, .rgba8Unorm)
        picture = make(aw, ah, .rgba8Unorm)
        downs = (1...6).map { make(w >> $0, h >> $0, .rgba16Float) }
        ups = (1...5).map { make(w >> $0, h >> $0, .rgba16Float) }
    }
}

/// A pixel-art picture: its style, the grid it is drawn on and the side it shows.
private struct Layer: Equatable {
    var town, style: Int
    var grid: Grid
    var yaw: Float
}

/// What a canvas holds, and the corners of the part of it that is finished.
private struct Painted {
    var layer: Layer
    var anchor: P2
    var area: P4
    /// Which quarter of the bounced light was the last to be renewed.
    var turn = 0

    func shares(_ next: Painted) -> Bool { layer == next.layer && anchor == next.anchor }
    func serves(_ next: Painted) -> Bool {
        shares(next) && area.x <= next.area.x && area.y <= next.area.y && area.z >= next.area.z && area.w >= next.area.w
    }
}

/// What a running view keeps from one picture to the next.
final class View {
    fileprivate var canvases: [Canvas?] = [nil, nil]
    fileprivate var painted: [Painted?] = [nil, nil]
    fileprivate var front: Layer?
    fileprivate var back: Layer?
    fileprivate var swapped = 0.0
    fileprivate var latest = 0.0
    /// The city on the screen and when it came into view.
    fileprivate var town: Int?
    fileprivate var arrival = -10.0

    /// The next picture starts afresh.
    func cut() { (front, back) = (nil, nil) }
}

final class Renderer {
    static let depthRange: Float = 760
    private let shadowSize: Int

    let device: MTLDevice
    let queue: MTLCommandQueue
    let library: MTLLibrary
    /// Vehicles on the streets of each city, which every style shares.
    private var fleets: [Int: Traffic] = [:]

    private let ground, props, worldShadow, propShadow, pools: MTLRenderPipelineState
    private let occlusion, mirror, composite, down, up, finish: MTLRenderPipelineState
    private let pixelWorld, pixelProps, pixelPools, pixelOcclusion, bounce, pixelComposite, blocks, reduce, screen: MTLRenderPipelineState
    private let writeDepth, readDepth: MTLDepthStencilState
    /// A city in a style. The smooth miniature shows the first one.
    private struct Site: Hashable {
        var town, style: Int

        init(_ town: Int, _ style: Int?) { (self.town, self.style) = (town, style ?? 0) }

        func built(_ gpu: MTLDevice) -> World { World(Cartridge.all[style].kit.init(), Town.all[town], gpu) }
    }
    private var worlds: [Site: World] = [:]
    /// How many stay built once they are out of sight, and the order they were last seen in.
    var room = Int.max
    private var recent: [Site] = []
    /// The one under construction for `ready`.
    private var building: Site?
    /// For live views. What lies beyond the screen stays rough, and bounced light takes four pictures to go round.
    var thrifty = false
    private var moving: [MTLBuffer] = []
    private var poolBuffers: [MTLBuffer] = []
    private var slot = 0
    private let slots: Int
    static let movingLimit = 24_000
    private static let poolLimit = 8_000

    private let shadowMap: MTLTexture
    private let noise: MTLTexture
    private let cubes: [MTLTexture]
    private var plain: Canvas?
    private let main = View()

    private var signs: [String: MTLTexture] = [:]
    private var signUnit: CGFloat = 0
    /// Pixels that the controls cover at the bottom, and at the left above it.
    var foot = 0
    var side = 0
    private var frameCount: Float = 0

    /// `slots` is how many pictures of the city can wait for the GPU at once, `shadows` the side of the shadow map.
    init(_ gpu: MTLDevice, _ library: MTLLibrary, output: MTLPixelFormat = .bgra8Unorm, slots: Int = 6, shadows: Int = 4096) throws {
        device = gpu
        shadowSize = shadows
        self.library = library
        self.slots = slots
        queue = gpu.makeCommandQueue()!

        func pipeline(_ vs: String, _ fs: String?, _ colors: [MTLPixelFormat], depth: Bool = false, samples: Int = 1, add: Bool = false, pixel: Bool = false) throws -> MTLRenderPipelineState {
            let spec = MTLRenderPipelineDescriptor()
            spec.vertexFunction = library.makeFunction(name: vs)
            if let fs {
                let constants = MTLFunctionConstantValues()
                var pixel = pixel
                constants.setConstantValue(&pixel, type: .bool, index: 0)
                spec.fragmentFunction = try library.makeFunction(name: fs, constantValues: constants)
            }
            for (i, format) in colors.enumerated() { spec.colorAttachments[i].pixelFormat = format }
            if depth { spec.depthAttachmentPixelFormat = .depth32Float }
            spec.rasterSampleCount = samples
            if add {
                spec.colorAttachments[0].isBlendingEnabled = true
                spec.colorAttachments[0].sourceRGBBlendFactor = .one
                spec.colorAttachments[0].destinationRGBBlendFactor = .one
                for i in 1..<colors.count { spec.colorAttachments[i].writeMask = [] }
            }
            return try gpu.makeRenderPipelineState(descriptor: spec)
        }
        let scene: [MTLPixelFormat] = [.rgba16Float, .rgba8Unorm]
        ground = try pipeline("worldVS", "surfaceFS", scene, depth: true, samples: 4)
        props = try pipeline("propVS", "surfaceFS", scene, depth: true, samples: 4)
        pools = try pipeline("glowVS", "glowFS", scene, depth: true, samples: 4, add: true)
        worldShadow = try pipeline("worldShadowVS", nil, [], depth: true)
        propShadow = try pipeline("propShadowVS", nil, [], depth: true)
        occlusion = try pipeline("screenVS", "occlusionFS", [.rg32Float])
        mirror = try pipeline("screenVS", "mirrorFS", [.rgba16Float])
        composite = try pipeline("screenVS", "compositeFS", [.rgba16Float])
        down = try pipeline("screenVS", "downFS", [.rgba16Float])
        up = try pipeline("screenVS", "upFS", [.rgba16Float])
        finish = try pipeline("screenVS", "finishFS", [output])
        let flat = scene + [.rgba8Unorm]
        pixelWorld = try pipeline("worldVS", "surfaceFS", flat, depth: true, samples: 4, pixel: true)
        pixelProps = try pipeline("propVS", "surfaceFS", flat, depth: true, samples: 4, pixel: true)
        pixelPools = try pipeline("glowVS", "glowFS", flat, depth: true, samples: 4, add: true, pixel: true)
        pixelOcclusion = try pipeline("screenVS", "occlusionFS", [.rg32Float], pixel: true)
        bounce = try pipeline("screenVS", "bounceFS", [.rgba16Float], pixel: true)
        pixelComposite = try pipeline("screenVS", "compositeFS", [.rgba16Float], pixel: true)
        blocks = try pipeline("screenVS", "blocksFS", [.rgba8Unorm], pixel: true)
        reduce = try pipeline("screenVS", "reduceFS", [.rgba8Unorm], pixel: true)
        screen = try pipeline("screenVS", "screenFS", [output], pixel: true)

        let ds = MTLDepthStencilDescriptor()
        ds.depthCompareFunction = .lessEqual
        ds.isDepthWriteEnabled = true
        writeDepth = gpu.makeDepthStencilState(descriptor: ds)!
        ds.isDepthWriteEnabled = false
        readDepth = gpu.makeDepthStencilState(descriptor: ds)!

        for _ in 0..<slots {
            moving.append(gpu.makeBuffer(length: Renderer.movingLimit * MemoryLayout<Instance>.stride, options: .storageModeShared)!)
            poolBuffers.append(gpu.makeBuffer(length: Renderer.poolLimit * MemoryLayout<LightPool>.stride, options: .storageModeShared)!)
        }

        let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: shadowSize, height: shadowSize, mipmapped: false)
        spec.storageMode = .private
        spec.usage = [.renderTarget, .shaderRead]
        shadowMap = gpu.makeTexture(descriptor: spec)!
        noise = Bake.noise(gpu, queue)
        cubes = Cartridge.all.map { Palette.cube($0.colors, gpu) }
    }

    /// Whether a city is already built in a style.
    func holds(_ town: Int, _ style: Int?) -> Bool { worlds[Site(town, style)] != nil }

    /// A city in a style, built the first time it is seen.
    func world(_ town: Int, _ style: Int?) -> World {
        let site = Site(town, style)
        if recent.last != site { recent = recent.filter { $0 != site } + [site] }
        while recent.count > room { worlds[recent.removeFirst()] = nil }
        if let ready = worlds[site] { return ready }
        let made = site.built(device)
        worlds[site] = made
        return made
    }

    // MARK: Traffic

    private static func fleet(_ town: Int, at time: Double) -> Traffic {
        let made = Traffic(City(Bare(), Town.all[town]))
        made.warm(50, before: time)
        return made
    }

    /// Fills the streets of a city as they are at a given second.
    func warm(_ town: Int, before time: Double) { fleets[town] = Renderer.fleet(town, at: time) }

    /// Moves the vehicles of a city.
    func advance(_ town: Int, to time: Double) {
        if fleets[town] == nil { warm(town, before: time) }
        fleets[town]!.advance(to: time)
    }

    #if !os(WASI)
    /// Whether a city is built in a style and has its vehicles. If not, it starts to be, away from the main thread.
    func ready(_ town: Int, _ style: Int?, at time: Double) -> Bool {
        let site = Site(town, style)
        if worlds[site] != nil && fleets[town] != nil { return true }
        if building != nil { return false }
        building = site
        let (gpu, empty) = (device, fleets[town] == nil)
        let old = worlds[site]
        DispatchQueue.global(qos: .userInitiated).async {
            nonisolated(unsafe) let fleet = empty ? Renderer.fleet(town, at: time) : nil
            let made = old ?? site.built(gpu)
            DispatchQueue.main.async { [self] in
                (worlds[site], building) = (made, nil)
                if let fleet { fleets[town] = fleet }
                // It is the first to go if nobody wants it any more.
                if !recent.contains(site) { recent.insert(site, at: 0) }
            }
        }
        return false
    }
    #endif

    /// Builds a city in all styles at once.
    func prepare(_ town: Int = 0) {
        let gpu = device
        let sites = Cartridge.all.indices.map { Site(town, $0) }.filter { worlds[$0] == nil }
        nonisolated(unsafe) var made: [Site: World] = [:]
        let lock = NSLock()
        DispatchQueue.concurrentPerform(iterations: sites.count) { i in
            let world = sites[i].built(gpu)
            lock.withLock { made[sites[i]] = world }
        }
        worlds.merge(made) { $1 }
        recent += sites
    }

    // MARK: Captions

    private func sign(_ place: Place, _ unit: CGFloat) -> MTLTexture {
        if unit != signUnit {
            signs.removeAll()
            signUnit = unit
        }
        let key = place.name + place.note
        if let ready = signs[key] { return ready }
        let made = Plate.texture(Plate.sign(place.name, place.note, unit: unit), device)
        signs[key] = made
        return made
    }

    private func pixelSign(_ place: Place, _ style: Int) -> MTLTexture {
        let key = "\(style) \(place.name) \(place.note)"
        if let ready = signs[key] { return ready }
        let made = Plate.texture(Hud.sign(place.name, place.note, style: style), device)
        signs[key] = made
        return made
    }

    private func title(_ height: CGFloat, hard: Bool) -> MTLTexture {
        let key = "título \(Int(height)) \(hard)"
        if let ready = signs[key] { return ready }
        let made = Plate.texture(Plate.title(height: height, hard: hard), device)
        signs[key] = made
        return made
    }

    // MARK: Frame

    static func orthographic(_ center: P3, _ right: P3, _ up: P3, _ fwd: P3, _ halfW: Float, _ halfH: Float, _ halfD: Float) -> simd_float4x4 {
        let (r, u, f) = (right / halfW, up / halfH, fwd / (2 * halfD))
        return simd_float4x4(rows: [
            P4(r, -simd_dot(center, r)), P4(u, -simd_dot(center, u)), P4(f, 0.5 - simd_dot(center, f)), P4(0, 0, 0, 1),
        ])
    }

    private func visible(_ tile: Part, _ m: simd_float4x4, _ margin: Float = 1) -> Bool {
        let c = (tile.lo + tile.hi) / 2
        let e = (tile.hi - tile.lo) / 2
        let p = m * P4(c, 1)
        let rows = m.transpose
        for k in 0..<2 {
            let row = P3(rows[k].x, rows[k].y, rows[k].z)
            if abs(p[k]) - simd_dot(abs(row), e) > margin { return false }
        }
        return true
    }

    private static let laps = Town.all.indices.map { Double(Tour($0).duration) }

    /// Everything one picture of the city needs to be drawn.
    private struct Shot {
        var scene: Scene
        var camera: Camera
        var air: Atmosphere
        /// Ground point in the middle of the canvas and half its extents.
        var center: P3
        var half: P2
        var time: Double
        var layer: Layer?
        /// Corners of the part of the canvas that shows, now and in the picture whose bounced light still holds.
        var area = Shot.whole
        var past: P4?
        var turn = 0

        static let whole = P4(-1, -1, 1e5, 1e5)
    }

    /// Encodes one frame into every output. All outputs share one size. Pictures that go on side by side need a view each.
    func draw(_ scene: Scene, time: Double, captions: Bool, look: Look = Look(), fade: Float = 1, view: View? = nil, into outputs: [MTLTexture]) -> MTLCommandBuffer {
        let view = view ?? main
        let (width, height) = (outputs[0].width, outputs[0].height)
        let aspect = Float(width) / Float(height)
        let command = queue.makeCommandBuffer()!
        frameCount += 1
        var camera = scene.camera
        let half = camera.half(aspect)
        let town = Town.all[scene.town]
        var air = Atmosphere(hour: scene.hour, garoa: scene.garoa, over: town)
        // Another city comes up from black.
        if view.town != scene.town { (view.town, view.arrival, view.front, view.back) = (scene.town, view.town == nil ? -10 : time, nil, nil) }
        let fade = time < view.arrival ? fade : fade * smooth(0, 0.7, Float(time - view.arrival))

        guard let style = look.style else {
            view.cut()
            if plain?.width != width || plain?.height != height { plain = Canvas(device, width, height, pixel: false) }
            let canvas = plain!
            var frame = paint(Shot(scene: scene, camera: camera, air: air, center: P3(camera.x, 0, camera.z), half: half, time: time), canvas, command)
            let (plate, box, opacity) = captions ? caption(scene, width, height) : (noise, P4(0, 0, 1, 1), 0)
            (frame.caption, frame.post.y, frame.post.w) = (box, fade, opacity)
            for output in outputs { pass(command, finish, output, &frame, [canvas.merged, canvas.ups[0], plate]) }
            return command
        }

        camera.pitch = Camera.dimetric
        // Free turns go in steps, a quarter turn dissolves into the next side.
        camera.yaw = (camera.yaw / (.pi / 24)).rounded() * (.pi / 24)
        let short = 2 * min(half.x, half.y)
        let elapsed = time - view.latest
        view.latest = time
        let lines = Cartridge.all[style].lines
        // A jump in time starts afresh, a running view dissolves into its next grid or style.
        let running = elapsed > 0 && elapsed < 0.5
        let next = Layer(town: scene.town, style: style, grid: Grid(short: short, lines: lines, keeping: running && view.front?.style == style ? view.front?.grid : nil), yaw: camera.yaw)
        if view.front != next {
            if running, let front = view.front, front.style != style || front.grid != next.grid || abs(front.yaw - next.yaw) > 0.2 {
                view.back = front
                view.swapped = time
                view.canvases.swapAt(0, 1)
                view.painted.swapAt(0, 1)
            } else {
                view.back = nil
            }
            view.front = next
        }
        var blend = Float(1)
        if let old = view.back {
            blend = Float((time - view.swapped) / (old.style == style ? 0.22 : 0.5))
            if blend >= 1 || !running { (view.back, blend) = (nil, 1) }
        }

        var frame: Frame?
        var spots: [P4] = []
        for (i, layer) in [view.front, view.back].enumerated() {
            guard let layer else { continue }
            let cartridge = Cartridge.all[layer.style]
            let size = Grid.canvas(width, height, lines: cartridge.lines)
            if view.canvases[i]?.width != size.x || view.canvases[i]?.height != size.y { (view.canvases[i], view.painted[i]) = (Canvas(device, size.x, size.y, pixel: true), nil) }
            let canvas = view.canvases[i]!
            camera.yaw = layer.yaw
            let (cell, anchor, at) = (layer.grid.cell, layer.grid.anchor(camera), layer.grid.at(camera))
            // Art pixel under the first output pixel, and output pixels per art pixel.
            let stretch = cell * Float(height) / (2 * half.y)
            let middle = P2(Float(size.x), Float(size.y)) / 2 + (at - anchor) * P2(1, -1)
            let across = P2(Float(width), Float(height)) / stretch
            let origin = middle - across / 2
            spots.append(P4(stretch, origin.x, origin.y, 0))
            // Whole blocks of eight, which some styles colour together.
            var next = Painted(layer: layer, anchor: anchor, area: !thrifty ? Shot.whole : P4(lowHalf: ((origin - 3) / 8).rounded(.down) * 8, highHalf: ((origin + across + 3) / 8).rounded(.up) * 8))
            // The view that dissolves away keeps its last picture.
            if i == 0 || view.painted[i]?.serves(next) != true {
                let ahead = P3(camera.forward.x, 0, camera.forward.z) / cosf(camera.pitch)
                let shift = (anchor - at) * cell
                let center = P3(camera.x, 0, camera.z) + camera.right * shift.x + ahead * (shift.y / sinf(camera.pitch))
                air = Atmosphere(hour: scene.hour, garoa: scene.garoa, over: town)
                cartridge.weather(&air)
                let extent = P2(Float(size.x), Float(size.y)) * cell / 2
                let last = thrifty && running ? view.painted[i].flatMap { $0.shares(next) ? $0 : nil } : nil
                next.turn = ((last?.turn ?? 0) + 1) % 4
                let made = paint(Shot(scene: scene, camera: camera, air: air, center: center, half: extent, time: time, layer: layer, area: next.area, past: last?.area, turn: next.turn), canvas, command)
                frame = frame ?? made
                view.painted[i] = next
            }
        }
        var final = frame!
        let (plate, box, opacity) = captions ? pixelCaption(scene, style, width, height) : (noise, P4(0, 0, 1, 1), 0)
        (final.caption, final.post.y, final.post.w) = (box, fade, opacity)
        final.screen = P4(Float(width), Float(height), look.tube, 0)
        var placing = Placing(front: spots[0], back: spots.last!, mix: P4(blend, box.z / Float(plate.width), 0, 0))
        let (canvas, front) = (view.canvases[0]!, view.front!)
        let other = view.back == nil ? canvas : view.canvases[1]!
        let guises = [front, view.back ?? front].map { Cartridge.all[$0.style].guise }
        for output in outputs {
            pass(command, screen, output, &final, [canvas.picture, canvas.ups[1], canvas.ups[3], other.picture, other.ups[1], other.ups[3], plate, cubes[style]]) { e in
                e.setFragmentBytes(&placing, length: MemoryLayout<Placing>.stride, index: 2)
                e.setFragmentBytes(guises, length: MemoryLayout<Guise>.stride * 2, index: 3)
            }
        }
        return command
    }

    private func caption(_ scene: Scene, _ width: Int, _ height: Int) -> (MTLTexture, P4, Float) {
        let (w, h, short) = (Float(width), Float(height), Float(min(width, height)))
        if scene.title > 0.002 {
            let plate = title(CGFloat((short * 0.3).rounded()), hard: false)
            return (plate, P4((w - Float(plate.width)) / 2, (h - Float(plate.height)) / 2, Float(plate.width), Float(plate.height)), scene.title)
        }
        guard let place = scene.caption, scene.opacity > 0.002 else { return (noise, P4(0, 0, 1, 1), 0) }
        let plate = sign(place, CGFloat((short * 0.0235).rounded()))
        let margin = short * 0.055
        let x = Float(side) + margin - (1 - scene.opacity) * short * 0.02
        return (plate, P4(x, h - max(margin * (w < h ? 3 : 1), Float(foot) + margin / 2) - Float(plate.height), Float(plate.width), Float(plate.height)), scene.opacity)
    }

    /// Captions of the pixel-art styles, enlarged by a whole number.
    private func pixelCaption(_ scene: Scene, _ style: Int, _ width: Int, _ height: Int) -> (MTLTexture, P4, Float) {
        let named = scene.title > 0.002
        guard named || (scene.caption != nil && scene.opacity > 0.002) else { return (noise, P4(0, 0, 1, 1), 0) }
        let plate = named ? title(88, hard: true) : pixelSign(scene.caption!, style)
        let margin = 16
        let unit = max(1, min(Int((Float(min(width, height)) / 300).rounded()), (width - side) / (plate.width + 2 * margin)))
        let room = SIMD2(width / unit, height / unit)
        let size = SIMD2(plate.width, plate.height)
        let corner = named ? (room &- size) / 2 : SIMD2(side / unit + margin, room.y - max(margin * (width < height ? 3 : 1), foot / unit + 6) - size.y)
        return (plate, P4(Float(corner.x), Float(corner.y), Float(size.x), Float(size.y)) * Float(unit), named ? scene.title : scene.opacity)
    }

    private func pass(_ command: MTLCommandBuffer, _ state: MTLRenderPipelineState, _ target: MTLTexture, _ frame: inout Frame, _ inputs: [MTLTexture], keep: Bool = false, _ more: (MTLRenderCommandEncoder) -> Void = { _ in }) {
        let spec = MTLRenderPassDescriptor()
        spec.colorAttachments[0].texture = target
        spec.colorAttachments[0].loadAction = keep ? .load : .dontCare
        spec.colorAttachments[0].storeAction = .store
        let e = command.makeRenderCommandEncoder(descriptor: spec)!
        e.setRenderPipelineState(state)
        e.setFragmentBytes(&frame, length: MemoryLayout<Frame>.stride, index: 1)
        more(e)
        for (i, t) in inputs.enumerated() { e.setFragmentTexture(t, index: i) }
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        e.endEncoding()
    }

    /// Draws the lit city on a canvas, up to bloom or, for a style, up to its finished picture.
    private func paint(_ shot: Shot, _ canvas: Canvas, _ command: MTLCommandBuffer) -> Frame {
        let (scene, camera, air, center, half, time) = (shot.scene, shot.camera, shot.air, shot.center, shot.half, shot.time)
        let (w, h) = (canvas.width, canvas.height)
        let grid = shot.layer?.grid
        let art = grid != nil
        let world = world(shot.scene.town, shot.layer?.style)
        let kit = world.city.kit
        var guise = shot.layer.map { Cartridge.all[$0.style].guise } ?? Guise()
        slot = (slot + 1) % slots
        let slot = slot
        let view = Renderer.orthographic(center, camera.right, camera.up, camera.forward, half.x, half.y, Renderer.depthRange)

        // The shadow frame covers the visible ground plus whatever can shade it.
        let reach = min(420, hypotf(half.x, half.y / sinf(camera.pitch)) + 16)
        let sunRight = simd_normalize(simd_cross(abs(air.sun.y) > 0.98 ? P3(1, 0, 0) : P3(0, 1, 0), air.sun))
        let sunUp = simd_cross(air.sun, sunRight)
        let texel = 2 * reach / Float(shadowSize)
        var anchor = center
        anchor -= sunRight * (simd_dot(center, sunRight) - (simd_dot(center, sunRight) / texel).rounded() * texel)
        anchor -= sunUp * (simd_dot(center, sunUp) - (simd_dot(center, sunUp) / texel).rounded() * texel)
        let sunView = Renderer.orthographic(anchor, sunRight, sunUp, -air.sun, reach, reach, Renderer.depthRange)

        // Only what stands between the sun and the view can throw a shadow into it.
        let ahead = P3(camera.forward.x, 0, camera.forward.z) / cosf(camera.pitch)
        var (low, high) = (P2(repeating: 1e9), P2(repeating: -1e9))
        for y in [world.floor, world.top] {
            for corner in [P2(-1, -1), P2(1, -1), P2(-1, 1), P2(1, 1)] {
                let p = center + camera.right * (corner.x * half.x) + ahead * ((corner.y * half.y - y * cosf(camera.pitch)) / sinf(camera.pitch)) + P3(0, y, 0)
                let q = P2(simd_dot(p, sunRight), simd_dot(p, sunUp))
                (low, high) = (pointwiseMin(low, q), pointwiseMax(high, q))
            }
        }
        let (mid, wide) = ((low + high) / 2, (high - low) / 2 + 2 + 3 * texel)
        let casting = Renderer.orthographic(sunRight * mid.x + sunUp * mid.y, sunRight, sunUp, -air.sun, wide.x, wide.y, Renderer.depthRange)

        let night = air.night
        let scale = Float(h) / (2 * half.y)
        var drift = P2(simd_dot(center, camera.right), simd_dot(center, camera.up)) * scale
        if art { drift = drift.rounded(.toNearestOrAwayFromZero) }
        // Small animations of the pixel art advance ten times a second.
        let clock = art ? (time * 10).rounded(.down) / 10 : time
        var frame = Frame(
            view: view, sunView: sunView, right: P4(camera.right, 0), up: P4(camera.up, 0), fwd: P4(camera.forward, 0),
            sun: P4(air.sun, texel), sunColor: P4(air.sunColor, 0), sky: P4(air.sky, 0), ground: P4(air.ground, 0), fog: P4(air.fog, 0),
            haze: P4(6, 74, 214, 222), size: P4(Float(w), Float(h), half.x, half.y),
            clock: P4(Float(clock.truncatingRemainder(dividingBy: 7200)), scene.hour, air.night, scene.garoa),
            lit: P4(air.homes, air.offices, air.mist, Renderer.depthRange),
            look: P4(max(1, Float(h) / 1400), art ? smooth(1, 4, scale) * 0.7 + 0.3 : smooth(1.6, 7, scale / max(1, Float(h) / 1080)) * 0.8 + 0.12, scene.tilt, air.exposure),
            post: P4(mix(0.05, 0.13, air.night), 1, frameCount, 0), caption: P4(0, 0, 1, 1),
            drift: art ? P4(drift.x, -drift.y, drift.x, -drift.y) : P4(drift.x, -drift.y, 0, 0),
            screen: P4(Float(w), Float(h), 0, mix(0.7, 1.9, night)),
            lap: P4(Float((time / Renderer.laps[scene.town]).truncatingRemainder(dividingBy: 1)), Float((time * 20).rounded(.down) / 20), camera.x, camera.z), area: shot.area, past: shot.past ?? .zero, turn: P4(shot.past == nil ? -1 : Float(shot.turn), 0, 0, 0))

        // Gather everything that moves, grouped by mesh. On a grid each one keeps its pixels while it moves.
        let seat = { (p: P3) in grid?.snapped(p, camera) ?? p }
        let shown = grid.map { $0.cell * Cartridge.all[shot.layer!.style].lines } ?? camera.zoom
        var groups: [[Instance]] = Array(repeating: [], count: Prop.limit)
        let glows = poolBuffers[slot].contents().bindMemory(to: LightPool.self, capacity: Renderer.poolLimit)
        var glowCount = 0
        let range = hypotf(half.x, half.y / sinf(camera.pitch)) + 14
        func put(_ prop: Prop, _ instance: Instance) {
            let p = P2(instance.place.x - center.x, instance.place.z - center.z)
            guard simd_length_squared(p) < range * range || instance.place.y > 8 else { return }
            var instance = instance
            instance.place = P4(seat(P3(instance.place.x, instance.place.y, instance.place.z)), instance.place.w)
            groups[prop.index].append(instance)
        }
        var shows = false
        func show(_ prop: Prop, _ instance: Instance) {
            let seen = kit.cast(prop, instance, Float(clock))
            shows = seen != nil
            if let seen { put(seen.0, seen.1) }
        }
        world.life.emit(time, garoa: scene.garoa, crowd: shown < kit.crowd, show)
        kit.emit(Float(time), put)
        fleets[shot.scene.town]?.emit(time, show) { p, yaw, power in
            guard shows, kit.headlights, night > 0.1, glowCount < Renderer.poolLimit, simd_length_squared(P2(p.x - center.x, p.z - center.z)) < range * range else { return }
            let p = seat(p)
            glows[glowCount] = LightPool(place: P4(p.x, p.y + 0.03, p.z, yaw), shape: P4(1.5, 0.62, 0, 0) * (0.6 + 0.4 * power), color: P4(P3(1, 0.86, 0.6) * 0.3 * night * power, 0))
            glowCount += 1
        }
        let stream = moving[slot].contents().bindMemory(to: Instance.self, capacity: Renderer.movingLimit)
        var batches: [(Prop, Int, Int)] = []
        var used = 0
        for (i, list) in groups.enumerated() {
            let count = min(list.count, Renderer.movingLimit - used)
            if count <= 0 { continue }
            list.withUnsafeBufferPointer { (stream + used).update(from: $0.baseAddress!, count: count) }
            batches.append((Prop(index: i), used, count))
            used += count
        }

        #if os(WASI)
        // A page copies them to the GPU.
        moving[slot].used = used * MemoryLayout<Instance>.stride
        poolBuffers[slot].used = glowCount * MemoryLayout<LightPool>.stride
        #endif

        func solids(_ e: MTLRenderCommandEncoder, _ frames: [simd_float4x4], _ cityState: MTLRenderPipelineState, _ propState: MTLRenderPipelineState) {
            e.setVertexBytes(&frame, length: MemoryLayout<Frame>.stride, index: 1)
            e.setRenderPipelineState(cityState)
            e.setVertexBuffer(world.vertices, offset: 0, index: 0)
            for tile in world.parts where frames.allSatisfy({ visible(tile, $0) }) {
                e.drawIndexedPrimitives(type: .triangle, indexCount: tile.count, indexType: .uint32, indexBuffer: world.indices, indexBufferOffset: tile.first * 4)
            }
            e.setRenderPipelineState(propState)
            for (prop, set) in world.planted {
                guard let mesh = world.meshes[prop] else { continue }
                e.setVertexBuffer(mesh.vertices, offset: 0, index: 0)
                // Neighbours in the buffer go together.
                var (first, count) = (0, 0)
                func plant() {
                    if count == 0 { return }
                    e.setVertexBuffer(set.buffer, offset: first * MemoryLayout<Instance>.stride, index: 2)
                    e.drawIndexedPrimitives(type: .triangle, indexCount: mesh.count, indexType: .uint32, indexBuffer: mesh.indices, indexBufferOffset: 0, instanceCount: count)
                }
                for tile in set.parts where frames.allSatisfy({ visible(tile, $0) }) {
                    if tile.first != first + count {
                        plant()
                        (first, count) = (tile.first, 0)
                    }
                    count += tile.count
                }
                plant()
            }
            for (prop, first, count) in batches {
                guard let mesh = world.meshes[prop] else { continue }
                e.setVertexBuffer(mesh.vertices, offset: 0, index: 0)
                e.setVertexBuffer(moving[slot], offset: first * MemoryLayout<Instance>.stride, index: 2)
                e.drawIndexedPrimitives(type: .triangle, indexCount: mesh.count, indexType: .uint32, indexBuffer: mesh.indices, indexBufferOffset: 0, instanceCount: count)
            }
        }

        let shade = MTLRenderPassDescriptor()
        shade.depthAttachment.texture = shadowMap
        shade.depthAttachment.loadAction = .clear
        shade.depthAttachment.storeAction = .store
        shade.depthAttachment.clearDepth = 1
        let s = command.makeRenderCommandEncoder(descriptor: shade)!
        s.setDepthStencilState(writeDepth)
        s.setDepthClipMode(.clamp)
        s.setDepthBias(0, slopeScale: 1.6, clamp: 0.01)
        solids(s, [sunView, casting], worldShadow, propShadow)
        s.endEncoding()

        let main = MTLRenderPassDescriptor()
        for (i, pair) in ([(canvas.msColor, canvas.color), (canvas.msNormal, canvas.normal)] + (art ? [(canvas.msAlbedo, canvas.albedo)] : [])).enumerated() {
            main.colorAttachments[i].texture = pair.0
            main.colorAttachments[i].resolveTexture = pair.1
            main.colorAttachments[i].loadAction = .clear
            main.colorAttachments[i].storeAction = .multisampleResolve
        }
        main.colorAttachments[0].clearColor = MTLClearColor(red: Double(air.fog.x), green: Double(air.fog.y), blue: Double(air.fog.z), alpha: 1)
        main.colorAttachments[1].clearColor = MTLClearColor(red: 0.5, green: 1, blue: 0.5, alpha: 0)
        main.depthAttachment.texture = canvas.msDepth
        main.depthAttachment.resolveTexture = canvas.depth
        main.depthAttachment.depthResolveFilter = .sample0
        main.depthAttachment.loadAction = .clear
        main.depthAttachment.storeAction = .multisampleResolve
        main.depthAttachment.clearDepth = 1
        let e = command.makeRenderCommandEncoder(descriptor: main)!
        e.setDepthStencilState(writeDepth)
        e.setFrontFacing(.counterClockwise)
        e.setCullMode(.back)
        e.setFragmentBytes(&frame, length: MemoryLayout<Frame>.stride, index: 1)
        e.setFragmentBytes(&guise, length: MemoryLayout<Guise>.stride, index: 3)
        for (i, t) in [shadowMap, world.heights, world.lamps, noise, world.sheet, world.shine].enumerated() { e.setFragmentTexture(t, index: i) }
        e.setFragmentBytes(world.covers, length: MemoryLayout<P4>.stride * world.covers.count, index: 4)
        if guise.ruin.x > 0 { e.setCullMode(.none) }
        solids(e, [view], art ? pixelWorld : ground, art ? pixelProps : props)
        if glowCount > 0 {
            e.setRenderPipelineState(art ? pixelPools : pools)
            e.setDepthStencilState(readDepth)
            e.setCullMode(.none)
            e.setVertexBuffer(poolBuffers[slot], offset: 0, index: 2)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: glowCount)
        }
        e.endEncoding()

        func step(_ state: MTLRenderPipelineState, _ target: MTLTexture, _ inputs: [MTLTexture], keep: Bool = false) {
            pass(command, state, target, &frame, inputs, keep: keep) { if art { $0.setFragmentBytes(&guise, length: MemoryLayout<Guise>.stride, index: 3) } }
        }
        let c = canvas
        step(art ? pixelOcclusion : occlusion, c.occluded, [c.depth, c.normal])
        step(mirror, c.mirrored, [c.color, c.normal, c.depth])
        if art {
            let blit = command.makeBlitCommandEncoder()!
            blit.generateMipmaps(for: c.color)
            blit.endEncoding()
            step(bounce, c.bounced, [c.color, c.normal, c.depth], keep: shot.past != nil)
            step(pixelComposite, c.merged, [c.color, c.normal, c.depth, c.occluded, c.mirrored, c.bounced, c.albedo])
        } else {
            step(composite, c.merged, [c.color, c.normal, c.depth, c.occluded, c.mirrored])
        }
        for (i, target) in c.downs.enumerated() { step(down, target, [i == 0 ? c.merged : c.downs[i - 1]]) }
        // Pixel art has no use for the finest bloom, and only two colours need blocks.
        for i in stride(from: c.ups.count - 1, through: art ? 1 : 0, by: -1) { step(up, c.ups[i], [i == c.ups.count - 1 ? c.downs[i + 1] : c.ups[i + 1], c.downs[i]]) }
        if let layer = shot.layer {
            if guise.display.w > 0 { step(blocks, c.blocks, [c.merged]) }
            step(reduce, c.picture, [c.merged, c.ups[1], cubes[layer.style], c.blocks, c.normal])
        }
        return frame
    }
}

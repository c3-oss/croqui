import AVFoundation
import MetalKit

/// The window onto a visit: draws it and records it. On a Mac it also hands it keys and gestures.
final class Stage: MTKView, MTKViewDelegate {
    let renderer: Renderer
    let visit: Visit
    private let sound: Sound?
    private(set) var movie: Movie?
    private var movieURL: URL?
    private var movieStart = 0.0

    private var previous = CACurrentMediaTime()
    private var pace = Pace()
    /// The style and the city on the screen, which wait until the next ones are built.
    private var drawn: Look
    private var shown: Scene
    private let inFlight = DispatchSemaphore(value: 2)
    var onFrame: () -> Void = {}
    /// Where recordings go, and who hears about them.
    var films = FileManager.default.temporaryDirectory
    var saved: (URL) -> Void = { _ in }
    var failed: (Error) -> Void = { _ in }
    var keep: (String, Any) -> Void {
        get { visit.keep }
        set { visit.keep = newValue }
    }

    var touring: Bool { visit.touring }
    var look: Look { visit.look }
    var lobby: Menu? { visit.lobby }
    var bare: Bool { visit.bare }
    var status: Status { visit.status }

    init(_ gpu: MTLDevice, _ resources: URL, _ rect: CGRect, touring: Bool, look: Look, town: Int, sound: Sound?) throws {
        #if os(iOS)
        renderer = try Renderer(gpu, resources, slots: 3, shadows: 2048)
        renderer.room = 3
        pace = .phone
        _ = renderer.world(town, look.style)
        #else
        renderer = try Renderer(gpu, resources)
        renderer.room = 14
        renderer.prepare(town)
        #endif
        renderer.thrifty = true
        drawn = look
        visit = Visit(touring: touring, look: look, town: town, sound: sound)
        shown = visit.current
        self.sound = sound
        super.init(frame: rect, device: gpu)
        renderer.warm(town, before: visit.time)
        colorPixelFormat = .bgra8Unorm
        (layer as? CAMetalLayer)?.colorspace = CGColorSpace(name: CGColorSpace.sRGB)
        autoResizeDrawable = false
        preferredFramesPerSecond = 60
        delegate = self
        visit.size = P2(Float(rect.width), Float(rect.height))
        visit.onStyle = { [unowned self] in
            pace.reset()
            fit()
        }
        visit.toggleRecording = { [unowned self] in toggleRecording() }
        visit.recording = { [unowned self] in movie == nil ? nil : Int(CACurrentMediaTime() - movieStart) }
    }

    required init(coder: NSCoder) { fatalError() }

    func perform(_ command: Command) { visit.perform(command) }
    func releaseKeys() { visit.releaseKeys() }

    // MARK: Drawing

    #if os(macOS)
    override func layout() {
        super.layout()
        measure()
    }

    private var pixels: CGSize { convertToBacking(bounds).size }
    private var unseen: Bool { window.map { !$0.isVisible || $0.isMiniaturized } ?? true }
    #else
    override func layoutSubviews() {
        super.layoutSubviews()
        measure()
    }

    /// Pixels of the screen in a point.
    var density: CGFloat { window?.windowScene?.screen.nativeScale ?? traitCollection.displayScale }
    private var pixels: CGSize { CGSize(width: bounds.width * density, height: bounds.height * density) }
    private var unseen: Bool { window == nil }
    #endif

    private func measure() {
        visit.size = P2(Float(bounds.width), Float(bounds.height))
        fit()
    }

    private func fit() {
        // A live recording keeps the size it started with.
        if movie != nil { return }
        let size = pixels
        guard size.width > 1, size.height > 1 else { return }
        let (width, height) = pace.size(Float(size.width), Float(size.height), smooth: look.style == nil)
        let next = CGSize(width: width, height: height)
        if drawableSize != next { drawableSize = next }
    }

    func mtkView(_ view: MTKView, drawableSizeWillChange size: CGSize) {}

    func draw(in view: MTKView) {
        guard !unseen else { return }
        let now = CACurrentMediaTime()
        let dt = min(0.1, now - previous)
        previous = now
        if pace.count(now) { fit() }
        let scene = visit.advance(dt)
        let ready = renderer.ready(scene.town, look.style, at: visit.time)
        if ready { drawn = look }
        if ready || scene.town == shown.town { shown = scene }
        renderer.advance(shown.town, to: visit.time)
        onFrame()

        // Holding a drawable while the GPU is busy can starve the window for a whole second.
        inFlight.wait()
        guard let drawable = currentDrawable else {
            inFlight.signal()
            return
        }
        var outputs = [drawable.texture]
        let shot = movie?.width == drawable.texture.width && movie?.height == drawable.texture.height ? movie?.frame() : nil
        if let shot { outputs.append(shot.2) }
        let command = renderer.draw(shown, time: visit.time, captions: visit.captions, look: drawn, into: outputs)
        let stamp = CMTime(seconds: now - movieStart, preferredTimescale: 6000)
        let recorder = movie
        command.addCompletedHandler { [inFlight] done in
            if let error = done.error { fputs("\(error)\n", stderr) }
            if let shot, let recorder { withExtendedLifetime(shot.1) { try? recorder.append(shot.0, at: stamp, wait: false) } }
            inFlight.signal()
        }
        command.present(drawable)
        command.commit()
    }

    private func toggleRecording() {
        if let active = movie {
            movie = nil
            sound?.listen(nil)
            let url = movieURL!
            DispatchQueue.global().asyncAfter(deadline: .now() + 0.3) { [saved, failed] in
                do {
                    try active.finish()
                    DispatchQueue.main.async { saved(url) }
                } catch { DispatchQueue.main.async { failed(error) } }
            }
        } else {
            let stamp = DateFormatter()
            stamp.locale = Locale(identifier: "en_US_POSIX")
            stamp.dateFormat = "yyyy-MM-dd HH.mm.ss"
            let url = films.appendingPathComponent("garoa \(stamp.string(from: Date())).mp4")
            do {
                let made = try Movie(url, renderer.device, width: Int(drawableSize.width), height: Int(drawableSize.height), fps: 60, live: true, sound: sound != nil)
                let start = CACurrentMediaTime()
                (movie, movieURL, movieStart) = (made, url, start)
                sound?.listen { try? made.append($0, from: $1 - start, wait: false) }
            } catch { failed(error) }
        }
    }

    #if os(macOS)
    // MARK: Input

    override var acceptsFirstResponder: Bool { true }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

    private func name(_ event: NSEvent) -> String {
        let names: [UInt16: String] = [123: "left", 124: "right", 125: "down", 126: "up", 36: "enter", 76: "enter", 53: "escape"]
        return names[event.keyCode] ?? event.charactersIgnoringModifiers?.lowercased() ?? ""
    }

    override func keyDown(with event: NSEvent) {
        let flags = event.modifierFlags
        if !visit.press(key: name(event), shift: flags.contains(.shift), command: flags.contains(.command), repeated: event.isARepeat) { super.keyDown(with: event) }
    }

    override func keyUp(with event: NSEvent) { visit.release(key: name(event)) }

    override func resignFirstResponder() -> Bool {
        releaseKeys()
        return super.resignFirstResponder()
    }

    /// Point under the pointer, counted from the middle of the view with y up.
    private func spot(_ event: NSEvent) -> (x: Float, y: Float) {
        let p = convert(event.locationInWindow, from: nil)
        return (Float(p.x - bounds.midX), Float(p.y - bounds.midY))
    }

    override func mouseDown(with event: NSEvent) { visit.grab() }

    override func mouseDragged(with event: NSEvent) {
        if event.modifierFlags.contains(.option) { return rightMouseDragged(with: event) }
        visit.drag(Float(event.deltaX), Float(event.deltaY))
    }

    override func mouseUp(with event: NSEvent) {
        visit.release()
        let p = spot(event)
        if event.clickCount == 2 { visit.approach(p.x, p.y) }
    }

    override func rightMouseDown(with event: NSEvent) { visit.grab(turning: true) }
    override func rightMouseDragged(with event: NSEvent) { visit.swivel(Float(event.deltaX)) }
    override func rightMouseUp(with event: NSEvent) { visit.release() }

    override func scrollWheel(with event: NSEvent) {
        if event.phase == [] && event.momentumPhase == [] && !event.hasPreciseScrollingDeltas {
            zoom(expf(-Float(event.scrollingDeltaY) * 0.08), event)
        } else if event.modifierFlags.contains(.command) || event.modifierFlags.contains(.option) {
            zoom(expf(-Float(event.scrollingDeltaY) * 0.008), event)
        } else if event.momentumPhase == [] || !touring {
            visit.scroll(Float(event.scrollingDeltaX), Float(event.scrollingDeltaY))
        }
    }

    override func magnify(with event: NSEvent) { zoom(expf(-Float(event.magnification) * 1.1), event) }

    private func zoom(_ factor: Float, _ event: NSEvent) {
        let p = spot(event)
        visit.zoom(factor, p.x, p.y)
    }
    #endif
}

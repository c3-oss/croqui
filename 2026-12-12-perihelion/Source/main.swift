import AppKit
import MetalKit

final class Stage: MTKView, MTKViewDelegate {
    let renderer: Renderer
    let player: Player
    private var parallax = SIMD2<Float>.zero
    private var target = SIMD4<Float>.zero
    private var gesture = SIMD4<Float>.zero
    private var previous = CACurrentMediaTime()
    private var sampleStart = CACurrentMediaTime()
    private var frames = 0
    private var scale = 1.0
    private var headroom: Float = 1
    private(set) var renderedFrames = 0
    private let inFlight = DispatchSemaphore(value: 3)

    init(_ gpu: MTLDevice, _ resources: URL, _ rect: NSRect) throws {
        renderer = try Renderer(gpu, resources, .rgba16Float)
        player = try Player(Soundtrack(in: resources))
        super.init(frame: rect, device: gpu)
        colorPixelFormat = .rgba16Float
        colorspace = CGColorSpace(name: CGColorSpace.extendedLinearSRGB)
        (layer as? CAMetalLayer)?.wantsExtendedDynamicRangeContent = true
        autoResizeDrawable = false
        preferredFramesPerSecond = 60
        autoresizingMask = [.width, .height]
        delegate = self
    }

    required init(coder: NSCoder) { fatalError() }
    override var acceptsFirstResponder: Bool { true }

    override func layout() {
        super.layout()
        fit()
    }

    private func fit() {
        let size = convertToBacking(bounds).size
        guard size.width > 1, size.height > 1 else { return }
        let factor = min(scale, sqrt(5_950_000 / (size.width * size.height)))
        let next = CGSize(width: (size.width * factor).rounded(), height: (size.height * factor).rounded())
        if drawableSize != next { drawableSize = next }
    }

    func mtkView(_ view: MTKView, drawableSizeWillChange size: CGSize) {}

    func draw(in view: MTKView) {
        guard let window, window.isVisible, !window.isMiniaturized else { return }
        let now = CACurrentMediaTime()
        let dt = Float(min(0.1, now - previous))
        previous = now
        frames += 1
        if now - sampleStart > 1.3 {
            let fps = Double(frames) / (now - sampleStart)
            if fps < 54 {
                scale = max(0.67, scale - 0.075)
            } else if fps > 59 && scale < 1 {
                scale = min(1, scale + 0.025)
            }
            frames = 0
            sampleStart = now
            fit()
        }
        let edr = max(1, Float(window.screen?.maximumExtendedDynamicRangeColorComponentValue ?? 1))
        headroom += (edr - headroom) * (1 - exp(-3 * dt))
        gesture += (target - gesture) * (1 - exp(-9 * dt))
        if target != .zero || gesture.z > 0.0001 { player.bend(gesture) }
        let p = convert(window.mouseLocationOutsideOfEventStream, from: nil)
        let aim =
            bounds.contains(p) && window.isKeyWindow
            ? SIMD2(Float(p.x / bounds.width) * 2 - 1, Float(p.y / bounds.height) * 2 - 1) : .zero
        parallax += (aim - parallax) * (1 - exp(-4 * dt))
        guard let drawable = currentDrawable else { return }
        inFlight.wait()
        let job = renderer.draw(
            drawable.texture, at: player.position, score: player.score, headroom: headroom, input: gesture,
            parallax: parallax)
        job.addCompletedHandler { [inFlight] command in
            if let error = command.error { fputs("\(error)\n", stderr) }
            inFlight.signal()
        }
        job.present(drawable)
        job.commit()
        renderedFrames += 1
    }

    func playPause() {
        player.toggle()
        isPaused = !player.playing
        previous = CACurrentMediaTime()
        sampleStart = previous
        frames = 0
    }

    func move(_ section: Int) {
        player.seek(player.score.starts[(section + 8) % 8])
        if isPaused { draw() }
    }

    override func keyDown(with event: NSEvent) {
        if event.isARepeat { return }
        switch event.keyCode {
        case 123: move(player.score.section(at: player.position) - 1)
        case 124: move(player.score.section(at: player.position) + 1)
        case 53:
            if window?.styleMask.contains(.fullScreen) == true {
                window?.toggleFullScreen(nil)
            } else {
                window?.performClose(nil)
            }
        default:
            let key = event.charactersIgnoringModifiers?.lowercased() ?? ""
            switch key {
            case " ": playPause()
            case "f": window?.toggleFullScreen(nil)
            case "m": player.muted.toggle()
            case "r": move(0)
            default:
                if let n = Int(key), (1...8).contains(n) { move(n - 1) } else { super.keyDown(with: event) }
            }
        }
    }

    private func drag(_ event: NSEvent) {
        let p = convert(event.locationInWindow, from: nil)
        target = SIMD4(Float(p.x / bounds.width) * 2 - 1, Float(p.y / bounds.height) * 2 - 1, 1, 0)
        target = simd_clamp(target, SIMD4(repeating: -1), SIMD4(repeating: 1))
    }
    override func mouseDown(with event: NSEvent) { drag(event) }
    override func mouseDragged(with event: NSEvent) { drag(event) }
    override func mouseUp(with event: NSEvent) { target = .zero }
}

final class Concert: NSObject, NSApplicationDelegate, NSWindowDelegate {
    private let gpu: MTLDevice
    private let resources: URL
    private var window: NSWindow!
    private var stage: Stage!
    private let check = CommandLine.arguments.contains("--check")

    init(_ gpu: MTLDevice, _ resources: URL) {
        self.gpu = gpu
        self.resources = resources
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let available = NSScreen.main!.visibleFrame
        let width = min(available.width * 0.86, available.height * 1.46)
        let rect = NSRect(x: 0, y: 0, width: width.rounded(), height: (width * 9 / 16).rounded())
        do { stage = try Stage(gpu, resources, rect) } catch {
            if check {
                fputs("\(error)\n", stderr)
                exit(1)
            }
            NSApp.presentError(error)
            NSApp.terminate(nil)
            return
        }
        if check { stage.player.muted = true }
        window = NSWindow(
            contentRect: rect,
            styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView],
            backing: .buffered, defer: false)
        window.title = "perihelion · Breu"
        window.titlebarAppearsTransparent = true
        window.titleVisibility = .hidden
        window.appearance = NSAppearance(named: .darkAqua)
        window.backgroundColor = .black
        window.isReleasedWhenClosed = false
        window.minSize = NSSize(width: 620, height: 360)
        window.collectionBehavior = .fullScreenPrimary
        window.delegate = self
        window.contentView = stage
        window.center()
        menus()
        window.makeKeyAndOrderFront(nil)
        window.makeFirstResponder(stage)
        if !check { NSApp.activate(ignoringOtherApps: true) }
        stage.playPause()
        if check { runCheck() }
    }

    func windowDidEnterFullScreen(_ notification: Notification) {
        NSCursor.setHiddenUntilMouseMoves(true)
    }

    private func menus() {
        let bar = NSMenu()
        let appMenu = NSMenu(title: "perihelion")
        bar.addItem(withTitle: "perihelion", action: nil, keyEquivalent: "").submenu = appMenu
        appMenu.addItem(
            withTitle: "Fechar janela", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")
        appMenu.addItem(
            withTitle: "Ocultar perihelion", action: #selector(NSApplication.hide(_:)), keyEquivalent: "h")
        appMenu.addItem(
            withTitle: "Encerrar perihelion", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q"
        )
        let playback = NSMenu(title: "Reprodução")
        bar.addItem(withTitle: "Reprodução", action: nil, keyEquivalent: "").submenu = playback
        for (title, action, key) in [
            ("Pausar ou continuar", #selector(toggle), " "),
            ("Tela cheia", #selector(expand), "f"),
            ("Reiniciar", #selector(restart), "r"),
            ("Ativar ou silenciar o som", #selector(mute), "m"),
        ] {
            let item = playback.addItem(withTitle: title, action: action, keyEquivalent: key)
            item.keyEquivalentModifierMask = []
            item.target = self
        }
        playback.addItem(.separator())
        for (i, title) in ["Umbra", "Maré", "Dobra", "Queda", "Tinta", "Colisão", "Fusão", "Retorno"]
            .enumerated()
        {
            let item = playback.addItem(
                withTitle: title, action: #selector(section(_:)), keyEquivalent: "\(i+1)")
            item.keyEquivalentModifierMask = []
            item.target = self
            item.tag = i
        }
        NSApp.mainMenu = bar
    }

    @objc private func expand() { window.toggleFullScreen(nil) }
    @objc private func toggle() { stage.playPause() }
    @objc private func mute() { stage.player.muted.toggle() }
    @objc private func restart() { stage.move(0) }
    @objc private func section(_ item: NSMenuItem) { stage.move(item.tag) }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    private func runCheck() {
        let s = stage!
        let point = CGPoint(x: s.bounds.width * 0.8, y: s.bounds.height * 0.75)
        let drag = NSEvent.mouseEvent(
            with: .leftMouseDown, location: point, modifierFlags: [], timestamp: 0,
            windowNumber: window.windowNumber, context: nil, eventNumber: 0, clickCount: 1, pressure: 1)!
        s.mouseDown(with: drag)
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.3) {
            let time = s.player.position
            print("\(s.renderedFrames) frames, \(s.drawableSize), \(time)s")
            guard s.renderedFrames > 0, time > 0.5, s.player.echoMix > 30 else { exit(2) }
            print("Delay: \(s.player.echoMix)%")
            s.mouseUp(with: drag)
            s.playPause()
            s.move(-1)
            guard s.player.score.section(at: s.player.position) == 7 else { exit(3) }
            s.move(6)
            guard s.player.position == 80 else { exit(3) }
            s.playPause()
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
                let pos = s.player.position
                guard pos > 80.1 && pos < 82, s.player.echoMix < 4 else { exit(4) }
                s.player.seek(119.8)
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.8) {
                    let end = s.player.position
                    print("Loop: \(end)s")
                    guard end > 0 && end < 2 else { exit(5) }
                    NSApp.terminate(nil)
                }
            }
        }
    }
}

guard let gpu = MTLCreateSystemDefaultDevice() else { fatalError("Metal indisponível") }
let resources = Bundle.main.resourceURL!
if ["--render", "--bench", "--still"].contains(CommandLine.arguments.dropFirst().first ?? "") {
    do { try exportFrames(CommandLine.arguments, gpu, resources) } catch {
        fputs("\(error)\n", stderr)
        exit(1)
    }
} else {
    let app = NSApplication.shared
    let concert = Concert(gpu, resources)
    app.setActivationPolicy(.regular)
    app.delegate = concert
    withExtendedLifetime(concert) { app.run() }
}

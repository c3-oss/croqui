import AppKit
import AVFoundation
import ImageIO
import Metal
import UniformTypeIdentifiers

struct Options {
    private let words = Array(CommandLine.arguments.dropFirst())
    func has(_ name: String) -> Bool { words.contains(name) }
    func text(_ name: String) -> String? {
        guard let i = words.firstIndex(of: name), i + 1 < words.count else { return nil }
        return words[i + 1]
    }
    func number(_ name: String) -> Float? { text(name).flatMap(Float.init) }
    var town: Int { text("--city").flatMap(Town.find) ?? 0 }
    /// A style by number or name. Zero is the smooth miniature.
    var look: Look {
        look(text("--style") ?? "1")
    }
    func look(_ word: String) -> Look {
        let plain = { (s: String) in s.folding(options: [.diacriticInsensitive, .caseInsensitive], locale: nil) }
        let named = Cartridge.all.firstIndex { plain($0.name) == plain(word) }
        let number = Int(word) ?? 1
        let style = named ?? (number == 0 ? nil : min(Cartridge.all.count, max(1, number)) - 1)
        return Look(style: style, tube: has("--no-tube") ? 0 : 1)
    }
    func size(_ fallback: (Int, Int)) -> (Int, Int) {
        let parts = (text("--size") ?? "").split(separator: "x").compactMap { Int($0) }
        return parts.count == 2 ? (parts[0] / 2 * 2, parts[1] / 2 * 2) : fallback
    }
}

final class App: NSObject, NSApplicationDelegate, NSWindowDelegate, NSMenuItemValidation {
    private let gpu: MTLDevice
    private let resources: URL
    private let options: Options
    private var window: NSWindow!
    private var stage: Stage!
    private var desk: Desk!
    private var sound: Sound?

    init(_ gpu: MTLDevice, _ resources: URL, _ options: Options) {
        self.gpu = gpu
        self.resources = resources
        self.options = options
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let available = NSScreen.main!.visibleFrame
        let width = min(available.width * 0.9, available.height * 0.9 * 16 / 9)
        let rect = NSRect(x: 0, y: 0, width: width, height: width * 9 / 16)
        // The style, the tube and the volumes stay as they were left.
        let kept = UserDefaults.standard
        let sound = try? Sound(resources.appendingPathComponent("Sound"))
        if let music = kept.object(forKey: "music") as? Float { sound?.music = music }
        if let ambience = kept.object(forKey: "ambience") as? Float { sound?.ambience = ambience }
        var look = options.has("--style") || kept.integer(forKey: "style") == 0 ? options.look : options.look("\(kept.integer(forKey: "style"))")
        if kept.object(forKey: "tube") as? Bool == false { look.tube = 0 }
        self.sound = sound
        let town = options.has("--city") ? options.town : min(Town.all.count, max(1, kept.integer(forKey: "town"))) - 1
        do { stage = try Stage(gpu, resources, rect, touring: options.has("--tour"), look: look, town: town, sound: sound) } catch {
            NSAlert(error: error).runModal()
            return NSApp.terminate(nil)
        }
        stage.keep = { kept.set($1, forKey: $0) }
        stage.autoresizingMask = [.width, .height]
        stage.films = FileManager.default.urls(for: .moviesDirectory, in: .userDomainMask)[0]
        stage.saved = { NSWorkspace.shared.activateFileViewerSelecting([$0]) }
        stage.failed = { NSAlert(error: $0).runModal() }
        stage.visit.toggleFull = { [unowned self] in window.toggleFullScreen(nil) }
        stage.visit.onTown = { [unowned self] in NSApp.mainMenu = menu() }
        stage.visit.leave = { NSApp.terminate(nil) }
        desk = Desk(stage)
        window = NSWindow(contentRect: rect, styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView], backing: .buffered, defer: false)
        window.title = "garoa"
        window.titlebarAppearsTransparent = true
        window.titleVisibility = .hidden
        window.collectionBehavior = .fullScreenPrimary
        window.backgroundColor = .black
        window.contentView = desk
        window.delegate = self
        window.center()
        window.makeKeyAndOrderFront(nil)
        window.makeFirstResponder(stage)
        NSApp.mainMenu = menu()
        NSApp.activate(ignoringOtherApps: true)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
    func windowDidResignKey(_ notification: Notification) { stage.releaseKeys() }
    func windowDidMiniaturize(_ notification: Notification) { sound?.pause(true) }
    func windowDidDeminiaturize(_ notification: Notification) { sound?.pause(false) }
    func applicationWillTerminate(_ notification: Notification) { if let movie = stage?.movie { try? movie.finish() } }

    private func menu() -> NSMenu {
        let bar = NSMenu()
        func section(_ title: String, _ items: [NSMenuItem]) {
            let holder = NSMenuItem()
            let menu = NSMenu(title: title)
            items.forEach(menu.addItem)
            holder.submenu = menu
            bar.addItem(holder)
        }
        func item(_ title: String, _ action: Selector, _ key: String = "", tag: Int = 0, flags: NSEvent.ModifierFlags = []) -> NSMenuItem {
            let made = NSMenuItem(title: title, action: action, keyEquivalent: key)
            made.keyEquivalentModifierMask = flags
            made.tag = tag
            if self.responds(to: action) { made.target = self }
            return made
        }
        section("garoa", [
            item("Sobre garoa", #selector(NSApplication.orderFrontStandardAboutPanel(_:))), .separator(),
            item("Ocultar garoa", #selector(NSApplication.hide(_:)), "h", flags: .command), item("Encerrar garoa", #selector(NSApplication.terminate(_:)), "q", flags: .command),
        ])
        section("Passeio", [
            item("Iniciar ou pausar (espaço)", #selector(toggleTour)), item("Recomeçar do amanhecer", #selector(restartTour)), .separator(),
            item("Gravar ou encerrar gravação (R)", #selector(record)), item("Som (N)", #selector(hush)),
        ])
        section("Cidade", Town.all.enumerated().map { item($1.name, #selector(travel(_:)), tag: $0) } + [.separator(), item("Próxima (C)", #selector(next))])
        section("Lugares", Town.all[stage.visit.town].places.enumerated().map { item($1.name, #selector(visit(_:)), tag: $0) })
        section("Tempo", [
            item("Amanhecer (1)", #selector(clock(_:)), tag: 56), item("Manhã (2)", #selector(clock(_:)), tag: 90), item("Meio-dia (3)", #selector(clock(_:)), tag: 125),
            item("Fim de tarde (4)", #selector(clock(_:)), tag: 178), item("Noite (5)", #selector(clock(_:)), tag: 210), .separator(), item("Garoa (G)", #selector(rain)),
        ])
        section("Estilo", Cartridge.all.enumerated().map { item($1.name + " · " + $1.note, #selector(paint(_:)), "\(($0 + 1) % 10)", tag: $0, flags: .command) } + [
            .separator(), item("Maquete lisa (M)", #selector(paint(_:)), tag: -1), item("Tubo ou foco (T)", #selector(lens)),
        ])
        section("Janela", [
            item("Minimizar", #selector(NSWindow.performMiniaturize(_:)), "m", flags: .command), item("Fechar", #selector(NSWindow.performClose(_:)), "w", flags: .command),
            item("Tela cheia (F)", #selector(NSWindow.toggleFullScreen(_:))),
        ])
        return bar
    }

    func validateMenuItem(_ item: NSMenuItem) -> Bool {
        if item.action == #selector(toggleTour) { item.state = stage.touring ? .on : .off }
        if item.action == #selector(hush) { item.state = sound?.on == true ? .on : .off }
        if item.action == #selector(record) { item.state = stage.movie != nil ? .on : .off }
        if item.action == #selector(travel(_:)) { item.state = stage.visit.town == item.tag ? .on : .off }
        if item.action == #selector(paint(_:)) { item.state = (stage.look.style ?? -1) == item.tag ? .on : .off }
        return true
    }

    @objc private func paint(_ sender: NSMenuItem) { if sender.tag < 0 { stage.perform(.smooth) } else { stage.perform(.style(sender.tag)) } }
    @objc private func travel(_ sender: NSMenuItem) { stage.perform(.town(sender.tag)) }
    @objc private func next() { stage.perform(.nextTown(1)) }
    @objc private func lens() { stage.perform(.lens) }
    @objc private func toggleTour() { stage.perform(.tour) }
    @objc private func restartTour() { stage.visit.restartTour() }
    @objc private func record() { stage.perform(.record) }
    @objc private func rain() { stage.perform(.garoa) }
    @objc private func hush() { stage.perform(.sound) }
    @objc private func visit(_ sender: NSMenuItem) { stage.visit.go(to: Town.all[stage.visit.town].places[sender.tag]) }
    @objc private func clock(_ sender: NSMenuItem) { stage.perform(.hour(Float(sender.tag) / 10)) }
}

func write(_ image: CGImage, to url: URL) throws {
    let type = url.pathExtension.lowercased() == "png" ? UTType.png : UTType.jpeg
    guard let sink = CGImageDestinationCreateWithURL(url as CFURL, type.identifier as CFString, 1, nil) else { throw CocoaError(.fileWriteUnknown) }
    CGImageDestinationAddImage(sink, image, [kCGImageDestinationLossyCompressionQuality: 0.93] as CFDictionary)
    guard CGImageDestinationFinalize(sink) else { throw CocoaError(.fileWriteUnknown) }
}

extension Hud {
    /// A picture of the city with the controls on it.
    static func over(_ city: CGImage, _ status: Status) -> CGImage {
        let (w, h) = (city.width, city.height)
        // Fingers are for phones, which have three pixels in a point.
        let unit = unit(w, h, density: 3)
        let context = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        context.interpolationQuality = .none
        context.draw(city, in: CGRect(x: 0, y: 0, width: w, height: h))
        for panel in panels(status, width: w / unit, height: h / unit) {
            let (pw, ph) = (panel.image.width * unit, panel.image.height * unit)
            context.draw(panel.image, in: CGRect(x: panel.x * unit, y: h - panel.y * unit - ph, width: pw, height: ph))
        }
        return context.makeImage()!
    }
}

/// Still from the tour of a city (--city) or the teaser (--at) or from a chosen view (--place, --view, --hour, --garoa).
func still(_ gpu: MTLDevice, _ resources: URL, _ o: Options) throws {
    let (w, h) = o.size((1920, 1080))
    let renderer = try Renderer(gpu, resources)
    let (tour, town) = (Tour(o.town), Town.all[o.town])
    let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
    spec.usage = [.renderTarget, .shaderRead]
    spec.storageMode = .shared
    let target = gpu.makeTexture(descriptor: spec)!
    var scene = tour.scene(at: o.number("--at") ?? 0, steady: o.look.style != nil)
    var clock = 60 + Double(o.number("--at") ?? 0)
    if o.number("--at") == nil {
        var camera = (o.text("--place").map(town.place) ?? town.places[0]).camera
        let view = (o.text("--view") ?? "").split(separator: ",").compactMap { Float($0) }
        if view.count >= 3 { camera = Camera(x: view[0], z: view[1], zoom: view[2]) }
        if view.count == 4 { camera.yaw += view[3] * .pi / 2 }
        scene = Scene(town: o.town, camera: camera, hour: o.number("--hour") ?? 16.2, garoa: o.number("--garoa") ?? 0, tilt: o.number("--tilt") ?? 0)
        if o.has("--caption"), let name = o.text("--place") { (scene.caption, scene.opacity) = (town.place(name), 1) }
        clock = Double(o.number("--clock") ?? 60)
    }
    renderer.warm(o.town, before: clock)
    if o.has("--teaser") {
        let t = Double(o.number("--at") ?? 0)
        for command in try Projector(renderer).draw(Teaser().picture(at: t, width: w, height: h), time: clock, tube: o.look.tube, into: target) { command.waitUntilCompleted() }
        return try write(target.image, to: URL(fileURLWithPath: o.text("--still")!))
    }
    let command = renderer.draw(scene, time: clock, captions: !o.has("--clean"), look: o.look, into: [target])
    command.commit()
    command.waitUntilCompleted()
    if let error = command.error { throw error }
    var image = target.image
    if o.has("--controls") || o.has("--menu") {
        if o.has("--fingers") { Control.suitFingers() }
        var status = Status(style: o.look.style, town: o.town, hour: scene.hour, garoa: scene.garoa, camera: scene.camera, aspect: Float(w) / Float(h))
        status.tube = o.look.tube > 0
        if o.has("--menu") { status.menu = Menu(paused: false, style: o.look.style ?? 0, town: o.town, music: 6, ambience: 6) }
        image = Hud.over(image, status)
    }
    try write(image, to: URL(fileURLWithPath: o.text("--still")!))
}

/// Renders the tour offline, one exact step per frame.
func render(_ gpu: MTLDevice, _ resources: URL, _ o: Options) throws {
    let (w, h) = o.size((3840, 2160))
    let fps = Int(o.number("--fps") ?? 60)
    let tour = Tour(o.town)
    let from = o.number("--from") ?? 0
    let to = min(o.number("--to") ?? tour.duration, from + tour.duration)
    let renderer = try Renderer(gpu, resources)
    let url = URL(fileURLWithPath: o.text("--movie")!)
    let sound = o.has("--mute") ? nil : try Sound(resources.appendingPathComponent("Sound"), offline: true)
    sound?.play(o.look.style ?? 0)
    let movie = try Movie(url, gpu, width: w, height: h, fps: fps, live: false, sound: sound != nil)
    let count = Int((to - from) * Float(fps))
    let origin = 60 + Double(from)
    renderer.warm(o.town, before: origin)
    let whole = from == 0 && o.number("--to") == nil
    if let sound {
        let seconds = Float(count) / Float(fps)
        // The picture of a whole lap joins its start, the sound rests there.
        movie.dub(sound, frames: count, fps: fps) { t in
            (tour.scene(at: from + t, steady: o.look.style != nil), smooth(0, whole ? 1.5 : 0.5, t) * smooth(0, whole ? 3 : 0.5, seconds - t))
        }
    }
    try roll(movie, count, fps) { t, texture in
        renderer.advance(o.town, to: origin + t)
        let left = Float(Double(count) / Double(fps) - t)
        let fade = whole ? 1 : smooth(0, 0.5, Float(t)) * smooth(0, 0.5, left)
        let scene = tour.scene(at: from + Float(t), steady: o.look.style != nil)
        let command = renderer.draw(scene, time: origin + t, captions: !o.has("--clean"), look: o.look, fade: fade, into: [texture])
        command.commit()
        return [command]
    }
    fputs("\n\(url.path)\n", stderr)
}

/// Draws and writes every frame of a movie, two at a time.
func roll(_ movie: Movie, _ count: Int, _ fps: Int, _ draw: (Double, MTLTexture) -> [MTLCommandBuffer]) throws {
    let began = Date()
    var pending: [([MTLCommandBuffer], CVPixelBuffer, CVMetalTexture, Int)] = []
    func settle() throws {
        let (work, buffer, keep, k) = pending.removeFirst()
        for command in work {
            command.waitUntilCompleted()
            if let error = command.error { throw error }
        }
        try withExtendedLifetime(keep) { try movie.append(buffer, at: CMTime(value: CMTimeValue(k), timescale: CMTimeScale(fps)), wait: true) }
    }
    for k in 0..<count {
        try autoreleasepool {
            guard let (buffer, keep, texture) = movie.frame() else { throw CocoaError(.fileWriteUnknown) }
            pending.append((draw(Double(k) / Double(fps), texture), buffer, keep, k))
            if pending.count == 2 { try settle() }
        }
        if k % fps == 0 { fputs(String(format: "\r%5.1f / %.1f s · %.1f quadros/s ", Double(k) / Double(fps), Double(count) / Double(fps), Double(k + 1) / max(0.01, -began.timeIntervalSinceNow)), stderr) }
    }
    while !pending.isEmpty { try settle() }
    try movie.finish()
}

/// Renders the teaser with its soundtrack, whole or in part (--from, --to).
func trailer(_ gpu: MTLDevice, _ resources: URL, _ o: Options) throws {
    let (w, h) = o.size((3840, 2160))
    let fps = Int(o.number("--fps") ?? 60)
    let teaser = Teaser()
    let from = Double(o.number("--from") ?? 0), to = min(Teaser.duration, Double(o.number("--to") ?? Float(Teaser.duration)))
    let count = Int(((to - from) * Double(fps)).rounded())
    // Ten pictures at once in the longest frames, and two frames on their way.
    let renderer = try Renderer(gpu, resources, slots: 24)
    let projector = try Projector(renderer)
    let url = URL(fileURLWithPath: o.text("--teaser")!)
    let movie = try Movie(url, gpu, width: w, height: h, fps: fps, live: false, sound: !o.has("--mute"))
    if !o.has("--mute") {
        var tape = try teaser.soundtrack(resources.appendingPathComponent("Sound"))
        let range = Int(from * rate)..<Int(to * rate)
        (tape.left, tape.right) = (Array(tape.left[range]), Array(tape.right[range]))
        movie.dub(tape, frames: count, fps: fps)
    }
    renderer.prepare()
    let origin = 60 + from
    renderer.warm(0, before: origin)
    try roll(movie, count, fps) { t, texture in
        renderer.advance(0, to: origin + t)
        return projector.draw(teaser.picture(at: from + t, width: w, height: h), time: origin + t, tube: o.look.tube, into: texture)
    }
    fputs("\n\(url.path)\n", stderr)
}

let options = Options()
guard let gpu = MTLCreateSystemDefaultDevice() else { fatalError("Metal indisponível") }
let resources = options.text("--resources").map { URL(fileURLWithPath: $0) } ?? Bundle.main.resourceURL!

do {
    if options.has("--cues") {
        let tour = Tour(options.town)
        for cue in tour.cues { print(String(format: "%6.1f  ", cue.time) + cue.name) }
        print(String(format: "%6.1f  fim", tour.duration))
    } else if options.text("--still") != nil {
        try still(gpu, resources, options)
    } else if options.text("--teaser") != nil {
        try trailer(gpu, resources, options)
    } else if options.text("--movie") != nil {
        try render(gpu, resources, options)
    } else {
        let app = NSApplication.shared
        app.setActivationPolicy(.regular)
        let delegate = App(gpu, resources, options)
        app.delegate = delegate
        app.run()
    }
} catch {
    fputs("\(error)\n", stderr)
    exit(1)
}

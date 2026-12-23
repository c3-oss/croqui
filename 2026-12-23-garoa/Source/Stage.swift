import AppKit
import AVFoundation
import MetalKit

final class Stage: MTKView, MTKViewDelegate {
    let renderer: Renderer
    let tour = Tour()
    private(set) var touring: Bool
    private(set) var movie: Movie?
    private var movieURL: URL?
    private var movieStart = 0.0

    private var camera = Place.named("MASP").camera
    private var goal = Place.named("MASP").camera
    private var glide: (from: Camera, to: Camera, start: Double, length: Double)?
    private var velocity = P2.zero
    private var hour: Float = 16.2
    private var hourGoal: Float = 16.2
    private var garoa: Float = 0
    private var garoaGoal: Float = 0
    private var tilt: Float = 0.3
    private var tiltGoal: Float = 0.3
    private var captions = true
    private(set) var look: Look
    private var styled = 0
    private let sound: Sound?
    /// While it is open, the keys and the pointer belong to it.
    private(set) var lobby: Menu?
    /// Set once the visitor has left the opening menu.
    private var started: Bool
    private var note: (text: String, until: Double)?
    private var tubeGoal: Float
    private var caption: Place?
    private var captionOpacity: Float = 0

    private var time = 40.0
    private var tourTime: Float = 0
    private var handoff: (scene: Scene, start: Double)?
    private var current: Scene
    private var keys = Set<String>()
    private var dragging = false
    private var turning = false
    private var previous = CACurrentMediaTime()
    private var sampleStart = CACurrentMediaTime()
    private var samples = 0
    private var scale = 1.0
    private let inFlight = DispatchSemaphore(value: 2)
    /// Set while the visitor hides the controls.
    private(set) var bare = false
    var onFrame: () -> Void = {}
    /// Remembers a choice for the next visit.
    var keep: (String, Any) -> Void = { _, _ in }

    init(_ gpu: MTLDevice, _ resources: URL, _ rect: NSRect, touring: Bool, look: Look, sound: Sound?) throws {
        renderer = try Renderer(gpu, resources)
        self.touring = touring
        self.look = look
        self.sound = sound
        started = touring
        tubeGoal = look.tube
        current = Scene(camera: Place.named("MASP").camera, hour: 16.2, garoa: 0, tilt: 0.3)
        super.init(frame: rect, device: gpu)
        renderer.traffic.warm(50, before: time)
        colorPixelFormat = .bgra8Unorm
        colorspace = CGColorSpace(name: CGColorSpace.sRGB)
        autoResizeDrawable = false
        preferredFramesPerSecond = 60
        autoresizingMask = [.width, .height]
        delegate = self
        renderer.prepare()
        sound?.play(look.style ?? 0)
        if !touring { lobby = Menu(paused: false, style: look.style ?? 0, music: volume(sound?.music), ambience: volume(sound?.ambience)) }
    }

    private func volume(_ level: Float?) -> Int { Int(((level ?? 0) * Float(Menu.steps)).rounded()) }

    required init(coder: NSCoder) { fatalError() }
    override var acceptsFirstResponder: Bool { true }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

    // MARK: Drawing

    override func layout() {
        super.layout()
        fit()
    }

    private func fit() {
        // A live recording keeps the size it started with.
        if movie != nil { return }
        let size = convertToBacking(bounds).size
        guard size.width > 1, size.height > 1 else { return }
        // Pixel art is drawn small, so it always has pixels to spare for a full-size screen.
        let factor = look.style != nil ? 1 : min(scale, sqrt(6_000_000 / (size.width * size.height)))
        let even = { (x: CGFloat) in (x * factor / 2).rounded() * 2 }
        let next = CGSize(width: even(size.width), height: even(size.height))
        if drawableSize != next { drawableSize = next }
    }

    func mtkView(_ view: MTKView, drawableSizeWillChange size: CGSize) {}

    func draw(in view: MTKView) {
        guard let window, window.isVisible, !window.isMiniaturized else { return }
        let now = CACurrentMediaTime()
        let dt = min(0.1, now - previous)
        previous = now
        pace(now)
        time += dt
        let scene = advance(Float(dt))
        renderer.traffic.advance(to: time)
        sound?.follow(scene, Float(dt))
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
        let command = renderer.draw(scene, time: time, captions: captions, look: look, into: outputs)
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

    private func pace(_ now: Double) {
        samples += 1
        guard now - sampleStart > 1.5 else { return }
        let fps = Double(samples) / (now - sampleStart)
        if fps < 52 { scale = max(0.55, scale - 0.09) } else if fps > 58.5 && scale < 1 { scale = min(1, scale + 0.03) }
        samples = 0
        sampleStart = now
        fit()
    }

    private func advance(_ dt: Float) -> Scene {
        look.tube += (tubeGoal - look.tube) * (1 - expf(-dt * 8))
        if look.tube < 0.01 && tubeGoal == 0 { look.tube = 0 }
        if lobby != nil {
            if started { return current }
            // Behind the opening menu the view strolls around the MASP.
            let t = Float(time - 40)
            var camera = Place.named("MASP").camera
            camera.x += 15 * sinf(t * 0.05)
            camera.z += 11 * sinf(t * 0.037)
            camera.zoom = 62
            current = Scene(camera: camera, hour: 17.3, garoa: 0, tilt: 0.3)
            return current
        }
        if touring {
            tourTime = wrap(tourTime + dt, tour.duration)
            var scene = tour.scene(at: tourTime, steady: look.style != nil)
            if let h = handoff {
                let k = smoother(Float((time - h.start) / 3.5))
                if k >= 1 { handoff = nil }
                scene.camera = Camera.fly(h.scene.camera, scene.camera, k)
                let gap = wrap(scene.hour - h.scene.hour + 12, 24) - 12
                scene.hour = wrap(h.scene.hour + gap * k, 24)
                scene.garoa = mix(h.scene.garoa, scene.garoa, k)
                scene.tilt = mix(h.scene.tilt, scene.tilt, k)
                scene.opacity *= smooth(0.8, 1, k)
                scene.title *= smooth(0.8, 1, k)
            }
            current = scene
            return scene
        }

        steer(dt)
        let ease = 1 - expf(-dt * 3)
        let gap = wrap(hourGoal - hour + 12, 24) - 12
        hour = wrap(hour + gap * ease, 24)
        garoa += (garoaGoal - garoa) * (1 - expf(-dt * 1.2))
        tilt += (tiltGoal - tilt) * ease

        let near = Place.all.filter { hypotf($0.x - camera.x, $0.z - camera.z) < max(9, camera.zoom * 0.24) && camera.zoom < $0.zoom * 1.9 }
            .min { hypotf($0.x - camera.x, $0.z - camera.z) < hypotf($1.x - camera.x, $1.z - camera.z) }
        let showing = near != nil && near?.name == caption?.name
        captionOpacity = clamp(captionOpacity + (showing ? dt * 2.4 : -dt * 3.4))
        if captionOpacity == 0 { caption = near }
        current = Scene(camera: camera, hour: hour, garoa: garoa, tilt: tilt, caption: caption, opacity: smooth(0, 1, captionOpacity))
        return current
    }

    private func steer(_ dt: Float) {
        if let g = glide {
            let k = Float((time - g.start) / g.length)
            camera = Camera.fly(g.from, g.to, smoother(k))
            goal = g.to
            if k >= 1 { glide = nil }
            return
        }
        var push = P2.zero
        if keys.contains("a") || keys.contains("left") { push.x -= 1 }
        if keys.contains("d") || keys.contains("right") { push.x += 1 }
        if keys.contains("w") || keys.contains("up") { push.y += 1 }
        if keys.contains("s") || keys.contains("down") { push.y -= 1 }
        if keys.contains("+") { goal.zoom *= expf(-dt * 1.5) }
        if keys.contains("-") { goal.zoom *= expf(dt * 1.5) }
        if keys.contains(",") { hourGoal = wrap(hourGoal - dt * 2.2, 24) }
        if keys.contains(".") { hourGoal = wrap(hourGoal + dt * 2.2, 24) }
        velocity += (push * goal.zoom * 0.75 - velocity) * (1 - expf(-dt * 7))
        if simd_length(velocity) > 0.01 { pan(velocity * dt) }
        limit()
        let k = 1 - expf(-dt * (dragging ? 26 : 9))
        camera.x += (goal.x - camera.x) * k
        camera.z += (goal.z - camera.z) * k
        camera.zoom *= powf(goal.zoom / camera.zoom, k)
        camera.yaw += (goal.yaw - camera.yaw) * (1 - expf(-dt * (turning ? 20 : 6)))
    }

    /// Moves the goal by a screen-space vector measured in map units.
    private func pan(_ v: P2) {
        let r = goal.right
        let f = P2(goal.forward.x, goal.forward.z) / simd_length(P2(goal.forward.x, goal.forward.z))
        let depth = v.y / sinf(look.style == nil ? Camera.isometric : Camera.dimetric)
        goal.x += r.x * v.x + f.x * depth
        goal.z += r.z * v.x + f.y * depth
    }

    private func limit() {
        goal.zoom = clamp(goal.zoom, 14, 300)
        goal.x = clamp(goal.x, -262, 244)
        goal.z = clamp(goal.z, -212, 244)
    }

    // MARK: Commands

    private func takeOver() {
        guard touring else { return }
        touring = false
        handoff = nil
        camera = current.camera
        goal = camera
        hour = current.hour
        hourGoal = hour
        garoa = current.garoa
        garoaGoal = garoa > 0.5 ? 1 : 0
        tilt = current.tilt
        tiltGoal = 0.3
        velocity = .zero
        snap()
    }

    private func toggleTour() {
        if touring { return takeOver() }
        handoff = (current, time)
        glide = nil
        touring = true
    }

    func restartTour() {
        close()
        tourTime = 0
        handoff = nil
        touring = true
    }

    func go(to place: Place, length: Double? = nil) {
        takeOver()
        var to = place.camera
        to.yaw = .pi / 4 + ((camera.yaw - .pi / 4) / tau).rounded() * tau
        glide = (camera, to, time, length ?? Double(min(5, 1.6 + Camera.span(camera, to) * 0.7)))
        velocity = .zero
    }

    private func step(_ by: Int) {
        let i = Place.all.firstIndex { $0.name == (glide.map { g in Place.all.first { $0.x == g.to.x && $0.z == g.to.z }?.name } ?? caption?.name) }
        let n = Place.all.count
        go(to: Place.all[((i ?? (by > 0 ? -1 : 0)) + by + n) % n])
    }

    private func set(hour: Float) {
        takeOver()
        hourGoal = hour
    }

    private func toggleGaroa() {
        takeOver()
        garoaGoal = garoaGoal > 0.5 ? 0 : 1
    }

    func set(style: Int?) {
        look.style = style
        scale = 1
        fit()
        lobby?.style = style ?? 0
        sound?.play(style ?? 0)
        keep("style", (style ?? 0) + 1)
        if lobby == nil { say(style.map { Cartridge.all[$0].name + " · " + Cartridge.all[$0].note } ?? Cartridge.name(nil)) }
    }

    private func say(_ text: String) { note = (text, time + 1.8) }

    private func step(style by: Int) {
        let n = Cartridge.all.count
        set(style: look.style.map { ($0 + by + n) % n } ?? (by > 0 ? 0 : n - 1))
    }

    /// Goes to the smooth miniature and back to the last style.
    private func toggleSmooth() {
        if let style = look.style { styled = style }
        set(style: look.style == nil ? styled : nil)
    }

    /// Cathode-ray tube over pixel art, miniature focus over the smooth city.
    private func toggleLens() {
        if look.style != nil {
            tubeGoal = tubeGoal > 0.5 ? 0 : 1
            keep("tube", tubeGoal > 0.5)
            return say(tubeGoal > 0.5 ? "tubo" : "tela limpa")
        }
        takeOver()
        tiltGoal = tiltGoal > 0.6 ? 0 : tiltGoal > 0.1 ? 1 : 0.3
    }

    private func turn(_ by: Float) {
        takeOver()
        glide = nil
        goal.yaw += by * .pi / 2
        snap()
        if look.style != nil { camera.yaw = goal.yaw }
    }

    private func snap() { goal.yaw = .pi / 4 + ((goal.yaw - .pi / 4) / (.pi / 2)).rounded() * .pi / 2 }

    private func toggleRecording() {
        if let active = movie {
            movie = nil
            sound?.listen(nil)
            let url = movieURL!
            DispatchQueue.global().asyncAfter(deadline: .now() + 0.3) {
                do {
                    try active.finish()
                    DispatchQueue.main.async { NSWorkspace.shared.activateFileViewerSelecting([url]) }
                } catch { DispatchQueue.main.async { NSAlert(error: error).runModal() } }
            }
        } else {
            let stamp = DateFormatter()
            stamp.locale = Locale(identifier: "en_US_POSIX")
            stamp.dateFormat = "yyyy-MM-dd HH.mm.ss"
            let folder = FileManager.default.urls(for: .moviesDirectory, in: .userDomainMask)[0]
            let url = folder.appendingPathComponent("garoa \(stamp.string(from: Date())).mp4")
            do {
                let made = try Movie(url, renderer.device, width: Int(drawableSize.width), height: Int(drawableSize.height), fps: 60, live: true, sound: sound != nil)
                let start = CACurrentMediaTime()
                (movie, movieURL, movieStart) = (made, url, start)
                sound?.listen { try? made.append($0, from: $1 - start, wait: false) }
            } catch { NSAlert(error: error).runModal() }
        }
    }

    // MARK: Menu

    /// Leaves the menu and hands the city to the visitor.
    private func close() {
        guard lobby != nil else { return }
        lobby = nil
        if !started {
            started = true
            camera = current.camera
            goal = camera
            hour = current.hour
            hourGoal = hour
        }
    }

    private func press(_ line: Int) {
        guard let open = lobby, open.items.indices.contains(line) else { return }
        lobby?.chosen = line
        switch open.items[line] {
        case .resume: close()
        case .explore:
            let first = !started
            close()
            if first { go(to: Place.named("MASP"), length: 3) } else { takeOver() }
        case .tour:
            close()
            if !touring { toggleTour() }
        case .quit: NSApp.terminate(nil)
        case .style, .music, .ambience: return change(line, 1)
        }
        tick(.press)
    }

    private func change(_ line: Int, _ by: Int) {
        guard let open = lobby, open.items.indices.contains(line) else { return }
        lobby?.chosen = line
        guard lobby?.change(line, by) == true, let now = lobby else { return }
        if now.style != open.style { set(style: now.style) }
        sound?.music = Float(now.music) / Float(Menu.steps)
        sound?.ambience = Float(now.ambience) / Float(Menu.steps)
        keep("music", Float(now.music) / Float(Menu.steps))
        keep("ambience", Float(now.ambience) / Float(Menu.steps))
        tick(.move)
    }

    private func toggleMenu() {
        if lobby == nil {
            releaseKeys()
            glide = nil
            lobby = Menu(paused: true, style: look.style ?? 0, music: volume(sound?.music), ambience: volume(sound?.ambience))
            tick(.back)
        } else if started {
            close()
            tick(.back)
        }
    }

    private func tick(_ kind: Sound.Tick) { sound?.tick(kind, style: look.style ?? 0) }

    /// Does what a key, a button or a menu asks for.
    func perform(_ command: Command) {
        switch command {
        case .point(let line):
            guard let open = lobby, line != open.chosen, open.items.indices.contains(line) else { return }
            lobby?.chosen = line
            return tick(.move)
        case .press(let line): return press(line)
        case .change(let line, let by): return change(line, by)
        case .menu: return toggleMenu()
        case .style(let i): set(style: i)
        case .nextStyle(let by): step(style: by)
        case .full: window?.toggleFullScreen(nil)
        case .hide:
            bare.toggle()
            if bare { say("H mostra os controles") }
        case .sound:
            sound?.on.toggle()
            say(sound?.on == false ? "sem som" : "com som")
        case .record: toggleRecording()
        case .smooth: toggleSmooth()
        case .signs: captions.toggle()
        default:
            // The rest moves the view, so it leaves the menu first.
            close()
            switch command {
            case .tour: toggleTour()
            case .garoa: toggleGaroa()
            case .lens: toggleLens()
            case .turn(let by): turn(Float(by))
            case .place(let by): step(by)
            case .hour(let h): set(hour: h)
            case .fly(let x, let z):
                var to = current.camera
                takeOver()
                (to.x, to.z) = (x, z)
                glide = (camera, to, time, 1.6)
                velocity = .zero
            default: break
            }
        }
        tick(.press)
    }

    /// Follows the pointer across the small map.
    func sail(_ x: Float, _ z: Float) {
        takeOver()
        glide = nil
        (goal.x, goal.z) = (x, z)
    }

    var status: Status {
        var s = Status()
        s.style = look.style
        (s.hour, s.garoa, s.camera) = (current.hour, current.garoa, current.camera)
        s.aspect = Float(bounds.width / max(1, bounds.height))
        (s.touring, s.tube, s.signs, s.sound) = (touring, look.style == nil ? tiltGoal > 0.1 : tubeGoal > 0.5, captions, sound?.on ?? false)
        s.recording = movie == nil ? nil : Int(CACurrentMediaTime() - movieStart)
        s.note = note.flatMap { $0.until > time ? $0.text : nil }
        s.menu = lobby
        return s
    }

    // MARK: Input

    override func keyDown(with event: NSEvent) {
        let names: [UInt16: String] = [123: "left", 124: "right", 125: "down", 126: "up", 36: "enter", 76: "enter", 53: "escape"]
        let key = names[event.keyCode] ?? event.charactersIgnoringModifiers?.lowercased() ?? ""
        if let lobby {
            switch key {
            case "up", "w", "down", "s":
                let by = key == "up" || key == "w" ? -1 : 1
                return perform(.point((lobby.chosen + by + lobby.items.count) % lobby.items.count))
            case "left", "a": return perform(.change(lobby.chosen, -1))
            case "right", "d": return perform(.change(lobby.chosen, 1))
            case "enter", " ": if !event.isARepeat { perform(.press(lobby.chosen)) }
            case "escape": if !event.isARepeat { perform(.menu) }
            case "f": perform(.full)
            case "n": perform(.sound)
            case "p": perform(.nextStyle(event.modifierFlags.contains(.shift) ? -1 : 1))
            default: super.keyDown(with: event)
            }
            return
        }
        let held = ["left", "right", "up", "down", "w", "a", "s", "d", "+", "-", ",", "."]
        let name = key == "=" ? "+" : key
        if held.contains(name) && !event.modifierFlags.contains(.command) {
            takeOver()
            glide = nil
            keys.insert(name)
            return
        }
        if event.isARepeat { return }
        switch key {
        case "escape": perform(.menu)
        case " ": perform(.tour)
        case "q": perform(.turn(-1))
        case "e": perform(.turn(1))
        case "[": perform(.place(-1))
        case "]": perform(.place(1))
        case "g": perform(.garoa)
        case "p": perform(.nextStyle(event.modifierFlags.contains(.shift) ? -1 : 1))
        case "m": perform(.smooth)
        case "t": perform(.lens)
        case "l": perform(.signs)
        case "n": perform(.sound)
        case "r": perform(.record)
        case "f": perform(.full)
        case "h": perform(.hide)
        case "1", "2", "3", "4", "5": perform(.hour([5.6, 9, 12.5, 17.8, 21][Int(key)! - 1]))
        default: super.keyDown(with: event)
        }
    }

    override func keyUp(with event: NSEvent) {
        let names: [UInt16: String] = [123: "left", 124: "right", 125: "down", 126: "up"]
        let key = names[event.keyCode] ?? event.charactersIgnoringModifiers?.lowercased() ?? ""
        keys.remove(key == "=" ? "+" : key)
    }

    override func resignFirstResponder() -> Bool {
        keys.removeAll()
        return super.resignFirstResponder()
    }

    func releaseKeys() { keys.removeAll() }

    private var unit: Float { 2 * camera.half(Float(bounds.width / bounds.height)).y / Float(bounds.height) }

    override func mouseDown(with event: NSEvent) {
        if lobby != nil { return }
        takeOver()
        glide = nil
        dragging = true
    }

    override func mouseDragged(with event: NSEvent) {
        if lobby != nil { return }
        if event.modifierFlags.contains(.option) { return rightMouseDragged(with: event) }
        pan(P2(-Float(event.deltaX), Float(event.deltaY)) * unit)
    }

    override func mouseUp(with event: NSEvent) {
        if lobby != nil { return }
        dragging = false
        turning = false
        snap()
        if event.clickCount == 2 {
            let p = convert(event.locationInWindow, from: nil)
            pan(P2(Float(p.x - bounds.midX), Float(p.y - bounds.midY)) * unit)
            goal.zoom *= 0.6
        }
    }

    override func rightMouseDown(with event: NSEvent) {
        if lobby != nil { return }
        takeOver()
        glide = nil
    }

    override func rightMouseDragged(with event: NSEvent) {
        if lobby != nil { return }
        turning = true
        goal.yaw += Float(event.deltaX) * 0.006
    }

    override func rightMouseUp(with event: NSEvent) {
        if lobby != nil { return }
        turning = false
        snap()
    }

    override func scrollWheel(with event: NSEvent) {
        if lobby != nil { return }
        if event.phase == [] && event.momentumPhase == [] && !event.hasPreciseScrollingDeltas {
            zoom(expf(-Float(event.scrollingDeltaY) * 0.08), event)
        } else if event.modifierFlags.contains(.command) || event.modifierFlags.contains(.option) {
            zoom(expf(-Float(event.scrollingDeltaY) * 0.008), event)
        } else {
            if event.momentumPhase == [] || !touring { takeOver() } else { return }
            glide = nil
            pan(P2(-Float(event.scrollingDeltaX), Float(event.scrollingDeltaY)) * unit)
        }
    }

    override func magnify(with event: NSEvent) { zoom(expf(-Float(event.magnification) * 1.1), event) }

    /// Scales the view while the point under the cursor stays in place.
    private func zoom(_ factor: Float, _ event: NSEvent) {
        if lobby != nil { return }
        takeOver()
        glide = nil
        let before = goal.zoom
        goal.zoom = clamp(goal.zoom * factor, 14, 300)
        let p = convert(event.locationInWindow, from: nil)
        let height = Float(bounds.height)
        let offset = P2(Float(p.x - bounds.midX), Float(p.y - bounds.midY)) / height
        pan(offset * (before - goal.zoom))
    }
}

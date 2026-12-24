import Foundation
import simd

/// One visit to the cities: where the view is, what time it is there, and what keys, clicks and menus do about it.
final class Visit {
    private(set) var town: Int
    private var tour: Tour
    private(set) var touring: Bool
    private(set) var time = 40.0

    /// Dawn, morning, midday, late afternoon and night.
    private static let hours: [Float] = [5.6, 9, 12.5, 17.8, 21]

    private var camera, goal: Camera
    private var glide: (from: Camera, to: Camera, start: Double, length: Double)?
    private var velocity = P2.zero
    private var hour: Float = 16.2
    private var hourGoal: Float = 16.2
    private var garoa: Float = 0
    private var garoaGoal: Float = 0
    private var tilt: Float = 0.3
    private var tiltGoal: Float = 0.3
    private(set) var captions = true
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

    private var tourTime: Float = 0
    private var handoff: (scene: Scene, start: Double)?
    private(set) var current: Scene
    private var keys = Set<String>()
    private var dragging = false
    private var turning = false
    /// Set while the visitor hides the controls.
    private(set) var bare = false

    /// Size of the view in points.
    var size = P2(16, 9)
    /// What only the window can do.
    var onStyle: () -> Void = {}
    var onTown: () -> Void = {}
    var toggleFull: () -> Void = {}
    var toggleRecording: () -> Void = {}
    var leave: () -> Void = {}
    /// Seconds of the recording in progress.
    var recording: () -> Int? = { nil }
    /// Remembers a choice for the next visit.
    var keep: (String, Any) -> Void = { _, _ in }

    init(touring: Bool, look: Look, town: Int = 0, sound: Sound?) {
        self.touring = touring
        self.look = look
        self.town = town
        tour = Tour(town)
        camera = Town.all[town].places[0].camera
        goal = camera
        self.sound = sound
        started = touring
        tubeGoal = look.tube
        current = Scene(town: town, camera: camera, hour: 16.2, garoa: 0, tilt: 0.3)
        sound?.play(look.style ?? 0)
        if !touring { lobby = Menu(paused: false, style: look.style ?? 0, town: town, music: volume(sound?.music), ambience: volume(sound?.ambience)) }
    }

    private var places: [Place] { Town.all[town].places }

    private func volume(_ level: Float?) -> Int { Int(((level ?? 0) * Float(Menu.steps)).rounded()) }

    // MARK: Time

    /// Lets time pass and returns what is on the screen.
    func advance(_ dt: Double) -> Scene {
        time += dt
        let scene = advance(Float(dt))
        sound?.follow(scene, Float(dt))
        return scene
    }

    private func advance(_ dt: Float) -> Scene {
        look.tube += (tubeGoal - look.tube) * (1 - expf(-dt * 8))
        if look.tube < 0.01 && tubeGoal == 0 { look.tube = 0 }
        if lobby != nil {
            if started { return current }
            // Behind the opening menu the view strolls around the first place.
            let t = Float(time - 40)
            var camera = places[0].camera
            camera.x += 15 * sinf(t * 0.05)
            camera.z += 11 * sinf(t * 0.037)
            camera.zoom = 62
            current = Scene(town: town, camera: camera, hour: 17.3, garoa: 0, tilt: 0.3)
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

        let near = places.filter { hypotf($0.x - camera.x, $0.z - camera.z) < max(9, camera.zoom * 0.24) && camera.zoom < $0.zoom * 1.9 }
            .min { hypotf($0.x - camera.x, $0.z - camera.z) < hypotf($1.x - camera.x, $1.z - camera.z) }
        let showing = near != nil && near?.name == caption?.name
        captionOpacity = clamp(captionOpacity + (showing ? dt * 2.4 : -dt * 3.4))
        if captionOpacity == 0 { caption = near }
        current = Scene(town: town, camera: camera, hour: hour, garoa: garoa, tilt: tilt, caption: caption, opacity: smooth(0, 1, captionOpacity))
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
        let reach = Town.all[town].reach
        goal.x = clamp(goal.x, reach.x0, reach.x1)
        goal.z = clamp(goal.z, reach.z0, reach.z1)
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
        let i = places.firstIndex { $0.name == (glide.map { g in places.first { $0.x == g.to.x && $0.z == g.to.z }?.name } ?? caption?.name) }
        let n = places.count
        go(to: places[((i ?? (by > 0 ? -1 : 0)) + by + n) % n])
    }

    private func set(hour: Float) {
        takeOver()
        hourGoal = hour
    }

    private func step(hour by: Int) {
        let now = touring ? current.hour : hourGoal
        let next = by > 0 ? Visit.hours.first { $0 > now + 0.1 } ?? Visit.hours[0] : Visit.hours.last { $0 < now - 0.1 } ?? Visit.hours[4]
        set(hour: next)
    }

    private func toggleGaroa() {
        takeOver()
        garoaGoal = garoaGoal > 0.5 ? 0 : 1
    }

    private func set(style: Int?) {
        look.style = style
        onStyle()
        lobby?.style = style ?? 0
        sound?.play(style ?? 0)
        keep("style", (style ?? 0) + 1)
        if lobby == nil { say(style.map { Cartridge.all[$0].name + " · " + Cartridge.all[$0].note } ?? Cartridge.name(nil)) }
    }

    /// Travels to another city: a tour starts its day there, a visitor comes down over its first place.
    private func set(town: Int) {
        guard town != self.town else { return }
        self.town = town
        tour = Tour(town)
        lobby?.town = town
        keep("town", town + 1)
        (tourTime, handoff, caption, captionOpacity, velocity) = (0, nil, nil, 0, .zero)
        let home = places[0].camera
        camera = home
        if started && !touring {
            camera.zoom = min(300, home.zoom * 2.6)
            glide = (camera, home, time, 4.5)
        }
        goal = home
        current = Scene(town: town, camera: home, hour: current.hour, garoa: current.garoa, tilt: current.tilt)
        if lobby == nil { say(Town.all[town].name + " · " + Town.all[town].note) }
        onTown()
    }

    /// Shows a few words for a moment.
    func say(_ text: String) { note = (text, time + 1.8) }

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
            if first { go(to: places[0], length: 3) } else { takeOver() }
        case .tour:
            close()
            if !touring { toggleTour() }
        case .quit: leave()
        case .town, .style, .music, .ambience: return change(line, 1)
        }
        tick(.press)
    }

    private func change(_ line: Int, _ by: Int) {
        guard let open = lobby, open.items.indices.contains(line) else { return }
        lobby?.chosen = line
        guard lobby?.change(line, by) == true, let now = lobby else { return }
        if now.style != open.style { set(style: now.style) }
        if now.town != open.town { set(town: now.town) }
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
            lobby = Menu(paused: true, style: look.style ?? 0, town: town, music: volume(sound?.music), ambience: volume(sound?.ambience))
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
        case .town(let i): set(town: i)
        case .nextTown(let by): set(town: (town + by + Town.all.count) % Town.all.count)
        case .full: toggleFull()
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
            case .nextHour(let by): step(hour: by)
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
        (s.style, s.town) = (look.style, town)
        (s.hour, s.garoa, s.camera) = (current.hour, current.garoa, current.camera)
        s.aspect = size.x / max(1, size.y)
        (s.touring, s.tube, s.signs, s.sound) = (touring, look.style == nil ? tiltGoal > 0.1 : tubeGoal > 0.5, captions, sound?.on ?? false)
        s.recording = recording()
        s.note = note.flatMap { $0.until > time ? $0.text : nil }
        s.menu = lobby
        return s
    }

    // MARK: Keys

    /// Takes a key that goes down and tells whether it means anything here. Arrows and the like go by their names.
    func press(key: String, shift: Bool = false, command: Bool = false, repeated: Bool = false) -> Bool {
        if let lobby {
            switch key {
            case "up", "w", "down", "s":
                let by = key == "up" || key == "w" ? -1 : 1
                perform(.point((lobby.chosen + by + lobby.items.count) % lobby.items.count))
            case "left", "a": perform(.change(lobby.chosen, -1))
            case "right", "d": perform(.change(lobby.chosen, 1))
            case "enter", " ": if !repeated { perform(.press(lobby.chosen)) }
            case "escape": if !repeated { perform(.menu) }
            case "f": perform(.full)
            case "n": perform(.sound)
            case "p": perform(.nextStyle(shift ? -1 : 1))
            case "c": perform(.nextTown(shift ? -1 : 1))
            default: return false
            }
            return true
        }
        let name = key == "=" ? "+" : key
        if !command && ["left", "right", "up", "down", "w", "a", "s", "d", "+", "-", ",", "."].contains(name) {
            takeOver()
            glide = nil
            keys.insert(name)
            return true
        }
        if repeated { return true }
        switch key {
        case "escape": perform(.menu)
        case " ": perform(.tour)
        case "q": perform(.turn(-1))
        case "e": perform(.turn(1))
        case "[": perform(.place(-1))
        case "]": perform(.place(1))
        case "g": perform(.garoa)
        case "p": perform(.nextStyle(shift ? -1 : 1))
        case "c": if !command { perform(.nextTown(shift ? -1 : 1)) }
        case "m": perform(.smooth)
        case "t": perform(.lens)
        case "l": perform(.signs)
        case "n": perform(.sound)
        case "r": perform(.record)
        case "f": perform(.full)
        case "h": perform(.hide)
        case "1", "2", "3", "4", "5": perform(.hour(Visit.hours[Int(key)! - 1]))
        default: return false
        }
        return true
    }

    func release(key: String) { keys.remove(key == "=" ? "+" : key) }
    func releaseKeys() { keys.removeAll() }

    // MARK: Hand

    /// Map units in a point of the view.
    private var unit: Float { 2 * camera.half(size.x / size.y).y / size.y }

    /// Takes hold of the city.
    func grab(turning: Bool = false) {
        if lobby != nil { return }
        takeOver()
        glide = nil
        if !turning { dragging = true }
    }

    /// Moves the city by points of the view, with y down.
    func drag(_ x: Float, _ y: Float) {
        if lobby != nil { return }
        pan(P2(-x, y) * unit)
    }

    func swivel(_ x: Float) {
        if lobby != nil { return }
        turning = true
        goal.yaw += x * 0.006
    }

    func release() {
        if lobby != nil { return }
        dragging = false
        turning = false
        snap()
    }

    /// Goes closer to a point counted from the middle of the view, with y up.
    func approach(_ x: Float, _ y: Float) {
        if lobby != nil { return }
        pan(P2(x, y) * unit)
        goal.zoom *= 0.6
    }

    func scroll(_ x: Float, _ y: Float) {
        if lobby != nil { return }
        takeOver()
        glide = nil
        drag(x, y)
    }

    /// Scales the view while a point counted from its middle, with y up, stays in place.
    func zoom(_ factor: Float, _ x: Float, _ y: Float) {
        if lobby != nil { return }
        takeOver()
        glide = nil
        let before = goal.zoom
        goal.zoom = clamp(goal.zoom * factor, 14, 300)
        pan(P2(x, y) / size.y * (before - goal.zoom))
    }
}

/// Keeps the smooth miniature at the pace of the screen by drawing it smaller.
struct Pace {
    /// Pixels of the largest picture.
    var most: Float = 6_000_000
    private var scale: Float = 1
    private var start = 0.0
    private var samples = 0
    /// Pictures a second at the full size.
    private var full = 0.0
    /// Whether the smallest size was no faster, as on a screen that is slow by itself.
    private var vain = false

    /// Counts a picture and tells whether the size may have changed.
    mutating func count(_ now: Double) -> Bool {
        if start == 0 { start = now }
        samples += 1
        guard now - start > 1.5 else { return false }
        let fps = Double(samples) / (now - start)
        if fps < 52 && !vain {
            if scale == 1 { full = fps }
            if scale > 0.55 { scale = max(0.55, scale - 0.09) } else if fps < full * 1.15 { (scale, vain) = (1, true) }
        } else if fps > 58.5 && scale < 1 { scale = min(1, scale + 0.03) }
        (samples, start) = (0, now)
        return true
    }

    mutating func reset() { (scale, vain) = (1, false) }

    /// A phone is small to look at and warms up in the hand.
    static let phone = Pace(most: 2_000_000)

    /// Pixels to draw for a view of this many. Pixel art is drawn small, so it always has some to spare.
    func size(_ width: Float, _ height: Float, smooth: Bool) -> (width: Int, height: Int) {
        let factor = smooth ? min(scale, (most / (width * height)).squareRoot()) : 1
        return (Int((width * factor / 2).rounded()) * 2, Int((height * factor / 2).rounded()) * 2)
    }
}

extension Scene {
    /// Levels of the music, the place by day, by night, and the rain, for what is on the screen.
    func levels(music: Float, ambience: Float) -> [Float] {
        let day = smooth(5, 6.6, hour) * (1 - smooth(18.2, 19.8, hour))
        let near = clamp(1.1 - log2f(camera.zoom / 50) * 0.22, 0.45, 1.3)
        let place = ambience * ambience * near * 1.5
        return [music * music * 1.5, place * sinf(day * .pi / 2), place * cosf(day * .pi / 2), place * garoa]
    }
}

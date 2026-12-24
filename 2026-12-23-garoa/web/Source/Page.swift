import Bridge
import Foundation
import Metal

/// The city in a page: draws the visit, shows its controls and hands it keys and gestures.
final class Page {
    private let renderer: Renderer
    private let visit: Visit
    private let board: Board
    private let sound: Sound
    private var (width, height) = (0, 0)
    private var pace: Pace
    private var canvas = MTLTexture.canvas(1, 1)
    private var previous = 0.0
    private var panels: [String: Panel] = [:]
    private var pressed = false
    private var recording: Double?
    /// Whether the canvas may need another size. It goes black when it changes, so it waits for the next picture.
    private var stale = false
    /// The style and the city on the screen, and whether the next ones have had their turn to show up in the controls.
    private var drawn: Look
    private var shown: Scene
    private var announced = false

    init(_ renderer: Renderer, _ pace: Pace, touring: Bool, look: Look, town: Int, music: Float, ambience: Float) {
        (self.renderer, self.pace) = (renderer, pace)
        renderer.thrifty = true
        drawn = look
        sound = Sound(music: music, ambience: ambience)
        visit = Visit(touring: touring, look: look, town: town, sound: sound)
        shown = visit.current
        board = Board(visit)
        visit.onStyle = { [unowned self] in
            self.pace.reset()
            stale = true
        }
        visit.toggleFull = { page_full() }
        visit.toggleRecording = { [unowned self] in page_record(recording == nil ? 1 : 0) }
        visit.recording = { [unowned self] in recording.map { Int(previous - $0) } }
        visit.keep = { key, value in
            let number = (value as? Float) ?? (value as? Int).map { Float($0) } ?? (value as? Bool == true ? 1 : 0)
            text(key) { page_keep($0, $1, number) }
        }
    }

    // MARK: Drawing

    /// Takes the size of the view in pixels and in points, and the pixels in each pixel of the controls.
    func resize(_ width: Int, _ height: Int, _ size: P2, unit: Int) {
        (self.width, self.height) = (width, height)
        visit.size = size
        board.fit(width, height, unit: unit)
        stale = true
    }

    private func fit() {
        stale = false
        // A recording keeps the size it started with.
        if recording != nil || width < 2 || height < 2 { return }
        let next = pace.size(Float(width), Float(height), smooth: visit.look.style == nil)
        guard canvas.width != next.width || canvas.height != next.height else { return }
        canvas = .canvas(next.width, next.height)
        page_size(Int32(next.width), Int32(next.height))
    }

    func frame(_ now: Double) {
        let dt = min(0.1, max(0, now - previous))
        previous = now
        if pace.count(now) || stale { fit() }
        let scene = visit.advance(dt)
        refresh(now)
        // Building a city takes a moment, so the controls change one picture ahead of it.
        announced = !announced && !renderer.holds(scene.town, visit.look.style)
        if !announced { drawn = visit.look }
        if !announced || scene.town == shown.town { shown = scene }
        renderer.advance(shown.town, to: visit.time)
        renderer.draw(shown, time: visit.time, captions: visit.captions, look: drawn, into: [canvas]).commit()
    }

    private func refresh(_ now: Double) {
        if let (image, hot) = board.aim(pressed: pressed) { page_pointer(image.pixels, Int32(image.width), Int32(image.height), Int32(hot.0), Int32(hot.1)) }
        guard board.refresh(now) else { return }
        for panel in board.panels {
            let old = panels[panel.name]
            if old?.image === panel.image && old?.x == panel.x && old?.y == panel.y { continue }
            text(panel.name) { page_panel($0, $1, panel.image.pixels, Int32(panel.image.width), Int32(panel.image.height), Int32(panel.x), Int32(panel.y)) }
        }
        let names = Set(board.panels.map(\.name))
        for name in panels.keys where !names.contains(name) { text(name) { page_clear($0, $1) } }
        panels = Dictionary(uniqueKeysWithValues: board.panels.map { ($0.name, $0) })
        renderer.foot = board.foot * canvas.height / max(1, height)
        renderer.side = board.side * canvas.width / max(1, width)
    }

    /// Draws one chosen view, as `--still` does in the app.
    func still(_ scene: Scene, _ look: Look, at time: Double) {
        fit()
        renderer.thrifty = false
        renderer.draw(scene, time: time, captions: scene.caption != nil, look: look, into: [canvas]).commit()
    }

    // MARK: Input

    func key(_ name: String, shift: Bool, command: Bool, repeated: Bool) -> Bool { visit.press(key: name, shift: shift, command: command, repeated: repeated) }

    /// Tells what is under the pointer: nothing, a control, or the small map.
    func handle(_ event: Event, _ x: Float, _ y: Float, _ z: Float) -> Int {
        let (i, j) = (Int(x), Int(y))
        if event.rawValue <= Event.lift.rawValue { board.slack = Int(z) }
        switch event {
        case .takes:
            if case .fly = board.command(i, j) { return 2 }
            return board.takes(i, j) ? 1 : 0
        case .hover: board.hover(i, j)
        case .leave: board.leave()
        case .press: board.press(i, j)
        case .slide: board.drag(i, j)
        case .lift: board.release()
        case .hold: pressed = x > 0
        case .grab: visit.grab(turning: x > 0)
        case .drag: visit.drag(x, y)
        case .swivel: visit.swivel(x)
        case .release: visit.release()
        case .approach: visit.approach(x, y)
        case .scroll: visit.scroll(x, y)
        case .zoom: visit.zoom(z, x, y)
        case .forget: visit.releaseKeys()
        case .started: sound.start(i)
        case .recording:
            recording = x > 0 ? previous : nil
            stale = true
        }
        return 0
    }

    func release(_ name: String) { visit.release(key: name) }
}

/// What the page tells the city. The order is the one of page/garoa.js.
enum Event: Int32 {
    /// Over the controls, in pixels of the interface, with the reach of the finger.
    case takes, hover, leave, press, slide, lift
    /// Whether a button is down, for the pointer.
    case hold
    /// Over the city, in points.
    case grab, drag, swivel, release, approach, scroll, zoom
    case forget, started, recording
}

// MARK: Doors

nonisolated(unsafe) private var renderer: Renderer!
nonisolated(unsafe) private var page: Page!
nonisolated(unsafe) private var pace = Pace()
private let scratch = UnsafeMutablePointer<UInt8>.allocate(capacity: 64)

private func word(_ length: Int32) -> String { String(decoding: UnsafeBufferPointer(start: scratch, count: Int(length)), as: UTF8.self) }

/// Where the page writes the name of a key.
@_expose(wasm, "scratch") @_cdecl("garoa_scratch")
func door_scratch() -> UnsafeMutablePointer<UInt8> { scratch }

@_expose(wasm, "build") @_cdecl("garoa_build")
func door_build(small: Int32, touch: Int32, full: Int32, record: Int32) {
    let constants = Style.allCases.map { "const int S_\($0) = \($0.rawValue);" } + ["const int S_count = \(Style.allCases.count);"]
    renderer = try! Renderer(MTLDevice(), MTLLibrary(constants: constants.joined(separator: "\n")), slots: 3, shadows: small > 0 ? 2048 : 4096)
    renderer.room = small > 0 ? 2 : 4
    if small > 0 { pace = .phone }
    if touch > 0 { Control.suitFingers() }
    Control.all.removeAll { $0.command == .full && full == 0 || $0.command == .record && record == 0 }
}

/// Builds a city in a style ahead of its first picture.
@_expose(wasm, "raise") @_cdecl("garoa_raise")
func door_raise(town: Int32, style: Int32) { _ = renderer.world(Int(town), style < 0 ? nil : Int(style)) }

/// The city with a name, or else the one of the last visit.
@_expose(wasm, "find") @_cdecl("garoa_find")
func door_find(length: Int32, last: Int32) -> Int32 { Int32(Town.find(word(length)) ?? min(Town.all.count, max(1, Int(last))) - 1) }

/// Fills the streets as they are at a given second.
@_expose(wasm, "warm") @_cdecl("garoa_warm")
func door_warm(town: Int32, clock: Double) { renderer.warm(Int(town), before: clock) }

@_expose(wasm, "open") @_cdecl("garoa_open")
func door_open(town: Int32, style: Int32, tube: Float, music: Float, ambience: Float, touring: Int32) {
    page = Page(renderer, pace, touring: touring > 0, look: Look(style: style < 0 ? nil : Int(style), tube: tube), town: Int(town), music: music, ambience: ambience)
}

@_expose(wasm, "resize") @_cdecl("garoa_resize")
func door_resize(width: Int32, height: Int32, across: Float, down: Float, unit: Int32) {
    page.resize(Int(width), Int(height), P2(across, down), unit: Int(unit))
}

@_expose(wasm, "unit") @_cdecl("garoa_unit")
func door_unit(width: Int32, height: Int32, density: Float) -> Int32 { Int32(Hud.unit(Int(width), Int(height), density: density)) }

@_expose(wasm, "frame") @_cdecl("garoa_frame")
func door_frame(now: Double) { page.frame(now) }

@_expose(wasm, "key") @_cdecl("garoa_key")
func door_key(length: Int32, flags: Int32) -> Int32 { page.key(word(length), shift: flags & 1 > 0, command: flags & 2 > 0, repeated: flags & 4 > 0) ? 1 : 0 }

@_expose(wasm, "unkey") @_cdecl("garoa_unkey")
func door_unkey(length: Int32) { page.release(word(length)) }

@_expose(wasm, "handle") @_cdecl("garoa_handle")
func door_handle(event: Int32, x: Float, y: Float, z: Float) -> Int32 { Int32(page.handle(Event(rawValue: event)!, x, y, z)) }

@_expose(wasm, "still") @_cdecl("garoa_still")
func door_still(town: Int32, place: Int32, x: Float, z: Float, zoom: Float, turns: Float, hour: Float, garoa: Float, tilt: Float, clock: Double, style: Int32, tube: Float) {
    var camera = Camera(x: x, z: z, zoom: zoom)
    let places = Town.all[Int(town)].places
    if place >= 0 && zoom <= 0 { camera = places[Int(place)].camera }
    camera.yaw += turns * .pi / 2
    var scene = Scene(town: Int(town), camera: camera, hour: hour, garoa: garoa, tilt: tilt)
    if place >= 0 && zoom > 0 { (scene.caption, scene.opacity) = (places[Int(place)], 1) }
    page.still(scene, Look(style: style < 0 ? nil : Int(style), tube: tube), at: clock)
}

nonisolated(unsafe) private var tape = Tape(0)
nonisolated(unsafe) private var side: UnsafeMutablePointer<Float>?

/// Synthesizes a loop of the score and returns how many samples each side has.
@_expose(wasm, "synthesize") @_cdecl("garoa_synthesize")
func door_synthesize(loop: Int32) -> Int32 {
    tape = Score.loops[Int(loop)].song().mix()
    return Int32(tape.count)
}

/// Lends the left or the right side of the last loop.
@_expose(wasm, "side") @_cdecl("garoa_side")
func door_side(right: Int32) -> UnsafeMutablePointer<Float> {
    side?.deallocate()
    let made = UnsafeMutablePointer<Float>.allocate(capacity: tape.count)
    made.update(from: right > 0 ? tape.right : tape.left, count: tape.count)
    side = made
    return made
}

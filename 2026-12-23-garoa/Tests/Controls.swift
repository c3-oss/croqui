import AppKit
import Foundation
import simd

/// The controls under the pointer and under the fingers.
func checkControls() throws {
    // MARK: Controls

    /// Lays the controls and the menu out in every style. Sizes are in pixels of the screen, `density` of them in a point.
    func layout(_ windows: [(w: Int, h: Int, density: Float)]) -> [String: [CGImage]] {
        var looks: [String: [CGImage]] = [:]
        for (style, cartridge) in Cartridge.all.enumerated() {
            for (w, h, density) in windows {
                let unit = Hud.unit(w, h, density: density)
                let (width, height) = (w / unit, h / unit)
                var status = Status(style: style, camera: masp, aspect: Float(w) / Float(h), recording: 83, note: "com som")
                let play = Hud.panels(status, width: width, height: height)
                status.menu = Menu(paused: true, style: style, music: 3, ambience: 8)
                let open = Hud.panels(status, width: width, height: height)
                for (name, panels) in [("controls", play), ("menu", open)] {
                    let boxes = panels.map(\.box)
                    let inside = boxes.allSatisfy { $0.x >= 0 && $0.y >= 0 && $0.x + $0.w <= width && $0.y + $0.h <= height }
                    let apart = boxes.indices.allSatisfy { i in boxes.indices.allSatisfy { j in
                        let (a, b) = (boxes[i], boxes[j])
                        // A narrow phone shows the notes of its open menu over the last line.
                        return i >= j || name == "menu" && Control.fingers && panels[j].name == "note" || a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y
                    } }
                    if !inside || !apart { expect(false, "\(cartridge.name): the \(name) fit \(w) × \(h), \(panels.map { ($0.name, $0.box) })") }
                }
                let commands = play.flatMap(\.areas).map(\.command), lines = open.flatMap(\.areas).map(\.command)
                let whole = Control.all.compactMap(\.command).allSatisfy(commands.contains) && Cartridge.all.indices.allSatisfy { commands.contains(.style($0)) }
                let rows = status.menu!.items.indices.allSatisfy { lines.contains(.press($0)) } && [3, 4, 5, 6].allSatisfy { lines.contains(.change($0, 1)) && lines.contains(.change($0, -1)) }
                if !whole || !rows { expect(false, "\(cartridge.name): every control and line takes clicks at \(w) × \(h)") }
                if Control.fingers {
                    let small = (play + open).filter { !["badge", "note"].contains($0.name) }.flatMap(\.areas).filter { Float($0.box.w * unit) < 32 * density || Float($0.box.h * unit) < 36 * density }
                    if !small.isEmpty { expect(false, "\(cartridge.name): a finger hits every control at \(w) × \(h), \(small)") }
                }
                let map = play.first { $0.name == "map" }!.box
                status.menu = nil
                let spot = Hud.spot(map.x + map.w / 2, map.y + map.h / 3, status, width: width, height: height)
                if spot.map({ abs($0.x) > 280 || abs($0.z) > 280 }) ?? true { expect(false, "\(cartridge.name): the small map leads into the city") }
                if w == windows[2].w { looks[cartridge.name] = [play.first { $0.name == "bar" }!.image, open.first { $0.name == "menu" }!.image] }
            }
        }
        return looks
    }
    let windows = [(840, 1280), (1400, 840), (2580, 1452), (3024, 1964), (1440, 2560)].map { (w: $0.0, h: $0.1, density: Float(2)) }
    let looks = layout(windows)
    expect(looks.count == 10, "controls and menu of the ten styles fit \(windows.count) windows without covering each other, and all take clicks")

    /// Share of different pixels between two images, from their top left corner.
    func apart(_ a: CGImage, _ b: CGImage) -> Double {
        func bytes(_ image: CGImage) -> [UInt8] {
            var out = [UInt8](repeating: 0, count: 128 * 24 * 4)
            let context = CGContext(data: &out, width: 128, height: 24, bitsPerComponent: 8, bytesPerRow: 512, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
            context.draw(image, in: CGRect(x: 0, y: 24 - image.height, width: image.width, height: image.height))
            return out
        }
        let (p, q) = (bytes(a), bytes(b))
        return Double(stride(from: 0, to: p.count, by: 4).filter { k in (0..<3).contains { abs(Int(p[k + $0]) - Int(q[k + $0])) > 24 } }.count) / Double(p.count / 4)
    }
    let nearest = looks.keys.map { name in looks.keys.filter { $0 != name }.map { apart(looks[name]![0], looks[$0]![0]) }.min()! }.min()!
    expect(nearest > 0.3, String(format: "the controls of any two styles differ in %.0f%% of their pixels or more", nearest * 100))
    expect(Town.all.flatMap(\.places).allSatisfy { place in Cartridge.all.indices.allSatisfy { Hud.sign(place.name, place.note, style: $0).width < 330 } }, "the signs of every style fit a vertical frame")

    let stage = try Stage(gpu, resources, NSRect(x: 0, y: 0, width: 960, height: 540), touring: false, look: Look(tube: 1), town: 0, sound: nil)
    var kept: [String: Any] = [:]
    stage.keep = { kept[$0] = $1 }
    func line(_ item: Menu.Item) -> Int { stage.lobby!.items.firstIndex(of: item)! }
    expect(stage.lobby?.items.first == .explore, "the piece opens on its menu")
    stage.perform(.change(line(.style), 1))
    stage.perform(.change(line(.style), 1))
    stage.perform(.change(line(.style), -1))
    expect(stage.look.style == 1 && kept["style"] as? Int == 2, "the menu changes the style and remembers it")
    stage.perform(.change(line(.town), 1))
    expect(stage.visit.town == 1 && kept["town"] as? Int == 2 && stage.visit.current.town == 1, "the menu changes the city and remembers it")
    stage.perform(.change(line(.town), -1))
    stage.perform(.change(line(.town), -1))
    expect(stage.visit.town == Town.all.count - 1, "the cities go round")
    stage.perform(.town(0))
    stage.perform(.change(line(.music), -Menu.steps * 2))
    expect(stage.lobby?.music == 0 && kept["music"] as? Float == 0, "volumes stop at their ends")
    stage.perform(.menu)
    expect(stage.lobby != nil, "the opening menu stays until something is chosen")
    stage.perform(.press(line(.tour)))
    expect(stage.lobby == nil && stage.touring, "the menu starts the passeio")
    stage.perform(.menu)
    expect(stage.lobby?.items.first == .resume, "Esc brings the menu back")
    stage.perform(.press(line(.resume)))
    expect(stage.lobby == nil && stage.touring, "the passeio goes on from the menu")
    stage.perform(.lens)
    expect(!stage.status.tube && kept["tube"] as? Bool == false, "T switches the tube off, also for the next visit")
    stage.perform(.lens)
    expect(stage.status.tube && kept["tube"] as? Bool == true, "T brings the tube back")
    stage.perform(.menu)
    stage.perform(.press(line(.explore)))
    expect(stage.lobby == nil && !stage.touring, "exploring takes the camera from the passeio")
    for control in Control.all { if let command = control.command, command != .record, command != .full { stage.perform(command) } }
    expect(stage.lobby != nil && stage.bare, "every control answers without a window")

    // A window that is never shown carries real clicks to the controls.
    let desk = Desk(stage)
    let window = NSWindow(contentRect: stage.frame, styleMask: [.titled], backing: .buffered, defer: true)
    window.contentView = desk
    desk.layoutSubtreeIfNeeded()
    func click(_ find: (Command) -> Bool) -> Bool {
        let scale = window.backingScaleFactor
        let (w, h) = (Int(desk.bounds.width * scale), Int(desk.bounds.height * scale))
        let unit = Hud.unit(w, h)
        desk.needsLayout = true
        desk.layoutSubtreeIfNeeded()
        guard let box = Hud.panels(stage.status, width: w / unit, height: h / unit).flatMap(\.areas).first(where: { find($0.command) })?.box else { return false }
        let x = (CGFloat(box.x) + CGFloat(box.w) / 2) * CGFloat(unit) / scale, y = desk.bounds.height - (CGFloat(box.y) + CGFloat(box.h) / 2) * CGFloat(unit) / scale
        let event = NSEvent.mouseEvent(with: .leftMouseDown, location: NSPoint(x: x, y: y), modifierFlags: [], timestamp: 0, windowNumber: window.windowNumber, context: nil, eventNumber: 0, clickCount: 1, pressure: 1)!
        guard let view = window.contentView!.superview!.hitTest(event.locationInWindow) else { return false }
        view.mouseDown(with: event)
        return view === desk
    }
    let music = stage.lobby!.music
    expect(click { $0 == .change(line(.music), 1) } && stage.lobby?.music == music + 1, "a click on an arrow of the menu turns the music up")
    expect(click { $0 == .press(line(.explore)) } && stage.lobby == nil, "a click on a line of the menu leaves it")
    if stage.bare { stage.perform(.hide) }
    expect(click { $0 == .style(4) } && stage.look.style == 4, "a click on a map changes the style")
    expect(click { $0 == .tour } && stage.touring, "a click on a key does what the key does")
    expect(window.contentView!.superview!.hitTest(NSPoint(x: 480, y: 270)) === stage, "the rest of the window belongs to the city")

    // MARK: Fingers

    Control.suitFingers()
    let phones = [(750, 1334, 2), (1334, 750, 2), (1125, 2184, 3), (2136, 1062, 3), (1170, 2289, 3), (2250, 1107, 3), (1320, 2580, 3), (2490, 1257, 3), (1668, 2388, 2), (2388, 1668, 2)].map { (w: $0.0, h: $0.1, density: Float($0.2)) }
    expect(layout(phones).count == 10, "the buttons of the ten styles fit \(phones.count) phones and tablets, large enough for a finger")

    // An upright phone, whose controls start below the camera.
    do {
        let visit = Visit(touring: false, look: Look(tube: 1), sound: nil)
        let board = Board(visit), fingers = Fingers(visit, board)
        visit.size = P2(390, 844)
        let unit = Hud.unit(1170, 2289, density: 3)
        (fingers.corner, fingers.scale) = (P2(0, 47), Float(unit) / 3)
        board.fit(1170, 2289, unit: unit)
        var clock = 0.0
        func pass(_ seconds: Double) {
            for _ in 0..<Int(seconds * 60) { _ = visit.advance(1.0 / 60) }
            clock += seconds
            _ = board.refresh(clock)
        }
        func spot(_ find: (Command) -> Bool) -> P2 {
            let box = board.panels.flatMap(\.areas).first { find($0.command) }!.box
            return fingers.corner + P2(Float(box.x) + Float(box.w) / 2, Float(box.y) + Float(box.h) / 2) * fingers.scale
        }
        func tap(_ p: P2) {
            fingers.began(1, p)
            fingers.ended(1, p, clock)
            pass(0.1)
        }
        let middle = P2(195, 422)
        pass(0.1)
        fingers.began(1, spot { $0 == .press(0) })
        fingers.moved(1, P2(5, 60))
        fingers.ended(1, P2(5, 60), clock)
        expect(visit.lobby != nil, "a finger that slides off a line of the menu leaves it alone")
        tap(spot { $0 == .press(0) })
        expect(visit.lobby == nil, "a tap on a line of the menu presses it")
        pass(4)
        let start = visit.status.camera
        fingers.began(1, middle)
        for i in 1...10 { fingers.moved(1, middle + P2(Float(i) * 8, 0)) }
        pass(1)
        fingers.ended(1, middle + P2(80, 0), clock)
        pass(1)
        let moved = visit.status.camera
        let shift = P2(moved.x - start.x, moved.z - start.z), wide = 2 * start.half(390.0 / 844).x
        expect(abs(simd_length(shift) / (wide * 80 / 390) - 1) < 0.03, "the city follows a finger point by point")
        fingers.began(1, middle - P2(40, 0))
        fingers.began(2, middle + P2(40, 0))
        for i in 1...10 {
            fingers.moved(1, middle - P2(40 + Float(i) * 4, 0))
            fingers.moved(2, middle + P2(40 + Float(i) * 4, 0))
        }
        fingers.began(3, middle + P2(0, 200))
        fingers.ended(3, middle + P2(0, 200), clock)
        fingers.ended(2, middle + P2(80, 0), clock)
        fingers.ended(1, middle - P2(80, 0), clock)
        pass(2)
        expect(abs(visit.status.camera.zoom / moved.zoom - 0.5) < 0.01, "two fingers twice as far apart show the city twice as large")
        let near = visit.status.camera.zoom
        tap(middle)
        pass(1)
        expect(abs(visit.status.camera.zoom / near - 1) < 0.01, "one tap on the city leaves the view alone")
        tap(middle)
        tap(middle)
        pass(2)
        expect(abs(visit.status.camera.zoom / near - 0.6) < 0.01, "two taps come closer")
        tap(spot { $0 == .style(4) })
        expect(visit.look.style == 4 && board.hovered == nil, "a tap on a slot changes the style")
        let slot = spot { $0 == .style(6) }
        fingers.began(1, slot)
        fingers.ended(1, slot, clock, broken: true)
        expect(visit.look.style == 4, "a touch the system takes away presses nothing")
        let map = board.panels.first { $0.name == "map" }!.box
        tap(fingers.corner + P2(Float(map.x + map.w / 2), Float(map.y + map.h / 3)) * fingers.scale)
        pass(2)
        let there = Hud.spot(map.x + map.w / 2, map.y + map.h / 3, visit.status, width: 1170 / unit, height: 2289 / unit)!
        expect(hypotf(visit.status.camera.x - there.x, visit.status.camera.z - there.z) < 12, "a tap on the small map flies there")
    }
}

import AppKit

/// Layers of the controls. Every click goes through them to the view behind.
private final class Pane: NSView {
    override var isFlipped: Bool { true }
    override func hitTest(_ point: NSPoint) -> NSView? { nil }
}

/// Lays the controls over the city and turns what the pointer does into commands.
final class Desk: NSView {
    private let stage: Stage
    private let glass = Pane()
    private var layers: [String: CALayer] = [:]
    private var panels: [Panel] = []
    private var shown: Status?
    private var drawn = 0.0
    private var hovered: Int?
    private var sailing = false
    private var pointer: (style: Int, pressed: Bool, unit: Int, cursor: NSCursor)?

    init(_ stage: Stage) {
        self.stage = stage
        super.init(frame: stage.frame)
        glass.wantsLayer = true
        addSubview(stage)
        addSubview(glass)
        stage.onFrame = { [weak self] in self?.refresh() }
    }

    required init(coder: NSCoder) { fatalError() }
    override var isFlipped: Bool { true }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

    override func layout() {
        super.layout()
        stage.frame = bounds
        glass.frame = bounds
        shown = nil
        refresh()
    }

    // MARK: Drawing

    private var backing: CGFloat { window?.backingScaleFactor ?? 2 }
    private var size: (w: Int, h: Int) { (Int(bounds.width * backing), Int(bounds.height * backing)) }
    /// Screen pixels per pixel of the controls.
    private var unit: Int { Hud.unit(size.w, size.h) }

    private func refresh() {
        guard bounds.width > 1 else { return }
        var status = stage.status
        status.hovered = stage.lobby == nil ? hovered : nil
        aim(status.style ?? 0)
        guard status != shown else { return }
        // The clock and the map follow the view twelve times a second, the rest at once.
        let now = CACurrentMediaTime()
        if var last = shown {
            (last.camera, last.hour, last.garoa) = (status.camera, status.hour, status.garoa)
            if last == status && now - drawn < 1.0 / 12 { return }
        }
        (shown, drawn) = (status, now)
        let unit = unit
        panels = Hud.panels(status, width: size.w / unit, height: size.h / unit).filter { !stage.bare || status.menu != nil || !["bar", "map"].contains($0.name) }
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        let scale = CGFloat(unit) / backing
        for panel in panels {
            let layer = layers[panel.name] ?? CALayer()
            if layer.superlayer == nil {
                layer.magnificationFilter = .nearest
                layer.minificationFilter = .nearest
                layers[panel.name] = layer
                glass.layer?.addSublayer(layer)
            }
            layer.contents = panel.image
            layer.frame = CGRect(x: CGFloat(panel.x) * scale, y: CGFloat(panel.y) * scale, width: CGFloat(panel.image.width) * scale, height: CGFloat(panel.image.height) * scale)
        }
        for (name, layer) in layers where !panels.contains(where: { $0.name == name }) {
            layer.removeFromSuperlayer()
            layers[name] = nil
        }
        CATransaction.commit()
        stage.renderer.foot = (panels.first { $0.name == "bar" }?.image.height ?? 0) * unit
    }

    /// Dresses the pointer in the style, open or holding the city.
    private func aim(_ style: Int) {
        let pressed = NSEvent.pressedMouseButtons & 1 == 1
        if let pointer, pointer.style == style, pointer.pressed == pressed, pointer.unit == unit { return }
        let (image, hot) = Hud.pointer(style: style, pressed: pressed)
        let scale = CGFloat(unit) / backing
        let large = NSImage(size: NSSize(width: CGFloat(image.width) * scale, height: CGFloat(image.height) * scale), flipped: false) { rect in
            NSGraphicsContext.current?.imageInterpolation = .none
            NSGraphicsContext.current?.cgContext.draw(image, in: rect)
            return true
        }
        let cursor = NSCursor(image: large, hotSpot: NSPoint(x: CGFloat(hot.0) * scale, y: CGFloat(hot.1) * scale))
        pointer = (style, pressed, unit, cursor)
        window?.invalidateCursorRects(for: self)
        if let window, window.isKeyWindow, bounds.contains(convert(window.mouseLocationOutsideOfEventStream, from: nil)) { cursor.set() }
    }

    override func resetCursorRects() { if let pointer { addCursorRect(bounds, cursor: pointer.cursor) } }

    // MARK: Pointer

    private func spot(_ event: NSEvent) -> (x: Int, y: Int) {
        let p = convert(event.locationInWindow, from: nil)
        let scale = backing / CGFloat(unit)
        return (Int(p.x * scale), Int(p.y * scale))
    }

    private func command(_ x: Int, _ y: Int) -> Command? {
        for panel in panels.reversed() { if let area = panel.areas.first(where: { $0.box.contains(x, y) }) { return area.command } }
        if panels.contains(where: { $0.name == "map" }), let (x, z) = Hud.spot(x, y, stage.status, width: size.w / unit, height: size.h / unit) { return .fly(x, z) }
        return nil
    }

    /// The controls take their clicks, everything else belongs to the city.
    override func hitTest(_ point: NSPoint) -> NSView? {
        guard super.hitTest(point) != nil else { return nil }
        let p = superview.map { convert(point, from: $0) } ?? point
        let scale = backing / CGFloat(unit)
        return stage.lobby != nil || command(Int(p.x * scale), Int(p.y * scale)) != nil ? self : stage
    }

    override func updateTrackingAreas() {
        super.updateTrackingAreas()
        trackingAreas.forEach(removeTrackingArea)
        addTrackingArea(NSTrackingArea(rect: .zero, options: [.mouseMoved, .mouseEnteredAndExited, .activeInKeyWindow, .inVisibleRect], owner: self))
    }

    override func mouseMoved(with event: NSEvent) {
        let (x, y) = spot(event)
        hovered = nil
        switch command(x, y) {
        case .style(let i): hovered = i
        case .press(let line), .change(let line, _), .point(let line): stage.perform(.point(line))
        default: break
        }
    }

    override func mouseExited(with event: NSEvent) { hovered = nil }

    override func mouseDown(with event: NSEvent) {
        let (x, y) = spot(event)
        guard let command = command(x, y) else { return }
        if case .fly = command { sailing = true }
        stage.perform(command)
    }

    override func mouseDragged(with event: NSEvent) {
        let (x, y) = spot(event)
        if sailing, case .fly(let x, let z)? = command(x, y) { stage.sail(x, z) }
    }

    override func mouseUp(with event: NSEvent) { sailing = false }
    override func scrollWheel(with event: NSEvent) { stage.scrollWheel(with: event) }
    override func magnify(with event: NSEvent) { stage.magnify(with: event) }
}

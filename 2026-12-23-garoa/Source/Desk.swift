import AppKit

/// Layers of the controls. Every click goes through them to the view behind.
private final class Pane: NSView {
    override var isFlipped: Bool { true }
    override func hitTest(_ point: NSPoint) -> NSView? { nil }
}

/// Lays the controls over the city and hands them what the pointer does.
final class Desk: NSView {
    private let stage: Stage
    private let board: Board
    private let glass = Pane()
    private var layers: [String: CALayer] = [:]
    private var cursor: NSCursor?

    init(_ stage: Stage) {
        self.stage = stage
        board = Board(stage.visit)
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
        let (w, h) = (Int(bounds.width * backing), Int(bounds.height * backing))
        unit = Hud.unit(w, h)
        board.fit(w, h, unit: unit)
        refresh()
    }

    override func viewDidChangeBackingProperties() {
        super.viewDidChangeBackingProperties()
        needsLayout = true
    }

    // MARK: Drawing

    private var backing: CGFloat { window?.backingScaleFactor ?? 2 }
    /// Screen pixels per pixel of the controls.
    private var unit = 2

    private func refresh() {
        guard bounds.width > 1 else { return }
        aim()
        guard board.refresh(CACurrentMediaTime()) else { return }
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        let scale = CGFloat(unit) / backing
        for panel in board.panels {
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
        for (name, layer) in layers where !board.panels.contains(where: { $0.name == name }) {
            layer.removeFromSuperlayer()
            layers[name] = nil
        }
        CATransaction.commit()
        stage.renderer.foot = board.foot
    }

    private func aim() {
        guard let (image, hot) = board.aim(pressed: NSEvent.pressedMouseButtons & 1 == 1) else { return }
        let scale = CGFloat(unit) / backing
        let large = NSImage(size: NSSize(width: CGFloat(image.width) * scale, height: CGFloat(image.height) * scale), flipped: false) { rect in
            NSGraphicsContext.current?.imageInterpolation = .none
            NSGraphicsContext.current?.cgContext.draw(image, in: rect)
            return true
        }
        let made = NSCursor(image: large, hotSpot: NSPoint(x: CGFloat(hot.0) * scale, y: CGFloat(hot.1) * scale))
        cursor = made
        window?.invalidateCursorRects(for: self)
        if let window, window.isKeyWindow, bounds.contains(convert(window.mouseLocationOutsideOfEventStream, from: nil)) { made.set() }
    }

    override func resetCursorRects() { if let cursor { addCursorRect(bounds, cursor: cursor) } }

    // MARK: Pointer

    private func spot(_ point: NSPoint) -> (x: Int, y: Int) {
        let scale = backing / CGFloat(unit)
        return (Int(point.x * scale), Int(point.y * scale))
    }

    private func spot(_ event: NSEvent) -> (x: Int, y: Int) { spot(convert(event.locationInWindow, from: nil)) }

    override func hitTest(_ point: NSPoint) -> NSView? {
        guard super.hitTest(point) != nil else { return nil }
        let (x, y) = spot(superview.map { convert(point, from: $0) } ?? point)
        return board.takes(x, y) ? self : stage
    }

    override func updateTrackingAreas() {
        super.updateTrackingAreas()
        trackingAreas.forEach(removeTrackingArea)
        addTrackingArea(NSTrackingArea(rect: .zero, options: [.mouseMoved, .mouseEnteredAndExited, .activeInKeyWindow, .inVisibleRect], owner: self))
    }

    override func mouseMoved(with event: NSEvent) {
        let (x, y) = spot(event)
        board.hover(x, y)
    }

    override func mouseExited(with event: NSEvent) { board.leave() }

    override func mouseDown(with event: NSEvent) {
        let (x, y) = spot(event)
        board.press(x, y)
    }

    override func mouseDragged(with event: NSEvent) {
        let (x, y) = spot(event)
        board.drag(x, y)
    }

    override func mouseUp(with event: NSEvent) { board.release() }
    override func scrollWheel(with event: NSEvent) { stage.scrollWheel(with: event) }
    override func magnify(with event: NSEvent) { stage.magnify(with: event) }
}

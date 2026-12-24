import CoreGraphics
import Foundation

/// The controls over the city. Draws them when they change and tells what each point of them asks for.
/// Points count interface pixels from the top left.
final class Board {
    private let visit: Visit
    private(set) var panels: [Panel] = []
    private(set) var hovered: Int?
    /// What the finger on a button would ask for.
    private var held: Command?
    private var (width, height, unit) = (0, 0, 1)
    private var shown: Status?
    private var drawn = 0.0
    private var sailing = false
    private var pointer: (style: Int, pressed: Bool, unit: Int)?

    init(_ visit: Visit) { self.visit = visit }

    /// How far from a control a finger may land and still press it.
    var slack = 0

    /// Screen pixels that the bar covers at the bottom, and the group of buttons at the left.
    var foot: Int { (panels.first { $0.name == "bar" }?.image.height ?? 0) * unit }
    var side: Int { (panels.first { $0.name == "left" }?.image.width ?? 0) * unit }

    /// Fits the controls to a view of so many screen pixels, `unit` of them for each pixel of the interface.
    func fit(_ width: Int, _ height: Int, unit: Int) {
        (self.width, self.height, self.unit) = (width / unit, height / unit, unit)
        shown = nil
    }

    /// Draws again what changed since the last time. Returns false if everything is still in place.
    func refresh(_ now: Double) -> Bool {
        var status = visit.status
        (status.hovered, status.held) = visit.lobby == nil ? (hovered, held) : (nil, nil)
        guard status != shown else { return false }
        // The clock and the map follow the view twelve times a second, the rest at once.
        if var last = shown {
            (last.camera, last.hour, last.garoa) = (status.camera, status.hour, status.garoa)
            if last == status && now - drawn < 1.0 / 12 { return false }
        }
        (shown, drawn) = (status, now)
        panels = Hud.panels(status, width: width, height: height).filter { !visit.bare || status.menu != nil || !["bar", "left", "right", "map"].contains($0.name) }
        return true
    }

    /// A pointer in the colours of the style, open or holding the city, when it has to change.
    func aim(pressed: Bool) -> (image: CGImage, hot: (Int, Int))? {
        let style = visit.look.style ?? 0
        if let pointer, pointer == (style, pressed, unit) { return nil }
        pointer = (style, pressed, unit)
        return Hud.pointer(style: style, pressed: pressed)
    }

    // MARK: Pointer

    func command(_ x: Int, _ y: Int) -> Command? {
        for panel in panels.reversed() { if let area = panel.areas.first(where: { $0.box.contains(x, y) }) { return area.command } }
        if slack > 0, let near = panels.flatMap(\.areas).map({ (gap($0.box, x, y), $0.command) }).min(by: { $0.0 < $1.0 }), near.0 <= slack { return near.1 }
        if panels.contains(where: { $0.name == "map" }), let (x, z) = Hud.spot(x, y, visit.status, width: width, height: height) { return .fly(x, z) }
        return nil
    }

    private func gap(_ box: Box, _ x: Int, _ y: Int) -> Int { max(box.x - x, x - box.x - box.w + 1, box.y - y, y - box.y - box.h + 1, 0) }

    /// The controls take their clicks, everything else belongs to the city.
    func takes(_ x: Int, _ y: Int) -> Bool { visit.lobby != nil || command(x, y) != nil }

    func hover(_ x: Int, _ y: Int) {
        leave()
        let command = command(x, y)
        if Control.fingers { held = command }
        switch command {
        case .style(let i): hovered = i
        case .press(let line), .change(let line, _), .point(let line): visit.perform(.point(line))
        default: break
        }
    }

    func leave() { (hovered, held) = (nil, nil) }

    func press(_ x: Int, _ y: Int) {
        guard let command = command(x, y) else { return }
        if case .fly = command { sailing = true }
        visit.perform(command)
    }

    func drag(_ x: Int, _ y: Int) {
        if sailing, case .fly(let x, let z)? = command(x, y) { visit.sail(x, z) }
    }

    func release() { sailing = false }
}

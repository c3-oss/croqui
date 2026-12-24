import Foundation
import simd

/// Tells what the fingers on the screen want: press a control, move the city, pinch it or come closer with two taps.
/// Places are in points from the top left of the view.
final class Fingers {
    private enum Mode { case idle, press, tap, grab, pinch }

    /// How far from a control a finger may land, in points.
    private static let reach: Float = 8
    private let visit: Visit
    private let board: Board
    private var down: [(id: Int, at: P2, way: Float)] = []
    private var mode = Mode.idle
    private var spread: Float = 0
    private var tapped: (time: Double, at: P2)?

    /// Where the controls begin, and the points in each of their pixels.
    var corner = P2.zero
    var scale: Float = 1 { didSet { board.slack = Int(Fingers.reach / scale) } }

    /// Told when a control takes a finger.
    var onPress: () -> Void = {}

    init(_ visit: Visit, _ board: Board) { (self.visit, self.board) = (visit, board) }

    private func pixel(_ p: P2) -> (Int, Int) {
        let q = ((p - corner) / scale).rounded(.down)
        return (Int(q.x), Int(q.y))
    }

    /// Counted from the middle of the view, with y up.
    private func spot(_ p: P2) -> P2 { P2(p.x - visit.size.x / 2, visit.size.y / 2 - p.y) }
    private var middle: P2 { down.reduce(P2.zero) { $0 + $1.at } / Float(down.count) }
    private var apart: Float { max(10, simd_distance(down[0].at, down[1].at)) }

    func began(_ id: Int, _ at: P2) {
        down.append((id, at, 0))
        if down.count == 2 && (mode == .grab || mode == .tap) {
            if mode == .tap {
                board.leave()
                visit.grab()
            }
            mode = .pinch
            spread = apart
        }
        guard down.count == 1 else { return }
        let (x, y) = pixel(at)
        if case .fly? = board.command(x, y) {
            mode = .press
            board.press(x, y)
            onPress()
        } else if board.takes(x, y) {
            // A control is pressed when the finger leaves, so it can slide off one it did not mean.
            mode = .tap
            board.hover(x, y)
        } else {
            mode = .grab
            visit.grab()
        }
    }

    func moved(_ id: Int, _ at: P2) {
        guard let i = down.firstIndex(where: { $0.id == id }) else { return }
        let before = middle, step = at - down[i].at
        down[i].at = at
        down[i].way += simd_length(step)
        let (x, y) = pixel(at)
        switch mode {
        case .press: board.drag(x, y)
        case .tap: board.hover(x, y)
        case .grab: visit.drag(step.x, step.y)
        case .pinch:
            let (shift, now, center) = (middle - before, apart, spot(middle))
            visit.drag(shift.x, shift.y)
            visit.zoom(spread / now, center.x, center.y)
            spread = now
        case .idle: break
        }
    }

    /// `broken` tells that the system took the finger away.
    func ended(_ id: Int, _ at: P2, _ time: Double, broken: Bool = false) {
        guard let i = down.firstIndex(where: { $0.id == id }) else { return }
        let finger = down.remove(at: i)
        if down.count > 1 { spread = apart }
        if !down.isEmpty {
            // The finger that stays goes on moving the city.
            if down.count == 1 && mode == .pinch { mode = .grab }
            return
        }
        let was = mode
        mode = .idle
        switch was {
        case .press: board.release()
        case .tap:
            let (x, y) = pixel(at)
            if !broken && board.takes(x, y) {
                board.press(x, y)
                onPress()
            }
            board.leave()
            board.release()
        case .grab, .pinch: visit.release()
        case .idle: break
        }
        guard was == .grab, !broken, finger.way <= 8 else { return tapped = nil }
        if let first = tapped, time - first.time < 0.35, simd_distance(first.at, at) < 24 {
            let p = spot(at)
            visit.approach(p.x, p.y)
            tapped = nil
        } else { tapped = (time, at) }
    }
}

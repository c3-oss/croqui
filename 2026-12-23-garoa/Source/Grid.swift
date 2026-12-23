import Foundation
import simd

/// Pixel grid fixed to the city. Moving the view slides it and zooming enlarges it.
struct Grid: Equatable {
    /// Art pixels per map unit, across the screen and along a street.
    static let ladder: [Float] = [0.25, 0.375, 0.5, 0.75, 1, 1.5, 2, 3, 4, 6, 8, 12, 16, 24]
    /// Largest stretch before the grid gives way to a finer or coarser one.
    static let reach: Float = 1.29
    /// The canvas moves over the city in blocks of this size, so even its widest blur stays in place.
    static let block = 64

    var step: Int

    var cell: Float { Float(0.5).squareRoot() / Grid.ladder[step] }

    /// Grid for a view whose short side measures `short` map units. A current grid stays while it still fits.
    init(short: Float, lines: Float, keeping current: Grid? = nil) {
        let ideal = lines * Float(0.5).squareRoot() / short
        let away = { (i: Int) in abs(logf(Grid.ladder[i] / ideal)) }
        let nearest = Grid.ladder.indices.min { away($0) < away($1) }!
        step = current.map { away($0.step) < logf(Grid.reach) ? $0.step : nearest } ?? nearest
    }

    /// Art pixels of a canvas that covers the view at any stretch, with a margin on every side.
    static func canvas(_ width: Int, _ height: Int, lines: Float) -> SIMD2<Int> {
        let short = Float(min(width, height))
        let side = { (n: Int) in Int((Float(n) / short * lines * reach / Float(block)).rounded(.up)) * block + block }
        return SIMD2(side(width), side(height))
    }

    /// Centre of the canvas in art pixels, on a multiple of the block.
    func anchor(_ camera: Camera) -> P2 {
        let n = Float(Grid.block)
        return (at(camera) / n).rounded(.toNearestOrAwayFromZero) * n
    }

    /// Centre of the view in art pixels.
    func at(_ camera: Camera) -> P2 {
        let center = P3(camera.x, 0, camera.z)
        return P2(simd_dot(center, camera.right), simd_dot(center, camera.up)) / cell
    }

    /// Point moved within the picture plane onto a whole art pixel.
    func snapped(_ p: P3, _ camera: Camera) -> P3 {
        let q = P2(simd_dot(p, camera.right), simd_dot(p, camera.up)) / cell
        let rest = (q.rounded(.toNearestOrAwayFromZero) - q) * cell
        return p + camera.right * rest.x + camera.up * rest.y
    }
}

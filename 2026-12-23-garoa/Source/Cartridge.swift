import Foundation
import simd

/// How the finished frame is shown.
struct Look: Equatable {
    /// Index of a pixel-art style. Without one the city is a smooth miniature.
    var style: Int? = 0
    var tube: Float = 0

    static let smooth = Look(style: nil)
}

/// Settings of a style, in the order the shader reads them.
struct Guise {
    var grade = P4(1, 0.3, 1.22, 0.045)  // exposure, contrast, saturation, dither
    var tint = P4(1, 1, 1, 0)  // multiplier, lift
    var ink = P4(0, 0, 0, 0.72)  // outline colour, strength
    var line = P4(0.3, 0, 0.85, 1)  // crease highlight, line art, occlusion, bounced light
    var shade = P4(0, 1, 1, 1)  // light steps, window light, bloom, halo
    var flame = P4(0, 0, 0, 0)  // torch colour, strength
    var ruin = P4(0, 0, 0, 0)  // share of holes in walls, size
    var water = P4.zero  // colour, strength
    var display = P4(0, 0, 0.1, 0)  // cell grid, scanlines, vignette, two-colour blocks
    var pattern = P4(8, 0, 0, 0)  // dither side, grain, wetness, hatching
}

/// One pixel-art style: canvas, colours, light, outlines and the city it builds.
struct Cartridge {
    var name, note: String
    /// Art pixels across the short side of the view.
    var lines: Float
    var colors: [P3]
    var guise = Guise()
    var kit: Kit.Type = Kit.self
    var weather: @Sendable (inout Atmosphere) -> Void = { _ in }

    static let all: [Cartridge] = [garoa, masmorra, parque, metropole, neon, ermo, hotel, espectro, portatil, nanquim]

    static func name(_ index: Int?) -> String { index.map { all[$0].name } ?? "maquete" }

    static func ramp(_ n: Int, _ l: (Float, Float), _ c: (Float, Float, Float), _ h: (Float, Float)) -> [P3] { Palette.ramp(n, l, c, h) }
    static func light(_ c: P3) -> Float { simd_dot(c, P3(0.21, 0.72, 0.07)) }

    private static let garoa = Cartridge(
        name: "garoa", note: "64 cores", lines: 432,
        colors: ramp(12, (0.13, 0.96), (0.035, 0.03, 0.012), (278, 235)) + ramp(9, (0.24, 0.95), (0.025, 0.035, 0.03), (40, 88))
            + ramp(8, (0.22, 0.78), (0.05, 0.12, 0.09), (28, 62)) + ramp(8, (0.21, 0.82), (0.035, 0.09, 0.09), (165, 122))
            + ramp(7, (0.20, 0.80), (0.06, 0.11, 0.06), (282, 228)) + ramp(8, (0.42, 0.97), (0.11, 0.16, 0.06), (45, 102))
            + ramp(4, (0.30, 0.66), (0.11, 0.20, 0.17), (22, 30))
            + [(0.34, 0.10, 310), (0.55, 0.19, 345), (0.75, 0.13, 5), (0.50, 0.17, 262), (0.62, 0.11, 200), (0.82, 0.10, 190), (0.86, 0.17, 95), (0.70, 0.13, 135)].map { Palette.rgb($0.0, $0.1, $0.2) },
        weather: { a in a.mist *= 0.55 })

}

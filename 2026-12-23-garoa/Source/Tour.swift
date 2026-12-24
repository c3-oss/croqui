import Foundation
import simd

/// Isometric view: ground target, visible height in map units and heading.
struct Camera: Equatable {
    var x, z, zoom: Float
    var yaw: Float = .pi / 4
    var pitch = Camera.isometric

    static let isometric = asinf(1 / Float(3).squareRoot())
    /// Draws every street as an even staircase, two pixels across for each one up.
    static let dimetric = Float.pi / 6

    var forward: P3 { P3(-cosf(yaw) * cosf(pitch), -sinf(pitch), -sinf(yaw) * cosf(pitch)) }
    var right: P3 { P3(sinf(yaw), 0, -cosf(yaw)) }
    var up: P3 { simd_cross(right, forward) }

    /// Half extents of the frame. Tall formats widen the view to keep the subject in it.
    func half(_ aspect: Float) -> P2 {
        let h = zoom / 2 * (aspect >= 1 ? 1 : mix(1.5, 1, aspect))
        return P2(h * aspect, h)
    }

    /// Smooth zoom-and-pan after van Wijk and Nuij.
    static func fly(_ a: Camera, _ b: Camera, _ t: Float) -> Camera {
        let rho: Float = 0.92
        let distance = hypotf(b.x - a.x, b.z - a.z)
        let yaw = mix(a.yaw, b.yaw, t)
        if distance < 0.5 { return Camera(x: mix(a.x, b.x, t), z: mix(a.z, b.z, t), zoom: a.zoom * powf(b.zoom / a.zoom, t), yaw: yaw) }
        let (w0, w1, u1, r2) = (a.zoom, b.zoom, distance, rho * rho)
        let b0 = (w1 * w1 - w0 * w0 + r2 * r2 * u1 * u1) / (2 * w0 * r2 * u1)
        let b1 = (w1 * w1 - w0 * w0 - r2 * r2 * u1 * u1) / (2 * w1 * r2 * u1)
        let r0 = -asinhf(b0)
        let r1 = -asinhf(b1)
        let s = t * (r1 - r0) / rho
        let u = w0 / r2 * (coshf(r0) * tanhf(rho * s + r0) - sinhf(r0))
        let k = clamp(u / u1)
        return Camera(x: mix(a.x, b.x, k), z: mix(a.z, b.z, k), zoom: w0 * coshf(r0) / coshf(rho * s + r0), yaw: yaw)
    }

    /// Straight pan that goes from one zoom to the other without backing away.
    static func pan(_ a: Camera, _ b: Camera, _ t: Float) -> Camera {
        Camera(x: mix(a.x, b.x, t), z: mix(a.z, b.z, t), zoom: a.zoom * powf(b.zoom / a.zoom, t), yaw: mix(a.yaw, b.yaw, t))
    }

    static func span(_ a: Camera, _ b: Camera) -> Float {
        let distance = hypotf(b.x - a.x, b.z - a.z)
        return abs(logf(b.zoom / a.zoom)) + distance / (0.5 * (a.zoom + b.zoom))
    }
}

struct Scene {
    /// Index of the city.
    var town = 0
    var camera: Camera
    var hour: Float
    var garoa: Float
    var tilt: Float
    var caption: Place?
    var opacity: Float = 0
    var title: Float = 0
}

/// One continuous shot through a full day in a city. The last frame meets the first.
struct Tour {
    private struct Leg {
        var camera: Camera
        var hour, garoa, hold: Float
        var drift: P3
        var place: Place?
        var arrive: Float = 0
        var leave: Float = 0
    }

    private let legs: [Leg]
    private let town: Int
    let duration: Float

    init(_ index: Int = 0) {
        let town = Town.all[index]
        self.town = index
        var legs = town.day.map { stop in
            var camera = Camera(x: 0, z: 0, zoom: 1)
            let place = stop.name.map(town.place)
            if let place { camera = place.camera }
            camera.zoom *= stop.zoom
            camera.x += stop.shift.x
            camera.z += stop.shift.y
            camera.yaw += stop.turn * .pi / 2
            return Leg(camera: camera, hour: stop.hour, garoa: stop.garoa, hold: stop.hold, drift: stop.drift, place: place)
        }

        var clock: Float = 0
        for i in legs.indices {
            legs[i].arrive = clock
            legs[i].leave = clock + legs[i].hold
            let next = legs[(i + 1) % legs.count]
            clock = legs[i].leave + min(8, max(3.6, 2.3 + Camera.span(legs[i].camera, next.camera) * 1.15))
        }
        self.legs = legs
        duration = clock
    }

    /// Start of each held view, useful for clips and stills.
    var cues: [(name: String, time: Float)] { legs.map { ($0.place?.name ?? "Vista geral", $0.arrive) } }

    private func held(_ i: Int, _ t: Float, _ steady: Bool) -> Camera {
        let s = legs[i]
        let dt = t - (s.arrive + s.leave) / 2
        var c = s.camera
        c.x += s.drift.x * dt
        c.z += s.drift.y * dt
        c.zoom = steady ? min(c.zoom, 120) : c.zoom * expf(s.drift.z * dt)
        return c
    }

    /// A steady tour stays closer, pans between stops and keeps zoom, clock and weather still at each one.
    func scene(at time: Float, steady: Bool = false) -> Scene {
        let t = wrap(time, duration)
        let i = legs.lastIndex { $0.arrive <= t } ?? 0
        let j = (i + 1) % legs.count
        let (a, b) = (legs[i], legs[j])
        let lap: Float = j == 0 ? duration : 0
        let span = b.arrive + lap - a.leave
        let k = smoother((t - a.leave) / span)
        let travel = steady ? Camera.pan : Camera.fly
        let camera = k <= 0 ? held(i, t, steady) : travel(held(i, t, steady), held(j, t - lap, steady), k)

        // The clock runs through holds as well, at an even pace per leg.
        let (m0, m1) = ((a.arrive + a.leave) / 2, (b.arrive + b.leave) / 2 + lap)
        let before = legs[(i + legs.count - 1) % legs.count]
        let hour: Float
        let garoa: Float
        if steady {
            hour = mix(a.hour, b.hour + (j == 0 ? 24 : 0), k)
            garoa = mix(a.garoa, b.garoa, k)
        } else if t >= m0 {
            let q = (t - m0) / (m1 - m0)
            hour = mix(a.hour, b.hour + (j == 0 ? 24 : 0), q)
            garoa = mix(a.garoa, b.garoa, smooth(0.25, 0.8, q))
        } else {
            let p = (before.arrive + before.leave) / 2 - (i == 0 ? duration : 0)
            let q = (t - p) / (m0 - p)
            hour = mix(before.hour - (i == 0 ? 24 : 0), a.hour, q)
            garoa = mix(before.garoa, a.garoa, smooth(0.25, 0.8, q))
        }
        let shown = smooth(a.arrive, a.arrive + 0.6, t) * (1 - smooth(a.leave - 0.3, a.leave + 0.3, t))
        return Scene(
            town: town, camera: camera, hour: wrap(hour, 24), garoa: garoa, tilt: 0.55, caption: a.place, opacity: a.place == nil ? 0 : shown,
            title: i == 0 ? smooth(0.8, 2.2, t) * (1 - smooth(5, 6.4, t)) : 0)
    }
}

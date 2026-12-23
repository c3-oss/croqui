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

struct Place {
    var name, note: String
    var x, z, zoom: Float

    static let all: [Place] = [
        Place(name: "MASP", note: "Lina Bo Bardi · 1968", x: 1, z: -12, zoom: 46),
        Place(name: "Avenida Paulista", note: "Conjunto Nacional · 1956", x: -46, z: 3, zoom: 66),
        Place(name: "Edifício Fiesp", note: "Rino Levi · 1979", x: 38, z: -18, zoom: 58),
        Place(name: "Torre da Gazeta", note: "Avenida Paulista", x: 77, z: -26, zoom: 78),
        Place(name: "Edifício Copan", note: "Oscar Niemeyer · 1966", x: -51, z: -82, zoom: 58),
        Place(name: "Edifício Itália", note: "Franz Heep · 1965", x: -53, z: -121, zoom: 66),
        Place(name: "Theatro Municipal", note: "Ramos de Azevedo · 1911", x: -6, z: -116, zoom: 46),
        Place(name: "Vale do Anhangabaú", note: "Viaduto do Chá · Santa Ifigênia", x: 23, z: -124, zoom: 62),
        Place(name: "Altino Arantes", note: "O antigo Banespão · 1947", x: 39, z: -138, zoom: 74),
        Place(name: "Catedral da Sé", note: "Marco zero da cidade", x: 82, z: -74, zoom: 58),
        Place(name: "Liberdade", note: "Rua Galvão Bueno", x: 113, z: -68, zoom: 40),
        Place(name: "Estação da Luz", note: "Inaugurada em 1901", x: -58, z: -174, zoom: 56),
        Place(name: "Mercadão", note: "Mercado Municipal · 1933", x: 89, z: -153, zoom: 48),
        Place(name: "Minhocão", note: "Elevado João Goulart · 1971", x: -112, z: -98, zoom: 54),
        Place(name: "Memorial da América Latina", note: "Oscar Niemeyer · 1989", x: -142, z: -123, zoom: 50),
        Place(name: "Sesc Pompeia", note: "Lina Bo Bardi · 1982", x: -189, z: -30, zoom: 60),
        Place(name: "Pacaembu", note: "Inaugurado em 1940", x: -135, z: -23, zoom: 50),
        Place(name: "Feira livre", note: "Vila Madalena", x: -139, z: 42, zoom: 28),
        Place(name: "Instituto Tomie Ohtake", note: "Ruy Ohtake · 2001", x: -133, z: 77, zoom: 56),
        Place(name: "Hotel Unique", note: "Ruy Ohtake · 2002", x: 46, z: 74, zoom: 42),
        Place(name: "Parque Ibirapuera", note: "Inaugurado em 1954", x: 124, z: 80, zoom: 92),
        Place(name: "Museu do Ipiranga", note: "Tommaso Bezzi · 1895", x: 158, z: -38, zoom: 58),
        Place(name: "Ponte Estaiada", note: "Octávio Frias de Oliveira · 2008", x: 112, z: 152, zoom: 82),
        Place(name: "Paraisópolis", note: "Zona sul", x: 184, z: 214, zoom: 58),
        Place(name: "Raia Olímpica", note: "Cidade Universitária", x: -140, z: 208, zoom: 64),
        Place(name: "Pico do Jaraguá", note: "1.135 metros", x: -256, z: -72, zoom: 90),
    ]

    static func named(_ name: String) -> Place { all.first { $0.name == name }! }

    var camera: Camera { Camera(x: x, z: z, zoom: zoom) }
}

struct Scene {
    var camera: Camera
    var hour: Float
    var garoa: Float
    var tilt: Float
    var caption: Place?
    var opacity: Float = 0
    var title: Float = 0
}

/// One continuous shot through a full day. The last frame meets the first.
struct Tour {
    private struct Stop {
        var camera: Camera
        var hour, garoa, hold: Float
        var drift: P3
        var place: Place?
        var arrive: Float = 0
        var leave: Float = 0
    }

    private let stops: [Stop]
    let duration: Float

    init() {
        var stops: [Stop] = []
        func stop(_ name: String, _ hour: Float, garoa: Float = 0, hold: Float = 5.6, zoom: Float = 1, drift: P3 = P3(0.5, 0, -0.05), turn: Float = 0, shift: P2 = .zero) {
            let place = Place.named(name)
            var camera = place.camera
            camera.zoom *= zoom
            camera.x += shift.x
            camera.z += shift.y
            camera.yaw += turn * .pi / 2
            stops.append(Stop(camera: camera, hour: hour, garoa: garoa, hold: hold, drift: drift, place: place))
        }
        func view(_ x: Float, _ z: Float, _ zoom: Float, _ hour: Float, garoa: Float = 0, hold: Float = 5, drift: P3 = P3(0, 0, 0), turn: Float = 0) {
            stops.append(Stop(camera: Camera(x: x, z: z, zoom: zoom, yaw: .pi / 4 + turn * .pi / 2), hour: hour, garoa: garoa, hold: hold, drift: drift, place: nil))
        }
        view(10, -40, 190, 5.55, garoa: 0.2, hold: 6.5, drift: P3(-0.9, -0.9, -0.012))
        stop("Estação da Luz", 6.5, garoa: 0.12, drift: P3(0.6, 0, -0.012))
        stop("Mercadão", 7.2, drift: P3(-0.4, 0.4, -0.012))
        stop("Altino Arantes", 7.8, drift: P3(0.3, 0.3, 0))
        stop("Vale do Anhangabaú", 8.3, drift: P3(0, 1.4, 0))
        stop("Catedral da Sé", 8.9, drift: P3(0, -0.5, -0.014))
        stop("Edifício Copan", 9.6, drift: P3(0.7, 0, -0.01))
        stop("Minhocão", 10.2, hold: 5, drift: P3(-2.6, 0, 0))
        stop("Sesc Pompeia", 10.9, drift: P3(0.4, 0.2, -0.012))
        stop("Pacaembu", 13.4, drift: P3(0.4, 0.4, -0.01))
        stop("Feira livre", 14.1, garoa: 0.1, hold: 4.6, drift: P3(0, 0.7, -0.01))
        stop("MASP", 14.9, garoa: 1, hold: 7, drift: P3(0.35, 0, -0.016))
        stop("Avenida Paulista", 15.6, garoa: 0.55, hold: 4.8, drift: P3(-1.4, 0, 0))
        stop("Parque Ibirapuera", 16.4, hold: 6.4, drift: P3(1, 0.2, -0.014))
        stop("Museu do Ipiranga", 17.1, hold: 5, drift: P3(0, 0.6, -0.008))
        stop("Paraisópolis", 17.7, hold: 5.4, drift: P3(-0.9, 0, 0))
        stop("Ponte Estaiada", 18.5, hold: 6.6, drift: P3(0.5, -0.2, -0.014))
        stop("Hotel Unique", 19.4, hold: 4.8, drift: P3(0.3, 0.1, -0.014))
        stop("Edifício Fiesp", 20.1, hold: 5.2, drift: P3(0.7, 0, 0.004))
        stop("MASP", 20.8, hold: 5.4, drift: P3(-0.4, 0, -0.012), turn: 0)
        stop("Liberdade", 21.7, garoa: 0.2, hold: 5.4, drift: P3(0, -0.8, -0.006))
        stop("Edifício Copan", 23.2, garoa: 0.85, hold: 6, drift: P3(0.6, 0, -0.01))
        view(30, -60, 150, 26.6, garoa: 0.5, hold: 4.5, drift: P3(-0.8, -0.6, 0.012))

        var clock: Float = 0
        for i in stops.indices {
            stops[i].arrive = clock
            stops[i].leave = clock + stops[i].hold
            let next = stops[(i + 1) % stops.count]
            clock = stops[i].leave + min(8, max(3.6, 2.3 + Camera.span(stops[i].camera, next.camera) * 1.15))
        }
        self.stops = stops
        duration = clock
    }

    /// Start of each held view, useful for clips and stills.
    var cues: [(name: String, time: Float)] { stops.map { ($0.place?.name ?? "Vista geral", $0.arrive) } }

    private func held(_ i: Int, _ t: Float, _ steady: Bool) -> Camera {
        let s = stops[i]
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
        let i = stops.lastIndex { $0.arrive <= t } ?? 0
        let j = (i + 1) % stops.count
        let (a, b) = (stops[i], stops[j])
        let lap: Float = j == 0 ? duration : 0
        let span = b.arrive + lap - a.leave
        let k = smoother((t - a.leave) / span)
        let travel = steady ? Camera.pan : Camera.fly
        let camera = k <= 0 ? held(i, t, steady) : travel(held(i, t, steady), held(j, t - lap, steady), k)

        // The clock runs through holds as well, at an even pace per leg.
        let (m0, m1) = ((a.arrive + a.leave) / 2, (b.arrive + b.leave) / 2 + lap)
        let before = stops[(i + stops.count - 1) % stops.count]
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
            camera: camera, hour: wrap(hour, 24), garoa: garoa, tilt: 0.55, caption: a.place, opacity: a.place == nil ? 0 : shown,
            title: i == 0 ? smooth(0.8, 2.2, t) * (1 - smooth(5, 6.4, t)) : 0)
    }
}

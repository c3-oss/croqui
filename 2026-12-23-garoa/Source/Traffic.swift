import Foundation
import simd

/// Vehicles on the shared streets. Lanes are simulated at a fixed step, everything else is a
/// function of time, so a render started at the same second repeats itself.
final class Traffic {
    static let colors: [Int] = [
        0xE9E9E6, 0xF4F4F1, 0xDADAD6, 0xB9BDBF, 0x9A9FA2, 0x2A2D30, 0x1C1E20, 0x3A3F44, 0x7E8488, 0xA3231D, 0x7E1B1B, 0x2C4A74, 0x4E3A2A,
    ]
    static let fleets: [Int] = [0xC8281E, 0x1F5FA8, 0x2E8B57, 0xE07B22, 0x6E4A9E, 0xD9B02E, 0x1C7F8E]

    private struct Car {
        var s: Float
        var v: Float
        var length: Float
        var wish: Float
        var prop: Prop
        var tint: P3
        var braking: Float = 0
    }

    private struct Lane {
        var alongX: Bool
        var offset, start, dir, length: Float
        var stops: [(Float, Float)]
        var cars: [Car]
    }

    private struct Rider {
        var route: Int
        var phase, speed: Float
        var prop: Prop
        var tint: P3
    }

    private var lanes: [Lane] = []
    private var riders: [Rider] = []
    private var routes: [(points: [P3], runs: [Float])] = []
    private let signals: [Instance]
    private var clock: Double = 0
    private static let step = 1.0 / 30

    var vehicleCount: Int { lanes.reduce(0) { $0 + $1.cars.count } + riders.count }

    init(_ city: City) {
        var random = Random(462)
        signals = city.props[.signal] ?? []

        for road in city.roads {
            var crossings: [(Float, Float)] = []
            for other in city.roads where other.alongX != road.alongX {
                if other.center > road.from && other.center < road.to && road.center > other.from - 2 && road.center < other.to + 2 { crossings.append((other.center, other.half)) }
            }
            let count = road.major ? max(1, Int((road.half - 0.8) / 1.12)) : 1
            for dir in [-1, 1] as [Float] {
                let side = road.alongX ? dir : -dir
                let start = dir > 0 ? road.from : road.to
                let length = road.to - road.from
                let stops = crossings.map { (dir * ($0.0 - start) - $0.1 - 1.45, $0.0 + road.center) }.filter { $0.0 > 1 }.sorted { $0.0 < $1.0 }
                func lane(_ offset: Float, _ cars: [Car]) {
                    lanes.append(Lane(alongX: road.alongX, offset: road.center + side * offset, start: start, dir: dir, length: length, stops: stops, cars: cars))
                }
                for k in 0..<count {
                    let offset = road.major ? (road.half >= 7 ? 0.8 : 0.3) + (Float(k) + 0.5) * 1.12 : 0.76
                    var cars: [Car] = []
                    var s = length - random.range(1, 6)
                    while s > 3 {
                        let bus = road.major && k == count - 1 && random.chance(0.17)
                        let prop: Prop = bus ? .bus : (random.chance(0.2) ? .van : .car)
                        var tint = hex(random.pick(Traffic.colors))
                        if bus { tint = hex(random.pick(Traffic.fleets)) } else if random.chance(0.09) { tint = P3(0.96, 0.96, 0.95) }
                        cars.append(Car(s: s, v: 0, length: bus ? 2.75 : 1.1, wish: random.range(3.2, 5) * (road.major ? 1 : 0.7), prop: prop, tint: tint))
                        s -= road.major ? random.range(3.4, 12) + (bus ? 2 : 0) : random.range(12, 40)
                    }
                    lane(offset, cars)
                }
                if road.major && count > 1 {
                    var cars: [Car] = []
                    var s = length - random.range(4, 20)
                    while s > 3 {
                        cars.append(Car(s: s, v: 0, length: 0.5, wish: random.range(5.4, 7.4), prop: .moto, tint: hex(random.pick([0xC8281E, 0x1C1E20, 0x1F5FA8, 0xE8B04A]))))
                        s -= random.range(9, 30)
                    }
                    lane((road.half >= 7 ? 0.8 : 0.3) + 1.12, cars)
                }
            }
        }

        for (i, route) in city.routes.enumerated() {
            var runs: [Float] = [0]
            for k in 1..<route.points.count { runs.append(runs[k - 1] + simd_distance(route.points[k - 1], route.points[k])) }
            routes.append((route.points, runs))
            let total = runs[runs.count - 1]
            let n = Int(total * route.traffic)
            for k in 0..<n {
                let bus = route.buses && random.chance(0.12)
                riders.append(Rider(route: i, phase: (Float(k) + random.range(0, 0.55)) / Float(n) * total, speed: 5.2, prop: bus ? .bus : .car, tint: hex(random.pick(bus ? Traffic.fleets : Traffic.colors))))
            }
        }
    }

    // MARK: Signals and lanes

    /// 0 red, 1 yellow, 2 green.
    private func signal(_ alongX: Bool, _ key: Float, _ t: Float) -> Int {
        var p = wrap(t / 26 + key * 0.0173, 1)
        if !alongX { p = wrap(p + 0.5, 1) }
        return p < 0.4 ? 2 : p < 0.45 ? 1 : 0
    }

    func advance(to time: Double) {
        if time < clock { clock = time }
        if time - clock > 2 { clock = time - 2 }
        while clock + Traffic.step <= time {
            clock += Traffic.step
            step(Float(Traffic.step), Float(clock.truncatingRemainder(dividingBy: 26 * 4000)))
        }
    }

    func warm(_ seconds: Double, before time: Double) {
        clock = time - seconds
        while clock + Traffic.step <= time {
            clock += Traffic.step
            step(Float(Traffic.step), Float(clock))
        }
    }

    private func step(_ dt: Float, _ t: Float) {
        for i in lanes.indices {
            let lane = lanes[i]
            if lane.cars.isEmpty { continue }
            let count = lane.cars.count
            lanes[i].cars.withUnsafeMutableBufferPointer { cars in
                for k in 0..<count {
                    var car = cars[k]
                    var gap: Float = 99
                    if k > 0 { gap = cars[k - 1].s - cars[k - 1].length - car.s } else if count > 1 { gap = cars[count - 1].s + lane.length - cars[count - 1].length - car.s }
                    for (at, key) in lane.stops where at > car.s - 0.15 {
                        if at - car.s > 14 { break }
                        if signal(lane.alongX, key, t) < 2 { gap = min(gap, at - car.s + 0.45) }
                        break
                    }
                    let target = min(car.wish, sqrtf(max(0, (gap - 0.5) * 5)))
                    let dv = min(max(target - car.v, -9 * dt), 2.6 * dt)
                    car.v = max(0, car.v + dv)
                    let pressed: Float = dv < -0.02 || car.v < 0.15 ? 1 : 0
                    car.braking += (pressed - car.braking) * min(1, dt * 9)
                    car.s += car.v * dt
                    cars[k] = car
                }
            }
            if lanes[i].cars[0].s > lane.length {
                var car = lanes[i].cars.removeFirst()
                car.s -= lane.length
                lanes[i].cars.append(car)
            }
        }
    }

    // MARK: Instances for one frame

    /// Hands over everything that moves. The beam of a vehicle follows it at once.
    func emit(_ time: Double, _ put: (Prop, Instance) -> Void, _ beam: (P3, Float, Float) -> Void) {
        let t = Float(time)
        for var s in signals {
            let state = signal(s.extra.x > 0.5, s.extra.y, t)
            s.tint = P4(state == 2 ? P3(0.1, 1, 0.45) : state == 1 ? P3(1, 0.75, 0.1) : P3(1, 0.12, 0.06), 1)
            put(.signal, s)
        }
        for lane in lanes {
            let yaw: Float = lane.alongX ? (lane.dir > 0 ? 0 : .pi) : (lane.dir > 0 ? -.pi / 2 : .pi / 2)
            for car in lane.cars {
                let s = car.s - car.length / 2
                let along = lane.start + lane.dir * s
                let fade = smooth(0, 1.6, min(s, lane.length - s))
                if fade < 0.02 { continue }
                let p = lane.alongX ? P3(along, 0.02, lane.offset) : P3(lane.offset, 0.02, along)
                put(car.prop, Instance(p.x, p.y, p.z, yaw: yaw, tint: car.tint, scale: fade, extra: P4(car.braking, car.wish * 100, 1, 0)))
                if fade > 0.9 { beam(p + P3(lane.alongX ? lane.dir : 0, 0.02, lane.alongX ? 0 : lane.dir) * (car.length / 2), yaw, car.prop == .moto ? 0.6 : 1) }
            }
        }
        for rider in riders {
            let route = routes[rider.route]
            let total = route.runs[route.runs.count - 1]
            let s = wrap(rider.phase + t * rider.speed, total)
            var k = 1
            while k < route.runs.count - 1 && route.runs[k] < s { k += 1 }
            let (a, c) = (route.points[k - 1], route.points[k])
            let p = mix(a, c, (s - route.runs[k - 1]) / max(1e-4, route.runs[k] - route.runs[k - 1]))
            let d = simd_normalize(c - a)
            let yaw = atan2f(-d.z, d.x)
            let fade = smooth(0, 1.6, min(s, total - s))
            put(rider.prop, Instance(p.x, p.y + 0.03, p.z, yaw: yaw, tint: rider.tint, scale: fade, extra: P4(0, rider.phase, 1, 0)))
            if fade > 0.9 { beam(p + d * 0.6 + P3(0, 0.05, 0), yaw, 1) }
        }
        trains(t, put, beam)
        let s = wrap(t + 34, 78) * 13.5 - 340
        if s < 340 { put(.plane, Instance(s, 60 - s * 0.028, 44 + s * 0.3, yaw: atan2f(-0.3, 1), scale: 1.15)) }
        for k in 0..<7 {
            let a = t * 0.24 + Float(k) * 1.31
            let r = 7 + Float(k % 3) * 2.6
            let c = k < 4 ? P3(30, 27, 172) : P3(-196, 24, -60)
            put(.vulture, Instance(c.x + cosf(a) * r, c.y + sinf(a * 0.7) * 1.5, c.z + sinf(a) * r, yaw: -a - .pi / 2, scale: 1.5))
        }
    }

    private func trains(_ t: Float, _ put: (Prop, Instance) -> Void, _ beam: (P3, Float, Float) -> Void) {
        let lines: [(Float, Float, Float, Float, Int, Int)] = [
            (156.4, 0.13, 1, 0, 8, 0xC8281E), (157.8, 0.13, -1, 31, 8, 0xC8281E), (-176.7, -2.14, 1, 12, 7, 0x1F5FA8), (-179.3, -2.14, -1, 40, 7, 0xC8281E),
        ]
        for (z, y, dir, phase, cars, color) in lines {
            let low: Float = y < 0 ? -196 : -250
            let span: Float = 290 - low + 60
            let head = wrap(t * 13 + phase * 7, span)
            for k in 0..<cars {
                let s = head - Float(k) * 4.9
                if s < 0 || s > 290 - low { continue }
                let x = dir > 0 ? low + s : 290 - s
                let fade = smooth(0, 3, min(s, 290 - low - s))
                put(.train, Instance(x, y, z, yaw: dir > 0 ? 0 : .pi, tint: hex(color), scale: max(0.02, fade)))
                if k == 0 { beam(P3(x + dir * 2.4, y + 0.1, z), dir > 0 ? 0 : .pi, 2) }
            }
        }
    }
}

/// People, helicopters and kites of one style's city, placed by the time alone.
final class Life {
    static let clothes: [Int] = [0xD84B3C, 0x2F5E9E, 0xF1EDE4, 0x2B2E33, 0xE8B04A, 0x4E8F5E, 0x7B4B94, 0xD9D3C6, 0xC96A8A, 0x55646E, 0x8E3B2E, 0x3C8E96]

    private struct Walker {
        var points: [P3]
        var speed, phase, total: Float
        var tint: P3
        var umbrella: Bool
        var shade: P3
    }

    private var walkers: [Walker] = []
    private var pads: [(P3, P3, P3, Float)] = []
    private let kites: [Instance]

    var count: Int { walkers.count }

    init(_ city: City) {
        var random = Random(463)
        kites = city.props[.kite] ?? []

        func walker(_ points: [P3], _ speed: Float) {
            var total: Float = 0
            for k in points.indices { total += simd_distance(points[k], points[(k + 1) % points.count]) }
            let shade = random.chance(0.6) ? hex(0x22252A) : hex(random.pick(Life.clothes))
            walkers.append(Walker(points: points, speed: speed, phase: random.range(0, 400), total: max(total, 0.01), tint: hex(random.pick(Life.clothes)), umbrella: random.chance(0.62), shade: shade))
        }
        for (a, c) in city.walks {
            let paulista = abs(a.z) < 9 && abs(c.z) < 9 && a.x != c.x
            let length = simd_distance(a, c)
            for _ in 0..<max(1, Int(length * (paulista ? 0.8 : 0.1))) {
                let side = simd_normalize(P3(-(c - a).z, 0, (c - a).x)) * random.range(-0.45, 0.45)
                let (s, t) = (random.unit(), random.unit())
                walker([mix(a, c, s) + side, mix(a, c, t) + side], random.range(0.22, 0.42))
            }
        }
        for plaza in city.plazas {
            let r = plaza.area
            for _ in 0..<plaza.people {
                func spot() -> P3 { P3(random.range(r.x0, r.x1), plaza.y, random.range(r.z0, r.z1)) }
                if plaza.still || random.chance(0.3) {
                    let p = spot()
                    walker([p, p + P3(random.range(-0.3, 0.3), 0, random.range(-0.3, 0.3))], 0.02)
                } else {
                    walker((0..<random.int(2, 4)).map { _ in spot() }, random.range(0.18, 0.4))
                }
            }
        }

        let helipads = city.helipads.filter { abs($0.x) < 230 && $0.z < 230 && $0.z > -200 }
        if helipads.count > 4 {
            for _ in 0..<5 { pads.append((random.pick(helipads), random.pick(helipads), hex(random.pick([0xF1EFE8, 0x1F3F6E, 0xB3231D, 0x2B2E33])), random.range(0, 40))) }
        }
    }

    func emit(_ time: Double, garoa: Float, crowd: Bool, _ put: (Prop, Instance) -> Void) {
        let t = Float(time)
        air(t, put)
        if crowd { people(t, garoa, put) }
        for var kite in kites {
            let p = kite.extra.x
            kite.place += P4(sinf(t * 0.5 + p) * 1.6, sinf(t * 0.9 + p * 2) * 0.8, cosf(t * 0.4 + p) * 1.6, 0)
            kite.place.w = 0.6 + sinf(t * 1.2 + p) * 0.6
            put(.kite, kite)
        }
    }

    private func air(_ t: Float, _ put: (Prop, Instance) -> Void) {
        for (a, c, tint, phase) in pads {
            let cycle = wrap(t + phase, 64)
            let out = cycle < 32
            let (from, to) = out ? (a, c) : (c, a)
            let k = wrap(cycle, 32) / 32
            let travel = smoother((k - 0.2) / 0.62)
            let lift = smooth(0.08, 0.3, k) * (1 - smooth(0.74, 0.94, k))
            let roof = max(from.y, to.y) + 9
            var p = mix(from, to, travel)
            p.y = mix(p.y, roof, lift)
            let d = to - from
            put(.helicopter, Instance(p.x, p.y, p.z, yaw: atan2f(-d.z, d.x), tint: tint, scale: 1.25))
            put(.rotor, Instance(p.x, p.y, p.z, yaw: t * 21, scale: 1.25))
        }
    }

    private func people(_ t: Float, _ garoa: Float, _ put: (Prop, Instance) -> Void) {
        for w in walkers {
            var s = wrap(w.phase + t * w.speed, w.total)
            var k = 0
            while k < w.points.count - 1 {
                let run = simd_distance(w.points[k], w.points[k + 1])
                if s <= run { break }
                s -= run
                k += 1
            }
            let (a, c) = (w.points[k], w.points[(k + 1) % w.points.count])
            let d = c - a
            let p = a + d * (s / max(1e-4, simd_length(d)))
            let bob = w.speed > 0.1 ? abs(sinf(t * 7 + w.phase)) * 0.018 : 0
            let yaw = atan2f(-d.z, d.x)
            put(.person, Instance(p.x, p.y + bob, p.z, yaw: yaw, tint: w.tint, scale: 1.12, extra: P4(0, w.phase, w.speed > 0.1 ? 1 : 0, 0)))
            let open = smooth(0.25, 0.5, garoa + (w.umbrella ? 0 : -1))
            if open > 0.05 { put(.umbrella, Instance(p.x, p.y + bob, p.z, yaw: yaw, tint: w.shade, scale: 1.12 * open)) }
        }
    }
}

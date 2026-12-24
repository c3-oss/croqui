import Foundation
import simd

private extension P3 { var finite: Bool { x.isFinite && y.isFinite && z.isFinite } }

/// The plans, the tours, the traffic and what every style builds.
func checkCities() throws {
    // MARK: Plan

    let city = City()
    expect(Town.all.count == 5 && Set(Town.all.map(\.name)).count == 5, "there are five cities: \(Town.all.map(\.name).joined(separator: ", "))")
    nonisolated(unsafe) var trouble = [[String]](repeating: [], count: Town.all.count)
    nonisolated(unsafe) var sizes = [Int](repeating: 0, count: Town.all.count)
    DispatchQueue.concurrentPerform(iterations: Town.all.count) { n in
        let town = Town.all[n]
        let (city, twin) = (City(Kit(), town), City(Kit(), town))
        var found: [String] = []
        func claim(_ pass: Bool, _ problem: String) { if !pass { found.append(problem) } }
        let parcels = town.landmarks
        for i in parcels.indices { for j in parcels.indices where j > i && parcels[i].hits(parcels[j]) { found.append("parcels \(i) and \(j) meet") } }
        claim(city.b.vertices.allSatisfy { $0.x.isFinite && $0.y.isFinite && $0.z.isFinite && $0.y < 120 }, "a corner is out of place")
        claim(city.b.indices.allSatisfy { Int($0) < city.b.vertices.count } && city.b.indices.count % 3 == 0, "a triangle points nowhere")
        claim(zip(city.b.vertices, twin.b.vertices).allSatisfy { $0.x == $1.x && $0.y == $1.y && $0.z == $1.z } && city.b.vertices.count == twin.b.vertices.count, "the plan changes between runs")
        claim(town.avenues.contains { $0.alongX && $0.center == 0 && $0.half == 7 }, "the main avenue is missing")
        claim(Set(town.places.map(\.name)).count == town.places.count && town.places.count > 14, "places are few or share a name")
        claim(town.places.allSatisfy { town.reach.contains($0.x, $0.z) && !$0.note.isEmpty }, "a place is out of reach or has no note")
        claim(town.day.allSatisfy { stop in stop.name.map { name in town.places.contains { $0.name == name } } ?? true }, "the tour stops at a place that does not exist")
        claim(town.thermals.isEmpty || town.thermals.count == 2, "vultures need two thermals")
        claim(Town.find(town.name) == n && Town.find(town.name.uppercased()) == n && Town.find("\(n + 1)") == n, "its name does not find it")
        (trouble[n], sizes[n]) = (found, city.b.indices.count / 3)
    }
    for (n, town) in Town.all.enumerated() { expect(trouble[n].isEmpty, "\(town.name) has a sound plan with \(town.landmarks.count) parcels, \(town.places.count) places and \(sizes[n] / 1000) thousand triangles \(trouble[n].joined(separator: "; "))") }

    // MARK: Tour

    func jump(_ a: Scene, _ b: Scene) -> Float {
        let (p, q) = (a.camera, b.camera)
        return hypotf(p.x - q.x, p.z - q.z) / min(p.zoom, q.zoom) + abs(logf(p.zoom / q.zoom)) + abs(p.yaw - q.yaw)
    }
    for (n, town) in Town.all.enumerated() {
        let tour = Tour(n)
        let cues = tour.cues.map(\.time)
        expect(zip(cues, cues.dropFirst()).allSatisfy { $1 - $0 > 7 }, "\(town.name): \(cues.count) stops over \(Int(tour.duration)) s follow in order")
        let samples = (0...Int(tour.duration * 60)).map { tour.scene(at: Float($0) / 60) }
        let pairs = Array(zip(samples, samples.dropFirst()))
        let fastest = pairs.map { jump($0, $1) }.max()!
        expect(fastest < 0.025, String(format: "the camera moves at most %.1f%% of the view per frame", fastest * 100))
        expect(pairs.allSatisfy { let d = wrap($1.hour - $0.hour + 12, 24) - 12; return d > -0.001 && d < 0.03 }, "the clock only runs forward")
        expect(pairs.allSatisfy { abs($0.garoa - $1.garoa) < 0.02 && abs($0.opacity - $1.opacity) < 0.08 }, "weather and captions change gradually")
        expect(jump(tour.scene(at: 0), tour.scene(at: tour.duration - 0.001)) < 0.01, "the last frame meets the first")
        let steady = (0...Int(tour.duration * 60)).map { tour.scene(at: Float($0) / 60, steady: true) }
        expect(zip(steady, steady.dropFirst()).allSatisfy { jump($0, $1) < 0.025 }, "the steady camera moves without jumps")
        expect(zip(steady, steady.dropFirst()).allSatisfy { let d = wrap($1.hour - $0.hour + 12, 24) - 12; return d > -0.001 && d < 0.05 }, "the steady clock only runs forward")
        let holds = tour.cues.map { (tour.scene(at: $0.time + 0.1, steady: true), tour.scene(at: $0.time + 4, steady: true)) }
        expect(holds.allSatisfy { $0.0.camera.zoom == $0.1.camera.zoom && $0.0.hour == $0.1.hour && $0.0.garoa == $0.1.garoa }, "zoom, clock and weather rest at every steady stop")
    }

    // MARK: Traffic

    func census(_ traffic: Traffic, _ life: Life) -> [P4] {
        var found: [P4] = []
        traffic.emit(90, { _, i in found.append(i.place) }, { _, _, _ in })
        life.emit(90, garoa: 1, crowd: true) { _, i in found.append(i.place) }
        return found
    }
    nonisolated(unsafe) var fleets = [Traffic?](repeating: nil, count: Town.all.count)
    let guarded = NSLock()
    for (n, town) in Town.all.enumerated() {
        let city = n == 0 ? city : City(Bare(), town)
        let (one, two) = (Traffic(city), Traffic(city))
        one.warm(20, before: 90)
        two.warm(20, before: 90)
        let crowd = census(one, Life(city))
        expect(crowd.allSatisfy { $0.x.isFinite && $0.y.isFinite && $0.z.isFinite && $0.w.isFinite }, "\(town.name): \(one.vehicleCount) vehicles and \(Life(city).count) people have a place")
        expect(crowd == census(two, Life(city)), "traffic is reproducible")
        fleets[n] = one
    }

    // MARK: Cities

    /// What one style builds, reduced to what the checks compare.
    struct Survey {
        var problems: [String] = []
        var corners: Set<SIMD3<Int32>> = []
        var models: [Prop: [P3]] = [:]
        var pictures: [[P3]] = []
        var triangles = 0
        var moving = 0
    }

    /// Landmarks and ground alone, which most styles share.
    final class Plot: Kit {
        override func block(_ r: Rect, _ zone: District, _ far: Bool) {}
        override func street(_ road: Road, _ crossings: [(Float, Float)]) {}
    }

    /// Corners above the ground, in steps of a twentieth of a unit.
    func corners(_ mesh: Builder) -> Set<SIMD3<Int32>> {
        Set(mesh.vertices.filter { $0.y > 0.6 }.map { SIMD3(Int32(($0.x * 20).rounded()), Int32(($0.y * 20).rounded()), Int32(($0.z * 20).rounded())) })
    }

    func survey(_ town: Int, _ style: Int, _ landmarks: Set<SIMD3<Int32>>) -> Survey {
        var s = Survey()
        let (kit, twin) = (Cartridge.all[style].kit.init(), Cartridge.all[style].kit.init())
        let (city, again) = (City(kit, Town.all[town]), City(twin, Town.all[town]))
        let layers = kit.tiles.count
        func claim(_ pass: Bool, _ problem: String) { if !pass { s.problems.append(problem) } }
        func layered(_ mesh: Builder) -> Bool {
            mesh.vertices.allSatisfy { v in
                let look = Style(rawValue: UInt8(v.meta & 255))!
                return !(look.painted || look == .sprite) || Int(v.meta >> 8 & 255) < layers
            }
        }
        claim(city.b.vertices.allSatisfy { P3($0.x, $0.y, $0.z).finite && $0.y > -20 && $0.y < 120 }, "a corner is out of place")
        claim(city.b.indices.count % 3 == 0 && city.b.indices.allSatisfy { Int($0) < city.b.vertices.count }, "a triangle points nowhere")
        claim(zip(city.b.vertices, again.b.vertices).allSatisfy { $0.x == $1.x && $0.y == $1.y && $0.z == $1.z && $0.color == $1.color } && city.b.vertices.count == again.b.vertices.count, "the plan changes between runs")
        claim(layered(city.b), "a wall shows a picture that does not exist")
        claim(kit.covers.values.allSatisfy { $0.layer < layers }, "a cover shows a picture that does not exist")
        claim(kit.tiles.allSatisfy { Tile.side % $0.n == 0 && $0.color.count == $0.n * $0.n }, "a picture has an odd size")

        var sizes: [Prop: Int] = [:]
        for prop in Prop.common + Prop.shared + kit.extras {
            let mesh = World.model(prop, kit)
            sizes[prop] = mesh.indices.count / 3
            claim(prop.index < Prop.limit && layered(mesh) && mesh.vertices.allSatisfy { P3($0.x, $0.y, $0.z).finite }, "model \(prop.index) is broken")
            s.models[prop] = mesh.vertices.map { P3($0.x, $0.y, $0.z) }
            for v in mesh.vertices where UInt8(v.meta & 255) == Style.sprite.rawValue { s.models[prop]! += kit.tiles[Int(v.meta >> 8 & 255)].color }
        }
        for (prop, list) in city.props {
            claim(s.models[prop] != nil, "model \(prop.index) is planted but not declared")
            claim(list.allSatisfy { P3($0.place.x, $0.place.y, $0.place.z).finite && $0.tint.w > 0 }, "model \(prop.index) is planted nowhere")
            s.triangles += list.count * (sizes[prop] ?? 0)
        }
        s.triangles += city.b.indices.count / 3

        let life = Life(city)
        for t in [0, 37.5, 90, 1000] as [Float] {
            var count = 0
            func put(_ prop: Prop, _ i: Instance) {
                count += 1
                claim(s.models[prop] != nil && P3(i.place.x, i.place.y, i.place.z).finite && i.place.w.isFinite && i.tint.w.isFinite, "model \(prop.index) moves out of the world")
            }
            func show(_ prop: Prop, _ i: Instance) { if let (prop, i) = kit.cast(prop, i, t) { put(prop, i) } }
            kit.emit(t, put)
            life.emit(Double(t), garoa: 1, crowd: true, show)
            fleets[town]!.emit(Double(t), show) { _, _, _ in }
            s.moving = max(s.moving, count)
        }
        s.corners = corners(city.b).subtracting(landmarks)
        s.pictures = kit.tiles.map(\.color)
        s.problems = Array(Set(s.problems))
        return s
    }

    for (n, town) in Town.all.enumerated() {
        let landmarks = corners(City(Plot(), town).b)
        nonisolated(unsafe) var surveys = [Survey](repeating: Survey(), count: Cartridge.all.count)
        DispatchQueue.concurrentPerform(iterations: Cartridge.all.count) { i in
            let found = survey(n, i, landmarks)
            guarded.withLock { surveys[i] = found }
        }
        for (i, s) in surveys.enumerated() {
            let name = Cartridge.all[i].name
            expect(s.problems.isEmpty, "\(name) builds a sound \(town.name) of \(s.triangles / 1000) thousand triangles and \(s.pictures.count) pictures \(s.problems.joined(separator: "; "))")
            expect(s.moving < Renderer.movingLimit, "\(name) moves \(s.moving) things at once")
            let others = surveys.indices.filter { $0 != i }
            let shared = others.map { Double(s.corners.intersection(surveys[$0].corners).count) / Double(s.corners.count) }.max()!
            expect(shared < 0.1, String(format: "%@ shares at most %.1f%% of the corners of its blocks with another style", name, shared * 100))
            guard n == 0 else { continue }
            let own: [Prop] = [.roundTree, .lamp, .car, .bus, .train, .person]
            let copied = own.filter { prop in s.models[prop]!.count > 0 && others.contains { surveys[$0].models[prop]! == s.models[prop]! } }
            expect(copied.isEmpty, "\(name) has its own trees, lamps, cars, buses, trains and people \(copied.map(\.index))")
            expect(i == 0 || s.pictures.count > 8 && !others.contains { j in s.pictures.contains { surveys[j].pictures.contains($0) } }, "\(name) paints its own pictures")
        }
    }
}

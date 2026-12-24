import AppKit
import AVFoundation
import Foundation
import Metal
import simd

func expect(_ pass: Bool, _ claim: String) {
    print((pass ? "ok    " : "FALHA ") + claim)
    if !pass { exit(1) }
}

let gpu = MTLCreateSystemDefaultDevice()!
let resources = URL(fileURLWithPath: CommandLine.arguments[1])

// MARK: Plan

let city = City()
let parcels = City.landmarks
let clashes = parcels.indices.flatMap { i in parcels.indices.filter { $0 > i && parcels[i].hits(parcels[$0]) }.map { (i, $0) } }
expect(clashes.isEmpty, "\(parcels.count) landmark parcels stay apart \(clashes)")
expect(city.b.vertices.allSatisfy { $0.x.isFinite && $0.y.isFinite && $0.z.isFinite && $0.y < 120 }, "\(city.b.vertices.count) vertices are finite")
expect(city.b.indices.allSatisfy { Int($0) < city.b.vertices.count } && city.b.indices.count % 3 == 0, "\(city.b.indices.count / 3) triangles are indexed")
expect(City().b.vertices.count == city.b.vertices.count, "the plan is reproducible")
expect(Set(Place.all.map(\.name)).count == Place.all.count, "\(Place.all.count) places have their own name")

// MARK: Tour

let tour = Tour()
let cues = tour.cues.map(\.time)
expect(zip(cues, cues.dropFirst()).allSatisfy { $1 - $0 > 7 }, "\(cues.count) stops over \(Int(tour.duration)) s follow in order")

func jump(_ a: Scene, _ b: Scene) -> Float {
    let (p, q) = (a.camera, b.camera)
    return hypotf(p.x - q.x, p.z - q.z) / min(p.zoom, q.zoom) + abs(logf(p.zoom / q.zoom)) + abs(p.yaw - q.yaw)
}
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

// MARK: Traffic

func census(_ traffic: Traffic, _ life: Life) -> [P4] {
    var found: [P4] = []
    traffic.emit(90, { _, i in found.append(i.place) }, { _, _, _ in })
    life.emit(90, garoa: 1, crowd: true) { _, i in found.append(i.place) }
    return found
}
let (one, two) = (Traffic(city), Traffic(city))
one.warm(20, before: 90)
two.warm(20, before: 90)
let crowd = census(one, Life(city))
expect(crowd.allSatisfy { $0.x.isFinite && $0.y.isFinite && $0.z.isFinite && $0.w.isFinite }, "\(one.vehicleCount) vehicles and \(Life(city).count) people have a place")
expect(crowd == census(two, Life(city)), "traffic is reproducible")

// MARK: Cities

extension P3 { var finite: Bool { x.isFinite && y.isFinite && z.isFinite } }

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
final class Bare: Kit {
    override func block(_ r: Rect, _ zone: District, _ far: Bool) {}
    override func street(_ road: Road, _ crossings: [(Float, Float)]) {}
}

/// Corners above the ground, in steps of a twentieth of a unit.
func corners(_ mesh: Builder) -> Set<SIMD3<Int32>> {
    Set(mesh.vertices.filter { $0.y > 0.6 }.map { SIMD3(Int32(($0.x * 20).rounded()), Int32(($0.y * 20).rounded()), Int32(($0.z * 20).rounded())) })
}
let landmarks = corners(City(Bare()).b)

func survey(_ style: Int) -> Survey {
    var s = Survey()
    let (kit, twin) = (Cartridge.all[style].kit.init(), Cartridge.all[style].kit.init())
    let (city, again) = (City(kit), City(twin))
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
    for prop in Prop.common + kit.extras {
        let mesh = kit.mesh(prop)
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
        traffic.emit(Double(t), show) { _, _, _ in }
        s.moving = max(s.moving, count)
    }
    s.corners = corners(city.b).subtracting(landmarks)
    s.pictures = kit.tiles.map(\.color)
    s.problems = Array(Set(s.problems))
    return s
}

let traffic = one
nonisolated(unsafe) var surveys = [Survey](repeating: Survey(), count: Cartridge.all.count)
let guarded = NSLock()
DispatchQueue.concurrentPerform(iterations: Cartridge.all.count) { i in
    let found = survey(i)
    guarded.withLock { surveys[i] = found }
}
for (i, s) in surveys.enumerated() {
    let name = Cartridge.all[i].name
    expect(s.problems.isEmpty, "\(name) builds a sound city of \(s.triangles / 1000) thousand triangles and \(s.pictures.count) pictures \(s.problems.joined(separator: "; "))")
    expect(s.moving < Renderer.movingLimit, "\(name) moves \(s.moving) things at once")
    let others = surveys.indices.filter { $0 != i }
    let shared = others.map { Double(s.corners.intersection(surveys[$0].corners).count) / Double(s.corners.count) }.max()!
    expect(shared < 0.1, String(format: "%@ shares at most %.1f%% of the corners of its blocks with another style", name, shared * 100))
    let own: [Prop] = [.roundTree, .lamp, .car, .bus, .train, .person]
    let copied = own.filter { prop in s.models[prop]!.count > 0 && others.contains { surveys[$0].models[prop]! == s.models[prop]! } }
    expect(copied.isEmpty, "\(name) has its own trees, lamps, cars, buses, trains and people \(copied.map(\.index))")
    expect(i == 0 || s.pictures.count > 8 && !others.contains { j in s.pictures.contains { surveys[j].pictures.contains($0) } }, "\(name) paints its own pictures")
}

// MARK: Frames

func shoot(_ renderer: Renderer, _ scene: Scene, _ w: Int = 640, _ h: Int = 360, look: Look = .smooth, captions: Bool = true, time: Double = 60, quiet: Bool = false) -> [UInt8] {
    let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
    spec.usage = [.renderTarget, .shaderRead]
    spec.storageMode = .shared
    let target = gpu.makeTexture(descriptor: spec)!
    renderer.traffic.warm(10, before: 60)
    let command = renderer.draw(scene, time: time, captions: captions, look: look, into: [target])
    command.commit()
    command.waitUntilCompleted()
    if !quiet || command.status != .completed { expect(command.status == .completed, "frame at \(w)x\(h), \(String(format: "%.1f", scene.hour)) h, garoa \(scene.garoa), \(Cartridge.name(look.style))") }
    var bytes = [UInt8](repeating: 0, count: w * h * 4)
    target.getBytes(&bytes, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
    return bytes
}
func light(_ bytes: [UInt8]) -> (mean: Double, spread: Double) {
    let green = stride(from: 1, to: bytes.count, by: 4).map { Double(bytes[$0]) }
    let mean = green.reduce(0, +) / Double(green.count)
    return (mean, (green.reduce(0) { $0 + ($1 - mean) * ($1 - mean) } / Double(green.count)).squareRoot())
}

let renderer = try Renderer(gpu, resources)
let masp = Place.named("MASP").camera
let day = shoot(renderer, Scene(camera: masp, hour: 13, garoa: 0, tilt: 0))
let rain = shoot(renderer, Scene(camera: masp, hour: 13, garoa: 1, tilt: 0))
let night = shoot(renderer, Scene(camera: masp, hour: 22, garoa: 0, tilt: 0))
let tall = shoot(renderer, tour.scene(at: 3), 360, 640)
for (name, frame) in [("day", day), ("garoa", rain), ("night", night), ("vertical title", tall)] {
    let l = light(frame)
    expect(l.spread > 12 && l.mean > 8 && l.mean < 225, String(format: "%@ has detail, mean %.0f and spread %.0f", name, l.mean, l.spread))
}
expect(light(night).mean < light(day).mean * 0.7, "night is darker than day")
expect(light(rain).spread < light(day).spread, "garoa softens contrast")
let again = shoot(try Renderer(gpu, resources), Scene(camera: masp, hour: 13, garoa: 0, tilt: 0))
let drift = zip(day, again).map { abs(Int($0) - Int($1)) }.max()!
expect(drift <= 2, "two renderers draw the same frame, largest difference \(drift)")

// MARK: Styles

expect(Cartridge.all.count == 10 && Set(Cartridge.all.map(\.name)).count == 10, "there are ten styles: \(Cartridge.all.map(\.name).joined(separator: ", "))")
let lines = Place.all.flatMap { [$0.name, $0.note] }
expect(lines.flatMap(Pixel.missing).isEmpty, "the pixel letters spell all \(lines.count) sign lines")

for cartridge in Cartridge.all {
    var grid: Grid?
    var changes = 0
    let fits = stride(from: Float(14), through: 300, by: 0.5).allSatisfy { short in
        let next = Grid(short: short, lines: cartridge.lines, keeping: grid)
        if grid != nil && next != grid { changes += 1 }
        grid = next
        let across = short / next.cell / cartridge.lines
        return across < Grid.reach + 0.01 && across > 1 / Grid.reach - 0.01
    }
    expect(fits && changes < 10, "\(cartridge.name) keeps about \(Int(cartridge.lines)) art pixels across at every zoom, on \(changes + 1) grids")
}

let (w, h) = (1280, 720)
let portraits = Cartridge.all.indices.map { shoot(renderer, Scene(camera: masp, hour: 13, garoa: 0, tilt: 0), w, h, look: Look(style: $0), captions: false) }
for (i, picture) in portraits.enumerated() {
    let l = light(picture)
    expect(l.spread > 12 && l.mean > 8 && l.mean < 225, String(format: "%@ has detail, mean %.0f and spread %.0f", Cartridge.all[i].name, l.mean, l.spread))
    let near = portraits.indices.filter { $0 != i }.map { j in
        var sum = 0
        for k in stride(from: 0, to: picture.count, by: 7) { sum += abs(Int(picture[k]) - Int(portraits[j][k])) }
        return Double(sum) / Double(picture.count / 7)
    }.min()!
    expect(near > 8, String(format: "%@ differs from every other style by %.0f or more", Cartridge.all[i].name, near))
}

/// Middle of a view on the drawing plane and the size of one pixel there.
func plane(_ camera: Camera) -> (P2, Float) {
    var camera = camera
    camera.pitch = Camera.dimetric
    let center = P3(camera.x, 0, camera.z)
    return (P2(simd_dot(center, camera.right), simd_dot(center, camera.up)), 2 * camera.half(Float(w) / Float(h)).y / Float(h))
}

/// Mean colour of the streets and of the pavements beside them. Buildings hide as much of one as of the other.
func paving(_ style: Int, _ hour: Float) -> Float {
    var camera = Camera(x: 14, z: -14, zoom: 84)
    let picture = shoot(renderer, Scene(camera: camera, hour: hour, garoa: 0, tilt: 0), w, h, look: Look(style: style), captions: false)
    camera.pitch = Camera.dimetric
    let ((middle, unit), city) = (plane(camera), City(Cartridge.all[style].kit.init()))
    func mean(_ places: [P2]) -> P3 {
        var (sum, count) = (P3.zero, Float(0))
        for p in places {
            let at = (P2(simd_dot(P3(p.x, 0, p.y), camera.right), simd_dot(P3(p.x, 0, p.y), camera.up)) - middle) / unit
            let (x, y) = (Int(at.x) + w / 2, h / 2 - Int(at.y))
            guard x > 4 && y > 4 && x < w - 4 && y < h - 4 else { continue }
            for j in -4...4 { for i in -4...4 { let k = ((y + j) * w + x + i) * 4; sum += P3(Float(picture[k]), Float(picture[k + 1]), Float(picture[k + 2])) } }
            count += 81
        }
        return sum / count
    }
    var (streets, walks) = ([P2](), [P2]())
    for road in city.roads {
        for a in stride(from: road.from, to: road.to, by: 1.5) {
            for side in [-1, 1] as [Float] {
                for (offset, street) in [(road.half * 0.5, true), (road.half + 0.6, false)] {
                    let p = road.alongX ? P2(a, road.center + side * offset) : P2(road.center + side * offset, a)
                    let paved = city.blocks.contains { $0.contains(p.x, p.y) }
                    if street && !paved { streets.append(p) } else if !street && paved { walks.append(p) }
                }
            }
        }
    }
    return simd_distance(mean(streets), mean(walks))
}
for (style, hour, least) in [(4, 21, 9.5), (9, 9, 25), (9, 21, 25)] as [(Int, Float, Float)] {
    let apart = paving(style, hour)
    expect(apart > least, String(format: "%@ at %.0f h tells streets from pavements by %.0f levels", Cartridge.all[style].name, hour, apart))
}

/// Share of the picture that is redrawn, and not only moved, between two views.
func redrawn(_ from: Camera, _ to: Camera, _ hour: Float, _ style: Int) -> Double {
    let (a, b) = (shoot(renderer, Scene(camera: from, hour: hour, garoa: 0, tilt: 0), w, h, look: Look(style: style), captions: false),
                  shoot(renderer, Scene(camera: to, hour: hour, garoa: 0, tilt: 0), w, h, look: Look(style: style), captions: false))
    let ((oa, ua), (ob, ub)) = (plane(from), plane(to))
    var (changed, total) = (0, 0)
    for y in stride(from: 80, to: h - 80, by: 2) {
        for x in stride(from: 80, to: w - 80, by: 2) {
            let q = (P2(Float(x) + 0.5 - Float(w) / 2, Float(h) / 2 - Float(y) - 0.5) * ub + ob - oa) / ua
            let (qx, qy) = (Int(q.x + Float(w) / 2), Int(Float(h) / 2 - q.y))
            // The seam between two art pixels blends them, so a value may fall anywhere between its neighbours.
            let fits = (0..<3).allSatisfy { c in
                var (low, high) = (255, 0)
                for dy in -1...1 {
                    for dx in -1...1 {
                        let v = Int(a[((qy + dy) * w + qx + dx) * 4 + c])
                        (low, high) = (min(low, v), max(high, v))
                    }
                }
                let v = Int(b[(y * w + x) * 4 + c])
                return v > low - 20 && v < high + 20
            }
            total += 1
            if !fits { changed += 1 }
        }
    }
    return Double(changed) / Double(total)
}
for (style, hour) in Cartridge.all.indices.map({ ($0, 13) }) + [(0, 21), (1, 21), (4, 21)] as [(Int, Float)] {
    // Both views have to fall on one grid: between two of them the drawing dissolves.
    func cell(_ zoom: Float) -> Float { Grid(short: zoom, lines: Cartridge.all[style].lines, keeping: nil).cell }
    var from = masp
    while cell(from.zoom) != cell(from.zoom * 0.97) { from.zoom *= 1.03 }
    var moved = from
    (moved.x, moved.z) = (from.x + 0.37, from.z - 0.83)
    var closer = moved
    closer.zoom *= 0.97
    let (slid, zoomed) = (redrawn(from, moved, hour, style), redrawn(from, closer, hour, style))
    expect(slid < 0.015 && zoomed < 0.015, String(format: "%@ at %.0f h is redrawn by %.1f%% when it slides and %.1f%% when it zooms from %.0f units", Cartridge.all[style].name, hour, slid * 100, zoomed * 100, from.zoom))
}

/// Share of the picture that a zoom across three grids leaves different from the same view drawn afresh.
func dissolved(_ style: Int) -> Int {
    let look = Look(style: style)
    var view = Scene(camera: masp, hour: 13, garoa: 0, tilt: 0)
    var grid = Grid(short: masp.zoom, lines: Cartridge.all[style].lines)
    var (frame, changes, clock) = ([UInt8](), 0, 60.0)
    func step() {
        clock += 1.0 / 60
        frame = shoot(renderer, view, 320, 180, look: look, captions: false, time: clock, quiet: true)
    }
    while changes < 3 {
        view.camera.zoom *= 1.05
        let next = Grid(short: view.camera.zoom, lines: Cartridge.all[style].lines, keeping: grid)
        if next != grid { (grid, changes) = (next, changes + 1) }
        step()
    }
    for _ in 0..<16 { step() }
    let fresh = shoot(try! Renderer(gpu, resources), view, 320, 180, look: look, captions: false, time: clock, quiet: true)
    return zip(frame, fresh).filter { abs(Int($0) - Int($1)) > 24 }.count * 100 / frame.count
}
for style in [0, 6] {
    let left = dissolved(style)
    expect(left < 4, "\(Cartridge.all[style].name) leaves nothing of the older grids behind after a zoom, \(left)% differs")
}

// MARK: Live views

/// Percentage of the picture that the savings of a live view leave different, after a slide and a zoom.
func spared(_ style: Int) -> Double {
    let (live, whole) = (try! Renderer(gpu, resources), try! Renderer(gpu, resources))
    live.thrifty = true
    var (view, clock, frames) = (Scene(camera: masp, hour: 21, garoa: 0.5, tilt: 0), 60.0, [[UInt8]]())
    for _ in 0..<24 {
        clock += 1.0 / 60
        view.camera.x += 0.2
        view.camera.zoom *= 0.998
        frames = [live, whole].map { shoot($0, view, 360, 640, look: Look(style: style), captions: false, time: clock, quiet: true) }
    }
    return Double(stride(from: 0, to: frames[0].count, by: 4).filter { i in (0..<3).contains { abs(Int(frames[0][i + $0]) - Int(frames[1][i + $0])) > 24 } }.count) * 400 / Double(frames[0].count)
}
for style in [0, 2, 4] {
    let changed = spared(style)
    expect(changed < 1, String(format: "%@ looks the same live, %.2f%% differs", Cartridge.all[style].name, changed))
}

// MARK: Loop

let paulista = Scene(camera: Place.all.first { $0.name == "Edifício Fiesp" }!.camera, hour: 21, garoa: 0, tilt: 0)
let turns = [0, 0.5, 1].map { shoot(renderer, paulista, look: Look(), captions: false, time: 60 + $0 * Double(tour.duration)) }
/// Mean difference between the first picture and another one.
func drifted(_ k: Int) -> Double {
    var sum = 0
    for i in turns[0].indices { sum += abs(Int(turns[0][i]) - Int(turns[k][i])) }
    return Double(sum) / Double(turns[0].count)
}
let (half, full) = (drifted(1), drifted(2))
expect(full < half * 0.35, String(format: "the LED façade, windows and mist close with the tour, %.2f after a lap and %.2f after half", full, half))

// MARK: Pace

/// Width of a view of a thousand pixels after a minute of pictures, each as long as its width asks for.
func paced(_ seconds: (Float) -> Double) -> Int {
    var (pace, now, width) = (Pace(), 0.0, 1000)
    while now < 60 {
        now += seconds(Float(width) / 1000)
        if pace.count(now) { width = pace.size(1000, 1000, smooth: true).width }
    }
    return width
}
let paces = [paced { _ in 1 / 60 }, paced { _ in 1 / 30 }, paced { max(1 / 60, Double($0 * $0) / 40) }]
expect(paces[0] == 1000 && paces[1] == 1000 && paces[2] < 900, "the miniature shrinks when that makes it faster and keeps its size on a slow screen, \(paces)")
let palm = Pace.phone.size(1170, 2532, smooth: true)
expect(palm.width * palm.height <= 2_010_000 && Pace.phone.size(1170, 2532, smooth: false) == (1170, 2532), "a phone draws the miniature with \(palm.width)x\(palm.height) pixels")

// MARK: Controls

let windows = [(840, 1280), (1400, 840), (2580, 1452), (3024, 1964), (1440, 2560)]
var looks: [String: [CGImage]] = [:]
for (style, cartridge) in Cartridge.all.enumerated() {
    for (w, h) in windows {
        let unit = Hud.unit(w, h)
        let (width, height) = (w / unit, h / unit)
        var status = Status(style: style, camera: masp, aspect: Float(w) / Float(h), recording: 83, note: "com som")
        let play = Hud.panels(status, width: width, height: height)
        status.menu = Menu(paused: true, style: style, music: 3, ambience: 8)
        let open = Hud.panels(status, width: width, height: height)
        for (name, panels) in [("controls", play), ("menu", open)] {
            let boxes = panels.map(\.box)
            let inside = boxes.allSatisfy { $0.x >= 0 && $0.y >= 0 && $0.x + $0.w <= width && $0.y + $0.h <= height }
            let apart = boxes.indices.allSatisfy { i in boxes.indices.allSatisfy { j in
                let (a, b) = (boxes[i], boxes[j])
                return i >= j || a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y
            } }
            if !inside || !apart { expect(false, "\(cartridge.name): the \(name) fit \(w) × \(h), \(panels.map { ($0.name, $0.box) })") }
        }
        let commands = play.flatMap(\.areas).map(\.command), lines = open.flatMap(\.areas).map(\.command)
        let whole = Control.all.compactMap(\.command).allSatisfy(commands.contains) && Cartridge.all.indices.allSatisfy { commands.contains(.style($0)) }
        let rows = status.menu!.items.indices.allSatisfy { lines.contains(.press($0)) } && [3, 4, 5].allSatisfy { lines.contains(.change($0, 1)) && lines.contains(.change($0, -1)) }
        if !whole || !rows { expect(false, "\(cartridge.name): every control and line takes clicks at \(w) × \(h)") }
        let map = play.first { $0.name == "map" }!.box
        status.menu = nil
        let spot = Hud.spot(map.x + map.w / 2, map.y + map.h / 3, status, width: width, height: height)
        if spot.map({ abs($0.x) > 280 || abs($0.z) > 280 }) ?? true { expect(false, "\(cartridge.name): the small map leads into the city") }
        if w == 2580 { looks[cartridge.name] = [play.first { $0.name == "bar" }!.image, open.first { $0.name == "menu" }!.image] }
    }
}
expect(looks.count == 10, "controls and menu of the ten styles fit \(windows.count) windows without covering each other, and all take clicks")

/// Share of different pixels between two images, from their top left corner.
func apart(_ a: CGImage, _ b: CGImage) -> Double {
    func bytes(_ image: CGImage) -> [UInt8] {
        var out = [UInt8](repeating: 0, count: 128 * 24 * 4)
        let context = CGContext(data: &out, width: 128, height: 24, bitsPerComponent: 8, bytesPerRow: 512, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        context.draw(image, in: CGRect(x: 0, y: 24 - image.height, width: image.width, height: image.height))
        return out
    }
    let (p, q) = (bytes(a), bytes(b))
    return Double(stride(from: 0, to: p.count, by: 4).filter { k in (0..<3).contains { abs(Int(p[k + $0]) - Int(q[k + $0])) > 24 } }.count) / Double(p.count / 4)
}
let nearest = looks.keys.map { name in looks.keys.filter { $0 != name }.map { apart(looks[name]![0], looks[$0]![0]) }.min()! }.min()!
expect(nearest > 0.3, String(format: "the controls of any two styles differ in %.0f%% of their pixels or more", nearest * 100))
expect(Place.all.allSatisfy { place in Cartridge.all.indices.allSatisfy { Hud.sign(place.name, place.note, style: $0).width < 330 } }, "the signs of every style fit a vertical frame")

// Fingers over an upright phone, whose controls start below the camera.
do {
    let visit = Visit(touring: false, look: Look(tube: 1), sound: nil)
    let board = Board(visit), fingers = Fingers(visit, board)
    visit.size = P2(390, 844)
    (fingers.corner, fingers.scale) = (P2(0, 47), 4.0 / 3)
    board.fit(1170, 2532 - 141 - 102, unit: 4)
    var clock = 0.0
    func pass(_ seconds: Double) {
        for _ in 0..<Int(seconds * 60) { _ = visit.advance(1.0 / 60) }
        clock += seconds
        _ = board.refresh(clock)
    }
    func spot(_ find: (Command) -> Bool) -> P2 {
        let box = board.panels.flatMap(\.areas).first { find($0.command) }!.box
        return fingers.corner + P2(Float(box.x) + Float(box.w) / 2, Float(box.y) + Float(box.h) / 2) * fingers.scale
    }
    func tap(_ p: P2) {
        fingers.began(1, p)
        fingers.ended(1, p, clock)
        pass(0.1)
    }
    let middle = P2(195, 422)
    pass(0.1)
    fingers.began(1, spot { $0 == .press(0) })
    fingers.moved(1, P2(5, 60))
    fingers.ended(1, P2(5, 60), clock)
    expect(visit.lobby != nil, "a finger that slides off a line of the menu leaves it alone")
    tap(spot { $0 == .press(0) })
    expect(visit.lobby == nil, "a tap on a line of the menu presses it")
    pass(4)
    let start = visit.status.camera
    fingers.began(1, middle)
    for i in 1...10 { fingers.moved(1, middle + P2(Float(i) * 8, 0)) }
    pass(1)
    fingers.ended(1, middle + P2(80, 0), clock)
    pass(1)
    let moved = visit.status.camera
    let shift = P2(moved.x - start.x, moved.z - start.z), wide = 2 * start.half(390.0 / 844).x
    expect(abs(simd_length(shift) / (wide * 80 / 390) - 1) < 0.03, "the city follows a finger point by point")
    fingers.began(1, middle - P2(40, 0))
    fingers.began(2, middle + P2(40, 0))
    for i in 1...10 {
        fingers.moved(1, middle - P2(40 + Float(i) * 4, 0))
        fingers.moved(2, middle + P2(40 + Float(i) * 4, 0))
    }
    fingers.began(3, middle + P2(0, 200))
    fingers.ended(3, middle + P2(0, 200), clock)
    fingers.ended(2, middle + P2(80, 0), clock)
    fingers.ended(1, middle - P2(80, 0), clock)
    pass(2)
    expect(abs(visit.status.camera.zoom / moved.zoom - 0.5) < 0.01, "two fingers twice as far apart show the city twice as large")
    let near = visit.status.camera.zoom
    tap(middle)
    pass(1)
    expect(abs(visit.status.camera.zoom / near - 1) < 0.01, "one tap on the city leaves the view alone")
    tap(middle)
    tap(middle)
    pass(2)
    expect(abs(visit.status.camera.zoom / near - 0.6) < 0.01, "two taps come closer")
    tap(spot { $0 == .style(4) })
    expect(visit.look.style == 4 && board.hovered == nil, "a tap on a slot changes the style")
    let slot = spot { $0 == .style(6) }
    fingers.began(1, slot)
    fingers.ended(1, slot, clock, broken: true)
    expect(visit.look.style == 4, "a touch the system takes away presses nothing")
    let map = board.panels.first { $0.name == "map" }!.box
    tap(fingers.corner + P2(Float(map.x + map.w / 2), Float(map.y + map.h / 3)) * fingers.scale)
    pass(2)
    let there = Hud.spot(map.x + map.w / 2, map.y + map.h / 3, visit.status, width: 292, height: 572)!
    expect(hypotf(visit.status.camera.x - there.x, visit.status.camera.z - there.z) < 12, "a tap on the small map flies there")
}

let stage = try Stage(gpu, resources, NSRect(x: 0, y: 0, width: 960, height: 540), touring: false, look: Look(tube: 1), sound: nil)
var kept: [String: Any] = [:]
stage.keep = { kept[$0] = $1 }
func line(_ item: Menu.Item) -> Int { stage.lobby!.items.firstIndex(of: item)! }
expect(stage.lobby?.items.first == .explore, "the piece opens on its menu")
stage.perform(.change(line(.style), 1))
stage.perform(.change(line(.style), 1))
stage.perform(.change(line(.style), -1))
expect(stage.look.style == 1 && kept["style"] as? Int == 2, "the menu changes the style and remembers it")
stage.perform(.change(line(.music), -Menu.steps * 2))
expect(stage.lobby?.music == 0 && kept["music"] as? Float == 0, "volumes stop at their ends")
stage.perform(.menu)
expect(stage.lobby != nil, "the opening menu stays until something is chosen")
stage.perform(.press(line(.tour)))
expect(stage.lobby == nil && stage.touring, "the menu starts the passeio")
stage.perform(.menu)
expect(stage.lobby?.items.first == .resume, "Esc brings the menu back")
stage.perform(.press(line(.resume)))
expect(stage.lobby == nil && stage.touring, "the passeio goes on from the menu")
stage.perform(.lens)
expect(!stage.status.tube && kept["tube"] as? Bool == false, "T switches the tube off, also for the next visit")
stage.perform(.lens)
expect(stage.status.tube && kept["tube"] as? Bool == true, "T brings the tube back")
stage.perform(.menu)
stage.perform(.press(line(.explore)))
expect(stage.lobby == nil && !stage.touring, "exploring takes the camera from the passeio")
for control in Control.all { if let command = control.command, command != .record, command != .full { stage.perform(command) } }
expect(stage.lobby != nil && stage.bare, "every control answers without a window")

// A window that is never shown carries real clicks to the controls.
let desk = Desk(stage)
let window = NSWindow(contentRect: stage.frame, styleMask: [.titled], backing: .buffered, defer: true)
window.contentView = desk
desk.layoutSubtreeIfNeeded()
func click(_ find: (Command) -> Bool) -> Bool {
    let scale = window.backingScaleFactor
    let (w, h) = (Int(desk.bounds.width * scale), Int(desk.bounds.height * scale))
    let unit = Hud.unit(w, h)
    desk.needsLayout = true
    desk.layoutSubtreeIfNeeded()
    guard let box = Hud.panels(stage.status, width: w / unit, height: h / unit).flatMap(\.areas).first(where: { find($0.command) })?.box else { return false }
    let x = (CGFloat(box.x) + CGFloat(box.w) / 2) * CGFloat(unit) / scale, y = desk.bounds.height - (CGFloat(box.y) + CGFloat(box.h) / 2) * CGFloat(unit) / scale
    let event = NSEvent.mouseEvent(with: .leftMouseDown, location: NSPoint(x: x, y: y), modifierFlags: [], timestamp: 0, windowNumber: window.windowNumber, context: nil, eventNumber: 0, clickCount: 1, pressure: 1)!
    guard let view = window.contentView!.superview!.hitTest(event.locationInWindow) else { return false }
    view.mouseDown(with: event)
    return view === desk
}
let music = stage.lobby!.music
expect(click { $0 == .change(line(.music), 1) } && stage.lobby?.music == music + 1, "a click on an arrow of the menu turns the music up")
expect(click { $0 == .press(line(.explore)) } && stage.lobby == nil, "a click on a line of the menu leaves it")
if stage.bare { stage.perform(.hide) }
expect(click { $0 == .style(4) } && stage.look.style == 4, "a click on a map changes the style")
expect(click { $0 == .tour } && stage.touring, "a click on a key does what the key does")
expect(window.contentView!.superview!.hitTest(NSPoint(x: 480, y: 270)) === stage, "the rest of the window belongs to the city")

// MARK: Sound

let loops = resources.appendingPathComponent("Sound")
func plain(_ name: String) -> String { name.folding(options: .diacriticInsensitive, locale: nil) }
expect(zip(Score.all, Cartridge.all).allSatisfy { $0.name == plain($1.name) } && Score.all.count == Cartridge.all.count, "every style has its own sound")

func read(_ name: String) -> Tape {
    let file = try! AVAudioFile(forReading: loops.appendingPathComponent(name + ".m4a"))
    let buffer = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(file.length))!
    try! file.read(into: buffer)
    var tape = Tape(0)
    tape.left = Array(UnsafeBufferPointer(start: buffer.floatChannelData![0], count: Int(buffer.frameLength)))
    tape.right = Array(UnsafeBufferPointer(start: buffer.floatChannelData![1], count: Int(buffer.frameLength)))
    return tape
}
struct Heard {
    var seconds = 0.0, loudness = 0.0, peak: Float = 0, seam: Float = 0, finite = false
    var bands: [Double] = []
}
let names = Score.loops.map(\.name)
nonisolated(unsafe) var heard: [String: Heard] = [:]
let ears = NSLock()
DispatchQueue.concurrentPerform(iterations: names.count) { i in
    let tape = read(names[i])
    var h = Heard(seconds: Double(tape.count) / rate, loudness: tape.loudness, peak: tape.peak, finite: tape.left.allSatisfy(\.isFinite) && tape.right.allSatisfy(\.isFinite))
    // The step from the last sample to the first, against the largest steps around it.
    let edge = Array(tape.left.suffix(4800) + tape.left.prefix(4800))
    let steps = zip(edge, edge.dropFirst()).map { abs($0 - $1) }
    h.seam = steps[4799] / max(1e-5, (steps[..<4799] + steps[4800...]).max()!)
    h.bands = [63, 125, 250, 500, 1000, 2000, 4000, 8000].map { f in 10 * log10(tape.left.filtered(.band, f, 1.4).reduce(1e-9) { $0 + Double($1 * $1) }) }
    let mean = h.bands.reduce(0, +) / 8
    h.bands = h.bands.map { $0 - mean }
    ears.withLock { heard[names[i]] = h }
}
let rough = heard.max { $0.value.seam < $1.value.seam }!
expect(heard.values.allSatisfy { $0.finite && $0.peak < 1 && $0.seam <= 1 }, String(format: "%d loops close without a click, peaks up to %.2f, roughest seam %.2f in %@", heard.count, heard.values.map(\.peak).max()!, rough.value.seam, rough.key))
expect(Score.all.allSatisfy { heard[$0.name]!.loudness > -22 && heard[$0.name]!.loudness < -17 && heard[$0.name]!.seconds > 80 }, "ten songs of 80 seconds or more at an even loudness")
expect(names.filter { $0.contains("-") }.allSatisfy { heard[$0]!.loudness < heard[String($0.split(separator: "-")[0])]!.loudness - 1 || $0 == "rain-chip" }, "the places stay below their music")
func far(_ a: String, _ b: String) -> Double { zip(heard[a]!.bands, heard[b]!.bands).map { abs($0 - $1) }.reduce(0, +) / 8 }
let gaps = Score.all.map { a in Score.all.filter { $0.name != a.name }.map { far(a.name + "-day", $0.name + "-day") }.min()! }
expect(gaps.min()! > 0.5, String(format: "the places of any two styles differ by %.1f dB per band or more", gaps.min()!))

// The one-bit song is drawn straight into its wave and leaves no notes to compare.
nonisolated(unsafe) var scores: [String: (bpm: Double, motifs: Set<[Int]>)] = [:]
DispatchQueue.concurrentPerform(iterations: Score.all.count) { i in
    let song = Score.all[i].song()
    let notes = song.notes.map { ($0.note, $0.beats) }
    let motifs = Set((0..<max(0, notes.count - 5)).map { k in (1..<6).flatMap { [Int(notes[k + $0].0 - notes[k].0), Int(notes[k + $0].1 * 8)] } })
    ears.withLock { scores[Score.all[i].name] = (song.bpm, motifs) }
}
let shared = scores.map { a in scores.filter { $0.key != a.key }.map { Double(a.value.motifs.intersection($0.value.motifs).count) / Double(max(1, a.value.motifs.count)) }.max()! }.max()!
expect(Set(scores.values.map(\.bpm)).count == 10 && shared < 0.1, String(format: "ten tempos, and two songs share at most %.0f%% of their phrases", shared * 100))

let sound = try Sound(loops, offline: true)
sound.play(0)
var played = Wave()
let noon = Scene(camera: Camera(x: 0, z: 0, zoom: 50), hour: 13, garoa: 1, tilt: 0)
for _ in 0..<(60 * 22) {
    sound.follow(noon, 1 / 60)
    let piece = try sound.render(800)
    played += UnsafeBufferPointer(start: piece.floatChannelData![0], count: 800)
}
let (tune, yard, wet) = (read("garoa"), read("garoa-day"), read("rain"))
var (wrong, right) = (0.0, 0.0)
for i in Int(rate * 19)..<Int(rate * 22) {
    let whole = 0.75 * 0.75 * 1.5 * (tune.left[i] + 1.1 * (yard.left[i] + wet.left[i % wet.count]))
    wrong += pow(Double(played[i] - whole), 2)
    right += pow(Double(whole), 2)
}
expect(wrong < right * 1e-6, "music, place and rain play together and the rain loops without a gap")
sound.on = false
for _ in 0..<90 { sound.follow(noon, 1 / 60); _ = try sound.render(800) }
let hush = try sound.render(800)
expect((0..<800).allSatisfy { abs(hush.floatChannelData![0][$0]) < 1e-4 }, "the sound switches off")
expect(Score.all.allSatisfy { $0.answers.allSatisfy { $0.allSatisfy(\.isFinite) && $0.count < Int(rate * 2) } }, "every style has its own ticks")

// MARK: Teaser

let teaser = Teaser()
let takes = zip(teaser.shots, teaser.shots.dropFirst())
expect(teaser.shots.first!.start == teaser.parts.city && takes.allSatisfy { abs($1.start - $0.end) < 1e-6 || abs($0.end - teaser.parts.desk) < 1e-6 && abs($1.start - teaser.parts.farewell) < 1e-6 } && teaser.shots.last!.end == Teaser.duration, "the teaser goes from cut to cut without a gap")
expect(teaser.shots.filter(\.opens).map(\.style) == Array(1...9) && takes.allSatisfy { !$1.opens || $0.to == $1.from }, "nine styles open over the view of the one before")
expect(Score.all.indices.allSatisfy { scores[Score.all[$0].name]!.bpm == Teaser.tempo[$0] }, "the teaser knows the tempo of every song")
let late = teaser.shots.map { shot -> Double in
    let cue = teaser.cues.last { $0.start <= shot.start + 1e-6 }!
    let beats = (shot.start - cue.start) * Teaser.tempo[cue.style] / 60
    return abs(beats - beats.rounded())
}.max()!
expect(late < 1e-6, "every cut falls on a beat")
let visited = Set(teaser.shots.compactMap { $0.sign?.name })
expect(visited.count >= 20, "\(visited.count) landmarks in the teaser")
let spans = Cartridge.all.indices.map { style in teaser.shots.filter { $0.style == style }.map(\.from.zoom) }.map { $0.max()! / $0.min()! }
expect(spans.allSatisfy { $0 > 2.5 }, String(format: "every style is seen from near and from far, at least %.1f to one", spans.min()!))
let torn = teaser.shots.filter { shot in
    let lines = Cartridge.all[shot.style].lines
    var grid: Grid?
    let steps = stride(from: shot.start, to: shot.end, by: 0.1).map { t -> Int in
        grid = Grid(short: shot.camera(t).zoom, lines: lines, keeping: grid)
        return grid!.step
    }
    return Set(steps).count > 1
}
expect(torn.isEmpty, "each shot of the teaser keeps its pixels" + torn.map { ", but not at \(Int($0.start)) s" }.joined())
let areas = (0..<10).map { i in
    let (a, b) = (Teaser.edge(i, 16 / 9), Teaser.edge(i + 1, 16 / 9))
    return (0..<90).reduce(0) { sum, y in sum + (0..<160).filter { x in let d = (Float(x) + 0.5 + (Float(y) + 0.5) * Projector.slant) / (160 + 90 * Projector.slant); return d >= a && d < b }.count }
}
expect(areas.allSatisfy { abs($0 - 1440) < 60 }, "the ten slices have the same area")

let projector = try Projector(Renderer(gpu, resources, slots: 24))
func projected(_ t: Double, only layer: Int? = nil) -> [UInt8] {
    let (w, h) = (640, 360)
    let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
    (spec.usage, spec.storageMode) = ([.renderTarget, .shaderRead], .shared)
    let target = gpu.makeTexture(descriptor: spec)!
    var picture = teaser.picture(at: t, width: w, height: h)
    if let layer {
        picture.layers = [picture.layers[layer]]
        picture.layers[0].span = P4(0, 1, 0, 1)
    }
    for command in projector.draw(picture, time: 60 + t, tube: 0, into: target) {
        command.waitUntilCompleted()
        if command.status != .completed { expect(false, "frame of the teaser at \(t) s") }
    }
    var bytes = [UInt8](repeating: 0, count: w * h * 4)
    target.getBytes(&bytes, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
    return bytes
}
expect(light(projected(0)).mean < 1 && light(projected(Teaser.duration - 0.1)).mean < 1, "the teaser starts and ends in the dark")
let seconds = [3, 12, 16, 40, 100, teaser.parts.desk + 3, teaser.parts.menu + 1, teaser.parts.poster + 6, teaser.parts.last + 6]
expect(seconds.allSatisfy { light(projected($0)).spread > 12 }, "words, city, controls, menu and poster have detail")
// Halfway through a passage each side of the screen belongs to a style.
let passage = teaser.shots.first { $0.opens }!.start
let midway = projected(passage)
for (side, column, layer) in [("left", 20, 1), ("right", 619, 0)] {
    let whole = projected(passage, only: layer)
    var gap = 0
    for y in 0..<360 {
        let i = (y * 640 + column) * 4 + 1
        gap += abs(Int(midway[i]) - Int(whole[i]))
    }
    expect(gap < 360 * 2, "a style sweeps over the other, \(side) side \(gap / 360) levels from its own picture")
}

let score = try teaser.soundtrack(loops)
expect(score.count == Int(Teaser.duration * rate) && (score.left + score.right).allSatisfy(\.isFinite), "the soundtrack lasts as long as the picture")
expect(abs(score.loudness + 14) < 0.5 && score.peak < 0.9, String(format: "the soundtrack has %.1f LUFS and peaks at %.2f", score.loudness, score.peak))
expect(abs(score.left[0]) < 1e-4 && abs(score.left.last!) < 1e-4, "and begins and ends in silence")
let parts = teaser.cues.filter { $0.end - $0.start > 5 }.map { cue -> Double in
    var part = Tape(cue.end - cue.start)
    let first = Int(cue.start * rate)
    (part.left, part.right) = (Array(score.left[first..<first + part.count]), Array(score.right[first..<first + part.count]))
    return part.loudness
}
expect(parts.max()! - parts.min()! < 3, String(format: "its songs lie between %.1f and %.1f LUFS", parts.min()!, parts.max()!))

// MARK: Movie

let folder = FileManager.default.temporaryDirectory.appendingPathComponent("garoa-check-\(ProcessInfo.processInfo.processIdentifier)")
try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
let clip = folder.appendingPathComponent("clip.mp4")
let band = try Sound(loops, offline: true)
band.play(6)
let movie = try Movie(clip, gpu, width: 640, height: 360, fps: 30, live: false, sound: true)
movie.dub(band, frames: 30, fps: 30) { (tour.scene(at: 60 + $0, steady: true), 1) }
for k in 0..<30 {
    let (buffer, keep, texture) = movie.frame()!
    let command = renderer.draw(tour.scene(at: 60 + Float(k) / 30, steady: true), time: 60 + Double(k) / 30, captions: true, into: [texture])
    command.commit()
    await command.completed()
    try withExtendedLifetime(keep) { try movie.append(buffer, at: CMTime(value: CMTimeValue(k), timescale: 30), wait: true) }
}
try movie.finish()
let asset = AVURLAsset(url: clip)
let track = try await asset.loadTracks(withMediaType: .video)[0]
let (size, length) = (try await track.load(.naturalSize), try await asset.load(.duration).seconds)
expect(size == CGSize(width: 640, height: 360) && abs(length - 1) < 0.05, String(format: "movie is %.0fx%.0f and lasts %.2f s", size.width, size.height, length))
let voice = try await asset.loadTracks(withMediaType: .audio)[0].load(.timeRange)
expect(abs(voice.start.seconds) < 0.03 && abs(voice.duration.seconds - 1) < 0.08, String(format: "its sound starts with the picture and lasts %.2f s", voice.duration.seconds))

// Long enough for the writer to make picture and sound wait for each other.
let reel = folder.appendingPathComponent("reel.mp4")
let long = try Movie(reel, gpu, width: 320, height: 180, fps: 30, live: false, sound: true)
long.dub(band, frames: 600, fps: 30) { (tour.scene(at: $0, steady: true), 1) }
for k in 0..<600 {
    let (buffer, keep, _) = long.frame()!
    try withExtendedLifetime(keep) { try long.append(buffer, at: CMTime(value: CMTimeValue(k), timescale: 30), wait: true) }
}
try long.finish()
let tracks = try await AVURLAsset(url: reel).load(.tracks)
var lengths: [Double] = []
for track in tracks { lengths.append(try await track.load(.timeRange).duration.seconds) }
expect(lengths.count == 2 && lengths.allSatisfy { abs($0 - 20) < 0.1 }, "picture and sound of a longer movie end together")
try FileManager.default.removeItem(at: reel)
expect(try FileManager.default.contentsOfDirectory(atPath: folder.path) == ["clip.mp4"], "the movie is the only file written")
try FileManager.default.removeItem(at: folder)
print("tudo certo")

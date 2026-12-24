import Foundation
import Metal
import simd

/// Pictures of the ten styles.
func checkPictures() throws {
    // MARK: Frames

    let renderer = try Renderer(gpu, resources)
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
    let lines = Town.all.flatMap { town in [town.name, town.note] + town.places.flatMap { [$0.name, $0.note] } }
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

    // Every city in every style, at the place where a visit begins.
    for (n, town) in Town.all.enumerated() {
        let renderer = try Renderer(gpu, resources)
        let views = Cartridge.all.indices.map { shoot(renderer, Scene(town: n, camera: town.places[0].camera, hour: 13, garoa: 0, tilt: 0), 640, 360, look: Look(style: $0), captions: false, quiet: true) }
        let plain = zip(views, Cartridge.all).filter { view, _ in let l = light(view); return l.spread < 12 || l.mean < 8 || l.mean > 225 }.map(\.1.name)
        expect(plain.isEmpty, "\(town.name) has detail in the ten styles \(plain)")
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
}

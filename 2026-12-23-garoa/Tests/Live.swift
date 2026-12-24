import Foundation
import Metal
import simd

/// What a view that runs saves, and how it closes its lap.
func checkLive() throws {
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

    let paulista = Scene(camera: Town.all[0].place("Edifício Fiesp").camera, hour: 21, garoa: 0, tilt: 0)
    let renderer = try Renderer(gpu, resources)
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
}

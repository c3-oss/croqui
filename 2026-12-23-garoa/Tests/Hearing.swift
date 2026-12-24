import AVFoundation
import Foundation
import Metal
import simd

/// The songs, and the teaser that is cut to them.
func checkSound() throws {
    // MARK: Sound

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
}

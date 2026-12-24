import AVFoundation
import Foundation
import Metal

/// A movie with its sound.
func checkMovie() async throws {
    // MARK: Movie

    let folder = FileManager.default.temporaryDirectory.appendingPathComponent("garoa-check-\(ProcessInfo.processInfo.processIdentifier)")
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    let clip = folder.appendingPathComponent("clip.mp4")
    let band = try Sound(loops, offline: true)
    band.play(6)
    let renderer = try Renderer(gpu, resources)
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
}

import AVFoundation

final class Soundtrack {
    static let bpm = 144.0
    private static let cuts = [0, 8, 16, 24, 36, 40, 48, 64, 72]
    let file: AVAudioFile
    let cycle: AVAudioPCMBuffer
    let spectrum: Spectrum
    let starts: [Double]
    private let accents: [UInt8]

    init(in resources: URL) throws {
        starts = Self.cuts.map { Double($0) * 240 / Self.bpm }
        file = try AVAudioFile(forReading: resources.appendingPathComponent("Breu.wav"))
        guard file.length == Int64(file.processingFormat.sampleRate * duration),
            file.processingFormat.channelCount == 2,
            let pcm = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: UInt32(file.length))
        else { throw CocoaError(.fileReadCorruptFile) }
        try file.read(into: pcm)
        cycle = pcm
        spectrum = Spectrum(pcm)
        accents = Array(try Data(contentsOf: resources.appendingPathComponent("Breu.grid")))
        guard accents.count == Self.cuts.last! * 16 else { throw CocoaError(.fileReadCorruptFile) }
    }

    func section(at t: Double) -> Int {
        min(7, starts.lastIndex(where: { $0 <= t }) ?? 0)
    }

    func clock(at t: Double) -> SIMD4<Float> {
        let i = section(at: t)
        let x = (t - starts[i]) / (starts[i + 1] - starts[i])
        return SIMD4(Float((Double(i) + x) * 15), Float(t * Self.bpm / 60), Float(i), Float(x))
    }

    func pulse(at beat: Float) -> Float {
        func envelope(_ age: Float) -> Float {
            (1 - exp(-32 * age)) * exp(-5.6 * age) * 1.61
        }
        let step = Int(beat * 4)
        var peak: Float = 0
        for index in (step - 4)...step {
            let strength = Float(accents[(index + accents.count) % accents.count]) / 255
            peak = max(peak, strength * envelope(beat - Float(index) * 0.25))
        }
        return peak
    }
}

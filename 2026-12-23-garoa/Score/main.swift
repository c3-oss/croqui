import AVFoundation

/// Writes every loop as AAC, a few at a time to keep memory low.
let folder = URL(fileURLWithPath: CommandLine.arguments[1])
try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
let format = AVAudioFormat(standardFormatWithSampleRate: rate, channels: 2)!
let queue = OperationQueue()
queue.maxConcurrentOperationCount = min(4, max(1, ProcessInfo.processInfo.activeProcessorCount - 2))
for (name, song) in Score.loops {
    nonisolated(unsafe) let song = song
    queue.addOperation {
        let tape = autoreleasepool { song().mix() }
        let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(tape.count))!
        buffer.frameLength = buffer.frameCapacity
        tape.left.withUnsafeBufferPointer { buffer.floatChannelData![0].update(from: $0.baseAddress!, count: tape.count) }
        tape.right.withUnsafeBufferPointer { buffer.floatChannelData![1].update(from: $0.baseAddress!, count: tape.count) }
        let settings: [String: Any] = [AVFormatIDKey: kAudioFormatMPEG4AAC, AVSampleRateKey: rate, AVNumberOfChannelsKey: 2, AVEncoderBitRateKey: name.contains("-") || name == "rain" ? 128_000 : 192_000]
        do { try AVAudioFile(forWriting: folder.appendingPathComponent(name + ".m4a"), settings: settings).write(from: buffer) } catch {
            fputs("\(name): \(error)\n", stderr)
            exit(1)
        }
    }
}
queue.waitUntilAllOperationsAreFinished()

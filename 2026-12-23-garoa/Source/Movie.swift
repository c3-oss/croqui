import AVFoundation
import Metal

/// Writes rendered frames to an HEVC file through VideoToolbox.
final class Movie {
    let width, height: Int
    private let writer: AVAssetWriter
    private let input: AVAssetWriterInput
    private let adaptor: AVAssetWriterInputPixelBufferAdaptor
    private let cache: CVMetalTextureCache
    private let sound: AVAssetWriterInput?
    /// Sound written so far. Until there is some, it starts at its first piece.
    private var heard: (start: CMTime, frames: Int)?
    /// Picture and sound each wait for their own turn in the file.
    private let queue = DispatchQueue(label: "garoa.movie")
    private let voice = DispatchQueue(label: "garoa.movie.sound")
    private let dubbing = DispatchGroup()
    private nonisolated(unsafe) var failure: Error?

    init(_ url: URL, _ device: MTLDevice, width: Int, height: Int, fps: Int, live: Bool, sound: Bool = false) throws {
        self.width = width
        self.height = height
        try? FileManager.default.removeItem(at: url)
        writer = try AVAssetWriter(outputURL: url, fileType: .mp4)
        let bits = Double(width * height) * Double(fps) * 0.125
        input = AVAssetWriterInput(
            mediaType: .video,
            outputSettings: [
                AVVideoCodecKey: AVVideoCodecType.hevc, AVVideoWidthKey: width, AVVideoHeightKey: height,
                AVVideoColorPropertiesKey: [
                    AVVideoColorPrimariesKey: AVVideoColorPrimaries_ITU_R_709_2, AVVideoTransferFunctionKey: AVVideoTransferFunction_ITU_R_709_2,
                    AVVideoYCbCrMatrixKey: AVVideoYCbCrMatrix_ITU_R_709_2,
                ],
                AVVideoCompressionPropertiesKey: [
                    AVVideoAverageBitRateKey: Int(min(90_000_000, max(12_000_000, bits))), AVVideoExpectedSourceFrameRateKey: fps, AVVideoMaxKeyFrameIntervalKey: fps * 2,
                ],
            ])
        input.expectsMediaDataInRealTime = live
        adaptor = AVAssetWriterInputPixelBufferAdaptor(
            assetWriterInput: input,
            sourcePixelBufferAttributes: [
                kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: width, kCVPixelBufferHeightKey as String: height,
                kCVPixelBufferMetalCompatibilityKey as String: true, kCVPixelBufferIOSurfacePropertiesKey as String: [:] as [String: Any],
            ])
        var made: CVMetalTextureCache?
        CVMetalTextureCacheCreate(nil, nil, device, nil, &made)
        cache = made!
        writer.add(input)
        self.sound = sound ? AVAssetWriterInput(mediaType: .audio, outputSettings: [AVFormatIDKey: kAudioFormatMPEG4AAC, AVSampleRateKey: rate, AVNumberOfChannelsKey: 2, AVEncoderBitRateKey: 256_000]) : nil
        if let track = self.sound {
            track.expectsMediaDataInRealTime = live
            writer.add(track)
        }
        guard writer.startWriting() else { throw writer.error ?? CocoaError(.fileWriteUnknown) }
        writer.startSession(atSourceTime: .zero)
    }

    /// Texture to render into, paired with the buffer that owns it.
    func frame() -> (CVPixelBuffer, CVMetalTexture, MTLTexture)? {
        guard let pool = adaptor.pixelBufferPool else { return nil }
        var buffer: CVPixelBuffer?
        CVPixelBufferPoolCreatePixelBuffer(nil, pool, &buffer)
        guard let buffer else { return nil }
        var wrapped: CVMetalTexture?
        CVMetalTextureCacheCreateTextureFromImage(nil, cache, buffer, nil, .bgra8Unorm, width, height, 0, &wrapped)
        guard let wrapped, let texture = CVMetalTextureGetTexture(wrapped) else { return nil }
        return (buffer, wrapped, texture)
    }

    /// Holds a render until the writer takes more. Live recordings go on without waiting.
    private func ready(_ input: AVAssetWriterInput, wait: Bool) throws -> Bool {
        let limit = Date().addingTimeInterval(30)
        while wait && !input.isReadyForMoreMediaData && writer.status == .writing {
            if Date() > limit { throw CocoaError(.fileWriteUnknown) }
            usleep(500)
        }
        return input.isReadyForMoreMediaData
    }

    /// Live recordings drop a frame when the encoder is busy, renders wait for it.
    func append(_ buffer: CVPixelBuffer, at time: CMTime, wait: Bool) throws {
        try queue.sync {
            guard try ready(input, wait: wait) else { return }
            if !adaptor.append(buffer, withPresentationTime: time) { throw writer.error ?? CocoaError(.fileWriteUnknown) }
        }
    }

    /// Writes the sound of a whole render beside its picture. `scene` gives what each frame shows and its level.
    func dub(_ sound: Sound, frames: Int, fps: Int, _ scene: @escaping (Float) -> (Scene, Float)) {
        nonisolated(unsafe) let (sound, scene) = (sound, scene)
        DispatchQueue.global(qos: .userInitiated).async(group: dubbing) { [self] in
            do {
                var played = 0
                for k in 0..<frames {
                    let (view, level) = scene(Float(k) / Float(fps))
                    sound.follow(view, 1 / Float(fps))
                    sound.fade = level
                    let end = Int(rate * Double(k + 1) / Double(fps))
                    try append(sound.render(end - played), from: 0, wait: true)
                    played = end
                }
            } catch { failure = error }
            voice.sync { self.sound?.markAsFinished() }
        }
    }

    /// Adds sound right after the last piece. Only the first one looks at the time.
    func append(_ piece: AVAudioPCMBuffer, from seconds: Double, wait: Bool) throws {
        guard let sound, piece.frameLength > 0 else { return }
        try voice.sync {
            guard writer.status == .writing, heard != nil || seconds >= 0 else { return }
            let clock = CMTimeScale(rate)
            let start = heard?.start ?? CMTime(seconds: seconds, preferredTimescale: clock)
            let frames = heard?.frames ?? 0
            guard try ready(sound, wait: wait) else { return }
            var timing = CMSampleTimingInfo(duration: CMTime(value: 1, timescale: clock), presentationTimeStamp: start + CMTime(value: CMTimeValue(frames), timescale: clock), decodeTimeStamp: .invalid)
            var made: CMSampleBuffer?
            CMSampleBufferCreate(
                allocator: nil, dataBuffer: nil, dataReady: false, makeDataReadyCallback: nil, refcon: nil, formatDescription: piece.format.formatDescription, sampleCount: CMItemCount(piece.frameLength),
                sampleTimingEntryCount: 1, sampleTimingArray: &timing, sampleSizeEntryCount: 0, sampleSizeArray: nil, sampleBufferOut: &made)
            guard let made, CMSampleBufferSetDataBufferFromAudioBufferList(made, blockBufferAllocator: nil, blockBufferMemoryAllocator: nil, flags: 0, bufferList: piece.audioBufferList) == noErr, sound.append(made) else {
                throw writer.error ?? CocoaError(.fileWriteUnknown)
            }
            heard = (start, frames + Int(piece.frameLength))
        }
    }

    func finish() throws {
        queue.sync { input.markAsFinished() }
        dubbing.wait()
        if let failure { throw failure }
        voice.sync { sound?.markAsFinished() }
        let done = DispatchSemaphore(value: 0)
        writer.finishWriting { done.signal() }
        done.wait()
        if writer.status != .completed { throw writer.error ?? CocoaError(.fileWriteUnknown) }
    }
}

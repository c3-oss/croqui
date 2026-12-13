import AVFoundation
import AppKit

final class Player {
    private let engine = AVAudioEngine()
    private let source = AVAudioPlayerNode()
    private let delay = AVAudioUnitDelay()
    let score: Soundtrack
    private var offset = 0.0
    private var held = 0.0
    private(set) var playing = false
    var muted = false {
        didSet { engine.mainMixerNode.outputVolume = muted ? 0 : 0.82 }
    }

    init(_ score: Soundtrack) throws {
        self.score = score
        let format = score.file.processingFormat
        engine.attach(source)
        engine.attach(delay)
        delay.delayTime = 45 / Soundtrack.bpm
        delay.feedback = 39
        delay.lowPassCutoff = 5600
        delay.wetDryMix = 0
        engine.connect(source, to: delay, format: format)
        engine.connect(delay, to: engine.mainMixerNode, format: format)
        engine.mainMixerNode.outputVolume = 0.82
        engine.prepare()
        try engine.start()
        seek(0)
        NotificationCenter.default.addObserver(
            self, selector: #selector(reconnect),
            name: .AVAudioEngineConfigurationChange, object: engine)
    }

    @objc private func reconnect() {
        DispatchQueue.main.async { [weak self] in
            guard let self, !self.engine.isRunning else { return }
            let resume = self.playing
            self.playing = false
            self.seek(self.held)
            if resume { self.toggle() }
        }
    }

    var position: Double {
        guard playing, let now = source.lastRenderTime, let time = source.playerTime(forNodeTime: now) else {
            return held
        }
        let elapsed = max(0, Double(time.sampleTime) / time.sampleRate - source.outputPresentationLatency)
        held = (offset + elapsed).truncatingRemainder(dividingBy: duration)
        return held
    }

    func seek(_ seconds: Double) {
        let file = score.file
        source.stop()
        delay.reset()
        offset = seconds.truncatingRemainder(dividingBy: duration)
        if offset < 0 { offset += duration }
        held = offset
        let frame = AVAudioFramePosition(offset * file.processingFormat.sampleRate)
        if frame > 0 && frame < file.length {
            source.scheduleSegment(
                file, startingFrame: frame, frameCount: UInt32(file.length - frame), at: nil)
        }
        source.scheduleBuffer(score.cycle, at: nil, options: .loops)
        if playing { source.play() }
    }

    func toggle() {
        if playing {
            held = position
            source.pause()
            engine.pause()
        } else {
            do { try engine.start() } catch {
                NSApp.presentError(error)
                return
            }
            source.play()
        }
        playing.toggle()
    }

    var echoMix: Float { delay.wetDryMix }

    func bend(_ gesture: SIMD4<Float>) {
        source.pan = gesture.x * 0.36
        delay.wetDryMix = gesture.z * 34
        delay.lowPassCutoff = 4300 + gesture.y * 3100
    }
}

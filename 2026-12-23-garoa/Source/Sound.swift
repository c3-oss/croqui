import AVFoundation

/// Plays the music and the surroundings of a style, to the speakers or into a movie.
final class Sound {
    /// Loops of one style, faded in and out together.
    private final class Deck {
        let players: [AVAudioPlayerNode]
        let style: Int
        var fade: Float = 0
        init(_ style: Int, _ players: [AVAudioPlayerNode]) { (self.style, self.players) = (style, players) }
    }

    private static let format = AVAudioFormat(standardFormatWithSampleRate: rate, channels: 2)!
    private let folder: URL
    private let offline: Bool
    private let engine = AVAudioEngine()
    /// What a recording hears. The ticks of the controls go around it.
    private let bus = AVAudioMixerNode()
    private let ticker = AVAudioPlayerNode()
    private var decks: [Deck] = []
    private var ticks: [Int: [AVAudioPCMBuffer]] = [:]
    private var watch: NSObjectProtocol?
    private(set) var style: Int?
    /// From zero to one.
    var music: Float = 0.75
    var ambience: Float = 0.75
    var on = true
    /// Level of everything a recording hears.
    var fade: Float {
        get { bus.outputVolume }
        set { bus.outputVolume = newValue }
    }
    private var power: Float = 1

    init(_ folder: URL, offline: Bool = false) throws {
        self.folder = folder
        self.offline = offline
        if offline { try engine.enableManualRenderingMode(.offline, format: Sound.format, maximumFrameCount: 4096) }
        engine.attach(bus)
        engine.attach(ticker)
        engine.connect(bus, to: engine.mainMixerNode, format: Sound.format)
        engine.connect(ticker, to: engine.mainMixerNode, format: Sound.format)
        engine.prepare()
        try engine.start()
        // Another pair of headphones stops the engine.
        watch = NotificationCenter.default.addObserver(forName: .AVAudioEngineConfigurationChange, object: engine, queue: .main) { [weak self] _ in self?.restart() }
    }

    deinit { if let watch { NotificationCenter.default.removeObserver(watch) } }

    private func restart() {
        guard let style else { return }
        decks.forEach(drop)
        decks = []
        self.style = nil
        do {
            try engine.start()
            play(style)
        } catch { fputs("\(error)\n", stderr) }
    }

    func pause(_ paused: Bool) {
        if paused { return engine.pause() }
        try? engine.start()
        decks.flatMap(\.players).forEach { $0.play() }
    }

    /// Fades to the loops of a style, once they are read.
    func play(_ style: Int) {
        guard style != self.style else { return }
        self.style = style
        let score = Score.all[style]
        let files = [score.name, score.name + "-day", score.name + "-night", score.chip ? "rain-chip" : "rain"].map { folder.appendingPathComponent($0 + ".m4a") }
        if offline { return start(style, files.compactMap(Sound.read)) }
        DispatchQueue.global(qos: .userInitiated).async {
            nonisolated(unsafe) let loops = files.compactMap(Sound.read)
            DispatchQueue.main.async { [weak self] in
                if let self, self.style == style { self.start(style, loops) }
            }
        }
    }

    private static func read(_ url: URL) -> AVAudioPCMBuffer? {
        guard let file = try? AVAudioFile(forReading: url), let buffer = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(file.length)) else { return nil }
        return (try? file.read(into: buffer)) == nil ? nil : buffer
    }

    private func start(_ style: Int, _ loops: [AVAudioPCMBuffer]) {
        guard loops.count == 4 else {
            fputs("falta o som de \(Score.all[style].name)\n", stderr)
            return
        }
        let players = loops.map { loop in
            let player = AVAudioPlayerNode()
            engine.attach(player)
            engine.connect(player, to: bus, format: Sound.format)
            player.volume = 0
            player.scheduleBuffer(loop, at: nil, options: .loops)
            if engine.isRunning { player.play() }
            return player
        }
        decks.append(Deck(style, players))
    }

    private func drop(_ deck: Deck) {
        for player in deck.players {
            player.stop()
            engine.detach(player)
        }
    }

    /// Sets the level of every loop for what is on the screen.
    func follow(_ scene: Scene, _ dt: Float) {
        power += ((on ? 1 : 0) - power) * (1 - expf(-dt * 9))
        let day = smooth(5, 6.6, scene.hour) * (1 - smooth(18.2, 19.8, scene.hour))
        let near = clamp(1.1 - log2f(scene.camera.zoom / 50) * 0.22, 0.45, 1.3)
        for deck in decks {
            deck.fade = clamp(deck.fade + (deck.style == style ? dt / 1.2 : -dt / 0.9))
            let level = sinf(deck.fade * .pi / 2) * power
            let place = level * ambience * ambience * near * 1.5
            for (player, volume) in zip(deck.players, [level * music * music * 1.5, place * sinf(day * .pi / 2), place * cosf(day * .pi / 2), place * scene.garoa]) { player.volume = volume }
        }
        let silent = decks.filter { $0.fade == 0 && $0.style != style }
        guard !silent.isEmpty else { return }
        decks.removeAll { deck in silent.contains { $0 === deck } }
        silent.forEach(drop)
    }

    enum Tick: Int { case move, press, back }

    /// A small answer from the controls, on an instrument of the style.
    func tick(_ kind: Tick, style: Int) {
        guard on, max(music, ambience) > 0, engine.isRunning, !offline else { return }
        let set = ticks[style] ?? Sound.waves(style).map(Sound.buffer)
        ticks[style] = set
        ticker.volume = 0.5 * power
        ticker.scheduleBuffer(set[kind.rawValue], at: nil, options: .interrupts)
        ticker.play()
    }

    static func waves(_ style: Int) -> [Wave] {
        let tick = Score.all[style].tick
        return [tick(72).gained(0.6), tick(72).plus(tick(79), at: 0.07), tick(72).plus(tick(65), at: 0.07).gained(0.8)].map { wave in
            let peak = wave.reduce(0) { max($0, abs($1)) }
            return wave.gained(0.3 / max(0.01, peak))
        }
    }

    private static func buffer(_ wave: Wave) -> AVAudioPCMBuffer {
        let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(wave.count))!
        buffer.frameLength = buffer.frameCapacity
        for side in 0...1 { wave.withUnsafeBufferPointer { buffer.floatChannelData![side].update(from: $0.baseAddress!, count: wave.count) } }
        return buffer
    }

    /// Hands over what plays, with the time of each piece on the clock of the screen.
    func listen(_ hear: ((AVAudioPCMBuffer, Double) -> Void)?) {
        bus.removeTap(onBus: 0)
        guard let hear else { return }
        bus.installTap(onBus: 0, bufferSize: 4800, format: Sound.format) { buffer, when in hear(buffer, AVAudioTime.seconds(forHostTime: when.hostTime)) }
    }

    /// The next piece of a movie's sound.
    func render(_ frames: Int) throws -> AVAudioPCMBuffer {
        let buffer = AVAudioPCMBuffer(pcmFormat: Sound.format, frameCapacity: AVAudioFrameCount(frames))!
        guard try engine.renderOffline(AVAudioFrameCount(frames), to: buffer) == .success else { throw CocoaError(.fileWriteUnknown) }
        return buffer
    }
}

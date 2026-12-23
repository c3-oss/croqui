import AVFoundation

extension Teaser {
    /// The songs, the sounds of each place and the rain of the whole film.
    func soundtrack(_ folder: URL) throws -> Tape {
        var loops: [String: (left: Wave, right: Wave)] = [:]
        func loop(_ name: String) throws -> (left: Wave, right: Wave) {
            if let ready = loops[name] { return ready }
            let file = try AVAudioFile(forReading: folder.appendingPathComponent(name + ".m4a"))
            guard let buffer = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(file.length)) else { throw CocoaError(.fileReadUnknown) }
            try file.read(into: buffer)
            let waves = (0...1).map { Wave(UnsafeBufferPointer(start: buffer.floatChannelData![$0], count: Int(buffer.frameLength))) }
            loops[name] = (waves[0], waves[1])
            return loops[name]!
        }
        var film = Tape(Teaser.duration)
        for cue in cues { try play(cue, loop(Score.all[cue.style].name), on: &film) }
        try places(loop, on: &film)
        controls(on: &film)
        film.master(-14)
        film.close(2.2)
        return film
    }

    /// Lays a stretch of a song and lets it ring in a room after the cut.
    private func play(_ cue: Cue, _ song: (left: Wave, right: Wave), on film: inout Tape) throws {
        let seconds = cue.end - cue.start, first = Int(cue.beat * 60 / Teaser.tempo[cue.style] * rate)
        var piece = Tape(seconds + 2.6)
        let count = Int(seconds * rate), ends = cue.end > parts.last ? 1.5 : 0.05
        for i in 0..<count {
            let level = min(1, Float(i) / 96) * min(1, Float(Double(count - i) / (rate * ends)))
            piece.left[i] = song.left[(first + i) % song.left.count] * level
            piece.right[i] = song.right[(first + i) % song.right.count] * level
        }
        // Every song is heard as loud as the others, whatever its stretch.
        var heard = Tape(seconds)
        (heard.left, heard.right) = (Array(piece.left[0..<count]), Array(piece.right[0..<count]))
        piece.gain(decibels(-17 - heard.loudness))
        var room = Room(2.4, size: 1.15, bright: 3600)
        let near = Int(rate * 0.7)
        for i in max(0, count - near)..<piece.count {
            let send = i < count ? 0.5 * Float(i - count + near) / Float(near) : 0
            let echo = room.step(piece.left[i] * send, piece.right[i] * send)
            guard i >= count - Int(rate * 0.05) else { continue }
            piece.left[i] += echo.0
            piece.right[i] += echo.1
        }
        film.add(piece.left, at: cue.start, gain: 1 / 1.414, pan: -1)
        film.add(piece.right, at: cue.start, gain: 1 / 1.414, pan: 1)
    }

    /// The day, the night and the rain of the city on the screen.
    private func places(_ loop: (String) throws -> (left: Wave, right: Wave), on film: inout Tape) throws {
        let step = Int(rate / 100)
        var levels: [String: Wave] = [:]
        let blocks = film.count / step
        for k in 0..<blocks {
            let (style, scene) = lead(at: Double(k * step) / rate)
            let score = Score.all[style]
            let day = smooth(5, 6.6, scene.hour) * (1 - smooth(18.2, 19.8, scene.hour))
            let near = clamp(1.1 - log2f(scene.camera.zoom / 50) * 0.22, 0.45, 1.3)
            for (name, level) in [(score.name + "-day", sinf(day * .pi / 2)), (score.name + "-night", cosf(day * .pi / 2)), (score.chip ? "rain-chip" : "rain", scene.garoa * 1.2)] where level > 0.001 {
                levels[name, default: Wave(repeating: 0, count: blocks + 1)][k] = level * near
            }
        }
        for (name, targets) in levels {
            let sound = try loop(name)
            var level: Float = 0
            // From here the night of garoa ends the film without its siren.
            let first = Int(26 * rate)
            // Twelve hundredths of a second from one place to the next.
            let ease = Float(1 - exp(-1 / (rate * 0.04)))
            for i in 0..<film.count {
                level += (targets[i / step] - level) * ease
                if level < 1e-5 { continue }
                let k = (first + i) % sound.left.count
                film.left[i] += sound.left[k] * level
                film.right[i] += sound.right[k] * level
            }
        }
    }

    /// Notes of the opening, answers of the controls and the air of each change of style.
    private func controls(on film: inout Tape) {
        func tick(_ style: Int, _ note: Double, _ t: Double, _ gain: Float, pan: Float = 0) {
            let wave = Score.all[style].tick(note)
            film.add(wave, at: t, gain: gain / max(0.01, wave.reduce(0) { max($0, abs($1)) }), pan: pan)
        }
        for (line, note) in zip(Teaser.typing, [62.0, 69, 72, 77]) { tick(0, note, line.start, 0.16) }
        for shot in shots where shot.opens {
            tick(shot.style, 72, shot.start + Teaser.sweep / 2, 0.16, pan: -0.4)
            tick(shot.style, 79, shot.start + Teaser.sweep / 2 + 0.08, 0.16, pan: -0.4)
        }
        let beat = 60 / Teaser.tempo[0]
        tick(0, 72, parts.desk + 5 * beat, 0.2, pan: 0.2)
        for (k, note) in [72.0, 74, 76].enumerated() { tick(0, note, parts.menu + Double(k) * beat, 0.2, pan: -0.4) }
        for (i, t) in turns.enumerated() { tick(i + 1, 72, t, 0.2, pan: -0.4) }
        for i in 0..<Cartridge.all.count - 1 { tick(i, 72, parts.poster + Double(i) * beat, 0.12, pan: Float(i) / 5 - 0.9) }

        for t in shots.filter(\.opens).map(\.start) + [parts.desk, parts.farewell - beat] {
            var low = Sweep()
            let count = Int(rate * 1.1)
            let air = Voice.noise(1.1, seed: UInt64(t * 10)).enumerated().map { i, x in
                let k = Double(i) / Double(count)
                return low.step(x, 300 + 5200 * k * k, 0.9) * Float(pow(sin(.pi * k), 2))
            }.filtered(.high, 260)
            film.add(air, at: t - 0.62, gain: 0.05, pan: -0.3)
        }
    }
}

extension Tape {
    /// Silence at both ends.
    mutating func close(_ seconds: Double) {
        let n = Int(seconds * rate), start = Int(0.6 * rate)
        for i in 0..<count {
            let level = min(1, Float(i) / Float(start)) * smooth(0, 1, Float(count - i) / Float(n))
            left[i] *= level
            right[i] *= level
        }
    }
}

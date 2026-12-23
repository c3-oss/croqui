import Foundation

/// Chord read from its usual symbol, such as "Gm9" or "Dm/C".
struct Chord {
    private static let shapes: [String: [Int]] = [
        "": [0, 4, 7], "m": [0, 3, 7], "5": [0, 7], "6": [0, 4, 7, 9], "m6": [0, 3, 7, 9], "7": [0, 4, 7, 10], "m7": [0, 3, 7, 10], "maj7": [0, 4, 7, 11], "add9": [0, 4, 7, 14], "madd9": [0, 3, 7, 14],
        "9": [0, 4, 7, 10, 14], "m9": [0, 3, 7, 10, 14], "maj9": [0, 4, 7, 11, 14], "13": [0, 4, 10, 14, 21], "7b9": [0, 4, 7, 10, 13], "7b13": [0, 4, 10, 14, 20], "7#9": [0, 4, 10, 15], "9#11": [0, 4, 10, 14, 18],
        "m7b5": [0, 3, 6, 10], "7sus": [0, 5, 7, 10], "sus": [0, 5, 7],
    ]

    let root, bass: Int
    let tones: [Int]

    init(_ name: String) {
        let halves = name.split(separator: "/")
        func tone(_ text: Substring) -> (Int, Int) {
            let sharp = text.dropFirst().first
            let shift = sharp == "#" ? 1 : sharp == "b" ? -1 : 0
            return ((Note.steps[text.first!]! + shift + 12) % 12, shift == 0 ? 1 : 2)
        }
        let (root, used) = tone(halves[0])
        self.root = root
        bass = halves.count > 1 ? tone(halves[1]).0 : root
        tones = Chord.shapes[String(halves[0].dropFirst(used))]!
    }

    /// The tones within the octave above `low`, from the bottom up.
    func voiced(_ low: Int, rootless: Bool = false) -> [Double] {
        tones.filter { !rootless || $0 != 0 || tones.count < 4 }.map { low + ((root + $0 - low) % 12 + 12) % 12 }.sorted().map(Double.init)
    }

    /// The bass note at or above `low`.
    func low(_ low: Int) -> Double { Double(low + ((bass - low) % 12 + 12) % 12) }
}

enum Note {
    static let steps: [Character: Int] = ["C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11]

    /// Number of a note such as "C#5".
    static func named(_ name: Substring) -> Double {
        var number = steps[name.first!]!
        for mark in name.dropFirst() {
            if mark == "#" { number += 1 } else if mark == "b" { number -= 1 } else { number += (Int(String(mark))! + 1) * 12 }
        }
        return Double(number)
    }

    /// Notes with their length in beats, "C5:1.5 -:.5 D5". A missing length repeats the last one and "-" is a rest.
    static func read(_ text: String) -> [(note: Double?, beats: Double)] {
        var beats = 1.0
        return text.split(whereSeparator: { $0 == " " || $0 == "\n" || $0 == "|" }).map { word in
            let pieces = word.split(separator: ":")
            if pieces.count > 1 { beats = Double(pieces[1].hasPrefix(".") ? "0" + pieces[1] : String(pieces[1]))! }
            return (pieces[0] == "-" ? nil : named(pieces[0]), beats)
        }
    }
}

/// One instrument of a song. Its level is relative to the other parts.
final class Instrument {
    typealias Voice = (_ frequency: Double, _ seconds: Double, _ velocity: Float) -> Wave

    fileprivate unowned let song: Song
    fileprivate let level: Double
    fileprivate let wet: Float
    fileprivate var tape: Tape
    private let pan: Float
    private let loose: Double
    private let voice: Voice
    private var made: [String: Wave] = [:]
    private var random: Random
    /// Runs on the finished part, before it is mixed.
    var effect: (inout Tape) -> Void = { _ in }

    fileprivate init(_ song: Song, _ level: Double, pan: Float, wet: Float, loose: Double, seed: UInt64, _ voice: @escaping Voice) {
        (self.song, self.level, self.pan, self.wet, self.loose, self.voice) = (song, level, pan, wet, loose, voice)
        tape = Tape(song.seconds)
        random = Random(seed)
    }

    func note(_ beat: Double, _ note: Double, _ beats: Double, _ velocity: Float = 0.8, pan: Float? = nil) {
        let step = (velocity * 12).rounded() / 12
        let key = "\(note) \(beats) \(step)"
        let wave = made[key] ?? voice(pitch(note), song.time(beats), step)
        made[key] = wave
        song.notes.append((beat, note, beats))
        hit(beat, wave, velocity, pan: pan)
    }

    func hit(_ beat: Double, _ wave: Wave, _ velocity: Float = 0.8, pan: Float? = nil) {
        let late = loose > 0 ? Double(random.range(-1, 1)) * loose : 0
        tape.add(wave, at: song.time(song.swung(beat)) + late, gain: velocity * (loose > 0 ? random.range(0.88, 1.08) : 1), pan: pan ?? self.pan)
    }

    /// Plays notes in a row and returns the beat where they end.
    @discardableResult
    func line(_ text: String, at beat: Double, up: Double = 0, _ velocity: Float = 0.8, hold: Double = 1) -> Double {
        Note.read(text).reduce(beat) { at, next in
            if let note = next.note { self.note(at, note + up, next.beats * hold, velocity) }
            return at + next.beats
        }
    }

    func chord(_ beat: Double, _ notes: [Double], _ beats: Double, _ velocity: Float = 0.8, strum: Double = 0) {
        for (i, note) in notes.enumerated() { self.note(beat + Double(i) * strum, note, beats, velocity) }
    }
}

/// A loop of music or of the sounds of a place.
final class Song {
    let bpm, beats, swing, level: Double
    private let room: Room
    private var parts: [Instrument] = []
    /// Every tuned note: beat, number and length.
    fileprivate(set) var notes: [(beat: Double, note: Double, beats: Double)] = []
    /// Runs on the mix, before its final level.
    var finish: (inout Tape) -> Void = { _ in }

    init(bpm: Double, beats: Double, swing: Double = 0, level: Double = -18, room: Room) {
        (self.bpm, self.beats, self.swing, self.level, self.room) = (bpm, beats, swing, level, room)
    }

    var seconds: Double { time(beats) }
    func time(_ beats: Double) -> Double { beats * 60 / bpm }

    /// Delays the second half of each beat.
    fileprivate func swung(_ beat: Double) -> Double {
        guard swing > 0 else { return beat }
        let whole = beat.rounded(.down)
        let f = beat - whole
        let middle = 0.5 + swing
        return whole + (f < 0.5 ? f / 0.5 * middle : middle + (f - 0.5) / 0.5 * (1 - middle))
    }

    /// `level` in LU, `wet` is the share sent to the room and `loose` the most a note strays, in seconds.
    func part(_ level: Double, pan: Float = 0, wet: Float = 0.2, loose: Double = 0, _ voice: @escaping Instrument.Voice = { _, _, _ in [] }) -> Instrument {
        let part = Instrument(self, level, pan: pan, wet: wet, loose: loose, seed: UInt64(parts.count + 1) * 77, voice)
        parts.append(part)
        return part
    }

    /// Calls the body once for each chord, all of the same length.
    func chords(_ names: String, at beat: Double, each beats: Double = 4, _ body: (Chord, Double, Int) -> Void) {
        for (i, name) in names.split(separator: " ").enumerated() { body(Chord(String(name)), beat + Double(i) * beats, i) }
    }

    func mix() -> Tape {
        var dry = Tape(seconds)
        var send = Tape(seconds)
        for part in parts {
            part.effect(&part.tape)
            let gain = decibels(part.level - 12 - part.tape.loudness)
            guard gain.isFinite, gain < 1e4 else { continue }
            dry.add(part.tape, gain: gain)
            if part.wet > 0 { send.add(part.tape, gain: gain * part.wet) }
        }
        var room = room
        send.pass { room.step($0, $1) }
        dry.add(send, gain: 1)
        finish(&dry)
        dry.master(level)
        return dry
    }
}

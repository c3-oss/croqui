import Foundation

/// The music of each style.
enum Songs {
    /// Bossa nova for guitar, flute and vibraphone.
    static func garoa() -> Song {
        let s = Song(bpm: 126, beats: 192, room: Room(1.5, bright: 3600))
        let guitar = s.part(-6.5, pan: -0.3, wet: 0.16, loose: 0.006) { f, t, v in Voice.pluck(f, t + 0.3, decay: 2.4, soft: 1500 + Double(v) * 1500, damp: 0.5, pick: 0.24) }
        guitar.effect = { $0.filter(.peak(4), 115, 1.2); $0.filter(.peak(3), 230, 1.4); $0.filter(.low, 6500) }
        let bass = s.part(-7, wet: 0.03, loose: 0.004) { f, t, _ in Voice.pluck(f, t + 0.1, decay: 2.2, soft: 420, damp: 0.6).plus(Voice.ring(f, t, [(1, 0.7, 1.6), (2, 0.25, 0.8)]), gain: 0.8) }
        let flute = s.part(-3, pan: 0.16, wet: 0.34, loose: 0.008) { f, t, _ in Voice.pipe(f, t, [0.8, 0.24, 0.09, 0.03], attack: 0.07, release: 0.12, vibrato: 0.2, breath: 0.07) }
        let vibes = s.part(-4.5, pan: 0.3, wet: 0.3, loose: 0.006) { f, t, _ in Voice.vibraphone(f, t) }
        vibes.effect = { $0.tremble(420, 0.35) }
        let keys = s.part(-12, pan: 0.1, wet: 0.3) { f, t, v in Voice.rhodes(f, t, v * 0.5) }
        keys.effect = { $0.chorus() }
        let shaker = s.part(-17, pan: 0.35, wet: 0.08, loose: 0.004)
        let rim = s.part(-17, pan: -0.4, wet: 0.2, loose: 0.004)
        let drum = s.part(-15, wet: 0.08)

        let a = "Gm9 C13 Am7 D7b9 Gm9 C13 Fmaj9 Fmaj9", b = "Gm9 C13 Am7 D7b9 Gm9 A7b13 Dm9 Dm9"
        let c = "Bbmaj7 Eb9#11 Am7 D7b9 Gm9 Gm9/F Em7b5 A7b13", rest = "Dm9 Dm9 G13 G13 Gm9 C13 Fmaj9 A7b13"
        let form = [rest, a, b, c, b, a]
        let row = form.joined(separator: " ").split(separator: " ").map { String($0) }
        let grain = Voice.hiss(5200, 12_000, decay: 0.07, attack: 0.012), click = Voice.wood(1650, decay: 0.035), surdo = Voice.skin(62, decay: 0.4, slap: 0.05)
        for (part, names) in form.enumerated() {
            let start = Double(part) * 32
            s.chords(names, at: start) { chord, beat, i in
                let notes = chord.voiced(53, rootless: true)
                for (k, step) in (i % 2 == 0 ? [0, 1.5, 3] : [1, 2, 3.5]).enumerated() {
                    // The last stroke of a pair of bars already belongs to the next chord.
                    let early = step == 3.5 ? Chord(row[(part * 8 + i + 1) % row.count]).voiced(53, rootless: true) : notes
                    guitar.chord(beat + step, early, k == 2 ? 0.8 : 1.1, k == 0 ? 0.75 : 0.6, strum: 0.012)
                }
                let root = chord.low(38), fifth = root + (root > 45 ? -5 : 7)
                for (at, note, length) in [(0, root, 1.4), (1.5, fifth, 0.45), (2, fifth, 1.4), (3.5, root, 0.45)] { bass.note(beat + at, note, length, at == 0 || at == 2 ? 0.8 : 0.5) }
                if part == 0 || part == 3 { keys.chord(beat, chord.voiced(60), 3.9, 0.6) }
            }
            for k in 0..<64 where part > 0 || k >= 32 { shaker.hit(start + Double(k) / 2, grain, [0.9, 0.35, 0.6, 0.45][k % 4]) }
            for bar in stride(from: 0, to: 32, by: 8) where part > 0 {
                for step in [0, 1.5, 3, 5, 6.5] { rim.hit(start + Double(bar) + step, click, 0.7) }
                for step in [2, 6] { drum.hit(start + Double(bar + step), surdo, 0.8) }
            }
        }
        let head = "-:.5 D5 F5:1 A5:1.5 G5:.5 | E5:2.5 D5:.5 E5 G5 | C5:1.5 E5:2.5 | Eb5:1.5 C5:.5 A4:2 | -:.5 Bb4 D5:1 F5:1.5 D5:.5 |"
        let first = head + "A4:2.5 G4:.5 A4 D5 | C5:4 | -:4", second = head + "F5:1.5 E5:.5 C#5:2 | D5:3.5 -:.5 | -:4"
        flute.line(first, at: 32)
        flute.line(second, at: 64)
        vibes.line("D5:.5 F5 A5:1 C6:2 | A5:1.5 G5:.5 F5:2 | -:.5 C5 E5:1 G5:2 | F#5:1.5 Eb5:.5 C5:2 | Bb4:1 D5 F5:1.5 A5:.5 | G5:3 -:1 | Bb5:1.5 A5:.5 G5:1 E5 | F5:2 C#5", at: 96)
        flute.line(second, at: 128)
        vibes.line(first, at: 160)
        return s
    }

    /// Steel strings and a distant choir over a low drone.
    static func masmorra() -> Song {
        let s = Song(bpm: 74, beats: 128, room: Room(3.8, size: 1.35, bright: 2600))
        let steel = { (f: Double, t: Double, v: Float) -> Wave in
            let near = Voice.pluck(f, t + 2.2, decay: 4.5, soft: 2600 + Double(v) * 2600, damp: 0.32, pick: 0.13)
            return near.plus(Voice.pluck(f * 1.0021, t + 2.2, decay: 4.2, soft: 3200, damp: 0.3, pick: 0.11, seed: 8), at: 0.004, gain: 0.6)
                .plus(Voice.pluck(f * 2.004, t + 1.6, decay: 3, soft: 5200, damp: 0.25, pick: 0.13, seed: 9), at: 0.007, gain: 0.32)
        }
        let guitar = s.part(-7, pan: -0.35, wet: 0.4, loose: 0.009, steel)
        guitar.effect = { $0.filter(.peak(3), 190, 1.2); $0.filter(.peak(-3), 2600, 1) }
        let lead = s.part(-3.5, pan: 0.25, wet: 0.5, loose: 0.01, steel)
        let choir = s.part(-10, wet: 0.9) { f, t, _ in Voice.choir(f, t) }
        let cello = s.part(-10, pan: 0.12, wet: 0.5) { f, t, _ in Voice.bow(f, t, bright: 900) }
        let drone = s.part(-15, wet: 0.35) { f, t, _ in Voice.saws(f, t, detune: [-5, 0, 4], attack: 3, release: 3, resonance: 0.8) { 170 + 60 * sin($0 * 0.7) } }
        let drum = s.part(-13, wet: 0.7), bell = s.part(-17, pan: -0.5, wet: 1) { f, t, _ in Voice.bell(f, 6) }

        let a = ["D2 A2 D3 F3 A3 F3 E3 D3", "C3 A3 D4 F4 D4 A3 F3 D3", "Bb2 F3 Bb3 E4 D4 Bb3 F3 E3", "A2 E3 A3 D4 C#4 A3 E3 C#3", "D2 A2 F3 A3 D4 A3 F3 A2", "D2 Bb2 Eb3 G3 Bb3 G3 Eb3 D3", "G2 D3 G3 Bb3 D4 C4 Bb3 G3", "A2 E3 G3 C#4 E4 C#4 Bb3 A3"]
        let b = ["F2 C3 F3 A3 C4 A3 G3 F3", "C3 G3 C4 E4 D4 C4 G3 E3", "G2 D3 G3 Bb3 D4 Bb3 A3 G3", "D2 A2 D3 F3 E3 D3 A2 F2", "Bb2 F3 Bb3 D4 F4 D4 Bb3 F3", "Eb3 Bb3 Eb4 G4 F4 Eb4 Bb3 G3", "A2 E3 A3 D4 E4 D4 A3 E3", "A2 E3 A3 C#4 E4 C#4 Bb3 A3"]
        for (part, bars) in [a, a, b, a].enumerated() {
            for (bar, text) in bars.enumerated() {
                let start = Double(part * 32 + bar * 4)
                let notes = Note.read(text).map { $0.note! }
                // The last time round the guitar plays half as much.
                for (k, note) in notes.enumerated() where part < 3 || k % 2 == 0 { guitar.note(start + Double(k) / 2, note, k == 0 ? 3 : 1.2, k == 0 ? 0.95 : k % 2 == 0 ? 0.7 : 0.55) }
            }
        }
        let song = "A4:1.5 Bb4:.5 A4:1 G4 | F4:2 E4:1 D4 | E4:1.5 F4:.5 E4:1 D4 | C#4:3 -:1 | D4:1 F4 A4:1.5 D5:.5 | Eb5:2 D5:1 Bb4 | D5:1.5 C5:.5 Bb4:1 A4 | G4:1 F4:.5 E4 C#4:2"
        lead.line(song, at: 32)
        lead.line("C5:2 A4:1 G4 | E5:2 D5:1 C5 | D5:1.5 C5:.5 Bb4:2 | A4:3 -:1 | F5:1.5 E5:.5 D5:2 | G5:1 F5 Eb5:2 | D5:2 E5 | C#5:4", at: 64, 0.85)
        cello.line("F2:4 C3 G2 D2 Bb2 Eb2 A2 A2", at: 64)
        cello.line("D2:8 Bb2:4 A2 D2 D2 G2 A2", at: 96)
        for (at, notes) in [(64, "C4 F4 A4"), (68, "C4 E4 G4"), (72, "Bb3 D4 G4"), (76, "A3 D4 F4"), (80, "Bb3 D4 F4"), (84, "Bb3 Eb4 G4"), (88, "A3 D4 E4"), (92, "A3 C#4 E4"), (96, "A3 D4 F4"), (104, "Bb3 D4 F4"), (108, "A3 C#4 E4"), (112, "A3 D4 F4"), (116, "Bb3 Eb4 G4"), (120, "Bb3 D4 G4"), (124, "A3 C#4 E4")] {
            choir.chord(Double(at), Note.read(notes).map { $0.note! }, at == 96 ? 7.6 : 3.7)
        }
        for at in stride(from: 0.0, to: 128, by: 16) { drone.chord(at, [26, 33], 16.5) }
        let frame = Voice.skin(58, decay: 0.9, bend: 0.25, slap: 0.12, tone: 700)
        for bar in 8..<32 { for (step, v) in [(0, 0.9), (2.5, 0.4), (3, 0.55)] as [(Double, Float)] where bar < 24 || step == 0 { drum.hit(Double(bar * 4) + step, frame, v) } }
        for at in [0.0, 60, 96, 112] { bell.note(at, 50, 8, 0.7) }
        return s
    }

    /// Fairground waltz for a mechanical organ.
    static func parque() -> Song {
        let s = Song(bpm: 178, beats: 288, room: Room(1.1, bright: 5000))
        let ranks = { (f: Double, t: Double, _: Float) -> Wave in
            Voice.pipe(f, t * 0.9, [0.6, 0.3, 0.2, 0.16, 0.06, 0.05], attack: 0.012, release: 0.05, breath: 0.1).plus(Voice.pipe(f * 2.004, t * 0.9, [0.45, 0.12, 0.08], attack: 0.01, release: 0.05, breath: 0.05))
        }
        let organ = s.part(-4, pan: -0.12, wet: 0.2, ranks), reply = s.part(-8, pan: 0.4, wet: 0.25) { f, t, _ in Voice.pipe(f, t * 0.85, [0.8, 0.05, 0.25, 0, 0.08], attack: 0.015, release: 0.05, breath: 0.12) }
        let chords = s.part(-11, pan: 0.1, wet: 0.15) { f, t, _ in Voice.pipe(f, t, [0.7, 0.2, 0.25, 0.05], attack: 0.01, release: 0.04) }
        let bass = s.part(-8, pan: -0.05, wet: 0.1) { f, t, _ in Voice.pipe(f, t, [0.9, 0.5, 0.35, 0.2, 0.12, 0.06], attack: 0.015, release: 0.06) }
        for part in [organ, chords, reply] { part.effect = { $0.tremble(610, 0.16) } }
        let bells = s.part(-12, pan: 0.3, wet: 0.3) { f, t, _ in Voice.glockenspiel(f, t) }
        let drum = s.part(-13, wet: 0.12), snare = s.part(-19, pan: 0.15, wet: 0.15), cymbal = s.part(-21, pan: -0.2, wet: 0.2)

        let a = "A4:1 C5 F5 | A5:2 F5:1 | C5 D5 C5 | Bb4:3 | G4:1 Bb4 E5 | G5:2 E5:1 | C5 D5 E5 | F5:3 | A4:1 C5 F5 | A5:2 F5:1 | C6 A5 F5 | D5:3 | D5:1 F5 Bb5 | A5:2 F5:1 | G5 E5 G5 | F5:2 -:1"
        let b = "D5:1 C#5 D5 | F5:3 | E5:1 D#5 E5 | G5:3 | A5:.5 Bb5 A5:1 G5 | F5 E5 D5 | C#5 E5 A5 | D5:3 | C5:1 B4 C5 | E5:3 | D5:1 C#5 D5 | F5:3 | G5:1 A5 G5 | E5 D5 C5 | D5 E5 F5 | G5:.5 F5 E5 D5 C5 Bb4"
        let trio = "F5:3 | D5 | Bb4:2 C5:1 | D5:3 | Eb5 | C5 | A4:2 Bb4:1 | C5:3 | C5 | Eb5 | A5:2 G5:1 | F5:3 | D5:1 F5 Bb5 | A5 G5 Eb5 | D5 C5 A4 | Bb4:3"
        let under = [
            a: "F F F C7 C7 C7 C7 F F F F7 Bb Bb F C7 F", b: "Dm Dm A7 A7 A7 Dm A7 Dm C C G7 G7 C C G7 C7", trio: "Bb Bb Bb Bb F7 F7 F7 F7 F7 F7 F7 F7 Bb Eb F7 Bb",
        ]
        let boom = Voice.kick(58, punch: 60, decay: 0.3, click: 0.1), tap = Voice.snare(220, decay: 0.09, wires: 0.8), crash = Voice.hiss(4200, 13_000, decay: 0.5)
        for (part, tune) in [a, a, b, a, trio, trio].enumerated() {
            let start = Double(part) * 48
            organ.line(tune, at: start, hold: 0.92)
            if part == 1 || part == 3 { bells.line(tune, at: start, up: 12) }
            if part == 5 { bells.line(tune, at: start, up: 12); reply.line("-:3 D6:.5 C6 Bb5 C6 D6 F6 | -:3 F5:1 A5 Bb5 | C6:.5 A5 C6 Eb6 C6 A5 | -:3 A5:1 G5 F5 | Eb5:1 F5 A5 | -:3 G5:.5 A5 G5 F5 Eb5 G5 | -:3 A5:.5 C6 F6 C6 A5 F5 | D6:1 Bb5 F5 | -:3 Eb6:1 C6 A5 | Bb5:1 -:2", at: start) }
            if part == 2 || part == 3 { reply.line(tune, at: start, up: -12, 0.7) }
            s.chords(under[tune]!, at: start, each: 3) { chord, beat, i in
                let root = chord.low(36)
                bass.note(beat, i % 2 == 0 ? root : root + (root > 42 ? -5 : 7), 0.8)
                for k in [1.0, 2] { chords.chord(beat + k, chord.voiced(57), 0.5, k == 1 ? 0.8 : 0.65) }
                drum.hit(beat, boom, 0.8)
                for k in [1.0, 2] { snare.hit(beat + k, tap, k == 1 ? 0.7 : 0.5) }
                if i % 8 == 7 { snare.hit(beat + 2.5, tap, 0.6) }
                if i % 8 == 0 { cymbal.hit(beat, crash, 0.8) }
            }
        }
        return s
    }

    /// Light fusion with electric piano, slapped bass and vibraphone.
    static func metropole() -> Song {
        let s = Song(bpm: 116, beats: 192, swing: 0.06, room: Room(1.2, bright: 5200))
        let vibes = s.part(-4.5, pan: 0.18, wet: 0.24, loose: 0.005) { f, t, _ in Voice.vibraphone(f, t * 0.6) }
        vibes.effect = { $0.tremble(500, 0.25, wide: true) }
        let keys = s.part(-8, pan: -0.25, wet: 0.18, loose: 0.004) { f, t, v in Voice.rhodes(f, t, v) }
        keys.effect = { $0.chorus(mix: 0.4) }
        let bass = s.part(-5.5, wet: 0.03) { f, t, v in Voice.fm(f, t, ratio: 2, index: 1.2 + Double(v) * 1.6, fade: 0.09, decay: 1.6, release: 0.03).plus(Voice.ring(f, t, [(1, 0.6, 1.4)])) }
        let brass = s.part(-10, pan: 0.05, wet: 0.25) { f, t, _ in Voice.saws(f, t, detune: [-8, 0, 7], attack: 0.03, release: 0.07, resonance: 0.8) { 700 + 2600 * min(1, $0 * 14) } }
        let kick = s.part(-9, wet: 0.03), snare = s.part(-11, wet: 0.14), hat = s.part(-17, pan: 0.3, wet: 0.05, loose: 0.002), ride = s.part(-20, pan: -0.35, wet: 0.15)

        let a = "Cm9 Cm9 F13 F13 Cm9 Cm9 Abmaj9 G7b13", b = "Ebmaj9 Ebmaj9 D7#9 G7b13 Fm9 Bb13 Ebmaj9 G7b13"
        let form = [a, a, b, a, "Cm9 Cm9 Cm9 Cm9 F13 F13 F13 G7b13", b]
        let boom = Voice.kick(52, punch: 90, decay: 0.24), crack = Voice.snare(200, decay: 0.15, wires: 0.6), tick = Voice.hiss(7500, 15_000, decay: 0.05), open = Voice.hiss(7000, 15_000, decay: 0.28), ping = Voice.metal(520, decay: 0.7, seed: 6).filtered(.high, 3200)
        for (part, names) in form.enumerated() {
            let start = Double(part) * 32
            s.chords(names, at: start) { chord, beat, i in
                let root = chord.low(33)
                let turn: [(Double, Double, Double)] = part == 4 ? [(0, 0, 0.7), (0.75, 12, 0.2), (1.5, 10, 0.4), (2.25, 0, 0.2), (2.5, 7, 0.4), (3.25, 10, 0.2), (3.5, 12, 0.4)] : [(0, 0, 0.9), (1.5, 0, 0.3), (1.75, 12, 0.2), (2.5, 7, 0.4), (3, 10, 0.4), (3.5, 12, 0.3)]
                for (at, up, length) in turn { bass.note(beat + at, root + up, length, up == 12 ? 0.95 : 0.7) }
                let notes = chord.voiced(55, rootless: true)
                for (at, length, v) in (i % 2 == 0 ? [(0, 0.5, 0.7), (1.5, 0.9, 0.8)] : [(0.5, 0.3, 0.6), (1.5, 0.3, 0.7), (3.5, 0.5, 0.8)]) as [(Double, Double, Float)] { keys.chord(beat + at, notes, length, v) }
                if part > 0 && i % 4 == 3 { for at in [2.5, 3.5] { brass.chord(beat + at, chord.voiced(62, rootless: true), 0.25) } }
                for at in [0, 1.75, 2.5] { kick.hit(beat + at, boom, at == 0 ? 0.9 : 0.6) }
                for at in [1.0, 3] { snare.hit(beat + at, crack, 0.8) }
                if i % 8 == 7 { for at in [3.25, 3.5, 3.75] { snare.hit(beat + at, crack, 0.45) } }
                for k in 0..<8 { hat.hit(beat + Double(k) / 2, k == 7 && i % 2 == 1 ? open : tick, k % 2 == 0 ? 0.8 : 0.5) }
                if part == 2 || part == 5 { for k in 0..<4 { ride.hit(beat + Double(k), ping, 0.7) } }
            }
        }
        let head = "-:.5 G4 Bb4 C5:1 Eb5:.5 D5 C5 | Bb4:1.5 G4:2.5 | -:.5 A4 C5 D5:1 F5:.5 Eb5 D5 | C5:1.5 A4:2.5 | -:.5 G4 Bb4 C5:1 Eb5:.5 F5 G5 | Bb5:1 G5 F5:.5 Eb5:1.5 | C5:1 Eb5 G5 F5 | Eb5:1 D5:.5 B4:2.5"
        let bridge = "G5:2 F5:1 D5 | Bb4:3 C5:.5 D5 | F#5:1.5 F5:.5 D5:1 C5 | B4:2 Eb5 | Ab5:2 G5:1 Eb5 | D5:1.5 C5:.5 Bb4:1 G4 | Bb4:3 -:.5 D5 | F5:1 Eb5 D5 B4"
        for (part, tune) in [(1, head), (2, bridge), (3, head), (5, bridge)] { vibes.line(tune, at: Double(part) * 32) }
        return s
    }

    /// Slow synthesizers under rain.
    static func neon() -> Song {
        let s = Song(bpm: 92, beats: 160, room: Room(3.2, size: 1.3, bright: 4200))
        let pad = s.part(-9.5, wet: 0.45) { f, t, _ in Voice.saws(f, t, detune: [-14, -8, -3, 4, 9, 15], attack: 0.9, release: 1.2, resonance: 0.9) { 500 + 900 * sin(min(1, $0 / (t + 1)) * .pi) } }
        pad.effect = { $0.chorus(0.004, mix: 0.7, turns: 26) }
        let bass = s.part(-5.5, wet: 0.03) { f, t, v in Voice.saws(f, t, detune: [-4, 4], attack: 0.004, release: 0.04, resonance: 1.6) { 160 + 900 * Double(v) * exp(-$0 * 9) }.plus(Voice.ring(f, t, [(1, 0.6, 2.5)])) }
        let arp = s.part(-13, pan: -0.15, wet: 0.35) { f, t, _ in Voice.saws(f, 0.12, detune: [0, 5], attack: 0.003, release: 0.09, resonance: 2.2) { 500 + 3200 * exp(-$0 * 16) } }
        arp.effect = { $0.echo(60 / 92 * 0.75, feedback: 0.5, mix: 0.55) }
        let lead = s.part(-4, pan: 0.06, wet: 0.45) { f, t, _ in Voice.saws(f, t, detune: [-6, 6], attack: 0.12, release: 0.5, resonance: 1.1, glide: -1.2, vibrato: 0.18) { 900 + 1500 * min(1, $0 * 2.5) } }
        lead.effect = { $0.echo(60 / 92 * 0.5, feedback: 0.35, mix: 0.3) }
        let kick = s.part(-7, wet: 0.04), snare = s.part(-9, wet: 0.1), hat = s.part(-20, pan: 0.3, wet: 0.1), hum = s.part(-14, wet: 0.5) { f, t, _ in Voice.choir(f, t, vowel: [(350, 1), (900, 0.35), (2400, 0.1)], attack: 1.2, release: 1.5) }

        var gate = Room(1.6, bright: 7000)
        let dry = Voice.snare(165, decay: 0.22, wires: 0.9, bright: 1100)
        let clap = (dry + Wave(repeating: 0, count: 6000)).map { x -> Float in x + gate.step(x, x).0 * 1.4 }.prefix(Int(rate * 0.3)).map { $0 }.shaped(0.0005, 0.03)
        let boom = Voice.kick(46, punch: 120, decay: 0.42), tick = Voice.hiss(8000, 15_000, decay: 0.04)
        let verse = "F#m9 Dmaj9 Aadd9 E6", turn = "Bm9 C#m7 Dmaj9 C#7sus"
        for (part, names) in [verse, verse, verse, turn, verse].enumerated() {
            let start = Double(part) * 32
            s.chords(names, at: start, each: 8) { chord, beat, _ in
                pad.chord(beat, chord.voiced(54), 7.6, 0.7)
                if part != 1 { hum.note(beat, chord.voiced(66).last!, 7) }
                let notes = chord.voiced(66), ladder = notes + notes.map { $0 + 12 }
                let order = [0, 2, 4, 1, 3, 5, 2, 4, 6, 3, 5, 7, 4, 2, 3, 1]
                if part > 0 { for k in 0..<32 { arp.note(beat + Double(k) / 4, ladder[order[k % 16] % ladder.count], 0.2, k % 4 == 0 ? 0.9 : 0.6) } }
                if part > 0 && part < 4 { for k in 0..<16 { bass.note(beat + Double(k) / 2, chord.low(30) + (k % 8 == 3 || k % 8 == 6 ? 12 : 0), 0.42, k % 2 == 0 ? 0.9 : 0.6) } } else { bass.note(beat, chord.low(30), 7.5, 0.35) }
            }
            if part > 1 && part < 4 || part == 1 {
                for bar in 0..<8 {
                    let at = start + Double(bar) * 4
                    for step in [0, 1.5, 2.75] where step != 1.5 || bar % 2 == 1 { kick.hit(at + step, boom, step == 0 ? 0.95 : 0.7) }
                    if part > 1 { snare.hit(at + 2, clap, 0.9) }
                    for k in 0..<16 where k % 4 != 0 { hat.hit(at + Double(k) / 4, tick, k % 4 == 2 ? 0.9 : 0.5) }
                }
            }
        }
        lead.line("C#5:3 E5:1 F#5:4 | E5:3 C#5:1 A4:4 | B4:3 C#5:1 E5:4 | G#4:3 B4:1 G#4:4", at: 64)
        lead.line("D5:3 F#5:1 A5:4 | G#5:3 E5:1 C#5:4 | F#5:2 E5 C#5 A4 | B4:2 C#5:6", at: 96)
        return s
    }

    /// Wind-worn slide guitar, bowed metal and long silences.
    static func ermo() -> Song {
        let s = Song(bpm: 60, beats: 104, level: -20, room: Room(5, size: 1.5, bright: 1900))
        let drone = s.part(-9, wet: 0.3) { f, t, _ in Voice.saws(f, t, detune: [-9, 0, 7], attack: 5, release: 5, resonance: 1.1) { 150 + 110 * sin($0 * 0.38) } }
        let slide = s.part(-4, pan: 0.12, wet: 0.5, loose: 0.02) { f, t, _ in
            Voice.glided(Voice.pluck(f, t + 2.6, decay: 5.5, soft: 2100, damp: 0.42, pick: 0.09), { -1.6 * exp(-$0 * 9) + 0.16 * sin($0 * 27) * min(1, $0 * 1.2) }).driven(1.6).shaped(0.004, 0.5)
        }
        slide.effect = { $0.filter(.low, 3200); $0.tremble(420, 0.3); $0.echo(0.42, feedback: 0.3, mix: 0.22, bright: 1600) }
        let bowed = s.part(-11, pan: -0.35, wet: 0.8) { f, t, _ in Voice.metal(f, decay: 9, seed: UInt64(f)).shaped(2.4, 3) }
        let scrap = s.part(-14, wet: 0.7, loose: 0.03), boom = s.part(-10, wet: 0.8), low = s.part(-10, wet: 0.2) { f, t, _ in Voice.pluck(f, t + 1.5, decay: 5, soft: 700, damp: 0.6).plus(Voice.ring(f, t + 1, [(1, 0.6, 3)])) }

        for (at, notes) in [(0, [28, 35]), (24, [28, 34]), (48, [28, 35]), (72, [24, 31]), (88, [28, 35])] as [(Double, [Double])] { drone.chord(at, notes, at == 88 ? 17 : 25) }
        slide.line("-:4 E4:2 G4:1 A4:3 -:2 | Bb4:1 A4 G4:2 E4:4 -:4 | D4:1.5 E4:4.5 -:6 | -:4 B4:2 D5:1 B4:1.5 A4:1.5 G4:2 | E4:6 -:6 | -:4 E4:1 G4 B4:2 Bb4:1 A4:3 | C5:3 B4:1 G4:4 -:4 | G3:1 B3 E4:4 -:14", at: 0)
        low.line("E2:8 -:4 E2:4 D2 E2:8 -:4 Bb1:4 -:4 E2:8 -:4 G2:4 E2 C2:8 -:4 C2:4 D2 E2:8 -:4 -:4", at: 0)
        for (at, note) in [(9, 52), (21, 47), (33, 58), (45, 52), (57, 55), (70, 48), (83, 59), (95, 52)] as [(Double, Double)] { bowed.note(at, note, 8) }
        var r = Random(12)
        let plates = (0..<5).map { Voice.metal(Double(170 + $0 * 95), decay: 1.4, seed: UInt64($0 + 40)) }
        for k in 0..<30 { scrap.hit(Double(k) * 3.4 + Double(r.range(0, 2)), r.pick(plates), r.range(0.25, 0.9), pan: r.range(-0.8, 0.8)) }
        let hit = Voice.kick(38, punch: 40, decay: 1.3, click: 0.05)
        for at in stride(from: 0.0, to: 104, by: 8) { boom.hit(at, hit, 0.9); if at.truncatingRemainder(dividingBy: 16) == 8 { boom.hit(at + 0.7, hit, 0.4) } }
        return s
    }

    /// Lounge cha-cha for organ, marimba and wordless voices.
    static func hotel() -> Song {
        let s = Song(bpm: 124, beats: 192, room: Room(1, bright: 6000))
        let mallets = s.part(-4, pan: 0.15, wet: 0.2, loose: 0.003) { f, t, _ in Voice.marimba(f, t).plus(Voice.vibraphone(f, t * 0.4), gain: 0.4) }
        let voices = s.part(-6, pan: -0.1, wet: 0.35) { f, t, _ in Voice.choir(f, t * 0.8, vowel: [(420, 1), (820, 0.5), (2300, 0.12)], attack: 0.05, release: 0.12) }
        let organ = s.part(-9, pan: -0.3, wet: 0.15) { f, t, _ in Voice.pipe(f, t, [0.7, 0.35, 0.3, 0.12, 0, 0.1], attack: 0.006, release: 0.03, vibrato: 0.1, speed: 6.4, breath: 0) }
        let bass = s.part(-6, wet: 0.03) { f, t, _ in Voice.pluck(f, t + 0.05, decay: 1.6, soft: 600, damp: 0.55).plus(Voice.ring(f, t, [(1, 0.8, 1.2), (2, 0.2, 0.5)])) }
        let bongo = s.part(-12, pan: 0.4, wet: 0.12, loose: 0.003), guiro = s.part(-18, pan: -0.45, wet: 0.1), cow = s.part(-18, pan: 0.25, wet: 0.12), kick = s.part(-12, wet: 0.05), clap = s.part(-15, wet: 0.25)

        let a = "Cmaj7 Am7 Dm9 G13 Em7 A7b9 Dm9 G13", b = "Fmaj9 Fm6 Em7 A7b9 Dm9 G13 Cmaj7 G13"
        let high = Voice.skin(420, decay: 0.12, tone: 3400), deep = Voice.skin(300, decay: 0.2, tone: 2200), edge = Voice.skin(520, decay: 0.05, slap: 0.6, tone: 4200)
        let bell = Voice.ring(560, 0.2, [(1, 0.6, 0.22), (1.5, 0.5, 0.18), (3.2, 0.2, 0.08)]), boom = Voice.kick(56, punch: 60, decay: 0.2, click: 0.1)
        let scrape = { (n: Int) -> Wave in (0..<n).reduce(Wave()) { $0.plus(Voice.hiss(2600, 9000, decay: 0.014, seed: UInt64($1 + 3)), at: Double($1) * 0.017, gain: 0.5 + 0.5 * Float($1) / Float(n)) } }
        let (long, short) = (scrape(15), scrape(5)), hands = [0, 0.011, 0.023].reduce(Wave()) { $0.plus(Voice.hiss(1100, 6000, decay: 0.09, seed: 4), at: $1) }
        for (part, names) in [a, a, b, a, b, a].enumerated() {
            let start = Double(part) * 32
            s.chords(names, at: start) { chord, beat, i in
                let root = chord.low(36)
                for (at, up, length) in [(0, 0, 0.9), (1.5, 7, 0.9), (3, 12, 0.7)] as [(Double, Double, Double)] { bass.note(beat + at, root + up - (root + up > 52 ? 12 : 0), length, 0.8) }
                for (at, length) in [(0.5, 0.3), (1.5, 0.3), (2, 0.3), (3.5, 0.3)] { organ.chord(beat + at, chord.voiced(58, rootless: true), length, at == 2 ? 0.8 : 0.65) }
                for k in 0..<8 { bongo.hit(beat + Double(k) / 2, k == 6 ? deep : k % 2 == 0 ? high : edge, [0.9, 0.4, 0.6, 0.45, 0.8, 0.4, 0.9, 0.5][k], pan: k == 6 ? 0.25 : 0.45) }
                for (at, wave) in [(0, long), (1, short), (1.5, short), (2, long), (3, short), (3.5, short)] { guiro.hit(beat + at, wave, 0.7) }
                for k in 0..<4 { cow.hit(beat + Double(k), bell, k % 2 == 0 ? 0.8 : 0.5) }
                for at in [0.0, 2.5] { kick.hit(beat + at, boom, 0.8) }
                if part > 0 { for at in [3.0, 3.5] where i % 2 == 1 { clap.hit(beat + at, hands, 0.7) } }
            }
        }
        let head = "E5:.5 G5 - E5 C5:1 - | A4:.5 C5 - E5 D5:1 C5 | F5:.5 A5 - F5 D5:1 - | B4:.5 D5 F5 E5 D5:1 B4 | G5:.5 B5 - G5 E5:1 - | C#5:.5 E5 G5 Bb5 A5:1 G5 | F5:1 E5:.5 D5:1 C5:.5 A4:1 | D5:1 E5:.5 D5 B4:2"
        let bridge = "A5:1.5 G5:.5 E5:1 C5 | Ab5:1.5 G5:.5 F5:1 D5 | G5:1.5 E5:.5 D5:1 B4 | C#5:1 E5 G5:2 | F5:1.5 E5:.5 D5:1 A4 | B4:1 D5 F5 A5 | G5:3 -:1 | -:4"
        for part in [0, 1, 3, 5] { mallets.line(head, at: Double(part) * 32) }
        for part in [2, 4] { voices.line(bridge, at: Double(part) * 32, up: -12) }
        mallets.line(bridge, at: 128)
        voices.line("E4:4 E4 F4 F4 G4 G4 A4 B4", at: 160, 0.5)
        return s
    }

    /// Two voices, a bass and clicks sharing a single bit.
    static func espectro() -> Song {
        let s = Song(bpm: 138, beats: 192, level: -21, room: Room(0.35, size: 0.6, bright: 5000))
        let speaker = s.part(0, wet: 0.12)
        speaker.effect = { $0.filter(.high, 90); $0.filter(.low, 6800); $0.filter(.peak(4), 2200, 1.1) }
        let a = "Am F C G Am F Dm E", b = "F G Em Am F G E E"
        let head = "A4:.5 C5 E5:1 D5:.5 C5 B4 C5 | A4:1.5 F4:.5 A4:1 C5 | G4:.5 C5 E5:1 G5:.5 E5 D5 E5 | D5:1.5 B4:.5 G4:2 | A4:.5 C5 E5:1 A5:.5 G5 E5 G5 | F5:1.5 E5:.5 C5:1 A4 | D5:.5 F5 A5:1 G5:.5 F5 E5 D5 | E5:1 G#5 B5:2"
        let bridge = "C5:.5 A4 C5 F5:1.5 E5:.5 C5 | D5:.5 B4 D5 G5:1.5 F5:.5 D5 | E5:1 B4:.5 E5 G5:1 F#5:.5 G5 | A5:2 E5:1 C5 | F5:.5 C5 F5 A5:1.5 G5:.5 F5 | G5:.5 D5 G5 B5:1.5 A5:.5 G5 | G#5:.5 E5 B4 E5 G#5 B5 G#5 E5 | E5:3 -:1"
        let step = s.time(0.25)
        for (part, (names, tune)) in [(a, ""), (a, head), (b, bridge), (a, head), (b, ""), (a, head)].enumerated() {
            var melody = [Double?](repeating: nil, count: 128)
            var at = 0.0
            for (note, beats) in Note.read(tune) {
                for k in Int(at * 4)..<Int((at + beats) * 4 - (beats > 0.5 ? 1 : 0)) { melody[k] = note }
                at += beats
            }
            s.chords(names, at: Double(part) * 32) { chord, beat, bar in
                let tones = chord.voiced(64)
                for k in 0..<16 {
                    let low = chord.low(33) + [0, 0, 12, 0, 0, 12, 0, 12, 0, 0, 12, 0, 7, 0, 12, 0][k]
                    let arp = tones[(k + part) % 3]
                    var notes = [(pitch(low), 0.16), (pitch(arp + (k % 4 == 3 ? 12 : 0)), 0.05)]
                    if let note = melody[bar * 16 + k] { notes.append((pitch(note), k % 2 == 0 ? 0.11 : 0.08)) } else if part == 4 { notes.append((pitch(tones[(k / 2) % 3] + 12), 0.03)) }
                    var wave = Voice.beeper(step, notes)
                    let drum = part == 0 && bar < 4 ? 0 : k % 8 == 0 ? 1 : k % 8 == 4 ? 2 : k % 4 == 2 ? 3 : 0
                    if drum > 0 {
                        var r = Random(UInt64(k + 1))
                        var phase = 0.0
                        for i in 0..<Int(rate * [0, 0.03, 0.026, 0.005][drum]) {
                            phase += (drum == 1 ? 60 + 500 * exp(-Double(i) / 260) : 0) / rate
                            wave[i] = drum == 1 ? (phase.truncatingRemainder(dividingBy: 1) < 0.5 ? 1 : 0) : (r.chance(drum == 2 ? 0.4 : 0.25) ? 1 : 0)
                        }
                    }
                    speaker.hit(beat + Double(k) / 4, wave)
                }
            }
        }
        return s
    }

    /// Four voices of a handheld console.
    static func portatil() -> Song {
        let s = Song(bpm: 112, beats: 192, level: -20, room: Room(0.4, size: 0.6, bright: 6000))
        let lead = s.part(-4, pan: -0.12, wet: 0.07) { f, t, _ in Voice.pulse(f, t * 0.95, duty: 0.5, start: 12, step: 0.09, floor: 3, vibrato: 0.18) }
        let second = s.part(-9, pan: 0.4, wet: 0.07) { f, t, _ in Voice.pulse(f, t * 0.8, duty: 0.25, start: 9, step: 0.035) }
        let bass = s.part(-6, wet: 0) { f, t, _ in Voice.drawn(f, t * 0.9, [8, 9, 11, 12, 13, 14, 15, 15, 15, 15, 14, 13, 12, 11, 9, 8, 7, 6, 4, 3, 2, 1, 0, 0, 0, 0, 1, 2, 3, 4, 6, 7]) }
        let beat = s.part(-16, wet: 0.03)
        for part in [lead, second, bass, beat] { part.effect = { $0.filter(.low, 9500); $0.filter(.high, 70) } }

        let a = "G Em Am D G C D7 G", b = "C D Bm Em C D G D7", c = "Em Bm C G Am Em C D7"
        let head = "B4:1 D5 G5:1.5 F#5:.5 | E5:1 D5 B4:2 | C5:1 E5 A5:1.5 G5:.5 | F#5:1 E5 D5:2 | B4:1 D5 G5:1.5 A5:.5 | B5:1 A5 G5 E5 | D5:1 C5:.5 B4 A4:1 D5 | G4:3 -:1"
        let bridge = "E5:1.5 D5:.5 C5:1 E5 | F#5:1.5 E5:.5 D5:1 F#5 | G5:1.5 F#5:.5 D5:1 B4 | E5:3 -:1 | C5:.5 D5 E5:1 G5 E5 | A5:1.5 G5:.5 F#5:1 D5 | G5:1 B5 A5 G5 | A5:3 -:1"
        let quiet = "B5:2 G5:1 E5 | D5:3 F#5:1 | E5:2 G5:1 C6 | B5:3 -:1 | A5:2 E5:1 C5 | B4:2 E5 | G5:1 E5 C5 E5 | F#5:2 A5"
        let thump = Voice.crackle(1400, 0.07, start: 13, step: 0.006), hat = Voice.crackle(24_000, 0.03, start: 7, step: 0.005), snap = Voice.crackle(7000, 0.12, start: 11, step: 0.011)
        for (part, (names, tune)) in [(a, head), (a, head), (b, bridge), (a, head), (c, quiet), (b, bridge)].enumerated() {
            let start = Double(part) * 32
            lead.line(tune, at: start, 0.8)
            s.chords(names, at: start) { chord, at, i in
                let root = chord.low(40), notes = chord.voiced(62)
                if part == 4 { bass.note(at, root, 2); bass.note(at + 2, root + 7, 2) } else { for (k, up) in [0, 12, 7, 12].enumerated() { bass.note(at + Double(k), root + Double(up), k == 0 ? 1 : 0.6) } }
                let order = part == 4 ? [0, 1, 2, 1] : [0, 2, 1, 2]
                if part > 0 { for k in 0..<8 { second.note(at + Double(k) / 2, notes[order[k % 4]] + (part == 5 ? 12 : 0), 0.5) } }
                if part > 0 && part != 4 {
                    for k in 0..<8 { beat.hit(at + Double(k) / 2, k % 4 == 0 ? thump : k % 4 == 2 ? snap : hat, k % 2 == 0 ? 0.8 : 0.5) }
                    if i == 7 { for k in 0..<4 { beat.hit(at + 3 + Double(k) / 4, snap, 0.4 + Float(k) * 0.1) } }
                }
            }
        }
        return s
    }

    /// Tango for an upright piano, heard through a horn.
    static func nanquim() -> Song {
        let s = Song(bpm: 78, beats: 128, room: Room(1.1, bright: 3000))
        let right = s.part(-3.5, pan: 0.08, wet: 0.16, loose: 0.007) { Voice.piano($0, $1, $2, upright: 5) }
        let left = s.part(-7.5, pan: -0.08, wet: 0.14, loose: 0.006) { Voice.piano($0, $1, $2, upright: 5) }
        let disc = s.part(-27, wet: 0)
        s.finish = { tape in
            // A turntable that drags a little, inside the narrow band of a horn.
            let (old, n) = (tape, Double(tape.count))
            for i in 0..<tape.count {
                let at = Double(i) + 34 * sin(2 * .pi * 124 * Double(i) / n) + 12 * sin(2 * .pi * 311 * Double(i) / n) + n
                let k = Int(at)
                let f = Float(at - Double(k))
                tape.left[i] = old.left[k % tape.count] * (1 - f) + old.left[(k + 1) % tape.count] * f
                tape.right[i] = old.right[k % tape.count] * (1 - f) + old.right[(k + 1) % tape.count] * f
            }
            tape.filter(.high, 130)
            tape.filter(.low, 5200)
            tape.filter(.peak(4), 1500, 0.9)
        }
        let a = "Am E7 E7 Am A7 Dm Am/C E7 Am E7 E7 A7 Dm Am/E E7 Am", b = "C G7 G7 C C7 F D7 G7 C G7 E7 Am F C G7 C"
        let tune = "A4:.25 C5:.5 E5:.25 A5:.5 G#5 | B5:.25 G#5:.5 E5:.25 D5:1 | G#4:.25 B4:.5 D5:.25 F5:.5 E5 |"
        let first = tune + "E5:.25 C5:.5 B4:.25 A4:1 | C#5:.25 E5:.5 G5:.25 Bb5:.5 A5 | A5:.25 F5:.5 E5:.25 D5:1 | C5:.25 B4 C5 E5 A5 E5 C5 A4 | G#5:1 E5:.5 - |" + tune
            + "G5:.25 E5:.5 C#5:.25 A4:1 | D5:.25 F5 A5 D6 C6 A5 F5 D5 | E5:.25 A5:.5 C6:.25 B5:.5 A5 | G#5:.25 B5 D6 B5 G#5 E5 F#5 G#5 | A5:.5 E5 A4:1"
        let second = "G5:.25 E5:.5 G5:.25 C6:.5 B5 | A5:.25 F5:.5 D5:.25 B4:1 | B4:.25 D5:.5 F5:.25 A5:.5 G5 | E5:1.5 -:.5 | Bb5:.25 G5:.5 E5:.25 C5:.5 D5:.25 E5 | F5:.25 A5:.5 C6:.25 A5:1 | F#5:.25 A5:.5 C6:.25 D6:.5 C6 | B5:1 G5:.5 F5 |"
            + "G5:.25 E5:.5 G5:.25 C6:.5 B5 | A5:.25 F5:.5 D5:.25 B4:1 | G#5:.25 B5:.5 D6:.25 C6 B5 G#5 E5 | A5:1.5 E5:.5 | F5:.25 A5 C6 F6 E6 C6 A5 F5 | G5:.25 C6:.5 E6:.25 D6:.5 C6 | B5:.25 D6 F6 D6 B5 G5 A5 B5 | C6:1 E5:.5 G#5"
        for (part, (names, melody)) in [(a, first), (a, first), (b, second), (a, first)].enumerated() {
            let start = Double(part) * 32
            right.line(melody, at: start, part == 3 ? 0.9 : 0.8)
            if part == 1 || part == 3 { right.line(melody, at: start, up: 12, 0.4) }
            s.chords(names, at: start, each: 2) { chord, beat, i in
                let root = chord.low(36), notes = chord.voiced(54)
                left.note(beat, root, 0.8, 0.85)
                left.note(beat, root + 12, 0.7, 0.5)
                for (at, v) in [(0.75, 0.5), (1, 0.6), (1.5, 0.55)] as [(Double, Float)] { left.chord(beat + at, i % 4 == 3 && at == 1.5 ? [root + 7] : notes, at == 0.75 ? 0.22 : 0.4, v) }
            }
        }
        var r = Random(5)
        for _ in 0..<900 { disc.hit(Double(r.range(0, 128)), Voice.hiss(900, 5000, decay: Double(r.range(0.001, 0.005)), seed: r.bits()), r.range(0.1, 1), pan: r.range(-0.2, 0.2)) }
        disc.hit(0, Voice.noise(98.46, seed: 77).filtered(.band, 3000, 0.5), 0.05)
        return s
    }
}

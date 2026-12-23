import Foundation

/// Instruments. Each makes one note as a wave with a level near one.
enum Voice {
    private static func size(_ seconds: Double) -> Int { max(1, Int(seconds * rate)) }

    static func noise(_ seconds: Double, seed: UInt64 = 1) -> Wave {
        var r = Random(seed)
        return (0..<size(seconds)).map { _ in r.range(-1, 1) }
    }

    /// Plucked string. `soft` dulls the attack, `decay` is the time to fall by 60 dB.
    static func pluck(_ f: Double, _ seconds: Double, decay: Double, soft: Double, damp: Float = 0.4, pick: Double = 0.18, bend: Double = 0, seed: UInt64 = 3) -> Wave {
        let n = size(seconds)
        let period = rate / f
        let whole = max(2, Int(period - Double(damp) - 0.3))
        let fraction = Float(period - Double(damp) - Double(whole))
        let c = (1 - fraction) / (1 + fraction)
        let loss = Float(pow(10, -3 / (decay * f)))
        var burst = noise(Double(whole + 8) / rate, seed: seed &+ UInt64(f * 10)).filtered(.low, soft)
        let mean = burst.reduce(0, +) / Float(burst.count)
        burst = burst.map { $0 - mean }
        let comb = max(1, Int(Double(whole) * pick))
        var line = (0..<whole).map { burst[$0] - (burst[($0 + whole - comb) % whole]) * 0.9 }
        let top = max(0.001, line.reduce(0) { max($0, abs($1)) })
        line = line.map { $0 / top }
        var out = Wave(repeating: 0, count: n)
        var (head, last, ax, ay) = (0, Float(0), Float(0), Float(0))
        for i in 0..<n {
            let x = line[head]
            out[i] = x
            let y = ((1 - damp) * x + damp * last) * loss
            last = x
            let z = c * (y - ay) + ax
            (ax, ay) = (y, z)
            line[head] = z
            head = head + 1 == whole ? 0 : head + 1
        }
        if bend != 0 { out = glided(out) { bend * exp(-$0 * 7) } }
        return out.shaped(0.0008, min(0.06, seconds * 0.3))
    }

    /// Reads a wave at a speed that moves by semitones over time.
    static func glided(_ wave: Wave, _ semitones: (Double) -> Double) -> Wave {
        var out = Wave()
        out.reserveCapacity(wave.count)
        var at = 0.0
        while at < Double(wave.count - 2) && out.count < wave.count {
            let k = Int(at)
            let f = Float(at - Double(k))
            out.append(wave[k] * (1 - f) + wave[k + 1] * f)
            at += pow(2, semitones(Double(out.count) / rate) / 12)
        }
        return out
    }

    /// Sum of decaying sines: ratio to the note, level and time to fall by 60 dB.
    static func ring(_ f: Double, _ seconds: Double, _ partials: [(Double, Double, Double)], attack: Double = 0.001) -> Wave {
        var out = Wave(repeating: 0, count: size(seconds))
        for (i, (ratio, level, decay)) in partials.enumerated() where f * ratio < 18_000 {
            let w = 2 * Double.pi * f * ratio / rate
            let fall = pow(10, -3 / (decay * rate))
            let (c, s) = (cos(w) * fall, sin(w) * fall)
            let phase = Double(i) * 1.7
            var (x, y) = (sin(phase) * level, cos(phase) * level)
            for k in out.indices {
                out[k] += Float(x)
                (x, y) = (x * c + y * s, y * c - x * s)
            }
        }
        return out.shaped(attack, min(0.05, seconds * 0.3))
    }

    static func piano(_ f: Double, _ seconds: Double, _ velocity: Float, upright: Double = 0) -> Wave {
        let stiff = 0.00035 * pow(f / 261, 1.3)
        let hold = 9 * pow(261 / f, 0.75)
        let bright = 1.15 + (1 - Double(velocity)) * 0.9 + max(0, log2(f / 261)) * 0.25
        var partials: [(Double, Double, Double)] = []
        for k in 1...22 {
            let k = Double(k)
            let level = pow(k, -bright) * (0.25 + abs(sin(.pi * k / 7.6))) * 0.4
            for cents in [-0.5 - upright, 0.7 + upright * 0.8] {
                partials.append((k * sqrt(1 + stiff * k * k) * pow(2, cents / 1200), level, hold / (1 + k * 0.32)))
            }
        }
        let knock = noise(0.03, seed: 11).filtered(.low, 900).shaped(0.001, 0.028)
        return ring(f, seconds + 0.12, partials, attack: 0.0015).shaped(0.001, 0.12).plus(knock, gain: 0.3 * velocity)
    }

    /// Sine bent by another sine. The bend fades at its own pace.
    static func fm(_ f: Double, _ seconds: Double, ratio: Double, index: Double, fade: Double, decay: Double, attack: Double = 0.002, release: Double = 0.08, sustain: Double = 0) -> Wave {
        let n = size(seconds + release)
        var out = Wave(repeating: 0, count: n)
        for i in 0..<n {
            let t = Double(i) / rate
            let bend = index * (0.15 + 0.85 * exp(-t / fade))
            out[i] = Float(sin(2 * .pi * f * t + bend * sin(2 * .pi * f * ratio * t)) * (sustain + (1 - sustain) * exp(-t * 6.9 / decay)))
        }
        return out.shaped(attack, release)
    }

    static func rhodes(_ f: Double, _ seconds: Double, _ velocity: Float) -> Wave {
        fm(f, seconds, ratio: 1, index: 0.5 + Double(velocity) * 1.1, fade: 0.9, decay: 4.5).plus(fm(f, min(seconds, 0.5), ratio: 14, index: 0.6, fade: 0.05, decay: 0.35), gain: 0.16 * velocity)
    }

    static func vibraphone(_ f: Double, _ seconds: Double) -> Wave { ring(f, seconds + 1.4, [(1, 0.8, 3.8), (4, 0.22, 1.1), (10, 0.06, 0.25)]) }
    static func glockenspiel(_ f: Double, _ seconds: Double) -> Wave { ring(f, 1.6, [(1, 0.7, 1.7), (2.76, 0.3, 0.7), (5.4, 0.16, 0.3), (8.9, 0.05, 0.12)]) }
    static func marimba(_ f: Double, _ seconds: Double) -> Wave { ring(f, 0.7, [(1, 0.9, 0.7), (3.93, 0.25, 0.16), (9.4, 0.08, 0.06)]) }
    static func bell(_ f: Double, _ seconds: Double, decay: Double = 6) -> Wave {
        ring(f, seconds, [(0.5, 0.35, decay * 1.2), (1, 0.5, decay), (1.19, 0.3, decay * 0.8), (1.5, 0.2, decay * 0.6), (2, 0.4, decay * 0.5), (2.51, 0.16, decay * 0.35), (3.01, 0.14, decay * 0.3), (4.17, 0.1, decay * 0.2), (5.43, 0.06, decay * 0.14)])
    }

    /// Held tone made of harmonics, with a puff of air at the start.
    static func pipe(_ f: Double, _ seconds: Double, _ harmonics: [Double], attack: Double = 0.03, release: Double = 0.06, vibrato: Double = 0, speed: Double = 5.4, breath: Float = 0.05) -> Wave {
        let n = size(seconds + release)
        var out = Wave(repeating: 0, count: n)
        var phase = 0.0
        let live = harmonics.enumerated().filter { f * Double($0.offset + 1) < 16_000 && $0.element != 0 }
        for i in 0..<n {
            let t = Double(i) / rate
            phase += f * pow(2, vibrato * sin(2 * .pi * speed * t) * min(1, t * 2.5) / 12) / rate
            phase -= phase.rounded(.down)
            var x = 0.0
            for (k, level) in live { x += level * sin(2 * .pi * phase * Double(k + 1)) }
            out[i] = Float(x)
        }
        if breath > 0 { out = out.plus(noise(seconds, seed: UInt64(f)).filtered(.band, min(9000, f * 2.2), 1.2).shaped(0.005, seconds * 0.8), gain: breath * 3) }
        return out.shaped(attack, release)
    }

    /// Stack of sawtooths under a moving lowpass.
    static func saws(_ f: Double, _ seconds: Double, detune: [Double] = [-7, 0, 6], attack: Double = 0.01, release: Double = 0.15, resonance: Double = 0.9, glide: Double = 0, vibrato: Double = 0, cutoff: (Double) -> Double) -> Wave {
        let n = size(seconds + release)
        var out = Wave(repeating: 0, count: n)
        var phases = detune.enumerated().map { (Double($0.offset) * 0.37 + 0.11).truncatingRemainder(dividingBy: 1) }
        let steps = detune.map { f * pow(2, $0 / 1200) / rate }
        var sweep = Sweep()
        let damping = Float(1 / resonance)
        var frequency = cutoff(0)
        for i in 0..<n {
            let t = Double(i) / rate
            let bend = glide == 0 && vibrato == 0 ? 1 : pow(2, (glide * exp(-t * 11) + vibrato * sin(2 * .pi * 5.1 * t) * min(1, t * 1.6)) / 12)
            var x = 0.0
            for k in phases.indices {
                let step = steps[k] * bend
                phases[k] += step
                if phases[k] >= 1 { phases[k] -= 1 }
                let p = phases[k]
                x += 2 * p - 1
                // Rounds the jump so that it does not alias.
                if p < step { let q = p / step - 1; x += q * q } else if p > 1 - step { let q = (p - 1) / step + 1; x -= q * q }
            }
            if i % 16 == 0 { frequency = cutoff(t) }
            out[i] = sweep.step(Float(x / Double(phases.count)), frequency, damping)
        }
        return out.shaped(attack, release)
    }

    /// Several singers on one vowel.
    static func choir(_ f: Double, _ seconds: Double, vowel: [(Double, Double)] = [(610, 1), (1000, 0.5), (2600, 0.18), (3300, 0.1)], attack: Double = 0.5, release: Double = 0.9) -> Wave {
        let raw = saws(f, seconds, detune: [-13, -6, 2, 9, 15], attack: attack, release: release, resonance: 0.7, vibrato: 0.12) { _ in 5200 }
        var out = Wave(repeating: 0, count: raw.count)
        for (center, level) in vowel { out = out.plus(raw.filtered(.band, center, 7), gain: Float(level) * 3) }
        return out.plus(raw.filtered(.low, 380), gain: 0.5)
    }

    static func bow(_ f: Double, _ seconds: Double, bright: Double = 1500, attack: Double = 0.18, release: Double = 0.3) -> Wave {
        saws(f, seconds, detune: [-3, 3], attack: attack, release: release, resonance: 0.7, vibrato: 0.16) { bright * (0.6 + 0.4 * min(1, $0 * 3)) }
            .filtered(.peak(5), 420, 1.4).filtered(.high, f * 0.8)
    }

    // MARK: Percussion

    static func kick(_ f: Double = 50, punch: Double = 110, decay: Double = 0.35, click: Float = 0.25) -> Wave {
        let n = size(decay * 1.4)
        var phase = 0.0
        let body = (0..<n).map { i -> Float in
            let t = Double(i) / rate
            phase += (f + punch * exp(-t * 38)) / rate
            return Float(sin(2 * .pi * phase) * exp(-t * 5.5 / decay))
        }
        return body.plus(noise(0.008, seed: 5).filtered(.high, 1500).shaped(0.0002, 0.007), gain: click).shaped(0.0008, 0.02)
    }

    /// Tuned drumhead: tone that sinks a little, plus the slap of the hand.
    static func skin(_ f: Double, decay: Double, bend: Double = 0.4, slap: Float = 0.3, tone: Double = 2500) -> Wave {
        let n = size(decay * 1.3)
        var (a, b) = (0.0, 0.0)
        let body = (0..<n).map { i -> Float in
            let t = Double(i) / rate
            let now = f * (1 + bend * exp(-t * 45)) / rate
            a += now
            b += now * 1.59
            return Float(sin(2 * .pi * a) * exp(-t * 6 / decay) + 0.35 * sin(2 * .pi * b) * exp(-t * 14 / decay))
        }
        return body.plus(noise(0.03, seed: UInt64(f)).filtered(.band, tone, 1).shaped(0.0004, 0.028), gain: slap * 2).shaped(0.0006, 0.02)
    }

    static func snare(_ f: Double = 190, decay: Double = 0.18, wires: Float = 0.7, bright: Double = 1800) -> Wave {
        skin(f, decay: decay * 0.7, slap: 0.1).plus(noise(decay * 1.3, seed: 21).filtered(.high, bright).filtered(.low, 9000).enumerated().map { $1 * expf(-Float($0) / Float(rate * decay * 0.3)) }, gain: wires)
    }

    /// Short breath of noise: hats, shakers, brushes.
    static func hiss(_ low: Double, _ high: Double, decay: Double, attack: Double = 0.001, seed: UInt64 = 31) -> Wave {
        noise(decay * 1.6, seed: seed).filtered(.high, low).filtered(.high, low).filtered(.low, high).enumerated().map { $1 * expf(-Float($0) / Float(rate * decay * 0.32)) }.shaped(attack, 0.01)
    }

    static func metal(_ f: Double, decay: Double, seed: UInt64) -> Wave {
        var r = Random(seed)
        let partials = (0..<11).map { k in (Double(1 + Float(k) * r.range(0.55, 1.35)), Double(r.range(0.1, 0.4)) / (1 + Double(k) * 0.12), decay * Double(r.range(0.25, 1))) }
        return ring(f, decay * 1.1, partials)
    }

    static func wood(_ f: Double, decay: Double = 0.07) -> Wave { ring(f, decay * 1.5, [(1, 0.8, decay), (2.57, 0.35, decay * 0.5), (4.3, 0.12, decay * 0.3)]).plus(noise(0.004, seed: 9).filtered(.high, 2000), gain: 0.15) }

    // MARK: Chips

    /// Pulse wave of a handheld console, with sixteen steps of level.
    static func pulse(_ f: Double, _ seconds: Double, duty: Double, start: Double = 12, step: Double = 0.06, floor: Double = 0, vibrato: Double = 0) -> Wave {
        let n = size(seconds)
        var phase = 0.0
        return (0..<n).map { i in
            let t = Double(i) / rate
            let now = f * pow(2, vibrato * sin(2 * .pi * 6 * t) * (t > 0.18 ? 1 : 0) / 12) / rate
            phase += now
            phase -= phase.rounded(.down)
            var x = phase < duty ? 1.0 : -1
            if phase < now { let q = phase / now - 1; x -= q * q } else if phase > 1 - now { let q = (phase - 1) / now + 1; x += q * q }
            let edge = phase - duty + (phase < duty ? 1 : 0)
            if edge < now { let q = edge / now - 1; x += q * q } else if edge > 1 - now { let q = (edge - 1) / now + 1; x -= q * q }
            return Float((x - (2 * duty - 1)) * max(floor, start - (t / step).rounded(.down)) / 15)
        }.shaped(0.0004, 0.002)
    }

    /// Thirty-two drawn steps of four bits, played over and over.
    static func drawn(_ f: Double, _ seconds: Double, _ steps: [Int]) -> Wave {
        var phase = 0.0
        return (0..<size(seconds)).map { _ in
            phase += f / rate
            phase -= phase.rounded(.down)
            return Float(steps[Int(phase * Double(steps.count))]) / 7.5 - 1
        }.filtered(.low, 9000).shaped(0.001, 0.004)
    }

    /// Noise of a shift register, clocked at `f`.
    static func crackle(_ f: Double, _ seconds: Double, start: Double = 12, step: Double = 0.02, short: Bool = false) -> Wave {
        var (register, phase, level) = (0x7FFF, 0.0, Float(1))
        return (0..<size(seconds)).map { i in
            phase += f / rate
            while phase >= 1 {
                phase -= 1
                let bit = (register ^ (register >> 1)) & 1
                register = (register >> 1) | (bit << 14)
                if short { register = (register & ~0x40) | (bit << 6) }
                level = register & 1 == 1 ? 1 : -1
            }
            return level * Float(max(0, start - (Double(i) / rate / step).rounded(.down)) / 15)
        }.filtered(.low, 11_000).shaped(0.0004, 0.002)
    }

    /// One bit that several notes share: it is up while any of their short pulses is up.
    static func beeper(_ seconds: Double, _ notes: [(f: Double, width: Double)]) -> Wave {
        let over = 8
        var phases = notes.map { _ in 0.0 }
        return (0..<size(seconds)).map { _ in
            var up = 0
            for _ in 0..<over {
                var any = false
                for k in notes.indices {
                    phases[k] += notes[k].f / (rate * Double(over))
                    if phases[k] >= 1 { phases[k] -= 1 }
                    if phases[k] < notes[k].width { any = true }
                }
                if any { up += 1 }
            }
            return Float(up) / Float(over)
        }
    }
}

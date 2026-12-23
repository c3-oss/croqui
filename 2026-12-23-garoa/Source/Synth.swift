import Foundation

/// Every sound is made and played at this rate.
let rate = 48_000.0

typealias Wave = [Float]

func pitch(_ note: Double) -> Double { 440 * pow(2, (note - 69) / 12) }
func decibels(_ x: Double) -> Float { Float(pow(10, x / 20)) }

/// Second-order filter.
struct Filter {
    enum Kind { case low, high, band, peak(Double) }

    private var b0: Float = 1, b1: Float = 0, b2: Float = 0, a1: Float = 0, a2: Float = 0
    private var z1: Float = 0, z2: Float = 0

    init(_ kind: Kind, _ f: Double, _ q: Double = 0.707) {
        let w = 2 * Double.pi * min(f, rate * 0.45) / rate
        let (c, alpha) = (cos(w), sin(w) / (2 * q))
        var (n0, n1, n2, d0, d2) = (0.0, 0.0, 0.0, 1 + alpha, 1 - alpha)
        switch kind {
        case .low: (n0, n1, n2) = ((1 - c) / 2, 1 - c, (1 - c) / 2)
        case .high: (n0, n1, n2) = ((1 + c) / 2, -(1 + c), (1 + c) / 2)
        case .band: (n0, n1, n2) = (alpha, 0, -alpha)
        case .peak(let gain):
            let a = pow(10, gain / 40)
            (n0, n1, n2, d0, d2) = (1 + alpha * a, -2 * c, 1 - alpha * a, 1 + alpha / a, 1 - alpha / a)
        }
        (b0, b1, b2, a1, a2) = (Float(n0 / d0), Float(n1 / d0), Float(n2 / d0), Float(-2 * c / d0), Float(d2 / d0))
    }

    /// Filter with given coefficients.
    init(_ b: (Double, Double, Double), _ a: (Double, Double)) {
        (b0, b1, b2, a1, a2) = (Float(b.0), Float(b.1), Float(b.2), Float(a.0), Float(a.1))
    }

    mutating func step(_ x: Float) -> Float {
        let y = b0 * x + z1
        z1 = b1 * x - a1 * y + z2
        z2 = b2 * x - a2 * y
        return y
    }
}

/// Lowpass whose cutoff can change at every sample.
struct Sweep {
    private var s1: Float = 0, s2: Float = 0

    mutating func step(_ x: Float, _ cutoff: Double, _ damping: Float) -> Float {
        let g = Float(tan(Double.pi * min(cutoff, 20_000) / rate))
        let h = 1 / (1 + g * (g + damping))
        let v1 = h * (s1 + g * (x - s2))
        let v2 = s2 + g * v1
        s1 = 2 * v1 - s1
        s2 = 2 * v2 - s2
        return v2
    }
}

extension Array where Element == Float {
    func filtered(_ kind: Filter.Kind, _ f: Double, _ q: Double = 0.707) -> Wave {
        var filter = Filter(kind, f, q)
        return map { filter.step($0) }
    }

    func gained(_ gain: Float) -> Wave { map { $0 * gain } }

    /// Adds another wave, starting at a time in seconds.
    func plus(_ other: Wave, at time: Double = 0, gain: Float = 1) -> Wave {
        let start = Int(time * rate)
        var out = self
        if out.count < start + other.count { out += Wave(repeating: 0, count: start + other.count - out.count) }
        for (i, x) in other.enumerated() { out[start + i] += x * gain }
        return out
    }

    /// Linear attack and release, in seconds.
    func shaped(_ attack: Double, _ release: Double) -> Wave {
        let (a, r) = (Swift.max(1, Int(attack * rate)), Swift.max(1, Int(release * rate)))
        var out = self
        for i in 0..<Swift.min(a, count) { out[i] *= Float(i) / Float(a) }
        for i in 0..<Swift.min(r, count) { out[count - 1 - i] *= Float(i) / Float(r) }
        return out
    }

    /// Rounds off what passes a level of one.
    func driven(_ amount: Float) -> Wave { map { tanhf($0 * amount) / tanhf(amount) } }
}

/// Echoes of a room as eight delay lines that feed each other.
struct Room {
    private static let lengths = [1423, 1777, 1987, 2243, 2539, 2801, 3089, 3389]
    private var lines: [Wave]
    private var heads = [Int](repeating: 0, count: 8)
    private var dull = Wave(repeating: 0, count: 8)
    private var gains: Wave
    private var spread: [(line: Wave, head: Int)]
    private let damp: Float

    /// `seconds` until the sound falls by 60 dB. `bright` is the frequency where the walls begin to absorb.
    init(_ seconds: Double, size: Double = 1, bright: Double = 5000) {
        let counts = Room.lengths.map { Int(Double($0) * size) }
        lines = counts.map { Wave(repeating: 0, count: $0) }
        gains = counts.map { Float(pow(10, -3 * Double($0) / (seconds * rate))) }
        spread = [229, 373, 607].map { (Wave(repeating: 0, count: Int(Double($0) * size)), 0) }
        damp = Float(1 - exp(-2 * Double.pi * bright / rate))
    }

    mutating func step(_ l: Float, _ r: Float) -> (Float, Float) {
        var x = (l + r) * 0.5
        for i in spread.indices {
            let old = spread[i].line[spread[i].head]
            let next = x - 0.6 * old
            spread[i].line[spread[i].head] = next
            spread[i].head = spread[i].head + 1 == spread[i].line.count ? 0 : spread[i].head + 1
            x = old + 0.6 * next
        }
        var taps = SIMD8<Float>()
        for i in 0..<8 {
            dull[i] += (lines[i][heads[i]] * gains[i] - dull[i]) * damp
            taps[i] = dull[i]
        }
        let sum = taps.sum() * 0.25
        for i in 0..<8 {
            lines[i][heads[i]] = x + (i % 2 == 0 ? l : r) * 0.4 + taps[i] - sum
            heads[i] = heads[i] + 1 == lines[i].count ? 0 : heads[i] + 1
        }
        let (left, right) = ((taps[0] - taps[2] + taps[4] - taps[6]) * 0.5, (taps[1] - taps[3] + taps[5] - taps[7]) * 0.5)
        return (left * 0.8 + right * 0.2, right * 0.8 + left * 0.2)
    }
}

/// Stereo loop. What runs past its end comes back at its start.
struct Tape {
    var left, right: Wave
    var count: Int { left.count }

    init(_ seconds: Double) {
        left = Wave(repeating: 0, count: Int((seconds * rate).rounded()))
        right = left
    }

    /// Places a sound. `pan` runs from −1 on the left to 1 on the right.
    mutating func add(_ wave: Wave, at time: Double, gain: Float = 1, pan: Float = 0) {
        let angle = (pan + 1) * .pi / 4
        let (l, r) = (cosf(angle) * 1.414 * gain, sinf(angle) * 1.414 * gain)
        var i = Int((time * rate).rounded()) % count
        if i < 0 { i += count }
        for x in wave {
            left[i] += x * l
            right[i] += x * r
            i = i + 1 == count ? 0 : i + 1
        }
    }

    mutating func add(_ other: Tape, gain: Float) {
        for i in 0..<count {
            left[i] += other.left[i] * gain
            right[i] += other.right[i] * gain
        }
    }

    /// Runs an effect over two laps and keeps the second, so its tail crosses the seam.
    mutating func pass(_ effect: (Float, Float) -> (Float, Float)) {
        for i in 0..<count { _ = effect(left[i], right[i]) }
        for i in 0..<count { (left[i], right[i]) = effect(left[i], right[i]) }
    }

    mutating func filter(_ kind: Filter.Kind, _ f: Double, _ q: Double = 0.707) {
        var (a, b) = (Filter(kind, f, q), Filter(kind, f, q))
        pass { (a.step($0), b.step($1)) }
    }

    mutating func gain(_ x: Float) {
        for i in 0..<count {
            left[i] *= x
            right[i] *= x
        }
    }

    /// Repeats that cross from side to side.
    mutating func echo(_ seconds: Double, feedback: Float, mix: Float, bright: Double = 3000) {
        let n = Int(seconds * rate)
        var (a, b) = (Wave(repeating: 0, count: n), Wave(repeating: 0, count: n))
        var (la, lb) = (Filter(.low, bright), Filter(.low, bright))
        var i = 0
        pass { l, r in
            let (x, y) = (a[i], b[i])
            a[i] = la.step((l + r) * 0.5 + y * feedback)
            b[i] = lb.step(x * feedback)
            i = i + 1 == n ? 0 : i + 1
            return (l + x * mix, r + y * mix)
        }
    }

    /// Two copies that drift apart by a few milliseconds.
    mutating func chorus(_ depth: Double = 0.0025, mix: Float = 0.5, turns: Int = 40) {
        let dry = self
        let n = Double(count)
        for i in 0..<count {
            let swing = sin(2 * .pi * Double(turns) * Double(i) / n)
            for side in 0...1 {
                let back = (0.012 + depth * (side == 0 ? swing : -swing)) * rate
                let at = Double(i) - back + n
                let k = Int(at)
                let f = Float(at - Double(k))
                let (p, q) = (k % count, (k + 1) % count)
                if side == 0 { left[i] += ((dry.left[p] * (1 - f) + dry.left[q] * f)) * mix } else { right[i] += ((dry.right[p] * (1 - f) + dry.right[q] * f)) * mix }
            }
        }
    }

    /// Slow waves in the level, a whole number of them in the loop.
    mutating func tremble(_ turns: Int, _ depth: Float, wide: Bool = false) {
        for i in 0..<count {
            let s = sinf(2 * .pi * Float((Double(turns) * Double(i) / Double(count)).truncatingRemainder(dividingBy: 1)))
            left[i] *= 1 - depth * (0.5 + 0.5 * s)
            right[i] *= 1 - depth * (0.5 + 0.5 * (wide ? -s : s))
        }
    }

    /// Loudness in LUFS. Silent stretches do not count.
    var loudness: Double {
        var filters = (0..<2).map { _ in
            (Filter((1.53512485958697, -2.69169618940638, 1.19839281085285), (-1.69065929318241, 0.73248077421585)), Filter((1, -2, 1), (-1.99004745483398, 0.99007225036621)))
        }
        let step = Int(rate / 10)
        var parts: [Double] = []
        var sum = 0.0
        for i in 0..<count {
            let l = filters[0].1.step(filters[0].0.step(left[i]))
            let r = filters[1].1.step(filters[1].0.step(right[i]))
            sum += Double(l * l + r * r)
            if (i + 1) % step == 0 {
                parts.append(sum / Double(step))
                sum = 0
            }
        }
        let blocks = parts.indices.map { i in (0..<4).reduce(0) { $0 + parts[(i + $1) % parts.count] } / 4 }
        let level = { (x: Double) in -0.691 + 10 * log10(max(x, 1e-12)) }
        let heard = blocks.filter { level($0) > -70 }
        guard !heard.isEmpty else { return -120 }
        let gate = level(heard.reduce(0, +) / Double(heard.count)) - 10
        let loud = heard.filter { level($0) > gate }
        return level(loud.reduce(0, +) / Double(loud.count))
    }

    var peak: Float { max(left.reduce(0) { max($0, abs($1)) }, right.reduce(0) { max($0, abs($1)) }) }

    /// Brings the loop to a loudness and bends the peaks under the ceiling.
    mutating func master(_ loudness: Double) {
        filter(.high, 28)
        let bend = { (x: Float) -> Float in
            let a = abs(x)
            return a < 0.6 ? x : (x < 0 ? -1 : 1) * (0.6 + 0.28 * tanhf((a - 0.6) / 0.28))
        }
        for _ in 0..<2 {
            gain(decibels(loudness - self.loudness))
            for i in 0..<count { (left[i], right[i]) = (bend(left[i]), bend(right[i])) }
        }
    }
}

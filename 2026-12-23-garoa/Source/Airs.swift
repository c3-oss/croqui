import Foundation

/// The sounds of each place, by day and by night.
enum Airs {
    private static func place(_ room: Room, seconds: Double = 40, level: Double = -30) -> Song { Song(bpm: 60, beats: seconds, level: level, room: room) }

    /// Calls the body at times spread over the loop, each one somewhere in its own share.
    private static func scatter(_ count: Int, _ r: inout Random, over seconds: Double = 40, _ body: (Double, inout Random) -> Void) {
        let share = seconds / Double(count)
        for k in 0..<count { body((Double(k) + Double(r.range(0.1, 0.9))) * share, &r) }
    }

    /// Avenue under the windows: buses, motorcycles in a hurry and the birds of the park.
    static func garoa(_ night: Bool) -> Song {
        let s = place(Room(1.6, size: 1.2, bright: 2600))
        var r = Random(night ? 102 : 101)
        let wash = s.part(night ? -9 : -7, wet: 0.1), road = s.part(-7, wet: 0.2), horns = s.part(-15, wet: 0.7)
        road.effect = { $0.filter(.high, 85) }
        let drift = Drift(40, seed: 4, fastest: 7)
        for side in [Float(-0.8), 0.8] {
            wash.hit(0, Noises.bed(40, seed: side < 0 ? 5 : 6, level: { 0.8 + 0.2 * drift($0) }) { $0.filtered(.high, 130).filtered(.low, 460).plus($0.filtered(.band, 1100, 0.5), gain: 0.3) }, pan: side)
        }
        for (at, seconds, kind) in night ? [(3, 9, 0), (17, 5, 1), (28, 10, 0)] : [(1, 8, 0), (7.5, 4, 1), (12, 9, 2), (20, 4.5, 1), (24, 8, 0), (31, 10, 2)] as [(Double, Double, Int)] {
            let source = kind == 1 ? Noises.engine(118, seconds, rough: 0.5, cutoff: 1900, seed: UInt64(at * 10)) : Noises.engine(kind == 2 ? 41 : 62, seconds, rough: 0.3, cutoff: kind == 2 ? 420 : 700, tyres: 0.9, seed: UInt64(at * 10 + 3))
            road.wide(at, Noises.pass(source, near: kind == 1 ? 0.14 : 0.24, right: r.chance(0.5)), kind == 1 ? 0.6 : 0.9)
        }
        if night {
            let crickets = s.part(-15, wet: 0.15)
            for (k, f) in [4150.0, 4520, 4890].enumerated() { crickets.hit(0, Noises.crickets(40, f, chirps: [58, 47, 71][k], pulses: 3), [0.8, 0.6, 0.45][k], pan: [-0.6, 0.5, 0.1][k]) }
            let siren = s.part(-19, pan: 0.45, wet: 0.9)
            siren.hit(10, Noises.whistle([(560, 1180, 2.1), (1180, 560, 2.3), (560, 1150, 2.1), (1150, 560, 2.3), (560, 1100, 2.1), (1100, 540, 2.5)], harmonics: [0.8, 0.3, 0.15]).shaped(5, 6).filtered(.low, 1300))
            scatter(2, &r) { at, r in horns.hit(at, Noises.beeps(2, 455, 0.1, gap: 0.09), 0.5, pan: r.range(-0.7, 0.7)) }
        } else {
            let birds = s.part(-13, wet: 0.35), brakes = s.part(-20, wet: 0.4)
            for (at, pan, v) in [(4.2, -0.6, 0.9), (6.1, -0.6, 0.7), (22.4, 0.55, 0.6), (35, -0.2, 0.45)] as [(Double, Float, Float)] {
                birds.hit(at, Noises.whistle([(2500, 3000, 0.12), (0, 0, 0.05), (2900, 3150, 0.08), (0, 0, 0.04), (3250, 3900, 0.09), (3900, 2500, 0.24)], harmonics: [0.8, 0.25, 0.1]), v, pan: pan)
            }
            for (at, pan) in [(13.0, 0.7), (28.5, 0.65)] as [(Double, Float)] { birds.hit(at, Noises.phrase(1750, 2600, notes: 8, &r), 0.6, pan: pan) }
            scatter(16, &r) { at, r in
                let f = Double(r.range(4100, 5200))
                birds.hit(at, Noises.whistle([(f * 0.85, f, 0.03), (f, f * 0.8, 0.05)], harmonics: [0.8, 0.1]), r.range(0.15, 0.4), pan: r.range(-0.9, 0.9))
            }
            for (at, count) in [(8.6, 2), (20.9, 3), (33.7, 2)] { horns.hit(at, Noises.beeps(count, 470, 0.085, gap: 0.08), 0.7, pan: r.range(-0.6, 0.6)) }
            horns.hit(16.3, Noises.horn([370, 466], 0.55).filtered(.low, 1500), 0.6, pan: 0.5)
            for at in [14.9, 36.2] { brakes.hit(at, Voice.hiss(1800, 8000, decay: 0.7, attack: 0.02), 0.8, pan: 0.3) }
        }
        return s
    }

    /// Stone passages: wind in the towers, torches, water and iron.
    static func masmorra(_ night: Bool) -> Song {
        let s = place(Room(3.6, size: 1.4, bright: 2200))
        var r = Random(night ? 202 : 201)
        let wind = s.part(-5, wet: 0.3), fire = s.part(-14, pan: -0.35, wet: 0.12), drips = s.part(-19, wet: 1), iron = s.part(-19, wet: 0.9), beasts = s.part(-14, wet: 0.9)
        for side in [Float(-0.7), 0.7] { wind.hit(0, Noises.wind(40, seed: (side < 0 ? 21 : 22) + (night ? 4 : 0), low: night ? 150 : 200, high: night ? 520 : 640, sharp: 5), pan: side) }
        fire.hit(0, Noises.fire(40, pops: 150, seed: 23))
        fire.hit(0, Noises.fire(40, pops: 110, seed: 24), 0.6, pan: 0.7)
        scatter(night ? 11 : 15, &r) { at, r in drips.hit(at, Noises.drip(Double(r.range(700, 1500))), r.range(0.3, 0.9), pan: r.range(-0.8, 0.8)) }
        for at in night ? [11.5, 33] : [6.5, 18, 29.5] { iron.hit(at, Noises.chain(links: r.int(7, 14), &r), 0.7, pan: r.range(-0.7, 0.7)) }
        let door = Voice.kick(44, punch: 30, decay: 0.8, click: 0.1).plus(Voice.skin(130, decay: 0.3, slap: 0.4, tone: 500), gain: 0.5)
        iron.hit(night ? 24 : 36, door, 0.45, pan: 0.3)
        if night {
            for (at, pan, v) in [(4.5, -0.6, 0.9), (8.2, 0.5, 0.45), (27, 0.7, 0.6)] as [(Double, Float, Float)] {
                let f = Double(r.range(330, 390))
                beasts.hit(at, Noises.whistle([(f * 0.7, f * 1.25, 0.6), (f * 1.25, f * 1.2, 1.5), (f * 1.2, f * 0.75, 1.1)], harmonics: [0.8, 0.35, 0.12, 0.05], shake: 0.15).shaped(0.3, 0.9), v, pan: pan)
            }
        } else {
            for (at, count, pan) in [(2.5, 3, 0.6), (14.2, 2, -0.7), (24.8, 4, 0.2)] as [(Double, Int, Float)] {
                for k in 0..<count { beasts.hit(at + Double(k) * 0.42, Noises.caw(Double(r.range(480, 560)), 0.24, seed: r.bits()), r.range(0.4, 0.75), pan: pan) }
            }
        }
        return s
    }

    /// Fairground: a crowd, chains pulling cars uphill and the drop.
    static func parque(_ night: Bool) -> Song {
        let s = place(Room(1.1, bright: 3600))
        var r = Random(night ? 302 : 301)
        let crowd = s.part(night ? -8 : -5, wet: 0.25), ride = s.part(-7, wet: 0.3), chain = s.part(-15, wet: 0.2), screams = s.part(-12, wet: 0.5), bells = s.part(-20, wet: 0.4)
        Noises.murmur(crowd, 40, talkers: night ? 12 : 18, pitch: (130, 330), &r)
        ride.effect = { $0.filter(.high, 75) }
        crowd.effect = { $0.filter(.low, 2400); $0.filter(.high, 180) }
        for (at, climb, v, right) in night ? [(6, 6.5, 0.9, true)] : [(1, 5.5, 0.9, true), (20, 7, 0.55, false)] as [(Double, Double, Float, Bool)] {
            let from: Float = right ? -0.7 : 0.7
            let clack = Voice.metal(330, decay: 0.05, seed: 3).plus(Voice.wood(210, decay: 0.05))
            for k in 0..<Int(climb * 8) { chain.hit(at + Double(k) / 8, clack, v * (0.5 + 0.4 * Float(k) / Float(climb * 8)), pan: from) }
            let start = at + climb + 0.5
            let rush = Noises.engine(34, 6, rough: 0.8, cutoff: 500, tyres: 2.6, seed: UInt64(at + 9))
            ride.wide(start, Noises.pass(rush, near: 0.3, right: right), v)
            for k in 0..<7 {
                let f = Double(r.range(620, 1050))
                let cry = Noises.voice([(f * 0.8, f * 1.3, 0.25), (f * 1.3, f * 1.2, Double(r.range(0.4, 0.9))), (f * 1.2, f * 0.7, 0.5)], (1000, 1700, 2900))
                screams.hit(start + 0.9 + Double(r.range(0, 0.7)) + (k > 4 ? 1.9 : 0), cry, v * r.range(0.4, 0.8), pan: from * r.range(-0.3, 0.7))
            }
        }
        if night {
            let crickets = s.part(-19, wet: 0.1)
            for (k, f) in [4350.0, 4700].enumerated() { crickets.hit(0, Noises.crickets(40, f, chirps: 52 + k * 13, pulses: 4), 0.6, pan: k == 0 ? -0.7 : 0.7) }
            for at in [24.0, 24.9, 26.1, 33.2, 34.6] { ride.hit(at, Noises.firework(&r), r.range(0.35, 0.6), pan: r.range(-0.6, 0.6)) }
        } else {
            let birds = s.part(-20, wet: 0.3)
            scatter(9, &r) { at, r in birds.hit(at, Noises.phrase(3100, 4700, notes: r.int(3, 6), &r), 0.5, pan: r.range(-0.9, 0.9)) }
        }
        scatter(night ? 2 : 3, &r) { at, r in for k in 0..<3 { bells.hit(at + Double(k) * 0.17, Voice.glockenspiel(1976, 0.4), 0.6, pan: 0.5) } }
        return s
    }

    /// Building sites, a plant that never stops and a railway across the river.
    static func metropole(_ night: Bool) -> Song {
        let s = place(Room(1.4, size: 1.2, bright: 3000))
        var r = Random(night ? 402 : 401)
        let hum = s.part(night ? -7 : -11, wet: 0.1), city = s.part(-11, wet: 0.1), press = s.part(-14, wet: 0.5), horn = s.part(-13, wet: 1)
        hum.hit(0, Noises.hum(40, 60, [0.2, 0.6, 0.3, 0.42, 0.15, 0.22, 0.08, 0.12], beats: 19), pan: -0.3)
        hum.hit(0, Noises.hum(40, 90, [0.15, 0.3, 0.12], beats: 31), 0.5, pan: 0.5)
        for side in [Float(-0.8), 0.8] { city.hit(0, Noises.bed(40, seed: side < 0 ? 41 : 42) { $0.filtered(.low, 420).filtered(.high, 160) }, pan: side) }
        press.effect = { $0.filter(.high, 95) }
        // A press every two and a half seconds, far behind the rest.
        let stamp = Voice.kick(62, punch: 20, decay: 0.25, click: 0.05).plus(Voice.hiss(900, 5000, decay: 0.5, attack: 0.05), at: 0.25, gain: 0.3)
        for k in 0..<16 { press.hit(Double(k) * 2.5 + 0.6, stamp, 0.6 + 0.15 * Float(k % 3), pan: -0.55) }
        if night {
            horn.hit(9, Noises.horn([311, 370, 415, 494, 622], 2.4).filtered(.low, 1300), 0.7, pan: 0.5)
            horn.hit(12.1, Noises.horn([311, 370, 415, 494, 622], 1.1).filtered(.low, 1300), 0.55, pan: 0.5)
            let rails = s.part(-12, pan: 0.45, wet: 0.5)
            for k in 0..<26 { for (gap, v) in [(0, 0.8), (0.16, 0.6)] as [(Double, Float)] { rails.hit(14 + Double(k) * 0.62 + gap, Voice.skin(95, decay: 0.12, slap: 0.4, tone: 900), v * sinf(.pi * (Float(k) + 0.5) / 26)) } }
            let crickets = s.part(-20, wet: 0.1)
            crickets.hit(0, Noises.crickets(40, 4300, chirps: 63, pulses: 3), 0.6, pan: 0.8)
        } else {
            let site = s.part(-11, wet: 0.5), drill = s.part(-14, pan: -0.6, wet: 0.35), beeps = s.part(-19, pan: 0.6, wet: 0.35), road = s.part(-10, wet: 0.2)
            road.effect = { $0.filter(.high, 85) }
            let nail = Voice.metal(1250, decay: 0.18, seed: 8).plus(Voice.wood(420, decay: 0.06), gain: 0.8), beam = Voice.metal(420, decay: 0.9, seed: 14)
            for (at, count, tempo, pan) in [(2, 6, 0.37, 0.3), (12.4, 4, 0.42, 0.3), (17.5, 7, 0.33, -0.2), (31, 5, 0.39, 0.45)] as [(Double, Int, Double, Float)] {
                for k in 0..<count { site.hit(at + Double(k) * tempo + Double(r.range(-0.015, 0.015)), nail, r.range(0.5, 0.85), pan: pan) }
            }
            for at in [9.2, 27.3] { site.hit(at, beam, 0.6, pan: r.range(-0.5, 0.5)) }
            let blow = Voice.skin(120, decay: 0.05, slap: 0.8, tone: 1500)
            for (at, length) in [(7.0, 2.2), (22, 3.1)] { for k in 0..<Int(length * 15) { drill.hit(at + Double(k) / 15, blow, r.range(0.6, 0.85)) } }
            for k in 0..<6 { beeps.hit(34.2 + Double(k) * 0.9, Voice.pipe(1020, 0.42, [0.7, 0, 0.12], attack: 0.004, release: 0.01, breath: 0), 0.7) }
            for (at, right) in [(4.0, true), (15, false), (25.5, true)] { road.wide(at, Noises.pass(Noises.engine(52, 7, rough: 0.35, cutoff: 600, tyres: 0.8, seed: UInt64(at)), near: 0.25, right: right), 0.8) }
            horn.hit(28.6, Noises.horn([311, 370, 415, 494], 1.3).filtered(.low, 1100), 0.4, pan: 0.7)
        }
        return s
    }

    /// Water on sheet metal, transformers and traffic overhead.
    static func neon(_ night: Bool) -> Song {
        let s = place(Room(2.4, size: 1.3, bright: 3800))
        var r = Random(night ? 502 : 501)
        let water = s.part(-8, wet: 0.15), pings = s.part(-20, wet: 0.4), hum = s.part(-9, wet: 0.1), air = s.part(-8, wet: 0.45), voice = s.part(-14, pan: -0.3, wet: 0.9), spark = s.part(-22, pan: 0.6, wet: 0.2)
        for side in [Float(-0.9), 0.9] { water.hit(0, Noises.bed(40, seed: side < 0 ? 51 : 52) { $0.filtered(.high, 1500).filtered(.low, 7000).plus($0.filtered(.low, 300), gain: 0.5) }, pan: side) }
        air.effect = { $0.filter(.high, 90) }
        let sheets = (0..<7).map { Voice.metal(Double(620 + $0 * 170), decay: 0.12, seed: UInt64($0 + 60)) }
        for _ in 0..<170 { pings.hit(Double(r.range(0, 40)), r.pick(sheets), r.range(0.1, 0.8), pan: r.range(-0.9, 0.9)) }
        hum.hit(0, Noises.hum(40, 120, [0.7, 0.4, 0.5, 0.25, 0.3, 0.16, 0.14, 0.1], beats: 37), pan: 0.4)
        for (at, f, seconds, right) in night ? [(2, 74, 8, true), (13, 98, 6, false), (24, 66, 9, false)] : [(0.5, 74, 7, true), (7, 110, 5, false), (14, 66, 8, false), (21.5, 98, 5.5, true), (31, 82, 7, true)] as [(Double, Double, Double, Bool)] {
            let body = Voice.saws(f, seconds, detune: [-22, -9, 0, 12, 25], attack: 0.5, release: 0.5, resonance: 1.8) { _ in 850 }.plus(Voice.pipe(f * 12.02, seconds, [0.1, 0.03], attack: 0.5, release: 0.5, breath: 0.02))
            air.wide(at, Noises.pass(body, near: 0.22, right: right, doppler: 2.4), 0.85)
        }
        for (at, count) in night ? [(18, 9)] : [(10.5, 11), (28, 7)] {
            for (k, f) in [659.0, 523].enumerated() { voice.hit(Double(at) + Double(k) * 0.32, Voice.vibraphone(f, 0.2), 0.35) }
            for k in 0..<count { voice.hit(Double(at) + 1.3 + Double(k) * 0.19 + (k > 5 ? 0.25 : 0), Noises.syllable(196 * (k == count - 1 ? 0.85 : 1), 0.15, r.int(0, 4)).filtered(.band, 1100, 0.8), 0.7) }
        }
        scatter(night ? 7 : 5, &r) { at, r in for _ in 0..<r.int(3, 9) { spark.hit(at + Double(r.range(0, 0.35)), Voice.hiss(2500, 12_000, decay: 0.012, seed: r.bits()), r.range(0.3, 0.9)) } }
        if night {
            let siren = s.part(-19, pan: -0.6, wet: 1)
            siren.hit(29, Noises.whistle((0..<9).flatMap { _ in [(740.0, 740.0, 0.36), (587, 587, 0.36)] }, harmonics: [0.7, 0.1, 0.25]).shaped(2, 3).filtered(.low, 1500))
        }
        return s
    }

    /// Open desert: wind, loose iron, a counter that ticks and a radio with nobody on it.
    static func ermo(_ night: Bool) -> Song {
        let s = place(Room(2.8, size: 1.5, bright: 1700))
        var r = Random(night ? 602 : 601)
        let wind = s.part(night ? -7 : -4, wet: 0.1), sand = s.part(-15, wet: 0), creaks = s.part(-15, wet: 0.6), ticks = s.part(-26, pan: 0.45, wet: 0.05), radio = s.part(-17, pan: -0.5, wet: 0.12)
        for side in [Float(-0.8), 0.8] {
            wind.hit(0, Noises.wind(40, seed: side < 0 ? 61 : 62, low: 260, high: night ? 700 : 1150, sharp: 3.5), pan: side)
            if !night { sand.hit(0, Noises.wind(40, seed: side < 0 ? 63 : 64, low: 3200, high: 6500, sharp: 1), pan: side) }
        }
        for (at, seconds, f) in night ? [(7, 1.6, 340), (26, 2.2, 260)] : [(3, 1.3, 420), (15.5, 2, 300), (23, 0.9, 520), (34, 1.7, 360)] as [(Double, Double, Double)] { creaks.hit(at, Noises.creak(f, seconds, &r), 0.7, pan: r.range(-0.7, 0.7)) }
        let click = Voice.hiss(1600, 9000, decay: 0.004)
        let drift = Drift(40, seed: 66, fastest: 5)
        for k in 0..<400 where r.chance(Float(0.12 + 0.2 * drift(Double(k) / 10))) { ticks.hit(Double(k) / 10 + Double(r.range(0, 0.1)), click, r.range(0.6, 0.9)) }
        for (at, seconds) in night ? [(17, 4.5)] : [(9, 3), (28.5, 3.6)] { radio.hit(at, Noises.static(seconds, &r), 0.7) }
        if night {
            let fire = s.part(-16, pan: 0.2, wet: 0.05), beasts = s.part(-17, wet: 1)
            fire.hit(0, Noises.fire(40, pops: 170, seed: 67))
            for (at, pan) in [(11.5, 0.7), (12.8, 0.4), (32, -0.8)] as [(Double, Float)] {
                let f = Double(r.range(520, 640))
                beasts.hit(at, Noises.whistle([(f, f * 1.5, 0.18), (f * 1.5, f * 1.1, 0.16), (f * 1.1, f * 1.7, 0.2), (f * 1.7, f * 0.9, 1)], harmonics: [0.8, 0.3, 0.1], shake: 0.25), 0.6, pan: pan)
            }
        } else {
            let crow = s.part(-19, wet: 0.5)
            for (at, count) in [(12.2, 2), (31.4, 3)] { for k in 0..<count { crow.hit(at + Double(k) * 0.5, Noises.caw(430, 0.3, seed: r.bits()), 0.6, pan: 0.6) } }
            for at in [20.4, 20.75, 21.3] { creaks.hit(at, Voice.metal(690, decay: 0.22, seed: 17), 0.35, pan: -0.3) }
        }
        return s
    }

    /// A lobby full of small talk, with a pool behind it.
    static func hotel(_ night: Bool) -> Song {
        let s = place(Room(1, size: 0.9, bright: 5200))
        var r = Random(night ? 702 : 701)
        let hush = s.part(-13, wet: 0.1), talk = s.part(-7, wet: 0.2), pool = s.part(-15, pan: 0.6, wet: 0.3), glass = s.part(-20, wet: 0.35), steps = s.part(-19, wet: 0.25), door = s.part(-17, pan: -0.6, wet: 0.35)
        for side in [Float(-0.7), 0.7] { hush.hit(0, Noises.bed(40, seed: side < 0 ? 71 : 72) { $0.filtered(.band, 420, 0.6) }, pan: side) }
        // Everybody has a pitch, a side of the room and a turn to speak.
        let guests = [(330, -0.7), (415, 0.1), (262, 0.45), (494, -0.3), (370, 0.75), (220, -0.5)] as [(Double, Float)]
        scatter(night ? 9 : 17, &r) { at, r in
            let (f, pan) = r.pick(guests)
            let count = r.int(3, 8), question = r.chance(0.35)
            for k in 0..<count {
                let end = k == count - 1
                let up = Double(r.pick([0, 0, 2, 3, -2, 5])) + (end ? (question ? 5 : -3) : 0)
                talk.hit(at + Double(k) * 0.115, Noises.syllable(f * pow(2, up / 12), end ? 0.13 : 0.07, r.int(0, 4)), r.range(0.45, 0.75), pan: pan)
            }
        }
        for (at, v) in night ? [(15.5, 0.5)] : [(5.2, 0.8), (18.7, 0.5), (32.3, 0.7)] as [(Double, Float)] { pool.hit(at, Noises.splash(&r), v) }
        scatter(night ? 26 : 34, &r) { at, r in pool.hit(at, Noises.bubble(Double(r.range(380, 900))), r.range(0.08, 0.22)) }
        for _ in 0..<(night ? 9 : 5) {
            let at = Double(r.range(0, 39)), f = Double(r.range(2100, 3000)), pan = r.range(-0.7, 0.7)
            glass.hit(at, Voice.ring(f, 0.5, [(1, 0.6, 0.5), (2.32, 0.3, 0.3), (4.25, 0.12, 0.15)]), 0.6, pan: pan)
            glass.hit(at + 0.05, Voice.ring(f * 1.06, 0.4, [(1, 0.5, 0.4), (2.32, 0.2, 0.2)]), 0.4, pan: pan)
        }
        for (at, count, from, to) in [(9, 9, -0.8, 0.2), (24.5, 11, 0.7, -0.5)] as [(Double, Int, Float, Float)] {
            for k in 0..<count { steps.hit(at + Double(k) * 0.46, Voice.wood(k % 2 == 0 ? 520 : 470, decay: 0.03), 0.6, pan: mix(from, to, Float(k) / Float(count))) }
        }
        for at in night ? [28.0] : [12.5, 36] { for (k, f) in [784.0, 622].enumerated() { door.hit(at + Double(k) * 0.42, Voice.vibraphone(f, 0.6), 0.7) } }
        if night {
            let crickets = s.part(-21, pan: 0.8, wet: 0.1)
            crickets.hit(0, Noises.crickets(40, 4600, chirps: 56, pulses: 3), 0.6)
        }
        return s
    }

    /// Ants on the march and tapes that load, one bit at a time.
    static func espectro(_ night: Bool) -> Song {
        let s = place(Room(0.4, size: 0.7, bright: 4500), level: -33)
        var r = Random(night ? 802 : 801)
        let ants = s.part(-6, wet: 0.15), tape = s.part(-13, wet: 0.2), hum = s.part(night ? -13 : -17, wet: 0), blips = s.part(-14, wet: 0.4)
        for part in [tape, hum, blips] { part.effect = { $0.filter(.low, 4200); $0.filter(.high, 60) } }
        ants.effect = { $0.filter(.low, 4600); $0.filter(.high, 420) }
        hum.hit(0, Voice.beeper(40, [(50, 0.06), (night ? 75 : 100, 0.03)]))
        let tick = { (ms: Double) -> Wave in Wave(repeating: 1, count: Int(ms * rate / 1000)) }
        let (sharp, round) = (tick(0.35), tick(0.8))
        for (at, seconds, speed, from, to) in night ? [(2, 12, 5.5, -0.9, 0.7), (20, 14, 6.5, 0.8, -0.6)] : [(0, 11, 9, -0.9, 0.8), (8, 12, 7.5, 0.9, -0.4), (19, 9, 10.5, -0.5, 0.9), (27, 12, 8.2, 0.7, -0.9)] as [(Double, Double, Double, Float, Float)] {
            for k in 0..<Int(seconds * speed) {
                let f = Float(k) / Float(seconds * speed), v = sinf(.pi * f)
                // Six legs: three quick taps and three on the other side.
                for leg in 0..<3 {
                    ants.hit(at + Double(k) / speed + Double(leg) * 0.011, k % 2 == 0 ? sharp : round, v * 0.7, pan: mix(from, to, f))
                }
            }
        }
        for (at, pilot, data) in night ? [(15.5, 1.2, 1.6)] : [(5, 1, 1.4), (23.5, 0.7, 2)] as [(Double, Double, Double)] {
            tape.hit(at, Voice.beeper(pilot, [(807, 0.5)]).shaped(0.02, 0.02), 0.5, pan: 0.4)
            var bits = Wave()
            while Double(bits.count) < data * rate { bits += Voice.beeper(r.chance(0.5) ? 1 / 1020 : 1 / 2040, [(r.chance(0.5) ? 1020 : 2040, 0.5)]) }
            tape.hit(at + pilot + 0.15, bits.shaped(0.02, 0.05), 0.5, pan: 0.4)
        }
        scatter(night ? 6 : 8, &r) { at, r in
            let f = Double(r.pick([220, 277, 330, 440])), up = r.chance(0.5)
            for k in 0..<r.int(3, 7) { blips.hit(at + Double(k) * 0.05, Voice.beeper(0.03, [(f * pow(up ? 1.26 : 0.8, Double(k)), 0.2)]), 0.5, pan: r.range(-0.1, 0.1) + (up ? 0.6 : -0.6)) }
        }
        if night { for k in 0..<30 where k % 5 < 3 { blips.hit(Double(k) * 40 / 30, Voice.beeper(0.05, [(2093, 0.12)]), 0.25, pan: -0.7) } }
        return s
    }

    /// Fields between two towns, from a noise channel and two pulses.
    static func portatil(_ night: Bool) -> Song {
        let s = place(Room(0.4, size: 0.7, bright: 5000), level: -32)
        var r = Random(night ? 902 : 901)
        let wind = s.part(-11, wet: 0.05), birds = s.part(-9, wet: 0.25), water = s.part(-12, pan: 0.5, wet: 0.1), bumps = s.part(-13, wet: 0.1)
        for part in [wind, birds, water, bumps] { part.effect = { $0.filter(.low, 6500); $0.filter(.high, 90) } }
        // Gusts climb and fall by steps of the noise channel.
        let drift = Drift(40, seed: night ? 94 : 93, fastest: 8)
        for k in 0..<320 {
            let v = ((0.5 + 0.5 * drift(Double(k) / 8)) * 6).rounded() / 6
            wind.hit(Double(k) / 8, Voice.crackle((night ? 1900 : 3000) * (0.6 + 0.7 * v), 0.127, start: 15, step: 9), 0.12 + 0.55 * Float(v), pan: 0.25)
        }
        scatter(night ? 40 : 56, &r) { at, r in
            let f = Double(r.range(300, 700))
            for k in 0..<2 { water.hit(at + Double(k) * 0.035, Voice.pulse(f * (1 + Double(k) * 0.35), 0.034, duty: 0.5, start: 7, step: 0.008), 0.5) }
        }
        for at in night ? [18.5] : [11, 11.5, 29.2] { bumps.hit(at, Voice.pulse(98, 0.05, duty: 0.5, start: 13, step: 0.006).plus(Voice.pulse(73, 0.06, duty: 0.5, start: 12, step: 0.006), at: 0.05), 0.7, pan: -0.4) }
        if night {
            for k in 0..<44 where k % 11 < 8 { birds.hit(Double(k) * 40 / 44, Voice.pulse(3520, 0.022, duty: 0.125, start: 6, step: 0.01).plus(Voice.pulse(3520, 0.022, duty: 0.125, start: 5, step: 0.01), at: 0.045), 0.35, pan: -0.6) }
            for at in [8.0, 23.4, 35] { for (k, length) in [0.16, 0.34].enumerated() { birds.hit(at + Double(k) * 0.26, Voice.pulse(415 - Double(k) * 22, length, duty: 0.5, start: 9, step: 0.04, vibrato: 0.3), 0.6, pan: 0.6) } }
        } else {
            scatter(11, &r) { at, r in
                let f = Double(r.pick([1568, 1760, 2093, 2349])), pan = r.range(-0.8, 0.8)
                for turn in 0..<r.int(2, 4) { for (k, up) in [1.0, 1.26, 1.5, 1.26].enumerated() { birds.hit(at + Double(turn) * 0.19 + Double(k) * 0.028, Voice.pulse(f * up, 0.027, duty: 0.25, start: 8, step: 0.02), 0.5, pan: pan) } }
            }
        }
        return s
    }

    /// Streets of 1900: hooves, trams, bells and a train that leaves.
    static func nanquim(_ night: Bool) -> Song {
        let s = place(Room(1.7, size: 1.2, bright: 3000))
        var r = Random(night ? 1002 : 1001)
        let street = s.part(-10, wet: 0.1), hooves = s.part(night ? -15 : -13, wet: 0.3), wheels = s.part(-13, wet: 0.15), bells = s.part(-15, wet: 0.5), far = s.part(-14, wet: 1)
        for side in [Float(-0.7), 0.7] { street.hit(0, Noises.bed(40, seed: side < 0 ? 91 : 92) { $0.filtered(.low, 700).filtered(.high, 160) }, pan: side) }
        wheels.effect = { $0.filter(.high, 80) }
        let shoes = [(940.0, 0.05), (760, 0.06), (880, 0.05), (700, 0.06)].map { Voice.wood($0.0, decay: $0.1).plus(Voice.hiss(1500, 6000, decay: 0.02), gain: 0.25) }
        for (at, seconds, pace, right) in night ? [(13, 11, 0.21, false)] : [(0.5, 9, 0.17, true), (13, 10, 0.2, false), (27, 9, 0.155, true)] as [(Double, Double, Double, Bool)] {
            for k in 0..<Int(seconds / pace) {
                let x = Float(k) * Float(pace) / Float(seconds) * 2 - 1, distance = hypotf(x, 0.4)
                // A trot leans on every other step.
                hooves.hit(at + Double(k) * pace + (k % 2 == 1 ? -0.012 : 0) + Double(r.range(-0.006, 0.006)), shoes[k % 4], 0.4 / distance * (k % 2 == 0 ? 0.9 : 0.65) * (1 - x * x), pan: (right ? x : -x) / distance * 0.85)
            }
            wheels.wide(at, Noises.pass(Noises.engine(27, seconds, rough: 0.9, cutoff: 380, tyres: 1.4, seed: UInt64(at + 31)), near: 0.25, right: right), 0.8)
        }
        if night {
            let crickets = s.part(-17, wet: 0.15), lamps = s.part(-24, pan: 0.3, wet: 0)
            for (k, f) in [4250.0, 4640].enumerated() { crickets.hit(0, Noises.crickets(40, f, chirps: 49 + k * 17, pulses: 3), 0.6, pan: k == 0 ? -0.6 : 0.65) }
            lamps.hit(0, Noises.bed(40, seed: 95) { $0.filtered(.band, 5200, 1) })
            for k in 0..<3 { far.hit(4 + Double(k) * 2.3, Voice.bell(262, 4.5, decay: 5), 0.6, pan: -0.5) }
            for (at, v) in [(28.0, 1.5), (28.45, 1.1), (30.1, 1.4)] as [(Double, Float)] { far.hit(at, Noises.bark(&r), v, pan: 0.7) }
            for at in [34.5, 35.3] { bells.hit(at, Noises.whistle([(2050, 2150, 0.1), (2150, 2100, 0.4)], harmonics: [0.7, 0.2], shake: 0.6), 0.45, pan: -0.7) }
        } else {
            let flute = s.part(-13, pan: -0.45, wet: 0.45)
            let steam = s.part(-13, pan: 0.6, wet: 0.8)
            let scale = [0.0, 2, 4, 5, 7, 9, 11, 12, 14, 16], blow = { (note: Double, seconds: Double) in Voice.pipe(pitch(76 + note), seconds, [0.8, 0.08, 0.16], attack: 0.012, release: 0.05, breath: 0.25) }
            for (at, back) in [(10.0, true), (22.6, false)] {
                for (k, note) in scale.enumerated() { flute.hit(at + Double(k) * 0.075, blow(note, k == 9 ? 0.5 : 0.08), 0.6) }
                if back { for (k, note) in scale.reversed().enumerated() { flute.hit(at + 1.35 + Double(k) * 0.085, blow(note, k == 9 ? 0.4 : 0.09), 0.55) } }
            }
            for (at, count) in [(6.2, 2), (18, 3), (31.8, 2)] { for k in 0..<count { bells.hit(at + Double(k) * 0.24, Voice.ring(1320, 1.1, [(1, 0.6, 0.9), (2.4, 0.4, 0.5), (3.9, 0.2, 0.25)]), 0.6, pan: 0.45) } }
            wheels.wide(17, Noises.pass(Noises.engine(58, 9, rough: 0.2, cutoff: 900, tyres: 0.5, seed: 77), near: 0.3, right: true), 0.7)
            // Steam: a whistle, then strokes that come closer together.
            far.hit(24, Noises.whistle([(520, 590, 0.15), (590, 590, 1.1), (590, 540, 0.2)], harmonics: [0.6, 0.35, 0.2, 0.1]).plus(Noises.whistle([(655, 742, 0.15), (742, 742, 1.1), (742, 680, 0.2)], harmonics: [0.5, 0.25, 0.1])), 0.5, pan: 0.6)
            var (at, gap) = (26.5, 0.85)
            for k in 0..<22 {
                steam.hit(at, Voice.hiss(420, 2400, decay: 0.26, attack: 0.02, seed: UInt64(k + 5)), 0.9 * (1 - Float(k) / 26))
                at += gap
                gap = max(0.3, gap * 0.92)
            }
            scatter(8, &r) { at, r in bells.hit(at, Noises.whistle([(3600, 4300, 0.04), (4300, 3500, 0.06)], harmonics: [0.8, 0.1]), 0.2, pan: r.range(-0.9, 0.9)) }
        }
        return s
    }

    /// Drizzle on leaves and pavement.
    static func rain(chip: Bool) -> Song {
        let s = place(Room(0.8, bright: 5000), seconds: 20, level: chip ? -32 : -30)
        var r = Random(chip ? 1102 : 1101)
        let sheet = s.part(-5, wet: 0.05), drops = s.part(-14, wet: 0.2)
        if chip {
            let loop = Voice.crackle(7800, 20.05, start: 15, step: 99)
            sheet.hit(0, loop.shaped(0.05, 0.05), 0.6)
            sheet.effect = { $0.filter(.low, 5200); $0.filter(.high, 300) }
            for _ in 0..<130 { drops.hit(Double(r.range(0, 20)), Voice.pulse(Double(r.pick([1319, 1568, 1976, 2637])), 0.012, duty: 0.25, start: 8, step: 0.004), r.range(0.2, 0.6), pan: r.range(-0.7, 0.7)) }
            return s
        }
        let drift = Drift(20, seed: 3, fastest: 5)
        for side in [Float(-0.9), 0.9] { sheet.hit(0, Noises.bed(20, seed: side < 0 ? 111 : 112, level: { 0.88 + 0.12 * drift($0) }) { $0.filtered(.high, 900).filtered(.low, 6800).plus($0.filtered(.band, 500, 0.5), gain: 0.3) }, pan: side) }
        for _ in 0..<420 {
            let close = r.chance(0.25)
            drops.hit(Double(r.range(0, 20)), close ? Noises.bubble(Double(r.range(1100, 2600))) : Voice.hiss(2200, 10_000, decay: Double(r.range(0.004, 0.014)), seed: r.bits()), r.range(0.1, 0.7) * (close ? 0.5 : 1), pan: r.range(-0.9, 0.9))
        }
        return s
    }
}

/// Smooth change between −1 and 1 that closes over a loop.
private struct Drift {
    private let waves: [(turns: Double, phase: Double, level: Double)]
    private let seconds: Double

    init(_ seconds: Double, seed: UInt64, fastest: Int) {
        var r = Random(seed)
        let raw = (0..<4).map { k in (Double(k == 0 ? r.int(1, 2) : r.int(2, fastest)), Double(r.range(0, tau)), 1 / Double(k + 1)) }
        let sum = raw.reduce(0) { $0 + $1.2 }
        waves = raw.map { ($0.0, $0.1, $0.2 / sum) }
        self.seconds = seconds
    }

    func callAsFunction(_ t: Double) -> Double { waves.reduce(0) { $0 + $1.level * sin(2 * .pi * $1.turns * t / seconds + $1.phase) } }
}

private extension Instrument {
    func wide(_ at: Double, _ pair: (left: Wave, right: Wave), _ velocity: Float) {
        hit(at, pair.left, velocity, pan: -1)
        hit(at, pair.right, velocity, pan: 1)
    }
}

/// Raw material of the ambiences.
private enum Noises {
    /// Noise whose end runs into its start. `color` receives half a second more than it has to return.
    static func bed(_ seconds: Double, seed: UInt64, level: (Double) -> Double = { _ in 1 }, _ color: (Wave) -> Wave) -> Wave {
        let (n, early, lap) = (Int(seconds * rate), Int(rate / 2), Int(rate))
        let raw = color(Voice.noise(seconds + 1.5, seed: seed))
        var out = Wave(raw[early..<early + n])
        for i in 0..<lap {
            let f = Float(i) / Float(lap)
            out[i] = out[i] * sqrtf(f) + raw[early + n + i] * sqrtf(1 - f)
        }
        var now: Float = 1
        for i in 0..<n {
            if i % 16 == 0 { now = Float(level(Double(i) / rate)) }
            out[i] *= now
        }
        return out
    }

    /// Gusts: a resonance that wanders between two frequencies and swells on the way up.
    static func wind(_ seconds: Double, seed: UInt64, low: Double, high: Double, sharp: Float) -> Wave {
        let drift = Drift(seconds, seed: seed, fastest: 9)
        return bed(seconds, seed: seed) { raw in
            var (s1, s2, g, level) = (Float(0), Float(0), Float(0), Float(0))
            return raw.enumerated().map { i, x in
                if i % 16 == 0 {
                    let k = 0.5 + 0.5 * drift(Double(i) / rate)
                    g = Float(tan(.pi * low * pow(high / low, k) / rate))
                    level = 0.25 + 0.75 * Float(k * k)
                }
                let h = 1 / (1 + g * (g + 1 / sharp))
                let v1 = h * (s1 + g * (x - s2))
                let v2 = s2 + g * v1
                (s1, s2) = (2 * v1 - s1, 2 * v2 - s2)
                return (v1 + v2 * 0.3) * level
            }
        }
    }

    static func hum(_ seconds: Double, _ f: Double, _ harmonics: [Double], beats: Int) -> Wave {
        let whole = (f * seconds).rounded() / seconds
        return (0..<Int(seconds * rate)).map { i in
            let t = Double(i) / rate
            var x = 0.0
            for (k, level) in harmonics.enumerated() { x += level * sin(2 * .pi * (whole * Double(k + 1) * t).truncatingRemainder(dividingBy: 1) + Double(k)) }
            return Float(x * (0.85 + 0.15 * sin(2 * .pi * Double(beats) * t / seconds)))
        }
    }

    /// Motor and tyres heard from the pavement.
    static func engine(_ f: Double, _ seconds: Double, rough: Double, cutoff: Double, tyres: Float = 0.5, seed: UInt64) -> Wave {
        let motor = Voice.saws(f, seconds, detune: [-14, 0, 17], attack: 0.3, release: 0.3, resonance: 0.8) { _ in cutoff }
        let beat = motor.enumerated().map { $1 * Float(1 - rough * (0.5 + 0.5 * sin(2 * .pi * f / 4 * Double($0) / rate))) }
        let road = Voice.noise(seconds, seed: seed).filtered(.low, 1400).filtered(.high, 120)
        return beat.plus(road, gain: tyres * 0.6)
    }

    /// Something that goes by: louder, clearer and higher while it comes near.
    static func pass(_ source: Wave, near: Double, right: Bool, doppler: Double = 1.1) -> (left: Wave, right: Wave) {
        let seconds = Double(source.count) / rate
        let place = { (t: Double) -> (Double, Double) in
            let x = t / seconds * 2 - 1
            let distance = (x * x + near * near).squareRoot()
            return (x / distance, near / distance)
        }
        let moved = Voice.glided(source) { -doppler * place($0).0 }
        var sweep = Sweep()
        var (l, r) = (moved, moved)
        var (side, level) = (0.0, 0.0)
        for i in moved.indices {
            if i % 16 == 0 { (side, level) = place(Double(i) / rate) }
            let x = sweep.step(moved[i], 350 + 5200 * level * level, 1.3) * Float(level)
            let angle = ((right ? side : -side) * 0.85 + 1) * .pi / 4
            l[i] = x * Float(cos(angle))
            r[i] = x * Float(sin(angle))
        }
        return (l.shaped(seconds * 0.25, seconds * 0.25), r.shaped(seconds * 0.25, seconds * 0.25))
    }

    /// Tone that glides through a list of start, end and length. A start of zero is a rest.
    static func whistle(_ path: [(Double, Double, Double)], harmonics: [Double], shake: Double = 0) -> Wave {
        var (out, phase, level) = (Wave(), 0.0, 0.0)
        for (from, to, seconds) in path {
            let n = Int(seconds * rate)
            for i in 0..<n {
                let k = Double(i) / Double(n)
                if from > 0 { phase += from * pow(to / from, k) * pow(2, shake * sin(2 * .pi * 6.5 * Double(out.count) / rate) / 12) / rate }
                phase -= phase.rounded(.down)
                level += ((from > 0 ? 1 : 0) - level) * 0.004
                var x = 0.0
                for (h, a) in harmonics.enumerated() { x += a * sin(2 * .pi * phase * Double(h + 1)) }
                out.append(Float(x * level))
            }
        }
        return out.shaped(0.008, 0.03)
    }

    /// Notes of a song bird, a few of them trilled.
    static func phrase(_ low: Double, _ high: Double, notes: Int, _ r: inout Random) -> Wave {
        var path: [(Double, Double, Double)] = []
        for _ in 0..<notes {
            let f = Double(r.range(Float(low), Float(high)))
            if r.chance(0.3) { for _ in 0..<4 { path += [(f, f * 1.12, 0.03), (f * 1.12, f, 0.03)] } } else { path.append((f, f * Double(r.range(0.86, 1.16)), Double(r.range(0.08, 0.2)))) }
            path.append((0, 0, Double(r.range(0.04, 0.12))))
        }
        return whistle(path, harmonics: [0.8, 0.12])
    }

    /// One insect: groups of short pulses, a whole number of groups in the loop.
    static func crickets(_ seconds: Double, _ f: Double, chirps: Int, pulses: Int) -> Wave {
        let period = seconds / Double(chirps)
        return (0..<Int(seconds * rate)).map { i in
            let t = Double(i) / rate
            let inside = t.truncatingRemainder(dividingBy: period) - 0.02
            guard inside > 0, inside < Double(pulses) * 0.045 else { return 0 }
            let p = inside.truncatingRemainder(dividingBy: 0.045) / 0.032
            return p < 1 ? Float(sin(2 * .pi * f * t) * pow(sin(.pi * p), 1.5)) : 0
        }
    }

    static func beeps(_ count: Int, _ f: Double, _ seconds: Double, gap: Double) -> Wave {
        let one = Voice.saws(f, seconds, detune: [0, 14], attack: 0.006, release: 0.02, resonance: 1.2) { _ in 2600 }.filtered(.high, 380)
        return (0..<count).reduce(Wave()) { $0.plus(one, at: Double($1) * (seconds + gap)) }
    }

    static func horn(_ notes: [Double], _ seconds: Double) -> Wave {
        notes.reduce(Wave()) { $0.plus(Voice.saws($1, seconds, detune: [-5, 6], attack: 0.07, release: 0.25, resonance: 0.8) { _ in 2200 }, gain: 1 / Float(notes.count)) }
    }

    private static let vowels: [(Double, Double, Double)] = [(700, 1200, 2600), (460, 1850, 2600), (310, 2250, 3000), (470, 860, 2500), (330, 760, 2300)]

    /// Voice that glides through a list of start, end and length, on one vowel.
    static func voice(_ path: [(Double, Double, Double)], _ vowel: (Double, Double, Double)) -> Wave {
        let raw = whistle(path, harmonics: (1...14).map { 1 / pow(Double($0), 0.9) })
        return raw.filtered(.band, vowel.0, 4).plus(raw.filtered(.band, vowel.1, 6), gain: 0.6).plus(raw.filtered(.band, vowel.2, 7), gain: 0.25).plus(raw.filtered(.low, 300), gain: 0.2)
    }

    static func syllable(_ f: Double, _ seconds: Double, _ vowel: Int) -> Wave { voice([(f * 0.94, f * 1.04, seconds * 0.4), (f * 1.04, f * 0.97, seconds * 0.6)], vowels[vowel]).shaped(0.012, 0.03) }

    /// People who talk in phrases, each one from a fixed spot.
    static func murmur(_ part: Instrument, _ seconds: Double, talkers: Int, pitch: (Float, Float), _ r: inout Random) {
        for _ in 0..<talkers {
            let f = Double(r.range(pitch.0, pitch.1)), pan = r.range(-0.95, 0.95), near = r.range(0.35, 0.8)
            let words = (0..<8).map { _ in syllable(f * Double(r.range(0.88, 1.16)), Double(r.range(0.09, 0.2)), r.int(0, 4)) }
            var at = Double(r.range(0, 3))
            while at < seconds {
                for _ in 0..<r.int(3, 10) {
                    part.hit(at, r.pick(words), near * r.range(0.6, 1), pan: pan)
                    at += Double(r.range(0.14, 0.25))
                }
                at += Double(r.range(0.4, 3.2))
            }
        }
    }

    static func fire(_ seconds: Double, pops: Int, seed: UInt64) -> Wave {
        var r = Random(seed)
        let drift = Drift(seconds, seed: seed, fastest: 24)
        var out = bed(seconds, seed: seed, level: { 0.7 + 0.3 * drift($0) }) { $0.filtered(.low, 480).filtered(.high, 90) }.gained(0.8)
        for _ in 0..<pops {
            let pop = Voice.hiss(Double(r.range(700, 2600)), 8000, decay: Double(r.range(0.003, 0.02)), seed: r.bits())
            var i = Int(Double(r.unit()) * Double(out.count - 1))
            let level = powf(r.unit(), 2.5) * 2.4
            for x in pop {
                out[i] += x * level
                i = i + 1 == out.count ? 0 : i + 1
            }
        }
        return out
    }

    static func drip(_ f: Double) -> Wave { whistle([(f, f * 1.35, 0.05), (f * 1.35, f * 1.3, 0.09)], harmonics: [0.8, 0.1]).enumerated().map { $1 * expf(-Float($0) / 1900) } }
    static func bubble(_ f: Double) -> Wave { whistle([(f * 0.7, f * 1.3, 0.045)], harmonics: [0.8]).enumerated().map { $1 * expf(-Float($0) / 900) } }

    static func chain(links: Int, _ r: inout Random) -> Wave {
        var (out, at) = (Wave(), 0.0)
        for _ in 0..<links {
            out = out.plus(Voice.metal(Double(r.range(900, 1900)), decay: Double(r.range(0.08, 0.25)), seed: r.bits()), at: at, gain: r.range(0.3, 0.9))
            at += Double(r.range(0.04, 0.16))
        }
        return out
    }

    /// Dry metal that sticks and slips.
    static func creak(_ f: Double, _ seconds: Double, _ r: inout Random) -> Wave {
        var (out, at) = (Wave(repeating: 0, count: Int(seconds * rate)), 0.0)
        let (from, to) = (Double(r.range(22, 38)), Double(r.range(45, 90)))
        while at < seconds {
            out[min(out.count - 1, Int(at * rate))] = r.range(0.5, 1)
            at += 1 / (from + (to - from) * sin(.pi * at / seconds)) * Double(r.range(0.92, 1.08))
        }
        return out.filtered(.band, f, 14).plus(out.filtered(.band, f * 2.13, 18), gain: 0.8).plus(out.filtered(.band, f * 3.7, 16), gain: 0.6).shaped(seconds * 0.3, seconds * 0.4).gained(12)
    }

    /// A dial that turns between stations.
    static func `static`(_ seconds: Double, _ r: inout Random) -> Wave {
        let hiss = Voice.noise(seconds, seed: r.bits()).filtered(.band, 1900, 0.6)
        let f = Double(r.range(700, 1100))
        let tone = whistle([(f * 2.6, f, seconds * 0.35), (f, f * 0.9, seconds * 0.2), (f * 0.9, f * 3, seconds * 0.45)], harmonics: [0.3])
        let speech = (0..<Int(seconds * 3)).reduce(Wave()) { $0.plus(syllable(150, 0.14, r.int(0, 4)), at: seconds * 0.3 + Double($1) * 0.17) }.filtered(.band, 1300, 1.2)
        return hiss.plus(tone, gain: 0.35).plus(Wave(speech.prefix(hiss.count)), gain: 0.5).shaped(0.05, 0.12)
    }

    static func caw(_ f: Double, _ seconds: Double, seed: UInt64) -> Wave {
        let raw = Voice.saws(f, seconds, detune: [0, 38, -45], attack: 0.02, release: 0.07, resonance: 0.8, glide: 1.5) { _ in 6000 }
        let rasp = Voice.noise(seconds + 0.07, seed: seed)
        return zip(raw, rasp).map { $0 * (0.7 + 0.6 * $1) }.filtered(.band, 1500, 1.6)
    }

    static func bark(_ r: inout Random) -> Wave {
        let f = Double(r.range(300, 360))
        return voice([(f * 0.8, f * 1.5, 0.04), (f * 1.5, f * 0.7, 0.12)], (650, 1300, 2500)).plus(Voice.hiss(500, 2600, decay: 0.1), gain: 0.4)
    }

    static func splash(_ r: inout Random) -> Wave {
        var out = Voice.hiss(500, 5200, decay: 0.75, attack: 0.05).plus(Voice.kick(110, punch: 90, decay: 0.16, click: 0), gain: 0.25)
        for k in 0..<14 { out = out.plus(bubble(Double(r.range(450, 1300))), at: 0.12 + Double(k) * Double(r.range(0.04, 0.075)), gain: 0.35) }
        return out
    }

    static func firework(_ r: inout Random) -> Wave {
        var out = Voice.kick(52, punch: 50, decay: 0.6, click: 0.1).plus(Voice.hiss(200, 1500, decay: 0.7), gain: 0.5)
        for _ in 0..<24 { out = out.plus(Voice.hiss(2200, 9000, decay: 0.012, seed: r.bits()), at: 0.35 + Double(r.range(0, 0.9)), gain: r.range(0.05, 0.3)) }
        return out.filtered(.low, 3200)
    }
}

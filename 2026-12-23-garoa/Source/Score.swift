import Foundation

/// The sound of a style. They follow the order of the styles.
struct Score {
    let name: String
    let song: () -> Song
    /// The sounds of the place, by night or by day.
    let air: (Bool) -> Song
    /// One short note for the menu and the buttons.
    let tick: (Double) -> Wave
    /// Rain of chips in place of rain of water.
    var chip = false

    nonisolated(unsafe) static let all = [
        Score(name: "garoa", song: Songs.garoa, air: Airs.garoa) { Voice.pluck(pitch($0 - 12), 0.5, decay: 1.2, soft: 2600, damp: 0.5, pick: 0.24) },
        Score(name: "masmorra", song: Songs.masmorra, air: Airs.masmorra) { Voice.metal(pitch($0 - 24), decay: 0.5, seed: 4).plus(Voice.skin(90, decay: 0.2, slap: 0.4, tone: 900)) },
        Score(name: "parque", song: Songs.parque, air: Airs.parque) { Voice.glockenspiel(pitch($0 + 12), 0.4).shaped(0.001, 0.8) },
        Score(name: "metropole", song: Songs.metropole, air: Airs.metropole) { Voice.fm(pitch($0), 0.12, ratio: 3, index: 1.6, fade: 0.05, decay: 0.3) },
        Score(name: "neon", song: Songs.neon, air: Airs.neon) { Voice.saws(pitch($0), 0.08, detune: [-6, 6], attack: 0.003, release: 0.12, resonance: 2) { 600 + 4000 * exp(-$0 * 18) } },
        Score(name: "ermo", song: Songs.ermo, air: Airs.ermo) { Voice.metal(pitch($0 - 5), decay: 0.25, seed: 41).plus(Voice.wood(300)) },
        Score(name: "hotel", song: Songs.hotel, air: Airs.hotel) { Voice.marimba(pitch($0), 0.3) },
        Score(name: "espectro", song: Songs.espectro, air: Airs.espectro, tick: { Voice.beeper(0.05, [(pitch($0), 0.5)]).map { $0 - 0.5 }.shaped(0.0005, 0.002) }, chip: true),
        Score(name: "portatil", song: Songs.portatil, air: Airs.portatil, tick: { Voice.pulse(pitch($0 + 12), 0.12, duty: 0.25, start: 12, step: 0.009) }, chip: true),
        Score(name: "nanquim", song: Songs.nanquim, air: Airs.nanquim) { Voice.piano(pitch($0), 0.25, 0.7, upright: 5) },
    ]

    /// What the controls say to a move, a press and a way back.
    var answers: [Wave] {
        [tick(72).gained(0.6), tick(72).plus(tick(79), at: 0.07), tick(72).plus(tick(65), at: 0.07).gained(0.8)].map { wave in
            let peak = wave.reduce(0) { max($0, abs($1)) }
            return wave.gained(0.3 / max(0.01, peak))
        }
    }

    /// Every loop of the piece under the name of its file.
    static var loops: [(name: String, song: () -> Song)] {
        all.flatMap { score in [(score.name, score.song), (score.name + "-day", { score.air(false) }), (score.name + "-night", { score.air(true) })] }
            + [("rain", { Airs.rain(chip: false) }), ("rain-chip", { Airs.rain(chip: true) })]
    }
}

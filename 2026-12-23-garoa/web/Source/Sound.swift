import Bridge
import Foundation

/// Levels of the music and the surroundings. The page keeps the loops and plays them.
final class Sound {
    private var decks: [(style: Int, fade: Float)] = []
    private var ticks: [Int: [Wave]] = [:]
    private(set) var style: Int?
    /// From zero to one.
    var music: Float
    var ambience: Float
    var on = true
    private var power: Float = 1

    init(music: Float, ambience: Float) { (self.music, self.ambience) = (music, ambience) }

    /// Fades to the loops of a style, once they are made.
    func play(_ style: Int) {
        guard style != self.style else { return }
        self.style = style
        if !decks.contains(where: { $0.style == style }) { sound_play(Int32(style), Int32(Score.all.count * 3 + (Score.all[style].chip ? 1 : 0))) }
    }

    /// The page has started the loops of a style, still silent.
    func start(_ style: Int) { decks.append((style, 0)) }

    /// Sets the level of every loop for what is on the screen.
    func follow(_ scene: Scene, _ dt: Float) {
        power += ((on ? 1 : 0) - power) * (1 - expf(-dt * 9))
        let levels = scene.levels(music: music, ambience: ambience)
        for i in decks.indices {
            decks[i].fade = clamp(decks[i].fade + (decks[i].style == style ? dt / 1.2 : -dt / 0.9))
            let level = sinf(decks[i].fade * .pi / 2) * power
            sound_levels(Int32(decks[i].style), levels.map { $0 * level })
        }
        for deck in decks where deck.fade == 0 && deck.style != style { sound_drop(Int32(deck.style)) }
        decks.removeAll { $0.fade == 0 && $0.style != style }
    }

    enum Tick: Int { case move, press, back }

    /// A small answer from the controls, on an instrument of the style.
    func tick(_ kind: Tick, style: Int) {
        guard on, max(music, ambience) > 0 else { return }
        let set = ticks[style] ?? Score.all[style].answers
        ticks[style] = set
        sound_tick(set[kind.rawValue], Int32(set[kind.rawValue].count), 0.5 * power)
    }
}

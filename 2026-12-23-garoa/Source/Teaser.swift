import CoreGraphics
import Foundation
import simd

/// A trailer: three minutes through the ten styles, cut on the beat of their songs.
struct Teaser {
    static let duration = 180.0
    /// Seconds a style takes to sweep over the one before.
    static let sweep = 0.9
    /// Beats per minute of each song, and the beat where its tune starts.
    static let tempo: [Double] = [126, 74, 178, 116, 92, 60, 124, 138, 112, 78]
    private static let tune: [Double] = [24, 32, 0, 32, 64, 0, 0, 32, 0, 32]
    /// The light that suits each style.
    private static let hours: [Float] = [17.6, 19, 14, 14, 21, 15, 14, 14, 14, 15]

    /// One view of one style without a cut.
    struct Shot {
        var style: Int
        var start, end: Double
        var from, to: Camera
        var hour, garoa: Float
        var sign: Place?
        /// Opens its style, over the same view of the style before.
        var opens = false

        func camera(_ t: Double) -> Camera { Camera.pan(from, to, Float((t - start) / (end - start))) }
    }

    /// A stretch of a song.
    struct Cue {
        var style: Int
        var start, end, beat: Double
    }

    /// A picture of the city and the part of the screen it takes.
    struct Layer {
        /// Pictures that go on side by side need a view each. Another take starts afresh.
        var view, take: Int
        var style: Int
        var scene: Scene
        /// From, to, feather and share of pixels.
        var span = P4(0, 1, 0, 1)
        var rim = false
    }

    /// A drawing over the city, enlarged by a whole number.
    struct Stamp {
        var image: CGImage
        var x, y, unit: Int
        var opacity: Float = 1
    }

    struct Picture {
        var layers: [Layer] = []
        var stamps: [Stamp] = []
        var fade: Float = 1
    }

    private(set) var shots: [Shot] = []
    private(set) var cues: [Cue] = []
    /// Where each part begins: the city, the controls, the menu, the ten at once, the farewell and the last view.
    private(set) var parts = (city: 6.4, desk: 0.0, menu: 0.0, poster: 0.0, farewell: 0.0, last: 0.0)
    /// When the menu moves to each style.
    private(set) var turns: [Double] = []

    private let logo = Hud.title(Face.all[0])
    private let chapters = Cartridge.all.indices.map(Hud.chapter)
    private let address = Hud.sign("uma São Paulo, dez cidades", "github.com/c3-oss/croqui", style: 0)

    private static func beat(_ style: Int) -> Double { 60 / tempo[style] }

    // MARK: Script

    /// What a shot shows: a place or a point, the height of the view and how it moves.
    private struct Take {
        var beats: Double
        var camera: Camera?
        var push: Float = 1
        var pan = P2.zero
        var hour, garoa: Float?
        var sign: Place?
    }

    /// `pan` counts heights of the view per second, to the right and up. `push` is the height at the end over the one at the start.
    private static func moved(_ c: Camera, _ pan: P2, _ push: Float, _ seconds: Double) -> Camera {
        let ahead = simd_normalize(P3(c.forward.x, 0, c.forward.z)) / sinf(Camera.dimetric)
        let step = (c.right * pan.x + ahead * pan.y) * c.zoom * Float(seconds)
        return Camera(x: c.x + step.x, z: c.z + step.z, zoom: c.zoom * push)
    }

    init() {
        var clock = parts.city
        var (shots, cues): ([Shot], [Cue]) = ([], [])

        func act(_ style: Int, from beat: Double, _ takes: [Take]) {
            let start = clock
            for (i, take) in takes.enumerated() {
                let seconds = take.beats * Teaser.beat(style)
                let from = take.camera ?? shots.last!.to
                shots.append(Shot(
                    style: style, start: clock, end: clock + seconds, from: from, to: Teaser.moved(from, take.pan, take.push, seconds), hour: take.hour ?? Teaser.hours[style], garoa: take.garoa ?? 0,
                    sign: take.sign, opens: i == 0 && take.camera == nil))
                clock += seconds
            }
            cues.append(Cue(style: style, start: start, end: clock, beat: beat))
        }
        func at(_ name: String, _ beats: Double, zoom: Float = 1, push: Float = 0.94, pan: P2 = .zero, shift: P2 = .zero, hour: Float? = nil, garoa: Float? = nil) -> Take {
            let place = Town.saoPaulo.place(name)
            return Take(beats: beats, camera: Camera(x: place.x + shift.x, z: place.z + shift.y, zoom: place.zoom * zoom), push: push, pan: pan, hour: hour, garoa: garoa, sign: place)
        }
        func view(_ x: Float, _ z: Float, _ zoom: Float, _ beats: Double, push: Float = 0.94, pan: P2 = .zero, hour: Float? = nil, garoa: Float? = nil) -> Take {
            Take(beats: beats, camera: Camera(x: x, z: z, zoom: zoom), push: push, pan: pan, hour: hour, garoa: garoa)
        }
        func on(_ beats: Double, push: Float = 0.94, pan: P2 = .zero, hour: Float? = nil, garoa: Float? = nil) -> Take {
            Take(beats: beats, push: push, pan: pan, hour: hour, garoa: garoa)
        }

        act(0, from: Teaser.tune[0], [
            view(10, -40, 190, 16, push: 0.92, hour: 7.2, garoa: 0.3),
            at("MASP", 8, push: 0.92, hour: 16.2),
            at("Feira livre", 4, pan: P2(0.02, 0.03), hour: 9.6),
            at("Ponte Estaiada", 4, pan: P2(0.03, 0), hour: 18.2),
            at("Paraisópolis", 4, zoom: 0.8, pan: P2(-0.04, 0), hour: 17.4),
            at("Catedral da Sé", 4, hour: 19.2),
        ])
        act(1, from: Teaser.tune[1], [
            on(5, push: 0.93),
            view(113, -66, 21, 4, pan: P2(0.03, 0.03), hour: 20),
            view(-30, -120, 98, 3, pan: P2(-0.02, 0.01), hour: 19),
            at("Pacaembu", 4, hour: 19.6),
        ])
        act(2, from: Teaser.tune[2], [
            on(12, push: 0.94),
            view(54, 82, 22, 6, pan: P2(-0.03, 0)),
            view(68, -62, 23, 6, pan: P2(0.03, 0.02)),
            at("Parque Ibirapuera", 6, zoom: 1.15, pan: P2(0.03, 0)),
            at("Vale do Anhangabaú", 6),
        ])
        act(3, from: Teaser.tune[3], [
            on(8, push: 0.94),
            view(3, -106, 24, 4, pan: P2(0.03, 0)),
            at("Minhocão", 4, zoom: 0.8, pan: P2(-0.05, 0.025)),
            at("Pico do Jaraguá", 4, zoom: 1.1),
            at("Edifício Fiesp", 4),
        ])
        act(4, from: Teaser.tune[4], [
            on(6, push: 0.93, garoa: 0.8),
            view(66, -62, 20, 3, pan: P2(0.02, 0.03), garoa: 0.8),
            at("Ponte Estaiada", 3, zoom: 0.85, garoa: 0.8),
            at("Edifício Copan", 4, garoa: 0.8),
        ])
        act(5, from: Teaser.tune[5], [
            on(4, push: 0.94),
            view(-128, 48, 17, 3, pan: P2(0.02, 0)),
            at("Raia Olímpica", 2, zoom: 1.7, pan: P2(-0.02, 0)),
            at("Hotel Unique", 3),
        ])
        act(6, from: Teaser.tune[6], [
            on(8, push: 0.94),
            view(-52, -158, 19, 4, pan: P2(0.03, 0)),
            at("Instituto Tomie Ohtake", 4, zoom: 0.8),
            view(-60, -60, 122, 4, pan: P2(0.03, 0)),
            at("Theatro Municipal", 4),
        ])
        act(7, from: Teaser.tune[7], [
            on(8, push: 0.94),
            view(68, -62, 19, 4, pan: P2(0.03, -0.015)),
            at("Edifício Itália", 4),
            at("Paraisópolis", 4, zoom: 0.7, pan: P2(0.04, 0)),
            at("Memorial da América Latina", 4),
        ])
        act(8, from: Teaser.tune[8], [
            on(8, push: 0.94),
            view(68, -62, 17, 4, pan: P2(0.03, 0.02)),
            at("Sesc Pompeia", 4, zoom: 0.8),
            view(40, -60, 126, 4, pan: P2(-0.02, 0.01)),
            at("Museu do Ipiranga", 4),
        ])
        act(9, from: Teaser.tune[9], [
            on(5, push: 0.94),
            view(20, -110, 19, 3, pan: P2(0.03, 0)),
            at("Mercadão", 4),
            at("Estação da Luz", 4),
        ])

        // The controls, over one view that goes on.
        let beat = Teaser.beat(0)
        parts.desk = clock
        parts.menu = clock + 16 * beat
        var turn = parts.menu + 4 * beat
        cues.append(Cue(style: 0, start: parts.desk, end: turn, beat: 96))
        for style in 1..<Cartridge.all.count {
            turns.append(turn)
            cues.append(Cue(style: style, start: turn, end: turn + 2 * beat, beat: Teaser.tune[style]))
            turn += 2 * beat
        }
        parts.poster = turn
        parts.farewell = turn + 16 * beat

        clock = parts.farewell
        act(0, from: 160, [
            at("Edifício Copan", 8, hour: 21.6, garoa: 0.7),
            at("Avenida Paulista", 4, zoom: 0.6, pan: P2(-0.05, 0.025), hour: 20.4, garoa: 0.7),
            at("Liberdade", 4, zoom: 0.8, hour: 20.8, garoa: 0.7),
            view(30, -60, 154, 16, push: 0.95, hour: 20.5, garoa: 0.35),
        ])
        parts.last = shots.last!.start
        // The last view stays while its song rings out.
        let last = shots.count - 1
        shots[last].to = Camera.pan(shots[last].from, shots[last].to, Float((Teaser.duration - parts.last) / (clock - parts.last)))
        shots[last].end = Teaser.duration
        cues[cues.count - 1] = Cue(style: 0, start: parts.poster, end: clock + 1.6, beat: 144)
        (self.shots, self.cues) = (shots, cues)
    }

    // MARK: Time

    /// The style and the scene that lead at a time. They set the sound of the place.
    func lead(at t: Double) -> (style: Int, scene: Scene) {
        if t >= parts.desk && t < parts.farewell {
            if t >= parts.poster { return (0, Scene(camera: poster(t), hour: Teaser.hours[0], garoa: 0, tilt: 0)) }
            return (chosen(t), desk(t))
        }
        let shot = shots.last { $0.start <= t } ?? shots[0]
        return (shot.style, scene(shot, t))
    }

    private func scene(_ shot: Shot, _ t: Double) -> Scene { Scene(camera: shot.camera(t), hour: shot.hour, garoa: shot.garoa, tilt: 0) }

    private static func ease(_ t: Double, _ from: Double, _ seconds: Double) -> Float { smooth(0, 1, Float((t - from) / seconds)) }

    private func poster(_ t: Double) -> Camera { Camera.pan(Camera(x: -5, z: -11, zoom: 52), Camera(x: 5, z: -13, zoom: 47), Float((t - parts.poster) / (parts.farewell - parts.poster))) }

    /// Style the menu has reached.
    private func chosen(_ t: Double) -> Int { turns.lastIndex { $0 <= t }.map { $0 + 1 } ?? 0 }

    private var click: Double { parts.desk + 5 * Teaser.beat(0) }

    /// The view under the controls: it waits, crosses the city and stops at the menu.
    private func desk(_ t: Double) -> Scene {
        let start = shots.last { $0.end <= parts.desk + 0.01 }!.to
        let k = smoother(Float((t - click - 0.5) / (parts.menu - click - 0.9)))
        let style = chosen(t)
        let camera = Camera.pan(start, Camera(x: 10, z: -2, zoom: 58), k)
        let garoa = style > 0 ? 0 : Teaser.ease(t, click, 0.8) * (1 - 0.6 * Teaser.ease(t, parts.menu - 0.8, 1.2))
        return Scene(camera: camera, hour: style > 0 ? Teaser.hours[style] : mix(16.6, 17.8, k), garoa: garoa, tilt: 0)
    }

    // MARK: Picture

    func picture(at t: Double, width: Int, height: Int) -> Picture {
        var out = Picture()
        out.fade = 1 - Teaser.ease(t, Teaser.duration - 2.6, 2.2)
        let unit = max(1, Int((Float(height) / 300).rounded()))
        let desk = t >= parts.desk - Teaser.sweep / 2 && t < parts.poster
        if t >= parts.poster && t < parts.farewell {
            out.layers = slices(t, Float(width) / Float(height))
        } else if let i = shots.lastIndex(where: { $0.start <= t }) {
            let shot = shots[i]
            var layer = Layer(view: shot.style, take: i, style: shot.style, scene: scene(shot, t))
            if desk {
                // Another view of the first style, which keeps going through every change of the menu.
                layer = Layer(view: 10, take: chosen(t), style: chosen(t), scene: t < parts.desk ? { var s = self.desk(t); s.camera = shot.camera(t); return s }() : self.desk(t))
            } else {
                caption(&layer.scene, shot, t)
            }
            out.layers = [layer]

            // Near a change of style both show the same view.
            let next = i + 1 < shots.count && shots[i + 1].opens ? i + 1 : nil
            let edge = shot.opens && t < shot.start + Teaser.sweep / 2 ? shot.start : next.flatMap { t >= shots[$0].start - Teaser.sweep / 2 ? shots[$0].start : nil }
            if let edge, !desk {
                let (old, new) = edge == shot.start ? (i - 1, i) : (i, i + 1)
                var pair = [old, new].map { Layer(view: shots[$0].style, take: $0, style: shots[$0].style, scene: scene(shots[$0], t)) }
                for k in 0...1 { pair[k].scene.camera = shot.camera(t) }
                caption(&pair[0].scene, shots[old], t)
                pair[1].span = Teaser.swept(t, edge)
                out.layers = pair
            } else if desk && t < parts.desk + Teaser.sweep / 2 {
                let old = shots.lastIndex { $0.end <= parts.desk + 0.01 }!
                var under = Layer(view: shots[old].style, take: old, style: shots[old].style, scene: scene(shots[old], t))
                under.scene.camera = layer.scene.camera
                caption(&under.scene, shots[old], t)
                out.layers[0].span = Teaser.swept(t, parts.desk)
                out.layers.insert(under, at: 0)
            }
            if shot.opens && !desk { chapter(&out, shot, t, unit, height) }
        }
        if t < shots[0].end { opening(&out, t, width, height) }
        if desk { controls(&out, t, width, height) }
        if t >= parts.last { closing(&out, t, width, height) }
        return out
    }

    /// Share of the screen a new style has reached.
    private static func swept(_ t: Double, _ edge: Double) -> P4 {
        let feather: Float = 0.22
        return P4(-1, -feather / 2 + ease(t, edge - sweep / 2, sweep) * (1 + feather), feather, 1)
    }

    /// The name of a place comes in after the cut and leaves before a change of style.
    private func caption(_ scene: inout Scene, _ shot: Shot, _ t: Double) {
        guard let sign = shot.sign else { return }
        let leaves = shots.contains { $0.opens && $0.start == shot.end } || abs(shot.end - parts.desk) < 0.01
        scene.caption = sign
        scene.opacity = Teaser.ease(t, shot.start + 0.1, 0.25) * (leaves ? 1 - Teaser.ease(t, shot.end - Teaser.sweep / 2 - 0.25, 0.25) : 1)
    }

    private func chapter(_ out: inout Picture, _ shot: Shot, _ t: Double, _ unit: Int, _ height: Int) {
        let shown = Teaser.ease(t, shot.start + Teaser.sweep / 2 - 0.1, 0.25) * (1 - Teaser.ease(t, shot.end - 0.25, 0.2))
        guard shown > 0 else { return }
        let plate = chapters[shot.style]
        out.stamps.append(Stamp(image: plate, x: 16 * unit, y: height - (16 + plate.height) * unit, unit: unit, opacity: shown))
    }

    /// Ten styles side by side in one view. They arrive on the beat and the first one takes over in the end.
    private func slices(_ t: Double, _ aspect: Float) -> [Layer] {
        let beat = Teaser.beat(0), camera = poster(t), count = Cartridge.all.count
        func layer(_ i: Int) -> Layer { Layer(view: i, take: 500, style: i, scene: Scene(camera: camera, hour: Teaser.hours[i], garoa: 0, tilt: 0)) }
        var out = [layer(count - 1)]
        for i in 0..<count - 1 {
            let k = Teaser.ease(t, parts.poster + Double(i) * beat, 0.35)
            guard k > 0 else { continue }
            var slice = layer(i)
            let (a, b) = (Teaser.edge(i, aspect), Teaser.edge(i + 1, aspect))
            slice.span = P4(mix((a + b) / 2, a, k), mix((a + b) / 2, b, k), 0, 1)
            slice.rim = true
            out.append(slice)
        }
        let wins = Teaser.ease(t, parts.farewell - 2 * beat, 2 * beat)
        if wins > 0 {
            var first = layer(0)
            first.span = P4(-1, mix(Teaser.edge(1, aspect), 1.02, wins), 0, 1)
            out = wins >= 1 ? [first] : out.filter { $0.style > 0 } + [first]
        }
        return out
    }

    /// Where a slice starts along the slanted row, so that all have the same area.
    static func edge(_ i: Int, _ aspect: Float) -> Float {
        let share = Float(i) / Float(Cartridge.all.count), whole = aspect + Projector.slant
        // The corners are triangles.
        let corner = Projector.slant / 2 / aspect
        if share < corner { return (2 * Projector.slant * share * aspect).squareRoot() / whole }
        if share > 1 - corner { return 1 - (2 * Projector.slant * (1 - share) * aspect).squareRoot() / whole }
        return (share * aspect + Projector.slant / 2) / whole
    }

    // MARK: Words

    private static let lines = ["garoa", "substantivo feminino", "1. chuva fina e persistente", "2. São Paulo, a terra da garoa"]
    /// When each line of the opening starts, and how many letters it writes per second.
    static let typing: [(start: Double, pace: Double)] = [(0.8, 7), (1.9, 26), (2.9, 24), (4.1, 24)]

    /// A dictionary entry, over the dark.
    private func opening(_ out: inout Picture, _ t: Double, _ width: Int, _ height: Int) {
        for i in out.layers.indices { out.layers[i].span.w = Teaser.ease(t, parts.city - 0.1, 1.1) * 1.01 }
        title(&out, Teaser.ease(t, parts.city + 7.4 * Teaser.beat(0), 0.7) * (1 - Teaser.ease(t, shots[0].end - 0.6, 0.45)), width, height)
        let shown = 1 - Teaser.ease(t, parts.city - 0.35, 0.6)
        guard shown > 0 else { return }
        let unit = max(1, height / 180)
        let c = Sheet(Letters.plain.width(Teaser.lines[3]) + 8, 92)
        for (i, line) in Teaser.lines.enumerated() {
            let count = min(line.count, max(0, Int((t - Teaser.typing[i].start) * Teaser.typing[i].pace)))
            let (text, y) = (Letters.plain.set(String(line.prefix(count))), [8, 42, 60, 74][i])
            if i == 0 { for p in Letters.bold.set(String(line.prefix(count))).points { c.fill(p.x * 3, y + p.y * 3, 3, 3, 0xF8F6EE) } } else { c.points(text, 0, y, i == 1 ? 0x7F93B8 : 0xDCE2EC) }
            let writing = t >= Teaser.typing[i].start - 0.3 && (i == 3 || t < Teaser.typing[i + 1].start - 0.3)
            if writing && (count < line.count && count > 0 || Int(t * 2.5) % 2 == 0) {
                if i == 0 { c.fill(Letters.bold.set(String(line.prefix(count))).width * 3 + 4, y, 9, 21, 0xE7352B) } else { c.fill(text.width + 2, y, 4, 7, 0xE7352B) }
            }
        }
        out.stamps.append(Stamp(image: c.image, x: (width - c.width * unit) / 2, y: (height - c.height * unit) / 2, unit: unit, opacity: shown))
    }

    /// The controls of the piece, driven by a pointer and by the keys of the menu.
    private func controls(_ out: inout Picture, _ t: Double, _ width: Int, _ height: Int) {
        let (unit, beat, scene) = (Hud.unit(width, height), Teaser.beat(0), out.layers.last!.scene)
        let from = parts.desk + beat
        guard t >= from else { return }
        var status = Status(style: chosen(t), hour: scene.hour, garoa: t >= click ? 1 : 0, camera: scene.camera, aspect: Float(width) / Float(height), tube: true)
        if t >= parts.menu {
            var menu = Menu(paused: false, style: chosen(t), music: 6, ambience: 6)
            menu.chosen = min(2, Int((t - parts.menu) / beat))
            status.menu = menu
        }
        let panels = Hud.panels(status, width: width / unit, height: height / unit)
        // They come in from the edges, one interface pixel at a time.
        let away = t < parts.menu ? 1 - Teaser.ease(t, from, 0.4) : 0
        for panel in panels {
            let drop = Int(away * 90) * (panel.name == "bar" ? 1 : -1)
            out.stamps.append(Stamp(image: panel.image, x: panel.x * unit, y: (panel.y + drop) * unit, unit: unit))
        }
        guard t < parts.menu, t > from + beat, let bar = panels.first(where: { $0.name == "bar" }), let key = bar.areas.first(where: { $0.command == .garoa })?.box else { return }
        let k = smoother(Float((t - from - beat) / (click - from - beat - 0.15)))
        let goal = P2(Float(key.x + key.w * 3 / 4), Float(key.y + key.h * 3 / 4)), start = P2(Float(width), Float(height)) / Float(unit) * P2(0.56, 0.52)
        let at = mix(start, goal, k)
        let pointer = Hud.pointer(style: 0, pressed: false)
        out.stamps.append(Stamp(image: pointer.image, x: Int(at.x) * unit - pointer.hot.0 * unit, y: Int(at.y) * unit - pointer.hot.1 * unit, unit: unit, opacity: 1 - Teaser.ease(t, click + 0.7, 0.3)))
    }

    private func closing(_ out: inout Picture, _ t: Double, _ width: Int, _ height: Int) {
        let beat = Teaser.beat(0), unit = max(1, Int((Float(height) / 300).rounded()))
        // Gone before the city is dark.
        let leaves = 1 - Teaser.ease(t, Teaser.duration - 2.6, 1.6)
        title(&out, Teaser.ease(t, parts.last + 2 * beat, 0.7) * leaves, width, height)
        let shown = Teaser.ease(t, parts.last + 6 * beat, 0.5) * leaves
        guard shown > 0 else { return }
        out.stamps.append(Stamp(image: address, x: (width - address.width * unit) / 2, y: height * 71 / 100, unit: unit, opacity: shown))
    }

    private func title(_ out: inout Picture, _ shown: Float, _ width: Int, _ height: Int) {
        guard shown > 0 else { return }
        let unit = max(1, height / 170)
        out.stamps.append(Stamp(image: logo, x: (width - logo.width * unit) / 2, y: (height - logo.height * unit) / 2, unit: unit, opacity: shown))
    }
}

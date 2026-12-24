import CoreGraphics

/// The controls as buttons for the fingers: a picture over a word, two points of the screen in each pixel.
/// An upright screen has them all in one bar, a wide one has a group under each thumb and the styles between them.
struct Pad {
    typealias Key = (item: Int, box: Box)

    private static let (tall, low) = (24, 18)
    /// Controls of the first group.
    private static let first = 5

    /// The bar with the styles, and the two groups when they stand on their own.
    private(set) var bar = Box(0, 0, 0, 0)
    private(set) var sides: [Box] = []
    /// Buttons of the bar or of each side, from the corner of their panel.
    private(set) var keys: [[Key]] = []
    private var slots = (x: 0, y: 0, step: 0)

    /// Screen pixels for each pixel of the interface.
    static func unit(_ width: Int, _ height: Int, density: Float) -> Int {
        var unit = max(1, Int((2 * density).rounded()))
        while unit > 1 && (width < height ? width / unit < 186 : width / unit < 300 || height / unit < 168) { unit -= 1 }
        return unit
    }

    init(_ face: Face, _ width: Int, _ height: Int) {
        let e = face.edge
        let all = Array(Control.all.indices)
        let (left, right) = (all.prefix(Pad.first), all.dropFirst(Pad.first))
        if width < height {
            let inner = min(width - 2, 240) - e * 2
            var y = e + Hud.slot.h + 3
            var list: [Key] = []
            for row in [left, right] where !row.isEmpty {
                list += Pad.row(row, e, y, inner, Pad.tall)
                y += Pad.tall + 1
            }
            keys = [list]
            slots = (e, e, inner / 10)
            slots.x += (inner - slots.step * 10 + 1) / 2
            bar = Box((width - inner) / 2 - e, height - y + 1 - e - 1, inner + e * 2, y - 1 + e)
        } else {
            let rows = [left.filter { Control.all[$0].paired }.map { [$0] } + [left.filter { !Control.all[$0].paired }], stride(from: right.startIndex, to: right.endIndex, by: 2).map { Array(right[$0..<min($0 + 2, right.endIndex)]) }]
            let most = rows.map(\.count).max()!
            // The small map stays free above the right hand.
            let tall = max(Pad.low, min(Pad.tall, (height - Hud.mapBottom(face) - e * 2 - 3) / most - 1))
            let inner = 52
            for (side, list) in rows.enumerated() {
                keys.append(list.enumerated().flatMap { Pad.row($1[...], e, e + $0 * (tall + 1), inner, tall) })
                let h = list.count * (tall + 1) - 1 + e * 2
                sides.append(Box(side == 0 ? 1 : width - inner - e * 2 - 1, height - h - 1, inner + e * 2, h))
            }
            let room = min(220, sides[1].x - sides[0].right - 6 - e * 2)
            slots = (e, e, room / 10)
            bar = Box((sides[0].right + sides[1].x - room) / 2 - e, height - Hud.slot.h - e * 2 - 1, room + e * 2, Hud.slot.h + e * 2)
        }
    }

    /// Buttons as wide as their words need, with the rest of the row shared among them.
    private static func row(_ items: ArraySlice<Int>, _ x: Int, _ y: Int, _ inner: Int, _ tall: Int) -> [Key] {
        let need = items.map { i in
            let word = Letters.tiny(Control.all[i].word).width
            return Control.all[i].paired ? max(38, word + 4) : max(18, word + 1)
        }
        let spare = inner - need.reduce(items.count - 1, +)
        var left = x
        return zip(items, need).enumerated().map { k, key in
            let w = key.1 + spare * (k + 1) / items.count - spare * k / items.count
            defer { left += w + 1 }
            return (key.0, Box(left, y, w, tall))
        }
    }

    /// Where a style is pressed, and where its picture goes. From the corner of the bar.
    func slot(_ i: Int) -> (area: Box, picture: Box) {
        let area = Box(slots.x + i * slots.step, slots.y, slots.step, Hud.slot.h)
        return (area, Hud.slot.moved(area.x + (slots.step - Hud.slot.w) / 2, slots.y))
    }
}

extension Hud {
    /// The panels for the fingers, each with how to draw it.
    static func pads(_ face: Face, _ s: Status, _ lit: [State], _ width: Int, _ height: Int) -> [(name: String, draw: () -> Panel)] {
        let pad = Pad(face, width, height)
        func panel(_ name: String, _ at: Box, _ draw: @escaping (Sheet) -> [(Box, Command)]) -> (String, () -> Panel) {
            (name, {
                let c = Sheet(at.w, at.h)
                face.panel(c, c.box)
                let areas = draw(c)
                return Panel(name: name, image: c.image, x: at.x, y: at.y, areas: areas.map { ($0.0.moved(at.x, at.y), $0.1) })
            })
        }
        func slots(_ c: Sheet) -> [(Box, Command)] {
            (0..<10).map { i in
                let (area, picture) = pad.slot(i)
                face.slot(c, picture, i, on: s.style == i, near: s.hovered == i)
                return (area, .style(i))
            }
        }
        func buttons(_ c: Sheet, _ keys: [Pad.Key]) -> [(Box, Command)] { keys.flatMap { button(face, c, Control.all[$0.item], lit[$0.item], $0.box, s.held) } }
        if pad.sides.isEmpty { return [panel("bar", pad.bar) { slots($0) + buttons($0, pad.keys[0]) }] }
        return [panel("bar", pad.bar, slots)] + zip(["left", "right"], pad.sides.indices).map { name, i in panel(name, pad.sides[i]) { buttons($0, pad.keys[i]) } }
    }

    /// Draws a button and returns where it is pressed. A pair takes each half for its own way.
    private static func button(_ face: Face, _ c: Sheet, _ control: Control, _ state: State, _ b: Box, _ held: Command?) -> [(Box, Command)] {
        guard let command = control.command else { return [] }
        let half = b.w / 2
        let areas = control.paired ? [(Box(b.x, b.y, half, b.h), opposite(command)), (Box(b.x + half, b.y, b.w - half, b.h), command)] : [(b, command)]
        let ink = face.cap(c, b, on: state == .on || !control.paired && held == command)
        if control.paired, let (box, _) = areas.first(where: { $0.1 == held }) { _ = face.cap(c, box, on: true) }
        let word = Letters.tiny(control.word)
        let art = Icon.buttons[control.label] ?? []
        let (top, middle) = (b.y + max(1, (b.h - 21) / 2 + 1), b.x + b.w / 2)
        func draw(_ art: [String], _ x: Int, flipped: Bool = false) {
            let y = top + (11 - art.count) / 2
            for (j, row) in art.enumerated() { for (i, dot) in row.enumerated() where dot == "#" { c.dot(x + (flipped ? row.count - 1 - i : i), y + j, ink) } }
        }
        if control.paired {
            let wide = art[0].count
            if control.label == "girar" {
                draw(art, b.x + (half - wide) / 2)
                draw(art, b.right - (half - wide) / 2 - wide, flipped: true)
            } else {
                draw(art, middle - wide / 2)
                draw(Icon.back, b.x + 4)
                draw(Icon.back, b.right - 4 - Icon.back[0].count, flipped: true)
            }
        } else if let wide = art.first?.count {
            draw(art, middle - wide / 2)
            if state == .off { for k in 0..<13 { for d in 0...1 { c.dot(middle - 6 + k + d, top + 11 - k, d == 0 ? ink : face.alarm) } } }
        }
        c.points(word, middle - word.width / 2, b.bottom - 7, ink)
        return areas
    }
}

extension Icon {
    static let back = ["...#", "..##", ".###", "####", ".###", "..##", "...#"]
    /// One colour each, by the word of the control.
    static let buttons: [String: [String]] = [
        "girar": ["...#....", "..##....", ".#######", "########", ".##...##", "..##...#", "...#...#", "......##", ".######.", ".#####.."],
        "lugares": ["..#####..", ".#######.", "###...###", "##.....##", "###...###", ".#######.", ".#######.", "..#####..", "...###...", "....#...."],
        "hora": [".....#.....", ".#...#...#.", "..#.....#..", "....###....", "...#####...", "##.#####.##", "...#####...", "....###....", "..#.....#..", ".#...#...#.", ".....#....."],
        "passeio": ["##.......", "####.....", "######...", "########.", "#########", "########.", "######...", "####.....", "##......."],
        "menu": ["###########", "###########", "...........", "...........", "###########", "###########", "...........", "...........", "###########", "###########"],
        "cidade": ["....####....", "....#..#....", "....####.###", "###.#..#.#.#", "#.#.####.###", "###.#..#.#.#", "#.#.####.###", "###.#..#.#.#", "############", "############"],
        "placas": ["....#.......", "#########...", "###########.", "############", "###########.", "#########...", "....#.......", "....#.......", "....#.......", "...###......"],
        "garoa": ["....####....", "..#######...", ".#########..", "############", "############", ".##########.", "............", "..#..#..#...", ".#..#..#....", ".#..#..#...."],
        "tubo": ["..#......#..", "...##..##...", "############", "#........###", "#........#.#", "#........###", "#........#.#", "#........###", "############", ".##......##."],
        "maquete": [".....##.....", "...##..##...", ".##......##.", "###......###", "#..##..##..#", "#....##....#", "#....##....#", "###..##..###", "..##.##.##..", "....####....", ".....##....."],
        "som": ["....#....#..", "...##.#...#.", "..###..#..#.", "#####..#..#.", "#####..#..#.", "#####..#..#.", "..###..#..#.", "...##.#...#.", "....#....#.."],
        "gravar": ["...#####...", ".##.....##.", ".#..###..#.", "#..#####..#", "#.#######.#", "#.#######.#", "#.#######.#", "#..#####..#", ".#..###..#.", ".##.....##.", "...#####..."],
        "tela": ["####....####", "##........##", "#..........#", "#..........#", "............", "............", "#..........#", "#..........#", "##........##", "####....####"],
    ]
}

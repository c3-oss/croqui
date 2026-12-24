import CoreGraphics
import Foundation

/// One piece of the controls, ready to show. Positions count interface pixels from the top left.
struct Panel {
    let name: String
    let image: CGImage
    let x, y: Int
    /// Where it takes clicks, in pixels of the screen.
    let areas: [(box: Box, command: Command)]

    var box: Box { Box(x, y, image.width, image.height) }
}

/// Lays out the controls and draws them in the manner of the current style.
enum Hud {
    nonisolated(unsafe) private static var made: [String: (key: String, panel: Panel)] = [:]
    static let slot = Box(0, 0, 16, 21)
    private static let (row, gap) = (11, 9)

    /// Screen pixels for each interface pixel in a window of this size, which has `density` of them in a point.
    static func unit(_ width: Int, _ height: Int, density: Float = 1) -> Int {
        if Control.fingers { return Pad.unit(width, height, density: density) }
        var unit = max(2, Int((Float(min(height, width)) / 480).rounded()))
        while unit > 1 && width / unit < 350 { unit -= 1 }
        return unit
    }

    /// Everything on the screen, from back to front. A piece that did not change keeps its image.
    static func panels(_ s: Status, width: Int, height: Int) -> [Panel] {
        let style = s.style ?? 0
        let face = Face.all[style]
        let size = "\(style) \(width) \(height)"
        var out: [Panel] = []
        func add(_ name: String, _ key: String, _ draw: () -> Panel) {
            if let ready = made[name], ready.key == key { return out.append(ready.panel) }
            let panel = draw()
            made[name] = (key, panel)
            out.append(panel)
        }
        if let menu = s.menu {
            let place = Opening(face, menu, width, height)
            add("title", size + " \(place.y)") { title(face, place) }
            add("menu", size + " \(menu)") { opening(face, menu, place) }
            if !Control.menu.isEmpty { add("hints", size + " \(place.y)") { hints(face, place) } }
        } else {
            let lit = Control.all.map { state($0, s) }
            let key = size + " \(lit) \(s.style ?? -1) \(s.hovered ?? -1)"
            if Control.fingers { pads(face, s, lit, width, height).forEach { add($0.name, key + " \(s.held.map { "\($0)" } ?? "")", $0.draw) } } else { add("bar", key) { bar(face, s, lit, width, height) } }
            let frame = window(s)
            add("map", size + " \(s.town) \(frame) \(Chart.quarter(s.camera.yaw)) \(Int(s.hour * 6)) \(Int(s.garoa * 5))") { map(face, s, frame, width) }
            if let hovered = s.hovered {
                let cartridge = Cartridge.all[hovered]
                add("note", size + " \(hovered)") { note(face, cartridge.name, cartridge.note, hovered, width, height) }
            }
        }
        if s.hovered == nil || s.menu != nil, let text = s.note { add("note", size + " \(text) \(s.menu != nil)") { note(face, "", text, nil, width, height, low: s.menu != nil) } }
        if let seconds = s.recording { add("badge", size + " \(seconds)") { badge(face, seconds) } }
        return out
    }

    // MARK: Bar

    enum State { case plain, on, off }

    private static func state(_ control: Control, _ s: Status) -> State {
        switch control.command {
        case .tour: s.touring ? .on : .plain
        case .garoa: s.garoa > 0.5 ? .on : .plain
        case .smooth: s.style == nil ? .on : .plain
        case .lens: s.tube ? .on : .plain
        case .record: s.recording != nil ? .on : .plain
        case .signs: s.signs ? .plain : .off
        case .sound: s.sound ? .plain : .off
        default: .plain
        }
    }

    /// Controls one above the other that share the width of their keys.
    private struct Column {
        let items: [Int]
        let keys, words: Int
        var width: Int { keys + 3 + words }

        init(_ face: Face, _ items: [Int], _ all: [Control]) {
            self.items = items
            keys = items.map { Hud.caps(face, all[$0]).reduce(-1) { $0 + $1.1 + 1 } }.max()!
            words = items.map { face.letters.width(all[$0].label) }.max()!
        }

        static func split(_ face: Face, _ range: Range<Int>, _ rows: Int, _ all: [Control]) -> [Column] {
            stride(from: range.lowerBound, to: range.upperBound, by: rows).map { Column(face, Array($0..<min($0 + rows, range.upperBound)), all) }
        }

        static func width(_ columns: [Column]) -> Int { columns.reduce(-Hud.gap) { $0 + $1.width + Hud.gap } }
    }

    private static func caps(_ face: Face, _ control: Control) -> [(String, Int)] {
        control.key.split(separator: " ").map {
            // The marks of the clock keys are too small to read as they are.
            let text = $0 == "." ? "▪" : $0 == "," ? "◂" : String($0)
            return (text, max(9, face.keys.width(text) + 4))
        }
    }

    /// Draws a control and returns where each part of it takes clicks.
    private static func cell(_ face: Face, _ c: Sheet, _ control: Control, _ state: State, _ x: Int, _ y: Int, keys width: Int) -> [(Box, Command)] {
        let caps = caps(face, control)
        var areas: [(Box, Command)] = []
        var left = x
        for (i, (text, _)) in caps.enumerated() {
            let right = x + (width + 1) * (i + 1) / caps.count - 1
            let box = Box(left, y, right - left, 10)
            let ink = face.cap(c, box, on: state == .on)
            c.text(text, box.x + (box.w - face.keys.width(text) + 1) / 2, box.y + 1, face.keys, ink)
            if let command = control.command { areas.append((box, i == 0 && caps.count == 2 ? opposite(command) : command)) }
            left = right + 1
        }
        let words = face.letters.width(control.label)
        face.word(c, control.label, x + width + 3, y + 1, state == .off ? face.faint : nil)
        if state == .off { c.fill(x + width + 2, y + 5, words + 2, 1, face.ink) }
        if let command = control.command { areas.append((Box(x + width, y, words + 4, 10), command)) }
        return areas
    }

    /// The first of a pair of keys goes the other way.
    static func opposite(_ command: Command) -> Command {
        switch command {
        case .turn(let by): .turn(-by)
        case .place(let by): .place(-by)
        case .nextHour(let by): .nextHour(-by)
        default: command
        }
    }

    /// Where the bar and its slots go.
    private struct Shelf {
        var box = Box(0, 0, 0, 0)
        var slots = (x: 0, y: 0)
        var columns: [(Column, Int, Int)] = []

        init(_ face: Face, _ width: Int, _ height: Int) {
            let all = Control.all
            let belt = Hud.slot.w * 10 + 9
            let (left, right) = (Column.split(face, 0..<8, 2, all), Column.split(face, 8..<all.count, 2, all))
            let (a, b) = (Column.width(left), Column.width(right))
            let limit = width - 8 - face.edge * 2
            var x = 0
            func lay(_ list: [Column], _ y: Int, middle: Bool = false) {
                for column in list {
                    columns.append((column, x, middle && column.items.count == 1 ? y + Hud.row / 2 : y))
                    x += column.width + Hud.gap
                }
            }
            if a + b + belt + Hud.gap * 4 <= limit {
                lay(left, 0)
                slots = (x + Hud.gap, 0)
                x += belt + Hud.gap * 3
                lay(right, 0, middle: true)
                box = Box(0, 0, a + b + belt + Hud.gap * 4, Hud.slot.h)
            } else {
                let rows = (2...all.count).first { Column.width(Column.split(face, 0..<all.count, $0, all)) <= limit } ?? all.count
                let list = Column.split(face, 0..<all.count, rows, all)
                let inner = max(belt, Column.width(list))
                x = (inner - Column.width(list)) / 2
                lay(list, Hud.slot.h + 5)
                slots = ((inner - belt) / 2, 0)
                box = Box(0, 0, inner, Hud.slot.h + 5 + rows * Hud.row - 1)
            }
            let e = face.edge
            box = Box((width - box.w) / 2 - e, height - box.h - e * 2 - 5, box.w + e * 2, box.h + e * 2)
        }
    }

    private static func bar(_ face: Face, _ s: Status, _ lit: [State], _ width: Int, _ height: Int) -> Panel {
        let shelf = Shelf(face, width, height)
        let c = Sheet(shelf.box.w, shelf.box.h)
        face.panel(c, c.box)
        var areas: [(Box, Command)] = []
        for (column, x, y) in shelf.columns {
            for (k, item) in column.items.enumerated() { areas += cell(face, c, Control.all[item], lit[item], face.edge + x, face.edge + y + k * row, keys: column.keys) }
        }
        for i in 0..<10 {
            let box = slot.moved(face.edge + shelf.slots.x + i * (slot.w + 1), face.edge + shelf.slots.y)
            face.slot(c, box, i, on: s.style == i, near: s.hovered == i)
            areas.append((box, .style(i)))
        }
        return Panel(name: "bar", image: c.image, x: shelf.box.x, y: shelf.box.y, areas: areas.map { ($0.0.moved(shelf.box.x, shelf.box.y), $0.1) })
    }

    // MARK: Map

    /// The current view as a frame on the chart.
    private static func window(_ s: Status) -> Box {
        let middle = Chart.place(s.camera.x, s.camera.z, Chart.quarter(s.camera.yaw))
        let half = s.camera.half(s.aspect) * (Float(Chart.width) / 2 / (City.extent * Float(2).squareRoot()))
        let (w, h) = (max(5, Int((half.x * 2).rounded())), max(4, Int((half.y * 2).rounded())))
        return Box(Int(middle.x.rounded()) - w / 2, Int(middle.y.rounded()) - h / 2, w, h)
    }

    private static func corner(_ face: Face, _ width: Int) -> (x: Int, y: Int) { (width - Chart.width - face.edge * 2 - margin, margin) }
    private static var margin: Int { Control.fingers ? 1 : 6 }
    static func mapBottom(_ face: Face) -> Int { margin + Chart.height + 17 + face.edge * 2 }

    private static func map(_ face: Face, _ s: Status, _ frame: Box, _ width: Int) -> Panel {
        let e = face.edge
        let c = Sheet(Chart.width + e * 2, Chart.height + 17 + e * 2)
        face.panel(c, c.box)
        let chart = Box(e, e, Chart.width, Chart.height)
        face.map(c, chart, Chart.read(s.town, Chart.quarter(s.camera.yaw)))
        let (left, top) = (max(0, frame.x), max(0, frame.y))
        let view = Box(e + left, e + top, min(Chart.width, frame.right) - left, min(Chart.height, frame.bottom) - top)
        if view.w > 2 && view.h > 2 {
            c.frame(Box(view.x - 1, view.y - 1, view.w + 2, view.h + 2), face.halo)
            c.frame(view, face.view)
        }
        face.clock(c, Box(e, e + Chart.height + 2, Chart.width, 15), s.hour, s.garoa)
        let at = corner(face, width)
        return Panel(name: "map", image: c.image, x: at.x, y: at.y, areas: [])
    }

    /// Place of the city under a point of the screen, when it falls on the small map.
    static func spot(_ x: Int, _ y: Int, _ s: Status, width: Int, height: Int) -> (x: Float, z: Float)? {
        guard s.menu == nil else { return nil }
        let face = Face.all[s.style ?? 0]
        let at = corner(face, width)
        let (px, py) = (x - at.x - face.edge, y - at.y - face.edge)
        guard Box(0, 0, Chart.width, Chart.height).contains(px, py) else { return nil }
        return Chart.ground(Float(px) + 0.5, Float(py) + 0.5, Chart.quarter(s.camera.yaw)).map { ($0.x, $0.y) }
    }

    // MARK: Notes

    private static func note(_ face: Face, _ name: String, _ text: String, _ slot: Int?, _ width: Int, _ height: Int, low: Bool = false) -> Panel {
        let e = face.edge
        let (first, second) = (name.isEmpty ? 0 : face.loud.width(name) + 7, face.letters.width(text))
        // A narrow screen has the name over the words.
        let folded = first > 0 && first + second + e * 2 + 6 > width - 8
        let c = Sheet((folded ? max(first - 7, second) : first + second) + e * 2 + 6, (folded ? 23 : 13) + e * 2)
        face.panel(c, c.box)
        if first > 0 { face.word(c, name, e + 3, e + 3, face.strong, bold: true) }
        face.word(c, text, e + 3 + (folded ? 0 : first), e + (folded ? 13 : 3))
        let (middle, top) = perch(face, slot, width, height)
        return Panel(name: "note", image: c.image, x: max(4, min(width - c.width - 4, middle - c.width / 2)), y: (low ? height - 5 : top - 3) - c.height, areas: [])
    }

    /// Where a note goes: the middle of a style or of the screen, and the top of the bar.
    private static func perch(_ face: Face, _ slot: Int?, _ width: Int, _ height: Int) -> (Int, Int) {
        if Control.fingers {
            let pad = Pad(face, width, height)
            return (slot.map { pad.bar.x + pad.slot($0).area.x + pad.slot($0).area.w / 2 } ?? width / 2, pad.bar.y)
        }
        let shelf = Shelf(face, width, height)
        return (slot.map { shelf.box.x + face.edge + shelf.slots.x + $0 * (Hud.slot.w + 1) + Hud.slot.w / 2 } ?? width / 2, shelf.box.y)
    }

    private static func badge(_ face: Face, _ seconds: Int) -> Panel {
        let e = face.edge
        let text = String(format: "REC %d:%02d", seconds / 60, seconds % 60)
        let c = Sheet(face.loud.width(text) + 9 + e * 2 + 4, 11 + e * 2)
        face.panel(c, c.box)
        if seconds % 2 == 0 { c.text("●", e + 2, e + 2, .plain, face.alarm) }
        face.word(c, text, e + 11, e + 2, face.strong, bold: true)
        // Below the buttons of the window.
        let at = c.box.moved(margin, Control.fingers ? margin : 32)
        return Panel(name: "badge", image: c.image, x: at.x, y: at.y, areas: [(at, .record)])
    }

    // MARK: Opening

    /// Where the title, the menu and its hints go.
    private struct Opening {
        let x, y, line, labels, values: Int
        let title, menu, hints: Box

        init(_ face: Face, _ menu: Menu, _ width: Int, _ height: Int) {
            labels = menu.items.map { face.loud.width(Menu.label($0)) }.max()!
            values = max(Menu.steps * 5 - 1, (Cartridge.all.map(\.name) + Town.all.map(\.name)).map { face.letters.width($0) }.max()!) + 20
            let logo = Logo.shared
            let least = 8 + labels + values + 2 + face.edge * 2
            let w = least + max(4, min(12, width - 8 - least))
            let frame = face.edge * 2 + max(0, face.head - face.edge + 3)
            if Control.fingers {
                // The name of the piece goes above the menu, or beside it on a wide screen.
                let upright = width < height
                line = min(22, (height - (upright ? logo.height + 6 : 4) - frame) / menu.items.count)
                let h = menu.items.count * line + frame
                y = upright ? (height - logo.height - 2 - h) / 2 : (height - h) / 2
                x = upright ? (width - w) / 2 : width - w - max(4, (width - w - logo.width) / 3)
                title = Box(upright ? (width - logo.width) / 2 : (x - logo.width) / 2, upright ? y : (height - logo.height) / 2, logo.width, logo.height)
                self.menu = Box(x, upright ? title.bottom + 2 : y, w, h)
                hints = Box(0, 0, 0, 0)
                return
            }
            line = 13
            let h = menu.items.count * line + frame
            let low = 10 + face.edge * 2
            let tall = logo.height + 2 + h + 4 + low
            y = max(4, (height - tall) / 2 - height / 40)
            x = max(6, min((width - max(w, logo.width)) / 2, width / 11))
            title = Box(x + (w - logo.width) / 2, y, logo.width, logo.height)
            self.menu = Box(x, title.bottom + 2, w, h)
            let columns = Control.menu.indices.map { Column(face, [$0], Control.menu) }
            let span = Column.width(columns) + face.edge * 2
            hints = Box(max(4, x + (w - span) / 2), self.menu.bottom + 4, span, low)
        }
    }

    private static func title(_ face: Face, _ place: Opening) -> Panel {
        return Panel(name: "title", image: title(face), x: place.title.x, y: place.title.y, areas: [])
    }

    private static func opening(_ face: Face, _ menu: Menu, _ place: Opening) -> Panel {
        let (box, e) = (place.menu, face.edge)
        let c = Sheet(box.w, box.h)
        face.window(c, c.box)
        var areas: [(Box, Command)] = []
        for (i, item) in menu.items.enumerated() {
            let line = Box(e, box.h - e - (menu.items.count - i) * place.line, box.w - e * 2, place.line)
            let y = line.y + (line.h - 7) / 2
            let chosen = i == menu.chosen
            let ink = face.line(c, line, chosen: chosen)
            face.word(c, Menu.label(item), line.x + 8, y, ink, bold: true)
            let (left, right) = (line.right - place.values, line.right - 2)
            if [.town, .style, .music, .ambience].contains(item) {
                c.text("‹", left + 2, y, .plain, chosen ? ink : face.faint)
                c.text("›", right - 5, y, .plain, chosen ? ink : face.faint)
                let reach = Control.fingers ? 26 : 12
                areas.append((Box(left - 2, line.y, reach, line.h), .change(i, -1)))
                areas.append((Box(right + 2 - reach, line.y, reach, line.h), .change(i, 1)))
                let middle = (left + right) / 2
                if item == .style || item == .town {
                    let name = item == .town ? Town.all[menu.town].name : Cartridge.all[menu.style].name
                    face.word(c, name, middle - face.letters.width(name) / 2, y, ink)
                } else {
                    let value = item == .music ? menu.music : menu.ambience
                    let start = middle - (Menu.steps * 5 - 1) / 2
                    for k in 0..<Menu.steps { face.step(c, Box(start + k * 5, y, 4, 7), full: k < value, chosen: chosen) }
                }
            }
            areas.append((line, .press(i)))
        }
        return Panel(name: "menu", image: c.image, x: box.x, y: box.y, areas: areas.map { ($0.0.moved(box.x, box.y), $0.1) })
    }

    private static func hints(_ face: Face, _ place: Opening) -> Panel {
        let c = Sheet(place.hints.w, place.hints.h)
        face.panel(c, c.box)
        var x = face.edge
        for i in Control.menu.indices {
            let column = Column(face, [i], Control.menu)
            _ = cell(face, c, Control.menu[i], .plain, x, face.edge, keys: column.keys)
            x += column.width + gap
        }
        return Panel(name: "hints", image: c.image, x: place.hints.x, y: place.hints.y, areas: [])
    }

    // MARK: Signs and pointers

    /// Name plate of a place, one image pixel for each pixel of the picture.
    static func sign(_ name: String, _ note: String, style: Int) -> CGImage {
        guard style > 0 else { return Plate.pixelSign(name, note) }
        let face = Face.all[style]
        let pad = face.edge + 4
        let c = Sheet(max(face.loud.width(name), face.letters.width(note)) + pad * 2, 21 + pad * 2 - 2)
        face.panel(c, c.box)
        face.word(c, name, pad, pad - 1, face.strong, bold: true)
        face.word(c, note, pad, pad + 12)
        return c.image
    }

    /// The name of the piece in the manner of a style.
    static func title(_ face: Face) -> CGImage {
        let c = Sheet(Logo.shared.width, Logo.shared.height)
        face.logo(c, Logo.shared)
        return c.image
    }

    /// Plate that opens a style in the teaser: its slot, its name and its note.
    static func chapter(_ style: Int) -> CGImage {
        let (face, cartridge) = (Face.all[style], Cartridge.all[style])
        let (pad, x) = (face.edge + 5, face.edge + 5 + slot.w * 2 + 9)
        let icon = Sheet(slot.w, slot.h)
        face.slot(icon, icon.box, style, on: true, near: false)
        let name = face.loud.set(cartridge.name)
        let c = Sheet(x + max(name.width * 2, face.letters.width(cartridge.note)) + pad + 3, slot.h * 2 + pad * 2)
        face.panel(c, c.box)
        c.paste(icon, pad, pad, by: 2)
        for p in name.points { c.fill(x + p.x * 2, pad + 8 + p.y * 2, 2, 2, face.strong) }
        face.word(c, cartridge.note, x, pad + 29)
        return c.image
    }

    /// Pointer in the colours of a style, and the pixel that points.
    static func pointer(style: Int, pressed: Bool) -> (image: CGImage, hot: (Int, Int)) {
        let look = Face.all[style].pointer
        let art = pressed ? Icon.fist : look.art
        let c = Sheet(art[0].count, art.count)
        c.sprite(art, 0, 0) { $0 == "K" ? look.line : $0 == "W" ? look.fill : $0 == "y" ? look.cuff : nil }
        return (c.image, pressed ? (7, 7) : look.art == Icon.arrow ? (0, 0) : (5, 0))
    }
}

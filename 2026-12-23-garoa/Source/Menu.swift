import Foundation

/// Everything a key, a click or a menu can ask for.
enum Command: Equatable {
    case menu, tour, garoa, smooth, lens, signs, sound, record, full, hide
    case style(Int), nextStyle(Int), town(Int), nextTown(Int), turn(Int), place(Int), hour(Float), nextHour(Int), fly(Float, Float)
    /// A line of the opening menu: point at it, press it, or move its value.
    case point(Int), press(Int), change(Int, Int)
}

/// A key and what it does, as the screen tells it. Those without a command have to be held or dragged.
struct Control {
    let key, label: String
    var command: Command?

    nonisolated(unsafe) static var all = [
        Control(key: "espaço", label: "passeio", command: .tour), Control(key: "WASD", label: "mover"), Control(key: "+ −", label: "zoom"), Control(key: "Q E", label: "girar", command: .turn(1)),
        Control(key: "[ ]", label: "lugares", command: .place(1)), Control(key: "1-5", label: "hora"), Control(key: ", .", label: "relógio"), Control(key: "G", label: "garoa", command: .garoa),
        Control(key: "C", label: "cidade", command: .nextTown(1)), Control(key: "P", label: "mapa", command: .nextStyle(1)), Control(key: "M", label: "maquete", command: .smooth), Control(key: "T", label: "tubo", command: .lens), Control(key: "L", label: "placas", command: .signs),
        Control(key: "N", label: "som", command: .sound), Control(key: "R", label: "gravar", command: .record), Control(key: "F", label: "tela", command: .full), Control(key: "H", label: "ocultar", command: .hide),
        Control(key: "esc", label: "menu", command: .menu),
    ]

    /// Set where fingers press the controls. They get larger ones.
    nonisolated(unsafe) private(set) static var fingers = false

    /// Fingers move and zoom by themselves, so they need fewer controls. The ones pressed most often come first.
    static func suitFingers() {
        fingers = true
        menu = []
        all = [
            Control(key: "Q E", label: "girar", command: .turn(1)), Control(key: "[ ]", label: "lugares", command: .place(1)), Control(key: "← →", label: "hora", command: .nextHour(1)),
            Control(key: "espaço", label: "passeio", command: .tour), Control(key: "esc", label: "menu", command: .menu), Control(key: "C", label: "cidade", command: .nextTown(1)),
            Control(key: "L", label: "placas", command: .signs), Control(key: "G", label: "garoa", command: .garoa), Control(key: "T", label: "tubo", command: .lens), Control(key: "M", label: "maquete", command: .smooth),
            Control(key: "N", label: "som", command: .sound), Control(key: "R", label: "gravar", command: .record), Control(key: "F", label: "tela", command: .full),
        ]
    }

    var paired: Bool { key.contains(" ") }
    /// What a button has room for.
    var word: String { (command == .record ? "rec" : label).uppercased() }

    /// The ones that work while the menu is open.
    nonisolated(unsafe) static var menu = [Control(key: "↑ ↓", label: "escolher"), Control(key: "← →", label: "mudar"), Control(key: "enter", label: "confirmar")]
}

/// The menu that opens the piece and that Esc brings back.
struct Menu: Equatable {
    enum Item: Equatable { case resume, explore, tour, town, style, music, ambience, quit }

    static let steps = 8
    #if os(WASI) || os(iOS)
    // Pages and phone apps do not close themselves.
    private static let last: [Item] = []
    #else
    private static let last = [Item.quit]
    #endif
    var items: [Item]
    var chosen = 0
    var style, town: Int
    /// From zero to `steps`.
    var music, ambience: Int

    /// `paused` puts "continuar" on top.
    init(paused: Bool, style: Int, town: Int = 0, music: Int, ambience: Int) {
        items = (paused ? [.resume] : []) + [.explore, .tour, .town, .style, .music, .ambience] + Menu.last
        (self.style, self.town, self.music, self.ambience) = (style, town, music, ambience)
    }

    static func label(_ item: Item) -> String {
        switch item {
        case .resume: "continuar"
        case .explore: "explorar"
        case .tour: "passeio"
        case .town: "cidade"
        case .style: "mapa"
        case .music: "música"
        case .ambience: "ambiente"
        case .quit: "sair"
        }
    }

    mutating func move(_ by: Int) { chosen = (chosen + by + items.count) % items.count }

    /// Changes the value of a line. Returns false on those that have none.
    mutating func change(_ line: Int, _ by: Int) -> Bool {
        switch items[line] {
        case .town: town = (town + by + Town.all.count) % Town.all.count
        case .style: style = (style + by + Cartridge.all.count) % Cartridge.all.count
        case .music: music = min(Menu.steps, max(0, music + by))
        case .ambience: ambience = min(Menu.steps, max(0, ambience + by))
        default: return false
        }
        return true
    }
}

/// What the controls have to show.
struct Status: Equatable {
    /// Without one the city is the smooth miniature, which borrows the controls of the first style.
    var style: Int? = 0
    var town = 0
    var hour: Float = 16.2
    var garoa: Float = 0
    var camera = Camera(x: 0, z: 0, zoom: 100)
    /// Width of the view divided by its height.
    var aspect: Float = 16 / 9
    var touring = false, tube = false, signs = true, sound = true
    /// Seconds of the recording in progress.
    var recording: Int?
    /// Words shown for a moment, and the style under the pointer.
    var note: String?
    var hovered: Int?
    /// What the finger on a button would ask for.
    var held: Command?
    /// While it is open, the other controls give way to it.
    var menu: Menu?
}

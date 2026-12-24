import Foundation
import simd

/// One of the cities: the plan every style builds on, its landmarks, the places worth a visit and a day among them.
/// The top left of the map is the far side of the opening view, where x and z are smallest.
struct Town {
    let name, note: String
    /// Degrees north of the equator.
    let latitude: Float
    /// Point of the compass at the top of the opening view, in quarter turns clockwise from north.
    var heading = 0

    // MARK: Plan

    /// Ground left open for water, valleys and cuttings, and the stretches of avenue carried over it.
    var open: [Rect] = []
    var bridges: [Rect] = []
    /// They cross the whole map and stop at landmarks and at `closed`. The one with half a width of 7 is the main avenue and runs along z = 0.
    var avenues: [Road]
    var closed: [Rect] = []
    /// Besides the landmarks, where nobody builds.
    var clear: [Rect] = []
    /// Blocks centred beyond it are the plain outskirts.
    var core = Rect(-246, -214, 246, 252)
    var landmarks: [Rect]
    /// Low landmarks and how much of their base a building in front may cover.
    var views: [(Rect, Float)] = []
    var district: (Float, Float) -> District
    var build: (City) -> Void

    // MARK: Life

    /// Where the sidewalks of avenues along x are crowded.
    var busy: [Rect] = []
    var trains: [Line] = []
    /// Where vultures circle, four over the first point and three over the second.
    var thermals: [P3] = []
    /// Middle and height of water along x where the boats of 1900 go.
    var channel: (z: Float, y: Float)?
    /// Flying traffic of the city of neon: along x, where, how high and which way.
    var flights: [(Bool, Float, Float, Float)]

    // MARK: Visit

    /// The first one is where a visit begins.
    var places: [Place]
    var day: [Stop]
    /// How far the view may go.
    var reach = Rect(-262, -212, 244, 244)
    /// What the small map shows besides avenues and places.
    var water: [Rect] = []
    var parks: [Rect] = []
    /// Tells water from land where the coast is not straight.
    var sea: ((Float, Float) -> Bool)?

    init(
        _ name: String, _ note: String, latitude: Float, heading: Int = 0, avenues: [Road], landmarks: [Rect], places: [Place], day: [Stop],
        district: @escaping (Float, Float) -> District, build: @escaping (City) -> Void, _ more: (inout Town) -> Void = { _ in }
    ) {
        (self.name, self.note, self.latitude, self.heading) = (name, note, latitude, heading)
        (self.avenues, self.landmarks, self.places, self.day, self.district, self.build) = (avenues, landmarks, places, day, district, build)
        let heights: [Float] = [15, 24, 19, 28, 22, 26, 18, 32]
        flights = avenues.enumerated().map { n, road in (road.alongX, road.center + road.half * 0.4, heights[n % heights.count], n % 2 == 0 ? 1 : -1) }
        more(&self)
    }

    static let all: [Town] = [saoPaulo, jundiai, rio, brasilia, salvador]

    /// A city by its number or by the first letters of its name.
    static func find(_ word: String) -> Int? {
        guard !word.isEmpty else { return nil }
        let plain = { (s: String) in String(s.lowercased().map(Letters.base)).filter { $0.isLetter } }
        return Int(word).flatMap { all.indices.contains($0 - 1) ? $0 - 1 : nil } ?? all.firstIndex { plain($0.name).hasPrefix(plain(word)) }
    }

    func place(_ name: String) -> Place { places.first { $0.name == name }! }

    /// Tallest building on a lot that keeps every view open from the default heading, where height `h` hides `h` units of ground along -x and -z.
    func clearance(_ r: Rect) -> Float {
        views.reduce(Float.infinity) { limit, view in
            let near = max(0, r.x0 - view.0.x1, r.z0 - view.0.z1)
            let far = min(r.x1 - view.0.x0, r.z1 - view.0.z0)
            return far - near > 1.2 ? min(limit, near + view.1) : limit
        }
    }

    /// Whether a point is on a landmark.
    func taken(_ x: Float, _ z: Float, _ margin: Float = 0) -> Bool { landmarks.contains { $0.grown(margin).contains(x, z) } }
    /// Whether a point has ground under it.
    func dry(_ x: Float, _ z: Float, _ margin: Float = 0) -> Bool { !open.contains { $0.grown(margin).contains(x, z) } }
}

/// Track along x with its trains.
struct Line {
    var z, y, way, phase: Float
    var cars, color: Int
    var from: Float = -250
    var to: Float = 290
    /// Its trains lie on the track in the city of ruins.
    var wrecked = false
}

struct Place {
    var name, note: String
    var x, z, zoom: Float

    var camera: Camera { Camera(x: x, z: z, zoom: zoom) }
}

/// A view the tour holds for a while: a place, or a point of the map when it has no name.
struct Stop {
    var name: String?
    var hour, garoa, hold: Float
    /// Height of the view, or a factor of the one of its place.
    var zoom: Float
    var drift: P3
    var turn: Float
    var shift: P2

    static func at(_ name: String, _ hour: Float, garoa: Float = 0, hold: Float = 5.6, zoom: Float = 1, drift: P3 = P3(0.5, 0, -0.05), turn: Float = 0, shift: P2 = .zero) -> Stop {
        Stop(name: name, hour: hour, garoa: garoa, hold: hold, zoom: zoom, drift: drift, turn: turn, shift: shift)
    }

    static func over(_ x: Float, _ z: Float, _ zoom: Float, _ hour: Float, garoa: Float = 0, hold: Float = 5, drift: P3 = P3(0, 0, 0), turn: Float = 0) -> Stop {
        Stop(name: nil, hour: hour, garoa: garoa, hold: hold, zoom: zoom, drift: drift, turn: turn, shift: P2(x, z))
    }
}

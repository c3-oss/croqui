import Foundation
import simd

/// Light over a city on 23 December, when the noon sun of the tropics stands overhead.
struct Atmosphere {
    var sun = P3(0, 1, 0)
    var sunColor = P3.zero
    var sky = P3.zero
    var ground = P3.zero
    var fog = P3.zero
    var night: Float = 0
    var homes: Float = 0
    var offices: Float = 0
    var mist: Float = 0
    var exposure: Float = 1

    private struct Key {
        var hour: Float
        var sun, sky, ground, fog: P3
        var exposure: Float
    }

    private static let keys: [Key] = [
        Key(hour: 0, sun: P3(0.07, 0.10, 0.19), sky: P3(0.040, 0.052, 0.115), ground: P3(0.045, 0.035, 0.045), fog: P3(0.040, 0.038, 0.076), exposure: 1.15),
        Key(hour: 4.4, sun: P3(0.06, 0.09, 0.18), sky: P3(0.045, 0.060, 0.130), ground: P3(0.045, 0.036, 0.048), fog: P3(0.070, 0.070, 0.130), exposure: 1.15),
        Key(hour: 5.2, sun: P3(0, 0, 0), sky: P3(0.150, 0.175, 0.320), ground: P3(0.120, 0.095, 0.120), fog: P3(0.400, 0.320, 0.450), exposure: 1),
        Key(hour: 6, sun: P3(2.10, 0.98, 0.50), sky: P3(0.330, 0.360, 0.530), ground: P3(0.280, 0.210, 0.210), fog: P3(1.050, 0.720, 0.600), exposure: 0.86),
        Key(hour: 7.6, sun: P3(2.70, 1.85, 1.20), sky: P3(0.440, 0.530, 0.710), ground: P3(0.330, 0.285, 0.255), fog: P3(1.060, 0.950, 0.860), exposure: 0.74),
        Key(hour: 12, sun: P3(2.55, 2.35, 2.05), sky: P3(0.620, 0.720, 0.900), ground: P3(0.430, 0.400, 0.360), fog: P3(1.000, 1.070, 1.120), exposure: 0.68),
        Key(hour: 15.6, sun: P3(2.95, 2.40, 1.78), sky: P3(0.510, 0.590, 0.770), ground: P3(0.390, 0.335, 0.295), fog: P3(1.080, 1.050, 0.980), exposure: 0.69),
        Key(hour: 17.5, sun: P3(3.20, 1.80, 0.90), sky: P3(0.420, 0.440, 0.640), ground: P3(0.350, 0.260, 0.240), fog: P3(1.200, 0.840, 0.560), exposure: 0.76),
        Key(hour: 18.5, sun: P3(3.10, 1.18, 0.50), sky: P3(0.330, 0.290, 0.480), ground: P3(0.290, 0.180, 0.190), fog: P3(1.050, 0.540, 0.400), exposure: 0.86),
        Key(hour: 19.1, sun: P3(0, 0, 0), sky: P3(0.170, 0.165, 0.360), ground: P3(0.140, 0.095, 0.150), fog: P3(0.440, 0.260, 0.400), exposure: 1),
        Key(hour: 20.2, sun: P3(0.05, 0.07, 0.14), sky: P3(0.048, 0.060, 0.135), ground: P3(0.050, 0.038, 0.052), fog: P3(0.058, 0.050, 0.100), exposure: 1.12),
        Key(hour: 24, sun: P3(0.07, 0.10, 0.19), sky: P3(0.040, 0.052, 0.115), ground: P3(0.045, 0.035, 0.045), fog: P3(0.040, 0.038, 0.076), exposure: 1.15),
    ]

    init(hour raw: Float, garoa: Float, over town: Town = Town.all[0]) {
        let hour = wrap(raw, 24)
        let next = max(1, Atmosphere.keys.firstIndex { $0.hour >= hour } ?? 1)
        let (a, b) = (Atmosphere.keys[next - 1], Atmosphere.keys[next])
        let t = clamp((hour - a.hour) / (b.hour - a.hour))
        sunColor = mix(a.sun, b.sun, t)
        sky = mix(a.sky, b.sky, t)
        ground = mix(a.ground, b.ground, t)
        fog = mix(a.fog, b.fog, t)
        exposure = mix(a.exposure, b.exposure, t)

        night = max(smooth(17.9, 19.3, hour), 1 - smooth(4.9, 6.1, hour))
        homes = 0.62 * smooth(17.6, 19.6, hour) * (1 - 0.62 * smooth(22.4, 24, hour)) + 0.235 * (1 - smooth(0, 3, hour) * 0.5) * (1 - smooth(5.6, 7.2, hour))
        homes += 0.22 * smooth(4.6, 5.6, hour) * (1 - smooth(6.2, 7.6, hour))
        offices = 0.66 * smooth(16.8, 18.4, hour) * (1 - 0.66 * smooth(20, 22.6, hour)) + 0.2 * (1 - smooth(5.6, 7.2, hour))
        mist = 0.5 * smooth(4, 5.4, hour) * (1 - smooth(6.4, 9, hour)) + 0.05

        let day = hour > 5.2 && hour < 19.1
        sun = day ? Atmosphere.sunDirection(hour, over: town) : simd_normalize(P3(-0.35, 0.78, 0.55))

        // Drizzle hides the sun and lifts a grey veil over the avenues.
        let luminance = simd_dot(sky, P3(0.21, 0.72, 0.07))
        sunColor *= 1 - 0.9 * garoa
        sky = mix(sky, P3(0.95, 1, 1.07) * luminance * 1.35, garoa * 0.8)
        ground = mix(ground, P3(repeating: luminance * 0.62), garoa * 0.7)
        fog = mix(fog, P3(0.93, 0.98, 1.05) * (luminance * 1.45 + 0.014), garoa * 0.75)
        night = max(night, 0.42 * garoa * (1 - night))
        homes = max(homes, 0.26 * garoa)
        offices = max(offices, 0.4 * garoa)
        mist = max(mist, 0.2 * garoa)
    }

    /// The top of the opening view lies towards smaller x and z, its right towards larger x and smaller z.
    static func sunDirection(_ hour: Float, over town: Town) -> P3 {
        let latitude = town.latitude * .pi / 180
        let declination: Float = -23.43 * .pi / 180
        let angle = (hour - 12.2) * 15 * .pi / 180
        let height = sinf(latitude) * sinf(declination) + cosf(latitude) * cosf(declination) * cosf(angle)
        let east = -cosf(declination) * sinf(angle)
        let north = cosf(latitude) * sinf(declination) - sinf(latitude) * cosf(declination) * cosf(angle)
        let h = Float(0.5).squareRoot()
        let (right, up) = [(east, north), (-north, east), (-east, -north), (north, -east)][town.heading]
        var d = P3((right - up) * h, 0, (-right - up) * h)
        let elevation = max(asinf(clamp(height, -1, 1)), 13 * .pi / 180)
        d = simd_length(d) < 1e-3 ? P3(0, 0, 1) : simd_normalize(d)
        return P3(d.x * cosf(elevation), sinf(elevation), d.z * cosf(elevation))
    }
}

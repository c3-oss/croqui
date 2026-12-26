struct Globals {
    // Pixels of the inner picture, and how many of them a reference pixel takes.
    size: vec2f, scale: f32, time: f32,
    // Reference pixels in the middle of the picture, now and in the last picture.
    cam: vec2f, last: vec2f,
    // Corner of the field of light in metres, now and in the last picture.
    field: vec2f, old_field: vec2f,
    grain: f32, old_grain: f32, old_scale: f32, inside: f32,
    map: vec2f, wet: f32, haze: f32,
    ambient: vec4f,
    key: vec4f,
    // Towards the key light, and the radius of what opens.
    sun: vec4f,
    // Where the shadow of a point one metre high falls.
    slant: vec2f, wind: vec2f,
    fog: vec4f,
    // Height of the fog, dust, rain, ash or snow.
    air: vec4f,
    // Reference pixels of the one to watch, how far down the ground it stands, and how much opens; radius in the fourth of `sun`.
    reveal: vec4f,
    // Exposure, saturation, contrast, vignette.
    film: vec4f,
    lift: vec4f, gamma: vec4f, gain: vec4f,
    // Cold, nothing, dark, static.
    screen: vec4f,
    // Detail, flash, snow, grain. Hurt and fallen are the fourths of `gamma` and `gain`, the number of lamps that of `lift`.
    more: vec4f,
    heat: array<vec4f, 8>,
    // Where the upper left pixel of the picture lies in the store of soil.
    store: vec4f,
    // Corner and size of what has a roof that nobody draws.
    roofs: array<vec4f, 8>,
}
struct Lamp { spot: vec4f, tint: vec4f, aim: vec4f }
struct Lamps { list: array<Lamp, 128> }
struct Turn { a: vec4f }
// Middle colour, whether the pictures are there; span, loose, ragged, kind (0 dry, 1 water, 2 void);
// water colour and depth, or tint and pools; colour of its own light and how fast it beats.
struct Stuff { mean: vec4f, how: vec4f, tint: vec4f, glow: vec4f }
struct Stuffs { list: array<Stuff, 16> }

@group(0) @binding(0) var<uniform> g: Globals;
@group(0) @binding(1) var<uniform> turn: Turn;
@group(0) @binding(2) var smooth_: sampler;
@group(0) @binding(3) var again: sampler;
@group(0) @binding(4) var<uniform> lamps: Lamps;
@group(0) @binding(5) var noises: texture_2d_array<f32>;
@group(0) @binding(6) var matter: texture_2d<f32>;
@group(0) @binding(7) var skin: texture_2d<f32>;
@group(0) @binding(8) var seeds: texture_2d<f32>;
@group(0) @binding(9) var far: texture_2d<f32>;
@group(0) @binding(10) var above: texture_2d<f32>;
@group(0) @binding(11) var light: texture_2d<f32>;
@group(0) @binding(12) var albedo: texture_2d<f32>;
@group(0) @binding(13) var slope: texture_2d<f32>;
@group(0) @binding(14) var place: texture_2d<f32>;
@group(0) @binding(15) var tiles: texture_2d<u32>;
@group(0) @binding(16) var rows: texture_2d<f32>;
@group(0) @binding(17) var shade: texture_2d<f32>;
@group(0) @binding(18) var haze: texture_2d<f32>;
@group(0) @binding(19) var before: texture_2d<f32>;
@group(0) @binding(20) var<uniform> stuffs: Stuffs;
/// Number of the material, and how much light the ground around gives back.
@group(0) @binding(21) var cells: texture_2d<f32>;
@group(0) @binding(22) var soils: texture_2d_array<f32>;
@group(0) @binding(23) var reliefs: texture_2d_array<f32>;
@group(0) @binding(24) var picture: texture_2d<f32>;
@group(0) @binding(25) var bloom: texture_2d<f32>;
@group(0) @binding(26) var soil_tone: texture_2d<f32>;
@group(0) @binding(27) var soil_slope: texture_2d<f32>;
@group(0) @binding(28) var calm: texture_2d<f32>;

const TAU = 6.2831853;
const SIDE = 384.0;
// Texels of the field between two points that gather light.
const SPACE = 2.0;
const RISE = 97.98;
const METRE = 113.13708;
const TILE = 64.0;
const ROW = 512.0;
const SHADE = 1536.0;
// Towards the viewer.
const VIEW = vec3f(0.6123724, 0.6123724, 0.5);

fn hash(p: vec2i, s: u32) -> f32 {
    var v = vec3u(bitcast<vec2u>(p), s) * 1664525u + 1013904223u;
    v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
    v ^= v >> vec3u(16u);
    v.x += v.y * v.z; v.y += v.z * v.x;
    return f32((v.x ^ v.y) >> 8u) / 16777216.0;
}
fn hash1(n: f32, s: u32) -> f32 { return hash(vec2i(i32(n), i32(s) * 7 + 3), s); }
/// Even noise for steps that would show as bands.
fn spread(p: vec2f) -> f32 { return textureLoad(noises, vec2i(p) & vec2i(255), 0, 0).z; }
/// Soft noise in x, a finer one in y, grain in z, rounded hollows in w: the share t of the land has more than 1 - t. Repeats every 256 / 16 = 16 units.
fn cloud(p: vec2f) -> vec4f { return textureSampleLevel(noises, again, p / 16.0, 0, 0.0); }
/// Slope of waves in xy, height in z, caustics in w.
fn wave(p: vec2f) -> vec4f { return textureSampleLevel(noises, again, p / 16.0, 1, 0.0); }

fn to_linear(c: vec3f) -> vec3f { return c * c * (c * 0.305306011 + 0.682171111) + c * 0.012522878; }
fn luma(c: vec3f) -> f32 { return dot(c, vec3f(0.25, 0.64, 0.11)); }

/// The place at height z that shows at a pixel of the inner picture.
fn world(at: vec2f, z: f32) -> vec3f {
    let s = (at - g.size * 0.5) / g.scale + g.cam;
    let d = s.x / 80.0;
    let t = (s.y + z * RISE) / 40.0;
    return vec3f((t + d) * 0.5, (t - d) * 0.5, z);
}
/// The pixel of the inner picture where a place shows.
fn pixel(p: vec3f) -> vec2f {
    return (vec2f((p.x - p.y) * 80.0, (p.x + p.y) * 40.0 - p.z * RISE) - g.cam) * g.scale + g.size * 0.5;
}
fn clip(at: vec2f) -> vec4f { return vec4f(at.x / g.size.x * 2.0 - 1.0, 1.0 - at.y / g.size.y * 2.0, 0.0, 1.0); }

struct Screen { @builtin(position) at: vec4f }
@vertex fn everywhere(@builtin(vertex_index) i: u32) -> Screen {
    return Screen(vec4f(f32(i & 1u) * 4.0 - 1.0, f32(i >> 1u) * 4.0 - 1.0, 1.0, 1.0));
}
fn corner(i: u32) -> vec2f { return vec2f(f32(i & 1u), f32(i >> 1u)); }
struct Two { @location(0) a: vec4f, @location(1) b: vec4f }

/// Light of the field that comes from one of four sides.
fn lobe(k: i32, p: vec2f) -> vec3f {
    let n = SIDE / SPACE;
    let q = clamp(p / SPACE, vec2f(0.5), vec2f(n - 0.5));
    return textureSampleLevel(light, smooth_, (vec2f(f32(k & 1), f32(k >> 1u)) * n + q) / (2.0 * n), 0.0).rgb;
}
fn flow(p: vec2f) -> vec3f { return (lobe(0, p) + lobe(1, p) + lobe(2, p) + lobe(3, p)) * 0.25; }
/// Light from everywhere at a place, for things without a shape.
fn around(p: vec3f) -> vec3f {
    var sum = flow((p.xy - g.field) / g.grain) + g.ambient.rgb + g.key.rgb * 0.35;
    let t = textureLoad(tiles, vec2i(clamp(pixel(p), vec2f(0.0), g.size - 1.0) / TILE), 0);
    for (var k = 0u; k < 16u; k++) {
        let i = (t[k >> 2u] >> ((k & 3u) * 8u)) & 255u;
        if (i == 255u) { break; }
        sum += reach(lamps.list[i], p) * lamps.list[i].tint.rgb * 0.35;
    }
    return sum;
}
/// How much light of a lamp gets to a place, without shadows.
fn reach(l: Lamp, p: vec3f) -> f32 {
    let to_ = l.spot.xyz - p;
    let q = dot(to_, to_) / (l.spot.w * l.spot.w);
    if (q >= 1.0) { return 0.0; }
    var a = (1.0 - q) * (1.0 - q) / (0.3 + 8.0 * q);
    if (l.aim.z > -1.5) {
        let way = -to_.xy / max(length(to_.xy), 0.05);
        a *= smoothstep(l.aim.z - 0.02, mix(l.aim.z, 1.0, 0.45), dot(way, l.aim.xy)) * 1.5;
    }
    return a;
}

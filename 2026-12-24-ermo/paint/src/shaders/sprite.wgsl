// Pictures of the sheets, with the height, slope and glow of every pixel.

@group(1) @binding(0) var colors: texture_2d<f32>;
@group(1) @binding(1) var shapes: texture_2d<f32>;
@group(1) @binding(2) var linear_: sampler;

struct Put {
    // Foot in metres and scale; frame; foot in the frame, mirror (-1), turn of what lies or shadow of what stands (2 a prop that throws its outline, 3 along x, 4 along y); tint and fade; flash; outline;
    // glow, sink, sway, rim; highest height, 1 and how far it opens or minus how clearly it shows behind walls, layer, what (up to 0.5 stands and is half of how bright its paint is, 1 to 1.4 lies and is that smooth, 2 is the dark under a body).
    @location(0) at: vec4f, @location(1) cut: vec4f, @location(2) foot: vec4f, @location(3) tint: vec4f,
    @location(4) flash: vec4f, @location(5) outline: vec4f, @location(6) more: vec4f, @location(7) how: vec4f,
}
struct Sprite {
    @builtin(position) at: vec4f, @location(0) uv: vec2f,
    @location(1) @interpolate(flat) cut: vec4f, @location(2) @interpolate(flat) foot: vec4f, @location(3) @interpolate(flat) tint: vec4f,
    @location(4) @interpolate(flat) flash: vec4f, @location(5) @interpolate(flat) outline: vec4f, @location(6) @interpolate(flat) more: vec4f, @location(7) @interpolate(flat) how: vec4f,
    @location(8) @interpolate(flat) spot: vec4f,
}
/// How much brighter than the ground at their feet people are at least, where it is dark.
const PEOPLE = 2.2;
/// How far the faint shadow around somebody's feet goes, against the dark one.
const WIDE = 2.6;
/// Light of the ground before somebody's feet, in the last picture. The darker of each two places counts more, so that rain and neighbours count less.
fn ground_light(foot: vec3f, r: f32) -> f32 {
    var sum = 0.0;
    var one = 0.0;
    for (var k = 0; k < 12; k++) {
        let a = -0.35 + 3.84 * f32((k * 5) % 12) / 11.0;
        let f = pixel(vec3f(foot.xy, 0.0)) + vec2f(cos(a), sin(a) * 0.5) * METRE * g.scale * r * (0.62 + 0.3 * f32(k % 3));
        let old = ((f - g.size * 0.5) / g.scale + g.cam - g.last) * g.old_scale + g.size * 0.5;
        let v = luma(textureSampleLevel(before, smooth_, clamp(old / g.size, vec2f(0.002), vec2f(0.998)), 0.0).rgb);
        if (k % 2 == 0) { one = v; } else { sum += mix(min(one, v), (one + v) * 0.5, 0.6); }
    }
    return sum / 6.0;
}
@vertex fn sprite_v(@builtin(vertex_index) i: u32, s: Put) -> Sprite {
    let c = corner(i);
    var out = Sprite(vec4f(0.0), vec2f(0.0), s.cut, s.foot, s.tint, s.flash, s.outline, s.more, s.how, s.at);
    if (s.how.w > 1.5) {
        // Foot carries the size of the dark spot in metres.
        // Around it a wide, faint one, where the ground is lighter than who stands on it.
        if (s.more.w > 0.0) { out.more.x = 0.075 * smoothstep(0.05, 0.10, ground_light(s.at.xyz, 1.0)) * smoothstep(0.4, 0.2, s.more.x); } else { out.more.x = 0.0; }
        out.uv = (c * 2.0 - 1.0) * select(1.0, WIDE, out.more.x > 0.0);
        let v = out.uv * s.foot.xy;
        out.at = clip(pixel(vec3f(s.at.xy + vec2f(v.x + v.y, v.y - v.x) * 0.7071, 0.0)));
        return out;
    }
    let edge = select(0.0, 4.0 / (g.scale * s.at.w), s.outline.a > 0.0);
    let q = c * (s.cut.zw + 2.0 * edge) - edge;
    out.uv = s.cut.xy + q;
    var v = (q - s.foot.xy) * s.at.w;
    if (s.how.w > 0.5) {
        v = vec2f(v.y / 80.0 + v.x * s.foot.z / 160.0, v.y / 80.0 - v.x * s.foot.z / 160.0);
        out.at = clip(pixel(vec3f(s.at.xy + turned2(v, vec2f(cos(s.foot.w), sin(s.foot.w))), s.at.z)));
        return out;
    }
    if (s.more.w > 0.0) { let ground_ = ground_light(s.at.xyz, max(s.cut.z * s.at.w / METRE * 0.55, 0.6)); out.more.w = 0.25 + 2.0 * s.more.w * PEOPLE * (ground_ + 0.002) / (1.0 + pow(ground_ / 0.085, 3.0)) / max(2.0 * s.how.w, 0.02); }
    v.x *= s.foot.z;
    let up = max(-v.y, 0.0) / RISE;
    let gust = sin(g.time * 1.7 + s.at.x * 0.6 + s.at.y * 0.35) + 0.5 * sin(g.time * 3.9 + s.at.x * 1.9);
    v.x += s.more.z * up * (gust * 4.0 + (g.wind.x - g.wind.y) * 2.2);
    out.at = clip(pixel(s.at.xyz) + v * g.scale);
    return out;
}

fn inside_cut(uv: vec2f, cut: vec4f) -> f32 { return f32(all(uv > cut.xy) && all(uv < cut.xy + cut.zw)); }
fn tap(uv: vec2f, cut: vec4f) -> vec4f { return textureSampleLevel(colors, linear_, clamp(uv, cut.xy + 0.5, cut.xy + cut.zw - 0.5) / vec2f(textureDimensions(colors)), 0.0) * inside_cut(uv, cut); }

/// What a pixel of a picture is. `there` falls where it opens for the one to watch.
struct Skin { tone: vec3f, a: f32, n: vec2f, z: f32, glow: f32, body: f32, gloss: f32, there: f32 }
fn skin_of(v: Sprite) -> Skin {
    var none: Skin;
    // Texels under one pixel.
    let much = 1.0 / (g.scale * v.spot.w);
    var c: vec4f;
    if (much > 1.25) {
        let o = 0.25 * much;
        c = (tap(v.uv + vec2f(o, o * 0.5), v.cut) + tap(v.uv + vec2f(-o * 0.5, o), v.cut) + tap(v.uv - vec2f(o, o * 0.5), v.cut) + tap(v.uv + vec2f(o * 0.5, -o), v.cut)) * 0.25;
    } else { c = tap(v.uv, v.cut); }
    var edge = 0.0;
    if (v.outline.a > 0.0 && c.a < 0.98) {
        let r = 1.5 / (g.scale * v.spot.w);
        var ring = 0.0;
        var in_ = vec2f(0.0);
        for (var k = 0; k < 8; k++) { let a = f32(k) * TAU / 8.0; let o = vec2f(cos(a), sin(a)); let there = tap(v.uv + o * r, v.cut).a; ring = max(ring, there); in_ += o * there; }
        // Twigs and antlers get next to none, or they would vanish under it.
        in_ = v.uv + in_ / max(length(in_), 0.001) * r * 2.7;
        edge = ring * (1.0 - c.a) * v.outline.a * mix(0.12, 1.0, min(tap(in_, v.cut).a, tap(in_ + (in_ - v.uv) * 0.5, v.cut).a));
    }
    if (c.a + edge < 0.02) { return none; }
    // Straight colour again, sharpened a little where the picture is enlarged.
    var tone = c.rgb / max(c.a, 0.004);
    if (much < 0.95 && c.a > 0.5) {
        let r = 0.7;
        let soft = tap(v.uv + vec2f(r, 0.0), v.cut) + tap(v.uv - vec2f(r, 0.0), v.cut) + tap(v.uv + vec2f(0.0, r), v.cut) + tap(v.uv - vec2f(0.0, r), v.cut);
        tone = clamp(tone + (tone - soft.rgb / max(soft.a, 0.01)) * 0.55, vec3f(0.0), vec3f(1.0));
    }
    let s = textureSampleLevel(shapes, linear_, clamp(v.uv, v.cut.xy + 1.0, v.cut.xy + v.cut.zw - 1.0) / vec2f(textureDimensions(colors)), 0.0);
    var n = s.xy * 2.0 - 1.0;
    var high = s.z;
    // In a tall sheet the lowest levels are noise.
    if (v.how.x > 6.0) { high *= smoothstep(1.0, 4.0, high * 255.0); }
    if (v.how.x > 4.0 && v.how.w < 0.5) {
        // A wall climbs one level of the picture in several texels. Between them the way to a lamp would jump.
        let far_ = v.how.x / 255.0 * RISE * 0.48;
        for (var k = 0; k < 4; k++) {
            let o = array<f32, 4>(-2.0, -1.0, 1.0, 2.0)[k] * far_;
            let h = textureSampleLevel(shapes, linear_, clamp(v.uv + vec2f(0.0, o), v.cut.xy + 1.0, v.cut.xy + v.cut.zw - 1.0) / vec2f(textureDimensions(colors)), 0.0).z;
            high += select(s.z, h, abs(h - s.z) < 4.5 / 255.0);
        }
        high /= 5.0;
    }
    var z = high * v.how.x * v.spot.w;
    if (v.how.w > 0.5) {
        n = turned2(select(n, n.yx, v.foot.z < 0.0), vec2f(cos(v.foot.w), sin(v.foot.w)));
        z = min(z, 0.5);
    } else if (v.foot.z < 0.0) { n = n.yx; }

    var a = min(c.a + edge, 1.0);
    if (v.more.y > 0.0) { a *= smoothstep(-0.05, 0.0, z - v.more.y); }
    z += v.spot.z;
    var there = 1.0;
    if (v.how.y > 0.5) {
        there = v.tint.a;
        let open = v.how.y - 1.0;
        if (open > 0.0) {
            let s = (v.at.xy - g.size * 0.5) / g.scale + g.cam;
            let r = length((s - g.reveal.xy) / vec2f(METRE, METRE * 1.12)) / g.sun.w;
            let p = world(v.at.xy, z);
            there *= 1.0 - 0.93 * open * (1.0 - smoothstep(0.5, 1.0, r)) * smoothstep(0.25, 0.8, p.x + p.y - g.reveal.z) * smoothstep(0.9, 1.35, z);
        }
    } else { a *= v.tint.a; }
    tone = mix(to_linear(tone) * v.tint.rgb, v.flash.rgb, v.flash.a);
    var glow = s.w * v.more.x;
    glow = max(glow * glow, v.flash.a * 0.5);
    let line = clamp(edge / max(c.a + edge, 0.01), 0.0, 1.0);
    tone = mix(tone, v.outline.rgb, line);
    glow = mix(glow, 0.55, line);
    var body = 0.0;
    if (v.more.w > 0.0) {
        // White patches of dark animals need less.
        body = 0.25 + (v.more.w - 0.25) * min(7.0 * v.how.w / max(luma(tone), 0.001), 1.0);
    }
    // A prop stays out of its own outline.
    if (v.how.w < 0.5 && v.foot.w > 1.5) { body = 0.1; }
    var gloss = 0.22 + g.wet * 0.3;
    if (v.how.w > 0.5) { gloss = max((v.how.w - 1.0) * 2.5, g.wet * 0.5); }
    if (v.how.w > 1.35) {
        let p = world(v.at.xy, 0.0).xy;
        n = waves(p, 0.05) + rings(p, g.air.z) * 0.35;
        gloss = mix(0.6, 1.0, c.a);
    }
    return Skin(tone, a, n, z, glow, body, gloss, there);
}

@fragment fn sprite_f(v: Sprite) -> Shape {
    if (v.how.w > 1.5) {
        let q = dot(v.uv, v.uv);
        let around = v.more.x * smoothstep(1.0, 0.15, q / (WIDE * WIDE));
        let d = 1.0 - (1.0 - max(1.0 - q, 0.0) * 0.62) * (1.0 - around);
        if (d <= 0.0) { discard; }
        return Shape(vec4f(0.0, 0.0, 0.0, d * v.tint.a), vec4f(0.5, 0.5, 0.0, 0.0), vec4f(0.0), deep(0.012));
    }
    let s = skin_of(v);
    // What opens is drawn later, over the lit picture, so that what is behind keeps its shape and light.
    if (s.a < 0.02 || s.there < 0.995) { discard; }
    // A pixel on the edge lies on the prop or on what is behind it. A height between the two would catch lamps that reach neither.
    let own = select(s.a, step(select(0.25, 0.5, s.body > 0.21), s.a), v.how.w < 0.5 && s.glow < 0.02);
    var tone = s.tone;
    if (v.more.w > 0.0) {
        // Fur and cloth are painted paler along their outline than within. The light makes that edge, not the paint.
        let r = 1.4 / (g.scale * v.spot.w);
        let in_ = vec2f(tap(v.uv + vec2f(r, 0.0), v.cut).a - tap(v.uv - vec2f(r, 0.0), v.cut).a, tap(v.uv + vec2f(0.0, r), v.cut).a - tap(v.uv - vec2f(0.0, r), v.cut).a);
        let steep = length(in_);
        if (steep > 0.3) {
            let deeper = tap(v.uv + in_ / steep * 2.0 * r, v.cut);
            if (deeper.a > 0.5) { tone = mix(tone, min(tone, to_linear(deeper.rgb / deeper.a) * v.tint.rgb), smoothstep(0.3, 0.7, steep) * (1.0 - max(v.flash.a, min(v.outline.a * 4.0, 1.0)))); }
        }
    }
    // A beam of light has no body: what lies on the ground shows through it.
    let high = s.z * select(1.0, smoothstep(0.35, 0.65, s.a), s.glow > 0.02 && s.body == 0.0);
    return Shape(vec4f(sqrt(max(tone, vec3f(0.0))), s.a), vec4f(s.n * 0.5 + 0.5, s.gloss, own), vec4f(high, s.glow, s.body, own), deep(s.z + 0.02 + v.how.z * 0.01));
}

// Who matters shows behind something tall and wide: a thin line, drawn over the lit picture. The one who plays shows behind bodies too.

fn before_it(at: vec2f, z: f32) -> f32 { return smoothstep(0.25, 0.45, textureLoad(place, vec2i(clamp(at, vec2f(0.0), g.size - 1.0)), 0).x - z); }
@fragment fn behind_f(v: Sprite) -> @location(0) vec4f {
    let w = textureLoad(place, vec2i(clamp(v.at.xy, vec2f(0.0), g.size - 1.0)), 0);
    let body = w.z > 0.05;
    if (v.how.w > 0.5 || v.how.y >= 0.0 || (body && v.how.y > -1.5) || w.x < select(0.6, 0.35, body)) { discard; }
    let c = tap(v.uv, v.cut).a;
    let z = textureSampleLevel(shapes, linear_, v.uv / vec2f(textureDimensions(colors)), 0.0).z * v.how.x * v.spot.w + v.spot.z;
    if (c < 0.3 || w.x - z < 0.25) { discard; }
    let wall = min(luma(textureSampleLevel(before, smooth_, clamp((((v.at.xy - g.size * 0.5) / g.scale + g.cam - g.last) * g.old_scale + g.size * 0.5) / g.size, vec2f(0.002), vec2f(0.998)), 0.0).rgb) * 4.0, 1.0);
    // On a bright body the line has to be stronger.
    let bright = select(0.0, smoothstep(0.15, 0.6, wall), body);
    let r = mix(1.1, 1.7, bright) / (g.scale * v.spot.w);
    let least = min(min(tap(v.uv + vec2f(r, 0.0), v.cut).a, tap(v.uv - vec2f(r, 0.0), v.cut).a), min(tap(v.uv + vec2f(0.0, r), v.cut).a, tap(v.uv - vec2f(0.0, r), v.cut).a));
    let line = smoothstep(0.7, 0.3, least);
    if (line <= 0.0) { discard; }
    // Cords, posts and bars are too thin to hide anybody.
    let o = 7.0 * g.scale;
    let up = o / (g.scale * RISE);
    let wide = min(min(before_it(v.at.xy - vec2f(o, 0.0), z), before_it(v.at.xy + vec2f(o, 0.0), z)), min(before_it(v.at.xy - vec2f(0.0, o), z + up), before_it(v.at.xy + vec2f(0.0, o), z - up)));
    // How much of the figure is covered, at fifteen places of its middle.
    let tall = v.foot.y / RISE * v.spot.w;
    var much = 0.0;
    for (var k = 0; k < 15; k++) {
        let high = v.spot.z + tall * (0.12 + 0.18 * f32(k / 3));
        much += before_it(pixel(vec3f(v.spot.xy, high)) + vec2f(f32(k % 3 - 1) * 0.09 * tall * RISE * g.scale, 0.0), high) / 15.0;
    }
    let a = mix(select(0.36, 0.46, body), 0.92, bright) * line * wide * smoothstep(0.27, 0.4, much) * v.tint.a * min(-v.how.y, 1.0);
    let tone = select(vec3f(0.42, 0.38, 0.33), v.outline.rgb, v.outline.a > 0.0) * (0.55 + 0.7 * wall + 1.1 * bright);
    return vec4f(tone * a, a);
}

// The same pictures as shadows under the key light: each turns to face it, and long signs stay along their line.

struct Dark { @builtin(position) at: vec4f, @location(0) uv: vec2f, @location(1) z: f32, @location(2) @interpolate(flat) cut: vec4f, @location(3) @interpolate(flat) prop: f32 }
@vertex fn dark_v(@builtin(vertex_index) i: u32, s: Put) -> Dark {
    let q = corner(i) * s.cut.zw;
    let v = (q - s.foot.xy) * s.at.w;
    let long = length(g.slant);
    var across = vec2f(-g.slant.y, g.slant.x) / max(long, 0.001);
    if (across.x - across.y < 0.0) { across = -across; }
    var z = max(-v.y / RISE, 0.0) + s.at.z;
    var side = across * v.x * s.foot.z / METRE;
    if (s.foot.w > 2.5) {
        let along = select(1.0, -1.0, s.foot.w > 3.5) * v.x * s.foot.z / 80.0;
        side = select(vec2f(along, 0.0), vec2f(0.0, along), s.foot.w > 3.5);
        z = (along * 40.0 - v.y) / RISE;
    }
    let gone = s.how.w > 0.5 || s.tint.a < 0.3 || s.more.w < 0.0 || s.foot.w <= 0.0;
    let t = fall(vec3f(s.at.xy + side, z));
    return Dark(select(t, vec4f(2.0, 2.0, 0.0, 1.0), gone), s.cut.xy + q, z, s.cut, step(1.5, s.foot.w) * (1.0 - 2.0 * fract(s.foot.w)));
}
@fragment fn dark_f(v: Dark) -> @location(0) vec4f {
    if (v.prop > 0.0) {
        // Twigs are thinner than a texel of the shadow. The outline goes when the sun does.
        let r = 0.3 * METRE * SIDE * g.grain / SHADE;
        let a = tap(v.uv + vec2f(r, r), v.cut).a + tap(v.uv + vec2f(-r, r), v.cut).a + tap(v.uv + vec2f(r, -r), v.cut).a + tap(v.uv - vec2f(r, r), v.cut).a;
        // A lattice throws as much shade as there is of it.
        if (a < 0.5 + 1.8 * hash(vec2i(v.at.xy), 12u) || v.z < -0.05 || hash(vec2i(v.at.xy), 11u) > smoothstep(0.6, 0.5, g.key.w) * v.prop) { discard; }
        return vec4f(max(v.z, 0.0), 0.0, 0.0, 1.0);
    }
    if (textureSampleLevel(colors, linear_, v.uv / vec2f(textureDimensions(colors)), 0.0).a < 0.5) { discard; }
    return vec4f(v.z, 0.0, 0.0, 1.0);
}

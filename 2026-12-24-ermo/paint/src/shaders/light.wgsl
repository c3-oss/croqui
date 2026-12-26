// The picture lit: sky, field, lamps, wet ground, and the air in between.

/// Lists for each tile of the picture: 0 the lamps that give it most, 2 the lamps whose image in a puddle falls there.
fn list_at(at: vec2f, which: i32) -> vec4u { return textureLoad(tiles, vec2i(clamp(at, vec2f(0.0), g.size - 1.0) / TILE) + vec2i(0, which * i32(textureDimensions(tiles).y) / 3), 0); }
/// The light of all lamps that are too weak for the lists, and from what strength a lamp counts. Both change slowly between tiles, so that no border shows.
fn rest_at(at: vec2f) -> vec4f {
    if (g.screen.y < 0.5) { return vec4f(0.0); }
    let q = at / TILE - 0.5;
    let i = vec2i(floor(q));
    let f = q - floor(q);
    let many = vec2i(textureDimensions(tiles)) / vec2i(1, 3);
    var c: array<vec4f, 4>;
    for (var k = 0; k < 4; k++) { c[k] = bitcast<vec4f>(textureLoad(tiles, clamp(i + vec2i(k & 1, k >> 1u), vec2i(0), many - 1) + vec2i(0, many.y), 0)); }
    return mix(mix(c[0], c[1], f.x), mix(c[2], c[3], f.x), f.y);
}

// Fog and the light that hangs in it, at a quarter of the size: colour, and how much still comes through.

@fragment fn haze_f(@builtin(position) at_: vec4f) -> @location(0) vec4f {
    let at = at_.xy * turn.a.x;
    let z = textureLoad(place, vec2i(min(at, g.size - 1.0)), 0).x;
    let dim = g.ambient.rgb + g.key.rgb * 0.4;
    var got = vec3f(0.0);
    var through = 1.0;
    let tall = g.air.x;
    var veil = 0.0;
    // Banks of fog at five heights. Each drifts at its own pace, and slides over the others when the camera moves.
    for (var k = 4; k >= 0; k--) {
        let h = (f32(k) + 0.5) * 0.34 * tall;
        let over = smoothstep(-0.17 * tall, 0.17 * tall, h - z);
        if (over <= 0.0) { break; }
        let q = world(at, h);
        let drift = q.xy - g.wind * g.time * (0.35 + 0.1 * f32(k));
        let n = cloud(drift * 0.37 + f32(k) * 3.7).x * 0.65 + cloud(drift * 1.3 - f32(k) * 1.9).x * 0.35;
        veil += n * 0.2;
        let a = 1.0 - exp(-(g.fog.w + g.air.y * 0.03) * exp(-1.6 * h / tall) * (0.1 + 2.7 * n * n) * 1.15 * tall * over);
        let glow = flow((q.xy - g.field) / g.grain);
        let dusty = mix(g.fog.rgb * 0.7, vec3f(0.11, 0.085, 0.055) * (luma(dim) * 5.0 + 0.1), clamp(g.air.y * 0.6, 0.0, 0.6));
        got += through * a * (dusty * (1.0 + g.more.y * 3.0) + glow * 0.5);
        through *= 1.0 - a;
    }
    if (z < -1.0) { let a = 1.0 - exp(z * (g.fog.w + 0.012)); got += through * a * g.fog.rgb * (0.25 + 0.6 * veil); through *= 1.0 - a; }

    // The part of each lamp's light that the air between the surface and the viewer sends here.
    let p = world(at, z);
    let t = list_at(at, 0);
    let least = rest_at(at).a;
    var halo = vec3f(0.0);
    for (var k = 0u; k < 16u; k++) {
        let i = (t[k >> 2u] >> ((k & 3u) * 8u)) & 255u;
        if (i == 255u) { break; }
        let l = lamps.list[i];
        if (l.aim.w <= 0.0) { continue; }
        let to_ = l.spot.xyz - p;
        let along = dot(to_, VIEW);
        if (l.aim.z > -1.5) {
            // A beam: the light along the line of sight, where it is still before the surface.
            for (var j = 0; j < 8; j++) { let s = along + (f32(j) - 3.5) * 0.16 * l.spot.w; halo += l.aim.w * l.tint.rgb * min(reach(l, p + VIEW * max(s, 0.0)), 0.6) * smoothstep(-0.5, 0.5, s) * 0.006 * l.spot.w; }
            continue;
        }
        let h = length(to_ - VIEW * along);
        let w = max(1.0 - h / min(l.spot.w, 7.0), 0.0);
        let q = min(h * h / (l.spot.w * l.spot.w), 1.0);
        let counts = saturate(((1.0 - q) * (1.0 - q) / (0.3 + 8.0 * q) * max(l.tint.r, max(l.tint.g, l.tint.b)) - least) / (1.5 * least + 0.000001));
        halo += l.aim.w * l.tint.rgb * (1.5708 + atan(along / max(h, 0.15))) * 0.05 / (h * h * 1.6 + h * 0.5 + 0.12) * w * w * counts;
    }
    got += halo * g.haze * (0.45 + 0.9 * veil) * 0.42;
    return vec4f(got, through);
}

/// Shadow of the two things in one direction.
fn covered(r: vec4f, d: f32, z: f32, top: f32, own: f32) -> f32 {
    let both = u32(r.w);
    let far_ = r.xz;
    let high = vec2f(f32(both & 4095u), f32(both >> 12u)) / 32.0;
    let c = saturate((high - top - (z - top) * far_ / d + 0.08) * 5.0) * saturate((d - far_ - own) * 7.0);
    return max(c.x, c.y);
}
/// Angle around a lamp, 0 to 1, within half a thousandth.
fn turned_to(v: vec2f) -> f32 {
    let a = abs(v);
    let x = min(a.x, a.y) / max(max(a.x, a.y), 1e-5);
    let s = x * x;
    var r = ((0.079331 * s - 0.288679) * s + 0.995354) * x;
    if (a.y > a.x) { r = 1.5707963 - r; }
    if (v.x < 0.0) { r = 3.1415927 - r; }
    return select(r, -r, v.y < 0.0) / TAU + 0.5;
}
/// How open the way to a lamp is. What is nearer than `own` behind something belongs to it.
fn open_way(i: i32, l: Lamp, p: vec3f, jit: f32, own: f32, fine: bool) -> f32 {
    let v = p.xy - l.spot.xy;
    let d = length(v);
    if (d < 0.1) { return 1.0; }
    let u = turned_to(v) * ROW;
    let first = textureLoad(rows, vec2i(i32(u) & 511, i), 0);
    if (first.y > d - own) { return 1.0; }
    let gap = min(first.x, first.z);
    let wide = clamp(ROW / TAU * 0.16 * max(d - gap, 0.0) / (gap * d + 0.05), 1.6, 9.0);
    var sum = 0.0;
    if (fine) {
        for (var k = 0; k < 4; k++) { sum += covered(textureLoad(rows, vec2i(i32(floor(u + ((f32(k) + jit) * 0.25 - 0.5) * wide)) & 511, i), 0), d, p.z, l.spot.z, own); }
        sum *= 0.25;
    } else {
        sum = (covered(first, d, p.z, l.spot.z, own) + covered(textureLoad(rows, vec2i(i32(floor(u + (jit - 0.5) * wide)) & 511, i), 0), d, p.z, l.spot.z, own)) * 0.5;
    }
    return 1.0 - sum * l.tint.a;
}
/// 0 low, 1 normal, 2 high.
fn detail() -> i32 { return clamp(i32(g.more.x), 0, 2); }
/// How much of the key light arrives.
/// `gap` tells how many texels away the nearest block is, its height, and the height of its shadow.
fn key_way(p: vec3f, up: f32, jit: f32, body: f32, gap_: vec3f) -> f32 {
    let t = (p.xy + g.slant * p.z - g.field) / (SIDE * g.grain);
    if (any(t < vec2f(0.01)) || any(t > vec2f(0.99))) { return 1.0; }
    // `body` is 0.1 for a prop that throws its own outline: a flat one, while the prop is up to a metre deep.
    var least = p.z + select(0.05, select(0.22, select(1.6, 0.42, body > 0.21), body > 0.01), p.z > 0.02);
    // A block is a plain box. What shows of the ground inside it, and a roof under its parapet, is not in its shadow.
    // Its far side is: the shadow begins under the picture, which is narrower than the box.
    let long = length(g.slant);
    var lies = smoothstep(0.1, 0.02, p.z);
    if (lies > 0.0 && gap_.x < 1.4) {
        for (var k = 0; k < 2; k++) { lies *= smoothstep(0.0, 1.2, textureSampleLevel(far, smooth_, (p.xy - g.slant / long * array<vec2f, 2>(vec2f(0.35), vec2f(0.75))[k] - g.field) / g.grain / SIDE, 0.0).x) * 0.5 + 0.5; }
        lies = max(lies * 1.334 - 0.334, 0.0);
    }
    let own = (1.0 - smoothstep(0.4, 1.4, gap_.x)) * max(lies, smoothstep(0.75, 0.55, gap_.y - p.z) * smoothstep(0.5, 0.8, up)) * step(body, 0.01);
    least = max(least, mix(least, gap_.z + 0.08, own));
    let mid = t * SHADE;
    let texel = SIDE * g.grain / SHADE;
    let a = jit * TAU;
    let spin = vec2f(cos(a), sin(a));
    var gap = 0.0;
    var n = 0.0;
    let far_ = 0.6 * g.key.w / texel + 1.0;
    for (var k = 0; k < 4; k++) {
        let v = array<vec2f, 4>(vec2f(0.4, 0.1), vec2f(-0.2, 0.75), vec2f(-0.8, -0.3), vec2f(0.35, -0.85))[k] * far_;
        let h = textureLoad(shade, vec2i(mid + vec2f(v.x * spin.x - v.y * spin.y, v.x * spin.y + v.y * spin.x)), 0).x;
        if (h > least) { gap += h - p.z; n += 1.0; }
    }
    if (n < 0.5) { return 1.0; }
    // Sharp where it begins, soft where it ends.
    let away = select(gap / n, min(gap / n, gap_.x * g.grain / long), p.z < 0.05);
    let soft = clamp(away * 0.3 * g.key.w / texel, 0.8, 14.0);
    var sum = 0.0;
    for (var k = 0; k < 6; k++) {
        let b = f32(k) * 2.39996 + a;
        let v = vec2f(cos(b), sin(b)) * sqrt((f32(k) + 0.5) / 6.0) * soft;
        sum += smoothstep(least, least + 0.15, textureLoad(shade, vec2i(mid + v), 0).x);
    }
    return 1.0 - sum / 6.0;
}

fn upright(slope_: vec2f) -> vec3f {
    let flat_ = dot(slope_, slope_);
    let n = select(slope_, slope_ * sqrt(0.98 / max(flat_, 0.01)), flat_ > 0.98);
    return vec3f(n, sqrt(max(1.0 - dot(n, n), 0.0)));
}
/// What a surface sends to the viewer, and the part of it that gleams. `open` is how much of the sky it sees.
const BLEACH = 2.4;
const BOUNCE = 1.1;
/// Somebody gets as much of a lamp as if it were nearer than it is, in squares of the way.
const NEARER = 0.8;
struct Lit { out: vec3f, gleam: vec3f, light: vec3f }
fn lit_by_all(at: vec2f, p: vec3f, n: vec3f, tone: vec3f, gloss: f32, body: f32, open: f32, jit: f32) -> Lit {
    let z = p.z;
    let gap = textureSampleLevel(far, smooth_, clamp((p.xy - g.field) / g.grain / SIDE, vec2f(0.002), vec2f(0.998)), 0.0);
    let foot = mix(1.0, smoothstep(-0.5, 1.2, gap.x * g.grain), 0.45 * smoothstep(0.3, 1.6, gap.y - z));
    let sky = open * foot;
    let q = (p.xy + n.xy * 0.18 - g.field) / g.grain;

    // Bright ground throws the light of day back into the shade, and takes the blue out of it.
    var back = vec3f(0.0);
    if (g.inside < 0.5) { back = textureSampleLevel(cells, smooth_, p.xy / vec2f(textureDimensions(cells)), 0.0).gba; back *= back; }
    let day = g.key.rgb * vec3f(0.82, 1.1, 1.22) * g.sun.z;
    let pale = min(BLEACH * luma(back) * smoothstep(0.1, 0.5, luma(day)), 0.8);
    let above_us = mix(g.ambient.rgb, vec3f(0.88, 1.01, 1.3) * luma(g.ambient.rgb), pale);
    var lit = (above_us * (0.5 + 0.5 * n.z + 0.12 * dot(n, VIEW)) * (1.0 + g.more.y * 2.0) + back * day * (BOUNCE - 0.6 * BOUNCE * n.z)) * sky;
    let sun = max(dot(n, g.sun.xyz), 0.0);
    if (sun > 0.0) {
        let passing = select(smoothstep(0.15, 0.75, cloud(p.xy * 0.16 - g.wind * g.time * 0.05).x) * 0.45 + 0.6, 1.0, g.inside > 0.5);
        lit += g.key.rgb * sun * key_way(p, n.z, jit, body, gap.xyz) * passing * (1.0 + g.more.y * 6.0);
    }
    var near = vec3f(0.0);
    var ways = array<vec2f, 4>(vec2f(0.707, 0.707), vec2f(-0.707, 0.707), vec2f(-0.707, -0.707), vec2f(0.707, -0.707));
    for (var k = 0; k < 4; k++) { near += lobe(k, q) * (0.3 * mix(0.4, 1.0, n.z) + 0.75 * max(0.0, dot(ways[k], n.xy))); }
    let high = max(z - 1.4, 0.0);
    lit += near * mix(sky, 1.0, 0.5) / (1.0 + high * high * 0.35);

    // Where the outline of somebody runs, and which way it faces on the screen.
    var edge = vec2f(0.0);
    var above_ = 0.0;
    if (body > 0.21) {
        for (var k = 0; k < 8; k++) {
            let a = f32(k) * TAU / 8.0;
            let o = vec2f(cos(a), sin(a));
            let e = textureLoad(place, vec2i(clamp(at + o * max((1.3 + 1.2 * f32(k & 1)) * g.scale, 1.0), vec2f(0.0), g.size - 1.0)), 0);
            // A twig before somebody is no edge.
            let gone = (1.0 - smoothstep(0.1, 0.24, e.z)) * step(e.x, z + 0.3);
            edge += o * gone;
            above_ += gone * step(o.y, 0.1) * 0.18;
        }
        edge /= max(length(edge), 1.0);
    }
    var around_ = vec3f(0.0);
    var best = 0.0;
    // Lamps, each with its own shadow and gleam.
    let sharp = exp2(1.5 + min(gloss, 0.9) * 8.0);
    let force = (sharp + 8.0) / 25.0 * (0.04 + 0.1 * gloss * gloss);
    var gleam = vec3f(0.0);
    let t = list_at(at, 0);
    let rest = rest_at(at);
    lit += rest.rgb * (0.4 + 0.3 * n.z);
    for (var k = 0u; k < 16u; k++) {
        let i = (t[k >> 2u] >> ((k & 3u) * 8u)) & 255u;
        if (i == 255u) { break; }
        let l = lamps.list[i];
        var a = reach(l, p);
        a *= saturate((a * max(l.tint.r, max(l.tint.g, l.tint.b)) - rest.a) / (1.5 * rest.a + 0.000001));
        if (a <= 0.0005) { continue; }
        let to_ = l.spot.xyz - p;
        if (body > 0.21) {
            // A lamp beside a head lights the feet as well, and burns nobody out.
            let q = dot(to_, to_) / (l.spot.w * l.spot.w);
            let e = max(NEARER * q, min(3.6 / (l.spot.w * l.spot.w), 0.08));
            a *= (1.0 + 0.2 * smoothstep(0.0, 0.2, q)) * smoothstep(1.0, 0.75, q) * (1.0 - e) * (1.0 - e) * (0.3 + 8.0 * q) / ((1.0 - q) * (1.0 - q) * (0.3 + 8.0 * e));
        }
        let d = length(to_);
        let way = to_ / max(d, 0.02);
        // Cloth, dust and skin let some light around the edge.
        let round_ = max((dot(n, way) + 0.18) / 1.18, 0.0);
        let much = a * max(l.tint.r, max(l.tint.g, l.tint.b));
        if (much * max(round_, step(0.5, max(gloss, body * 2.0))) < 0.006) { continue; }
        var way_ = 1.0;
        // The list begins with what gives most here.
        if (l.tint.a > 0.0) { way_ = open_way(i32(i), l, p, jit, select(select(0.08, 0.22, z > 0.05), 0.5, body > 0.21), much > 0.12 && k < 4u); }
        // Where a thing meets the ground it takes some of every light.
        let light_ = l.tint.rgb * a * way_ * select(1.0, mix(1.0, sky, 0.65), z < 0.05);
        lit += light_ * round_;
        // The strongest lamp alone makes the edge, on its side and never from below.
        if (luma(light_) > best) {
            best = luma(light_);
            around_ = light_ * smoothstep(0.1, 0.55, dot(n, way)) * smoothstep(0.3, 0.8, dot(edge, vec2f((way.x - way.y) * 0.707, (way.x + way.y) * 0.354 - way.z * 0.866)));
        }
        if (gloss < 0.3) { continue; }
        let half_ = normalize(way + VIEW);
        gleam += light_ * pow(max(dot(n, half_), 0.0), sharp) * force * (0.4 + 0.6 * min(l.aim.w, 1.0)) * smoothstep(-0.1, 0.2, dot(n, way));
    }
    var out = tone * lit + gleam * select(0.6, 1.0, z <= 0.0);

    // The living have an edge of cold sky, and never less light than `body` asks for.
    if (body > 0.21) {
        // It comes from the upper left, so that one side stays dark.
        let need = max(body - 0.25, 0.0) * (0.4 + 0.75 * max(dot(n, vec3f(-0.17, 0.68, 0.71)), 0.0));
        let have = luma(lit);
        let cold = mix(g.ambient.rgb / max(luma(g.ambient.rgb), 0.001), vec3f(0.80, 1.0, 1.25), 0.4);
        out += tone * mix(lit / max(have, 0.0005), cold, 0.1) * max(need - have, 0.0);
        var rim = 0.3 * smoothstep(0.5, 0.95, 1.0 - max(dot(n, VIEW), 0.0)) * (0.3 + 0.7 * n.z) + above_;
        // Where there is light enough, nobody needs an edge.
        rim *= 1.0 - smoothstep(0.04, 0.25, have);
        // Towards a lamp the outline has the color of the lamp.
        let warm = around_ / (1.0 + luma(around_)) * smoothstep(0.4, 0.0, edge.y) * smoothstep(0.2, 0.4, z);
        rim *= 1.0 - smoothstep(0.02, 0.2, luma(warm));
        let shows = mix(0.3, 1.0, smoothstep(0.01, 0.08, luma(tone)));
        out += rim * mix(0.6, 1.0, shows) * cold * (0.034 + 0.3 * luma(g.ambient.rgb)) + warm * (0.8 * tone + 0.016 * shows);
    }
    return Lit(out, gleam, lit);
}

/// How far, in pixels, what shows `up` pixels above a point of the water reaches over the line that the water sees there.
fn stands(at: vec2f, up: f32, z: f32) -> f32 {
    let there = textureLoad(place, vec2i(clamp(at - vec2f(0.0, up), vec2f(0.0), g.size - 1.0)), 0).x;
    return select(-1.0, 2.0 * (there - z) * RISE * g.scale - up, there > 0.05);
}
/// What water mirrors when it is calm, from the last picture, at half the size: a point and its image lie two heights apart.
@fragment fn mirror_f(@builtin(position) at_: vec4f) -> @location(0) vec4f {
    let at = at_.xy * 2.0;
    let px = vec2i(min(at, g.size - 1.0));
    let z = textureLoad(place, px, 0).x;
    if (z > 0.03 || z < -1.0 || textureLoad(slope, px, 0).z < 0.6) { return vec4f(0.0); }
    let top = 4.2 * 2.0 * RISE * g.scale;
    let steps = array<i32, 3>(0, 22, 36)[detail()];
    var sum = vec4f(0.0);
    var last = 0.0;
    var was = -1.0;
    for (var k = 1; k <= steps; k++) {
        let u = f32(k) / f32(steps);
        let up = top * u * u + 1.0;
        if (at.y - up < 0.0) { break; }
        let over = stands(at, up, z);
        var hit = up;
        var met = 0.0;
        if (over >= 0.0 && was < 0.0) {
            var lo = last;
            var least = over;
            for (var j = 0; j < 5; j++) {
                let half_ = (lo + hit) * 0.5;
                let o = stands(at, half_, z);
                if (o >= 0.0) { hit = half_; least = o; } else { lo = half_; }
            }
            // The line passes under what hangs above it.
            met = 1.0 - smoothstep(18.0 * g.scale, 60.0 * g.scale, least);
        } else if (over >= 0.0 && over < was - (up - last) - 12.0 * g.scale) {
            // It comes out from behind that, and is already behind what stands there: a wall is met as far below as it is over the line.
            met = 1.0;
            if (abs(stands(at, up - over, z)) < 8.0 * g.scale) { hit = up - over; }
        }
        if (met > 0.0) {
            // Upper edges fade, and what is thin is left out: each column finds its own height, and strings would stand as combs.
            var whole = 0.0;
            for (var j = 0; j < 6; j++) { whole += smoothstep(-3.0, 3.0, stands(at + vec2f((f32(j % 3) - 1.0) * 5.0 * g.scale, 0.0), hit + (f32(j) + 0.6) * 4.5 * g.scale, z)) / 6.0; }
            let from_ = at - vec2f(0.0, hit);
            let old = ((from_ - g.size * 0.5) / g.scale + g.cam - g.last) * g.old_scale + g.size * 0.5;
            let c = min(textureSampleLevel(before, smooth_, clamp(old / g.size, vec2f(0.002), vec2f(0.998)), 0.0).rgb, vec3f(1.0));
            // What shines is dimmer in the water than above it.
            // The image ends before the picture does, and in a puddle it fades with the way from the foot of the thing.
            let far_ = smoothstep(0.0, 70.0 * g.scale, from_.y) / (1.0 + hit / (260.0 * g.scale) * step(-0.03, z));
            sum += vec4f(c / (1.0 + 1.2 * luma(c)), 1.0) * met * far_ * smoothstep(0.45, 0.95, whole) * (1.0 - sum.a);
            if (met * whole > 0.9) { break; }
        }
        was = over;
        last = up;
    }
    return sum;
}

@fragment fn light_f(@builtin(position) at: vec4f) -> @location(0) vec4f {
    let px = vec2i(at.xy);
    let c = textureLoad(albedo, px, 0).rgb;
    let s = textureLoad(slope, px, 0);
    let w = textureLoad(place, px, 0);
    let tone = c * c;
    let z = w.x;
    let gloss = s.z;
    let p = world(at.xy, z);
    let n = upright(s.xy * 2.0 - 1.0);
    let jit = spread(at.xy);

    // Corners are darker: what stands higher around a spot takes part of its sky.
    var shut = 0.0;
    let ring = 0.42 * METRE * g.scale;
    let corners = array<i32, 3>(0, 3, 5)[detail()];
    for (var k = 0; k < corners; k++) {
        let a = (f32(k) + jit) * TAU / f32(corners);
        let o = vec2f(cos(a), sin(a) * 0.7) * ring * (0.35 + 0.65 * fract(jit * 7.0 + f32(k) * 0.618));
        let e = vec2i(clamp(at.xy + o, vec2f(0.0), g.size - 1.0));
        let v = world(vec2f(e) + 0.5, textureLoad(place, e, 0).x) - p;
        let d = length(v);
        // Heights come in steps of up to six centimetres, which are no corner.
        shut += clamp((dot(v, n) - 0.06) / max(d, 0.1) - 0.06, 0.0, 0.6) * (1.0 - smoothstep(0.35, 1.1, d));
    }
    // Pixels are lit in fours, each with samples of its own: on one face they share what they found.
    // By day the grain of so few samples shows on rough, bright faces: neighbours share the shade.
    if (g.key.w < 0.6) {
        let odd = 1.0 - 4.0 * fract(floor(at.xy) * 0.5);
        let flat_ = smoothstep(vec2f(0.12), vec2f(0.05), abs(vec2f(dpdx(z), dpdy(z))));
        shut = max(shut + (dpdx(shut) * odd.x * flat_.x + dpdy(shut) / dpdy(at.y) * odd.y * flat_.y) * 0.5, 0.0);
    }
    let got = lit_by_all(at.xy, p, n, tone, gloss, w.z, clamp(1.0 - shut * 2.5 / f32(max(corners, 1)), 0.25, 1.0), jit);
    let even = 1.0 - 4.0 * fract(floor(at.xy) * 0.5);
    let near_ = smoothstep(vec2f(0.12), vec2f(0.05), abs(vec2f(dpdx(z), dpdy(z))));
    let alike = smoothstep(vec2f(0.12), vec2f(0.04), vec2f(length(dpdx(n)), length(dpdy(n)))) * near_;
    let across = dpdx(got.light) * even.x * alike.x + dpdy(got.light) / dpdy(at.y) * even.y * alike.y;
    var out = max(got.out + tone * across * 0.5, vec3f(0.0));

    // Lamps under the water show through it.
    if (z < 0.0 && z > -1.0 && gloss > 0.7) {
        for (var i = 0; i < i32(g.lift.w); i++) {
            let l = lamps.list[i];
            if (l.spot.z >= -0.22) { continue; }
            let v = world(at.xy, l.spot.z).xy + n.xy * 0.9 - l.spot.xy;
            let d = dot(v, v) / (l.spot.w * l.spot.w);
            if (d < 1.0) { out += l.tint.rgb * (1.0 - d) * (1.0 - d) * (0.16 + 0.5 * exp(-d * 22.0)) * exp(0.5 * l.spot.z); }
        }
    }

    // What is wet mirrors what stands behind it: a point and its image lie two heights apart.
    // A puddle ends in a thin film that mirrors little.
    let mirror = smoothstep(0.72, 0.8, gloss) * mix(1.0, 0.25 + 0.75 * smoothstep(0.8, 0.88, gloss), step(-0.03, z)) * step(z, 0.03) * step(-1.0, z);
    if (mirror > 0.0) {
        let t_ = list_at(at.xy, 2);
        let bent = n.xy * vec2f(1.0, 1.0);
        let side_ = (bent.x - bent.y) * 0.75;
        let long = (bent.x + bent.y) * 0.5;
        // The lid of dust overhead: uneven, moving slowly, brighter towards the far shore.
        let lid = cloud(p.xy * 0.09 - g.wind * g.time * 0.02).x * 0.7 + cloud(p.xy * 0.31 + n.xy * 1.5).x * 0.3;
        let shore = select(0.45 + 0.4 * (1.0 - at.y / g.size.y), min(-w.z, 1.0), w.z < 0.0);
        var image = (g.ambient.rgb * 0.11 + luma(g.ambient.rgb) * 0.04 + g.fog.rgb * 0.13 + g.key.rgb * 0.03) * (0.35 + 1.1 * lid) * (0.75 + 1.1 * shore) * (1.0 + g.more.y * 6.0);
        // Every lamp draws a long soft line towards the viewer, which ends before the shore.
        var inner = 1.0;
        if (z > -0.03) {
            inner = 0.0;
            for (var k = 0; k < 6; k++) {
                let o = vec2f(f32(k % 3) - 1.0, (f32(k % 2) * 2.0 - 1.0) * (0.5 + 0.5 * f32(k / 2))) * 0.09 * METRE * g.scale;
                inner += smoothstep(0.8, 0.97, textureLoad(slope, vec2i(clamp(at.xy + o, vec2f(0.0), g.size - 1.0)), 0).z) / 6.0;
            }
            inner *= smoothstep(0.8, 0.9, gloss) * smoothstep(0.35, 1.0, inner);
        }
        for (var k = 0u; k < 16u; k++) {
            let i = (t_[k >> 2u] >> ((k & 3u) * 8u)) & 255u;
            if (i == 255u) { break; }
            let l = lamps.list[i];
            if (l.spot.z <= z) { continue; }
            let to_ = (pixel(vec3f(l.spot.xy, 2.0 * z - l.spot.z)) - at.xy) / (METRE * g.scale) + vec2f(side_, long) * 1.6;
            let far_ = max(abs(to_.y) - 0.1, 0.0);
            let thin = 0.07 + 0.10 * far_;
            image += l.tint.rgb * (0.07 / thin) * exp(-to_.x * to_.x / (thin * thin) - far_ * 1.5) * 0.55 * smoothstep(2.6, 1.4, far_) * inner * l.aim.w;
        }
        // Waves pull the image about, and nothing in it is sharp.
        var there = vec4f(0.0);
        for (var k = 0; k < 4; k++) {
            let o = array<vec2f, 4>(vec2f(-1.2, -3.5), vec2f(3.4, -1.2), vec2f(-3.4, 1.2), vec2f(1.2, 3.5))[k];
            there += textureSampleLevel(calm, smooth_, (at.xy + (vec2f(side_, -0.6 * long) * 70.0 + o) * g.scale) * 0.5 / vec2f(textureDimensions(calm)), 0.0) * 0.25;
        }
        there *= 0.7 + 0.3 * inner;
        image = image * (1.0 - there.a) + there.rgb;
        // Rings and ripples catch what light there is.
        out += got.light * smoothstep(0.05, 0.4, length(n.xy)) * 0.10 * mirror;
        // Through a puddle some of the ground shows.
        let thin_ = step(-0.03, z);
        let grazing = (0.42 + 0.5 * pow(1.0 - max(dot(n, VIEW), 0.0), 2.0)) * (1.0 - 0.25 * thin_);
        out = mix(out, out * (0.35 + 0.3 * thin_) + image, mirror * grazing);
        out += got.gleam * mirror * 0.9;
    }

    out += tone * w.y * 5.0 + vec3f(luma(tone)) * w.y * 0.8;
    // Past the rim the land runs on into the dark.
    let past = max(max(-p.x, p.x - g.map.x), max(-p.y, p.y - g.map.y));
    if (past > 0.0) { let sunk = smoothstep(0.0, 10.0, past); out = mix(out, g.fog.rgb * 0.3, sunk) * (1.0 - sunk * sunk * 0.85); }
    let air = textureSampleLevel(haze, smooth_, at.xy / g.size, 0.0);
    return vec4f(out * air.a + air.rgb, 1.0);
}

// What opens for the one to watch, or fades as a whole, lies over the finished light.

@fragment fn ghost_f(v: Sprite) -> @location(0) vec4f {
    let s = skin_of(v);
    let at = v.at.xy;
    if (s.a < 0.02 || s.there >= 0.995 || textureLoad(place, vec2i(clamp(at, vec2f(0.0), g.size - 1.0)), 0).x > s.z + 0.06) { discard; }
    let got = lit_by_all(at, world(at, s.z), upright(s.n), s.tone, s.gloss, 0.0, 1.0, spread(at));
    let out = got.out + s.tone * s.glow * 5.0 + vec3f(luma(s.tone)) * s.glow * 0.8;
    let air = textureSampleLevel(haze, smooth_, at / g.size, 0.0);
    let a = s.a * s.there;
    return vec4f((out * air.a + air.rgb) * a, a);
}

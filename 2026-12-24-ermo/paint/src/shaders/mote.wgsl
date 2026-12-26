// What floats, falls, burns and flies, drawn over the lit picture. Colours are already multiplied by alpha:
// alpha 0 only adds light, alpha 1 only covers.

struct Mote {
    @builtin(position) at: vec4f, @location(0) uv: vec2f, @location(1) z: f32,
    @location(2) @interpolate(flat) tone: vec4f, @location(3) @interpolate(flat) how: vec4f, @location(4) @interpolate(flat) lit: vec3f, @location(5) long: f32,
}
const SOFT = 0.0; const PUFF = 1.0; const FLAME = 2.0; const STREAK = 3.0; const RING = 4.0; const SHARD = 5.0; const DROP = 6.0; const BOLT = 7.0; const RAY = 8.0; const STAR = 9.0; const FOAM = 10.0; const ROPE = 11.0; const BLAST = 12.0; const SCORCH = 13.0;

@vertex fn mote_v(@builtin(vertex_index) i: u32, @location(0) spot: vec4f, @location(1) way: vec4f, @location(2) tone: vec4f, @location(3) how: vec4f) -> Mote {
    let c = corner(i) * 2.0 - 1.0;
    var out: Mote;
    out.uv = c;
    out.tone = tone;
    out.how = how;
    out.long = 1.0;
    let kind_ = how.x;
    if (kind_ == RING || kind_ == FOAM || kind_ == SCORCH) {
        out.at = clip(pixel(vec3f(spot.xy + c * spot.w, spot.z)));
        out.z = spot.z + 0.05;
    } else if (dot(way.xyz, way.xyz) > 0.0) {
        let a = pixel(spot.xyz);
        let b = pixel(spot.xyz + way.xyz);
        let v = b - a;
        let long = max(length(v), 0.001);
        let d = v / long;
        let wide = max(spot.w * METRE * g.scale, 0.8);
        let t = c.y * 0.5 + 0.5;
        out.at = clip(mix(a, b, t) + d * c.y * wide + vec2f(-d.y, d.x) * c.x * wide);
        out.z = spot.z + way.z * t;
        out.long = long / wide * 0.5;
    } else {
        let r = vec2f(cos(way.w), sin(way.w));
        var v = c * spot.w;
        if (kind_ == FLAME) { v = vec2f(c.x, c.y * 1.75 + 1.45) * spot.w; v.x += (g.wind.x - g.wind.y) * 0.035 * max(v.y, 0.0) * how.w; }
        else { v = vec2f(v.x * r.x - v.y * r.y, v.x * r.y + v.y * r.x); }
        out.at = clip(pixel(spot.xyz) + vec2f(v.x, -v.y) * METRE * g.scale);
        out.z = spot.z + v.y * select(0.866, 1.15, kind_ == FLAME);
    }
    out.lit = vec3f(1.0);
    if (how.w < 1.0) { out.lit = mix(around(spot.xyz + way.xyz * 0.5), vec3f(1.0), how.w); }
    return out;
}

/// Black, red, orange, yellow, white.
fn burning(t: f32) -> vec3f { return vec3f(1.5 * smoothstep(0.0, 0.42, t), 0.95 * smoothstep(0.2, 1.05, t) * t, 0.22 * smoothstep(0.8, 1.3, t)) * (0.35 + 1.25 * t); }

@fragment fn mote_f(v: Mote) -> @location(0) vec4f {
    let ground_ = textureLoad(place, vec2i(clamp(v.at.xy, vec2f(0.0), g.size - 1.0)), 0).x;
    let gap = v.z - ground_;
    let r = length(v.uv);
    let kind_ = v.how.x;
    let age = v.how.y;
    let seed = v.how.z;
    var tone = v.tone.rgb * v.lit;
    var a = 0.0;
    var cover = v.tone.a;
    var soft = 0.12;
    if (kind_ == SOFT) {
        a = exp(-r * r * 4.0) - 0.018;
        a += 1.4 * smoothstep(0.42, 0.1, r);
    } else if (kind_ == PUFF) {
        soft = 0.7;
        if (r > 1.0) { discard; }
        let q = v.uv * 1.35 + vec2f(seed * 91.0, seed * 47.0);
        let n = cloud(q * 1.15 + vec2f(0.0, age * 0.9)).x * 0.6 + cloud(q * 2.6 - vec2f(0.0, age * 1.7)).y * 0.4;
        let body = 1.0 - r * r;
        a = smoothstep(0.16 + age * 0.42, 0.95, body * (0.45 + n));
        // The side towards the light is brighter than the one in its own shade.
        tone *= 0.55 + 0.9 * clamp(n * 0.7 + v.uv.y * 0.35 - 0.05, 0.0, 1.0);
    } else if (kind_ == FLAME) {
        soft = 0.25;
        let h = v.uv.y * 0.5 + 0.5;
        let t = g.time * 1.0 + seed * 50.0;
        let q = vec2f(v.uv.x * 1.15 + seed * 31.0, -h * 1.5);
        let bend = (cloud(q * vec2f(1.6, 1.3) - vec2f(0.0, -t * 1.9)).xy - 0.5) * vec2f(1.5, 0.5) * h;
        let n = cloud((q + bend * 0.5) * vec2f(2.6, 1.7) + vec2f(0.0, t * 3.1)).x * 0.62 + cloud((q + bend) * vec2f(5.2, 3.2) + vec2f(3.0, t * 4.8)).x * 0.38;
        let x = (v.uv.x + bend.x * 0.55) / mix(0.92, 0.36, h);
        let body = (1.0 - x * x) * smoothstep(0.0, 0.12, h) * (1.12 - h);
        let heat = clamp(body * 1.25 + (n - 0.62) * (0.65 + 1.25 * h) - smoothstep(0.7, 0.98, h), 0.0, 1.3);
        let f = smoothstep(0.05, 0.5, heat);
        let fire = burning(heat);
        // A blue flame burns the other way round.
        return vec4f(select(fire, fire.zyx, v.tone.b > v.tone.r) * v.tone.rgb * f * v.tone.a, f * 0.35 * v.tone.a) * smoothstep(-0.02, soft, gap);
    } else if (kind_ == BLAST) {
        // It covers what is behind, so that many of them never add up to one white sheet.
        if (r > 1.0) { discard; }
        let q = vec2f(v.uv.x, v.uv.y * (1.0 + v.long)) * 0.8 + vec2f(seed * 91.0, seed * 47.0);
        let n = cloud(q * 1.2 - vec2f(0.0, age * 0.8)).x * 0.6 + cloud(q * 3.1 + age * 1.3).y * 0.4;
        // Narrow where it comes from, torn where it goes.
        let along = v.uv.y * 0.5 + 0.5;
        let x = v.uv.x / mix(0.45, 1.0, smoothstep(0.0, 0.7, along));
        let body = max(1.0 - x * x - v.uv.y * v.uv.y, 0.0);
        let heat = clamp((body * 0.7 + n * 1.1 - 0.3) * (1.45 - 1.9 * age), 0.0, 1.25);
        let ember = vec3f(1.3 * smoothstep(0.08, 0.6, heat), 0.85 * smoothstep(0.25, 1.1, heat) * heat + 0.2 * smoothstep(0.1, 0.6, heat), 0.2 * smoothstep(0.7, 1.25, heat)) * (0.2 + 1.45 * heat);
        a = smoothstep(0.16 + 0.3 * age, 0.46 + 0.34 * age, body * (0.35 + 1.1 * n)) * (1.0 - smoothstep(0.55, 1.0, age)) * cover;
        return vec4f((ember * v.tone.rgb + 0.006) * a, a) * smoothstep(-0.05, 0.35, gap);
    } else if (kind_ == SCORCH) {
        let n = cloud(v.uv * 1.3 + seed * 17.0).x * 0.55 + cloud(v.uv * 4.7 + seed * 5.0).y * 0.45;
        a = smoothstep(0.2, 0.85, (1.0 - r) * 1.25 + (n - 0.5) * 1.1) * cover * smoothstep(-0.2, -0.04, gap) * step(-0.05, ground_);
        return vec4f(v.tone.rgb * a * pow(1.0 - abs(cloud(v.uv * 6.0 + seed * 29.0).x * 2.0 - 1.0), 12.0) * smoothstep(0.35, 0.65, cloud(v.uv * 2.3 + seed).x), a);
    } else if (kind_ == STREAK) {
        let t = v.uv.y * 0.5 + 0.5;
        a = exp(-v.uv.x * v.uv.x * 5.0) * smoothstep(0.0, 0.75, t) * smoothstep(1.0, 0.92, t);
        soft = 0.04;
    } else if (kind_ == RING) {
        let d = abs(r - 0.9 * age) / ((0.05 - 0.025 * age) * select(1.0, 0.8, v.how.w > 1.5));
        a = exp(-d * d) + 0.22 * smoothstep(0.9 * age, 0.0, 0.9 * age - r) * step(r, 0.9 * age);
        a *= 1.5 * smoothstep(0.25, 0.75, cloud(v.uv * 4.0 + seed * 9.0).x);
        soft = 0.02;
        if (gap < -0.12) { a *= smoothstep(-0.6, -0.12, gap); }
        return vec4f(tone * a, a * cover);
    } else if (kind_ == SHARD) {
        let q = abs(v.uv);
        let d = max(q.x * 1.7 + q.y * 0.75, q.y);
        if (d > 0.9) { discard; }
        a = 1.0;
        let spark = pow(max(sin(age * 31.0 + seed * 40.0), 0.0), 12.0);
        tone *= 0.55 + 0.7 * step(v.uv.x + v.uv.y * 0.4, 0.0) + spark * 5.0;
        soft = 0.03;
    } else if (kind_ == DROP) {
        if (r > 1.0) { discard; }
        a = smoothstep(1.0, 0.75, r);
        tone *= 0.7 + 1.3 * smoothstep(0.5, 0.1, distance(v.uv, vec2f(-0.3, 0.35)));
        soft = 0.02;
    } else if (kind_ == BOLT) {
        let t = (v.uv.y * 0.5 + 0.5) * v.long;
        let beat = floor(g.time * 26.0) + seed * 100.0;
        let ends = smoothstep(0.0, 0.12, v.uv.y * 0.5 + 0.5) * smoothstep(1.0, 0.88, v.uv.y * 0.5 + 0.5);
        let off = ((cloud(vec2f(t * 0.55, beat * 1.37)).x - 0.5) * 1.3 + (cloud(vec2f(t * 1.9, beat * 2.11)).x - 0.5) * 0.55) * ends;
        let d = abs(v.uv.x - off);
        a = 0.012 / (d * d + 0.004) + 0.12 * exp(-d * 4.0);
        a = min(a, 4.0) * smoothstep(1.0, 0.7, abs(v.uv.x)) * smoothstep(1.0, 0.8, abs(v.uv.y));
        soft = 0.1;
    } else if (kind_ == RAY) {
        // It leaves narrow and softly, and ends softly.
        let t = (v.uv.y + 1.0) * (v.long + 1.0) - 1.0;
        let x = abs(v.uv.x) / mix(0.3, 1.0, smoothstep(0.0, 1.2, t));
        a = 1.7 * smoothstep(0.24, 0.05, x) + 0.5 * exp(-x * x * 7.0) * (0.7 + 0.6 * cloud(vec2f(v.uv.y * v.long * 0.4 - g.time * 3.0, seed)).x);
        a *= smoothstep(1.0, 0.6, x) * smoothstep(0.0, 0.4, t) * smoothstep(1.0, 0.3, t - 2.0 * v.long);
        soft = 0.1;
    } else if (kind_ == STAR) {
        let q = abs(v.uv);
        a = 0.022 / (q.x * q.y * 6.0 + 0.012 + r * r * 0.35) * smoothstep(1.0, 0.3, r) + 0.5 * exp(-r * r * 9.0);
    } else if (kind_ == FOAM) {
        let d = abs(r - 0.35 - 0.6 * age);
        a = smoothstep(0.09, 0.0, d) * (0.4 + 0.9 * cloud(v.uv * 6.0 + seed * 13.0).x) * (1.0 - age);
        if (gap < -0.2) { discard; }
        return vec4f(tone * a, a * cover) * v.tone.a;
    } else {
        a = smoothstep(1.0, 0.6, abs(v.uv.x));
        tone *= 0.6 + 0.5 * (1.0 - v.uv.x);
        soft = 0.02;
    }
    let seen = smoothstep(-0.02, soft, gap);
    // The fourth value of the colour is how much it covers: light alone leaves what is behind.
    return vec4f(tone * a * select(1.0, v.tone.a, v.how.w < 0.5), min(a, 1.0) * cover * select(0.0, 1.0, v.how.w < 0.5)) * seen;
}

// Warnings and choices on the ground.

struct Mark { @builtin(position) at: vec4f, @location(0) v: vec2f, @location(1) @interpolate(flat) shape: vec4f, @location(2) @interpolate(flat) tone: vec4f, @location(3) @interpolate(flat) how: vec4f }
@vertex fn mark_v(@builtin(vertex_index) i: u32, @location(0) spot: vec4f, @location(1) shape: vec4f, @location(2) tone: vec4f, @location(3) how: vec4f) -> Mark {
    let c = corner(i) * 2.0 - 1.0;
    let a = vec2f(cos(shape.w), sin(shape.w));
    var v = c * (spot.w + 0.25);
    if (shape.x == 3.0) { v = vec2f((c.x * 0.5 + 0.5) * (shape.y + 0.4) - 0.2, c.y * (shape.z * 0.5 + 0.2)); }
    return Mark(clip(pixel(vec3f(spot.xy + vec2f(v.x * a.x - v.y * a.y, v.x * a.y + v.y * a.x), spot.z))), v, shape, tone, how);
}
@fragment fn mark_f(v: Mark) -> @location(0) vec4f {
    let there = textureLoad(place, vec2i(clamp(v.at.xy, vec2f(0.0), g.size - 1.0)), 0);
    let z = there.x;
    // Under water `place` holds the bed; the mark lies on the surface.
    var floor_ = (1.0 - smoothstep(0.03, 0.16, z)) * smoothstep(-0.6, -0.4, z);
    // The ring of the one who plays shows through others who stand on it.
    if (v.how.y > 0.5 && there.z > 0.21) { floor_ = max(floor_, 0.6 * smoothstep(0.55, 0.85, length(v.v + vec2f(z * RISE / 80.0)))); }
    let kind_ = v.shape.x;
    // The edge of a blow shows through whoever stands before it.
    let through = select(0.0, 0.42, kind_ != 1.0 && there.z > 0.21 && z > 0.03);
    if (floor_ + through <= 0.0) { discard; }
    let r = length(v.v);
    // Distance to the edge, and how far along the blow has come.
    var d = r - v.shape.y;
    var t = r / v.shape.y;
    if (kind_ == 2.0) {
        let a = abs(atan2(v.v.y, v.v.x));
        d = max(d, select(r * sin(min(a - v.shape.z, 1.5707)), r * 0.2, a - v.shape.z > 1.5707));
    } else if (kind_ == 3.0) {
        d = max(max(-v.v.x, v.v.x - v.shape.y), abs(v.v.y) - v.shape.z * 0.5);
        t = v.v.x / v.shape.y;
    }
    let fine = 1.0 / (METRE * g.scale);
    let line = smoothstep(0.03 + fine, 0.012, abs(d + 0.02));
    let glow = exp(-abs(d) * 9.0) * 0.34;
    if (kind_ == 1.0) { let a = (line * 1.1 + glow * 0.8) * v.tone.a * floor_; return vec4f(v.tone.rgb * a, a * 0.45); }
    let fill = v.how.x;
    let within = smoothstep(fine, -fine, d);
    let front = smoothstep(0.02, -0.02, t - fill);
    let edge = exp(-abs(t - fill) * 22.0) * step(0.01, fill);
    let grit = 0.55 + 0.9 * cloud(v.v * 1.7 + g.time * 0.15).x;
    let blink = 1.0 + 0.5 * step(0.78, fill) * step(0.5, fract(g.time * 9.0));
    let a = clamp(line * 0.95 + glow + within * (0.10 + 0.24 * front + 0.35 * edge) * grit, 0.0, 1.0) * floor_;
    let all_ = max(a, line * through) * v.tone.a * blink;
    return vec4f(v.tone.rgb * all_, all_ * 0.55);
}

// Weather. Every drop is a number; its place follows from the clock.

struct Fall { @builtin(position) at: vec4f, @location(0) uv: vec2f, @location(1) z: f32, @location(2) @interpolate(flat) tone: vec4f, @location(3) @interpolate(flat) what: f32 }
fn scattered(h: vec2f) -> vec2f {
    let room = g.size / g.scale + vec2f(500.0, 1100.0);
    return (fract(h - g.cam / room) - 0.5) * room + g.cam;
}
fn roofed(p: vec2f) -> bool {
    for (var k = 0; k < 8; k++) { let v = p - g.roofs[k].xy; if (all(v >= vec2f(0.0)) && all(v < g.roofs[k].zw)) { return true; } }
    return false;
}
/// Drops before a hall are high up where they cross its picture. They would look like rain in it.
fn over_hall(at: vec2f) -> bool { return roofed(world(at, 0.0).xy); }
fn land(s: vec2f) -> vec2f { return vec2f(s.y / 40.0 + s.x / 80.0, s.y / 40.0 - s.x / 80.0) * 0.5; }

@vertex fn rain_v(@builtin(vertex_index) i: u32, @builtin(instance_index) n: u32) -> Fall {
    let c = corner(i) * 2.0 - 1.0;
    let splash = (n & 1u) == 1u;
    let k = i32(n >> 1u);
    let speed = 1.15 + hash(vec2i(k, 1), 21u) * 0.5;
    let clock = g.time * speed + hash(vec2i(k, 2), 22u) * 40.0;
    let turn_ = floor(clock);
    let t = clock - turn_;
    let h = vec2f(hash(vec2i(k, i32(turn_)), 23u), hash(vec2i(k, i32(turn_)), 24u));
    let p = land(scattered(h));
    var out: Fall;
    out.uv = c;
    out.what = 0.0;
    let drop_ = 0.62;
    if (roofed(p)) { out.at = vec4f(2.0, 2.0, 0.0, 1.0); return out; }
    if (splash) {
        let a = (t - drop_) / (1.0 - drop_);
        let size = select(0.0, 0.02 + 0.055 * a, a > 0.0) * (0.6 + 0.8 * hash(vec2i(k, i32(turn_)), 27u));
        let q = vec3f(p, 0.03);
        out.at = clip(pixel(q) + vec2f(c.x, c.y * 0.62 - 0.35 * (1.0 - a)) * size * METRE * g.scale);
        out.z = 0.12;
        out.what = 1.0 + max(a, 0.0);
        out.tone = vec4f(min(around(q), vec3f(2.0)) * 0.22 * (1.0 - max(a, 0.0)), 0.0);
        return out;
    }
    let a = t / drop_;
    let z = (1.0 - a) * 11.0;
    let way = vec3f(g.wind * 0.07, -1.0);
    let q = vec3f(p, 0.0) - way * z;
    let long = 0.62;
    let a0 = pixel(q);
    let a1 = pixel(q - way * long);
    let d = normalize(a1 - a0 + vec2f(0.0, -0.001));
    out.at = clip(mix(a0, a1, c.y * 0.5 + 0.5) + vec2f(-d.y, d.x) * c.x * max(0.011 * METRE * g.scale, 0.75));
    if (a >= 1.0 || over_hall(a0)) { out.at = vec4f(2.0, 2.0, 0.0, 1.0); }
    out.z = z + long * (c.y * 0.5 + 0.5);
    out.tone = vec4f(min(around(q), vec3f(2.5)) * 0.3 + 0.004, 0.0) * (0.5 + 0.8 * hash(vec2i(k, 5), 25u));
    return out;
}
/// Ash 0, snow 1, dust 2, spores 3.
@vertex fn flake_v(@builtin(vertex_index) i: u32, @builtin(instance_index) n: u32) -> Fall {
    let c = corner(i) * 2.0 - 1.0;
    let what = turn.a.x;
    let k = i32(n) + i32(what) * 5000;
    let h = vec4f(hash(vec2i(k, 1), 31u), hash(vec2i(k, 2), 32u), hash(vec2i(k, 3), 33u), hash(vec2i(k, 4), 34u));
    let floats = what > 1.5;
    let top = select(7.5, 3.2, floats);
    let speed = select(0.55 + h.w * 0.7, 0.03, floats) * select(1.0, 1.4, what == 1.0);
    let z = top * (1.0 - fract(h.z + g.time * speed / top));
    let life = (top - z) / speed;
    let sway = vec2f(sin(g.time * (0.6 + h.w) + h.x * 40.0), cos(g.time * (0.5 + h.z * 0.7) + h.y * 40.0)) * select(0.28, 0.5, floats);
    let blown = g.wind * select(0.55, 0.3, floats) * g.time;
    let room = g.size / g.scale + vec2f(500.0, 1100.0);
    let b = vec2f((blown.x - blown.y) * 80.0, (blown.x + blown.y) * 40.0) / room;
    let p = vec3f(land(scattered(h.xy + b)) + sway * min(z, 1.0), z);
    let close = step(0.965, h.w) * f32(what < 1.5);
    var size = mix(0.011, 0.024, h.z) * select(1.0, 0.75, floats) + close * 0.05;
    let spin = g.time * (h.x - 0.5) * 5.0 + h.y * TAU;
    let flat_ = mix(0.35, 1.0, abs(sin(spin * 0.7)));
    let v = vec2f(c.x * cos(spin) - c.y * flat_ * sin(spin), c.x * sin(spin) + c.y * flat_ * cos(spin)) * max(size * METRE * g.scale, 0.9);
    var out: Fall;
    out.uv = c;
    out.at = clip(pixel(p) + v);
    if (what < 1.5 && (roofed(p.xy) || over_hall(pixel(p)))) { out.at = vec4f(2.0, 2.0, 0.0, 1.0); }
    out.z = z + 0.05 + close * 20.0;
    out.what = 0.0;
    let light_ = min(around(p), vec3f(3.0));
    let fade = smoothstep(0.0, 0.25, z) * smoothstep(top, top * 0.85, z) * (1.0 - close * 0.72);
    if (what == 0.0) { out.tone = vec4f(light_ * vec3f(0.42, 0.41, 0.4) + 0.012 + vec3f(1.3, 0.32, 0.05) * step(0.955, h.y), 0.75) * fade; }
    else if (what == 1.0) { out.tone = vec4f(light_ * vec3f(0.85, 0.9, 1.0) + 0.02, 0.8) * fade; }
    else if (what == 2.0) { out.tone = vec4f(light_ * vec3f(0.5, 0.42, 0.32), 0.12) * fade * 0.8; }
    else { let beat = 0.55 + 0.45 * sin(g.time * 1.3 + h.x * 50.0); out.tone = vec4f(mix(vec3f(0.12, 0.75, 0.68), vec3f(0.45, 0.25, 0.9), step(0.7, h.y)) * beat * 1.5, 0.0) * fade; }
    return out;
}
@fragment fn fall_f(v: Fall) -> @location(0) vec4f {
    let z = textureLoad(place, vec2i(clamp(v.at.xy, vec2f(0.0), g.size - 1.0)), 0).x;
    let seen = smoothstep(-0.05, 0.05, v.z - z);
    if (seen <= 0.0) { discard; }
    if (v.what > 0.5) {
        if (z > 0.2) { discard; }
        let a = v.what - 1.0;
        let r = length(v.uv);
        let ring = smoothstep(0.22, 0.0, abs(r - 0.75));
        return v.tone * (ring * 0.9 + 0.5 * smoothstep(0.4, 0.0, distance(v.uv, vec2f(0.0, -0.5 * (1.0 - a)))));
    }
    return v.tone * smoothstep(1.0, 0.25, length(v.uv * vec2f(1.0, 1.0))) * seen;
}

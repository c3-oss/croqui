// Bloom, development, enlargement.

@fragment fn first_f(@builtin(position) at: vec4f) -> @location(0) vec4f {
    let uv = at.xy * 2.0 / g.size;
    let o = 1.0 / g.size;
    var sum = vec3f(0.0);
    var all_ = 0.0;
    for (var k = 0; k < 4; k++) {
        let c = min(textureSampleLevel(before, smooth_, uv + vec2f(f32(k & 1) * 2.0 - 1.0, f32(k >> 1u) * 2.0 - 1.0) * o, 0.0).rgb, vec3f(24.0));
        // A lone spark does not light the whole lens.
        let w = 1.0 / (1.0 + luma(c));
        sum += c * w;
        all_ += w;
    }
    let c = sum / all_;
    let l = luma(c);
    return vec4f(c * smoothstep(0.35, 1.6, l), 1.0);
}
@fragment fn down_f(@builtin(position) at: vec4f) -> @location(0) vec4f {
    let size = vec2f(textureDimensions(bloom));
    let uv = at.xy * 2.0 / size;
    let o = 1.0 / size;
    return vec4f((textureSampleLevel(bloom, smooth_, uv + vec2f(o.x, o.y), 0.0).rgb + textureSampleLevel(bloom, smooth_, uv + vec2f(-o.x, o.y), 0.0).rgb
        + textureSampleLevel(bloom, smooth_, uv + vec2f(o.x, -o.y), 0.0).rgb + textureSampleLevel(bloom, smooth_, uv - o, 0.0).rgb) * 0.25, 1.0);
}
@fragment fn up_f(@builtin(position) at: vec4f) -> @location(0) vec4f {
    let o = 1.0 / vec2f(textureDimensions(bloom));
    let uv = at.xy * 0.5 * o;
    var sum = textureSampleLevel(bloom, smooth_, uv, 0.0).rgb * 0.25;
    for (var k = 0; k < 4; k++) {
        let v = array<vec2f, 4>(vec2f(1.0, 0.0), vec2f(0.0, 1.0), vec2f(1.0, 1.0), vec2f(-1.0, 1.0))[k] * o;
        let w = select(0.0625, 0.125, k < 2);
        sum += (textureSampleLevel(bloom, smooth_, uv + v, 0.0).rgb + textureSampleLevel(bloom, smooth_, uv - v, 0.0).rgb) * w;
    }
    return vec4f(sum * 0.8, 1.0);
}

fn vein(p: vec2f) -> f32 { return 1.0 - abs(cloud(p).x * 2.0 - 1.0); }
fn curve(x: vec3f) -> vec3f { return clamp(x * (2.51 * x + 0.05) / (x * (2.43 * x + 0.62) + 0.13), vec3f(0.0), vec3f(1.0)); }
fn film(at: vec2f) -> vec3f {
    var uv = at / g.size;
    // Air trembles over big fires.
    var push = vec2f(0.0);
    for (var k = 0; k < 8; k++) {
        let h = g.heat[k];
        if (h.z <= 0.0) { break; }
        let v = (at - h.xy) / h.z;
        let m = exp(-v.x * v.x * 3.0) * smoothstep(0.35, -0.3, v.y) * smoothstep(-2.6, -0.8, v.y) * h.w;
        if (m > 0.01) { let w = wave(vec2f(at.x, at.y + g.time * 230.0 * g.scale) / (52.0 * g.scale) + f32(k)); push += (w.xy - 0.5) * m * 15.0 * g.scale; }
    }
    if (g.screen.w > 0.0) {
        let row = floor(at.y / (3.0 * max(g.scale, 0.6)));
        let beat = floor(g.time * 18.0);
        let slip = hash(vec2i(i32(row / 9.0), i32(beat)), 71u);
        push.x += (step(0.86, slip) * (hash(vec2i(i32(row / 9.0), i32(beat)), 72u) - 0.5) * 60.0 + (hash(vec2i(i32(row), i32(beat)), 73u) - 0.5) * 3.0) * g.screen.w * g.scale;
    }
    uv += push / g.size;
    var c = textureSampleLevel(before, smooth_, uv, 0.0).rgb;
    c += textureSampleLevel(bloom, smooth_, uv, 0.0).rgb * 0.09;
    c *= g.film.x;

    // Bright light keeps its colour and only slowly turns pale.
    let strong = max(max(c.r, max(c.g, c.b)), 1e-5);
    let held = curve(vec3f(strong)).x;
    var out = mix(curve(c), c * (held / strong), 0.55);
    out = pow(max(out, vec3f(0.0)), vec3f(0.4545));

    let l0 = luma(out);
    out = mix(vec3f(l0), out, g.film.y);
    out = max(out * g.gain.rgb + g.lift.rgb * (1.0 - out), vec3f(0.0));
    out = pow(out, 1.0 / max(g.gamma.rgb, vec3f(0.05)));
    let knee = 0.3;
    out = mix(out, select(knee * pow(out / knee, vec3f(1.35)), 1.0 - (1.0 - knee) * pow((1.0 - min(out, vec3f(1.0))) / (1.0 - knee), vec3f(1.35)), out > vec3f(knee)), (g.film.z - 1.0) * 1.5 + 0.06);

    let m = at / g.size - 0.5;
    let rim = dot(m, m) * 2.0;
    out *= 1.0 - g.film.w * smoothstep(0.12, 1.0, rim);
    let grain = (cloud(at / (g.scale * 7.0) + fract(g.time * vec2f(7.13, 3.71)) * 16.0).z - 0.5) * 0.07 * g.more.w;
    out += grain * (1.0 - 0.6 * luma(out)) * (0.3 + luma(out));
    if (g.gamma.w > 0.0 || g.screen.x > 0.0) {
        let veins = vec4f(cloud(at / (g.scale * 60.0)).xyz, vein(at / (g.scale * 60.0)));
        out = mix(out, vec3f(0.42, 0.03, 0.02) * (0.6 + 0.5 * veins.x), smoothstep(0.18, 0.75, rim + veins.w * 0.12) * g.gamma.w * 0.85);
        let ice = smoothstep(0.35, 1.0, rim * (0.8 + 0.9 * vein(at / (g.scale * 34.0))));
        out = mix(out, vec3f(0.62, 0.74, 0.82) * (0.5 + 0.6 * veins.w), ice * g.screen.x * 0.55);
    }
    let gray = luma(out);
    out = mix(out, vec3f(gray * 0.82, gray * 0.8, gray * 0.78), g.gain.w * 0.92);
    if (g.screen.w > 0.0) { out = mix(out, vec3f(hash(vec2i(at / max(g.scale * 2.0, 1.0)), u32(g.time * 24.0))), 0.09 * g.screen.w) * (1.0 - 0.18 * g.screen.w * step(0.5, fract(at.y / (6.0 * g.scale)))); }
    return clamp(out * (1.0 - g.screen.z), vec3f(0.0), vec3f(1.0));
}
@fragment fn film_f(@builtin(position) at: vec4f) -> @location(0) vec4f { return vec4f(film(at.xy) + (spread(at.xy) - 0.5) / 255.0, 1.0); }

// Enlarges along the edges instead of across them, then sharpens.

@fragment fn grow_f(@builtin(position) at: vec4f) -> @location(0) vec4f {
    let size = vec2f(textureDimensions(picture));
    let p = at.xy * turn.a.xy - 0.5;
    let base = floor(p);
    let f = p - base;
    var c: array<vec3f, 12>;
    let o = array<vec2i, 12>(vec2i(0, -1), vec2i(1, -1), vec2i(-1, 0), vec2i(0, 0), vec2i(1, 0), vec2i(2, 0), vec2i(-1, 1), vec2i(0, 1), vec2i(1, 1), vec2i(2, 1), vec2i(0, 2), vec2i(1, 2));
    for (var k = 0; k < 12; k++) { c[k] = textureLoad(picture, clamp(vec2i(base) + o[k], vec2i(0), vec2i(size) - 1), 0).rgb; }
    let l = array<f32, 12>(luma(c[0]), luma(c[1]), luma(c[2]), luma(c[3]), luma(c[4]), luma(c[5]), luma(c[6]), luma(c[7]), luma(c[8]), luma(c[9]), luma(c[10]), luma(c[11]));
    // Slope of the light at the four middle texels, weighed by how near they are.
    let w = vec4f((1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y);
    let s = array<vec2f, 4>(vec2f(l[4] - l[2], l[7] - l[0]), vec2f(l[5] - l[3], l[8] - l[1]), vec2f(l[8] - l[6], l[10] - l[3]), vec2f(l[9] - l[7], l[11] - l[4]));
    var d = s[0] * w.x + s[1] * w.y + s[2] * w.z + s[3] * w.w;
    let force = length(d);
    // Grass and gravel slope every way at once: they have no edge to follow and would turn into worms.
    let one = smoothstep(0.55, 0.9, length(s[0] + s[1] + s[2] + s[3]) / (length(s[0]) + length(s[1]) + length(s[2]) + length(s[3]) + 1e-4));
    let edge = smoothstep(0.02, 0.16, force) * one;
    d = select(vec2f(1.0, 0.0), d / max(force, 1e-5), force > 1e-4);
    var sum = vec3f(0.0);
    var all_ = 0.0;
    for (var k = 0; k < 12; k++) {
        let v = vec2f(o[k]) - f;
        // Narrow across the edge, long beside it.
        let r = vec2f(dot(v, d) * (1.0 + 0.25 * edge), dot(v, vec2f(-d.y, d.x)) * (1.0 - 0.35 * edge));
        let q = min(dot(r, r), 4.0);
        let a = 0.4 * q - 1.0;
        let b = 0.25 * q - 1.0;
        let kern = (1.5625 * a * a - 0.5625) * b * b;
        sum += c[k] * kern;
        all_ += kern;
    }
    let low = min(min(c[3], c[4]), min(c[7], c[8]));
    let top = max(max(c[3], c[4]), max(c[7], c[8]));
    let out = clamp(sum / all_, low, top);
    let plain = c[3] * w.x + c[4] * w.y + c[7] * w.z + c[8] * w.w;
    let soft = (c[3] + c[4] + c[7] + c[8]) * 0.25;
    return vec4f(clamp(mix(mix(out, plain, 0.8), out + (out - soft) * 0.22, one), vec3f(0.0), vec3f(1.0)), 1.0);
}

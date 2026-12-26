// The ground: up to sixteen materials that grow over each other, water, and the edge where it ends.

struct Shape { @location(0) albedo: vec4f, @location(1) slope: vec4f, @location(2) place: vec4f, @builtin(frag_depth) depth: f32 }
/// At one pixel, what is higher is nearer.
fn deep(z: f32) -> f32 { return clamp(0.5 - z / 96.0, 0.0, 1.0); }

fn cell(p: vec2i) -> i32 {
    // The rim repeats outward.
    return i32(textureLoad(cells, clamp(p, vec2i(0), vec2i(textureDimensions(cells)) - 1), 0).r * 255.0 + 0.5);
}
fn kind(id: i32) -> f32 { return stuffs.list[id].how.w; }
fn ragged(id: i32) -> f32 { return stuffs.list[id].how.z; }

/// The materials that meet at a place, each once, and how much of each there is.
struct Meet { id: vec4i, w: vec4f }
fn meet(p: vec2f) -> Meet {
    var c = floor(p - 0.5);
    var i = vec4i(cell(vec2i(c)), cell(vec2i(c) + vec2i(1, 0)), cell(vec2i(c) + vec2i(0, 1)), cell(vec2i(c) + vec2i(1, 1)));
    if (all(i == i.xxxx)) { return Meet(i, vec4f(1.0, 0.0, 0.0, 0.0)); }
    let rag = min(min(ragged(i.x), ragged(i.y)), min(ragged(i.z), ragged(i.w)));
    let q = p - 0.5 + ((cloud(p * 1.1).xy - 0.5) * 0.62 + (cloud(p.yx * 4.7 + 3.1).xy - 0.5) * 0.3) * rag;
    c = floor(q);
    let f = q - c;
    i = vec4i(cell(vec2i(c)), cell(vec2i(c) + vec2i(1, 0)), cell(vec2i(c) + vec2i(0, 1)), cell(vec2i(c) + vec2i(1, 1)));
    var w = vec4f((1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y);
    if (i.y == i.x) { w.x += w.y; w.y = 0.0; }
    if (i.z == i.x) { w.x += w.z; w.z = 0.0; } else if (i.z == i.y) { w.y += w.z; w.z = 0.0; }
    if (i.w == i.x) { w.x += w.w; w.w = 0.0; } else if (i.w == i.y) { w.y += w.w; w.w = 0.0; } else if (i.w == i.z) { w.z += w.w; w.w = 0.0; }
    return Meet(i, w);
}
fn most(m: Meet) -> i32 {
    var k = 0;
    if (m.w.y > m.w.x) { k = 1; }
    if (m.w.z > m.w[k]) { k = 2; }
    if (m.w.w > m.w[k]) { k = 3; }
    return k;
}

struct Soil { tone: vec3f, high: f32, slope: vec2f, gloss: f32, glow: f32 }
fn turned2(v: vec2f, cs: vec2f) -> vec2f { return vec2f(v.x * cs.x - v.y * cs.y, v.x * cs.y + v.y * cs.x); }
fn scan(id: i32, p: vec2f, cs: vec2f, shift: f32) -> Soil {
    let span = stuffs.list[id].how.x;
    let near = 0.8 / (g.scale * span);
    let q = turned2(p, cs) / span + shift;
    let dx = turned2(vec2f(1.0, -1.0) / 160.0, cs) * near;
    let dy = turned2(vec2f(1.0, 1.0) / 80.0, cs) * near;
    let c = textureSampleGrad(soils, again, q, id, dx, dy);
    let r = textureSampleGrad(reliefs, again, q, id, dx, dy);
    return Soil(to_linear(c.rgb), r.z, turned2(r.xy * 2.0 - 1.0, vec2f(cs.x, -cs.y)), r.w, c.a);
}
fn between(a: Soil, b: Soil, t: f32) -> Soil { return Soil(mix(a.tone, b.tone, t), mix(a.high, b.high, t), mix(a.slope, b.slope, t), mix(a.gloss, b.gloss, t), mix(a.glow, b.glow, t)); }
fn soil(id: i32, p: vec2f) -> Soil {
    let s = stuffs.list[id];
    if (s.mean.w < 0.5) { let n = cloud(p * 2.0); return Soil(s.mean.rgb * (0.7 + 0.6 * n.x) * (0.85 + 0.3 * n.z), n.y, (n.xy - 0.5) * 0.25, 0.1, 0.0); }
    var out: Soil;
    if (s.how.y > 0.5) {
        // Two turns of the same picture take turns, so that neither is seen to repeat.
        let m = smoothstep(0.46, 0.54, cloud(p * 0.62 + 7.7).x);
        if (m <= 0.0) { out = scan(id, p, vec2f(1.0, 0.0), 0.0); }
        else if (m >= 1.0) { out = scan(id, p, vec2f(-0.737, 0.676), 0.37); }
        else {
            let a = scan(id, p, vec2f(1.0, 0.0), 0.0);
            let b = scan(id, p, vec2f(-0.737, 0.676), 0.37);
            out = between(a, b, smoothstep(-0.18, 0.18, (m - 0.5) * 1.4 + b.high - a.high));
        }
    } else { out = scan(id, p, vec2f(1.0, 0.0), 0.0); }
    let wide = cloud(p * 0.31 + 2.0);
    let old = cloud(p * 1.7 + 9.0);
    out.tone *= s.tint.rgb * (0.72 + 0.4 * wide.x + 0.2 * old.x) * mix(vec3f(1.03, 1.0, 0.95), vec3f(0.95, 1.0, 1.05), wide.y);
    if (out.glow > 0.01) {
        let beat = cloud(p * 0.7 + g.time * s.glow.w).x * 0.6 + 0.4 * sin(g.time * s.glow.w * 9.0 + wide.x * 20.0);
        out.glow *= 0.62 + 0.55 * beat;
        // Glass is milky and weak, embers and lava are not.
        let icy = step(s.glow.r * 2.0, s.glow.g);
        out.glow *= 1.0 - 0.7 * icy;
        let hue = mix(s.glow.rgb, vec3f(0.48, 1.0, 0.79) * s.glow.g, 0.7 * icy);
        out.tone = mix(out.tone, hue * (0.4 + 0.6 * out.glow) + out.glow * out.glow * 0.2, clamp(out.glow * 1.6, 0.0, 1.0));
    }
    return out;
}

/// Rings where drops fall.
fn rings(p: vec2f, much: f32) -> vec2f {
    var sum = vec2f(0.0);
    for (var k = 0; k < 2; k++) {
        let q = p * (2.6 + f32(k) * 1.1) + f32(k) * 5.3;
        let i = floor(q);
        let t = g.time * 1.3 + hash(vec2i(i), 3u + u32(k)) * 7.0;
        let n = floor(t);
        let age = t - n;
        if (hash(vec2i(i) + vec2i(i32(n) * 31, i32(n) * 17), 5u) > much) { continue; }
        let mid = 0.3 + 0.4 * vec2f(hash(vec2i(i), u32(n) % 977u + 11u), hash(vec2i(i), u32(n) % 991u + 1200u));
        let v = q - i - mid;
        let d = length(v);
        let ring = sin((d - age * 0.42) * 46.0) * smoothstep(0.09, 0.0, abs(d - age * 0.42)) * (1.0 - age) * (1.0 - age);
        sum += v / max(d, 0.01) * ring;
    }
    return sum;
}
fn waves(p: vec2f, force: f32) -> vec2f {
    let blow = g.wind * g.time;
    return ((wave(p * 1.9 - blow * 0.55).xy - 0.5) + (wave(p.yx * 3.7 - blow.yx * 0.9 + 4.0).yx - 0.5) * 0.6) * force;
}

/// The ground at a pixel. Where nothing on it moves, the fourth value of `place` is 0.
fn ground(at: vec4f) -> Shape {
    var p = world(at.xy, 0.0).xy;
    let m = meet(p);
    let k = most(m);
    let id = m.id[k];
    let what = kind(id);
    if (what < 0.5) {
        var s = soil(id, p);
        var top = m.w[k];
        var pools = stuffs.list[id].tint.w;
        var damp = 0.0;
        for (var j = 0; j < 4; j++) {
            if (j == k || m.w[j] < 0.03) { continue; }
            let what_ = kind(m.id[j]);
            // Loose ground is soaked beside water.
            if (what_ > 0.5) { if (what_ < 1.5) { damp = max(damp, smoothstep(0.02, 0.45, m.w[j]) * (0.4 + 0.6 * stuffs.list[id].how.y)); } continue; }
            let o = soil(m.id[j], p);
            // Clumps of one loose ground reach far into another.
            let loose = step(0.5, stuffs.list[id].how.y) + step(0.5, stuffs.list[m.id[j]].how.y);
            let reach_ = select(0.5, 1.15, loose > 1.5);
            // Grains of one lie scattered over the other, thinner with the distance.
            let strewn = (cloud(p * 5.3).y - 0.5) * 0.42 + (cloud(p * 13.0 + 5.0).x - 0.5) * (0.22 + 0.14 * loose);
            let d = m.w[j] - top + (o.high - s.high) * reach_ + strewn;
            let band = 0.13 + 0.07 * loose;
            let t = smoothstep(-band, band, d);
            s = between(s, o, t);
            s.tone *= 1.0 - (0.22 - 0.09 * loose) * exp(-abs(d) * 14.0);
            pools = mix(pools, stuffs.list[m.id[j]].tint.w, t);
            top = mix(top, m.w[j], t);
        }
        // Water gathers in the hollows. Around it the ground is dark and shines a little.
        let w = g.wet * mix(0.35, 1.0, pools);
        let bent = p * 0.36 + (cloud(p * 0.35).xy - 0.5) * 0.35;
        let basin = cloud(bent).w;
        let deep_ = basin - 1.0 + 0.17 * g.wet * pools - (s.high - 0.5) * 0.016 + (cloud(p * 2.3).x - 0.5) * 0.012;
        let pool = smoothstep(0.0, 0.022, deep_) * step(0.02, g.wet * pools);
        damp = max(damp, smoothstep(-0.13, 0.0, deep_) * smoothstep(0.0, 0.3, w));
        s.tone *= (1.0 - 0.5 * w) * (1.0 - 0.5 * damp);
        s.gloss = max(s.gloss, mix(0.45 * w, 0.72, damp) * (1.0 - s.high * 0.3) * step(0.02, w + damp));
        s.slope = mix(s.slope * (1.0 - 0.45 * damp), waves(p, select(0.008, 0.03, g.inside < 0.5 || g.air.z > 0.0)), pool);
        // The last fifth of gloss is how deep the puddle is.
        s.gloss = mix(s.gloss, 0.8 + 0.2 * smoothstep(0.0, 0.10, deep_), pool);
        s.tone = mix(s.tone, s.tone * 0.4, pool);
        if (g.air.z > 0.0 && pool > 0.0 && !roofed(p)) { s.slope += rings(p, g.air.z) * 0.35 * pool; }
        // The far shore mirrors the sky, the rest what is dark overhead.
        var sky = 0.0;
        if (pool > 0.0) { sky = pool * (0.02 + smoothstep(0.0, 0.05, cloud(bent + 0.13).w - basin)); }
        // Snow and ash settle on what is flat.
        let falls = max(g.air.w, g.more.z);
        if (falls > 0.0) {
            // It lies in drifts of some metres, thin at their ends, and longest in what is deep.
            let white = falls * 0.55 * smoothstep(0.3, 0.95, cloud(p * 0.21 + 5.0).x * 0.8 + cloud(p * 1.4 + 5.0).x * 0.35 + (0.5 - s.high) * 0.5);
            s.tone = mix(s.tone, select(vec3f(0.145, 0.115, 0.092), vec3f(0.5, 0.54, 0.6), g.more.z > g.air.w), white * (1.0 - pool));
        }
        return Shape(vec4f(sqrt(s.tone), 1.0), vec4f(clamp(s.slope, vec2f(-0.95), vec2f(0.95)) * 0.5 + 0.5, s.gloss, 1.0), vec4f(0.0, s.glow * s.glow, -sky, step(0.0001, pool + max(s.glow - 0.01, 0.0))), deep(0.0));
    }

    // Below the edge: the side of what the ground is made of.
    let water = what < 1.5;
    var shore_ = -1;
    if (water) { for (var j = 0; j < 4; j++) { if (m.w[j] > 0.004 && kind(m.id[j]) < 0.5 && stuffs.list[m.id[j]].how.y > 0.5) { shore_ = m.id[j]; } } }
    let down = select(1.5, 0.22, water);
    let steps = select(10, 3, water);
    let bottom = world(at.xy, -down).xy;
    if (shore_ < 0 && (kind(cell(vec2i(floor(bottom)))) < 0.5 || kind(cell(vec2i(floor(bottom + vec2f(0.75, -0.75))))) < 0.5 || kind(cell(vec2i(floor(bottom + vec2f(-0.75, 0.75))))) < 0.5 || (any(m.w > vec4f(0.001)) && any(m.w < vec4f(0.999)) && m.w[k] < 0.999))) {
        for (var j = 1; j <= steps; j++) {
            var z = -down * (f32(j) - 0.5 * spread(at.xy) * f32(water)) / f32(steps);
            var q = world(at.xy, z).xy;
            var n = meet(q);
            var e = n.id[most(n)];
            if (kind(e) < 0.5) {
                // Between this step and the one before lies the rim.
                var over = min(z + down / f32(steps), 0.0);
                for (var i = 0; i < 4; i++) {
                    let half_ = (z + over) * 0.5;
                    let q_ = world(at.xy, half_).xy;
                    let n_ = meet(q_);
                    let e_ = n_.id[most(n_)];
                    if (kind(e_) < 0.5) { z = half_; q = q_; n = n_; e = e_; } else { over = half_; }
                }
                let o = meet(q + vec2f(0.22, 0.0));
                let along = select(vec2f(0.0, 1.0), vec2f(1.0, 0.0), kind(o.id[most(o)]) > 0.5);
                let run = select(q.x, q.y, along.x > 0.5);
                let grain = cloud(vec2f(run * 3.0, z * 2.0)).x * 0.5 + cloud(vec2f(run * 7.0, z * 0.7)).x * 0.5;
                let band = smoothstep(0.02, 0.05, abs(z + 0.32)) * 0.4 + 0.6;
                let tone = mix(stuffs.list[e].mean.rgb, vec3f(0.12, 0.115, 0.11), 0.6) * (0.35 + 0.7 * grain) * band * (1.0 + 0.35 * z);
                return Shape(vec4f(sqrt(tone), 1.0), vec4f(along * 0.45 + 0.5, 0.2 + 0.4 * g.wet, 1.0), vec4f(z, 0.0, 0.0, 1.0), deep(z));
            }
        }
    }
    if (!water) { return Shape(vec4f(0.0, 0.0, 0.0, 1.0), vec4f(0.5, 0.5, 0.0, 1.0), vec4f(-14.0, 0.0, 0.0, 1.0), deep(-14.0)); }

    p = world(at.xy, -0.22).xy;
    let s = stuffs.list[id];
    let edge = (cloud(p * 1.6 + 2.0).x - 0.5) * 0.34 + (cloud(p * 5.1).y - 0.5) * 0.14;
    let shore = select(1.0, clamp((m.w[k] - 0.5) * 2.0 + edge, 0.0, 1.0), shore_ >= 0);
    let slope_ = waves(p, 0.24) + rings(p, g.air.z) * 0.35;
    let bed = cloud(p * 0.9 + slope_ * 0.8);
    // How much of the bed still shows: all of it at the rim, none where it is deep.
    let murk = exp(-(s.tint.w * 2.4 * (0.7 + bed.x * 0.8)) * smoothstep(0.02, 1.0, shore));
    var low = vec3f(0.075, 0.07, 0.05) * (0.35 + bed.y);
    if (shore_ >= 0) { low = soil(shore_, p).tone * 0.42; }
    let drift = wave(p * 1.7 - g.wind * g.time * 0.25);
    let line = exp(-pow((shore - 0.13 - 0.06 * drift.z) * 16.0, 2.0)) * smoothstep(0.35, 0.75, cloud(p * 2.7 + 8.0).x);
    let scum = smoothstep(0.8, 0.97, wave(p * 0.55 + g.wind * g.time * 0.02).z) * smoothstep(0.35, 0.65, cloud(p * 3.3).y);
    let foam = line * 0.55 + scum * 0.16;
    let tone = mix(s.tint.rgb * (0.6 + 0.8 * cloud(p * 0.3).x), low, murk) + foam * vec3f(0.2, 0.2, 0.17);
    let wet_ = smoothstep(0.02, 0.12, shore);
    return Shape(vec4f(sqrt(tone), 1.0), vec4f(clamp(slope_ * mix(0.5, 1.0, wet_), vec2f(-0.95), vec2f(0.95)) * 0.5 + 0.5, mix(0.74, 1.0 - foam * 0.6, wet_), 1.0), vec4f(-0.2 * wet_, 0.0, 0.0, 1.0), deep(-0.2 * wet_));
}

// Soil that lies still is worked out once and kept in a store that wraps around, as large as the picture.

@fragment fn soil_f(@builtin(position) px: vec4f) -> Two {
    let at = px.xy - g.store.xy;
    let s = ground(vec4f(at + select(vec2f(0.0), g.size, at < vec2f(0.0)), 0.0, 1.0));
    return Two(s.albedo, vec4f(s.slope.xyz, 1.0 - s.place.w));
}
@fragment fn ground_f(@builtin(position) at: vec4f) -> Shape {
    let px = vec2i(at.xy + g.store.xy) % vec2i(g.size);
    let s = textureLoad(soil_slope, px, 0);
    if (s.a > 0.5) { return Shape(vec4f(textureLoad(soil_tone, px, 0).rgb, 1.0), vec4f(s.xyz, 1.0), vec4f(0.0, 0.0, 0.0, 1.0), deep(0.0)); }
    var now = ground(at);
    now.place.w = 1.0;
    return now;
}

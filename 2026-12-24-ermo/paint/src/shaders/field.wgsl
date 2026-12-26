// What stops and gives light, seen from straight above.

struct Matter { @builtin(position) at: vec4f, @location(0) local: vec2f, @location(1) @interpolate(flat) glow: vec4f, @location(2) @interpolate(flat) skin: vec4f, @location(3) @interpolate(flat) high: f32 }
fn turned(v: vec2f, cs: vec2f) -> vec2f { return vec2f(v.x * cs.x - v.y * cs.y, v.x * cs.y + v.y * cs.x); }
@vertex fn matter_v(@builtin(vertex_index) i: u32, @location(0) spot: vec4f, @location(1) glow: vec4f, @location(2) skin_: vec4f, @location(3) turn_: vec4f) -> Matter {
    let local = corner(i) * 2.0 - 1.0;
    // Thin walls keep at least a texel and a half, so that light does not slip through.
    let t = (spot.xy + turned(local * max(spot.zw, vec2f(g.grain * 0.75)), turn_.xy) - g.field) / (SIDE * g.grain);
    // From 2.5 it only throws the shadow of the sun.
    return Matter(select(vec4f(t.x * 2.0 - 1.0, 1.0 - t.y * 2.0, 0.0, 1.0), vec4f(2.0, 2.0, 0.0, 1.0), turn_.z > 2.5), local, glow, skin_, turn_.w);
}
@fragment fn matter_f(v: Matter) -> Two {
    if (v.glow.a > 0.5 && dot(v.local, v.local) > 1.0) { discard; }
    // Walls pass on what the lamps next to them give.
    let p = vec3f(g.field + v.at.xy * g.grain, 0.8);
    var got = vec3f(0.0);
    for (var i = 0; i < i32(g.lift.w); i++) { got += reach(lamps.list[i], p) * lamps.list[i].tint.rgb; }
    return Two(vec4f(v.glow.rgb + v.skin.rgb * got * 0.4, 1.0 + v.high), v.skin);
}

// Distance from everywhere to the nearest matter, by jumps that halve.

@fragment fn seed_f(@builtin(position) at: vec4f) -> @location(0) vec4f {
    return select(vec4f(-1.0), vec4f(at.xy, 0.0, 1.0), textureLoad(matter, vec2i(at.xy), 0).a > 0.5);
}
@fragment fn jump_f(@builtin(position) at: vec4f) -> @location(0) vec4f {
    var best = vec4f(-1.0);
    var least = 1e9;
    for (var j = -1; j <= 1; j++) {
        for (var i = -1; i <= 1; i++) {
            let p = vec2i(at.xy) + vec2i(i, j) * i32(turn.a.x);
            if (any(p < vec2i(0)) || any(p >= vec2i(i32(SIDE)))) { continue; }
            let s = textureLoad(seeds, p, 0);
            if (s.x < 0.0) { continue; }
            let d = distance(s.xy, at.xy);
            if (d < least) { least = d; best = s; }
        }
    }
    return best;
}
/// Distance in texels, the height of what is there, and the height that throws its shadow.
@fragment fn far_f(@builtin(position) at: vec4f) -> @location(0) vec4f {
    let s = textureLoad(seeds, vec2i(at.xy), 0);
    if (s.x < 0.0) { return vec4f(1000.0, 0.0, 0.0, 1.0); }
    return vec4f(distance(s.xy, at.xy), textureLoad(skin, vec2i(s.xy), 0).a, textureLoad(matter, vec2i(s.xy), 0).a - 1.0, 1.0);
}

// Light that crosses the land. Each cascade has half the points, four times the directions and
// four times the reach of the one below, and takes from the one above what comes from farther away.

@fragment fn cascade_f(@builtin(position) at: vec4f) -> @location(0) vec4f {
    let level = turn.a.x;
    let wide = exp2(level);
    let points = SIDE / SPACE / wide;
    let across = 2.0 * wide;
    let px = floor(at.xy);
    let probe = px % points;
    let cell = floor(px / points);
    let index = cell.y * across + cell.x;
    let rays = across * across;
    let angle = (index + 0.5) / rays * TAU;
    let way = vec2f(cos(angle), sin(angle));
    let origin = (probe + 0.5) * SPACE * wide;
    let from_ = 1.5 * SPACE * (exp2(level * 2.0) - 1.0) / 3.0;
    let to_ = 1.5 * SPACE * (exp2(level * 2.0 + 2.0) - 1.0) / 3.0;
    let thin = 0.16 * g.grain;

    var t = from_;
    for (var k = 0; k < 28; k++) {
        let p = origin + way * t;
        if (t >= to_ || any(p < vec2f(0.0)) || any(p >= vec2f(SIDE))) { break; }
        let gap = textureLoad(far, vec2i(p), 0).r;
        if (gap < 0.7) {
            let own = textureLoad(matter, vec2i(p), 0).rgb;
            // Surfaces give back part of the light that reached them a moment ago.
            let back = textureLoad(skin, vec2i(p), 0).rgb * flow(((p - way * 2.5) * g.grain + g.field - g.old_field) / g.old_grain);
            return vec4f((own + back) * exp(-thin * (t - from_)), 1.0);
        }
        t += max(gap - 0.6, 0.75);
    }
    if (turn.a.y > 0.5) { return vec4f(0.0, 0.0, 0.0, 1.0); }

    let up = points / 2.0;
    let more = across * 2.0;
    let q = clamp((probe + 0.5) / 2.0, vec2f(0.5), vec2f(up - 0.5));
    var sum = vec3f(0.0);
    for (var k = 0; k < 4; k++) {
        let j = index * 4.0 + f32(k);
        let c = vec2f(j % more, floor(j / more));
        sum += textureSampleLevel(above, smooth_, (c * up + q) / (2.0 * SIDE / SPACE), 0.0).rgb;
    }
    return vec4f(sum * 0.25 * exp(-thin * (to_ - from_)), 1.0);
}

// Seen from the key light: for each spot of the ground, the height of the highest thing whose shadow falls there.

struct Cast { @builtin(position) at: vec4f, @location(0) z: f32 }
fn fall(p: vec3f) -> vec4f {
    let t = (p.xy + g.slant * p.z - g.field) / (SIDE * g.grain);
    return vec4f(t.x * 2.0 - 1.0, 1.0 - t.y * 2.0, 0.0, 1.0);
}
@vertex fn box_v(@builtin(vertex_index) i: u32, @location(0) spot: vec4f, @location(1) glow: vec4f, @location(2) skin_: vec4f, @location(3) turn_: vec4f) -> Cast {
    // Four sides and a lid, as fifteen pairs of triangles.
    let face = i / 6u;
    let q = array<vec2f, 6>(vec2f(0.0, 0.0), vec2f(1.0, 0.0), vec2f(0.0, 1.0), vec2f(0.0, 1.0), vec2f(1.0, 0.0), vec2f(1.0, 1.0))[i % 6u];
    var c = vec3f(q, 1.0);
    switch face {
        case 0u: { c = vec3f(q.x, 0.0, q.y); }
        case 1u: { c = vec3f(q.x, 1.0, q.y); }
        case 2u: { c = vec3f(0.0, q.x, q.y); }
        case 3u: { c = vec3f(1.0, q.x, q.y); }
        default: {}
    }
    // What is low and wide is a heap more often than a box.
    let only = turn_.z > 2.5;
    let heap = min(spot.z, spot.w) > 0.3 && skin_.a < 1.4 && !only;
    let round_ = select(1.0, 0.8, glow.a > 0.5) * select(1.0, 0.9 - 0.35 * c.z, heap);
    let p = vec3f(spot.xy + turned((c.xy * 2.0 - 1.0) * spot.zw * round_, turn_.xy), mix(select(0.0, glow.x, only), turn_.w, c.z));
    return Cast(select(fall(p), vec4f(2.0, 2.0, 0.0, 1.0), turn_.z > 0.5 && !only), p.z);
}
@fragment fn box_f(v: Cast) -> @location(0) vec4f { return vec4f(v.z, 0.0, 0.0, 1.0); }

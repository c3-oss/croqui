#include <metal_stdlib>
using namespace metal;

// The renderer prepends one S_* constant per surface style.

struct Vertex { packed_float3 p; uint n; uint c; packed_float2 uv; uint meta; };
struct Instance { float4 place; float4 tint; float4 extra; };
struct Glow { float4 place; float4 shape; float4 color; };

struct Frame {
    float4x4 view, sunView;
    float4 right, up, fwd;
    float4 sun, sunColor, sky, ground, fog;
    float4 haze;     // start, end, half extents
    float4 size;     // pixels, half extents of the view
    float4 clock;    // seconds, hour, night, garoa
    float4 lit;      // homes, offices, mist, depth range
    float4 look;     // line width, ink, tilt, exposure
    float4 post;     // bloom, fade, frame, caption opacity
    float4 caption;  // origin and size in pixels
    float4 drift;    // rain anchor, noise anchor
    float4 screen;   // output size, tube, bounced light
    float4 lap;      // position in the tour's loop, rain clock, ground point in view
    float4 area;     // corners of the part of the canvas that shows
    float4 past;     // the same in the picture before
    float4 turn;     // which blocks renew their bounced light, or -1 for all
};

/// Settings of a pixel-art style, documented in Cartridge.swift.
struct Guise {
    float4 grade, tint, ink, line, shade, flame, ruin, water, display, pattern;
};

/// Where the layers of a pixel-art picture fall on the screen.
struct Placing { float4 front, back, mix; };

constant bool art [[function_constant(0)]];

struct Solid {
    float4 position [[position]];
    float3 world, normal, color;
    float2 uv;
    float aux;
    uint4 meta [[flat]];
};

constexpr sampler smoothClamp(filter::linear, address::clamp_to_edge);
constexpr sampler smoothRepeat(filter::linear, address::repeat, mip_filter::linear);
constexpr sampler pointClamp(filter::nearest, address::clamp_to_edge);
constexpr sampler tiled(mag_filter::nearest, min_filter::linear, mip_filter::nearest, address::repeat);
constexpr sampler sprited(filter::nearest, mip_filter::nearest, address::clamp_to_edge);
constexpr sampler shadowClamp(filter::linear, address::clamp_to_edge, compare_func::less_equal);

static float hash1(float n) { return fract(sin(n * 127.1) * 43758.5453); }
static float hash2(float2 p) { p = fract(p * float2(.1031, .1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
static float hash3(float3 p) { p = fract(p * float3(.1031, .1030, .0973)); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }
static float vnoise(float2 p) {
    float2 i = floor(p), f = fract(p);
    f = f * f * (3 - 2 * f);
    return mix(mix(hash2(i), hash2(i + float2(1, 0)), f.x), mix(hash2(i + float2(0, 1)), hash2(i + float2(1, 1)), f.x), f.y);
}
static float luma(float3 c) { return dot(c, float3(.2126, .7152, .0722)); }
static float3 hue(float t) { return .5 + .5 * cos(float3(0, 2.1, 4.2) + t * 6.2832); }

// MARK: World geometry

static float3 sway(float3 p, int style, float2 uv, float t) {
    if (style == S_flag) { p.xz += float2(.12, .3) * sin(t * 5 - uv.x * 7) * uv.x; p.y += .1 * sin(t * 3.7 - uv.x * 5) * uv.x; }
    if (style == S_jet) p.xz += float2(sin(t * 2.1 + p.x), cos(t * 1.7)) * .012 * uv.y;
    return p;
}

vertex Solid worldVS(uint id [[vertex_id]], const device Vertex *mesh [[buffer(0)]], constant Frame &f [[buffer(1)]]) {
    Vertex v = mesh[id];
    Solid o;
    o.meta = uint4(unpack_unorm4x8_to_float(v.meta) * 255 + .5);
    o.world = sway(v.p, o.meta.x, v.uv, f.clock.x);
    o.normal = unpack_snorm4x8_to_float(v.n).xyz;
    o.color = pow(unpack_unorm4x8_to_float(v.c).rgb, 2.2);
    o.uv = v.uv;
    o.aux = 0;
    o.position = f.view * float4(o.world, 1);
    return o;
}

/// Sprites stand upright across the view and stay as tall on the screen as they are drawn.
static float3 placeProp(float3 p, Instance i, int style, float t, float3 across, float lift) {
    p *= i.tint.w;
    if (style == S_sprite) return i.place.xyz + across * p.x + float3(0, p.z + p.y * lift, 0);
    if (style == S_leaf) p.xz += sin(t * 1.3 + i.place.x * .7 + float2(0, 1.7) + p.y) * .025 * p.y;
    float c = cos(i.place.w), s = sin(i.place.w);
    return float3(c * p.x + s * p.z, p.y, -s * p.x + c * p.z) + i.place.xyz;
}

vertex Solid propVS(uint id [[vertex_id]], uint n [[instance_id]], const device Vertex *mesh [[buffer(0)]], constant Frame &f [[buffer(1)]], const device Instance *all [[buffer(2)]]) {
    Vertex v = mesh[id];
    Instance i = all[n];
    Solid o;
    o.meta = uint4(unpack_unorm4x8_to_float(v.meta) * 255 + .5);
    int st = o.meta.x;
    o.world = placeProp(v.p, i, st, f.clock.x, f.right.xyz, 1 / sqrt(1 - f.fwd.y * f.fwd.y));
    float3 m = unpack_snorm4x8_to_float(v.n).xyz;
    float c = cos(i.place.w), s = sin(i.place.w);
    o.normal = float3(c * m.x + s * m.z, m.y, -s * m.x + c * m.z);
    o.color = pow(unpack_unorm4x8_to_float(v.c).rgb, 2.2);
    if (st == S_paint || st == S_leaf || st == S_signal || st == S_stripe) o.color *= pow(i.tint.rgb, 2.2);
    o.uv = v.uv;
    o.aux = i.extra.x;
    if (st == S_sprite) {
        // Frame of the walk, and the front, the back or a mirror image for the way it faces.
        float3 ahead(c, 0, -s);
        int columns = (o.meta.z >> 4) & 7, frame = i.extra.z > 0 || o.meta.z > 127 ? int(f.clock.x * 5 + i.extra.y + i.place.x) % int(o.meta.z & 15) : 0;
        bool away = o.meta.w > 1 && dot(ahead, f.fwd.xyz) > .05;
        float x = dot(ahead, f.right.xyz) < -.05 ? 1 - v.uv.x : v.uv.x;
        o.uv = float2((mix(.01, .99, x) + frame) / columns, (1 - mix(.01, .99, v.uv.y) + away) * .5);
        o.color = pow(i.tint.rgb, 2.2);
    }
    o.position = f.view * float4(o.world, 1);
    return o;
}

vertex float4 worldShadowVS(uint id [[vertex_id]], const device Vertex *mesh [[buffer(0)]], constant Frame &f [[buffer(1)]]) {
    Vertex v = mesh[id];
    if ((v.meta & 255) == S_paper) return float4(0, 0, -1, 1);
    return f.sunView * float4(sway(v.p, v.meta & 255, v.uv, f.clock.x), 1);
}

vertex float4 propShadowVS(uint id [[vertex_id]], uint n [[instance_id]], const device Vertex *mesh [[buffer(0)]], constant Frame &f [[buffer(1)]], const device Instance *all [[buffer(2)]]) {
    Vertex v = mesh[id];
    int st = v.meta & 255;
    if (st == S_sprite) v.p *= float3(.45, .6, 1);
    return f.sunView * float4(placeProp(v.p, all[n], st, f.clock.x, normalize(cross(float3(0, 1, 0), f.sun.xyz)), 1), 1);
}

// MARK: Surfaces

/// Antialiased rectangle: mask, x and y coverage, area.
static float4 cut(float2 f, float2 lo, float2 hi, float2 w) {
    float2 a = smoothstep(lo - w, lo + w, f) * (1 - smoothstep(hi - w, hi + w, f));
    return float4(a.x * a.y, a, (hi.x - lo.x) * (hi.y - lo.y));
}
static float segment(float2 p, float2 a, float2 b) { float2 d = b - a; return length(p - a - d * saturate(dot(p - a, d) / dot(d, d))); }

static float digit(float2 p, int n) {
    const int bits[10] = {119, 36, 93, 109, 46, 107, 123, 37, 127, 111};
    const float2 q[6] = {float2(.2, .9), float2(.8, .9), float2(.2, .5), float2(.8, .5), float2(.2, .1), float2(.8, .1)};
    const int2 s[7] = {int2(0, 1), int2(0, 2), int2(1, 3), int2(2, 3), int2(2, 4), int2(3, 5), int2(4, 5)};
    float d = 9;
    for (int i = 0; i < 7; i++) if ((bits[n] >> i) & 1) d = min(d, segment(p, q[s[i].x], q[s[i].y]));
    return 1 - smoothstep(.07, .11, d);
}

static float shadowAt(float3 p, float3 n, constant Frame &f, depth2d<float> map) {
    float4 s = f.sunView * float4(p + n * f.sun.w * 2.2, 1);
    float2 uv = s.xy * float2(.5, -.5) + .5;
    if (any(uv < 0) || any(uv > 1) || s.z < 0 || s.z > 1) return 1;
    float2 t = 1 / float2(map.get_width(), map.get_height());
    float a = 0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) a += map.sample_compare(shadowClamp, uv + float2(x, y) * t * 1.1, s.z - .0005);
    return a / 9;
}

static float3 glassAt(float3 n, float r, float sh, constant Frame &f) {
    float3 m = normalize(n + (float3(hash1(r * 7), hash1(r * 13), hash1(r * 23)) - .5) * .2);
    float3 R = reflect(f.fwd.xyz, m);
    R.y = abs(R.y);
    float3 sky = mix(f.fog.rgb * .6, f.sky.rgb, saturate(R.y * 1.4 - .1)) * float3(.82, .96, 1.12);
    float glint = pow(max(dot(R, f.sun.xyz), 0.), 420) * 1.6;
    return float3(.006, .010, .015) + sky * (.1 + .16 * r) + f.sunColor.rgb * glint * sh;
}

static float3 muralAt(float2 q, float seed) {
    float k = floor(hash1(seed) * 4);
    float3 a = hue(hash1(seed + 1)), b = hue(hash1(seed + 2) + .1), c = hue(hash1(seed + 4) + .2), m;
    if (k < 1) {
        float d = sin(q.x * 5 + sin(q.y * 6 + seed) * 1.6);
        m = mix(a, b, smoothstep(-.05, .05, d));
        m = mix(m, c, smoothstep(.28, .26, length(q - float2(.5, .68))));
        m = mix(m, float3(.02), smoothstep(.06, .03, abs(d)));
    } else if (k < 2) {
        float2 g = q * float2(4, 6), gi = floor(g), gf = fract(g) - .5;
        float h = hash3(float3(gi, seed)), s = h > .66 ? length(gf + .5) : h > .33 ? length(gf - .5) : abs(gf.x + gf.y) + .4;
        m = mix(mix(a, b, step(.5, h)), c, smoothstep(.72, .68, s));
        m = mix(m, float3(.93, .9, .82), smoothstep(.36, .32, s));
    } else if (k < 3) {
        float2 e = (q - float2(.5, .6)) * float2(1, 1.25);
        float s = length(e * float2(1, 1.2));
        m = mix(a, b, smoothstep(0., 1., q.y));
        m = mix(m, c * .8 + .2, smoothstep(.36, .34, s));
        for (int i = 0; i < 2; i++) {
            float2 o = e - float2(i == 0 ? -.13 : .13, .06);
            m = mix(m, float3(.95), smoothstep(.1, .09, length(o * float2(1, 1.7))));
            m = mix(m, float3(.03), smoothstep(.05, .04, length(o - float2(.02, 0))));
        }
        m = mix(m, float3(.6, .05, .08), smoothstep(.03, .02, segment(e, float2(-.1, -.14), float2(.1, -.12))));
        m = mix(m, float3(.03), smoothstep(.025, .012, abs(s - .36)));
    } else {
        float s = fract((q.x + q.y * 1.4) * 3 + sin(q.y * 9) * .12);
        float d = length((q - float2(.5, .45)) * float2(1, 1.2));
        m = s < .33 ? a : s < .66 ? b : c;
        m = mix(m, float3(.95, .93, .86), smoothstep(.24, .22, d));
        m = mix(m, float3(.05), smoothstep(.015, .008, abs(d - .2)));
    }
    return pow(saturate(m), 1.5) * .85;
}

/// Texture coordinates of a painted tile: whole windows on façades, map units elsewhere.
static float2 tileAt(int st, float2 uv, float3 N, float3 world, float2 size) {
    if (st == S_sheet || st == S_paper) return uv;
    if (st == S_punched || st == S_arches || st == S_brickhome || st == S_ribbon || st == S_curtain || st == S_balcony || st == S_brise || st == S_fins || st == S_shop || st == S_shutter || st == S_glassroof || st == S_holes) return uv / size;
    if (abs(N.y) > .75) return world.xz / size;
    return float2(dot(world, normalize(float3(N.z, 0, -N.x))), world.y / max(.3, sqrt(1 - N.y * N.y))) / size;
}

struct Surface {
    float4 color [[color(0)]];
    float4 normal [[color(1)]];
    float4 albedo [[color(2), function_constant(art)]];
};

fragment Surface surfaceFS(Solid in [[stage_in]], bool front [[front_facing]], constant Frame &f [[buffer(1)]],
                           depth2d<float> shadows [[texture(0)]], texture2d<float> heights [[texture(1)]],
                           texture2d<float> lamps [[texture(2)]], texture2d<float> noise [[texture(3)]],
                           texture2d_array<float> sheet [[texture(4), function_constant(art)]], texture2d_array<float> shine [[texture(5), function_constant(art)]],
                           constant Guise &guise [[buffer(3), function_constant(art)]], constant float4 *covers [[buffer(4), function_constant(art)]]) {
    float3 N = normalize(in.normal);
    if (!front) N = -N;
    const int st = in.meta.x;
    const float seed = float(in.meta.y) + .37, t = f.clock.x, night = f.clock.z, garoa = f.clock.w;
    const float2 uv = in.uv, w = fwidth(uv) * .7, cell = floor(uv), q = fract(uv), ground = in.world.xz;
    const float far = smoothstep(.3, .75, max(w.x, w.y)), ppu = length(fwidth(in.world));
    const float r = hash3(float3(cell, seed)), r2 = hash3(float3(cell.yx, seed + 3));
    float3 base = in.color, glow = 0, n = N, warm = mix(float3(1, .56, .22), float3(1, .82, .58), r2);
    float pane = 0, paneAverage = 0, lit = f.lit.x, mirror = 0;
    bool office = false;
    if (r2 > .86) warm = float3(.72, .86, 1);
    const float sh = dot(N, f.sun.xyz) > 0 ? shadowAt(in.world, N, f, shadows) : 1;

    if (st == S_punched || st == S_arches || st == S_brickhome) {
        float2 lo(.24, .28), hi(.76, .8);
        if (st == S_arches) { lo = float2(.27, .14); hi = float2(.73, .86); }
        if (st == S_brickhome) {
            float2 b(uv.x * 5 + .5 * fmod(floor(uv.y * 9), 2.), uv.y * 9), bf = fract(b), bw = fwidth(uv) * float2(5, 9);
            float mortar = smoothstep(.04, .04 + bw.x * 2, min(bf.x, 1 - bf.x)) * smoothstep(.07, .07 + bw.y * 2, min(bf.y, 1 - bf.y));
            base *= mix(mix(1.2, .78 + .36 * hash2(floor(b)), mortar), .96, smoothstep(.3, .8, bw.y));
            lo = float2(.3, .3); hi = float2(.66, .72);
            if (r > .72) hi = lo;
        }
        float4 m = cut(q, lo, hi, w);
        if (st == S_arches) {
            if (q.y > .6) m.x = 1 - smoothstep(1 - 4 * w.x, 1 + 4 * w.x, length(float2((q.x - .5) / .23, (q.y - .6) / .26)));
            base *= mix(.86, 1.1, cut(q, float2(.18, .08), float2(.82, .94), w).x);
        }
        pane = m.x; paneAverage = m.w;
        base = mix(base, base * 1.18, cut(q, float2(lo.x - .05, lo.y - .09), float2(hi.x + .05, lo.y), w).x * (1 - far));
        base *= 1 - .1 * cut(q, float2(0, .94), float2(1, 1), w).z * (1 - far);
    } else if (st == S_ribbon) {
        float mullion = 1 - .7 * (1 - smoothstep(.05, .05 + w.x * 2, min(q.x, 1 - q.x))) * (1 - far);
        pane = cut(float2(.5, q.y), float2(-1, .3), float2(2, .82), w).x * mullion;
        paneAverage = .5; office = true;
    } else if (st == S_curtain) {
        pane = smoothstep(.04, .04 + w.x * 2, min(q.x, 1 - q.x)) * smoothstep(.07, .07 + w.y * 2, q.y);
        paneAverage = .86; office = true;
    } else if (st == S_balcony) {
        float rail = 1 - smoothstep(.34 - w.y, .34 + w.y, q.y), slot = cut(q, float2(.05, .34), float2(.95, .92), w).x;
        pane = slot * cut(q, float2(.14, .3), float2(.86, .86), w).x; paneAverage = .42;
        base = mix(base, base * .42, slot * (1 - far) + .3 * far);
        base = mix(base, mix(base * 1.12, float3(.45, .55, .56), step(.5, hash1(seed))), rail * (1 - far) * .8);
    } else if (st == S_brise) {
        float a = fract(uv.y * 3), aw = w.y * 3;
        float fin = smoothstep(.5 - aw, .5 + aw, a) * (1 - smoothstep(1 - aw, 1., a));
        fin = mix(fin, .5, smoothstep(.35, .9, aw));
        pane = (1 - fin) * (1 - cut(q, float2(-1, .86), float2(2, 1.1), w).x); paneAverage = .45;
        base *= .72 + .34 * fin;
    } else if (st == S_fins) {
        float aw = w.x * 2, fin = mix(smoothstep(.45 - aw, .45 + aw, fract(uv.x * 2)), .5, smoothstep(.35, .9, aw));
        pane = (1 - fin) * cut(q, float2(-1, .12), float2(2, .94), w).x; paneAverage = .45; office = true;
        base *= .62 + .42 * fin;
    } else if (st == S_brick) {
        float2 b(uv.x * 4 + .5 * fmod(floor(uv.y * 8), 2.), uv.y * 8), bw = fwidth(uv) * float2(4, 8), bf = fract(b);
        float mortar = smoothstep(.04, .04 + bw.x * 2, min(bf.x, 1 - bf.x)) * smoothstep(.07, .07 + bw.y * 2, min(bf.y, 1 - bf.y));
        base *= mix(mix(1.25, .8 + .35 * hash2(floor(b) + seed), mortar), .98, smoothstep(.3, .8, bw.y));
    } else if (st == S_holes) {
        base *= .93 + .12 * step(.5, fract(uv.y * 2.5)) * (1 - far);
        float2 e = q - .5 - (float2(r, r2) - .5) * .34;
        float a = atan2(e.y, e.x), size = .2 + .05 * sin(a * 3 + r * 9) + .035 * sin(a * 5 + r2 * 9);
        pane = (1 - smoothstep(size - w.x, size + w.x, length(e))) * step(.2, r); paneAverage = .12; lit = .75;
        if (pane > .3) { float2 g = fract(e * 9); warm = mix(float3(1, .14, .05), warm, step(.18, min(g.x, g.y))); }
    } else if (st == S_porthole) {
        float d = length(q - .5);
        pane = 1 - smoothstep(.3 - w.x, .3 + w.x, d); paneAverage = .28; lit = .55;
        base *= 1 + .25 * (smoothstep(.36, .4, d) - 1) * (1 - far) + .06 * (r - .5);
    } else if (st == S_stained) {
        float2 e = q * 2 - 1;
        float d = length(e), a = atan2(e.y, e.x);
        float petal = smoothstep(.1, .16, abs(sin(a * 6)) * d) * smoothstep(.05, .1, abs(d - .55)), inside = 1 - smoothstep(.94, 1., d);
        base = mix(base, mix(float3(.05), .5 + .5 * cos(float3(0, 2, 4) + floor(a * 1.9099) * 2.1 + d * 5), petal) * .35, inside);
        glow += base * inside * petal * night * 5;
    } else if (st == S_shop) {
        pane = cut(q, float2(.08, .04), float2(.92, .7), w).x; paneAverage = .55;
        lit = smoothstep(6., 9., f.clock.y) * (1 - smoothstep(20., 23., f.clock.y)) * .85;
        base = mix(base, hue(r) * .5, cut(q, float2(.04, .74), float2(.96, .92), w).x * .75);
    } else if (st == S_shutter) {
        float slat = mix(.8 + .3 * fract(uv.y * 12), .95, smoothstep(.02, .08, w.y));
        float2 e = q * float2(1, 1.3) + seed;
        float spray = smoothstep(.12, .05, abs(vnoise(e * 5 + r * 9) - .5)) * step(.45, r);
        float3 paint = mix(float3(.38, .4, .42) * slat, hue(r2), spray * .8);
        base = mix(base, paint * .7, cut(q, float2(.08, 0), float2(.92, .74), w).x);
    } else if (st == S_mural) {
        base = muralAt(uv, seed);
    } else if (st == S_tile) {
        float a = fract(uv.x * 3.2), k = smoothstep(.15, .5, fwidth(uv.x * 3.2));
        base *= mix((.72 + .4 * sin(a * 3.1416)) * (.86 + .2 * fract(uv.y * 2.6)), .95, k) * (.88 + .24 * vnoise(ground * 1.7));
    } else if (st == S_shed) {
        base *= mix(.82 + .28 * step(.5, fract(uv.x * 2.4)), .96, smoothstep(.2, .6, fwidth(uv.x * 2.4))) * (.85 + .25 * vnoise(ground * .6 + seed));
    } else if (st == S_glassroof) {
        float g = smoothstep(.06, .06 + fwidth(uv.x) * 1.5, min(q.x, 1 - q.x)), k = mix(g, .85, smoothstep(.3, .9, fwidth(uv.x)));
        base = mix(base, float3(.08, .12, .14) + f.sky.rgb * .35, k);
        glow += float3(1, .7, .38) * night * .5 * k;
    } else if (st == S_concrete) {
        base *= mix(.92 + .12 * hash1(floor(uv.y * 3) + seed), .97, smoothstep(.1, .5, w.y)) * (.88 + .22 * vnoise(in.world.xy * .8 + in.world.zz * .8));
    } else if (st == S_led) {
        float2 g = uv / float2(in.meta.zw);
        float s = f.lap.x * 90, k = fmod(floor(s / 6), 3.);
        float d = k < 1 ? sin(g.x * 9 + s * 2) + sin(g.y * 13 - s * 3.1) + sin((g.x + g.y) * 8 + s)
            : k < 2 ? sin(length((g - .5) * float2(1, 1.8)) * 26 - s * 7) * 2
                    : (fract(g.y * 3 - s + floor(g.x * 6) * .37) < .3 ? 2. : -1.5);
        float3 a = k < 1 ? float3(1, .12, .3) : k < 2 ? float3(1, .55, .05) : float3(.05, .75, .95);
        float3 b = k < 1 ? float3(.1, .2, 1) : k < 2 ? float3(.8, .02, .3) : float3(.5, .9, .1);
        base *= .75 + .25 * step(.12, min(q.x, q.y));
        glow += mix(b * .25, a, smoothstep(-.6, 1.4, d)) * mix(smoothstep(.45, .3, length(q - .5)), .45, far) * night * 2.4;
    } else if (st == S_clock) {
        float2 e = uv * float2(5.2, 1.5) - float2(.35, .25);
        int hour = int(f.clock.y), minute = int(fract(f.clock.y) * 60);
        float d = 0, x2 = e.x - 2.5;
        if (e.x > 0 && e.x < 2) d = digit(float2(fract(e.x), e.y), e.x < 1 ? hour / 10 : hour % 10);
        if (x2 > 0 && x2 < 2) d = digit(float2(fract(x2), e.y), x2 < 1 ? minute / 10 : minute % 10);
        if (abs(e.x - 2.25) < .08 && (abs(e.y - .3) < .08 || abs(e.y - .7) < .08) && fract(t) < .6) d = 1;
        base = float3(.02);
        glow += float3(1, .14, .05) * d * (1.2 + 2.2 * night);
    } else if (st == S_paulista) {
        float2 g = ground * 1.6, gi = floor(g), gf = fract(g);
        float gw = fwidth(g.x), k = fmod(abs(gi.x + gi.y), 2.);
        float s = k < .5 ? step(gf.x, gf.y) : step(1 - gf.x, gf.y);
        float bar = step(.32, gf.x) * step(gf.x, .68) * step(fmod(abs(gi.x), 2.), .5);
        base = mix(mix(float3(.13), float3(.62, .61, .57), abs(s - bar)), float3(.36), smoothstep(.3, 1.1, gw)) * (.9 + .2 * vnoise(ground * .35));
        mirror = garoa * .5;
    } else if (st == S_paving) {
        float2 g = ground * 1.25, gf = fract(g);
        float gw = fwidth(g.x) + fwidth(g.y), j = smoothstep(.03, .03 + gw, min(gf.x, gf.y));
        base *= mix(mix(.8, 1., j) * (.9 + .16 * hash2(floor(g))), .95, smoothstep(.3, 1., gw)) * (.9 + .2 * vnoise(ground * .35));
        mirror = garoa * .5;
    } else if (st == S_asphalt) {
        base *= .86 + .2 * vnoise(ground * .28) + .1 * vnoise(ground * 3) - step(.8, vnoise(floor(ground * .45) * 3.1)) * .16;
        mirror = garoa * (.45 + .5 * smoothstep(.4, .7, vnoise(ground * .4)));
    } else if (st == S_grass) {
        base *= .74 + .34 * vnoise(ground * .3) + .2 * vnoise(ground * 2.2) * (1 - smoothstep(.1, .6, ppu));
    } else if (st == S_pitch) {
        base *= .88 + .2 * step(.5, fract(ground.x * .28));
    } else if (st == S_water || st == S_pool) {
        float s = t * .5, a = vnoise(ground * .8 + s) + .5 * vnoise(ground * 1.9 - s * 1.3);
        float dx = vnoise(ground * .8 + s + float2(.12, 0)) - vnoise(ground * .8 + s), dz = vnoise(ground * 1.1 - s + float2(0, .12)) - vnoise(ground * 1.1 - s);
        n = normalize(float3(dx * .35, 1, dz * .35));
        base *= .7 + .4 * a;
        float3 R = reflect(f.fwd.xyz, normalize(float3(dx * 1.1, 1, dz * 1.1)));
        glow += mix(f.fog.rgb, f.sky.rgb, .4) * (st == S_water ? .2 : .08) + f.sunColor.rgb * pow(max(dot(R, f.sun.xyz), 0.), 180) * 1.4 * sh;
        if (st == S_pool) glow += in.color * (night * .6 + .12 * smoothstep(.62, .8, a) * f.sunColor.rgb);
        mirror = st == S_water ? .75 : .25;
    } else if (st == S_sand) {
        base *= .84 + .2 * vnoise(ground * .5) + .12 * vnoise(ground * 2.6) * (1 - smoothstep(.1, .6, ppu));
    } else if (st == S_surf) {
        float curl = vnoise(float2(uv.x * .11, 7)) * .7 + vnoise(float2(uv.x * .6, t * .2)) * .12, run = fract(uv.y * 1.6 + t * .06 + curl);
        float crest = smoothstep(.72, .9, run) * (1 - smoothstep(.93, 1., run)) * (1 - smoothstep(.5, .95, uv.y));
        float rim = 1 - smoothstep(.02, .1, abs(uv.y - .1 - .07 * sin(t * .4 + curl * 9)));
        base = mix(base * (.75 + .4 * vnoise(ground * .8 + t * .5)), float3(.86), saturate(crest + rim * .8));
        glow += mix(f.fog.rgb, f.sky.rgb, .4) * .16;
        mirror = .3;
    } else if (st == S_waves) {
        float a = uv.y * 3 + .42 * sin(uv.x * 1.9), k = fract(a), soft = w.y * 3 + w.x * .8;
        base = mix(mix(float3(.035), float3(.66), smoothstep(-soft, soft, min(k, 1 - k) - .25)), float3(.33), smoothstep(.35, .9, soft));
    } else if (st == S_neon) { glow += in.color * (.12 + 2.6 * night);
    } else if (st == S_flood) { glow += in.color * .42 * night; base *= .92 + .1 * vnoise(in.world.xy * 1.3 + in.world.z);
    } else if (st == S_beacon) { glow += float3(1, .02, .01) * (.25 + 7 * pow(.5 + .5 * sin(t * 2.4 + in.world.x), 8)) * (.25 + night);
    } else if (st == S_leaf || st == S_flower) {
        base *= mix(.68 + .6 * hash3(floor(in.world * 5)), .97, smoothstep(.1, .35, ppu)) * (.72 + .28 * N.y);
        if (st == S_leaf) glow += base * f.sunColor.rgb * .12 * sh * max(dot(-N, f.sun.xyz) + .4, 0.);
    } else if (st == S_head) { base = float3(.5); glow += float3(1, .92, .75) * 5 * night;
    } else if (st == S_tail) { base = float3(.3, .01, .01); glow += float3(1, .03, .01) * (night * 2 + in.aux * (.8 + 2.4 * night));
    } else if (st == S_signal) { glow += in.color * 2.4;
    } else if (st == S_lantern) { glow += in.color * (.1 + 2.4 * night);
    } else if (st == S_jet) { base = float3(.8); glow += mix(float3(.25), .5 + .5 * cos(t * .5 + float3(0, 2, 4) + in.world.x * .3), night * .8) * (.3 + night);
    } else if (st == S_stripe) { base = mix(base, float3(.8, .78, .72), mix(step(.5, fract(uv.x * 2)), .5, smoothstep(.2, .6, fwidth(uv.x * 2))));
    } else if (st == S_seats) { base *= mix(.68 + .5 * step(.4, q.y), .95, far) * (.9 + .2 * step(.5, hash2(cell * .5)));
    } else if (st == S_flag) {
        base = fmod(floor(uv.y * 13), 2.) < .5 ? float3(.03) : float3(.85);
        if (uv.x < .36 && uv.y > .54) base = length((uv - float2(.18, .77)) * float2(1.5, 1)) < .13 ? float3(.8) : float3(.6, .02, .03);
    }

    if (art) {
        const bool own = st == S_sheet || st == S_paper;
        const float4 cover = own ? float4(in.meta.y, 1, 1, 1) : covers[st];
        if (st == S_sprite) {
            float4 x = sheet.sample(sprited, uv, in.meta.y);
            if (x.a < .3) discard_fragment();
            base = pow(x.rgb, 2.2) * (x.a > .55 && x.a < .85 ? in.color : float3(1));
            if (x.a < .55) glow += base * (.5 + 2 * night);
        } else if (cover.x >= 0) {
            float2 p = tileAt(st, uv, N, in.world, cover.yz);
            p.y = -p.y;
            float4 light = shine.sample(tiled, p, uint(cover.x), bias(-.5));
            base = pow(sheet.sample(tiled, p, uint(cover.x), bias(-.5)).rgb, 2.2) * (own ? in.color : mix(float3(1), in.color * 1.6, cover.w));
            // Some windows light up at night, and some change during the day.
            float turn = own ? float(in.meta.z) : seed, at = hash3(float3(floor(p), light.b * 91 + turn));
            float whole = smoothstep(.25, .7, max(fwidth(p).x, fwidth(p).y)), chance = f.lit.x * (.7 + .6 * hash1(turn * 3 + 1));
            float on = mix(step(fract(at + floor(f.lap.x * 4 + at * 7) * .37), chance), f.lit.x * .8, whole);
            paneAverage = 0;
            mirror = N.y > .7 ? mirror : 0;
            glow = mix(float3(1, .50, .16), float3(1, .78, .44), at) * on * light.r * night * 1.1 * guise.shade.y + base * light.g * (.5 + 2.6 * night);
        }
        if (guise.ruin.x > 0 && !own && st != S_sprite && in.world.y > 1.5 && st != S_leaf) {
            float3 at = in.world / guise.ruin.y;
            float hole = vnoise(at.xy + at.zz * .7) * .6 + vnoise(at.zy * 1.9 + at.xx) * .4;
            if (hole < guise.ruin.x * smoothstep(1., 9., in.world.y)) discard_fragment();
            if (!front) base *= .3;
        }
        if (st == S_water || st == S_pool) base = mix(base, guise.water.rgb * clamp(luma(base) / max(luma(in.color), .01), .35, 1.9), guise.water.a);
    }
    if (art && guise.pattern.w > 0 && st == S_asphalt) {
        // Engraved streets are ink with a dot of paper on every other line.
        int2 c = int2(floor(in.position.xy) + f.drift.zw);
        base = (c.y & 1) == 0 && ((c.x + (c.y & 2) * 2) & 7) == 0 ? .9 : .01;
        glow = base * night * .6;
    }
    if (art && (st == S_asphalt || st == S_paving || st == S_paulista)) mirror = max(mirror, guise.pattern.z);

    if (paneAverage > 0) {
        if (office) { lit = f.lit.y; warm = mix(warm, float3(.95, .95, .9), .5); }
        float mask = mix(pane, paneAverage, far);
        float3 g = glassAt(N, mix(r, .5, far), sh, f);
        if (st == S_holes) g = warm.g < .3 ? float3(.2, .02, .015) * (f.sky.rgb + f.sunColor.rgb * .2 * sh) : float3(.012);
        float chance = lit * (office ? .4 + .75 * hash1(cell.y + seed) : .75 + .5 * hash1(seed * 3));
        float on = mix(step(hash3(float3(cell, seed + fmod(floor(f.lap.x * 4 + r * 7), 4.))), chance), lit * .8, far);
        if (r2 > .62 && !office && st != S_holes) g = mix(g, float3(.5, .46, .4) * (f.sky.rgb * .5 + f.sunColor.rgb * sh * .16), .42 * (1 - far));
        base *= 1 - mask;
        glow += (g + warm * on * (.55 + .6 * r2) * 1.2 * night) * mask;
    }

    const float y = max(in.world.y, 0.);
    const float2 map = ground / 700 + .5;
    float tall = heights.sample(smoothClamp, map + N.xz * 1.6 / 700).r;
    float open = 1 - .62 * saturate((tall - y) / (.55 * tall + 3));
    float contact = N.y > .5 ? 1 : .78 + .22 * smoothstep(0., 1.2, y);
    float cloud = mix(1., smoothstep(.36, .6, noise.sample(smoothRepeat, ground / 420 + float2(f.lap.x, 0)).r), .5);
    float3 ambient = mix(f.ground.rgb, f.sky.rgb, N.y * .5 + .5) * (1 + .16 * N.x - .1 * N.z) * open * contact;
    float3 lamp = lamps.sample(smoothClamp, map + N.xz * 1.5 / 700).rgb * exp(-y * .3) * night * (N.y > .5 ? 1.3 : .95);
    float3 light = ambient + f.sunColor.rgb * max(dot(n, f.sun.xyz), 0.) * sh * cloud + lamp;
    if (art && guise.shade.x > 0) {
        float l = luma(light), k = guise.shade.x * 1.4;
        light *= max(.5, floor(sqrt(l) * k + .5)) / k / max(sqrt(l), .01);
    }
    if (art && guise.flame.a > 0) {
        // One of sixteen levels per tile, counted from the middle of the view.
        float2 tile = floor(ground / 2) * 2 + 1 - f.lap.zw;
        float wide = f.size.w * 1.15, k = floor((1 - smoothstep(wide * .12, wide, length(tile))) * 15 + .5) / 15;
        k *= .94 + .06 * hash1(floor(t * 5));
        light = light * mix(1., .5 + .5 * k, guise.flame.a) + guise.flame.rgb * k * k * guise.flame.a * (.55 + .45 * N.y) * open * exp(-y * .035);
        glow *= mix(1., .35 + .65 * k, guise.flame.a);
    }
    float3 color = base * light + glow;
    if (N.y > .6 && st != S_water) color *= 1 - .3 * garoa * (st == S_asphalt ? 1.2 : .5);

    float drift = noise.sample(smoothRepeat, ground / 300 + float2(f.lap.x, 0)).r;
    float edge = length(max(abs(ground - float2(0, 5)) - f.haze.zw, 0.)) + (drift - .5) * 36;
    float mist = f.lit.z * (exp(-y * .075) * (.35 + 1.1 * smoothstep(.35, .7, drift)) + .15);
    float rise = smoothstep(5., 26., y) * .5;
    float haze = 1 - (1 - smoothstep(f.haze.x, f.haze.y, edge) * (1 - rise)) * (1 - clamp(mist, 0., .92));
    Surface o;
    o.color = float4(mix(color, f.fog.rgb, haze), 1);
    o.normal = float4(n * .5 + .5, haze > .9 ? 0 : mirror * (1 - haze));
    if (art) o.albedo = float4(sqrt(saturate(base)), 1 - haze);
    return o;
}

// MARK: Light pools

struct Spark { float4 position [[position]]; float2 uv; float4 color; };

vertex Spark glowVS(uint id [[vertex_id]], uint n [[instance_id]], constant Frame &f [[buffer(1)]], const device Glow *all [[buffer(2)]]) {
    float2 q = float2(id & 1, id >> 1) * 2 - 1;
    Glow g = all[n];
    float c = cos(g.place.w), s = sin(g.place.w);
    float2 e = q * g.shape.xy + float2(g.shape.x, 0);
    Spark o;
    o.position = f.view * float4(g.place.xyz + float3(c * e.x + s * e.y, 0, -s * e.x + c * e.y), 1);
    o.uv = q;
    o.color = g.color;
    return o;
}

fragment Surface glowFS(Spark in [[stage_in]]) {
    float x = in.uv.x * .5 + .5;
    float a = pow(1 - x, 1.4) * smoothstep(0., .08, x) * smoothstep(1., .1, abs(in.uv.y) / (.35 + .65 * x));
    Surface o;
    o.color = float4(in.color.rgb * a, 0);
    o.normal = 0;
    if (art) o.albedo = 0;
    return o;
}

// MARK: Screen passes

struct Screen { float4 position [[position]]; float2 uv; };

vertex Screen screenVS(uint id [[vertex_id]]) {
    float2 p = float2((id << 1) & 2, id & 2);
    Screen o;
    o.position = float4(p * float2(2, -2) + float2(-1, 1), 0, 1);
    o.uv = p;
    return o;
}

/// Whether a pixel of the canvas is this far from the part that shows.
static bool beyond(float2 p, float4 area, float margin) { return any(p < area.xy - margin) || any(p > area.zw + margin); }

static float depthAt(depth2d<float> map, float2 uv, constant Frame &f) { return (map.sample(pointClamp, uv) * 2 - 1) * f.lit.w; }

fragment float4 occlusionFS(Screen in [[stage_in]], constant Frame &f [[buffer(1)]], depth2d<float> depth [[texture(0)]], texture2d<float> normals [[texture(1)]]) {
    if (beyond(in.position.xy, f.area, 6)) return 0;
    float d = depthAt(depth, in.uv, f);
    float3 N = normals.sample(pointClamp, in.uv).xyz * 2 - 1;
    float3 n(dot(N, f.right.xyz), dot(N, f.up.xyz), dot(N, f.fwd.xyz));
    float a = 6.2831 * fract(52.9829 * fract(dot(in.position.xy + f.drift.zw, float2(.06711, .00584))));
    const float radius = 2.4;
    const float2 cell = 2 * f.size.zw / f.size.xy;
    float sum = 0;
    for (int i = 0; i < 12; i++) {
        float k = (float(i) + .5) / 12, z = 1 - k * .9, t = a + float(i) * 2.39996;
        float3 s = float3(float2(cos(t), sin(t)) * sqrt(1 - z * z), -z);
        if (dot(s, n) < 0) s = -s;
        s *= radius * (.15 + .85 * fract(k * 7.31));
        if (art) s.xy = round(s.xy / cell) * cell;
        float gap = d + s.z - depthAt(depth, in.uv + s.xy * float2(.5, -.5) / f.size.zw, f);
        sum += (art ? smoothstep(.02, .2, gap) : step(.06, gap)) * smoothstep(radius * 3, radius, gap);
    }
    return float4(1 - sum / 12, d, 0, 1);
}

/// Screen-space reflections for water and wet ground, premultiplied by coverage.
fragment float4 mirrorFS(Screen in [[stage_in]], constant Frame &f [[buffer(1)]], texture2d<float> scene [[texture(0)]],
                         texture2d<float> normals [[texture(1)]], depth2d<float> depth [[texture(2)]]) {
    if (beyond(in.position.xy, f.area, 6)) return 0;
    float4 g = normals.sample(pointClamp, in.uv);
    if (g.a < .02) return 0;
    float d = depthAt(depth, in.uv, f), jitter = hash2(in.position.xy + f.drift.zw);
    float3 N = g.xyz * 2 - 1, R = reflect(f.fwd.xyz, normalize(float3(N.x, 1, N.z)));
    float3 q(dot(R, f.right.xyz), dot(R, f.up.xyz), dot(R, f.fwd.xyz));
    for (int i = 0; i < 30; i++) {
        float t = .2 + (float(i) + jitter) * (.24 + float(i) * .032);
        float2 e = in.uv + q.xy * t * float2(.5, -.5) / f.size.zw;
        if (any(e < 0) || any(e > 1)) break;
        float gap = d + q.z * t - depthAt(depth, e, f);
        if (gap > .08 && gap < .9 + t * .1) return float4(min(scene.sample(smoothClamp, e).rgb, 5.), 1) * (1 - smoothstep(6., 28., t));
    }
    return 0;
}

/// Bounced light of a pixel, taken from the neighbours that lie on the same surface.
static float3 bounced(uint2 p, float3 N, float d, constant Frame &f, texture2d<float> bounce, texture2d<float> normals, depth2d<float> depth) {
    float3 sum = 0;
    float total = 0;
    for (uint y = 0; y <= (p.y & 1); y++) for (uint x = 0; x <= (p.x & 1); x++) {
        uint2 q = min(p / 2 + uint2(x, y), uint2(bounce.get_width(), bounce.get_height()) - 1);
        float3 M = normals.read(q * 2).xyz * 2 - 1;
        float k = (pow(saturate(dot(M, N)), 8) + .001) / (.05 + abs((depth.read(q * 2) * 2 - 1) * f.lit.w - d));
        sum += bounce.read(q).rgb * k;
        total += k;
    }
    return sum / total;
}

fragment float4 compositeFS(Screen in [[stage_in]], constant Frame &f [[buffer(1)]], texture2d<float> scene [[texture(0)]],
                            texture2d<float> normals [[texture(1)]], depth2d<float> depth [[texture(2)]], texture2d<float> occlusion [[texture(3)]], texture2d<float> mirror [[texture(4)]],
                            texture2d<float> bounce [[texture(5), function_constant(art)]], texture2d<float> albedo [[texture(6), function_constant(art)]],
                            constant Guise &guise [[buffer(3), function_constant(art)]]) {
    float2 uv = in.uv;
    float3 color = scene.sample(pointClamp, uv).rgb;
    // Out there only the bloom looks at it.
    if (beyond(in.position.xy, f.area, 0)) return float4(color, 0);
    float4 g = normals.sample(pointClamp, uv);
    float3 N = g.xyz * 2 - 1;
    float d = depthAt(depth, uv, f);

    float open = 0, total = 0;
    float2 ot = 1 / float2(occlusion.get_width(), occlusion.get_height());
    for (int y = -1; y <= 2; y++) for (int x = -1; x <= 2; x++) {
        float2 s = occlusion.sample(pointClamp, uv + (float2(x, y) - (art ? 0. : .5)) * ot).rg;
        float k = 1 / (.05 + abs(s.y - d));
        open += s.x * k;
        total += k;
    }
    open /= total;
    if (art) {
        float4 a = albedo.sample(pointClamp, uv);
        color += a.rgb * a.rgb * a.a * bounced(uint2(in.position.xy), N, d, f, bounce, normals, depth) * f.screen.w * guise.line.w;
    }

    if (g.a > .02) {
        float2 mt = 1 / float2(mirror.get_width(), mirror.get_height());
        float4 sum = 0;
        float weight = 0;
        for (int y = -4; y <= 4; y++) for (int x = -1; x <= 1; x++) {
            float k = exp(-float(y * y) * .11 - float(x * x) * .5);
            sum += mirror.sample(smoothClamp, uv + float2(x, y) * mt) * k;
            weight += k;
        }
        sum /= weight;
        color = color * (1 - sum.a * g.a * .85) + sum.rgb * g.a * .85;
    }

    float2 t = f.look.x / f.size.xy;
    float dl = depthAt(depth, uv - float2(t.x, 0), f), dr = depthAt(depth, uv + float2(t.x, 0), f);
    float du = depthAt(depth, uv - float2(0, t.y), f), db = depthAt(depth, uv + float2(0, t.y), f);
    float curve = max(dl + dr - 2 * d, du + db - 2 * d);
    float bend = max(length(normals.sample(pointClamp, uv - float2(t.x, 0)).xyz - normals.sample(pointClamp, uv + float2(t.x, 0)).xyz),
                     length(normals.sample(pointClamp, uv - float2(0, t.y)).xyz - normals.sample(pointClamp, uv + float2(0, t.y)).xyz));
    float ink = smoothstep(.35, 1.1, curve), crease = smoothstep(.25, .6, bend) * (1 - ink);
    float clear = 1 - saturate(1 - length(color - f.fog.rgb) * 5);
    if (art) {
        color *= mix(1., mix(.34, 1., open), guise.line.z * clear);
        color = mix(color, guise.ink.rgb, guise.ink.a * max(f.look.y, guise.ink.a - .3) * ink * clear);
        color *= 1 + f.look.y * guise.line.x * crease * clear;
        return float4(color, max(ink, crease * .55) * clear * max(f.look.y, guise.line.y * .7));
    }
    color *= mix(1., mix(.34, 1., open), .85 * clear);
    color *= 1 - f.look.y * .72 * ink * clear;
    color *= 1 + f.look.y * .3 * crease * clear;
    return float4(color, 1);
}

fragment float4 downFS(Screen in [[stage_in]], texture2d<float> source [[texture(0)]]) {
    float2 t = 1 / float2(source.get_width(), source.get_height());
    float4 a = source.sample(smoothClamp, in.uv) * 4;
    a += source.sample(smoothClamp, in.uv + t) + source.sample(smoothClamp, in.uv - t);
    a += source.sample(smoothClamp, in.uv + float2(t.x, -t.y)) + source.sample(smoothClamp, in.uv + float2(-t.x, t.y));
    return min(a / 8, 24.);
}

fragment float4 upFS(Screen in [[stage_in]], texture2d<float> source [[texture(0)]], texture2d<float> base [[texture(1)]]) {
    float2 t = 1 / float2(source.get_width(), source.get_height());
    float4 a = 0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) a += source.sample(smoothClamp, in.uv + float2(x, y) * t) * float((2 - abs(x)) * (2 - abs(y)));
    return mix(base.sample(smoothClamp, in.uv), a / 16, .62);
}

/// Khronos PBR Neutral keeps painted colors close to their source.
static float3 neutral(float3 c) {
    float x = min(c.r, min(c.g, c.b)), o = x < .08 ? x - 6.25 * x * x : .04;
    c -= o;
    float p = max(c.r, max(c.g, c.b));
    if (p < .76) return c;
    float q = 1 - .0576 / (p + .24 - .76);
    c *= q / p;
    return mix(c, float3(q), 1 - 1 / (.15 * (p - q) + 1));
}

static float drizzle(float2 p, float scale, float speed, float t) {
    p *= scale;
    p.x += p.y * .16;
    float column = floor(p.x), h = hash2(float2(column, scale)), y = -p.y * .12 + t * speed * (.8 + .4 * h) + h * 9;
    float k = 1 - fract(y), id = hash2(float2(column, floor(y)) + scale);
    return smoothstep(.06, 0., abs(fract(p.x) - .5 + (id - .5) * .6)) * smoothstep(0., .05, k) * smoothstep(.2 + .2 * id, .05, k) * step(.55, id);
}

fragment float4 finishFS(Screen in [[stage_in]], constant Frame &f [[buffer(1)]], texture2d<float> scene [[texture(0)]],
                         texture2d<float> bloom [[texture(1)]], texture2d<float> caption [[texture(2)]]) {
    float2 uv = in.uv, px = uv * f.size.xy;
    float t = f.clock.x, night = f.clock.z, garoa = f.clock.w;
    float3 color = scene.sample(smoothClamp, uv).rgb;
    float blur = f.look.z * pow(smoothstep(.14, .64, abs(uv.y - .5)), 1.3) * f.size.y * .011;
    if (blur > .4) {
        float a0 = hash2(px);
        float weight = 1;
        for (int i = 0; i < 28; i++) {
            float a = float(i) * 2.39996 + a0, q = sqrt((float(i) + .5) / 28) * blur;
            color += min(scene.sample(smoothClamp, uv + float2(cos(a), sin(a)) * q / f.size.xy).rgb, 9.);
            weight += 1;
        }
        color /= weight;
    }
    color = mix(color, bloom.sample(smoothClamp, uv).rgb, f.post.x);
    if (garoa > 0) {
        float2 p = (px + f.drift.xy) / f.size.y;
        float d = drizzle(p, 90, 2.6, t) + .7 * drizzle(p + 3.1, 150, 2.1, t) + .5 * drizzle(p + 7.7, 230, 1.7, t);
        color += d * garoa * mix(float3(.2, .22, .24), float3(.07, .07, .08), night);
    }
    float2 q = uv - .5;
    q.x *= min(f.size.x / f.size.y, 1.4) * .8;
    color *= 1 - .34 * smoothstep(.3, 1., length(q));
    color = neutral(color * f.look.w);
    float l = luma(color);
    color = mix(float3(l), color, 1.1 - .25 * garoa) + float3(.006, .004, .016) * (1 - l);
    color = pow(max(color, 0.), 1 / 2.2);
    color = mix(color, color * color * (3 - 2 * color), .22);
    color += (hash2(px + fract(f.post.z * .618) * 977) - .5) * .022;
    color *= f.post.y;
    if (f.post.w > 0) {
        float2 c = (px - f.caption.xy) / f.caption.zw;
        if (all(c > 0) && all(c < 1)) {
            float4 k = caption.sample(smoothClamp, c);
            color = mix(color, k.rgb / max(k.a, .001), k.a * f.post.w);
        }
    }
    return float4(saturate(color), 1);
}

// MARK: Pixel art

static float bayer(int2 p) {
    int x = p.x & 7, y = p.y & 7, q = x ^ y, v = 0;
    for (int b = 0; b < 3; b++) v |= ((q >> (2 - b)) & 1) << (2 * b + 1) | ((y >> (2 - b)) & 1) << (2 * b);
    return (float(v) + .5) / 64.;
}

static float bayer4(int2 p) {
    int x = p.x & 3, y = p.y & 3, q = x ^ y;
    return (float((q & 1) << 3 | (y & 1) << 2 | (q & 2) | (y & 2) >> 1) + .5) / 16;
}

/// Order in which engraved lines appear on a surface: along the ground, down one wall and across the other.
static float hatched(int2 p, float3 N, constant Frame &f) {
    const int period = 5;
    int line = N.y > .6 ? p.y * 2 + p.x : dot(N, f.right.xyz) > 0 ? p.x * 2 : p.y * 2 - p.x;
    int across = N.y > .6 ? p.y * 2 - p.x : p.y * 2 + p.x;
    float a = float(((line >> 1) % period + period) % period), b = float(((across >> 1) % period + period) % period);
    return min(a / period * .62 + .06, .62 + b / period * .36) ;
}

/// Light that windows, signs and sunlit walls throw on the surfaces around them, for one in four pixels.
fragment float4 bounceFS(Screen in [[stage_in]], constant Frame &f [[buffer(1)]], texture2d<float> scene [[texture(0)]],
                         texture2d<float> normals [[texture(1)]], depth2d<float> depth [[texture(2)]]) {
    if (beyond(in.position.xy * 2, f.area, 6)) return 0;
    // The canvas stands still over the city, so whole blocks take turns and the others keep their light.
    int2 block = int2(in.position.xy) / 16;
    if (f.turn.x >= 0 && (block.x & 1) + (block.y & 1) * 2 != int(f.turn.x) && !beyond(in.position.xy * 2, f.past, 6)) {
        discard_fragment();
        return 0;
    }
    const float2 here = (floor(in.position.xy) * 2 + .5) / f.size.xy;
    float d = depthAt(depth, here, f);
    float3 N = normalize(normals.sample(pointClamp, here).xyz * 2 - 1);
    const float reach = 15;
    const int count = 64;
    float turn = bayer(int2(in.position.xy + f.drift.zw / 2)) * 2.39996, cell = 2 * f.size.z / f.size.x;
    float3 sum = 0;
    for (int i = 0; i < count; i++) {
        float k = (float(i) + .5) / count, r = reach * k * k + cell, a = float(i) * 2.39996 + turn;
        float2 o = round(float2(cos(a), sin(a)) * r / cell) * cell, uv = here + o * float2(.5, -.5) / f.size.zw;
        if (any(uv < 0) || any(uv > 1)) continue;
        float3 v = f.right.xyz * o.x + f.up.xyz * o.y + f.fwd.xyz * (depthAt(depth, uv, f) - d);
        float far = max(length(v), .001);
        float3 to = v / far;
        float ahead = saturate(dot(N, to));
        if (ahead <= 0) continue;
        float3 M = normals.sample(pointClamp, uv).xyz * 2 - 1;
        float seen = ahead * saturate(dot(M, -to) * 1.2 + .1);
        if (seen <= 0) continue;
        float area = 2 * M_PI_F * r * 2 * reach * k / count / max(.3, abs(dot(M, f.fwd.xyz)));
        float spread = sqrt(area) / cell;
        sum += min(scene.sample(smoothRepeat, uv, level(log2(max(1., spread * .7)))).rgb, 6.) * seen * min(.6, area / (M_PI_F * far * far));
    }
    return float4(sum, 1);
}

/// Exposure, colour and contrast of a style, in sRGB.
static float3 graded(float3 color, constant Frame &f, constant Guise &g) {
    color = neutral(color * f.look.w * g.grade.x);
    float l = luma(color);
    color = max(mix(float3(l), color, g.grade.z - .2 * f.clock.w), 0.) * g.tint.rgb + float3(.006, .004, .016) * (1 - l) + g.tint.a;
    color = pow(max(color, 0.), 1 / 2.2);
    return saturate(mix(color, color * color * (3 - 2 * color), g.grade.y));
}

/// Picks the bright colour that shares each block of eight by eight art pixels with black.
fragment float4 blocksFS(Screen in [[stage_in]], constant Frame &f [[buffer(1)]], constant Guise &guise [[buffer(3)]], texture2d<float> scene [[texture(0)]]) {
    if (guise.display.w <= 0) return 0;
    uint2 corner = uint2(in.position.xy) * 8;
    float3 sum = 0;
    float peak = 0;
    for (uint y = 0; y < 8; y++) for (uint x = 0; x < 8; x++) {
        float3 c = graded(scene.read(corner + uint2(x, y)).rgb, f, guise);
        float top = max(c.r, max(c.g, c.b)), low = min(c.r, min(c.g, c.b));
        sum += c * (top * top + .02) * (.12 + (top - low) * 2.2);
        peak += top / 64;
    }
    float top = max(sum.r, max(sum.g, sum.b));
    float3 ink = step(.58, sum / max(top, 1e-4));
    return float4(ink * (peak > .42 ? 1. : .845), 1);
}

/// Grades the frame and reduces it to the colours of its style. The dither is anchored to the ground.
fragment float4 reduceFS(Screen in [[stage_in]], constant Frame &f [[buffer(1)]], constant Guise &guise [[buffer(3)]], texture2d<float> scene [[texture(0)]],
                         texture2d<float> bloom [[texture(1)]], texture3d<float> cube [[texture(2)]], texture2d<float> blocks [[texture(3)]], texture2d<float> normals [[texture(4)]]) {
    float2 px = in.position.xy;
    if (beyond(px, f.area, 0)) return 0;
    float t = f.lap.y, night = f.clock.z, garoa = f.clock.w;
    float4 source = scene.read(uint2(px));
    float3 color = mix(source.rgb, bloom.sample(smoothClamp, in.uv).rgb, saturate(f.post.x * (.8 + garoa * .9) * guise.shade.z));
    float wet = 0;
    if (garoa > 0) {
        for (int k = 0; k < 2; k++) {
            float2 p = floor(px) + f.drift.xy;
            float lane = floor(p.x + p.y * .2 + float(k) * 71), s = hash2(float2(lane, float(k) + 5)), y = p.y / 180 - t * (k == 0 ? 3.1 : 2.2) * (.85 + .3 * s) + s * 17;
            float id = hash2(float2(lane, floor(y)) + 11);
            if (id < garoa * .13 && fract(y) > (k == 0 ? .92 : .955)) wet = max(wet, k == 0 ? 1. : .6);
        }
        color += wet * mix(float3(.24, .27, .30), float3(.10, .11, .13), night);
    }
    color = graded(color, f, guise);
    int2 cell = int2(floor(px) + f.drift.zw);
    float grid = guise.pattern.x < 3 ? (float((cell.x & 1) ^ (cell.y & 1)) * 2 + float(cell.y & 1) + .5) / 4 : guise.pattern.x < 5 ? bayer4(cell) : bayer(cell);
    grid = mix(grid, hash2(float2(cell) + .5), guise.pattern.y);
    if (guise.pattern.w > 0) grid = hatched(cell, normals.read(uint2(px)).xyz * 2 - 1, f);
    if (guise.line.y > 0) {
        // Line art: every pixel is ink or paper, and edges take whichever stands out.
        float l = max(luma(color), max(color.r, max(color.g, color.b)) * .72);
        bool on = l + (grid - .5) * guise.grade.w > .47 || wet > .8;
        if (source.a > .45) on = l < .4;
        if (guise.display.w > 0) return float4(on ? blocks.read(uint2(px) / 8).rgb : float3(0), 1);
        color = float3(on);
    } else {
        float top = max(color.r, max(color.g, color.b));
        color = saturate(color + (grid - .5) * guise.grade.w * mix(.6, 1.15, top));
    }
    float n = float(cube.get_width());
    return float4(cube.sample(pointClamp, (color * (n - 1) + .5) / n).rgb, 1);
}

/// Enlarges one layer. Only the seam between two art pixels is blended, over a single output pixel.
static float3 enlarged(float2 px, float4 place, texture2d<float> picture, texture2d<float> near, texture2d<float> wide, constant Frame &f, constant Guise &g) {
    float s = place.x, tube = f.screen.z;
    float2 size = float2(picture.get_width(), picture.get_height()), at = px / s + place.yz, e = fract(at);
    float2 p = at - .5, i = floor(p), k = saturate((fract(p) - .5) * max(s, 1.) + .5);
    float3 o = 0;
    for (int y = 0; y < 2; y++) for (int x = 0; x < 2; x++) {
        float w = (x ? k.x : 1 - k.x) * (y ? k.y : 1 - k.y);
        o += w * pow(picture.read(uint2(clamp(i + float2(x, y), 0., size - 1))).rgb, 2.2);
    }
    float3 halo = max(near.sample(smoothClamp, at / size).rgb * .5 + wide.sample(smoothClamp, at / size).rgb * .5 - .25, 0.) * f.look.w * mix(.10, .34, f.clock.z) * g.shade.w;
    if (g.display.x > 0) {
        float2 edge = min(e, 1 - e) * s;
        o *= 1 - g.display.x * smoothstep(2., 3.5, s) * (1 - smoothstep(.3, 1.1, min(edge.x, edge.y)));
    }
    o *= 1 - g.display.y * smoothstep(2., 3.5, s) * step(.5, e.y);
    if (tube > 0) {
        // Lines and stripes fade before they get as narrow as the pixels of the screen.
        float third = floor(e.x * 3), beam = 0;
        for (int i = -1; i <= 1; i++) beam += pow(sin(fract(e.y + float(i) / (3 * s)) * M_PI_F), 1.3) / 3;
        float3 mask = mix(float3(1), float3(third == 0 ? 1.35 : .82, third == 1 ? 1.35 : .82, third == 2 ? 1.35 : .82), .75 * tube * smoothstep(4.5, 7., s));
        o *= mix(1., .55 + .75 * beam, tube * smoothstep(1.2, 3., s)) * mask * 1.08;
        halo *= 1.5;
    }
    return o + halo * (1 - o * .6);
}

/// Puts the picture on the screen, dissolves between layers and adds tube and captions.
fragment float4 screenFS(Screen in [[stage_in]], constant Frame &f [[buffer(1)]], constant Placing &place [[buffer(2)]], constant Guise *guises [[buffer(3)]],
                         texture2d<float> picture [[texture(0)]], texture2d<float> near [[texture(1)]], texture2d<float> wide [[texture(2)]],
                         texture2d<float> older [[texture(3)]], texture2d<float> olderNear [[texture(4)]], texture2d<float> olderWide [[texture(5)]],
                         texture2d<float> caption [[texture(6)]], texture3d<float> cube [[texture(7)]]) {
    float2 uv = in.uv;
    float tube = f.screen.z;
    if (tube > 0) {
        float2 q = uv * 2 - 1;
        q *= 1 + float2(q.y * q.y, q.x * q.x) * float2(.018, .026) * tube;
        uv = q * .5 + .5;
        if (any(uv < 0) || any(uv > 1)) return float4(0, 0, 0, 1);
    }
    float2 px = tube > 0 ? uv * f.screen.xy : in.position.xy;
    float3 o;
    if (place.mix.x < 1 && bayer(int2(px / max(place.front.x, place.back.x))) > place.mix.x) o = enlarged(px, place.back, older, olderNear, olderWide, f, guises[1]);
    else o = enlarged(px, place.front, picture, near, wide, f, guises[0]);
    if (f.post.w > 0) {
        float2 c = (px - f.caption.xy) / place.mix.y, size = f.caption.zw / place.mix.y;
        if (all(c > 0) && all(c < size)) {
            float4 k = caption.read(uint2(c));
            float n = float(cube.get_width()), shown = k.a * step(bayer(int2(c)), f.post.w);
            o = mix(o, pow(cube.sample(pointClamp, (k.rgb / max(k.a, .001) * (n - 1) + .5) / n).rgb, 2.2), shown);
        }
    }
    float2 v = in.uv * 2 - 1;
    o *= 1 - dot(v * v, v * v) * mix(guises[0].display.z, max(.2, guises[0].display.z), tube);
    return float4(pow(saturate(o), 1 / 2.2) * f.post.y, 1);
}

// MARK: Montage

/// Part of the screen a picture takes, between two diagonals. From, to, feather and share of pixels, then side of a block, slant and rim.
struct Slice { float4 span, shape; };

/// Lays a finished picture over the others. Its edges crumble into blocks.
fragment float4 sliceFS(Screen in [[stage_in]], constant Slice &s [[buffer(1)]], texture2d<float> picture [[texture(0)]]) {
    float2 size = float2(picture.get_width(), picture.get_height()), block = floor(in.position.xy / s.shape.x);
    float order = bayer(int2(block)), whole = size.x + size.y * s.shape.y;
    float2 p = s.span.z > 0 ? (block + .5) * s.shape.x : in.position.xy;
    float d = (p.x + p.y * s.shape.y) / whole + (order - .5) * s.span.z;
    if (d < s.span.x || d >= s.span.y || order > s.span.w) discard_fragment();
    if (s.span.y < 1 && (s.span.y - d) * whole < s.shape.z) return float4(.97, .96, .93, 1);
    return picture.read(uint2(in.position.xy));
}

/// Enlarges a drawing of the controls by whole pixels. It comes and goes in a dither.
fragment float4 stampFS(Screen in [[stage_in]], constant float4 &place [[buffer(1)]], texture2d<float> drawing [[texture(0)]]) {
    uint2 p = uint2((in.position.xy - place.xy) / place.z);
    if (any(p >= uint2(drawing.get_width(), drawing.get_height()))) discard_fragment();
    return drawing.read(p) * step(bayer(int2(p)), place.w);
}

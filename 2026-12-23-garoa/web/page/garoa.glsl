// Garoa.metal in GLSL ES 3.00. gl.js puts one S_* constant per surface style and `art` in front of each stage.
// Pictures keep their first row on top, as in Metal, so every stage but the last draws upside down.

#pragma stage common

precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DArray;
precision highp sampler2DShadow;

#define saturate(x) clamp(x, 0., 1.)
#define smoothstep ease
const float PI = 3.14159265;

struct Guise { vec4 grade, tint, ink, line, shade, flame, ruin, water, display, pattern; };

layout(std140) uniform Frame {
    mat4 view, sunView;
    vec4 right, up, fwd;
    vec4 sun, sunColor, sky, ground, fog;
    vec4 haze, size, clock, lit, look, post, caption, drift, screen, lap, area, past, turn;
} f;

float ease(float a, float b, float x) { float t = saturate((x - a) / (b - a)); return t * t * (3. - 2. * t); }
vec2 ease(vec2 a, vec2 b, vec2 x) { vec2 t = saturate((x - a) / (b - a)); return t * t * (3. - 2. * t); }
float fmod(float a, float b) { return a - b * trunc(a / b); }
float hash1(float n) { return fract(sin(n * 127.1) * 43758.5453); }
float hash2(vec2 p) { p = fract(p * vec2(.1031, .1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float hash3(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }
float vnoise(vec2 p) {
    vec2 i = floor(p), k = fract(p);
    k = k * k * (3. - 2. * k);
    return mix(mix(hash2(i), hash2(i + vec2(1, 0)), k.x), mix(hash2(i + vec2(0, 1)), hash2(i + vec2(1, 1)), k.x), k.y);
}
float luma(vec3 c) { return dot(c, vec3(.2126, .7152, .0722)); }
vec3 hue(float t) { return .5 + .5 * cos(vec3(0, 2.1, 4.2) + t * 6.2832); }

float bayer(ivec2 p) {
    int x = p.x & 7, y = p.y & 7, q = x ^ y, v = 0;
    for (int b = 0; b < 3; b++) v |= ((q >> (2 - b)) & 1) << (2 * b + 1) | ((y >> (2 - b)) & 1) << (2 * b);
    return (float(v) + .5) / 64.;
}

/// Whether a pixel of the canvas is this far from the part that shows.
bool beyond(vec2 p, vec4 area, float margin) { return any(lessThan(p, area.xy - margin)) || any(greaterThan(p, area.zw + margin)); }

float depthAt(sampler2D map, vec2 uv) { return (textureLod(map, uv, 0.).r * 2. - 1.) * f.lit.w; }

// MARK: World geometry

#pragma stage geometry

layout(location = 0) in vec3 vPlace;
layout(location = 1) in vec4 vNormal;
layout(location = 2) in vec4 vColor;
layout(location = 3) in vec2 vUv;
layout(location = 4) in uvec4 vMeta;
layout(location = 5) in vec4 iPlace;
layout(location = 6) in vec4 iTint;
layout(location = 7) in vec4 iExtra;

void put(vec4 p) { gl_Position = vec4(p.x, -p.y, 2. * p.z - p.w, p.w); }

vec3 sway(vec3 p, int style, vec2 uv, float t) {
    if (style == S_flag) { p.xz += vec2(.12, .3) * sin(t * 5. - uv.x * 7.) * uv.x; p.y += .1 * sin(t * 3.7 - uv.x * 5.) * uv.x; }
    if (style == S_jet) p.xz += vec2(sin(t * 2.1 + p.x), cos(t * 1.7)) * .012 * uv.y;
    return p;
}

/// Sprites stand upright across the view and stay as tall on the screen as they are drawn.
vec3 placeProp(vec3 p, int style, float t, vec3 across, float lift) {
    p *= iTint.w;
    if (style == S_sprite) return iPlace.xyz + across * p.x + vec3(0, p.z + p.y * lift, 0);
    if (style == S_leaf) p.xz += sin(t * 1.3 + iPlace.x * .7 + vec2(0, 1.7) + p.y) * .025 * p.y;
    float c = cos(iPlace.w), s = sin(iPlace.w);
    return vec3(c * p.x + s * p.z, p.y, -s * p.x + c * p.z) + iPlace.xyz;
}

#pragma stage worldVS geometry

out vec3 oWorld, oNormal, oColor;
out vec2 oUv;
out float oAux;
flat out uvec4 oMeta;

void main() {
    oMeta = vMeta;
    oWorld = sway(vPlace, int(vMeta.x), vUv, f.clock.x);
    oNormal = vNormal.xyz;
    oColor = pow(vColor.rgb, vec3(2.2));
    oUv = vUv;
    oAux = 0.;
    put(f.view * vec4(oWorld, 1));
}

#pragma stage propVS geometry

out vec3 oWorld, oNormal, oColor;
out vec2 oUv;
out float oAux;
flat out uvec4 oMeta;

void main() {
    oMeta = vMeta;
    int st = int(vMeta.x);
    oWorld = placeProp(vPlace, st, f.clock.x, f.right.xyz, 1. / sqrt(1. - f.fwd.y * f.fwd.y));
    vec3 m = vNormal.xyz;
    float c = cos(iPlace.w), s = sin(iPlace.w);
    oNormal = vec3(c * m.x + s * m.z, m.y, -s * m.x + c * m.z);
    oColor = pow(vColor.rgb, vec3(2.2));
    if (st == S_paint || st == S_leaf || st == S_signal || st == S_stripe) oColor *= pow(iTint.rgb, vec3(2.2));
    oUv = vUv;
    oAux = iExtra.x;
    if (st == S_sprite) {
        // Frame of the walk, and the front, the back or a mirror image for the way it faces.
        vec3 ahead = vec3(c, 0, -s);
        int columns = int(vMeta.z >> 4) & 7, frame = iExtra.z > 0. || vMeta.z > 127u ? int(f.clock.x * 5. + iExtra.y + iPlace.x) % int(vMeta.z & 15u) : 0;
        bool away = vMeta.w > 1u && dot(ahead, f.fwd.xyz) > .05;
        float x = dot(ahead, f.right.xyz) < -.05 ? 1. - vUv.x : vUv.x;
        oUv = vec2((mix(.01, .99, x) + float(frame)) / float(columns), (1. - mix(.01, .99, vUv.y) + float(away)) * .5);
        oColor = pow(iTint.rgb, vec3(2.2));
    }
    put(f.view * vec4(oWorld, 1));
}

#pragma stage worldShadowVS geometry

void shade(vec3 p) {
    vec4 s = f.sunView * vec4(p, 1);
    put(vec4(s.xy, clamp(s.z, 0., 1.), s.w));
}

void main() {
    int st = int(vMeta.x);
    if (st == S_paper) { gl_Position = vec4(0, 0, -3, 1); return; }
    shade(sway(vPlace, st, vUv, f.clock.x));
}

#pragma stage propShadowVS geometry

void main() {
    int st = int(vMeta.x);
    vec3 p = st == S_sprite ? vPlace * vec3(.45, .6, 1) : vPlace;
    vec4 s = f.sunView * vec4(placeProp(p, st, f.clock.x, normalize(cross(vec3(0, 1, 0), f.sun.xyz)), 1.), 1);
    put(vec4(s.xy, clamp(s.z, 0., 1.), s.w));
}

#pragma stage shadowFS

void main() {}

// MARK: Surfaces

#pragma stage surfaceFS

in vec3 oWorld, oNormal, oColor;
in vec2 oUv;
in float oAux;
flat in uvec4 oMeta;

uniform sampler2DShadow shadows;
uniform sampler2D heights, lamps, noise;
#ifdef ART
uniform sampler2DArray sheet, sprites, shine;
layout(std140) uniform Guises { Guise guise; };
layout(std140) uniform Covers { vec4 covers[S_count]; };
#endif

layout(location = 0) out vec4 outColor;
layout(location = 1) out vec4 outNormal;
#ifdef ART
layout(location = 2) out vec4 outAlbedo;
#endif

/// Antialiased rectangle: mask, x and y coverage, area.
vec4 cut(vec2 p, vec2 lo, vec2 hi, vec2 w) {
    vec2 a = smoothstep(lo - w, lo + w, p) * (1. - smoothstep(hi - w, hi + w, p));
    return vec4(a.x * a.y, a, (hi.x - lo.x) * (hi.y - lo.y));
}
float segment(vec2 p, vec2 a, vec2 b) { vec2 d = b - a; return length(p - a - d * saturate(dot(p - a, d) / dot(d, d))); }

float digit(vec2 p, int n) {
    const int bits[10] = int[](119, 36, 93, 109, 46, 107, 123, 37, 127, 111);
    const vec2 q[6] = vec2[](vec2(.2, .9), vec2(.8, .9), vec2(.2, .5), vec2(.8, .5), vec2(.2, .1), vec2(.8, .1));
    const ivec2 s[7] = ivec2[](ivec2(0, 1), ivec2(0, 2), ivec2(1, 3), ivec2(2, 3), ivec2(2, 4), ivec2(3, 5), ivec2(4, 5));
    float d = 9.;
    for (int i = 0; i < 7; i++) if (((bits[n] >> i) & 1) == 1) d = min(d, segment(p, q[s[i].x], q[s[i].y]));
    return 1. - smoothstep(.07, .11, d);
}

float shadowAt(vec3 p, vec3 n) {
    vec4 s = f.sunView * vec4(p + n * f.sun.w * 2.2, 1);
    vec2 uv = s.xy * vec2(.5, -.5) + .5;
    if (any(lessThan(uv, vec2(0))) || any(greaterThan(uv, vec2(1))) || s.z < 0. || s.z > 1.) return 1.;
    vec2 t = 1. / vec2(textureSize(shadows, 0));
    float a = 0.;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) a += textureLod(shadows, vec3(uv + vec2(x, y) * t * 1.1, s.z - .0005), 0.);
    return a / 9.;
}

vec3 glassAt(vec3 n, float r, float sh) {
    vec3 m = normalize(n + (vec3(hash1(r * 7.), hash1(r * 13.), hash1(r * 23.)) - .5) * .2);
    vec3 R = reflect(f.fwd.xyz, m);
    R.y = abs(R.y);
    vec3 sky = mix(f.fog.rgb * .6, f.sky.rgb, saturate(R.y * 1.4 - .1)) * vec3(.82, .96, 1.12);
    float glint = pow(max(dot(R, f.sun.xyz), 0.), 420.) * 1.6;
    return vec3(.006, .010, .015) + sky * (.1 + .16 * r) + f.sunColor.rgb * glint * sh;
}

vec3 muralAt(vec2 q, float seed) {
    float k = floor(hash1(seed) * 4.);
    vec3 a = hue(hash1(seed + 1.)), b = hue(hash1(seed + 2.) + .1), c = hue(hash1(seed + 4.) + .2), m;
    if (k < 1.) {
        float d = sin(q.x * 5. + sin(q.y * 6. + seed) * 1.6);
        m = mix(a, b, smoothstep(-.05, .05, d));
        m = mix(m, c, smoothstep(.28, .26, length(q - vec2(.5, .68))));
        m = mix(m, vec3(.02), smoothstep(.06, .03, abs(d)));
    } else if (k < 2.) {
        vec2 g = q * vec2(4, 6), gi = floor(g), gf = fract(g) - .5;
        float h = hash3(vec3(gi, seed)), s = h > .66 ? length(gf + .5) : h > .33 ? length(gf - .5) : abs(gf.x + gf.y) + .4;
        m = mix(mix(a, b, step(.5, h)), c, smoothstep(.72, .68, s));
        m = mix(m, vec3(.93, .9, .82), smoothstep(.36, .32, s));
    } else if (k < 3.) {
        vec2 e = (q - vec2(.5, .6)) * vec2(1, 1.25);
        float s = length(e * vec2(1, 1.2));
        m = mix(a, b, smoothstep(0., 1., q.y));
        m = mix(m, c * .8 + .2, smoothstep(.36, .34, s));
        for (int i = 0; i < 2; i++) {
            vec2 o = e - vec2(i == 0 ? -.13 : .13, .06);
            m = mix(m, vec3(.95), smoothstep(.1, .09, length(o * vec2(1, 1.7))));
            m = mix(m, vec3(.03), smoothstep(.05, .04, length(o - vec2(.02, 0))));
        }
        m = mix(m, vec3(.6, .05, .08), smoothstep(.03, .02, segment(e, vec2(-.1, -.14), vec2(.1, -.12))));
        m = mix(m, vec3(.03), smoothstep(.025, .012, abs(s - .36)));
    } else {
        float s = fract((q.x + q.y * 1.4) * 3. + sin(q.y * 9.) * .12);
        float d = length((q - vec2(.5, .45)) * vec2(1, 1.2));
        m = s < .33 ? a : s < .66 ? b : c;
        m = mix(m, vec3(.95, .93, .86), smoothstep(.24, .22, d));
        m = mix(m, vec3(.05), smoothstep(.015, .008, abs(d - .2)));
    }
    return pow(saturate(m), vec3(1.5)) * .85;
}

/// Texture coordinates of a painted tile: whole windows on façades, map units elsewhere.
vec2 tileAt(int st, vec2 uv, vec3 N, vec3 world, vec2 size) {
    if (st == S_sheet || st == S_paper) return uv;
    if (st == S_punched || st == S_arches || st == S_brickhome || st == S_ribbon || st == S_curtain || st == S_balcony || st == S_brise || st == S_fins || st == S_shop || st == S_shutter || st == S_glassroof || st == S_holes) return uv / size;
    if (abs(N.y) > .75) return world.xz / size;
    return vec2(dot(world, normalize(vec3(N.z, 0, -N.x))), world.y / max(.3, sqrt(1. - N.y * N.y))) / size;
}

void main() {
    vec3 N = normalize(oNormal);
    if (!gl_FrontFacing) N = -N;
    int st = int(oMeta.x);
    float seed = float(oMeta.y) + .37, t = f.clock.x, night = f.clock.z, garoa = f.clock.w;
    vec2 uv = oUv, w = fwidth(uv) * .7, cell = floor(uv), q = fract(uv), ground = oWorld.xz;
    float far = smoothstep(.3, .75, max(w.x, w.y)), ppu = length(fwidth(oWorld));
    float r = hash3(vec3(cell, seed)), r2 = hash3(vec3(cell.yx, seed + 3.));
    vec3 base = oColor, glow = vec3(0), n = N, warm = mix(vec3(1, .56, .22), vec3(1, .82, .58), r2);
    float pane = 0., paneAverage = 0., lit = f.lit.x, mirror = 0.;
    bool office = false;
    if (r2 > .86) warm = vec3(.72, .86, 1);
    float sh = dot(N, f.sun.xyz) > 0. ? shadowAt(oWorld, N) : 1.;
    // Derivatives come before the branches, where every pixel of a quad takes part.
    float wideX = fwidth(uv.x), wideG = fwidth(ground.x), wideGy = fwidth(ground.y);

    if (st == S_punched || st == S_arches || st == S_brickhome) {
        vec2 lo = vec2(.24, .28), hi = vec2(.76, .8);
        if (st == S_arches) { lo = vec2(.27, .14); hi = vec2(.73, .86); }
        if (st == S_brickhome) {
            vec2 b = vec2(uv.x * 5. + .5 * fmod(floor(uv.y * 9.), 2.), uv.y * 9.), bf = fract(b), bw = w / .7 * vec2(5, 9);
            float mortar = smoothstep(.04, .04 + bw.x * 2., min(bf.x, 1. - bf.x)) * smoothstep(.07, .07 + bw.y * 2., min(bf.y, 1. - bf.y));
            base *= mix(mix(1.2, .78 + .36 * hash2(floor(b)), mortar), .96, smoothstep(.3, .8, bw.y));
            lo = vec2(.3, .3); hi = vec2(.66, .72);
            if (r > .72) hi = lo;
        }
        vec4 m = cut(q, lo, hi, w);
        if (st == S_arches) {
            if (q.y > .6) m.x = 1. - smoothstep(1. - 4. * w.x, 1. + 4. * w.x, length(vec2((q.x - .5) / .23, (q.y - .6) / .26)));
            base *= mix(.86, 1.1, cut(q, vec2(.18, .08), vec2(.82, .94), w).x);
        }
        pane = m.x; paneAverage = m.w;
        base = mix(base, base * 1.18, cut(q, vec2(lo.x - .05, lo.y - .09), vec2(hi.x + .05, lo.y), w).x * (1. - far));
        base *= 1. - .1 * cut(q, vec2(0, .94), vec2(1, 1), w).z * (1. - far);
    } else if (st == S_ribbon) {
        float mullion = 1. - .7 * (1. - smoothstep(.05, .05 + w.x * 2., min(q.x, 1. - q.x))) * (1. - far);
        pane = cut(vec2(.5, q.y), vec2(-1, .3), vec2(2, .82), w).x * mullion;
        paneAverage = .5; office = true;
    } else if (st == S_curtain) {
        pane = smoothstep(.04, .04 + w.x * 2., min(q.x, 1. - q.x)) * smoothstep(.07, .07 + w.y * 2., q.y);
        paneAverage = .86; office = true;
    } else if (st == S_balcony) {
        float rail = 1. - smoothstep(.34 - w.y, .34 + w.y, q.y), slot = cut(q, vec2(.05, .34), vec2(.95, .92), w).x;
        pane = slot * cut(q, vec2(.14, .3), vec2(.86, .86), w).x; paneAverage = .42;
        base = mix(base, base * .42, slot * (1. - far) + .3 * far);
        base = mix(base, mix(base * 1.12, vec3(.45, .55, .56), step(.5, hash1(seed))), rail * (1. - far) * .8);
    } else if (st == S_brise) {
        float a = fract(uv.y * 3.), aw = w.y * 3.;
        float fin = smoothstep(.5 - aw, .5 + aw, a) * (1. - smoothstep(1. - aw, 1., a));
        fin = mix(fin, .5, smoothstep(.35, .9, aw));
        pane = (1. - fin) * (1. - cut(q, vec2(-1, .86), vec2(2, 1.1), w).x); paneAverage = .45;
        base *= .72 + .34 * fin;
    } else if (st == S_fins) {
        float aw = w.x * 2., fin = mix(smoothstep(.45 - aw, .45 + aw, fract(uv.x * 2.)), .5, smoothstep(.35, .9, aw));
        pane = (1. - fin) * cut(q, vec2(-1, .12), vec2(2, .94), w).x; paneAverage = .45; office = true;
        base *= .62 + .42 * fin;
    } else if (st == S_brick) {
        vec2 b = vec2(uv.x * 4. + .5 * fmod(floor(uv.y * 8.), 2.), uv.y * 8.), bw = w / .7 * vec2(4, 8), bf = fract(b);
        float mortar = smoothstep(.04, .04 + bw.x * 2., min(bf.x, 1. - bf.x)) * smoothstep(.07, .07 + bw.y * 2., min(bf.y, 1. - bf.y));
        base *= mix(mix(1.25, .8 + .35 * hash2(floor(b) + seed), mortar), .98, smoothstep(.3, .8, bw.y));
    } else if (st == S_holes) {
        base *= .93 + .12 * step(.5, fract(uv.y * 2.5)) * (1. - far);
        vec2 e = q - .5 - (vec2(r, r2) - .5) * .34;
        float a = atan(e.y, e.x), size = .2 + .05 * sin(a * 3. + r * 9.) + .035 * sin(a * 5. + r2 * 9.);
        pane = (1. - smoothstep(size - w.x, size + w.x, length(e))) * step(.2, r); paneAverage = .12; lit = .75;
        if (pane > .3) { vec2 g = fract(e * 9.); warm = mix(vec3(1, .14, .05), warm, step(.18, min(g.x, g.y))); }
    } else if (st == S_porthole) {
        float d = length(q - .5);
        pane = 1. - smoothstep(.3 - w.x, .3 + w.x, d); paneAverage = .28; lit = .55;
        base *= 1. + .25 * (smoothstep(.36, .4, d) - 1.) * (1. - far) + .06 * (r - .5);
    } else if (st == S_stained) {
        vec2 e = q * 2. - 1.;
        float d = length(e), a = atan(e.y, e.x);
        float petal = smoothstep(.1, .16, abs(sin(a * 6.)) * d) * smoothstep(.05, .1, abs(d - .55)), inside = 1. - smoothstep(.94, 1., d);
        base = mix(base, mix(vec3(.05), .5 + .5 * cos(vec3(0, 2, 4) + floor(a * 1.9099) * 2.1 + d * 5.), petal) * .35, inside);
        glow += base * inside * petal * night * 5.;
    } else if (st == S_shop) {
        pane = cut(q, vec2(.08, .04), vec2(.92, .7), w).x; paneAverage = .55;
        lit = smoothstep(6., 9., f.clock.y) * (1. - smoothstep(20., 23., f.clock.y)) * .85;
        base = mix(base, hue(r) * .5, cut(q, vec2(.04, .74), vec2(.96, .92), w).x * .75);
    } else if (st == S_shutter) {
        float slat = mix(.8 + .3 * fract(uv.y * 12.), .95, smoothstep(.02, .08, w.y));
        vec2 e = q * vec2(1, 1.3) + seed;
        float spray = smoothstep(.12, .05, abs(vnoise(e * 5. + r * 9.) - .5)) * step(.45, r);
        vec3 paint = mix(vec3(.38, .4, .42) * slat, hue(r2), spray * .8);
        base = mix(base, paint * .7, cut(q, vec2(.08, 0), vec2(.92, .74), w).x);
    } else if (st == S_mural) {
        base = muralAt(uv, seed);
    } else if (st == S_tile) {
        float a = fract(uv.x * 3.2), k = smoothstep(.15, .5, wideX * 3.2);
        base *= mix((.72 + .4 * sin(a * 3.1416)) * (.86 + .2 * fract(uv.y * 2.6)), .95, k) * (.88 + .24 * vnoise(ground * 1.7));
    } else if (st == S_shed) {
        base *= mix(.82 + .28 * step(.5, fract(uv.x * 2.4)), .96, smoothstep(.2, .6, wideX * 2.4)) * (.85 + .25 * vnoise(ground * .6 + seed));
    } else if (st == S_glassroof) {
        float g = smoothstep(.06, .06 + wideX * 1.5, min(q.x, 1. - q.x)), k = mix(g, .85, smoothstep(.3, .9, wideX));
        base = mix(base, vec3(.08, .12, .14) + f.sky.rgb * .35, k);
        glow += vec3(1, .7, .38) * night * .5 * k;
    } else if (st == S_concrete) {
        base *= mix(.92 + .12 * hash1(floor(uv.y * 3.) + seed), .97, smoothstep(.1, .5, w.y)) * (.88 + .22 * vnoise(oWorld.xy * .8 + oWorld.zz * .8));
    } else if (st == S_led) {
        vec2 g = uv / vec2(oMeta.zw);
        float s = f.lap.x * 90., k = fmod(floor(s / 6.), 3.);
        float d = k < 1. ? sin(g.x * 9. + s * 2.) + sin(g.y * 13. - s * 3.1) + sin((g.x + g.y) * 8. + s)
            : k < 2. ? sin(length((g - .5) * vec2(1, 1.8)) * 26. - s * 7.) * 2.
                     : (fract(g.y * 3. - s + floor(g.x * 6.) * .37) < .3 ? 2. : -1.5);
        vec3 a = k < 1. ? vec3(1, .12, .3) : k < 2. ? vec3(1, .55, .05) : vec3(.05, .75, .95);
        vec3 b = k < 1. ? vec3(.1, .2, 1) : k < 2. ? vec3(.8, .02, .3) : vec3(.5, .9, .1);
        base *= .75 + .25 * step(.12, min(q.x, q.y));
        glow += mix(b * .25, a, smoothstep(-.6, 1.4, d)) * mix(smoothstep(.45, .3, length(q - .5)), .45, far) * night * 2.4;
    } else if (st == S_clock) {
        vec2 e = uv * vec2(5.2, 1.5) - vec2(.35, .25);
        int hour = int(f.clock.y), minute = int(fract(f.clock.y) * 60.);
        float d = 0., x2 = e.x - 2.5;
        if (e.x > 0. && e.x < 2.) d = digit(vec2(fract(e.x), e.y), e.x < 1. ? hour / 10 : hour % 10);
        if (x2 > 0. && x2 < 2.) d = digit(vec2(fract(x2), e.y), x2 < 1. ? minute / 10 : minute % 10);
        if (abs(e.x - 2.25) < .08 && (abs(e.y - .3) < .08 || abs(e.y - .7) < .08) && fract(t) < .6) d = 1.;
        base = vec3(.02);
        glow += vec3(1, .14, .05) * d * (1.2 + 2.2 * night);
    } else if (st == S_paulista) {
        vec2 g = ground * 1.6, gi = floor(g), gf = fract(g);
        float gw = wideG * 1.6, k = fmod(abs(gi.x + gi.y), 2.);
        float s = k < .5 ? step(gf.x, gf.y) : step(1. - gf.x, gf.y);
        float bar = step(.32, gf.x) * step(gf.x, .68) * step(fmod(abs(gi.x), 2.), .5);
        base = mix(mix(vec3(.13), vec3(.62, .61, .57), abs(s - bar)), vec3(.36), smoothstep(.3, 1.1, gw)) * (.9 + .2 * vnoise(ground * .35));
        mirror = garoa * .5;
    } else if (st == S_paving) {
        vec2 g = ground * 1.25, gf = fract(g);
        float gw = (wideG + wideGy) * 1.25, j = smoothstep(.03, .03 + gw, min(gf.x, gf.y));
        base *= mix(mix(.8, 1., j) * (.9 + .16 * hash2(floor(g))), .95, smoothstep(.3, 1., gw)) * (.9 + .2 * vnoise(ground * .35));
        mirror = garoa * .5;
    } else if (st == S_asphalt) {
        base *= .86 + .2 * vnoise(ground * .28) + .1 * vnoise(ground * 3.) - step(.8, vnoise(floor(ground * .45) * 3.1)) * .16;
        mirror = garoa * (.45 + .5 * smoothstep(.4, .7, vnoise(ground * .4)));
    } else if (st == S_grass) {
        base *= .74 + .34 * vnoise(ground * .3) + .2 * vnoise(ground * 2.2) * (1. - smoothstep(.1, .6, ppu));
    } else if (st == S_pitch) {
        base *= .88 + .2 * step(.5, fract(ground.x * .28));
    } else if (st == S_water || st == S_pool) {
        float s = t * .5, a = vnoise(ground * .8 + s) + .5 * vnoise(ground * 1.9 - s * 1.3);
        float dx = vnoise(ground * .8 + s + vec2(.12, 0)) - vnoise(ground * .8 + s), dz = vnoise(ground * 1.1 - s + vec2(0, .12)) - vnoise(ground * 1.1 - s);
        n = normalize(vec3(dx * .35, 1, dz * .35));
        base *= .7 + .4 * a;
        vec3 R = reflect(f.fwd.xyz, normalize(vec3(dx * 1.1, 1, dz * 1.1)));
        glow += mix(f.fog.rgb, f.sky.rgb, .4) * (st == S_water ? .2 : .08) + f.sunColor.rgb * pow(max(dot(R, f.sun.xyz), 0.), 180.) * 1.4 * sh;
        if (st == S_pool) glow += oColor * (night * .6 + .12 * smoothstep(.62, .8, a) * f.sunColor.rgb);
        mirror = st == S_water ? .75 : .25;
    } else if (st == S_sand) {
        base *= .84 + .2 * vnoise(ground * .5) + .12 * vnoise(ground * 2.6) * (1. - smoothstep(.1, .6, ppu));
    } else if (st == S_surf) {
        float curl = vnoise(vec2(uv.x * .11, 7)) * .7 + vnoise(vec2(uv.x * .6, t * .2)) * .12, run = fract(uv.y * 1.6 + t * .06 + curl);
        float crest = smoothstep(.72, .9, run) * (1. - smoothstep(.93, 1., run)) * (1. - smoothstep(.5, .95, uv.y));
        float rim = 1. - smoothstep(.02, .1, abs(uv.y - .1 - .07 * sin(t * .4 + curl * 9.)));
        base = mix(base * (.75 + .4 * vnoise(ground * .8 + t * .5)), vec3(.86), clamp(crest + rim * .8, 0., 1.));
        glow += mix(f.fog.rgb, f.sky.rgb, .4) * .16;
        mirror = .3;
    } else if (st == S_waves) {
        float a = uv.y * 3. + .42 * sin(uv.x * 1.9), k = fract(a), soft = w.y * 3. + w.x * .8;
        base = mix(mix(vec3(.035), vec3(.66), smoothstep(-soft, soft, min(k, 1. - k) - .25)), vec3(.33), smoothstep(.35, .9, soft));
    } else if (st == S_neon) { glow += oColor * (.12 + 2.6 * night);
    } else if (st == S_flood) { glow += oColor * .42 * night; base *= .92 + .1 * vnoise(oWorld.xy * 1.3 + oWorld.z);
    } else if (st == S_beacon) { glow += vec3(1, .02, .01) * (.25 + 7. * pow(.5 + .5 * sin(t * 2.4 + oWorld.x), 8.)) * (.25 + night);
    } else if (st == S_leaf || st == S_flower) {
        base *= mix(.68 + .6 * hash3(floor(oWorld * 5.)), .97, smoothstep(.1, .35, ppu)) * (.72 + .28 * N.y);
        if (st == S_leaf) glow += base * f.sunColor.rgb * .12 * sh * max(dot(-N, f.sun.xyz) + .4, 0.);
    } else if (st == S_head) { base = vec3(.5); glow += vec3(1, .92, .75) * 5. * night;
    } else if (st == S_tail) { base = vec3(.3, .01, .01); glow += vec3(1, .03, .01) * (night * 2. + oAux * (.8 + 2.4 * night));
    } else if (st == S_signal) { glow += oColor * 2.4;
    } else if (st == S_lantern) { glow += oColor * (.1 + 2.4 * night);
    } else if (st == S_jet) { base = vec3(.8); glow += mix(vec3(.25), .5 + .5 * cos(t * .5 + vec3(0, 2, 4) + oWorld.x * .3), night * .8) * (.3 + night);
    } else if (st == S_stripe) { base = mix(base, vec3(.8, .78, .72), mix(step(.5, fract(uv.x * 2.)), .5, smoothstep(.2, .6, wideX * 2.)));
    } else if (st == S_seats) { base *= mix(.68 + .5 * step(.4, q.y), .95, far) * (.9 + .2 * step(.5, hash2(cell * .5)));
    } else if (st == S_flag) {
        base = fmod(floor(uv.y * 13.), 2.) < .5 ? vec3(.03) : vec3(.85);
        if (uv.x < .36 && uv.y > .54) base = length((uv - vec2(.18, .77)) * vec2(1.5, 1)) < .13 ? vec3(.8) : vec3(.6, .02, .03);
    }

#ifdef ART
    bool own = st == S_sheet || st == S_paper;
    vec4 cover = own ? vec4(oMeta.y, 1, 1, 1) : covers[st];
    vec2 p = tileAt(st, uv, N, oWorld, cover.yz);
    p.y = -p.y;
    // The size of a pixel on a tile is only known out here, before the branches.
    vec3 tile = vec3(p, floor(max(cover.x, 0.)));
    vec4 shining = texture(shine, tile, -.5), painted = texture(sheet, tile, -.5);
    vec2 span = fwidth(p), ux = dFdx(uv), uy = dFdy(uv);
    if (st == S_sprite) {
        vec4 x = textureGrad(sprites, vec3(uv, oMeta.y), ux, uy);
        if (x.a < .3) discard;
        base = pow(x.rgb, vec3(2.2)) * (x.a > .55 && x.a < .85 ? oColor : vec3(1));
        if (x.a < .55) glow += base * (.5 + 2. * night);
    } else if (cover.x >= 0.) {
        base = pow(painted.rgb, vec3(2.2)) * (own ? oColor : mix(vec3(1), oColor * 1.6, cover.w));
        // Some windows light up at night, and some change during the day.
        float turn = own ? float(oMeta.z) : seed, at = hash3(vec3(floor(p), shining.b * 91. + turn));
        float whole = smoothstep(.25, .7, max(span.x, span.y)), chance = f.lit.x * (.7 + .6 * hash1(turn * 3. + 1.));
        float on = mix(step(fract(at + floor(f.lap.x * 4. + at * 7.) * .37), chance), f.lit.x * .8, whole);
        paneAverage = 0.;
        mirror = N.y > .7 ? mirror : 0.;
        glow = mix(vec3(1, .50, .16), vec3(1, .78, .44), at) * on * shining.r * night * 1.1 * guise.shade.y + base * shining.g * (.5 + 2.6 * night);
    }
    if (guise.ruin.x > 0. && !own && st != S_sprite && oWorld.y > 1.5 && st != S_leaf) {
        vec3 at = oWorld / guise.ruin.y;
        float hole = vnoise(at.xy + at.zz * .7) * .6 + vnoise(at.zy * 1.9 + at.xx) * .4;
        if (hole < guise.ruin.x * smoothstep(1., 9., oWorld.y)) discard;
        if (!gl_FrontFacing) base *= .3;
    }
    if (st == S_water || st == S_pool) base = mix(base, guise.water.rgb * clamp(luma(base) / max(luma(oColor), .01), .35, 1.9), guise.water.a);
    if (guise.pattern.w > 0. && st == S_asphalt) {
        // Engraved streets are ink with a dot of paper on every other line.
        ivec2 c = ivec2(floor(gl_FragCoord.xy) + f.drift.zw);
        base = vec3((c.y & 1) == 0 && ((c.x + (c.y & 2) * 2) & 7) == 0 ? .9 : .01);
        glow = base * night * .6;
    }
    if (st == S_asphalt || st == S_paving || st == S_paulista) mirror = max(mirror, guise.pattern.z);
#endif

    if (paneAverage > 0.) {
        if (office) { lit = f.lit.y; warm = mix(warm, vec3(.95, .95, .9), .5); }
        float mask = mix(pane, paneAverage, far);
        vec3 g = glassAt(N, mix(r, .5, far), sh);
        if (st == S_holes) g = warm.g < .3 ? vec3(.2, .02, .015) * (f.sky.rgb + f.sunColor.rgb * .2 * sh) : vec3(.012);
        float chance = lit * (office ? .4 + .75 * hash1(cell.y + seed) : .75 + .5 * hash1(seed * 3.));
        float on = mix(step(hash3(vec3(cell, seed + fmod(floor(f.lap.x * 4. + r * 7.), 4.))), chance), lit * .8, far);
        if (r2 > .62 && !office && st != S_holes) g = mix(g, vec3(.5, .46, .4) * (f.sky.rgb * .5 + f.sunColor.rgb * sh * .16), .42 * (1. - far));
        base *= 1. - mask;
        glow += (g + warm * on * (.55 + .6 * r2) * 1.2 * night) * mask;
    }

    float y = max(oWorld.y, 0.);
    vec2 map = ground / 700. + .5;
    float tall = textureLod(heights, map + N.xz * 1.6 / 700., 0.).r;
    float open = 1. - .62 * saturate((tall - y) / (.55 * tall + 3.));
    float contact = N.y > .5 ? 1. : .78 + .22 * smoothstep(0., 1.2, y);
    float cloud = mix(1., smoothstep(.36, .6, texture(noise, ground / 420. + vec2(f.lap.x, 0)).r), .5);
    vec3 ambient = mix(f.ground.rgb, f.sky.rgb, N.y * .5 + .5) * (1. + .16 * N.x - .1 * N.z) * open * contact;
    vec3 lamp = textureLod(lamps, map + N.xz * 1.5 / 700., 0.).rgb * exp(-y * .3) * night * (N.y > .5 ? 1.3 : .95);
    vec3 light = ambient + f.sunColor.rgb * max(dot(n, f.sun.xyz), 0.) * sh * cloud + lamp;
#ifdef ART
    if (guise.shade.x > 0.) {
        float l = luma(light), k = guise.shade.x * 1.4;
        light *= max(.5, floor(sqrt(l) * k + .5)) / k / max(sqrt(l), .01);
    }
    if (guise.flame.a > 0.) {
        // One of sixteen levels per tile, counted from the middle of the view.
        vec2 tile = floor(ground / 2.) * 2. + 1. - f.lap.zw;
        float wide = f.size.w * 1.15, k = floor((1. - smoothstep(wide * .12, wide, length(tile))) * 15. + .5) / 15.;
        k *= .94 + .06 * hash1(floor(t * 5.));
        light = light * mix(1., .5 + .5 * k, guise.flame.a) + guise.flame.rgb * k * k * guise.flame.a * (.55 + .45 * N.y) * open * exp(-y * .035);
        glow *= mix(1., .35 + .65 * k, guise.flame.a);
    }
#endif
    vec3 color = base * light + glow;
    if (N.y > .6 && st != S_water) color *= 1. - .3 * garoa * (st == S_asphalt ? 1.2 : .5);

    float drift = texture(noise, ground / 300. + vec2(f.lap.x, 0)).r;
    float edge = length(max(abs(ground - vec2(0, 5)) - f.haze.zw, 0.)) + (drift - .5) * 36.;
    float mist = f.lit.z * (exp(-y * .075) * (.35 + 1.1 * smoothstep(.35, .7, drift)) + .15);
    float rise = smoothstep(5., 26., y) * .5;
    float haze = 1. - (1. - smoothstep(f.haze.x, f.haze.y, edge) * (1. - rise)) * (1. - clamp(mist, 0., .92));
    outColor = vec4(mix(color, f.fog.rgb, haze), 1);
    outNormal = vec4(n * .5 + .5, haze > .9 ? 0. : mirror * (1. - haze));
#ifdef ART
    outAlbedo = vec4(sqrt(saturate(base)), 1. - haze);
#endif
}

// MARK: Light pools

#pragma stage glowVS

layout(location = 5) in vec4 iPlace;
layout(location = 6) in vec4 iShape;
layout(location = 7) in vec4 iColor;
out vec2 oUv;
out vec3 oColor;

void main() {
    vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.;
    float c = cos(iPlace.w), s = sin(iPlace.w);
    vec2 e = q * iShape.xy + vec2(iShape.x, 0);
    vec4 p = f.view * vec4(iPlace.xyz + vec3(c * e.x + s * e.y, 0, -s * e.x + c * e.y), 1);
    gl_Position = vec4(p.x, -p.y, 2. * p.z - p.w, p.w);
    oUv = q;
    oColor = iColor.rgb;
}

#pragma stage glowFS

in vec2 oUv;
in vec3 oColor;
out vec4 outColor;

void main() {
    float x = oUv.x * .5 + .5;
    float a = pow(max(0., 1. - x), 1.4) * smoothstep(0., .08, x) * smoothstep(1., .1, abs(oUv.y) / (.35 + .65 * x));
    outColor = vec4(oColor * a, 0);
}

// MARK: Screen passes

#pragma stage screenVS

out vec2 oUv;

void main() {
    vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
#ifdef SCREEN
    gl_Position = vec4(p * vec2(2, -2) + vec2(-1, 1), 0, 1);
#else
    gl_Position = vec4(p * 2. - 1., 0, 1);
#endif
    oUv = p;
}

#pragma stage occlusionFS

in vec2 oUv;
uniform sampler2D depth, normals;
out vec4 outColor;

void main() {
    outColor = vec4(0);
    if (beyond(gl_FragCoord.xy, f.area, 6.)) return;
    float d = depthAt(depth, oUv);
    vec3 N = textureLod(normals, oUv, 0.).xyz * 2. - 1.;
    vec3 n = vec3(dot(N, f.right.xyz), dot(N, f.up.xyz), dot(N, f.fwd.xyz));
    float a = 6.2831 * fract(52.9829 * fract(dot(gl_FragCoord.xy + f.drift.zw, vec2(.06711, .00584))));
    const float radius = 2.4;
    vec2 cell = 2. * f.size.zw / f.size.xy;
    float sum = 0.;
    for (int i = 0; i < 12; i++) {
        float k = (float(i) + .5) / 12., z = 1. - k * .9, t = a + float(i) * 2.39996;
        vec3 s = vec3(vec2(cos(t), sin(t)) * sqrt(1. - z * z), -z);
        if (dot(s, n) < 0.) s = -s;
        s *= radius * (.15 + .85 * fract(k * 7.31));
        if (art) s.xy = round(s.xy / cell) * cell;
        float gap = d + s.z - depthAt(depth, oUv + s.xy * vec2(.5, -.5) / f.size.zw);
        sum += (art ? smoothstep(.02, .2, gap) : step(.06, gap)) * smoothstep(radius * 3., radius, gap);
    }
    outColor = vec4(1. - sum / 12., d, 0, 1);
}

/// Screen-space reflections for water and wet ground, premultiplied by coverage.
#pragma stage mirrorFS

in vec2 oUv;
uniform sampler2D scene, normals, depth;
out vec4 outColor;

void main() {
    outColor = vec4(0);
    if (beyond(gl_FragCoord.xy, f.area, 6.)) return;
    vec4 g = textureLod(normals, oUv, 0.);
    if (g.a < .02) return;
    float d = depthAt(depth, oUv), jitter = hash2(gl_FragCoord.xy + f.drift.zw);
    vec3 N = g.xyz * 2. - 1., R = reflect(f.fwd.xyz, normalize(vec3(N.x, 1, N.z)));
    vec3 q = vec3(dot(R, f.right.xyz), dot(R, f.up.xyz), dot(R, f.fwd.xyz));
    for (int i = 0; i < 30; i++) {
        float t = .2 + (float(i) + jitter) * (.24 + float(i) * .032);
        vec2 e = oUv + q.xy * t * vec2(.5, -.5) / f.size.zw;
        if (any(lessThan(e, vec2(0))) || any(greaterThan(e, vec2(1)))) break;
        float gap = d + q.z * t - depthAt(depth, e);
        if (gap > .08 && gap < .9 + t * .1) {
            outColor = vec4(min(textureLod(scene, e, 0.).rgb, 5.), 1) * (1. - smoothstep(6., 28., t));
            return;
        }
    }
}

#pragma stage compositeFS

in vec2 oUv;
uniform sampler2D scene, normals, depth, occlusion, mirror;
#ifdef ART
uniform sampler2D bounce, albedo;
layout(std140) uniform Guises { Guise guise; };
#endif
out vec4 outColor;

#ifdef ART
/// Bounced light of a pixel, taken from the neighbours that lie on the same surface.
vec3 bounced(ivec2 p, vec3 N, float d) {
    vec3 sum = vec3(0);
    float total = 0.;
    for (int y = 0; y <= (p.y & 1); y++) for (int x = 0; x <= (p.x & 1); x++) {
        ivec2 q = min(p / 2 + ivec2(x, y), textureSize(bounce, 0) - 1);
        vec3 M = texelFetch(normals, q * 2, 0).xyz * 2. - 1.;
        float k = (pow(saturate(dot(M, N)), 8.) + .001) / (.05 + abs((texelFetch(depth, q * 2, 0).r * 2. - 1.) * f.lit.w - d));
        sum += texelFetch(bounce, q, 0).rgb * k;
        total += k;
    }
    return sum / total;
}
#endif

vec3 normalAt(vec2 uv) { return textureLod(normals, uv, 0.).xyz; }

void main() {
    vec2 uv = oUv;
    vec3 color = textureLod(scene, uv, 0.).rgb;
    // Out there only the bloom looks at it.
    outColor = vec4(color, 0);
    if (beyond(gl_FragCoord.xy, f.area, 0.)) return;
    vec4 g = textureLod(normals, uv, 0.);
    vec3 N = g.xyz * 2. - 1.;
    float d = depthAt(depth, uv);

    float open = 0., total = 0.;
    vec2 ot = 1. / vec2(textureSize(occlusion, 0));
    for (int y = -1; y <= 2; y++) for (int x = -1; x <= 2; x++) {
        vec2 s = textureLod(occlusion, uv + (vec2(x, y) - (art ? 0. : .5)) * ot, 0.).rg;
        float k = 1. / (.05 + abs(s.y - d));
        open += s.x * k;
        total += k;
    }
    open /= total;
#ifdef ART
    vec4 a = textureLod(albedo, uv, 0.);
    color += a.rgb * a.rgb * a.a * bounced(ivec2(gl_FragCoord.xy), N, d) * f.screen.w * guise.line.w;
#endif

    if (g.a > .02) {
        vec2 mt = 1. / vec2(textureSize(mirror, 0));
        vec4 sum = vec4(0);
        float weight = 0.;
        for (int y = -4; y <= 4; y++) for (int x = -1; x <= 1; x++) {
            float k = exp(-float(y * y) * .11 - float(x * x) * .5);
            sum += textureLod(mirror, uv + vec2(x, y) * mt, 0.) * k;
            weight += k;
        }
        sum /= weight;
        color = color * (1. - sum.a * g.a * .85) + sum.rgb * g.a * .85;
    }

    vec2 t = f.look.x / f.size.xy;
    float dl = depthAt(depth, uv - vec2(t.x, 0)), dr = depthAt(depth, uv + vec2(t.x, 0));
    float du = depthAt(depth, uv - vec2(0, t.y)), db = depthAt(depth, uv + vec2(0, t.y));
    float curve = max(dl + dr - 2. * d, du + db - 2. * d);
    float bend = max(length(normalAt(uv - vec2(t.x, 0)) - normalAt(uv + vec2(t.x, 0))), length(normalAt(uv - vec2(0, t.y)) - normalAt(uv + vec2(0, t.y))));
    float ink = smoothstep(.35, 1.1, curve), crease = smoothstep(.25, .6, bend) * (1. - ink);
    float clear = 1. - saturate(1. - length(color - f.fog.rgb) * 5.);
#ifdef ART
    color *= mix(1., mix(.34, 1., open), guise.line.z * clear);
    color = mix(color, guise.ink.rgb, guise.ink.a * max(f.look.y, guise.ink.a - .3) * ink * clear);
    color *= 1. + f.look.y * guise.line.x * crease * clear;
    outColor = vec4(color, max(ink, crease * .55) * clear * max(f.look.y, guise.line.y * .7));
#else
    color *= mix(1., mix(.34, 1., open), .85 * clear);
    color *= 1. - f.look.y * .72 * ink * clear;
    color *= 1. + f.look.y * .3 * crease * clear;
    outColor = vec4(color, 1);
#endif
}

#pragma stage downFS

in vec2 oUv;
uniform sampler2D source;
out vec4 outColor;

void main() {
    vec2 t = 1. / vec2(textureSize(source, 0));
    vec4 a = textureLod(source, oUv, 0.) * 4.;
    a += textureLod(source, oUv + t, 0.) + textureLod(source, oUv - t, 0.);
    a += textureLod(source, oUv + vec2(t.x, -t.y), 0.) + textureLod(source, oUv + vec2(-t.x, t.y), 0.);
    outColor = min(a / 8., 24.);
}

#pragma stage upFS

in vec2 oUv;
uniform sampler2D source, base;
out vec4 outColor;

void main() {
    vec2 t = 1. / vec2(textureSize(source, 0));
    vec4 a = vec4(0);
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) a += textureLod(source, oUv + vec2(x, y) * t, 0.) * float((2 - abs(x)) * (2 - abs(y)));
    outColor = mix(textureLod(base, oUv, 0.), a / 16., .62);
}

#pragma stage grading

/// Khronos PBR Neutral keeps painted colors close to their source.
vec3 neutral(vec3 c) {
    float x = min(c.r, min(c.g, c.b)), o = x < .08 ? x - 6.25 * x * x : .04;
    c -= o;
    float p = max(c.r, max(c.g, c.b));
    if (p < .76) return c;
    float q = 1. - .0576 / (p + .24 - .76);
    c *= q / p;
    return mix(c, vec3(q), 1. - 1. / (.15 * (p - q) + 1.));
}

#pragma stage finishFS grading

in vec2 oUv;
uniform sampler2D scene, bloom, caption;
out vec4 outColor;

float drizzle(vec2 p, float scale, float speed, float t) {
    p *= scale;
    p.x += p.y * .16;
    float column = floor(p.x), h = hash2(vec2(column, scale)), y = -p.y * .12 + t * speed * (.8 + .4 * h) + h * 9.;
    float k = 1. - fract(y), id = hash2(vec2(column, floor(y)) + scale);
    return smoothstep(.06, 0., abs(fract(p.x) - .5 + (id - .5) * .6)) * smoothstep(0., .05, k) * smoothstep(.2 + .2 * id, .05, k) * step(.55, id);
}

void main() {
    vec2 uv = oUv, px = uv * f.size.xy;
    float t = f.clock.x, night = f.clock.z, garoa = f.clock.w;
    vec3 color = textureLod(scene, uv, 0.).rgb;
    float blur = f.look.z * pow(smoothstep(.14, .64, abs(uv.y - .5)), 1.3) * f.size.y * .011;
    if (blur > .4) {
        float a0 = hash2(px);
        float weight = 1.;
        for (int i = 0; i < 28; i++) {
            float a = float(i) * 2.39996 + a0, q = sqrt((float(i) + .5) / 28.) * blur;
            color += min(textureLod(scene, uv + vec2(cos(a), sin(a)) * q / f.size.xy, 0.).rgb, 9.);
            weight += 1.;
        }
        color /= weight;
    }
    color = mix(color, textureLod(bloom, uv, 0.).rgb, f.post.x);
    if (garoa > 0.) {
        vec2 p = (px + f.drift.xy) / f.size.y;
        float d = drizzle(p, 90., 2.6, t) + .7 * drizzle(p + 3.1, 150., 2.1, t) + .5 * drizzle(p + 7.7, 230., 1.7, t);
        color += d * garoa * mix(vec3(.2, .22, .24), vec3(.07, .07, .08), night);
    }
    vec2 q = uv - .5;
    q.x *= min(f.size.x / f.size.y, 1.4) * .8;
    color *= 1. - .34 * smoothstep(.3, 1., length(q));
    color = neutral(color * f.look.w);
    float l = luma(color);
    color = mix(vec3(l), color, 1.1 - .25 * garoa) + vec3(.006, .004, .016) * (1. - l);
    color = pow(max(color, 0.), vec3(1. / 2.2));
    color = mix(color, color * color * (3. - 2. * color), .22);
    color += (hash2(px + fract(f.post.z * .618) * 977.) - .5) * .022;
    color *= f.post.y;
    if (f.post.w > 0.) {
        vec2 c = (px - f.caption.xy) / f.caption.zw;
        if (all(greaterThan(c, vec2(0))) && all(lessThan(c, vec2(1)))) {
            vec4 k = textureLod(caption, c, 0.);
            color = mix(color, k.rgb / max(k.a, .001), k.a * f.post.w);
        }
    }
    outColor = vec4(saturate(color), 1);
}

// MARK: Pixel art

/// Light that windows, signs and sunlit walls throw on the surfaces around them, for one in four pixels.
#pragma stage bounceFS

uniform sampler2D scene, normals, depth;
out vec4 outColor;

void main() {
    outColor = vec4(0);
    if (beyond(gl_FragCoord.xy * 2., f.area, 6.)) return;
    // The canvas stands still over the city, so whole blocks take turns and the others keep their light.
    ivec2 block = ivec2(gl_FragCoord.xy) / 16;
    if (f.turn.x >= 0. && (block.x & 1) + (block.y & 1) * 2 != int(f.turn.x) && !beyond(gl_FragCoord.xy * 2., f.past, 6.)) discard;
    vec2 here = (floor(gl_FragCoord.xy) * 2. + .5) / f.size.xy;
    float d = depthAt(depth, here);
    vec3 N = normalize(textureLod(normals, here, 0.).xyz * 2. - 1.);
    const float reach = 15.;
    const int count = 64;
    float turn = bayer(ivec2(floor(gl_FragCoord.xy + f.drift.zw / 2.))) * 2.39996, cell = 2. * f.size.z / f.size.x;
    vec3 sum = vec3(0);
    for (int i = 0; i < count; i++) {
        float k = (float(i) + .5) / float(count), r = reach * k * k + cell, a = float(i) * 2.39996 + turn;
        vec2 o = round(vec2(cos(a), sin(a)) * r / cell) * cell, uv = here + o * vec2(.5, -.5) / f.size.zw;
        if (any(lessThan(uv, vec2(0))) || any(greaterThan(uv, vec2(1)))) continue;
        vec3 v = f.right.xyz * o.x + f.up.xyz * o.y + f.fwd.xyz * (depthAt(depth, uv) - d);
        float far = max(length(v), .001);
        vec3 to = v / far;
        float ahead = saturate(dot(N, to));
        if (ahead <= 0.) continue;
        vec3 M = textureLod(normals, uv, 0.).xyz * 2. - 1.;
        float seen = ahead * saturate(dot(M, -to) * 1.2 + .1);
        if (seen <= 0.) continue;
        float area = 2. * PI * r * 2. * reach * k / float(count) / max(.3, abs(dot(M, f.fwd.xyz)));
        float spread = sqrt(area) / cell;
        sum += min(textureLod(scene, uv, log2(max(1., spread * .7))).rgb, 6.) * seen * min(.6, area / (PI * far * far));
    }
    outColor = vec4(sum, 1);
}

#pragma stage graded grading

layout(std140) uniform Guises { Guise guise; };

/// Exposure, colour and contrast of a style, in sRGB.
vec3 graded(vec3 color) {
    color = neutral(color * f.look.w * guise.grade.x);
    float l = luma(color);
    color = max(mix(vec3(l), color, guise.grade.z - .2 * f.clock.w), 0.) * guise.tint.rgb + vec3(.006, .004, .016) * (1. - l) + guise.tint.a;
    color = pow(max(color, 0.), vec3(1. / 2.2));
    return saturate(mix(color, color * color * (3. - 2. * color), guise.grade.y));
}

/// Picks the bright colour that shares each block of eight by eight art pixels with black.
#pragma stage blocksFS graded

uniform sampler2D scene;
out vec4 outColor;

void main() {
    outColor = vec4(0);
    if (guise.display.w <= 0.) return;
    ivec2 corner = ivec2(gl_FragCoord.xy) * 8;
    vec3 sum = vec3(0);
    float peak = 0.;
    for (int y = 0; y < 8; y++) for (int x = 0; x < 8; x++) {
        vec3 c = graded(texelFetch(scene, corner + ivec2(x, y), 0).rgb);
        float top = max(c.r, max(c.g, c.b)), low = min(c.r, min(c.g, c.b));
        sum += c * (top * top + .02) * (.12 + (top - low) * 2.2);
        peak += top / 64.;
    }
    float top = max(sum.r, max(sum.g, sum.b));
    vec3 ink = step(.58, sum / max(top, 1e-4));
    outColor = vec4(ink * (peak > .42 ? 1. : .845), 1);
}

/// Grades the frame and reduces it to the colours of its style. The dither is anchored to the ground.
#pragma stage reduceFS graded

in vec2 oUv;
uniform sampler2D scene, bloom, blocks, normals;
uniform sampler3D cube;
out vec4 outColor;

float bayer4(ivec2 p) {
    int x = p.x & 3, y = p.y & 3, q = x ^ y;
    return (float((q & 1) << 3 | (y & 1) << 2 | (q & 2) | (y & 2) >> 1) + .5) / 16.;
}

/// Order in which engraved lines appear on a surface: along the ground, down one wall and across the other.
float hatched(ivec2 p, vec3 N) {
    const int period = 5;
    int line = N.y > .6 ? p.y * 2 + p.x : dot(N, f.right.xyz) > 0. ? p.x * 2 : p.y * 2 - p.x;
    int across = N.y > .6 ? p.y * 2 - p.x : p.y * 2 + p.x;
    float a = float(((line >> 1) % period + period) % period), b = float(((across >> 1) % period + period) % period);
    return min(a / 5. * .62 + .06, .62 + b / 5. * .36);
}

void main() {
    vec2 px = gl_FragCoord.xy;
    outColor = vec4(0);
    if (beyond(px, f.area, 0.)) return;
    ivec2 at = ivec2(px);
    float t = f.lap.y, night = f.clock.z, garoa = f.clock.w;
    vec4 source = texelFetch(scene, at, 0);
    vec3 color = mix(source.rgb, textureLod(bloom, oUv, 0.).rgb, saturate(f.post.x * (.8 + garoa * .9) * guise.shade.z));
    float wet = 0.;
    if (garoa > 0.) {
        for (int k = 0; k < 2; k++) {
            vec2 p = floor(px) + f.drift.xy;
            float lane = floor(p.x + p.y * .2 + float(k) * 71.), s = hash2(vec2(lane, float(k) + 5.)), y = p.y / 180. - t * (k == 0 ? 3.1 : 2.2) * (.85 + .3 * s) + s * 17.;
            float id = hash2(vec2(lane, floor(y)) + 11.);
            if (id < garoa * .13 && fract(y) > (k == 0 ? .92 : .955)) wet = max(wet, k == 0 ? 1. : .6);
        }
        color += wet * mix(vec3(.24, .27, .30), vec3(.10, .11, .13), night);
    }
    color = graded(color);
    ivec2 cell = ivec2(floor(px) + f.drift.zw);
    float grid = guise.pattern.x < 3. ? (float((cell.x & 1) ^ (cell.y & 1)) * 2. + float(cell.y & 1) + .5) / 4. : guise.pattern.x < 5. ? bayer4(cell) : bayer(cell);
    grid = mix(grid, hash2(vec2(cell) + .5), guise.pattern.y);
    if (guise.pattern.w > 0.) grid = hatched(cell, texelFetch(normals, at, 0).xyz * 2. - 1.);
    if (guise.line.y > 0.) {
        // Line art: every pixel is ink or paper, and edges take whichever stands out.
        float l = max(luma(color), max(color.r, max(color.g, color.b)) * .72);
        bool on = l + (grid - .5) * guise.grade.w > .47 || wet > .8;
        if (source.a > .45) on = l < .4;
        if (guise.display.w > 0.) { outColor = vec4(on ? texelFetch(blocks, at / 8, 0).rgb : vec3(0), 1); return; }
        color = vec3(on);
    } else {
        float top = max(color.r, max(color.g, color.b));
        color = saturate(color + (grid - .5) * guise.grade.w * mix(.6, 1.15, top));
    }
    float n = float(textureSize(cube, 0).x);
    outColor = vec4(textureLod(cube, (color * (n - 1.) + .5) / n, 0.).rgb, 1);
}

/// Puts the picture on the screen, dissolves between layers and adds tube and captions.
#pragma stage screenFS

in vec2 oUv;
uniform sampler2D picture, near, wide, older, olderNear, olderWide, caption;
uniform sampler3D cube;
layout(std140) uniform Guises { Guise guises[2]; };
layout(std140) uniform Placing { vec4 front, back, blend; } place;
out vec4 outColor;

/// Enlarges one layer. Only the seam between two art pixels is blended, over a single output pixel.
vec3 enlarged(vec2 px, vec4 place, sampler2D picture, sampler2D near, sampler2D wide, Guise g) {
    float s = place.x, tube = f.screen.z;
    vec2 size = vec2(textureSize(picture, 0)), at = px / s + place.yz, e = fract(at);
    vec2 p = at - .5, i = floor(p), k = saturate((fract(p) - .5) * max(s, 1.) + .5);
    vec3 o = vec3(0);
    for (int y = 0; y < 2; y++) for (int x = 0; x < 2; x++) {
        float w = (x == 1 ? k.x : 1. - k.x) * (y == 1 ? k.y : 1. - k.y);
        o += w * pow(texelFetch(picture, ivec2(clamp(i + vec2(x, y), vec2(0), size - 1.)), 0).rgb, vec3(2.2));
    }
    vec3 halo = max(textureLod(near, at / size, 0.).rgb * .5 + textureLod(wide, at / size, 0.).rgb * .5 - .25, 0.) * f.look.w * mix(.10, .34, f.clock.z) * g.shade.w;
    if (g.display.x > 0.) {
        vec2 edge = min(e, 1. - e) * s;
        o *= 1. - g.display.x * smoothstep(2., 3.5, s) * (1. - smoothstep(.3, 1.1, min(edge.x, edge.y)));
    }
    o *= 1. - g.display.y * smoothstep(2., 3.5, s) * step(.5, e.y);
    if (tube > 0.) {
        // Lines and stripes fade before they get as narrow as the pixels of the screen.
        float third = floor(e.x * 3.), beam = 0.;
        for (int i = -1; i <= 1; i++) beam += pow(max(0., sin(fract(e.y + float(i) / (3. * s)) * PI)), 1.3) / 3.;
        vec3 mask = mix(vec3(1), vec3(third == 0. ? 1.35 : .82, third == 1. ? 1.35 : .82, third == 2. ? 1.35 : .82), .75 * tube * smoothstep(4.5, 7., s));
        o *= mix(1., .55 + .75 * beam, tube * smoothstep(1.2, 3., s)) * mask * 1.08;
        halo *= 1.5;
    }
    return o + halo * (1. - o * .6);
}

void main() {
    vec2 uv = oUv, here = vec2(gl_FragCoord.x, f.screen.y - gl_FragCoord.y);
    float tube = f.screen.z;
    if (tube > 0.) {
        vec2 q = uv * 2. - 1.;
        q *= 1. + vec2(q.y * q.y, q.x * q.x) * vec2(.018, .026) * tube;
        uv = q * .5 + .5;
        if (any(lessThan(uv, vec2(0))) || any(greaterThan(uv, vec2(1)))) { outColor = vec4(0, 0, 0, 1); return; }
    }
    vec2 px = tube > 0. ? uv * f.screen.xy : here;
    vec3 o;
    if (place.blend.x < 1. && bayer(ivec2(px / max(place.front.x, place.back.x))) > place.blend.x) o = enlarged(px, place.back, older, olderNear, olderWide, guises[1]);
    else o = enlarged(px, place.front, picture, near, wide, guises[0]);
    if (f.post.w > 0.) {
        vec2 c = (px - f.caption.xy) / place.blend.y, size = f.caption.zw / place.blend.y;
        if (all(greaterThan(c, vec2(0))) && all(lessThan(c, size))) {
            vec4 k = texelFetch(caption, ivec2(c), 0);
            float n = float(textureSize(cube, 0).x), shown = k.a * step(bayer(ivec2(c)), f.post.w);
            o = mix(o, pow(textureLod(cube, (k.rgb / max(k.a, .001) * (n - 1.) + .5) / n, 0.).rgb, vec3(2.2)), shown);
        }
    }
    vec2 v = oUv * 2. - 1.;
    o *= 1. - dot(v * v, v * v) * mix(guises[0].display.z, max(.2, guises[0].display.z), tube);
    outColor = vec4(pow(saturate(o), vec3(1. / 2.2)) * f.post.y, 1);
}

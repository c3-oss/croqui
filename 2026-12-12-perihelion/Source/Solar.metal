#include <metal_stdlib>
using namespace metal;
constant float TAU = 6.28318530718;
constant float eye = 5.;
constant float lens = 3.35;

struct Frame {
    float4 size, clock, sound, input;
    float2 camera;
};
struct Screen {
    float4 pos [[position]];
    float2 uv;
};
vertex Screen screenVS(uint id [[vertex_id]]) {
    float2 p = float2(id == 1 ? 2 : 0, id == 2 ? 2 : 0);
    return {float4(p * 2. - 1., 0., 1.), float2(p.x, 1. - p.y)};
}

float2 polar(float a) { return float2(cos(a), sin(a)); }
float2 rot(float2 p, float a) { return p * cos(a) + float2(-p.y, p.x) * sin(a); }
float sq(float x) { return x * x; }
float hash(float2 p) {
    float3 q = fract(p.xyx * float3(.1031, .1030, .0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
float3 random3(uint i) {
    uint3 q = i * uint3(43517u, 97343u, 39821u) + uint3(347u, 715u, 117u);
    q ^= q >> 16u;
    q *= 0x7feb352du;
    q ^= q >> 15u;
    q *= 0x846ca68bu;
    q ^= q >> 16u;
    return float3(q) * 2.32830643654e-10;
}
float cloud(float2 p) {
    float2 i = floor(p), f = fract(p);
    f = f * f * (3. - 2. * f);
    return mix(mix(hash(i), hash(i + float2(1, 0)), f.x), mix(hash(i + float2(0, 1)), hash(i + 1.), f.x),
               f.y);
}
float mist(float2 p) {
    float n = 0., a = .5;
    for (int i = 0; i < 5; ++i) {
        n += cloud(p) * a;
        p = rot(p, .83) * 2.06 + 13.4;
        a *= .5;
    }
    return n;
}

float clockTime(constant Frame &f) { return f.clock.x >= 105. ? f.clock.x - 120. : f.clock.x; }
float3 fire(int act) {
    if (act == 2) return float3(.018, .23, 1.);
    if (act == 3) return float3(.02, .55, 1.);
    if (act == 4) return float3(.88, .95, 1.);
    if (act == 5) return float3(1., .027, .003);
    if (act == 6) return float3(.15, .74, 1.);
    return float3(1., .116, .012);
}
float3 pearl(int act) {
    if (act == 2) return float3(.50, .77, 1.);
    if (act == 3) return float3(.74, .8, 1.);
    if (act == 5) return float3(1., .32, .09);
    if (act == 6) return float3(1., .65, .29);
    return float3(1., .79, .54);
}
float3 ink(constant Frame &f);
float2 parallax(constant Frame &f);
float3 machine(float u, float v, constant Frame &f);
float3 etch(float3 rgb, float2 uv, float3 world, float3 n, float3 view, constant Frame &f);
float2 splitLens(float2 uv, constant Frame &f);
float3 printScreen(float3 rgb, float2 position, constant Frame &f);

float4 project(float3 p, constant Frame &f) {
    p.xy -= parallax(f) * p.z;

    float d = eye - p.z;
    return float4(p.x * lens / f.size.z, p.y * lens, d * 1.001 - .04, d);
}

float3 sculpture(float u, float v, constant Frame &f) {
    float3 p = machine(u, v, f);
    p.yz = rot(p.yz, f.input.y * .42);
    p.xz = rot(p.xz, f.input.x * .55);
    p *= 1. + .28 * f.input.z;
    return p;
}

kernel void generate(constant Frame &f [[buffer(0)]], device float4 *grid [[buffer(1)]],
                     uint2 id [[thread_position_in_grid]]) {
    float2 a = TAU * float2(id) / float2(1024, 256);
    grid[id.y * 1024 + id.x] = float4(sculpture(a.x, a.y, f), 1);
}

struct Sky {
    half4 color [[color(0)]];
    float depth [[depth(any)]];
};
Sky fieldSky(float2 q, constant Frame &f);
fragment Sky atmosphere(Screen in [[stage_in]], constant Frame &f [[buffer(0)]]) {
    float2 q = (in.uv - .5) * float2(f.size.z, -1.) * 2.;
    return fieldSky(q, f);
}

struct Surface {
    float4 pos [[position]];
    float3 world, normal, tangent;
    float2 uv;
};

float3 fetch(device const float4 *grid, uint i, uint j) { return grid[(j & 255) * 1024 + (i & 1023)].xyz; }
vertex Surface weave(uint id [[vertex_id]], constant Frame &f [[buffer(0)]],
                     device const float4 *grid [[buffer(1)]]) {
    uint i = id % 1025, j = id / 1025;
    float2 uv = float2(i, j) / float2(1024, 256);
    bool tunnel = f.clock.z >= 2. && f.clock.z <= 4.;
    if (tunnel) i = min(i, 1023u);
    float3 p = fetch(grid, i, j);
    float3 du =
        fetch(grid, tunnel ? min(i + 1, 1023u) : i + 1, j) - fetch(grid, tunnel && i == 0 ? i : i - 1, j);
    float3 dv = fetch(grid, i, j + 1) - fetch(grid, i, j - 1);
    return {project(p, f), p, normalize(cross(du, dv)), normalize(du), uv};
}

float threadLine(float x, float w) {
    float a = max(.0001, fwidth(x));
    float d = abs(fract(x + .5) - .5);
    return mix(1. - smoothstep(max(.0, w - a * .5), w + a * .5, d), 2. * w, smoothstep(.36, 1., a));
}

fragment half4 iridium(Surface in [[stage_in]], constant Frame &f [[buffer(0)]]) {
    int act = int(f.clock.z);
    float t = clockTime(f), k = f.sound.w;
    float2 uv = in.uv;
    float u = TAU * uv.x, v = TAU * uv.y;
    float3 view = normalize(float3(0, 0, eye) - in.world);
    float3 n = normalize(in.normal);
    float3 tangent = normalize(in.tangent);
    float3 crosswise = normalize(cross(n, tangent));
    bool eclipse = act == 0 || act == 7;
    float grain = uv.y * (eclipse ? 166. : 122.) + .38 * sin(3. * u + 4. * v - t * .9);
    float ribs = threadLine(grain, .18);
    float cord = threadLine(uv.y * 19. + .17 * sin(4. * u + t * .6), .038);
    float glint = threadLine(uv.y * 7. + .13 * cos(4. * u + v + t * .65) + .042 * t, .012);
    float weave = sin(5. * v + u * 3. - t * .61) + .41 * cos(7. * v - u * 2. + t * .42);
    float width = saturate(1. - fwidth(grain) * 1.35);
    n = normalize(n + .116 * crosswise * (sin(TAU * grain) * width + .31 * cos(22. * v + u)));
    n *= dot(view, n) > 0. ? 1. : -1.;
    float3 reflectDir = reflect(-view, n);
    float fresnel = pow(saturate(1. - dot(n, view)), 3.);
    float3 A = fire(act), B = pearl(act);
    float3 key = normalize(float3(-.65, .83, .19));
    float3 rim = normalize(float3(.76, -.29, -.45));
    float spot = dot(reflectDir, key);
    float shine = exp((spot - 1.) * 24.) * .72 + exp((spot - 1.) * 120.) * 2.1;
    float fall = smoothstep(-.51, .1, reflectDir.y);
    float strip = exp(-abs(reflectDir.y - .52) * 19.);
    float strip2 = exp(-abs(reflectDir.x + .4 * reflectDir.z - .27) * 37.);
    float hot = exp((dot(reflectDir, rim) - 1.) * 11.) * 2.8;
    float3 steel = mix(float3(.17, .28, .44), float3(.83, .91, 1.), fall);
    if (act == 5) steel = mix(A * .39, B, .41 * fall);
    float3 tint = .57 + .43 * cos(float3(.4, 2.45, 4.6) + weave * 2.1 + dot(n, view) * 5.);
    if (act == 6 || act == 1) steel *= .54 + 1.1 * tint;
    float brushed = pow(saturate(1. - abs(dot(tangent, normalize(key + view)))), 9.);
    float3 rgb = steel * (.018 + .16 * fall * fall + .72 * strip + .34 * brushed + shine);
    rgb += A * (hot + .08 * strip2 + (.05 + .22 * strip2) * fresnel);
    rgb += B * (strip2 * .64 + .27 * fresnel + .19 * brushed);
    float relief = .53 + .47 * sin(17. * v + 2. * u + .4 * t);
    rgb *= .55 + .40 * relief + .15 * k;
    rgb *= .42 + .52 * smoothstep(-.76, .66, weave);
    rgb *= .59 + .82 * ribs + .68 * cord;
    float vein = .5 + .5 * cos(3. * u + 2. * v - t * 1.84);
    float energy = (.22 + 2.1 * sq(vein)) * (.54 + .88 * f.sound.z + .7 * k);
    rgb += A * (.12 * ribs + .33 * cord + 2.5 * glint) * energy;
    rgb += A * pow(saturate(.5 - .5 * weave), 5.) * (.14 + .61 * ribs + .16 * k);
    return half4(half3(etch(rgb, uv, in.world, n, view, f)), 1);
}

struct Dust {
    float4 pos [[position]];
    float diameter [[point_size]];
    half3 rgb;
};
vertex Dust scatter(uint id [[vertex_id]], constant Frame &f [[buffer(0)]]) {
    float3 a = random3(id), b = random3(id + 283201u);
    int act = int(f.clock.z);
    float t = clockTime(f), k = f.sound.w, x = f.clock.w;
    float3 p;
    float energy = act == 7 ? .64 : act == 2 || act == 4 ? .19 : .29;
    float size = .92 + sq(b.z) * 2.4;
    float3 color = mix(ink(f), float3(.86, .96, 1.), b.y * b.y);
    if (id < 210000) {
        float u = TAU * a.x + t * (act == 4 ? .062 : .11) + .15 * sin(2. * a.y + t * .63);
        float v = TAU * a.y + t * .15;
        if (act == 3)
            u = TAU * fract(a.x - .12 * t);
        else
            u = TAU * fract(u / TAU);
        p = sculpture(u, v, f);
        float3 speed = normalize(b * 2. - 1.);
        float spread = .028 + .34 * pow(a.z, 6.) + .085 * f.sound.y * sq(a.z);
        if (act == 7 || act == 0) spread += .62 * (1. - smoothstep(-15., -2., t));
        if (act == 4) spread += .12 * sq(a.z) + .23 * pow(.5 + .5 * sin(3. * u + v - .5 * t), 4.);
        if (act == 5) spread += .31 * k * sq(a.z);
        if (act == 6) spread += .91 * sq(a.z) * smoothstep(.6, 1., x);
        if (act == 2) spread += .41 * sq(a.z) * pow(.5 + .5 * cos(3. * u - t * 1.8), 4.);
        p += spread *
             (speed + .47 * float3(sin(7. * u + t * .56), sin(3. * v + .73 * t), cos(v + 3. * u - t)));
        if (act == 4) {
            color = float3(1.);
            size *= 1.14;
        }
        if (act == 7 || act == 0) energy *= .42 + 1.71 * (1. - smoothstep(-14., -2., t));
        if (act == 3) energy *= smoothstep(0., 4., eye - p.z);
        energy *= .115 + .81 * pow(b.x, 6.);
        if (act == 5) energy *= .68;
        if (act == 2 || act == 6) energy *= .19 + 1.05 * sq(.5 + .5 * cos(2. * u - .25 * TAU * f.clock.y));
    } else {
        float z = fract(a.z + t * (.024 + .006 * b.y));
        p = float3((a.xy - .5) * float2(9., 5.4), 8. * z - 3.92);
        p.xy += .16 * polar(2. * TAU * b.x + .43 * t) + .25 * f.input.xy;
        p.xy = rot(p.xy, t * .024);
        energy = .16 * pow(b.x, 3.) * smoothstep(0., .18, z) * (1. - smoothstep(.88, 1., z));
        if (act == 4) color = float3(.61);
        if (act == 5) energy *= 3.;
        if (act == 3) {
            p.z = 9. * fract(a.z + t * .28) - 4.1;
            energy *= 2.;
        }
    }
    float d = eye - p.z;
    float focus = 1. + min(5., sq((d - 5.) * .71));
    energy *= .46 + .54 * sq(sin(13. * a.z + t * (.9 + b.y * 2.)));
    energy *= (1. + .8 * k + 1.85 * f.sound.z);
    if (b.z > .996) {
        energy *= 4.;
        size *= 1.41;
    }
    float diam = max(1., size * f.size.y / 1080. * focus * clamp(5. / d, .4, 2.));
    return {project(p, f), diam, half3(color * energy / (focus * focus))};
}
fragment half4 spark(Dust in [[stage_in]], float2 pt [[point_coord]]) {
    float2 q = 2. * pt - 1.;
    return half4(in.rgb * half(sq(saturate(1. - dot(q, q)))), 1);
}

constexpr sampler bilinear(coord::normalized, address::clamp_to_edge, filter::linear);
fragment half4 down(Screen in [[stage_in]], texture2d<half> source [[texture(0)]]) {
    float2 d = .83 / float2(source.get_width(), source.get_height());
    half4 sum = source.sample(bilinear, in.uv + d) + source.sample(bilinear, in.uv - d);
    d.x = -d.x;
    sum += source.sample(bilinear, in.uv + d) + source.sample(bilinear, in.uv - d);
    return .25h * sum;
}

fragment half4 develop(Screen in [[stage_in]], constant Frame &f [[buffer(0)]],
                       array<texture2d<half>, 8> image [[texture(0)]]) {
    float2 uv = splitLens(in.uv, f);
    float2 q = uv - .5;
    float r = dot(q, q);
    int act = int(f.clock.z);
    float chroma = (.0017 + .0027 * f.sound.z + .0007 * f.sound.w) * r * 3.;
    if (act == 3) chroma *= 2.;
    float3 rgb = float3(image[0].sample(bilinear, uv).rgb);
    rgb.r = image[0].sample(bilinear, uv + q * chroma).r;
    rgb.b = image[0].sample(bilinear, uv - q * chroma).b;
    float3 halo = 0.;
    for (int i = 1; i < 8; i++) {
        float2 d = .43 / float2(image[i].get_width(), image[i].get_height());
        float3 s = float3(image[i].sample(bilinear, uv + d).rgb + image[i].sample(bilinear, uv - d).rgb);
        d.x = -d.x;
        s += float3(image[i].sample(bilinear, uv + d).rgb + image[i].sample(bilinear, uv - d).rgb);
        halo += s * (.018 + .0035 * float(i));
    }
    rgb += halo * (act == 4 ? .17 : .59);
    if (act == 4) rgb.gb = mix(rgb.gb, rgb.rr, .025);
    if (act != 4) {
        int scene = int(f.clock.y / 16.);
        rgb *= (scene == 15 ? .43 : scene == 3 || scene == 5 || scene == 12 ? .62 : .86);
    }
    rgb *= 1.06 - .87 * r;
    rgb *= 1. + .065 * f.sound.w;
    float3 bright = max(rgb - 1., 0.);
    rgb = max(float3(0.), rgb - .003);
    rgb = rgb * (2.51 * rgb + .03) / (rgb * (2.43 * rgb + .59) + .14);
    if (act == 4) {
        rgb = max(0., float3(.88, .849, .786) - rgb * (1.11 + .07 * r) - .28 * r);
    } else {
        rgb += min(1.45, f.size.w - 1.) * (1. - exp(-bright * .47));
    }
    rgb = printScreen(rgb, in.pos.xy, f);
    float g = hash(in.pos.xy + floor(f.clock.x * 60.) * .786) - .5;
    rgb += g * (.0008 + .023 * sqrt(max(0., dot(rgb, float3(.26, .65, .09)))));
    return half4(half3(clamp(rgb, 0., f.size.w)), 1);
}

int phrase(constant Frame &f) { return min(17, int(f.clock.y / 16.)); }
float ease(float a, float b, float t) { return smoothstep(a, b, t); }
float2 parallax(constant Frame &f) {
    float a = f.clock.y * TAU / 288.;
    return float2(.118 * sin(7. * a) + .031 * sin(19. * a), .091 * sin(5. * a)) * float2(1, .84) +
           f.camera.xy * float2(.164, .119);
}

float3 ink(constant Frame &f) {
    int s = phrase(f);
    if (s == 2 || s == 3) return float3(.42, .16, 1.);
    if (s == 4 || s == 5 || s == 14) return float3(.67, 1., .023);
    if (s == 6 || s == 12 || s == 13) return float3(.024, .28, 1.);
    if (s == 7 || s == 15 || s == 16) return float3(.42, .85, 1.);
    if (s == 9) return float3(1.);
    if (s == 11) return float3(1., .13, .003);
    return float3(1., .028, .008);
}

float polygon(float angle, float sides) {
    float halfSector = TAU / (2. * sides);
    return cos(halfSector) / cos((2. * fract(angle * sides / TAU + .5) - 1.) * halfSector);
}

float3 machine(float u, float v, constant Frame &f) {
    int s = phrase(f);
    float b = f.clock.y, t = clockTime(f), k = f.sound.w;
    float p = fract(b / 16.), swing = .5 + .5 * cos(b * TAU / 8.);
    float3 q;
    if (s == 0 || s == 1 || s >= 16) {
        float twist = ease(.1, 5., t);
        float w = v + 3. * u - .81 * t;
        float r = 1.33 + .34 * cos(w) + .116 * sin(7. * u + 1.18 * t) * twist + .033 * k;
        float z = .12 * sin(w) + .084 * cos(3. * w + 5. * u + t);
        z += (.19 + .38 * twist) * sin(2. * u + .82 * t) + .14 * sin(5. * u - t * .75);
        r += .07 * cos(4. * w - t * 1.21);
        q = float3(r * polar(u), z);
        if (s == 1) {
            float bend = .72 * sin(3. * u + t * .82) + .36 * sin(2. * u - t * 1.11);
            q.x *= 1.27;
            q.y *= .48 + .42 * swing;
            q.z += bend;
            q *= 1. + .56 * ease(.66, 1., p);
        }
        q.yz = rot(q.yz, 1.07 + .58 * sin(.64 * t));
        q.xy = rot(q.xy, .35 + .29 * t);
        if (t < 0.) {
            float h = 1. - ease(-12., -.4, t);
            float3 spring =
                float3((.74 + .36 * cos(3. * u + t) + .26 * cos(v)) * polar(v + 5. * u + t), 1.27 * sin(u));
            spring.yz = rot(spring.yz, 1.21 + .21 * sin(t));
            spring.xz = rot(spring.xz, .18 * t);
            q = mix(q, spring, h);
        }
    } else if (s == 2 || s == 3) {
        float a = t - 15.;
        float theta = u + .19 * sin(3. * v + .42 * t);
        float r = (.97 + .36 * cos(v) + .08 * sin(6. * v + t)) * polygon(theta, 4.);
        q = float3(r * polar(theta), .52 * sin(v) + .21 * sin(4. * u - a));
        q.xy = rot(q.xy, .5 * a + .37 * sin(4. * u));
        q.xz = rot(q.xz, .59 * a);
        q.yz = rot(q.yz, .34 * a + .34 * sin(4. * v - t));
        q *= (s == 2 ? .59 : .94) + .09 * k;
    } else if (s == 4 || s == 5 || s == 9) {
        float x = (u / TAU - .5) * 6.2;
        float w = v + .53 * t;
        float z = 1.6 * cos(w);
        float y = .36 * sin(2.8 * x + .8 * z + t * 1.72) + .22 * cos(4. * z - t * .92);
        y += (.31 + .33 * k) * cos(4.2 * length(float2(x - .61 * sin(t), z)) + t * 3.);
        q = float3(x, y + .19 * sin(w), z);
        if (s == 4) {
            q.yz = rot(q.yz, -.41 + .27 * cos(.85 * t));
            q.xy = rot(q.xy, .16 * sin(.6 * t));
        } else {
            float h = x * (s == 5 ? 2.4 : 1.19) + t * 1.29;
            q.yz = rot(float2(.92 * sin(w) + .31 * y, .46 * cos(w) + .15 * y), h + .2 * cos(4. * w));
            q.xz = rot(q.xz, .78 * sin(.57 * t));
            q.xy = rot(q.xy, s == 5 ? .82 * sin(.6 * t) : .38 + .33 * cos(t * .63));
        }
    } else if (s >= 6 && s <= 8) {
        float z = u / TAU * 28., a = z + .76 * b;
        float angle = v + .14 * z + t * .34;
        float sides = s == 6 ? 4. : s == 7 ? 3. : 6.;
        float r = (2.08 + .11 * sin(3.5 * a) + .12 * k) * polygon(v, sides);
        r += .072 * sin(8. * v + .69 * a);
        if (s == 8) r += .33 * cos(6. * v + 1.16 * a);
        q = float3(r * polar(angle) + .34 * polar(a * .4) + .21 * polar(a * .72), 4.99 - z);
        q.xy = rot(q.xy, .25 * cos(t * .67) + .052 * z * sin(.63 * t));
    } else if (s == 10 || s == 11) {
        float a = u + .24 * sin(2. * v + t);
        float petal = pow(saturate(.5 + .5 * cos(17. * u + 1.9 * sin(3. * v - t) + t * .77)), 4.);
        float r = .86 + .27 * sin(v) + (.48 + .31 * k) * petal;
        r += .14 * cos(3. * u - 1.34 * t) + .16 * cos(8. * u + 3. * v + t);
        q = float3(r * polar(a), .33 * cos(v) + .51 * sin(5. * u - t) + .14 * cos(4. * v + t));
        q.xy = rot(q.xy, .38 * t);
        q.yz = rot(q.yz, .42 * sin(.98 * t));
        q *= .91 + .092 * sin(t * .73);
    } else {
        float a = t - 90.;
        float angle = u * (s == 12 ? 2. : 3.) + .46 * cos(4. * u + a);
        float r = .83 + .36 * cos(5. * u + a * .6) + .15 * sin(v + 2. * u + a);
        float2 section =
            rot(float2(.54 * cos(v), .068 * sin(v) + .089 * sin(6. * v - 2. * u + t)), 3. * u + a * .8);
        q = float3((r + section.x) * polar(angle), .56 * sin(5. * u + a * .67) + section.y);
        q.xz = rot(q.xz, .69 * a);
        q.yz = rot(q.yz, .82 * cos(.82 * a));
        q.xy = rot(q.xy, .28 * a);
        q *= .83 + .08 * k + .18 * swing;
        if (s == 14) q *= 1.46;
        if (s == 15) q *= 1. - .68 * ease(.35, 1., p);
    }
    return q;
}

Sky fieldSky(float2 q, constant Frame &f) {
    int s = phrase(f);
    float t = clockTime(f), k = f.sound.w;
    float2 uv = q - parallax(f) * .95;
    float r = length(uv);
    float2 unit = uv / max(r, .0001);
    float3 a = ink(f);
    float m = mist(uv * 2.7 + t * .064);
    float3 col = (.005 + .026 * m) * mix(float3(.41, .52, .68), a, .44) * exp(-r * .61);
    float depth = 1.;
    if (s == 0 || s == 1 || s == 9 || s == 10 || s == 11 || s == 17) {
        float rad = .49 + .042 * sin(.61 * t) + .009 * k;
        if (s == 9) rad = .69 - .47 * ease(.6, 1., f.clock.w);
        if (s == 10 || s == 11) rad = .29 + .07 * k;
        if (s == 17) rad *= ease(-7.5, -1., t);
        float2 disc = q - .27 * parallax(f);
        float d = length(disc) - rad;
        float intensity = .45 + .55 * dot(unit, polar(t * .59 + 1.3));
        float flame = mist(unit * 8. + 3. * t * .18 + uv);
        col += a * (.25 + intensity) * (.18 + .74 * flame) * exp(-abs(d) * 5.);
        col += mix(a, float3(1.), .46) * exp(-abs(d) * 294.) * 4.;
        col += float3(.65, .75, 1.) * .17 * exp(-abs(d) * 21.) * sq(intensity);
        if (d < 0.) {
            col *= .002 + .998 * exp(d * 442.);
            depth = 1.001 - .04 / (eye - .48);
        }
        if (s == 9) {
            col = d < 0. ? float3(.018, 2.6, 4.) : float3(.024, .018, .027) * m;
            depth = d < 0. ? 1.001 - .04 / (eye + 2.) : 1.;
        }
    }
    if (s == 2 || s == 3 || s == 4 || s == 5 || (s >= 12 && s <= 16)) {
        float2 place = rot(uv, s == 4 ? .0 : t * .125);
        float2 g = place * float2(10., 10.) + .13 * t;
        float2 cell = abs(fract(g) - .5);
        float dots = 1. - smoothstep(.006, .025, length(cell));
        float trace = threadLine(length(place) * 5.2 + .1 * t, .006);
        float cuts = step(.52, cos(3. * place.x + 2.7 * place.y + t));
        col += a * (.36 * dots + .071 * trace * cuts) * (.35 + .65 * m);
        col += a * .091 * exp(-sq(r - .78) * 4.) * m;
    }
    return {half4(half3(col), 1), depth};
}

float3 etch(float3 rgb, float2 uv, float3 world, float3 n, float3 view, constant Frame &f) {
    int s = phrase(f);
    float t = clockTime(f), u = uv.x * TAU, v = uv.y * TAU, k = f.sound.w;
    float3 accent = ink(f);
    float rim = pow(saturate(1. - abs(dot(n, view))), 3.);
    float3 ice = float3(.8, .87, .94);
    float luma = dot(rgb, float3(.24, .66, .10));
    float groove = threadLine(uv.y * 92. + .22 * cos(4. * u + t * 1.4), .092);
    float spin = .5 + .5 * cos(3. * u + v - .5 * TAU * f.clock.y);
    float mark = threadLine(uv.x * 31. - .37 * t, .041);
    float3 col = ice * (luma * .28 + .32 * groove * rim) + accent * (.49 * rim + .24 * groove) * (.19 + spin);
    if (s == 0 || s == 1 || s >= 16) {
        float holes = sin(3. * u + v + .76 * t) + .41 * cos(8. * u - 3. * v + t);
        if (holes < .05 && groove < .53) discard_fragment();
        if (s == 16 && mark < .69 && groove < .56) discard_fragment();
        col += accent * (.12 + .38 * k) * pow(spin, 5.) + ice * mark * pow(rim, 2.);
        col += accent * groove * pow(spin, 4.) * 1.9;
        if (s == 17) col *= ease(-7.45, -.35, t);
    } else if (s == 2 || s == 3) {
        float matrix = threadLine(uv.y * 11. + .2 * sin(t + u), .018);
        if (s == 2 && matrix < .4 && mark < .4) discard_fragment();
        col = ice * (.21 * luma + .29 * rim) + accent * (matrix * 1.74 + mark * .8);
    } else if (s == 4 || s == 5 || s == 9) {
        float xx = threadLine(uv.x * (s == 9 ? 232. : 123.), s == 9 ? .23 : .069);
        float yy = threadLine(uv.y * 84. + .18 * f.clock.y, .059);
        if (s == 9) {
            if (xx < .58) discard_fragment();
            col = float3(1.37 + rim);
        } else {
            float path = .5 + .5 * cos(1.76 * t + world.x * 2. + world.z);
            if (xx < .41 && yy < .42) discard_fragment();
            col = accent * (.11 + .49 * xx) * (.22 + path) + ice * (.22 * yy + 1.82 * xx * yy);
            col *= .35 + 1.3 * ease(-1.7, 1.7, world.z);
        }
    } else if (s >= 6 && s <= 8) {
        float z = eye - world.z;
        float ring = threadLine(z * .76 + f.clock.y * .65, .024);
        float wire = threadLine(uv.y * (s == 6 ? 24. : s == 7 ? 15. : 36.), .03);
        float fade = 1. - ease(5., 25., z);
        float phase = .5 + .5 * cos(1.13 * z - f.clock.y * TAU * .25);
        col = ice * (.038 * luma + .09 * wire + ring * (.12 + 1.5 * sq(phase)));
        col += accent * (.47 * wire + ring * .69 + .18 * rim) * (.31 + .78 * phase);
        col += float3(1., .04, .004) * mark * pow(phase, 6.);
        col *= .78 * fade;
    } else if (s == 10 || s == 11) {
        if (groove < .53 && cos(11. * u + v - t) < -.24) discard_fragment();
        col =
            accent * (.17 * luma + .64 * spin * groove + .19 * rim + .072) + ice * (mark * rim + .08 * luma);
    } else {
        if (s == 15 && groove < .51 && mark < .49) discard_fragment();
        col = ice * (luma * .51 + spin * .25 * rim) + accent * (.38 * groove + 1.07 * rim) * (.2 + spin);
        if (s == 14) col *= .4;
    }
    return col;
}

struct Shard {
    float4 pos [[position]];
    float3 local, normal;
    float2 material;
};

constant uint corners[36] = {0, 4, 6, 0, 6, 2, 1, 3, 7, 1, 7, 5, 0, 1, 5, 0, 5, 4,
                             2, 6, 7, 2, 7, 3, 0, 2, 3, 0, 3, 1, 4, 5, 7, 4, 7, 6};

vertex Shard parts(uint id [[vertex_id]], uint instance [[instance_id]], constant Frame &f [[buffer(0)]]) {
    int s = phrase(f);
    uint j = corners[id];
    float3 local = 2. * float3(j & 1u, (j >> 1) & 1u, j >> 2) - 1.;
    float3 norm = 0.;
    norm[id / 12] = local[id / 12];
    float3 rand = random3(instance + 14567u);
    float t = clockTime(f), k = f.sound.w, b = f.clock.y;
    float3 c = 0., extent = 0.;
    float2 angle = 0.;
    float alpha = 1., lit = rand.x;
    if (s == 2) {
        uint layer = instance / 12, edge = instance % 12;
        float d = float(layer) / 96.;
        float side = .27 + 1.01 * d;
        float x = edge & 1 ? side : -side, y = edge & 2 ? side : -side;
        if (edge < 4) {
            c = float3(0, x, y);
        } else if (edge < 8) {
            c = float3(x, 0, y);
            angle.x = TAU * .25;
        } else {
            c = float3(x, y, 0);
            angle.y = TAU * .25;
        }
        extent = float3(side, .003 + .003 * k, .004);
        lit = .5 + .5 * cos(TAU * (d * 2.5 - b * .125));
    } else if (s == 3 || s == 12 || s == 13) {
        float arm = floor(float(instance) / 144.);
        float a = (float(instance % 144) / 143. - .5);
        float phase = a * 5.2 + .69 * t + arm * TAU / 8.;
        float r = .79 + .67 * a + .21 * cos(3. * phase + t);
        c = float3(r * polar(phase), a * 2.05);
        extent = float3(.11 + .27 * sq(cos(phase * 2. - t)) + .053 * k, .011, .018);
        angle = float2(phase, a * 2.4 + t * .94);
        lit = .5 + .5 * sin(phase * 3. + t);
        if (s == 13) {
            c.xy *= 1.41;
            c.z *= 2.1;
            extent.x *= .38;
        }
    } else if (s >= 6 && s <= 8) {
        float lane = float(instance % 24);
        float depth = fract(floor(float(instance) / 24.) / 48. - b * .045);
        float phi = lane * TAU / 24. + b * .28 + 3. * depth;
        c = float3((1.04 + .24 * sin(3. * phi)) * polar(phi), 4.78 - depth * 22.);
        extent = float3(.019, .009, .16 + .34 * rand.z);
        angle.x = phi;
        alpha = ease(.01, .1, depth) * (1. - ease(.49, .95, depth));
    } else if (s == 10 || s == 11 || s == 15) {
        float group = float(instance / 144), a = TAU * float(instance % 144) / 144. + t * .46;
        float spike = .5 + .5 * cos(13. * a + 2.24 * t + group);
        float z = (group - 3.5) * .101;
        float r = .95 + sq(spike) * (.16 + .38 * k) + .15 * sin(z * 8. + t);
        float blast = s == 15 ? ease(.32, .98, fract(b / 16.)) : 0.;
        c = float3(r * polar(a), z) + blast * (rand * 2. - 1.) * 3.;
        extent = float3(.14 + .35 * sq(spike) + .12 * k, .009, .04);
        angle = float2(a, .64 * sin(a * 4. + z + t));
        lit = spike;
        alpha = 1. - .96 * blast;
        if (s == 15) extent.yz *= .62;
    } else {
        float layer = floor(float(instance) / 192.);
        float a = TAU * float(instance % 192) / 192. + t * (.16 + layer * .056);
        float r = 1.29 + layer * .197;
        c = float3(r * polar(a), .46 * sin(3. * a + t * .66) + .52 * (layer - 2.5));
        extent = float3(.018 + .125 * pow(rand.y, 5.) + .028 * k, .0037, .005);
        angle.x = a + (layer == 1. ? 1.57 : 0.);
        if (s == 4 || s == 5 || s == 9) {
            c = float3((rand.xy - .5) * float2(8., 3.6), fract(rand.z + t * .1) * 7. - 3.);
            extent = float3(.016 + .078 * rand.y, .0019, .0019);
            angle.x = s == 4 ? 1.57 : .0;
        }
        if (s == 16 || s == 17) alpha = .19 + .81 * ease(-5., -.5, t);
    }
    float3 pt = extent * local;
    pt.xz = rot(pt.xz, angle.y);
    pt.xy = rot(pt.xy, angle.x);
    norm.xz = rot(norm.xz, angle.y);
    norm.xy = rot(norm.xy, angle.x);
    pt += c;
    float spin = f.input.x * .47, roll = f.input.y * .32;
    if (s == 2) {
        float d = float(instance / 12) / 96.;
        spin += .75 * t + d * (1.4 + .83 * sin(.9 * t));
        roll += .51 * t + 1.3 * sin(d * 2. + t * .87);
    } else if (s == 3 || s == 12 || s == 13) {
        roll += 1.35 + .54 * cos(t * .7);
        spin += .46 * sin(t * .9);
    } else if (s == 0 || s == 1 || s >= 16) {
        roll += .61 + .52 * sin(t * .61);
        spin += .32 * cos(t * .5);
    } else if (s == 10 || s == 11 || s == 15)
        roll += .43 * sin(t * .98);
    pt.yz = rot(pt.yz, roll);
    pt.xz = rot(pt.xz, spin);
    norm.yz = rot(norm.yz, roll);
    norm.xz = rot(norm.xz, spin);
    pt *= 1. + .22 * f.input.z;
    return {project(pt, f), local, norm, float2(lit, alpha)};
}

fragment half4 enamel(Shard in [[stage_in]], constant Frame &f [[buffer(0)]]) {
    float3 n = normalize(in.normal);
    float3 p = abs(in.local);
    float bevel = smoothstep(.87, .999, min(max(p.x, p.y), max(min(p.x, p.y), p.z)));
    float shine = pow(abs(dot(n, normalize(float3(.71, .4, .94)))), 16.);
    float lit = in.material.x;
    float active = pow(lit, 7.);
    int s = phrase(f);
    float3 col = float3(.76, .81, .95) * (.009 + shine * .33 + .051 * bevel + active * .62);
    col += ink(f) * (.027 + .24 * bevel + active * .97) * (.37 + lit + f.sound.z);
    if (s == 10 || s == 11 || s == 15) {
        col *= mix(ink(f), float3(1.), .22) * (.33 + .13 * f.sound.w);
        if (s == 15) col *= .37;
    }
    return half4(half3(col * in.material.y), 1);
}

float2 splitLens(float2 uv, constant Frame &f) {
    int s = phrase(f);
    float t = clockTime(f), b = f.clock.y, a = f.size.z;
    float2 q = (uv - .5) * float2(a, 1.);
    if (s == 1 || s == 11 || s == 13 || s == 15) {
        float count = s == 1 ? 3. : s == 11 ? 7. : s == 13 ? 4. : 6.;
        float sector = TAU / count;
        float phi = atan2(q.y, q.x) + .17 * t;
        float ang = abs(fract(phi / sector + .5) - .5) * sector;
        float2 folded = length(q) * polar(ang + .33 * t);
        folded *= .86 + .13 * cos(.75 * t);
        float mixin = s == 1 ? ease(.03, .46, fract(b / 16.)) : 1.;
        q = mix(q, folded, mixin);
    }
    if (s == 5 || s == 14) {
        float w = fract(b / 16.);
        float zoom = ease(.32, .48, w) * (1. - ease(.81, .96, w));
        float2 tiled = abs(fract(q * float2(2., 2.) + .5) - .5) - .25;
        q = mix(q, tiled * 1.4, zoom);
    }
    if (s == 3 || s == 7 || s == 10 || s == 14) {
        float mask = hash(float2(floor(uv.y * 43.), floor(b * 2.)));
        q.x += step(.87, mask) * f.sound.w * (mask - .93) * .45;
    }
    float2 mapped = q / float2(a, 1.) + .5;
    return 1. - abs(1. - abs(mapped));
}

// The threshold lattice stays locked to the display between frames.
float bayer(uint2 p) {
    uint rank = 0;
    for (uint i = 0; i < 3; i++) {
        uint2 bit = (p >> i) & 1u;
        rank = rank * 4u + ((bit.x ^ bit.y) * 2u + bit.y);
    }
    return (float(rank) + .5) / 64.;
}

float3 printScreen(float3 rgb, float2 position, constant Frame &f) {
    int s = phrase(f);
    float y = dot(rgb, float3(.26, .62, .12));
    float screen = 1.;
    float scale = clamp(round(f.size.y / 680.), 1., 5.);
    float v = clamp(y, 0., 1.);
    float tone = sqrt(v);
    float3 hi = max(float3(0.), rgb - 1.);
    float3 base = mix(rgb, float3(y), .07);
    if (s == 9) {
        float2 cell = fract(rot(position, .29) / (scale * 5.)) - .5;
        float dots = 1. - smoothstep(.56 * sqrt(1. - v) - .05, .56 * sqrt(1. - v) + .05, length(cell));
        float red = saturate(rgb.r - rgb.g);
        return mix(mix(float3(.006), float3(.86, .824, .755), 1. - dots), float3(.89, .012, .004), red);
    }
    if (s == 2 || s == 5 || s == 7 || s == 14 || s == 16) {
        float threshold = bayer(uint2(position / scale));
        float levels = s == 14 ? 1. : s == 16 ? 2. : 3.;
        float q = floor(tone * levels + threshold) / levels;
        float3 inked = mix(float3(.64, .7, .84), ink(f), .77) * q * q;
        if (s == 7 || s == 16) inked = float3(.74, .85, 1.) * q * q;
        base = mix(base, inked, s == 14 ? .86 : s == 7 ? .79 : .54) + hi * .26;
    } else if (s == 1 || s == 4 || s == 11 || s == 13) {
        float2 cell = fract(rot(position, -.39) / (4. * scale)) - .5;
        float mask = 1. - smoothstep(.51 * tone - .069, .51 * tone + .069, length(cell));
        base = mix(base, (.56 * ink(f) + .44 * rgb) * mask, s == 4 ? .22 : .42);
    } else {
        screen = .93 + .07 * sin(position.y * TAU / (scale * 2.));
    }
    return max(float3(0.), base * screen);
}

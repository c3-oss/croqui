"""Saint Relay: `tools/heavy blender -b --factory-startup -P forge/relay.py -- great dishes houses yard [ids]`."""
import math, random, resource, sys, traceback; sys.path.insert(0, __file__.rsplit("/", 1)[0])

import bmesh, bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import kit
from kit import box, cyl, lathe, pipe, rgb

MATS = {}


# ---------------------------------------------------------------- surfaces

def mat(name):
    """The surfaces of the hold, made once a run."""
    if name in MATS: return MATS[name]
    tex, pt, w = kit.texture, kit.paint, kit.weather
    def toned(m, amount=0.45):
        p, t = kit.principled(m), kit.Tree(m); a = t.node("Attribute", 2, {"attribute_name": "tone"}); v = t.math("ADD", 1 - amount / 2, t.mul(a, amount))
        t.put(p.inputs["Base Color"], t.mix(1.0, t.source(p.inputs["Base Color"]), t.node("CombineColor", _0=v, _1=v, _2=v), "MULTIPLY")); return m
    make = {
        "concrete": lambda: w2(tex("concrete_wall_006", scale=0.45, tint=(0.62, 0.64, 0.66), bump=1.6), grime=0.5, ash=0.45, streaks=0.25),
        "forms": lambda: w2(tex("concrete_layers_02", scale=0.4, tint=(0.60, 0.61, 0.62), bump=1.8), grime=0.55, ash=0.45, streaks=0.35),
        "stone": lambda: w2(toned(tex("rock_face_03", scale=0.8, tint=(0.50, 0.545, 0.60), bump=2.0), 0.8), grime=0.45, ash=0.42, moss=0.18),
        "mortar": lambda: w2(tex("concrete_wall_004", scale=0.5, tint=(0.30, 0.30, 0.30)), grime=0.6),
        "steel": lambda: w2(tex("metal_plate", scale=0.8, tint=(0.42, 0.43, 0.45)), rust=0.42, grime=0.45, ash=0.3),
        "rust": lambda: w2(tex("rusty_metal_02", scale=0.7, tint=(0.62, 0.60, 0.60)), grime=0.4, ash=0.35),
        "white": lambda: w2(toned(pt("white", rgb("#a7a79e"), vary=0.10), 0.5), rust=0.20, streaks=0.42, grime=0.42, ash=0.12),
        "back": lambda: w2(pt("back", rgb("#6d6f6d"), vary=0.15), rust=0.45, grime=0.5),
        "red": lambda: w2(pt("red", rgb("#7e2f25"), vary=0.2), rust=0.35, grime=0.4, ash=0.3),
        "wood": lambda: w2(tex("wood_planks_grey", scale=0.7, tint=(0.62, 0.58, 0.54)), grime=0.4, ash=0.25),
        "plank": lambda: w2(tex("rough_wood", scale=0.8, tint=(0.55, 0.50, 0.46)), grime=0.4, ash=0.2),
        "fresh_wood": lambda: w2(tex("rough_wood", scale=1.6, tint=(1.0, 0.80, 0.58)), grime=0.25, ash=0.08), "rope": lambda: pt("rope", rgb("#6f6455"), vary=0.2),
        "tin": lambda: w2(tex("box_profile_metal_sheet", scale=0.6, tint=(0.50, 0.53, 0.55)), rust=0.35, grime=0.4, ash=0.35),
        "dark": lambda: pt("dark", rgb("#2c2d2f"), vary=0.2), "rubber": lambda: pt("rubber", rgb("#26272a"), vary=0.1),
        "brass": lambda: w2(toned(pt("brass", rgb("#75603c"), vary=0.4), 0.7), rust=0.15, streaks=0.3, grime=0.6, dust=0.25), "copper": lambda: pt("copper", rgb("#84513a"), vary=0.2),
        "snow": lambda: snow_mat(), "ash": lambda: ash_mat(),
        "tarp": lambda: w2(pt("tarp", rgb("#4a5a5c"), vary=0.12), dust=0.3, grime=0.5, ash=0.3), "canvas": lambda: w2(pt("canvas", rgb("#77684e"), vary=0.12), grime=0.5, ash=0.3),
        "warm": lambda: lit("warm", ("#ffc27a", "#c8691f"), 0.95), "amber": lambda: lit("amber", ("#ffb14d", "#b8590f"), 0.9, 30), "green": lambda: lit("green", ("#a8ffb0", "#1f8a3c"), 0.8, 30),
        "redlight": lambda: lit("redlight", ("#ff6a4a", "#d3140a"), 1.0, 20), "bulb": lambda: pt("bulb", rgb("#ffd9a0"), glow=1.0),
    }
    def w2(m, **k): w(m, seed=len(MATS), **k); return m
    MATS[name] = m = make[name](); m.name = name; return m


def lit(name, colors, power, scale=2.2):
    """A window or a dial with uneven light behind it."""
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    t, p = kit.Tree(m), kit.principled(m); n = t.noise(t.node("TexCoord", 3), scale, 3.0); z = t.noise(t.node("Mapping", Vector=t.node("TexCoord", 3), Scale=(1, 1, 0.05)), 14.0, 2.0)
    p.inputs["Base Color"].default_value = (*rgb(colors[1]), 1); v = t.ramp(t.math("ADD", t.mul(n, 0.65), t.mul(z, 0.35)), 0.38, 0.62)
    t.put(p.inputs["Emission Color"], t.mix(v, (*rgb(colors[1]), 1), (*rgb(colors[0]), 1))); t.put(p.inputs["Emission Strength"], t.mul(t.math("ADD", 0.45, t.mul(v, 0.55)), power)); m["ao"] = 0.4; return m


def snow_mat():
    m = kit.texture("snow_02", scale=0.5, tint=(0.40, 0.41, 0.43), bump=1.4); p, t = kit.principled(m), kit.Tree(m); at = t.node("TexCoord", 3)
    c = t.source(p.inputs["Base Color"]); n = t.noise(at, 1.6, 6.0, 0.7); g = t.noise(at, 60.0, 2.0)
    c = t.mix(t.ramp(n, 0.40, 0.70), c, (0.135, 0.135, 0.14, 1)); c = t.mix(t.mul(t.ramp(g, 0.60, 0.72), 0.7), c, (0.05, 0.05, 0.05, 1)); t.put(p.inputs["Base Color"], c); m["ao"] = 0.6
    bare = t.node("Attribute", 2, {"attribute_name": "bare"}); t.put(p.inputs["Alpha"], t.ramp(t.math("ADD", bare, t.mul(t.math("SUBTRACT", g, 0.5), 0.5)), 0.97, 0.62)); return m


def ash_mat():
    """Dry ash in the open: grain, thin layers, cinders. `bare` lets it run out into the ground, `trough` darkens the ripples."""
    m = kit.texture("snow_02", scale=0.9, tint=(0.74, 0.735, 0.73), bump=2.6); p, t = kit.principled(m), kit.Tree(m); at = t.node("TexCoord", 3)
    a, b, g = t.noise(at, 48.0, 3.0, 0.7), t.noise(at, 110.0, 2.0, 0.7), t.noise(at, 1.9, 7.0, 0.7); trough = t.node("Attribute", 2, {"attribute_name": "trough"})
    layer = t.noise(t.node("Mapping", Vector=at, Scale=(0.5, 0.5, 16)), 1.6, 5.0, 0.7)
    c = t.mix(t.ramp(g, 0.42, 0.66), t.source(p.inputs["Base Color"]), (0.29, 0.284, 0.28, 1)); c = t.mix(t.mul(t.ramp(layer, 0.50, 0.62), 0.45), c, (0.19, 0.18, 0.175, 1)); c = t.mix(t.mul(trough, 0.55), c, (0.13, 0.123, 0.12, 1))
    c = t.mix(1.0, c, t.mix(t.ramp(a, 0.30, 0.70), (0.62, 0.62, 0.62, 1), (1.32, 1.315, 1.31, 1)), "MULTIPLY"); c = t.mix(t.mul(t.ramp(b, 0.60, 0.66), t.ramp(g, 0.44, 0.60)), c, (0.022, 0.020, 0.019, 1)); t.put(p.inputs["Base Color"], c)
    old = t.source(p.inputs["Normal"]); t.put(p.inputs["Normal"], t.node("Bump", Strength=0.45, Distance=0.012, Height=t.math("ADD", a, t.mul(b, 0.5)), Normal=old)); m["ao"] = 0.25
    t.put(p.inputs["Alpha"], t.ramp(t.math("ADD", t.node("Attribute", 2, {"attribute_name": "bare"}), t.mul(t.math("SUBTRACT", a, 0.5), 1.5)), 0.95, 0.62)); return m


CLOTH = ("#7d3a2c", "#8c7440", "#8d877a", "#3f4d63", "#5d6244", "#6b3b4c", "#a08a68", "#4d3d33")
def cloth(i):
    k = f"cloth{i % len(CLOTH)}"
    if k not in MATS: MATS[k] = kit.paint(k, rgb(CLOTH[i % len(CLOTH)]), vary=0.2); kit.weather(MATS[k], grime=0.35, dust=0.25, seed=i)
    return MATS[k]


# ---------------------------------------------------------------- parts

def stones(boxes, rnd, m="stone", name="stones", rough=0.05):
    """Rough blocks, one for each (centre, size, turn), in one mesh with a tone each."""
    n = 4; g = np.linspace(-1, 1, n); v = {}; quads = []
    for ax in range(3):
        for s in (-1, 1):
            for i in range(n - 1):
                for j in range(n - 1):
                    q = []
                    for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        p = [0, 0, 0]; p[ax] = s; p[(ax + 1) % 3] = g[a]; p[(ax + 2) % 3] = g[b]; q.append(v.setdefault(tuple(np.round(p, 4)), len(v)))
                    quads.append(q if s > 0 else q[::-1])
    base = np.array(list(v)); base /= (np.abs(base) ** 7).sum(1, keepdims=True) ** (1 / 7); quads = np.array(quads); vs, fs, tone = [], [], []
    for k, (c, size, turn) in enumerate(boxes):
        p = base * np.array(size) / 2; q = rnd.uniform(0, 99); amp = rough * min(1.0, min(size) * 4)
        p = p + np.array([[kit.noise3(x * 5 + q, y * 5, z * 5), kit.noise3(x * 5, y * 5 + q, z * 5), kit.noise3(x * 5, y * 5, z * 5 + q)] for x, y, z in p]) * amp
        r = np.array(Euler([math.radians(a) for a in turn]).to_matrix()); vs.append(p @ r.T + np.array(c)); fs.append(quads + k * len(base)); tone += [rnd.random()] * len(base)
    o = kit._mesh(name, np.concatenate(vs), np.concatenate(fs), mat(m), smooth=42); a = o.data.attributes.new("tone", "FLOAT", "POINT"); a.data.foreach_set("value", tone); return o


def courses(rnd, length, height, depth=0.35, at=(0, 0, 0), along="x", holes=(), size=(0.35, 0.75), rise=(0.18, 0.32), ragged=0.0, m="stone"):
    """A laid wall face, `length` centred on `at`. `holes` are (u0, u1, z0, z1). `ragged` breaks its top."""
    got, z = [], 0.0
    while z < height - 0.05:
        h = min(rnd.uniform(*rise), height - z); u = -length / 2 - rnd.uniform(0, 0.2)
        while u < length / 2 - 0.04:
            w = rnd.uniform(*size); u1 = min(u + w, length / 2); u0 = max(u, -length / 2); c, zz = (u0 + u1) / 2, z + h / 2; u = u1
            top = height * (1 - ragged * (0.5 + 0.9 * kit.noise3(c * 0.7, 3.1 + ragged, 0) + 0.35 * abs(c) / length * 2))
            if zz > top or u1 - u0 < 0.05 or any(a - 0.02 < c < b + 0.02 and lo < zz < hi for a, b, lo, hi in holes): continue
            j = rnd.uniform(-0.03, 0.03); d = depth + rnd.uniform(-0.03, 0.05); p = (c, j, zz) if along == "x" else (j, -c, zz)
            s = (u1 - u0 - 0.012, d, h - 0.012) if along == "x" else (d, u1 - u0 - 0.012, h - 0.012)
            got.append(((at[0] + p[0], at[1] + p[1], at[2] + p[2]), s, (rnd.uniform(-2, 2), rnd.uniform(-2, 2), rnd.uniform(-2, 2))))
        z += h
    return stones(got, rnd, m)


def dune(w, d, at=(0, 0, 0), h=0.4, seed=0):
    """A heap of ash. The wind comes from behind on the left: ripples on its back, slides on the steep side."""
    W, D = w * 1.25, d * 1.25; bare, trough = [], []; N = kit.noise3; lee = Vector((0.72, -0.69))
    def fn(u, v):
        x, y = (u - 0.5) * W, (v - 0.5) * D; a = math.atan2(y / d, x / w); c, e = math.cos(a), math.sin(a); far = math.hypot(2 * x / w, 2 * y / d)
        reach = 0.88 + 0.36 * N(c * 1.3 + seed, e * 1.3, seed * 2.3) + 0.13 * N(c * 3.4, e * 3.4 + seed, 7.0) + 0.16 * N(x * 3.5, y * 3.5, seed + 3.0); r = 1 - far / max(0.35, reach); k = max(0.0, min(1.0, r / 0.85)); k = k * k * (3 - 2 * k)
        s_, q = x * lee.x + y * lee.y, x * lee.y - y * lee.x; back = max(0.0, min(1.0, 0.55 - s_ / d)); steep = 1 - back
        wave = math.sin(s_ * 36 + 2.6 * N(x * 1.1, y * 1.1, seed) + 1.2 * N(x * 4, y * 4, 1.0)); run = min(1.0, k * 4) * (0.25 + 0.75 * back) * max(0.0, min(1.0, 0.6 + 1.6 * N(x * 0.9, y * 0.9, seed + 9.0)))
        z = h * k * (0.86 + 0.75 * N(x * 0.8 + seed, y * 0.8, 1.7) + 0.16 * N(x * 3.2, y * 3.2, seed)) + 0.016 * wave * run + steep * k * (0.045 * N(q * 3.0 + seed, s_ * 1.2, 2.0) + 0.018 * N(q * 11, s_ * 2.2, 5.0))
        bare.append(max(0.0, min(1.0, 1 - r / 0.32))); trough.append(max(0.0, -wave) * run * 0.9 + max(0.0, -N(q * 13, s_ * 1.4, 5.0)) * steep * k)
        z = max(z, -0.02); return (at[0] + x + lee.x * z * 0.5, at[1] + y + lee.y * z * 0.5, at[2] + z - 0.012)
    o = kit.grid(fn, int(W / 0.035), int(D / 0.035), mat=mat("ash"), name="dune")
    for name, v in (("bare", bare), ("trough", trough)): o.data.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", v)
    bm = bmesh.new(); bm.from_mesh(o.data); lay = bm.verts.layers.float["bare"]; bmesh.ops.delete(bm, geom=[q for q in bm.faces if all(v[lay] > 0.995 for v in q.verts)], context="FACES"); bm.to_mesh(o.data); bm.free(); return o


def snow(w, d, at=(0, 0, 0), h=0.14, seed=0, edge=0.35, n=None, round_=False, slope=0.0, lip=0.0, skin=None):
    """Ash that settled on a flat thing, thin at the rim. With `lip` it is banked against a parapet there, with bare spots inside."""
    if round_ and h >= 0.2 and not skin: return dune(w, d, at, h, seed)
    nu, nv = n or max(8, int(w / 0.08)), n or max(8, int(d / 0.08)); bare = []
    def fn(u, v):
        x, y = (u - 0.5) * w, (v - 0.5) * d; q = kit.noise3(x * 0.9 + seed, y * 0.9, seed); f = kit.noise3(x * 3.1 + seed, y * 3.1, 4.0)
        r = 1 - math.hypot(2 * u - 1, 2 * v - 1) if round_ else 2 * min(u * w, v * d, (1 - u) * w, (1 - v) * d) / min(w, d)
        r = r + 0.35 * q * min(1, max(0, r) * 4 + 0.3) + 0.08 * f; k = max(0, min(1, r / edge)); extra = 0.0
        if lip: far = min(u * w, v * d, (1 - u) * w, (1 - v) * d); extra = lip * math.exp(-far / 0.4) * (0.75 + 0.9 * q); k = max(0, min(1, (q + 0.42 + 0.9 * math.exp(-far / 0.5) + 0.2 * f) / 0.3))
        k = k * k * (3 - 2 * k); bare.append(1 - k)
        return (at[0] + x, at[1] + y, at[2] - 0.05 + extra + slope * y + (h * (0.75 + 0.6 * q + 0.16 * f) + 0.05) * k)
    o = kit.grid(fn, nu, nv, mat=skin or mat("snow"), name="snow"); o.data.attributes.new("bare", "FLOAT", "POINT").data.foreach_set("value", bare); bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z < at[2] + slope * (v.co.y - at[1]) - 0.045 for v in f.verts)], context="FACES")
    bm.to_mesh(o.data); bm.free(); return o


def face(side, hx, hy, u, z, w, h, d, m, out=0.0, bevel=0.008, tilt=0.0):
    """A slab on a wall of a block of half size hx, hy: `side` is game "x" or "y", `u` runs along the wall in game metres."""
    if side == "y": return box((w, d, h), (u, -hy - d / 2 - out, z), (0, tilt, 0), bevel, mat(m) if isinstance(m, str) else m)
    return box((d, w, h), (hx + d / 2 + out, -u, z), (tilt, 0, 0), bevel, mat(m) if isinstance(m, str) else m)


def slit(side, hx, hy, u, z, w, h, light="warm", bars=0, frame="concrete", deep=0.16):
    """A lit slit in a thick wall."""
    t = 0.14; got = [face(side, hx, hy, u, z, w, h, 0.03, light), face(side, hx, hy, u, z + h, w + 2 * t, 0.15, deep + 0.06, frame), face(side, hx, hy, u, z - 0.11, w + 2 * t, 0.11, deep + 0.03, frame)]
    got += [face(side, hx, hy, u + s * (w / 2 + t / 2), z, t, h, deep, frame) for s in (-1, 1)]
    for i in range(bars): got.append(face(side, hx, hy, u - w / 2 + w * (i + 1) / (bars + 1), z, 0.028, h, 0.03, "dark", 0.05))
    if h > 0.55: got.append(face(side, hx, hy, u, z + h * 0.55, w, 0.03, 0.03, "dark", 0.05))
    return got


def door(side, hx, hy, u, w=0.95, h=2.05, m="steel", lamp=True, step=True, window=True):
    got = [face(side, hx, hy, u, 0, w, h, 0.07, m, 0.02)]; got += [face(side, hx, hy, u + s * (w / 2 + 0.08), 0, 0.16, h + 0.06, 0.2, "concrete") for s in (-1, 1)]
    got += [face(side, hx, hy, u, h, w + 0.44, 0.2, 0.3, "concrete"), face(side, hx, hy, u + w * 0.34, 0.95, 0.05, 0.16, 0.06, "dark", 0.09)]
    got += [face(side, hx, hy, u, z, w - 0.1, 0.05, 0.03, "dark", 0.085) for z in (0.35, 1.25)]
    if window: got.append(face(side, hx, hy, u, 1.45, 0.34, 0.26, 0.02, "warm", 0.09))
    if step: got.append(face(side, hx, hy, u, 0, w + 0.5, 0.12, 0.75, "concrete"))
    if lamp: got += [face(side, hx, hy, u, h + 0.3, 0.2, 0.09, 0.26, "dark"), face(side, hx, hy, u, h + 0.25, 0.14, 0.07, 0.14, "bulb", 0.08)]
    return got


def spot(side, hx, hy, u, z, out=0.0): return Vector((u, -hy - out, z)) if side == "y" else Vector((hx + out, -u, z))


def rag(p, rnd, w=None, h=None, way=None):
    """A torn strip that hangs at p."""
    w, h = w or rnd.uniform(0.07, 0.17), h or rnd.uniform(0.22, 0.60); a = way if way is not None else rnd.uniform(0, 3.14); s = rnd.uniform(0, 99); blow = rnd.uniform(0.02, 0.22) * h; c, d = math.cos(a), math.sin(a)
    def fn(u, v):
        x = (u - 0.5) * w * (1 - 0.25 * v + 0.2 * kit.noise3(v * 3, s)); q = blow * v * v + 0.045 * math.sin(v * 7 + s) * v + 0.03 * kit.noise3(u * 3 + s, v * 4)
        z = -h * v * (1 - 0.16 * abs(kit.noise3(u * 9 + s, 1)) * 2 * (v > 0.75)); return (p[0] + c * x - d * q, p[1] + d * x + c * q, p[2] + z)
    return kit.grid(fn, 4, 8, 0.004, cloth(rnd.randrange(99)))


def rags(a, b, sag, rnd, n, r=0.012, big=1.0, skip=0.06):
    """A cable with rags tied along it."""
    a, b = Vector(a), Vector(b); got = [kit.cable(a, b, sag, r, mat("rubber"))]; way = math.atan2(b.y - a.y, b.x - a.x)
    for i in range(n):
        t = skip + (1 - 2 * skip) * (i + rnd.uniform(0.1, 0.9)) / n; p = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))); h = rnd.uniform(0.2, 0.62) * big
        got += [rag(p, rnd, rnd.uniform(0.07, 0.19) * big, h, way + rnd.uniform(-0.35, 0.35)), kit.ball(0.022, p, (1, 1, 1.3), cloth(rnd.randrange(99)))]
    return got


def truss(a, b, w=0.4, bay=0.5, r=0.022, m="steel", sides=4, taper=1.0, seg=5):
    """A lattice beam between two points."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); s = d.orthogonal().normalized() if abs(d.z) < 0.9 else Vector((1, 0, 0)); s = (s - d * s.dot(d)).normalized(); u = d.cross(s); n = max(2, int((b - a).length / bay)); got = []
    def at(i, j): k = (1 + (taper - 1) * i / n) * w / math.sqrt(2); q = 6.283 * (j + 0.5) / sides; return a.lerp(b, i / n) + (s * math.cos(q) + u * math.sin(q)) * k
    for j in range(sides): got.append(pipe([at(0, j), at(n, j)], r, mat(m), False, seg=seg))
    for i in range(n):
        for j in range(sides): got.append(pipe([at(i, j), at(i + 1, (j + 1) % sides) if (i + j) % 2 else at(i + 1, j - 1)], r * 0.6, mat(m), False, seg=4)); got.append(pipe([at(i + 1, j), at(i + 1, (j + 1) % sides)], r * 0.6, mat(m), False, seg=4))
    return kit.join(got, "truss")


def ladder(a, b, w=0.42, m="steel"):
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); s = d.cross(Vector((0, 0, 1))) if abs(d.z) < 0.98 else Vector((0, 1, 0)); s = s.normalized() * w / 2; n = int((b - a).length / 0.3)
    return kit.join([pipe([a + s, b + s], 0.02, mat(m), False), pipe([a - s, b - s], 0.02, mat(m), False)] + [pipe([a.lerp(b, (i + 0.5) / n) + s, a.lerp(b, (i + 0.5) / n) - s], 0.013, mat(m), False, seg=4) for i in range(n)], "ladder")


def turned(objs, m):
    for o in objs:
        if o.type == "CURVE":
            for s in o.data.splines:
                for p in (s.bezier_points if s.type == "BEZIER" else []): p.co, p.handle_left, p.handle_right = m @ p.co, m @ p.handle_left, m @ p.handle_right
                for p in (s.points if s.type == "POLY" else []): p.co = (*(m @ Vector(p.co[:3])), 1)
        else: o.data.transform(m)
    return objs


def pointing(at, az, el): return Matrix.Translation(at) @ Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))).to_track_quat("Z", "Y").to_matrix().to_4x4()


def reflector(R, f, rings, sectors, rnd, lost=0.03, patched=0.04, thick=0.03, ribs=24, hoops=4, deep=0.9, legs=4, rib=0.03, grain=1):
    """A dish that looks along +Z with its vertex at the origin: panels, gaps, ribs behind, feed on legs."""
    z = lambda r: r * r / (4 * f); r0 = R * 0.08; got = []; edges = [r0 + (R - r0) * (i / rings) ** 0.92 for i in range(rings + 1)]; groups = {}
    for i in range(rings):
        k = sectors // 2 if edges[i + 1] < R * 0.36 else sectors
        for j in range(k):
            q = rnd.random(); kind = None if q < lost and i > 0 else rnd.choice(("tin", "rust", "back", "tarp")) if q < lost + patched else "white"
            if kind is None: continue
            g = 0.010 + 0.0012 * R; ra, rb = edges[i] + g, edges[i + 1] - g; a0, a1 = 6.283 * j / k, 6.283 * (j + 1) / k; ga = g / ((ra + rb) / 2); n = 3 * grain; tip = rnd.uniform(-1, 1) * 0.004 * R / 3 + (0.02 if rnd.random() < 0.04 else 0)
            vs = [(r * math.cos(a), r * math.sin(a), z(r) + tip * (u - 0.5) + dz) for dz in (0, -thick) for v in range(n + 1) for u in range(n + 1) for r in [ra + (rb - ra) * u / n] for a in [a0 + ga + (a1 - a0 - 2 * ga) * v / n]]
            m = (n + 1) ** 2; fs = [(v * (n + 1) + u, v * (n + 1) + u + 1, (v + 1) * (n + 1) + u + 1, (v + 1) * (n + 1) + u) for v in range(n) for u in range(n)]; fs += [tuple(m + x for x in q[::-1]) for q in fs]
            rim = [u for u in range(n + 1)] + [v * (n + 1) + n for v in range(1, n + 1)] + [n * (n + 1) + u for u in range(n - 1, -1, -1)] + [v * (n + 1) for v in range(n - 1, 0, -1)]
            fs += [(rim[x], m + rim[x], m + rim[(x + 1) % len(rim)], rim[(x + 1) % len(rim)]) for x in range(len(rim))]
            V, F, T = groups.setdefault(kind, ([], [], [])); b = len(V); V += vs; F += [tuple(x + b for x in q) for q in fs]; T += [rnd.random()] * len(vs)
            V, F, T = groups.setdefault("dark", ([], [], [])); b = len(V); V += [(r * math.cos(a), r * math.sin(a), z(r) - thick - 0.01) for v in range(3) for u in range(3) for r in [edges[i] + (edges[i + 1] - edges[i]) * u / 2] for a in [a0 + (a1 - a0) * v / 2]]
            F += [tuple(b + x for x in (v * 3 + u, v * 3 + u + 1, v * 3 + u + 4, v * 3 + u + 3)) for v in range(2) for u in range(2)]; T += [0.5] * 9
    for kind, (V, F, T) in groups.items():
        o = kit._mesh("panels_" + kind, V, F, mat(kind), smooth=30); a = o.data.attributes.new("tone", "FLOAT", "POINT"); a.data.foreach_set("value", T); got.append(o)
    got.append(cyl(r0 * 1.3, 0.25 * deep, (0, 0, -0.12 * deep), mat=mat("steel")))
    back = lambda r: z(r) - thick - deep * (1 - 0.86 * (r / R) ** 1.4)
    frame = []
    for i in range(ribs):
        a = 6.283 * i / ribs; c, s = math.cos(a), math.sin(a); rr = [r0 + (R * 0.985 - r0) * k / 6 for k in range(7)]
        frame.append(pipe([(r * c, r * s, z(r) - thick - rib) for r in rr], rib, mat("back"), True, seg=4)); frame.append(pipe([(r * c, r * s, back(r)) for r in rr], rib, mat("back"), True, seg=4))
        for k in range(6): r1, r2 = rr[k], rr[k + 1]; frame.append(pipe([(r1 * c, r1 * s, back(r1)), (r2 * c, r2 * s, z(r2) - thick)], rib * 0.6, mat("back"), False, seg=4))
    for k in range(1, hoops + 1):
        r = R * 0.985 * k / hoops; frame.append(pipe([(r * math.cos(6.283 * i / 48), r * math.sin(6.283 * i / 48), back(r)) for i in range(49)], rib, mat("back"), False, seg=4))
    frame.append(pipe([(R * math.cos(6.283 * i / 72), R * math.sin(6.283 * i / 72), z(R) - thick / 2) for i in range(73)], 0.02 + 0.0035 * R, mat("steel"), False)); got.append(kit.join(frame, "frame"))
    top = f * 0.98; w = 0.05 * R + 0.05
    for i in range(legs):
        a = 6.283 * (i + 0.5) / legs; r = R * 0.62; p, q = Vector((r * math.cos(a), r * math.sin(a), z(r))), Vector((w * 0.6 * math.cos(a), w * 0.6 * math.sin(a), top))
        got.append(truss(p, q, 0.035 * R, 0.09 * R, 0.008 + 0.0022 * R, "steel", 3) if R > 4 else pipe([p, q], 0.012 + 0.006 * R, mat("steel"), False))
    got += [cyl(w * 0.8, w * 1.5, (0, 0, top - w * 0.6), mat=mat("back")), cyl(w * 0.55, w * 0.9, (0, 0, top - w * 1.4), r2=w * 0.8, mat=mat("copper")), cyl(w * 0.25, w * 0.3, (0, 0, top + w * 0.95), mat=mat("redlight"))]
    return got, top


def yagi(at, length=1.5, way=0.0, n=9, r=0.012, m="steel", tilt=0.0):
    M = Matrix.Translation(at) @ Euler((0, math.radians(-tilt), way)).to_matrix().to_4x4()
    return kit.join(turned([pipe([(-length * 0.15, 0, 0), (length * 0.85, 0, 0)], r, mat(m), False)] + [pipe([(x, -s, 0), (x, s, 0)], r * 0.55, mat(m), False, seg=4) for i in range(n) for x, s in [(-length * 0.12 + length * 0.95 * i / (n - 1), 0.30 - 0.14 * i / n)]], M), "yagi")


def speaker(at, way, r=0.28, tilt=-8, m="red"):
    """A horn. `way` is where it calls, in Blender radians."""
    got = [lathe([(0.02, -0.30 * r / 0.28), (r * 0.36, -0.28 * r / 0.28), (r * 0.36, -0.12 * r / 0.28), (r * 0.16, -0.10 * r / 0.28), (r * 0.18, 0.06), (r * 0.32, 0.20 * r / 0.28), (r * 0.62, 0.36 * r / 0.28), (r, 0.48 * r / 0.28), (r * 1.02, 0.485 * r / 0.28), (r * 0.95, 0.47 * r / 0.28), (r * 0.55, 0.34 * r / 0.28), (r * 0.2, 0.18 * r / 0.28), (0.0, 0.12 * r / 0.28)], mat=mat(m)), cyl(r * 0.16, 0.28 * r / 0.28, (0, 0, 0.08 * r / 0.28), r2=r * 0.10, mat=mat("dark"))]
    return turned(got, pointing(at, way, math.radians(tilt)))


def radio(rnd, w=None, light=None):
    """A set with a dial that glows, front to Blender -Y, standing at the origin."""
    w = w or rnd.uniform(0.28, 0.55); h, d = w * rnd.uniform(0.45, 0.75), w * rnd.uniform(0.3, 0.45); skin = kit.paint("set", rgb(rnd.choice(("#5a3a26", "#3a3b3d", "#6d6a58", "#6b2e26", "#33424a", "#857a62", "#2f2c2a"))), vary=0.15); kit.weather(skin, dust=0.35, grime=0.35, wear=0.4, seed=rnd.random() * 9)
    light = light or rnd.choice(("amber", "amber", "amber", "green", "redlight", None)); got = [box((w, d, h), bevel=0.02, mat=skin)]; f = -d / 2
    gx = rnd.choice((-1, 1)) * w * 0.22; got.append(box((w * 0.46, 0.012, h * 0.62), (gx, f, h * 0.18), mat=mat("dark"))); got += [box((w * 0.44, 0.016, 0.008), (gx, f - 0.006, h * 0.2 + i * 0.026), bevel=0, mat=skin) for i in range(int(h * 0.56 / 0.026))]
    got.append(box((w * 0.38, 0.014, h * 0.2), (-gx, f, h * 0.62), mat=mat(light) if light else mat("dark"))); got.append(box((0.006, 0.02, h * 0.19), (-gx + rnd.uniform(-0.1, 0.1) * w, f - 0.002, h * 0.625), bevel=0, mat=mat("dark")))
    got += [cyl(h * 0.07, 0.03, (-gx + s * w * 0.1, f, h * 0.32), (90, 0, 0), mat=mat("brass"), seg=14) for s in (-1, 1)]
    if rnd.random() < 0.7: a = rnd.uniform(-0.6, 0.6); got.append(pipe([(w * 0.42 * rnd.choice((-1, 1)), 0, h), (w * 0.42 + a * 0.5, 0.05, h + rnd.uniform(0.3, 0.6))], 0.004, mat("steel"), False, seg=4))
    if rnd.random() < 0.4: got.append(pipe([(-w * 0.35, 0, h), (-w * 0.3, 0, h + 0.07), (w * 0.3, 0, h + 0.07), (w * 0.35, 0, h)], 0.011, mat("dark"), False))
    return got


def put(objs, at, turn=0.0, scale=1.0, lean=(0, 0)):
    M = Matrix.Translation(at) @ Euler((math.radians(lean[0]), math.radians(lean[1]), math.radians(turn))).to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
    return turned(objs if isinstance(objs, list) else [objs], M)


def model(id, at=(0, 0, 0), turn=0, height=None, scale=1.0, **dirt):
    o = kit.ph_model(id); kit.place(o, at, (0, 0, turn), scale, height)
    if dirt: kit.weather(o, **dirt)
    return o


def candle(at, h=0.1): return [cyl(0.022, h, at, mat=cloth(6), seg=10), kit.ball(0.013, (at[0], at[1], at[2] + h + 0.018), (1, 1, 2), mat("bulb"))]


def rubble(n, r, at=(0, 0, 0), seed=0, size=(0.04, 0.2)): return kit.debris(n, r, [mat("concrete"), mat("stone"), mat("forms")], size, 0.7, seed, at)


def sweep(keep=()):
    """Frees what no object holds any more, except the surfaces in `keep` and `MATS`."""
    for block in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.armatures, bpy.data.actions):
        for x in [x for x in block if not x.users]: block.remove(x)
    held = {*keep, *(m for v in MATS.values() for m in (v if isinstance(v, tuple) else (v,)))}
    for m in [m for m in bpy.data.materials if not m.users and m not in held and m.name != "kit_grey"]: bpy.data.materials.remove(m)
    for i in [i for i in bpy.data.images if not i.users]: bpy.data.images.remove(i)


class Bank:
    """A sheet whose pictures stay in `.build/` between runs, so that one thing can be drawn again without the others."""

    def __init__(self, name, wanted=(), **look): self.sheet = kit.Sheet(name, **look); self.wanted = wanted; self.room = kit.ROOT / ".build/sources/relay/frames" / self.sheet.path.name; self.room.mkdir(parents=True, exist_ok=True)

    def draw(self, name, make):
        """`make(sheet)` adds the frames of one name."""
        s, f, n = self.sheet, self.room / f"{name}.npz", len(self.sheet.frames)
        if f.exists() and name not in self.wanted and "fresh" not in self.wanted:
            d = np.load(f, allow_pickle=True); s.frames += [tuple(x) for x in d["frames"]]; row = d["anim"].item()
        else:
            keep = set(bpy.data.materials)
            try: make(s)
            except Exception: traceback.print_exc(); print("FAILED", name, flush=True); del s.frames[n:]; s.names.pop(name, None); return
            finally:
                while bpy.context.scene.collection.objects: kit.drop(bpy.context.scene.collection.objects[0])
                sweep(keep)
            row = s.anims.get(name); got = np.empty(len(s.frames) - n, object)
            for i, x in enumerate(s.frames[n:]): got[i] = x
            np.savez_compressed(f, frames=got, anim=np.array(row, object)); print("  ", name, got[0][0].shape[1::-1], f"{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 30:.1f} GB", flush=True)
        if row: s.anims[name] = {**row, "first": n}
        else: s.names[name] = n


# ---------------------------------------------------------------- the great dish

def great(only=()):
    bank = Bank("art/props/relay_great", only); bank.draw("dish_great", lambda s: s.still("dish_great", dish_great())); bank.sheet.save()


def dish_great():
    rnd = random.Random(20); H = 5.0; o = []
    o += [box((9.7, 9.7, H), bevel=0.05, mat=mat("forms")), box((10.3, 10.3, 0.45), (0, 0, H - 0.1), bevel=0.05, mat=mat("concrete"))]
    o += [courses(rnd, 10, 2.0, 0.4, (0, -4.9, 0), "x", [(-2.25, -0.75, 0, 2.4)]), courses(rnd, 10, 2.0, 0.4, (4.9, 0, 0), "y", [(0.75, 2.25, 0, 2.4)])]
    for u in (-4.5, 0.2, 4.5): o += [box((0.7, 0.55, H), (u, -5.0, 0), bevel=0.03, mat=mat("concrete")), box((0.55, 0.7, H), (5.0, -u, 0), bevel=0.03, mat=mat("concrete"))]
    o += door("y", 5, 4.95, -1.5, 1.05, 2.15) + door("x", 4.95, 5, 1.5, 1.05, 2.15)
    for u in (-3.5, 1.35, 2.3, 3.3): o += slit("y", 5, 4.86, u, 2.75, 0.5, 1.35, bars=1)
    for u in (-3.6, -2.5, -1.3): o += slit("x", 4.86, 5, u, 2.75, 0.55, 1.35, bars=1)
    o += slit("x", 4.86, 5, 3.4, 3.3, 1.3, 0.45, bars=3)
    o += [face("y", 5, 4.86, -1.5, 2.75, 2.4, 0.06, 1.15, "tin"), pipe([(-2.6, -5.95, 2.76), (-2.6, -4.9, 3.5)], 0.02, mat("steel"), False), pipe([(-0.4, -5.95, 2.76), (-0.4, -4.9, 3.5)], 0.02, mat("steel"), False)]
    for x, z in ((3.9, 0), (4.05, 0)): o.append(pipe([(x, -5.45, 0), (x, -5.45, H - 0.3), (x, -4.6, H + 0.5), (x - 1.2, -3.0, H + 0.45)], 0.05, mat("rust")))
    o += [snow(9.8, 9.8, (0, 0, H + 0.34), 0.15, 3, lip=0.2), pipe([(-5.05, -5.05, H + 0.35), (5.05, -5.05, H + 0.35), (5.05, 5.05, H + 0.35)], 0.035, mat("steel"), False), pipe([(-5.05, -5.05, H + 1.25), (5.05, -5.05, H + 1.25), (5.05, 5.05, H + 1.25)], 0.028, mat("steel"), False)]
    o += [pipe([(x, -5.05, H + 0.3), (x, -5.05, H + 1.25)], 0.024, mat("steel"), False) for x in np.linspace(-5.05, 5.05, 9)] + [pipe([(5.05, y, H + 0.3), (5.05, y, H + 1.25)], 0.024, mat("steel"), False) for y in np.linspace(-5.05, 5.05, 9)]
    o += [cyl(3.7, 0.55, (0, 0, H + 0.3), seg=64, mat=mat("concrete")), cyl(3.45, 0.18, (0, 0, H + 0.85), seg=64, mat=mat("steel")), cyl(3.1, 0.5, (0, 0, H + 1.02), seg=64, mat=mat("rust"))]
    az, el = math.radians(8), math.radians(52); axis = Vector((0, 0, 14.6)); side = Vector((-math.sin(az), math.cos(az), 0)); fore = Vector((math.cos(az), math.sin(az), 0)); up = Vector((0, 0, 1)); base = H + 1.5
    for k in (-1, 1):
        top = axis + side * 2.5 * k
        for q in (-1, 1): o.append(truss(side * 2.7 * k + fore * 2.7 * q + up * base, top + fore * 0.35 * q - up * 0.3, 0.62, 0.75, 0.05, "steel", 4, 0.6))
        o += [truss(side * 2.7 * k - fore * 2.3 + up * (base + 1.2), side * 2.7 * k + fore * 2.3 + up * (base + 1.2), 0.4, 0.6, 0.035, "steel"), truss(side * 2.6 * k - fore * 1.3 + up * (base + 4.4), side * 2.6 * k + fore * 1.3 + up * (base + 4.4), 0.35, 0.5, 0.03, "steel")]
        o += turned([cyl(0.85, 0.7, (0, 0, -0.35), seg=36, mat=mat("back")), cyl(0.42, 1.0, (0, 0, -0.5), seg=30, mat=mat("rust"))], Matrix.Translation(top) @ side.to_track_quat("Z", "Y").to_matrix().to_4x4())
    for q in (-1, 1): o.append(truss(side * -2.7 + fore * 2.7 * q + up * (base + 0.15), side * 2.7 + fore * 2.7 * q + up * (base + 0.15), 0.5, 0.6, 0.04, "steel"))
    o += [box((2.4, 3.2, 2.1), tuple(up * base - fore * 0.2), (0, 0, math.degrees(az)), 0.06, mat("white")), snow(2.3, 3.0, (-0.2, 0, base + 2.1), 0.14, 5), ladder(fore * 2.9 + side * 1.7 + up * (base - 0.6), fore * 1.5 + side * 2.2 + up * (base + 5.6))]
    o += put(slit("x", 1.2, 1.6, 0.3, 0.9, 1.5, 0.5, bars=3), tuple(up * base - fore * 0.2), math.degrees(az))
    M = pointing(axis, az, el); d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); got, focus = reflector(10.0, 7.6, 9, 56, rnd, 0.022, 0.05, 0.05, 40, 7, 2.0, 4, 0.045, 2)
    got += [box((1.4, 3.6, 1.3), (0, 0, -1.9), bevel=0.05, mat=mat("back")), box((1.6, 1.6, 1.2), (-2.9, 0, -2.1), bevel=0.06, mat=mat("rust")), truss((-2.8, 0, -1.5), (1.4, 0, -1.3), 0.7, 0.7, 0.045, "steel")]
    o += turned(got, M @ Matrix.Rotation(math.radians(9), 4, "Z")); lamp = axis + d * (focus + 0.8); print("great lamp, game", round(lamp.x, 2), round(-lamp.y, 2), round(lamp.z, 2))
    rim = [axis + (M.to_3x3() @ Vector((9.95 * math.cos(a), 9.95 * math.sin(a), 9.95 ** 2 / 30.4))) for a in np.linspace(0, 6.283, 60)]; low = sorted(rim, key=lambda p: p.z)
    o += rags(low[2], (5.0, -5.0, H + 1.2), 0.5, rnd, 16, 0.02, 1.7) + rags(low[9], (5.0, 4.6, H + 1.2), 0.6, rnd, 13, 0.02, 1.7) + rags(max(rim, key=lambda p: -p.y + p.x * 0.2), (-5.0, -5.0, H + 1.2), 1.3, rnd, 22, 0.02, 1.7)
    o += rags((-4.6, -5.4, 4.5), (4.4, -5.5, 2.5), 0.7, rnd, 20, 0.014, 1.2) + rags((5.5, -4.6, 4.3), (5.45, 4.6, 4.5), 0.9, rnd, 18, 0.014, 1.2)
    o += speaker((5.4, -5.3, 4.5), -0.8, 0.45, -12) + [model("exterior_aircon_unit", (3.0, -5.35, 0.1), 0, None, 1.0, rust=0.3, grime=0.5), model("utility_box_02", (5.35, 0.6, 0.6), 90, None, 1.0, rust=0.4, grime=0.5)]
    for x, y, w, q, h in ((2.6, -5.3, 4.6, 1.4, 0.45), (-3.8, -5.3, 2.4, 1.2, 0.5), (5.4, -3.2, 1.4, 3.4, 0.5), (5.3, 3.2, 1.2, 3.0, 0.4)): o.append(snow(w, q, (x, y, 0), h, x, 0.8, round_=True))
    return o


# ---------------------------------------------------------------- lesser dishes

def dishes(only=()):
    bank = Bank("art/props/relay_dishes", only); rnd = random.Random(7)
    def dish_1():
        o = [box((1.7, 1.7, 0.5), bevel=0.04, mat=mat("forms")), cyl(0.16, 1.5, (0, 0, 0.5), mat=mat("steel")), box((0.5, 0.5, 0.06), (0, 0, 0.5), mat=mat("rust")), box((0.36, 0.3, 0.5), (0, 0, 1.8), (0, 0, 20), mat=mat("back"))]
        o += [pipe([(0.6 * math.cos(a), 0.6 * math.sin(a), 0.5), (0.12 * math.cos(a), 0.12 * math.sin(a), 1.5)], 0.03, mat("steel"), False) for a in (0.4, 2.5, 4.6)]
        g, _ = reflector(1.5, 1.15, 3, 18, rnd, 0.02, 0.06, 0.02, 12, 3, 0.22, 3, 0.012); o += turned(g, pointing((0.12, -0.06, 2.35), math.radians(-18), math.radians(40)))
        o += [pipe([(0.1, 0, 2.0), (-0.3, -0.35, 1.2), (-0.5, -0.6, 0.52), (-0.6, -1.3, 0.02)], 0.022, mat("rubber")), snow(1.5, 1.5, (0, 0, 0.5), 0.07, 2), snow(1.9, 1.0, (0.2, -0.95, 0), 0.22, 9, 0.8, round_=True)] + [rag((0.4, -0.2, 2.0), rnd), rag((0.1, -0.45, 1.6), rnd)]
        return o
    def dish_2():
        o = [box((2.8, 2.8, 0.55), bevel=0.05, mat=mat("forms")), lathe([(0.95, 0.55), (0.9, 0.7), (0.55, 2.6), (0.62, 2.65), (0.62, 2.95), (0.0, 2.95)], mat=mat("white")), box((1.0, 1.0, 0.8), (0, 0, 2.95), (0, 0, 60), 0.05, mat("back"))]
        o += [face("x", 0.60, 0.4, 0.0, 0.55, 0.78, 1.42, 0.40, "forms"), face("x", 1.0, 0.4, 0.0, 0.62, 0.55, 1.2, 0.03, "steel"), face("x", 1.03, 0.4, 0.0, 1.4, 0.24, 0.16, 0.02, "warm"), ladder((-0.1, -1.05, 0.5), (-0.1, -0.7, 3.2))]
        g, _ = reflector(3.0, 2.3, 5, 28, rnd, 0.09, 0.09, 0.025, 20, 4, 0.55, 4, 0.02); o += turned(g, pointing((0.25, 0.3, 4.15), math.radians(48), math.radians(34)))
        o += rags((1.2, -1.2, 0.6), (0.9, -1.0, 4.0), 0.1, rnd, 5) + [snow(2.6, 2.6, (0, 0, 0.55), 0.09, 4), snow(3.0, 1.6, (0.5, -1.5, 0), 0.32, 5, 0.8, round_=True), snow(1.4, 2.6, (1.5, 0.3, 0), 0.28, 8, 0.8, round_=True), rubble(26, 1.7, (0.3, -0.6, 0), 3)]
        return o
    def dish_3():
        o = [cyl(2.45, 3.1, seg=12, bevel=0.05, mat=mat("forms")), cyl(2.65, 0.3, (0, 0, 3.05), seg=12, bevel=0.04, mat=mat("concrete")), cyl(1.7, 0.4, (0, 0, 3.35), seg=48, mat=mat("rust")), snow(4.7, 4.7, (0, 0, 3.32), 0.14, 6, 0.3, round_=True)]
        o += put(door("y", 5, 0, 0.0, 0.95, 2.0), (0.6, -2.38, 0), 14) + put(slit("x", 0, 5, 0, 1.7, 0.4, 0.95, bars=1), (2.36, 0.62, 0), 14) + put(slit("y", 5, 0, 0, 1.75, 0.4, 0.95, bars=1), (-1.05, -2.15, 0), -26)
        az, el = math.radians(-14), math.radians(46); M = pointing((0.2, 0, 7.4), az, el); side, fore = Vector((-math.sin(az), math.cos(az), 0)), Vector((math.cos(az), math.sin(az), 0))
        for k in (-1, 1):
            o += [truss(side * 1.35 * k + fore * 1.2 * q + Vector((0, 0, 3.7)), side * 1.3 * k + fore * 0.2 * q + Vector((0.2, 0, 7.2)), 0.36, 0.45, 0.032, "steel", 4, 0.6) for q in (-1, 1)]
            o += turned([cyl(0.45, 0.4, (0, 0, -0.2), mat=mat("back"))], Matrix.Translation(side * 1.3 * k + Vector((0.2, 0, 7.4))) @ side.to_track_quat("Z", "Y").to_matrix().to_4x4())
        g, _ = reflector(5.5, 4.1, 7, 40, rnd, 0.03, 0.06, 0.035, 28, 5, 1.1, 4, 0.03); o += turned(g + [box((0.8, 2.2, 0.8), (0, 0, -1.1), bevel=0.04, mat=mat("back")), box((0.9, 0.9, 0.7), (-1.6, 0, -1.3), bevel=0.04, mat=mat("rust"))], M)
        o += rags((2.2, -1.3, 3.3), (4.2, -2.6, 0.1), 0.15, rnd, 8) + [ladder((-1.0, -2.75, 0), (-1.0, -2.6, 3.9)), snow(3.4, 1.5, (1.8, -2.5, 0), 0.4, 3, 0.8, round_=True), snow(1.5, 3.4, (2.7, 0.8, 0), 0.38, 13, 0.8, round_=True)]
        return o
    def radome():
        R, c = 4.0, 4.1; o = [cyl(3.45, 1.15, seg=40, bevel=0.05, mat=mat("forms")), cyl(3.6, 0.2, (0, 0, 1.0), seg=40, bevel=0.04, mat=mat("concrete"))]
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=R); skin = shell(); bars, V, F, T = [], [], [], []
        gone = {(0.72, -0.62, 0.1), (0.5, -0.8, 0.35), (0.9, -0.1, 0.45)}
        for f in bm.faces:
            p = f.calc_center_median(); q = p.normalized()
            if p.z + c < 1.35: continue
            if any((q - Vector(g).normalized()).length < 0.17 for g in gone) or rnd.random() < 0.03: continue
            b = len(V); V += [p + (v.co - p) * 0.955 + q * 0.0 for v in f.verts]; V += [x - q * 0.05 for x in V[b:b + 3]]; F += [(b, b + 1, b + 2), (b + 5, b + 4, b + 3)] + [(b + i, b + 3 + i, b + 3 + (i + 1) % 3, b + (i + 1) % 3) for i in range(3)]; T += [rnd.random()] * 6
        for e in bm.edges:
            a, b = e.verts[0].co, e.verts[1].co
            if (a.z + b.z) / 2 + c > 1.2: bars.append(pipe([a * 0.995, b * 0.995], 0.035, mat("steel"), False, seg=4))
        bm.free(); sh = kit._mesh("shell", V, F, skin, smooth=20); sh.data.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", T); o += turned([sh, kit.join(bars)], Matrix.Translation((0, 0, c)))
        g, _ = reflector(1.9, 1.5, 4, 20, rnd, 0.03, 0.05, 0.02, 14, 3, 0.3, 3, 0.015); o += turned(g, pointing((0.3, -0.2, 4.6), math.radians(-42), math.radians(35))) + [cyl(0.25, 3.4, (0, 0, 1.0), mat=mat("steel"))]
        o += [box((0.7, 0.3, 0.5), (1.5, -1.6, 1.2), (0, 0, 40), mat=mat("warm")), box((2.2, 0.5, 0.9), (0.9, -1.1, 1.2), (0, 0, 45), mat=mat("plank")), kit.ball(0.16, (1.2, -1.0, 4.0), mat=mat("bulb"))]
        o += put(door("y", 5, 0, 0, 0.9, 1.95, step=True), (1.05, -3.42, 0), 17) + put(slit("x", 0, 5, 0, 0.35, 0.8, 0.35, bars=2), (3.42, 0.6, 0), 8)
        o += [snow(4.6, 1.4, (1.2, -3.5, 0), 0.35, 5, 0.8, round_=True), snow(1.4, 4.0, (3.6, 0.6, 0), 0.4, 25, 0.8, round_=True)] + rags((2.6, -2.9, 4.6), (3.6, -3.6, 0.1), 0.1, rnd, 6)
        return o
    for f in (dish_1, dish_2, dish_3, radome): bank.draw(f.__name__, lambda s: s.still(f.__name__, f()))
    bank.sheet.save()


def shell():
    """The skin of the radome, lit from below by whoever lives inside."""
    m = kit.paint("shell", rgb("#8f918b"), vary=0.12); p, t = kit.principled(m), kit.Tree(m); a = t.node("Attribute", 2, {"attribute_name": "tone"}); v = t.math("ADD", 0.72, t.mul(a, 0.36))
    t.put(p.inputs["Base Color"], t.mix(1.0, t.source(p.inputs["Base Color"]), t.node("CombineColor", _0=v, _1=v, _2=v), "MULTIPLY")); kit.weather(m, streaks=0.5, grime=0.45, ash=0.55, rust=0.1)
    z = t.xyz(t.node("NewGeometry", 0), 2); p.inputs["Emission Color"].default_value = (*rgb("#d98a45"), 1); t.put(p.inputs["Emission Strength"], t.mul(t.ramp(z, 6.0, 1.2), t.math("ADD", 0.12, t.mul(a, 0.42)))); return m


# ---------------------------------------------------------------- houses

def flat_roof(hx, hy, h, seed, m="concrete"):
    """A slab with a low parapet, full of ash."""
    o = [box((2 * hx + 0.35, 2 * hy + 0.35, 0.28), (0, 0, h), bevel=0.04, mat=mat(m))]; t = 0.24
    o += [box((2 * hx + 0.35, t, 0.38), (0, k * (hy + 0.17 - t / 2), h + 0.25), bevel=0.03, mat=mat(m)) for k in (-1, 1)] + [box((t, 2 * hy + 0.35 - 2 * t, 0.38), (k * (hx + 0.17 - t / 2), 0, h + 0.25), bevel=0.0, mat=mat(m)) for k in (-1, 1)]
    return o + [snow(2 * hx - 0.1, 2 * hy - 0.1, (0, 0, h + 0.27), 0.13, seed, lip=0.24)] + [snow(2 * hx, 0.24, (0, -hy - 0.05, h + 0.63), 0.06, seed + 3, 0.5), snow(0.24, 2 * hy, (hx + 0.05, 0, h + 0.63), 0.06, seed + 5, 0.5)]


def skylight(at, w=1.3, d=0.9, h=0.32, bars=3, slope=0.28):
    """A lit pane in a kerb, low towards the viewer."""
    x, y, z = at; tilt = math.degrees(math.atan2(slope, d)); o = [box((w + 0.2, d + 0.2, h), (0, 0, 0), bevel=0.03, mat=mat("concrete")), box((w + 0.2, 0.12, h + slope), (0, d / 2 + 0.04, 0), bevel=0.02, mat=mat("concrete"))]
    pane = [box((w, d, 0.03), (0, 0, 0), mat=mat("warm"))] + [box((0.035, d + 0.04, 0.05), (-w / 2 + w * i / (bars + 1), 0, 0.01), mat=mat("dark")) for i in range(bars + 2)] + [box((w, 0.035, 0.05), (0, k * d / 2, 0.01), mat=mat("dark")) for k in (-1, 0, 1)]
    o += turned(pane, Matrix.Translation((0, 0, h + slope / 2)) @ Euler((math.radians(tilt), 0, 0)).to_matrix().to_4x4()); return turned(o, Matrix.Translation((x, y, z)))


def cable(points, r=0.02): return pipe(points, r, mat("rubber"))


def skirts(hx, hy, rnd, gaps=()):
    """Drifts along the two walls that are seen. `gaps` are (side, u) of doors."""
    o = []
    for side, a in (("y", hx), ("x", hy)):
        u = -a
        while u < a:
            w = rnd.uniform(1.4, 2.6); c = u + w / 2; u += w * 0.8
            if any(s == side and abs(c - g) < w / 2 + 0.35 for s, g in gaps): continue
            p = spot(side, hx, hy, c, 0, 0.25); o.append(snow(*((w, 1.1) if side == "y" else (1.1, w)), tuple(p), rnd.uniform(0.25, 0.5), rnd.uniform(0, 50), 0.8, round_=True))
    return o


def stove_pipe(at, h=1.4, r=0.09): return [cyl(r, h, at, mat=mat("rust")), cyl(r * 1.7, 0.12, (at[0], at[1], at[2] + h + 0.06), r2=0.02, mat=mat("rust")), cyl(r * 1.25, 0.05, (at[0], at[1], at[2] + h * 0.55), mat=mat("steel"))]


def small_dish(at, R=0.7, az=-0.9, el=0.6, rnd=None, post=0.8):
    g, _ = reflector(R, R * 0.75, 2, 12, rnd, 0.0, 0.1, 0.012, 8, 2, R * 0.14, 3, 0.007); top = Vector(at) + Vector((0, 0, post))
    return [cyl(0.035, post, at, mat=mat("steel"))] + turned(g, pointing(top + Vector((math.cos(az), math.sin(az), 0.3)) * R * 0.25, az, el))


def houses(only=()):
    bank = Bank("art/props/relay_houses", only)
    def relay_house_1():
        rnd = random.Random(1); hx, hy, H = 3.5, 3.0, 3.3; o = [box((2 * hx - 0.3, 2 * hy - 0.3, H), bevel=0.02, mat=mat("mortar"))]
        o += [courses(rnd, 2 * hx, H, 0.32, (0, -hy + 0.16, 0), "x", [(0.35, 1.45, 0, 2.2), (-2.65, -1.35, 1.2, 1.75), (2.2, 2.75, 1.0, 2.3)]), courses(rnd, 2 * hy, H, 0.32, (hx - 0.16, 0, 0), "y", [(-0.6, 0.05, 0.9, 2.4), (1.2, 2.3, 1.55, 2.05)])]
        o += door("y", hx, hy - 0.05, 0.9, m="plank") + slit("y", hx, hy - 0.05, -2.0, 1.25, 1.1, 0.42, bars=3) + slit("y", hx, hy - 0.05, 2.48, 1.05, 0.36, 1.15, bars=1) + slit("x", hx - 0.05, hy, -0.28, 0.95, 0.42, 1.3, bars=1) + slit("x", hx - 0.05, hy, 1.75, 1.6, 0.9, 0.36, bars=2)
        o += flat_roof(hx, hy, H, 1) + stove_pipe((-2.2, 1.6, H + 0.4), 1.5, 0.12) + small_dish((2.3, 1.2, H + 0.4), 0.85, -0.6, 0.7, rnd, 1.0) + small_dish((1.0, 1.9, H + 0.4), 0.5, -1.4, 0.5, rnd, 0.7)
        o += [face("y", hx, hy, 0.9, 2.55, 1.9, 0.05, 1.0, "tin", tilt=0), snow(1.8, 0.95, (0.9, -hy - 0.5, 2.6), 0.10, 4, 0.4), pipe([(0.0, -hy - 0.95, 2.55), (0.0, -hy - 0.95, 0)], 0.035, mat("plank"), False), pipe([(1.8, -hy - 0.95, 2.55), (1.8, -hy - 0.95, 0)], 0.035, mat("plank"), False)]
        o += [model("Barrel_01", (-0.7, -hy - 0.42, 0), 40, rust=0.5, ash=0.5, grime=0.5), model("SchoolChair_01", (2.1, -hy - 0.5, 0), -20, ash=0.3, grime=0.5), model("wooden_crate_02", (hx + 0.45, -2.4, 0), 85, None, 0.8, ash=0.5, grime=0.4)]
        o += rags((-3.4, -hy - 0.1, 3.5), (3.5, -hy - 0.15, 3.0), 0.55, rnd, 15) + [pipe([(hx + 0.05, 2.6, H + 0.3), (hx + 0.08, 2.4, 2.2), (hx + 0.08, 1.2, 2.5), (hx + 0.08, 0.3, 2.45)], 0.018, mat("rubber"))]
        z = H + 0.4; o += skylight((-1.2, -0.9, z - 0.08), 1.7, 1.1) + skylight((1.3, -1.4, z - 0.08), 0.9, 0.9, bars=1) + [cable([(2.3, 1.2, z + 0.2), (1.7, 0.6, z + 0.12), (0.6, 0.5, z + 0.14), (-0.5, 0.2, z + 0.12), (-1.1, -0.2, z + 0.1)]), cable([(1.0, 1.9, z + 0.2), (0.2, 1.2, z + 0.13), (-1.4, 1.3, z + 0.13), (-2.2, 1.5, z + 0.1)])]
        o += [cyl(0.42, 0.85, (-2.6, 0.1, z), seg=28, bevel=0.02, mat=mat("tin")), box((0.3, 1.5, 0.05), (0.5, -0.9, z + 0.09), (0, 0, 24), mat=mat("plank")), model("wooden_crate_02", (0.2, 2.0, z), 10, 0.45, ash=0.7, grime=0.4), model("SchoolChair_01", (2.4, -0.1, z), 150, ash=0.4, grime=0.5)] + rags((-2.2, 1.6, z + 1.3), (2.3, 1.2, z + 1.0), 0.3, rnd, 12)
        return o + skirts(hx, hy, rnd, [("y", 0.9)])
    def relay_house_2():
        rnd = random.Random(2); o = [box((4.4, 4.4, 4.4), bevel=0.06, mat=mat("forms"))]; o += [courses(rnd, 4.8, 1.3, 0.35, (0, -2.25, 0), "x", [(-1.4, -0.2, 0, 2)]), courses(rnd, 4.8, 1.3, 0.35, (2.25, 0, 0), "y")]
        o += [box((5.4, 5.4, 0.3), (0, 0, 4.2), bevel=0.05, mat=mat("concrete")), box((5.1, 5.1, 2.1), (0, 0, 4.5), bevel=0.05, mat=mat("forms"))]
        for u in (-1.9, 0.0, 1.9): o += [box((0.22, 0.6, 0.5), (u, -2.4, 3.75), bevel=0.03, mat=mat("concrete")), box((0.6, 0.22, 0.5), (2.4, u, 3.75), bevel=0.03, mat=mat("concrete"))]
        o += slit("y", 2.55, 2.55, 0.0, 5.05, 4.1, 0.72, bars=7) + slit("x", 2.55, 2.55, 0.0, 5.05, 4.1, 0.72, bars=7) + slit("y", 2.2, 2.2, 1.3, 1.7, 0.34, 1.5, bars=1) + slit("x", 2.2, 2.2, -1.2, 1.9, 0.34, 1.4, bars=1) + slit("x", 2.2, 2.2, 1.2, 0.9, 0.34, 1.4, bars=1)
        o += put(flat_roof(2.45, 2.45, 0.0, 7), (0, 0, 6.6)) + door("y", 2.2, 2.2, -0.8, m="steel") + [ladder((2.33, 1.75, 0.0), (2.33, 1.75, 4.2)), model("exterior_aircon_unit", (1.6, -2.75, 0), 0, None, 0.9, rust=0.4, grime=0.5)]
        o += [truss((-1.3, 1.2, 7.0), (-1.3, 1.2, 10.2), 0.3, 0.4, 0.018, "steel", 3), yagi((-1.3, 1.2, 9.9), 1.9, -0.7, 11), yagi((-1.3, 1.2, 9.3), 1.4, 1.2, 9), cyl(0.012, 1.4, (-1.3, 1.2, 10.2), mat=mat("steel")), kit.ball(0.06, (-1.3, 1.2, 11.6), mat=mat("redlight"))]
        o += small_dish((1.4, -1.2, 7.0), 0.95, -0.75, 0.65, rnd, 0.9) + speaker((-2.2, -2.6, 6.2), -1.9, 0.3) + speaker((2.75, 2.2, 6.2), 0.1, 0.3)
        o += rags((2.6, -2.6, 6.9), (-1.3, 1.2, 10.0), 0.3, rnd, 11) + rags((-2.3, -2.4, 4.1), (2.3, -2.45, 3.3), 0.35, rnd, 9)
        return o + skirts(2.3, 2.3, rnd, [("y", -0.8)])
    def relay_house_3():
        rnd = random.Random(3); hx, hy, H = 5.0, 2.5, 2.1; o = [box((9.7, 4.7, H), bevel=0.02, mat=mat("mortar"))]
        o += [courses(rnd, 10, H, 0.34, (0, -hy + 0.17, 0), "x", [(-3.05, -1.95, 0, 2.2), (-0.6, 0.6, 0.85, 1.5), (1.7, 3.0, 0.85, 1.5), (3.6, 4.6, 0.85, 1.5), (-4.6, -3.7, 0.85, 1.5)]), courses(rnd, 5.0, H, 0.34, (hx - 0.17, 0, 0), "y")]
        R = 3.3; zc = H - math.sqrt(R * R - 2.62 ** 2) + 0.05; a0 = math.asin(2.62 / R)
        def vault(u, v): a = (v - 0.5) * 2 * a0; return ((u - 0.5) * 10.3, R * math.sin(a), zc + R * math.cos(a) + 0.01 * kit.noise3(u * 20, v * 5))
        o += [kit.grid(vault, 40, 24, 0.16, mat("forms"), 40), kit.prism([(2.4 * math.sin(a) / math.sin(a0) * 1.0, (R * math.cos(a) - math.sqrt(R * R - 2.62 ** 2))) for a in np.linspace(-a0, a0, 16)], 0.3, (hx - 0.2, 0, H), (90, 0, 90), 0, mat("concrete"))]
        o += [box((0.22, 0.05, 0.06), (x, 0, zc + R + 0.06), mat=mat("rust")) for x in (-3, 0, 2)]
        def cap(u, v): a = (v - 0.5) * 1.5 * a0 - 0.05; e = min(1, 9 * min(u, 1 - u, v * 0.7, (1 - v) * 0.7) + 0.35 * kit.noise3(u * 9, v * 4, 2)); return ((u - 0.5) * 10.0, (R + 0.02 + 0.13 * max(-0.6, e)) * math.sin(a), zc + (R + 0.02 + 0.16 * max(-0.6, e)) * math.cos(a) + 0.05 * kit.noise3(u * 12, v * 6))
        o += [kit.grid(cap, 60, 24, mat=mat("snow"))] + stove_pipe((3.6, 1.2, 2.7), 1.7, 0.12) + stove_pipe((-1.6, 1.4, 2.6), 1.0, 0.08)
        for x in (-2.6, 1.4):
            a = -0.42; c = Vector((x, (R + 0.1) * math.sin(a), zc + (R + 0.1) * math.cos(a)))
            o += turned([box((1.35, 0.95, 0.22), (0, 0, -0.08), bevel=0.02, mat=mat("concrete")), box((1.1, 0.7, 0.03), (0, 0, 0.14), mat=mat("warm"))] + [box((0.035, 0.72, 0.05), (-0.55 + 0.275 * i, 0, 0.14), mat=mat("dark")) for i in range(5)] + [box((1.12, 0.035, 0.05), (0, k * 0.35, 0.14), mat=mat("dark")) for k in (-1, 0, 1)], Matrix.Translation(c) @ Euler((-a, 0, 0)).to_matrix().to_4x4())
        o += [cable([(3.6, 1.2, zc + 3.2), (2.6, 0.3, zc + R + 0.2), (0.4, 0.1, zc + R + 0.22), (-1.6, 0.6, zc + R + 0.14), (-4.6, 0.2, zc + R + 0.2)])] + put([yagi((0, 0, 1.6), 1.5, -0.6), cyl(0.03, 1.7, (0, 0, 0), mat=mat("steel"))], (-4.2, 0.3, zc + R))
        for u in (0.0, 2.35, 4.1, -4.15): o += slit("y", hx, hy - 0.05, u, 0.95, 0.8 if u > 0 else 0.7, 0.42, bars=2)
        o += door("y", hx, hy - 0.05, -2.5, m="plank", h=1.85) + put(slit("x", hx + 0.12, hy, 0, 2.15, 0.9, 0.36, bars=2), (0, 0, 0))
        o += [kit.join([cyl(0.09, 0.9, (hx + 0.35, -1.9 + 0.2 * i + 0.1 * (j % 2), 0.1 + 0.17 * j), (0, 90, 0), mat=mat("plank"), seg=10) for j in range(4) for i in range(7 - j % 2)]), snow(1.0, 1.6, (hx + 0.8, -1.3, 0.72), 0.12, 8, 0.4)]
        o += rags((-1.4, -2.7, 2.3), (4.9, -2.75, 2.35), 0.35, rnd, 17, big=1.1) + [model("vintage_day_bed", (1.2, -3.1, 0), 180, None, 0.85, ash=0.4, grime=0.5), model("metal_jerrycan_green", (-0.9, -2.85, 0), 30, ash=0.3), model("metal_jerrycan", (-1.2, -2.95, 0), -20, rust=0.4, ash=0.3)]
        return o + skirts(hx, hy, rnd, [("y", -2.5), ("y", 1.2)])
    def relay_house_4():
        rnd = random.Random(4); hx, hy, H = 3.0, 3.0, 3.9; o = [box((5.9, 5.9, H), bevel=0.05, mat=mat("forms")), courses(rnd, 6.0, 1.6, 0.34, (0, -2.88, 0), "x", [(-2.0, 0.0, 0.9, 1.6)]), courses(rnd, 6.0, 1.6, 0.34, (2.88, 0, 0), "y", [(-1.3, 0.2, 0, 2.2)])]
        o += door("x", hx, hy, -0.55, m="steel") + slit("y", hx, hy, 0.5, 1.75, 2.6, 0.5, bars=6) + slit("y", hx, hy, -2.1, 1.75, 0.4, 1.4, bars=1) + slit("x", hx, hy, 1.7, 1.9, 0.4, 1.4, bars=1) + slit("x", hx, hy, -2.3, 2.2, 0.8, 0.4, bars=2) + flat_roof(hx, hy, H, 12)
        o += [box((2.6, 2.2, 1.7), (-1.3, 1.3, H + 0.3), bevel=0.04, mat=mat("tin")), box((2.8, 2.4, 0.08), (-1.3, 1.3, H + 2.0), (0, 3, 0), mat=mat("tin")), snow(2.6, 2.2, (-1.3, 1.3, H + 2.08), 0.13, 3, 0.3)] + put(slit("y", 1.3, 1.1, 0.2, 0.6, 1.3, 0.55, bars=2), (-1.3, 1.3, H + 0.3)) + put(slit("x", 1.3, 1.1, 0.0, 0.7, 0.8, 0.45, bars=1), (-1.3, 1.3, H + 0.3))
        o += small_dish((1.7, -1.0, H + 0.4), 1.15, -0.55, 0.55, rnd, 1.1) + small_dish((0.2, -2.2, H + 0.4), 0.55, -1.7, 0.8, rnd, 0.6) + [yagi((2.4, 2.4, H + 2.3), 1.6, -0.5), cyl(0.03, 2.4, (2.4, 2.4, H + 0.3), mat=mat("steel"))] + speaker((3.15, -2.8, 3.5), -0.7, 0.34)
        z = H + 0.4; o += skylight((-1.4, -1.6, z - 0.08), 1.2, 0.9, bars=2) + [cable([(1.7, -1.0, z + 0.2), (0.9, -0.2, z + 0.12), (0.3, 0.4, z + 0.14), (0.02, 0.9, z + 0.4)]), cable([(0.2, -2.2, z + 0.2), (-0.3, -1.3, z + 0.12), (-0.5, 0.1, z + 0.13)]), model("wooden_crate_02", (1.9, 1.2, z), 30, 0.5, ash=0.7), model("Barrel_01", (1.0, 2.2, z), 10, rust=0.6, ash=0.6)]
        t = kit.tarp([(3.1, 2.0, 2.85), (4.9, 2.1, 2.25), (4.9, -0.9, 2.2), (3.1, -0.9, 2.85)], 0.2, 0.05, 30, 3, mat("canvas"))
        o += [t] + [pipe([(4.88, y, 0), (4.88, y, 2.24)], 0.035, mat("plank"), False) for y in (2.08, -0.88)] + [model("painted_wooden_bench", (3.45, 1.55, 0), 90, None, 0.9, grime=0.5), model("propane_tank", (-2.1, -3.35, 0), 0, None, 1.0, rust=0.5, ash=0.4), model("metal_tool_chest", (3.35, -1.6, 0), 90, None, 0.9, rust=0.3, ash=0.3)]
        o += rags((3.1, 2.9, 3.7), (4.88, 2.08, 2.3), 0.12, rnd, 6) + rags((-2.9, -3.1, 3.8), (3.0, -3.1, 3.6), 0.6, rnd, 14) + [pipe([(1.7, -3.02, 4.1), (1.72, -3.05, 2.6), (2.4, -3.05, 2.4), (2.45, -3.05, 0.0)], 0.022, mat("rubber")), pipe([(2.75, -3.05, 3.9), (2.75, -3.05, 0.0)], 0.05, mat("rust"), False)]
        return o + skirts(hx, hy, rnd, [("x", -0.55), ("x", -1.5)])
    for f in (relay_house_1, relay_house_2, relay_house_3, relay_house_4): bank.draw(f.__name__, lambda s: s.still(f.__name__, f()))
    bank.sheet.save()


# ---------------------------------------------------------------- the yard

def yard(only=()):
    bank = Bank("art/props/relay_yard", only); R = random.Random; T = {}
    def thing(turn=0.0):
        def keep(f): T[f.__name__] = (f, turn); return f
        return keep
    def feet(rnd, w=1.2, d=1.0, at=(0.2, -0.2), h=0.2): return [snow(w, d, (at[0], at[1], 0), h, rnd.uniform(0, 50), 0.9, round_=True)]

    @thing()
    def beacon():
        rnd = R(1); o = [box((1.9, 1.9, 0.7), bevel=0.05, mat=mat("forms")), truss((0, 0, 0.6), (0, 0, 13.0), 1.0, 0.8, 0.04, "red", 4, 0.42), ladder((0.0, -0.42, 0.7), (0.0, -0.2, 12.9), 0.3), cyl(0.55, 0.06, (0, 0, 12.9), seg=20, mat=mat("steel"))]
        o += [pipe([(0.52 * math.cos(6.283 * i / 20), 0.52 * math.sin(6.283 * i / 20), 13.5) for i in range(21)], 0.014, mat("steel"), False)] + [pipe([(0.52 * math.cos(a), 0.52 * math.sin(a), 12.95), (0.52 * math.cos(a), 0.52 * math.sin(a), 13.5)], 0.012, mat("steel"), False) for a in np.arange(0, 6.2, 0.785)]
        o += [cyl(0.2, 0.12, (0, 0, 12.96), mat=mat("dark")), lathe([(0.17, 0), (0.21, 0.08), (0.22, 0.3), (0.18, 0.46), (0.0, 0.54)], (0, 0, 13.08), mat=mat("redlight")), cyl(0.02, 0.7, (0, 0, 13.6), mat=mat("steel"))] + [pipe([(0.23 * math.cos(a), 0.23 * math.sin(a), 13.08), (0.23 * math.cos(a), 0.23 * math.sin(a), 13.5), (0, 0, 13.66)], 0.009, mat("dark"), False) for a in np.arange(0, 6.2, 1.05)]
        o += [box((0.12, 0.12, 0.2), (0.36, -0.36, 7.1), mat=mat("redlight")), box((0.5, 0.32, 0.8), (0.55, -0.75, 0.7), (0, 0, 0), 0.02, mat("steel")), box((0.1, 0.02, 0.05), (0.45, -0.92, 1.3), mat=mat("redlight")), snow(1.8, 1.8, (0, 0, 0.7), 0.1, 2)]
        for x, y in ((3.0, -1.0), (-0.9, -3.0)): o += rags((0.15 * (x > 0), -0.2, 8.6), (x * 0.36, y * 0.36, 0.66), 0.12, rnd, 14, 0.012, 1.1)
        return o + speaker((0.35, -0.35, 5.4), -0.8, 0.34) + feet(rnd, 2.6, 1.2, (0.2, -1.1), 0.3) + feet(rnd, 1.2, 2.4, (1.15, 0), 0.3)

    def poles(rnd, half=4.0, h=3.3, n=20):
        o = []
        for k in (-1, 1): x = half * k; o += [pipe([(x, 0, 0), (x + 0.03 * k, 0.02, h * 0.5), (x - 0.06 * k, 0, h + 0.15)], 0.055, mat("plank")), pipe([(x - 0.35, 0, h - 0.2), (x + 0.35, 0, h - 0.15)], 0.035, mat("plank"), False), stones([((x + rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), 0.08), (rnd.uniform(0.2, 0.34),) * 3, (rnd.uniform(0, 90),) * 3) for _ in range(7)], rnd)] + feet(rnd, 1.1, 1.0, (x, -0.1), 0.16)
        o += rags((-half + 0.3, 0.02, h - 0.12), (half - 0.3, 0.02, h - 0.1), 0.62, rnd, n) + rags((-half - 0.3, -0.02, h - 0.2), (half + 0.3, -0.05, h - 0.18), 0.35, rnd, n // 2, 0.018)
        return o
    @thing()
    def cable_rags_1(): return poles(R(11))
    @thing(-90)
    def cable_rags_2(): return poles(R(12), 4.0, 3.3, 16)
    @thing()
    def cable_rags_3():
        rnd = R(13); o = [truss((0, 0, 0), (0, 0, 4.6), 0.3, 0.45, 0.02, "steel", 3)]
        for x, y in ((3.2, -0.7), (-1.6, -2.7), (1.0, 2.6)): o += rags((0, 0, 4.5), (x, y, 0.14), 0.18, rnd, 15) + [stones([((x, y, 0.05), (0.46, 0.38, 0.22), (rnd.uniform(-4, 4), rnd.uniform(-4, 4), rnd.uniform(0, 90)))], rnd, "forms"), rubble(26, 0.40, (x, y, 0), rnd.randrange(99), (0.02, 0.07))]
        broken = [((0.42 * math.cos(a) + rnd.uniform(-0.05, 0.05), 0.42 * math.sin(a) + rnd.uniform(-0.05, 0.05), 0.02), (rnd.uniform(0.2, 0.36), rnd.uniform(0.16, 0.28), rnd.uniform(0.10, 0.2)), (rnd.uniform(-12, 12), rnd.uniform(-12, 12), math.degrees(a))) for a in np.arange(0.2, 6.2, 0.9)]
        return o + speaker((0.1, -0.12, 4.0), -0.9, 0.24) + [stones([((0, 0, 0.05), (0.72, 0.66, 0.24), (1, -2, 12)), *broken], rnd, "forms"), rubble(60, 0.85, seed=13, size=(0.02, 0.09))]
    @thing()
    def cable_rags_4():
        rnd = R(14); o = [pipe([(0, 0, 0), (0.05, 0, 1.6), (-0.04, 0.02, 3.7)], 0.06, mat("plank"))]
        for i in range(44): a, z = rnd.uniform(0, 6.283), rnd.uniform(1.5, 3.6); o.append(rag((0.08 * math.cos(a), 0.08 * math.sin(a), z), rnd, None, rnd.uniform(0.3, 0.75), a + 1.57))
        o += [pipe([(-0.04, 0, 3.55), (0.3, -0.3, 3.6)], 0.02, mat("steel"), False), box((0.14, 0.14, 0.2), (0.3, -0.3, 3.32), mat=mat("amber")), box((0.18, 0.18, 0.03), (0.3, -0.3, 3.52), mat=mat("dark"))]
        o += put(radio(rnd, 0.4, "amber"), (0.06, -0.32, 0.12), -8) + [stones([((0.35 * math.cos(a), 0.35 * math.sin(a), 0.07), (0.3, 0.26, 0.22), (0, 0, a * 57)) for a in np.arange(0, 6.2, 0.8)], rnd), rubble(50, 0.75, seed=14, size=(0.02, 0.08))]
        return o

    def steps(rnd, side=1, w=3.0, n=8, tread=0.32, rise=0.2):
        k0 = side * (w / 2 - 0.1); o = []; bl = []
        for i in range(n):
            u = -w / 2
            while u < w / 2 - 0.05: k = min(rnd.uniform(0.5, 1.0), w / 2 - u); bl.append(((u + k / 2, -2.0 + tread * (i + 0.5) + 0.02 * rnd.uniform(-1, 1), rise * (i + 0.5)), (k - 0.015, tread + 0.07, rise), (rnd.uniform(-1, 1),) * 3)); u += k
            o.append(box((w - 0.1, 3.5 - tread * i - 0.3, rise), (0, 1.5 - (3.5 - tread * i - 0.3) / 2, rise * i), bevel=0, mat=mat("mortar")))
        H = rise * n; bl += [((x, y, H + 0.01), (0.72, 0.62, 0.12), (0, 0, rnd.uniform(-2, 2))) for x in (-1.1, -0.36, 0.38, 1.12) for y in (0.95, 1.3)]
        o += [stones(bl, rnd), courses(rnd, 3.5, H * 0.5, 0.3, (k0, 0.0, 0), "y"), courses(rnd, 2.2, H, 0.3, (k0, 0.55, 0), "y")]
        return o + [snow(w, 0.9, (0, 1.1, H + 0.05), 0.09, 4, 0.5), snow(1.6, 0.8, (-0.8, -2.0, 0), 0.24, 5, 0.9, round_=True), snow(0.9, 2.2, (side * (w / 2 + 0.2), -0.4, 0), 0.26, 6, 0.9, round_=True)] + [snow(1.1, 0.28, (rnd.uniform(-0.9, 0.9), -2.0 + tread * (i + 0.6), rise * (i + 1)), 0.07, i, 0.7, round_=True) for i in range(1, n, 1)]
    @thing()
    def stair_stone_1():
        rnd = R(21); o = steps(rnd); o += [stones([((1.1, 1.2, 1.75), (0.5, 0.5, 0.3), (0, 0, 8)), ((1.1, 1.2, 2.0), (0.36, 0.4, 0.26), (0, 0, 30))], rnd), box((0.2, 0.2, 0.26), (1.1, 1.2, 2.13), (0, 0, 20), 0.01, mat("amber")), box((0.26, 0.26, 0.04), (1.1, 1.2, 2.39), (0, 0, 20), mat=mat("dark"))]
        return o + candle((-1.1, 0.8, 1.68), 0.12) + candle((-0.95, 0.9, 1.68), 0.07)
    @thing(-90)
    def stair_stone_2(): return steps(R(22), -1)

    def wall(rnd, w=4.0, h=2.1, ragged=0.0, cap=True):
        o = [courses(rnd, w, h, 0.62, ragged=ragged), box((w - 0.25, 0.4, h * (1 - ragged) * 0.72), bevel=0, mat=mat("mortar"))]
        if cap: o += [stones([((-w / 2 + (i + 0.5) * w / 6, 0, h + 0.07), (w / 6 - 0.02, 0.74, 0.16), (rnd.uniform(-2, 2), rnd.uniform(-3, 3), 0)) for i in range(6)], rnd), snow(w, 0.62, (0, 0, h + 0.14), 0.1, rnd.uniform(0, 9), 0.5)]
        return o + [snow(w * 0.95, 0.9, (rnd.uniform(-0.3, 0.3), -0.55, 0), 0.34, rnd.uniform(0, 9), 0.9, round_=True)]
    @thing()
    def relay_sledge():
        """A sledge with split wood, for the stoves of the camp."""
        rnd = R(36); o = []
        for y in (-0.32, 0.32): o += [pipe([(-0.95, y, 0.03), (0.75, y, 0.03), (1.0, y, 0.12), (1.12, y, 0.34)], 0.028, mat("steel")), *[box((0.05, 0.05, 0.22), (x, y, 0.04), mat=mat("plank")) for x in (-0.75, 0, 0.75)]]
        o += [box((1.9, 0.09, 0.03), (-0.02, y, 0.26), (0, 0, rnd.uniform(-1, 1)), mat=mat("plank")) for y in np.linspace(-0.36, 0.36, 6)] + [pipe([(1.12, -0.32, 0.34), (1.14, 0, 0.36), (1.12, 0.32, 0.34)], 0.02, mat("plank")), pipe([(1.13, 0.1, 0.35), (1.5, -0.15, 0.03), (1.75, -0.4, 0.02), (1.6, -0.62, 0.02)], 0.011, mat("rope"), False)]
        v, f, k, skin = [], [], [], []
        def split(x, y, z, r, long, a, wide):
            n, i = 5, len(v); arc = [a + wide * j / (n - 1) for j in range(n)]
            for e in (-long / 2, long / 2): v.extend([(x, y + e, z)] + [(x + r * math.cos(b), y + e, z + r * math.sin(b)) for b in arc])
            m = n + 1; f.extend([tuple(range(i, i + m)), tuple(range(i + 2 * m - 1, i + m - 1, -1)), (i, i + m, i + m + 1, i + 1), (i + n, i + m + n, i + m, i)]); skin.extend([0] * 4)
            for j in range(1, n): f.append((i + j, i + m + j, i + m + j + 1, i + j + 1)); skin.append(1)
        for side in (-0.24, 0.24):
            for row in range(5):
                x = -0.86 + 0.07 * row + rnd.uniform(0, 0.05)
                while x < 0.80 - 0.09 * row: r = rnd.uniform(0.10, 0.14); split(x + r * 0.7, side + rnd.gauss(0, 0.025), 0.35 + row * 0.115 + rnd.uniform(-0.01, 0.02), r, rnd.uniform(0.40, 0.47), rnd.uniform(0, 6.283), rnd.uniform(1.5, 2.9)); x += r * 1.35
        for _ in range(5): split(rnd.uniform(-0.9, 0.7), rnd.uniform(-0.95, -0.65), 0.06, 0.11, 0.42, rnd.uniform(0, 6.283), 2.0)
        wood = kit._mesh("split", v, f, mat("fresh_wood")); wood.data.materials.append(mat("plank")); wood.data.polygons.foreach_set("material_index", skin); o.append(wood)
        for x in (-0.5, 0.42): o.append(pipe([(x, -0.5, 0.28), (x + 0.01, -0.5, 0.80), (x + 0.02, -0.2, 0.95), (x + 0.02, 0.2, 0.95), (x, 0.5, 0.80), (x, 0.5, 0.28)], 0.012, mat("rope")))
        return o + [snow(1.4, 0.8, (-0.05, 0.02, 0.86), 0.10, 36, 0.8, round_=True)] + feet(rnd, 2.2, 0.8, (0.0, 0.2), 0.12)

    @thing()
    def wall_stone_1(): return wall(R(31))
    @thing(-90)
    def wall_stone_2(): return wall(R(32))
    @thing()
    def wall_stone_3():
        rnd = R(33); o = [box((0.7, 0.7, 2.6), bevel=0, mat=mat("mortar"))]
        for a in range(4): o += put(courses(rnd, 1.0, 2.6, 0.3, (0, -0.36, 0), "x", size=(0.3, 0.55)), (0, 0, 0), 90 * a)
        o += [stones([((0, 0, 2.68), (1.15, 1.15, 0.2), (1, 1, 2))], rnd), box((0.24, 0.24, 0.34), (0, 0, 2.78), (0, 0, 15), 0.01, mat("amber")), box((0.32, 0.32, 0.05), (0, 0, 3.12), (0, 0, 15), mat=mat("dark"))] + [pipe([(0.13 * x, 0.13 * y, 2.78), (0.13 * x, 0.13 * y, 3.12)], 0.012, mat("dark"), False) for x in (-1, 1) for y in (-1, 1)]
        return o + rags((0.1, -0.55, 2.55), (0.5, -0.4, 1.7), 0.05, rnd, 4) + [snow(1.6, 0.9, (0.1, -0.6, 0), 0.3, 3, 0.9, round_=True), snow(0.9, 1.4, (0.65, 0, 0), 0.26, 8, 0.9, round_=True)]
    @thing()
    def wall_stone_4():
        rnd = R(34); o = put(wall(rnd, 2.5), (0.75, 0, 0)) + put(wall(rnd, 1.6, 2.1), (0, -1.2, 0), 90); return o + [stones([((0, 0, 2.2), (0.85, 0.85, 0.22), (0, 0, 4))], rnd)]
    @thing()
    def wall_stone_5():
        rnd = R(35); return wall(rnd, 4.0, 1.7, 0.75, False) + [stones([((rnd.uniform(-1.7, 1.7), -0.45 - abs(rnd.gauss(0, 0.4)), 0.1), (rnd.uniform(0.25, 0.55), rnd.uniform(0.2, 0.4), rnd.uniform(0.16, 0.28)), (rnd.uniform(-25, 25), rnd.uniform(-25, 25), rnd.uniform(0, 180))) for _ in range(16)], rnd), rubble(40, 1.5, (0, -0.6, 0), 5, (0.03, 0.09)), kit.join([pipe([(0.6, 0, 0.7), (0.8, 0.1, 1.5), (1.1, 0, 1.8)], 0.012, mat("rust")), pipe([(0.4, 0.1, 0.6), (0.3, 0.1, 1.4)], 0.012, mat("rust"))])]

    def drift(w, d, h, seed, *more):
        rnd = R(600 + seed)
        foot = [((lambda a, k: (0.5 * w * k * math.cos(a), 0.5 * d * k * math.sin(a), 0.0))(rnd.uniform(-2.6, 0.9), rnd.uniform(0.72, 1.02))) for _ in range(7)]
        return [dune(w, d, (0, 0, 0), h, seed), *[rubble(7, 0.22, p, rnd.randrange(99), (0.015, 0.06)) for p in foot], *[kit.debris(8, 0.3, [mat("dark"), mat("rubber")], (0.012, 0.05), 0.8, rnd.randrange(99), p) for p in foot[:4]], *more]
    @thing()
    def drift_1(): return drift(3.4, 1.8, 0.5, 1)
    @thing()
    def drift_2(): return drift(2.2, 2.0, 0.42, 2, rubble(9, 0.8, (0.1, -0.1, 0.12), 4, (0.05, 0.14)))
    @thing()
    def drift_3(): return drift(4.8, 2.6, 0.7, 3, *[model("rusted_wheel_rim_01", (1.0, -0.6, 0.12), 20, None, 1.0, ash=0.6)])
    @thing(-90)
    def drift_4(): return drift(3.8, 1.7, 0.55, 4, pipe([(-1.4, -0.3, 0.1), (-0.9, -0.2, 0.75), (-0.5, -0.25, 0.3)], 0.02, mat("rust")))

    @thing()
    def antenna_1():
        rnd = R(41); o = [box((0.9, 0.9, 0.3), bevel=0.04, mat=mat("concrete")), cyl(0.045, 5.9, (0, 0, 0.3), mat=mat("steel")), yagi((0, 0, 6.0), 2.4, -0.5, 13, 0.016), yagi((0, 0, 5.3), 1.8, -1.6, 10), yagi((0, 0, 4.7), 1.2, 0.6, 7), box((0.26, 0.16, 0.36), (0, -0.1, 1.5), mat=mat("back"))]
        return o + rags((0, 0, 4.4), (0.45, -0.45, 0.3), 0.06, rnd, 7) + [pipe([(0, 0, 4.4), (-0.42, 0.3, 0.3)], 0.008, mat("rubber"), False), pipe([(0.05, 0, 5.2), (0.06, -0.03, 2.5), (0.05, -0.12, 1.8)], 0.012, mat("rubber"))] + feet(rnd)
    @thing()
    def antenna_2():
        rnd = R(42); o = [box((1.9, 1.9, 0.25), bevel=0.04, mat=mat("forms")), box((0.8, 0.5, 1.2), (0.35, -0.45, 0.25), bevel=0.02, mat=mat("back")), box((0.5, 0.02, 0.12), (0.35, -0.71, 1.1), mat=mat("green"))]
        for x, y, h in ((-0.65, -0.6, 3.4), (-0.65, 0.6, 4.2), (0.65, 0.6, 3.8), (0.0, 0.1, 5.0)): o += [cyl(0.05, 0.5, (x, y, 0.25), mat=mat("back")), cyl(0.022, h, (x, y, 0.6), r2=0.008, mat=mat("white")), cyl(0.07, 0.07, (x, y, 0.75), mat=mat("copper"))] + [pipe([(x, y, h * 0.55), (x + 0.3 * math.cos(a), y + 0.3 * math.sin(a), h * 0.55 - 0.05)], 0.006, mat("steel"), False) for a in (0, 1.57, 3.14, 4.71)]
        return o + [kit.cable((-0.65, 0.6, 3.9), (0.65, 0.6, 3.6), 0.2, 0.007, mat("copper")), kit.cable((-0.65, -0.6, 3.2), (0.0, 0.1, 4.2), 0.2, 0.007, mat("copper"))] + rags((0.65, 0.6, 3.2), (0.0, 0.1, 3.9), 0.25, rnd, 5) + [snow(1.8, 1.8, (0, 0, 0.25), 0.08, 6)] + feet(rnd, 2.4, 1.0, (0.1, -1.1), 0.25)
    @thing()
    def antenna_3():
        rnd = R(43); o = [box((1.9, 1.9, 0.45), bevel=0.05, mat=mat("forms")), truss((0, 0, 0.4), (0, 0, 11.2), 1.15, 0.9, 0.04, "steel", 4, 0.4), ladder((-0.1, -0.5, 0.45), (-0.1, -0.22, 11), 0.3), cyl(0.06, 0.12, (0, 0, 11.3), mat=mat("dark")), kit.ball(0.09, (0, 0, 11.5), mat=mat("redlight"))]
        for a, z, r in ((-0.6, 9.2, 0.55), (-1.9, 8.1, 0.42), (0.5, 7.2, 0.42), (-0.9, 6.0, 0.6)): o += turned([cyl(r, 0.24, seg=36, mat=mat("white")), lathe([(r * 0.98, 0.24), (r * 0.6, 0.31), (0, 0.34)], seg=36, mat=mat("canvas"))], pointing((0.38 * math.cos(a), 0.38 * math.sin(a), z), a, 0))
        for a in (-0.2, -1.4, 1.0, 2.6): o += put([box((0.1, 0.24, 1.5), (0.5, 0, 9.7), bevel=0.02, mat=mat("white")), pipe([(0.2, 0, 10.2), (0.5, 0, 10.2)], 0.018, mat("steel"), False)], (0, 0, 0), math.degrees(a))
        return o + rags((0.3, -0.3, 6.8), (0.95, -0.95, 0.5), 0.15, rnd, 11, 0.012, 1.1) + [box((0.6, 0.4, 1.1), (0.4, -0.85, 0.45), bevel=0.02, mat=mat("steel")), snow(1.8, 1.8, (0, 0, 0.45), 0.08, 6)] + feet(rnd, 2.6, 1.1, (0.1, -1.15), 0.3)

    @thing()
    def bench_fine():
        rnd = R(51); o = [box((2.5, 0.95, 0.07), (0, 0, 0.83), mat=mat("wood"))] + [box((0.07, 0.07, 0.83), (x, y, 0), mat=mat("steel")) for x in (-1.15, 1.15) for y in (-0.38, 0.38)] + [box((0.55, 0.75, 0.7), (-0.8, 0, 0.12), mat=mat("back"))] + [box((0.5, 0.02, 0.19), (-0.8, -0.385, 0.17 + 0.22 * i), mat=mat("steel")) for i in range(3)] + [box((0.12, 0.03, 0.02), (-0.8, -0.41, 0.26 + 0.22 * i), mat=mat("brass")) for i in range(3)]
        o += [box((2.5, 0.05, 1.05), (0, 0.46, 0.9), mat=mat("plank")), box((2.3, 0.2, 0.03), (0, 0.36, 1.45), mat=mat("wood")), box((2.3, 0.2, 0.03), (0, 0.36, 1.78), mat=mat("wood"))]
        o += [model("industrial_microscope", (-0.25, 0.08, 0.9), 160, 0.46, dust=0.2), model("desk_lamp_arm_01", (0.95, 0.2, 0.9), 200, 0.62, dust=0.2, wear=0.3), model("circuit_board", (0.42, -0.12, 0.905), 15, None, 1.6), model("retro_multimeter", (0.05, -0.28, 0.9), -10, 0.2, dust=0.2), model("magnifying_glass_01", (0.72, -0.3, 0.9), 40, None, 1.2)]
        for i, (x, r) in enumerate(((-1.0, 0.085), (-0.75, 0.11), (-0.45, 0.07), (0.85, 0.12), (1.08, 0.06))): o += turned([cyl(r, 0.02, seg=28, mat=lens()), lathe([(r, -0.01), (r * 1.14, -0.01), (r * 1.14, 0.03), (r, 0.03)], seg=28, mat=mat("brass"))], Matrix.Translation((x, 0.40, 1.21)) @ Euler((math.radians(76), 0, 0)).to_matrix().to_4x4())
        for i in range(13): x = -1.05 + 0.175 * i; o.append(cyl(rnd.uniform(0.03, 0.05), rnd.uniform(0.08, 0.2), (x, 0.36, rnd.choice((1.48, 1.81))), mat=mat(rnd.choice(("copper", "brass", "back", "dark", "red"))), seg=16))
        o += put(radio(rnd, 0.36, "green"), (0.2, 0.33, 0.9), 0) + put(radio(rnd, 0.3, "amber"), (-1.02, 0.1, 0.9), 25) + [box((0.24, 0.05, 0.02), (0.62, 0.0, 1.38), (0, 12, 20), mat=mat("bulb")), pipe([(0.42, -0.05, 0.93), (0.6, -0.35, 0.95), (0.85, -0.5, 0.7), (1.0, -0.55, 0.05)], 0.008, mat("copper")), model("GreenChair_01", (0.3, -0.85, 0), 165, None, 0.9, grime=0.5, dust=0.3)]
        return o + rags((-1.2, 0.42, 1.92), (1.2, 0.42, 1.95), 0.12, rnd, 6, 0.006, 0.45)

    @thing()
    def hearth_oil():
        rnd = R(52); o = [lathe([(0.0, 0.12), (0.40, 0.12), (0.46, 0.2), (0.50, 0.62), (0.47, 0.64), (0.42, 0.62), (0.36, 0.34), (0.0, 0.30)], seg=36, mat=mat("rust")), cyl(0.36, 0.04, (0, 0, 0.44), mat=embers())] + [box((0.09, 0.09, 0.16), (0.36 * math.cos(a), 0.36 * math.sin(a), 0), (0, 0, math.degrees(a)), mat=mat("rust")) for a in (0.5, 2.6, 4.7)]
        o += [stones([((0.72 * math.cos(a), 0.72 * math.sin(a), 0.08), (0.36, 0.26, 0.2), (rnd.uniform(-8, 8), rnd.uniform(-8, 8), math.degrees(a) + 90)) for a in np.arange(0, 6.2, 0.52)], rnd), pipe([(-0.5, 0.2, 0.3), (-0.8, 0.5, 0.35), (-0.9, 0.7, 1.2)], 0.022, mat("copper")), model("metal_jerrycan", (-0.95, 0.75, 0.62), 30, None, 1.0, rust=0.4), box((0.5, 0.4, 0.62), (-0.95, 0.78, 0), (0, 0, 20), mat=mat("plank"))]
        o += [pipe([(0.62 * math.cos(a), 0.62 * math.sin(a), 0), (0, 0, 1.45)], 0.018, mat("steel"), False) for a in (0.2, 2.3, 4.4)] + [pipe([(0, 0, 1.42), (0, 0, 1.12)], 0.007, mat("dark"), False), model("vintage_electric_kettle", (0, 0, 0.86), 30, 0.27, soot=0.5), model("folding_wooden_stool", (0.95, -0.7, 0), 30, grime=0.4), model("wooden_crate_02", (0.35, -1.2, 0), 75, 0.38, grime=0.5)]
        return o + [rubble(14, 1.0, (0, 0, 0), 3, (0.02, 0.05))]

    @thing()
    def bell_speaker():
        rnd = R(53); o = [box((0.24, 0.24, 3.0), (x, 0, 0), (0, 0, 0), 0.02, mat("plank")) for x in (-0.95, 0.95)] + [box((2.7, 0.26, 0.24), (0, 0, 2.95), bevel=0.02, mat=mat("plank")), box((2.9, 0.7, 0.05), (0, -0.18, 3.32), (14, 0, 0), mat=mat("tin")), box((2.9, 0.7, 0.05), (0, 0.18, 3.32), (-14, 0, 0), mat=mat("tin")), snow(2.8, 0.9, (0, 0, 3.42), 0.10, 5, 0.4)]
        o += [pipe([(x * 0.95, 0, 2.3), (x * 0.5, 0, 2.95)], 0.05, mat("plank"), False) for x in (-1, 1)] + turned(speaker((0, 0, 0), 0, 0.62, 0, "brass"), Matrix.Translation((0, 0, 2.15)) @ Matrix.Rotation(math.radians(90), 4, "Y")) + [pipe([(0, 0, 2.95), (0, 0, 2.65)], 0.02, mat("steel"), False)]
        o += speaker((-0.62, -0.1, 2.62), -1.9, 0.24) + speaker((0.62, -0.1, 2.62), -1.2, 0.24, m="back") + [pipe([(0.04, 0, 2.7), (0.4, -0.05, 2.86), (0.8, -0.1, 2.7), (0.9, -0.14, 1.4), (0.9, -0.14, 1.1)], 0.012, mat("rubber")), box((0.26, 0.14, 0.36), (0.95, -0.17, 0.9), mat=mat("back")), box((0.08, 0.02, 0.04), (0.95, -0.245, 1.16), mat=mat("redlight")), pipe([(0, 0, 1.6), (0.02, -0.02, 1.2), (0, 0, 0.95)], 0.012, cloth(2))]
        for x in (-0.95, 0.95): o.append(stones([((x + 0.26 * math.cos(a), 0.26 * math.sin(a), 0.12), (0.32, 0.26, 0.26), (rnd.uniform(-9, 9), 0, a * 57)) for a in np.arange(0, 6.2, 1.05)], rnd))
        return o + [rag((x, -0.13, 2.9), rnd, 0.12, 0.6, 0) for x in (-1.2, -0.8, 0.35, 1.22)] + [snow(3.0, 1.1, (0, -0.4, 0), 0.2, 8, 0.9, round_=True)]

    @thing()
    def generator_relay():
        rnd = R(54); o = [courses(rnd, 3.0, 0.95, 0.3, (0, 0.85, 0), "x"), courses(rnd, 1.6, 0.95, 0.3, (-1.35, 0, 0), "y"), box((1.9, 0.95, 0.16), (0.1, -0.1, 0), mat=mat("rust")), box((0.75, 0.75, 0.85), (0.68, -0.1, 0.16), bevel=0.03, mat=mat("back")), box((0.95, 0.6, 0.62), (-0.22, -0.1, 0.2), bevel=0.05, mat=mat("steel")), cyl(0.27, 0.42, (-0.72, -0.1, 0.55), (0, -90, 0), mat=mat("rust"))]
        o += [box((0.5, 0.02, 0.32), (0.68, -0.485, 0.55), mat=mat("dark")), box((0.13, 0.02, 0.06), (0.56, -0.5, 0.74), mat=mat("green")), box((0.05, 0.02, 0.05), (0.76, -0.5, 0.74), mat=mat("redlight")), cyl(0.05, 0.02, (0.62, -0.49, 0.62), (90, 0, 0), mat=mat("white")), cyl(0.05, 0.02, (0.78, -0.49, 0.62), (90, 0, 0), mat=mat("white"))] + [cyl(0.05, 0.16, (-0.5 + 0.2 * i, -0.1, 0.8), mat=mat("copper"), seg=14) for i in range(4)] + [box((0.02, 0.6, 0.02), (1.06, -0.1, 0.3 + 0.07 * i), mat=mat("dark")) for i in range(8)]
        o += [pipe([(-0.5, 0.1, 0.8), (-0.8, 0.3, 1.1), (-1.1, 0.4, 1.3), (-1.1, 0.4, 2.35)], 0.055, mat("rust")), model("Barrel_01", (1.2, 0.55, 0), 40, rust=0.5, ash=0.5, grime=0.6), model("metal_jerrycan_green", (-0.6, -0.8, 0), 15, ash=0.2, grime=0.4), model("metal_jerrycan", (-0.95, -0.75, 0), -30, rust=0.5, ash=0.2)]
        o += [pipe([(x, y, 0), (x, y, z)], 0.035, mat("plank"), False) for x, y, z in ((-1.45, -0.85, 1.75), (1.45, -0.85, 1.7), (1.45, 0.85, 2.15), (-1.45, 0.85, 2.2))]
        o.append(kit.corrugated(3.2, 2.0, (0, 1.05, 2.22), (104, 0, 0), mat=mat("rust"), seed=3)); o += [snow(3.1, 1.85, (0, 0.08, 1.99), 0.09, 4, 0.5, slope=0.249)] + [pipe([(1.0, -0.3, 0.5), (1.4, -0.5, 0.15), (1.55, -1.0, 0.03), (1.0, -1.25, 0.02)], 0.022, mat("rubber")), pipe([(1.0, -0.2, 0.5), (1.45, -0.35, 0.1), (1.7, -0.7, 0.03)], 0.022, mat("rubber"))]
        return o + feet(rnd, 1.4, 0.8, (-0.6, -1.0), 0.18)

    @thing()
    def shrine_of_radios():
        rnd = R(55); o = [box((2.9, 1.3, 0.4), (0, -0.25, 0), bevel=0.02, mat=mat("plank")), box((2.3, 0.85, 0.42), (0, -0.05, 0.4), bevel=0.02, mat=mat("wood")), box((1.6, 0.5, 0.42), (0, 0.1, 0.82), bevel=0.02, mat=mat("plank"))]; o.append(courses(rnd, 3.0, 0.5, 0.25, (0, 0.42, 0), "x"))
        o += [model("television_02", (0.05, 0.12, 1.24), 0, 0.5, dust=0.4, grime=0.4), model("boombox", (0.78, -0.16, 0.82), -8, None, 1.0, dust=0.4, grime=0.4), model("vintage_radio_transceiver", (-0.72, -0.14, 0.82), 10, None, 1.0, dust=0.4), model("boombox", (-0.95, -0.55, 0.4), 16, None, 0.9, dust=0.5, grime=0.5), model("cassette_player", (1.12, -0.6, 0.4), -20, None, 1.2, dust=0.3)]
        x = -1.3
        for z, y, x0, x1 in ((1.24, 0.12, -0.75, -0.3), (1.24, 0.12, 0.42, 0.8), (0.82, -0.2, -0.2, 0.55), (0.4, -0.58, -0.45, 1.0), (0.0, -1.0, -1.3, 1.35)):
            x = x0
            while x < x1: w = rnd.uniform(0.26, 0.44); o += put(radio(rnd, w), (x + w / 2, y + rnd.uniform(-0.06, 0.06), z), rnd.uniform(-16, 16)); x += w + rnd.uniform(0.01, 0.06)
        o += put(radio(rnd, 0.42, "amber"), (0.05, 0.12, 1.74), 6) + put(radio(rnd, 0.3, "green"), (0.02, 0.12, 2.0), -10) + put(radio(rnd, 0.34, "amber"), (0.78, -0.12, 1.12), 8) + put(radio(rnd, 0.3, "amber"), (-0.7, -0.1, 1.13), -10) + speaker((0.05, 0.05, 2.45), -1.45, 0.28, -4, "brass") + [pipe([(0.05, 0.2, 1.24), (0.05, 0.25, 2.45)], 0.02, mat("steel"), False)]
        o += [pipe([(-0.5, 0.3, 1.2), (-0.8, 0.35, 2.4), (-0.75, 0.3, 3.2)], 0.018, mat("steel")), pipe([(0.9, 0.35, 0.8), (1.05, 0.35, 2.3), (1.2, 0.3, 3.0)], 0.016, mat("steel"))] + rags((-0.75, 0.3, 3.15), (1.2, 0.3, 2.95), 0.4, rnd, 9, 0.008, 0.8) + rags((-1.45, -0.6, 0.75), (1.45, -0.6, 0.8), 0.2, rnd, 9, 0.007, 0.45)
        for x, y, z in ((-1.35, -0.75, 0.4), (-1.25, -0.8, 0.4), (-0.6, -0.8, 0.4), (0.3, -0.83, 0.4), (1.35, -0.8, 0.4), (-0.35, -0.42, 0.82), (0.25, -0.42, 0.82), (-1.1, -1.05, 0), (-0.95, -1.12, 0), (0.6, -1.2, 0), (0.7, -1.12, 0)): o += candle((x, y, z), rnd.uniform(0.05, 0.16))
        return o + [pipe([(rnd.uniform(-1.2, 1.2), -0.3, z), (rnd.uniform(-1.2, 1.2), -0.75, z * 0.6), (rnd.uniform(-1.3, 1.3), -0.95, 0.05), (rnd.uniform(-1.3, 1.3), -1.3, 0.02)], 0.008, mat("rubber")) for z in (1.0, 0.8, 1.2, 0.5, 0.6)] + [snow(3.4, 0.7, (0, 0.6, 0), 0.25, 5, 0.9, round_=True)]

    @thing()
    def relay_gate():
        rnd = R(56); o = []
        for k in (-1, 1): y = 3.5 * k; o += [box((0.75, 0.75, 4.0), (0, y, 0), bevel=0.02, mat=mat("mortar"))] + [x for a in range(4) for x in put(courses(rnd, 1.05, 3.9, 0.3, (0, -0.4, 0), "x", size=(0.3, 0.6)), (0, y, 0), 90 * a)] + [stones([((0, y, 4.0), (1.25, 1.25, 0.24), (1, 0, 2))], rnd), snow(1.1, 1.1, (0, y, 4.1), 0.12, 3 + k, 0.5)]
        o += [truss((0, -3.4, 3.65), (0, 3.4, 3.65), 0.42, 0.5, 0.03, "rust"), box((0.06, 3.4, 0.74), (0.37, 0.0, 3.36), (0, 0, 0), 0.01, mat("tin")), snow(0.4, 6.0, (0, 0, 3.84), 0.08, 8, 0.6)]
        o += letters("RELAY", (0.42, 0, 3.50), 0.52) + speaker((0.3, 2.35, 3.95), 0.1, 0.36) + speaker((0.3, -2.35, 3.95), -0.5, 0.3)
        for y in (-2.6, 2.6): o += [box((0.3, 0.2, 0.1), (0.62, y, 3.2), mat=mat("dark")), box((0.22, 0.14, 0.05), (0.62, y, 3.15), mat=mat("bulb")), pipe([(0.2, y, 3.5), (0.62, y, 3.3)], 0.018, mat("steel"), False)]
        o += rags((0.1, -2.9, 3.4), (0.1, 2.9, 3.4), 0.42, rnd, 24) + rags((-0.1, -2.9, 3.6), (-0.1, 2.9, 3.6), 0.25, rnd, 18)
        return o + [snow(1.6, 1.8, (0.4, -3.9, 0), 0.32, 5, 0.9, round_=True), snow(1.7, 1.5, (0.5, 3.4, 0), 0.32, 15, 0.9, round_=True)]

    @thing()
    def relay_lamp():
        rnd = R(57); o = [pipe([(0, 0, 0), (0.02, 0, 1.4), (0, 0, 2.75), (0.18, 0, 2.95), (0.45, 0, 2.92)], 0.035, mat("steel")), cyl(0.17, 0.13, (0.45, 0, 2.78), r2=0.05, mat=mat("red")), kit.ball(0.075, (0.45, 0, 2.74), mat=mat("bulb")), box((0.24, 0.16, 0.34), (0, -0.1, 1.05), mat=mat("back")), stones([((0.25 * math.cos(a), 0.25 * math.sin(a), 0.09), (0.28, 0.24, 0.22), (0, 0, a * 57)) for a in np.arange(0, 6.2, 1.05)], rnd)]
        return o + [rag((0, -0.04, 2.5), rnd, 0.12, 0.45), rag((0.03, 0, 2.2), rnd, 0.1, 0.4)] + feet(rnd, 1.1, 0.9, (0.05, -0.1), 0.14)
    @thing()
    def relay_spool():
        rnd = R(58); o = []
        for x in (-0.3, 0.3): o += turned([cyl(0.6, 0.06, (0, 0, -0.03), seg=40, mat=mat("plank"))], Matrix.Translation((x, 0, 0.6)) @ Matrix.Rotation(1.5708, 4, "Y"))
        o += turned([cyl(0.38, 0.54, (0, 0, -0.27), seg=36, mat=mat("rubber"))] + [pipe([(0.39 * math.cos(a), 0.39 * math.sin(a), -0.26 + 0.045 * i) for a in np.arange(0, 6.3, 0.26)], 0.022, mat("rubber"), False) for i in range(12)], Matrix.Translation((0, 0, 0.6)) @ Matrix.Rotation(1.5708, 4, "Y"))
        return o + [pipe([(0.1, -0.4, 0.55), (0.1, -0.5, 0.1), (0.3, -0.8, 0.03), (0.9, -0.9, 0.02), (1.1, -0.5, 0.02)], 0.022, mat("rubber")), snow(0.7, 0.5, (0, 0, 1.17), 0.08, 3, 0.9, round_=True)] + feet(rnd, 1.4, 0.8, (0, -0.3), 0.16)
    @thing()
    def relay_listener():
        rnd = R(59); o = [model("SchoolChair_01", (-0.35, 0.3, 0), 60, None, 1.0, grime=0.5, ash=0.2), box((0.95, 0.55, 0.6), (0.4, -0.35, 0), (0, 0, 8), mat=mat("plank")), model("vintage_radio_transceiver", (0.35, -0.3, 0.6), 160, None, 1.0, dust=0.3)] + put(radio(rnd, 0.42, "amber"), (0.72, -0.32, 0.6), -12)
        o += turned([lathe([(0.03, 0), (0.05, 0.01), (0.05, 0.035), (0.0, 0.04)], (0, -0.09, 0), mat=mat("dark")), lathe([(0.03, 0), (0.05, 0.01), (0.05, 0.035), (0.0, 0.04)], (0, 0.09, 0), mat=mat("dark")), pipe([(0, -0.09, 0.02), (-0.09, -0.07, 0.02), (-0.12, 0, 0.02), (-0.09, 0.07, 0.02), (0, 0.09, 0.02)], 0.009, mat("steel"))], Matrix.Translation((-0.3, 0.25, 0.47)) @ Euler((0.2, 0, 0.8)).to_matrix().to_4x4()) + [pipe([(-0.3, 0.2, 0.48), (-0.1, 0.05, 0.3), (0.1, -0.1, 0.4), (0.3, -0.2, 0.68)], 0.006, mat("rubber"))]
        o += [pipe([(-0.95, y, 0), (-0.95, y, 2.15)], 0.03, mat("plank"), False) for y in (-0.8, 0.95)] + [pipe([(0.95, y, 0), (0.95, y, 1.75)], 0.03, mat("plank"), False) for y in (-0.85, 0.95)] + [kit.tarp([(-1.0, 1.0, 2.15), (1.0, 1.0, 1.78), (1.0, -0.88, 1.74), (-1.0, -0.84, 2.1)], 0.2, 0.05, 30, 2, mat("tarp"))]
        return o + candle((0.12, -0.52, 0.6), 0.09) + [box((0.16, 0.12, 0.09), (-0.75, -0.4, 0), mat=mat("back"))] + rags((0.95, 0.95, 1.72), (0.95, -0.85, 1.72), 0.1, rnd, 6, 0.006, 0.6) + feet(rnd, 1.0, 1.4, (-0.8, 0.8), 0.2)
    @thing()
    def relay_crates():
        rnd = R(60); return [model("old_military_crate", (-0.3, 0.05, 0), 5, None, 1.0, ash=0.5, grime=0.4), model("wooden_crate_02", (0.5, 0.1, 0), -12, 0.55, ash=0.5, grime=0.4), model("plastic_crate_02", (-0.25, 0.0, 0.42), 14, None, 0.9, dust=0.5), model("portable_cassette_player", (0.5, 0.05, 0.55), 20, None, 1.4, dust=0.3)] + put(radio(rnd, 0.34, None), (0.55, -0.42, 0), 30) + feet(rnd, 1.6, 0.8, (0, -0.3), 0.16)

    def antenna_4(s):
        base = [box((0.9, 0.9, 0.3), bevel=0.04, mat=mat("forms")), truss((0, 0, 0.3), (0, 0, 3.4), 0.4, 0.45, 0.022, "steel", 3), cyl(0.12, 0.3, (0, 0, 3.4), mat=mat("back")), box((0.36, 0.3, 0.5), (0.05, -0.2, 0.9), mat=mat("back")), box((0.07, 0.02, 0.05), (0.05, -0.36, 1.25), mat=mat("green")), snow(0.8, 0.8, (0, 0, 0.3), 0.06, 3), snow(1.4, 0.8, (0.1, -0.55, 0), 0.2, 9, 0.9, round_=True)]
        def curve(u, v): a = (u - 0.5) * 1.9; return (0.75 - 1.05 * math.cos(a) + 0.0, 1.35 * math.sin(a), 3.95 + (v - 0.5) * 0.62)
        spin = [kit.grid(curve, 28, 6, 0.012, mat("white")), box((0.3, 0.24, 0.16), (0.0, 0, 3.72), mat=mat("back")), pipe([(-0.2, 0, 3.8), (0.5, 0, 3.72), (0.62, 0, 3.95)], 0.02, mat("steel")), box((0.1, 0.24, 0.1), (0.62, 0, 3.92), mat=mat("copper"))] + [pipe([curve(u, 0.0), curve(u, 1.0)], 0.014, mat("steel"), False) for u in (0, 0.25, 0.5, 0.75, 1)] + [pipe([curve(u / 12, v) for u in range(13)], 0.014, mat("steel"), False) for v in (0, 1)]
        hub = bpy.data.objects.new("hub", None); bpy.context.scene.collection.objects.link(hub)
        for x in spin: x.parent = hub
        n = 20
        def pose(i): hub.rotation_euler.z = -6.28318 * i / n
        s.anim("antenna_4", [*base, hub], n, pose, fps=7, dirs=1)
    for name, (f, turn) in T.items(): bank.draw(name, lambda s: s.still(name, f(), turn=turn))
    bank.draw("antenna_4", antenna_4); bank.sheet.save()


def lens():
    if "lens" not in MATS: MATS["lens"] = lit("lens", ("#b9d6d8", "#4d6a70"), 0.25, 9)
    return MATS["lens"]


def embers():
    if "embers" not in MATS: MATS["embers"] = lit("embers", ("#ffb24a", "#7a1c06"), 1.0, 16)
    return MATS["embers"]


def letters(text, at, size, m="white", turn=90, deep=0.006):
    """Raised letters that face Blender -Y, or +X with a turn of 90."""
    cu = bpy.data.curves.new("letters", "FONT"); cu.body = text; cu.size = size * 1.12; cu.align_x = "CENTER"; cu.extrude = deep; cu.space_character = 1.2
    cu.font = bpy.data.fonts.load(str(kit.fetch("https://raw.githubusercontent.com/google/fonts/main/ofl/barlowcondensed/BarlowCondensed-SemiBold.ttf", kit.SOURCES / "relay" / "fonts" / "BarlowCondensed-SemiBold.ttf")), check_existing=True)
    o = bpy.data.objects.new("letters", cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(mat(m) if isinstance(m, str) else m); o = kit.join([o]); o.data.attributes.new("tone", "FLOAT", "POINT")
    o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X")); return [o]


if __name__ == "__main__":
    import time
    parts = ("great", "dishes", "houses", "yard"); got = kit.args(); ids = tuple(a for a in got if a not in parts)
    for part in [a for a in got if a in parts] or parts: t = time.time(); MATS.clear(); kit.reset(); globals()[part](ids); print(part, round(time.time() - t), "s", flush=True)

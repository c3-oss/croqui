"""The three hands: porter, fitter, lookout. Bodies put together out of what was there.

    tools/heavy blender -b --factory-startup -P forge/hands.py -- porter fitter lookout
    ... -- porter=idle:0,walk:2 --zoom 2   chosen frames into .build/look/hands/
    ... -- porter --figure [--draft]       one large picture into art/figures/
"""
import json, math, os, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import kit
from machines_b import (TAU, M, Rig, along, arm, bolts, box, cyl, disc, ease, facing, flat, limb, lit, loft, mv, paint, pipe, prism, reach, rgb, ring, rod, score, scuff, shell, slab, stride, weather, wheel, elbow)
from mathutils import Matrix, Vector

FRAMES = {"idle": (4, 3, True), "walk": (8, 8, True), "run": (8, 15, True), "attack": (8, 12, False), "shoot": (6, 12, False), "cast": (8, 11, False), "hit": (2, 8, False), "die": (7, 9, False), "work": (6, 8, True), "rest": (2, 1, True)}
BLOW = {"attack": 0.5, "cast": 0.5, "shoot": 0.33}
LAMP = "#6fa45c"
encode = kit.webp


class Scrap:
    """Colours that never belonged together."""
    def __init__(self, k=1.8):
        def coat(name, color, metal=0.0, **dirt): m = paint("s_" + name, rgb(color), metal=metal); weather(m, scale=k, **{"grime": 0.55, "wear": 0.24, **dirt}); return m
        self.primer = coat("primer", "#64392a", rust=0.35, streaks=0.4); self.blue = coat("blue", "#45555b", rust=0.35, streaks=0.3); self.olive = coat("olive", "#575a3c", rust=0.25, mud=0.10); self.steel = coat("steel", "#5a5753", 1.0, rust=0.5, wear=0.0); self.cast = coat("cast", "#333336", rust=0.18, wear=0.75, dust=0.25)
        self.zinc = coat("zinc", "#645f53", 1.0, rust=0.35, wear=0.0, streaks=0.4); self.rubber = coat("rubber", "#2f2d2b", wear=0.0, dust=0.45, mud=0.12); self.canvas = coat("canvas", "#6c5d41", wear=0.0, dust=0.25, wet=0.4, mud=0.12); self.canvas2 = coat("canvas2", "#545c44", wear=0.0, dust=0.2, wet=0.4); self.wood = coat("wood", "#574531", wear=0.2, dust=0.3)
        self.tape = paint("s_tape", rgb("#656050"), vary=0.12); self.strap = coat("strap", "#654d36", wear=0.0); self.red = paint("s_red", rgb("#6a2c20"), vary=0.05); self.black = paint("s_black", rgb("#2b2b2c"), vary=0.05); self.enamel = coat("enamel", "#505c45", rust=0.2, wear=0.7, streaks=0.3); self.leaf = coat("leaf", "#4f3f36", 0.6, rust=0.32, wear=0.0); self.brass = coat("brass", "#77663b", 1.0, wear=0.0, rust=0.1); self.glass = paint("s_glass", rgb("#232a2e"), vary=0.3)


def coil(length, r, wire, turns, mat):
    """A spring along +X."""
    n = turns * 9; return pipe([(length * i / n, r * math.cos(TAU * i / 9), r * math.sin(TAU * i / 9)) for i in range(n + 1)], wire, mat, smooth=False, seg=4)


def mind(s, w=0.085, h=0.16):
    """The handset, strapped into a wire cage. Its glass looks along +X."""
    return [box((0.020, w, h), (0, 0, -h / 2), bevel=0.006, mat=s.black), box((0.006, w * 0.84, h * 0.84), (0.010, 0, -h * 0.42), bevel=0.002, mat=s.glass), box((0.028, w * 1.04, h * 0.16), (0, 0, -h * 0.38), bevel=0.003, mat=s.tape), [pipe([(-0.02, y, -h * 0.6), (0.035, y, -h * 0.6), (0.035, y, h * 0.6), (-0.02, y, h * 0.6)], 0.005, s.zinc, smooth=False) for y in (-w * 0.62, 0.0, w * 0.62)], [rod((0.035, -w * 0.62, z), (0.035, w * 0.62, z), 0.004, s.zinc, 6) for z in (-h * 0.6, h * 0.6)]]


def cloth(w, h, mat, seed=0, fold=0.018, taper=1.0, torn=0.05):
    """Canvas that hangs from y at the origin, down -Z, with a torn hem."""
    return kit.grid(lambda u, v: (0.05 * v + fold * math.sin(u * 13 + seed) * (0.3 + v), (u - 0.5) * w * (1 + (taper - 1) * v), -h * v - (torn * abs(kit.noise3(u * 7 + seed, 0.5)) * 2 if v > 0.95 else 0)), 18, 12, 0.008, mat)


def two(r, name, l1, l2, hip, foot, pitch, high, out=0.25):
    """A leg with a knee that bends forwards. `foot` is the sole, `high` the ankle above it."""
    y = 1 if name.endswith("l") else -1; f = M(*foot) @ M(ry=pitch); a = f @ Vector((-0.02, 0, high)); k, a = elbow(hip, a, l1, l2, (1, y * out, 0.1)); r.seg(name + "_a", hip, k); r.seg(name + "_b", k, a); r.put(name + "_d", Matrix.Translation(a - f.to_3x3() @ Vector((-0.02, 0, high))) @ M(ry=pitch))


def gait(t, metres, lift, wide, duty=0.62):
    """Both feet at phase t, as (x, y, z, pitch)."""
    a, b = stride(t + duty / 2, metres * duty, lift, duty), stride(t + 0.5 + duty / 2, metres * duty, lift, duty); return dict(fl=(a[0], wide, a[1], a[2]), fr=(b[0], -wide, b[1], b[2]))


def lamps(r, level): r.glow("lamp", 0.6 * level)


# ---------------------------------------------------------------- porter

def porter():
    r, s = Rig(), Scrap(); L1, L2 = 0.40, 0.42
    r.part("body", box((0.36, 0.62, 0.38), (0, 0, -0.17), bevel=0.014, mat=s.primer), box((0.385, 0.645, 0.035), (0, 0, 0.17), bevel=0.008, mat=s.steel), box((0.385, 0.645, 0.03), (0, 0, -0.18), bevel=0.008, mat=s.steel), [box((0.012, 0.03, 0.32), (0.185, y, -0.15), bevel=0.003, mat=s.primer) for y in (-0.20, -0.02, 0.20)],
           [cyl(0.030, 0.022, (x, y, 0.20), mat=s.black, seg=12) for x in (-0.10, 0.02) for y in (-0.24, -0.14, -0.04, 0.06, 0.16)], pipe([(0.02, 0.20, 0.21), (0.12, 0.26, 0.27), (0.22, 0.24, 0.12), (0.20, 0.10, -0.02)], 0.016, s.red), pipe([(-0.10, -0.24, 0.21), (0.06, -0.30, 0.30), (0.22, -0.22, 0.14), (0.20, 0.02, -0.02)], 0.016, s.black), box((0.05, 0.14, 0.09), (0.195, 0.06, -0.09), bevel=0.01, mat=s.olive),
           box((0.20, 0.50, 0.12), (0, 0, -0.29), bevel=0.02, mat=s.cast), disc(0.075, 0.60, (0, 0, -0.24), (0, 1, 0), s.steel), disc(0.055, 0.84, (0, 0, 0.12), (0, 1, 0), s.cast), box((0.375, 0.10, 0.385), (0, -0.19, -0.172), bevel=0.01, mat=s.tape), [pipe([(0.0, y, 0.21), (0.17, y, 0.215), (0.20, y, 0.10), (0.20, y, -0.17), (-0.10, y * 1.02, -0.21)], 0.018, s.strap) for y in (-0.265, 0.265)])
    r.part("neck", pipe([(0.06, 0, 0.19), (0.05, 0, 0.27), (0.13, 0, 0.32), (0.20, 0, 0.32)], 0.018, s.zinc), coil(0.07, 0.026, 0.005, 5, s.steel)); r.part("head", mind(s, 0.10, 0.17), box((0.05, 0.14, 0.03), (-0.01, 0, 0.09), bevel=0.006, mat=s.olive), pipe([(-0.02, 0.05, -0.05), (-0.09, 0.08, -0.12), (-0.12, 0.05, -0.22)], 0.007, s.red)); r.lamp("lamp", LAMP, cyl(0.036, 0.075, (0, 0, -0.145), mat=s.black, seg=14)); r.part("bezel", pipe([(0, -0.030, -0.06), (0, -0.026, -0.015), (0, 0.026, -0.015), (0, 0.030, -0.06)], 0.005, s.zinc, smooth=False), cyl(0.044, 0.030, (0, 0, -0.070), mat=s.olive, bevel=0.008), cyl(0.042, 0.022, (0, 0, -0.168), mat=s.olive, bevel=0.005), [rod((0.040 * math.cos(a), 0.040 * math.sin(a), -0.06), (0.040 * math.cos(a), 0.040 * math.sin(a), -0.16), 0.004, s.zinc, 6) for a in (0.8, 2.36, 3.93, 5.5)])
    W = 0.36; r.part("frame", [pipe([(-0.10, y, -0.30), (-0.24, y, -0.32), (-0.27, y, 0.2), (-0.25, y, 0.86), (-0.16, y * 0.96, 1.02)], 0.020, s.zinc) for y in (-W, W)], [rod((-0.255, -W, z), (-0.255, W, z), 0.016, s.zinc) for z in (-0.1, 0.25, 0.62)], rod((-0.16, -W * 0.96, 1.02), (-0.16, W * 0.96, 1.02), 0.018, s.steel), box((0.40, 0.74, 0.03), (-0.45, 0, -0.33), bevel=0.006, mat=s.wood), [rod((-0.26, y, 0.12), (-0.64, y, -0.31), 0.013, s.steel) for y in (-W, W)], [box((0.10, 0.05, 0.12), (-0.25, y, 0.30), bevel=0.01, mat=s.tape) for y in (-W,)])
    r.part("load", box((0.34, 0.62, 0.34), (-0.45, 0.0, -0.30), bevel=0.012, mat=s.wood), [box((0.355, 0.035, 0.05), (-0.45, 0, z), bevel=0.004, mat=s.steel) for z in (-0.24, -0.06)], box((0.32, 0.36, 0.30), (-0.44, 0.12, 0.05), (0, 0, 4), 0.012, s.blue), shell((0.22, 0.17, 0.34), (-0.42, -0.21, 0.05), 0.03, s.olive), pipe([(-0.42, -0.27, 0.40), (-0.42, -0.21, 0.44), (-0.42, -0.15, 0.40)], 0.012, s.olive), cyl(0.125, 0.78, (-0.42, 0.39, 0.52), (90, 0, 0), mat=s.canvas, bevel=0.03), [disc(0.131, 0.035, (-0.42, y, 0.52), (0, 1, 0), s.strap) for y in (-0.25, 0.22)], cyl(0.075, 0.55, (-0.44, 0.24, 0.70), (90, 0, 0), mat=s.canvas2, bevel=0.02),
           mv(M(-0.625, 0, 0.36, rz=180), cloth(0.70, 0.42, s.canvas2, 3, 0.02)), [pipe([(-0.25, y, 0.60), (-0.36, y, 0.70), (-0.46, y, 0.775 if y < 0.25 else 0.66), (-0.56, y, 0.62), (-0.66, y, 0.36), (-0.65, y, -0.28)], 0.008, s.strap) for y in (-0.16, 0.10, 0.27)], ring(0.10, 0.022, s.strap, (-0.45, -0.335, 0.10), (0, 1, 0), 20), [mv(M(-0.20, -0.44, z, ry=90, rz=-8), kit.lathe([(0.018, -0.10), (0.022, 0.02), (0.040, 0.10), (0.078, 0.17), (0.072, 0.17), (0.034, 0.09), (0.001, 0.06)], mat=m, seg=20)) for z, m in ((0.86, s.steel), (0.70, s.zinc))], box((0.05, 0.10, 0.26), (-0.24, -0.40, 0.66), bevel=0.008, mat=s.cast), cyl(0.08, 0.11, (-0.50, 0.40, -0.12), mat=s.steel))
    r.part("leg_l_a", [box((L1, 0.028, 0.115), (L1 / 2, y, -0.0575), bevel=0.012, mat=s.blue) for y in (-0.075, 0.075)], mv(M(0.05), coil(0.29, 0.048, 0.013, 6, s.steel)), rod((0, 0, 0), (L1, 0, 0), 0.024, s.cast), disc(0.085, 0.20, (0, 0, 0), (0, 1, 0), s.cast))
    r.part("leg_l_b", disc(0.115, 0.035, (0, 0, 0), (0, 1, 0), s.steel), disc(0.055, 0.21, (0, 0, 0), (0, 1, 0), s.cast), rod((0, 0, 0), (L2, 0, 0), 0.044, s.olive), box((0.10, 0.10, 0.10), (0.15, 0, -0.05), bevel=0.012, mat=s.tape), [box((0.30 - 0.06 * i, 0.06, 0.010), (0.20, 0, 0.058 + 0.013 * i), bevel=0.002, mat=s.steel) for i in range(3)])
    r.part("leg_r_a", box((L1 - 0.06, 0.13, 0.15), (L1 / 2, 0, -0.075), bevel=0.02, mat=s.olive), box((0.16, 0.138, 0.05), (L1 / 2, 0, -0.025), bevel=0.006, mat=s.rubber), disc(0.095, 0.17, (0, 0, 0), (0, 1, 0), s.steel), rod((0.04, 0, -0.10), (L1 - 0.02, 0, -0.085), 0.020, s.zinc))
    r.part("leg_r_b", disc(0.080, 0.20, (0, 0, 0), (0, 1, 0), s.cast), [rod((0.03, y, 0), (L2, y * 0.8, 0), 0.026, s.zinc) for y in (-0.05, 0.05)], box((0.20, 0.15, 0.03), (0.17, 0, 0.035), bevel=0.01, mat=s.primer), rod((0.05, 0, -0.05), (0.34, 0, -0.045), 0.022, s.cast), box((0.03, 0.14, 0.06), (0.30, 0, -0.03), bevel=0.006, mat=s.steel))
    for n in ("leg_l", "leg_r"):
        r.part(n + "_d", box((0.32, 0.20, 0.045), (0.04, 0, 0.0), bevel=0.014, mat=s.rubber), box((0.24, 0.17, 0.035), (0.03, 0, 0.042), bevel=0.01, mat=s.steel), box((0.09, 0.12, 0.10), (-0.02, 0, 0.05), bevel=0.02, mat=s.cast), [box((0.028, 0.205, 0.02), (x, 0, -0.004), bevel=0.004, mat=s.rubber) for x in (-0.08, -0.01, 0.06, 0.13)])
    for n in "lr": arm(r, n, 0.34, 0.36, 0.052, s.olive if n == "l" else s.primer, s.cast, s.steel, [box((0.10, 0.10, 0.08), (0.04, 0, -0.04), bevel=0.015, mat=s.steel), [slab([(0.06, z * 0.030), (0.14, z * 0.075), (0.23, z * 0.050), (0.25, z * 0.012), (0.20, z * 0.030), (0.14, z * 0.045), (0.07, z * 0.005)], 0.034, s.cast, y=y) for z in (-1, 1) for y in (-0.03, 0.03)]], s.zinc)

    def pose(p):
        b = M(*p["at"], rx=p["roll"], ry=p["lean"], rz=p["yaw"]); r.put("body", b, "frame", "neck"); r.put("lamp", b @ M(-0.155, 0.20, 1.02) @ M(rx=-p["roll"] - 1.6 * p["sway"], ry=-p["lean"] + 2.0 * p["slip"]), "bezel"); r.put("load", b @ M(-0.26, 0, -0.3) @ M(rx=p["sway"], ry=p["slip"]) @ M(0.26, 0, 0.3)); lamps(r, p["lamp"])
        r.put("head", b @ M(0.215, 0, 0.32) @ M(ry=p["nod"] - p["lean"] * 0.6, rz=p["pan"]))
        for n, y in (("l", 1), ("r", -1)): x = p["f" + n]; two(r, "leg_" + n, L1, L2, b @ Vector((0, y * 0.235, -0.24)), x[:3], x[3], 0.13, p["out"]); reach(r, n, b @ Vector((0, y * 0.395, 0.12)), Vector(p["h" + n]), p["d" + n], (-0.6, y * 0.9, -0.5), 0.20)

    def straps(q): b = M(*q["at"], rx=q["roll"], ry=q["lean"], rz=q["yaw"]); f = lambda v: tuple(b @ Vector(v)); g = lambda v: tuple(b.to_3x3() @ Vector(v)); return {**q, "hl": f((0.25, 0.27, 0.06)), "hr": f((0.25, -0.27, 0.06)), "dl": g((-0.1, -0.35, 1)), "dr": g((-0.1, 0.35, 1))}
    Z = 0.98; base = dict(at=(0.0, 0.0, Z), roll=0.0, lean=11.0, yaw=0.0, sway=0.0, slip=0.0, lamp=1.0, nod=8.0, pan=0.0, out=0.30, fl=(0.06, 0.25, 0.0, 0.0), fr=(-0.04, -0.25, 0.0, 0.0)); rest = straps(base)
    def idle(t): w = math.sin(TAU * t); pose(straps({**base, "at": (0.0, 0.012 * w, Z - 0.006 + 0.008 * math.cos(TAU * t)), "roll": 1.6 * w, "sway": -1.5 * w, "pan": 10 * w, "lean": 11 + 0.8 * math.cos(TAU * t)}))
    def step(t, metres, lean, lift, dip, duty):
        w, d = math.sin(TAU * t), math.cos(2 * TAU * t); pose(straps({**base, **gait(t, metres, lift, 0.23, duty), "at": (0.02, 0.040 * math.cos(TAU * t), Z - 0.045 - dip * d), "roll": 4.5 * math.cos(TAU * t), "yaw": 4 * w, "lean": lean + 2 * d, "sway": -3.5 * math.cos(TAU * (t - 0.12)), "slip": 1.8 * math.cos(2 * TAU * (t - 0.10)), "nod": 14.0}))
    def walk(t): step(t, 1.10, 19, 0.11, 0.022, 0.64)
    def run(t): step(t, 1.75, 27, 0.17, 0.040, 0.50)
    free = {**rest, "hl": (0.42, 0.34, 0.98), "dl": (1, -0.2, 0.1), "hr": (0.42, -0.34, 0.98), "dr": (1, 0.2, 0.1)}
    def attack(t): pose(score(t, (0, {**free, "lean": 8.0}), (0.30, {**free, "at": (-0.10, 0.0, Z - 0.05), "yaw": -34.0, "lean": 2.0, "hr": (-0.18, -0.78, 1.42), "dr": (0.1, -0.6, 0.8), "hl": (0.46, 0.20, 1.10), "fl": (0.24, 0.25, 0.0, 0.0), "fr": (-0.22, -0.26, 0.0, 0.0), "sway": 5.0}), (0.40, {"yaw": -38.0}), (0.52, {"at": (0.26, 0.0, Z - 0.11), "yaw": 26.0, "lean": 24.0, "hr": (1.14, -0.02, 0.88), "dr": (0.9, 0.4, -0.35), "hl": (0.10, 0.56, 1.05), "sway": -7.0, "slip": 5.0}), (0.68, {"yaw": 30.0, "sway": -3.0, "slip": 0.0}), (1, free)))
    def shoot(t): pose(score(t, (0, {**free, "hr": (0.66, -0.22, 1.10), "dr": (1, 0.05, 0.05)}), (0.20, {"at": (0.03, 0.0, Z - 0.05), "hr": (0.78, -0.16, 1.16), "yaw": 8.0, "fl": (0.18, 0.25, 0.0, 0.0), "fr": (-0.16, -0.25, 0.0, 0.0)}), (0.36, {"at": (-0.05, 0.0, Z - 0.05), "hr": (0.60, -0.17, 1.24), "dr": (1, 0.05, 0.35), "lean": 3.0, "slip": -4.0}), (1, free)))
    def cast(t): pose(score(t, (0, free), (0.34, {**free, "at": (-0.04, 0.0, Z + 0.02), "lean": -6.0, "hl": (0.34, 0.42, 1.78), "dl": (0.4, 0, 1), "hr": (0.34, -0.42, 1.78), "dr": (0.4, 0, 1), "nod": -10.0, "slip": -3.0}), (0.52, {"at": (0.06, 0.0, Z - 0.30), "lean": 46.0, "hl": (0.72, 0.30, 0.03), "dl": (0.3, 0, -1), "hr": (0.72, -0.30, 0.03), "dr": (0.3, 0, -1), "slip": 6.0, "fl": (0.16, 0.32, 0.0, 0.0), "fr": (-0.14, -0.32, 0.0, 0.0)}), (0.72, {"slip": 0.0}), (1, free)))
    def hit(t): k = 1 - 0.6 * t; pose({**free, "at": (-0.09 * k, 0.02, Z - 0.05), "lean": 11 - 18 * k, "roll": 6 * k, "hl": (0.36, 0.48, 1.16), "hr": (0.30, -0.52, 1.06), "sway": 6 * k, "slip": -4 * k, "pan": -24 * k, "lamp": 0.34 if k == 1 else 1})
    over = {**free, "at": (-0.24, 0.0, 0.50), "lean": -74.0, "roll": 0.0, "yaw": 9.0, "hl": (-0.46, 0.92, 0.10), "dl": (-0.4, 0.8, -0.1), "hr": (0.12, -0.80, 0.08), "dr": (0.7, -0.5, -0.1), "fl": (0.62, 0.34, 0.10, -55.0), "fr": (0.50, -0.30, 0.02, -20.0), "nod": 30.0, "pan": 30.0, "sway": 3.0, "slip": -2.0, "out": 0.7}
    def die(t): pose({**score(t, (0, {**free, "lean": 2.0, "out": 0.3}), (0.22, {**free, "at": (0.05, 0.02, Z - 0.16), "lean": 24.0, "roll": 5.0, "hl": (0.6, 0.4, 0.8), "hr": (0.5, -0.45, 0.72)}), (0.45, {"at": (-0.08, 0.0, 0.80), "lean": -18.0, "slip": -8.0, "hl": (0.34, 0.60, 1.18), "hr": (0.30, -0.62, 1.05)}), (0.78, over), (0.88, {"at": (-0.24, 0.0, 0.53)}), (1, over)), "lamp": max(0, 1 - 1.3 * t)})
    def work(t): k = 0.5 - 0.5 * math.cos(TAU * t); pose({**free, "at": (0.0, 0.0, Z - 0.26 + 0.18 * k), "lean": 40 - 24 * k, "hl": (0.62 - 0.12 * k, 0.17, 0.26 + 0.52 * k), "dl": (0.45, -0.15, -1 + 0.9 * k), "hr": (0.62 - 0.12 * k, -0.17, 0.26 + 0.52 * k), "dr": (0.45, 0.15, -1 + 0.9 * k), "slip": 3 * math.sin(TAU * t), "nod": 24.0, "fl": (0.10, 0.31, 0.0, 0.0), "fr": (-0.06, -0.31, 0.0, 0.0)})
    def still(t): pose({**free, "at": (0.0, 0.0, 0.47 + 0.006 * t), "lean": 0.0, "hl": (0.38, 0.17, 0.50), "dl": (0.7, -0.6, -0.4), "hr": (0.40, -0.15, 0.46), "dr": (0.7, 0.6, -0.4), "fl": (0.52, 0.30, 0.0, 0.0), "fr": (0.46, -0.30, 0.0, 0.0), "nod": 44.0, "lamp": 0.8 + 0.45 * (t > 0), "out": 0.2})
    return r, dict(idle=idle, walk=walk, run=run, attack=attack, shoot=shoot, cast=cast, hit=hit, die=die, work=work, rest=still), dict(walk=1.10, run=1.75)


# ---------------------------------------------------------------- fitter

def fitter():
    r, s = Rig(), Scrap(2.0); L1, L2 = 0.38, 0.40
    r.part("body", disc(0.060, 0.30, (0, 0, 0), (0, 1, 0), s.cast), [rod((0, y * 0.4, 0), (-0.06, y, 0.40), 0.017, s.blue) for y in (-0.10, 0.10)], rod((0.03, 0, 0.0), (0.09, 0, 0.36), 0.022, s.blue), rod((-0.06, 0, 0.40), (0.09, 0, 0.36), 0.020, s.blue), rod((-0.03, 0, 0.18), (0.08, 0, 0.30), 0.014, s.blue), disc(0.085, 0.010, (0.0, 0.085, 0.02), (0, 1, 0), s.steel), [disc(0.012, 0.016, (0.055 * math.cos(a), 0.088, 0.02 + 0.055 * math.sin(a)), (0, 1, 0), s.black) for a in [TAU * i / 5 for i in range(5)]],
           box((0.13, 0.20, 0.18), (-0.11, 0, 0.08), bevel=0.012, mat=s.olive), box((0.135, 0.06, 0.185), (-0.11, 0.03, 0.078), bevel=0.006, mat=s.tape), rod((0.0, -0.25, 0.40), (0.0, 0.25, 0.40), 0.022, s.zinc), [disc(0.048, 0.06, (0, y, 0.40), (0, 1, 0), s.cast) for y in (-0.25, 0.25)], pipe([(-0.14, 0.05, 0.25), (-0.20, 0.08, 0.38), (-0.10, 0.05, 0.50)], 0.012, s.red), pipe([(-0.14, -0.04, 0.25), (-0.22, -0.06, 0.40), (-0.10, -0.04, 0.52)], 0.012, s.black))
    r.part("neck", shell((0.17, 0.13, 0.05), (0, 0, -0.03), 0.015, s.cast), loft([(0, 0.075, 0.060), (0.10, 0.058, 0.050), (0.24, 0.052, 0.046), (0.34, 0.062, 0.050), (0.40, 0.050, 0.044)], s.enamel, 3.2, 20), mv(M(0.0, 0, 0.335) @ M(ry=90), loft([(-0.08, 0.048, 0.044), (0.02, 0.060, 0.048), (0.16, 0.046, 0.040), (0.34, 0.044, 0.038), (0.47, 0.046, 0.042)], s.enamel, 3.2, 20)), shell((0.095, 0.080, 0.20), (0.455, 0, 0.215), 0.022, s.enamel), rod((0.455, 0, 0.10), (0.455, 0, 0.24), 0.013, s.zinc), box((0.045, 0.045, 0.03), (0.455, 0, 0.095), bevel=0.006, mat=s.steel), disc(0.026, 0.02, (0.505, 0, 0.36), (1, 0, 0), s.steel), cyl(0.014, 0.07, (0.36, 0, 0.375), mat=s.zinc), cyl(0.032, 0.012, (0.20, 0.0, 0.385), mat=s.brass), [box((0.18, 0.004, 0.006), (0.24, y * 0.043, 0.335 + z), bevel=0, mat=s.brass) for y in (-1, 1) for z in (-0.02, 0.016)],
           rod((-0.12, 0, 0.335), (-0.02, 0, 0.335), 0.018, s.steel), mv(M(-0.045, 0.052, 0.17, rz=90), mind(s, 0.075, 0.14)), pipe([(0.40, 0.045, 0.30), (0.30, 0.075, 0.24), (0.12, 0.065, 0.28), (0.02, 0.055, 0.20)], 0.007, s.red))
    r.part("handwheel", ring(0.105, 0.015, s.zinc, (0, 0, 0), (1, 0, 0), 28), [rod((0, 0, 0), (0, 0.10 * math.cos(a), 0.10 * math.sin(a)), 0.009, s.zinc) for a in [TAU * i / 5 for i in range(5)]], disc(0.028, 0.035, (0, 0, 0), (1, 0, 0), s.steel), rod((0, 0.085, 0), (-0.06, 0.085, 0), 0.010, s.wood)); r.lamp("lamp", LAMP, mv(M(0.52, 0, 0.20, ry=128), disc(0.037, 0.034, (0.046, 0, 0), (1, 0, 0), s.black))); r.part("hood", mv(M(0.52, 0, 0.20, ry=128) @ kit.Matrix.Identity(4), mv(facing((1, 0, 0)), kit.lathe([(0.020, -0.05), (0.034, -0.02), (0.050, 0.035), (0.046, 0.036), (0.030, -0.015)], mat=s.zinc, seg=18))))
    r.part("apron", cloth(0.42, 0.62, s.canvas, 2, 0.016, 1.10, 0.04), box((0.02, 0.20, 0.14), (0.045, 0.03, -0.40), bevel=0.006, mat=s.canvas2), [rod((0.055, y, -0.36), (0.055, y, -0.24), 0.008, m) for y, m in ((-0.03, s.steel), (0.02, s.red), (0.08, s.zinc))], rod((0.0, -0.22, 0.0), (0.0, 0.22, 0.0), 0.012, s.strap)); r.part("tail", mv(M(rz=180), cloth(0.30, 0.34, s.canvas, 7, 0.014, 1.1, 0.05)))
    for n in ("leg_l", "leg_r"):
        r.part(n + "_a", [rod((0, y, 0), (L1, y * 0.8, 0), 0.029, s.zinc if n == "leg_l" else s.primer) for y in (-0.044, 0.044)], mv(M(0.05), coil(0.24, 0.030, 0.010, 6, s.steel)), disc(0.054, 0.14, (0, 0, 0), (0, 1, 0), s.cast), disc(0.050, 0.14, (L1, 0, 0), (0, 1, 0), s.cast)); r.part(n + "_b", rod((0, 0, 0), (L2, 0, 0), 0.039, s.primer if n == "leg_l" else s.zinc), rod((0.04, 0, 0.048), (0.30, 0, 0.042), 0.014, s.steel), box((0.09, 0.074, 0.074), (0.22, 0, -0.037), bevel=0.008, mat=s.tape), disc(0.028, 0.08, (L2, 0, 0), (0, 1, 0), s.cast)); r.part(n + "_d", box((0.24, 0.13, 0.034), (0.03, 0, 0), bevel=0.008, mat=s.rubber), box((0.12, 0.085, 0.022), (0.02, 0, 0.025), bevel=0.006, mat=s.steel), box((0.05, 0.06, 0.07), (-0.02, 0, 0.03), bevel=0.01, mat=s.cast))
    for n in "lr":
        hand = [disc(0.034, 0.06, (0.02, 0, 0), (0, 1, 0), s.steel), box((0.07, 0.055, 0.05), (0.045, 0, -0.025), bevel=0.01, mat=s.blue)]
        hand += [[slab([(0.06, z * 0.012), (0.11, z * 0.045), (0.20, z * 0.020), (0.205, z * 0.004), (0.11, z * 0.022)], 0.022, s.steel) for z in (-1, 1)], slab([(0.06, -0.01), (0.13, -0.05), (0.19, -0.03), (0.13, -0.03)], 0.014, s.steel, y=0.035)] if n == "l" else [disc(0.050, 0.035, (0.095, 0, 0), (1, 0, 0), s.cast), pipe([(0.10, 0, 0.022), (0.17, 0, 0.030), (0.22, 0, 0.022), (0.27, 0, 0.0)], 0.011, s.brass), disc(0.018, 0.045, (0.285, 0, -0.008), (1, 0, -0.35), s.steel), rod((0.11, 0.026, -0.018), (0.19, 0.026, -0.018), 0.012, s.zinc), rod((0.11, -0.026, -0.018), (0.175, -0.026, -0.018), 0.010, s.red), disc(0.020, 0.02, (0.13, 0, 0.05), (0, 0, 1), s.red)]
        r.part(n + "_a", [rod((0, 0, z), (0.44, 0, z), 0.025, s.zinc if n == "l" else s.primer) for z in (-0.031, 0.031)], mv(M(0.05, 0, 0.070), coil(0.24, 0.020, 0.008, 7, s.steel)), disc(0.056, 0.090, (0, 0, 0), (0, 1, 0), s.cast), disc(0.052, 0.090, (0.44, 0, 0), (0, 1, 0), s.cast), box((0.03, 0.045, 0.075), (0.29, 0, -0.037), bevel=0.006, mat=s.blue)); r.part(n + "_b", [rod((0, 0, z), (0.48, 0, z * 0.7), 0.023, s.zinc) for z in (-0.027, 0.027)], mv(M(0.04, 0, 0.060), coil(0.20, 0.017, 0.007, 6, s.steel)), box((0.10, 0.062, 0.078), (0.34, 0, -0.039), bevel=0.006, mat=s.tape if n == "r" else s.primer), disc(0.042, 0.080, (0.48, 0, 0), (0, 1, 0), s.cast)); r.part(n + "_h", hand); r.__dict__.setdefault("arms", {})[n] = (0.44, 0.48); r.hose(n + "_wire", 4, 0.008, s.red if n == "l" else s.black)

    def pose(p):
        b = M(*p["at"], rx=p["roll"], ry=p["lean"], rz=p["yaw"]); r.put("body", b); lamps(r, p["lamp"]); r.put("apron", b @ M(0.10, 0, 0.36) @ M(rx=-p["roll"], ry=-p["lean"] + p["flap"])); r.put("tail", b @ M(-0.10, 0, 0.09) @ M(rx=-p["roll"], ry=-p["lean"] * 0.7 - p["flap"] * 0.6))
        j = b @ Vector((-0.02, 0, 0.44)); mid = (Vector(p["hl"]) + Vector(p["hr"])) / 2 + Vector(p["look"]); d = mid - j; yaw = math.degrees(math.atan2(d.y, d.x)) if d.xy.length > 0.05 else 0; yaw = max(-70, min(70, yaw)); far = d.xy.length
        n = Matrix.Translation(j) @ M(rz=yaw) @ M(rx=p["slump"]) @ M(ry=max(-20, min(74, 20 + 36 * (0.55 - d.z - far * 0.8) + p["nod"]))); r.put("neck", n, "lamp", "hood"); r.put("handwheel", n @ M(-0.125, 0, 0.335) @ M(rx=p["wheel"]))
        for q, y in (("l", 1), ("r", -1)):
            x = p["f" + q]; two(r, "leg_" + q, L1, L2, b @ Vector((0, y * 0.13, 0)), x[:3], x[3], 0.09, 0.45); reach(r, q, b @ Vector((0, y * 0.25, 0.40)), Vector(p["h" + q]), p["d" + q], (-0.55, y * 1.0, p["elbow"]), 0.20); a, e, w = r.at; r.bend(q + "_wire", b @ Vector((-0.10, y * 0.05, 0.30)), a + Vector((-0.05, 0, 0.07)), e + Vector((-0.03, 0, 0.045)), w + Vector((-0.02, 0, 0.04)))
    Z = 0.73; rest = dict(at=(-0.04, 0.0, Z), roll=0.0, lean=17.0, yaw=0.0, lamp=1.0, flap=4.0, wheel=0.0, nod=0.0, look=(0.0, 0.0, 0.0), slump=0.0, elbow=-0.25, fl=(0.05, 0.14, 0.0, 0.0), fr=(-0.07, -0.14, 0.0, 0.0), hl=(0.50, 0.14, 0.90), dl=(0.8, -0.65, 0.1), hr=(0.50, -0.15, 0.92), dr=(0.75, 0.7, -0.1))
    def idle(t): w = math.sin(TAU * t); pose({**rest, "at": (-0.04, 0.006 * w, Z + 0.006 * w), "wheel": 72 * t, "hl": (0.50, 0.14 + 0.015 * w, 0.90 + 0.02 * w), "hr": (0.50 + 0.03 * math.cos(TAU * t), -0.15, 0.92 - 0.02 * w), "dr": (0.75, 0.7, -0.1 + 0.35 * w), "flap": 4 + 2 * w})
    def step(t, metres, lean, lift, dip, duty): w, d = math.sin(TAU * t), math.cos(2 * TAU * t); pose({**rest, **gait(t, metres, lift, 0.10, duty), "at": (0.0, 0.022 * math.cos(TAU * t), Z - 0.030 - dip * d), "roll": 2.5 * math.cos(TAU * t), "yaw": 5 * w, "lean": lean, "flap": 10 + 9 * math.sin(2 * TAU * t), "hl": (0.50 + 0.03 * w, 0.15, 0.92 - 0.012 * d), "hr": (0.50 - 0.03 * w, -0.16, 0.93 - 0.012 * d), "wheel": 72 * t})
    def walk(t): step(t, 1.30, 21, 0.13, 0.016, 0.62)
    def run(t): step(t, 2.10, 32, 0.22, 0.030, 0.46)
    def attack(t): pose(score(t, (0, rest), (0.34, {**rest, "at": (-0.10, 0.0, Z - 0.04), "yaw": -22.0, "lean": 8.0, "hr": (0.06, -0.52, 1.12), "dr": (0.9, 0.2, -0.1), "hl": (0.50, 0.14, 1.02), "fl": (0.24, 0.14, 0.0, 0.0), "fr": (-0.22, -0.15, 0.0, 0.0), "wheel": 200.0, "look": (0.2, 0.1, 0.0)}), (0.42, {"wheel": 320.0}), (0.52, {"at": (0.10, 0.0, Z - 0.07), "yaw": 14.0, "lean": 30.0, "hr": (1.00, -0.04, 0.82), "dr": (1, 0.05, -0.2), "hl": (0.32, 0.46, 0.80), "wheel": 640.0, "flap": -14.0}), (0.68, {"wheel": 800.0, "hr": (0.94, -0.03, 0.80), "flap": 6.0}), (1, {**rest, "wheel": 864.0})))
    def shoot(t): pose(score(t, (0, {**rest, "hr": (0.70, -0.08, 1.02), "dr": (1, 0.1, 0.0)}), (0.20, {"hr": (0.86, -0.06, 1.05), "dr": (1, 0.05, 0.05), "hl": (0.58, 0.05, 1.00), "fl": (0.20, 0.14, 0.0, 0.0), "fr": (-0.16, -0.14, 0.0, 0.0)}), (0.36, {"hr": (0.70, -0.07, 1.14), "dr": (1, 0.05, 0.4), "lean": 9.0, "wheel": 144.0}), (1, {**rest, "wheel": 216.0})))
    def cast(t): pose(score(t, (0, rest), (0.30, {**rest, "at": (-0.06, 0.0, Z), "lean": 6.0, "hl": (0.36, 0.14, 1.22), "dl": (0.5, -0.4, 0.8), "hr": (0.36, -0.14, 1.22), "dr": (0.5, 0.4, 0.8), "wheel": 144.0}), (0.52, {"at": (-0.06, 0.0, 0.46), "lean": 40.0, "hl": (0.66, 0.12, 0.06), "dl": (0.5, -0.3, -0.9), "hr": (0.66, -0.12, 0.06), "dr": (0.5, 0.3, -0.9), "fl": (0.16, 0.18, 0.0, 0.0), "fr": (-0.22, -0.18, 0.0, 30.0), "wheel": 360.0, "elbow": 0.4}), (0.78, {"wheel": 648.0}), (1, {**rest, "wheel": 720.0})))
    def hit(t): k = 1 - 0.6 * t; pose({**rest, "at": (-0.10 * k, 0.0, Z - 0.03), "lean": 17 - 24 * k, "roll": 8 * k, "hl": (0.42, 0.24, 1.10), "hr": (0.34, -0.32, 0.98), "nod": -18 * k, "flap": 18 * k, "lamp": 0.34 if k == 1 else 1})
    down = {**rest, "at": (-0.12, 0.02, 0.14), "lean": 86.0, "roll": 12.0, "yaw": 8.0, "hl": (0.26, 0.66, 0.05), "dl": (0.1, 0.95, -0.05), "hr": (-0.30, -0.52, 0.05), "dr": (-0.95, -0.25, -0.05), "fl": (-0.74, 0.22, 0.05, 80.0), "fr": (-0.48, -0.36, 0.04, 72.0), "nod": -20.0, "look": (0.9, -0.25, 0.0), "slump": 82.0, "flap": 74.0, "elbow": 0.35}
    def die(t): pose({**score(t, (0, {**rest, "lean": 0.0, "nod": -20.0}), (0.30, {**rest, "at": (-0.04, 0.0, 0.52), "lean": 26.0, "hl": (0.52, 0.12, 0.70), "hr": (0.50, -0.14, 0.62), "nod": 10.0, "roll": 5.0}), (0.50, {"at": (-0.08, 0.0, 0.36), "hl": (0.56, 0.16, 0.40), "hr": (0.54, -0.18, 0.32), "fl": (-0.16, 0.18, 0.0, 40.0), "fr": (-0.26, -0.20, 0.0, 45.0)}), (0.82, down), (1, down)), "lamp": max(0, 1 - 1.1 * t), "wheel": 200 * t})
    def work(t): w = math.sin(TAU * t); pose({**rest, "at": (-0.04, 0.0, Z - 0.12), "lean": 31.0, "hl": (0.66, 0.09, 0.66 + 0.015 * w), "dl": (0.8, -0.35, -0.4), "hr": (0.76 + 0.05 * w, -0.07 + 0.03 * math.cos(TAU * t), 0.72 + 0.05 * math.cos(TAU * t)), "dr": (0.95, 0.15, -0.35), "wheel": 360 * t, "flap": 3 * w, "fl": (0.14, 0.17, 0.0, 0.0), "fr": (-0.12, -0.17, 0.0, 0.0)})
    def still(t): pose({**rest, "at": (-0.10, 0.0, 0.22 + 0.004 * t), "lean": 12.0, "hl": (0.36, 0.10, 0.36), "dl": (0.4, -0.8, -0.4), "hr": (0.36, -0.08, 0.32), "dr": (0.4, 0.8, -0.4), "fl": (0.24, 0.20, 0.0, 0.0), "fr": (0.20, -0.20, 0.0, 0.0), "nod": -12.0, "lamp": 0.8 + 0.45 * (t > 0), "flap": 20.0, "elbow": -0.5})
    return r, dict(idle=idle, walk=walk, run=run, attack=attack, shoot=shoot, cast=cast, hit=hit, die=die, work=work, rest=still), dict(walk=1.30, run=2.10)


# ---------------------------------------------------------------- lookout

def lookout():
    r, s = Rig(), Scrap(2.2); L1, L2, H = 0.44, 0.36, 0.36
    r.part("body", [rod((0.025 * math.cos(a), 0.025 * math.sin(a), 0.0), (0.030 * math.cos(a), 0.030 * math.sin(a), 0.46), 0.018, m) for a, m in ((0, s.zinc), (1.3, s.olive), (2.5, s.zinc), (3.8, s.primer), (5.1, s.zinc))], [box((0.100, 0.100, 0.040), (0, 0, z), bevel=0.01, mat=m) for z, m in ((0.08, s.tape), (0.24, s.strap), (0.40, s.tape))], disc(0.042, 0.20, (0, 0, 0), (0, 1, 0), s.cast), rod((0, -0.17, 0.44), (0, 0.17, 0.44), 0.014, s.steel), [disc(0.030, 0.04, (0, y, 0.44), (0, 1, 0), s.cast) for y in (-0.17, 0.17)],
           [cyl(0.034, 0.20, (-0.075, y, 0.10), mat=m, bevel=0.01) for y, m in ((-0.037, s.blue), (0.037, s.olive))], box((0.03, 0.16, 0.03), (-0.080, 0, 0.18), bevel=0.006, mat=s.strap), pipe([(-0.07, 0.03, 0.30), (-0.10, 0.06, 0.42), (-0.02, 0.03, 0.54)], 0.008, s.red), rod((0, 0, 0.44), (0, 0, 0.56), 0.016, s.cast)); r.lamp("lamp", LAMP, cyl(0.027, 0.056, (-0.10, 0.018, 0.066), mat=s.black, bevel=0.010, seg=12)); r.part("bezel", cyl(0.030, 0.016, (-0.10, 0.018, 0.053), mat=s.zinc), cyl(0.013, 0.012, (-0.10, 0.018, 0.118), mat=s.zinc), [rod((-0.10 + x, 0.018 + y, 0.066), (-0.10 + x, 0.018 + y, 0.122), 0.004, s.zinc, 6) for x, y in ((0.029, 0), (-0.029, 0), (0, 0.029), (0, -0.029))])
    r.part("lens", rod((-0.06, 0, 0), (0.16, 0, 0), 0.042, s.black), rod((0.15, 0, 0), (0.34, 0, 0), 0.050, s.olive), rod((0.33, 0, 0), (0.45, 0, 0), 0.060, s.cast), disc(0.050, 0.01, (0.452, 0, 0), (1, 0, 0), s.glass), ring(0.058, 0.007, s.zinc, (0.45, 0, 0), (1, 0, 0), 20), disc(0.052, 0.03, (0.20, 0, 0), (1, 0, 0), s.rubber), disc(0.054, 0.045, (0.28, 0, 0), (1, 0, 0), s.tape), box((0.12, 0.09, 0.09), (-0.10, 0, -0.045), bevel=0.012, mat=s.blue), box((0.05, 0.05, 0.07), (0.08, 0, -0.09), bevel=0.008, mat=s.steel), mv(M(-0.175, 0, 0, rz=180), mind(s, 0.075, 0.13)))
    r.part("mast", rod((0, 0, 0), (0, 0, 0.62), 0.012, s.zinc), rod((0, 0, 0.0), (0, 0, 0.30), 0.013, s.olive), box((0.03, 0.03, 0.05), (0, 0, 0.27), bevel=0.005, mat=s.tape))
    for i in range(5): r.part(f"rib{i}", rod((0, 0, 0), (0.20 - 0.022 * i, 0, 0), 0.009, s.zinc, 6), rod((0, 0, 0), (-0.20 + 0.022 * i, 0, 0), 0.009, s.zinc, 6), box((0.022, 0.022, 0.022), (0, 0, -0.011), bevel=0.003, mat=s.black))
    r.part("cape", cloth(0.30, 0.50, s.canvas2, 5, 0.020, 1.35, 0.09)); r.part("scarf", cloth(0.13, 0.36, s.canvas, 9, 0.016, 0.7, 0.10)); r.part("wrap", kit.join([ring(0.070, 0.030, s.canvas, (0, 0, z), (0.2 * k, 0.1, 1), 16) for z, k in ((0.0, 1), (0.035, -1))]))
    r.part("gun", rod((-0.04, 0, 0), (0.66, 0, 0), 0.0165, s.steel), rod((0.02, 0, -0.026), (0.42, 0, -0.026), 0.011, s.zinc), slab([(-0.34, -0.09), (-0.32, 0.0), (-0.06, 0.022), (0.06, 0.022), (0.06, -0.03), (-0.06, -0.035), (-0.20, -0.06)], 0.030, s.wood), box((0.09, 0.034, 0.07), (0.02, 0, -0.06), bevel=0.006, mat=s.primer), rod((-0.045, 0, -0.03), (-0.085, 0, -0.115), 0.013, s.wood), [box((0.035, 0.036, 0.050), (x, 0, -0.036), bevel=0.004, mat=s.tape) for x in (0.20, 0.38)], rod((0.60, 0, 0), (0.70, 0, 0), 0.020, s.cast))
    blade = kit.grid(lambda u, v: (lambda a: (0.02 + 0.105 * -math.sin(a * 0.98) + (0.21 * max(0, u - 0.62) / 0.38 if u > 0.62 else 0), (v - 0.5) * 0.080, 0.36 * (1 - min(1, u / 0.86)) ** 0.92 + 0.012))(math.pi * min(1, u / 0.80)), 26, 2, 0.024, s.leaf)
    kit.join([blade], "blade"); blade = kit.bpy.data.objects["blade"]
    for n in ("leg_l", "leg_r"):
        r.part(n + "_a", [rod((0, y, 0), (L1, y * 0.7, 0), 0.021, s.zinc) for y in (-0.030, 0.030)], box((0.08, 0.100, 0.056), (0.20, 0, -0.028), bevel=0.006, mat=s.tape if n == "leg_r" else s.olive), disc(0.048, 0.110, (0, 0, 0), (0, 1, 0), s.cast), disc(0.046, 0.108, (L1, 0, 0), (0, 1, 0), s.cast)); r.part(n + "_b", rod((0, 0, 0), (L2, 0, 0), 0.027, s.primer if n == "leg_l" else s.zinc), mv(M(0.04, 0, 0.042), coil(0.18, 0.015, 0.007, 6, s.steel)), disc(0.036, 0.09, (L2, 0, 0), (0, 1, 0), s.cast)); r.part(n + "_d", kit.copy(blade), box((0.05, 0.05, 0.06), (0.02, 0, 0.33), bevel=0.008, mat=s.steel), box((0.14, 0.092, 0.020), (0.15, 0, 0.0), bevel=0.004, mat=s.rubber), box((0.05, 0.07, 0.03), (-0.075, 0, 0.17), bevel=0.004, mat=s.tape))
    kit.drop(blade)
    for n in "lr": arm(r, n, 0.33, 0.34, 0.036, s.zinc if n == "l" else s.olive, s.cast, s.steel, [box((0.05, 0.04, 0.04), (0.02, 0, -0.02), bevel=0.008, mat=s.cast), [slab([(0.04, z * 0.008), (0.07, z * 0.028), (0.115, z * 0.016), (0.07, z * 0.012)], 0.026, s.steel) for z in (-1, 1)]], s.zinc)

    def pose(p):
        b = M(*p["at"], rx=p["roll"], ry=p["lean"], rz=p["yaw"]); r.put("body", b); lamps(r, p["lamp"]); top = b @ Vector((0, 0, 0.60)); r.put("lens", Matrix.Translation(top) @ M(rz=p["pan"], ry=p["tilt"]), "lamp", "bezel"); r.put("wrap", b @ M(z=0.485)); up = M(rx=p["roll"] * 0.3, ry=p["lean"] * 0.3)
        r.put("cape", b @ M(-0.045, 0, 0.45) @ M(rz=180) @ M(ry=p["lean"] - p["flap"])); r.put("scarf", b @ M(-0.05, 0.07, 0.50) @ M(rz=168) @ M(ry=p["lean"] - p["flap"] * 1.6))
        m = b @ M(-0.085, -0.05, 0.22) @ M(ry=-p["mast"] + p["whip"], rx=p["whip"] * 0.6 + 5); r.put("mast", m)
        for i in range(5): r.put(f"rib{i}", m @ M(z=0.34 + 0.066 * i) @ M(rz=90) @ M(ry=-82 * (1 - p["fan"])))
        g = along(p["gun"], Vector(p["gun"]) + Vector(p["aim"]), (0, 1, 0)); r.put("gun", g); fwd, down = g.to_3x3() @ Vector((1, 0, 0)), g.to_3x3() @ Vector((0, 0, -1))
        for q, y in (("l", 1), ("r", -1)):
            x = p["f" + q]; f = M(*x[:3]) @ M(ry=x[3]); hip = b @ Vector((0, y * 0.085, 0)); k, a = elbow(hip, f @ Vector((0.02, 0, H)), L1, L2, (1, y * p["out"], 0.1)); r.seg("leg_" + q + "_a", hip, k); r.seg("leg_" + q + "_b", k, a); r.put("leg_" + q + "_d", Matrix.Translation(a - f.to_3x3() @ Vector((0.02, 0, H))) @ M(ry=x[3]))
            hold = p["hold"]; at = g @ Vector((-0.065, 0, -0.07) if q == "r" else (0.36, 0, -0.045)); free = p["h" + q]; k = hold if q == "l" else p["grip"]; tip = Vector(free).lerp(at, k); way = Vector(p["d" + q]).lerp(fwd * 0.6 - down * 0.8 + Vector((0, -y * 0.3, 0)), k); reach(r, q, b @ Vector((0, y * 0.17, 0.44)), tip, way, (-0.5, y * 0.9, -0.7), 0.07)
    Z = 0.98; rest = dict(at=(0.0, 0.0, Z), roll=0.0, lean=8.0, yaw=0.0, pan=0.0, tilt=4.0, lamp=1.0, flap=6.0, mast=14.0, whip=0.0, fan=0.0, gun=(0.20, -0.14, 1.12), aim=(0.72, 0.42, -0.36), hold=1.0, grip=1.0, hl=(0.3, 0.3, 1.1), dl=(1, 0, 0), hr=(0.3, -0.3, 1.1), dr=(1, 0, 0), out=0.18, fl=(0.10, 0.09, 0.0, 0.0), fr=(-0.12, -0.09, 0.0, 10.0))
    def idle(t): i = round(t * 4); pose({**rest, "at": ((0, 0.01, 0.012, -0.004)[i], (0, 0.012, -0.004, -0.014)[i], Z + (0, -0.010, 0.004, -0.014)[i]), "pan": (0, 13, 10, -9)[i], "tilt": (4, 2, 7, 3)[i], "roll": (0, 1.5, -1, -2)[i], "whip": (0, 6, -5, 3)[i], "flap": (6, 9, 4, 11)[i]})
    def step(t, metres, lean, lift, dip, duty, gun, aim): w, d = math.sin(TAU * t), math.cos(2 * TAU * t); pose({**rest, **gait(t, metres, lift, 0.06, duty), "at": (0.0, 0.014 * math.cos(TAU * t), Z - 0.02 - dip * d), "roll": 2 * math.cos(TAU * t), "yaw": 6 * w, "lean": lean, "whip": 7 * math.sin(2 * TAU * t), "flap": 20 + lean + 12 * math.sin(2 * TAU * t + 1), "gun": (gun[0], gun[1] + 0.02 * w, gun[2] - 0.01 * d), "aim": (aim[0], aim[1], aim[2] + 0.06 * w), "pan": 16 * math.sin(TAU * t + 0.6) if lean < 15 else 0.0})
    def walk(t): step(t, 1.55, 11, 0.17, 0.018, 0.60, (0.20, -0.14, 1.13), (0.62, 0.62, -0.20))
    def run(t): step(t, 3.00, 24, 0.34, 0.045, 0.36, (0.24, -0.15, 1.14), (0.48, 0.72, 0.24))
    ready = {**rest, "at": (-0.02, 0.0, Z - 0.05), "yaw": -20.0, "fl": (0.24, 0.10, 0.0, 0.0), "fr": (-0.24, -0.12, 0.0, 12.0)}; level = {**ready, "gun": (0.24, -0.09, 1.38), "aim": (1, 0.02, -0.01), "lean": 9.0, "tilt": 1.0, "pan": -2.0}
    def shoot(t): pose(score(t, (0, {**level, "gun": (0.23, -0.10, 1.31), "aim": (1, 0.08, -0.12)}), (0.17, level), (0.35, {**level, "at": (-0.07, 0.0, Z - 0.05), "gun": (0.13, -0.09, 1.41), "aim": (1, 0.02, 0.13), "lean": 0.0, "whip": -12.0, "flap": -8.0}), (0.62, {**level, "whip": 7.0}), (1, {**level, "gun": (0.23, -0.10, 1.31), "aim": (1, 0.08, -0.12), "whip": 0.0})))
    def attack(t): pose(score(t, (0, ready), (0.34, {**ready, "at": (-0.10, 0.0, Z - 0.08), "yaw": -36.0, "gun": (-0.02, -0.26, 1.22), "aim": (1, 0.10, 0.02), "whip": 8.0}), (0.50, {"at": (0.20, 0.0, Z - 0.13), "yaw": -8.0, "lean": 24.0, "gun": (0.56, -0.06, 1.16), "aim": (1, 0.02, -0.08), "fl": (0.52, 0.09, 0.0, 0.0), "fr": (-0.30, -0.10, 0.0, 26.0), "whip": -14.0, "flap": 34.0}), (0.66, {"whip": 8.0}), (1, {**ready, "whip": 0.0})))
    def cast(t): pose(score(t, (0, {**rest, "hl": (0.36, 0.20, 1.12)}), (0.26, {**rest, "hold": 0.0, "hl": (0.20, 0.32, 1.10), "dl": (0.6, 0.2, 0.6), "gun": (0.14, -0.26, 1.02), "aim": (0.45, -0.1, -0.9), "mast": 2.0, "fan": 0.35, "tilt": -8.0, "at": (0.0, 0.0, Z - 0.06)}), (0.50, {"hl": (0.62, 0.16, 1.52), "dl": (0.9, -0.1, 0.4), "fan": 1.0, "mast": -4.0, "whip": 0.0, "at": (0.02, 0.0, Z + 0.01), "tilt": -4.0}), (0.72, {"whip": 4.0}), (1, {**rest, "hold": 1.0, "hl": (0.36, 0.20, 1.12), "whip": 0.0, "fan": 0.0})))
    def hit(t): k = 1 - 0.6 * t; pose({**rest, "at": (-0.10 * k, 0.03 * k, Z - 0.06), "lean": 8 - 26 * k, "roll": 10 * k, "pan": 40 * k, "tilt": -14 * k, "whip": 22 * k, "flap": -10 * k, "fr": (-0.30, -0.12, 0.0, 14.0), "lamp": 0.34 if k == 1 else 1})
    down = {**rest, "at": (-0.06, 0.10, 0.07), "lean": 80.0, "roll": 0.0, "yaw": -24.0, "pan": 22.0, "tilt": 14.0, "hold": 0.0, "grip": 0.0, "hl": (0.62, 0.36, 0.04), "dl": (0.8, 0.5, 0.0), "hr": (0.16, -0.48, 0.04), "dr": (0.2, -0.9, 0.0), "gun": (0.34, -0.62, 0.05), "aim": (0.8, -0.5, 0.0), "fl": (-0.78, 0.36, 0.05, 78.0), "fr": (-0.50, -0.10, 0.10, 70.0), "mast": 40.0, "flap": 70.0, "whip": 0.0, "out": 0.8}
    def die(t): pose({**score(t, (0, {**rest, "lean": -10.0, "whip": 16.0, "roll": 6.0}), (0.26, {**rest, "at": (-0.02, 0.04, 0.78), "lean": 14.0, "roll": -8.0, "whip": -14.0, "gun": (0.30, -0.24, 0.90), "aim": (0.8, 0.0, -0.5)}), (0.52, {**rest, "at": (-0.04, 0.08, 0.44), "lean": 38.0, "yaw": -14.0, "hold": 0.4, "grip": 0.5, "hl": (0.5, 0.3, 0.3), "hr": (0.2, -0.4, 0.4), "gun": (0.34, -0.46, 0.40), "aim": (0.8, -0.3, -0.3), "fl": (-0.14, 0.20, 0.0, 30.0), "fr": (-0.34, -0.14, 0.0, 40.0), "whip": 10.0, "mast": 24.0}), (0.80, down), (0.90, {"whip": -6.0}), (1, {**down, "whip": 0.0})), "lamp": max(0, 1 - 1.2 * t)})
    def work(t): w = math.sin(TAU * t); pose({**rest, "at": (-0.06, 0.0, 0.62), "lean": 30.0, "hold": 0.0, "grip": 0.0, "gun": (-0.10, -0.12, 0.90), "aim": (-0.15, 0.42, 0.95), "hl": (0.50, 0.10, 0.34 + 0.03 * w), "dl": (0.6, -0.3, -0.7), "hr": (0.50 + 0.05 * w, -0.08, 0.36 + 0.05 * math.cos(TAU * t)), "dr": (0.6, 0.3, -0.7), "tilt": 34.0, "pan": 7 * w, "whip": 4 * w, "fl": (0.18, 0.13, 0.0, 0.0), "fr": (-0.20, -0.13, 0.0, 24.0)})
    def still(t): pose({**rest, "at": (-0.10, 0.0, 0.40 + 0.004 * t), "lean": 4.0, "tilt": 52.0, "pan": 5.0 * t, "gun": (0.10, -0.03, 0.62), "aim": (0.25, 0.85, 0.12), "hold": 1.0, "mast": 4.0, "whip": 3.0 * t, "flap": 2.0, "fl": (0.18, 0.10, 0.0, 0.0), "fr": (0.12, -0.10, 0.0, 0.0), "lamp": 0.8 + 0.45 * (t > 0)})
    return r, dict(idle=idle, walk=walk, run=run, attack=attack, shoot=shoot, cast=cast, hit=hit, die=die, work=work, rest=still), dict(walk=1.55, run=3.00)


# ---------------------------------------------------------------- run

HANDS = {f.__name__: f for f in (porter, fitter, lookout)}
STAND = dict(porter=("idle", 1, 26), fitter=("work", 1, 26), lookout=("idle", 3, 20)); TALL = 1.76


def slim(pixels, path, quality=70, limit=1_300_000):
    """Colour under `limit` bytes. Edges keep six steps of cover: their exact form is a third of a sheet of thin poles."""
    if pixels.ndim < 3 or pixels.shape[2] != 4: return encode(pixels, path, quality)
    pixels = pixels.copy(); pixels[..., 3] = (pixels[..., 3].astype("u2") + 25) // 51 * 51
    for q in range(quality, 45, -6):
        encode(pixels, path, q)
        if os.path.getsize(path) <= limit: break


def main():
    args = kit.args(); value = lambda flag, other=None: args[args.index(flag) + 1] if flag in args else other
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or not args[i - 1].startswith("--"))] or list(HANDS); zoom = float(value("--zoom", 1))
    for name in names:
        name, _, some = name.partition("="); kit.reset(samples=12 if some else 24); lit.__globals__["_lit"].clear(); rig, poses, metres = HANDS[name]()
        show = lambda a, i: poses[a](i / FRAMES[a][0] if FRAMES[a][2] or a in BLOW else i / (FRAMES[a][0] - 1))
        if "--figure" in args:
            import figures
            draft = "--draft" in args; *pose, turn = STAND[name]; show(*pose); kit.rest(rig.root); kit.bpy.context.view_layer.update(); figures.picture(rig.root, TALL, kit.ROOT / (".build/look/hands" if draft else "art/figures") / f"{name}{'_figure' if draft else ''}.webp", turn=turn, samples=48 if draft else 256); continue
        if some:
            sheet = kit.Sheet(f".build/look/hands/{name}"); rig.root.scale = (zoom,) * 3
            for w in some.split(","):
                a, i = w.split(":"); show(a, int(i))
                for n, f in enumerate(kit.shoot(rig.root, [int(d) for d in value("--dirs", "1,7,5").split(",")])): sheet.names[f"{a}{i}_{n}"] = sheet.add(f)
            sheet.save(); continue
        kit.webp = slim; sheet = kit.Sheet(f"art/people/{name}", quality=70, relief_quality=74, sharpen=0.25)
        for a, (n, fps, loop) in FRAMES.items():
            extra = {"metres": metres[a]} if a in metres else {"hit": BLOW[a]} if a in BLOW else {}
            sheet.anim(a, rig.root, n, lambda i: show(a, i), fps, loop, **extra)
        sheet.save()
        about = kit.Path(f"{sheet.path}.json"); about.write_text(json.dumps({**json.loads(about.read_text()), "lift": 0.75}, separators=(",", ":")))


if __name__ == "__main__": main()

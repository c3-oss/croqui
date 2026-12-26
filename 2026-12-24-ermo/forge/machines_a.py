"""Eight machines: `tools/heavy blender -b --factory-startup -P forge/machines_a.py -- courier raker`.

Add the word `draft` for a quick look: `.build/look/draft_<name>` with one frame of idle in five directions and the rest in one."""
import math, os, random, sys, traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import blows, homeward, kit, walker
from mathutils import Euler, Matrix, Vector
from kit import ball, box, cyl, lathe, paint, pipe, prism, rgb
from walker import area, band, beam, bolts, gait, glow, hazard, key, lamp, loft, outline, rod, seams, smooth, toss

TAU = math.tau
wave = lambda t, turn=0.0: math.sin(TAU * (t + turn))


def text(words, size, at, rot=(90, 0, 90), mat=None, deep=0.004):
    """Painted capitals around `at`, 0.72 of `size` high. `rot` (90, 0, 90) reads from +X, (90, 0, 0) from -Y, (90, 0, 180) from +Y, (0, 0, 90) from above."""
    cu = bpy.data.curves.new("text", "FONT"); cu.body = words; cu.extrude = deep; cu.offset = 0.006; cu.space_character = 1.06
    cu.font = bpy.data.fonts.load(str(kit.ROOT / "art/fonts/strong.ttf"), check_existing=True)
    if mat: cu.materials.append(mat)
    o = bpy.data.objects.new("text", cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); o = kit.join([o], "text")
    lo, hi = ([f(v.co[i] for v in o.data.vertices) for i in (0, 1)] for f in (min, max)); k = 0.72 * size / (hi[1] - lo[1])
    turn = Matrix.LocRotScale(Vector(at), Euler([math.radians(q) for q in rot]), None)
    o.data.transform(turn @ Matrix.Diagonal((k, k, 1, 1)) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, 0))); return o


def ring(n, r, z=0.0, turn=0.0): return [(r * math.cos(TAU * (i + turn) / n), r * math.sin(TAU * (i + turn) / n), z) for i in range(n)]


def metals(rust=0.35, grime=0.55, **more):
    """The greys that every machine shares."""
    m = {"dark": paint("dark", rgb("#46484a")), "steel": paint("steel", rgb("#74777a")), "rod": paint("rod", rgb("#a3a8ab")), "rubber": paint("rubber", rgb("#2b2c2e")),
         "black": paint("black", rgb("#27282a")), "bolt": paint("bolt", rgb("#5e6062"))}
    kit.weather(m["dark"], rust=rust, grime=grime, wear=0.5, **more); kit.weather(m["steel"], rust=rust, grime=grime, wear=0.4, **more)
    kit.weather(m["bolt"], rust=0.6, grime=0.3); kit.weather(m["rubber"], dust=0.35, **{k: v for k, v in more.items() if k != "dust"}); return m


def burnt_near(mat, at, reach):
    """Blackens the paint around a point of the model at rest, with a ragged edge. Call before `kit.weather`."""
    t, p, c = walker._base(mat); where = t.node("TexCoord", 3); far = t.node("VectorMath", 1, {"operation": "LENGTH"}, _0=t.node("VectorMath", 0, {"operation": "SUBTRACT"}, _0=where, _1=at))
    edge = t.math("ADD", t.math("DIVIDE", far, reach), t.mul(t.noise(where, 3.0, 5.0, 0.7), 0.9)); t.put(p.inputs["Base Color"], t.mix(t.mul(t.ramp(edge, 1.40, 1.05), 0.92), c, (0.013, 0.011, 0.010, 1))); return mat


def lit_from(mat, at, reach, color, near=0.0, side=None, gain=1.0, wrap=0.0):
    """Broken light from a lamp at a point of the model at rest, on the sides that face it, dark within `near`. With `side`, a direction, only that half is lit; `wrap` lets it reach around thin things. `glow(mat, k)` sets it. Call last."""
    t = kit.Tree(mat); p = kit.principled(mat); mat["gb"] = 0; where = t.node("TexCoord", 3); way = t.node("VectorMath", 0, {"operation": "SUBTRACT"}, _0=at, _1=where)
    face = t.node("VectorMath", 1, {"operation": "DOT_PRODUCT"}, _0=t.node("VectorMath", 0, {"operation": "NORMALIZE"}, _0=way), _1=t.node("TexCoord", 1)); far = t.node("VectorMath", 1, {"operation": "LENGTH"}, _0=way)
    k = t.mul(t.mul(t.ramp(far, reach, 0.0), t.ramp(face, -wrap, 0.5 - 0.5 * wrap)), t.mul(t.ramp(t.noise(where, 15.0, 4.0, 0.7), 0.30, 0.54), t.ramp(t.noise(where, 4.5, 2.0), 0.34, 0.52)))
    if near: k = t.mul(k, t.ramp(far, near * 0.75, near * 1.15))
    if side: k = t.mul(k, t.ramp(t.node("VectorMath", 1, {"operation": "DOT_PRODUCT"}, _0=way, _1=side), 0.05, -0.09))
    if gain != 1: k = t.mul(k, gain)
    v = mat.node_tree.nodes.new("ShaderNodeValue"); v.name = "power"; v.outputs[0].default_value = 1
    p.inputs["Emission Color"].default_value = (*color[:3], 1); t.put(p.inputs["Emission Strength"], t.mul(k, v.outputs[0])); return mat


def sheen(mat, tint, k=0.7):
    """Broken wet highlights along the upper side of round, dark parts."""
    t, p, c = walker._base(mat); up = t.xyz(t.node("NewGeometry", 1), 2); band = t.mul(t.ramp(up, 0.50, 0.74), t.ramp(up, 0.97, 0.84))
    t.put(p.inputs["Base Color"], t.mix(t.mul(t.mul(band, t.ramp(t.noise(t.node("TexCoord", 3), 13.0, 3.0, 0.6), 0.47, 0.60)), k), c, tint)); return mat


# ---------------------------------------------------------------- courier

def courier():
    r = walker.Rig("courier"); m = metals(rust=0.2, dust=0.25); H = 1.6
    shell = paint("shell", rgb("#8f8a7b")); band(shell, "z", H + 0.015, H + 0.055, rgb("#8a5a22")); area(shell, (0.165, -9, 0), (0.9, -0.02, 9), rgb("#4c5953"), 0.01); seams(shell, x=(-0.13, 0.16))
    band(shell, "x", -0.075, -0.030, rgb("#6f706e")); band(shell, "x", -0.255, -0.225, rgb("#857650")); kit.weather(shell, grime=0.85, streaks=0.8, wear=1.0, dust=0.3, rust=0.36, mud=0.3)
    duct = paint("duct", rgb("#7d7a6f")); kit.weather(duct, grime=0.8, wear=1.0, rust=0.36, streaks=0.5, mud=0.3)
    spare = paint("spare", rgb("#765236")); kit.weather(spare, grime=0.6, wear=0.8, rust=0.2)
    card = paint("card", rgb("#8a6a44")); kit.weather(card, grime=0.4, wet=0.5); tape = paint("tape", rgb("#b7a076"))
    ink = paint("ink", rgb("#2c2a27")); amber = paint("amber", rgb("#a3682a")); kit.weather(amber, grime=0.6, wear=0.9, rust=0.3); glass = paint("glass", rgb("#22262a"), vary=0)
    eye, strip, belly = lamp("eye", "#ffb040"), lamp("strip", "#ff9a28"), lamp("belly", "#ffd08a")
    blur = paint("blur", rgb("#4a4b4c"), alpha=0.22, vary=0); blur["ao"] = 0
    r.node("body", (0, 0, H)); r.node("box", (0, 0, H - 0.17), "body"); r.node("clampl", (0, 0.17, H - 0.1), "body"); r.node("clampr", (0, -0.17, H - 0.1), "body")

    body = [loft([(-0.36, 0.16, H - 0.05, H + 0.07, 0.05), (-0.33, 0.28, H - 0.09, H + 0.12, 0.08), (-0.24, 0.36, H - 0.11, H + 0.16, 0.10), (0.02, 0.38, H - 0.12, H + 0.19, 0.12),
                  (0.22, 0.35, H - 0.11, H + 0.17, 0.11), (0.33, 0.27, H - 0.08, H + 0.11, 0.08), (0.37, 0.16, H - 0.04, H + 0.06, 0.05)], shell),
            box((0.44, 0.26, 0.05), (-0.01, 0, H - 0.16), mat=m["dark"]),
            box((0.20, 0.17, 0.05), (-0.13, 0, H + 0.165), bevel=0.02, mat=m["dark"]), *[box((0.16, 0.012, 0.016), (-0.13, y, H + 0.21), mat=m["steel"]) for y in (-0.05, 0, 0.05)],
            loft([(0.29, 0.29, H - 0.045, H + 0.075, 0.05), (0.36, 0.22, H - 0.035, H + 0.06, 0.045), (0.385, 0.15, H - 0.02, H + 0.045, 0.03)], glass),
            pipe([(-0.27, 0.10, H + 0.13), (-0.31, 0.11, H + 0.34), (-0.40, 0.12, H + 0.50)], 0.007, m["rubber"]), cyl(0.03, 0.05, (-0.27, 0.10, H + 0.11), mat=m["dark"]),
            homeward.mark(0.22, (0.11, 0, H + 0.188), (0, 0, 90), amber, 0.006), text("HW", 0.07, (0.00, -0.188, H + 0.07), (80, 0, 0), ink), homeward.mark(0.085, (-0.10, -0.188, H + 0.072), (80, 0, 0), amber), text("HW", 0.07, (-0.10, 0.188, H + 0.07), (80, 0, 180), ink), homeward.mark(0.085, (0.00, 0.188, H + 0.072), (80, 0, 180), amber)]
    body += [ball(0.036, (0.365, y, H + 0.012), (0.7, 1, 1), eye) for y in (-0.062, 0.062)]
    body += [box((0.24, 0.014, 0.022), (-0.02, y, H - 0.075), mat=strip) for y in (-0.186, 0.186)] + [box((0.014, 0.16, 0.022), (-0.345, 0, H - 0.02), mat=strip)]
    r.add("body", body); r.add("body", cyl(0.05, 0.02, (0.24, 0, H - 0.13), mat=belly))

    fans = {}
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        c = (sx * 0.38, sy * 0.40, H + 0.05); n = r.node(f"arm{i}", (sx * 0.2, sy * 0.16, H + 0.02), "body"); s = r.node(f"fan{i}", c, n); fans[s] = 1 if sx * sy > 0 else -1
        R = 0.20
        r.add(n, lathe([(R - 0.018, -0.055), (R + 0.006, -0.06), (R + 0.024, -0.03), (R + 0.026, 0.02), (R + 0.008, 0.055), (R - 0.02, 0.045), (R - 0.022, -0.03), (R - 0.018, -0.055)], c, seg=40, mat=spare if i == 2 else duct),
              beam((sx * 0.13, sy * 0.10, H), (sx * 0.27, sy * 0.28, H + 0.03), 0.07, 0.05, m["dark"], w2=0.05), pipe([(sx * 0.08, sy * 0.15, H + 0.06), (sx * 0.17, sy * 0.20, H + 0.10), (sx * 0.27, sy * 0.27, H + 0.05)], 0.011, m["rubber"]),
              cyl(0.045, 0.075, (c[0], c[1], c[2] - 0.055), mat=m["dark"]), *[rod((c[0], c[1], c[2] - 0.035), (c[0] + 0.19 * math.cos(a), c[1] + 0.19 * math.sin(a), c[2] - 0.035), 0.009, m["dark"]) for a in (0.5, 0.5 + TAU / 3, 0.5 + 2 * TAU / 3)],
              box((0.02, 0.05, 0.02), (c[0] + sx * 0.225, c[1], c[2] - 0.01), mat=strip),
              beam((c[0], c[1] + sy * 0.18, c[2] - 0.04), (c[0], c[1] + sy * 0.18, c[2] - 0.17), 0.02, 0.05, m["dark"]))
        r.add(s, cyl(0.175, 0.003, c, bevel=0, mat=blur), *[box((0.34, 0.032, 0.006), (c[0], c[1], c[2] + 0.004), (14, 0, a), mat=m["black"]) for a in (0, 90)], cyl(0.026, 0.03, c, mat=m["steel"]))

    r.add("box", box((0.33, 0.27, 0.23), (0, 0, H - 0.40), bevel=0.008, mat=card), box((0.334, 0.05, 0.234), (0, 0, H - 0.402), bevel=0.004, mat=tape), box((0.09, 0.004, 0.07), (0.09, -0.137, H - 0.33), mat=paint("label", rgb("#bdb7a6"))),
          box((0.004, 0.09, 0.07), (0.167, 0.07, H - 0.33), mat=paint("label2", rgb("#bdb7a6"))))
    for n, s in (("clampl", 1), ("clampr", -1)):
        r.add(n, *[beam((x, s * 0.17, H - 0.1), (x, s * 0.165, H - 0.27), 0.035, 0.016, m["steel"]) for x in (-0.1, 0.1)], box((0.26, 0.022, 0.05), (0, s * 0.158, H - 0.31), mat=m["rubber"]))

    def fly(spin, move=(0, 0, 0), rot=(0, 0, 0), light=1.0, grip=0.0):
        r.clear(); r.set("body", move, rot); glow(eye, light); glow(strip, 0.75 * light); glow(belly, light)
        for f, way in fans.items(): r.set(f, rot=(0, 0, way * spin))
        r.set("clampl", rot=(-grip, 0, 0)); r.set("clampr", rot=(grip, 0, 0))

    def idle(t, i): fly(i * 37, (0, 0.012 * wave(t), 0.035 * wave(t, 0.25)), (2 * wave(t), 1.5 * wave(t, 0.3), 0), 0.85 + 0.15 * wave(t)); r.solve()
    def walk(t, i): fly(i * 41, (0, 0, 0.03 * wave(2 * t)), (3 * wave(t), 13 + 2 * wave(2 * t), 0), 0.9); r.solve()
    def attack(t, i):
        z = key(t, (0, 0), (0.20, 0.55, "out"), (0.33, 0.62), (0.45, -1.13, "in"), (0.54, -1.02), (0.62, -1.13), (0.72, -1.10), (1, 0)); tilt = key(t, (0, 0), (0.2, -10), (0.33, -4), (0.42, 8), (0.45, 0), (0.85, 6), (1, 0))
        fly(i * (47 if t < 0.33 else 13), (0, 0, z), (key(t, (0, 0), (0.45, 0), (0.54, 6), (0.7, 0)), tilt, 0), 1 if t > 0.32 else 0.3 + 0.7 * (i % 2), key(t, (0, 0), (0.2, 14), (0.42, 14), (0.55, 0))); r.solve()
    def hit(t, i): fly(i * 29, (key(t, (0, -0.12), (1, 0)), 0, key(t, (0, -0.06), (1, 0))), (key(t, (0, 24), (0.5, -9), (1, 2)), key(t, (0, -17), (1, 0)), 0), (0.25, 1, 0.7)[min(i, 2)]); r.solve()
    def rotor(t, i):
        fly(i * 53, (0, 0, key(t, (0, 0), (0.25, 0.06), (0.45, -0.62, "in"), (0.8, -0.50), (1, 0))), (0, key(t, (0, 0), (0.3, -12), (0.45, 20), (0.8, 16), (1, 0)), key(t, (0, 0), (0.3, -35), (0.45, 60, "in"), (0.86, 330, "line"), (1, 360))), 1 if t > 0.3 or i % 2 else 0.3, key(t, (0, 0), (0.3, 8), (1, 0))); r.solve()
    def die(t, i):
        z = key(t, (0, 0), (0.18, 0.10), (0.5, -1.30, "in"), (0.6, -1.20, "out"), (0.72, -1.36, "in")); roll = key(t, (0, 0), (0.18, -20), (0.5, -78), (0.62, -118), (0.75, -152), (1, -152))
        fly(i * (31 if t < 0.5 else 0), (key(t, (0, 0), (0.5, 0.18), (0.8, 0.34)), key(t, (0, 0), (0.5, -0.1), (0.8, -0.22)), z), (roll, key(t, (0, 0), (0.5, 14), (0.75, 5)), key(t, (0, 0), (0.75, 38))), max(0.0, (1, 0.3, 0.9, 0.2, 0.6, 0.15, 0.4, 0.1, 0.06, 0.05)[min(i, 9)]), 20 * t)
        if t > 0.45:
            u = (t - 0.45) * 1.6; a, b, c = toss(u, (0.7, 0.9, 1.0)); f = smooth(u * 1.6); r.put("arm0", (0.55 + a * 0.6, 0.35 + b * 0.5, 0.10 + max(0, 0.5 * (1 - f))), (160 * f, 20 * f, 40 * f))
            a, b, c = toss(u, (-0.8, 1.0, 0.6)); r.put("box", (-0.15 + a * 0.7, 0.25 + b * 0.6, 0.23 + 0.5 * (1 - f)), (90 * f, 0, 35 * f))
        r.solve()
    return r, [("idle", 8, 12, True, idle), ("walk", 8, 14, True, walk), ("b:attack", 14, 14, False, attack), ("hit", 3, 14, False, hit), ("b:die", 10, 14, False, die), ("rotor", (0.12, 0.28, 0.45, 0.53, 0.61, 0.69, 0.77, 0.92), 14, False, rotor)], {}


# ---------------------------------------------------------------- raker

def raker():
    r = walker.Rig("raker"); m = metals(rust=0.45, grime=0.6, soot=0.35)
    ochre = paint("ochre", rgb("#94702f")); kit.weather(ochre, rust=0.46, streaks=0.7, wear=0.85, grime=0.6, soot=0.42, fade=0.85)
    spare = paint("spare", rgb("#8b8f8a")); kit.weather(spare, rust=0.42, streaks=0.6, wear=0.7, grime=0.5, soot=0.3)
    tip = hazard("tip", rgb("#9a7832"), rgb("#2b2a28"), 0.05); kit.weather(tip, wear=0.8, rust=0.45, grime=0.4)
    coil = paint("coil", rgb("#8a4630")); kit.weather(coil, grime=0.5, wear=0.5); ink = paint("ink", rgb("#c9c0a6")); kit.weather(ink, grime=0.4, wear=0.3); glass = paint("glass", rgb("#202427"), vary=0)
    eye, pin = lamp("eye", "#ffb040"), lamp("pin", "#ff7a22")
    H = 1.42; r.node("hull", (0, 0, H)); r.node("head", (0.36, 0, H + 0.16), "hull"); r.node("mag", (0.02, 0, H - 0.12), "hull"); r.node("disc", (0.02, 0, 0.78), "mag")

    r.add("hull", lathe([(0.0, -0.16), (0.30, -0.16), (0.36, -0.12), (0.36, -0.03), (0.30, 0.02), (0, 0.02)], (0, 0, H), mat=m["dark"]),
          loft([(-0.50, 0.30, H + 0.04, H + 0.26, 0.05), (-0.44, 0.44, H, H + 0.36, 0.08), (-0.10, 0.50, H, H + 0.42, 0.10), (0.20, 0.44, H, H + 0.34, 0.09), (0.34, 0.28, H + 0.03, H + 0.22, 0.06)], ochre),
          box((0.16, 0.50, 0.24), (-0.52, 0, H - 0.02), bevel=0.03, mat=tip),
          *[box((0.03, 0.30, 0.02), (x, 0, H + 0.415 - abs(x + 0.1) * 0.12), mat=m["black"]) for x in (-0.28, -0.21, -0.14, -0.07)],
          pipe([(-0.40, 0.17, H + 0.30), (-0.42, 0.18, H + 0.52), (-0.50, 0.19, H + 0.60)], 0.035, m["dark"]), cyl(0.045, 0.07, (0.08, -0.12, H + 0.37), mat=pin),
          text("1001", 0.24, (-0.12, -0.256, H + 0.21), (84, 0, 0), ink), text("1001", 0.24, (-0.12, 0.256, H + 0.21), (84, 0, 180), ink))
    r.add("head", box((0.16, 0.12, 0.08), (0.36, 0, H + 0.11), mat=m["dark"]), loft([(0.38, 0.28, H + 0.05, H + 0.25, 0.04), (0.56, 0.31, H + 0.03, H + 0.24, 0.05), (0.60, 0.25, H + 0.06, H + 0.21, 0.04)], m["dark"]),
          *[cyl(0.056, 0.03, (0.59, y, H + 0.135), (0, 90, 0), mat=eye) for y in (-0.066, 0.066)], box((0.22, 0.35, 0.022), (0.53, 0, H + 0.245), (0, 8, 0), mat=ochre))
    r.add("mag", rod((0.02, 0, H - 0.10), (0.02, 0, 1.0), 0.085, m["dark"]), rod((0.02, 0, 1.06), (0.02, 0, 1.0), 0.10, m["steel"]))
    r.add("disc", rod((0.02, 0, 1.25), (0.02, 0, 0.78), 0.05, m["rod"]), lathe([(0, 0.13), (0.14, 0.13), (0.18, 0.08), (0.34, 0.06), (0.37, 0.03), (0.37, -0.07), (0.33, -0.10), (0, -0.10)], (0.02, 0, 0.76), mat=m["steel"]),
          lathe([(0.375, 0.02), (0.395, 0.01), (0.395, -0.05), (0.375, -0.06)], (0.02, 0, 0.76), mat=coil), *[beam((0.02 + 0.13 * math.cos(a), 0.13 * math.sin(a), 0.86), (0.02 + 0.34 * math.cos(a), 0.34 * math.sin(a), 0.835), 0.03, 0.03, m["dark"]) for a in [TAU * k / 8 for k in range(8)]])
    tines = {}
    for k in range(4):
        a = TAU * (k + 0.5) / 4; c, s = math.cos(a), math.sin(a); at = lambda q, z: (0.02 + q * c, q * s, z); n = r.node(f"tine{k}", at(0.36, 0.78), "disc"); tines[n] = (-s, c, 0)
        r.add(n, beam(at(0.32, 0.79), at(0.56, 0.68), 0.09, 0.07, ochre, over=0.02, up=(0, 0, 1)), beam(at(0.56, 0.69), at(0.55, 0.42), 0.085, 0.07, ochre, w2=0.07, h2=0.06, over=0.02, up=(c, s, 0)),
              beam(at(0.55, 0.43), at(0.36, 0.20), 0.07, 0.06, m["steel"], w2=0.03, h2=0.025, over=0.015, up=(c, s, 0)), cyl(0.05, 0.12, (at(0.36, 0.78)[0] - (-s) * 0.06, at(0.36, 0.78)[1] - c * 0.06, 0.78), (0, 90, math.degrees(a) + 90), mat=m["dark"]))
    junk = [paint("j1", rgb("#6d5a4c")), paint("j2", rgb("#5a6468")), paint("j3", rgb("#7d7a70"))]; [kit.weather(j, rust=0.6, soot=0.4) for j in junk]
    r.node("junk", (0.02, 0, 0.66), "disc")
    scrap = r.add("junk", box((0.30, 0.22, 0.012), (0.10, 0.10, 0.62), (24, 10, 30), mat=junk[1]), box((0.16, 0.12, 0.10), (-0.12, -0.08, 0.55), (10, 20, 50), mat=junk[2]), lathe([(0.05, 0), (0.10, 0.0), (0.12, 0.05), (0.10, 0.07)], (0.05, -0.16, 0.56), (70, 0, 20), mat=junk[0]),
                  pipe([(-0.2, 0.1, 0.63), (-0.16, 0.2, 0.52), (0.0, 0.18, 0.44), (0.06, 0.26, 0.36)], 0.012, junk[0]), rod((-0.1, 0.12, 0.62), (-0.24, 0.02, 0.40), 0.022, junk[0]))

    legs, home = {}, {}
    for n, sx, sy in (("fl", 1, 1), ("fr", 1, -1), ("rl", -1, 1), ("rr", -1, -1)):
        hip, knee, foot = (0.28 * sx, 0.25 * sy, H + 0.02), (0.70 * sx, 0.66 * sy, 2.02), (0.96 * sx, 0.88 * sy, 0.13); legs[n] = (sx, sy); home[n] = foot; r.leg(n, "hull", hip, knee, foot)
        out = Vector((sx, sy, 0)); k = lambda t: tuple(h + (q - h) * t for h, q in zip(hip, knee)); f = lambda t: tuple(h + (q - h) * t for h, q in zip(knee, foot))
        r.add("hull", rod((hip[0] - sy * 0.09, hip[1] + sx * 0.09, hip[2]), (hip[0] + sy * 0.09, hip[1] - sx * 0.09, hip[2]), 0.075, m["dark"]))
        skin = spare if n == "fr" else ochre
        r.add(n + ".a", beam(hip, k(0.97), 0.13, 0.17, skin, w2=0.10, h2=0.12, over=0.03), rod((knee[0] - sy * 0.085, knee[1] + sx * 0.085, knee[2]), (knee[0] + sy * 0.085, knee[1] - sx * 0.085, knee[2]), 0.07, m["dark"]), beam(k(0.25), k(0.6), 0.138, 0.05, m["black"]))
        r.add(n + ".b", beam(f(-0.03), f(0.93), 0.085, 0.12, m["dark"], w2=0.05, h2=0.055, up=out), beam(tuple(a + b * 0.05 for a, b in zip(f(0.10), out)), tuple(a + b * 0.035 for a, b in zip(f(0.52), out)), 0.12, 0.03, skin if n != "rl" else spare, w2=0.08, up=out),
              beam(f(0.80), f(0.92), 0.07, 0.075, tip, up=out), rod(f(0.92), f(1.0), 0.03, m["rod"]))
        r.add(n + ".c", ball(0.05, foot, mat=m["dark"]), cyl(0.10, 0.05, (foot[0], foot[1], 0.05), r2=0.05, mat=m["dark"]), cyl(0.115, 0.05, (foot[0], foot[1], 0.0), mat=m["rubber"]))
        r.piston(n + ".a", tuple(a - b * 0.02 for a, b in zip(k(0.30), (0, 0, 5))), n + ".b", tuple(a - b * 0.02 for a, b in zip(f(0.20), (sx * 3, sy * 3, 0))), 0.032, m["dark"], m["rod"])
        r.hose("hull", (0.20 * sx, 0.24 * sy, H + 0.28), n + ".b", tuple(a - b * 0.03 for a, b in zip(f(0.12), (sx * 2, sy * 2, 0))), 0.014, m["rubber"], slack=1.2, out_a=(0.08 * sx, 0.08 * sy, 0.18))

    def stand(body=(0, 0, 0), rot=(0, 0, 0), feet=None, mag=(0, 0), drop=0.0, claw=0.0, light=1.0, head=(0, 0, 0)):
        r.clear(); r.set("hull", body, rot); r.set("mag", rot=(mag[0], mag[1], 0)); r.set("disc", (0, 0, drop)); r.set("head", rot=head); glow(eye, light); glow(pin, light)
        for n, axis in tines.items(): r.set(n, rot=walker.about(axis, -claw))
        for n, h in home.items(): r.reach(n, tuple(a + b for a, b in zip(h, (feet or {}).get(n, (0, 0, 0)))))

    beat = {"fl": 0.0, "rr": 0.04, "fr": 0.5, "rl": 0.54}
    def idle(t, i): stand((0, 0.02 * wave(t), -0.03 + 0.025 * wave(t, 0.25)), (1.5 * wave(t), 1.2 * wave(t, 0.2), 0), mag=(-3 * wave(t, 0.1), 2 * wave(t, 0.3)), claw=8 + 5 * wave(t), light=0.9, head=(0, 0, 14 * wave(t))); r.solve()
    def walk(t, i):
        feet = {n: (g[0], 0, g[1]) for n in home for g in [gait(t + beat[n], 1.1 * 0.56, 0.26, 0.56)]}
        stand((0, 0.025 * wave(t), 0.02 + 0.03 * wave(2 * t, 0.1)), (2.5 * wave(t), 2 * wave(2 * t), 0), feet, mag=(4 * wave(t, 0.35), 5 * wave(2 * t, 0.4)), claw=4); r.solve()
    def attack(t, i):
        body = key(t, (0, (0, 0, 0)), (0.30, (-0.26, 0, 0.16)), (0.38, (-0.28, 0, 0.18)), (0.45, (0.34, 0, -0.34)), (0.62, (0.32, 0, -0.30)), (1, (0, 0, 0)))
        stand(body, (0, key(t, (0, 0), (0.30, -20), (0.38, -22), (0.45, 15), (0.62, 12), (1, 0)), 0), {n: (0, 0, key(t, (0, 0), (0.25, 0.22), (0.38, 0.30), (0.45, 0), (1, 0))) for n in ("fl", "fr")},
              mag=(0, key(t, (0, 0), (0.32, 30), (0.38, 32), (0.45, -62), (0.62, -55), (1, 0))), drop=key(t, (0, 0), (0.32, 0.20), (0.38, 0.2), (0.45, -0.12), (0.62, -0.05), (1, 0)), claw=key(t, (0, 6), (0.30, 44), (0.45, 40), (0.55, -8), (0.75, -6), (1, 6)), light=1 if t > 0.36 or i % 2 else 0.35); r.solve()
    def hit(t, i): stand((key(t, (0, -0.14), (1, -0.02)), 0.03, key(t, (0, -0.10), (1, -0.03))), (key(t, (0, 9), (1, -2)), key(t, (0, -10), (1, 0)), 0), mag=(12, 14), claw=18, light=0.3 if i == 0 else 0.9); r.solve()
    def charge(t, i):
        up = key(t, (0, 0), (0.25, -0.62), (0.32, -0.62), (0.55, 0.70, "out"), (0.80, 0.05), (0.88, -0.45), (1, -0.05)); air = key(t, (0, 0), (0.34, 0), (0.55, 0.62), (0.78, 0.0), (1, 0))
        reach = key(t, (0, 0), (0.34, 0), (0.55, -0.12), (0.78, 0.20), (1, 0))
        stand((key(t, (0, 0), (0.25, -0.12), (0.55, 0.10), (1, 0)), 0, up), (0, key(t, (0, 0), (0.25, -6), (0.55, -14), (0.80, 10), (1, 0)), 0), {n: (reach * s[0] + 0.05, reach * s[1], air) for n, s in legs.items()}, claw=key(t, (0, 5), (0.5, 40), (1, 5)), drop=0.12); r.solve()
    def special(t, i):
        stand((key(t, (0, 0), (0.35, -0.18), (0.48, 0.20), (1, 0)), 0, 0.10), (0, key(t, (0, 0), (0.35, -8), (0.48, 12), (1, 0)), 0), mag=(0, key(t, (0, 0), (0.35, 78), (0.48, -70), (0.65, -50), (1, 0))), drop=0.22, claw=key(t, (0, 0), (0.35, 0), (0.48, 48), (1, 6))); r.show(scrap, t < 0.46); r.solve()
    def die(t, i):
        z = key(t, (0, 0), (0.2, 0.08), (0.55, -0.90, "in"), (0.65, -0.84), (0.75, -0.94), (1, -0.94)); splay = key(t, (0, 0), (0.2, 0.05), (0.6, 0.60), (1, 0.66))
        stand((key(t, (0, 0), (0.6, 0.10)), key(t, (0, 0), (0.6, -0.14)), z), (key(t, (0, 0), (0.2, -8), (0.6, 26), (1, 22)), key(t, (0, 0), (0.2, -12), (0.6, 10)), key(t, (0, 0), (1, 14))), {n: (splay * s[0] * (1.1 if n != "rl" else 0.2), splay * s[1] * (0.9 if n != "fr" else 0.3), 0) for n, s in legs.items()},
              light=(1, 0.2, 0.9, 0.1, 0.4, 0.05, 0, 0)[min(i, 7)], claw=key(t, (0, 5), (0.6, 60)), head=(0, key(t, (0, 0), (0.7, 38)), 20 * t)); r.show(scrap, False)
        r.put("disc", (0.12 + 0.2 * smooth(t * 1.6), -0.05, max(0.20, key(t, (0, 0.78), (0.5, 0.22, "in")))), (0, key(t, (0, 0), (0.6, 24)), 0))
        if t > 0.35:
            u = smooth((t - 0.35) * 2.5); del r.aims["fr"]; r.set("fr.a", rot=(-30 * u, 45 * u, 0)); turn = walker.about((0.55, 0.83, 0), 106 * u) @ walker.about((0, 0, 1), -25 * u); low = (turn @ (r.rest["fr.c"] - r.rest["fr.b"])).z
            r.put("fr.b", (0.62 + 0.35 * u, -0.72 - 0.5 * u, max(0.09, 0.12 - low, 1.6 - 1.55 * u)), turn)
        r.solve()
    return r, [("idle", 4, 5, True, idle), ("walk", 6, 10, True, walk), ("b:attack", 7, 11, False, attack), ("hit", 1, 8, False, hit), ("b:die", 6, 10, False, die), ("charge", 5, 10, False, charge), ("b:special", 5, 10, False, special)], {"keys": {"walk": {"metres": 1.1}, "charge": {"hit": 0.7}, "special": {"hit": 0.4}}}


# ---------------------------------------------------------------- tracker

def tracker():
    r = walker.Rig("tracker"); m = metals(rust=0.25, grime=0.35, salt=0.35)
    white = paint("white", rgb("#a9aaa4")); kit.weather(white, rust=0.30, streaks=0.6, grime=0.35, wear=0.4, salt=0.45); ink = paint("ink", rgb("#33383c"))
    crust = paint("crust", rgb("#c2c0b8")); eye, heat = lamp("eye", "#ffe0b0"), lamp("heat", "#fff0c8", "#3b4246")
    glass = lamp("mirror", "#fff2d2"); glass["ao"] = 0.25; t = kit.Tree(glass); p = kit.principled(glass)
    n, view = t.node("NewGeometry", 1), t.node("NewGeometry", 4); back = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=view); back.node.inputs[3].default_value = -1
    bounce = t.xyz(t.node("VectorMath", 0, {"operation": "REFLECT"}, _0=back, _1=n), 2); streak = t.noise(t.node("Mapping", Vector=t.node("TexCoord", 3), Scale=(1, 1, 0.25)), 5.0)
    high = t.math("SUBTRACT", t.xyz(t.node("TexCoord", 3), 2), 2.38); v = t.math("ADD", t.math("ADD", bounce, t.mul(high, 0.42)), t.mul(t.math("SUBTRACT", streak, 0.5), 0.16)); sky = t.mix(t.ramp(v, -0.05, 0.75), rgb("#93a3ab"), rgb("#33424f")); land = t.mix(t.ramp(v, -0.9, -0.05), rgb("#8d897e"), rgb("#b9b5a8"))
    t.put(p.inputs["Base Color"], t.mix(t.ramp(v, -0.07, -0.03), land, sky)); kit.weather(glass, salt=0.08, grime=0.25)
    mid = t.node("VectorMath", 1, {"operation": "DISTANCE"}, _0=t.node("TexCoord", 3), _1=(0.14, 0, 2.38)); power = p.inputs["Emission Strength"].links[0].from_socket
    t.put(p.inputs["Emission Strength"], t.mul(power, t.math("SUBTRACT", 1.0, t.mul(t.ramp(mid, 0.1, 1.5), 0.72))))
    dead = paint("dead", rgb("#2f363b"), vary=0.3); kit.weather(dead, salt=0.12, grime=0.3)
    r.node("hull", (0, 0, 1.30)); r.node("pan", (0, 0, 1.52), "hull"); r.node("tilt", (0.04, 0, 2.38), "pan")
    r.add("hull", cyl(0.27, 0.30, (0, 0, 1.14), seg=8, bevel=0.03, mat=white), cyl(0.20, 0.10, (0, 0, 1.44), mat=m["dark"]), cyl(0.17, 0.12, (0, 0, 1.03), mat=m["dark"]), box((0.24, 0.30, 0.22), (-0.34, 0, 1.14), bevel=0.03, mat=white), box((0.02, 0.2, 0.1), (-0.465, 0, 1.2), mat=m["black"]),
          cyl(0.055, 0.04, (0.255, 0, 1.29), (0, 90, 0), mat=eye), box((0.03, 0.18, 0.15), (0.245, 0, 1.215), mat=m["black"]), text("T 101", 0.11, (-0.34, -0.153, 1.25), (90, 0, 0), ink), text("T 101", 0.11, (-0.34, 0.153, 1.25), (90, 0, 180), ink))
    r.add("pan", rod((0, 0, 1.50), (0, 0, 2.10), 0.085, white, r2=0.07), box((0.18, 0.30, 0.18), (-0.02, 0, 2.02), bevel=0.02, mat=m["dark"]), *[beam((-0.02, y, 2.1), (0.0, y, 2.40), 0.04, 0.12, m["steel"]) for y in (-0.16, 0.16)], box((0.16, 0.12, 0.30), (-0.13, 0.0, 1.62), bevel=0.02, mat=white))
    X, Z = 0.14, 2.38
    frame = [beam((X - 0.07, y, Z - 0.92), (X - 0.07, y, Z + 0.92), 0.04, 0.05, m["steel"]) for y in (-0.83, 0, 0.83)] + [beam((X - 0.06, -1.18, Z + z), (X - 0.06, 1.18, Z + z), 0.04, 0.04, m["steel"]) for z in (-0.62, 0, 0.62)]
    frame += [beam((X - 0.10, s * 0.1, Z), (X - 0.08, s * 1.05, Z + q * 0.80), 0.03, 0.03, m["dark"]) for s in (-1, 1) for q in (-1, 1)] + [rod((0.04, -0.24, Z), (0.04, 0.24, Z), 0.07, m["dark"])]
    r.add("tilt", *frame); r.node("lens", (X + 0.88, 0, Z), "tilt")
    r.add("lens", cyl(0.10, 0.10, (X + 0.80, 0, Z), (0, 90, 0), r2=0.07, mat=m["dark"]), cyl(0.062, 0.03, (X + 0.775, 0, Z), (0, 90, 0), mat=heat), cyl(0.04, 0.03, (X + 0.89, 0, Z), (0, 90, 0), mat=heat)); r.add("tilt", *[rod((X, y, Z + z), (X + 0.82, y * 0.08, Z + z * 0.08), 0.013, m["steel"]) for y, z in ((-0.40, -0.31), (0.40, -0.31), (0, 0.33))])
    facets = {}
    for i in range(3):
        for j in range(3):
            y, z = (i - 1) * 0.83, Z + (j - 1) * 0.64; n = r.node(f"f{i}{j}", (X, y, z), "tilt"); facets[n] = (i - 1, j - 1)
            if (i, j) == (0, 2): r.add(n, prism([(-0.40, -0.30), (0.40, -0.30), (0.10, -0.02), (-0.16, 0.10), (-0.40, 0.02)], 0.02, (X, y, z), (90, 0, 90), mat=dead)); continue
            c = 0.07; w, h = 0.40, 0.305; r.add(n, prism([(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c)], 0.018, (X, y, z), (90, 0, 90), bevel=0.003, mat=glass if (i, j) != (2, 0) else dead),
                  box((0.014, 2 * w - 0.02, 2 * h - 0.02), (X - 0.012, y, z - h + 0.01), mat=white))
    home, side = {}, {}
    for n, sx, sy in (("fl", 1, 1), ("fr", 1, -1), ("rl", -1, 1), ("rr", -1, -1)):
        hip, knee, foot = (0.20 * sx, 0.20 * sy, 1.24), (0.62 * sx, 0.60 * sy, 1.60), (0.84 * sx, 0.80 * sy, 0.10); home[n] = foot; side[n] = (sx, sy); r.leg(n, "hull", hip, knee, foot); out = Vector((sx, sy, 0))
        k = lambda t: tuple(h + (q - h) * t for h, q in zip(hip, knee)); f = lambda t: tuple(h + (q - h) * t for h, q in zip(knee, foot)); cross = (-sy * 0.07, sx * 0.07, 0)
        r.add(n + ".a", beam(hip, knee, 0.10, 0.13, white, w2=0.07, h2=0.09, over=0.02), rod(tuple(a - b for a, b in zip(knee, cross)), tuple(a + b for a, b in zip(knee, cross)), 0.055, m["dark"]))
        r.add(n + ".b", beam(f(0), f(0.55), 0.07, 0.10, white, w2=0.055, h2=0.07, up=out), rod(f(0.5), f(1.0), 0.028, m["rod"]), rod(f(0.52), f(0.58), 0.042, m["dark"]))
        r.add(n + ".c", ball(0.045, foot, mat=m["dark"]), cyl(0.17, 0.03, (foot[0], foot[1], 0.0), mat=m["steel"]), cyl(0.09, 0.05, (foot[0], foot[1], 0.03), r2=0.05, mat=m["dark"]), kit.debris(7, 0.16, [crust], (0.02, 0.045), seed=sx * 2 + sy, at=(foot[0], foot[1], 0.02)))
        r.piston("hull", (0.16 * sx, 0.16 * sy, 1.06), n + ".a", tuple(a - b for a, b in zip(k(0.72), (0, 0, 0.05))), 0.028, m["dark"], m["rod"])
    r.hose("hull", (-0.30, 0.12, 1.36), "tilt", (X - 0.12, 0.3, Z - 0.3), 0.018, m["rubber"], slack=1.3, out_a=(-0.15, 0, 0.1), out_b=(-0.2, 0, 0))
    r.hose("hull", (-0.30, -0.12, 1.36), "pan", (-0.1, -0.12, 2.08), 0.014, m["rubber"], slack=1.25, out_a=(-0.2, 0, 0.1), out_b=(-0.2, 0, 0))

    def stand(body=(0, 0, 0), rot=(0, 0, 0), feet=None, pan=0.0, tilt=-14.0, focus=0.0, hot=0.0, light=1.0):
        r.clear(); r.set("hull", body, rot); r.set("pan", rot=(0, 0, pan)); r.set("tilt", rot=(0, tilt, 0)); glow(eye, light); glow(heat, hot); glow(glass, max(0, hot - 0.25) * 1.2)
        for n, (i, j) in facets.items(): r.set(n, rot=(0, j * focus, -i * focus))
        for n, h in home.items(): r.reach(n, tuple(a + b for a, b in zip(h, (feet or {}).get(n, (0, 0, 0)))))
    beat = {"fl": 0.0, "rr": 0.25, "fr": 0.5, "rl": 0.75}
    def idle(t, i): stand((0, 0, 0.012 * wave(t)), pan=7 * wave(t), tilt=-16 + 2 * wave(t, 0.25), focus=2 * wave(t), light=0.9); r.solve()
    def walk(t, i):
        feet = {n: (g[0], 0, g[1]) for n in home for g in [gait(t + beat[n], 0.72, 0.20, 0.72)]}
        stand((0.02 * wave(2 * t), 0.045 * wave(t, 0.1), 0.02 * wave(2 * t)), (3 * wave(t, 0.1), 1.5 * wave(2 * t), 0), feet, pan=3 * wave(t), tilt=-13 + 2 * wave(2 * t, 0.3)); r.solve()
    def attack(t, i):
        hot = key(t, (0, 0.05), (0.12, 0.2), (0.40, 0.75), (0.45, 1.0), (0.80, 1.0), (1, 0.1))
        stand((key(t, (0, 0), (0.35, -0.10), (0.45, 0.06), (1, 0)), 0, key(t, (0, 0), (0.35, 0.10), (0.45, -0.12), (0.8, -0.10), (1, 0))), (0, key(t, (0, 0), (0.35, -5), (0.45, 5), (1, 0)), 0),
              pan=key(t, (0, 0), (0.40, 0), (0.45, -9), (0.80, 9), (1, 0)), tilt=key(t, (0, -14), (0.32, -46), (0.38, -46), (0.45, 6), (0.80, 8), (1, -14)), focus=key(t, (0, 0), (0.38, 11), (0.80, 11), (1, 0)), hot=hot); r.solve()
    def leg(t, i):
        up = key(t, (0, 0), (0.2, 0.55), (0.36, 0.85), (0.45, 0.0, "in"), (1, 0)); on = key(t, (0, 0), (0.36, 0.20), (0.45, 0.26), (0.7, 0.24), (1, 0))
        stand((key(t, (0, 0), (0.36, -0.16), (0.45, 0.12), (1, 0)), key(t, (0, 0), (0.36, 0.05), (1, 0)), key(t, (0, 0), (0.36, 0.10), (0.45, -0.16, "in"), (0.7, -0.10), (1, 0))), (key(t, (0, 0), (0.36, 5), (0.45, -5), (1, 0)), key(t, (0, 0), (0.36, -9), (0.45, 8), (1, 0)), 0), {"fr": (on, 0, up)}, tilt=key(t, (0, -14), (0.36, -24), (0.45, 2), (1, -14)), light=1 if i % 2 else 0.4); r.solve()
    def hit(t, i): stand((-0.08, 0.02, -0.05), (4, -8, 0), pan=-12, tilt=-24, focus=-6, light=0.3); r.solve()
    def die(t, i):
        lean = key(t, (0, 0), (0.2, -5), (0.6, 38, "in"), (0.7, 34), (1, 37)); z = key(t, (0, 0), (0.2, 0.03), (0.6, -0.92, "in"), (1, -0.92)); s = key(t, (0, 0), (0.6, 0.34), (1, 0.36))
        stand((key(t, (0, 0), (0.6, 0.16)), key(t, (0, 0), (0.6, 0.06)), z), (key(t, (0, 0), (0.6, 7)), lean, key(t, (0, 0), (1, -8))), {n: (s * q[0] * (0.5 if n == "fr" else 1), s * q[1], 0) for n, q in side.items()}, pan=key(t, (0, 0), (0.7, 16)), tilt=key(t, (0, -14), (0.2, -30), (0.6, 30), (1, 27)), focus=key(t, (0, 0), (0.2, 14), (0.6, -5)), hot=(0.9, 0.5, 0.2, 0, 0, 0)[min(i, 5)], light=(1, 0.2, 0.6, 0.1, 0, 0)[min(i, 5)])
        if t > 0.4:
            for k, n in enumerate(("f22", "f12", "f00")):
                i_, j_ = facets[n]; u = (t - 0.4) * 1.3; q = toss(u, (1.0 + 0.5 * k, i_ * 0.7, 0.5), 0.0, 1.0); f = min(1, u * 1.9)
                r.put(n, (0.75 + q[0] * 0.8 + 0.1 * k, i_ * 0.83 + q[1] + 0.12 * k, max(0.03, 1.03 + q[2] - (1 - f) * 0.2)), (4 * k, (-90 if k != 1 else 90) * f, 35 * k * f))
        r.solve()
    return r, [("idle", 3, 3, True, idle), ("walk", 6, 7, True, walk), ("b:attack", 7, 9, False, attack), ("b:leg", (0.2, 0.36, 0.45, 0.7), 9, False, leg), ("hit", 1, 8, False, hit), ("b:die", 5, 9, False, die)], {"keys": {"walk": {"metres": 1.0}}}


# ---------------------------------------------------------------- compactor

def compactor():
    r = walker.Rig("compactor"); m = metals(rust=0.5, grime=0.65, soot=0.45, mud=0.35)
    green = paint("green", rgb("#3e4b38")); area(green, (-1.4, 0.2, 0.86), (-1.0, 9, 1.72), rgb("#7c786a"), 0.02); outline(green, (-0.85, -9, 0.95), (-0.15, 9, 1.60)); seams(green, x=(-1.0, 0.15)); burnt_near(green, (0.45, -0.7, 1.75), 0.75); burnt_near(green, (-1.0, -0.42, 2.1), 0.42)
    kit.weather(green, rust=0.43, streaks=0.8, wear=1.0, grime=0.6, soot=0.45, mud=0.35, fade=0.9); jaw = paint("jaw", rgb("#41453a")); kit.weather(jaw, rust=0.50, streaks=0.8, wear=1.0, grime=0.65, soot=0.5, mud=0.3); bars = hazard("bars", rgb("#8a6a2c"), rgb("#2a2927"), 0.05, (1, 0, 1)); kit.weather(bars, wear=0.9, rust=0.5, grime=0.6)
    warn = hazard("warn", rgb("#93722f"), rgb("#2a2927"), 0.09); kit.weather(warn, wear=0.8, rust=0.5, grime=0.5, soot=0.3)
    link = paint("link", rgb("#4a4744")); kit.weather(link, space="rest", rust=0.5, mud=0.7, wear=0.6); worn = paint("worn", rgb("#77736c")); kit.weather(worn, rust=0.4, grime=0.5, wear=0.6)
    ink = paint("ink", rgb("#b7b19f")); kit.weather(ink, grime=0.6, rust=0.3); eye, pin, ember = lamp("eye", "#ffb040"), lamp("pin", "#ff9020"), lamp("ember", "#ff5a14", "#2a1712")
    trash = [paint(f"t{k}", rgb(c)) for k, c in enumerate(("#4c4138", "#3d474f", "#5e5b53", "#54302a", "#665b41"))]; [kit.weather(t, rust=0.4, soot=0.5) for t in trash]
    r.node("hull", (0, 0, 0.6)); r.node("ram", (0.2, 0, 1.2), "hull"); r.node("jl", (0.56, 0.76, 1.1), "hull"); r.node("jr", (0.56, -0.76, 1.1), "hull"); r.node("flap", (-1.0, -0.42, 2.44), "hull"); r.node("bale", (-1.52, 0, 0.74), "hull")
    wheels = [(-1.12, 0.38, 0.27), (-0.62, 0.225, 0.16), (-0.10, 0.225, 0.16), (0.42, 0.225, 0.16), (0.86, 0.38, 0.27)]
    for side, y in (("l", 0.84), ("r", -0.84)):
        _, step = r.track(side, "root", wheels, y, 0.40, [link, worn]); q = 1 if y > 0 else -1
        for k, (x, z, R) in enumerate(wheels):
            n = r.node(f"w{side}{k}", (x, y, z)); r.add(n, cyl(R - 0.01, 0.30, (x, y - 0.15 * 1, z), (-90, 0, 0), mat=m["dark"]), cyl(R * 0.62, 0.33, (x, y - 0.165, z), (-90, 0, 0), mat=worn), cyl(R * 0.28, 0.37, (x, y - 0.185, z), (-90, 0, 0), mat=m["dark"]),
                  *[cyl(0.022, 0.35, (x + R * 0.45 * math.cos(a), y - 0.175, z + R * 0.45 * math.sin(a)), (-90, 0, 0), seg=6, mat=m["bolt"]) for a in [TAU * j / 6 for j in range(6)]])
        r.add("root", box((1.7, 0.10, 0.16), (-0.12, y - q * 0.10, 0.30), mat=m["dark"]))
        r.add("hull", *([box((2.05, 0.44, 0.045), (-0.14, y, 0.74), bevel=0.015, mat=green)] if q > 0 else [box((1.35, 0.44, 0.045), (0.21, y, 0.74), bevel=0.015, mat=green), box((0.76, 0.44, 0.035), (-0.80, y, 0.79), (5, 11, 0), bevel=0.012, mat=jaw)]), box((0.22, 0.44, 0.045), (0.97, y, 0.68), (0, 28, 0), mat=warn), box((0.42, 0.10, 0.16), (-0.95, y + q * 0.05, 0.785), bevel=0.02, mat=m["dark"]))
    hull = loft([(-1.33, 1.26, 0.60, 1.80, 0.05), (-1.27, 1.32, 0.58, 1.95, 0.06), (-0.3, 1.34, 0.58, 2.12, 0.07), (0.50, 1.33, 0.58, 2.05, 0.06), (0.60, 1.28, 0.60, 1.95, 0.05)], green)
    walker.cut(hull, box((0.95, 0.86, 0.9), (0.62, 0, 0.86), bevel=0.02, mat=m["black"])); walker.cut(hull, box((0.80, 0.84, 0.7), (-0.62, 0, 1.72), bevel=0.03, mat=m["black"]))
    r.add("hull", hull, box((2.2, 1.18, 0.34), (-0.15, 0, 0.28), bevel=0.03, mat=m["dark"]), *[beam((x, y, 0.70), (x, y * 0.985, 1.86), 0.06, 0.07, m["dark"]) for x in (-0.98, -0.02) for y in (-0.68, 0.68)],
          box((0.10, 1.26, 0.18), (0.60, 0, 1.80), bevel=0.02, mat=warn), box((0.10, 1.26, 0.14), (0.60, 0, 0.66), bevel=0.02, mat=warn), *[box((0.10, 0.17, 1.0), (0.60, y, 0.80), bevel=0.02, mat=m["dark"]) for y in (-0.53, 0.53)],
          kit.debris(46, 0.52, trash, (0.05, 0.16), 0.6, 3, (-0.62, 0, 1.92)), box((0.80, 0.84, 0.2), (-0.62, 0, 1.73), mat=m["black"]), rod((-1.0, -0.42, 1.7), (-1.0, -0.42, 2.44), 0.065, m["dark"]), rod((-1.0, -0.42, 1.95), (-1.0, -0.42, 2.25), 0.09, m["steel"]),
          rod((-0.98, 0.46, 1.8), (-0.98, 0.46, 2.18), 0.03, m["dark"]), cyl(0.08, 0.03, (-0.98, 0.46, 2.18), mat=m["dark"]), cyl(0.068, 0.11, (-0.98, 0.46, 2.21), r2=0.05, bevel=0.02, mat=pin),
          text("808", 0.31, (-0.50, -0.677, 1.28), (90, 0, 0), ink), text("808", 0.31, (-0.50, 0.677, 1.28), (90, 0, 180), ink), *[box((0.62, 0.012, 0.075), (-0.50, y, 1.00), bevel=0, mat=bars) for y in (-0.674, 0.674)],
          box((0.10, 0.34, 0.16), (0.46, 0, 2.02), mat=m["dark"]), loft([(0.42, 0.54, 2.12, 2.38, 0.05), (0.66, 0.58, 2.09, 2.37, 0.06), (0.71, 0.50, 2.13, 2.33, 0.05)], m["dark"]), cyl(0.082, 0.022, (0.700, 0.15, 2.235), (0, 90, 0), mat=m["steel"]), cyl(0.068, 0.012, (0.714, 0.15, 2.235), (0, 90, 0), bevel=0, mat=m["black"]),
          *[prism([(0.0, -0.020), (0.034, -0.004), (0.004, 0.022)], 0.006, (0.722, 0.15 + 0.060 * math.cos(q), 2.235 + 0.060 * math.sin(q)), (180 + math.degrees(q), -90, 0), 0, m["rod"]) for q in (0.5, 1.5, 3.3, 4.9)],
          box((0.03, 0.30, 0.115), (0.705, -0.125, 2.095), (3, 0, 0), 0.01, m["black"]), box((0.02, 0.135, 0.058), (0.722, -0.190, 2.124), (3, 0, 0), 0.003, eye), box((0.02, 0.095, 0.050), (0.722, -0.062, 2.136), (-3, 0, 0), 0.003, eye),
          *[box((0.03, 0.025, 0.26), (0.745, y, 2.10), mat=m["steel"]) for y in (-0.26, 0, 0.26)], box((0.03, 0.54, 0.025), (0.745, 0, 2.10), mat=m["steel"]), box((0.34, 0.62, 0.025), (0.60, 0, 2.38), (0, 6, 0), mat=green),
          *[pipe([(0.3, y * 0.4, 2.02), (0.0, y * 0.5, 2.2), (-0.25, y * 0.62, 2.08), (-0.28, y * 0.70, 1.6)], 0.022, m["rubber"]) for y in (-1, 1)])
    r.add("hull", *[kit.debris(16, 0.34, [ember], (0.03, 0.07), 0.5, 8, (0.45, 0, 0.90))]); r.add("hull", kit.debris(26, 0.38, trash, (0.04, 0.12), 0.6, 5, (0.45, 0, 0.90)))
    r.add("ram", box((0.07, 0.82, 0.80), (0.24, 0, 0.90), bevel=0.02, mat=m["steel"]), *[box((0.05, 0.78, 0.07), (0.28, 0, z), mat=worn) for z in (1.0, 1.24, 1.48)], rod((-0.4, 0, 1.3), (0.22, 0, 1.3), 0.12, m["rod"]))
    r.add("flap", cyl(0.075, 0.015, (-1.0, -0.42, 2.445), mat=m["dark"]))
    r.add("bale", box((0.46, 0.84, 0.52), (-1.60, 0, 0.80), bevel=0.05, mat=trash[0]), kit.debris(60, 0.36, trash, (0.05, 0.11), 0.7, 11, (-1.62, 0, 1.24)), *[box((0.10, 0.12 + 0.05 * (k % 3), 0.12), (-1.82 + 0.02 * (k % 2), -0.32 + 0.16 * (k % 5), 0.84 + 0.15 * (k // 5)), (k * 31, 10, k * 47), mat=trash[k % 5]) for k in range(15)],
          *[box((0.50, 0.02, 0.56), (-1.60, y, 0.785), bevel=0, mat=m["steel"]) for y in (-0.2, 0.2)]); r.add("hull", box((0.62, 0.98, 0.05), (-1.60, 0, 0.72), mat=m["dark"]), *[box((0.60, 0.04, 0.22), (-1.60, y, 0.74), mat=green) for y in (-0.49, 0.49)])
    for n, q in (("jl", 1), ("jr", -1)):
        y = q * 0.76
        r.add(n, kit.debris(22, 0.26, trash, (0.04, 0.13), 0.7, 21 + q, (1.22, y - q * 0.10, 0.86)), box((1.06, 0.10, 0.94), (1.12, y, 0.58), bevel=0.025, mat=jaw), box((0.17, 0.12, 0.96), (1.58, y, 0.57), bevel=0.02, mat=warn), *[box((1.0, 0.13, 0.09), (1.10, y + q * 0.05, z), bevel=0.02, mat=m["dark"]) for z in (0.60, 1.00, 1.40)],
              rod((0.56, y, 0.50), (0.56, y, 1.66), 0.085, m["dark"]), *[beam((1.62, y, z), (1.74, y - q * 0.26, z), 0.12, 0.10, m["steel"], w2=0.05, h2=0.04, over=0.02) for z in (0.68, 0.92, 1.18, 1.42)], *[beam((x, y - q * 0.03, z), (x, y - q * 0.15, z), 0.10, 0.09, m["steel"], w2=0.02, h2=0.02) for x in (0.95, 1.25) for z in (0.75, 1.05, 1.35)],
              beam((0.98, y + q * 0.02, 1.2), (0.98, y + q * 0.16, 1.2), 0.12, 0.16, m["dark"]))
        r.piston("hull", (-0.30, q * 0.80, 1.72), n, (1.02, q * 0.90, 1.22), 0.058, m["dark"], m["rod"]); r.hose("hull", (0.1, q * 0.66, 1.75), n, (0.75, q * 0.84, 1.50), 0.02, m["rubber"], slack=1.3, out_a=(0, q * 0.12, 0.05), out_b=(0, q * 0.12, 0.1))
    burnt = [green, jaw, m["dark"], m["steel"], warn]; walker.scorched(burnt)

    def stand(body=(0, 0, 0), rot=(0, 0, 0), open=10.0, ram=0.0, go=0.0, light=1.0, heat=0.6, puff=0.0, lean=(0, 0)):
        r.clear(); r.set("hull", body, rot); r.set("jl", rot=(0, lean[0], open)); r.set("jr", rot=(0, lean[1], -open)); r.set("ram", (ram, 0, 0)); r.set("flap", rot=(0, -50 * puff, 0))
        for q in "lr":
            r.roll(q, go * step)
            for k, (x, z, R) in enumerate(wheels): r.set(f"w{q}{k}", rot=(0, math.degrees(go * step / (R + 0.03)), 0))
        glow(eye, light); glow(pin, light); glow(ember, heat); walker.char(burnt, 0)
    def idle(t, i): stand((0, 0, 0.008 * wave(t)), (0, 0.4 * wave(t, 0.2), 0), 10 + 4 * wave(t), 0.03 * wave(t), light=(1, 0.75, 0.55)[i], heat=0.55 + 0.2 * wave(t), puff=0.3 + 0.3 * wave(t)); r.solve()
    def walk(t, i): stand((0, 0, 0.012 * wave(2 * t)), (0.7 * wave(t), 0.7 * wave(t, 0.25), 0), 12 + 3 * wave(t), go=2 * t, puff=0.5 + 0.4 * wave(2 * t)); r.solve()
    def attack(t, i):
        stand((key(t, (0, 0), (0.34, -0.22), (0.45, 0.30, "in"), (0.8, 0.26), (1, 0)), 0, 0), (0.0, key(t, (0, 0), (0.34, -5), (0.45, 4), (0.8, 2), (1, 0)), 1.5 * (i % 2) if 0.5 < t < 0.9 else 0), key(t, (0, 10), (0.30, 50), (0.36, 52), (0.45, -27, "in"), (0.8, -33), (1, 10)),
              ram=key(t, (0, 0), (0.30, -0.1), (0.5, 0.1), (0.8, 0.34), (1, 0)), light=1 if t > 0.3 or i % 2 else 0.25, heat=key(t, (0, 0.6), (0.45, 1), (0.8, 1), (1, 0.6)), puff=1 if t < 0.5 else 0.2); r.solve()
    def bale(t, i):
        stand((key(t, (0, 0), (0.36, -0.20), (0.45, 0.16, "in"), (1, 0)), 0, 0), (0, key(t, (0, 0), (0.36, -7), (0.45, 5, "in"), (0.6, 3), (1, 0)), 0), key(t, (0, 10), (0.36, -8), (0.45, 16), (1, 10)), light=1 if i % 2 else 0.3, heat=1, puff=1)
        if t < 0.42: r.set("bale", (0, 0, 0.10 * (i % 2)), (0, key(t, (0, 0), (0.36, 10)), 0))
        elif t < 0.5: r.put("bale", (0.10, 0, 3.0), (0, 115, 12))
        else: r.set("bale", size=0.001)
        r.solve()
    def hit(t, i): stand((-0.07, 0.02, 0.02), (3, -4, 2), 22, light=0.2, heat=1); r.solve()
    def die(t, i):
        stand((key(t, (0, 0), (0.5, 0.05)), 0, key(t, (0, 0), (0.25, 0.07), (0.6, -0.14, "in"), (1, -0.14))), (key(t, (0, 0), (0.25, -4), (0.6, 7), (1, 6)), key(t, (0, 0), (0.25, -7), (0.6, 8), (1, 7)), 0), key(t, (0, 10), (0.3, 40), (1, 46)), light=(1, 0.2, 0.7, 0, 0)[i], heat=(1, 1, 0.9, 0.7, 0.45)[i], ram=0.2 * t, lean=(key(t, (0, 0), (0.3, 0), (0.75, 20, "in")), key(t, (0, 0), (0.75, 6))))
        walker.char(burnt, key(t, (0, 0), (0.2, 0.12), (0.7, 0.42), (1, 0.45))); f = key(t, (0, 0), (0.3, 0), (0.75, 1)); r.put("bale", (-1.52 - 0.62 * f, 0.20 * f, 0.74 - 0.35 * f), (0, -80 * f, 18 * f)); r.solve()
    return r, [("idle", 3, 4, True, idle), ("walk", 4, 10, True, walk), ("b:attack", 7, 9, False, attack), ("b:bale", (0.2, 0.36, 0.45, 0.62), 9, False, bale), ("hit", 1, 8, False, hit), ("b:die", 5, 8, False, die)], {"keys": {"walk": {"metres": round(2 * step, 3)}}}


# ---------------------------------------------------------------- lamprey

def along(points, places):
    """Points and headings on a smooth curve through `points`, at distances from its first end."""
    P = [Vector(p) for p in points]; P = [P[0] * 2 - P[1], *P, P[-1] * 2 - P[-2]]; line = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for k in range(16): t = k / 16; line.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    line.append(P[-2]); far = [0.0]
    for a, b in zip(line, line[1:]): far.append(far[-1] + (b - a).length)
    out = []
    for s in places:
        k = next((k for k in range(1, len(far)) if far[k] >= s), len(far) - 1); f = (s - far[k - 1]) / max(1e-6, far[k] - far[k - 1]); out.append((line[k - 1].lerp(line[k], f), (line[k - 1] - line[k]).normalized()))
    return out


def lamprey():
    r = walker.Rig("lamprey"); m = metals(rust=0.4, grime=0.6, moss=0.3); N, GAP = 11, 0.235; X = (0, 90, 0); LAMP = (0.0, 0.022, 0.284); COLD = rgb("#8fc4ee"); SIDE = (0, 0.78, -0.62); WET = rgb("#7d8c92")
    enamel = paint("enamel", rgb("#1f272a")); kit.weather(enamel, rust=0.30, wear=0.7, grime=0.8, streaks=0.5, moss=0.22, mud=0.5); sheen(enamel, WET, 0.5)
    raw = paint("raw", rgb("#2a201b")); kit.weather(raw, rust=0.32, wear=0.4, grime=0.8, mud=0.4); sheen(raw, WET, 0.4); skin = paint("skin", rgb("#121416")); kit.weather(skin, grime=0.5, mud=0.35, moss=0.15); sheen(skin, WET)
    cable = paint("cable", rgb("#33231c")); kit.weather(cable, grime=0.7, mud=0.3); clamp = paint("clamp", rgb("#45423d")); kit.weather(clamp, rust=0.35, grime=0.7, wear=0.4); patch = paint("patch", rgb("#3d3b34")); kit.weather(patch, grime=0.8, mud=0.4, wear=0.8)
    tooth = paint("tooth", rgb("#6a5f54")); kit.weather(tooth, rust=0.62, grime=0.6, wear=0.7); gum = paint("gum", rgb("#17100f")); kit.weather(gum, grime=0.4); lit_from(tooth, LAMP, 1.3, COLD, side=SIDE, gain=2.1, wrap=1.4); lit_from(gum, LAMP, 0.62, COLD, 0.10, SIDE, 0.55, 0.2)
    maw = lamp("maw", "#bfe2ff", "#20282c")
    def hoop(profile, x, mat, seg=28): return lathe(profile, (x, 0, 0.3), X, seg=seg, mat=mat)
    def maul(o):
        """Knocks a ring out of round. The same everywhere, so that shell and throat stay together."""
        for v in o.data.vertices:
            x, y, z = v.co; a = math.atan2(z - 0.3, y); f = 1 + 0.055 * math.sin(2 * a + 0.6) + 0.035 * math.sin(5 * a + 2.0); v.co = (x + (0.022 * math.sin(3 * a + 1.0) if x > 0.30 else 0), y * f, 0.3 + (z - 0.3) * f)
        return o
    size = lambda k: 0.225 * (1 - 0.052 * max(0, k - 2))
    wide, tall = (1.0, 0.50, 1.30, 0.42, 0.62, 1.40, 0.48, 1.10, 0.40, 0.85, 1.0), (1.0, 0.92, 1.03, 0.90, 1.02, 1.0, 0.91, 1.04, 0.93, 1.0, 1.0)
    for k in range(N):
        x = -k * GAP; R = size(k) * tall[k]; W = wide[k]; n = r.node(f"s{k}", (x, 0, 0.3)); coat = raw if k in (4, 7) else skin if W < 0.6 else enamel
        ribs = [(R * (0.90 if j % 2 else 0.74), 0.055 + 0.018 * j) for j in range(11)]
        r.add(n, hoop([(R * 0.72, -0.085 * W), (R * 0.97, -0.072 * W), (R, -0.055 * W), (R, 0.055 * W), (R * 0.97, 0.072 * W), (R * 0.72, 0.085 * W)], x, coat), *([hoop([(R * 0.5, 0.05), *ribs, (R * 0.5, 0.24)], x, skin)] if k else []),
              *[beam((x - 0.06, R * 1.05 * math.cos(a), 0.3 + R * 1.05 * math.sin(a)), (x + 0.07, R * 1.05 * math.cos(a), 0.3 + R * 1.05 * math.sin(a)), 0.07, 0.075, m["black"], up=(0, math.cos(a), math.sin(a))) for a in [math.radians(d) for d in (-35, 215, 90)] if W > 0.8 and not (k % 2 and a > 1.5 and a < 1.6)])
        at = lambda d, out: (R * out * math.cos(math.radians(d)), 0.3 + R * out * math.sin(math.radians(d)))
        if k in (1, 2, 4, 6, 9):
            d = (0, 62, 118, 0, 48, 0, 140, 0, 0, 75)[k]; r.add(n, hoop([(R * 0.88, 0.125), (R * 0.955, 0.127), (R * 0.955, 0.151), (R * 0.88, 0.153)], x, clamp), box((0.045, 0.075, 0.040), (x + 0.139, *at(d, 0.93)), (d - 90, 0, 0), 0.006, clamp), cyl(0.013, 0.05, (x + 0.139, *at(d + 13, 1.02)), (d, 0, 0), seg=8, mat=m["bolt"]))
        if k in (2, 5, 7): d = {2: 52, 5: 126, 7: 66}[k]; r.add(n, box((0.15, 0.13, 0.014), (x + 0.01, *at(d, 0.985)), (d - 90, 0, 12), 0.004, patch), *[cyl(0.010, 0.012, (x + 0.01 + u, *at(d + q, 1.035)), (d - 90, 0, 0), seg=8, mat=m["bolt"]) for u in (-0.05, 0.055) for q in (-11, 11)])
    rim = lambda k, d, out=1.10: (-k * GAP, size(k) * out * math.cos(math.radians(d)), 0.3 + size(k) * out * math.sin(math.radians(d)))
    for a, b, d, e, mat in ((0, 3, 28, 44, cable), (3, 6, 44, 20, cable), (6, 9, 20, 36, m["black"]), (1, 5, 148, 164, m["black"]), (5, 8, 164, 140, cable), (2, 4, 72, 100, m["black"])):
        r.hose(f"s{a}", rim(a, d), f"s{b}", rim(b, e), 0.017, mat, slack=1.14); [r.add(f"s{k}", ball(0.032, rim(k, q, 1.04), mat=m["dark"])) for k, q in ((a, d), (b, e))]
    r.node("tail", (-(N - 1) * GAP, 0, 0.3), f"s{N - 1}"); e = -(N - 1) * GAP; r.add("tail", hoop([(0.02, -0.26), (0.05, -0.24), (0.10, -0.10), (0.11, 0.0)], e, m["dark"]), pipe([(e - 0.24, 0, 0.3), (e - 0.36, 0.04, 0.27), (e - 0.46, 0.0, 0.22), (e - 0.58, -0.06, 0.19)], 0.018, m["rubber"]))
    r.node("head", (0.0, 0, 0.3), "s0"); rnd = random.Random(23)
    r.add("head", maul(hoop([(0.17, 0.09), (0.25, 0.11), (0.27, 0.15), (0.265, 0.27), (0.295, 0.33), (0.312, 0.385), (0.300, 0.415), (0.268, 0.418), (0.246, 0.34), (0.240, 0.12)], 0, enamel, 40)),
          maul(hoop([(0.270, 0.414), (0.240, 0.345), (0.218, 0.318), (0.230, 0.285), (0.194, 0.250), (0.204, 0.212), (0.160, 0.172), (0.170, 0.138), (0.116, 0.095), (0.120, 0.055), (0.066, 0.015), (0.0, -0.03)], 0, gum, 40)),
          cyl(0.056, 0.012, (0.000, *LAMP[1:]), X, seg=20, mat=m["black"]), box((0.014, 0.026, 0.078), (0.008, *LAMP[1:]), (0, 0, 0), 0.006, maw), beam((0.02, -0.12, 0.30), (0.05, -0.06, 0.20), 0.018, 0.012, m["black"]), beam((0.02, 0.10, 0.37), (0.06, 0.02, 0.385), 0.022, 0.012, m["black"]),
          *[beam((0.12, 0.27 * math.cos(a), 0.3 + 0.27 * math.sin(a)), (0.25, 0.29 * math.cos(a), 0.3 + 0.29 * math.sin(a)), 0.09, 0.05, m["dark"], up=(0, math.cos(a), math.sin(a))) for a in [TAU * j / 3 + math.pi / 2 for j in range(3)]])
    r.node("jaw", (0.0, 0, 0.3), "head"); r.node("drill", (0.0, 0, 0.3), "head")
    def row(count, gone, x, R, long, w):
        """Teeth of scrap, no two alike: bent, twisted, broken off or missing."""
        made = []
        for j in range(count):
            a = TAU * (j + rnd.uniform(-0.28, 0.28)) / count; L = rnd.uniform(*long) * (0.35 if rnd.random() < 0.16 else 1); bend = rnd.uniform(0.0, 0.42) * R; b = a + rnd.uniform(-0.22, 0.22); wide = w * rnd.uniform(0.75, 1.5)
            if j not in gone: made.append(beam((x + rnd.uniform(-0.02, 0.02), R * math.cos(a), 0.3 + R * math.sin(a)), (x + L, (R - bend) * math.cos(b), 0.3 + (R - bend) * math.sin(b)), wide, wide * 0.55, tooth, w2=0.007, h2=0.006, up=(0, math.cos(a), math.sin(a))))
        return made
    r.add("jaw", *row(17, (3, 4, 9, 14), 0.375, 0.272, (0.09, 0.19), 0.042)); r.add("drill", *row(11, (2, 7, 8), 0.255, 0.200, (0.07, 0.14), 0.036), *row(8, (1, 5), 0.130, 0.140, (0.05, 0.10), 0.030))
    burnt = [enamel, raw]; walker.scorched(burnt)

    def lie(points, spin=0.0, light=1.0, roll=0.0, bite=0.0, burn=0.0):
        """The head is the first point."""
        r.clear(); [glow(q, light) for q in (maw, gum, tooth)]; walker.char(burnt, burn)
        for k, (p, d) in enumerate(along(points, [0.12 + GAP * k for k in range(N)])):
            y = Vector((0, 0, 1)).cross(d).normalized(); M = kit.Matrix((d, y, d.cross(y))).transposed(); r.put(f"s{k}", (p.x, p.y, max(size(k) * 1.02, p.z)), M @ walker.about((1, 0, 0), roll))
        r.set("drill", rot=(spin, 0, 0)); r.set("jaw", (bite * -0.04, 0, 0), (-spin * 0.5, 0, 0)); r.solve()
    F = 0.24
    def coil(t, head, neck, wide=0.30, slip=0.0):
        """A raised front and a tail that lies in curves."""
        tail = [(-0.42 - 0.40 * j, wide * math.sin(1.1 + j * 1.25 + slip), F) for j in range(6)]; return [head, neck, (-0.05, 0.02, F + 0.03), *tail]
    def idle(t, i): lie(coil(t, (0.95 + 0.03 * wave(t), 0.10 * wave(t), 0.86 + 0.04 * wave(t, 0.3)), (0.48, 0.03 * wave(t), 0.60), 0.30 + 0.03 * wave(t)), 30 * i, 0.8 + 0.2 * wave(t)); 
    def walk(t, i): lie([(1.15 - 0.30 * j, (0.10 + 0.05 * min(j, 3)) * math.sin(TAU * (0.21 * j - t)), F + (0.34, 0.20, 0.05)[j] if j < 3 else F + 0.02 * max(0, math.sin(TAU * (0.21 * j - t)))) for j in range(12)], 25 * i, 0.85)
    def attack(t, i):
        head = key(t, (0, (0.95, 0, 0.86)), (0.25, (0.42, 0.02, 1.38)), (0.36, (0.30, 0.02, 1.46)), (0.45, (1.72, 0, 0.46), "in"), (0.62, (1.66, 0, 0.44)), (1, (0.95, 0, 0.86))); neck = key(t, (0, (0.48, 0, 0.60)), (0.25, (0.22, 0, 0.92)), (0.36, (0.10, 0, 0.98)), (0.45, (0.98, 0, 0.56), "in"), (0.62, (0.95, 0, 0.52)), (1, (0.48, 0, 0.60)))
        nose = Vector(head) + Vector(key(t, (0, (0.16, 0, 0.03)), (0.25, (0.24, 0, 0.02)), (0.36, (0.25, 0, -0.02)), (0.45, (0.25, 0, -0.10)), (1, (0.16, 0, 0.03)))); lie([tuple(nose), head, neck, (0.0, 0.02, F + key(t, (0, 0.03), (0.36, 0.30), (0.5, 0.05))), *coil(t, 0, 0, key(t, (0, 0.30), (0.36, 0.40), (0.45, 0.14), (1, 0.30)))[3:]], 70 * i, 1 if t > 0.3 or i % 2 else 0.3, bite=key(t, (0, 0), (0.36, 1), (0.45, -1), (0.6, -1), (1, 0)))
    def hit(t, i): lie(coil(t, (0.72, key(t, (0, 0.30), (1, 0.08)), key(t, (0, 1.08), (1, 0.92))), (0.34, key(t, (0, 0.16), (1, 0.03)), 0.68), 0.36), 0, (0.2, 1)[min(i, 1)], roll=14)
    def special(t, i): lie([(1.55, 0.05 * wave(t), 0.40), (1.30, 0.04 * wave(t, 0.2), 0.52 + 0.03 * wave(2 * t)), (0.72, 0.05 * wave(t, 0.5), 0.62), *coil(t, 0, 0, 0.20 + 0.10 * wave(t), 0.5 * wave(t, 0.25))[2:]], 24 * i, 1.0, bite=-0.6)
    def die(t, i):
        head = key(t, (0, (0.95, 0, 0.86)), (0.22, (0.55, -0.12, 1.42)), (0.5, (1.05, 0.28, 0.40), "in"), (0.62, (1.05, 0.30, 0.44)), (0.75, (1.05, 0.34, 0.27)), (1, (1.05, 0.34, 0.27))); neck = key(t, (0, (0.48, 0, 0.60)), (0.22, (0.28, -0.05, 0.95)), (0.5, (0.70, 0.02, 0.36), "in"), (1, (0.66, 0.04, F)))
        nose = Vector(head) + Vector(key(t, (0, (0.16, 0, 0.03)), (0.22, (0.05, 0, 0.24)), (0.5, (0.10, 0.22, -0.06)), (1, (0.06, 0.24, 0.0)))); lie([tuple(nose), head, neck, *coil(t, 0, 0, key(t, (0, 0.30), (0.4, 0.44), (1, 0.38)), key(t, (0, 0), (1, 0.7)))[2:]], 50 * i * (1 - t), (1, 0.3, 1, 0.2, 0.5, 0.1, 0.0)[min(i, 6)], roll=key(t, (0, 0), (0.4, 20), (0.8, 75)), burn=key(t, (0, 0), (0.3, 0.2), (1, 0.40)))
    return r, [("idle", 6, 7, True, idle), ("walk", 8, 12, True, walk), ("b:attack", 9, 12, False, attack), ("hit", 2, 10, False, hit), ("b:die", 7, 10, False, die), ("special", 5, 12, True, special)], {"keys": {"walk": {"metres": 0.7}}}


# ---------------------------------------------------------------- van

def van():
    r = walker.Rig("van"); m = metals(rust=0.45, grime=0.6, mud=0.5); S = (-9, 9)
    shell = paint("shell", rgb("#a5a294")); ochre = rgb("#96602a")
    def coat(mat):
        band(mat, "z", 0.98, 1.10, ochre); return mat
    coat(shell); outline(shell, (1.30, -9, 0.62), (2.14, 9, 2.20), 0.016, 0.3, 0.12)
    outline(shell, (-3.2, -0.86, 0.62), (-2.6, 0.0, 2.22), 0.02, 0.3, 0.05); outline(shell, (-3.2, 0.0, 0.62), (-2.6, 0.86, 2.22), 0.02, 0.3, 0.05); seams(shell, x=(-1.20, 0.90))
    kit.weather(shell, rust=0.27, streaks=0.5, grime=0.62, wear=0.65, mud=0.75, dust=0.25); panes(shell, ((1.70, -0.88, 1.52), (2.66, 0.88, 2.36), 0.10), ((1.42, -9, 1.50), (2.02, 9, 2.08), 0.12), ((-3, -0.30, 1.62), (-2.6, 0.30, 2.02), 0.06))
    door = coat(paint("door", rgb("#a5a294"))); outline(door, (-1.2, -9, 1.35), (0.6, 9, 1.95), 0.02, 0.45, 0.08); kit.weather(door, rust=0.33, streaks=0.5, grime=0.6, wear=0.7, mud=0.6, seed=2)
    tyre = paint("tyre", rgb("#2f2e2d")); kit.weather(tyre, mud=0.9, dust=0.4); rim = paint("rim", rgb("#959284")); kit.weather(rim, rust=0.45, mud=0.3, grime=0.4); ink = paint("ink", rgb("#33302b")); kit.weather(ink, wear=0.6); amber = paint("amber", rgb("#b9772b")); kit.weather(amber, wear=0.6, grime=0.45)
    card = [paint(f"card{k}", rgb(c)) for k, c in enumerate(("#83643f", "#8f7450", "#6f5638", "#85857c"))]; [kit.weather(c, grime=0.4) for c in card]; tape = paint("tape", rgb("#a99468")); tarp = paint("tarp", rgb("#4d6069")); kit.weather(tarp, dust=0.6, grime=0.5); sun = paint("sun", rgb("#263450")); kit.weather(sun, dust=0.12, grime=0.4)
    eye, strip, sign, tail, inside = lamp("eye", "#ffc066"), lamp("strip", "#ff9a28"), lamp("sign", "#ffa030"), lamp("tail", "#ff5a18"), lamp("inside", "#ffc470", "#5b5348")
    r.node("body", (0, 0, 0.50)); R = 0.42; AX = ((1.86, "f"), (-1.80, "b"))

    hull = loft([(-2.86, 1.88, 0.52, 2.28, 0.14), (-2.78, 2.02, 0.45, 2.42, 0.20), (-1.2, 2.08, 0.44, 2.50, 0.22), (1.2, 2.08, 0.44, 2.50, 0.22), (1.72, 2.06, 0.44, 2.42, 0.24), (2.12, 2.03, 0.44, 2.04, 0.26), (2.50, 1.95, 0.45, 1.56, 0.26), (2.76, 1.82, 0.46, 1.24, 0.24), (2.88, 1.56, 0.54, 1.04, 0.20)], shell)
    for x, _ in AX: walker.cut(hull, cyl(0.53, 4, (x, 2, 0.42), (90, 0, 0), seg=40, bevel=0, mat=m["black"]))
    walker.cut(hull, box((1.62, 4, 1.50), (-0.25, 0, 0.66), bevel=0.06, mat=m["black"])); r.add("body", hull)
    r.add("body", box((5.3, 1.30, 0.40), (-0.05, 0, 0.34), bevel=0.03, mat=m["dark"]), box((1.70, 1.96, 0.05), (-0.25, 0, 0.64), mat=m["dark"]), box((1.70, 0.05, 1.45), (-0.25, 0, 0.66), mat=m["black"]),
          *[box((1.60, 0.72, 0.03), (-0.25, s * 0.42, z), mat=m["steel"]) for s in (-1, 1) for z in (1.12, 1.62)], *[box((0.05, 0.05, 1.48), (x, s * 0.80, 0.66), mat=m["steel"]) for s in (-1, 1) for x in (-0.98, -0.25, 0.48)], *[box((1.3, 0.06, 0.03), (-0.25, s * 0.86, 2.10), mat=inside) for s in (-1, 1)], *[box((0.03, 0.05, 1.36), (x, s * 0.96, 0.72), mat=inside) for s in (-1, 1) for x in (-1.03, 0.53)])
    rnd = random.Random(9); r.add("body", *[box((w, 0.42, h), (x, s * 0.50, z + 0.03), (0, 0, rnd.uniform(-9, 9)), 0.01, card[rnd.randrange(4)]) for s in (-1, 1) for z in (0.66, 1.12, 1.62) for x in (-0.80, -0.44, -0.04, 0.28) for w, h in [(rnd.uniform(0.22, 0.34), rnd.uniform(0.18, 0.36))] if rnd.random() < 0.8])
    for x, _ in AX:
        for s in (-1, 1): r.add("body", grid_arch(x, s * 1.035, 0.42, 0.53, m["black"]))
    r.add("body", beam((2.90, -0.86, 0.50), (2.93, 0.62, 0.50), 0.18, 0.10, m["dark"], over=0.05), beam((2.93, 0.62, 0.50), (2.78, 1.00, 0.42), 0.18, 0.10, m["dark"]), box((0.05, 0.72, 0.20), (2.865, 0, 0.62), mat=m["black"]), *[box((0.03, 0.70, 0.022), (2.885, 0, z), mat=m["steel"]) for z in (0.65, 0.71, 0.77)],
          pipe([(2.18, -1.03, 1.18), (2.60, -0.96, 1.17), (2.80, -0.80, 1.13), (2.875, -0.45, 1.05), (2.885, 0, 1.03), (2.875, 0.45, 1.05), (2.80, 0.80, 1.13), (2.60, 0.96, 1.17), (2.18, 1.03, 1.18)], 0.030, strip),
          *[loft([(2.70, 0.40, 0.76, 0.98, 0.09, y), (2.865, 0.36, 0.77, 0.97, 0.09, y)], m["black"]) for y in (-0.62, 0.62)], *[loft([(2.80, 0.31, 0.80, 0.94, 0.06, y), (2.885, 0.29, 0.805, 0.935, 0.06, y)], eye) for y in (-0.62, 0.62)],
          box((0.16, 1.32, 0.30), (1.70, 0, 2.40), (0, -6, 0), 0.04, m["dark"]), text("9  NO ONE HOME", 0.165, (1.795, 0, 2.565), (84, 0, 90), sign), *[box((0.20, 0.10, 0.22), (2.12, s * 1.10, 1.72), (0, 0, s * 12), 0.03, m["dark"]) for s in (-1, 1)], *[rod((2.06, s * 1.0, 1.86), (2.12, s * 1.12, 1.88), 0.02, m["dark"]) for s in (-1, 1)],
          cyl(0.17, 0.05, (0.95, 0.0, 2.49), mat=m["dark"]), cyl(0.12, 0.13, (0.95, 0.0, 2.54), mat=m["black"]), cyl(0.125, 0.025, (0.95, 0.0, 2.59), mat=strip), cyl(0.12, 0.03, (0.95, 0, 2.67), r2=0.08, mat=m["dark"]))
    r.add("body", *[box((0.66, 1.30, 0.035), (x, 0.08, 2.50), bevel=0.008, mat=sun) for x in (-2.15, -1.44)], *[box((0.012, 1.30, 0.008), (x + q, 0.08, 2.536), mat=m["steel"]) for x in (-2.15, -1.44) for q in (-0.16, 0.0, 0.16)], box((1.46, 0.05, 0.06), (-1.8, 0.76, 2.49), mat=m["steel"]), box((1.46, 0.05, 0.06), (-1.8, -0.60, 2.49), mat=m["steel"]),
          box((0.75, 0.62, 0.24), (-0.45, 0.34, 2.49), bevel=0.05, mat=rim), *[cyl(0.21, 0.02, (-0.45, 0.34, 2.725), mat=m["black"])], *[box((0.40, 0.02, 0.015), (-0.45, 0.34 + q, 2.742), mat=m["steel"]) for q in (-0.12, -0.04, 0.04, 0.12)],
          box((0.52, 0.40, 0.30), (-0.42, -0.42, 2.49), (0, 0, 8), 0.012, card[0]), box((0.53, 0.06, 0.304), (-0.42, -0.42, 2.489), (0, 0, 8), 0.004, tape), rod((0.25, -0.72, 2.57), (0.25, 0.62, 2.57), 0.09, tarp), *[box((0.03, 0.03, 0.20), (0.25, y, 2.48), mat=m["rubber"]) for y in (-0.45, 0.35)],
          pipe([(1.35, 0.72, 2.45), (1.32, 0.74, 2.80), (1.20, 0.76, 3.02)], 0.012, m["rubber"]))
    r.add("body", *[box((0.035, 0.16, 0.50), (-2.865, y, 1.14), bevel=0.02, mat=tail) for y in (-0.87, 0.87)], *[box((0.12, 0.17, 0.10), (-2.70, y, 2.415), bevel=0.02, mat=m["dark"]) for y in (-0.72, 0, 0.72)], *[box((0.10, 0.13, 0.075), (-2.735, y, 2.450), bevel=0.02, mat=tail) for y in (-0.72, 0, 0.72)], beam((-2.90, -0.95, 0.52), (-2.90, 0.95, 0.52), 0.16, 0.10, m["dark"]), *[rod((-2.88, y, 1.2), (-2.88, y, 1.55), 0.018, m["steel"]) for y in (-0.10, 0.10)], text("9", 0.55, (-2.862, 0.60, 1.80), (90, 0, -90), ink), text("ROUTE", 0.12, (-2.862, -0.60, 1.84), (90, 0, -90), ink))
    for s in (-1, 1):
        t = (90, 0, 0) if s < 0 else (90, 0, 180); y = s * 1.043
        r.add("body", text("9", 0.95, (-1.98, y, 1.74), t, ink), text("ROUTE", 0.19, (-1.52, y, 1.34), t, ink), text("HW-V 0091", 0.12, (1.0, y, 0.82), t, ink), box((1.75, 0.03, 0.04), (-1.05, s * 1.045, 2.18), mat=m["dark"]), box((3.2, 0.03, 0.04), (-1.0, s * 1.045, 0.62), mat=m["dark"]),
              *[beam((-2.62 + 0.040 * k, y, 1.20), (-2.615 + 0.040 * k + 0.01 * (k % 3), y, 1.32), 0.012, 0.008, ink) for k in range(16) if k % 5 != 4], beam((2.30, s * 0.99, 0.80), (2.68, s * 0.90, 0.72), 0.16, 0.02, m["steel"]))
        n = r.node("dl" if s > 0 else "dr", (-0.25, s * 1.05, 1.4), "body")
        r.add(n, loft([(-1.09, 0.05, 0.66, 2.16, 0.02, s * 1.045), (0.59, 0.05, 0.66, 2.16, 0.02, s * 1.045)], door), box((0.05, 0.04, 0.26), (0.46, s * 1.08, 1.22), mat=m["dark"]), homeward.mark(0.5, (-0.36, s * 1.0725, 1.80), t, amber), text("HOMEWARD", 0.23, (-0.36, s * 1.0725, 1.37), t, ink), box((0.30, 0.004, 0.20), (-0.75, s * 1.072, 0.76), (0, 5 * s, 0), mat=card[3]))
    for x, a in AX:
        for s in (-1, 1):
            n = r.node(f"w{a}{'l' if s > 0 else 'r'}", (x, s * 0.92, R)); turn = (-90, 0, 0) if s > 0 else (90, 0, 0); at = (x, s * 0.92, R)
            r.add(n, lathe([(0.25, -0.12), (0.37, -0.13), (0.41, -0.10), (0.42, -0.05), (0.42, 0.05), (0.41, 0.10), (0.37, 0.13), (0.26, 0.12), (0.25, 0.09)], at, turn, 40, tyre), lathe([(0.0, 0.06), (0.10, 0.06), (0.12, 0.03), (0.22, 0.04), (0.26, 0.10), (0.255, -0.10)], at, turn, 32, rim),
                  *[box((0.05, 0.27, 0.03), (x + 0.405 * math.sin(q), s * 0.92, R - 0.015 + 0.405 * math.cos(q)), (0, math.degrees(q), 0), 0.004, tyre) for q in [TAU * k / 15 for k in range(15)]], *[cyl(0.018, 0.02, (x + 0.072 * math.cos(q), s * 0.978, R + 0.072 * math.sin(q)), turn, seg=6, mat=m["dark"]) for q in [TAU * k / 5 for k in range(5)]],
                  *[cyl(0.058, 0.014, (x + 0.176 * math.cos(q), s * 0.960, R + 0.176 * math.sin(q)), turn, seg=20, bevel=0, mat=m["black"]) for q in [TAU * (k + 0.5) / 5 for k in range(5)]])
    burnt = [shell, door, m["dark"], rim, tyre]; walker.scorched(burnt)

    def drive(go=0.0, body=(0, 0, 0), rot=(0, 0, 0), doors=(0, 0), light=1.0, blink=0.7, home=0.45, char=0.0, at=(0, 0, 0), rear=1.0):
        r.clear(); r.set("root", at); r.set("body", body, rot); glow(eye, light); glow(tail, rear * light); glow(strip, blink); glow(sign, 0.9 * min(1, light + 0.1)); glow(inside, home); walker.char(burnt, char)
        for a in "fb":
            for q in "lr": r.set(f"w{a}{q}", rot=(0, 72 * go, 0))
        for n, s, k in (("dl", 1, doors[0]), ("dr", -1, doors[1])): r.set(n, (-1.50 * smooth((k - 0.1) / 0.9), s * 0.06 * min(1, k * 8), 0))
    def idle(t, i): drive(0, (0, 0, 0.008 * wave(t)), light=(0.8, 1)[i], blink=(0.9, 0.35)[i]); r.solve()
    def walk(t, i): drive(t, (0, 0, 0.018 * wave(t)), (0.7 * wave(t, 0.2), 0.7 * wave(t, 0.4), 0)); r.solve()
    def back(t, i): x = (-0.28, -0.55, -0.57)[i]; drive(x / 0.503, (0, 0, (-0.02, -0.06, -0.03)[i]), ((0, 0.8, -0.8)[i], (-3.5, -6.0, -5.2)[i], 0), light=(0.6, 1, 1)[i], blink=(0.3, 1, 0.1)[i], home=0.7, at=(x, 0, 0), rear=0.3); r.solve()
    def reverse(t, i): drive(-0.1, (0, 0, -0.03), (0, 3.6, 0), light=1, blink=1, at=(-0.05, 0, 0), rear=1.0); r.solve()
    def shake(t, i): drive(0, (0, 0.012, 0.022), (1.5, 0.5, 0), light=1, blink=1, home=1); r.solve()
    def hit(t, i): drive(0, (0, 0.03, 0.02), (4, -2, 0), light=0.2, blink=1); r.solve()
    def charge(t, i): drive(t, (0, 0, 0.03 * wave(t)), (1.2 * wave(t, 0.3), 3.0 + 1.0 * wave(t), 0), light=1, blink=1 if i % 2 else 0.4, home=0.7); r.solve()
    def special(t, i): k = key(t, (0, 0), (0.15, 0), (0.45, 1), (0.75, 1), (1, 0)); drive(0, (0, 0, -0.07 * k), (1.5 * wave(2 * t) * k, 0, 0), (k, k), light=0.9, blink=1 if i % 2 else 0.3, home=0.45 + 0.55 * k); r.solve()
    def die(t, i):
        f = key(t, (0, 0), (0.25, 0), (0.7, 1, "in"), (1, 1)); drive(0, (0, 0, key(t, (0, 0), (0.22, 0.20), (0.6, -0.16, "in"), (1, -0.16))), (key(t, (0, 0), (0.22, 5), (0.6, -7), (1, -6)), key(t, (0, 0), (0.22, -7), (0.6, 5), (1, 4.5)), 0), (0, key(t, (0, 0), (1, 0.4))), light=(1, 0.2, 0.7, 0.1, 0, 0)[min(i, 5)], blink=(1, 1, 0.3, 0.12)[i], home=(1, 1, 0.8, 0.55)[i], char=key(t, (0, 0), (0.25, 0.22), (1, 0.44)))
        r.put("wfr", (1.86 + 0.75 * f, -0.92 - 0.55 * f, R - (R - 0.26) * f), walker.about((1, 0.3, 0), 82 * f)); r.put("dl", (-0.25 + 0.2 * f, 1.05 + 0.85 * f, 1.4 - 1.33 * f), (-88 * f, 0, 10 * f)); r.set("wbl", rot=(0, 0, 12 * f)); r.solve()
    return r, [("idle", 2, 2, True, idle), ("walk", 4, 12, True, walk), ("hit", 1, 8, False, hit), ("shake", 1, 8, False, shake), ("b:back", 3, 9, False, back), ("b:reverse", 1, 8, False, reverse), ("b:special", (0.22, 0.31, 0.45), 6, False, special), ("c:run", 3, 12, True, charge), ("c:die", 4, 8, False, die)], {"size": 0.9, "facings": 8, "bytes": 1_550_000, "spans": {"die": (0.2, 1)}, "keys": {"walk": {"metres": 0.503}, "run": {"metres": 1.51}}}


def panes(mat, *boxes):
    """Dirty dark glass over finished paint. Boxes are (low corner, high corner, radius)."""
    t = kit.Tree(mat); p = kit.principled(mat); mat["gb"] = 0; at = t.node("TexCoord", 3); film = t.ramp(t.noise(at, 5.0, 4.0), 0.45, 0.85); low = t.ramp(t.xyz(at, 2), 2.1, 1.4)
    glass = t.mix(t.mul(film, 0.30), t.mix(low, rgb("#34424a"), rgb("#1c2023")), rgb("#7d7565")); c = t.source(p.inputs["Base Color"])
    for lo, hi, r in boxes: c = t.mix(t.math("LESS_THAN", walker._box_distance(t, lo, hi, r), 0.0), c, glass)
    t.put(p.inputs["Base Color"], c)


def grid_arch(x, y, z, r, mat):
    """The lip of a wheel arch."""
    return pipe([(x + (r + 0.01) * math.cos(a), y, z + (r + 0.01) * math.sin(a)) for a in [math.radians(d) for d in range(4, 180, 12)]], 0.028, mat)


# ---------------------------------------------------------------- foreman

def foreman():
    r = walker.Rig("foreman"); m = metals(rust=0.5, grime=0.65, soot=0.5); q4 = ((1, 1), (1, -1), (-1, 1), (-1, -1))
    red = paint("red", rgb("#75392c")); kit.weather(red, rust=0.45, streaks=0.8, wear=0.8, grime=0.6, soot=0.45); ochre = paint("ochre", rgb("#94702f")); outline(ochre, (-1.35, -9, 4.55), (-0.55, 9, 5.35)); seams(ochre, x=(-0.4,)); kit.weather(ochre, rust=0.45, streaks=0.85, wear=0.8, grime=0.6, soot=0.45)
    warn = hazard("warn", rgb("#9a7832"), rgb("#2a2927"), 0.16); kit.weather(warn, wear=0.8, rust=0.5, grime=0.5, soot=0.35); link = paint("link", rgb("#4a4744")); kit.weather(link, space="rest", rust=0.5, mud=0.6, wear=0.6); worn = paint("worn", rgb("#77736c")); kit.weather(worn, rust=0.45, grime=0.5, wear=0.6)
    ink = paint("ink", rgb("#c9c4b4")); kit.weather(ink, grime=0.4, wear=0.3); cab, eye, pin, ember = lamp("cab", "#ffb54a", "#4b3a22"), lamp("eye", "#ffd08a"), lamp("pin", "#ff9020"), lamp("ember", "#ff5a14", "#2a1712"); coil, bars = lamp("coil", "#a8dcff", "#75392c"), lamp("bars", "#a8dcff", "#46484a")
    trash = [paint(f"t{k}", rgb(c)) for k, c in enumerate(("#6b5d50", "#53606a", "#7f7b70", "#6a3f33", "#8f8b80"))]; [kit.weather(t, rust=0.45, soot=0.5) for t in trash]
    wheels = [(-1.62, 0.55, 0.38), (-1.0, 0.35, 0.22), (-0.35, 0.35, 0.22), (0.30, 0.35, 0.22), (0.95, 0.35, 0.22), (1.5, 0.55, 0.38)]
    r.node("base", (0, 0, 0.6)); r.node("slew", (0, 0, 4.2), "base")
    for side, y in (("l", 1.42), ("r", -1.42)):
        _, step = r.track(side, "root", wheels, y, 0.58, [link, worn], pitch=0.24, thick=0.06, tooth=0.05)
        for k, (x, z, R) in enumerate(wheels): n = r.node(f"w{side}{k}", (x, y, z)); r.add(n, cyl(R - 0.02, 0.44, (x, y - 0.22, z), (-90, 0, 0), mat=m["dark"]), cyl(R * 0.62, 0.50, (x, y - 0.25, z), (-90, 0, 0), mat=worn), cyl(R * 0.28, 0.56, (x, y - 0.28, z), (-90, 0, 0), mat=m["dark"]), *[cyl(0.035, 0.53, (x + R * 0.45 * math.cos(a), y - 0.265, z + R * 0.45 * math.sin(a)), (-90, 0, 0), seg=6, mat=m["bolt"]) for a in [TAU * j / 6 for j in range(6)]])
        r.add("root", box((2.9, 0.30, 0.34), (-0.05, y, 0.44), bevel=0.03, mat=m["dark"]), box((2.7, 0.62, 0.06), (-0.05, y, 1.02), bevel=0.02, mat=red), *[box((0.5, 0.64, 0.06), (s * 1.50 - 0.05, y, 0.93), (0, s * 20, 0), 0.02, warn) for s in (-1, 1)], box((0.8, 0.34, 0.36), (-0.6, y, 1.06), bevel=0.04, mat=m["dark"]))
    foot = lambda sx, sy: (sx * 1.10 - 0.05, sy * 1.42, 1.02); top = lambda sx, sy: (sx * 0.46, sy * 0.50, 3.92); on = lambda a, b, t: tuple(p + (q - p) * t for p, q in zip(a, b))
    r.add("base", *[beam(foot(*s), top(*s), 0.32, 0.34, red, w2=0.22, h2=0.24, over=0.04) for s in q4], *[box((0.62, 0.52, 0.12), foot(*s), bevel=0.02, mat=m["dark"]) for s in q4], *[beam(on(foot(*s), top(*s), 0.10), on(foot(*s), top(*s), 0.26), 0.35, 0.37, warn, w2=0.335, h2=0.345) for s in q4])
    for a, b in (((1, 1), (1, -1)), ((-1, 1), (-1, -1)), ((1, 1), (-1, 1)), ((1, -1), (-1, -1))):
        P = lambda s, t: on(foot(*s), top(*s), t)
        r.add("base", beam(P(a, 0.42), P(b, 0.42), 0.12, 0.14, red), beam(P(a, 0.78), P(b, 0.78), 0.10, 0.12, red), rod(P(a, 0.05), P(b, 0.42), 0.045, m["dark"]) if a[0] == b[0] else rod(P(a, 0.08), P(b, 0.42), 0.045, m["dark"]), rod(P(a, 0.42), P(b, 0.78), 0.04, m["dark"]), rod(P(b, 0.42), P(a, 0.78), 0.04, m["dark"]))
    r.add("base", lathe([(0.0, 3.80), (0.86, 3.80), (0.92, 3.86), (0.92, 4.02), (0.80, 4.06), (0.80, 4.16), (0, 4.16)], mat=m["dark"]), bolts([(p[0], p[1], 4.02) for p in ring(20, 0.86)], r=0.03, h=0.03, mat=m["bolt"]), rod((0, 0, 1.4), (0, 0, 3.9), 0.10, m["rubber"]), *[box((0.05, 0.42, 0.035), (-1.02 + 0.155 * k + 0.02, -1.36 + 0.225 * k, 1.35 + 0.65 * k), mat=m["steel"]) for k in range(4)],
          box((0.9, 0.9, 0.5), (-0.1, 0, 1.2), bevel=0.05, mat=m["dark"]))
    house = loft([(-1.72, 1.50, 4.30, 5.55, 0.14), (-1.60, 1.72, 4.22, 5.72, 0.20), (-0.4, 1.76, 4.22, 5.82, 0.20), (0.55, 1.70, 4.22, 5.55, 0.18), (0.72, 1.50, 4.28, 5.30, 0.14)], ochre)
    r.add("slew", house, box((0.34, 1.86, 1.05), (-1.80, 0, 4.24), bevel=0.06, mat=warn), box((2.4, 1.3, 0.14), (-0.4, 0, 4.12), bevel=0.02, mat=m["dark"]), *[box((0.62, 0.03, 0.05), (-0.95, s * 0.885, 4.68 + 0.11 * k), mat=m["black"]) for s in (-1, 1) for k in range(5)], *[rod((-1.25, y, 5.5), (-1.25, y, 6.45), 0.09, m["dark"]) for y in (-0.42, -0.12)], *[rod((-1.25, y, 6.40), (-1.38, y, 6.55), 0.09, m["dark"]) for y in (-0.42, -0.12)],
          *[rod((x, s * 0.80, 5.72), (x, s * 0.80, 6.10), 0.02, m["steel"]) for s in (-1, 1) for x in (-1.5, -0.95, -0.4)], *[pipe([(-1.5, s * 0.80, z), (-0.4, s * 0.80, z)], 0.02, m["steel"], False) for s in (-1, 1) for z in (5.92, 6.10)], cyl(0.13, 0.06, (-0.75, 0.5, 5.78), mat=m["dark"]), cyl(0.11, 0.18, (-0.75, 0.5, 5.84), r2=0.08, bevel=0.03, mat=pin),
          text("8", 1.05, (0.12, -0.886, 5.02), (90, 0, 0), ink), text("8", 1.05, (0.12, 0.886, 5.02), (90, 0, 180), ink), *[beam((0.30, y, 4.4), (0.30, y, 5.95), 0.10, 0.46, m["dark"], h2=0.30, up=(1, 0, 0)) for y in (-0.36, 0.36)])
    c = -0.62; r.add("slew", loft([(0.55, 0.78, 4.18, 5.62, 0.10, c), (1.25, 0.80, 4.22, 5.62, 0.10, c), (1.48, 0.74, 4.40, 5.40, 0.10, c)], ochre), box((0.10, 0.62, 0.70), (1.405, c, 4.66), (0, -11, 0), 0.03, cab), *[box((0.56, 0.02, 0.66), (0.92, c + s * 0.395, 4.70), bevel=0.02, mat=cab) for s in (-1, 1)], *[box((0.13, 0.03, 0.74), (1.42, c + y, 4.64), (0, -11, 0), mat=m["dark"]) for y in (-0.32, 0, 0.32)],
                *[box((0.03, 0.03, 0.70), (0.92, c + s * 0.40, 4.68), mat=m["dark"]) for s in (-1, 1)], box((0.95, 0.90, 0.05), (1.02, c, 5.62), bevel=0.02, mat=ochre), *[box((0.022, 0.24, 0.34), (1.445, c + 0.15, 4.70), (0, -11, 0), 0.01, m["black"]), box((0.022, 0.15, 0.13), (1.40, c + 0.15, 5.07), (0, -11, 0), 0.01, m["black"])], *[box((0.24, 0.02, 0.34), (0.86, c + s * 0.408, 4.72), (0, -8, 0), 0.01, m["black"]) for s in (-1, 1)], *[loft([(1.40, 0.20, 5.66, 5.84, 0.04, c + y), (1.52, 0.18, 5.67, 5.83, 0.04, c + y)], eye) for y in (-0.24, 0.24)], pipe([(0.7, c, 5.6), (0.66, c, 6.2), (0.5, c, 6.5)], 0.015, m["rubber"]))
    r.leg("arm", "slew", (0.30, 0, 5.75), (0.70, 0, 8.70), (2.05, 0, 6.20)); r.node("claw", (2.05, 0, 6.0), "arm.c")
    r.add("arm.a", beam((0.30, 0, 5.75), (0.70, 0, 8.70), 0.42, 0.56, ochre, w2=0.30, h2=0.36, up=(1, 0, 0), over=0.08), *[beam(on((0.30, 0, 5.75), (0.70, 0, 8.70), t), on((0.30, 0, 5.75), (0.70, 0, 8.70), t + 0.14), 0.44, 0.20, m["black"], w2=0.42, h2=0.17, up=(1, 0, 0)) for t in (0.18, 0.40, 0.62)], rod((0.70, -0.26, 8.70), (0.70, 0.26, 8.70), 0.20, m["dark"]), rod((0.30, -0.34, 5.75), (0.30, 0.34, 5.75), 0.22, m["dark"]))
    r.add("arm.b", beam((0.70, 0, 8.70), (2.05, 0, 6.20), 0.30, 0.42, ochre, w2=0.22, h2=0.26, up=(1, 0, 1), over=0.10), beam(on((0.70, 0, 8.70), (2.05, 0, 6.20), 0.74), on((0.70, 0, 8.70), (2.05, 0, 6.20), 0.90), 0.27, 0.32, warn, w2=0.25, h2=0.29, up=(1, 0, 1)), *[loft([(1.30, 0.18, 7.60, 7.80, 0.04, y), (1.40, 0.24, 7.57, 7.83, 0.05, y)], m["dark"]) for y in (-0.31, 0.31)], *[loft([(1.40, 0.20, 7.59, 7.81, 0.04, y), (1.44, 0.19, 7.60, 7.80, 0.04, y)], eye) for y in (-0.31, 0.31)], rod((1.32, -0.36, 7.68), (1.32, 0.36, 7.68), 0.045, m["dark"]), rod((2.05, -0.20, 6.20), (2.05, 0.20, 6.20), 0.15, m["dark"]))
    for y in (-0.30, 0.30): r.piston("slew", (0.62, y, 5.0), "arm.a", (0.62, y, 7.0), 0.085, m["dark"], m["rod"])
    r.piston("arm.a", (0.30, 0, 7.25), "arm.b", (0.45, 0, 8.95), 0.075, m["dark"], m["rod"]); r.hose("slew", (0.1, 0.35, 5.8), "arm.a", (0.62, 0.26, 8.4), 0.035, m["rubber"], slack=1.08, out_a=(-0.3, 0.1, 0.2), out_b=(-0.4, 0, 0)); r.hose("arm.a", (0.62, 0.26, 8.4), "claw", (2.05, 0.18, 5.75), 0.035, m["rubber"], slack=1.15, out_a=(-0.1, 0.1, 0.5), out_b=(0.2, 0.1, 0.4)); r.hose("arm.a", (0.62, -0.26, 8.4), "claw", (2.05, -0.18, 5.75), 0.03, m["rubber"], slack=1.2, out_a=(-0.1, -0.1, 0.5), out_b=(0.3, -0.1, 0.4))
    C = Vector((2.05, 0, 0)); r.add("claw", rod(C + Vector((0, 0, 6.2)), C + Vector((0, 0, 5.55)), 0.13, m["rod"]), lathe([(0, 5.30), (0.34, 5.30), (0.42, 5.38), (0.42, 5.55), (0.30, 5.66), (0.16, 5.72), (0, 5.72)], C, mat=m["dark"]), lathe([(0.42, 5.39), (0.465, 5.39), (0.465, 5.53), (0.42, 5.53)], C, mat=coil), cyl(0.26, 0.10, C + Vector((0, 0, 5.21)), mat=coil), lathe([(0.31, 5.655), (0.38, 5.60), (0.39, 5.62), (0.32, 5.675)], C, mat=bars))
    tines = {}
    for k in range(5):
        a = TAU * k / 5; u = Vector((math.cos(a), math.sin(a), 0)); p = lambda R, z: tuple(C + u * R + Vector((0, 0, z))); n = r.node(f"tine{k}", p(0.38, 5.40), "claw"); tines[n] = (-u.y, u.x, 0)
        r.add(n, beam(p(0.34, 5.42), p(0.92, 5.02), 0.26, 0.20, ochre, w2=0.42, over=0.04, up=u), beam(p(0.92, 5.05), p(1.06, 4.20), 0.44, 0.16, ochre, w2=0.52, over=0.05, up=u), beam(p(1.06, 4.24), p(0.72, 3.50), 0.52, 0.13, m["steel"], w2=0.34, h2=0.11, over=0.04, up=u), beam(p(0.72, 3.53), p(0.22, 3.16), 0.34, 0.11, m["steel"], w2=0.05, h2=0.04, over=0.03, up=u),
              beam(p(1.03, 4.98), p(1.17, 4.24), 0.09, 0.07, bars, up=u), beam(p(1.16, 4.2), p(0.82, 3.52), 0.08, 0.06, worn, up=u)); r.piston("claw", p(0.16, 5.62), n, p(0.95, 5.16), 0.05, m["dark"], m["rod"])
    r.node("load", tuple(C + Vector((0, 0, 4.1))), "claw"); load = r.add("load", *[kit.place(kit.debris(1, 0.01, [trash[k % 5]], (0.18, 0.34), 1.0, k), (2.05 + 0.42 * math.cos(k * 2.4) * (k % 3) / 2, 0.42 * math.sin(k * 2.4) * (k % 3) / 2, 3.62 + 0.10 * k)) for k in range(9)], box((0.62, 0.55, 0.60), (1.95, 0.15, 3.85), (20, 30, 40), mat=trash[4]), kit.debris(30, 0.55, trash, (0.08, 0.20), 0.8, 7, (2.05, 0, 4.10)))
    hot = r.add("load", kit.debris(16, 0.50, [ember], (0.07, 0.15), 0.8, 21, (2.05, 0, 4.22)), kit.debris(14, 0.42, [ember], (0.07, 0.15), 0.8, 22, (2.05, 0, 3.85)))
    burnt = [ochre, red, m["dark"], warn]; walker.scorched(burnt); HOME = (2.05, 0, 6.20)

    def stand(tip=HOME, turn=0.0, claw=0.0, tilt=(0, 0, 0), go=0.0, light=1.0, heat=0.7, base=(0, 0, 0), lean=(0, 0, 0), full=True, blink=1.0, burn=0.0, pull=0.0):
        r.clear(); r.set("base", base, lean); r.set("slew", rot=(0, 0, turn)); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); x, y, z = tip; r.reach("arm", (x * c - y * s + base[0], x * s + y * c + base[1], z + base[2])); r.set("claw", rot=tilt); r.show([load, hot], full)
        for n, axis in tines.items(): r.set(n, rot=walker.about(axis, -claw))
        for q in "lr":
            r.roll(q, go * step)
            for k, (_, _, R) in enumerate(wheels): r.set(f"w{q}{k}", rot=(0, math.degrees(go * step / (R + 0.06)), 0))
        glow(cab, light); glow(eye, light); glow(pin, blink); glow(ember, heat); glow(coil, pull); glow(bars, pull); walker.char(burnt, burn)
    add = lambda a, b: tuple(p + q for p, q in zip(a, b))
    def idle(t, i): stand(add(HOME, (0.05 * wave(t), 0, 0.10 * wave(t, 0.25))), 4 * wave(t), 5 + 4 * wave(t), (2 * wave(t, 0.3), 2 * wave(t), 8 * wave(t)), light=0.9, heat=0.6 + 0.3 * wave(t), blink=(1, 0.2, 0.6)[i % 3]); r.solve()
    def walk(t, i): stand(add(HOME, (0.06 * wave(t), 0, 0.05 * wave(t, 0.2))), 1.5 * wave(t), 4, (0, 5 * wave(t, 0.4), 0), go=t, base=(0, 0, 0.012 * wave(t)), lean=(0.4 * wave(t), 0.4 * wave(t, 0.3), 0), blink=0.4 + 0.6 * (i % 2)); r.solve()
    def attack(t, i):
        tip = key(t, (0, HOME), (0.32, (1.55, 0, 7.55)), (0.37, (1.50, 0, 7.65)), (0.45, (3.25, 0, 3.12), "in"), (0.66, (3.15, 0, 3.22)), (1, HOME))
        stand(tip, 0, key(t, (0, 4), (0.28, 34), (0.44, 38), (0.52, -4), (0.7, -5), (1, 4)), (0, key(t, (0, 0), (0.32, 16), (0.45, -8), (0.66, 0), (1, 0)), key(t, (0, 0), (0.45, 36), (1, 0))), lean=(0, key(t, (0, 0), (0.33, -2.5), (0.45, 3), (0.7, 1), (1, 0)), 0), base=(0, 0, key(t, (0, 0), (0.45, -0.05), (0.7, 0))), full=t > 0.5, heat=1, blink=i % 2, light=1); r.solve()
    def sweep(t, i):
        tip = key(t, (0, HOME), (0.20, (3.2, 0, 4.9)), (0.36, (4.2, 0, 4.0)), (0.45, (4.7, 0, 3.72)), (0.56, (4.6, 0, 3.75)), (0.75, (3.6, 0, 4.7)), (1, HOME)); turn = key(t, (0, 0), (0.20, -58), (0.36, -102), (0.45, 6, "in"), (0.56, 74, "line"), (0.70, 104), (1, 0)); drag = key(t, (0, 0), (0.36, 0), (0.45, 24), (0.60, 14), (0.75, -10), (1, 0)); a = math.radians(turn)
        stand(tip, turn, -4, walker.about((math.cos(a), math.sin(a), 0), -drag), lean=(key(t, (0, 0), (0.36, -2.5), (0.45, 1), (0.6, 2.5), (1, 0)), 1.5, 0), heat=1, blink=i % 2); r.solve()
    def magnet(t, i):
        up = key(t, (0, 0), (0.22, 0.55), (0.40, 1), (0.55, 1), (0.70, 0, "in"), (1, 0)); low = key(t, (0, 0), (0.55, 0), (0.70, 1, "in"), (1, 0)); tip = Vector(HOME) + Vector((-0.85, 0, 3.55)) * up + Vector((0.75, 0, -3.05)) * low
        stand(tuple(tip), 0, 5 + 74 * up - 9 * low, (0, -6 * up, 40 * up), light=1 - 0.9 * up, heat=0.2, full=False, base=(0, 0, 0.05 * up - 0.05 * low), lean=(0, -3 * up + 4 * low, 0), blink=i % 2, pull=0.25 if t < 0.3 else 0.55 if t < 0.5 else 1.0 if t < 0.6 else 0.35); r.solve()
    def seam(t, i):
        stand(key(t, (0, HOME), (0.34, (2.5, 0, 7.5)), (0.45, (3.1, 0, 6.6), "in"), (0.65, (2.9, 0, 6.7)), (1, HOME)), 0, key(t, (0, 4), (0.36, 0), (0.45, 42, "in"), (0.65, 38), (1, 4)), (0, key(t, (0, 0), (0.34, 10), (0.45, -8), (1, 0)), 0), heat=1, blink=1, light=1, full=t < 0.5)
        if t > 0.4: r.set("load", (0.15, 0, -1.75), (20, 35, 0))
        r.solve()
    def hit(t, i): stand(add(HOME, (-0.18, 0.1, 0.18)), -5, 14, (8, 14, 0), light=0.25, heat=1, base=(-0.05, 0, 0), lean=(1.5, -2, 0)); r.solve()
    def special(t, i):
        stand(key(t, (0, HOME), (0.34, (0.95, 0, 7.3)), (0.45, (3.2, 0, 7.0), "in"), (0.7, (2.9, 0, 6.3)), (1, HOME)), key(t, (0, 0), (0.30, -38), (0.36, -40), (0.45, 10), (1, 0)), key(t, (0, 2), (0.38, 0), (0.45, 44, "in"), (0.7, 34), (1, 4)), (0, key(t, (0, 0), (0.34, 38), (0.45, -52, "in"), (0.7, -14), (1, 0)), 0), full=t < 0.42 or t > 0.95, heat=1, blink=i % 2); r.solve()
    def die(t, i):
        f = key(t, (0, 0), (0.22, 0), (0.66, 1, "in"), (1, 1)); stand(key(t, (0, HOME), (0.22, (1.7, 0, 7.4)), (0.66, (3.35, 0, 3.75), "in"), (1, (3.35, 0, 3.62))), key(t, (0, 0), (0.22, 10), (1, 24)), key(t, (0, 4), (0.66, 30), (1, 36)), (12 * f, 26 * f, 0), light=(1, 0.2, 0.9, 0.1, 0.4, 0)[min(i, 5)], heat=(1, 1, 0.9, 0.8, 0.6, 0.45)[min(i, 5)], blink=(1, 0, 1, 0, 0.3, 0)[min(i, 5)], base=(0.42 * f, 0.1 * f, key(t, (0, 0), (0.22, 0.08), (0.66, -0.62, "in"), (1, -0.62))), lean=(key(t, (0, 0), (0.22, -2), (0.66, 6), (1, 5)), key(t, (0, 0), (0.22, -4), (0.66, 13), (1, 12)), 0), burn=key(t, (0, 0), (0.3, 0.2), (1, 0.42)), full=t < 0.3)
        r.solve()
    return r, [("idle", 2, 2, True, idle), ("walk", 3, 9, True, walk), ("hit", 1, 8, False, hit), ("attack", (0.15, 0.31, 0.45, 0.62, 0.82), 8, False, attack), ("b:die", 4, 7, False, die), ("b:sweep", (0.20, 0.36, 0.45, 0.56, 0.75), 8, False, sweep), ("c:special", (0.33, 0.52), 5, False, special), ("c:seam", (0.31, 0.45, 0.62), 5, False, seam), ("c:magnet", (0.40, 0.55, 0.70), 6, False, magnet)], {"size": 0.69, "quality": 80, "least": 76, "bytes": 2_900_000, "spans": {"die": (0.2, 1)}, "keys": {"walk": {"metres": round(step, 3)}}}


# ---------------------------------------------------------------- pumpsix

def pumpsix():
    r = walker.Rig("pumpsix"); m = metals(rust=0.45, grime=0.6, moss=0.35); B = 3.45
    wall = paint("wall", rgb("#5c7d7c")); band(wall, "z", B, B + 0.42, rgb("#39494a")); kit.weather(wall, streaks=0.8, grime=0.65, moss=0.42, rust=0.22, wear=0.4)
    slab = paint("slab", rgb("#7a776d")); kit.weather(slab, grime=0.6, moss=0.45, streaks=0.4); roof = paint("roof", rgb("#62665f")); kit.weather(roof, rust=0.35, moss=0.42, grime=0.55); blue = paint("blue", rgb("#3f5a78")); kit.weather(blue, rust=0.5, wear=0.7, grime=0.6, moss=0.25); cream = paint("cream", rgb("#b0a98f")); kit.weather(cream, streaks=0.7, grime=0.5, rust=0.3)
    legp = paint("legp", rgb("#4f686a")); kit.weather(legp, rust=0.45, wear=0.8, grime=0.6, streaks=0.6, moss=0.3); warn = hazard("warn", rgb("#9a8a52"), rgb("#2a2c2b"), 0.13); kit.weather(warn, wear=0.7, rust=0.4, moss=0.3, grime=0.5); ink = paint("ink", rgb("#c9c6b2")); kit.weather(ink, grime=0.4, moss=0.2); ram = paint("ram", rgb("#7f8780")); kit.weather(ram, rust=0.4, moss=0.4, grime=0.55, streaks=0.4); hosing = paint("hosing", rgb("#3c4644")); kit.weather(hosing, moss=0.35, mud=0.4)
    win, eye, alarm = lamp("win", "#d3e88c", "#3f4a34"), lamp("eye", "#f0ffd0", "#454b3c"), lamp("alarm", "#ff4126"); dial = lamp("dial", "#d8e6b8", "#8a8f78")
    r.node("house", (0, 0, B)); L, W = 1.28, 1.08
    pts = [(-L - 0.18, -W - 0.12), (-0.4, -W - 0.22), (0.5, -W - 0.12), (L + 0.10, -W - 0.20), (L + 0.24, -0.3), (L + 0.12, 0.5), (L + 0.20, W + 0.12), (0.3, W + 0.20), (-0.6, W + 0.12), (-L - 0.10, W + 0.22), (-L - 0.22, 0.2)]
    r.add("house", prism(pts, 0.30, (0, 0, B - 0.30), bevel=0.04, mat=slab), box((2 * L, 2 * W, 1.95), (0, 0, B), bevel=0.03, mat=wall), *[box((0.12, 0.12, 1.96), (sx * (L - 0.02), sy * (W - 0.02), B), bevel=0.02, mat=m["dark"]) for sx in (-1, 1) for sy in (-1, 1)], *[box((0.05, 0.05, 1.90), (-1.0 + 0.25 * k, sy * W, B), bevel=0.01, mat=wall) for k in range(9) for sy in (-1, 1)],
          *[rod((x * 1.38, y * 1.18, B - 0.2), (x * 1.38 + 0.12 * x, y * 1.18 + 0.1 * y, B - 0.62 - 0.2 * k), 0.018, m["bolt"]) for k, (x, y) in enumerate(((1, 0.4), (0.7, -1), (-0.6, 1), (-1, -0.5), (0.1, 1), (-0.2, -1.02)))])
    RZ = B + 1.95
    r.add("house", box((2 * L + 0.26, 2 * W + 0.26, 0.17), (0, 0, RZ), bevel=0.03, mat=roof), *[box((2 * L + 0.26, 0.07, 0.10), (0, sy * (W + 0.09), RZ + 0.17), mat=m["dark"]) for sy in (-1, 1)], *[box((0.07, 2 * W + 0.2, 0.10), (sx * (L + 0.09), 0, RZ + 0.17), mat=m["dark"]) for sx in (-1, 1)])
    T = RZ + 0.68; r.add("house", lathe([(0.0, -0.98), (0.26, -0.96), (0.40, -0.86), (0.44, -0.72), (0.44, 0.72), (0.40, 0.86), (0.26, 0.96), (0.0, 0.98)], (-0.18, 0.42, T), (0, 90, 0), 32, cream), *[lathe([(0.445, -0.03), (0.465, -0.03), (0.465, 0.03), (0.445, 0.03)], (-0.18 + q, 0.42, T), (0, 90, 0), 32, m["dark"]) for q in (-0.5, 0.0, 0.5)], *[box((0.14, 0.80, 0.34), (-0.18 + q, 0.42, RZ + 0.15), bevel=0.02, mat=m["dark"]) for q in (-0.5, 0.5)],
          *[cyl(0.05, 0.04, (-0.18 + 0.075 * i, 0.01, T + 0.13 * j), (90, 0, 0), mat=m["black"]) for i in (-1, 1) for j in (-1, 0, 1)], cyl(0.12, 0.10, (0.35, 0.42, T + 0.42), mat=m["steel"]), box((0.86, 0.62, 0.42), (-0.62, -0.62, RZ + 0.17), bevel=0.03, mat=m["steel"]), *[box((0.70, 0.03, 0.035), (-0.62, -0.94, RZ + 0.24 + 0.075 * k), (30, 0, 0), mat=m["black"]) for k in range(4)], cyl(0.23, 0.07, (-0.62, -0.62, RZ + 0.58), mat=m["dark"]), *[box((0.42, 0.03, 0.02), (-0.62, -0.62, RZ + 0.65), (0, 0, a), mat=m["steel"]) for a in (0, 60, 120)],
          rod((0.92, -0.70, RZ + 0.1), (0.92, -0.70, RZ + 1.22), 0.035, m["dark"]), cyl(0.12, 0.05, (0.92, -0.70, RZ + 1.22), mat=m["dark"]), cyl(0.10, 0.20, (0.92, -0.70, RZ + 1.27), r2=0.075, bevel=0.03, mat=alarm), pipe([(-1.1, 0.0, RZ + 0.1), (-1.1, 0.0, RZ + 1.1), (-1.16, 0.0, RZ + 1.45)], 0.014, m["rubber"]), *[rod((x, -W - 0.06, RZ + 0.2), (x, -W - 0.06, RZ + 0.55), 0.018, m["steel"]) for x in (0.1, 0.6, 1.15)], pipe([(0.1, -W - 0.06, RZ + 0.55), (1.15, -W - 0.06, RZ + 0.55)], 0.018, m["steel"], False))
    for s in (-1, 1):
        t = (90, 0, 0) if s < 0 else (90, 0, 180); y = s * (W + 0.03); side = lambda x, q, z: (x, s * (W + q), B + z)
        r.add("house", box((1.72, 0.09, 0.40), side(0.22, 0.0, 1.32), bevel=0.02, mat=m["dark"]), box((1.62, 0.11, 0.30), side(0.22, 0.0, 1.37), bevel=0.01, mat=win), *[box((0.035, 0.13, 0.34), side(0.22 + q, 0.0, 1.35), mat=m["dark"]) for q in (-0.48, -0.16, 0.16, 0.48)], box((0.74, 0.03, 0.96), side(0.02, 0.025, 0.36), bevel=0.01, mat=wall), *[cyl(0.115, 0.014, side(0.02 + 0.17 * i, 0.038, 0.84 + 0.29 * j), t, mat=ink) for i in (-1, 1) for j in (-1, 0, 1)],
              *[box((0.52, 0.05, 0.04), side(0.82, 0.03, 0.50 + 0.10 * k), (-35 * s, 0, 0), mat=m["black"]) for k in range(6)], pipe([side(-1.02, 0.14, -0.55), side(-1.02, 0.16, 0.2), side(-1.02, 0.16, 1.6), side(-1.00, 0.10, 2.05), (-0.98, s * (W - 0.30) if s < 0 else 0.62, RZ + 0.42)], 0.115, blue, seg=14), *[rod(side(-1.02, 0.16, z), side(-1.02, 0.16, z + 0.07), 0.165, blue) for z in (0.15, 1.45)], *[box((0.34, 0.10, 0.05), side(-1.02, 0.08, z), mat=m["dark"]) for z in (0.62, 1.10)],
              rod(side(-0.62, 0.02, 0.62), side(-0.62, 0.02, 0.34), 0.02, m["steel"]), box((0.26, 0.16, 0.34), side(-0.62, 0.05, 0.62), bevel=0.02, mat=m["steel"]), cyl(0.022, 0.02, side(-0.62, 0.13, 0.86), (90, 0, 0), mat=alarm))
    F = L + 0.005; V = (L + 0.30, -0.52, B + 0.74)
    r.add("house", lathe([(0.0, -0.26), (0.36, -0.26), (0.52, -0.17), (0.60, 0.0), (0.52, 0.17), (0.36, 0.26), (0.20, 0.27), (0.20, 0.34), (0.0, 0.34)], V, (0, 90, 0), 36, blue), bolts([(V[0] + 0.255, V[1] + p[0], V[2] + p[1]) for p in ring(10, 0.44)], (1, 0, 0), 0.032, 0.03, m["bolt"]), lathe([(0.0, 0.33), (0.13, 0.33), (0.13, 0.37), (0.0, 0.37)], V, (0, 90, 0), 20, m["steel"]),
          pipe([(V[0], V[1] - 0.42, V[2] + 0.2), (V[0], V[1] - 0.46, V[2] - 0.45), (V[0] + 0.02, V[1] - 0.30, V[2] - 1.05), (V[0] - 0.12, -0.35, B - 0.78), (1.20, -0.02, B - 0.96)], 0.17, blue, seg=16), rod((V[0], V[1] - 0.455, V[2] - 0.40), (V[0], V[1] - 0.46, V[2] - 0.50), 0.23, blue),
          box((0.07, 0.74, 1.50), (L, 0.52, B + 0.10), bevel=0.02, mat=m["dark"]), box((0.05, 0.62, 1.38), (L + 0.025, 0.52, B + 0.14), bevel=0.02, mat=m["steel"]), box((0.02, 0.34, 0.16), (L + 0.05, 0.52, B + 1.18), mat=win), rod((L + 0.08, 0.28, B + 0.62), (L + 0.08, 0.28, B + 0.86), 0.02, m["bolt"]), *[cyl(0.072, 0.014, (F + 0.02, -0.45 + 0.18 * i, B + 1.76), (0, 90, 0), mat=ink) for i in range(6)],
          *[cyl(0.115, 0.05, (L, y, B + 1.50), (0, 90, 0), mat=m["steel"]) for y in (-0.86, -0.58, -0.30)], *[cyl(0.092, 0.012, (L + 0.05, y, B + 1.50), (0, 90, 0), mat=dial) for y in (-0.86, -0.58, -0.30)], *[beam((L + 0.066, y, B + 1.50), (L + 0.066, y + 0.05, B + 1.56), 0.014, 0.008, m["black"]) for y in (-0.86, -0.58, -0.30)],
          *[loft([(L + 0.06, 0.24, RZ + 0.10, RZ + 0.34, 0.05, y), (L + 0.24, 0.28, RZ + 0.08, RZ + 0.36, 0.06, y)], m["dark"]) for y in (-0.22, 0.22)], *[loft([(L + 0.23, 0.20, RZ + 0.12, RZ + 0.32, 0.05, y), (L + 0.265, 0.19, RZ + 0.125, RZ + 0.315, 0.05, y)], eye) for y in (-0.22, 0.22)],
          box((0.04, 1.1, 0.9), (-L - 0.01, 0.2, B + 0.55), bevel=0.02, mat=m["dark"]), *[box((0.05, 1.0, 0.05), (-L - 0.03, 0.2, B + 0.62 + 0.11 * k), (0, 35, 0), mat=m["steel"]) for k in range(7)], *[cyl(0.075, 0.012, (-L - 0.004, -0.70 + 0.11 * i, B + 0.95 + 0.20 * j), (0, -90, 0), mat=ink) for i in (-1, 1) for j in (-1, 0, 1)])
    volute = lathe([(0.0, -0.24), (0.42, -0.24), (0.62, -0.15), (0.70, 0.0), (0.62, 0.15), (0.42, 0.24), (0.0, 0.24)], (-0.10, 0, B - 0.72), (90, 0, 0), 36, blue)
    r.add("house", volute, *[lathe([(0.24, 0), (0.33, 0), (0.33, 0.06), (0.24, 0.06)], (-0.10, s * (0.24 if s > 0 else 0.30), B - 0.72), (90, 0, 0), 28, blue) for s in (-1, 1)], bolts([(-0.10 + p[0], -0.25, B - 0.72 + p[1]) for p in ring(10, 0.52)], (0, -1, 0), 0.03, 0.03, m["bolt"]), rod((-0.10, -0.24, B - 0.72), (-0.10, -0.85, B - 0.72), 0.17, m["dark"]), rod((-0.10, -0.85, B - 0.72), (-0.10, -0.95, B - 0.72), 0.24, m["steel"]),
          pipe([(-0.10, 0.0, B - 1.35), (0.40, 0.0, B - 1.36), (0.92, 0.0, B - 1.18), (1.18, 0, B - 0.98)], 0.20, blue, seg=16), *[beam((x, y, B - 0.3), (x * 0.6, y * 0.55, B - 0.9), 0.09, 0.09, m["dark"]) for x in (-0.75, 0.55) for y in (-0.6, 0.6)], cyl(0.30, 0.62, (-0.80, 0.35, B - 0.95), mat=cream), cyl(0.31, 0.05, (-0.80, 0.35, B - 0.68), mat=m["steel"]))
    r.node("nozzle", (1.18, 0, B - 0.98), "house"); r.add("nozzle", ball(0.27, (1.18, 0, B - 0.98), mat=m["dark"]), rod((1.18, 0, B - 0.98), (1.72, 0, B - 1.32), 0.17, blue, r2=0.13), *[rod((1.18 + 0.54 * t, 0, B - 0.98 - 0.34 * t), (1.18 + 0.54 * (t + 0.08), 0, B - 0.98 - 0.34 * (t + 0.08)), 0.205, m["steel"]) for t in (0.40, 0.92)], rod((1.70, 0, B - 1.31), (1.735, 0, B - 1.33), 0.11, m["black"]), rod((1.38, -0.26, B - 1.11), (1.38, 0.26, B - 1.11), 0.035, warn))
    ends = {}
    for k, (x, y, X, Y, z, R, long) in enumerate(((0.80, 1.00, 1.25, 1.75, 0.16, 0.10, 1.14), (-0.30, 1.05, -0.35, 1.55, 1.35, 0.075, 1.25), (-1.10, 0.45, -1.95, 0.62, 0.14, 0.12, 1.12), (-1.05, -0.55, -1.35, -0.70, 1.75, 0.07, 1.3), (0.20, -1.05, 0.30, -1.85, 0.15, 0.11, 1.14), (0.95, -0.95, 1.25, -1.35, 1.50, 0.08, 1.3))):
        n = r.node(f"end{k}", (X, Y, z)); ends[n] = (X, Y, z); ground = z < 0.3; out = Vector((X, Y, 0)).normalized()
        r.hose("house", (x, y, B - 0.28), n, (X, Y, z) if ground else (X, Y, z + 0.14), R, hosing if k % 2 else m["rubber"], slack=long, out_a=tuple(out * 0.25), out_b=tuple(out * (-0.5 if ground else 0.05)), side=(0.35 * (1 if k % 2 else -1), 0.2, 0)); r.add("house", cyl(R * 1.5, 0.12, (x, y, B - 0.40), mat=m["steel"]))
        if ground: q = tuple(Vector((X, Y, z)) + out * 0.34); r.add(n, rod((X, Y, z), tuple(Vector((X, Y, z)) + out * 0.10), R * 1.4, m["steel"]), rod(tuple(Vector((X, Y, z)) + out * 0.10), q, R * 1.2, m["dark"], r2=R * 1.45), *[rod(tuple(Vector((X, Y, z)) + out * (0.13 + 0.05 * j)), tuple(Vector((X, Y, z)) + out * (0.15 + 0.05 * j)), R * 1.5, m["bolt"]) for j in range(4)])
        else: r.add(n, cyl(R * 1.35, 0.08, (X, Y, z + 0.08), mat=m["steel"]), cyl(R * 1.2, 0.10, (X, Y, z), mat=m["dark"]))
    home, way = {}, {}
    for n, a in (("f", 0), ("l", 120), ("r", 240)):
        a = math.radians(a); u = Vector((math.cos(a), math.sin(a), 0)); w = Vector((-u.y, u.x, 0)); p = lambda R, z: tuple(u * R + Vector((0, 0, z))); hip, knee, foot = p(1.12, B - 0.18), p(1.98, B + 0.75), p(2.12, 0.24); home[n] = foot; way[n] = u; r.leg(n, "house", hip, knee, foot)
        f = lambda t: tuple(a_ + (b_ - a_) * t for a_, b_ in zip(knee, foot)); side = lambda P, q: tuple(Vector(P) + w * q)
        r.add("house", *[beam(side(p(0.75, B - 0.42), q), side(p(1.22, B - 0.10), q), 0.07, 0.42, m["dark"], h2=0.30, over=0.05) for q in (-0.24, 0.24)]); r.add(n + ".a", *[beam(side(hip, q), side(knee, q), 0.10, 0.36, legp, h2=0.28, over=0.10) for q in (-0.14, 0.14)], rod(side(hip, -0.30), side(hip, 0.30), 0.13, m["steel"]), rod(side(knee, -0.28), side(knee, 0.28), 0.16, m["dark"]))
        r.add(n + ".b", beam(f(-0.06), f(0.46), 0.26, 0.30, legp, up=u), beam(f(0.36), f(0.46), 0.28, 0.32, warn, up=u), rod(f(0.44), f(0.97), 0.105, ram), *[rod(f(t), f(t + 0.012), 0.13, m["dark"]) for t in (0.50, 0.58, 0.66, 0.74, 0.82)], *[beam(tuple(Vector(f(0.04)) + u * 0.17 + w * q), tuple(Vector(f(0.36)) + u * 0.17 + w * q), 0.05, 0.05, m["dark"], up=u) for q in (-0.09, 0.09)])
        r.add(n + ".c", ball(0.17, foot, mat=m["dark"]), lathe([(0.0, 0.0), (0.50, 0.0), (0.54, 0.04), (0.52, 0.09), (0.24, 0.17), (0.16, 0.24), (0, 0.24)], (foot[0], foot[1], 0), mat=legp), *[beam((foot[0] + 0.18 * math.cos(q), foot[1] + 0.18 * math.sin(q), 0.20), (foot[0] + 0.47 * math.cos(q), foot[1] + 0.47 * math.sin(q), 0.10), 0.05, 0.07, m["dark"]) for q in [TAU * j / 6 for j in range(6)]])
        r.piston(n + ".a", tuple(Vector(hip).lerp(Vector(knee), 0.35) + Vector((0, 0, -0.10))), n + ".b", tuple(Vector(f(0.24)) - u * 0.18), 0.075, m["dark"], m["rod"]); r.hose("house", tuple(u * 0.95 + w * 0.36 + Vector((0, 0, B - 0.12))), n + ".b", tuple(Vector(f(0.22)) + w * 0.16), 0.032, m["rubber"], slack=1.2, out_a=tuple(w * 0.15), out_b=tuple(w * 0.1))
    burnt = [wall, legp, roof, blue, cream, m["dark"]]; walker.scorched(burnt)

    def stand(body=(0, 0, 0), rot=(0, 0, 0), feet=None, swing=(0, 0), nozzle=0.0, light=1.0, red=0.3, lift=0.0, burn=0.0, drop=0.0):
        r.clear(); r.set("house", body, rot); r.set("nozzle", rot=(0, nozzle, 0)); glow(win, light); glow(eye, light); glow(dial, 0.35 * light); glow(alarm, red); walker.char(burnt, burn)
        for n, h in home.items(): r.reach(n, tuple(a + b for a, b in zip(h, (feet or {}).get(n, (0, 0, 0)))))
        for k, n in enumerate(ends):
            g = 0.6 + 0.2 * (k % 3); down = ends[n][2] < 0.3; h = 0.35 if down else 1.0
            r.set(n, (body[0] * 0.8 * h + swing[0] * g * h, body[1] * 0.8 * h + swing[1] * g * h, lift * (0.5 + 0.2 * k % 0.5) if down else max(0.14 - ends[n][2], body[2] * 0.9 - drop)), (0, 0, 0) if down else (swing[1] * -30 * g, swing[0] * 30 * g, 0))
    beat = {"f": 0.0, "l": 1 / 3, "r": 2 / 3}
    def idle(t, i): stand((0, 0, 0.05 * wave(t)), (0.8 * wave(t), 0.6 * wave(t, 0.25), 0), swing=(0.05 * wave(t, 0.4), 0.05 * wave(t, 0.1)), nozzle=6 * wave(t), light=(1, 0.85, 1)[i % 3], red=(0.9, 0.3, 0.1)[i % 3]); r.solve()
    def walk(t, i):
        feet = {n: (g[0], 0, g[1]) for n in home for g in [gait(t + beat[n], 1.6 * 0.68, 0.55, 0.68)]}; off = Vector((0, 0, 0))
        for n, h in home.items():
            if feet[n][2] > 0: off -= Vector((h[0], h[1], 0)) * 0.11
        stand((off.x, off.y, 0.04 * wave(3 * t)), (off.y * -8, off.x * 8, 0), feet, swing=(0.16 * wave(t, 0.3), 0.14 * wave(t, 0.55)), nozzle=4 * wave(3 * t), red=0.8 if i % 3 == 0 else 0.2); r.solve()
    def attack(t, i):
        foot = key(t, (0, (0, 0, 0)), (0.22, (0.75, 0, 1.45)), (0.37, (1.05, 0, 1.80)), (0.45, (0.70, 0, 0.0), "in"), (0.72, (0.70, 0, 0.0)), (0.86, (0.3, 0, 0.30)), (1, (0, 0, 0)))
        stand((key(t, (0, 0), (0.33, -0.55), (0.45, 0.42, "in"), (0.72, 0.36), (1, 0)), 0, key(t, (0, 0), (0.33, 0.12), (0.45, -0.50, "in"), (0.72, -0.42), (1, 0))), (0, key(t, (0, 0), (0.33, -13), (0.45, 9, "in"), (0.72, 6), (1, 0)), 0), {"f": foot}, swing=(key(t, (0, 0), (0.33, -0.25), (0.45, 0.10), (0.6, 0.40), (1, 0)), 0), nozzle=key(t, (0, 0), (0.33, -20), (0.45, 12), (1, 0)), red=1 if i % 2 == 0 else 0.3); r.solve()
    def hit(t, i): stand((-0.16, 0.10, -0.10), (4, -5, 0), swing=(-0.25, 0.2), light=0.2, red=1); r.solve()
    def low(t, i):
        k = (0.55, 1, 1)[i]; q = (0, 1, -1)[i]; stand((0, 0, -1.20 * k + 0.03 * q), (0.8 * q, 4 * k, 0), {n: tuple(u * 1.35 * k) for n, u in way.items()}, swing=(0.16 * q, -0.14 * q), nozzle=34 * k, red=(0.6, 1, 0.1)[i], light=(0.8, 0.25, 0.7)[i]); r.solve()
    def burst(t, i): stand((0, 0, 0.16), (0, -2, 0), {n: tuple(u * 0.30) for n, u in way.items()}, swing=(0.42, 0.34), nozzle=-30, red=1, light=1, lift=1.9); r.solve()
    def jet(t, i):
        k = key(t, (0, 0), (0.20, 0.6), (0.38, 1), (0.45, 0, "in"), (1, 0)); on = key(t, (0, 0), (0.38, 0), (0.45, 1, "in"), (0.75, 1), (1, 0)); q = 1 if i % 2 else -1
        stand((-0.52 * k + 0.34 * on, 0, -0.10 * k - 0.26 * on + 0.02 * q * on), (0.7 * q * on, -11 * k + 5 * on, 0), {n: tuple(u * 0.35 * on) for n, u in way.items()}, swing=(-0.25 * k + 0.12 * q * on, 0.10 * q * on), nozzle=-58 * k - 38 * on, red=1 if i % 2 else 0.3, light=1 - 0.45 * on * (i % 2)); r.solve()
    def die(t, i):
        f = key(t, (0, 0), (0.2, 0), (0.62, 1, "in"), (1, 1)); z = key(t, (0, 0), (0.2, 0.10), (0.62, -1.62, "in"), (0.72, -1.52), (0.85, -1.64), (1, -1.64))
        stand((0.35 * f, 0.15 * f, z), (key(t, (0, 0), (0.2, 3), (0.62, -9), (1, -8)), key(t, (0, 0), (0.2, -6), (0.62, 20), (0.72, 17), (1, 19)), 5 * f), {"r": tuple(way["r"] * 1.25 * f), "f": tuple(way["f"] * 0.3 * f), "l": tuple(way["l"] * 0.3 * f)}, swing=(0.5 * f, 0.2 * f), light=(1, 0.2, 1, 0.1, 0.35, 0.0)[min(i, 5)], red=(1, 0.2, 1, 0.3, 0.2, 0.08)[min(i, 5)], burn=key(t, (0, 0), (1, 0.36)), nozzle=-14 * f, drop=0.4 * f)
        if t > 0.2:
            for n, to, spin, lie in (("f", (1.95, -1.70, 0.22), 14, 88), ("l", (-2.0, 1.95, 0.22), 168, 84)):
                del r.aims[n]; r.set(n + ".a", rot=walker.about((-way[n].y, way[n].x, 0), 35 * f)); knee = r.rest[n + ".b"]
                turn = walker.about((0, 0, 1), spin * f) @ walker.about((0, 1, 0), lie * f); at = knee.lerp(Vector(to), f); sole = r.rest[n + ".c"]
                low = min((turn @ (Vector((sole.x + 0.54 * math.cos(a), sole.y + 0.54 * math.sin(a), 0)) - knee)).z for a in range(7)); at.z = max(at.z, 0.02 - low)
                r.put(n + ".b", tuple(at), turn)
        r.solve()
    return r, [("idle", 3, 3, True, idle), ("walk", 8, 10, True, walk), ("hit", 1, 8, False, hit), ("b:attack", (0.12, 0.23, 0.35, 0.45, 0.62, 0.86), 8, False, attack), ("b:low", 3, 8, False, low), ("b:burst", 1, 8, False, burst), ("c:die", 6, 9, False, die), ("c:jet", (0.20, 0.38, 0.45, 0.60, 0.85), 8, False, jet)], {"size": 0.69, "quality": 80, "least": 76, "bytes": 2_900_000, "spans": {"die": (0.15, 1)}, "keys": {"walk": {"metres": 1.6}}}


# ---------------------------------------------------------------- running

MACHINES = {"courier": courier, "raker": raker, "compactor": compactor, "lamprey": lamprey, "tracker": tracker, "van": van, "foreman": foreman, "pumpsix": pumpsix}

encode = kit.encode = getattr(kit, "encode", kit.webp)


def fitted(pixels, path, quality, limit, least=50):
    """The best quality down to `least` that keeps the file under `limit` bytes."""
    q = quality
    while encode(pixels, path, q) or (size := os.path.getsize(path)) > limit and q > least: q = max(least, q - max(2, round(45 * (1 - limit / size))))
    print(f"{path} quality {q}", flush=True)


FACINGS = (1, 0, 7, 6, 5, 4, 3, 2)
SHARED = {"run": "walk", "cast": "attack", "shoot": "attack", "special": "attack"}


def when(name, i, n, first=0.0, last=1.0):
    """Time of a frame, from `first` to `last`, or the one that is written. The contact of `attack` is at 0.45 and falls exactly on a frame."""
    if isinstance(n, tuple): return n[i]
    if name != "attack": return first + (last - first) * i / max(1, n - 1) if n > 1 else 0.0
    c = int(0.45 * n); return first + (0.45 - first) * i / c if i <= c else 0.45 + (last - 0.45) * (i - c) / (n - 1 - c)


def skyline(sizes, order, W, gap=2):
    line, at, H = [(0, 0, W)], [None] * len(sizes), 0
    for i in order:
        w, h = sizes[i][0] + gap, sizes[i][1] + gap; spot = None
        for j in range(len(line)):
            x, y, k, left = line[j][0], 0, j, w
            if x + w > W: break
            while left > 0: y = max(y, line[k][1]); left -= line[k][2]; k += 1
            if spot is None or (y, x) < spot: spot = (y, x)
        y, x = spot; at[i] = (x, y); H = max(H, y + h - gap); new = [(x, y + h, w)]
        for sx, sy, sw in line:
            if sx < x: new.append((sx, sy, min(sw, x - sx)))
            if sx + sw > x + w: new.append((max(sx, x + w), sy, sx + sw - max(sx, x + w)))
        line = []
        for seg in sorted(new):
            if line and line[-1][1] == seg[1] and line[-1][0] + line[-1][2] == seg[0]: line[-1] = (line[-1][0], seg[1], line[-1][2] + seg[2])
            else: line.append(seg)
    return H, at


def tight(sizes, limit=4096, tries=1200, plain=kit.pack):
    """As `kit.pack`, but tries many orders at full width, so that a sheet can be filled to nine tenths."""
    dice = random.Random(7); keys = (lambda s: -s[1], lambda s: -s[0], lambda s: -s[0] * s[1], lambda s: -max(s)); best = None
    try: best = plain(sizes, limit)
    except ValueError: pass
    for t in range(tries if max(w for w, _ in sizes) + 2 <= limit else 0):
        loose = t // 4 / tries; H, at = skyline(sizes, sorted(range(len(sizes)), key=lambda i: keys[t % 4](sizes[i]) * (1 + loose * dice.uniform(-1, 1))), limit); H += H % 2
        if H <= limit and (best is None or limit * H < best[0] * best[1]): best = (limit, H, at)
    return best or plain(sizes, limit)


def render(name, draft=False, into="art/beasts"):
    """`van` draws all sheets, `van_a` the first, `van_b` the one that holds the animations named `b:...`, and so on."""
    name, _, only = name.partition("_")
    kit.reset(samples=10 if draft else 64); (kit.ROOT / into).mkdir(parents=True, exist_ok=True)
    r, anims, look = MACHINES[name](); extra = look.pop("keys", {}); spans = look.pop("spans", {}); r.root.scale = (look.pop("size", 1.0),) * 3
    kit.DIRS = FACINGS[:look.pop("facings", 5)]; most, least = look.pop("bytes", 1_000_000), look.pop("least", 50); kit.webp = encode if draft else lambda pixels, path, q=84: fitted(pixels, path, q, most, least)
    kit.pack = tight; sheets, full_up = {}, []; drawn = {a.rpartition(":")[2] for a, *_ in anims}
    for a, times, fps, loop, pose in anims:
        part, _, a = a.rpartition(":"); n = len(times) if isinstance(times, tuple) else times
        if only and only != (part or "a"): continue
        full = f"{name}_{part}" if part else name
        if full not in sheets: sheets[full] = kit.Sheet(f".build/look/draft_{full}" if draft else f"{into}/{full}", **{"quality": 84, **look})
        sheet = sheets[full]; step = lambda i, a=a, n=times, pose=pose, loop=loop: pose(i / n if loop else when(a, i, n, *spans.get(a, ())), i)
        if draft and a == "idle": sheet.anim(a, r.root, 1, step)
        elif draft: sheet.anim(a, r.root, n, step, dirs=1)
        else: sheet.anim(a, r.root, n, step, fps=fps, loop=loop); sheet.anims[a] |= moment(a, times) | extra.get(a, {})
    for sheet in sheets.values():
        for new, old in SHARED.items():
            if old in sheet.anims and new not in drawn: sheet.anims[new] = dict(sheet.anims[old])
        try: sheet.save()
        except ValueError as e: full_up.append(str(e))
    if full_up: raise ValueError("; ".join(full_up))
    if not draft: blows.arrange(name, kit.ROOT / into)


def moment(name, times):
    if isinstance(times, tuple): return {"hit": round(times.index(0.45) / len(times) + 0.002, 4)} if 0.45 in times else {}
    return {"hit": blows.moment(times)} if name == "attack" else {}


if __name__ == "__main__":
    words = kit.args(); draft = "draft" in words; into = next((w[5:] for w in words if w.startswith("into=")), "art/beasts")
    failed = []
    for name in [w for w in words if w != "draft" and "=" not in w] or MACHINES:
        try: render(name, draft, into)
        except Exception: traceback.print_exc(); failed.append(name)
    if failed: sys.exit(f"failed: {' '.join(failed)}")

"""Homeward's and Underwriter's machines and the operator's helpers.

    tools/heavy blender -b --factory-startup -P forge/machines_b.py -- tote picker
    ... -- tote --look walk        one animation into .build/look/mb/
    ... -- tote=idle:0,die:6 --zoom 3   chosen frames, larger, side by side
    ... -- shiftlead --part c      only the sheet shiftlead_c
    ... --to .build/look/mb/new    into another folder, to compare before anything is replaced

An animation in "skills" has the name of a skill without its owner: the client plays `quota` for `shiftlead_quota`.
"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import bpy, bmesh
import numpy as np
import homeward, kit
from kit import ball, box, cyl, lathe, paint, pipe, prism, rgb, weather
from mathutils import Euler, Matrix, Vector

TAU = 2 * math.pi


# ---------------------------------------------------------------- small mathematics

def M(x=0, y=0, z=0, rx=0, ry=0, rz=0):
    """Place and turn, degrees. `ry` > 0 tips forwards, `rx` > 0 rolls to the machine's right, `rz` > 0 turns left."""
    return Matrix.Translation((x, y, z)) @ Euler([math.radians(a) for a in (rx, ry, rz)]).to_matrix().to_4x4()


def ease(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)


def key(t, *keys):
    """Smooth value at t among (time, value) keys; values are numbers or tuples."""
    if t <= keys[0][0]: return keys[0][1]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if t <= b:
            k = ease((t - a) / (b - a))
            return tuple(p + (q - p) * k for p, q in zip(u, v)) if isinstance(u, tuple) else u + (v - u) * k
    return keys[-1][1]


def elbow(a, c, l1, l2, pole):
    """Where the middle joint of two links lies, bent towards `pole`. Pulls `c` in when it is out of reach."""
    a, c = Vector(a), Vector(c); d = c - a; n = max(1e-5, d.length); reach = (l1 + l2) * 0.995
    if n > reach: c = a + d * (reach / n); d = c - a; n = reach
    n = max(n, abs(l1 - l2) * 1.01); u = d.normalized(); p = Vector(pole); p -= u * p.dot(u); p.normalize()
    x = (l1 * l1 - l2 * l2 + n * n) / (2 * n); return a + u * x + p * math.sqrt(max(0, l1 * l1 - x * x)), c


def along(a, b, side=(0, 1, 0)):
    """A frame at `a` whose +X looks at `b`."""
    a, b = Vector(a), Vector(b); x = (b - a).normalized(); y = Vector(side); y -= x * y.dot(x)
    if y.length < 1e-3: y = Vector((1, 0, 0)) - x * x.x
    y.normalize(); z = x.cross(y); m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = a; return m


def facing(n, at=(0, 0, 0)):
    """Turns flat things (drawn in xy) to look along `n`, upright."""
    n = Vector(n).normalized(); up = Vector((0, 0, 1)) if abs(n.z) < 0.95 else Vector((-1, 0, 0)); r = up.cross(n).normalized()
    m = Matrix((r, n.cross(r), n)).transposed().to_4x4(); m.translation = at; return m


LAY = Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))  # what stands on z lies along +X


# ---------------------------------------------------------------- shapes

def mv(m, *objs):
    for o in flat(objs): o.matrix_world = m @ o.matrix_basis
    return flat(objs)


def flat(objs):
    out = []
    for o in objs: out += flat(o) if isinstance(o, (list, tuple)) else [o]
    return out


def shell(size, at=(0, 0, 0), r=0.04, mat=None, rot=(0, 0, 0), taper=(1, 1), seg=4):
    """A moulded box; `taper` scales its top."""
    def build(bm):
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            k = taper if v.co.z > 0 else (1, 1); v.co = Vector((v.co.x * size[0] * k[0], v.co.y * size[1] * k[1], (v.co.z + 0.5) * size[2]))
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(r, min(size) * 0.48), segments=seg, affect="EDGES", profile=0.5)
    return kit._done(kit._bm("shell", build), at, rot, mat, 50)


def loft(rings, mat=None, power=2.6, seg=28, angle=50):
    """A skin over rings (z, rx, ry[, cx, cy]). `power` 2 is round, 6 is a rounded box."""
    v, f = [], []
    for ring in rings:
        z, rx, ry, cx, cy = (*ring, 0, 0)[:5]
        for i in range(seg):
            a = TAU * i / seg; c, s = math.cos(a), math.sin(a)
            v.append((cx + rx * math.copysign(abs(c) ** (2 / power), c), cy + ry * math.copysign(abs(s) ** (2 / power), s), z))
    for j in range(len(rings) - 1): f += [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for i in range(seg)]
    f += [tuple(range(seg))[::-1], tuple(range((len(rings) - 1) * seg, len(rings) * seg))]
    o = kit._mesh("loft", v, f, mat); kit._smooth(o.data, angle); return o


def limb(length, r1, r2, mat, power=2.6, flatten=1.0, belly=1.15, inset=0.0):
    """A cover along +X from 0 to `length`."""
    a, b = inset, length - inset; k = lambda t, r: (a + (b - a) * t, r, r * flatten)
    return mv(LAY, loft([k(0, r1 * 0.7), k(0.04, r1), k(0.3, (r1 * 0.65 + r2 * 0.35) * belly), k(0.96, r2), k(1, r2 * 0.7)], mat, power))[0]


def rod(a, b, r, mat, seg=14):
    """A straight bar between two points."""
    a, b = Vector(a), Vector(b); o = cyl(r, (b - a).length, mat=mat, seg=seg, bevel=min(0.004, r * 0.3)); mv(along(a, b) @ LAY, o); return o


def disc(r, w, at, axis, mat, seg=24, bevel=0.006):
    """A drum centred at `at` with its axle along `axis`."""
    o = cyl(r, w, (0, 0, -w / 2), mat=mat, seg=seg, bevel=bevel); mv(facing(axis, at), o); return o


def bolts(points, axis, r, mat): return [disc(r, r * 0.9, p, axis, mat, 6, 0) for p in points]


def louvre(w, h, n, at, axis, mat, depth=0.02):
    """Slats on a face."""
    return mv(facing(axis, at), [box((w, h / n * 0.5, depth), (0, -h / 2 + h * (i + 0.5) / n, -depth * 0.4), (28, 0, 0), 0.002, mat) for i in range(n)])


BARS = {"8": "tmbTBLRlr", "0": "tbTBLRlr", "H": "mLRlr", "1": "c", "-": "m"}


def label(text, size, at, axis, mat):
    """Stencilled marks made of bars. The set `8 0 H 1 -` reads the same in a mirrored picture."""
    h, w, t = size * 0.72, size * 0.40, size * 0.13; step = {c: size * (0.34 if c in "1-" else 0.56) for c in BARS}; x = -sum(step[c] for c in text) / 2; out = []
    for c in text:
        m = x + step[c] / 2; x += step[c]; k = 0.6 if c == "-" else 1
        for b, cx, cy, bw, bh in (("t", 0, h / 2, w * 0.7, t), ("m", 0, 0, w * 0.7 * k, t), ("b", 0, -h / 2, w * 0.7, t), ("L", -w / 2, h / 4, t, h * 0.42), ("R", w / 2, h / 4, t, h * 0.42), ("l", -w / 2, -h / 4, t, h * 0.42), ("r", w / 2, -h / 4, t, h * 0.42), ("c", 0, 0, t, h)):
            if b in BARS[c]: out.append(box((bw, bh, 0.003), (m + cx, cy, 0), bevel=0, mat=mat))
    return mv(facing(axis, at), out)


def plate(w, h, at, axis, mat, thick=0.008, bevel=0.003, spin=0): return mv(facing(axis, at) @ M(rz=spin), box((w, h, thick), (0, 0, -thick * 0.4), bevel=bevel, mat=mat))[0]


def barcode(w, h, at, axis, paper, ink, seed=0):
    rnd = random.Random(seed); out = [plate(w, h, at, axis, paper, 0.006)]; x = -w * 0.4; f = facing(axis, at)
    while x < w * 0.38:
        b = w * rnd.choice((0.03, 0.05, 0.08)); out += mv(f, box((b, h * 0.55, 0.004), (x + b / 2, h * 0.1, 0.002), bevel=0, mat=ink)); x += b + w * rnd.choice((0.03, 0.05))
    out += mv(f, box((w * 0.6, h * 0.09, 0.004), (0, -h * 0.32, 0.002), bevel=0, mat=ink)); return out


def sticker(w, h, at, axis, paper, ink, seed=0, spin=0):
    """A label with one side torn off."""
    rnd = random.Random(seed); keep = rnd.uniform(0.35, 0.75); edge = [(w * (keep - 0.5) + w * rnd.uniform(-0.14, 0.16), -h / 2 + h * i / 5) for i in range(6)]; f = facing(axis, at) @ M(rz=spin)
    out = mv(f, prism([(-w / 2, -h / 2), *edge, (-w / 2, h / 2)], 0.003, bevel=0, mat=paper))
    return out + mv(f, [box((w * keep * k, h * 0.10, 0.002), (-w / 2 + w * keep * k / 2 + w * 0.06, h * y, 0.003), bevel=0, mat=ink) for y, k in ((0.24, 0.62), (0.02, 0.45), (-0.22, 0.55))])


def settle(m, lo, hi, kind="salt"):
    """Dust that thickens along a part's own +X, from `lo` to `hi` metres."""
    t = kit.Tree(m); p = kit.principled(m); at = t.node("TexCoord", 3); n = t.noise(at, 11.0, 4.0); mask = t.mul(t.ramp(t.math("ADD", t.xyz(at, 0), t.mul(t.math("SUBTRACT", n, 0.5), (hi - lo) * 1.6)), lo, hi), 0.82)
    a, b = kit.OVER[kind]; t.put(p.inputs["Base Color"], t.mix(mask, t.source(p.inputs["Base Color"]), t.mix(t.noise(at, 40.0), (*(v * 0.75 for v in a), 1), (*(v * 0.8 for v in b), 1)))); return m


def scuff(m, amount, scale=1.0):
    """Dark strokes where things have rubbed past."""
    t = kit.Tree(m); p = kit.principled(m); at = t.node("TexCoord", 3); c = t.source(p.inputs["Base Color"])
    for turn, seed in ((0.5, 0.0), (-0.9, 4.0)):
        n = t.noise(t.node("Mapping", Vector=at, Rotation=(turn, turn * 0.7, turn), Scale=(2.2 * scale, 26 * scale, 26 * scale), Location=(seed, 0, 0)), 1.0, 2.0); where = t.noise(at, 3.1 * scale + seed * 0.1, 2.0)
        c = t.mix(t.mul(t.mul(t.ramp(n, 0.62, 0.68), t.ramp(where, 0.62 - 0.25 * amount, 0.72)), 0.75), c, (0.045, 0.043, 0.040, 1))
    t.put(p.inputs["Base Color"], c); return m


def wheel(r, w, tyre, hub, spokes=5, bolt=None):
    """Stands at the origin, axle along y."""
    out = [mv(facing((0, 1, 0)), lathe([(r * 0.62, -w / 2), (r * 0.93, -w / 2), (r, -w * 0.3), (r, w * 0.3), (r * 0.93, w / 2), (r * 0.62, w / 2)], mat=tyre, seg=28))[0], disc(r * 0.64, w * 0.7, (0, 0, 0), (0, 1, 0), hub, 20)]
    for i in range(spokes):
        a = TAU * i / spokes
        for s in (-1, 1): out.append(box((r * 0.5, w * 0.12, r * 0.16), (0, 0, 0), mat=bolt or tyre, bevel=0.002)); mv(Matrix.Rotation(a, 4, "Y") @ Matrix.Translation((r * 0.34, s * w * 0.38, -r * 0.08)), out[-1])
    return out


def stripes(name, a, b, width=0.05, tilt=1.0, **dirt):
    """Slanted bands of two colours, in object space."""
    m = paint(name, a, vary=0); t = kit.Tree(m); at = t.node("TexCoord", 3)
    v = t.math("ADD", t.math("ADD", t.xyz(at, 0), t.xyz(at, 1)), t.mul(t.xyz(at, 2), tilt)); w = t.math("PINGPONG", v, width)
    t.put(kit.principled(m).inputs["Base Color"], t.mix(t.math("GREATER_THAN", w, width / 2), (*a, 1), (*b, 1)))
    if dirt: weather(m, **dirt)
    return m


# ---------------------------------------------------------------- rig

def slab(points, w, mat, bevel=0.004, y=0.0): return mv(facing((0, -1, 0), (0, y + w / 2, 0)), prism(points, w, bevel=bevel, mat=mat))[0]


def ring(radius, r, mat, at=(0, 0, 0), axis=(0, 0, 1), seg=40):
    o = lathe([(radius + r * math.cos(a), r * math.sin(a)) for a in [TAU * i / 10 for i in range(11)]], mat=mat, seg=seg); mv(facing(axis, at), o); return o


class Rig:
    """Parts under one root. Poses place every part in the machine's own space, metres, foot at the origin, facing +X."""

    def __init__(self, scale=1.0):
        self.scale, self.o, self.lamps = scale, {}, {}
        self.root = bpy.data.objects.new("root", None); bpy.context.scene.collection.objects.link(self.root); self.root.scale = (scale,) * 3

    def part(self, name, *objs):
        o = kit.join(flat(objs), name); o.parent = self.root; self.o[name] = o; return o

    def lamp(self, name, color, *objs):
        """A part whose light can change."""
        o = self.part(name, *objs); self.lamps[name] = color; self.glow(name, 1); return o

    def glow(self, name, level):
        for n in [n for n in self.lamps if n == name or n.startswith(name + ".")]: self.o[n].data.materials[0] = lit(self.lamps[n], level); self.o[n].active_material_index = 0

    def put(self, name, m, *more):
        self.o[name].matrix_basis = m
        for n in more: self.o[n].matrix_basis = m

    def seg(self, name, a, b, side=(0, 1, 0)): self.put(name, along(a, b, side))

    def hose(self, name, n, r, mat):
        o = pipe([(i * 0.1, 0, 0) for i in range(n)], r, mat, seg=6); o.parent = self.root; self.o[name] = o

    def bend(self, name, *points):
        for b, p in zip(self.o[name].data.splines[0].bezier_points, points): b.co = p; b.handle_left_type = b.handle_right_type = "AUTO"

    def strip(self, name, length, width, mat, ink=None, rows=44, seed=0):
        """A sheet of cloth, or of printed paper when `ink` is given. `hang` places it."""
        rnd = random.Random(seed); cols = (-0.5, -0.38, -0.20, -0.04, 0.12, 0.26, 0.40, 0.5); n = len(cols); step = length / rows
        torn = [rnd.uniform(-0.6, 0.6) * step * 3 for _ in cols]
        v = [(i * step + (torn[j] if i == rows else 0), c * width * (1 + 0.10 * math.sin(i * 0.31 + seed)), 0) for i in range(rows + 1) for j, c in enumerate(cols)]
        o = kit._mesh(name, v, [(i * n + j, i * n + j + 1, i * n + n + j + 1, i * n + n + j) for i in range(rows) for j in range(n - 1)], mat, smooth=40); kit.rest(o); o.parent = self.root; self.o[name] = o
        if ink:
            o.data.materials.append(ink)
            for i in range(rows):
                if i % 3 == 1 and rnd.random() < 0.80:
                    for j in range(1, 1 + rnd.randint(1, 5)): o.data.polygons[i * (n - 1) + j].material_index = 1
        q = o.modifiers.new("thick", "SOLIDIFY"); q.thickness = 0.012; self.__dict__.setdefault("cut", {})[name] = (rows, cols, width, step, torn, seed, ink is None)

    def hang(self, name, top, back, side, sway=0.0):
        """Lets a strip fall from `top` to the floor, where the rest of it drags along `back`."""
        rows, cols, width, step, torn, seed, cloth = self.cut[name]; line = fall(top, back, rows * step, rows, sway); side = Vector(side).normalized(); back = Vector(back).normalized()
        for i, q in enumerate(line):
            t = i / rows; deep = 0.085 * min(1, 4 * t) if cloth else 0.03 * t; fold = [deep * math.sin(j * 2.1 + seed * 1.7 + 1.6 * t) for j in range(len(cols))]; slant = 0.30 * math.sin(seed * 2.3 + 0.6) * t * t; wide = 0.62 + 0.75 * t if cloth else 1 - 0.10 * t
            for j, c in enumerate(cols): self.o[name].data.vertices[i * len(cols) + j].co = q + side * (c * width * wide + slant) + back * fold[j] + (line[-1] - line[-2]).normalized() * (torn[j] if i == rows else 0) + Vector((0, 0, abs(fold[j]) * 0.4))
        self.o[name].data.update()

    def show(self, on, *names):
        for n in names: self.o[n].hide_render = not on


def fall(top, back, length, n, sway=0.0):
    """Points of something soft that hangs from `top` and lies on the floor with its end."""
    top, back = Vector(top), Vector(back).normalized(); side = Vector((-back.y, back.x, 0)); h = max(0.05, top.z - 0.03); pts = []
    for i in range(n + 1):
        s = length * i / n; t = min(1.0, s / h); pts.append(Vector((top.x, top.y, max(0.03, top.z - s))) + back * (0.22 * t * t + max(0.0, s - h)) + side * (sway * t * t))
    for _ in range(max(1, n // 10)): pts = [pts[0]] + [(a + b * 2 + c) / 4 for a, b, c in zip(pts, pts[1:], pts[2:])] + [pts[-1]]
    return pts


def arm(r, name, l1, l2, w, cover, joint, cap, hand, fore=None):
    """Two links and a hand; every piece starts at its joint and runs along +X."""
    r.part(name + "_a", limb(l1, w, w * 0.8, cover, 3.2, inset=w * 0.8), disc(w * 1.2, w * 2.3, (0, 0, 0), (0, 1, 0), joint), disc(w * 0.62, w * 2.6, (0, 0, 0), (0, 1, 0), cap), disc(w * 1.05, w * 1.9, (l1, 0, 0), (0, 1, 0), joint), disc(w * 0.5, w * 2.2, (l1, 0, 0), (0, 1, 0), cap),
           box((l1 * 0.3, w * 1.9, w * 0.3), (l1 * 0.45, 0, w * 0.3), bevel=0.004, mat=joint))
    r.part(name + "_b", limb(l2, w * 0.72, w * 0.5, fore or cover, 3.0, inset=w * 0.6), rod((w * 0.5, 0, w * 0.75), (l2 * 0.72, 0, w * 0.62), w * 0.17, joint), disc(w * 0.6, w * 1.3, (l2, 0, 0), (0, 1, 0), joint))
    r.part(name + "_h", hand); r.__dict__.setdefault("arms", {})[name] = (l1, l2)


def reach(r, name, s, tip, way, pole, palm):
    """Puts the hand's tip at `tip`, pointing `way`. Returns the hand's frame."""
    l1, l2 = r.arms[name]; d = Vector(way).normalized(); s = Vector(s); e, w = elbow(s, Vector(tip) - d * palm, l1, l2, pole); side = (e - s).cross(w - e)
    side = side if side.length > 1e-4 else Vector((0, 1, 0)); side = side if side.y >= 0 else -side
    r.seg(name + "_a", s, e, side); r.seg(name + "_b", e, w, side); h = along(w, w + d, side); r.put(name + "_h", h); r.at = (s, e, w); return h


def blend(a, b, k):
    """Between two poses given as dicts of numbers and tuples."""
    k = ease(k); return {n: tuple(p + (q - p) * k for p, q in zip(a[n], b[n])) if isinstance(a[n], tuple) else a[n] + (b[n] - a[n]) * k for n in a}


def score(i, *keys):
    """The pose of frame i among (frame, pose) keys. A pose repeats what it leaves out."""
    full, last = [], {}
    for f, p in keys: last = {**last, **p}; full.append((f, last))
    if i <= full[0][0]: return dict(full[0][1])
    for (a, u), (b, v) in zip(full, full[1:]):
        if i <= b: return blend(u, v, (i - a) / (b - a))
    return dict(full[-1][1])


_lit = {}
def lit(color, level):
    """Lamp glass in five steps between dead and full."""
    q = round(min(1, max(0, level)) * 4) / 4
    if (color, q) not in _lit:
        c = rgb(color)
        if q: m = paint(f"lamp{color}{q}", tuple(v * (0.35 + 0.65 * q) for v in c), glow=q)
        else: m = paint(f"lamp{color}0", tuple(0.030 + v * 0.030 for v in c), vary=0)
        m["ao"] = 0.3; _lit[color, q] = m
    return _lit[color, q]


AMBER, WHITE, GREEN, RED = "#ff9226", "#eef4ff", "#58ccb6", "#ff3b2f"


class Homeward:
    """Aged plastic and aluminium, kept at four degrees."""
    def __init__(self, k=1.0, frost=0.30):
        dirt = dict(streaks=0.35, grime=0.58, wear=0.6, frost=frost, scale=k)
        self.shell = paint("c_shell", rgb("#938b78")); weather(self.shell, **dirt)
        self.ochre = paint("c_ochre", rgb("#7f5b2a")); weather(self.ochre, **{**dirt, "frost": frost * 0.8})
        self.alu = paint("c_alu", rgb("#84868a"), metal=1); weather(self.alu, grime=0.45, wear=0.2, frost=frost * 0.6, scale=k)
        self.dark = paint("c_dark", rgb("#3b3936")); weather(self.dark, wear=0.35, frost=frost * 0.4, scale=k)
        self.rubber = paint("c_rubber", rgb("#2d2c2a")); weather(self.rubber, dust=0.25, frost=frost * 0.4, scale=k)
        self.paper = paint("c_paper", rgb("#bdb7a6")); weather(self.paper, grime=0.2)
        self.ink = paint("c_ink", rgb("#2b2927"), vary=0)
        self.card = paint("c_card", rgb("#86653f")); weather(self.card, grime=0.4, wet=0.4, frost=0.2)
        self.tape = paint("c_tape", rgb("#a88a55"), vary=0.05)
        self.steel = paint("c_steel", rgb("#9da0a2"), metal=1, vary=0.05)
        self.hazard = stripes("c_hazard", rgb("#8f6626"), rgb("#2e2c29"), 0.07 / k, grime=0.4, wear=0.3, frost=frost * 0.4, scale=k)


class Foreman(Homeward):
    """The oldest machine of the hall: paint gone at every edge, frost where it is never touched, oil below."""
    def __init__(self, k=1.0):
        super().__init__(k, 0.55)
        for n, color, wear in (("shell", "#45484a", 0.95), ("ochre", "#c99015", 0.8), ("white", "#a3a29a", 0.85), ("alu", "#5c5e61", 0.4)):
            m = paint(f"o_{n}", rgb(color), metal=1 if n == "alu" else 0, vary=0.18); old = n == "ochre"; weather(m, rust=0.43 if old else 0.35, wear=wear, streaks=0.7 if old else 0.5, soot=0.6 if old else 0.45, grime=0.7 if old else 0.6, frost=0.12 if n == "ochre" else 0.45, scale=k)
            if n != "alu": scuff(m, 0.8, k)
            setattr(self, n, m)
        self.hazard = stripes("o_hazard", rgb("#c99015"), rgb("#232120"), 0.07 / k, grime=0.6, wear=0.7, frost=0.3, scale=k)


class Underwriter:
    """Matt white and graphite, long in the field."""
    def __init__(self, k=1.0):
        self.k = k; self.white, self.graphite, self.steel = (self.coat(n) for n in ("white", "graphite", "steel"))
        self.bone = paint("u_bone", rgb("#8d8f8d"), vary=0.05); weather(self.bone, grime=0.55, wear=0.4, streaks=0.25, scale=k)
        self.black = paint("u_black", rgb("#27282b"), vary=0.05); weather(self.black, salt=0.12, scale=k)
        self.ink = paint("u_ink", rgb("#2b2b2d"), vary=0); self.paper = paint("u_paper", rgb("#a39a80"), vary=0.05); weather(self.paper, grime=0.5); self.paper2 = paint("u_paper2", rgb("#8a6f35"), vary=0.05); weather(self.paper2, grime=0.5)
        self.red = paint("u_red", rgb("#5c1f1c")); weather(self.red, grime=0.4, wear=0.3, scale=k)

    def coat(self, name, dust=None):
        """`dust` (from, to) in metres makes a copy for a part near the ground."""
        k, tag = self.k, f"u_{name}{dust or ''}"
        if name == "white": m = paint(tag, rgb("#b2b3ae"), vary=0.10); weather(m, grime=0.62, wear=0.5, salt=0.14, streaks=0.32, scale=k); scuff(m, 0.8, k)
        elif name == "graphite": m = paint(tag, rgb("#3b3d42")); weather(m, wear=0.55, grime=0.3, salt=0.16, scale=k)
        else: m = paint(tag, rgb("#8f9498"), metal=1, vary=0.05); weather(m, grime=0.45, rust=0.12, scale=k)
        return settle(m, *dust) if dust else m


class Final(Underwriter):
    """The same firm after eleven years under the Choir: dark steel, bare at the edges, hung with what it collected."""
    def __init__(self, k=1.0):
        super().__init__(k); self.bone = self.coat("bone")
        self.cloth = [paint(f"f_cloth{i}", rgb(c), vary=0.25) for i, c in enumerate(("#222123", "#3a2c20", "#3d1511", "#2b3036"))]; self.sheet = paint("f_sheet", rgb("#857a62"), vary=0.30)
        for m in (*self.cloth, self.sheet): weather(m, space="rest", grime=0.30 if m is self.sheet else 0.10, soot=0.45, mud=0.08, scale=k)

    def coat(self, name, dust=None):
        k, tag = self.k, f"f_{name}{dust or ''}"
        if name == "white": m = paint(tag, rgb("#3d3f43"), vary=0.16); weather(m, wear=0.85, grime=0.55, rust=0.30, streaks=0.35, soot=0.25, scale=k); scuff(m, 0.7, k)
        elif name == "bone": m = paint(tag, rgb("#56524a"), vary=0.16); weather(m, wear=0.7, grime=0.6, rust=0.25, streaks=0.4, scale=k)
        elif name == "graphite": m = paint(tag, rgb("#1f2023")); weather(m, wear=0.6, grime=0.3, rust=0.15, scale=k)
        else: m = paint(tag, rgb("#8f9498"), metal=1, vary=0.05); weather(m, grime=0.55, rust=0.30, scale=k)
        return settle(m, *dust, kind="mud") if dust else m


# ---------------------------------------------------------------- tote

def tote():
    r, c = Rig(), Homeward(1.6); L, W = 0.62, 0.46; amber = paint("c_mark", rgb("#c98330")); weather(amber, wear=0.6, grime=0.45, frost=0.12, scale=1.6)
    crate = paint("c_crate", rgb("#4b4a45")); weather(crate, wear=0.45, grime=0.6, frost=0.10, scale=1.1); lid = paint("c_lid", rgb("#5a4526")); weather(lid, wear=0.45, grime=0.65, frost=0.05, scale=1.1)
    def bin_wall(length, h, holes):
        w = [shell((length, 0.022, h), (0, 0, 0), 0.008, crate), box((length + 0.03, 0.050, 0.040), (0, 0.006, h - 0.035), bevel=0.010, mat=crate), box((length + 0.01, 0.030, 0.018), (0, 0.012, 0.012), bevel=0.005, mat=crate)]
        w += [box((0.026, 0.020, h - 0.05), (x * length, 0.016, 0.01), bevel=0.006, mat=crate) for x in (-0.46, 0.46)]
        if holes: w.append(box((0.13, 0.012, 0.035), (0, 0.016, h - 0.10), bevel=0.005, mat=c.ink))
        return w
    r.part("base", shell((L, W, 0.10), (0, 0, 0.115), 0.04, c.shell), box((L + 0.05, W + 0.02, 0.045), (0, 0, 0.09), bevel=0.02, mat=c.rubber), box((L - 0.1, W - 0.16, 0.05), (0, 0, 0.05), mat=c.dark),
           box((0.03, 0.36, 0.055), (L / 2 - 0.012, 0, 0.142), bevel=0.012, mat=c.ink), box((0.03, 0.30, 0.05), (-L / 2 + 0.012, 0, 0.14), bevel=0.01, mat=c.dark),
           [shell((0.16, 0.045, 0.06), (x, y, 0.10), 0.02, c.shell) for x in (-0.2, 0.2) for y in (-W / 2, W / 2)],
           bolts([(x, y, 0.216) for x in (-0.28, 0.28) for y in (-0.19, 0.19)], (0, 0, 1), 0.010, c.steel), cyl(0.022, 0.05, (-0.27, 0.17, 0.20), mat=c.dark))
    for i, (y, s) in enumerate(((W / 2 - 0.045, 1), (-W / 2 + 0.045, -1))): r.part(f"side{i}", mv(M(rz=0 if s > 0 else 180), bin_wall(0.55, 0.25, True)), barcode(0.12, 0.09, (0.17 * s, 0.026 * s, 0.10), (0, s, 0), c.paper, c.ink, i), mv(facing((0, s, 0), (-0.166 * s, 0.022 * s, 0.112)), [box((0.182, 0.196, 0.006), bevel=0.002, mat=c.dark), [prism(ring, 0.010, bevel=0, mat=amber) for ring in homeward.shapes(0.162)]]))
    for i, (x, s) in enumerate(((L / 2 - 0.045, 1), (-L / 2 + 0.045, -1))): r.part(f"end{i}", mv(M(rz=-90 * s), bin_wall(0.38, 0.25, False)), label("808", 0.085, (0.030 * s, 0, 0.11), (s, 0, 0), c.ink))
    r.part("floor", box((0.54, 0.38, 0.02), (0, 0, 0.0), mat=c.dark), shell((0.16, 0.12, 0.05), (0.08, 0, 0.02), 0.01, c.alu))
    for i, s in enumerate((1, -1)):
        teeth = [(-0.29, 0), (0.29, 0)] + [(0.29 - 0.58 * k / 6, -0.205 - (0.028 if (k + i) % 2 else 0)) for k in range(7)]
        r.part(f"flap{i}", prism([(x, y * s) for x, y in (teeth if s > 0 else teeth)], 0.016, bevel=0.004, mat=lid), box((0.46, 0.125, 0.010), (0, -s * 0.095, 0.010), bevel=0.012, mat=lid), box((0.10, 0.030, 0.014), (0.12 * s, -s * 0.10, 0.018), bevel=0.004, mat=c.dark), [rod((x, 0, 0.0), (x + 0.10, 0, 0.0), 0.012, c.steel, 8) for x in (-0.24, 0.14)])
    r.part("parcel0", box((0.20, 0.24, 0.17), (0, 0, 0), bevel=0.006, mat=c.card), box((0.205, 0.045, 0.172), (0, 0, 0), bevel=0.004, mat=c.tape))
    r.part("parcel1", box((0.22, 0.16, 0.14), (0, 0, 0), bevel=0.006, mat=c.card), box((0.045, 0.165, 0.142), (0, 0, 0), bevel=0.004, mat=c.tape), barcode(0.10, 0.07, (0.06, 0, 0.142), (0, 0, 1), c.paper, c.ink, 5))
    for i in range(4): r.part(f"wheel{i}", wheel(0.088, 0.06, c.rubber, c.alu, 4, c.steel))
    r.hose("whip", 3, 0.008, c.dark)
    r.lamp("eye", AMBER, box((0.02, 0.30, 0.034), (L / 2 + 0.006, 0, 0.153), bevel=0.008)); r.lamp("tail", "#ff7a26", [box((0.015, 0.06, 0.03), (-L / 2 - 0.002, y, 0.15), bevel=0.005) for y in (-0.12, 0.12)])
    r.lamp("tip", AMBER, cyl(0.017, 0.045, (0, 0, -0.01))); r.lamp("core", "#ffd08a", shell((0.30, 0.22, 0.06), (0, 0, 0.022), 0.02))
    dig = [(0.2, 0.215), (0.2, -0.215), (-0.2, 0.215), (-0.2, -0.215)]

    def pose(b, flaps=(14, 20), roll=0.0, eye=1.0, core=0.0, walls=0.0, whip=(0, 0), parcels=None, wheels=None, tail=1.0):
        r.put("base", b, "eye", "tail"); r.put("floor", b @ M(z=0.215), "core")
        for i, s in enumerate((1, -1)):
            w = b @ M(y=s * (W / 2 - 0.045), z=0.215, rx=-s * (5 + walls)); r.put(f"side{i}", w); r.put(f"flap{i}", w @ M(z=0.255, rx=s * (5 - flaps[i])))
            r.put(f"end{i}", b @ M(x=s * (L / 2 - 0.045), z=0.215, ry=s * (4 + walls)))
        ps = parcels or (b @ M(-0.11, 0.0, 0.235, 4, -5, 8), b @ M(0.12, -0.03, 0.235, -7, 6, -12)); r.put("parcel0", ps[0]); r.put("parcel1", ps[1])
        for i, (x, y) in enumerate(dig):
            p = b @ Vector((x, y, 0.088)); r.put(f"wheel{i}", wheels[i] if wheels else M(p.x, p.y, max(0.088, p.z - 0.02)) @ Matrix.Rotation(roll, 4, "Y"))
        a = b @ Vector((-0.27, 0.17, 0.24)); up = b.to_3x3() @ Vector((0, 0, 1)); tip = a + up * 0.42 + Vector((whip[0], whip[1], -0.4 * (whip[0] ** 2 + whip[1] ** 2)))
        r.bend("whip", a, a + up * 0.22 + Vector((whip[0], whip[1], 0)) * 0.3, tip); r.put("tip", Matrix.Translation(tip)); r.glow("eye", eye); r.glow("tip", eye); r.glow("tail", tail); r.show(core > 0, "core"); r.glow("core", core)

    def idle(i): t = i / 6 * TAU; pose(M(z=0.006 * math.sin(t), ry=1.2 * math.sin(t)), (3 + 3 * math.sin(t), 4 - 3 * math.sin(t + 1)), eye=1 if i != 4 else 0.5, whip=(0.03 * math.sin(t), 0.02))
    def walk(i): t = i / 8 * TAU; pose(M(z=0.010 * abs(math.sin(t)), ry=2.5 * math.sin(2 * t), rx=2.5 * math.sin(t)), (3 + 9 * abs(math.sin(t)), 3 + 9 * abs(math.cos(t))), roll=i / 8 * TAU / 4 * 2, whip=(-0.10 + 0.03 * math.sin(2 * t), 0.03 * math.sin(t)))
    def attack(i):
        x, tip, z, f = key(i, (0, (-0.05, -4, 0.0, 14)), (2, (-0.17, -17, 0.03, 58)), (3, (-0.20, -21, 0.04, 80)), (4, (0.26, 9, 0.05, 44)), (5, (0.36, 13, 0.03, 0)), (6, (0.20, 3, 0.0, 6)), (8, (0, 0, 0, 4)))
        e = math.copysign(0.2, tip); pose(M(x + e, 0, 0.088 + z * 0.5, ry=tip) @ M(-e, 0, -0.088), (f, f), roll=x * 11, eye=1, core=(0.5, 0.75, 1, 1, 0.75, 0, 0, 0)[i], whip=((0.05, 0.10, 0.14, -0.2, -0.12, 0.16, 0.06, 0)[i], 0), tail=1)
    def hit(i): k = (1, 0.7, 0.25)[i]; pose(M(-0.08 * k, 0, 0.03 * k, rx=11 * k, ry=-9 * k), (42 * k + 4, 55 * k + 4), eye=(0.25, 1, 0.5)[i], whip=(0.18 * k, 0.12 * k))
    def special(i):
        k = i / 5; w = (3, -4, 4, -5, 5, 0)[i]; pose(M(z=0.015 * i * 0.6, rx=w, ry=-w * 0.5), (10 + 92 * k, 14 + 92 * k), eye=(1, 0.25, 1, 0.25, 1, 1)[i], core=(0.25, 0.5, 0.5, 0.75, 1, 1)[i], walls=9 * k, whip=(0.02 * w, 0.03 * w), tail=(0, 1, 0, 1, 1, 1)[i])
    def die(i):
        k = ease(i / 5); up = math.sin(min(1, i / 4) * math.pi)
        b = M(0.02, 0.02, -0.035 * k + 0.05 * up, rx=-6 * k, ry=7 * k); ps = [M(-0.11 - 0.33 * k, 0.05 + 0.24 * k, 0.235 - 0.235 * k + 0.42 * up, 60 * up, 80 * up, 8 + 50 * k), M(0.12 + 0.36 * k, -0.03 - 0.25 * k, 0.235 - 0.235 * k + 0.36 * up, -70 * up + 90 * k, 50 * up, -12 - 60 * k)]
        if k > 0.6: ps[1] = ps[1] @ M(y=0, z=0)
        ws = [M(x + 0.03 * k * (1 if x > 0 else -1), y + (0.09 * k if y > 0 else -0.10 * k), 0.088 - 0.055 * k, rx=(72 if y > 0 else -72) * k) for x, y in dig]
        ws[1] = M(0.2 + 0.36 * k, -0.215 + 0.52 * k, 0.088 - 0.058 * k, rx=-86 * k, rz=60 * k); pose(b, (30 + 120 * k, 40 + 95 * k), eye=(1, 1, 0.5, 0.25, 0, 0, 0)[i], core=(1, 1, 0.5, 0, 0, 0, 0)[i], walls=(10, 42, 66, 72, 76, 78, 78)[i], whip=(-0.10 * k, 0.22 * k), parcels=ps, wheels=ws, tail=1 if i < 2 else 0)
    return r, dict(idle=(6, 6, True, idle), walk=(8, 14, True, walk), attack=(8, 10, False, attack), hit=(3, 12, False, hit), special=(6, 8, False, special), die=(7, 12, False, die)), {}


# ---------------------------------------------------------------- picker

def picker():
    r, c = Rig(), Homeward(1.1); H = 2.02; PALM = 0.40
    r.part("base", shell((0.88, 0.68, 0.22), (0, 0, 0.11), 0.10, c.shell), shell((0.94, 0.74, 0.075), (0, 0, 0.085), 0.035, c.rubber), box((0.70, 0.05, 0.05), (0.02, 0.325, 0.215), bevel=0.02, mat=c.ochre), box((0.70, 0.05, 0.05), (0.02, -0.325, 0.215), bevel=0.02, mat=c.ochre),
           [disc(0.095, 0.07, (x, y, 0.095), (0, 1, 0), c.rubber) for x in (-0.28, 0.28) for y in (-0.30, 0.30)], box((0.03, 0.44, 0.07), (0.43, 0, 0.185), bevel=0.02, mat=c.ink),
           shell((0.28, 0.52, 0.46), (-0.27, 0, 0.30), 0.06, c.shell), louvre(0.36, 0.20, 5, (-0.415, 0, 0.58), (-1, 0, 0), c.dark), box((0.29, 0.53, 0.05), (-0.27, 0, 0.36), bevel=0.02, mat=c.ochre), shell((0.30, 0.42, 0.14), (0.09, 0, 0.30), 0.03, c.dark),
           barcode(0.16, 0.10, (-0.27, 0.262, 0.60), (0, 1, 0), c.paper, c.ink, 3), barcode(0.16, 0.10, (-0.27, -0.262, 0.60), (0, -1, 0), c.paper, c.ink, 4), sticker(0.20, 0.10, (-0.24, 0.262, 0.47), (0, 1, 0), c.tape, c.ink, 2, -5), sticker(0.18, 0.10, (-0.29, -0.262, 0.47), (0, -1, 0), c.paper, c.ink, 7, 6), [box((0.05, 0.015, 0.20), (x, -0.264, 0.40), (0, 34, 0), 0.002, c.tape) for x in (-0.18,)], box((0.025, 0.30, 0.03), (-0.44, 0, 0.17), mat=c.dark))
    r.part("mast", [box((0.10, 0.075, H), (0, y, 0), bevel=0.012, mat=c.alu) for y in (-0.125, 0.125)], [box((0.04, 0.18, 0.05), (0, 0, z), mat=c.alu) for z in (0.02, 0.5, 1.0, 1.5, H - 0.06)], box((0.03, 0.09, H - 0.1), (0.0, 0, 0.05), mat=c.dark),
           [box((0.022, 0.09, 0.018), (0.022, 0, 0.08 + 0.055 * i), bevel=0.002, mat=c.steel) for i in range(int((H - 0.2) / 0.055))], pipe([(-0.075, 0.10, 0.05), (-0.085, 0.10, 0.9), (-0.075, 0.09, H - 0.1)], 0.018, c.rubber), box((0.105, 0.08, 0.10), (0, 0.125, 0.30), mat=c.hazard), box((0.105, 0.08, 0.10), (0, -0.125, 0.30), mat=c.hazard),
           shell((0.20, 0.38, 0.12), (0, 0, H - 0.04), 0.035, c.dark))
    r.part("head", cyl(0.05, 0.05, mat=c.dark), shell((0.17, 0.80, 0.10), (0.05, 0, 0.04), 0.03, c.shell), box((0.175, 0.10, 0.104), (0.05, 0.22, 0.038), bevel=0.02, mat=c.ochre), shell((0.15, 0.22, 0.13), (0.03, -0.17, 0.12), 0.03, c.dark), louvre(0.16, 0.08, 3, (-0.048, -0.17, 0.185), (-1, 0, 0), c.alu), cyl(0.042, 0.035, (0.04, 0.27, 0.135), mat=c.dark), [box((0.10, 0.03, 0.07), (0.09, y, -0.01), bevel=0.01, mat=c.dark) for y in (-0.39, 0.39)], pipe([(-0.03, -0.12, 0.2), (-0.10, -0.06, 0.12), (-0.09, -0.06, -0.02)], 0.014, c.rubber))
    r.lamp("eye", AMBER, box((0.028, 0.70, 0.032), (0.128, 0, 0.052), bevel=0.008), box((0.05, 0.70, 0.012), (0.09, 0, 0.030), bevel=0.003))
    r.lamp("beacon", AMBER, cyl(0.036, 0.085, (0.04, 0.27, 0.17), r2=0.028, bevel=0.012)); r.lamp("strip", AMBER, box((0.02, 0.36, 0.028), (0.445, 0, 0.206), bevel=0.006)); r.lamp("tail", "#ff6a20", [box((0.02, 0.05, 0.05), (-0.448, y, 0.235), bevel=0.008) for y in (-0.2, 0.2)])
    r.part("car", shell((0.17, 0.42, 0.34), (0.07, 0, -0.17), 0.04, c.ochre), box((0.02, 0.24, 0.16), (0.155, 0, -0.08), bevel=0.01, mat=c.dark), label("808", 0.11, (0.168, 0, 0.0), (1, 0, 0), c.paper), disc(0.085, 0.56, (0.07, 0, 0.02), (0, 1, 0), c.dark), box((0.10, 0.34, 0.26), (-0.07, 0, -0.13), bevel=0.02, mat=c.dark))
    hand = lambda s: [shell((0.12, 0.11, 0.11), (0.05, 0, -0.055), 0.03, c.ochre), disc(0.05, 0.13, (0.10, 0, 0), (0, 1, 0), c.dark)]
    for s in "lr":
        arm(r, s, 0.60, 0.66, 0.066, c.shell, c.dark, c.ochre, hand(s), c.alu)
        for k in (0, 1):
            q = 1 if k == 0 else -1
            r.part(f"{s}_t{k}", slab([(0, 0.02 * q), (0.12, 0.075 * q), (0.30, 0.030 * q), (0.31, 0.004 * q), (0.12, 0.035 * q), (0.02, -0.02 * q)], 0.05, c.steel), box((0.10, 0.056, 0.02), (0.24, 0, 0.018 * q - 0.01), (0, -13 * q, 0), 0.004, c.rubber))
        r.hose(s + "_hose", 4, 0.014, c.rubber)
    r.hose("chain", 4, 0.030, c.rubber)

    def pose(p):
        b = M(p["x"], 0, p.get("z", 0), rx=p.get("br", 0), rz=p.get("rz", 0)); r.put("base", b, "strip", "tail")
        m = b @ M(0.09, 0, 0.32, rx=p.get("roll", 0), ry=p["lean"]); r.put("mast", m)
        h = m @ M(z=H + 0.07, ry=p.get("nod", 6), rz=p.get("pan", 0), rx=p.get("tilt", 0)); r.put("head", h, "eye", "beacon"); q = m @ M(0, 0, p["h"]); r.put("car", q); turn = b.to_3x3() if p.get("rz", 0) or p.get("local", 0) else Matrix.Identity(3)
        for s, y in (("l", 1), ("r", -1)):
            sh = q @ Vector((0.07, y * 0.30, 0.02)); way = turn @ Vector(p[s + "d"]); tip = p[s]; tip = turn @ Vector(tip) if p.get("rz", 0) else Vector(tip)
            g = reach(r, s, sh, tip, way, turn @ Vector(p.get(s + "p", (-0.85, y * 0.62, 0.75))), PALM); o = p.get("grip", 16)
            r.put(f"{s}_t0", g @ M(x=0.10, z=0.025, ry=-o)); r.put(f"{s}_t1", g @ M(x=0.10, z=-0.025, ry=o)); a, e, w = r.at
            r.bend(s + "_hose", q @ Vector((0.0, y * 0.16, 0.15)), a.lerp(e, 0.5) + Vector((-0.03, 0, 0.10)), e + Vector((-0.05, 0, 0.07)), e.lerp(w, 0.35) + Vector((0, 0, 0.07)))
        r.bend("chain", q @ Vector((-0.10, -0.06, 0.05)), q @ Vector((-0.24, -0.06, 0.16)), m @ Vector((-0.24, -0.06, 0.55)), b @ Vector((-0.20, -0.06, 0.72)))
        for n, d in (("eye", 1), ("beacon", 1), ("strip", 1), ("tail", 1)): r.glow(n, p.get(n, d))

    high = dict(lp=(-0.85, 0.62, 0.75), rp=(-0.85, -0.62, 0.75))
    rest = dict(x=0.0, lean=3.0, h=1.10, l=(0.56, 0.44, 0.34), ld=(0.30, -0.10, -1), r=(0.70, -0.42, 0.74), rd=(0.75, 0.25, -0.75), lp=(-0.75, 0.75, -0.10), rp=(-0.75, -0.75, 0.10), nod=8.0, pan=0.0, grip=24.0, roll=0.0)
    def idle(i): t = i / 6 * TAU; s = math.sin(t); pose({**rest, "h": 1.10 + 0.02 * s, "l": (0.56 + 0.02 * s, 0.44, 0.34 + 0.04 * s), "r": (0.70, -0.42, 0.74 + 0.06 * math.sin(t + 2)), "pan": 24 * math.sin(t + 0.5), "grip": 24 + 6 * math.sin(2 * t), "beacon": (1, 0.5, 0.25, 0.5, 1, 1)[i]})
    def walk(i): t = i / 6 * TAU; s = math.sin(t); pose({**rest, "lean": 5 + 1.5 * math.sin(t), "roll": 1.6 * s, "h": 1.12, "l": (0.54 + 0.08 * s, 0.46, 0.38 + 0.03 * s), "r": (0.70 - 0.08 * s, -0.42, 0.72 - 0.03 * s), "nod": 2.0, "beacon": (1, 0.5, 0.25, 0.25, 0.5, 1)[i]})
    up = dict(x=-0.16, lean=-8.0, h=1.50, l=(-0.02, 0.74, 1.58), ld=(1, -0.25, 0.05), r=(-0.10, -0.78, 1.66), rd=(1, 0.25, 0.0), lp=(-0.9, 0.5, 0.1), rp=(-0.9, -0.5, 0.1), nod=20.0, grip=5.0)
    r1 = {**up, "x": 0.10, "lean": 7.0, "h": 1.30, "r": (1.46, -0.02, 0.86), "rd": (1, 0.12, -0.35), "l": (-0.05, 0.70, 1.55), "lp": (-0.85, 0.62, 0.3), "rp": (-0.4, -0.7, 0.8), "grip": 4.0}; r2 = {**r1, "x": 0.16, "lean": 9.0, "h": 1.16, "l": (1.52, 0.02, 0.80), "ld": (1, -0.12, -0.35), "r": (0.70, -0.42, 1.25), "rd": (1, 0.3, 0.1)}
    base = rest
    def attack(i): pose({**score(i, (0, {**base, "x": -0.05, "lean": -4.0, "h": 1.25}), (2, up), (3, {**up, "x": -0.17, "lean": -11.0}), (4, r1), (5, r2), (6, {**r2, "lean": 6.0}), (8, base)), "eye": (0.5, 1, 0.25, 1, 1, 1, 1, 1)[i], "beacon": 1})
    def hit(i): k = (1, 0.6, 0.2)[i]; pose({**rest, "x": -0.05 * k, "lean": -10 * k, "roll": 7 * k, "l": (0.56 - 0.15 * k, 0.44 + 0.2 * k, 0.34 + 0.8 * k), "r": (0.70 - 0.3 * k, -0.42 - 0.2 * k, 0.74 + 0.3 * k), "pan": -30 * k, "tilt": 12 * k, "eye": (0.25, 1, 0.5)[i], "grip": 30 * k + 10})
    # Place: the claws close on something, lift it over the head and put it down with the whole carriage.
    take = {**base, **high, "x": 0.04, "lean": 10.0, "h": 1.02, "l": (1.05, 0.44, 0.72), "ld": (0.8, -0.6, -0.1), "r": (1.05, -0.44, 0.72), "rd": (0.8, 0.6, -0.1), "nod": 24.0, "grip": 36.0}
    lift = {**base, **high, "x": -0.14, "lean": -9.0, "h": 1.72, "l": (0.42, 0.20, 2.78), "ld": (0.75, -0.55, 0.35), "r": (0.42, -0.20, 2.78), "rd": (0.75, 0.55, 0.35), "nod": -18.0, "grip": 8.0}
    put = {**base, **high, "x": 0.16, "lean": 14.0, "h": 0.86, "l": (1.42, 0.22, 0.20), "ld": (0.6, -0.15, -0.8), "r": (1.42, -0.22, 0.20), "rd": (0.6, 0.15, -0.8), "nod": 26.0, "grip": 6.0}
    def special(i): pose({**score(i, (0, take), (1, blend(take, lift, 0.5)), (2, lift), (3, {**lift, "lean": -12.0, "x": -0.17}), (4, put), (5, {**put, "x": 0.12, "grip": 34.0}), (6, blend(put, base, 0.6))), "eye": (1, 0.5, 1, 1, 1, 0.5, 0.5)[i], "beacon": (1, 0.25, 1, 0.25, 1, 1, 0.5)[i]})
    def die(i):
        f = (0, -7, 14, 38, 68, 85, 83)[i]; k = ease(i / 5); lay = math.sin(math.radians(max(0, f)))
        p = blend({**rest, "br": 0.0, "tilt": 0.0}, {**rest, "br": 5.0, "tilt": 0.0, "h": 1.05, "l": (0.95, -0.75, 0.05), "ld": (0.9, -0.4, -0.25), "r": (0.85, -1.75, 0.05), "rd": (0.9, -0.5, -0.2), "nod": 30.0, "pan": 25.0, "grip": 26.0}, k)
        if i == 1: p.update(l=(0.5, 0.5, 1.9), r=(0.5, -0.6, 1.2))
        if 1 < i < 5: z = (1.5, 1.0, 0.45)[i - 2]; p.update(l=(0.8, -0.2 - 0.5 * lay, z + 0.3), r=(0.8, -0.8 - 0.9 * lay, z * 0.9), ld=(0.7, -0.3, 0.2), rd=(0.7, -0.6, 0.2))
        e = (0.25, 1, 0.5, 1, 0.25, 0, 0)[i]; pose({**p, "roll": float(f), "eye": e, "beacon": e, "strip": (1, 0.5, 1, 0.25, 0, 0, 0)[i], "tail": (1, 1, 1, 0.5, 0, 0, 0)[i]})
    return r, dict(idle=(6, 7, True, idle), walk=(6, 10, True, walk), attack=(8, 11, False, attack), hit=(3, 12, False, hit), special=(7, 10, False, special), die=(7, 11, False, die)), {"quality": 62, "lands": 0.57}


# ---------------------------------------------------------------- shift lead

COLS, ROWS = 35, 11
DIGITS = {"8": (6, 9, 9, 6, 9, 9, 6), "0": (6, 9, 9, 9, 9, 9, 6), "1": (6, 6, 6, 6, 6, 6, 6), "-": (0, 0, 0, 15, 0, 0, 0)}
TORN = [(-1.01, -0.37), (1.01, -0.37), (1.01, -0.10), (0.90, -0.04), (0.84, 0.10), (0.68, 0.08), (0.60, 0.24), (0.49, 0.26), (0.44, 0.37), (-1.01, 0.37)]


def whole(y, z):
    """Whether a dot still has board behind it: one upper corner is broken off."""
    return y < 0.38 or z < (0.10 if y < 0.56 else -0.04 if y < 0.78 else -0.17)


def signs(kind, i=0):
    """What the board says, as a grid of lit dots: a number over its whole width, or a pattern. A third of the dots is dead."""
    g = [[0] * COLS for _ in range(ROWS)]; mid = COLS // 2; rnd = random.Random(i * 7 + 1); text = ("8010811", "8010810", "8010808", "8010801")[i % 4] if kind == "calm" else "0000000"
    dead = random.Random(5)
    for y in range(ROWS):
        for x in range(COLS):
            d, v = abs(x - mid), abs(y - 5); dot = 1 <= y <= 7 and x % 5 < 4 and DIGITS[text[x // 5]][y - 1] >> (3 - x % 5) & 1; out = dead.random() < (0.55 if x > 26 else 0.16) or (x, y) in ((11, 3), (11, 4), (12, 4)) or y == 5 and 14 < x < 20
            if kind == "calm": on = dot or y == 9 and x < 21 + i % 4
            elif kind == "stop": on = bool(dot) != (i % 2 == 1)
            elif kind == "away": on = d > 2 and (d + v - 2 * i) % 7 < 3
            elif kind == "full": on = i % 2 == 0 or (d + y) % 2 == 0
            elif kind == "line": on = v == i % 4 or v == 0
            elif kind == "ring": on = abs(math.hypot(d * 0.85, v) - (1 + 1.3 * i)) < 0.6
            elif kind == "noise": on = rnd.random() < 0.4
            elif kind == "stuck": on = y == 9 and x < 9 or x == 7 and y > 3
            else: on = False
            g[y][x] = int(on and not out)
    return g


def shiftlead():
    r, c = Rig(0.8), Foreman(0.7); TOP = 2.55
    HALF, R = 0.679, 0.30
    def track(t):
        """A point of the tread, `t` metres along it, and how far it is turned there."""
        t %= 4 * HALF + TAU * R
        if t < 2 * HALF: return -HALF + t, 0.33 + R, 0
        t -= 2 * HALF
        if t < math.pi * R: a = t / R; return HALF + R * math.sin(a), 0.33 + R * math.cos(a), math.degrees(a)
        t -= math.pi * R
        if t < 2 * HALF: return HALF - t, 0.33 - R, 180
        a = (t - 2 * HALF) / R; return -HALF - R * math.sin(a), 0.33 - R * math.cos(a), 180 + math.degrees(a)
    belt = [track((4 * HALF + TAU * R) * i / 46)[:2] for i in range(46)][::-1]
    for k in range(3): r.part(f"tread{k}", [mv(M(x, y, z, ry=q), shell((0.13, 0.40, 0.055), (0, 0, -0.022), 0.012, c.rubber), box((0.035, 0.36, 0.045), (0, 0, 0.018), bevel=0.008, mat=c.dark)) for y in (-0.82, 0.82) for x, z, q in (track(0.2 * (n + k / 3)) for n in range(23))])
    r.part("base", shell((1.80, 1.22, 0.46), (0, 0, 0.12), 0.10, c.shell), box((0.05, 1.10, 0.30), (0.91, 0, 0.16), bevel=0.02, mat=c.hazard), box((0.05, 1.10, 0.30), (-0.91, 0, 0.16), bevel=0.02, mat=c.hazard),
           [slab(belt, 0.30, c.dark, 0.004, y) for y in (-0.82, 0.82)], [disc(0.20, 0.05, (x, y * 0.985, 0.33), (0, 1, 0), c.shell) for x in (-0.66, 0.66) for y in (-1, 1)], [disc(0.07, 0.09, (x, y * 0.985, 0.33), (0, 1, 0), c.ochre) for x in (-0.66, 0.66) for y in (-1, 1)], [disc(0.13, 0.05, (x, y * 0.985, 0.22), (0, 1, 0), c.shell) for x in (-0.24, 0.24) for y in (-1, 1)], [box((0.95, 0.03, 0.09), (0, y * 0.99, 0.40), bevel=0.01, mat=c.ochre) for y in (-1, 1)],
           [shell((2.06, 0.46, 0.05), (0, y * 0.83, 0.70), 0.02, c.ochre) for y in (-1, 1)], [mv(M(x, y * 0.83, 0.725, ry=q), shell((0.34, 0.46, 0.04), (0.16 if x > 0 else -0.16, 0, -0.03), 0.015, c.ochre)) for x, q in ((0.99, 38), (-0.99, -38)) for y in (-1, 1)],
           shell((0.62, 0.80, 0.50), (-0.58, 0, 0.50), 0.08, c.shell), [disc(0.17, 0.02, (-0.90, y, 0.76), (1, 0, 0), c.ink) for y in (-0.19, 0.19)], [box((0.015, 0.32, 0.02), (-0.912, y, 0.67 + 0.045 * k), bevel=0.003, mat=c.alu) for y in (-0.19, 0.19) for k in range(5)],
           shell((0.55, 1.05, 0.16), (0.12, 0, 0.52), 0.05, c.dark), box((0.35, 0.8, 0.03), (0.68, 0, 0.53), bevel=0.01, mat=c.alu), [box((0.33, 0.02, 0.02), (0.68, y, 0.555), bevel=0.004, mat=c.dark) for y in (-0.3, -0.15, 0, 0.15, 0.3)],
           pipe([(-0.86, 0.43, 0.9), (-0.86, 0.43, 1.25), (-0.86, -0.43, 1.25), (-0.86, -0.43, 0.9)], 0.028, c.ochre, smooth=False), [pipe([(-0.35, y, 0.95), (-0.18, y * 1.4, 1.1), (0.0, y * 1.6, 0.9), (0.02, y * 1.5, 0.62)], 0.035, c.rubber) for y in (-0.2, 0.2)],
           cyl(0.10, 0.34, (-0.52, 0.22, 1.0), mat=c.alu), cyl(0.10, 0.34, (-0.52, -0.05, 1.0), mat=c.alu),
           [box((1.30, 0.04, 0.04), (0, y * 1.03, 0.90), bevel=0.01, mat=c.shell) for y in (-1, 1)], [box((0.04, 0.04, 0.20), (x, y * 1.03, 0.73), bevel=0.01, mat=c.shell) for x in (-0.6, 0, 0.6) for y in (-1, 1)], [mv(M(x, y * 0.86, 0.75, rz=q), shell((0.42, 0.30, 0.24), (0, 0, 0), 0.03, c.card if q > 0 else c.dark)) for x, y, q in ((-0.34, 1, 8), (0.20, 1, -5), (-0.10, -1, 6), (0.36, -1, -9))])
    r.lamp("strip", AMBER, box((0.03, 0.34, 0.045), (0.94, -0.34, 0.50), bevel=0.01), [box((0.10, 0.02, 0.03), (x, y, 0.725), bevel=0.006) for x in (0.80, -0.80) for y in (-1.065, 1.065)]); r.lamp("tail", "#ff6a20", [box((0.03, 0.14, 0.05), (-0.94, y, 0.50), bevel=0.01) for y in (-0.42, 0.42)])
    r.part("mast", [box((0.17, 0.13, TOP), (0, y, 0), bevel=0.02, mat=c.alu) for y in (-0.40, 0.40)], [box((0.03, 0.05, TOP - 0.1), (0.095, y, 0.05), bevel=0.004, mat=c.dark) for y in (-0.40, 0.40)], [box((0.10, 0.72, 0.09), (0, 0, z), bevel=0.01, mat=c.alu) for z in (1.5, 2.2, TOP - 0.09)],
           shell((0.52, 1.02, 1.22), (0.04, 0, 0.10), 0.08, c.white), box((0.53, 1.03, 0.10), (0.04, 0, 0.92), bevel=0.03, mat=c.shell), [box((0.10, 0.05, 1.10), (0.27, y, 0.14), bevel=0.015, mat=c.shell) for y in (-0.50, 0.50)],
           mv(M(-0.10, 0, 1.34, ry=1.5), box((0.03, 0.76, 1.02), (0, 0, 0), bevel=0.012, mat=c.ochre)), mv(M(-0.075, 0.16, 1.62, rx=9, rz=6), box((0.02, 0.30, 0.34), (0, 0, 0), bevel=0.01, mat=c.shell)), bolts([(-0.05, y, z) for y in (0.05, 0.27) for z in (1.67, 1.90)], (1, 0, 0), 0.018, c.steel), label("-8-1-8-", 0.21, (-0.078, 0, 2.16), (1, 0, 0), c.ink), mv(M(-0.122, 0, 0), label("8-1-8", 0.24, (0, 0, 1.85), (-1, 0, 0), c.ink)),
           [pipe([(0.02, y * 0.50, TOP - 0.1), (0.06, y * 0.60, 2.0 - q), (0.02, y * 0.56, 1.55 - q), (0.05, y * 0.47, 1.22)], w, m) for y, q, w, m in ((1, 0.0, 0.030, c.rubber), (1, 0.16, 0.022, c.ochre), (-1, 0.08, 0.034, c.rubber), (-1, 0.26, 0.020, c.shell))], [pipe([(0.20, y, 0.42), (0.40, y * 1.1, 0.22), (0.46, y * 1.2, 0.02), (0.34, y * 1.3, -0.06)], 0.032, c.rubber) for y in (-0.36, -0.27, 0.33)], box((0.02, 0.40, 0.42), (0.298, 0, 0.32), bevel=0.012, mat=c.shell), box((0.015, 0.42, 0.44), (0.292, 0, 0.31), bevel=0.004, mat=c.ink), box((0.04, 0.05, 0.12), (0.312, 0.13, 0.48), bevel=0.01, mat=c.dark),
           box((0.05, 0.30, 0.10), (0.295, 0, 1.10), bevel=0.015, mat=c.ink), label("8-808-8", 0.10, (0.312, 0, 0.62), (1, 0, 0), c.ink), [sticker(0.22, 0.13, (0.05, y * 0.513, 0.62), (0, y, 0), c.paper if y > 0 else c.tape, c.ink, 4 + y, 5 * y) for y in (-1, 1)], louvre(0.4, 0.3, 6, (-0.225, 0, 0.55), (-1, 0, 0), c.dark), [box((0.18, 0.14, 0.24), (0, y, 1.62), bevel=0.02, mat=c.hazard) for y in (-0.40, 0.40)],
           pipe([(-0.12, 0.28, 0.2), (-0.16, 0.25, 1.4), (-0.12, 0.26, TOP - 0.05)], 0.035, c.rubber), pipe([(-0.12, -0.25, 0.2), (-0.17, -0.24, 1.6), (-0.12, -0.25, TOP - 0.05)], 0.028, c.dark))
    r.lamp("dial", AMBER, box((0.02, 0.03, 0.17), (0.312, -0.36, 0.70), bevel=0.006), box((0.02, 0.03, 0.05), (0.312, -0.29, 0.70), bevel=0.006))
    r.part("slip", kit.grid(lambda u, v: (0.05 + 0.10 * math.sin(v * 2.6) + 0.03 * math.sin(v * 9), (u - 0.5) * 0.17 + 0.02 * math.sin(v * 5), -0.95 * v), 2, 16, 0.006, c.paper), [box((0.012, 0.11, 0.014), (0.062 + 0.10 * math.sin(v * 2.6) + 0.03 * math.sin(v * 9), 0.02 * math.sin(v * 5), -0.95 * v), bevel=0, mat=c.ink) for v in (0.12, 0.17, 0.22, 0.32, 0.37, 0.5, 0.55, 0.6, 0.75, 0.8)])
    r.part("low", shell((0.30, 1.22, 0.30), (0.02, 0, -0.15), 0.06, c.ochre), box((0.10, 0.66, 0.36), (0.12, 0, -0.18), bevel=0.02, mat=c.dark), [disc(0.17, 0.10, (0.02, y, 0), (0, 1, 0), c.dark) for y in (-0.62, 0.62)], bolts([(0.172, y, z) for y in (-0.26, -0.09, 0.09, 0.26) for z in (-0.11, 0.11)], (1, 0, 0), 0.026, c.steel))
    r.part("high", shell((0.22, 1.36, 0.20), (0.02, 0, -0.10), 0.05, c.shell), box((0.24, 0.34, 0.24), (0.02, 0, -0.12), bevel=0.03, mat=c.dark), [disc(0.11, 0.08, (0.02, y, 0), (0, 1, 0), c.dark) for y in (-0.69, 0.69)])
    r.part("sign", mv(facing((1, 0, 0), (-0.10, 0, 0)), prism(TORN, 0.20, bevel=0.015, mat=c.dark)), box((0.23, 2.06, 0.05), (0, 0, -0.39), bevel=0.02, mat=c.ochre), box((0.23, 1.44, 0.05), (0, -0.31, 0.34), bevel=0.02, mat=c.ochre), box((0.23, 0.05, 0.76), (0, -1.01, -0.38), bevel=0.02, mat=c.ochre),
           mv(M(0, 0.45, 0.36, rx=-24), box((0.05, 0.34, 0.04), (0, 0.17, -0.02), bevel=0.008, mat=c.steel)), pipe([(0, 0.62, 0.05), (0.06, 0.74, 0.20), (0.10, 0.90, 0.12), (0.14, 0.93, -0.12)], 0.014, c.rubber), pipe([(0.02, 0.84, 0.02), (0.05, 0.96, 0.10), (0.12, 1.06, -0.04), (0.13, 1.08, -0.42)], 0.012, c.ochre), pipe([(-0.04, 0.55, 0.20), (-0.02, 0.60, 0.36), (0.05, 0.70, 0.40)], 0.012, c.rubber), [box((0.10, 0.09, 0.42), (0, y, -0.74), bevel=0.01, mat=c.alu) for y in (-0.40, 0.40)], shell((0.30, 0.46, 0.20), (0.10, 0, -0.62), 0.06, c.shell),
           cyl(0.09, 0.05, (0, -0.80, 0.38), mat=c.dark), pipe([(-0.10, 0.5, -0.3), (-0.2, 0.42, -0.5), (-0.12, 0.30, -0.7)], 0.02, c.rubber))
    r.part("spot", shell((0.16, 0.30, 0.26), (0.06, 0.62, -0.66), 0.03, c.dark), rod((0, 0.62, -0.40), (0, 0.62, -0.60), 0.03, c.steel)); r.lamp("work", WHITE, disc(0.105, 0.03, (0.15, 0.62, -0.53), (1, 0, -0.45), c.ink)); r.lamp("beacon", AMBER, cyl(0.075, 0.16, (0, -0.80, 0.43), r2=0.060, bevel=0.02)); r.part("dome", mv(M(0.20, 0, -0.60), lathe([(0.001, -0.15), (0.08, -0.13), (0.13, -0.07), (0.15, 0), (0.15, 0.03)], mat=c.ink, seg=24))); r.lamp("eye", AMBER, disc(0.052, 0.03, (0.325, 0, -0.655), (1, 0, -0.35), c.ink))
    p = 0.055; verts, faces = [], []; cells = []
    for side in (1, -1):
        for y in range(ROWS):
            for x in range(COLS):
                cy, cz, h = (x - COLS // 2) * p, (5 - y) * p, p * 0.40; n = len(verts); X = side * 0.106
                if not whole(cy, cz): continue
                cells.append((x, y))
                verts += [(X, cy - h, cz - h), (X, cy + h, cz - h), (X, cy + h, cz + h), (X, cy - h, cz + h)]; faces.append((n, n + 1, n + 2, n + 3) if side > 0 else (n + 3, n + 2, n + 1, n))
    dots = kit._mesh("dots", verts, faces); dots.parent = r.root; r.o["dots"] = dots
    for level in (0, 1): dots.data.materials.append(lit(AMBER, level))
    def board(kind, i=0):
        g = signs(kind, i); flat = [g[y][x] for x, y in cells]
        dots.data.polygons.foreach_set("material_index", flat); dots.data.update()
    clamp = lambda: [shell((0.20, 0.20, 0.20), (0.08, 0, -0.10), 0.04, c.dark), box((0.10, 0.62, 0.13), (0.20, 0, -0.065), bevel=0.02, mat=c.alu), rod((0.20, -0.33, 0), (0.20, 0.33, 0), 0.035, c.steel)]
    for s in "lr":
        arm(r, s, 1.02, 1.02, 0.135, c.shell, c.dark, c.ochre, clamp(), c.shell)
        for k in (0, 1): r.part(f"{s}_t{k}", shell((0.62, 0.05, 0.34), (0.32, 0, -0.17), 0.02, c.ochre), box((0.50, 0.03, 0.28), (0.36, -0.03 if k == 0 else 0.03, -0.14), bevel=0.012, mat=c.rubber), [box((0.55, 0.03, 0.03), (0.30, 0.035 if k == 0 else -0.035, z), bevel=0.006, mat=c.dark) for z in (-0.10, 0.07)])
        r.part(s + "_cyl", rod((0, 0, 0), (0.52, 0, 0), 0.045, c.dark)); r.part(s + "_rod", rod((0, 0, 0), (0.55, 0, 0), 0.026, c.steel)); r.hose(s + "_hose", 4, 0.026, c.rubber)
        arm(r, s + "2", 0.76, 0.80, 0.070, c.shell, c.dark, c.ochre, [shell((0.12, 0.12, 0.12), (0.02, 0, -0.06), 0.03, c.dark), rod((0.02, 0, 0), (0.24, 0, 0), 0.036, c.rubber), disc(0.055, 0.03, (0.24, 0, 0), (1, 0, 0), c.alu)], c.alu); r.lamp(s + "2_wand", AMBER, mv(M(0.25), mv(LAY, cyl(0.045, 0.62, r2=0.036, bevel=0.03))))

    def pose(p):
        b = M(p["x"], 0, 0, rx=p.get("br", 0), ry=p.get("bp", 0)); r.put("base", b, "strip", "tail")
        t = round(p.get("tread", 0)) % 3; r.put("base", b, "tread0", "tread1", "tread2"); [r.show(k == t, f"tread{k}") for k in range(3)]
        m = b @ M(0.12, 0, 0.62, rx=p.get("roll", 0), ry=p["lean"], rz=p.get("yaw", 0)); r.put("mast", m, "dial"); r.put("slip", m @ M(0.32, 0, 1.13, ry=p.get("flap", 0)))
        lo, hi = m @ M(0.13, 0, p["h1"]), m @ M(0.13, 0, min(TOP - 0.10, p["h2"])); r.put("low", lo); r.put("high", hi); s = m @ M(*p.get("so", (0, 0, 0)), rx=p.get("srx", 0), rz=p.get("srz", 0)) @ M(0, 0, TOP + 0.62, ry=p.get("nod", 4)); r.put("sign", s, "beacon", "dome", "eye", "dots", "spot", "work")
        for n, y in (("l", 1), ("r", -1)):
            sh = lo @ Vector((0.02, y * 0.72, 0)); g = reach(r, n, sh, p[n], p[n + "d"], p.get(n + "p", (-0.4, y * 0.9, -0.5)), 0.86); w = p.get("grip", 0.17); a, e, q = r.at
            r.put(f"{n}_t0", g @ M(0.22, w)); r.put(f"{n}_t1", g @ M(0.22, -w)); u = g.to_3x3() @ Vector((0, 0, 1)); j, k = a.lerp(e, 0.30) + (a - e).cross(q - e).normalized().cross(a - e).normalized() * 0.16 * (1 if (a - e).cross(q - e).length > 1e-3 else 0), e.lerp(q, 0.36) + u * 0.02
            r.seg(n + "_cyl", j, k); r.seg(n + "_rod", k, j); r.bend(n + "_hose", lo @ Vector((-0.05, y * 0.4, 0.14)), a + Vector((-0.10, 0, 0.20)), a.lerp(e, 0.6) + Vector((-0.12, y * 0.04, 0.12)), e + Vector((-0.08, 0, 0.12)))
            r.put(n + "2_wand", reach(r, n + "2", hi @ Vector((0.02, y * 0.76, 0)), p[n + "2"], p[n + "2d"], p.get(n + "2p", (-0.5, y, -0.5)), 0.24))
        for n in ("strip", "tail", "dial", "beacon", "eye", "l2_wand", "r2_wand", "work"): r.glow(n, p.get(n, p.get("all", 1)))

    rest = dict(x=0.0, lean=0.0, h1=1.38, h2=2.25, l=(1.18, 1.80, 1.02), ld=(1, 0.42, -0.30), r=(1.18, -1.80, 1.02), rd=(1, -0.42, -0.30), l2=(0.42, 1.92, 2.45), l2d=(0.10, 0.75, 0.8), r2=(0.42, -1.92, 2.45), r2d=(0.10, -0.75, 0.8), nod=5.0, grip=0.16, flap=0.0)
    def idle(i): t = i / 4 * TAU; s = math.sin(t); board("calm", i); pose({**rest, "h1": 1.38 + 0.02 * s, "l2": (0.42, 1.92, 2.45 + 0.05 * s), "l2d": (0.10 + 0.30 * s, 0.75, 0.8), "r2d": (0.10 - 0.12 * s, -0.75, 0.8), "l": (1.18, 1.80, 1.02 + 0.04 * s), "r": (1.18, -1.80, 1.02 - 0.04 * s), "flap": 4 * s, "beacon": (1, 0.5, 0.25, 0.5)[i]})
    def walk(i): t = i / 6 * TAU; s, k = math.sin(t), math.cos(t); board("calm", i % 4); pose({**rest, "lean": 3 + s, "roll": 1.2 * k, "tread": i, "l2": (0.52 + 0.25 * s, 1.84, 2.40), "l2d": (0.35 + 0.8 * s, 0.70, 0.8), "r2": (0.52 - 0.25 * s, -1.84, 2.40), "r2d": (0.35 - 0.8 * s, -0.70, 0.8), "l": (1.22 + 0.08 * k, 1.72, 1.04), "r": (1.22 - 0.08 * k, -1.72, 1.04), "flap": -14 + 6 * s, "beacon": (1, 0.5, 0.25, 0.25, 0.5, 1)[i]})
    # Baton: one arm goes far back and sweeps across the front, the other holds the post.
    back = {**rest, "yaw": -34.0, "lean": -4.0, "h1": 1.30, "h2": 2.40, "r": (-0.95, -1.95, 2.05), "rd": (-0.65, -0.55, 0.45), "rp": (-0.5, -0.9, 0.5), "r2": (-0.40, -1.85, 3.25), "r2d": (-0.5, -0.5, 0.8), "l": (0.95, 0.85, 1.35), "ld": (0.3, -0.5, 0.9), "l2": (0.30, 1.35, 2.40), "l2d": (0.2, 0.7, -0.5), "grip": 0.05}
    swept = {**rest, "yaw": 30.0, "x": 0.10, "lean": 9.0, "h1": 1.12, "h2": 2.20, "r": (2.15, 0.55, 0.85), "rd": (0.75, 0.80, -0.15), "rp": (-0.1, -1.0, 0.1), "r2": (1.35, 0.10, 2.10), "r2d": (0.6, 0.8, -0.1), "l": (0.10, 1.70, 1.20), "ld": (-0.4, 0.5, 0.1), "l2": (-0.20, 1.55, 2.55), "l2d": (-0.6, 0.6, 0.1), "grip": 0.05}
    def attack(i): board("stop", i) if i < 5 else board("calm", 0); base = {**rest, "yaw": 0.0, "lp": (-0.4, 0.9, -0.5), "rp": (-0.4, -0.9, -0.5)}; pose({**score(i, (0, blend(base, {**base, **back}, 0.5)), (1, back), (2, {**back, "yaw": -38.0, "lean": -6.0}), (3, {**swept, "yaw": 4.0, "r": (2.35, -0.62, 1.00), "rd": (1, 0.25, -0.12), "r2": (1.55, -0.70, 2.20), "r2d": (1, 0.2, -0.1)}), (4, swept), (6, base)), "beacon": (1, 0.25, 1, 1, 1, 0.5)[i], "r2_wand": 1, "l2_wand": 0.25, "flap": (0, 8, 10, -20, -14, 6)[i]})
    def hit(i): k = (1, 0.4)[i]; board("noise", i); pose({**rest, "lean": -6 * k, "roll": 4 * k, "l": (1.15, 1.25, 1.75), "l2d": (-0.4, 0.5, 1), "srz": 6 * k, "eye": (0.25, 1)[i], "beacon": (0.25, 1)[i], "flap": 30 * k})
    wide = dict(h1=1.25, h2=2.6, l=(0.95, 1.30, 0.75), ld=(0.35, 0.25, -1), r=(0.95, -1.30, 0.75), rd=(0.35, -0.25, -1), l2=(0.30, 1.98, 3.16), l2d=(0.12, 1, 0.12), r2=(0.30, -1.98, 3.16), r2d=(0.12, -1, 0.12), nod=0.0, grip=0.2)
    def special(i): board("away", i); dim = (1, 0.5, 0, 0, 0)[i]; pose({**score(i, (0, rest), (2, wide), (5, wide)), "strip": dim, "tail": dim, "dial": dim, "beacon": dim, "eye": max(0.25, dim), "l2_wand": 1, "r2_wand": 1})
    # Quota: every arm goes up and out, the sign is one block of light, and all of it comes down round the machine.
    tall = {**rest, "lean": -5.0, "h1": 2.05, "h2": 2.80, "l": (-0.10, 2.15, 4.05), "ld": (-0.05, 0.45, 1), "r": (-0.10, -2.15, 4.05), "rd": (-0.05, -0.45, 1), "l2": (0.05, 1.55, 4.05), "l2d": (0, 0.28, 1), "r2": (0.05, -1.55, 4.05), "r2d": (0, -0.28, 1), "lp": (-0.5, 0.9, -0.6), "rp": (-0.5, -0.9, -0.6), "nod": -6.0, "grip": 0.26, "flap": 10.0}
    flat_ = {**tall, "x": 0.0, "lean": 0.0, "h1": 0.72, "h2": 2.05, "l": (0.55, 2.05, 0.14), "ld": (0.10, 0.55, -0.9), "r": (0.55, -2.05, 0.14), "rd": (0.10, -0.55, -0.9), "l2": (0.35, 2.05, 1.75), "l2d": (0.1, 0.8, -0.6), "r2": (0.35, -2.05, 1.75), "r2d": (0.1, -0.8, -0.6), "nod": 16.0, "grip": 0.28, "flap": -30.0}
    def quota(i): board("full" if i < 4 else "stop", i); base = {**rest, "lp": (-0.4, 0.9, -0.5), "rp": (-0.4, -0.9, -0.5)}; pose({**score(i, (0, blend(base, {**base, **tall}, 0.45)), (1, tall), (2, {**tall, "h1": 2.12, "h2": 2.90, "lean": -7.0}), (3, flat_), (4, blend(flat_, {**flat_, **base}, 0.45))), "beacon": (1, 0.25, 1, 1, 0.5)[i]})
    # Aisle change: one side of it is a straight line that shows where the shelves will come.
    line = {**rest, "lean": 6.0, "yaw": 16.0, "h1": 1.55, "h2": 2.45, "r": (2.55, -0.62, 1.62), "rd": (1, 0.05, 0.0), "r2": (1.75, -0.72, 2.72), "r2d": (1, 0.04, 0.0), "l": (-0.10, 1.75, 1.15), "ld": (-0.75, 0.3, -0.45), "l2": (-0.30, 1.55, 2.30), "l2d": (-0.9, 0.35, -0.2), "lp": (-0.6, 0.9, 0.1), "rp": (-0.2, -1.0, -0.4), "grip": 0.07, "nod": 8.0}
    def shelves(i): board("line", i); base = {**rest, "lp": (-0.4, 0.9, -0.5), "rp": (-0.4, -0.9, -0.5), "yaw": 0.0}; pose({**score(i, (0, {**base, "yaw": -14.0, "lean": -3.0, "r": (0.55, -1.35, 1.75), "rd": (0.6, -0.2, 0.3), "r2": (0.35, -1.45, 3.1)}), (1, line), (2, {**line, "x": -0.05, "lean": 4.0}), (3, {**line, "x": 0.14, "lean": 13.0, "yaw": 20.0}), (4, base)), "beacon": (0.5, 1, 0.25, 1)[i], "r2_wand": 1, "l2_wand": 0.25, "flap": (0, 6, 4, -24)[i]})
    # Highlighted: both wands meet over one place on the floor, and the sign looks there.
    spot = {**rest, "lean": 13.0, "h1": 1.25, "h2": 2.30, "l2": (1.65, 0.36, 2.05), "l2d": (0.42, -0.26, -0.85), "r2": (1.65, -0.36, 2.05), "r2d": (0.42, 0.26, -0.85), "l": (0.62, 1.25, 1.45), "ld": (0.2, 0.2, 1), "r": (0.62, -1.25, 1.45), "rd": (0.2, -0.2, 1), "nod": 26.0, "grip": 0.08}
    def pointer(i): board("ring", i); pose({**score(i, (0, blend(rest, spot, 0.5)), (1, spot), (2, {**spot, "lean": 15.0, "nod": 30.0}), (3, {**spot, "x": 0.06, "lean": 17.0, "l2": (1.72, 0.80, 1.85), "l2d": (0.35, 0.75, -0.6), "r2": (1.72, -0.80, 1.85), "r2d": (0.35, -0.75, -0.6)})), "beacon": (0.25, 0.5, 1, 1)[i], "flap": (0, -8, -10, -20)[i]})
    fell = dict(lean=74.0, roll=-8.0, h1=0.62, h2=1.62, l=(1.75, 1.25, 0.20), ld=(0.8, 0.35, -0.35), r=(1.45, -1.45, 0.20), rd=(0.6, -0.7, -0.4), l2=(2.05, 1.50, 0.28), l2d=(0.6, 0.6, -0.15), r2=(1.25, -1.75, 0.25), r2d=(-0.3, -0.9, -0.1), nod=-129.0, grip=0.22, br=3.0, srx=14.0, srz=-6.0, so=(0.88, 0.10, -0.78), flap=20.0)
    def die(i):
        e = (0.25, 1, 0.25, 0, 0, 0)[i]; board("noise" if i < 3 else "stuck", i); start = {**rest, "roll": 0.0, "br": 0.0, "srx": 0.0, "srz": 0.0, "so": (0.0, 0.0, 0.0)}
        pose({**score(i, (0, {**start, "lean": -5.0, "roll": 3.0, "l": (1.0, 0.7, 2.0)}), (1, {**start, "lean": 6.0, "roll": -3.0, "h2": 2.3}), (3, {**fell, "lean": 52.0, "l2": (2.0, 1.4, 1.2), "r2": (1.5, -1.6, 1.3), "so": (0.30, 0.0, -0.20), "srx": 6.0, "srz": -4.0, "nod": -30.0}), (4, {**fell, "lean": 77.0, "nod": -112.0}), (5, fell)), "all": e, "strip": (1, 0.5, 0.5, 0.25, 0, 0)[i], "r2_wand": (1, 1, 0.5, 0.25, 0.25, 0.25)[i]})
    return r, dict(idle=(4, 5, True, idle), walk=(6, 9, True, walk), attack=(6, 7, False, attack), hit=(2, 10, False, hit), special=(5, 7, False, special), die=(6, 8, False, die), quota=(5, 6, False, quota), shelves=(4, 6, False, shelves), pointer=(4, 6, False, pointer)), {"quality": 58, "apart": ("attack", "special"), "skills": dict(quota=0.6, shelves=0.75, pointer=0.75)}


# ---------------------------------------------------------------- adjusters

def stride(t, length, lift, duty=0.62):
    """Toe at phase t of its step: forward, up, and how far the heel is raised in degrees."""
    t %= 1
    if t < duty: k = t / duty; return length * (0.5 - k), 0.0, 24 * max(0, k - 0.72) / 0.28
    k = (t - duty) / (1 - duty); return length * (ease(k) - 0.5), lift * math.sin(math.pi * k ** 0.8), 24 * (1 - k) - 16 * math.sin(math.pi * k)


THIGH, SHIN, HEEL = 0.74, 0.86, 0.40


def sleeve(a, b, r, mat, flatten=1.0):
    """A straight cover on a tube along +X."""
    return mv(M(a) @ LAY, loft([(0, r * 0.72, r * 0.72 * flatten), (r * 0.5, r, r * flatten), (b - a - r * 0.5, r * 0.94, r * 0.94 * flatten), (b - a, r * 0.66, r * 0.66 * flatten)], mat, 4.5, 24))[0]


def leg(r, name, k, w, u):
    """Thigh, shin, heel and toe, each along +X from its joint. Tubes in sleeves."""
    a, b, c = THIGH * k, SHIN * k, HEEL * k
    if not hasattr(u, "shin"): u.shin = {n: u.coat(n, (0.15 * b, 1.05 * b)) for n in ("white", "graphite", "steel")}; u.foot = {n: u.coat(n, (-0.9 * c, 0.5 * c)) for n in ("white", "graphite", "steel")}
    S, F = u.shin, u.foot; y = 1 if name.endswith("l") else -1
    r.part(name + "_a", rod((0, 0, 0), (a, 0, 0), w * 0.52, u.graphite), sleeve(a * 0.16, a * 0.66, w * 0.86, u.white, 0.85), box((w * 0.3, w * 1.6, w * 1.9), (a * 0.70, 0, -w * 0.95), bevel=w * 0.15, mat=u.steel), disc(w * 1.0, w * 2.0, (0, 0, 0), (0, 1, 0), u.graphite), disc(w * 0.5, w * 2.3, (0, 0, 0), (0, 1, 0), u.steel), disc(w * 0.95, w * 1.9, (a, 0, 0), (0, 1, 0), u.graphite), disc(w * 0.42, w * 2.2, (a, 0, 0), (0, 1, 0), u.steel), rod((w, 0, -w), (a - w * 0.6, 0, -w * 0.62), w * 0.20, u.steel),
           sticker(w * 2.2, w * 1.1, (a * 0.42, y * w * 0.74, 0), (0, y, 0), u.paper2, u.ink, 3 + y))
    r.part(name + "_b", rod((0, 0, 0), (b, 0, 0), w * 0.46, S["graphite"]), sleeve(b * 0.08, b * 0.40, w * 0.76, S["white"]), rod((w, 0, w * 0.95), (b * 0.86, 0, w * 0.62), w * 0.19, S["steel"]), [box((w * 0.40, w * 1.15, w * 1.7), (b * t, 0, -w * 0.52), bevel=w * 0.1, mat=S["graphite"]) for t in (0.48, 0.84)], disc(w * 0.74, w * 1.6, (b, 0, 0), (0, 1, 0), S["graphite"]), disc(w * 0.36, w * 1.8, (b, 0, 0), (0, 1, 0), S["steel"]))
    r.part(name + "_c", rod((0, 0, 0), (c, 0, 0), w * 0.46, F["graphite"]), sleeve(c * 0.22, c * 0.70, w * 0.62, F["white"]), rod((w * 0.2, 0, -w * 0.8), (c * 0.92, 0, -w * 0.45), w * 0.17, F["steel"]))
    r.part(name + "_d", slab([(-0.06 * k, 0), (0.15 * k, 0), (0.17 * k, 0.012 * k), (0.03 * k, 0.05 * k), (-0.02 * k, 0.06 * k), (-0.07 * k, 0.03 * k)], w * 1.4, F["white"], 0.006), slab([(-0.05 * k, -0.004), (0.14 * k, -0.004), (0.14 * k, 0.008 * k), (-0.05 * k, 0.008 * k)], w * 1.7, u.black, 0.002))


def stand(r, name, k, hip, toe, pitch=0.0, out=0.55, yaw=0.0):
    y = 1 if name.endswith("l") else -1; f = M(*toe, rz=yaw) @ M(ry=pitch); hock = f @ Vector((-0.14 * k, 0, 0.375 * k)); e, h = elbow(hip, hock, THIGH * k, SHIN * k, M(rz=yaw).to_3x3() @ Vector((1, y * out, 0.1)))
    r.seg(name + "_a", hip, e); r.seg(name + "_b", e, h); r.seg(name + "_c", h, f @ Vector((0, 0, 0.03 * k))); r.put(name + "_d", f)


def sight(r, k, u):
    """A surveyor's instrument for a head: a lens in a yoke, a flash on top. Stands on its turning ring."""
    r.part("yoke", cyl(0.060 * k, 0.03 * k, mat=u.graphite), box((0.10 * k, 0.21 * k, 0.03 * k), (0, 0, 0.025 * k), bevel=0.01 * k, mat=u.white), [shell((0.085 * k, 0.034 * k, 0.21 * k), (0, y * 0.092 * k, 0.03 * k), 0.014 * k, u.white, taper=(0.75, 1)) for y in (-1, 1)], disc(0.030 * k, 0.225 * k, (0, 0, 0.155 * k), (0, 1, 0), u.steel), box((0.07 * k, 0.012 * k, 0.06 * k), (0, -0.114 * k, 0.07 * k), bevel=0.004 * k, mat=u.graphite))
    r.part("head", disc(0.062 * k, 0.17 * k, (0.02 * k, 0, 0), (1, 0, 0), u.graphite), disc(0.070 * k, 0.045 * k, (0.105 * k, 0, 0), (1, 0, 0), u.steel), disc(0.046 * k, 0.07 * k, (-0.09 * k, 0, 0), (1, 0, 0), u.black), shell((0.12 * k, 0.10 * k, 0.05 * k), (0.01 * k, 0, 0.055 * k), 0.012 * k, u.white), box((0.05 * k, 0.15 * k, 0.062 * k), (0.045 * k, 0, 0.095 * k), bevel=0.01 * k, mat=u.black))
    r.lamp("strobe", WHITE, box((0.02 * k, 0.135 * k, 0.045 * k), (0.068 * k, 0, 0.103 * k), bevel=0.006 * k), disc(0.036 * k, 0.012 * k, (0.128 * k, 0, 0), (1, 0, 0), u.ink))


def board_plate(r, w, h, u, k=1.0):
    """The clipboard. Looks along +X, its middle is the origin."""
    r.part("plate", shell((0.028 * k, w, h), (0, 0, -h / 2), 0.012 * k, u.white), box((0.032 * k, w * 0.84, h * 0.80), (0, 0, -h * 0.44), bevel=0.004 * k, mat=u.black), box((0.05 * k, w * 0.42, h * 0.09), (0.004, 0, h * 0.42), bevel=0.012 * k, mat=u.steel), box((0.03 * k, w * 0.16, h * 0.07), (0.004, 0, h * 0.49), bevel=0.01 * k, mat=u.graphite),
           [box((0.035 * k, w * 0.7, 0.006 * k), (0, 0, h * z), bevel=0, mat=u.graphite) for z in (-0.3, -0.18, -0.06, 0.06, 0.18, 0.28)], box((0.06 * k, 0.05 * k, h * 0.3), (-0.01 * k, w * 0.5, -h * 0.22), bevel=0.01 * k, mat=u.graphite))
    r.lamp("scan", WHITE, box((0.040 * k, w * 0.80, 0.022 * k), (0, 0, -0.011 * k), bevel=0.004 * k)); r.lamp("corner", WHITE, [box((0.036 * k, 0.026 * k, 0.026 * k), (0, y * w * 0.40, z * h * 0.38), bevel=0.004 * k) for y in (-1, 1) for z in (-1, 1)])


def adjuster():
    r, u = Rig(), Underwriter(1.3); PALM = 0.09
    for s in "lr": leg(r, "leg_" + s, 1.0, 0.042, u)
    r.part("hips", shell((0.12, 0.15, 0.12), (0, 0, -0.06), 0.02, u.graphite), disc(0.034, 0.26, (0, 0, 0), (0, 1, 0), u.steel), cyl(0.040, 0.14, (0, 0, 0.04), mat=u.black), [cyl(0.050, 0.014, (0, 0, 0.07 + 0.03 * i), mat=u.steel, bevel=0.004) for i in range(3)])
    r.part("chest", shell((0.145, 0.185, 0.56), (0, 0, 0), 0.026, u.white, taper=(0.92, 1.06)), box((0.02, 0.125, 0.36), (0.066, 0, 0.13), bevel=0.008, mat=u.graphite), box((0.15, 0.194, 0.010), (0, 0, 0.085), bevel=0, mat=u.ink), box((0.152, 0.198, 0.010), (0, 0, 0.50), bevel=0, mat=u.ink), box((0.05, 0.15, 0.36), (-0.080, 0, 0.10), bevel=0.012, mat=u.graphite), louvre(0.12, 0.28, 8, (-0.106, 0, 0.28), (-1, 0, 0), u.steel),
           plate(0.075, 0.05, (0.078, 0, 0.43), (1, 0, 0), u.steel), [box((0.012, 0.09, 0.010), (0.074, 0, 0.16 + 0.035 * i), bevel=0, mat=u.steel) for i in range(6)], disc(0.040, 0.30, (0, 0, 0.45), (0, 1, 0), u.graphite), cyl(0.045, 0.04, (0, 0, 0.555), mat=u.graphite), [label("H8H", 0.075, (0, y * 0.103, 0.30), (0, y, 0), u.ink) for y in (-1, 1)], [sticker(0.10, 0.06, (0.0, y * 0.1005, 0.185), (0, y, 0), u.paper if y > 0 else u.paper2, u.ink, 5 + y, 6 * y) for y in (-1, 1)], pipe([(-0.03, 0.10, 0.08), (-0.05, 0.13, 0.02), (-0.03, 0.09, -0.08)], 0.012, u.black), pipe([(-0.03, -0.10, 0.08), (-0.05, -0.13, 0.02), (-0.03, -0.09, -0.08)], 0.012, u.black))
    r.lamp("back", WHITE, [box((0.012, 0.028, 0.028), (-0.085, y, 0.505), bevel=0.004) for y in (-0.06, 0.06)]); sight(r, 1.0, u)
    for s in "lr":
        r.part("vane_" + s, prism([(0, -0.02), (0.16, -0.050), (1.12, -0.068), (1.24, -0.03), (1.26, 0.0), (1.24, 0.03), (1.12, 0.045), (0.16, 0.045), (0, 0.02)], 0.012, (0, 0, -0.006), bevel=0.003, mat=u.bone), rod((0, 0, 0), (1.25, 0, 0), 0.010, u.graphite), [box((0.012, 0.105, 0.018), (0.24 + 0.15 * i, -0.008, -0.009), bevel=0.002, mat=u.graphite) for i in range(7)], box((0.10, 0.09, 0.016), (1.14, -0.010, -0.008), bevel=0.003, mat=u.white))
    arm(r, "l", 0.38, 0.42, 0.027, u.white, u.graphite, u.steel, [shell((0.09, 0.05, 0.05), (0.04, 0, -0.025), 0.012, u.graphite)], u.graphite)
    arm(r, "r", 0.38, 0.42, 0.027, u.white, u.graphite, u.steel, [shell((0.09, 0.05, 0.05), (0.04, 0, -0.025), 0.012, u.graphite), rod((-0.10, 0, 0.012), (0.22, 0, 0.012), 0.030, u.black), rod((0.20, 0, 0.012), (0.66, 0, 0.012), 0.0135, u.steel), rod((0.24, 0, 0.012), (0.38, 0, 0.012), 0.024, u.white), box((0.10, 0.02, 0.05), (0.0, 0, 0.03), bevel=0.006, mat=u.white)], u.graphite)
    r.lamp("tip", WHITE, mv(M(z=0.012), mv(LAY, cyl(0.020, 0.05, (0, 0, 0.64), bevel=0.005)))); r.lamp("ready", WHITE, box((0.07, 0.022, 0.016), (0.0, 0, 0.074), bevel=0.003)); board_plate(r, 0.32, 0.44, u); r.hose("tube", 4, 0.012, u.black)

    def pose(p):
        b = M(*p["at"], rx=p.get("roll", 0), rz=p.get("yaw", 0)); r.put("hips", b @ M(ry=p["lean"] * 0.4)); c = b @ M(ry=p["lean"] * 0.4) @ M(0, 0, 0.15, ry=p["lean"] * 0.6, rz=p.get("twist", 0)); r.put("chest", c, "back")
        top = Matrix.Translation(c @ Vector((0, 0, 0.595))) @ M(rx=p.get("roll", 0) + p.get("tilt", 0), ry=p["lean"] * 0.45, rz=p.get("pan", 0)); r.put("yoke", top); r.put("head", top @ M(z=0.155, ry=p.get("nod", 5) - p["lean"] * 0.45), "strobe")
        for s, y in (("l", 1), ("r", -1)):
            stand(r, "leg_" + s, 1.0, b @ Vector((0, y * 0.10, 0)), *p["f" + s], out=p.get("out", 0.55)); v = p["open"]; j = c @ Vector((-0.10, y * 0.065, 0.50)); r.seg("vane_" + s, j, j + c.to_3x3() @ Vector((-0.50 - 0.10 * v, y * (0.13 + 0.80 * v), -1 + 0.50 * v)))
        f = M(*p["plate"]); r.put("plate", f, "corner"); r.put("scan", f @ M(z=0.16 * p.get("line", 0))); reach(r, "l", c @ Vector((0, 0.15, 0.45)), f @ Vector((-0.02, 0.165, -0.08)), f.to_3x3() @ Vector((0.4, -1, 0.3)), (-0.6, 0.35, -0.9), PALM)
        g = reach(r, "r", c @ Vector((0, -0.15, 0.45)), p["gun"], p["aim"], (-0.7, -0.30, -0.8), 0.04); r.put("tip", g); r.put("ready", g); a, e, w = r.at; r.bend("tube", c @ Vector((-0.07, -0.08, 0.30)), a + Vector((-0.12, 0, -0.05)), e + Vector((-0.08, 0, -0.05)), g @ Vector((-0.09, 0, 0.01)))
        for n, d in (("strobe", 1), ("tip", 0.25), ("ready", 1), ("scan", 1), ("corner", 0.5), ("back", 1)): r.glow(n, p.get(n, p.get("all", d)))
        if "floor" in p: [r.put(n, m) for n, m in p["floor"].items()]

    Z = 1.42; rest = dict(at=(0.0, 0.0, Z), lean=7.0, open=0.0, fl=((0.10, 0.13, 0.0), 0.0), fr=((-0.08, -0.13, 0.0), 0.0), plate=(0.36, 0.10, 1.70, 0.0, 24.0, 0.0), gun=(0.24, -0.24, 1.64), aim=(0.30, 0.10, 1), nod=8.0, pan=0.0, line=0.0)
    def feet(lx, rx, lz=0, rz=0, lp=0, rp=0, w=0.11): return dict(fl=((lx, w, lz), lp), fr=((rx, -w, rz), rp))
    def tween(i, *ks):
        q = score(i, *[(f, {n: v for n, v in p.items() if n not in ("fl", "fr")} | {n + e: (p[n][0] if e == "t" else p[n][1]) for n in ("fl", "fr") if n in p for e in "tp"}) for f, p in ks]); q.update({n: (q.pop(n + "t"), q.pop(n + "p")) for n in ("fl", "fr")}); return q
    def idle(i): t = i / 6 * TAU; s = math.sin(t); pose({**rest, "at": (0, 0, Z + 0.008 * s), "open": 0.05 + 0.03 * s, "pan": (0, 0, 14, 14, -8, -8)[i], "line": (1, 0.6, 0.2, -0.2, -0.6, -1)[i], "strobe": (1, 0.25, 0.25, 1, 0.25, 0.25)[i], "gun": (0.24, -0.24, 1.64 + 0.01 * s)})
    def walk(i):
        t = i / 8; a, b = stride(t + 0.31, 0.86, 0.24), stride(t + 0.81, 0.86, 0.24); s = math.sin(4 * math.pi * t); pose({**rest, **feet(a[0], b[0], a[1], b[1], a[2], b[2], 0.10), "at": (0.02, 0.018 * math.sin(TAU * t), Z - 0.02 + 0.022 * s), "lean": 9.0, "twist": 5 * math.cos(TAU * t), "open": 0.07 + 0.05 * s, "plate": (0.37, 0.09, 1.70 + 0.012 * s, 0, 24, 0), "strobe": 1 if i % 4 == 0 else 0.25, "line": math.cos(TAU * t)})
    aim = {**rest, "at": (-0.10, 0.0, 1.22), "lean": 2.0, "open": 0.95, **feet(0.30, -0.42, w=0.14), "plate": (0.40, 0.17, 1.64, 0.0, 4.0, 0.0), "gun": (0.42, -0.08, 1.60), "aim": (1, 0.03, -0.05), "nod": 4.0}
    def attack(i): pose({**tween(i, (0, {**rest, **feet(0.18, -0.2)}), (2, {**aim, "gun": (0.10, -0.32, 1.62), "aim": (1, 0.10, 0.5), "open": 0.8}), (3, aim), (4, {**aim, "gun": (0.34, -0.09, 1.62)}), (5, aim), (6, {**aim, "gun": (0.34, -0.09, 1.62), "at": (-0.13, 0.0, 1.22)}), (8, rest)), "strobe": (0.5, 1, 0.25, 1, 1, 1, 1, 0.5)[i], "corner": (0.5, 1, 0.25, 1, 1, 1, 1, 0.5)[i], "tip": (0.25, 0.25, 0.5, 0.75, 1, 0.75, 1, 0.5)[i], "line": 0.0})
    def hit(i): k = (1, 0.45)[i]; pose({**rest, "at": (-0.07 * k, 0, Z - 0.06 * k), "lean": 7 - 26 * k, "roll": 5 * k, "tilt": -16 * k, "open": 0.55 * k, **feet(0.12, -0.26 * k - 0.08), "plate": (0.34, 0.24, 1.72, 14 * k, 24 - 30 * k, 18 * k), "gun": (0.16, -0.36, 1.60), "aim": (0.5, -0.4, 1), "strobe": (0.25, 1)[i]})
    bend = {**rest, "at": (-0.05, 0.0, 1.10), "lean": 42.0, "open": 0.55, **feet(0.34, -0.34, w=0.16), "plate": (0.86, 0.06, 1.16, 0.0, 28.0, 0.0), "gun": (0.30, -0.42, 1.36), "aim": (-0.3, -0.5, 1), "nod": 22.0}
    def special(i): pose({**tween(i, (0, {**rest, "lean": 0.0}), (2, bend), (4, bend), (5, rest)), "line": (1, 1, 0.4, -0.3, -1)[i], "corner": (0.5, 1, 1, 1, 0.5)[i], "scan": 1, "strobe": (1, 0.25, 1, 0.25, 1)[i]})
    # Total: down on one knee behind the board, the vanes flat, and the tip gets brighter until the one long shot.
    knee = {**rest, "at": (-0.16, 0.0, 0.78), "lean": 14.0, "open": 0.0, **feet(0.42, -0.62, w=0.15), "plate": (0.50, 0.21, 0.88, 0.0, 6.0, 0.0), "gun": (0.52, -0.06, 1.27), "aim": (1, 0.02, 0.0), "nod": 2.0, "tilt": -9.0}
    def total(i): pose({**tween(i, (0, {**rest, "at": (-0.08, 0.0, 1.12), "tilt": 0.0, "lean": 12.0, **feet(0.30, -0.36, w=0.13), "gun": (0.30, -0.22, 1.50), "aim": (1, 0.05, 0.35)}), (1, knee), (2, knee), (3, {**knee, "at": (-0.23, 0.0, 0.80), "lean": 6.0, "gun": (0.40, -0.07, 1.31), "aim": (1, 0.02, 0.10)})), "tip": (0.25, 0.5, 0.75, 1)[i], "strobe": (0.25, 0.25, 1, 1)[i], "corner": 0.25, "back": 0.25, "line": -1.0})
    down = {**rest, "at": (0.05, 0.0, 0.17), "lean": 82.0, "roll": 14.0, "open": 0.75, "nod": -10.0, "tilt": 20.0, "out": 0.9, "fl": ((0.62, 0.62, 0.03), 30.0), "fr": ((-0.92, -0.34, 0.03), 60.0), "plate": (0.80, 0.42, 0.03, 4.0, 86.0, 30.0), "gun": (0.62, -0.50, 0.05), "aim": (0.8, -0.5, -0.02)}
    def die(i): e = (0.25, 1, 0.25, 1, 0.25, 0, 0)[i]; pose({**tween(i, (0, {**rest, "out": 0.5, "roll": 0.0, "tilt": 0.0, "lean": -14.0, "open": 0.4}), (1, {**rest, "at": (-0.05, 0.02, 1.20), "lean": 10.0, "open": 0.9, "roll": 6.0, "tilt": 0.0}), (3, {**down, "at": (-0.02, 0.0, 0.72), "lean": 44.0, "fl": ((0.40, 0.42, 0.0), 10.0), "fr": ((-0.55, -0.36, 0.0), 30.0), "plate": (0.62, 0.30, 0.80, 4.0, 60.0, 20.0), "gun": (0.45, -0.45, 0.70)}), (5, down), (6, down)), "all": e, "tip": 0.25 * (i < 3), "scan": (1, 1, 1, 0.5, 0.25, 0.25, 0.25)[i]})
    return r, dict(idle=(6, 6, True, idle), walk=(8, 10, True, walk), attack=(8, 10, False, attack), hit=(2, 10, False, hit), special=(5, 7, False, special), die=(7, 10, False, die), total=(4, 6, False, total)), {"quality": 62, "skills": dict(total=0.75)}


def lossadjuster():
    r, u, k = Rig(0.75), Final(0.8), 2.05
    for s in "lr":
        leg(r, "leg_" + s, k, 0.125, u); r.part(s + "_ram", rod((0, 0, 0), (0.62, 0, 0), 0.044, u.black)); r.part(s + "_rod", rod((0, 0, 0), (0.66, 0, 0), 0.026, u.steel))
    r.part("hips", shell((0.34, 0.36, 0.30), (0, 0, -0.14), 0.06, u.graphite), disc(0.095, 0.56, (0, 0, 0), (0, 1, 0), u.steel), shell((0.20, 0.42, 0.12), (0.06, 0, 0.06), 0.04, u.white), cyl(0.085, 0.40, (0, 0, 0.10), mat=u.black), [cyl(0.115, 0.035, (0, 0, 0.17 + 0.075 * i), mat=u.steel, bevel=0.008) for i in range(4)])
    r.part("chest", shell((0.36, 0.42, 1.12), (0, 0, 0), 0.055, u.white, taper=(0.86, 1.10)), box((0.18, 0.36, 0.84), (-0.17, 0, 0.14), bevel=0.03, mat=u.graphite), louvre(0.28, 0.62, 11, (-0.262, 0, 0.52), (-1, 0, 0), u.steel), [box((0.372 - 0.02 * i / 5, 0.434 + 0.03 * i / 5, 0.016), (0, 0, 0.12 + 0.19 * i), bevel=0, mat=u.ink) for i in range(6)], [box((0.03, 0.15, 0.07), (0.178 - 0.022 * i / 5, 0, 0.17 + 0.19 * i), bevel=0.008, mat=u.steel) for i in range(5)], [box((0.034, 0.12, 0.045), (0.178 - 0.022 * i / 5, 0, 0.182 + 0.19 * i), bevel=0.004, mat=u.ink) for i in range(5)],
           disc(0.095, 0.78, (0, 0, 0.90), (0, 1, 0), u.graphite), disc(0.17, 0.12, (-0.27, 0, 0.90), (1, 0, 0), u.steel), disc(0.12, 0.04, (-0.34, 0, 0.90), (1, 0, 0), u.black), [label("H-1-H", 0.13, (0, y * 0.236, 0.62), (0, y, 0), u.ink) for y in (-1, 1)], [sticker(0.24, 0.13, (0.02, y * 0.2265, 0.42), (0, y, 0), u.paper2 if y > 0 else u.paper, u.ink, 8 + y, -5 * y) for y in (-1, 1)], sticker(0.20, 0.11, (0.02, 0.2185, 0.21), (0, 1, 0), u.paper, u.ink, 12, 4), sticker(0.13, 0.09, (0.166, -0.13, 0.98), (1, 0, 0), u.paper2, u.ink, 14, -7), cyl(0.13, 0.07, (0, 0, 1.10), mat=u.graphite), [pipe([(0.02, y * 0.12, 1.08), (0.10, y * 0.15, 1.24), (0.20, y * 0.08, 1.34)], 0.022, u.black) for y in (-1, 1)], [pipe([(-0.10, y * 0.20, 0.16), (-0.14, y * 0.29, 0.0), (-0.08, y * 0.22, -0.24)], 0.026, u.black) for y in (-1, 1)])
    r.o["hips"].data.transform(Matrix.Diagonal((1.25, 1.45, 1, 1))); r.o["chest"].data.transform(Matrix.Diagonal((1.25, 1.55, 1, 1)))
    # Across the shoulders lies a length of rail, and over the rail everything it took along.
    rnd = random.Random(9); red = paint("f_red", rgb("#5a1512"), vary=0.1); weather(red, grime=0.5, scale=0.8); W = 0.98
    coils = []
    for i in range(34):
        y = (rnd.uniform(0.20, 0.94)) * (1 if i % 2 else -1); h, d, q = rnd.uniform(0.10, 0.30) * (1.15 - 0.5 * abs(y)), rnd.uniform(0.16, 0.30), rnd.uniform(-0.12, 0.12); low = rnd.uniform(0.15, 0.62)
        coils.append(pipe([(-0.12 + d, y + q, 1.02 - low), (-0.10 + d * 0.8, y + q * 0.6, 1.02), (-0.14, y, 1.06 + h), (-0.18 - d * 0.8, y - q * 0.6, 1.00), (-0.20 - d, y - q, 1.0 - low * 1.2)], rnd.choice((0.022, 0.030, 0.040)), red if i % 9 == 4 else u.black if i % 3 else u.graphite))
    r.part("mantle", [box((0.20, 2 * W, 0.030), (-0.14, 0, z), bevel=0.004, mat=u.white) for z in (0.90, 1.07)], box((0.035, 2 * W, 0.15), (-0.14, 0, 0.92), bevel=0.002, mat=u.bone), [box((0.24, 0.05, 0.24), (-0.14, y, 0.88), bevel=0.006, mat=u.steel) for y in (-0.62, 0.62)], bolts([(-0.14 + x, y, 1.10) for x in (-0.07, 0.07) for y in (-0.88, -0.76, 0.76, 0.88)], (0, 0, 1), 0.018, u.steel),
           [disc(0.13, 0.20, (0, y * 0.80, 0.90), (0, 1, 0), u.graphite) for y in (-1, 1)], [disc(0.07, 0.24, (0, y * 0.80, 0.90), (0, 1, 0), u.steel) for y in (-1, 1)], [shell((0.34, 0.40, 0.09), (-0.02, y * 0.78, 1.10), 0.03, u.white, (0, 0, 0), (0.7, 0.8)) for y in (-1, 1)], coils)
    # The head: a bunch of lamps from the Choir around the one white flash.
    ring = [(0.23 + 0.02 * math.sin(3 * i), i * TAU / 6 + 0.26, (0.115, 0.085, 0.100)[i % 3], (0.02, -0.05, 0.05)[i % 3]) for i in range(6)] + [(0.40, 0.95, 0.060, -0.10), (0.41, 2.35, 0.070, -0.08), (0.39, -0.75, 0.055, -0.06), (0.40, 3.9, 0.060, -0.12)]
    spots = [(x, 1.12 * d * math.cos(a), 1.12 * d * math.sin(a), q * 1.12) for d, a, q, x in ring]
    r.part("neck", rod((0, 0, 0), (0, 0, 0.42), 0.10, u.black), [cyl(0.125, 0.026, (0, 0, 0.05 + 0.07 * i), mat=u.steel, bevel=0.005) for i in range(5)], [pipe([(-0.08, y * 0.10, -0.10), (-0.16, y * 0.20, 0.14), (-0.10, y * 0.14, 0.44)], 0.028, u.black) for y in (-1, 0.2, 1)])
    r.part("yoke", box((0.16, 0.50, 0.06), (0, 0, 0), bevel=0.012, mat=u.white), [shell((0.12, 0.05, 0.44), (0, y * 0.25, 0.02), 0.02, u.white, taper=(0.7, 1)) for y in (-1, 1)])
    r.part("head", [disc(q * 1.18, 0.26, (x - 0.13, y, z), (1, 0, 0), u.graphite) for x, y, z, q in spots], [disc(q * 1.28, 0.05, (x + 0.005, y, z), (1, 0, 0), u.steel) for x, y, z, q in spots], disc(0.20, 0.30, (-0.16, 0, 0), (1, 0, 0), u.white), disc(0.13, 0.10, (0.06, 0, 0), (1, 0, 0), u.steel), [pipe([(x - 0.24, y, z), (-0.46, y * 0.7, z * 0.6 - 0.05), (-0.30, y * 0.3, -0.42)], 0.020, u.black) for x, y, z, q in spots])
    r.lamp("strobe", WHITE, disc(0.105, 0.03, (0.115, 0, 0), (1, 0, 0), u.ink))
    for n in range(3):
        r.lamp(f"eyes.{n}", RED, [disc(q, 0.02, (x + 0.030, y, z), (1, 0, 0), u.ink) for i, (x, y, z, q) in enumerate(spots) if i % 3 == n]); r.lamp(f"wire.{n}", RED, [disc(q * 0.42, 0.02, (x + 0.042, y, z), (1, 0, 0), u.ink) for i, (x, y, z, q) in enumerate(spots) if i % 3 == n])
    # What hangs from the rail and drags behind it: coats, claims, cable.
    hung = [(-0.86, 0.52, 3.9, 0), (0.88, 0.46, 3.2, 1), (-0.58, 0.20, 4.4, None), (0.62, 0.27, 4.6, None), (-0.36, 0.44, 3.5, 3), (0.34, 0.40, 3.0, 2), (0.06, 0.24, 4.5, None), (-0.70, 0.13, 2.5, None), (0.80, 0.12, 4.2, None), (-0.14, 0.34, 3.7, 0), (0.60, 0.44, 3.8, 0)]
    for i, (y, w, n, m) in enumerate(hung): r.strip(f"rag{i}", n * 0.92, w, u.sheet if m is None else u.cloth[m], u.ink if m is None else None, rows=108 if m is None else 40, seed=i)
    lines = [(rnd.uniform(-0.30, -0.12), rnd.uniform(-0.98, 0.98), rnd.uniform(3.4, 5.0)) for _ in range(12)]
    for i in range(12): r.hose(f"lead{i}", 7, (0.018, 0.026, 0.034)[i % 3], red if i % 5 == 2 else u.black)
    r.lamp("back", WHITE, [box((0.02, 0.05, 0.05), (-0.262, y, 1.0), bevel=0.008) for y in (-0.13, 0.13)])
    for i in range(10):
        r.part(f"leaf{i}", prism([(0.10, -0.04), (0.45, -0.13), (1.95, -0.18), (2.15, -0.10), (2.15, 0.10), (1.95, 0.18), (0.45, 0.13), (0.10, 0.04)], 0.026, (0, 0, -0.013), bevel=0.005, mat=u.bone if i % 4 < 2 else u.white), rod((0, 0, 0.0), (2.1, 0, 0), 0.026, u.graphite), [box((0.016, 0.24, 0.034), (x, 0, -0.017), bevel=0, mat=u.ink) for x in (0.80, 0.90, 1.00, 1.32, 1.42, 1.70)], box((0.18, 0.28, 0.036), (2.00, 0, -0.018), bevel=0.006, mat=u.graphite)); r.lamp(f"tab.{i}", WHITE, box((0.06, 0.18, 0.044), (2.00, 0, -0.022), bevel=0.006))
    arm(r, "r", 1.22, 1.30, 0.110, u.white, u.graphite, u.steel, [rod((0, 0, 0), (0.34, 0, 0), 0.055, u.steel), disc(0.095, 0.10, (0.06, 0, 0), (1, 0, 0), u.graphite), [rod((0.04, y, z), (0.36, y, z), 0.022, u.black) for y in (-0.10, 0.10) for z in (-0.08, 0.08)], shell((0.24, 0.66, 0.46), (0.42, 0, -0.23), 0.035, u.white), box((0.10, 0.70, 0.50), (0.44, 0, -0.25), bevel=0.02, mat=u.graphite), box((0.06, 0.62, 0.42), (0.56, 0, -0.21), bevel=0.01, mat=u.red), [box((0.03, w, 0.045), (0.592, 0, z), bevel=0.004, mat=u.red) for z, w in ((-0.155, 0.52), (0.11, 0.52), (-0.02, 0.40))], [box((0.26, 0.03, 0.10), (0.42, y, -0.05), bevel=0.01, mat=u.steel) for y in (-0.345, 0.345)]], u.graphite)
    r.lamp("edge", WHITE, [box((0.035, 0.035, 0.40), (0.52, y, -0.20), bevel=0.006) for y in (-0.345, 0.345)], [box((0.035, 0.60, 0.03), (0.52, 0, z), bevel=0.006) for z in (-0.265, 0.235)])
    arm(r, "l", 1.10, 1.18, 0.085, u.white, u.graphite, u.steel, [shell((0.18, 0.10, 0.10), (0.08, 0, -0.05), 0.02, u.graphite)], u.graphite); board_plate(r, 0.90, 1.24, Underwriter(0.8), 2.0)
    for s in "lr": arm(r, s + "2", 0.40, 0.44, 0.040, u.white, u.graphite, u.steel, [shell((0.10, 0.06, 0.06), (0.03, 0, -0.03), 0.012, u.graphite), rod((0.06, 0, 0), (0.42, 0, 0), 0.011, u.steel), rod((0.06, 0, 0), (0.16, 0, 0), 0.022, u.white)], u.graphite)
    r.hose("tube", 4, 0.036, u.black); r.hose("tube2", 4, 0.036, u.black)

    def pose(p):
        b = M(*p["at"], rx=p.get("roll", 0)); L = p["lean"]; hb = b @ M(ry=L * 0.35); r.put("hips", hb); c = hb @ M(0, 0, 0.44, ry=L * 0.65, rz=p.get("twist", 0)); r.put("chest", c, "back", "mantle"); C = c.to_3x3()
        n0 = c @ Vector((0.02, 0, 1.12)); n1 = n0 + C @ Vector((0.24, 0, 0.32)); r.put("neck", along(n0, n1) @ LAY); h = Matrix.Translation(n1) @ M(rx=p.get("tilt", 0), ry=L * 0.4, rz=p.get("pan", 0)); r.put("yoke", h); r.put("head", h @ M(z=0.39, ry=p.get("nod", 12) - L * 0.4), "strobe", *(f"{n}.{i}" for n in ("eyes", "wire") for i in range(3)))
        for s, y in (("l", 1), ("r", -1)):
            hip = hb @ Vector((0, y * 0.32, 0)); stand(r, "leg_" + s, k, hip, *p["f" + s], out=p.get("out", 0.42)); th, sh = r.o[f"leg_{s}_a"].matrix_basis, r.o[f"leg_{s}_b"].matrix_basis; i, j = th @ Vector((0.62, 0, -0.12)), sh @ Vector((0.42, 0, -0.10)); r.seg(s + "_ram", i, j); r.seg(s + "_rod", j, i)
            q = (0.34, y * 0.10, 0.10) if s + "2" not in p else p[s + "2"]; reach(r, s + "2", c @ Vector((0.18, y * 0.32, 0.42)), c @ Vector(q), C @ Vector(p.get("prick", (0.35, -0.25 * 1, 1)) if y > 0 else (lambda w: (w[0], -w[1], w[2]))(p.get("prick", (0.35, -0.25, 1)))), C @ Vector((-0.2, y, -0.5)), 0.08)
        v = p["open"]; hub = c @ Vector((-0.30, 0, 0.86))
        for i in range(10):
            y = 1 if i % 2 else -1; j = i // 2; w = min(1.0, v * (2.2 - 0.3 * j)); a = math.radians((174 - 7 * j) * (1 - w) + (13 + 25 * j) * w) * y; a += math.radians(p.get("sway", 0)); d = C @ Vector((-0.36 + 0.14 * v - 0.012 * i, math.sin(a), math.cos(a))); r.seg(f"leaf{i}", hub, hub + d, C @ Vector((0, math.cos(a), -math.sin(a)))); r.put(f"tab.{i}", r.o[f"leaf{i}"].matrix_basis); r.glow(f"tab.{i}", p.get("tabs", 0.25) if not isinstance(p.get("tabs"), list) else p["tabs"][j])
        f = M(*p["plate"]); r.put("plate", f, "corner"); r.put("scan", f @ M(z=0.38 * p.get("line", 0))); reach(r, "l", c @ Vector((0, 0.80, 0.90)), f @ Vector((-0.03, 0.46, -0.18)), f.to_3x3() @ Vector((0.4, -1, 0.3)), p.get("lp", (-0.6, 0.9, -0.7)), 0.18); a, e, w = r.at; r.bend("tube2", c @ Vector((-0.20, 0.45, 0.8)), a + Vector((-0.22, 0, -0.05)), e + Vector((-0.13, 0, -0.05)), e.lerp(w, 0.6) + Vector((-0.05, 0, -0.08)))
        g = reach(r, "r", c @ Vector((0, -0.80, 0.90)), p["stamp"], p["way"], p.get("rp", (-0.7, -0.9, 0.2)), 0.62); r.put("edge", g); a, e, w = r.at; r.bend("tube", c @ Vector((-0.20, -0.45, 0.8)), a + Vector((-0.24, 0, 0.04)), e + Vector((-0.15, 0, 0.0)), g @ Vector((0.03, 0, 0.09)))
        for n, d in (("strobe", 1), ("edge", 0.25), ("scan", 1), ("corner", 0.5), ("back", 1), *((f"wire.{i}", 1) for i in range(3))): r.glow(n, p.get(n, p.get("all", d)))
        for i in range(3): r.glow(f"eyes.{i}", 0.25 if p.get(f"wire.{i}", p.get("all", 1)) >= 0.5 else 0)
        flat = Vector((C.col[0].x, C.col[0].y, 0)).normalized(); side = Vector((-flat.y, flat.x, 0)); drift = p.get("drift", 0.0)
        for i, (y, w, n, m) in enumerate(hung): r.hang(f"rag{i}", c @ Vector((-0.24 - 0.035 * (i % 3), y, 0.93)), -flat + side * y * 0.35, side, drift * (0.7 + 0.3 * math.sin(i * 2.1)))
        for i, (x, y, n) in enumerate(lines): r.bend(f"lead{i}", *fall(c @ Vector((x, y, 0.95)), -flat + side * y * 0.8, n, 6, drift * 0.8 + 0.12 * math.sin(i * 1.7)))

    Z = 2.70; feet = lambda lx, rx, lz=0.0, rz=0.0, lp=0.0, rp=0.0, w=0.28: dict(fl=((lx, w * 1.3, lz), lp), fr=((rx, -w * 1.3, rz), rp))
    def tween(i, *ks):
        q = score(i, *[(f, {n: v for n, v in p.items() if n not in ("fl", "fr")} | {n + e: (p[n][0] if e == "t" else p[n][1]) for n in ("fl", "fr") if n in p for e in "tp"}) for f, p in ks]); q.update({n: (q.pop(n + "t"), q.pop(n + "p")) for n in ("fl", "fr")}); return q
    rest = dict(at=(0.0, 0.0, Z), lean=20.0, open=0.20, **feet(0.22, -0.20), plate=(1.18, 0.30, 3.20, 0.0, 26.0, 0.0), stamp=(0.72, -0.86, 1.86), way=(0.25, 0.05, -1), nod=16.0, pan=0.0, sway=0.0, rp=(-0.7, -0.9, 0.2), l2=(0.42, 0.10, 0.62), r2=(0.42, -0.10, 0.62), roll=0.0, tilt=0.0, out=0.42)
    def idle(i): t = i / 4 * TAU; s = math.sin(t); pose({**rest, "at": (0, 0, Z + 0.02 * s), "open": 0.20 + 0.02 * s, "drift": 0.10 * s, "wire.1": (1, 0.25, 1, 1)[i], "wire.2": (1, 1, 0.5, 1)[i], "pan": (0, 8, 0, -8)[i], "line": (0.9, 0.3, -0.3, -0.9)[i], "strobe": (1, 0.25, 0.5, 0.25)[i], "l2": (0.42, 0.10, 0.62 + 0.03 * s), "r2": (0.42, -0.10, 0.62 - 0.03 * s)})
    def walk(i):
        t = i / 6; a, b = stride(t + 0.31, 1.70, 0.46), stride(t + 0.81, 1.70, 0.46); s = math.sin(4 * math.pi * t); pose({**rest, **feet(a[0], b[0], a[1], b[1], a[2], b[2], 0.22), "at": (0.04, 0.05 * math.sin(TAU * t), Z - 0.06 + 0.05 * s), "lean": 23.0, "twist": 4 * math.cos(TAU * t), "open": 0.17 + 0.02 * s, "sway": 4 * math.sin(TAU * t), "drift": -0.22 * math.sin(TAU * t), "stamp": (0.72 - 0.20 * math.cos(TAU * t), -0.86, 1.86 + 0.03 * s), "strobe": 1 if i % 3 == 0 else 0.25, "line": math.cos(TAU * t)})
    up = {**rest, "at": (-0.25, 0.0, 2.55), "lean": -2.0, "open": 0.62, **feet(0.55, -0.62, w=0.30), "stamp": (0.55, -0.98, 5.15), "way": (0.45, 0.05, 1), "rp": (-1.0, -0.5, 0.0), "plate": (0.95, 0.70, 3.25, 0.0, 4.0, 14.0), "nod": 22.0}
    slam = {**up, "at": (0.20, 0.0, 1.88), "lean": 62.0, "open": 0.30, **feet(0.85, -0.75, w=0.36), "stamp": (2.10, -0.16, 0.02), "way": (0.12, 0.0, -1), "rp": (-0.6, -1.0, 0.6), "plate": (0.95, 1.05, 2.15, 0.0, 20.0, 30.0), "nod": 30.0}
    def attack(i): pose({**tween(i, (0, {**rest, "lean": 12.0}), (2, up), (3, slam), (4, {**slam, "at": (0.18, 0.0, 1.92)}), (6, rest)), "strobe": (0.25, 1, 1, 1, 0.5, 0.25)[i], "edge": (0.25, 0.5, 1, 1, 0.75, 0.25)[i], "tabs": (0.25, 0.5, 1, 1, 0.5, 0.25)[i], "corner": (0.5, 1, 1, 1, 0.5, 0.5)[i], "line": 0.0})
    def hit(i): q = (1, 0.4)[i]; pose({**rest, "at": (-0.12 * q, 0, Z - 0.08 * q), "lean": 20 - 22 * q, "roll": 3 * q, "tilt": -14 * q, "open": 0.20 + 0.18 * q, "drift": 0.25 * q, "wire.0": (0.25, 1)[i], "wire.2": (0.25, 1)[i], "plate": (1.05, 0.48, 3.30, 10 * q, 26 - 26 * q, 12 * q), "stamp": (0.62, -1.02, 1.95), "strobe": (0.25, 1)[i], "tabs": (1, 0.25)[i]})
    fan = {**rest, "at": (0.0, 0.0, 2.78), "lean": 4.0, "open": 1.0, **feet(0.36, -0.40, w=0.32), "plate": (1.05, 0.0, 3.45, 0.0, 6.0, 0.0), "stamp": (0.55, -1.15, 1.75), "nod": 14.0, "l2": (0.30, 0.42, 0.55), "r2": (0.30, -0.42, 0.55)}
    def special(i): pose({**tween(i, (0, {**rest, "lean": 26.0, "open": 0.20}), (1, {**fan, "open": 0.55}), (2, fan), (4, fan)), "tabs": ([0.25] * 5, [1, 0.5, 0.25, 0.25, 0.25], [0.5, 1, 1, 0.5, 0.25], [1] * 5)[i], "strobe": (0.25, 0.5, 1, 1)[i], "scan": 1, "corner": (0.5, 1, 1, 1)[i], "line": (0.9, 0.4, 0, -0.5)[i]})
    # Itemized loss: a deep lunge, and the two small arms point like barrels.
    aims = {**rest, "at": (0.05, 0.0, 2.10), "lean": 46.0, "open": 0.14, **feet(1.00, -0.95, w=0.34), "plate": (0.90, 1.00, 2.40, 0.0, 6.0, 26.0), "stamp": (-0.55, -1.30, 2.60), "way": (-0.9, -0.25, 0.1), "rp": (-0.3, -0.8, 0.9), "nod": 0.0, "l2": (0.92, 0.12, 0.86), "r2": (0.92, -0.12, 0.86), "prick": (0.72, -0.02, 0.74)}
    calm = {**rest, "prick": (0.35, -0.25, 1.0)}
    def burst(i): pose({**tween(i, (0, {**calm, **{n: v for n, v in blend({a: calm[a] for a in ("at", "lean", "stamp", "way", "l2", "r2", "nod", "plate")}, {a: aims[a] for a in ("at", "lean", "stamp", "way", "l2", "r2", "nod", "plate")}, 0.55).items()}, **feet(0.60, -0.55, w=0.30)}), (1, aims), (2, {**aims, "at": (-0.06, 0.0, 2.13), "lean": 42.0}), (3, {**aims, "at": (0.02, 0.0, 2.11)})), "strobe": (0.25, 1, 1, 0.5)[i], "line": 0.0, "edge": 0.25})
    # Close the file: it sinks between its legs, the fan opens leaf by leaf and burns, and then it claps shut.
    sunk = {**rest, "at": (0.0, 0.0, 1.55), "lean": 2.0, "open": 1.0, **feet(1.05, -1.05, w=0.85), "out": 1.0, "plate": (0.75, 0.55, 3.35, 0.0, -34.0, 0.0), "stamp": (0.45, -1.35, 3.55), "way": (0.1, -0.45, 1), "rp": (-0.4, -1.0, -0.4), "nod": -22.0, "l2": (0.20, 0.55, 0.95), "r2": (0.20, -0.55, 0.95)}
    def close(i): pose({**tween(i, (0, {**rest, "at": (0.0, 0.0, 2.30), "lean": 12.0, "open": 0.2, **feet(0.60, -0.60, w=0.5)}), (1, {**sunk, "open": 0.45, "at": (0.0, 0.0, 1.80)}), (2, {**sunk, "open": 0.75}), (3, sunk), (4, {**sunk, "at": (0.0, 0.0, 1.42), "open": 1.06}), (5, {**sunk, "at": (0.05, 0.0, 2.25), "lean": 34.0, "open": 0.02, "nod": 20.0, "plate": (1.25, 0.10, 2.75, 0.0, 55.0, 0.0), "stamp": (1.30, -0.35, 2.35), "way": (0.8, 0.5, -0.5)})), "tabs": ([0.25] * 5, [1, 0.25, 0.25, 0.25, 0.25], [1, 1, 0.5, 0.25, 0.25], [1, 1, 1, 0.75, 0.5], [1] * 5, [1] * 5)[i], "strobe": (0.25, 0.25, 0.5, 0.5, 1, 1)[i], "corner": (0.5, 0.5, 0.75, 1, 1, 1)[i], "edge": (0, 0.25, 0.5, 0.75, 1, 1)[i], "back": (0.25, 0.5, 0.75, 1, 1, 1)[i], "line": (0.9, 0.6, 0.3, 0, -0.3, 0)[i]})
    # Audit: it holds the board out to one side at the end of a straight arm, turned with its whole body, and looks along it.
    turned = {**rest, "at": (0.0, 0.0, 2.72), "lean": 10.0, "twist": 26.0, "open": 0.26, **feet(0.50, -0.45, w=0.34), "plate": (2.10, 0.85, 3.05, 0.0, 8.0, 0.0), "lp": (-0.2, 1.0, -0.3), "stamp": (-0.60, -1.10, 1.95), "way": (-0.5, -0.2, -1), "nod": 12.0, "pan": -8.0}
    def audit(i): pose({**tween(i, (0, {**rest, "twist": -18.0, "lean": 14.0, "plate": (0.80, 0.55, 3.05, 0.0, 20.0, 0.0)}), (1, turned), (2, {**turned, "twist": 30.0, "lean": 6.0}), (3, {**turned, "twist": 6.0, "plate": (2.15, 0.45, 3.00, 0.0, 0.0, 0.0), "lean": 14.0})), "line": (0.9, 0.4, 0, 0)[i], "scan": 1, "corner": (0.25, 0.5, 1, 1)[i], "strobe": (0.25, 0.25, 0.5, 1)[i], "edge": 0.25})
    # Write-off: it bows over the flat board and both small arms write, then it shows the page.
    page = {**rest, "at": (-0.10, 0.0, 2.40), "lean": 42.0, "open": 0.30, **feet(0.55, -0.55, w=0.34), "plate": (1.22, 0.10, 2.45, 0.0, 78.0, 0.0), "stamp": (0.35, -1.35, 2.75), "way": (0.2, -0.3, 1), "rp": (-0.6, -0.9, -0.3), "nod": 44.0, "l2": (0.78, 0.18, 0.30), "r2": (0.78, -0.18, 0.30), "prick": (0.55, 0.12, -1.0)}
    def writeoff(i): pose({**tween(i, (0, {**page, "at": (-0.05, 0.0, 2.58), "lean": 32.0, "open": 0.22}), (1, page), (2, {**page, "l2": (0.86, 0.02, 0.22), "r2": (0.66, -0.22, 0.34), "lean": 45.0}), (3, {**page, "at": (0.05, 0.0, 2.62), "lean": 18.0, "open": 0.5, "plate": (1.55, 0.05, 3.10, 0.0, 6.0, 0.0), "nod": 14.0, "prick": (0.35, -0.25, 1.0), "l2": (0.42, 0.20, 0.62), "r2": (0.42, -0.20, 0.62)})), "line": (0.9, 0.3, -0.4, 0)[i], "scan": 1, "corner": (0.25, 0.5, 0.75, 1)[i], "tabs": (0.25, 0.25, 0.5, 1)[i], "strobe": (0.25, 0.25, 0.25, 1)[i], "edge": (0.25, 0.5, 0.75, 1)[i]})
    down = {**rest, "at": (-0.10, 0.0, 0.36), "lean": 78.0, "roll": 12.0, "open": 0.24, "sway": 10.0, "nod": 62.0, "tilt": 24.0, "out": 0.9, "fl": ((1.05, 1.15, 0.05), 30.0), "fr": ((-1.75, -0.62, 0.05), 62.0), "plate": (1.95, 0.75, 0.10, 5.0, 82.0, 30.0), "stamp": (1.75, -0.95, 0.24), "way": (0.9, -0.35, -0.06), "l2": (0.50, 0.30, 0.30), "r2": (0.45, -0.40, 0.45)}
    def die(i): e = (0.25, 1, 0.25, 0.25, 0, 0)[i]; pose({**tween(i, (0, {**rest, "lean": -4.0, "open": 0.5}), (1, {**rest, "at": (0.0, 0.05, 2.35), "lean": 30.0, "roll": 6.0, "open": 0.8}), (3, {**down, "at": (-0.05, 0.0, 1.15), "lean": 58.0, "fl": ((0.75, 0.75, 0.0), 10.0), "fr": ((-1.05, -0.60, 0.0), 34.0), "plate": (1.6, 0.6, 1.2, 5.0, 50.0, 22.0), "stamp": (1.65, -0.80, 0.40)}), (4, down), (5, down)), "all": e, "tabs": (1, 0.5, 0.25, 0, 0, 0)[i], "scan": (1, 1, 0.5, 0.5, 0.25, 0.25)[i], "edge": 0})
    return r, dict(idle=(4, 5, True, idle), walk=(6, 7, True, walk), attack=(6, 7, False, attack), hit=(2, 10, False, hit), special=(4, 6, False, special), die=(6, 8, False, die), burst=(4, 6, False, burst), close=(6, 6, False, close), audit=(4, 6, False, audit), writeoff=(4, 6, False, writeoff)), {"quality": 58, "apart": ("attack", "special"), "skills": dict(burst=0.5, close=0.83, audit=0.75, writeoff=0.75)}


# ---------------------------------------------------------------- noon

_glass = {}
def silver(level, cracked=False):
    """Mirror: shows a dark lid, a pale horizon and salt by where it looks. `level` lets the core shine in it, from a hot spot outwards."""
    q = round(min(1, max(0, level)) * 4) / 4
    if (q, cracked) not in _glass:
        m = paint(f"silver{q}{cracked}", (0.3, 0.3, 0.3), vary=0); t = kit.Tree(m); p = kit.principled(m); at = t.node("TexCoord", 3); geo = t.node("NewGeometry", 1); eye = t.node("NewGeometry", 4)
        back = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=eye); back.node.inputs[3].default_value = -1.0
        up = t.xyz(t.node("VectorMath", 0, {"operation": "REFLECT"}, _0=back, _1=geo), 2); grain = t.noise(at, 3.0, 4.0); up = t.math("ADD", up, t.mul(t.math("SUBTRACT", grain, 0.5), 0.35)); x, y = t.xyz(at, 0), t.xyz(at, 1)
        line = lambda v, w: t.ramp(t.math("ABSOLUTE", v), w, w * 0.45); seam = t.math("MAXIMUM", line(y, 0.022), t.math("MAXIMUM", line(t.math("SUBTRACT", x, 0.52), 0.020), line(t.math("SUBTRACT", x, 0.94), 0.020))); shade = 1.0
        if cracked:
            seam = t.math("MAXIMUM", seam, t.ramp(t.node("TexVoronoi", 0, {"feature": "DISTANCE_TO_EDGE"}, Vector=at, Scale=3.4), 0.034, 0.010)); cell = t.node("SeparateColor", 0, _0=t.node("TexVoronoi", 1, Vector=at, Scale=3.4)); up = t.math("ADD", up, t.mul(t.math("SUBTRACT", cell, 0.5), 0.9)); shade = t.math("ADD", 0.35, t.mul(cell, 0.8))
        sky = t.mix(t.ramp(up, 0.12, 0.75), (*rgb("#a9b0b2"), 1), (*rgb("#46515a"), 1)); c = t.mix(t.ramp(up, -0.25, 0.10), (*rgb("#6f7472"), 1), sky)
        t.put(p.inputs["Base Color"], c); weather(m, salt=0.10, grime=0.22, streaks=0.10, scale=0.6); t.put(p.inputs["Base Color"], t.mix(seam, t.source(p.inputs["Base Color"]), (0.018, 0.018, 0.020, 1)))
        if q:
            spot = t.node("VectorMath", 1, {"operation": "DISTANCE"}, _0=at, _1=(0.66, 0.0, 0.0)); hot = t.mul(t.ramp(spot, 0.90, 0.06), t.math("ADD", 0.70, t.mul(grain, 0.55)))
            t.put(p.inputs["Emission Color"], t.mix(hot, (*rgb("#a8531c"), 1), (*rgb("#ffe6bc"), 1))); t.put(p.inputs["Emission Strength"], t.math("MULTIPLY", t.mul(q, t.math("SUBTRACT", 1.0, seam)), t.mul(shade, t.math("ADD", 0.10, t.mul(hot, 0.88))), True))
        m["ao"] = 0.5; _glass[q, cracked] = m
    return _glass[q, cracked]


def noon():
    r, u = Rig(0.7), Underwriter(0.5); N, ZC, FIRE = 16, 2.75, "#ffdca0"; rnd = random.Random(4)
    white = paint("n_white", rgb("#a5a59d")); weather(white, salt=0.45, rust=0.28, streaks=0.5, grime=0.35, scale=0.7)
    frame = paint("n_frame", rgb("#5f5b54")); weather(frame, rust=0.5, salt=0.40, grime=0.3, scale=0.7)
    burnt = paint("n_burnt", rgb("#3a3430")); weather(burnt, soot=0.4, rust=0.35, scale=0.7); red = paint("n_red", rgb("#7a3228")); weather(red, salt=0.35, grime=0.4, streaks=0.4, scale=0.7)
    tube = lambda a, b, w=0.05, m=frame: rod(a, b, w, m, 8)
    q = [(s * 0.55, t * 0.55) for s, t in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    r.part("base", [tube((x, y, 0.75), (x * 0.9, y * 0.9, 1.95), 0.07, red) for x, y in q], [tube((*q[i], 0.8 + 0.55 * j), (q[(i + 1) % 4][0] * 0.95, q[(i + 1) % 4][1] * 0.95, 1.35 + 0.55 * j), 0.035, red) for i in range(4) for j in range(2)], [tube((*q[i], z), (*q[(i + 1) % 4], z), 0.045, red) for i in range(4) for z in (0.8, 1.35)],
           cyl(0.98, 0.16, (0, 0, 0.62), mat=white), cyl(0.72, 0.20, (0, 0, 0.44), mat=burnt), cyl(0.80, 0.14, (0, 0, 1.92), mat=white), cyl(0.86, 0.07, (0, 0, 2.0), mat=frame), [shell((0.42, 0.40, 0.30), (0.85 * math.cos(a), 0.85 * math.sin(a), 0.55), 0.05, white, (0, 0, math.degrees(a))) for a in (math.pi / 3, math.pi, -math.pi / 3)],
           [pipe([(x * 0.8, y * 0.8, 0.75), (x * 1.0, y * 1.0, 0.45), (x * 1.3 + rnd.uniform(-0.2, 0.2), y * 1.3, 0.05), (x * 2.0, y * 1.5 + rnd.uniform(-0.5, 0.5), 0.03)], 0.03, burnt) for x, y in ((0.5, 0.75), (-0.8, 0.3), (0.2, -0.95), (0.9, -0.25))])
    for i in range(3):
        r.part(f"up{i}", box((1.50, 0.24, 0.22), (0.72, 0, -0.11), bevel=0.03, mat=white), disc(0.18, 0.34, (0, 0, 0), (0, 1, 0), frame), disc(0.17, 0.34, (1.45, 0, 0), (0, 1, 0), frame), [box((0.22, 0.26, 0.03), (0.35 + 0.36 * j, 0, 0.10), bevel=0.005, mat=burnt) for j in range(3)])
        r.part(f"lo{i}", box((1.75, 0.18, 0.16), (0.86, 0, -0.08), bevel=0.02, mat=frame), box((0.7, 0.21, 0.19), (0.45, 0, -0.095), bevel=0.02, mat=white), disc(0.10, 0.24, (1.72, 0, 0), (0, 1, 0), burnt)); r.part(f"pad{i}", cyl(0.36, 0.09, mat=frame, r2=0.30), cyl(0.12, 0.16, (0, 0, 0.06), mat=burnt)); r.part(f"cyl{i}", rod((0, 0, 0), (0.75, 0, 0), 0.075, burnt)); r.part(f"ram{i}", rod((0, 0, 0), (0.85, 0, 0), 0.045, u.steel))
    r.part("core", cyl(0.44, 0.22, (0, 0, 2.06), mat=burnt), [cyl(0.50, 0.10, (0, 0, z), mat=white) for z in (2.20, 3.70)], [rod((0.50 * math.cos(a), 0.50 * math.sin(a), 2.28), (0.50 * math.cos(a), 0.50 * math.sin(a), 3.72), 0.026, burnt, 8) for a in [TAU * i / 14 for i in range(14)]],
           lathe([(0.52, 3.78), (0.56, 3.84), (0.42, 4.02), (0.16, 4.10), (0.001, 4.12)], mat=burnt), rod((0, 0, 4.05), (0, 0, 4.95), 0.028, frame), [rod((0, 0, 4.42 + 0.16 * i), (0.16 * math.cos(2 * i), 0.16 * math.sin(2 * i), 4.55 + 0.16 * i), 0.014, frame) for i in range(3)], [cyl(0.535, 0.05, (0, 0, z), mat=burnt) for z in (2.72, 3.22)])
    r.lamp("fire", FIRE, lathe([(0.001, 2.28), (0.34, 2.30), (0.42, 2.6), (0.44, 3.0), (0.42, 3.45), (0.34, 3.72), (0.001, 3.74)])); r.lamp("mast", "#ff5038", ball(0.05, (0, 0, 4.97)))
    R0, R1 = 2.62, 2.86; pt = lambda R, a, z: (R * math.cos(a), R * math.sin(a), z)
    r.part("ring", kit.join([ring(R0, 0.055, white, seg=64), ring(R1, 0.045, white, (0, 0, -0.24), seg=64), ring(0.74, 0.07, frame, seg=36)]), [tube(pt(R0, TAU * i / 32, 0), pt(R1, TAU * (i + 0.5) / 32, -0.24), 0.022) for i in range(32)], [tube(pt(R1, TAU * (i + 0.5) / 32, -0.24), pt(R0, TAU * (i + 1) / 32, 0), 0.022) for i in range(32)],
           [tube(pt(0.74, a, 0), pt(R0, a, 0), 0.050, white) for a in [TAU * (i + 0.5) / 4 for i in range(4)]], [tube(pt(0.74, a, 0), pt(R1, a + 0.16, -0.24), 0.026) for a in [TAU * (i + 0.5) / 4 for i in range(4)]], [disc(0.13, 0.24, pt(R1 - 0.05, TAU * i / N, -0.12), pt(1, TAU * i / N + math.pi / 2, 0), burnt) for i in range(N)])
    for i in range(N):
        gone = i in (5,); w0, w1, L = 0.48, 0.70, 1.34
        out = [(0.10, -w0), (L, -w1), (L, w1), (0.10, w0)] if i not in (11,) else [(0.10, -w0), (L * 0.55, -w1 * 0.85), (L * 0.80, -w1 * 0.15), (L, w1 * 0.4), (L, w1), (0.10, w0)]
        if not gone: r.part(f"mirror{i}", prism(out, 0.02, (0, 0, 0.02), bevel=0.004, mat=silver(0)))
        r.part(f"back{i}", [] if gone else prism(out, 0.022, (0, 0, -0.004), bevel=0.004, mat=white), [box((L - 0.05, 0.05, 0.09), (L / 2 + 0.05, y, -0.09), bevel=0.01, mat=frame) for y in (-0.25, 0.25)], [box((0.05, w, 0.07), (x, 0, -0.08), bevel=0.01, mat=frame) for x, w in ((0.3, 0.9), (0.75, 1.05), (1.18, 1.2))], disc(0.08, 0.5, (0.05, 0, -0.06), (0, 1, 0), burnt), rod((0.0, 0, -0.10), (0.62, 0, -0.12), 0.032, u.steel))
    shards = [j for j in range(N) if j not in (5, 11)]

    def pose(p):
        b = M(*p.get("at", (0, 0, 0)), rx=p.get("br", 0), ry=p.get("bp", 0)); r.put("base", b); top = b @ M(0, 0, 0, rx=p.get("cr", 0), ry=p.get("cp", 0)); r.put("core", top, "fire", "mast"); feet = p.get("feet", [(0, 0)] * 3)
        for i in range(3):
            a = math.pi / 3 * (1 + 2 * i); d = Vector((math.cos(a), math.sin(a), 0)); out, lift = feet[i]; hip = b @ (d * 0.95 + Vector((0, 0, 0.72))); foot = d * (2.75 + out) + Vector((0, 0, 0.16 + lift)); kn, an = elbow(hip, foot, 1.45, 1.72, (0, 0, 1)); s = Vector((-d.y, d.x, 0)); r.seg(f"up{i}", hip, kn, s); r.seg(f"lo{i}", kn, an, s); r.put(f"pad{i}", Matrix.Translation(an - Vector((0, 0, 0.14))))
            lo, hi = b @ (d * 0.70 + Vector((0, 0, 1.30))), hip.lerp(kn, 0.78) + Vector((0, 0, 0.10)); r.seg(f"cyl{i}", lo, hi, s); r.seg(f"ram{i}", hi, lo, s)
        g = b @ M(0, 0, ZC + p.get("rise", 0)) @ M(rx=p.get("rr", 0), ry=p.get("tilt", 0)); r.put("ring", g); wave = p.get("wave", 0); fold, at, shine = p.get("fold", 34), p.get("phase", 0), p.get("shine", 0)
        for i in range(N):
            a = TAU * i / N; f = fold(i, a) if callable(fold) else fold + wave * math.sin(a * 2 - at); m = g @ Matrix.Rotation(a, 4, "Z") @ M(x=R1 - 0.02, z=-0.06) @ M(ry=-f); loose = p.get("loose", {}).get(i)
            if loose: m = loose
            r.put(f"back{i}", m)
            if i != 5: r.put(f"mirror{i}", m); r.o[f"mirror{i}"].data.materials[0] = silver(shine(i, a) if callable(shine) else shine, i in (2, 7, 11, 14))
        r.glow("fire", p.get("fire", 0.75)); r.glow("mast", p.get("mast", 1))

    def idle(i): t = i / 4 * TAU; pose(dict(rr=2.5 * math.sin(t), tilt=2.5 * math.cos(t), wave=11, phase=t, mast=1 if i == 0 else 0, fire=(0.75, 1, 0.75, 0.75)[i], shine=lambda n, a: 0.25 if math.sin(a * 2 - t) > 0.6 else 0))
    def attack(i):
        fold, rise, fire, light = ((44, 0.06, 0.5, 0.0), (66, 0.16, 0.5, 0.25), (78, 0.24, 0.75, 0.5), (16, -0.12, 1, 1.0), (22, -0.06, 1, 0.5), (32, 0, 0.75, 0.0))[i]
        pose(dict(fold=fold, rise=rise, fire=fire, shine=light, wave=3 if i == 5 else 0, feet=[(-0.05, 0)] * 3 if i in (1, 2) else [(0.06, 0)] * 3))
    def hit(i): k = (1, 0.4)[i]; pose(dict(rr=8 * k, tilt=-7 * k, br=2 * k, fold=lambda n, a: 34 + 24 * k * math.sin(n * 2.4), fire=(0.25, 1)[i], mast=i))
    def special(i): tilt, fold, fire, light, back = ((20, 48, 0.5, 0.25, 0), (36, 52, 1, 0.75, 0), (36, 46, 1, 1.0, 1))[i]; pose(dict(tilt=tilt, rise=(0.15, 0.35, 0.30)[i], bp=(-2, -4, -5)[i], fold=fold, fire=fire, shine=lambda n, a: light if i or math.cos(a) < 0.3 else 0))
    # Focus: the whole dish tips over and looks down at one place.
    def focus(i):
        tilt, rise, fold, light, back = ((16, 0.15, 40, 0.0, 0), (38, 0.50, 58, 0.25, -2), (54, 0.80, 68, 0.5, -4), (60, 0.72, 52, 1.0, -7))[i]
        pose(dict(tilt=tilt, rise=rise, fold=fold, fire=(0.5, 0.75, 1, 1)[i], shine=lambda n, a: light if i == 3 or math.cos(a) < 0.2 else light * 0.5, bp=back, mast=i % 2, feet=[(0.10 * i / 3, 0)] * 3))
    # Noon itself: the ring climbs to the lamp and lies flat like a second sun, brighter with each step.
    def zenith(i):
        rise, fold, fire, light, reach_ = ((0.25, 24, 0.75, 0.25, 0.25), (0.70, 14, 1, 0.5, 0.5), (1.05, 6, 1, 0.75, 0.75), (1.25, 0, 1, 1.0, 1.0), (0.10, -16, 1, 1.0, 1.0))[i]
        pose(dict(rise=rise, fold=fold, fire=fire, shine=lambda n, a: light if (n * 5) % 16 < 16 * reach_ else light * 0.5, mast=1, feet=[(-0.12 * min(i, 3) / 3, 0)] * 3 if i < 4 else [(0.10, 0)] * 3))
    def die(i):
        k = (0.0, 0.25, 0.65, 1.0, 1.0)[i]; loose = {}
        for n, j in enumerate(shards[::2]):
            if i < 1 or (n % 3 == 2 and i < 2): continue
            a = TAU * j / N; far = 3.0 + (0.5 + 0.35 * (n % 3)) * k; z = (0, 2.1, 0.9, 0.10, 0.10)[i]; loose[j] = M(far * math.cos(a + 0.15), far * math.sin(a + 0.15), z, rx=(1 - k) * 80 + 6 * (n % 2), ry=(1 - k) * 50 + 5, rz=math.degrees(a) + 40 * n * k)
        pose(dict(at=(0, 0, -0.42 * k), br=-7 * k, bp=6 * k, rr=(4, 12, 25, 25, 25)[i] * -1, tilt=(3, 8, 12, 16, 15)[i], rise=(0, -0.25, -0.85, -1.30, -1.32)[i], fold=lambda n, a: 34 + (14 - 70 * k) * abs(math.sin(n * 1.9)), fire=(1, 0.5, 0.25, 0.25, 0)[i], shine=(0.5, 0.25, 0, 0, 0)[i], mast=(1, 0, 1, 0, 0)[i], loose=loose, feet=[(0.45 * k, 0), (0.25 * k, 0), (0.55 * k, 0)]))
    return r, dict(idle=(4, 5, True, idle, 1), attack=(6, 7, False, attack, 1), hit=(2, 10, False, hit, 1), special=(3, 4, False, special, 5), die=(5, 6, False, die, 1), zenith=(5, 5, False, zenith, 1), focus=(4, 5, False, focus, 5)), {"quality": 72, "same": {"walk": "idle"}, "apart": ("attack", "special"), "skills": dict(zenith=0.8, focus=0.75)}


# ---------------------------------------------------------------- the operator's helpers

class Bench:
    """What an operator has: other people's machines, tape and wire."""
    def __init__(self, k=1.6):
        self.shell = paint("b_shell", rgb("#8b8574")); weather(self.shell, grime=0.55, wear=0.45, rust=0.12, scale=k)
        self.olive = paint("b_olive", rgb("#5d6049")); weather(self.olive, grime=0.5, wear=0.5, rust=0.25, mud=0.10, scale=k)
        self.metal = paint("b_metal", rgb("#76777a"), metal=1); weather(self.metal, rust=0.35, grime=0.45, scale=k)
        self.dark = paint("b_dark", rgb("#363532")); weather(self.dark, dust=0.30, wear=0.3, scale=k)
        self.tape = paint("b_tape", rgb("#8d9294"), vary=0.05); self.wire = paint("b_wire", rgb("#6f3024"), vary=0.05); self.wire2 = paint("b_wire2", rgb("#3e5f63"), vary=0.05); self.copper = paint("b_copper", rgb("#7a4e33"), metal=1)
        self.sign = stripes("b_sign", rgb("#8e8878"), rgb("#69291f"), 0.10, grime=0.45, rust=0.40, wear=0.4, scale=k)


def helper_drone():
    r, h = Rig(), Bench(2.0); Z = 1.62; arms = [(math.cos(a), math.sin(a)) for a in [math.pi / 4 + math.pi / 2 * i for i in range(4)]]; HUB = 0.33
    blur = paint("blur", rgb("#6d6f70"), alpha=0.26, vary=0); blur["ao"] = 0
    r.part("body", shell((0.34, 0.20, 0.10), (0, 0, -0.05), 0.035, h.shell), box((0.13, 0.214, 0.104), (-0.04, 0, -0.052), bevel=0.012, mat=h.tape), shell((0.18, 0.13, 0.06), (-0.02, 0, 0.045), 0.015, h.olive), box((0.10, 0.09, 0.035), (-0.02, 0, 0.102), bevel=0.006, mat=h.dark), label("H8H", 0.06, (0.095, 0, 0.055), (0, 0, 1), h.dark),
           [rod((0.04 * x, 0.04 * y, 0.01), (HUB * x, HUB * y, 0.03), 0.017, h.metal) for x, y in arms], [cyl(0.034, 0.075, (HUB * x, HUB * y, 0.0), mat=h.dark) for x, y in arms], [ring(0.172, 0.013, h.shell if i != 2 else h.olive, (HUB * x, HUB * y, 0.045), seg=28) for i, (x, y) in enumerate(arms)], [rod((HUB * x - 0.17 * y, HUB * y + 0.17 * x, 0.045), (HUB * x + 0.17 * y, HUB * y - 0.17 * x, 0.045), 0.008, h.metal) for x, y in arms],
           pipe([(-0.10, 0.04, 0.08), (-0.18, 0.05, 0.14), (-0.20, 0.02, 0.34)], 0.007, h.dark), pipe([(0.02, 0.05, 0.10), (0.10, 0.13, 0.13), (0.20, 0.20, 0.06)], 0.009, h.wire), pipe([(-0.06, -0.05, 0.10), (-0.14, -0.13, 0.12), (-0.21, -0.22, 0.06)], 0.009, h.wire2), [pipe([(-0.10, y, -0.04), (-0.13, y * 1.5, -0.13), (0.13, y * 1.5, -0.13), (0.10, y, -0.04)], 0.009, h.metal, smooth=False) for y in (-0.10, 0.10)])
    r.part("probe", shell((0.10, 0.09, 0.07), (0, 0, -0.035), 0.015, h.dark), [rod((0.04, y, -0.005), (0.24, y * 1.25, -0.035), 0.009, h.copper) for y in (-0.035, 0.035)], [ring(0.017, 0.006, h.copper, (0.09 + 0.03 * j, y * 1.08, -0.012 - 0.004 * j), (1, 0, 0), 12) for y in (-0.035, 0.035) for j in range(3)])
    r.lamp("eye", GREEN, box((0.02, 0.10, 0.035), (0.172, 0, -0.015), bevel=0.008)); r.lamp("arc", GREEN, ball(0.030, (0.255, 0, -0.037))); r.lamp("tail", GREEN, box((0.016, 0.04, 0.02), (-0.172, 0, 0.0), bevel=0.004))
    for i, (x, y) in enumerate(arms): r.part(f"rotor{i}", cyl(0.158, 0.004, mat=blur, bevel=0), [box((0.30, 0.022, 0.006), (0, 0, 0.004), (0, 0, a), 0.002, h.dark) for a in (0,)], cyl(0.02, 0.02, mat=h.metal))

    def pose(p):
        b = M(*p["at"], rx=p.get("roll", 0), ry=p.get("pitch", 0), rz=p.get("yaw", 0)); r.put("body", b, "eye", "tail"); g = b @ M(0.06, 0, -0.085, ry=p.get("aim", 8)); r.put("probe", g, "arc")
        for i, (x, y) in enumerate(arms): r.put(f"rotor{i}", b @ M(HUB * x, HUB * y, 0.078, rz=p.get("spin", 0) * (1 if i % 2 else -1) + 40 * i))
        for n in ("eye", "tail"): r.glow(n, p.get("eye", 1))
        r.show(p.get("arc", 0) > 0, "arc"); r.glow("arc", p.get("arc", 0))
    def idle(i): t = i / 4 * TAU; pose(dict(at=(0, 0, Z + 0.03 * math.sin(t)), roll=2 * math.sin(t), pitch=1.5 * math.cos(t), spin=43 * i, eye=1 if i else 0.5))
    def walk(i): t = i / 4 * TAU; pose(dict(at=(0, 0, Z + 0.02 * math.sin(t)), roll=2 * math.sin(t), pitch=15, spin=43 * i, aim=0))
    def shot(i): x, tip, arc = ((-0.06, -8, 0.25), (-0.12, -14, 0.5), (0.10, 10, 1), (0.04, 4, 0.5), (0, 0, 0))[i]; pose(dict(at=(x, 0, Z), pitch=tip, spin=43 * i, arc=arc, aim=10 - tip))
    def surge(i): arc = (0.25, 0.5, 1, 1, 0)[i]; pose(dict(at=(0, 0, Z + (0.05, 0.12, 0.16, 0.10, 0)[i]), roll=(3, -4, 4, -3, 0)[i], spin=43 * i, arc=arc, aim=30, eye=(0.25, 1, 0.5, 1, 1)[i]))
    def hit(i): k = (1, 0.4)[i]; pose(dict(at=(-0.08 * k, 0.04 * k, Z - 0.05 * k), roll=24 * k, pitch=-12 * k, spin=43 * i, eye=(0.25, 1)[i]))
    def die(i): k = (0, 0.12, 0.45, 0.93, 1.0, 1.0)[i]; pose(dict(at=(0.03 * i, -0.06 * i, 0.155 + (Z - 0.155) * (1 - k) + (0.07 if i == 4 else 0)), roll=(20, 55, 118, 160, 172, 166)[i], pitch=(5, 14, 22, 12, 8, 10)[i], yaw=(0, 30, 90, 140, 150, 152)[i], spin=43 * min(i, 3), eye=(1, 0.5, 1, 0.25, 0, 0)[i], arc=(0, 0.5, 0, 0, 0, 0)[i]))
    return r, dict(idle=(4, 10, True, idle), walk=(4, 12, True, walk), attack=(5, 10, False, shot), hit=(2, 10, False, hit), special=(5, 10, False, surge), die=(6, 11, False, die)), {}


def helper_turret():
    r, h = Rig(), Bench(1.6); TOP = 0.74
    for i in range(3): r.part(f"leg{i}", box((0.42, 0.045, 0.028), (0.21, 0, -0.014), bevel=0.006, mat=h.olive), box((0.46, 0.028, 0.022), (0.55, 0, -0.011), bevel=0.004, mat=h.metal), box((0.05, 0.065, 0.05), (0.41, 0, -0.025), bevel=0.008, mat=h.dark), box((0.05, 0.03, 0.03), (0.80, 0, -0.015), bevel=0.004, mat=h.dark), box((0.07, 0.05, 0.034), (0.22, 0, -0.017), bevel=0.004, mat=h.tape))
    r.part("post", cyl(0.055, 0.10, (0, 0, -0.05), mat=h.dark), cyl(0.035, 0.30, (0, 0, -0.28), mat=h.metal), cyl(0.085, 0.03, (0, 0, 0.05), mat=h.metal))
    r.part("cell", shell((0.20, 0.15, 0.16), (0, 0, 0), 0.012, h.dark), box((0.205, 0.155, 0.03), (0, 0, 0.10), bevel=0.004, mat=h.olive), [cyl(0.014, 0.03, (x, 0.03, 0.155), mat=h.copper) for x in (-0.06, 0.06)], box((0.206, 0.05, 0.162), (0, 0, 0), bevel=0.004, mat=h.tape)); r.hose("w0", 4, 0.010, h.wire); r.hose("w1", 4, 0.010, h.wire2)
    r.part("gun", shell((0.30, 0.12, 0.13), (0.0, 0, 0.0), 0.02, h.olive), box((0.11, 0.128, 0.134), (-0.06, 0, -0.002), bevel=0.006, mat=h.tape), rod((0.10, 0, 0.075), (0.62, 0, 0.075), 0.020, h.metal), rod((0.14, 0, 0.075), (0.40, 0, 0.075), 0.034, h.dark), [ring(0.036, 0.006, h.metal, (0.18 + 0.05 * i, 0, 0.075), (1, 0, 0), 14) for i in range(5)], cyl(0.030, 0.06, mat=h.metal), box((0.14, 0.05, 0.05), (-0.20, 0, 0.03), bevel=0.01, mat=h.metal),
           shell((0.16, 0.10, 0.15), (0.0, 0.115, -0.01), 0.012, h.shell), pipe([(0.0, 0.11, 0.14), (0.02, 0.08, 0.19), (0.04, 0.03, 0.14)], 0.018, h.copper), mv(facing((1, 0, 0), (0.15, 0, 0.05)), prism([(-0.21, -0.06), (-0.17, 0.18), (0.0, 0.24), (0.17, 0.18), (0.21, -0.06), (0.10, -0.13), (-0.10, -0.13)], 0.014, bevel=0.003, mat=h.sign)),
           pipe([(-0.12, -0.05, 0.12), (-0.14, -0.06, 0.24), (-0.13, -0.05, 0.46)], 0.007, h.dark), box((0.07, 0.06, 0.05), (-0.03, -0.075, 0.12), bevel=0.01, mat=h.dark))
    r.lamp("eye", GREEN, disc(0.026, 0.03, (0.012, -0.085, 0.146), (1, 0, 0), h.dark), box((0.05, 0.03, 0.014), (-0.04, 0, 0.132), bevel=0.003)); r.lamp("mouth", GREEN, disc(0.026, 0.02, (0.625, 0, 0.075), (1, 0, 0), h.dark))

    def pose(p):
        top = Vector((*p.get("lean", (0, 0)), p.get("z", TOP))); s = p.get("spread", 1.0); tip = p.get("fall", 0); b = Matrix.Translation(top) @ M(rx=tip); r.put("post", b)
        for i in range(3): a = TAU * i / 3 + math.pi; reach_ = 0.46 * s + 0.05; foot = Vector((reach_ * math.cos(a), reach_ * math.sin(a), 0.02)); hip = b @ Vector((0.05 * math.cos(a), 0.05 * math.sin(a), -0.02)); r.seg(f"leg{i}", hip, foot if not tip else Vector((foot.x * 1.4, foot.y * 1.3 - 0.35 * math.sin(math.radians(tip)), 0.03)), (-math.sin(a), math.cos(a), 0))
        g = b @ M(p.get("kick", 0), 0, 0.09, ry=p.get("pitch", 3), rz=p.get("yaw", 0), rx=p.get("gr", 0)); r.put("gun", g, "eye", "mouth"); c = M(-0.30, 0.20, 0, rz=24); r.put("cell", c)
        for n, y in (("w0", 0.06), ("w1", -0.06)): q = g @ Vector((-0.18, y * 0.4, 0.03)); w = c @ Vector((y, 0.03, 0.18)); r.bend(n, q, q + Vector((-0.07, 0, -0.10)), w + Vector((0.03, y * 0.6, 0.10)), w)
        r.glow("eye", p.get("eye", 1)); r.show(p.get("mouth", 0) > 0, "mouth"); r.glow("mouth", p.get("mouth", 0))
    def idle(i): t = i / 6 * TAU; pose(dict(yaw=16 * math.sin(t), pitch=3 + 2 * math.cos(t), eye=(1, 1, 0.5, 1, 1, 0.5)[i]))
    def shot(i): kick, tilt, m = ((0, 5, 0), (0.01, 6, 0.25), (-0.07, -4, 1), (-0.03, 0, 0.5), (0, 3, 0))[i]; pose(dict(kick=kick, pitch=tilt, mouth=m, lean=(kick * 0.3, 0)))
    def hit(i): k = (1, 0.4)[i]; pose(dict(yaw=24 * k, pitch=-14 * k, lean=(-0.04 * k, 0), eye=(0.25, 1)[i]))
    def unfold(i): k = ease(i / 5); pose(dict(spread=0.15 + 0.85 * k, z=0.86 - 0.12 * k, pitch=78 - 75 * k, yaw=-50 + 50 * k, eye=(0, 0, 0.25, 0.5, 0.25, 1)[i]))
    def die(i): k = ease(i / 4); pose(dict(z=TOP - 0.62 * k, fall=(6, 25, 55, 84, 80, 80)[i], lean=(0.04 * k, 0.22 * k), spread=1 + 0.25 * k, pitch=3 + 14 * k, gr=20 * k, yaw=-18 * k, eye=(0.25, 1, 0.25, 0, 0, 0)[i]))
    return r, dict(idle=(6, 6, True, idle), attack=(5, 12, False, shot), hit=(2, 10, False, hit), special=(6, 10, False, unfold), die=(6, 11, False, die)), {"same": {"walk": "idle"}}


# ---------------------------------------------------------------- run

MACHINES = {f.__name__: f for f in (tote, picker, shiftlead, adjuster, lossadjuster, noon, helper_drone, helper_turret)}
METRES = dict(tote=0.9, picker=1.2, shiftlead=1.6, adjuster=1.39, lossadjuster=2.74, helper_drone=1.5)
LIFT = dict(lossadjuster=0.5, shiftlead=0.7)
DIM = dict(lossadjuster=0.42, shiftlead=0.42)
FINE = dict(lossadjuster=92, shiftlead=84)
BLOW = dict(tote=0.55, picker=0.52, shiftlead=0.52, adjuster=0.52, lossadjuster=0.52, noon=0.52, helper_drone=0.42, helper_turret=0.42)
ALSO = dict(run="walk", cast="special", work="special", shoot="attack")


def also(sheet, pairs):
    """Second names for animations, so that every motion of the client finds a picture."""
    for new, old in pairs.items():
        if old in sheet.anims: sheet.anims.setdefault(new, dict(sheet.anims[old]))


def dim(sheet, share):
    """Darkens the paint of every frame and leaves the lamps alone: strong lamps of a room bleach large bodies."""
    if not share: return sheet
    add, tint = sheet.add, share * np.array([1.0, 0.97, 0.92], "f")
    def darker(f):
        k = np.clip((f["g"] - 0.12) / 0.16, 0, 1)[..., None]; soot = 0.5 + 0.5 * np.clip(f["h"] / 1.1, 0, 1)[..., None]
        return add({**f, "rgb": f["rgb"] * (k + (1 - k) * tint * soot)})
    sheet.add = darker; return sheet


def lift(sheet, share):
    """How strongly the painter lifts this body out of the dark. Black paint needs less than 1."""
    if share: p = Path(f"{sheet.path}.json"); d = json.loads(p.read_text()); d["lift"] = share; p.write_text(json.dumps(d, separators=(",", ":")))


def main():
    args = kit.args(); value = lambda flag, other=None: args[args.index(flag) + 1] if flag in args else other
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or not args[i - 1].startswith("--"))] or list(MACHINES); look, zoom = value("--look"), float(value("--zoom", 1))
    for name in names:
        name, _, big = name.partition("=")
        _lit.clear(); _glass.clear(); kit.reset(samples=12 if look or big else 24); rig, anims, opts = MACHINES[name]()
        if big:
            sheet = dim(kit.Sheet(f".build/look/mb/{name}-big"), DIM.get(name)); rig.root.scale = (zoom,) * 3
            for w in big.split(","):
                a, i = w.split(":"); anims[a][3](int(i))
                for n, f in enumerate(kit.shoot(rig.root, [int(d) for d in value("--dirs", "1,7,5").split(",")])): sheet.names[f"{a}{i}_{n}"] = sheet.add(f)
            sheet.save(); continue
        sheets = {}
        for a, (n, fps, loop, pose, *dirs) in anims.items():
            if look and a not in look.split(","): continue
            if "--part" in args and value("--part") != ("b" if a in opts.get("apart", ()) else "c" if a in opts.get("skills", {}) else "a"): continue
            blow = opts.get("skills", {}).get(a); full = name + ("_b" if a in opts.get("apart", ()) else "_c" if blow else "")
            if full not in sheets: sheets[full] = dim(kit.Sheet(f"{value('--to', '.build/look/mb' if look else 'art/beasts')}/{full}", quality=FINE.get(name, opts.get("quality", 84))), DIM.get(name))
            extra = {"metres": METRES[name]} if a == "walk" else {"hit": BLOW[name]} if a == "attack" else {"hit": blow} if blow else {"hit": opts["lands"]} if a == "special" and "lands" in opts else {}
            sheets[full].anim(a, rig.root, n, pose, fps, loop, *dirs, **extra)
        for sheet in sheets.values(): also(sheet, opts.get("same", {})); also(sheet, ALSO); sheet.save(); lift(sheet, LIFT.get(name))


if __name__ == "__main__": main()

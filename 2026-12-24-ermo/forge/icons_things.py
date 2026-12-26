"""What every item looks like: a source, a pose, some dirt. `THINGS[icon]()` returns a mesh and how to picture it."""
import math, random
import bpy, numpy as np
from mathutils import Matrix, Vector
import kit
from kit import ball, box, cyl, grid, lathe, noise3, paint, pipe, prism, rgb, texture
from icons import lay, one, points, stand

THINGS = {}


def thing(name, **how):
    def keep(fn): THINGS[name] = lambda: (fn(), how); return fn
    return keep


def dirty(o, seed=0, **amounts):
    if amounts: kit.weather(o, seed=seed, scale=0.9, **{k: min(0.85, v * 1.45) for k, v in {**dict(grime=0.24), **amounts}.items()})
    return o


def ph(name, id, pose, dirt={}, **how):
    """A Poly Haven model."""
    THINGS[name] = lambda: (dirty(pose(one(kit.ph_model(id))), len(name), **dirt), how)


L = lambda **k: lambda o: lay(o, **k)
U = lambda yaw=-32, pitch=0, roll=0: lambda o: stand(o, yaw, pitch, roll)

def fat(o, k=1.5):
    """A thin tool with more body, so that it still shows when it is small."""
    p = points(o); a = np.argsort(-(p.max(0) - p.min(0))); m = Matrix.Identity(4); m[a[1]][a[1]], m[a[2]][a[2]] = k, k * 1.2; o.data.transform(m); return o


ph("tools/pry_bar", "crowbar_01", lambda o: lay(fat(o, 1.7)), dict(rust=0.25, grime=0.2))
ph("tools/bolt_cutter", "bolt_cutters_01", L(), dict(grime=0.3))
ph("tools/gas_torch", "propane_torch", L(), dict(grime=0.25))
ph("tools/survey_set", "retro_multimeter", U(-25), dict(grime=0.25))
ph("weapons/post_maul", "sledgehammer_01", L(), dict(grime=0.2, rust=0.2))
ph("raw/dented_tin", "can_rusted", U(150, 0, 8), dict(rust=0.45, grime=0.3))
ph("goods/diesel", "metal_jerrycan", U(-38), dict(rust=0.2, grime=0.35))
ph("works/generator_set", "portable_generator", U(-35), dict(rust=0.2, grime=0.3))
ph("parts/circuit_board", "circuit_board", L(lean=20, roll=-25), dict(dust=0.2))


# ---------------------------------------------------------------- shapes and stuff

STUFF = {  # colour, metal, roughness, glow, alpha
    "iron": ("#5d5a56", 0.9, 0.5), "steel": ("#a3a39e", 1, 0.3), "chrome": ("#d5d8da", 1, 0.08), "dark": ("#303232", 0.7, 0.45), "brass": ("#b98f48", 1, 0.32), "copper": ("#c06a3c", 1, 0.3), "rubber": ("#232322", 0, 0.7),
    "black": ("#262727", 0, 0.4), "paper": ("#cdc3a8", 0, 0.9), "leather": ("#70452a", 0, 0.55), "cloth": ("#77756d", 0, 0.95), "wood": ("#73512f", 0, 0.7), "red": ("#9a2f22", 0, 0.4), "olive": ("#555b3c", 0, 0.5), "grey": ("#7d8280", 0, 0.45), "cream": ("#d8cfb6", 0, 0.5),
    "yellow": ("#c9962b", 0, 0.4), "blue": ("#3f6886", 0, 0.4), "teal": ("#4fe6cf", 0, 0.2, 2.2), "amber": ("#ffa63a", 0, 0.3, 2.6), "white": ("#f2f6ff", 0, 0.3, 3.0), "hot": ("#ff5a1e", 0, 0.5, 3.0), "glass": ("#cfe0dd", 0, 0.04, 0, 0.30), "salt": ("#e6e4de", 0, 0.8), "ink": ("#1c1b19", 0, 0.8), "orange": ("#c9581f", 0, 0.45)}


def M(kind, color=None, metal=None, rough=None, glow=None, alpha=None):
    """A material by name, or a variation of it."""
    c, m, r, g, a = (*STUFF[kind], *(0, 1)[len(STUFF[kind]) - 3:])[:5] if len(STUFF[kind]) >= 3 else None
    c, m, r, g, a = color or c, m if metal is None else metal, r if rough is None else rough, g if glow is None else glow, a if alpha is None else alpha
    name = f"{c}{m}{r}{g}{a}"; got = bpy.data.materials.get(name)
    if got: return got
    n = paint(name, rgb(c), m, 0, a, vary=0.16); p = kit.principled(n); p.inputs["Roughness"].default_value = r
    if g: p.inputs["Emission Color"].default_value = (*rgb(c), 1); p.inputs["Emission Strength"].default_value = g
    if g < 0.6 and a > 0.95 and kind != "ink":   # nothing is of one tone: blotches, uneven gloss, a fine skin
        t = kit.Tree(n); at = t.node("TexCoord", 3); mid, fine = t.noise(at, 5.5, 6.0, 0.68), t.noise(at, 48.0 if kind != "wood" else 20.0, 4.0, 0.7); k = 0.55 if kind in ("cloth", "leather", "wood", "paper", "iron") else 0.34
        v = t.math("ADD", 1 - k * 0.62, t.mul(t.ramp(mid, 0.28, 0.74), k)); v = t.mul(v, t.math("ADD", 0.86, t.mul(fine, 0.28))); c_ = t.source(p.inputs["Base Color"]); t.put(p.inputs["Base Color"], t.mix(1.0, c_, t.node("CombineColor", _0=v, _1=v, _2=v), "MULTIPLY"))
        t.put(p.inputs["Roughness"], t.math("ADD", max(0.04, r * 0.72), t.mul(mid, max(0.10, r * 0.60)))); t.put(p.inputs["Normal"], t.node("Bump", Strength={"cloth": 0.42, "leather": 0.30, "wood": 0.32, "rubber": 0.16, "iron": 0.26}.get(kind, 0.07), Distance=0.012, Height=fine))
    return n


def loft(rings, mat=None, smooth=40, caps=True):
    """Joins outlines of equal length: a list of lists of points."""
    n = len(rings[0]); v = [p for r in rings for p in r]; f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)]
    if caps: f += [tuple(range(n))[::-1], tuple((len(rings) - 1) * n + i for i in range(n))]
    o = kit._mesh("loft", v, f, mat, smooth); import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o


def beam(sections, mat=None, k=0.25, n=4):
    """A bar along x with a rounded rectangular section that changes: [(x, half_y, half_z, middle_z), ...]."""
    rings = []
    for x, hy, hz, mz in sections:
        r = min(hy, hz) * k * 2; ring = []
        for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for i in range(n): a = math.radians(a0 + 90 * i / (n - 1)); ring.append((x, sx * (hy - r) + r * math.cos(a), mz + sz * (hz - r) + r * math.sin(a)))
        rings.append(ring)
    return loft(rings, mat)


def rod(a, b, r, mat=None, r2=None, seg=20):
    """A cylinder from a to b."""
    a, b = Vector(a), Vector(b); d = b - a; o = cyl(r, d.length, r2=r2, seg=seg, mat=mat, bevel=min(r * 0.25, 0.02)); o.data.transform(Matrix.Translation(a) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()); return o


def torus(R, r, mat=None, at=(0, 0, 0), rot=(0, 0, 0), seg=48, part=1.0, squash=1.0):
    fn = lambda u, v: ((R + r * math.cos(v * 6.2832)) * math.cos(u * 6.2832 * part), (R + r * math.cos(v * 6.2832)) * math.sin(u * 6.2832 * part), r * squash * math.sin(v * 6.2832)); return kit._done(grid(fn, seg, 14), at, rot, mat, 180)


_font = None
def words(text, size, at, rot=(90, 0, 0), mat=None, name="BarlowCondensed-SemiBold", thick=0.002):
    """Printed letters. By default they stand on the side that faces -y."""
    face = kit.font(name); c = bpy.data.curves.new("words", "FONT"); c.body = text; c.size = size; c.font = face; c.align_x = c.align_y = "CENTER"; c.extrude = thick; c.space_line = 0.85
    o = bpy.data.objects.new("words", c); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = [math.radians(a) for a in rot]; o.data.materials.append(mat or M("ink")); return o


def lump(r, seed=0, rough=0.35, mat=None, at=(0, 0, 0), squash=(1, 1, 1), sub=4, sharp=0):
    """A stone or a clod."""
    import bmesh
    rnd = random.Random(seed); planes = [(Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), rnd.uniform(0.62, 0.95)) for _ in range(14)]
    def build(bm):
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        for v in bm.verts:
            p = v.co.copy(); q = p
            if sharp:
                for n, d in planes: e = q.dot(n) - d; q = q - n * e * sharp if e > 0 else q
            k = 1 + rough * (noise3(p.x * 1.4 + seed, p.y * 1.4, p.z * 1.4) + 0.5 * noise3(p.x * 3.4, p.y * 3.4 + seed, p.z * 3.4) + 0.22 * noise3(p.x * 9, p.y * 9, p.z * 9 + seed)); v.co = Vector((q.x * squash[0], q.y * squash[1], q.z * squash[2])) * r * k
    return kit._done(kit._bm("lump", build), at, mat=mat, angle=180 if not sharp else 30)


def crumple(w, h, mat, seed=0, amp=0.18, scale=2.0, thick=0.02, curl=0.0, n=56):
    """A piece of cloth thrown down, lying in xy."""
    def fn(u, v):
        x, y = (u - 0.5) * w, (v - 0.5) * h; e = 0.06 * noise3(x * 3 + seed, y * 3, 1.7); fold = abs(noise3(x * scale + seed, y * scale, seed)) * 1.3 + 0.35 * noise3(x * scale * 2.6, y * scale * 2.6 + seed, 3.1)
        return (x * (1 - 0.18 * amp * 4 * abs(v - 0.5)) + e, y + 0.05 * noise3(x * 4, y * 4 + seed, 8), amp * fold + curl * (x * x + y * y))
    return grid(fn, n, n, thick, mat)


def roll(length, r, mat, turns=5, tail=0.5, thick=0.03, across=0.0, seed=0):
    """Something rolled up, along x, with a loose end in front."""
    total = turns * 2 * math.pi
    def fn(u, v):
        x = (v - 0.5) * length * (1 + across * noise3(u * 4, v * 2, seed) * 0.1)
        if u < 0.86: a = u / 0.86 * total; q = r * (0.22 + 0.78 * a / total); return (x, q * math.sin(a), q * math.cos(a) * -1 + r)
        t = (u - 0.86) / 0.14; return (x, -t * tail, 0.012 + 0.02 * math.sin(t * 5 + v * 2))
    return grid(fn, 220, 10, thick, mat, 60)


def folded(mats, w=1.0, d=0.72, t=0.075, seed=0):
    """A stack of folded cloth."""
    out = []
    for i, m in enumerate(mats):
        def fn(u, v, i=i):
            a = u * 2 * math.pi; q = 6; sx = math.copysign(abs(math.cos(a)) ** (2 / q), math.cos(a)); sz = math.copysign(abs(math.sin(a)) ** (2 / 2.4), math.sin(a)); y = (v - 0.5) * d; wob = 0.018 * noise3(u * 5 + i * 3 + seed, v * 4, i)
            return (sx * w / 2 * (1 + wob * 1.5), y * (1 + 0.3 * wob), (i + 0.5) * t * 1.96 + sz * t + wob * (1.2 if i == len(mats) - 1 else 0.4))
        out.append(grid(fn, 64, 24, 0.0, m, 60)); out.append(box((w * 0.96, d * 0.985, t * 1.5), (0, 0, i * t * 1.96 + 0.02), bevel=0.03, mat=m))
    return out


def bottle(r, h, neck, glass, fluid=None, level=0.6, cap=None, label=None, text=None, at=(0, 0, 0), shoulder=0.72):
    out = [lathe([(0.001, 0), (r * 0.94, 0), (r, h * 0.03), (r, h * shoulder), (r * 0.86, h * (shoulder + 0.06)), (neck, h * (shoulder + 0.13)), (neck, h)], at, mat=glass, seg=40)]
    if fluid: out.append(lathe([(0.001, h * 0.02), (r * 0.9, h * 0.02), (r * 0.92, h * level), (0.001, h * level)], at, mat=fluid, seg=40))
    if cap: out.append(cyl(neck * 1.25, h * 0.16, (at[0], at[1], at[2] + h * 0.93), mat=cap, bevel=0.01))
    if label: out.append(kit._done(grid(lambda u, v: ((r * 1.012) * math.sin((u - 0.5) * 4.0), -(r * 1.012) * math.cos((u - 0.5) * 4.0), h * (0.14 + 0.44 * v)), 30, 2), at, mat=label))
    if text: out.append(words(text, r * 0.62, (at[0], at[1] - r * 1.03, at[2] + h * 0.36)))
    return out


def sheet_of(w, h, mat, curl=0.10, seed=0, n=24):
    """Paper lying in xy with a lifted corner."""
    return grid(lambda u, v: ((u - 0.5) * w, (v - 0.5) * h, curl * (max(0, u + v - 1.35) ** 2 * 2.4 + 0.25 * noise3(u * 2 + seed, v * 2, seed) + 0.5 * (v - 0.5) ** 2)), n, n, 0.008, mat)


def rows(n, w, h, top, mat, seed=0, left=None):
    """Lines of writing on a sheet in xy."""
    rnd = random.Random(seed); return [box((w * rnd.uniform(0.45, 1) if left is None else w * left, h, 0.004), ((-w / 2 + w * 0.5) if left is None else 0, top - i * h * 2.6, 0.012 + 0.02 * abs(top - i * h * 2.6)), bevel=0, mat=mat) for i in range(n)]


# ---------------------------------------------------------------- raw things

HANG = L(lean=38, roll=-12)
B = dict(grime=0.25)


@thing("raw/scrap_iron")
def _():
    r = M("iron"); o = [box((1.1, 0.7, 0.05), (0, 0, 0.1), (14, 6, 20), mat=r), rod((-0.6, -0.4, 0.2), (0.7, 0.2, 0.5), 0.08, r), torus(0.27, 0.07, r, (0.28, -0.34, 0.40), (70, 0, 30)), box((0.09, 1.1, 0.09), (-0.24, 0.1, 0.24), (0, 24, -34), mat=r), box((0.6, 0.35, 0.03), (0.3, 0.2, 0.44), (-24, 28, 60), mat=r)]
    o += [pipe([(-0.5 + 0.03 * i, -0.42 + 0.13 * math.sin(i * 0.9), 0.36 + 0.13 * math.cos(i * 0.9)) for i in range(30)], 0.024, r), cyl(0.2, 0.14, (-0.42, 0.24, 0.25), (20, 30, 0), mat=r, seg=6)]; return stand(dirty(one(o), 3, rust=0.75, grime=0.3, wear=0.4), -20)


def wire(mat, seed=0, n=9, R=0.62, r=0.03, tie=None):
    rnd = random.Random(seed); o = []
    for i in range(n): a = rnd.uniform(-0.09, 0.09); b = rnd.uniform(-0.09, 0.09); q = R * rnd.uniform(0.86, 1.08); o.append(pipe([(q * math.cos(t) * 1.12 + a, q * math.sin(t) + b, 0.05 + 0.028 * i + 0.05 * math.sin(t * 2 + i)) for t in [k * 6.2832 / 24 for k in range(25)]], r, mat))
    if tie: o += [torus(0.17, 0.035, tie, (x, y, 0.17), (90, 0, z)) for x, y, z in ((R * 1.1, 0, 0), (-R * 1.1, 0, 0))]
    return o


thing("raw/copper_wire", tone=0.40)(lambda: stand(one(wire(M("copper"), 2, 12, 0.6, 0.032) + [pipe([(0.6, 0, 0.1), (0.95, -0.35, 0.1), (0.7, -0.75, 0.05), (1.05, -0.95, 0.2)], 0.032, M("copper"))]), -30, 22))
thing("raw/rag")(lambda: stand(dirty(one([crumple(1.4, 1.1, M("cloth", "#8d7f6c"), 4, 0.34, 1.6), kit._done(crumple(0.9, 0.8, M("cloth", "#5d6b72"), 9, 0.32, 2.0), (0.25, -0.2, 0.18))]), 2, grime=0.5), -20, 26))


def cell(at=(0, 0, 0), r=0.17, h=1.0, body="black", band="amber", cap="steel", glow=None):
    return [cyl(r, h * 0.86, at, mat=M(body), bevel=0.02), cyl(r * 1.015, h * 0.13, (at[0], at[1], at[2] + h * 0.60), mat=M(band) if glow is None else glow, bevel=0.004), cyl(r * 1.02, h * 0.05, (at[0], at[1], at[2] + h * 0.02), mat=M(cap), bevel=0.01), cyl(r * 0.96, h * 0.05, (at[0], at[1], at[2] + h * 0.85), mat=M(cap), bevel=0.012), cyl(r * 0.42, h * 0.08, (at[0], at[1], at[2] + h * 0.89), mat=M(cap), bevel=0.012)]


UP45 = L(lean=52, roll=0)
thing("raw/spent_cell", tone=0.30)(lambda: lay(dirty(one(cell(r=0.24, body="grey", band="dark") + [lump(0.12, 3, 0.4, M("salt", "#8fa08a"), (0.12, -0.12, 0.93))]), 7, rust=0.5, grime=0.5), 52, 0))
thing("goods/warm_cell")(lambda: lay(one(cell(r=0.24, body="black") + [words("1.0", 0.17, (0, -0.245, 0.34), mat=M("cream"))]), 52, 0))
thing("goods/dense_cell")(lambda: lay(one(cell(r=0.36, body="dark", band="teal", cap="brass") + [cyl(0.375, 0.05, (0, 0, z), mat=M("brass")) for z in (0.16, 0.42)]), 58, 0))
@thing("goods/cell_pack")
def _():
    o = [p for i in range(6) for p in cell(((i % 3 - 1) * 0.38, (i // 3 - 0.5) * 0.38, 0), 0.17)]; o += [box((1.18, 0.80, 0.34), (0, 0, 0.12), bevel=0.06, mat=M("cloth", "#6a5a3f")), box((1.2, 0.82, 0.05), (0, 0, 0.27), bevel=0.02, mat=M("leather"))]; return stand(dirty(one(o), 1, grime=0.3), -28)


@thing("raw/bittergrass", tone=0.38)
def _():
    rnd = random.Random(5); o = []
    for i in range(70):
        a, s = rnd.uniform(0, 6.28), rnd.uniform(0.1, 0.62); h = rnd.uniform(0.9, 1.5); m = M("olive", rnd.choice(("#7c7a3a", "#5f6a35", "#93853f", "#4e5a30"))); dx, dy = math.cos(a) * s, math.sin(a) * s
        w = 0.022; pts = [Vector((dx * 0.12 + dx * (t ** 2.2), dy * 0.12 + dy * (t ** 2.2), h * t - 0.25 * s * t * t)) for t in (0, 0.25, 0.5, 0.75, 1)]; side = Vector((-math.sin(a), math.cos(a), 0)); o.append(kit._mesh("b", [p + side * w * k * (1 - i2 / 4.3) for i2, p in enumerate(pts) for k in (-1, 1)], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(4)], m, 180))
        if i % 7 == 0: o.append(ball(0.04, pts[-1], (1, 1, 2.4), M("cream", "#b7a35c")))
    o += [torus(0.115, 0.035, M("cord" if "cord" in STUFF else "leather"), (0, 0, z), squash=1) for z in (0.24, 0.29)]; return lay(one(o), 60, 0)


def pelt(color, belly, seed):
    """A hide seen flat: four legs, a neck and a tail."""
    half = [(0, 1.05), (0.16, 1.0), (0.24, 0.78), (0.36, 0.66), (0.72, 0.80), (0.80, 0.62), (0.50, 0.40), (0.44, 0.0), (0.48, -0.36), (0.80, -0.62), (0.70, -0.82), (0.40, -0.68), (0.16, -0.72), (0.06, -1.15), (0, -1.18)]
    def reach(t):  # half width at height y
        y = 1.05 - 2.23 * t; best = 0
        for (x0, y0), (x1, y1) in zip(half, half[1:]):
            if min(y0, y1) <= y <= max(y0, y1) and y0 != y1: best = max(best, x0 + (x1 - x0) * (y - y0) / (y1 - y0))
        return best, y
    def fn(u, v): w, y = reach(v); s = (u - 0.5) * 2; e = 0.03 * noise3(s * 6 + seed, y * 9, 2); return (s * w + e, y + 0.03 * noise3(y * 9, s * 8, seed), 0.10 * noise3(s * 1.7 + seed, y * 1.7) + 0.16 * abs(s) ** 3)
    m = M("cloth", color); o = grid(fn, 40, 90, 0.03, m); rnd = random.Random(seed); hair = []
    for i in range(1500):
        u, v = rnd.random(), rnd.random(); w, y = reach(v)
        if w < 0.04: continue
        p = Vector(fn(u, v)) + Vector((0, 0, 0.014)); d = Vector(((u - 0.5) * 0.10, -0.10, 0.035)) * rnd.uniform(0.6, 1.3); hair += [(p, d)]
    v = [q for p, d in hair for q in (p + Vector((-0.012, 0, 0)), p + Vector((0.012, 0, 0)), p + d)]; f = [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(hair))]
    return [o, kit._mesh("h", v[:len(v) // 2 // 3 * 3], f[:len(hair) // 2], M("cloth", belly)), kit._mesh("h", v[len(v) // 2 // 3 * 3:], [tuple(k - len(v) // 2 // 3 * 3 for k in t) for t in f[len(hair) // 2:]], M("cloth", color))]


thing("raw/stray_hide")(lambda: lay(dirty(one(pelt("#5a4029", "#8a6a45", 2)), 1, grime=0.3), 74, 0, tilt=-22))
thing("raw/white_hide", tone=0.52)(lambda: lay(dirty(one(pelt("#c9c4b6", "#e2dfd6", 5)), 1, salt=0.4, grime=0.15), 74, 0, tilt=-22))
thing("raw/char", tone=0.20)(lambda: stand(dirty(one([lump(s, i, 0.3, M("ink", "#1f1f1f", rough=0.55), p, (1, 0.8, 0.8), 4, 0.9) for i, (s, p) in enumerate(((0.5, (0, 0, 0.2)), (0.36, (0.62, -0.3, 0.1)), (0.34, (-0.6, -0.25, 0.1)), (0.26, (0.1, -0.6, 0.05)), (0.24, (0.05, 0.1, 0.72))))]), 4, ash=0.35), -20))
@thing("raw/melted_plastic")
def _():
    rnd = random.Random(8); o = [lump(rnd.uniform(0.24, 0.42), i, 0.55, M("grey", c, rough=0.25), (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.45, 0.45), rnd.uniform(0, 0.35)), (1.25, 1, 0.6)) for i, c in enumerate(("#9a3126", "#2f5f86", "#c2a03a", "#d2cdbf", "#3b6b4a", "#2c2c2d", "#8d4f7a", "#c9c4b4", "#c3632b"))]
    o += [pipe([(x, y, 0.1), (x * 1.3, y * 1.4, 0.0), (x * 1.4, y * 1.7, -0.25)], 0.05, M("grey", c, rough=0.25)) for x, y, c in ((0.5, -0.4, "#9a3126"), (-0.4, -0.45, "#d2cdbf"), (0.05, -0.55, "#2f5f86"))]; return stand(dirty(one(o), 3, soot=0.3, grime=0.3), -10)


@thing("raw/rubber_waste", tone=0.30)
def _():
    m = M("rubber", "#2b2a29"); o = []
    def fn(u, v): a = u * 2.2 - 0.3; q = 1 + 0.16 * math.cos((v - 0.5) * 3.0); return (q * math.cos(a), (v - 0.5) * 0.62, q * math.sin(a))
    o.append(grid(fn, 40, 14, 0.09, m, 40))
    for i in range(20):
        for k in (-1, 0, 1): a = 0.11 * i - 0.24 + 0.03 * k; q = 1.20 - 0.03 * abs(k); o.append(box((0.055, 0.15, 0.06), (q * math.cos(a), 0.19 * k, q * math.sin(a)), (0, 90 - math.degrees(a), 12 * k), bevel=0.006, mat=m))
    o += [pipe([(0.2, -0.5, 0.1), (0.5, -0.7, 0.5), (0.1, -0.6, 0.9), (0.5, -0.5, 1.2)], 0.085, m)]; return stand(dirty(one(o), 5, dust=0.45, grime=0.2), -34, 8)


@thing("raw/slag", tone=0.30)
def _():
    o = [lump(0.62, 11, 0.5, M("ink", "#3a3530", rough=0.35), (0, 0, 0.3), (1.1, 0.9, 0.8), 5, 0.4), lump(0.34, 12, 0.5, M("ink", "#46403a", rough=0.3), (0.65, -0.32, 0.1), sub=4, sharp=0.5), lump(0.28, 14, 0.5, M("ink", "#2f3b3b", rough=0.15), (-0.6, -0.36, 0.08), sub=4, sharp=0.6)]
    rnd = random.Random(3); o += [lump(rnd.uniform(0.03, 0.07), i, 0.3, M("hot", "#c8461a", glow=1.1), (rnd.uniform(-0.5, 0.45), -0.5 + 0.12 * rnd.random(), rnd.uniform(0.12, 0.6)), sub=2) for i in range(9)]; return stand(dirty(one(o), 2, rust=0.35, ash=0.2), -14)


@thing("raw/reed", tone=0.40)
def _():
    rnd = random.Random(2); o = []
    for i in range(24):
        a, q = rnd.uniform(0, 6.28), 0.20 * math.sqrt(rnd.random()); x, y = q * math.cos(a), q * math.sin(a); s = 0.7; h = rnd.uniform(1.8, 2.3); m = M("cream", rnd.choice(("#a08c55", "#8a7f49", "#b29c66", "#76713f"))); tip = (x * 2.2, y * 2.2, h); o.append(rod((x, y, 0), tip, 0.036, m, 0.026, 10))
        for z in (0.35, 0.8, 1.3): t = z / h; o.append(cyl(0.041, 0.02, (x + (tip[0] - x) * t, y + (tip[1] - y) * t, z), mat=M("leather", "#6d5a35"), seg=10))
        if i % 3 == 0: o.append(kit._done(kit.ball(0.05, (0, 0, 0), (1, 1, 4.4), M("leather", "#5a3b22")), tip))
    o += [torus(0.225, 0.035, M("leather", "#8a6a3c"), (0, 0, z)) for z in (0.62, 0.68, 1.42)]; return lay(one(o), 58, 0)


def elbow(at, turn, r=0.15, m=None):
    m = m or M("brass"); o = [pipe([(0, 0, 0), (0, 0, 0.3), (0.06, 0, 0.44), (0.2, 0, 0.5), (0.5, 0, 0.5)], r, m, seg=16), cyl(r * 1.45, 0.16, (0, 0, -0.05), mat=m, seg=6), kit._done(cyl(r * 1.45, 0.16, mat=m, seg=6), (0.42, 0, 0.5), (0, 90, 0))]; return kit.place(one(o), at, (0, 0, turn), 0.45)


@thing("raw/brass_fittings", tone=0.42)
def _():
    m = M("brass"); o = [elbow((-0.36, 0.1, 0), 30), elbow((0.42, 0.24, 0), 200)]; o += [cyl(0.24, 0.17, (0.05, -0.36, 0), (0, 0, 12), mat=m, seg=6), cyl(0.12, 0.2, (0.05, -0.36, 0.02), mat=M("dark"))]
    tap = [cyl(0.1, 0.34, (-0.62, -0.42, 0), mat=m), rod((-0.62, -0.42, 0.22), (-0.24, -0.62, 0.22), 0.07, m), cyl(0.05, 0.2, (-0.62, -0.42, 0.3), mat=m)] + [rod((-0.80, -0.42, 0.49), (-0.44, -0.42, 0.49), 0.035, m), rod((-0.62, -0.60, 0.49), (-0.62, -0.24, 0.49), 0.035, m)]; return stand(dirty(one(o + tap), 6, grime=0.45, moss=0.15), -8, 10)


@thing("raw/sealed_canister")
def _():
    s = M("steel", "#a9aca8", rough=0.4); o = [cyl(0.42, 1.0, mat=s, bevel=0.04), cyl(0.45, 0.10, (0, 0, 0.96), mat=M("dark")), cyl(0.38, 0.08, (0, 0, 1.05), mat=s), torus(0.425, 0.022, s, (0, 0, 0.2)), torus(0.425, 0.022, s, (0, 0, 0.8)), torus(0.16, 0.03, M("dark"), (0, 0, 1.16), (90, 0, 0)), kit._done(grid(lambda u, v: (0.428 * math.sin((u - 0.5) * 3.4), -0.428 * math.cos((u - 0.5) * 3.4), 0.28 + 0.42 * v), 30, 2), mat=M("cream")), kit._done(grid(lambda u, v: (0.431 * math.sin((u - 0.5) * 3.4), -0.431 * math.cos((u - 0.5) * 3.4), 0.58 + 0.12 * v), 30, 2), mat=M("blue", "#2f7f8c"))]
    o += [words("LOT 31", 0.17, (0, -0.44, 0.42)), box((0.09, 0.06, 0.3), (0.30, -0.36, 0.86), (0, 0, 40), mat=M("red"))]; return stand(dirty(one(o), 3, grime=0.3), -28)


ph("raw/coolant", "plastic_bottle_gallon", U(-30), dict(grime=0.2))
@thing("raw/bearing", tone=0.42)
def _():
    s = M("steel", "#b5b6b2", rough=0.2); o = [lathe([(0.82, 0), (1.0, 0), (1.0, 0.36), (0.82, 0.36), (0.80, 0.27), (0.80, 0.09), (0.82, 0)], mat=s, seg=64), lathe([(0.36, 0), (0.54, 0), (0.56, 0.09), (0.56, 0.27), (0.54, 0.36), (0.36, 0.36), (0.36, 0)], mat=s, seg=64), lathe([(0.56, 0.12), (0.80, 0.12), (0.80, 0.20), (0.56, 0.20)], mat=M("brass"), seg=64)]; o += [ball(0.125, (0.68 * math.cos(a), 0.68 * math.sin(a), 0.20), mat=M("chrome")) for a in [i * 6.2832 / 10 for i in range(10)]]
    return stand(dirty(one(o), 3, grime=0.35, rust=0.15), 20, 32, 12)


@thing("raw/servo")
def _():
    o = [box((0.9, 0.46, 0.86), mat=M("black"), bevel=0.04), box((1.3, 0.46, 0.09), (0, 0, 0.58), mat=M("black"), bevel=0.02), box((0.92, 0.48, 0.14), (0, 0, 0.86), mat=M("grey"), bevel=0.04), cyl(0.2, 0.12, (0.2, 0, 1.0), mat=M("black")), cyl(0.09, 0.2, (0.2, 0, 1.08), mat=M("brass")), box((0.95, 0.17, 0.06), (0.44, 0, 1.2), (0, 0, -24), mat=M("cream"), bevel=0.02), box((0.6, 0.005, 0.34), (0, -0.234, 0.16), mat=M("orange"), bevel=0)]
    o += [pipe([(-0.45, y, 0.1), (-0.8, y - 0.1, 0.06), (-0.9, y - 0.45, 0.08), (-0.55, y - 0.7, 0.04)], 0.03, M(c)) for y, c in ((-0.09, "red"), (0, "yellow"), (0.09, "ink"))]; return stand(dirty(one(o), 2, grime=0.35), -28)


@thing("raw/foam", tone=0.44)
def _():
    """A block with the shape of a camera cut out of it."""
    m, d = M("cloth", "#c08a90", rough=0.95), M("cloth", "#4c2f35", rough=0.95); hole = lambda pts, z: prism(pts, 0.004, (0, 0, z), mat=d, bevel=0); round_ = [(0.02 + 0.21 * math.cos(q), -0.03 + 0.21 * math.sin(q)) for q in np.linspace(0, 6.2832, 28)[:-1]]
    o = [box((1.35, 1.0, 0.44), mat=m, bevel=0.05), hole([(-0.46, -0.26), (0.46, -0.26), (0.46, 0.20), (0.24, 0.20), (0.18, 0.32), (-0.14, 0.32), (-0.20, 0.20), (-0.46, 0.20)], 0.441), prism(round_, 0.006, (0, 0, 0.444), mat=M("cloth", "#2c1b20"), bevel=0)]
    o += [box((0.96, 0.03, 0.02), (0, -0.27, 0.436), mat=M("cloth", "#dcaab0"), bevel=0), box((0.03, 0.48, 0.02), (0.47, -0.03, 0.436), mat=M("cloth", "#dcaab0"), bevel=0)] + [lump(0.07, i, 0.4, m, p, sub=2) for i, p in enumerate(((0.72, -0.56, 0.05), (0.58, -0.70, 0.04), (-0.60, -0.62, 0.04)))]
    return stand(dirty(one(o), 4, grime=0.22), -30, 22)


def heap(r, h, mat, seed=0, n=48):
    def fn(u, v): a = u * 6.2832; q = v * r * (1 + 0.10 * noise3(math.cos(a) * 2 + seed, math.sin(a) * 2)); z = h * max(0, 1 - v ** 1.25) ** 1.0; return (q * math.cos(a), q * math.sin(a), z + 0.035 * h * 2 * noise3(q * math.cos(a) * 7 + seed, q * math.sin(a) * 7) * (1 - v * 0.6))
    return grid(fn, n, 30, 0, mat)


@thing("raw/salt", tone=0.56)
def _():
    rnd = random.Random(1); m = M("salt"); o = [heap(0.8, 0.62, m, 3)] + [lump(rnd.uniform(0.05, 0.14), i, 0.15, M("salt", "#f0eee8", rough=0.35), (q * math.cos(a), q * math.sin(a), max(0.02, 0.60 * (1 - (q / 0.8) ** 1.25))), sub=2, sharp=1) for i, (q, a) in enumerate((rnd.uniform(0.1, 0.92), rnd.uniform(0, 6.28)) for _ in range(46))]
    return stand(one(o + [box((0.5, 0.17, 0.02), (0.42, -0.52, 0.28), (18, -30, 40), mat=M("iron"), bevel=0.01), rod((0.62, -0.68, 0.4), (1.0, -0.95, 0.72), 0.04, M("wood"))]), -10)


@thing("raw/mirror_shard", tone=0.42)
def _():
    """A piece of sky: dark above, pale along the bottom, with one cloud."""
    pts = np.array([(-0.35, -1.0), (0.12, -0.62), (0.50, 0.15), (0.28, 0.98), (0.02, 0.62), (-0.30, 0.50), (-0.52, -0.2)]); sky = kit.texture("concrete_wall_006", "1k", 0.01); t = kit.Tree(sky); p = kit.principled(sky); at = t.node("TexCoord", 3); up = t.math("ADD", t.mul(t.xyz(at, 0), 0.42), t.mul(t.xyz(at, 2), 0.42)); cloud = t.ramp(t.math("ADD", t.noise(at, 2.2, 5.0, 0.6), t.mul(up, -0.25)), 0.50, 0.68)
    c = t.mix(cloud, t.mix(t.ramp(up, -0.55, 0.65), (*rgb("#c9d6d4"), 1), (*rgb("#3a5f80"), 1)), (*rgb("#e4e2d8"), 1)); t.put(p.inputs["Base Color"], c); t.put(p.inputs["Emission Color"], c); p.inputs["Emission Strength"].default_value = 0.30; p.inputs["Roughness"].default_value = 0.08; p.inputs["Metallic"].default_value = 0.55
    for l in list(p.inputs["Normal"].links): sky.node_tree.links.remove(l)
    def piece(q, at=(0, 0, 0), rot=(0, 0, 0)): return kit._done(one_([prism(q, 0.03, mat=sky, bevel=0.0), prism(q * 1.03, 0.05, (0, 0, -0.045), mat=M("glass", "#3f6f68", alpha=1.0, rough=0.12), bevel=0.012)]), at, rot, None, None)
    return lay(one([piece(pts), piece(np.array([(0.42, -0.95), (0.86, -0.78), (0.60, -0.30)]), (0.02, 0, 0), (6, 4, 0)), piece(np.array([(-0.95, 0.20), (-0.66, 0.36), (-0.78, 0.78)]), (0, 0, 0), (-5, 3, 0))]), 66, 14, over=True, tilt=10)


def jar(fill, level=0.62, lid="steel", label=None, text=None, r=0.44, h=0.95):
    g = M("glass", "#dfeeea", alpha=0.13); o = [lathe([(0.001, 0), (r * 0.95, 0), (r, 0.05), (r, h * 0.80), (r * 0.80, h * 0.92), (r * 0.80, h)], mat=g, seg=44), lathe([(0.001, 0.03), (r * 0.93, 0.03), (r * 0.94, h * level), (0.001, h * level)], mat=fill, seg=44), cyl(r * 0.88, 0.15, (0, 0, h * 0.95), mat=M(lid), bevel=0.02)]
    if label: o.append(grid(lambda u, v: ((r * 1.012) * math.sin((u - 0.5) * 2.8), -(r * 1.012) * math.cos((u - 0.5) * 2.8), 0.22 + 0.36 * v), 30, 2, mat=label))
    if text: o.append(words(text, 0.20, (0, -r * 1.03, 0.40)))
    return o


J = -24
thing("raw/lithium_brine", tone=0.40)(lambda: stand(dirty(one(jar(M("salt", "#a9b88a", rough=0.15, alpha=0.95), 0.7, "iron") + [lump(0.055, i, 0.6, M("salt"), (0.37 * math.cos(i * 0.52), 0.37 * math.sin(i * 0.52), 0.90 - 0.035 * (i % 3)), sub=2) for i in range(12)] + [grid(lambda u, v: (0.446 * math.sin((u - 0.5) * 1.7), -0.446 * math.cos((u - 0.5) * 1.7), 0.20 + 0.30 * v), 20, 2, 0.004, M("cream", "#c9bb90"))] + [words("Li", 0.27, (0, -0.456, 0.35), mat=M("ink"))]), 2, rust=0.0), J))
thing("refined/resin")(lambda: stand(one(jar(M("amber", "#c06a16", glow=0.25, rough=0.1), 0.72, "iron") + [pipe([(0.40, -0.16, 0.92), (0.45, -0.2, 0.7), (0.45, -0.2, 0.42)], 0.05, M("amber", "#c06a16", glow=0.2, rough=0.1)), rod((0.1, 0.1, 0.8), (0.5, 0.4, 1.6), 0.035, M("wood"))]), J))
thing("refined/lithium_salt", tone=0.48)(lambda: stand(one(jar(M("salt"), 0.66, "red", M("cream", "#d3b04a"), "KEEP DRY")), J))
thing("refined/lattice_powder", tone=0.40)(lambda: stand(one(jar(M("teal", "#2fb8a6", glow=0.75, rough=0.6), 0.48, "dark", r=0.36, h=1.0) + [torus(0.33, 0.02, M("brass"), (0, 0, 0.93))]), J))
thing("refined/acid")(lambda: stand(dirty(one(bottle(0.40, 1.15, 0.15, M("glass", "#7d8f55", alpha=0.62), M("salt", "#a8a43c", rough=0.1), 0.62, M("red"), M("yellow", "#d2a021"), "ACID")), 2), J))


def crystals(n, seed, mat, base=None, h=(0.5, 1.2), spread=0.42):
    rnd = random.Random(seed); o = []; core = M("teal", "#7ff5e4", glow=1.1)
    for i in range(n):
        a = rnd.uniform(0, 6.28); lean = rnd.uniform(0, spread) * (0.4 if i == 0 else 1); d = Vector((math.cos(a) * math.sin(lean), math.sin(a) * math.sin(lean), math.cos(lean))); l = rnd.uniform(*h) if i else h[1]; r = l * rnd.uniform(0.08, 0.135); root = Vector((math.cos(a), math.sin(a), 0)) * 0.10 * h[1] * (i > 0) - d * 0.05
        o += [rod(root, root + d * l * 0.74, r, mat, r * 0.86, 6), rod(root + d * l * 0.735, root + d * l, r * 0.86, mat, 0.004, 6)]
        if i % 2 == 0: o.append(rod(root, root + d * l * 0.62, r * 0.20, core, r * 0.04, 5))
    for x in o: x.data.shade_flat()
    return o + ([lump(0.32, seed, 0.4, base, (0, 0, -0.06), (1.2, 1.1, 0.5), 3, 0.6)] if base else [])


GLASSY = lambda: M("teal", "#1f8f88", glow=0.10, rough=0.05, alpha=0.80)
thing("raw/glass_splinter")(lambda: stand(one(crystals(9, 4, GLASSY(), M("ink", "#2a3230"))), -10))
@thing("raw/blackwood", tone=0.28)
def _():
    def fn(u, v): a = u * 6.2832; q = 0.30 * (1 + 0.10 * noise3(math.cos(a) * 2, math.sin(a) * 2, v * 3) + 0.12 * abs(noise3(math.cos(a) * 6, math.sin(a) * 6, v * 1.6))); return ((v - 0.5) * 2, q * math.cos(a), q * math.sin(a))
    bark = M("ink", "#2b2724", rough=0.8); o = [grid(fn, 60, 50, 0, bark, 60)]; o += [kit._done(cyl(q, 0.02 + 0.004 * i, mat=M("ink" if i % 2 else "wood", "#3d332b" if i % 2 else "#54463a"), bevel=0), (x, 0, 0), (0, s, 0)) for x, s in ((1.0, 90), (-1.0, -90)) for i, q in enumerate((0.29, 0.24, 0.19, 0.14, 0.08))]
    o += [rod((0.2, -0.1, 0.2), (0.42, -0.3, 0.62), 0.09, bark, 0.06), pipe([(-0.9, -0.27, 0.12), (-0.4, -0.31, 0.05), (0.1, -0.29, 0.13), (0.7, -0.30, 0.02)], 0.022, M("teal", glow=1.2))]; return lay(one(o), 32, 10, tilt=24)


@thing("raw/antler", tone=0.40)
def _():
    m = M("cream", "#8f8268", rough=0.45); g = GLASSY(); o = []
    main = [(0, 0, 0), (0.12, 0, 0.35), (0.10, 0.03, 0.75), (-0.06, 0.03, 1.15), (-0.32, 0, 1.55), (-0.38, 0, 1.95)]
    def horn(pts, r0, r1, mat): 
        c = kit.pipe(pts, 1.0, mat, seg=12); b = c.data.splines[0].bezier_points
        for i, p in enumerate(b): p.radius = r0 + (r1 - r0) * i / (len(b) - 1)
        return c
    o.append(horn(main, 0.115, 0.03, m)); tines = [((0.12, 0, 0.35), (0.42, -0.03, 0.55), (0.52, -0.03, 0.92)), ((0.10, 0.03, 0.75), (0.42, 0, 0.98), (0.46, 0, 1.38)), ((-0.04, 0.03, 1.15), (0.24, 0, 1.42), (0.22, 0, 1.80)), ((-0.30, 0, 1.52), (-0.08, 0, 1.78), (-0.10, 0, 2.08))]
    for t in tines: o.append(horn(t, 0.075, 0.022, m)); d = (Vector(t[2]) - Vector(t[1])).normalized(); o += [rod(Vector(t[2]) - d * 0.12, Vector(t[2]) + d * 0.16, 0.045, g, 0.004, 6)]
    o += [rod((-0.38, 0, 1.85), (-0.41, 0, 2.2), 0.045, g, 0.004, 6), torus(0.12, 0.05, m, (0, 0, 0.03))] + [lump(0.05, i, 0.3, g, p, sub=2, sharp=1) for i, p in enumerate(((0.15, -0.09, 0.42), (0.02, -0.08, 0.95), (0.2, -0.08, 0.7), (-0.16, -0.07, 1.32)))]; return stand(one(o), -8, 0, 12)


@thing("raw/optical_fibre", tone=0.40)
def _():
    rnd = random.Random(4); o = [pipe([(-0.95, 0, 0), (-0.5, 0.05, 0.02), (0, 0, 0)], 0.13, M("black"), seg=14), cyl(0.15, 0.16, (-0.06, 0, 0), (0, 90, 0), mat=M("steel"))]
    for i in range(46): a, q = rnd.uniform(0, 6.28), 0.10 * math.sqrt(rnd.random()); y, z = q * math.cos(a), q * math.sin(a); e = Vector((rnd.uniform(0.8, 1.15), y * 5.2, z * 5.2 + 0.05)); o += [pipe([(0.05, y, z), (0.45, y * 1.6, z * 1.6), e], 0.010, M("glass", "#d6e6ee", alpha=0.85, rough=0.1), seg=4), ball(0.026, e, mat=M("teal", "#bff6ff", glow=3))]
    return lay(one(o), 40, 0)


@thing("raw/memory_core")
def _():
    s = M("steel", "#8f9496", rough=0.35); o = [box((0.9, 0.9, 0.14), mat=M("dark"), bevel=0.03)] + [box((0.78, 0.78, 0.09), (0, 0, 0.17 + i * 0.13), mat=M("grey", "#3f5a55") if i % 2 else s, bevel=0.012) for i in range(6)] + [box((0.9, 0.9, 0.12), (0, 0, 0.95), mat=M("dark"), bevel=0.03)]
    o += [rod((x, y, 0.05), (x, y, 1.05), 0.045, M("brass")) for x in (-0.38, 0.38) for y in (-0.38, 0.38)] + [box((0.42, 0.42, 0.03), (0, 0, 1.06), mat=s), box((0.1, 0.02, 0.04), (-0.2, -0.45, 0.99), mat=M("amber")), box((0.06, 0.02, 0.04), (0.0, -0.45, 0.99), mat=M("red"))]; return stand(dirty(one(o), 3, grime=0.3, dust=0.2), -34, 4)


@thing("raw/rotor", tone=0.34)
def _():
    m = M("black", "#2e3032", rough=0.3)
    def blade(s):
        def fn(u, v): t = 0.1 + 0.95 * u; w = 0.17 * math.sin(min(1, u * 1.5 + 0.12) * 1.5708) * (1 - 0.55 * u ** 3); tw = 0.5 - 0.42 * u; y = (v - 0.5) * w * 2; return (s * t, s * (y * math.cos(tw)) + 0.0, y * math.sin(tw) + 0.03 * u)
        return grid(fn, 40, 8, 0.022, m, 60)
    o = [blade(1), blade(-1), cyl(0.15, 0.17, (0, 0, -0.08), mat=M("steel")), cyl(0.06, 0.1, (0, 0, 0.08), mat=M("brass"), seg=6), box((0.13, 0.36, 0.02), (0.92, 0, 0.02), (0, 0, 0), mat=M("orange"), bevel=0.004)]; return lay(dirty(one(o), 3, dust=0.3, wear=0.5), 42, -30)


@thing("raw/strobe_unit")
def _():
    o = [box((0.9, 0.42, 0.62), mat=M("grey", "#8b908f"), bevel=0.05), box((0.78, 0.05, 0.42), (0, -0.22, 0.10), mat=M("chrome")), box((0.70, 0.05, 0.13), (0, -0.25, 0.245), mat=M("white", glow=5), bevel=0.02), box((0.4, 0.3, 0.12), (0, 0, 0.62), mat=M("dark")), box((0.94, 0.46, 0.05), (0, 0, 0.54), mat=M("dark"))]
    o += [pipe([(0.45, 0.05, 0.15), (0.7, 0.0, 0.1), (0.78, -0.3, 0.04), (0.5, -0.55, 0.03), (0.66, -0.75, 0.05)], 0.035, M(c)) for c in ("red",)] + [pipe([(0.45, 0.12, 0.2), (0.76, 0.08, 0.16), (0.9, -0.2, 0.05), (0.72, -0.5, 0.03)], 0.035, M("ink"))]; return stand(dirty(one(o), 5, grime=0.3), -26)


@thing("raw/live_cable")
def _():
    o = [pipe([(-1, -0.1, 0), (-0.55, 0.22, 0.02), (0, -0.05, 0), (0.45, -0.18, 0.02), (0.78, 0.0, 0)], 0.13, M("rubber"), seg=16)]; rnd = random.Random(3)
    for s, x, y in ((1, 0.78, 0.0), (-1, -1, -0.1)): o += [rod((x, y, 0), (x + s * 0.1, y + 0.02, 0), 0.10, M("red")), *[pipe([(x + s * 0.08, y + 0.04 * math.cos(a), 0.04 * math.sin(a)), (x + s * 0.2, y + 0.07 * math.cos(a), 0.07 * math.sin(a)), (x + s * rnd.uniform(0.3, 0.42), y + 0.18 * math.cos(a), 0.18 * math.sin(a))], 0.018, M("copper"), seg=4) for a in [i * 0.9 for i in range(7)]]]
    z = [(1.12, 0.05, 0.05), (1.20, 0.22, 0.1), (1.14, 0.26, 0.1), (1.27, 0.46, 0.1)]; o.append(pipe(z, 0.018, M("white", "#aef0ff", glow=8), smooth=False)); o.append(pipe([(1.14, 0.02, 0.05), (1.32, -0.05, 0.1), (1.30, -0.16, 0.1), (1.44, -0.22, 0.1)], 0.014, M("white", "#aef0ff", glow=8), smooth=False)); return lay(dirty(one(o), 2, grime=0.0), 34, 0)


# ---------------------------------------------------------------- refined things

def bars(mat, n=3, size=(1.5, 0.22, 0.2), taper=0.8, seed=0):
    o = []
    for i, (x, y, z, t) in enumerate(((0, -0.15, 0, 0), (0.06, 0.15, 0, 3), (0.02, 0.0, 1, -9))[:n]):
        l, w, h = size; q = taper; ring = lambda k, zz: [(sx * l / 2 * (1 - (1 - k) * 0.25), sy * w / 2 * k, zz) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; b = loft([ring(1, 0), ring(1, h * 0.12), ring(q, h)], mat, 20); m = b.modifiers.new("b", "BEVEL"); m.width = 0.018; m.segments = 2; b.rotation_euler.z = math.radians(t); b.location = (x, y * w / 0.22, z * h); o.append(b)
    return o


thing("refined/iron_bar", tone=0.34)(lambda: stand(dirty(one(bars(M("iron", "#6a6764"), 3, (1.7, 0.24, 0.22), 0.97)), 3, rust=0.3, wear=0.5), -36, 6))
thing("refined/brass_ingot", tone=0.42)(lambda: stand(dirty(one(bars(M("brass", "#94794a", rough=0.44), 3, (1.25, 0.42, 0.26), 0.72)), 3, grime=0.25), -36, 4))
@thing("refined/steel_plate", tone=0.42)
def _():
    o = [box((1.4, 1.0, 0.045), (0.03 * i, 0.03 * i, 0.075 * i), (0, 0, 4 * i - 4), mat=M("steel", "#9da0a0", rough=0.36), bevel=0.01) for i in range(3)] + [cyl(0.05, 0.02, (x + 0.06, y + 0.06, 0.19), mat=M("ink")) for x in (-0.6, 0.6) for y in (-0.42, 0.42)]; return stand(dirty(one(o), 7, rust=0.25, grime=0.2), -30, 18)
thing("refined/clear_glass", tone=0.50)(lambda: stand(one([box((1.1, 0.045, 1.3), (0.10 * i, 0.16 * i, 0), (-6, 0, 0), mat=M("glass", "#bfe0d8", alpha=0.34, rough=0.02), bevel=0.012) for i in range(3)] + [box((1.14, 0.03, 0.022), (0.10 * i, 0.16 * i - 0.0, 1.285), (-6, 0, 0), mat=M("glass", "#5fa896", alpha=0.95), bevel=0) for i in range(3)] + [box((0.022, 0.05, 1.29), (0.55 + 0.10 * i, 0.16 * i, 0), (-6, 0, 0), mat=M("glass", "#5fa896", alpha=0.95), bevel=0) for i in range(3)] + [box((1.5, 0.75, 0.09), (0.1, 0.16, -0.09), mat=M("wood"), bevel=0.01)]), -28))
@thing("refined/copper_coil", tone=0.42)
def _():
    c = M("copper"); o = [cyl(0.52, 0.09, (0, 0, z), mat=M("black")) for z in (0, 0.78)] + [cyl(0.2, 0.95, (0, 0, -0.02), mat=M("dark"))]; o += [torus(0.40, 0.034, c, (0, 0, 0.125 + i * 0.058), seg=40) for i in range(12)]; o += [pipe([(0.4, 0, 0.7), (0.72, -0.2, 0.62), (0.80, -0.36, 0.2), (0.62, -0.62, 0.02)], 0.032, c)]; return stand(one(o), -20, 12, 14)


@thing("refined/solvent", tone=0.40)
def _():
    m = M("steel", "#8b9398", metal=0.85, rough=0.36); o = [box((0.92, 0.42, 1.22), mat=m, bevel=0.06), cyl(0.12, 0.10, (0.24, 0, 1.20), mat=M("dark")), cyl(0.135, 0.10, (0.24, 0, 1.29), mat=M("red")), pipe([(-0.36, 0, 1.22), (-0.34, 0, 1.40), (0.02, 0, 1.40), (0.04, 0, 1.22)], 0.032, m), box((0.80, 0.012, 0.66), (0, -0.212, 0.22), mat=M("cream", "#c9bb90"), bevel=0), words("SOLVENT", 0.22, (0, -0.225, 0.72), mat=M("ink"))]
    return stand(dirty(one(o + [prism([(0, -0.20), (0.20, 0), (0, 0.20), (-0.20, 0)], 0.006, (0, -0.218, 0.44), (90, 0, 0), mat=M("red"), bevel=0), prism([(-0.055, -0.09), (0.055, -0.09), (0.075, 0.0), (0.02, 0.10), (0.0, 0.03), (-0.05, 0.05)], 0.004, (0, -0.226, 0.44), (90, 0, 0), mat=M("cream"), bevel=0)]), 4, rust=0.2, grime=0.3), -32)
thing("refined/rubber_sheet", tone=0.28)(lambda: stand(dirty(one(roll(1.5, 0.34, M("rubber", "#2c2c2b", rough=0.55), 4, 0.75, 0.05)), 1, dust=0.3), -34, 6))
thing("refined/cloth", tone=0.42)(lambda: stand(dirty(one(roll(1.4, 0.33, M("cloth", "#8a8983"), 6, 0.55, 0.026)), 1, grime=0.2), -34, 6))
thing("refined/leather", tone=0.36)(lambda: stand(dirty(one([roll(1.4, 0.31, M("leather"), 4, 0.6, 0.045, seed=2)] + [torus(0.33, 0.028, M("leather", "#a5793f"), (x, 0, 0.31), (0, 90, 0)) for x in (-0.36, 0.36)]), 1, grime=0.3), -34, 6))
thing("refined/white_leather", tone=0.52)(lambda: stand(dirty(one([roll(1.4, 0.31, M("leather", "#d3cbbb", rough=0.5), 4, 0.6, 0.045, seed=4)] + [torus(0.33, 0.028, M("leather", "#7f6a50"), (x, 0, 0.31), (0, 90, 0)) for x in (-0.36, 0.36)]), 1, grime=0.12), -34, 6))
thing("refined/waxed_cloth", tone=0.36)(lambda: stand(dirty(one(folded([M("olive", "#5a5b34", rough=0.35), M("olive", "#4e5330", rough=0.35), M("olive", "#626236", rough=0.35)], 1.15, 0.85, 0.085, 3) + [box((1.18, 0.06, 0.56), (0, 0.0, -0.005), mat=M("leather", "#a08050"), bevel=0.02)]), 1, grime=0.2), -34, 4))
thing("goods/blanket", tone=0.38)(lambda: stand(dirty(one(folded([M("cloth", "#6d3a30"), M("cloth", "#74685a"), M("cloth", "#6d3a30")], 1.15, 0.9, 0.115, 5) + [box((1.17, 0.07, 0.10), (0, y, 0.61), mat=M("cloth", "#c9bda0"), bevel=0.03) for y in (-0.28, 0.28)]), 1, grime=0.25), -34, 6))
@thing("refined/cord", tone=0.42)
def _():
    m = M("leather", "#a88c58", rough=0.9); o = [torus(0.60 - 0.02 * (i % 3), 0.055, m, (0, 0, 0.05 + 0.10 * (i // 3) + 0.03 * (i % 3)), seg=48) for i in range(12)]; o += [torus(0.5, 0.055, m, (0, 0, 0.1 + 0.1 * i)) for i in range(3)]
    o += [torus(0.20, 0.05, m, (0.56, 0, 0.22 + 0), (90, y, 0), squash=1) for y in (0,)] + [torus(0.20, 0.05, m, (0.56, 0.09, 0.22), (90, 0, 6)), pipe([(0.5, -0.3, 0.42), (0.85, -0.55, 0.2), (0.6, -0.9, 0.05), (0.95, -1.05, 0.06)], 0.055, m)]; return stand(dirty(one(o), 1, grime=0.3), -30, 14)


thing("refined/insulation", tone=0.48)(lambda: stand(dirty(one([box((1.2, 0.9, 0.26), (0, 0, 0.05), mat=M("cream", "#d9b64e", rough=0.95), bevel=0.02), box((1.24, 0.94, 0.05), mat=M("steel", rough=0.3), bevel=0.01), box((1.24, 0.94, 0.05), (0, 0, 0.31), mat=M("steel", rough=0.3), bevel=0.01), box((0.9, 0.7, 0.22), (-0.1, 0.02, 0.36), (0, 0, 13), mat=M("cream", "#d9b64e", rough=0.95), bevel=0.03)]), 4, grime=0.2), -32, 10))
thing("refined/tallow", tone=0.48)(lambda: stand(dirty(one([lump(0.5, 6, 0.10, M("cream", "#e2d3a3", rough=0.35), (0, 0, 0.32), (1.25, 0.9, 0.62), 4, 0.7), crumple(1.7, 1.35, M("paper", "#b3a07a"), 3, 0.10, 1.4, 0.012, 0.12), pipe([(-0.62, -0.1, 0.1), (-0.3, -0.06, 0.60), (0.3, -0.02, 0.62), (0.65, 0.0, 0.1)], 0.022, M("leather", "#7a5a34"))]), 1, grime=0.12), -26, 8))
ph("refined/refrigerant", "small_lpg_tank", U(-25), dict(frost=0.35))
@thing("refined/blackwood_stock", tone=0.30)
def _():
    m = M("wood", "#3e342e", rough=0.5); o = [box((1.7, 0.36, 0.13), (0.03 * i, y, z), (0, 0, t), mat=M("wood", c, rough=0.5), bevel=0.014) for i, (y, z, t, c) in enumerate(((-0.2, 0, 0, "#41362f"), (0.2, 0, 1, "#4b3d34"), (-0.18, 0.14, -2, "#4f4138"), (0.21, 0.14, 1, "#3b312b"), (0.0, 0.28, 6, "#493c34")))]
    o += [box((0.05, 0.86, 0.45), (x, 0, -0.01), mat=M("leather", "#8d6e42"), bevel=0.01) for x in (-0.5, 0.5)]; o += [pipe([(-0.8, -0.05 + 0.1 * k, 0.415), (-0.2, 0.05 * k, 0.417), (0.4, 0.09 * k, 0.417), (0.85, 0.12 * k, 0.415)], 0.008, M("teal", glow=1.0)) for k in (-1, 0.4)]; return stand(one(o), -34, 8)


# ---------------------------------------------------------------- goods and food

# Files of the Objaverse set. Authors in design/credits/icons.md
MODELS = ("000-022/cfc4fba5cecd441783cb33f93a1fcc55", "000-077/c4328d6c1ae445198abc1a3d4c1e2570", "000-085/912a87ab0c0844148b6a0e38709f2816",
          "000-086/f1234b63306c44aeb32fbbe0661275f9", "000-115/ed3ed6c5644a4aa7877a1fa62a918580", "000-128/35c647c3231b4d7ba3dfdc1d0ba4d036",
          "000-134/d505a9af77224b79a3cbb2d9350f373a", "000-144/a78554bd18924d148f24b1575833fcf5")


def web(id):
    """A model of MODELS by the first letters of its id."""
    path = next(p for p in MODELS if p.split("/")[1].startswith(id)); return kit.load(kit.objaverse(path, kit.SOURCES / f"icons/glb/{path.split('/')[1]}.glb"))


def repaint(o, m):
    o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), "i")); return o


def tinted(o, color, k=0.6):
    """Pulls every colour of a model towards one."""
    for s in o.material_slots:
        p = s.material and kit.principled(s.material)
        if p: t = kit.Tree(s.material); c = t.source(p.inputs["Base Color"]); g = t.node("HueSaturation", Saturation=1 - k, Color=c); t.put(p.inputs["Base Color"], t.mix(k, g, t.mix(1.0, g, (*[2.2 * v for v in rgb(color)], 1), "MULTIPLY")))
    return o


def ob(name, id, pose, dirt={}, tint=None, mat=None, **how):
    """A model from the open index."""
    def make():
        o = one(web(id))
        if mat: repaint(o, M(*mat) if isinstance(mat, tuple) else M(mat))
        if tint: tinted(o, *tint)
        return dirty(pose(o), len(name), **dirt), how
    THINGS[name] = make


thing("goods/bandage", tone=0.50)(lambda: stand(dirty(one([roll(1.0, 0.42, M("cloth", "#d9d0bb"), 7, 0.9, 0.024),box((0.16, 0.10, 0.03), (0.2, -0.32, 0.03), (0, 0, 10), mat=M("steel"), bevel=0.01)]), 2, grime=0.22), -40, 8))
thing("goods/tincture")(lambda: stand(dirty(one(bottle(0.34, 1.15, 0.13, M("glass", "#8a4a1c", alpha=0.72), M("ink", "#3c4a1c", rough=0.1), 0.6, M("ink"), M("cream", "#c9bb90"), "BG") + [lathe([(0.001, 0), (0.09, 0), (0.12, 0.12), (0.10, 0.26), (0.001, 0.30)], (0, 0, 1.24), mat=M("rubber", "#5a2018"))]), 2, grime=0.2), J))
@thing("goods/burn_salve", tone=0.42)
def _():
    o = [cyl(0.56, 0.30, mat=M("steel", "#9b9c94", rough=0.4), bevel=0.02), cyl(0.51, 0.03, (0, 0, 0.29), mat=M("cream", "#d8b85c", rough=0.3)), lump(0.2, 4, 0.2, M("cream", "#e0c46c", rough=0.3), (0.08, 0.08, 0.30), (1.4, 1.1, 0.35))]
    o += [kit._done(cyl(0.58, 0.14, mat=M("red", "#8a3326"), bevel=0.02), (0.62, -0.30, 0.46), (0, 62, -24)), words("SALVE", 0.24, (0.0, 0, 0), (90, 0, 0), M("cream"))]; o[-1].matrix_world = Matrix.Translation((0.685, -0.33, 0.50)) @ Matrix.Rotation(math.radians(-24), 4, "Z") @ Matrix.Rotation(math.radians(62), 4, "Y") @ Matrix.Translation((0, 0, 0.075)) @ Matrix.Rotation(math.radians(110), 4, "Z"); return stand(dirty(one(o), 2, grime=0.35), -16, 12)
thing("goods/purge")(lambda: stand(dirty(one(bottle(0.42, 0.95, 0.20, M("cream", "#d8d6cc", rough=0.35), None, 0, M("ink"), M("olive", "#5d6b2e"), None, shoulder=0.76) + [words("PURGE", 0.21, (0, -0.44, 0.44), mat=M("cream")), prism([(-0.1, 0.06), (0.1, 0.06), (0, -0.09)], 0.01, (0, -0.435, 0.25), (90, 0, 0), mat=M("cream"), bevel=0)]), 4, grime=0.3), J))


def syringe(fluid, body=None, r=0.13, L_=1.15, needle=0.6, metal="steel"):
    """Along x, the needle at +x."""
    g = body or M("glass"); o = [rod((-L_ / 2, 0, 0), (L_ / 2, 0, 0), r, g), rod((-L_ * 0.12, 0, 0), (L_ / 2 - 0.02, 0, 0), r * 0.86, fluid), rod((-L_ * 0.18, 0, 0), (-L_ * 0.12, 0, 0), r * 0.88, M("rubber")), rod((-L_ * 0.78, 0, 0), (-L_ * 0.18, 0, 0), r * 0.32, M(metal)), rod((-L_ * 0.80, 0, 0), (-L_ * 0.76, 0, 0), r * 1.0, M(metal)), box((0.05, r * 2, r * 4.2), (-L_ / 2, 0, -r * 2.1), mat=M(metal), bevel=0.012), rod((L_ / 2, 0, 0), (L_ / 2 + 0.14, 0, 0), r * 0.75, M(metal), r * 0.3), rod((L_ / 2 + 0.12, 0, 0), (L_ / 2 + 0.14 + needle, 0, 0), r * 0.13, M("chrome"), r * 0.07)]
    return o + [box((0.012, 0.01, r * (1.0 if i % 2 else 1.5)), (-0.05 + i * 0.09, -r * 1.0, -r * 0.2), mat=M("ink"), bevel=0) for i in range(6)]


@thing("goods/clinic_dose", tone=0.44)
def _():
    v = bottle(0.24, 0.62, 0.13, M("glass", "#dfe9ea", alpha=0.4), M("salt", "#e8d9a0", rough=0.1, alpha=0.9), 0.55, M("blue", "#2f7f8c"), M("cream"), None, (0.42, 0.12, 0)); s = one(syringe(M("salt", "#e8d9a0", rough=0.1, alpha=0.9), r=0.10, L_=0.85, needle=0.4)); s.data.transform(Matrix.Translation((-0.10, -0.30, 0.14)) @ Matrix.Rotation(math.radians(24), 4, "Z") @ Matrix.Scale(0.9, 4))
    return stand(one(v + [s, box((1.5, 0.95, 0.05), (0.05, -0.08, -0.05), mat=M("blue", "#54747c"), bevel=0.02), box((1.5, 0.08, 0.05), (0.05, 0.36, 0.0), mat=M("cream"), bevel=0.01)]), -18, 14)


thing("goods/keepsake_ampoule", tone=0.44)(lambda: lay(one([lathe([(0.001, 0), (0.17, 0.02), (0.20, 0.10), (0.20, 0.78), (0.17, 0.90), (0.075, 1.02), (0.07, 1.08), (0.10, 1.16), (0.085, 1.40), (0.03, 1.56), (0.001, 1.58)], mat=M("glass", "#c8f4ee", alpha=0.36), seg=40), lathe([(0.001, 0.04), (0.165, 0.05), (0.18, 0.12), (0.18, 0.70), (0.001, 0.70)], mat=M("teal", "#2fd0bd", glow=1.5), seg=40), cyl(0.206, 0.09, (0, 0, 0.32), mat=M("cream")), cyl(0.076, 0.03, (0, 0, 1.04), mat=M("blue", "#1f5f8c")), *crystals(3, 2, M("teal", "#c9fff6", glow=2.6), h=(0.2, 0.42), spread=0.3)]), 58, 0))


def tape_roll(R=0.4, w=0.3, color="#a7a8a4", at=(0, 0, 0)): return [lathe([(R * 0.56, 0), (R, 0), (R, w), (R * 0.56, w), (R * 0.56, 0)], at, mat=M("steel", color, metal=0.3, rough=0.45), seg=48), lathe([(R * 0.52, 0), (R * 0.58, 0), (R * 0.58, w), (R * 0.52, w), (R * 0.52, 0)], at, mat=M("paper", "#8a6f48"), seg=48), box((0.3, 0.02, w * 0.96), (at[0] + R * 0.75, at[1] - R * 0.86, at[2]), (0, 0, 30), mat=M("steel", color, metal=0.3, rough=0.45), bevel=0.003)]


thing("goods/patch_kit", tone=0.42)(lambda: stand(dirty(one([box((1.35, 0.9, 0.05), (0, 0.05, -0.05), (0, 0, 0), mat=M("cloth", "#5c6047"), bevel=0.02)] + tape_roll(0.42, 0.32, at=(-0.26, 0.12, 0)) + [torus(0.24 - 0.012 * i, 0.022, M("copper"), (0.42, 0.14, 0.03 + 0.03 * i)) for i in range(5)] + [rod((-0.1, -0.52, 0.05), (0.62, -0.32, 0.05), 0.02, M("chrome"), 0.006), pipe([(-0.08, -0.52, 0.05), (-0.3, -0.42, 0.03), (-0.5, -0.56, 0.03), (-0.66, -0.4, 0.03)], 0.012, M("red"))]), 1, grime=0.25), -24, 22))
ph("goods/repair_kit", "metal_toolbox", U(-32), dict(rust=0.2, grime=0.3))
@thing("goods/master_kit", tone=0.38)
def _():
    lea = M("leather", "#7a4b2b"); o = [grid(lambda u, v: ((u - 0.5) * 2.0, (v - 0.5) * 1.15, 0.03 * noise3(u * 4, v * 3)), 30, 20, 0.05, lea), box((1.96, 0.55, 0.05), (0, -0.28, 0.02), mat=M("leather", "#6b3f23"), bevel=0.02), kit._done(roll(1.15, 0.13, lea, 3, 0.02, 0.05), (1.06, 0, 0), (0, 0, 90))]
    for i, id in enumerate(("adjustable_wrench", "flathead_screwdriver", "pliers", "screwdriver", "combination_wrench", "cross_pein_hammer")):
        t = one(kit.ph_model(id)); p = points(t); s = p.max(0) - p.min(0); a = np.argsort(-s); old = Matrix([Vector([float(q == k) for q in range(3)]) for k in a]).transposed()
        if old.determinant() < 0: old = Matrix([Vector([float(q == k) * w for q in range(3)]) for k, w in zip(a, (1, 1, -1))]).transposed()
        t.data.transform((Matrix((Vector((0, 1, 0)), Vector((-1, 0, 0)), Vector((0, 0, 1)))).transposed() @ old.inverted()).to_4x4()); t.data.transform(Matrix.Translation((-0.80 + i * 0.32, 0.14, 0.11)) @ Matrix.Diagonal((0.62 * (1.35 if s[a[1]] < 0.5 else 0.85), 0.52, 0.62, 1))); o.append(t); o.append(box((0.26, 0.06, 0.02), (-0.80 + i * 0.32, -0.02, 0.10), mat=M("leather", "#a5793f"), bevel=0.006))
    return stand(one(o), -18, 38)


def bowl(m, r=0.72, h=0.40): return lathe([(0.001, 0), (r * 0.45, 0), (r * 0.5, 0.05), (r * 0.86, h * 0.55), (r, h), (r * 0.95, h), (r * 0.80, h * 0.55), (0.001, 0.08)], mat=m, seg=56)
def spoon(at, rot, m="steel"): return kit._done(one_([kit.ball(0.16, (0, 0, 0), (1.25, 0.85, 0.35), M(m)), pipe([(0.17, 0, 0), (0.5, 0, 0.06), (1.05, 0, 0.02)], 0.032, M(m))]), at, rot)


@thing("food/tin_stew", tone=0.34)
def _():
    rnd = random.Random(4); t = M("steel", "#a09c90", rough=0.42); o = [cyl(0.58, 0.72, mat=t), *[torus(0.585, 0.018, t, (0, 0, 0.16 + 0.09 * i)) for i in range(5)], torus(0.57, 0.03, t, (0, 0, 0.72)), cyl(0.54, 0.02, (0, 0, 0.69), mat=M("leather", "#5a3015", rough=0.25))]
    o += [lump(rnd.uniform(0.07, 0.14), i, 0.4, M("leather", c, rough=0.3), (q * math.cos(a), q * math.sin(a), 0.71), sub=3) for i, (q, a, c) in enumerate((rnd.uniform(0, 0.42), rnd.uniform(0, 6.28), rnd.choice(("#7a4420", "#8f5a2c", "#a3522a", "#c08a3e", "#5d6b2e"))) for _ in range(22))]
    lid = kit._done(cyl(0.55, 0.025, mat=t), (-0.34, 0.50, 1.12), (52, 0, 28)); return stand(dirty(one(o + [lid, spoon((0.12, -0.05, 0.78), (0, -48, -30))]), 2, grime=0.3, soot=0.3), -14, 10)


@thing("food/bone_broth", tone=0.44)
def _():
    o = [bowl(M("cream", "#cfd2ca", rough=0.25), 0.75, 0.46), torus(0.735, 0.022, M("blue", "#2c4a68"), (0, 0, 0.46)), cyl(0.62, 0.02, (0, 0, 0.31), mat=M("amber", "#c9a04a", glow=0.05, rough=0.08))]
    b = M("cream", "#e4d8bb"); o.append(kit._done(one_([rod((-0.62, 0, 0), (0.62, 0, 0), 0.095, b), *[ball(0.15, (i * 0.64, k * 0.09, 0), mat=b) for i in (-1, 1) for k in (-1, 1)]]), (0.15, 0.05, 0.46), (0, -26, 24)))
    rnd = random.Random(2); o += [cyl(rnd.uniform(0.025, 0.06), 0.012, (0.5 * math.cos(a) * q, 0.5 * math.sin(a) * q, 0.325), mat=M("amber", "#e3c878", glow=0.1), seg=12) for a, q in ((rnd.uniform(0, 6.28), rnd.random()) for _ in range(14))]; return stand(dirty(one(o), 3, grime=0.2), -20, 14)


@thing("food/fish_skewer", tone=0.34)
def _():
    o = [pipe([(-1.45, 0, 0.10), (-0.5, 0, 0.02), (0.5, 0, 0.05), (1.40, 0, 0.0)], 0.030, M("iron", "#6a645c")), torus(0.11, 0.028, M("iron", "#6a645c"), (-1.55, 0, 0.10))]
    for i, (x, k, turn) in enumerate(((-0.72, 0.92, 7), (-0.02, 1.06, -5), (0.70, 0.86, 10))):
        f = one(web("c4328d")); p = points(f); a = np.argsort(-(p.max(0) - p.min(0))); m = Matrix.Identity(4)
        for r, c in ((1, a[0]), (0, a[1]), (2, a[2])): m[r] = [float(c == q) for q in range(4)]
        if m.to_3x3().determinant() < 0: m[2] = -m[2]
        f.data.transform(Matrix.Translation((x, 0.10 * (i - 1), 0.02)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(k, 4) @ m)
        kit.weather(f, seed=i, scale=0.5, soot=0.55, rust=0.25); o.append(tinted(f, ("#6e4524", "#7d4d26", "#5c3a20")[i], 0.8))
    return lay(dirty(one(o), 3, soot=0.25), 32, 8)


ob("raw/silt_fish", "c4328d", L(lean=22, roll=0), dict(grime=0.35, moss=0.2), ("#6f7a52", 0.45))


@thing("food/reed_bread", tone=0.36)
def _():
    import bmesh
    stuff = M("leather", "#5e3517", rough=0.75), M("cream", "#c7a878", rough=0.95), M("cream", "#bfb094", rough=0.95), M("cream", "#a97b45", rough=0.95); cuts = -0.55, -0.12, 0.31
    def part(a, b, at=(0, 0, 0), rot=(0, 0, 0)):   # crust, inside, flour, split
        def build(bm):
            bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1)
            for v in bm.verts:
                x, y, z = v.co; n = noise3(x * 2.2, y * 2.2, z * 2.2) * 0.07 + noise3(x * 7, y * 7, z * 7) * 0.022
                cut = max(math.exp(-((x * 1.15 - c + 0.28 * y) / 0.055) ** 2) for c in cuts) * (z > 0.2)
                v.co = Vector((x * 1.25, y * 0.74, z * 0.62 if z > 0 else max(z, -0.42) * 0.30)) * (1 + n - 0.13 * cut)
            for f in bm.faces:
                x, y, z = f.calc_center_median(); x /= 1.25; y /= 0.74; near = min(abs(x * 1.15 - c + 0.28 * y) for c in cuts)
                f.material_index = 3 if near < 0.055 and z > 0.12 else 2 if z > 0.16 and noise3(x * 5, y * 5, 3) + 0.5 * noise3(x * 17, y * 17, 1) > 0.20 else 0
            for x, side in ((a, -1), (b, 1)):
                r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(side, 0, 0), clear_outer=True); e = [q for q in r["geom_cut"] if isinstance(q, bmesh.types.BMEdge)]
                if e:
                    for f in bmesh.ops.contextual_create(bm, geom=e)["faces"]: f.material_index = 1
        o = kit._bm("loaf", build); [o.data.materials.append(m) for m in stuff]; return kit._done(o, at, rot, angle=40)
    rnd = random.Random(5); o = [part(-2, 0.62), part(0.62, 0.80, (0.40, -0.10, -0.52), (0, 74, 0))]
    o += [ball(rnd.uniform(0.012, 0.034), (0.62, 0.52 * math.cos(w) * q, 0.18 + 0.28 * math.sin(w) * q), (0.3, 1, 0.8), M("leather", "#8a6238", rough=0.95)) for w, q in ((rnd.uniform(0, 6.28), rnd.random() ** 0.5) for _ in range(34))]
    o += [lump(rnd.uniform(0.02, 0.05), i, 0.4, stuff[i % 3 == 0], (rnd.uniform(0.75, 1.75), rnd.uniform(-0.95, -0.55), -0.10), sub=2) for i in range(9)]
    return stand(dirty(one(o), 3, grime=0.12), -48, 12)


@thing("food/jerky", tone=0.32)
def _():
    rnd = random.Random(6); o = []
    for i in range(7): m = M("leather", rnd.choice(("#5a2217", "#6b2c1a", "#4a1c14")), rough=0.35); s = i * 1.7; o.append(kit._done(grid(lambda u, v, s=s: ((u - 0.5) * 1.5, (v - 0.5) * (0.28 + 0.10 * noise3(u * 3 + s, 1.0)), 0.10 * noise3(u * 2.6 + s, v * 2, s) + 0.05 * noise3(u * 8, v * 5 + s)), 36, 8, 0.06, m, 60), (rnd.uniform(-0.1, 0.1), -0.42 + i * 0.14, 0.05 + 0.05 * (i % 3)), (0, rnd.uniform(-5, 5), rnd.uniform(-14, 14))))
    o.append(box((0.16, 1.15, 0.2), (0.0, 0, 0.02), mat=M("leather", "#a88c58"), bevel=0.05)); return stand(dirty(one(o), 3, salt=0.12), 36, 26)


@thing("food/reed_coffee", tone=0.38)
def _():
    m = M("cream", "#c9c6b8", rough=0.25); rim_ = M("ink", "#1f2a3a", rough=0.3); o = [lathe([(0.001, 0), (0.50, 0), (0.52, 0.04), (0.52, 0.86), (0.48, 0.86), (0.48, 0.1), (0.001, 0.08)], mat=m, seg=48), torus(0.50, 0.03, rim_, (0, 0, 0.87)), cyl(0.48, 0.02, (0, 0, 0.74), mat=M("ink", "#1a0f08", rough=0.05)), pipe([(0.50, 0, 0.72), (0.82, 0, 0.70), (0.84, 0, 0.32), (0.50, 0, 0.20)], 0.055, m)]
    o += [lump(0.09, i, 0.2, M("ink", "#2a2a2a"), p, (1, 0.3, 1), 2) for i, p in enumerate(((-0.3, -0.42, 0.1), (0.2, -0.485, 0.55), (0.42, -0.30, 0.82)))]; return stand(dirty(one(o), 3, grime=0.3), -40, 10)


@thing("food/fish_supper", tone=0.42)
def _():
    o = [lathe([(0.001, 0.04), (0.6, 0.04), (0.98, 0.14), (1.0, 0.11), (0.6, 0.0), (0.001, 0)], mat=M("cream", "#cdd0c8", rough=0.2), seg=64), torus(0.985, 0.018, M("blue", "#2c4a68"), (0, 0, 0.13))]; f = tinted(one(web("c4328d")), "#a06a30", 0.6); p = points(f); s = p.max(0) - p.min(0); a = np.argsort(-s); f.data.transform((Matrix((Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))).transposed() @ Matrix([Vector([float(q == k) for q in range(3)]) for k in a]).transposed().inverted()).to_4x4()); f.data.transform(Matrix.Translation((-0.05, 0.12, 0.20)) @ Matrix.Rotation(math.radians(16), 4, "Z") @ Matrix.Diagonal((0.80, 0.80, 0.8, 1))); o.append(f)
    b = tinted(one(web("35c647")), "#a5763c", 0.3); b.data.transform(Matrix.Translation((0.30, -0.42, 0.25)) @ Matrix.Scale(0.36, 4)); o += [b, lump(0.2, 2, 0.4, M("olive", "#6f7d36"), (-0.42, -0.42, 0.14), (1.3, 0.8, 0.5))]; return stand(one(o), -16, 26)


@thing("food/long_table", tone=0.36)
def _():
    w = M("wood", "#7a5836"); o = [box((2.3, 0.26, 0.07), (0, y, 0.72), mat=w, bevel=0.01) for y in (-0.27, 0, 0.27)] + [box((0.1, 0.6, 0.72), (x, 0, 0), mat=w) for x in (-0.95, 0.95)] + [box((2.0, 0.24, 0.05), (0, y, 0.40), mat=w) for y in (-0.72, 0.72)] + [box((0.08, 0.2, 0.40), (x, y, 0), mat=w) for x in (-0.8, 0.8) for y in (-0.72, 0.72)]
    for x, y, c in ((-0.8, -0.2, "#c9c6b8"), (-0.35, 0.18, "#9db0b0"), (0.1, -0.2, "#c9c6b8"), (0.55, 0.2, "#b86a40"), (0.9, -0.2, "#c9c6b8")): q = bowl(M("cream", c, rough=0.3), 0.16, 0.10); q.location = (x, y, 0.79); o.append(q)
    o += [cyl(0.13, 0.24, (0.05, 0.06, 0.79), mat=M("dark")), *[p for p in [cyl(0.05, 0.2, (-0.05, -0.02, 0.79), mat=M("amber", glow=3)), cyl(0.06, 0.05, (-0.05, -0.02, 0.98), mat=M("dark"))]], lump(0.12, 3, 0.2, M("leather", "#a5763c"), (-0.6, 0.05, 0.84), (1.5, 0.8, 0.6))]; return stand(dirty(one(o), 3, grime=0.3), -34, 6)


# ---------------------------------------------------------------- parts

def bolt(l, r, m, at, d):
    """A screw with a hexagonal head, its shank along d."""
    o = [cyl(r * 1.9, r * 1.3, (0, 0, -r * 1.3), mat=m, seg=6, bevel=0.012), cyl(r, l, mat=m)] + [torus(r * 0.98, r * 0.13, m, (0, 0, l * 0.35 + i * r * 0.34), seg=18) for i in range(int(l * 0.6 / (r * 0.34)))]; q = kit.join(o); q.data.transform(Matrix.Translation(at) @ Vector(d).to_track_quat("Z", "Y").to_matrix().to_4x4()); return q
def nut(r, m, at, d=(0, 0, 1)): q = kit.join([loft([[(k * r / (1 if i % 2 else 1) * math.cos(i * 6.2832 / 24) / (max(abs(math.cos((i * 6.2832 / 24) % (math.pi / 3) - math.pi / 6)), 0.5) if k > 0.8 else 1) * 0.92, k * r * math.sin(i * 6.2832 / 24) / (max(abs(math.cos((i * 6.2832 / 24) % (math.pi / 3) - math.pi / 6)), 0.5) if k > 0.8 else 1) * 0.92, z) for i in range(24)] for k, z in ((0.55, 0), (1, 0), (1, r * 0.8), (0.55, r * 0.8), (0.55, 0))], m, 25, False)]); q.data.transform(Matrix.Translation(at) @ Vector(d).to_track_quat("Z", "Y").to_matrix().to_4x4()); return q


@thing("parts/fasteners", tone=0.40)
def _():
    a, b, c = M("steel", "#9a9a94"), M("brass", "#a5803f"), M("iron", "#7a5a44"); o = [bolt(1.15, 0.13, a, (-0.75, -0.22, 0.16), (1, 0.22, 0.02)), bolt(0.95, 0.12, c, (0.62, 0.30, 0.14), (-1, 0.35, 0.03)), bolt(0.80, 0.14, b, (-0.40, 0.42, 0.36), (0.8, -0.75, 0.10)), bolt(0.55, 0.12, a, (0.55, -0.35, 0.0), (0, 0, 1)), nut(0.25, a, (-0.35, -0.62, 0.0)), nut(0.21, b, (0.05, -0.66, 0.0), (0.1, 0, 1)), nut(0.25, c, (0.92, -0.08, 0.2), (0.7, -0.6, 0.35)), nut(0.20, a, (-0.88, 0.22, 0.0))]
    return stand(dirty(one(o + [torus(0.17, 0.035, a, (0.42, -0.72, 0.03), squash=1), torus(0.14, 0.03, b, (-0.70, -0.52, 0.03))]), 3, rust=0.25, grime=0.25), -14, 18)
@thing("parts/gasket", tone=0.34)
def _():
    m = M("rubber", "#3a2a26", rough=0.6); o = []
    for k, (R, r, z, x, c) in enumerate(((0.95, 0.60, 0, 0, "#4a2f28"), (0.62, 0.38, 0.09, 0.35, "#2b2b2a"))):
        n = 56; t = 0.08; ring = lambda q, zz: [(q * math.cos(i * 6.2832 / n) + x, q * math.sin(i * 6.2832 / n) - x * 0.6, zz) for i in range(n)]; o.append(loft([ring(r, z), ring(R, z), ring(R, z + t), ring(r, z + t), ring(r, z)], M("rubber", c, rough=0.6), 30, False)); o += [cyl(0.055, 0.012, (x + (R + r) / 2 * math.cos(a), -x * 0.6 + (R + r) / 2 * math.sin(a), z + t), mat=M("ink", "#0c0c0c")) for a in [i * 6.2832 / 8 + 0.2 for i in range(8)]]
    return stand(dirty(one(o), 4, dust=0.25), -16, 24)


@thing("parts/filter")
def _():
    o = [cyl(0.62, 0.50, mat=M("olive", "#4d5745"), bevel=0.05), cyl(0.36, 0.2, (0, 0, -0.16), mat=M("black")), torus(0.625, 0.03, M("olive", "#4d5745"), (0, 0, 0.12)), torus(0.625, 0.03, M("olive", "#4d5745"), (0, 0, 0.38)), cyl(0.54, 0.02, (0, 0, 0.49), mat=M("dark"))]; o += [cyl(0.034, 0.02, (q * math.cos(a), q * math.sin(a), 0.505), mat=M("ink", "#070707"), seg=10) for q, n in ((0.12, 6), (0.25, 12), (0.38, 18), (0.48, 24)) for a in [i * 6.2832 / n for i in range(n)]]
    o += [kit._done(grid(lambda u, v: (0.632 * math.sin((u - 0.5) * 1.6), -0.632 * math.cos((u - 0.5) * 1.6), 0.17 + 0.16 * v), 20, 2), mat=M("cream"))]; return stand(dirty(one(o), 3, grime=0.35, wear=0.3), -20, 34, 0)


@thing("parts/webbing", tone=0.36)
def _():
    m = M("cloth", "#8f4a22", rough=0.7); o = [kit._done(grid(lambda u, v: ((0.14 + 0.40 * u) * math.cos(u * 6.2832 * 7), (0.14 + 0.40 * u) * math.sin(u * 6.2832 * 7), v * 0.36), 260, 4, 0.03, m, 60)), kit._done(grid(lambda u, v: (0.54 + 0.75 * u, 0.02 - 0.30 * math.sin(u * 2.4), 0.36 * v + 0.0), 20, 4, 0.03, m, 60)), box((0.30, 0.07, 0.44), (1.36, -0.20, -0.04), (0, 0, -8), mat=M("steel"), bevel=0.03), box((0.12, 0.09, 0.26), (1.34, -0.21, 0.05), (0, 0, -8), mat=M("red"), bevel=0.02)]
    return stand(dirty(one(o), 3, grime=0.35), 14, 18)


ob("parts/valve", "cfc4fb", U(-30, 8), dict(grime=0.25), ("#b98f48", 0.35))
ob("parts/motor", "f1234b", U(-40, 4), dict(rust=0.2, grime=0.35))
@thing("parts/actuator", tone=0.38)
def _():
    y, s = M("orange", "#a8501f"), M("chrome"); o = [rod((0, -0.30, 0), (0, 0.30, 0), 0.40, y), rod((0, -0.36, 0), (0, 0.36, 0), 0.27, M("dark")), rod((0, -0.39, 0), (0, 0.39, 0), 0.12, s)]
    for a, k in ((62, 1.0), (168, 0.94)): d = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a)))); o += [rod(d * 0.2, d * 0.95 * k, 0.24, M("grey", "#7b8480")), rod(d * 0.93 * k, d * 1.02 * k, 0.27, M("dark")), rod(d * 1.0 * k, d * 1.36 * k, 0.12, s), rod(d * 1.42 * k + Vector((0, -0.2, 0)), d * 1.42 * k + Vector((0, 0.2, 0)), 0.19, M("dark")), rod(d * 1.42 * k + Vector((0, -0.22, 0)), d * 1.42 * k + Vector((0, 0.22, 0)), 0.08, s)]
    o += [cyl(0.035, 0.03, (0.33 * math.cos(q), -0.30, 0.33 * math.sin(q)), (90, 0, 0), mat=s, seg=6) for q in [i * 6.2832 / 8 for i in range(8)]] + [pipe([(0.38, -0.2, 0.62), (0.05, -0.5, 0.72), (-0.45, -0.48, 0.50), (-0.72, -0.2, 0.2)], 0.05, M("rubber")), pipe([(0.42, -0.2, 0.50), (0.12, -0.55, 0.56), (-0.35, -0.52, 0.40), (-0.60, -0.2, 0.14)], 0.04, M("red"))]; return stand(dirty(one(o), 3, grime=0.35, wear=0.4), -22, 4, 0)


@thing("parts/lens", tone=0.46)
def _():
    g = lathe([(0.001, 0.20), (0.2, 0.19), (0.45, 0.14), (0.68, 0.05), (0.70, 0.0), (0.68, -0.05), (0.45, -0.14), (0.2, -0.19), (0.001, -0.20)], mat=M("glass", "#a8d4e0", alpha=0.26, rough=0.01), seg=64); o = [g, cyl(0.66, 0.008, (0, 0, -0.14), mat=M("ink", "#22343c", rough=0.2)), prism([(-0.40, -0.18), (-0.30, -0.30), (0.22, 0.42), (0.08, 0.48)], 0.003, (0, 0, 0.165), mat=M("white", "#dff3ff", glow=0.7, alpha=0.5), bevel=0), lathe([(0.68, -0.13), (0.82, -0.13), (0.84, -0.10), (0.84, 0.10), (0.82, 0.13), (0.68, 0.13), (0.68, -0.13)], mat=M("brass", rough=0.25), seg=64)]; o += [cyl(0.02, 0.01, (0.76 * math.cos(a), 0.76 * math.sin(a), 0.125), mat=M("ink")) for a in [i * 6.2832 / 24 for i in range(24)]]
    return stand(one(o), 0, 48, 16)


ob("parts/lamp_head", "d505a9", U(20), dict(grime=0.25, rust=0.1), tone=0.46)
@thing("parts/battery_bank")
def _():
    o = [box((1.5, 0.85, 0.80), mat=M("grey", "#4a524f"), bevel=0.04), box((1.52, 0.87, 0.08), (0, 0, 0.78), mat=M("dark"), bevel=0.02)]
    for i in range(4): x = -0.54 + i * 0.36; o += [box((0.30, 0.02, 0.52), (x, -0.43, 0.12), mat=M("black"), bevel=0.02), box((0.22, 0.02, 0.05), (x, -0.44, 0.52), mat=M("teal") if i < 3 else M("ink"), bevel=0), cyl(0.07, 0.1, (x, 0.12, 0.84), mat=M("brass"))]
    o += [box((1.2, 0.09, 0.03), (0, 0.12, 0.93), mat=M("copper"), bevel=0.01), pipe([(-0.54, 0.12, 0.95), (-0.7, -0.2, 1.12), (-0.86, -0.4, 0.7), (-0.8, -0.56, 0.1)], 0.045, M("red")), pipe([(0.54, 0.12, 0.95), (0.74, -0.2, 1.10), (0.88, -0.4, 0.7), (0.80, -0.56, 0.1)], 0.045, M("ink"))]; return stand(dirty(one(o), 3, grime=0.3, wear=0.3), -30, 4)


@thing("parts/steel_tube", tone=0.42)
def _():
    n = 40; o = []
    for (y, z, R, c) in ((0, 0, 0.2, "#a3a39e"), (0.0, 0.40, 0.14, "#8d8f8e"), (-0.36, 0.05, 0.14, "#979992")): ring = lambda x, q: [(x, y + q * math.cos(i * 6.2832 / n), z + q * math.sin(i * 6.2832 / n)) for i in range(n)]; o.append(loft([ring(-1.1, R * 0.74), ring(-1.1, R), ring(1.1, R), ring(1.1, R * 0.74), ring(0.0, R * 0.72)], M("steel", c, rough=0.28), 30, False)); o.append(kit._done(cyl(R * 0.73, 0.01, mat=M("ink", "#050505")), (0.9, y, z), (0, 90, 0)))
    return stand(dirty(one(o), 3, grime=0.2), -56, 6)


@thing("parts/cutting_edge", tone=0.44)
def _():
    pts = [(-1.05, -0.2), (0.62, -0.24), (0.98, -0.02), (1.08, 0.26), (-1.05, 0.24)]; b = prism(pts, 0.07, mat=M("steel", "#8d9092", rough=0.3), bevel=0.01); e = loft([[(x, y, z) for x, y, z in ((-1.05, -0.2, 0.0), (0.62, -0.24, 0.0), (0.98, -0.02, 0.0))], [(x, y, z) for x, y, z in ((-1.05, -0.36, 0.035), (0.68, -0.40, 0.035), (1.12, -0.10, 0.035))], [(x, y, z) for x, y, z in ((-1.05, -0.2, 0.07), (0.62, -0.24, 0.07), (0.98, -0.02, 0.07))]], M("chrome", rough=0.12), 10, False)
    return lay(dirty(one([b, e] + [cyl(0.06, 0.012, (x, 0.08, 0.07), mat=M("ink", "#0a0a0a")) for x in (-0.85, -0.5, -0.15)]), 5, rust=0.18), 40, 0)


@thing("parts/armour_plate", tone=0.36)
def _():
    pts = lambda k: [(x * k, y * k) for x, y in ((-0.62, -0.95), (0.62, -0.95), (0.78, -0.75), (0.80, 0.45), (0.52, 0.95), (-0.52, 0.95), (-0.80, 0.45), (-0.78, -0.75))]; curve = lambda o, d: [setattr(v, "co", Vector((v.co.x, v.co.y, v.co.z - d * v.co.x ** 2))) for v in o.data.vertices] and o
    def bent(k, h, z, m): o = prism(pts(k), h, (0, 0, z), mat=m, bevel=0.02); import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); [bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0)) for x in (-0.5, -0.3, -0.1, 0.1, 0.3, 0.5)]; bm.to_mesh(o.data); bm.free(); return curve(o, 0.32)
    o = [bent(1.05, 0.08, -0.08, M("rubber")), bent(1.0, 0.07, 0, M("steel", "#6f7674", metal=0.8, rough=0.42))] + [ball(0.055, (x, y, 0.07 - 0.32 * x * x), (1, 1, 0.6), M("steel")) for x, y in ((-0.58, -0.78), (0.58, -0.78), (-0.62, 0.40), (0.62, 0.40), (-0.42, 0.80), (0.42, 0.80))]; return lay(dirty(one(o), 5, rust=0.3, wear=0.6, grime=0.3), 72, -14, over=True, tilt=10)


@thing("parts/glassware", tone=0.48)
def _():
    g = lambda: M("glass", "#d3e6e4", alpha=0.42); flask = [(0.001, 0), (0.50, 0), (0.54, 0.06), (0.52, 0.14), (0.16, 0.86), (0.14, 1.16), (0.18, 1.20), (0.15, 1.20)]
    o = [lathe(flask, (-0.28, 0, 0), mat=g(), seg=48), lathe([(0.001, 0.03), (0.49, 0.03), (0.50, 0.12), (0.34, 0.46), (0.001, 0.46)], (-0.28, 0, 0), mat=M("ink", "#3f9a86", rough=0.06, alpha=0.92), seg=48), lathe([(0.001, 0), (0.30, 0), (0.33, 0.04), (0.33, 0.62), (0.37, 0.66), (0.34, 0.65), (0.30, 0.62), (0.30, 0.05)], (0.52, -0.30, 0), mat=g(), seg=44), cyl(0.30, 0.24, (0.52, -0.30, 0.03), mat=M("ink", "#c9862c", rough=0.06, alpha=0.92))]
    o += [box((0.10 if i % 2 else 0.17, 0.008, 0.014), (0.52, -0.632, 0.14 + 0.08 * i), mat=M("cream"), bevel=0) for i in range(6)] + [rod((0.45, -0.25, 0.10), (0.88, 0.10, 1.10), 0.022, g())]
    for x, c in ((0.42, "#a8324a"), (0.66, "#d6b23a")): o += [lathe([(0.001, 0), (0.06, 0.02), (0.085, 0.08), (0.085, 0.95), (0.11, 0.98), (0.08, 0.98)], (x, 0.34, 0.06), mat=g(), seg=24), cyl(0.074, 0.40, (x, 0.34, 0.10), mat=M("ink", c, rough=0.06))]
    return stand(one(o + [torus(0.155, 0.03, M("rubber"), (-0.28, 0, 0.98))]), -10, 6)
@thing("parts/compressor", tone=0.30)
def _():
    k = M("black", "#2a2d2f", rough=0.35); o = [lathe([(0.001, 0.05), (0.50, 0.05), (0.60, 0.16), (0.62, 0.50), (0.66, 0.52), (0.66, 0.57), (0.62, 0.59), (0.58, 0.86), (0.40, 1.02), (0.001, 1.08)], mat=k, seg=48), box((1.5, 0.95, 0.05), mat=M("steel", "#8d8f8c", rough=0.4), bevel=0.02)] + [cyl(0.09, 0.09, (x, y, -0.07), mat=M("rubber")) for x in (-0.62, 0.62) for y in (-0.36, 0.36)]
    c = M("copper"); o += [pipe([(0.5, -0.30, 0.42), (0.78, -0.45, 0.45), (0.80, -0.45, 0.9), (0.80, -0.45, 1.25)], 0.05, c), pipe([(0.56, -0.15, 0.30), (0.92, -0.15, 0.30), (0.95, -0.12, 0.8), (0.95, -0.1, 1.05)], 0.038, c), box((0.34, 0.24, 0.36), (-0.36, -0.52, 0.34), (0, 0, -34), mat=M("black", "#3a3f42"), bevel=0.03), box((0.36, 0.005, 0.22), (0.06, -0.625, 0.24), mat=M("cream"), bevel=0), pipe([(-0.42, -0.66, 0.4), (-0.7, -0.75, 0.2), (-0.8, -0.5, 0.05)], 0.03, M("red"))]
    return stand(dirty(one(o), 3, dust=0.35, grime=0.2), -20, 6)


@thing("parts/insulated_panel", tone=0.48)
def _():
    w = M("cream", "#d5d9d6", rough=0.35); o = [box((1.25, 0.05, 1.5), (0, -0.14, 0), mat=w, bevel=0.012), box((1.22, 0.24, 1.47), (0, 0.0, 0.015), mat=M("cream", "#dcb653", rough=0.95), bevel=0.01), box((1.25, 0.05, 1.5), (0, 0.14, 0), mat=w, bevel=0.012)] + [box((0.012, 0.012, 1.44), (x, -0.166, 0.03), mat=M("grey"), bevel=0) for x in (-0.3, 0, 0.3)] + [words("COLD SIDE", 0.24, (0, -0.168, 1.05), mat=M("blue", "#2f5f86"))]; return stand(dirty(one(o), 3, grime=0.3, frost=0.25), -40, 0, 8)


@thing("parts/radio_core")
def _():
    o = [box((1.3, 0.8, 0.22), mat=M("steel", "#8d8f88", rough=0.45), bevel=0.02)]
    for x, y, h in ((-0.45, 0.12, 0.5), (-0.1, 0.18, 0.58), (0.25, 0.1, 0.5)): o += [cyl(0.12, 0.09, (x, y, 0.22), mat=M("ink")), cyl(0.10, h, (x, y, 0.30), mat=M("glass", "#d8e0dc", alpha=0.4), bevel=0.05), cyl(0.045, h * 0.6, (x, y, 0.33), mat=M("amber", glow=3)), cyl(0.10, 0.06, (x, y, 0.26 + h), mat=M("chrome"))]
    o += [box((0.28, 0.34, 0.36), (0.50, 0.16, 0.22), mat=M("dark"), bevel=0.02), torus(0.12, 0.05, M("copper"), (0.5, -0.02, 0.4), (90, 0, 0)), *[cyl(0.10, 0.1, (x, -0.40, 0.11), (90, 0, 0), mat=M("black")) for x in (-0.42, -0.1)], box((0.42, 0.02, 0.12), (0.36, -0.405, 0.05), mat=M("amber", "#d08a2c", glow=0.8), bevel=0)] + [pipe([(-0.3 + 0.2 * i, -0.22, 0.23), (-0.2 + 0.2 * i, -0.3, 0.36), (-0.1 + 0.2 * i, -0.2, 0.23)], 0.016, M(c)) for i, c in enumerate(("red", "yellow", "blue"))]; return stand(dirty(one(o), 3, dust=0.35), -28, 10)


@thing("story/receiver", tone=0.40)
def _():
    w, d, k, c = M("wood", "#7a5836"), M("wood", "#5d4229"), M("ink", "#1d201f"), M("copper")   # a set built at a kitchen table: horn, coil, one valve, one big dial
    o = [box((1.36, 0.62, 0.66), mat=w, bevel=0.03), box((1.46, 0.72, 0.06), (0, 0, -0.05), mat=d, bevel=0.015), box((1.42, 0.68, 0.05), (0, 0, 0.66), mat=d, bevel=0.012), box((1.22, 0.02, 0.52), (0, -0.31, 0.07), mat=k, bevel=0.01)]
    o += [cyl(0.215, 0.03, (-0.30, -0.32, 0.33), (90, 0, 0), mat=M("cream", "#d8c79c")), cyl(0.10, 0.09, (-0.30, -0.34, 0.33), (90, 0, 0), mat=M("black")), box((0.022, 0.02, 0.17), (-0.25, -0.36, 0.36), (0, 24, 0), mat=M("red"), bevel=0), box((0.40, 0.02, 0.15), (0.32, -0.325, 0.36), mat=M("amber", "#f0a040", glow=2.2), bevel=0), *[cyl(0.06, 0.09, (x, -0.32, 0.18), (90, 0, 0), mat=M("black")) for x in (0.18, 0.46)]]
    o += [cyl(0.19, 0.44, (-0.40, 0.06, 0.71), mat=M("cream", "#b9a878")), *[torus(0.20, 0.022, c, (-0.40, 0.06, 0.76 + 0.045 * i), seg=36) for i in range(8)], cyl(0.10, 0.08, (0.0, 0.08, 0.71), mat=k), cyl(0.085, 0.36, (0.0, 0.08, 0.79), mat=M("glass", "#d8e0dc", alpha=0.4), bevel=0.05), cyl(0.04, 0.24, (0.0, 0.08, 0.82), mat=M("amber", glow=3.5))]
    o += [lathe([(0.055, 0), (0.06, 0.30), (0.10, 0.52), (0.24, 0.74), (0.46, 0.90), (0.48, 0.92), (0.44, 0.91), (0.22, 0.75), (0.08, 0.52), (0.04, 0.30)], mat=M("brass"), seg=48)]; o[-1].data.transform(Matrix.Translation((0.44, 0.10, 0.70)) @ Matrix.Rotation(math.radians(38), 4, "X") @ Matrix.Rotation(math.radians(12), 4, "Y"))
    return stand(dirty(one(o + [pipe([(-0.20, 0.06, 1.05), (-0.1, 0.02, 1.16), (0.0, 0.06, 1.14)], 0.016, c)]), 3, grime=0.3, dust=0.2), -26, 8)


@thing("parts/light_guide", tone=0.44)
def _():
    o = [torus(0.62 - 0.03 * (i % 3), 0.035, M("glass", "#cfeef2", alpha=0.85, rough=0.08, glow=0.35), (0, 0, 0.05 + 0.055 * i)) for i in range(7)]; o += [pipe([(0.6, 0.1, 0.35), (0.85, -0.3, 0.45), (0.55, -0.72, 0.35)], 0.05, M("black")), rod((0.55, -0.72, 0.35), (0.35, -0.98, 0.32), 0.10, M("brass")), ball(0.085, (0.33, -1.0, 0.32), mat=M("teal", "#d6fff8", glow=6)), pipe([(-0.6, -0.1, 0.35), (-0.9, -0.35, 0.3), (-0.75, -0.7, 0.2)], 0.05, M("black")), rod((-0.75, -0.7, 0.2), (-0.62, -0.95, 0.18), 0.10, M("brass"))] + [torus(0.10, 0.03, M("black"), (x, y, 0.2), (90, 0, t)) for x, y, t in ((0.6, 0.15, 10), (-0.55, 0.25, -20), (0.0, -0.6, 90))]; return stand(one(o), 0, 20)


@thing("parts/processor", tone=0.38)
def _():
    o = [box((1.3, 1.3, 0.07), mat=M("olive", "#2f5a3e", rough=0.4), bevel=0.01), box((0.92, 0.92, 0.09), (0, 0, 0.07), mat=M("steel", "#b4b7b6", rough=0.25), bevel=0.05), words("MX-31\nDO NOT ASK", 0.13, (0, 0.05, 0.165), (0, 0, 0), M("ink"))]; o += [box((0.045, 0.10, 0.02), (x, s * 0.60, 0.065), mat=M("brass"), bevel=0) for x in np.linspace(-0.56, 0.56, 15) for s in (-1, 1)] + [box((0.10, 0.045, 0.02), (s * 0.60, y, 0.065), mat=M("brass"), bevel=0) for y in np.linspace(-0.5, 0.5, 13) for s in (-1, 1)]; o += [cyl(0.015, 0.1, (x, y, -0.09), mat=M("brass"), seg=6) for x in np.linspace(-0.58, 0.58, 14) for y in np.linspace(-0.58, 0.58, 14) if max(abs(x), abs(y)) > 0.4]
    return stand(dirty(one(o), 2, dust=0.15), -32, 22)


# ---------------------------------------------------------------- devices, what bosses leave, papers

@thing("devices/pocket_radio")
def _():
    o = [box((0.95, 0.34, 1.35), mat=M("red", "#8a4a2a"), bevel=0.06), box((0.86, 0.03, 0.62), (0, -0.17, 0.12), mat=M("cream", "#b9ad8c"), bevel=0.02), box((0.72, 0.03, 0.17), (0, -0.175, 1.02), mat=M("cream"), bevel=0.01), box((0.02, 0.03, 0.17), (0.12, -0.185, 1.02), mat=M("red"), bevel=0), cyl(0.13, 0.08, (0.26, -0.16, 0.86), (90, 0, 0), mat=M("dark")), rod((0.36, 0.05, 1.3), (0.74, 0.05, 2.2), 0.02, M("chrome")), ball(0.04, (0.74, 0.05, 2.2), mat=M("chrome"))]
    o += [cyl(0.026, 0.02, (-0.34 + 0.085 * i, -0.178, 0.19 + 0.085 * j), (90, 0, 0), mat=M("ink"), seg=8) for i in range(9) for j in range(6)] + [box((0.5, 0.36, 0.09), (-0.2, 0, 0.62), (0, 3, 0), mat=M("steel", "#a7a8a4", metal=0.3), bevel=0.004)] + [rod((-0.28 + 0.07 * i, -0.195, 0.98), (-0.28 + 0.07 * i, -0.195, 1.03), 0.006, M("ink"), seg=6) for i in range(9)]; return stand(dirty(one(o), 3, grime=0.3, wear=0.3), -26)


ob("devices/hand_dynamo", "a78554", U(-30), dict(grime=0.2))
@thing("devices/pulse_meter")
def _():
    o = [box((1.15, 0.30, 0.85), mat=M("cream", "#b9bcb4"), bevel=0.07), box((0.92, 0.03, 0.56), (0, -0.15, 0.20), mat=M("ink", "#0c1a14", rough=0.1), bevel=0.01), pipe([(x, -0.175, 0.44 + z) for x, z in ((-0.42, 0), (-0.2, 0), (-0.13, 0.06), (-0.06, 0), (0.0, -0.10), (0.06, 0.25), (0.13, -0.16), (0.18, 0), (0.28, 0.05), (0.42, 0))], 0.016, M("teal", "#7dff9a", glow=4), smooth=False), cyl(0.06, 0.05, (0.42, -0.15, 0.10), (90, 0, 0), mat=M("red"))]
    o += [pipe([(0.55, 0, 0.3), (0.95, -0.1, 0.2), (0.9, -0.6, 0.06), (0.45, -0.7, 0.10)], 0.035, M("rubber")), box((0.36, 0.2, 0.22), (0.32, -0.72, 0.0), (0, 0, 14), mat=M("blue", "#4a6a78"), bevel=0.05), box((0.62, 0.34, 0.1), (0, 0, 0.84), mat=M("cloth", "#3c3f3a"), bevel=0.02)]; return stand(dirty(one(o), 3, grime=0.3), -26, 4)


@thing("devices/heat_sink", tone=0.42)
def _():
    o = [box((1.2, 1.0, 0.12), mat=M("copper"), bevel=0.01)] + [box((0.034, 0.98, 0.78), (-0.56 + i * 0.086, 0, 0.12), mat=M("steel", "#a9adb0", rough=0.3), bevel=0) for i in range(14)] + [pipe([(-0.75, y, 0.55), (0, y, 0.55), (0.75, y, 0.55), (0.86, y, 0.40), (0.75, y, 0.06), (0.4, y, 0.05)], 0.045, M("copper")) for y in (-0.28, 0.28)]; return stand(dirty(one(o), 3, dust=0.3), -38, 8)


@thing("devices/pump_regulator", tone=0.40)
def _():
    b = M("brass"); o = [rod((-0.8, 0, 0), (0.8, 0, 0), 0.13, b)] + [kit._done(cyl(0.21, 0.2, mat=b, seg=6), (x, 0, 0), (0, 90, 0)) for x in (-0.85, 0.65)] + [cyl(0.28, 0.42, (0, 0, -0.42), mat=b), cyl(0.34, 0.12, (0, 0, -0.52), mat=M("red")), rod((0, 0, 0.1), (0, 0, 0.4), 0.08, b)]
    o += [kit._done(cyl(0.48, 0.18, mat=M("brass", rough=0.25), seg=48), (0, -0.02, 0.80), (90, 0, 0)), kit._done(cyl(0.42, 0.012, mat=M("cream", "#e4dcc6")), (0, -0.20, 0.80), (90, 0, 0)), prism([(-0.02, -0.08), (0.02, -0.08), (0.008, 0.33), (-0.008, 0.33)], 0.012, (0, -0.215, 0.80), (90, 38, 0), mat=M("red"), bevel=0)]; o += [box((0.016, 0.01, 0.08), (0.36 * math.cos(a), -0.215, 0.80 + 0.36 * math.sin(a)), (0, 90 - math.degrees(a), 0), mat=M("ink"), bevel=0) for a in [math.radians(-40 + 26 * i) for i in range(11)]]
    return stand(dirty(one(o), 3, grime=0.35), -24)


@thing("devices/strobe_charm", tone=0.40)
def _():
    o = [torus(0.34, 0.035, M("steel"), (0, 0, 1.35), (90, 0, 0))] + [torus(0.09, 0.024, M("steel"), (0.0, 0, 0.97 - 0.13 * i), (90, 0, 90 * (i % 2)), squash=1) for i in range(3)] + [box((0.62, 0.40, 0.42), (0, 0, 0.10), mat=M("dark"), bevel=0.04), lathe([(0.001, 0), (0.24, 0), (0.25, 0.1), (0.20, 0.24), (0.001, 0.32)], (0, -0.18, 0.31), (90, 0, 0), mat=M("glass", "#cfe4ee", alpha=0.55)), ball(0.13, (0, -0.24, 0.31), mat=M("white", glow=7)), *[torus(q, 0.012, M("chrome"), (0, -0.30, 0.31), (90, 0, 0)) for q in (0.09, 0.16)], torus(0.25, 0.04, M("red"), (0, -0.19, 0.31), (90, 0, 0)), box((0.12, 0.02, 0.05), (-0.2, -0.205, 0.12), mat=M("red"), bevel=0)]; return stand(dirty(one(o), 3, grime=0.3, wear=0.4), -24, 0, 14)


@thing("devices/lattice_pin", tone=0.40)
def _():
    o = [rod((0, 0, -1.3), (0, 0, 0.2), 0.02, M("chrome"), 0.055), cyl(0.12, 0.07, (0, 0, 0.18), mat=M("brass")), torus(0.10, 0.03, M("brass"), (0, 0, 0.05))]; c = crystals(8, 7, GLASSY(), h=(0.45, 0.95), spread=0.95)
    for x in c: x.data.transform(Matrix.Translation((0, 0, 0.24)))
    return lay(one(o + c), 54, 0)


def page(w, h, lines, head=None, seed=0, color="#cdc3a8", curl=0.16, stamp=None):
    o = [sheet_of(w, h, M("paper", color), curl, seed)] + rows(lines, w * 0.76, 0.026, h * 0.20, M("ink", "#3a372f"), seed)
    if head: o.append(words(head, 0.19 * w, (0, h * 0.36, 0.045), (0, 0, 0), M("red", "#8f2a1c")))
    if stamp: o += [words(stamp, 0.17 * w, (w * 0.12, -h * 0.28, 0.05), (0, 0, 16), M("red", "#a8321f"))]
    return o


thing("devices/final_notice", tone=0.46)(lambda: stand(dirty(one([box((1.25, 1.55, 0.08), (0, 0, -0.09), mat=M("wood", "#4f3a26"), bevel=0.03)] + page(1.1, 1.4, 9, "FINAL\nNOTICE", 3, stamp="OVERDUE") + [box((0.5, 0.18, 0.10), (0, 0.76, 0), mat=M("steel"), bevel=0.03)]), 1, grime=0.18), -16, 44))
@thing("story/delivery_receipt", tone=0.50)
def _():
    o = [grid(lambda u, v: ((u - 0.5) * 0.72, (0.5 - v) * 1.8, 0.30 * max(0, v - 0.62) ** 1.6 * 2.2 + 0.26 * max(0, 0.22 - v) ** 1.4 * 3), 10, 50, 0.008, M("paper", "#d9d2bd"))] + rows(10, 0.56, 0.024, 0.32, M("ink", "#4a453c"), 8) + [words("RECEIPT", 0.17, (0, 0.50, 0.03), (0, 0, 0)), words("1 UNIT", 0.15, (0, -0.42, 0.05), (0, 0, 0)), box((0.44, 0.10, 0.006), (0, 0.39, 0.02), mat=M("amber", "#d68a2a", glow=0), bevel=0)]; return stand(dirty(one(o), 2, grime=0.2), -28, 40)
@thing("story/route_log", tone=0.42)
def _():
    o = [box((1.24, 1.72, 0.06), (0, 0, -0.075), mat=M("wood", "#7d5a36"), bevel=0.02)] + page(1.06, 1.46, 11, "ROUTE 9", 6, "#d2c8ac", 0.10) + [box((0.56, 0.15, 0.07), (0, 0.80, 0), mat=M("steel"), bevel=0.03), kit._done(cyl(0.07, 0.52, mat=M("steel")), (-0.26, 0.84, 0.08), (0, 90, 0))] + [pipe([(-0.36, y, 0.05), (-0.30, y - 0.05, 0.05), (-0.20, y + 0.06, 0.05)], 0.014, M("red"), smooth=False) for y in (0.10, -0.12, -0.34)]
    return stand(dirty(one(o + [rod((0.60, -0.70, 0.0), (0.60, 0.10, 0.0), 0.045, M("yellow")), rod((0.60, 0.10, 0.0), (0.60, 0.24, 0.0), 0.045, M("cream"), 0.004)]), 3, grime=0.3), -20, 46)
@thing("story/deferral_tag", tone=0.46)
def _():
    w = M("cream", "#d8dcd6", rough=0.4); o = [grid(lambda u, v: (0.62 * math.cos(u * 6.2832), 0.50 * math.sin(u * 6.2832), (v - 0.5) * 0.26 + 0.02 * math.sin(u * 6.28 * 2)), 60, 4, 0.02, w, 60), grid(lambda u, v: (0.632 * math.sin((u - 0.5) * 1.9), -0.512 * math.cos((u - 0.5) * 1.9), (v - 0.5) * 0.42), 20, 4, 0.02, w, 60), words("M. VOSS", 0.17, (0, -0.545, 0.08)), words("4 C", 0.13, (0.0, -0.545, -0.09), mat=M("blue", "#2f7f8c")), ball(0.04, (0.62, 0, 0), mat=M("teal"))]
    return stand(dirty(one(o + [box((0.5, 0.012, 0.035), (0, -0.525, 0.155), mat=M("blue", "#2f7f8c"), bevel=0)]), 2, frost=0.3, grime=0.15), -18, 18, 10)
@thing("story/signature_card", tone=0.50)
def _():
    o = [sheet_of(1.6, 1.0, M("paper", "#d9d2bd"), 0.08, 5), box((1.2, 0.016, 0.004), (0, -0.20, 0.03), mat=M("ink"), bevel=0), words("X", 0.17, (-0.62, -0.12, 0.03), (0, 0, 0), M("red")), words("SIGN HERE", 0.12, (0, -0.31, 0.03), (0, 0, 0), M("ink", "#6a6355")), *rows(2, 1.2, 0.03, 0.32, M("ink", "#6a6355"), 2), rod((0.2, 0.1, 0.07), (1.0, 0.62, 0.32), 0.05, M("ink"), 0.055), rod((0.10, 0.035, 0.035), (0.2, 0.1, 0.07), 0.008, M("brass"), 0.05)]; return stand(dirty(one(o), 3, grime=0.15), -20, 40)


@thing("boss/van_spring", tone=0.38)
def _():
    m = M("iron", "#625e59"); o = []
    for i in range(5): k = 1.12 - 0.19 * i; o.append(grid(lambda u, v, i=i, k=k: ((u - 0.5) * 2 * k, (v - 0.5) * 0.42, 0.44 * (1 - ((u - 0.5) * 2 * k / 1.12) ** 2) - 0.095 * i), 40, 3, 0.085, m, 40))
    o += [rod((s * 1.14, -0.22, 0.03), (s * 1.14, 0.22, 0.03), 0.12, m) for s in (-1, 1)] + [box((0.34, 0.54, 0.58), (0, 0, 0.00), mat=M("dark"), bevel=0.02)] + [rod((x, y, -0.14), (x, y, 0.68), 0.045, M("steel")) for x in (-0.11, 0.11) for y in (-0.23, 0.23)] + [box((0.2, 0.25, 0.012), (0.55, 0, 0.30), (0, 24, 0), mat=M("orange"), bevel=0)]; return lay(dirty(one(o), 3, rust=0.45, wear=0.5), 30, 24)


@thing("boss/sorter_tooth", tone=0.38)
def _():
    y = M("yellow", "#b5851f"); b = beam([(-0.95, 0.28, 0.34, 0.02), (-0.55, 0.30, 0.36, 0.0), (-0.1, 0.27, 0.30, -0.03), (0.4, 0.22, 0.19, -0.10), (0.85, 0.16, 0.09, -0.20), (1.12, 0.10, 0.03, -0.28)], M("steel", "#83817b", rough=0.38), 0.2); o = [b, beam([(-1.0, 0.31, 0.37, 0.02), (-0.36, 0.33, 0.38, 0.0)], y, 0.2), rod((-0.66, -0.36, 0.02), (-0.66, 0.36, 0.02), 0.10, M("dark")), words("C-3104", 0.17, (-0.68, -0.345, -0.22), mat=M("ink"))]; return lay(dirty(one(o), 3, rust=0.3, wear=0.75, grime=0.3), 38, 24, flip=False)


@thing("boss/pump_heart", tone=0.40)
def _():
    b = M("brass", "#a9793a", rough=0.34); o = [lathe([(0.001, 0), (0.95, 0), (0.95, 0.05), (0.32, 0.12), (0.26, 0.42), (0.18, 0.50), (0.001, 0.50)], mat=b, seg=60)]
    for i in range(7):
        a0 = i * 6.2832 / 7
        def fn(u, v): q = 0.24 + 0.70 * u; a = a0 + 1.25 * u ** 0.8; h = 0.10 + (0.34 - 0.14 * u) * v; return (q * math.cos(a), q * math.sin(a), h)
        o.append(grid(fn, 24, 6, 0.05, b, 60))
    o += [cyl(0.11, 0.02, (0, 0, 0.495), mat=M("ink", "#0a0a0a")), box((0.05, 0.05, 0.02), (0.11, 0, 0.50), mat=M("ink"), bevel=0)]; return stand(dirty(one(o), 3, moss=0.3, grime=0.35), 10, 36, 10)


@thing("boss/shift_core", tone=0.36)
def _():
    o = [box((0.95, 0.95, 0.95), mat=M("dark", "#24282a"), bevel=0.05)] + [box((1.02, 0.08, 0.05), (0, -0.48, 0.14 + 0.13 * i), mat=M("steel", "#777c7c"), bevel=0.01) for i in range(6)] + [cyl(0.24, 0.10, (0, -0.46, 0.48), (90, 0, 0), mat=M("steel")), cyl(0.18, 0.04, (0, -0.55, 0.48), (90, 0, 0), mat=M("amber", glow=4)), box((0.7, 0.7, 0.08), (0, 0, 0.95), mat=M("steel", "#8a8f8e"), bevel=0.02)] + [box((0.05, 0.62, 0.14), (-0.28 + 0.112 * i, 0, 1.02), mat=M("steel", "#8a8f8e"), bevel=0) for i in range(6)]
    o += [pipe([(0.46, y, 0.3), (0.8, y - 0.1, 0.25), (0.85, y - 0.5, 0.05), (0.6 + 0.2 * k, y - 0.75, 0.02)], 0.045, M(c)) for k, (y, c) in enumerate(((-0.2, "ink"), (0.05, "red"), (0.25, "yellow")))]; return stand(dirty(one(o), 3, frost=0.35, grime=0.2), -34, 4)


@thing("boss/noon_mirror", tone=0.46)
def _():
    hexa = lambda k: [(k * math.cos(math.radians(60 * i + 30)), k * math.sin(math.radians(60 * i + 30))) for i in range(6)]; o = [prism(hexa(1.0), 0.09, mat=M("cream", "#9c937f"), bevel=0.02), prism(hexa(0.90), 0.03, (0, 0, 0.085), mat=M("chrome", "#ffd996", rough=0.20, glow=0.22), bevel=0.012), prism([(-0.42, -0.30), (-0.22, -0.36), (0.36, 0.62), (0.16, 0.66)], 0.004, (0, 0, 0.116), mat=M("white", "#fff3d6", glow=1.3), bevel=0), kit._done(crumple(1.5, 0.75, M("cloth", "#74452c"), 3, 0.24, 2.0, 0.03), (0.25, -0.66, 0.12), (0, 0, 16))]; return stand(one(o), -10, 48, 8)


@thing("boss/orchard_heartwood", tone=0.34)
def _():
    rnd = random.Random(2); edge = lambda k, a: k * (1 + 0.10 * noise3(math.cos(a) * 1.2, math.sin(a) * 1.2, 0.4) + 0.05 * noise3(math.cos(a) * 4, math.sin(a) * 4, 1)); n = 72; ring = lambda k, z: [(edge(k, i * 6.2832 / n) * math.cos(i * 6.2832 / n), edge(k, i * 6.2832 / n) * math.sin(i * 6.2832 / n), z) for i in range(n)]
    o = [loft([ring(0.92, 0), ring(1.0, 0.08), ring(1.0, 0.38), ring(0.94, 0.42)], M("ink", "#2c2622", rough=0.85), 50)]; tone = ("#6b4a30", "#5a3d28", "#7a5636", "#4c3322")
    o += [loft([ring(0.92 - 0.062 * i, 0.42 + 0.002 * i), ring(0.92 - 0.062 * i, 0.424 + 0.004 * i)], M("wood", tone[i % 4]) if i not in (5, 9) else M("teal", "#2fae9f", glow=0.7), 50) for i in range(14)]
    return stand(one(o + [x for x in [kit._done(one_(crystals(5, 9, GLASSY(), h=(0.4, 0.85), spread=0.6)), (0.66, -0.46, 0.34))]] + [prism([(0.0, 0.0), (0.95, 0.03), (0.98, -0.05)], 0.02, (0, 0, 0.46), (0, 0, 130), mat=M("ink", "#120e0b"), bevel=0)]), -10, 30)


@thing("boss/adjuster_seal", tone=0.44)
def _():
    o = [lathe([(0.001, 0.62), (0.09, 0.62), (0.10, 0.9), (0.20, 1.05), (0.24, 1.22), (0.18, 1.40), (0.001, 1.46)], mat=M("dark"), seg=40), box((1.2, 0.72, 0.34), (0, 0, 0.30), mat=M("cream", "#d5d9da", rough=0.25), bevel=0.05), box((0.5, 0.4, 0.12), (0, 0, 0.62), mat=M("cream", "#d5d9da", rough=0.25), bevel=0.03), box((1.12, 0.64, 0.10), (0, 0, 0.21), mat=M("rubber", "#5a1a14"), bevel=0.01), box((0.9, 0.02, 0.07), (0, -0.365, 0.50), mat=M("white", glow=4), bevel=0), words("CLOSED", 0.17, (0, -0.375, 0.39), mat=M("red", "#a8241a"))]
    o += [sheet_of(1.7, 1.15, M("paper"), 0.05, 2), words("CLOSED", 0.30, (-0.1, -0.44, 0.03), (0, 0, 8), M("red", "#a8241a"))]; return stand(dirty(one(o), 3, grime=0.15), -26, 12)


# ---------------------------------------------------------------- weapons: x runs to the business end, z is up, -y faces us

def grip(x0, x1, r, mat, n=0): return [rod((x0, 0, 0), (x1, 0, 0), r, mat)] + [torus(r * 1.02, r * 0.16, mat, (x0 + (x1 - x0) * (i + 0.5) / n, 0, 0), (0, 90, 0), seg=20) for i in range(n)]
def wrap(x0, x1, r, mat): n = max(3, int((x1 - x0) / (r * 0.7))); return [torus(r * 1.0, r * 0.30, mat, (x0 + (x1 - x0) * (i + 0.5) / n, 0, 0), (0, 90 + 8 * math.sin(i * 2.1), 0), seg=20) for i in range(n)]
def side(points, thick, mat, y=0, bevel=0.012): return prism(points, thick, (0, thick / 2 + y, 0), (90, 0, 0), mat=mat, bevel=bevel)  # an outline in x and z
def edge(points, back, thick, mat=None):
    """A sharp rim along points in x and z, with its root on `back`."""
    a = [(x, -thick / 2, z) for x, z in back]; b = [(x, 0, z) for x, z in points]; c = [(x, thick / 2, z) for x, z in back]; return loft([a, b, c], mat or M("chrome", rough=0.16), 12, False)


W = L(lean=45, roll=0)
def armed(name, dirt=dict(grime=0.3, wear=0.3), roll=8, tone=0.36, lean=45, **how):
    def keep(fn): THINGS["weapons/" + name] = lambda: (lay(dirty(one(fn()), len(name), **dirt), lean, roll), dict(tone=tone, **how)); return fn
    return keep


@armed("road_baton", dict(grime=0.25, dust=0.2), tone=0.30)
def _(): k = M("black", "#2a2c2e", rough=0.35); return [rod((-0.95, 0, 0), (1.15, 0, 0), 0.095, k), ball(0.10, (1.15, 0, 0), mat=k), ball(0.12, (-0.97, 0, 0), mat=k), rod((-0.42, 0, 0), (-0.42, 0, 0.46), 0.08, k), ball(0.13, (-0.42, 0, 0.48), (1, 1, 0.7), k), torus(0.10, 0.03, M("steel"), (-0.25, 0, 0), (0, 90, 0)), box((0.34, 0.03, 0.10), (0.45, -0.085, -0.05), mat=M("cream", "#b9b7a8"), bevel=0.01)] + [torus(0.096, 0.012, M("dark"), (-0.92 + 0.045 * i, 0, 0), (0, 90, 0), seg=16) for i in range(9)]


def axe_handle(mat, x1=1.0, r=0.062): return [beam([(-1.15, r * 1.0, r * 1.75, -0.06), (-1.05, r, r * 1.35, -0.03), (-0.6, r * 0.9, r * 1.15, 0.03), (0.1, r * 0.9, r * 1.1, 0.0), (x1, r * 0.9, r * 1.2, 0.0)], mat, 0.45)]


@armed("fire_axe", dict(grime=0.3, wear=0.45), tone=0.36)
def _():
    red = M("red", "#a32a1c", rough=0.35); head = [(0.62, -0.16), (0.70, -0.40), (0.60, -0.62), (1.24, -0.62), (1.10, -0.40), (1.06, -0.16), (1.06, 0.13), (0.98, 0.20), (0.90, 0.62), (0.80, 0.20), (0.62, 0.13)]
    return axe_handle(M("yellow", "#b08a34"), 1.1) + [side(head, 0.16, red), edge([(0.52, -0.70), (0.92, -0.76), (1.32, -0.70)], [(0.60, -0.60), (0.92, -0.60), (1.24, -0.60)], 0.15)] + wrap(-1.05, -0.60, 0.075, M("rubber"))


@armed("boarding_axe", dict(rust=0.25, grime=0.3, wear=0.4))
def _():
    s = M("steel", "#7d8284", rough=0.36); head = [(0.52, -0.12), (0.60, -0.30), (0.34, -0.66), (0.92, -0.80), (1.18, -0.52), (1.02, -0.12), (1.02, 0.12), (1.22, 0.62), (0.90, 0.40), (0.80, 0.14), (0.52, 0.12)]
    return axe_handle(M("wood", "#6a4a2c")) + [side(head, 0.12, s), edge([(0.26, -0.72), (0.70, -0.92), (1.06, -0.76), (1.28, -0.48)], [(0.36, -0.64), (0.70, -0.76), (0.98, -0.66), (1.16, -0.50)], 0.11)] + wrap(-1.05, -0.45, 0.07, M("leather", "#a88c58")) + [torus(0.10, 0.026, M("leather", "#a88c58"), (-1.24, 0, -0.06), (90, 0, 0)), rod((0.72, -0.08, 0), (0.72, 0.08, 0), 0.05, M("dark"))]


@armed("right_of_way", dict(rust=0.35, wear=0.7, grime=0.2), tone=0.40)
def _():
    m = M("iron", "#75716b", rough=0.4); f = lambda a, q: (0.82 + q * math.cos(a), -0.02 + q * 0.95 * math.sin(a)); arc_ = [math.radians(-170 + 14 * i) for i in range(12)]; blade = [f(a, 0.92) for a in arc_] + [f(a, 0.66 - 0.10 * math.sin((a - arc_[0]) * 1.2)) for a in arc_[::-1]]; o = [side(blade, 0.11, m), edge([f(a, 1.04) for a in arc_], [f(a, 0.90) for a in arc_], 0.10)]
    return o + [rod((-1.25, 0, 0), (1.12, 0, 0), 0.07, M("steel", "#77756f"))] + wrap(-1.2, -0.5, 0.085, M("leather")) + [box((0.16, 0.22, 0.52), (0.82, 0, -0.62), mat=M("dark"), bevel=0.02), box((0.16, 0.22, 0.22), (0.82, 0, -0.10), mat=M("dark"), bevel=0.02), rod((0.82, -0.16, -0.38), (0.82, 0.16, -0.38), 0.06, M("steel")), box((0.36, 0.012, 0.16), (0.38, -0.075, -0.08), mat=M("orange"), bevel=0.004)]


@armed("stock_prod", tone=0.36)
def _(): return [rod((-0.5, 0, 0), (0.95, 0, 0), 0.055, M("yellow", "#c08a24")), rod((-1.2, 0, 0), (-0.45, 0, 0), 0.13, M("black"))] + [torus(0.131, 0.02, M("rubber"), (-1.12 + 0.08 * i, 0, 0), (0, 90, 0)) for i in range(8)] + [box((0.12, 0.05, 0.07), (-0.55, -0.12, 0.03), mat=M("red"), bevel=0.02), rod((0.95, 0, 0), (1.08, 0, 0), 0.10, M("black")), rod((1.05, 0, 0.055), (1.32, 0, 0.09), 0.028, M("brass")), rod((1.05, 0, -0.055), (1.32, 0, -0.09), 0.028, M("brass")), pipe([(1.32, 0, 0.09), (1.37, 0, 0.03), (1.30, 0, 0.01), (1.36, 0, -0.04), (1.32, 0, -0.09)], 0.014, M("white", "#aef0ff", glow=8), smooth=False)]


@armed("engine_block", dict(rust=0.35, grime=0.45, wear=0.3), tone=0.34)
def _():
    m = M("iron", "#6c6f6d"); o = [rod((-1.35, 0, 0), (0.9, 0, 0), 0.075, M("steel", "#77756f"))] + wrap(-1.3, -0.6, 0.09, M("cloth", "#8a4a2a")) + [box((0.62, 0.62, 1.15), (0.90, 0, -0.58), mat=m, bevel=0.03), box((0.10, 0.68, 1.22), (0.62, 0, -0.61), mat=m, bevel=0.02), box((0.12, 0.60, 1.12), (1.24, 0, -0.56), mat=M("orange", "#8f3f22"), bevel=0.03)]
    o += [cyl(0.115, 0.03, (0.90, -0.315, -0.42 + 0.28 * i), (90, 0, 0), mat=M("dark")) for i in range(4)] + [cyl(0.075, 0.05, (0.90, -0.318, -0.42 + 0.28 * i), (90, 0, 0), mat=M("ink", "#080808")) for i in range(4)] + [cyl(0.035, 0.05, (0.69, -0.31, -0.5 + 0.2 * i), (90, 0, 0), mat=M("steel"), seg=6) for i in range(6)] + [pipe([(1.3, -0.2, 0.5), (1.45, -0.3, 0.2), (1.42, -0.25, -0.3), (1.25, -0.2, -0.45)], 0.055, M("rubber"))]; return o


@armed("ram_hammer", tone=0.38)
def _():
    y = M("yellow", "#c08a24"); o = [rod((-1.3, 0, 0), (0.72, 0, 0), 0.075, M("steel", "#77756f"))] + wrap(-1.25, -0.6, 0.09, M("rubber")) + [rod((0.90, 0, -0.52), (0.90, 0, 0.34), 0.24, y), rod((0.90, 0, 0.34), (0.90, 0, 0.58), 0.12, M("chrome")), rod((0.90, 0, 0.58), (0.90, 0, 0.82), 0.27, M("iron")), rod((0.90, 0, -0.72), (0.90, 0, -0.50), 0.28, M("iron")), torus(0.245, 0.03, M("dark"), (0.90, 0, 0.30)), torus(0.245, 0.03, M("dark"), (0.90, 0, -0.42))]
    return o + [pipe([(0.66, -0.12, -0.36), (0.35, -0.22, -0.42), (0.10, -0.16, -0.14), (-0.3, -0.10, -0.02)], 0.035, M("rubber")), pipe([(0.68, -0.12, 0.22), (0.35, -0.22, 0.34), (0.0, -0.16, 0.12), (-0.3, -0.10, 0.02)], 0.035, M("red")), box((0.30, 0.2, 0.2), (-0.40, 0, -0.10), mat=M("dark"), bevel=0.02)]


@armed("kiln_hammer", dict(soot=0.35, wear=0.2), tone=0.38)
def _():
    k = M("iron", "#4a4543"); h = M("hot", "#ff6a24", glow=2.4); o = [rod((-1.3, 0, 0), (0.66, 0, 0), 0.07, k)] + wrap(-1.25, -0.65, 0.085, M("leather")) + [rod((0.92, 0, -0.50), (0.92, 0, 0.50), 0.22, h)] + [torus(0.24, 0.055, k, (0.92, 0, z), seg=8) for z in (-0.52, -0.28, 0.0, 0.28, 0.52)] + [rod((0.92 + 0.25 * math.cos(a), 0.25 * math.sin(a), -0.55), (0.92 + 0.25 * math.cos(a), 0.25 * math.sin(a), 0.55), 0.03, k) for a in [i * 6.2832 / 8 for i in range(8)]] + [rod((0.92, 0, z), (0.92, 0, z * 1.32), 0.29, k) for z in (-0.54, 0.54)]; return o


@armed("sorters_fist", dict(rust=0.35, wear=0.5, grime=0.3), tone=0.36)
def _():
    y = M("yellow", "#b5851f"); s = M("steel", "#83817b"); o = [rod((-1.35, 0, 0), (0.45, 0, 0), 0.085, M("steel", "#6b6964"))] + wrap(-1.3, -0.65, 0.10, M("rubber")) + [box((0.42, 0.42, 0.44), (0.60, 0, -0.22), mat=y, bevel=0.04), rod((0.60, -0.26, 0), (0.60, 0.26, 0), 0.12, M("dark"))]
    for sz in (-1, 1):
        for y0 in ((-0.13, 0.13) if sz > 0 else (0,)): o += [beam([(0, 0.075, 0.12, 0), (0.42, 0.075, 0.10, 0)], y, 0.2), beam([(0, 0.07, 0.10, 0), (0.30, 0.055, 0.06, 0), (0.48, 0.03, 0.015, 0)], s, 0.2)]; a, b = o[-2:]; kit._done(a, (0.72, y0, 0.16 * sz), (0, -52 * sz, 0)); kit._done(b, (0.96, y0, 0.47 * sz), (0, 34 * sz, 0)); o.append(rod((0.97, y0 - 0.10, 0.47 * sz), (0.97, y0 + 0.10, 0.47 * sz), 0.085, M("dark")))
    return o + [pipe([(0.45, -0.22, 0.1), (0.2, -0.25, 0.25), (-0.1, -0.15, 0.1), (-0.4, -0.10, 0.0)], 0.03, M("rubber"))]


def stock(mat, x=-0.35, l=0.85, drop=0.22): return beam([(x - l, 0.055, 0.20, -drop), (x - l + 0.05, 0.065, 0.20, -drop), (x - l * 0.45, 0.06, 0.125, -drop * 0.55), (x - 0.12, 0.05, 0.085, -0.06), (x + 0.15, 0.055, 0.095, -0.03)], mat, 0.45)
def trigger(x, mat): return [pipe([(x - 0.12, 0, -0.10), (x - 0.10, 0, -0.24), (x + 0.10, 0, -0.24), (x + 0.12, 0, -0.10)], 0.016, mat), rod((x, 0, -0.08), (x - 0.02, 0, -0.19), 0.016, mat)]


@armed("nail_rifle", tone=0.36, lean=40)
def _():
    o = [stock(M("wood", "#7a5a34"), -0.3, 0.85, 0.20), beam([(-0.42, 0.10, 0.13, 0.03), (0.10, 0.11, 0.16, 0.03), (0.32, 0.09, 0.13, 0.03)], M("orange", "#b0521d"), 0.35), rod((0.30, 0, 0.06), (1.25, 0, 0.06), 0.042, M("steel")), rod((1.12, 0, 0.06), (1.30, 0, 0.06), 0.065, M("dark")), side([(0.10, -0.08), (0.34, -0.08), (0.52, -0.58), (0.30, -0.62)], 0.09, M("dark")), rod((-0.35, 0, 0.24), (0.28, 0, 0.24), 0.10, M("grey", "#6d7672"))] + trigger(-0.18, M("dark")) + [side([(-0.34, -0.04), (-0.16, -0.04), (-0.26, -0.42), (-0.42, -0.40)], 0.08, M("rubber"))]
    return o + [pipe([(-0.35, 0, 0.24), (-0.55, -0.03, 0.22), (-0.42, -0.10, 0.06)], 0.03, M("rubber"))] + [rod((0.36 + 0.022 * i, -0.055, -0.14 - 0.05 * i), (0.52 + 0.015 * i, -0.055, -0.10 - 0.05 * i), 0.012, M("chrome"), seg=6) for i in range(8)] + [torus(0.06, 0.02, M("copper"), (0.75, 0, 0.06), (0, 90, 0)), torus(0.06, 0.02, M("copper"), (0.79, 0, 0.06), (0, 90, 0))]


@armed("pump_rifle", tone=0.36, lean=40)
def _():
    b = M("brass"); o = [stock(M("wood", "#5f4026"), -0.32, 0.88), rod((-0.35, 0, 0.05), (1.32, 0, 0.05), 0.045, M("steel", "#83878a")), rod((-0.25, 0, -0.10), (1.05, 0, -0.10), 0.075, b), rod((0.40, 0, -0.10), (0.86, 0, -0.10), 0.115, M("wood", "#7a5a34")), box((0.42, 0.13, 0.24), (-0.18, 0, -0.10), mat=M("dark"), bevel=0.03), rod((1.05, 0, -0.10), (1.10, 0, -0.10), 0.09, M("dark"))] + trigger(-0.30, b)
    return o + [torus(0.118, 0.012, M("ink"), (0.45 + 0.06 * i, 0, -0.10), (0, 90, 0), seg=20) for i in range(7)] + [kit._done(one_([cyl(0.12, 0.05, mat=b), cyl(0.10, 0.052, mat=M("cream")), box((0.012, 0.09, 0.055), (0, 0.03, 0), mat=M("red"), bevel=0)]), (-0.18, -0.09, 0.03), (90, 0, 0), None, None)] + [box((0.05, 0.02, 0.09), (1.24, 0, 0.09), mat=M("dark"), bevel=0), rod((-0.05, 0, 0.12), (0.05, 0, 0.26), 0.02, b)]


@armed("long_barrel", dict(rust=0.35, grime=0.25), tone=0.36, lean=40)
def _():
    s = M("steel", "#77787a", rough=0.4); o = [stock(M("wood", "#6a4a2c"), -0.72, 0.62, 0.17), rod((-0.80, 0, 0.03), (-0.05, 0, 0.03), 0.075, s), rod((-0.05, 0, 0.03), (0.72, 0, 0.03), 0.062, s), rod((0.72, 0, 0.03), (1.42, 0, 0.03), 0.05, s), rod((1.38, 0, 0.03), (1.50, 0, 0.03), 0.075, M("dark")), box((0.40, 0.15, 0.20), (-0.70, 0, -0.08), mat=M("dark"), bevel=0.02), rod((-0.62, -0.05, 0.08), (-0.55, -0.22, 0.02), 0.025, s), ball(0.045, (-0.55, -0.23, 0.01), mat=s)] + trigger(-0.74, M("dark"))
    o += [torus(0.075, 0.035, M("iron", "#8a6a4a"), (x, 0, 0.03), (0, 90, 0)) for x in (-0.05, 0.72)] + [rod((-0.72, 0, 0.22), (-0.10, 0, 0.22), 0.055, M("black")), rod((-0.14, 0, 0.22), (0.0, 0, 0.22), 0.08, M("black")), rod((0.0, 0, 0.22), (0.008, 0, 0.22), 0.068, M("glass", "#7fc4d6", alpha=1)), box((0.05, 0.05, 0.10), (-0.55, 0, 0.09), mat=M("dark"), bevel=0), box((0.05, 0.05, 0.10), (-0.22, 0, 0.09), mat=M("dark"), bevel=0)]
    return o + [rod((0.95, 0, 0.0), (0.80, -0.20, -0.52), 0.022, s), rod((0.95, 0, 0.0), (1.05, 0.12, -0.52), 0.022, s)] + wrap(-0.35, -0.12, 0.08, M("cloth", "#8d7f6c"))


@armed("coil_rifle", tone=0.36, lean=40)
def _():
    c = M("copper"); o = [stock(M("black", "#34383a"), -0.35, 0.80, 0.18), beam([(-0.50, 0.11, 0.16, 0.0), (0.18, 0.12, 0.17, 0.0), (0.26, 0.09, 0.12, 0.0)], M("grey", "#59625f"), 0.3), rod((0.20, 0, 0.05), (1.35, 0, 0.05), 0.040, M("chrome"))] + trigger(-0.32, M("dark")) + [box((1.0, 0.06, 0.06), (0.78, 0, -0.14), mat=M("black"), bevel=0.01)]
    for i in range(5): x = 0.36 + 0.21 * i; o += [torus(0.085, 0.022, c, (x + 0.034 * k, 0, 0.05), (0, 90, 0), seg=24) for k in range(4)] + [box((0.03, 0.10, 0.14), (x - 0.03, 0, -0.09), mat=M("black"), bevel=0.005)]
    o += [rod((-0.42 + 0.17 * i, 0, 0.16), (-0.42 + 0.17 * i, 0, 0.38), 0.07, M("blue", "#2b4f63")) for i in range(4)] + [cyl(0.072, 0.02, (-0.42 + 0.17 * i, 0, 0.37), mat=M("steel")) for i in range(4)] + [box((0.24, 0.02, 0.07), (-0.10, -0.12, -0.02), mat=M("teal"), bevel=0), side([(-0.10, -0.12), (0.10, -0.12), (0.14, -0.44), (-0.04, -0.44)], 0.13, M("dark")), pipe([(0.12, -0.10, 0.20), (0.34, -0.14, 0.22), (0.36, -0.10, 0.10)], 0.022, M("red"))]; return o


@armed("noon_rifle", dict(salt=0.25, grime=0.15), tone=0.46, lean=40)
def _():
    w = M("cream", "#cfccc0", rough=0.35); o = [stock(M("leather", "#c4b9a4"), -0.32, 0.85, 0.18), beam([(-0.48, 0.09, 0.13, 0.0), (0.20, 0.10, 0.14, 0.0)], w, 0.35), rod((0.15, 0, 0.03), (1.42, 0, 0.03), 0.050, M("chrome", "#e8e2d2")), rod((1.32, 0, 0.03), (1.46, 0, 0.03), 0.075, w)] + trigger(-0.30, M("brass")); hexa = [(0.36 * math.cos(math.radians(60 * i + 30)), 0.36 * math.sin(math.radians(60 * i + 30))) for i in range(6)]
    m = one_([prism(hexa, 0.05, mat=w), prism([(x * 0.88, y * 0.88) for x, y in hexa], 0.02, (0, 0, 0.045), mat=M("chrome", "#ffd996", rough=0.16, glow=0.35))]); kit._done(m, (0.02, -0.02, 0.48), (62, 0, 28), None, None); return o + [m, rod((0.0, 0, 0.12), (0.02, 0.02, 0.42), 0.03, M("brass"))] + [torus(0.052, 0.014, M("brass"), (0.35 + 0.12 * i, 0, 0.03), (0, 90, 0)) for i in range(7)] + [ball(0.05, (0.24, 0, 0.17), mat=M("amber", "#ffd68a", glow=5))]


@thing("weapons/cracked_tablet", tone=0.36)
def _():
    rnd = random.Random(5); o = [box((1.1, 1.55, 0.09), mat=M("black", "#33373a"), bevel=0.04), box((0.94, 1.30, 0.012), (0, 0.02, 0.088), mat=M("ink", "#0d1416", rough=0.06), bevel=0), box((0.94, 0.62, 0.014), (0, 0.36, 0.088), mat=M("teal", "#1c6f72", glow=0.9), bevel=0)] + [box((0.60 * rnd.uniform(0.5, 1), 0.045, 0.016), (-0.08, 0.56 - 0.11 * i, 0.09), mat=M("teal", "#b8fff2", glow=2), bevel=0) for i in range(5)]
    for i in range(11): a = rnd.uniform(0, 6.28); o.append(pipe([(0.18 + q * math.cos(a + 0.35 * math.sin(q * 7 + i)), -0.16 + q * math.sin(a + 0.35 * math.sin(q * 7 + i)), 0.104) for q in (0, 0.2, 0.42, rnd.uniform(0.45, 0.72))], 0.006, M("chrome", "#dfeaea"), smooth=False))
    o += [box((1.16, 0.20, 0.13), (0, -0.62, -0.015), (0, 0, 4), mat=M("steel", "#9b9c96", metal=0.3), bevel=0.01), box((0.2, 0.24, 0.13), (0.55, 0.72, -0.02), mat=M("rubber"), bevel=0.05), box((0.2, 0.24, 0.13), (-0.55, 0.72, -0.02), mat=M("rubber"), bevel=0.05)]; return stand(dirty(one(o), 3, grime=0.25), -26, 46)


@armed("flare_pistol", dict(grime=0.3, wear=0.4), tone=0.38, lean=22)
def _(): o = M("orange", "#c24a1c"); return [rod((-0.35, 0, 0.16), (0.85, 0, 0.16), 0.17, o), rod((0.72, 0, 0.16), (0.90, 0, 0.16), 0.205, M("dark")), rod((0.86, 0, 0.16), (0.905, 0, 0.16), 0.13, M("ink", "#080808")), box((0.55, 0.20, 0.22), (-0.30, 0, -0.06), mat=M("dark"), bevel=0.03), side([(-0.58, 0.02), (-0.20, 0.02), (-0.34, -0.72), (-0.72, -0.66)], 0.19, M("black"), bevel=0.05), pipe([(-0.60, 0, 0.12), (-0.74, 0, 0.26), (-0.68, 0, 0.34)], 0.045, M("steel"))] + trigger(-0.06, M("steel")) + [rod((-0.38, 0, 0.16), (-0.30, 0, 0.16), 0.18, M("steel")), box((0.36, 0.012, 0.10), (0.25, -0.17, 0.11), mat=M("cream"), bevel=0)] + [rod((-0.40 + 0.05 * i, -0.10, -0.20 - 0.10 * i * 0), (-0.52 + 0.05 * i, -0.10, -0.58), 0.008, M("ink"), seg=6) for i in range(4)]


def terminal(body, glow, lines, extra=()):
    rnd = random.Random(lines); o = [box((1.35, 0.95, 0.16), mat=body, bevel=0.04)] + [box((0.085, 0.10, 0.03), (-0.54 + 0.108 * i, -0.30 + 0.13 * j, 0.155), mat=M("dark" if (i + j) % 5 else "grey"), bevel=0.01) for i in range(11) for j in range(4)]
    s = [box((1.35, 0.12, 0.92), mat=body, bevel=0.04), box((1.10, 0.02, 0.68), (0, -0.062, 0.12), mat=M("ink", "#0b1312", rough=0.08), bevel=0)] + [box((0.92 * rnd.uniform(0.25, 1), 0.01, 0.035), (0, -0.075, 0.70 - 0.085 * i), mat=glow, bevel=0) for i in range(7)]; o.append(kit._done(one_(s), (0, 0.46, 0.15), (-16, 0, 0), None, None))
    return o + [box((0.16, 0.2, 0.24), (x, y, -0.02), mat=M("rubber"), bevel=0.05) for x in (-0.64, 0.64) for y in (-0.42, 0.42)] + list(extra)


thing("weapons/field_terminal", tone=0.36)(lambda: stand(dirty(one(terminal(M("olive", "#59614a"), M("teal", "#7dffb0", glow=3), 4, [pipe([(-0.66, 0.2, 0.1), (-0.95, 0.1, 0.2), (-0.92, -0.4, 0.05), (-0.6, -0.7, 0.03)], 0.04, M("rubber")), rod((0.60, 0.46, 0.6), (0.72, 0.5, 1.45), 0.02, M("ink"))])), 3, grime=0.3, wear=0.35), -30, 10))
thing("weapons/last_dispatch", tone=0.36)(lambda: stand(dirty(one(terminal(M("orange", "#9a4c1a"), M("amber", glow=3.5), 9, [box((0.5, 0.12, 0.28), (0.2, 0.52, 1.0), mat=M("dark"), bevel=0.03), cyl(0.12, 0.08, (0.2, 0.42, 1.14), (90, 0, 0), mat=M("amber", glow=5)), kit._done(grid(lambda u, v: ((u - 0.5) * 0.34, -0.55 * v, 0.16 + 0.12 * math.sin(v * 3)), 6, 16, 0.006, M("paper")), (0.42, -0.44, 0.0))])), 3, grime=0.3, wear=0.4), -30, 10))
@thing("weapons/switchboard", tone=0.36)
def _():
    o = [box((1.45, 0.45, 1.15), mat=M("wood", "#6a4a2c"), bevel=0.03), box((1.30, 0.03, 0.62), (0, -0.23, 0.46), mat=M("black"), bevel=0.01), box((1.35, 0.42, 0.12), (0, -0.40, 0.18), (14, 0, 0), mat=M("wood", "#5a3e24"), bevel=0.02)] + [cyl(0.035, 0.03, (-0.54 + 0.12 * i, -0.24, 0.56 + 0.15 * j), (90, 0, 0), mat=M("brass"), seg=12) for i in range(10) for j in range(4)] + [box((0.05, 0.02, 0.03), (-0.54 + 0.12 * i, -0.25, 1.14 - 0.03), mat=M("amber" if i in (2, 5, 6) else "ink"), bevel=0) for i in range(10)]
    for i, (a, b, c) in enumerate(((0, 5, "red"), (3, 8, "ink"), (6, 1, "yellow"), (9, 4, "blue"))): xa, xb = -0.54 + 0.12 * a, -0.54 + 0.12 * b; o.append(pipe([(xa, -0.26, 0.71 + 0.15 * (i % 2)), (xa, -0.42, 0.66), ((xa + xb) / 2, -0.52, 0.40 - 0.04 * i), (xb, -0.42, 0.52), (xb, -0.26, 0.56)], 0.022, M(c)))
    return stand(dirty(one(o + [rod((0.74, 0, 0.9), (0.95, 0, 0.9), 0.04, M("dark")), rod((0.95, -0.02, 0.9), (0.95, -0.02, 1.2), 0.03, M("dark"))]), 3, grime=0.3, dust=0.2), -28, 6)


def lance(barrel, tip, tank, tcol, hot=None, x=1.0, r=0.045):
    """A pipe with a grip, and the bottle that feeds it."""
    o = [rod((-0.55, 0, 0.05), (x, 0, 0.05), r, barrel), box((0.42, 0.12, 0.16), (-0.42, 0, -0.03), mat=M("dark"), bevel=0.02), side([(-0.52, 0.0), (-0.34, 0.0), (-0.44, -0.42), (-0.62, -0.38)], 0.10, M("rubber"), bevel=0.03)] + trigger(-0.24, M("steel")) + tip
    if tank: o += [rod((-1.22, 0, -0.18), (-0.42, 0, -0.18), tank, tcol), ball(tank, (-1.22, 0, -0.18), mat=tcol), ball(tank, (-0.42, 0, -0.18), mat=tcol), torus(tank * 1.02, 0.02, M("dark"), (-1.0, 0, -0.18), (0, 90, 0)), torus(tank * 1.02, 0.02, M("dark"), (-0.62, 0, -0.18), (0, 90, 0)), pipe([(-1.3, 0, -0.10), (-1.42, -0.05, 0.12), (-1.1, -0.08, 0.22), (-0.6, -0.04, 0.08)], 0.03, M("rubber"))]
    return o


HOT_TIP = lambda x, z=0.05, c="#ff8a2a": [ball(0.05, (x, 0, z), (2.6, 1, 1), M("hot", c, glow=5))]
armed("weed_burner", tone=0.38, lean=40)(lambda: lance(M("brass"), [rod((0.95, 0, 0.05), (1.32, 0, 0.05), 0.11, M("steel"), 0.14), rod((1.315, 0, 0.05), (1.325, 0, 0.05), 0.12, M("ink", "#0a0a0a"))] + HOT_TIP(1.38) + [torus(0.06, 0.018, M("red"), (-0.05, 0, 0.16), (90, 0, 0)), rod((-0.05, 0, 0.05), (-0.05, 0, 0.14), 0.02, M("brass"))], 0.17, M("blue", "#2f5f86")))
armed("tar_lance", dict(soot=0.4, grime=0.4), tone=0.34, lean=40)(lambda: lance(M("iron"), [rod((0.9, 0, 0.05), (1.2, 0, 0.05), 0.09, M("iron")), rod((1.15, 0, 0.05), (1.35, 0, 0.05), 0.15, M("iron"), 0.06), lump(0.13, 3, 0.4, M("ink", "#141210", rough=0.12), (1.34, 0, -0.02), sub=3), pipe([(1.34, 0, -0.06), (1.36, 0, -0.2), (1.35, 0, -0.32)], 0.035, M("ink", "#141210", rough=0.12)), rod((0.55, 0, -0.14), (0.95, 0, -0.14), 0.06, M("yellow", "#b5851f"))] + HOT_TIP(1.05, -0.14), 0.24, M("ink", "#38332e", rough=0.3)))
armed("cutting_lance", tone=0.40, lean=40)(lambda: lance(M("steel"), [rod((-0.5, 0, 0.16), (0.98, 0, 0.09), 0.025, M("red")), rod((-0.5, 0, -0.04), (0.98, 0, 0.01), 0.025, M("blue")), rod((0.95, 0, 0.05), (1.16, 0, 0.05), 0.08, M("brass")), rod((1.12, 0, 0.05), (1.24, 0, -0.08), 0.06, M("copper"), 0.035), rod((1.25, 0, -0.09), (1.55, 0, -0.42), 0.035, M("teal", "#8fd8ff", glow=7), 0.004), side([(0.1, 0.10), (0.7, 0.10), (0.7, 0.42), (0.55, 0.42)], 0.03, M("steel"))], 0.16, M("olive", "#4d5745")))
@thing("weapons/acid_sprayer", tone=0.38)
def _():
    y = M("cream", "#b9b59a", rough=0.45); o = [box((0.85, 0.5, 1.25), mat=y, bevel=0.14), cyl(0.16, 0.10, (-0.1, 0, 1.24), mat=M("red")), box((0.60, 0.01, 0.42), (0, -0.252, 0.45), mat=M("olive", "#5d7a36"), bevel=0), words("APPLES", 0.17, (0, -0.262, 0.66), mat=M("cream")), box((0.9, 0.56, 0.10), (0, 0, -0.02), mat=M("dark"), bevel=0.02), rod((0.36, 0, 1.2), (0.36, 0, 1.45), 0.025, M("steel")), rod((0.36, -0.16, 1.45), (0.36, 0.16, 1.45), 0.035, M("black"))]
    return stand(dirty(one(o + [pipe([(0.42, 0, 0.1), (0.75, -0.1, 0.1), (0.85, -0.4, 0.4), (0.62, -0.5, 0.62)], 0.035, M("rubber")), rod((0.66, -0.5, 0.40), (0.60, -0.5, 0.80), 0.06, M("black")), rod((0.60, -0.5, 0.8), (0.42, -0.5, 1.75), 0.028, M("brass")), rod((0.42, -0.5, 1.75), (0.32, -0.55, 1.84), 0.05, M("olive", "#b8c43a", glow=0.6), 0.08)]), 3, grime=0.35, moss=0.25), -30, 4)
@armed("pump_six", dict(rust=0.25, moss=0.2, wear=0.4), tone=0.38, lean=38)
def _():
    g = M("olive", "#476a5c"); b = M("brass"); o = [rod((-0.75, 0, 0), (0.95, 0, 0), 0.13, g), *[rod((x, 0, 0), (x + 0.07, 0, 0), 0.20, b) for x in (-0.55, 0.05, 0.55)], rod((0.90, 0, 0), (1.35, 0, 0), 0.14, b, 0.25), rod((1.34, 0, 0), (1.352, 0, 0), 0.22, M("ink", "#0a0a0a")), ball(0.12, (1.38, 0, 0), (1.8, 1, 1), M("hot", "#ff8a2a", glow=5)), rod((-0.75, 0, 0.0), (-0.75, 0, 0.001), 0.13, g), kit._done(cyl(0.40, 0.30, mat=g, seg=40), (-0.85, 0.15, 0), (90, 0, 0)), kit._done(cyl(0.16, 0.34, mat=b), (-0.85, 0.17, 0), (90, 0, 0))]
    o += [torus(0.17, 0.028, M("red"), (-0.20, 0, 0.36), (0, 0, 0)), rod((-0.20, 0, 0.1), (-0.20, 0, 0.36), 0.028, b), side([(-0.42, -0.10), (-0.22, -0.10), (-0.32, -0.5), (-0.52, -0.46)], 0.10, M("rubber")), words("6", 0.42, (-0.85, -0.205, 0.0), mat=M("cream"))] + [kit._done(cyl(0.032, 0.05, mat=b, seg=6), (-0.85 + 0.33 * math.cos(a), -0.14, 0.33 * math.sin(a)), (90, 0, 0)) for a in [i * 6.2832 / 8 for i in range(8)]]; return o


ob("weapons/vet_injector", "ed3ed6", L(lean=30, roll=0), dict(grime=0.15), tone=0.60)
@armed("dart_gun", tone=0.36, lean=36)
def _(): return [stock(M("olive", "#59614a"), -0.35, 0.72, 0.18), beam([(-0.45, 0.08, 0.12, 0.0), (0.22, 0.09, 0.13, 0.0)], M("dark"), 0.35), rod((0.2, 0, 0.04), (1.15, 0, 0.04), 0.065, M("steel")), rod((-0.3, 0, -0.17), (0.40, 0, -0.17), 0.085, M("cream", "#c9ccc6")), rod((1.12, 0, 0.04), (1.36, 0, 0.04), 0.035, M("glass", "#bfe8a0", alpha=0.9)), rod((1.36, 0, 0.04), (1.52, 0, 0.04), 0.010, M("chrome")), kit._done(cyl(0.10, 0.06, mat=M("orange"), r2=0.05), (1.10, 0, 0.04), (0, 90, 0))] + trigger(-0.28, M("steel")) + [rod((-0.05 + 0.13 * i, -0.10, 0.02), (0.02 + 0.13 * i, -0.10, 0.16), 0.03, M(c)) for i, c in enumerate(("red", "teal", "yellow"))] + [torus(0.09, 0.015, M("dark"), (0.6, 0, 0.04), (0, 90, 0))]


armed("cold_syringe", dict(frost=0.35), tone=0.46, lean=45)(lambda: syringe(M("teal", "#8fd8ee", glow=0.6, rough=0.1), r=0.17, L_=1.1, needle=0.65, metal="steel") + [torus(0.175, 0.022, M("blue", "#2f5f86"), (x, 0, 0), (0, 90, 0)) for x in (-0.5, 0.5)] + [torus(0.13, 0.03, M("steel"), (-0.62, 0, s * 0.42), (90, 0, 0)) for s in (-1, 1)])
def _needle():
    o = [rod((-1.05, 0, 0), (-0.15, 0, 0), 0.12, M("dark")), rod((-0.72, 0, 0), (-0.30, 0, 0), 0.128, M("glass", "#c9f7ef", alpha=0.5)), rod((-0.70, 0, 0), (-0.40, 0, 0), 0.10, M("teal", glow=1.6)), rod((-0.18, 0, 0), (0.0, 0, 0), 0.15, M("brass"), 0.09)] + wrap(-1.05, -0.78, 0.125, M("leather")); c = one_(crystals(6, 12, GLASSY(), h=(0.45, 1.45), spread=0.20)); c.data.transform(Matrix.Rotation(math.radians(90), 4, "Y")); return o + [c]
armed("glass_needle", dict(), tone=0.42)(_needle)
@armed("orchard_thorn", dict(), tone=0.36)
def _():
    k = M("ink", "#332a25", rough=0.7); spine = [(-1.15, 0, -0.10), (-0.6, 0, 0.08), (0.0, 0, -0.02), (0.6, 0, 0.10), (1.3, 0, 0.0)]; c = kit.pipe(spine, 1.0, k, seg=14); b = c.data.splines[0].bezier_points
    for p, r in zip(b, (0.13, 0.12, 0.11, 0.075, 0.004)): p.radius = r
    v = pipe([(x, -0.10 * math.cos(i), z + 0.10 * math.sin(i)) for i, (x, z) in enumerate(((-1.05, -0.08), (-0.75, 0.05), (-0.45, 0.07), (-0.15, 0.0), (0.15, 0.0), (0.42, 0.07), (0.7, 0.09)))], 0.022, M("teal", glow=2.0)); o = [c, v]; rnd = random.Random(4)
    for x, z, s in ((-0.35, 0.05, 1), (0.05, 0.0, -1), (0.35, 0.05, 1), (0.62, 0.10, -1)): o.append(rod((x, 0, z), (x + 0.22, rnd.uniform(-0.1, 0.0), z + s * 0.34), 0.05, k, 0.004))
    for x, z, k in ((-0.42, 0.10, 3), (0.12, 0.02, 7), (0.52, 0.10, 11)): g = one_(crystals(4, k, GLASSY(), h=(0.16, 0.42), spread=0.9)); g.data.transform(Matrix.Translation((x, -0.04, z))); o.append(g)
    return o + wrap(-1.12, -0.72, 0.13, M("cloth", "#8d8a7c"))


# ---------------------------------------------------------------- works

@thing("works/water_still", tone=0.40)
def _():
    c = M("copper", rough=0.35); o = [lathe([(0.001, 0), (0.46, 0), (0.52, 0.1), (0.52, 0.62), (0.40, 0.82), (0.16, 0.95), (0.14, 1.10), (0.001, 1.10)], (-0.45, 0, 0.18), mat=c, seg=48), pipe([(-0.45, 0, 1.2), (-0.40, 0, 1.55), (0.0, 0, 1.55), (0.42, 0, 1.2), (0.55, 0, 0.98)], 0.07, c, seg=14), cyl(0.36, 0.85, (0.58, 0, 0.1), mat=M("steel", "#8d918e", rough=0.42)), torus(0.365, 0.02, M("steel"), (0.58, 0, 0.3)), torus(0.365, 0.02, M("steel"), (0.58, 0, 0.75)), rod((0.58, -0.34, 0.22), (0.58, -0.55, 0.18), 0.04, M("brass")), *bottle(0.13, 0.34, 0.05, M("glass"), M("teal", "#7fb8c4", glow=0.1), 0.6, at=(0.58, -0.62, -0.16))]
    o += [rod((-0.45 + 0.42 * math.cos(a), 0.42 * math.sin(a), -0.18), (-0.45 + 0.40 * math.cos(a), 0.40 * math.sin(a), 0.22), 0.035, M("iron")) for a in (0.6, 2.4, 3.9, 5.4)] + [cyl(0.24, 0.10, (-0.45, 0, -0.18), mat=M("dark")), *[rod((-0.45 + 0.14 * math.cos(a), 0.14 * math.sin(a), -0.08), (-0.45 + 0.15 * math.cos(a), 0.15 * math.sin(a), 0.12), 0.05, M("teal", "#6fb8ff", glow=4), 0.004) for a in [i * 1.05 for i in range(6)]], box((1.9, 0.9, 0.05), (0.05, -0.05, -0.23), mat=M("wood", "#5f4629"), bevel=0.01)]
    return stand(dirty(one(o), 3, grime=0.3, moss=0.15), -18, 4)


@thing("works/cold_box", tone=0.42)
def _():
    b = M("cream", "#b9c4c6", rough=0.4); o = [box((1.4, 0.92, 0.85), mat=b, bevel=0.07), box((1.46, 0.98, 0.22), (0, 0, 0.84), mat=M("blue", "#3f6e80"), bevel=0.06), box((0.16, 0.05, 0.28), (0.4, -0.48, 0.70), mat=M("steel"), bevel=0.01), box((0.16, 0.05, 0.28), (-0.4, -0.48, 0.70), mat=M("steel"), bevel=0.01), pipe([(-0.66, -0.1, 1.0), (-0.64, 0, 1.32), (0.64, 0, 1.32), (0.66, -0.1, 1.0)], 0.045, M("dark")), box((0.44, 0.015, 0.16), (0, -0.465, 0.42), mat=M("ink", "#0b1312"), bevel=0), words("4.0", 0.14, (0, -0.48, 0.50), mat=M("teal", glow=3)), box((1.41, 0.93, 0.07), (0, 0, 0.13), mat=M("orange"), bevel=0.0)]
    return stand(dirty(one(o), 3, grime=0.35, frost=0.3), -32, 4)


def one_(objs):
    """One mesh at its own size."""
    return kit.join([o for x in (objs if isinstance(objs, (list, tuple)) else [objs]) for o in kit.family(x)])


# ---------------------------------------------------------------- clothes: a torso without a body, front towards -y

TORSO = ((1.00, 0.17, 0.15), (0.94, 0.25, 0.18), (0.86, 0.45, 0.21), (0.72, 0.54, 0.26), (0.40, 0.52, 0.31), (0.0, 0.45, 0.27), (-0.3, 0.50, 0.30), (-1.2, 0.66, 0.42))


def torso(hem=-0.6, folds=0.025, seed=0, wide=1.0, shape=TORSO):
    """A function (angle from the front, height, distance out) -> point on the cloth."""
    z, a, b = np.array(shape)[::-1].T
    def at(t, h, out=0.0):
        t = math.radians(t - 90); c, s = math.cos(t), math.sin(t); low = max(0, 0.35 - h); f = folds * (noise3(c * 3.2 + seed, s * 3.2, h * 2.4) * 1.2 + noise3(c * 7 + seed, s * 7, h * 5) * 0.5 + low * 1.5 * math.sin(9 * t + 3 * noise3(c, s, h + seed)))
        x, y = (np.interp(h, z, a) * wide + f + out), (np.interp(h, z, b) * wide + f + out); return (x * math.copysign(abs(c) ** 0.85, c), y * math.copysign(abs(s) ** 0.85, s), h)
    at.hem = hem; return at


def shell(at, mat, top=1.0, lining=None, thick=0.03, gap=0):
    o = [grid(lambda u, v: at(gap + (360 - 2 * gap) * u, top + (at.hem - top) * v), 72, 44, thick, mat, 60)]
    return o + [kit._done(cyl(0.17, 0.01, mat=lining or M("ink", "#0d0c0b"), seg=24), (0, 0, top - 0.09)), kit._done(cyl(0.40, 0.01, mat=lining or M("ink", "#0d0c0b"), seg=24), (0, 0, at.hem + 0.06))]


def patch(at, t0, t1, z0, z1, mat, out=0.03, thick=0.03, bulge=0.0, n=14): return grid(lambda u, v: at(t0 + (t1 - t0) * u, z0 + (z1 - z0) * v, out + bulge * math.sin(math.pi * u) * math.sin(math.pi * v)), n, n, thick, mat, 50)
def band(at, z, w, mat, out=0.03, t0=0, t1=360, thick=0.03): return grid(lambda u, v: at(t0 + (t1 - t0) * u, z + w * (v - 0.5), out), 60, 3, thick, mat, 50)
def stud(at, t, z, r, mat, out=0.04): return ball(r, at(t, z, out), (1, 1, 1), mat)


def sleeve(side, mat, path=((0.42, 0, 0.74), (0.72, -0.02, 0.30), (0.80, -0.16, -0.22)), r=(0.20, 0.155, 0.125), seed=0, creases=0.018, cuff=None):
    p = [Vector((x * side, y, z)) for x, y, z in path]
    def axis(t): a, b, c = p; return (a.lerp(b, t * 2) if t < 0.5 else b.lerp(c, t * 2 - 1)).lerp(a * (1 - t) ** 2 + b * 2 * t * (1 - t) + c * t * t, 0.5)
    def fn(u, v):
        d = (axis(min(1, v + 0.02)) - axis(max(0, v - 0.02))).normalized(); n = d.cross(Vector((0, 1, 0))).normalized(); m = d.cross(n); w = u * 6.2832; k = np.interp(v, (0, 0.5, 1), r) + creases * (math.sin(26 * v + 2.5 * math.sin(w) + seed) * (0.5 + math.exp(-((v - 0.5) * 5) ** 2)) + 1.6 * noise3(math.cos(w) * 2 + seed, math.sin(w) * 2, v * 6)); return axis(v) + n * k * math.cos(w) + m * k * math.sin(w)
    o = [grid(fn, 28, 40, 0.02, mat, 60)]; e = p[2]; d = (axis(1) - axis(0.96)).normalized()
    return o + [rod(e - d * 0.05, e - d * 0.03, r[2] * 0.98, M("ink", "#0d0c0b"))] + ([rod(e - d * 0.12, e + d * 0.02, r[2] * 1.14, cuff)] if cuff else [])


def collar(at, mat, h=0.16, flare=0.10, z=0.96, gap=16): return grid(lambda u, v: at(gap + (360 - 2 * gap) * u, z, 0.02 + flare * v)[:2] + (z + h * v * (1 - 0.35 * abs(math.cos(math.pi * u)) ** 6),), 48, 8, 0.03, mat, 60)
def front(at, mat, buttons=None, t=0, z1=0.92, w=5, n=5): return [grid(lambda u, v: at(t - w + 2 * w * u, z1 + (at.hem - z1) * v, 0.028), 4, 40, 0.02, mat, 50)] + ([stud(at, t, z1 - 0.1 - (z1 - 0.15 - at.hem) * i / n, 0.026, buttons, 0.045) for i in range(n)] if buttons else [])
def words_on(at, text, size, t, z, mat, out=0.06, spin=0): p = at(t, z, out); return words(text, size, p, (90, spin, t), mat)


COAT = ((1.00, 0.16, 0.14), (0.95, 0.22, 0.17), (0.88, 0.35, 0.20), (0.76, 0.43, 0.23), (0.40, 0.43, 0.25), (0.0, 0.40, 0.235), (-0.3, 0.42, 0.25), (-1.7, 0.56, 0.36))
def ridge(x, y, z): return 0.36 - abs(noise3(x, y, z)) * 1.7


def coat(hem, folds=1.0, seed=0, wide=1.0):
    """As `torso`, for heavy cloth that hangs from the shoulders: crisp creases, deep folds towards the hem."""
    z, a, b = np.array(COAT)[::-1].T
    def at(t, h, out=0.0):
        t = math.radians(t - 90); c, s = math.cos(t), math.sin(t); low = min(1, max(0, (0.45 - h) / 1.5)); f = folds * (0.034 * ridge(c * 1.5 + seed, s * 1.5, h * 0.9) + 0.020 * ridge(c * 3.6 + seed, s * 3.6, h * 2.4 + c) + 0.009 * ridge(c * 8, s * 8 + seed, h * 6) + low * 0.11 * (abs(math.sin(t * 3.5 + 2.4 * noise3(c * 1.3 + seed, s * 1.3, h * 0.5))) - 0.62))
        x, y = np.interp(h, z, a) * wide + f + out, np.interp(h, z, b) * wide + f + out; return (x * math.copysign(abs(c) ** 0.85, c), y * math.copysign(abs(s) ** 0.85, s), h)
    at.hem = hem; return at


def hang(at, mat, seed=0, nicks=(), lining=None):
    """The coat itself, with a worn hem. `nicks`: (angle, width, depth) of tears that start at the hem."""
    low = lambda t: at.hem + 0.035 * noise3(t * 0.03, seed, 1) + 0.018 * noise3(t * 0.21, seed, 5) + sum(d * max(0, 1 - abs((t + 180) % 360 - 180 - a) / w) for a, w, d in nicks); dark = lining or M("ink", "#0d0c0b")
    return [grid(lambda u, v: at(360 * u, 1.0 + (low(360 * u) - 1.0) * v), 220, 130, 0.02, mat, 60), kit._done(cyl(0.16, 0.01, mat=dark, seg=24), (0, 0, 0.91)), kit._done(cyl(0.36, 0.01, mat=dark, seg=24), (0, 0, at.hem + 0.16))]


def arm(side, mat, cuff=None, seed=0, r=(0.17, 0.135, 0.112), path=((0.33, 0, 0.80), (0.53, -0.02, 0.12), (0.57, -0.13, -0.60)), k=1.0):
    """A sleeve that hangs, creased at the elbow."""
    p = [Vector((x * side, y, z)) for x, y, z in path]; axis = lambda t: p[0] * (1 - t) ** 2 + (p[1] * 2 - (p[0] + p[2]) / 2) * 2 * t * (1 - t) + p[2] * t * t
    def fn(u, v):
        d = (axis(min(1, v + 0.02)) - axis(max(0, v - 0.02))).normalized(); n = d.cross(Vector((0, 1, 0))).normalized(); m = d.cross(n); w = u * 6.2832; x, y = math.cos(w), math.sin(w); bend = 0.45 + math.exp(-((v - 0.52) * 4) ** 2) + 0.6 * max(0, v - 0.8) * 5 * 0.5
        q = np.interp(v, (0, 0.5, 1), r) + k * (0.045 * bend * ridge(x * 1.1 + seed, y * 1.1, v * 6.5 + 0.7 * x) + 0.016 * ridge(x * 3 + seed, y * 3, v * 13)); return axis(v) + n * q * x + m * q * y
    e, d = p[2], (axis(1) - axis(0.96)).normalized(); return [grid(fn, 56, 90, 0.02, mat, 60), rod(e - d * 0.05, e - d * 0.03, r[2] * 0.96, M("ink", "#0d0c0b"))] + ([grid(lambda u, v: Vector(fn(u, 0.86 + 0.145 * v)) + (Vector(fn(u, 0.86 + 0.145 * v)) - axis(0.86 + 0.145 * v)).normalized() * 0.014, 56, 8, 0.02, cuff, 60)] if cuff else [])


def seam(at, pts, mat=None): return pipe([at(t, h, 0.020) for (a, b), (c, d) in zip(pts, pts[1:]) for i in range(24) for t, h in [(a + (c - a) * i / 23, b + (d - b) * i / 23)]], 0.010, mat or M("ink", "#17130f"))
def seams(at, yoke=0.60): return [seam(at, [(s * 90, 0.72), (s * 90, at.hem + 0.05)]) for s in (-1, 1)] + [seam(at, [(s * 12, yoke), (s * 78, yoke - 0.03)]) for s in (-1, 1)] + [seam(at, [(-175, at.hem + 0.11), (175, at.hem + 0.11)])]
def tear(at, t, h, w, tall, mat, seed=0):
    """A hole with a frayed rim."""
    cut = lambda k, out: lambda u, v: at(t + (u - 0.5) * w * k * math.sin(math.pi * min(1, max(0, v))) ** 0.6 * (1 + 1.1 * noise3(v * 9, seed, 1 if u < 0.5 else 4)) + 4 * noise3(v * 3, seed, 8), h + (v - 0.5) * tall * (1 + 0.1 * k), out); return [grid(cut(1.6, 0.012), 6, 28, 0.006, mat, 60), grid(cut(0.9, 0.022), 6, 28, 0.004, M("ink", "#0b0a09"), 60)]
def tape(at, t, h, long, w, tilt, k=2.3): c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); return grid(lambda u, v: at(t + ((u - 0.5) * long * c - (v - 0.5) * w * s) * 57.3 * k, h + (u - 0.5) * long * s + (v - 0.5) * w * c, 0.030 + 0.004 * noise3(u * 9, v * 3, t)), 24, 5, 0.008, M("steel", "#83857f", metal=0.25, rough=0.5), 60)


def worn(name, dirt=dict(grime=0.35), yaw=-20, pitch=6, tone=0.36, **how):
    def keep(fn): THINGS["wear/" + name] = lambda: (stand(dirty(one(fn()), len(name), **dirt), yaw, pitch), dict(tone=tone, **how)); return fn
    return keep


@worn("work_coat", dict(grime=0.6, dust=0.3), yaw=-24)
def _():
    c, d, a = M("cloth", "#6f5730"), M("cloth", "#4a3a26"), coat(-1.12, 1.0, 1, 1.08); low = M("cloth", "#8d7750"); o = hang(a, c, 1, ((38, 9, 0.26), (-70, 6, 0.14))) + arm(-1, c, d, 1) + arm(1, c, d, 4) + [collar(a, d, 0.11, 0.10)] + front(a, d, M("brass"), n=5) + seams(a)
    return o + [patch(a, 20, 62, 0.22, 0.50, d, 0.030), patch(a, 14, 66, -0.72, -0.30, d, 0.030), patch(a, -66, -14, -0.72, -0.30, d, 0.030), patch(a, 24, 58, 0.40, 0.50, M("cream", "#b5a98c"), 0.050, 0.01), words_on(a, "RUTH", 0.115, 41, 0.45, M("red", "#7c2a20"), 0.068), patch(a, -58, -24, -0.12, 0.14, M("cloth", "#4c5a62"), 0.026)] + tear(a, -40, 0.42, 13, 0.24, low, 3) + tear(a, 34, -0.86, 11, 0.20, low, 7) + [tape(a, -38, 0.46, 0.30, 0.075, 24), tape(a, 52, -0.02, 0.24, 0.075, -34)]


@worn("tire_vest", dict(dust=0.35, grime=0.3), tone=0.32)
def _():
    k = M("rubber", "#2d2e2e"); a = torso(-0.42, 0.01, 2, 1.06); o = shell(a, k)
    for i in range(6):
        z = 0.62 - 0.19 * i
        for j in range(24): t = -165 + 330 * j / 23; o.append(patch(a, t - 5.2, t + 5.2, z - 0.075 + 0.02 * (j % 2), z + 0.055 + 0.02 * (j % 2), M("rubber", "#383a3a"), 0.055, 0.05, n=2))
    for s in (-1, 1): o += [torus(0.24, 0.10, k, (0.46 * s, 0, 0.70), (0, 80 * s, 0), seg=32)] + [box((0.05, 0.13, 0.07), (0.46 * s + 0.09 * s, 0.32 * math.cos(w), 0.70 + 0.32 * math.sin(w) - 0.03), (math.degrees(w) - 90, 0, 0), mat=M("rubber", "#383a3a"), bevel=0.01) for w in [math.radians(18 * q) for q in range(20)]]
    return o + [band(a, 0.17, 0.07, M("leather"), 0.10), box((0.15, 0.05, 0.12), (0.0, a(0, 0.17, 0.12)[1], 0.11), mat=M("steel"), bevel=0.02), words_on(a, "205/55", 0.10, 28, -0.36, M("cream"), 0.06)]


@worn("tarp_coat", dict(grime=0.5, dust=0.35), yaw=-24, tone=0.38)
def _():
    b, d = M("cloth", "#466a83", rough=0.5), M("cloth", "#33536a", rough=0.5); a = coat(-1.28, 1.25, 3, 1.10); pale = M("cloth", "#8fa3aa"); o = hang(a, b, 3, ((-30, 10, 0.34), (60, 7, 0.18))) + arm(-1, b, None, 2, (0.185, 0.155, 0.135), k=1.2) + arm(1, b, None, 5, (0.185, 0.155, 0.135), k=1.2)
    hood = lambda u, v: (0.27 * math.sin(6.2832 * u) * (0.85 + 0.35 * math.sin(math.pi * v)), 0.05 - 0.25 * math.cos(6.2832 * u) * (0.9 + 0.25 * math.sin(math.pi * v)) + 0.13 * v, 0.93 + 0.30 * v * (0.30 + 0.70 * abs(math.sin(math.pi * u))) + 0.045 * ridge(u * 9, v * 4, 1)); o += [grid(hood, 90, 26, 0.02, d, 60)] + front(a, d, None) + seams(a)
    rope = M("cream", "#8f8262"); return o + [band(a, 0.0, 0.035, rope, 0.045), band(a, -0.05, 0.035, rope, 0.05), pipe([(0.03, a(0, 0, 0.08)[1], -0.02), (0.08, a(0, 0, 0.12)[1], -0.24), (0.05, a(0, 0, 0.11)[1], -0.50)], 0.020, rope)] + [torus(0.028, 0.011, M("brass"), a(t, -1.14, 0.02), (90, 0, t), seg=16) for t in range(-80, 81, 32)] + [patch(a, 24, 62, -0.80, -0.42, M("cloth", "#7b7c74"), 0.026)] + tear(a, 40, 0.34, 12, 0.26, pale, 2) + [tape(a, 42, 0.36, 0.34, 0.085, -18), tape(a, -44, -0.62, 0.42, 0.085, 62), tape(a, -38, 0.52, 0.22, 0.085, 10)]


@worn("plate_jacket", dict(grime=0.45, rust=0.18, wear=0.4), yaw=-24, tone=0.38)
def _():
    c, d = M("leather", "#4d3b2c"), M("leather", "#372a20"); a = coat(-0.80, 0.7, 6, 1.18); o = hang(a, c, 6) + arm(-1, c, d, 1, (0.18, 0.145, 0.12)) + arm(1, c, d, 4, (0.18, 0.145, 0.12)) + [collar(a, d, 0.12, 0.09)] + seams(a, 0.70); y = a(0, 0.36, 0.09)[1]
    octo = [(0.29 * math.cos(math.radians(22.5 + 45 * i)), 0.29 * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]; o += [kit._done(one_([prism(octo, 0.03, mat=M("cream"), bevel=0.004), prism([(x * 0.92, y_ * 0.92) for x, y_ in octo], 0.012, (0, 0, 0.028), mat=M("red", "#8f241b"), bevel=0), words("STOP", 0.22, (0, 0, 0.045), (0, 0, 0), M("cream", "#d2ccba"))]), (0.11, y, 0.36), (84, 0, 12), None, None)]
    o += [patch(a, -76, -34, 0.16, 0.56, M("yellow", "#9c7726"), 0.05, 0.03), words_on(a, "40", 0.21, -55, 0.36, M("ink"), 0.09), patch(a, -66, -4, -0.58, -0.06, M("blue", "#2f5470"), 0.05, 0.03), words_on(a, "EXIT", 0.16, -33, -0.30, M("cream"), 0.09), patch(a, 6, 66, -0.58, -0.14, M("olive", "#3a5a44"), 0.05, 0.03), words_on(a, "KM 9", 0.15, 36, -0.35, M("cream"), 0.09)]
    return o + [stud(a, t, z, 0.022, M("steel"), 0.08) for t, z in ((-72, 0.52), (-38, 0.52), (-72, 0.20), (-62, -0.10), (-8, -0.10), (-62, -0.54), (-8, -0.54), (10, -0.18), (62, -0.18), (10, -0.54), (62, -0.54))] + tear(a, 58, 0.30, 11, 0.24, M("leather", "#6d5844"), 5) + [tape(a, 56, 0.06, 0.30, 0.08, 14)]


@worn("diver_suit", dict(grime=0.5, moss=0.2), yaw=-24, tone=0.36)
def _():
    c, d, b = M("cloth", "#83602f", rough=0.6), M("rubber", "#332b23"), M("brass"); a = coat(-0.52, 0.9, 8, 1.06); o = hang(a, c, 8)
    for s in (-1, 1): o += arm(s, c, d, 2 + s, (0.19, 0.155, 0.125), k=0.9) + arm(s, c, d, 7 + s, (0.255, 0.20, 0.165), ((0.21, 0, -0.40), (0.25, -0.03, -1.02), (0.26, 0.02, -1.62)), 1.0)
    o += [lathe([(0.41, 0.76), (0.39, 0.86), (0.29, 0.98), (0.26, 1.02), (0.26, 1.12), (0.30, 1.12), (0.30, 1.03), (0.33, 1.0), (0.43, 0.88), (0.45, 0.76), (0.41, 0.76)], mat=b, seg=48)] + [cyl(0.028, 0.05, (0.375 * math.cos(w), 0.375 * math.sin(w), 0.90), mat=b, seg=6) for w in [i * 6.2832 / 12 for i in range(12)]] + [band(a, 0.0, 0.09, M("leather"), 0.04)] + seams(a, 0.44)
    return o + [patch(a, t - 9, t + 9, -0.08, 0.08, M("iron"), 0.08, 0.06, n=3) for t in (-70, -40, 40, 70)] + [box((0.15, 0.05, 0.13), (0, a(0, 0, 0.07)[1], -0.065), mat=b, bevel=0.02), patch(a, 22, 56, 0.16, 0.40, M("rubber", "#4a4036"), 0.024), tape(a, -44, 0.30, 0.26, 0.07, -30)]


@worn("mirror_cloak", dict(grime=0.1), tone=0.48)
def _():
    shape = ((1.0, 0.18, 0.16), (0.92, 0.30, 0.22), (0.76, 0.56, 0.32), (0.3, 0.66, 0.40), (-1.2, 0.92, 0.60)); a = torso(-1.10, 0.05, 4, 1.0, shape); o = shell(a, M("cloth", "#8d8375"), gap=9) + [collar(a, M("cloth", "#8c5a3a"), 0.20, 0.10, gap=10), ball(0.07, a(0, 0.88, 0.05), (1, 0.6, 1), M("brass"))]
    rnd = random.Random(3); hexa = [(math.cos(math.radians(60 * i)), math.sin(math.radians(60 * i))) for i in range(6)]
    for i in range(13):
        z = 0.80 - 0.145 * i; n = 9 + i
        for j in range(n):
            t = -118 + 236 * (j + 0.5 * (i % 2)) / n
            if abs(t) < 9: continue
            p = a(t, z, 0.035); r = 0.085; o.append(kit._done(prism([(x * r, y * r) for x, y in hexa], 0.012, mat=M("chrome", rnd.choice(("#bfe0f2", "#ffe2ae", "#e6eef2", "#9cc4de")), rough=0.05), bevel=0.003), p, (78 + rnd.uniform(-13, 13), 0, t + rnd.uniform(-13, 13))))
    return o


@worn("salt_harness", dict(salt=0.35, grime=0.2), tone=0.50)
def _():
    w, d, b = M("leather", "#d3ccbc"), M("leather", "#b7ad99"), M("brass"); a = torso(-0.55, 0.012, 5, 1.02); o = shell(a, w) + [collar(a, d, 0.24, 0.08, gap=22)] + [patch(a, 5, 78, 0.10, 0.68, w, 0.045, 0.05, 0.05), patch(a, -78, -5, 0.10, 0.68, w, 0.045, 0.05, 0.05)] + [patch(a, t - 13, t + 13, -0.72 + 0.05 * (abs(t) % 4 > 1), -0.12, d, 0.06, 0.03) for t in (-75, -45, -15, 15, 45, 75)]
    for s in (-1, 1): o += [kit._done(grid(lambda u, v, i=i: ((0.23 - 0.02 * i) * math.sin(math.pi * (u - 0.5)) * 1.0, -(0.30 - 0.02 * i) * math.cos(math.pi * v), 0.17 * math.cos(math.pi * (u - 0.5)) * math.sin(math.pi * v)), 16, 16, 0.03, w, 60), ((0.47 + 0.07 * i) * s, 0, 0.76 - 0.10 * i), (0, 24 * s, 0), None, None) for i in range(3)]
    return o + [band(a, z, 0.075, M("leather", "#6b4a30"), 0.075) for z in (-0.02, 0.22)] + [box((0.13, 0.05, 0.12), (0, a(0, z, 0.10)[1], z - 0.06), mat=b, bevel=0.02) for z in (-0.02, 0.22)] + [stud(a, t, z, 0.022, b, 0.10) for t in (-68, -24, 24, 68) for z in (0.40, 0.60)]


@worn("orchard_coat", dict(grime=0.45), yaw=-24, tone=0.34)
def _():
    k, d = M("leather", "#3f342c", rough=0.75), M("leather", "#2e2621", rough=0.75); a = coat(-1.24, 1.1, 9, 1.10); o = hang(a, k, 9, ((-46, 8, 0.24), (20, 6, 0.14))) + arm(-1, k, d, 1) + arm(1, k, d, 6) + [collar(a, d, 0.20, 0.11)] + front(a, d, M("brass"), t=-6, n=6) + seams(a) + tear(a, -44, -0.70, 12, 0.30, M("leather", "#5a4a3e"), 4) + [tape(a, -46, 0.22, 0.28, 0.08, 20)]; v = M("teal", glow=2.0); rnd = random.Random(8)
    for i in range(6):
        t, z, pts = 25 + 10 * i, 0.78, []
        for _ in range(7): pts.append(a(t, z, 0.03)); z -= rnd.uniform(0.09, 0.20); t += rnd.uniform(-13, 9)
        o.append(pipe(pts, 0.012, v))
    for p, turn_, k_ in (((0.40, -0.06, 0.80), 34, 0.42), ((0.60, -0.10, 0.28), 62, 0.26), ((0.22, -0.26, 0.52), 10, 0.2)): g = one(crystals(7, int(k_ * 50), GLASSY(), h=(0.4, 1.1), spread=0.6)); g.data.transform(Matrix.Translation(p) @ Matrix.Rotation(math.radians(turn_), 4, "Y") @ Matrix.Scale(k_, 4) @ Matrix.Translation((0, 0, 0.6))); o.append(g)
    return o


@worn("settled_claim", dict(grime=0.25, wear=0.4, rust=0.08), tone=0.42)
def _():
    p, d, r = M("steel", "#b3b2a6", metal=0.6, rough=0.4), M("leather", "#3a2c24"), M("red", "#a8241a"); a = torso(-0.55, 0.008, 5, 1.05); o = shell(a, d) + [collar(a, p, 0.22, 0.06, gap=24)]
    for i in range(5):
        for j, t in enumerate(range(-84 + (i % 2) * 14, 90, 28)): z = 0.64 - 0.235 * i; o += [patch(a, t - 13, t + 13, z - 0.13, z + 0.11, p, 0.05 + 0.012 * i, 0.03, 0.012, n=6), words_on(a, "PAID", 0.115, t, z - 0.02, r, 0.105 + 0.012 * i, 8), stud(a, t, z + 0.075, 0.016, M("brass"), 0.075 + 0.012 * i)]
    for s in (-1, 1): o += [kit._done(grid(lambda u, v, i=i: ((0.27 - 0.02 * i) * math.sin(math.pi * (u - 0.5)), -(0.33 - 0.02 * i) * math.cos(math.pi * v), 0.21 * math.cos(math.pi * (u - 0.5)) * math.sin(math.pi * v)), 16, 16, 0.035, p, 60), ((0.50 + 0.07 * i) * s, 0, 0.78 - 0.11 * i), (0, 24 * s, 0), None, None) for i in range(3)]
    return o + [torus(0.10, 0.02, M("amber", glow=3), a(0, 0.66, 0.10), (90, 0, 0)), band(a, 0.05, 0.05, r, 0.11)]


# hats, masks

@worn("wool_hat", dict(dust=0.3, grime=0.6, soot=0.3), yaw=-14, pitch=8, tone=0.34)
def _():
    c, c2 = M("cloth", "#5c3a30"), M("cloth", "#4d5450"); prof = ((0.0, 0.70), (0.30, 0.71), (0.52, 0.66), (0.68, 0.52), (0.76, 0.32), (0.78, 0.02))
    def on(u, v, out=0.0, k=44):
        """The knit: ribs, sunk in the middle, leaning to one side."""
        w = u * 6.2832; x, y = math.cos(w), math.sin(w); z = v * 0.78 if v < 0.88 else 0.686 + (v - 0.88) * 0.78; r = float(np.interp(z, *np.array(prof).T)) if v < 1 else 0.0; soft = min(1, max(0, (v - 0.25) / 0.5)); r += 0.013 * math.sin(w * k) * min(1, r * 2.5) + soft * 0.075 * ridge(x * 1.3, y * 1.3, v * 3.4) + soft * 0.02 * ridge(x * 4, y * 4, v * 8) + out
        return (r * x + 0.10 * soft * v, r * y * 0.92 + 0.05 * soft, z + soft * (0.10 * noise3(x * r * 2 + 3, y * r * 2, 1) - 0.12 * max(0, x) * v) + 0.008 * math.sin(w * k + v * 60) * min(1, r * 2.5))
    o = [grid(lambda u, v: on(u, v), 440, 90, 0.02, c, 60), grid(lambda u, v: (lambda w, r: (r * math.cos(w), r * math.sin(w) * 0.94, -0.08 + 0.30 * v + 0.03 * noise3(math.cos(w) * 1.5, math.sin(w) * 1.5, 2) * (0.4 + v)))(u * 6.2832, 0.765 + 0.040 * math.sin(math.pi * v) + 0.018 * math.sin(u * 6.2832 * 44) + 0.03 * noise3(math.cos(u * 6.2832) * 2, math.sin(u * 6.2832) * 2, v * 2)), 440, 16, 0.045, c, 60)]
    hole = lambda k, out: lambda u, v: on(0.795 + (u - 0.5) * 0.085 * k * math.sin(math.pi * v) ** 0.7 * (1 + 0.9 * noise3(v * 7, u, 3)), 0.44 + (v - 0.5) * 0.24 * k, out); o += [grid(hole(1.35, 0.026), 10, 20, 0.004, M("ink", "#0a0909"), 60)] + [rod(on(0.795 + s * 0.040 * math.sin(math.pi * q), 0.44 + (q - 0.5) * 0.24, 0.026), on(0.795 + s * 0.012 * math.sin(math.pi * q + 1), 0.44 + (q - 0.5) * 0.18 + 0.02, 0.034), 0.008, c, 0.005, 6) for q in (0.22, 0.36, 0.5, 0.64, 0.78) for s in (-1, 1)]
    return o + [grid(lambda u, v: on(0.655 + 0.075 * u, 0.34 + 0.24 * v, 0.022), 40, 14, 0.012, c2, 60)] + [rod(on(0.655 + 0.075 * i / 7, 0.34 + 0.24 * e - 0.02, 0.035), on(0.655 + 0.075 * i / 7 + 0.004, 0.34 + 0.24 * e + 0.02, 0.035), 0.009, M("cream", "#a89c80"), seg=6) for i in range(8) for e in (0, 1)]


@worn("welding_mask", dict(wear=0.5, soot=0.2, grime=0.3), yaw=-30, tone=0.36)
def _():
    k = M("dark", "#3a4145"); o = [grid(lambda u, v: ((0.62 - 0.10 * v ** 2) * math.sin((u - 0.5) * 3.5), -(0.60 - 0.02 * v) * math.cos((u - 0.5) * 3.5) + 0.30 * max(0, 0.25 - v), 0.85 - 1.65 * v), 40, 30, 0.05, k, 50), grid(lambda u, v: (0.62 * math.sin((u - 0.5) * 3.5) * math.cos(v * 1.3), -0.60 * math.cos((u - 0.5) * 3.5) * math.cos(v * 1.3), 0.85 + 0.24 * math.sin(v * 1.3)), 40, 10, 0.05, k, 50)]
    return o + [box((0.80, 0.10, 0.44), (0, -0.62, 0.22), mat=M("steel", "#83817b"), bevel=0.03), box((0.66, 0.06, 0.28), (0, -0.655, 0.30), mat=M("olive", "#0f2a18", rough=0.03, glow=0.1), bevel=0.0), torus(0.63, 0.04, M("leather"), (0, 0, 0.35), squash=1), *[rod((0.60 * s, 0, 0.35), (0.72 * s, 0, 0.35), 0.10, M("orange")) for s in (-1, 1)], words("LOOK AWAY", 0.13, (0, -0.60, -0.10), (96, 0, 0), M("cream"))]


@worn("diver_hood", dict(grime=0.3, moss=0.25), yaw=-26, tone=0.38)
def _():
    b = M("brass", "#8f7446", rough=0.46); o = [lathe([(0.60, 0.0), (0.66, 0.02), (0.66, 0.10), (0.56, 0.16), (0.62, 0.42), (0.62, 0.72), (0.50, 0.98), (0.28, 1.14), (0.001, 1.18)], mat=b, seg=56), lathe([(0.60, 0.0), (0.85, -0.16), (0.88, -0.24), (0.80, -0.24), (0.56, -0.06)], mat=b, seg=56)]
    for t, r in ((0, 0.27), (78, 0.20), (-78, 0.20)): w = math.radians(t - 90); at = (0.60 * math.cos(w), 0.60 * math.sin(w), 0.56); n = Vector((math.cos(w), math.sin(w), 0)); o += [rod(Vector(at) - n * 0.08, Vector(at) + n * 0.08, r, b), rod(Vector(at) + n * 0.075, Vector(at) + n * 0.09, r * 0.78, M("glass", "#17302f", rough=0.03, alpha=1))] + [rod(Vector(at) + n * 0.12 + Vector((-n.y, n.x, 0)) * x * r - Vector((0, 0, r * 0.8)), Vector(at) + n * 0.12 + Vector((-n.y, n.x, 0)) * x * r + Vector((0, 0, r * 0.8)), 0.018, b) for x in (-0.4, 0, 0.4)] + [torus(r, 0.03, b, Vector(at) + n * 0.09, (90, 0, t))]
    return o + [cyl(0.04, 0.06, (0.78 * math.cos(w), 0.78 * math.sin(w), -0.14), mat=b, seg=6) for w in [i * 6.2832 / 12 for i in range(12)]] + [pipe([(0.2, 0.45, 0.98), (0.55, 0.55, 1.15), (0.85, 0.3, 0.7), (0.92, 0.1, 0.0)], 0.07, M("rubber"))]


@worn("floor_visor", dict(grime=0.2, wear=0.3), yaw=-30, tone=0.40)
def _():
    w = M("cream", "#cfd0c8", rough=0.35); arc_ = lambda r, z0, z1, a, m, th=0.05, sq=1.18: grid(lambda u, v: (r * math.sin((u - 0.5) * a), -r * sq * math.cos((u - 0.5) * a), z0 + (z1 - z0) * v), 48, 4, th, m, 50)
    return [arc_(0.62, -0.02, 0.34, 6.0, w), arc_(0.64, 0.34, 0.42, 6.0, M("dark")), arc_(0.74, -0.24, 0.20, 2.9, M("amber", "#ff9a2e", rough=0.05, glow=1.3, alpha=0.9), 0.03), arc_(0.755, 0.17, 0.24, 2.9, M("dark"), 0.05)] + [arc_(0.765, -0.10 + 0.07 * i, -0.085 + 0.07 * i, b, M("amber", "#fff0c0", glow=5), 0.008) for i, b in enumerate((0.7, 1.3, 0.4))] + [box((0.12, 0.40, 0.30), (0.62 * s, -0.10, 0.02), mat=M("dark"), bevel=0.04) for s in (-1, 1)] + [rod((-0.68, 0.0, 0.2), (-0.72, 0.06, 0.95), 0.025, M("ink")), box((0.34, 0.02, 0.10), (0, -0.755, 0.27), mat=M("ink"), bevel=0), words("FLOOR 9", 0.11, (0, -0.775, 0.32), mat=M("cream"))]


@worn("stag_crown", dict(grime=0.15), yaw=-14, pitch=4, tone=0.38)
def _():
    g = GLASSY(); o = [lathe([(0.44, 0), (0.50, 0), (0.50, 0.20), (0.44, 0.20), (0.44, 0)], mat=M("leather", "#4a3426"), seg=48)] + [cyl(0.03, 0.03, (0.50 * math.cos(w), 0.50 * math.sin(w), 0.10), (90, 0, math.degrees(w) + 90), mat=M("brass")) for w in [i * 6.2832 / 14 for i in range(14)]]
    def horn(s):
        stem = [(0.36, -0.10, 0.15), (0.62, 0.0, 0.50), (0.86, 0.05, 0.95), (0.74, -0.05, 1.45)]; r = (0.08, 0.07, 0.055, 0.006); out = []
        for pts, rr in ((stem, r), ([(0.52, -0.05, 0.36), (0.44, -0.30, 0.62), (0.36, -0.40, 0.88)], (0.055, 0.045, 0.004)), ([(0.76, 0.02, 0.74), (1.02, -0.10, 0.92), (1.16, -0.15, 1.22)], (0.05, 0.04, 0.004)), ([(0.86, 0.04, 1.0), (1.02, 0.05, 1.24), (1.04, 0.0, 1.52)], (0.045, 0.035, 0.004)), ([(0.82, 0.02, 1.16), (0.62, -0.05, 1.32), (0.52, -0.08, 1.56)], (0.04, 0.03, 0.004))):
            c = pipe([(x * s, y, z) for x, y, z in pts], 1.0, g, seg=8)
            for b, q in zip(c.data.splines[0].bezier_points, rr): b.radius = q
            out.append(c)
        return out
    return o + horn(-1) + horn(1) + [pipe([(x, -0.46, 0.05), (x * 1.05, -0.5, -0.12), (x * 1.1, -0.48, -0.28)], 0.01, M("ink")) for x in (-0.18, 0.18)] + [lathe([(0.001, 0.1), (0.02, 0.1), (0.05, 0.0), (0.04, 0.0), (0.001, 0.08)], (x * 1.1, -0.48, -0.40), mat=M("brass")) for x in (-0.18, 0.18)]


# hands and feet

def glove(mat, cuff, side=1, joints=None, finger=None, cuff_len=0.45, flare=0.24, tips=None, bend=0.10):
    """Fingers up, the back of the hand towards us."""
    ring = lambda w, d, z, y=0: [(w * math.copysign(abs(math.cos(q)) ** 0.75, math.cos(q)), y + d * math.copysign(abs(math.sin(q)) ** 0.75, math.sin(q)), z) for q in [i * 6.2832 / 24 for i in range(24)]]
    o = [loft([ring(0.18, 0.12, -0.12), ring(0.22, 0.12, 0.05), ring(0.29, 0.12, 0.30), ring(0.30, 0.11, 0.52), ring(0.27, 0.08, 0.60)], mat, 60), loft([ring(flare, flare * 0.72, -0.12 - cuff_len), ring(flare * 0.86, flare * 0.62, -0.12 - cuff_len * 0.5), ring(0.19, 0.13, -0.06)], cuff, 60)]; f = finger or mat; tip = []
    for x, l, a in ((-0.225, 0.40, -9), (-0.078, 0.50, -2), (0.075, 0.47, 4), (0.215, 0.36, 12)): d = Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a)))); p0 = Vector((x, 0, 0.55)); p1 = p0 + d * l * 0.5 + Vector((0, -bend * 0.4, 0)); p2 = p1 + (d * 0.95 + Vector((0, -bend * 3, 0))).normalized() * l * 0.5; o += [rod(p0, p1, 0.085, f, 0.078), ball(0.080, p1, mat=joints or f), rod(p1, p2, 0.076, f, 0.062), ball(0.062, p2, mat=f)] + ([ball(0.092, p0 + Vector((0, -0.02, 0)), mat=joints)] if joints else []); tip.append((p2, (p2 - p1).normalized()))
    a, b, c = Vector((-0.24, -0.03, 0.16)), Vector((-0.43, -0.08, 0.36)), Vector((-0.48, -0.11, 0.58)); o += [rod(a, b, 0.105, f, 0.088), ball(0.088, b, mat=joints or f), rod(b, c, 0.084, f, 0.066), ball(0.066, c, mat=f)]; tip.append((c, (c - b).normalized()))
    if tips: o += [x for p, d in tip for x in tips(p, d)]
    if side < 0:
        o = [one_(o)]; o[0].data.transform(Matrix.Diagonal((-1, 1, 1, 1))); o[0].data.flip_normals()
    return o


def pair(make, apart=0.42):
    """The second hand lies behind the first."""
    a, b = one_(make(1)), one_(make(-1)); a.data.transform(Matrix.Translation((-apart, -0.12, 0)) @ Matrix.Rotation(math.radians(-12), 4, "Y")); b.data.transform(Matrix.Translation((apart, 0.16, 0.08)) @ Matrix.Rotation(math.radians(14), 4, "Y")); return [a, b]


ph("wear/work_gloves", "garden_gloves_01", L(lean=60, roll=0), dict(grime=0.4))
worn("lineman_gloves", dict(grime=0.35), yaw=0, tone=0.38)(lambda: pair(lambda s: glove(M("orange", "#b8541c", rough=0.35), M("orange", "#a04616", rough=0.35), s, cuff_len=0.80, flare=0.30) + [torus(0.275, 0.028, M("cream"), (0, 0, -0.90), squash=0.72), box((0.24, 0.02, 0.13), (0, -0.20, -0.62), (8, 0, 0), mat=M("cream"), bevel=0.0), words("36 KV", 0.10, (0, -0.225, -0.55), (98, 0, 0), M("ink"))]))
def _press(s):
    y, k, c = M("yellow", "#b5851f"), M("steel", "#77756f"), M("chrome"); o = glove(M("dark", "#3b3f41"), y, 1, joints=k, finger=k, cuff_len=0.62, flare=0.30, bend=0.2) + [box((0.50, 0.12, 0.42), (0, -0.17, 0.10), mat=y, bevel=0.03), box((0.40, 0.03, 0.10), (0, -0.24, 0.38), mat=M("ink"), bevel=0)]
    return [one_(o + [rod((x, -0.22, -0.52), (x, -0.23, -0.12), 0.055, M("dark")) for x in (-0.13, 0.13)] + [rod((x, -0.23, -0.14), (x, -0.22, 0.12), 0.028, c) for x in (-0.13, 0.13)])]
worn("press_gauntlets", dict(grime=0.3, wear=0.5, rust=0.15), yaw=-16, tone=0.38)(lambda: _press(1))
worn("glass_fingers", dict(grime=0.15), yaw=10, tone=0.38)(lambda: glove(M("leather", "#4a3428"), M("leather", "#3a2a20"), 1, bend=0.12, flare=0.22, tips=lambda p, d: [rod(p - d * 0.13, p + d * 0.03, 0.082, M("brass")), rod(p + d * 0.02, p + d * 0.42 + Vector((0, -0.05, 0)), 0.058, GLASSY(), 0.002, 5)]) + [pipe([(x, -0.125, 0.56), (x * 0.8, -0.135, 0.3), (0, -0.14, 0.05)], 0.012, M("teal", glow=2)) for x in (-0.2, -0.07, 0.07, 0.2)])


def shoe(upper, sole, tall=0.55, thick=0.09, wide=1.0, laces=None, toe=None):
    """Points to -x; the shaft opens at the heel."""
    n = 28; ring = lambda x, z, l, w: [(x + l * math.cos(q), w * wide * math.sin(q) * (1.0 - 0.14 * math.cos(q)), z) for q in [i * 6.2832 / n for i in range(n)]]; foot = lambda k, z: [(-0.02 + 0.98 * k * math.cos(q), wide * k * math.sin(q) * (0.33 - 0.06 * math.cos(q) + 0.05 * math.cos(2 * q)), z) for q in [i * 6.2832 / n for i in range(n)]]
    o = [loft([foot(1.0, 0.0), foot(1.05, 0.02), foot(1.05, thick), foot(1.0, thick + 0.02)], sole, 50), loft([foot(0.98, thick), foot(1.0, thick + 0.10), ring(0.03, thick + 0.24, 0.90, 0.31), ring(0.22, thick + 0.36, 0.68, 0.28), ring(0.44, thick + 0.48, 0.45, 0.25), ring(0.56, thick + 0.62, 0.33, 0.22), ring(0.58, thick + 0.62 + tall, 0.34, 0.23), ring(0.58, thick + 0.60 + tall, 0.29, 0.18), ring(0.57, thick + 0.60, 0.25, 0.15)], upper, 60, False), kit._done(cyl(0.2, 0.01, mat=M("ink", "#0d0c0b")), (0.57, 0, thick + 0.62 + tall * 0.6))]
    if laces: o += [rod((-0.02 + 0.10 * i, -0.13, thick + 0.35 + 0.075 * i), (0.02 + 0.10 * i, 0.13, thick + 0.35 + 0.075 * i), 0.022, laces) for i in range(5)]
    if toe: o += [loft([ring(-0.55, thick + 0.0, 0.48, 0.34), ring(-0.52, thick + 0.12, 0.47, 0.34), ring(-0.45, thick + 0.245, 0.40, 0.27), ring(-0.40, thick + 0.28, 0.2, 0.1)], toe, 60)]
    return o


def shoes(make):
    a, b = one_(make()), one_(make()); b.data.transform(Matrix.Translation((0.10, 0.80, 0)) @ Matrix.Rotation(math.radians(-9), 4, "Z")); return [a, b]


worn("taped_shoes", dict(grime=0.45, dust=0.2), yaw=24, pitch=10, tone=0.40)(lambda: shoes(lambda: shoe(M("cloth", "#6a5a4a"), M("rubber", "#8d8674"), 0.10, laces=M("cream")) + [loft([[(x + (0.02 if abs(x) < 2 else 0), 0.40 * k * math.cos(q) * w, 0.03 + h * max(0, math.sin(q)) * k) for q in [i * 6.2832 / 24 for i in range(24)]] for k in (1.0,) for x in (c - 0.07, c + 0.07)], M("steel", "#a7a8a4", metal=0.3, rough=0.4), 60, False) for c, w, h in ((-0.62, 0.80, 0.30), (-0.48, 0.88, 0.36), (-0.32, 0.94, 0.41), (0.24, 0.80, 0.60))]))
worn("route_soles", dict(grime=0.35, dust=0.3), yaw=24, pitch=10, tone=0.36)(lambda: shoes(lambda: shoe(M("leather", "#6b4630"), M("rubber", "#2a2b2b"), 0.40, 0.17, laces=M("cream", "#b9a878"), toe=M("leather", "#4f3322")) + [box((0.085, 0.10, 0.14), (-0.96 + 0.145 * i, s * (0.20 + 0.14 * math.sin(min(1, max(0, (i + 0.4) / 13)) * math.pi) ** 0.6) - s * 0.01, 0.0), (0, 14 * s, 0), mat=M("rubber", "#383a3a"), bevel=0.01) for i in range(14) for s in (-1, 1)] + [torus(0.33, 0.03, M("steel"), (0.57, 0, 0.92), squash=0.7)]))
@thing("wear/waders", tone=0.36)
def _():
    """One pair of the two that the model holds."""
    o = one(kit.ph_model("rubber_boots")); p = points(o); a = int(np.argmax((p.max(0) - p.min(0))[:2])); q = np.sort(p[:, a]); gap = np.diff(q); i = int(np.argmax(gap)); m = kit.bmesh.new(); m.from_mesh(o.data); kit.bmesh.ops.delete(m, geom=[v for v in m.verts if v.co[a] > (q[i] + q[i + 1]) / 2], context="VERTS"); m.to_mesh(o.data); m.free(); return stand(dirty(one(o), 6, mud=0.42, grime=0.5, moss=0.25), -28, 4)
worn("salt_shoes", dict(salt=0.4, grime=0.15), yaw=24, pitch=16, tone=0.46)(lambda: shoes(lambda: [kit._done(one_(shoe(M("leather", "#c9bfa8"), M("leather", "#9a8d72"), 0.25, laces=M("leather", "#6b4a30"))), (0.0, 0, 0.12), (0, 0, 0), None, None), loft([[(1.35 * k * math.cos(q) - 0.05, 0.50 * k * math.sin(q) * (1 - 0.12 * math.cos(q)), z) for q in [i * 6.2832 / 40 for i in range(40)]] for k, z in ((1, 0.0), (1, 0.10), (0.90, 0.10), (0.90, 0.0), (1, 0.0))], M("wood", "#a98c5a"), 40, False)] + [rod((-1.18 + 0.2 * i, -0.45, 0.06), (-1.08 + 0.2 * i, 0.45, 0.06), 0.022, M("leather", "#d3ccbc")) for i in range(12)] + [rod((-1.18 + 0.2 * i, 0.45, 0.05), (-1.08 + 0.2 * i, -0.45, 0.05), 0.022, M("leather", "#d3ccbc")) for i in range(12)] + [box((0.10, 0.92, 0.05), (x, 0, 0.09), mat=M("wood", "#8a6f42")) for x in (-0.55, 0.45)]))


# what hangs on an arm or a back

@worn("hatch_cover", dict(rust=0.45, wear=0.4), yaw=-26, tone=0.38)
def _():
    m, r = M("iron", "#5f6a68"), M("red", "#8a3326"); ell = lambda k, z: [(0.68 * k * math.cos(q), 0.95 * k * math.sin(q), z) for q in [i * 6.2832 / 56 for i in range(56)]]; o = [loft([ell(1.0, 0), ell(1.02, 0.03), ell(1.02, 0.08), ell(0.96, 0.10), ell(0.86, 0.10), ell(0.82, 0.14), ell(0.4, 0.20), ell(0.05, 0.21)], m, 30), torus(0.30, 0.035, r, (0, 0, 0.36)), cyl(0.08, 0.20, (0, 0, 0.18), mat=M("steel"))] + [rod((0, 0, 0.36), (0.30 * math.cos(w), 0.30 * math.sin(w), 0.36), 0.026, r) for w in [i * 6.2832 / 5 for i in range(5)]]
    o += [cyl(0.045, 0.03, (0.62 * math.cos(w), 0.87 * math.sin(w), 0.095), mat=M("steel"), seg=6) for w in [i * 6.2832 / 14 for i in range(14)]] + [box((0.16, 0.10, 0.09), (0.70, y, 0.0), mat=M("dark"), bevel=0.02) for y in (-0.35, 0.35)]; q = one_(o); q.data.transform(Matrix.Rotation(math.radians(82), 4, "X")); return [q]


@worn("noon_door", dict(grime=0.2, wear=0.2), yaw=-24, tone=0.54)
def _():
    pts = [(-0.78, -0.75), (0.70, -0.75), (0.80, -0.20), (0.78, 0.20), (0.45, 0.86), (-0.50, 0.92), (-0.78, 0.25)]; o = [side(pts, 0.14, M("cream", "#c4bda8"), bevel=0.03)]; rnd = random.Random(4)
    for x0, x1, z0, z1 in ((-0.68, -0.04, -0.65, 0.02), (0.04, 0.68, -0.65, 0.02), (-0.68, -0.04, 0.10, 0.76), (0.04, 0.50, 0.10, 0.74)): o.append(kit._done(side([(x0, z0), (x1, z0), (x1 - (0.10 if z1 > 0.7 and x0 > 0 else 0), z1), (x0 + (0.18 if z1 > 0.7 and x0 < 0 else 0), z1)], 0.03, M("chrome", rnd.choice(("#ffe2ae", "#ffe9c4", "#f2dcae")), rough=0.04), y=-0.09), (0, 0, 0), (rnd.uniform(-1.5, 1.5), 0, rnd.uniform(-2, 2)), None, None))
    return o + [box((0.24, 0.07, 0.06), (0.50, -0.14, 0.03), mat=M("steel"), bevel=0.02)] + [cyl(0.03, 0.03, (x, -0.10, z), (90, 0, 0), mat=M("brass"), seg=6) for x, z in ((-0.73, -0.70), (0.66, -0.70), (0, 0.06), (0, -0.70), (0, 0.80))]


@worn("jammer", dict(grime=0.3, wear=0.3), yaw=-30, tone=0.36)
def _():
    o = [box((1.15, 0.40, 0.72), mat=M("olive", "#4a5340"), bevel=0.05)] + [rod((-0.46 + 0.184 * i, 0.02, 0.70), (-0.46 + 0.184 * i, 0.02, 1.30 + 0.17 * ((i * 5) % 4)), 0.045, M("black")) for i in range(6)] + [cyl(0.055, 0.07, (-0.46 + 0.184 * i, 0.02, 0.70), mat=M("brass")) for i in range(6)] + [box((0.50, 0.02, 0.24), (-0.24, -0.205, 0.38), mat=M("ink", "#0c1512"), bevel=0)]
    return o + [box((0.05, 0.02, 0.03 + 0.17 * abs(math.sin(i * 2.3))), (-0.44 + 0.066 * i, -0.215, 0.40), mat=M("red", "#ff4a2a", glow=4), bevel=0) for i in range(7)] + [cyl(0.055, 0.05, (0.18 + 0.15 * i, -0.20, 0.50), (90, 0, 0), mat=M("dark")) for i in range(3)] + [box((0.42, 0.02, 0.09), (0.30, -0.205, 0.22), mat=M("cream"), bevel=0), pipe([(-0.57, 0, 0.6), (-0.80, -0.15, 0.3), (-0.5, -0.42, 0.02), (0.3, -0.42, 0.0), (0.72, -0.12, 0.2), (0.57, 0, 0.6)], 0.04, M("cloth", "#5a5a48"))]


@worn("sample_case", dict(grime=0.25, wear=0.3), yaw=-26, pitch=8, tone=0.42)
def _():
    k = M("leather", "#5a3a26"); o = [box((1.35, 0.72, 0.30), mat=k, bevel=0.04), box((1.25, 0.62, 0.03), (0, 0, 0.29), mat=M("cloth", "#6a2a24"), bevel=0), kit._done(one_([box((1.35, 0.72, 0.20), mat=k, bevel=0.04), box((1.22, 0.60, 0.02), (0, 0, -0.012), mat=M("cloth", "#6a2a24"), bevel=0)]), (0, 0.45, 0.66), (-76, 0, 0), None, None)]
    fluid = ("#c24a1c", "#d6b23a", "#5d8a3a", "#3f86a6", "#a8324a", "#4fe6cf"); return o + [x for i in range(6) for j in range(2) for x in bottle(0.082, 0.28, 0.032, M("glass", "#d8e6e2", alpha=0.45), M("ink", fluid[(i * 2 + j * 3) % 6], rough=0.1), 0.65, M("ink"), M("cream") if (i, j) != (3, 0) else None, None, (-0.50 + 0.20 * i, -0.17 + 0.32 * j, 0.30))] + [box((0.10, 0.04, 0.12), (x, -0.37, 0.18), mat=M("brass"), bevel=0.01) for x in (-0.45, 0.45)] + [pipe([(-0.18, -0.37, 0.12), (-0.16, -0.48, 0.10), (0.16, -0.48, 0.10), (0.18, -0.37, 0.12)], 0.03, k)]


@worn("hand_lamp", dict(grime=0.4, wear=0.5, rust=0.2), yaw=-38, pitch=6, tone=0.40)
def _():
    y, d = M("yellow", "#a8842c"), M("dark"); o = [box((0.56, 0.92, 0.62), (0, 0.06, 0), mat=y, bevel=0.07), box((0.60, 0.70, 0.07), (0, 0.06, 0.27), mat=d, bevel=0.02), box((0.60, 0.96, 0.08), (0, 0.06, -0.02), mat=M("rubber"), bevel=0.03)]
    o += [rod((0, -0.38, 0.40), (0, -0.66, 0.40), 0.24, y, 0.43, 40), rod((0, -0.64, 0.40), (0, -0.78, 0.40), 0.46, M("rubber"), seg=40), rod((0, -0.775, 0.40), (0, -0.785, 0.40), 0.39, M("cream", "#ffe2a4", glow=1.6), seg=40), ball(0.10, (0, -0.79, 0.40), mat=M("white", glow=6)), *[torus(q, 0.012, M("chrome"), (0, -0.79, 0.40), (90, 0, 0)) for q in (0.16, 0.27)], torus(0.42, 0.045, M("steel"), (0, -0.78, 0.40), (90, 0, 0))]
    o += [rod((x, -0.80, 0.40 - h), (x, -0.80, 0.40 + h), 0.020, M("steel")) for x, h in ((-0.20, 0.36), (0.20, 0.36))]
    return o + [pipe([(0, 0.44, 0.60), (0, 0.46, 0.98), (0, 0.34, 1.06), (0, -0.16, 1.06), (0, -0.30, 0.98), (0, -0.32, 0.72)], 0.065, d, seg=12), rod((0, 0.28, 1.06), (0, -0.10, 1.06), 0.085, M("cloth", "#7a4030")), box((0.13, 0.16, 0.05), (0, 0.16, 0.66), mat=M("red"), bevel=0.015), box((0.012, 0.42, 0.24), (-0.283, 0.10, 0.28), mat=M("cream", "#c2b48c"), bevel=0), pipe([(0.28, 0.40, 0.30), (0.46, 0.52, 0.18), (0.40, 0.70, 0.02), (0.14, 0.66, 0.03)], 0.03, M("rubber"))]


@worn("frame_pack", dict(grime=0.35, dust=0.2), yaw=-28, tone=0.38)
def _():
    t, c = M("steel", "#9a8f7c", rough=0.35), M("cloth", "#6a6246"); a = torso(-0.55, 0.03, 7, 0.95, ((0.62, 0.34, 0.20), (0.45, 0.48, 0.28), (0.0, 0.52, 0.31), (-0.6, 0.50, 0.29))); o = [grid(lambda u, v: a(360 * u, 0.60 - 1.15 * v), 60, 30, 0.04, c, 60), lump(0.42, 2, 0.12, c, (0, 0, 0.55), (1.05, 0.62, 0.42), 4), lump(0.40, 4, 0.1, c, (0, 0, -0.55), (1.15, 0.68, 0.25), 4)]
    o += [pipe([(s * 0.58, 0.22, -0.95), (s * 0.58, 0.22, 0.2), (s * 0.55, 0.22, 1.0), (s * 0.40, 0.22, 1.12), (0, 0.22, 1.14)], 0.035, t) for s in (-1, 1)] + [rod((-0.57, 0.22, z), (0.57, 0.22, z), 0.028, t) for z in (-0.75, 0.80)] + [pipe([(s * 0.58, 0.22, -0.72), (s * 0.58, -0.30, -0.74), (s * 0.56, -0.36, -0.96)], 0.032, t) for s in (-1, 1)]
    return o + [rod((-0.52, -0.05, 0.86), (0.52, -0.05, 0.86), 0.17, M("cloth", "#7a4030")), *[torus(0.175, 0.022, M("leather"), (x, -0.05, 0.86), (0, 90, 0)) for x in (-0.3, 0.3)]] + [box((0.09, 0.02, 1.0), (x, -0.32, -0.45), mat=M("leather", "#4a3224"), bevel=0.005) for x in (-0.24, 0.24)] + [box((0.13, 0.03, 0.10), (x, -0.335, -0.05), mat=M("brass"), bevel=0.01) for x in (-0.24, 0.24)] + [patch(a, -16, 16, -0.42, -0.12, M("cloth", "#8a7f58"), 0.03)]


@worn("courier_box", dict(grime=0.3, wear=0.35), yaw=-32, tone=0.40)
def _():
    y = M("teal", "#2f7f78", glow=0, rough=0.45); return [box((1.20, 0.95, 1.20), mat=y, bevel=0.07), box((1.22, 0.97, 0.10), (0, 0, 0.92), mat=M("ink"), bevel=0.0), box((1.06, 0.02, 0.10), (0, -0.485, 0.70), mat=M("cream", "#e6e6da", rough=0.2), bevel=0), box((0.02, 0.80, 0.10), (-0.61, 0, 0.70), mat=M("cream", "#e6e6da", rough=0.2), bevel=0), words("ON ITS\nWAY", 0.25, (-0.10, -0.485, 0.40), mat=M("cream")), box((0.20, 0.03, 0.11), (0.40, -0.48, 0.14), mat=M("amber", glow=4), bevel=0.01), cyl(0.04, 0.03, (0.0, -0.48, 0.97), (90, 0, 0), mat=M("steel"))] + [pipe([(-0.62, y_, 1.0), (-0.88, y_, 0.85), (-0.90, y_, 0.4), (-0.62, y_, 0.12)], 0.05, M("black")) for y_ in (-0.25, 0.25)] + [box((0.42, 0.012, 0.30), (0.30, -0.482, 0.30), (0, 9, 0), mat=M("steel", "#a7a8a4", metal=0.3, rough=0.4), bevel=0)]


@worn("hauler_frame", dict(grime=0.3, wear=0.5, rust=0.12), yaw=-28, tone=0.40)
def _():
    y, k, c = M("orange", "#b0521d"), M("dark"), M("chrome"); o = [box((0.62, 0.22, 0.95), (0, 0.10, 0.05), mat=y, bevel=0.05), box((0.44, 0.06, 0.50), (0, -0.04, 0.28), mat=k, bevel=0.02), box((0.95, 0.20, 0.16), (0, 0.08, -0.10), mat=k, bevel=0.04), box((0.26, 0.02, 0.05), (0, -0.08, 0.66), mat=M("teal"), bevel=0)]
    for s in (-1, 1): h, n, f = Vector((0.52 * s, 0.05, -0.02)), Vector((0.62 * s, -0.22, -0.62)), Vector((0.60 * s, 0.06, -1.18)); o += [rod(h - Vector((0.10 * s, 0, 0)), h + Vector((0.12 * s, 0, 0)), 0.17, y), rod(h, n, 0.075, M("steel")), rod(n - Vector((0.09 * s, 0, 0)), n + Vector((0.10 * s, 0, 0)), 0.13, y), rod(n, f, 0.06, M("steel")), box((0.22, 0.50, 0.07), (f.x, f.y - 0.08, f.z - 0.06), mat=k, bevel=0.02), rod(h + Vector((0, 0.12, -0.05)), n + Vector((0, 0.10, 0.1)), 0.03, c), pipe([(0.20 * s, -0.05, 0.95), (0.30 * s, -0.36, 0.80), (0.30 * s, -0.36, 0.30), (0.24 * s, -0.02, 0.08)], 0.05, M("cloth", "#3c3f3a")), rod((0.24 * s, 0.10, 0.95), (0.44 * s, 0.10, 1.32), 0.05, M("steel")), box((0.10, 0.50, 0.07), (0.46 * s, -0.08, 1.30), mat=k, bevel=0.02), pipe([(0.3 * s, 0.2, 0.3), (0.55 * s, 0.32, 0.15), (0.56 * s, 0.2, 0.0)], 0.025, M("rubber"))]
    return o


# the last of the works
@thing("works/clinic_case", tone=0.42)
def _():
    w = M("cream", "#c9cbc2", rough=0.4); r = M("olive", "#2f7a4f"); cross = [(-0.06, -0.18), (0.06, -0.18), (0.06, -0.06), (0.18, -0.06), (0.18, 0.06), (0.06, 0.06), (0.06, 0.18), (-0.06, 0.18), (-0.06, 0.06), (-0.18, 0.06), (-0.18, -0.06), (-0.06, -0.06)]
    lid = [box((1.40, 0.14, 0.82), mat=w, bevel=0.03), box((1.28, 0.02, 0.70), (0, -0.07, 0.06), mat=M("olive", "#5d6b5a"), bevel=0), prism(cross, 0.02, (-0.38, -0.08, 0.42), (90, 0, 0), mat=r, bevel=0), box((0.5, 0.03, 0.06), (0.30, -0.09, 0.55), mat=M("leather"), bevel=0)] + [rod((0.12 + 0.11 * i, -0.11, 0.25), (0.12 + 0.11 * i, -0.11, 0.66), 0.018, M("chrome")) for i in range(5)]; o = [box((1.40, 0.82, 0.32), mat=w, bevel=0.03), box((1.28, 0.70, 0.02), (0, 0, 0.31), mat=M("ink", "#2a302a"), bevel=0), kit._done(one_(lid), (0, 0.42, 0.30), (-14, 0, 0), None, None)]
    return stand(dirty(one(o + [kit._done(one_(roll(0.8, 0.2, M("cloth", "#e0d8c4"), 6, 0.35, 0.02)), (-0.42, -0.10, 0.32), (0, 0, 0), None, None)] + bottle(0.10, 0.36, 0.04, M("glass", "#8a4a1c", alpha=0.75), None, 0, M("ink"), M("cream"), None, (0.02, 0.10, 0.32)) + bottle(0.10, 0.30, 0.05, M("glass", "#3f7f86", alpha=0.7), None, 0, M("ink"), M("cream"), None, (0.28, 0.12, 0.32)) + [box((0.42, 0.26, 0.10), (0.42, -0.16, 0.32), (0, 0, 12), mat=M("blue", "#54747c"), bevel=0.02)] + [box((0.10, 0.04, 0.10), (x, -0.42, 0.20), mat=M("steel"), bevel=0.01) for x in (-0.45, 0.45)]), 3, grime=0.25), -26, 10)


ph("works/radio_station", "vintage_radio_transceiver", U(-32), dict(dust=0.3, grime=0.25), tone=0.38)
@thing("works/refrigerator", tone=0.46)
def _():
    w = M("cream", "#c4c8bf", rough=0.3); return stand(dirty(one([box((0.86, 0.74, 1.75), mat=w, bevel=0.07), box((0.84, 0.06, 0.44), (0, -0.40, 1.28), mat=w, bevel=0.05), box((0.84, 0.06, 1.12), (0, -0.40, 0.12), mat=w, bevel=0.05), box((0.05, 0.07, 0.24), (-0.33, -0.45, 1.36), mat=M("chrome"), bevel=0.02), box((0.05, 0.07, 0.40), (-0.33, -0.45, 0.76), mat=M("chrome"), bevel=0.02), box((0.72, 0.03, 0.08), (0, -0.37, 0.02), mat=M("ink"), bevel=0), box((0.22, 0.01, 0.28), (0.12, -0.434, 0.72), (0, 5, 0), mat=M("paper"), bevel=0), box((0.05, 0.02, 0.05), (0.12, -0.44, 0.97), mat=M("red"), bevel=0), box((0.18, 0.01, 0.14), (0.20, -0.434, 0.42), (0, -8, 0), mat=M("yellow"), bevel=0), box((0.06, 0.02, 0.06), (0.30, -0.435, 1.62), mat=M("teal", glow=4), bevel=0), *[cyl(0.05, 0.06, (x, y, -0.05), mat=M("dark")) for x in (-0.34, 0.34) for y in (-0.28, 0.28)]]), 3, grime=0.35, rust=0.12), -34, 2)


@thing("wear/car_door", tone=0.38)
def _():
    p = M("red", "#7a3f2c", rough=0.35); low = [(-0.92, -0.62), (0.70, -0.66), (0.96, -0.30), (1.00, 0.16), (-0.98, 0.18), (-1.02, -0.25)]; frame = [(-0.96, 0.18), (-0.40, 0.86), (0.80, 0.92), (0.98, 0.18)]
    o = [side(low, 0.16, p, bevel=0.03), side([(-0.98, -0.10), (0.99, -0.12), (0.99, -0.05), (-0.98, -0.03)], 0.20, M("rubber"), bevel=0.02), pipe([(x, 0, z) for x, z in frame], 0.055, p, smooth=False), pipe([(0.42, 0, 0.18), (0.40, 0, 0.90)], 0.03, M("dark"), smooth=False), side([(-0.86, 0.20), (-0.38, 0.80), (0.38, 0.84), (0.40, 0.20)], 0.02, M("glass", "#8fb0b4", alpha=0.42), bevel=0), box((0.26, 0.07, 0.07), (0.72, -0.10, 0.05), mat=M("chrome"), bevel=0.02), kit._done(cyl(0.045, 0.02, mat=M("ink")), (0.52, -0.08, 0.08), (90, 0, 0)), box((0.20, 0.22, 0.16), (-0.80, -0.16, 0.20), mat=M("black"), bevel=0.05)]
    return stand(dirty(one(o + [side([(-0.55, -0.58), (0.10, -0.60), (0.16, -0.24), (-0.50, -0.22)], 0.006, M("grey", "#7d8280"), y=-0.083, bevel=0), box((0.06, 0.20, 0.10), (0.98, 0.05, -0.2), mat=M("steel"), bevel=0.01)]), 4, rust=0.3, wear=0.5, grime=0.35), 24, 4)


@thing("wear/feed_sack", tone=0.40)
def _():
    c = M("cloth", "#a89468"); prof = np.array(((-0.95, 0.30), (-0.88, 0.56), (-0.5, 0.64), (0.1, 0.58), (0.45, 0.44), (0.62, 0.20), (0.72, 0.17), (0.92, 0.34))).T
    def fn(u, v): w = u * 6.2832; z = -0.95 + 1.87 * v; r = float(np.interp(z, *prof)); r += 0.05 * noise3(math.cos(w) * 1.6, math.sin(w) * 1.6, z * 2) + (0.035 * math.sin(w * 11) * max(0, z - 0.2)); return (r * math.cos(w), r * 0.74 * math.sin(w), z + 0.03 * noise3(math.cos(w) * 3, math.sin(w) * 3, 2) * (z > 0.7))
    o = [grid(fn, 90, 60, 0.03, c, 70), kit._done(cyl(0.40, 0.02, mat=c), (0, 0, -0.95)), torus(0.185, 0.035, M("cream", "#c9bb90"), (0, 0, 0.66), squash=0.8), torus(0.185, 0.035, M("cream", "#c9bb90"), (0, 0, 0.60), (4, 0, 0), squash=0.8), words("PIG\nFEED", 0.30, (-0.02, -0.485, -0.10), (88, 0, 0), M("ink", "#4a3a5a"))]
    return stand(dirty(one(o + [pipe([(s * 0.16, -0.05, 0.64), (s * 0.52, -0.42, 0.45), (s * 0.60, -0.46, -0.2), (s * 0.44, -0.30, -0.86)], 0.035, M("cream", "#c9bb90")) for s in (-1, 1)]), 3, grime=0.4), -18, 6)


ob("raw/hydraulic_ram", "912a87", L(), dict(grime=0.35, rust=0.15), tone=0.38)
@thing("raw/headset", tone=0.38)
def _():
    k = M("black", "#34383a"); o = [pipe([(0.62 * math.cos(w), 0, 0.1 + 0.78 * math.sin(w)) for w in [math.radians(q) for q in range(-5, 186, 10)]], 0.05, k), pipe([(0.56 * math.cos(w), 0, 0.1 + 0.72 * math.sin(w)) for w in [math.radians(q) for q in range(30, 151, 10)]], 0.075, M("leather", "#4a3224"))]
    for s in (-1, 1): o += [rod((s * 0.46, 0, 0.0), (s * 0.60, 0, 0.0), 0.27, M("leather", "#4a3224"), 0.25), rod((s * 0.58, 0, 0.0), (s * 0.72, 0, 0.0), 0.25, M("grey", "#6d7672"), 0.20), rod((s * 0.71, 0, 0), (s * 0.74, 0, 0), 0.10, M("orange"))]
    return stand(dirty(one(o + [pipe([(-0.68, -0.12, -0.08), (-0.66, -0.45, -0.28), (-0.35, -0.66, -0.34)], 0.028, M("steel")), lump(0.085, 2, 0.05, M("ink"), (-0.28, -0.68, -0.34), sub=3), pipe([(0.66, 0, -0.22), (0.72, -0.1, -0.55), (0.45, -0.3, -0.72), (0.0, -0.3, -0.66), (-0.3, -0.35, -0.75)], 0.022, k)]), 3, grime=0.3, wear=0.3), -34, 6)


@thing("raw/stringy_meat", tone=0.30)
def _():
    rnd = random.Random(3); red, dark, fat_, seam = M("red", "#5c1c18", rough=0.50), M("red", "#3d1411", rough=0.6), M("cream", "#a98f58", rough=0.6), M("cream", "#8a5a4a", rough=0.6)
    rim = lambda w: 1 + 0.17 * math.sin(w * 2 + 0.6) + 0.12 * math.sin(w * 3 + 2) + 0.05 * math.sin(w * 7) + 0.02 * math.sin(w * 13 + 1)
    def slab(k, z, h, m, dx=0.0, dy=0.0, hills=0.0):   # a cut piece with a round shoulder and an uneven top
        def fn(u, v):
            w = math.tau * u; q, z_ = (1 - (1 - v) * 0.10, h * (v / 0.3) ** 0.5) if v < 0.3 else ((1 - v) / 0.7, h)
            x, y = 0.95 * k * rim(w) * math.cos(w) * q, 0.64 * k * rim(w) * math.sin(w) * q; return x + dx, y + dy, z + z_ + (hills * (noise3(x * 1.6, y * 4.2, 2) + 0.5 * noise3(x * 4, y * 9, 5)) * min(1, v / 0.4)) + 0.10 * x * x
        return grid(fn, 96, 40, 0, m, 180)
    o = [slab(1.0, 0, 0.26, fat_, 0.0, 0.07, 0.04), slab(0.96, -0.01, 0.31, red, 0.02, -0.04, 0.16), kit._done(slab(0.42, 0.05, 0.36, dark, 0.0, 0.0, 0.14), (0.62, -0.62, -0.02), (0, 0, 24)), kit._done(slab(0.40, 0.05, 0.31, fat_, 0.0, 0.05, 0.05), (0.62, -0.60, -0.02), (0, 0, 24))]
    for i in range(7):
        y = -0.36 + 0.11 * i + rnd.uniform(-0.04, 0.04); a = rnd.uniform(-0.70, -0.1); b = a + rnd.uniform(0.25, 0.7)
        o.append(pipe([(x, y + 0.04 * math.sin(x * 4 + i * 1.7) + 0.12 * x, 0.302 + 0.10 * x * x + 0.16 * (noise3((x - 0.02) * 1.6, (y + 0.12 * x + 0.04) * 4.2, 2) + 0.5 * noise3(x * 4, y * 9, 5))) for x in np.linspace(a, b, 9)], rnd.uniform(0.010, 0.022), seam))
    o.append(kit._done(crumple(2.8, 2.2, M("paper", "#7f7966", rough=0.95), 7, 0.15, 1.7, 0.012, 0.07), (0.05, -0.08, -0.16), (0, 0, 9)))
    return stand(dirty(one(o), 3, grime=0.35), -16, 24)

"""Fulfilment 9: `tools/heavy blender -b --factory-startup -P forge/fulfilment.py -- racks walls ...`.

Pieces in pairs: the odd one runs along x and faces +y, the even one runs along y and faces +x.
The foot of a wall is on its room side. Walls are 6 m, belts 4 m, belt corners 3 x 3 m, racks 6 m.
Belt corners join +x and +y (3), -x and -y (4), +x and -y (5). Mirrored, 5 joins -x and +y.
"""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
import math, random
import bpy
import numpy as np
import homeward, kit
from kit import box, cyl, pipe, cable, rgb, Tree

M = {}
PI = math.pi


# ---------------------------------------------------------------- surfaces

def rime(m, top=1.4, k=0.55, scale=1.0, space="world"):
    """Frost that climbs from the floor up to about `top` metres."""
    p = kit.principled(m); t = Tree(m); m["gb"] = 0
    pos = t.node("NewGeometry", 0) if space == "world" else t.node("TexCoord", 3)
    n = t.math("ADD", t.mul(t.noise(pos, 3.1 * scale, 6.0, 0.7), 0.65), t.mul(t.noise(pos, 17.0 * scale, 4.0, 0.7), 0.35))
    low = t.math("SUBTRACT", 1.0, t.math("DIVIDE", t.xyz(t.node("NewGeometry", 0), 2), top), True)
    mask = t.ramp(t.math("ADD", n, t.mul(low, k)), 0.72, 0.98)
    cold = t.mix(t.ramp(t.noise(pos, 24.0 * scale, 3.0), 0.3, 0.72), (0.22, 0.275, 0.315, 1), (0.46, 0.535, 0.59, 1))
    t.put(p.inputs["Base Color"], t.mix(t.mul(mask, 0.88), t.source(p.inputs["Base Color"]), cold))
    return m


def hoar(m, k=0.4, space="world", scale=1.0):
    """Patchy frost, thicker on what faces up."""
    p = kit.principled(m); t = Tree(m); m["gb"] = 0; pos = t.node("NewGeometry", 0) if space == "world" else t.node("TexCoord", 3)
    n = t.math("ADD", t.mul(t.noise(pos, 1.7 * scale, 6.0, 0.72), 0.7), t.mul(t.noise(pos, 13.0 * scale, 5.0, 0.7), 0.3))
    up = t.math("MAXIMUM", t.xyz(t.node("NewGeometry", 1), 2), 0.0); lo = 0.99 - 0.64 * k
    mask = t.ramp(t.math("ADD", n, t.mul(up, 0.28)), lo, lo + 0.22)
    cold = t.mix(t.ramp(t.math("ADD", t.mul(t.noise(pos, 26.0 * scale, 3.0), 0.45), t.mul(t.noise(pos, 4.0 * scale, 4.0), 0.55)), 0.32, 0.7), (0.20, 0.255, 0.295, 1), (0.47, 0.545, 0.60, 1))
    t.put(p.inputs["Base Color"], t.mix(t.mul(mask, 0.82), t.source(p.inputs["Base Color"]), cold)); return m


def skin(name, color, metal=0.0, climb=0.0, space="world", glow=0.0, vary=0.12, **dirt):
    if name in M: return M[name]
    m = kit.paint(name, rgb(color), metal, glow, vary=vary)
    cold = dirt.pop("frost", 0)
    if dirt: kit.weather(m, space=space, **dirt)
    if cold: hoar(m, cold, space)
    if climb: rime(m, 1.5, climb, space=space)
    M[name] = m; return m


def worn(name, color, keep=0.8, alpha=0.9):
    """Paint on a floor, rubbed through by wheels."""
    if name in M: return M[name]
    m = kit.paint(name, rgb(color)); p, t = kit.principled(m), Tree(m); pos = t.node("NewGeometry", 0)
    n = t.math("ADD", t.mul(t.noise(pos, 2.0, 5.0, 0.7), 0.5), t.mul(t.noise(pos, 23.0, 4.0, 0.7), 0.5))
    t.put(p.inputs["Alpha"], t.mul(t.ramp(n, 0.66 - 0.35 * keep, 0.74 - 0.3 * keep), alpha)); m["ao"] = 0; M[name] = m; return m


def lamp(name, color, glow=1.0):
    if name not in M: M[name] = kit.paint(name, rgb(color), glow=glow)
    return M[name]


def vanish(sheet, name, lo, hi):
    """Lets the top of a still lose itself in the dark between two heights: black before it is clear, or lamps shine on it like on glass."""
    i = sheet.names[name]; color, rel, (x, y) = sheet.frames[i]; k = np.clip((hi - (y - np.arange(len(color)) - 0.5) / kit.UP) / (hi - lo), 0, 1); k = k * k * (3 - 2 * k)
    top = int(np.argmax(k > 0.015)) // 2 * 2; color, rel = color.astype("f"), rel.copy(); color[..., :3] *= k[:, None, None] ** 2; color[..., 3] *= k[:, None]; rel[..., 3] *= k[::2, None]
    sheet.frames[i] = (color[top:] + 0.5).astype("u1"), rel[top // 2:], (x, y - top)


def clear(name, color, alpha, streak=0.35):
    """Old PVC or dirty glass."""
    if name in M: return M[name]
    m = kit.paint(name, rgb(color)); p, t = kit.principled(m), Tree(m); pos = t.node("Mapping", Vector=t.node("NewGeometry", 0), Scale=(4, 4, 0.8))
    t.put(p.inputs["Alpha"], t.math("ADD", alpha, t.mul(t.math("SUBTRACT", t.noise(pos, 5.0, 6.0, 0.7), 0.5), streak * 2), True)); m["ao"] = 0.4; M[name] = m; return m


def STEEL(): return skin("steel", "#5c6468", 0.6, 0.35, wear=0.4, grime=0.5, rust=0.25, frost=0.3)
def DARK(): return skin("dark", "#363b3f", 0.4, 0.25, wear=0.4, grime=0.4, rust=0.2)
def YELLOW(): return skin("yellow", "#a5812c", 0, 0.3, wear=0.7, grime=0.55, rust=0.3)
def BLACK(): return skin("black", "#292a2c", 0, 0.25, dust=0.3, grime=0.3)
def ICE(): return skin("ice", "#a8bcc6", vary=0.25)
def WHITE(): return skin("label", "#b9b7ae", vary=0.2)
def RUBBER(): return skin("rubber", "#2b2b2d", dust=0.35)


# ---------------------------------------------------------------- pieces

def inst(o, at=(0, 0, 0), rz=0.0, s=1.0, rx=0.0, ry=0.0):
    n = o.copy(); bpy.context.scene.collection.objects.link(n)
    n.location = at; n.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz)); n.scale = (s, s, s) if isinstance(s, (int, float)) else s
    return n


def bar(size, at=(0, 0, 0), rot=(0, 0, 0), mat=None): return box(size, at, rot, 0, mat)


def text(s, size, at, mat, rot=(90, 0, 0), wide=1.0):
    """Letters that face the front (-Y) unless turned."""
    cu = bpy.data.curves.new("text", "FONT"); cu.body = s; cu.size = size; cu.align_x = cu.align_y = "CENTER"; cu.extrude = 0.002; cu.resolution_u = 3
    cu.font = bpy.data.fonts.load(str(kit.fetch("https://raw.githubusercontent.com/google/fonts/main/ofl/barlowcondensed/BarlowCondensed-SemiBold.ttf", kit.SOURCES / "inside/fonts/BarlowCondensed-SemiBold.ttf")), check_existing=True)
    o = bpy.data.objects.new("text", cu); bpy.context.scene.collection.objects.link(o); o.scale = (wide, 1, 1)
    o.location = at; o.rotation_euler = [math.radians(a) for a in rot]; cu.materials.append(mat); bpy.context.view_layer.update()
    return kit.join([o], "text")


def quads(rects, mat, name="quads"):
    """Many small flat pieces as one mesh. A rect is (corner, edge, edge)."""
    v, f = [], []
    for c, a, b in rects:
        i = len(v); v += [c, [c[k] + a[k] for k in range(3)], [c[k] + a[k] + b[k] for k in range(3)], [c[k] + b[k] for k in range(3)]]; f.append((i, i + 1, i + 2, i + 3))
    return kit._mesh(name, v, f, mat)


def chevrons(w, h, at, rot=(0, 0, 0), pitch=0.16, t=0.006):
    """A black and yellow board, w wide and h high, facing -Y."""
    back = box((w, t, h), (0, 0, 0), bevel=0, mat=YELLOW()); cuts = []
    n = int((w + h) / pitch) + 1
    for i in range(0, n, 2):
        x = -w / 2 - h + i * pitch; pts = []
        # A slanted stripe clipped to the board.
        poly = [(x, 0), (x + pitch, 0), (x + pitch + h, h), (x + h, h)]
        for side, sign in ((-w / 2, 1), (w / 2, -1)):
            out = []
            for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
                a, b = (x0 - side) * sign, (x1 - side) * sign
                if a >= 0: out.append((x0, z0))
                if a * b < 0: k = a / (a - b); out.append((x0 + (x1 - x0) * k, z0 + (z1 - z0) * k))
            poly = out
            if len(poly) < 3: break
        if len(poly) > 2: cuts.append(poly)
    v, f = [], []
    for poly in cuts: f.append(tuple(range(len(v), len(v) + len(poly)))); v += [(x, -t / 2 - 0.002, z) for x, z in poly]
    o = kit.join([back, kit._mesh("stripes", v, f, BLACK())]); kit._done(o, at, rot, angle=None); return o


def icicles(x0, x1, y, z, n, rnd, long=0.35, axis="x"):
    v, f = [], []
    for _ in range(n):
        x = rnd.uniform(x0, x1); r = rnd.uniform(0.006, 0.018); h = long * rnd.random() ** 2 + 0.05; i = len(v)
        for k in range(5): a = k * PI * 2 / 5; p = (x + r * math.cos(a), y + r * math.sin(a), z); v.append(p if axis == "x" else (p[1], p[0], z))
        v.append((x, y, z - h) if axis == "x" else (y, x, z - h)); f += [(i + k, i + (k + 1) % 5, i + 5) for k in range(5)]
    return kit._mesh("ice", v, f, ICE(), 60)


def drift(x, y, rx, ry, h, seed=0, z=0.0, mat=None, tone=None):
    """Blown frost against something."""
    if not mat:
        mat = skin("drift" + (tone or ""), tone or "#87959d", vary=0.4)
        if "faded" not in mat: q, t = kit.principled(mat), Tree(mat); mat["faded"] = 1; mat["ao"] = 0.35; h_ = t.node("Attribute", 2, {"attribute_name": "deep"}); t.put(q.inputs["Alpha"], t.ramp(t.math("ADD", h_, t.mul(t.math("SUBTRACT", t.noise(t.node("NewGeometry", 0), 22.0, 4.0), 0.5), 0.5)), 0.05, 0.42))
    def at(u, v):
        a, b = u * 2 - 1, v * 2 - 1; edge = 1 - math.hypot(a, b) - 0.45 * abs(kit.noise3(a * 2.3 + seed, b * 2.3, seed)); return (x + a * rx, y + b * ry, z + 0.003 + max(0.0, min(1.0, edge * 1.7)) ** 0.8 * h * (0.75 + 0.6 * kit.noise3(a * 3 + seed, b * 3, 5)))
    g = kit.grid(at, 34, 34, mat=mat); bm = kit.bmesh.new(); bm.from_mesh(g.data)
    kit.bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z < z + 0.0031 for v in f.verts)], context="FACES"); bm.to_mesh(g.data); bm.free()
    deep = g.data.attributes.new("deep", "FLOAT", "POINT"); deep.data.foreach_set("value", [(v.co.z - z) / h for v in g.data.vertices]); return g


KRAFT = ("#7b6046", "#6d543c", "#86694b", "#64503c")

def carton(w, d, h, tone=0, label=True, seed=0, frost=0.55):
    mat = skin(f"kraft{tone}{frost}", KRAFT[tone % 4], frost=frost, grime=0.45, wet=0.5, climb=0.35 if frost > 0.3 else 0, vary=0.2)
    tape = skin("tape", "#a58a5c", frost=frost, vary=0.2); o = [box((w, d, h), bevel=0.008, mat=mat)]
    o.append(bar((w + 0.004, 0.055, 0.003), (0, 0, h), mat=tape))
    for s in (-1, 1): o.append(bar((0.003, 0.055, min(0.09, h * 0.3)), (s * (w / 2 + 0.001), 0, h - min(0.09, h * 0.3)), mat=tape))
    o.append(quads([((-w / 2, -d / 2 - 0.0015, h - 0.004), (w, 0, 0), (0, 0, 0.004))], BLACK()))
    if label:
        lw, lh = min(0.17, w * 0.5), min(0.12, h * 0.5); x, z = w * 0.12, h * 0.3
        for face in (0, 1):
            put = (lambda a, b: (a, -d / 2 - 0.002, b)) if face == 0 else (lambda a, b: (w / 2 + 0.002, a * d / w, b))
            e = (lambda a, b: (a, 0, b)) if face == 0 else (lambda a, b: (0, a, b))
            o.append(quads([(put(x - lw / 2, z), e(lw, 0), e(0, lh))], WHITE()))
            shift = (0, -0.001, 0) if face == 0 else (0.001, 0, 0)
            bars = [(tuple(p + q for p, q in zip(put(x - lw * 0.42 + i * lw * 0.12, z + lh * 0.15), shift)), e(lw * (0.04 + 0.03 * (i * 7 % 3)), 0), e(0, lh * 0.45)) for i in range(7)]
            o.append(quads(bars, BLACK()))
    return kit.join(o, "carton")


def cartons(frost=0.55):
    """A shelf of prototypes."""
    dims = [(0.38, 0.32, 0.28), (0.57, 0.46, 0.38), (0.30, 0.24, 0.2), (0.46, 0.46, 0.46), (0.57, 0.32, 0.22), (0.28, 0.32, 0.34)]
    return [carton(*d, tone=i, label=i % 3 != 2, frost=frost) for i, d in enumerate(dims)]


def pallet(frost=0.45):
    wood = skin(f"pallet{frost}", "#6f5b43", frost=frost, grime=0.5, vary=0.25); o = []
    for y in (-0.44, -0.22, 0, 0.22, 0.44): o.append(box((1.2, 0.13, 0.022), (0, y, 0.122), bevel=0.003, mat=wood))
    for x in (-0.53, 0, 0.53):
        o.append(bar((0.1, 1.0, 0.022), (x, 0, 0.1), mat=wood)); o.append(bar((0.1, 1.0, 0.02), (x, 0, 0), mat=wood))
        for y in (-0.44, 0, 0.44): o.append(bar((0.1, 0.12, 0.08), (x, y, 0.02), mat=wood))
    return kit.join(o, "pallet")


def tote(color="#343a3e", lid="#85592a", w=0.58, d=0.4, h=0.3, open_=False, space="world", name="tote", frost=0.55):
    shell = skin(f"{name}_shell", color, space=space, dust=0.2, frost=frost, wear=0.3); top = skin(f"{name}_lid", lid, space=space, grime=0.4, frost=frost, wear=0.4, rust=0.0); o = []
    for s in (-1, 1):
        o.append(box((w, 0.02, h), (0, s * (d / 2 - 0.012), 0), bevel=0.005, mat=shell)); o.append(box((0.02, d, h), (s * (w / 2 - 0.012), 0, 0), bevel=0.005, mat=shell))
        for x in (-0.3, 0, 0.3): o.append(bar((0.02, 0.012, h * 0.8), (x * w, s * d / 2, 0.02), mat=shell))
    o.append(bar((w - 0.03, d - 0.03, 0.02), mat=shell))
    for s in (-1, 1): o.append(box((w + 0.03, 0.035, 0.035), (0, s * d / 2, h - 0.03), bevel=0.006, mat=top if not open_ else shell)); o.append(box((0.035, d + 0.03, 0.035), (s * w / 2, 0, h - 0.03), bevel=0.006, mat=top if not open_ else shell))
    if not open_:
        o.append(box((w - 0.01, d - 0.01, 0.02), (0, 0, h - 0.012), bevel=0.006, mat=top)); o.append(bar((w * 0.8, 0.02, 0.008), (0, 0, h + 0.006), mat=top))
    o.append(quads([((-0.09, -d / 2 - 0.008, h * 0.35), (0.18, 0, 0), (0, 0, 0.09))], WHITE()))
    o.append(quads([((-0.075 + i * 0.026, -d / 2 - 0.0095, h * 0.42), (0.011 + 0.006 * (i % 2), 0, 0), (0, 0, 0.05)) for i in range(6)], BLACK()))
    return kit.join(o, name)


def load(rnd, protos, tall=1.2, wrapped=False, pal=None, missing=0.12, at=(0, 0, 0)):
    """Goods on a pallet: mixed cartons, or one kind of carton under film."""
    if wrapped:
        out = [inst(pal)] if pal else []; z = 0.146 if pal else 0.0; tone = rnd.randrange(4); nx, ny, h = rnd.choice([(3, 2, 0.3), (2, 2, 0.4), (4, 3, 0.24), (2, 3, 0.33)]); w, d = 1.14 / nx, 0.96 / ny; key = f"load{nx}{ny}{tone}"
        if key not in protos: protos[key] = under(carton(w - 0.012, d - 0.012, h - 0.01, tone, True, frost=0.3))
        n = max(1, int((tall - z) / h)); out += [inst(protos[key], (-0.57 + (i + 0.5) * w + rnd.uniform(-0.008, 0.008), -0.48 + (j + 0.5) * d + rnd.uniform(-0.008, 0.008), z + k * h), rnd.uniform(-1, 1)) for k in range(n) for i in range(nx) for j in range(ny)]; out += film_over(1.18, 1.0, z - 0.02, z + n * h + 0.01, rnd.random() * 9, thin=True)
    else: out = mixed(rnd.randrange(10 ** 6), tall + 0.1, missing * 2, rnd.random() < 0.5, 0.45, pal)
    for o in out: o.location += kit.Vector(at)
    return out


def film_over(w, d, z0, z1, seed=0, at=(0, 0), thin=False):
    """Stretch wrap around a stack: what is inside shows through, folds and frost catch the light."""
    name = "wrap_thin" if thin else "wrap"
    if name not in M:
        m = kit.paint(name, rgb("#9db0ba")); p, t = kit.principled(m), Tree(m); pos = t.node("NewGeometry", 0); m["ao"] = 0.1 if thin else 0.35; k = 0.55 if thin else 1.0; dark, light = ((0.36, 0.42, 0.46, 1), (0.52, 0.59, 0.63, 1)) if thin else ((0.25, 0.32, 0.36, 1), (0.47, 0.55, 0.6, 1))
        fold = t.noise(t.node("Mapping", Vector=pos, Rotation=(0.55, 0.4, 0), Scale=(1.3, 1.3, 9)), 3.4, 4.0, 0.62); rime_ = t.noise(pos, 7.0, 6.0, 0.72)
        t.put(p.inputs["Alpha"], t.math("ADD", 0.17 * k, t.math("ADD", t.mul(t.ramp(fold, 0.52, 0.72), 0.36 * k), t.mul(t.ramp(rime_, 0.55, 0.75), 0.42 * k)), True)); t.put(p.inputs["Base Color"], t.mix(t.ramp(rime_, 0.5, 0.75), dark, light)); M[name] = m
    m, n3 = M[name], kit.noise3; x, y = at; puff = lambda u, v, k: 0.012 + 0.016 * n3(u * 4 + seed + k, v * 5, k) * math.sin(PI * min(1, 4 * u, 4 * (1 - u)) / 2); up = lambda v: z0 + (z1 - z0) * v
    return [kit.grid(lambda u, v: (x - w / 2 + w * u, y - d / 2 - puff(u, v, 1), up(v)), 24, 24, 0, m), kit.grid(lambda u, v: (x + w / 2 + puff(u, v, 2), y - d / 2 + d * u, up(v)), 24, 24, 0, m), kit.grid(lambda u, v: (x + w / 2 - w * u, y + d / 2 + puff(u, v, 3), up(v)), 24, 24, 0, m), kit.grid(lambda u, v: (x - w / 2 + w * u, y - d / 2 + d * v, z1 + 0.01 + 0.012 * n3(u * 5, v * 5 + seed)), 16, 16, 0, m)]


def under(o):
    """Goods that lie close under film: the film would count as shade on all of them."""
    for slot in o.material_slots:
        name = slot.material.name + "_under"
        if name not in M: m = M[name] = slot.material.copy(); m.name = name; m["ao"] = 0.12; m["gb"] = 0
        slot.material = M[name]
    return o


def cell(lit=0, seed=0, film=False):
    """A cell, 0.56 x 0.45 x 0.31 m: ribbed case, ochre cap, a round plug, a number by hand. `lit` of its four small lamps burn."""
    rnd = random.Random(seed); case = skin("cell_case", "#66727a", 0.15, 0.3, frost=0.3, wear=0.5, grime=0.35); cap = skin("cell_cap", "#96652a", 0.05, 0.25, frost=0.35, wear=0.6, grime=0.4); bk = BLACK(); hot, off = lamp("amber", "#ffab3d"), skin("cell_off", "#2e2b28", vary=0.1); brass = skin("copper", "#a06a45", 0.8, vary=0.3)
    o = [box((0.55, 0.44, 0.25), (0, 0, 0), bevel=0.02, mat=case), box((0.565, 0.455, 0.055), (0, 0, 0.225), bevel=0.018, mat=cap), box((0.565, 0.455, 0.03), (0, 0, 0.0), bevel=0.012, mat=bk)]
    o += [bar((0.02, 0.014, 0.17), (x, -0.224, 0.045), mat=case) for x in (-0.245, 0.245)] + [bar((0.014, 0.022, 0.17), (0.279, y, 0.045), mat=case) for y in (-0.17, -0.1, -0.03, 0.04, 0.11, 0.18)]
    # The plug on the right, a hollow grip in the middle, tape with a number on the left.
    o += [cyl(0.05, 0.016, (0.165, -0.218, 0.13), (90, 0, 0), bevel=0.003, seg=18, mat=brass), cyl(0.034, 0.03, (0.165, -0.222, 0.13), (90, 0, 0), bevel=0.004, seg=14, mat=bk), box((0.15, 0.008, 0.036), (0.0, -0.2215, 0.165), bevel=0.003, mat=kit.paint("void", rgb("#1d2023"), vary=0))]
    o += [bar((0.13, 0.004, 0.08), (-0.145, -0.2225, 0.045), (0, rnd.uniform(-7, 7), 0), WHITE()), text(f"{rnd.randint(2, 98)}", 0.085, (-0.145 + rnd.uniform(-0.01, 0.01), -0.2265, 0.085), skin("ink", "#2b2a2a"), (90, rnd.uniform(-14, 14), 0), 1.2)]
    o += [cyl(0.0105, 0.006, (-0.045 + i * 0.03, -0.2225, 0.09), (90, 0, 0), bevel=0, seg=8, mat=hot if i < lit else off) for i in range(4)]
    o += [pipe([(-0.13, -0.05, 0.28), (-0.13, -0.05, 0.325), (0.13, -0.05, 0.325), (0.13, -0.05, 0.28)], 0.013, bk)] + [cyl(0.032, 0.02, (x, 0.13, 0.28), seg=12, bevel=0.004, mat=brass) for x in (-0.17, 0.17)]
    o = kit.join(o, "cell"); return under(o) if film else o


def cells(seed, layers, wrapped=True, gone=0, cabled=False):
    """Charge on a pallet, four cells to a layer."""
    rnd = random.Random(seed); out = [inst(pallet(0.6))]; kinds = [cell(n, k, wrapped) for k, n in enumerate((4, 2, 0, 0, 0, 0, 0))]; ply = skin("sheet_board", "#8a6d4a", frost=0.3, grime=0.4); strap = skin("strap", "#23272a", vary=0.1); z = 0.146; spots = [(x, y) for y in (0.235, -0.235) for x in (-0.288, 0.288)]
    for k in range(layers):
        for i, (x, y) in enumerate(spots):
            if k == layers - 1 and i >= 4 - gone: continue
            out.append(inst(rnd.choice(kinds), (x + rnd.uniform(-0.006, 0.006), y + rnd.uniform(-0.006, 0.006), z), rnd.uniform(-0.8, 0.8)))
        z += 0.312
        if k < layers - 1: out.append(bar((1.16, 0.94, 0.012), (0, 0, z - 0.006), mat=ply)); z += 0.008
    top = z - 0.02
    for k in range(layers - 1):      # Plugs joined from layer to layer.
        for x in (-0.123, 0.453):
            if rnd.random() < (0.3 if wrapped else 0.6): b = 0.146 + k * 0.32 + 0.13; out.append(pipe([(x, -0.47, b), (x + 0.01, -0.53, b + 0.01), (x + rnd.uniform(0.04, 0.09), -0.55, b + 0.12), (x + 0.01, -0.53, b + 0.3), (x, -0.47, b + 0.32)], 0.011, skin("jump_red", "#7a2f24", dust=0.2) if rnd.random() < 0.4 else BLACK()))
    if gone: out += [pipe([(x, -0.49, 0.5), (x + 0.02, -0.53, 0.2), (x + 0.06, -0.62, 0.012), (x + 0.3, -0.7, 0.01), (x + 0.38, -0.86, 0.01)], 0.009, strap, seg=4) for x in (-0.19, 0.39)]
    elif not cabled:
        for x in (-0.19, 0.39): out += [bar((0.032, 0.006, top - 0.12), (x, -0.475, 0.13), mat=strap), bar((0.032, 0.95, 0.006), (x, 0, top + 0.045), mat=strap)]
    if wrapped:
        out += film_over(1.17, 0.96, 0.13, top + 0.03, seed, thin=True); out += [bar((0.3, 0.004, 0.2), (-0.32, -0.505, top - 0.36), (0, rnd.uniform(-4, 4), 0), WHITE()), homeward.mark(0.13, (-0.38, -0.511, top - 0.25), (90, 0, 0), skin("mark_ochre", "#8a5a22"))] + [bar((0.09, 0.004, 0.014), (-0.24, -0.509, top - 0.24 - j * 0.03), mat=BLACK()) for j in range(4)]
    if cabled:
        q = lambda a, b, c: pipe([a, (a[0], a[1] - 0.1, a[2] + 0.04), (b[0], -0.56, (a[2] + b[2]) / 2), b, c], 0.014, skin("jump_red", "#7a2f24", dust=0.2) if a[0] < 0 else BLACK())
        out += [q((x, -0.1, top + 0.03), (x * 1.2 + 0.1, -0.56, 0.5), (x + 0.25, -0.62, 0.03)) for x in (-0.46, -0.12, 0.12, 0.46)] + [box((0.34, 0.24, 0.2), (0.22, 0.14, top + 0.02), (0, 0, 14), 0.02, YELLOW()), bar((0.2, 0.01, 0.06), (0.25, 0.018, top + 0.1), (0, 0, 14), lamp("amber", "#ffab3d")), pipe([(0.2, 0.2, top + 0.2), (0.0, 0.3, top + 0.3), (-0.25, 0.15, top + 0.05)], 0.014, BLACK())]
    out.append(icicles(-0.55, 0.55, -0.47, 0.13, 12, rnd, 0.1)); return out


LAYOUTS = ([(0, 0, 0.57, 0.48), (0.57, 0, 0.57, 0.48), (0, 0.48, 0.38, 0.48), (0.38, 0.48, 0.38, 0.48), (0.76, 0.48, 0.38, 0.48)], [(0, 0, 0.38, 0.96), (0.38, 0, 0.76, 0.42), (0.38, 0.42, 0.38, 0.54), (0.76, 0.42, 0.38, 0.54)],
           [(0, 0, 0.74, 0.5), (0.74, 0, 0.4, 0.5), (0, 0.5, 0.4, 0.46), (0.4, 0.5, 0.74, 0.46)], [(0, 0, 0.285, 0.32), (0.285, 0, 0.57, 0.32), (0.855, 0, 0.285, 0.64), (0, 0.32, 0.855, 0.32), (0, 0.64, 0.57, 0.32), (0.57, 0.64, 0.57, 0.32)])
SHADES = KRAFT + ("#8d8c84", "#4d5b52", "#5a636b")      # Kraft, and now and then a printed one.

def mixed(seed, tall, gone=0.0, tied=True, frost=0.5, pal="own"):
    """What one address ordered: cartons of every size, layer on layer, tied down with band."""
    rnd = random.Random(seed); pal = pallet(0.6) if pal == "own" else pal; out = [inst(pal)] if pal else []; z, last = 0.146 if pal else 0.0, None
    while z < tall - 0.12:
        plan = rnd.choice([q for q in LAYOUTS if q is not last]); last = plan; h = rnd.choice((0.22, 0.27, 0.33, 0.4)); h = min(h, max(0.2, tall - z)); final = z + h >= tall - 0.12
        for x, y, w, d in plan:
            if final and rnd.random() < gone: continue
            split = h > 0.3 and rnd.random() < 0.35; tone = rnd.choices(range(7), (5, 5, 4, 4, 1.4, 1, 1))[0]
            for j in range(2 if split else 1): hh = h / (2 if split else 1); c = parcel(w - 0.012, d - 0.012, hh - 0.005, tone if not j else rnd.randrange(4), rnd.random() < 0.6, frost, rnd); out.append(inst(c, (x + w / 2 - 0.57 + rnd.uniform(-0.012, 0.012), y + d / 2 - 0.48 + rnd.uniform(-0.012, 0.012), z + j * hh), rnd.uniform(-1.6, 1.6))); kit.drop(c)
        z += h
    band = skin("strap", "#23272a", vary=0.1)
    if tied: out += [bar((0.026, 0.005, z - 0.13), (x, -0.497, 0.13), mat=band) for x in (-0.33, 0.21)] + [bar((0.005, 0.026, z - 0.13), (0.587, 0.06, 0.13), mat=band)]
    out.append(icicles(-0.55, 0.55, -0.49, 0.13, 10, rnd, 0.1)); return out


def parcel(w, d, h, tone, label, frost, rnd):
    """A carton with a history: tape torn half off, a wet corner, a mark or a second address."""
    if tone < 4: c = [carton(w, d, h, tone, label, frost=frost)]
    else: m = skin(f"print{tone}{frost}", SHADES[tone], frost=frost, grime=0.45, wet=0.4, vary=0.2); c = [box((w, d, h), bevel=0.008, mat=m), bar((w + 0.004, 0.05, 0.003), (0, 0, h), mat=skin("tape", "#a58a5c")), bar((w * 0.6, 0.003, h * 0.16), (0, -d / 2 - 0.001, h * 0.55), mat=skin("print_dark", "#33383a", vary=0.2))]
    if rnd.random() < 0.3: c.append(homeward.mark(min(0.15, h * 0.5), (-w * 0.26, -d / 2 - 0.003, h * 0.55), (90, 0, 0), skin("print_dark", "#33383a", vary=0.2)))
    if rnd.random() < 0.3: c.append(bar((min(w * 0.6, 0.24), 0.003, 0.05), (rnd.uniform(-0.1, 0.1) * w, -d / 2 - 0.003, h * rnd.uniform(0.2, 0.7)), (0, rnd.uniform(-14, 14), 0), skin("return_tape", "#8c2f22", grime=0.3, vary=0.2)))
    return kit.join(c, "parcel")


def crated(seed):
    """Totes with their lids on, two left open, a band around the lot."""
    rnd = random.Random(seed); a, a2, b = tote(name="tp", frost=0.5), tote("#46525a", "#6d6a5c", frost=0.55, name="tr"), tote("#3d4a50", open_=True, frost=0.5, name="tq"); small = cartons(0.45); one = cell(4, 9); o = [inst(pallet(0.6))]
    for k in range(4):
        for i, (x, y) in enumerate(((-0.31, 0.24), (0.31, 0.24), (-0.31, -0.24), (0.31, -0.24))):
            if k == 3 and i == 1: continue
            top = k == 3 or (k == 2 and i == 1); kind = b if top and i in (1, 2) else rnd.choice((a, a, a2)); z = 0.146 + k * 0.305; o.append(inst(kind, (x, y, z), rnd.uniform(-2.5, 2.5)))
            if kind is b: o += [inst(small[2], (x - 0.1, y, z + 0.06), 12, 0.9), inst(small[5], (x + 0.14, y + 0.02, z + 0.03), -20, 0.85)] if i == 2 else [inst(one, (x, y, z + 0.06), 0, 0.82)]
    o += [bar((0.03, 0.006, 1.2), (x, -0.462, 0.14), mat=skin("strap", "#23272a", vary=0.1)) for x in (-0.18, 0.44)]; o.append(icicles(-0.55, 0.55, -0.46, 0.13, 10, rnd, 0.1)); return o


def taken():
    """What was at somebody's place this morning: a refrigerator, a stove, a chair, a television. Tagged and strapped."""
    rnd = random.Random(71); white = skin("enamel_white", "#a7aba4", 0.05, streaks=0.35, grime=0.5, rust=0.25, wear=0.4, frost=0.2, vary=0.1); bk, st = BLACK(), STEEL(); o = [inst(pallet(0.6))]; tag = skin("return_tape", "#8c2f22", grime=0.3, vary=0.2)
    o += [box((0.6, 0.6, 1.62), (-0.26, 0.14, 0.146), bevel=0.035, mat=white), bar((0.565, 0.012, 0.012), (-0.26, -0.163, 1.24), mat=bk), box((0.026, 0.035, 0.36), (-0.49, -0.175, 0.82), bevel=0.01, mat=st), box((0.026, 0.035, 0.2), (-0.49, -0.175, 1.32), bevel=0.01, mat=st)]
    for x, z, c, w in ((-0.2, 1.5, "#9a7b3a", 0.09), (-0.32, 1.42, "#547084", 0.08), (-0.12, 1.02, "#a09b8c", 0.14), (-0.3, 0.96, "#8a5a4a", 0.1), (-0.1, 1.45, "#5d7a55", 0.06)): o.append(bar((w, 0.004, w * 1.2), (x, -0.164, z), (0, rnd.uniform(-9, 9), 0), skin("note" + c, c, vary=0.3)))
    for id, at, rz, h, dirt in (("electric_stove", (0.33, 0.2, 0.146), 0, 0.92, dict(rust=0.35, grime=0.6)), ("Television_01", (0.33, 0.16, 1.075), 14, 0.42, dict(dust=0.4, grime=0.5)), ("painted_wooden_chair_01", (0.3, -0.2, 0.2), 200, 0.82, dict(grime=0.4, wear=0.4))):
        a = kit.ph_model(id); kit.place(a, at, (0, 0, rz), height=h); kit.weather(a, **dirt); hoar_all(a, 0.25); o.append(a)
    band = skin("strap", "#23272a", vary=0.1); path = [(-0.565, 0.45), (-0.572, -0.17), (0.045, -0.178), (0.1, -0.46), (0.52, -0.46), (0.66, -0.1), (0.66, 0.46)]
    for z in (0.62, 1.0): o += [bar((math.dist(a, b), 0.006, 0.035), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z), (0, 0, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))), band) for a, b in zip(path, path[1:])]
    o += [bar((0.035, 0.62, 0.006), (-0.36, 0.14, 1.768), mat=band)]
    o += [bar((0.19, 0.004, 0.13), (-0.12, -0.17, 0.62), (0, 5, 0), WHITE()), homeward.mark(0.08, (-0.16, -0.176, 0.685), (90, 0, 0), skin("mark_ochre", "#8a5a22")), bar((0.2, 0.004, 0.05), (-0.26, -0.168, 1.62), (0, -4, 0), tag), bar((0.12, 0.004, 0.17), (0.42, -0.49, 0.78), (0, 7, 0), WHITE())]
    o.append(pipe([(-0.5, 0.42, 0.4), (-0.6, 0.3, 0.3), (-0.58, -0.2, 0.17), (-0.4, -0.52, 0.12), (-0.2, -0.58, 0.02)], 0.012, bk)); return o


# ---------------------------------------------------------------- racks

LEVELS = (0.12, 1.72, 3.32, 4.92, 6.52)

def rack_frame(tall=8.0, length=6.0, sag=None, slots=True, deep=1.06):
    up = skin("upright", "#46606c", 0.2, 0.4, wear=0.7, rust=0.35, grime=0.4, frost=0.35); beam = skin("beam", "#8f4d2b", 0.1, 0.3, wear=0.7, rust=0.45, grime=0.6, frost=0.5)
    mesh = skin("deck", "#4a5054", 0.6, frost=0.75); o = []; bays = round(length / 3); xs = [-length / 2 + 0.05 + i * (length - 0.1) / bays for i in range(bays + 1)]
    for x in xs:
        for y in (-deep / 2 + 0.04, deep / 2 - 0.04):
            o.append(bar((0.09, 0.07, tall), (x, y, 0), mat=up)); o.append(bar((0.16, 0.14, 0.012), (x, y, 0), mat=up))
        for k in range(int(tall / 0.8)):
            a, b = (-1, 1) if k % 2 else (1, -1); d = deep / 2 - 0.06; o.append(pipe([(x, a * d, k * 0.8 + 0.1), (x, b * d, k * 0.8 + 0.85)], 0.014, up, False, seg=4))
        o.append(box((0.13, 0.05, 0.42), (x, -deep / 2 - 0.02, 0), bevel=0.012, mat=YELLOW()))
        if slots: o.append(quads([((x - 0.012, -deep / 2 + 0.004, 0.5 + k * 0.1), (0.024, 0, 0), (0, 0, 0.045)) for k in range(int((tall - 0.5) / 0.1))], BLACK()))
        if slots: o.append(quads([((x + 0.046, y - 0.012, 0.5 + k * 0.1), (0, 0.024, 0), (0, 0, 0.045)) for y in (-deep / 2 + 0.04, deep / 2 - 0.04) for k in range(int((tall - 0.5) / 0.1))], BLACK()))
    for b in range(bays):
        x = (xs[b] + xs[b + 1]) / 2; w = xs[b + 1] - xs[b] - 0.09
        for k, z in enumerate(LEVELS):
            if z > tall or (z < 0.2): continue
            tilt = sag[1] if sag and sag[0] == (b, k) else 0
            for y in (-deep / 2 + 0.02, deep / 2 - 0.02): o.append(bar((w, 0.05, 0.12), (x, y, z - 0.12 - abs(tilt) * 0.022 * w / 2 * 0), (0, tilt if y < 0 else 0, 0), mat=beam))
            o.append(quads([((x - w / 2 + w * t, -deep / 2 - 0.0065, z - 0.09), (0.11, 0, 0), (0, 0, 0.055)) for t in (0.12, 0.45, 0.8) if not tilt] or [((x, 0, z), (0.01, 0, 0), (0, 0.01, 0))], WHITE()))
            for i in range(15): o.append(bar((0.012, deep - 0.1, 0.012), (x - w / 2 + (i + 0.5) * w / 15, 0, z - 0.02), mat=mesh))
            for j in range(4): o.append(bar((w, 0.012, 0.012), (x, -deep / 2 + 0.14 + j * 0.26, z - 0.03), mat=mesh))
    return kit.join(o, "rack")


def rack(seed, fill, picks=False, broken=False):
    """`fill` is the weight of (pallets, wrapped, totes, loose, nothing)."""
    rnd = random.Random(seed); sag = ((1, 2), 7) if broken else None; out = [rack_frame(sag=sag)]
    P, small, pal, box1, box2 = {}, cartons(), pallet(), tote(), tote("#3d4a50", open_=True, name="tote2")
    for b, x in enumerate((-1.48, 1.48)):
        for k, z in enumerate(LEVELS):
            what = rnd.choices(("pallets", "wrapped", "totes", "loose", "nothing"), fill)[0]
            if broken and (b, k) == (1, 2): what = "slid"
            if what in ("pallets", "wrapped"):
                for dx in (-0.7, 0.7):
                    if rnd.random() < 0.12: continue
                    out += load(rnd, P, rnd.uniform(0.75, 1.32), what == "wrapped" or rnd.random() < 0.25, pal, at=(x + dx + rnd.uniform(-0.04, 0.04), rnd.uniform(-0.03, 0.03), z))
            elif what == "totes":
                for i in range(4):
                    for y in (-0.25, 0.25):
                        for h in range(rnd.choice((0, 1, 2, 3))): out.append(inst(rnd.choice((box1, box1, box2)), (x - 1.02 + i * 0.68, y, z + h * 0.31), rnd.uniform(-3, 3)))
            elif what == "loose":
                for i in range(5):
                    if rnd.random() < 0.25: continue
                    a = rnd.choice(small); at = (x - 1.12 + i * 0.56, rnd.uniform(-0.2, 0.1), z); out.append(inst(a, at, rnd.uniform(-9, 9)))
                    if rnd.random() < 0.45: out.append(inst(small[2], (at[0], at[1], z + a.dimensions.z + 0.002), rnd.uniform(-40, 40)))
            elif what == "slid":
                for i in range(6): out.append(inst(rnd.choice(small), (x + 0.2 + rnd.uniform(-0.5, 0.9), rnd.uniform(-0.3, 0.2), z - 0.05 + 0.1 * i), rnd.uniform(-60, 60), rx=rnd.uniform(-20, 20), ry=rnd.uniform(0, 30)))
            if z > 0.2 and rnd.random() < 0.85: out.append(icicles(x - 1.35, x + 1.35, -0.53, z - 0.11, rnd.randint(8, 34), rnd, 0.42))
    if picks:
        amber, dead = lamp("amber", "#ffab3d"), DARK()
        for z in LEVELS[1:3]:
            for x in (-2.4, -1.5, -0.6, 0.6, 1.5, 2.4): out.append(box((0.16, 0.03, 0.06), (x, -0.555, z - 0.1), bevel=0.008, mat=dead)); out.append(bar((0.1, 0.01, 0.03), (x, -0.572, z - 0.085), mat=amber if rnd.random() < 0.5 else dead))
    if broken:
        for i in range(7): out.append(inst(rnd.choice(small), (rnd.uniform(0.4, 2.8), -0.62 - rnd.random() * 0.25, 0.02), rnd.uniform(0, 360), rx=rnd.choice((0, 0, 90, 12))))
    return out


def fallen(seed, dead=True):
    """One bay on its face, along x."""
    rnd = random.Random(seed); f = rack_frame(6.7, 3.0, slots=False)
    from mathutils import Matrix
    f.data.transform(Matrix(((0, 0, 1, -3.35), (1, 0, 0, 0), (0, 1, 0, 0.53), (0, 0, 0, 1))))
    bm = kit.bmesh.new(); bm.from_mesh(f.data); kit.bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 1.2], cuts=9, use_grid_fill=True); bm.to_mesh(f.data); bm.free()
    for v in f.data.vertices: v.co.z *= 0.72 + 0.3 * math.sin(v.co.x * 0.7 + seed); v.co.y += 0.16 * math.sin(v.co.x * 0.9 + seed)
    kit.dent(f, 0.12, 0.8, seed); out = [f]; small, box1, pal = cartons(0.6), tote(), pallet()
    for i in range(95):
        x, y = rnd.uniform(-3.1, 3.2), max(-1.4, min(1.4, rnd.gauss(-0.15, 0.62))); h = max(0, 0.95 - abs(y) * 0.75 - abs(x) * 0.12) * rnd.random() ** 0.7
        out.append(inst(rnd.choice(small + [box1]), (x, y, h), rnd.uniform(0, 360), rx=rnd.choice((0, rnd.uniform(-40, 40), 90)), ry=rnd.uniform(-25, 25)))
    out += [inst(pal, (-1.9, 0.55, 0.55), 20, rx=35, ry=12), inst(pal, (1.7, -0.9, 0.1), 60, rx=-24)]
    out += load(rnd, {}, 0.8, True, None, at=(0.6, 0.2, 0.62))
    paper = skin("paper", "#a09b8c", frost=0.3)
    out.append(quads([((rnd.uniform(-3.3, 3.3), rnd.uniform(-1.45, 1.3), 0.012), (0.15 * math.cos(a), 0.15 * math.sin(a), 0.01), (-0.2 * math.sin(a), 0.2 * math.cos(a), 0)) for a in [rnd.uniform(0, 6) for _ in range(26)]], paper))
    if dead: out.append(box((0.3, 0.08, 0.05), (1.4, -0.65, 0.68), (10, 20, 30), mat=lamp("amber", "#ffab3d")))
    return out


def racks():
    s = kit.Sheet("art/props/fulfilment_racks", quality=80, relief_quality=85)
    for i, (seed, fill, picks, broken) in enumerate([(1, (5, 3, 2, 1, 0.4), False, False), (12, (5, 3, 2, 1, 0.4), False, False), (3, (1.4, 0.6, 3, 1, 4.5), True, False), (27, (2, 0.8, 3, 1.5, 3), True, False), (5, (3, 2, 1, 2, 2), False, True), (36, (3, 2, 1, 2, 2), False, True)]):
        o = rack(seed, fill, picks, broken); s.still(f"rack_{i + 1}", o, turn=-90 if i % 2 else 0); kit.drop(*o)
    for i in (1, 2): o = fallen(i * 7, i == 2); s.still(f"rack_fallen_{i}", o, turn=-90 if i == 2 else 0); kit.drop(*o)
    s.save()


def shelves():
    s = kit.Sheet("art/props/fulfilment_shelves", relief_quality=90)
    for i, (seed, broken) in enumerate(((5, False), (10, False), (23, True), (31, True))): o = shelf(seed, broken); s.still(f"fulfilment_shelf_{i + 1}", o, turn=-90 if i % 2 else 0); kit.drop(*o)
    s.save()


def bin_(color, n):
    """An open picking bin with a low front."""
    m = skin("bin" + color, color, frost=0.2, grime=0.45, wear=0.4, vary=0.15); o = [bar((0.2, 0.3, 0.012), mat=m), bar((0.012, 0.3, 0.15), (-0.094, 0, 0), mat=m), bar((0.012, 0.3, 0.15), (0.094, 0, 0), mat=m), bar((0.2, 0.012, 0.16), (0, 0.144, 0), mat=m), bar((0.2, 0.012, 0.075), (0, -0.144, 0), mat=m), bar((0.09, 0.004, 0.035), (0, -0.152, 0.02), mat=WHITE())]
    rnd = random.Random(n); return kit.join(o + [box((rnd.uniform(0.05, 0.1), rnd.uniform(0.05, 0.1), rnd.uniform(0.05, 0.12)), (rnd.uniform(-0.05, 0.05), rnd.uniform(-0.1, 0.1), 0.012), (0, 0, rnd.uniform(0, 90)), 0.004, rnd.choice((WHITE(), STEEL(), skin("tape", "#a58a5c"), BLACK()))) for _ in range(7)], "bin")


def shelf(seed, broken=False):
    """Pick shelves that a person can see over, 3 m."""
    rnd = random.Random(seed); st = skin("shelf", "#5b6468", 0.4, 0.4, wear=0.5, grime=0.55, rust=0.35, frost=0.15); o = []; small, a, a2, b = cartons(0.3), tote(), tote("#46525a", "#6d6a5c", name="tr"), tote("#3d4a50", open_=True, name="tote2"); bins = [bin_(c, i) for i, c in enumerate(("#8a6a2c", "#3f5a68", "#8a6a2c"))]; flat = box((0.62, 0.5, 0.02), bevel=0.003, mat=skin("kraft_flat", "#7b6046", frost=0.25, grime=0.4, vary=0.3))
    for x in (-1.46, 0, 1.46):
        for y in (-0.4, 0.4): o += [bar((0.045, 0.045, 2.2), (x, y, 0), mat=st), bar((0.09, 0.09, 0.01), (x, y, 0), mat=st)]
        for z in (0.45, 1.1, 1.75): o.append(pipe([(x, -0.4, z - 0.28), (x, 0.4, z + 0.28)], 0.008, st, False, seg=4))
    for k, z in enumerate((0.15, 0.78, 1.41, 2.04)):
        tip = 9 if broken and k == 2 else 0; deck = [box((1.47, 0.86, 0.03), (s * 0.74, 0, 0), bevel=0.004, mat=skin("shelf_top", "#5b6468", 0.4, 0.4, wear=0.5, grime=0.5, rust=0.35, frost=0.75) if k == 3 else st) for s in (-1, 1)] + [bar((1.44, 0.012, 0.055), (s * 0.74, -0.432, -0.02), mat=st) for s in (-1, 1)] + [bar((0.1, 0.006, 0.036), (s * 0.74 + q, -0.441, -0.012), mat=WHITE()) for s in (-1, 1) for q in (-0.5, -0.1, 0.35)]
        for i, d in enumerate(deck):
            d.location = (0, 0, z)
            if tip and d.dimensions.x > 0.05 and max(v.co.x for v in d.data.vertices) > 0.2: d.rotation_euler = (0, math.radians(tip), 0); d.location = (0, 0, z + 0.02)
        o += deck; drop_ = lambda x: -math.tan(math.radians(tip)) * max(0, x) if tip else 0
        if k == 3:      # The top collects what nobody put back.
            spots = rnd.sample((-0.95, 0.0, 0.95), 3); full = rnd.choice((2, 3, 3)); w = lambda q: rnd.uniform(-q, q)
            for q in range(rnd.randint(2, 6)): o.append(inst(flat, (spots[0] * 0.95 + w(0.1), w(0.06), z + 0.032 + q * 0.021), w(9)))
            o.append(inst(rnd.choice((a, a2, b)), (spots[1] + w(0.12), w(0.1), z + 0.035), w(14) + 90 * (rnd.random() < 0.4)))
            if full == 3: o += [inst(small[rnd.randrange(6)], (spots[2] + w(0.2), w(0.1), z + 0.035), w(40)), inst(small[2], (spots[2] + 0.3, w(0.2), z + 0.035), w(60))]
            continue
        way = rnd.choice(("bins", "goods", "goods", "mixed")) if k else "goods"; x = -1.3
        while x < 1.35:
            if way == "bins" or (way == "mixed" and x < 0):
                if abs(x) > 0.1 and rnd.random() < 0.9: o.append(inst(bins[rnd.randrange(3) if rnd.random() < 0.3 else k % 3], (x, -0.24, z + 0.032 + drop_(x)), rnd.uniform(-3, 3), ry=tip if x > 0 else 0))
                x += 0.215; continue
            w = 0.5
            if rnd.random() < 0.84:
                c = rnd.choice((a, a2, b, small[0], small[1], small[3], small[4], small[5], small[2])); turn = 90 * (rnd.random() < 0.3); w = c.dimensions.y if turn else c.dimensions.x
                if x + w < 1.45: o.append(inst(c, (x + w / 2 - 0.1, rnd.uniform(-0.14, 0.02), z + 0.032 + drop_(x + w / 2)), rnd.uniform(-6, 6) + turn, ry=tip if x > 0 else 0)); o += [inst(small[2], (x + w / 2 - 0.1, -0.08, z + 0.034 + c.dimensions.z + drop_(x + w / 2)), rnd.uniform(-40, 40))] if c.dimensions.z < 0.3 and rnd.random() < 0.4 else []
            x += w + rnd.uniform(0.02, 0.16)
        if k: o.append(icicles(-1.4, 1.4, -0.43, z - 0.01, rnd.randint(5, 12), rnd, 0.13))
    if broken: o += [inst(small[i], (rnd.uniform(0.3, 1.5), rnd.uniform(-0.85, -0.6), 0), rnd.uniform(0, 90), rx=rnd.choice((0, 90))) for i in (0, 2, 5)] + [inst(bins[0], (0.7, -0.75, 0.1), 40, rx=95)]
    for y in (-0.4, 0.4): o.append(pipe([(1.485, y, 0.2), (1.485, -y, 2.0)], 0.01, st, False, seg=4))
    return o


# ---------------------------------------------------------------- walls

HIGH = 5.0

def panels(x0, x1, z0, z1, seed=0, torn=False):
    """Cold store panels a metre wide, with a painted band."""
    skinm = skin("panel", "#79848a", 0.1, 0.5, streaks=0.6, grime=0.6, wet=0.4, frost=0.12, vary=0.08); band = skin("band", "#36525e", 0.1, grime=0.4, wear=0.5, streaks=0.3); o = []; rnd = random.Random(seed)
    n = max(1, round(x1 - x0)); w = (x1 - x0) / n
    for i in range(n):
        x = x0 + (i + 0.5) * w
        o.append(box((w - 0.004, 0.42, z1 - z0), (x, 0.27, z0), bevel=0.014, mat=skinm))
        if z0 < 2.35 and z1 > 2.7: o.append(bar((w - 0.03, 0.006, 0.3), (x, 0.0575, 2.4), mat=band))
        for z in (z0 + 0.25, (z0 + z1) / 2, z1 - 0.25):
            for dx in (-0.4, 0.4): o.append(cyl(0.014, 0.012, (x + dx * w, 0.062, z), (90, 0, 0), bevel=0, seg=8, mat=STEEL()))
    return o


def plain(seed=0, x0=-3.0, x1=3.0, z0=0.28, runs=True):
    rnd = random.Random(seed); w = x1 - x0; m = (x0 + x1) / 2; kerb = skin("kerb", "#6b6b66", 0, 0.4, grime=0.5, frost=0.3, vary=0.2)
    o = panels(x0, x1, z0, HIGH - 0.1, seed)
    if z0 < 0.5: o.append(bar((w, 0.5, 0.28), (m, 0.25, 0), mat=kerb))
    o.append(bar((w, 0.5, 0.1), (m, 0.25, HIGH - 0.1), mat=skin("cap", "#444b4f", 0.4, frost=0.5, rust=0.3)))
    if z0 < 0.5:
        o.append(bar((w, 0.045, 0.16), (m, -0.005, 0.72), mat=YELLOW()))
        for i in range(int(w)): o.append(bar((0.06, 0.06, 0.24), (x0 + i + 0.5, 0.035, 0.68), mat=STEEL()))
    if runs:
        cold = skin("lagging", "#96a4aa", 0, grime=0.3, frost=0.8, vary=0.3); tray = STEEL(); wire = [BLACK(), skin("wire_a", "#5a3a2c"), skin("wire_b", "#38505a")]
        o.append(pipe([(x0, -0.03, 3.55), (x1, -0.03, 3.55)], 0.075, cold, False, seg=14)); o.append(pipe([(x0, -0.0, 3.32), (x1, -0.0, 3.32)], 0.04, STEEL(), False, seg=10))
        o.append(bar((w, 0.24, 0.012), (m, -0.06, 4.18), mat=tray)); o.append(bar((w, 0.012, 0.07), (m, -0.18, 4.18), mat=tray))
        for i in range(5): o.append(pipe([(x0, -0.13 + i * 0.045, 4.22), (x0 + w * 0.3, -0.13 + i * 0.045, 4.215 + 0.02 * (i % 2)), (x0 + w * 0.7, -0.12 + i * 0.043, 4.225), (x1, -0.13 + i * 0.045, 4.22)], 0.016, wire[i % 3], seg=6))
        k = x0 + 0.75
        while k < x1: o += [bar((0.05, 0.26, 0.05), (k, -0.06, 4.13), mat=tray), box((0.06, 0.2, 0.2), (k, -0.01, 3.46), bevel=0.01, mat=tray)]; k += 1.5
        o.append(icicles(x0 + 0.1, x1 - 0.1, -0.05, 3.49, int(w * 4), rnd, 0.3))
    return o


def doorway(seed):
    rnd = random.Random(seed); o = plain(seed, -3, -1.12, runs=False) + plain(seed + 1, 1.12, 3, runs=False) + panels(-1.12, 1.12, 3.1, HIGH - 0.1)
    o.append(bar((2.24, 0.5, 0.1), (0, 0.25, HIGH - 0.1), mat=skin("cap", "#444b4f")))
    for s in (-1, 1): o.append(chevrons(0.2, 3.0, (s * 1.08, -0.04, 0))); o.append(box((0.14, 0.52, 3.0), (s * 1.07, 0.24, 0), bevel=0.01, mat=DARK()))
    o.append(box((2.4, 0.56, 0.24), (0, 0.23, 2.92), bevel=0.012, mat=DARK()))
    o.append(box((1.0, 0.14, 0.2), (0, -0.1, 3.22), bevel=0.02, mat=DARK())); o.append(bar((0.92, 0.01, 0.13), (0, -0.176, 3.255), mat=lamp("sign", "#cfe2ff", 0.9))); o.append(text("KEEP CLOSED", 0.115, (0, -0.186, 3.318), BLACK()))
    o.append(icicles(-1.1, 1.1, -0.05, 2.92, 40, rnd, 0.4)); o.append(box((0.16, 0.06, 0.24), (1.42, 0.03, 1.25), bevel=0.012, mat=DARK())); o.append(bar((0.05, 0.01, 0.05), (1.42, -0.004, 1.38), mat=lamp("amber", "#ffab3d")))
    return o


def strips(seed, width=2.0, top=2.92):
    """A torn curtain. It is a picture of its own because one sees through it."""
    rnd = random.Random(seed); pvc = clear("pvc", "#8fa39c", 0.46, 0.2); o = []; n = int(width / 0.22)
    for i in range(n):
        long = top - 0.05 if rnd.random() < 0.55 else rnd.uniform(0.3, 0.85) * top
        if rnd.random() < 0.12: continue
        x = -width / 2 + (i + 0.5) * width / n; lean = rnd.uniform(-0.06, 0.06); c = rnd.uniform(-0.05, 0.05)
        o.append(kit.grid(lambda u, v, x=x, long=long, lean=lean, c=c, i=i: (x + (u - 0.5) * 0.25 + lean * v, 0.02 * (i % 2) + c * v * v + 0.012 * math.sin(u * PI), top - v * long), 4, 10, 0, pvc))
    return o


def dock_shut(seed, num):
    o = plain(seed, -3, -1.95, runs=False) + plain(seed, 1.95, 3, runs=False) + panels(-1.95, 1.95, 3.75, HIGH - 0.1); rnd = random.Random(seed); leaf = skin("leaf", "#6f7a76", 0.2, 0.75, streaks=0.5, grime=0.5, frost=0.25)
    o.append(bar((3.9, 0.5, 0.1), (0, 0.25, HIGH - 0.1), mat=skin("cap", "#444b4f")))
    for i in range(7): o.append(box((3.62, 0.06, 0.505), (0, 0.17, 0.02 + i * 0.51), bevel=0.02, mat=leaf)); o.append(bar((3.62, 0.02, 0.03), (0, 0.135, 0.27 + i * 0.51), mat=leaf))
    for s in (-1, 1): o += [chevrons(0.26, 3.6, (s * 1.93, -0.05, 0)), box((0.2, 0.42, 3.62), (s * 1.92, 0.2, 0), bevel=0.01, mat=DARK()), box((0.24, 0.16, 0.5), (s * 2.25, -0.06, 0.2), bevel=0.03, mat=RUBBER())]
    o.append(box((4.1, 0.52, 0.2), (0, 0.2, 3.6), bevel=0.012, mat=DARK())); o.append(text(str(num), 1.7, (0, 0.128, 1.95), skin("number", "#b5a98c", grime=0.5, vary=0.3)))
    for x in (-1.2, -0.4, 0.4, 1.2): o.append(box((0.3, 0.02, 0.18), (x, 0.13, 2.62), bevel=0.03, mat=BLACK()))
    o.append(box((0.2, 0.16, 0.34), (2.35, -0.07, 2.85), bevel=0.02, mat=DARK())); o.append(kit.ball(0.075, (2.35, -0.16, 3.02), mat=lamp("amber", "#ffab3d")))
    o.append(box((0.2, 0.1, 0.42), (2.4, -0.04, 1.2), bevel=0.02, mat=DARK())); o.append(cyl(0.03, 0.02, (2.4, -0.09, 1.5), (90, 0, 0), mat=lamp("red", "#ff3020"))); o.append(cyl(0.03, 0.02, (2.4, -0.09, 1.36), (90, 0, 0), mat=ICE()))
    o.append(icicles(-1.8, 1.8, 0.0, 3.6, 46, rnd, 0.5)); return o


def torn(seed):
    """A plain wall that lost two panels: foam, studs and heavy ice."""
    rnd = random.Random(seed); o = plain(seed); foam = skin("foam", "#8c7a4b", grime=0.5, frost=0.4, vary=0.4)
    for x, z0, z1 in ((-0.5, 0.95, 2.35), (0.5, 0.95, 3.1), (1.5, 1.6, 2.3)):
        f = box((0.94, 0.03, z1 - z0), (x, 0.046, z0), bevel=0.01, mat=foam); kit.dent(f, 0.03, 6, seed, 9); o.append(f)
    sheet = kit.grid(lambda u, v: (0.05 + u * 0.95, -0.02 - 0.55 * v * v, 2.35 - 1.25 * v + 0.25 * v * v * v), 6, 14, 0.012, skin("panel", "#7f898d")); o.append(sheet)
    for i in range(3): o.append(icicles(-1.2, 1.9, -0.02, 2.4 + 0.3 * i, 26, rnd, 0.8))
    tape = skin("tape_wall", "#8f8c82", vary=0.3); o += [bar((1.3, 0.004, 0.07), (0.3, -0.03, 1.7), (0, 32, 0), mat=tape), bar((1.2, 0.004, 0.07), (0.1, -0.034, 1.9), (0, -24, 0), mat=tape)]
    return o


def low(seed):
    cut = skin("foam_cut", "#7d6f4a", frost=0.5, vary=0.4); kerb = skin("kerb", "#6b6b66"); o = [bar((6, 0.5, 0.28), (0, -0.25, 0), mat=kerb), bar((6, 0.34, 0.62), (0, -0.25, 0.28), mat=skin("panel", "#7f898d"))]
    # Low walls stand on the near sides, so they fill the half metre in front of the foot.
    o += [bar((6, 0.012, 0.03), (0, -0.426, 0.9), mat=STEEL()), bar((6, 0.012, 0.03), (0, -0.074, 0.9), mat=STEEL()), bar((6, 0.33, 0.012), (0, -0.25, 0.9), mat=cut)]
    for i in range(6): o.append(bar((0.02, 0.36, 0.63), (-3 + i + 0.5, -0.25, 0.28), mat=DARK()))
    o.append(bar((6, 0.03, 0.14), (0, -0.44, 0.5), mat=YELLOW())); return o


def post(tall, at):
    return [box((0.5, 0.5, tall), at, bevel=0.012, mat=skin("post", "#455259", 0.2, 0.45, wear=0.5, rust=0.4, grime=0.5, frost=0.4)), box((0.56, 0.56, 0.3), at, bevel=0.02, mat=skin("kerb", "#6b6b66"))]


def pillar():
    """A box column with a bolted joint, its number on both faces, and a guard at the foot. Cut at the height of the walls, so one sees that it is hollow."""
    st = skin("column", "#8b979b", 0.1, 0.4, wear=0.5, rust=0.45, grime=0.45, streaks=0.35, frost=0.3); band = skin("post_band", "#a5812c", 0, 0.1, wear=0.6, grime=0.4, rust=0.25); bolt = STEEL()
    lid = skin("cap", "#444b4f", 0.4, frost=0.5, rust=0.3); o = [box((0.42, 0.42, HIGH - 0.3), bevel=0.025, mat=st), bar((0.4, 0.4, 0.02), (0, 0, HIGH - 0.3), mat=DARK()), box((0.66, 0.66, 0.05), bevel=0.01, mat=bolt), box((0.436, 0.436, 0.5), (0, 0, 2.0), bevel=0.025, mat=band)] + [box((0.44, 0.44, 0.04), (0, 0, z), bevel=0.012, mat=BLACK()) for z in (1.96, 2.5)]
    o += [text("C9", 0.42, (0, -0.2215, 2.255), BLACK()), text("C9", 0.42, (0.2215, -0.025, 2.255), BLACK(), (90, 0, 90))]
    for q in (-1, 1): o += [bar((0.42, 0.05, 0.3), (0, 0.185 * q, HIGH - 0.3), mat=st), bar((0.05, 0.32, 0.3), (0.185 * q, 0, HIGH - 0.3), mat=st), bar((0.44, 0.07, 0.03), (0, 0.185 * q, HIGH - 0.02), mat=lid), bar((0.07, 0.3, 0.03), (0.185 * q, 0, HIGH - 0.02), mat=lid)]
    for z in (3.35,): o += [box((0.34, 0.03, 0.62), (0, -0.215, z), bevel=0.008, mat=st), box((0.03, 0.34, 0.62), (0.215, 0, z), bevel=0.008, mat=st), bar((0.425, 0.425, 0.014), (0, 0, z + 0.303), mat=DARK())]
    for u in (-0.11, 0.11):
        for v in (0.08, 0.22, 0.4, 0.54): o += [cyl(0.022, 0.02, (u, -0.23, 3.35 + v), (90, 0, 0), bevel=0.004, seg=6, mat=bolt), cyl(0.022, 0.02, (0.23, u, 3.35 + v), (0, 90, 0), bevel=0.004, seg=6, mat=bolt)]
        for w in (-0.27, 0.27): o.append(cyl(0.022, 0.06, (u * 2.4, w, 0.05), seg=6, mat=bolt))
    for q in (-1, 1): o += [chevrons(0.9, 0.95, (0, -0.42, 0.02)) if q < 0 else chevrons(0.9, 0.95, (0.42, 0, 0.02), (0, 0, 90)), box((0.1, 0.1, 1.05), (0.42 * q, -0.42, 0), bevel=0.02, mat=YELLOW())]
    o.append(box((0.1, 0.1, 1.05), (0.42, 0.42, 0), bevel=0.02, mat=YELLOW()))
    return o + [pipe([(0.235, 0.185, 0.1), (0.235, 0.185, HIGH - 0.12)], 0.018, bolt, False), box((0.09, 0.2, 0.3), (0.25, 0.1, 1.3), bevel=0.012, mat=bolt), bar((0.01, 0.04, 0.02), (0.297, 0.1, 1.5), mat=lamp("amber", "#ffab3d"))]


def dock_open(seed):
    o = plain(seed, -2, -1.6, runs=False) + plain(seed, 1.6, 2, runs=False) + panels(-1.6, 1.6, 3.5, HIGH - 0.1); rnd = random.Random(seed); o.append(bar((3.2, 0.5, 0.1), (0, 0.25, HIGH - 0.1), mat=skin("cap", "#444b4f")))
    inner = skin("trailer", "#8f979a", 0.1, 0.8, grime=0.5, frost=0.5, streaks=0.3); hull = skin("hull", "#59646a", 0.1, grime=0.6, rust=0.3)
    for s in (-1, 1): o += [chevrons(0.24, 3.3, (s * 1.6, -0.05, 0)), box((0.2, 0.46, 3.4), (s * 1.6, 0.22, 0), bevel=0.01, mat=DARK()), box((0.3, 0.14, 3.2), (s * 1.4, 0.36, 0.05), bevel=0.05, mat=RUBBER()), box((0.22, 0.2, 0.45), (s * 1.72, -0.12, 0.12), bevel=0.04, mat=RUBBER())]
    o += [box((3.4, 0.5, 0.22), (0, 0.22, 3.3), bevel=0.012, mat=DARK()), box((2.9, 0.14, 0.34), (0, 0.36, 2.98), bevel=0.05, mat=RUBBER()), box((2.6, 0.08, 0.5), (0, 0.2, 2.86), bevel=0.02, mat=skin("leaf", "#6f7a76"))]
    o += [bar((2.5, 2.4, 0.06), (0, 1.7, 0), mat=skin("bed", "#5a5148", grime=0.5, frost=0.6)), bar((0.05, 2.4, 2.9), (-1.27, 1.7, 0), mat=inner), bar((0.05, 2.4, 2.9), (1.27, 1.7, 0), mat=hull), bar((2.55, 0.05, 2.9), (0, 2.9, 0), mat=inner), bar((2.6, 2.4, 0.04), (0, 1.7, 2.9), mat=hull)]
    for y in (0.9, 1.5, 2.1, 2.7): o.append(bar((0.03, 0.05, 2.8), (-1.235, y, 0.05), mat=STEEL()))
    o.append(bar((0.05, 1.5, 0.05), (-1.22, 1.6, 2.55), mat=lamp("tube", "#cfe2ff"))); o.append(bar((1.6, 0.03, 0.05), (0, 2.86, 2.4), mat=lamp("tube", "#cfe2ff")))
    P, pal = {}, pallet(); o += load(rnd, P, 1.5, True, pal, at=(-0.55, 2.2, 0.06)) + load(rnd, P, 1.0, False, pal, at=(0.68, 1.75, 0.06))
    o.append(box((2.3, 0.9, 0.03), (0, 0.25, 0.03), (4, 0, 0), 0.006, mat=STEEL())); o += [chevrons(2.3, 0.1, (0, -0.24, 0.0), t=0.02)]
    o += [cyl(0.02, 0.5, (1.85, 0.0, 3.25), (90, 0, -20), mat=DARK()), box((0.22, 0.16, 0.14), (1.98, -0.5, 3.17), (15, 0, -20), 0.03, mat=DARK()), kit.ball(0.075, (1.9, -0.09, 2.6), mat=lamp("amber", "#ffab3d")), box((0.16, 0.08, 0.2), (1.9, 0.0, 2.5), bevel=0.02, mat=DARK())]
    o.append(text("4", 0.75, (0, 0.045, 4.2), skin("number", "#b5a98c", grime=0.5, vary=0.3))); o.append(icicles(-1.3, 1.3, 0.05, 3.3, 34, rnd, 0.45)); return o


def loading(sign="OUTBOUND", ice=True):
    rnd = random.Random(9); st = skin("post", "#455259", 0.2, 0.45, wear=0.5, rust=0.4, grime=0.5, frost=0.4); o = []
    for s in (-1, 1):
        o += [box((0.9, 0.9, 6.0), (s * 4.5, 0, 0), bevel=0.02, mat=st), box((1.0, 1.0, 0.4), (s * 4.5, 0, 0), bevel=0.03, mat=skin("kerb", "#6b6b66")), chevrons(0.9, 2.2, (s * 4.5, -0.47, 0.4)), chevrons(0.9, 2.2, (s * 4.5 + 0.47, 0, 0.4), (0, 0, 90))]
        o += [box((0.36, 0.3, 0.2), (s * 4.5, -0.58, 4.05), bevel=0.02, mat=DARK()), cyl(0.12, 0.24, (s * 4.5, -0.6, 4.25), mat=lamp("amber", "#ffab3d")), box((0.16, 0.12, 0.6), (s * 3.98, -0.3, 1.0), bevel=0.02, mat=DARK()), bar((0.06, 0.01, 0.3), (s * 3.98, -0.365, 1.15), mat=lamp("amber", "#ffab3d"))]
        for z in (2.9, 5.0): o.append(bar((0.98, 0.98, 0.14), (s * 4.5, 0, z), mat=STEEL()))
    o += [box((8.2, 0.8, 1.2), (0, 0, 4.8), bevel=0.02, mat=skin("panel", "#7f898d")), bar((8.2, 0.86, 0.12), (0, 0, 4.76), mat=STEEL()), bar((8.2, 0.86, 0.1), (0, 0, 5.92), mat=STEEL())]
    for i in range(9): o.append(bar((0.05, 0.03, 1.1), (-4 + i, -0.41, 4.85), mat=STEEL()))
    o += [text("9", 1.35, (-3.1, -0.43, 5.42), lamp("gate_letters", "#cbbd98", 0.42)), text(sign, 0.92, (0.6, -0.43, 5.42), lamp("gate_letters", "#cbbd98", 0.42), wide=1.25)]
    for k in range(3): o.append(box((7.96, 0.08, 0.5), (0, -0.05 + 0.1 * k, 3.72 + 0.3 * k), bevel=0.02, mat=skin("leaf", "#6f7a76", 0.2, 0.75, streaks=0.5, grime=0.5, frost=0.25)))
    o += [chevrons(7.96, 0.16, (0, -0.1, 3.6), t=0.03), bar((7.7, 0.06, 0.04), (0, -0.38, 4.7), mat=lamp("tube", "#cfe2ff"))]
    for y in (-0.12, 0.1) if ice else (): o.append(icicles(-3.9, 3.9, y, 3.62, 120, rnd, 0.9))
    o += [box((0.5, 0.4, 0.5), (2.2, -0.2, 6.0), bevel=0.02, mat=DARK()), pipe([(2.2, -0.2, 6.4), (0, -0.25, 6.1), (-3.8, -0.2, 6.15), (-4.5, -0.1, 6.0)], 0.03, BLACK()), cyl(0.1, 7.9, (-3.95, 0.25, 6.12), (0, 90, 0), mat=STEEL())]
    if ice: return o + [drift(s * 4.4, -0.45, 1.1, 0.7, 0.26, s) for s in (-1, 1)]
    kit.weather(o, dust=0.45, grime=0.3); return o + [drift(x, y, a, b, h, x, tone="#5d5850") for x, y, a, b, h in ((-4.2, -0.5, 1.5, 0.8, 0.24), (4.3, -0.4, 1.2, 0.8, 0.3), (-3.1, 0.2, 1.4, 0.5, 0.1))]


def stair():
    st, rail = skin("post", "#455259", 0.2, 0.45, wear=0.5, rust=0.4, grime=0.5, frost=0.4), YELLOW(); grate = skin("grate", "#50575a", 0.6, wear=0.5, rust=0.4, frost=0.45); o = []; rnd = random.Random(4); H = 3.0
    for x in (-1.92, 1.92):
        for y in (0.08, 2.92): o.append(bar((0.14, 0.14, H), (x, y, 0), mat=st)); o.append(bar((0.3, 0.3, 0.02), (x, y, 0), mat=STEEL()))
    for y in (0.08, 2.92): o.append(bar((4, 0.08, 0.2), (0, y, H - 0.2), mat=st))
    for x in (-1.96, 1.96): o.append(bar((0.08, 3, 0.2), (x, 1.5, H - 0.2), mat=st))
    for i in range(66): o.append(bar((0.02, 2.96, 0.03), (-1.95 + i * 0.06, 1.5, H), mat=grate))
    for j in range(6): o.append(bar((3.96, 0.015, 0.025), (0, 0.15 + j * 0.54, H), mat=grate))
    def fence(a, b):
        n = max(1, round(math.dist(a, b) / 1.0)); q = [[a[k] + (b[k] - a[k]) * i / n for k in range(3)] for i in range(n + 1)]
        for p in q: o.append(pipe([p, (p[0], p[1], p[2] + 1.05)], 0.02, rail, False))
        for h in (0.55, 1.05): o.append(pipe([(p[0], p[1], p[2] + h) for p in q], 0.022, rail, False))
    fence((1.96, 0.05, H), (1.96, 2.95, H)); fence((1.96, 2.95, H), (-1.96, 2.95, H)); fence((-0.85, 0.05, H), (1.96, 0.05, H)); fence((-1.96, 0.05, H), (-1.96, 2.95, H))
    n = 14
    for i in range(n): t = i / (n - 1); o.append(box((0.3, 1.0, 0.035), (1.75 - t * 2.75, -0.62, 0.2 + t * (H - 0.22)), bevel=0.006, mat=grate)); o.append(bar((0.02, 1.0, 0.03), (1.89 - t * 2.75, -0.62, 0.2 + t * (H - 0.22)), mat=rail))
    o += [box((0.95, 1.05, 0.05), (-1.48, -0.62, H - 0.03), bevel=0.006, mat=grate), bar((0.12, 0.12, H), (-1.9, -1.1, 0), mat=st), bar((0.12, 0.12, H), (-1.05, -1.1, 0), mat=st)]
    for y in (-0.1, -1.14): o.append(pipe([(1.95, y, 0.05), (-1.05, y, H - 0.05)], 0.055, st, False)); o.append(pipe([(1.75, y, 1.15), (-1.05, y, H + 1.05), (-1.95, y, H + 1.05)], 0.022, rail, False)); o += [pipe([(1.75 - k * 0.7, y, 0.2 + k * 0.7), (1.75 - k * 0.7, y, 1.15 + k * 0.72)], 0.018, rail, False) for k in range(5)]
    fence((-1.95, -1.14, H), (-1.95, -0.1, H))
    small = cartons(); a = tote()
    for i in range(9): o.append(inst(rnd.choice(small + [a, a]), (rnd.uniform(-1.4, 1.5), rnd.uniform(1.2, 2.6), rnd.choice((H + 0.03, H + 0.03, 0))), rnd.uniform(0, 90)))
    o += load(rnd, {}, 1.4, True, pallet(), at=(0.9, 1.6, 0)); o += [bar((0.5, 0.07, 0.05), (1.6, 0.3, 2.68), mat=lamp("sick", "#d9efb0")), box((0.6, 0.12, 0.06), (1.6, 0.3, 2.72), bevel=0.01, mat=DARK())]
    o.append(icicles(-1.9, 1.9, 0.05, H - 0.2, 40, rnd, 0.35)); return o


def walls():
    s = kit.Sheet("art/props/fulfilment_walls", relief_quality=95); y = -90
    for name, o, turn in [(f"wall_panel_{i + 1}", o, y if i % 2 else 0) for i, o in enumerate([lambda: plain(1), lambda: plain(2), lambda: doorway(3), lambda: doorway(8), lambda: dock_shut(5, 6), lambda: dock_shut(6, 7)])] + [
            ("fulfilment_wall_torn_1", lambda: torn(3), 0), ("fulfilment_wall_torn_2", lambda: torn(9), y), ("fulfilment_strips_1", lambda: strips(3), 0), ("fulfilment_strips_2", lambda: strips(8), y), ("fulfilment_low_wall_1", lambda: low(1), 0), ("fulfilment_low_wall_2", lambda: low(2), y),
            ("fulfilment_corner", lambda: post(HIGH + 0.06, (-0.25, 0.25, 0)), 0), ("fulfilment_low_corner", lambda: post(1.0, (0.25, -0.25, 0)), 0), ("pillar_steel", pillar, 0), ("dock_door", lambda: dock_open(4), 0),
            ("loading_door", loading, y), ("fulfilment_inbound_door", lambda: loading("INBOUND", False), y), ("mezzanine_stair", stair, 0)]:
        got = o(); s.still(name, got, turn=turn); kit.drop(*got)
    s.save()


# ---------------------------------------------------------------- belts

STEP, FRAMES = 4 / 3, 16      # Totes ride 1.33 m apart; 3 to a straight, 2 to a corner.
BEND = (3 - 8 / 3) / (2 - PI / 2)

def straight(d): return (d - 2, 0.0), (1.0, 0.0)


def corner(e, x):
    """A path from the middle of edge `e` to the middle of edge `x`, 8/3 m long."""
    run = 1.5 - BEND
    def at(d):
        if d < run: return (e[0] * (1.5 - d), e[1] * (1.5 - d)), (-e[0], -e[1])
        a = (d - run) / BEND
        if a > PI / 2: k = BEND + d - run - BEND * PI / 2; return (x[0] * k, x[1] * k), x
        c, n = math.cos(a), math.sin(a); return tuple((e[i] + x[i] - x[i] * c - e[i] * n) * BEND for i in (0, 1)), tuple(x[i] * n - e[i] * c for i in (0, 1))
    return at


def sweep(path, long, profile, mat, n=None, shut=True):
    """Pulls a section [(side, height), ...] along a path."""
    n = n or max(2, int(long / 0.1)); v, f, k = [], [], len(profile)
    for i in range(n + 1):
        (x, y), (dx, dy) = path(long * i / n); v += [(x + dy * a, y - dx * a, z) for a, z in profile]
    for i in range(n):
        for j in range(k if shut else k - 1): f.append((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j))
    if shut: f += [tuple(range(k)), tuple(range(n * k + k - 1, n * k - 1, -1))]
    return kit._mesh("sweep", v, f, mat, 30)


def rect(a, b, z0, z1): return [(a, z0), (b, z0), (b, z1), (a, z1)]


def belt_frame(path, long, space="object"):
    fr = skin("b_frame", "#49616b", 0.2, 0.35, space, wear=0.6, rust=0.35, grime=0.5, frost=0.35); leg = skin("b_leg", "#4b5358", 0.5, 0.3, space, rust=0.4, grime=0.5); o = []
    for a, b in ((-0.44, -0.36), (0.36, 0.44)): o.append(sweep(path, long, rect(a, b, 0.6, 0.82), fr))
    for a in (-0.4, 0.4): o.append(sweep(path, long, rect(a - 0.012, a + 0.012, 0.95, 0.98), skin("b_yellow", "#a5812c", space=space, wear=0.8, grime=0.6, rust=0.4)))
    o.append(sweep(path, long, rect(-0.36, 0.36, 0.7, 0.76), skin("b_belt", "#303335", space=space, grime=0.3, frost=0.28)))
    n = round(long / 1.0)
    for i in range(n):
        (x, y), (dx, dy) = path((i + 0.5) * long / n); a = math.degrees(math.atan2(dy, dx))
        for side in (-0.4, 0.4):
            q = (x + dy * side, y - dx * side); o += [bar((0.06, 0.05, 0.62), (*q, 0), (0, 0, a), leg), bar((0.14, 0.12, 0.012), (*q, 0), (0, 0, a), leg), bar((0.02, 0.02, 0.14), (*q, 0.82), (0, 0, a), leg)]
        o.append(bar((0.04, 0.78, 0.04), (x, y, 0.2), (0, 0, a), leg))
    m = max(4, int(long / 0.24))
    for i in range(m):
        (x, y), (dx, dy) = path((i + 0.5) * long / m)
        for side in (-0.445, 0.445): o.append(cyl(0.022, 0.012, (x + dy * side - dy * 0.006, y - dx * side + dx * 0.006, 0.7), (90, 0, math.degrees(math.atan2(dy, dx))), bevel=0, seg=8, mat=leg))
    return o


def rider():
    """The tote that rides: open, with a picked order inside."""
    o = [tote("#39444a", "#a06a24", 0.56, 0.4, 0.27, True, "object", "ride", 0.45)]; mats = [skin(f"ride_k{i}", KRAFT[i], space="object", frost=0.4, grime=0.4) for i in range(3)]
    for (w, d, h), at, r, m in [((0.2, 0.26, 0.24), (-0.15, 0.01, 0.02), 4, 0), ((0.24, 0.17, 0.2), (0.1, 0.07, 0.02), -6, 1), ((0.2, 0.12, 0.17), (0.12, -0.1, 0.02), 8, 2), ((0.13, 0.13, 0.1), (0.1, 0.06, 0.22), 20, 0)]: o.append(box((w, d, h), at, (0, 0, r), 0.006, mats[m]))
    return kit.join(o, "rider")


def belts():
    s = kit.Sheet("art/props/fulfilment_belts", quality=80, relief_quality=80); E, W, N, S_ = (1, 0), (-1, 0), (0, 1), (0, -1)      # North is the game's -y.
    ride, cleat = rider(), bar((0.022, 0.68, 0.016), mat=skin("b_cleat", "#4d5254", space="object"))
    for name, path, long, turn in [("conveyor_belt_1", straight, 4.0, 0), ("conveyor_belt_2", straight, 4.0, -90), ("conveyor_belt_3", corner(S_, E), 8 / 3, 0), ("conveyor_belt_4", corner(W, N), 8 / 3, 0), ("conveyor_belt_5", corner(N, E), 8 / 3, 0)]:
        frame = kit.join(belt_frame(path, long), "frame"); totes = [inst(ride) for _ in range(round(long / STEP))]; bars = [inst(cleat) for _ in range(round(long / STEP * 4))]
        def pose(i):
            for group, gap, z in ((totes, STEP, 0.762), (bars, STEP / 4, 0.758)):
                for k, o in enumerate(group):
                    (x, y), (dx, dy) = path(k * gap + (gap if i == FRAMES else (i / FRAMES * STEP) % gap)); o.location = (x, y, z); o.rotation_euler.z = math.atan2(dy, dx)
        s.anim(name, [frame, *totes, *bars], FRAMES, pose, fps=12, dirs=1, turn=turn)
        if name == "conveyor_belt_5": pose(FRAMES); last = s.add(kit.shoot([frame, *totes, *bars])[0])
        kit.drop(frame, *totes, *bars)
    s.save(); back = s.path.with_suffix(".json"); m = kit.json.loads(back.read_text()); a = m["anims"]["conveyor_belt_5"]
    m["anims"]["fulfilment_belt_back"] = {**a, "first": len(m["frames"])}; m["frames"] += [m["frames"][a["first"] + FRAMES - i if i else last] for i in range(FRAMES)]
    kit._swap(str(back), kit.json.dumps(m, separators=(",", ":")).encode())


def belt_still(seed):
    rnd = random.Random(seed); o = belt_frame(straight, 4.0, "world"); small = cartons(0.7); a, b = tote(frost=0.8, name="tote3"), tote("#3d4a50", open_=True, frost=0.8, name="tote4")
    for x, t in ((-1.5, a), (-0.75, b), (0.3, small[1]), (1.1, a)): o.append(inst(t, (x, rnd.uniform(-0.05, 0.05), 0.762), rnd.uniform(-20, 20)))
    o.append(inst(b, (0.8, -0.62, 0.0), 25, rx=88)); o.append(inst(small[2], (1.4, -0.7, 0), 40)); o.append(inst(small[0], (1.12, 0.02, 1.075), 12))
    o += [drift(x, rnd.uniform(-0.1, 0.1), 0.6, 0.4, 0.14, x, 0.775) for x in (-1.4, -0.2, 1.4)] + [drift(0.6, -0.7, 1.0, 0.4, 0.12, 3)]
    for y in (-0.44, 0.44): o.append(icicles(-1.95, 1.95, y, 0.61, 60, rnd, 0.42))
    return o


def gate(seed):
    rnd = random.Random(seed); hull = skin("post", "#455259", 0.2, 0.45, wear=0.5, rust=0.4, grime=0.5, frost=0.4); o = belt_frame(lambda d: ((d - 0.48, 0.0), (1.0, 0.0)), 0.96, "world")
    for s in (-1, 1): o.append(box((0.92, 0.32, 2.0), (0, s * 0.68, 0), bevel=0.025, mat=hull)); o.append(box((0.96, 0.36, 0.24), (0, s * 0.68, 0), bevel=0.02, mat=DARK()))
    o += [box((0.95, 1.71, 0.42), (0, 0, 1.6), bevel=0.03, mat=hull), box((0.98, 1.76, 0.06), (0, 0, 1.98), bevel=0.015, mat=DARK())]
    for x in (-0.44, 0.44):
        for i in range(9): o.append(bar((0.012, 0.1, rnd.uniform(0.6, 0.66)), (x + rnd.uniform(-0.01, 0.01), -0.42 + i * 0.105, 0.95), (0, rnd.uniform(-4, 4), 0), mat=RUBBER()))
    o += [chevrons(1.0, 0.14, (0.485, 0, 1.62), (0, 0, 90)), bar((0.01, 0.5, 0.03), (0.475, 0, 1.84), mat=lamp("amber", "#ffab3d")), box((0.16, 0.16, 0.1), (0.2, -0.6, 2.03), bevel=0.02, mat=DARK()), cyl(0.05, 0.12, (0.2, -0.6, 2.12), mat=lamp("amber", "#ffab3d")), bar((0.4, 0.01, 0.02), (0, -0.846, 1.3), mat=lamp("red", "#ff3020"))]
    o += [box((0.42, 0.03, 0.3), (0.05, -0.85, 1.42), bevel=0.02, mat=DARK()), text("SCAN", 0.13, (0.05, -0.87, 1.57), skin("number", "#b5a98c")), pipe([(-0.3, 0.7, 2.0), (-0.3, 0.8, 2.3), (-0.3, 0.95, 1.6), (-0.35, 0.9, 0.05)], 0.025, BLACK()), icicles(-0.44, 0.44, -0.85, 1.62, 6, rnd, 0.2)]
    return o


# ---------------------------------------------------------------- the floor

def booth():
    rnd = random.Random(2); wall = skin("booth", "#77807e", 0.1, 0.45, streaks=0.5, grime=0.5, wear=0.3, frost=0.2); fr = DARK(); glass = clear("glass", "#2f4147", 0.34, 0.3); o = [bar((3.9, 2.9, 0.1), mat=STEEL())]
    for y in (-1.42, 1.42): o.append(box((3.9, 0.1, 0.95), (0, y, 0.1), bevel=0.01, mat=wall))
    for x, y0, y1 in ((-1.9, -1.4, 1.4), (1.9, 0.0, 1.4), (1.9, -1.4, -1.0)): o.append(box((0.1, y1 - y0, 0.95), (x, (y0 + y1) / 2, 0.1), bevel=0.01, mat=wall))
    for x in (-1.9, -0.65, 0.62, 1.9):
        for y in (-1.42, 1.42): o.append(bar((0.09, 0.09, 2.5), (x, y, 0.1), mat=fr))
    for y in (-1.0, 0.0): o.append(bar((0.09, 0.08, 2.5), (1.9, y, 0.1), mat=fr))
    o += [bar((0.03, 2.7, 1.3), (-1.9, 0, 1.05), mat=wall), bar((3.8, 0.03, 1.3), (0, 1.42, 1.05), mat=wall)]
    for i in range(3): o.append(bar((1.18, 0.012, 1.3), (-1.27 + i * 1.26, -1.42, 1.05), mat=glass))
    o += [bar((0.012, 1.3, 1.3), (1.9, 0.7, 1.05), mat=glass), box((4.1, 3.1, 0.16), (0, 0, 2.6), bevel=0.02, mat=skin("roof", "#565f61", 0.2, frost=0.45, rust=0.4, grime=0.4)), bar((4.12, 0.02, 0.09), (0, -1.555, 2.63), mat=YELLOW())]
    door = box((0.05, 0.92, 2.15), (0, 0, 0), bevel=0.01, mat=wall); kit._done(door, (2.28, -1.0, 0.1), (0, 0, 62), angle=None); o.append(door)
    o += [box((3.2, 0.7, 0.05), (-0.2, -0.95, 0.85), bevel=0.01, mat=skin("desk", "#5b5347", grime=0.4))]
    for i, x in enumerate((-1.35, -0.55, 0.25)): o += [box((0.62, 0.05, 0.4), (x, -0.72, 1.08), (8, 0, 180 + rnd.uniform(-8, 8)), 0.012, fr), bar((0.55, 0.01, 0.33), (x, -0.76, 1.12), mat=lamp("screen", "#a9c8e6", 0.8) if i != 1 else lamp("amber", "#ffab3d", 0.8)), box((0.42, 0.15, 0.02), (x, -1.1, 0.9), bevel=0.004, mat=BLACK())]
    o += chair((-0.4, -0.35, 0.1), 200, headset=False); o += [bar((1.6, 0.06, 0.04), (0, 0.2, 2.52), mat=lamp("tube", "#cfe2ff"))]
    ac = kit.ph_model("exterior_aircon_unit", join=False); unit = next(a for a in ac if "rusted" in a.name); kit.drop(*[a for a in ac if a is not unit]); kit.place(unit, (-1.0, 0.2, 2.45)); kit.weather(unit, grime=0.4); hoar_all(unit, 0.4); o.append(unit)
    o += [box((1.5, 0.05, 0.4), (-0.3, -1.6, 2.5), bevel=0.015, mat=DARK()), text("SHIFT LEAD", 0.24, (-0.3, -1.635, 2.7), lamp("amber_dim", "#d08c36", 0.75)), cyl(0.1, 0.06, (1.7, -1.3, 2.76), mat=DARK()), cyl(0.075, 0.14, (1.7, -1.3, 2.82), mat=lamp("amber", "#ffab3d"))]
    o += [icicles(-2, 2, -1.54, 2.61, 30, rnd, 0.3), icicles(-1.5, 1.5, 2.03, 2.61, 20, rnd, 0.3, "y"), pipe([(0.9, 1.2, 2.78), (0.5, 0.6, 2.785), (-0.1, 0.3, 2.785), (-0.6, 0.25, 2.9)], 0.028, BLACK())]
    for a in ("paper1", "paper2", "paper3"): o.append(bar((0.2, 0.004, 0.27), (rnd.uniform(-1.7, 1.7), -1.476, rnd.uniform(0.35, 0.7)), (0, rnd.uniform(-8, 8), 0), mat=skin("paper", "#a09b8c", grime=0.3)))
    return o


def hoar_all(o, k):
    for m in {q.material for x in kit.family(o) for q in x.material_slots if q.material}: hoar(m, k)


def chair(at, turn, headset=True, fallen=0.0, seat="#565d64", seed=0):
    """An office chair that looks along its own +X."""
    from mathutils import Euler, Matrix
    cloth = skin(f"seat{seat}", seat, dust=0.45, grime=0.3, wear=0.3); bk = skin("chair_frame", "#4a4d51", 0.1, dust=0.4, grime=0.3); o = []
    for i in range(5):
        a = i * 72 + 18; c, n = math.cos(math.radians(a)), math.sin(math.radians(a)); o.append(pipe([(0, 0, 0.13), (c * 0.3, n * 0.3, 0.075)], 0.022, bk, False)); o.append(cyl(0.032, 0.03, (c * 0.3 - n * 0.015, n * 0.3 + c * 0.015, 0.033), (90, 0, a), seg=12, mat=bk))
    o += [cyl(0.03, 0.34, (0, 0, 0.1), mat=STEEL()), box((0.46, 0.48, 0.09), (0.02, 0, 0.44), bevel=0.035, mat=cloth), box((0.05, 0.07, 0.35), (-0.24, 0, 0.4), (0, -10, 0), 0.01, bk)]
    o.append(kit.grid(lambda u, v: (-0.27 - 0.09 * v + 0.045 * (2 * u - 1) ** 2, (u - 0.5) * (0.46 - 0.08 * v * v), 0.58 + 0.52 * v), 8, 8, 0.05, cloth))
    for y in (-0.27, 0.27): o += [pipe([(-0.12, y, 0.46), (-0.1, y, 0.68), (0.14, y, 0.68)], 0.017, bk), box((0.26, 0.055, 0.03), (0.02, y, 0.68), bevel=0.012, mat=bk)]
    if headset: o += [pipe([(-0.36, -0.1, 0.98), (-0.37, -0.09, 1.1), (-0.37, 0, 1.15), (-0.37, 0.09, 1.1), (-0.36, 0.1, 0.98)], 0.012, bk), cyl(0.042, 0.03, (-0.36, -0.115, 0.97), (90, 0, 0), mat=bk), cyl(0.042, 0.03, (-0.36, 0.115, 0.97), (90, 0, 0), mat=bk), pipe([(-0.36, 0.11, 0.95), (-0.3, 0.13, 0.7), (-0.2, 0.05, 0.5), (0.1, 0.12, 0.54)], 0.006, bk)]
    j = kit.join(o, "chair"); j.data.transform(Matrix.Translation(at) @ Euler((0, math.radians(fallen), math.radians(turn))).to_matrix().to_4x4()); return [j]


def charger(state="on"):
    """Three bays. `state` is on, dead (a cover hangs open) or torn (the housing came off its foot)."""
    from mathutils import Euler, Matrix
    live = state == "on"; amber = lambda on: lamp("amber", "#ffab3d") if on else DARK(); num = skin("number", "#b5a98c", grime=0.5); wires = [BLACK(), skin("jump_red", "#7a2f24", dust=0.2), skin("wire_ochre", "#8a6428", dust=0.3)]; rnd = random.Random(8)
    foot = [box((3.0, 0.9, 0.08), (0, 0, 0), bevel=0.015, mat=STEEL())]; top = [box((3.0, 0.3, 1.0), (0, 0.28, 0.05), bevel=0.03, mat=skin("post", "#455259" if live else "#59666b", 0.2, 0.45, wear=0.5, rust=0.4 if live else 0.6, grime=0.5, frost=0.4)), box((3.04, 0.34, 0.05), (0, 0.28, 1.04), bevel=0.015, mat=DARK())]
    for i, x in enumerate((-1.0, 0.0, 1.0)):
        on = live and i != 1
        for sx in (-0.42, 0.42): foot.append(box((0.06, 0.72, 0.24), (x + sx, -0.1, 0.06), bevel=0.02, mat=YELLOW()))
        foot.append(bar((0.62, 0.55, 0.012), (x, -0.15, 0.08), mat=RUBBER())); top.append(box((0.4, 0.06, 0.2), (x, 0.11, 0.2), bevel=0.012, mat=DARK()))
        if not (state == "dead" and i == 2): top += [text(f"{i + 4:02d}", 0.2, (x - 0.25, 0.122, 0.84), num), bar((0.3, 0.01, 0.045), (x + 0.12, 0.126, 0.62), mat=amber(on)), bar((0.3 * (0.4 if i else 0.75), 0.012, 0.02), (x + 0.08, 0.126, 0.54), mat=amber(on))]
        for sx in (-0.09, 0.09): top.append(bar((0.05, 0.04, 0.1), (x + sx, 0.07, 0.25), mat=skin("copper", "#a06a45", 0.8, vary=0.3)))
    if live:
        a = tote("#4a5256", "#a06a24", 0.62, 0.5, 0.26, name="dead", frost=0.7); foot.append(inst(a, (0, -0.14, 0.18), 4))
        for x in (-0.24, 0.24):
            for y in (-0.38, 0.1): foot.append(cyl(0.09, 0.05, (x, y, 0.17), (90, 0, 0), mat=RUBBER()))
    if state == "dead":
        x = 1.0; top += [bar((0.74, 0.012, 0.5), (x, 0.128, 0.46), mat=kit.paint("void", rgb("#1b1e20"), vary=0))] + [box((0.1, 0.05, 0.16), (x - 0.24 + k * 0.16, 0.115, 0.72), bevel=0.008, mat=skin("fuse", "#8f8d84", grime=0.4) if k != 2 else DARK()) for k in range(4)]
        lid = kit.join([box((0.76, 0.02, 0.52), bevel=0.006, mat=skin("cover", "#6d797d", 0.2, wear=0.4, rust=0.4, grime=0.5)), text("06", 0.2, (-0.22, -0.013, 0.36), num), bar((0.3, 0.008, 0.045), (0.12, -0.012, 0.16), mat=DARK())], "cover"); lid.data.transform(Matrix.Translation((x + 0.38, 0.12, 0.44)) @ Euler((0, math.radians(5), math.radians(62))).to_matrix().to_4x4() @ Matrix.Translation((-0.38, 0, 0))); top.append(lid)
        for k in range(7): u = x + rnd.uniform(-0.3, 0.25); top.append(pipe([(u, 0.11, 0.72), (u + rnd.uniform(-0.05, 0.05), -0.02, 0.6), (u + rnd.uniform(-0.12, 0.12), -0.05 - 0.03 * k, rnd.uniform(0.2, 0.42))], 0.011, wires[k % 3], seg=5))
        foot += [drift(-0.95, -0.1, 0.4, 0.3, 0.12, 3, 0.08), drift(0.05, 0.02, 0.38, 0.2, 0.1, 8, 0.08)]
    if state == "torn":
        top = [kit.join(top + [icicles(-1.4, 0.2, 0.125, 1.04, 10, random.Random(3), 0.12)], "housing")]; top[0].data.transform(Matrix.Translation((0.1, 0.42, 0.02)) @ Euler((math.radians(-17), math.radians(4.5), math.radians(-5))).to_matrix().to_4x4() @ Matrix.Translation((0, -0.3, 0)))
        top[0].data.transform(Matrix.Translation((0, 0, 0.1 - min(v.co.z for v in top[0].data.vertices))))
        for x in (-1.35, -0.45, 0.5, 1.35): foot += [box((0.12, 0.12, 0.05), (x, 0.3, 0.08), (rnd.uniform(-25, 25), rnd.uniform(-20, 20), 0), 0.006, STEEL()), cyl(0.018, 0.1, (x, 0.3, 0.08), (rnd.uniform(-20, 20), 0, 0), seg=6, mat=STEEL())]
        for k in range(6): u = 0.62 + 0.045 * k; foot.append(pipe([(u, 0.36, 0.2), (u + 0.02, 0.1, 0.34 + 0.02 * k), (u + 0.1 + 0.05 * k, -0.34, 0.2), (u + 0.25 + 0.07 * k, -0.62 - 0.03 * k, 0.03), (u + 0.1 + 0.12 * k, -0.85, 0.02 + 0.03 * (k % 2))], 0.016, wires[k % 3], seg=6))
        return foot + top
    return foot + top + [pipe([(1.3, 0.3, 1.08), (1.35, 0.35, 1.25), (1.42, 0.45, 0.9), (1.44, 0.46, 0.03)], 0.025, BLACK()), icicles(-1.4, 1.4, 0.125, 1.04, 22 if live else 40, random.Random(3), 0.16)]


def wreck():
    """The machine of forge/machines_b.py on its side, lids and load beside it, every lamp out."""
    import machines_b
    from mathutils import Euler, Matrix
    r, anims, _ = machines_b.tote(); anims["special"][3](5)
    for n in list(r.lamps): r.glow(n, 0)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); lay = Euler((math.radians(96), 0, math.radians(-24)), "XYZ").to_matrix().to_4x4(); body, loose = [], {}
    for n, o in r.o.items():
        if n == "core": continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); free = n.startswith(("flap", "parcel")); me.transform(o.matrix_world if not free else Matrix.Identity(4)); q = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(q)
        if free: loose[n] = q
        else: body.append(q)
    for o in [*r.o.values(), r.root]: bpy.data.objects.remove(o)
    body = kit.join(body, "body"); body.data.transform(lay); low = min(v.co.z for v in body.data.vertices); body.data.transform(Matrix.Translation((0, 0.1, -low)))
    for n, at, rot in (("flap0", (-0.42, -0.42, 0.012), (0, 0, 35)), ("flap1", (0.45, -0.22, 0.03), (4, -5, -70)), ("parcel0", (0.02, -0.3, 0.0), (0, 0, 20)), ("parcel1", (0.3, -0.52, 0.0), (0, 0, -35))): loose[n].data.transform(Matrix.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4())
    return [body, *loose.values(), drift(-0.1, 0.36, 0.45, 0.16, 0.1, 5), drift(0.1, -0.06, 0.3, 0.12, 0.05, 2)]


def rail():
    o = []; st = skin("railsteel", "#6a7276", 0.8, wear=0.8, rust=0.4, grime=0.4, frost=0.2)
    for y in (-0.22, 0.22): o.append(box((6, 0.06, 0.05), (0, y, 0.01), bevel=0.0, mat=st)); o.append(bar((6, 0.12, 0.012), (0, y, 0), mat=st))
    for i in range(8): o.append(bar((0.12, 0.66, 0.014), (-2.625 + i * 0.75, 0, 0), mat=STEEL()))
    o += [bar((6, 0.05, 0.035), (0, 0, 0.012), mat=DARK()), quads([((-3 + i * 0.06, -0.028, 0.048), (0.03, 0, 0), (0, 0.056, 0)) for i in range(100)], st)]
    for i in range(50): o.append(bar((0.1, 0.09, 0.045), (-2.94 + i * 0.12, 0.42, 0.0), mat=BLACK()))
    return o


def flat_mark(polys, name, color, keep=0.8): return [kit._mesh("mark", [(x, y, 0.004) for x, y in q], [tuple(range(len(q)))], worn(name, color, keep)) for q in polys]
def strip(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

ARROW = [(-1.2, -0.14), (0.45, -0.14), (0.45, -0.42), (1.25, 0), (0.45, 0.42), (0.45, 0.14), (-1.2, 0.14)]

def hazard_box(w, d):
    o = flat_mark([strip(-w / 2, -d / 2, w / 2, -d / 2 + 0.12), strip(-w / 2, d / 2 - 0.12, w / 2, d / 2), strip(-w / 2, -d / 2, -w / 2 + 0.12, d / 2), strip(w / 2 - 0.12, -d / 2, w / 2, d / 2)], "paint_y", "#a8883a", 0.75); q = []
    for i in range(-14, 15):
        x = i * 0.36; a = [(x - d / 2, -d / 2), (x + 0.12 - d / 2, -d / 2), (x + 0.12 + d / 2, d / 2), (x + d / 2, d / 2)]
        if a[0][0] > -w / 2 and a[2][0] < w / 2: q.append(a)
    return o + flat_mark(q, "paint_y", "#a8883a", 0.75)


def marks_stop():
    t = text("STOP", 0.95, (0, 0, 0.003), worn("paint_w", "#a9a89f"), (0, 0, 0)); return [t] + flat_mark([strip(-1.4, -0.72, 1.4, -0.58), strip(-1.4, 0.56, 1.4, 0.7)], "paint_y", "#a8883a", 0.75)


def guard():
    o = []
    for x in (-1.4, 0, 1.4): o += [box((0.13, 0.13, 0.62), (x, 0, 0), bevel=0.012, mat=YELLOW()), bar((0.26, 0.26, 0.015), (x, 0, 0), mat=STEEL())]
    for z in (0.2, 0.44): o.append(box((3.0, 0.07, 0.14), (0, -0.085, z), bevel=0.02, mat=YELLOW()))
    b = o[-1]; kit.dent(b, 0.05, 1.3, 3, 0); return o


def floor():
    s = kit.Sheet("art/props/fulfilment_floor"); y = -90
    for name, make, turn in [("fulfilment_belt_still_1", lambda: belt_still(1), 0), ("fulfilment_belt_still_2", lambda: belt_still(6), y), ("fulfilment_belt_gate_1", lambda: gate(1), 0), ("fulfilment_belt_gate_2", lambda: gate(2), y), ("control_booth", booth, 0), ("tote_charger", charger, 0), ("tote_charger_dead", lambda: charger("dead"), 0), ("tote_charger_torn", lambda: charger("torn"), 0), ("tote_dead", wreck, 0), ("picker_rail", rail, 0),
            ("floor_arrow_1", lambda: flat_mark([ARROW], "paint_w", "#a9a89f"), 0), ("floor_arrow_2", lambda: flat_mark([ARROW], "paint_w", "#a9a89f"), 90), ("floor_arrow_3", marks_stop, 0), ("floor_arrow_4", lambda: hazard_box(3.4, 1.8), 0), ("fulfilment_guard_1", guard, 0), ("fulfilment_guard_2", guard, y)]:
        o = make(); s.still(name, o, turn=turn); kit.drop(*o)
    s.save()


# ---------------------------------------------------------------- goods, lights, cold

def forklift():
    pt = skin("fork_paint", "#9a6a26", 0, 0.4, wear=0.8, rust=0.4, grime=0.6, frost=0.35); dk, st, rb = DARK(), STEEL(), RUBBER(); o = []
    o += [box((1.25, 0.95, 0.5), (-0.55, 0, 0.18), bevel=0.05, mat=pt), box((0.42, 0.98, 0.72), (-1.1, 0, 0.3), bevel=0.12, mat=dk), box((0.7, 0.8, 0.22), (-0.72, 0, 0.66), bevel=0.05, mat=pt), box((0.46, 0.46, 0.1), (-0.6, 0, 0.88), bevel=0.04, mat=BLACK()), box((0.1, 0.46, 0.5), (-0.86, 0, 0.9), (0, -10, 0), 0.04, BLACK()), box((0.2, 0.9, 0.62), (0.05, 0, 0.45), bevel=0.03, mat=pt)]
    for x, r in ((-1.0, 0.2), (0.1, 0.25)):
        for y in (-0.44, 0.44): o += [cyl(r, 0.2, (x, y + 0.1, r), (90, 0, 0), bevel=0.03, mat=rb), cyl(r * 0.55, 0.21, (x, y + 0.105, r), (90, 0, 0), mat=st)]
    for y in (-0.42, 0.42): o += [pipe([(0.12, y, 0.95), (-0.12, y, 2.05), (-1.12, y, 2.08), (-1.2, y, 0.9)], 0.028, dk, False)]
    for x in (-0.2, -0.4, -0.6, -0.8, -1.0): o.append(bar((0.035, 0.86, 0.03), (x, 0, 2.06), mat=dk))
    for y in (-0.34, 0.34): o += [bar((0.09, 0.08, 2.1), (0.36, y, 0.06), mat=dk), bar((0.05, 0.05, 2.0), (0.43, y * 0.82, 0.1), mat=st), box((1.1, 0.12, 0.035), (0.98, y * 0.75, 0.12), bevel=0.01, mat=st), bar((0.05, 0.12, 0.5), (0.47, y * 0.75, 0.12), mat=st)]
    for z in (0.3, 0.6, 1.1, 2.08): o.append(bar((0.06, 0.76, 0.06), (0.4, 0, z), mat=dk))
    for y in (-0.05, 0.05): o.append(pipe([(0.38, y, 0.3), (0.38, y, 2.1)], 0.012, rb, False))
    o += [cyl(0.02, 0.4, (-0.1, 0, 0.95), (0, -35, 0), mat=dk), kit._done(kit.lathe([(0.15, -0.012), (0.17, 0), (0.15, 0.012), (0.135, 0), (0.15, -0.012)], mat=rb), (-0.3, 0, 1.28), (0, -35, 0)), box((0.12, 0.12, 0.05), (-0.95, -0.2, 2.1), mat=dk), cyl(0.045, 0.1, (-0.95, -0.2, 2.15), mat=lamp("amber", "#ffab3d")), text("9", 0.34, (-0.6, -0.482, 0.44), skin("number", "#b5a98c", grime=0.5))]
    rnd = random.Random(5); o += [inst(pallet(0.6), (0.95, 0, 0.14), 90, 0.86)] + [inst(a, (0.92 + dx, dy, 0.27), r) for a, dx, dy, r in zip(cartons(0.6), (0.2, -0.2, 0.25), (0.2, -0.15, -0.28), (4, 80, 20))]; o.append(icicles(-1.1, -0.2, -0.43, 2.05, 9, rnd, 0.25)); return o


def cage():
    st = skin("cage", "#6a7276", 0.6, 0.4, wear=0.3, rust=0.5, frost=0.4); o = [bar((0.8, 0.7, 0.03), (0, 0, 0.16), mat=st)]
    for x in (-0.38, 0.38):
        for y in (-0.33, 0.33): o += [bar((0.03, 0.03, 0.95), (x, y, 0.16), mat=st), cyl(0.06, 0.03, (x * 0.85, y * 0.8 + 0.015, 0.06), (90, 0, 0), mat=RUBBER())]
    for k in range(6):
        z = 0.3 + k * 0.15
        for y in (-0.33, 0.33): o.append(bar((0.78, 0.01, 0.01), (0, y, z), mat=st))
        for x in (-0.38, 0.38): o.append(bar((0.01, 0.68, 0.01), (x, 0, z), mat=st))
    for k in range(1, 7):
        for y in (-0.33, 0.33): o.append(bar((0.01, 0.01, 0.9), (-0.38 + k * 0.11, y, 0.18), mat=st))
        for x in (-0.38, 0.38): o.append(bar((0.01, 0.01, 0.9), (x, -0.33 + k * 0.095, 0.18), mat=st))
    rnd = random.Random(8); small = cartons(0.55); return o + [inst(small[i], (dx, dy, z), rnd.uniform(-15, 15), 0.8, rx=r) for i, dx, dy, z, r in ((0, -0.18, 0.1, 0.19, 0), (5, 0.17, -0.05, 0.19, 0), (3, -0.05, 0, 0.45, 4), (2, 0.2, 0.12, 0.5, 20), (4, 0, -0.04, 0.82, -12))]


def pile(seed, spots, frost=0.6):
    """Parcels by (kind, x, y, z, turn, tip)."""
    small = cartons(frost) + [tote(frost=frost, name="tp"), tote("#3d4a50", open_=True, frost=frost, name="tq")]; return [inst(small[k], (x, y, z), t, rx=tip) for k, x, y, z, t, tip in spots]


def goods():
    s = kit.Sheet("art/props/fulfilment_goods"); rnd = random.Random(11)
    def stack(): p = pallet(0.7); return [inst(p, (rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03), i * 0.146), rnd.uniform(-3, 3)) for i in range(7)]
    def broken():
        wood = skin("pallet0.7", "#6f5b43", frost=0.7, grime=0.5, vary=0.25); return [inst(pallet(0.7), (0, 0, 0), 18)] + [box((1.0, 0.12, 0.022), (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.7, 0.7), 0.16 * (i % 2)), (0, 6 * (i % 2), rnd.uniform(0, 180)), 0.003, wood) for i in range(4)]
    snow = lambda x, y, r: drift(x, y, r * 2, r * 1.5, 0.12, r)
    hand = lambda: (lambda h: (kit.place(h, rot=(0, 0, 20)), kit.weather(h, rust=0.6, grime=0.7, fade=0.6), hoar_all(h, 0.35), [h])[-1])(kit.ph_model("hand_truck"))
    for name, make in [("pallet_1", stack), ("pallet_2", lambda: cells(20, 4)), ("pallet_3", lambda: mixed(21, 0.95, 0.5, False, 0.6) + pile(12, [(2, 0.2, -0.72, 0, 35, 0), (4, -0.45, -0.68, 0, -12, 90)]) + [snow(0.5, -0.5, 0.3)]), ("pallet_4", broken),
            ("fulfilment_load_1", lambda: mixed(15, 1.85, 0.35)), ("fulfilment_load_2", lambda: cells(18, 4, False, 2)), ("fulfilment_load_3", lambda: crated(5)), ("fulfilment_load_4", taken), ("fulfilment_load_5", lambda: cells(33, 2, False, 0, True)), ("fulfilment_load_6", lambda: mixed(48, 1.45, 0.4)),
            ("parcels_1", lambda: pile(1, [(1, -0.12, 0.1, 0, 5, 0), (3, 0.26, -0.26, 0, 30, 0), (5, -0.36, -0.28, 0, -12, 0), (0, -0.1, 0.1, 0.382, 24, 0), (2, 0.24, -0.24, 0.462, 50, 0), (4, 0.02, 0.1, 0.664, 8, 0)])),
            ("parcels_2", lambda: pile(2, [(3, -0.7, 0.1, 0, 3, 0), (1, -0.15, 0.15, 0, -4, 0), (1, 0.5, 0.12, 0, 5, 0), (3, -0.68, 0.1, 0.462, -6, 0), (4, -0.1, 0.14, 0.382, 6, 0), (0, 0.5, 0.1, 0.382, 30, 0), (0, -0.66, 0.1, 0.925, 12, 0), (5, -0.4, -0.34, 0, 40, 0), (2, 0.3, -0.36, 0, 15, 0), (6, 0.8, -0.3, 0, 70, 0), (2, -0.1, 0.12, 0.605, 60, 0)])),
            ("parcels_3", lambda: pile(3, [(2, -0.7, 0.2, 0, 15, 0), (0, 0.1, -0.3, 0, 70, 0), (4, 0.55, 0.35, 0.1, 30, 28), (5, -0.2, 0.55, 0, 100, 0), (2, 0.75, -0.45, 0.2, 10, -90)]) + [snow(0.3, 0.1, 0.35)]),
            ("parcels_4", lambda: pile(4, [(1, -0.4, 0.4, 0, 10, 0), (3, 0.35, 0.45, 0, -20, 0), (1, 0.3, -0.25, 0, 60, 0), (6, -0.5, -0.3, 0, -30, 0), (3, 0.0, 0.1, 0.3, 40, 18), (0, -0.35, 0.35, 0.4, 5, -12), (0, 0.8, 0.1, 0, 0, 0), (5, 0.1, -0.75, 0, 35, 0), (2, -0.85, 0.15, 0, 55, 0), (4, 0.35, -0.2, 0.42, -40, 8), (7, 0.75, -0.7, 0.0, 20, 0), (2, 0.05, 0.1, 0.78, 10, 14)]) + [snow(-0.6, 0.6, 0.4), snow(0.6, -0.5, 0.3)]),
            ("parcels_5", lambda: pile(5, [(6, 0, 0.05, 0, 8, 0), (6, 0.03, 0.03, 0.32, -5, 0), (2, -0.3, -0.38, 0, 30, 0)])),
            ("forklift", forklift), ("fulfilment_cage", cage), ("fulfilment_hand_truck", hand)]:
        o = make(); s.still(name, o); kit.drop(*o)
    s.save()


def strip_lamp(state):
    """Hangs at 3.3 m on wires that go up out of the light. `state` is on, half or dead."""
    top = skin("hanger", "#6a7175", 0.3, vary=0.2); hood = skin("hood", "#7d868a", 0.2, grime=0.5, rust=0.4, dust=0.5); o = []; tilt = 0 if state != "dead" else 14; H = 3.3 if not tilt else 2.9
    o += [box((2.6, 0.17, 0.06), (0, 0, 0), bevel=0.02, mat=hood), box((2.6, 0.1, 0.07), (0, 0, 0.05), bevel=0.02, mat=hood)]
    for y in (-0.095, 0.095):
        for x in (-0.63, 0.63):
            on = state == "on" or (state == "half" and (x < 0 or y > 0)); o.append(cyl(0.032, 1.2, (x - 0.6, y, -0.03), (0, 90, 0), bevel=0, seg=10, mat=lamp("tube", "#cfe2ff") if on else skin("tube_off", "#8c9294", vary=0.1)))
    for x in (-1.29, 1.29): o.append(bar((0.03, 0.26, 0.07), (x, 0, -0.065), mat=hood))
    from mathutils import Euler, Matrix
    j = kit.join(o, "strip"); j.data.transform(Matrix.Translation((0, 0, H)) @ Euler((0, math.radians(tilt), 0)).to_matrix().to_4x4()); o = [j]
    for x in (-1.0, 1.0):
        if tilt and x > 0: o.append(cable((x, 0, 8), (0.7, 0.1, 3.9), 0.1, 0.012, top)); continue
        o += [pipe([(x, 0, H + (0.1 if not tilt else 0.35)), (x, 0, 8)], 0.012, top, False), cyl(0.03, 0.07, (x, 0, H + (0.08 if not tilt else 0.3)), bevel=0.006, seg=8, mat=hood)]
    o.append(pipe([(0.2, 0.02, H + (0.1 if not tilt else 0.05)), (0.45, 0.05, H + 0.5), (0.98, 0.02, H + 1.3), (1.0, 0.02, 8)] if not tilt else [(0.2, 0.02, H + 0.05), (0.45, 0.05, H + 0.9), (0.3, 0.03, H + 1.6), (0.3, 0, 8)], 0.014, BLACK()))
    if not tilt: o.append(icicles(-1.2, 1.2, 0.14, H + 0.02, 12, random.Random(1), 0.14))
    return o


def lights():
    s = kit.Sheet("art/props/fulfilment_lights")
    for name, state, turn in (("strip_light_1", "half", 0), ("strip_light_2", "on", -90), ("fulfilment_strip_dead_1", "dead", 0), ("fulfilment_strip_dead_2", "dead", -90)): o = strip_lamp(state); s.still(name, o, turn=turn); vanish(s, name, 4.4, 7.7); kit.drop(*o)
    s.save()


def fan(r, n=5):
    """Blades that repeat every 1/n turn, facing +Z."""
    o = [cyl(r * 0.22, 0.05, mat=DARK(), seg=16)]
    for i in range(n):
        a = i * 2 * PI / n; o.append(kit.grid(lambda u, v, a=a: ((r * (0.2 + 0.78 * u)) * math.cos(a + (v - 0.5) * (0.55 + 0.3 * u)), (r * (0.2 + 0.78 * u)) * math.sin(a + (v - 0.5) * (0.55 + 0.3 * u)), 0.03 + 0.05 * (v - 0.5)), 5, 4, 0.006, skin("blade", "#596367", 0.4, space="object", grime=0.4)))
    return kit.join(o, "fan")


def coolers():
    s = kit.Sheet("art/props/fulfilment_coolers"); case = skin("cooler", "#77838a", 0.2, 0.55, space="object", streaks=0.5, grime=0.4, frost=0.5, rust=0.2); rnd = random.Random(7); bk = kit.paint("void", rgb("#1d2023"), vary=0); M["void"] = bk
    leg = [bar((0.09, 0.09, 1.25), (x, y, 0), mat=STEEL()) for x in (-1.36, 1.36) for y in (-0.33, 0.33)] + [bar((2.8, 0.07, 0.07), (0, y, 0.5), mat=STEEL()) for y in (-0.33, 0.33)]
    body = [box((3.0, 0.8, 1.2), (0, 0.02, 1.25), bevel=0.03, mat=case), box((3.04, 0.96, 0.09), (0, 0, 1.17), bevel=0.02, mat=STEEL()), box((3.02, 0.84, 0.06), (0, 0.02, 2.44), bevel=0.015, mat=DARK())]
    fans = []
    for x in (-0.95, 0, 0.95):
        body += [cyl(0.41, 0.02, (x, -0.385, 1.85), (90, 0, 0), bevel=0, mat=bk), kit._done(kit.lathe([(0.44, 0), (0.44, 0.09), (0.40, 0.09), (0.40, 0)], mat=STEEL()), (x, -0.38, 1.85), (90, 0, 0))]
        for r in (0.14, 0.24, 0.34): body.append(kit._done(kit.lathe([(r - 0.005, 0), (r, 0.005), (r + 0.005, 0), (r, -0.005), (r - 0.005, 0)], mat=STEEL(), seg=24), (x, -0.475, 1.85), (90, 0, 0), angle=None))
        for a in (0, 45, 90, 135): body.append(bar((0.84, 0.008, 0.01), (0, 0, -0.005), (0, a, 0), STEEL())); body[-1].location = (x, -0.475, 1.85)
        f = fan(0.38); f.location = (x, -0.415, 1.85); f.rotation_euler = (PI / 2, 0, 0); fans.append(f)
    for z in (1.35, 1.5, 1.65, 1.8, 1.95, 2.1, 2.25): body.append(bar((0.012, 0.6, 0.05), (1.505, 0.02, z), (0, -25, 0), DARK()))
    body += [icicles(-1.45, 1.45, -0.46, 1.18, 90, rnd, 0.75), icicles(-0.4, 0.4, 1.5, 1.18, 16, rnd, 0.5, "y"), pipe([(1.2, 0.3, 2.45), (1.2, 0.3, 2.62), (0.2, 0.34, 2.62), (-1.6, 0.34, 2.62), (-1.62, 0.34, 0.05)], 0.05, skin("lagging", "#96a4aa", 0, grime=0.3, frost=0.8, vary=0.3), False, seg=10), box((0.3, 0.06, 0.4), (1.2, -0.4, 0.72), bevel=0.02, mat=DARK()), bar((0.14, 0.01, 0.04), (1.2, -0.436, 1.0), mat=lamp("amber", "#ffab3d")), text("-24", 0.13, (1.2, -0.44, 0.86), lamp("amber", "#ffab3d"))]
    still, snow = kit.join(leg + body, "cooler"), drift(-0.1, -0.35, 1.6, 0.75, 0.24, 2)
    def spin(i):
        for k, f in enumerate(fans): f.rotation_euler.y = -(i / 4) * 2 * PI / 5 + k * 0.4
    s.anim("cooler_unit_1", [still, snow, *fans], 4, spin, fps=12, dirs=1); kit.drop(still, snow, *fans)
    f = fan(0.7); f.location = (0, 0, 2.17); still = kit.join(condenser(), "condenser")
    def turn(i): f.rotation_euler.z = -(i / 4) * 2 * PI / 5
    s.anim("cooler_unit_2", [still, f], 4, turn, fps=12, dirs=1); kit.drop(still, f)
    for name, state in (("cooler_open", "open"), ("cooler_dead", "dead"), ("cooler_tarp", "tarp")): o = condenser(state); s.still(name, o); kit.drop(*o)
    s.save()


def condenser(state="on"):
    """The box that sheds the heat. `state` is on, open (its front lies on the floor), dead or tarp."""
    rnd = random.Random(7); dead = state == "dead"; under_ = state == "tarp"; bk = kit.paint("void", rgb("#1d2023"), vary=0); case = M["cooler"] if not dead else skin("cooler_dead", "#6a6d6a", 0.15, 0.3, space="object", streaks=0.8, grime=0.75, rust=0.42, frost=0.25); slat = STEEL() if not dead else skin("slat_dead", "#5f6260", 0.2, 0.2, rust=0.5, grime=0.7)
    o = [box((1.9, 1.9, 0.12), (0, 0, 0.05), bevel=0.02, mat=STEEL()), box((1.5, 1.5, 0.08) if under_ else (1.92, 1.92, 0.08), (0, 0, 1.85 if under_ else 1.9), bevel=0.02, mat=DARK()), cyl(0.8, 0.2, (0, 0, 1.96), bevel=0.02, seg=40, mat=case), cyl(0.74, 0.02, (0, 0, 2.15), bevel=0, seg=40, mat=bk)]
    o += [box((1.84, 1.84, 1.68 if under_ else 1.75), (0, 0, 0.17), bevel=0.04, mat=case)] if state != "open" else [bar(q, at, mat=m) for q, at, m in (((1.84, 0.04, 1.75), (0, 0.9, 0.17), bk), ((0.04, 1.84, 1.75), (0.9, 0, 0.17), case), ((0.04, 1.84, 1.75), (-0.9, 0, 0.17), case), ((1.84, 0.06, 0.16), (0, -0.89, 1.76), case), ((1.84, 1.84, 0.03), (0, 0, 0.17), DARK()))]
    def louvres(skip=()):
        return [bar((1.5, 0.02, 0.07), (0, -0.925, 0.45 + i * 0.075), (-28 + (rnd.uniform(-22, 30) if dead and rnd.random() < 0.3 else 0), 0, rnd.uniform(-3, 3) if dead else 0), slat) for i in range(17) if i not in skip]
    for face in (0, 90):
        if face == 0 and state == "open": continue
        gone = {0: (9, 10, 11), 90: (4,)}[face] if dead else ()
        if gone: o.append(bar((1.42, 0.012, 0.075 * len(gone) + 0.06), (0, -0.922, 0.43 + gone[0] * 0.075), mat=bk)); o[-1].data.transform(kit.Euler((0, 0, math.radians(face))).to_matrix().to_4x4())
        for b in louvres(gone): b.data.transform(kit.Euler((0, 0, math.radians(face))).to_matrix().to_4x4()); o.append(b)
    for r in (0.25, 0.45, 0.65): o.append(kit._done(kit.lathe([(r - 0.007, 0), (r, 0.007), (r + 0.007, 0), (r, -0.007), (r - 0.007, 0)], mat=slat, seg=36), (0, 0, 2.24), angle=None))
    for a in range(0, 180, 30): o.append(bar((1.54, 0.012, 0.012), (0, 0, 2.23), (0, 0, a), slat))
    o.append(pipe([(-0.7, 0.95, 0.4), (-0.7, 1.05, 0.4), (-0.7, 1.05, 0.05)], 0.06, STEEL()))
    if state in ("on", "tarp"): o += [box((0.34, 0.08, 0.44), (-0.6, -0.95, 1.35), bevel=0.02, mat=DARK()), bar((0.18, 0.01, 0.04), (-0.6, -0.995, 1.62), mat=lamp("amber", "#ffab3d")), bar((0.18, 0.01, 0.04), (-0.6, -0.995, 1.52), mat=lamp("red", "#ff3020")), icicles(-0.9, 0.9, -0.96, 1.9, 20, rnd, 0.2)]
    if state != "on" and state != "open": f = fan(0.7); f.location = (0, 0, 2.17); f.rotation_euler = (0.05 if dead else 0, 0, 0.5); o.append(f)
    if dead:
        o += [box((0.34, 0.08, 0.44), (-0.6, -0.95, 1.35), (0, 14, 0), 0.02, DARK()), pipe([(-0.55, -0.99, 1.38), (-0.5, -1.04, 1.1), (-0.62, -1.03, 0.8), (-0.55, -1.02, 0.6)], 0.011, BLACK()), pipe([(-0.66, -0.99, 1.38), (-0.72, -1.03, 1.2), (-0.7, -1.02, 0.98)], 0.011, skin("jump_red", "#7a2f24", dust=0.2)), drift(0.35, -1.08, 0.9, 0.3, 0.12, 5, tone="#6e5a48")]
        o += [bar((1.5, 0.02, 0.07), at, (-80, 0, rz), slat) for at, rz in (((0.2, -1.3, 0.04), 12), ((-0.3, -1.22, 0.03), -24))] + [text("DEAD", 0.3, (0.25, -0.955, 0.93), skin("chalk", "#b7b2a6", vary=0.3), (90, -6, 0), 1.1)]
    if state == "open":
        cop, ice = skin("copper", "#a06a45", 0.8, vary=0.3), ICE(); run = [((-0.62 if (i // 2 + i) % 2 == 0 else 0.55), -0.62, 0.42 + (i // 2) * 0.12) for i in range(22)]
        o += [bar((1.4, 0.3, 1.4), (-0.02, -0.4, 0.3), mat=skin("fins", "#7e8a90", 0.4, vary=0.3, frost=0.9)), pipe(run, 0.026, cop, False), cyl(0.21, 0.5, (0.5, -0.66, 0.2), bevel=0.06, seg=20, mat=BLACK()), pipe([(0.5, -0.7, 0.68), (0.5, -0.76, 0.95), (0.2, -0.74, 1.1), (0.1, -0.66, 1.2)], 0.022, cop), icicles(-0.8, 0.8, -0.93, 1.78, 26, rnd, 0.3), icicles(-0.6, 0.55, -0.66, 0.44, 16, rnd, 0.2)]
        lid = [box((1.7, 1.6, 0.05), bevel=0.01, mat=case)] + [bar((1.5, 0.07, 0.02), (0, -0.62 + i * 0.075, 0.05), (28, 0, 0), slat) for i in range(17)]; lid = kit.join(lid, "lid"); lid.data.transform(kit.Euler((math.radians(1.5), 0, math.radians(17))).to_matrix().to_4x4()); lid.location = (0.15, -2.05, 0.05); o.append(lid)
        o += [drift(-0.45, -1.2, 0.95, 0.5, 0.16, 4), drift(0.7, -1.1, 0.5, 0.3, 0.1, 6), cyl(0.05, 0.13, (-0.55, -0.78, 1.5), bevel=0.02, seg=14, mat=YELLOW()), kit.ball(0.045, (-0.55, -0.78, 1.47), mat=lamp("work", "#ffc27a", 1.0)), pipe([(-0.55, -0.78, 1.62), (-0.55, -0.86, 1.8), (-0.75, -0.98, 1.3), (-0.95, -1.05, 0.03), (-1.2, -1.5, 0.02)], 0.011, BLACK())]
    if state == "tarp":
        cloth = skin("tarp_blue", "#4f6f86", grime=0.5, dust=0.3, streaks=0.4, vary=0.3, frost=0.4); n3 = kit.noise3; tie = 1.12
        def lie(u, v, out=0.0):
            """`u` runs around, `v` from the middle of the top to the hem. A band of rope pulls it in."""
            a = 2 * PI * u; c, q = math.cos(a), math.sin(a); R = 1.05 / (abs(c) ** 12 + abs(q) ** 12) ** (1 / 12); edge = 0.45
            if v < edge: r = R * v / edge; return (r * c, r * q, 1.99 + (0.28 if r < 0.82 else 0.28 * max(0, 1 - (r - 0.82) / 0.3)) + 0.025 * n3(r * c * 3, r * q * 3, 5) - 0.05 * (r / R) ** 6)
            low = (v - edge) / (1 - edge); drop = low * (1.62 + 0.22 * n3(c * 2, q * 2, 8)); z = 1.94 - drop; pull = math.exp(-((z - tie) / 0.16) ** 2)
            r = R + 0.03 + 0.12 * low + (0.055 * low ** 0.6 * math.sin(a * 19 + 3 * n3(c * 2, q * 2, 3)) + 0.05 * n3(c * 3, q * 3, z * 2)) * (1 - 0.75 * pull) - 0.05 * pull + out
            return (r * c, r * q, max(0.03, z))
        rope = skin("rope", "#8a7c5e", dust=0.3); at_tie = lambda u: 0.45 + 0.55 * (1.94 - tie) / (1.62 + 0.22 * n3(math.cos(2 * PI * u) * 2, math.sin(2 * PI * u) * 2, 8))
        ring = [lie(k / 72, at_tie(k / 72), 0.018) for k in range(73)]; x, y, z = lie(0.79, at_tie(0.79), 0.03)
        o += [kit.grid(lie, 220, 70, 0.008, cloth, name="tarp"), pipe(ring, 0.017, rope), pipe([(x, y, z), (x + 0.02, y - 0.05, z - 0.25), (x - 0.03, y - 0.06, z - 0.55)], 0.015, rope), pipe([(x, y, z), (x + 0.07, y - 0.05, z - 0.2), (x + 0.09, y - 0.06, z - 0.38)], 0.015, rope), drift(0.1, -1.28, 1.2, 0.22, 0.12, 9)]
    return o


def time_clock():
    """The clock on the left, the rack of cards on the right, both on two posts."""
    rnd = random.Random(33); case = skin("clock", "#84898a", 0.15, 0.2, wear=0.35, grime=0.45, vary=0.15); plate = skin("clock_plate", "#4d5b60", 0.2, 0.35, wear=0.3, grime=0.5, rust=0.2, frost=0.2); void = kit.paint("void", rgb("#1b1d1f"), vary=0); hot = lamp("amber", "#ffab3d")
    o = [bar((0.07, 0.07, 1.86), (x, 0.06, 0), mat=STEEL()) for x in (-0.38, 0.38)] + [box((0.13, 0.4, 0.035), (x, 0, 0), bevel=0.008, mat=STEEL()) for x in (-0.38, 0.38)]
    o += [box((0.88, 0.04, 1.02), (0, 0.0, 0.84), bevel=0.01, mat=plate), chevrons(0.84, 0.13, (0, -0.012, 0.42)), bar((0.84, 0.03, 0.05), (0, 0.03, 0.2), mat=STEEL())]
    # The clock: a box with a sloping face, a screen, a slot and a tray.
    x, z = -0.21, 1.0; w, h, d, lip = 0.38, 0.52, 0.2, 0.1
    side = [(-0.02, 0), (-d, 0), (-d, h * 0.42), (-lip, h), (-0.02, h)]
    o.append(kit._mesh("clock", [(x + sx * w / 2, y, z + u) for sx in (-1, 1) for y, u in side], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), *[(i, i + 5, (i + 1) % 5 + 5, (i + 1) % 5) for i in range(5)]], case))
    run, rise = d - lip, h * 0.58; long = math.hypot(run, rise); up = (run / long, rise / long); tilt = -math.degrees(math.atan2(run, rise))
    def face(u, v, out=0.0): return (x + u, -d + v * up[0] - out * up[1], z + h * 0.42 + v * up[1] + out * up[0])
    o += [box((0.31, 0.012, 0.17), face(0, 0.105, 0.004), (tilt, 0, 0), 0.005, DARK()), bar((0.27, 0.006, 0.135), face(0, 0.122, 0.011), (tilt, 0, 0), lamp("clock_dark", "#4a2c0c", 0.35))]
    for v, parts in ((0.215, ((-0.11, 0.09),)), (0.18, ((-0.11, 0.05), (-0.045, 0.1))), (0.145, ((-0.11, 0.07), (0.0, 0.03)))):
        for u, n in parts: o.append(quads([(face(u, v, 0.016), (n, 0, 0), (0, 0.016 * up[0], 0.016 * up[1]))], hot))
    o += [bar((0.2, 0.012, 0.018), (x - 0.03, -d - 0.004, z + 0.15), mat=void), box((0.23, 0.03, 0.012), (x - 0.03, -d - 0.012, z + 0.132), bevel=0.003, mat=STEEL()), bar((0.022, 0.008, 0.022), (x + 0.13, -d - 0.004, z + 0.15), mat=hot), box((0.2, 0.055, 0.02), (x - 0.03, -d - 0.02, z + 0.05), bevel=0.004, mat=DARK())]
    o += [bar((w + 0.03, 0.15, 0.015), (x, -0.075, z + h), mat=case), pipe([(x + 0.1, -0.03, z), (x + 0.1, -0.035, 0.7), (x + 0.03, 0.02, 0.35), (x + 0.05, 0.05, 0.02)], 0.013, BLACK())]
    # Twenty slots, two by ten. One card is left.
    rx, rz, pitch = 0.225, 1.0, 0.068; o += [bar((0.36, 0.02, 0.74), (rx, -0.03, rz - 0.03), mat=void)] + [box((0.022, 0.085, 0.75), (rx + u, -0.06, rz - 0.035), bevel=0.004, mat=case) for u in (-0.18, 0, 0.18)] + [box((0.38, 0.085, 0.022), (rx, -0.06, rz + v), bevel=0.004, mat=case) for v in (-0.045, 0.7)]
    for k in range(10):
        for u in (-0.09, 0.09): o.append(bar((0.158, 0.012, 0.03), (rx + u, -0.09 + 0.0, rz + k * pitch), (-14, 0, 0), case)); o.append(bar((0.158, 0.05, 0.004), (rx + u, -0.065, rz + k * pitch), mat=STEEL()))
    card = skin("time_card", "#b79c5e", vary=0.35, grime=0.35); cz = rz + 6 * pitch; o += [box((0.115, 0.004, 0.115), (rx + 0.092, -0.083, cz + 0.004), (-9, 3, 0), 0, card), *[bar((n, 0.002, 0.004), (rx + 0.085, -0.0885 + 0.014 * j * 0.16, cz + 0.05 + j * 0.014), (-9, 3, 0), skin("ink", "#4a4336")) for j, n in enumerate((0.07, 0.05, 0.08, 0.04))]]
    o += [box((0.5, 0.012, 0.1), (0, -0.026, 1.725), bevel=0.004, mat=WHITE()), text("TIME", 0.085, (0, -0.036, 1.775), skin("print", "#23282b"), wide=1.25), box((0.96, 0.26, 0.03), (0, -0.03, 1.87), (4, 0, 0), 0.006, STEEL()), icicles(-0.44, 0.44, -0.155, 1.87, 9, rnd, 0.09)]
    return o


def clock():
    s = kit.Sheet("art/props/fulfilment_clock")
    for name, turn in (("time_clock", 0), ("time_clock_2", -90)): o = time_clock(); s.still(name, o, turn=turn); kit.drop(*o)
    s.save()


# ---------------------------------------------------------------- landmarks

GLYPHS = dict(A="0E11111F111111", C="0E11101010110E", D="1E11111111111E", E="1F10101E10101F", F="1F10101E101010", G="0E11101711110F", H="1111111F111111", I="0E04040404040E", L="1010101010101F", M="111B1515111111",
              N="11191513111111", O="0E11111111110E", P="1E11111E101010", R="1E11111E141211", S="0F10100E01011E", T="1F040404040404", U="1111111111110E", V="11111111110A04", W="1111111515150A", Y="11110A04040404",
              **{"0": "0E11131519110E", "3": "1F02040201110E", "4": "02060A121F0202", "6": "0608101E11110E", "9": "0E11110F01020C", "-": "0000001F000000"})

def dots(s, x, y, z, p, rnd=None, dead=0.0):
    """Letters of lit dots that face -Y, `p` apart. The first one has its upper left corner at (x, z)."""
    return [((x + (i * 6 + k + 0.1) * p, y, z - (j + 0.9) * p), (p * 0.8, 0, 0), (0, 0, p * 0.8)) for i, c in enumerate(s) if c != " " for j, row in enumerate(bytes.fromhex(GLYPHS[c])) for k in range(5) if row >> (4 - k) & 1 and not (rnd and rnd.random() < dead)]


def bead(points, r, mat, seg=6): return pipe(points, r, mat, False, seg=seg)


def returns():
    """The desk where Homeward takes things back. The clerk stands between the counter and the wall of hatches."""
    rnd = random.Random(44); case = skin("desk_case", "#8d8776", streaks=0.4, grime=0.55, wear=0.5, frost=0.08, vary=0.15); ochre = skin("desk_ochre", "#8a5f28", streaks=0.3, grime=0.5, wear=0.6); top = skin("desk_top", "#4f5455", 0.2, wear=0.6, grime=0.4, dust=0.2)
    dk, st, bk, void, white, paper = DARK(), STEEL(), BLACK(), kit.paint("void", rgb("#1b1d1f"), vary=0), WHITE(), skin("slip", "#a8a290", grime=0.3, vary=0.3); red = skin("return_tape", "#8c2f22", grime=0.3, vary=0.2); warm = lamp("desk_warm", "#ffc27a")
    # The counter.
    o = [bar((4.3, 0.62, 0.1), (0, -0.78, 0), mat=dk), box((4.36, 0.7, 0.9), (0, -0.8, 0.1), bevel=0.015, mat=case), box((4.44, 0.84, 0.06), (0, -0.8, 1.0), bevel=0.014, mat=top), bar((4.45, 0.03, 0.045), (0, -1.225, 1.005), mat=bk), bar((4.37, 0.012, 0.13), (0, -1.152, 0.72), mat=ochre)]
    for x in (-1.45, -0.72, 0.0, 0.72, 1.45): o.append(bar((0.014, 0.008, 0.88), (x, -1.153, 0.1), mat=bk))
    o += [bar((0.012, 0.7, 0.13), (2.182, -0.8, 0.72), mat=ochre), homeward.mark(0.44, (-1.8, -1.156, 0.42), (90, 0, 0), ochre), bar((0.5, 0.006, 0.34), (1.08, -1.156, 0.3), (0, 2, 0), white)]
    for k, t in enumerate(("PLEASE HAVE", "YOUR RECEIPT", "READY")): o.append(text(t, 0.075, (1.08, -1.163, 0.565 - k * 0.095), bk))
    for x in (0.2, 0.5, -0.5): o.append(bar((0.14, 0.004, 0.2), (x, -1.157, rnd.uniform(0.2, 0.45)), (0, rnd.uniform(-9, 9), 0), paper))
    # The screen: a frame, cracks and tape. Nothing in it is translucent, so that the clerk shows through.
    for x in (-2.12, -0.82, 1.02, 2.12): o.append(bar((0.05, 0.05, 0.86), (x, -0.98, 1.06), mat=st))
    for x0, x1 in ((-2.12, -0.82), (1.02, 2.12)): o += [bar((x1 - x0, 0.04, 0.04), ((x0 + x1) / 2, -0.98, z), mat=st) for z in (1.06, 1.88)]
    o.append(box((4.32, 0.09, 0.1), (0, -0.98, 1.9), bevel=0.012, mat=ochre)); hub = (1.5, 1.52); crack = skin("crack", "#8fa3a6", vary=0.1)
    for k in range(9): a = k * 0.7 + rnd.uniform(-0.2, 0.2); far = rnd.uniform(0.18, 0.4); q = (hub[0] + math.cos(a) * far, hub[1] + math.sin(a) * far * 0.8); o.append(bead([(hub[0], -0.98, hub[1]), ((hub[0] + q[0]) / 2 + 0.02, -0.98, (hub[1] + q[1]) / 2 - 0.02), (q[0], -0.98, q[1])], 0.004, crack, 4))
    o += [bar((0.62, 0.004, 0.05), (1.5, -0.987, 1.5), (0, 38, 0), skin("tape", "#a58a5c")), bar((0.55, 0.004, 0.05), (1.52, -0.99, 1.48), (0, -30, 0), skin("tape", "#a58a5c"))]
    for x in (-1.9, -1.55, -1.2): o.append(bar((0.21, 0.004, 0.28), (x, -0.99, 1.18 + rnd.uniform(0, 0.1)), (0, rnd.uniform(-5, 5), 0), paper))
    # What stands on it.
    o += [box((0.62, 0.5, 0.05), (-0.05, -0.82, 1.06), bevel=0.012, mat=st), bar((0.54, 0.42, 0.012), (-0.05, -0.82, 1.11), mat=bk), box((0.22, 0.09, 0.1), (-0.05, -1.12, 1.06), (18, 0, 0), 0.01, dk), quads(dots("0-0", -0.115, -1.185, 1.135, 0.0085), warm)]
    o += [box((0.26, 0.3, 0.2), (0.66, -0.85, 1.06), bevel=0.02, mat=dk), kit.grid(lambda u, v: (0.57 + 0.18 * u, -1.0 - 0.24 * math.sin(min(1, v * 1.4) * PI / 2), 1.2 + 0.05 * math.sin(v * PI) - 0.62 * max(0, v - 0.3) ** 1.2), 3, 14, 0.003, paper)]
    o += [pipe([(0.4, -0.7, 1.08), (0.36, -0.82, 1.1), (0.32, -1.0, 1.08), (0.3, -1.24, 1.0), (0.34, -1.26, 0.7), (0.28, -1.24, 0.55)], 0.011, bk), box((0.07, 0.09, 0.15), (0.28, -1.25, 0.42), (10, 0, 0), 0.018, dk), bar((0.045, 0.006, 0.02), (0.28, -1.288, 0.47), mat=lamp("red", "#ff3020"))]
    small = cartons(0.1); tag = lambda x, y, z: [bar((0.18, 0.002, 0.045), (x, y, z), (0, rnd.uniform(-8, 8), 0), red)]
    for k, x, y, z, t in ((1, 1.72, -0.72, 1.06, 6), (0, 1.66, -0.7, 1.445, -14), (2, 1.3, -0.68, 1.06, 25), (4, -1.7, -0.72, 1.06, -5), (2, -1.62, -0.7, 1.285, 30)): o.append(inst(small[k], (x, y, z), t))
    # A roller way takes what is handed in back to the wall.
    for x in (-2.16, -1.66): o.append(bar((0.04, 1.35, 0.1), (x, 0.25, 0.72), mat=st))
    for i in range(12): o.append(cyl(0.028, 0.46, (-2.14, -0.36 + i * 0.112, 0.79), (0, 90, 0), bevel=0, seg=10, mat=st))
    for x in (-2.16, -1.66):
        for y in (-0.3, 0.8): o.append(bar((0.04, 0.04, 0.72), (x, y, 0), mat=st))
    o += [inst(small[3], (-1.9, 0.3, 0.83), 8), *tag(-1.9, 0.055, 1.05)]
    # The wall, and one hatch for each answer on the slip.
    o += [box((4.4, 0.3, 2.5), (0, 1.2, 0), bevel=0.015, mat=case), bar((4.42, 0.32, 0.16), (0, 1.2, 0), mat=dk), bar((4.41, 0.31, 0.12), (0, 1.2, 2.3), mat=ochre), box((4.46, 0.4, 0.07), (0, 1.18, 2.5), bevel=0.015, mat=dk)]
    for i, (x, t) in enumerate(((-1.42, "NOT WANTED"), (0.0, "NOT AS DESCRIBED"), (1.42, "NOT THERE"))):
        o += [bar((1.14, 0.01, 1.2), (x, 1.046, 0.45), mat=void)] + [box((0.07, 0.1, 1.32), (x + s * 0.6, 1.02, 0.4), bevel=0.01, mat=st) for s in (-1, 1)] + [box((1.27, 0.1, 0.07), (x, 1.02, z), bevel=0.01, mat=st) for z in (0.38, 1.65)]
        o += [bar((1.24, 0.008, 0.18), (x, 1.044, 1.84), mat=white), text(t, 0.115 if i != 1 else 0.1, (x, 1.036, 1.93), bk, wide=1.1 if i != 1 else 0.92)]
        shut = (0.35, 0.72, 0.1)[i]
        for k in range(int(shut / 0.09)): o.append(box((1.13, 0.03, 0.085), (x, 1.02, 1.56 - k * 0.09), (0, (0, 0, 2)[i], 0), 0.01, case))
    for k, x, y, z, t, tip in ((1, -1.6, 1.0, 0.46, 4, 0), (3, -1.1, 0.98, 0.46, -8, 0), (2, -1.5, 0.94, 0.85, 20, 0), (0, 0.15, 0.98, 0.46, 10, 0), (5, -0.3, 0.95, 0.46, -14, 0)) + tuple((rnd.randrange(6), 1.42 + rnd.uniform(-0.42, 0.42), rnd.uniform(0.7, 1.0), 0.46 + 0.075 * q, rnd.uniform(0, 90), rnd.uniform(-22, 12)) for q in range(13)) + ((2, 1.1, 0.55, 0, 30, 0), (0, 1.6, 0.42, 0, -20, 0), (5, 1.95, 0.6, 0, 12, 90), (4, 1.3, 0.22, 0, 70, 0)): o.append(inst(small[k], (x, y, z), t, rx=tip))
    # The sign, and the only warm lamp in the building.
    o += [box((3.3, 0.24, 0.56), (0, 1.1, 2.62), bevel=0.03, mat=dk), bar((3.34, 0.26, 0.04), (0, 1.1, 2.6), mat=ochre), bar((3.34, 0.26, 0.04), (0, 1.1, 3.16), mat=ochre), text("RETURNS", 0.46, (0.22, 0.972, 2.9), lamp("sign_warm", "#ffcf94", 0.95), wide=1.25), homeward.mark(0.36, (-1.33, 0.972, 2.9), (90, 0, 0), lamp("sign_mark", "#ff9d3c", 0.9))]
    o += [bead([(-1.0, 1.1, 2.55), (-1.0, 1.1, 2.72), (-1.0, 0.2, 2.72), (-1.0, 0.02, 2.62)], 0.018, dk), kit.lathe([(0.03, 2.62), (0.06, 2.6), (0.2, 2.44), (0.21, 2.42), (0.18, 2.42), (0.05, 2.57)], (-1.0, 0.02, 0), mat=ochre, seg=24), kit.ball(0.06, (-1.0, 0.02, 2.46), mat=warm)]
    o += [pipe([(2.1, 1.05, 2.6), (2.16, 1.02, 1.6), (2.12, 1.02, 0.6), (2.16, 0.9, 0.04), (2.1, 0.2, 0.03)], 0.02, bk), icicles(-2.1, 2.1, 0.97, 2.5, 14, rnd, 0.1)]
    o.append(quads([((rnd.uniform(-1.5, 2.0), rnd.uniform(-0.3, 0.75), 0.01), (0.12 * math.cos(a), 0.12 * math.sin(a), 0), (-0.18 * math.sin(a), 0.18 * math.cos(a), 0.008)) for a in [rnd.uniform(0, 6) for _ in range(16)]], paper))
    return o


def lane_sign(num, tilt=0.0, on=True, seed=0):
    """A number on a post that shows it to both aisles."""
    rnd = random.Random(seed); st, bk = STEEL(), BLACK(); face = skin("lane_face", "#b38a2c", 0, streaks=0.45, wear=0.6, grime=0.45, rust=0.22, frost=0.1, vary=0.12); tube = lamp("tube", "#cfe2ff") if on else skin("tube_off", "#8c9294"); up = []
    o = [box((0.4, 0.4, 0.02), bevel=0.004, mat=st), chevrons(0.3, 0.86, (0, -0.15, 0.02), pitch=0.13), chevrons(0.3, 0.86, (0.15, 0, 0.02), (0, 0, 90), 0.13), box((0.29, 0.29, 0.87), (0, 0, 0.02), bevel=0.01, mat=YELLOW())] + [cyl(0.018, 0.04, (x, y, 0.02), seg=6, mat=st) for x in (-0.17, 0.17) for y in (-0.17, 0.17)]
    up.append(bar((0.1, 0.1, 3.2), (0, 0, 0.88), mat=skin("upright", "#46606c", 0.2, 0.4, wear=0.7, rust=0.35, grime=0.4, frost=0.35)))
    for z in (2.85, 3.5): up += [bar((0.05, 0.5, 0.05), (0, -0.22, z), mat=st), bar((0.5, 0.05, 0.05), (0.22, 0, z), mat=st)]
    size = 0.92 if len(str(num)) == 1 else 0.8
    for rz in (0, 90):
        part = [box((0.94, 0.03, 1.02), (0, 0, 2.68), bevel=0.012, mat=face), bar((0.94, 0.036, 0.2), (0, 0, 3.5), mat=bk), text("LANE", 0.15, (0, -0.023, 3.6), face, wide=1.25), text(str(num), size, (0, -0.02, 3.08), bk, wide=1.1 if len(str(num)) == 1 else 0.86)] + [cyl(0.016, 0.012, (x, -0.02, z), (90, 0, 0), seg=6, bevel=0, mat=st) for x in (-0.41, 0.41) for z in (2.74, 3.44)]
        part += [bead([(-0.25, 0.02, 3.7), (-0.25, -0.05, 3.84), (-0.25, -0.2, 3.84)], 0.012, st, 4), bead([(0.25, 0.02, 3.7), (0.25, -0.05, 3.84), (0.25, -0.2, 3.84)], 0.012, st, 4), box((0.72, 0.09, 0.05), (0, -0.22, 3.82), bevel=0.012, mat=st), cyl(0.022, 0.62, (-0.31, -0.22, 3.81), (0, 90, 0), bevel=0, seg=10, mat=tube)]
        j = kit.join(part, "face"); j.data.transform(kit.Euler((0, 0, math.radians(rz))).to_matrix().to_4x4()); j.location = (0, -0.46, 0) if not rz else (0.46, 0, 0); up += [j, icicles(-0.42, 0.42, -0.47, 2.69, 9, rnd, 0.16)] if not rz else [j, icicles(-0.42, 0.42, 0.47, 2.69, 9, rnd, 0.16, "y")]
    up += [bead([(0.05, 0.05, 3.9), (0.06, 0.06, 2.4), (0.06, 0.06, 1.2), (0.16, 0.16, 0.9), (0.17, 0.17, 0.05)], 0.012, bk, 5), box((0.14, 0.1, 0.2), (0, -0.09, 1.5), bevel=0.012, mat=st)]
    j = kit.join(up, "sign")
    if tilt:
        from mathutils import Matrix
        j.data.transform(Matrix.Translation((0, 0, 0.88)) @ kit.Euler((math.radians(tilt), math.radians(tilt * 0.6), 0)).to_matrix().to_4x4() @ Matrix.Translation((0, 0, -0.88)))
    return o + [j, drift(0.05, -0.2, 0.45, 0.32, 0.12, seed)]


def shift_board():
    """What the floor owes, and who still works it."""
    rnd = random.Random(93); hull = skin("post", "#455259", 0.2, 0.45, wear=0.5, rust=0.4, grime=0.5, frost=0.4); dk, st, bk = DARK(), STEEL(), BLACK(); glass = skin("board_glass", "#22282a", grime=0.3, dust=0.25, vary=0.3); green, amber, red = lamp("dot_green", "#a9f0c4"), lamp("amber", "#ffab3d"), lamp("dot_red", "#c8432c", 0.8); dim = lamp("dot_dim", "#4d7a62", 0.45); o = []
    for x in (-2.55, 2.55):
        o += [bar((0.26, 0.04, 5.0), (x, y, 0), mat=hull) for y in (0.02, 0.24)] + [bar((0.03, 0.22, 5.0), (x, 0.13, 0), mat=hull), box((0.5, 0.5, 0.04), (x, 0.1, 0), bevel=0.01, mat=st), chevrons(0.5, 0.95, (x, -0.17, 0.02)), chevrons(0.42, 0.95, (x + 0.26, 0.06, 0.02), (0, 0, 90)), box((0.5, 0.42, 0.95), (x, 0.06, 0.02), bevel=0.02, mat=YELLOW())]
    o += [box((5.72, 0.3, 3.5), (0, 0.06, 1.34), bevel=0.03, mat=hull), box((5.9, 0.5, 0.08), (0, 0.0, 4.86), bevel=0.02, mat=dk), bar((5.72, 0.05, 0.07), (0, -0.11, 1.32), mat=dk)]
    for i in range(7):
        for j in range(4): o.append(box((0.79, 0.03, 0.835), (-2.4 + i * 0.8, -0.1, 1.42 + j * 0.845), bevel=0.006, mat=glass))
    y = -0.119; g, a, r, d = dots("TARGET 4000", -2.42, y, 4.62, 0.073, rnd, 0.02), dots("TODAY  3996", -2.42, y, 3.98, 0.073, rnd, 0.02), [], []
    g += [((-2.42 + i * 0.075, y, 3.3), (0.055, 0, 0), (0, 0, 0.028)) for i in range(65)]
    for k, (who, what) in enumerate((("WENDELL", "REMOVED"), ("PRIA", "REMOVED"), ("COLE", "REMOVED"), ("RUTH", "ON SHIFT"))):
        z = 3.16 - k * 0.435; p = 0.048; at = -2.42 + 9 * 6 * p; row = dots(who, -2.42, y, z, p, rnd, 0.03)
        if k == 3: a += row + dots(what, at, y, z, p); continue
        d += row; r += dots(what, at, y, z, p, rnd, 0.12 if k == 1 else 0.02) + [((-2.46 + i * p, y - 0.002, z - 3.9 * p), (p * 0.8, 0, 0), (0, 0, p * 0.8)) for i in range(len(who) * 6 + 1)]
    o += [quads(q, m) for q, m in ((g, green), (a, amber), (r, red), (d, dim))]
    # Three left their vests. The fourth hook is empty.
    o += [bar((3.4, 0.05, 0.1), (0, -0.02, 1.16), mat=st)]; cloth = skin("vest", "#a4501f", grime=0.5, dust=0.35, vary=0.25); shine = skin("vest_band", "#a9aca4", grime=0.3)
    for i, x in enumerate((-1.2, -0.4, 0.4, 1.2)):
        o += [bead([(x, -0.03, 1.21), (x, -0.12, 1.2), (x, -0.13, 1.25)], 0.012, st, 5), bar((0.16, 0.006, 0.07), (x, -0.05, 1.18), mat=WHITE())]
        if i == 3: continue
        f = lambda u, v, x=x, i=i, out=0.0: (x + (u - 0.5) * (0.2 + 0.28 * min(1, v * 2.2)), -0.13 - out - 0.045 * math.sin(u * PI) - 0.018 * math.sin(u * 13 + i * 2 + v * 2), 1.2 - 0.8 * v + 0.05 * abs(u - 0.5) * (1 - v))
        o.append(kit.grid(f, 14, 14, 0.008, cloth)); o += [kit.grid(lambda u, v, h=h, f=f: f(u, h + 0.07 * v, out=0.008), 14, 2, 0.0, shine) for h in (0.5, 0.72)]
    o += [icicles(-2.8, 2.8, -0.1, 1.33, 44, rnd, 0.24), icicles(-2.9, 2.9, -0.24, 4.87, 40, rnd, 0.2), pipe([(2.2, 0.2, 4.9), (2.1, 0.1, 5.05), (1.0, 0.05, 4.98), (-0.6, 0.1, 5.0), (-2.4, 0.12, 4.96), (-2.72, 0.2, 4.4), (-2.74, 0.2, 0.05)], 0.028, bk)]
    for i in range(10): o.append(bead([(2.95, 0.02, 1.0 + i * 0.4), (2.95, 0.28, 1.0 + i * 0.4)], 0.012, st, 4))
    for y in (0.02, 0.28): o.append(bead([(2.95, y, 0.7), (2.95, y, 5.1)], 0.018, st, 5))
    return o + [drift(-2.4, -0.2, 0.9, 0.35, 0.18, 4), drift(2.3, -0.2, 0.7, 0.3, 0.14, 7)]


def nest():
    """A rack that somebody lived in, one floor up, behind bubble wrap."""
    rnd = random.Random(17); o = [rack_frame()]; P, small, pal, box1, box2 = {}, cartons(0.4), pallet(), tote(), tote("#3d4a50", open_=True, name="tote2")
    for x, z, tall, wrap in ((-2.2, 0.12, 1.3, True), (-0.8, 0.12, 1.3, False), (-2.2, 1.72, 1.25, False), (-2.2, 3.32, 1.2, True), (-0.8, 4.92, 0.9, False), (0.8, 4.92, 1.2, True), (2.2, 6.52, 1.1, False), (-2.2, 6.52, 1.3, True), (0.8, 3.32, 1.0, False)): o += load(rnd, P, tall, wrap, pal, at=(x, 0, z))
    for i in range(3): o += [inst(rnd.choice((box1, box2)), (2.35, y, 3.32 + 0.31 * i), rnd.uniform(-4, 4)) for y in (-0.25, 0.25)]
    # The room: a board floor, a wall of cartons at the back, a mattress, blankets.
    z = 1.72; ply = skin("nest_ply", "#75613f", grime=0.4, vary=0.3); tick = skin("mattress", "#8c8676", grime=0.6, vary=0.25); wool = [skin(f"wool{i}", c, dust=0.2, vary=0.3) for i, c in enumerate(("#7a3528", "#40586a", "#8a7440"))]
    o += [bar((2.8, 0.98, 0.025), (1.48, 0, z + 0.005), mat=ply), box((1.75, 0.72, 0.16), (1.9, 0.08, z + 0.03), bevel=0.06, mat=tick), box((0.42, 0.55, 0.13), (2.5, 0.1, z + 0.19), (0, -14, 8), 0.05, wool[2])]
    o.append(kit.grid(lambda u, v: (1.05 + 1.25 * u, 0.42 - 0.95 * v - 0.02 * math.sin(u * 17), z + 0.21 + 0.09 * kit.noise3(u * 4, v * 3, 2) - (0.5 * max(0, v - 0.82) * 5) ** 2 * 0.35), 26, 20, 0.02, wool[0])); o.append(kit.grid(lambda u, v: (1.0 + 0.62 * u, 0.38 - 0.85 * v, z + 0.27 + 0.1 * kit.noise3(u * 5 + 3, v * 4, 1)), 16, 16, 0.02, wool[1]))
    for i in range(5): o += [inst(small[(i + k) % 6], (0.32 + i * 0.56, 0.36, z + 0.03 + 0.42 * k), rnd.uniform(-6, 6)) for k in range(3 if i < 2 else 2)]
    # A string of small lamps, photographs, a cup, a book, boots on the edge.
    o.append(pipe([(0.1, -0.42, 3.05), (0.8, -0.3, 2.86), (1.5, -0.2, 2.94), (2.2, -0.25, 2.82), (2.9, -0.4, 3.05)], 0.006, BLACK())); warm = lamp("nest_warm", "#ffbe72")
    for i in range(12): t = i / 11; o.append(kit.ball(0.024, (0.15 + 2.7 * t, -0.42 + 0.2 * math.sin(t * PI), 2.99 - 0.14 * math.sin(t * PI) - 0.03 * (i % 2)), mat=warm))
    o += [cyl(0.06, 0.16, (0.72, -0.28, z + 0.03), mat=STEEL()), cyl(0.05, 0.05, (0.72, -0.28, z + 0.19), mat=warm), box((0.16, 0.22, 0.04), (0.98, -0.33, z + 0.03), (0, 0, 22), 0.004, wool[2]), cyl(0.04, 0.09, (0.5, -0.38, z + 0.03), mat=skin("enamel", "#8f9a98", wear=0.4))]
    for i, x in enumerate((0.2, 0.34)): o += [box((0.1, 0.27, 0.07), (x, -0.4, z + 0.03), (0, 0, 6 - 14 * i), 0.03, BLACK()), cyl(0.05, 0.17, (x, -0.3, z + 0.08), mat=BLACK())]
    photo = [lamp(f"photo{i}", c, 0) for i, c in enumerate(("#8d8a7c", "#7d6a55", "#66747a"))]
    for i in range(11): x, h = 0.35 + (i % 6) * 0.17, 2.42 - 0.2 * (i // 6); o += [bar((0.13, 0.003, 0.15), (x, 0.13, h), (0, rnd.uniform(-9, 9), 0), WHITE()), bar((0.105, 0.003, 0.1), (x, 0.127, h + 0.035), mat=photo[i % 3])]
    # Bubble wrap, lit from behind, drawn half across.
    wrap = kit.paint("bubble", rgb("#c98f52"), glow=0.5, vary=0); p, t = kit.principled(wrap), Tree(wrap); pos = t.node("NewGeometry", 0); q = t.node("SeparateXYZ", 0, _0=pos); h = t.xyz(pos, 2)
    cell = t.math("MULTIPLY", t.math("SINE", t.mul(q, 105.0)), t.math("SINE", t.mul(h, 105.0))); near = t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", h, 2.3)), 0.95, 0.1); k = t.math("ADD", t.mul(near, 0.55), t.mul(cell, 0.09)); cold = (0.17, 0.2, 0.215, 1); hot = (*rgb("#e8a25c"), 1)
    t.put(p.inputs["Base Color"], t.mix(near, cold, hot)); t.put(p.inputs["Emission Color"], (*rgb("#e8a25c"), 1)); t.put(p.inputs["Emission Strength"], k)
    f = lambda u, v: (1.55 + 1.38 * u, -0.56 - 0.045 * math.sin(u * 21) * (0.35 + 0.65 * v) - 0.02 * v, 3.2 - (1.55 - 0.12 * math.sin(u * 5)) * v); o.append(kit.grid(f, 60, 24, 0.006, wrap))
    f = lambda u, v: (0.02 + 0.26 * u, -0.56 - 0.05 * math.sin(u * 14) * (0.4 + 0.6 * v), 3.2 - 1.5 * v); o += [kit.grid(f, 20, 20, 0.006, wrap), bead([(0.0, -0.56, 3.21), (2.95, -0.56, 3.21)], 0.01, STEEL(), 5)]
    # The way up, and washing that never dried.
    for x in (0.72, 1.12): o.append(bar((0.05, 0.035, 2.0), (x, -0.78, 0), (-12, 0, 0), ply))
    for i in range(6): zz = 0.25 + i * 0.29; o.append(bar((0.44, 0.03, 0.04), (0.92, -0.78 + 0.21 * zz, zz), mat=ply))
    o.append(pipe([(-1.45, -0.62, 3.0), (-0.75, -0.64, 2.86), (-0.05, -0.62, 3.0)], 0.006, BLACK()))
    for x, w, h, m in ((-1.15, 0.36, 0.55, wool[1]), (-0.72, 0.2, 0.36, WHITE()), (-0.4, 0.3, 0.62, wool[0])): o.append(kit.grid(lambda u, v, x=x, w=w, h=h: (x + (u - 0.5) * w * (1 - 0.1 * v), -0.64 - 0.02 * math.sin(u * 9 + x * 5), 2.9 - h * v), 10, 10, 0.012, m))
    for i in range(4): o.append(inst(small[(2, 5, 0, 4)[i]], ((2.0, 2.5, 1.7, 2.75)[i], (-0.1, 0.1, 0.25, -0.25)[i], 0.0), rnd.uniform(0, 90)))
    for zz in (0.12, 3.32, 4.92): o.append(icicles(-2.9, 2.9, -0.53, zz - 0.11 if zz > 1 else 1.61, 22, rnd, 0.35))
    return o


def picker_dead():
    """A picker that left its rail at full speed and met a pillar."""
    import machines_b as mb
    from mathutils import Matrix
    mb._lit.clear(); r, acts, _ = mb.picker(); f = acts["idle"][3]; pose = dict(zip(f.__code__.co_freevars, (c.cell_contents for c in f.__closure__)))["pose"]
    pose(dict(x=0.0, z=0.0, br=0.0, lean=26.0, roll=-9.0, h=1.18, l=(1.25, 0.62, 0.62), ld=(0.7, 0.35, -0.5), r=(1.5, -0.62, 0.05), rd=(0.9, -0.35, -0.3), nod=34.0, pan=26.0, tilt=14.0, grip=24.0, eye=0.25, beacon=0.0, strip=0.0, tail=0.0)); bpy.context.view_layer.update()
    parts = [o for o in kit.family(r.root) if o.type != "EMPTY"]; o = []
    for q in parts:
        n = q.copy(); n.data = q.data.copy(); n.parent = None; bpy.context.scene.collection.objects.link(n)
        n.matrix_world = Matrix.Translation((-0.74, -0.74, 0.0)) @ Matrix.Rotation(math.radians(45), 4, "Z") @ q.matrix_world; o.append(n)
    kit.drop(r.root)
    bent = pillar(); j = kit.join(bent, "pillar"); bm = kit.bmesh.new(); bm.from_mesh(j.data); kit.bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 1.5], cuts=14, use_grid_fill=True); bm.to_mesh(j.data); bm.free()
    for v in j.data.vertices: k = math.exp(-((v.co.z - 0.95) / 0.55) ** 2); v.co.x += 0.11 * k; v.co.y += 0.11 * k
    o.append(j); st, dk = STEEL(), DARK(); rnd = random.Random(8)
    o += [box((0.5, 0.3, 0.05), (-1.0, 0.2, 0.03), (6, 14, 25), 0.02, skin("dead_shell", "#7d7768", wear=0.5, grime=0.5)), pipe([(-0.6, -0.8, 0.9), (-0.35, -1.0, 0.45), (0.0, -1.05, 0.05), (0.5, -1.0, 0.02), (1.0, -0.75, 0.02)], 0.016, RUBBER()), pipe([(-0.8, -0.7, 0.8), (-1.15, -0.8, 0.3), (-1.2, -1.1, 0.03), (-0.7, -1.3, 0.02)], 0.012, BLACK())]
    o += [kit.debris(46, 1.15, [dk, st, skin("dead_shell", "#7d7768")], (0.015, 0.07), seed=5), drift(-0.85, -0.95, 0.7, 0.55, 0.2, 3), drift(0.5, -0.55, 0.5, 0.35, 0.1, 6), icicles(-1.0, -0.6, -1.0, 0.6, 7, rnd, 0.2)]
    small = cartons(0.7); return o + [inst(small[2], (0.95, -0.85, 0), 30), inst(small[5], (0.7, 0.75, 0), -20, rx=90)]


def landmarks():
    s = kit.Sheet("art/props/fulfilment_landmarks", relief_quality=90)
    for name, make in [("returns_counter", returns), ("lane_sign_3", lambda: lane_sign(3, 0, True, 3)), ("lane_sign_9", lambda: lane_sign(9, 0, True, 9)), ("lane_sign_14", lambda: lane_sign(14, 5, False, 14)), ("rack_nest", nest), ("picker_dead", picker_dead), ("shift_board", shift_board)]:
        o = make(); s.still(name, o); kit.drop(*o)
    s.save()


SHEETS = {"racks": racks, "shelves": shelves, "walls": walls, "belts": belts, "floor": floor, "goods": goods, "lights": lights, "coolers": coolers, "clock": clock, "landmarks": landmarks}

if __name__ == "__main__":
    for name in kit.args() or SHEETS: M.clear(); kit.reset(); SHEETS[name]()

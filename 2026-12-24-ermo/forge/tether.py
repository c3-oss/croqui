"""Tether's props: `tools/heavy blender -b --factory-startup -P forge/tether.py -- [sheet ...] [--draft]`.

Models face the camera with Blender -Y (game +y) and +X (game +x). Painted words read the same when a map mirrors them."""
import math, random, sys, traceback
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import bmesh, bpy, numpy as np
import kit
from kit import box, cyl, ball, lathe, prism, pipe, cable, grid, drape, debris, paint, rgb, weather, noise3
from mathutils import Euler, Matrix, Vector

R = math.radians
AMBER, SODIUM, WARM, COLD = rgb("#ff8c1e"), rgb("#ff9a3c"), rgb("#ffc27a"), rgb("#cfeaff")


# ---------------------------------------------------------------- placing

def place(objs, at=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Moves finished objects; dirt and lettering move with them."""
    m = Matrix.Translation(at) @ Euler([R(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
    objs = objs if isinstance(objs, list) else [objs]
    for o in objs: o.matrix_world = m @ o.matrix_world
    return objs


def flat(*things):
    out = []
    for t in things:
        if isinstance(t, (list, tuple)): out += flat(*t)
        elif t is not None: out.append(t)
    return out


def strut(a, b, w=0.06, h=None, mat=None, bevel=0.004):
    """A square bar from a to b."""
    a, b = Vector(a), Vector(b); d = b - a
    o = box((w, h or w, d.length), bevel=bevel, mat=mat)
    o.data.transform(Matrix.Translation(a) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()); return o


def mirror_y(o):
    o.data.transform(o.matrix_world); o.matrix_world = Matrix(); o.data.transform(Matrix.Scale(-1, 4, (0, 1, 0)))
    if o.type == "MESH": o.data.flip_normals()
    return o


def welded(objs, name="welded"):
    """Joins bars that share one material."""
    return kit.join([o for o in objs if o.type == "MESH"], name)


def truss(a, b, w, h, step=1.0, r=0.07, thin=0.045, mat=None, up=(0, 0, 1)):
    """A lattice girder of square section from a to b."""
    a, b = Vector(a), Vector(b); d = (b - a); n = max(1, round(d.length / step)); d.normalize()
    side = d.cross(Vector(up)).normalized(); top = side.cross(d).normalized()
    c = [side * (sx * w / 2) + top * (sz * h / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bars = [strut(a + k, b + k, r, mat=mat) for k in c]
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        for j in range(4):
            bars.append(strut(p + c[j], p + c[(j + 1) % 4], thin, mat=mat))
            if i < n:
                q = a.lerp(b, (i + 1) / n); s, e = (j, (j + 1) % 4) if (i + j) % 2 else ((j + 1) % 4, j)
                bars.append(strut(p + c[s], q + c[e], thin, mat=mat))
    return welded(bars, "truss")


# ---------------------------------------------------------------- paint and lettering

def stencil(text, height=0.5, vertical=False, gap=True, ppm=160):
    """Letters as a picture. Returns it with its width and height in metres."""
    key = f"stencil {text} {height} {vertical}"; got = bpy.data.images.get(key)
    if got: return got, got["w"], got["h"]
    cu = bpy.data.curves.new("t", "FONT"); cu.body = "\n".join(text) if vertical else text; cu.align_x = "CENTER"; cu.size = height * 1.43; cu.space_line = 0.78; cu.space_character = 1.04
    cu.font = kit.font("BarlowCondensed-SemiBold", "barlowcondensed")  # .build/sources/fonts
    cu.offset = height * 0.022
    o = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    me = o.to_mesh(); me.calc_loop_triangles(); v = np.array([p.co[:2] for p in me.vertices]); f = np.array([t.vertices[:] for t in me.loop_triangles])
    o.to_mesh_clear(); bpy.data.objects.remove(o)
    lo, hi = v.min(0) - 0.03, v.max(0) + 0.03; w, h = hi - lo; W, H = max(2, int(w * ppm)), max(2, int(h * ppm)); a = np.zeros((H, W), "f")
    for t in (v[f] - lo) * ppm:
        x0, y0 = np.floor(t.min(0)).astype(int); x1, y1 = np.ceil(t.max(0)).astype(int) + 1; x0, y0 = max(0, x0), max(0, y0)
        yy, xx = np.mgrid[y0:min(H, y1), x0:min(W, x1)] + 0.5; e = []
        for i in range(3): (ax, ay), (bx, by) = t[i], t[(i + 1) % 3]; e.append((bx - ax) * (yy - ay) - (by - ay) * (xx - ax))
        inside = ((e[0] >= 0) & (e[1] >= 0) & (e[2] >= 0)) | ((e[0] <= 0) & (e[1] <= 0) & (e[2] <= 0)); a[y0:min(H, y1), x0:min(W, x1)][inside] = 1
    return _image(key, a, w, h)


def shape(name, w, h, fn, ppm=120):
    """A sign from fn(x, y) -> 0..1 over arrays, with x and y in metres from the middle."""
    got = bpy.data.images.get(name)
    if got: return got, got["w"], got["h"]
    W, H = int(w * ppm), int(h * ppm); y, x = np.mgrid[:H, :W]; return _image(name, fn((x + 0.5) / ppm - w / 2, (y + 0.5) / ppm - h / 2).astype("f"), w, h)


def _image(name, a, w, h):
    a = a.copy(); a[0] = a[-1] = 0; a[:, 0] = a[:, -1] = 0
    im = bpy.data.images.new(name, a.shape[1], a.shape[0], is_data=True); im.pixels.foreach_set(np.repeat(a[..., None], 4, 2).ravel()); im.pack(); im["w"], im["h"] = float(w), float(h); return im, float(w), float(h)


def diamond():
    """The mark of the company that moved the freight."""
    def fn(x, y):
        d = abs(x) + abs(y); return ((d < 0.5) & (d > 0.40)) | (d < 0.27)
    return shape("diamond", 1.04, 1.04, fn)


def bars(name, w, h, rows, seed=0):
    """Small print that is too far away to read."""
    rnd = random.Random(seed); cut = [(rnd.uniform(0.35, 1.0), [rnd.uniform(0, 1) for _ in range(3)]) for _ in range(rows)]
    def fn(x, y):
        r = np.clip(((y / h + 0.5) * rows).astype(int), 0, rows - 1); inside = (y / h + 0.5) * rows - r; a = (inside > 0.25) & (inside < 0.8); u = x / w + 0.5
        for i, (l, gaps) in enumerate(cut):
            m = r == i; a &= ~m | (u < l)
            for g in gaps: a &= ~m | (abs(u - g) > 0.02)
        return a
    return shape(name, w, h, fn, 160)


class Coat:
    """Old paint on steel: photographed flakes decide where the rust shows, any colour covers the rest."""

    def __init__(self, color, rust=0.4, streaks=0.4, fade=0.3, seed=0.0, scale=0.45, marks=(), low=None, flakes="rusty_metal_04", bump=0.5, seams=None, tide=0.0, roof=False, burnt=0.0):
        """`marks` are (picture, plane, u, v, colour): plane "xz", "yz" or "xy" in object space, u and v of the middle. `low` is (z, colour) for a second paint below a line, `seams` (length, height) of welded plates on an xz wall, `tide` the height water has reached, `roof` keeps puddle stains, `burnt` cooks the paint."""
        m = self.mat = bpy.data.materials.new("coat")
        if not m.node_tree: m.use_nodes = True
        t, p = kit.Tree(m), kit.principled(m); where = t.node("TexCoord", 3)
        at = t.node("Mapping", Vector=where, Location=(seed * 1.31, seed * 0.77, seed * 0.53), Scale=(scale,) * 3)
        def img(id, kind="Diffuse", at=at, data=False):
            n = t.t.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(kit.ph_texture(id)[kind]), check_existing=True)
            if data: n.image.colorspace_settings.name = "Non-Color"
            n.projection = "BOX"; n.projection_blend = 0.2; t.put(n.inputs[0], at); return n.outputs[0]
        flake = img(flakes); fr, fb = t.node("SeparateColor", 0, _0=flake), t.node("SeparateColor", 2, _0=flake)
        kept = t.math("DIVIDE", fb, t.math("ADD", fr, 0.02))
        soft = t.node("Mapping", Vector=where, Location=(seed, seed * 2.1, -seed)); big, mid, fine = t.noise(soft, 0.9, 4.0), t.noise(soft, 5.0, 5.0, 0.65), t.noise(soft, 30.0, 3.0)
        crease = t.ramp(t.ao(0.14), 0.95, 0.4)
        # Where the rust is allowed at all, in large patches, creases and along the ground.
        zone = t.math("ADD", t.math("ADD", t.mul(big, 0.7), t.mul(mid, 0.3)), t.mul(crease, 0.16))
        zone = t.ramp(zone, 0.78 - 0.55 * rust, 0.86 - 0.40 * rust)
        bare = t.mul(zone, t.ramp(kept, 0.95, 0.70)); bare = t.math("MAXIMUM", bare, t.mul(t.ramp(mid, 0.80 - 0.22 * rust, 0.84 - 0.2 * rust), 0.9))
        halo = t.mul(zone, t.ramp(kept, 1.25, 0.8))
        rusty = t.mix(t.ramp(fine, 0.3, 0.7), t.mix(1.0, img("rust_coarse_01"), (0.66, 0.53, 0.48, 1), "MULTIPLY"), t.mix(1.0, img("rusty_metal_05", at=t.node("Mapping", Vector=at, Scale=(1.7,) * 3)), (0.66, 0.60, 0.57, 1), "MULTIPLY"))
        base = (*color, 1); lum = sum(color) / 3
        if low:
            z = t.math("ADD", t.xyz(where, 2), t.mul(t.math("SUBTRACT", mid, 0.5), 0.05)); base = t.mix(t.ramp(z, low[0] + 0.03, low[0] - 0.03), base, (*low[1], 1))
        chalk = t.mix(0.55, base, (lum * 1.3 + 0.10,) * 3 + (1,)); up = t.xyz(t.node("NewGeometry", 1), 2)
        c = t.mix(t.mul(t.ramp(t.math("ADD", t.mul(big, 0.8), t.mul(up, 0.35)), 0.35, 0.85), fade * 1.6), base, chalk)
        for pic, plane, u, v, tint in marks:
            im, w, h = pic; n = t.t.nodes.new("ShaderNodeTexImage"); n.image = im; n.extension = "CLIP"
            a, b = {"xz": (0, 2), "yz": (1, 2), "xy": (0, 1)}[plane]
            uv = t.node("CombineXYZ", _0=t.math("DIVIDE", t.math("SUBTRACT", t.xyz(where, a), u - w / 2), w), _1=t.math("DIVIDE", t.math("SUBTRACT", t.xyz(where, b), v - h / 2), h)); t.put(n.inputs[0], uv)
            faces = t.ramp(t.math("ABSOLUTE", t.xyz(t.node("VectorTransform", props={"vector_type": "NORMAL", "convert_from": "WORLD", "convert_to": "OBJECT"}, _0=t.node("NewGeometry", 1)), {"xz": 1, "yz": 0, "xy": 2}[plane])), 0.3, 0.6)
            worn = t.mul(t.ramp(mid, 0.70, 0.55), faces); c = t.mix(t.mul(t.mul(n.outputs[0], worn), 0.8), c, (*tint, 1))
        shade = t.math("ADD", 0.80, t.mul(fine, 0.4)); c = t.mix(1.0, c, t.node("CombineColor", _0=shade, _1=shade, _2=shade), "MULTIPLY")
        thin = t.noise(t.node("Mapping", Vector=soft, Scale=(1, 1, 0.05)), 13.0, 4.0); run = t.mul(t.ramp(thin, 0.68 - 0.22 * streaks, 0.84 - 0.18 * streaks), t.math("ADD", 0.35, t.mul(zone, 0.65)))
        c = t.mix(t.mul(run, min(1, streaks * 1.1)), c, (0.115, 0.050, 0.024, 1)); c = t.mix(t.mul(halo, 0.55), c, (0.16, 0.078, 0.042, 1)); c = t.mix(bare, c, rusty)
        if tide:
            z = t.math("ADD", t.xyz(where, 2), t.mul(t.math("SUBTRACT", mid, 0.5), 0.10)); silt = t.mix(t.ramp(fine, 0.3, 0.7), (0.060, 0.052, 0.040, 1), (0.125, 0.112, 0.088, 1))
            c = t.mix(t.mul(t.ramp(z, tide, tide - 0.10), t.math("ADD", 0.38, t.mul(t.ramp(big, 0.35, 0.65), 0.25))), c, silt)
            for k, w, a in ((0.0, 0.035, 0.55), (-0.17, 0.02, 0.35), (0.13, 0.015, 0.22)):
                line = t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", z, tide + k)), w, 0.0); c = t.mix(t.mul(t.mul(line, t.ramp(mid, 0.38, 0.55)), a), c, (0.23, 0.215, 0.18, 1))
        if roof:
            pond = t.noise(t.node("Mapping", Vector=soft, Scale=(0.8, 1.1, 1)), 0.75, 2.0, 0.4); c = t.mix(t.mul(t.ramp(pond, 0.49, 0.62), 0.45), c, (0.045, 0.040, 0.034, 1))
            c = t.mix(t.mul(t.mul(t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", pond, 0.505)), 0.016, 0.0), t.ramp(mid, 0.42, 0.60)), 0.30), c, (0.20, 0.185, 0.155, 1))
            groove = t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", t.math("FRACT", t.math("DIVIDE", t.xyz(where, 0), 0.303)), 0.5)), 0.44, 0.5); c = t.mix(t.mul(t.mul(groove, t.math("ADD", 0.35, t.mul(t.ramp(mid, 0.42, 0.62), 0.65))), 0.42), c, (0.075, 0.045, 0.030, 1))
        if burnt:
            rise = t.math("ADD", t.xyz(where, 2), t.mul(t.math("SUBTRACT", big, 0.5), 2.6)); rise = t.math("ADD", rise, t.mul(t.math("SUBTRACT", mid, 0.5), 0.5)); char = t.mix(t.ramp(fine, 0.3, 0.7), (0.018, 0.016, 0.015, 1), (0.042, 0.036, 0.032, 1)); scale_ = t.mix(t.ramp(mid, 0.35, 0.65), (0.055, 0.030, 0.021, 1), (0.105, 0.062, 0.043, 1)); ash = t.mix(t.ramp(fine, 0.3, 0.7), (0.13, 0.122, 0.112, 1), (0.21, 0.20, 0.185, 1))
            c = t.mix(t.mul(t.ramp(rise, 0.25, 0.95), burnt), c, char); c = t.mix(t.mul(t.ramp(rise, 1.15, 1.85), burnt), c, scale_); lain = t.ramp(t.math("ADD", t.mul(big, 0.75), t.mul(t.noise(t.node("Mapping", Vector=soft, Scale=(4.0, 0.5, 1)), 1.2, 4.0, 0.6), 0.45)), 0.42, 0.80) if roof else t.ramp(mid, 0.40, 0.58); c = t.mix(t.mul(t.mul(t.ramp(rise, 2.0, 2.8), lain), burnt * (0.62 if roof else 0.8)), c, ash)
        weld = 0.0
        if seams:
            px, pz = t.xyz(where, 0), t.xyz(where, 2); row = t.math("DIVIDE", pz, seams[1]); step = t.math("ADD", t.math("DIVIDE", px, seams[0]), t.mul(t.math("FLOOR", row), 0.37))
            near = lambda v, size: t.math("MULTIPLY", t.math("ABSOLUTE", t.math("SUBTRACT", t.math("FRACT", v), 0.5)), size); weld = t.math("MAXIMUM", t.ramp(near(row, seams[1]), seams[1] / 2 - 0.022, seams[1] / 2 - 0.006), t.ramp(near(step, seams[0]), seams[0] / 2 - 0.022, seams[0] / 2 - 0.006))
            c = t.mix(t.mul(weld, 0.55), c, (0.035, 0.022, 0.016, 1))
        t.put(p.inputs["Base Color"], c)
        if bump:
            h = t.math("ADD", t.math("ADD", t.mul(bare, -1.0), t.mul(weld, 1.5)), t.mul(img(flakes, "Displacement", data=True), 0.4)); t.put(p.inputs["Normal"], t.node("Bump", Strength=bump, Distance=0.008, Height=h))


def coat(color, dirt=None, **k):
    m = Coat(rgb(color) if isinstance(color, str) else color, **k).mat
    if dirt: weather(m, **dirt)
    return m


def shared(name, make):
    """One material for many small parts, made again after a reset."""
    m = bpy.data.materials.get(name)
    if not m: m = make(); m.name = name
    return m

def iron(): return shared("t_iron", lambda: coat("#4d4a47", rust=0.75, streaks=0.3, scale=0.8, seed=3))
def dark(): return shared("t_dark", lambda: paint("d", rgb("#26282a"), vary=0.2))
def black(): return shared("t_black", lambda: paint("b", rgb("#15171a"), vary=0))
def rubber(): return shared("t_rubber", lambda: paint("r", rgb("#2b2b2c"), vary=0.2))
def galva(): return shared("t_galva", lambda: coat("#5b6265", rust=0.48, streaks=0.35, scale=0.7, seed=8))
def planks(): return shared("t_planks", lambda: _dirty(kit.texture("weathered_planks", scale=0.5), grime=0.35))
def greywood(): return shared("t_greywood", lambda: _dirty(kit.texture("wood_planks_grey", scale=0.6), grime=0.34, moss=0.05))
def hemp(): return shared("t_hemp", lambda: _dirty(paint("h", rgb("#6b6354")), grime=0.4))
def glow(c, k=1.0): return shared(f"t_glow {tuple(round(v, 3) for v in c)} {k}", lambda: paint("g", c, glow=k))
def _dirty(m, **k): weather(m, **k); return m


def small_lamp(at, face="x", color=AMBER, size=1.0):
    """The amber eye of the cargo: a housing, a glowing lens and a cable."""
    x, y, z = at; s = size; parts = [box((0.10 * s, 0.17 * s, 0.24 * s), (0.03 * s, 0, 0), bevel=0.015, mat=dark()), box((0.03, 0.11 * s, 0.11 * s), (0.09 * s, 0, 0.09 * s), bevel=0.01, mat=glow(color)),
        box((0.09 * s, 0.17 * s, 0.02), (0.10 * s, 0, 0.22 * s), mat=dark())]
    return place(parts, at, (0, 0, {"x": 0, "-y": -90}[face]))


def bulkhead_lamp(at, face="-y", color=SODIUM):
    """A caged lamp under a tin hood on a wall."""
    parts = [pipe([(0, 0, 0), (0.18, 0, 0.12), (0.34, 0, 0.06)], 0.018, dark()), lathe([(0.03, 0.10), (0.05, 0.08), (0.17, 0.0), (0.175, -0.015)], (0.36, 0, 0), mat=galva(), seg=20), ball(0.065, (0.36, 0, -0.02), mat=glow(color))]
    return place(parts, at, (0, 0, {"x": 0, "-y": -90}[face]))


# ---------------------------------------------------------------- containers

CL, CW, CH = 6.06, 2.44, 2.59


def _profile(length, pitch=0.278, depth=0.036):
    """Points along a pressed steel wall: (distance, depth)."""
    out, x, n = [], 0.0, max(1, round(length / pitch)); k = length / n / pitch
    for _ in range(n):
        for dx, d in ((0.0, 0.0), (0.072, 0.0), (0.140, 1.0), (0.210, 1.0)): out.append(((x + dx) * k, d * depth))
        x += pitch
    return out + [(length, 0.0)]


def pressed(length, height, seed=0, dents=4, deep=0.07, mat=None, rows=24, pitch=0.278, depth=0.045, name="pressed"):
    """A corrugated steel wall in the xz plane that faces -Y, with blows in it."""
    rnd = random.Random(seed); blows = [(rnd.uniform(0.3, length - 0.3), rnd.uniform(0.2, height * 0.85), rnd.uniform(0.18, 0.55), rnd.uniform(0.3, 1) * deep) for _ in range(dents)]
    prof = []
    for (a, da), (b, db) in zip(_profile(length, pitch, depth), _profile(length, pitch, depth)[1:]): prof += [(a, da), ((a + b) / 2, (da + db) / 2)]
    prof.append((length, 0.0))
    def fn(u, v):
        x, d = prof[round(u * (len(prof) - 1))]; z = v * height
        push = sum(k * math.exp(-((x - bx) ** 2 + (z - bz) ** 2) / (r * r)) for bx, bz, r, k in blows) + 0.012 * noise3(x * 1.3 + seed, z * 1.3)
        return (x - length / 2, d + push, z)
    return grid(fn, len(prof) - 1, rows, 0, mat, angle=25, name=name)


def casting(at, mat):
    x, y, z = at; sx, sy = (1 if x > 0 else -1), (1 if y > 0 else -1); b = [box((0.19, 0.175, 0.125), at, bevel=0.012, mat=mat)]
    b += [box((0.02, 0.055, 0.075), (x + sx * 0.088, y, z + 0.025), bevel=0.02, mat=black()), box((0.085, 0.02, 0.06), (x, y + sy * 0.081, z + 0.03), bevel=0.02, mat=black()), box((0.10, 0.055, 0.02), (x, y, z + 0.109), bevel=0.02, mat=black())]
    return b


def container(color, seed, end="doors", rust=0.4, streaks=0.45, word="", mark=None, lamp=True, dents=4, fade=0.35, trim=None, side=True, deep=0.07, number="8008", low=None, hollow=False, roof=True, tide=0.0, burnt=0.0, on_roof="", patches=0, repaint="", crush=0.03, tear=False):
    """One twenty-foot box along x, centred on its foot. `end` at +X is doors, cold (a refrigeration unit) or plain."""
    cream = rgb("#c9c3b2"); marks = []
    if word:
        pic = stencil(word, 0.82 if len(word) < 7 else 0.72); marks.append((pic, "xz", 0.55, 1.45, cream))
    if mark == "diamond": marks.append((diamond(), "xz", -1.95, 1.42, AMBER if color != "#9b9f9d" else rgb("#b0641c")))
    if mark == "band": marks.append((shape("band", 5.6, 0.34, lambda x, y: abs(y) < 0.15), "xz", 0, 0.62, cream))
    marks.append((stencil(number, 0.13, True), "xz", 2.70, 1.92, cream)); print_ = [(bars("small", 0.42, 0.34, 5, 2), "xz", 0.05, 1.75, cream), (bars("small2", 0.30, 0.42, 7, 5), "xz", 0.12, 1.15, cream)]
    if repaint: marks = [(rolled(seed), "xz", 0.4, 1.35, rgb(repaint)), (stencil("YATAY", 0.84), "xz", 0.35, 1.42, rgb("#a39c88"))] + marks[-1:]
    skin = coat(color, dict(grime=0.42, mud=0.3), rust=rust, streaks=streaks, fade=fade, seed=seed, marks=marks, low=low, tide=tide, burnt=burnt)
    leafs = coat(color, dict(grime=0.42, mud=0.3), rust=min(1, rust + 0.05), streaks=streaks, fade=fade, seed=seed + 3.1, marks=print_, tide=tide, burnt=burnt) if end != "cold" else skin
    frame = coat(trim or color, dict(grime=0.45, mud=0.35), rust=min(1, rust + 0.18), streaks=streaks, fade=fade * 0.6, seed=seed + 1.7, tide=tide, burnt=burnt)
    l, w, h = CL, CW, CH; out = [] if hollow else [box((l - 0.7, w - 0.9, h - 0.75), (0, 0, 0.08), bevel=0, mat=dark())]
    if side: out += place([pressed(l - 0.22, h - 0.30, seed, dents, deep, skin)], (0, -w / 2 + 0.02, 0.17))
    if roof:
        rnd = random.Random(seed + 5); sag = [(rnd.uniform(-2.3, 2.3), rnd.uniform(-0.6, 0.6), rnd.uniform(0.4, 0.9), rnd.uniform(0.01, 0.04)) for _ in range(3)]; rl, rw = l - 0.16, w - 0.12
        def top(u, v):
            x, y = (u - 0.5) * rl, (v - 0.5) * rw; edge = min(1, min(v, 1 - v) * 14, min(u, 1 - u) * 30)
            return x, y, h - 0.03 - 0.012 * edge * (1 + math.cos(2 * math.pi * (x / 0.303 - 0.5))) - edge * sum(k * math.exp(-((x - a) ** 2 + (y - b) ** 2) / (r * r)) for a, b, r, k in sag)
        out.append(grid(top, 160, 14, 0, coat(color, dict(grime=0.3), rust=min(1, rust + 0.12), streaks=0.0, fade=min(0.4, fade), seed=seed + 4, roof=True, burnt=burnt), angle=180)); out += litter(on_roof, seed, h - 0.03)
    bars_ = []
    for sy in (-1, 1):
        bars_ += [box((l, 0.07, 0.15), (0, sy * (w / 2 - 0.035), 0.02), mat=frame), box((l, 0.07, 0.075), (0, sy * (w / 2 - 0.035), h - 0.085), mat=frame)]
        for sx in (-1, 1): bars_.append(box((0.14, 0.15, h - 0.1), (sx * (l / 2 - 0.07), sy * (w / 2 - 0.075), 0.05), bevel=0.02, mat=frame))
    for sx in (-1, 1): bars_ += [box((0.09, w, 0.14), (sx * (l / 2 - 0.045), 0, 0.02), mat=frame), box((0.09, w, 0.12), (sx * (l / 2 - 0.045), 0, h - 0.13), mat=frame)]
    out.append(welded(bars_)); out += [box((0.36, 0.03, 0.09), (x, -w / 2 + 0.005, 0.05), bevel=0.01, mat=black()) for x in (-1.0, 1.0)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (0, h - 0.118): out += casting((sx * (l / 2 - 0.088), sy * (w / 2 - 0.08), z), frame)
    face = l / 2
    if end == "doors": out += doors(face, leafs, frame, seed)
    elif end == "cold": out += cold_unit(face, frame, seed)
    elif end == "plain": out += place([pressed(w - 0.3, h - 0.32, seed + 9, 2, 0.05, leafs)], (face - 0.05, 0, 0.17), (0, 0, 90))
    if lamp: out += small_lamp((face - 0.01, -0.85, 2.13)) + [pipe([(face + 0.03, -0.85, 2.14), (face + 0.05, -0.90, 1.7), (face + 0.03, -0.93, 0.9), (face + 0.03, -1.0, 0.05)], 0.013, rubber())]
    if patches: out += plates(patches, seed)
    if tear: out += torn((-1.55, -w / 2 + 0.0, 1.55), seed)
    blows = [Vector(b) for b in ((-l / 2, -w / 2, h), (l / 2, -w / 2, h), (0.6, -w / 2, h))]; rnd = random.Random(seed + 13); at = rnd.choice(blows)
    bend(out, [(at, 0.55, Vector((-0.2 * (at.x > 0) + 0.2 * (at.x < 0), 0.7, -0.9)) * crush * 2.0), (at + Vector((-0.5 if at.x > 0 else 0.7, 0, -0.5)), 0.42, Vector((0, 1.0, 0)) * crush * 1.2), (Vector((rnd.uniform(-2, 2), -w / 2, 0.9)), 0.5, Vector((0, 1.0, 0)) * crush), (Vector((l / 2, rnd.uniform(-0.8, 0.8), rnd.uniform(0.5, 2))), 0.7, Vector((-0.6, 0, 0)) * crush)])
    return out


def bend(objs, blows):
    """Pushes everything near each blow along its vector, so rails and walls give way together."""
    for o in objs:
        if o.type != "MESH": continue
        near = [(p, r, v) for p, r, v in blows if any((o.matrix_world @ Vector(c) - p).length < r * 6 for c in o.bound_box)]
        if not near: continue
        bm = bmesh.new(); bm.from_mesh(o.data); long = [e for e in bm.edges if e.calc_length() > 0.5]
        if long and len(bm.verts) < 3000: bmesh.ops.subdivide_edges(bm, edges=long, cuts=14, use_grid_fill=True)
        inv = o.matrix_world.inverted(); m = o.matrix_world
        for q in bm.verts:
            w = m @ q.co; d = Vector()
            for p, r, v in near: d += v * math.exp(-((w - p).length / r) ** 2)
            q.co = inv @ (w + d)
        bm.to_mesh(o.data); bm.free(); o.data.update()


def rolled(seed):
    """Strokes of a paint roller over an old name."""
    rnd = random.Random(seed); strokes = [(rnd.uniform(-1.75, 1.75), rnd.uniform(-0.16, 0.16), rnd.uniform(0.42, 0.62), rnd.uniform(-0.05, 0.05)) for _ in range(26)]
    def fn(x, y):
        a = np.zeros_like(x, dtype="f")
        for cx, cy, h, lean in strokes: a = np.maximum(a, ((abs(x - cx - lean * y) < 0.125) & (abs(y - cy) < h + 0.05 * np.sin(x * 60 + cx * 9))) * rnd.uniform(0.75, 1.0))
        return a
    return shape(f"rolled {seed}", 4.1, 1.7, fn)


def plates(n, seed):
    """Sheet metal riveted over the worst places."""
    rnd = random.Random(seed + 40); out = []
    for i, (x, z, w, h, c) in enumerate(((-1.7, 0.75, 1.15, 0.85, "#6b7276"), (2.0, 0.22, 0.85, 0.72, "#5a5146"), (0.1, 0.35, 0.95, 0.55, "#4c5a60"), (-2.35, 1.75, 0.6, 0.55, "#7a7568"))[:n]):
        m = coat(c, dict(grime=0.35), rust=0.42, streaks=0.5, scale=0.8, seed=seed + i); a = rnd.uniform(-4, 4); p = kit.dent(box((w, 0.012, h), bevel=0.003, mat=m), 0.012, 2.0, seed + i, 6)
        rivets = [ball(0.017, (sx * (w / 2 - 0.05), -0.012, z0), mat=galva()) for sx in (-1, 1) for z0 in np.linspace(0.05, h - 0.05, 4)] + [ball(0.017, (x0, -0.012, sz), mat=galva()) for x0 in np.linspace(-w / 2 + 0.2, w / 2 - 0.2, 3) for sz in (0.05, h - 0.05)]
        out += place([p, kit.join(rivets, "rivets")], (x, -CW / 2 + 0.005, z), (0, a, 0))
    return out


def torn(at, seed):
    """A small hole with the steel peeled outwards round it."""
    rnd = random.Random(seed); m = shared("t_torn", lambda: coat("#4a3a32", rust=0.85, streaks=0.2, scale=1.2)); parts = [prism([(0.17 * math.cos(a) * k, 0.12 * math.sin(a) * k) for a, k in [(i * math.pi / 6, rnd.uniform(0.75, 1.15)) for i in range(12)]], 0.01, (0, -0.012, 0), (90, 0, 0), 0, black())]
    for i in range(9):
        a = i * 2 * math.pi / 9 + rnd.uniform(-0.2, 0.2); w, l, out_ = rnd.uniform(0.05, 0.09), rnd.uniform(0.08, 0.16), rnd.uniform(0.05, 0.12); c, s = math.cos(a), math.sin(a)
        base = [(0.17 * c - s * w, 0.12 * s + c * w), (0.17 * c + s * w, 0.12 * s - c * w)]; tip = ((0.17 + l * 0.7) * c, (0.12 + l * 0.7) * s)
        parts.append(kit._mesh("peel", [(base[0][0], -0.012, base[0][1]), (base[1][0], -0.012, base[1][1]), ((base[1][0] + tip[0]) / 2, -out_ * 0.8, (base[1][1] + tip[1]) / 2), (tip[0], -out_, tip[1]), ((base[0][0] + tip[0]) / 2, -out_ * 0.7, (base[0][1] + tip[1]) / 2)], [(0, 1, 2, 3, 4)], m))
    run = shared("t_run", lambda: coat("#4a2a1c", rust=0.9, streaks=0.4)); parts += [kit._mesh("run", [(x - 0.02, -0.006, -0.1), (x + 0.02, -0.006, -0.1), (x + 0.006, -0.004, -0.1 - l), (x - 0.006, -0.004, -0.1 - l)], [(0, 1, 2, 3)], run) for x, l in [(rnd.uniform(-0.13, 0.13), rnd.uniform(0.25, 0.8)) for _ in range(6)]]
    return place(parts, at)


def litter(kind, seed, z):
    """What lies on a roof: any of leaves, tyre, tarp, cable, boards."""
    rnd = random.Random(seed + 71); out = []
    if "leaves" in kind:
        mats = [shared(f"t_leaf {c}", lambda c=c: paint("le", rgb(c), vary=0.3)) for c in ("#5a4a34", "#6b5638", "#473d2e")]; heaps = [(rnd.uniform(-2.6, 2.6), rnd.uniform(-0.9, 0.9)) for _ in range(5)]
        for i in range(110): x, y = rnd.choice(heaps); s = rnd.uniform(0.02, 0.045); out.append(box((s * 2, s, 0.004), (min(2.9, max(-2.9, x + rnd.gauss(0, 0.3))), min(1.1, max(-1.1, y + rnd.gauss(0, 0.16))), z - 0.005), (rnd.uniform(-25, 25), rnd.uniform(-25, 25), rnd.uniform(0, 360)), bevel=0, mat=rnd.choice(mats)))
        out = [kit.join(out, "leaves")]
    if "tyre" in kind: out += [tyre((1.5, 0.25, z + 0.09)), tyre((1.62, 0.18, z + 0.27), (4, 3, 50)), tyre((0.5, -0.35, z + 0.09), (0, 0, 20))]
    if "tarp" in kind:
        x0 = rnd.uniform(-2.0, -1.0); m = shared("t_rooftarp", lambda: _dirty(paint("rt", rgb("#46535b"), vary=0.16), grime=0.4, dust=0.12)); fn = lambda u, v: (x0 + (u - 0.5) * 2.3 + 0.08 * noise3(v * 4, 2, seed), (0.5 - v) * 2.5 - 0.06, z + 0.02 + 0.028 * (noise3(u * 7 + seed, v * 6) + 0.6 * noise3(u * 15, v * 13, seed)) + 0.02 - (0.0 if v < 0.94 else (v - 0.94) * 5.5))
        out.append(grid(fn, 60, 60, 0.004, m)); out += [box((0.35, 0.18, 0.12), (x0 + dx, dy, z + 0.02), (0, 0, rnd.uniform(0, 90)), bevel=0.02, mat=shared("t_block", lambda: _dirty(paint("bk", rgb("#77736a")), grime=0.4))) for dx, dy in ((-0.9, 0.7), (0.95, -0.6), (0.7, 0.8))]
    if "cable" in kind:
        pts = [(-3.0, 0.4, z + 0.02), (-1.9, 0.1, z + 0.015), (-0.6, 0.5, z + 0.015), (0.5, -0.2, z + 0.015), (1.8, 0.0, z + 0.015), (2.98, -0.8, z + 0.03)]; out += [pipe(pts, 0.018, rubber()), pipe([(x, y - 0.12 + 0.06 * math.sin(x * 3), q) for x, y, q in pts], 0.012, rubber())]
    if "boards" in kind: out += [box((rnd.uniform(1.4, 2.4), 0.16, 0.035), (0.9 + 0.1 * i, -0.5 + 0.21 * i, z + 0.01 + 0.03 * (i == 2)), (0, 0, rnd.uniform(-7, 7)), mat=greywood()) for i in range(4)]
    return out


def door_leaf(w, h, skin, frame, seed, rods=2):
    """A leaf in the yz plane that faces +X, hinged at y = 0 and reaching to +y."""
    out = place([pressed(w - 0.05, h - 0.06, seed, 1, 0.03, skin, rows=14, pitch=0.5, depth=0.022)], (0.0, w / 2, 0.03), (0, 0, 90))
    out.append(box((0.03, w, h), (-0.035, w / 2, 0), mat=frame)); steel = galva()
    for i in range(rods):
        y = w * (0.36 + 0.42 * i / max(1, rods - 1)); out.append(cyl(0.021, h + 0.10, (0.055, y, -0.05), mat=steel, seg=10)); s = 1 if i else -1
        out += [box((0.05, 0.09, 0.05), (0.045, y, z), bevel=0.008, mat=steel) for z in (0.12, h * 0.33, h * 0.68, h - 0.17)]
        out.append(strut((0.085, y, h * 0.42), (0.085, y - s * 0.32 * (1 if i else -1), h * 0.42 + 0.01), 0.022, 0.04, steel)); out.append(box((0.04, 0.12, 0.10), (0.05, y - 0.1, h * 0.40), mat=steel))
    out += [box((0.05, 0.05, 0.14), (0.0, -0.005, z), mat=frame) for z in (0.2, h * 0.36, h * 0.64, h - 0.35)]
    return out


def doors(face, skin, frame, seed):
    w, h = CW / 2 - 0.15, CH - 0.30; a = place(door_leaf(w, h, skin, frame, seed), (face - 0.04, -CW / 2 + 0.14, 0.16)); b = [mirror_y(o) for o in door_leaf(w, h, skin, frame, seed + 1)]; place(b, (face - 0.04, CW / 2 - 0.14, 0.16))
    return a + b + [box((0.03, 0.03, h), (face - 0.03, 0, 0.16), mat=rubber())]


def fan_grille(r, at, mat):
    """A round guard with a still fan behind it, facing +X."""
    parts = [cyl(r, 0.05, (0, 0, 0), (0, 90, 0), mat=black(), seg=28)] + [box((0.012, r * 0.42, r * 0.86), (0.055, 0, 0), bevel=0.004, mat=dark()) for _ in range(1)]
    blades = [place([box((0.02, r * 0.5, r * 0.88), (0, 0, 0), (0, 0, 24), bevel=0.01, mat=shared("t_blade", lambda: paint("bl", rgb("#6d7275"))))], (0.06, 0, 0), (a, 0, 0)) for a in range(0, 360, 72)]
    rings = [pipe([(0.10, k * r * math.cos(a), k * r * math.sin(a)) for a in [2 * math.pi * i / 24 for i in range(25)]], 0.009, mat) for k in (0.25, 0.5, 0.75, 1.0)]
    spokes = [strut((0.10, 0, 0), (0.10, r * math.cos(a), r * math.sin(a)), 0.014, mat=mat) for a in [math.pi * i / 4 for i in range(8)]]
    return place(flat(parts[:1], blades, welded([kit.join(rings, "rings")] + spokes)), at)


def cold_unit(face, frame, seed):
    """The refrigeration end: condenser fan, louvres, controls and the plug."""
    w, h = CW - 0.3, CH - 0.32; shell = coat("#b4b6b2", dict(grime=0.45, mud=0.2), rust=0.34, streaks=0.5, seed=seed + 2.2); steel = galva()
    out = [box((0.06, w, h), (face - 0.10, 0, 0.16), mat=shell), box((0.09, w, 0.05), (face - 0.06, 0, 1.36), mat=shell), box((0.09, 0.05, h), (face - 0.06, 0.28, 0.16), mat=shell)]
    out += fan_grille(0.46, (face - 0.08, -0.36, 1.92), steel)
    out += [box((0.05, 0.62, 0.45), (face - 0.055, 0.68, 1.90), bevel=0.02, mat=shell), box((0.05, 0.62, 0.42), (face - 0.055, 0.68, 1.43), bevel=0.02, mat=shell)]
    # Compressor bay, open below the fan.
    out += [box((0.03, 1.25, 0.98), (face - 0.06, -0.38, 0.30), mat=black()), cyl(0.17, 0.42, (face - 0.02, -0.72, 0.36), mat=dark()), cyl(0.12, 0.62, (face - 0.0, -0.28, 0.55), (90, 0, 0), mat=steel), box((0.10, 0.4, 0.3), (face - 0.02, 0.0, 0.34), bevel=0.02, mat=iron())]
    out += [pipe([(face + 0.0, -0.72, 0.8), (face + 0.03, -0.72, 1.0), (face + 0.03, -0.3, 1.1), (face + 0.03, 0.1, 1.05), (face + 0.03, 0.12, 0.6)], 0.02, shared("t_copper", lambda: coat("#8a4f30", rust=0.2, streaks=0.1)))]
    out += [box((0.05, 0.52, 0.035), (face - 0.03, 0.62, 0.36 + 0.075 * i), (0, 25, 0), bevel=0.004, mat=shell) for i in range(7)]
    out += [box((0.10, 0.34, 0.30), (face - 0.03, 0.62, 1.0), bevel=0.02, mat=dark()), box((0.02, 0.16, 0.05), (face + 0.075, 0.62, 1.17), bevel=0.005, mat=glow(AMBER, 0.9))]
    loop = [(face + 0.06, 0.30 + 0.17 * math.cos(a), 0.42 + 0.17 * math.sin(a)) for a in [2 * math.pi * i / 9 for i in range(24)]]
    return out + [pipe(loop + [(face + 0.12, 0.6, 0.04), (face + 0.35, 1.0, 0.02)], 0.018, shared("t_plug", lambda: _dirty(paint("p", rgb("#a8842c")), grime=0.5)))]


KINDS = {  # each has its own age: worn, nearly intact, patched, crushed, stained, repainted by hand, flaking, burnt
    1: dict(color="#663f37", seed=11, word="UTAMATU", rust=0.40, streaks=0.35, tide=0.62, on_roof="leaves", crush=0.05),
    2: dict(color="#4b5860", seed=22, mark="diamond", rust=0.14, streaks=0.15, fade=0.15, dents=1, deep=0.03, end="cold", crush=0.01, on_roof="cable"),
    3: dict(color="#7a6645", seed=33, word="OMIMO", rust=0.52, streaks=0.55, patches=4, on_roof="boards", crush=0.06, tide=0.35),
    4: dict(color="#4d574c", seed=44, mark="band", rust=0.36, dents=7, deep=0.16, crush=0.17, on_roof="leaves tyre", tide=0.5),
    5: dict(color="#80868a", seed=55, mark="diamond", rust=0.28, streaks=0.85, end="cold", tide=0.95, crush=0.04, on_roof="leaves"),
    6: dict(color="#333e49", seed=66, word="TOVOT", rust=0.34, dents=4, deep=0.08, repaint="#4c6068", crush=0.05, on_roof="tarp"),
    7: dict(color="#6f706b", seed=77, mark="diamond", rust=0.74, streaks=0.7, fade=0.6, crush=0.07, tide=0.45, on_roof="cable leaves"),
    8: dict(color="#5a4a42", seed=88, rust=0.62, streaks=0.25, dents=6, deep=0.14, fade=0.1, burnt=0.95, tear=True, crush=0.13, lamp=False)}


# ---------------------------------------------------------------- what people add

def trim(o, z=0.002):
    """Cuts away what lies below the ground, which the renderer would show in shadow."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=o.matrix_world.inverted() @ Vector((0, 0, z)), plane_no=o.matrix_world.to_3x3().transposed() @ Vector((0, 0, 1)), clear_inner=True); bm.to_mesh(o.data); bm.free(); return o


def scanned(id):
    """A Poly Haven model as one mesh, also when it has a rig."""
    got = kit.ph_model(id)
    if not isinstance(got, list): return got
    out = kit.join([o for o in got if o.type == "MESH"], id)
    for o in got:
        try: bpy.data.objects.remove(o)
        except ReferenceError: pass
    return out


def dim(o, gain, tint=(1, 1, 1)):
    """Darkens the photograph of a scan before the weather goes on."""
    for m in {x.material for x in o.material_slots if x.material}: t, p = kit.Tree(m), kit.principled(m); t.put(p.inputs["Base Color"], t.mix(1.0, t.source(p.inputs["Base Color"]), (*(gain * v for v in tint), 1), "MULTIPLY"))
    return o


def ph(id, at=(0, 0, 0), rz=0, scale=1.0, height=None, rx=0, dirt=None, tint=None, part=None, gain=1.0):
    """A copy of a Poly Haven model, standing on `at`. `part` picks one mesh whose name contains it."""
    key = f"ph {id} {part or ''}"; base = bpy.data.objects.get(key)
    if not base:
        if part:
            got = kit.ph_model(id, join=False); base = next(o for o in got if part in o.name)
            for o in got:
                if o is not base: bpy.data.objects.remove(o)
        else: base = scanned(id)
        gain = gain if gain != 1 else {"plastic_crate_01": 0.55, "plastic_crate_02": 0.55, "metal_jerrycan": 0.6, "plastic_jerrycan": 0.6, "life_jacket": 0.6, "jug_01": 0.5, "propane_tank": 0.65, "pot_enamel_01": 0.6, "wooden_crate_01": 0.7, "wooden_crate_02": 0.7}.get(id, 1.0)
        if tint or gain != 1: dim(base, gain, tint or (1, 1, 1))
        base.name = key; weather(base, **(dirt or dict(grime=0.4, dust=0.15)))
    return kit.place(kit.copy(base), at, (rx, 0, rz), scale, height)


def opening(at, w, h, deep=0.7, back=None, face="-y"):
    """A hole in a wall that faces -Y: side walls, a floor and a lit back."""
    m = back or shared("t_room", lambda: _dirty(paint("room", rgb("#6b5a44")), grime=0.6)); t = 0.05
    parts = [box((w, t, h), (0, deep, 0), mat=m), box((t, deep, h), (-w / 2 - t / 2, deep / 2, 0), mat=m), box((t, deep, h), (w / 2 + t / 2, deep / 2, 0), mat=m), box((w, deep, t), (0, deep / 2, -t), mat=planks()), box((w, deep, t), (0, deep / 2, h), mat=dark())]
    return place(parts, at, (0, 0, {"-y": 0, "x": 90}[face]))


def frame_of(at, w, h, mat, t=0.07, deep=0.10, sill=True, face="-y"):
    """A welded frame round an opening."""
    parts = [box((t, deep, h + t), (-w / 2 - t / 2, 0, 0), mat=mat), box((t, deep, h + t), (w / 2 + t / 2, 0, 0), mat=mat), box((w + 2 * t, deep, t), (0, 0, h), mat=mat)] + ([box((w + 2 * t, deep * 1.3, t * 0.7), (0, 0, -t * 0.7), mat=mat)] if sill else [])
    return place([welded(parts)], at, (0, 0, {"-y": 0, "x": 90}[face]))


def window(at, w=0.8, h=0.6, lit=WARM, panes=(2, 1), mat=None, face="-y", power=0.55, seed=0):
    """A window with glazing bars; behind lit glass a curtain or things on the sill. `lit` is None when nobody is home."""
    m = mat or iron(); rnd = random.Random(seed + w * 7); bar = shared("t_bar", lambda: paint("ba", rgb("#2a211b"), vary=0.2)); glass = pane(lit, power) if lit else shared("t_blind", lambda: _dirty(paint("gl", rgb("#2a3338")), dust=0.3, grime=0.5)); parts = [box((w, 0.03, h), (0, 0.03, 0), bevel=0, mat=glass)]
    parts += [box((0.042, 0.06, h), (-w / 2 + w * i / panes[0], 0, 0), mat=bar if lit else m) for i in range(1, panes[0])] + [box((w, 0.06, 0.042), (0, 0, h * i / panes[1] - 0.02), mat=bar if lit else m) for i in range(1, panes[1])] + ([box((w, 0.05, 0.05), (0, 0, h * 0.62), mat=bar)] if lit and panes[1] == 1 and h > 0.5 else [])
    if lit:
        kind = rnd.random()
        if kind < 0.65:
            side, k = rnd.choice((-1, 1)), rnd.uniform(0.26, 0.44); c = rnd.choice(("#7a4a34", "#5f5a3c", "#4c5560", "#7d6a4a")); cu = shared(f"t_curtain {c}", lambda: _curtain(c)); hang = lambda s, k: grid(lambda u, v: (s * (w / 2 - w * k * u * (1 - 0.25 * math.sin(math.pi * v))), 0.004 + 0.010 * math.sin(u * k * w * 75 + s), 0.01 + (h - 0.02) * v), 40, 6, 0, cu)
            parts += [hang(side, k)] + ([hang(-side, k * 0.7)] if kind < 0.35 else [])
        if kind > 0.35:
            for i in range(int(w / 0.3)):
                x, q = -w / 2 + 0.12 + (w - 0.24) * rnd.random(), rnd.random()
                parts += [cyl(0.035, 0.13, (x, 0.0, 0), mat=bar, seg=12), cyl(0.014, 0.07, (x, 0.0, 0.13), mat=bar, seg=10)] if q < 0.4 else [cyl(0.055, 0.10, (x, 0.0, 0), mat=bar, seg=14)] + [pipe([(x, 0, 0.1), (x + rnd.uniform(-0.06, 0.06), -0.005, 0.18), (x + rnd.uniform(-0.12, 0.12), -0.005, 0.24)], 0.012, bar, seg=6) for _ in range(4)] if q < 0.75 else [box((0.13, 0.03, 0.10), (x, 0, 0), mat=bar)]
    return frame_of(at, w, h, m, 0.05, 0.08, face=face) + place(parts, at, (0, 0, {"-y": 0, "x": 90}[face]))


def _curtain(c):
    m = paint("cu", rgb(c), glow=0.13, vary=0.25); _dirty(m, grime=0.3); return m


def pane(color, power):
    """Dirty glass with a lamp somewhere behind it."""
    name = f"t_pane {tuple(round(v, 3) for v in color)} {power}"; m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    t, p = kit.Tree(m), kit.principled(m); at = t.node("NewGeometry", 0); n = t.ramp(t.noise(at, 0.55, 1.0), 0.30, 0.70); dirt = t.ramp(t.noise(at, 11.0, 4.0), 0.42, 0.75)
    c = t.mix(n, tuple(v * 0.60 for v in color) + (1,), (*color, 1)); c = t.mix(t.mul(dirt, 0.25), c, tuple(v * 0.16 for v in color) + (1,))
    own = t.node("TexCoord", 0); off = t.node("VectorMath", 1, {"operation": "DISTANCE"}, _0=t.node("VectorMath", 0, {"operation": "MULTIPLY"}, _0=own, _1=(1, 0, 1)), _1=(0.42, 0, 0.72)); near = t.ramp(off, 0.72, 0.05); c = t.mix(near, t.mix(1.0, c, (0.85, 0.46, 0.22, 1) if color[0] > color[2] else (0.34, 0.42, 0.55, 1), "MULTIPLY"), c)
    t.put(p.inputs["Base Color"], c); t.put(p.inputs["Emission Color"], c); t.put(p.inputs["Emission Strength"], t.mul(power, t.math("ADD", 0.26, t.mul(near, 0.80)))); m["ao"] = 0.4; return m


def porthole(at, r=0.17, lit=None, mat=None, face="-y"):
    m = mat or iron(); ring = pipe([(r * math.cos(a), 0, r * math.sin(a)) for a in [2 * math.pi * i / 20 for i in range(21)]], 0.032, m)
    return place([ring, cyl(r, 0.03, (0, 0.02, 0), (90, 0, 0), mat=pane(lit, 0.6) if lit else shared("t_blind", lambda: _dirty(paint("gl", rgb("#2a3338")), dust=0.3, grime=0.5)), seg=20)], at, (0, 0, {"-y": 0, "x": 90}[face]))


def door(at, color="#5a6a6a", w=0.92, h=2.02, ajar=0, face="-y", lit=WARM, seed=1):
    """A steel door with a small window, in its frame."""
    skin = coat(color, dict(grime=0.45, mud=0.3), rust=0.45, streaks=0.5, seed=seed); leaf = [box((w, 0.05, h), (w / 2, 0, 0), bevel=0.01, mat=skin), box((w * 0.8, 0.015, h * 0.36), (w / 2, -0.03, 0.18), bevel=0.01, mat=skin), pipe([(w * 0.86, -0.03, 1.0), (w * 0.86, -0.09, 1.0), (w * 0.70, -0.09, 1.0)], 0.013, galva())]
    leaf += place(window((0, 0, 0), 0.34, 0.3, lit, (1, 1), skin), (w / 2, -0.03, h * 0.66))
    return frame_of(at, w, h, iron(), 0.08, 0.14, face=face) + place(place(leaf, (-w / 2, 0, 0), (0, 0, -ajar)), at, (0, 0, {"-y": 0, "x": 90}[face]))


def tin(w, h, at=(0, 0, 0), rot=(0, 0, 0), seed=0, color="#7b8387", rust=0.5):
    """A corrugated roofing sheet; stands in xz until it is turned."""
    m = shared(f"t_tin {color} {rust}", lambda: coat(color, dict(grime=0.35), rust=rust, streaks=0.55, scale=0.7, seed=seed)); return kit.corrugated(w, h, at, rot, seed=seed, depth=0.022, mat=m)


def awning(at, w=1.6, d=0.9, seed=0, face="-y", color="#7b8387"):
    parts = [tin(w, d, (0, 0, 0.02), (107, 0, 0), seed, color)]; parts += [strut((x, 0, -0.50), (x, -d * 0.84, -d * 0.28), 0.03, mat=iron()) for x in (-w * 0.42, w * 0.42)]
    return place(parts, at, (0, 0, {"-y": 0, "x": 90}[face]))


def stairs(x0, x1, z0, z1, y, w=0.75, mat=None):
    """A steel flight along x from (x0, z0) to (x1, z1), centred on y."""
    m = mat or iron(); n = max(2, round(abs(z1 - z0) / 0.21)); parts = [strut((x0, y + s * w / 2, z0), (x1, y + s * w / 2, z1), 0.035, 0.09, m) for s in (-1, 1)]; treads = [box((abs(x1 - x0) / n * 0.62, w - 0.04, 0.03), (x0 + (x1 - x0) * (i + 0.5) / n, y, z0 + (z1 - z0) * (i + 0.5) / n), mat=galva()) for i in range(n)]; treads = kit.join(treads, "treads")
    parts += [strut((x0 + (x1 - x0) * k, y - w / 2, z0 + (z1 - z0) * k), (x0 + (x1 - x0) * k, y - w / 2, z0 + (z1 - z0) * k + 0.95), 0.03, mat=m) for k in (0.03, 0.35, 0.68, 0.98)]
    return [welded(parts), treads, pipe([(x0, y - w / 2, z0 + 0.95), (x1, y - w / 2, z1 + 0.95)], 0.022, m)]


def rail(points, h=1.0, mat=None, gap=1.1, wires=2):
    """Handrail with posts along a run of points."""
    m = mat or iron(); out = []
    for a, b in zip(points, points[1:]):
        a, b = Vector(a), Vector(b); n = max(1, round((b - a).length / gap)); out += [strut(p, p + Vector((0, 0, h)), 0.032, mat=m) for p in [a.lerp(b, i / n) for i in range(n + 1)]]
        out += [strut(a + Vector((0, 0, h * k)), b + Vector((0, 0, h * k)), 0.032 if k == 1 else 0.018, mat=m) for k in [1 - i / (wires + 1) for i in range(wires + 1)]]
    return [welded(out)]


def ladder(at, h, face="-y", w=0.42, mat=None):
    m = mat or iron(); parts = [strut((s * w / 2, 0, 0), (s * w / 2, 0, h), 0.035, mat=m) for s in (-1, 1)] + [strut((-w / 2, 0, z), (w / 2, 0, z), 0.024, mat=m) for z in np.arange(0.2, h, 0.3)]
    return place([welded(parts)], at, (0, 0, {"-y": 0, "x": 90}[face]))


CLOTH = ("#6d6253", "#4f5c66", "#7c5a48", "#87837a", "#56604c", "#6a4040")
def cloth(c): return shared(f"t_cloth {c}", lambda: _dirty(paint("cl", rgb(c), vary=0.18), grime=0.3))


def laundry(a, b, n=5, seed=0, sag=0.22):
    """A line with washing on it."""
    rnd = random.Random(seed); a, b = Vector(a), Vector(b); d = (b - a).normalized(); out = [cable(a, b, sag, 0.008, hemp())]
    for i in range(n):
        t = (i + 0.5 + rnd.uniform(-0.2, 0.2)) / n; w, h = rnd.uniform(0.35, 0.75), rnd.uniform(0.5, 1.0); p = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))); k = rnd.uniform(0, 9)
        fn = lambda u, v, p=p, w=w, h=h, k=k: tuple(p + d * ((u - 0.5) * w * (1 - 0.12 * v)) + Vector((d.y, -d.x, 0)) * (0.05 * math.sin(u * 9 + k) * v + 0.05 * noise3(u * 3, v * 3, k)) - Vector((0, 0, v * h * (1 + 0.05 * math.sin(u * 7 + k)))))
        out.append(grid(fn, 12, 10, 0.006, cloth(rnd.choice(CLOTH))))
    return out


def stovepipe(at, h=1.2, r=0.075):
    x, y, z = at; m = shared("t_soot", lambda: _dirty(coat("#5a5c5c", rust=0.6, streaks=0.4), soot=0.5)); return [cyl(r, h, at, mat=m, seg=14), lathe([(r * 1.9, 0), (r * 0.3, r * 1.4)], (x, y, z + h + 0.07), mat=m, seg=14), cyl(r * 1.5, 0.06, at, mat=m, seg=14)] + [strut((x + dx, y, z + h - 0.02), (x + dx, y, z + h + 0.09), 0.012, mat=m) for dx in (-r, r)]


def drum(at, color="#3a5a78", rx=0, rz=0, h=0.88):
    """A blue plastic or steel drum."""
    r = 0.29; m = shared(f"t_drum {color}", lambda: _dirty(paint("dr", rgb(color), vary=0.18), grime=0.45, dust=0.25, mud=0.25)); prof = [(0, 0), (r * 0.93, 0), (r, 0.03), (r, h * 0.30), (r * 1.035, h * 0.32), (r * 1.035, h * 0.35), (r, h * 0.37), (r, h * 0.63), (r * 1.035, h * 0.65), (r * 1.035, h * 0.68), (r, h * 0.70), (r, h - 0.05), (r * 1.03, h - 0.03), (r * 1.03, h), (r * 0.93, h), (r * 0.92, h - 0.025), (0, h - 0.025)]
    o = lathe(prof, mat=m, seg=28); o.data.materials.append(dark()); parts = [o, cyl(0.04, 0.03, (0.17, 0, h - 0.03), mat=dark(), seg=12), cyl(0.025, 0.03, (-0.17, 0.05, h - 0.03), mat=dark(), seg=10)]
    return place(parts, at, (rx, 0, rz))


def tarp_over(corners, color="#4b5d6b", seed=0, sag=0.18):
    """Cloth over four corners a, b, c, d, pulled tight at them, with its seams, folds, hem and patches."""
    a, b, c, d = (Vector(p) for p in corners); W, D = (a - b).length, (b - c).length; nu, nv = int(W * 34), int(D * 34); m = shared(f"t_canvas {color} {seed} {W:.2f}", lambda: _canvas(color, W, D, seed))
    def fn(u, v):
        p = a.lerp(b, u).lerp(d.lerp(c, u), v); s_ = 16 * u * (1 - u) * v * (1 - v); x, y = u * W, v * D; pull = 0.0
        for cu, cv in ((0, 0), (1, 0), (1, 1), (0, 1)):
            q = math.hypot((u - cu) * W, (v - cv) * D); pull += math.cos(math.atan2((v - cv) * D, (u - cu) * W) * 13 + seed) * math.exp(-q / 0.55) * min(1, q * 4)
        fold = (1 - abs(noise3(x * 1.5 + seed, y * 1.5, seed)) * 2.6) + 0.45 * (1 - abs(noise3(x * 3.7, y * 3.7 + seed, 4.0)) * 2.6); p.z += -sag * math.sqrt(max(s_, 0)) + 0.016 * fold + 0.022 * pull; return p
    o = grid(fn, nu, nv, 0.0, m); at = o.data.attributes.new("cloth", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", np.array([(i / nu, j / nv, 0.0) for j in range(nv + 1) for i in range(nu + 1)], "f").ravel()); s_ = o.modifiers.new("t", "SOLIDIFY"); s_.thickness = 0.005; s_.offset = 0; return o


def _canvas(color, W, D, seed, ppm=180):
    """Woven cloth as a picture: lanes sewn together, a hem with eyelets, the creases it was folded on, patches of another cloth."""
    rnd = np.random.default_rng(seed + 100); w, h = int(W * ppm), int(D * ppm); y, x = np.mgrid[:h, :w].astype("f"); x, y = (x + 0.5) / ppm, (y + 0.5) / ppm; tone, high = np.ones((h, w), "f"), np.zeros((h, w), "f")
    def soft(cell):
        g = rnd.random((int(D / cell) + 3, int(W / cell) + 3)).astype("f"); u, v = x / cell, y / cell; i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); return (g[j, i] * (1 - a) + g[j, i + 1] * a) * (1 - b) + (g[j + 1, i] * (1 - a) + g[j + 1, i + 1] * a) * b
    line = lambda q, at, t: np.clip(1 - abs(q - at) / t, 0, 1); lane = rnd.uniform(0.88, 1.10, 9)
    tone *= 0.80 + 0.24 * soft(0.9) + 0.22 * soft(0.16) + 0.14 * soft(0.05); weave = ((np.floor(x / 0.022) + np.floor(y / 0.022)) % 2); tone *= 0.94 + 0.10 * weave; high += 0.10 * weave
    tone *= lane[np.minimum((x / 0.92).astype(int), 8)]; edge = np.minimum(np.minimum(x, W - x), np.minimum(y, D - y))
    for q in np.arange(0.92, W - 0.2, 0.92): tone *= 1 - 0.42 * line(x, q, 0.012); high += 0.8 * (abs(x - q - 0.02) < 0.022); tone *= 1 + 0.45 * (abs(x - q - 0.038) < 0.006) * ((y / 0.036) % 1 < 0.55)
    for q in np.arange(0.46, W, 0.92): tone *= 1 + 0.13 * line(x, q + 0.008, 0.02) - 0.15 * line(x, q - 0.012, 0.02); high += 0.5 * line(x, q, 0.03)
    for q in np.arange(0.5, D, 0.56): tone *= 1 + 0.13 * line(y, q + 0.008, 0.02) - 0.15 * line(y, q - 0.012, 0.02); high += 0.5 * line(y, q, 0.03)
    tone *= 1 - 0.25 * (edge < 0.055); tone *= 1 + 0.5 * (abs(edge - 0.048) < 0.006) * (((x + y) / 0.036) % 1 < 0.55); high += 0.8 * (edge < 0.055); stain = np.clip((soft(0.35) - 0.52) * 4, 0, 1) * np.clip((soft(0.07) + 0.35), 0, 1); tone *= 1 - 0.34 * stain
    tone *= 1 - 0.20 * np.clip((soft(0.06) * 0.4 + np.repeat(rnd.random((1, w // 9 + 2)), 9, 1)[:, :w] - 0.92) * 5, 0, 1) * (y / D)
    pic = np.empty((h, w, 4), "f"); pic[..., :3] = np.array(rgb(color)[:3]); pic[..., 3] = 1
    for k in range(int(rnd.integers(1, 4)) if W > 2.2 else 1):
        pw, ph_, px, py = rnd.uniform(0.28, 0.62), rnd.uniform(0.24, 0.5), rnd.uniform(0.2, max(0.25, W - 0.85)), rnd.uniform(0.15, max(0.2, D - 0.7)); a, b = x - px, y - py; lean = rnd.uniform(-0.12, 0.12); a, b = a + lean * b, b - lean * a; inn = np.minimum(np.minimum(a, pw - a), np.minimum(b, ph_ - b)); on = inn > 0; pic[on, :3] = np.array(rgb(("#6d5f49", "#4a5a63", "#7b7466", "#5b4034")[(seed + k) % 4])[:3]); tone = np.where(on, 0.82 + 0.25 * soft(0.05) + 0.08 * weave, tone); high = np.where(on, 1.0 + 0.1 * weave, high); tone *= 1 - 0.45 * (abs(inn) < 0.008); tone *= 1 + 0.7 * (abs(inn - 0.026) < 0.006) * (((a + b) / 0.04) % 1 < 0.55)
    for q in np.arange(0.12, W, 0.46):
        for e in (0.028, D - 0.028): r_ = np.hypot(x - q, y - e); tone = np.where(r_ < 0.020, 1.5, tone); tone = np.where(r_ < 0.010, 0.12, tone)
    pic[..., :3] *= tone[..., None]; make = lambda n, a: (lambda im: (im.pixels.foreach_set(a.astype("f").ravel()), im.pack(), im)[-1])(bpy.data.images.new(n, w, h, float_buffer=True, is_data=True))
    m = bpy.data.materials.new("canvas")
    if not m.node_tree: m.use_nodes = True
    t, p = kit.Tree(m), kit.principled(m); uv = t.node("Attribute", 1, {"attribute_name": "cloth"}); t.put(p.inputs["Base Color"], t.node("TexImage", 0, {"image": make("canvas", np.clip(pic, 0, 1)), "extension": "EXTEND"}, _0=uv)); hi = np.ones((h, w, 4), "f"); hi[..., :3] = np.clip(high / 1.4, 0, 1)[..., None]
    t.put(p.inputs["Normal"], t.node("Bump", 0, None, Strength=0.55, Distance=0.012, Height=t.node("TexImage", 0, {"image": make("canvas_h", hi), "extension": "EXTEND"}, _0=uv))); p.inputs["Roughness"].default_value = 0.8; m["ao"] = 0.6; return _dirty(m, grime=0.22)


def rope_line(points, r=0.02): return pipe(points, r, hemp())


# ---------------------------------------------------------------- the one that was opened

def cold(m, sat=0.6, gain=0.75, tint=(0.95, 0.99, 1.02), above=None, rime=0.8, **dirt):
    """Takes the warmth out of a photographed body. With `above`, frost settles on whatever is dark over that height: hair, brows, lashes."""
    t, p = kit.Tree(m), kit.principled(m); src = t.source(p.inputs["Base Color"]); rest = t.node("Attribute", 1, {"attribute_name": "rest"})
    c = t.mix(1.0, t.node("HueSaturation", Saturation=sat, Value=gain, Color=src), (*tint, 1), "MULTIPLY")
    if above is not None:
        dark_ = t.ramp(t.node("RGBToBW", Color=src), 0.16, 0.04); grain = t.ramp(t.noise(rest, 85.0, 4.0, 0.7), 0.36, 0.60); high = t.ramp(t.xyz(rest, 2), above - 0.012, above + 0.004)
        c = t.mix(t.mul(t.mul(dark_, high), t.mul(grain, rime)), c, (*rgb("#bfc4c6"), 1))
    t.put(p.inputs["Base Color"], c); weather(m, space="rest", **dirt); return m


def close_eyes(b):
    """Draws the upper lids down in the rest shape of a `body.Body`, and sets the eyeballs back behind them."""
    for o in b.meshes:
        names = {g.index: g.name for g in o.vertex_groups}
        for side in "LR":
            part = lambda end: [(v, g.weight) for v in o.data.vertices for g in v.groups if names[g.group] == f"Bip01 {side}{end}" and g.weight > 0.05]
            top, low, eye = part("EyeBlinkTop"), part("EyeBlinkBottom"), part("Eye")
            if not (top and low): continue
            full = max(w for _, w in top); edge = min(v.co.z for v, w in top if w > full * 0.8); foot = max(v.co.z for v, w in low if w > 0.5 * max(q for _, q in low)); gap = min(max(0.0, edge - foot) + 0.001, 0.015)
            for v, w in top: v.co += Vector((0, -0.0025, -gap)) * (w / full)
            for v, w in eye: v.co.y += 0.005 * w


def frozen(b):
    """The posed body and its clothes as plain meshes; the rig goes."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in [*b.meshes, *b.extra]:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.transform(o.matrix_world); new = bpy.data.objects.new("sleeper", me); bpy.context.scene.collection.objects.link(new); out.append(new)
    for o in [*b.meshes, *b.extra, b.arm]: bpy.data.objects.remove(o)
    return out


def wool(color, band, seed=0, edge=None):
    """A heavy blanket with two bands woven in near the foot. `edge` is where its lining is turned back."""
    def make():
        m = paint("wool", rgb(color), vary=0.25); t, p = kit.Tree(m), kit.principled(m); at = t.node("TexCoord", 3); x = t.xyz(at, 0); c = t.source(p.inputs["Base Color"])
        for a, w in ((0.66, 0.05), (0.78, 0.025)): c = t.mix(t.mul(t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", x, a)), w, w - 0.008), 0.8), c, (*rgb(band), 1))
        if edge is not None: c = t.mix(t.ramp(x, edge + 0.155, edge + 0.145), c, (*rgb(band), 1))
        t.put(p.inputs["Base Color"], c); t.put(p.inputs["Normal"], t.node("Bump", Strength=0.5, Distance=0.01, Height=t.noise(at, 60.0, 4.0, 0.7))); weather(m, grime=0.3, frost=0.13, seed=seed); return m
    return shared(f"t_wool {color} {edge}", make)


# Who lies in the bunks. `top` is how far up the blanket comes, in metres above the soles.
SLEEPERS = {
    1: dict(avatar="Male_Adult_14", top=0.84, blanket=("#4a4f4a", "#8c8468"), skin=dict(sat=0.55, gain=0.72), cloth=dict(sat=0.5, gain=0.55), rime=0.9),
    2: dict(avatar="Business_Female_01", top=0.50, blanket=("#5a4038", "#8f7a5c"), skin=dict(sat=0.70, gain=0.95), cloth=dict(sat=0.3, gain=0.8), rime=0.6),
    3: dict(avatar="Male_Adult_01", top=1.20, blanket=("#3f4c57", "#7e8a8c"), skin=dict(sat=0.62, gain=0.78), cloth=dict(sat=0.45, gain=0.5), rime=0.7),
    4: dict(avatar="Female_Adult_02", top=1.32, blanket=("#6a6350", "#4a4438"), skin=dict(sat=0.32, gain=0.76, tint=(0.95, 1.0, 0.95)), cloth=dict(sat=0.3, gain=0.6), rime=0.45),
}


def sleeper(k):
    """A person on the back, head towards Blender -X, soles near x = 0.9, and the blanket over them. The pad is at z = 0.24."""
    import body, gear
    who = SLEEPERS[k]; at = body.at; b = body.Body(who["avatar"]); close_eyes(b); eye = b.head["LEye"].z; more = []
    for kind, m in b.mats.items():
        if kind == "body": cold(m, **who["cloth"], frost=0.22, grime=0.2)
        else: cold(m, **who["skin"], above=eye - 0.012, rime=who["rime"], frost=0.10)
    if k == 2:
        coat_ = gear.fabric("t_goodcoat", rgb("#4a3436"), dirt=0.12, mud=0.0, dust=0.08, seed=3); weather(coat_, space="rest", frost=0.22); t = gear.Tailor(b); sleeves = ("L UpperArm", "R UpperArm", "L Forearm", "R Forearm")
        t.wrap("coat", coat_, 1.04, 0.42, 0.026, front=10, flare=0.05, folds=0.010, waves=6, seed=3, m=32); t.shell("jacket", coat_, (*gear.TORSO, *sleeves), 0.018, 1.0, None, 0.5, cut=lambda x, y, z: z < 1.46 and not (abs(x) < 0.03 and y < -0.02 and z > 1.18))
        t.wrap("collar", coat_, 1.52, 1.43, 0.030, bones=("Neck", "Spine2", "L Clavicle", "R Clavicle", "Head"), front=70, folds=0.003, skirt=False, m=6, blur=1)
    p = body.Pose(b)
    if k == 1:
        p.reach("L", at(0.205, -0.02, 1.10), at(-0.2, 0.7, -0.6)); p.reach("R", at(0.18, 0.06, 1.04), at(-0.2, -0.7, -0.6)); p.curl("L", 0.42); p.curl("R", 0.30); p.look(-22, 6, 0)
    elif k == 2:
        p.reach("L", at(0.235, -0.03, 1.04), at(-0.2, 0.7, -0.6)); p.reach("R", at(0.205, 0.05, 0.98), at(-0.2, -0.7, -0.6)); p.curl("L", 0.30); p.curl("R", 0.30); p.look(-14, 4, 0)
    elif k == 3:
        p.reach("L", at(0.17, 0.04, 0.98), at(-0.2, 0.7, -0.6)); p.reach("R", at(0.09, -0.21, 1.47), at(0.1, -0.9, -0.4)); p.curl("R", 0.5); p.look(-40, 6, -6)
    else:
        p.reach("L", at(0.05, 0.27, 0.86), at(-0.5, 0.4, -0.4)); p.reach("R", at(0.05, -0.27, 0.86), at(-0.5, -0.4, -0.4)); p.look(-26, -6, 0); p.spin("MJaw", body.turn(pitch=6))
    p.show(0); joints = p.place()
    if k == 1:
        slip = shared("t_slip", lambda: _dirty(paint("sl", rgb("#c2bda6"), vary=0.06), grime=0.12)); hand = joints["L Finger2"]; rnd = random.Random(3); teeth = [rnd.uniform(-0.007, 0.007) for _ in range(13)]
        more = [grid(lambda u, v: (hand.x + 0.01 + (u - 0.5) * 0.12, hand.y - 0.040 - 0.025 * math.sin(math.pi * u), hand.z + 0.13 - v * 0.19 + (teeth[round(u * 12)] if v == 0 else 0)), 12, 8, 0.002, slip)]
    lie = Matrix(((0, 0, -1, 0.9), (1, 0, 0, 0), (0, -1, 0, 0.36), (0, 0, 0, 1))); people = frozen(b) + more
    for o in people: o.data.transform(lie @ o.matrix_world); o.matrix_world = Matrix()
    bed = [box((2.06, 0.72, 0.08), (0, 0, 0.16), bevel=0.03, mat=dark()), box((2.16, 0.86, 0.16), mat=dark())]; x0 = 0.9 - who["top"]
    cover = kit.drape([*people, *bed], (1.0 - x0, 0.78), ((1.0 + x0) / 2, -0.02), 0.45, 90, 0.018, k, wool(*who["blanket"], seed=k, edge=x0)); [bpy.data.objects.remove(q) for q in bed]
    for v in cover.data.vertices: v.co.z += 0.022 + 0.020 * smooth(x0 + 0.16 - v.co.x, 0, 0.02) - 0.012 * smooth(x0 + 0.03 - v.co.x, 0, 0.03)
    return people + [cover]


def thrown(k):
    """The same blanket, pushed back by somebody who got up."""
    m = wool(*SLEEPERS[k]["blanket"], seed=k); rnd = random.Random(k * 5)
    if k % 2:
        lumps = [ball(rnd.uniform(0.09, 0.17), (rnd.uniform(0.35, 0.85), rnd.uniform(-0.22, 0.22), 0.27), (1.5, 1.1, 0.8)) for _ in range(6)] + [box((2.06, 0.72, 0.08), (0, 0, 0.16), bevel=0.03), box((2.16, 0.86, 0.16))]
        o = kit.drape(lumps, (0.86, 0.80), (0.60, -0.01), 0.35, 70, 0.05, k, m); [bpy.data.objects.remove(q) for q in lumps]; o.data.transform(Matrix.Translation((0, 0, 0.02))); return [o]
    def fn(u, v):
        x = 0.02 + 0.80 * u + 0.10 * (v - 0.4) + 0.03 * noise3(v * 4, k); far = v * 1.15; y, z = 0.30 - far, 0.265 + 0.055 * abs(noise3(u * 5 + k, v * 5)) + 0.05 * math.sin(math.pi * min(1, v * 1.7)) * (0.6 + noise3(u * 3, k))
        if y < -0.45: over = -0.45 - y; y, z = -0.455 - 0.035 * smooth(over, 0, 0.05) - 0.02 * math.sin(u * 19 + k) * smooth(over, 0.02, 0.2), max(0.02, 0.265 - over * (1 + 0.12 * noise3(u * 4, k)))
        return x, y, z
    return [grid(fn, 60, 70, 0.012, m)]


def tag(x, seed):
    """A paper luggage tag on a string."""
    card = shared("t_card", lambda: _dirty(paint("cd", rgb("#a59d82"), vary=0.12), grime=0.4)); ink = shared("t_ink", lambda: paint("in", rgb("#3a3a3c"))); w, h = 0.115, 0.20
    parts = [prism([(-w / 2, -h), (w / 2, -h), (w / 2, -0.03), (w / 4, 0), (-w / 4, 0), (-w / 2, -0.03)], 0.004, rot=(90, 0, 0), bevel=0, mat=card), cyl(0.010, 0.004, (0, -0.005, -0.022), (90, 0, 0), bevel=0, mat=dark(), seg=10)]
    parts += [box((w * q, 0.002, 0.011), ((w * q - w * 0.78) / 2, -0.0055, -0.07 - 0.028 * i), bevel=0, mat=ink) for i, q in enumerate((0.78, 0.52, 0.66, 0.40))]
    return place(parts, (x, -0.446, 0.075), (0, 5 * noise3(seed, 2.5) * 2, 0)) + [pipe([(x - 0.012, -0.44, 0.135), (x, -0.449, 0.05), (x + 0.012, -0.44, 0.135)], 0.004, hemp())]


def pod(at, k, full=True):
    """A bunk seen from the side, somebody in it or the blanket thrown back. The camera looks over the low board at the feet."""
    shell_ = shared("t_pod", lambda: _dirty(paint("po", rgb("#5f6d74")), frost=0.12, grime=0.35)); pad = shared("t_pad", lambda: _dirty(paint("pa", rgb("#35424b")), frost=0.1)); L = 2.16
    parts = [box((L, 0.86, 0.16), (0, 0, 0), bevel=0.04, mat=shell_), box((L - 0.1, 0.72, 0.08), (0, 0, 0.16), bevel=0.03, mat=pad), box((L, 0.05, 0.72), (0, 0.41, 0.14), mat=shell_), box((0.07, 0.86, 0.80), (-L / 2 + 0.035, 0, 0), bevel=0.04, mat=shell_), box((0.07, 0.86, 0.36), (L / 2 - 0.035, 0, 0), bevel=0.04, mat=shell_)]
    parts += [box((L - 0.3, 0.03, 0.035), (0, 0.375, 0.72), bevel=0.005, mat=glow(COLD)), box((0.14, 0.02, 0.045), (L / 2 - 0.25, -0.435, 0.06), bevel=0.004, mat=glow(AMBER, 0.9) if full else dark())] + tag(-L / 2 + 0.42, k)
    def soft(u, v):
        x, y = 2 * u - 1, 2 * v - 1; head = 0 if full else 0.05 * math.exp(-(x / 0.55) ** 2 - (y / 0.5) ** 2)
        return -0.83 + 0.20 * x * (1 - 0.10 * (1 - y * y)), 0.27 * y * (1 - 0.08 * (1 - x * x)), 0.225 + 0.105 * ((1 - x ** 4) * (1 - y ** 4)) ** 0.45 * (1 + 0.16 * noise3(x * 1.8 + k, y * 2.4)) + 0.006 * noise3(x * 6, y * 6, k) - head
    pillow = grid(soft, 36, 44, 0, shared("t_pillow", lambda: _dirty(paint("pi", rgb("#767d80"), vary=0.12), grime=0.35)))
    line = [(-0.30, 0.38, 0.66), (-0.32, 0.34, 0.50), (-0.28, 0.22, 0.36), (-0.12, 0.17, 0.35)] if full else [(-0.30, 0.38, 0.66), (-0.31, 0.33, 0.48), (-0.24, 0.10, 0.29), (-0.40, -0.12, 0.262), (-0.30, -0.26, 0.262)]
    parts += [pillow, pipe(line, 0.009, rubber())] + (sleeper(k) if full else thrown(k)); return place(parts, at)


def open_container(full=True):
    """The side doors stand open on four bunks. `full` has the sleepers; otherwise they have been helped out."""
    k = dict(KINDS[2], mark="diamond", end="plain", hollow=True, side=False, lamp=False, seed=91); out = container(**k); w = CW; inner = shared("t_inner", lambda: _dirty(coat("#5a686e", rust=0.22, streaks=0.4), frost=0.2, grime=0.2)); ice = shared("t_ice", lambda: paint("ic", rgb("#8b999f"), vary=0.3))
    out += [box((CL - 0.2, w - 0.15, 0.05), (0, 0, 0.14), mat=inner), box((CL - 0.2, 0.04, CH - 0.25), (0, w / 2 - 0.09, 0.15), mat=inner), box((0.04, w - 0.2, CH - 0.25), (-CL / 2 + 0.12, 0, 0.15), mat=inner), box((CL - 0.2, w - 0.15, 0.03), (0, 0, CH - 0.16), mat=dark())]
    for i, x in enumerate((-1.78, 0.44)):
        for j, z in enumerate((0.26, 1.28)): out += pod((x, -0.52, z), {(0, 1): 1, (1, 1): 2, (0, 0): 3, (1, 0): 4}[i, j], full)
    post = galva(); out += [welded([box((0.07, 0.07, 2.15), (x, y, 0.18), mat=post) for x in (-2.92, -0.67, 1.58) for y in (-0.99, -0.08)] + [box((4.6, 0.05, 0.06), (-0.67, -0.99, z), mat=post) for z in (0.19, 1.21)])]
    # Compressor and its board fill the last metre.
    out += [cyl(0.24, 0.62, (2.2, -0.45, 0.20), mat=dark()), cyl(0.15, 0.9, (2.65, -0.2, 0.2), mat=inner), box((0.62, 0.25, 0.75), (2.3, -0.35, 1.25), bevel=0.02, mat=iron()), box((0.22, 0.02, 0.09), (2.2, -0.485, 1.75), bevel=0.004, mat=glow(AMBER) if full else dark()), box((0.05, 0.02, 0.05), (2.46, -0.485, 1.77), bevel=0.004, mat=glow(rgb("#6fd08a"), 0.9)), ]
    out += [pipe([(2.2, -0.45, 0.8), (2.1, -0.5, 1.05), (1.8, -0.7, 0.6 + z * 0.6), (1.6, -0.75, z)], 0.028, shared("t_wrap", lambda: _dirty(paint("wr", rgb("#7f8c92")), frost=0.3))) for z in (0.55, 1.55)]
    # Ice on the lintel and the sill, broken pieces under it.
    rnd = random.Random(4); out += [cyl(0.018 * k, 0.22 * k, (x, -w / 2 - 0.01, CH - 0.10), (180, 0, 0), r2=0.002, bevel=0, seg=8, mat=ice) for x, k in [(rnd.uniform(-2.8, 2.8), rnd.uniform(0.3, 1.0)) for _ in range(40 if full else 16)] if min(abs(x + 1.85), abs(x - 0.37)) > 0.42]
    out += [cyl(0.011 * k, 0.10 * k, (rnd.uniform(-2.8, 2.8), -w / 2 - 0.02, 0.135), (180, 0, 0), r2=0.002, bevel=0, seg=8, mat=ice) for k in [rnd.uniform(0.4, 1.2) for _ in range(46)]]
    out += [kit.dent(box((k, k * rnd.uniform(0.5, 0.9), k * 0.45), (rnd.uniform(-2.7, 2.7), -w / 2 - 0.08 - 0.30 * rnd.random() ** 2, 0), (0, 0, rnd.uniform(0, 90)), bevel=0.006, mat=ice), 0.01, 9.0, k, 2) for k in [rnd.uniform(0.03, 0.10) for _ in range(26)]]
    # One pair of side doors stands out, the other is folded round the corner.
    skin = coat("#445560", dict(grime=0.4, mud=0.3), rust=0.42, streaks=0.5, seed=23); fr = coat("#445560", dict(grime=0.45), rust=0.6, seed=24)
    leaf = [mirror_y(o) for o in door_leaf(1.42, CH - 0.32, skin, fr, 5)]; out += place(leaf, (-CL / 2 + 0.05, -w / 2 - 0.02, 0.16), (0, 0, -8)); leaf = door_leaf(1.42, CH - 0.32, skin, fr, 6); out += place(leaf, (CL / 2 + 0.10, -w / 2 + 0.10, 0.16), (0, 0, 3))
    if full:
        def crumple(u, v): x, y = 2 * u - 1, 2 * v - 1; r = max(abs(x), abs(y)); return 0.50 * x * (1 + 0.22 * noise3(y * 2.1, 4)), 0.34 * y * (1 + 0.30 * noise3(x * 2.3, 9)), 0.02 + 0.16 * abs(noise3(x * 2.2 + 0.6 * y, y * 1.5, 2)) * (1 - 0.6 * r * r) + 0.05 * abs(noise3(x * 6, y * 5, 7)) - 0.03 * smooth(r, 0.93, 1.0)
        fallen = trim(grid(crumple, 70, 56, 0, cloth("#4c4540"))); out += [ph("wheelchair_01", (1.3, -2.0, 0), 305, height=0.95, dirt=dict(rust=0.45, grime=0.6, dust=0.3, fade=0.35)), place([fallen], (-1.25, -1.85, 0), (0, 0, 14))]
    lamp = small_lamp((CL / 2 - 0.07, -w / 2 + 0.0, 2.05), "-y") if full else [box((0.10, 0.09, 0.13), (CL / 2 - 0.07, -w / 2 - 0.03, 2.05), bevel=0.02, mat=black())]
    return out + lamp + [cable((CL / 2 - 0.1, -w / 2 - 0.05, 2.1), (CL / 2 - 0.1, -w / 2 - 0.05, 0.1), 0.02, 0.013, rubber())]


def containers(s):
    for i, k in KINDS.items(): objs = container(**k); s.still(f"container_{i}", objs); kit.drop(*objs)


def opened(s):
    for name, full in (("container_open", True), ("container_open_empty", False)): objs = flat(open_container(full)); s.still(name, objs); kit.drop(*objs)


# ---------------------------------------------------------------- stacks

def stacks(s):
    H = CH + 0.02
    def one(n, objs): s.still(f"container_stack_{n}", objs); kit.drop(*objs)
    def c(kind, at, rot=0, **k): return place(container(**{**KINDS[kind], "on_roof": "", "repaint": "" if at[2] else KINDS[kind].get("repaint", ""), **({"tide": 0.0} if at[2] else {}), **k}), at, (0, 0, rot))
    one(1, c(6, (0, 0, 0), seed=101, lamp=True) + c(1, (0.06, 0.03, H), 0.8, seed=102))
    one(2, c(7, (0, 0, 0), seed=103) + c(4, (-0.05, 0, H), seed=104, lamp=False, word="OUTUO") + c(2, (0.18, -0.10, 2 * H), -2.2, seed=105))
    # Two long: somebody lives in the lower left one, and the roof on the right is a yard.
    a = c(8, (-3.08, 0, 0), seed=106, end="plain", lamp=False) + c(2, (3.08, 0, 0), seed=107, end="doors") + c(3, (-3.02, 0.03, H), seed=108, end="cold", lamp=False)
    a += door((-2.2, -CW / 2 - 0.02, 0.10), "#6a4b3a", ajar=0, seed=3) + window((-3.9, -CW / 2 - 0.03, 1.15), 1.0, 0.62, seed=2, panes=(3, 1)) + window((-5.2, -CW / 2 - 0.03, 1.2), 0.5, 0.5, None) + awning((-2.2, -CW / 2 - 0.02, 2.55), 1.5, 0.7, 4) + bulkhead_lamp((-1.55, -CW / 2, 2.15), color=WARM)
    a += [box((1.2, 0.5, 0.10), (-2.2, -CW / 2 - 0.27, 0), mat=greywood())] + rail([(0.2, -1.15, H), (6.0, -1.15, H), (6.0, 1.1, H)]) + drum((5.4, 0.6, H)) + drum((4.75, 0.7, H), "#4b5d4d") + [ph("wooden_crate_02", (1.1, 0.5, H), 12), tarp_over([(0.2, 1.1, H + 2.3), (3.2, 1.1, H + 2.2), (3.1, -1.1, H + 1.75), (0.2, -1.1, H + 1.9)], seed=2)]
    a += [strut((x, y, H), (x, y, H + z), 0.05, mat=greywood()) for x, y, z in ((3.15, 1.1, 2.2), (3.05, -1.1, 1.75))] + laundry((3.1, -0.9, H + 1.7), (5.95, -0.9, H + 1.35), 4, 3, 0.12) + ladder((3.9, -CW / 2 - 0.10, 0), H + 0.9)
    one(3, a)
    one(4, c(4, (0, 1.24, 0), seed=109, side=False) + c(1, (0, -1.24, 0), seed=110, end="cold", word="TIMIT") + c(6, (0.03, 1.22, H), seed=111, side=False) + c(5, (-0.1, -1.22, H), seed=112) + c(7, (0.4, 0.2, 2 * H), 6, seed=113, end="cold"))
    b = []
    for i, (k, y) in enumerate(((2, 2.5), (8, 0.0), (4, -2.5))): b += c(k, (0, y, 0), seed=114 + i, side=y < -2, end=("doors", "plain", "cold")[i], lamp=i != 1)
    for i, (k, y) in enumerate(((7, 2.5), (1, 0.0), (5, -2.5))): b += c(k, (0.05 * i, y, H), seed=117 + i, side=y < -2, end=("cold", "doors", "doors")[i], lamp=i != 2)
    b += door((CL / 2 + 0.03, 1.5 - 1.1, 0.08), "#4d5f5c", face="x", seed=5) + window((CL / 2 + 0.03, -0.65, 1.1), 0.6, 0.55, face="x", seed=4) + awning((CL / 2 + 0.02, 0.4, 2.42), 1.3, 0.55, 7, "x") + bulkhead_lamp((CL / 2, 1.05, 2.1), "x")
    one(5, b)
    # Three floors of rooms with a stair on the face.
    d = c(3, (-3.08, 0, 0), seed=120, end="plain", lamp=False, word="") + c(6, (3.08, 0, 0), seed=121, word="") + c(5, (-3.05, 0.02, H), seed=122, end="plain", lamp=False, mark=None) + c(7, (3.10, 0, H), seed=123, end="cold", lamp=False, mark=None) + c(1, (-3.1, 0, 2 * H), seed=124, end="cold", lamp=False)
    y = -CW / 2 - 0.02; d += door((-4.8, y, 0.10), "#5f5a48", seed=7) + window((-3.3, y - 0.01, 1.1), 1.3, 0.7, panes=(3, 2), seed=1) + awning((-4.6, y, 2.5), 2.0, 0.75, 5) + bulkhead_lamp((-4.05, y, 2.15))
    d += stairs(6.1, 3.5, 0, H, y - 0.45) + [box((1.75, 0.85, 0.05), (2.65, y - 0.42, H - 0.03), mat=iron())] + rail([(3.5, y - 0.82, H), (1.80, y - 0.82, H), (1.80, y - 0.05, H)]) + [strut((1.88, y - 0.75, 0), (1.88, y - 0.75, H), 0.07, mat=iron())]
    d += door((2.6, y, H + 0.10), "#6e3f35", ajar=0, seed=8) + bulkhead_lamp((1.95, y, H + 2.15), color=WARM) + window((4.6, y - 0.01, H + 1.1), 1.1, 0.65, panes=(3, 1), seed=6) + window((0.7, y - 0.01, H + 1.1), 0.7, 0.6, seed=3) + window((-2.6, y - 0.01, H + 1.15), 1.6, 0.6, panes=(4, 1), seed=5) + window((-4.6, y - 0.01, H + 1.15), 0.6, 0.6, None)
    d += rail([(0.1, -1.12, 2 * H), (6.0, -1.12, 2 * H), (6.0, 1.1, 2 * H)]) + laundry((0.4, -0.95, 2 * H + 1.7), (5.9, -0.95, 2 * H + 1.5), 7, 9) + [strut((x, -0.95, 2 * H), (x, -0.95, 2 * H + 1.72), 0.05, mat=greywood()) for x in (0.4, 5.9)] + stovepipe((-4.6, 0.4, 3 * H), 0.9)
    d += [ph("plastic_crate_01", (4.4, 0.3, 2 * H), 10), tyre((5.2, 0.5, 2 * H + 0.09))] + drum((3.4, 0.5, 2 * H))
    d += [cable((-6.0, y, 2 * H - 0.1), (6.1, y - 0.03, 2 * H - 0.25), 0.14, 0.014, rubber()), cable((-5.9, y - 0.03, H - 0.05), (-1.2, y - 0.03, H + 0.05), 0.1, 0.012, rubber())]
    one(6, flat(d))



# ---------------------------------------------------------------- hulls

def smooth(v, lo, hi): v = min(1, max(0, (v - lo) / (hi - lo))); return v * v * (3 - 2 * v)


def shell(half, end, top, x0, coat_, nu=210, nz=62, side=-1, holes=(), seed=0):
    """One side of a ship. `half(x, s, xe)` is the half breadth at height share s, `end(s)` where that level closes, `top(x)` the sheer."""
    verts, faces = [], []
    for j in range(nz + 1):
        s_ = j / nz; xe = end(s_)
        for i in range(nu + 1):
            u = i / nu; u = u + 0.25 * u * (u - 1) * -1 * 0.6; x = x0 + u * (xe - x0); z = s_ * top(x); y = half(x, s_, xe)
            rib = abs(math.sin(math.pi * x / 0.72)); lift = smooth(y, 0.3, 1.5); y -= lift * (0.030 * rib * (0.6 + 0.8 * noise3(x * 0.5, z * 0.6, seed)) + 0.10 * max(0, noise3(x * 0.35 + 9, z * 0.45, seed)))
            verts.append((x, side * max(0, y), z))
    def hole(x, z): return any(abs(x - hx) < w / 2 and hz < z < hz + h for hx, hz, w, h in holes)
    for j in range(nz):
        for i in range(nu):
            q = [j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i]; cx = sum(verts[k][0] for k in q) / 4; cz = sum(verts[k][2] for k in q) / 4
            if not hole(cx, cz): faces.append(q if side < 0 else q[::-1])
    return kit._mesh("shell", verts, faces, coat_, 50)


def keel(a, b):
    """Welds the two sides of a ship where they meet, so that light runs around the end."""
    o = kit.join([a, b], "hull"); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.y) < 0.004], dist=0.006); bm.to_mesh(o.data); bm.free()
    kit._smooth(o.data, 50); return o


def deck(half, end, top, x0, x1, drop, mat, nu=60):
    """The deck between both sides, `drop` below their edge."""
    def fn(u, v): x = x0 + u * (x1 - x0); y = max(0, half(x, 1 - drop / top(x), end(1.0)) - 0.05); return x, (v * 2 - 1) * y, top(x) - drop
    return grid(fn, nu, 10, 0, mat)


def cut_door(x, z, y, w, h, deep=1.0, lamp_=True, seed=0):
    """A way in, cut with a torch: jagged edge, weld beads, a lit room."""
    rnd = random.Random(seed); edge = []; m = shared("t_burnedge", lambda: coat("#3a2c26", rust=0.9, streaks=0.1, scale=1.3)); r = lambda: rnd.uniform(-0.02, 0.035)
    for ax, az, bx, bz in ((-w / 2, 0, -w / 2, h), (-w / 2, h, w / 2, h), (w / 2, h, w / 2, 0)):
        n = 9; pts = [(ax + (bx - ax) * i / n + r() * (ax == bx), -0.02, az + (bz - az) * i / n + r() * (az == bz)) for i in range(n + 1)]; edge.append(pipe(pts, 0.045, m, smooth=False))
    room = shared("t_cabin", lambda: _dirty(paint("cab", rgb("#7a6547"), vary=0.2), grime=0.55)); plate = shared("t_plate", lambda: coat("#4a4f50", dict(grime=0.4), rust=0.6, streaks=0.5, scale=0.7, seed=19))
    hood = [box((0.04, deep, h + 0.14), (sx * (w / 2 + 0.13), deep / 2, -0.04), mat=plate) for sx in (-1, 1)] + [box((w + 0.30, deep, 0.04), (0, deep / 2, h + 0.11), mat=plate)]
    return place(edge + hood + opening((0, 0.03, 0), w + 0.1, h + 0.05, deep, room), (x, y, z))


def boot(color, under, **k): return coat(color, dict(grime=0.38), low=(2.35, rgb(under)), scale=0.30, seams=(3.1, 1.45), tide=1.15, **k)


def shingle(x0, x1, y, seed, n=70):
    """Stones and silt heaped along a beached side."""
    rnd = random.Random(seed); mats = [shared(f"t_stone {c}", lambda c=c: _dirty(paint("st", rgb(c), vary=0.3), mud=0.5, moss=0.2)) for c in ("#55534d", "#46453f", "#625d53")]; silt = shared("t_silt", lambda: _dirty(paint("si", rgb("#4a463c"), vary=0.3), grime=0.3))
    fn = lambda u, v: (x0 + u * (x1 - x0), y(x0 + u * (x1 - x0)) - 0.55 * v + 0.15, (0.42 + 0.22 * noise3(u * 9, seed)) * (1 - v) ** 1.5 * smooth(u, 0, 0.06) * (1 - smooth(u, 0.94, 1)) + 0.05 * noise3(u * 40, v * 5) * (1 - v)); out = [grid(fn, 90, 8, 0, silt)]
    stones = []
    for _ in range(n): x = rnd.uniform(x0, x1); d = rnd.random() ** 1.5 * 0.65; r = rnd.uniform(0.04, 0.15); stones.append(kit.dent(ball(r, (x, y(x) - d, 0.25 * (1 - d) * (1 - d) + 0.01), (rnd.uniform(0.8, 1.4), 1, 0.7), rnd.choice(mats)), r * 0.5, 5, rnd.uniform(0, 99)))
    return out + [kit.join(stones, "stones")]


def shack(w, d, h, seed, tins=("#6b7378", "#75695a")):
    """A room of roofing sheets and boards on a deck."""
    out = [box((w - 0.1, d - 0.1, h - 0.1), (0, 0, 0), bevel=0, mat=dark())]; n = max(1, round(w / 1.2)); rnd = random.Random(seed)
    out += [tin(w / n + 0.08, h - rnd.uniform(0, 0.12), (-w / 2 + w * (i + 0.5) / n, -d / 2 - 0.01 * (i % 2), 0), (0, rnd.uniform(-1.5, 1.5), 0), seed + i, rnd.choice(tins)) for i in range(n)]; n = max(1, round(d / 1.2))
    out += [tin(d / n + 0.08, h - rnd.uniform(0, 0.12), (w / 2 + 0.01 * (i % 2), -d / 2 + d * (i + 0.5) / n, 0), (0, 0, 90), seed + 9 + i, rnd.choice(tins)) for i in range(n)]
    roof = tin(w + 0.4, d + 0.5, (0, 0, 0), (-84, 0, 0), seed + 20, rnd.choice(tins)); out += place([roof], (0, -d / 2 - 0.25, h + 0.22)); out += [box((0.28, 0.16, 0.12), (rnd.uniform(-w / 2, w / 2), rnd.uniform(-d / 3, d / 3), h + 0.12), (0, 0, rnd.uniform(0, 90)), bevel=0.02, mat=shared("t_block", lambda: _dirty(paint("bk", rgb("#77736a")), grime=0.4))) for _ in range(3)]
    return out


def ring(id, at, rot=(0, 0, 0), scale=1.0, gain=1.0, **dirt):
    """A round model centred on `at`, lying flat before it is turned."""
    base = bpy.data.objects.get(f"ring {id}")
    if not base:
        base = dim(scanned(id), gain); base.name = f"ring {id}"; weather(base, **dirt); co = np.array([v.co[:] for v in base.data.vertices]); lo, hi = co.min(0), co.max(0); axis = int(np.argmin(hi - lo))
        base.data.transform({0: Matrix.Rotation(R(90), 4, "Y"), 1: Matrix.Rotation(R(90), 4, "X"), 2: Matrix()}[axis] @ Matrix.Translation(-Vector((lo + hi) / 2)))
    return place(kit.copy(base), at, rot, scale)[0]


def tyre(at, rot=(0, 0, 0), scale=1.0): return ring("old_tyre", at, rot, scale, dust=0.3, grime=0.35)
def lifebuoy(at, rot=(84, 0, 0)): return ring("lifebuoy", at, rot, 1.0, 0.55, fade=0.80, grime=0.55, dust=0.1)


def tyre_fender(x, y, z, seed=0, top=None):
    """A tyre on a rope; the rope comes over an edge at height `top`."""
    top = top or z + 1.5; return [pipe([(x, y + 0.12, top + 0.02), (x, y - 0.05, top - 0.05), (x + 0.02, y - 0.09, z + 0.72)], 0.018, hemp()), tyre((x, y - 0.12, z + 0.45), (86, 0, 12 * noise3(seed, 1)))]


def strake(half, end, top, x0, x1, drop, r, mat):
    """A half-round bar that follows the plating, `drop` below the sheer."""
    out = []
    for x in np.linspace(x0, x1, 40): share = 1 - drop / top(x); out.append((x, -half(x, share, end(share)) - 0.02, top(x) - drop))
    return pipe(out, r, mat, smooth=False)


BOW_TOP = lambda x: 6.3 + 1.7 * smooth(x, -3, 11)
BOW_END = lambda s: 8.4 + 3.0 * s ** 1.4
def BOW_HALF(x, s, xe):
    k = min(1, max(0, (x - (-3.5 + 5.0 * s)) / (xe - (-3.5 + 5.0 * s)))); bilge = math.sqrt(max(0, 1 - max(0, 0.16 - s) ** 2 / 0.05)); return 4.0 * (1 - k ** (1.45 + 1.15 * s)) * bilge * (0.94 + 0.06 * s)


def hull_bow(s):
    white, holes = rgb("#b9b5a6"), [(-6.6, 0.12, 2.4, 2.7), (1.9, 0.55, 0.98, 2.05), (-1.5, 3.25, 0.92, 1.75)]; roman = [(stencil(n, 0.2), "xz", 7.0 + 0.10 * i, 2.8 + 0.55 * i, white) for i, n in enumerate(("X", "XI", "XII", "XIII"))]
    load = shape("load line", 0.8, 0.8, lambda x, y: ((abs(np.hypot(x, y) - 0.26) < 0.03) | ((abs(y) < 0.03) & (abs(x) < 0.38))))
    skin = boot("#36424b", "#54332c", rust=0.40, streaks=0.72, fade=0.35, seed=3, marks=[(stencil("AVOTOVA", 0.60), "xz", 4.15, 5.35, white), (load, "xz", -9.4, 2.9, white), *roman]); far = boot("#36424b", "#54332c", rust=0.45, streaks=0.6, seed=6)
    out = [shell(BOW_HALF, BOW_END, BOW_TOP, -12.5, skin, holes=holes, seed=1), shell(BOW_HALF, BOW_END, BOW_TOP, -12.5, far, side=1, nu=120, nz=30, seed=2), deck(BOW_HALF, BOW_END, BOW_TOP, -12.45, 11.0, 0.95, shared("t_deck", lambda: _dirty(kit.texture("wood_planks_grey", scale=0.42, tint=(0.80, 0.80, 0.78)), grime=0.42, moss=0.05)))]
    y = lambda x: -BOW_HALF(x, 0.35, BOW_END(0.35)); lip = [(x, -BOW_HALF(x, 1, BOW_END(1.0)), BOW_TOP(x) + 0.02) for x in np.linspace(-12.5, 11.35, 40)]; steel = iron(); out += [pipe(lip, 0.06, steel), pipe([(a, -b, c) for a, b, c in lip], 0.06, steel), strake(BOW_HALF, BOW_END, BOW_TOP, -12.45, 10.4, 0.95, 0.05, steel)]
    # The stem bar, the hawse and its anchor.
    out += [pipe([(BOW_END(k) + 0.02, 0, k * BOW_TOP(BOW_END(k))) for k in np.linspace(0, 1, 14)], 0.09, steel)]; hy = -BOW_HALF(6.9, 0.72, BOW_END(0.72)); out += place(anchor_parts(0.95), (6.8, hy - 0.12, 3.75), (0, 0, 24)); out += place([lathe([(0.16, 0), (0.27, 0.03), (0.30, 0.10), (0.22, 0.14)], mat=steel, seg=20)], (6.75, hy + 0.05, 5.55), (75, 0, 24))
    # The big door is a workshop, the small one a home, the high one has a balcony.
    out += cut_door(-6.6, 0.12, y(-6.6), 2.4, 2.7, 1.6, seed=1) + cut_door(1.9, 0.55, y(1.9) + 0.03, 0.98, 2.05, 0.8, seed=2) + cut_door(-1.5, 3.25, -3.93, 0.92, 1.75, 0.8, seed=3)
    out += [box((1.9, 0.5, 0.75), (-6.4, y(-6.6) + 1.2, 0.12), mat=greywood()), ph("metal_toolbox", (-6.0, y(-6.6) + 1.15, 0.87), 20), drum((-7.4, y(-6.6) + 0.9, 0.12), "#4b5d4d")]
    out += [tarp_over([(-7.9, y(-7) + 0.02, 3.35), (-5.3, y(-7) + 0.02, 3.35), (-5.2, y(-7) - 0.95, 2.72), (-8.0, y(-7) - 0.95, 2.66)], "#5a5446", 5, 0.10)] + [strut((x, y(-7) - 0.93, 0), (x, y(-7) - 0.93, 2.70), 0.055, mat=greywood()) for x in (-7.95, -5.25)] + bulkhead_lamp((-6.6, y(-6.6) + 0.02, 3.05))
    out += [box((1.15, 0.5, 0.2), (1.9, y(1.9) - 0.22, 0.32), mat=greywood()), box((1.25, 0.85, 0.2), (1.9, y(1.9) - 0.40, 0.06), mat=greywood())] + door((1.9, y(1.9) + 0.16, 0.55), "#6b4a3c", 0.9, 1.98, ajar=0, seed=4) + awning((1.9, y(1.9), 3.0), 1.5, 0.65, 3) + bulkhead_lamp((2.65, y(2.6), 2.5), color=WARM)
    out += [box((2.7, 0.95, 0.05), (-1.6, -4.42, 3.17), mat=steel)] + rail([(-2.95, -4.86, 3.22), (-0.25, -4.86, 3.22), (-0.25, -4.0, 3.22)], 0.95) + [strut((x, -4.8, 3.17), (x, -3.95, 2.3), 0.05, mat=steel) for x in (-2.8, -0.4)] + bulkhead_lamp((-0.75, -3.97, 4.70), color=WARM) + ladder((-2.7, -4.95, 0.1), 3.8) + door((-1.5, -3.78, 3.25), "#5a6a6a", 0.84, 1.68, seed=21)
    out += flat([porthole((x, -4.02, 4.95), 0.19, WARM if i in (1, 2, 5, 9) else None) for i, x in enumerate((-11.6, -10.3, -9.0, -7.7, -6.4, -5.1, -3.8, 0.9, 2.2))]) + window((-9.6, y(-9.6) - 0.02, 1.35), 1.2, 0.7, seed=3, panes=(3, 2)) + window((-3.4, y(-3.4) - 0.01, 1.4), 0.9, 0.6, seed=1, panes=(2, 1))
    out += [cyl(0.075, 0.5, (-10.9, y(-10.9) + 0.1, 3.3), (90, 0, 0), mat=steel, seg=12)] + stovepipe((-10.9, y(-10.9) - 0.42, 3.3), 3.6) + flat([tyre_fender(x, -4.0, 2.7, i, BOW_TOP(x)) for i, x in enumerate((-11.7, -4.4, 0.9))])
    # On deck.
    d = lambda x: BOW_TOP(x) - 0.95; out += place(shack(3.0, 2.6, 2.1, 4), (-8.6, 0.9, d(-8.6))) + window((-9.0, -0.43, d(-8.6) + 0.95), 0.8, 0.55, seed=5) + door((-7.8, -0.45, d(-8.6)), "#5c6358", 0.8, 1.85, seed=6) + stovepipe((-9.4, 1.0, d(-8.6) + 2.2), 1.3)
    out += [cyl(0.15, 6.6, (-3.2, 0, d(-3)), r2=0.09, mat=steel), strut((-3.2, -1.6, d(-3) + 5.2), (-3.2, 1.6, d(-3) + 5.2), 0.09, mat=steel), cable((-3.2, 0, d(-3) + 6.5), (10.8, 0, BOW_TOP(11)), 0.3, 0.016, steel), cable((-3.2, -1.5, d(-3) + 5.2), (-3.3, -3.9, BOW_TOP(-3)), 0.02, 0.014, steel), cable((-3.2, 1.5, d(-3) + 5.2), (-3.3, 3.9, BOW_TOP(-3)), 0.02, 0.014, steel)] + laundry((-3.2, -0.3, d(-3) + 2.6), (-7.0, -0.7, d(-7) + 2.2), 5, 6)
    out += windlass((4.4, 0, d(4.4))) + [pipe([(4.6, -0.6, d(4.5) + 0.45), (6.0, -1.3, d(6) + 0.08), (6.9, -1.9, d(7) + 0.05)], 0.05, steel)] + drum((-11.2, -2.2, d(-11))) + drum((-10.6, -2.6, d(-11)), "#4b5d4d") + drum((-11.4, -1.5, d(-11))) + place([box((1.9, 1.5, 0.45), mat=greywood()), box((1.7, 1.3, 0.05), (0, 0, 0.43), mat=shared("t_soil", lambda: _dirty(paint("so", rgb("#3f352a"), vary=0.4), moss=0.6)))], (0.6, 1.2, d(0.6))) + [lifebuoy((-5.7, 0.3, d(-5.2) + 0.62), (3, 0, 0))] + place(net_pile(2.0, 1.6, 0.6, 14, "#46594f"), (2.6, -1.6, d(2.6))) + place([box((2.2, 1.8, 0.5), mat=steel), box((2.0, 1.6, 0.06), (0, 0, 0.5), (4, 0, 0), mat=planks())], (-5.2, 0.6, d(-5.2))) + place(tank(), (-11.3, 2.2, d(-11))) + [coil((6.6, 0.6, d(6.6)), 0.42, 4, 0.03, layers=3, seed=6), ph("wooden_crate_02", (-5.4, -2.9, d(-5.4)), 12), ph("wooden_crate_01", (-4.7, -3.0, d(-4.7)), -8), ph("plastic_crate_01", (-5.3, -2.85, d(-5.3) + 0.55), 30)]
    out += shingle(-12.4, 8.3, lambda x: -max(0.15, BOW_HALF(x, 0.03, BOW_END(0.03))), 3) + [strut((x, -4.95, 0), (x + 0.1, -3.95, 3.3), 0.2, mat=greywood(), bevel=0.05) for x in (-11.0, -3.9)] + [cable((-12.3, -4.05, 5.6), (-3.2, -4.0, 5.75), 0.25, 0.016, rubber())]
    s.still("hull_1", flat(out))


def anchor_parts(k=1.0):
    """A stockless ship's anchor, crown down, 2 m tall at 1."""
    m = shared("t_anchor", lambda: coat("#3d4043", rust=0.72, streaks=0.4, scale=0.8, seed=14)); parts = [_solid([(sx * w, sy * w * 0.8, z) for w, z in ((0.13, 0.10), (0.085, 1.92)) for sx in (-1, 1) for sy in (-1, 1)], m, 0.035), pipe([(0.17 * math.cos(a), 0, 2.03 + 0.17 * math.sin(a)) for a in [2 * math.pi * i / 16 for i in range(17)]], 0.045, m), cyl(0.075, 0.30, (0, 0.15, 1.80), (90, 0, 0), mat=m, seg=18)]
    head = [cyl(0.21, 1.06, (-0.53, 0, 0), (0, 90, 0), mat=m, seg=24), _solid([(sx * x, sy * 0.24, z) for x, z in ((0.60, -0.17), (0.66, 0.06), (0.40, 0.20)) for sx in (-1, 1) for sy in (-1, 1)], m, 0.05), box((0.40, 0.56, 0.20), (0, 0, -0.10), bevel=0.05, mat=m)]
    for sx in (-1, 1):
        palm = prism([(sx * x, z) for x, z in ((0.30, 0.0), (0.64, 0.0), (0.70, 0.30), (0.66, 0.62), (0.54, 0.95), (0.42, 1.20), (0.37, 0.86), (0.31, 0.40))][::sx], 0.17, (0, 0.085, 0), (90, 0, 0), 0.03, m)
        rib = _solid([(sx * 0.40, -0.21, 0.05), (sx * 0.52, -0.21, 0.05), (sx * 0.44, 0.21, 0.05), (sx * 0.50, 0.21, 0.05), (sx * 0.46, 0, 0.98), (sx * 0.49, 0, 0.98)], m, 0.02); head += [palm, rib]
    parts += place(head, (0, 0, 0.12), (32, 0, 0))
    return place(parts, (0, 0, 0), scale=k)


def _solid(points, mat, bevel=0.02):
    """The convex body around some points."""
    def build(bm):
        for p in points: bm.verts.new(p)
        r = bmesh.ops.convex_hull(bm, input=bm.verts[:]); bmesh.ops.delete(bm, geom=[g for g in r["geom_interior"] if isinstance(g, bmesh.types.BMVert)], context="VERTS")
        if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect="EDGES")
    return kit._done(kit._bm("solid", build), mat=mat)


def windlass(at):
    m = shared("t_winch", lambda: coat("#5b6a60", dict(grime=0.4), rust=0.55, streaks=0.3, scale=0.8, seed=17)); parts = [box((1.0, 2.6, 0.12), mat=m)] + [box((0.8, 0.16, 0.85), (0, y, 0.1), bevel=0.05, mat=m) for y in (-0.95, 0.95)]
    parts += [cyl(0.28, 1.7, (0, 0.85, 0.62), (90, 0, 0), mat=m)] + [cyl(0.42, 0.12, (0, y, 0.62), (90, 0, 0), mat=m) for y in (-0.55, 0.05, 0.67)] + [cyl(0.24, 0.42, (0, y, 0.62), (90, 0, 0), r2=0.30, mat=m) for y in (-1.02, 1.46)]
    return place(parts, at)


STERN_TOP = lambda x: 6.1 + 0.9 * smooth(x, 2, 12)
STERN_END = lambda s: 7.5 + 4.3 * smooth(s, 0.52, 0.72)
def STERN_HALF(x, s, xe):
    a = -3.0 + 7.5 * smooth(s, 0.25, 0.75); k = min(1, max(0, (x - a) / (xe - a))); p = 1.5 + 3.2 * smooth(s, 0.45, 0.85); bilge = math.sqrt(max(0, 1 - max(0, 0.16 - s) ** 2 / 0.05)); return max(0.07 if s < 0.6 else 0, 4.0 * (1 - k ** p) ** (1.0 if s < 0.5 else 0.8)) * bilge


def hull_stern(s):
    white, holes = rgb("#b9b5a6"), [(-7.0, 0.12, 1.7, 2.3), (0.5, 0.45, 0.98, 2.05)]; name = (stencil("HATTAH", 0.46), "xz", 6.6, 4.72, white)
    skin = boot("#5b6463", "#3c4a42", rust=0.46, streaks=0.8, fade=0.4, seed=31, marks=[name]); far = boot("#5b6463", "#3c4a42", rust=0.5, streaks=0.6, seed=36); steel = iron()
    out = [keel(shell(STERN_HALF, STERN_END, STERN_TOP, -12.5, skin, holes=holes, seed=11), shell(STERN_HALF, STERN_END, STERN_TOP, -12.5, far, side=1, seed=12)), deck(STERN_HALF, STERN_END, STERN_TOP, -12.45, 11.7, 0.9, shared("t_deck", lambda: _dirty(kit.texture("wood_planks_grey", scale=0.42, tint=(0.80, 0.80, 0.78)), grime=0.42, moss=0.05)))]
    y = lambda x: -STERN_HALF(x, 0.35, STERN_END(0.35)); lip = [(x, -STERN_HALF(x, 1, STERN_END(1.0)), STERN_TOP(x) + 0.02) for x in list(np.linspace(-12.5, 10.5, 30)) + list(np.linspace(10.7, 11.8, 14))]; out += [pipe(lip, 0.06, steel), pipe([(a, -b, c) for a, b, c in lip], 0.06, steel)]
    # Screw and rudder.
    bronze = shared("t_bronze", lambda: _dirty(coat("#6e5a38", rust=0.25, streaks=0.4, scale=0.9, seed=5), moss=0.25, grime=0.3)); out += [cyl(0.24, 0.75, (7.3, 0, 1.62), (0, 90, 0), r2=0.13, mat=bronze)]
    for a in (20, 110, 200, 290):
        blade = grid(lambda u, v: ((v - 0.5) * 0.45 * (1 - u * 0.2), (v - 0.5) * (0.30 + 1.05 * math.sin(math.pi * min(1, u * 0.93 + 0.08))), 0.18 + 1.28 * u), 14, 10, 0.05, bronze); out += place([blade], (7.72, 0, 1.62), (a, 0, 0))
    rud = coat("#4a4d48", dict(grime=0.4), rust=0.6, streaks=0.7, low=(2.35, rgb("#3c4a42")), seed=8, scale=0.4, tide=1.15); out += place([prism([(-0.95, -0.03), (-0.5, -0.15), (0.2, -0.16), (0.95, -0.04), (0.95, 0.04), (0.2, 0.16), (-0.5, 0.15), (-0.95, 0.03)], 3.2, mat=rud)], (9.45, 0, 0.30), (0, 0, 16)) + [cyl(0.13, 1.2, (9.1, 0, 3.3), mat=steel)]
    out += cut_door(-7.0, 0.12, y(-7), 1.7, 2.3, 1.2, seed=5) + cut_door(0.5, 0.45, y(0.5) + 0.03, 0.98, 2.05, 0.8, seed=6) + door((0.5, y(0.5) + 0.16, 0.45), "#4f5d66", 0.9, 1.98, seed=14) + [box((1.2, 0.6, 0.22), (0.5, y(0.5) - 0.25, 0.2), mat=greywood()), box((1.3, 0.95, 0.2), (0.5, y(0.5) - 0.42, 0), mat=greywood())]
    out += [tarp_over([(-8.1, y(-7) + 0.02, 2.95), (-5.9, y(-7) + 0.02, 2.95), (-5.8, y(-7) - 0.95, 2.38), (-8.2, y(-7) - 0.95, 2.32)], "#4b5d6b", 7, 0.10)] + [strut((x, y(-7) - 0.93, 0), (x, y(-7) - 0.93, 2.36), 0.055, mat=greywood()) for x in (-8.15, -5.85)] + bulkhead_lamp((-7.0, y(-7), 2.62)) + bulkhead_lamp((1.25, y(1.2), 2.45), color=WARM) + [box((1.3, 0.3, 0.8), (-7.0, y(-7) + 0.9, 0.12), mat=greywood())]
    out += window((-10.2, y(-10) - 0.02, 1.3), 1.0, 0.65, seed=3, panes=(2, 2)) + window((-4.0, y(-4) - 0.0, 1.35), 1.4, 0.7, seed=4, panes=(4, 1)) + flat([porthole((x, -4.02, 4.3), 0.19, WARM if i in (0, 3, 4, 7) else None) for i, x in enumerate((-11.6, -10.3, -9.0, -7.7, -6.4, -5.1, -3.8, -2.5, -1.2, 0.1, 1.4))])
    # Three storeys of cabins and a funnel.
    paintw = coat("#8b8c84", dict(grime=0.45), rust=0.42, streaks=0.85, fade=0.3, seed=41, scale=0.4, seams=(2.9, 1.25)); z = STERN_TOP(0) - 0.9
    plate_ = deckplate()
    def floor(x0, x1, half_, h, z, lit, doors_=()):
        o = [box((x1 - x0, 2 * half_, h), ((x0 + x1) / 2, 0, z), bevel=0.05, mat=paintw), box((x1 - x0 + 0.9, 2 * half_ + 1.3, 0.07), ((x0 + x1) / 2 + 0.1, 0, z + h), mat=plate_)]; n = max(2, int((x1 - x0 - 0.6) / 1.05))
        for i in range(n):
            x = x0 + 0.65 + i * (x1 - x0 - 1.3) / (n - 1); o += door((x, -half_ - 0.03, z + 0.08), "#6a6f69", 0.72, 1.8, seed=i) if i in doors_ else window((x, -half_ - 0.02, z + 1.02), 0.52, 0.55, WARM if (i + lit) % 3 == 0 else None, (1, 1), paintw)
        for i in range(3): o += window((x1 + 0.02, -half_ * 0.62 + i * half_ * 0.62, z + 1.02), 0.6, 0.55, WARM if (i + lit) % 2 else None, (1, 1), paintw, "x")
        return o
    out += floor(-3.4, 5.6, 3.3, 2.45, z, 0, (3,)) + floor(-2.6, 4.6, 2.7, 2.35, z + 2.5, 1, (4,)) + [strake(STERN_HALF, STERN_END, STERN_TOP, -12.45, 11.2, 0.9, 0.05, steel)] + rail([(-3.7, -3.85, z + 2.52), (6.0, -3.85, z + 2.52), (6.0, 3.8, z + 2.52)]) + rail([(-2.9, -3.25, z + 4.92), (5.0, -3.25, z + 4.92), (5.0, 3.2, z + 4.92)])
    b = z + 4.9; out += [box((3.0, 6.4, 1.05), (-0.8, 0, b), bevel=0.04, mat=paintw), box((3.4, 6.9, 0.10), (-0.8, 0, b + 2.12), mat=plate_), box((2.7, 6.0, 1.1), (-0.8, 0, b + 1.0), bevel=0, mat=dark())] + window((-0.8, -3.2, b + 1.12), 2.7, 0.85, panes=(4, 1), seed=8) + flat([window((0.72, -2.4 + i * 1.2, b + 1.12), 1.05, 0.85, WARM if i in (1, 2) else None, (1, 1), None, "x") for i in range(5)])
    fun = coat("#5d3e36", dict(soot=0.35), rust=0.5, streaks=0.6, seed=44, scale=0.5, marks=[(diamond(), "xz", 0.0, 1.35, rgb("#b0641c"))]); out += place([lathe([(0.92, 0), (0.90, 2.5), (0.95, 2.52), (0.95, 2.62), (0.80, 2.62), (0.78, 2.3), (0, 2.3)], mat=fun, seg=36), cyl(0.16, 0.7, (0.25, 0.2, 2.3), mat=dark()), cyl(0.12, 0.6, (-0.3, -0.2, 2.3), mat=dark())], (3.4, 0, b), scale=1.0)
    out += [cyl(0.09, 3.2, (-1.2, 0, b + 2.2), r2=0.05, mat=steel), strut((-1.2, -1.0, b + 4.2), (-1.2, 1.0, b + 4.2), 0.06, mat=steel), box((0.10, 1.5, 0.14), (-1.05, 0, b + 3.4), mat=galva())] + [cable((-1.2, 0.9, b + 4.2), (-12.2, 0.6, STERN_TOP(-12) + 0.8), 0.5, 0.014, steel)]
    out += stairs(6.3, 7.9, z + 2.5, z + 0.05, -2.6, 0.7) + laundry((-3.6, -2.4, z + 2.1), (-9.4, -2.6, z + 2.3), 7, 12) + [strut((-9.4, -2.6, z), (-9.4, -2.6, z + 2.35), 0.06, mat=greywood())] + place(shack(2.6, 2.4, 2.0, 9), (-10.6, 1.4, z)) + drum((-6.2, -3.0, z)) + drum((-5.6, -3.2, z)) + drum((-7.9, 1.9, z), "#4b5d4d") + place(tank(), (-6.8, 1.6, z))
    out += place(windlass((0, 0, 0)), (9.2, 0, STERN_TOP(9) - 0.9), scale=0.8) + flat([tyre_fender(x, -4.0, 2.6, i, STERN_TOP(x)) for i, x in enumerate((-11.9, -5.2, 2.6))]) + [lifebuoy((0.9, -3.92, z + 3.02)), ph("wooden_crate_02", (-4.8, -2.9, z), 9), coil((7.8, 1.6, STERN_TOP(8) - 0.9), 0.42, 4, 0.03, layers=3, seed=6), cable((-12.3, -4.05, 5.0), (3.0, -4.02, 5.1), 0.22, 0.016, rubber())]
    out += shingle(-12.4, 6.6, lambda x: -max(0.15, STERN_HALF(x, 0.03, STERN_END(0.03))), 8) + [strut((x, -4.95, 0), (x + 0.1, -3.95, 3.0), 0.2, mat=greywood(), bevel=0.05) for x in (-11.2, -2.2)]
    s.still("hull_2", flat(out))


def tank():
    """A square water tank in a cage."""
    m = shared("t_tank", lambda: _dirty(paint("tk", rgb("#8c948f"), vary=0.15), grime=0.45, moss=0.25)); g = galva(); parts = [box((1.0, 1.2, 1.0), (0, 0, 0.16), bevel=0.06, mat=m), box((1.05, 1.25, 0.14), mat=greywood()), cyl(0.11, 0.05, (0, 0, 1.16), mat=dark(), seg=16)]
    cage = [strut((x, y, 0.14), (x, y, 1.18), 0.022, mat=g) for x in (-0.53, 0.53) for y in np.linspace(-0.6, 0.6, 6)] + [strut((x, y, 0.14), (x, y, 1.18), 0.022, mat=g) for y in (-0.63, 0.63) for x in np.linspace(-0.4, 0.4, 5)]
    cage += [strut((-0.54, y, z), (0.54, y, z), 0.022, mat=g) for y in (-0.64, 0.64) for z in (0.4, 0.75, 1.17)] + [strut((x, -0.63, z), (x, 0.63, z), 0.022, mat=g) for x in (-0.54, 0.54) for z in (0.4, 0.75, 1.17)]
    return parts + [welded(cage)]



# ---------------------------------------------------------------- houses

def deckplate(): return shared("t_deckplate", lambda: coat("#565e5d", dict(grime=0.45), rust=0.42, fade=0.3, seed=47, scale=0.4))


def boat_house():
    """A wooden boat turned over on a low wall."""
    wood = coat("#4e5c62", dict(grime=0.35, moss=0.3), rust=0.0, streaks=0.0, fade=0.5, flakes="weathered_planks", seed=2, scale=0.5); tar = shared("t_tar", lambda: _dirty(kit.texture("weathered_planks", scale=0.5, tint=(0.75, 0.72, 0.7)), grime=0.3, moss=0.35)); L, B, H, base = 8.0, 3.9, 2.35, 1.55
    def half(u): return B / 2 * (1 - abs(2 * u - 1) ** 2.6) ** 0.7
    def fn(u, v):
        a = (v - 0.5) * math.pi; w = max(0.02, half(u)); lap = 0.035 * ((v * 22) % 1.0); keel = H * (0.80 + 0.20 * (1 - abs(2 * u - 1) ** 3)) * (1 - 0.35 * abs(2 * u - 1) ** 6); return (u - 0.5) * L, math.sin(a) * (w + lap), base + math.cos(a) ** 0.75 * (keel + lap) if abs(v - 0.5) < 0.499 else base
    out = [grid(fn, 70, 88, 0, tar, angle=20)]; out += [pipe([((u - 0.5) * L, 0, base + H * (0.80 + 0.20 * (1 - abs(2 * u - 1) ** 3)) * (1 - 0.35 * abs(2 * u - 1) ** 6) + 0.04) for u in np.linspace(0.01, 0.99, 20)], 0.08, greywood())]
    out += [pipe([((u - 0.5) * L, s_ * (half(u) + 0.03), base + 0.03) for u in np.linspace(0.01, 0.99, 24)], 0.06, greywood()) for s_ in (-1, 1)]; out += [box((7.2, 3.2, base), bevel=0, mat=dark())]
    rnd = random.Random(8); x = -3.75
    while x < 3.7: w = rnd.uniform(0.85, 1.35); out.append(tin(w + 0.05, base + 0.05, (x + w / 2, -1.72 - 0.012 * rnd.randint(0, 2), 0), (0, rnd.uniform(-1.5, 1.5), 0), rnd.randint(0, 99), rnd.choice(("#6b7378", "#75695a", "#56666a")))) if not -0.1 < x + w / 2 < 1.3 else None; x += w
    out += [tin(1.15, base + 0.05, (3.72 + 0.01 * j, -1.15 + 1.12 * j, 0), (0, 0, 90), 30 + j, "#75695a") for j in range(3)]
    # A gable breaks the planks over the door.
    out += [box((1.35, 0.75, 2.35), (0.6, -1.55, 0), mat=greywood()), prism([(-0.85, 0), (0.85, 0), (0, 0.55)], 1.25, (0.6, -0.95, 2.33), (90, 0, 0), mat=greywood())] + door((0.6, -1.95, 0.08), "#4f6a6c", seed=2) + bulkhead_lamp((1.12, -1.93, 2.18))
    roof = [tin(1.02, 1.45, (0, 0, 0), (-90, 0, 0), k, "#6b7378") for k in (1, 2)]; out += place([roof[0]], (0.6 - 0.44, -2.22, 2.64), (0, -33, 0)) + place([roof[1]], (0.6 + 0.44, -2.22, 2.64), (0, 33, 0))
    out += window((-1.6, -1.77, 0.75), 1.0, 0.55, seed=1, panes=(3, 1)) + window((2.4, -1.77, 0.75), 0.8, 0.55, seed=6) + window((3.80, 0.0, 0.72), 0.9, 0.55, face="x", seed=2) + stovepipe((-1.8, 0.6, 3.3), 1.35) + [lifebuoy((-2.9, -1.82, 1.0)), box((1.5, 0.6, 0.12), (0.6, -2.25, 0), mat=greywood())]
    return out + drum((3.1, -2.15, 0)) + [ph("wicker_basket_01", (-0.7, -2.1, 0), 20), rope_line([(-3.9, -1.9, 0.9), (-3.2, -1.95, 0.5), (-2.6, -1.95, 0.6)], 0.022)] + [tyre((-3.5, -1.95, 0.36), (78, 0, 10))]


def slice_house():
    """A slice of a ship stood on the shore, glazed with whatever fitted."""
    w, h, d = 3.4, 6.2, 6.0; skin = coat("#5a3a34", dict(grime=0.4), rust=0.46, streaks=0.7, seed=51, scale=0.35, seams=(2.6, 1.3), tide=0.6, low=(1.7, rgb("#3b4549"))); steel = iron(); r = 1.1
    path = [(-w, h), (-w, r)] + [(-w + r - r * math.cos(a), r - r * math.sin(a)) for a in np.linspace(0.1, math.pi / 2, 9)] + [(w - r + r * math.sin(a), r - r * math.cos(a)) for a in np.linspace(0, math.pi / 2 - 0.1, 9)] + [(w, r), (w, h)]
    pts = [Vector((y, z)) for y, z in path]; lengths = [0]
    for a, b in zip(pts, pts[1:]): lengths.append(lengths[-1] + (b - a).length)
    def along(t):
        t *= lengths[-1]; k = max(0, min(len(pts) - 2, next((i for i, l in enumerate(lengths) if l > t), len(pts)) - 1)); f = (t - lengths[k]) / max(1e-6, lengths[k + 1] - lengths[k]); return pts[k].lerp(pts[k + 1], min(1, f))
    out = [grid(lambda u, v: ((u - 0.5) * d, along(v).x + 0.02 * abs(math.sin(u * d * 4.4)) * (1 if along(v).x < 0 else -1), along(v).y + 0.02), 90, 120, 0, skin, angle=50)]
    rim = [(d / 2, p.x, p.y + 0.02) for p in pts]; out += [pipe(rim, 0.10, steel, smooth=False), pipe([(d / 2 - 0.02, p.x * 0.965, p.y * 0.985 + 0.10) for p in pts], 0.05, steel, smooth=False)]
    out += [box((d - 0.1, 2 * w - 0.15, 0.14), (0, 0, z), mat=steel) for z in (0.45, 3.25)] + [box((d + 0.5, 2 * w + 0.5, 0.10), (0.1, 0, h), mat=deckplate())] + [box((d - 0.9, 2 * w - 0.4, h - 1), (-0.35, 0, 0.6), bevel=0, mat=dark())]
    # The open end: panes from cars, shops and boats.
    rnd = random.Random(12); kinds = [(WARM, 0.5), (rgb("#e9a75a"), 0.30), (None, 0), (rgb("#d7a25a"), 0.36), (None, 0), (WARM, 0.24), (rgb("#c98a4c"), 0.16)]
    for z0, z1, skip in ((0.62, 3.2, True), (3.42, 6.15, False)):
        y = -w + (0.45 if z0 < 1 else 0.15)
        while y < w - 0.5:
            a = min(rnd.uniform(0.6, 1.15), w - 0.15 - y); door_here = skip and 0.2 < y + a / 2 < 1.4; z = z0
            if door_here: a = 1.05; out += door((d / 2 - 0.05, y + a / 2, z0), "#66605a", 0.92, 2.05, face="x", seed=9); z = z0 + 2.2
            while z < z1 - 0.2:
                b = min(rnd.uniform(0.5, 1.2), z1 - z); lit, power = rnd.choice(kinds); x = d / 2 - 0.08 + rnd.uniform(-0.03, 0.03)
                out += window((x, y + a / 2, z + 0.04), a - 0.12, b - 0.12, lit, (rnd.choice((1, 1, 2)), 1), rnd.choice((steel, greywood(), galva())), "x", power, rnd.randint(0, 99)) if rnd.random() < 0.8 else [box((0.04, a - 0.04, b - 0.04), (x, y + a / 2, z), mat=greywood())]; z += b
            y += a
    out += [box((0.9, 2 * w - 0.6, 0.06), (d / 2 + 0.40, 0, 3.22), mat=steel)] + rail([(d / 2 + 0.82, -w + 0.4, 3.28), (d / 2 + 0.82, w - 0.4, 3.28)], 0.95) + bulkhead_lamp((d / 2 + 0.02, 1.75, 2.75), "x") + bulkhead_lamp((d / 2 + 0.02, -1.3, 5.3), "x", WARM) + [box((0.7, 1.4, 0.34), (d / 2 + 0.35, 0.95, 0), mat=greywood())]
    out += flat([porthole((x, -w - 0.01, z), 0.2, lit) for x, z, lit in ((-2.1, 4.7, WARM), (-0.8, 4.7, None), (0.5, 4.7, WARM), (1.8, 4.7, WARM), (-1.6, 2.2, None), (0.9, 2.2, WARM))]) + stovepipe((-1.2, 1.4, h + 0.1), 1.3) + place(tank(), (0.8, 1.9, h + 0.1)) + rail([(-2.9, -3.45, h + 0.1), (3.1, -3.45, h + 0.1), (3.1, 3.5, h + 0.1)], 0.9) + laundry((-2.8, -3.2, h + 1.9), (2.9, -3.2, h + 1.8), 6, 21) + [strut((x, -3.2, h + 0.1), (x, -3.2, h + 1.95), 0.05, mat=greywood()) for x in (-2.8, 2.9)]
    return out + [strut((x, -w - 0.55, 0), (x, -w + 0.05, 2.1), 0.18, mat=greywood(), bevel=0.04) for x in (-2.3, 2.0)]


def wheelhouse():
    """A ship's bridge on a base of sleepers."""
    pale = coat("#80857f", dict(grime=0.45), rust=0.40, streaks=0.8, seed=61, scale=0.4, seams=(2.4, 1.25), tide=0.4); steel = iron(); out = [box((5.4, 4.7, 2.55), (0, 0, 0.25), bevel=0.05, mat=pale), box((5.0, 4.4, 0.3), mat=greywood()), box((6.1, 5.4, 0.09), (0, 0, 2.8), mat=deckplate())]
    out += door((0.3, -2.38, 0.3), "#6a4b3a", seed=11) + [box((1.3, 0.55, 0.16), (0.3, -2.65, 0), mat=greywood())] + bulkhead_lamp((1.0, -2.36, 2.3)) + window((-1.5, -2.37, 1.2), 1.0, 0.7, seed=2, panes=(2, 1)) + window((2.0, -2.37, 1.2), 0.6, 0.6, None) + window((2.72, 0.2, 1.2), 1.1, 0.7, face="x", seed=1)
    h = 2.89; out += [box((4.4, 4.0, 0.95), (0, 0, h), bevel=0.04, mat=pale), box((4.1, 3.7, 1.0), (0, 0, h + 0.95), bevel=0, mat=dark()), box((5.2, 4.8, 0.10), (0.05, 0, h + 1.95), bevel=0.03, mat=steel), box((5.0, 4.6, 0.14), (0.05, 0, h + 2.05), bevel=0.05, mat=pale)]
    out += flat([place(window((0, 0, 0), 0.92, 0.88, WARM if i in (1, 2) else rgb("#c98f4e") if i == 3 else None, (1, 1), pale, seed=i), (-1.62 + i * 1.08, -2.05, h + 0.98), (-9, 0, 0)) for i in range(4)] + [place(window((0, 0, 0), 0.86, 0.88, WARM if i in (0, 2) else None, (1, 1), pale, seed=i), (2.24, -1.47 + i * 0.98, h + 0.98), (0, -0, 90)) for i in range(4)])
    out += rail([(-3.0, -2.65, h), (3.0, -2.65, h), (3.0, 2.6, h)], 0.95) + [cyl(0.06, 2.0, (-0.9, 0.3, h + 2.2), mat=steel), box((0.16, 1.7, 0.18), (-0.9, 0.3, h + 3.6), (0, 0, 35), bevel=0.04, mat=galva()), cyl(0.05, 0.5, (1.5, -1.3, h + 2.18), mat=steel), cyl(0.24, 0.32, (1.42, -1.3, h + 2.78), (0, 90, 0), mat=dark()), cyl(0.21, 0.02, (1.75, -1.3, h + 2.78), (0, 90, 0), mat=glow(WARM, 0.5))] + stovepipe((-1.7, 1.2, h + 2.15), 0.9)
    out += [lifebuoy((-1.2, -2.72, h + 0.45))] + ladder((-2.55, -2.72, 0), h + 0.7)
    return out


def harbour_office():
    """Two containers for an office and a glass room on top of them."""
    y = -CW - 0.05; out = place(container(**{**KINDS[2], "side": False, "seed": 201, "on_roof": "", "end": "plain", "lamp": False}), (0, 1.24, 0)) + place(container(**{**KINDS[7], "seed": 202, "on_roof": "", "end": "plain", "lamp": False, "mark": "diamond", "rust": 0.5}), (0, -1.24, 0)); H = CH + 0.02; steel = iron()
    out += door((1.0, y, 0.10), "#59594a", 0.95, 2.05, seed=5) + bulkhead_lamp((1.62, y, 2.25)) + window((-0.6, y - 0.01, 1.05), 1.5, 0.85, seed=4, panes=(4, 2)) + window((CL / 2 + 0.03, -1.2, 1.05), 1.2, 0.8, face="x", seed=2, panes=(3, 2)) + awning((0.2, y, 2.6), 3.4, 0.7, 5) + [box((1.2, 0.5, 0.12), (1.0, y - 0.27, 0), mat=greywood())]
    board = shared("t_board", lambda: _dirty(paint("bo", rgb("#2c3734")), dust=0.35)); out += [box((1.1, 0.05, 0.8), (2.4, y - 0.05, 0.95), mat=greywood()), box((1.0, 0.03, 0.7), (2.4, y - 0.08, 1.0), mat=board)] + [box((0.17, 0.012, 0.22), (2.05 + 0.23 * (k % 4), y - 0.10, 1.05 + 0.31 * (k // 4)), (0, 5 * noise3(k * 3.3, 1), 0), bevel=0, mat=shared(f"t_paper {k % 3}", lambda k=k: _dirty(paint("pa", rgb(("#b3ac98", "#a59f8c", "#8f8a7c")[k % 3])), grime=0.35))) for k in range(8) if k != 5]
    cab = coat("#4c5a5c", dict(grime=0.4), rust=0.36, streaks=0.6, seed=71, scale=0.5); w, d, x0 = 3.6, 3.4, 0.9; out += [box((w, d, 0.85), (x0, 0.3, H), bevel=0.03, mat=cab), box((w - 0.25, d - 0.25, 1.15), (x0, 0.3, H + 0.85), bevel=0, mat=dark()), box((w + 0.7, d + 0.7, 0.10), (x0 + 0.05, 0.3, H + 2.02), mat=steel)] + [strut((x0 + a * w / 2, 0.3 + b * d / 2, H + 0.8), (x0 + a * w / 2, 0.3 + b * d / 2, H + 2.05), 0.08, mat=cab) for a in (-1, 1) for b in (-1, 1)]
    out += flat([window((x0 - 1.18 + i * 1.18, 0.3 - d / 2 - 0.01, H + 0.88), 1.06, 1.05, (WARM, WARM, None)[i], (1, 1), cab, seed=i) for i in range(3)] + [window((x0 + w / 2 + 0.01, 0.3 - 1.12 + i * 1.12, H + 0.88), 1.0, 1.05, (None, WARM, WARM)[i], (1, 1), cab, "x", seed=i + 4) for i in range(3)])
    out += place([tin(w + 0.9, d + 0.9, (0, 0, 0), (-87, 0, 0), 8, "#6b7378")], (x0 + 0.05, 0.3 - d / 2 - 0.45, H + 2.16)) + rail([(-3.0, -2.4, H), (3.0, -2.4, H), (3.0, 2.4, H)], 0.95) + ladder((-2.6, -CW - 0.12, 0), H + 0.9)
    mx, my = -2.0, 1.4; out += [truss((mx, my, H), (mx, my, H + 6.2), 0.34, 0.34, 0.55, 0.035, 0.02, steel, up=(0, 1, 0)), ball(0.09, (mx, my, H + 6.35), mat=glow(rgb("#ff3b28"))), strut((mx - 0.7, my, H + 5.0), (mx + 0.7, my, H + 5.0), 0.03, mat=steel), strut((mx, my - 0.5, H + 4.4), (mx, my + 0.5, H + 4.4), 0.03, mat=steel)] + [strut((mx + k, my, H + 4.7), (mx + k, my, H + 5.4), 0.018, mat=steel) for k in (-0.7, -0.35, 0.35, 0.7)]
    out += [cable((mx, my, H + 5.9), (px, py, H + 0.05), 0.12, 0.010, steel) for px, py in ((-3.0, -2.3), (2.95, 2.4), (-3.0, 2.4))] + [cable((mx, my, H + 3.2), (x0 - w / 2, 0.0, H + 2.0), 0.25, 0.014, rubber())]
    panel = shared("t_solar", lambda: _dirty(paint("sl", rgb("#1f2a3a"), vary=0.1), dust=0.45)); out += place([box((1.5, 0.95, 0.04), mat=galva()), box((1.44, 0.89, 0.02), (0, 0, 0.035), mat=panel)] + [box((0.012, 0.89, 0.008), (x, 0, 0.055), bevel=0, mat=galva()) for x in np.linspace(-0.5, 0.5, 5)], (-1.9, -1.2, H + 0.35), (24, 0, 0)) + [strut((x, -0.8, H), (x, -0.8, H + 0.5), 0.04, mat=steel) for x in (-2.5, -1.3)]
    return out


def houses(s):
    for name, make in (("hull_house_1", boat_house), ("hull_house_2", slice_house), ("hull_house_3", wheelhouse), ("harbour_office", harbour_office)):
        objs = flat(make()); s.still(name, objs); kit.drop(*objs)


# ---------------------------------------------------------------- cranes

def bogie(x, y, m):
    parts = [box((0.55, 2.0, 0.5), (0, 0, 0.28), bevel=0.06, mat=m), box((0.40, 2.5, 0.12), (0, 0, 0.0), mat=iron())] + [cyl(0.30, 0.24, (-0.12, yy, 0.32), (0, 90, 0), mat=dark(), seg=22) for yy in (-0.62, 0.62)] + [cyl(0.30, 0.03, (0.28, yy, 0.32), (0, 90, 0), mat=iron(), seg=22) for yy in (-0.62, 0.62)] + [box((0.62, 0.4, 0.32), (0, 0, 0.75), bevel=0.04, mat=m)]
    return place(parts, (x, y, 0))


def winch(x, z, body, house, steel):
    """The machine house on the trolley and its two drums of cable."""
    drum = lambda y: place([cyl(0.30, 1.15, mat=shared("t_wound", lambda: coat("#4a4844", rust=0.55, streaks=0.1, scale=1.4, seed=21)), seg=26)] + [pipe([(0.31 * math.cos(a), 0.31 * math.sin(a), 0.12 + 0.05 * i) for a in [2 * math.pi * k / 18 for k in range(19)]], 0.024, steel, seg=4) for i in range(19)] + [cyl(0.44, 0.05, (0, 0, h), mat=body, seg=26) for h in (0.0, 1.10)], (x + 1.0, y, z + 0.52), (90, 0, 0))
    out = [box((1.55, 2.3, 1.45), (x - 0.35, 0.45, z), bevel=0.04, mat=house), box((0.06, 0.72, 1.18), (x + 0.44, 0.95, z + 0.04), mat=steel), box((0.03, 0.03, 0.14), (x + 0.49, 0.68, z + 0.55), mat=dark()), box((0.9, 0.05, 0.62), (x - 0.35, -0.71, z + 0.55), mat=dark())] + [box((0.86, 0.06, 0.035), (x - 0.35, -0.735, z + 0.58 + 0.085 * i), (28, 0, 0), bevel=0.004, mat=house) for i in range(7)]
    out += [strut((x - 0.35 + a * 0.76, -0.70, z), (x - 0.35 + a * 0.76, -0.70, z + 1.44), 0.06, mat=house) for a in (-1, 1)] + place([tin(1.95, 2.75, (0, 0, 0), (-86, 0, 0), 7, "#6b7378")], (x - 0.35, -0.98, z + 1.52)) + drum(0.12) + drum(1.62)
    return out + [box((0.34, 0.5, 0.42), (x + 1.0, 1.95, z), bevel=0.04, mat=house)] + rail([(x - 1.2, -2.05, z), (x + 1.2, -2.05, z), (x + 1.2, 2.05, z)], 0.95) + [cyl(0.05, 0.7, (x - 0.8, 1.1, z + 1.55), mat=steel), cyl(0.09, 0.06, (x - 0.8, 1.1, z + 2.25), mat=steel)]


def cranes(s):
    body = coat("#737059", dict(grime=0.45), rust=0.52, streaks=0.7, fade=0.45, seed=81, scale=0.35, marks=[(stencil("OMIMO", 0.78), "xz", -4.5, 12.58, rgb("#2f3230")), (diamond(), "xz", 6.75, 12.62, rgb("#b0641c"))]); steel = iron(); Z = 11.9; X, Y = 7.75, 3.5; out = []
    for x in (-X, X):
        out += bogie(x, -Y, body) + bogie(x, Y, body) + [strut((x, y, 1.0), (x, y * 0.62, Z), 0.62, 0.55, body, 0.03) for y in (-Y, Y)] + [strut((x, -Y * 0.86, 4.1), (x, Y * 0.86, 4.1), 0.34, 0.42, body, 0.02), strut((x, -Y * 0.93, 1.3), (x, Y * 0.93, 1.3), 0.26, 0.34, body, 0.02), strut((x, -Y * 0.84, 4.2), (x, Y * 0.66, Z - 0.8), 0.14, 0.14, steel), strut((x, Y * 0.84, 4.2), (x, -Y * 0.66, Z - 0.8), 0.14, 0.14, steel)]
        out += [strut((x + (1.9 if x < 0 else -1.9), y * 0.62, Z), (x, y * 0.70, Z - 2.9), 0.22, 0.26, body, 0.02) for y in (-Y, Y)]
    for y in (-1.75, 1.75): out += [box((22.0, 0.42, 1.3), (0, y, Z), bevel=0.02, mat=body), box((22.0, 0.62, 0.06), (0, y, Z + 1.3), mat=steel), box((22.0, 0.62, 0.06), (0, y, Z - 0.03), mat=steel)] + [box((0.05, 0.10, 1.2), (x, y - 0.24, Z + 0.05), bevel=0, mat=body) for x in np.arange(-10.5, 11, 1.5) if x != -4.5]
    out += [strut((x, -1.7, Z + 0.4), (x, 1.7, Z + 0.4), 0.26, 0.5, body, 0.02) for x in (-10.8, -7.75, 7.75, 10.8)] + [box((22, 0.75, 0.05), (0, -2.36, Z + 0.35), mat=steel)] + rail([(-10.9, -2.72, Z + 0.4), (10.9, -2.72, Z + 0.4)], 1.0, gap=1.55) + rail([(11.0, -1.9, Z + 1.35), (11.0, 1.9, Z + 1.35)], 1.0)
    # Trolley, cab and the spreader on its falls.
    tx = 2.6; house = coat("#56666a", dict(grime=0.4), rust=0.42, streaks=0.6, seed=85, scale=0.5); out += [box((2.6, 4.3, 0.35), (tx, 0, Z + 1.36), mat=body), *winch(tx, Z + 1.71, body, house, steel), box((1.5, 1.35, 1.75), (tx + 1.9, -1.0 - 1.75, Z - 2.0), bevel=0.05, mat=house), strut((tx + 1.9, -2.4, Z - 0.3), (tx + 1.9, -2.4, Z + 1.4), 0.2, mat=steel)]
    out += window((tx + 1.9, -1.0 - 1.75 - 0.69, Z - 1.45), 1.2, 1.0, None, (2, 1), house) + window((tx + 2.66, -2.75, Z - 1.45), 1.05, 1.0, WARM, (1, 1), house, "x"); hz = 6.3
    out += [cable((tx + a * 0.55, b * 0.5, Z + 1.4), (tx + a * 0.9, b * 0.55, hz + 0.55), 0.0, 0.022, steel) for a in (-1, 1) for b in (-1, 1)] + place([box((1.9, 1.2, 0.28), (0, 0, 0.25), bevel=0.04, mat=body), box((5.9, 0.30, 0.26), (0, 0, 0.0), mat=body)] + [box((0.22, 2.4, 0.24), (sx * 2.9, 0, 0.0), mat=body) for sx in (-1, 1)] + [box((0.16, 0.16, 0.24), (sx * 2.9, sy * 1.12, -0.2), mat=steel) for sx in (-1, 1) for sy in (-1, 1)], (tx, 0, hz), (0, 1.5, 7))
    # The way up, zigzag inside the right leg; chains and rags hang where they were left.
    z = 0.9
    for k in range(4): y0, y1 = (-2.5, 1.6) if k % 2 == 0 else (1.6, -2.5); f = stairs(0, abs(y1 - y0), z, z + 2.6, 0, 0.62, steel); out += place(f, (X + 0.72, y0, 0), (0, 0, 90 if y1 > y0 else -90)) + [box((0.8, 0.85, 0.05), (X + 0.72, y1 + (0.35 if y1 > y0 else -0.35), z + 2.6), mat=steel)]; z += 2.6
    for x in (-6.5, 6.5): out += [strut((x, -2.0, Z), (x, -2.45, Z - 0.05), 0.08, mat=steel), box((0.55, 0.36, 0.22), (x, -2.4, Z - 0.30), (18, 0, 0), bevel=0.04, mat=dark()), box((0.46, 0.28, 0.03), (x, -2.42, Z - 0.325), (18, 0, 0), bevel=0, mat=glow(SODIUM))]
    out += [cable((-9.6, -1.95, Z), (-7.9, -2.2, Z - 3.4), 0.5, 0.03, steel), cable((-3.6, -1.95, Z), (0.4, -1.95, Z), 1.1, 0.03, rubber()), cable((-7.7, -2.1, 5.6), (-7.2, -2.7, 0.6), 0.1, 0.025, rubber()), cyl(0.07, 0.9, (tx, 0.4, Z + 3.0), mat=steel), ball(0.09, (tx, 0.4, Z + 3.95), mat=glow(rgb("#ff3b28")))]
    objs = flat(out); s.still("crane_gantry", objs); kit.drop(*objs)
    jib = coat("#6f5a44", dict(grime=0.45, mud=0.4), rust=0.62, streaks=0.4, fade=0.5, seed=91, scale=0.6); m1, m2 = (0.7, 0.05, 0.78), (-5.2, 0.35, 0.62); parts = [truss(m2, m1, 1.05, 1.05, 0.95, 0.095, 0.05, jib), truss(m1, (5.0, -0.45, 0.42), 0.95, 0.80, 0.85, 0.09, 0.05, jib)]
    bend(parts, [(Vector((0.6, -0.4, 1.3)), 0.9, Vector((0.1, 0.25, -0.45))), (Vector((-3.2, 0.2, 1.2)), 0.7, Vector((0, 0.1, -0.2)))]); sheave = [cyl(0.42, 0.10, (0, 0.05 + 0.16 * k, 0), (90, 0, 0), mat=steel, seg=26) for k in (-1, 0, 1)] + [box((0.9, 0.05, 0.75), (0, y, -0.38), bevel=0.02, mat=jib) for y in (-0.32, 0.32)]
    parts += place(sheave, (5.1, -0.45, 0.48), (12, 0, 0)) + [pipe([(4.9, -0.6, 0.9), (3.0, -0.75, 0.98), (1.2, -0.75, 0.2), (0.0, -0.85, 0.03), (-1.5, -0.8, 0.02), (-2.4, -0.65, 0.03)], 0.024, steel), pipe([(4.8, -0.35, 0.92), (2.0, -0.2, 1.22), (-1.0, 0.2, 1.38), (-4.9, 0.4, 1.2)], 0.024, steel)]
    hook = [box((0.42, 0.28, 0.55), (0, 0, 0.55), bevel=0.06, mat=jib), pipe([(0, 0, 0.55), (0, 0, 0.38), (0.13, 0, 0.26), (0.14, 0, 0.10), (0, 0, 0.0), (-0.14, 0, 0.08), (-0.16, 0, 0.2)], 0.055, steel)]; parts += place(hook, (-2.6, -0.62, 0.17), (82, 0, 35)) + [box((1.1, 1.3, 0.35), (-5.2, 0.35, 0.0), mat=greywood()), kit.debris(26, 0.9, [iron(), dark()], (0.02, 0.07), at=(0.7, -0.5, 0))]
    objs = flat(parts); s.still("crane_arm", objs); kit.drop(*objs)


# ---------------------------------------------------------------- along the water

def chain(points, r=0.05, mat=None):
    """Links along a curve; r is the bar."""
    pts = [Vector(p) for p in points]; dense = []
    for a, b in zip(pts, pts[1:]): dense += [a.lerp(b, i / 24) for i in range(24)]
    dense.append(pts[-1]); step, out, last, k = r * 5.2, [], dense[0], 0; m = mat or shared("t_chain", lambda: coat("#45423f", rust=0.8, streaks=0.1, scale=1.5, seed=9))
    link = pipe([(math.copysign(1, math.cos(a)) * r * 1.3 + r * 2.0 * math.cos(a), r * 2.0 * math.sin(a), 0) for a in np.linspace(0.001, 2 * math.pi + 0.001, 21)], r, m, smooth=False); base = kit.join([link], "link")
    for p in dense[1:]:
        if (p - last).length < step: continue
        o = base.copy(); bpy.context.scene.collection.objects.link(o); o.matrix_world = Matrix.Translation((p + last) / 2) @ (p - last).to_track_quat("X", "Z").to_matrix().to_4x4() @ Matrix.Rotation(R(90 if k % 2 else 12), 4, "X"); out.append(o); last = p; k += 1
    bpy.context.view_layer.update(); done = kit.join(out, "chain"); bpy.data.objects.remove(base); return done


def coil(at, r, turns, thick, mat=None, layers=1, seed=0):
    rnd = random.Random(seed); x, y, z = at; pts = []
    for l in range(layers):
        for i in range(int(turns * 14)): a = i / 14 * 2 * math.pi; k = r - (i / 14) * thick * 1.75; k *= 1 + rnd.uniform(-0.015, 0.015); pts.append((x + k * math.cos(a), y + k * math.sin(a), z + thick * (1 + 1.7 * l) + rnd.uniform(-0.1, 0.1) * thick))
    return pipe(pts, thick, mat or hemp(), seg=8)


def net_pile(w, d, h, seed, color):
    """A heap of net: a lumpy cloth of knotted cord with floats on it."""
    m = bpy.data.materials.new("net"); m.use_nodes = True; t, p = kit.Tree(m), kit.principled(m); at = t.node("TexCoord", 3); n = t.noise(at, 4.0); wob = t.node("VectorMath", 0, {"operation": "ADD"}, _0=at, _1=t.node("VectorMath", 0, {"operation": "SCALE"}, _0=t.node("TexNoise", 1, Vector=at, Scale=3.0)))
    cell = t.node("TexVoronoi", 0, {"feature": "DISTANCE_TO_EDGE"}, Vector=wob, Scale=17.0); cord = t.ramp(cell, 0.10, 0.03); c = rgb(color); t.put(p.inputs["Base Color"], t.mix(cord, tuple(v * 0.22 for v in c) + (1,), t.mix(n, tuple(v * 0.7 for v in c) + (1,), tuple(v * 1.35 for v in c) + (1,)))); t.put(p.inputs["Normal"], t.node("Bump", Strength=0.9, Distance=0.03, Height=cord)); weather(m, grime=0.3)
    def fn(u, v):
        x, y = 2 * u - 1, 2 * v - 1; r = math.hypot(x, y) * (1 + 0.22 * noise3(x * 1.7 + seed, y * 1.7)); return x * w / 2, y * d / 2, h * max(0, 1 - r * r) ** 0.6 * (0.85 + 0.5 * noise3(u * 3 + seed, v * 3)) + 0.05 * noise3(u * 12, v * 12, seed) - 0.02 - 0.5 * max(0, r - 0.9)
    rnd = random.Random(seed); out = [trim(grid(fn, 60, 50, 0, m))]
    for _ in range(9): u, v = rnd.uniform(0.26, 0.76), rnd.uniform(0.16, 0.66); out.append(ball(0.075, Vector(fn(u, v)) + Vector((0, 0, 0.03)), (1.35, 1, 1), shared("t_float", lambda: _dirty(paint("fl", rgb("#8f5f45"), vary=0.2), grime=0.5))))
    return out + [pipe([Vector(fn(0.1 + 0.8 * k / 14, 0.25 + 0.2 * math.sin(k * 1.3))) + Vector((0, 0, 0.02)) for k in range(15)], 0.014, hemp())]


def pier(kind):
    """Four metres of deck at z = 0; the skirt hangs below on the side of the water."""
    rnd = random.Random(kind * 7); wood = shared("t_pier", lambda: _dirty(kit.texture("wood_planks_grey", scale=0.55, tint=(0.98, 0.96, 0.93)), grime=0.32, moss=0.05)); pile = shared("t_pile", lambda: _dirty(kit.texture("weathered_planks", scale=0.5, tint=(0.70, 0.69, 0.67)), grime=0.5, moss=0.14)); out = []; n = 17
    for i in range(n):
        x = -2 + 4 * (i + 0.5) / n; lost = kind == 4 and i in (4, 5, 11); short = rnd.uniform(-0.05, 0.06) if kind != 3 else 0.0
        if lost and i != 5: a, b = (-2, rnd.uniform(-0.9, 0.2)); out.append(box((4 / n - 0.018, b - a, 0.05), (x, (a + b) / 2, -0.03), (rnd.uniform(-3, 3), 0, rnd.uniform(-2, 2)), bevel=0.008, mat=wood))
        elif not lost: o = box((4 / n - 0.018, 4.0 + short, 0.05), (0, -short / 2, 0), bevel=0.008, mat=wood); out += place([o], (x, 0, -0.045 + rnd.uniform(-0.008, 0.012)), (0, rnd.uniform(-1, 1), rnd.uniform(-0.5, 0.5)))
    out += [box((4.0, 0.14, 0.20), (0, y, -0.25), mat=pile) for y in (-1.86, -0.6, 0.6, 1.86)] + [cyl(0.13, 0.95, (x, -1.86, -0.95), r2=0.12, mat=pile, seg=14) for x in ((-1.35, 1.35) if kind != 3 else (-1.2, 0.4, 1.8))] + [strut((-1.3, -1.93, -0.9), (1.2, -1.93, -0.22), 0.05, 0.12, pile)]
    if kind == 3: out += [box((0.14, 4.0, 0.20), (1.94, 0, -0.25), mat=pile)] + [cyl(0.13, 0.95, (1.86, y, -0.95), mat=pile, seg=14) for y in (-0.2, 1.5)] + [cyl(0.15, 0.42, (1.8, -1.8, -0.02), mat=pile, seg=16), coil((1.8, -1.8, 0.10), 0.19, 1.2, 0.022, layers=3)] + ladder((2.02, 0.7, -0.95), 1.0, "x")
    if kind == 2: out += [cyl(0.13, 0.36, (-1.4, 1.82, -0.02), mat=pile, seg=14), rope_line([(-1.4, 1.7, 0.2), (-1.2, 1.2, 0.02), (-0.6, 1.0, 0.02), (-0.1, 1.35, 0.02), (0.4, 1.1, 0.02)], 0.02)] + tyre_fender(0.5, -2.0, -0.95, 2, 0.02) 
    if kind == 1: out += tyre_fender(-0.4, -2.0, -0.95, 5, 0.02) + [strut((1.95 - 0.5, -1.99, -0.12), (1.95, -1.99, -0.12), 0.06, mat=iron())]
    return out


def quay():
    """Six metres of concrete edge with its kerb; the water side drops a metre below z = 0."""
    conc = shared("t_conc", lambda: _dirty(kit.texture("concrete_wall_006", scale=0.4, tint=(0.62, 0.62, 0.60)), grime=0.4, moss=0.25)); wet = shared("t_wet", lambda: _dirty(kit.texture("concrete_wall_006", scale=0.4, tint=(0.36, 0.38, 0.35)), grime=0.5, moss=0.55)); rnd = random.Random(5)
    out = [kit.dent(box((1.98, 0.46, 0.24), (-2 + 2 * i, 0.24, 0), bevel=0.03, mat=conc), 0.02, 1.5, i, 5) for i in range(3)] + [box((6.0, 0.10, 0.62), (0, 0.05, -0.60), bevel=0, mat=conc), box((6.0, 0.14, 0.45), (0, 0.05, -1.0), bevel=0, mat=wet), box((6.0, 0.06, 0.14), (0, -0.02, 0.02), mat=iron())]
    return out + flat([[tyre_fender(x, -0.02, -1.42, i)[1], pipe([(x - 0.12, 0.2, 0.245), (x - 0.05, -0.04, 0.22), (x, -0.10, -0.4)], 0.018, hemp())] for i, x in enumerate((-1.9, 0.9))]) + ladder((2.35, -0.05, -1.0), 1.25)


def sea_rail():
    steel = coat("#5f6d70", dict(grime=0.35), rust=0.6, streaks=0.6, scale=0.8, seed=33); posts = [cyl(0.035, 1.08, (x, 0, 0), mat=steel, seg=12) for x in (-1.94, -0.65, 0.65, 1.94)] + [cyl(0.09, 0.03, (x, 0, 0), mat=steel, seg=12) for x in (-1.94, -0.65, 0.65, 1.94)]
    top = [(-2, 0, 1.08), (-0.9, 0, 1.08), (-0.1, -0.03, 1.03), (0.5, -0.05, 1.05), (2, 0, 1.08)]; return posts + [pipe(top, 0.032, steel), pipe([(-2, 0, 0.72), (2, 0, 0.72)], 0.020, steel), chain([(-1.94, 0, 0.42), (-1.3, 0, 0.28), (-0.65, 0, 0.42), (0, 0, 0.30), (0.65, 0, 0.42), (1.3, 0, 0.29), (1.94, 0, 0.42)], 0.014), place([box((0.5, 0.012, 0.42), mat=cloth("#6a4040"))], (-1.3, -0.05, 0.63), (4, 0, 0))[0]]


def sodium(kind):
    steel = coat("#5c676b", dict(grime=0.4, mud=0.3), rust=0.55, streaks=0.65, scale=0.6, seed=40 + kind); out = [cyl(0.115, 6.4, r2=0.065, mat=steel, seg=18), box((0.34, 0.34, 0.06), mat=steel), box((0.2, 0.16, 0.5), (0.09, 0, 0.7), bevel=0.02, mat=steel)] + [cyl(0.02, 0.09, (a, b, 0.05), mat=iron(), seg=8) for a in (-0.13, 0.13) for b in (-0.13, 0.13)]
    for sx in ((1,) if kind == 1 else (1, -1)):
        out += [pipe([(0, 0, 6.3), (sx * 0.35, 0, 6.62), (sx * 1.0, 0, 6.78), (sx * 1.5, 0, 6.80)], 0.036, steel)]; tilt = 0 if not (kind == 2 and sx == 1) else 9
        out += place([_solid([(-0.36, -0.15, 0.02), (0.36, -0.12, 0.02), (-0.36, 0.15, 0.02), (0.36, 0.12, 0.02), (-0.30, -0.08, 0.17), (0.26, -0.06, 0.12), (-0.30, 0.08, 0.17), (0.26, 0.06, 0.12)], steel, 0.02), box((0.52, 0.20, 0.05), (0.02, 0, -0.03), bevel=0.02, mat=glow(SODIUM, 1.0))], (sx * 1.72, 0, 6.70), (0, tilt, 0 if sx > 0 else 180))
    out += [cable((0, -0.1, 4.6), (0.06, -0.12, 1.0), 0.03, 0.012, rubber())]; return out + ([box((0.5, 0.02, 0.7), (0, -0.115, 1.7), mat=shared("t_paper0", lambda: _dirty(paint("pp", rgb("#a59f8c")), grime=0.45))), box((0.62, 0.05, 0.36), (0.0, 0.13, 3.0), (0, 0, 90), mat=galva())] if kind == 2 else [lathe([(0.03, 0), (0.05, 0.12), (0.16, 0.30)], (0.10, 0, 4.4), (0, 90, 0), mat=galva(), seg=18)])


def ground(on):
    """Shows or hides the plane that occludes whatever is below z = 0."""
    for o in bpy.data.objects:
        if o.name.startswith("floor"): o.hide_render = not on


def dock(s):
    ground(False)
    def one(name, objs, turn=0): objs = flat(objs); s.still(name, objs, turn); kit.drop(*objs)
    for k in (1, 2, 3, 4): one(f"pier_{k}", pier(k))
    one("tether_quay_1", quay()); one("tether_quay_2", quay(), -90)
    ground(True); one("tether_rail_1", sea_rail() + [lifebuoy((0.8, -0.13, 0.62), (80, 0, 0)), pipe([(0.72, -0.03, 1.0), (0.80, -0.12, 0.94), (0.88, -0.03, 1.0)], 0.012, hemp())]); one("tether_rail_2", sea_rail(), 90)
    one("tether_laundry", [strut((x, 0, 0), (x + 0.04, 0, 2.15), 0.075, mat=greywood()) for x in (-2, 2)] + [strut((x - 0.3, 0, 2.05), (x + 0.3, 0, 2.05), 0.05, mat=greywood()) for x in (-2, 2)] + laundry((-2, -0.02, 2.06), (2, -0.02, 2.06), 6, 31, 0.10) + [ph("wicker_basket_01", (0.8, -0.25, 0), 30)])
    cast = lambda: shared("t_cast", lambda: coat("#43474a", dict(grime=0.35), rust=0.6, streaks=0.35, scale=0.9, seed=60))
    head = lambda at: lathe([(0, 0), (0.30, 0), (0.30, 0.05), (0.17, 0.09), (0.155, 0.42), (0.24, 0.50), (0.25, 0.57), (0.16, 0.63), (0, 0.64)], at, mat=cast(), seg=28)
    one("bollard_1", [head((0, 0, 0)), coil((0, 0, 0.10), 0.25, 1.2, 0.032, layers=4, seed=2), rope_line([(0.24, 0, 0.14), (0.4, -0.2, 0.05), (0.42, -0.45, 0.03), (0.2, -0.55, 0.03)], 0.032)])
    one("bollard_2", [box((1.7, 0.62, 0.10), bevel=0.03, mat=cast()), head((-0.5, 0, 0.08)), head((0.5, 0, 0.08)), rope_line([(-0.5 + 0.22 * math.cos(a) if k % 2 else 0.5 + 0.22 * math.cos(a), 0.22 * math.sin(a), 0.28 + 0.03 * k) for k in range(5) for a in ((math.pi * 0.5, math.pi, math.pi * 1.5) if k % 2 else (math.pi * 1.5, 0, math.pi * 0.5))], 0.03)])
    rnd = random.Random(3); pts = []
    for i in range(60): a = i * 0.83; q = 0.72 * (1 - i / 75) * (0.8 + 0.2 * math.sin(i * 1.7)); pts.append((q * math.cos(a), q * math.sin(a), 0.05 + 0.40 * (i / 60) ** 0.8 * (1 - q * 0.5)))
    one("chain_1", [chain(pts, 0.036)]); red = coat("#8f2a20", dict(grime=0.25), rust=0.28, streaks=0.2, scale=1.6, seed=31, fade=0.15); bar = shared("t_signbar", lambda: _dirty(paint("sb", rgb("#b9b2a2"), vary=0.2), grime=0.35))
    plate = place([box((0.56, 0.40, 0.008), bevel=0.02, mat=red), box((0.40, 0.085, 0.003), (0, 0, 0.008), bevel=0, mat=bar)] + [cyl(0.012, 0.004, (x, 0.16, 0.007), bevel=0, mat=black(), seg=10) for x in (-0.23, 0.23)], (-0.62, -0.27, 0.035), (5, 3, 24)); wire = [pipe([(-0.62 + a, -0.27 + b, 0.06), (-0.68 + a * 0.9, -0.08 + b * 0.8, 0.13), (-0.66 + a * 0.7, 0.03 + a * 0.55, 0.10)], 0.008, galva(), seg=6) for a, b in ((-0.27, 0.05), (0.15, 0.24))]
    one("chain_2", [chain([(-2, 0.15, 0.05), (-1.2, -0.25, 0.05), (-0.3, 0.2, 0.05), (0.6, 0.05, 0.05), (1.3, -0.35, 0.05), (2.0, -0.1, 0.05)], 0.045, shared("t_chainlight", lambda: coat("#6a6761", dict(dust=0.25), rust=0.52, streaks=0.1, scale=1.5, seed=9)))] + plate + wire)
    one("nets_1", net_pile(2.1, 1.8, 0.85, 4, "#46594f")); one("nets_3", net_pile(2.8, 1.2, 0.75, 9, "#6a5540") + [box((1.2, 1.0, 0.14), (-0.9, 0.1, 0), mat=greywood())] + drum((1.15, 0.25, 0), "#4b5d4d"))
    hung = shared("t_hungnet", lambda: _net_sheet("#5b6f62")); one("nets_2", [strut((x, 0.25, 0), (x, 0.0, 2.1), 0.07, mat=greywood()) for x in (-1.95, 0, 1.95)] + [strut((x, -0.25, 0), (x, 0.0, 2.1), 0.07, mat=greywood()) for x in (-1.95, 0, 1.95)] + [strut((-2.05, 0, 2.08), (2.05, 0, 2.12), 0.06, mat=greywood())] + [grid(lambda u, v, k=k: (-1.95 + u * 3.9, -0.03 - k * 0.05 - 0.26 * v + 0.07 * noise3(u * 7, v * 3, k), 2.12 - 0.10 * math.sin(math.pi * ((u * 4) % 1)) - v * (1.55 + 0.35 * noise3(u * 3, k * 5))), 80, 26, 0, hung) for k in (0, 1)] + [ball(0.07, (-1.7 + 0.42 * k, -0.08, 2.03 - 0.05 * (k % 2)), (1.3, 1, 1), shared("t_float", lambda: _dirty(paint("fl", rgb("#8f5f45"), vary=0.2), grime=0.5))) for k in range(9)])
    one("sodium_lamp_1", sodium(1)); one("sodium_lamp_2", sodium(2))
    one("buoy_1", place([ph("ocean_buoy", (0, 0, 0), 25, height=3.7, gain=0.34, tint=(0.86, 0.95, 0.95), dirt=dict(rust=0.55, grime=0.55, streaks=0.5, moss=0.1, fade=0.88))], (0, 0, 0), (0, 5, 0)) + shingle_ring(0.9, 6)); one("buoy_2", [ph("lateral_sea_marker", (0, 0, 0), 200, height=1.9, gain=0.34, tint=(0.86, 0.95, 0.95), dirt=dict(grime=0.55, rust=0.3, moss=0.1, fade=0.88))] + [rope_line([(0.3, -0.2, 0.1), (0.7, -0.45, 0.02), (0.4, -0.8, 0.02), (0.0, -0.6, 0.02)], 0.022)])
    one("anchor", place(anchor_parts(1.35), (-1.05, 0.0, 0.42), (0, 78, 0)) + [chain([(1.55, 0, 0.30), (1.75, -0.25, 0.06), (1.35, -0.6, 0.05), (0.6, -0.65, 0.05), (0.2, -0.85, 0.05)], 0.036)])
    capm = cast(); one("capstan", [lathe([(0, 0), (0.68, 0), (0.68, 0.10), (0.50, 0.14), (0.42, 0.22), (0.30, 0.42), (0.29, 0.66), (0.40, 0.86), (0.46, 0.92), (0.46, 1.02), (0.30, 1.08), (0, 1.09)], mat=capm, seg=36)] + [place([box((0.10, 0.035, 0.42), (0, 0, 0), mat=capm)], (0.345 * math.cos(a), 0.345 * math.sin(a), 0.32), (0, 0, math.degrees(a) + 90))[0] for a in [k * math.pi / 4 for k in range(8)]] + [box((0.13, 0.10, 0.07), (0.43 * math.cos(a), 0.43 * math.sin(a), 0.935), (0, 0, math.degrees(a)), bevel=0.01, mat=black()) for a in [k * math.pi / 4 + 0.2 for k in range(8)]] + [strut((0.2, -0.1, 0.97), (1.35, -0.45, 1.0), 0.07, mat=greywood()), coil((0, 0, 0.36), 0.37, 1.1, 0.03, layers=4, seed=8)])
    one("rope_1", [coil((0, 0, 0), 0.46, 4.4, 0.034, layers=5, seed=4), rope_line([(0.42, -0.1, 0.25), (0.62, -0.3, 0.04), (0.5, -0.62, 0.03)], 0.034)]); one("rope_2", [coil((0.3, 0, 0), 0.42, 5.2, 0.026, layers=1, seed=5), rope_line([(-0.12, 0.02, 0.03), (-0.5, 0.25, 0.026), (-0.9, 0.0, 0.026), (-1.3, 0.15, 0.026), (-1.6, -0.1, 0.026)], 0.026)])
    blue, pale = "#3c566e", "#4c6476"; one("barrels_blue_1", drum((-0.32, 0.22, 0), blue) + drum((0.32, 0.26, 0), pale, rz=80) + drum((0.05, -0.34, 0), blue, rz=200)); one("barrels_blue_2", place([box((1.9, 0.95, 0.13), mat=greywood())], (0, 0, 0)) + drum((-0.6, 0.02, 0.13), pale) + drum((0.03, 0.0, 0.13), blue, rz=50) + drum((0.64, -0.03, 0.13), blue, rz=120) + [box((1.0, 0.7, 0.03), (0.3, 0, 1.02), (0, 0, 5), mat=greywood()), ph("plastic_jerrycan", (0.1, 0.0, 1.05), 20)]); one("barrels_blue_3", place(drum((0, 0, 0), blue), (-0.42, 0.05, 0.30), (0, 90, 18)) + shingle_ring(0.45, 9, 14))


def _net_sheet(color):
    m = bpy.data.materials.new("netsheet"); m.use_nodes = True; t, p = kit.Tree(m), kit.principled(m); at = t.node("TexCoord", 3); x, z = t.xyz(at, 0), t.xyz(at, 2); line = lambda v: t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", t.math("FRACT", t.mul(v, 11.0)), 0.5)), 0.36, 0.42); cord = t.math("MAXIMUM", line(t.math("ADD", x, z)), line(t.math("SUBTRACT", x, z)))
    t.put(p.inputs["Base Color"], t.mix(t.noise(at, 5.0), tuple(v * 0.6 for v in rgb(color)) + (1,), (*rgb(color), 1))); t.put(p.inputs["Alpha"], cord); m["ao"] = 0.3; return m


def shingle_ring(r, seed, n=22):
    rnd = random.Random(seed); mats = [shared(f"t_stone {c}", lambda c=c: _dirty(paint("st", rgb(c), vary=0.3), mud=0.5, moss=0.2)) for c in ("#55534d", "#46453f", "#625d53")]; out = []
    for _ in range(n): a, k = rnd.uniform(0, 6.28), rnd.uniform(0.03, 0.10); q = r * rnd.uniform(0.75, 1.15); out.append(kit.dent(ball(k, (q * math.cos(a), q * math.sin(a), k * 0.3), (1.2, 1, 0.7), rnd.choice(mats)), k * 0.5, 5, rnd.uniform(0, 99)))
    return [kit.join(out, "stones")]


# ---------------------------------------------------------------- the market

def lamp_hanging(at, color=SODIUM, drop=0.35):
    x, y, z = at; return [pipe([(x, y, z), (x, y, z - drop)], 0.008, rubber()), lathe([(0.02, 0.12), (0.045, 0.10), (0.15, 0.0), (0.155, -0.012)], (x, y, z - drop - 0.12), mat=galva(), seg=20), ball(0.05, (x, y, z - drop - 0.13), mat=glow(color))]


def counter(w, d, h, at=(0, 0, 0), seed=0):
    """Boards on drums or crates."""
    x, y, z = at; return drum((x - w / 2 + 0.32, y, z), "#4b5d4d", h=h - 0.05) + drum((x + w / 2 - 0.32, y, z), "#3c566e", h=h - 0.05) + [box((w, d / 4 - 0.012, 0.045), (x + 0.02 * noise3(i * 2.3, seed), y - d / 2 + d * (i + 0.5) / 4, z + h - 0.045), (0, 0, 0.6 * noise3(i, seed)), bevel=0.006, mat=greywood()) for i in range(4)]


def poles(w, d, hf, hb, m=None):
    m = m or greywood(); c = [(-w / 2, d / 2, hb), (w / 2, d / 2, hb), (w / 2, -d / 2, hf), (-w / 2, -d / 2, hf)]; return [strut((x, y, 0), (x, y, h), 0.055, mat=m) for x, y, h in c] + [strut((-w / 2, -d / 2, hf - 0.02), (w / 2, -d / 2, hf - 0.02), 0.045, mat=m), strut((-w / 2, d / 2, hb - 0.02), (w / 2, d / 2, hb - 0.02), 0.045, mat=m)], c


def fish(at, rz=0, k=1.0, hang=False, seed=0):
    """A split, dried fish about 40 cm long."""
    m = shared(f"t_fish {seed % 3}", lambda: _dirty(paint("fi", rgb(("#8b7a60", "#75685a", "#94826a")[seed % 3]), vary=0.3), grime=0.35)); n = 14
    def w(u): return 0.075 * (math.sin(math.pi * min(1, u * 1.18) ** 0.7) if u < 0.84 else 0.22 + (u - 0.84) * 4.2)
    o = grid(lambda u, v: ((v - 0.5) * 2 * max(0.008, w(u)), 0.018 * math.cos((v - 0.5) * 5) * (1 - u) + 0.012 * math.sin(u * 9 + seed), -u * 0.42), n, 6, 0.008, m); return place([o], at, (0 if hang else 90, 0, rz), k)


def market(s):
    def one(name, objs): objs = flat(objs); s.still(name, objs); kit.drop(*objs)
    rack = [strut((x, sy * 0.42, 0), (x, -sy * 0.05, 2.15), 0.06, mat=greywood()) for x in (-1.9, 1.9) for sy in (-1, 1)]; bars_ = [((-0.24, 1.15), (0.24, 1.15), (-0.13, 1.72), (0.13, 1.72))[k] for k in range(4)]
    rack += [strut((-2.0, y, z), (2.0, y, z + 0.02), 0.04, mat=greywood()) for y, z in bars_] + [strut((-2.0, 0, 2.12), (2.0, 0, 2.1), 0.05, mat=greywood())]; rnd = random.Random(2)
    for y, z in bars_: rack += [fish((x + rnd.uniform(-0.03, 0.03), y - 0.03, z + 0.0), rnd.uniform(-25, 25), rnd.uniform(0.85, 1.2), True, rnd.randint(0, 9)) for x in np.arange(-1.75, 1.8, 0.21) if rnd.random() < 0.88]
    one("fish_racks", rack + [ph("wicker_basket_01", (0.9, -0.15, 0), 15), ph("plastic_crate_02", (-0.7, 0.0, 0), 8)] + [fish((0.9 + 0.1 * k, -0.15, 0.14 + 0.02 * k), 40 * k, 0.9, False, k) for k in range(4)])
    def stall(w, d, hf, hb, tarp_c, seed, goods, lamp_at, color=SODIUM, back=None):
        p, c = poles(w, d, hf, hb); a = [(x * 1.09, y * 1.14, z + 0.10) for x, y, z in c]; out = p + [tarp_over(a, tarp_c, seed, 0.16)] + counter(w - 0.35, 0.72, 0.88, (0, -d / 2 + 0.42, 0), seed) + goods + lamp_hanging((lamp_at[0], lamp_at[1], lamp_at[2] - 0.24), color, 0.12)
        if back: out += [tarp_over([(-w / 2, d / 2, hb), (w / 2, d / 2, hb), (w / 2, d / 2 + 0.02, 0.35), (-w / 2, d / 2 + 0.02, 0.35)], back, seed + 3, 0.0)]
        return out
    y = -0.60; jar = lambda x, y, z, c: [cyl(0.045, 0.12, (x, y, z), mat=shared(f"t_jar {c}", lambda: _dirty(paint("j", rgb(c), vary=0.2), dust=0.2)), seg=14), cyl(0.047, 0.02, (x, y, z + 0.12), mat=galva(), seg=14)]
    fishes = [ph("plastic_crate_02", (-1.05, y, 0.88), 3), ph("plastic_crate_02", (0.95, y - 0.02, 0.88), -4), ph("wicker_basket_01", (-0.1, y, 0.88), 8)] + flat([fish((-1.22 + 0.09 * k, y + 0.05 * (k % 3) - 0.1, 1.10 + 0.01 * k), 80 + 9 * (k % 4), 0.85, False, k) for k in range(5)] + [fish((-0.25 + 0.08 * k, y - 0.02, 1.02 + 0.012 * k), 20 * k, 0.8, False, k + 2) for k in range(5)] + [fish((-1.5 + 0.21 * k, -0.95, 1.98), 5 * k, 0.9, True, k) for k in range(6)])
    one("tarp_market_1", stall(3.4, 1.9, 2.1, 2.45, "#4b5d6b", 1, fishes, (0.4, -0.55, 2.2), SODIUM, "#5a5446"))
    parts = [ph("vintage_radio_transceiver", (-0.85, y + 0.05, 0.88), 12), ph("metal_toolbox", (0.3, y, 0.88), -10), ph("plastic_crate_01", (1.1, y + 0.02, 0.88), 6, 0.9), tyre((1.35, 0.6, 0.09)), ph("Drill_01", (-0.2, y - 0.1, 0.88), 40), ph("plastic_crate_01", (-1.2, 0.55, 0), 10), ph("metal_jerrycan", (0.4, 0.6, 0), 10)] + [coil((0.75, y - 0.16, 0.88), 0.11, 2, 0.012, rubber(), 3, 1)]
    one("tarp_market_2", stall(3.4, 1.9, 2.15, 2.4, "#6a5a42", 5, parts, (-0.5, -0.5, 2.2), WARM, "#4b5d6b"))
    cloths = flat([[box((0.42, 0.30, 0.07), (-1.15 + 0.5 * (k % 5), y + 0.02, 0.88 + 0.075 * (k // 5)), (0, 0, 6 * noise3(k * 1.7, 2)), bevel=0.03, mat=cloth(CLOTH[(k * 2 + k // 5) % 6]))] for k in range(12)]) + laundry((-1.68, -0.99, 2.0), (1.68, -0.99, 1.95), 5, 44, 0.05) + [ph("life_jacket", (-1.2, 0.55, 0.0), 20)]
    one("tarp_market_3", stall(3.4, 1.9, 2.1, 2.35, "#59493f", 9, cloths, (0.8, -0.55, 2.15), SODIUM, "#46534a"))
    foods = flat([jar(-1.3 + 0.13 * k, y + 0.12 - 0.12 * (k % 2), 0.88, ("#7a5a2c", "#5c6a34", "#7a3f2c", "#8a7c56")[k % 4]) for k in range(9)]) + [ph("pot_enamel_01", (0.25, y, 0.88), 0, height=0.24), *[cyl(0.045, 0.11, (0.86 + 0.10 * (k % 3), y + 0.09 * (k // 3), 0.88 + (0.11 if k == 5 else 0)), mat=galva() if k % 2 else shared("t_can", lambda: _dirty(paint("ca", rgb("#6f4a40")), rust=0.3)), seg=16) for k in range(6)], ph("barrel_stove", (1.25, 0.45, 0), 0, height=0.9), ph("propane_tank", (-1.2, 0.5, 0), 0, height=0.6), ph("wooden_crate_01", (0.2, 0.55, 0), 6, height=0.45)]
    one("tarp_market_4", stall(3.4, 1.9, 2.2, 2.5, "#5d6650", 13, foods, (0.0, -0.6, 2.3), WARM, "#6a4040"))
    # The three stations of Tether.
    cop = shared("t_still", lambda: _dirty(coat("#6f4c38", rust=0.10, streaks=0.5, scale=0.9, fade=0.2), grime=0.55, soot=0.35)); fire = glow(rgb("#ff7a2a"), 0.95); brick = shared("t_brick", lambda: _dirty(kit.texture("concrete_block_wall", scale=0.8, tint=(0.7, 0.62, 0.55)), soot=0.4))
    boil = [box((1.0, 0.95, 0.46), (-0.6, 0, 0), mat=brick), box((0.36, 0.05, 0.24), (-0.6, -0.475, 0.06), mat=black()), box((0.30, 0.03, 0.10), (-0.6, -0.485, 0.07), (0, 0, 0), bevel=0.03, mat=fire), lathe([(0, 0.44), (0.40, 0.44), (0.43, 0.52), (0.43, 0.95), (0.38, 1.10), (0.20, 1.24), (0.13, 1.36), (0.12, 1.55), (0.17, 1.62), (0.14, 1.74), (0, 1.78)], (-0.6, 0, 0), mat=cop, seg=36), pipe([(-0.6, 0, 1.72), (-0.35, 0, 1.92), (0.1, 0, 1.86), (0.5, 0, 1.52), (0.62, 0, 1.22)], 0.045, cop)] + [pipe([(-0.6 + 0.437 * math.cos(a), 0.437 * math.sin(a), 0.93) for a in np.linspace(0, 2 * math.pi, 25)], 0.013, cop)]
    boil += drum((0.72, 0.05, 0.22), "#4c6476") + [box((0.8, 0.8, 0.22), (0.72, 0.05, 0), mat=greywood()), pipe([(0.72 + 0.2 * math.cos(a), 0.05 + 0.2 * math.sin(a), 1.08 + 0.02 * a) for a in np.linspace(0, 12.5, 50)], 0.016, cop), pipe([(0.72, -0.24, 0.45), (0.72, -0.42, 0.44), (0.72, -0.46, 0.36)], 0.018, cop), ph("jug_01", (0.72, -0.56, 0), 0, height=0.30), ph("plastic_jerrycan", (0.18, -0.52, 0), 30), ph("plastic_jerrycan", (0.16, 0.45, 0), 100), cyl(0.05, 0.03, (-0.6, -0.40, 0.85), (100, 0, 0), mat=galva(), seg=16)] + flat([jar(x, y, 0.22, "#6b7f78") for x, y in ((0.93, -0.29), (1.05, -0.27), (1.06, -0.15))])
    one("still", boil)
    w = greywood(); warp = shared("t_warp", lambda: _dirty(paint("wa", rgb("#8d8470"), vary=0.25), grime=0.2)); web = shared("t_web", lambda: _dirty(paint("we", rgb("#6c4a42"), vary=0.2), dust=0.2)); lm = [strut((x, yy, 0), (x, yy, h), 0.09, mat=w) for x in (-0.85, 0.85) for yy, h in ((-0.62, 0.85), (0.62, 1.15))] + [strut((x, 0.0, 0), (x, 0.0, 1.75), 0.09, mat=w) for x in (-0.85, 0.85)] + [strut((x, -0.66, z), (x, 0.66, z), 0.07, mat=w) for x in (-0.85, 0.85) for z in (0.28, 0.80)] + [strut((-0.9, yy, z), (0.9, yy, z), 0.07, mat=w) for yy, z in ((0, 1.72), (-0.62, 0.3), (0.62, 0.3), (0, 1.45))]
    lm += [cyl(0.085, 1.9, (-0.95, -0.62, 0.84), (0, 90, 0), mat=web, seg=20), cyl(0.10, 1.9, (-0.95, 0.62, 1.12), (0, 90, 0), mat=warp, seg=20)] + [strut((-0.68 + 0.034 * k, -0.05, 0.92), (-0.68 + 0.034 * k, 0.60, 1.20), 0.007, mat=warp, bevel=0) for k in range(41)] + [grid(lambda u, v: (-0.7 + 1.4 * u, -0.62 + 0.55 * v, 0.925 - 0.008 * math.sin(math.pi * v)), 6, 8, 0.004, web), box((1.6, 0.05, 0.26), (0, -0.02, 0.86), mat=w)] + [box((1.5, 0.02, 0.03), (0, 0.10 + 0.05 * k, 1.18 + 0.03 * k), mat=w) for k in (0, 1)] + [strut((x, 0.1, 1.2), (x, 0.0, 1.72), 0.012, mat=hemp()) for x in (-0.6, 0.6)]
    lm += [box((0.30, 0.055, 0.04), (0.25, -0.35, 0.94), (0, 0, 8), bevel=0.015, mat=planks()), ph("wicker_basket_01", (-0.4, 0.25, 0), 12)] + [ball(0.085, (-0.55 + 0.13 * k, 0.22 + 0.05 * (k % 2), 0.20), mat=cloth(CLOTH[k])) for k in range(4)] + [pipe([(-0.85, 0, 1.72), (-0.86, -0.05, 2.0), (-0.4, -0.35, 2.08), (0.1, -0.5, 2.02)], 0.018, iron())] + lamp_hanging((0.1, -0.5, 2.03), WARM, 0.05)
    one("loom", lm)
    st = shared("t_stainless", lambda: _dirty(coat("#717b7f", rust=0.22, streaks=0.4, scale=0.8), grime=0.5)); icy = shared("t_icy", lambda: _dirty(paint("ii", rgb("#9fb6c0"), vary=0.2), frost=0.8)); cb = [box((2.4, 0.86, 0.05), (0, 0, 0.90), bevel=0.01, mat=st), box((1.05, 0.76, 0.80), (-0.62, 0.02, 0.06), bevel=0.02, mat=st), box((0.94, 0.02, 0.62), (-0.62, -0.375, 0.16), mat=icy), box((2.3, 0.76, 0.05), (0, 0, 0.20), mat=st)] + [strut((x, yy, 0), (x, yy, 0.9), 0.05, mat=st) for x in (-1.15, 1.15) for yy in (-0.38, 0.38)]
    cb += [cyl(0.19, 0.36, (0.35, 0.05, 0.25), mat=dark()), cyl(0.10, 0.5, (0.65, 0.08, 0.38), (0, 90, 0), mat=st), pipe([(0.35, 0.05, 0.6), (0.35, -0.2, 0.7), (0.8, -0.25, 0.62), (0.9, 0.05, 0.42)], 0.016, cop), pipe([(0.2, 0.1, 0.6), (0.0, 0.1, 0.72), (-0.12, 0.1, 0.6)], 0.03, icy), box((0.62, 0.52, 0.02), (-0.7, -0.02, 0.945), mat=icy), box((0.5, 0.36, 0.26), (-0.70, 0.02, 0.95), bevel=0.03, mat=icy), box((0.46, 0.32, 0.02), (-0.70, 0.02, 1.215), mat=dark())]
    cb += [box((0.24, 0.18, 0.34), (1.0, 0.26, 0.95), bevel=0.02, mat=dark()), box((0.14, 0.01, 0.06), (1.0, 0.165, 1.17), bevel=0.003, mat=glow(AMBER)), cyl(0.055, 0.02, (0.94, 0.165, 1.05), (90, 0, 0), mat=st, seg=16), ph("adjustable_wrench", (0.25, -0.2, 0.95), 30), ph("bench_vice_01", (0.55, -0.22, 0.95), 0, height=0.24), coil((0.22, 0.18, 0.95), 0.12, 2, 0.011, cop, 2, 4)] + [strut((x, 0.38, 0.95), (x, 0.38, 1.85), 0.04, mat=st) for x in (-0.4, 1.0)] + [box((1.6, 0.06, 0.05), (0.3, 0.36, 1.82), mat=st), box((1.1, 0.10, 0.06), (0.3, 0.30, 1.77), bevel=0.01, mat=dark()), box((1.0, 0.02, 0.035), (0.3, 0.245, 1.782), bevel=0.004, mat=glow(COLD))]
    one("cold_bench", cb)


def yard(s):
    """What the people of the hold keep beside them: two stools, a cart that waits for its buyer, plates off a ship."""
    def one(name, objs): objs = flat(objs); s.still(name, objs); kit.drop(*objs)
    def stool(x, y, turn, h=0.62):
        w = greywood(); top = [cyl(0.185, 0.045, (0, 0, h - 0.045), bevel=0.012, mat=planks(), seg=22)]
        legs = [strut((0.10 * a, 0.10 * b, h - 0.05), (0.185 * a, 0.185 * b, 0), 0.036, mat=w) for a in (-1, 1) for b in (-1, 1)]; k = 0.155
        return place(top + legs + [strut((-k, b * k, 0.22), (k, b * k, 0.22), 0.022, mat=w) for b in (-1, 1)] + [strut((b * k, -k, 0.28), (b * k, k, 0.28), 0.022, mat=w) for b in (-1, 1)], (x, y, 0), (0, 0, turn))
    white, soup = shared("t_enamel", lambda: _dirty(coat("#b3b3a8", rust=0.16, streaks=0.1, scale=2.0, seed=5), grime=0.2)), shared("t_soup", lambda: paint("sp", rgb("#8a5324"), vary=0.35))
    bowl = lathe([(0, 0), (0.062, 0), (0.066, 0.012), (0.115, 0.055), (0.142, 0.105), (0.150, 0.107), (0.136, 0.100), (0.128, 0.088)], (0.41, 0.0, 0.62), mat=white, seg=30); bits = [ball(0.016, (0.41 + 0.085 * math.cos(a) * k, 0.085 * math.sin(a) * k, 0.710), (1, 1, 0.5), shared(f"t_bit {i % 2}", lambda i=i: paint("bt", rgb(("#a8a050", "#a3512c")[i % 2])))) for i, (a, k) in enumerate(((0.4, 0.8), (1.9, 0.5), (3.0, 0.95), (4.2, 0.7), (5.3, 1.0), (0.9, 0.2)))]
    one("counter_stools", stool(-0.42, 0.04, 14) + stool(0.42, 0.0, -8) + [bowl, cyl(0.129, 0.004, (0.41, 0.0, 0.704), bevel=0, mat=soup, seg=28), *bits, strut((0.47, -0.03, 0.725), (0.62, -0.17, 0.775), 0.014, 0.006, galva())])
    # The cart: a bed of boards on two spoked wheels, loaded with what came off a pump house.
    steel, w = iron(), greywood()
    def wheel(x, y, r=0.43): return place([pipe([(r * math.cos(a), r * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 33)], 0.032, rubber(), smooth=False), pipe([((r - 0.045) * math.cos(a), (r - 0.045) * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 33)], 0.018, steel, smooth=False), cyl(0.06, 0.16, (0, 0, -0.08), mat=steel, seg=16)] + [strut((0, 0, 0), ((r - 0.05) * math.cos(a), (r - 0.05) * math.sin(a), 0), 0.018, mat=steel) for a in np.linspace(0, 2 * math.pi, 11)[:-1]], (x, y, r + 0.03), (90, 0, 0))
    bed = [box((1.9, 0.148, 0.04), (0.02 * noise3(i, 1), -0.375 + 0.15 * i, 0.56), mat=planks()) for i in range(6)] + [strut((-0.95, y, 0.52), (0.95, y, 0.52), 0.07, mat=w) for y in (-0.36, 0.36)] + [strut((0.05, -0.62, 0.46), (0.05, 0.62, 0.46), 0.05, mat=steel)] + [box((1.9, 0.03, 0.13), (0, -0.46, 0.60), mat=w)]
    bed += [strut((0.9, y, 0.55), (1.62, y * 0.85, 0.80), 0.05, mat=w) for y in (-0.36, 0.36)] + [cyl(0.02, 0.72, (1.60, 0.36, 0.79), (90, 0, 0), mat=steel, seg=10), strut((0.82, 0, 0.55), (0.88, 0, 0.0), 0.06, mat=w)]
    spool = place([cyl(0.33, 0.035, (0, 0, h), mat=planks(), seg=26) for h in (0.0, 0.42)] + [cyl(0.16, 0.40, (0, 0, 0.02), mat=w, seg=18), cyl(0.035, 0.02, (0, 0, 0.455), mat=black(), seg=12)] + [pipe([((0.275 + 0.012 * (i % 2)) * math.cos(a), (0.275 + 0.012 * (i % 2)) * math.sin(a), 0.065 + 0.044 * i) for a in np.linspace(0, 2 * math.pi, 27)], 0.024, shared("t_wire", lambda: paint("wi", rgb("#7d4a26"), vary=0.25)), smooth=False, seg=6) for i in range(8)], (-0.56, -0.06, 0.60), (0, 0, 20))
    pump = lambda x, y, turn, c: place([box((0.48, 0.22, 0.04), mat=steel), cyl(0.105, 0.26, (-0.21, 0, 0.17), (0, 90, 0), mat=coat(c, dict(grime=0.4), rust=0.4, streaks=0.3, scale=1.6, seed=len(c) + x), seg=22), cyl(0.145, 0.10, (0.07, 0, 0.17), (0, 90, 0), mat=steel, seg=24), cyl(0.045, 0.20, (0.12, 0, 0.24), mat=steel, seg=14), cyl(0.075, 0.03, (0.12, 0, 0.43), mat=steel, seg=16), cyl(0.05, 0.12, (0.15, 0, 0.17), (0, 90, 0), mat=steel, seg=14), box((0.10, 0.09, 0.07), (-0.10, 0, 0.27), bevel=0.01, mat=dark())], (x, y, 0.60), (0, 0, turn))
    leaf = place(door((-0.46, 0, 0), "#54695f", 0.92, 1.95, 0, lit=None, seed=9), (0.18, 0.31, 0.61), (-5, 0, 2))
    one("cart_yonas", bed + wheel(0.05, -0.60) + wheel(0.05, 0.60) + spool + pump(0.12, -0.17, -24, "#4a5f73") + pump(0.62, -0.10, 12, "#6d5a34") + leaf + [pipe([(-0.93, -0.40, 0.64), (-0.29, 0.21, 1.42), (0.65, 0.23, 1.46), (0.94, -0.40, 0.64)], 0.012, hemp(), smooth=False)])
    # Plating cut from a hull: a stack, and one plate against two drums with its edge still hot.
    skins = [coat(c, dict(grime=0.4, mud=0.2), rust=k, streaks=0.5, seed=60 + i, scale=0.5, low=l) for i, (c, k, l) in enumerate((("#3f505c", 0.5, None), ("#5a3a34", 0.55, None), ("#3f505c", 0.6, None), ("#6b6f6a", 0.45, None), ("#445561", 0.42, None)))]; rnd = random.Random(8)
    def ragged(wide, deep_, rough): return [(-wide / 2, -deep_ / 2), (wide / 2, -deep_ / 2)] + [(wide / 2 - wide * t, deep_ / 2 + rough * noise3(t * 4, rough * 50) + 0.25 * rough * noise3(t * 17, rough * 90)) for t in np.linspace(0, 1, 44)]
    pile = [box((0.10, 1.0, 0.09), (x, -0.02, 0), mat=w) for x in (0.05, 0.85)]
    for i in range(5): pile += place([kit.dent(prism(ragged(rnd.uniform(1.15, 1.5), rnd.uniform(0.80, 1.05), 0.09), 0.035, bevel=0.005, mat=skins[i]), 0.02, 1.3, i)], (0.46 + rnd.uniform(-0.08, 0.08), -0.02 + rnd.uniform(-0.06, 0.06), 0.09 + 0.062 * i), (rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-9, 9)))
    edge = ragged(1.25, 1.22, 0.10); hot = shared("t_hot", lambda: _hot()); m = coat("#3f505c", dict(grime=0.3, mud=0.2), rust=0.42, streaks=0.5, seed=71, scale=0.5, low=(0.0, rgb("#5a3a34")))
    lean = [prism(edge, 0.035, bevel=0.004, mat=m), pipe([(x, y, 0.018) for x, y in edge[2:]], 0.021, hot, smooth=False), pipe([(0.17 * math.cos(a) + 0.12, 0.17 * math.sin(a) + 0.12, 0.04) for a in np.linspace(0, 2 * math.pi, 25)], 0.028, steel, smooth=False), cyl(0.155, 0.006, (0.12, 0.12, 0.034), mat=black(), seg=26)]
    one("hull_plates", pile + place(lean, (-0.55, -0.12, 0.58), (68, 0, -5)) + drum((-0.80, 0.42, 0), "#4b5d4d") + drum((-0.22, 0.48, 0), "#5a4436") + [ph("propane_tank", (1.0, 0.55, 0), 30), pipe([(1.0, 0.45, 0.42), (0.85, 0.1, 0.44), (0.62, -0.25, 0.41), (0.30, -0.62, 0.03), (-0.1, -0.68, 0.02), (-0.28, -0.60, 0.04)], 0.014, rubber()), strut((-0.30, -0.60, 0.035), (-0.62, -0.52, 0.05), 0.024, mat=shared("t_brass", lambda: _dirty(paint("br", rgb("#7a6330")), grime=0.3)))] + [kit.debris(18, 0.5, [steel, dark()], (0.02, 0.06), at=(-0.5, -0.5, 0))])


def _hot():
    """Steel that has just been cut: patches from white-orange to dull red."""
    m = bpy.data.materials.new("hot")
    if not m.node_tree: m.use_nodes = True
    t, p = kit.Tree(m), kit.principled(m); k = t.ramp(t.noise(t.node("NewGeometry", 0), 3.2, 3.0, 0.6), 0.36, 0.64); c = t.mix(k, (*rgb("#7a1d0a"), 1), (*rgb("#ffb055"), 1)); t.put(p.inputs["Base Color"], c); t.put(p.inputs["Emission Color"], c); t.put(p.inputs["Emission Strength"], t.math("ADD", 0.25, t.mul(k, 0.75))); m["ao"] = 0; return m


def fresh(at, rz=0, k=1.0, seed=0):
    """A wet fish of about 45 cm, on its side."""
    skin = shared(f"t_wet {seed % 3}", lambda: paint("we", rgb(("#8fa3ad", "#6f8791", "#a58f86")[seed % 3]), vary=0.35, glow=0.05)); back = shared("t_wetback", lambda: paint("wb", rgb("#33454f"), vary=0.3)); L = 0.44
    wide = lambda u: 0.070 * math.sin(math.pi * min(1, u * 1.12) ** 0.75) if u < 0.86 else 0.018 + (u - 0.86) * 0.52
    body = lambda side, lift: grid(lambda u, v: (u * L - L / 2, side(u, v) * wide(u) + 0.02 * math.sin(u * 3 + seed), lift + 0.030 * max(0.0, 1 - (side(u, v)) ** 2) ** 0.5 * (1 if u < 0.84 else 0.3)), 18, 8, 0, None)
    o = body(lambda u, v: v * 2 - 1, 0.0); o.data.materials.append(skin); b = body(lambda u, v: 0.35 + 0.65 * v, 0.003); b.data.materials.append(back)
    return place([o, b, ball(0.007, (-L / 2 + 0.05, 0.012 + 0.02 * math.sin(seed), 0.030), mat=black())], at, (0, 0, rz), k)


def tray(at, w, d, rz=0, fill=None, color="#3c5a74"):
    """A low plastic tray, filled with ice when `fill` is None."""
    m = shared(f"t_tray {color}", lambda: _dirty(paint("tr", rgb(color), vary=0.15), grime=0.3)); ice = fill or shared("t_ice", lambda: _ice()); t = 0.018; h = 0.11
    top = grid(lambda u, v: ((u - 0.5) * (w - 0.03), (v - 0.5) * (d - 0.03), h - 0.03 + 0.03 * noise3(u * w * 26 + at[0] * 9, v * d * 26, at[1]) + 0.02 * math.sin(math.pi * u) * math.sin(math.pi * v)), int(w * 60), int(d * 60), 0, ice, angle=20)
    return place([box((w, t, h), (0, y, 0), mat=m) for y in (-d / 2, d / 2)] + [box((t, d, h), (x, 0, 0), mat=m) for x in (-w / 2, w / 2)] + [box((w, d, 0.01), bevel=0, mat=m), top], at, (9, 0, rz))


def _ice():
    m = paint("ice", rgb("#8ba3ae"), glow=0.10, vary=0.45); m["ao"] = 0.5; return m


def tube(at, length=1.1, color=COLD, rz=0, power=1.0):
    """A cold tube in its fitting, along x."""
    return place([box((length + 0.12, 0.10, 0.045), (0, 0, 0.03), mat=galva()), cyl(0.021, length, (-length / 2, 0, 0.005), (0, 90, 0), mat=glow(color, power), seg=14)] + [box((0.03, 0.05, 0.06), (x, 0, -0.02), mat=dark()) for x in (-length / 2 - 0.02, length / 2 + 0.02)], at, (0, 0, rz))


def reefer(seed, color, x0, x1, z0, z1, mark=None):
    """A ten-foot cold box with a hole cut in its long side, lined and lit from inside. The unit sits at +X."""
    L, W, H = 3.0, CW, CH; marks = [mark] if mark else []; dirt = dict(grime=0.42, mud=0.3)
    skin = coat(color, dirt, rust=0.30, streaks=0.6, fade=0.3, seed=seed, marks=marks, scale=0.9); frame = coat("#7f8583", dirt, rust=0.42, streaks=0.4, seed=seed + 1.7); lining = shared(f"t_lining {seed}", lambda: _dirty(paint("li", rgb("#98a3a3"), vary=0.12, glow=0.06), grime=0.45, streaks=0.35)); foam = shared("t_foam", lambda: _dirty(paint("fo", rgb("#b59a5c"), vary=0.4), grime=0.3)); y = -W / 2
    out = [box((L - 0.1, W - 0.1, 0.12), (0, 0, 0.02), mat=dark()), box((L - 0.2, W - 0.2, 0.03), (0, 0, 0.14), mat=shared("t_grating", lambda: _dirty(coat("#6d7678", rust=0.2), grime=0.5))), box((L - 0.2, 0.05, H - 0.3), (0, W / 2 - 0.08, 0.16), mat=lining), box((0.05, W - 0.2, H - 0.3), (-L / 2 + 0.08, 0, 0.16), mat=lining), box((0.05, W - 0.2, H - 0.3), (L / 2 - 0.14, 0, 0.16), mat=lining), box((L - 0.2, W - 0.2, 0.04), (0, 0, H - 0.17), mat=lining)]
    out += [box((0.012, 0.012, H - 0.34), (x, W / 2 - 0.112, 0.16), bevel=0, mat=dark()) for x in np.arange(-1.2, 1.3, 0.4)]
    for a, b, c, d in ((-L / 2 + 0.1, L / 2 - 0.1, 0.16, z0), (-L / 2 + 0.1, L / 2 - 0.1, z1, H - 0.12), (-L / 2 + 0.1, x0, z0, z1), (x1, L / 2 - 0.1, z0, z1)):
        if b - a > 0.02 and d - c > 0.02: out += [box((b - a, 0.02, d - c), ((a + b) / 2, y + 0.03, c), bevel=0.003, mat=skin), box((b - a, 0.06, d - c), ((a + b) / 2, y + 0.075, c), bevel=0, mat=foam)]
    out += [box((0.03, 0.026, H - 0.5), (x, y + 0.016, 0.22), bevel=0.006, mat=skin) for x in (-1.36, 1.36)]
    bars_ = [box((L, 0.07, k), (0, s * (W / 2 - 0.035), z), mat=frame) for s in (-1, 1) for z, k in ((0.02, 0.15), (H - 0.12, 0.11))] + [box((0.09, W, k), (s * (L / 2 - 0.045), 0, z), mat=frame) for s in (-1, 1) for z, k in ((0.02, 0.14), (H - 0.13, 0.12))] + [box((0.14, 0.15, H - 0.1), (a * (L / 2 - 0.07), b * (W / 2 - 0.075), 0.05), bevel=0.02, mat=frame) for a in (-1, 1) for b in (-1, 1)]
    out += [welded(bars_)] + flat([casting((a * (L / 2 - 0.088), b * (W / 2 - 0.08), z), frame) for a in (-1, 1) for b in (-1, 1) for z in (0, H - 0.118)]) + cold_unit(L / 2, frame, seed)
    sag = lambda x, q: 0.04 * math.exp(-((x - 0.4) ** 2 + (q + 0.2) ** 2) / 0.4); out.append(grid(lambda u, v: ((u - 0.5) * (L - 0.12), (v - 0.5) * (W - 0.12), H - 0.025 - sag((u - 0.5) * L, (v - 0.5) * W) - 0.008 * (1 + math.cos(u * 60))), 90, 20, 0, coat(color, dict(grime=0.35), rust=0.42, fade=0.3, seed=seed + 4, roof=True)))
    rim = iron(); return out + [box((x1 - x0 + 0.08, 0.05, 0.04), ((x0 + x1) / 2, y + 0.01, z), mat=rim) for z in (z0 - 0.03, z1)] + [box((0.04, 0.05, z1 - z0), (x, y + 0.01, z0), mat=rim) for x in (x0 - 0.02, x1 + 0.02)]


def boat(L, B, D, at, turn, old, new, seed=0):
    """An open boat of lapped planks, keel down, some of them missing and some of them new."""
    rnd = random.Random(seed); end = lambda u: abs(2 * u - 1); half = lambda u: max(0.012, B / 2 * (1 - end(u) ** 2.7) ** 0.75); rise = lambda u: 0.42 * end(u) ** 3.2; floor = lambda u: 0.30 * end(u) ** 6; n = 7; out = []; rib = greywood()
    def skin(u, g, off=0.0):
        """g runs from the keel (0) to the gunwale (1)."""
        return (u - 0.5) * L, half(u) * min(1.0, g * 1.28) ** 0.62 + off, floor(u) + (D + rise(u) - floor(u)) * g ** 1.9
    for side in (-1, 1):
        for k in range(n):
            runs = [(0.0, 1.0, old)]
            if side < 0: runs = {3: [(0, 0.22, old), (0.22, 0.80, new), (0.80, 1, old)], 4: [(0, 0.34, old), (0.34, 0.70, new), (0.70, 1, old)], 5: [(0, 0.30, old), (0.62, 1, old)], 6: [(0, 0.44, old), (0.74, 1, old)]}.get(k, runs)
            for a, b, m in runs: out.append(grid(lambda u, v, a=a, b=b, k=k: (lambda p: (p[0], side * (p[1] + 0.026 * (1 - v)), p[2]))(skin(a + (b - a) * u, (k + v * 1.10) / n if k + v * 1.10 < n else 1.0)), int(44 * (b - a)) + 2, 3, 0.022, m, angle=30))
        out += [pipe([(lambda p: (p[0], side * (p[1] + 0.02), p[2] + 0.01))(skin(u, 1.0)) for u in np.linspace(0.01, 0.99, 30)], 0.034, rib)]
        for u in np.linspace(0.08, 0.92, 13): out.append(pipe([(lambda p: (p[0], side * max(0.0, p[1] - 0.045), p[2] + 0.02))(skin(u, g)) for g in np.linspace(0.02, 0.98, 9)], 0.022, rib, seg=6))
    out += [pipe([((u - 0.5) * L, 0, floor(u) - 0.04) for u in np.linspace(0.02, 0.98, 24)], 0.05, rib)] + [strut(((u - 0.5) * L, 0, floor(u) - 0.05), ((u - 0.5) * L * 1.02, 0, D + rise(u) + 0.10), 0.07, 0.09, rib) for u in (0.003, 0.997)]
    out += [box((0.24, 2 * half(u) - 0.10, 0.035), ((u - 0.5) * L, 0, D * 0.66), mat=planks()) for u in (0.30, 0.52, 0.74)] + [box((L * 0.62, 0.15, 0.02), (0, y, 0.10), mat=planks()) for y in (-0.17, 0.0, 0.17)]
    return place(out, at, (0, 0, turn))


def trade(s):
    """What the market and the slip sell and mend: two cold boxes as shops, a boat on trestles, a winch, a stall of eels."""
    def one(name, objs): objs = flat(objs); s.still(name, objs); kit.drop(*objs)
    rnd = random.Random(31); y = -CW / 2; w = greywood(); wet = shared("t_board", lambda: _dirty(kit.texture("weathered_planks", scale=0.5, tint=(0.72, 0.76, 0.78)), grime=0.4)); frost = shared("t_frost", lambda: _ice())
    front = lambda z, wide: [box((wide, 0.50, 0.05), (0, y - 0.20, z), mat=wet)] + [strut((x, y - 0.02, z - 0.34), (x, y - 0.40, z - 0.01), 0.035, mat=iron()) for x in (-wide * 0.4, wide * 0.4)]
    # Fish on ice under two cold tubes.
    a = reefer(41, "#a4aaa6", -1.18, 1.18, 0.95, 2.28, (shape("band", 5.6, 0.34, lambda x, y: abs(y) < 0.15), "xz", 0, 0.62, rgb("#3f6478"))) + front(0.90, 2.5)
    for i, x in enumerate((-0.92, -0.31, 0.31, 0.92)):
        a += tray((x, y - 0.20, 0.96), 0.56, 0.44, 0, color=("#3c5a74", "#8a8f8d", "#3c5a74", "#6e5a3a")[i])
        if i == 2: a += [pipe([(x - 0.18 + 0.09 * k + 0.05 * math.sin(t * 7 + k), y - 0.36 + 0.34 * t, 1.055 + 0.055 * t) for t in np.linspace(0, 1, 12)], 0.020, shared("t_eel", lambda: paint("ee", rgb("#2f3a34"), vary=0.4))) for k in range(5)]
        else: a += flat([fresh((x - 0.02 + 0.03 * (k % 2), y - 0.34 + 0.095 * k, 1.055 + 0.018 * k), 6 * (k % 3) - 6 + (180 if i == 3 else 0), 0.98, i + k) for k in range(4)])
    a += tube((-0.55, y + 0.17, 2.14), 0.95) + tube((0.55, y + 0.17, 2.14), 0.95) + place(tube((0, 0, 0), 1.1), (-1.36, -0.45, 1.80), (0, -90, 90))
    hung = [strut((-1.05, -0.02, 1.36), (1.05, -0.02, 1.36), 0.03, mat=galva())] + flat([place(fresh((0, 0, 0), 0, 1.35, k), (-0.92 + 0.27 * k, -0.06, 1.02), (0, 90, 90)) + [pipe([(-0.92 + 0.27 * k, -0.06, 1.28), (-0.92 + 0.27 * k, -0.02, 1.38)], 0.008, galva())] for k in range(8)])
    a += place(hung + [ph("plastic_crate_02", (-0.72, -0.18, 0), 4), ph("plastic_crate_02", (-0.70, -0.18, 0.28), -6), ph("plastic_crate_01", (-0.05, -0.20, 0), 10)] + tray((0.55, -0.25, 0.02), 0.62, 0.5, color="#6e5a3a") + flat([fresh((0.55, -0.40 + 0.1 * k, 0.12 + 0.015 * k), 9 * k, 1.1, k) for k in range(4)]), (-1.33, 0.0, 0.17), (0, 0, 90))
    a += [prism([(-1.2, 0.0), (1.2, 0.0)] + [(1.2 - 2.4 * t, -0.03 - 0.16 * max(0.0, noise3(t * 11, 3) + 0.25) - 0.07 * abs(noise3(t * 60, 5))) for t in np.linspace(0, 1, 90)], 0.02, bevel=0, mat=frost)] ; a[-1:] = place([a[-1]], (0, y - 0.005, 0.89), (90, 0, 0))
    scale_ = [pipe([(0.86, y - 0.12, 2.27), (0.86, y - 0.12, 2.05)], 0.008, galva()), cyl(0.12, 0.05, (0.86, y - 0.10, 1.93), (90, 0, 0), mat=galva(), seg=24), cyl(0.10, 0.012, (0.86, y - 0.152, 1.93), (90, 0, 0), mat=shared("t_dial", lambda: paint("di", rgb("#cfd3c8"), glow=0.15)), seg=24), strut((0.86, y - 0.168, 1.93), (0.90, y - 0.168, 2.00), 0.008, mat=black())] + [pipe([(0.86, y - 0.12, 1.81), (0.86 + 0.13 * k, y - 0.12, 1.56)], 0.005, galva()) for k in (-1, 1)] + [lathe([(0, 0), (0.10, 0.01), (0.15, 0.05), (0.145, 0.05), (0, 0.015)], (0.86, y - 0.12, 1.52), mat=galva(), seg=24)]
    a += scale_ + [ph("wooden_crate_02", (-0.8, 0.45, CH - 0.03), 8), tyre((0.3, 0.55, CH + 0.05)), ph("wicker_basket_01", (-1.75, y - 0.15, 0), 20), ph("plastic_crate_02", (1.78, y - 0.35, 0), 78), ph("plastic_crate_02", (1.80, y - 0.33, 0.28), 84)]
    one("reefer_shop_1", a)
    # Salvage, sorted on racks. The sign is a green wire bent like a resistor.
    b = reefer(52, "#5f6f6a", -1.18, 1.18, 0.86, 2.28) + front(0.82, 2.4); yb = -0.22; steel = iron(); cop = shared("t_copper", lambda: coat("#8a4f30", rust=0.2, streaks=0.1)); dial = shared("t_dial", lambda: paint("di", rgb("#cfd3c8"), glow=0.15))
    rack = [box((2.1, 0.42, 0.03), (0, yb, z), mat=planks()) for z in (0.10, 0.62, 1.10, 1.58)] + [strut((x, yb - 0.2, 0.0), (x, yb - 0.2, 2.0), 0.04, mat=steel) for x in (-1.04, 0, 1.04)]
    pump = lambda x, q, z, turn, c, k=1.0: place([box((0.48, 0.22, 0.04), mat=steel), cyl(0.105, 0.26, (-0.21, 0, 0.17), (0, 90, 0), mat=shared(f"t_pump {c}", lambda: coat(c, dict(grime=0.4), rust=0.4, streaks=0.3, scale=1.6, seed=5)), seg=22), cyl(0.145, 0.10, (0.07, 0, 0.17), (0, 90, 0), mat=steel, seg=24), cyl(0.045, 0.20, (0.12, 0, 0.24), mat=steel, seg=14), cyl(0.075, 0.03, (0.12, 0, 0.43), mat=steel, seg=16)], (x, q, z), (0, 0, turn), k)
    gauge = lambda x, q, z, r=0.09: [cyl(r, 0.05, (x, q, z + r), (90, 0, 0), mat=steel, seg=20), cyl(r * 0.84, 0.01, (x, q - 0.047, z + r), (90, 0, 0), mat=dial, seg=20), strut((x, q - 0.062, z + r), (x + r * 0.5, q - 0.062, z + r * 1.4), 0.008, mat=black())]
    reel = lambda x, q, z, m: [cyl(0.12, 0.02, (x, q, z), mat=dark(), seg=20), cyl(0.10, 0.12, (x, q, z + 0.02), mat=m, seg=20), cyl(0.12, 0.02, (x, q, z + 0.14), mat=dark(), seg=20)]
    rack += pump(-0.75, yb, 1.13, 20, "#4a5f73", 0.85) + pump(-0.15, yb, 1.13, -15, "#6d5a34", 0.85) + flat([gauge(0.30 + 0.24 * k, yb - 0.1, 1.13, 0.085 + 0.015 * (k % 2)) for k in range(4)]) + flat([reel(-1.0 + 0.27 * k, yb, 1.61, cop if k % 2 else rubber()) for k in range(4)]) + [ph("vintage_radio_transceiver", (0.35, yb, 1.61), 0), ph("metal_toolbox", (0.85, yb, 1.61), 5), ph("plastic_crate_01", (-0.7, yb, 0.65), 0, 0.85), ph("metal_jerrycan", (0.1, yb, 0.65), 10), ph("plastic_crate_01", (0.75, yb, 0.65), 4, 0.85)] + pump(-0.7, yb, 0.13, 10, "#6d5a34") + [tyre((0.1, yb, 0.22))]; b += place(rack, (-1.33, 0.0, 0.17), (0, 0, 90)) + [ph("plastic_crate_01", (0.1, 0.35, 0.17), 20), coil((0.15, -0.35, 0.17), 0.26, 4, 0.02, rubber(), 3, 9)]
    b += [ph("vintage_radio_transceiver", (-0.78, y - 0.18, 0.87), -8), ph("Drill_01", (-0.28, y - 0.28, 0.87), 40)] + pump(0.20, y - 0.18, 0.87, -20, "#4a5f73", 0.9) + gauge(0.62, y - 0.22, 0.87, 0.10) + [coil((0.95, y - 0.20, 0.87), 0.15, 3, 0.014, cop, 3, 4)] + lamp_hanging((-0.35, y + 0.22, 2.36), WARM, 0.20)
    zig = [(-0.62, 0), (-0.40, 0)] + [(-0.40 + 0.08 * k + 0.04, 0.10 * (1 if k % 2 == 0 else -1)) for k in range(10)] + [(0.40, 0), (0.62, 0)]
    b += [box((1.5, 0.05, 0.34), (0, y - 0.02, CH + 0.06), bevel=0.01, mat=dark())] + [pipe([(px, y - 0.075, CH + 0.23 + pz) for px, pz in zig], 0.016, glow(rgb("#7dffb0")), smooth=False), pipe([(0.62, y - 0.06, CH + 0.23), (0.76, y - 0.04, CH + 0.12), (0.80, y - 0.02, 2.3)], 0.010, rubber())] + [strut((x, y + 0.02, CH - 0.02), (x, y + 0.02, CH + 0.40), 0.035, mat=steel) for x in (-0.6, 0.6)]
    b += [strut((-1.0, 0.6, CH - 0.03), (-1.0, 0.6, CH + 1.25), 0.03, mat=galva())] + [strut((-1.35, 0.6, CH + h), (-0.65, 0.6, CH + h), 0.014, mat=galva()) for h in (0.75, 0.95, 1.15)] + pump(0.5, 0.4, CH - 0.03, 35, "#6d5a34", 1.2) + [coil((-0.35, 0.55, CH - 0.02), 0.28, 4, 0.022, rubber(), 3, 6), tyre((-1.78, y - 0.05, 0.09)), tyre((-1.74, y - 0.02, 0.27), (5, 4, 40)), ph("metal_jerrycan", (1.72, y - 0.32, 0), 24)] + drum((1.80, y + 0.35, 0), "#5a4436")
    one("reefer_shop_2", b)
    old = shared("t_boatold", lambda: coat("#4d6672", dict(grime=0.35, moss=0.15), rust=0.0, streaks=0.0, fade=0.45, flakes="weathered_planks", seed=6, scale=0.7)); new = shared("t_boatnew", lambda: _dirty(kit.texture("weathered_planks", scale=0.6, tint=(1.55, 1.30, 0.98)), grime=0.12)); lift = 0.72
    c = boat(4.9, 1.75, 0.74, (0, 0.12, lift), 0, old, new, 3)
    for x in (-1.35, 1.35): c += [strut((x, -0.72, lift - 0.10), (x, 0.96, lift - 0.10), 0.09, mat=w)] + [strut((x + a * 0.20, 0.12 + q * 0.72, 0), (x, 0.12 + q * 0.62, lift - 0.06), 0.06, mat=w) for a in (-1, 1) for q in (-1, 1)] + [strut((x + a * 0.12, 0.12 - 0.68, 0.28), (x + a * 0.12, 0.12 + 0.68, 0.28), 0.035, mat=w) for a in (-1, 1)]
    c += [box((2.5, 0.14, 0.03), (-0.2 + 0.04 * k, -1.02 - 0.015 * k, 0.03 * k), (0, 0, 2 * k - 2), mat=new) for k in range(3)]
    tar = shared("t_tarpot", lambda: paint("tp", rgb("#0f0e0d"), vary=0.1)); c += [lathe([(0, 0), (0.15, 0), (0.17, 0.05), (0.17, 0.26), (0.18, 0.27), (0.16, 0.27), (0.155, 0.22)], (0.35, -0.55, 0.16), mat=iron(), seg=26), cyl(0.155, 0.01, (0.35, -0.55, 0.37), mat=tar, seg=24), strut((0.42, -0.60, 0.36), (0.62, -0.78, 0.66), 0.025, mat=w), cyl(0.10, 0.12, (0.35, -0.55, 0.0), mat=dark(), seg=18), cyl(0.08, 0.02, (0.35, -0.55, 0.13), mat=glow(rgb("#ff7a2a"), 0.9), seg=18), ph("metal_toolbox", (-0.55, -0.62, 0), 24), ph("propane_tank", (1.0, -0.75, 0), 0, height=0.5)]
    c += [kit.debris(60, 0.9, [new], (0.015, 0.05), at=(0.0, -0.75, 0))] + flat([[strut((x, -0.92 + 0.12, lift + z), (x, -0.70 + 0.12, lift + z), 0.022, mat=steel), strut((x, -0.92 + 0.12, lift + z - 0.12), (x, -0.92 + 0.12, lift + z + 0.02), 0.028, mat=steel)] for x, z in ((-1.1, 0.42), (-0.2, 0.42), (0.9, 0.42))])
    one("boat_trestles", c)
    yel = coat("#7f6128", dict(grime=0.5, mud=0.25), rust=0.64, streaks=0.5, scale=1.1, seed=81); plate_ = shared("t_plate81", lambda: coat("#4c4a46", dict(grime=0.3, mud=0.3), rust=0.7, streaks=0.1, scale=0.8, seed=82)); rope = shared("t_wound", lambda: coat("#4a4844", rust=0.55, streaks=0.1, scale=1.4, seed=21))
    d = [box((2.0, 1.6, 0.05), mat=plate_)] + [cyl(0.03, 0.03, (x, q, 0.05), mat=iron(), seg=8) for x in (-0.92, 0.0, 0.92) for q in (-0.72, 0.72)] + [box((1.8, 0.10, 0.14), (0, q, 0.05), mat=yel) for q in (-0.42, 0.42)]
    d += place([cyl(0.26, 0.80, mat=rope, seg=28)] + [pipe([((0.275 + 0.03 * (i % 9 < 5)) * math.cos(t), (0.275 + 0.03 * (i % 9 < 5)) * math.sin(t), 0.03 + 0.046 * i) for t in np.linspace(0, 2 * math.pi, 25)], 0.024, rope, seg=5) for i in range(17)] + [cyl(0.50, 0.035, (0, 0, h), mat=yel, seg=36) for h in (-0.035, 0.80)] + [cyl(0.11, 0.08, (0, 0, h), mat=iron(), seg=18) for h in (-0.12, 0.84)], (-0.25, 0.40, 0.68), (90, 0, 0))
    d += [prism([(-0.34, 0), (0.34, 0), (0.12, 0.68), (-0.12, 0.68)], 0.06, bevel=0.01, mat=yel)]; d[-1:] = place([d[-1]], (-0.25, -0.50, 0.14), (90, 0, 0)); d += place([prism([(-0.34, 0), (0.34, 0), (0.12, 0.68), (-0.12, 0.68)], 0.06, bevel=0.01, mat=yel)], (-0.25, 0.58, 0.14), (90, 0, 0))
    d += [box((0.42, 0.46, 0.60), (0.50, 0.32, 0.12), bevel=0.05, mat=yel), cyl(0.17, 0.62, (0.52, 0.10, 0.42), (90, 0, 0), mat=coat("#4d5f5c", dict(grime=0.4), rust=0.35, scale=1.5, seed=84), seg=26)] + [cyl(0.19, 0.018, (0.52, -0.02 - 0.07 * k, 0.42), (90, 0, 0), mat=iron(), seg=26) for k in range(7)] + [box((0.22, 0.18, 0.12), (0.52, -0.22, 0.58), bevel=0.02, mat=dark()), cyl(0.20, 0.05, (0.52, -0.54, 0.42), (90, 0, 0), mat=iron(), seg=26)]
    d += [strut((0.84, -0.55, 0.05), (0.84, -0.55, 1.05), 0.06, mat=iron()), box((0.22, 0.16, 0.30), (0.84, -0.57, 0.95), bevel=0.02, mat=yel), strut((0.84, -0.66, 1.12), (0.90, -0.78, 1.28), 0.022, mat=iron()), ball(0.032, (0.90, -0.78, 1.29), mat=shared("t_knob", lambda: paint("kn", rgb("#8a2f22")))), cyl(0.018, 0.02, (0.78, -0.65, 1.18), (90, 0, 0), mat=glow(rgb("#ff5a3a"), 0.8), seg=10)]
    d += [pipe([(-0.42, 0.02, 0.40), (-0.46, -0.45, 0.16), (-0.55, -0.78, 0.09), (-0.30, -1.02, 0.03), (0.15, -1.0, 0.03), (0.22, -0.86, 0.03)], 0.024, rope), pipe([(0.84, -0.52, 0.12), (0.70, -0.30, 0.08), (0.56, -0.24, 0.35)], 0.016, rubber())]
    one("winch_quay", d)
    p, q = poles(3.4, 1.9, 2.15, 2.45); blue = "#7d9aa8"; e = p + [tarp_over([(px * 1.09, py * 1.14, z + 0.10) for px, py, z in q], blue, 21, 0.16)] + counter(3.05, 0.78, 0.86, (0, -0.95 + 0.42, 0), 5) + tube((-0.1, -0.62, 2.02), 1.25) + [pipe([(x, -0.62, 2.09), (x, -0.62, 2.22)], 0.006, rubber()) for x in (-0.55, 0.35)]
    e += [tarp_over([(-1.7, 0.95, 2.4), (1.7, 0.95, 2.4), (1.7, 0.98, 0.30), (-1.7, 0.98, 0.30)], "#55707a", 24, 0.0)]; eel = shared("t_eel", lambda: paint("ee", rgb("#2f3a34"), vary=0.4)); crab = [shared(f"t_crab {k}", lambda k=k: _dirty(paint("cr", rgb(("#7d4630", "#6a4a3c")[k]), vary=0.35), grime=0.25)) for k in (0, 1)]; water = shared("t_brine", lambda: paint("bn", rgb("#20333a"), vary=0.25, glow=0.02))
    for i, x in enumerate((-1.14, -0.38, 0.38, 1.14)):
        e += tray((x, -0.56, 0.88), 0.68, 0.58, 0, fill=water if i % 2 == 0 else None, color=("#8a8f8d", "#3c5a74", "#6e5a3a", "#3c5a74")[i])
        if i % 2 == 0: e += [pipe([(x + 0.25 * math.cos(t * 5 + k) * (0.35 + 0.65 * t), -0.56 + 0.19 * math.sin(t * 6.4 + k * 1.7) * (0.5 + 0.5 * t), 0.985 + 0.012 * k) for t in np.linspace(0, 1, 20)], 0.021, eel) for k in range(4)]
        else:
            for k in range(5):
                cx, cy, turn = x + rnd.uniform(-0.2, 0.2), -0.56 + 0.10 * (k - 2), rnd.uniform(0, 360); m = crab[k % 2]
                e += place([ball(0.075, (0, 0, 0.03), (1.25, 0.9, 0.45), m)] + [strut((sx * 0.06, 0.02 * (j - 1.5), 0.035), (sx * 0.16, 0.05 * (j - 1.5), 0.0), 0.014, mat=m) for sx in (-1, 1) for j in range(4)] + [ball(0.032, (sx * 0.075, 0.10, 0.03), (0.8, 1.4, 0.6), m) for sx in (-1, 1)], (cx, cy, 1.01 + 0.004 * k), (0, 0, turn))
    e += [ph("plastic_crate_02", (-1.1, 0.45, 0), 8), ph("plastic_crate_02", (-1.08, 0.46, 0.28), -4), ph("wicker_basket_01", (0.9, 0.45, 0), 0)] + drum((0.1, 0.5, 0), "#3c566e")
    one("tarp_market_5", e)


SHEETS = {"containers": containers, "open": opened, "stacks": stacks, "hull_bow": hull_bow, "hull_stern": hull_stern, "houses": houses, "crane": cranes, "dock": dock, "market": market, "yard": yard, "trade": trade}


def main(prefix, sheets):
    """Draws the sheets named after `--`, or all of them. `--draft` uses few samples and another folder, `only=a,b` picks props."""
    a = kit.args(); draft = "--draft" in a; only = next((x[5:].split(",") for x in a if x.startswith("only=")), None); names = [x for x in a if x in sheets] or list(sheets); lost = []
    for n in names:
        kit.reset(samples=10 if draft else 40); many = n == "pump" or n.startswith("heliostat"); smooth_ = prefix == "white" and not many; s = kit.Sheet((".build/look/draft/" if draft else "art/props/") + f"{prefix}_{n}", 76 if many else 84, 76 if many else 95 if smooth_ else 85)
        if only:
            still, anim = s.still, s.anim
            s.still = lambda name, *r, **k: still(name, *r, **k) if name in only else None
            s.anim = lambda name, *r, **k: anim(name, *r, **k) if name in only else None
        try: sheets[n](s); s.save()
        except Exception: traceback.print_exc(); lost.append(n)
    if lost: sys.exit(f"Error: not drawn: {' '.join(lost)}")


if __name__ == "__main__": main("tether", SHEETS)

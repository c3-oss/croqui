"""The pack `halfway`: `tools/heavy blender -b --factory-startup -P forge/halfway.py -- [sheet or prop ...]`.

Named props alone go to `.build/look/halfway_try`. `forge/roadside.py` shares the helpers of this file."""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
import itertools, json, math, random, traceback
import bmesh, bpy, kit
import numpy as np
from mathutils import Euler, Matrix, Vector

R = random.Random(41)
HERE = kit.SOURCES / "roads"
SCANS = {  # name: file of the Objaverse set. Authors in design/credits/roads.md
    "anvil": "000-010/d7b924bcd2644c86a1dd202dcbac6f9a", "battery": "000-068/4cab1d1dfcb54ab79230a0a8d44a087e",
    "booth": "000-081/94fca8c5ac9f4974bd4a02e8f571f493", "burnt": "000-083/701066df6b914fd08318524c7ccd96a7", "bus": "000-060/9237e918de35460baf2568e3e3467b5f",
    "cart2": "000-091/5770a906c5004041b65604126e71b620", "gen_big": "000-061/5bddb9b303ad4c448421aea21a1f6311", "horns": "000-055/ee600f20ed7e48f79deceee2a079941b",
    "ibc": "000-055/a221c6525dc24dd89cf86a2967d65148", "jacket": "000-041/7a83e42df056449cae4465039a73a691",
    "lockers": "000-070/e3fde8fe782c41f0b141c9f1b8e13aa5", "mini": "000-053/d5d938791b30473498507ade5ad92066", "multicab": "000-094/7106c7f72ac5460ab15b25534c27a7dd",
    "multicrate": "000-076/f0596d78d9d24107a4401fd6ef1843c4", "pallet": "000-018/f2f21a299e114d43a08cfd596383efbe", "pole": "000-003/8347036f1340469f861b8a5e5f9a4eb1",
    "potato": "000-077/aac1d31bc7da4cc891ce4cdd4ddeab3e", "sack": "000-010/74f60f70effb486faf645519b3dae1a9",
    "sack2": "000-080/b659e7562d2646408bfe768b193b6171", "scale": "000-062/c488d4905bf6455b9788a3b0ff68934b", "scale2": "000-080/fc7516eb93ec4c99a3c155c765d58aef",
    "sedan": "000-047/6f77e57d10134cbba2c8ba06eefd1ed1", "sleep": "000-003/b1b452fe764a4cc9af3030f69939f506", "sleep2": "000-034/7a03e4c9edaa4f038b6a18fcc1ceb8c1",
    "sofa": "000-012/90be7242f24749c3a8e0b0a69c616fc1", "suitcases": "000-080/998cccab49ed496586994d9f4774daa0", "suv2": "000-058/80fa8ee8cb34490390bccd54659d90b3",
    "tires": "000-087/28c74702b3dd43f6af55f940d56ff145", "truck": "000-048/3c15fa1056164a539dbc3332933d52c3", "wreck": "000-005/fc20c75ce15548d79b174142ec388f8e",
    "wreck2": "000-070/bbee8a44206f4fae8f672f3f93297bd5"}

# ---------------------------------------------------------------- materials

MATS = {}
def _made(name, make):
    if name not in MATS: MATS[name] = make()
    return MATS[name]

def tex(name, id, scale=0.5, tint=None, bump=1.0, res="1k", **dirt):
    def make():
        m = kit.texture(id, res, scale, tint, bump); m.name = name
        if dirt: kit.weather(m, **dirt)
        return m
    return _made(name, make)

def flat(color, metal=0.0, name=None, glow=0.0, vary=0.12, **dirt):
    name = name or f"{color}{sorted(dirt.items())}{glow}"
    def make():
        fade = dirt.pop("fade", 1.0)
        m = kit.paint(name[:60], kit.rgb(color), metal, glow, 1.0, vary)
        if (dirt or fade != 1) and not glow: kit.weather(m, fade=fade, **dirt)
        return m
    return _made(name, make)

def conc(): return tex("conc", "concrete_wall_006", 0.4, (0.84, 0.92, 1.0), fade=0.45, streaks=0.3, grime=0.5, moss=0.12)
def conc2(): return tex("conc2", "concrete_wall_008", 0.4, (0.74, 0.81, 0.90), fade=0.4, streaks=0.25, grime=0.5, moss=0.1)
def broken(): return tex("broken", "gravel_concrete_03", 0.9, (0.78, 0.8, 0.82), 1.6, fade=0.5, grime=0.35)
def asphalt(): return tex("asphalt", "asphalt_02", 0.35, (0.86, 0.9, 1.0), fade=0.6, grime=0.45, moss=0.06)
def tin(): return tex("tin", "rusty_metal_02", 0.5, (0.66, 0.72, 0.76), fade=0.55, streaks=0.5, grime=0.45)
def rust(): return tex("rustm", "rusty_metal_04", 0.6, (0.82, 0.84, 0.86), fade=0.8, grime=0.4)
def wood(): return tex("wood", "weathered_planks", 0.7, (0.85, 0.84, 0.82), grime=0.45, moss=0.05)
def board(): return tex("board", "rough_wood", 0.8, (0.8, 0.76, 0.7), grime=0.45)
def ply(): return tex("ply", "plywood", 0.6, (0.72, 0.66, 0.58), grime=0.55, wet=0.4)
def steel(): return flat("#5d6064", 0.8, "steel", rust=0.5, grime=0.5)
def iron(): return flat("#3b3c3e", 0.8, "iron", rust=0.35, grime=0.4)
def rebar(): return flat("#4d382c", 0.6, "rebar", rust=0.35, grime=0.3)
def rubber(): return flat("#33322f", 0, "rubber", dust=0.35)
def rope(): return flat("#8d7c5c", 0, "rope", grime=0.3)
def bulb(c="#ffc98a"): return flat(c, glow=1.0)
def cloth(c, **dirt): m = flat(c, name="cloth" + c + str(dirt), **{**dict(grime=0.26, fade=0.72, vary=0.05), **dirt}); m["hex"] = c; return m
def coat(c, **dirt): return flat(c, name="coat" + c + str(dirt), **{**dict(rust=0.4, streaks=0.35, wear=0.5, grime=0.4, fade=0.8), **dirt})
CLOTHS = ("#3f5f7d", "#8a3f33", "#a88a3e", "#4f6a4e", "#a19c8e", "#a75c2e", "#5a4a63", "#33514f")

# ---------------------------------------------------------------- shapes

def beam(a, b, w=0.08, h=None, mat=None, bevel=0.006):
    """A straight bar with a square section."""
    a, b = Vector(a), Vector(b); d = b - a; h = h or w
    o = kit.box((d.length, w, h), (d.length / 2, 0, -h / 2), bevel=bevel, mat=mat or steel())
    o.data.transform(Matrix.Translation(a) @ d.to_track_quat("X", "Z").to_matrix().to_4x4()); return o

def rod(a, b, r=0.02, mat=None): return kit.pipe([a, b], r, mat or steel(), False, seg=8)

def outline(x0, x1, back, front, bite, step=0.16, seed=0, rough=0.10):
    """A slab from above: straight at `back`, gnawed at `front` by up to `bite`."""
    n = int((x1 - x0) / step); pts = [(x0, back)]
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n; k = max(0, min(1, 0.55 + 0.9 * kit.noise3(x * 0.33 + seed, seed * 1.7)))
        pts.append((x, front + bite * k + rough * kit.noise3(x * 4 + seed, 3) + rough * 0.6 * kit.noise3(x * 11, seed)))
    return pts + [(x1, back)]

def paint_faces(o, mat, test):
    """Gives another material to the faces for which test(normal, centre) holds."""
    o.data.materials.append(mat); k = len(o.data.materials) - 1
    for f in o.data.polygons:
        if test(f.normal, f.center): f.material_index = k
    return o

def slab(pts, z, h, mat, edge):
    """An outline with body, its sides rough and of another material."""
    bm = bmesh.new(); low = [bm.verts.new((x, y, z)) for x, y in pts]; mid = [bm.verts.new((x, y, z + h / 2)) for x, y in pts]; up = [bm.verts.new((x, y, z + h)) for x, y in pts]
    bm.faces.new(up); bm.faces.new(low[::-1]); n = len(pts)
    for r, s in ((low, mid), (mid, up)):
        for i in range(n): bm.faces.new((r[i], r[(i + 1) % n], s[(i + 1) % n], s[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for v in mid: v.co.y += 0.07 * kit.noise3(v.co.x * 5, v.co.y * 5, z); v.co.x += 0.02 * kit.noise3(v.co.x * 7, 1, z)
    me = bpy.data.meshes.new("slab"); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new("slab", me); bpy.context.scene.collection.objects.link(o)
    return paint_faces(o, edge, lambda nn, c: abs(nn.z) < 0.8)

def rebars(pts, z, n=26, seed=0, long=(0.25, 0.8), fall=0.5):
    """Bars that stick out of a broken edge."""
    rnd = random.Random(seed); made = []; edge = [p for p in pts[1:-1]]
    for _ in range(n):
        x, y = rnd.choice(edge); l = rnd.uniform(*long); s = rnd.uniform(-0.25, 0.25); d = rnd.uniform(-0.1, 1) * fall
        made.append(kit.pipe([(x, y + 0.2, z), (x + s * 0.3, y - l * 0.5, z - d * l * 0.15), (x + s, y - l, z - d * l * 0.9)], 0.011, rebar(), seg=6))
    return made

AXES = {"Overpass": "%5Bwght%5D", "BigShouldersStencil": "%5Bopsz,wght%5D", "BigShouldersStencilDisplay": "%5Bwght%5D"}  # in the file names of variable typefaces
def text(s, size, at, rot=(90, 0, 0), mat=None, font="SairaStencilOne-Regular", align="CENTER", deep=0.002, bold=0.0):
    cu = bpy.data.curves.new("text", "FONT"); cu.body = s; cu.size = size; cu.align_x = align; cu.align_y = "CENTER"; cu.extrude = deep; cu.offset = bold
    cu.font = bpy.data.fonts.load(str(kit.fetch(f"https://raw.githubusercontent.com/google/fonts/main/ofl/{font.split('-')[0].lower()}/{font}{AXES.get(font, '')}.ttf", HERE / "fonts" / f"{font}.ttf")), check_existing=True)
    cu.materials.append(mat or flat("#c9c2ae", grime=0.5)); o = bpy.data.objects.new("text", cu); bpy.context.scene.collection.objects.link(o)
    o.location = at; o.rotation_euler = [math.radians(a) for a in rot]; return o

def paper(w, h, at, face="y", color="#a9a08a", lines=5, seed=0, head=None):
    """A notice on a wall. `face` is y for one that looks to the front, x for the right side, up for one on the ground."""
    rnd = random.Random(seed); t = rnd.uniform(-4, 4); made = []
    fn = lambda u, v: ((u - 0.5) * w, -0.006 - 0.05 * max(0, v - 0.75) * max(0, u - 0.6) * 4 - 0.004 * kit.noise3(u * 3, v * 3, seed), (v - 0.5) * h)
    made.append(kit.grid(fn, 6, 6, 0, flat(color, grime=0.45, wet=0.5)))
    ink = flat("#2c2a28")
    for i in range(lines):
        l = w * rnd.uniform(0.35, 0.8); made.append(kit.box((l, 0.002, h * 0.035), (-(w * 0.8 - l) / 2, -0.012, h * (0.22 - 0.62 * i / max(1, lines))), bevel=0, mat=ink))
    if head: made.append(text(head, h * 0.17, (0, -0.012, h * 0.36), mat=flat("#6e241c")))
    o = kit.join(made); o.data.transform(Matrix.Translation(at) @ Euler((math.radians(-90 if face == "up" else 0), math.radians(t), math.radians(90 if face == "x" else 0))).to_matrix().to_4x4()); return o

def shade(at, r=0.15, color="#4b5a52", drop=0.0, light="#ffcf94"):
    """An enamel lamp shade with its bulb at `at`, hung from `drop` metres above."""
    x, y, z = at; made = [kit.lathe([(0.03, 0.15), (0.045, 0.13), (0.06, 0.09), (r, 0.02), (r + 0.008, 0.0), (r - 0.006, 0.012), (0.05, 0.08)], at, seg=24, mat=coat(color)),
                          kit.ball(0.062, (x, y, z - 0.075), (1, 1, 1.2), bulb(light)), kit.cyl(0.03, 0.09, (x, y, z - 0.03), mat=rubber())]
    if drop: made.append(rod((x, y, z + 0.14), (x, y, z + drop), 0.008, rubber()))
    return made

def bare(at, r=0.05, light="#ffcf94"):
    x, y, z = at; return [kit.ball(r, at, (1, 1, 1.3), bulb(light)), kit.cyl(0.024, 0.07, (x, y, z + r), mat=rubber())]

def planks(w, d, at, mat=None, n=None, thick=0.03, along="x", seed=0, gap=0.012, miss=0.0, rot=(0, 0, 0)):
    """A floor or table top of loose boards."""
    rnd = random.Random(seed); n = n or max(2, round(d / 0.17)); b = d / n; made = []
    for i in range(n):
        if rnd.random() < miss: continue
        l = w * rnd.uniform(0.94, 1.02); made.append(kit.box((l, b - gap, thick), (rnd.uniform(-0.02, 0.02) * w, -d / 2 + b * (i + 0.5), rnd.uniform(0, 0.008)), (rnd.uniform(-1.2, 1.2), rnd.uniform(-0.4, 0.4), rnd.uniform(-0.8, 0.8)), 0.004, mat or wood()))
    o = kit.join(made); o.data.transform(Matrix.Translation(at) @ Euler([math.radians(a) for a in (rot[0], rot[1], rot[2] + (90 if along == "y" else 0))]).to_matrix().to_4x4()); return o

def sheets(w, h, at, rot=(0, 0, 0), mats=None, seed=0, wide=0.86, ragged=0.12):
    """A wall of overlapping corrugated sheets, w wide and about h high, in the xz plane."""
    rnd = random.Random(seed); n = max(1, round(w / wide)); made = []
    for i in range(n):
        hh = h + rnd.uniform(-ragged, ragged); made.append(kit.corrugated(w / n + 0.06, hh, (-w / 2 + w / n * (i + 0.5), -0.022 * (i % 2), 0), (0, rnd.uniform(-1.2, 1.2), 0), dents=0.018, seed=seed + i, mat=rnd.choice(mats or [tin()])))
    o = kit.join(made); o.data.transform(Matrix.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()); return o

def hang(w, h, at, mat, seed=0, sway=0.05, turn=0, torn=0.0, n=26):
    """Cloth that hangs from a line: `at` is the middle of its upper edge."""
    def fn(u, v):
        x = (u - 0.5) * w; f = 1 - v
        y = sway * (kit.noise3(x * 4 + seed, f * 1.2, seed) * (0.25 + f) + 0.5 * math.sin(x * 14 + seed) * f * 0.5)
        return x * (1 - 0.06 * f), y, -h * f * (1 - torn * max(0, kit.noise3(x * 2.6 + seed, 5))) - 0.06 * math.sin(math.pi * u)
    o = kit.grid(fn, n, max(8, int(n * h / max(w, 0.1))), 0.004, mat); o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")); return o

soft = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))

def pictured(name, pic, high):
    """A material from a picture and its heights, laid out by the attribute `sail`."""
    h, w = high.shape; hi = np.ones((h, w, 4), "f"); hi[..., :3] = np.clip(0.2 + high / 1.4, 0, 1)[..., None]
    make = lambda n, a: (lambda im: (im.pixels.foreach_set(a.astype("f").ravel()), im.pack(), im)[-1])(bpy.data.images.new(n, w, h, float_buffer=True, is_data=True))
    m = kit.paint(name[:60], (0.3, 0.3, 0.3), vary=0); t, p = kit.Tree(m), kit.principled(m); at = t.node("Attribute", 1, {"attribute_name": "sail"})
    t.put(p.inputs["Base Color"], t.node("TexImage", 0, {"image": make(name, np.clip(pic, 0, 1)), "extension": "EXTEND"}, _0=at)); t.put(p.inputs["Normal"], t.node("Bump", 0, None, Strength=0.5, Distance=0.01, Height=t.node("TexImage", 0, {"image": make(name + " high", hi), "extension": "EXTEND"}, _0=at))); return m

def sail(o, nu, nv): o.data.attributes.new("sail", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array([(i / nu, j / nv, 0) for j in range(nv + 1) for i in range(nu + 1)], "f").ravel()); return o

def stain(x, y, W, D, kind, rnd):
    """Old water in the cloth, soft at its edge: 0 a tide line, 1 runs from the upper side, 2 a few spots."""
    wob = lambda a, f: a * np.sin(x * f + rnd.uniform(0, 6)) * np.sin(y * f * 1.3 + rnd.uniform(0, 6)); u, v = rnd.uniform(0.2, 0.75), rnd.uniform(0.25, 0.6)
    if kind == 0:
        d = np.minimum(*(np.hypot((x - W * u - a) / b, y - D * v - c) - r for a, b, c, r in ((0, rnd.uniform(1.2, 1.7), 0, 0.27), (rnd.uniform(0.18, 0.32), 1.0, rnd.uniform(-0.2, 0.2), 0.19)))) + wob(0.035, 9)
        return 1 - 0.13 * soft(0.5 - d / 0.12) - 0.15 * np.exp(-(d / 0.04) ** 2)
    out = np.zeros_like(x)
    if kind == 1:
        for _ in range(5): a, w, l = W * u + rnd.uniform(-0.4, 0.4), rnd.uniform(0.03, 0.09), D * rnd.uniform(0.2, 0.6); out = np.maximum(out, rnd.uniform(0.6, 1) * soft(0.5 + (w * (1 - 0.5 * y / l) - np.abs(x - a + wob(0.03, 5))) / 0.07) * soft((l - y) / 0.3))
        return 1 - 0.24 * out
    for _ in range(6): r = rnd.uniform(0.05, 0.17); d = np.hypot(x - W * u + rnd.uniform(-0.45, 0.45), y - D * v + rnd.uniform(-0.35, 0.35)) - r + wob(0.03, 14); out = np.maximum(out, 0.7 * soft(0.5 - d / 0.09) + 0.3 * np.exp(-(d / 0.03) ** 2))
    return 1 - 0.2 * out

def canvas(color, W, D, seed, ppm=170, wet=()):
    """Sewn cloth of W x D metres: lanes, a hem, one stain, dirt along the lower side, damp round the `wet` places (x, y, radius). It needs the attribute `sail` on its surface."""
    rnd = np.random.default_rng(seed + 7); w, h = int(W * ppm), int(D * ppm); y, x = (np.mgrid[:h, :w].astype("f") + 0.5) / ppm; tone, high = np.ones((h, w), "f"), np.zeros((h, w), "f")
    line = lambda q, at, t: np.clip(1 - np.abs(q - at) / t, 0, 1); lane = W / max(2, round(W / 0.95)); k = np.minimum((x / lane).astype(int), 11)
    tone *= np.array([1.0 + (0.075 if i % 2 else -0.05) + rnd.uniform(-0.03, 0.03) for i in range(12)], "f")[k]
    weave = 0.5 * (np.sin(2 * np.pi * x / 0.036) + np.sin(2 * np.pi * y / 0.036)); tone *= 1 + 0.045 * weave; high += 0.10 * weave
    for q in np.arange(lane, W - 0.2, lane): tone *= 1 - 0.45 * line(x, q, 0.014); tone *= 1 + 0.12 * (np.abs(x - q - 0.03) < 0.022); high += 0.9 * (np.abs(x - q - 0.026) < 0.026); tone *= 1 - 0.3 * (np.abs(x - q - 0.05) < 0.006) * ((y / 0.05) % 1 < 0.5)
    edge = np.minimum(np.minimum(x, W - x), np.minimum(y, D - y)); tone *= 1 - 0.2 * (edge < 0.07) - 0.3 * line(edge, 0.07, 0.01); high += 0.9 * (edge < 0.07)
    wave = lambda q, seed_, cells: np.interp(q, np.linspace(q.min(), q.max(), cells), np.random.default_rng(seed_).random(cells))
    low = D - y; reach = 0.14 + 0.24 * wave(x[0], seed, int(W / 0.3) + 2) + 0.10 * wave(x[0], seed + 1, int(W / 0.07) + 2); dirt = 0.72 * np.clip((reach[None] - low) / 0.05, 0, 1) * np.clip(1.15 - 0.5 * low / reach[None], 0, 1)
    tone *= stain(x, y, W, D, seed % 3, rnd)
    for a, b, r in wet: tone *= 1 - 0.3 * soft((1.5 * r - np.hypot(x - a, y - b)) / (0.7 * r))
    c = np.array(kit.rgb(color)[:3], "f"); c = (c * 0.76 + 0.24 * (c @ np.array([0.21, 0.72, 0.07], "f"))) * 0.92; pic = np.ones((h, w, 4), "f"); pic[..., :3] = c * tone[..., None]; pic[..., :3] += (np.array(kit.rgb("#3b2f24")[:3], "f") - pic[..., :3]) * dirt[..., None]
    return pictured("canvas" + color, pic, high)

def swatch(kind, color, roof, w, h, seed, ppm=240):
    """The cloth of a mend: `tarp` from another roof, `sack` with two worn printed bands. It has faded towards the roof."""
    rnd = np.random.default_rng(seed + 31); W, H = max(8, int(w * ppm)), max(8, int(h * ppm)); y, x = (np.mgrid[:H, :W].astype("f") + 0.5) / ppm; pitch = 0.05 if kind == "sack" else 0.036
    lum = np.array([0.21, 0.72, 0.07], "f"); a, b = np.array(kit.rgb(color)[:3], "f"), np.array(kit.rgb(roof)[:3], "f"); a = a * 0.72 + 0.28 * (a @ lum); c = 0.8 * a + 0.2 * b
    weave = 0.5 * (np.sin(2 * np.pi * x / pitch) + np.sin(2 * np.pi * y / pitch)); tone = 1 + (0.1 if kind == "sack" else 0.045) * weave; edge = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y))
    tone *= 1 - 0.1 * soft((0.03 - edge) / 0.012); tone *= 1 - 0.16 * soft(0.5 + (y - h * rnd.uniform(0.6, 0.8) + 0.03 * np.sin(x * 11 + seed)) / 0.12); pic = np.ones((H, W, 4), "f"); pic[..., :3] = c * tone[..., None]
    if kind == "sack":
        for q in (0.3, 0.42): band = 0.45 * (np.abs(y / h - q) < 0.045) * (0.6 + 0.4 * np.sin(x * 47 + y * 60)); pic[..., :3] += (np.array(kit.rgb("#5a3a30")[:3], "f") - pic[..., :3]) * band[..., None]
    return pictured(f"{kind}{color}{seed}", pic, 0.12 * weave + 0.5 * (edge < 0.03))

def mend(fn, W, L, how, roof, seed):
    """What people do to a roof of cloth, on the surface fn(u, v) of W x L metres: ("tarp" or "sack", u, v, w, h, turn, color) is a piece sewn on, ("tear", u, v, length, turn) a tear under tape."""
    r = random.Random(seed); kind, u0, v0 = how[:3]; turn = math.radians(how[5] if kind != "tear" else how[4]); c, d = math.cos(turn), math.sin(turn)
    at = lambda x, y, z=0.0: Vector(fn(u0 + (x * c - y * d) / W, v0 + (x * d + y * c) / L)) + Vector((0, 0, z))
    if kind == "tear":
        l = how[3]; made = [kit.grid(lambda u, v: at((u - 0.5) * l, (v - 0.5) * 0.075 * math.sin(math.pi * u) ** 0.5 + 0.01 * math.sin(u * 17 + seed), 0.002 + 0.012 * abs(2 * v - 1)), 30, 4, 0, flat("#1f1a16", name="slit", vary=0))]
        for i in range(4):  # strips side by side, the ends of the tear look out
            x, t, w, o = -0.11 + 0.066 * i, r.uniform(-0.09, 0.09), r.uniform(0.19, 0.29), r.uniform(-0.03, 0.03); made.append(kit.grid(lambda u, v, x=x, t=t, w=w, o=o, i=i: at(x + (v - 0.5) * 0.075 + (u - 0.5) * w * t, (u - 0.5) * w + o, 0.018 + 0.003 * i + (0.08 * max(0, u - 0.8) if i == 3 else 0)), 10, 1, 0.002, flat(("#7a766a", "#6f6c62")[i % 2], name=f"tape{i % 2}", grime=0.5, wear=0.2)))
        return made
    w, h, color = how[3], how[4], how[6]; q = [Vector((sx * w / 2 * r.uniform(0.86, 1.1), sy * h / 2 * r.uniform(0.86, 1.1))) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    on = lambda u, v, z=0.011: (lambda p: at(p.x, p.y, z + 0.005 * kit.noise3(p.x * 9 + seed, p.y * 9, seed)))(q[0].lerp(q[1], u).lerp(q[3].lerp(q[2], u), v)); made = [sail(kit.grid(on, 14, 14, 0.003, swatch(kind, color, roof, w, h, seed)), 14, 14)]
    thread = flat("#9b9076" if kind == "tarp" else "#3d3428", name="thread" + kind, vary=0.1)
    for k in range(4):
        a, b = q[k], q[(k + 1) % 4]; e = b - a; n = max(2, round(e.length / 0.058)); k_ = min(1, 0.55 + min(w, h)); e.normalize(); inner = Vector((-e.y, e.x))
        for i in range(n): m = a.lerp(b, (i + 0.5 + r.uniform(-0.22, 0.22)) / n); g = r.uniform(0.003, 0.013); f = lambda p, z: at(p.x, p.y, z); made.append(kit.pipe([f(m + inner * k_ * r.uniform(0.014, 0.022) - e * g, 0.018), f(m, 0.02), f(m - inner * k_ * r.uniform(0.008, 0.014) + e * g, 0.007)], 0.0042, thread, False, seg=4))
    return made

def pool(fn, W, L, how):
    """Rain water that stands in a sagging place of the cloth: ("pool", u, v, depth, radius)."""
    _, u0, v0, _, R0 = how; at = lambda a, r: Vector(fn(u0 + r * math.cos(a) / W, v0 + r * math.sin(a) / L)); N = 40; reach = [i * R0 * 1.8 / 36 for i in range(37)]; rays = [[at(2 * math.pi * i / N, r).z for r in reach] for i in range(N)]
    level = min(max(z) for z in rays) - 0.03; rim = np.array([min(1.5 * R0, next((r for r, z in zip(reach, q) if z >= level), reach[-1])) for q in rays])
    for _ in range(4): rim = 0.5 * rim + 0.25 * (np.roll(rim, 1) + np.roll(rim, -1))
    o = kit.grid(lambda u, v: (lambda p: (p.x, p.y, level))(at(2 * math.pi * u, float(np.interp(u * N % N, range(N + 1), np.append(rim, rim[0]))) * v)), N, 6, 0, None); co = np.array([p.co for p in o.data.vertices], "f"); lo, hi = co.min(0)[:2], co.max(0)[:2]
    y, x = (np.mgrid[:96, :96].astype("f") + 0.5) / 96; far = soft(np.hypot(x - 0.5, y - 0.5) * 2.1 - 0.05); light = 0.7 * soft(1.5 * x - 0.5 * y - 0.35 + 0.08 * np.sin(x * 11 + 6 * y)); a, b = (np.array(kit.rgb(c)[:3], "f") for c in ("#1d2c38", "#5d7586"))
    pic = np.ones((96, 96, 4), "f"); pic[..., :3] = (a + (b - a) * light[..., None]) * (0.82 + 0.18 * far)[..., None]; o.data.materials.clear(); o.data.materials.append(pictured("rain", pic, np.zeros((96, 96), "f")))
    o.data.attributes.new("sail", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.column_stack([(co[:, :2] - lo) / (hi - lo), np.zeros(len(co))]).astype("f").ravel()); r = random.Random(5); made = [o]
    for i in (3, 5, 17, 30): p = at(2 * math.pi * i / N, float(rim[i]) * r.uniform(0.55, 0.9)); made.append(kit.box((r.uniform(0.03, 0.05), r.uniform(0.015, 0.025), 0.003), (p.x, p.y, level + 0.003), (0, 0, r.uniform(0, 180)), 0, flat("#4b3a2a", name="leaf litter", grime=0.3)))
    return made

def tarp(corners, sag=0.15, wrinkle=0.03, n=44, seed=0, mat=None, ribs=0, stripes=None, patches=()):
    """Cloth over four corners, in order around it: `ribs` cross poles hold it up, `stripes` = (count, material), `patches` are pools and mends, see `pool` and `mend`."""
    a, b, c, d = (Vector(p) for p in corners); w, l = (a - b).length, (b - c).length; ends = ((0, 0), (1, 0), (1, 1), (0, 1)); sewn = sag > 0 and not stripes and min(w, l) > 1 and mat and mat.get("hex")
    pools = [q for q in patches if q[0] == "pool"]
    if sewn or patches: n = max(n, 60)
    def fn(u, v):
        p = plain(u, v)
        for q in patches if stripes else ():  # the ripples lie flat under a mend
            t = math.radians(q[5]); x, y = (u - q[1]) * w, (v - q[2]) * l; x, y = x * math.cos(t) + y * math.sin(t), y * math.cos(t) - x * math.sin(t); p.z -= 0.045 * float(soft((q[3] * 0.56 - abs(x)) / 0.05 + 0.5) * soft((q[4] * 0.56 - abs(y)) / 0.05 + 0.5))
        for _, pu, pv, depth, r0 in pools: x, y = (u - pu) * w * 1.2, (v - pv) * l * 0.85; r = math.hypot(x, y); p.z -= depth * math.exp(-(r / r0) ** 2) - 0.012 * math.sin(9 * math.atan2(y, x)) * math.exp(-((r - 1.4 * r0) / (0.5 * r0)) ** 2)
        return p
    def plain(u, v):
        p = a.lerp(b, u).lerp(d.lerp(c, u), v); x, y = u * w, v * l; edge = min(u, v, 1 - u, 1 - v)
        if ribs: p.z -= sag * (abs(math.sin(math.pi * u * ribs)) ** 0.75) * (0.35 + 0.65 * math.sin(math.pi * min(1, v * 1.05)) ** 0.7)
        else: p.z -= sag * math.sqrt(max(0, 16 * u * (1 - u) * v * (1 - v)))
        for i, (cu, cv) in enumerate(ends):
            r = math.hypot((u - cu) * w, (v - cv) * l); t = math.atan2(abs(v - cv) * l, abs(u - cu) * w); p.z += (min(0.045, 0.75 * wrinkle) * math.sin(t * 15 + seed + i) * math.exp(-r * 1.0) if sewn else 0.03 * math.sin(t * 19 + seed + i) * math.exp(-r * 1.1)) * min(1, r * 3)
        if sewn: p.z += 0.012 * kit.noise3(x * 1.1 + seed, y * 1.1, seed) * min(1, edge * 6); return p
        p.z += wrinkle * (0.55 * kit.noise3(x * 1.3 + seed, y * 1.3, seed) + 0.45 * abs(kit.noise3(x * 3.4, y * 1.7 + seed, seed + 5)) + 0.16 * math.sin(y * 21 + 4 * kit.noise3(x, y, seed))) * (0.3 + min(1, edge * 6)); return p
    o = kit.grid(fn, n, n, 0.004, canvas(sewn, w, l, seed, wet=[(q[1] * w, q[2] * l, q[4]) for q in pools]) if sewn else mat, name="tarp"); rings = []; sail(o, n, n)
    if sewn:
        e = 0.035
        spots = [(q, k) for q in np.linspace(e / w, 1 - e / w, max(3, round(w / 0.55) + 1)) for k in (e / l, 1 - e / l)] + [(k, q) for q in np.linspace(e / l, 1 - e / l, max(3, round(l / 0.55) + 1))[1:-1] for k in (e / w, 1 - e / w)]
        for u, v in spots: q = fn(u, v); rings += [kit.cyl(0.024, 0.007, (q.x, q.y, q.z + 0.002), seg=12, mat=flat("#a7a69c", 0.7, name="eyelet", grime=0.3)), kit.cyl(0.011, 0.003, (q.x, q.y, q.z + 0.008), seg=8, mat=rubber())]
    if stripes:
        o.data.materials.append(stripes[1])
        for k, f in enumerate(o.data.polygons): f.material_index = int((k % n) * stripes[0] / n) % 2
    if not patches and not rings: return o
    made = [o] + rings
    def taut(u, v):  # a mend pulls the ripples under it flat
        f = plain if stripes else fn; a = [f(u + i * 0.07 / w, v + j * 0.07 / l) for i in range(-2, 3) for j in range(-2, 3)]; p = Vector(f(u, v)); p.z = sum(k.z for k in a) / 25 + (0.012 if sewn else 0.006); return p
    for i, q in enumerate(patches): made += pool(fn, w, l, q) if q[0] == "pool" else mend(taut, w, l, q, sewn or "#7d7a6c", seed * 7 + i)
    return kit.join(made, "tarp")

# ---------------------------------------------------------------- models

BANK, PARTS, EXTENT = {}, {}, {}
def lit(m):
    """Turns a scan that came without light into a common material."""
    if kit.principled(m): return
    t = m.node_tree; image = next((n for n in t.nodes if n.type == "TEX_IMAGE"), None); p = t.nodes.new("ShaderNodeBsdfPrincipled")
    if image: t.links.new(image.outputs[0], p.inputs["Base Color"])
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); t.links.new(p.outputs[0], out.inputs[0])

HOW = {"concrete_road_barrier": dict(tint="#aab4bd", fade=0.35, grime=0.5), "concrete_road_barrier_02": dict(tint="#aab4bd", fade=0.35, grime=0.5), "plastic_monobloc_chair_01": dict(tint="#a9aa9c", grime=0.6), "painted_wooden_chair_01": dict(tint="#8f8878", fade=0.6, grime=0.5), "sofa_02": dict(tint="#d0b9a0", grime=0.4, dust=0.4), "sleep": dict(tint="#a08a72", fade=0.45, grime=0.4, usual=(0.7, 1)), "battery": dict(grime=0.5, usual=(0.22, 2)), "trashbag": dict(lift=(0.45, "#4b5155"), grime=0.2, dust=0.3), "old_tyre": dict(lift=(0.3, "#55534f"), grime=0.3), "cart2": dict(tint="#9da39e", rust=0.55, grime=0.5, fade=0.5), "cement_bag": dict(tint="#b3a591", fade=0.45, grime=0.55, dust=0.3), "sack2": dict(tint="#a08c6c", fade=0.5, grime=0.5, usual=(0.75, 0)), "pallet": dict(grime=0.5, usual=(1.2, 1)), "sedan": dict(tint="#8d9793", fade=0.8, grime=0.45, rust=0.35),
       "Barrel_01": dict(tint="#c0a8a0", fade=0.75, rust=0.5, grime=0.5), "metal_tool_chest": dict(tint="#b0a09c", fade=0.7, grime=0.45, rust=0.3), "propane_tank": dict(fade=0.7, grime=0.4, rust=0.3), "small_lpg_tank": dict(fade=0.7, grime=0.45, rust=0.3), "sledgehammer_01": dict(fade=0.5, grime=0.5), "rubber_boots": dict(fade=0.6, grime=0.5), "scale": dict(tint="#a8aca8", grime=0.4)}

WIPE = {  # lettering painted out of the scans: material, then x0 y0 x1 y1 and a colour or the corner of a clean patch
    "bus": ("Object006", ((86, 243, 164, 256, "#060708"), (216, 302, 314, 341, "#060708"), (414, 308, 446, 332, "#060708"), (296, 385, 372, 395, "#060708"), (150, 446, 238, 478, "#060708"), (24, 454, 122, 474, "#060708"), (112, 680, 138, 760, "#060708"), (46, 806, 96, 932, "#e1e4e6"),
                          (6, 704, 18, 732, "#060708"), (6, 850, 18, 876, "#060708"), (560, 239, 634, 262, "#080a0b"), (690, 302, 790, 344, "#080a0b"), (236, 24, 312, 56, "#080a0b"), (120, 112, 206, 170, "#080a0b"), (540, 36, 730, 106, "#080a0b"))),
    "truck": ("DefaultMaterial", ((502, 6, 650, 248, (312, 6)), (120, 262, 272, 502, (312, 6)), (344, 262, 486, 342, (344, 30)), (344, 356, 486, 436, (344, 30)), (554, 624, 586, 680, (560, 560)), (616, 608, 650, 672, (560, 560))))}

def wipe(o, id):
    part, spots = WIPE[id]
    for m in {s.material for s in o.material_slots if s.material and s.material.name.startswith(part)}:
        links = kit.principled(m).inputs["Base Color"].links; n = links[0].from_node if links else None
        while n and n.type != "TEX_IMAGE": n = next((i.links[0].from_node for i in n.inputs if i.links and i.type == "RGBA"), None)
        if not n: raise ValueError(f"{id}: no picture to wipe in {m.name}")
        w, h = n.image.size; px = np.empty(w * h * 4, "f"); n.image.pixels.foreach_get(px); px = px.reshape(h, w, 4)[::-1].copy(); was = px.copy()
        for x0, y0, x1, y1, c in spots: px[y0:y1, x0:x1, :3] = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)] if isinstance(c, str) else was[c[1]:c[1] + y1 - y0, c[0]:c[0] + x1 - x0, :3]
        new = bpy.data.images.new(id + " wiped", w, h, alpha=True); new.pixels.foreach_set(px[::-1].ravel()); new.update(); new.pack(); n.image = new

def recolor(m, tint=None, lift=None):
    """Multiplies a material by `tint`, then mixes it with `lift` = (amount, colour)."""
    t = kit.Tree(m); p = kit.principled(m)
    if not p: return
    for k, c, how in ((1.0, tint, "MULTIPLY"), (*(lift or (0, None)), "MIX")):
        if c: t.put(p.inputs["Base Color"], t.mix(k, t.source(p.inputs["Base Color"]), (*kit.rgb(c), 1), how)); m["gb"] = 0

def scan(id): return kit.objaverse(SCANS[id], HERE / "glb" / (SCANS[id].split("/")[1] + ".glb"))

def model(id, rot=(0, 0, 0), size=None, axis=2, keep=None, key=None, tint=None, fade=1.0, res="1k", swap=None, **dirt):
    """Loads a model once: Poly Haven by its id, a scan by its name in SCANS. `size` is its measure along `axis` after `rot`."""
    key = key or id
    if key in BANK: return key
    how = {**dict(tint=tint, fade=fade), **dirt, **HOW.get(id, {})}; tint, fade = how.pop("tint"), how.pop("fade"); usual, lift = how.pop("usual", None), how.pop("lift", None); dirt = how
    if usual and not size: size, axis = usual
    if id in SCANS:
        parts = kit.load(scan(id), join=False)
        parts = [o for o in parts if o.type == "MESH"]
        if keep: parts = [o for o in parts if keep(o) or kit.drop(o)]
        o = kit.join(parts)
        if id in WIPE: wipe(o, id)
    else:
        o = kit.ph_model(id, res)
        if isinstance(o, list): bones = [x for x in o if x.type != "MESH" or x.name.startswith("Icosphere") or not x.data.materials]; o = kit.join([x for x in o if x not in bones]); kit.drop(*bones)
    for i, s in enumerate(o.material_slots):
        if s.material is None: continue
        if swap and swap(s.material): s.material = swap(s.material)
        else: lit(s.material)
    kit.place(o, rot=rot)
    if size: kit.place(o, scale=float(size / o.dimensions[axis]) if (bpy.context.view_layer.update() or True) else 1)
    if dirt or fade != 1:
        for s in {s.material for s in o.material_slots if s.material}: kit.weather(s, fade=fade, **dirt)
    for m in {s.material for s in o.material_slots if s.material}: recolor(m, tint, lift)
    o.name = key; BANK[key] = o; return key

def parts(id, tint=None, lift=None, key=None, **dirt):
    """Every loose piece of a Poly Haven set as a model of its own. `key` keeps two looks of one set apart."""
    key = key or id
    if key in PARTS: return PARTS[key]
    PARTS[key] = []
    for i, o in enumerate(kit.ph_model(id, join=False)):
        kit.place(o); BANK[f"{key}:{i}"] = o; PARTS[key].append(f"{key}:{i}")
    for m in {s.material for k in PARTS[key] for s in BANK[k].material_slots if s.material}:
        if dirt: kit.weather(m, **dirt)
        recolor(m, tint, lift)
    return PARTS[key]

def extent(o):
    """The lowest and highest corner of a mesh."""
    if o.data.name not in EXTENT: EXTENT[o.data.name] = tuple(tuple(f(v.co[i] for v in o.data.vertices) for i in range(3)) for f in (min, max))
    return EXTENT[o.data.name]

def put(key, at=(0, 0, 0), turn=0, scale=1.0, tilt=(0, 0), size=None, axis=2, **how):
    """Stands a copy of a model at a place. Loads it first if need be; its look is that of the first call."""
    t = BANK[model(key, size=size, axis=axis, **how)]
    if size: lo, hi = extent(t); scale *= size / (hi[axis] - lo[axis])
    o = bpy.data.objects.new(key, t.data); bpy.context.scene.collection.objects.link(o)
    o.location = at; o.rotation_euler = [math.radians(a) for a in (tilt[0], tilt[1], turn)]; o.scale = (scale,) * 3
    if max(map(abs, tilt)) > 30:  # lying on a side: rest it there instead of turning it into the ground
        m = o.rotation_euler.to_matrix() * scale; c = [m @ Vector(p) for p in itertools.product(*zip(*extent(t)))]; o.location = Vector(at) - Vector([(min(p[i] for p in c) + max(p[i] for p in c)) / 2 for i in (0, 1)] + [min(p.z for p in c)])
    return o

def scatter(keys, n, area, z=0.0, seed=0, scale=(0.9, 1.1), tilt=0):
    """Copies of models strewn over x0, y0, x1, y1."""
    rnd = random.Random(seed); return [put(rnd.choice(keys), (rnd.uniform(area[0], area[2]), rnd.uniform(area[1], area[3]), z), rnd.uniform(0, 360), rnd.uniform(*scale), (rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt))) for _ in range(n)]

def rubble(n, r, at=(0, 0, 0), size=(0.02, 0.13), seed=0, flat_=0.6): return kit.debris(n, r, [conc2(), broken()], size, flat_, seed, at)

# ---------------------------------------------------------------- running a pack

PROPS = {}
def prop(sheet, id=None):
    def keep(fn): PROPS[id or fn.__name__] = (sheet, fn); return fn
    return keep

def every(objs):
    out = []
    for o in objs:
        if isinstance(o, (list, tuple)): out += every(o)
        elif o is not None: out.append(o)
    return out

def bounds(objs):
    bpy.context.view_layer.update(); c = [o.matrix_world @ Vector(b) for o in kit.family(objs) if o.type != "EMPTY" and not o.hide_render for b in o.bound_box]
    return [min(p[i] for p in c) for i in range(3)] + [max(p[i] for p in c) for i in range(3)]

def measure(id, objs, size):
    """Names what stands far outside the footprint of the registry."""
    w, d = size; b = bounds(objs); print("built", id, " ".join(f"{v:.1f}" for v in b), flush=True)
    for o in objs:
        x0, y0, z0, x1, y1, z1 = bounds([o])
        if x0 < -w / 2 - 1.6 or x1 > w / 2 + 1.6 or y0 < -d / 2 - 1.6 or y1 > d / 2 + 1.6 or z0 < -0.6: print("  FAR", id, o.name, " ".join(f"{v:.1f}" for v in (x0, y0, z0, x1, y1, z1)), flush=True)

def run(pack):
    """Draws the sheets or props named on the command line, or all of them, and compares them with the registry. `dry` only builds and measures."""
    want = kit.args(); dry = "dry" in want; want = [w for w in want if w != "dry"]; listed = json.loads((kit.ROOT / f"content/props/{pack}.json").read_text())["props"]; size = {}
    for p in listed:
        q = [v for b in p.get("blocks", []) for v in (abs(b[0]), abs(b[1]))] if isinstance(p.get("blocks"), list) else []; size[p["frame"]] = p.get("size") or [2 * max(q, default=2) + 1] * 2
        if p["frame"] not in PROPS: print("NOT DRAWN YET", p["id"])
        elif f"props/{PROPS[p['frame']][0]}" != p["sheet"]: print("WRONG SHEET", p["id"], PROPS[p["frame"]][0])
    groups = {}
    for id, (sheet, fn) in PROPS.items():
        if not want or sheet in want: groups.setdefault(f"art/props/{sheet}", []).append((id, fn))
        elif id in want: groups.setdefault(f".build/look/{pack}_try", []).append((id, fn))
    for name, items in groups.items():
        for cache in (BANK, PARTS, EXTENT, MATS): cache.clear()
        kit.reset(); bpy.data.orphans_purge(do_recursive=True); sheet = kit.Sheet(name)
        for id, fn in items:
            R.seed(id)
            try:
                objs = every(fn())
                measure(id, objs, size.get(id, [4, 4]))
                if not dry:
                    sheet.still(id, objs); h, w = sheet.frames[-1][0].shape[:2]; print("drawn", id, w, h, flush=True)
                    if w * h > 9e6: sheet.frames.pop(); del sheet.names[id]; raise ValueError(f"{id} is {w}x{h}: something stands far away")
            except Exception: traceback.print_exc(); print("FAILED", id, flush=True); continue
            kit.drop(*objs)
        if dry: continue
        try: sheet.save()
        except Exception: traceback.print_exc(); print("FAILED SHEET", name, flush=True)


# ================================================================ the overpass

def solar(x, y, z, turn=0, w=1.72, h=1.05, dead=False):
    """A solar panel on a frame of scrap, tilted to the front."""
    cell = flat("#26303c" if not dead else "#33363a", 0.3, "cell" + str(dead), dust=0.35, vary=0.25); line = flat("#8b9294", 0.4, "busbar", grime=0.4); o = [kit.box((w, h, 0.035), bevel=0.004, mat=flat("#83888a", 0.7, "panelframe", grime=0.5, rust=0.2)), kit.box((w - 0.05, h - 0.05, 0.004), (0, 0, 0.034), bevel=0, mat=cell)]
    o += [kit.box((0.008, h - 0.06, 0.002), (-w / 2 + w * i / 10, 0, 0.038), bevel=0, mat=line) for i in range(1, 10)] + [kit.box((w - 0.06, 0.008, 0.002), (0, -h / 2 + h * i / 6, 0.038), bevel=0, mat=line) for i in range(1, 6)]
    p = kit.join(o); p.data.transform(Matrix.Translation((0, 0, 0.62)) @ Matrix.Rotation(math.radians(32), 4, "X")); f = [beam((sx * w * 0.4, 0.42, 0), (sx * w * 0.4, 0.42, 0.88), 0.05, mat=steel()) for sx in (-1, 1)] + [beam((sx * w * 0.4, -0.42, 0), (sx * w * 0.4, -0.42, 0.36), 0.05, mat=steel()) for sx in (-1, 1)] + [kit.box((0.3, 0.2, 0.1), (sx * w * 0.4, 0.42, 0), bevel=0.02, mat=conc2()) for sx in (-1, 1)]
    if dead: f.append(kit.debris(18, 0.4, [flat("#5f6a72", vary=0.3)], (0.01, 0.04), 0.4, 3, (0, -0.6, 0)))
    return _at(kit.join([p] + f), (x, y, z), turn)

def bed(x, y, z, w=2.2, d=0.9, turn=0, seed=0, high=True):
    """A garden bed of boards with cabbages and stakes."""
    rnd = random.Random(seed); o = [kit.box((w, d, 0.02), (0, 0, 0.27), bevel=0, mat=tex("soil", "brown_mud_02", 0.8, (0.6, 0.55, 0.5)))] + [planks(w, 0.32, (0, s * d / 2, 0.16), board(), 2, 0.03, seed=seed + i, rot=(90, 0, 0)) for i, s in enumerate((-1, 1))] + [planks(d, 0.32, (s * w / 2, 0, 0.16), board(), 2, 0.03, seed=seed + 3 + i, rot=(90, 0, 90)) for i, s in enumerate((-1, 1))]
    if high: o += [rod((-w / 2 + w * (i + 0.5) / 6, 0.2, 0.25), (-w / 2 + w * (i + 0.5) / 6 + 0.05, 0.12, 1.25), 0.011, board()) for i in range(6)] + [kit.cable((-w / 2, 0.14, 1.1), (w / 2, 0.14, 1.1), 0.05, 0.005, rope())]
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z"); o = [_at(kit.join(o), (x, y, z), turn)]
    rows = crop(-w / 2 + 0.2, w / 2 - 0.2, -0.27, 0.28, seed) + (crop(-w / 2 + 0.3, w / 2 - 0.25, 0.04, 0.28, seed + 4, "lettuce", size=0.85) if seed % 2 else crop(-w / 2 + 0.3, w / 2 - 0.25, 0.05, 0.28, seed + 4))
    for k in rows: k.matrix_world = m @ k.matrix_basis; o.append(k)
    if high: c = [m @ Vector((-w / 2 + 0.2, 0.05, 0)), m @ Vector((w / 2 - 0.2, 0.35, 0))]; o += weeds(12, (min(c[0].x, c[1].x), min(c[0].y, c[1].y), max(c[0].x, c[1].x), max(c[0].y, c[1].y)), z + 0.27, seed + 9, (0.5, 0.95), True)
    return o
# Blender's -y is the game's +y, so everything here faces -y.

LOW, ROAD = 5.2, 6.4

def deck(seed, bite, front=-3.9, whole=False):
    pts = outline(-6, 6, 4, front, 0 if whole else bite, seed=seed, rough=0.012 if whole else 0.10)
    top = outline(-6, 6, 4, front + (0.12 if whole else 0.28), 0 if whole else bite * 1.12, seed=seed, rough=0.02 if whole else 0.13)
    o = [slab(pts, 5.98, 0.34, conc(), broken() if not whole else conc()), slab(top, 6.32, 0.08, asphalt(), broken() if not whole else asphalt())]
    for y in (3.2, 1.1, -1.1, -3.2):
        gone = not whole and y < -3
        spans = [(-6, 6)] if not gone else [(-6, -3.1 + kit.noise3(seed, 1)), (3.4 + kit.noise3(seed, 2), 6)]
        for a, b in spans:
            o += [kit.box((b - a, 0.32, 0.62), ((a + b) / 2, y, LOW + 0.18), bevel=0.02, mat=conc()), kit.box((b - a, 0.62, 0.20), ((a + b) / 2, y, LOW), bevel=0.03, mat=conc())]
            for x in (a, b):
                if gone and abs(x) < 5.9: o += [rod((x, y + d, LOW + z), (x + (0.5 if x < 0 else -0.5) * R.uniform(0.5, 1.3), y + d - R.uniform(0, 0.2), LOW + z - R.uniform(0.0, 0.35)), 0.012, rebar()) for d, z in ((-0.2, 0.06), (0, 0.06), (0.2, 0.06), (-0.1, 0.5), (0.1, 0.5))]
    if not whole: o += rebars(pts, 6.13, 46, seed)
    return o, pts

def parapet(y, x0=-6, x1=6, face=-1, rail=True, gaps=()):
    prof = [(0, 0), (0.42, 0), (0.42, 0.08), (0.27, 0.32), (0.22, 0.86), (0, 0.86)]; made = []; n = 4; l = (x1 - x0) / n
    for i in range(n):
        if i in gaps: continue
        p = kit.prism([(x * -face, z) for x, z in prof][::(1 if face < 0 else -1)], l - 0.03, (x0 + l * i + 0.015, y, ROAD), (90, 0, 90), 0.01, conc2()); made.append(p)
        if rail: made += [rod((x0 + l * (i + 0.5), y - face * 0.1, ROAD + 0.84), (x0 + l * (i + 0.5), y - face * 0.1, ROAD + 1.12), 0.025)]
    if rail: made.append(kit.pipe([(x0 + (x1 - x0) * i / 6, y - face * 0.1, ROAD + 1.12 + 0.02 * R.uniform(-1, 1)) for i in range(7)], 0.035, steel()))
    return made

def lane(x0, x1, y, w=0.14, dash=None, color="#b9b5a6"):
    made = []; x = x0; m = flat(color, name="lane" + color, grime=0.75, wet=0.5)
    while x < x1:
        l = min(dash[0], x1 - x) if dash else x1 - x0
        made.append(kit.box((l, w, 0.004), (x + l / 2, y, ROAD + 0.0005), bevel=0, mat=m)); x += (dash[0] + dash[1]) if dash else l + 1
    return made

def weeds(n, area, z=0.0, seed=0, scale=(0.35, 0.75), alive=False):
    """Grass and nettles; `scale` is their height in metres. Dead like all grass of the valley, green only where somebody waters it."""
    tall = lambda k: extent(BANK[k])[1][2]; keys = []
    for id, c, straw in (("grass_medium_01", None, "#665a45"), ("grass_medium_02", "#8a8760", "#7a6a4e"), ("nettle_plant", None, "#665a45")): p = parts(id, c, fade=0.75, grime=0.2) if alive else parts(id, None, (0.85, straw), id + " dead", fade=0.25, grime=0.15); keys += [k for k in p if tall(k) > 0.6 * max(map(tall, p))]
    rnd = random.Random(seed); out = []
    for i in range(n * 2):  # two to a spot: one tuft is too thin to see from the game's distance
        if i % 2 == 0: x, y = rnd.uniform(area[0], area[2]), rnd.uniform(area[1], area[3])
        k = rnd.choice(keys); g = rnd.uniform(*scale) * (0.75 if i % 2 else 1) / tall(k); o = put(k, (x + rnd.uniform(-0.06, 0.06), y + rnd.uniform(-0.06, 0.06), z), rnd.uniform(0, 360), g); o.scale = (g * 1.35, g * 1.35, g); out.append(o)
    return out

def drop_line(x, y, z, top, color="#4b5a52", r=0.16): return shade((x, y, z), r, color, top - z)

def banner(w, h, at, color, seed, **k): return [hang(w, h, at, cloth(color), seed, 0.09, torn=0.5, **k), rod((at[0] - w / 2 - 0.1, at[1], at[2]), (at[0] + w / 2 + 0.1, at[1], at[2]), 0.018)]

def drum(at, color=None, turn=0, tilt=(0, 0)):
    keys = {"red": ("Barrel_01", dict(rust=0.5, grime=0.5)), "blue": ("Barrel_02", dict(rust=0.35, grime=0.55)), "old": ("barrel_03", dict(rust=0.4, grime=0.5))}
    k, d = keys[color or R.choice(list(keys))]; return put(k, at, turn, 1, tilt, **d)

@prop("halfway_deck_1")
def deck_edge_1():
    o, pts = deck(3, 1.5); o += parapet(4, gaps=()); o += lane(-6, 6, 3.05) + lane(-5.4, 6, -0.2, dash=(1.6, 1.9))
    o += drop_line(-3.5, -3.9, 4.6, 6.0) + drop_line(2.6, -3.7, 4.4, 6.0, "#7a3b30")
    o += [kit.pipe([(-6, -3.35, 5.75), (-4.6, -3.7, 5.35), (-3.5, -3.75, 5.5), (-1, -3.6, 5.1), (1.0, -3.55, 5.25), (2.6, -3.62, 5.4), (4.4, -3.6, 5.0), (6, -3.3, 5.75)], 0.018, rubber()),
          kit.pipe([(-6, -3.3, 5.6), (-3, -3.65, 5.0), (0, -3.5, 5.35), (3.4, -3.6, 4.85), (6, -3.3, 5.6)], 0.012, rubber())]
    o += banner(1.5, 1.25, (0.2, -3.62, 5.62), "#8a3f33", 2) + banner(0.9, 0.9, (4.6, -3.55, 5.6), "#3f5f7d", 9)
    o += [put("concrete_road_barrier", (-3.6, 1.6, ROAD), 14, grime=0.5, streaks=0.3), put("old_tyre", (-1.9, 2.3, ROAD), 20, 1, (90, 0)), put("old_tyre", (-1.85, 2.32, ROAD + 0.17), 70, 1, (90, 0))] + bed(0.1, 2.9, ROAD, 2.6, 0.9, 2, 41) + bed(0.3, 1.2, ROAD, 2.4, 0.9, -3, 43, False) + bed(3.3, 2.9, ROAD, 2.4, 0.9, 1, 45) + bed(3.2, 1.1, ROAD, 2.2, 0.9, 4, 47, False) + [drum((5.3, 3.2, ROAD), "blue"), drum((5.35, 2.55, ROAD), "old"), put("watering_can_metal_01", (1.8, 0.4, ROAD), 40, 1.2, grime=0.4), put("wooden_bucket_01", (1.75, 2.0, ROAD), 0, 0.8), tarp([(4.4, 3.8, ROAD + 1.7), (6.0, 3.8, ROAD + 1.7), (6.0, 1.9, ROAD + 1.45), (4.4, 1.9, ROAD + 1.45)], 0.4, 0.05, 30, 3, cloth("#3f5f7d")), *[rod((x, y, ROAD), (x, y, ROAD + z), 0.022) for x in (4.4, 6.0) for y, z in ((3.8, 1.7), (1.9, 1.45))]]
    o += [rubble(60, 1.7, (-1.5, -1.4, ROAD), seed=4), rubble(40, 1.3, (3.8, -1.6, ROAD), seed=8), weeds(26, (-5.8, 3.5, -1.5, 3.85), ROAD, 3), weeds(14, (-5.6, -2.0, 5.6, -0.9), ROAD, 5, (0.2, 0.5)), weeds(8, (-5.8, 0.4, -4.4, 1.0), ROAD, 7, (0.25, 0.6))]
    o += [kit.cable((6, 3.8, 7.5), (-6, 3.8, 7.5), 0.25, 0.014, rubber()), put("wooden_military_crate", (-4.9, 2.7, ROAD), 95, grime=0.4)]
    return o

@prop("halfway_deck_2")
def deck_edge_2():
    o, pts = deck(11, 1.2); o += parapet(4) + lane(-6, 6, 3.05, color="#b08a35")
    # A shelter on the road, made of sheets and a tarp, with somebody's lamp inside.
    o += [sheets(3.4, 1.75, (-1.9, 2.9, ROAD), seed=3, mats=[tin(), coat("#48636b"), rust()]), sheets(2.1, 1.7, (-3.6, 1.75, ROAD), (0, 0, 90), seed=6, mats=[tin(), coat("#7d4a35")])]
    o += [beam((x, y, ROAD), (x, y, ROAD + z), 0.08, mat=board()) for x, y, z in ((-0.2, 2.8, 2.3), (-3.6, 2.8, 2.3), (-0.2, 0.5, 1.9), (-3.5, 0.5, 1.9), (-1.85, 0.5, 1.95))]
    o += [tarp([(-3.9, 3.1, ROAD + 2.38), (0.15, 3.1, ROAD + 2.34), (0.2, 0.15, ROAD + 1.86), (-3.8, 0.15, ROAD + 1.86)], 0.17, 0.06, seed=5, mat=cloth("#3f5f7d"), ribs=2, patches=(("tarp", 0.7, 0.34, 0.5, 0.4, -7, "#77705f"), ("sack", 0.25, 0.7, 0.2, 0.17, 10, "#8f7f5e"))), kit.cyl(0.06, 0.95, (-3.6, 1.8, ROAD + 1.7), mat=rust()), kit.cyl(0.11, 0.05, (-3.6, 1.8, ROAD + 2.7), r2=0.02, mat=rust())]
    o += [planks(3.0, 1.7, (-1.95, 1.7, ROAD), ply(), seed=2), put("sleep", (-2.6, 1.9, ROAD + 0.05), 90, 0.95), put("wooden_crate_02", (-0.9, 2.1, ROAD), 10, grime=0.4), put("vintage_suitcase", (-0.5, 1.2, ROAD), 60, grime=0.3)]
    o += bare((-1.2, -0.4 + 0.75, ROAD + 1.4)) + [rod((-1.2, 0.35, ROAD + 1.5), (-1.2, 0.35, ROAD + 1.88), 0.008, rubber())]
    o += [put("plastic_monobloc_chair_01", (0.75, 0.9, ROAD), 200, grime=0.6), hang(1.0, 0.75, (1.0, 2.6, ROAD + 1.75), cloth("#a19c8e"), 1), hang(0.6, 0.95, (2.0, 2.6, ROAD + 1.72), cloth("#8a3f33"), 4), hang(0.75, 0.6, (2.9, 2.6, ROAD + 1.73), cloth("#4f6a4e"), 7), kit.cable((-0.2, 2.6, ROAD + 2.0), (4.4, 2.6, ROAD + 2.0), 0.13, 0.008, rope()), beam((4.4, 2.6, ROAD), (4.4, 2.6, ROAD + 2.05), 0.06, mat=board())]
    o += [put("ibc", (5.0, 1.1, ROAD), 4, size=1.9, grime=0.6, dust=0.3), drum((3.8, 0.6, ROAD), "blue"), drum((3.3, 1.1, ROAD), "old", 40)]
    o += drop_line(3.4, -3.6, 4.5, 6.0) + [kit.pipe([(-6, -3.3, 5.6), (-3, -3.65, 5.15), (0, -3.5, 5.4), (3.4, -3.6, 5.3), (6, -3.3, 5.6)], 0.016, rubber())]
    o += banner(1.9, 1.5, (-3.4, -3.62, 5.7), "#a88a3e", 6) + banner(0.8, 1.7, (-1.6, -3.66, 5.65), "#4f6a4e", 12)
    o += [rubble(60, 1.5, (0.8, -1.6, ROAD), seed=14), weeds(14, (0.4, 3.5, 5.7, 3.85), ROAD, 13), weeds(8, (-5.8, 3.3, -4.2, 3.8), ROAD, 14), weeds(12, (-5.2, -2.2, 5.2, -1.0), ROAD, 15, (0.2, 0.5)), put("old_tyre", (-5.0, 0.4, ROAD), 20, 1, (90, 0)), put("cement_bag", (-4.7, 2.2, ROAD), 80, 1), put("plastic_crate_01", (1.6, 0.2, ROAD), 30, 1, fade=0.7, grime=0.5), put("wooden_table_02", (1.9, 1.3, ROAD), 95, 0.8, grime=0.5), put("vintage_electric_kettle", (1.9, 1.3, ROAD + 0.64), 20, 0.8), kit.lathe([(0.3, 0), (0.32, 0.05), (0.33, 0.32), (0.31, 0.32), (0.29, 0.06), (0, 0.06)], (0.3, 0.1, ROAD), mat=rust()), kit.debris(20, 0.2, [flat("#24150e"), flat("#3a2a1f")], (0.03, 0.08), 0.6, 3, (0.3, 0.1, ROAD + 0.1))]
    return o

@prop("halfway_deck_3")
def deck_edge_3():
    o, pts = deck(23, 2.9, -3.7); o += parapet(4, gaps=(2,)) + lane(-6, 6, 3.05)
    # Two pieces of the slab hang by their bars.
    for x, y, tilt, s in ((1.2, -2.4, 62, 1.5), (3.2, -2.0, 74, 1.1)):
        p = [(-s / 2, 0.45 * s), (s / 2, 0.5 * s), (s * 0.55, -0.1), (s * 0.2, -0.5 * s), (-s * 0.35, -0.42 * s)]
        b = slab(p, 0, 0.3, conc(), broken()); b.data.transform(Matrix.Translation((x, y, 5.25)) @ Euler((math.radians(tilt), 0.12, 0.1)).to_matrix().to_4x4()); o.append(b)
        o += [kit.pipe([(x + d, y + 0.7, 6.13), (x + d, y + 0.1, 6.1), (x + d * 0.9, y, 5.7)], 0.011, rebar()) for d in (-0.4, -0.15, 0.1, 0.35)]
    o += drop_line(-4.4, -3.4, 4.4, 6.0) + [kit.pipe([(-6, -3.3, 5.6), (-4.4, -3.45, 5.3), (-2.4, -3.2, 5.0), (-1.7, -3.0, 4.1), (-1.6, -3.1, 3.4)], 0.018, rubber()), kit.pipe([(4.6, -2.0, 5.9), (4.5, -2.6, 5.2), (4.7, -2.7, 4.2)], 0.014, rubber())]
    o += [put("wreck", (-2.6, 1.6, ROAD), 187, size=4.3, axis=0, grime=0.6, rust=0.6, dust=0.4, tint="#857f72"), rubble(110, 2.2, (2.2, -0.2, ROAD), seed=24), rubble(30, 0.9, (-3.5, -2.0, ROAD), seed=25), weeds(16, (-5.7, 3.4, 0.6, 3.85), ROAD, 23), weeds(18, (-4.8, 0.4, 0.2, 0.75), ROAD, 26, (0.3, 0.6)), weeds(14, (0.4, 2.4, 5.7, 3.8), ROAD, 27), put("rusted_wheel_rim_01", (-0.2, 0.0, ROAD), 0, 1, (80, 0)), put("old_tyre", (0.1, 0.6, ROAD), 0, 1, (90, 0)), put("concrete_road_barrier", (4.2, 1.4, ROAD), 96), put("concrete_road_barrier_02", (2.4, 2.2, ROAD), 12)]
    return o

@prop("halfway_deck_3")
def halfway_deck():
    o, pts = deck(31, 0, -4, True); o += parapet(4) + parapet(-4, face=1) + lane(-6, 6, 3.05) + lane(-6, 6, -3.0) + lane(-5.6, 6, 0, dash=(1.7, 1.9))
    o += drop_line(-2.5, -4.1, 4.6, 5.9) + drop_line(3.5, -4.1, 4.6, 5.9, "#7a3b30")
    o += [kit.pipe([(-6, -4.05, 5.9), (-2.5, -4.1, 5.75), (0.5, -4.1, 5.45), (3.5, -4.1, 5.75), (6, -4.05, 5.9)], 0.016, rubber())]
    o += [kit.pipe([(-6, -3.95, 6.08), (6, -3.95, 6.08)], 0.06, coat("#6d7168"), False), rubble(40, 2, (-1, -1.6, ROAD), seed=33), weeds(22, (-5.7, 3.4, 5.7, 3.85), ROAD, 35), weeds(26, (-5.7, -3.75, 5.7, -3.4), ROAD, 36), weeds(8, (-5.5, -0.3, 5.5, 0.1), ROAD, 37, (0.2, 0.4))] + [solar(-1.0 + 1.9 * i, 1.9, ROAD, R.uniform(-3, 3), dead=i == 2) for i in range(4)] + [solar(0.9 + 1.9 * i, 0.3, ROAD, R.uniform(-3, 3)) for i in range(3)] + [kit.pipe([(5.4, 1.4, ROAD + 0.5), (5.0, 1.0, ROAD + 0.02), (1.0, 1.05, ROAD + 0.02), (-2.2, 0.9, ROAD + 0.02), (-3.0, -0.4, ROAD + 0.02), (-2.5, -3.6, ROAD + 0.02), (-2.5, -4.35, ROAD + 0.9), (-2.5, -4.4, 5.9)], 0.016, rubber()), kit.box((0.5, 0.3, 0.55), (-2.6, 0.95, ROAD), bevel=0.015, mat=coat("#5d6b62")), put("battery", (-3.1, 0.7, ROAD), 10, size=0.22, grime=0.4), put("battery", (-3.4, 0.75, ROAD), -8)]
    o += [put("multicrate", (-3.4, 1.6, ROAD), 20, size=1.1, axis=2, grime=0.3), drum((-1.9, 2.0, ROAD), "red")]
    return o

def column(w=1.3, top=4.3, seed=0, head=True):
    c = w * 0.18; h = w / 2; o = [kit.prism([(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)], top, (0, 0, 0), bevel=0.02, mat=conc()),
                                  kit.box((1.6, 1.6, 0.28), (0, 0, 0), bevel=0.05, mat=conc2())]
    if head: o.append(kit.prism([(-3.3, 0.9), (3.3, 0.9), (3.3, 0.45), (1.1, 0), (-1.1, 0), (-3.3, 0.45)], 1.4, (-0.7, 0, 4.3), (90, 0, 90), 0.03, conc()))
    return o

def stripes(w, z0, z1, y, n=7):
    """Hazard paint on the front of a pillar."""
    o = [kit.box((w, 0.004, z1 - z0), (0, y, z0), bevel=0, mat=flat("#b08a2c", name="hazy", grime=0.7, wear=0.5))]; h = z1 - z0; s = w / n
    for i in range(0, n + 3, 2):
        p = [(-w / 2 + s * i - h * 0.6, 0), (-w / 2 + s * (i + 1) - h * 0.6, 0), (-w / 2 + s * (i + 1), h), (-w / 2 + s * i, h)]
        q = [(max(-w / 2, min(w / 2, a)), b) for a, b in p]
        if abs(q[0][0] - q[1][0]) + abs(q[2][0] - q[3][0]) > 0.02: o.append(kit.prism(q, 0.003, (0, y - 0.002, z0), (90, 0, 0), 0, flat("#26241f", name="hazk", grime=0.4)))
    return o

def turned(objs, deg):
    """Turns loose parts together around the foot."""
    m = Matrix.Rotation(math.radians(deg), 4, "Z")
    for o in every(objs): o.matrix_world = m @ o.matrix_basis
    return objs

@prop("halfway_deck")
def deck_pillar_1():
    o = column(seed=1) + stripes(0.82, 0.35, 1.05, -0.656) + turned(stripes(0.82, 0.35, 1.05, -0.656), 90)
    o += [paper(0.42, 0.56, (-0.18, -0.66, 1.72), seed=1), paper(0.3, 0.4, (0.22, -0.66, 1.58), color="#94835a", seed=2, lines=4), paper(0.34, 0.26, (0.2, -0.665, 1.95), color="#a3a49a", seed=3, lines=3), paper(0.36, 0.5, (-0.05, -0.668, 1.35), color="#8c7f6b", seed=4),
          paper(0.4, 0.55, (0.66, -0.15, 1.7), "x", "#9a907a", seed=5), paper(0.3, 0.42, (0.66, 0.24, 1.55), "x", "#7f8a86", seed=6)]
    o += [rod((0, -0.62, 3.25), (0, -1.05, 3.22), 0.022)] + shade((0, -1.05, 2.9), 0.17, "#4b5a52", 0.33) + [kit.pipe([(0, -0.66, 3.25), (0.3, -0.67, 3.5), (0.42, -0.67, 4.3)], 0.012, rubber())]
    o += [put("power_box_01", (0.66, -0.02, 2.35), 90, 1, grime=0.5, rust=0.4), kit.pipe([(0.7, 0.05, 2.5), (0.72, 0.08, 3.4), (0.72, 0.1, 4.4)], 0.025, steel(), False), kit.pipe([(0.72, 0.2, 0.2), (0.72, 0.2, 4.4)], 0.035, coat("#6d7168"), False)]
    o += [rubble(22, 0.95, seed=2, size=(0.02, 0.07)), put("plastic_crate_01", (-0.55, -0.98, 0), 12, grime=0.5), put("oil_tin", (0.35, -0.95, 0), 30, grime=0.4)]
    return o

@prop("halfway_deck")
def deck_pillar_2():
    o = column(seed=2)
    o += [rod((0.62, -0.2, 3.45), (1.05, -0.2, 3.42), 0.022)] + shade((1.05, -0.2, 3.1), 0.17, "#7a3b30", 0.33)
    for i in range(12): z = 0.5 + i * 0.32; o.append(kit.pipe([(-0.18, -0.64, z), (-0.18, -0.78, z), (0.18, -0.78, z), (0.18, -0.64, z)], 0.013, rust(), False))
    o += [kit.pipe([(0.72, 0.3, 0.1), (0.72, 0.3, 4.4)], 0.05, coat("#5b6a60"), False), kit.pipe([(0.72, 0.42, 0.1), (0.72, 0.42, 4.4)], 0.03, steel(), False), put("utility_box_01", (0.66, 0.1, 1.2), 90, 1, grime=0.5, rust=0.3)]
    o += [kit.pipe([(-0.68, -0.1, 4.2), (0.0, -0.7, 2.6 + 0.05 * i), (0.7, -0.3, 2.35 + 0.07 * i), (0.7, 0.3, 2.4)], 0.014, rubber()) for i in range(4)]
    cloth_ = hang(1.15, 1.5, (0, -0.74, 2.45), cloth("#a75c2e"), 8, 0.06, torn=0.4); o.append(cloth_)
    o += [text("MARKET", 0.24, (0, -0.86, 2.02), mat=flat("#d0c7ae", name="mk", grime=0.4)), text("KEEP THE LAMP LIT", 0.115, (0, -0.86, 1.72), mat=MATS["mk"], font="BarlowCondensed-SemiBold")]
    o += [put("plastic_jerrycan", (-0.6, -0.95, 0), 20, grime=0.5), put("metal_jerrycan_green", (0.55, -0.95, 0), -15, rust=0.3, grime=0.4), rubble(26, 1.0, seed=5, size=(0.02, 0.08))]
    return o

@prop("halfway_deck")
def deck_pillar_3():
    o = column(1.3, 3.9, 3, False); rnd = random.Random(7)
    # The head has gone: a rough stump with bars.
    for i in range(16): o.append(kit.debris(1, 0.1, [broken()], (0.2, 0.36), 0.9, i, (rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45), 3.85 + rnd.uniform(-0.05, 0.12))))
    for i in range(16):
        a = i / 16 * 6.283; x, y = 0.52 * math.cos(a), 0.52 * math.sin(a); l = rnd.uniform(0.35, 0.95)
        o.append(kit.pipe([(x, y, 3.7), (x * 1.05, y * 1.05, 3.9 + l * 0.6), (x * 1.05 + rnd.uniform(-0.4, 0.4), y * 1.05 + rnd.uniform(-0.4, 0.4), 3.9 + l)], 0.014, rebar()))
    for z in (4.05, 4.2): o.append(kit.pipe([(0.55 * math.cos(a), 0.55 * math.sin(a), z + 0.03 * math.sin(a * 3)) for a in [i / 12 * 6.283 for i in range(10)]], 0.009, rebar()))
    o += [put("vintage_oil_lamp", (0.3, -1.0, 1.52), 0, 1.3), kit.box((0.6, 0.42, 0.03), (0.25, -0.86, 1.5), mat=board()), beam((0.05, -0.68, 1.3), (0.05, -1.02, 1.5), 0.03, mat=board()), beam((0.45, -0.68, 1.3), (0.45, -1.02, 1.5), 0.03, mat=board())] + bare((0.3, -1.0, 1.78), 0.04, "#ffb060")
    o += [paper(0.2, 0.26, (-0.42 + 0.21 * (i % 4), -0.66, 2.15 - 0.3 * (i // 4)), color=c, seed=20 + i, lines=0 if i % 3 else 2) for i, c in enumerate(("#9a958a", "#7d8683", "#a39470", "#8b8b86", "#a9a08a", "#8a7c66", "#90988f", "#9d9a92"))]
    o += [tarp([(-0.62, -0.72, 3.5), (0.5, -0.74, 3.62), (0.75, -1.9, 2.75), (-0.8, -1.8, 2.7)], 0.12, 0.04, seed=9, mat=cloth("#4f6a4e")), rod((0.75, -1.9, 0), (0.75, -1.9, 2.78), 0.022), rod((-0.8, -1.8, 0), (-0.8, -1.8, 2.74), 0.022)]
    o += [rubble(90, 1.35, seed=9), put("wooden_stool_01", (-0.4, -1.1, 0), 10, grime=0.4), put("brass_candleholders", (0.5, -0.85, 1.53), 0, 0.6)]
    return o


# ================================================================ the market

def posts(x, y0, y1, z0, z1, mat=None, r=0.03):
    """Four posts of a stall: front at y0 and z0, back at y1 and z1."""
    return [rod((sx * x + R.uniform(-0.03, 0.03), y, 0), (sx * x, y, z), r, mat or steel()) if mat is None else beam((sx * x, y, 0), (sx * x + R.uniform(-0.03, 0.03), y, z), r * 2.2, mat=mat) for sx in (-1, 1) for y, z in ((y0, z0), (y1, z1))]

def festoon(a, b, n=6, sag=0.1, seed=0, r=0.034):
    """Small bulbs on a cable."""
    a, b = Vector(a), Vector(b); o = [kit.cable(a, b, sag, 0.008, rubber())]
    for i in range(n): t = (i + 0.5) / n; p = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t) + 0.075)); o += bare(p, r, ("#ffcf94", "#ffb866", "#ffcf94", "#ffa64d")[(i + seed) % 4])
    return o

def awning(x, y0, y1, z0, z1, color, seed, sag=0.13, over=0.35, patches=(), stripe=None):
    c = cloth(color); w = cloth(stripe) if stripe else None
    o = [tarp([(-x - 0.12, y1 + 0.1, z1), (x + 0.12, y1 + 0.1, z1 + 0.03), (x + 0.16, y0 - over, z0), (-x - 0.16, y0 - over, z0 - 0.03)], sag, 0.05, 48, seed, c, ribs=3, stripes=(12, w) if stripe else None, patches=patches),
         hang(2 * x + 0.3, 0.24, (0, y0 - over, z0), c, seed, 0.03, torn=0.7, n=48)]
    if stripe:
        o[1].data.materials.append(w)
        for i, f in enumerate(o[1].data.polygons): f.material_index = int((i % 48) / 4) % 2
    return o

def counter(w=3.1, y=-0.72, d=0.72, z=0.86, front="boards", seed=0, color="#5a6f68"):
    o = [planks(w, d, (0, y, z), wood(), 4, 0.035, seed=seed)]
    if front == "boards": o += [planks(w * 0.98, z - 0.06, (0, y - d / 2 + 0.05, 0.42), wood(), 5, 0.022, seed=seed + 1, miss=0.12, rot=(90, 0, 0))]
    elif front == "tin": o += [sheets(w * 0.98, z - 0.05, (0, y - d / 2 + 0.05, 0), seed=seed, mats=[tin(), coat(color), rust()], ragged=0.03)]
    elif front == "cloth": o += [hang(w * 0.99, z - 0.1, (0, y - d / 2 + 0.02, z - 0.01), cloth(color), seed, 0.05, torn=0.15, n=60)]
    elif front == "crates": o += [put("wooden_crate_02", (-w / 2 + 0.45 + i * 0.62, y, 0.02), 90, 1, grime=0.45) for i in range(int(w / 0.62))] + [put("wooden_crate_01", (-w / 2 + 0.45 + i * 0.62, y, 0.47), 90, 0.95, grime=0.45) for i in range(int(w / 0.62))]
    o += [beam((sx * (w / 2 - 0.08), y + sy * (d / 2 - 0.08), 0), (sx * (w / 2 - 0.08), y + sy * (d / 2 - 0.08), z), 0.07, mat=board()) for sx in (-1, 1) for sy in (-1, 1)]
    return o

def tray(at, w=0.62, d=0.46, h=0.13, keys=(), n=16, turn=0, tilt=16, seed=0, size=(0.9, 1.3), mat=None):
    """A shallow box of goods that leans towards the buyer."""
    m = mat or board(); rnd = random.Random(seed)
    o = [kit.box((w, d, 0.015), mat=m), kit.box((w, 0.016, h), (0, -d / 2, 0), mat=m), kit.box((w, 0.016, h), (0, d / 2, 0), mat=m), kit.box((0.016, d, h), (-w / 2, 0, 0), mat=m), kit.box((0.016, d, h), (w / 2, 0, 0), mat=m)]
    goods = []
    for i in range(n):
        k = rnd.choice(list(keys)); g = put(k, (rnd.uniform(-0.44, 0.44) * w, rnd.uniform(-0.4, 0.4) * d, 0.02 + h * 0.25 * (i % 3)), rnd.uniform(0, 360), rnd.uniform(*size), (rnd.uniform(-60, 60), rnd.uniform(-60, 60))); goods.append(g)
    m4 = Matrix.Translation(at) @ Euler((math.radians(tilt), 0, math.radians(turn))).to_matrix().to_4x4()
    for x in o + goods: x.matrix_world = m4 @ x.matrix_basis
    return o + goods

def mushroom_keys():
    for i, (r, c) in enumerate(((0.05, "#a08d72"), (0.038, "#8d6f56"), (0.06, "#b3a58c"))):
        k = f"mushroom{i}"
        if k not in BANK: BANK[k] = kit.join([kit.lathe([(0.0, 0.075), (r * 0.5, 0.072), (r * 0.9, 0.055), (r, 0.04), (r * 0.7, 0.036), (0.012, 0.038)], seg=14, mat=flat(c, grime=0.25)), kit.cyl(0.013, 0.05, seg=8, mat=flat("#b8ad98", grime=0.2))])
    return ["mushroom0", "mushroom1", "mushroom2"]

def leaf(l, w, a0, a1, mat, turn=0, at=(0, 0, 0), cup=0.3, frill=0.012, seed=0, vein=True):
    """A leaf from its root at `at`: it leaves the ground at `a0` degrees and ends at `a1`."""
    a0, a1 = math.radians(a0), math.radians(a1); d = (a1 - a0) or 1e-3
    def fn(u, v):
        s = 2 * u - 1; half = w / 2 * (0.94 * math.sin(math.pi * min(1, v * 0.93 + 0.02)) ** 0.7 + 0.12 * (1 - v)); a = a0 + d * v
        up = cup * half * s * s + frill * math.sin(v * 17 + seed + 2 * s) * s * s; return Vector((l * (math.sin(a) - math.sin(a0)) / d - up * math.sin(a), half * s, -l * (math.cos(a) - math.cos(a0)) / d + up * math.cos(a)))
    o = [kit.grid(fn, 8, 9, 0.002, mat)] + ([kit.pipe([fn(0.5, t / 6) + Vector((0, 0, 0.003)) for t in range(6)], 0.0045, flat("#8f9a7c", name="vein", vary=0.1), seg=4)] if vein else [])
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z"); o = kit.join(o); o.data.transform(m); return o

def green(c): return flat(c, name="leaf" + c, vary=0.16, fade=0.85, grime=0.15)

def rosette(kind):
    """Models of what grows in the beds, about 0.4 m wide: cabbage_0 to cabbage_2, cabbage_cut, lettuce_0, lettuce_1."""
    if kind in BANK: return kind
    r = random.Random(kind); what, n = kind.split("_"); o = []
    ring = lambda count, l, w, a0, a1, colors, z=0.0, **k: [leaf(l * r.uniform(0.85, 1.12), w * r.uniform(0.88, 1.1), a0 + r.uniform(-9, 9), a1 + r.uniform(-14, 14), green(r.choice(colors)), 360 * (i + r.uniform(-0.22, 0.22)) / count, (0, 0, z), seed=r.uniform(0, 9), **k) for i in range(count)]
    if what == "cabbage":
        o += ring(8 if n != "cut" else 6, 0.23, 0.19, 30, -38, ("#3f5244", "#4a5f4c", "#56684a"), 0.01)
        if n == "cut": o += ring(4, 0.12, 0.13, 62, 10, ("#4a5f4c", "#5d7052"), 0.02) + [kit.cyl(0.026, 0.055, (0, 0, 0.02), (4, 5, 0), mat=flat("#a5a184", name="stump", grime=0.2))]
        else: o += ring(6, 0.18, 0.17, 62, -2, ("#566b50", "#62754f"), 0.03) + ring(5, 0.14, 0.14, 88, 66, ("#6c7f58", "#76875a"), 0.03, cup=0.7) + [kit.ball(0.058, (0, 0, 0.09), (1, 1, 0.9), green("#7f8f62"))] + ring(3, 0.085, 0.1, 25, -42, ("#7a8b5e",), 0.128, cup=0.2, frill=0.004)
    else: o += ring(8, 0.17, 0.13, 40, -10, ("#5f6f36", "#6b7a3c") if n == "0" else ("#5c3a37", "#6b4a3a"), 0.01, frill=0.028) + ring(7, 0.15, 0.11, 66, 30, ("#7a8844", "#6b7a3c") if n == "0" else ("#6b4238", "#77603f"), 0.02, frill=0.026) + ring(5, 0.11, 0.08, 84, 62, ("#8c9a55",), 0.03, frill=0.02, vein=False)
    BANK[kind] = kit.join(o); return kind

def crop(x0, x1, y, z, seed=0, kind="cabbage", step=0.29, size=1.0):
    """One row of a bed: three sizes, some heads cut, a gap now and then."""
    r = random.Random(seed); n = max(1, round((x1 - x0) / step)); out = []; gap = r.randrange(n); cut = {(gap + 2 + r.randrange(2)) % n, (gap + n - 2) % n} if n > 4 else set()
    for i in range(n + 1):
        if i == gap and n > 3: continue
        k = "cabbage_cut" if i in cut and kind == "cabbage" else f"{kind}_{r.randrange(3 if kind == 'cabbage' else 2)}"
        out.append(put(rosette(k), (x0 + (x1 - x0) * i / n + r.uniform(-0.03, 0.03), y + r.uniform(-0.035, 0.035), z - 0.01), r.uniform(0, 360), size * r.choice((0.62, 0.82, 0.95, 1.08)), (r.uniform(-7, 7), r.uniform(-7, 7))))
    return out

def beans(x0, x1, y, z, h=1.0, seed=0, step=0.24):
    """Beans on canes that lean on a line."""
    r = random.Random(seed); n = round((x1 - x0) / step); o = [kit.cable((x0 - 0.05, y - 0.06, z + h * 0.94), (x1 + 0.05, y - 0.06, z + h * 0.94), 0.02, 0.006, rope())]
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n; top = (x + r.uniform(-0.04, 0.04), y - 0.07, z + h * r.uniform(0.96, 1.1)); o.append(rod((x, y + 0.03, z), top, 0.008, board())); high = r.uniform(0.55, 1.0) * h
        for j in range(int(high / 0.055)):
            f = j * 0.055 / h; at = (x + (top[0] - x) * f, y + 0.03 - 0.1 * f, z + 0.03 + j * 0.055); o.append(leaf(r.uniform(0.09, 0.14), r.uniform(0.08, 0.12), r.uniform(5, 40), r.uniform(-70, -20), green(r.choice(("#465a35", "#52663b", "#5e6f41", "#6d6f3f"))), j * 137 + r.uniform(-25, 25), at, vein=False))
            if j > 3 and r.random() < 0.3: a = r.uniform(3.6, 5.8); q = Vector(at) + Vector((0.05 * math.cos(a), 0.05 * math.sin(a), -0.01)); o.append(kit.pipe([q, q + Vector((0.01, -0.01, -0.06)), q + Vector((0.025, -0.012, -0.12))], 0.007, green("#7d8a4c"), seg=4))
    return o

def cabbage():
    """A head as it lies in a crate: closed, its leaves wrapped round it."""
    if "cabbage" not in BANK:
        r = random.Random(8); BANK["cabbage"] = kit.join([kit.ball(0.082, (0, 0, 0.082), (1, 1, 0.92), green("#75865a"))] + [leaf(0.21, 0.17, 78, 128 + r.uniform(-14, 10), green(r.choice(("#566b50", "#62754f", "#6c7f58"))), 60 * i + r.uniform(-12, 12), (0.062 * math.cos(math.radians(60 * i)), 0.062 * math.sin(math.radians(60 * i)), 0.0), cup=0.5, frill=0.006, seed=i) for i in range(6)])
    return "cabbage"

def bottle(at, h=0.24, r=0.035, color="#4f6b57", cap="#8a3f33"):
    return kit.join([kit.lathe([(0, 0), (r, 0.0), (r, h * 0.62), (r * 0.35, h * 0.8), (r * 0.35, h * 0.95)], seg=12, mat=flat(color, grime=0.3)), kit.cyl(r * 0.42, h * 0.07, (0, 0, h * 0.93), seg=10, mat=flat(cap))]) if at is None else _at(bottle(None, h, r, color, cap), at)

def _at(o, at, turn=0): o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")); return o

def bowls(at, n=5, r=0.075, color="#8c8f86"):
    return [kit.lathe([(r * 0.45, 0), (r * 0.8, 0.02), (r, 0.055), (r * 0.93, 0.055), (r * 0.7, 0.02), (0, 0.012)], (at[0] + R.uniform(-0.005, 0.005), at[1], at[2] + i * 0.022), seg=18, mat=flat(color, grime=0.3)) for i in range(n)]

def cauldron(at, r=0.2, h=0.24, soup="#6b4a25", mat=None):
    x, y, z = at; m = mat or iron()
    return [kit.lathe([(r * 0.7, 0), (r * 0.98, 0.05), (r, h), (r * 1.06, h + 0.01), (r * 0.94, h + 0.004), (r * 0.92, h * 0.72), (0, h * 0.72)], at, seg=28, mat=m), kit.cyl(r * 0.92, 0.01, (x, y, z + h * 0.76), mat=flat(soup, vary=0.4)),
            *[kit.pipe([(x + s * r, y - 0.04, z + h * 0.8), (x + s * (r + 0.05), y, z + h * 0.82), (x + s * r, y + 0.04, z + h * 0.8)], 0.009, m) for s in (-1, 1)]]

def hooks(z, x0, x1, y, keys, seed=0, step=0.22):
    """Things that hang in a row from a bar."""
    rnd = random.Random(seed); o = [rod((x0 - 0.1, y, z), (x1 + 0.1, y, z), 0.014)]; x = x0
    while x <= x1:
        k = rnd.choice(keys); g = put(k, (x, y, z), 0, 1); h = BANK[k].dimensions.z if BANK[k].dimensions.z else 0.3
        g.location.z = z - 0.05 - h; g.rotation_euler.z = rnd.uniform(-0.3, 0.3); o += [g, rod((x, y, z), (x, y, z - 0.06), 0.004)]; x += step * rnd.uniform(0.85, 1.25)
    return o

def sign(s, w, h, at, color="#43524c", ink="#c9c0a6", size=None, turn=0, font="SairaStencilOne-Regular", mat=None):
    o = kit.join([kit.box((w, 0.025, h), (0, 0, -h / 2), bevel=0.004, mat=mat or coat(color, wear=0.7)), text(s, size or h * 0.62, (0, -0.016, 0), mat=flat(ink, grime=0.45, wet=0.3), font=font)]); return _at(o, at, turn)

def coat_shape(color, h=0.95, w=0.5, seed=0, hood=False):
    """A coat on a hanger: `at` is the hook."""
    def fn(u, v):
        a = u * 2 * math.pi; f = 1 - v; k = w / 2 * (0.62 + 0.38 * min(1, f * 5)) * (1 + 0.22 * f); d = 0.10 * (0.6 + 0.5 * f)
        r = 1 + 0.10 * kit.noise3(math.cos(a) * 2 + seed, math.sin(a) * 2, f * 2) + 0.05 * math.sin(a * 9 + seed) * f
        return k * math.cos(a) * r, d * math.sin(a) * r, -0.08 - h * f - 0.10 * abs(math.cos(a)) * (1 - min(1, f * 6))
    body = kit.grid(fn, 40, 18, 0.006, cloth(color)); arms = []
    for s in (-1, 1): arms.append(kit.pipe([(s * w * 0.32, 0, -0.15), (s * w * 0.5, 0.0, -0.38), (s * w * 0.52, -0.02, -0.72)], 0.055, cloth(color)))
    return kit.join([body, *arms, kit.pipe([(-0.18, 0, -0.1), (0, 0, -0.04), (0.18, 0, -0.1)], 0.006, steel()), rod((0, 0, -0.04), (0, 0, 0.02), 0.005)])

def screen(at, w=0.36, h=0.28, color="#7dffb0", turn=0, seed=0):
    """A monitor that still shows something."""
    o = [kit.box((w + 0.07, 0.3, h + 0.07), (0, 0.15, 0), bevel=0.025, mat=flat("#6f6d62", grime=0.5)), kit.box((w, 0.012, h), (0, -0.002, 0.035), bevel=0.02, mat=flat("#0f1a15", vary=0))]; rnd = random.Random(seed)
    for i in range(7): o.append(kit.box((w * rnd.uniform(0.2, 0.8), 0.004, 0.012), (-w * 0.05, -0.01, 0.06 + i * (h - 0.05) / 7), bevel=0, mat=flat(color, glow=0.9)))
    return _at(kit.join(o), at, turn)

def field_radio(at, size, turn=0):
    """A radio in a metal case with a handle, `size` wide, its face to the front."""
    case, face, pale, dark = coat("#3a4229", rust=0.1), flat("#1f211c", grime=0.3), flat("#b9b094", grime=0.35), rubber(); o = [kit.box((0.42, 0.18, 0.19), (0, 0, 0.01), bevel=0.02, mat=case), kit.box((0.37, 0.01, 0.145), (0, -0.09, 0.032), bevel=0.008, mat=face)]
    o += [kit.box((0.135, 0.006, 0.006), (-0.1, -0.096, 0.05 + i * 0.014), bevel=0.001, mat=steel()) for i in range(8)] + [kit.cyl(r, 0.012, (x, -0.092, z), (90, 0, 0), mat=m, seg=20) for r, x, z, m in ((0.034, 0.035, 0.12, pale), (0.013, 0.1, 0.06, dark), (0.013, 0.14, 0.06, dark), (0.009, 0.035, 0.058, pale))]
    o += [kit.box((0.003, 0.004, 0.028), (0.035, -0.105, 0.12), (0, 35, 0), 0, face), kit.box((0.075, 0.006, 0.026), (0.122, -0.094, 0.115), bevel=0.002, mat=pale), kit.box((0.075, 0.05, 0.002), (-0.09, -0.02, 0.2), (0, 0, 6), 0, pale), kit.cyl(0.024, 0.012, (0.12, -0.03, 0.198), mat=pale, seg=18)]
    o += [kit.pipe([(-0.11, 0.02, 0.198), (-0.105, 0.02, 0.232), (0.05, 0.02, 0.232), (0.055, 0.02, 0.198)], 0.007, dark)] + [kit.box((0.004, 0.012, 0.09), (0.211, y, 0.06), bevel=0, mat=face) for y in (-0.045, -0.015, 0.015, 0.045)]
    o = kit.join(o); o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size / 0.42, 4)); return o

def stall_frame(color, seed, patches=(), wood_=False, z0=2.25, z1=2.62, stripe=None):
    return posts(1.58, -1.12, 1.25, z0 - 0.1, z1 - 0.1, board() if wood_ else None) + awning(1.58, -1.12, 1.25, z0, z1, color, seed, patches=patches, stripe=stripe) + festoon((-1.62, -1.5, z0 - 0.2), (1.62, -1.5, z0 - 0.2), 6, 0.12, seed) + [rod((-1.6, 1.25, z1 - 0.18), (1.6, 1.25, z1 - 0.18), 0.02), rod((-1.6, -1.12, z0 - 0.15), (1.6, -1.12, z0 - 0.15), 0.02)]

def lamp_at(x, y, z, top=2.45, color="#4b5a52"): return shade((x, y, z + 0.04), 0.13, color, top - z - 0.04)

def shelf(y=1.05, w=3.0, d=0.42, levels=(0.35, 0.95), seed=0):
    return [planks(w, d, (0, y, z), wood(), 2, 0.03, seed=seed + i) for i, z in enumerate(levels)] + [beam((sx * w / 2, y + sy * d * 0.45, 0), (sx * w / 2, y + sy * d * 0.45, 1.55), 0.05, mat=board()) for sx in (-1, 0, 1) for sy in (-1, 1)]

M = "halfway_market"

@prop(M)
def stall_1():
    veg = [model("yellow_onion"), model("sweet_potato", fade=0.8), model("food_ginger_01", fade=0.8)]; apple = [model("food_apple_01", fade=0.7)]; mush = mushroom_keys()
    o = stall_frame("#4f6a4e", 1, (("sack", 0.3, 0.46, 0.46, 0.36, 8, "#8f7f5e"), ("tarp", 0.63, 0.7, 0.25, 0.2, -14, "#4a5660"), ("tarp", 0.8, 0.27, 0.13, 0.11, 21, "#6d675a")), True, stripe="#a19c8e") + counter(front="crates", seed=1) + shelf(seed=2)
    o += tray((-1.15, -0.78, 0.92), keys=veg[:1], n=34, seed=1) + tray((-0.45, -0.78, 0.92), keys=veg[1:2], n=30, seed=2, size=(1.2, 1.8)) + tray((0.25, -0.78, 0.92), keys=mush, n=40, seed=3, size=(1, 1.5)) + tray((0.95, -0.78, 0.92), keys=[cabbage()], n=9, seed=4, size=(0.9, 1.15))
    o += [put("scale2", (1.38, -0.62, 0.9), 0, size=0.32, grime=0.5, fade=0.7)] + tray((-1.0, 1.0, 1.0), keys=apple, n=22, seed=5, tilt=8) + tray((0.0, 1.0, 1.0), keys=mush, n=40, seed=6, tilt=8, size=(1, 1.4)) + tray((1.0, 1.0, 1.0), keys=veg[:1], n=30, seed=7, tilt=8)
    o += [put("sack", (-1.25, 0.55, 0), 20, size=0.75, grime=0.4), put("potato", (-1.35, -1.38, 0), 0, size=0.55, grime=0.3), put("potato", (-0.85, -1.42, 0), 70, size=0.5, grime=0.3), put("wicker_basket_02", (0.9, -1.4, 0), 20), put("wicker_basket_01", (1.35, -1.36, 0), 80)]
    o += [put(R.choice(veg[:2]), (0.9 + R.uniform(-0.12, 0.12), -1.4 + R.uniform(-0.1, 0.1), 0.15), R.uniform(0, 360), 1.3) for _ in range(12)]
    for i in range(7):
        x = -1.35 + i * 0.4; o += [rod((x, -0.98, 2.2), (x, -0.98, 1.98), 0.004, rope())] + [put("yellow_onion", (x + R.uniform(-0.03, 0.03), -0.98 + R.uniform(-0.03, 0.03), 1.92 - 0.07 * j), R.uniform(0, 360), 0.95) for j in range(5)] if i % 2 == 0 else [hang(0.16, 0.36, (x, -0.98, 2.18), flat("#5e6b3f", grime=0.3), i, 0.04, torn=1.5, n=8)]
    return o + lamp_at(0.4, -0.3, 2.0, 2.24) + [sign("FRESH", 0.75, 0.24, (-0.95, -1.5, 2.02), "#5a4a35", size=0.17), paper(0.2, 0.15, (0.25, -1.1, 0.72), lines=1, seed=2)]

@prop(M)
def stall_2():
    tools = [model(k, grime=0.4, rust=0.35) for k in ("adjustable_wrench", "pipe_wrench", "hatchet", "cross_pein_hammer", "pliers", "crowbar_01", "machete", "ratchet_wrench")]; big = [model(k, grime=0.4, rust=0.3) for k in ("bolt_cutters_01", "sledgehammer_01", "wooden_axe")]
    o = posts(1.58, -1.12, 1.25, 2.25, 2.6) + counter(front="tin", seed=4, color="#7d4a35") + festoon((-1.6, -1.42, 2.12), (1.6, -1.42, 2.12), 6, 0.12, 4) + shelf(seed=5, levels=(0.3, 0.8))
    o += [_at(sheets(3.5, 2.75, (0, 0, 0), (-82, 0, 0), seed=9, mats=[tin(), coat("#48636b"), rust()]), (0, -1.45, 2.28)), put("old_tyre", (-0.9, 0.3, 2.5), 0, 1, (90, 0))]
    # A sheet of wire behind the keeper, full of tools.
    o += [rod((-1.5 + i * 0.15, 0.82, 1.05), (-1.5 + i * 0.15, 0.82, 2.35), 0.004) for i in range(21)] + [rod((-1.5, 0.82, 1.05 + i * 0.13), (1.5, 0.82, 1.05 + i * 0.13), 0.004) for i in range(11)]
    rnd = random.Random(3)
    for i in range(24): k = rnd.choice(tools); g = put(k, (-1.4 + (i % 12) * 0.25, 0.78, 1.72 if i < 12 else 1.12), 0, 1.15, (0, rnd.uniform(-14, 14))); o.append(g)
    o += hooks(2.18, -1.45, -0.2, -1.12, tools, 6, 0.24) + [put(k, (0.45 + i * 0.35, -1.12, 1.15), 90, 0.95, (0, 4)) for i, k in enumerate(big)]
    for i, (k, x, y, t) in enumerate((("bench_vice_01", -1.2, -0.75, 200), ("circuit_board", -0.62, -0.72, 20), ("Drill_01", -0.2, -0.85, 60), ("metal_toolbox", 0.35, -0.68, 190), ("vintage_hand_drill", 0.8, -0.8, 40), ("retro_multimeter", 1.2, -0.75, 175))): o.append(put(k, (x, y, 0.895), t, 1, grime=0.45, rust=0.2))
    o += [put(R.choice(tools), (R.uniform(-1.4, 1.4), -0.95 + R.uniform(-0.05, 0.12), 0.93), R.uniform(0, 360), 1, (90, 0)) for _ in range(9)]
    o += [put("rusted_wheel_rim_01", (-1.35, -1.32, 0), 10, 1, (14, 0)), put("rusted_wheel_rim_02", (-0.95, -1.38, 0), -20, 1, (18, 0)), put("metal_tool_chest", (1.15, -1.45, 0), 186, 0.85, grime=0.5), put("battery", (0.35, -1.4, 0), 12, size=0.22, axis=2, grime=0.5), put("battery", (0.7, -1.42, 0), -20)]
    o += [put(k, (x, 1.05, z), t, 1, grime=0.5, rust=0.3) for k, x, z, t in (("old_drill_press", -1.1, 0.33, 180), ("rusted_wheel_rim_01", -0.4, 0.84, 90), ("metal_toolbox", 0.4, 0.33, 180), ("oil_tin", 0.95, 0.84, 170), ("small_oil_can_01", 1.25, 0.84, 120))]
    return o + lamp_at(-0.5, -0.4, 2.05, 2.4, "#7a3b30") + [sign("PARTS & IRON", 1.25, 0.25, (0.0, -1.5, 2.12), "#6b3527", size=0.16)]

@prop(M)
def stall_3():
    o = stall_frame("#8a3f33", 3, stripe="#a38f6a") + counter(front="cloth", seed=7, color="#33514f") + shelf(seed=8, levels=(0.4, 0.95, 1.45))
    cs = ["#4a5563", "#6d5a3c", "#5c3a35", "#3e4a3b", "#77705e", "#2f3b48", "#80603a", "#4d4552"]
    o += [rod((-1.55, -0.98, 2.12), (1.55, -0.98, 2.12), 0.016)]
    for i in range(8):
        k = f"coat{i}"
        if k not in BANK: BANK[k] = coat_shape(cs[i], 0.72 + 0.12 * (i % 3), 0.42, i)
        o.append(put(k, (-1.4 + i * 0.23 + (0.9 if i > 3 else 0), -0.98, 2.1), 70 + R.uniform(-14, 14)))
    o += [put("jacket", (0.08, -0.96, 1.25), 178, size=0.8, grime=0.4)]
    for i in range(10): c = CLOTHS[i % 8]; o += [kit.box((0.36, 0.28, 0.05), (-1.3 + (i % 5) * 0.42, -0.66, 0.9 + 0.055 * (i // 5) + 0.05 * j), (0, 0, R.uniform(-6, 6)), 0.022, cloth(cs[(i + j) % 8] if j else c)) for j in range(2)]
    for lv, z in enumerate((0.43, 0.98, 1.48)):
        for i in range(6): o += [kit.box((0.4, 0.32, 0.06), (-1.25 + i * 0.5, 1.05, z + 0.062 * j), (0, 0, R.uniform(-5, 5)), 0.026, cloth(R.choice(cs + list(CLOTHS)))) for j in range(R.randint(2, 5 if lv < 2 else 3))]
    o += [put("rubber_boots", (-1.0, -1.35, 0), 4, grime=0.5), put("rubber_boots", (0.1, -1.4, 0), 182), put("fishermans_hat", (0.95, -0.72, 0.9), 40), put("garden_gloves_01", (1.32, -0.75, 0.9), 0), put("old_gas_mask", (1.72, -1.05, 0.95), 10, 0.9, grime=0.3), put("life_jacket", (-1.7, -0.6, 1.0), 88, 0.8, grime=0.4, fade=0.7)]
    return o + lamp_at(0.7, -0.3, 2.1, 2.26) + [sign("COATS", 0.7, 0.22, (-1.0, -1.5, 2.05), "#3a4b57", size=0.16)]

@prop(M)
def stall_4():
    o = posts(1.58, -1.12, 1.25, 2.25, 2.6, board()) + counter(front="tin", seed=11, color="#8a6a2c") + festoon((-1.6, -1.42, 2.12), (1.6, -1.42, 2.12), 6, 0.12, 11) + shelf(seed=12)
    o += [_at(sheets(2.0, 2.75, (0, 0, 0), (-82, 0, 0), seed=19, mats=[tin(), rust()]), (-0.75, -1.45, 2.28)), tarp([(0.15, 1.35, 2.66), (1.75, 1.35, 2.64), (1.78, -1.5, 2.2), (0.12, -1.5, 2.26)], 0.12, 0.05, seed=6, mat=cloth("#a75c2e"), ribs=2, patches=(("tear", 0.27, 0.5, 0.62, 80),)), hang(1.65, 0.3, (0.95, -1.5, 2.22), cloth("#a75c2e"), 3, 0.03, torn=0.5, n=30)]
    # The kitchen: a steel plate over burners, two pots and a chimney.
    o += [kit.box((1.15, 0.62, 0.05), (0.72, -0.62, 0.9), mat=iron()), kit.box((0.5, 0.03, 0.18), (0.8, -1.06, 0.5), mat=flat("#ff8a35", glow=1.0)), kit.box((0.58, 0.02, 0.26), (0.8, -1.045, 0.46), mat=iron())]
    o += cauldron((0.75, -0.6, 0.95), 0.24, 0.26, "#7a5426") + cauldron((0.28, -0.52, 0.95), 0.16, 0.2, "#59381f") + cauldron((-0.1, -0.65, 0.9), 0.19, 0.24, "#6b5a2c", flat("#7a7d7c", 0.7, grime=0.4)) + [kit.box((0.3, 0.03, 0.02), (0.75, -0.6, 1.21), (0, 0, 35), mat=board()), rod((0.9, -0.55, 1.12), (1.15, -0.5, 1.5), 0.009)]
    o += [kit.pipe([(1.25, -0.4, 0.95), (1.25, -0.4, 2.1), (1.25, -0.1, 2.35), (1.25, 0.0, 3.0)], 0.06, rust(), False), kit.cyl(0.11, 0.05, (1.25, 0.0, 3.03), r2=0.03, mat=rust())]
    for i in range(5): o += bowls((-1.35 + i * 0.19, -0.62 + 0.12 * (i % 2), 0.9), R.randint(3, 7), color=R.choice(("#8c8f86", "#6d8089", "#a3967c")))
    o += [put("brass_pan_01", (-1.05, -0.92, 0.9), 20), put("vintage_electric_kettle", (-0.42, -0.5, 0.9), 30, grime=0.4), *[bottle((-0.62 + 0.09 * i, -0.86, 0.9), 0.22, 0.028, c) for i, c in enumerate(("#6b3b22", "#4f6b57", "#8a7c4a"))]]
    o += [put(k, (x, -1.62, 0), t, 1, grime=0.5) for k, x, t in (("metal_stool_01", -1.1, 0), ("wooden_stool_01", -0.35, 20), ("metal_stool_01", 0.3, 50))]
    pans = [model("brass_pan_01"), model("brass_pot_02"), model("pot_enamel_01")]
    for i in range(6): o += [put(pans[i % 3], (-1.4 + i * 0.27, 0.88, 1.85), 90, 0.9, (90, 0))]
    o += [rod((-1.55, 0.9, 2.1), (0.4, 0.9, 2.1), 0.014)] + [put("russian_food_cans_01", (-1.3 + 0.2 * i, 1.05, 0.98), R.uniform(0, 360), 1.2) for i in range(6)] + [put("sack", (0.9, 1.0, 0.38), 20, size=0.75), put("brass_pot_01", (0.3, 1.05, 0.98), 0), put("metal_jug", (0.7, 1.05, 0.98), 10), put("plastic_jerrycan", (-0.9, 1.05, 0.38), 80, grime=0.4), put("small_lpg_tank", (1.75, 0.2, 0), 0, grime=0.5)]
    o += [hang(0.3, 0.34, (-1.3 + 0.36 * i, -1.5, 2.16), cloth(c), i, 0.02, n=10) for i, c in enumerate(("#8a3f33", "#a19c8e", "#8a3f33"))]
    return o + lamp_at(-0.7, -0.3, 2.05, 2.4) + [sign("HOT FOOD", 0.9, 0.24, (0.95, -1.56, 1.98), "#7a2f22", size=0.17)]

@prop(M)
def stall_5():
    o = stall_frame("#3f5f7d", 5, (("pool", 0.5, 0.45, 0.19, 0.31),)) + counter(front="boards", seed=15) + shelf(seed=16, levels=(0.35, 0.85, 1.35))
    o += [screen((-0.95, -0.72, 0.9), turn=8, seed=1), screen((-0.35, -0.6, 0.9), 0.26, 0.2, "#ffb45a", -12, 2), field_radio((0.25, -0.72, 0.9), 0.42, -8), put("vintage_radio_transceiver", (0.95, -0.66, 0.9), 175, 0.95, grime=0.3)]
    o += [put(k, (x, y, 0.9), t, s) for k, x, y, t, s in (("cassette_player", 0.0, -0.98, 100, 1.0), ("portable_cassette_player", 0.55, -0.98, 30, 1.1), ("Camera_01", 1.4, -0.9, 200, 1), ("circuit_board", -0.55, -0.98, 15, 0.7), ("circuit_board", -1.35, -0.95, 60, 0.6))]
    o += [put(k, (x, 1.05, z), t, s, grime=0.45) for k, x, z, t, s in (("Television_01", -1.1, 0.88, 185, 1), ("television_02", -0.4, 0.88, 170, 1), ("boombox", 0.4, 0.88, 180, 0.9), ("vintage_radio_transceiver", 1.15, 0.88, 180, 1), ("classic_laptop", -1.1, 1.38, 180, 0.8), ("vintage_telephone_wall_clock", -0.4, 1.38, 180, 0.8), ("retro_multimeter", 0.15, 1.38, 180, 1), ("cassette_player", 0.6, 1.38, 180, 1.2), ("vintage_microscope", 1.1, 1.38, 160, 1))]
    o += [put("battery", (-1.3 + i * 0.36, 1.05, 0.38), 0) for i in range(8)] + [put("battery", (-1.25 + i * 0.38, -1.36, 0), R.uniform(-8, 8)) for i in range(4)] + [put("battery", (-1.1 + i * 0.38, -1.36, 0.22), R.uniform(-8, 8)) for i in range(2)]
    for i in range(6):
        c = R.choice(("#33322f", "#7a3b30", "#8a7430", "#3f5f7d")); x = -1.4 + i * 0.5; o += [kit.pipe([(x + 0.12 * math.cos(a), -1.1 + 0.03 * math.sin(a * 5), 1.93 + 0.14 * math.sin(a)) for a in [j / 12 * 6.6 + k * 0.1 for j in range(14)]], 0.012, flat(c)) for k in range(3)]
    o += [put("ClassicConsole_01", (0.95, -1.5, 0), 180, 0.55, grime=0.5), rod((1.7, 1.2, 2.5), (1.75, 1.25, 4.1), 0.012)] + [rod((1.35, 1.25, 3.2 + 0.2 * i), (2.15, 1.25, 3.2 + 0.2 * i), 0.007) for i in range(4)]
    return o + lamp_at(0.2, -0.3, 2.05, 2.24, "#6d7168") + [sign("SIGNAL - CHARGE - REPAIR", 1.9, 0.24, (0.1, -1.52, 2.05), "#2f4454", size=0.145)]

@prop(M)
def stall_6():
    o = stall_frame("#a88a3e", 6, (("tarp", 0.74, 0.3, 0.44, 0.3, 5, "#59604f"), ("sack", 0.2, 0.66, 0.17, 0.14, -12, "#7d6d4c")), True) + counter(front="cloth", seed=21, color="#5a4a63") + shelf(seed=22, levels=(0.35, 0.95))
    cs = ("#6b3b22", "#3f5b4b", "#8a7c4a", "#4b5d73", "#7d8a86", "#5b2c2c")
    o += [bottle((-1.42 + 0.085 * (i % 17), -0.55 - 0.09 * (i // 17), 0.895), R.uniform(0.16, 0.3), R.uniform(0.024, 0.04), R.choice(cs), R.choice(("#8a3f33", "#33322f", "#a19c8e"))) for i in range(34)]
    o += [put(k, (x, -0.92, 0.895), t, s) for k, x, t, s in (("medical_box", 0.3, 8, 0.9), ("brass_blowtorch", 0.78, 30, 1), ("chemistry_set", -0.6, 0, 0.75), ("cleaner_tin_01", 1.0, 0, 1), ("lubricant_spray", 1.15, 0, 1), ("vintage_oil_lamp", 1.4, 0, 0.62))]
    o += [put(k, (x, -1.42, 0), t, 1, rust=0.25, grime=0.45) for k, x, t in (("metal_jerrycan", -1.35, 20), ("metal_jerrycan_green", -0.98, -8), ("metal_jerrycan", -0.62, 14), ("propane_tank", 0.55, 0), ("propane_tank", 0.95, 40), ("small_lpg_tank", 1.4, 10))] + [put("plastic_jerrycan", (-0.1, -1.4, 0), 60, grime=0.5)]
    o += [put(R.choice(("metal_jerrycan", "metal_jerrycan_green", "plastic_jerrycan")), (-1.25 + i * 0.4, 1.05, 0.38), 90 + R.uniform(-9, 9)) for i in range(7)] + [bottle((-1.4 + 0.11 * i, 1.0 + 0.1 * (i % 2), 0.98), R.uniform(0.2, 0.34), R.uniform(0.03, 0.05), R.choice(cs)) for i in range(26)]
    lamps = [model("Lantern_01", grime=0.3), model("wooden_lantern_01", grime=0.3)]
    for i in range(6): x = -1.4 + i * 0.52; k = lamps[i % 2]; o += [put(k, (x, -1.1, 1.72 if i % 2 == 0 else 1.55), R.uniform(0, 90), 0.95), rod((x, -1.1, 2.2), (x, -1.1, 2.0), 0.005, rope())]
    return o + bare((-0.3, -0.4, 2.0), 0.055, "#ffb060") + [rod((-0.3, -0.4, 2.1), (-0.3, -0.4, 2.23), 0.007, rubber())] + bare((1.12, -1.1, 1.75), 0.03, "#ffb060") + [sign("OIL  WATER  CURES", 1.5, 0.24, (0.0, -1.52, 2.05), "#54452c", size=0.155)]

@prop(M)
def exchange_counter():
    o = [planks(4.2, 0.8, (0, -0.8, 0.98), wood(), 4, 0.05, seed=31), sheets(4.2, 0.95, (0, -1.12, 0), seed=32, mats=[coat("#3d5148"), coat("#3d5148"), tin()], ragged=0.0), beam((-2.12, -1.18, 0.97), (2.12, -1.18, 0.97), 0.06, 0.07, mat=iron())]
    o += [kit.box((0.09, 0.09, 2.55), (x, y, 0), mat=iron()) for x, y in ((-2.1, -1.1), (2.1, -1.1), (-2.1, 1.35), (2.1, 1.35), (-0.55, -1.1), (0.75, -1.1))]
    # The cage, with two hatches.
    for x0, x1 in ((-2.1, -0.55), (0.75, 2.1)):
        o += [rod((x0 + (x1 - x0) * i / 12, -1.1, 1.32 if i in (4, 5, 6, 7) else 1.02), (x0 + (x1 - x0) * i / 12, -1.1, 2.3), 0.007) for i in range(13)] + [rod((x0, -1.1, z), (x1, -1.1, z), 0.008) for z in (1.32, 1.65, 1.98, 2.3)]
    o += [sheets(4.3, 2.4, (0, 1.4, 0), seed=33, mats=[tin(), coat("#3d5148"), rust()]), sheets(2.4, 2.35, (-2.15, 0.15, 0), (0, 0, 90), seed=34, mats=[coat("#3d5148"), tin()])]
    o += [_at(sheets(4.7, 2.95, (0, 0, 0), (-84, 0, 0), seed=35, mats=[tin(), rust(), coat("#48636b")]), (0, -1.45, 2.5))]
    o += [put("scale", (0.1, -0.85, 1.03), 180, size=0.95, axis=0, grime=0.2, fade=0.8), put("CashRegister_01", (1.35, -0.62, 1.03), 180, 0.8, grime=0.4), put("binder_notebook", (-1.2, -0.82, 1.03), 10, 0.8), put("desk_lamp_arm_01", (1.8, -0.6, 1.03), 200, 0.8)] + [kit.cyl(0.011, 0.055, (-0.55 + 0.032 * (i % 14), -1.0 - 0.032 * (i // 14), 1.03), seg=10, bevel=0.002, mat=flat(("#a4722f", "#6f7f86")[i % 5 == 0], 0.7, grime=0.2)) for i in range(28)]
    # The clerk's desk and the safe behind.
    o += [put("drawer_cabinet", (-1.2, 1.05, 0), 180, 0.95, grime=0.45), kit.box((0.8, 0.62, 1.05), (0.3, 1.0, 0), bevel=0.02, mat=coat("#4a4f48")), kit.box((0.7, 0.02, 0.9), (0.3, 0.68, 0.08), bevel=0.01, mat=coat("#5c625a")), kit.cyl(0.09, 0.03, (0.42, 0.67, 0.6), (90, 0, 0), mat=iron()), put("book_encyclopedia_set_01", (0.3, 1.0, 1.05), 180, 0.9), put("wall_clock", (0.9, 1.34, 1.75), 0, 1.2)]
    o += [paper(0.3, 0.4, (-0.3 + i * 0.36, 1.33, 1.75 + 0.05 * (i % 2)), seed=40 + i, lines=6) for i in range(3)] + [put("wooden_stool_01", (-0.4, 0.1, 0), 10), put("ammo_box", (1.75, 1.0, 0), 0, 1.2), put("old_military_crate", (1.4, 0.95, 0), 0, 0.6, grime=0.5)]
    o += lamp_at(-0.8, -0.1, 2.15, 2.6) + [sign("ASSAY  EXCHANGE", 2.6, 0.42, (0.1, -1.52, 2.62), "#2f3f39", "#d3b36a", 0.27), paper(0.34, 0.46, (-1.3, -1.19, 0.62), seed=44, head="RATES", lines=6), paper(0.3, 0.3, (1.5, -1.19, 0.65), seed=45, lines=4)]
    return o + [kit.box((0.05, 0.03, 0.9), (1.05, -1.21, 0.05), bevel=0.004, mat=iron())]

@prop(M)
def notice_board():
    o = [beam((x, 0.08, 0), (x, 0.08, 2.35), 0.1, mat=board()) for x in (-1.1, 1.1)] + [planks(2.4, 1.25, (0, 0, 1.4), ply(), 6, 0.03, seed=41, rot=(90, 0, 0))]
    o += [_at(sheets(2.7, 0.7, (0, 0, 0), (-72, 0, 0), seed=42, mats=[tin(), rust()]), (0, -0.42, 2.3))]
    cols = ("#a9a08a", "#94835a", "#a3a49a", "#8c7f6b", "#b0a894", "#7f8a86", "#a08468"); rnd = random.Random(5)
    for i in range(23): x, z = -1.0 + (i % 8) * 0.285 + rnd.uniform(-0.05, 0.05), 1.82 - 0.36 * (i // 8) + rnd.uniform(-0.06, 0.06); o.append(paper(rnd.uniform(0.18, 0.3), rnd.uniform(0.22, 0.38), (x, -0.022 - 0.002 * i, z), color=rnd.choice(cols), seed=i, lines=rnd.randint(2, 7), head=rnd.choice((None, None, "LOST", "WORK", "SEEN?", "TRADE"))))
    o += [sign("WORK", 0.62, 0.2, (-0.7, -0.06, 2.16), "#5b3a2a", size=0.15)] + shade((0, -0.45, 2.42), 0.12) + [kit.pipe([(0, 0.05, 2.35), (0, -0.2, 2.72), (0, -0.45, 2.57)], 0.014, steel())]
    return o + [put("wooden_crate_01", (0.75, -0.1, 0), 4, grime=0.4), put("wooden_bucket_01", (-0.75, -0.05, 0), 0, 0.8), rubble(12, 0.9, seed=43, size=(0.01, 0.04))]

@prop(M)
def cooking_stove():
    # Half a drum on bricks for a firebox, a plate, pots and a chimney.
    o = []
    for z in range(5): o += [kit.box((0.235, 0.112, 0.068), (-0.86 + 0.245 * i + (0.12 if z % 2 else 0), y, z * 0.074), (0, 0, R.uniform(-2, 2)), 0.006, tex("brick", "red_brick", 1.2, (0.7, 0.6, 0.56), grime=0.6, soot=0.4)) for i in range(7 if z % 2 else 8) for y in (-0.38, 0.38) if not (y < 0 and 1 <= i <= 3 and z < 4)]
    o += [kit.box((0.1, 0.72, 0.36), (x, 0, 0), mat=MATS["brick"]) for x in (-0.9, 0.9)]
    o += [kit.box((1.9, 0.95, 0.045), (0, 0, 0.37), bevel=0.008, mat=iron()), kit.box((0.75, 0.5, 0.06), (-0.4, -0.05, 0.0), bevel=0.02, mat=flat("#ff7a2a", glow=1.0)), *[kit.cyl(0.05, 0.55, (-0.68 + 0.17 * i, -0.4, 0.07), (78, 0, R.uniform(-30, 30)), mat=flat("#2a1d16", soot=0.4)) for i in range(4)]]
    # A steel table rises behind to working height.
    o += [kit.box((1.75, 0.62, 0.42), (0, 0.08, 0.42), bevel=0.02, mat=coat("#5e6a62", soot=0.4)), kit.box((1.85, 0.72, 0.03), (0, 0.06, 0.84), bevel=0.006, mat=iron()), kit.box((0.55, 0.02, 0.24), (-0.4, -0.245, 0.5), bevel=0.01, mat=iron()), kit.box((0.4, 0.012, 0.06), (-0.4, -0.262, 0.53), bevel=0.002, mat=flat("#ff7a2a", glow=0.9))]
    o += cauldron((-0.35, 0.02, 0.87), 0.25, 0.3, "#7a5426") + [put("brass_pan_01", (0.2, -0.12, 0.87), 60), put("vintage_electric_kettle", (0.25, 0.2, 0.87), 30, 0.9, soot=0.4)] + [kit.pipe([(0.65, 0.25, 0.86), (0.65, 0.25, 2.45)], 0.075, rust(), False), kit.cyl(0.14, 0.06, (0.65, 0.25, 2.47), r2=0.03, mat=rust()), kit.cyl(0.085, 0.04, (0.65, 0.25, 1.6), mat=iron())]
    o += bowls((0.72, -0.18, 0.87), 6) + [rod((-0.88, 0.36, 0.86), (-0.88, 0.36, 1.65), 0.012), rod((0.55, 0.36, 1.62), (-0.9, 0.36, 1.62), 0.01)]
    o += [put(k, (-0.7 + i * 0.3, 0.33, 1.25), 90, 0.8, (90, 0)) for i, k in enumerate((model("brass_pan_01"), model("brass_pot_02"), model("brass_pan_01"), model("pot_enamel_01")))]
    return o + [kit.cyl(0.05, 0.42, (1.15 + 0.1 * (i % 3), -0.1 + 0.02 * i, 0.05 + 0.095 * (i // 3)), (90, 0, 0), mat=tex("logs", "bark_brown_02", 1.0, grime=0.3)) for i in range(8)]

@prop(M)
def workbench():
    o = [planks(2.2, 0.85, (0, 0, 0.84), wood(), 5, 0.06, seed=51), planks(2.0, 0.7, (0, 0.02, 0.22), ply(), 4, 0.025, seed=52)] + [beam((x, y, 0), (x, y, 0.84), 0.1, mat=board()) for x in (-1.0, 1.0) for y in (-0.35, 0.35)]
    o += [planks(2.2, 0.8, (0, 0.44, 1.35), ply(), 4, 0.025, seed=53, rot=(90, 0, 0))]
    tools = [model(k, grime=0.4, rust=0.35) for k in ("adjustable_wrench", "pipe_wrench", "hatchet", "cross_pein_hammer", "pliers", "ratchet_wrench", "screwdriver")]
    o += [put(tools[i % 7], (-0.95 + 0.17 * i, 0.4, 1.2 + 0.05 * (i % 3)), 0, 1.15, (0, R.uniform(-6, 6))) for i in range(12)] + [put("handsaw_wood", (0.6, 0.41, 1.55), 90), put("rusted_hacksaw", (-0.5, 0.41, 1.6), 0)]
    o += [put(k, (x, y, 0.9), t, s, grime=0.4, rust=0.2) for k, x, y, t, s in (("bench_vice_01", 0.85, -0.25, 180, 1.1), ("metal_toolbox", -0.75, 0.15, 190, 0.9), ("circuit_board", 0.1, -0.05, 20, 0.8), ("retro_multimeter", 0.45, 0.2, 170, 0.9), ("Drill_01", -0.3, -0.2, 40, 1), ("oil_tin", 0.95, 0.22, 10, 0.9))]
    o += [put(tools[i], (-0.9 + 0.3 * i, -0.28, 0.93), R.uniform(0, 360), 1, (90, 0)) for i in range(5)] + [put("wooden_crate_01", (-0.5, 0.0, 0.25), 3, 0.9), put("metal_jerrycan", (0.35, 0, 0.25), 80), put("rusted_wheel_rim_02", (0.8, 0.0, 0.25), 60, 1, (15, 0))]
    o += [kit.pipe([(-0.95, 0.35, 0.9), (-0.95, 0.3, 1.45), (-0.72, 0.0, 1.72), (-0.7, -0.1, 1.68)], 0.014, iron())] + shade((-0.7, -0.1, 1.55), 0.11, "#7a3b30")
    return o

@prop(M)
def anvil_bench():
    o = [kit.cyl(0.27, 0.5, (-0.75, -0.1, 0), seg=18, mat=tex("stump", "bark_brown_02", 1.0, grime=0.4)), kit.cyl(0.262, 0.012, (-0.75, -0.1, 0.5), seg=18, mat=board()), put("anvil", (-0.75, -0.1, 0.51), 90, size=0.3, swap=lambda m: iron()), *[kit.lathe([(0.274, 0), (0.28, 0.0), (0.28, 0.04), (0.274, 0.04)], (-0.75, -0.1, z), seg=24, mat=iron()) for z in (0.08, 0.4)]]
    o += [planks(1.3, 0.6, (0.6, 0.12, 0.72), wood(), 4, 0.05, seed=61)] + [beam((x, y, 0), (x, y, 0.72), 0.09, mat=board()) for x in (0.05, 1.15) for y in (-0.1, 0.34)]
    o += [put(k, (x, y, z), t, s, tl, rust=0.3, grime=0.4) for k, x, y, z, t, s, tl in (("cross_pein_hammer", -0.62, -0.12, 0.83, 60, 1.2, (90, 0)), ("sledgehammer_01", -0.32, -0.42, 0, 20, 1, (0, 14)), ("machete", 0.4, 0.1, 0.8, 80, 1, (90, 0)), ("wooden_axe", 0.8, 0.05, 0.8, 100, 1, (90, 0)), ("metal_toolbox", 1.0, 0.25, 0.775, 170, 0.75, (0, 0)))]
    o += [put("wooden_bucket_02", (0.35, -0.42, 0), 0, 0.75), kit.cyl(0.2, 0.01, (0.35, -0.42, 0.2), mat=flat("#1f2a2c", vary=0.3)), *[rod((0.15 + 0.07 * i, 0.05, 0.05 + 0.03 * (i % 2)), (1.1, 0.1 + 0.03 * i, 0.1), 0.012 + 0.003 * (i % 3), rust()) for i in range(8)], *[kit.box((0.32, 0.05, 0.012), (0.35 + 0.05 * i, 0.28, 0.775 + 0.012 * i), (0, 0, 6 * i), 0.002, iron()) for i in range(4)]]
    return o + [rubble(14, 0.8, seed=62, size=(0.01, 0.035))]

@prop(M)
def furnace():
    br = lambda: tex("brick", "red_brick", 1.2, (0.7, 0.6, 0.56), grime=0.6, soot=0.4)
    o = []; h = 1.45
    # Courses of brick around an open mouth, a hood of plate and a chimney of drums.
    for z in range(18):
        zz = z * 0.08; off = 0.13 if z % 2 else 0
        for i in range(9):
            x = -1.08 + 0.25 * i + off
            if x > 1.05: continue
            if not (-0.62 < x < 0.26 and 4 <= z <= 11): o.append(kit.box((0.24, 0.22, 0.074), (x, -0.9 + R.uniform(-0.008, 0.008), zz), (0, 0, R.uniform(-1.5, 1.5)), 0.006, br()))
        for i in range(8): y = -0.72 + 0.25 * i - off * 0.5; o.append(kit.box((0.22, 0.24, 0.074), (1.06 + R.uniform(-0.008, 0.008), y, zz), (0, 0, R.uniform(-1.5, 1.5)), 0.006, br()))
    o += [kit.box((0.2, 1.9, h), (-1.08, 0, 0), mat=br()), kit.box((2.2, 0.2, h), (0, 0.95, 0), mat=br())]
    fire = flat("#ff6a1c", glow=1.0); o += [kit.box((1.0, 1.0, 0.08), (-0.18, -0.3, 0.3), mat=fire), kit.box((1.0, 0.05, 0.6), (-0.18, 0.1, 0.35), mat=flat("#e0480f", glow=0.95)), kit.debris(46, 0.42, [flat("#ffb347", glow=1.0), flat("#ff5a14", glow=1.0), flat("#2a1a12")], (0.03, 0.08), 0.8, 3, (-0.18, -0.55, 0.4)), kit.box((0.05, 0.8, 0.62), (-0.66, -0.4, 0.33), mat=br()), kit.box((0.05, 0.8, 0.62), (0.3, -0.4, 0.33), mat=br())]
    o += [kit.box((1.1, 0.26, 0.09), (-0.18, -0.9, 0.95), bevel=0.01, mat=iron()), kit.box((1.15, 0.32, 0.05), (-0.18, -1.0, 0.27), bevel=0.01, mat=iron()), kit.prism([(-1.2, -1.02), (1.2, -1.02), (1.2, 1.05), (-1.2, 1.05)], 0.06, (0, 0, h), bevel=0.01, mat=rust())]
    o += [kit.cyl(0.62, 0.55, (0.5, 0.35, h + 0.06), r2=0.3, mat=rust(), seg=20), kit.cyl(0.29, 1.95, (0.5, 0.35, h + 0.6), mat=rust()), *[kit.lathe([(0.29, 0), (0.31, 0), (0.31, 0.05), (0.29, 0.05)], (0.5, 0.35, z), mat=iron()) for z in (2.5, 3.1, 3.7)], kit.cyl(0.38, 0.06, (0.5, 0.35, 4.15), r2=0.05, mat=rust()), *[rod((0.5 + 0.26 * math.cos(a), 0.35 + 0.26 * math.sin(a), 3.95), (0.5 + 0.3 * math.cos(a), 0.35 + 0.3 * math.sin(a), 4.17), 0.012) for a in (0.5, 2.6, 4.7)]]
    o += [kit.pipe([(1.1, -0.3, 0.5), (1.45, -0.35, 0.5), (1.6, -0.1, 0.42)], 0.07, steel()), kit.cyl(0.24, 0.2, (1.55, 0.1, 0.42), (90, 0, 0), mat=coat("#4f6a4e")), kit.box((0.4, 0.4, 0.2), (1.55, 0.05, 0), mat=iron())]
    o += [put("sledgehammer_01", (-0.95, -1.12, 0), 80, 1, (0, 10), rust=0.3), rod((0.55, -1.06, 0), (0.62, -0.98, 1.4), 0.013, iron()), rod((0.7, -1.08, 0), (0.72, -0.98, 1.25), 0.013, iron()), kit.debris(40, 0.45, [flat("#24211f", grime=0.2), flat("#35302c", ash=0.3)], (0.03, 0.09), 0.8, 9, (0.85, -1.25, 0)), *[kit.box((0.3, 0.09, 0.07), (-0.7 + 0.12 * (i % 3), -1.35 - 0.02 * i, 0.075 * (i // 3)), (0, 0, 80), 0.012, steel()) for i in range(7)]]
    return o

@prop(M)
def stash_lockers():
    o = [put("lockers", (0, 0, 0), -90, size=1.9, fade=0.35, tint="#8fa3a8", rust=0.45, grime=0.5)]
    o += [kit.box((0.1, 0.03, 0.08), (x, -0.32, 1.0 + 0.03 * (i % 2)), bevel=0.008, mat=iron()) for i, x in enumerate((-1.1, -0.75, -0.4, 0.25, 0.6, 0.95))]
    o += [put("vintage_suitcase", (-0.65, 0.05, 1.9), 4, 0.8), put("wooden_crate_01", (0.35, 0.05, 1.9), -6, 0.9), put("metal_toolbox", (0.95, 0, 1.9), 180, 0.8), sign("STORES", 0.8, 0.2, (0, -0.33, 2.12), "#3a4b57", size=0.14)] + shade((0.0, -0.5, 2.22), 0.11) + [kit.pipe([(0, 0.1, 2.0), (0, -0.05, 2.5), (0, -0.5, 2.38)], 0.014, steel())]
    return o + [paper(0.16, 0.12, (-1.0 + 0.36 * i, -0.33, 1.55), lines=1, seed=70 + i) for i in range(6)]

# ================================================================ buildings

def panel(w, h, at, turn=0, mat=None, holes=(), pitch=0.28, depth=0.04):
    """A pressed steel wall of a container, w wide and h high, looking to -y before the turn. `holes` are x0, z0, x1, z1 from its middle."""
    xs = [-w / 2]; k = 0
    while xs[-1] < w / 2 - 1e-4:
        xs.append(min(w / 2, xs[-1] + pitch * (0.27, 0.23, 0.27, 0.23)[k % 4])); k += 1
    ys = [0 if i % 4 in (0, 1) else depth for i in range(len(xs))]
    cuts = sorted({0.0, h} | {z for a in holes for z in (a[1], a[3])} | {h * i / 10 for i in range(1, 10)}); bm = bmesh.new()
    row = [[bm.verts.new((x, y + 0.012 * kit.noise3(x * 1.3 + w, z * 1.3, at[0]), z)) for x, y in zip(xs, ys)] for z in cuts]
    for j in range(len(cuts) - 1):
        for i in range(len(xs) - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (cuts[j] + cuts[j + 1]) / 2
            if not any(a[0] < cx < a[2] and a[1] < cz < a[3] for a in holes): bm.faces.new((row[j][i], row[j][i + 1], row[j + 1][i + 1], row[j + 1][i]))
    me = bpy.data.meshes.new("panel"); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new("panel", me); bpy.context.scene.collection.objects.link(o)
    return _at(o, at, turn)

LONG, WIDE, HIGH = 6.06, 2.44, 2.59
def container(at=(0, 0, 0), color="#3f6470", seed=0, holes=(), side=(), doors=True, l=LONG, roof=True, front=True):
    """A freight container along x, its foot in the middle. `holes` cut the front, `side` the right end."""
    m = coat(color, rust=0.42, streaks=0.5, fade=0.85); f = coat(color, rust=0.5, wear=0.8, fade=0.8); hl, hw = l / 2, WIDE / 2; o = []
    for x in (-hl + 0.06, hl - 0.06):
        for y in (-hw + 0.06, hw - 0.06): o.append(kit.box((0.13, 0.13, HIGH), (x, y, 0), bevel=0.01, mat=f))
        for z in (0, HIGH - 0.12):
            o.append(kit.box((0.11, WIDE - 0.24, 0.12), (x, 0, z), bevel=0.008, mat=f)); o += [kit.box((0.18, 0.17, 0.13), (x, y, z if z == 0 else HIGH - 0.125), bevel=0.008, mat=iron()) for y in (-hw + 0.075, hw - 0.075)]
    for y in (-hw + 0.05, hw - 0.05):
        for z in (0, HIGH - 0.10): o.append(kit.box((l - 0.24, 0.08, 0.12), (0, y, z), bevel=0.008, mat=f))
    if front: o.append(panel(l - 0.24, HIGH - 0.2, (0, -hw + 0.03, 0.1), 0, m, holes))
    o.append(panel(l - 0.24, HIGH - 0.2, (0, hw - 0.07, 0.1), 0, m))
    if roof: r = panel(l - 0.2, WIDE - 0.12, (0, 0, 0), 0, m, depth=0.02); r.data.transform(Matrix(((1, 0, 0, 0), (0, 0, 1, -hw + 0.06), (0, -1, 0, HIGH - 0.03), (0, 0, 0, 1)))); o.append(r)
    if doors:
        for y in (-hw / 2 + 0.03, hw / 2 - 0.03): o.append(kit.box((0.05, hw - 0.12, HIGH - 0.26), (hl - 0.05, y, 0.13), bevel=0.01, mat=m)); o += [kit.box((0.012, hw - 0.28, 0.05), (hl - 0.022, y, 0.45 + 0.5 * i), bevel=0.004, mat=f) for i in range(4)] + [rod((hl, y + d, 0.1), (hl, y + d, HIGH - 0.1), 0.016) for d in (-0.22, 0.2)] + [kit.box((0.04, 0.3, 0.03), (hl + 0.01, y + 0.05, 1.05), bevel=0.004, mat=iron())]
    else: o.append(panel(WIDE - 0.24, HIGH - 0.2, (hl - 0.03, 0, 0.1), 90, m, side))
    for x in o: x.matrix_world = Matrix.Translation(at)
    return o

def window(x, z, w, h, y, lit_="#ffb964", bars=True, cloth_="#8a3f33", seed=0):
    """A window with light behind a curtain, on a wall that looks to -y."""
    o = [kit.box((w, 0.02, h), (x, y + 0.05, z), bevel=0, mat=flat(lit_, glow=0.85)), kit.box((w * 0.34, 0.02, h), (x - w * 0.31, y + 0.03, z), bevel=0, mat=flat("#a8582c", glow=0.42)) if cloth_ else None]
    for a, b, c, d in ((0, -0.03, w + 0.12, 0.05), (0, h - 0.02, w + 0.12, 0.05)): o.append(kit.box((c, 0.09, d), (x + a, y, z + b), bevel=0.006, mat=steel()))
    for s in (-1, 1): o.append(kit.box((0.05, 0.09, h), (x + s * w / 2, y, z), bevel=0.006, mat=steel()))
    if bars: o += [rod((x - w / 2 + w * i / 5, y - 0.03, z), (x - w / 2 + w * i / 5, y - 0.03, z + h), 0.009) for i in range(1, 5)]
    return o

def door(x, y, z=0.1, w=0.86, h=2.05, color="#6b4a35", ajar=0):
    d = kit.join([kit.box((w, 0.05, h), (w / 2, 0, 0), bevel=0.008, mat=coat(color)), kit.box((w * 0.7, 0.02, h * 0.34), (w / 2, -0.03, h * 0.12), bevel=0.01, mat=coat(color)), kit.box((w * 0.7, 0.02, h * 0.3), (w / 2, -0.03, h * 0.58), bevel=0.01, mat=coat(color)), kit.box((0.09, 0.04, 0.03), (w * 0.86, -0.05, h * 0.5), mat=iron())])
    _at(d, (0, 0, 0), -ajar); _at(d, (x - w / 2, y - 0.03, z)); o = [d, kit.box((0.06, 0.1, h + 0.06), (x - w / 2 - 0.03, y, z), mat=steel()), kit.box((0.06, 0.1, h + 0.06), (x + w / 2 + 0.03, y, z), mat=steel()), kit.box((w + 0.12, 0.1, 0.06), (x, y, z + h), mat=steel())]
    if ajar: o.append(kit.box((w, 0.02, h), (x, y + 0.08, z), bevel=0, mat=flat("#d98a45", glow=0.35)))
    return o

def rail(pts, h=1.0, posts_=True, r=0.022):
    o = [kit.pipe([(x, y, z + k) for x, y, z in pts], r, steel(), False) for k in (h, h * 0.52)]
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((Vector(b) - Vector(a)).length / 1.1)); o += [rod(Vector(a).lerp(Vector(b), i / n), Vector(a).lerp(Vector(b), i / n) + Vector((0, 0, h)), r) for i in range(n + 1)]
    return o

def stairs(x0, x1, y, z0, z1, w=0.85, n=None):
    """A flight along x from (x0, z0) up to (x1, z1)."""
    n = n or round((z1 - z0) / 0.2); o = [beam((x0, y + s * w / 2, z0 + 0.05), (x1, y + s * w / 2, z1), 0.05, 0.2, mat=coat("#5b5f58")) for s in (-1, 1)]
    return o + [planks(0.29, w, (x0 + (x1 - x0) * (i + 0.5) / n, y, z0 + (z1 - z0) * (i + 1) / n - 0.03), wood(), 1, 0.035, seed=i) for i in range(n)] + [kit.pipe([(x0, y - w / 2, z0 + 1.0), (x1, y - w / 2, z1 + 1.0)], 0.022, steel(), False)] + [rod((x0 + (x1 - x0) * t, y - w / 2, z0 + (z1 - z0) * t), (x0 + (x1 - x0) * t, y - w / 2, z0 + (z1 - z0) * t + 1.0), 0.02) for t in (0, 0.33, 0.66, 1)]

def wash(a, b, colors, seed=0, sag=0.12):
    """A line of washing between two points."""
    a, b = Vector(a), Vector(b); rnd = random.Random(seed); d = b - a; o = [kit.cable(a, b, sag, 0.007, rope())]; turn = math.degrees(math.atan2(d.y, d.x)); x = 0.12
    while x < d.length - 0.3:
        w = rnd.uniform(0.32, 0.8); t = (x + w / 2) / d.length
        if t > 0.95: break
        p = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))); o.append(hang(w, rnd.uniform(0.4, 0.95), p, cloth(rnd.choice(colors)), rnd.random() * 9, 0.05, turn, n=14)); x += w + rnd.uniform(0.04, 0.22)
    return o

def mast(x, y, z0, z1, w=0.34, mat=None):
    """A lattice mast with three legs."""
    m = mat or coat("#7a6a5a"); legs = [(x + w * 0.58 * math.cos(a), y + w * 0.58 * math.sin(a)) for a in (0.5, 0.5 + 2.094, 0.5 + 4.189)]; o = [rod((a, b, z0), (a, b, z1), 0.018, m) for a, b in legs]; n = round((z1 - z0) / 0.42)
    for i in range(n):
        za, zb = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        for j in range(3): a, b = legs[j], legs[(j + 1) % 3]; o += [rod((*a, za), (*b, zb if i % 2 else za), 0.008, m), rod((*a, zb), (*b, za), 0.008, m)]
    return o

def yagi(at, l=1.4, n=7, turn=0, tilt=0):
    o = [rod((-l / 2, 0, 0), (l / 2, 0, 0), 0.011)] + [rod((-l / 2 + l * i / (n - 1), -0.42 + 0.03 * i, 0), (-l / 2 + l * i / (n - 1), 0.42 - 0.03 * i, 0), 0.006) for i in range(n)]
    o = kit.join(o); o.data.transform(Matrix.Translation(at) @ Euler((0, math.radians(tilt), math.radians(turn))).to_matrix().to_4x4()); return o

def dish(at, r=0.4, turn=0, tilt=60):
    o = kit.join([kit.lathe([(r * t, 0.5 * r * t * t) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0, 0.99, 0.8, 0.5, 0.01)][:6] + [(r * 0.98, 0.5 * r + 0.004), (r * 0.5, 0.125 * r - 0.02), (0.0, -0.02)], seg=28, mat=flat("#8c8f8a", rust=0.4, grime=0.4)), *[rod((r * 0.9 * math.cos(a), r * 0.9 * math.sin(a), 0.4 * r), (0, 0, r * 0.95), 0.006) for a in (0, 2.1, 4.2)], kit.cyl(0.03, 0.08, (0, 0, r * 0.9), mat=iron())])
    o.data.transform(Matrix.Translation(at) @ Euler((math.radians(tilt), 0, math.radians(turn))).to_matrix().to_4x4()); return o

B = "halfway_hall"

@prop(B)
def generator_hall():
    m = [tin(), rust(), coat("#48636b")]
    o = [sheets(7.0, 3.5, (0, 2.38, 0), seed=81, mats=m), sheets(3.9, 3.2, (-3.36, 0.35, 0), (0, 0, 90), seed=82, mats=m)]
    o += [kit.box((0.16, 0.16, z), (x, y, 0), mat=iron()) for x, y, z in ((-3.35, 2.3, 3.75), (0, 2.3, 3.75), (3.4, 2.3, 3.75), (-3.35, -1.6, 3.35), (3.4, -1.6, 3.35), (0.2, -1.6, 3.35))]
    o += [beam((-3.6, -1.6, 3.42), (3.6, -1.6, 3.42), 0.14, 0.2, iron()), beam((-3.6, 2.3, 3.85), (3.6, 2.3, 3.85), 0.14, 0.2, iron())] + [beam((x, 2.5, 3.98), (x, -1.66, 3.53), 0.09, 0.14, iron()) for x in (-3.35, -1.7, 0.2, 1.8, 3.4)]
    # The roof covers the back half. Three sheets have gone.
    for i in range(9):
        if i in (3,): continue
        w = 0.82; x = -3.3 + i * 0.825; l = 3.2 if i not in (6, 7) else 2.2; s = kit.corrugated(w, l, seed=i * 3, mat=m[(i * 5) % 3], dents=0.022); s.data.transform(Matrix.Translation((x, 2.62, 4.13 + 0.012 * (i % 2))) @ Euler((math.radians(96.5), 0, math.radians(R.uniform(-1.5, 1.5)))).to_matrix().to_4x4()); o.append(s)
    o += [tarp([(1.2, 1.4, 4.14), (3.7, 1.4, 4.13), (3.75, -1.8, 3.77), (1.25, -1.75, 3.78)], 0.05, 0.06, seed=4, mat=cloth("#3f5f7d"))] + [put("old_tyre", (x, 1.7, 4.05), 0, 1, (83, 0)) for x in (-2.6, 0.9)]
    # The machine on its bed.
    o += [kit.box((3.7, 1.7, 0.22), (-0.2, 0.5, 0), bevel=0.04, mat=conc2()), put("gen_big", (-0.2, 0.52, 0.2), 90, size=1.85, axis=2, fade=0.55, tint="#b9b39c", rust=0.45, grime=0.55)]
    o += [kit.pipe([(-1.4, 0.7, 1.7), (-1.4, 0.7, 2.3), (-1.4, 0.9, 2.6), (-1.4, 0.9, 5.05)], 0.12, rust(), False), kit.cyl(0.16, 0.05, (-1.4, 0.9, 5.1), r2=0.05, mat=rust()), kit.lathe([(0.12, 0), (0.2, 0.05), (0.2, 0.55), (0.12, 0.6)], (-1.4, 0.9, 2.75), mat=rust())]
    o += _at_all([kit.box((0.95, 0.32, 1.45), (0, 0, 0), bevel=0.02, mat=coat("#5d6b62")), *[kit.cyl(0.075, 0.02, (-0.3 + 0.2 * i, -0.165, 1.2), (90, 0, 0), mat=flat("#d9d2b8", glow=0.6 if i < 3 else 0)) for i in range(4)], *[kit.box((0.055, 0.02, 0.055), (-0.33 + 0.13 * i, -0.165, 0.95), mat=flat(("#7dffb0", "#ff3b28", "#ffb45a")[i % 3], glow=1.0)) for i in range(6)], kit.box((0.5, 0.02, 0.3), (0, -0.165, 0.45), mat=iron())], (1.95, 0.25, 0.0))
    o += [kit.cyl(0.52, 1.0, (2.65, 1.85, 0.75), (90, 0, 0), mat=coat("#7a3b30")), *[kit.box((0.1, 0.9, 0.75), (x, 1.35, 0), mat=iron()) for x in (2.35, 2.95)], text("DIESEL", 0.24, (2.65, 0.84, 1.3), mat=flat("#c9c0a6", grime=0.4)), kit.pipe([(2.65, 0.85, 0.8), (2.65, 0.6, 0.6), (1.5, 0.3, 0.35), (1.2, 0.2, 0.7)], 0.03, rubber())]
    o += [drum((-2.6, -1.0, 0), "old"), drum((-2.95, -0.35, 0), "red", 40), put("metal_jerrycan", (-2.3, -0.62, 0), 30), put("metal_jerrycan_green", (-2.1, -0.95, 0), 80), put("metal_tool_chest", (1.0, 1.75, 0), 180, grime=0.4), put("hand_truck", (2.9, -1.1, 0), 220, grime=0.4, rust=0.3)]
    for i in range(6): o.append(kit.pipe([(1.7 + 0.03 * i, 0.4, 1.3), (1.75 + 0.04 * i, 0.0, 2.6), (1.8 + 0.05 * i, -1.5, 3.25 - 0.03 * i), (3.5, -1.65, 3.3 - 0.04 * i), (3.9, -1.75, 3.05 + 0.02 * i)], 0.018, rubber()))
    o += lamp_at(-0.6, -1.2, 2.9, 3.4) + lamp_at(1.5, -1.45, 2.95, 3.4, "#7a3b30") + [sign("GENERATOR HALL", 2.7, 0.36, (-1.7, -1.80, 3.38), "#3a3f3a", "#d3a24a", 0.26), paper(0.5, 0.35, (3.4, -1.69, 1.7), lines=3, seed=6, head="HUSH")]
    return o + [kit.debris(16, 1.1, [flat("#1b1a18", vary=0.3)], (0.05, 0.18), 0.03, 3, (0.4, -0.9, 0.0)), rubble(26, 1.6, (-1.0, -1.2, 0), (0.02, 0.06), 83)]

def _at_all(objs, at, turn=0):
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    for o in every(objs): o.matrix_world = m @ o.matrix_basis
    return objs

@prop(B)
def radio_shack():
    m = [coat("#4f6a4e"), coat("#4f6a4e"), tin()]; o = [kit.box((4.0, 3.0, 0.16), (0, 0, 0), bevel=0.03, mat=conc2()), planks(3.9, 2.9, (0, 0, 0.16), wood(), 12, 0.03, seed=90)]
    F = -1.42; o += [sheets(3.9, 2.45, (0, 1.42, 0.16), seed=91, mats=m, ragged=0.02), sheets(2.85, 2.45, (-1.93, 0, 0.16), (0, 0, 90), seed=92, mats=m, ragged=0.02), sheets(2.85, 2.45, (1.93, 0, 0.16), (0, 0, 90), seed=93, mats=m, ragged=0.02)]
    o += [sheets(0.62, 2.45, (-1.66, F, 0.16), seed=94, mats=m, ragged=0.0), sheets(1.75, 0.8, (-0.48, F, 0.16), seed=95, mats=m, ragged=0.0), sheets(1.75, 0.5, (-0.48, F, 2.12), seed=96, mats=m, ragged=0.0), sheets(0.55, 2.45, (0.66, F, 0.16), seed=97, mats=m, ragged=0.0)] + door(1.42, F + 0.02, 0.16, 0.86, 2.0, "#7a3b30") + [sheets(1.05, 0.4, (1.42, F, 2.22), seed=98, mats=m, ragged=0.0)]
    o += [kit.box((0.1, 0.1, 2.5), (x, y, 0.16), mat=iron()) for x in (-1.95, 1.95) for y in (-1.43, 1.43)]
    # The operator's desk comes out through the hatch.
    D = F - 0.12; o += [planks(1.85, 1.0, (-0.48, F + 0.02, 0.95), wood(), 6, 0.04, seed=99), beam((-1.38, F - 0.46, 0.97), (0.42, F - 0.46, 0.97), 0.05, mat=board()), beam((-1.3, F - 0.42, 0.9), (-1.3, F, 0.45), 0.05, mat=board()), beam((0.34, F - 0.42, 0.9), (0.34, F, 0.45), 0.05, mat=board())]
    o += [put("vintage_radio_transceiver", (-1.02, D, 0.99), 185, 1, grime=0.3), screen((-0.42, D + 0.05, 0.99), 0.34, 0.26, "#ffb45a", 4, 4), field_radio((0.12, D, 0.99), 0.4, -8), put("boombox", (0.12, F + 0.35, 1.0), 178, 0.9), put("vintage_telephone_wall_clock", (-1.0, F + 0.5, 1.42), 180, 0.7), put("binder_notebook", (-0.45, F - 0.32, 0.99), 4, 0.8), *lamp_at(-0.5, F - 0.18, 1.82, 2.14, "#7a3b30")]
    o += [kit.box((0.045, 0.012, 0.03), (-1.2 + 0.085 * i, F + 0.23, 1.45 + 0.07 * (i % 3)), bevel=0, mat=flat(("#7dffb0", "#ffb45a", "#ff3b28")[i % 3], glow=1.0)) for i in range(17)] + [kit.box((1.8, 0.02, 1.1), (-0.48, F + 0.25, 1.0), bevel=0, mat=flat("#3f342a", glow=0.10))]
    hatch = kit.join([kit.box((1.8, 0.04, 0.5), (0, 0, -0.5), bevel=0.01, mat=coat("#4f6a4e"))]); hatch.data.transform(Matrix.Translation((-0.48, F - 0.02, 2.16)) @ Matrix.Rotation(math.radians(-78), 4, "X")); o += [hatch, rod((-1.3, F - 0.02, 1.7), (-1.3, F - 0.45, 2.04), 0.014), rod((0.34, F - 0.02, 1.7), (0.34, F - 0.45, 2.04), 0.014)]
    o += [_at(sheets(4.4, 3.5, (0, 0, 0), (-86, 0, 0), seed=101, mats=[tin(), rust(), coat("#48636b")]), (0, -1.55, 2.57)), put("old_tyre", (0.9, 0.3, 2.74), 0, 1, (86, 0)), put("old_tyre", (-0.3, 0.9, 2.78), 0, 1, (86, 0)), put("exterior_aircon_unit", (1.2, 1.0, 2.8), 180, 0.6, grime=0.5)]
    o += mast(-1.6, 1.2, 2.6, 10.1, 0.42) + [kit.ball(0.075, (-1.6, 1.2, 10.35), (1, 1, 1.3), bulb("#ff3b28")), kit.cyl(0.05, 0.16, (-1.6, 1.2, 10.12), mat=iron()), rod((-1.6, 1.2, 9.6), (-1.6, 1.2, 10.2), 0.02), yagi((-1.1, 1.2, 9.2), 1.7, 8, -35), yagi((-1.75, 0.7, 7.9), 1.4, 6, -100, 8), dish((-1.35, 0.92, 6.4), 0.42, 25, 68), dish((-1.9, 0.95, 5.1), 0.3, -30, 72), rod((-2.4, 1.2, 8.6), (-0.8, 1.2, 8.6), 0.012)]
    o += [kit.cable((-1.6, 1.2, 9.4), (1.95, -1.45, 2.75), 0.1, 0.008, steel()), kit.cable((-1.6, 1.2, 9.4), (1.9, 1.45, 2.8), 0.1, 0.008, steel()), kit.cable((-1.6, 1.2, 7.0), (-1.95, -1.6, 2.6), 0.08, 0.008, steel())] + [kit.pipe([(-1.45 + 0.03 * i, 1.05, 9.0 - i), (-1.42 + 0.03 * i, 1.0, 5.0), (-1.4 + 0.05 * i, 0.9, 2.95), (-0.7 + 0.1 * i, -0.2, 2.75), (-0.9 + 0.12 * i, -1.7, 2.62), (-0.95 + 0.12 * i, -1.45, 2.3)], 0.012, rubber()) for i in range(4)]
    o += [sign("RADIO", 0.95, 0.3, (1.42, F - 0.08, 2.52), "#2f4454", size=0.22), paper(0.3, 0.4, (0.66, F - 0.05, 1.5), seed=101, head="04:10"), put("metal_stool_01", (-0.7, -1.95, 0), 10), put("battery", (0.72, -1.7, 0), 0), put("battery", (0.72, -1.72, 0.22), 6), kit.pipe([(0.72, -1.68, 0.44), (0.55, -1.6, 0.6), (0.45, F, 0.95)], 0.012, rubber()), kit.box((0.95, 0.4, 0.14), (1.42, -1.72, 0), bevel=0.02, mat=conc2())]
    return o

@prop(B)
def clinic_tent():
    c = cloth("#9c9a8c", grime=0.34, streaks=0.12); W, Dp = 2.45, 1.85; ridge, eave = 3.05, 2.1; o = [kit.box((5.1, 3.95, 0.07), (0, 0.1, 0), bevel=0.02, mat=ply())]
    def side(s):
        return kit.grid(lambda u, v: (s * (W + 0.12) * u, -Dp - 0.12 + (2 * Dp + 0.3) * v, ridge - (ridge - eave) * u - 0.12 * math.sin(math.pi * u) * (0.5 + 0.5 * abs(math.sin(v * math.pi * 3))) + 0.03 * kit.noise3(u * 5, v * 7, s)), 24, 40, 0.006, c)
    o += [side(-1), side(1)] + [rod((x, y, 0), (x, y, z), 0.028) for y in (-Dp, 0, Dp) for x, z in ((-W, eave), (W, eave), (0, ridge - 0.03))] + [rod((0, -Dp - 0.1, ridge - 0.02), (0, Dp + 0.1, ridge - 0.02), 0.03)] + [rod((s * W, -Dp - 0.1, eave - 0.02), (s * W, Dp + 0.1, eave - 0.02), 0.022) for s in (-1, 1)]
    wall = lambda x0, y0, x1, y1, z1, sd: kit.grid(lambda u, v: (x0 + (x1 - x0) * u + 0.05 * kit.noise3(u * 6 + sd, v * 2) * (1 - v), y0 + (y1 - y0) * u + 0.07 * kit.noise3(u * 6, v * 2, sd) * (1 - v), z1 * v), 30, 12, 0.005, c)
    o += [wall(-W, -Dp, -W, Dp, eave, 1), wall(-W, Dp, W, Dp, eave, 2)]
    o += [kit.pipe([(W + 0.06, -Dp + 0.05, eave - 0.2), (W + 0.09, 0, eave - 0.26), (W + 0.06, Dp - 0.05, eave - 0.2)], 0.11, c), hang(0.9, 1.95, (-1.98, -Dp - 0.03, eave + 0.02), c, 3, 0.1), hang(0.55, 1.95, (2.15, -Dp - 0.03, eave), c, 5, 0.1)] + [kit.prism([(-W, eave), (0, ridge), (W, eave), (0.4, ridge - 0.42), (-0.4, ridge - 0.42)], 0.004, (0, -Dp - 0.06, 0), (90, 0, 0), 0, c)]
    g = flat("#3f6b4c", name="cross", grime=0.5, wet=0.4); k = ridge - eave; ang = math.degrees(math.atan2(k, W)); cross = kit.prism([(-0.6, -0.18), (-0.18, -0.18), (-0.18, -0.6), (0.18, -0.6), (0.18, -0.18), (0.6, -0.18), (0.6, 0.18), (0.18, 0.18), (0.18, 0.6), (-0.18, 0.6), (-0.18, 0.18), (-0.6, 0.18)], 0.006, bevel=0, mat=g); cross.data.transform(Matrix.Translation((W * 0.52, -0.1, eave + k * 0.44 + 0.015)) @ Euler((0, math.radians(ang), 0)).to_matrix().to_4x4()); o.append(cross)
    # Beds, a screen, a cabinet and what is left of a ward.
    o += [put("old_bed_frame", (-1.4, 0.55, 0.07), 0, 0.92, grime=0.4, rust=0.3), kit.box((0.76, 1.72, 0.14), (-1.4, 0.55, 0.45), bevel=0.05, mat=cloth("#8f8c7c")), kit.box((0.5, 0.34, 0.1), (-1.4, 1.2, 0.58), bevel=0.045, mat=cloth("#a5a294")), _at(kit.drape([kit.box((0.7, 1.0, 0.62), (0, 0, 0), bevel=0.05, mat=c)], (0.98, 1.12), (0, 0), mat=cloth("#4a5f6b"), wrinkle=0.03, n=30), (-1.4, 0.25, 0.0))]
    o += [rod((-0.78, 1.25, 0.07), (-0.78, 1.25, 1.95), 0.012), rod((-0.92, 1.25, 1.93), (-0.64, 1.25, 1.93), 0.008), kit.box((0.12, 0.05, 0.2), (-0.88, 1.25, 1.68), bevel=0.02, mat=flat("#a8b0a4")), kit.pipe([(-0.88, 1.22, 1.68), (-0.95, 1.0, 1.1), (-1.15, 0.7, 0.72)], 0.006, flat("#a8b0a4")), rod((-0.3, 1.6, 0.07), (-0.3, 1.6, 1.8), 0.014), rod((-0.3, 0.2, 0.07), (-0.3, 0.2, 1.8), 0.014), rod((-0.3, 1.6, 1.78), (-0.3, 0.2, 1.78), 0.01), hang(1.35, 1.45, (-0.3, 0.9, 1.77), cloth("#7f9a94"), 7, 0.06, 90)]
    o += [put("worn_metal_rack", (0.75, 1.5, 0.07), 180, 1, grime=0.5), *[bottle((0.42 + 0.07 * (i % 10), 1.42 + 0.08 * (i // 10 % 2), 0.12 + 0.52 * (i // 20 + 1)), R.uniform(0.12, 0.22), R.uniform(0.022, 0.034), R.choice(("#6b3b22", "#3f5b4b", "#a8b0a4", "#4b5d73"))) for i in range(40)], put("wheelchair_01", (1.75, 0.3, 0.07), 200, grime=0.4), put("vintage_crutches_01", (1.35, 1.6, 0.07), 0, 1, (-8, 0)), put("wooden_table_02", (0.9, -0.4, 0.07), 4, 0.9, grime=0.5), put("medical_box", (0.75, -0.4, 0.79), 12, grime=0.2), put("pot_enamel_01", (1.2, -0.45, 0.79), 40), put("medical_tape", (1.05, -0.25, 0.79), 0), put("folding_wooden_stool", (0.2, -0.6, 0.07), 20), put("wooden_bucket_02", (-0.75, -0.4, 0.07), 0, 0.7)]
    o += [kit.ball(0.07, (0.2, 0.0, 2.0), (1, 1, 1.2), bulb("#eef2dc")), kit.lathe([(0.03, 0.15), (0.05, 0.12), (0.17, 0.03), (0.165, 0.03), (0.04, 0.11)], (0.2, 0, 2.02), mat=coat("#6d7168")), rod((0.2, 0, 2.15), (0.2, 0, 2.95), 0.007, rubber())]
    o += [kit.cable((s * W, y, eave), (s * (W + 0.75), y * 1.12, 0.02), 0.02, 0.008, rope()) for s in (1,) for y in (-Dp, 0, Dp)] + [kit.cable((x, -Dp, eave), (x * 1.08, -Dp - 0.75, 0.02), 0.02, 0.008, rope()) for x in (-W, W)] + [rod((x, y, -0.02), (x, y, 0.16), 0.014, rust()) for x, y in ((W + 0.75, -Dp * 1.12), (W + 0.75, 0), (W + 0.75, Dp * 1.12), (-W * 1.08, -Dp - 0.75), (W * 1.08, -Dp - 0.75))]
    return o + [sign("CLINIC", 1.0, 0.28, (1.2, -Dp - 0.12, 2.28), "#a3a08f", "#3f6b4c", 0.22, mat=flat("#a3a08f", grime=0.5)), put("plastic_crate_01", (2.2, -2.1, 0), 20, grime=0.4), put("plastic_jerrycan", (1.8, -2.15, 0), 60)]

@prop(B)
def water_tank():
    o = [kit.box((0.36, 0.36, 0.2), (x, y, 0), bevel=0.03, mat=conc2()) for x in (-1.05, 1.05) for y in (-1.05, 1.05)] + [beam((x, y, 0.15), (x * 0.86, y * 0.86, 2.3), 0.11, mat=rust()) for x in (-1.05, 1.05) for y in (-1.05, 1.05)]
    for a, b in (((-1.05, -1.05), (1.05, -1.05)), ((1.05, -1.05), (1.05, 1.05)), ((1.05, 1.05), (-1.05, 1.05)), ((-1.05, 1.05), (-1.05, -1.05))): o += [rod((*a, 0.3), (b[0] * 0.87, b[1] * 0.87, 2.15), 0.02, rust()), rod((*b, 0.3), (a[0] * 0.87, a[1] * 0.87, 2.15), 0.02, rust()), beam((a[0] * 0.93, a[1] * 0.93, 1.25), (b[0] * 0.93, b[1] * 0.93, 1.25), 0.07, mat=rust())]
    o += [planks(2.4, 2.4, (0, 0, 2.3), wood(), 12, 0.05, seed=110)] + rail([(-1.18, -1.18, 2.35), (1.18, -1.18, 2.35), (1.18, 1.18, 2.35)], 0.8, r=0.016)
    t = coat("#5f7a7c", rust=0.45, streaks=0.7); o += [kit.lathe([(1.0, 0), (1.0, 0.55), (1.025, 0.57), (1.0, 0.6), (1.0, 1.2), (1.025, 1.22), (1.0, 1.25), (1.0, 1.9), (1.04, 1.92), (1.04, 1.97), (0.12, 2.35), (0.12, 2.42), (0, 2.42)], (0, 0, 2.36), seg=48, mat=t)]
    for i in range(5): a = -0.86 + (i - 2) * 0.33; x = text("WATER"[i], 0.46, (1.012 * math.cos(a), 1.012 * math.sin(a), 3.52), (90, 0, math.degrees(a) + 90), flat("#c9c0a6", grime=0.4, wet=0.4)); o.append(x)
    o += [kit.pipe([(0.9, -1.0, 2.35), (0.9, -1.1, 2.0), (0.9, -1.1, 1.25), (0.9, -1.25, 1.2)], 0.035, steel(), False), kit.cyl(0.05, 0.02, (0.9, -1.12, 1.34), (90, 0, 0), mat=coat("#8a3f33")), drum((0.8, -1.25, 0), "blue"), put("plastic_jerrycan", (0.15, -1.3, 0), 20), put("plastic_jerrycan", (-0.25, -1.25, 0), 75), put("metal_jug", (-0.6, -1.3, 0), 0), put("wooden_bucket_01", (1.4, -0.7, 0), 20, 0.8), sign("BOIL IT", 0.7, 0.2, (-0.3, -1.07, 1.5), "#5a4a35", size=0.13)]
    o += [rod((1.22, y, 0), (1.02, y, 4.4), 0.018) for y in (0.35, 0.75)]
    return o + [rod((1.22 - 0.2 * z / 4.4, 0.35, z), (1.22 - 0.2 * z / 4.4, 0.75, z), 0.013) for z in [0.25 + 0.3 * i for i in range(14)]] + weeds(5, (-1.2, -1.3, 1.2, -1.0), 0, 111, (0.25, 0.45))

H1, H2, H3 = "halfway_homes", "halfway_homes_2", "halfway_homes_3"
COOL = ("#3f5f7d", "#a19c8e", "#4f6a4e", "#8a3f33", "#a88a3e", "#5a4a63")

@prop(H1)
def container_home_1():
    f = -WIDE / 2; o = container(color="#8a4a35", holes=((-2.4, 0, -1.3, 2.15), (0.1, 0.85, 1.65, 1.85)), side=(), doors=True)
    o += door(-1.86, f + 0.02, 0.12, 0.9, 2.02, "#4f6a4e") + window(0.88, 0.98, 1.4, 0.88, f, seed=1) + [kit.box((1.1, 0.02, 2.15), (-1.86, f + 0.12, 0.1), bevel=0, mat=iron())]
    o += [laid(road_sign(2.75, 1.25, "#2f5a48", (("arrow", 0.75, 0, 0.85, 90),), 5), (-1.3, f - 1.16, 2.1), 20), rod((0.05, f - 1.1, 0), (0.05, f - 1.1, 2.12), 0.02), rod((-2.65, f - 1.1, 0), (-2.65, f - 1.1, 2.08), 0.02)] + lamp_at(-1.0, f - 0.33, 2.25, 2.45)
    o += [kit.box((1.0, 0.45, 0.16), (-1.86, f - 0.25, 0), bevel=0.02, mat=conc2()), put("plastic_monobloc_chair_01", (-0.55, f - 0.5, 0), 20, grime=0.6), put("planter_box_01", (0.9, f - 0.28, 0), 0, 1, grime=0.4), *crop(0.55, 1.25, f - 0.28, 0.41, 3, "lettuce", 0.17, 0.8), put("plastic_crate_02", (2.2, f - 0.3, 0), 6, grime=0.5)]
    # The roof is a yard.
    o += [kit.cyl(0.07, 0.9, (-2.2, 0.6, HIGH - 0.03), mat=rust()), kit.cyl(0.13, 0.05, (-2.2, 0.6, HIGH + 0.88), r2=0.03, mat=rust()), laid(road_sign(2.0, 1.5, "#2f4d70", (("bed", 0, 0, 1.15),), 21), (-0.95, -0.6, HIGH + 0.02), 1.5, 4), put("old_tyre", (-1.6, 0.6, HIGH + 0.05), 0, 1, (90, 0)), dish((0.4, 0.4, HIGH + 0.55), 0.42, 30, 62), rod((0.4, 0.5, HIGH), (0.4, 0.45, HIGH + 0.55), 0.02), drum((2.3, 0.5, HIGH), "blue"), put("wooden_crate_02", (1.3, 0.5, HIGH), 80, 0.9)]
    o += [rod((x, 1.08, HIGH), (x, 1.08, HIGH + 1.5), 0.02) for x in (-2.8, 1.9)] + wash((-2.8, 1.08, HIGH + 1.45), (1.9, 1.08, HIGH + 1.45), COOL, 3, 0.16)
    return o + [text("0880", 0.26, (2.35, f - 0.0, 2.1), mat=flat("#c9c0a6", grime=0.5, wet=0.5)), paper(0.3, 0.22, (-1.2, f - 0.02, 1.4), lines=2, seed=3)] + weeds(6, (-3, f - 0.35, 3, f - 0.12), 0, 5, (0.2, 0.4))

@prop(H1)
def container_home_2():
    f = -WIDE / 2; o = container(color="#3f6470", seed=1, holes=((1.45, 0, 2.4, 2.15), (-1.9, 0.85, -0.5, 1.8))) + container((0.0, 0.0, HIGH), "#a07a34", 2, holes=((-2.75, 0, -1.8, 2.15), (-0.9, 0.85, 0.9, 1.85)))
    o += door(1.92, f + 0.02, 0.12, 0.84, 2.02, "#8a4a35", 24) + window(-1.2, 0.98, 1.25, 0.82, f, seed=2) + _at_all(door(-2.27, f + 0.02, 0.12, 0.84, 2.02, "#48636b") + window(0.0, 0.98, 1.6, 0.88, f, "#ffd08a", seed=3), (0, 0, HIGH))
    y = f - 0.55; o += [planks(1.7, 0.95, (-2.25, y, HIGH - 0.02), wood(), 5, 0.05, seed=121)] + [beam((x, y - 0.42, 0), (x, y - 0.42, HIGH), 0.09, mat=iron()) for x in (-3.0, -1.5)] + stairs(1.2, -1.4, y, 0, HIGH, 0.86) + rail([(-3.05, y - 0.45, HIGH + 0.02), (-1.45, y - 0.45, HIGH + 0.02)], 1.0) + rail([(-3.05, y - 0.45, HIGH + 0.02), (-3.05, f, HIGH + 0.02)], 1.0)
    o += lamp_at(1.9, f - 0.33, 2.2, 2.5, "#7a3b30") + lamp_at(-2.2, f - 0.68, HIGH + 2.3, HIGH + 2.55) + [rod((1.9, f, 2.5), (1.9, f - 0.35, 2.5), 0.014), rod((-2.2, f, HIGH + 2.55), (-2.2, f - 0.7, HIGH + 2.55), 0.014)]
    o += wash((-1.4, f - 0.95, HIGH + 1.0), (3.1, f - 0.35, HIGH + 0.75), COOL, 8, 0.12) + [rod((3.05, f, HIGH + 0.75), (3.1, f - 0.38, HIGH + 0.75), 0.018)] + [put("exterior_aircon_unit", (2.1, f - 0.22, HIGH + 0.7), 180, 0.7, grime=0.5, rust=0.3), kit.pipe([(2.5, f - 0.1, HIGH + 0.75), (2.75, f - 0.04, HIGH + 0.2), (2.75, f - 0.04, 0.3)], 0.022, rubber())]
    o += [rod((2.6, 0.6, 2 * HIGH), (2.6, 0.6, 2 * HIGH + 1.9), 0.022), yagi((2.6, 0.6, 2 * HIGH + 1.8), 1.2, 6, -40), kit.cyl(0.075, 0.95, (-0.6, 0.5, 2 * HIGH - 0.03), mat=rust()), kit.cyl(0.13, 0.05, (-0.6, 0.5, 2 * HIGH + 0.92), r2=0.03, mat=rust()), laid(road_sign(1.8, 1.8, YELLOW, (("arrow", 0, 0, 1.3, 90),), 9, ink=SOOT), (-1.95, -0.95, 2 * HIGH + 0.03), 1.5, -5), put("old_tyre", (-1.4, 0.5, 2 * HIGH + 0.06), 0, 1, (90, 0))]
    return o + [put("sack2", (-0.2, y, 0), 30, size=0.6, axis=0, grime=0.4), put("plastic_crate_03", (-0.75, y + 0.1, 0), 10), put("cardboard_box_01", (-0.75, y + 0.1, 0.27), -8, 0.8, grime=0.4), put("old_tyre", (-2.3, y + 0.1, 0.08), 0, 1, (90, 0)), put("wooden_bucket_01", (2.75, f - 0.35, 0), 0, 0.8), text("8", 0.6, (1.4, f - 0.005, HIGH + 1.95), mat=flat("#c9c0a6", grime=0.5, wet=0.5))]

@prop(H2)
def container_home_3():
    y0 = 1.25; f = y0 - WIDE / 2; o = container((0, y0, 0), "#4f6a4e", 3, holes=((1.15, 0, 2.1, 2.15),)) + container((0.35, y0, HIGH), "#8a4a35", 4, holes=((-0.85, 0, 0.1, 2.15), (1.0, 0.85, 2.4, 1.85)))
    o += _at_all(door(1.62, f + 0.02, 0.12, 0.84, 2.02, "#48636b"), (0, 0, 0)) + _at_all(door(-0.38, f + 0.02, 0.12, 0.84, 2.02, "#4b5a52", 30) + window(1.7, 0.98, 1.25, 0.88, f, seed=6), (0.35, 0, HIGH))
    # A shed of boards leans on the front, its roof a terrace.
    a, b, g = -3.05, -0.05, -2.5; o += [planks(3.0, 2.3, ((a + b) / 2, g, 1.2), wood(), 12, 0.03, seed=131, rot=(90, 0, 0)), planks(2.4, 2.3, (b, (g + f) / 2, 1.2), ply(), 10, 0.03, seed=132, rot=(90, 0, 90)), planks(2.4, 2.3, (a, (g + f) / 2, 1.2), ply(), 10, 0.03, seed=133, rot=(90, 0, 90))]
    o += [_at_all(window(0.0, 1.05, 0.95, 0.75, g - 0.04, seed=7), (-0.85, 0, 0)), _at_all(door(0.0, g - 0.03, 0.05, 0.84, 1.95, "#7a3b30"), (-2.25, 0, 0)), planks(3.25, 2.65, ((a + b) / 2, (g + f) / 2 - 0.02, 2.42), wood(), 14, 0.05, seed=134)]
    o += rail([(a, f, 2.48), (a, g - 0.08, 2.48), (b, g - 0.08, 2.48), (b, f, 2.48)], 0.95) + lamp_at(1.6, f - 0.43, 2.2, 2.5) + [rod((1.6, f, 2.5), (1.6, f - 0.45, 2.5), 0.014)] + lamp_at(-1.5, g - 0.32, 2.0, 2.4, "#7a3b30") + lamp_at(-0.4, f - 0.22, HIGH + 2.31, HIGH + 2.5, "#4b5a52")
    o += [put("wooden_table_02", (-2.2, -1.2, 2.48), 6, 0.8, grime=0.5), put("plastic_monobloc_chair_01", (-1.5, -1.5, 2.48), 60, grime=0.6), put("vintage_electric_kettle", (-2.2, -1.2, 3.12), 20, 0.8), put("planter_box_02", (-0.7, -2.2, 2.48), 0, 1, grime=0.4), *crop(-1.12, -0.28, -2.2, 2.91, 11, "cabbage", 0.24, 0.85)]
    o += [kit.pipe([(-2.4, 1.8, HIGH), (-2.4, 1.8, 6.4)], 0.08, rust(), False), kit.cyl(0.14, 0.05, (-2.4, 1.8, 6.43), r2=0.03, mat=rust()), None]
    o += wash((3.35, f - 0.05, HIGH + 2.2), (0.0, g + 0.02, HIGH + 1.05), COOL, 14, 0.1) + [put("ibc", (2.2, 1.35, 2 * HIGH), 0, size=1.5), rod((-0.4, 1.9, 2 * HIGH), (-0.4, 1.9, 2 * HIGH + 1.7), 0.022), dish((-0.4, 1.8, 2 * HIGH + 1.0), 0.45, 20, 64), yagi((-0.4, 1.9, 2 * HIGH + 1.65), 1.1, 6, -30)]
    return o + [put("wooden_crate_02", (0.55, f - 0.45, 0), 8, 0.9), put("metal_jerrycan", (0.45, f - 1.0, 0), 40), put("sack", (2.6, f - 0.35, 0), 10, size=0.7), put("plastic_crate_01", (2.95, f - 0.8, 0), 30), kit.box((0.95, 0.4, 0.14), (1.62, f - 0.24, 0), bevel=0.02, mat=conc2())] + weeds(6, (0.2, f - 0.3, 3, f - 0.1), 0, 15, (0.2, 0.4))

@prop(H2)
def container_home_4():
    f = -WIDE / 2; o = container(color="#48636b", front=False, doors=False, side=((-0.6, 0.8, 0.6, 1.7),)) + [_at(kit.join(every(window(0.0, 0.92, 1.1, 0.85, 0, seed=9))), (LONG / 2 - 0.02, 0, 0), 90)]
    # One long side is cut away: a room, lit, with its owner's things in it.
    o += [planks(5.8, 2.2, (0, 0, 0.12), wood(), 11, 0.03, seed=141), planks(5.75, 2.2, (0, WIDE / 2 - 0.13, 1.25), ply(), 6, 0.02, seed=142, rot=(90, 0, 0))]
    o += [put("vintage_day_bed", (-1.95, 0.5, 0.15), 0, 0.95, fade=0.6, grime=0.4), put("wooden_table_02", (0.3, 0.1, 0.15), 4, 0.95, grime=0.4), put("painted_wooden_chair_01", (0.95, -0.35, 0.15), 200, grime=0.4), put("television_02", (1.9, 0.65, 0.95), 190), put("ClassicNightstand_01", (1.9, 0.7, 0.15), 180, 1.1, grime=0.4), put("barrel_stove", (2.55, 0.2, 0.15), 0, 0.85, rust=0.4, grime=0.4), kit.pipe([(2.55, 0.4, 0.8), (2.55, 0.4, 3.5)], 0.06, rust(), False), kit.cyl(0.12, 0.05, (2.55, 0.4, 3.52), r2=0.03, mat=rust())]
    o += [put("vintage_electric_kettle", (0.15, 0.1, 0.87), 10, 0.8), *bowls((0.55, 0.0, 0.87), 3), put("book_encyclopedia_set_01", (-0.6, 0.9, 0.15), 180, 1), paper(0.4, 0.55, (-0.4, WIDE / 2 - 0.16, 1.6), seed=9), paper(0.3, 0.4, (0.15, WIDE / 2 - 0.16, 1.55), seed=10, color="#7f8a86"), kit.box((2.1, 1.3, 0.02), (0.3, -0.2, 0.16), bevel=0.005, mat=cloth("#7a3b30")), put("vintage_suitcase", (-2.4, -0.55, 0.15), 10, 0.7), put("rubber_boots", (2.0, -0.85, 0.15), 10)]
    o += lamp_at(0.3, -0.9, 1.9, 2.5, "#7a3b30")
    o += [hang(1.1, 2.2, (-2.45, f + 0.06, 2.42), cloth("#5a4a63"), 6, 0.1, n=30), hang(0.6, 2.2, (2.6, f + 0.06, 2.42), cloth("#5a4a63"), 9, 0.1), rod((-2.9, f + 0.06, 2.42), (2.9, f + 0.06, 2.42), 0.014)]
    # A garden on the roof under a scrap of awning.
    o += [put("planter_box_02", (-1.9 + 1.35 * i, 0.75, HIGH), 0, 1, grime=0.4) for i in range(3)] + beans(-2.35, -1.45, 0.8, HIGH + 0.36, 0.8, 23, 0.18) + crop(-1.0, -0.1, 0.75, HIGH + 0.43, 21, "cabbage", 0.24, 0.85) + crop(0.35, 1.25, 0.75, HIGH + 0.42, 22, "lettuce", 0.2, 0.85) + [put("plastic_monobloc_chair_01", (1.5, -0.4, HIGH), 30, grime=0.6), put("Lantern_01", (2.4, -0.9, HIGH + 1.0), 0, 1.1), beam((2.4, -0.9, HIGH), (2.4, -0.9, HIGH + 1.0), 0.06, mat=board()), kit.ball(0.05, (2.4, -0.9, 3.72), mat=bulb("#ff9a4a")), put("ladder_sectioned_01", (-2.75, f - 0.28, 0), 0, 1.25, (-10, 0), grime=0.4)]
    o += [rod((x, y, HIGH), (x, y, HIGH + z), 0.02) for x, y, z in ((0.4, 1.1, 1.9), (2.8, 1.1, 1.9), (0.4, -1.0, 1.55), (2.8, -1.0, 1.55))] + [tarp([(0.3, 1.15, HIGH + 1.92), (2.9, 1.15, HIGH + 1.92), (2.95, -1.2, HIGH + 1.55), (0.25, -1.2, HIGH + 1.55)], 0.2, 0.022, seed=17, mat=cloth("#a88a3e"))]
    return o + rail([(-2.95, f + 0.05, HIGH), (0.3, f + 0.05, HIGH)], 0.7, r=0.014) + [kit.box((1.6, 0.5, 0.14), (0.4, f - 0.28, 0), bevel=0.02, mat=wood()), put("planter_pot_clay", (1.7, f - 0.3, 0), 0, 0.9, grime=0.3)]

def hammock(a, b, z, drop=0.5, colors=("#7a3b30", "#a19c8e"), seed=0):
    """Hangs along x from a to b, both (x, y), tied at height z."""
    L = b[0] - a[0]; fn = lambda u, v: (a[0] + L * (0.12 + 0.76 * u), a[1] + (b[1] - a[1]) * u + (v - 0.5) * 0.95 * (0.35 + 0.65 * math.sin(math.pi * u) ** 0.6), z - drop * math.sin(math.pi * (0.12 + 0.76 * u)) + 0.42 * (v - 0.5) ** 2 + 0.01 * math.sin(u * 40) * abs(v - 0.5))
    o = kit.grid(fn, 40, 20, 0.004, cloth(colors[0])); o.data.materials.append(cloth(colors[1]))
    for k, f in enumerate(o.data.polygons): f.material_index = int((k // 40) / 2.5) % 2
    return [o] + [kit.cable(p, fn(u, v), 0.0, 0.006, rope()) for p, u in (((a[0], a[1], z + 0.05), 0), ((b[0], b[1], z + 0.05), 1)) for v in (0.05, 0.35, 0.65, 0.95)]

def parasol(x, y, z, r=1.25, h=2.1, colors=("#a75c2e", "#a19c8e"), lean=9):
    """A sunshade from a beach that is gone, eight ribs, one panel patched."""
    def fn(u, v): a = 2 * math.pi * u; sag = abs(math.sin(4 * a)); q = r * v * (1 - 0.07 * sag); return q * math.cos(a), q * math.sin(a), h - 0.46 * v ** 1.35 - 0.05 * sag * v
    o = kit.grid(fn, 96, 10, 0.004, cloth(colors[0])); o.data.materials.append(cloth(colors[1])); o.data.materials.append(cloth("#3f5f7d"))
    for k, f in enumerate(o.data.polygons): i = int((k % 96) / 12); f.material_index = 2 if i == 6 else i % 2
    rim = [hang(2 * math.pi * r / 8 * 0.9, 0.13, (0, 0, 0), cloth(colors[i % 2]), i, 0.02, torn=0.5, n=10) for i in range(8)]
    for i, c in enumerate(rim): t = math.radians(45 * i + 22.5); c.data.transform(Matrix.Translation((r * 0.9 * math.cos(t), r * 0.9 * math.sin(t), h - 0.52)) @ Matrix.Rotation(t + math.pi / 2, 4, "Z"))
    o = kit.join([o, *rim, rod((0, 0, 0), (0, 0, h + 0.08), 0.022, steel()), kit.ball(0.035, (0, 0, h + 0.1), mat=wood())]); o.data.transform(Matrix.Translation((x, y, z)) @ Euler((math.radians(lean), math.radians(-lean * 0.6), 0)).to_matrix().to_4x4()); return [o, kit.cyl(0.2, 0.16, (x, y, z), mat=conc2())]

def windmill(x, y, z, h=1.9, turn=35):
    """A small generator turned by three blades cut from a road sign."""
    y0 = flat("#a88a3e", rust=0.4, wear=0.4, grime=0.3); o = [kit.cyl(0.075, 0.34, (0, 0.17, 0), (90, 0, 0), mat=coat("#4b5a52")), kit.cyl(0.06, 0.07, (0, -0.17, 0), (90, 0, 0), r2=0.02, mat=iron()), kit.box((0.02, 0.5, 0.025), (0, 0.4, -0.012), mat=steel()), kit.prism([(0.5, -0.05), (0.85, -0.2), (0.85, 0.2), (0.5, 0.05)], 0.008, (0, 0, 0), (0, 0, 0), 0, y0)]
    v = o[-1]; v.data.transform(Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    for k in range(3): b = kit.prism([(-0.035, 0.06), (0.05, 0.06), (0.075, 0.3), (0.03, 0.78), (-0.02, 0.78)], 0.007, mat=y0 if k else coat("#8a3f33")); b.data.transform(Matrix.Rotation(math.radians(120 * k + 18), 4, "Y") @ Matrix.Translation((0, -0.2, 0)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(14), 4, "Y")); o.append(b)
    o = kit.join(o); o.data.transform(Matrix.Translation((x, y, z + h)) @ Matrix.Rotation(math.radians(turn), 4, "Z"))
    return [o, rod((x, y, z), (x, y, z + h), 0.028, steel())] + [kit.cable((x, y, z + h * 0.8), (x + dx, y + dy, z), 0.02, 0.005, steel()) for dx, dy in ((-0.8, 0.3), (0.7, 0.4), (0.1, -0.9))]

@prop(H3)
def container_home_5():
    # Closed, with an awning of cloth, a hammock and a small mill on the roof.
    f = -WIDE / 2; o = container(color="#7b7767", seed=5, holes=((1.4, 0, 2.5, 2.15), (-2.0, 0.9, -0.8, 1.74)))
    o += door(1.95, f + 0.02, 0.12, 0.9, 2.02, "#3f5f7d") + window(-1.4, 0.98, 1.25, 0.82, f, "#ffc070", cloth_="#4f6a4e", seed=7) + [kit.box((1.0, 0.45, 0.16), (1.95, f - 0.25, 0), bevel=0.02, mat=wood())]
    o += awning_flat((0.75, 3.0), f, 2.5, 2.04, 1.3) + lamp_at(1.15, f - 0.35, 1.98, 2.24, "#7a3b30")
    o += [put("painted_wooden_bench", (-1.45, f - 0.36, 0), 0, 1, grime=0.5), *bowls((-1.0, f - 0.36, 0.46), 1, color="#7a3b30"), put("wooden_bucket_01", (-2.6, f - 0.3, 0), 0), put("watering_can_metal_01", (0.55, f - 0.3, 0), 40), planks(1.4, 0.16, (-1.4, f - 0.1, 0.9), wood(), 1, 0.025, seed=151)]
    for i in range(5): x = -1.95 + 0.27 * i; o += [kit.cyl(0.05, 0.11, (x, f - 0.1, 0.93), seg=14, mat=(tin(), rust(), steel())[i % 3]), put(rosette(f"lettuce_{i % 2}"), (x, f - 0.1, 1.03), 50 * i, 0.42)]
    r = random.Random(6)
    for i in range(16): o.append(kit.cyl(r.uniform(0.045, 0.07), 0.42, (0.1 + 0.13 * (i % 6) + 0.065 * (i // 6 % 2) - 0.75, f - 0.08, 0.06 + 0.11 * (i // 6)), (90, 0, r.uniform(-4, 4)), seg=10, mat=board()))
    o += [rod((x, 0.35, HIGH), (x, 0.35, HIGH + 1.25), 0.03) for x in (-2.75, 0.15)] + hammock((-2.75, 0.35), (0.15, 0.35), HIGH + 1.15) + [kit.box((0.42, 0.34, 0.1), (-2.02, 0.35, HIGH + 0.74), (0, 24, 6), 0.045, cloth("#8c8f86"))]
    o += windmill(1.35, 0.55, HIGH) + [kit.cyl(0.07, 0.8, (2.6, 0.75, HIGH - 0.03), mat=rust()), kit.cyl(0.13, 0.05, (2.6, 0.75, HIGH + 0.78), r2=0.03, mat=rust()), put("wooden_crate_01", (0.55, -0.35, HIGH), 15, 0.8), put("boombox", (0.55, -0.35, HIGH + 0.3), 10, 0.9, grime=0.4), put("vintage_oil_lamp", (-1.2, -0.45, HIGH), 0, 0.9), put("old_tyre", (2.35, -0.5, HIGH + 0.02), 0, 0.9, (90, 0)), kit.cable((1.35, 0.55, HIGH + 0.9), (2.9, f + 0.05, HIGH - 0.1), 0.2, 0.009, rubber())]
    return o + [text("8008", 0.26, (-0.2, f - 0.0, 2.15), mat=flat("#3a3a36", grime=0.4, wet=0.5))] + weeds(6, (-3, f - 0.35, 0.4, f - 0.12), 0, 55, (0.2, 0.4))

def awning_flat(xs, f, z1, z0, out):
    """Striped cloth on two poles over a door."""
    a, b = xs; return [tarp([(a, f + 0.02, z1), (b, f + 0.02, z1), (b + 0.05, f - out, z0), (a - 0.05, f - out, z0 - 0.02)], 0.1, 0.03, 40, 23, cloth("#4f6a4e"), stripes=(8, cloth("#a19c8e"))), rod((a, f - out + 0.05, 0), (a, f - out + 0.05, z0), 0.02), rod((b, f - out + 0.05, 0), (b, f - out + 0.05, z0 + 0.02), 0.02), rod((a - 0.05, f - out + 0.05, z0 - 0.02), (b + 0.05, f - out + 0.05, z0), 0.016)]

@prop(H3)
def container_home_6():
    # Open on its long side: the room of two children and whoever minds them.
    f = -WIDE / 2; o = container(color="#46594a", seed=6, front=False, doors=False, side=((-0.6, 0.8, 0.6, 1.7),)) + [_at(kit.join(every(window(0.0, 0.92, 1.1, 0.85, 0, seed=12))), (LONG / 2 - 0.02, 0, 0), 90)]
    o += [planks(5.8, 2.2, (0, 0, 0.12), wood(), 11, 0.03, seed=161), planks(5.75, 2.2, (0, WIDE / 2 - 0.13, 1.25), ply(), 6, 0.02, seed=162, rot=(90, 0, 0))]
    # Two beds, one above the other, near the light.
    x0, x1, y = -2.55, -0.55, 0.0; o += [beam((x, y + d, 0.12), (x, y + d, 1.6), 0.07, mat=board()) for x in (x0, x1) for d in (-0.42, 0.42)]
    for z, c, p in ((0.4, "#3f5f7d", "#a19c8e"), (1.12, "#a75c2e", "#8c8f86")): o += [planks(x1 - x0, 0.84, ((x0 + x1) / 2, y, z), board(), 5, 0.03, seed=int(z * 10)), kit.box((x1 - x0 - 0.08, 0.78, 0.11), ((x0 + x1) / 2, y, z + 0.03), bevel=0.05, mat=cloth("#8f897a")), kit.box((1.3, 0.85, 0.09), (-1.25, y - 0.02, z + 0.09), (0, 0, 2), 0.045, cloth(c)), kit.box((0.34, 0.5, 0.11), (-2.3, y, z + 0.12), (0, 8, 4), 0.05, cloth(p))]
    o += [beam((x1 - d, y - 0.46, 0.12), (x1 - d, y - 0.46, 1.5), 0.045, mat=board()) for d in (0.04, 0.42)] + [beam((x1 - 0.42, y - 0.46, z), (x1 - 0.04, y - 0.46, z), 0.04, mat=board()) for z in (0.35, 0.65, 0.95, 1.25)]
    # Their drawings hang across the front like washing.
    r = random.Random(3); line = lambda x: (x, f - 0.02, 2.34 - 0.14 * (1 - ((x - 0.75) / 1.55) ** 2)); o += [kit.cable((-0.8, f - 0.02, 2.34), (2.3, f - 0.02, 2.34), 0.14, 0.006, rope())]
    for i in range(8):
        x, _, z = line(-0.55 + 0.36 * i); o += [paper(0.25, 0.21, (x, f - 0.03, z - 0.12), lines=0, seed=170 + i, color=r.choice(("#b3aa90", "#a4a99c", "#b5a27c")))]
        for j in range(3): c = flat(("#8a3f33", "#3f5f7d", "#4f6a4e", "#a88a3e")[(i + j) % 4], name=f"crayon{(i + j) % 4}", vary=0.05); o.append(kit.box((r.uniform(0.04, 0.11), 0.004, r.uniform(0.03, 0.08)), (x + r.uniform(-0.06, 0.06), f - 0.05, z - 0.2 + r.uniform(0, 0.1)), (0, r.uniform(-60, 60), 0), 0, c))
    o += [put("SchoolDesk_01", (0.55, 0.05, 0.15), 160, 1, grime=0.4), put("vintage_oil_lamp", (0.4, 0.1, 0.9), 0, 0.8), kit.box((2.1, 1.1, 0.02), (0.6, -0.45, 0.16), bevel=0.005, mat=cloth("#4a5f6b")), put("football", (-0.1, -0.75, 0.18), 0, 1, grime=0.5), put("rubber_boots", (1.75, -0.95, 0.15), 200, 0.7), *[_at(kit.box((0.24, 0.18, 0.004), (0, 0, 0), bevel=0, mat=flat(c, name="sheet" + c)), (x, y_, 0.185), t) for x, y_, t, c in ((0.95, -0.7, 20, "#b3aa90"), (1.25, -0.55, -35, "#a4a99c"), (0.6, -0.85, 70, "#b5a27c"))]]
    o += lamp_at(-0.5, -0.75, 1.95, 2.5, "#4b5a52") + [hang(0.55, 2.2, (-2.65, f + 0.06, 2.42), cloth("#a88a3e"), 6, 0.1), hang(0.95, 2.2, (2.4, f + 0.06, 2.42), cloth("#a88a3e"), 9, 0.1, n=30), rod((-2.9, f + 0.06, 2.42), (2.9, f + 0.06, 2.42), 0.014)]
    # The roof is a beach.
    o += parasol(-1.35, 0.1, HIGH) + [put("Rockingchair_01", (-2.3, -0.3, HIGH), 25, 0.9, grime=0.5), put("wooden_crate_02", (-1.5, -0.65, HIGH), 85, 0.8), put("lifebuoy", (0.35, 0.95, HIGH + 0.05), 0, 0.9, (8, 0), grime=0.5), drum((2.45, 0.6, HIGH), "red"), drum((1.75, 0.72, HIGH), "blue"), kit.pipe([(1.75, 0.5, HIGH + 0.1), (1.75, f + 0.1, HIGH + 0.06), (1.75, f - 0.06, HIGH - 0.1), (1.75, f - 0.08, 1.0)], 0.028, steel(), False), put("wooden_bucket_02", (1.75, f - 0.25, 0), 0, 1.1), put("ladder_sectioned_01", (2.8, f - 0.28, 0), 0, 1.25, (-10, 0), grime=0.4)]
    return o + rail([(-0.2, f + 0.05, HIGH), (2.95, f + 0.05, HIGH)], 0.7, r=0.014) + [kit.box((1.6, 0.5, 0.14), (-0.9, f - 0.28, 0), bevel=0.02, mat=wood()), put("old_tyre", (-2.5, f - 0.35, 0), 0, 0.9, (90, 0)), *crop(-2.5, -2.45, f - 0.35, 0.12, 9, "lettuce", 0.3, 0.8)[:1]]

# ================================================================ gate and ramps

G = "halfway_gate"

def tyre_wheel(x, y, z=0.5, r=0.5, w=0.28):
    return [kit.lathe([(r * 0.55, -w / 2), (r * 0.93, -w / 2), (r, -w * 0.36), (r, w * 0.36), (r * 0.93, w / 2), (r * 0.55, w / 2)], (x, y, z), (90, 0, 0), 28, rubber()), kit.lathe([(0, -0.02), (r * 0.3, -0.04), (r * 0.5, 0.0), (r * 0.58, w / 2 - 0.02), (r * 0.5, w / 2 - 0.02)], (x, y, z), (90, 0, 0), 20, rust())]

@prop(G)
def gate_halfway():
    # Left: a wall of sheets on a frame with a watch post. Right: the bus that rolls across.
    m = [tin(), rust(), coat("#48636b"), coat("#7d4a35"), tin()]
    o = [sheets(6.5, 3.3, (-5.75, -0.42, 0), seed=151, mats=m, ragged=0.22), sheets(6.4, 2.6, (-5.75, 0.55, 0), seed=152, mats=m)] + [kit.box((0.16, 0.16, 3.4), (x, 0.1, 0), mat=iron()) for x in (-8.9, -7.3, -5.7, -4.1)] + [beam((-9.0, 0.0, z), (-2.6, 0.0, z), 0.12, mat=iron()) for z in (0.6, 1.9, 3.1)]
    o += [beam((-9.0 + 2.1 * i, -0.47, 0.35), (-7.2 + 2.1 * i, -0.47, 2.9), 0.1, 0.03, board()) for i in range(3)] + [_at(road_sign(2.0, 2.5, "#2f5a48", (("arrow", 0, 0.1, 1.5, 45),), 14, bend=0.03), (-7.72, -0.5, 0.75)), sign("HALFWAY", 3.4, 0.95, (-4.75, -0.56, 2.7), "#3a4b57", "#d3cdb8", 0.74), text("LAMP LIT  -  GATE OPEN", 0.24, (-4.75, -0.56, 1.8), mat=flat("#c9c0a6", grime=0.4), font="BarlowCondensed-SemiBold")]
    o += [kit.pipe([(-9.0 + 6.4 * i / 60, 0.05 + 0.16 * math.sin(i * 1.3), 3.5 + 0.16 * math.cos(i * 1.3)) for i in range(61)], 0.008, steel())]
    # Watch post over the wall.
    o += [kit.box((0.12, 0.12, 5.9), (x, y, 0), mat=iron()) for x in (-8.7, -6.7) for y in (-0.55, 0.95)] + [planks(2.4, 1.9, (-7.7, 0.2, 3.7), wood(), 10, 0.05, seed=153)] + [sheets(2.3, 0.95, (-7.7, -0.68, 3.72), seed=154, mats=m), sheets(1.7, 0.95, (-6.62, 0.2, 3.72), (0, 0, 90), seed=155, mats=m), _at(sheets(2.9, 2.5, (0, 0, 0), (-80, 0, 0), seed=156, mats=[tin(), rust()]), (-7.7, -1.0, 5.72))]
    o += [put("portable_searchlight", (-7.6, -0.72, 4.75), 0, 1.6, grime=0.3), kit.cyl(0.1, 0.02, (-7.6, -0.95, 4.98), (90, 0, 0), mat=bulb("#e8f2ff")), put("wooden_stool_01", (-7.9, 0.3, 3.76), 0), put("horns", (-8.75, 0.95, 5.0), 40, size=1.9, grime=0.3)]
    # The arch with its lamps.
    o += [m_ for x in (-2.75, 2.75) for m_ in (kit.box((0.08, 0.34, 5.0), (x - 0.15, 0, 0), bevel=0.01, mat=rust()), kit.box((0.08, 0.34, 5.0), (x + 0.15, 0, 0), bevel=0.01, mat=rust()), kit.box((0.26, 0.05, 5.0), (x, 0, 0), bevel=0.01, mat=rust()), kit.box((0.6, 0.6, 0.3), (x, 0, 0), bevel=0.04, mat=conc2()))] + mast_beam((-2.9, 0, 4.75), (2.9, 0, 4.75)) + [sheets(4.2, 0.62, (0, -0.3, 4.62), seed=158, mats=[coat("#6b3527"), coat("#6b3527"), rust()], ragged=0.03), text("EXIT 41", 0.42, (0, -0.36, 4.95), mat=flat("#d3b36a", grime=0.3))]
    for x in (-2.3, 2.3): o += [rod((x, -0.3, 4.75), (x, -1.2, 4.7), 0.022)] + shade((x, -1.2, 4.35), 0.18, "#4b5a52", 0.35)
    o += [kit.cable((-2.75, -0.3, 4.9), (2.75, -0.3, 4.9), 0.5, 0.012, rubber())] + bare((0, -0.3, 4.28), 0.05) + bare((-1.4, -0.3, 4.4), 0.045) + bare((1.4, -0.3, 4.4), 0.045)
    # The bus, plated, on a rail.
    b = put("bus", (7.08, 0.0, 0.12), 90, size=8.0, axis=1, fade=0.25, tint="#a8a48c", rust=0.45, streaks=0.5, grime=0.5); lo, hi = extent(BANK["bus"]); b.scale = (2.36 / (hi[0] - lo[0]), b.scale.y, 2.84 / (hi[2] - lo[2])); o.append(b); up = 2.94
    f = -1.14; o += [sheets(2.5, 1.2, (4.3, f - 0.1, 0.55), seed=161, mats=[rust(), tin()]), sheets(3.3, 1.05, (7.6, f - 0.1, 0.5), seed=162, mats=[coat("#7d4a35"), tin(), rust()]), sheets(1.6, 0.9, (9.75, f - 0.08, 1.5), seed=163, mats=[tin()])] + [beam((3.2 + 1.55 * i, f - 0.14, 1.75), (4.1 + 1.55 * i, f - 0.14, 2.55), 0.08, 0.025, board()) for i in range(5)] + [kit.box((9.0, 0.16, 0.12), (6.6, y, 0), bevel=0.01, mat=rust()) for y in (-0.95, 0.95)]
    o += [text("RING FOR THE GATE", 0.26, (7.2, f - 0.18, 1.12), mat=flat("#c9c0a6", grime=0.4), font="StardosStencil-Bold"), kit.cyl(0.11, 0.05, (4.0, f - 0.2, 0.95), (90, 0, 0), mat=bulb("#ffe2b0")), kit.cyl(0.14, 0.08, (4.0, f - 0.13, 0.95), (90, 0, 0), mat=iron())]
    o += [put("vintage_suitcase", (5.0, 0.2, up), 20, 0.9), put("old_tyre", (6.2, 0.1, up), 0, 1, (90, 0)), put("sofa_02", (8.2, 0.2, up), 185, 0.95, fade=0.6, grime=0.5), tarp([(6.9, 1.1, 5.0), (9.5, 1.1, 5.0), (9.5, -0.9, 4.75), (6.9, -0.9, 4.75)], 0.22, 0.05, seed=8, mat=cloth("#8a3f33")), *[rod((x, y, 2.6), (x, y, z), 0.022) for x in (6.9, 9.5) for y, z in ((1.1, 5.0), (-0.9, 4.75))]]
    o += [put("concrete_road_barrier", (-3.2, -1.15, 0), 8), put("concrete_road_barrier_02", (-4.9, -1.1, 0), 90), drum((-7.0, -0.95, 0), "red"), drum((-7.6, -1.05, 0), "old"), put("old_tyre", (3.2, -1.7, 0.0), 10, 1, (90, 0)), rubble(40, 1.4, (-6.0, -1.1, 0), seed=164)] + weeds(12, (-8.9, -0.85, -3.2, -0.6), 0, 165, (0.25, 0.5))
    return o

@prop(G)
def gate_halfway_y(): return _at_all(gate_halfway(), (0, 0, 0), 90)

def mast_beam(a, b, h=0.45, mat=None):
    """A lattice girder along x."""
    m = mat or iron(); a, b = Vector(a), Vector(b); up = Vector((0, 0, h)); n = max(2, round((b - a).length / 0.5)); o = [rod(a, b, 0.03, m), rod(a + up, b + up, 0.03, m)]
    return o + [rod(a.lerp(b, i / n) + up * (i % 2), a.lerp(b, (i + 1) / n) + up * ((i + 1) % 2), 0.016, m) for i in range(n)]

@prop(G)
def sign_exit41():
    o = [kit.box((0.24, 0.24, 6.3), (x, 0.05, 0), bevel=0.02, mat=steel()) for x in (-2.35, 2.35)] + [kit.box((0.5, 0.5, 0.35), (x, 0.05, 0), bevel=0.03, mat=conc2()) for x in (-2.35, 2.35)] + [beam((-2.6, 0.0, z), (2.6, 0.0, z), 0.1, mat=steel()) for z in (3.9, 5.7)]
    g = flat("#2f5a48", name="green", fade=0.85, rust=0.35, streaks=0.45, grime=0.4, wear=0.4); w = flat("#c4c2b2", name="refl", grime=0.35, rust=0.25)
    b = kit.join([kit.box((5.0, 0.04, 2.3), (0, -0.09, 3.65), bevel=0.015, mat=g), *[kit.box((4.84, 0.004, 0.045), (0, -0.113, z), bevel=0, mat=w) for z in (3.73, 5.82)], *[kit.box((0.045, 0.004, 2.12), (x, -0.113, 3.73), bevel=0, mat=w) for x in (-2.4, 2.4)], text("EXIT", 0.95, (-1.15, -0.115, 5.22), mat=w, font="Overpass", bold=0.02), text("41", 2.1, (1.3, -0.115, 4.8), mat=w, font="Overpass", bold=0.035), text("HALFWAY", 0.85, (-1.05, -0.115, 4.18), mat=flat("#d9b45a", grime=0.2), font="CoveredByYourGrace", bold=0.01), kit.box((2.2, 0.003, 0.05), (-1.1, -0.114, 4.66), (0, 3, 0), 0, w)])
    b.data.transform(Matrix.Rotation(math.radians(2.6), 4, "Y")); o.append(b)
    o += [rod((0, 0, 3.75), (0, -0.7, 3.42), 0.022), _at(kit.join([kit.box((0.42, 0.18, 0.12), rot=(-52, 0, 0), bevel=0.02, mat=coat("#6d7168")), kit.box((0.36, 0.13, 0.012), (0, 0.095, 0.075), (-52, 0, 0), 0, bulb("#ffe0b0"))]), (0, -0.72, 3.4)), kit.cable((2.35, 0, 3.6), (0, -0.05, 3.75), 0.2, 0.012, rubber()), rod((-0.9, 0, 3.75), (-0.9, -0.7, 3.42), 0.022)]
    return o + [rubble(16, 0.7, (-2.3, -0.2, 0), seed=171)] + weeds(9, (-2.8, -0.45, -1.9, 0.4), 0, 172, (0.3, 0.55)) + weeds(9, (1.9, -0.45, 2.8, 0.4), 0, 173, (0.3, 0.55)) + [hang(0.35, 0.8, (2.35, -0.12, 3.4), cloth("#8a3f33"), 2, 0.06, torn=0.6, n=8)]

D4 = "halfway_deck_4"

def ramp(z0, z1):
    """A retaining wall 8 m long with a road behind it, from height z0 at the left to z1 at the right."""
    top = lambda x: z0 + (z1 - z0) * (x + 4) / 8; o = []
    side = lambda y, t, m, a=0.0: kit.prism([(-4, -a), (4, -a), (4, max(0.05, top(4)) + (0.0)), (-4, top(-4))], t, (0, y, 0), (90, 0, 0), 0.02, m)
    o += [side(-1.62, 0.36, tex("rampwall", "concrete_wall_008", 0.35, (0.78, 0.85, 0.94), fade=0.45, streaks=0.5, grime=0.6, moss=0.3)), side(2.0, 3.65, conc())]
    ang = math.degrees(math.atan2(z1 - z0, 8)); r = kit.box((8.0 / math.cos(math.radians(ang)), 3.4, 0.05), (0, 0.2, 0), bevel=0.004, mat=asphalt()); r.data.transform(Matrix.Translation((0, 0, (z0 + z1) / 2)) @ Matrix.Rotation(-math.radians(ang), 4, "Y")); o.append(r)
    def edge(y, h, t): p = kit.box((8.0 / math.cos(math.radians(ang)), t, h), (0, y, 0), bevel=0.03, mat=conc2()); p.data.transform(Matrix.Translation((0, 0, (z0 + z1) / 2)) @ Matrix.Rotation(-math.radians(ang), 4, "Y")); return p
    o += [edge(-1.78, 0.75, 0.3), edge(1.85, 0.75, 0.26)] + [kit.box((0.02, 0.012, max(0.1, top(x) - 0.05)), (x, -1.985, 0), bevel=0, mat=flat("#1c1b19", vary=0)) for x in (-2, 0, 2)]
    for i in range(3): x = -3.0 + 2.0 * i; z = top(x) * 0.3; o += [kit.cyl(0.05, 0.16, (x, -1.95, z), (90, 0, 0), mat=rust()), kit.box((0.16, 0.004, z), (x, -1.985, 0), bevel=0, mat=flat("#5d5d55", moss=0.5, vary=0.4))]
    return o, top, ang

@prop(D4)
def ramp_wall_1():
    o, top, _ = ramp(2.1, 2.1)
    o += [rod((-2.4, -1.98, 2.5), (-2.4, -2.25, 2.55), 0.02)] + shade((-2.4, -2.25, 2.2), 0.15, "#7a3b30", 0.33)
    o += [kit.pipe([(-4, -2.02, 1.8), (-2.4, -2.02, 1.72), (0, -2.02, 1.85), (4, -2.02, 1.8)], 0.018, rubber()), kit.pipe([(-4, -2.05, 0.28), (4, -2.05, 0.28)], 0.06, coat("#5b6a60"), False), *[kit.box((0.05, 0.12, 0.2), (x, -2.03, 0.18), mat=iron()) for x in (-3.2, -0.6, 2.0)]]
    o += [paper(0.4, 0.55, (0.6 + 0.4 * i, -1.99, 0.72 + 0.05 * (i % 2)), seed=180 + i, color=("#a9a08a", "#7f8a86", "#94835a")[i % 3]) for i in range(4)] + [put("sedan", (-0.8, 0.2, 2.13), 82, size=4.3, axis=1, grime=0.5), put("concrete_road_barrier", (2.6, 0.6, 2.12), 98), rubble(40, 1.4, (1.8, -0.4, 2.12), seed=181), rubble(20, 0.8, (-3.2, -2.1, 0), seed=182, size=(0.02, 0.07))]
    return o + weeds(8, (-3.9, 1.3, 3.9, 1.6), 2.12, 183, (0.3, 0.6)) + weeds(10, (-3.9, -2.15, 3.9, -2.02), 0, 184, (0.2, 0.42))

@prop(D4)
def ramp_wall_2():
    o, top, ang = ramp(2.1, 0.1)
    o += [put("concrete_road_barrier", (2.9, 0.75, 0.42), 96), put("concrete_road_barrier_02", (2.7, -0.75, 0.42), 84), put("old_tyre", (1.2, 0.8, 0.86), 0, 1, (90, 14)), rubble(50, 1.6, (-1.5, 0.2, 1.48), seed=186)]
    return o + weeds(12, (-3.9, -2.15, 3.9, -2.02), 0, 187, (0.2, 0.42)) + [paper(0.4, 0.5, (-0.7, -1.99, 0.62), seed=188)]

@prop(D4)
def stair_scaffold():
    p = coat("#8a7430", rust=0.45); o = []; xs, ys = (-2.1, 1.5), (-0.8, 0.8)
    for x in xs + (-0.3,):
        for y in ys: o += [rod((x, y, 0.0), (x, y, 7.3), 0.026, p), kit.box((0.16, 0.16, 0.02), (x, y, 0), mat=iron())]
    for z in (0.3, 2.1, 4.2, 6.3, 7.25):
        for y in ys: o.append(rod((xs[0] - 0.1, y, z), (xs[1] + 0.1, y, z), 0.022, p))
        for x in xs + (-0.3,): o.append(rod((x, ys[0] - 0.08, z), (x, ys[1] + 0.08, z), 0.022, p))
    for k, z in enumerate((0.3, 2.1, 4.2)): o += [rod((xs[0], ys[0], z), (-0.3, ys[0], z + 1.8), 0.018, p) if k % 2 else rod((xs[1], ys[0], z), (-0.3, ys[0], z + 1.8), 0.018, p), rod((xs[1], ys[0], z), (xs[1], ys[1], z + 1.8), 0.018, p)]
    for k, (z, s) in enumerate(((2.13, 1), (4.23, -1), (6.33, 1))):
        ex = -1.65 if s > 0 else 1.05; o.append(planks(0.95, 1.5, (ex, 0, z), wood(), 8, 0.045, seed=190 + k, along="x"))
        x0, x1 = (1.0, -1.2) if s > 0 else (-1.2, 0.6); y = -0.4 if s > 0 else 0.4; o += stairs(x0, x1, y, z - 2.1 if k else 0, z + 0.02, 0.66)
    o += [planks(2.6, 1.5, (0.2, 0, 6.33), wood(), 8, 0.045, seed=195)] + lamp_at(-2.0, -0.95, 2.6, 3.0) + [rod((-2.1, -0.8, 3.0), (-2.0, -0.95, 3.0), 0.012), rod((1.5, -0.8, 5.95), (1.7, -0.95, 5.95), 0.012)] + lamp_at(1.7, -0.95, 5.6, 5.95, "#7a3b30")
    o += [hang(1.7, 2.0, (-1.2, -0.86, 4.15), cloth("#4f6a4e"), 5, 0.09, torn=0.5, n=26), hang(1.6, 1.0, (1.56, 0, 7.2), cloth("#3f5f7d"), 7, 0.08, 90, torn=0.4), sign("UP", 0.5, 0.3, (1.15, -0.88, 2.0), "#3a4b57", size=0.24), put("wooden_bucket_01", (0.9, 0.3, 6.38), 0, 0.8), put("plastic_crate_02", (-0.6, 0.3, 6.38), 10, grime=0.4), kit.pipe([(1.6, -0.86, 7.2), (1.62, -0.9, 3), (1.6, -0.9, 0.2)], 0.012, rope())]
    return o

# ================================================================ what the interchange was made into

W = "halfway_town"
INK, YELLOW, SOOT = "#c4c2b2", "#b08a2c", "#26241f"

def shape(kind, x, z, size, mat, turn=0, back=None):
    """A sign of the road, drawn flat in the xz plane around x, z: arrow, meal, pump, bed."""
    k = size; y = -0.012; flat_ = lambda pts, m=mat, d=0.004: kit.prism([(a * k, b * k) for a, b in pts], d, (0, 0, 0), (90, 0, 0), 0, m); bar = lambda a, b, w, h, m=mat, d=0.004: flat_([(a - w / 2, b), (a + w / 2, b), (a + w / 2, b + h), (a - w / 2, b + h)], m, d)
    if kind == "arrow": o = [bar(0, -0.5, 0.2, 0.62), flat_([(-0.36, 0.06), (0.36, 0.06), (0, 0.5)])]
    elif kind == "meal": o = [bar(-0.32 + d, 0.12, 0.055, 0.38) for d in (-0.13, 0, 0.13)] + [flat_([(-0.48, 0.12), (-0.16, 0.12), (-0.26, -0.04), (-0.38, -0.04)]), bar(-0.32, -0.5, 0.1, 0.5), flat_([(0.2, -0.5), (0.32, -0.5), (0.32, 0.5), (0.24, 0.42), (0.16, 0.2), (0.16, -0.02), (0.2, -0.06)])]
    elif kind == "pump": o = [bar(-0.1, -0.5, 0.56, 1.0), bar(-0.1, 0.12, 0.36, 0.24, back, 0.008), bar(-0.1, -0.5, 0.72, 0.09), kit.pipe([(0.18 * k, 0, -0.1 * k), (0.32 * k, 0, -0.12 * k), (0.33 * k, 0, -0.32 * k), (0.42 * k, 0, -0.32 * k), (0.43 * k, 0, 0.12 * k), (0.3 * k, 0, 0.32 * k)], 0.035 * k, mat, False)]
    else: o = [bar(0, -0.22, 1.0, 0.16), bar(-0.46, -0.42, 0.09, 0.72), bar(0.46, -0.42, 0.09, 0.4), bar(-0.27, -0.02, 0.24, 0.13), bar(0.1, -0.02, 0.6, 0.18)]
    o = kit.join(o); o.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Y")); return o

def road_sign(w, h, color="#2f5a48", draw=(), seed=0, edge=True, bend=0.05, ink=INK):
    """A panel off the highway in the xz plane, its foot at z 0, looking to -y. `draw` has words (s, size, x, z) and shapes (kind, x, z, size, turn), from its middle."""
    b = flat(color, name="road" + color, fade=0.85, rust=0.35, streaks=0.45, grime=0.4, wear=0.4); m = flat(ink, name="refl" + ink, grime=0.35, rust=0.25); hw, hh = w / 2, h / 2
    o = [kit.grid(lambda u, v: ((u - 0.5) * w, 0, v * h), 30, 20, 0.012, b)]
    if edge: o += [kit.box((w - 0.16, 0.004, 0.045), (0, -0.012, z), bevel=0, mat=m) for z in (0.08, h - 0.125)] + [kit.box((0.045, 0.004, h - 0.16), (x, -0.012, 0.08), bevel=0, mat=m) for x in (-hw + 0.1, hw - 0.1)]
    for d in draw:
        o.append(shape(d[0], d[1], hh + d[2], d[3], m, d[4] if len(d) > 4 else 0, b) if d[0] in ("arrow", "meal", "pump", "bed") else text(d[0], d[1], (d[2], -0.014, hh + d[3]), mat=m, font="Overpass", bold=0.02 * d[1]))
    o += [kit.cyl(0.022, 0.012, (sx * (hw - 0.3), -0.008, z), (90, 0, 0), seg=8, mat=rust()) for sx in (-1, 1) for z in (0.25, h - 0.25)]
    o = kit.join(o); rnd = random.Random(seed); cx, cz = rnd.choice((-hw, hw)), rnd.choice((0, h))
    for v in o.data.vertices: r = math.hypot(v.co.x - cx, v.co.z - cz); v.co.y += 0.012 * kit.noise3(v.co.x * 0.9 + seed, v.co.z * 0.9) + bend * 3 * max(0, 1 - r / 0.7) ** 2
    return o

def laid(o, at, slope=8, turn=0):
    """A panel of the xz plane laid down as a roof: `at` is the middle of its lower edge."""
    o.data.transform(Matrix.Translation(at) @ Euler((math.radians(slope - 90), 0, math.radians(turn))).to_matrix().to_4x4()); return o

def gooseneck(x, y, z, reach=0.9, high=0.8, color="#4b5a52"):
    """The lamp of a road sign, bent over from its upper edge."""
    return [kit.pipe([(x, y, z), (x, y, z + high * 0.8), (x, y - reach * 0.3, z + high), (x, y - reach, z + high * 0.9)], 0.02, steel())] + shade((x, y - reach, z + high * 0.9 - 0.2), 0.17, color)

@prop(W)
def halfway_food_roof():
    # The sign for food, taken down from the road, is the roof of the kitchen.
    lo, hi = 3.0, 3.0 + 3.5 * math.sin(math.radians(9))
    o = [laid(road_sign(6.6, 3.5, "#2f4d70", (("meal", -2.0, 0.05, 2.3), ("FOOD", 1.55, 0.95, 0.42), ("arrow", 2.55, -0.95, 0.95, 90), ("NEXT RIGHT", 0.5, 0.55, -0.95)), 5, bend=0.09), (0, -1.75, lo), 9)]
    y = lambda t: -1.75 + 3.5 * math.cos(math.radians(9)) * t; h = lambda t: lo + (hi - lo) * t
    o += [beam((-3.2, y(t), h(t) - 0.03), (3.2, y(t), h(t) - 0.03), 0.09, 0.12, iron()) for t in (0.12, 0.5, 0.88)]
    for sx in (-1, 1):
        for t in (0.1, 0.9): o += [kit.box((0.08, 0.16, h(t) - 0.1), (sx * 2.95, y(t), 0), bevel=0.008, mat=coat("#7b7f7c", rust=0.45, streaks=0.5)), kit.box((0.34, 0.34, 0.16), (sx * 2.95, y(t), 0), bevel=0.03, mat=conc2())]
        o += [beam((sx * 2.95, y(0.1), h(0.1) - 0.7), (sx * 2.95, y(0.35), h(0.35) - 0.12), 0.05, mat=iron())]
    o += gooseneck(-1.0, y(1.0), hi, 1.1, 0.95) + gooseneck(1.7, y(1.0), hi, 1.1, 0.95, "#7a3b30") + shade((0.6, -0.9, 2.35), 0.16, "#4b5a52", 0.75) + festoon((-3.1, -1.8, lo - 0.12), (3.1, -1.8, lo - 0.12), 11, 0.16, 4)
    o += [hang(0.5, 0.42, (-2.3 + 0.62 * i, -1.7, lo - 0.1), cloth(c), 30 + i, 0.04, torn=0.5, n=10) for i, c in enumerate(("#8a3f33", "#a88a3e"))] + [put("old_tyre", (3.0, 1.2, h(0.86) + 0.02), 0, 0.9, (81, 0)), put("wooden_bucket_01", (-2.75, 1.35, h(0.9) + 0.03), 0, 0.9), kit.pipe([(-2.95, y(0.9) - 0.1, 0.2), (-2.95, y(0.9) - 0.1, 3.3), (-1.0, y(1.0), hi)], 0.012, rubber())]
    return o

@prop(W)
def halfway_fuel_roof():
    # Two panels lapped like slates. It stands mirrored on the map, so it has no words.
    lo = 2.35; o = [laid(road_sign(2.1, 2.9, "#2f4d70", (("pump", 0.02, 0.0, 1.6),), 8), (-0.98, -1.45, lo), 12), laid(road_sign(2.1, 2.9, "#2f5a48", (("arrow", 0, 0.05, 1.7, 0),), 11, bend=0.09), (0.98, -1.45, lo + 0.03), 12)]
    hi = lo + 2.9 * math.sin(math.radians(12)); o += [beam((-1.95, y, z - 0.04), (1.95, y, z - 0.04), 0.08, mat=iron()) for y, z in ((-1.2, lo + 0.05), (1.15, hi - 0.05))]
    o += [rod((x, y, 0), (x, y, z), 0.03, coat("#7b7f7c", rust=0.45)) for x in (-1.85, 1.85) for y, z in ((-1.2, lo), (1.15, hi - 0.08))] + shade((0.3, -1.0, 1.95), 0.15, "#7a3b30", 0.5)
    return o + [put("small_lpg_tank", (1.55, 0.9, 0), 20), put("metal_jerrycan", (-1.5, -0.95, 0), 15), kit.lathe([(0.02, 0), (0.025, 0.1), (0.11, 0.2), (0.115, 0.21), (0.1, 0.2), (0.02, 0.1)], (1.5, -1.0, 0.0), mat=tin())]

SHOES = (("#7d2f28", "low"), ("#3b3a38", "boot"), ("#6b4a32", "boot"), ("#8b887c", "low"), ("#3c526b", "low"), ("#4e4a40", "low"), ("#8a6a3c", "boot"), ("#a3742f", "small"), ("#5b6b4d", "low"), ("#59393a", "small"))
def shoe(i):
    """A worn shoe with its heel at the origin and its toe to +x."""
    color, kind = SHOES[i]; key = f"shoe{i}"
    if key in BANK: return key
    l, k = (0.2, 0.8) if kind == "small" else (0.3, 1.0); half = lambda u: 0.053 * k * max(0.0, 1 - abs(2 * u - 1) ** 3.2) ** 0.5 * (0.88 + 0.2 * u)
    high = lambda u: k * (0.12 - 0.062 * max(0, min(1, (u - 0.35) / 0.5)) ** 1.3)
    up = kit.grid(lambda u, v: (l * u, half(u) * math.cos(math.pi * v), 0.022 + high(u) * math.sin(math.pi * v) ** 0.6 * (1 - abs(2 * u - 1) ** 8)), 18, 12, 0.0, cloth(color, grime=0.45)); n = 20
    foot = [(l * (0.5 - 0.5 * math.cos(math.pi * j / n)), half(0.5 - 0.5 * math.cos(math.pi * j / n)) * 1.08) for j in range(1, n)]; sole = kit.prism([(-0.004, 0)] + [(x, -y) for x, y in foot] + [(l + 0.006, 0)] + [(x, y) for x, y in foot[::-1]], 0.026, bevel=0.004, mat=flat("#2d2b29" if kind == "boot" else "#a09c8c", grime=0.5, name="sole" + kind))
    o = [up, sole, kit.cyl(0.036 * k, 0.006, (l * 0.27, 0, 0.022 + 0.116 * k), mat=flat("#1b1917", vary=0))] + [kit.box((0.008, 0.05 * k, 0.005), (l * (0.45 + 0.07 * j), 0, 0.022 + high(0.45 + 0.07 * j) - 0.002), bevel=0, mat=rope()) for j in range(4)]
    if kind == "boot": o.append(kit.lathe([(0.05, 0.05), (0.052, 0.14), (0.05, 0.24), (0.054, 0.26), (0.044, 0.255), (0.04, 0.12)], (0.075, 0, 0), seg=16, mat=cloth(color, grime=0.45)))
    BANK[key] = kit.join(o); return key

def hung_pair(i, x, y, z, rnd):
    """Two shoes on one lace over a wire at height z."""
    l = 0.2 if SHOES[i][1] == "small" else 0.3; o = []
    for s in (-1, 1): drop = rnd.uniform(0.1, 0.2); a = (x + s * 0.045, y - 0.02 - 0.02 * s, z - drop - l); o += [put(shoe(i), a, rnd.uniform(-70, 250), rnd.uniform(0.96, 1.06), (rnd.uniform(-12, 12), rnd.uniform(62, 84))), kit.pipe([(x, y, z + 0.008), (x + s * 0.03, y - 0.015, z - drop * 0.6), (a[0], a[1], z - drop - l * 0.25)], 0.0035, rope())]
    return o

@prop(W)
def halfway_shoes():
    # Everybody came on foot. Who stays hangs up the shoes.
    rnd = random.Random(12); m = coat("#7b7f7c", rust=0.45, streaks=0.5, grime=0.4); prof = [(0.0, 0.0), (-0.035, 0.02), (-0.075, 0.055), (-0.075, 0.09), (-0.03, 0.13), (-0.03, 0.18), (-0.075, 0.22), (-0.075, 0.255), (-0.035, 0.29), (0.0, 0.31)]
    o = [kit.grid(lambda u, v: ((u - 0.5) * 5.2, prof[round(v * 9)][0] - 0.1, 0.42 + prof[round(v * 9)][1]), 40, 9, 0.005, m)] + [kit.box((0.13, 0.17, 1.72), (x, 0.06, 0), (rnd.uniform(-2, 2), rnd.uniform(-2, 2), 0), 0.008, m) for x in (-2.35, 0.0, 2.35)] + [kit.cable((a, -0.02, z), (a + 2.35, -0.02, z), 0.05, 0.006, steel()) for a in (-2.35, 0.0) for z in (1.68, 1.2)]
    k = 0
    for z, y, step in ((1.66, -0.03, 0.2), (1.18, -0.05, 0.21), (0.76, -0.2, 0.3)):
        x = -2.2
        while x < 2.25:
            if not (z > 1.5 and abs(x - 1.1) < 0.12): o += hung_pair(rnd.randrange(len(SHOES)), x, y, z - 0.03 * (1 - ((x % 2.35) / 1.17 - 1) ** 2), rnd)
            x += step * rnd.uniform(0.8, 1.35); k += 1
    for i in range(13): x = -2.4 + 0.39 * i + rnd.uniform(-0.05, 0.05); j = rnd.randrange(len(SHOES)); t = rnd.uniform(-115, -65); o += [put(shoe(j), (x + d, -0.42 + rnd.uniform(-0.05, 0.05), 0), t + rnd.uniform(-8, 8), 1.0) for d in (0, 0.12)]
    o += [put("rubber_boots", (2.55, -0.3, 0), -30, 1.0), _at(kit.join([planks(1.75, 0.3, (0, 0, 0), board(), 1, 0.03, seed=5, rot=(90, 0, 0)), text("FAR ENOUGH", 0.21, (0, -0.046, 0.0), mat=flat("#c9c0a6", grime=0.35, wet=0.3), font="SairaStencilOne-Regular")]), (-1.18, -0.06, 1.93)), *[beam((x, 0.0, 1.6), (x, 0.0, 2.05), 0.05, mat=board()) for x in (-1.9, -0.45)]]
    o += [paper(0.09, 0.12, (x, -0.16, z), lines=2, seed=40 + i) for i, (x, z) in enumerate(((-1.6, 1.28), (-0.75, 0.86), (0.55, 1.3), (1.75, 1.32), (2.05, 0.84)))] + gooseneck(0.0, 0.06, 1.7, 0.6, 0.75)
    return o + [put("vintage_oil_lamp", (1.1, -0.62, 0), 0, 0.9), kit.ball(0.04, (1.1, -0.66, 0.24), (1, 1, 1.5), bulb("#ffb060"))] + weeds(8, (-2.5, 0.1, 2.5, 0.3), 0, 9, (0.2, 0.4))

@prop(W)
def halfway_shoes_y(): return _at_all(halfway_shoes(), (0, 0, 0), 90)

def mug():
    if "mug" not in BANK:
        e = flat("#bdb8a6", grime=0.3, rust=0.15, name="enamel"); r = 0.078; h = 0.17
        BANK["mug"] = kit.join([kit.lathe([(0, 0), (r * 0.94, 0), (r, 0.01), (r, h), (r * 0.93, h), (r * 0.9, 0.014), (0, 0.014)], seg=24, mat=e), kit.lathe([(r * 1.03, h - 0.012), (r * 1.05, h), (r * 0.92, h + 0.004), (r * 0.92, h - 0.012)], seg=24, mat=flat("#2f3f55")), kit.pipe([(r * 0.98, 0, h * 0.8), (r * 1.6, 0, h * 0.72), (r * 1.6, 0, h * 0.32), (r * 0.98, 0, h * 0.22)], 0.012, e)])
    return "mug"

@prop(W)
def halfway_cups():
    # Nine cups of diesel between dusk and dawn: the clock of the hold. Four are burned.
    o = [beam((x, 0.08, 0), (x, 0.08, 2.3), 0.12, mat=board()) for x in (-1.55, 1.55)] + [planks(3.1, 0.82, (0, 0.02, 1.72), wood(), 4, 0.03, seed=61, rot=(90, 0, 0)), planks(3.05, 0.26, (0, -0.12, 1.16), wood(), 1, 0.035, seed=62), rod((-1.4, -0.12, 1.86), (1.4, -0.12, 1.86), 0.014, iron())] + [beam((x, 0.0, 0.92), (x, -0.22, 1.14), 0.035, mat=board()) for x in (-1.3, 0, 1.3)]
    chalk = flat("#c4c0b2", name="chalk", wet=0.3, grime=0.2)
    for i in range(9):
        x = -1.2 + 0.3 * i; o.append(rod((x, -0.12, 1.86), (x, -0.12, 1.80), 0.007, iron()))
        if i < 4: o += [put(mug(), (x, -0.12, 1.35), 40 + 20 * i, 1, (180, 0)), kit.box((0.014, 0.004, 0.16), (x + 0.1, -0.028, 1.9), (0, 24, 0), 0, chalk)]
        else: o += [put(mug(), (x, -0.13, 1.6), 90, 1, (0, -68))]
    o += [text(s, 0.24, (x, -0.028, 2.03), mat=chalk, font="CoveredByYourGrace", bold=0.006) for s, x in (("DUSK", -1.22), ("DAWN", 1.22))]
    o += gooseneck(0.0, 0.1, 2.2, 0.75, 0.6) + [put("Barrel_01", (0.75, 0.05, 0.36), 0, 0.95, (0, 90)), *[beam((x, -0.32, 0), (x, 0.12, 0.4), 0.08, mat=board()) for x in (0.4, 1.1)], *[beam((x, 0.42, 0), (x, -0.02, 0.4), 0.08, mat=board()) for x in (0.4, 1.1)], put("metal_jerrycan", (-0.15, -0.2, 0), 30), put("wooden_stool_01", (-1.0, -0.35, 0), 12), kit.lathe([(0.02, 0), (0.025, 0.08), (0.1, 0.17), (0.105, 0.18), (0.09, 0.17), (0.02, 0.08)], (-0.55, -0.12, 1.18), mat=tin()), put("binder_notebook", (-1.0, -0.35, 0.46), 20, 1), rubble(12, 0.9, (0, 0, 0), seed=66, size=(0.02, 0.05))]
    return o


@prop(W)
def clinic_fridge():
    # The only refrigerator of the hold, seen from its door. The clean square is where the battery stood.
    white = flat("#bdb8a4", name="fridge", rust=0.36, streaks=0.6, grime=0.6, wear=0.4, vary=0.05); trim = flat("#8b8d8a", 0.8, name="trim", rust=0.35, grime=0.4); seal = rubber()
    o = [kit.box((0.62, 0.68, 1.66), (-0.04, 0, 0.09), bevel=0.035, mat=white), kit.box((0.54, 0.6, 0.09), (-0.05, 0, 0.0), bevel=0.004, mat=flat("#23221f", grime=0.5)), kit.box((0.02, 0.63, 1.58), (0.275, 0, 0.13), bevel=0.004, mat=seal)]
    o += [kit.box((0.075, 0.67, 1.12), (0.318, 0, 0.11), bevel=0.03, mat=white), kit.box((0.075, 0.67, 0.46), (0.318, 0, 1.255), bevel=0.03, mat=white)]
    for z0, z1 in ((0.72, 1.16), (1.3, 1.5)): o += [kit.pipe([(0.35, -0.25, z0), (0.4, -0.25, z0 + 0.03), (0.4, -0.25, z1 - 0.03), (0.35, -0.25, z1)], 0.013, trim)]
    o += [kit.box((0.008, 0.16, 0.03), (0.358, 0.14, 1.58), bevel=0.003, mat=trim), kit.cyl(0.014, 0.012, (0.352, -0.02, 1.6), (0, 90, 0), mat=bulb("#58f0a0"))]
    web = flat("#a8642a", name="web", grime=0.45, wet=0.3); z = 0.6
    o += [kit.box((0.008, 0.705, 0.05), (0.362, 0, z), bevel=0.002, mat=web), kit.box((0.008, 0.71, 0.05), (-0.36, 0, z), bevel=0.002, mat=web), *[kit.box((0.72, 0.008, 0.05), (0.0, y, z), bevel=0.002, mat=web) for y in (-0.35, 0.35)]]
    o += [kit.box((0.05, 0.13, 0.075), (0.385, 0.05, z - 0.012), bevel=0.008, mat=steel()), kit.cyl(0.02, 0.09, (0.41, 0.005, z + 0.026), (90, 0, 0), mat=iron()), kit.grid(lambda u, v: (0.375 + 0.02 * u + 0.012 * math.sin(u * 5), 0.11 + 0.05 * (v - 0.5) + 0.02 * u, z - 0.01 - 0.34 * u), 12, 2, 0.003, web)]
    for i, (y, z1, w, h, c) in enumerate(((0.12, 1.02, 0.15, 0.2, "#b3aa90"), (0.2, 1.4, 0.12, 0.09, "#a4a99c"), (-0.05, 0.9, 0.1, 0.13, "#9a8a68"))): o += [paper(w, h, (0.36, y, z1), "x", c, 4 - i, 70 + i), kit.cyl(0.013, 0.008, (0.362, y, z1 + h * 0.36), (0, 90, 0), mat=flat(("#8a3f33", "#a88a3e", "#3f5f7d")[i]))]
    gx, gy = 0.0, -0.68; r = random.Random(4)
    ring = [((0.47 + 0.09 * k) * math.cos(t) + gx, (0.36 + 0.09 * k) * math.sin(t) + gy) for t, k in ((2 * math.pi * i / 90, kit.noise3(9 * math.cos(2 * math.pi * i / 90), 9 * math.sin(2 * math.pi * i / 90), 3) + 0.5 * r.random()) for i in range(90))]
    o += [kit.prism(ring, 0.004, bevel=0, mat=flat("#3d3831", name="dirt", grime=0.6, vary=0.3)), kit.box((0.7, 0.5, 0.004), (gx, gy, 0.004), (0, 0, 2), 0, flat("#8b877a", name="clean", vary=0.12, grime=0.15)), kit.debris(26, 0.5, [flat("#4a443b", vary=0.3)], (0.012, 0.045), 0.3, 6, (gx, gy, 0)), paper(0.13, 0.19, (gx + 0.2, gy - 0.12, 0.012), "up", "#bfb698", 4, 77)]
    for x, c, end in ((-0.16, "#7d2a22", (-0.1, -0.66)), (-0.05, "#1f1e1c", (0.07, -0.62))):
        o += [kit.pipe([(x, -0.33, 0.16), (x - 0.03, -0.41, 0.05), (x + 0.02, -0.52, 0.018), (end[0], end[1], 0.03), (end[0] + 0.03, end[1] - 0.07, 0.075)], 0.013, flat(c, name="lead" + c, grime=0.3)), kit.pipe([(end[0] + 0.03, end[1] - 0.07, 0.075), (end[0] + 0.042, end[1] - 0.095, 0.09)], 0.008, flat("#b0693a", 0.9, name="copper"))]
    return o + [kit.box((0.3, 0.34, 0.2), (-0.08, 0.06, 1.75), (0, 0, 8), 0.02, flat("#7d5f3c", grime=0.45)), put("oil_tin", (0.14, -0.2, 1.75), 30, 0.8)] + weeds(4, (-0.35, 0.3, 0.3, 0.42), 0, 91, (0.12, 0.25))


# ================================================================ small things

S = "halfway"

def spikes(n, x0, x1, y, z, l=0.8, seed=0):
    rnd = random.Random(seed); return [rod((x0 + (x1 - x0) * i / (n - 1), y, z), (x0 + (x1 - x0) * i / (n - 1) + rnd.uniform(-0.15, 0.15), y - l * rnd.uniform(0.5, 0.9), z + l * rnd.uniform(0.35, 0.7)), 0.013, rebar()) for i in range(n)]

@prop(S)
def barricade_1():
    o = [sheets(3.2, 1.35, (0, 0.1, 0), (-7, 0, 0), seed=201, mats=[tin(), rust(), coat("#7d4a35")], ragged=0.2)] + [beam((x, 0.75, 0), (x, 0.12, 1.2), 0.09, mat=board()) for x in (-1.2, 0.1, 1.3)] + [beam((-1.7, 0.02, 0.95), (1.7, -0.05, 1.05), 0.12, 0.035, board()), beam((-1.6, -0.05, 0.4), (1.65, -0.02, 0.5), 0.12, 0.035, board())]
    return o + [_at(road_sign(1.15, 0.85, YELLOW, (("arrow", 0, 0, 0.7, 90),), 6, ink=SOOT, bend=0.02), (0.45, -0.09, 0.42)), put("old_tyre", (-1.1, -0.28, 0), 0, 1, (90, 0)), put("old_tyre", (-1.05, -0.3, 0.17), 30, 1, (90, 0)), put("old_tyre", (-0.4, -0.32, 0), 60, 1, (90, 0)), put("old_tyre", (1.15, -0.15, 0.0), 12, 1, (14, 0)), rubble(24, 1.2, (0, -0.2, 0), seed=202, size=(0.02, 0.08))] + spikes(7, -0.6, 1.5, 0.0, 1.0, 0.6, 3) + weeds(5, (-1.6, -0.3, 1.6, 0.1), 0, 203, (0.2, 0.4))

@prop(S)
def barricade_2():
    o = [put("concrete_road_barrier", (-0.88, 0, 0), 3, 1.05, grime=0.5), put("concrete_road_barrier", (0.85, 0.06, 0), -5, 1.05), *[rod((x, 0.05, 0.75), (x + 0.03, 0.05, 1.45), 0.014, rebar()) for x in (-1.6, -0.8, 0.0, 0.85, 1.6)]]
    o += [kit.pipe([(-1.65 + 3.3 * i / 70, 0.05 + 0.2 * math.sin(i * 1.15), 1.12 + 0.2 * math.cos(i * 1.15)) for i in range(71)], 0.007, steel())] + [kit.cable((-1.6, 0.05, z), (1.6, 0.05, z), 0.04, 0.005, steel()) for z in (1.4, 0.98)]
    return o + [hang(0.3, 0.35, (0.4, 0.0, 1.35), cloth("#8a3f33"), 4, 0.05, torn=0.7, n=8), hang(0.22, 0.28, (-1.1, 0.0, 1.36), cloth("#a19c8e"), 6, 0.05, torn=0.7, n=8), text("NO", 0.34, (-0.95, -0.36, 0.42), (72, 0, 3), flat("#8a3f33", grime=0.3, wet=0.4), "StardosStencil-Bold"), rubble(20, 1.3, (0, -0.2, 0), seed=205, size=(0.02, 0.07))]

@prop(S)
def barricade_3():
    # Pallets, a door from a car and a trolley.
    o = [put("pallet", (-1.0, 0.1, 0.02), 90, 1, (78, 0), size=1.2, axis=1, grime=0.5), put("pallet", (0.15, 0.2, 0.02), 90, 1, (72, 4)), put("pallet", (1.1, 0.0, 0), 80, 0.95), put("pallet", (1.12, 0.02, 0.15), 95, 0.95), put("sack2", (0.9, 0.0, 0.3), 20, size=0.75, axis=0, grime=0.5), put("sack2", (1.3, 0.05, 0.3), 100), put("sack2", (1.05, 0.0, 0.46), 60), put("cart2", (0.1, -0.35, 0.28), 60, 1, (80, 10), size=1.0, rust=0.6, grime=0.5, fade=0.4)]
    return o + [beam((-1.6, -0.22, 0.75), (0.7, -0.1, 0.9), 0.14, 0.03, board()), beam((-1.5, 0.55, 0), (-1.0, 0.1, 1.0), 0.08, mat=board()), beam((0.3, 0.6, 0), (0.1, 0.2, 1.0), 0.08, mat=board())] + spikes(6, -1.4, 0.4, -0.1, 0.9, 0.7, 9) + [put("wooden_crate_01", (-1.25, -0.4, 0), 14, grime=0.4), rubble(22, 1.2, (0, -0.2, 0), seed=207, size=(0.02, 0.07))]

@prop(S)
def barricade_4():
    o = [drum((-1.35, 0.05, 0), "red"), drum((-0.72, -0.05, 0), "old", 50), drum((0.0, 0.1, 0), "blue", 80), drum((0.72, 0.0, 0), "red", 120), drum((1.3, -0.12, 0), "old", 10), planks(3.3, 0.5, (0, 0, 0.9), board(), 3, 0.045, seed=209)]
    o += [put("sack2", (-1.1 + 0.52 * i, 0.0, 0.95), 80 + 15 * (i % 2), size=0.75, axis=0, grime=0.5) for i in range(4)] + [put("sack2", (-0.85 + 0.55 * i, 0.02, 1.1), 95 - 10 * i) for i in range(3)]
    return o + [put("vintage_oil_lamp", (1.3, -0.12, 0.96), 0, 0.95), kit.ball(0.045, (1.3, -0.16, 1.3), (1, 1, 1.4), bulb("#ffb060")), put("old_tyre", (-0.35, -0.5, 0), 0, 1, (18, 0)), put("cement_bag", (0.45, -0.55, 0), 100, 0.9, grime=0.4), rubble(20, 1.2, (0, -0.3, 0), seed=210, size=(0.02, 0.07))] + spikes(6, -1.4, 1.0, -0.25, 0.7, 0.8, 10)

def string(a, b, sag, n, seed=0, every_=None, colors=("#ffcf94", "#ffcf94", "#ffb060")):
    a, b = Vector(a), Vector(b); o = [kit.cable(a, b, sag, 0.011, rubber())]
    for i in range(n):
        t = (i + 0.5) / n; p = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))); o += bare((p.x, p.y, p.z - 0.13), 0.05, colors[(i + seed) % 3]) + [rod((p.x, p.y, p.z - 0.05), p, 0.008, rubber())]
    return o

@prop(S)
def lamp_string_1():
    return string((-4, 0, 4.4), (4, 0, 4.4), 0.95, 9) + [hang(0.3, 0.26, (-3.3 + 1.1 * i, 0, 4.4 - 0.95 * 4 * ((0.7 + 1.1 * i) / 8) * (1 - (0.7 + 1.1 * i) / 8)), cloth(COOL[i % 6]), i, 0.03, torn=0.9, n=8) for i in range(7)]

@prop(S)
def lamp_string_2():
    o = [beam((sx * 3, 0, 0), (sx * 3.08, 0, 3.4), 0.09, mat=board()) for sx in (-1, 1)] + [drum_foot(sx * 3) for sx in (-1, 1)] + string((-3.07, 0, 3.32), (3.07, 0, 3.32), 0.62, 7, 1)
    return o + [paper(0.22, 0.3, (3.0, -0.06, 1.5), seed=7, lines=4), kit.pipe([(-3.05, 0.03, 3.3), (-3.1, 0.05, 1.8), (-3.0, 0.08, 0.05), (-3.6, -0.2, 0.012), (-4.0, -0.5, 0.012)], 0.011, rubber())]

def drum_foot(x): return kit.join([kit.cyl(0.21, 0.26, (x, 0, 0), mat=conc2()), kit.lathe([(0.21, 0), (0.225, 0), (0.225, 0.27), (0.21, 0.27)], (x, 0, 0), mat=coat("#7d4a35"))])

@prop(S)
def lamp_string_3():
    o = [beam((0, 0, 0), (0, 0, 4.1), 0.1, mat=board()), drum_foot(0)]; a = Vector((0, 0, 4.0))
    for i, (x, y, z) in enumerate(((-3.2, -1.8, 3.1), (3.6, -0.6, 3.1), (0.0, 3.0, 3.2))): o += string(a, (x, y, z), 0.32, 5, i) + [rod((x, y, 0), (x, y, z), 0.022, steel())]
    return o + [kit.box((0.26, 0.16, 0.34), (0, -0.1, 1.4), bevel=0.01, mat=coat("#5d6b62")), kit.pipe([(0.03, -0.12, 1.74), (0.05, -0.07, 2.6), (0.02, -0.05, 3.9)], 0.012, rubber())]

@prop(S)
def bench_1(): return [planks(1.8, 0.38, (0, 0, 0.4), wood(), 2, 0.05, seed=211)] + [kit.box((0.2, 0.4, 0.19), (x, 0, z), (0, 0, R.uniform(-4, 4)), 0.012, conc2()) for x in (-0.65, 0.65) for z in (0, 0.2)] + [put("pot_enamel_01", (0.5, 0.05, 0.45), 40, 0.8)]

@prop(S)
def bench_2(): return [put("sofa", (0, 0, 0), 0, size=1.55, axis=0, fade=0.6, grime=0.6), kit.box((0.4, 0.36, 0.1), (-0.4, -0.08, 0.3), (12, 0, 10), 0.045, cloth("#a88a3e"))]

@prop(S)
def barrel_fire():
    fire = [flat("#ff7a22", glow=1.0), flat("#ffb347", glow=1.0), flat("#24150e")]
    o = [kit.lathe([(0.29, 0), (0.29, 0.28), (0.30, 0.29), (0.29, 0.3), (0.29, 0.58), (0.30, 0.59), (0.29, 0.6), (0.29, 0.86), (0.302, 0.88), (0.285, 0.885), (0.275, 0.86), (0.275, 0.6), (0, 0.6)], seg=32, mat=tex("burnt drum", "rusty_metal_04", 0.8, (0.7, 0.66, 0.62), soot=0.55, rust=0.4))]
    for i in range(9): a = i * 0.7; o.append(kit.box((0.05, 0.004, 0.05), (0.291 * math.cos(a), 0.291 * math.sin(a), 0.2 + 0.18 * (i % 2)), (0, 0, math.degrees(a) + 90), 0, flat("#ff7a22", glow=1.0)))
    o += [kit.debris(50, 0.24, fire, (0.03, 0.07), 0.9, 4, (0, 0, 0.72))] + [kit.box((0.06, 0.05, 0.7), (R.uniform(-0.1, 0.1), R.uniform(-0.1, 0.1), 0.5), (R.uniform(-26, 26), R.uniform(-26, 26), 0), 0.008, flat("#3a2a1f", soot=0.5)) for _ in range(6)]
    return o + [kit.cyl(0.045, 0.45, (0.55 + 0.02 * i, 0.2 - 0.1 * i, 0.05), (90, 0, 20), mat=board()) for i in range(3)] + [rubble(12, 0.6, seed=213, size=(0.01, 0.04))]

@prop(S)
def bedrolls_1(): return [planks(2.2, 1.7, (0, 0, 0.0), ply(), 3, 0.012, seed=214), put("sleep2", (-0.5, 0, 0.012), 4, size=1.95, axis=1, fade=0.6, grime=0.5), put("sleep", (0.45, 0.05, 0.012), 87, 0.95, size=0.7, axis=1, fade=0.6, grime=0.5), kit.box((0.4, 0.3, 0.1), (-0.5, 0.75, 0.1), (0, 0, 8), 0.045, cloth("#a19c8e")), put("vintage_suitcase", (1.15, 0.5, 0), 80, 0.7), put("metal_jug", (0.0, 0.7, 0.01), 0, 0.8), put("rubber_boots", (0.0, -1.0, 0), 20, 0.8)]

@prop(S)
def bedrolls_2(): return [tarp([(-1.1, 0.85, 0.03), (1.2, 0.85, 0.03), (1.2, -0.85, 0.02), (-1.1, -0.85, 0.02)], -0.0, 0.03, seed=3, mat=cloth("#3f5f7d")), put("sleep", (-0.25, 0.3, 0.05), 8, 0.95), kit.box((1.75, 0.7, 0.09), (-0.2, -0.42, 0.04), (0, 0, -5), 0.035, cloth("#6d5a3c")), kit.box((0.95, 0.74, 0.05), (0.12, -0.42, 0.12), (0, 0, -8), 0.022, cloth("#5c3a35")), kit.box((0.34, 0.42, 0.11), (-0.85, -0.36, 0.13), (0, 0, 4), 0.05, cloth("#77705e")), put("vintage_oil_lamp", (1.0, -0.5, 0.03), 0, 0.42), kit.ball(0.03, (1.0, -0.53, 0.2), (1, 1, 1.5), bulb("#ffb060")), put("russian_food_cans_01", (0.95, -0.15, 0.03), 40), put("binder_notebook", (0.8, 0.75, 0.03), 60, 0.5)]

@prop(S)
def crates_1(): return [put("wooden_crate_02", (-0.05, 0.28, 0), 4, 1, grime=0.45), put("wooden_crate_02", (0.05, -0.28, 0), -3), put("wooden_crate_02", (0.0, 0.1, 0.46), 12), put("wooden_crate_01", (0.1, 0.1, 0.92), 30, 1, grime=0.45), rod((0.5, -0.5, 0), (0.6, -0.3, 1.1), 0.014)]

@prop(S)
def crates_2(): return [put("plastic_crate_01", (-0.24, 0.12, 0), 90, 1, grime=0.5, fade=0.7), put("plastic_crate_02", (0.22, 0.1, 0), 4, 1, grime=0.5, fade=0.7), put("plastic_crate_03", (-0.2, 0.1, 0.26), 8, 1, grime=0.5, fade=0.7), put("plastic_crate_01", (0.15, -0.32, 0), 20), *[bottle((-0.35 + 0.08 * i, 0.08, 0.3), 0.26, 0.032, ("#4f6b57", "#6b3b22")[i % 2]) for i in range(5)]]

@prop(S)
def crates_3():
    o = [put("wooden_military_crate", (-0.35, 0.3, 0), 3, 1, grime=0.4), put("wooden_military_crate", (-0.35, -0.3, 0), -2), put("wooden_military_crate", (-0.3, 0.05, 0.46), 6), put("wooden_crate_02", (0.62, 0.0, 0), 88), put("cardboard_box_01", (0.6, 0.1, 0.46), 15, 1, grime=0.5), put("cardboard_box_01", (-0.2, 0.05, 0.92), 70, 1)]
    return o + [kit.drape(o, (1.5, 1.35), (-0.55, 0.0), mat=cloth("#4f6a4e"), wrinkle=0.03, n=56, seed=3)] + [kit.pipe([(-1.1, -0.35, 0.7), (-0.3, -0.42, 1.32), (0.2, -0.36, 1.0)], 0.012, rope())]

@prop(S)
def crates_4(): return [put("pallet", (0, 0, 0), 90, 1, size=1.2, axis=1, grime=0.5), *[put("cement_bag", (-0.38 + 0.38 * (i % 3), 0.02, 0.15 + 0.16 * (i // 3)), R.uniform(-5, 5), 0.95, grime=0.4) for i in range(8)], put("sack", (0.35, -0.1, 0.45), 40, size=0.5, grime=0.4)]

@prop(S)
def crates_5(): return [put("multicrate", (-0.42, 0.05, 0), 90, 1, size=0.95, axis=2, grime=0.4), put("wooden_crate_02", (0.72, 0.25, 0), 95), put("metal_tool_chest", (0.72, -0.45, 0), 200, 0.9, grime=0.5), put("wooden_crate_01", (0.75, 0.25, 0.46), 70), put("ammo_box", (0.65, 0.2, 0.81), 20, 1.2, grime=0.3)]

@prop(S)
def generator_small():
    o = [put("portable_generator", (0, 0, 0.03), 180, 1.25, grime=0.5, rust=0.3), put("metal_jerrycan", (-0.75, -0.2, 0), 70), kit.pipe([(-0.45, -0.38, 0.35), (-0.6, -0.55, 0.1), (-0.2, -0.75, 0.015), (0.5, -0.7, 0.015), (0.9, -0.9, 0.015)], 0.014, rubber()), kit.box((0.05, 0.02, 0.05), (-0.45, -0.4, 0.58), mat=flat("#ff3b28", glow=1.0))]
    return o + [kit.debris(9, 0.35, [flat("#1b1a18", vary=0.3)], (0.04, 0.12), 0.03, 5, (0.3, -0.4, 0.0)), kit.box((1.2, 0.8, 0.03), (0, 0, 0), mat=ply())]

@prop(S)
def halfway_tarp_1():
    # Hung between pillars, corners at 4 m.
    c = [(-2.6, 1.7, 4.1), (2.6, 1.8, 4.3), (2.7, -1.7, 3.6), (-2.5, -1.8, 3.4)]
    return [tarp(c, 0.5, 0.09, 72, 7, cloth("#3f5f7d", grime=0.45), patches=(("sack", 0.62, 0.42, 0.5, 0.42, 6, "#8a7a55"), ("tarp", 0.2, 0.72, 0.31, 0.24, -12, "#55605e"), ("tarp", 0.38, 0.22, 0.14, 0.12, 9, "#6d675a"))), hang(5.1, 0.3, (0.1, -1.75, 3.5), cloth("#3f5f7d"), 3, 0.05, torn=0.8, n=60), *[kit.cable(p, (p[0] * 1.45, p[1] * 1.3, p[2] + 0.55), 0.03, 0.01, rope()) for p in c]] + shade((0, -0.3, 2.5), 0.15, "#4b5a52", 1.0) + [rod((0, -0.3, 2.6), (0, -0.3, 3.5), 0.008, rubber())]

@prop(S)
def halfway_tarp_2():
    c = [(-1.9, 1.3, 3.0), (1.9, 1.3, 3.1), (1.9, -1.4, 2.35), (-1.9, -1.4, 2.4)]
    return [tarp(c, 0.34, 0.08, 60, 17, cloth("#4a2926", grime=0.45), patches=(("tarp", 0.32, 0.4, 0.5, 0.35, -8, "#3d4340"), ("sack", 0.75, 0.72, 0.16, 0.13, 15, "#54492f"))), hang(3.8, 0.24, (0, -1.4, 2.38), cloth("#4a2926"), 5, 0.04, torn=0.8, n=50), *[rod((x, y, 0), (x, y, z + 0.05), 0.024) for x, y, z in c], kit.cable((-1.9, -1.4, 2.4), (-2.5, -2.0, 0.02), 0.02, 0.008, rope()), kit.cable((1.9, -1.4, 2.35), (2.5, -2.0, 0.02), 0.02, 0.008, rope())]

@prop(S)
def halfway_laundry(): return [beam((s * 2, 0, 0), (s * 2.04, 0, 2.25), 0.08, mat=board()) for s in (-1, 1)] + [beam((s * 2.03, -0.35, 2.15), (s * 2.03, 0.35, 2.15), 0.05, mat=board()) for s in (-1, 1)] + wash((-2.03, -0.3, 2.17), (2.03, -0.3, 2.17), COOL, 21, 0.14) + wash((-2.03, 0.3, 2.17), (2.03, 0.3, 2.17), COOL[::-1], 25, 0.16) + [put("wicker_basket_02", (1.3, -0.45, 0), 10, 1.3), kit.box((0.3, 0.22, 0.1), (1.3, -0.45, 0.2), (0, 0, 20), 0.045, cloth("#a19c8e"))]

@prop(S)
def halfway_table():
    o = [planks(1.8, 0.8, (0, 0, 0.74), wood(), 5, 0.035, seed=221), *[beam((x + d, s * 0.34, 0), (x + d, s * 0.05, 0.74), 0.055, mat=board()) for x in (-0.62, 0.62) for s in (-1, 1) for d in (-0.06, 0.06)], *[beam((x - 0.1, 0, 0.7), (x + 0.1, 0, 0.7), 0.06, 0.05, board()) for x in (-0.62, 0.62)], beam((-0.62, 0, 0.3), (0.62, 0, 0.3), 0.045, mat=board())]
    o += [put("vintage_oil_lamp", (0.3, 0, 0.78), 0, 0.45), kit.ball(0.03, (0.3, -0.03, 0.97), (1, 1, 1.5), bulb("#ffb060")), *bowls((-0.45, -0.15, 0.78), 1), *bowls((-0.1, 0.18, 0.78), 2), *bowls((0.62, 0.12, 0.78), 1, color="#6d8089"), put("metal_jug", (-0.05, -0.12, 0.78), 30, 0.8), bottle((0.1, 0.1, 0.78), 0.26, 0.034, "#4f6b57"), bottle((-0.65, 0.2, 0.78), 0.24, 0.03, "#6b3b22"), *[kit.box((0.063, 0.088, 0.002), (0.62 + 0.05 * math.sin(i * 2.4), -0.22 + 0.05 * math.cos(i * 1.7), 0.782 + 0.002 * i), (0, 0, 47 * i), 0, flat("#a9a08a" if i % 3 else "#7a3b30", grime=0.3)) for i in range(9)], *bowls((-0.62, 0.05, 0.78), 1, color="#9a6b4c"), kit.box((0.2, 0.13, 0.07), (0.34, 0.24, 0.78), (0, 0, 14), 0.03, flat("#7d5f3c", grime=0.4))]
    return o + [put("wooden_stool_01", (-0.5, -0.75, 0), 10), put("plastic_monobloc_chair_01", (0.45, -0.85, 0), 190, 0.95, grime=0.6), put("folding_wooden_stool", (0.0, 0.8, 0), 40), put("wooden_stool_01", (-1.25, 0.05, 0), 60)]

def planters(front, back):
    o = [kit.box((2.8, 0.9, 0.42), (0, 0, 0), bevel=0.02, mat=tin()), kit.box((2.7, 0.8, 0.02), (0, 0, 0.41), bevel=0, mat=tex("soil", "brown_mud_02", 0.8, (0.6, 0.55, 0.5)))] + front + back
    o += [rod((s * 1.35, 0, 0.4), (s * 1.35, 0, 1.6), 0.018) for s in (-1, 1)] + [rod((-1.35, 0, 1.6), (1.35, 0, 1.6), 0.018), kit.box((1.3, 0.12, 0.05), (0, 0, 1.46), bevel=0.01, mat=iron()), kit.box((1.2, 0.07, 0.015), (0, 0, 1.445), bevel=0, mat=flat("#e59bff", glow=1.0)), kit.box((1.22, 0.006, 0.02), (0, -0.062, 1.455), bevel=0, mat=flat("#e59bff", glow=1.0))]
    return o + [kit.pipe([(-1.35, 0.1, 1.6), (-1.5, 0.2, 0.9), (-1.55, 0.1, 0.05), (-1.9, -0.3, 0.015)], 0.011, rubber()), put("watering_can_metal_01", (1.1, -0.65, 0), 30, 1.2)]

@prop(S)
def halfway_planters(): return planters(crop(-1.2, 1.2, -0.25, 0.42, 31), crop(-1.1, 1.15, 0.08, 0.42, 35) + weeds(12, (-1.25, 0.28, 1.25, 0.36), 0.42, 223, (0.18, 0.32), True)) + [sign("DO NOT PICK", 0.7, 0.18, (-0.6, -0.48, 0.34), "#5a4a35", size=0.1)]

@prop(S)
def halfway_planters_2(): return planters(crop(-1.2, 1.2, -0.25, 0.42, 42, "lettuce", 0.25, 0.95), beans(-1.2, 1.2, 0.2, 0.42, 0.92, 5))

@prop(S)
def halfway_cart():
    o = [planks(1.8, 0.95, (0.0, 0, 0.55), wood(), 6, 0.04, seed=225), planks(1.8, 0.35, (0, -0.47, 0.75), wood(), 2, 0.025, seed=226, rot=(90, 0, 0)), planks(1.8, 0.35, (0, 0.47, 0.75), wood(), 2, 0.025, seed=227, rot=(90, 0, 0)), rod((0.05, -0.65, 0.42), (0.05, 0.65, 0.42), 0.025, iron())]
    o += tyre_wheel(0.05, -0.6, 0.4, 0.4, 0.1) + tyre_wheel(0.05, 0.6, 0.4, 0.4, 0.1) + [beam((-0.85, y, 0.56), (-1.75, y * 0.8, 0.85), 0.05, mat=board()) for y in (-0.38, 0.38)] + [rod((-1.72, -0.35, 0.85), (-1.72, 0.35, 0.85), 0.02), beam((-0.8, 0, 0.55), (-0.85, 0, 0), 0.06, mat=board())]
    return o + [put("sack", (-0.55, 0.1, 0.59), 20, size=0.62, grime=0.4), put("potato", (-0.05, -0.12, 0.59), 0, size=0.5, grime=0.3), put("plastic_crate_02", (0.5, 0.12, 0.59), 84, 1, grime=0.5), put("metal_jerrycan_green", (0.55, -0.25, 0.59), 10), put("cardboard_box_01", (0.5, 0.12, 0.84), 10, 0.8), kit.pipe([(-0.6, -0.5, 0.95), (0, -0.2, 1.15), (0.7, 0.5, 0.95)], 0.01, rope())]

@prop(S)
def halfway_drums(): return [drum((-0.58, 0.25, 0), "blue"), drum((0.05, 0.3, 0), "old", 40), drum((0.62, 0.15, 0), "red", 90), drum((-0.25, -0.32, 0), "red", 130), put("Barrel_02", (0.35, -0.62, 0.3), 20, 1, (0, 90)), put("metal_jerrycan", (-0.75, -0.35, 0), 20), kit.debris(12, 0.5, [flat("#1b1a18", vary=0.3)], (0.05, 0.16), 0.03, 6, (0.4, -0.7, 0)), put("oil_tin", (0.05, 0.3, 0.9), 20)]

@prop(S)
def halfway_pump():
    g = coat("#7a3b30"); o = [kit.box((0.8, 0.7, 0.14), bevel=0.03, mat=conc2()), kit.lathe([(0.11, 0), (0.08, 0.04), (0.065, 0.1), (0.065, 0.62), (0.085, 0.66), (0.085, 0.86), (0.05, 0.92), (0, 0.93)], (0, 0.08, 0.14), mat=g), kit.pipe([(0, 0.02, 0.86), (0, -0.2, 0.88), (0, -0.33, 0.76)], 0.032, g), kit.pipe([(0, 0.1, 1.02), (0.05, 0.3, 1.14), (0.12, 0.62, 0.72)], 0.016, iron())]
    return o + [put("wooden_bucket_02", (0, -0.34, 0.14), 0, 0.62), kit.cyl(0.17, 0.008, (0, -0.34, 0.31), mat=flat("#2a3a3c", vary=0.2)), put("plastic_jerrycan", (0.38, -0.5, 0), 20), rubble(10, 0.6, seed=231, size=(0.01, 0.04))] + weeds(4, (-0.45, 0.2, 0.45, 0.4), 0, 232, (0.2, 0.35))

@prop(S)
def halfway_antennas():
    o = [drum_foot(0)] + mast(0, 0, 0.2, 4.7, 0.26) + [kit.ball(0.05, (0, 0, 5.0), (1, 1, 1.4), bulb("#ff3b28")), rod((0, 0, 4.6), (0, 0, 4.95), 0.014), yagi((0.2, 0, 4.3), 1.3, 7, -45), yagi((-0.2, 0.1, 3.5), 1.0, 5, 100), dish((0.1, -0.15, 2.8), 0.34, 20, 66), dish((-0.12, -0.12, 2.0), 0.26, -40, 70)]
    return o + [kit.cable((0, 0, 4.4), (x, y, 0.02), 0.05, 0.006, steel()) for x, y in ((1.3, -0.9), (-1.4, -0.5), (0.2, 1.5))] + [kit.box((0.3, 0.2, 0.4), (0.0, -0.24, 0.8), bevel=0.012, mat=coat("#5d6b62")), kit.box((0.03, 0.01, 0.03), (0.06, -0.345, 1.05), bevel=0, mat=flat("#7dffb0", glow=1.0))]

if __name__ == "__main__": run("halfway")

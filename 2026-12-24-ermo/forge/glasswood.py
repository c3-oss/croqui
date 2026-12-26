"""Glasswood: `tools/heavy blender -b --factory-startup -P forge/glasswood.py -- trees walls ground clinic`."""
import math, random, sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from contextlib import contextmanager

import bmesh, bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import kit
from kit import pipe
from relay import MATS, Bank, letters, lit, mat, put, snow, stones, sweep, turned


# ---------------------------------------------------------------- glass

def material(name):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    return m, kit.Tree(m), kit.principled(m)


def glass(name, tint, ior=1.45, rough=0.06, dense=1.3, murk=0.40, veil=None, dirt=0.40, tip=1.0, rim=0.0):
    """Dull bottle glass. `tint` is what a metre of it lets through, `murk` how milky it is, `dirt` how much earth climbs from the foot, `tip` how far the upper end turns white, `rim` how much light comes out. Up to `veil` metres it hides what is inside, and glows weakly violet."""
    m, t, p = material(name); m["lattice"] = 1
    at = t.node("TexCoord", 3); high = t.xyz(t.node("NewGeometry", 0), 2)
    streak = t.noise(t.node("Mapping", Vector=at, Scale=(1, 1, 0.16)), 7.0, 5.0, 0.65); fine = t.noise(at, 38.0, 3.0); cloud = t.noise(at, 2.6, 4.0, 0.6)
    milk = t.mul(t.math("ADD", 0.12, t.mul(t.ramp(t.math("ADD", t.mul(streak, 0.55), t.mul(cloud, 0.45)), 0.43, 0.60), 0.88)), murk)
    tip = t.mul(t.mul(t.ramp(t.node("Attribute", 2, {"attribute_name": "rise"}), 0.42, 1.0), tip), t.ramp(streak, 0.30, 0.62)); milk = t.math("MAXIMUM", milk, t.mul(tip, 0.62))
    if veil:
        hide = t.mul(t.ramp(t.math("ADD", high, t.mul(t.math("SUBTRACT", cloud, 0.5), 0.8)), veil + 0.40, veil - 0.85), t.math("ADD", 0.30, t.mul(t.ramp(streak, 0.25, 0.65), 0.70))); hide = t.mul(hide, t.ramp(t.xyz(t.node("NewGeometry", 3), 2), -0.7, -0.4)); milk = t.math("MAXIMUM", milk, t.mul(hide, 0.88))
        p.inputs["Emission Color"].default_value = (0.36, 0.22, 0.80, 1); t.put(p.inputs["Emission Strength"], t.mul(t.mul(hide, t.ramp(cloud, 0.30, 0.65)), t.mul(t.ramp(high, veil + 0.3, 0.1), 0.17)))
    mud = t.mul(t.math("MAXIMUM", t.mul(t.ramp(high, 0.34, 0.02), t.ramp(cloud, 0.36, 0.56)), t.mul(t.ramp(t.mul(streak, fine), 0.33, 0.40), 0.25)), dirt)
    t.put(p.inputs["Base Color"], t.mix(mud, t.mix(tip, (*[0.17 + 0.50 * c for c in tint], 1), (*[0.46 + 0.42 * c for c in tint], 1)), (0.085, 0.070, 0.050, 1)))
    p.inputs["IOR"].default_value = ior; t.put(p.inputs["Transmission Weight"], t.mul(t.math("SUBTRACT", 1.0, milk), t.math("SUBTRACT", 1.0, mud)))
    t.put(p.inputs["Roughness"], t.math("ADD", rough, t.mul(t.ramp(fine, 0.4, 0.75), 0.10)))
    t.put(p.inputs["Normal"], t.node("Bump", Strength=0.32, Distance=0.012, Height=t.math("ADD", streak, t.mul(fine, 0.35))))
    if rim:
        rise_ = t.node("Attribute", 2, {"attribute_name": "rise"}); p.inputs["Emission Color"].default_value = (0.24, 0.80, 0.66, 1); t.put(p.inputs["Emission Strength"], t.mul(t.mul(t.ramp(streak, 0.30, 0.60), t.math("ADD", 0.35, t.mul(rise_, 0.65))), rim))
    out = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
    fog = t.node("VolumeAbsorption", Color=(*tint, 1), Density=dense * 3)
    m.node_tree.links.new(fog, out.inputs[1]); m["fog"] = fog.node.name
    return m


def heart(name, hot, cold, power=3.6, reach=0.9):
    """The core: dark veins, with light at the root where `power` is more than nothing."""
    m, t, p = material(name)
    at = t.node("TexCoord", 3); z = t.node("Attribute", 2, {"attribute_name": "rise"})
    veins = t.noise(t.node("Mapping", Vector=at, Scale=(1, 1, 0.22)), 11.0, 6.0, 0.7)
    fall = t.math("POWER", t.math("SUBTRACT", 1.0, t.math("MULTIPLY", z, 1.0 / reach), True), 2.2)
    p.inputs["Base Color"].default_value = (0.020, 0.024, 0.020, 1); p.inputs["Roughness"].default_value = 1
    t.put(p.inputs["Emission Color"], t.mix(t.ramp(z, 0.0, 0.55), (*hot, 1), (*cold, 1)))
    t.put(p.inputs["Emission Strength"], t.mul(t.mul(t.math("ADD", fall, 0.04), power), t.ramp(veins, 0.36, 0.62)))
    t.put(p.inputs["Alpha"], t.ramp(veins, 0.40, 0.56))
    return m


def flaw(name, color, power=0.9):
    """A crack inside: a thin bright plane that comes and goes."""
    m, t, p = material(name)
    n = t.noise(t.node("TexCoord", 3), 9.0, 6.0, 0.7)
    z = t.node("Attribute", 2, {"attribute_name": "rise"})
    p.inputs["Base Color"].default_value = (0.46, 0.56, 0.52, 1); p.inputs["Roughness"].default_value = 0.4
    p.inputs["Emission Color"].default_value = (*color, 1)
    t.put(p.inputs["Emission Strength"], t.mul(t.math("SUBTRACT", 1.15, z), power))
    t.put(p.inputs["Alpha"], t.mul(t.ramp(n, 0.42, 0.66), 0.7))
    return m


def rise(o, lo, hi):
    """Writes 0 at the root to 1 at the tip into the mesh."""
    a = o.data.attributes.get("rise") or o.data.attributes.new("rise", "FLOAT", "POINT")
    for v, d in zip(o.data.vertices, a.data): d.value = min(1, max(0, (v.co.z - lo) / (hi - lo)))
    return o


def hull(points, name="hull", bevel=0.0, chalk=False):
    """The convex body around points. With `chalk` its bevels take the second material."""
    def build(bm):
        for p in points: bm.verts.new(p)
        got = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.delete(bm, geom=list({g for g in got["geom_interior"] + got["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(4), verts=bm.verts[:], edges=bm.edges[:])
        if bevel:
            cut = bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
            luck = random.Random(len(points) + int(points[0][0] * 1e4))
            for q in cut["faces"] if chalk else (): q.material_index = int(luck.random() < 0.72)
    return kit._bm(name, build)


def chalk():
    if "chalk" not in MATS: MATS["chalk"] = glass("chalk", (0.62, 1.0, 0.90), 1.45, 0.20, 0.5, 0.62, None, 0.15, 1.0, 0.16)
    return MATS["chalk"]


def plain(o, m):
    """One material for the whole mesh."""
    o.data.materials.clear(); o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons)); o.data.materials.append(m); return o


def shard(h, r, rnd, mats, at=(0, 0, 0), lean=(0, 0), spin=0.0, flaws=3, core=True, inside=0.42, foot=None):
    """One crystal: an uneven prism with a chisel tip, with its light and its cracks inside. `mats` is (glass, heart, flaw)."""
    n = rnd.choice((5, 6, 6, 7)); a0 = rnd.uniform(0, 6.28); squash = rnd.uniform(0.62, 1)
    ring = [(math.cos(a), math.sin(a) * squash) for a in [a0 + 6.283 * (i + rnd.uniform(-0.28, 0.28)) / n for i in range(n)]]
    neck, tip = rnd.uniform(0.62, 0.8), (rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45))
    low, mid = foot or rnd.uniform(0.72, 0.9), 1.0
    pts = [(x * r * low, y * r * low, -0.12 * h) for x, y in ring] + [(x * r * mid, y * r * mid, h * rnd.uniform(0.25, 0.4)) for x, y in ring]
    pts += [(x * r * 0.86, y * r * 0.86, h * (neck + 0.17 * (x * tip[0] + y * tip[1]) + rnd.uniform(-0.05, 0.05))) for x, y in ring]
    if rnd.random() > 0.38 or h < 0.2: pts += [(tip[0] * r + r * 0.18 * x, tip[1] * r + r * 0.12 * y, h * rnd.uniform(0.95, 1.0)) for x, y in ring[:2]]
    body = hull(pts, "shard", bevel=min(0.013, r * 0.085), chalk=True); rise(body, 0, h); body.data.materials.append(mats[0]); body.data.materials.append(chalk())
    made = [body]
    if core and mats[1]:
        c = kit._bm("heart", lambda bm: (bm.from_mesh(body.data), None)); c.data.transform(Matrix.Diagonal((inside, inside, 0.86, 1)))
        rise(c, 0, h); made.append(plain(c, mats[1]))
    for _ in range(flaws):
        co = Vector((rnd.uniform(-0.3, 0.3) * r, rnd.uniform(-0.3, 0.3) * r, h * rnd.uniform(0.12, 0.8)))
        no = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 1.4))).normalized()
        def cut(bm):
            bm.from_mesh(body.data)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=True, clear_outer=True)
            edge = [e for e in bm.edges if e.is_valid]
            if len(edge) > 2: bmesh.ops.contextual_create(bm, geom=edge)
            c = sum((v.co for v in bm.verts), Vector()) / max(1, len(bm.verts))
            for v in bm.verts: v.co = c + (v.co - c) * 0.93
        f = kit._bm("flaw", cut)
        if len(f.data.polygons): rise(f, 0, h); made.append(plain(f, mats[2]))
        else: bpy.data.objects.remove(f)
    if h > 0.9 and core: made.append(caught(rnd, h, r))
    move = Matrix.Translation(at) @ Euler((math.radians(lean[0]), math.radians(lean[1]), spin)).to_matrix().to_4x4()
    for o in made: o.data.transform(move)
    return made


def cluster(rnd, mats, n, h, r, spread, at=(0, 0, 0), lean=34, small=10, up=0.0, flaws=3, squash=(1, 1), lit=None):
    """A bouquet of shards: tall in the middle, leaning out at the rim, with chips at the foot. `lit` is the set of the three in the middle."""
    made = []
    for i in range(n):
        k = i / max(1, n - 1); a = i * 2.4 + rnd.uniform(-0.4, 0.4); d = spread * math.sqrt(k)
        size = h * (1 - 0.62 * k) * rnd.uniform(0.82, 1.12); x, y = d * math.cos(a) * squash[0], d * math.sin(a) * squash[1]
        out = lean * (0.12 + k) * rnd.uniform(0.7, 1.2)
        made += shard(size, r * (1 - 0.45 * k) * rnd.uniform(0.8, 1.15), rnd, lit if lit and i < 3 else rnd.choice(mats), (at[0] + x, at[1] + y, at[2]), (-out * math.sin(a), out * math.cos(a)), rnd.uniform(0, 6), flaws)
    for i in range(small):
        a, d = rnd.uniform(0, 6.283), spread * rnd.uniform(0.7, 1.55); s = h * rnd.uniform(0.08, 0.2)
        made += shard(s, s * rnd.uniform(0.18, 0.3), rnd, rnd.choice(mats), (at[0] + d * math.cos(a) * squash[0], at[1] + d * math.sin(a) * squash[1], at[2]), (-45 * math.sin(a) * rnd.uniform(0.3, 1), 45 * math.cos(a) * rnd.uniform(0.3, 1)), 0, 0)
    return made


# ---------------------------------------------------------------- light

def world():
    """What the glass mirrors: a dark ground, a pale band on the horizon, a cold lid."""
    bpy.data.scenes["stage"].render.use_persistent_data = False; w = bpy.data.worlds.new("lid"); bpy.data.scenes["stage"].world = w
    if not w.node_tree: w.use_nodes = True
    t = kit.Tree(w); ns = w.node_tree.nodes; ns.clear()
    d = t.node("TexCoord", 0); z = t.xyz(d, 2); y = t.xyz(d, 1)
    n = t.noise(d, 2.4, 3.0)
    band = t.mul(t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", z, 0.22)), 0.20, 0.02), t.ramp(n, 0.42, 0.62))
    sky = t.mix(t.ramp(z, -0.1, 0.9), (0.026, 0.030, 0.027, 1), (0.092, 0.112, 0.114, 1))
    sky = t.mix(t.mul(band, t.ramp(y, 0.6, -0.8)), sky, (0.90, 1.0, 0.99, 1))
    x = t.xyz(d, 0); bars = t.math("MAXIMUM", *[t.mul(t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", q, at)), w, w * 0.6), t.ramp(z, 0.05, 0.15)) for q, at, w in ((x, 0.42, 0.07), (y, -0.55, 0.05))])
    sky = t.mix(t.mul(bars, t.node("LightPath", 3)), sky, (1.7, 1.95, 1.95, 1))
    out = ns.new("ShaderNodeOutputWorld"); bg = ns.new("ShaderNodeBackground"); t.put(bg.inputs[0], sky); bg.inputs[1].default_value = 1.0
    w.node_tree.links.new(bg.outputs[0], out.inputs[0])
    floor = next(o for o in bpy.data.scenes["stage"].collection.objects if o.name.startswith("floor"))
    m = kit.paint("dark_floor", (0.03, 0.04, 0.04), vary=0); m["gb"] = 1; floor.data.materials.append(m)


SKY = 11.0


@contextmanager
def daylight(objs, samples, sky=1.0):
    """Lets light travel: every material shows its real self, and the mask plane marks the lattice. Without `sky` only what shines by itself is left."""
    st = bpy.data.scenes["stage"]; c = st.cycles; undo = []; bg = next(n for n in st.world.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[1].default_value = sky
    for m in {s.material for o in kit.family(objs) for s in o.material_slots if s.material}:
        ns, ln = m.node_tree.nodes, m.node_tree.links
        out = next(n for n in ns if n.type == "OUTPUT_MATERIAL" and n.is_active_output); old = out.inputs[0].links[0].from_socket
        ln.new(ns[m["own"]].outputs[0] if "own" in m else kit.principled(m).outputs[0], out.inputs[0])
        if "fog" in m: ln.new(ns[m["fog"]].outputs[0], out.inputs[1])
        packed = ns["GB_gb_h"].inputs[0].links[0].from_node; green = packed.inputs[1]
        was = green.links[0].from_socket if green.is_linked else green.default_value
        for l in list(green.links): ln.remove(l)
        green.default_value = 1.0 if "lattice" in m else 0.0
        undo.append((m, out, old, green, was))
    keep = c.samples, c.max_bounces
    c.samples = samples; c.max_bounces = 14; c.transmission_bounces = 12; c.glossy_bounces = 6; c.diffuse_bounces = 2; c.volume_bounces = 0
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.sample_clamp_indirect = 6; c.sample_clamp_direct = 12; c.caustics_refractive = True
    try: yield
    finally:
        c.samples, c.max_bounces = keep; c.use_denoising = False; bg.inputs[1].default_value = 1.0
        for m, out, old, green, was in undo:
            ln = m.node_tree.links; ln.new(old, out.inputs[0])
            for l in list(out.inputs[1].links): ln.remove(l)
            if isinstance(was, bpy.types.NodeSocket): ln.new(was, green)
            else: green.default_value = was


def jewel(sheet, name, objs, samples=96, exposure=1.0, turn=0.0, spill=0.9):
    """Draws the still parts as the kit does, and the lattice with light inside it. The light goes to the glow plane."""
    objs = [o for o in kit.family(objs)]; settle([o for o in objs if any("lattice" in s.material or "heart" in s.material.name or "flaw" in s.material.name for s in o.material_slots if s.material)])
    lights = [o for o in objs if o.type == "LIGHT"]; objs = [kit.join([o for o in objs if o not in lights], name), *lights]; sweep(bpy.data.materials)
    sky = SKY * (0.6 if any(s.material and "own" in s.material for o in objs for s in o.material_slots) else 1)
    a = kit.shoot(objs, turn=turn)[0]
    with daylight(objs, samples, sky): b = kit.shoot(objs, turn=turn)[0]
    with daylight(objs, samples, 0.0): e = kit.shoot(objs, turn=turn)[0]["rgb"]
    m = b["g"][..., None]; c = b["rgb"] * exposure; own = ((m[..., 0] < 0.01) & (a["a"] > 0.02)).astype("f")[..., None]; under, w = a["rgb"] * own, own
    for _ in range(3): under, w = kit._blur(under), kit._blur(w)
    a["rgb"] = np.where(own > 0, a["rgb"], np.where(w > 1e-3, under / np.maximum(w, 1e-3), np.clip(c, 0, 1))); lum = e @ np.array([0.25, 0.6, 0.15], "f")
    near = m[..., 0]
    for _ in range(3): near = kit._blur(near)
    w = ((near < 0.02) & (a["a"] > 0.9)).astype("f")[..., None]; fall, w = e * w, w
    for _ in range(14): fall, w = kit._blur(fall), kit._blur(w)
    fall = fall / np.maximum(w, 1e-3); lit = fall @ np.array([0.25, 0.6, 0.15], "f")
    k = (np.clip(lit - 0.010, 0, 1) * spill * 4)[..., None]; k = k / (1 + k) * 0.6
    shine = fall / np.maximum(fall.max(-1, keepdims=True), 1e-4) * np.clip(np.sqrt(np.maximum(lit, 0)), 0.05, 0.6)[..., None]
    plain = a["rgb"] * (1 - k) + (shine * 0.55 + a["rgb"] * 0.45) * k
    c = np.clip(c / (1 + np.maximum(c - 0.35, 0) * 1.1), 0, 1)
    own = np.clip(1.05 * np.clip(lum, 0, 2) ** 0.8, 0, 0.92)
    a["rgb"] = plain * (1 - m) + c * m
    a["g"] = np.maximum(a["g"], k[..., 0] * 0.8) * (1 - m[..., 0]) + own * m[..., 0]
    a["a"] = a["a"] * (1 - m[..., 0] * 0.22 * np.clip(1 - lum * 3, 0, 1) * 0.5)
    sheet.names[name] = sheet.add(a)


def settle(objs, z=0.0):
    """Cuts away what is under the ground."""
    for o in objs:
        if o.type != "MESH" or not len(o.data.vertices): continue
        co = np.empty(len(o.data.vertices) * 3, "f"); o.data.vertices.foreach_get("co", co)
        if co[2::3].min() >= z - 1e-4: continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        got = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True)
        rim = [e for e in got["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if rim: bmesh.ops.holes_fill(bm, edges=rim)
        bm.to_mesh(o.data); bm.free()


MILK, BOTTLE, SMOKE, ASH = (0.40, 0.80, 0.73), (0.22, 0.64, 0.58), (0.38, 0.64, 0.60), (0.52, 0.78, 0.73)
CORE, INNER = ((0.42, 0.90, 0.76), (0.03, 0.26, 0.22)), ((0.62, 0.46, 1.0), (0.14, 0.07, 0.40))


def lattice(power=0.42, tag=""):
    """The sets of (glass, core, crack, needles) that grow here. Light is in `lit`, for the middle of the largest clusters, and in `inner`, violet, for glass that holds somebody."""
    def dull(n, tint, murk): return glass(n + tag, tint, murk=murk), heart(n + "_heart" + tag, *CORE, power, 0.42), flaw(n + "_flaw" + tag, (0.30, 0.80, 0.66), power * 0.3), thread(n + "_fine" + tag, tint, 0.05)
    got = {"teal": dull("milk", MILK, 0.30), "deep": dull("bottle", BOTTLE, 0.16), "ash": dull("ash", ASH, 0.44), "smoke": dull("smoke", SMOKE, 0.26)}
    return got | {"lit": (got["deep"][0], heart("lit_heart" + tag, *CORE, 1.9, 0.62), flaw("lit_flaw" + tag, CORE[0], 0.22), got["deep"][3]), "inner": (got["teal"][0], heart("inner_heart" + tag, *INNER, 0.85), flaw("inner_flaw" + tag, INNER[0], 0.22), got["teal"][3])}


def caught(rnd, h, r):
    """Leaves that the glass closed over."""
    v, f = [], []
    for _ in range(max(3, round(h * 4))):
        a, d = rnd.uniform(0, 6.283), r * 0.62 * math.sqrt(rnd.random()); L, W = rnd.uniform(0.03, 0.055), rnd.uniform(0.014, 0.024); M = Matrix.Translation((d * math.cos(a), d * math.sin(a), h * rnd.uniform(0.10, 0.66))) @ Euler((rnd.uniform(0, 6.28), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28))).to_matrix().to_4x4(); b = len(v)
        v += [M @ Vector(q) for q in ((-L, 0, 0), (0, W, 0.2 * W), (L, 0, 0), (0, -W, 0.2 * W))]; f.append((b, b + 1, b + 2, b + 3))
    if "caught" not in MATS: MATS["caught"] = kit.paint("caught", (0.20, 0.095, 0.030), vary=0.6)
    return kit._mesh("caught", v, f, MATS["caught"])


def crust(rnd, mats, r, n, at=(0, 0), chips=30, squash=(1, 1)):
    """What spreads over the ground: flat plates and chips."""
    made = []
    for i in range(n):
        a, d = rnd.uniform(0, 6.283), r * math.sqrt(rnd.random()); w = min(0.24, r * rnd.uniform(0.06, 0.16)) * (1.25 - d / r * 0.7); h = rnd.uniform(0.02, 0.06)
        pts = [(w * rnd.uniform(0.6, 1.1) * math.cos(q), w * rnd.uniform(0.5, 1) * math.sin(q), z) for q in [6.283 * j / 7 + rnd.uniform(-0.3, 0.3) for j in range(7)] for z in (-0.02, h * rnd.uniform(0.2, 1))]
        o = hull(pts, "plate"); rise(o, -0.05, h * 3); m = rnd.choice(mats); o.data.materials.append(m[0])
        o.data.transform(Matrix.Translation((at[0] + d * math.cos(a) * squash[0], at[1] + d * math.sin(a) * squash[1], 0))); made.append(o)
        if True:
            c = kit._bm("heart", lambda bm: (bm.from_mesh(o.data), None)); mid = Vector((at[0] + d * math.cos(a) * squash[0], at[1] + d * math.sin(a) * squash[1], 0.012))
            c.data.transform(Matrix.Translation(mid) @ Matrix.Diagonal((0.88, 0.88, 0.5, 1)) @ Matrix.Translation(-mid)); rise(c, -0.05, h * 2); c.data.materials.append(m[1]); made.append(c)
    for i in range(chips):
        a, d = rnd.uniform(0, 6.283), r * rnd.uniform(0.3, 1.25); s = rnd.uniform(0.05, 0.16)
        made += shard(s, s * rnd.uniform(0.25, 0.45), rnd, rnd.choice(mats), (at[0] + d * math.cos(a) * squash[0], at[1] + d * math.sin(a) * squash[1], 0), (rnd.uniform(-70, 70), rnd.uniform(-70, 70)), 0, 0, core=True)
    return made


# ---------------------------------------------------------------- trees

def limb(path, radii, mat, rnd, sides=14, rough=0.16, name="limb"):
    """A tapering bough through points, with ridges."""
    pts = [Vector(p) for p in path]; seed = rnd.uniform(0, 99); v, f = [], []
    side = Vector((1, 0, 0))
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = (side - d * side.dot(d)).normalized() if abs(side.dot(d)) < 0.98 else d.orthogonal().normalized(); up = d.cross(side)
        for j in range(sides):
            a = 6.283 * j / sides; k = 1 + rough * kit.noise3(math.cos(a) * 1.7 + seed, math.sin(a) * 1.7, i * 0.22) * 2 + rough * 0.8 * kit.noise3(math.cos(a) * 5, math.sin(a) * 5 + seed, i * 0.12)
            v.append(p + (side * math.cos(a) + up * math.sin(a)) * radii[i] * k)
    n = len(pts)
    f = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(n - 1) for j in range(sides)]
    f += [tuple(range(sides))[::-1], tuple((n - 1) * sides + j for j in range(sides))]
    return kit._mesh(name, v, f, mat, smooth=60)


def grow(rnd, start, way, length, r, depth, out, bend=0.22, lift=0.05, kids=(3, 5), step=0.22, droop=0.0):
    """Adds boughs to `out` as (points, radii, depth)."""
    n = max(3, int(length / step)); p, d = Vector(start), Vector(way).normalized(); pts, rr = [p.copy()], [r]
    wander = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.6)))
    for i in range(n):
        if rnd.random() < 0.3: wander = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.6)))
        d = (d + wander * bend + Vector((0, 0, lift))).normalized(); p = p + d * length / n; pts.append(p.copy()); rr.append(max(0.007, r * (1 - 0.90 * ((i + 1) / n) ** 1.05)))
    out.append((pts, rr, depth))
    if depth <= 0: return out
    for _ in range(rnd.randint(*kids)):
        i = int(n * rnd.uniform(0.38, 0.98)); base = (pts[min(i + 1, n)] - pts[i]).normalized(); a = rnd.uniform(0, 6.283); o = base.orthogonal().normalized()
        side = Matrix.Rotation(a, 3, base) @ o; angle = math.radians(rnd.uniform(34, 68))
        grow(rnd, pts[i], base * math.cos(angle) + side * math.sin(angle), length * rnd.uniform(0.42, 0.68), rr[i] * rnd.uniform(0.5, 0.72), depth - 1, out, bend * 1.15, lift - droop, kids, step * 0.85, droop)
    return out


def thread(name, color, power):
    """Fine lattice: threads, rime and blades of grass, bright at the root."""
    m, t, p = material(name); m["lattice"] = 1; z = t.node("Attribute", 2, {"attribute_name": "rise"}); n = t.noise(t.node("TexCoord", 3), 14.0, 4.0)
    p.inputs["Base Color"].default_value = (*[0.25 + 0.6 * c for c in color], 1); p.inputs["Roughness"].default_value = 0.08; p.inputs["Transmission Weight"].default_value = 0.85; p.inputs["IOR"].default_value = 1.35
    p.inputs["Emission Color"].default_value = (*color, 1); facet = t.node("VectorMath", 1, {"operation": "DOT_PRODUCT"}, _0=t.node("NewGeometry", 3), _1=(0.62, -0.30, 0.72)); each = t.node("NewGeometry", 8)
    t.put(p.inputs["Emission Strength"], t.mul(t.mul(t.math("POWER", t.math("SUBTRACT", 1.05, z), 1.4), t.mul(t.ramp(n, 0.2, 0.7), power * 1.5)), t.mul(t.math("ADD", 0.16, t.mul(t.ramp(facet, -0.1, 0.95), 1.1)), t.math("ADD", 0.45, t.mul(each, 0.9))))); return m


def blade_mat(name, hot, cold, power):
    """Glass grass. The `lum` of the mesh says where the light comes out."""
    m, t, p = material(name); m["lattice"] = 1; l = t.node("Attribute", 2, {"attribute_name": "lum"}); facet = t.node("VectorMath", 1, {"operation": "DOT_PRODUCT"}, _0=t.node("NewGeometry", 3), _1=(0.62, -0.30, 0.72))
    p.inputs["Base Color"].default_value = (*[0.2 + 0.5 * c for c in cold], 1); p.inputs["Roughness"].default_value = 0.10; p.inputs["Transmission Weight"].default_value = 0.7; p.inputs["IOR"].default_value = 1.35
    t.put(p.inputs["Emission Color"], t.mix(t.ramp(l, 0.15, 0.9), (*cold, 1), (*hot, 1))); t.put(p.inputs["Emission Strength"], t.mul(t.mul(l, power), t.math("ADD", 0.35, t.mul(t.ramp(facet, -0.2, 0.95), 0.9)))); return m


def blades(rnd, mat, n, w, size, lean=0.5, wide=0.013):
    """A tuft of `n` bent blades, lit in the middle and at the tips. Gives the mesh and the places of the tips."""
    v, f, lum, tips = [], [], [], []
    for _ in range(n):
        a = rnd.uniform(0, 6.283); r = rnd.random() ** 0.7; L = rnd.uniform(*size) * (1.15 - 0.45 * r); at = Vector((w * r * math.cos(a), w * r * math.sin(a), 0.0)); b = a + rnd.uniform(-0.7, 0.7); out = Vector((math.cos(b), math.sin(b), 0)); side = Vector((-math.sin(b), math.cos(b), 0))
        tilt, curl, h = lean * (0.25 + 0.75 * r) * rnd.uniform(0.6, 1.2), rnd.uniform(0.1, 0.6) * lean, wide * rnd.uniform(0.7, 1.3); tip = rnd.uniform(0.15, 1.0) ** 1.6 * (1 - 0.55 * r); base = len(v)
        for i in range(7):
            t = i / 6; q = at + out * L * (tilt * t + curl * t * t) + Vector((0, 0, L * (t - 0.45 * curl * t * t) - 0.02)); k = h * (1 - t ** 1.7) * (0.75 + 0.6 * math.sin(math.pi * min(1, t * 1.4))) + 0.0012
            v += [q - side * k, q + side * k, q + (out * 0.4 + Vector((0, 0, 0.6))) * k]; lum += [min(1, 0.035 + 0.85 * (1 - r) ** 1.4 * math.exp(-t * 3.2) + tip * math.exp(-(1 - t) * 5.5))] * 3
            if i: c = base + 3 * i; f += [(c - 3 + j, c - 3 + (j + 1) % 3, c + (j + 1) % 3, c + j) for j in range(3)]
        tips.append((q, out * 0.5 + Vector((0, 0, 1)), tip))
    o = kit._mesh("blades", v, f, mat); o.data.attributes.new("lum", "FLOAT", "POINT").data.foreach_set("value", lum); return o, tips


def soil():
    """Mud with old leaves, let out at the rim by `bare`."""
    if "soil" not in MATS:
        m = MATS["soil"] = kit.texture("brown_mud_leaves_01", scale=0.8, tint=(0.40, 0.42, 0.44), bump=2.0); p, t = kit.principled(m), kit.Tree(m); g = t.noise(t.node("TexCoord", 3), 42.0, 3.0)
        t.put(p.inputs["Alpha"], t.ramp(t.math("ADD", t.node("Attribute", 2, {"attribute_name": "bare"}), t.mul(t.math("SUBTRACT", g, 0.5), 0.9)), 0.95, 0.45))
    return MATS["soil"]


def litter(rnd, r, n, z=0.05):
    """Dead leaves drawn up around a foot."""
    v, f = [], []
    for _ in range(n):
        a, d = rnd.uniform(0, 6.283), r * math.sqrt(rnd.random()); L, W = rnd.uniform(0.025, 0.05), rnd.uniform(0.010, 0.02); M = Matrix.Translation((d * math.cos(a), d * math.sin(a), z * max(0, 1 - (d / r) ** 2) + 0.012)) @ Euler((rnd.uniform(-0.7, 0.7), rnd.uniform(-0.7, 0.7), rnd.uniform(0, 6.28))).to_matrix().to_4x4(); b = len(v); c = rnd.uniform(0.2, 0.6) * W
        v += [M @ Vector(q) for q in ((-L, 0, 0), (-0.2 * L, W, c), (0.5 * L, 0.7 * W, c), (L, 0, 0), (0.5 * L, -0.7 * W, c), (-0.2 * L, -W, c), (0, 0, 0))]; f += [(b, b + 6, b + 1), (b + 1, b + 6, b + 2), (b + 2, b + 6, b + 3), (b + 3, b + 6, b + 4), (b + 4, b + 6, b + 5), (b + 5, b + 6, b)]
    if "leaf" not in MATS: MATS["leaf"] = kit.paint("leaf", (0.060, 0.045, 0.034), vary=0.6)
    return kit._mesh("litter", v, f, MATS["leaf"])


def rime(spots, mat, rnd, size=(0.03, 0.13), name="rime", fat=(0.14, 0.24)):
    """A crust of tiny crystals: one mesh of five-sided points, for each (place, direction, scale)."""
    v, f, up = [], [], []
    for at, way, k in spots:
        at, way = Vector(at), Vector(way).normalized(); s = way.orthogonal().normalized(); u = way.cross(s); h = rnd.uniform(*size) * k; r = h * rnd.uniform(*fat); q0 = rnd.uniform(0, 6); b = len(v)
        for z, w in ((-0.2, 0.7), (rnd.uniform(0.45, 0.75), 1.0)): v += [at + way * h * z + (s * math.cos(q) + u * math.sin(q)) * r * w for q in [q0 + 1.2566 * j for j in range(5)]]; up += [0.0 if z < 0 else 0.6] * 5
        v.append(at + way * h + (s * rnd.uniform(-0.3, 0.3) + u * rnd.uniform(-0.3, 0.3)) * r); up.append(1.0)
        f += [(b + j, b + (j + 1) % 5, b + 5 + (j + 1) % 5, b + 5 + j) for j in range(5)] + [(b + 5 + j, b + 5 + (j + 1) % 5, b + 10) for j in range(5)]
    o = kit._mesh(name, v, f, mat); o.data.attributes.new("rise", "FLOAT", "POINT").data.foreach_set("value", up); return o


def patch(rnd, at, along, out, r, many, k=1.0):
    """Spots for a clump of crystals on a bough of radius `r`: tall in the middle, low at the rim."""
    along, out = Vector(along).normalized(), Vector(out).normalized(); got = []
    for i in range(many):
        f = math.sqrt(i / many); a = rnd.uniform(0, 6.283); q = Matrix.Rotation(f * math.sin(a) * 1.25, 3, along) @ out
        got.append((Vector(at) + along * f * math.cos(a) * (0.10 + r * 0.9) + q * r * 0.86, q + along * f * math.cos(a) * 0.9 + Vector((0, 0, 0.35)), k * (1.75 - 1.25 * f) * rnd.uniform(0.75, 1.2)))
    return got


def shard_to(at, d, h, r, rnd, mats, flaws=1, core=True, inside=0.42, foot=None):
    made = shard(h, r, rnd, mats, (0, 0, 0), (0, 0), rnd.uniform(0, 6.28), flaws, core, inside, foot)
    m = Matrix.Translation(at) @ Vector(d).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    for o in made: o.data.transform(m)
    return made


WIND = Vector((0.30, 0.12, 0.0))


def seam(m, color, power=0.9, top=3.0):
    """Light that climbs in the cracks of the bark and dies on the way up."""
    t, p = kit.Tree(m), kit.principled(m); at = t.node("TexCoord", 3); z = t.xyz(t.node("NewGeometry", 0), 2)
    n = t.noise(t.node("Mapping", Vector=at, Scale=(1, 1, 0.24)), 3.4, 4.0, 0.55); line = t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", n, 0.5)), 0.030, 0.008)
    fall = t.math("POWER", t.math("SUBTRACT", 1.0, t.math("MULTIPLY", z, 1.0 / top), True), 1.2); gate = t.ramp(t.noise(at, 1.3, 2.0), 0.40, 0.58)
    p.inputs["Emission Color"].default_value = (*color, 1); t.put(p.inputs["Emission Strength"], t.mul(t.mul(line, gate), t.mul(fall, power))); m["gb"] = 0; return m


def glazed(path, radii, mat, rnd, thick=0.016, start=0.0, sides=8):
    """A coat of ice on a bough, thicker below."""
    i = min(len(path) - 3, int(start * len(path))); q = rnd.uniform(0, 90); m = len(path) - 1; fat = [thick * (0.7 + 0.8 * abs(kit.noise3(k * 0.7 + q, q))) * min(1.0, (k - i + 0.05) / 3 if i else 1.0) * (1 - 0.75 * k / m) for k in range(m + 1)]
    return limb([Vector(p) - Vector((0, 0, 0.45 * fat[k])) for k, p in enumerate(path) if k >= i], [radii[k] * (1.06 if k > i or not i else 0.9) + max(0.0, fat[k]) for k in range(i, len(path))], mat, rnd, sides, 0.10, "glaze")


def drips(rnd, paths, mat, longest=0.8, every=0.055, low=0.9):
    """Combs of hanging glass under boughs, with a light in the last drop. `paths` are (points, radii, gain)."""
    v, f, up = [], [], []
    for path, radii, gain in paths:
        q = rnd.uniform(0, 90); s = 0.0
        for a, b, ra in zip(path, path[1:], radii):
            n = max(1, round((b - a).length / every))
            for j in range(n):
                s += every; k = kit.noise3(s * 1.7 + q, q * 0.3) + 0.18
                if k < 0: continue
                at = a.lerp(b, (j + rnd.random()) / n) - Vector((0, 0, ra * 0.7)); L = min(longest * gain * (0.10 + 1.5 * k) * rnd.uniform(0.25, 1.0) ** 1.3, at.z - 0.25)
                if at.z < low or L < 0.03: continue
                r = 0.007 + 0.020 * min(1.0, L); c = len(v); q0 = rnd.uniform(0, 6); w = [rnd.uniform(-0.012, 0.012) for _ in range(2)]
                for t, k2, e in ((0, 1.25, 0.55), (0.2, 0.75, 0.80), (0.55, 0.50, 0.95), (0.86, 0.26, 0.40), (0.95, 0.24, 0.0)): m = at - Vector((0, 0, L * t)) + WIND * L * 0.10 * t * t + Vector((w[0] * t, w[1] * t, 0)); v += [m + Vector((math.cos(q0 + 1.5708 * h), math.sin(q0 + 1.5708 * h), 0)) * r * k2 for h in range(4)]; up += [e] * 4
                v.append(at - Vector((0, 0, L)) + WIND * L * 0.10); up.append(0.0); f += [(c + 4 * i + h, c + 4 * i + (h + 1) % 4, c + 4 * i + 4 + (h + 1) % 4, c + 4 * i + 4 + h) for i in range(4) for h in range(4)] + [(c + 16 + h, c + 16 + (h + 1) % 4, c + 20) for h in range(4)]
    if not v: return []
    o = kit._mesh("drips", v, f, mat, smooth=50); o.data.attributes.new("rise", "FLOAT", "POINT").data.foreach_set("value", up); return [o]


def hoar(rnd, paths, mat, every=0.045, size=(0.02, 0.10)):
    """Needles that the wind drew out of the boughs."""
    way = WIND.normalized(); return rime([(a.lerp(b, rnd.random()) + way * ra * 0.6, way + Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(-0.1, 0.9))), 1.0) for path, radii, _ in paths for a, b, ra in zip(path, path[1:], radii) for _ in range(max(1, round((b - a).length / every)))], mat, rnd, size, "hoar", (0.05, 0.09))


def spines(rnd, at, way, h, mats, r=0.05, n=4):
    """Long thin quartz out of a joint, all with the wind."""
    way = Vector(way).normalized(); s = way.orthogonal().normalized(); u = way.cross(s); o = []
    for i in range(n): a = rnd.uniform(0, 6.283); side = s * math.cos(a) + u * math.sin(a); k = h * rnd.uniform(0.3, 1.0) if i else h; o += shard_to(Vector(at) + side * r * 0.5 - way * k * 0.06, way + side * rnd.uniform(0.05, 0.42), k, k * rnd.uniform(0.034, 0.05) + 0.006, rnd, rnd.choice(mats), 0, core=k > 0.25, foot=0.8)
    return o


def flows(rnd, p, q, sets, n, who=()):
    """What ran down a trunk and set: columns that widen to the ground, with light in them."""
    o = []
    for _ in range(n):
        a = rnd.uniform(-2.5, 0.95)
        if any(abs((math.degrees(a) + 45 - w[2] + 180) % 360 - 180) < 40 for w in who): continue
        top = max(3, int(len(p) * rnd.triangular(0.12, 0.62, 0.3))); w = rnd.uniform(0.6, 1.25); seed = rnd.uniform(0, 90); pts, rr = [], []
        for i in range(top, -1, -1): k = 1 - i / top; b = a + 0.5 * kit.noise3(i * 0.3 + seed, seed); pts.append(p[i] + Vector((math.cos(b), math.sin(b), 0)) * q[i] * (0.95 + 0.12 * k)); rr.append((0.014 + 0.085 * k ** 0.9) * w * (1 + 0.35 * kit.noise3(i * 0.9 + seed, 3.0)))
        s = rnd.choice(sets); o.append(limb(pts, rr, s[0], rnd, 9, 0.14, "flow")); c = limb(pts, [x * 0.45 for x in rr], s[1], rnd, 6, 0.1, "heart_flow"); rise(c, -0.1, max(1.0, pts[0].z)); o.append(c)
    return o


def tree(rnd, bark, low, high, clear, h=7.0, r=0.3, lean=(0.05, 0.0), first=7, fork=0.34, wide=1.0, size=1.0, kids=(2, 4), hang=1.0, thorns=9, foot=3, run=6, who=(), droop=0.07, fine=None):
    """A black tree under ice. `low` lights the foot, `high` hangs in the crown, `who` are people in the lattice around the trunk: (body, pose, degrees from the viewer)."""
    trunk = grow(rnd, (0, 0, -0.1), (lean[0], lean[1], 1), h * 0.8, r, 0, [], 0.12, 0.02)[0]; boughs = [trunk]; p, q, _ = trunk; n = len(p); q0 = rnd.uniform(0, 6)
    for j in range(first):
        k = fork + (0.97 - fork) * (j / max(1, first - 1)) ** 0.9; i = min(n - 2, int(n * k)); base = (p[i + 1] - p[i]).normalized(); a = q0 + j * 2.4 + rnd.uniform(-0.4, 0.4); angle = math.radians(rnd.uniform(46, 72) * (1.12 - 0.5 * k))
        grow(rnd, p[i], base * math.cos(angle) + Vector((math.cos(a), math.sin(a), 0)) * math.sin(angle), h * 0.44 * wide * rnd.uniform(0.75, 1.15) * (1.2 - 0.6 * k), q[i] * rnd.uniform(0.55, 0.75), 2, boughs, 0.26, 0.07, kids, 0.20, droop)
    for i in range(rnd.randint(7, 9)):
        a = i * 0.78 + rnd.uniform(-0.3, 0.3); w = rnd.uniform(0.8, 1.7) * (r / 0.3); s = r * rnd.uniform(0.36, 0.55); c = rnd.uniform(-0.6, 0.6)
        boughs.append(([Vector((math.cos(a + k * c) * w * k, math.sin(a + k * c) * w * k, r * 2.1 * (1 - k) ** 2.2 - 0.06 * k + 0.05 * math.sin(k * 7 + i) * k)) for k in [j / 9 for j in range(10)]], [s * (1 - 0.82 * j / 9) for j in range(10)], -1))
    o = [limb(a, b, bark, rnd, 16 if a is p else 9 if d > 1 else 6) for a, b, d in boughs]; arms = [b for b in boughs if b[2] >= 0 and b[0] is not p]
    o += [glazed(a, b, clear, rnd, 0.010 + 0.005 * d, rnd.uniform(0, 0.4) if d > 1 else 0.0, 7) for a, b, d in arms]
    hung = [(a, b, {2: 1.0, 1: 0.8, 0: 0.5}[d]) for a, b, d in arms]; fine = fine or high[0][3]; o += drips(rnd, hung, fine, 0.95 * hang * size) + [hoar(rnd, hung, fine)]
    for _ in range(thorns):
        a, b, d = rnd.choice([x for x in arms if x[2] > 0]); i = rnd.randint(1, len(a) - 2); o += spines(rnd, a[i], WIND * rnd.uniform(0.6, 1.8) + Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0.5, 1.2))), size * rnd.choice((0.35, 0.5, 0.7, 1.0)), high, b[i], rnd.randint(3, 5))
    o += flows(rnd, p, q, low, run, who)
    for i in range(foot):
        a = math.radians((-105, 30, 150, -20)[i % 4] + rnd.uniform(-22, 22)); d = r * rnd.uniform(1.9, 2.5); k = size * (1.0, 1.25, 1.1, 0.55)[i % 4] * rnd.uniform(0.85, 1.1)
        if any(abs((math.degrees(a) + 45 - w[2] + 180) % 360 - 180) < 48 for w in who): k *= 0.42
        o += cluster(rnd, low, 8, 1.45 * k, 0.15 * k, 0.34 * k, (d * math.cos(a), d * math.sin(a), 0), 24, 9)
    for w in who: o += held(rnd, w[0], w[1], w[2], r, low)
    return o + crust(rnd, low, r * 3.6, 12, chips=26)


# ---------------------------------------------------------------- people in the lattice

def pale(o, tone=(0.96, 0.97, 1.0), lift=0.46, edge=(0.20, 0.13, 0.42)):
    """Lets a body be seen in its own colours behind the glass, where no lamp of the renderer reaches a face, with a rim, violet for people."""
    for m in {s.material for s in o.material_slots if s.material}:
        p, t = kit.principled(m), kit.Tree(m, "PALE_"); c = t.source(p.inputs["Base Color"]); bump = t.source(p.inputs["Normal"]) if p.inputs["Normal"].is_linked else t.node("NewGeometry", 1)
        c = t.node("Gamma", Color=t.node("HueSaturation", Saturation=0.92, Color=c), Gamma=0.80); k = t.ramp(t.node("VectorMath", 1, {"operation": "DOT_PRODUCT"}, _0=bump, _1=(-0.10, -0.62, 0.78)), -0.75, 1.0)
        shade = t.mul(t.mul(t.math("ADD", 0.10, t.mul(t.math("POWER", k, 1.5), 1.1)), t.ao(0.16)), lift); rim = t.math("POWER", t.node("LayerWeight", 1, _0=0.35), 2.2)
        lit = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=t.mix(1.0, c, (*tone, 1), "MULTIPLY")); t.put(lit.node.inputs[3], shade); e = t.node("Emission", Color=t.mix(t.mul(rim, 0.6), lit, (*edge, 1)))
        a = t.source(p.inputs["Alpha"]); e = t.node("MixShader", _0=a, _1=t.node("BsdfTransparent"), _2=e) if isinstance(a, bpy.types.NodeSocket) else e; m["own"] = e.node.name; m["gb"] = 0
    return o


def flat_hand(p, side, up=(0.1, 0, 1), out=(1, 0, 0)):
    """The turn of a hand that lies on a pane: fingers along `up`, palm to `out`, both forward, left, up."""
    import body
    d, across, n = p.b.palm[side]; up, out = body.at(*up).normalized(), body.at(*out).normalized(); k = 1 if d.cross(across).dot(n) > 0 else -1; w = out.cross(up) * k
    return (body.frame(up, w) @ body.frame(d, across).inverted()) @ p.b.rot[f"{side} Hand"]


def p_afloat(p, at): p.step("L", at(0.02, 0.07, 0.03), 6, 48); p.step("R", at(-0.13, -0.08, 0.10), -4, 58); p.reach("L", at(0.17, 0.31, 1.20), at(-0.5, 0.6, -0.5)); p.reach("R", at(0.10, -0.27, 0.96), at(-0.5, -0.6, -0.5)); p.curl("L", 0.40); p.curl("R", 0.30); p.bend(6, -5, 6); p.look(12, 18, 12)
def p_curled(p, at): p.bend(0, 26, 0); p.step("L", at(0.20, 0.08, 0.46), 0, 30); p.step("R", at(0.25, -0.08, 0.40), 0, 36); p.reach("L", at(0.46, 0.03, 0.74), at(-0.1, 0.9, -0.3)); p.reach("R", at(0.46, -0.04, 0.68), at(-0.1, -0.9, -0.3)); p.curl("L", 0.4); p.curl("R", 0.4); p.look(6, -2, 10)
def p_palm(p, at): p.reach("R", at(0.62, -0.17, 1.24), at(-0.1, -0.8, -0.6)); p.curl("R", 0.22, 0.1); p.reach("L", at(0.17, 0.02, 1.06), at(-0.3, 0.8, -0.5)); p.curl("L", 0.35); p.look(-7, 8, 6)
def p_palms(p, at): p.reach("R", at(0.28, -0.23, 1.46), at(-0.2, -0.8, -0.6), flat_hand(p, "R")); p.reach("L", at(0.60, 0.20, 1.12), at(-0.1, 0.8, -0.6)); p.curl("R", 0.04, 0.0); p.curl("L", 0.25, 0.1); p.bend(0, 8, 0); p.look(5, 16, -8)
def p_folded(p, at): p.reach("L", at(0.20, -0.07, 1.14), at(-0.2, 0.7, -0.6)); p.reach("R", at(0.18, 0.08, 1.07), at(-0.2, -0.7, -0.6)); p.curl("L", 0.35); p.curl("R", 0.35); p.look(-10, 20, 7)


def inside(who, block, name, reach=False):
    """Prints OUT when a body pokes through its convex block. With `reach` a hand may."""
    bpy.context.view_layer.update(); m = block.matrix_world; faces = [((m @ p.center), (m.to_3x3() @ p.normal).normalized()) for p in block.data.polygons]; w = who.matrix_world
    far = max(((w @ v.co) - c).dot(n) for v in list(who.data.vertices)[::7] for c, n in faces if n.z > -0.7)
    if far > 0.30 or 0.005 < far and not reach: print("OUT", name, round(far, 3), "m", flush=True)


def inner():
    """The violet set. It tells that somebody is inside."""
    if "inner" not in MATS: MATS["inner"] = lattice(tag="_in")["inner"]
    return MATS["inner"]


def held(rnd, name, pose, turn, r, sets, tall=2.12, off=0.24):
    """Somebody who stood at a trunk and was taken in. `turn` is measured from the viewer."""
    a = math.radians(turn - 45); d = r + off; up = {p_afloat: 0.36, p_curled: 0.05}.get(pose, 0.10); tall = 1.75 if pose is p_curled else tall; who = pale(someone(name, pose), lift=0.55 if pose is p_curled else 0.46); at = (d * math.cos(a), d * math.sin(a), up); o = put([who], at, turn + 45); ice_ = MATS.get("held") or ice("held", 1.02); MATS["held"] = ice_
    deep, front = (0.78, -0.20) if pose is p_curled else (0.55, 0); block = mass(rnd, ice_, 0.66, deep, tall + up, (0, front, 0), 30); o += put([block, *bones(rnd, inner(), 0.42, -0.30, tall, 3)], (at[0], at[1], 0), turn + 45); inside(who, block, name, pose in (p_palm, p_palms)); s = put([couch(0.44, 0.34, inner()[1])], (at[0], at[1], 0), turn + 45); o += s
    for i in range(9):
        q = a + math.radians(rnd.uniform(35, 120) * (1 if i % 2 else -1)); h = rnd.uniform(0.5, 1.5); t = rnd.uniform(0.05, 0.32); o += shard_to((at[0] + 0.50 * math.cos(q), at[1] + 0.50 * math.sin(q), 0), (math.cos(q) * t, math.sin(q) * t, 1), h, h * rnd.uniform(0.09, 0.13), rnd, rnd.choice(sets), 1)
    for i in range(7): q = a + math.radians(rnd.uniform(-60, 60)); h = rnd.uniform(0.14, 0.38); o += shard_to((at[0] + 0.55 * math.cos(q), at[1] + 0.55 * math.sin(q), 0), (math.cos(q) * 0.5, math.sin(q) * 0.5, 1), h, h * 0.16, rnd, rnd.choice(sets), 0)
    return o


def couch(sx, sy, m, z=0.035):
    """The light under somebody who lies or stands in a block."""
    n = 28; o = kit._mesh("heart_couch", [(sx * k * math.cos(6.283 * i / n), sy * k * math.sin(6.283 * i / n), z) for k in (0.35, 0.7, 1.0) for i in range(n)], [tuple(range(n))] + [(r * n + i, r * n + (i + 1) % n, r * n + n + (i + 1) % n, r * n + n + i) for r in range(2) for i in range(n)], m)
    o.data.attributes.new("rise", "FLOAT", "POINT").data.foreach_set("value", [x for x in (0.30, 0.42, 0.62) for _ in range(n)]); return o


def bark(name="bark", tint=(0.21, 0.235, 0.275), light=None, power=0.32):
    m = kit.texture("jolcham_oak_bark_01", scale=0.9, tint=tint, bump=2.4); m.name = name; kit.weather(m, soot=0.45, fade=0.35); return seam(m, light, power) if light else m


SEAM = (0.20, 0.41, 0.37), (0.22, 0.37, 0.35)


def crown(dry=False):
    """What hangs in the boughs."""
    return thread("crown_dry", (0.50, 0.56, 0.52), 0.05) if dry else thread("crown", (0.46, 0.62, 0.57), 0.06)


def clear_ice(tag=""): return glass("glaze" + tag, (0.62, 0.74, 0.70), 1.30, 0.12, 0.35, 0.22, None, 0.2)


def trees(only=()):
    bank = Bank("art/props/glasswood_trees", only, sharpen=0.25); g, dim = lattice(), lattice(0.28, "_dim"); b, vb, coat = bark(light=SEAM[0]), bark("bark_violet", light=SEAM[1]), clear_ice(); ct, cv = crown(), crown(True)
    low, high = [g["teal"], g["teal"], g["deep"], g["ash"]], [dim["teal"], dim["deep"], dim["teal"], dim["ash"]]
    vlow, vhigh = [g["smoke"], g["smoke"], g["ash"]], [dim["ash"], dim["smoke"], dim["deep"]]; R = random.Random
    plan = {
        "glass_tree_1": lambda: tree(R(11), b, low, high, coat, fine=ct, h=7.5, r=0.30, lean=(0.06, 0.02)),
        "glass_tree_2": lambda: tree(R(22), b, low, high, coat, fine=ct, h=6.5, r=0.26, lean=(-0.10, 0.05), size=0.85, hang=1.25, run=4, foot=2),
        "glass_tree_3": lambda: tree(R(33), vb, vlow, vhigh, coat, fine=cv, h=8.0, r=0.34, lean=(0.03, 0.05), first=8),
        "glass_tree_4": lambda: tree(R(44), b, low, high, coat, fine=ct, h=5.5, r=0.26, lean=(0.26, 0.05), first=6, wide=1.2, size=0.9, foot=4, run=8),
        "glass_tree_5": lambda: tree(R(581), b, low, high, coat, fine=ct, h=8.8, r=0.46, first=9, size=1.1, foot=3, run=9, thorns=13),
        "glass_tree_6": lambda: tree(R(66), vb, vlow, vhigh, coat, fine=cv, h=6.0, r=0.24, lean=(-0.05, 0.12), size=0.75, hang=1.5, foot=2, run=4),
        "glass_tree_7": lambda: tree(R(77), b, low, high, coat, fine=ct, h=7.0, r=0.30, lean=(0.02, 0.08), hang=1.7, thorns=5, foot=2, droop=0.14),
        "glass_tree_8": lambda: tree(R(88), vb, vlow, vhigh, coat, fine=cv, h=4.6, r=0.22, lean=(0.24, -0.10), first=5, wide=1.25, size=0.7, foot=3, run=5),
        "glass_tree_9": lambda: tree(R(133), vb, vlow, vhigh, coat, fine=cv, h=7.6, r=0.34, lean=(-0.05, 0.10), first=8, who=[("Female_Adult_02", p_afloat, 6)]),
        "glass_tree_10": lambda: tree(R(155), b, low, high, coat, fine=ct, h=8.6, r=0.46, lean=(0.0, 0.04), first=9, size=1.1, run=8, thorns=11, who=[("Male_Adult_05", p_folded, -36), ("Female_Adult_13", p_palm, 32)]),
        "glass_tree_11": lambda: tree(R(177), b, low, high, coat, fine=ct, h=6.0, r=0.30, lean=(-0.16, 0.10), first=6, wide=1.15, hang=1.3, run=6, who=[("Female_Adult_08", p_curled, -4)]),
    }
    for name, make in plan.items(): bank.draw(name, lambda s: jewel(s, name, make(), 40))
    bank.sheet.save()


# ---------------------------------------------------------------- borders

def shifted(objs, x, y=0.0, z=0.0, turn=0.0): return put(objs, (x, y, z), turn)


def boulder(rnd, at, size, tint=(0.17, 0.19, 0.22)):
    o = kit.ph_model(rnd.choice(("namaqualand_boulder_02", "namaqualand_boulder_03"))); kit.place(o, at, (0, 0, rnd.uniform(0, 360)), 1, size)
    for m in o.data.materials: p, t = kit.principled(m), kit.Tree(m); t.put(p.inputs["Base Color"], t.mix(1.0, t.source(p.inputs["Base Color"]), (*tint, 1), "MULTIPLY")); p.inputs["Roughness"].default_value = 0.8
    kit.weather(o, soot=0.45, moss=0.22, dust=0.2, fade=0.4); return o


def thicket(seed, low, high, coat, b, tall=1.0, who=(), fine=None):
    """Six metres of border: trunks, rock and spears in one mass, front to Blender -Y. `who` are (body, pose, x, y, turn) in one great block."""
    rnd = random.Random(seed); o = []; k = -1 if seed % 2 else 1
    for x, y, h in ((-2.0, 0.45, 5.6), (0.2, 0.8, 6.6), (2.1, 0.35, 5.2)): o += shifted(tree(rnd, b, low, high, coat, h * tall * rnd.uniform(0.92, 1.08), 0.27, (rnd.uniform(-0.12, 0.12), rnd.uniform(-0.05, 0.1)), first=5, size=0.8, foot=0, run=4, thorns=5, kids=(2, 3), fine=fine), x + rnd.uniform(-0.2, 0.2), y)
    o += [boulder(rnd, (x, y, -0.15), s) for x, y, s in ((-1.1 * k, 0.1, 1.2), (2.6, 0.0, 1.0), (-2.7, -0.1, 0.9))]
    if who:
        mid = sum(w[2] for w in who) / len(who); half = 0.80 + (max(w[2] for w in who) - min(w[2] for w in who)) / 2; block = MATS.get("held") or ice("held", 1.02); MATS["held"] = block
        stone = mass(rnd, block, half, 0.90, 2.6, (mid, -0.52, 0), 42)
        for name, pose, x, y, turn in who: got = put([pale(someone(name, pose), lift=0.48 if y < -0.4 else 0.36)], (x, y, 0.34 if pose is p_afloat else 0.12), turn); inside(got[0], stone, name, pose in (p_palm, p_palms)); o += got
        o += [stone, *cluster(rnd, low, 9, 2.5, 0.27, half * 0.75, (mid, 0.02, 0), 12, 0, squash=(1.2, 0.25)), couch_at(half * 0.9, 0.55, inner()[1], mid, -0.52)] + ring(rnd, low, half + 0.10, 0.92, 15, 2.3, 0.22, (mid, -0.52)); side = -math.copysign(1, mid or 1)
        o += cluster(rnd, low, 11, 2.5 * tall, 0.25, 0.75, (mid + side * (half + 1.0), -0.72, 0), 26, 12)
    else:
        o += cluster(rnd, low, 13, 3.0 * tall, 0.30, 0.95, (0.9 * k, -0.7, 0), 26, 12) + cluster(rnd, low, 9, 1.9, 0.2, 0.6, (-1.6 * k, -0.85, 0), 30, 10)
    return o + crust(rnd, low, 1.5, 18, (-1.3, -0.95), 24, (1, 0.5)) + crust(rnd, low, 1.5, 18, (1.4, -0.95), 24, (1, 0.5))


def couch_at(sx, sy, m, x, y): return put([couch(sx, sy, m)], (x, y, 0))[0]


def wires(lines, r, m):
    """Thin wire through points, one mesh."""
    v, f = [], []
    for q in lines:
        for a, b in zip(q, q[1:]):
            d = (b - a).normalized(); x = d.orthogonal().normalized(); y = d.cross(x); c = len(v)
            v += [e + (x * math.cos(k * 2.0944) + y * math.sin(k * 2.0944)) * r for e in (a, b) for k in range(3)]; f += [(c + k, c + (k + 1) % 3, c + 3 + (k + 1) % 3, c + 3 + k) for k in range(3)]
    return kit._mesh("wires", v, f, m)


def rusty():
    if "rusty" not in MATS: MATS["rusty"] = kit.paint("rusty", kit.rgb("#6d6f6a"), 0.4, vary=0.2); kit.weather(MATS["rusty"], rust=0.6, grime=0.4)
    return MATS["rusty"]


def edge_of(rnd, sets, path, h, r, every=0.16):
    """Glass that grows along a line: spears of uneven height, all with the wind."""
    o = []; q = rnd.uniform(0, 90)
    for a, b in zip(path, path[1:]):
        for i in range(max(1, round((b - a).length / every))):
            at = a.lerp(b, rnd.random()); k = h * max(0.12, 0.35 + 1.3 * kit.noise3(at.x * 0.9 + q, at.y * 0.9, q)) * rnd.uniform(0.6, 1.1); o += shard_to(at + Vector((0, rnd.uniform(-0.12, 0.08), 0)), WIND * rnd.uniform(0.3, 1.8) + Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.45, 0.15), 1)), k, max(0.03, k * r) * rnd.uniform(0.8, 1.3), rnd, rnd.choice(sets), 1 if k > 0.5 else 0)
    return o


def glass_fence(rnd, sets, fine, L=4.6, H=1.9):
    """A wire fence that glass climbs and pulls down."""
    sag = lambda u, z: Vector((u - L / 2, 0.16 * math.sin(u * 1.15) * z / H - 0.30 * (z / H) ** 2 * math.exp(-((u - 3.1) / 0.9) ** 2), z * (1 - 0.10 * math.exp(-((u - 3.1) / 0.8) ** 2)))); lines = []
    for k in (-1, 1):
        s0 = -H if k > 0 else 0.0
        while s0 < L + (0 if k > 0 else H):
            q = []
            for z in np.linspace(0.05, H, 12):
                u = s0 + k * z
                if 0 <= u <= L and ((u - 1.25) / 0.45) ** 2 + ((z - 0.55) / 0.5) ** 2 > 1: q.append(sag(u, z))
                elif len(q) > 1: lines.append(q); q = []
                else: q = []
            if len(q) > 1: lines.append(q)
            s0 += 0.13
    top = [sag(u, H) for u in np.linspace(0, L, 20)]; o = [wires(lines, 0.0045, rusty()), pipe(top, 0.022, rusty())] + [pipe([sag(u, 0) - Vector((0, 0, 0.1)), sag(u, H * 0.5), sag(u, H) + Vector((0, 0, 0.12))], 0.034, rusty()) for u in (0.0, L / 2, L)]
    o += drips(rnd, [(top, [0.02] * 20, 0.9), ([sag(u, H * 0.55) for u in np.linspace(1.9, 4.4, 14)], [0.01] * 14, 0.6)], fine, 0.9, 0.05, 0.3) + [hoar(rnd, [(top, [0.02] * 20, 1.0)], fine, 0.02, (0.02, 0.09))]
    return o + edge_of(rnd, sets, [sag(u, 0) for u in np.linspace(0.2, L - 0.1, 9)], 0.75, 0.13) + cluster(rnd, sets, 9, 1.9, 0.17, 0.42, (0.95, -0.12, 0), 26, 8, squash=(1.3, 0.6)) + crust(rnd, sets, 1.6, 10, (0.2, -0.3), 22, (1.3, 0.35))


def glass_cable(rnd, sets, fine, L=6.4, H=3.5):
    """Two leaning posts. Glass hangs along the lines between them, and one line has come down."""
    wood = kit.texture("old_planks_02", scale=0.7, tint=(0.34, 0.33, 0.31)); kit.weather(wood, soot=0.3, grime=0.5, moss=0.2); o = []; ends = []
    for x, lean in ((-L / 2, (0.10, -0.03)), (L / 2, (-0.16, 0.05))):
        up = Vector((x + lean[0] * H, lean[1] * H, H)); o += [limb([Vector((x, 0, -0.15)), Vector((x, 0, 0)).lerp(up, 0.5), up], [0.12, 0.105, 0.09], wood, rnd, 12, 0.05), kit.box((0.09, 1.1, 0.10), up - Vector((0, 0, 0.32)), (0, 0, rnd.uniform(-6, 6)), 0.01, wood)]
        ends.append([up + Vector((0, y, -0.18)) for y in (-0.45, 0.0, 0.45)]); o += [kit.cyl(0.03, 0.09, e - Vector((0, 0, 0.09)), mat=mat("back")) for e in ends[-1]]
    ways = [[a.lerp(b, t) - Vector((0, 0, d * 4 * t * (1 - t))) for t in np.linspace(0, 1, 26)] for a, b, d in zip(ends[0], ends[1], (0.75, 1.0, 0.6))]; low = ends[0][0]; ways[0] = [low.lerp(Vector((0.6, -0.9, 0.03)), t) - Vector((0, 0, 1.1 * t * (1 - t))) for t in np.linspace(0, 1, 16)] + [Vector((0.6 + 0.35 * k, -0.9 + 0.16 * math.sin(k * 1.4), 0.03)) for k in range(1, 6)]
    for i, w in enumerate(ways): o += [pipe(w, 0.014, mat("rubber"), False), *drips(rnd, [(w, [0.014] * len(w), (0.5, 1.5, 1.1)[i])], fine, 1.1, 0.045, 0.35), hoar(rnd, [(w, [0.014] * len(w), 1.0)], fine, 0.05, (0.02, 0.07))]
    for x in (-L / 2, L / 2): o += cluster(rnd, sets, 7, 1.25, 0.12, 0.3, (x, -0.1, 0), 30, 8)
    return o + edge_of(rnd, sets, ways[0][14:], 0.4, 0.16, 0.12)


def glass_car(rnd, sets, high, fine):
    """A car that was left on the road. The glass came up through its roof."""
    car = own("sedan", turn=90, length=4.45); bpy.context.view_layer.update(); car.data.transform(car.matrix_world); car.matrix_world = Matrix(); kit.weather(car, grime=0.45, rust=0.4, moss=0.2, dust=0.25, fade=0.75); d = car.dimensions; bpy.context.view_layer.update(); long = d.x >= d.y; o = [car]
    def top(u, w): q = (u * d.x / 2, w * d.y / 2) if long else (w * d.x / 2, u * d.y / 2); hit = touch(car, (q[0], q[1], 5), (0, 0, -1)); return hit[0] if hit else Vector((q[0], q[1], 0.0))
    at = top(0.45, 0.0); o += put(cluster(rnd, sets, 11, 1.9, 0.20, 0.55, (0, 0, 0), 34, 10, squash=(1.3, 0.8)), (at.x, at.y, at.z - 0.35))
    for u, w, h in ((-0.35, -0.3, 0.9), (-0.7, 0.2, 0.6), (0.0, 0.5, 0.7)): p = top(u, w); o += spines(rnd, p - Vector((0, 0, 0.08)), WIND * 1.2 + Vector((0, 0, 1)), h, high, 0.10, 6)
    c = Vector((d.x / 2, d.y / 2)); rim = [Vector((c.x * math.cos(a) * 1.02, c.y * math.sin(a) * 1.05, 0)) for a in np.linspace(3.3, 7.0, 16)]; o += edge_of(rnd, sets, rim, 0.8, 0.14, 0.17)
    return o + [cling(rnd, car, 420, fine, at, (0, 0, -1), 1.1)] + crust(rnd, sets, 1.8, 14, (0.4, -0.6), 26, (1.2, 0.6))


def walls(only=()):
    bank = Bank("art/props/glasswood_walls", only, sharpen=0.25); g, dim = lattice(), lattice(0.28, "_dim"); b, vb, coat = bark(light=SEAM[0]), bark("bark_violet", light=SEAM[1]), clear_ice(); ct, cv = crown(), crown(True)
    low, high, vlow, vhigh = [g["teal"], g["deep"], g["teal"], g["ash"]], [dim["teal"], dim["deep"], dim["ash"]], [g["smoke"], g["ash"], g["smoke"], g["deep"]], [dim["ash"], dim["smoke"], dim["deep"]]
    three = [("Female_Adult_14", p_palms, 0.62, -0.60, 26), ("Male_Adult_03", p_folded, 1.32, -0.22, 10), ("Female_Adult_05", p_afloat, 1.98, -0.52, 14)]; R = random.Random; two = [("Male_Adult_06", p_palm, -1.20, -0.58, 24), ("Female_Adult_02", p_afloat, -0.42, -0.42, 40)]
    plan = {"glass_wall_1": lambda: thicket(101, low, high, coat, b, fine=ct), "glass_wall_2": lambda: thicket(102, low, high, coat, b, fine=ct), "glass_wall_3": lambda: thicket(103, vlow, vhigh, coat, vb, 1.1, fine=cv), "glass_wall_4": lambda: thicket(104, vlow, vhigh, coat, vb, 1.1, fine=cv), "glass_wall_5": lambda: thicket(105, low, high, coat, b, 1.0, three, ct), "glass_wall_6": lambda: thicket(106, vlow, vhigh, coat, vb, 1.0, two, cv),
        "glass_fence": lambda: glass_fence(R(501), low, ct), "glass_cable": lambda: glass_cable(R(502), low, ct), "glass_car": lambda: glass_car(R(503), low, high, ct)}
    for i, (name, make) in enumerate(plan.items()): bank.draw(name, lambda s: jewel(s, name, make(), 40, turn=-90 if name in ("glass_wall_2", "glass_wall_4", "glass_wall_6") else 0))
    bank.sheet.save()


# ---------------------------------------------------------------- sleepers

def ice(name="ice", veil=None, murk=0.24, tip=0.0):
    """Glass so clear that one sees who is in it, milky up to `veil` metres."""
    return glass(name, (0.64, 0.80, 0.78), 1.10, 0.05, 0.22, murk, veil, 0.35, tip)


def asleep(b):
    """Draws the upper lids of a `Body` down over the eyes, in its rest shape."""
    for o in b.meshes:
        names = {g.index: g.name for g in o.vertex_groups}
        for side in "LR":
            lid = {part: [(v, g.weight) for v in o.data.vertices for g in v.groups if names[g.group].endswith(f"{side}EyeBlink{part}") and g.weight > 0.05] for part in ("Top", "Bottom")}
            if not (lid["Top"] and lid["Bottom"]): continue
            full = max(w for _, w in lid["Top"]); edge = min(v.co.z for v, w in lid["Top"] if w > full * 0.8); foot = max(v.co.z for v, w in lid["Bottom"] if w > 0.5 * max(q for _, q in lid["Bottom"])); gap = max(0.0, edge - foot)
            print("LIDS", b.name, side, len(lid["Top"]), len(lid["Bottom"]), round(gap * 1000, 1), "mm", flush=True)
            for v, w in lid["Top"]: v.co += Vector((0, -0.0015, -min(gap, 0.014))) * (w / full)


def someone(name, pose):
    """A person as a still mesh facing Blender -Y. `pose(p, at)` moves the body."""
    import body
    b = body.Body(name); asleep(b); p = body.Pose(b); pose(p, body.at); p.show(0); bpy.context.view_layer.update(); still = kit.join(list(b.meshes)); bpy.data.objects.remove(b.arm)
    for m in still.data.materials: kit.weather(m, frost=0.22, fade=0.55)
    return still


def arms_crossed(p, at): p.reach("L", at(0.20, -0.07, 1.12), at(-0.2, 0.7, -0.6)); p.reach("R", at(0.18, 0.08, 1.05), at(-0.2, -0.7, -0.6)); p.curl("L", 0.35); p.curl("R", 0.35)


def lying(o, x=0.0, y=0.0, z=0.0, turn=0.0):
    """On the back, head to Blender -X."""
    o.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix(((0, 0, -1, 0.9), (1, 0, 0, 0), (0, -1, 0, 0.10), (0, 0, 0, 1)))); return o


def glow(at, color, power, r=0.15):
    d = bpy.data.lights.new("inner", "POINT"); d.color = color; d.energy = power; d.shadow_soft_size = r; o = bpy.data.objects.new("inner", d); o.location = at; o.visible_glossy = o.visible_transmission = False; bpy.context.scene.collection.objects.link(o); return o


def mass(rnd, mat, sx, sy, h, at=(0, 0, 0), n=26, name="mass"):
    """A block of clear lattice with broken faces."""
    pts = []
    for i in range(n):
        a = 6.283 * i / n * 3 + rnd.uniform(-0.2, 0.2); k = (i % 3) / 2; pts.append((sx * math.cos(a) * (1 - 0.35 * k) * rnd.uniform(0.86, 1.06), sy * math.sin(a) * (1 - 0.35 * k) * rnd.uniform(0.86, 1.06), h * (0.0, 0.62, 1.0)[i % 3] * rnd.uniform(0.86, 1.08) - (0.05 if i % 3 == 0 else 0)))
    o = hull(pts, name, 0.01); rise(o, 0, h); o.data.materials.append(mat); o.data.transform(Matrix.Translation(at)); return o


def bones(rnd, mats, sx, sy, h, n=5):
    """Cracks that hang in a clear block."""
    o = []
    for _ in range(n):
        w = rnd.uniform(0.25, 0.6); q = [(w * math.cos(a) * rnd.uniform(0.6, 1), w * math.sin(a) * rnd.uniform(0.4, 0.9), 0) for a in np.arange(0, 6.2, 0.9)]; f = kit._mesh("flaw", q, [tuple(range(len(q)))], mats[2]); f.data.attributes.new("rise", "FLOAT", "POINT").data.foreach_set("value", [0.4] * len(q))
        f.data.transform(Matrix.Translation((rnd.uniform(-0.6, 0.6) * sx, rnd.uniform(0.0, 0.5) * sy, h * rnd.uniform(0.2, 0.7))) @ Euler((rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3))).to_matrix().to_4x4()); o.append(f)
    return o


def ring(rnd, mats, sx, sy, n, h, front=0.5, at=(0, 0)):
    """Spears around something, low where the viewer looks in."""
    o = []
    for i in range(n):
        a = 6.283 * (i + rnd.uniform(-0.3, 0.3)) / n; k = 1.0 if math.sin(a) > -0.25 and math.cos(a) < 0.5 else front; s = h * k * rnd.uniform(0.6, 1.15); t = rnd.uniform(0.15, 0.6)
        o += shard_to((at[0] + sx * math.cos(a), at[1] + sy * math.sin(a), 0), (math.cos(a) * t, math.sin(a) * t, 1), s, s * rnd.uniform(0.11, 0.17), rnd, rnd.choice(mats), 2 if s > 0.4 else 0)
    return o


# ---------------------------------------------------------------- on the ground

def ground(only=()):
    bank = Bank("art/props/glasswood_ground", only, sharpen=0.25); g, dim, b = lattice(), lattice(0.28, "_dim"), bark(); clear, plum = ice(), ice("ice_chair", 0.72); R = random.Random; T = {}; lit_b, lit_vb, coat, ct, cv = bark("bark_lit", light=SEAM[0], power=0.16), bark("bark_violet", light=SEAM[1], power=0.16), clear_ice(), crown(), crown(True)
    teal, violet = [g["teal"], g["teal"], g["deep"]], [g["smoke"], g["smoke"], g["ash"]]
    def thing(turn=0.0, samples=48, spill=0.9):
        def keep(f): T[f.__name__] = (f, turn, samples, spill); return f
        return keep
    def grown(seed, mats, n, h, r, spread, plates=12, **k): rnd = R(seed); return cluster(rnd, mats, n, h, r, spread, **k) + crust(rnd, mats, spread * 1.5, plates, chips=24) + [rime([((d * math.cos(a), d * math.sin(a), 0), (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), 1), 1.3) for _ in range(90) for a in [rnd.uniform(0, 6.283)] for d in [spread * rnd.uniform(0.4, 1.7)]], mats[0][3], rnd)]
    @thing()
    def glass_cluster_1(): return grown(4, teal, 9, 1.5, 0.17, 0.45)
    @thing()
    def glass_cluster_2(): return grown(15, [g["teal"], g["deep"], g["ash"]], 12, 1.9, 0.16, 0.5, lean=22)
    @thing()
    def glass_cluster_3(): return grown(83, [g["deep"], g["teal"], g["ash"]], 13, 2.9, 0.27, 0.8, 24, small=14, squash=(0.8, 1.35), lean=26, lit=g["lit"])
    @thing()
    def glass_cluster_4(): return grown(24, [g["teal"], g["teal"], g["deep"], g["ash"]], 17, 3.2, 0.32, 0.95, 20, small=18, lit=g["lit"])
    @thing()
    def glass_cluster_5(): return grown(35, teal, 7, 0.55, 0.075, 0.28, 7)
    @thing()
    def glass_cluster_6(): return grown(46, violet, 6, 0.6, 0.08, 0.26, 7)
    @thing()
    def glass_cluster_7(): return grown(57, violet, 15, 3.3, 0.38, 1.15, 26, small=22, squash=(1.7, 0.6), lean=52, lit=g["lit"])
    @thing()
    def glass_cluster_8(): return grown(68, [g["deep"], g["teal"]], 14, 1.0, 0.11, 0.5, lean=58)

    def roots(seed, mats, L, r, skin, fine):
        """One long root, half in the ground: thick where it comes out, thin where it goes back."""
        rnd = R(seed); made = []
        def run(p, a, far, r, forks, steps):
            q, rr = [], []; hump = rnd.uniform(0.5, 0.8); x, y = p.x, p.y
            for k in range(steps + 1): t = k / steps; w = r * (1 - 0.86 * t); q.append(Vector((x, y, p.z * (1 - t) ** 2 - w * 0.05 + 0.45 * w * math.sin(k * hump + seed) - 0.10 * t ** 6))); rr.append(w); a += rnd.gauss(0, 0.13); x += far / steps * math.cos(a); y += far / steps * math.sin(a)
            made.append((q, rr, 1.0))
            for j in range(forks): k = int(steps * (0.18 + 0.62 * (j + rnd.random()) / forks)); run(q[k], a + (1 if j % 2 else -1) * rnd.uniform(0.35, 0.8), far * rnd.uniform(0.16, 0.36), rr[k] * 0.6, 1 if forks > 3 and j < 2 else 0, 10)
        run(Vector((-L / 2, 0, -0.10)), rnd.uniform(-0.1, 0.1), L, r, 5, 26)
        made[0][0][0].z -= r * 1.4
        for q, rr, _ in made[1:]: q[0].z -= rr[0] * 0.8
        o = [x for q, rr, _ in made for x in (limb(q, rr, skin, rnd, 12, 0.22), glazed(q, rr, coat, rnd, 0.007, 0.35, 8))]
        settle(o); return o + [hoar(rnd, made[:1], fine, 0.10, (0.015, 0.05))] + crust(rnd, mats, L * 0.32, 4, chips=9, squash=(1.2, 0.3))
    @thing()
    def glass_root_1(): return roots(71, teal, 3.9, 0.19, lit_b, ct)
    @thing(-90)
    def glass_root_2(): return roots(74, violet, 4.6, 0.22, lit_vb, cv)
    @thing()
    def glass_root_3(): return roots(75, [dim["teal"], dim["deep"]], 2.9, 0.14, b, ct)

    def trunk(seed, mats, L, skin, fine):
        rnd = R(seed); n = 16; q = [Vector((-L / 2 + L * i / (n - 1), 0.22 * math.sin(i * 0.35 + seed), 0.30 + 0.05 * math.sin(i))) for i in range(n)]; rr = [0.36 * (1 - 0.45 * i / n) for i in range(n)]; o = [limb(q, rr, skin, rnd, 18)]
        for i in range(11):
            a = i * 0.571 + rnd.uniform(-0.15, 0.15); far = []; grow(rnd, q[0] + Vector((0.10, math.cos(a) * 0.20, math.sin(a) * 0.20)), (-0.75 + rnd.uniform(-0.2, 0.3), math.cos(a), math.sin(a) + 0.1), rnd.uniform(0.55, 1.05), rnd.uniform(0.08, 0.13), 1, far, 0.34, -0.02, (1, 3), 0.11); o += [limb(p, w, skin, rnd, 9) for p, w, _ in far]
        for i in (5, 8, 11, 13): d = Vector((0.7, rnd.uniform(-0.9, 0.6), rnd.uniform(0.4, 1))).normalized(); k = rnd.uniform(0.5, 0.95); far = []; grow(rnd, q[i] + d * rr[i] * 0.6, d, k, rr[i] * 0.36, 0, far, 0.16, 0.04); p, w, _ = far[0]; m = max(3, int(len(p) * 0.7)); o.append(limb(p[:m], [max(x, rr[i] * 0.15) for x in w[:m]], skin, rnd, 9))
        back = [([Vector((p.x, p.y + rr[k] * c, p.z + rr[k] * math.sqrt(1 - c * c) * 0.95)) for k, p in enumerate(q)], [0.02] * n, 1.0) for c in (-0.75, -0.5, -0.2, 0.15, 0.5)]
        o += drips(rnd, [([Vector((p.x, p.y - rr[k] * 0.97, p.z - rr[k] * 0.1)) for k, p in enumerate(q)], [0.015] * n, 0.5)], fine, 0.5, 0.05) + [hoar(rnd, back, fine, 0.022, (0.02, 0.09))]
        for i in (2, 5, 7, 10, 13): a = rnd.uniform(0.9, 2.3); o += spines(rnd, q[i] + Vector((0, math.cos(a), math.sin(a))) * rr[i] * 0.85, WIND * rnd.uniform(0.4, 1.4) + Vector((0, math.cos(a) * 0.5, 1)), rnd.choice((0.5, 0.8, 1.2)), mats, 0.09, 5)
        return o + ring(rnd, mats, L * 0.30, 0.5, 9, 0.7, 0.8, (-0.6, 0)) + crust(rnd, mats, L * 0.4, 9, chips=26, squash=(1, 0.35))
    @thing()
    def fallen_trunk_1(): return trunk(81, teal, 5.6, lit_b, ct)
    @thing(-90)
    def fallen_trunk_2(): return trunk(82, violet, 4.8, lit_vb, cv)

    @thing()
    def spore_vent():
        rnd = R(91); o = [boulder(rnd, (0.62 * math.cos(a), 0.62 * math.sin(a), -0.08), rnd.uniform(0.28, 0.5)) for a in np.arange(0.3, 6.2, 0.95)]
        for i in range(15): a, h = 6.283 * i / 15, rnd.uniform(0.35, 0.85); o += shard_to((0.36 * math.cos(a), 0.36 * math.sin(a), 0), (math.cos(a) * 0.75, math.sin(a) * 0.75, 1), h, h * 0.13, rnd, rnd.choice(teal), 1)
        pit = kit.lathe([(0.02, 0.05), (0.22, 0.06), (0.34, 0.16), (0.40, 0.30), (0.44, 0.10)], seg=24); rise(pit, -0.1, 0.45); pit.data.materials.append(g["lit"][1]); return o + [pit] + crust(rnd, teal, 1.0, 14, chips=30)

    lawn, night, rare = blade_mat("grass_milk", (0.60, 0.78, 0.72), (0.34, 0.46, 0.42), 0.05), blade_mat("grass_bottle", (0.45, 0.62, 0.57), (0.18, 0.30, 0.27), 0.04), blade_mat("grass_dead", (0.50, 0.36, 0.18), (0.24, 0.16, 0.08), 0.02)
    def tuft(seed, n, w, size, parts, lean=0.55):
        rnd = R(seed); o = [snow(w * 3.0, w * 2.6, h=0.05 + 0.05 * w, seed=seed, edge=0.75, round_=True, n=22, skin=soil()), litter(rnd, w * 1.45, int(40 + 130 * w), 0.05 + 0.05 * w)]
        for m, k, fine in parts: made, tips = blades(rnd, m, int(n * k), w, size, lean); o += [made, rime([(at - way * 0.015, way, 0.45 + 0.5 * tip) for at, way, tip in tips if tip > 0.34], fine, rnd, (0.03, 0.06), "ears")]
        return o
    tl, dp, vi = g["teal"][3], g["deep"][3], g["smoke"][3]
    @thing(samples=64)
    def glass_grass_1(): return tuft(1, 46, 0.17, (0.16, 0.36), [(lawn, 0.7, tl), (night, 0.3, dp)])
    @thing(samples=64)
    def glass_grass_2(): return tuft(2, 105, 0.36, (0.18, 0.50), [(lawn, 0.55, tl), (night, 0.45, dp)], 0.65)
    @thing(samples=64)
    def glass_grass_3(): return tuft(3, 42, 0.15, (0.14, 0.32), [(night, 0.8, dp), (rare, 0.2, vi)], 0.6)
    @thing(samples=64)
    def glass_grass_4(): return tuft(4, 130, 0.34, (0.32, 0.82), [(lawn, 0.6, tl), (night, 0.32, dp), (rare, 0.08, vi)], 0.42)
    @thing(samples=64)
    def glass_grass_5(): return tuft(5, 34, 0.24, (0.12, 0.28), [(night, 0.65, dp), (lawn, 0.35, tl)], 0.8)

    def bed(name="bed_old", turn=0, bare=(), rust=0.35, **k):
        o = own(name, (0, 0, 0), turn, **k); kit.weather(o, rust=rust, grime=0.4, fade=0.6)
        if bare:
            bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.matrix_world = Matrix(); bm = bmesh.new(); bm.from_mesh(o.data); cloth = [i for i, m in enumerate(o.data.materials) if m.name.startswith(bare)]; bmesh.ops.delete(bm, geom=[p for p in bm.faces if p.material_index in cloth], context="FACES"); bm.to_mesh(o.data); bm.free()
        return o
    @thing()
    def clinic_bed_1(): rnd = R(301); return [bed(length=2.05)] + [own("iv_pole", (-0.75, 0.62, 0), 20, height=1.95)] + crust(rnd, [dim["teal"], dim["deep"]], 0.8, 6, (0.5, -0.4), 14, (1, 0.6))
    @thing(-90)
    def clinic_bed_2():
        rnd = R(302); return [bed("bed_blanket", length=2.0)] + ring(rnd, teal, 0.7, 0.35, 8, 0.9, 0.7, (0.35, -0.05)) + [rime([p for _ in range(13) for p in patch(rnd, (rnd.uniform(-0.2, 0.95), rnd.uniform(-0.38, 0.38), 0.50), (1, 0, 0), (0, 0, 1), rnd.uniform(0.06, 0.14), rnd.randint(8, 26), rnd.uniform(0.8, 1.7))], g["teal"][3], rnd)] + crust(rnd, teal, 0.9, 8, (0.3, -0.4), 20, (1, 0.6))
    @thing()
    def clinic_bed_3():
        rnd = R(303); o = [own("gurney", (0, 0, 0), 0, length=2.0)]; kit.weather(o[0], rust=0.35, grime=0.5, frost=0.2, fade=0.6); up = cluster(rnd, violet, 9, 1.0, 0.11, 0.32, (-0.35, 0, 0), 40, 12, squash=(1.3, 0.6)); return o + put(up, (0, 0, 0.72)) + ring(rnd, violet, 0.8, 0.45, 9, 0.7, 0.6) + crust(rnd, violet, 0.9, 10, chips=24, squash=(1, 0.6))

    @thing()
    def clinic_bed_4():
        rnd = R(304); fell = bed(length=2.05, bare=("blanket",), rust=0.5); o = rest(put([fell], (0, 0, 0), 14, 1, (-97, 0)))
        return o + edge_of(rnd, teal, [Vector((x, 0.22, 0)) for x in np.linspace(-0.9, 0.9, 6)], 1.1, 0.13) + ring(rnd, teal, 0.95, 0.5, 9, 0.6, 0.4) + crust(rnd, teal, 0.9, 8, (0, -0.3), 18, (1.2, 0.6))
    @thing()
    def clinic_bed_5():
        rnd = R(305); o = [bed(length=2.05)]; up = cluster(rnd, [g["teal"], g["ash"], g["deep"]], 13, 1.9, 0.19, 0.5, (0.25, 0, 0), 34, 12, squash=(1.5, 0.7)); return o + up + [mass(rnd, g["ash"][0], 0.62, 0.52, 0.95, (0.55, 0, 0), 26)] + ring(rnd, teal, 1.05, 0.55, 13, 0.8, 0.6) + crust(rnd, teal, 1.0, 12, chips=24, squash=(1.2, 0.7))

    @thing()
    def clinic_bed_6():
        rnd = R(306); o = bed(length=2.05, bare=("blanket", "mattress"), rust=0.5); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > 0.85 and v.co.y < -0.45 and v.co.z < 0.52], context="VERTS"); bm.to_mesh(o.data); bm.free()
        return rest(put([o], (0, 0, 0), 5, 1, (14, 10))) + [limb([Vector((1.05, -0.95, 0.02)), Vector((1.42, -1.12, 0.03))], [0.022, 0.022], rusty(), rnd, 8, 0.02), litter(rnd, 0.9, 40, 0.0)] + crust(rnd, teal, 0.8, 4, (-0.2, -0.3), 9, (1.2, 0.6))

    @thing(samples=96)
    def sleeper_glass_1():
        rnd = R(311); who = lying(pale(someone("Female_Adult_02", arms_crossed)), 0.0, -0.05, 0.22, 4); block = mass(rnd, clear, 1.28, 0.62, 0.78)
        return [who, block, couch(1.12, 0.50, inner()[1]), glow((0.2, 0.42, 0.45), (0.62, 0.46, 1.0), 2.5)] + bones(rnd, inner(), 1.0, 0.5, 0.7, 4) + ring(rnd, [g["teal"], g["deep"], g["ash"]], 1.32, 0.66, 19, 1.25, 0.28) + crust(rnd, teal, 1.25, 20, chips=34, squash=(1.1, 0.75))
    @thing(samples=96)
    def sleeper_glass_2():
        rnd = R(312); import body
        b0 = body.Body("Male_Adult_05"); asleep(b0); p = body.Pose.of(b0, "ual:Sitting_Idle_Loop", 0.2); p.bend(0, 4, 4).look(-10, 4, 10); p.show(0); bpy.context.view_layer.update(); who = kit.join(list(b0.meshes)); bpy.data.objects.remove(b0.arm)
        for m in who.data.materials: kit.weather(m, frost=0.22, fade=0.55)
        pale(who, lift=0.48); chair = kit.ph_model("wheelchair_01"); kit.place(chair, (0, 0.02, 0), (0, 0, 0)); kit.weather(chair, rust=0.4, grime=0.5, frost=0.2, fade=0.6); print("CHAIR", [round(float(x), 2) for x in chair.dimensions], flush=True); pale(chair, lift=0.40); o = turned([who, chair], Matrix.Rotation(math.radians(28), 4, "Z"))
        return o + [mass(rnd, plum, 0.72, 0.70, 1.66, n=30), couch(0.56, 0.54, inner()[1]), glow((-0.3, 0.42, 0.5), (0.62, 0.46, 1.0), 2.5)] + ring(rnd, [g["smoke"], g["smoke"], g["ash"]], 0.78, 0.76, 15, 1.7, 0.24) + crust(rnd, violet, 0.95, 16, chips=30)

    @thing()
    def pod_1():
        return pod(R(321), True)
    @thing()
    def pod_2():
        rnd = R(322); return pod(rnd, False) + put(cluster(rnd, [g["teal"], g["deep"], g["ash"]], 11, 1.35, 0.13, 0.42, (0, 0, 0), 42, 12, squash=(1.7, 0.55)), (-0.35, 0, 0.42)) + ring(rnd, teal, 1.35, 0.7, 13, 0.75, 0.6) + crust(rnd, teal, 1.2, 14, chips=30, squash=(1.1, 0.7))

    def pod(rnd, shut):
        shell = kit.paint("pod_shell", kit.rgb("#9aa09c"), vary=0.1); kit.weather(shell, grime=0.45, rust=0.15, frost=0.3 if shut else 0.1, glass=0.0 if shut else 0.3); dark = mat("dark")
        def oval(L, W): return [(x, y) for a in np.linspace(0, 6.283, 40, False) for x, y in [(L / 2 * math.copysign(abs(math.cos(a)) ** 0.45, math.cos(a)), W / 2 * math.copysign(abs(math.sin(a)) ** 0.45, math.sin(a)))]]
        o = [kit.prism(oval(2.7, 0.98), 0.16, (0, 0, 0.0), bevel=0.02, mat=dark), kit.prism(oval(2.8, 1.04), 0.34, (0, 0, 0.14), bevel=0.05, mat=shell)]
        rim = oval(2.66, 0.92); inner = oval(2.36, 0.68); n = len(rim); v = [(x, y, 0.48) for x, y in rim] + [(x, y, 0.62) for x, y in rim] + [(x, y, 0.62) for x, y in inner] + [(x, y, 0.36) for x, y in inner]
        o.append(kit._mesh("rim", v, [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(3) for i in range(n)] + [tuple(3 * n + i for i in range(n))], shell, smooth=40)); pad = kit.paint("pad", kit.rgb("#5c6d70"), vary=0.1); o += [kit.box((2.2, 0.58, 0.05), (0, 0, 0.36), bevel=0.02, mat=pad), kit.box((0.34, 0.42, 0.09), (-0.88, 0, 0.40), bevel=0.04, mat=pad)]
        o += [kit.box((0.36, 0.03, 0.16), (0.55, -0.53, 0.24), mat=mat("dark")), kit.box((0.26, 0.02, 0.05), (0.52, -0.55, 0.30), mat=sick()), kit.box((0.03, 0.02, 0.05), (0.69, -0.55, 0.30), mat=mat("amber" if shut else "redlight"))] + [kit.box((0.02, 0.03, 0.16), (-1.0 + 0.07 * i, -0.525, 0.22), mat=dark) for i in range(8)] + [pipe([(-0.25 + 0.17 * u, -0.527, 0.30 - 0.075 * (1 - u * u)) for u in np.linspace(-1, 1, 13)], 0.011, dark, False)] + [pipe([(-0.25 + 0.17 * u, -0.527, 0.30 - 0.075 * (1 - u * u)), (-0.25 + 0.21 * u, -0.527, 0.255 - 0.085 * (1 - u * u))], 0.008, dark, False) for u in (-0.75, -0.38, 0, 0.38, 0.75)]
        o += [pipe([(1.36, 0.1, 0.3), (1.55, 0.15, 0.2), (1.62, 0.4, 0.05), (1.2, 0.75, 0.03)], 0.035, mat("rubber")), pipe([(1.36, -0.15, 0.25), (1.52, -0.2, 0.12), (1.6, -0.55, 0.03)], 0.028, mat("rubber"))]
        def dome(u, v): s = math.sin(math.pi * (u - 0.5)); k = max(0.0, 1 - abs(s) ** 4.44); return (1.29 * s, 0.45 * k ** 0.225 * math.cos(math.pi * (1 - v)), 0.40 * k ** 0.5 * math.sin(math.pi * v))
        if shut:
            lid = kit.grid(lambda u, v: tuple(Vector(dome(u, v)) + Vector((0, 0, 0.60))), 44, 18, 0.0, frosted()); rise(lid, 0.6, 1.0); bars = [pipe([(x, 0.45 * math.cos(math.pi * (1 - v)), 0.605 + 0.40 * math.sin(math.pi * v)) for v in np.linspace(0, 1, 13)], 0.022, shell) for x in (-0.35, 0.62)]
            o += [lid, *bars, lying(pale(someone("Female_Adult_13", arms_crossed)), 0.02, 0, 0.40), glow((-0.1, -0.16, 0.94), (0.68, 0.55, 1.0), 2.5)]
        else:
            lid = kit.grid(dome, 44, 18, 0.0, frosted("frosted_open")); rise(lid, 0, 0.4); o += put([lid, *[pipe([(x, 0.45 * math.cos(math.pi * (1 - v)), 0.40 * math.sin(math.pi * v)) for v in np.linspace(0, 1, 13)], 0.022, shell) for x in (-0.35, 0.62)]], (0.0, 0.62, 0.62), 0, 1, (-68, 0))
        return o
    for name, (f, turn, samples, spill) in T.items(): bank.draw(name, lambda s: jewel(s, name, f(), samples, turn=turn, spill=spill))
    bank.sheet.save()


def frosted(name="frosted"):
    m = glass(name, (0.70, 0.92, 0.95), 1.02, 0.03, 0.0, 0.0); m.pop("fog", None); t, p = kit.Tree(m), kit.principled(m); n = t.noise(t.node("TexCoord", 3), 3.0, 6.0, 0.7); z = t.node("Attribute", 2, {"attribute_name": "rise"})
    rim = t.ramp(t.math("ADD", n, t.math("SUBTRACT", 0.32, t.mul(z, 0.42))), 0.50, 0.82); t.put(p.inputs["Transmission Weight"], t.math("SUBTRACT", 0.97, t.mul(rim, 0.85))); t.put(p.inputs["Base Color"], (0.75, 0.84, 0.86, 1)); return m


def sick():
    """The clinic still has a little current."""
    if "sick" not in MATS: MATS["sick"] = lit("sick", ("#ffd59a", "#7a5122"), 0.75, 12)
    return MATS["sick"]


def rest(objs):
    """Lets things lie on the ground."""
    bpy.context.view_layer.update(); low = min((o.matrix_world @ v.co).z for o in objs for v in list(o.data.vertices)[::3])
    return put(objs, (0, 0, -low - 0.015))


MODELS = {"ambulance": "000-101/fcc1aed5629849e6bc6d01bd1ca3c7e6", "gurney": "000-081/bd69f5a963714cb2b2c08ee098a03aab", "bed_old": "000-137/3b2ccb0cc5fc4dda8c929300ccd3d49c",
          "bed_blanket": "000-139/f8c13a19e84343e7b644c19f7b9488d3", "iv_pole": "000-016/76521e2f71704b1986cf5ac54368b14f", "sedan": "000-047/6f77e57d10134cbba2c8ba06eefd1ed1"}


def own(name, at=(0, 0, 0), turn=0, height=None, length=None):
    """A model of the clinic or the road, standing with its length along Blender X. The credits name its author."""
    o = kit.load(kit.objaverse(MODELS[name], kit.SOURCES / "relay" / f"{name}.glb")); co = np.empty(len(o.data.vertices) * 3, "f"); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3); d = co.max(0) - co.min(0); base = 90 if d[1] > d[0] else 0
    kit.place(o, (0, 0, 0), (0, 0, base), height / float(d[2]) if height else (length / float(max(d[0], d[1])) if length else 1.0)); kit.place(o, at, (0, 0, turn)); return o


# ---------------------------------------------------------------- nineteen lamps

def shade(name, color, **dirt):
    """A dull surface. Glass that has gone dark is one of these too."""
    if name not in MATS: MATS[name] = kit.paint(name, kit.rgb(color), vary=0.25); kit.weather(MATS[name], **(dirt or {"grime": 0.45, "dust": 0.3}))
    return MATS[name]


def lamps():
    """Nineteen lamps that hang from (0, 0, 0), as (objects, length of string). All of them are out."""
    lathe, cyl, box, ball = kit.lathe, kit.cyl, kit.box, kit.ball; dark, tin, rust, brass = mat("dark"), mat("back"), mat("rust"), mat("brass")
    smoke, pale, green, blue, ruby = shade("smoke", "#4b5456", soot=0.45, dust=0.25), shade("pale", "#8d928a", soot=0.25, dust=0.35), shade("bottle", "#2f4a38"), shade("cobalt", "#30435f"), shade("ruby", "#5a211f"); paper, coral = shade("paper", "#a3967a", grime=0.6), shade("coral", "#a04a3e")
    def hung(name, h, turn=0, **dirt): o = kit.ph_model(name); kit.place(o, (0, 0, 0), (0, 0, turn), 1, h); o.data.transform(Matrix.Translation((0, 0, -h))); kit.weather(o, **(dirt or {"soot": 0.35, "grime": 0.4, "dust": 0.3})); return [o]
    def ring(r, z, t=0.006, m=dark): return pipe([(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 6.283, 17)], t, m, False)
    def bulb(r, m, z=0.0): return [lathe([(0, -2.6 * r), (0.7 * r, -2.35 * r), (r, -1.7 * r), (0.8 * r, -1.0 * r), (0.42 * r, -0.4 * r), (0.4 * r, 0)], (0, 0, z), seg=18, mat=m), cyl(0.45 * r, 0.6 * r, (0, 0, z), mat=brass, seg=14)]
    def storm(m, cap, k=1.0): return turned([lathe([(0.0, -0.34), (0.095, -0.34), (0.10, -0.27), (0.05, -0.24), (0.0, -0.24)], seg=20, mat=cap), lathe([(0.045, -0.24), (0.075, -0.19), (0.07, -0.13), (0.045, -0.09)], seg=20, mat=m), lathe([(0.05, -0.09), (0.075, -0.075), (0.045, -0.03), (0.0, -0.02)], seg=20, mat=cap), *(pipe([(s * 0.10, 0, -0.30), (s * 0.115, 0, -0.16), (s * 0.06, 0, -0.05)], 0.007, cap) for s in (-1, 1)), pipe([(-0.06, 0, -0.05), (0, 0, 0.0), (0.06, 0, -0.05)], 0.004, dark)], Matrix.Scale(k, 4))
    def jar(m, lid): return [lathe([(0, -0.2), (0.062, -0.2), (0.066, -0.17), (0.066, -0.06), (0.05, -0.035), (0.05, -0.02)], seg=20, mat=m), cyl(0.054, 0.022, (0, 0, -0.025), mat=lid, seg=20), pipe([(-0.05, 0, -0.02), (0, 0, 0.0), (0.05, 0, -0.02)], 0.004, dark)]
    def lens_box(r, d, body, m): return turned([lathe([(0, 0), (r * 0.55, 0), (r, d * 0.8), (r * 1.04, d), (r * 0.92, d)], seg=24, mat=body), lathe([(r * 0.92, d * 0.98), (r * 0.5, d * 1.12), (0, d * 1.16)], seg=24, mat=m)], Matrix.Translation((0, 0.05, -r * 1.3)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    bicycle = lens_box(0.075, 0.10, shade("chrome", "#777b7c", rust=0.45, grime=0.3), pale) + [box((0.025, 0.05, 0.10), (0, 0.03, -0.09), mat=dark), box((0.05, 0.014, 0.012), (0, -0.02, -0.018), mat=dark)]
    car = lens_box(0.125, 0.11, rust, smoke) + [ring(0.13, 0.0, 0.001)]
    toad = [lathe([(0, -0.20), (0.055, -0.20), (0.05, -0.13), (0.035, -0.10)], seg=20, mat=shade("ivory", "#aba58f")), lathe([(0.035, -0.115), (0.105, -0.11), (0.095, -0.06), (0.05, -0.015), (0, 0)], seg=24, mat=coral)] + [ball(0.017, (0.085 * math.cos(a) * k, 0.085 * math.sin(a) * k, z), (1, 1, 0.6), shade("ivory", "#aba58f")) for a, k, z in ((-1.4, 0.93, -0.062), (-0.6, 0.8, -0.045), (-2.3, 0.85, -0.05), (0.3, 0.9, -0.06), (-1.6, 0.35, -0.012))] + [box((0.012, 0.004, 0.022), (x, -0.055, -0.165), mat=dark) for x in (-0.018, 0.018)]
    moon = turned([kit.prism([(0.11 * math.cos(a), 0.11 * math.sin(a)) for a in np.linspace(0.7, 5.58, 22)] + [(0.045 + 0.085 * math.cos(a), 0.085 * math.sin(a)) for a in np.linspace(5.2, 1.08, 18)], 0.035, bevel=0.008, mat=shade("moon", "#a89a62"))], Matrix.Translation((0, 0.017, -0.12)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    paper_ball = [lathe([(0.03, -0.27), (0.09, -0.245), (0.135, -0.18), (0.14, -0.13), (0.11, -0.06), (0.03, -0.02)], seg=24, mat=paper)] + [ring(r * 1.01, z, 0.003, dark) for r, z in ((0.09, -0.245), (0.125, -0.20), (0.142, -0.14), (0.125, -0.085), (0.08, -0.038))]
    punched = [lathe([(0, -0.17), (0.06, -0.17), (0.062, -0.168), (0.062, 0), (0.056, 0)], seg=22, mat=tin)] + [box((0.012, 0.01, 0.012), (0.062 * math.sin(a), -0.062 * math.cos(a), z), (0, 0, math.degrees(a)), 0, dark) for z in (-0.05, -0.085, -0.12) for a in np.arange(-1.2, 1.3, 0.4)] + [pipe([(-0.06, 0, -0.01), (0, 0, 0.05), (0.06, 0, -0.01)], 0.004, dark)]
    enamel = [lathe([(0.03, 0), (0.04, -0.05), (0.15, -0.12), (0.155, -0.13), (0.145, -0.13), (0.035, -0.055)], seg=28, mat=shade("enamel", "#3f5d50", rust=0.35, grime=0.35)), *bulb(0.032, smoke, -0.06)]
    cage = [*bulb(0.045, smoke, -0.05), cyl(0.045, 0.06, (0, 0, -0.06), mat=dark, seg=16), *(pipe([(0.045 * math.cos(a), 0.045 * math.sin(a), -0.05), (0.07 * math.cos(a), 0.07 * math.sin(a), -0.12), (0.045 * math.cos(a), 0.045 * math.sin(a), -0.19), (0, 0, -0.205)], 0.004, rust) for a in np.arange(0, 6.2, 1.047)), ring(0.07, -0.12, 0.004, rust)]
    garden = [cyl(0.06, 0.016, (0, 0, -0.016), mat=dark, seg=20), lathe([(0.052, -0.02), (0.058, -0.09), (0.04, -0.10)], seg=18, mat=pale), cyl(0.009, 0.16, (0, 0, -0.26), mat=tin, seg=8)]
    miner = lens_box(0.05, 0.05, shade("yellow", "#8a7434", grime=0.5), smoke) + [pipe([(-0.05, 0.03, -0.065), (-0.075, 0.07, -0.02), (0, 0.08, 0.0), (0.075, 0.07, -0.02), (0.05, 0.03, -0.065)], 0.010, mat("canvas"))]
    signal = [box((0.12, 0.10, 0.17), (0, 0, -0.19), bevel=0.01, mat=shade("signal", "#4c4f47", rust=0.4)), *turned([lathe([(0, 0.018), (0.03, 0.012), (0.042, 0)], seg=20, mat=ruby), lathe([(0.042, 0.012), (0.05, 0.012), (0.05, -0.01)], seg=20, mat=dark)], Matrix.Translation((0, -0.052, -0.105)) @ Matrix.Rotation(math.radians(90), 4, "X")), pipe([(-0.05, 0, -0.02), (0, 0, 0.02), (0.05, 0, -0.02)], 0.005, dark)]
    return [(storm(smoke, rust), 0.10), (jar(green, brass), 0.30), (hung("Lantern_01", 0.34, 20), 0.12), (bicycle, 0.34), (bulb(0.05, smoke, -0.02), 0.16), (toad, 0.36), (enamel, 0.10), (punched, 0.34), (paper_ball, 0.10), (jar(blue, tin), 0.42), (storm(ruby, tin, 0.85), 0.13), (cage, 0.34), (hung("wooden_lantern_01", 0.33, 25), 0.10), (miner, 0.42), (moon, 0.14), (car, 0.30), (hung("vintage_oil_lamp", 0.32, 10), 0.10), (garden, 0.32), (signal, 0.14)]


def nineteen():
    """A rope between two dead branches, with every lamp that somebody brought."""
    rnd = random.Random(419); b = bark("dead", (0.30, 0.29, 0.28)); o = []; W, H = 1.42, 2.25
    for s in (-1, 1): o.append(limb([(s * W, 0, -0.05), (s * (W + 0.05), 0.03, 0.7), (s * (W - 0.03), 0, 1.5), (s * (W + 0.06), -0.02, H), (s * (W + 0.16), 0.02, H + 0.28)], [0.085, 0.07, 0.058, 0.05, 0.02], b, rnd, 10)); o.append(limb([(s * (W + 0.02), 0, H - 0.25), (s * (W - 0.16), -0.06, H + 0.02), (s * (W - 0.26), -0.08, H + 0.3)], [0.034, 0.024, 0.010], b, rnd, 8))
    o.append(stones([((s * W + 0.2 * math.cos(a), 0.2 * math.sin(a), 0.05), (rnd.uniform(0.14, 0.24), rnd.uniform(0.12, 0.2), 0.14), (0, 0, a * 57)) for s in (-1, 1) for a in np.arange(0, 6.2, 1.1)], rnd))
    sag = lambda x: H - 0.02 - 0.20 * (1 - (x / W) ** 2); rope = shade("rope", "#7d705a", grime=0.5); o += [pipe([(x, 0, sag(x)) for x in np.linspace(-W, W, 15)], 0.014, rope)] + [ring_ for s in (-1, 1) for ring_ in [pipe([(s * W + 0.066 * math.cos(a), 0.066 * math.sin(a), H - 0.05 + 0.012 * a) for a in np.linspace(0, 15, 40)], 0.013, rope)]]
    got = lamps(); assert len(got) == 19
    for i, (lamp, drop) in enumerate(got):
        x = -W + 0.17 + (2 * W - 0.34) * i / 18; z = sag(x) - drop; y = 0.05 * (-1) ** i; o += put(lamp, (x, y, z), rnd.uniform(-12, 12), 1.0, (rnd.uniform(-5, 5), rnd.uniform(-5, 5))) + [pipe([(x, 0, sag(x) + 0.012), (x, y * 0.7, (sag(x) + z) / 2), (x, y, z)], 0.0045, mat("rubber" if i % 3 else "canvas"), False)]
    note = kit.grid(lambda u, v: ((u - 0.5) * 0.19, 0.012 * math.sin(3 * u + 2 * v), -0.25 * v), 8, 8, 0.002, shade("note", "#b3aa90", grime=0.35)); return o + put(note, (W - 0.02, -0.085, 1.62), 0, 1, (0, 4)) + [kit.box((0.12, 0.004, 0.007), (W - 0.02 + 0.003 * k, -0.098, 1.57 - 0.03 * k), (0, 4, 0), 0, mat("dark")) for k in range(5)]


# ---------------------------------------------------------------- the clinic

def plaster(name="plaster", tint=(0.40, 0.47, 0.45)): m = kit.texture("cracked_concrete_wall", scale=0.42, tint=tint, bump=1.3); m.name = name; kit.weather(m, grime=0.5, moss=0.08, streaks=0.2, soot=0.2); return m


def ruin_wall(rnd, a, b, h, t, skin, low=0.55, windows=(), band=None, step=0.24):
    """A wall from a to b on the ground: plaster on brick, broken off course by course. `windows` are (u0, u1, z0, z1) in metres along it."""
    a, b = Vector((*a, 0)), Vector((*b, 0)); L = (b - a).length; q = rnd.uniform(0, 90); d = (b - a).normalized(); M = Matrix.Translation(a) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X"); o = []
    if "brick" not in MATS: MATS["brick"] = kit.texture("red_brick", scale=0.7, tint=(0.46, 0.42, 0.42), bump=1.5); kit.weather(MATS["brick"], grime=0.5, soot=0.35, dust=0.2)
    top = lambda u: h * (low + (1 - low) * min(1, max(0, 0.5 + 1.5 * kit.noise3(u * 0.55 + q, 2.2)))); cuts = sorted({0.0, L, *(x for w in windows for x in w[:2])}); course = 0.105
    def slab(u0, u1, z0, z1):
        n = max(1, round((u1 - u0) / step)); us = [u0 + (u1 - u0) * i / n for i in range(n + 1)]; core = [min(z1, max(z0 + 0.05, round((top((x + y) / 2) + rnd.uniform(-0.10, 0.10)) / course) * course)) for x, y in zip(us, us[1:])]
        if max(core) - z0 < 0.12: return
        coat = [z if z >= z1 else max(z0 + 0.03, z - rnd.choice((0.02, 0.10, 0.22, 0.42)) * rnd.uniform(0.6, 1.1)) for z in core]
        for tops, thick, m, back in ((core, t - 0.07, MATS["brick"], 0.012), (coat, t, skin, 0.0)):
            shape = [(u0 + back, z0 + back), (u1 - back, z0 + back)] + [p for i in range(n - 1, -1, -1) for p in ((us[i + 1] - (back if i == n - 1 else -back), tops[i] + rnd.uniform(-0.012, 0.012)), (us[i] + back, tops[i] + rnd.uniform(-0.012, 0.012)))]; o.extend(turned([kit.prism(shape, thick, (0, 0, -thick / 2), bevel=0, mat=m)], M))
        o[-1].data.validate()
    for u0, u1 in zip(cuts, cuts[1:]):
        w = next((w for w in windows if w[0] <= u0 + 1e-3 and w[1] >= u1 - 1e-3), None)
        if w: slab(u0, u1, 0, w[2]); slab(u0, u1, w[3], h) if top((u0 + u1) / 2) > w[3] + 0.1 else None
        else: slab(u0, u1, 0, h)
    if band: o += turned([kit.box((L - 0.02, 0.92, t + 0.014), (L / 2, 0.47, -t / 2 - 0.007), bevel=0, mat=band)], M)
    side = Vector((-d.y, d.x, 0)); chips = [(a + d * rnd.uniform(0, L) + side * rnd.uniform(-0.7, 0.7), rnd.uniform(0.10, 0.24)) for _ in range(int(L * 5))]
    return o + [stones([((p.x, p.y, k * 0.2), (k, k * 0.5, k * 0.4), (rnd.uniform(-20, 20), rnd.uniform(-20, 20), rnd.uniform(0, 180))) for p, k in chips], rnd, "brick" if rnd.random() < 0.6 else "mortar")]


def tiles(rnd, w, d, m, size=0.4545, gone=0.05):
    """A tiled floor that has come loose at its rim."""
    v, f = [], []; nx, ny = round(w / size / 2), round(d / size / 2)
    for i in range(-nx, nx):
        for j in range(-ny, ny):
            rim = min(i + nx, nx - 1 - i, j + ny, ny - 1 - j)
            if rnd.random() < (0.55, 0.16, gone)[min(rim, 2)]: continue
            x, y, z, k, b = (i + 0.5) * size, (j + 0.5) * size, rnd.uniform(0.0, 0.012), size * 0.488, len(v); tx, ty = rnd.gauss(0, 0.02), rnd.gauss(0, 0.02)
            v += [(x + a * k, y + c * k, z + h + a * tx * k + c * ty * k) for h in (0.0, 0.03) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f += [(b + 4, b + 5, b + 6, b + 7)] + [(b + q, b + (q + 1) % 4, b + 4 + (q + 1) % 4, b + 4 + q) for q in range(4)]
    return kit._mesh("tiles", v, f, m)


def bloom(rnd, c, normal, reach, n, mat, size=(0.02, 0.085)):
    """Frost of glass that spreads over a face from one place and thins out."""
    no = Vector(normal).normalized(); u = no.orthogonal().normalized(); w = no.cross(u); q = rnd.uniform(0, 90); got = []
    for _ in range(n * 2):
        a = rnd.uniform(0, 6.283); d = reach * abs(rnd.gauss(0, 0.42)) * (0.55 + 0.9 * abs(kit.noise3(math.cos(a) * 1.6 + q, math.sin(a) * 1.6, q))); side = u * math.cos(a) + w * math.sin(a); p = Vector(c) + side * d
        got.append((p, side * rnd.uniform(-0.3, 1.0) + w * rnd.uniform(-0.6, 0.6) + no * rnd.uniform(0.4, 1.1), max(0.4, 1.5 - 1.2 * d / reach)))
    return rime(got, mat, rnd, size, "bloom", (0.05, 0.10))


def touch(o, start, way):
    """Where a ray meets an object, as (place, normal)."""
    from mathutils.bvhtree import BVHTree
    if "tree" not in touch.__dict__ or touch.of != o.name: bpy.context.view_layer.update(); m = o.matrix_world; touch.tree = BVHTree.FromPolygons([m @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]); touch.of = o.name
    at, no, _, _ = touch.tree.ray_cast(Vector(start), Vector(way).normalized()); return (at, no if no.dot(Vector(way)) < 0 else -no) if at else None


def cling(rnd, o, n, mat, spot, way, reach, size=(0.02, 0.085)):
    """Frost of glass on a body of any shape, around `spot`, as seen along `way`."""
    way = Vector(way).normalized(); u = way.orthogonal().normalized(); w = way.cross(u); q = rnd.uniform(0, 90); got = []
    for _ in range(n * 2):
        a = rnd.uniform(0, 6.283); d = reach * abs(rnd.gauss(0, 0.45)) * (0.55 + 0.9 * abs(kit.noise3(math.cos(a) * 1.6 + q, math.sin(a) * 1.6, q))); side = u * math.cos(a) + w * math.sin(a); hit = touch(o, Vector(spot) + side * d - way * 4, way)
        if hit: got.append((hit[0], hit[1] * rnd.uniform(0.4, 1.1) + side * rnd.uniform(-0.3, 1.0), max(0.4, 1.5 - 1.1 * d / reach)))
    return rime(got, mat, rnd, size, "cling", (0.05, 0.10))


def tube(at, way, length=1.2, on=True): return put([kit.box((length, 0.14, 0.05), (0, 0, 0.04), mat=mat("back")), kit.box((length - 0.06, 0.045, 0.04), (0, 0, 0), mat=sick() if on else mat("white"))], at, way)


def curtain(a, b, z, drop, rnd, m): a, b = Vector((*a, z)), Vector((*b, z)); L = (b - a).length; return [pipe([a, b], 0.014, mat("steel"), False), kit.grid(lambda u, v: tuple(a.lerp(b, u) + Vector((0.05 * math.sin(u * L * 16) * (0.6 + v), 0.05 * math.sin(u * L * 16 + 1.2) * (0.6 + v), -drop * v * (1 - 0.35 * max(0, kit.noise3(u * 4, 3.3)))))), 60, 12, 0.004, m)]


def clinic(only=()):
    bank = Bank("art/props/glasswood_clinic", only, sharpen=0.3); g, dim, b, coat = lattice(), lattice(0.28, "_dim"), bark(light=SEAM[0]), clear_ice(); teal, mixed = [g["teal"], g["teal"], g["deep"], g["ash"]], [g["teal"], g["ash"], g["smoke"]]; high = [dim["teal"], dim["deep"], dim["ash"]]; block = ice("block"); MATS["held"] = ice("held", 1.02)
    skin, tile = plaster(), kit.texture("worn_tile_floor", scale=0.55, tint=(0.95, 1.0, 1.0)); kit.weather(tile, grime=0.35, dust=0.15); band = kit.texture("cracked_concrete_wall", scale=0.42, tint=(0.10, 0.27, 0.26)); band.name = "band"; kit.weather(band, grime=0.45, streaks=0.2); cloth = kit.paint("curtain", kit.rgb("#66807c"), vary=0.12); kit.weather(cloth, grime=0.6, moss=0.1, dust=0.3)
    trim = kit.paint("trim", kit.rgb("#46605a"), vary=0.2); kit.weather(trim, grime=0.5, rust=0.3)
    def old(name, at, turn):
        o = kit.place(kit.ph_model(name), at, (0, 0, turn))
        for m in o.data.materials if "plastic" in name else ():
            if not m.get("dull"): p, t = kit.principled(m), kit.Tree(m, "DULL_"); t.put(p.inputs["Base Color"], t.node("HueSaturation", Value=0.42, Color=t.source(p.inputs["Base Color"]))); m["dull"] = 1
        kit.weather(o, grime=0.85, dust=0.15, soot=0.6, rust=0.2, fade=0.4); return o
    def clinic_ruin_1():
        rnd = random.Random(401); o = [tiles(rnd, 9.1, 7.1, tile)]
        o += ruin_wall(rnd, (-4.5, 3.25), (4.5, 3.25), 2.9, 0.28, skin, 0.62, ((4.6, 5.9, 0.95, 2.1), (6.8, 8.1, 0.95, 2.1)), band) + ruin_wall(rnd, (-4.25, -3.5), (-4.25, 3.5), 2.8, 0.28, skin, 0.60, ((1.2, 2.5, 0.95, 2.1),), band)
        o += ruin_wall(rnd, (-4.4, -3.25), (-1.5, -3.25), 1.0, 0.28, skin, 0.30) + ruin_wall(rnd, (0.5, -3.25), (4.4, -3.25), 0.9, 0.28, skin, 0.25) + ruin_wall(rnd, (4.25, 0.5), (4.25, 3.4), 1.9, 0.28, skin, 0.3) + ruin_wall(rnd, (4.25, -3.4), (4.25, -1.5), 0.8, 0.28, skin, 0.30)
        o += curtain((0.3, 2.9), (0.3, 0.9), 2.1, 1.75, rnd, cloth) + curtain((2.6, 2.9), (2.6, 1.3), 2.1, 1.75, rnd, cloth) + tube((1.4, 1.6, 2.55), 8) + [pipe([(1.0, 1.55, 2.6), (1.0, 2.0, 2.95), (1.0, 3.1, 2.75)], 0.008, mat("rubber")), pipe([(1.8, 1.66, 2.6), (1.8, 2.2, 2.9), (1.8, 3.1, 2.7)], 0.008, mat("rubber"))]
        cot = own("bed_old", (1.4, 1.9, 0), 90, length=2.0); cot2 = own("gurney", (3.3, 1.9, 0), 80, length=1.9); kit.weather(cot, rust=0.3, grime=0.5, fade=0.6); kit.weather(cot2, rust=0.3, grime=0.5, fade=0.6)
        o += [cot, cot2, own("iv_pole", (0.6, 2.6, 0), 0, height=1.9)] + [old(*x) for x in (("wheelchair_01", (2.6, -1.7, 0.03), 130), ("drawer_cabinet", (3.7, 0.95, 0), -90), ("plastic_monobloc_chair_01", (-3.7, -1.9, 0.03), 90), ("plastic_monobloc_chair_01", (-3.6, -2.65, 0.03), 60), ("medical_box", (0.9, 0.1, 0.03), 30))]
        o += put([lying(pale(someone("Male_Adult_06", arms_crossed), lift=0.55), 0, 0, 0.60, 0), mass(rnd, block, 1.05, 0.44, 0.52, (0, 0, 0.55), 30), *put([couch(0.9, 0.36, inner()[1])], (0, 0, 0.56))], (1.4, 1.9, 0), -90) + ring(rnd, teal, 0.62, 1.15, 13, 0.95, 0.35, (1.4, 1.9))
        o += shifted(tree(rnd, b, teal, high, coat, 6.4, 0.32, (0.10, -0.05), first=7, fork=0.52, droop=0.02, size=0.9, foot=2, run=4, who=[("Female_Adult_09", p_afloat, 20)], fine=crown()), -2.3, 1.5) + cluster(rnd, teal, 13, 2.3, 0.21, 0.6, (-3.35, 0.35, 0), 28, 14) + cluster(rnd, mixed, 7, 1.0, 0.11, 0.4, (3.9, -2.6, 0), 34, 8)
        return o + crust(rnd, teal, 1.9, 24, (-1.9, 0.5), 40)
    def clinic_ruin_2():
        rnd = random.Random(402); o = []; form = kit.texture("concrete_wall_006", scale=0.5, tint=(0.44, 0.48, 0.49)); kit.weather(form, grime=0.6, streaks=0.35, moss=0.25, soot=0.3, dust=0.15); pane = frosted("pane")
        for k in (-1, 1):
            o += ruin_wall(rnd, (2.5 * k - 1.5, 0.75), (2.5 * k + 1.5, 0.75), 3.1, 0.4, skin, 1.0) + ruin_wall(rnd, (4.0 * k, -0.9), (4.0 * k, 0.9), 3.1, 0.3, skin, 1.0) + [kit.box((0.4, 1.9, 3.1), (1.2 * k, 0, 0), bevel=0.03, mat=form), kit.box((2.5, 0.3, 0.6), (2.6 * k, -0.8, 0), bevel=0.02, mat=form)]
            o += [kit.box((0.06, 0.08, 2.3), (x * k, -0.8, 0.6), mat=mat("back")) for x in (1.45, 2.6, 3.75)] + [kit.box((2.4, 0.08, 0.06), (2.6 * k, -0.8, 2.85), mat=mat("back"))]
        glasspane = kit._mesh("pane", [(-1.5, -0.8, 0.62), (-3.72, -0.8, 0.62), (-3.72, -0.8, 1.9), (-3.0, -0.8, 1.35), (-2.5, -0.8, 2.3), (-1.9, -0.8, 1.7), (-1.5, -0.8, 2.8)], [tuple(range(7))], pane); rise(glasspane, 0.6, 2.8); o.append(glasspane)
        stone = kit.box((2.24, 1.06, 2.62), (2.57, -0.20, 0.12), bevel=0.05, mat=block); o += [stone, put([couch(1.0, 0.45, inner()[1])], (2.6, -0.25, 0.62))[0], kit.box((2.2, 0.03, 2.3), (2.6, 0.42, 0.5), bevel=0, mat=inner()[2])]
        for n, pose, x, y, turn, lift in (("Female_Adult_02", p_palms, 1.80, -0.28, 14, 0.70), ("Female_Adult_14", p_palm, 2.74, -0.30, 8, 0.64), ("Male_Adult_03", p_folded, 2.66, 0.14, 14, 0.36)): got = put([pale(someone(n, pose), lift=lift)], (x, y, 0.12), turn); inside(got[0], stone, n, True); o += got
        o += [kit.box((8.3, 2.3, 0.28), (0, -0.1, 3.1), bevel=0.03, mat=form), kit.box((5.0, 0.16, 0.62), (0, -1.33, 3.2), bevel=0.02, mat=trim), kit.box((4.9, 0.02, 0.5), (0, -1.42, 3.26), bevel=0, mat=mat("dark"))] + letters("DEFERRAL", (0.1, -1.45, 3.34), 0.46, sick(), 0, 0.012) + tube((0, -0.4, 3.0), 0, 1.6) + [kit.box((0.75, 0.05, 2.3), (-0.85, 0.3, 0.02), (0, 0, 4), 0.01, mat("back")), kit.box((0.75, 0.05, 2.25), (0.98, 0.35, 0.02), (0, 9, 0), 0.01, mat("back")), kit.box((2.2, 1.9, 0.04), (0, -0.2, 0), bevel=0.01, mat=tile)]
        ac = kit.ph_model("exterior_aircon_unit"); kit.place(ac, (2.4, 0.15, 3.12), (0, 0, 12), 1, 0.7); kit.weather(ac, rust=0.5, grime=0.5, dust=0.3); o += [ac, kit.box((0.5, 0.5, 0.35), (0.6, 0.3, 3.38), bevel=0.02, mat=form), litter(rnd, 0.8, 90, 0.0)]; o[-1].data.transform(Matrix.Translation((1.4, -0.3, 3.375)))
        o += cluster(rnd, mixed, 12, 2.6, 0.24, 0.7, (-2.7, -1.15, 0), 26, 14, squash=(1.4, 0.45)) + cluster(rnd, teal, 7, 0.75, 0.09, 0.3, (3.75, -1.3, 0), 30, 10) + [old("wheelchair_01", (1.75, -1.75, 0), 200)] + put(cluster(rnd, mixed, 13, 1.9, 0.19, 0.55, (0, 0, 0), 30, 14), (-2.8, -0.05, 3.36)) + put(cluster(rnd, teal, 7, 0.9, 0.1, 0.35, (0, 0, 0), 34, 10), (-1.2, 0.35, 3.36))
        eave = lambda x0, x1, y, z: [Vector((x0 + (x1 - x0) * i / 24, y, z)) for i in range(25)]; o += drips(rnd, [(eave(-4.1, -2.5, -1.22, 3.12), [0.02] * 25, 1.2), (eave(2.5, 4.1, -1.22, 3.12), [0.02] * 25, 0.7), (eave(-2.5, 2.5, -1.38, 3.2), [0.02] * 25, 0.55)], crown(), 1.0, 0.045)
        return o + [bloom(rnd, (-2.6, -0.5, 3.385), (0, 0, 1), 1.0, 420, crown())] + crust(rnd, mixed, 1.7, 22, (-2.4, -1.4), 40, (1, 0.45))
    def van(value=1.0, colour=0.8, **dirt):
        car = own("ambulance", length=5.4)
        for m in car.data.materials: p, t = kit.principled(m), kit.Tree(m); t.put(p.inputs["Base Color"], t.node("HueSaturation", Hue=0.98, Saturation=colour, Value=value, Color=t.source(p.inputs["Base Color"])))
        kit.weather(car, **dirt); car.data.transform(car.matrix_world); car.matrix_world = Matrix(); return car
    def ashes(car):
        """Ash lies in the middle of the roof; rain has washed the rim."""
        for m in car.data.materials:
            p, t = kit.principled(m), kit.Tree(m); at = t.node("TexCoord", 3); x, y = (t.xyz(at, i) for i in (0, 1)); far = t.math("MAXIMUM", t.math("ABSOLUTE", t.mul(t.math("SUBTRACT", x, 0.75), 0.54)), t.math("ABSOLUTE", t.mul(y, 0.92)))
            flat = t.ramp(t.xyz(t.node("NewGeometry", 1), 2), 0.75, 0.95); far = t.math("ADD", far, t.mul(t.math("SUBTRACT", t.noise(at, 5.0, 7.0, 0.7), 0.5), 1.1)); t.put(p.inputs["Base Color"], t.mix(t.mul(t.mul(flat, t.ramp(far, 1.0, 0.30)), 0.72), t.source(p.inputs["Base Color"]), t.mix(t.ramp(t.noise(at, 14.0, 6.0, 0.7), 0.35, 0.65), (0.07, 0.068, 0.066, 1), (0.19, 0.185, 0.178, 1))))
        return car
    def ambulance_2():
        rnd = random.Random(405); o = rest(put([van(0.9, 0.75, rust=0.44, streaks=0.4, grime=0.6, dust=0.10, moss=0.10, fade=0.55, mud=0.75)], (0, 0, 0), 0, 1, (86, 0)))
        o += edge_of(rnd, teal, [Vector((x, -1.35 + 0.12 * math.sin(x * 2), 0)) for x in np.linspace(-2.4, 2.4, 11)], 0.9, 0.13) + cluster(rnd, teal, 12, 2.5, 0.24, 0.6, (2.75, 0.1, 0), 34, 12, squash=(0.7, 1.2)) + ring(rnd, teal, 2.7, 1.3, 14, 0.8, 0.3)
        return o + crust(rnd, teal, 2.0, 16, (0.2, -1.2), 30, (1.3, 0.4))
    def ambulance_3():
        def smoke(car):
            """Soot that rose from the cab: the lower rear keeps its paint."""
            for m in car.data.materials: p, t = kit.principled(m), kit.Tree(m); at = t.node("TexCoord", 3); t.put(p.inputs["Base Color"], t.mix(t.mul(t.ramp(t.math("ADD", t.math("SUBTRACT", t.mul(t.xyz(at, 2), 0.95), t.mul(t.xyz(at, 0), 0.42)), t.mul(t.math("SUBTRACT", t.noise(at, 2.2, 7.0, 0.7), 0.5), 2.2)), 0.30, 1.25), 0.95), t.source(p.inputs["Base Color"]), (0.026, 0.023, 0.021, 1)))
            return car
        def scorch(car):
            for m in car.data.materials: p, t = kit.principled(m), kit.Tree(m); at = t.node("TexCoord", 3); t.put(p.inputs["Base Color"], t.mix(t.mul(t.ramp(t.math("ADD", t.xyz(at, 0), t.mul(t.math("SUBTRACT", t.noise(at, 3.0, 6.0, 0.7), 0.5), 1.6)), -2.35, -1.55), 0.93), t.source(p.inputs["Base Color"]), (0.030, 0.026, 0.023, 1)))
            return car
        def part(car, front):
            bm = bmesh.new(); bm.from_mesh(car.data); bmesh.ops.delete(bm, geom=[p for p in bm.faces if (p.calc_center_median().x < -0.92) != front], context="FACES"); bm.to_mesh(car.data); bm.free(); return car
        rnd = random.Random(406); o = [part(ashes(smoke(van(0.72, 0.6, rust=0.46, streaks=0.35, soot=0.3, grime=0.65, fade=0.5))), False), pale(part(scorch(van(0.6, 0.5, rust=0.45, soot=0.5, grime=0.6, fade=0.5)), True), lift=0.55, edge=(0.10, 0.16, 0.15))]; touch_ = lambda x, y: (touch(o[0], (x, y, 6), (0, 0, -1)) or (Vector((x, y, 1.2)), None))[0]
        o += [*(put([mass(rnd, ice("ice_van", None, 0.12, 0.7), sx, sy, h, (0, 0, 0), 34)], (x, y, 0), a, 1, (tx, ty))[0] for sx, sy, h, x, y, a, tx, ty in ((0.95, 1.22, 1.30, -2.05, 0.02, 5, 0, -5), (0.62, 0.86, 2.15, -1.35, 0.30, 24, 5, -11), (0.42, 0.50, 1.62, -1.75, -0.72, 50, -7, -9)))] + cluster(rnd, teal, 9, 2.7, 0.24, 0.6, (-1.7, 0.75, 0), 30, 9, squash=(1.3, 0.5)) + ring(rnd, teal, 1.6, 1.45, 11, 0.55, 0.4, (-1.7, 0)) + spines(rnd, touch_(0.4, 0.1) - Vector((0, 0, 0.1)), WIND * 2 + Vector((0, 0, 1)), 0.9, high, 0.10, 6)
        door = kit.paint("van_door_burnt", kit.rgb("#8f948f"), vary=0.2); kit.weather(door, rust=0.5, soot=0.55, streaks=0.4); o += [kit.box((0.03, 0.78, 1.52), (2.70, -0.39, 0.60), bevel=0, mat=mat("dark"))] + put([kit.box((0.76, 0.05, 1.54), (0.39, 0, 0), bevel=0.015, mat=door), kit.box((0.30, 0.056, 0.40), (0.42, 0, 0.92), bevel=0.01, mat=mat("dark"))], (2.71, -0.80, 0.59), -38)
        return o + [stones([((rnd.uniform(-0.5, 2.9), rnd.uniform(-1.6, -1.15), 0.02), (rnd.uniform(0.05, 0.16),) * 3, (rnd.uniform(0, 90), 0, rnd.uniform(0, 90))) for _ in range(26)], rnd, "dark")] + crust(rnd, teal, 1.6, 12, (-1.6, -0.9), 24, (1.2, 0.6))
    def ambulance():
        rnd = random.Random(403); car = van(rust=0.45, streaks=0.4, grime=0.65, dust=0.35, moss=0.12, fade=0.55); o = [car]; t = crown(); roof = lambda x, y: touch(car, (x, y, 6), (0, 0, -1)) or (Vector((x, y, 1.2)), Vector((0, 0, 1)))
        at, _ = roof(-1.75, 0.0); o += put(cluster(rnd, teal, 13, 1.7, 0.18, 0.6, (0, 0, 0), 40, 10, squash=(0.8, 1.3)), (at.x, at.y, at.z - 0.55)) + ring(rnd, teal, 0.55, 1.2, 9, 0.8, 0.5, (-2.35, 0))
        door = kit.paint("van_door", kit.rgb("#b9bfb9"), vary=0.15); kit.weather(door, rust=0.3, grime=0.7, streaks=0.4); o += [kit.box((0.03, 1.56, 1.52), (2.70, 0, 0.60), bevel=0, mat=mat("dark")), kit.box((0.03, 0.62, 0.05), (2.72, 0.35, 1.98), bevel=0, mat=sick())]
        for y, a in ((0.80, 22), (-0.80, -76)): o += put([kit.box((0.76, 0.05, 1.54), (0.39, 0, 0), bevel=0.015, mat=door), kit.box((0.30, 0.056, 0.40), (0.42, 0, 0.92), bevel=0.01, mat=mat("dark"))], (2.71, y, 0.59), a)
        bench = own("gurney", (3.35, 0.05, 0.0), 4, length=1.95); kit.weather(bench, rust=0.35, grime=0.6, fade=0.6); o.append(bench)
        side = lambda x, z: touch(car, (x, -5, z), (0, 1, 0))
        edge = []
        for i in range(30):
            x = -0.55 + 3.1 * i / 29; zs = [z for z in np.arange(2.9, 1.6, -0.03) if side(x, z)]
            if zs: hit = side(x, zs[0]); edge.append(hit[0] + Vector((0, -0.01, 0)))
        if len(edge) > 4: o += drips(rnd, [(edge, [0.01] * len(edge), 0.6)], t, 0.9, 0.05)
        return o + crust(rnd, teal, 1.0, 8, (-1.9, -1.0), 20, (1.2, 0.5))
    def clinic_sign():
        rnd = random.Random(404); post = kit.paint("sign", kit.rgb("#5d6f70"), vary=0.12); kit.weather(post, grime=0.6, rust=0.35, streaks=0.3); o = [kit.box((2.0, 0.34, 0.2), bevel=0.02, mat=mat("mortar")), kit.box((1.8, 0.2, 2.9), (0, 0, 0.2), bevel=0.02, mat=post), kit.box((1.66, 0.02, 0.62), (0, -0.1, 2.3), bevel=0, mat=mat("dark"))]
        o += letters("DEFERRAL", (0.02, -0.118, 2.48), 0.31, sick(), 0, 0.008) + letters("Reception", (-0.1, -0.105, 1.92), 0.19, "white", 0) + letters("Intake 1 - 40", (-0.1, -0.105, 1.62), 0.19, "white", 0) + letters("Waking", (-0.1, -0.105, 1.32), 0.19, "white", 0) + [kit.box((0.62, 0.012, 0.13), (0.15, -0.108, 1.30), (0, 3, 0), 0, mat("canvas")), kit.box((1.6, 0.012, 0.03), (0, -0.104, 2.2), bevel=0, mat=trim)]
        top = [Vector((x, -0.11, 3.08)) for x in np.linspace(-0.88, 0.88, 14)]; o += drips(rnd, [(top, [0.01] * 14, 0.35)], g["teal"][3], 0.8, 0.05) + spines(rnd, (0.8, 0, 3.08), (0.5, -0.1, 1), 0.7, [g["deep"], g["teal"]], 0.06, 6)
        return o + [bloom(rnd, (0.6, 0, 3.10), (0, 0, 1), 0.4, 90, crown())] + cluster(rnd, teal, 8, 1.35, 0.14, 0.4, (-0.75, -0.2, 0), 32, 10, squash=(1, 0.5)) + crust(rnd, teal, 0.8, 10, (-0.3, -0.3), 20, (1.2, 0.6))
    for f in (clinic_ruin_1, clinic_ruin_2, ambulance, ambulance_2, ambulance_3, clinic_sign): bank.draw(f.__name__, lambda s: jewel(s, f.__name__, f(), 64))
    bank.draw("lamps_nineteen", lambda s: s.still("lamps_nineteen", nineteen()))
    bank.sheet.save()


if __name__ == "__main__":
    import time
    parts = ("trees", "walls", "ground", "clinic"); got = kit.args(); ids = tuple(a for a in got if a not in parts)
    for part in [a for a in got if a in parts] or parts: t = time.time(); MATS.clear(); kit.reset(); world(); globals()[part](ids); print(part, round(time.time() - t), "s", flush=True)

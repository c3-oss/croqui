"""Cinder: rubbish that burns from inside, and the machines that pushed it about.

    tools/heavy blender -b --factory-startup -P forge/cinder.py -- [heaps hills ridges works small]

`small:gas_vent,drums_1` draws only those, into `.build/look/`.
"""
import functools, math, os, random, sys, traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, bmesh
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector
import kit
from kit import rgb

SRC = kit.SOURCES / "cinder"
# Files of the Objaverse set. The code names them by the first eight letters. Authors in design/credits/cinder.md
SCANS = {p[8:16]: p for p in (
         "000-005/2866efdfa943484391ef8313768e074d", "000-069/3350f81025974c53808a2efd2b31d4fd", "000-143/3363d47916c04d6786566b94d5bca0b8",
         "000-071/46e7a742c00f4b6285abc347bc3ba217", "000-032/4949ac257c7848c7a6c9149218ecfaae", "000-144/4b88c4c4e94c497ca39f831f374e89fc",
         "000-118/619484b78fbe449ea5c0cdb68e8f2bd6", "000-049/6251708b41514ee6b4fec0e3955c4b69", "000-042/675f34f7304e4d92812a41e9750539aa",
         "000-115/6a526b42e6a34a4ba12136a40d9a686b", "000-108/7ed27e4555d946a4b3a3f3e1c6d191d8", "000-038/940258497f9f4eba9710bb359a9e777e",
         "000-083/9922d5678af84adeb1c9b479856446ca", "000-013/a27aa928a6664473a0ebfbe2c7f72b23", "000-119/af2f07d06f6349158c1d24d87f5ceb95",
         "000-055/c9130ed48cee420186e06b83c4c880af", "000-031/e2678da920cc4be68dbc193727919ffb", "000-049/fba21404c4a44db58e905e330586f043")}
VIEW = np.array([math.sqrt(3 / 8), -math.sqrt(3 / 8), 0.5])


# ---------------------------------------------------------------- thousands of parts

def _boxes(empties):
    bpy.context.view_layer.update(); kit._stage.view_layers[0].update(); pts = []
    for o in empties[0].instance_collection.objects:
        if o.type in {"MESH", "CURVE", "FONT"}:
            m = np.array(o.matrix_world); pts.append(np.array(o.bound_box) @ m[:3, :3].T + m[:3, 3])
    return np.concatenate(pts).astype("f")


def many():
    """Lets the kit draw thousands of loose objects: boxes measure them and nothing has children."""
    kit._extent = _boxes
    kit.family = lambda objs: list(objs) if isinstance(objs, (list, tuple, set)) else [objs]


def raw(id):
    o = kit.load(kit.objaverse(SCANS[id], SRC / f"{id}.glb")) if id in SCANS else kit.ph_model(id)
    return kit.join([p for p in o if p.type == "MESH"]) if isinstance(o, list) else o


def span(me):
    co = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); return co.min(0), co.max(0)


def thin(o, faces):
    n = len(o.data.polygons)
    if n > faces * 1.2:
        o.modifiers.new("thin", "DECIMATE").ratio = faces / n
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); old, o.data = o.data, me; bpy.data.meshes.remove(old)
    if a := o.data.attributes.get("custom_normal"): o.data.attributes.remove(a)
    kit._smooth(o.data, 40); return o


def keep(o, test):
    """Keeps the faces whose centre passes the test."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if not test(f.calc_center_median())], context="FACES"); bm.to_mesh(o.data); bm.free(); return o


def aircon():
    """One of the two units that the source holds side by side."""
    o = raw("exterior_aircon_unit"); lo, hi = span(o.data); return keep(o, lambda c: c.x < (lo[0] + hi[0]) / 2)


def own(m):
    """A copy for one mesh alone: a shared material would take dirt and ink once for each mesh. A material that came without a Principled node, as unlit models do, gets one."""
    m = m.copy()
    if not kit.principled(m):
        n = m.node_tree.nodes; p = n.new("ShaderNodeBsdfPrincipled"); image = next((q for q in n if q.type == "TEX_IMAGE"), None)
        if image: m.node_tree.links.new(image.outputs[0], p.inputs["Base Color"])
        for q in n:
            if q.type == "OUTPUT_MATERIAL": m.node_tree.links.new(p.outputs[0], q.inputs["Surface"])
    return m


def tintable(o):
    """The object's own `ink` multiplies the material, `char` burns all of it and `lick` the side that faces a fire, `soot` settles from above and lifts pure black to a warm brown. An instance loses its object colour, not its properties."""
    for m in {s.material for s in o.material_slots if s.material}:
        p = kit.principled(m); t = kit.Tree(m); m["gb"] = 0
        if not p: continue
        lack = t.node("Attribute", 2, {"attribute_type": "OBJECT", "attribute_name": "char"}); at = t.node("NewGeometry", 0); lick = t.node("VectorMath", 1, {"operation": "DOT_PRODUCT"}, _0=t.node("NewGeometry", 1), _1=t.node("Attribute", 1, {"attribute_type": "OBJECT", "attribute_name": "lick"})); lack = t.math("ADD", lack, t.ramp(lick, .05, .95), True)
        c = t.mix(1.0, t.source(p.inputs["Base Color"]), t.node("Attribute", 0, {"attribute_type": "OBJECT", "attribute_name": "ink"}), "MULTIPLY")
        k = t.mul(t.ramp(t.math("ADD", lack, t.mul(t.math("SUBTRACT", t.noise(at, 5.0), 0.5), 0.9)), 0.12, 0.7), t.math("MULTIPLY", lack, 4.0, True))
        soot = t.node("Attribute", 2, {"attribute_type": "OBJECT", "attribute_name": "soot"}); nz, fine = t.xyz(t.node("NewGeometry", 1), 2), t.noise(at, 23.0)
        fall_ = t.mul(t.ramp(t.math("ADD", nz, t.mul(t.math("SUBTRACT", t.noise(at, 3.1), .5), 1.5)), .15, 1.0), .72); run = t.mul(t.mul(t.ramp(t.noise(t.node("Mapping", Vector=at, Scale=(1, 1, .08)), 13.0), .50, .72), t.ramp(nz, .75, .2)), .50)
        c = t.mix(t.mul(t.math("MAXIMUM", fall_, run), soot), c, t.mix(t.ramp(fine, .35, .7), (.026, .022, .019, 1), (.085, .075, .064, 1)))
        c = t.mix(t.mul(k, 0.93), c, t.mix(t.ramp(fine, 0.4, 0.7), (0.011, 0.010, 0.010, 1), (0.055, 0.052, 0.050, 1)))
        bed = t.mix(t.ramp(t.math("ADD", t.mul(t.noise(at, 7.0), .5), t.mul(fine, .5)), .36, .64), (.020, .016, .013, 1), (.064, .052, .042, 1)); t.put(p.inputs["Base Color"], t.mix(t.math("MULTIPLY", soot, 8.0, True), c, t.mix(1.0, c, bed, "LIGHTEN")))
        if not p.inputs["Emission Strength"].is_linked and not (p.inputs["Emission Strength"].default_value and any(p.inputs["Emission Color"].default_value[:3])):
            t.put(p.inputs["Emission Color"], (1.0, .27, .03, 1)); t.put(p.inputs["Emission Strength"], t.mul(t.mul(t.ramp(lick, .58, 1.0), t.ramp(t.noise(at, 6.0), .42, .70)), t.mul(t.node("Attribute", 2, {"attribute_type": "OBJECT", "attribute_name": "hot"}), .20)))
    return o


STOCK, MATS = {}, {}


def stock(name, make, size=None, faces=900, rot=(0, 0, 0), only=None, **dirt):
    """A thin, dirty mesh that many objects share. `make` is a source id or a function that builds one object."""
    if name in STOCK: return STOCK[name]
    o = raw(make) if isinstance(make, str) else make()
    if o.type != "MESH": o = kit.join([o])
    if only: keep(o, only)
    thin(o, faces); lo, hi = span(o.data); k = size / float((hi - lo).max()) if size else 1.0
    kit.place(o, scale=k); kit.place(o, rot=rot); kit.place(o)
    for q in o.material_slots: q.material = q.material and own(q.material)
    kit.weather(o, space="world", **dirt) if dirt else None
    tintable(o); o.data.name = name; STOCK[name] = me = o.data; bpy.data.objects.remove(o); me.use_fake_user = True
    return me


def put(me, at=(0, 0, 0), rot=(0, 0, 0), k=1.0, tint=(1, 1, 1), char=0.0):
    o = bpy.data.objects.new(me.name, me); r = rot if isinstance(rot, Matrix) else Euler([math.radians(a) for a in rot]).to_matrix()
    k = Vector((k,) * 3) if isinstance(k, (int, float)) else Vector(k)
    o.matrix_world = Matrix.Translation(at) @ r.to_4x4() @ Matrix.Diagonal((*k, 1)); o["ink"] = [float(v) for v in tint]; o["char"] = float(min(char, 1)); bpy.context.scene.collection.objects.link(o); return o


def scorch(o, toward, force=1.0, hot=1.0):
    """Burns the side towards a fire. `hot` keeps an ember glow there; 0 is long cold."""
    o["hot"] = float(hot); v = Vector(toward); v = v.normalized() * force if v.length else v; o["lick"] = [float(x) for x in v]; return o


def lay(me, at, normal=(0, 0, 1), yaw=0.0, roll=(0, 0), k=1.0, sink=0.0, tint=(1, 1, 1), char=0.0):
    """Puts a mesh on a slope: `roll` tips it over before it lands, and its lowest corner goes `sink` of its height into the ground."""
    n = Vector(normal).normalized(); r = Vector((0, 0, 1)).rotation_difference(n).to_matrix() @ Matrix.Rotation(yaw, 3, "Z") @ Euler((roll[0], roll[1], 0)).to_matrix()
    lo, hi = span(me); s = Vector((k,) * 3) if isinstance(k, (int, float)) else Vector(k)
    d = [(r @ Vector((x * s.x, y * s.y, z * s.z))).dot(n) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return put(me, Vector(at) - n * (min(d) + sink * (max(d) - min(d))), r, k, tint, char)


# ---------------------------------------------------------------- what people threw away

INKS = [(rgb(c), w) for c, w in (("#aca79b", 5), ("#8b877f", 5), ("#807058", 5), ("#6c6a66", 4), ("#4b617a", 2.2), ("#7a3527", 1.8), ("#4d5f45", 1.6), ("#8a7434", 1.4), ("#3a3a3c", 6), ("#5a4a3c", 4))]


def ink(rnd): k = rnd.uniform(.55, 1.0); return tuple(k * v for v in rnd.choices([c for c, _ in INKS], [w for _, w in INKS])[0])


def crumple(w, h, n, fold, seed, mat):
    fn = lambda u, v: ((u - .5) * w + .3 * fold * kit.noise3(u * 3 + seed, v * 3, 1), (v - .5) * h + .3 * fold * kit.noise3(u * 3, v * 3 + seed, 5),
                       fold * (kit.noise3(u * w * 5 + seed, v * h * 5, seed) + .6 * kit.noise3(u * w * 12, v * h * 12 + seed, seed)))
    return kit.grid(fn, n, n, 0, mat, 50)


def fridge(kind):
    """A gutted refrigerator: 0 shut, 1 without a door, 2 with the door hanging, 3 back up."""
    w, d, h = 0.66, 0.64, 1.72; white = kit.paint("enamel", rgb("#a8a59b")); inside = kit.paint("liner", rgb("#8f948e")); dark = kit.paint("gap", rgb("#26282a")); wire = kit.paint("wire", rgb("#85857f"), metal=1)
    t = 0.05; parts = []
    if kind in (0, 3): parts += [kit.box((w, d - .06, h), (0, .03, 0), bevel=.03, mat=white)]
    else:
        parts += [kit.box((t, d - .06, h), (x, .03, 0), bevel=.012, mat=white) for x in (-w / 2 + t / 2, w / 2 - t / 2)]
        parts += [kit.box((w, d - .06, t), (0, .03, z), bevel=.012, mat=white) for z in (0, h - t, h * .70)] + [kit.box((w - .02, .04, h - .02), (0, d / 2 - .02, .01), mat=inside)]
        for z in (.32, .58, .84):
            parts += [kit.pipe([(-w / 2 + t, y, z), (w / 2 - t, y, z)], .005, wire) for y in np.linspace(-.2, .28, 7)]
        parts += [kit.box((w - .12, .2, .16), (0, .1, .06), (0, 0, 4), mat=inside)]
    if kind == 0:
        parts += [kit.box((w, .055, h * .69), (0, -d / 2 + .02, .02), bevel=.022, mat=white), kit.box((w, .055, h * .28), (0, -d / 2 + .02, h * .71), bevel=.022, mat=white)]
        parts += [kit.box((.03, .04, .34), (-w / 2 + .07, -d / 2 - .03, z), mat=dark) for z in (h * .32, h * .74)]
    if kind == 2: parts += [kit.box((w, .055, h * .69), (w / 2 + .28, -d / 2 - .16, .0), (0, 5, -62), bevel=.022, mat=white), kit.box((w - .12, .1, .08), (w / 2 + .23, -d / 2 - .20, .5), (0, 5, -62), mat=inside)]
    if kind == 3:
        parts += [kit.pipe([(x, -d / 2 + .015, .35), (x, -d / 2 + .015, h - .12)], .006, dark) for x in np.linspace(-.27, .27, 9)] + [kit.pipe([(-.28, -d / 2 + .01, z), (.28, -d / 2 + .01, z)], .006, dark) for z in np.linspace(.4, h - .15, 12)]
        parts += [kit.box((w - .1, .05, .25), (0, -d / 2 + .06, .03), mat=dark), kit.ball(.09, (.1, -d / 2 + .02, .14), (1.2, 1, 1), dark), kit.pipe([(.1, -d / 2, .2), (.2, -d / 2 - .06, .3), (.05, -d / 2 - .1, .36)], .008, kit.paint("copper", rgb("#8a5a3c")))]
    return kit.dent(kit.join(parts), .012, 2.4, kind)


def gutted(kind):
    """A refrigerator with its doors open and nothing left where the battery stood, in its foot: 0 one door, 1 a freezer on top, 2 low, with a fallen shelf."""
    w, d, h = .68, .62, (1.66, 1.80, 1.46)[kind]; foot, t = .30, .045; P = lambda n, c, **k: kit.paint(n, rgb(c), **k); white, inside, dark, wire, seal, tin = P("enamel", "#b0aa98"), P("liner", "#a39c84"), P("recess", "#1d1c1b"), P("wire", "#85857f", metal=1), P("seal", "#3a3835"), P("tray", "#6a6560", metal=1)
    parts = [kit.box((t, d, h), (x, 0, 0), bevel=.014, mat=white) for x in (-w / 2 + t / 2, w / 2 - t / 2)] + [kit.box((w - .004, d - .004, t), (0, 0, z), bevel=.012, mat=white) for z in ((foot, h - t, 1.27) if kind == 1 else (foot, h - t))]
    parts += [kit.box((w - 2 * t, .02, h - foot - 2 * t), (0, d / 2 - .06, foot + t), mat=inside), kit.box((w - .01, .02, h - .01), (0, d / 2 - .02, 0), mat=dark), kit.box((w - 2 * t - .004, .02, foot - .01), (0, d / 2 - .10, 0), mat=dark), kit.box((w - 2 * t - .03, d - .2, .015), (0, -.03, .02), mat=tin), kit.box((.05, .05, .10), (.2, .05, .035), mat=tin)]
    parts += [kit.box((.007, d - .12, h - foot - 2 * t - .004), (s * (w / 2 - t - .006), .02, foot + t + .002), bevel=0, mat=inside) for s in (-1, 1)] + [kit.box((w - 2 * t - .02, .16, .15), (0, -.02, foot + t + .004), (0, 0, 5), mat=inside)]
    for i, z in enumerate((.62, .90, 1.14) if kind != 2 else (.66, .98)):
        tip = .20 if kind == 2 and i else .0; parts += [kit.pipe([(-w / 2 + t + .01, y, z - tip), (w / 2 - t - .01, y, z)], .005, wire) for y in np.linspace(-.22, .22, 8)] + [kit.pipe([(x, -.23, z - tip * (.5 - x / w)), (x, .23, z - tip * (.5 - x / w))], .006, wire) for x in (-.2, 0, .2)]
    parts += [kit.pipe([(-.12 + dx, .02, .05), (-.10 + dx, -.22, .09), (.02 + 2 * dx, -.44, .02), (.16 + dx, -.56 - dx, .018)], .011, P(n, c, vary=.1)) for dx, n, c in ((0, "lead_red", "#7e2f26"), (.09, "lead_black", "#2c2b2a"))]
    def door(z0, z1, turn):
        n = z1 - z0; leaf = [kit.box((w, .045, n), (w / 2, -.027, z0), bevel=.018, mat=white), kit.box((w - .03, .010, n - .03), (w / 2, .000, z0 + .015), mat=seal), kit.box((w - .09, .016, n - .09), (w / 2, .004, z0 + .045), mat=inside), kit.box((.035, .035, min(.3, n * .6)), (w - .06, -.075, z0 + n * .2), mat=seal)]
        for z in np.arange(z0 + .10, z1 - .14, .30): leaf += [kit.box((w - .13, .085, .012), (w / 2, .055, z), mat=inside), kit.box((w - .13, .010, .065), (w / 2, .094, z), mat=inside)]
        if n > .8: leaf += [kit.lathe([(.001, 0), (.032, .004), (.032, .14), (.012, .19), (.012, .22), (.001, .222)], (w * .3, .052, z0 + .116), seg=10, mat=P("bottle", "#6c7a5c"))]
        for o in leaf: o.matrix_world = Matrix.Translation((-w / 2, -d / 2, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ o.matrix_world
        return leaf
    parts += door(foot + .01, 1.265, -112) + door(1.28, h, -78) if kind == 1 else door(foot + .01, h, (-104, 0, -128)[kind])
    return kit.dent(kit.join(parts), .010, 2.4, kind + 7)


def plastic():
    """Thin film: pale lines where it is pulled towards the knot, a few creases below."""
    m = kit.paint("bag", rgb("#6d6d70"), vary=.05); t = kit.Tree(m); p = kit.principled(m); at = t.node("TexCoord", 3); up = t.xyz(at, 2); turn = t.math("ARCTAN2", t.xyz(at, 1), t.xyz(at, 0)); wave = lambda k, w: t.ramp(t.math("ABSOLUTE", t.math("SINE", t.math("ADD", t.mul(turn, k), t.mul(t.noise(at, 5.0), 7.0)))), w, 0.0)
    pull = t.mul(t.math("MAXIMUM", wave(5.0, .16), t.mul(wave(9.0, .20), .6)), t.ramp(up, .16, .50)); crease = t.mul(t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", t.noise(t.node("Mapping", Vector=at, Scale=(1, 1, .4)), 9.0, 3.0), .5)), .02, 0.0), .35)
    fold = t.math("MAXIMUM", pull, crease); c = t.source(p.inputs["Base Color"]); t.put(p.inputs["Base Color"], t.mix(fold, t.mix(1.0, c, (.78, .78, .80, 1), "MULTIPLY"), (.36, .36, .38, 1))); t.put(p.inputs["Normal"], t.node("Bump", Height=fold, Strength=.8, Distance=.03)); return m


def bag(seed):
    """A tied bin bag: slumped flat below, pulled into folds towards the knot."""
    def make():
        mat = plastic(); o = kit.ball(.36, squash=(1, .9, .80), mat=mat); kit.dent(o, .13, 3.2, seed, cuts=1); lo = min(v.co.z for v in o.data.vertices)
        for v in o.data.vertices:
            x, y, z = v.co; a = math.atan2(y, x); up = max(0.0, min(1.0, (z + .12) / .40)); f = abs(math.sin(a * 4.5 + seed + 1.6 * kit.noise3(x * 5 + seed, y * 5, z * 5))); q = 1 - (.05 + .20 * up) * (1 - f) ** 1.6
            v.co = (x * q * (1 + .10 * (1 - up)), y * q * (1 + .10 * (1 - up)), max(z, lo + .16) + .05 * up * up)
        kit.dent(o, .03, 11, seed + 5); top = max(v.co.z for v in o.data.vertices)
        neck = kit.lathe([(.06, -.03), (.032, .03), (.028, .06), (.07, .12), (.105, .17), (.09, .20)], (.02, .02, top - .02), (14, 9, 0), 16, mat); kit.dent(neck, .045, 13, seed)
        ear = lambda turn, tall: kit.grid(lambda u, v: ((.02 + .11 * v * math.cos(a := turn + (u - .5) * (.5 + 1.1 * v))) * math.cos(turn) * 1.5 + .06 * math.sin(a) * v, .16 * v * math.sin(a) + .02 * math.sin(u * 14), top + .03 + tall * v * (1 - .35 * (2 * u - 1) ** 2)), 10, 5, .006, mat, 180)
        return kit.join([o, neck, ear(seed, .20), ear(seed + 2.7, .15)])
    return make


@functools.cache
def load_stock():
    """Everything a mound is made of, by size."""
    d = dict(grime=.45, dust=.25, ash=.25, soot=.3)
    S = lambda n, i, s, f=700, **k: stock(n, i, s, f, **{**d, **k})
    big = [S(f"fridge{k}", lambda k=k: fridge(k), None, 2500, rust=.35, grime=.5, ash=.2, soot=.45) for k in range(4)] + [S(f"gutted{k}", lambda k=k: gutted(k), None, 9000, rust=.42, grime=.55, ash=.12, soot=.2, streaks=.35) for k in range(3)] + [STOCK["fridge0"]]
    big += [S("washer_a", "4949ac25", .95, 900, rot=(0, 0, 180), rust=.4, soot=.45), S("washer_b", "a27aa928", .92, 1200, rot=(0, 0, 180), rust=.35, soot=.45),
            S("stove", "electric_stove", .92, 1500, rust=.4), S("sofa_a", "sofa_02", 1.9, 1200, soot=.3), S("sofa_b", "Sofa_01", 2.0, 1200, soot=.3), S("mattress", "6a526b42", 1.9, 1200, mud=.0, grime=.8, soot=.3),
            S("bed", "6251708b", 2.0, 700, rust=.4), S("tub", "3350f810", 1.65, 1000, rust=.4), S("desk", "metal_office_desk", 1.6, 1200, rust=.4), S("cabinet", "619484b7", 1.35, 600, rust=.4),
            S("aircon", aircon, .92, 1200, rust=.4), S("engine", "c9130ed4", .85, 1500, soot=.4), S("rack", "worn_metal_rack", 1.6, 900, rust=.5), S("office", "af2f07d0", 1.05, 1200)]
    mid = [S(f"bag{i}", bag(i * 3.1), None, 1500, grime=.15, dust=.2) for i in range(4)] * 4 + [S("sack", "46e7a742", .8, 900, grime=.7, mud=.3)] * 2 + [S("sack_blue", "fba21404", .8, 700, grime=.7, mud=.35)]
    mid += [stock(f"tyre_{k}", lambda k=k: tyre(k), None, 2400, dust=.04, ash=.10, grime=.35, soot=.3, mud=.0) for k in (0, 0, 1, 1, 2, 3)] + [S("rim", "rusted_wheel_rim_01", .45, 500)] + [S("crate_a", "plastic_crate_01", .5, 500, fade=.5), S("crate_b", "plastic_crate_02", .5, 500, fade=.5), S("carton", "cardboard_box_01", .55, 400), S("wood_a", "wooden_crate_02", .6, 400)]
    mid += [S("tv_a", "Television_01", .6, 600), S("tv_b", "television_02", .62, 600), S("oven", "vintage_microwave", .5, 600, rust=.3), S("jerry", "plastic_jerrycan", .45, 500, fade=.5), S("chair_a", "plastic_monobloc_chair_01", .85, 900, fade=.6), S("chair_b", "SchoolChair_01", .85, 700, rust=.4)]
    mid += [S("drum_a", "Barrel_01", .88, 500, rust=.62, soot=.35, fade=.6), S("drum_b", "barrel_03", .88, 500, rust=.62, soot=.35, fade=.6), S("bin", "metal_trash_can", .75, 700, rust=.4), S("gas", "propane_tank", .6, 500, rust=.4), S("case", "vintage_suitcase", .6, 500), S("box", "boombox", .45, 500), S("cement", "cement_bag", .6, 500)]
    film, card, wood, tin, cloth, dark = (kit.paint(n, rgb(c), vary=.2) for n, c in (("film", "#d8d6d0"), ("card", "#c9c2b4"), ("wood", "#a59a8a"), ("tin", "#bdbab4"), ("cloth", "#c4bfb6"), ("dark", "#6e6c6a")))
    small = [stock(f"film{i}", lambda i=i: crumple(.42, .3 + .05 * i, 9, .10, i * 7.7, film), None, 400, grime=.4, ash=.2) for i in range(5)] * 2
    small += [stock(f"card{i}", lambda i=i: crumple(.34 + .08 * i, .3, 4, .05, i * 3.3 + 50, card), None, 400, grime=.4, ash=.25) for i in range(3)] * 2
    small += [stock(f"rag{i}", lambda i=i: crumple(.6, .45, 12, .13, i * 5.3 + 90, cloth), None, 500, grime=.5, ash=.2) for i in range(3)] * 2
    small += [stock(f"lath{i}", lambda i=i: kit.box((.55 + .35 * i, .07 + .02 * i, .025), bevel=.003, mat=wood), None, 100, grime=.4, ash=.25) for i in range(3)] * 2
    small += [stock(f"plate{i}", lambda i=i: kit.dent(kit.box((.5, .3 + .15 * i, .008), bevel=.002, mat=tin), .06, 3, i, cuts=4), None, 300, rust=.5, ash=.2) for i in range(3)] * 2
    small += [stock("can", lambda: kit.dent(kit.cyl(.04, .13, seg=10, mat=tin), .012, 14, 2), None, 100, rust=.4), stock("bottle", lambda: kit.lathe([(.001, 0), (.045, .005), (.045, .17), (.016, .23), (.016, .27), (.001, .272)], seg=10, mat=film), None, 100, grime=.4),
              stock("brick", lambda: kit.dent(kit.box((.22, .11, .07), mat=card), .015, 9), None, 100, grime=.4), stock("lump", lambda: kit.dent(kit.ball(.12, squash=(1.2, 1, .7), mat=dark), .06, 9, 3), None, 160, ash=.4)] * 2
    keys = lambda: kit.join([kit.box((.44, .15, .02), mat=tin)] + [kit.box((.40, .024, .010), (0, y, .019), mat=dark) for y in (-.05, -.018, .014, .046)])
    chips = lambda: kit.join([kit.box((.30, .22, .008), mat=kit.paint("board_green", rgb("#7f9a80")))] + [kit.box((.05 + .02 * (i % 3), .04, .014), ((i % 4 - 1.5) * .07, (i // 4 - 1) * .07, .006), mat=dark) for i in range(11)])
    screen = lambda: kit.join([kit.box((.62, .38, .035), bevel=.008, mat=dark), kit.box((.57, .33, .006), (0, 0, .033), mat=kit.paint("dead_screen", rgb("#3c4246")))])
    small += [stock("bucket", lambda: kit.lathe([(.105, 0), (.145, .27), (.16, .275), (.16, .29), (.14, .285), (.10, .012), (.001, .010)], rot=(78, 0, 0), seg=18, mat=film), None, 400, grime=.5), stock("pan", lambda: kit.join([kit.lathe([(.001, 0), (.11, 0), (.14, .07), (.145, .07), (.115, .008), (.001, .008)], seg=18, mat=tin), kit.box((.2, .03, .012), (.23, 0, .05), mat=dark)]), None, 300, rust=.35, soot=.3),
              stock("keys", keys, None, 200, grime=.4), stock("chips", chips, None, 200, grime=.35), stock("screen", screen, None, 200, dust=.4), stock("tube", lambda: kit.cyl(.016, 1.15, rot=(90, 0, 0), seg=8, mat=film), None, 60), stock("book", lambda: kit.box((.21, .15, .035), bevel=.004, mat=card), None, 60, grime=.4),
              stock("hose", lambda: kit.pipe([(.32 * math.cos(a) + .05 * a, .26 * math.sin(a * 1.1), .03 + .02 * math.sin(3 * a)) for a in np.linspace(0, 9, 26)], .016, cloth), None, 700, grime=.4), stock("panel", lambda: kit.dent(kit.box((.7, .5, .02), bevel=.004, mat=film), .03, 3, 5, cuts=4), None, 300, rust=.3, grime=.5)] * 2
    wire = [stock(f"wire{i}", lambda i=i: kit.join([kit.pipe([(.25 * math.cos(a) * (1 + .5 * math.sin(a * 1.7 + i)), .3 * math.sin(a * (1.2 + .2 * i)), .05 + .05 * math.sin(a * 2.3 + j)) for a in np.linspace(0, 7, 14)], .009, dark) for j in range(2)]), None, 900) for i in range(3)]
    small += wire
    long = [stock("pole", lambda: kit.cyl(.035, 2.6, seg=8, mat=tin), None, 60, rust=.7), stock("board", lambda: kit.box((2.2, .2, .03), mat=wood), None, 60, grime=.5, ash=.3), stock("beam", lambda: kit.box((2.0, .09, .09), mat=wood), None, 60, grime=.6, ash=.3),
            stock("sheet_a", lambda: kit.corrugated(1.0, 2.0, dents=.05, seed=4, mat=kit.texture("rusty_metal_02", tint=(.8, .85, .9))), None, 4000, rust=.4, soot=.3, ash=.2), stock("sheet_b", lambda: kit.corrugated(.9, 1.5, dents=.07, seed=9, mat=kit.paint("zinc", rgb("#8b8f90"))), None, 4000, rust=.55, ash=.2),
            stock("pallet", lambda: kit.join([kit.box((1.2, .1, .02), (0, y, .10), mat=wood) for y in np.linspace(-.45, .45, 6)] + [kit.box((.1, 1.0, .09), (x, 0, 0), mat=wood) for x in (-.5, 0, .5)]), None, 400, grime=.6, ash=.25),
            stock("rebar", lambda: kit.join([kit.pipe([(0, .02 * i, 0), (.6, .05 * i, .1), (1.3, .15 * i - .2, .5 * math.sin(i))], .009, tin) for i in range(4)]), None, 400, rust=.9)]
    return big, mid, small, long


# ---------------------------------------------------------------- mounds

class Mound:
    """A heap as a height field over peaks (x, y, rx, ry, h) in Blender metres, with burning seams [(points, width)]."""

    def __init__(s, peaks, seams=(), seed=0, lumps=.22, step=.075):
        s.peaks, s.seed, s.step, s.seams = peaks, seed, step, seams; pad = .5
        s.x0, s.y0 = min(p[0] - p[2] for p in peaks) - pad, min(p[1] - p[3] for p in peaks) - pad
        s.x1, s.y1 = max(p[0] + p[2] for p in peaks) + pad, max(p[1] + p[3] for p in peaks) + pad
        xs, ys = np.arange(s.x0, s.x1 + step, step), np.arange(s.y0, s.y1 + step, step); X, Y = np.meshgrid(xs, ys); s.X, s.Y = X, Y
        N = lambda f, o: np.array([[kit.noise3(x * f + seed + o, y * f - seed, o * 1.7) for x in xs] for y in ys])
        n1, n2, n3 = N(.38, 0), N(1.1, 3), N(2.7, 7); Z = np.zeros_like(X)
        for px, py, rx, ry, h in peaks:
            d = np.hypot((X - px) / rx, (Y - py) / ry) * (1 - .28 * n1); z = h * np.clip(1 - np.clip(d, 0, 1) ** 1.35, 0, 1) ** 1.1; hi, lo = np.maximum(Z, z), np.minimum(Z, z); Z = hi + .18 * lo * np.exp(-(hi - lo) * 1.5)
        H = np.zeros_like(X); wx, wy = X + .35 * n2, Y + .35 * n3
        for pts, w in seams:
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                L = (bx - ax) ** 2 + (by - ay) ** 2; t = np.clip(((wx - ax) * (bx - ax) + (wy - ay) * (by - ay)) / L, 0, 1)
                H = np.maximum(H, np.clip(1 - np.hypot(wx - ax - t * (bx - ax), wy - ay - t * (by - ay)) / (w * (1 + .5 * n2)), 0, 1))
        s.heat = H; s.burn = np.clip(kit._blur(H) * 2.2, 0, 1); body = Z > .02
        for _ in range(14): s.burn = np.maximum(s.burn, kit._blur(s.burn))
        Z = np.where(body, Z + lumps * (n2 + .5 * n3) * np.clip(Z / .8, 0, 1) - .30 * H * np.clip(Z, 0, 1), 0); s.Z = np.maximum(Z, 0); s.top = float(s.Z.max())
        gy, gx = np.gradient(s.Z, step); n = np.dstack([-gx, -gy, np.ones_like(gx)]); s.N = n / np.linalg.norm(n, axis=-1, keepdims=True)

    def at(s, field, x, y):
        i = np.clip(((np.asarray(y) - s.y0) / s.step).astype(int), 0, s.Z.shape[0] - 1); j = np.clip(((np.asarray(x) - s.x0) / s.step).astype(int), 0, s.Z.shape[1] - 1); return field[i, j]

    def body(s, mat):
        h, w = s.Z.shape; on = s.Z > 0; idx = np.arange(h * w).reshape(h, w); any_ = on[:-1, :-1] | on[1:, :-1] | on[:-1, 1:] | on[1:, 1:]
        f = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1)[any_]; used = np.unique(f); back = np.zeros(h * w, "i"); back[used] = np.arange(len(used))
        v = np.stack([s.X, s.Y, np.where(on, s.Z, -.04)], -1).reshape(-1, 3)[used]; o = kit._mesh("mound", v.tolist(), back[f].tolist(), mat, 180)
        for n, field in (("heat", s.heat), ("burn", s.burn)): a = o.data.attributes.new(n, "FLOAT", "POINT"); a.data.foreach_set("value", field.reshape(-1)[used].astype("f"))
        return o

    def fire(s, x, y, reach=2.6):
        """Where the nearest fire lies from here, and how strongly it reaches."""
        near = [Vector(a).lerp(Vector(b), i / 6) for pts, w in s.seams for a, b in zip(pts, pts[1:]) for i in range(7)]
        if not near: return (0, 0, 0), 0.0
        q = min(near, key=lambda q: (q - Vector((x, y))).length); d = q - Vector((x, y)); return (d.x, d.y, -.35 * d.length), max(0.0, 1 - d.length / reach) ** .6

    def seen(s, x, y, z):
        ok = np.ones(len(x), bool)
        for t in np.arange(.35, 9, .3): ok &= s.at(s.Z, x + VIEW[0] * t, y + VIEW[1] * t) < z + .35 + VIEW[2] * t
        return ok

    def spots(s, n, rnd, low=.02, spill=0.0):
        """Places on the visible side: x, y, z, normal, heat, burn."""
        g = np.random.default_rng(rnd.randrange(1 << 30)); x, y = g.uniform(s.x0, s.x1, n), g.uniform(s.y0, s.y1, n); z = s.at(s.Z, x, y); ok = z > low
        if spill: ok |= (z <= low) & (s.at(kit._blur(kit._blur(s.Z)), x + g.uniform(-spill, spill, n), y + g.uniform(-spill, spill, n)) > .03)
        ok &= s.seen(x, y, z); return [(x[i], y[i], z[i], s.N[tuple(np.array([(y[i] - s.y0) / s.step, (x[i] - s.x0) / s.step]).astype(int))], float(s.at(s.heat, x[i], y[i])), float(s.at(s.burn, x[i], y[i]))) for i in np.where(ok)[0]]


def crust():
    """The ground of a mound: packed waste, and fire where the heat attribute says."""
    m = kit.texture("rubble", scale=.45, tint=(.27, .262, .25)); kit.weather(m, space="world", grime=.5, ash=.2, soot=.35)
    t = kit.Tree(m); p = kit.principled(m); at = t.node("NewGeometry", 0); heat = t.node("Attribute", 2, {"attribute_name": "heat"}); burn = t.node("Attribute", 2, {"attribute_name": "burn"})
    n, f = t.noise(at, 2.6), t.noise(at, 9.0); h = t.math("ADD", heat, t.mul(t.math("SUBTRACT", n, .5), .7))
    t.put(p.inputs["Base Color"], t.mix(t.mul(burn, .85), t.source(p.inputs["Base Color"]), t.mix(t.ramp(f, .4, .65), (.017, .014, .012, 1), (.062, .053, .045, 1))))
    edge = t.node("TexVoronoi", 0, {"feature": "DISTANCE_TO_EDGE"}, Vector=t.node("VectorMath", 0, {"operation": "ADD"}, _0=at, _1=t.node("VectorMath", 0, {"operation": "MULTIPLY"}, _0=t.node("TexNoise", 1, Vector=at, Scale=3.0), _1=(.30, .30, .30))), Scale=4.2)
    line = t.mul(t.ramp(edge, .13, .02), t.ramp(h, .22, .55)); core = t.mul(t.ramp(h, .48, .80), t.ramp(f, .30, .48)); on = t.mul(t.math("ADD", line, core, True), t.ramp(heat, .02, .15))
    warm = t.mul(t.mul(t.ramp(h, .02, .50), t.ramp(t.noise(at, 5.0), .34, .62)), .30)
    t.put(p.inputs["Emission Color"], t.mix(t.ramp(h, .45, .8), t.mix(t.ramp(h, .2, .5), (.42, .045, .004, 1), (1.0, .24, .022, 1)), (1.0, .56, .14, 1))); t.put(p.inputs["Emission Strength"], t.math("MAXIMUM", on, warm)); return m


def coal():
    m = kit.paint("coal", (.02, .018, .017), vary=0); t = kit.Tree(m); p = kit.principled(m); at = t.node("NewGeometry", 0)
    t.put(p.inputs["Emission Color"], t.mix(t.ramp(t.noise(at, 7.0), .45, .65), (.9, .15, .012, 1), (1.0, .42, .07, 1))); t.put(p.inputs["Emission Strength"], t.ramp(t.noise(at, 16.0), .50, .60))
    return kit.dent(kit.ball(.10, squash=(1.3, 1, .7), mat=m), .05, 11, 6)


def shroud(m, at, size, turn, seed, mat):
    """Plastic thrown over a mound, stretched between what sticks out."""
    top = s = m.Z.copy()
    for _ in range(10): s = np.maximum(kit._blur(s), s - .03)
    c, si = math.cos(turn), math.sin(turn)
    def fn(u, v):
        a, b = (u - .5) * size[0] * (1 + .15 * kit.noise3(v * 5, seed)), (v - .5) * size[1] * (1 + .15 * kit.noise3(u * 5, seed + 9)); x, y = at[0] + a * c - b * si, at[1] + a * si + b * c
        edge = min(u, v, 1 - u, 1 - v); w = kit.noise3(a * 1.1 + seed, b * 4.5, seed) * .5 + .6 * abs(kit.noise3(a * 2.6 + b + seed, b * 2.6 - a, seed)) + .25 * kit.noise3(a * 8, b * 8, seed)
        return x, y, float(m.at(s, x, y)) + .05 + .17 * w * min(1, edge * 6 + .35)
    return kit.grid(fn, 70, 70, .004, mat, 60, "shroud")


def smoke(objs, rnd, lo=.4, hi=.85):
    """Years beside a fire: soot on everything that lies there."""
    for o in objs:
        if "soot" not in o: o["soot"] = rnd.uniform(lo, hi)
    return objs


def soften(k):
    """Weaker creases for heaps, where every piece lies in the shade of another."""
    for m in {s for me in STOCK.values() for s in me.materials if s} | {m for v in materials().values() for m in (v if isinstance(v, list) else v.materials if isinstance(v, bpy.types.Mesh) else [v])}: m["ao"], m["gb"] = k, 0


def enamel(rnd, name):
    v = rnd.uniform(.52, .80); c = rnd.choice(((1, 1, 1), (1, 1, 1), (1, .98, .9), (.66, .70, .54), (.86, .72, .48), (.62, .70, .74), (.72, .62, .56))) if name.startswith(("fridge", "gutted", "washer", "stove")) else {"tub": (.60, .57, .52), "mattress": (.66, .58, .46), "office": (.46, .42, .38)}.get(name, (1, 1, 1)); return tuple(v * x for x in c)


def dress(m, stuff, seed, big=6, mid=60, small=900, long=12, shrouds=1, coals=1.0, char=0.0, mats=None):
    """The whole heap as objects."""
    rnd = random.Random(seed); B, M, S, L = stuff; out = [m.body(mats["crust"])]; taken = []
    def free(x, y, r):
        if any((x - a) ** 2 + (y - b) ** 2 < (r + q) ** 2 for a, b, q in taken): return False
        taken.append((x, y, r)); return True
    def spin(name, up=.35):
        if rnd.random() < up: return rnd.gauss(0, .22), rnd.gauss(0, .22)
        return rnd.choice([math.pi / 2, -math.pi / 2, math.pi]) + rnd.gauss(0, .3), rnd.gauss(0, .35)
    lean = lambda n, k: Vector(n) * k + Vector((0, 0, 1 - k))
    for i in range(shrouds):
        for x, y, z, n, h, b in m.spots(60, rnd, .5):
            if b < .5 and max(float(m.at(m.heat, x + 1.3 * math.cos(a), y + 1.3 * math.sin(a))) for a in range(7)) < .05 and free(x, y, 1.0):
                out.append(shroud(m, (x, y), (rnd.uniform(1.8, 3.2), rnd.uniform(1.5, 2.6)), rnd.uniform(0, 3), seed + i, mats["tarps"][rnd.randrange(len(mats["tarps"]))])); break
    k = 0
    for x, y, z, n, h, b in m.spots(big * 60, rnd, .25):
        if k >= big: break
        if h > .35: continue
        me = rnd.choice(B)
        if free(x, y, .62):
            out.append(lay(me, (x, y, z), lean(n, .7), rnd.uniform(0, 6.28), spin(me.name, .45), rnd.uniform(.92, 1.05), rnd.uniform(.12, .42), enamel(rnd, me.name), max(char, b) * rnd.uniform(.5, 1.1))); scorch(out[-1], *m.fire(x, y)); out[-1]["soot"] = rnd.uniform(.25, .6); k += 1
    k = 0
    for x, y, z, n, h, b in m.spots(mid * 25, rnd, .05):
        if k >= mid: break
        if h > .25: continue
        me = rnd.choice(M); black = me.name.startswith("bag")
        if free(x, y, .20 if black else .24):
            tint = rnd.choice([(.34, .34, .36), (.30, .30, .32), (.40, .38, .37), (.80, .77, .70), (.40, .50, .64), (.36, .44, .34)]) if black else (rnd.uniform(.46, .74),) * 3
            if me.name in ("sack", "sack_blue", "cement", "chair_a"): tint = tuple(a * b for a, b in zip(tint, (.50, .47, .41)))
            out.append(lay(me, (x, y, z), lean(n, .8), rnd.uniform(0, 6.28), spin(me.name, .85 if black else .35), rnd.uniform(.85, 1.15), rnd.uniform(.1, .4), tint, max(char, b) * rnd.uniform(.4, 1.1))); scorch(out[-1], *m.fire(x, y, 1.8)); out[-1]["soot"] = rnd.uniform(.35, .75); k += 1
    for x, y, z, n, h, b in m.spots(long * 4, rnd, .3)[:long]:
        me = rnd.choice(L); out.append(lay(me, (x, y, z), lean(n, .9), rnd.uniform(0, 6.28), (rnd.gauss(0, .25) + (math.pi / 2 if me.name in ("pole", "sheet_a", "sheet_b") else 0), rnd.gauss(0, .28)), rnd.uniform(.7, 1.1), rnd.uniform(.15, .5), (rnd.uniform(.48, .8),) * 3, max(char, b))); scorch(out[-1], *m.fire(x, y, 1.5))
    for x, y, z, n, h, b in m.spots(small, rnd, .02, .35):
        if h > .55 or rnd.random() < h * 2.2: continue
        me = rnd.choice(S); j = [n[i] + rnd.gauss(0, .3) for i in range(3)]
        out.append(lay(me, (x, y, z + .02), j, rnd.uniform(0, 6.28), (rnd.gauss(0, .35), rnd.gauss(0, .35)), rnd.uniform(.6, 1.35), rnd.uniform(-.05, .3), tuple(.76 * v for v in ink(rnd)), max(char, b * 1.15) * rnd.uniform(.5, 1.2))); scorch(out[-1], *m.fire(x, y, 1.3))
    for x, y, z, n, h, b in m.spots(int(small * .6 * coals), rnd, .02):
        if h > .12 and rnd.random() < .3 + h: out.append(lay(mats["coal"], (x, y, z), n, rnd.uniform(0, 6.28), (rnd.random() * 3, 0), rnd.uniform(.4, 1.3), .25))
    return smoke(out, rnd)


def tarps():
    out = [kit.paint("shroud_black", rgb("#3b3c3f"), vary=.05), kit.paint("shroud_black2", rgb("#46474a"), vary=.05), kit.paint("shroud_blue", rgb("#3c4f60"), vary=.1)]
    for i, m in enumerate(out): kit.weather(m, space="world", dust=.18, ash=.12, grime=.4, seed=i); m["soiled"] = 1
    return out


def sheet(name, **k): return kit.Sheet(f"art/props/{name}", saturation=.9, **k)


@functools.cache
def materials(): return {"crust": crust(), "crack": crack(), "tarps": tarps(), "coal": stock("coal", coal, None, 400)}


def wipe(objs):
    for o in objs: bpy.data.objects.remove(o)


# Peaks and seams in Blender metres: the viewer stands at +x, -y.
HEAPS = {
    "heap_1": dict(peaks=[(0, 0, 2.1, 1.8, 1.7), (-.8, .5, 1.3, 1.1, 1.3)], seams=[], big=3, mid=26, small=700, long=4, shrouds=0),
    "heap_2": dict(peaks=[(.2, 0, 2.4, 2.1, 1.9), (-1.0, .6, 1.5, 1.4, 1.7)], seams=[([(1.7, -.5), (1.0, -1.1), (.3, -1.5)], .30)], big=4, mid=34, small=1000, long=6, shrouds=1),
    "heap_3": dict(peaks=[(0, .2, 3.1, 2.6, 2.6), (1.4, -.6, 1.7, 1.6, 1.3)], seams=[([(2.0, -.6), (1.4, -1.3), (.8, -1.4), (.1, -1.9)], .42), ([(1.4, -1.2), (.8, -.4)], .3)], big=6, mid=50, small=1500, long=8, shrouds=1),
    "heap_4": dict(peaks=[(-.4, .4, 3.3, 3.2, 3.3), (1.3, -1.2, 2.3, 2.2, 1.8)], seams=[([(2.6, -.4), (2.0, -1.4), (1.5, -1.8), (.5, -2.5), (-.4, -2.6)], .45), ([(1.9, -1.4), (1.0, -.5), (.6, .2)], .34)], big=8, mid=64, small=2000, long=12, shrouds=2),
    "heap_5": dict(peaks=[(1.6, .2, 2.7, 2.7, 3.0), (-2.0, -.1, 2.3, 2.5, 2.2)], seams=[([(-2.2, -1.5), (-1.4, -2.0), (-.6, -2.0)], .30)], big=9, mid=66, small=2000, long=12, shrouds=2),
    "heap_9": dict(peaks=[(0, 0, 2.1, 1.8, 1.55), (.8, .4, 1.3, 1.1, 1.25)], seams=[], big=3, mid=26, small=700, long=5, shrouds=1),
    "heap_10": dict(peaks=[(-.2, 0, 2.4, 2.1, 1.75), (1.0, .5, 1.5, 1.4, 1.6)], seams=[([(-1.6, -.9), (-.8, -1.3), (.1, -1.5)], .30)], big=5, mid=32, small=1000, long=6, shrouds=0),
    "heap_11": dict(peaks=[(-1.5, .1, 2.7, 2.7, 2.7), (2.0, 0, 2.4, 2.6, 2.5)], seams=[([(1.0, -2.0), (2.0, -1.9), (2.8, -1.4)], .30)], big=10, mid=66, small=2000, long=12, shrouds=1),
}


HILLS = {
    "heap_6": dict(peaks=[(-.4, .3, 4.3, 4.1, 4.3), (1.8, -1.4, 2.9, 2.8, 2.3)], seams=[([(3.4, -.6), (2.7, -2.0), (1.9, -2.6), (.6, -3.3), (-.6, -3.4)], .50), ([(2.4, -2.0), (1.4, -1.2), (.8, -.6), (.2, -.4)], .42), ([(.4, -1.0), (1.2, -.2)], .5)], big=11, mid=90, small=3000, long=18, shrouds=2),
    "heap_7": dict(peaks=[(-1.6, .2, 3.5, 3.7, 4.5), (2.0, -.2, 3.1, 3.3, 3.3)], seams=[], big=16, mid=110, small=3000, long=22, shrouds=3),
    "heap_8": dict(peaks=[(0, .4, 5.7, 5.2, 6.0), (2.6, -1.8, 3.4, 3.4, 3.2), (-3.0, -1.4, 2.9, 3.0, 2.8)], seams=[([(4.7, -1.2), (3.8, -2.6), (3.0, -3.5), (1.6, -4.0)], .55), ([(-3.6, -3.0), (-2.4, -3.4), (-1.0, -3.9), (.2, -4.2)], .48), ([(3.2, -2.6), (2.2, -1.6), (1.4, -1.0), (.5, -.3)], .45), ([(-.2, -.6), (.9, -.1)], .6)], big=18, mid=150, small=4600, long=26, shrouds=3),
    "heap_12": dict(peaks=[(1.7, .1, 3.4, 3.7, 4.3), (-2.0, 0, 3.2, 3.4, 3.5)], seams=[], big=17, mid=110, small=3000, long=22, shrouds=2),
}
RIDGES = {
    "heap_wall_1": dict(peaks=[(-4.6, .1, 3.6, 2.9, 4.6), (.2, 0, 3.9, 3.0, 5.8), (4.8, .2, 3.5, 2.8, 4.8)], seams=[([(-5.2, -1.5), (-4.0, -2.0), (-2.6, -1.8), (-1.4, -2.1), (-.2, -1.9)], .48), ([(-2.6, -1.8), (-1.8, -.9), (-1.0, -.4)], .4)], big=16, mid=110, small=3600, long=26, shrouds=3),
    "heap_wall_2": dict(peaks=[(-5.0, 0, 3.4, 2.9, 5.2), (-1.4, .1, 3.4, 3.1, 6.6), (2.4, -.1, 3.3, 3.0, 5.4), (5.4, .1, 3.0, 2.8, 5.6)], seams=[], big=20, mid=130, small=3600, long=30, shrouds=4),
    "heap_wall_3": dict(peaks=[(0, 4.6, 2.9, 3.6, 4.7), (0, -.2, 3.0, 3.9, 5.8), (-.2, -4.8, 2.8, 3.5, 4.6)], seams=[([(1.8, -5.0), (2.0, -3.8), (1.7, -2.6), (2.1, -1.2), (1.9, .2)], .48), ([(1.8, -2.6), (.9, -1.8), (.4, -1.0)], .4)], big=16, mid=110, small=3600, long=26, shrouds=3),
    "heap_wall_4": dict(peaks=[(0, 5.0, 2.9, 3.4, 5.4), (-.1, 1.4, 3.1, 3.4, 6.6), (.1, -2.4, 3.0, 3.3, 5.6), (-.1, -5.4, 2.8, 3.0, 5.2)], seams=[], big=20, mid=130, small=3600, long=30, shrouds=4),
}


def girth(objs):
    """Game x and y that the things reach between knee and head, and the top: what `blocks` and `tall` are written from."""
    pts = []
    for o in objs:
        if o.type != "MESH" or len(o.data.vertices) > 200000: continue
        co = np.empty(len(o.data.vertices) * 3, "f"); o.data.vertices.foreach_get("co", co); m = np.array(o.matrix_world); pts.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
    v = np.concatenate(pts) if pts else np.zeros((1, 3)); k = v[(v[:, 2] > .3) & (v[:, 2] < 1.9)]; k = k if len(k) else v
    return "x %.2f %.2f y %.2f %.2f top %.2f" % (k[:, 0].min(), k[:, 0].max(), -k[:, 1].max(), -k[:, 1].min(), v[:, 2].max())


def draw(name, table, only, build):
    """Draws a table of things into one sheet. What fails is reported and left out."""
    s = sheet(name) if not only else kit.Sheet(f".build/look/{name}_part", saturation=.9); before = set(bpy.data.objects)
    for id in table:
        if only and id not in only: continue
        try: objs, turn = build(id, table[id]); s.still(id, objs, turn); print("DONE", id, len(objs), girth(objs), flush=True)
        except Exception: print("FAILED", id); traceback.print_exc(); sys.stdout.flush()
        wipe([o for o in bpy.data.objects if o not in before])
        for me in [m for m in bpy.data.meshes if not m.users]: bpy.data.meshes.remove(me)
    s.save()


def mounds(name, table, seed, only):
    stuff, mats = load_stock(), materials(); names = list(table); soften(.62)
    def build(id, h):
        h = dict(h); i = names.index(id); m = Mound(h.pop("peaks"), h.pop("seams"), seed=seed + i * 17); return dress(m, stuff, seed + 90 + i, mats=mats, **h), 0
    draw(name, table, only, build)


def heaps(*only): mounds("cinder_heaps", HEAPS, 11, only)
def hills(*only): mounds("cinder_hills", HILLS, 311, only)
def ridges(*only): mounds("cinder_ridges", RIDGES, 611, only)



# ---------------------------------------------------------------- machines and works

def source(id, size=None, rot=(0, 0, 0), faces=60000, k=None, **dirt):
    """A single model at real size, dirty, standing on its foot."""
    o = raw(id); thin(o, faces); lo, hi = span(o.data); kit.place(o, scale=k or size / float((hi - lo).max())); kit.place(o, rot=rot); kit.place(o); kit.weather(o, space="world", **dirt); return o


def spill(at, r, n, seed, stuff, char=0.0, big=0):
    """Loose rubbish lying flat around a point, as light as the ground it lies on."""
    rnd, pale = random.Random(seed), random.Random(seed + 7000); out = []; B, M, S, L = stuff
    for i in range(n):
        a, d = rnd.uniform(0, 6.283), r * rnd.random() ** .6; me = rnd.choice(M if i < big else S)
        out.append(lay(me, (at[0] + d * math.cos(a), at[1] + d * math.sin(a), (at[2] if len(at) > 2 else 0) + .005), (rnd.gauss(0, .06), rnd.gauss(0, .06), 1), rnd.uniform(0, 6.28), (rnd.gauss(0, .12), rnd.gauss(0, .12)) if i >= big else (rnd.choice([0, math.pi / 2]) + rnd.gauss(0, .1), 0),
                       rnd.uniform(.6, 1.2), .12 if i < big else .03, tuple(min(1.0, 1.35 * v) for v in max(ink(rnd), ink(pale), key=sum)) if i >= big else (rnd.uniform(.6, .95),) * 3, char * rnd.uniform(.5, 1.2)))
    return smoke(out, rnd, .04, .22)


def soil(objs, **amounts):
    """Weathers each material once, whoever uses it first."""
    for m in {s.material for o in objs for s in o.material_slots if s.material}:
        if not m.get("soiled") and not m.name.startswith(("window", "hole")): m["soiled"] = 1; kit.weather(m, space="world", **amounts)


def pane():
    """Greasy glass with a lamp somewhere behind it."""
    m = kit.paint("window", rgb("#3a3226"), vary=0); t = kit.Tree(m); p = kit.principled(m); at = t.node("NewGeometry", 0); far = t.noise(at, 1.7); dirt = t.mul(t.ramp(t.noise(at, 11.0), .34, .60), t.ramp(t.noise(t.node("Mapping", Vector=at, Scale=(1, 1, .12)), 17.0), .28, .52))
    t.put(p.inputs["Emission Color"], t.mix(t.ramp(far, .35, .65), (.80, .22, .035, 1), (1.0, .50, .15, 1))); t.put(p.inputs["Emission Strength"], t.mul(t.math("ADD", t.mul(t.ramp(far, .30, .68), .55), .25), t.math("ADD", t.mul(dirt, .75), .25))); return m


@functools.cache
def metals():
    M = dict(rust=kit.texture("rusty_metal_03", tint=(.62, .50, .44)), red=kit.texture("rusty_painted_metal", tint=(.62, .64, .66)), steel=kit.paint("grey_steel", rgb("#626a6a"), metal=.3, vary=.25), zinc=kit.texture("rusty_metal_sheet", tint=(.75, .78, .80)), plate=kit.texture("metal_plate_02", tint=(.6, .6, .6)),
                dark=kit.paint("iron", rgb("#3c3a38"), metal=1), brick=kit.texture("factory_brick", scale=.5, tint=(.62, .55, .52)), concrete=kit.texture("dirty_concrete", scale=.5, tint=(.62, .60, .57)), board=kit.texture("weathered_planks", scale=.7, tint=(.75, .72, .68)),
                yellow=kit.paint("yellow", rgb("#a5822f"), vary=.25), window=pane(), black=kit.paint("hole", (.012, .011, .010), vary=0))
    for k, m in M.items():
        if k not in ("window", "black"): m["soiled"] = 1; kit.weather(m, space="world", grime=.45, ash=.35, **({"streaks": .45} if k in ("concrete", "zinc", "steel", "yellow") else {}), **({"rust": .52 if k in ("steel", "yellow") else .3} if k in ("steel", "zinc", "plate", "yellow", "dark") else {}), **({"wear": .6, "soot": .45} if k in ("steel", "yellow") else {}))
    return M


def furnace_light(name, scale=3.0):
    """A bed of fire seen through a door."""
    m = kit.paint(name, (.02, .015, .012), vary=0); t = kit.Tree(m); p = kit.principled(m); at = t.node("NewGeometry", 0); n = t.noise(at, scale)
    t.put(p.inputs["Emission Color"], t.mix(t.ramp(n, .35, .7), (.95, .18, .015, 1), (1.0, .58, .15, 1))); t.put(p.inputs["Emission Strength"], t.ramp(t.noise(at, scale * 3), .30, .48)); return m


def truss(a, b, w, h, mat, bays=8, r=.035):
    """A box girder of tubes from a to b."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); side = d.cross(Vector((0, 0, 1))).normalized() * w / 2; up = side.cross(d).normalized() * h; up = up if up.z > 0 else -up; made = []
    rails = [(side, up * 0), (-side, up * 0), (side, up), (-side, up)]
    made += [kit.pipe([a + u + v, b + u + v], r, mat, False) for u, v in rails]
    for i in range(bays + 1):
        p = a.lerp(b, i / bays); made += [kit.pipe([p + side, p + side + up, p - side + up, p - side, p + side], r * .6, mat, False)]
        if i < bays:
            q = a.lerp(b, (i + 1) / bays); x, y = (0, 1) if i % 2 else (1, 0)
            made += [kit.pipe([p + e + up * x, q + e + up * y], r * .55, mat, False) for e in (side, -side)] + [kit.pipe([p + side * (1 - 2 * x), q - side * (1 - 2 * x)], r * .5, mat, False)]
    return made


def excavator(stuff, M):
    o = source("94025849", 9.4, (0, 0, -90), rust=.45, grime=.6, soot=.35, ash=.35, dust=.2, streaks=.4)
    return [o, *spill((2.0, -2.2), 2.4, 70, 1, stuff, .5, 6), *spill((-2.5, -1.6), 1.6, 40, 2, stuff, .3, 2)]


def track(length, height, width, y, M, shoe=.17):
    """A crawler track as a loop of steel shoes over rollers, along x."""
    r = height / 2; flat = length - height; loop = 2 * flat + 2 * math.pi * r; out = []; n = round(loop / shoe)
    for i in range(n):
        d = loop * i / n
        if d < flat: x, z, a = -flat / 2 + d, 0, 0
        elif d < flat + math.pi * r: t = (d - flat) / r; x, z, a = flat / 2 + r * math.sin(t), r - r * math.cos(t), -t
        elif d < 2 * flat + math.pi * r: x, z, a = flat / 2 - (d - flat - math.pi * r), height, math.pi
        else: t = (d - 2 * flat - math.pi * r) / r; x, z, a = -flat / 2 - r * math.sin(t), r + r * math.cos(t), math.pi - t
        for size, up in (((shoe * .92, width, .045), .0), ((.035, width * .98, .07), -.05)): o = kit.box(size, (0, 0, up), mat=M["rust"], bevel=.004); o.matrix_world = Matrix.Translation((x, y, z + .05)) @ Matrix.Rotation(a, 4, "Y"); out.append(o)
    side = -1 if y < 0 else 1; out += [kit.cyl(r - .10, width * .6, (sx * flat / 2, y + width * .3, r + .05), (90, 0, 0), mat=M["dark"]) for sx in (-1, 1)] + [kit.cyl(.13, width * .7, (x, y + width * .35, .22), (90, 0, 0), seg=14, mat=M["dark"]) for x in np.linspace(-flat / 2 + .35, flat / 2 - .35, 5)]
    return out + [kit.box((flat, width * .35, .22), (0, y, r - .06), mat=M["steel"]), kit.cyl(.12, .05, (flat / 2, y + side * (width * .3 + .03), r + .05), (90, 0, 0), mat=M["yellow"])]


def bulldozer(stuff, M):
    """It stopped with its blade in the heap. Faces x."""
    y, dk, st, ru = M["yellow"], M["dark"], M["steel"], M["rust"]; out = track(3.5, .95, .52, -.95, M) + track(3.5, .95, .52, .95, M)
    out += [kit.box((3.1, 1.25, .55), (0, 0, .42), bevel=.03, mat=dk), kit.box((1.75, 1.08, .88), (.82, 0, .95), bevel=.06, mat=y), kit.box((.06, .92, .72), (1.71, 0, 1.0), mat=dk), *[kit.box((.03, .88, .025), (1.745, 0, z), mat=ru) for z in np.arange(1.05, 1.7, .085)], *[kit.box((.8, .02, .05), (.75, -.55, z), mat=dk) for z in np.arange(1.2, 1.7, .09)]]
    out += [kit.pipe([(.65, -.25, 1.8), (.65, -.25, 2.55), (.58, -.25, 2.66)], .055, ru), kit.cyl(.10, .42, (.65, -.25, 1.95), mat=ru), kit.cyl(.12, .22, (1.15, .2, 1.82), mat=dk), kit.box((1.35, 1.5, .10), (-.72, 0, .95), mat=ru)]
    out += [kit.box((.07, .07, 1.45), (x, yy, 1.0), mat=y) for x in (-1.32, -.10) for yy in (-.70, .70)] + [kit.box((1.5, 1.65, .09), (-.71, 0, 2.42), (0, 1.5, 0), bevel=.03, mat=y), kit.box((1.22, .05, .55), (-.71, -.70, 1.0), mat=y), kit.box((.05, 1.35, .55), (-.10, 0, 1.0), mat=y), kit.box((.05, 1.35, .75), (-.10, 0, 1.58), mat=kit.paint("windscreen", rgb("#4a5456"), alpha=.55)), kit.box((.5, .5, .12), (-.85, 0, 1.35), mat=dk), kit.box((.12, .5, .5), (-1.08, 0, 1.45), (0, -8, 0), mat=dk), *[kit.pipe([(-.35, yy, 1.1), (-.30, yy, 1.62)], .015, dk, False) for yy in (-.2, 0, .2)]]
    out += [kit.grid(lambda u, v: (2.55 + .22 * (2 * v - .8) ** 2 - .10 * v, (u - .5) * 3.1, .06 + v * 1.12), 16, 12, .05, st, 60), kit.box((.12, 3.14, .16), (2.68, 0, .02), mat=ru)] + [kit.box((2.6, .13, .20), (1.35, sy * 1.36, .42), mat=y) for sy in (-1, 1)] + [kit.pipe([(1.4, sy * .62, 1.25), (2.5, sy * .72, .72)], .045, st, False) for sy in (-1, 1)] + [kit.pipe([(1.0, sy * .62, 1.45), (1.7, sy * .64, 1.1)], .075, y, False) for sy in (-1, 1)]
    out += [kit.box((.5, 1.2, .16), (-1.95, 0, .72), mat=y)] + [kit.prism([(0, 0), (.16, 0), (.10, -.72), (-.02, -.78)], .09, (-2.1, yy + .045, .85), (90, 0, 0), mat=ru) for yy in (-.45, 0, .45)] + [kit.ball(.07, (1.45, sy * .42, 1.88), mat=dk) for sy in (-1, 1)]
    soil(out, rust=.4, grime=.5, ash=.45); heap = Mound([(3.5, 0, 1.0, 1.8, .95)], seed=71, lumps=.12); out.append(heap.body(MATS["crust"])); rnd = random.Random(8)
    for x, yy, z, n, h, b in heap.spots(460, rnd, .02, .3): out.append(lay(rnd.choice(stuff[2] if rnd.random() < .85 else stuff[1]), (x, yy, z), n, rnd.uniform(0, 6), (rnd.gauss(0, .3), rnd.gauss(0, .3)), rnd.uniform(.6, 1.2), .1, ink(rnd), .35))
    return out + spill((0, -2.0), 1.4, 30, 5, stuff, .2, 1)


def conveyor(stuff, M):
    """A stacker that lifts rubbish from a hopper and drops it from 4.6 m. Along x."""
    st, ru, dk = M["steel"], M["rust"], M["dark"]; a, b = Vector((-5.0, 0, .75)), Vector((5.6, 0, 4.5)); d = (b - a).normalized(); ang = math.degrees(math.atan2(d.z, d.x)); out = truss(a, b, 1.1, .7, st, 11, .045)
    n = Vector((-d.z, 0, d.x)); belt = kit.grid(lambda u, v: tuple(a.lerp(b, u) + n * (.80 + .10 * (2 * v - 1) ** 2) + Vector((0, (v - .5) * .9, 0))), 60, 8, .02, kit.paint("belt", rgb("#39383a"), vary=.3), 180); out.append(belt)
    out += [kit.cyl(.05, 1.0, tuple(a.lerp(b, i / 16) + n * .72 + Vector((0, .5, 0))), (90, 0, 0), seg=10, mat=dk) for i in range(17)]
    for p, r in ((a, .24), (b, .28)): out.append(kit.cyl(r, 1.06, tuple(p + n * .60 + Vector((0, .53, 0))), (90, 0, 0), mat=ru))
    out += [kit.box((1.5, .06, .55), tuple(a.lerp(b, .93) + Vector((0, s * .62, .72))), (0, -ang, 0), mat=M["yellow"]) for s in (-1, 1)]
    out += [kit.prism([(-.9, -.9), (.9, -.9), (.7, .9), (-.7, .9)], .06, (-4.6, s * .72, 1.5), (90 + s * 18, 0, 0), mat=ru) for s in (-1, 1)] + [kit.box((.06, 1.5, 1.4), (-5.55, 0, .9), (0, -14, 0), mat=ru)]
    for x, zt in ((-1.2, 2.05), (4.0, 3.9)):
        out += [kit.pipe([(x + dx, s * .9, 0), (x + dx * .3, s * .56, zt)], .07, st, False) for s in (-1, 1) for dx in (-.35, .35)] + [kit.pipe([(x, -.75, zt * .45), (x, .75, zt * .45)], .045, st, False), kit.box((1.1, .3, .12), (x, -.9, 0), mat=ru), kit.box((1.1, .3, .12), (x, .9, 0), mat=ru)]
        out += [kit.pipe([(x, -.9 + .1, .1), (x, .56, zt)], .03, st, False), kit.pipe([(x, .9 - .1, .1), (x, -.56, zt)], .03, st, False)]
    out += [kit.box((.9, .5, .7), (-3.4, -.95, .35), mat=M["yellow"]), kit.cyl(.2, .5, (-3.4, -1.0, 1.05), (90, 0, 0), mat=dk), kit.pipe([(-3.4, -1.1, .7), (-2.8, -1.3, .1), (-1.2, -1.2, .03), (.4, -1.5, .02)], .03, dk), kit.box((.5, .22, .8), (-.6, -1.05, .9), mat=M["steel"]), kit.box((.06, .03, .06), (-.7, -1.18, 1.45), mat=kit.paint("ready", rgb("#ff5030"), glow=1))]
    soil(out, rust=.35, grime=.45, ash=.35, streaks=.5); rnd = random.Random(3)
    for i in range(130):
        t = rnd.random(); q = a.lerp(b, t) + n * .84 + Vector((0, rnd.gauss(0, .2), 0)); me = rnd.choice(stuff[2] if i > 16 else stuff[1]); out.append(lay(me, q, n, rnd.uniform(0, 6), (rnd.gauss(0, .5), rnd.gauss(0, .5)), rnd.uniform(.5, .95), .05, ink(rnd) if i > 16 else (.6,) * 3, .15))
    pile = Mound([(6.3, 0, 1.5, 1.5, 1.2)], seed=31, lumps=.15); out.append(pile.body(MATS["crust"])); hop = Mound([(-4.9, 0, .8, .8, .7)], seed=33, lumps=.1)
    for x, y, z, m, h, b_ in pile.spots(520, rnd, .02, .3): me = rnd.choice(stuff[2] if rnd.random() < .9 else stuff[1]); out.append(lay(me, (x, y, z), m, rnd.uniform(0, 6), (rnd.gauss(0, .4), rnd.gauss(0, .4)), rnd.uniform(.6, 1.2), .1, ink(rnd), .2))
    for x, y, z, m, h, b_ in hop.spots(200, rnd, .1): out.append(lay(rnd.choice(stuff[2]), (x, y, z + 1.3), m, rnd.uniform(0, 6), (rnd.gauss(0, .4), rnd.gauss(0, .4)), rnd.uniform(.6, 1.2), .1, ink(rnd), .1))
    return out + spill((-4.5, -1.4), 1.5, 50, 7, stuff, .1, 3)


def chimney(stuff, M):
    """A stack that has not gone cold: 14 m of brick in iron hoops."""
    H = 13.2; r = lambda z: 1.15 - .36 * z / H; prof = [(r(z), z) for z in np.linspace(0, H, 40)] + [(r(H) + .10, H + .02), (r(H) + .10, H + .42), (r(H) - .18, H + .42), (r(H) - .18, H - 1)]
    stack = kit.lathe(prof, (0, 0, .9), seg=56, mat=kit.texture("factory_brick", scale=.5, tint=(.62, .55, .52))); kit.dent(stack, .03, 1.5, 4)
    out = [stack, kit.box((3.0, 3.0, .7), bevel=.05, mat=M["concrete"]), kit.box((2.6, 2.6, .25), (0, 0, .7), bevel=.04, mat=M["concrete"])]
    out += [kit.lathe([(r(z) + .035, z - .07), (r(z) + .05, z - .06), (r(z) + .05, z + .06), (r(z) + .035, z + .07)], (0, 0, .9), seg=56, mat=M["rust"]) for z in np.arange(1.2, H, 1.15)]
    lx = lambda z, off: (r(max(z - .9, 0)) + off) * math.cos(-.5); ly = lambda z, off: (r(max(z - .9, 0)) + off) * math.sin(-.5); side = Vector((math.sin(.5), math.cos(.5), 0)) * .22
    for sg in (-1, 1): out.append(kit.pipe([Vector((lx(z, .2), ly(z, .2), z)) + side * sg for z in np.linspace(1.6, H + 1.6, 14)], .022, M["dark"], False))
    out += [kit.pipe([Vector((lx(z, .2), ly(z, .2), z)) - side, Vector((lx(z, .2), ly(z, .2), z)) + side], .014, M["dark"], False) for z in np.arange(1.7, H + 1.5, .3)]
    out += [kit.pipe([Vector((lx(z, .62), ly(z, .62), z)) * 1 + side * 1.6 * math.sin(t) - Vector((math.cos(-.5), math.sin(-.5), 0)) * .34 * (1 - math.cos(t)) for t in np.linspace(-1.7, 1.7, 7)], .012, M["dark"]) for z in np.arange(3.4, H + 1.3, .9)]
    ring = [(1.15 * math.cos(a), 1.15 * math.sin(a), 9.6) for a in np.linspace(0, 2 * math.pi, 25)]; out += [kit.lathe([(.84, 9.55), (1.45, 9.55), (1.45, 9.60), (.84, 9.60)], seg=40, mat=M["plate"])] + [kit.pipe([(1.42 * math.cos(a), 1.42 * math.sin(a), h) for a in np.linspace(0, 2 * math.pi, 33)], .016, M["dark"], False) for h in (10.1, 10.6)]
    out += [kit.pipe([(1.42 * math.cos(a), 1.42 * math.sin(a), 9.58), (1.42 * math.cos(a), 1.42 * math.sin(a), 10.6)], .014, M["dark"], False) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]
    out += [kit.box((.12, .9, 1.1), (1.06, .35, .95), mat=M["rust"]), kit.box((.05, .6, .06), (1.13, .35, 1.25), mat=furnace_light("grate", 5)), kit.ball(.10, (lx(H + 1.4, .1), ly(H + 1.4, .1), H + 1.55), mat=kit.paint("beacon", rgb("#ff2c18"), glow=1))]
    soil(out, rust=.25, streaks=.5, grime=.5, ash=.25); t = None
    for m in {s.material for s in stack.material_slots}:
        t = kit.Tree(m); p = kit.principled(m); at = t.node("NewGeometry", 0); z = t.xyz(at, 2)
        t.put(p.inputs["Base Color"], t.mix(t.mul(t.ramp(t.math("ADD", z, t.mul(t.noise(at, .9), 4.0)), 11.5, 15.5), .92), t.source(p.inputs["Base Color"]), (.013, .012, .012, 1)))
    return out + spill((1.0, -1.7), 1.6, 60, 17, stuff, .6, 4) + spill((1.9, .5), 1.2, 30, 18, stuff, .6, 1)


def wall(w, h, at, turn, mat, seed=0, sheets=None):
    """A wall of corrugated sheets that do not quite match, w along its own x."""
    out, x, k = [], -w / 2, 0; rnd = random.Random(seed)
    while x < w / 2 - .05:
        s = min(rnd.uniform(.85, 1.05), w / 2 - x); m = mat if not isinstance(mat, list) else rnd.choice(mat); c = Matrix.Rotation(math.radians(turn), 3, "Z") @ Vector((x + s / 2, -.012 * (k % 2), rnd.uniform(-.04, .05)))
        out.append(kit.corrugated(s + .06, h * rnd.uniform(.97, 1.02), tuple(Vector(at) + c), (0, rnd.gauss(0, .5), turn), dents=.035, seed=seed + k * 3.7, mat=m)); x += s; k += 1
    return out


def incinerator(stuff, M):
    """The burner house, still lit: brick mouth to the left-down side, stack behind."""
    zi = [M["zinc"], M["zinc"], M["rust"], M["red"], M["steel"]]; W, D, H = 6.8, 4.8, 4.2; out = [kit.box((W + .3, D + .3, .35), bevel=.04, mat=M["concrete"])]
    out += wall(W, H - .3, (0, -D / 2, .3), 0, zi, 5) + wall(D, H - .3, (W / 2, 0, .3), 90, zi, 6) + [kit.box((W - .1, D - .1, H - .4), (0, 0, .3), bevel=0, mat=M["black"])]
    out += [kit.grid(lambda u, v, s=s: ((u - .5) * (W + .5) + .01, s * (.02 + v * (D / 2 + .2)), H + 1.0 - v * 1.0 + .012 * math.sin(u * W * 82)), 420, 6, .004, M["zinc"] if s < 0 else M["rust"], 180) for s in (-1, 1)]
    out += [kit.prism([(-D / 2, 0), (D / 2, 0), (0, 1.0)], .05, (W / 2 + .02, 0, H - .02), (90, 0, 90), mat=M["rust"]), kit.box((W + .4, .3, .12), (0, 0, H + .98), mat=M["rust"])]
    out += [kit.box((2.6, .7, 2.9), (1.0, -D / 2 - .25, 0), bevel=.03, mat=M["brick"]), kit.prism([(-.75, 0), (.75, 0), (.75, .95), (.53, 1.35), (.2, 1.52), (-.2, 1.52), (-.53, 1.35), (-.75, .95)], .4, (1.0, -D / 2 - .22, .35), (90, 0, 0), mat=furnace_light("mouth", 2.4))]
    out += [kit.pipe([(1.0 + .80 * math.cos(a), -D / 2 - .63, 1.25 + .72 * math.sin(a)) for a in np.linspace(math.pi, 0, 9)], .06, M["rust"]), kit.box((1.75, .5, .14), (1.0, -D / 2 - .8, .24), mat=M["rust"]), *[kit.pipe([(1.0 + x, -D / 2 - .66, .4), (1.0 + x, -D / 2 - .66, 1.2 + .3 * math.cos(x * 1.8))], .022, M["dark"], False) for x in np.linspace(-.55, .55, 5)]]
    out += [kit.box((.09, .95, 1.6), (2.2, -D / 2 - 1.0, .3), (0, 0, 18), mat=M["rust"]), kit.box((1.0, .5, .5), (2.75, -D / 2 - .25, .35), mat=M["steel"])]
    out += [kit.box((1.0, .08, 2.1), (-2.6, -D / 2 - .04, .3), mat=M["steel"]), kit.box((.9, .06, .12), (-2.6, -D / 2 - .10, 2.62), mat=M["dark"]), kit.box((.5, .07, .07), (-2.6, -D / 2 - .16, 2.56), mat=M["window"]), kit.box((1.0, .06, .7), (-1.0, -D / 2 - .04, 1.7), mat=M["window"]), *[kit.box((.035, .05, .74), (-1.0 + x, -D / 2 - .08, 1.68), mat=M["dark"]) for x in (-.5, -.17, .17, .5)]]
    out += [kit.box((.06, 1.3, .8), (W / 2 + .05, -.9, 1.9), mat=M["black"]), kit.box((.05, 1.4, .06), (W / 2 + .10, -.9, 2.28), mat=M["dark"]), kit.box((.5, .9, .9), (W / 2 + .3, 1.2, 1.1), mat=M["steel"]), kit.pipe([(W / 2 + .3, 1.2, 2.0), (W / 2 + .3, 1.2, 3.2), (W / 2 - .3, 1.2, 4.0)], .16, M["zinc"])]
    sx, sy = -1.9, 1.2; out += [kit.cyl(.52, 5.4, (sx, sy, 3.9), r2=.42, mat=M["rust"]), *[kit.lathe([(.50, 0), (.60, .02), (.60, .10), (.47, .12)], (sx, sy, z), mat=M["dark"]) for z in (4.9, 6.2, 7.5, 9.1)], kit.cyl(.36, .06, (sx, sy, 9.28), mat=M["black"]), *[kit.pipe([(sx, sy, 7.6), (sx + 3.4 * c, sy + 2.4 * c2, H + 1.0 - abs(sy + 2.4 * c2) * .385)], .012, M["dark"], False) for c, c2 in ((1, -1), (-.38, -1), (1, .45))]]
    out += [kit.cable((-3.2, -2.5, 3.6), (1.0, -2.95, 2.95), .25, .018, M["dark"]), kit.cable((3.45, -2.1, 3.4), (3.6, 1.2, 2.0), .3, .02, M["dark"])]
    soil(out, rust=.3, streaks=.6, grime=.45, ash=.4, soot=.3)
    ash = Mound([(1.0, -3.5, 1.3, .8, .42)], [([(.5, -3.15), (1.4, -3.2)], .3)], seed=41, lumps=.05); out.append(ash.body(MATS["crust"])); rnd = random.Random(4)
    for x, y, z, m, h, b in ash.spots(260, rnd, .02, .2): out.append(lay(rnd.choice(stuff[2]), (x, y, z), m, rnd.uniform(0, 6), (rnd.gauss(0, .3), 0), rnd.uniform(.4, .9), .1, ink(rnd), .8))
    return out + [put(stuff[1][0], (-3.2, -2.9, 0), tint=(.32, .32, .34)), put(stuff[1][1], (-2.0, -3.1, 0), (0, 0, 50), tint=(.32, .32, .34))] + spill((2.6, -3.2), 1.0, 30, 20, stuff, .5, 3) + spill((3.9, .4), .9, 24, 21, stuff, .3, 3)


def magnet_crane(stuff, M):
    """A crawler crane whose magnet rests on what it last picked up. Faces x."""
    y, dk, st, ru = M["yellow"], M["dark"], M["steel"], M["rust"]; tip = Vector((6.35, 0, 9.1)); mag = (6.4, 0, 1.15); out = track(4.3, 1.0, .66, -1.15, M) + track(4.3, 1.0, .66, 1.15, M)
    out += [kit.box((2.4, 1.7, .45), (0, 0, .48), bevel=.03, mat=dk), kit.cyl(.85, .22, (0, 0, .93), mat=ru), kit.box((3.5, 2.3, .16), (-.45, 0, 1.15), mat=ru), kit.box((2.1, 2.25, 1.35), (-1.1, 0, 1.31), bevel=.05, mat=y), kit.box((.55, 2.45, 1.05), (-2.25, 0, 1.2), bevel=.08, mat=dk), kit.box((1.35, .95, 1.55), (.65, -.68, 1.31), bevel=.05, mat=y), kit.box((.03, .78, .75), (1.34, -.68, 1.95), mat=M["black"]), kit.box((1.0, .03, .72), (.68, -1.17, 1.98), mat=M["window"]), kit.box((.05, .05, .76), (.68, -1.19, 1.96), mat=dk)]
    out += [kit.box((1.5, .02, .06), (-1.1, -1.14, z), mat=dk) for z in np.arange(1.6, 2.4, .11)] + [kit.pipe([(-1.5, .5, 2.66), (-1.5, .5, 3.15), (-1.6, .5, 3.25)], .06, ru), kit.cyl(.33, 1.0, (.55, .95, 1.75), (90, 0, 0), mat=ru), kit.pipe([(1.3, -1.12, 2.92), (-2.0, -1.12, 2.72)], .02, dk, False)]
    foot = Vector((1.25, .32, 1.55)); low, high = foot.lerp(tip, .10), foot.lerp(tip, .93); out += truss(low, high, .72, .66, y, 13, .042) + [kit.pipe([foot + Vector((0, s_ * .36, 0)), low + Vector((0, s_ * .36, 0))], .055, y, False) for s_ in (-1, 1)] + [kit.pipe([high + Vector((0, s_ * .36, 0)), tip + Vector((0, s_ * .10, 0))], .045, y, False) for s_ in (-1, 1)] + [kit.cyl(.22, .16, (tip.x, .08, tip.z), (90, 0, 0), mat=ru)]
    top = Vector((-1.0, 0, 4.3)); out += [kit.pipe([(x, s_ * .8, 2.6), top + Vector((0, s_ * .3, 0))], .05, st, False) for x in (-2.0, -.2) for s_ in (-1, 1)] + [kit.pipe([top + Vector((0, s_ * .28, 0)), tip + Vector((-.1, s_ * .2, .1))], .016, dk, False) for s_ in (-1, 1)]
    out += [kit.cyl(.78, .30, mag, bevel=.03, mat=dk), kit.cyl(.80, .07, (mag[0], 0, mag[2] + .05), mat=ru), kit.cyl(.34, .2, (mag[0], 0, mag[2] + .30), mat=y)] + [kit.pipe([(mag[0] + .42 * math.cos(a), .42 * math.sin(a), mag[2] + .34), (mag[0], 0, mag[2] + 1.15)], .018, dk, False) for a in (.3, 2.4, 4.5)] + [kit.pipe([(mag[0], 0, mag[2] + 1.1), tuple(tip)], .02, dk, False), kit.pipe([(mag[0] + .1, .1, mag[2] + .5), (mag[0] + .32, .2, 2.6), (tip.x + .1, .1, tip.z - 1.6), tuple(tip)], .022, M["black"])]
    soil(out, rust=.4, grime=.5, ash=.35); pile = Mound([(mag[0], 0, 1.25, 1.25, 1.0)], seed=51, lumps=.2); out.append(pile.body(MATS["crust"])); rnd = random.Random(12); metal = [STOCK[n] for n in ("plate0", "plate1", "plate2", "can", "rim", "pole", "wire0", "pan", "rebar", "drum_a", "washer_a", "engine", "cabinet", "bin", "aircon", "drum_b")]
    for x, yy, z, m, h, b in pile.spots(500, rnd, .03, .2): me = rnd.choice(metal[:9] if rnd.random() < .95 else metal[9:]); out.append(lay(me, (x, yy, z), m, rnd.uniform(0, 6), (rnd.gauss(0, .7), rnd.gauss(0, .7)), rnd.uniform(.5, .95) * (.55 if me.name == "pole" else 1), .15, (rnd.uniform(.4, .9),) * 3, .15))
    return out + spill((0, -2.3), 1.8, 50, 23, stuff, .3, 4)


WORKS = {"excavator": excavator, "bulldozer": bulldozer, "conveyor_1": conveyor, "conveyor_2": (conveyor, 90), "chimney": chimney, "incinerator": incinerator, "magnet_crane": magnet_crane}


# ---------------------------------------------------------------- things to stand about

def seam(points, width, size, seed):
    def make(stuff, M):
        m = Mound([(0, 0, size[0], size[1], .16)], [(p, width) for p in points], seed=seed, lumps=.05, step=.05); o = m.body(MATS["crack"]); out = [o]; rnd = random.Random(seed)
        for x, y, z, n, h, b in m.spots(int(260 * size[0] * size[1]), rnd, .01):
            if b < .35 or h > .4 or rnd.random() < .3 + h * 2: continue
            out.append(lay(rnd.choice(stuff[2]), (x, y, z), n, rnd.uniform(0, 6), (rnd.gauss(0, .3), rnd.gauss(0, .3)), rnd.uniform(.35, .85), .2, ink(rnd), 1))
        for x, y, z, n, h, b in m.spots(400, rnd, .01):
            if h > .2: out.append(lay(MATS["coal"], (x, y, z), n, rnd.uniform(0, 6), (0, 0), rnd.uniform(.3, .9), .3))
        return out
    return make


def set_down(rows, litter=0, r=1.2, seed=0, char=0.0, lick=None):
    """A named arrangement: (stock, x, y, z, rot, scale, tint) in Blender metres."""
    def make(stuff, M):
        out = []
        for n, x, y, z, rot, *more in rows: out.append(lay(STOCK[n], (x, y, z), (0, 0, 1), math.radians(rot[2]), (math.radians(rot[0]), math.radians(rot[1])), more[0] if more else 1.0, .0, (more[1] * .85,) * 3 if len(more) > 1 and not isinstance(more[1], tuple) else more[1] if len(more) > 1 else (.64,) * 3, char))
        if lick: [scorch(o, *lick, hot=0) for o in out]
        return smoke(out + (spill((0, 0), r, litter, seed, stuff, char) if litter else []), random.Random(seed), .35, .75)
    return make


def tyre(kind):
    """0 whole, 1 worn flat, 2 burst, 3 still on its wheel."""
    rubber = kit.paint("rubber", rgb("#4b4a4a"), vary=.3); R = .31; side = .0 if kind != 1 else .012; prof = [(.185, .025), (.20, .008 + side), (.25, .0 + side), (.285, .012 + side), (.305, .035), (R, .055), (.302, .061), (.302, .068), (R, .074), (R + .002, .092), (.303, .098), (.303, .104), (R + .002, .110), (R, .127), (.302, .133), (.302, .140), (R, .146), (.305, .165), (.285, .188 - side), (.25, .2 - side), (.20, .192 - side), (.185, .175), (.20, .165), (.275, .15), (.285, .1), (.275, .05), (.20, .035), (.185, .025)]
    o = kit.lathe(prof, seg=44, mat=rubber); kit.dent(o, (.012, .05, .05, .01)[kind], 2.2, kind * 3)
    if kind == 2: keep(o, lambda c: not (abs(math.atan2(c.y, c.x) - .4) < .16 + .10 * math.sin(c.z * 60) and math.hypot(c.x, c.y) > .235)); o = kit.join([o] + [kit.pipe([(.29 * math.cos(a), .29 * math.sin(a), z), (.36 * math.cos(a + b), .36 * math.sin(a + b), z + .03), (.42 * math.cos(a + 2 * b), .42 * math.sin(a + 2 * b), z - .03)], .012, rubber) for a, b, z in ((.22, .10, .06), (.60, -.08, .12), (.24, .14, .15))])
    if kind == 3: o = kit.join([o, kit.lathe([(.001, .13), (.05, .135), (.07, .12), (.13, .10), (.16, .14), (.19, .17), (.195, .175), (.195, .02)], seg=28, mat=kit.paint("wheel_disc", rgb("#6d675f"), vary=.25))])
    return o


def fall(T, x0, y0, step, rnd, hot, most):
    """Drops tyres into the shape T until it is full. Each one comes to rest on what already lies under it: (x, y, z, normal, yaw, kind, size)."""
    H, full = np.zeros_like(T), np.zeros_like(T); out = []; ang = np.linspace(0, 2 * math.pi, 14, endpoint=False); ring = np.concatenate([np.stack([np.cos(ang) * q, np.sin(ang) * q], 1) for q in (.98, .66)]); X, Y = np.meshgrid(x0 + np.arange(T.shape[1]) * step, y0 + np.arange(T.shape[0]) * step); g = np.random.default_rng(rnd.randrange(1 << 30)); cell = lambda px, py: (np.clip(((py - y0) / step).round().astype(int), 0, T.shape[0] - 1), np.clip(((px - x0) / step).round().astype(int), 0, T.shape[1] - 1))
    while len(out) < most:
        lack = np.where((T > .06) & (hot < .25), T - full, 0); lack += g.normal(0, .05, T.shape) * (lack > 0); i = np.unravel_index(int(lack.argmax()), T.shape)
        if lack[i] < .07: break
        k = rnd.uniform(.82, 1.12); R, thick = .31 * k, .2 * k; x, y = X[i] + rnd.gauss(0, .05), Y[i] + rnd.gauss(0, .05); px, py = x + ring[:, 0] * R, y + ring[:, 1] * R; h = H[cell(px, py)]
        A = np.column_stack([px - x, py - y, np.ones(len(px))]); a, b, c = np.linalg.lstsq(A, h, rcond=None)[0]; a, b = a + rnd.gauss(0, .10), b + rnd.gauss(0, .10); q = math.hypot(a, b); f = min(1, .62 / q) if q else 1; a, b = a * f, b * f
        c = float(np.sort(h - a * (px - x) - b * (py - y))[-7]); d = np.hypot(X - x, Y - y); full = np.where(d < R * .5, np.maximum(full, np.maximum(c + thick * .8, full + .03)), full)
        if c > T[i] + .12: continue
        under = (d < R * 1.02) & (d > R * .55); top = c + a * (X - x) + b * (Y - y) + thick * .93 * math.sqrt(1 + a * a + b * b); H = np.where(under, np.maximum(H, top), H)
        out.append((x, y, c, (-a, -b, 1), rnd.uniform(0, 6.28), rnd.choices(range(4), (6, 5, 1.6, 1.4))[0], k))
    return out


def tyres(peaks, seed, seams=(), most=420):
    def make(stuff, M):
        kinds = [stock(f"tyre_{k}", lambda k=k: tyre(k), None, 2400, dust=.04, ash=.10, grime=.35, soot=.3, mud=.0) for k in range(4)]; m = Mound(peaks, seams, seed=seed, lumps=.12, step=.05); T = m.Z.copy(); rnd = random.Random(seed); glow = np.clip(m.heat * 3, 0, 1)
        m.Z = np.where(T > .44, np.maximum((T - .40) * .10 + .75 * T * glow, .008), 0); m.burn = np.maximum(m.burn, .97); out = [m.body(MATS["crust"])]; lain = fall(T, m.x0, m.y0, m.step, rnd, m.heat, most); burn = np.clip(m.at(m.heat, np.array([q[0] for q in lain]), np.array([q[1] for q in lain])) * 3, 0, 1)
        for (x, y, z, n, yaw, kind, k), b in zip(lain, burn):
            g = rnd.uniform(.62, 1.12); toward, force = m.fire(x, y, 1.5); r = Vector((0, 0, 1)).rotation_difference(Vector(n).normalized()).to_matrix() @ Matrix.Rotation(yaw, 3, "Z"); out.append(scorch(put(kinds[kind], (x, y, z), r, k, (g, g * rnd.uniform(.95, 1), g * rnd.uniform(.88, .98)), float(b) * .8), toward, force))
        px, py, rx, ry, _ = peaks[0]
        for i in range(7 if len(peaks) == 1 else 11): a = rnd.uniform(-2.6, 1.0); out.append(lay(kinds[rnd.randrange(4)], (px + rx * rnd.uniform(.98, 1.18) * math.cos(a), py + ry * rnd.uniform(.98, 1.18) * math.sin(a), 0), (rnd.gauss(0, .05), rnd.gauss(0, .05), 1), rnd.uniform(0, 6), k=rnd.uniform(.9, 1.15), tint=(rnd.uniform(.7, 1.1),) * 3))
        return smoke(out + spill((px, py - ry * .5), rx * 1.0, 40, seed, stuff, .3), rnd, .0, .1)
    return make


def salvage(turn, k, seed, extra):
    """Metal worth bending down for."""
    def make(stuff, M):
        o = put(STOCK["scrap"], rot=(0, 0, turn), k=k, tint=(.60, .57, .55)); rnd = random.Random(seed); out = [o]
        for n, x, y, z, rot in extra: out.append(lay(STOCK[n], (x, y, z), (0, 0, 1), math.radians(rot[2]), (math.radians(rot[0]), math.radians(rot[1])), 1.0, .1, (.44, .42, .36)))
        copper = kit.paint("copper", rgb("#8c5230"), vary=.3); out += [kit.pipe([(x0 + .13 * math.cos(a) * (1 + .1 * j), y0 + .13 * math.sin(a), .30 + .02 * j + .05 * math.sin(a * 1.3)) for j in range(3) for a in np.linspace(0, 6.2, 9)], .008, copper) for x0, y0 in ((.55, -.55), (.2, -.75))]
        return out + spill((0, 0), 1.2, 36, seed, stuff)
    return make


def roof(W, D, H, rise, mats, seed):
    """Loose sheets side by side, high at the front (-y)."""
    rnd = random.Random(seed); out = []; x, k = -(W + .7) / 2, 0; run = D + .8; slope = math.degrees(math.atan2(rise, run))
    while x < (W + .7) / 2 - .05:
        w = min(rnd.uniform(.72, .98), (W + .7) / 2 - x); out.append(kit.corrugated(w + .08, math.hypot(run, rise) + rnd.uniform(-.05, .14), (x + w / 2, run / 2, H + .10 + .014 * (k % 2)), (90 - slope, 0, rnd.gauss(0, 1.1)), dents=.03, seed=seed + 2.3 * k, mat=mats[(k + rnd.randrange(2)) % len(mats)])); x += w; k += 1
    return out


def hut(kind):
    def make(stuff, M):
        W, D, H = ((3.2, 2.6, 2.3), (2.8, 2.8, 2.4), (3.6, 2.4, 2.2))[kind]; zi = [[M["zinc"], M["rust"], M["steel"]], [M["red"], M["steel"], M["board"]], [M["rust"], M["zinc"], M["board"]]][kind]; b = M["board"]
        out = [kit.box((W - .08, D - .08, H - .1), bevel=0, mat=M["black"])] + [kit.box((.09, .09, H + .25 * (y < 0)), (x * W / 2, y * D / 2, 0), mat=b) for x in (-1, 1) for y in (-1, 1)] + wall(W, H, (0, -D / 2 - .03, .02), 0, zi, kind * 9 + 1) + wall(D, H, (W / 2 + .03, 0, .02), 90, zi, kind * 9 + 2)
        rise = .38; out += roof(W, D, H, rise, ([M["steel"], M["rust"], M["steel"]], [M["rust"], M["steel"], M["rust"]], [M["rust"], M["steel"], M["red"]])[kind], kind * 9 + 4)
        out += [kit.box((W, .05, rise), (0, -D / 2, H), mat=b)]
        if kind == 0:
            out += [kit.box((.85, .07, 1.95), (-.95, -D / 2 - .08, .03), (0, 0, 0), mat=b), kit.box((1.0, .06, .06), (-.95, -D / 2 - .13, .9), (0, 24, 0), mat=b), kit.box((1.0, .05, .62), (.55, -D / 2 - .07, 1.15), mat=M["window"])] + [kit.box((.05, .05, .7), (.55 + x, -D / 2 - .11, 1.11), mat=b) for x in (-.5, 0, .5)] + [kit.box((1.15, .05, .05), (.55, -D / 2 - .11, z), mat=b) for z in (1.12, 1.44, 1.77)]
            out += [kit.tarp([(-1.7, -D / 2 - 1.2, 1.95), (1.8, -D / 2 - 1.2, 1.85), (1.8, -D / 2 + .1, 2.55), (-1.7, -D / 2 + .1, 2.6)], .12, .05, seed=3, mat=MATS["tarps"][2]), *[kit.pipe([(x, -D / 2 - 1.2, 0), (x, -D / 2 - 1.18, 1.92)], .025, b, False) for x in (-1.68, 1.78)]]
        if kind == 1:
            out += [kit.box((.07, .85, 1.95), (W / 2 + .09, -.75, .03), mat=M["steel"]), kit.box((.06, .95, .7), (W / 2 + .08, .55, 1.15), mat=M["window"])] + [kit.box((.05, .05, .78), (W / 2 + .12, .55 + y, 1.11), mat=b) for y in (-.47, 0, .47)] + [kit.box((.05, 1.05, .05), (W / 2 + .12, .55, z), mat=b) for z in (1.1, 1.47, 1.85)]
            out += [kit.pipe([(-.9, .8, 2.3), (-.9, .8, 3.35)], .09, M["rust"], False), kit.cyl(.17, .1, (-.9, .8, 3.38), r2=.02, mat=M["rust"]), kit.box((.7, .06, .5), (-.4, -D / 2 - .06, 1.2), mat=M["black"]), kit.cable((1.4, -1.45, 2.5), (-1.4, -1.5, 2.35), .2, .012, M["dark"])]
        if kind == 2:
            out += [kit.box((.95, .05, 1.95), (-.5, -D / 2 - .05, .03), bevel=0, mat=M["black"]), kit.box((1.1, .06, .08), (-.5, -D / 2 - .10, 1.96), mat=b), kit.grid(lambda u, v: (-1.0 + u * (1.0 - .42 * v * v) + .02 * math.sin(v * 7), -D / 2 - .12 - .05 * abs(math.sin(u * 15 + 1.5 * v)) - .05 * v, 1.97 - 1.86 * v + .05 * math.sin(u * 6) * v), 60, 20, .006, MATS["tarps"][2], 180), kit.box((1.3, .05, .8), (1.0, -D / 2 - .07, .9), (0, 6, 0), mat=b), kit.box((1.2, .05, .16), (1.0, -D / 2 - .1, 1.75), (0, -9, 0), mat=b)]
        soil(out, rust=.3, streaks=.55, grime=.45, ash=.4, mud=.3); rnd = random.Random(kind + 40)
        for i in range(7): y = rnd.uniform(-.4, .4) * D; out.append(lay(rnd.choice([STOCK["tyre_0"], STOCK["brick"], STOCK["brick"], STOCK["beam"]]), (rnd.uniform(-.4, .4) * W, y, H + rise * (.5 - y / (D + .8)) + .11), (0, .13, 1), rnd.uniform(0, 6), k=rnd.uniform(.8, 1.1), sink=-.02, tint=(.40, .34, .30)))
        near = [("crate_a", 1.35, -1.75, 0), ("bag0", .9, -1.8, 20), ("bag1", 1.75, -1.6, 70), ("jerry", .45, -1.75, 10), ("chair_a", -.1, -2.1, 200), ("tyre_1", 1.9, -.6, 0), ("drum_a", 2.0, .5, 0)] if kind == 0 else [("drum_b", 1.8, -1.55, 30), ("bin", -1.0, -1.8, 0), ("crate_b", -.4, -1.85, 12), ("bag2", 1.95, 1.3, 50), ("tyre_1", .6, -1.8, 0)] if kind == 1 else [("fridge0", 2.15, .4, 90), ("bag3", 1.4, -1.65, 0), ("bag0", 1.9, -1.5, 90), ("washer_a", 2.2, -.6, 80), ("cement", .7, -1.6, 15)]
        out += [lay(STOCK[n], (x, y, 0), yaw=math.radians(a), tint=(.32, .32, .34) if n.startswith("bag") else (.62, .59, .50)) for n, x, y, a in near]
        return out + spill((.6, -D / 2 - .5), 1.5, 40, kind + 60, stuff, .1)
    return make


def gas_vent(stuff, M):
    st = M["steel"]; out = [kit.lathe([(.46, 0), (.44, .30), (.40, .34), (.12, .34)], mat=M["concrete"]), kit.cyl(.09, 2.0, (0, 0, .3), mat=st), kit.cyl(.17, .05, (0, 0, .62), mat=st), kit.cyl(.17, .05, (0, 0, .69), mat=st), kit.cyl(.15, .05, (0, 0, 1.55), mat=st), kit.cyl(.13, .30, (0, 0, 2.18), r2=.17, mat=kit.paint("burnt", (.02, .018, .016))), kit.pipe([(0, 0, 1.0), (.42, -.25, 1.0), (.55, -.33, .7), (.75, -.45, .02)], .035, M["rust"])]
    out += [kit.lathe([(.13, 0), (.15, .015), (.13, .03), (.11, .015), (.13, 0)], (.17, -.17, 1.12), (55, 0, 45), mat=kit.paint("wheel", rgb("#8a3226"))), kit.pipe([(0, 0, 1.12), (.17, -.17, 1.12)], .018, st, False), kit.box((.36, .015, .26), (.05, -.13, 1.62), (4, 0, 8), mat=M["yellow"]), kit.pipe([(.0, .0, 2.2), (.12, -.1, 2.44)], .012, M["dark"], False)]
    out += [kit.pipe([(.8 * c, .8 * s_, 0), (.8 * c, .8 * s_, .95)], .022, M["rust"], False) for c, s_ in ((1, .2), (.2, -1), (-.9, -.5), (-.3, 1))]; soil(out, rust=.5, grime=.5, ash=.3, streaks=.5)
    out += [kit.cyl(.11, .02, (0, 0, 2.47), mat=furnace_light("vent", 9))]; return out + spill((0, 0), 1.0, 24, 77, stuff, .7)


def skip(stuff, M):
    """A steel skip with a fire that somebody keeps feeding."""
    ru, st = M["rust"], M["red"]; out = [kit.prism([(-1.15, 0), (1.15, 0), (1.62, 1.2), (-1.62, 1.2)], .05, (0, s_ * .78 + .025, .10), (90, 0, 0), mat=st) for s_ in (-1, 1)] + [kit.box((2.3, 1.5, .06), (0, 0, .10), mat=ru), *[kit.box((.05, 1.52, 1.30), (s_ * 1.15, 0, .10), (0, s_ * 21.4, 0), mat=st) for s_ in (-1, 1)]]
    out += [kit.box((3.3, .09, .08), (0, s_ * .81, 1.27), mat=ru) for s_ in (-1, 1)] + [kit.box((.09, 1.66, .08), (s_ * 1.62, 0, 1.27), mat=ru) for s_ in (-1, 1)] + [kit.box((.07, .06, 1.16), (x, -.83, .12), (0, x * 13, 0), mat=st) for x in (-.9, -.3, .3, .9)] + [kit.cyl(.055, .16, (x, -.80, .95), (90, 0, 0), mat=ru) for x in (-1.2, 1.2)]
    soil(out, rust=.4, soot=.4, grime=.4); m = Mound([(0, 0, 1.45, .78, .42)], [([(-.8, 0), (0, -.18), (.8, .1)], .40)], seed=88, lumps=.08); body = m.body(MATS["crust"]); body.location.z = .82; out.append(body); rnd = random.Random(5)
    for x, y, z, n, h, b in m.spots(420, rnd, .03):
        if abs(x) < 1.3 and abs(y) < .64 and h < .35 and rnd.random() > h * 2: out.append(lay(rnd.choice(stuff[2]), (x, y, z + .82), n, rnd.uniform(0, 6), (rnd.gauss(0, .5), rnd.gauss(0, .5)), rnd.uniform(.6, 1.2), .1, ink(rnd), b))
    return out + spill((1.0, -1.3), 1.2, 30, 90, stuff, .4, 3)


def light_mast(stuff, M):
    y, st, dk = M["yellow"], M["steel"], M["dark"]; out = [kit.box((1.5, .95, .75), (0, 0, .38), bevel=.04, mat=y), kit.box((1.3, .97, .3), (0, 0, .55), mat=dk), kit.pipe([(.75, 0, .42), (1.55, 0, .36)], .035, st, False)] + [kit.cyl(.28, .18, (0, s_ * .62 + .09, .28), (90, 0, 0), mat=kit.paint("tread", rgb("#2f2e2d"))) for s_ in (-1, 1)] + [kit.pipe([(x, s_ * .5, .5), (x * 1.3, s_ * .85, .03)], .025, st, False) for x in (-.7, .7) for s_ in (-1, 1)]
    out += [kit.cyl(.075, 1.9, (-.3, 0, 1.1), mat=st), kit.cyl(.055, 1.6, (-.3, 0, 2.9), mat=st), kit.cyl(.04, .6, (-.3, 0, 4.4), mat=st), kit.box((.06, 1.4, .06), (-.3, 0, 4.7), mat=st)] + [kit.pipe([(-.25 + .04 * math.cos(a * 2), .08 + .04 * math.sin(a * 2), 1.1 + a * .27) for a in np.linspace(0, 13, 40)], .013, dk)]
    lit = kit.paint("flood", rgb("#ffe6b8"), glow=1)
    for i, yy in enumerate((-.55, -.2, .2, .55)): out += [kit.box((.12, .3, .26), (-.18, yy, 4.62), (0, 28, 0), mat=dk), kit.box((.02, .26, .21), (-.115, yy, 4.63), (0, 28, 0), mat=lit if i != 2 else M["black"])]
    soil(out, rust=.4, grime=.5, ash=.35, streaks=.4); return out + [lay(STOCK["jerry"], (.6, -.8, 0), yaw=.4, tint=(.8,) * 3), kit.pipe([(.7, -.3, .5), (1.2, -.8, .03), (.4, -1.2, .02), (-.7, -1.0, .02)], .018, M["black"])]


def spool(stuff, M):
    b = M["board"]; cable = kit.paint("cable", rgb("#45423f"), vary=.1); out = [kit.lathe([(.18, z), (.62, z), (.62, z + .06), (.18, z + .06), (.18, z)], mat=b, seg=40) for z in (-.45, .39)] + [kit.cyl(.26, .84, (0, 0, -.42), mat=b)] + [kit.pipe([((.30 + .012 * (i % 3)) * math.cos(a), (.30 + .012 * (i % 3)) * math.sin(a), -.36 + i * .036 + .018 * a / 6.283) for a in np.linspace(0, 6.283, 20)], .02, cable) for i in range(19)]
    o = kit.join(out); kit.place(o, rot=(90, 0, 25)); return [o, kit.pipe([(.2, -.6, .06), (.7, -1.0, .03), (.1, -1.3, .02), (-.6, -.9, .02)], .02, cable)] + spill((0, 0), 1.0, 16, 91, stuff)


def fence(stuff, M):
    out = [kit.pipe([(x, 0, 0), (x, .02, 2.0)], .035, M["rust"], False) for x in (-2, 0, 2)] + [kit.pipe([(-2, 0, 1.95), (0, 0, 1.9), (2, 0, 1.96)], .025, M["rust"], False)]; wire = kit.paint("mesh", rgb("#76706a")); k = 0; sag = lambda x, z: .10 * math.sin(x * 2.2) * z + .05 * kit.noise3(x * 2, z * 2, 3)
    for i in range(-18, 41):
        for d in (1, -1):
            x0 = -2 + i * .1 if d == 1 else 2 - i * .1; pts = [(x0 + d * z, z) for z in np.linspace(.04, 1.92, 9)]; pts = [(x, z) for x, z in pts if -2 <= x <= 2 and not (.55 < x < 1.5 and z < 1.0 + .25 * math.sin(x * 7))]
            if len(pts) > 1: out.append(kit.pipe([(x, sag(x, z), z) for x, z in pts], .0055, wire, False, seg=2))
    soil(out, rust=.42, grime=.3); rnd = random.Random(2)
    caught = []
    for i in range(26): x = rnd.uniform(-1.9, 1.9); z = abs(rnd.gauss(0, .5)); caught.append(put(rnd.choice([STOCK[f"film{j}"] for j in range(5)] + [STOCK["rag0"]]), (x, -.05, .1 + z), (90 + rnd.gauss(0, 15), rnd.uniform(0, 360), 0), rnd.uniform(.5, 1.1), ink(rnd)))
    return out + smoke(caught, rnd, .3, .6) + spill((0, -.2), 1.7, 34, 95, stuff)


def litter(seed, big):
    def make(stuff, M): return spill((0, 0), 1.3, 60, seed, stuff, .15 * (seed % 4), 0) + spill((0, 0), 1.0, big, seed + 1, stuff, .2, 0)
    return make


BLACK, WHITE = (.36, .36, .39), (1.15, 1.12, 1.05)
SMALL = {
    "fire_seam_1": seam([[(-1.2, .3), (-.4, -.1), (.4, .15), (1.2, -.3)]], .36, (2.0, 1.2), 5), "fire_seam_2": seam([[(-1.9, .5), (-1.0, 0), (-.1, .25), (.9, -.35), (1.9, -.2)], [(-.1, .25), (.3, .9)]], .40, (2.7, 1.5), 9), "fire_seam_3": seam([[(-.5, -.8), (0, -.1), (-.1, .7)], [(0, -.1), (.7, .1)]], .30, (1.3, 1.4), 14),
    "appliances_1": set_down([("gutted1", -.70, -.16, 0, (0, 0, 0), 1, (.86, .80, .64)), ("gutted0", .47, -.18, 0, (0, 0, 0), 1, (.80, .77, .68))], 12, 1.2, 1), "appliances_5": set_down([("gutted2", -.77, -.12, 0, (0, 0, 0), 1, (.70, .74, .58)), ("gutted1", .50, -.16, 0, (0, 0, 0), .98, (.84, .79, .70))], 12, 1.2, 15),
    "appliances_2": set_down([("fridge2", -.75, .35, 0, (0, 0, 15)), ("washer_a", .1, .45, 0, (0, 0, 170)), ("washer_b", .85, .4, 0, (0, 0, 190)), ("stove", .15, .42, .92, (0, 0, 185)), ("fridge3", .9, -.35, 0, (90, 0, 74), 1, .75), ("fridge1", -.75, .35, 1.72, (90, 0, 95), .8, .8), ("oven", -.1, -.4, 0, (0, 0, 35)), ("aircon", .85, .4, .93, (0, 0, 8), .85)], 26, 1.5, 2, 0, ((1, -.2, -.4), 1.0)),
    "appliances_3": set_down([("fridge1", -.7, .2, 0, (84, 0, 12)), ("fridge0", .5, .25, 0, (-90, 0, 100)), ("washer_a", 1.1, -.25, 0, (0, 90, 30)), ("fridge3", -.35, .1, .62, (90, 0, -18), 1, .8), ("tub", .2, -.55, 0, (0, 0, 8)), ("tv_a", .75, .2, .68, (0, 0, 220))], 26, 1.6, 3, 0, ((.2, -1, -.2), .9)),
    "appliances_4": set_down([("washer_b", -.3, .3, 0, (0, 0, 200)), ("washer_a", .45, .25, 0, (0, 0, 165)), ("stove", -.25, -.45, 0, (90, 0, 20)), ("aircon", .5, -.4, 0, (0, 0, 40), .9), ("tv_b", .42, .25, .95, (0, 0, 230))], 20, 1.2, 4, 0, ((1, -.6, -.4), 1.0)),
    "tire_mound_1": tyres([(0, 0, 2.1, 1.9, 1.75)], 21), "tire_mound_2": tyres([(-.3, .2, 2.8, 2.4, 2.4), (1.2, -.8, 1.8, 1.6, 1.4)], 22, [([(1.9, -.5), (1.2, -1.2), (.5, -1.5)], .4), ([(1.2, -1.1), (.7, -.4)], .35)]),
    "drums_1": set_down([("drum_a", 0, 0, 0, (0, 0, 40))], 8, .7, 6), "drums_2": set_down([("drum_b", -.36, .06, 0, (0, 0, 0)), ("drum_a", .34, -.02, 0, (0, 0, 120), 1, .7)], 12, .9, 7),
    "drums_4": set_down([("drum_a", -.62, .32, 0, (0, 0, 10)), ("drum_b", .02, .36, 0, (0, 0, 80)), ("drum_a", .66, .30, 0, (0, 0, 200), 1, .65), ("drum_b", -.28, .34, .88, (0, 0, 33), 1, .9), ("drum_a", .1, -.5, 0, (90, 0, 78)), ("gas", .85, -.42, 0, (0, 0, 0))], 16, 1.2, 8),
    "scrap_heap_1": salvage(0, 1.0, 31, [("engine", .35, .15, .25, (10, 0, 40)), ("rim", -.6, -.5, 0, (70, 0, 0))]), "scrap_heap_2": salvage(100, 1.12, 32, [("aircon", -.35, .1, .35, (20, 10, 30)), ("tyre_1", .75, -.4, 0, (8, 0, 0))]), "scrap_heap_3": salvage(220, 1.2, 33, [("washer_a", .1, .3, .3, (30, 12, 200)), ("rim", .8, -.5, 0, (12, 0, 0)), ("gas", -.7, -.5, 0, (90, 0, 30))]),
    "picker_hut_1": hut(0), "picker_hut_2": hut(1), "picker_hut_3": hut(2), "gas_vent": gas_vent,
    "cinder_bags_1": set_down([("bag0", -.4, .1, 0, (0, 0, 0), 1, BLACK), ("bag1", .2, .2, 0, (0, 0, 60), 1.1, BLACK), ("bag2", .5, -.25, 0, (0, 0, 130), .95, WHITE), ("bag3", -.1, -.3, 0, (0, 0, 200), 1, BLACK), ("bag1", 0, .1, .4, (10, 8, 20), .9, BLACK)], 14, .9, 9),
    "cinder_bags_2": set_down([("bag0", -.8, .3, 0, (0, 0, 0), 1.1, BLACK), ("bag1", -.2, .4, 0, (0, 0, 70), 1.1, BLACK), ("bag2", .4, .35, 0, (0, 0, 10), 1.1, BLACK), ("bag3", .9, .1, 0, (0, 0, 99), 1, WHITE), ("sack_blue", .55, -.4, 0, (0, 0, 30), 1, (.42, .42, .40)), ("bag0", -.5, -.3, 0, (0, 0, 210), 1.1, BLACK), ("bag2", 0, -.45, 0, (0, 0, 300), .9, BLACK), ("bag3", -.5, .25, .42, (8, 0, 40), 1, BLACK), ("bag1", .1, .15, .42, (0, 9, 140), 1, WHITE), ("carton", 1.0, -.55, 0, (0, 0, 25))], 24, 1.3, 10),
    **{f"cinder_litter_{i + 1}": litter(120 + i * 3, 10 + i * 5) for i in range(6)},
    "cinder_sofa": set_down([("sofa_a", 0, .05, 0, (0, 0, 4), 1, .65), ("case", 1.25, -.25, 0, (0, 0, 40)), ("bag3", -1.2, -.3, 0, (0, 0, 0), .9, BLACK), ("box", .3, 0, .45, (0, 0, 10))], 22, 1.4, 11), "cinder_tvs": set_down([("tv_a", -.4, .15, 0, (0, 0, 10)), ("tv_b", .3, .2, 0, (0, 0, -8)), ("tv_a", -.05, .2, .48, (0, 0, 18), 1.05, .7), ("oven", .55, -.4, 0, (0, 0, 40)), ("tv_b", -.45, -.45, 0, (-90, 0, 20))], 18, 1.0, 12),
    "cinder_spool": spool, "cinder_skip": skip, "cinder_light_mast": light_mast, "cinder_fence_1": fence, "cinder_fence_2": (fence, 90),
}


def burning_drums(stuff, M):
    out = set_down([("drum_a", -.38, .38, 0, (0, 0, 40)), ("drum_b", .45, .42, 0, (0, 0, 0), 1, .7), ("drum_b", -.5, -.4, 0, (90, 0, 20), 1, .8)], 18, 1.0, 13, .3)(stuff, M); open_ = kit.lathe([(.27, .06), (.285, .05), (.29, .3), (.297, .32), (.29, .34), (.29, .60), (.297, .62), (.29, .64), (.29, .88), (.27, .88), (.27, .10)], (.42, -.42, 0), mat=kit.texture("rusty_metal_03", tint=(.6, .58, .56))); kit.weather(open_, space="world", rust=.6, soot=.8)
    return out + [open_, kit.cyl(.265, .02, (.42, -.42, .72), mat=furnace_light("drum", 7)), *[lay(STOCK["lath0"], (.42 + .1 * math.cos(a), -.42 + .1 * math.sin(a), .8), (math.cos(a) * .5, math.sin(a) * .5, 1), a, (0, 1.2), .8, .4, char=1) for a in (0, 2.0, 4.1)]]
SMALL["drums_3"] = burning_drums


def crack():
    """The crust with edges that fade into whatever ground it lies on."""
    m = crust(); t = kit.Tree(m); p = kit.principled(m); burn = t.node("Attribute", 2, {"attribute_name": "burn"}); at = t.node("NewGeometry", 0)
    t.put(p.inputs["Alpha"], t.ramp(t.math("ADD", burn, t.mul(t.math("SUBTRACT", t.noise(at, 5.0), .5), .6)), .30, .62)); return m




def stand(name, table, only):
    stuff, M = load_stock(), metals(); MATS.update(materials()); stock("scrap", "7ed27e45", 2.0, 14000, rust=.35, grime=.3, ash=.2); soften(.72)
    def build(id, make): make, turn = make if isinstance(make, tuple) else (make, 0); return make(stuff, M), turn
    draw(name, table, only, build)


def works(*only): stand("cinder_works", WORKS, only)
def small(*only): stand("cinder", SMALL, only)



if __name__ == "__main__":
    jobs = {"heaps": heaps, "hills": hills, "ridges": ridges, "works": works, "small": small}; kit.reset(samples=int(os.environ.get("SAMPLES", 24)), ao=(.8, .8)); many()
    for job, _, only in [a.partition(":") for a in kit.args() or jobs]: jobs[job](*[x for x in only.split(",") if x])

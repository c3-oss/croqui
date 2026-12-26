"""Portraits of the people of people.py: a long lens, one warm lamp, one cold edge. Runs in Blender.

tools/heavy blender -b --factory-startup -P forge/portraits.py -- [name ...] [--draft]     writes art/ui/portraits/<name>.webp"""
import math, random, sys, tempfile, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import faces, gear, kit, people
from body import Body, at
from gear import Tailor

W, H = 512, 640
ASIDE = "--aside" in sys.argv   # the picture goes to .build/sources/icons/large, to compare
LARGE = "--large" in sys.argv   # people of FOLK at the size and samples of SITTERS, into .build/sources/icons/large to compare
WARM, SODIUM, COLD, WHITE, RED, TEAL, FIRE = (1, 0.62, 0.30), (1, 0.48, 0.14), (0.42, 0.66, 1), (0.86, 0.94, 1), (1, 0.16, 0.08), (0.30, 1, 0.84), (1, 0.36, 0.08)
# who: (key colour, edge colour, colours of the lights behind, side of the key (-1 left), body turn, look (yaw, pitch, roll), closeness)
SITTERS = {
    "ines": (WARM, COLD, (WARM, SODIUM, WARM), -1, 30, (-20, 2, 2), 1.0), "teo": (WARM, TEAL, (WARM, RED, TEAL), 1, -26, (18, 3, -3), 1.0),
    "mirela": ((1, 0.80, 0.58), TEAL, (WHITE, TEAL, WHITE), -1, 24, (-26, -3, 3), 0.95), "odile": (WARM, WHITE, (WARM, WARM, WHITE), 1, -30, (24, 1, 0), 1.0),
    "bram": (FIRE, COLD, (FIRE, SODIUM, FIRE), -1, 22, (-14, 3, 0), 1.08), "sunhee": (WHITE, WARM, (WHITE, COLD, WARM), 1, -24, (18, 0, 2), 1.0),
    "anselm": (WARM, COLD, (RED, COLD, WHITE), -1, 34, (-22, 4, 0), 1.02), "wick": (SODIUM, COLD, (SODIUM, WARM, SODIUM), 1, -20, (12, -4, -4), 1.0),
    "dov": (WARM, COLD, (WARM, TEAL, WARM), -1, 18, (-10, 0, 5), 1.0), "pilar": (SODIUM, COLD, (SODIUM, SODIUM, COLD), 1, -32, (24, -2, 0), 1.0),
    "yusra": (WHITE, WARM, (WHITE, TEAL, WARM), -1, 26, (-20, 2, 2), 1.0), "hollis": (WARM, WHITE, (WHITE, WHITE, WARM), 1, -16, (10, 0, 0), 1.0),
    "class_warden": (WARM, COLD, (WARM, SODIUM, COLD), -1, 30, (-24, 3, 0), 1.10, "warden_f"), "class_breaker": (FIRE, COLD, (FIRE, SODIUM, WARM), 1, -26, (18, 4, 0), 1.16, "breaker_m"),
    "class_outrider": (WARM, COLD, (COLD, WARM, WARM), -1, 34, (-30, 0, 2), 1.16, "outrider_f"), "class_operator": (TEAL, WARM, (TEAL, WARM, TEAL), 1, -28, (20, 3, 0), 1.16, "operator_f"),
    "class_burner": (FIRE, COLD, (FIRE, FIRE, SODIUM), -1, 24, (-16, 3, 0), 1.18, "burner_m"), "class_medic": (WHITE, WARM, (WHITE, TEAL, WARM), 1, -30, (24, 1, 0), 1.16, "medic_m")}

HIDDEN = {"class_breaker": ("rag", "brace"), "class_warden": ("visor", "shield", "box"), "class_burner": ("visor",), "dov": ("fur", "good_collar"), "hollis": ("mac_collar",), "wick": ("hood",), "pilar": ("harbour_collar",), "class_medic": ("scarf",), "class_operator": ("scarf",)}
# who wears a collar of its own: the garment whose cloth it is, and whether it is turned up
COLLARS = {"dov": ("fur", False), "hollis": ("jacket", False), "wick": ("hood", False), "pilar": ("harbour", False), "class_medic": ("coat", True), "class_operator": ("vest", False)}
# the same, then the pose, the part to look at, how far to the right and under it the middle of the picture lies, and the height of the picture in metres
HANDS = {
    "class_porter": (SODIUM, COLD, (SODIUM, WARM, WARM), -1, 26, "idle", "head", (0.02, -0.20), 1.38), "class_fitter": (WARM, TEAL, (WARM, WARM, TEAL), 1, -34, "idle", "hood", (0.0, 0.10), 1.18),
    "class_lookout": (WARM, COLD, (COLD, WARM, SODIUM), -1, 32, "idle", "lens", (0.11, 0.17), 1.02)}


def room(samples, percent=100):
    kit.reset(); s = bpy.context.scene; r = s.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = W * 2, H * 2, percent; r.film_transparent = False; r.use_compositing = False; r.use_sequencer = False
    r.image_settings.media_type = "IMAGE"; r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_mode = "RGB"; r.image_settings.color_depth = "16"
    c = s.cycles; c.device = "GPU" if sys.platform == "darwin" else "CPU"; c.samples = samples; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 5; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (0.10, 0.17, 0.24, 1); b.inputs[1].default_value = 0.05; return s


def lamp(at, aim, size, power, color, beam=180):
    l = bpy.data.lights.new("lamp", "AREA"); l.shape = "DISK"; l.size = size; l.energy = power; l.color = color; l.spread = math.radians(beam); o = bpy.data.objects.new("lamp", l); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False


def bared(b, obj, bone, where, rot=(0, 0, 0), scale=1.0):
    """As `gear.fix`, with the face free: a welding mask pushed up, a gas mask pulled down under the chin."""
    o = gear.fix(b, obj, bone, where, rot, scale); way = {"weld": (-0.030, 0.055, -84), "mask": (0.030, -0.165, 16)}.get(obj.name.split(".")[0])
    if way: p = at(where[0], where[1], where[2]) * b.tall; o.data.transform(Matrix.Translation(p + at(way[0], 0, way[1]) * b.tall) @ Matrix.Rotation(math.radians(way[2]), 4, "X") @ Matrix.Translation(-p)); kit.rest(o)
    return o


TAU = 2 * math.pi
KNIT, WOVEN = ("scarf", "scarf_tail", "shawl", "beanie", "knit"), ("rag", "cap", "hood", "cowl", "collar", "coat_collar", "blanket", "kerchief", "knot", "shirt")
HAT, CAP, SCARF = people.hat, gear.cap, people.scarf


def marked(M, mat, r=0.108, peak=True): o = CAP(M, mat, r, peak); o["peak"] = peak; return o


def worn(b, obj, r, place, rot=(0, 0, 0), dome=False):
    """A cap made on the skull that wears it: a flat one with a peak, or a soft one pulled down over the ears."""
    if "peak" not in obj:
        if obj.material_slots[0].material.name.startswith("hard"): obj.name = "hard"
        if obj.name.split(".")[0] in ("helmet", "hard"): obj.data.transform(Matrix.Diagonal((0.88, 0.90, 1.04, 1))); r *= 0.89; place = (place[0], place[1], place[2] + 0.006)
        return HAT(b, obj, r, place, rot, dome)
    peak, cloth, black = obj["peak"], obj.material_slots[0].material, next((s.material for s in obj.material_slots if s.material.name.startswith("black")), obj.material_slots[-1].material); bpy.data.objects.remove(obj); k = b.tall; me = b.mesh.data
    co = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); high = co[:, 2].max(); up = co[co[:, 2] > high - 0.10 * k]; mid = Vector((0, float(up[:, 1].min() + up[:, 1].max()) / 2, float(high) - 0.105 * k)); tree = BVHTree.FromPolygons(co.tolist(), [tuple(f.vertices) for f in me.polygons])
    N, R_ = 96, 45; reach = np.zeros((R_, N)); rise = np.radians(np.linspace(-24, 90, R_)); spin = np.arange(N) * TAU / N; way = lambda a, q: Vector((math.sin(a) * math.cos(q), -math.cos(a) * math.cos(q), math.sin(q)))
    for i, q in enumerate(rise):
        for j, a in enumerate(spin): d = way(a, q); hit = tree.ray_cast(mid + d * 0.21 * k, -d, 0.21 * k)[0]; reach[i, j] = (hit - mid).length if hit else 0.085 * k
    for _ in range(6): reach = np.maximum(reach, (np.roll(reach, 1, 1) + np.roll(reach, -1, 1)) / 2); wide = np.vstack([reach[:1], reach, reach[-1:]]); reach = np.maximum(reach, (wide[:-2] + wide[2:]) / 2)
    far = lambda a, q: float(np.interp(q, rise, reach[:, int(round(a / TAU * N)) % N])); soft = lambda x, lo, hi: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, (x - lo) / (hi - lo)))); n3 = kit.noise3; rows = []
    if not peak:
        for i in range(-2, 47):
            v = max(0, i) / 46; row = []
            for a in spin:
                back = (1 - math.cos(a)) / 2; low = math.radians(27 - 26 * soft(back, 0.05, 0.55) - 11 * soft(back, 0.5, 1.0) + 1.5 * n3(math.sin(a) * 2, math.cos(a) * 2, 3)); q = low + (math.pi / 2 - low) * v; x, y = math.sin(a) * 2.2, math.cos(a) * 2.2
                cuff = 0.0055 * soft(v, 0.0, 0.03) * (1 - soft(v, 0.30, 0.34)); slack = soft(v, 0.36, 0.72) * (0.010 + 0.016 * back) * (1 + 0.5 * n3(x, y, 7)); fold = soft(v, 0.36, 0.55) * 0.0050 * (0.4 + back) * math.sin(v * 27 + 3 * n3(x, y, v * 2)) + 0.0022 * n3(x * 2, y * 2, v * 9)
                tip = soft(v, 0.78, 0.97); row.append(mid + way(a, q) * (far(a, q) + (-0.001 if i < -1 else 0.004 + cuff + (slack + fold) * (1 - tip) + 0.013 * tip) * k))
            rows.append(row)
        o = _rows("beanie", rows, cloth)
    else:
        oval = [max(far(a, q) * math.cos(q) for q in np.radians((10, 20, 30))) + 0.004 * k for a in spin]
        for i, (h, wide_) in enumerate(((0.004, 0.96), (0, 1.0), (0.012, 1.0), (0.024, 1.0), (0.033, 1.005), (0.036, 1.02), (0.040, 1.055), (0.045, 1.085), (0.050, 1.095), (0.054, 1.075), (0.057, 1.01), (0.060, 0.90), (0.062, 0.72), (0.062, 0.48), (0.061, 0.24), (0.061, 0.01))):
            row = []
            for j, a in enumerate(spin):
                front = math.cos(a); x, y = math.sin(a) * 2, front * 2; top = soft(h, 0.034, 0.062); w = oval[j] * (wide_ + top * wide_ * (0.045 * n3(x * wide_, y * wide_, h * 30) + 0.02 * n3(x * 3, y * 3, h * 60))); z = 0.030 + 0.012 * front + 0.010 * math.sin(a) + h + top * (0.008 * front - 0.007 * soft(math.sin(a), 0.2, 1) + 0.010 * n3(x * wide_ * 1.3, y * wide_ * 1.3, 5) + 0.003 * n3(x * wide_ * 5, y * wide_ * 5, 9)); row.append(mid + Vector((math.sin(a) * w, -front * w, z * k)))
            rows.append(row)
        brim = lambda u, v: (lambda a, e: (math.sin(a) * e, -math.cos(a) * e, (0.030 + 0.012 * math.cos(a) + 0.010 * math.sin(a) + 0.004 - 0.024 * v * math.cos(a) - 0.006 * v * v + 0.0015 * n3(u * 5, v * 3, 2)) * k))((u - 0.5) * 2 * 1.10, float(np.interp(((u - 0.5) * 2.20) % TAU, np.append(spin, TAU), oval + oval[:1])) - 0.004 * k + (0.046 * v * (1 - 0.72 * abs(2 * u - 1) ** 2.2)) * k)
        lip = kit.grid(brim, 40, 10, 0.0035 * k, black); lip.data.transform(Matrix.Translation(mid)); o = kit.join([_rows("cap", rows, cloth), lip], "cap")
    o.data.transform(Matrix.Scale(1 / k, 4) @ Matrix.Translation(-mid)); return gear.fix(b, o, "Head", (-mid.y / k, 0, mid.z / k))


def _rows(name, rows, mat): n = len(rows[0]); return kit._mesh(name, [p for row in rows for p in row], [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n)], mat, 60)


def foil(name, dark, light): return people.fabric(name, [(a + b) / 2 for a, b in zip(dark, light)], 0.35, 0.9, seed=9)


def threads(t, rest, kind, up=False):
    """Height 0..1 of a knit that runs around the neck (`up`: over a head), of a weave, or of the loops of a towel."""
    if kind == "towel": return t.mul(t.ramp(t.noise(rest, 620.0, 2.0, 0.6), 0.30, 0.72), t.math("ADD", 0.55, t.mul(t.ramp(t.noise(rest, 55.0, 2.0), 0.35, 0.65), 0.45)))
    x, y, z = (t.xyz(rest, i) for i in range(3)); sum_ = lambda a, b: t.math("ADD", a, b); round_ = t.mul(t.math("ARCTAN2", y, x), 0.11); far = t.math("SQRT", sum_(t.mul(x, x), t.mul(y, y))); across = sum_(t.math("SUBTRACT", z, far), t.mul(t.noise(rest, 30.0, 2.0, 0.5), 0.006)); wave = lambda v: sum_(0.5, t.mul(t.math("SINE", v), 0.5))
    if kind == "weave": return t.mul(sum_(wave(t.mul(across, TAU / 0.0013)), wave(t.mul(round_, TAU / 0.0013))), 0.5)
    if up: across, round_ = round_, across
    column = t.mul(across, 1 / 0.0042); half = t.math("ABSOLUTE", t.math("SUBTRACT", t.math("FRACT", column), 0.5)); groove = t.math("POWER", t.math("ABSOLUTE", t.math("SINE", t.mul(column, math.pi))), 0.5); return t.mul(groove, sum_(0.45, t.mul(wave(t.mul(sum_(t.mul(round_, 1 / 0.0035), t.mul(half, 1.3)), TAU)), 0.55)))


def near(objs, neck="knit"):
    """Gear made for a small figure gets folds, threads, scratches and an uneven skin. `neck`: what the scarf is, knit, weave (a torn sheet) or towel."""
    folds = bpy.data.textures.new("folds", "CLOUDS"); folds.noise_scale = 0.030; folds.noise_depth = 2; seen = set(); lie = bpy.data.objects.new("lie", None); bpy.context.scene.collection.objects.link(lie); lie.scale = (2.6, 2.6, 0.85)
    for o in objs:
        if o.type not in ("MESH", "CURVE"): continue
        pinned = o.type == "MESH" and "rest" in o.data.attributes; name = o.name.split(".")[0]; soft = name in KNIT + WOVEN; kind = (neck if name.startswith("scarf") else "knit") if name in KNIT else "weave"
        if name in ("helmet", "hard") and not soft: m = o.modifiers.new("fine", "SUBSURF"); m.levels = m.render_levels = 2; [setattr(f, "use_smooth", True) for f in o.data.polygons]
        if soft: m = o.modifiers.new("fine", "SUBSURF"); m.levels = m.render_levels = 2; m = o.modifiers.new("folds", "DISPLACE"); m.texture = folds; m.texture_coords = "OBJECT"; m.texture_coords_object = lie; m.strength = {"cap": 0.004, "beanie": 0.004, "collar": 0.005, "kerchief": 0.006, "knit": 0.004, "knot": 0.003, "shirt": 0.008, **FOLDS}.get(name, 0.015); m.mid_level = 0.1 if name.startswith("scarf") else 0.5
        for slot in o.material_slots:
            m = slot.material; p = m and kit.principled(m)
            if not p or p.inputs["Emission Strength"].default_value > 0.2: continue
            if soft: m = slot.material = m.copy(); p = kit.principled(m)
            elif m.name in seen: continue
            seen.add(m.name); t = kit.Tree(m); rest = t.node("Attribute", 1, {"attribute_name": "rest"}) if pinned else t.node("TexCoord", 3); mid, fine = t.noise(rest, 26.0, 3.0, 0.55), t.noise(rest, 340.0, 3.0, 0.6); hard = p.inputs["Metallic"].default_value > 0.4
            scratch = t.ramp(t.noise(t.node("Mapping", Vector=rest, Rotation=(0.4, 0.7, 0.2), Scale=(1, 1, 0.05)), 190.0, 3.0), 0.60, 0.66); v = t.mul(t.math("ADD", 0.66, t.mul(t.ramp(mid, 0.30, 0.72), 0.52)), t.math("ADD", 0.90, t.mul(fine, 0.20)))
            if soft: line = threads(t, rest, kind, name in ("beanie", "knit")); a, d = {"knit": (0.70, 0.42), "towel": (0.66, 0.60), "weave": (0.84, 0.22)}[kind]; v = t.mul(v, t.math("ADD", a, t.mul(line, d)))
            c = t.mix(1.0, t.source(p.inputs["Base Color"]), t.node("CombineColor", _0=v, _1=v, _2=v), "MULTIPLY"); c = t.mix(t.mul(scratch, 0.45), c, (0.34, 0.33, 0.31, 1)) if hard else c; t.put(p.inputs["Base Color"], c)
            if soft: [m.node_tree.links.remove(l) for l in list(p.inputs["Roughness"].links)]; p.inputs["Roughness"].default_value = 0.95; p.inputs["Specular IOR Level"].default_value = 0.15; p.inputs["Sheen Weight"].default_value = 0.25; p.inputs["Sheen Roughness"].default_value = 0.6; t.put(p.inputs["Normal"], t.node("Bump", Strength=0.9, Distance={"knit": 0.0013, "towel": 0.0022, "weave": 0.0003}[kind], Height=line)); continue
            t.put(p.inputs["Roughness"], t.math("ADD", t.mul(t.source(p.inputs["Roughness"]), 0.75), t.mul(mid, 0.28)))
            old = t.source(p.inputs["Normal"]) if p.inputs["Normal"].is_linked else None; bump = t.node("Bump", Strength=0.10 if hard else 0.30, Distance=0.0015, Height=t.math("ADD", t.mul(fine, 0.7), t.mul(mid, 0.6))); old and t.put(bump.node.inputs["Normal"], old); t.put(p.inputs["Normal"], bump)


def chin(b, bare=False):
    """A mask or helmet that belongs to the avatar leaves the face: the mask hangs under the chin, the helmet goes."""
    me = b.mesh.data; slot = {m.name.split(".")[0].split("_")[-1]: i for i, m in enumerate(me.materials) if m}; faces_ = lambda n: [f for f in me.polygons if n in slot and f.material_index == slot[n]]
    down = {v for f in faces_("mask") for v in f.vertices}
    if down:
        co = [me.vertices[i].co.copy() for i in down]; mid = sum(co, Vector()) / len(co); turn = Matrix.Translation(mid + at(0.012, 0, -0.150) * b.tall) @ Matrix.Rotation(math.radians(20), 4, "X") @ Matrix.Translation(-mid)
        for i in down: me.vertices[i].co = turn @ me.vertices[i].co
    for n in ("helmet", "flashlight", *(("cap", "hat", "headset", "veil") if bare else ())):
        for v in {v for f in faces_(n) for v in f.vertices}: me.vertices[v].co = at(0, 0, 1.0) * b.tall
    print("CHIN", sorted(slot), len(down))


def collar(t, mat, up):
    """A coat collar around the neck: turned up, or folded down over the shoulders."""
    b, k = t.b, t.b.tall; tree = t.cloth(gear.TORSO); cy = b.head["Neck"].y; n, m = 90, 22; co = []; soft = lambda x: x * x * (3 - 2 * x)
    for i in range(n):
        a = math.radians(26 + 308 * i / (n - 1)); w = abs(math.degrees(a) - 180) / 154; base = t.z(1.492 - 0.050 * soft(w)); r = max(t.radius(math.degrees(a), t.z(1.52), ("Neck", "Head")), 0.052 * k) + (0.010 + 0.012 * w) * k; end = 1 - 0.55 * max(0, (w - 0.90) / 0.10) ** 2
        for j in range(m):
            s = j / (m - 1); f = 0.004 * k * (kit.noise3(math.sin(a) * 2.4, math.cos(a) * 2.4, s * 2) + 0.6 * kit.noise3(math.sin(a) * 7, math.cos(a) * 7, s * 3))
            if up: d, h = r + (0.006 + 0.030 * s ** 1.5) * k + f, base + (0.080 * s * end + 0.010 * kit.noise3(math.sin(a) * 1.5, math.cos(a) * 1.5, 4) * s) * k
            else:
                q = max(0, (s - 0.30) / 0.70); d = r + (0.004 + 0.012 * soft(min(1, s / 0.30)) + (0.052 + 0.020 * w) * q) * k + f; h = base + (0.030 * soft(min(1, s / 0.30)) - (0.072 + 0.030 * soft(w)) * q * end) * k
            p = Vector((math.sin(a) * d, cy - 0.006 * k - math.cos(a) * d * 1.05, h)); co.append(t.over(tree, p, 0.007 * k) if not up and s > 0.45 else p)
    co = np.array([tuple(p) for p in co]); faces_ = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    return t.sew("collar", co, faces_, t.borrow(co, ("Neck", "Spine2", "L Clavicle", "R Clavicle"), 20, 0.05), mat, 0.005 * k)


def tie(b):
    """Long hair that belongs to the avatar goes flat on the skull and the neck; strands take its place."""
    me = b.mesh.data; k = b.tall; h = b.head["Head"]; top = b.mesh.vertex_groups
    for v in me.vertices:
        g = max(v.groups, key=lambda g: g.weight, default=None)
        if not g or not top[g.group].name.endswith("Head"): continue
        x, y, z = v.co.x / k, (v.co.y - h.y) / k, (v.co.z - h.z) / k; r = math.hypot(x, y)
        if y < -0.015 or (abs(y) < 0.030 and 0.03 < z < 0.12): continue
        far = float(np.interp(z, (-0.12, -0.04, 0.03, 0.09, 0.16, 0.22), (0.052, 0.058, 0.082, 0.096, 0.088, 0.05)))
        if r > far: v.co.x *= far / r; v.co.y = h.y + (v.co.y - h.y) * far / r


def stage(s, rnd, head, shift, tall, k, key, edge, back, side, high=0.62):
    """Eye, lamps and night around a head. `k` is the size of the sitter against a person."""
    cam = bpy.data.cameras.new("eye"); cam.lens = 85; cam.sensor_fit = "VERTICAL"; cam.sensor_height = 30; cam.dof.use_dof = True; cam.dof.aperture_fstop = 2.0; eye = bpy.data.objects.new("eye", cam); s.collection.objects.link(eye); s.camera = eye
    far = tall * 85 / 30; aim = head + shift; soft = tuple(0.62 * c + 0.38 * max(key) for c in key); lit = lambda at, to, size, power, color, beam=180: lamp(head + Vector(at) * k, head + Vector(to) * k, size * k, power * k * k, color, beam)
    eye.location = aim + Vector((0, -far, 0.02)); eye.rotation_euler = (aim - eye.location).to_track_quat("-Z", "Y").to_euler(); cam.dof.focus_distance = far - 0.085
    lit((0.85 * side, -1.05, high), (0, 0, 0.03), 0.22, 26, soft, 46); lit((-0.70 * side, 0.70, 0.42), (0, 0, 0), 0.30, 11, edge, 70); lit((-1.0 * side, -1.4, -0.1), (0, 0, 0), 1.2, 1.5, edge, 90); lit((0.55 * side, 0.8, -0.1), (0, 0, -0.15), 0.3, 2.2, key)
    wall = kit.grid(lambda u, v: ((u - 0.5) * 9, 4.6 + 0.5 * kit.noise3(u * 3, v * 3), v * 5), 20, 12); wall.data.materials.append(kit.paint("wall", (0.085, 0.095, 0.095), vary=0.7))
    lamp(head + Vector((1.6 * side, 3.0, 0.9)), head + Vector((0.9 * side, 4.6, 0.2)), 0.7, 17, back[0]); lamp(head + Vector((-1.7 * side, 3.2, -0.6)), head + Vector((-1.0 * side, 4.6, -0.3)), 0.8, 9, edge)
    slope, low = rnd.uniform(-0.16, 0.16), rnd.uniform(0.12, 0.26)
    for i in range(15):   # a string of lamps far behind, and a few windows, out of focus
        c = back[i % len(back)]; m = kit.paint(f"bulb{i}", c, glow=1.0); g = kit.principled(m); g.inputs["Emission Color"].default_value = (*c, 1); g.inputs["Emission Strength"].default_value = rnd.uniform(1.0, 3.4) * (1.0 if i < 9 else 0.5)
        if i < 9: u = (i - 4) / 5.5 + rnd.uniform(-0.03, 0.03); at = (head.x + u * 0.95, 2.6 + 0.35 * u, head.z + low + slope * u + 0.20 * u * u)
        else: at = (head.x + rnd.uniform(-0.8, 0.8), rnd.uniform(2.4, 3.9), head.z - rnd.uniform(0.10, 0.55))
        kit.ball(rnd.uniform(0.008, 0.015), at, mat=m)


def shoot(s, name, draft):
    out = (kit.SOURCES / "icons/out" if sys.platform == "darwin" else Path(tempfile.gettempdir())) / f"portrait_{name}.exr"; s.render.filepath = str(out); bpy.ops.render.render(write_still=True); finish(name, out, draft)
    if sys.platform != "darwin": out.unlink()   # jobs side by side would each carry it home


def sit_hand(name, draft=False):
    """A hand of hands.py. The picture looks at one part of it."""
    import hands
    key, edge, back, side, yaw, anim, part, drop, tall = HANDS[name]; who = name.removeprefix("class_"); rnd = random.Random(name); s = room(32 if draft else 72); hands.lit.__globals__["_lit"].clear(); rig, poses, _ = hands.HANDS[who]()
    poses[anim](1 / hands.FRAMES[anim][0]); rig.root.rotation_euler = (0, 0, math.radians(yaw - 90)); bpy.context.view_layer.update(); near(rig.root.children_recursive); head = rig.o[part].matrix_world.translation.copy()
    stage(s, rnd, head, Vector((drop[0], 0, -drop[1])), tall, tall / 0.62, key, edge, back, side); shoot(s, name, draft)


# age, hair and temper of each: see faces.py. `look_at` turns the eyes in degrees, to the sitter's left and up
LIVES = {
    # hears a cylinder miss in her sleep
    "ines": dict(tone="#a9785c", age=dict(fore=0.7, frown=0.9, crow=1.0, bags=1.25, naso=0.9, mouth=0.5, neck=0.7), mood=dict(AK_01_BrowDownLeft=0.25, AK_02_BrowDownRight=0.40, AU_41_LidDroop=0.50, AU_24_LipPressor=0.10, AK_30_MouthFrownLeft=0.55, AK_31_MouthFrownRight=0.40, AU_15_LipCornerDepressor=0.35), mane=dict(style="back", long=0.07, stray=0.05), hair="#33261c", grey=0.12, dirt=0.8, iris="#4d4a32", look_at=(6, 0), even=0.15, tired=1.0),
    # has not slept since the week before
    "teo": dict(edge=0.5, tone="#b0866b", age=dict(fore=0.7, frown=0.6, crow=0.8, bags=1.4, naso=0.7, neck=0.4), mood=dict(AU_41_LidDroop=0.9, AK_03_BrowInnerUp=0.45, AK_25_JawOpen=0.04, AK_30_MouthFrownLeft=0.25, AK_31_MouthFrownRight=0.35), mane=dict(style="swept", long=0.055, curl=0.0028, wave=0.05, locks=70, lift=(0.0008, 0.0055), k=0.85, wet=0.5), hair="#3c2c21", dirt=0.35, tired=1.0, beard=dict(n=24000, long=0.0024, thick=0.00006), look_at=(-10, -4), shadow=0.9, even=0.15),
    # asleep for five years, and sorry to be late
    "mirela": dict(dim=0.80, tone="#a5836f", age=dict(fore=0.2, crow=0.35, bags=0.85, naso=0.35, neck=0.3), mood=dict(AK_03_BrowInnerUp=0.6, AK_21_EyeWideLeft=0.15, AK_22_EyeWideRight=0.15, AK_25_JawOpen=0.06, AU_15_LipCornerDepressor=0.15), mane=dict(style="down", long=0.09, lift=(0.0005, 0.004), stray=0.06, k=0.45), hair="#1c1512", dirt=0.35, cold=0.6, tired=1.0, lips=0.85, iris="#4a3524", look_at=(8, 2)),
    # counts, and has counted you
    "odile": dict(tone="#a88169", age=dict(fore=0.5, frown=0.5, crow=0.8, bags=0.75, naso=0.75, mouth=0.6, neck=0.7), mood=dict(AK_01_BrowDownLeft=0.2, AK_05_BrowOuterUpRight=0.35, AK_19_EyeSquintLeft=0.35, AK_20_EyeSquintRight=0.25, AU_24_LipPressor=0.45), mane=dict(style="down", long=0.09, stray=0.05), hair="#5d5145", grey=0.35, dirt=0.3, lips=0.95, iris="#5c6b74", look_at=(-9, 0)),
    # weighs things by hand
    "bram": dict(edge=0.6, tone="#5a3b2d", age=dict(fore=0.7, frown=0.7, crow=0.7, bags=0.7, naso=0.7, neck=0.6), mood=dict(AK_01_BrowDownLeft=0.3, AK_02_BrowDownRight=0.3, AU_41_LidDroop=0.25, AK_31_MouthFrownRight=0.2), mane=dict(style="out", long=0.013, curl=0.0016, wave=0.006, locks=9, lift=(0.0004, 0.0025), k=0.6, stand=0.2, wet=0.3), hair="#1a1512", grey=0.18, dirt=0.8, shine=0.9, beard=dict(n=11000, long=0.005, full=True, curl=0.0012), look_at=(8, -2), shadow=0.5),
    # talks to compressors
    "sunhee": dict(edge=0.35, neck="towel", body="Female_Adult_11", tone="#b58d66", age=dict(fore=0.35, frown=0.45, crow=0.6, bags=0.6, naso=0.5, mouth=0.2, neck=0.4), mood=dict(AK_19_EyeSquintLeft=0.3, AK_20_EyeSquintRight=0.45, AK_01_BrowDownLeft=0.3, AK_34_MouthLowerDownLeft=0.1, AK_33_MouthLeft=0.2), mane=dict(style="back", long=0.075, stray=0.06), hair="#17120f", dirt=0.7, iris="#2e2018", look_at=(-8, 0)),
    # listens to where a note went
    "anselm": dict(tone="#b28a74", age=dict(fore=0.9, frown=0.4, crow=1.0, bags=1.0, naso=1.0, mouth=0.9, neck=1.0), mood=dict(AK_03_BrowInnerUp=0.35, AU_41_LidDroop=0.40, AU_18_LipPuckerer=0.15, AK_30_MouthFrownLeft=0.1), mane=dict(style="out", long=0.030, lift=(0.0008, 0.004), stray=0.05, k=0.6), dirt=0.35, brow=(0.16, 0.145, 0.13), grey=0.9, beard=dict(n=27000, long=0.004), iris="#4c585c", look_at=(14, 9), shadow=0.4),
    # was not asleep, was checking the ground
    "wick": dict(edge=0.7, tone="#b48c6e", age=dict(bags=0.45, naso=0.15), mood=dict(AK_03_BrowInnerUp=0.5, AK_04_BrowOuterUpLeft=0.3, AK_19_EyeSquintLeft=0.15, AK_33_MouthLeft=0.15, AK_30_MouthFrownLeft=0.25, AU_41_LidDroop=0.2), mane=dict(style="swept", long=0.036, curl=0.002, wave=0.04, locks=55, lift=(0.0006, 0.004), k=0.8, wet=0.4), hair="#3b2a1c", dirt=0.8, beard=dict(n=6600, long=0.003), iris="#66705a", even=0.15, look_at=(-20, -3), shadow=0.35),
    # sells you the other boot
    "dov": dict(tone="#a2775f", age=dict(fore=0.75, frown=0.5, crow=0.9, bags=0.9, naso=0.8, mouth=0.3, neck=0.7), mood=dict(AK_05_BrowOuterUpRight=0.5, AK_01_BrowDownLeft=0.2, AK_19_EyeSquintLeft=0.25, AK_31_MouthFrownRight=0.10, AU_41_LidDroop=0.2), bald=True, dirt=0.35, shine=0.9, grey=0.35, beard=dict(n=33000, long=0.0022), iris="#4b3a26", even=0.15, look_at=(8, 0), shadow=1.0),
    # keeps a harbor without water
    "pilar": dict(tie=True, body="Female_Adult_15", tone="#94694f", age=dict(fore=0.7, frown=0.6, crow=1.0, bags=0.8, naso=0.8, mouth=0.7, neck=0.8), mood=dict(AK_19_EyeSquintLeft=0.4, AK_20_EyeSquintRight=0.4, AU_24_LipPressor=0.4, AK_31_MouthFrownRight=0.15), mane=dict(style="back", long=0.07, stray=0.05, low=True), hair="#6e6a64", grey=0.7, brow=(0.075, 0.065, 0.055), dirt=0.35, iris="#485356", look_at=(-9, 1)),
    # was the clinic's, and is not over it
    "yusra": dict(tone="#a57d60", cloth="#666b70", age=dict(fore=0.4, frown=0.6, crow=0.8, bags=1.0, naso=0.8, mouth=0.4, neck=0.3), mood=dict(AK_03_BrowInnerUp=0.55, AU_41_LidDroop=0.35, AU_24_LipPressor=0.25), dirt=0.2, tired=1.0, lips=0.8, iris="#3d2a1b", look_at=(5, -2)),
    # will read you the clause
    "hollis": dict(tone="#b8957d", age=dict(fore=0.8, frown=0.6, crow=1.0, bags=1.0, naso=0.9, mouth=0.9, neck=1.0), mood=dict(AK_04_BrowOuterUpLeft=0.4, AK_03_BrowInnerUp=0.2, AU_41_LidDroop=0.3, AU_24_LipPressor=0.5), mane=dict(style="out", long=0.010, lift=(0.0003, 0.002), stray=0.0, stand=0.25, k=0.2), hair="#8a857c", grey=0.8, brow=(0.13, 0.12, 0.105), dirt=0.25, iris="#71828a", beard=dict(n=15000, long=0.0012), line=305, look_at=(-6, 0), shadow=0.5),
    "class_warden": dict(neck="weave", body="Female_Adult_02", tone="#8f6549", age=dict(fore=0.55, frown=0.8, crow=0.7, bags=0.7, naso=0.6, mouth=0.35, neck=0.5), mood=dict(AK_01_BrowDownLeft=0.45, AK_02_BrowDownRight=0.45, AK_19_EyeSquintLeft=0.2, AU_24_LipPressor=0.4, AK_23_JawForward=0.15), mane=dict(style="back", long=0.07, stray=0.04), hair="#211a16", grey=0.15, dirt=0.8, iris="#3b2b1c", scarf=-0.022, look_at=(7, 0)),
    "class_breaker": dict(body="Male_Adult_05", tone="#a0745b", age=dict(fore=0.8, frown=0.8, crow=0.8, bags=0.9, naso=0.7, neck=0.6), mood=dict(AK_01_BrowDownLeft=0.3, AK_02_BrowDownRight=0.4, AU_41_LidDroop=0.4), mane=dict(style="swept", long=0.024, lift=(0.0005, 0.003), locks=40, k=0.7, wet=0.4), grey=0.55, dirt=1.0, shine=0.9, beard=dict(n=16000, long=0.020, full=True, curl=0.0015), iris="#46504f", look_at=(-6, -1), shadow=0.4),
    "class_outrider": dict(tone="#a88365", age=dict(fore=0.2, crow=0.7, bags=0.5, naso=0.3), mood=dict(AK_19_EyeSquintLeft=0.6, AK_20_EyeSquintRight=0.45, AK_01_BrowDownLeft=0.2, AU_24_LipPressor=0.2), mane=dict(style="back", long=0.06, stray=0.08), hair="#6b5133", dirt=0.8, cold=0.8, iris="#4d5b60", look_at=(16, 2)),
    "class_operator": dict(neck="towel", tone="#b08a72", age=dict(fore=0.15, frown=0.35, crow=0.3, bags=0.8, naso=0.3), mood=dict(AU_41_LidDroop=0.3, AK_01_BrowDownLeft=0.3, AK_33_MouthLeft=0.15, AU_24_LipPressor=0.15), mane=dict(style="back", long=0.07, stray=0.07), hair="#2b2019", dirt=0.5, tired=0.9, lips=0.95, iris="#46513c", even=0.15, look_at=(-7, -3)),
    "class_burner": dict(tone="#8a5f45", age=dict(fore=0.6, frown=0.7, crow=0.7, bags=0.7, naso=0.5), mood=dict(AK_19_EyeSquintLeft=0.4, AK_20_EyeSquintRight=0.55, AK_01_BrowDownLeft=0.35, AK_02_BrowDownRight=0.3, AU_15_LipCornerDepressor=0.2), mane=dict(style="out", long=0.04, curl=0.003, wave=0.03, lift=(0.001, 0.009), k=0.6), hair="#1b1512", dirt=1.0, shine=1.0, beard=dict(n=16000, long=0.012, full=True, curl=0.0015), iris="#4a3a26", look_at=(6, 0), shadow=0.7),
    "class_medic": dict(neck="weave", tone="#83604b", age=dict(fore=0.35, frown=0.4, crow=0.45, bags=0.95, naso=0.35), mood=dict(AK_03_BrowInnerUp=0.45, AU_41_LidDroop=0.45, AK_30_MouthFrownLeft=0.2), mane=dict(style="out", long=0.020, curl=0.0016, wave=0.012, lift=(0.0005, 0.0035), locks=40, k=0.8, wet=0.3), hair="#1f1814", dirt=0.6, tired=1.0, beard=dict(n=10000, long=0.0035), iris="#3f3021", even=0.15, look_at=(-6, -2), shadow=0.8),
}


# ---------------------------------------------------------------- everybody else

# lamp, edge, lights behind
NIGHTS = {"warm": (WARM, COLD, (WARM, SODIUM, WARM)), "sodium": (SODIUM, COLD, (SODIUM, WARM, SODIUM)), "fire": (FIRE, COLD, (FIRE, SODIUM, FIRE)), "white": (WHITE, WARM, (WARM, TEAL, WARM)), "dock": (SODIUM, COLD, (SODIUM, COLD, SODIUM)), "neon": (WARM, TEAL, (WARM, TEAL, SODIUM)), "snow": (WARM, COLD, (RED, COLD, WHITE)), "beacon": (FIRE, COLD, (RED, WARM, COLD)), "screen": (WHITE, COLD, (WHITE, COLD, WHITE))}
MOODS = {
    "tired": dict(AU_41_LidDroop=0.55, AK_03_BrowInnerUp=0.30, AK_30_MouthFrownLeft=0.30, AK_31_MouthFrownRight=0.25), "stern": dict(AK_01_BrowDownLeft=0.40, AK_02_BrowDownRight=0.40, AU_24_LipPressor=0.35, AU_41_LidDroop=0.15),
    "wary": dict(AK_19_EyeSquintLeft=0.35, AK_20_EyeSquintRight=0.25, AK_01_BrowDownLeft=0.30, AU_24_LipPressor=0.20), "sad": dict(AK_03_BrowInnerUp=0.60, AU_41_LidDroop=0.35, AU_15_LipCornerDepressor=0.30),
    "dry": dict(AK_05_BrowOuterUpRight=0.40, AU_24_LipPressor=0.30, AK_33_MouthLeft=0.15, AK_19_EyeSquintLeft=0.20), "mild": dict(AK_03_BrowInnerUp=0.35, AU_24_LipPressor=0.12, AU_41_LidDroop=0.25), "lost": dict(AK_03_BrowInnerUp=0.50, AK_25_JawOpen=0.05, AK_21_EyeWideLeft=0.12, AK_22_EyeWideRight=0.12)}
MANES = {
    "knot": dict(style="back", long=0.07, stray=0.05), "low": dict(style="back", long=0.07, stray=0.05, low=True), "bob": dict(style="down", long=0.085, lift=(0.0005, 0.004), stray=0.05, k=0.5, wet=0.2), "short": dict(style="out", long=0.022, lift=(0.0005, 0.003), stray=0.04, locks=40, k=0.7, wet=0.3), "swept": dict(style="swept", long=0.040, curl=0.002, wave=0.04, locks=55, lift=(0.0006, 0.004), k=0.8, wet=0.4),
    "crop": dict(style="out", long=0.010, lift=(0.0003, 0.002), stray=0.0, stand=0.25, k=0.2), "curl": dict(style="out", long=0.030, curl=0.0024, wave=0.03, lift=(0.0008, 0.007), locks=16, k=0.65, wet=0.2)}
BEARDS = {"day": dict(n=18000, long=0.0022), "week": dict(n=16000, long=0.006, full=True, curl=0.0008), "full": dict(n=16000, long=0.018, full=True, curl=0.0015), "long": dict(n=60000, long=0.042, full=True, curl=0.0022)}
# who: (figure on the map, head, night, side of the lamp, years, skin, hair, colour of the hair, temper, what else)
FOLK = {
    "joss": ("guard_1", "Military_Male_02", "sodium", 1, 52, "#966a51", "crop", "#4a4038", "stern", dict(grey=0.5, beard="day")), "pell": ("settler_12", "Medical_Female_03", "white", -1, 60, "#a0765f", "low", "#55483c", "tired", dict(grey=0.75, cold=0.8, lips=0.12, even=0.4, tired=1.4, age=dict(fore=1.7, frown=1.3, crow=2.2, bags=2.5, naso=2.1, mouth=1.6, neck=1.6))),
    "nkechi": ("settler_5", "Medical_Female_01", "warm", -1, 50, "#45352d", "knot", "#17110e", "wary", dict(grey=0.35, shine=0.4, even=0.4, lips=0.2, age=dict(fore=1.2, frown=0.9, crow=1.4, bags=1.6, naso=1.4, mouth=0.9, neck=1.1))), "petra": ("settler_2", "Female_Adult_14", "warm", 1, 43, "#754f3d", "short", "#2b1e17", "dry", dict(look_at=(6, 12))),
    "marisol": ("settler_2", "Female_Party_02", "sodium", -1, 36, "#6d4737", "curl", "#1a1310", "tired", dict(dirt=1.0)), "sixtyone": ("settler_4", "Business_Male_05", "screen", 1, 41, "#8a6048", "crop", "#1c1613", "mild", {}),
    "oren": ("settler_6", "Medical_Male_03", "dock", -1, 63, "#a97a60", "crop", "#7a746a", "sad", dict(grey=0.8, beard="week")), "benno": ("settler_4", "Male_Adult_18", "neon", 1, 46, "#6a4635", "crop", "#15110f", "dry", dict(grey=0.25, beard="day")),
    "ama": ("settler_5", "Pilot_Female_02", "dock", -1, 49, "#553930", "knot", "#18120f", "stern", dict(grey=0.3)), "rurik": ("settler_11", "Construction_Male_05", "fire", 1, 59, "#a07257", "crop", "#5c5248", "tired", dict(grey=0.7, beard="week")),
    "lio": ("settler_1", "Business_Male_01", "white", -1, 34, "#a2724f", "swept", "#2a1e17", "lost", dict(beard="day")), "fenn": ("settler_4", "Male_Adult_20", "snow", 1, 44, "#8d6146", "short", "#3a2b20", "wary", dict(hat=("cap", "#4b4234"), look_at=(-8, -9))),
    "marguerite": ("settler_7", "Medical_Female_02", "beacon", -1, 66, "#a0735a", "low", "#8a857c", "stern", dict(grey=0.8, cover="#4a4540")), "oksana": ("settler_12", "Female_Adult_08", "warm", 1, 51, "#a87c65", "low", "#6d5a44", "dry", dict(grey=0.3)),
    "tomas": ("settler_1", "Wood_Male_01", "snow", -1, 57, "#98694a", "short", "#4a4038", "wary", dict(grey=0.6, beard="full", dirt=1.0)), "ilse": ("unlit", "Sports_Female_01", "beacon", 1, 48, "#a37a66", "low", "#4a4038", "sad", dict(grey=0.4, dim=0.62, dirt=1.0, look_at=(-6, -18))),
    "halloran": ("settler_7", "Pilot_Female_01", "white", 1, 76, "#b08a74", "short", "#a09b92", "stern", dict(grey=0.95, dirt=0.15)), "nineteen": ("settler_1", "Male_Adult_11", "screen", -1, 49, "#ab7c5d", "crop", "#5a4c3e", "mild", dict(grey=0.4, beard="day")),
    "hw_settler_1": ("settler_7", "Female_Adult_13", "white", -1, 73, "#a0735a", "short", "#74767a", "wary", dict(grey=0.9)), "hw_settler_2": ("settler_4", "Male_Adult_04", "fire", 1, 38, "#7a503b", "curl", "#16110e", "sad", dict(beard="week")),
    "hw_settler_3": ("settler_3", "Female_Adult_08", "fire", -1, 47, "#ad8468", "low", "#3a2a20", "dry", dict(grey=0.25)), "hw_settler_4": ("settler_6", "Gardener_Male_01", "fire", 1, 64, "#a97a60", "crop", "#8a857c", "sad", dict(grey=0.8, beard="week")),
    "hw_settler_5": ("settler_4", "Male_Adult_17", "sodium", -1, 39, "#8d6146", "short", "#1d1613", "wary", dict(beard="week")), "hw_settler_6": ("settler_7", "Business_Female_04", "sodium", 1, 68, "#a5795f", "bob", "#7d766c", "dry", dict(grey=0.7)),
    "hw_settler_7": ("settler_11", "Construction_Male_04", "warm", -1, 45, "#a07257", "crop", "#3a2c22", "tired", dict(beard="week", dirt=1.0)), "hw_settler_8": ("settler_10", "Male_Adult_16", "sodium", 1, 37, "#7c5341", "crop", "#2a201a", "dry", dict(beard="day", dirt=1.0, wide=0.032, shine=0.5)),
    "hw_settler_9": ("guard_2", "Sports_Female_02", "sodium", -1, 31, "#a77f66", "low", "#231a15", "wary", {}), "hw_settler_10": ("guard_1", "Male_Adult_07", "warm", 1, 46, "#966a51", "short", "#30251d", "sad", dict(grey=0.2, beard="week")),
    "hw_settler_11": ("settler_9", "Female_Adult_01", "white", 1, 19, "#a98268", "knot", "#4a3424", "sad", {}), "hw_settler_12": ("settler_14", "Male_Adult_10", "white", -1, 35, "#a98a6b", "short", "#15110f", "tired", dict(cold=1.0, dirt=0.3)),
    "hw_settler_13": ("settler_3", "Female_Adult_17", "neon", -1, 33, "#ad8468", "low", "#6b5133", "mild", dict(hat=("cap", "#4d4636"), dirt=0.9)), "hw_settler_14": ("bundle", "Female_Adult_12", "warm", 1, 14, "#a98268", "low", "#2f231b", "lost", dict(dim=0.60, look_at=(4, 6), close=0.92)),
    "sr_settler_1": ("settler_15", "Male_Adult_13", "snow", 1, 63, "#ad8a74", "crop", "#8a857c", "mild", dict(grey=0.8, beard="day")), "sr_settler_2": ("settler_5", "Business_Female_01", "fire", -1, 52, "#5a3c31", "crop", "#241b17", "sad", dict(grey=0.4)),
    "sr_settler_3": ("settler_11", "Construction_Male_02", "beacon", -1, 58, "#a07257", "crop", "#6a6056", "mild", dict(grey=0.7, beard="day", look_at=(12, 7))), "sr_settler_4": ("guard_2", "Security_Female_01", "snow", 1, 29, "#a77f66", "low", "#4e3a28", "wary", {}),
    "sr_settler_5": ("settler_6", "Delivery_Male_01", "snow", -1, 44, "#a9806a", "short", "#2e231c", "tired", dict(grey=0.2, beard="full", cold=1.0)), "sr_settler_6": ("settler_9", "Female_Adult_03", "beacon", 1, 18, "#a07a5c", "knot", "#17120f", "mild", {}),
    "sr_settler_7": ("settler_2", "Female_Adult_05", "warm", -1, 45, "#6f4a39", "bob", "#1d1512", "dry", dict(grey=0.15)),
    "th_settler_1": ("guard_2", "Military_Female_01", "dock", -1, 36, "#a77f66", "low", "#3a2b20", "sad", {}), "th_settler_2": ("settler_6", "Pilot_Male_02", "warm", 1, 61, "#a97a60", "crop", "#6e675d", "tired", dict(grey=0.7, beard="day")),
    "th_settler_3": ("settler_12", "Construction_Female_01", "warm", -1, 41, "#9c7058", "low", "#2a1f19", "sad", dict(wide=0.032)), "th_settler_4": ("settler_6", "Security_Male_01", "dock", -1, 67, "#a5765a", "crop", "#9a958c", "lost", dict(grey=0.9, beard="week")),
    "th_settler_5": ("settler_9", "Sports_Female_01", "neon", 1, 24, "#ad8870", "short", "#7a6242", "stern", dict(dirt=0.9, wide=0.034, hang=(45, 0.024))), "th_settler_6": ("settler_14", "Male_Adult_15", "warm", 1, 43, "#92684c", "short", "#1a1411", "dry", dict(beard="week")),
    "th_settler_7": ("settler_3", "Business_Female_04", "neon", -1, 52, "#ad8468", "knot", "#4a3d32", "wary", dict(grey=0.35)), "th_settler_8": ("guard_1", "Military_Male_06", "dock", 1, 53, "#5f4032", "crop", "#1a1512", "mild", dict(grey=0.5, beard="day")),
    "th_settler_9": ("settler_2", "Medical_Female_02", "sodium", 1, 50, "#714c3a", "bob", "#211814", "tired", dict(grey=0.3)), "th_settler_10": ("settler_12", "Chef_Female_01", "fire", -1, 46, "#a57a5c", "low", "#1b1512", "mild", dict(grey=0.15)),
    "th_settler_11": ("settler_3", "Female_Adult_01", "dock", 1, 61, "#b08870", "knot", "#8d8578", "stern", dict(grey=0.8, scarf=-0.010)), "th_settler_12": ("settler_2", "Military_Female_02", "white", -1, 39, "#64422f", "knot", "#19130f", "dry", {}),
    "th_settler_13": ("settler_9", "Female_Adult_12", "neon", -1, 17, "#a98268", "low", "#2f231b", "sad", {}), "th_settler_14": ("guard_2", "Female_Adult_17", "neon", 1, 42, "#a77f66", "low", "#5a4632", "stern", {}),
    "th_settler_15": ("settler_2", "Sports_Female_02", "sodium", -1, 53, "#6f4a39", "knot", "#2a201a", "wary", dict(grey=0.5)), "th_settler_16": ("settler_13", "Police_Male_01", "dock", 1, 27, "#835a45", "short", "#17120f", "mild", dict(beard="day")),
    "th_settler_17": ("settler_8", "Male_Adult_14", "white", -1, 74, "#a97c64", "crop", "#9a958c", "sad", dict(grey=0.95, beard="long")),
    "returns": ("attendant", "Female_Adult_02", "screen", 1, 38, "#b09a88", "knot", "#3a2e26", "mild", dict(cold=0.9, dirt=0.25, wide=0.030, hang=(45,))), "dock": ("attendant", "Male_Adult_20", "screen", -1, 47, "#b39d8b", "crop", "#4a4038", "stern", dict(grey=0.3, cold=0.9, dirt=0.35, beard="day")),
    "clerk": ("attendant", "Male_Adult_08", "screen", 1, 55, "#b39d8b", "short", "#6e675d", "tired", dict(grey=0.6, cold=0.9, dirt=0.2)), "carrier": ("attendant", "Sports_Male_04", "screen", -1, 42, "#ae9886", "swept", "#2f2620", "lost", dict(cold=0.9, dirt=0.2)),
}


def bundle(b, t, M, f):
    """Somebody deep in a coat."""
    coat = people.fabric("hood", people.rgb("#33291f"), 0.6, 1.3, people.rgb("#3d3a2e"), seed=31); people.face(b, 0.8); t.hood("hood", coat, 0.030, 74, 1.38, 0.0, seed=7, cowl=0.040, brow=46); t.wrap("blanket", coat, 1.49, 0.80, 0.045, bones=people.TORSO + ("L UpperArm", "R UpperArm"), front=20, flare=0.08, folds=0.018, waves=7, skirt=False, seed=9)


# straps and plates that end in the picture; and the shirt under the coat of a figure, by the colour of its sheet
LOOSE = ("sling", "tie", "apron_bib", "box", "pouch", "satchel", "lamp", "rifle", "visor", "desk", "cord", "beard")
SHIRTS = {"guard_2": "#4a4a42", "hw_settler_8": "#4b4438", "settler_2": "#42352c", "settler_5": "#3b3a44", "settler_11": "#4d5760", "settler_12": "#5d4351", "settler_13": "#364246", "attendant": "#77705c"}
people.CAST["bundle"] = people.folk("Female_Adult_12", bundle, tall=0.92)

# neighbours in the same clothes: another scarf, or the helmet off
SCARVES = {"hw_settler_9": "#54382f", "hw_settler_10": "#46525a", "hw_settler_2": "#5a4034", "sr_settler_4": "#5b5048", "th_settler_1": "#3f4f4a", "th_settler_8": "#6b4a36", "th_settler_14": "#5c5a52", "benno": "#4c565c", "sixtyone": "#5e6468", "th_settler_4": "#4a5346", "fenn": "#4f5a4c"}
HIDDEN.update(hw_settler_9=("helmet",), th_settler_11=("scarf_tail", "coat_collar", "collar"), th_settler_14=("helmet",), lio=("coat_collar",), nineteen=("coat_collar",), tomas=("coat_collar",), sixtyone=("coat_collar", "scarf"))
COLLARS.update(lio=("coat", False), nineteen=("coat", False), tomas=("coat", False), sixtyone=("coat", False))


def enlist():
    """Puts FOLK into SITTERS and LIVES."""
    for who, (cast, head, night, side, years, tone, mane, colour, mood, more) in FOLK.items():
        rnd = random.Random("sit " + who); old = min(1.0, max(0.0, (years - 18) / 55)); yaw = rnd.uniform(20, 33); woman = "Female" in head; more = dict(more); deep = min(1.0, int(tone[1:3], 16) / 170)
        SITTERS[who] = (*NIGHTS[night], side, side * -yaw, (side * rnd.uniform(0.55, 0.8) * yaw, rnd.uniform(-1, 4), rnd.uniform(-3, 3)), more.pop("close", rnd.uniform(1.0, 1.08)), cast)
        life = dict(body=head, tone=tone, hair=colour, iris=rnd.choice(("#4d4a32", "#3d2a1b", "#4a3524", "#485356", "#3b2b1c", "#5c6b74") if tone[1] in "ab" else ("#2b1c12", "#231710", "#2f2014")) if deep > 0.72 else rnd.choice(("#1b110b", "#21150d")), white=min(1.0, 0.45 + 0.6 * deep), look_at=(-side * rnd.uniform(4, 10), rnd.uniform(-3, 2)), mood=dict(MOODS[mood]), mane=dict(MANES[mane]), dirt=rnd.uniform(0.4, 0.8), tired=0.8 + 0.2 * old, even=0.15, shine=0.8, neck="weave", edge=0.7,
            age=dict(fore=0.10 + 1.25 * old, frown=0.20 + 0.9 * old, crow=0.20 + 1.4 * old, bags=0.50 + 1.1 * old, naso=0.05 + 1.5 * old, mouth=max(0.0, 1.7 * old - 0.3), neck=0.1 + 1.3 * old), tie=woman and mane != "bob")
        if "guard" in cast or cast == "settler_11" or "hat" in more or who == "tomas": life["high"] = 0.30
        if cast == "settler_9": life["cape"] = True
        if cast == "settler_7": life["scarf"] = -0.052
        if "beard" in more: more["beard"] = dict(BEARDS[more["beard"]]); life["shadow"] = 0.5
        if more.get("grey", 0) > 0.6: more["brow"] = (0.13, 0.12, 0.105)
        life.update(more); LIVES[who] = life


enlist()


# ---------------------------------------------------------------- necks

# what somebody wears at the neck, by work and place: (kind, colour of the outer cloth, colour under it; None is what the body wears)
NECKS = {
    "dov": ("lapel", "#4a3a2c", None), "wick": ("zip", "#4a4638", None), "hollis": ("lapel", "#3c3d3a", None), "pilar": ("scarf", None, None),
    "hw_settler_1": ("crew", "#5d5b50", "#5d5b50"), "hw_settler_6": ("apron", "#434a45", "#6a5a4b"), "halloran": ("points", "#474c4d", "#474c4d"),
    "joss": ("scarf", None, None), "pell": ("points", "#5a4a58", "#5a4a58"), "nkechi": ("apron", "#5c5138", "#564a52"), "petra": ("sweater", "#5d4d2c", "#6d6a5c"), "nineteen": ("poncho", "#50483c", None),
    "marisol": ("towel", "#7d745f", "#4a3b30"), "sixtyone": ("lapel", "#454c50", None), "oren": ("rope", "#8a7350", "#4a4f4c"), "benno": ("scarf", None, None), "ama": ("rope", "#7f7a68", "#51454c"), "rurik": ("apron", "#4a3426", "#4d5760"),
    "lio": ("lapel", "#4f463b", None), "fenn": ("apron", "#54402c", "#55594c"), "oksana": ("points", "#54373c", "#54373c"), "tomas": ("poncho", "#5c4a36", None),
    "hw_settler_2": ("roll", "#553c31", "#553c31"), "hw_settler_3": ("poncho", "#5a4034", "#494838"), "hw_settler_4": ("sweater", "#5c3f33", "#5d6158"), "hw_settler_5": ("points", "#6a6450", "#6a6450"), "hw_settler_7": ("wire", "#2b2c2a", "#4d5760"),
    "hw_settler_8": ("towel", "#6e6a5c", "#4b4438"), "hw_settler_9": ("zip", "#474b41", "#474b41"), "hw_settler_10": ("towel", "#5d6467", "#54402f"), "hw_settler_11": ("crew", "#6d665c", "#6d665c"), "hw_settler_12": ("roll", "#3f4a4e", "#3f4a4e"), "hw_settler_13": ("rope", "#7d6a4c", "#4a4a39"),
    "sr_settler_1": ("towel", "#75694f", "#4b4a45"), "sr_settler_2": ("poncho", "#5b4e55", "#5a4a30"), "sr_settler_3": ("roll", "#4c4a4c", "#4c4a4c"), "sr_settler_4": ("zip", "#4c4438", "#4c4438"), "sr_settler_5": ("sweater", "#54382f", "#4f5a5c"), "sr_settler_6": ("points", "#4e5a58", "#4e5a58"), "sr_settler_7": ("apron", "#6b5d40", "#4c3d33"),
    "th_settler_1": ("zip", "#3f4a45", "#3f4a45"), "th_settler_2": ("sweater", "#5b3d33", "#6b685a"), "th_settler_3": ("wire", "#2b2723", "#5a3c43"), "th_settler_4": ("roll", "#4f584a", "#4f584a"), "th_settler_5": ("points", "#55605c", "#55605c"), "th_settler_6": ("wire", "#26241f", "#4b5048"), "th_settler_7": ("crew", "#5c6353", "#5c6353"),
    "th_settler_8": ("towel", "#6f5a47", "#46483a"), "th_settler_9": ("poncho", "#5d4d33", "#443a34"), "th_settler_10": ("apron", "#6a5b45", "#5c3f46"), "th_settler_11": ("sweater", "#5a3b2f", "#54594a"), "th_settler_12": ("poncho", "#5f5b4d", "#4d4a40"), "th_settler_13": ("crew", "#4e6260", "#4e6260"),
    "th_settler_14": ("zip", "#55534a", "#55534a"), "th_settler_15": ("roll", "#594830", "#594830"), "th_settler_16": ("rope", "#83704f", "#3f4c50"),
    "returns": ("roll", "#6b6a5c", "#6b6a5c"), "dock": ("sweater", "#4a4d45", "#7a7564"), "clerk": ("points", "#77705c", "#77705c"), "carrier": ("zip", "#4b5150", "#4b5150")}
KNIT += ("sweater", "roll"); WOVEN += ("points", "lapel", "revers", "overcoat", "band", "crew", "bib", "bib_strap", "poncho")
FOLDS = {"points": 0.003, "lapel": 0.003, "revers": 0.003, "overcoat": 0.007, "band": 0.005, "crew": 0.002, "roll": 0.006, "sweater": 0.007, "bib": 0.004, "bib_strap": 0.002, "poncho": 0.010}
soft = lambda x: (lambda q: q * q * (3 - 2 * q))(min(1.0, max(0.0, x)))


class Neck:
    """Things around a neck, sewn on the clothes that are there."""
    def __init__(self, t):
        self.t, self.k = t, t.b.tall; self.cy = t.b.head["Neck"].y - 0.006 * self.k; k = self.k
        r = np.array([min(0.086 * k, max(0.052 * k, t.radius(a, t.z(1.50), ("Neck",), self.cy) or 0.058 * k)) for a in range(0, 360, 5)])
        for _ in range(4): r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
        self.r = np.append(r, r[0]); self.tree = None
    def wide(self, a): return float(np.interp(a % 360, np.arange(0, 361, 5), self.r))
    def low(self, a): return self.t.z(1.492 - 0.050 * soft(abs(a % 360 - 180) / 180))
    def put(self, a, d, h): a = math.radians(a); return Vector((math.sin(a) * d, self.cy - math.cos(a) * d * 1.05, h))
    def on(self, p, gap): self.tree = self.tree or self.t.cloth((*gear.TORSO, "L UpperArm", "R UpperArm")); return self.t.over(self.tree, p, gap * self.k)
    def chest(self, a, z, gap): return self.on(self.t.spot(a, self.t.z(z), gap * self.k), gap)
    def sew(self, name, co, faces_, mat, thick=0.0, bones=("Neck", "Spine2", "L Clavicle", "R Clavicle")): co = np.array([tuple(p) for p in co]); o = self.t.sew(name, co, faces_, self.t.borrow(co, bones, 20, 0.05), mat, thick * self.k); self.tree = None; return o

    @staticmethod
    def calm(co, n, m, rounds=5):
        """Evens out an open sheet; its corners stay."""
        G = np.array([tuple(p) for p in co]).reshape(n, m, 3)
        for _ in range(rounds):
            Q = G.copy(); Q[1:-1, 1:-1] = (G[:-2, 1:-1] + G[2:, 1:-1] + G[1:-1, :-2] + G[1:-1, 2:]) / 4; Q[3:-3, 0] = (G[2:-4, 0] + 2 * G[3:-3, 0] + G[4:-2, 0]) / 4; Q[3:-3, -1] = (G[2:-4, -1] + 2 * G[3:-3, -1] + G[4:-2, -1]) / 4; G = Q
        return [Vector(p) for p in G.reshape(-1, 3)]

    def sheet(self, name, mat, fn, a, b, n, m, thick, tube=False, calm=0):
        """fn(angle, s) gives a point; from angle a to b, s from 0 to 1. A whole turn closes, a tube closes in s too."""
        whole = abs(b - a) >= 360; co = [fn(a + (b - a) * i / (n if whole else n - 1), j / (m if tube else m - 1)) for i in range(n) for j in range(m)]; co = self.calm(co, n, m, calm) if calm else co
        return self.sew(name, co, [(i % n * m + j % m, i % n * m + (j + 1) % m, (i + 1) % n * m + (j + 1) % m, (i + 1) % n * m + j % m) for i in range(n if whole else n - 1) for j in range(m if tube else m - 1)], mat, thick)

    def fold(self, name, mat, gap, back, tip, spread, off=0.0, body=0.0):
        """A collar that lies down and ends in two points."""
        k = self.k
        def at_(a, s):
            w = abs(a - 180) / (180 - gap); q = max(0.0, (s - 0.28) / 0.72); up = soft(s / 0.28); a += math.copysign(spread * q * soft((w - 0.55) / 0.45), 180 - a); f = 0.0015 * kit.noise3(math.sin(math.radians(a)) * 3, math.cos(math.radians(a)) * 3, s * 2)
            p = self.put(a, self.wide(a) + (0.006 + off + 0.006 * up + 0.020 * q + f) * k, self.low(a) + (0.030 * up - (back + (tip - back) * soft((w - 0.60) / 0.40)) * q) * k); return (self.t.over(skin, p, body * k) if body else self.on(p, 0.007)) if q > 0.25 else p
        skin = self.t.tree((*gear.TORSO, "L UpperArm", "R UpperArm")); self.on(Vector((0, -0.1, self.t.z(1.4))), 0); return self.sheet(name, mat, at_, gap, 360 - gap, 110, 18, 0.0035, calm=4)

    def tube(self, name, mat, high, thick, off, lift=0.0):
        """A knitted band all round."""
        k = self.k
        def at_(a, s): w = math.tau * s; n = kit.noise3(math.cos(math.radians(a)) * 2, math.sin(math.radians(a)) * 2, 1.5); return self.put(a, self.wide(a) + (off + thick * (1 + math.cos(w)) + 0.004 * n) * k, self.low(a) + (lift + high * (0.5 + 0.5 * math.sin(w)) + 0.004 * n) * k)
        return self.sheet(name, mat, at_, 0, 360, 90, 16, 0, True)

    def path(self, pts, ring_, gap, steps):
        """A line through the points of the chest, once or more round the neck, and down again."""
        line = [q if isinstance(q, Vector) else self.chest(*q, gap) for q in pts[0]] + ring_ + [self.chest(*q, gap) for q in pts[1]]; L = np.cumsum([0] + [(b - a).length for a, b in zip(line, line[1:])]); P = np.array([tuple(p) for p in line]); at_ = np.linspace(0, L[-1], steps); P = np.stack([np.interp(at_, L, P[:, i]) for i in range(3)], 1)
        for _ in range(max(6, steps // 30)): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); out = P - np.stack([P[:, 0] * 0, P[:, 1] * 0 + self.cy, np.minimum(P[:, 2], self.t.z(1.36))], 1); out[:, 2] *= 0.4; out -= (out * T).sum(1, keepdims=True) * T; out /= np.linalg.norm(out, axis=1, keepdims=True); return P, T, out, L[-1]

    def towel(self, mat, seed):
        k = self.k; rnd = random.Random(seed); l, r = rnd.uniform(1.14, 1.20), rnd.uniform(1.22, 1.28); ring_ = [self.on(self.put(a, self.wide(a) + 0.030 * k, self.low(a) + 0.016 * k), 0.012) for a in range(54, 310, 8)]
        P, T, out, _ = self.path(([(11, l), (13, 1.28), (19, 1.37), (30, 1.43)], [(330, 1.43), (342, 1.37), (348, 1.30), (350, r)]), ring_, 0.014, 130); side = np.cross(T, out); n, m = len(P), 15; co = []
        for i in range(n):
            e = abs(i / (n - 1) - 0.5) * 2; wide = 0.066 + 0.034 * soft((e - 0.45) / 0.5)
            for j in range(m): u = j / (m - 1) - 0.5; co.append(Vector(P[i] + side[i] * (wide * u + 0.006 * kit.noise3(i * 0.09, u * 3, seed)) * k + out[i] * (0.012 * math.cos(u * 5.2) + 0.007 * math.sin(u * 15 + 3 * kit.noise3(i * 0.05, 1, seed)) * (1 - 0.6 * e)) * k))
        co = [self.on(q, 0.004) for q in co]; self.sew("scarf", co, [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)], mat, 0.006, gear.TORSO + ("Neck",))

    def rope(self, mat, seed, turns=3, strands=3, R=0.0068, r=0.0050):
        """A wide coil over the shoulders, of three twisted strands, with one end down the side of the chest."""
        k = self.k; n_ = int(turns * 45); ring_ = []
        for i in range(n_ + 1):
            a = 34 + 360 * turns * i / n_; c = i / 45; jig = kit.noise3(i * 0.10, seed, 2); p = self.put(a, self.wide(a) + ((0.034 if strands > 1 else 0.018) + 0.9 * R * (c % 3) + 0.0045 * jig) * k, self.low(a) + (0.026 - (2.5 * R if strands > 1 else 1.9 * r) * c - 0.018 * (0.5 + 0.5 * math.cos(math.radians(a))) * (1 + 0.6 * math.sin(c * 2.1 + seed)) + 0.004 * jig) * k); ring_.append(self.on(p, 0.004 + R))
        a = random.Random(seed).uniform(27, 35) if strands > 1 else random.Random(seed).uniform(12, 20); steps = int(420 * turns) if strands > 1 else 150 * turns; P, T, out, long = self.path(([(a - 4, 1.16), (a, 1.27), (a + 7, 1.38)], [(46, 1.425), (56, 1.40)]), ring_, 0.004 + R, steps); side = np.cross(T, out); c = 6
        for s in range(strands):
            co = []
            for i in range(steps):
                w = math.tau * (s / strands + long * i / steps / (0.042 * k)); mid = P[i] + (side[i] * math.cos(w) + out[i] * math.sin(w)) * R * k * (strands > 1)
                co += [Vector(mid + (side[i] * math.cos(q) + out[i] * math.sin(q)) * r * k) for q in [math.tau * j / c for j in range(c)]]
            self.sew("rope", co, [(i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j) for i in range(steps - 1) for j in range(c)], mat, 0, gear.TORSO + ("Neck",))

    def zip(self, mat, M, seed):
        """A collar that stands up to the chin, with its zip. How far it is open differs."""
        k = self.k; apart = random.Random(seed).choice((3, 9, 16)); high = lambda a: 0.078 - 0.004 * math.cos(math.radians(a))
        def at_(a, s): w = soft((abs(a - 180) / 180 - 0.6) / 0.4); a += math.copysign(apart * w * s ** 1.4, 180 - a); return self.put(a, self.wide(a) + (0.010 + 0.016 * s + 0.004 * math.sin(s * 9 + 2 * kit.noise3(a * 0.03, seed, 1)) + 0.010 * w * s) * k, self.low(a) + high(a) * s * k)
        self.sheet("band", mat, at_, 1.5, 358.5, 120, 16, 0.005)
        for o in (1, -1):
            line = [at_(180 - o * 178.4, 1 - i / 22) for i in range(22)] + [self.on(self.t.spot(o * 0.8, self.low(0) - i * 0.0045 * k, 0.010 * k), 0.010) for i in range(1, 60)]; co, faces_ = [], []
            for i, p in enumerate(line):
                q = p + Vector((-o * 0.0006 * k, -0.0045 * k, (i % 2) * 0)); x, y, z = 0.0026 * k, 0.0016 * k, 0.0012 * k; n = len(co); co += [q + Vector((sx * x, sy * y, sz * z)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]; faces_ += [(n, n + 1, n + 3, n + 2), (n + 4, n + 6, n + 7, n + 5), (n, n + 4, n + 5, n + 1), (n + 2, n + 3, n + 7, n + 6), (n, n + 2, n + 6, n + 4), (n + 1, n + 5, n + 7, n + 3)]
            self.sew("teeth", co, faces_, M["steel"], 0, gear.TORSO + ("Neck",))

    def poncho(self, mat, seed):
        """A blanket with a torn hole for the head."""
        k = self.k; slit = random.Random(seed).uniform(-14, 14)
        def at_(a, s):
            r = math.radians(a); x, y = math.cos(r), math.sin(r); cut = max(0.0, 1 - abs((a - slit + 180) % 360 - 180) / 13); tear = 0.010 * kit.noise3(x * 6, y * 6, seed) + 0.007 * kit.noise3(x * 19, y * 19, seed) + 0.004 * kit.noise3(x * 45, y * 45, seed)
            d = self.wide(a) + (0.020 + tear + 0.030 * cut) * k + 0.25 * k * s; wave = 0.012 * math.sin(7 * r + 2.5 * kit.noise3(x * 1.5, y * 1.5, seed) + s * 2) * soft(s * 3); h = self.low(a) + (0.014 + 1.2 * tear + 0.012 * math.sin(math.pi * min(1, s * 5)) - 0.085 * cut * (1 - s) - 0.13 * s ** 1.3 + wave) * k; return self.on(self.put(a, d, h), 0.012 + 0.010 * soft(s * 4) + 0.5 * max(0, wave))
        self.on(Vector((0, -0.1, self.t.z(1.4))), 0); self.sheet("poncho", mat, at_, 0, 360, 200, 40, 0.004)

    def lapel(self, mat):
        """The coat, its collar and two lapels with points."""
        self.t.shell("overcoat", mat, ("Pelvis", "Spine", "Spine1", "Spine2", "L Clavicle", "R Clavicle", "L UpperArm", "R UpperArm"), 0.027, 0.95, None, 0.3, cut=lambda x, y, z: not (y < -0.02 and abs(x) < 0.006 + 0.19 * max(0, z - 1.17)), thick=0.004 * self.k); self.tree = None
        for o in (1, -1):
            def at_(u, s, o=o): z = 1.468 - 0.30 * u; a = 25 - 22 * u ** 0.8; far = 38 + (58 - 38) * u / 0.12 if u < 0.12 else 58 + (5 - 58) * ((u - 0.12) / 0.88) ** 0.85; a = o * (a + (max(far, a + 1.5) - a) * s); d = self.t.radius(a, self.t.z(z), gear.TORSO); return self.t.spot(a, self.t.z(z), (0.037 + 0.010 * (1 - s) ** 2 + (0.0 if d > 0.05 else 0.10)) * self.k)
            n, m = 60, 18; co = self.calm([at_(i / (n - 1), j / (m - 1)) for i in range(n) for j in range(m)], n, m, 14); self.sew("revers", co, [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)], mat, 0.004)
        self.fold("lapel", mat, 27, 0.056, 0.066, 13, 0.006, 0.043)

    def apron(self, mat, M):
        self.t.shell("bib", mat, gear.TORSO, 0.024, 0.95, 1.36, 0.25, cut=lambda x, y, z: y < -0.02 and abs(x) < 0.125 and z < 1.335, thick=0.004 * self.k); self.tree = None
        for o in (1, -1):
            top = [self.on(self.put(o * a, self.wide(a) + d * self.k, self.low(a) + 0.012 * self.k), 0.006) for a, d in ((52, 0.040), (75, 0.045), (100, 0.045), (125, 0.040), (150, 0.030))]; line = [self.chest(o * a, z, 0.006) for a, z in ((17, 1.295), (19, 1.33), (23, 1.37), (30, 1.41))] + top
            P, T, out, _ = self.path((line, []), [], 0.006, 60); side = np.cross(T, out); co = [self.on(Vector(P[i] + side[i] * 0.030 * (j / 4 - 0.5) * self.k + out[i] * 0.002 * self.k), 0.005) for i in range(60) for j in range(5)]; self.sew("bib_strap", co, [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(59) for j in range(4)], mat, 0.003, gear.TORSO)
            q = self.chest(o * 18.5, 1.318, 0.014); b = kit.box((0.040 * self.k, 0.004, 0.016 * self.k), tuple(q), bevel=0.0015, mat=M["steel"]); b.name = "buckle"; self.t.b.bind(b, "Spine2")


def hang(t, rounds, gap=0.014):
    """Lets the next shells hang from what is worn below them, until `del t.sew`."""
    sew, tree, trunk = t.sew, t.tree(gear.TORSO), [t.names.index(n) for n in gear.TORSO if n in t.names]
    def hung(name, co, faces, W, mat, *rest):
        _, first, ids = np.unique(np.round(co, 5), axis=0, return_index=True, return_inverse=True); ids = ids.reshape(-1); P = np.asarray(co, float)[first]
        e = np.sort(np.array([(ids[a], ids[b]) for f in faces for a, b in zip(f, f[1:] + f[:1])]), axis=1); e, n = np.unique(e[e[:, 0] != e[:, 1]], axis=0, return_counts=True); rim = np.zeros(len(P), bool); rim[e[n == 1].reshape(-1)] = True; rim |= ~np.isin(np.asarray(W)[first].argmax(1), trunk)
        def ease(P, k):
            for _ in range(k):
                Q, c = np.zeros_like(P), np.zeros(len(P))
                for a, b in ((0, 1), (1, 0)): np.add.at(Q, e[:, a], P[e[:, b]]); np.add.at(c, e[:, a], 1)
                P = np.where(rim[:, None], P, 0.4 * P + 0.6 * Q / np.maximum(c, 1)[:, None])
            return P
        def clear(P, gap):
            return np.array([p if rim[i] else t.over(tree, Vector(p), gap) for i, p in enumerate(P)])
        for k, g in ((rounds, gap), (rounds // 3, gap), (6, gap * 0.5)): P = clear(ease(P, k), g)
        return sew(name, ease(P, 2)[ids], faces, W, mat, *rest)
    t.sew = hung


def collared(name, b, t, M, seed, names):
    """Puts on what NECKS says; what the figure of the map wears there goes."""
    kind, outer, inner = NECKS[name]; off = {"scarf", "scarf_tail", "shawl"} | ({"hood"} | ({"cape"} if name != "hw_settler_11" else set()) if LIVES[name].get("cape") else set()) | ({"blanket"} if name != "ama" else set()) | ({"parka", "vest", "hem"} if kind in ("sweater", "lapel", "crew", "apron") else set())
    gone = lambda n: n.endswith("collar") or kind != "scarf" and n in off
    t.sewn[:] = [x for x, n in zip(t.sewn, names) if not gone(n) and n not in LOOSE]
    for o in list(b.extra):
        if gone(o.name.split(".")[0]): o.hide_render = True; o.name = "gone"; b.extra.remove(o)
    if kind == "scarf":
        for o in b.extra:
            if o.name.split(".")[0] == "scarf":
                for v in o.data.vertices: v.co += Vector((v.co.x, v.co.y, 0)).normalized() * 0.014   # clear of the coat
        return
    cloth = lambda n, c, k=1.2: people.fabric(n, people.rgb(c), 0.5, k, seed=seed % 50); w = Neck(t); body = ("Pelvis", "Spine", "Spine1", "Spine2", "L Clavicle", "R Clavicle", "L UpperArm", "R UpperArm"); LIVES[name]["neck"] = "towel" if kind == "towel" else "weave"
    loose = 0.013 if "Male" in LIVES[name].get("body", "Male") else 0.026
    if "hang" in LIVES[name]: hang(t, *LIVES[name]["hang"])
    if inner: t.shell("sweater" if kind == "roll" else "shirt", cloth("shirt", inner), body, LIVES[name].get("wide", loose), 0.95, None, 0.5)
    if "hang" in LIVES[name]: del t.sew
    if kind == "sweater": t.shell("sweater", cloth("sweater", outer), body, loose + 0.011, 0.95, None, 0.4); w.tube("roll", cloth("sweater", outer), 0.022, 0.006, 0.020, -0.012); w.fold("points", cloth("points", inner), 12, 0.040, 0.062, 9, 0.006)
    if kind == "roll": w.tube("roll", cloth("roll", outer), 0.058, 0.009, 0.004, -0.004)
    if kind == "zip": w.zip(cloth("band", outer), M, seed)
    if kind == "points": w.fold("points", cloth("points", outer), 19, 0.044, 0.072, 14)
    if kind in ("crew", "apron", "rope", "wire", "towel", "poncho", "lapel") and inner: w.tube("crew", cloth("crew", inner), 0.015, 0.0035, 0.007, -0.010)
    if kind == "apron": w.apron(cloth("bib", outer), M)
    if kind == "lapel": w.lapel(cloth("overcoat", outer))
    if kind == "rope": w.rope(cloth("rope", outer, 0.6), seed)
    if kind == "wire": w.rope(kit.paint("wire", people.rgb(outer)), seed, 5, 1, 0.004, 0.0036)
    if kind == "towel": w.towel(cloth("scarf", outer), seed)
    if kind == "poncho": w.poncho(cloth("poncho", outer), seed)


def own(fn):
    """Remembers the colour of a cloth, for its loose fibres."""
    def make(name, color, *a, **k): m = fn(name, color, *a, **k); m["own"] = [float(c) for c in color]; return m
    return make


def attempt(fn, *a, **k):
    """A part that fails is named and left out."""
    try: return fn(*a, **k)
    except Exception: print("FAULT", getattr(fn, "__name__", fn)); traceback.print_exc()


def sit(name, draft=False):
    key, edge, back, side, yaw, look, close, *who = SITTERS[name]; life = LIVES.get(name, {}); edge = tuple(c * life.get("edge", 1.0) for c in edge); seed = sum(map(ord, name)); rnd = random.Random(name); dice = np.random.default_rng(seed); s = room(*((64, 50) if name in FOLK and not LARGE else (40 if draft else 96,)))
    cast = who[0] if who else name; _, avatar, dress, kind, size = people.CAST[cast]; avatar = life.get("body", avatar); size = dict(size); extra = dict(size.pop("moves", {})); f = 1 if cast.endswith("_f") or cast == "guard_2" else 0; small = name in FOLK; small and kind is not people.Sitter and extra.pop("hands", None)
    turn = life.get("look_at", (0, 0)); mood = dict(life.get("mood", {})); l, u = turn[0] / 30, turn[1] / 25
    for k, v in (("AK_15_EyeLookOutLeft", l), ("AK_14_EyeLookInRight", l), ("AK_13_EyeLookInLeft", -l), ("AK_16_EyeLookOutRight", -l), ("AK_17_EyeLookUpLeft", u), ("AK_18_EyeLookUpRight", u), ("AK_11_EyeLookDownLeft", -u), ("AK_12_EyeLookDownRight", -u)):
        if v > 0: mood[k] = v
    maps = faces.borrow(avatar, mood); b = Body(avatar, **size); b.hose, b.tone = None, life.get("tone", people.TONE.get(cast))
    for n in ("W", "S"): b.bone(n, (0, 0, 0))
    people.scarf = lambda b_, t_, colour, *a_, **k_: SCARF(b_, t_, SCARVES.get(name, colour), *a_, **k_); people.SKIN.update(grime=0.18, dust=0.0); people.fix = bared; people.hat, gear.cap, people.crinkled = worn, marked, foil; people.fabric = own(gear.fabric); M = gear.mats(); lens = kit.principled(M["amber"]); lens.inputs["Base Color"].default_value = (0.20, 0.085, 0.008, 1); lens.inputs["Emission Strength"].default_value = 0.0; lens.inputs["Roughness"].default_value = 0.10; lens.inputs["Coat Weight"].default_value = 1.0; small and chin(b, True); tailor = Tailor(b); held, bind = [], b.bind; b.bind = lambda o, bone: (held.append(o) if bone in ("W", "S", "T") else None, bind(o, bone))[1]; names, sew = [], tailor.sew; tailor.sew = lambda n, *a_, **k_: (names.append(n), sew(n, *a_, **k_))[1]; dress(b, tailor, M, f)
    if "hat" in life: kind_, colour = life["hat"]; attempt(worn, b, marked(M, people.fabric("cap", people.rgb(colour), 0.4, 1.0), 0.104, kind_ == "cap"), 0.104, ())
    if "cover" in life: attempt(tailor.hood, "hood", people.fabric("hood", people.rgb(life["cover"]), 0.6, 1.4, seed=5), 0.026, 82, 1.40, 0.0, seed=4, cowl=0.030, brow=52)
    if small: [setattr(o, "hide_render", True) for o in b.extra if o in held or o.name.split(".")[0] in LOOSE]
    if name in NECKS: attempt(collared, name, b, tailor, M, seed, names)
    elif small and (name in SHIRTS or cast in SHIRTS): cloth = people.fabric("shirt", people.rgb(SHIRTS.get(name) or SHIRTS[cast]), 0.5, 1.2, seed=seed % 50); attempt(tailor.shell, "shirt", cloth, (*gear.TORSO, "L UpperArm", "R UpperArm", "Neck"), life.get("wide", 0.012), 0.95, 1.50, 0.5); attempt(collar, tailor, cloth, False)
    if name in COLLARS and name not in NECKS: part, up = COLLARS[name]; attempt(collar, tailor, next(o.material_slots[0].material for o in b.extra if o.name.split(".")[0] == part), up)
    [o.data.transform(Matrix.Translation((0, 0, life["scarf"]))) for o in b.extra if "scarf" in life and o.name.split(".")[0] == "scarf"]; near(b.extra, life.get("neck", "knit")); [setattr(o, "hide_render", True) for o in b.extra if o.name.split(".")[0] in HIDDEN.get(name, ())]
    got = faces.skin(maps, seed, b.tone, **{k: life[k] for k in ("hair", "bald", "cloth", "age", "lips", "cold", "dirt", "tired", "even", "shine", "shadow", "line") if k in life}, ears=life.get("mane", {}).get("style") != "down"); faces.put_on(b, maps, got, life, seed); small or chin(b); life.get("tie") and attempt(tie, b); m = b.mesh.modifiers.new("fine", "SUBSURF"); m.levels = m.render_levels = 2
    print("WEARS", name, sorted({o.name.split(".")[0] for o in b.extra}), sorted(b.mats)); mv = kind(b, "f" if "Female" in avatar else "m", **extra); p = mv.pose("idle", 0, 6)
    pos = p.place(); d = pos["L UpperArm"] - pos["R UpperArm"]; now = math.degrees(math.atan2(-d.y, d.x)); p.whole(yaw=yaw + now); q = p.R["Head"] @ b.rot["Head"].inverted(); face = q @ Vector((0, -1, 0)); away = math.degrees(math.atan2(face.x, -face.y)); rise = math.degrees(math.asin(max(-1, min(1, face.z))))
    p.look(yaw=yaw + look[0] - away, pitch=rise + look[1], roll=look[2])
    if b.hose: people.bend_hose(b, p)
    p.show(yaw=0); bpy.context.view_layer.update(); neck = p.place()["Head"]; head = neck + Vector((0, 0, 0.085 * b.tall)); stage(s, rnd, head, Vector((-0.025 * side, 0, -0.070 * close)), 0.50 * close, 1.0, key, edge, back, side, 0.16 if name == "class_breaker" else life.get("high", 0.62))
    q = p.R["Head"] @ b.rot["Head"].inverted(); front, up, left = (np.array(q @ Vector(v)) for v in ((0, -1, 0), (0, 0, 1), (1, 0, 0))); g = faces.Ground(b, b.extra); top = g.P.reshape(-1, 3); near_ = np.linalg.norm(top - np.array(neck), axis=1) < 0.35 * b.tall; top = top[near_]; crown = top[np.argmax(top @ up)] - front * 0.025; dark = np.array(life.get("brow", (0.030, 0.020, 0.014)))
    grey = life.get("grey", 0.0)
    if not (life.get("bald") or life.get("cloth")): attempt(faces.hair, g, got, dice, up, front, crown, n=20000 if draft else 30000 if small and not LARGE else 44000, thick=0.000065 if draft or small and not LARGE else 0.000048, **life.get("mane", {}))
    attempt(faces.brows, g, got, dice, up, front, left, dark * (1 + 6 * grey), n=900 if draft else 1500); attempt(faces.lashes, g, dice, up, front, left, (0.012, 0.009, 0.008), 0.0075 if f or "Female" in avatar else 0.0058)
    if "beard" in life: attempt(faces.beard, g, got, dice, up, front, dark, grey=grey, **life["beard"])
    for part, P, thick, m in attempt(lambda: list(faces.fluff(g, dice, s.camera.location, names=("scarf", "rag", "cap", "beanie", "shawl", "cowl", "hood", "kerchief", "knit", "sweater", "roll", "poncho")))) or ():
        if part.startswith("scarf") and life.get("neck", "knit") != "knit": continue
        cloth = next((o.material_slots[0].material for o in b.extra if o.name.split(".")[0] == part and o.material_slots), None); tint = np.array(cloth.get("own", (0.2, 0.18, 0.15)) if cloth else (0.2, 0.18, 0.15)); faces.strands("fluff_" + part, P, np.clip(tint * 1.25, 0, 0.8) * dice.uniform(0.6, 1.5, (m, 1)), thick, 0.5)
    shoot(s, name, draft)


def finish(name, path, draft=False):
    """Exposure, grade, grain, dirt on the glass."""
    v = kit.read(path)[..., :3]; seed = sum(map(ord, name)); rnd = np.random.default_rng(seed); h, w = v.shape[:2]; big = w > W; Y, X = np.mgrid[0:h, 0:w].astype("f4"); X = X / w * 2 - 1; Y = Y / h * 2 - 1
    mid = v[int(h * 0.24):int(h * 0.56), int(w * 0.34):int(w * 0.66)] @ np.array([0.3, 0.59, 0.11], "f4"); v = v * LIVES.get(name, {}).get("dim", 1.0) * min(0.17 / max(float(np.percentile(mid, 72)), 1e-4), 1.5 / max(float(np.percentile(v.max(-1), 97)), 1e-4))
    def blur(a, r):
        k = np.exp(-(np.arange(-3 * r, 3 * r + 1) / r) ** 2 / 2); k /= k.sum(); f = lambda q: np.convolve(np.pad(q, 3 * r, mode="edge"), k, "valid"); return np.apply_along_axis(f, 0, np.apply_along_axis(f, 1, a))
    e = 8 if big else 4; small = v[:h // e * e, :w // e * e].reshape(h // e, e, w // e, e, 3).mean((1, 3)); halo = np.dstack([blur(np.minimum(small[..., i], 4), 5) for i in range(3)]); halo = np.kron(halo, np.ones((e, e, 1), "f4")); halo = np.pad(halo, ((0, h - halo.shape[0]), (0, w - halo.shape[1]), (0, 0)), mode="edge")
    halo = np.dstack([blur(halo[::2, ::2, i], 4) for i in range(3)]).repeat(2, 0).repeat(2, 1)[:h, :w]; v = v * 0.93 + halo * 0.10
    v = v * (1 - 0.42 * np.clip(np.hypot(X * 0.95, Y * 0.9) - 0.35, 0, 1) ** 1.3)[..., None]; v = v if w <= W else v[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3)); h, w = v.shape[:2]
    v = v * 1.12; v = (v * (2.51 * v + 0.03)) / (v * (2.43 * v + 0.59) + 0.14); v = kit.srgb(np.clip(v, 0, 1)); lum = (v @ np.array([0.3, 0.59, 0.11], "f4"))[..., None]; v = lum + (v - lum) * 0.80; v = v * (1 - 0.05 * (1 - lum)) + np.array([0.030, 0.036, 0.040], "f4") * (1 - lum)
    sharp = np.dstack([blur(v[..., i], 1) for i in range(3)]); v = v + (v - sharp) * (0.45 if big else 0.70)
    n = rnd.standard_normal((h, w)).astype("f4"); n = (n + np.roll(n, 1, 0) + np.roll(n, 1, 1)) / 1.7; v = v + (n[..., None] * 0.013 + rnd.standard_normal((h, w, 3)).astype("f4") * 0.005) * (0.5 + 1.0 * (1 - np.abs(lum * 2 - 1)))
    f = np.fft.rfft2(rnd.standard_normal((h, w))); k = np.hypot(np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]); k[0, 0] = 1; stain = np.fft.irfft2(f * k ** -1.6 * (k > 1 / 400) * (k < 1 / 6), (h, w)); stain = np.clip(0.5 + stain / stain.std() / 4, 0, 1)[..., None]; v = v * (1 - 0.16 * np.clip(stain - 0.5, 0, 1) * 2) + 0.018 * np.clip(0.5 - stain, 0, 1)
    kit.webp((np.clip(v, 0, 1) * 255 + 0.5).astype("u1"), (kit.SOURCES / "icons" if draft else kit.SOURCES / "icons/large" if ASIDE or LARGE and name in FOLK else kit.ROOT / "art/ui/portraits") / f"{name}.webp", 88)


if __name__ == "__main__":
    a = kit.args(); (kit.ROOT / "art/ui/portraits").mkdir(parents=True, exist_ok=True); (LARGE or ASIDE) and (kit.SOURCES / "icons/large").mkdir(parents=True, exist_ok=True)
    for name in [x for x in a if not x.startswith("--")] or [*SITTERS, *HANDS]:
        try: (sit_hand if name in HANDS else sit)(name, "--draft" in a); print("PORTRAIT", name)
        except Exception: print("FAULT", name); traceback.print_exc()
        sys.stdout.flush()

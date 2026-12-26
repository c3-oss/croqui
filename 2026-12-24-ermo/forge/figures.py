"""Large pictures of the classes, as the class screen shows them. The camera looks down 11 degrees; a warm lamp from above left, cool rims from behind, a small lamp for the face, a glow round lamps and flames. Runs in Blender.

tools/heavy blender -b --factory-startup -P forge/figures.py -- [name ...] [--draft] [--high=900]

Writes art/figures/<name>.webp, 900 px from sole to crown. A draft has 560 px and goes to .build/look/af/.
`picture(meshes, tall, path)` draws anything that stands at the origin and faces +X. `STAND` holds the stance of each class."""
import math, sys, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, numpy as np
from mathutils import Matrix, Vector
import kit, moves
from body import Pose, at, turn

CLASSES = [f"{c}_{s}" for s in "mf" for c in ("warden", "breaker", "outrider", "operator", "burner", "medic")]
WARM, COOL, SKY, FACE = (1.0, 0.66, 0.36), (0.40, 0.64, 1.0), (0.10, 0.13, 0.16), (1.0, 0.82, 0.62)
EXPOSE = 0.56
TILT = 11  # degrees the camera looks down; the sheets use 30


def lamp(at, aim, size, power, color, spread=180):
    l = bpy.data.lights.new("lamp", "AREA"); l.shape = "DISK"; l.size = size; l.energy = power; l.color = color; l.spread = math.radians(spread); o = bpy.data.objects.new("lamp", l); bpy.context.scene.collection.objects.link(o)
    o.location = at; o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False


def close(objs):
    """Adds what only shows at this size: weave, scratches, stains, dirt in the seams, skin that lets light in."""
    for m in {s.material for o in kit.family(objs) for s in o.material_slots if s.material}:
        p = kit.principled(m)
        if not p or m.get("close"): continue
        m["close"] = 1; t = kit.Tree(m); at = t.node("Attribute", 1, {"attribute_name": "rest"}); c = t.source(p.inputs["Base Color"]); hard = p.inputs["Metallic"].is_linked or p.inputs["Metallic"].default_value > 0.2; skin = "head" in m.name.lower()
        fine, stain = t.noise(at, 150.0, 4.0, 0.7), t.noise(at, 14.0, 7.0, 0.68); line = t.noise(t.node("Mapping", Vector=at, Rotation=(0.5, 0.3, 0.8), Scale=(1, 1, 0.06)), 160.0, 3.0); seam = t.ao(0.05)
        if skin: p.subsurface_method = "BURLEY"; p.inputs["Subsurface Weight"].default_value = 0.15; p.inputs["Subsurface Radius"].default_value = (0.010, 0.0035, 0.0015); p.inputs["Subsurface Scale"].default_value = 1.0; hair = t.ramp(t.node("RGBToBW", Color=c), 0.020, 0.009); strand = t.noise(t.node("Mapping", Vector=at, Scale=(1, 1, 0.10)), 260.0, 4.0, 0.7); c = t.mix(hair, c, t.mix(t.ramp(strand, 0.38, 0.66), (0.004, 0.003, 0.003, 1), (0.040, 0.028, 0.020, 1)))
        else:
            dark = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=c); t.put(dark.node.inputs[3], t.mul(t.node("MapRange", Value=fine, From_Min=0.3, From_Max=0.7, To_Min=0.72, To_Max=1.10), t.node("MapRange", Value=stain, From_Min=0.35, From_Max=0.62, To_Min=0.50, To_Max=1.05))); c = dark
            if hard: c = t.mix(t.mul(0.55, t.ramp(line, 0.66, 0.72)), c, (0.30, 0.29, 0.27, 1))
        c = t.mix(t.mul(0.40 if skin else 0.80, t.ramp(seam, 0.85, 0.30)), c, (0.012, 0.010, 0.009, 1)); t.put(p.inputs["Base Color"], c); old = t.source(p.inputs["Normal"]) if p.inputs["Normal"].is_linked else None
        bump = t.node("Bump", Strength=0.10 if skin else 0.22 if hard else 0.55, Distance=0.0015, Height=line if hard else fine); old and t.put(bump.node.inputs["Normal"], old)
        if skin: bump = t.node("Bump", Strength=t.mul(0.8, hair), Distance=0.004, Height=strand, Normal=bump)
        elif not hard: bump = t.node("Bump", Strength=0.45, Distance=0.007, Height=t.noise(at, 26.0, 5.0, 0.62), Normal=bump)
        t.put(p.inputs["Normal"], bump); soft = not hard and not skin; hide = any(k in m.name for k in ("apron", "leather", "strap", "hide", "glove", "wood"))
        if not p.inputs["Roughness"].is_linked: t.put(p.inputs["Roughness"], t.node("MapRange", Value=stain, From_Min=0.35, From_Max=0.65, To_Min=0.34, To_Max=0.62) if hard else t.node("MapRange", Value=hair, To_Min=0.54, To_Max=0.85) if skin else 0.62 if hide else 0.93)
        t.put(p.inputs["Specular IOR Level"], 0.5 if hard else t.node("MapRange", Value=hair, To_Min=0.26, To_Max=0.06) if skin else 0.35 if hide else 0.12)
        if soft and not hide: p.inputs["Sheen Weight"].default_value = 0.20; p.inputs["Sheen Roughness"].default_value = 0.55


def cloud(objs):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in kit.family(objs):
        if o.type != "MESH" or o.hide_render: continue
        e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", co); e.to_mesh_clear(); m = np.array(e.matrix_world); out.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
    return np.concatenate(out)


def soften(v, r):
    """Three box blurs of radius r, close to a round one."""
    for _ in range(3):
        for a in (0, 1): q = np.cumsum(np.pad(v, [(r + 1, r) if i == a else (0, 0) for i in range(3)]), axis=a, dtype="f8"); n = v.shape[a]; v = ((np.take(q, range(2 * r + 1, 2 * r + 1 + n), a) - np.take(q, range(n), a)) / (2 * r + 1)).astype("f4")
    return v


def halo(v, alpha, shine):
    """Light that hangs in the wet air round lamps and flames, also beyond the outline."""
    h = high = v.shape[0] / 1000; g = sum(soften(np.minimum(shine, 6.0), max(1, int(r * high))) * k for r, k in ((4, 0.20), (12, 0.30), (34, 0.45))); a = np.clip(g.max(2, keepdims=True) * 1.6, 0, 1)
    return v + g, 1 - (1 - alpha) * (1 - a)


def picture(objs, tall, path, high=900, turn=0.0, samples=256, quality=84, tilt=TILT, face_light=5.0):
    """`tall` is the height from sole to crown in metres and fills `high` pixels; gear may stand out above it. `turn` 0 is direction 1 of the sheets."""
    s = bpy.context.scene; r = s.render; r.engine = "CYCLES"; r.film_transparent = True; r.use_compositing = r.use_sequencer = False; r.resolution_percentage = 100
    r.image_settings.media_type = "MULTI_LAYER_IMAGE"; r.image_settings.file_format = "OPEN_EXR_MULTILAYER"; r.image_settings.color_depth = "16"
    c = s.cycles; c.device = "GPU"; c.samples = samples; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 4; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (*SKY, 1); b.inputs[1].default_value = 0.35
    a = math.radians(90 + turn); R = Vector((-math.sin(a - math.pi / 2), math.cos(a - math.pi / 2), 0)); toward = Vector((math.cos(a - math.pi / 2), math.sin(a - math.pi / 2), 0)); rise = math.cos(math.radians(tilt)); back = toward * rise + Vector((0, 0, math.sin(math.radians(tilt)))); up = back.cross(R)
    close(objs); P = cloud(objs); x, y = P @ np.array(R), P @ np.array(up); ppm = high / (tall * rise); pad, air = 10 / ppm, 0.055 * high / ppm; x0, x1, y0, y1 = x.min() - air, x.max() + air, y.min() - pad, y.max() + air; W, H = (math.ceil(v * ppm / 2) * 2 for v in (x1 - x0, y1 - y0))
    cam = bpy.data.cameras.new("eye"); cam.type = "ORTHO"; cam.sensor_fit = "HORIZONTAL"; cam.ortho_scale = x1 - x0; cam.clip_end = 60; eye = bpy.data.objects.new("eye", cam); s.collection.objects.link(eye); s.camera = eye
    eye.matrix_world = Matrix((R, up, back)).transposed().to_4x4(); eye.location = R * ((x0 + x1) / 2) + up * ((y0 + y1) / 2) + back * 20; r.resolution_x, r.resolution_y = W, H
    mid = Vector((0, 0, tall * 0.58)); spot = lambda right, front, high: mid + R * right + toward * front + Vector((0, 0, high))
    face, knees = Vector((0, 0, tall * 0.92)), Vector((0, 0, tall * 0.25)); low = knees + Vector((0, 0, 0.25))
    lamp(spot(-1.8, 1.7, 1.9), mid, 0.35, 210, WARM); lamp(spot(1.6, -1.5, 1.4), mid, 0.5, 330, COOL); lamp(spot(-1.5, -1.9, 1.0), mid, 0.5, 130, COOL)
    lamp(knees + R * 1.7 + toward * -0.7, low, 0.5, 60, COOL); lamp(knees + R * -1.5 + toward * 1.7 + Vector((0, 0, 0.2)), low, 0.9, 26, WARM, 80); lamp(spot(1.9, 2.4, 0.2), mid, 2.4, 24, COOL)
    lamp(face + R * -0.35 + toward * 1.1 + Vector((0, 0, 0.02)), face, 0.30, face_light, FACE, 46)
    out = kit.TMP / "figure.exr"; r.filepath = str(out)
    s.view_layers[0].use_pass_emit = True
    with kit._quiet(): bpy.ops.render.render(write_still=True)
    planes = kit._read_exr(out); v = planes["Combined"]; alpha = np.clip(v[..., 3:4], 0, 1); v, alpha = halo(v[..., :3], alpha, next(x for k, x in planes.items() if k.startswith("Emi"))[..., :3]); v = v / np.maximum(alpha, 1e-3); lum = v @ np.array([0.3, 0.59, 0.11], "f4"); print("LIGHT", round(float(np.average(lum, weights=alpha[..., 0])), 4)); v = np.maximum(v * EXPOSE, 0)
    v = (v * (2.51 * v + 0.03)) / (v * (2.43 * v + 0.59) + 0.14); v = kit.srgb(np.clip(v, 0, 1)); lum = (v @ np.array([0.3, 0.59, 0.11], "f4"))[..., None]; v = lum + (v - lum) * 0.80
    seen = alpha[..., 0] > 0.012; cols, top = np.where(seen.any(0))[0], int(np.argmax(seen.any(1))); cut = (slice(max(0, top - 4), None), slice(max(0, cols[0] - 4), cols[-1] + 5)); v, alpha = v[cut], alpha[cut]
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); kit.webp((np.clip(np.dstack([v, alpha]), 0, 1) * 255 + 0.5).astype("u1"), path, quality); print("FIGURE", path.name, f"{v.shape[1]}x{v.shape[0]}", f"{path.stat().st_size // 1024}KB", flush=True)


# ---------------------------------------------------------------- how each class stands

def plant(b, sink, left, right, hips=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), side=0.0, shift=0.0):
    """Feet as (forward, left, toes out), turns as (yaw, pitch, roll) of hips, chest and head against the ground."""
    p = Pose(b); k = b.tall; p.spin("Pelvis", turn(*hips)); p.P = at(shift * k, side * k, b.leg - sink * k); p.step("L", at(left[0] * k, left[1] * k, 0), left[2]); p.step("R", at(right[0] * k, right[1] * k, 0), -right[2])
    p.bend(*(c - h for c, h in zip(chest, hips))); p.look(*(c - h for c, h in zip(head, chest))); return p


def world(p, name, spot): return Matrix.Rotation(math.radians(90), 4, "Z") @ (p.M[name] @ Vector(spot))


def bulb(at, power, color, size=0.03): l = bpy.data.lights.new("bulb", "POINT"); l.energy = power; l.color = color; l.shadow_soft_size = size; o = bpy.data.objects.new("bulb", l); bpy.context.scene.collection.objects.link(o); o.location = at


def flame(at, way, size=0.20, seed=1.0):
    """A pilot light: tongues that leave the nozzle along `way` and turn upwards."""
    m = bpy.data.materials.new("flame"); m.use_nodes = True; m["close"] = 1; t = kit.Tree(m); u = t.node("Attribute", 2, {"attribute_name": "tip"}); c = t.mix(t.ramp(u, 0.02, 0.22), (0.05, 0.16, 1.0, 1), t.mix(t.ramp(u, 0.25, 0.95), (1.0, 0.42, 0.06, 1), (1.0, 0.13, 0.01, 1)))
    edge = t.ramp(t.node("LayerWeight", 1, Blend=0.5), 0.85, 0.15); alpha = t.mul(edge, t.ramp(u, 1.0, 0.45)); out = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"); t.t.links.new(t.node("MixShader", _0=alpha, _1=t.node("BsdfTransparent"), _2=t.node("Emission", Color=c, Strength=5.0)), out.inputs[0]); a = []
    for i, (long, wide, off) in enumerate(((1.0, 0.24, 0.0), (0.72, 0.17, 0.35), (0.60, 0.15, -0.4))):
        n, seg, co, tip = 18, 14, [], []
        for j in range(n):
            f = j / (n - 1); bend = way.lerp(Vector((0.02, 0.05, 1)), f ** 0.8).normalized(); mid = (at if j == 0 else mid) + bend * size * long / n + Vector((0, 0.02 * off * f, 0)); r = size * wide * (math.sin(math.pi * min(1, f * 0.94 + 0.10)) ** 0.8) * (1 - 0.55 * f); x = bend.orthogonal().normalized(); y = bend.cross(x)
            for k in range(seg): q = 2 * math.pi * k / seg; co.append(mid + (x * math.cos(q) + y * math.sin(q)) * r * (1 + 0.35 * kit.noise3(f * 3 + seed, math.cos(q) + i * 3, math.sin(q)))); tip.append(f)
        o = kit._mesh("flame", co, [(j * seg + k, j * seg + (k + 1) % seg, (j + 1) * seg + (k + 1) % seg, (j + 1) * seg + k) for j in range(n - 1) for k in range(seg)], m, 180); o.data.attributes.new("tip", "FLOAT", "POINT").data.foreach_set("value", tip); o.visible_shadow = False; a.append(o)
    bulb(at + way * size * 0.4 + Vector((0, 0, size * 0.4)), 9.0, (1.0, 0.42, 0.12)); return a


def spark(at, along, size=0.05):
    """An arc that jumps from the tip of the prod."""
    m = bpy.data.materials.new("spark"); m.use_nodes = True; m["close"] = 1; p = kit.principled(m); p.inputs["Emission Color"].default_value = (0.35, 0.85, 1.0, 1); p.inputs["Emission Strength"].default_value = 7.0; a = []
    for i in range(4):
        q = [at + along * size * (j / 5) * (0.6 + 0.4 * i / 3) + Vector([0.35 * size * kit.noise3(j * 1.7 + i * 5, d * 3.1, i) for d in range(3)]) for j in range(6)]; a.append(kit.pipe(q, 0.0016, m, False))
    bulb(at + along * size, 0.8, (0.35, 0.85, 1.0)); return a


def rest_hand(p, side, spot, elbow, close): q, _ = moves.chest(p, *spot); p.reach(side, q, at(*elbow)); p.curl(side, close)


def warden(b, mv, f):
    """Behind the shield, the axe ready."""
    if f:
        p = mv.p = plant(b, 0.060, (0.21, 0.17, 12), (-0.17, -0.19, 40), (-26, 2, 0), (-22, 6, 0), (-6, 2, 0)); mv.shield(p, (0.33, 0.33, 0.86), (1, 0.34, 0.06), (0.02, 0.10, 1), ground=True)
        mv.hand((0.20, -0.27, 1.13), (-0.42, -0.30, 0.86), (0.4, -1, 0.0), ground=True, elbow=at(-0.2, -0.9, -0.7)); return p
    p = mv.p = plant(b, 0.055, (0.20, 0.17, 14), (-0.17, -0.19, 38), (-24, 2, 0), (-16, 5, 0), (-4, 1, 0)); mv.shield(p, (0.30, 0.36, 0.82), (1, 0.30, 0.05), (0.02, 0.04, 1), ground=True)
    mv.hand((0.10, -0.40, 1.18), (0.05, -0.30, 1.0), (0.35, -1, 0.0), ground=True, elbow=at(-0.4, -0.9, -0.6)); return p


def breaker(b, mv, f):
    """The sledge on the shoulder as if it weighed nothing."""
    p = mv.p = plant(b, 0.035, (0.08, 0.20, 24), (-0.06, -0.19, 30), (6, -2, 3), (10, -3, -3), (2, 2, -2), side=-0.02) if not f else plant(b, 0.030, (0.13, 0.15, 20), (-0.08, -0.18, 34), (-14, -2, -3), (-18, -3, 3), (2, 1, 3), side=0.02)
    mv.hand((0.24, -0.17, 1.16), (-0.42, -0.26, 0.86), (0.9, 0.0, 0.4), ground=True, elbow=at(0.0, -0.9, -0.8)); m = p.place()["Pelvis"]; p.reach("L", m + at(0.12, 0.165, 0.065) * b.tall, at(-0.45, 1.0, -0.1)); p.curl("L", 0.75); return p


def outrider(b, mv, f):
    """The rifle across the chest. She rests it on the hip."""
    if f:
        p = mv.p = plant(b, 0.022, (0.12, 0.10, 16), (-0.07, -0.13, 34), (16, 0, -3), (20, 1, 3), (-6, 2, -2), side=0.02); a, d, u = moves.lay(p, "W", (0.16, -0.27, 1.02), (0.26, -0.26, 0.92), (0.8, 0.45, 0.0)); u = (u - d * u.dot(d)).normalized(); p.grip("R", a - u * 0.036 - d * 0.018, (u * 0.95 - d * -0.25).normalized(), elbow=at(-0.6, -0.8, -0.3)); rest_hand(p, "L", (0.21, -0.07, 0.03), (-0.1, 0.8, -0.9), 1.0); return p
    p = mv.p = plant(b, 0.030, (0.14, 0.13, 8), (-0.10, -0.14, 42), (-22, 0, 2), (-26, 3, -1), (4, 2, 0)); mv.rifle((0.24, -0.15, 1.02), (0.22, 0.60, 0.80), (0.9, -0.2, 0.1), ground=True, fore=0.36, elbow=(-0.5, -0.5, -1)); return p


def operator(b, mv, f):
    """Shows what the screen found, the prod already humming."""
    p = mv.p = plant(b, 0.025, (0.12, 0.12, 18), (-0.08, -0.13, 30), (12, 0, -2), (16, 2, 2), (2, 5, -2), side=0.02); mv.screen((0.30, 0.17, 1.08), (-0.80, -0.10, -0.42), (-0.40, 0.12, 0.90), True)
    if f: mv.arc((0.10, -0.33, 0.93), (0.45, -0.22, -0.85), True, (0.8, 0.2, 0.5))
    else: mv.arc((0.17, -0.27, 1.40), (0.25, -0.18, 1), True, (0.25, 1, 0.1), (-0.3, -0.35, -1))
    tip = world(p, "W", (0, -0.335, 0.06)); b.more = spark(tip, (tip - world(p, "W", (0, -0.2, 0.06))).normalized()); return p


def burner(b, mv, f):
    """Both hands on the lance, the pilot light burning. Hers points up and lights her mask."""
    p = mv.p = plant(b, 0.060, (0.16, 0.20, 14), (-0.16, -0.20, 34), (-20, 0, 0), (-18, 7, 0) if not f else (-22, 0, 2), (-4, 4, 0) if not f else (0, 2, 0)); mv.pole(*((0.14, -0.24, 1.00), (0.42, 0.74, -0.30)) if not f else ((0.16, -0.22, 0.98), (0.34, 0.62, 0.56)), True, 0.36)
    tip = world(p, "W", (0, -1.05, 0)); b.more = flame(tip, (tip - world(p, "W", (0, -0.9, 0))).normalized()); return p


def medic(b, mv, f):
    """The dose drawn up and checked."""
    p = mv.p = plant(b, 0.022, (0.10, 0.11, 14), (-0.06, -0.13, 32), (-10, 0, 2), (-14, 2, -3), (2, 3, 2), side=0.02) if not f else plant(b, 0.020, (0.11, 0.10, 20), (-0.05, -0.12, 26), (10, 0, -3), (6, 1, 3), (0, 3, -2), side=0.02)
    mv.gun((0.18, -0.24, 1.37), (0.16, -0.06, 1), True, (0.5, 0.9, 0.0), (-0.3, -0.35, -1)) if not f else mv.gun((0.22, -0.24, 1.26), (0.30, 0.16, 1), True, (0.4, 0.9, 0.0), (-0.3, -0.5, -1)); rest_hand(p, "L", (0.185, 0.085, -0.10) if not f else (0.200, 0.095, -0.045), (-0.25, 0.9, -0.6), 0.8 if not f else 1.35); return p


def fine(b):
    """Rounds the outline of the body and of what was cut from its skin. The face keeps its shape."""
    me = b.mesh.data; group = {g.index for g in b.mesh.vertex_groups if g.name.endswith(("Head", "MJaw", "Neck"))}; head = [any(g.group in group and g.weight > 0.3 for g in v.groups) for v in me.vertices]
    crease = me.attributes.get("crease_edge") or me.attributes.new("crease_edge", "FLOAT", "EDGE")
    for e in me.edges: crease.data[e.index].value = 1.0 if head[e.vertices[0]] or head[e.vertices[1]] else 0.0
    for o in [b.mesh] + [o for o in b.extra if o.name.split(".")[0] in ("sleeves", "gloves", "bracers", "wraps", "plate")]: m = o.modifiers.new("fine", "SUBSURF"); m.levels = m.render_levels = 2; m.boundary_smooth = "PRESERVE_CORNERS"


STAND = {f.__name__: f for f in (warden, breaker, outrider, operator, burner, medic)}


def stand(name, draft=False, high=900):
    import people
    b, mv = people.build(name); b.more = []
    for m in b.mats.values(): q = kit.principled(m).inputs["Metallic"]; [m.node_tree.links.remove(l) for l in list(q.links)]; q.default_value = 0.0; r = kit.principled(m).inputs["Roughness"]; [m.node_tree.links.remove(l) for l in list(r.links)]
    masked = name in ("burner_m", "burner_f", "warden_f"); lum = float(np.dot(kit.rgb(b.tone), (0.3, 0.59, 0.11))) if b.tone else 0.1
    if masked: q = kit.principled(b.mats["head"]); q.inputs["Roughness"].default_value = 0.5
    p = STAND[name[:-2]](b, mv, name.endswith("_f"))
    if b.hose: people.bend_hose(b, p)
    fine(b); p.show(); bpy.context.view_layer.update(); picture([b.everything(), *b.more], float(b.weights()[0][:, 2].max()), kit.ROOT / (".build/look/af" if draft else "art/figures") / f"{name}.webp", high=high, samples=48 if draft else 256, face_light=2.0 if masked else min(6.0, 3.6 * (0.12 / lum) ** 0.8))


if __name__ == "__main__":
    a = kit.args()
    for name in [x for x in a if not x.startswith("--")] or CLASSES:
        try: stand(name, "--draft" in a, next((int(x[7:]) for x in a if x.startswith("--high=")), 560 if "--draft" in a else 900))
        except Exception: print("FAILED", name); traceback.print_exc()
        sys.stdout.flush()

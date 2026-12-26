"""Item icons: real models on a small stage, lit from the upper left. Runs in Blender.

tools/heavy blender -b --factory-startup -P forge/icons.py -- [pack or pack/name ...]
`--new` leaves out what has a picture. Pictures are kept in .build/sources/icons/out and packed into art/icons/<pack>.webp and .json."""
import json, math, os, subprocess, sys, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, numpy as np
from mathutils import Matrix, Vector
import kit

OUT = kit.SOURCES / "icons/out"; SIZE, OVER = 128, 2


def stage(samples=40):
    """One orthographic camera, a warm key from the upper left, a cold edge from behind."""
    kit.reset()
    s = bpy.context.scene; r = s.render; r.engine = "CYCLES"; r.film_transparent = True; r.resolution_x = r.resolution_y = SIZE * OVER; r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"; r.image_settings.color_depth = "16"; r.use_compositing = False; r.use_sequencer = False
    c = s.cycles; c.device = "GPU"; c.samples = samples; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 5; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.film_exposure = 0.25
    s.view_settings.view_transform = "Standard"
    cam = bpy.data.cameras.new("eye"); cam.type = "ORTHO"; cam.ortho_scale = 2.16; eye = bpy.data.objects.new("eye", cam); s.collection.objects.link(eye); s.camera = eye
    a = math.radians(28); eye.location = (0, -20 * math.cos(a), 20 * math.sin(a)); eye.rotation_euler = (math.pi / 2 - a, 0, 0)
    for at, size, power, color in (((-3.4, -4.2, 5.4), 2.2, 620, (1, 0.93, 0.82)), ((4.6, -3.0, 1.2), 4.0, 95, (0.72, 0.86, 1)), ((3.4, 4.2, 3.2), 1.6, 520, (0.70, 0.86, 1)), ((-4.4, 3.0, 1.0), 1.4, 160, (1, 0.82, 0.62))):
        l = bpy.data.lights.new("lamp", "AREA"); l.energy = power; l.size = size; l.color = color; o = bpy.data.objects.new("lamp", l); s.collection.objects.link(o); o.location = at; o.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler(); o["keep"] = 1
    eye["keep"] = 1; w = s.world or bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear()
    env = t.nodes.new("ShaderNodeTexEnvironment"); path = kit.fetch("https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/studio_small_08_1k.hdr", kit.SOURCES / "icons/studio.hdr"); env.image = bpy.data.images.load(str(path))
    bg = t.nodes.new("ShaderNodeBackground"); bg.inputs[1].default_value = 0.42; out = t.nodes.new("ShaderNodeOutputWorld"); t.links.new(env.outputs[0], bg.inputs[0]); t.links.new(bg.outputs[0], out.inputs[0])


def clear():
    for o in list(bpy.context.scene.objects):
        if not o.get("keep"): d = o.data; bpy.data.objects.remove(o); d and d.users == 0 and isinstance(d, bpy.types.Mesh) and bpy.data.meshes.remove(d)
    for m in list(bpy.data.materials):
        if not m.users: bpy.data.materials.remove(m)
    for i in list(bpy.data.images):
        if not i.users: bpy.data.images.remove(i)


def points(o): co = np.empty(len(o.data.vertices) * 3, "f"); o.data.vertices.foreach_get("co", co); return co.reshape(-1, 3)


VIEW = Vector((0, -math.cos(math.radians(28)), math.sin(math.radians(28)))); UPWARD = Vector((0, math.sin(math.radians(28)), math.cos(math.radians(28)))); RIGHT = Vector((1, 0, 0))


def one(obj):
    """Everything in one mesh with its size brought to about two units."""
    obj = kit.join([o for o in kit.family(obj)]) if isinstance(obj, (list, tuple)) or obj.type != "MESH" or obj.modifiers or obj.children or obj.matrix_world != Matrix() else obj
    p = points(obj); lo, hi = np.percentile(p, 0.05, 0), np.percentile(p, 99.95, 0); k = 2 / max(float(np.linalg.norm(hi - lo)), 1e-6); obj.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-Vector((lo + hi) / 2))); return obj


def lay(obj, lean=45, roll=20, flip=False, over=False, tilt=0):
    """Lays the longest side along a diagonal and shows the broad side. `flip` turns the ends round, `over` the faces."""
    p = points(obj); size = p.max(0) - p.min(0); a = np.argsort(-size); axes = [Vector([float(i == k) for i in range(3)]) for k in a]
    u = RIGHT * math.cos(math.radians(lean)) + UPWARD * math.sin(math.radians(lean)); u = (-u if flip else u); n = -VIEW if over else VIEW; v = n.cross(u); old = Matrix(axes).transposed()
    if old.determinant() < 0: axes[2] = -axes[2]; old = Matrix(axes).transposed()
    m = Matrix((u, v, n)).transposed() @ old.inverted(); m = Matrix.Rotation(math.radians(tilt), 3, v) @ Matrix.Rotation(math.radians(roll), 3, u) @ m; obj.data.transform(m.to_4x4()); return obj


def stand(obj, yaw=-32, pitch=0, roll=0): obj.data.transform((Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y") @ Matrix.Rotation(math.radians(yaw), 4, "Z"))); return obj


def shoot(obj, name, fill=0.94, tone=0.36, sat=1.0):
    s = bpy.context.scene; p = points(obj); x = p @ np.array(RIGHT, "f"); y = p @ np.array(UPWARD, "f"); w = max(x.max() - x.min(), y.max() - y.min()); k = 2.16 * fill / float(w)
    mid = RIGHT * float(x.max() + x.min()) / 2 + UPWARD * float(y.max() + y.min()) / 2; obj.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-mid)); obj.data.update()
    path = kit.TMP / "item.png"; s.render.filepath = str(path)
    with kit._quiet(): bpy.ops.render.render(write_still=True)
    v = kit.read(path); a = v[..., 3]; rgb = v[..., :3] / np.maximum(a, 1e-3)[..., None]; rgb = kit.linear(np.clip(rgb, 0, 1)) / 0.25; solid = a > 0.6
    lum = rgb @ np.array([0.25, 0.65, 0.10], "f"); mean = float(np.exp(np.log(np.minimum(lum[solid], 1) + 0.02).mean())); want = tone ** 2.2 / mean; gain = np.clip(want ** (0.80 if want > 1 else 0.65), 0.5, 3.4); rgb = rgb * gain; top = rgb.max(-1, keepdims=True); soft = top / (1 + top ** 2.4) ** (1 / 2.4); rgb = rgb * soft / np.maximum(top, 1e-4); rgb = rgb + (soft - rgb) * np.clip((top - 1.5) / 9, 0, 0.75)
    v = np.dstack([rgb * a[..., None], a]); n = SIZE; v = v.reshape(n, OVER, n, OVER, 4).mean((1, 3)); a = v[..., 3]; rgb = kit.srgb(v[..., :3] / np.maximum(a, 1e-3)[..., None]); g = rgb @ np.array([0.3, 0.59, 0.11], "f"); rgb = g[..., None] + (rgb - g[..., None]) * sat
    rgb = (rgb - 0.4) * 1.10 + 0.4; rgb = rgb + (rgb - kit._blur(rgb)) * 0.55; edge = np.clip(a - np.pad(a, ((2, 0), (2, 0)))[:-2, :-2], 0, 1) * a; rgb = rgb + (edge * 0.20 * (1 - np.clip(rgb.max(-1), 0, 1)))[..., None] * np.array([1.0, 0.97, 0.90], "f"); rgb, _ = kit._spread(np.clip(rgb, 0, 1), a, 3)
    OUT.mkdir(parents=True, exist_ok=True); kit.write((np.dstack([np.clip(rgb, 0, 1), a]) * 255 + 0.5).astype("u1"), OUT / (name.replace("/", "__") + ".png")); print("ICON", name, f"gain {gain:.2f}", flush=True)


def wanted():
    """Every icon the items name, by pack."""
    packs = {}
    for f in sorted((kit.ROOT / "content/items").glob("*.json")):
        for i in json.loads(f.read_text()).get("items", []): pack, _, n = i["icon"].partition("/"); packs.setdefault(pack, []); n in packs[pack] or packs[pack].append(n)
    return packs


def save(packs):
    for pack, names in packs.items():
        have = [n for n in names if (OUT / f"{pack}__{n}.png").exists()]
        if not have: continue
        sheet = np.zeros((SIZE * -(-len(have) // 16), SIZE * min(16, len(have)), 4), "u1"); frames = []
        for i, n in enumerate(have): x, y = i % 16 * SIZE, i // 16 * SIZE; sheet[y:y + SIZE, x:x + SIZE] = (kit.read(OUT / f"{pack}__{n}.png") * 255 + 0.5).astype("u1"); frames.append([x, y, SIZE, SIZE, SIZE // 2, SIZE // 2])
        path = kit.ROOT / "art/icons" / pack; path.parent.mkdir(parents=True, exist_ok=True); kit.webp(sheet, f"{path}.webp", 90)
        kit._swap(f"{path}.json", json.dumps({"size": [sheet.shape[1], sheet.shape[0]], "zmax": 1.0, "frames": frames, "names": {n: i for i, n in enumerate(have)}}, separators=(",", ":")).encode()); print("PACK", pack, len(have), "missing", [n for n in names if n not in have], flush=True)


def weight(): return int(subprocess.run(["ps", "-o", "rss=", "-p", str(os.getpid())], capture_output=True, text=True).stdout) / 1048576


if __name__ == "__main__":
    from icons_things import THINGS
    packs, ask = wanted(), kit.args(); new = "--new" in ask; ask = [x for x in ask if x != "--new"]; stage()
    for pack, names in packs.items():   # every pack is saved as soon as it is drawn
        todo = [n for n in names if f"{pack}/{n}" in THINGS and (not ask or pack in ask or f"{pack}/{n}" in ask) and not (new and (OUT / f"{pack}__{n}.png").exists())]
        for n in todo:
            clear()
            try: obj, how = THINGS[f"{pack}/{n}"](); shoot(obj, f"{pack}/{n}", **how)
            except Exception: print("FAULT", f"{pack}/{n}", traceback.format_exc().strip().splitlines()[-3:], flush=True)
        if todo: save({pack: names}); g = weight(); print(f"WEIGHT {g:.2f} GB", flush=True)
        if todo and g > 1.5 and sys.platform == "darwin": print("STOPPED after", pack, flush=True); break
    print("undrawn", [f"{p}/{n}" for p, l in packs.items() for n in l if f"{p}/{n}" not in THINGS], flush=True)

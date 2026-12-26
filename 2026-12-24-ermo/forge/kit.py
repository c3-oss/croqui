"""Models in, ermo sheets out. Runs inside Blender 5.2; see forge/README.md."""
import atexit, json, math, os, random, shutil, subprocess, sys, tempfile, time, zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bmesh, bpy
import numpy as np
import OpenImageIO as oiio
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / ".build/sources"
PPM = 80 * math.sqrt(2)
UP = 40 * math.sqrt(6)
DIRS = (1, 0, 7, 6, 5)
AGENT = "asset-fetcher/1.0"
CWEBP = next((p for p in ("/opt/homebrew/bin/cwebp",) if os.path.exists(p)), None) or shutil.which("cwebp") or "cwebp"

(ROOT / ".build/tmp").mkdir(parents=True, exist_ok=True)
TMP = Path(tempfile.mkdtemp(prefix=f"forge-{os.getpid()}-", dir=ROOT / ".build/tmp"))
atexit.register(shutil.rmtree, TMP, True)


# ---------------------------------------------------------------- scene

def reset(samples=24, ao=(0.75, 0.75), sky=0.16, ground=True):
    """Empties Blender and sets the camera. `ao` is (creases, broad) strength, `sky` darkens what faces down."""
    global _stage, _ao
    for block in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras,
                  bpy.data.lights, bpy.data.collections, bpy.data.armatures, bpy.data.images, bpy.data.actions):
        for item in list(block): block.remove(item)
    for scene in list(bpy.data.scenes)[1:]: bpy.data.scenes.remove(scene)
    bpy.context.scene.name = "work"
    _ao = (*ao, sky)
    st = _stage = bpy.data.scenes.new("stage")
    prefs = bpy.context.preferences.addons["cycles"].preferences
    r = st.render; metal = sys.platform == "darwin"
    if metal:
        prefs.compute_device_type = "METAL"; prefs.get_devices()
        for d in prefs.devices: d.use = d.type == "METAL"
    elif threads := int(os.environ.get("FORGE_THREADS", 0)): r.threads_mode = "FIXED"; r.threads = threads
    r.engine = "CYCLES"; r.film_transparent = True; r.use_persistent_data = True
    r.resolution_percentage = 100; r.use_compositing = False; r.use_sequencer = False
    r.image_settings.media_type = "MULTI_LAYER_IMAGE"; r.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    r.image_settings.color_depth = "16"; r.image_settings.exr_codec = "NONE"
    c = st.cycles
    c.device = "GPU" if metal else "CPU"; c.samples = samples; c.use_adaptive_sampling = False; c.use_denoising = False
    c.max_bounces = 0; c.transparent_max_bounces = 24; c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.25
    layer = st.view_layers[0]
    for name in ("gb_n", "gb_h"):
        a = layer.aovs.add(); a.name = name; a.type = "COLOR"
    cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.sensor_fit = "HORIZONTAL"
    cam.clip_start = 1; cam.clip_end = 400
    st.camera = bpy.data.objects.new("cam", cam); st.collection.objects.link(st.camera)
    st.camera.rotation_euler = (math.radians(60), 0, math.radians(45))
    if ground:
        floor = _mesh("floor", [(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [(0, 1, 2, 3)], link=False)
        st.collection.objects.link(floor); floor.visible_camera = False
    return bpy.context.scene


def project(x, y, z=0.0):
    """Game metres to reference pixels."""
    return (x - y) * 80, (x + y) * 40 - z * UP


def family(objs):
    """The objects and everything parented to them."""
    seen = []
    for o in objs if isinstance(objs, (list, tuple, set)) else [objs]:
        for p in [o, *o.children_recursive]:
            if p not in seen: seen.append(p)
    return seen


def _extent(empties):
    """Pixel box of the first instance around its origin, and the greatest height, for every direction."""
    layer = _stage.view_layers[0]; layer.update()
    clouds, cache = [], {}
    for inst in layer.depsgraph.object_instances:
        if not inst.is_instance or not inst.parent or inst.parent.original != empties[0]: continue
        ob = inst.object; key = ob.original.name_full + ob.type
        if ob.type in {"EMPTY", "ARMATURE", "LIGHT", "CAMERA"}: continue
        if key not in cache:
            try:
                me = ob.to_mesh(); co = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", co); ob.to_mesh_clear()
                co = co.reshape(-1, 3)
            except RuntimeError: co = np.array(ob.bound_box, "f")
            cache[key] = co
        co = cache[key]
        if len(co):
            m = np.array(inst.matrix_world, "f"); clouds.append(co @ m[:3, :3].T + m[:3, 3])
    if not clouds: raise ValueError("nothing to draw")
    p = np.concatenate(clouds) - np.array(empties[0].location, "f")
    p = (p @ np.array(empties[0].matrix_world.to_3x3(), "f"))
    return p


def shoot(objs, dirs=(0,), turn=0.0):
    """Draws the objects once per facing. Returns a list of frames: dicts of float arrays and the foot."""
    objs = [o for o in family(objs) if not o.hide_render]
    for o in objs:
        for s in o.material_slots:
            if s.material is None: s.material = _default()
            _gbuffer(s.material)
        if o.type in {"MESH", "CURVE", "FONT", "SURFACE"} and not o.material_slots:
            o.data.materials.append(_default()); _gbuffer(_default())
    col = bpy.data.collections.new("subject")
    for o in objs: col.objects.link(o)
    empties = []; t0 = time.time()
    for d in dirs:
        e = bpy.data.objects.new("dir", None); e.instance_type = "COLLECTION"; e.instance_collection = col
        e.rotation_euler.z = -math.radians(45 * d + turn); _stage.collection.objects.link(e); empties.append(e)
    try:
        cloud = _extent(empties)
        boxes = []
        for e in empties:
            q = cloud @ np.array(e.rotation_euler.to_matrix(), "f").T
            sx = (q[:, 0] + q[:, 1]) * 80; sy = (q[:, 0] - q[:, 1]) * 40 - q[:, 2] * UP
            boxes.append((math.floor(sx.min() / 2) * 2 - 4, math.floor(sy.min() / 2) * 2 - 4,
                          math.ceil(sx.max() / 2) * 2 + 4, math.ceil(sy.max() / 2) * 2 + 4))
        gap = 110 if len(dirs) > 1 else 0
        width = sum(b[2] - b[0] for b in boxes) + gap * (len(boxes) - 1)
        top = min(b[1] for b in boxes); height = max(b[3] for b in boxes) - top
        x, feet = 0, []
        for e, b in zip(empties, boxes):
            feet.append((x - b[0], -top)); s = feet[-1][0] / 160
            e.location = (s, s, 0); x += b[2] - b[0] + gap
        cam = _stage.camera; cam.data.ortho_scale = width / PPM
        a = width / 2 / PPM; c = (-top - height / 2) / PPM
        right = Vector((1, 1, 0)) / math.sqrt(2); up = Vector((-1, 1, 0)) / math.sqrt(8) + Vector((0, 0, math.sqrt(3) / 2))
        back = Vector((1, -1, 0)) * math.sqrt(3 / 8) + Vector((0, 0, 0.5))
        cam.location = right * a + up * c + back * 150
        r = _stage.render; r.resolution_x = width; r.resolution_y = height
        path = TMP / "shot.exr"; r.filepath = str(path); t1 = time.time()
        with _quiet(): bpy.ops.render.render(write_still=True, scene="stage")
        t2 = time.time(); planes = _read_exr(path); CLOCK[0] += t1 - t0; CLOCK[1] += t2 - t1
        frames = []
        for (fx, fy), b in zip(feet, boxes):
            s = (slice(b[1] - top, b[3] - top), slice(fx + b[0], fx + b[2]))
            frames.append(_frame(planes["Combined"][s], planes["gb_n"][s], planes["gb_h"][s], (-b[0], -b[1])))
        return frames
    finally:
        for e in empties: bpy.data.objects.remove(e)
        bpy.data.collections.remove(col)


CLOCK = [0.0, 0.0]  # seconds spent on geometry and on rendering


class _quiet:
    """Swallows the renderer's progress lines, which come from C."""
    def __enter__(self):
        sys.stdout.flush()
        self.keep = os.dup(1); null = os.open(os.devnull, os.O_WRONLY); os.dup2(null, 1); os.close(null)
    def __exit__(self, *_): sys.stdout.flush(); os.dup2(self.keep, 1); os.close(self.keep)


def _read_exr(path):
    f = oiio.ImageInput.open(str(path)); out, i = {}, 0
    while f.seek_subimage(i, 0):
        s = f.spec(); px = f.read_image(i, 0, 0, s.nchannels, "float").reshape(s.height, s.width, s.nchannels)
        names = [n.split(".") for n in s.channelnames]
        for part in {n[-2] for n in names}:
            idx = [names.index(next(n for n in names if n[-2] == part and n[-1] == c)) for c in "RGBA"
                   if any(n[-2] == part and n[-1] == c for n in names)]
            out[part] = px[:, :, idx]
        i += 1
    f.close()
    return out


def _frame(rgba, nrm, hgw, foot):
    alpha = np.clip(rgba[..., 3], 0, 1); a = np.maximum(alpha, 1e-4)[..., None]
    w = np.maximum(hgw[..., 2:3], 1e-4)
    n = nrm[..., :3] / w; n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-4)
    return {"rgb": rgba[..., :3] / a, "a": alpha, "nx": n[..., 0], "ny": -n[..., 1], "nz": n[..., 2],
            "h": hgw[..., 0] / w[..., 0], "g": np.clip(hgw[..., 1] / w[..., 0], 0, 1), "foot": foot}


# ---------------------------------------------------------------- sheets

def srgb(v): v = np.clip(v, 0, 1); return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
def linear(v): v = np.asarray(v, "f"); return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def _blur(v):
    p = np.pad(v, ((1, 1), (1, 1)) + ((0, 0),) * (v.ndim - 2), "edge")
    p = p[:-2] + 2 * p[1:-1] + p[2:]; return (p[:, :-2] + 2 * p[:, 1:-1] + p[:, 2:]) / 16


def _spread(values, weight, rounds=6):
    """Pushes values outwards from where weight is set."""
    v, w = values * weight[..., None], weight.copy()
    for _ in range(rounds):
        bv, bw = _blur(v), _blur(w); grow = w < 1e-3
        v[grow] = bv[grow] * 1.0; w[grow] = bw[grow]
        big = grow & (w > 1e-6); v[big] /= w[big][:, None]; w[big] = 1.0
    return np.where(w[..., None] > 1e-6, v / np.maximum(w, 1e-6)[..., None], 0), w


class Sheet:
    """Collects frames and writes `name.webp`, `name.relief.webp`, `name.json`. `name` is like `art/props/verge_a`."""

    def __init__(self, name, quality=84, relief_quality=85, sharpen=0.35, saturation=1.0, gain=1.0, contrast=1.0, limit=4096, ceiling=1.0):
        self.path = Path(name) if Path(name).is_absolute() else ROOT / name
        self.q, self.rq, self.limit = quality, relief_quality, limit
        self.look = (sharpen, saturation, gain, contrast)
        self.ceiling = ceiling
        self.frames, self.names, self.anims, self.t0 = [], {}, {}, time.time()

    def add(self, frame): self.frames.append(self._pack8(frame)); return len(self.frames) - 1

    def still(self, name, objs, turn=0.0):
        """One picture of the objects as they stand. `turn` is in game degrees (clockwise from above)."""
        self.names[name] = self.add(shoot(objs, turn=turn)[0])

    def anim(self, name, objs, n, pose, fps=10, loop=True, dirs=5, turn=0.0, **extra):
        """`pose(i)` sets the scene for frame i of n. With five dirs the model must face Blender +X.

        `extra` goes into the sheet: metres=1.5 per cycle of a walk or run, hit=0.5 for the moment of a blow."""
        facing = DIRS if dirs == 5 else (0,)
        got = []
        for i in range(n):
            if pose: pose(i)
            got.append(shoot(objs, facing, turn))
        first = len(self.frames)
        for d in range(len(facing)):
            for i in range(n): self.add(got[i][d])
        self.anims[name] = {"first": first, "n": n, "dirs": len(facing), "fps": fps, "loop": loop, **extra}

    def _pack8(self, f):
        sharpen, sat, gain, contrast = self.look
        a = f["a"]; solid = a > 1 / 255
        if not solid.any(): solid[f["foot"][1] % a.shape[0], f["foot"][0] % a.shape[1]] = True
        ys, xs = np.where(solid.any(1))[0], np.where(solid.any(0))[0]
        y0, y1, x0, x1 = ys[0] // 2 * 2, -(-(ys[-1] + 1) // 2) * 2, xs[0] // 2 * 2, -(-(xs[-1] + 1) // 2) * 2
        s = (slice(y0, y1), slice(x0, x1)); a = a[s]
        rgb = srgb(f["rgb"][s] * gain)
        if self.ceiling < 1:  # bright albedo rolls off below the ceiling, glow keeps its colour
            top = rgb.max(-1, keepdims=True); knee = self.ceiling * 0.62; room = self.ceiling - knee
            soft = np.where(top > knee, knee + room * (1 - np.exp(-(top - knee) / room)), top); rgb = rgb * np.where(f["g"][s][..., None] > 0.2, 1, soft / np.maximum(top, 1e-4))
        rgb, _ = _spread(rgb, a, 3)
        if sharpen: rgb = rgb + (rgb - _blur(rgb)) * sharpen * np.minimum(a, 1)[..., None]
        if contrast != 1: rgb = (rgb - 0.35) * contrast + 0.35
        if sat != 1: g = rgb @ np.array([0.3, 0.59, 0.11], "f"); rgb = g[..., None] + (rgb - g[..., None]) * sat
        h, w = a.shape
        rel = np.stack([f["nx"][s], f["ny"][s], f["h"][s], f["g"][s]], -1) * a[..., None]
        half = lambda v: v.reshape(h // 2, 2, w // 2, 2, *v.shape[2:]).mean((1, 3))
        wa = half(a); rel = half(rel) / np.maximum(wa, 1e-4)[..., None]
        rel, _ = _spread(rel, wa, 5)
        color = (np.dstack([np.clip(rgb, 0, 1), a]) * 255 + 0.5).astype("u1")
        return color, rel.astype("f2"), (int(f["foot"][0] - x0), int(f["foot"][1] - y0))

    def save(self, zmax=None):
        """Packs and writes the three files. Returns the size."""
        sizes = [(c.shape[1], c.shape[0]) for c, _, _ in self.frames]
        W, H, at = pack(sizes, self.limit)
        color = np.zeros((H, W, 4), "u1"); rel = np.zeros((4, H // 2, W // 2), "f"); rel[:2] = 0.5
        zmax = zmax or max(0.1, max(float(r[..., 2].max()) for _, r, _ in self.frames))
        rows = []
        for (c, r, foot), (x, y) in zip(self.frames, at):
            h, w = c.shape[:2]; color[y:y + h, x:x + w] = c
            s = (slice(y // 2, (y + h) // 2), slice(x // 2, (x + w) // 2)); r = r.astype("f")
            on = np.abs(r).sum(-1) > 0
            rel[0][s] = 0.5 + r[..., 0] / 2; rel[1][s] = 0.5 + r[..., 1] / 2
            rel[2][s] = np.where(on, r[..., 2] / zmax, 0); rel[3][s] = r[..., 3]
            rows.append([x, y, w, h, *foot])
        self.path.parent.mkdir(parents=True, exist_ok=True)
        t1 = time.time(); rel = (np.clip(rel.reshape(-1, W // 2), 0, 1) * 255 + 0.5).astype("u1")
        with ThreadPoolExecutor(2) as pool: list(pool.map(webp, (color, rel), (f"{self.path}.webp", f"{self.path}.relief.webp"), (self.q, self.rq)))
        t1 = time.time() - t1
        meta = {"size": [W, H], "zmax": round(zmax, 3), "frames": rows}
        if self.names: meta["names"] = self.names
        if self.anims: meta["anims"] = self.anims
        _swap(f"{self.path}.json", json.dumps(meta, separators=(",", ":")).encode())
        kb = [os.path.getsize(f"{self.path}{e}") // 1024 for e in (".webp", ".relief.webp")]
        print(f"SHEET {self.path.relative_to(ROOT)} {W}x{H} frames={len(rows)} colour={kb[0]}KB relief={kb[1]}KB "
              f"zmax={zmax:.2f} {time.time() - self.t0:.0f}s (geometry {CLOCK[0]:.0f}, render {CLOCK[1]:.0f}, webp {t1:.0f})", flush=True)
        return W, H


def pack(sizes, limit=4096, gap=2):
    """Skyline packing. Returns width, height and the corners, choosing the tightest width."""
    area = sum((w + gap) * (h + gap) for w, h in sizes); widest = max(w for w, _ in sizes) + gap
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0])); best = None
    for k in (0.8, 1.0, 1.2, 1.45, 1.8):
        W = min(limit, max(widest, int(math.sqrt(area) * k))); W += W % 2
        if best and W == best[0]: continue
        line, at, H = [(0, 0, W)], [None] * len(sizes), 0
        for i in order:
            w, h = sizes[i][0] + gap, sizes[i][1] + gap; w = min(w, W); spot = None
            for j in range(len(line)):
                x, y, k2, left = line[j][0], 0, j, w
                if x + w > W: break
                while left > 0: y = max(y, line[k2][1]); left -= line[k2][2]; k2 += 1
                if spot is None or (y, x) < spot[:2]: spot = (y, x)
            y, x = spot; at[i] = (x, y); H = max(H, y + h - gap); new = []
            for sx, sy, sw in line:
                if sx + sw <= x or sx >= x + w: new.append((sx, sy, sw)); continue
                if sx < x: new.append((sx, sy, x - sx))
                if sx + sw > x + w: new.append((x + w, sy, sx + sw - x - w))
            new.append((x, y + h, w)); new.sort(); line = []
            for seg in new:
                if line and line[-1][1] == seg[1] and line[-1][0] + line[-1][2] == seg[0]: line[-1] = (line[-1][0], seg[1], line[-1][2] + seg[2])
                else: line.append(seg)
        H += H % 2
        if H <= limit and (best is None or W * H < best[0] * best[1]): best = (W, H, at)
    if not best: raise ValueError(f"{len(sizes)} frames need {area / 1e6:.1f} Mpx and do not fit {limit}x{limit}: use fewer or split the pack")
    return best


def _swap(path, data):
    tmp = f"{path}.{os.getpid()}"; Path(tmp).write_bytes(data); os.replace(tmp, path)


def webp(pixels, path, quality=84, method=4):
    """Writes u8 pixels (grey, RGB or RGBA) as lossy WebP with lossless alpha. Several may run at once."""
    fd, png = tempfile.mkstemp(".png", dir=TMP); os.close(fd); out = Path(png).with_suffix(".webp"); write(pixels, png, 1)
    subprocess.run([CWEBP, "-quiet", "-mt", "-q", str(quality), "-alpha_q", "100", "-m", str(method), "-sharp_yuv",
                    png, "-o", str(out)], check=True)
    _swap(path, out.read_bytes()); os.remove(png); out.unlink()


def write(pixels, path, packed=6):
    pixels = pixels[..., None] if pixels.ndim == 2 else pixels
    spec = oiio.ImageSpec(pixels.shape[1], pixels.shape[0], pixels.shape[2], "uint8"); spec.attribute("png:compressionLevel", packed)
    f = oiio.ImageOutput.create(str(path)); f.open(str(path), spec)
    f.write_image(np.ascontiguousarray(pixels)); f.close()


def read(path):
    """Any picture as floats 0..1, height x width x channels, not converted."""
    f = oiio.ImageInput.open(str(path)); s = f.spec(); px = f.read_image("float"); f.close()
    return px.reshape(s.height, s.width, s.nchannels)


# ---------------------------------------------------------------- materials

class Tree:
    """Short hand for shader nodes. Values may be numbers, colours or sockets."""

    def __init__(self, mat, tag=""): self.mat, self.t, self.tag = mat, mat.node_tree, tag

    def node(self, kind, out=0, props=None, **ins):
        n = self.t.nodes.new("ShaderNode" + kind)
        if self.tag: n.name = self.tag + n.name
        for k, v in (props or {}).items(): setattr(n, k, v)
        for k, v in ins.items():
            s = n.inputs[int(k[1:])] if k[0] == "_" else n.inputs[k.replace("_", " ")]
            self.put(s, v)
        return n.outputs[out]

    def put(self, socket, v):
        if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, socket)
        elif v is not None:
            if socket.type == "RGBA" and not isinstance(v, (int, float)) and len(v) == 3: v = (*v, 1)
            if socket.type == "VECTOR" and not isinstance(v, (int, float)): v = tuple(v)[:3]
            if socket.type in {"RGBA", "VECTOR"} and isinstance(v, (int, float)): v = (v,) * len(socket.default_value)
            socket.default_value = v

    def math(self, op, a, b=0.0, clamp=False): return self.node("Math", props={"operation": op, "use_clamp": clamp}, _0=a, _1=b)
    def mul(self, a, b): return self.math("MULTIPLY", a, b)
    def ramp(self, v, lo, hi): return self.node("MapRange", props={"interpolation_type": "SMOOTHSTEP"}, _0=v, _1=lo, _2=hi, _3=0.0, _4=1.0)
    def mix(self, f, a, b, blend="MIX"):
        n = self.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = blend
        if self.tag: n.name = self.tag + n.name
        self.put(n.inputs[0], f); self.put(n.inputs[6], a); self.put(n.inputs[7], b); return n.outputs[2]
    def noise(self, at, scale, detail=5.0, rough=0.6): return self.node("TexNoise", Vector=at, Scale=scale, Detail=detail, Roughness=rough)
    def xyz(self, v, axis): return self.node("SeparateXYZ", axis, _0=v)
    def ao(self, distance, samples=4, inside=False, normal=None):
        return self.node("AmbientOcclusion", 1, {"samples": samples, "inside": inside}, Distance=distance, Normal=normal)
    def source(self, socket): return socket.links[0].from_socket if socket.is_linked else tuple(socket.default_value) if hasattr(socket.default_value, "__len__") else socket.default_value


def principled(mat): return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _default():
    m = bpy.data.materials.get("kit_grey")
    return m or paint("kit_grey", (0.3, 0.29, 0.27))


def rgb(c):
    """`"#8a4b2c"` or an sRGB triple to linear."""
    if isinstance(c, str): c = [int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(float(v) for v in linear(c[:3]))


def paint(name, color=(0.3, 0.3, 0.3), metal=0.0, glow=0.0, alpha=1.0, vary=0.12):
    """A flat material. `color` is linear (use rgb("#..") for sRGB). `glow` 0..1 makes it shine by itself."""
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    p = principled(m); p.inputs["Base Color"].default_value = (*color, 1); p.inputs["Metallic"].default_value = metal
    p.inputs["Alpha"].default_value = alpha
    if glow: p.inputs["Emission Color"].default_value = (*color, 1); p.inputs["Emission Strength"].default_value = glow
    elif vary:
        t = Tree(m); n = t.noise(t.node("TexCoord", 3), 6.0)
        t.put(p.inputs["Base Color"], t.mix(1.0, (*color, 1), t.node("CombineColor", _0=(v := t.math("ADD", t.mul(n, vary * 4), 1 - vary * 2)), _1=v, _2=v), "MULTIPLY"))
    return m


def texture(id, res="1k", scale=1.0, tint=None, bump=1.0):
    """A Poly Haven texture as a material, box mapped in object space. `scale` is repeats per metre."""
    m = bpy.data.materials.new(id)
    if not m.node_tree: m.use_nodes = True
    p, t, maps = principled(m), Tree(m), ph_texture(id, res)
    at = t.node("Mapping", Vector=t.node("TexCoord", 3), Scale=(scale,) * 3)
    def img(kind, data=False):
        n = t.t.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(maps[kind]), check_existing=True)
        if data: n.image.colorspace_settings.name = "Non-Color"
        n.projection = "BOX"; n.projection_blend = 0.25; t.put(n.inputs[0], at); return n.outputs[0]
    c = img("Diffuse")
    t.put(p.inputs["Base Color"], t.mix(1.0, c, (*tint, 1), "MULTIPLY") if tint else c)
    if "Displacement" in maps and bump:
        t.put(p.inputs["Normal"], t.node("Bump", Strength=min(1, 0.6 * bump), Distance=0.02 * bump, Height=img("Displacement", True)))
    return m


OVER = {  # colour pairs, linear
    "rust": ((0.080, 0.028, 0.013), (0.205, 0.075, 0.030)), "grime": ((0.016, 0.013, 0.010), (0.045, 0.036, 0.026)),
    "soot": ((0.006, 0.006, 0.006), (0.022, 0.020, 0.018)), "dust": ((0.20, 0.165, 0.125), (0.33, 0.28, 0.215)),
    "ash": ((0.24, 0.235, 0.225), (0.42, 0.41, 0.395)), "moss": ((0.022, 0.034, 0.010), (0.075, 0.095, 0.024)),
    "frost": ((0.46, 0.53, 0.58), (0.74, 0.80, 0.84)), "salt": ((0.50, 0.49, 0.46), (0.74, 0.73, 0.70)),
    "mud": ((0.045, 0.031, 0.020), (0.105, 0.075, 0.048)), "bare": ((0.10, 0.10, 0.10), (0.30, 0.29, 0.28)),
    "glass": ((0.02, 0.18, 0.17), (0.12, 0.50, 0.46)), "blood": ((0.030, 0.004, 0.003), (0.085, 0.012, 0.008))}


def weather(target, space="object", scale=1.0, seed=0.0, fade=1.0, **amounts):
    """Lays dirt over the base colour. Amounts 0..1: rust streaks wear grime soot dust ash moss frost salt mud wet blood glass.

    `space="rest"` pins noise, dust and mud to bodies that bend (call rest(obj) once, in the standing pose). `fade` multiplies the clean colour's saturation."""
    mats = [target] if isinstance(target, bpy.types.Material) else {s.material for o in family(target) for s in o.material_slots if s.material}
    for m in mats:
        p = principled(m)
        if not p: continue
        t = Tree(m); m["gb"] = 0
        where = t.node("Attribute", 1, {"attribute_name": "rest"}) if space == "rest" else t.node("TexCoord", 3) if space == "object" else t.node("NewGeometry", 0)
        at = t.node("Mapping", Vector=where, Scale=(scale,) * 3, Location=(seed * 3.7, seed * 1.3, seed * 2.1))
        up = t.xyz(t.node("Attribute", 1, {"attribute_name": "rest_normal"}) if space == "rest" else t.node("NewGeometry", 1), 2)
        big, mid, fine = t.noise(at, 2.3), t.noise(at, 9.0, 6.0, 0.65), t.noise(at, 42.0, 3.0)
        crease = t.ramp(t.ao(0.16), 0.95, 0.35)
        c = t.source(p.inputs["Base Color"])
        if fade != 1: c = t.node("HueSaturation", Saturation=fade, Color=c)
        def lay(kind, mask, c):
            lo, hi = OVER[kind]; return t.mix(mask, c, t.mix(t.ramp(fine, 0.25, 0.75), (*lo, 1), (*hi, 1)))
        def spots(n, amount, soft=0.10): return t.ramp(n, 0.74 - 0.5 * amount, 0.74 - 0.5 * amount + soft)
        patch = t.math("ADD", t.mul(big, 0.55), t.mul(mid, 0.45))
        for kind, k in amounts.items():
            if not k: continue
            if kind == "wear":
                bevel = t.node("Bevel", props={"samples": 4}, Radius=0.012)
                edge = t.math("SUBTRACT", 1.0, t.node("VectorMath", 1, {"operation": "DOT_PRODUCT"}, _0=bevel, _1=t.node("NewGeometry", 1)))
                c = lay("bare", t.mul(t.ramp(edge, 0.01, 0.10), t.ramp(mid, 0.72 - 0.5 * k, 0.8 - 0.4 * k)), c)
            elif kind == "rust":
                c = lay("rust", t.math("MAXIMUM", spots(patch, k), t.mul(crease, t.ramp(mid, 0.62 - 0.4 * k, 0.8 - 0.4 * k))), c)
            elif kind == "streaks":
                thin = t.node("Mapping", Vector=at, Scale=(1, 1, 0.07))
                c = lay("rust", t.mul(t.ramp(t.noise(thin, 16.0, 3.0), 0.66 - 0.25 * k, 0.8 - 0.2 * k), 0.75 * k), c)
            elif kind in ("grime", "soot"):
                c = lay(kind, t.math("MINIMUM", t.math("ADD", t.mul(crease, 0.9 * k), t.mul(t.ramp(patch, 0.68 - 0.4 * k, 0.8 - 0.2 * k), 0.8 * k)), 0.94), c)
            elif kind in ("dust", "ash", "moss", "frost", "salt", "glass"):
                top = t.ramp(t.math("ADD", up, t.mul(t.math("SUBTRACT", patch, 0.5), 1.6)), 1.05 - 0.9 * k, 1.35 - 0.7 * k)
                extra = t.mul(spots(patch, 0.7 * k), 0.7) if kind in ("moss", "frost", "salt", "glass") else 0.0
                c = lay(kind, t.mul(t.math("MAXIMUM", top, extra), 0.9 if kind != "dust" else 0.75), c)
            elif kind == "mud":
                z = t.xyz(where if space == "rest" else t.node("NewGeometry", 0), 2)
                c = lay("mud", t.mul(t.ramp(t.math("ADD", z, t.mul(t.math("SUBTRACT", mid, 0.5), 0.5)), 0.15 + 0.5 * k, 0.0), 0.9), c)
            elif kind == "blood": c = lay("blood", spots(mid, 0.55 * k, 0.05), c)
            elif kind == "wet": c = t.mix(t.mul(t.ramp(big, 0.75 - 0.6 * k, 0.9 - 0.4 * k), 0.6), c, t.node("Gamma", Color=c, Gamma=1.5))
        t.put(p.inputs["Base Color"], c)


def rest(obj):
    """Stores the undeformed positions and normals so that dirt sticks to a body that bends."""
    for o in family(obj):
        if o.type != "MESH": continue
        a = o.data.attributes.get("rest") or o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT")
        co = np.empty(len(o.data.vertices) * 3, "f"); o.data.vertices.foreach_get("co", co); a.data.foreach_set("vector", co)
        a = o.data.attributes.get("rest_normal") or o.data.attributes.new("rest_normal", "FLOAT_VECTOR", "POINT"); o.data.vertex_normals.foreach_get("vector", co); a.data.foreach_set("vector", co)


def _gbuffer(m):
    """Rewires a Principled material to unlit colour, normal, height and glow. The Principled node stays as the source."""
    if m.get("gb"): return
    if not m.node_tree: m.use_nodes = True
    nodes = m.node_tree.nodes
    for n in [n for n in nodes if n.name.startswith("GB_")]: nodes.remove(n)
    t = Tree(m, "GB_"); p = principled(m)
    if p:
        color, alpha, normal = t.source(p.inputs["Base Color"]), t.source(p.inputs["Alpha"]), t.source(p.inputs["Normal"]) if p.inputs["Normal"].is_linked else None
        shine, power = t.source(p.inputs["Emission Color"]), t.source(p.inputs["Emission Strength"])
        if not p.inputs["Emission Color"].is_linked and not any(shine[:3]): power = 0.0
    else: color, alpha, normal, shine, power = (0.3, 0.3, 0.3, 1), 1.0, None, None, 0.0
    normal = normal or t.node("NewGeometry", 1)
    k1, k2, sky = _ao; own = m.get("ao", 1.0)
    tight, broad = t.ao(0.10), t.ao(0.9)
    shade = t.mul(t.math("SUBTRACT", 1.0, t.mul(t.math("SUBTRACT", 1.0, tight), k1 * own)), t.math("SUBTRACT", 1.0, t.mul(t.math("SUBTRACT", 1.0, broad), k2 * own)))
    shade = t.mul(shade, t.math("ADD", 1.0 - sky * own, t.mul(t.math("ADD", t.mul(t.xyz(normal, 2), 0.5), 0.5), sky * own)))
    lit = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=color); t.put(lit.node.inputs[3], shade)
    if isinstance(power, float) and power == 0.0: glow = 0.0
    else:
        top = t.math("MAXIMUM", t.math("MAXIMUM", t.node("SeparateColor", 0, _0=shine), t.node("SeparateColor", 1, _0=shine)), t.node("SeparateColor", 2, _0=shine))
        glow = t.math("MULTIPLY", t.ramp(top, 0.0, 0.12), power, True); lit = t.mix(glow, lit, shine)
    out = next((n for n in nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or nodes.new("ShaderNodeOutputMaterial")
    shader = t.node("Emission", Color=lit)
    if isinstance(alpha, bpy.types.NodeSocket) or alpha < 1: shader = t.node("MixShader", _0=alpha, _1=t.node("BsdfTransparent"), _2=shader)
    t.t.links.new(shader, out.inputs[0])
    for s in out.inputs[1:]:
        for l in list(s.links): t.t.links.remove(l)
    scaled = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=normal); t.put(scaled.node.inputs[3], alpha)
    z = t.xyz(t.node("NewGeometry", 0), 2)
    packed = t.node("CombineXYZ", _0=t.mul(z, alpha), _1=t.mul(glow, alpha), _2=alpha)
    for name, v in (("gb_n", scaled), ("gb_h", packed)):
        n = nodes.new("ShaderNodeOutputAOV"); n.name = "GB_" + name; n.aov_name = name; t.t.links.new(v, n.inputs[0])
    m["gb"] = 1


# ---------------------------------------------------------------- sources

def fetch(url, path):
    """Downloads once into the cache."""
    path = Path(path)
    if path.exists() and path.stat().st_size: return path
    path.parent.mkdir(parents=True, exist_ok=True); tmp = f"{path}.{os.getpid()}"
    subprocess.run(["curl", "-sSfL", "--retry", "3", "-A", AGENT, "-o", tmp, url], check=True); os.replace(tmp, path)
    return path


def objaverse(id, path):
    """A model of the Objaverse set, kept at `path`. `id` carries its folder: `000-032/4949ac25...`."""
    return fetch(f"https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/{id}.glb", path)


def font(name="BarlowCondensed-SemiBold", family="barlowcondensed"):
    """A typeface under the Open Font License for `curve.font`. Blender's own has no terms to show."""
    return bpy.data.fonts.load(str(fetch(f"https://raw.githubusercontent.com/google/fonts/main/ofl/{family}/{name}.ttf", SOURCES / "fonts" / f"{name}.ttf")), check_existing=True)


def _ph_files(id): return json.loads(fetch(f"https://api.polyhaven.com/files/{id}", SOURCES / "polyhaven" / id / "files.json").read_text())


def ph_texture(id, res="1k"):
    """Poly Haven texture maps as paths: Diffuse, nor_gl, Rough, AO, Displacement."""
    files, out = _ph_files(id), {}
    for kind in ("Diffuse", "nor_gl", "Rough", "AO", "Displacement"):
        if kind in files:
            url = files[kind][res]["jpg"]["url"]; out[kind] = fetch(url, SOURCES / "polyhaven" / id / Path(url).name)
    return out


def ph_model(id, res="1k", join=True):
    """A Poly Haven model. Joined into one object, or a list of its parts with join=False."""
    entry = _ph_files(id)["gltf"][res]["gltf"]; base = SOURCES / "polyhaven" / id / res
    main = fetch(entry["url"], base / Path(entry["url"]).name)
    for name, f in entry["include"].items(): fetch(f["url"], base / name)
    return load(main, join)


def load(path, join=True):
    """Imports .glb .gltf .fbx .obj. Meshes come out parentless with transforms applied, unless there is a rig."""
    path = Path(path); before = set(bpy.data.objects); kind = path.suffix.lower()
    with _quiet():
        if kind in (".glb", ".gltf"): bpy.ops.import_scene.gltf(filepath=str(path))
        elif kind == ".fbx": bpy.ops.import_scene.fbx(filepath=str(path)) if hasattr(bpy.types, "IMPORT_SCENE_OT_fbx") else bpy.ops.wm.fbx_import(filepath=str(path))
        elif kind == ".obj": bpy.ops.wm.obj_import(filepath=str(path))
        else: raise ValueError(kind)
    new = [o for o in bpy.data.objects if o not in before]
    if any(o.type == "ARMATURE" for o in new): return new
    bpy.context.view_layer.update(); meshes = [o for o in new if o.type == "MESH"]
    worlds = {o: o.matrix_world.copy() for o in meshes}
    for o in meshes:
        o.parent = None
        if o.data.users > 1: o.data = o.data.copy()
        o.data.transform(worlds[o]); o.matrix_world = Matrix()
        if worlds[o].determinant() < 0: o.data.flip_normals()
    for o in new:
        if o.type != "MESH": bpy.data.objects.remove(o)
    return globals()["join"](meshes) if join else meshes


# ---------------------------------------------------------------- modelling

def _mesh(name, verts, faces, mat=None, smooth=None, link=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces]); me.validate(); me.update()
    o = bpy.data.objects.new(name, me)
    if link: bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    if smooth is not None: _smooth(me, smooth)
    return o


def _smooth(me, angle=35):
    me.shade_smooth()
    if angle < 180: me.set_sharp_from_angle(angle=math.radians(angle))


def _done(o, at=(0, 0, 0), rot=(0, 0, 0), mat=None, angle=35):
    if mat and not o.data.materials: o.data.materials.append(mat)
    if angle: _smooth(o.data, angle)
    o.data.transform(Matrix.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()); return o


def _bm(name, build, link=True):
    bm = bmesh.new(); build(bm); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def box(size, at=(0, 0, 0), rot=(0, 0, 0), bevel=0.01, mat=None, name="box"):
    """A box with rounded edges. `at` is the centre of its bottom, `rot` is in degrees."""
    def build(bm):
        bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts); bmesh.ops.translate(bm, vec=(0, 0, size[2] / 2), verts=bm.verts)
        b = min(bevel, min(size) * 0.45)
        if b > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=2, affect="EDGES", profile=0.7)
    return _done(_bm(name, build), at, rot, mat)


def cyl(r, h, at=(0, 0, 0), rot=(0, 0, 0), r2=None, bevel=0.006, seg=28, mat=None, name="cyl"):
    """A cylinder or cone standing on `at`."""
    def build(bm):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h); bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
        b = min(bevel, h * 0.4, r * 0.4)
        if b > 0: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len({round(v.co.z, 5) for v in e.verts}) == 1], offset=b, segments=2, affect="EDGES")
    return _done(_bm(name, build), at, rot, mat)


def ball(r, at=(0, 0, 0), squash=(1, 1, 1), mat=None, name="ball"):
    return _done(_bm(name, lambda bm: (bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=r), bmesh.ops.scale(bm, vec=squash, verts=bm.verts))), at, mat=mat, angle=180)


def lathe(profile, at=(0, 0, 0), rot=(0, 0, 0), seg=32, mat=None, name="lathe"):
    """Spins [(radius, z), ...] around z."""
    v = [(r * math.cos(a), r * math.sin(a), z) for r, z in profile for a in [2 * math.pi * i / seg for i in range(seg)]]
    f = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(len(profile) - 1) for i in range(seg)]
    return _done(_mesh(name, v, f), at, rot, mat)


def prism(points, h, at=(0, 0, 0), rot=(0, 0, 0), bevel=0.004, mat=None, name="prism"):
    """Extrudes a flat outline [(x, y), ...] upwards by h."""
    def build(bm):
        face = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in points]); up = bmesh.ops.extrude_face_region(bm, geom=[face])
        bmesh.ops.translate(bm, vec=(0, 0, h), verts=[g for g in up["geom"] if isinstance(g, bmesh.types.BMVert)])
        if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, h * 0.45), segments=1, affect="EDGES")
    return _done(_bm(name, build), at, rot, mat)


def pipe(points, r=0.02, mat=None, smooth=True, name="pipe", seg=6):
    """A round pipe or cable through points."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = max(1, seg // 2); cu.use_fill_caps = True; cu.resolution_u = 8
    if smooth and len(points) > 2:
        s = cu.splines.new("BEZIER"); s.bezier_points.add(len(points) - 1)
        for b, p in zip(s.bezier_points, points): b.co = p; b.handle_left_type = b.handle_right_type = "AUTO"
    else:
        s = cu.splines.new("POLY"); s.points.add(len(points) - 1)
        for b, p in zip(s.points, points): b.co = (*p, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    if mat: cu.materials.append(mat)
    return o


def cable(a, b, sag=0.3, r=0.012, mat=None, name="cable"):
    """A hanging cable between two points."""
    a, b = Vector(a), Vector(b)
    return pipe([a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))) for t in [i / 8 for i in range(9)]], r, mat, name=name)


def grid(fn, nu, nv, thick=0.0, mat=None, angle=180, name="grid"):
    """A surface from fn(u, v) -> (x, y, z) with u, v in 0..1. `thick` gives it body."""
    v = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    f = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    o = _done(_mesh(name, v, f), mat=mat, angle=angle)
    if thick: s = o.modifiers.new("t", "SOLIDIFY"); s.thickness = thick; s.offset = 0
    return o


def noise3(x, y, z=0.0):
    from mathutils import noise
    return noise.noise(Vector((x, y, z)))


def corrugated(w, h, at=(0, 0, 0), rot=(0, 0, 0), pitch=0.076, depth=0.018, dents=0.02, seed=0, mat=None, name="corrugated"):
    """A standing corrugated sheet in the xz plane, w wide and h high, with dents."""
    fn = lambda u, v: (u * w - w / 2, depth / 2 * math.sin(2 * math.pi * u * w / pitch) + dents * 2 * noise3(u * w * 1.7 + seed, v * h * 1.7, seed), v * h)
    o = grid(fn, max(8, int(w / pitch * 6)), max(4, int(h / 0.12)), 0.003, name=name); return _done(o, at, rot, mat, None)


def tarp(corners, sag=0.15, wrinkle=0.03, n=36, seed=0, mat=None, name="tarp"):
    """Cloth hung from four corners (a, b, c, d in order around it)."""
    a, b, c, d = (Vector(p) for p in corners)
    size = max((a - b).length, (b - c).length)
    def fn(u, v):
        p = a.lerp(b, u).lerp(d.lerp(c, u), v); s = 16 * u * (1 - u) * v * (1 - v)
        fold = noise3(u * size * 2.2 + seed, v * size * 2.2, seed) + 0.5 * noise3(u * size * 6, v * size * 6 + seed, seed)
        edge = min(u, v, 1 - u, 1 - v); p.z += -sag * math.sqrt(max(s, 0)) + wrinkle * fold * (0.4 + min(1, edge * 8)); return p
    return grid(fn, n, n, 0.004, mat, name=name)


def drape(obj, size, at, drop=0.4, n=60, wrinkle=0.02, seed=0, mat=None, name="drape"):
    """Lays a cloth of size (x, y) centred at `at` over an object. `drop` 0..1 makes the sides hang from steep to loose."""
    dg = bpy.context.evaluated_depsgraph_get(); objs = [o for o in family(obj) if o.type == "MESH"]
    def height(x, y):
        z = 0.0
        for o in objs:
            inv = o.matrix_world.inverted(); hit, p, _, _ = o.evaluated_get(dg).ray_cast(inv @ Vector((x, y, 50)), inv.to_3x3() @ Vector((0, 0, -1)))
            if hit: z = max(z, (o.matrix_world @ p).z)
        return z
    bpy.context.view_layer.update()
    xs = np.linspace(-size[0] / 2, size[0] / 2, n + 1) + at[0]; ys = np.linspace(-size[1] / 2, size[1] / 2, n + 1) + at[1]
    z = np.array([[height(x, y) for x in xs] for y in ys]); top = z.max(); z = np.maximum(z, 0.01); step = max(size) / n
    for _ in range(n):
        q = np.pad(z, 1, "edge"); z = np.maximum(z, np.maximum.reduce([q[:-2, 1:-1], q[2:, 1:-1], q[1:-1, :-2], q[1:-1, 2:]]) - step * (1 + (1 - drop) * 7))
    for _ in range(2): z = np.maximum(_blur(z), z - 0.03)
    gy, gx = np.gradient(z, step)
    def fn(u, v):
        i, j = round(u * n), round(v * n); x, y, h = xs[i], ys[j], z[j, i]; a = math.atan2(y - at[1], x - at[0]); low = top - h
        fold = wrinkle * low * 2.2 * (noise3(a * 5 + seed, h * 0.8) + 0.5 * math.sin(a * 17 + 3 * noise3(x * 2, y * 2, seed))); hang = min(1, math.hypot(gx[j, i], gy[j, i]) / 2)
        return (x + math.cos(a) * fold * hang, y + math.sin(a) * fold * hang, h + 0.012 + wrinkle * 0.7 * (noise3(x * 6 + seed, y * 6) + 1))
    return grid(fn, n, n, 0.004, mat, name=name)


def debris(n, radius, mats, size=(0.02, 0.12), flat=0.5, seed=0, at=(0, 0, 0), name="debris"):
    """Scattered chips and lumps, denser in the middle."""
    rnd = random.Random(seed); made = []
    for i in range(n):
        s = rnd.uniform(*size); a, d = rnd.uniform(0, 6.283), radius * rnd.random() ** 0.8
        def build(bm):
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=s)
            for v in bm.verts: v.co *= rnd.uniform(0.6, 1.25)
            bmesh.ops.scale(bm, vec=(rnd.uniform(0.6, 1.5), 1, rnd.uniform(0.15, 1) * flat), verts=bm.verts)
        made.append(_done(_bm(name, build), (at[0] + d * math.cos(a), at[1] + d * math.sin(a), at[2] + s * 0.2), (rnd.uniform(-20, 20), rnd.uniform(-20, 20), rnd.uniform(0, 360)), rnd.choice(mats), 25))
    return join(made, name)


def dent(obj, amount=0.02, scale=2.0, seed=0, cuts=0):
    """Pushes the surface about with noise. `cuts` subdivides first."""
    for o in family(obj):
        if o.type != "MESH": continue
        if cuts:
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True); bm.to_mesh(o.data); bm.free()
        for v in o.data.vertices:
            p = v.co * scale; v.co += Vector((noise3(p.x + seed, p.y, p.z), noise3(p.y, p.z + seed, p.x), noise3(p.z, p.x, p.y + seed))) * amount
        o.data.update()
    return obj


def join(objs, name=None):
    """Merges objects (curves too) into one mesh object with its origin at the world origin."""
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); bm = bmesh.new(); mats, layers = [], None
    out = bpy.data.meshes.new(name or objs[0].name)
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0: me.flip_normals()
        for i, l in enumerate(me.uv_layers): l.name = f"uv{i}"
        remap = []
        for m in list(me.materials) or [None]:
            if m not in mats: mats.append(m)
            remap.append(mats.index(m))
        idx = np.zeros(len(me.polygons), "i"); me.polygons.foreach_get("material_index", idx); table = np.array(remap, "i")
        me.polygons.foreach_set("material_index", table[np.minimum(idx, len(table) - 1)]); bm.from_mesh(me); bpy.data.meshes.remove(me)
    bm.to_mesh(out); bm.free()
    for m in mats: out.materials.append(m)
    for o in objs: bpy.data.objects.remove(o)
    new = bpy.data.objects.new(out.name, out); bpy.context.scene.collection.objects.link(new); return new


def place(obj, at=None, rot=(0, 0, 0), scale=1.0, height=None):
    """Moves a mesh object by its data: centred, standing on the ground, then scaled (or to a height), turned and moved."""
    me = obj.data; co = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    lo, hi = co.min(0), co.max(0); k = height / float(hi[2] - lo[2]) if height else scale
    k = Vector((k,) * 3) if isinstance(k, (int, float)) else Vector(k)
    me.transform(Matrix.Translation(at or (0, 0, 0)) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*k, 1))
                 @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))); me.update(); return obj


def copy(obj):
    new = obj.copy(); new.data = obj.data.copy(); bpy.context.scene.collection.objects.link(new); return new


def drop(*objs):
    """Deletes objects that are already in the sheet, to keep memory low."""
    for o in family(list(objs)):
        data = o.data; bpy.data.objects.remove(o)
        if data and not data.users and isinstance(data, bpy.types.Mesh): bpy.data.meshes.remove(data)


def args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

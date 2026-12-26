"""Plants, stones and bones of every outdoor map. `python3 forge/nature.py` writes content/props/nature.json; in Blender it draws art/props/nature*.

Draw all, or some: `tools/heavy blender -b --factory-startup -P forge/nature.py -- trees thickets small`."""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parent.parent

# Height in metres, half of the foot that stops people.
DEAD = [(8.6, 0.5), (7.2, 0.25), (9.4, 0.25), (6.2, 0.5), (4.0, 0.5), (10.2, 0.25), (4.2, 0.25), (7.6, 0.5), (5.8, 0.5), (8.4, 0.25), (3.9, 0.5), (5.2, 0.5), (3.0, 0.5)]
DRY = [(6.8, 0.25), (5.4, 0.25), (8.0, 0.5), (3.6, 0.25), (4.6, 0.25), (7.4, 0.25)]
BUSH = [0.7, 0.9, 1.1, 1.3, 1.6, 0.5, 0.8, 1.2, 2.0]
GRASS = [0.45, 0.55, 0.7, 0.8, 0.95, 0.35, 0.6, 1.1]
ROCK = [(0.22, 0), (0.3, 0), (0.38, 0), (0.45, 0.25), (0.55, 0.5), (0.65, 0.5), (0.8, 0.5), (0.7, 0.75)]
BOULDER = [(1.3, 1.0), (1.7, 1.0), (2.1, 1.5), (2.7, 1.5)]


def square(h): return [(-h, -h, h, h)] if h else []


def registry():
    out = []
    def add(sheet, id, blocks=(), tall=0, **more): out.append({"id": id, "sheet": f"props/{sheet}", "frame": id, "blocks": [list(b) for b in blocks], "tall": tall, **more})
    for i, (h, b) in enumerate(DEAD, 1): add("nature_trees", f"tree_dead_{i}", square(b), 3.0, high=h, sway=0.06 if b > 0.3 else 0.12)
    for i, (h, b) in enumerate(DRY, 1): add("nature_trees", f"tree_dry_{i}", square(b), 3.0, high=h, sway=0.2)
    add("nature_trees", "tree_fallen_1", [(-2, -0.5, 2.5, 0.5)], 0.7); add("nature_trees", "tree_fallen_2", [(-0.5, -2, 0.5, 2.5)], 0.7)
    for i in range(1, 5): add("nature_thickets", f"thicket_{i}", [(-3, -1, 3, 1)] if i % 2 else [(-1, -3, 1, 3)], 2.2, high=3.0, sway=0.12)
    for i, h in enumerate(BUSH, 1): add("nature", f"bush_dry_{i}", square(0.5 if h > 1.2 else 0), 0, sway=0.3)
    for i in range(1, 9): add("nature", f"grass_tuft_{i}", sway=0.7)
    for i in range(1, 7): add("nature", f"grass_patch_{i}", sway=0.6 if i < 5 else 0.3)
    for i in range(1, 5): add("nature", f"reeds_{i}", sway=0.6)
    for i in range(1, 10): add("nature", f"weeds_{i}", sway=0.5)
    for i, (h, b) in enumerate(ROCK, 1): add("nature", f"rock_{i}", square(b), h if b else 0)
    for i, (h, b) in enumerate(BOULDER, 1): add("nature", f"boulder_{i}", square(b), h)
    add("nature", "log_1", [(-1.5, -0.25, 1.5, 0.25)], 0.4); add("nature", "log_2", [(-0.25, -1.5, 0.25, 1.5)], 0.4)
    add("nature", "log_3", [(-2, -0.5, 2, 0.5)], 0.6); add("nature", "log_4", [(-0.75, -0.75, 0.75, 0.75)], 0.6)
    add("nature", "stump_1", square(0.5), 0.5); add("nature", "stump_2", square(0.5), 0.8)
    add("nature", "roots_1", square(0.75), 1.2); add("nature", "roots_2", square(1.0), 1.8)
    for i in range(1, 3): add("nature", f"mushrooms_{i}")
    for i in range(1, 4): add("nature", f"bones_{i}")
    for i in range(1, 4): add("nature", f"sticks_{i}")
    for i in range(1, 4): add("nature", f"pebbles_{i}")
    return out


if __name__ == "__main__" and "bpy" not in sys.modules:
    rows = [json.dumps({k: v for k, v in p.items() if v not in ([], 0)}) for p in registry()]
    (ROOT / "content/props/nature.json").write_text('{\n  "props": [\n    ' + ",\n    ".join(rows) + "\n  ]\n}\n"); print(len(rows)); sys.exit()


import math, random
import bmesh, bpy
import numpy as np
import kit
from mathutils import Matrix, Vector, noise

rgb = kit.rgb


# ---------------------------------------------------------------- plant kit, also used by verge.py

def mesh(name, verts, faces, colors, mat, normals=None):
    """A mesh from arrays with a colour for each corner point."""
    me = bpy.data.meshes.new(name); verts = np.asarray(verts, "f"); faces = np.asarray(faces, "i"); k = faces.shape[1]
    me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.ravel()); me.loops.add(faces.size); me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(len(faces)); me.polygons.foreach_set("loop_start", np.arange(0, faces.size, k)); me.update(calc_edges=True); me.shade_smooth()
    a = me.attributes.new("tone", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.c_[np.asarray(colors, "f"), np.ones(len(verts))].astype("f").ravel())
    if normals is not None: me.normals_split_custom_set_from_vertices(np.asarray(normals, "f"))
    me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def toned(name="toned", ao=0.6, base=None):
    """A material that takes its colour from the points, times that of `base` when given."""
    m = base or kit.paint(name, vary=0); t = kit.Tree(m); p = kit.principled(m); c = t.node("Attribute", 0, {"attribute_name": "tone"})
    t.put(p.inputs["Base Color"], t.mix(1.0, t.source(p.inputs["Base Color"]), c, "MULTIPLY") if base else c); m["ao"] = ao; return m


def pick(r, palette, n): return np.array([rgb(c) for c in palette])[r.integers(0, len(palette), n)]


STRAW = ["#a3a394", "#8d9080", "#7b8071", "#b3b3a6", "#6e7365", "#a0957a", "#646a5c"]
HUSK = ["#8b7350", "#74603f", "#9a845c", "#5f5038"]


def blades(n, at, spread, h, w=(0.006, 0.011), bend=(0.2, 1.6), lean=0.35, palette=STRAW, seed=0, seg=7, kink=0.15, root=0.45, mat=None, dark="#474638", heads=0.0, wind=0.0):
    """A tuft: thin strips that rise from a small patch and bow outwards. `heads` is the share that carries seeds."""
    r = np.random.default_rng(abs(int(seed))); az = r.uniform(0, 2 * math.pi, n); d = spread * np.sqrt(r.random(n)); off = np.c_[d * np.cos(az), d * np.sin(az)]
    az = az + r.normal(0, 0.7, n) if spread > 0 else az; hh = r.uniform(*h, n) * (1 - 0.35 * (d / max(spread, 1e-3)) ** 2); th = np.abs(r.normal(0, lean, n)) + 0.25 * d / max(spread, 1e-3)
    bd = r.uniform(*bend, n); t = np.linspace(0, 1, seg + 1); ang = th[:, None] + bd[:, None] * t[None] ** 1.6
    k = r.random(n) < kink; kt = r.uniform(0.35, 0.8, n); ang += (k[:, None] & (t[None] > kt[:, None])) * r.uniform(0.7, 1.7, n)[:, None]
    step = hh[:, None] / seg; x = np.cumsum(np.sin(ang) * step, 1) - np.sin(ang[:, :1]) * step; z = np.cumsum(np.cos(ang) * step, 1) - np.cos(ang[:, :1]) * step; z = np.maximum(z, 0.004)
    dx, dy = np.cos(az), np.sin(az); P = np.stack([at[0] + off[:, :1] + x * dx[:, None], at[1] + off[:, 1:] + x * dy[:, None], z], -1)
    tw = r.normal(0, 0.5, n); side = np.stack([-dy * np.cos(tw), dx * np.cos(tw), np.sin(tw)], -1)
    ww = r.uniform(*w, n)[:, None] * np.minimum(1, (1 - t[None]) * 1.9 + 0.12) * (0.65 + 0.35 * np.minimum(1, t[None] * 5)); S = side[:, None] * ww[..., None] / 2
    V = np.stack([P - S, P + S], 2).reshape(-1, 3)
    idx = np.arange(n * (seg + 1) * 2).reshape(n, seg + 1, 2); F = np.stack([idx[:, :-1, 0], idx[:, :-1, 1], idx[:, 1:, 1], idx[:, 1:, 0]], -1).reshape(-1, 4)
    c = pick(r, palette, n) * r.uniform(0.75, 1.15, (n, 1)); f = np.clip(t / root, 0, 1)[None, :, None]; C = np.array(rgb(dark)) * (1 - f) + c[:, None] * f
    C = np.repeat(C[:, :, None], 2, 2).reshape(-1, 3); out = np.stack([dx, dy, np.zeros(n)], -1); N = out[:, None] * 0.5 + np.array([0, 0, 0.8]) + r.normal(0, 0.22, (n, 1, 3)); N = np.broadcast_to(N, (n, seg + 1, 3))
    N = np.repeat(N[:, :, None], 2, 2).reshape(-1, 3); N /= np.linalg.norm(N, axis=1, keepdims=True); made = [(V, F, C, N)]
    if heads:
        for i in np.where(r.random(n) < heads)[0]:
            tip, dirn = P[i, -1], P[i, -1] - P[i, -2]; dirn = dirn / max(np.linalg.norm(dirn), 1e-6); m = r.integers(14, 24); u = np.sort(r.uniform(-0.24, 0.02, m)) * hh[i] * 0.8
            b = tip + dirn * u[:, None]; q = r.normal(0, 1, (m, 3)); q -= (q @ dirn)[:, None] * dirn; q /= np.linalg.norm(q, axis=1, keepdims=True); a = dirn * 0.8 + q * 0.6; L = r.uniform(0.018, 0.034, (m, 1)); s = np.cross(a, [0.7, -0.7, 0.4]); s /= np.linalg.norm(s, axis=1, keepdims=True)
            v = np.stack([b, b + a * L * 0.5 + s * 0.0035, b + a * L, b + a * L * 0.5 - s * 0.0035], 1).reshape(-1, 3); made.append((v, np.arange(4 * m).reshape(-1, 4), np.repeat(c[i:i + 1] * r.uniform(0.5, 0.85, (m, 1)), 4, 0), np.repeat([[0.45, -0.45, 0.77]], 4 * m, 0)))
    return merge(made, mat or toned(ao=0.45), "blades")


def merge(parts, mat, name="plant"):
    base, out = 0, [[], [], [], []]
    for V, F, C, N in parts: out[0].append(V); out[1].append(F + base); out[2].append(C); out[3].append(N); base += len(V)
    return mesh(name, np.concatenate(out[0]), np.concatenate(out[1]), np.concatenate(out[2]), mat, np.concatenate(out[3]))


def leaves(points, dirs, size, palette, seed=0, mat=None, curl=0.5, slim=0.42, name="leaves"):
    """Folded leaves, six corners each, hanging from the points."""
    r = np.random.default_rng(seed); n = len(points); P = np.asarray(points); d = np.asarray(dirs) + r.normal(0, 0.6, (n, 3)) + np.array([0, 0, -0.35]); d /= np.linalg.norm(d, axis=1, keepdims=True)
    s = np.cross(d, r.normal(0, 1, (n, 3))); s /= np.linalg.norm(s, axis=1, keepdims=True); up = np.cross(s, d); L = r.uniform(*size, (n, 1)); W = L * slim * r.uniform(0.7, 1.2, (n, 1)); c = curl * r.uniform(0.2, 1.4, (n, 1))
    m1, m2 = P + d * L * 0.35 - up * L * 0.06, P + d * L * 0.7 - up * L * 0.12 * (1 + c); tip = P + d * L - up * L * 0.4 * c; fold = up * W * 0.5 * c
    V = np.stack([P, m1 + s * W / 2 + fold, m2 + s * W * 0.4 + fold, tip, m2 - s * W * 0.4 + fold, m1 - s * W / 2 + fold], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 6
    F = np.concatenate([i + [0, 1, 2, 3], i + [0, 3, 4, 5]]); C = np.repeat(pick(r, palette, n) * r.uniform(0.7, 1.2, (n, 1)), 6, 0); N = up + np.array([0, 0, 0.8]); N = np.repeat(N / np.linalg.norm(N, axis=1, keepdims=True), 6, 0)
    return mesh(name, V, F, C, mat or toned(ao=0.45), N)


def tubes(lines, mat, thin="#7d7468", thick="#ffffff", name="tubes"):
    """Round branches: [(points, radii), ...]. Thin ones turn to the colour `thin`, thick ones to `thick`."""
    Vs, Fs, Cs, base = [], [], [], 0; ca, cb = np.array(rgb(thin)), np.array(rgb(thick))
    for pts, rad in lines:
        P, R = np.asarray(pts, "f"), np.asarray(rad, "f"); k = 14 if R[0] > 0.08 else 9 if R[0] > 0.03 else 6 if R[0] > 0.01 else 4 if R[0] > 0.005 else 3
        T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); a = np.cross(T[0], [0.31, 0.72, 0.62]); a /= np.linalg.norm(a); A = np.empty_like(P)
        for i in range(len(P)): a = a - T[i] * (a @ T[i]); a = a / max(np.linalg.norm(a), 1e-6); A[i] = a
        B = np.cross(T, A); q = np.arange(k) * 2 * math.pi / k; ring = A[:, None] * np.cos(q)[None, :, None] + B[:, None] * np.sin(q)[None, :, None]
        V = P[:, None] + ring * R[:, None, None]
        if R[0] > 0.06: V += ring * (R[:, None, None] * 0.16 * np.sin(3 * q + pts[0][0] * 7)[None, :, None] + (R[:, None, None] * 0.1 * np.sin(5 * q + P[:, 2:3] * 2.1)[..., None]))
        i = base + np.arange((len(P) - 1) * k).reshape(-1, k); j = np.roll(i, -1, 1); Fs.append(np.stack([i, j, j + k, i + k], -1).reshape(-1, 4)); Vs.append(V.reshape(-1, 3))
        f = np.clip((R - 0.006) / 0.05, 0, 1)[:, None]; Cs.append(np.repeat(ca * (1 - f) + cb * f, k, 0)); base += len(P) * k
    return mesh(name, np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Cs), mat)


def unit(v): return v / max(np.linalg.norm(v), 1e-9)


def swing(r, d, angle, az):
    a = unit(np.cross(d, [0.36, 0.48, 0.8])); b = np.cross(d, a); return unit(d * math.cos(angle) + (a * math.cos(az) + b * math.sin(az)) * math.sin(angle))


def branches(seed, height, girth, bole=0.3, leaders=3, fork=(0.3, 0.7), levels=4, dens=(2.2, 3.4, 6.0, 9.0), ratio=(0.62, 0.5, 0.42, 0.4), angle=(0.95, 0.85, 0.8, 0.75), rise=(0.10, 0.16, 0.04, -0.05),
             gnarl=(0.05, 0.13, 0.17, 0.2), snap=0.12, lean=(0, 0), tip=0.0035, straight=False, flare=1.6):
    """Grows a bare tree and returns its lines, scaled to `height`, and the points where leaves could sit."""
    r = np.random.default_rng(seed); lines, buds = [], []; Z = np.array([0, 0, 1.0])
    def limb(p, d, rad, L, lev, whole=False):
        n = max(4, int(L / (0.22, 0.14, 0.09, 0.05, 0.04)[lev])); broken = not whole and lev < 3 and r.random() < snap * (1.6 if lev == 1 else 1); stop = r.uniform(0.3, 0.75) if broken else 1.0
        pts, rr = [p], [rad]; g, up = gnarl[min(lev, 3)], rise[min(lev, 3)]; drift = r.normal(0, 1, 3)
        for i in range(1, n + 1):
            t = i / n
            if t > stop: break
            drift = drift * 0.7 + r.normal(0, 1, 3) * 0.7; d = unit(d + drift * g + Z * up * (1 if lev else 0.5)); p = p + d * L / n; pts.append(p); rr.append(max(tip, rad * ((1 - t) ** 0.85 * 0.88 + 0.12) if lev else rad * (1 - 0.45 * t if not straight else 1 - 0.93 * t)))
        lines.append((pts, rr)); P = np.array(pts); m = len(pts) - 1
        if lev >= levels - 1: buds.extend((P[j], unit(P[j] - P[j - 1])) for j in range(1, len(pts), 2))
        if lev == 0 and not straight:
            az = r.uniform(0, 6.28)
            for q in range(leaders): limb(P[-1] - d * rr[-1] * 0.5, swing(r, d, r.uniform(*fork), az + q * 6.283 / leaders + r.normal(0, 0.3)), rr[-1] * r.uniform(0.62, 0.85), (1 - bole) / bole * L * r.uniform(0.6, 1.0), 1)
        if lev >= levels: return
        start = (bole if straight else 0.55, 0.2, 0.15, 0.1, 0.1)[lev]; count = int(dens[min(lev, 3)] * L * stop * (1 - start) + r.random()); az = r.uniform(0, 6.28)
        for q in range(count):
            t = start + (1 - start) * (q + r.random() * 0.8) / max(count, 1); j = min(m, int(t * m)); az += 2.4 + r.normal(0, 0.4)
            if t > stop: break
            shape = (1 - 0.75 * t) if straight else (1 - 0.55 * t); limb(P[j], swing(r, unit(P[min(j + 1, m)] - P[max(j - 1, 0)]), angle[min(lev, 3)] * r.uniform(0.7, 1.25), az), max(tip, rr[j] * r.uniform(0.3, 0.62)), L * ratio[min(lev, 3)] * shape * r.uniform(0.5, 1.2), lev + 1)
    first = height * (bole if not straight else 1.0); limb(np.zeros(3), unit(np.array([lean[0], lean[1], 1.0])), girth, first, 0, True)
    top = max(max(p[2] for p in pts) for pts, _ in lines); k = height / top
    pts, rr = lines[0]; lines[0] = (pts, [q * (1 + (flare - 1) * math.exp(-p[2] / (girth * 2.2))) for p, q in zip(pts, rr)])
    lines = [([p * k for p in pts], [max(tip, q) for q in rr]) for pts, rr in lines]
    for q in range(8):
        a = q * 0.785 + r.normal(0, 0.28); L = girth * r.uniform(1.6, 4.2); w = r.normal(0, 0.5); t = np.linspace(0, 1, 9); f = lambda u: np.array([math.cos(a + w * u), math.sin(a + w * u), 0]) * girth * 0.55 + np.array([math.cos(a + w * u), math.sin(a + w * u), 0]) * L * u
        lines.append(([f(u) + Z * girth * (1.25 * (1 - u) ** 3.2 - 0.34 * u) + r.normal(0, girth * 0.05, 3) for u in t], [girth * (0.46 * (1 - u) ** 1.3 + 0.07) for u in t]))
    return lines, [(p * k, d) for p, d in buds]


def crust(m, top=0.75, color="#98a096", share=0.7):
    """What the ground gives back: a pale rim that climbs every stem from the wet earth."""
    p, t = kit.principled(m), kit.Tree(m); at = t.node("TexCoord", 3); big, fine = t.noise(at, 5.0, 6.0, 0.65), t.noise(at, 46.0, 3.0); c = t.source(p.inputs["Base Color"])
    z = t.math("ADD", t.xyz(t.node("NewGeometry", 0), 2), t.mul(t.math("SUBTRACT", big, 0.5), top * 1.5)); on = t.mul(t.ramp(z, top, top * 0.15), t.ramp(fine, 0.38, 0.56))
    t.put(p.inputs["Base Color"], t.mix(t.mul(on, share), c, (*rgb(color)[:3], 1))); return m


def bark(id="bark_brown_02", tint=(0.8, 0.8, 0.8), scale=1.6, light=1.38, rim=0.75, **dirt):
    m = toned(base=kit.texture(id, scale=scale, tint=tuple(c * light for c in tint), bump=1.4), ao=0.9); kit.weather(m, **{"grime": 0.2, "fade": 0.5, **dirt}); return crust(m, rim) if rim else m


def snags(lines, r, share=1.0):
    """Splintered ends for limbs that broke."""
    out = []
    for pts, rr in lines:
        if rr[-1] > 0.02 and r.random() < share:
            d = unit(pts[-1] - pts[-2])
            for _ in range(5): out.append(([pts[-1] - d * 0.03 + r.normal(0, rr[-1] * 0.5, 3), pts[-1] + d * r.uniform(0.05, 0.2) + r.normal(0, rr[-1] * 0.6, 3)], [rr[-1] * 0.4, 0.004]))
    return out


def tame(obj, sat=0.45, val=0.8, tint=(1, 1, 1)):
    """Draws scanned colours towards the dry middle that every map can use."""
    for m in {s.material for o in kit.family(obj) for s in o.material_slots if s.material}:
        if m.get("tamed"): continue
        p, t = kit.principled(m), kit.Tree(m); c = t.node("HueSaturation", Saturation=sat, Value=val, Color=t.source(p.inputs["Base Color"])); t.put(p.inputs["Base Color"], t.mix(1.0, c, (*tint, 1), "MULTIPLY")); m["tamed"] = 1
    return obj


def cut(obj, sink=0.0):
    """Lowers a model and takes away what is under the ground."""
    bm = bmesh.new(); bm.from_mesh(obj.data); bmesh.ops.translate(bm, vec=(0, 0, -sink), verts=bm.verts)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True); bm.to_mesh(obj.data); bm.free(); return obj


def part(id, name):
    """One object of a Poly Haven set."""
    found = None
    for o in kit.ph_model(id, join=False):
        if o.name.split(".")[0] == name: found = o
        else: kit.drop(o)
    return found


# ---------------------------------------------------------------- the pack

TREES = [  # what `branches` gets, then bark, tint, thin colour, dirt
    (dict(seed=11, girth=0.21, dens=(2.2, 3.6, 7.5, 13.0), bole=0.24, leaders=4, fork=(0.45, 0.85), gnarl=(0.06, 0.15, 0.18, 0.2)), "bark_brown_02", (0.95, 0.92, 0.9), "#7f776a", {"moss": 0.12}),
    (dict(seed=23, girth=0.125, dens=(2.2, 3.6, 7.5, 13.0), bole=0.36, leaders=3, fork=(0.25, 0.5), lean=(0.16, -0.12), snap=0.2), "bark_willow", (1.7, 1.66, 1.6), "#958b7c", {}),
    (dict(seed=31, girth=0.175, bole=0.22, straight=True, levels=3, dens=(5.5, 5.0, 8.0, 0), ratio=(0.26, 0.5, 0.45, 0.4), angle=(1.35, 0.8, 0.8, 0.7), rise=(0.02, -0.06, -0.03, 0), snap=0.3, gnarl=(0.02, 0.09, 0.15, 0.2)), "pine_bark", (0.8, 0.78, 0.76), "#6c6459", {}),
    (dict(seed=44, girth=0.18, bole=0.16, leaders=3, dens=(2.2, 3.6, 7.5, 13.0), fork=(0.3, 0.5), gnarl=(0.05, 0.17, 0.22, 0.24), rise=(0.1, 0.14, 0.04, -0.12), snap=0.12), "bark_brown_01", (0.68, 0.65, 0.61), "#847a6c", {"moss": 0.18}),
    None,
    (dict(seed=62, girth=0.15, bole=0.12, straight=True, levels=3, dens=(6.0, 7.0, 9.0, 0), ratio=(0.36, 0.42, 0.4, 0.4), angle=(0.5, 0.45, 0.5, 0.5), rise=(0.02, 0.22, 0.2, 0.1), snap=0.08, gnarl=(0.02, 0.07, 0.12, 0.16)), "bark_platanus", (1.2, 1.17, 1.14), "#968e80", {}),
    (dict(seed=71, girth=0.06, bole=0.3, leaders=3, fork=(0.25, 0.6), levels=4, dens=(3, 5, 8.0, 14.0), snap=0.1), "bark_willow_02", (0.95, 0.93, 0.9), "#82786a", {}),
    (dict(seed=86, girth=0.19, bole=0.3, leaders=4, fork=(0.35, 0.8), levels=3, dens=(2.0, 3.2, 4.5, 0), snap=0.4, gnarl=(0.06, 0.17, 0.22, 0.24)), "bark_brown_02", (0.42, 0.4, 0.39), "#4a4541", {"soot": 0.42, "ash": 0.2, "light": 1.25}),
    (dict(seed=97, girth=0.3, bole=0.2, leaders=5, fork=(0.6, 1.05), dens=(2.4, 3.2, 6.5, 11.0), ratio=(0.62, 0.55, 0.42, 0.4), rise=(0.1, 0.06, -0.02, -0.12), snap=0.42, gnarl=(0.05, 0.19, 0.24, 0.24)), "bark_brown_01", (0.95, 0.92, 0.86), "#8a8071", {}),
    (dict(seed=108, girth=0.11, bole=0.1, leaders=2, fork=(0.1, 0.2), dens=(1.5, 3.4, 7.0, 12.0), ratio=(0.7, 0.34, 0.42, 0.4), rise=(0.1, 0.2, 0.06, 0.0), snap=0.16, gnarl=(0.03, 0.08, 0.17, 0.2)), "bark_platanus", (1.15, 1.13, 1.08), "#968e80", {}),
    None,
    (dict(seed=122, girth=0.17, bole=0.34, leaders=3, fork=(0.3, 0.6), dens=(2.0, 3.4, 7.0, 12.0), lean=(-0.62, -0.42), rise=(0.16, 0.12, 0.04, -0.1), snap=0.3, gnarl=(0.04, 0.16, 0.2, 0.22)), "bark_willow_02", (1.0, 0.97, 0.92), "#857b6c", {}),
]
DRYS = [(dict(seed=101, girth=0.12, bole=0.3, leaders=4, fork=(0.35, 0.7), dens=(2.2, 4.2, 8.5, 14.0)), 0.9, (0.03, 0.058), ["#7a6440", "#8a7348", "#6b5b3d", "#6b6044", "#978054"]),
        (dict(seed=117, dens=(2.2, 4.0, 8.0, 14.0), girth=0.1, bole=0.22, leaders=5, fork=(0.3, 0.75), rise=(0.1, 0.12, -0.05, -0.2)), 0.6, (0.03, 0.055), ["#74492c", "#80552f", "#63432b", "#8a6a3e"]),
        (dict(seed=125, dens=(2.2, 3.8, 8.0, 13.0), girth=0.17, bole=0.26, leaders=4, fork=(0.4, 0.8), snap=0.12), 0.8, (0.034, 0.062), ["#786c4a", "#857650", "#675d44", "#8f8059", "#7a6340"]),
        (dict(seed=139, girth=0.05, bole=0.3, leaders=4, fork=(0.3, 0.8), levels=4, dens=(3, 6, 10.0, 16.0)), 1.0, (0.028, 0.052), ["#8b7442", "#77663c", "#9c8450", "#6a5c38"]),
        (dict(seed=148, girth=0.09, bole=0.34, leaders=6, fork=(0.4, 0.9), rise=(0.1, 0.02, -0.22, -0.4), dens=(2.4, 4.4, 8.0, 13.0), gnarl=(0.05, 0.1, 0.12, 0.12)), 0.75, (0.04, 0.07), ["#8a8571", "#9a937c", "#77725f", "#a39a80"]),
        (dict(seed=163, girth=0.11, bole=0.2, leaders=3, fork=(0.12, 0.35), rise=(0.1, 0.2, 0.08, 0.0), dens=(2.0, 3.6, 7.5, 12.0), snap=0.25), 0.22, (0.03, 0.055), ["#7d6a45", "#6e5a3c", "#8d7a52"])]


def tree(i):
    h = DEAD[i - 1][0]; r = np.random.default_rng(i * 7)
    if i == 11: return sawn(h, r)
    if i in (5, 13): return snapped(i == 13, r)
    spec, id, tint, thin, dirt = TREES[i - 1]; lines, _ = branches(height=h, **spec); return [cut(tubes(lines + snags(lines, r), bark(id, tint, **dirt), thin))] + (skirt(i) if i != 8 else [])


def snapped(over, r):
    """A trunk that broke in a storm: torn wood at the top, bark hanging off. With `over` the upper half still hangs on it."""
    h, g = (1.75, 0.27) if over else (3.0, 0.3); ground, _ = branches(56, h, g, 0.8, straight=True, levels=1, dens=(0, 0, 0, 0)); T = np.linspace(0, 1, 18); bend = r.normal(0, 0.09, 2)
    axis = lambda t: np.array([bend[0] * t * t, bend[1] * t * t, h * t]); girth = lambda t: g * (1 - 0.2 * t) * (1 + 0.6 * math.exp(-h * t / (g * 2.2))); top, R, a0 = axis(1.0), girth(1.0), 2.5; hide = bark("bark_brown_01", (0.86, 0.84, 0.8)); lines = [([axis(t) for t in T], [girth(t) for t in T])] + ground[-8:]
    torn = []
    for q in range(84):
        a = r.uniform(0, 6.283); k = 1.1 * math.sqrt(r.uniform(0.02, 1.0)); up = (0.1 + 0.72 * max(0, math.cos(a - a0)) ** 1.3 + 0.34 * max(0, math.cos(a - a0 - 2.7)) ** 3) * r.uniform(0.4, 1.15) * (0.55 if over else 1.0); d = np.array([math.cos(a), math.sin(a), 0]); w = r.uniform(0.02, 0.052); out = r.uniform(-0.03, 0.22) * up
        torn.append(([top + d * R * k + [0, 0, -0.3], top + d * R * k + [0, 0, up * 0.3], top + d * (R * k + out) + [0, 0, up * 0.75], top + d * (R * k + out * 1.6) + r.normal(0, 0.02, 3) + [0, 0, up]], [w, w * 0.85, w * 0.45, max(0.007, w * r.uniform(0.08, 0.3))]))
    loose = kit.texture("bark_brown_01", scale=1.6, tint=(1.05, 1.02, 0.97), bump=1.4); kit.weather(loose, grime=0.3, fade=0.5); under = kit.texture("rough_wood", scale=1.6, tint=(1.75, 1.66, 1.52)); kit.weather(under, grime=0.2, dust=0.15); strips = []; bare = []
    for q, a in enumerate((-0.9, 0.1, -1.7, 1.0, 2.4)):
        w, L, t1 = r.uniform(0.6, 1.0), r.uniform(0.55, 1.15) * h / 3, (0.97, 0.7, 0.86, 0.58, 0.95)[q] * r.uniform(0.94, 1.02); curl = r.uniform(0.16, 0.36)
        def on(u, z, off): t = z / h; c = axis(t); b = a + (u - 0.5) * w * (1 + 0.15 * math.sin(z * 9 + q)); m = girth(t) * 1.1 + off; return Vector((c[0] + math.cos(b) * m, c[1] + math.sin(b) * m, z))
        strips.append(kit.grid(lambda u, s: on(u * (1 - 0.45 * s) + 0.22 * s, max(0.05, h * t1 - L * s * (1 - 0.18 * s)), 0.02 + curl * s ** 2.2 + 0.03 * math.sin(s * 7 + q) * s), 6, 22, 0.018, loose)); bare.append(kit.grid(lambda u, s: on(u, h * t1 - L * 0.96 * s, 0.012 - 0.03 * max(0, abs(u - 0.5) * 2 - 0.8) * 5), 8, 20, 0.0, under))
    if over:
        limbs, _ = branches(133, 4.1, 0.19, 0.42, leaders=3, fork=(0.3, 0.6), dens=(1.6, 3.2, 6.5, 10.0), snap=0.35, gnarl=(0.03, 0.14, 0.2, 0.2), flare=1.0); limbs = limbs[:-8]; go = unit(np.array([0.74, 0.62, -0.42])); side = unit(np.cross(go, [0, 0, 1])); up = np.cross(side, go); root = top + go * 0.12 + [0, 0, 0.06]
        for pts, rr in limbs: q = [root + go * p[2] + side * p[0] + up * p[1] for p in pts]; lines.append(([np.array([p[0], p[1], max(p[2], w * 0.5)]) for p, w in zip(q, rr)], rr))
        torn += [([top + r.normal(0, R * 0.45, 3) * [1, 1, 0.2] - [0, 0, 0.1], top + go * 0.1 + r.normal(0, 0.09, 3) + [0, 0, 0.12], root + go * r.uniform(0.15, 0.5) + r.normal(0, 0.09, 3)], [0.035, 0.026, 0.008]) for _ in range(22)]
    return [cut(tubes(lines + snags(lines, r), hide, "#8a8071")), tubes(torn, under), *strips, *bare] + skirt(5 + 8 * over)


def sawn(h, r):
    """A trunk whose limbs went into somebody's stove, with the shoots it made afterwards, dead too."""
    lines, _ = branches(111, h, 0.24, 0.44, leaders=4, fork=(0.45, 0.8), levels=2, dens=(0, 0, 0, 0), snap=0.0, gnarl=(0.05, 0.12, 0.2, 0.2), rise=(0.08, 0.12, 0, 0)); cuts, shoots = [], []; face = kit.texture("rough_wood", scale=2.4, tint=(1.25, 1.12, 0.92)); kit.weather(face, grime=0.35, dust=0.15)
    for q in range(1, 5):
        pts, rr = lines[q]; n = max(3, int(len(pts) * r.uniform(0.3, 0.6))); lines[q] = (pts[:n], [max(w, 0.085) for w in rr[:n]]); d = unit(pts[n - 1] - pts[n - 2]); w = lines[q][1][-1] * 1.02
        o = kit.cyl(w, 0.03, (0, 0, -0.012), seg=22, bevel=0.004, mat=face); o.data.transform(Matrix.Translation(pts[n - 1]) @ Vector(d).to_track_quat("Z", "Y").to_matrix().to_4x4()); cuts.append(o)
        for _ in range(11):
            a = unit(d * 0.35 + r.normal(0, 0.6, 3) + [0, 0, 0.75]); L = r.uniform(0.35, 1.15); b = pts[n - 1] - d * r.uniform(0.03, 0.22) + a * w * 0.7; wave = r.normal(0, 0.05, 3); shoots.append(([b + a * L * t + wave * math.sin(t * 3) + np.array([0, 0, -0.06 * t * t]) for t in np.linspace(0, 1, 8)], list(np.linspace(0.009, 0.0035, 8))))
    return [cut(tubes(lines + shoots, bark("bark_brown_01", (1.0, 0.96, 0.9)), "#8a8071")), *cuts] + skirt(61)


def fallen(i):
    """A whole tree on its side, roots and all."""
    r = np.random.default_rng(i * 71); spec = dict(girth=0.2, bole=0.3, leaders=4, fork=(0.35, 0.75), dens=(2.0, 3.4, 7.0, 12.0), snap=0.35, gnarl=(0.04, 0.15, 0.2, 0.22)); lines, _ = branches(170 + i, 6.2, flare=1.3, **spec); lines = lines[:-8]; turn = math.radians(-96)
    def lay(p): x, y, z = p; return np.array([x * math.cos(turn) + (z - 2.1) * math.sin(turn), y, -x * math.sin(turn) + (z - 2.1) * math.cos(turn) + 0.5])
    made = []
    for pts, rr in lines:
        q = [lay(p) for p in pts]; low = min(p[2] - w for p, w in zip(q, rr)); q = [np.array([p[0], p[1], max(p[2], w * 0.4) if low > -0.35 else p[2]]) for p, w in zip(q, rr)]; made.append((q, rr))
    base = lay(np.zeros(3)); out = [-1.0, 0.0, 0.0]
    for q in range(30):
        a = q * 0.209 + r.normal(0, 0.1); d = np.array([0.18, math.cos(a), math.sin(a)]); L = r.uniform(0.45, 1.05); p, v, pts, rr = np.array(base), d, [np.array(base)], [r.uniform(0.04, 0.09)]
        for j in range(9): v = unit(v + r.normal(0, 0.22, 3)); p = p + v * L / 9; pts.append(np.array([p[0], p[1], max(p[2], 0.012)])); rr.append(max(0.005, rr[0] * (1 - (j + 1) / 9.6)))
        made.append((pts, rr))
    clod = kit.texture("brown_mud_02", scale=0.9, tint=(1.0, 0.95, 0.88), bump=1.5); kit.weather(clod, dust=0.3); soil = kit.ball(0.62, mat=clod); kit.dent(soil, 0.12, 5, i, 2); soil.data.transform(Matrix.Translation((base[0] + 0.02, base[1], base[2] * 0.75)) @ Matrix.Diagonal((0.34, 1, 1, 1)))
    o = [cut(tubes(made + snags(made[:20], r), bark("bark_brown_02", (0.95, 0.92, 0.88), rim=0.0), "#8a8071")), cut(soil), kit.debris(30, 0.7, [clod], (0.02, 0.07), seed=i, at=(base[0], 0, 0))]
    return o + [blades(int(r.integers(14, 50)), (r.uniform(-3.2, 2.4), r.choice([-0.3, 0.28]) + r.normal(0, 0.08)), 0.08, ((g := r.uniform(0.2, 0.6)) * 0.5, g), (0.005, 0.009), (0.3, 1.8), 0.45, seed=7300 + i * 60 + q, seg=5, heads=0.1) for q in range(34)]


def dry(i, height=None, seed=0):
    spec, share, size, palette = DRYS[i - 1]; spec = {**spec, "seed": spec["seed"] + seed, "girth": spec["girth"] * ((height or DRY[i - 1][0]) / DRY[i - 1][0]) ** 1.3}; lines, buds = branches(height=height or DRY[i - 1][0], **spec); r = np.random.default_rng(i + seed)
    keep = [b for b in buds if r.random() < share]; P, D = np.array([b[0] for b in keep]), np.array([b[1] for b in keep]); two = np.concatenate([P, P + r.normal(0, 0.03, P.shape), P + r.normal(0, 0.045, P.shape)]); print("dry", i, len(lines), len(two))
    return [cut(tubes(lines + snags(lines, r), bark("bark_willow", (1.6, 1.52, 1.42)), "#857a69")), leaves(two, np.concatenate([D, D, D]), size, palette, i)] + skirt(i + 50)


def skirt(seed, n=9, out=(0.2, 0.55)):
    """Dry grass around the foot of a trunk."""
    r = np.random.default_rng(seed); made = []
    for q in range(n): a, d = r.uniform(0, 6.28), r.uniform(*out); g = r.uniform(0.14, 0.38); made.append(blades(int(r.integers(12, 40)), (math.cos(a) * d, math.sin(a) * d), 0.06, (g * 0.5, g), (0.005, 0.009), (0.3, 1.8), 0.5, seed=seed * 50 + q, seg=5))
    return made


def trees():
    kit.reset(); s = kit.Sheet("art/props/nature_trees", quality=82)
    for i in range(1, len(DEAD) + 1): o = tree(i); s.still(f"tree_dead_{i}", o); kit.drop(*o)
    for i in range(1, len(DRY) + 1): o = dry(i); s.still(f"tree_dry_{i}", o); kit.drop(*o)
    for i in (1, 2): o = fallen(i); s.still(f"tree_fallen_{i}", o, 0 if i == 1 else 90); kit.drop(*o)
    s.save()



def shift(objs, x, y, turn=0.0, scale=1.0):
    """Puts objects at game metres, turned clockwise as seen from above."""
    m = Matrix.Translation((x, -y, 0)) @ Matrix.Rotation(-math.radians(turn), 4, "Z") @ Matrix.Scale(scale, 4)
    for o in objs: o.matrix_world = m @ o.matrix_world
    return objs


def shrub(seed, h, stems=7, share=0.0, size=(0.03, 0.05), palette=HUSK, spread=(0.35, 1.0), thin="#8f806b", dens=(0, 7, 13, 0), girth=0.022, tip=0.0028, slim=0.42):
    lines, buds = branches(seed, h, girth, 0.07, leaders=stems, fork=spread, levels=3, dens=dens, ratio=(0.6, 0.5, 0.45, 0.4), gnarl=(0.05, 0.16, 0.2, 0.22), rise=(0.1, 0.14, 0.05, 0), snap=0.05, tip=tip, flare=1.2)
    out = [tubes(lines[:-8], bark("bark_willow", (1.55, 1.45, 1.32)), thin)]; r = np.random.default_rng(seed); keep = [b for b in buds if r.random() < share]
    if keep: out.append(leaves([b[0] for b in keep], [b[1] for b in keep], size, palette, seed, slim=slim))
    return out


def bush(i):
    h = BUSH[i - 1]; r = np.random.default_rng(i * 13)
    if i == 1:
        lines = []
        for _ in range(130):
            d = unit(r.normal(0, 1, 3) + [0, 0, 0.25]); a = unit(np.cross(d, r.normal(0, 1, 3))); R = h / 2 * r.uniform(0.75, 1.0); c = np.array([0, 0, h / 2]); t = np.linspace(0, 1, 9); bow = r.uniform(0.7, 1.9)
            pts = [c + (d * math.cos(bow * q) + a * math.sin(bow * q)) * R * q ** 0.6 + r.normal(0, 0.008, 3) for q in t]; lines.append((pts, [0.0045] * 9))
            for _ in range(5): j = r.integers(3, 8); e = unit(pts[j] - pts[j - 1] + r.normal(0, 0.6, 3)); lines.append(([pts[j] + e * 0.1 * q + r.normal(0, 0.004, 3) for q in np.linspace(0, r.uniform(0.6, 1.5), 4)], [0.003] * 4))
        for pts, _ in lines:
            for q in pts: q[2] = max(q[2], 0.005)
        return [tubes(lines, toned(ao=0.8), "#94815f")]
    if i == 2: return shrub(202, h, 13, thin="#93877a", dens=(0, 11, 20, 0), girth=0.016)
    if i == 3: return shrub(203, h, 12, 0.7, (0.03, 0.05), dens=(0, 10, 18, 0), girth=0.018, palette= ["#7d5e38", "#8d6c42", "#69502f", "#96794c"])
    if i == 4:
        lines, P, D = [], [], []
        for _ in range(46):
            a, L, up = r.uniform(0, 6.28), r.uniform(0.45, 1.4), r.uniform(0.3, 1.3); s0 = r.normal(0, 0.3, 2); t = np.linspace(0, 1, 14); side = r.normal(0, 0.2)
            pts = [np.array([s0[0] + math.cos(a + side * q) * L * q, s0[1] + math.sin(a + side * q) * L * q, max(0.02, up * h * 0.95 * 4 * q * (1 - q * 0.93) * 0.33 * 3 * (1 - 0.45 * q) * 0.78)]) for q in t]; lines.append((pts, list(np.linspace(0.007, 0.003, 14))))
            for j in range(3, 14):
                if r.random() < 0.75: P.append(pts[j]); D.append(unit(pts[j] - pts[j - 1] + r.normal(0, 0.5, 3)))
        top = max(q[2] for l, _ in lines for q in l); lines = [([q * [1, 1, h / top] for q in l], w) for l, w in lines]; P = np.array(P) * [1, 1, h / top]; P3 = np.concatenate([P + r.normal(0, 0.035, P.shape) for _ in range(3)])
        return [tubes(lines, toned(ao=0.7), "#67503f"), leaves(P3, np.concatenate([D] * 3), (0.04, 0.07), ["#695839", "#585136", "#786543", "#5b4633", "#64603f"], i)]
    if i == 5: return shrub(205, h, 14, 1.0, (0.035, 0.06), ["#6b6849", "#79704d", "#5b593f", "#837350", "#6f5b3d"], dens=(0, 9, 19, 0), girth=0.024)
    if i == 7: return [*shrub(207, h, 26, spread=(0.7, 1.45), thin="#a1978a", dens=(0, 13, 17, 0), girth=0.013, tip=0.0025), blades(70, (0, 0), 0.35, (0.1, 0.34), seed=207)]
    if i == 8: return shrub(208, h, 9, 0.35, (0.028, 0.045), ["#8f8a78", "#a39c88", "#7d7867"], (0.3, 0.75), "#978d7e", (0, 9, 17, 0), 0.026)
    if i == 9: return [*shrub(209, h, 15, spread=(0.08, 0.38), thin="#8d7a66", dens=(0, 5, 9, 0), girth=0.016), blades(90, (0, 0), 0.2, (0.2, 0.6), seed=209, heads=0.1)]
    return shrub(206, h, 22, 1.0, (0.022, 0.04), ["#7f7d68", "#8f8a72", "#6b6b58", "#96906f"], (0.2, 0.9), "#77705f", (0, 14, 18, 0), 0.012, 0.0025, 0.3)


def tuft(i, seed=0, k=1.0):
    h = GRASS[i - 1] * k; green = ["#777558", "#878262", "#67664c", "#958c6c", "#a09577"]; s = i * 31 + seed
    if i == 1: return [blades(190, (0, 0), 0.13, (h * 0.55, h * 1.05), seed=s)]
    if i == 2: return [blades(150, (0, 0), 0.10, (h * 0.5, h), seed=s, palette=green), blades(26, (0, 0), 0.07, (h * 1.0, h * 1.3), (0.004, 0.006), (0.1, 0.7), 0.2, seed=s + 1, heads=0.9)]
    if i == 3: return [blades(210, (0, 0), 0.12, (h * 0.8, h * 1.35), (0.006, 0.010), (1.2, 2.6), 0.25, seed=s, seg=9)]
    if i == 4: return [blades(80, (0, 0), 0.12, (h * 0.4, h * 0.8), seed=s), blades(34, (0, 0), 0.10, (h * 0.8, h * 1.15), (0.004, 0.006), (0.2, 0.9), 0.18, ["#a99d80", "#988b6e", "#b3a789"], s + 1, heads=1.0, kink=0.1)]
    if i == 5: return [blades(240, (0, 0), 0.16, (h * 0.55, h), (0.006, 0.011), (0.3, 1.5), 0.3, seed=s), blades(40, (0, 0), 0.12, (h, h * 1.25), (0.004, 0.006), (0.1, 0.6), 0.15, seed=s + 1, heads=0.8)]
    if i == 6: return [blades(170, (0, 0), 0.15, (h * 0.5, h), (0.006, 0.010), (0.2, 1.3), 0.5, green, s)]
    if i == 7: return [blades(200, (0, 0), 0.22, (h * 0.8, h * 1.3), (0.006, 0.011), (1.0, 2.2), 0.7, ["#9c9176", "#867b62", "#746b54", "#aea285"], s, kink=0.4)]
    return [blades(260, (0, 0), 0.17, (h * 0.7, h * 1.15), (0.006, 0.010), (0.7, 2.0), 0.22, ["#9c9174", "#867d60", "#746e54", "#aca082"], s, seg=9), blades(30, (0, 0), 0.10, (h * 1.2, h * 1.6), (0.005, 0.007), (0.1, 0.5), 0.12, ["#b3a88b", "#a3977a"], s + 1, heads=1.0, kink=0.05)]


def lodged(i):
    """Long grass that rain and wind laid down in one direction and nobody cut."""
    r = np.random.default_rng(i * 17); out = []; w, turn = [(1.25, 0.7, 0.4), (0.9, 0.9, 2.3)][i - 5][:2], [0.4, 2.3][i - 5]
    for q in range(26):
        a, d = r.uniform(0, 6.28), math.sqrt(r.random()); b = blades(120, (0, 0), 0.0, (0.5, 0.95), (0.006, 0.010), (0.9, 1.5), 0.25, seed=i * 200 + q, seg=8, kink=0.1, root=0.3)
        co = np.empty(120 * 18 * 3, "f"); b.data.vertices.foreach_get("co", co); co = co.reshape(120, 18, 3); tip = co[:, -2:].mean(1); az = np.arctan2(tip[:, 1], tip[:, 0]); lie = turn + 0.5 * math.sin(a * 2 + d) + 0.16 * az + r.normal(0, 0.15, 120) - az
        c, k = np.cos(lie)[:, None], np.sin(lie)[:, None]; off = r.normal(0, 0.13, (120, 1, 2)); co = np.stack([(co[..., 0] * c - co[..., 1] * k) * 1.15 + off[..., 0], (co[..., 0] * k + co[..., 1] * c) * 1.15 + off[..., 1], co[..., 2] * 0.42], -1); b.data.vertices.foreach_set("co", co.astype("f").ravel()); up = np.repeat(np.c_[r.normal(0, 0.28, (120, 2)) + (-0.26, 0.24), np.ones(120)], 18, 0); b.data.normals_split_custom_set_from_vertices(up / np.linalg.norm(up, axis=1, keepdims=True)); out += shift([b], math.cos(a) * d * w[0], math.sin(a) * d * w[1])
    return out + [blades(500, (0, 0), 1.0, (0.08, 0.22), (0.006, 0.010), (0.6, 2.0), 0.8, seed=i + 940, seg=4, root=0.8, dark="#6a604a")]


def patch(i):
    if i > 4: return lodged(i)
    r = np.random.default_rng(i * 17); out = []; w = [(0.75, 0.45), (0.9, 0.7), (1.1, 0.5), (0.6, 0.6)][i - 1]; kinds = [(1, 2, 7), (5, 4, 3), (8, 5, 3), (6, 2, 1)][i - 1]
    for q in range([15, 18, 19, 15][i - 1]):
        a, d = r.uniform(0, 6.28), math.sqrt(r.random()); out += shift(tuft(int(r.choice(kinds)), q + i * 100, r.uniform(0.6, 1.0) * (1.1 - 0.4 * d)), math.cos(a) * d * w[0], math.sin(a) * d * w[1], r.uniform(0, 360))
    pts = blades(900, (0, 0), 1.0, (0.12, 0.34), (0.006, 0.010), (0.3, 1.8), 0.6, seed=i + 900, seg=4, root=0.8, dark="#6a604a"); pts.data.transform(Matrix.Diagonal((w[0] * 1.15, w[1] * 1.15, 1, 1))); return out + [pts]


def reeds(i):
    r = np.random.default_rng(i * 19); h = [1.7, 2.1, 1.4, 1.9][i - 1]; n = [26, 34, 20, 30][i - 1]; sp = [0.28, 0.4, 0.22, 0.5][i - 1]
    out = [blades(n * 5, (0, 0), sp, (h * 0.6, h * 1.0), (0.010, 0.018), (0.15, 1.1), 0.12, ["#94886a", "#807658", "#a29678", "#6c6950", "#766b50"], i, seg=9, kink=0.25)]; lines, heads = [], []
    for _ in range(n):
        a, d = r.uniform(0, 6.28), sp * math.sqrt(r.random()); b = np.array([math.cos(a) * d, math.sin(a) * d, 0]); L = h * r.uniform(0.75, 1.1); ln = r.normal(0, 0.07, 2); broke = r.random() < 0.18
        pts = [b + np.array([ln[0] * L * q ** 1.6, ln[1] * L * q ** 1.6, L * q]) for q in np.linspace(0, 1, 7)]
        if broke: k = pts[4]; dr = r.normal(0, 1, 2); pts = pts[:5] + [k + np.array([dr[0] * 0.18, dr[1] * 0.18, -0.12]), k + np.array([dr[0] * 0.3, dr[1] * 0.3, -0.42])]
        lines.append((pts, [0.006] * 7)); u = unit(pts[-1] - pts[-2])
        if i in (1, 2, 4) and r.random() < 0.6: e = pts[-1]; heads.append(([e - u * 0.05, e - u * 0.045, e + u * 0.03, e + u * 0.10, e + u * 0.105, e + u * 0.2], [0.004, 0.014, 0.016, 0.014, 0.004, 0.003]))
    out.append(tubes(lines, toned(ao=0.5), "#94845c"))
    if heads: out.append(tubes(heads, toned(ao=0.6), "#5a402a", "#5a402a"))
    if i == 3: out.append(blades(26, (0, 0), sp * 0.8, (h * 1.1, h * 1.35), (0.005, 0.007), (0.1, 0.5), 0.08, ["#a39274", "#8f7f63"], 77, heads=1.0))
    return out


def stalk(r, b, h, lean=0.1, rad=0.007, n=7): ln = r.normal(0, lean, 2); return [np.array([b[0] + ln[0] * h * q ** 1.5, b[1] + ln[1] * h * q ** 1.5, h * q]) for q in np.linspace(0, 1, n)], list(np.linspace(rad, rad * 0.6, n))


def weeds(i):
    r = np.random.default_rng(i * 23); lines = []; under = blades(60, (0, 0), 0.18, (0.12, 0.32), (0.006, 0.010), (0.4, 1.8), 0.6, seed=i + 40)
    if i == 1:
        for _ in range(6):
            b = r.normal(0, 0.14, 2); h = r.uniform(0.75, 1.35); pts, rr = stalk(r, b, h, 0.12); lines.append((pts, rr))
            for tip, base in [(pts[-1], pts[-2])] + [(pts[j] + unit(np.array([math.cos(a), math.sin(a), 0.9])) * r.uniform(0.15, 0.32), pts[j]) for j, a in ((3, r.uniform(0, 6)), (4, r.uniform(0, 6)), (5, r.uniform(0, 6)))]:
                if base is not pts[-2]: lines.append(([base, (base + tip) / 2 + [0, 0, 0.01], tip], [0.005, 0.0045, 0.004]))
                u = unit(tip - base + [0, 0, 0.3])
                for q in range(13):
                    e = tip + swing(r, u, r.uniform(0.25, 0.95), q * 2.4) * r.uniform(0.08, 0.13); lines.append(([tip, (tip + e) / 2 - [0, 0, 0.006], e], [0.003] * 3))
                    for w in range(5): f = e + swing(r, u, r.uniform(0.2, 1.0), w * 1.3) * 0.022; lines.append(([e, f], [0.0028, 0.005]))
        return [tubes(lines, toned(ao=0.4), "#8d7d62"), under]
    if i == 2:
        P, D, heads = [], [], []
        for _ in range(5):
            b = r.normal(0, 0.12, 2); h = r.uniform(0.5, 0.95); pts, rr = stalk(r, b, h, 0.15, 0.009); lines.append((pts, rr)); ends = [pts[-1]]
            for j in (3, 4, 5): e = pts[j] + unit(np.array([*r.normal(0, 1, 2), 1.3])) * r.uniform(0.12, 0.25); lines.append(([pts[j], e], [0.006, 0.004])); ends.append(e)
            for e in ends: heads.append(([e, e + [0, 0, 0.02], e + [0, 0, 0.045], e + [0, 0, 0.06]], [0.008, 0.022, 0.018, 0.008])); lines += [([e + [0, 0, 0.045], e + [0, 0, 0.06] + unit(r.normal(0, 1, 3) + [0, 0, 1.2]) * 0.045], [0.004, 0.0028]) for _ in range(12)]
            for q in range(16): j = r.integers(0, 6); P.append(pts[j] * (1 - 0.4) + pts[j + 1] * 0.4); D.append(np.array([*r.normal(0, 1, 2), 0.5]))
        return [tubes(lines, toned(ao=0.5), "#8b7b5b"), tubes(heads, toned(ao=0.6), "#6a5436", "#6a5436"), leaves(P, D, (0.10, 0.2), ["#84795a", "#746a4c", "#958a68"], i, slim=0.28, curl=0.9), under]
    if i == 3:
        P, D = [], []
        for _ in range(6):
            pts, rr = stalk(r, r.normal(0, 0.1, 2), r.uniform(0.55, 0.95), 0.14, 0.008, 12); lines.append((pts, rr)); top = [(pts, 5)]
            for j in (5, 6, 7): e = pts[j] + unit(np.array([*r.normal(0, 1, 2), 2.2])) * r.uniform(0.15, 0.28); q = [pts[j] * (1 - k) + e * k for k in np.linspace(0, 1, 7)]; lines.append((q, [0.004] * 7)); top.append((q, 2))
            for q, a in top:
                for c in np.linspace(a, len(q) - 1.01, 34): j = int(c); o = q[j] + (q[j + 1] - q[j]) * (c - j); P.append(o + r.normal(0, 0.008, 3)); D.append(r.normal(0, 1, 3))
        P2 = np.repeat(np.array(P), 3, 0) + r.normal(0, 0.007, (len(P) * 3, 3)); base = leaves(np.c_[r.normal(0, 0.06, (14, 2)), np.full(14, 0.05)], np.c_[r.normal(0, 1, (14, 2)), np.full(14, 0.9)], (0.18, 0.3), ["#6d5638", "#7a6844", "#5a4a30"], i, slim=0.3, curl=1.1)
        return [tubes(lines, toned(ao=0.5), "#654c38"), leaves(P2, np.repeat(np.array(D), 3, 0), (0.012, 0.022), ["#65432f", "#735038", "#533829", "#7f5d42"], i, slim=0.8), base, under]
    if i == 4:
        kinds = kit.ph_model("dandelion_01", join=False); out = []
        for q in range(15): o = kit.copy(kinds[r.integers(0, len(kinds))]); kit.place(o); a, d = r.uniform(0, 6.28), 0.34 * math.sqrt(r.random()); out += shift([o], math.cos(a) * d, math.sin(a) * d, r.uniform(0, 360), 1.7 * r.uniform(0.75, 1.2))
        kit.drop(*kinds); tame(out, 0.0, 1.6, (1.0, 0.84, 0.6)); return out + [under, blades(70, (0, 0), 0.32, (0.06, 0.2), seed=44, palette=HUSK)]
    if i == 5:
        P, D, burr = [], [], []
        for _ in range(17):
            a, d = r.uniform(0, 6.28), 0.24 * math.sqrt(r.random()); pts, rr = stalk(r, (math.cos(a) * d, math.sin(a) * d), r.uniform(0.45, 0.85), 0.2, 0.0065, 11); fold = int(r.integers(6, 12))
            if r.random() < 0.3 and fold < 10: k = pts[fold]; v = r.normal(0, 1, 2); pts = pts[:fold + 1] + [k + np.array([v[0] * 0.09 * u, v[1] * 0.09 * u, -0.07 * u]) for u in (1, 2, 3)]; rr = (rr + [0.0035] * 3)[:len(pts)]
            lines.append((pts, rr[:len(pts)]))
            for j in range(4, len(pts) - 1):
                for side in (0, math.pi): e = j * 1.571 + a + side; v = np.array([math.cos(e), math.sin(e), -1.1]); P.append(pts[j]); D.append(v); burr += [(pts[j], pts[j] + np.array([math.cos(e + k), math.sin(e + k), -0.4 * k]) * r.uniform(0.03, 0.06)) for k in (0.4, 0.9)]
        lines += [([a, (a + b) / 2, b], [0.003, 0.0045, 0.002]) for a, b in burr]
        return [tubes(lines, toned(ao=0.5), "#84765c", "#84765c"), leaves(np.array(P), np.array(D), (0.05, 0.1), ["#6f6046", "#7f6d4d", "#5d513f", "#8a7c60"], i, slim=0.34, curl=1.3), under]
    if i == 7:
        for _ in range(3):
            pts, rr = stalk(r, r.normal(0, 0.12, 2), r.uniform(1.45, 2.05), 0.09, 0.016, 12); lines.append((pts, rr)); arms = [(pts[-1], np.array([0, 0, 1.0]), 1.0)]
            for j in (6, 8, 10): a = r.uniform(0, 6.28); v = unit(np.array([math.cos(a), math.sin(a), 1.5])); e = pts[j] + v * r.uniform(0.22, 0.4); lines.append(([pts[j], (pts[j] + e) / 2 + [0, 0, 0.015], e], [0.009, 0.008, 0.007])); arms.append((e, v, 0.7))
            for tip, v, k in arms:
                for q in range(17):
                    e = tip + swing(r, v, r.uniform(0.15, 1.05), q * 2.4) * r.uniform(0.15, 0.21) * k; lines.append(([tip, (tip + e) / 2 - [0, 0, 0.008], e], [0.0036] * 3))
                    for w in range(6): f = e + swing(r, unit(e - tip + [0, 0, 0.05]), r.uniform(0.2, 1.0), w * 1.05) * 0.04 * k; lines.append(([e, f, f + (f - e) * 0.2], [0.0026, 0.0026, 0.007]))
        return [tubes(lines, toned(ao=0.45), "#9c8c6e", "#857353"), under, blades(50, (0, 0), 0.22, (0.2, 0.5), seed=747, heads=0.1)]
    if i == 8:
        for _ in range(44):
            a = r.uniform(0, 6.28); p = np.array([*r.normal(0, 0.2, 2), 0.02]); pts = [p]
            for j in range(16): a += r.normal(0, 0.55); p = p + np.array([math.cos(a), math.sin(a), 0]) * 0.055; pts.append(np.array([p[0], p[1], 0.03 + 0.12 * abs(noise.noise(Vector((p[0] * 4, p[1] * 4, 3.0))))]))
            lines.append((pts, [0.0045] * 17))
        P = np.array([q for l, _ in lines for q in l[2::3]]); return [tubes(lines, toned(ao=0.6), "#867860"), leaves(P, r.normal(0, 1, P.shape) * [1, 1, 0.3], (0.04, 0.075), ["#756a52", "#8a7d62", "#665b47", "#938c78"], i, slim=0.75, curl=1.0), under]
    if i == 9:
        P, D = [], []
        for _ in range(9):
            pts, rr = stalk(r, r.normal(0, 0.16, 2), r.uniform(0.7, 1.25), 0.2, 0.006, 12); lines.append((pts, rr)); a = r.uniform(0, 6.28)
            for j in range(5, 12): a += 2.4; v = np.array([math.cos(a), math.sin(a), 0.5]); e = pts[j] + v * (0.2 - 0.012 * j); lines.append(([pts[j], (pts[j] + e) / 2 + [0, 0, 0.012], e], [0.003, 0.0028, 0.0025])); P += [pts[j] * (1 - k) + e * k + r.normal(0, 0.005, 3) for k in np.linspace(0.3, 1, 9)]; D += [np.array([0, 0, 0.6]) + r.normal(0, 0.5, 3) for _ in range(9)]
        return [tubes(lines, toned(ao=0.45), "#8b7a5e"), leaves(P, D, (0.014, 0.028), ["#b0a68e", "#a1957a", "#c0b8a4", "#8f8268"], i, slim=0.5), under]
    P, D = [], []
    for _ in range(4):
        pts, rr = stalk(r, r.normal(0, 0.13, 2), r.uniform(0.8, 1.3), 0.08, 0.011, 14); lines.append((pts, rr)); k = 7; lines.append((pts[k:], [0.02 * f for f in np.linspace(1.0, 0.7, len(pts) - k - 1)] + [0.008]))
        for _ in range(150): c = r.uniform(k, 12.9); j = int(c); P.append(pts[j] + (pts[j + 1] - pts[j]) * (c - j)); D.append(np.array([*r.normal(0, 1, 2), 0.4]))
        for _ in range(14): c = r.uniform(0.3, 6); j = int(c); P.append(pts[j]); D.append(np.array([*r.normal(0, 1, 2), 0.7]))
    n = len(P); big = np.array([(q % 164) >= 150 for q in range(n)]); P, D = np.array(P), np.array(D); c = ["#6d5a3e", "#7d6a48", "#5c4a33"]
    return [tubes(lines, toned(ao=0.5), "#66543a", "#66543a"), leaves(P[~big], D[~big], (0.022, 0.035), c, i, slim=0.7), leaves(P[big], D[big], (0.14, 0.26), ["#86795a", "#978a68", "#746a4e"], i, slim=0.32, curl=1.1), under]


def verge_of(o, n, tall=0.3, seed=0, out=0.02):
    """Grass where a thing meets the ground."""
    r = np.random.default_rng(seed + 5); co = np.array([v.co for v in o.data.vertices]); low = co[co[:, 2] < 0.05]; made = []
    if not len(low): return made
    c = low.mean(0)
    for q in range(n): p = low[r.integers(0, len(low))]; d = unit(np.array([p[0] - c[0], p[1] - c[1], 0])); g = r.uniform(0.4, 1.0) * tall; made.append(blades(int(r.integers(8, 34)), (p[0] + d[0] * out, p[1] + d[1] * out), 0.05, (g * 0.5, g), (0.005, 0.009), (0.3, 1.8), 0.5, seed=seed * 40 + q, seg=5))
    return made


def chip(o, faces, seed=0):
    """Breaks flat faces out of a round stone. Each is (azimuth, elevation, how much of the radius stays)."""
    if not faces: return
    me = o.data; co = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); c = (co.max(0) + co.min(0)) / 2; half = (co.max(0) - co.min(0)) / 2; p = (co - c) / half
    for az, up, keep in faces:
        az, up = math.radians(az), math.radians(up); d = np.array([math.cos(az) * math.cos(up), math.sin(az) * math.cos(up), math.sin(up)], "f"); s = p @ d
        over = np.maximum(0, s - s.max() * keep - 0.025 * np.sin(p[:, 0] * 11 + seed) * np.sin(p[:, 1] * 13 + p[:, 2] * 9)); p = p - over[:, None] * d * 0.97
    me.vertices.foreach_set("co", (c + p * half).ravel()); me.update()


def seat(o, seed=0):
    """Fills the hollow under a stone, so that it stands in the ground and does not hover."""
    me = o.data; n = len(me.vertices); co = np.empty(n * 3, "f"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); nz = np.empty(n * 3, "f"); me.vertex_normals.foreach_get("vector", nz); nz = nz.reshape(-1, 3)[:, 2]; c = (co[:, :2].max(0) + co[:, :2].min(0)) / 2
    d = co[:, :2] - c; rad = np.hypot(d[:, 0], d[:, 1]); az = np.arctan2(d[:, 1], d[:, 0]); N = 48; b = ((az + math.pi) / 6.2832 * N).astype(int) % N; wide = np.array([rad[b == q].max(initial=0.0) for q in range(N)]); at = np.array([co[b == q][rad[b == q].argmax(), 2] if (b == q).any() else 0.0 for q in range(N)])
    ease = lambda a: (np.roll(a, 1) + 2 * a + np.roll(a, -1)) / 4; wide, at = ease(ease(wide)), ease(at); f = (az + math.pi) / 6.2832 * N - 0.5; W, Z = np.interp(f, np.arange(-1, N + 1), np.r_[wide[-1], wide, wide[0]]), np.interp(f, np.arange(-1, N + 1), np.r_[at[-1], at, at[0]])
    low = (co[:, 2] < Z) & (nz < 0.25); k = np.clip((Z - co[:, 2]) / np.maximum(Z, 1e-3) * 3, 0, 1); k = k * k * (3 - 2 * k); rough = 1 + 0.05 * np.sin(az * 7 + seed) * np.sin(co[:, 2] * 9 + az * 3); want = np.maximum(rad, W * rough * 0.98); new = np.where(low, rad + (want - rad) * k, rad)
    co[:, :2] = c + d * (new / np.maximum(rad, 1e-4))[:, None]; me.vertices.foreach_set("co", co.ravel()); me.update(); return o


def foot(o, seed, size):
    """Earth and small stones pushed up against a big stone."""
    co = np.array([v.co for v in o.data.vertices]); low = co[co[:, 2] < 0.12]; c = (low[:, :2].max(0) + low[:, :2].min(0)) / 2; d = low[:, :2] - c; az = np.arctan2(d[:, 1], d[:, 0]); R = np.hypot(d[:, 0], d[:, 1]); r = np.random.default_rng(seed + 77); N = 40; edge = np.array([R[np.abs((az - q * 6.2832 / N + math.pi) % 6.2832 - math.pi) < 0.16].max(initial=R.mean() * 0.6) for q in range(N)]); edge = (np.roll(edge, 1) + 2 * edge + np.roll(edge, -1)) / 4
    clod = kit.texture("brown_mud_02", scale=1.1, tint=(1.35, 1.32, 1.24), bump=1.5); kit.weather(clod, dust=0.4)
    def ring(u, v):
        a = u * 6.2832; e = float(np.interp(u * N, np.arange(N + 1), np.r_[edge, edge[0]])); lump = kit.noise3(math.cos(a) * 3 + seed, math.sin(a) * 3, v * 2); wide = size * max(0.015, 0.09 + 0.16 * kit.noise3(math.cos(a) * 2.2, math.sin(a) * 2.2 + seed) + 0.13 * kit.noise3(math.cos(a) * 19, math.sin(a) * 19, seed)); q = e - 0.08 + (wide + 0.08) * v
        return (c[0] + math.cos(a) * q, c[1] + math.sin(a) * q, max(0.002, size * 0.13 * (1 - v) ** 1.4 * (1 + 0.8 * lump) + 0.03 * lump * (1 - v)))
    m = 190; a = r.uniform(0, 6.2832, m); e = np.interp(a / 6.2832 * N, np.arange(N + 1), np.r_[edge, edge[0]]) + np.abs(r.normal(0, 0.15, m)) * size + 0.02; stones = []
    for q in range(m): s = r.uniform(0.007, 0.024) * (1 if q > 9 else 2.6); stones.append(kit.ball(s, (c[0] + math.cos(a[q]) * e[q], c[1] + math.sin(a[q]) * e[q], s * 0.2), (1, r.uniform(0.7, 1), r.uniform(0.5, 0.75)), mat=clod))
    return [kit.grid(ring, 420, 7, 0.0, clod), kit.join(stones)]


def scanned(source, height, sink=0.12, turn=0, sat=0.4, val=0.85, tint=(1.0, 0.97, 0.92), squash=1.0, skirt=True, seed=0, tip=0, chips=(), **dirt):
    """A stone from Poly Haven, neutral, sunk in the ground, with dry grass at its foot."""
    id, _, name = source.partition(":"); o = part(id, name) if name else kit.ph_model(id); h = height / (1 - sink); kit.place(o, rot=(tip, 0, 0)) if tip else None; kit.place(o, rot=(0, 0, -turn)); z = max(v.co.z for v in o.data.vertices)
    kit.place(o, scale=(h / z * squash, h / z * squash, h / z)); chip(o, chips, seed); seat(o, seed); cut(o, h * sink); tame(o, sat, val, tint); kit.weather(o, **{"dust": 0.25, "mud": 0.25, "scale": 1.0, **dirt}); out = [o]
    if height > 0.3: out += foot(o, seed, min(1.0, max(0.3, height / 2)))
    if skirt: out += verge_of(o, int(5 + height * (9 if height < 1 else 30)), 0.2 + 0.12 * height, seed, 0.02 if height < 1 else 0.09)
    return out


ROCKS = ["namaqualand_rocks_01:namaqualand_rocks_02_a", "rock_moss_set_02:rock_moss_set_02_rock11", "namaqualand_boulders_01:namaqualand_rocks_01_a", "rock_moss_set_02:rock_moss_set_02_rock08", "rock_moss_set_02:rock_moss_set_02_rock09", "namaqualand_boulder_05", "namaqualand_boulder_05", "rock_moss_set_01:rock_moss_set_01_rock02"]
BOULDERS = ["boulder_01", "rock_moss_set_02:rock_moss_set_02_rock11", "rock_moss_set_01:rock_moss_set_01_rock04", "namaqualand_boulder_04"]


def logs(i):
    if i in (1, 2):
        o = kit.ph_model("dead_tree_trunk"); kit.place(o, rot=(0, 0, 4 if i == 1 else 86)); cut(o, 0.03); tame(o, 0.55, 1.45); kit.weather(o, moss=0.1, mud=0.15); return [o] + verge_of(o, 13, 0.3, i * 3)
    if i == 3: o = kit.ph_model("dead_tree_trunk_02"); kit.place(o, rot=(0, 0, 0)); cut(o, 0.16); tame(o, 0.6, 0.9); kit.weather(o, moss=0.15, mud=0.3); return [o] + verge_of(o, 18, 0.36, 9)
    r = np.random.default_rng(4); skin = kit.texture("pine_bark", scale=1.5, tint=(0.86, 0.86, 0.84), bump=2.6); skin["ao"] = 0.9; kit.weather(skin, moss=0.12, dust=0.15, mud=0.25)
    pale = kit.texture("rough_wood", scale=2.2, tint=(1.75, 1.58, 1.3)); kit.weather(pale, grime=0.12, dust=0.1); dark = kit.texture("rough_wood", scale=2.2, tint=(0.34, 0.29, 0.24)); mats = (skin, pale, dark); out = []
    for q, (x, y, z, w, L, yaw, stubs) in enumerate(((-0.3, 0.05, 0.24, 0.24, 1.35, 3, (0.9, 2.3)), (0.14, -0.1, 0.17, 0.17, 1.12, -4, (1.1,)), (0.018, 0.04, 0.466, 0.15, 0.98, 6, ()), (0.43, 0.02, 0.11, 0.11, 1.5, 1, ()), (0.368, -0.2, 0.306, 0.095, 0.9, -5, ()))):
        out += placed(sawn(w, L, q + 40, mats, stubs), Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X"))
    out += placed(sawn(0.17, 0.82, 47, mats, (), half=True), Matrix.Translation((0.74, -0.2, 0.15)) @ Matrix.Rotation(math.radians(13), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(-0.2, 4, "Z"))
    for o in out:  # the sun never reaches a face that looks at the viewer: the pale ends catch light from above
        if o.name.startswith("end"): o.data.normals_split_custom_set_from_vertices([(0.1, -0.3, 0.95)] * len(o.data.vertices))
    for q in range(34): s = r.uniform(0.02, 0.06); out.append(kit.box((s, s * r.uniform(0.3, 0.6), 0.008), (r.normal(0.35, 0.4), -0.72 - abs(r.normal(0, 0.12)), 0.004), (r.uniform(-14, 14), r.uniform(-14, 14), r.uniform(0, 180)), bevel=0.002, mat=pale if q % 3 else skin))
    return out + [blades(24, (x, -0.72), 0.08, (0.12, 0.3), seed=int(x * 50) + 60, seg=5) for x in (-0.55, -0.1, 0.5, 0.86)]


def placed(objs, m):
    for o in objs: o.data.transform(m)
    return objs


def sawn(w, L, seed, mats, stubs=(), half=False):
    """A sawn log along z: pale wood in a shell of bark that has come off in places. `half` is split, its open face up."""
    skin, pale, dark = mats; r = np.random.default_rng(seed); turn = math.pi if half else 2 * math.pi; a0 = math.pi if half else -math.pi / 2; n1 = kit.noise3; oval = r.uniform(0.03, 0.08); f0 = r.uniform(0, 3)
    radius = lambda a, z: w * (1 + oval * math.cos(2 * a + f0) + 0.07 * n1(math.cos(a) * 1.3 + seed, math.sin(a) * 1.3, z * 2.1))
    def wood(u, v): a, z = a0 + u * turn, (v - 0.5) * L; q = radius(a, z) - 0.02; return (math.cos(a) * q, math.sin(a) * q, z)
    def shell(u, v): a, z = a0 + u * turn, (v - 0.5) * (L - 0.012); q = radius(a, z) + 0.016 * (1 - 2.6 * abs(n1(math.cos(a) * w * 26 + seed, math.sin(a) * w * 26, z * 4.5))); return (math.cos(a) * q, math.sin(a) * q, z)
    nu, nv = (44 if half else 84), 64; bark = kit.grid(shell, nu, nv, 0.018, skin); gone = []
    for k in range(nu * nv):
        a, z = a0 + (k % nu + 0.5) / nu * turn, ((k // nu + 0.5) / nv - 0.5) * L; near = min(L / 2 - z, L / 2 + z)
        if n1(math.cos(a) * 1.7 + seed * 3, math.sin(a) * 1.7, z * 2.4) + 0.25 * n1(a * 6, z * 14, seed) > 0.27 + min(0.16, near * 1.6) - 0.1: gone.append(k)
    bm = bmesh.new(); bm.from_mesh(bark.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[k] for k in gone], context="FACES"); bm.to_mesh(bark.data); bm.free(); out = [kit.grid(wood, nu, 24, 0.0, pale), bark]
    cracks = [(r.uniform(0, 6.28), r.uniform(0.045, 0.09), r.uniform(0.6, 1.0)) for _ in range(3 if w < 0.13 else 5)]
    for side in (1, -1):
        def face(u, v): a = a0 + (1 - u if side > 0 else u) * turn; q = (radius(a, side * L / 2) - 0.018) * v; return (math.cos(a) * q, math.sin(a) * q, side * (L / 2 - 0.004 + 0.006 * n1(math.cos(a) * v * 4, math.sin(a) * v * 4, seed)))
        end = kit.grid(face, 72, 10, 0.0, pale, name="end"); end.data.materials.append(dark)
        for f in end.data.polygons:
            u, v = (f.index % 72 + 0.5) / 72, (f.index // 72 + 0.5) / 10; a = a0 + (1 - u if side > 0 else u) * turn
            f.material_index = int(v < 0.12 or any(v < far and abs((a - c + math.pi) % 6.2832 - math.pi) * v * w < 0.0065 * (1.15 - v / far) + 0.0015 for c, _, far in cracks))
        out.append(end)
    if half: out.append(kit.grid(lambda u, v: ((2 * u - 1) * (w - 0.02), 0.012 * n1(u * 9, v * 2.2, seed) + 0.01 * n1(u * 26, v * 3, seed), (v - 0.5) * L), 40, 30, 0.0, pale))
    for q, a in enumerate(stubs):
        z = L * (0.18 - 0.33 * q); d = Vector((math.cos(a), math.sin(a), 0.35)).normalized(); g = w * 0.2; m = Matrix.Translation(d * (w - 0.03) + Vector((0, 0, z))) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        limb = kit.cyl(g, 0.13, seg=14, r2=g * 0.86, mat=skin); cap = kit.cyl(g * 0.74, 0.012, (0, 0, 0.123), seg=14, bevel=0.002, mat=pale); out += placed([limb, cap], m)
    return out


def stump(i):
    if i == 1: o = kit.ph_model("tree_stump_01"); kit.place(o, scale=(1.15, 1.15, 1.35)); cut(o, 0.44); tame(o, 0.55, 0.95); kit.weather(o, dust=0.15); return [o] + verge_of(o, 14, 0.32, 1)
    r = np.random.default_rng(8); g = 0.27; H = 0.62; lines = [([np.array([0.02 * z, 0.01 * z, z]) for z in np.linspace(-0.1, H, 9)], [g * (1 + 0.55 * math.exp(-max(z, 0) / 0.16)) for z in np.linspace(-0.1, H, 9)])]
    for q in range(9):
        a = q * 0.698 + r.normal(0, 0.25); L = r.uniform(0.35, 0.85); w = r.normal(0, 0.5); lines.append(([np.array([math.cos(a + w * u), math.sin(a + w * u), 0]) * (g * 0.6 + L * u) + [0, 0, 0.33 * (1 - u) ** 3 - 0.09 * u] for u in np.linspace(0, 1, 9)], [0.13 * (1 - u) ** 1.3 + 0.02 for u in np.linspace(0, 1, 9)]))
    for q in range(17): a = 2.2 + r.normal(0, 0.5); d = np.array([math.cos(a), math.sin(a), 0]) * r.uniform(0.12, 0.25); lines.append(([d + [0, 0, H - 0.12], d * 1.02 + [0, 0, H + 0.05], d * 1.02 + r.normal(0, 0.012, 3) + [0, 0, H + r.uniform(0.08, 0.34)]], [0.035, 0.022, 0.004]))
    wood = cut(tubes(lines, bark("bark_brown_02", (0.8, 0.76, 0.72), moss=0.2), "#8a7a62")); ring = kit.texture("rough_wood", scale=2.5, tint=(0.95, 0.85, 0.7)); kit.weather(ring, grime=0.45, dust=0.2); top = kit.cyl(g * 1.03, 0.05, (0.012, 0.006, H - 0.045), seg=34, bevel=0.012, mat=ring); kit.dent(top, 0.02, 7, 2, 2); return [wood, top] + verge_of(wood, 15, 0.34, 2)


def roots(i):
    r = np.random.default_rng(i * 29); R = (0.62, 0.95)[i - 1]; c = np.array([0, 0, R * 0.95]); face = unit(np.array([0.75, -0.6, 0.12])); lines = []
    a = unit(np.cross(face, [0, 0, 1])); b = np.cross(a, face)
    for q in range(20 + i * 6):
        az = q * 6.283 / (20 + i * 6) + r.normal(0, 0.15); d = a * math.cos(az) + b * math.sin(az); L = R * r.uniform(0.75, 1.45); p = c + face * r.uniform(-0.1, 0.12); v = d + face * r.uniform(0.0, 0.45); pts, rr = [p], [R * r.uniform(0.07, 0.15)]
        for j in range(11): v = unit(v + r.normal(0, 0.2, 3) + face * 0.03); p = p + v * L / 11; p[2] = max(p[2], 0.01); pts.append(p); rr.append(max(0.004, rr[0] * (1 - (j + 1) / 11.5) ** 0.8))
        lines.append((pts, rr))
        for _ in range(7): j = r.integers(3, 11); e = unit(pts[j] - pts[j - 1] + r.normal(0, 0.7, 3)); L2 = r.uniform(0.12, 0.4) * R; lines.append(([np.maximum(pts[j] + e * L2 * t + r.normal(0, 0.01, 3), [-9, -9, 0.005]) for t in np.linspace(0, 1, 5)], [0.007, 0.006, 0.005, 0.004, 0.003]))
    wood = tubes(lines, bark("bark_brown_02", (0.95, 0.86, 0.76), mud=0.15, grime=0.2), "#7d6c58"); clod = kit.texture("brown_mud_02", scale=0.9, tint=(1.45, 1.38, 1.28), bump=1.5); kit.weather(clod, dust=0.2, grime=0.2); soil = kit.ball(R * 0.92, mat=clod); kit.dent(soil, 0.16 * R, 4.5 / R, i, 2); rot = Vector(face).to_track_quat("Z", "Y").to_matrix().to_4x4()
    soil.data.transform(Matrix.Translation(Vector(c) - Vector(face) * 0.12 * R) @ rot @ Matrix.Diagonal((1, 1, 0.33, 1))); cut(soil); back = -face * [1, 1, 0]; back = unit(back); L = 1.1 * R
    trunk = tubes([([c - [0, 0, R * 0.15] + back * L * t + np.array([0, 0, -R * 0.3 * t]) for t in np.linspace(0, 1, 8)], list(np.linspace(R * 0.4, R * 0.3, 8)))], bark("bark_brown_02", (0.85, 0.8, 0.74), moss=0.15)); crumbs = kit.debris(40, R * 1.2, [clod], (0.02, 0.07), seed=i); return [wood, soil, trunk, crumbs]


def mushrooms(i):
    r = np.random.default_rng(i * 37); cap, stem = [(("#a08a68", "#b39b78", "#8a7250"), "#b0a48c"), (("#8d8578", "#a39a8b", "#6f675c"), "#a39c8d")][i - 1]; out = []; m = toned(ao=0.9)
    for q in range((15, 24)[i - 1]):
        a, d = r.uniform(0, 6.28), (0.2, 0.3)[i - 1] * math.sqrt(r.random()); b = np.array([math.cos(a) * d, math.sin(a) * d, 0]); h = r.uniform(0.07, 0.2) * (1.25 - d * 2); w = h * r.uniform(0.35, 0.6); t = unit(np.array([*r.normal(0, 0.18, 2), 1])); top = b + t * h
        out.append(([b, b + t * h * 0.5 + r.normal(0, 0.004, 3), top], [w * 0.2, w * 0.15, w * 0.17])); prof = [(1.0, -0.22), (1.03, -0.12), (0.92, 0.1), (0.66, 0.3), (0.3, 0.4), (0.03, 0.42)] if i == 1 else [(0.9, -0.45), (0.96, -0.2), (0.8, 0.15), (0.5, 0.42), (0.2, 0.55), (0.03, 0.57)]
        o = kit.lathe([(x * w * 0.62, z * w * 0.62) for x, z in prof], seg=16); o.data.materials.clear(); c = np.array(rgb(cap[r.integers(0, 3)])) * r.uniform(0.8, 1.1); at = o.data.attributes.new("tone", "FLOAT_COLOR", "POINT"); n = len(o.data.vertices); z = np.array([v.co.z for v in o.data.vertices]); f = np.clip(z / max(z.max(), 1e-4), 0, 1)[:, None]
        at.data.foreach_set("color", np.c_[c * (0.65 + 0.45 * f), np.ones(n)].astype("f").ravel()); o.data.materials.append(m); o.data.transform(Matrix.Translation(top) @ Vector(t).to_track_quat("Z", "Y").to_matrix().to_4x4()); out.append(o)
    lines = [q for q in out if isinstance(q, tuple)]; return [q for q in out if not isinstance(q, tuple)] + [tubes(lines, toned(ao=0.8), stem, stem), blades(30, (0, 0), 0.3, (0.05, 0.16), seed=i + 70, seg=4)]


def bone(p, q, w, r):
    """A long bone with its knuckles."""
    p, q = np.array(p, "f"), np.array(q, "f"); t = np.linspace(0, 1, 9); s = [1.0, 1.55, 1.15, 0.8, 0.72, 0.8, 1.1, 1.6, 1.0]; b = r.normal(0, 0.012, 3); return [p + (q - p) * k + b * math.sin(k * 3.14) for k in t], [w * k for k in s]


def skull(m, dark, at, turn, k=1.0):
    prof = [(0.02, 0.0), (0.05, 0.01), (0.06, 0.06), (0.052, 0.14), (0.06, 0.22), (0.085, 0.3), (0.105, 0.37), (0.10, 0.44), (0.07, 0.49), (0.02, 0.505)]; o = kit.lathe(prof, seg=24, mat=m); o.data.transform(Matrix.Diagonal((1.0, 0.72, 1, 1))); kit.dent(o, 0.012, 9, 3)
    horn = [([np.array([s * x, y, z]) for x, y, z in ((0.07, 0.02, 0.45), (0.14, 0.03, 0.47), (0.21, 0.02, 0.45), (0.26, -0.02, 0.39))], [0.026, 0.022, 0.015, 0.005]) for s in (-1, 1)]; parts = [o, tubes(horn, toned(ao=0.8), "#6a5f4d", "#6a5f4d")]
    parts += [kit.ball(0.034, (s * 0.075, 0.035, 0.335), (0.8, 0.8, 1.15), dark) for s in (-1, 1)] + [kit.ball(0.02, (s * 0.022, 0.04, 0.03), (0.7, 0.8, 1.8), dark) for s in (-1, 1)]
    place = Matrix.Translation((at[0], at[1], 0.06 * k)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(-83), 4, "X") @ Matrix.Rotation(math.radians(180), 4, "Z") @ Matrix.Scale(k, 4)
    for p in parts: p.data.transform(place)
    return parts


def bones(i):
    r = np.random.default_rng(i * 41); m = kit.texture("white_rough_plaster", scale=1.5, tint=(0.62, 0.57, 0.47)); kit.weather(m, grime=0.35, mud=0.3); w = toned(ao=0.9); kit.weather(w, grime=0.3); dark = kit.paint("socket", rgb("#2a251f"), vary=0); c = "#aba084"; lines = []
    if i == 1:
        for q in range(6): a, d = r.uniform(0, 6.28), r.uniform(0.3, 0.55); p = np.array([math.cos(a) * d, math.sin(a) * d, 0.02]); e = p + np.array([*r.normal(0, 0.13, 2), 0.0]); lines.append(bone(p, e, 0.012, r))
        return skull(m, dark, (0.05, 0.05), -35, 1.15) + [tubes(lines, w, c, c), blades(40, (-0.1, 0.18), 0.14, (0.1, 0.3), seed=5, seg=5)]
    if i == 2:
        spine = [np.array([x, 0.12 * math.sin(x * 2), 0.42 - 0.12 * x * x]) for x in np.linspace(-0.85, 0.85, 18)]
        for q, p in enumerate(spine):
            lines.append(([p + [-0.03, 0, 0], p, p + [0.03, 0, 0]], [0.026, 0.034, 0.026])); lines.append(([p, p + [0.01, 0, 0.09]], [0.014, 0.008]))
            if 2 <= q <= 14:
                for s in (-1, 1):
                    if r.random() < 0.14: continue
                    k = 1 - 0.5 * abs(q - 7) / 8; t = np.linspace(0, r.choice([0.55, 0.8, 1.0, 1.0]), 9); lines.append(([p + np.array([0.05 * u, s * 0.36 * k * math.sin(u * 2.7), -(p[2] - 0.0) * (1 - math.cos(u * 2.1)) / 1.5]) for u in t], list(np.linspace(0.014, 0.009, 9))))
        lines = [([np.array([a[0], a[1], max(a[2], 0.004)]) for a in p], q) for p, q in lines]; return [tubes(lines, w, c, c)] + skull(m, dark, (1.15, -0.1), 80, 1.0) + [blades(26, (x, y), 0.08, (0.12, 0.34), seed=int(x * 40) + 8, seg=5) for x, y in ((-0.6, 0.1), (-0.2, -0.1), (0.3, 0.05), (0.6, -0.12), (0, 0.25))]
    for q in range(13): a, d = r.uniform(0, 6.28), 0.5 * math.sqrt(r.random()); p = np.array([math.cos(a) * d, math.sin(a) * d, 0.02 + 0.03 * (q % 3)]); b = r.uniform(0, 6.28); L = r.uniform(0.12, 0.34); lines.append(bone(p, p + [math.cos(b) * L, math.sin(b) * L, 0.0], r.uniform(0.010, 0.02), r))
    for q in range(6): p = np.array([*r.normal(0, 0.25, 2), 0.02]); a = r.uniform(0, 6.28); lines.append(([p + np.array([math.cos(a + u) * 0.2, math.sin(a + u) * 0.2, 0]) for u in np.linspace(0, 1.6, 7)], [0.009] * 7))
    return [tubes(lines, w, c, c), blades(30, (0.2, 0.1), 0.2, (0.08, 0.22), seed=6, seg=5)]


def sticks(i):
    r = np.random.default_rng(i * 43); kinds = kit.ph_model("dry_branches_medium_01", join=False); out = []
    for q in range((3, 5, 4)[i - 1]): o = kit.copy(kinds[r.integers(0, 3)]); kit.place(o); out += shift([o], *r.normal(0, 0.22, 2), r.uniform(0, 360), r.uniform(0.6, 1.0))
    kit.drop(*kinds); tame(out, 0.7, 1.0); lines = [stalk(r, r.normal(0, 0.3, 2), 1, 0, 0.005) for _ in range(12)]; lines = [([p * [1, 1, 0.0] + d * p[2] * L + [0, 0, 0.012] + r.normal(0, 0.006, 3) for p in l], w) for (l, w), d, L in zip(lines, [np.array([math.cos(a), math.sin(a), 0]) for a in r.uniform(0, 6.28, 12)], r.uniform(0.15, 0.5, 12))]
    return out + [tubes(lines, toned(ao=0.7), "#6d5f4d")]


def pebbles(i):
    r = np.random.default_rng(i * 47); kinds = kit.ph_model("namaqualand_rocks_01", join=False) + kit.ph_model("namaqualand_stones_01", join=False); out = []
    for q in range((9, 16, 12)[i - 1]): o = kit.copy(kinds[r.integers(0, len(kinds))]); kit.place(o); d = (0.3, 0.5, 0.4)[i - 1]; out += shift([o], *r.normal(0, d, 2), r.uniform(0, 360), r.uniform(0.35, 1.15))
    kit.drop(*kinds); tame(out, 0.4, 0.8, (1.0, 0.97, 0.92)); kit.weather(out, dust=0.3); return out


def small():
    kit.reset(); s = kit.Sheet("art/props/nature", quality=84)
    def put(name, objs): s.still(name, objs); kit.drop(*objs)
    for i in range(1, len(BUSH) + 1): put(f"bush_dry_{i}", bush(i))
    for i in range(1, 9): put(f"grass_tuft_{i}", tuft(i))
    for i in range(1, 7): put(f"grass_patch_{i}", patch(i))
    for i in range(1, 5): put(f"reeds_{i}", reeds(i))
    for i in range(1, 10): put(f"weeds_{i}", weeds(i))
    for i, (h, _) in enumerate(ROCK, 1):
        more = {2: {"val": 1.2}, 3: {"moss": 0.1, "sink": 0.32, "mud": 0.25, "grime": 0.15, "val": 1.3, "chips": ((-75, 25, 0.62), (-20, 35, 0.6), (-130, 50, 0.72), (60, 60, 0.75))}, 4: {"sink": 0.28}, 5: {"sink": 0.28}, 6: {"sink": 0.34, "turn": 672, "val": 0.46, "squash": 0.68, "dust": 0.08, "mud": 0.45, "grime": 0.3, "chips": ((-100, 30, 0.6), (-40, 20, 0.66), (10, 50, 0.6), (-160, 45, 0.7), (-70, 75, 0.78))}, 7: {"sink": 0.3, "turn": 250, "squash": 0.8, "val": 0.55, "chips": ((-62, 18, 0.6), (-8, 30, 0.62), (-125, 35, 0.66), (-40, 66, 0.7))}, 8: {"tip": 82}}.get(i, {}); put(f"rock_{i}", scanned(ROCKS[i - 1], h, **{"sink": 0.15, "turn": i * 67, "val": 0.95, "seed": i, **more}))
    for i, (h, _) in enumerate(BOULDER, 1): put(f"boulder_{i}", scanned(BOULDERS[i - 1], h, 0.3, (20, 120, 60, 200)[i - 1], squash=0.84, sat=0.32, val=(1.0, 1.25, 1.05, 0.85)[i - 1], seed=i + 20, moss=0.12 if i == 3 else 0))
    for i in range(1, 5): put(f"log_{i}", logs(i))
    for i in (1, 2): put(f"stump_{i}", stump(i)); put(f"roots_{i}", roots(i)); put(f"mushrooms_{i}", mushrooms(i))
    for i in (1, 2, 3): put(f"bones_{i}", bones(i)); put(f"sticks_{i}", sticks(i)); put(f"pebbles_{i}", pebbles(i))
    s.save()


def thicket(i):
    r = np.random.default_rng(i * 53); leafy = i > 2; out = []; y = i % 2 == 0
    def at(u, v): return (v, u) if y else (u, v)
    for q, u in enumerate((-2.5, -1.7, -0.8, 0.1, 1.0, 1.8, 2.5)):
        h = r.uniform(2.4, 4.3); a, b = at(u + r.normal(0, 0.15), r.uniform(-0.6, 0.35))
        if leafy: out += shift(dry(int(r.choice([1, 2, 4])), h, seed=q + i * 10), a, b, r.uniform(0, 360))
        else: lines, _ = branches(300 + q + i * 10, h, h * 0.018, 0.25, leaders=4, fork=(0.25, 0.7), levels=3, dens=(3, 5, 8, 0), gnarl=(0.05, 0.13, 0.2, 0.2), rise=(0.12, 0.24, 0.1, 0)); out += shift([tubes(lines, bark("bark_willow", (1.6, 1.54, 1.46)), "#8d8273")], a, b)
    for q in range(13): a, b = at(-2.7 + q * 0.45 + r.normal(0, 0.1), r.uniform(-0.6, 0.8)); out += shift(bush(int(r.choice([2, 3, 4, 5] if leafy else [2, 3, 2, 4]))), a, b, r.uniform(0, 360), r.uniform(0.9, 1.35))
    for q in range(44): a, b = at(r.uniform(-3.0, 3.0), r.uniform(-0.7, 1.05)); out += shift(tuft(int(r.integers(1, 9)), q + i * 60, r.uniform(0.7, 1.0)), a, b)
    return out


def thickets():
    kit.reset(); s = kit.Sheet("art/props/nature_thickets", quality=82)
    for i in range(1, 5): o = thicket(i); s.still(f"thicket_{i}", o); kit.drop(*o)
    s.save()


if __name__ == "__main__":
    for job in kit.args() or ["trees", "thickets", "small"]: globals()[job]()

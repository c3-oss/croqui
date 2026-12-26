"""Creatures of ermo that grew: dogs, cattle, the stag, the tree, the cable, rats and crows.

tools/heavy blender -b --factory-startup -P forge/animals.py -- stray [bleached ...] [--draft] [--only walk,attack]
... -- stray --pick idle:0,charge:4 --zoom 3 --dirs 1,7   chosen frames, larger, into .build/animals/stray-big
Joints are turned in model space (metres, facing +X), and legs reach for their feet."""
import json, math, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, kit
import numpy as np
from mathutils import Vector

SRC = kit.SOURCES / "animals"
RB = "https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/Assets"
TAU = 2 * math.pi
rad = math.radians


def source(name, coat):
    """The folder of a Rocketbox animal, fetched when it is missing."""
    for part in (f"Export/{name}.fbx", f"Textures/{coat}_color.tga", f"Textures/{coat}_bump.tga"): kit.fetch(f"{RB}/Animals/{name}/{part}", SRC / name / part)
    return SRC / name


# ---------------------------------------------------------------- small mathematics

def axis_rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis], float)


def turn(pitch=0.0, yaw=0.0, roll=0.0):
    """Degrees. Pitch raises the nose, yaw goes to the left, roll drops the right side."""
    return axis_rot("z", rad(yaw)) @ axis_rot("y", -rad(pitch)) @ axis_rot("x", rad(roll))


def about(p, R, move=(0, 0, 0)):
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(p) - R @ p + np.asarray(move); return M


def between(a, b):
    """The shortest rotation from direction a to b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v = np.cross(a, b); c = float(a @ b)
    if c < -0.9999: return turn(180)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


def halfway(A, B, w):
    if w <= 0: return A
    if w >= 1: return B
    u, _, v = np.linalg.svd(A * (1 - w) + B * w); return u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v


def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def step(v, a, b): return smooth((v - a) / (b - a))
def bump(v, mid, half): return np.exp(-((v - mid) / half) ** 2)


def field(p, scale, seed=0.0):
    """Smooth noise for many points at once, about -1..1."""
    p = np.asarray(p) * scale; out = np.zeros(len(p)); r = np.random.default_rng(int(seed * 97) + 5)
    for k in range(10):
        d = r.normal(size=3); d *= r.uniform(0.6, 1.9) / np.linalg.norm(d); out += np.sin(p @ d * 2.2 + r.uniform(0, TAU))
    return out / 3.2


def keyed(keys, t):
    """keys: [(time, {name: value})]. Values missing in a key are held at 0. Eased between keys."""
    names = {n for _, k in keys for n in k}
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t <= b:
            w = float(smooth((t - a) / (b - a))); return {n: p.get(n, 0) * (1 - w) + q.get(n, 0) * w for n in names}
    return dict(keys[-1][1])


def plus(*poses):
    out = {}
    for p in poses:
        for k, v in p.items(): out[k] = out.get(k, 0) + v
    return out


# ---------------------------------------------------------------- bodies

class Part:
    """A mesh object that follows joints: rest points, and four joints with weights for each point."""
    def __init__(self, obj, rest, joints, weights, soft=None): self.obj, self.rest, self.j, self.w, self.soft, self.pieces = obj, rest, joints, weights, soft, None

    def pose(self, G, floor=None, warp=None):
        v = np.concatenate([self.rest, np.ones((len(self.rest), 1))], 1); out = np.zeros((len(v), 3))
        for k in range(self.j.shape[1]): out += np.einsum("nij,nj->ni", G[self.j[:, k]][:, :3, :], v) * self.w[:, k, None]
        if warp: out = warp(out, self)
        if floor is not None: out[:, 2] = np.where(out[:, 2] < floor, floor + (out[:, 2] - floor) * 0.06, out[:, 2])
        self.obj.data.vertices.foreach_set("co", out.astype("f").ravel()); self.obj.data.update()
        if self.soft is not None:
            n = np.zeros_like(out)
            for k in range(self.j.shape[1]): n += np.einsum("nij,nj->ni", G[self.j[:, k]][:, :3, :3], self.soft) * self.w[:, k, None]
            self.obj.data.normals_split_custom_set_from_vertices(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6))


def attribute(me, name, values, kind="FLOAT"):
    a = me.attributes.get(name) or me.attributes.new(name, kind, "POINT")
    a.data.foreach_set({"FLOAT": "value", "FLOAT_COLOR": "color", "FLOAT_VECTOR": "vector"}[kind], np.asarray(values, "f").ravel())


def points(me):
    co = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", co); return co.reshape(-1, 3).astype(float)


def triangles(me):
    me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, "i"); me.loop_triangles.foreach_get("vertices", t)
    l = np.empty(len(t), "i"); me.loop_triangles.foreach_get("loops", l); return t.reshape(-1, 3), l.reshape(-1, 3)


def normals(me):
    n = np.empty(len(me.vertices) * 3, "f"); me.vertex_normals.foreach_get("vector", n); return n.reshape(-1, 3).astype(float)


class Rig:
    """A Rocketbox skeleton and skin as plain arrays, facing +X."""

    def __init__(self, path, prefix, scale=1.0, detail=2):
        objs = kit.load(path); arm = next(o for o in objs if o.type == "ARMATURE"); mesh = max((o for o in objs if o.type == "MESH"), key=lambda o: len(o.data.vertices))
        spin = np.eye(4); spin[:3, :3] = axis_rot("z", math.pi / 2) * scale
        bones = list(arm.data.bones); A = spin @ np.array(arm.matrix_world)
        self.names = [b.name.replace(prefix + " ", "").lower() for b in bones]; self.id = {n: i for i, n in enumerate(self.names)}
        self.up = [bones.index(b.parent) if b.parent else -1 for b in bones]
        self.at = np.array([(A @ np.array([*b.head_local, 1]))[:3] for b in bones])
        M = spin @ np.array(mesh.matrix_world); mesh.modifiers.clear()
        if detail: s = mesh.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = detail
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        me = bpy.data.meshes.new_from_object(mesh.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        order = [self.id[g.name.replace(prefix + " ", "").lower()] for g in mesh.vertex_groups]
        rest = points(me) @ M[:3, :3].T + M[:3, 3]; j = np.zeros((len(rest), 4), int); w = np.zeros((len(rest), 4))
        for v in me.vertices:
            for k, g in enumerate(sorted(v.groups, key=lambda g: -g.weight)[:4]): j[v.index, k], w[v.index, k] = order[g.group], g.weight
        w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
        me.vertices.foreach_set("co", rest.astype("f").ravel()); me.shade_smooth(); me.update()
        skin = bpy.data.objects.new("skin", me); bpy.context.scene.collection.objects.link(skin)
        for o in objs: bpy.data.objects.remove(o)
        self.skin = Part(skin, rest, j, w); self.scale = scale

    def share(self, *names):
        """How much each point of the skin follows these joints."""
        ids = [i for i, n in enumerate(self.names) if any(n == q or (q.endswith("*") and n.startswith(q[:-1])) for q in names)]
        return (np.isin(self.skin.j, ids) * self.skin.w).sum(1)


class Beast(Rig):
    """Four legs that reach for the ground, and what grows on them."""

    def __init__(self, path, prefix, scale=1.0, detail=2):
        super().__init__(path, prefix, scale, detail); self.parts = [self.skin]; self.legs = {}
        self.trunk = self.share("pelvis", "spine", "spine1", "spine2") > 0.7
        for side in "lr":
            for name, chain, bend in ((side + "f", ("clavicle", "upperarm", "forearm", "hand", "finger0"), -1), (side + "h", (None, "thigh", "calf", "foot", "toe0"), 1)):
                self.legs[name] = ([c and self.id[f"{side} {c}"] for c in chain], bend)
        self.floor, self.dials, self.warp = 0.0, {}, None; self.tall = self.at[self.id["spine2"]][2] / scale

    @property
    def objects(self): return [p.obj for p in self.parts]

    def sculpt(self, fn):
        """fn(points, normals) -> points, at rest."""
        me = self.skin.obj.data; p = fn(self.skin.rest.copy(), normals(me)); self.skin.rest = p
        me.vertices.foreach_set("co", p.astype("f").ravel()); me.update()

    def attach(self, obj, joint):
        """Fixes a finished object to a joint."""
        if obj.type != "MESH": obj = kit.join([obj])
        p = points(obj.data); j = np.full((len(p), 1), self.id[joint]); kit.rest(obj)
        self.parts.append(Part(obj, p, j, np.ones((len(p), 1)))); return obj

    def fur(self, count, length, width, flow, mat, where=None, seed=1, lift=0.35, name="fur"):
        """Matted tufts. `flow(p, n)` gives directions, `length(p)` metres, `where(p)` a density 0..1."""
        me = self.skin.obj.data; tri, loops = triangles(me); p = self.skin.rest; r = np.random.default_rng(seed)
        a, b, c = p[tri[:, 0]], p[tri[:, 1]], p[tri[:, 2]]; area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        if where is not None: area = area * where((a + b + c) / 3)
        pick = r.choice(len(tri), count, p=area / area.sum()); u = r.random((count, 2)); u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u)
        bary = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1); t = tri[pick]
        root = np.einsum("nk,nki->ni", bary, p[t]); n = np.einsum("nk,nki->ni", bary, normals(me)[t]); n /= np.linalg.norm(n, axis=1, keepdims=True)
        uv = np.empty(len(me.loops) * 2, "f"); me.uv_layers[0].data.foreach_get("uv", uv); uv = np.einsum("nk,nki->ni", bary, uv.reshape(-1, 2)[loops[pick]])
        d = flow(root, n) + r.normal(size=(count, 3)) * 0.22; d -= n * np.einsum("ni,ni->n", d, n)[:, None] * 0.9; d /= np.linalg.norm(d, axis=1, keepdims=True)
        L = (length(root) * r.uniform(0.55, 1.35, count))[:, None]; side = np.cross(d, n) * (width * r.uniform(0.6, 1.5, count))[:, None]
        base = root - n * 0.004; mid = root + d * L * 0.55 + n * L * lift * 0.55; tip = root + d * L + n * L * lift * r.uniform(-0.3, 0.8, (count, 1)) - np.array([0, 0, 1]) * L * 0.12
        v = np.stack([base - side, base + side, mid - side * 0.6 + n * 0.002, mid + side * 0.6, tip], 1).reshape(-1, 3)
        k = np.arange(count)[:, None] * 5; faces = np.concatenate([np.concatenate([k, k + 1, k + 3], 1), np.concatenate([k, k + 3, k + 2], 1), np.concatenate([k + 2, k + 3, k + 4], 1)])
        obj = kit._mesh(name, v, faces, mat, 180); fm = obj.data; layer = fm.uv_layers.new(name=me.uv_layers[0].name)
        li = np.empty(len(fm.loops), "i"); fm.loops.foreach_get("vertex_index", li); layer.data.foreach_set("uv", uv[li // 5].astype("f").ravel())
        attribute(fm, "tip", np.tile([0.0, 0.0, 0.55, 0.55, 1.0], count)); kit.rest(obj)
        lead = t[np.arange(count), bary.argmax(1)]
        soft = n + r.normal(size=n.shape) * 0.16; fm.shade_smooth()
        self.parts.append(Part(obj, v, self.skin.j[lead].repeat(5, 0), self.skin.w[lead].repeat(5, 0), soft.repeat(5, 0))); return obj

    def grow(self, obj, roots, piece):
        """Fixes a mesh made of pieces to the skin, each piece where its root is."""
        near = np.array([np.linalg.norm(self.skin.rest - r, axis=1).argmin() for r in roots])[piece]; kit.rest(obj)
        self.parts.append(Part(obj, points(obj.data), self.skin.j[near], self.skin.w[near])); self.parts[-1].pieces = piece; return obj

    def band(self, at, axis, width, gap, mat, name="band"):
        """A strap around the skin at a place."""
        axis = np.array(axis) / np.linalg.norm(axis); u = np.array([0, 1.0, 0]); v = np.cross(axis, u); p = self.skin.rest - at; h = p @ axis
        a, d = np.arctan2(p @ v, p @ u), np.hypot(p @ u, p @ v); on = (np.abs(h) < width * 1.3) & (d < 0.3 * self.scale); N = 40; ring = []
        for k in range(N):
            near = on & (np.abs((a - k * TAU / N + math.pi) % TAU - math.pi) < 0.3); ring.append(np.percentile(d[near], 70) if near.any() else 0.05)
        ring = (np.roll(ring, 1) + ring + np.roll(ring, -1)) / 3 + gap; prof = [(-0.5, 0), (-0.5, 0.005), (0.5, 0.005), (0.5, 0)]
        P = [at + axis * width * x + (u * math.cos(k * TAU / N) + v * math.sin(k * TAU / N)) * (ring[k] + y) for k in range(N) for x, y in prof]
        obj = kit._mesh(name, P, [(k * 4 + i, k * 4 + i + 1, (k + 1) % N * 4 + i + 1, (k + 1) % N * 4 + i) for k in range(N) for i in range(3)], mat, 40)
        roots = np.array(P); self.grow(obj, roots, np.arange(len(P))); self.parts[-1].pieces = None
        return lambda deg: (at + (u * math.cos(rad(deg)) + v * math.sin(rad(deg))) * (np.interp(deg % 360, np.arange(N + 1) * 360 / N, [*ring, ring[0]]) + 0.004), u * math.cos(rad(deg)) + v * math.sin(rad(deg)))

    def centre(self, joint):
        w = self.share(joint); c = (self.skin.rest * w[:, None]).sum(0) / max(w.sum(), 1e-6)
        if w.sum() < 0.01: c = self.at[self.id["head"]]
        print("place of", joint, c.round(3), "weight", round(float(w.sum()), 2)); return c

    def dial(self, mat, name, value=0.0):
        """A number that the pose sets for every picture."""
        n = mat.node_tree.nodes.new("ShaderNodeValue"); n.outputs[0].default_value = value; self.dials.setdefault(name, []).append((n, value)); return n.outputs[0]

    # Pose names: x y z pitch yaw roll of the body; s1 s2 pitch and s1y s2y yaw of the back; n0 n1 n2 h pitch, ny hy yaw, hr roll;
    # jaw ear; t0..t4 pitch and ty yaw of the tail; for each leg lf rf lh rh: x y z of the foot, m and k pitch of shank and foot;
    # `loose` 0..1 ties the feet to the body instead of the ground.
    def solve(self, q):
        g = lambda n: float(q.get(n, 0.0)); G = np.zeros((len(self.names), 4, 4)); s = self.scale
        hip, chest = self.at[self.id["spine"]], self.at[self.id["spine2"]]; mid = (hip + chest) / 2
        root = about(mid, turn(g("pitch"), g("yaw"), g("roll")), (g("x") * s, g("y") * s, g("z") * s))
        local = {"spine1": turn(g("s1"), g("s1y")), "spine2": turn(g("s2"), g("s2y")), "neck": turn(g("n0"), g("ny") * 0.4), "neck1": turn(g("n1"), g("ny") * 0.3),
                 "neck2": turn(g("n2"), g("ny") * 0.3), "head": turn(g("h"), g("hy"), g("hr")), "xtra mouth": turn(-g("jaw")), "ear l": turn(g("ear"), g("ear") * 0.4), "ear r": turn(g("ear"), -g("ear") * 0.4)}
        for i in range(5): local["tail" + (str(i) if i else "")] = turn(g(f"t{i}"), g("ty") * (0.6 + 0.3 * i))
        done = {i for c, _ in self.legs.values() for i in c if i is not None}
        for i, n in enumerate(self.names):
            up = root if self.up[i] < 0 else G[self.up[i]]
            if i not in done: G[i] = up @ about(self.at[i], local[n]) if n in local else up
            elif i in [c[0] for c, _ in self.legs.values()]: leg = next(k for k, (c, _) in self.legs.items() if c[0] == i); G[i] = up @ about(self.at[i], turn(g(leg + "x") * 26 / self.tall + g(leg + "s")))
            if i in [c[-1] for c, _ in self.legs.values()]: self._leg(G, i, g)
            elif i in done: G[i] = up if G[i, 3, 3] == 0 else G[i]
            if self.up[i] in done and i not in done: G[i] = G[self.up[i]]
        return G

    def _leg(self, G, last, g):
        name, (c, bend) = next((k, v) for k, v in self.legs.items() if v[0][-1] == last); _, a, b, m, f = c; s = self.scale; at = self.at
        hold = G[c[0]] if c[0] is not None else G[self.up[a]]; body = G[self.id["spine2" if bend < 0 else "spine"]]; B = body[:3, :3]; loose = g("loose") + g(name + "l")
        goal = at[f] + np.array([g(name + "x"), g(name + "y"), g(name + "z")]) * s; inside = body[:3, :3] @ goal + body[:3, 3]
        foot = goal * (1 - loose) + inside * loose; shank = turn(g(name + "m")) @ (at[f] - at[m]); W = halfway(np.eye(3), B, loose); shank = W @ shank
        top = hold[:3, :3] @ at[a] + hold[:3, 3]; ankle = foot - shank
        l1, l2 = np.linalg.norm(at[b] - at[a]), np.linalg.norm(at[m] - at[b]); d = ankle - top; dist = np.linalg.norm(d)
        reach = min(dist, (l1 + l2) * 0.995); reach = max(reach, abs(l1 - l2) * 1.05)
        if dist > reach: ankle = top + d / dist * reach; foot = ankle + shank
        e = d / dist; pole = B @ np.array([bend, 0, 0.0]); pole = pole - e * (pole @ e); pole /= np.linalg.norm(pole)
        h = (l1 * l1 - l2 * l2 + reach * reach) / (2 * reach); knee = top + e * h + pole * math.sqrt(max(l1 * l1 - h * h, 0))
        def put(i, here, R): G[i] = np.eye(4); G[i][:3, :3] = R; G[i][:3, 3] = here - R @ at[i]
        put(a, top, between(B @ (at[b] - at[a]), knee - top) @ B); put(b, knee, between(B @ (at[m] - at[b]), ankle - knee) @ B)
        put(m, ankle, between(B @ (at[f] - at[m]), shank) @ B); put(f, foot, W @ turn(g(name + "k")))

    def pose(self, q, t=0.0):
        G = self.solve(q); sink = q.get("settle", 0)
        if sink:
            z = (G[self.skin.j[:, 0]][:, 2, :3] * self.skin.rest).sum(1) + G[self.skin.j[:, 0]][:, 2, 3]; G[:, 2, 3] -= sink * (np.percentile(z[self.trunk], 2) + 0.02 * self.tall * self.scale)
        for name, nodes in self.dials.items():
            for n, v in nodes: n.outputs[0].default_value = q.get(name, v)
        for p in self.parts: p.pose(G, self.floor, self.warp and (lambda v, p: self.warp(v, p, q, t)))


# ---------------------------------------------------------------- gaits

def foot(t, duty, stride, lift, fold, reach=14, push=-32, name="lf"):
    """One foot at phase t of the cycle: on the ground for `duty`, then swung forward."""
    t %= 1
    if t < duty: s = t / duty; return {name + "x": stride * (0.5 - s), name + "m": reach + (push - reach) * s ** 1.6, name + "k": -18 * step(s, 0.7, 1.0)}
    s = (t - duty) / (1 - duty); e = smooth(s)
    m = push + (fold - push) * smooth(s / 0.4) if s < 0.4 else fold + (reach - fold) * smooth((s - 0.4) / 0.6)
    return {name + "x": stride * (e - 0.5), name + "z": lift * math.sin(math.pi * s ** 0.85), name + "m": m, name + "k": (-18 - 42 * math.sin(math.pi * min(1, s * 1.3))) if s < 0.77 else 0}


def gait(t, phases, duty, stride, lift, fold=(-85, -45), reach=(12, 10), push=(-34, -26)):
    out = {}
    for leg, ph in zip(("lh", "lf", "rh", "rf"), phases):
        i = 0 if leg[1] == "f" else 1; out |= foot(t + ph, duty, stride, lift, fold[i], reach[i], push[i], leg)
    return out


# ---------------------------------------------------------------- surfaces

def hide(name, color, height=None, tint=(1, 1, 1), sat=1.0, gain=1.0, bump=0.6):
    """A photographed coat. Reads the attributes `shade` (hollows), `tip` (tufts) and lets others mix on top."""
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    p, t = kit.principled(m), kit.Tree(m)
    def img(path, data=False):
        n = t.t.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(path), check_existing=True)
        if data: n.image.colorspace_settings.name = "Non-Color"
        return n.outputs[0]
    c = t.node("HueSaturation", Saturation=sat, Value=gain, Color=img(color)); c = t.mix(1.0, c, (*tint, 1), "MULTIPLY")
    shade = t.node("Attribute", 2, {"attribute_name": "shade"}); tip = t.node("Attribute", 2, {"attribute_name": "tip"})
    k = t.mul(t.math("SUBTRACT", 1.0, shade), t.math("ADD", 0.72, t.mul(tip, 0.65)))
    t.put(p.inputs["Base Color"], t.mix(1.0, c, t.node("CombineColor", _0=k, _1=k, _2=k), "MULTIPLY"))
    if height: t.put(p.inputs["Normal"], t.node("Bump", Strength=bump, Distance=0.012, Height=img(height, True)))
    return m


def over(mat, fn):
    """fn(tree, colour, rest position) -> colour."""
    t = kit.Tree(mat); p = kit.principled(mat); s = p.inputs["Base Color"]; t.put(s, fn(t, t.source(s), t.node("Attribute", 1, {"attribute_name": "rest"})))


# ---------------------------------------------------------------- dogs

def dog_flow(p, n):
    """Back along the body, down on neck, chest and legs."""
    low = step(p[:, 2], 0.44, 0.30)[:, None]; d = np.array([-1.0, 0, -0.35]) * (1 - low) + np.array([-0.25, 0, -1.0]) * low
    return d + np.stack([0 * p[:, 0], np.sign(p[:, 1]) * 0.15, 0 * p[:, 0]], 1)


def starve(b, waist=0.42, ribs=0.13, spine=0.026, gap=0.080, legs=0.84, dark=0.9):
    """Thins a body. Lengths are shares of the height of the withers; the right side is the one that shows."""
    H = np.percentile(b.skin.rest[b.trunk][:, 2], 99) / 1.05; hip, chest = b.at[b.id["spine"]][0], b.at[b.id["spine2"]][0]; torso = b.share("spine", "spine1", "spine2", "pelvis")
    p, n = b.skin.rest.copy(), normals(b.skin.obj.data); shade = np.zeros(len(p)); u = (p[:, 0] - hip) / (chest - hip); y, z = p[:, 1] / H, p[:, 2] / H
    loin = bump(u, 0.22, 0.42) * torso; p[:, 1] *= 1 - waist * loin; p[:, 2] += H * loin * waist * 0.36 * step(z, 0.95, 0.55)
    side = np.abs(n[:, 1]) * torso * step(u, 0.22, 0.5) * step(u, 1.55, 1.2) * step(z, 0.48, 0.60) * step(z, 1.03, 0.90)
    wave = np.sin((p[:, 0] / H + 0.35 * (1 - z)) * TAU / gap); p += n * (side * wave * ribs * gap)[:, None] * H; shade += side * (0.5 - 0.5 * wave) * dark
    ridge = torso * bump(y, 0, 0.035) * step(z, 0.9, 1.0); p[:, 2] += H * ridge * spine * (0.8 + 0.6 * np.sin(p[:, 0] / H * TAU / 0.085))
    under = torso * bump(np.abs(y), 0.10, 0.05) * step(z, 0.86, 0.98); shade += under * 0.35; p[:, 2] -= H * under * spine * 0.9
    hips = bump(u, -0.12, 0.13) * bump(np.abs(y), 0.105, 0.045) * step(z, 0.8, 0.95) * torso; p[:, 2] += hips * H * spine * 2.2
    blade = bump(u, 1.35, 0.16) * bump(np.abs(y), 0.09, 0.05) * step(z, 0.85, 1.0); p[:, 2] += blade * H * spine * 1.8; shade += loin * 0.25
    for l in "lr":
        for c in (("upperarm", "forearm"), ("forearm", "hand"), ("hand", "finger0"), ("calf", "foot"), ("foot", "toe0")):
            i, j = b.id[f"{l} {c[0]}"], b.id[f"{l} {c[1]}"]; w = b.share(f"{l} {c[0]}") * (0.5 if c[0] == "upperarm" else 1); d = b.at[j] - b.at[i]
            k = np.clip(((p - b.at[i]) @ d) / (d @ d), 0, 1); near = b.at[i] + k[:, None] * d; p += (near - p) * (w * (1 - legs))[:, None]
    b.sculpt(lambda *_: p); attribute(b.skin.obj.data, "shade", np.clip(shade, 0, 0.85)); b.shade = shade; return b


def spot(b, u, v):
    """The place and normal on the skin where the texture has (u, v)."""
    me = b.skin.obj.data; tri, loops = triangles(me); uv = np.empty(len(me.loops) * 2, "f"); me.uv_layers.active.data.foreach_get("uv", uv)
    q = uv.reshape(-1, 2)[loops].astype(float); e1, e2, p = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0], [u, v] - q[:, 0]; area = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; area = np.where(np.abs(area) < 1e-12, 1e-12, area)
    b1 = (p[:, 0] * e2[:, 1] - p[:, 1] * e2[:, 0]) / area; b2 = (e1[:, 0] * p[:, 1] - e1[:, 1] * p[:, 0]) / area; w = np.stack([1 - b1 - b2, b1, b2], 1); i = w.min(1).argmax(); c = b.skin.rest[tri[i]]; n = np.cross(c[1] - c[0], c[2] - c[0]); print("spot", (u, v), "inside by", round(float(w[i].min()), 3), (w[i] @ c).round(3)); return w[i] @ c, n / np.linalg.norm(n)


def eyes(b, r, mat, sink=0.0, at=None):
    if at:
        for v in (at[1], 1 - at[1]): c, n = spot(b, at[0], v); b.attach(kit.ball(r, tuple(c - n * sink), mat=mat), "head")
        return
    for y in (1, -1): c = b.centre("xtra eye " + ("l" if y > 0 else "r")); b.attach(kit.ball(r, tuple(c - np.array([sink, 0, 0])), mat=mat), "head")


STALK = {"z": -0.035, "n0": -22, "n1": -10, "n2": 4, "h": 14, "ear": 28, "t0": -18, "t1": 14, "t2": 8, "s2": -4}


def dog_moves(style=STALK, stride=1.0, calm=0.9, hunt=5.2, ground=1.0, power=1.0):
    base = dict(style)
    def idle(t):
        w = math.sin(TAU * t); v = math.sin(TAU * 2 * t)
        return plus(base, {"z": 0.004 * v, "s1": 1.2 * v, "n0": 2.5 * v, "ny": 16 * math.sin(TAU * t + 0.6), "hy": 14 * w, "h": -3 * v, "ear": 18 * bump(t, 0.62, 0.06), "ty": 7 * w, "y": 0.012 * w, "roll": 1.6 * w, "jaw": 7 + 3 * v,
                           "lfx": 0.05, "rfx": -0.03, "lhx": -0.05, "rhx": 0.04})
    W, R = 0.40 * stride, 0.64 * stride
    def walk(t):
        a = TAU * t; return plus(base, gait(t, (0.0, 0.75, 0.5, 0.25), 0.62, W, 0.075), {"z": 0.008 * math.cos(2 * a), "roll": 2.5 * math.sin(a), "s1y": 4 * math.sin(a), "s2y": -4 * math.sin(a), "n0": 3 * math.cos(2 * a + 1), "h": -2 * math.cos(2 * a + 1), "ty": 9 * math.sin(a), "jaw": 9})
    def run(t):
        a = TAU * t; bend = math.cos(a - 0.35)
        legs = gait(t, (0.0, 0.50, 0.90, 0.40), 0.30, R, 0.13, (-110, -70), (20, 22), (-48, -44))
        for k in ("lhx", "rhx"): legs[k] += 0.10
        for k in ("lfx", "rfx"): legs[k] += 0.05
        return plus(legs, {"z": 0.01 + 0.035 * math.cos(2 * a - 2.6), "pitch": 7 * math.sin(a - 0.5), "s1": -13 * bend, "s2": -9 * bend, "n0": -14 + 10 * bend, "n1": -6, "h": 12 - 5 * bend, "ear": 45, "t0": 28 - 14 * bend, "t1": 22, "t2": 12, "jaw": 20, "ty": 5 * math.sin(a)})
    crouch = {"x": -0.20 * power, "z": -0.15, "pitch": -10, "n0": -8, "n1": -16, "n2": -2, "h": 28, "ear": 70, "jaw": 22, "s1": -11, "s2": 5, "t0": 34, "t1": 26, "lfx": 0.05, "rfx": 0.10, "lhx": 0.08, "rhx": 0.0}
    leap = {"x": 0.36 * power, "z": 0.07, "pitch": 9, "s1": 8, "s2": 5, "n0": -9, "n1": -7, "h": 14, "jaw": 54, "ear": 74, "t0": 38, "t1": 18, "lfx": 0.60, "rfx": 0.48, "lfz": 0.24, "rfz": 0.16, "lfm": 48, "rfm": 40, "lhx": -0.06, "rhx": -0.10, "lhm": -46, "rhm": -46, "lhk": -30, "rhk": -30}
    snap = {"x": 0.44 * power, "z": -0.02, "pitch": -5, "s1": 2, "n0": -16, "n1": -10, "h": 10, "jaw": 4, "ear": 70, "hr": 26, "hy": 16, "t0": 25, "t1": 20, "lfx": 0.52, "rfx": 0.44, "lfm": 10, "rfm": 6, "lhx": 0.16, "rhx": 0.08, "lhz": 0.05, "lhm": -30, "rhm": -24}
    shake = plus(snap, {"hr": -50, "hy": -36, "x": -0.06, "ny": -18, "z": -0.03})
    attack = [(0, base | {"jaw": 8}), (0.26, crouch), (0.36, plus(crouch, {"x": -0.03, "z": -0.02, "h": 4, "jaw": 12})), (0.46, leap), (0.56, snap), (0.68, shake), (0.80, plus(snap, {"x": -0.14, "hy": -10})), (1.0, base | {"jaw": 8, "x": 0.06})]
    flinch = {"x": -0.14, "z": -0.09, "y": 0.05, "roll": -12, "pitch": 5, "s1y": 13, "s2y": 14, "ny": 42, "hy": 26, "n0": -10, "h": -16, "jaw": 34, "ear": 70, "t0": -40, "t1": -20, "lfx": 0.10, "rfz": 0.07, "rfm": -50, "lhx": -0.02, "rhx": 0.05}
    hit = [(0, flinch), (0.5, plus({k: v * 0.5 for k, v in flinch.items()}, {k: v * 0.5 for k, v in base.items()}, {"ny": -14})), (1.0, base)]
    load = {"x": -0.17 * power, "z": -0.19, "pitch": -6, "s1": -10, "s2": 9, "n0": -26, "n1": -14, "n2": -2, "h": 40, "ear": 74, "jaw": 22, "t0": 4, "t1": 8, "lfx": 0.10, "rfx": 0.02, "lfy": 0.03, "rfy": -0.03, "lhx": 0.13, "rhx": 0.05, "lhm": 24, "rhm": 22}
    air = {"x": 0.10, "z": 0.15, "pitch": 8, "s1": 9, "s2": 7, "n0": -12, "n1": -9, "h": 18, "jaw": 62, "ear": 76, "t0": 30, "t1": 8, "lfx": 0.52, "rfx": 0.42, "lfz": 0.48, "rfz": 0.38, "lfm": 78, "rfm": 66, "lhx": -0.36, "rhx": -0.44, "lhz": 0.15, "rhz": 0.10, "lhm": -66, "rhm": -62, "lhk": -55, "rhk": -55}
    drop = {"x": 0.08, "z": 0.07, "pitch": -7, "s1": -4, "s2": -3, "n0": -14, "n1": -8, "h": 14, "jaw": 34, "ear": 74, "t0": 34, "t1": 14, "lfx": 0.36, "rfx": 0.26, "lfz": 0.06, "rfz": 0.02, "lfm": 30, "rfm": 24, "lhx": -0.12, "rhx": -0.20, "lhz": 0.24, "rhz": 0.18, "lhm": -72, "rhm": -66, "lhk": -50, "rhk": -50}
    land = {"x": 0.08, "z": -0.12, "pitch": -8, "s1": -13, "s2": -6, "n0": -20, "n1": -10, "h": 22, "jaw": 14, "ear": 70, "hr": 16, "t0": 30, "t1": 16, "lfx": 0.20, "rfx": 0.10, "lfm": 6, "rfm": 0, "lhx": 0.27, "rhx": 0.18, "lhm": 8, "rhm": 4}
    charge = [(0, plus(base, {"z": -0.04, "ear": 20})), (0.15, plus({k: v * 0.75 for k, v in load.items()}, {"z": -0.01})), (0.30, load), (0.43, plus(load, {"x": -0.03, "z": -0.02, "h": 3, "jaw": 8})), (0.57, air), (0.72, drop), (0.86, land), (1.0, base | {"jaw": 10})]
    def growl(t):
        in_ = float(smooth(min(1, t / 0.22) * (1 - max(0, t - 0.86) / 0.14 * 0.6))); shake = (1, -1, 0.6, -0.8, 1, -0.5)[round(t * 5) % 6]
        low = {"z": -0.075, "x": -0.03, "pitch": -3, "s1": -5, "s2": 8, "n0": -27, "n1": -13, "n2": -3, "h": 37, "ear": 76, "jaw": 19 + 5 * shake, "t0": 30, "t1": 10, "t2": -6, "lfx": 0.10, "rfx": 0.03, "lfy": 0.045, "rfy": -0.045, "lhx": 0.02, "rhx": -0.05, "lhy": 0.02, "rhy": -0.02, "hr": 3 * shake, "hy": 4 * shake, "y": 0.004 * shake}
        return plus({k: v * (1 - in_) for k, v in base.items()}, {k: v * in_ for k, v in low.items()})
    buckle = {"x": 0.03, "z": -0.20, "roll": 16, "pitch": -11, "n0": -14, "n1": -18, "h": -14, "jaw": 24, "ear": 50, "lfx": 0.07, "rfx": -0.12, "rfm": -70, "lfm": 30, "lhx": 0.10, "rhx": 0.0, "t0": -20}
    fall = {"x": 0.04, "y": -0.10, "z": -0.33, "roll": 60, "pitch": -4, "n0": -6, "n1": -4, "h": -6, "jaw": 22, "ny": -10, "loose": 0.9, "lfx": 0.10, "rfx": 0.04, "lfz": 0.04, "rfz": 0.05, "lhx": 0.06, "rhx": 0.0, "lfm": -20, "rfm": -36, "lhm": -14, "rhm": -20, "ear": 40, "settle": 0.5}
    body = {"x": 0.04, "y": -0.16, "z": -0.425, "roll": 88, "s1": -5, "s2": -4, "n0": 10, "n1": 8, "n2": 0, "h": 6, "jaw": 17, "ny": -15, "hy": -6, "hr": 3, "loose": 1.0, "lfx": 0.13, "rfx": 0.20, "lfz": 0.03, "rfz": 0.05, "lfy": -0.07, "rfy": 0.03, "lhy": -0.08, "rhy": 0.02, "lhx": 0.10, "rhx": -0.02, "lfm": -34, "rfm": -18, "lhm": -12, "rhm": -26, "lfk": -30, "rfk": -30, "t0": -12, "t1": 16, "t2": 20, "ear": 30, "settle": 1}
    die = [(0, plus(flinch, {"ny": -20})), (0.28, buckle), (0.55, fall), (0.74, plus(body, {"n0": 9, "lfz": 0.06, "lhz": 0.05})), (0.86, body), (1.0, body)]
    m1, m2 = W * ground / 0.62, R * ground / 0.30
    return {"idle": (idle, 8, 6, True), "walk": (walk, 10, 10 * calm / m1, True, m1), "run": (run, 8, 8 * hunt / m2, True, m2), "attack": (attack, 11, 13, False), "hit": (hit, 3, 12, False), "die": (die, 9, 12, False), "charge": (charge, 8, 12, False, {"hit": 0.5}), "growl": (growl, 6, 8, False, {"hit": 0.85})}


def cut_ear(b, joint, keep, seed):
    """Tears the end of an ear off along a ragged line."""
    p = b.skin.rest.copy(); w = b.share(joint) > 0.45; e = p[w]; h = e[:, 2] - e[:, 2].min(); top = h.max() * keep + field(e, 60, seed) * 0.010; e[:, 2] = e[:, 2].min() + np.minimum(h, top); e[:, 0] -= np.maximum(h - top, 0) * 0.15
    p[w] = e; b.sculpt(lambda *_: p)


def fangs(b, z, tooth, tongue):
    """Teeth on both jaws, wide enough to show beside a closed mouth."""
    jaw = b.skin.rest[b.share("xtra mouth") > 0.6]; tip = jaw[:, 0].max(); up, low = [], []
    for back, L in ((0.018, 0.034), (0.034, 0.013), (0.046, 0.014), (0.058, 0.015), (0.070, 0.013)):
        near = jaw[np.abs(jaw[:, 0] - tip + back * z) < 0.010 * z]; y, h = np.abs(near[:, 1]).max(), near[:, 2].max()
        for s in (1, -1):
            for out, e, at, r in ((up, -1, 0.010, 1.0), (low, 1, 0.0, 0.8)): a = np.array([tip - (back - at) * z, s * (y + (0.003 if e < 0 else -0.001) * z), h + (0.006 if e < 0 else -0.004) * z]); out.append(tube([a, a + np.array([0.002, 0, e * L * 0.55 * r]) * z, a + np.array([-0.004, 0, e * L * r]) * z], np.array([0.0062, 0.0046, 0.0008]) * z * (1.0 if L > 0.02 else 0.85), tooth, 6))
    b.attach(kit.join(up), "head"); b.attach(kit.join(low), "xtra mouth"); c = jaw.mean(0); b.attach(kit.ball(0.012 * z, (c[0] + 0.004 * z, 0, jaw[:, 2].max() - 0.004 * z), (2.6, 1.0, 0.35), tongue), "xtra mouth")


# What sets one stray apart: size, tint, saturation, brightness, grey over black, bald places (x y z r), wound, fur, ears, tail
STRAYS = {
    "": dict(scale=1.18, mask=0.92, tint=(1.0, 0.93, 0.84), sat=0.75, gain=0.80, grey=(0.056, 0.044, 0.032), saddle=0.95, over=0.80, bald=[(-0.05, -0.12, 0.50, 0.075), (0.30, -0.12, 0.50, 0.06), (-0.27, -0.10, 0.45, 0.06), (0.10, 0.10, 0.56, 0.08)], wound=(0.10, -0.13, 0.50, 0.050), hair=1.0, tufts=4600, ears=(None, 0.45), eye=0.85, collar=True),
    "_b": dict(scale=1.27, mask=0.80, tint=(1.0, 0.96, 0.90), sat=0.35, gain=0.80, grey=(0.066, 0.058, 0.049), saddle=0.80, over=0.90, bald=[(0.16, -0.12, 0.48, 0.08), (-0.30, -0.09, 0.36, 0.07), (-0.16, -0.09, 0.58, 0.055), (0.36, -0.08, 0.66, 0.05)], wound=(-0.10, -0.11, 0.47, 0.060), hair=1.30, tufts=5000, ears=(0.62, None), eye=0.85, collar=False),
    "_c": dict(scale=1.09, mask=0.75, tint=(1.0, 0.86, 0.66), sat=0.80, gain=0.90, grey=(0.100, 0.062, 0.032), saddle=0.45, over=0.90, bald=[(0.02, -0.12, 0.46, 0.11), (-0.24, -0.1, 0.52, 0.09), (0.34, -0.1, 0.42, 0.08), (-0.46, 0, 0.24, 0.16)], wound=(0.27, -0.13, 0.46, 0.045), hair=0.6, tufts=3000, ears=(0.5, 0.75), eye=0.85, collar=True)}


def stray(kind=""):
    k = STRAYS[kind]; z = k["scale"]; b = starve(Beast(source("Dog_GermanShepard_01", "shepherd_dog") / "Export/Dog_GermanShepard_01.fbx", "dog", z))
    for side, keep in zip("lr", k["ears"]):
        if keep: cut_ear(b, f"ear {side}", keep, 3)
    d = SRC / "Dog_GermanShepard_01/Textures"; coat = hide("coat", d / "shepherd_dog_color.tga", d / "shepherd_dog_bump.tga", k["tint"], k["sat"], k["gain"])
    # Heavy in front: neck, shoulders and jaws carry more than the starved rest.
    p = b.skin.rest.copy(); q = p / z; front = bump(q[:, 0], 0.27, 0.16) * (1 - b.share("head", "xtra*", "ear*")) * step(q[:, 2], 0.30, 0.46); p[:, 1] *= 1 + 0.30 * front; p[:, 2] += 0.055 * z * front * step(q[:, 2], 0.52, 0.66)
    head = b.share("head", "xtra*", "ear*"); c = b.at[b.id["head"]]; p += (p - c) * (head * 0.10)[:, None] * [1, 1.8, 1]; b.sculpt(lambda *_: p)
    b.skin.obj.data.materials.clear(); b.skin.obj.data.materials.append(coat); kit.rest(b.skin.obj)
    spots = [(np.array(c[:3]) * z, c[3] * z) for c in k["bald"]]
    def bare(p): return np.clip(sum(step(np.linalg.norm(p - c, axis=1) + field(p, 26, 2) * r * 0.28, r * 1.15, r * 0.7) for c, r in spots), 0, 1)
    def where(p):
        q = p / z; head = step(q[:, 0], 0.44, 0.52) * step(q[:, 2], 0.60, 0.66); feet = step(q[:, 2], 0.24, 0.12); flank = bump(q[:, 0], 0.08, 0.17) * step(np.abs(q[:, 1]), 0.05, 0.09) * bump(q[:, 2], 0.46, 0.10)
        return np.clip((1 - 0.94 * head) * (1 - 0.9 * feet) * (1 - 0.88 * flank) * (1 - 0.97 * bare(p)), 0, 1) + 1e-4
    def length(p):
        q = p / z; ruff = bump(q[:, 0], 0.36, 0.12) * step(q[:, 2], 0.42, 0.55); belly = step(q[:, 2], 0.42, 0.34) * bump(q[:, 0], 0.05, 0.25); tail = step(q[:, 0], -0.34, -0.42) * step(q[:, 2], 0.10, 0.2); top = bump(q[:, 1], 0, 0.05) * step(q[:, 2], 0.55, 0.62)
        return (0.024 + 0.040 * ruff + 0.026 * belly + 0.040 * tail + 0.026 * top) * k["hair"] * z * (1 + 0.65 * field(p, 14, 7))
    b.fur(k["tufts"], length, 0.0070, dog_flow, coat, where)
    ridge = lambda p: bump(p[:, 1] / z, 0, 0.035) * step(p[:, 2] / z, 0.55, 0.62) * step(p[:, 0] / z, -0.30, -0.05) * step(p[:, 0] / z, 0.52, 0.42) + 1e-5
    b.fur(900, lambda p: z * (0.045 + 0.055 * bump(p[:, 0] / z, 0.30, 0.17)), 0.0085, lambda p, n: np.tile([-1.0, 0, 0.55], (len(p), 1)), coat, ridge, 5, 1.1, "hackles")
    def worn(t, c, at):
        lum = t.node("RGBToBW", _0=c); n = t.noise(at, 6.0, 4.0); fine = t.noise(at, 55.0, 2.0)
        c = t.mix(t.mul(t.mul(t.ramp(lum, 0.10, 0.01), t.ramp(n, 0.36, 0.60)), k["over"]), c, t.mix(fine, tuple(v * 0.4 for v in k["grey"]), tuple(v * 1.6 for v in k["grey"])))
        up = t.math("ADD", t.xyz(at, 2), t.mul(t.math("SUBTRACT", n, 0.5), 0.34)); c = t.mix(t.mul(t.ramp(up, 0.44 * z, 0.56 * z), k["saddle"]), c, t.mix(fine, (0.005, 0.005, 0.005, 1), (0.024, 0.021, 0.018, 1)))
        skin = t.mix(t.noise(at, 34.0, 3.0), (0.034, 0.021, 0.018, 1), (0.105, 0.060, 0.050, 1))
        wob = t.mul(t.math("SUBTRACT", t.noise(at, 16.0), 0.5), 1.0)
        tear = t.mul(t.math("SUBTRACT", t.noise(at, 38.0, 3.0), 0.5), 1.1)
        def at_place(p, r, soft, long=1.3, lean=0.4):
            dx, dy, dz = (t.math("SUBTRACT", t.xyz(at, i), float(p[i])) for i in range(3)); c0, s0 = math.cos(lean), math.sin(lean)
            a = t.math("DIVIDE", t.math("ADD", t.mul(dx, c0), t.mul(dz, s0)), r * long); b = t.math("DIVIDE", t.math("SUBTRACT", t.mul(dz, c0), t.mul(dx, s0)), r * 0.9 / long ** 0.6)
            far = t.math("SQRT", t.math("ADD", t.math("ADD", t.mul(a, a), t.mul(b, b)), t.mul(t.math("DIVIDE", dy, r), t.math("DIVIDE", dy, r)))); return t.ramp(t.math("ADD", t.math("ADD", far, wob), tear), 1.1, 1.1 - soft)
        for i, (p, r) in enumerate(spots): c = t.mix(t.mul(at_place(p, r, 0.7, 1.2 + 0.25 * (i % 3), 0.9 - 0.7 * i), 0.85), c, skin)
        x, y, h, r = k["wound"]; p = (x * z, y * z, h * z); c = t.mix(t.mul(at_place(p, r * z * 1.25, 0.8, 1.7, 1.0), 0.8), c, skin); c = t.mix(t.mul(at_place(p, r * z * 0.80, 0.6, 2.4, 1.05), 0.85), c, (0.085, 0.036, 0.027, 1))
        c = t.mix(t.mul(at_place(p, r * z * 0.42, 0.5, 3.6, 1.05), 0.85), c, (0.036, 0.012, 0.010, 1))
        # A black mask, scarred round the mouth.
        x = t.math("ADD", t.xyz(at, 0), t.mul(t.math("SUBTRACT", n, 0.5), 0.16)); mask = t.mul(t.ramp(x, 0.50 * z, 0.57 * z), t.ramp(t.xyz(at, 2), 0.52 * z, 0.58 * z)); scar = t.mul(t.ramp(x, 0.68 * z, 0.74 * z), t.ramp(t.noise(at, 30.0, 3.0), 0.50, 0.62))
        c = t.mix(t.mul(mask, k["mask"]), c, t.mix(fine, (0.010, 0.009, 0.009, 1), (0.034, 0.030, 0.028, 1))); c = t.mix(t.mul(t.mul(mask, scar), 0.7), c, (0.110, 0.045, 0.040, 1))
        low = t.math("ADD", t.xyz(at, 2), t.mul(t.math("SUBTRACT", n, 0.5), 0.35)); return t.mix(t.mul(t.ramp(low, 0.36 * z, 0.06), 0.75), c, t.mix(fine, (0.009, 0.007, 0.006, 1), (0.036, 0.026, 0.018, 1)))
    over(coat, worn); kit.weather(coat, space="rest", grime=0.45, wet=0.55)
    eyes(b, 0.0095 * z, kit.paint("eye", kit.rgb("#d9d38a"), glow=k["eye"])); b.crisp = 0.10; fangs(b, z, kit.paint("tooth", kit.rgb("#c4b48c")), kit.paint("tongue", kit.rgb("#4c1f1d")))
    if k["collar"]:
        web = kit.paint("web", kit.rgb("#35322d")); kit.weather(web, grime=0.7, mud=0.3, space="rest")
        place = b.band(np.array([0.408, 0, 0.655]) * z, (0.50, 0, 0.87), 0.021 * z, 0.007 * z, web); at, n = place(232)
        case = kit.box((0.055, 0.030, 0.032), bevel=0.006, mat=kit.paint("case", (0.10, 0.10, 0.10))); lens = kit.box((0.026, 0.008, 0.016), (0, -0.015, 0.008), bevel=0.003, mat=kit.paint("lens", kit.rgb("#5d2a26")))
        unit = kit.join([case, lens]); from mathutils import Matrix
        unit.data.transform(Matrix.Translation(at) @ Vector((0, -1, 0)).rotation_difference(Vector(n)).to_matrix().to_4x4()); b.grow(unit, [at], np.zeros(len(unit.data.vertices), int))
    moves = dog_moves(ground=z); moves["lunge"] = moves.pop("charge"); return b, moves


# ---------------------------------------------------------------- shards

def shards(items, sides=5, seed=0, waist=0.72):
    """items: [(base, direction, length, radius)]. Returns points, faces and the piece of each point."""
    r = np.random.default_rng(seed); V, F, piece = [], [], []
    for n, (p, d, L, w) in enumerate(items):
        d = np.asarray(d, float); d /= np.linalg.norm(d); u = np.cross(d, [0.31, 0.77, 0.55]); u /= np.linalg.norm(u); v = np.cross(d, u); a0 = r.uniform(0, TAU); k = len(V)
        for h, m in ((0, 0.75), (waist * r.uniform(0.8, 1.1), 1.0)):
            for i in range(sides): a = a0 + i * TAU / sides; V.append(p + d * L * h + (u * math.cos(a) + v * math.sin(a) * 0.7) * w * m * r.uniform(0.8, 1.2))
        V.append(p + d * L); piece += [n] * (2 * sides + 1)
        for i in range(sides): j = (i + 1) % sides; F += [(k + i, k + j, k + sides + j, k + sides + i), (k + sides + i, k + sides + j, k + 2 * sides)]
    return np.array(V), F, np.array(piece)


# ---------------------------------------------------------------- cinderhound

def cinderhound():
    b = starve(Beast(source("Dog_GermanShepard_01", "shepherd_dog") / "Export/Dog_GermanShepard_01.fbx", "dog", 1.22), 0.30, 0.13, 0.03, legs=0.90); z = 1.22
    p = b.skin.rest.copy(); q = p / z; front = bump(q[:, 0], 0.26, 0.17) * (1 - b.share("head", "xtra*", "ear*")) * step(q[:, 2], 0.26, 0.42); p[:, 1] *= 1 + 0.42 * front; p[:, 2] += 0.075 * z * front * step(q[:, 2], 0.5, 0.64)
    jaw = b.share("xtra mouth"); p[:, 1] *= 1 + 0.30 * jaw; p[:, 2] -= 0.012 * jaw; tail = b.share("tail*"); p[:, 1] *= 1 - 0.55 * tail; b.sculpt(lambda *_: p)
    for side, keep in (("l", 0.42), ("r", 0.30)): cut_ear(b, f"ear {side}", keep, 5)
    m = kit.paint("char", (0.03, 0.028, 0.027), vary=0); t, pr = kit.Tree(m), kit.principled(m); at = t.node("Attribute", 1, {"attribute_name": "rest"}); shade = t.node("Attribute", 2, {"attribute_name": "shade"})
    warp = t.node("VectorMath", 0, {"operation": "ADD"}, _0=at, _1=t.node("VectorMath", 0, {"operation": "SCALE"}, _0=t.node("TexNoise", 1, Vector=at, Scale=9.0, Detail=3.0)).node.outputs[0])
    warp.node.inputs[1].links[0].from_node.inputs[3].default_value = 0.10
    def crack(scale, width): return t.math("SUBTRACT", 1.0, t.ramp(t.node("TexVoronoi", 0, {"feature": "DISTANCE_TO_EDGE"}, Vector=warp, Scale=scale), 0.0, width))
    big, small = crack(10.0, 0.085), crack(25.0, 0.09); hot = t.math("MAXIMUM", big, t.mul(small, 0.40)); n = t.noise(at, 5.0, 3.0); x, h = t.xyz(at, 0), t.xyz(at, 2)
    chest = t.math("MAXIMUM", t.mul(t.mul(t.ramp(h, 0.72, 0.50), t.ramp(h, 0.38, 0.50)), t.ramp(x, -0.25, 0.30)), t.mul(t.ramp(x, 0.28, 0.42), t.ramp(x, 0.66, 0.50))); joint = t.node("Attribute", 2, {"attribute_name": "joint"}); zone = t.math("MAXIMUM", t.mul(t.mul(chest, t.ramp(n, 0.36, 0.56)), 0.95), t.math("MAXIMUM", t.mul(joint, 0.85), t.mul(t.ramp(n, 0.64, 0.72), 0.45)))
    heat = b.dial(m, "heat", 0.8); fire = t.mul(t.mul(hot, zone), heat)
    skin = t.mix(t.noise(at, 40.0, 4.0), (0.013, 0.012, 0.012, 1), (0.044, 0.041, 0.039, 1)); skin = t.mix(t.mul(t.ramp(t.noise(at, 8.0, 5.0), 0.50, 0.68), 0.85), skin, (0.165, 0.158, 0.148, 1)); skin = t.mix(t.mul(t.ramp(t.noise(at, 3.5), 0.60, 0.70), 0.6), skin, (0.085, 0.030, 0.018, 1))
    k = t.math("SUBTRACT", 1.0, t.mul(shade, 0.8)); skin = t.mix(1.0, skin, t.node("CombineColor", _0=k, _1=k, _2=k), "MULTIPLY"); t.put(pr.inputs["Base Color"], t.mix(t.mul(hot, 0.6), skin, (0.010, 0.006, 0.005, 1)))
    ember = t.mix(t.ramp(fire, 0.55, 1.25), (0.34, 0.022, 0.002, 1), (1.0, 0.33, 0.045, 1)); t.put(pr.inputs["Emission Color"], ember); t.put(pr.inputs["Emission Strength"], t.ramp(fire, 0.14, 0.95))
    t.put(pr.inputs["Normal"], t.node("Bump", Strength=0.9, Distance=0.016, Height=t.math("SUBTRACT", t.mul(t.noise(at, 30.0, 4.0), 0.5), hot)))
    b.skin.obj.data.materials.clear(); b.skin.obj.data.materials.append(m); kit.rest(b.skin.obj); near = lambda j, w: np.exp(-(np.linalg.norm(b.skin.rest - b.at[b.id[j]], axis=1) / (w * z)) ** 2)
    attribute(b.skin.obj.data, "joint", np.clip(sum(near(f"{l} {j}", w) for l in "lr" for j, w in (("forearm", 0.042), ("calf", 0.060), ("foot", 0.034), ("upperarm", 0.055))) + near("xtra mouth", 0.09) * step(b.skin.rest[:, 2], b.centre("xtra mouth")[2] + 0.05 * z, b.centre("xtra mouth")[2]), 0, 1))
    r = np.random.default_rng(8); items = []; top = b.skin.rest[(np.abs(b.skin.rest[:, 1]) < 0.02) & (normals(b.skin.obj.data)[:, 2] > 0.5) & (b.share("head", "ear*") < 0.3)]
    for x0 in np.linspace(-0.26, 0.42, 26) * z:
        c = top[np.abs(top[:, 0] - x0).argmin()]
        for _ in range(3):
            s0 = r.normal() * 0.04; L = z * (0.045 + 0.095 * bump(x0 / z, 0.27, 0.15)) * r.uniform(0.6, 1.3); items.append((c + [r.normal() * 0.01, s0, -0.012 - abs(s0) * 0.35], (-0.85 + r.normal() * 0.15, s0 * 9, 0.62 + r.normal() * 0.15), L, L * 0.17 + 0.004))
    near = b.skin.rest[r.choice(np.flatnonzero((b.share("spine*", "neck*", "l clavicle", "r clavicle", "l thigh", "r thigh") > 0.6) & (b.skin.rest[:, 2] > 0.45 * z)), 90)]
    for c in near: items.append((c * [1, 0.97, 1], (-0.9, np.sign(c[1]) * 0.5, 0.05 + r.normal() * 0.2), r.uniform(0.03, 0.06) * z, 0.012 * z))
    V, F, piece = shards(items, 4, 3, 0.45); b.grow(kit._mesh("crust", V, F, m, 20), np.array([i[0] for i in items]), piece); attribute(b.parts[-1].obj.data, "shade", np.full(len(V), 0.25))
    hot2 = kit.paint("mouth", kit.rgb("#ff8a2a"), glow=0.9); mouth = b.centre("xtra mouth"); b.attach(kit.ball(0.028 * z, tuple(mouth + [-0.02, 0, 0.012]), (2.2, 0.9, 0.6), hot2), "head"); eyes(b, 0.0095 * z, kit.paint("eye", kit.rgb("#ff9a3a"), glow=0.9)); b.crisp = 0.08
    style = {"z": -0.045, "n0": -26, "n1": -14, "n2": 0, "h": 24, "t0": -8, "t1": 18, "t2": 12, "s2": -7, "s1": -3, "heat": 0.0}; moves = dog_moves(style, 1.05, 1.0, 5.6, z, 1.05)
    def glowing(name, fn):
        def at(t):
            q = fn(t) if callable(fn) else keyed(fn, t); q = dict(q)
            q["heat"] = {"idle": 0.72 + 0.16 * math.sin(TAU * t), "walk": 0.76 + 0.10 * math.sin(TAU * 2 * t), "run": 0.86, "attack": float(np.interp(t, [0, 0.30, 0.46, 0.7, 1], [0.75, 1.35, 1.6, 0.95, 0.75])), "hit": float(np.interp(t, [0, 0.3, 1], [1.1, 1.0, 0.75])), "charge": float(np.interp(t, [0, 0.43, 0.57, 1], [0.8, 1.5, 1.6, 0.8])), "die": float(np.interp(t, [0, 0.3, 0.6, 1], [0.95, 0.8, 0.5, 0.22]))}[name]
            return q
        return at
    return b, {n: (glowing(n, v[0]), *v[1:]) for n, v in moves.items() if n != "growl"}


# ---------------------------------------------------------------- hoofed

def hoof_moves(b, style, walk_m, run_m, calm, hunt, neck=1.0, butt=1.0, rush="charge", frames=(8, 10, 8, 12, 4, 10, 6), sway=1.0, toss=1.0):
    """Lengths are shares of the height of the withers. The head goes down in the wind-up and tosses at the strike."""
    H = b.tall; L = lambda q: {k: v * H if k[-1] in "xyz" and k in ("x", "y", "z") or k[:2] in ("lf", "rf", "lh", "rh") and k[-1] in "xyz" else v for k, v in q.items()}; base = style; g = b.scale * H
    dw, dr = 0.64, 0.32; W, R = walk_m * dw / g, run_m * dr / g
    def idle(t):
        w, v = math.sin(TAU * t), math.sin(TAU * 2 * t)
        return L(plus(base, {"z": 0.005 * v, "s1": 0.8 * v, "n0": 3 * v * neck, "ny": 14 * sway * math.sin(TAU * t + 0.5), "hy": 12 * sway * w, "hr": 6 * sway * math.sin(TAU * t + 1.4), "ear": 24 * bump(t, 0.4, 0.07) + 14 * bump(t, 0.8, 0.05), "ty": 16 * w, "roll": 1.0 * w, "lfx": 0.03, "rfx": -0.04, "lhx": -0.06, "rhx": 0.04}))
    def walk(t):
        a = TAU * t; return L(plus(base, gait(t, (0.0, 0.75, 0.5, 0.25), dw, W, 0.10, (-70, -42), (10, 8), (-26, -24)), {"z": 0.010 * math.cos(2 * a), "roll": 2 * math.sin(a), "s1y": 2.5 * math.sin(a), "s2y": -2.5 * math.sin(a), "n0": 6 * neck * math.cos(2 * a + 0.8), "h": -4 * math.cos(2 * a + 0.8), "ty": 14 * math.sin(a), "hr": 3 * sway * math.sin(a)}))
    def run(t):
        a = TAU * t; bend = math.cos(a - 0.35); legs = gait(t, (0.0, 0.46, 0.88, 0.34), dr, R, 0.20, (-105, -62), (18, 18), (-40, -38))
        for k in ("lhx", "rhx"): legs[k] += 0.08
        for k in ("lfx", "rfx"): legs[k] += 0.04
        return L(plus(legs, {"z": 0.03 + 0.045 * math.cos(2 * a - 2.6), "pitch": 8 * math.sin(a - 0.5), "s1": -7 * bend, "s2": -5 * bend, "n0": base.get("n0", 0) * 0.55 - 6 + 9 * bend * neck, "n1": base.get("n1", 0) * 0.55 - 4, "n2": base.get("n2", 0) * 0.5, "h": base.get("h", 0) * 0.5 - 6 * bend, "ear": 30, "t0": 34 - 14 * bend, "t1": 26, "t2": 16, "ty": 8 * math.sin(a)}))
    low = {"x": -0.13, "z": -0.085, "pitch": -6, "s1": -5, "n0": -30 * butt, "n1": -20 * butt, "n2": -8 * butt, "h": -34 * butt, "ear": 40, "t0": 26, "t1": 18, "lfx": 0.10, "rfx": -0.05, "rfz": 0.14, "rfm": -72, "rfk": -40, "lhx": 0.10, "rhx": 0.0}
    paw = plus(low, {"rfx": -0.10, "rfz": -0.13, "rfm": 40, "rfk": 30, "x": -0.04, "z": -0.02})
    ram = {"x": 0.30, "z": -0.01, "pitch": -2, "s1": 4, "n0": -16 * butt, "n1": -10 * butt, "h": -30 * butt, "ear": 40, "t0": 40, "t1": 24, "lfx": 0.48, "rfx": 0.34, "lfm": 18, "rfm": 8, "lhx": -0.04, "rhx": -0.12, "lhm": -34, "rhm": -40, "lhk": -14, "rhk": -20}
    up = {"x": 0.34, "z": 0.03, "pitch": 11, "s1": 4, "s2": 4, "n0": 16 * toss, "n1": 14 * toss, "h": 14, "hr": 20 * toss, "ny": 12, "ear": 40, "t0": 20, "lfx": 0.44, "rfx": 0.38, "lfz": 0.10, "lfm": -40, "rfm": 4, "lhx": 0.06, "rhx": 0.0, "lhm": -20, "rhm": -24}
    attack = [(0, base), (0.18, low), (0.33, paw), (0.46, ram), (0.60, up), (0.78, plus(base, {"x": 0.16, "lfx": 0.18, "rfx": 0.10})), (1.0, base)]
    flinch = plus({k: v * 0.6 for k, v in base.items()}, {"x": -0.10, "z": -0.06, "y": 0.04, "roll": -8, "pitch": 7, "s1y": 9, "s2y": 9, "ny": 30, "hy": 16, "n0": 14, "h": -12, "ear": 60, "t0": 30, "lfx": 0.05, "rfx": 0.06, "rfz": 0.10, "rfm": -60, "lhx": 0.06, "rhx": 0.0})
    hit = [(0, flinch), (0.55, plus({k: v * 0.5 for k, v in flinch.items()}, {k: v * 0.4 for k, v in base.items()}, {"ny": -12})), (1.0, base)]
    # The head low, one hoof scrapes twice, and then the hind legs load.
    lower = plus(low, {"n0": -8 * butt, "n1": -6 * butt, "h": -8 * butt, "x": -0.03}); scrape = plus(paw, {"n0": -9 * butt, "n1": -6 * butt, "h": -6 * butt, "rfx": -0.14, "x": -0.02})
    load = {"x": -0.20, "z": -0.15, "pitch": -4, "s1": -10, "s2": 8, "n0": -40 * butt, "n1": -28 * butt, "n2": -8 * butt, "h": -38 * butt, "ear": 50, "t0": 34, "t1": 22, "lfx": 0.18, "rfx": 0.08, "lhx": 0.20, "rhx": 0.10, "lhm": 20, "rhm": 18}
    charge = [(0, plus({k: v * 0.5 for k, v in low.items()}, {k: v * 0.5 for k, v in base.items()})), (0.2, lower), (0.4, scrape), (0.6, lower), (0.8, scrape), (1.0, load)]
    kneel = {"x": 0.03, "z": -0.26, "pitch": -15, "roll": 8, "n0": -4, "n1": -6, "h": 8, "ear": 40, "lfx": -0.10, "rfx": -0.16, "lfz": 0.03, "rfz": 0.03, "lfm": -96, "rfm": -100, "lfk": -90, "rfk": -90, "lhx": 0.12, "rhx": 0.06, "t0": -8}
    sag = plus(kneel, {"z": -0.22, "pitch": 9, "roll": 20, "n0": -16, "h": -10, "lhx": 0.06, "lhm": 24, "rhm": 24, "ny": -10, "loose": 0.25})
    side = {"x": 0.03, "y": -0.16, "z": -0.62, "roll": 86, "loose": 1.0, "settle": 1, "s1": -3, "s2": -3, "n0": base.get("n0", 0) * 0.3 - 4, "n1": base.get("n1", 0) * 0.3, "h": 8, "ny": -12, "hy": -4, "jaw": 10, "lfx": 0.10, "rfx": 0.20, "lfy": -0.05, "rfy": 0.03, "lfz": 0.12, "rfz": 0.07, "lhx": 0.14, "rhx": 0.02, "lhy": -0.07, "rhy": 0.02, "lhz": 0.08, "rhz": 0.04, "lfm": -50, "rfm": -30, "lhm": -4, "rhm": -20, "lfk": -40, "rfk": -40, "ear": 20, "t0": -14, "t1": 6}
    die = [(0, flinch), (0.26, kneel), (0.48, sag), (0.72, plus(side, {"lfz": 0.08, "lhz": 0.08, "n0": 6})), (0.86, side), (1.0, side)]; T = lambda keys: [(t, L(q)) for t, q in keys]; n = frames
    return {"idle": (idle, n[0], 6, True), "walk": (walk, n[1], n[1] * calm / walk_m, True, walk_m), "run": (run, n[2], n[2] * hunt / run_m, True, run_m), "attack": (T(attack), n[3], 11, False), "hit": (T(hit), n[4], 12, False), "die": (T(die), n[5], 10, False), rush: (T(charge), n[6], 8, False, {"hit": 1.0})}


def horn(points_, r0, r1, mat, n=18, sides=10):
    """A bent cone along points."""
    P = np.array(points_, float); t = np.linspace(0, len(P) - 1, n); i = np.minimum(t.astype(int), len(P) - 2); f = t - i; pad = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); a, b, c, d = pad[i], pad[i + 1], pad[i + 2], pad[i + 3]; f = f[:, None]
    line = 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3); return tube(line, np.linspace(r0, r1, n), mat, sides)


def rings(line, radius, sides=8):
    """Points of tubes around lines of shape (..., n, 3)."""
    line = np.asarray(line, float); d = np.gradient(line, axis=-2); d /= np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9); ref = np.where(np.abs(d[..., :1]) < 0.8, [1.0, 0, 0], [0, 0, 1.0]); u = np.cross(d, ref); u /= np.linalg.norm(u, axis=-1, keepdims=True); v = np.cross(d, u); a = np.arange(sides) * TAU / sides
    return line[..., None, :] + (u[..., None, :] * np.cos(a)[:, None] + v[..., None, :] * np.sin(a)[:, None]) * np.broadcast_to(np.asarray(radius), line.shape[:-1])[..., None, None]


def tube_faces(n, sides, start=0):
    F = [(start + i * sides + j, start + i * sides + (j + 1) % sides, start + (i + 1) * sides + (j + 1) % sides, start + (i + 1) * sides + j) for i in range(n - 1) for j in range(sides)]
    return F + [tuple(start + j for j in range(sides))[::-1], tuple(start + (n - 1) * sides + j for j in range(sides))]


def tube(line, radius, mat, sides=8, name="tube"): return kit._mesh(name, rings(line, radius, sides).reshape(-1, 3), tube_faces(len(line), sides), mat, 180)


# ---------------------------------------------------------------- bleached

def bleached():
    b = starve(Beast(source("Cow_Brown_01", "cow_brown") / "Export/Cow_Brown_01.fbx", "cow", 1.0, 3), 0.40, 0.13, 0.026, 0.082, 0.80, 0.75); d = SRC / "Cow_Brown_01/Textures"
    p = b.skin.rest.copy(); u = p[:, 0]; belly = b.trunk & (p[:, 2] < 0.80); udder = bump(u, -0.33, 0.20) * step(p[:, 2], 0.78, 0.60) * b.trunk * (1 - b.share("l thigh", "r thigh", "l calf", "r calf")); p[:, 2] += udder * np.maximum(0.74 - p[:, 2], 0) * 0.9
    p[:, 2] += belly * 0.06 * bump(u, 0.0, 0.3); b.sculpt(lambda *_: p)
    m = hide("hide", d / "cow_brown_color.tga", d / "cow_brown_bump.tga", (1, 1, 1), 0.55, 0.9, 1.0); b.skin.obj.data.materials.clear(); b.skin.obj.data.materials.append(m); kit.rest(b.skin.obj)
    def salted(t, c, at):
        shade = t.node("Attribute", 2, {"attribute_name": "shade"}); n, f = t.noise(at, 3.2, 5.0), t.noise(at, 34.0, 4.0); hair = t.noise(t.node("Mapping", Vector=at, Scale=(0.22, 1, 0.45)), 95.0, 3.0)
        pale = t.mix(n, (0.150, 0.135, 0.115, 1), (0.37, 0.35, 0.315, 1)); c = t.mix(0.62, c, pale); c = t.mix(1.0, c, t.mix(hair, (0.74, 0.72, 0.70, 1), (1.14, 1.13, 1.11, 1)), "MULTIPLY")
        raw = t.mix(f, (0.115, 0.060, 0.050, 1), (0.25, 0.150, 0.125, 1)); c = t.mix(t.mul(t.ramp(t.noise(at, 2.7, 5.0), 0.545, 0.66), 0.80), c, raw)
        k = t.math("SUBTRACT", 1.0, shade); c = t.mix(1.0, c, t.node("CombineColor", _0=k, _1=t.math("ADD", t.mul(k, 0.96), 0.04), _2=t.math("ADD", t.mul(k, 0.89), 0.11)), "MULTIPLY")
        up = t.xyz(t.node("NewGeometry", 1), 2); z = t.xyz(at, 2); high = t.math("ADD", t.mul(up, 0.30), t.math("ADD", t.mul(n, 0.55), t.mul(f, 0.35))); crust = t.math("MAXIMUM", t.ramp(high, 0.60, 0.74), t.ramp(t.math("ADD", z, t.mul(f, 0.5)), 0.62, 0.34))
        crack = t.ramp(t.node("TexVoronoi", 0, {"feature": "DISTANCE_TO_EDGE"}, Vector=at, Scale=13.0), 0.0, 0.085); white = t.mix(crack, (0.17, 0.150, 0.130, 1), t.mix(f, (0.42, 0.415, 0.395, 1), (0.70, 0.695, 0.67, 1))); c = t.mix(t.mul(crust, 0.88), c, white)
        hoof = t.ramp(z, 0.085, 0.065); c = t.mix(hoof, c, t.mix(f, (0.030, 0.026, 0.022, 1), (0.16, 0.145, 0.125, 1)))
        x = t.xyz(at, 0); side = t.math("ABSOLUTE", t.xyz(at, 1)); tears = t.mul(t.mul(t.ramp(x, 1.27, 1.33), t.ramp(z, 1.26, 1.19)), t.mul(t.ramp(side, 0.045, 0.07), t.ramp(f, 0.28, 0.55))); c = t.mix(t.mul(tears, 0.9), c, (0.060, 0.022, 0.014, 1)); return t.mix(t.mul(t.ramp(x, 1.46, 1.54), 0.8), c, (0.075, 0.050, 0.045, 1))
    over(m, salted); kit.weather(m, space="rest", grime=0.40)
    bone = kit.paint("horn", (0.13, 0.108, 0.080)); kit.weather(bone, salt=0.30, grime=0.6, space="rest")
    for s in (1, -1): b.attach(horn([(1.215, 0.085 * s, 1.385), (1.215, 0.21 * s, 1.415), (1.27, 0.33 * s, 1.47), (1.36, 0.38 * s, 1.60), (1.40, 0.34 * s, 1.71)], 0.043, 0.006, bone), "head")
    eyes(b, 0.022, kit.paint("blind", kit.rgb("#c9ccc4"), glow=0.10), 0.013, (0.126, 0.438))
    r = np.random.default_rng(2); rest, n = b.skin.rest, normals(b.skin.obj.data); upper = np.flatnonzero((n[:, 2] > 0.35) & (b.share("ear*", "head") < 0.2) & (rest[:, 2] > 0.8)); low = np.flatnonzero((rest[:, 2] < 0.42) & (rest[:, 2] > 0.06)); under = np.flatnonzero(b.trunk & (n[:, 2] < -0.6)); items = []
    clump = field(rest, 6, 4)
    weight = np.maximum(clump[upper], 0.0) ** 1.5 + 1e-4
    for i in r.choice(upper, 210, p=weight / weight.sum()): L = 0.022 + 0.066 * r.random() ** 2.4; items.append((rest[i] - n[i] * L * 0.45, n[i] + r.normal(size=3) * 0.50, L * 1.45, L * r.uniform(0.35, 0.75)))
    for i in r.choice(low, 60): L = r.uniform(0.016, 0.036); items.append((rest[i] - n[i] * L * 0.4, n[i] + r.normal(size=3) * 0.5, L, L * 0.5))
    for i in r.choice(under, 36): items.append((rest[i] + [0, 0, 0.015], (r.normal() * 0.1, r.normal() * 0.1, -1), r.uniform(0.05, 0.15), 0.008))
    salt = kit.paint("salt", (0.52, 0.515, 0.49), vary=0.3); V, F, piece = shards(items, 4, 6, 0.55); b.grow(kit._mesh("salt", V, F, salt, 10), np.array([i[0] for i in items]), piece)
    def where(p): return step(p[:, 0], -0.66, -0.70) * step(p[:, 2], 0.80, 0.70) + 0.5 * bump(p[:, 0], 1.02, 0.10) * step(p[:, 2], 0.95, 0.85) + 1e-5
    b.fur(700, lambda p: 0.13 + 0 * p[:, 0], 0.010, lambda p, n: np.tile([-0.05, 0, -1.0], (len(p), 1)), m, where)
    b.crisp, b.steps = 0.0, 5; return b, hoof_moves(b, {"n0": -13, "n1": -9, "h": 4, "ear": -14, "t0": 0, "s1": -1}, 1.15, 3.3, 0.9, 6.0, 0.8, 0.85, "stampede", (5, 8, 6, 9, 2, 7, 6), 1.5)


# ---------------------------------------------------------------- glass stag

def crown(seed=3):
    """Antlers whose tines meet in a lattice. Rods as (from, to, thick) in metres from the brow, and panes between them."""
    r = np.random.default_rng(seed); rods, panes = [], []
    for s in (1, -1):
        beam = np.array([(0, 0.05, 0), (-0.10, 0.16, 0.20), (-0.17, 0.33, 0.42), (-0.13, 0.46, 0.68), (-0.02, 0.47, 0.92), (0.06, 0.40, 1.10)]) * [1, s, 1]; tips = []
        for i, (a, c) in enumerate(zip(beam, beam[1:])): rods.append((a, c, (0.036, 0.029, 0.022, 0.015, 0.009, 0.004)[i], (0.036, 0.029, 0.022, 0.015, 0.009, 0.004)[i + 1]))
        for i, (d, L) in enumerate((((0.95, 0.15, 0.35), 0.26), ((0.80, 0.25, 0.60), 0.26), ((0.45, 0.55, 0.75), 0.30), ((-0.45, 0.60, 0.70), 0.30), ((-0.55, 0.10, 0.85), 0.26))):
            a = beam[min(i, 4)] * 0.35 + beam[min(i + 1, 5)] * 0.65; d = np.array(d) * [1, s, 1]; d /= np.linalg.norm(d); e = a + d * L; rods.append((a, e, (0.022, 0.018, 0.014, 0.010, 0.007)[i], 0.0025)); m = a + d * L * 0.55; tips.append((a, m, e))
            k = m + np.array([0.05 * r.normal(), 0.13 * s, 0.10]); rods.append((m, k, (0.012, 0.010, 0.008, 0.006, 0.004)[i], 0.002))
        for (a, m, e), (a2, m2, e2) in zip(tips, tips[1:]):
            rods.append((m, m2, 0.008, 0.005)); rods.append((e * 0.4 + m * 0.6, a2 * 0.5 + m2 * 0.5, 0.004, 0.003)); panes.append((a, m, m2, a2))
        rods.append((beam[2], np.array([-0.24, 0.02 * s, 0.50]), 0.011, 0.007)); rods.append((beam[3], np.array([-0.24, 0.02 * s, 0.50]), 0.009, 0.006))
    rods.append((np.array([-0.04, 0, 0.02]), np.array([-0.26, 0, 0.56]), 0.016, 0.004)); return rods, panes


def glassdeer():
    z = 1.4; b = starve(Beast(source("Deer_Roe_Tabby_01", "roe_deer_tabby") / "Export/Deer_Roe_Tabby_01.fbx", "roe_deer", z, 2), 0.34, 0.10, 0.016, 0.075, 0.84, 0.5); d = SRC / "Deer_Roe_Tabby_01/Textures"; me = b.skin.obj.data
    rest, n = b.skin.rest.copy(), normals(me); H = b.at[b.id["spine2"]][2]; head = b.share("head", "xtra*", "ear*"); body = np.clip(b.share("spine*", "pelvis", "neck*", "l clavicle", "r clavicle"), 0, 1)
    glassy = np.clip(body * step(rest[:, 2] / H + 0.50 * field(rest, 4.2, 6), 0.62, 0.86) + 0.75 * head * step(rest[:, 0], rest[:, 0].max() - 0.05, rest[:, 0].max() - 0.32) + 0.6 * b.share("l thigh", "r thigh", "l upperarm", "r upperarm") * step(field(rest, 6, 8), -0.1, 0.6), 0, 1)
    attribute(me, "glassy", glassy); attribute(me, "shin", step(rest[:, 2] / H, 0.70, 0.52) * (1 - body) * (1 - head) * step(n[:, 0], 0.05, 0.75)); me.materials.clear()
    coat = hide("coat", d / "roe_deer_tabby_color.tga", d / "roe_deer_tabby_bump.tga", (0.46, 0.46, 0.48), 0.45, 0.80); kit.rest(b.skin.obj); pulse = b.dial(coat, "heat", 0.7); t, pr = kit.Tree(coat), kit.principled(coat); at = t.node("Attribute", 1, {"attribute_name": "rest"}); g = t.node("Attribute", 2, {"attribute_name": "glassy"})
    wob = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=t.node("TexNoise", 1, Vector=at, Scale=4.0, Detail=2.0)); wob.node.inputs[3].default_value = 0.22; flow = t.node("Mapping", Vector=t.node("VectorMath", 0, {"operation": "ADD"}, _0=at, _1=wob), Scale=(0.55, 1.0, 0.90))
    edge = t.node("LayerWeight", 1, Blend=0.45); fine = t.noise(at, 30.0, 3.0); cell = t.node("TexVoronoi", 1, Vector=flow, Scale=7.5); tone = t.node("SeparateColor", 0, _0=cell); deep = t.node("SeparateColor", 1, _0=cell); chip = t.node("SeparateColor", 0, _0=t.node("TexVoronoi", 1, Vector=flow, Scale=19.0))
    seam = t.math("SUBTRACT", 1.0, t.ramp(t.node("TexVoronoi", 0, {"feature": "DISTANCE_TO_EDGE"}, Vector=flow, Scale=7.5), 0.0, 0.10)); vein = t.mul(seam, t.ramp(t.noise(at, 5.0, 3.0), 0.52, 0.72)); depth = t.math("ADD", t.mul(tone, 0.7), t.mul(chip, 0.3))
    shell = t.mix(depth, (0.026, 0.046, 0.043, 1), (0.135, 0.190, 0.175, 1)); shell = t.mix(t.mul(t.ramp(edge, 0.45, 1.0), 0.7), shell, (0.300, 0.375, 0.345, 1)); shell = t.mix(t.mul(vein, 0.55), shell, (0.030, 0.075, 0.068, 1)); mask = t.ramp(t.math("ADD", g, t.mul(t.math("SUBTRACT", fine, 0.5), 1.0)), 0.36, 0.60)
    tilt_ = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=t.node("VectorMath", 0, {"operation": "SUBTRACT"}, _0=cell, _1=(0.5, 0.5, 0.5))); t.put(tilt_.node.inputs[3], t.mul(mask, 1.15)); t.put(pr.inputs["Normal"], t.node("VectorMath", 0, {"operation": "NORMALIZE"}, _0=t.node("VectorMath", 0, {"operation": "ADD"}, _0=t.source(pr.inputs["Normal"]), _1=tilt_)))
    t.put(pr.inputs["Base Color"], t.mix(mask, t.source(pr.inputs["Base Color"]), shell)); shin = t.mul(t.node("Attribute", 2, {"attribute_name": "shin"}), t.ramp(fine, 0.30, 0.55)); t.put(pr.inputs["Base Color"], t.mix(t.mul(shin, 0.55), t.source(pr.inputs["Base Color"]), (0.120, 0.165, 0.150, 1))); t.put(pr.inputs["Emission Color"], t.mix(vein, (0.03, 0.26, 0.22, 1), (0.42, 0.90, 0.76, 1)))
    t.put(pr.inputs["Emission Strength"], t.math("ADD", t.mul(t.mul(mask, pulse), t.mul(t.mul(vein, vein), 0.62)), t.mul(t.mul(shin, pulse), 0.03))); clear = t.math("ADD", t.mul(t.ramp(edge, 0.25, 0.90), 0.45), t.mul(deep, 0.40)); t.put(pr.inputs["Alpha"], t.math("SUBTRACT", 1.0, t.mul(mask, t.math("SUBTRACT", 0.66, clear, True))))
    me.materials.append(coat)
    core_me = me.copy(); core = bpy.data.objects.new("core", core_me); bpy.context.scene.collection.objects.link(core); core_me.materials.clear(); cm = kit.paint("core", (0.022, 0.034, 0.032), vary=0); core_me.materials.append(cm); tc, pc = kit.Tree(cm), kit.principled(cm)
    ac = tc.node("Attribute", 1, {"attribute_name": "rest"}); mist = tc.noise(ac, 7.0, 4.0); near = tc.math("SUBTRACT", 1.0, tc.math("DIVIDE", tc.node("VectorMath", 1, {"operation": "DISTANCE"}, _0=ac, _1=tuple(b.at[b.id["spine2"]] + [0.02, 0, -0.17])), 0.34), True); gp = b.dial(cm, "heat", 0.7)
    tc.put(pc.inputs["Emission Color"], tc.mix(near, (0.03, 0.26, 0.22, 1), (0.42, 0.90, 0.76, 1))); tc.put(pc.inputs["Emission Strength"], tc.mul(gp, tc.math("ADD", tc.mul(tc.mul(near, near), 1.7), tc.mul(tc.ramp(mist, 0.48, 0.75), 0.02)))); inner = rest - n * (0.028 * z * np.clip(glassy * 1.5, 0, 1))[:, None] * np.where(body > 0.5, 1, 0.35)[:, None]
    b.parts.append(Part(core, inner, b.skin.j, b.skin.w)); kit.rest(core); import bmesh
    bm = bmesh.new(); bm.from_mesh(core_me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(glassy[v.index] for v in f.verts) < 0.12], context="FACES_ONLY"); bm.to_mesh(core_me); bm.free()
    ribs = kit.paint("ribs", kit.rgb("#d6dccf"), glow=0.16); hip, chest = b.at[b.id["spine"]], b.at[b.id["spine2"]]; skin = b.skin.rest; items = []
    for x0 in np.linspace(chest[0] - 0.34, chest[0] + 0.12, 11):
        near_x = b.trunk & (np.abs(skin[:, 0] - x0) < 0.03)
        if near_x.sum() < 8: continue
        zz = skin[near_x][:, 2]; top, low = zz.max() - 0.035, zz.min() + 0.05; half = np.abs(skin[near_x][:, 1]).max() - 0.032
        for s in (1, -1):
            a = np.linspace(0, 1, 10); q = np.stack([x0 - 0.10 * a * a, s * half * np.sin(math.pi * np.clip(a * 0.80 + 0.05, 0, 1)) ** 0.6, top + (low - top) * a * 0.68], 1)
            for i, p in enumerate(q): v = np.argsort(np.linalg.norm(skin[b.trunk] - p, axis=1))[:6]; q[i] = (skin[b.trunk][v] - n[b.trunk][v] * 0.022 * z).mean(0)
            items.append((q + np.vstack([q[:1], q[:-1]]) + np.vstack([q[1:], q[-1:]])) / 3)
    V = np.concatenate([rings(i, 0.0085, 6).reshape(-1, 3) for i in items]); F = [f for k in range(len(items)) for f in tube_faces(10, 6, k * 60)]; b.grow(kit._mesh("ribs", V, F, ribs, 180), np.array([i[0] for i in items]), np.repeat(np.arange(len(items)), 60))
    lattice = kit.paint("lattice", (0.05, 0.30, 0.29), vary=0); tl, pl = kit.Tree(lattice), kit.principled(lattice); al = tl.node("Attribute", 1, {"attribute_name": "rest"}); e2 = tl.node("LayerWeight", 1, Blend=0.5); deep = tl.noise(al, 9.0); gl = b.dial(lattice, "heat", 0.7); tipness = tl.node("Attribute", 2, {"attribute_name": "tip"})
    colour = tl.mix(tipness, tl.mix(deep, (0.050, 0.075, 0.070, 1), (0.150, 0.205, 0.188, 1)), (0.36, 0.44, 0.405, 1)); tl.put(pl.inputs["Base Color"], tl.mix(tl.mul(e2, 0.35), colour, (0.42, 0.50, 0.465, 1))); tl.put(pl.inputs["Emission Color"], tl.mix(tipness, (0.060, 0.160, 0.140, 1), (0.40, 0.72, 0.61, 1))); tl.put(pl.inputs["Emission Strength"], tl.mul(gl, tl.math("ADD", 0.0, tl.mul(tl.mul(tipness, tipness), 0.32))))
    brow = skin[(b.share("head") > 0.9)]; brow = brow[brow[:, 2].argmax()] * [1, 0, 1] + [-0.03, 0, -0.02]; tilt = axis_rot("y", rad(25)) * 0.90; rods, panes = crown(); r = np.random.default_rng(6); V, F, piece, tip, roots = [], [], [], [], []
    for a, c, w0, w1 in rods:
        k = sum(map(len, V)); line = np.linspace(0, 1, 6)[:, None] * (c - a) + a; line[1:-1] += r.normal(size=(4, 3)) * 0.008; ring = rings(line, np.linspace(w0, w1, 6) * r.uniform(0.85, 1.2, 6), 5); V.append(ring.reshape(-1, 3)); F += tube_faces(6, 5, k); piece += [len(roots)] * 30; high = np.clip(np.linalg.norm(ring.reshape(-1, 3), axis=1) / 1.15, 0, 1); tip += list(np.clip(high ** 2.4 * 0.55 + (0.30 if w1 < 0.0028 else 0) * np.repeat(np.linspace(0, 1, 6), 5), 0, 1)); roots.append((a + c) / 2)
    V = np.concatenate(V) @ tilt.T + brow; roots = np.array(roots) @ tilt.T + brow; antlers = kit._mesh("crown", V, F, lattice, 12); attribute(antlers.data, "tip", tip); kit.rest(antlers); b.parts.append(Part(antlers, V, np.full((len(V), 1), b.id["head"]), np.ones((len(V), 1)))); b.antlers = b.parts[-1]; b.antlers.pieces, b.antlers.roots = np.array(piece), roots
    pane = kit.paint("pane", (0.130, 0.180, 0.165), glow=0.02, alpha=0.45); P = np.array([q for p4 in panes for q in p4]) @ tilt.T + brow; b.attach(kit._mesh("panes", P, [(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 3) for i in range(len(panes))], pane, 5), "head"); b.panes = b.parts[-1]
    items = []; line = skin[(np.abs(skin[:, 1]) < 0.02) & (normals(me)[:, 2] > 0.4) & (head < 0.3)]
    for x0 in np.linspace(line[:, 0].min() + 0.10, line[:, 0].max() - 0.05, 13):
        c = line[np.abs(line[:, 0] - x0).argmin()]; big = 0.12 + 0.34 * bump(x0, chest[0] + 0.05, 0.24) + 0.08 * bump(x0, hip[0], 0.1)
        for _ in range(3): s0 = r.normal() * 0.035; L = big * r.uniform(0.30, 1.25); items.append((c + [r.normal() * 0.03, s0, -0.02 - abs(s0) * 0.3], (-0.75 + r.normal() * 0.30, s0 * 11, 0.80), L, 0.008 + L * 0.062))
    for i in r.choice(np.flatnonzero((glassy > 0.7) & (np.abs(n[:, 1]) > 0.4) & (body > 0.6)), 14): L = r.uniform(0.03, 0.09); items.append((rest[i] - n[i] * 0.01, n[i] + [-0.8, 0, 0.3], L, 0.008 + L * 0.09))
    V, F, piece = shards(items, 5, 9, 0.6); spine = b.grow(kit._mesh("spines", V, F, lattice, 8), np.array([i[0] for i in items]), piece); attribute(spine.data, "tip", np.tile([*([0.0] * 5), *([0.28] * 5), 0.80], len(items))); b.parts[-1].roots = np.array([i[0] for i in items])
    eyes(b, 0.011 * z, kit.paint("eye", kit.rgb("#8fe0cc"), glow=0.8), 0.007 * z, (0.072, 0.347))
    fall = np.random.default_rng(12)
    for part in [p for p in b.parts if p.pieces is not None and hasattr(p, "roots")]:
        k = len(part.roots); part.lands = np.concatenate([fall.normal(size=(k, 2)) * [0.42, 0.36], np.full((k, 1), 0.02)], 1); part.spin = [turn(*fall.uniform(-90, 90, 3)) for _ in range(k)]; part.late = fall.uniform(0, 0.35, k)
    def shatter(v, p, q, time):
        w = q.get("shatter", 0)
        if p is b.panes and w > 0.05: return v * 0 + [0.2, 0, -0.02]
        if not w or not hasattr(p, "lands"): return v
        middle = np.stack([np.bincount(p.pieces, v[:, i]) for i in range(3)], 1) / np.bincount(p.pieces)[:, None]; e = np.clip((w - p.late) / 0.6, 0, 1); keep = 0.0 if p is b.antlers else 0.55; e = np.where(np.arange(len(e)) % 100 < keep * 100, 0, e)
        spin = np.array([halfway(np.eye(3), R, float(x)) for R, x in zip(p.spin, e)]); local = np.einsum("nij,nj->ni", spin[p.pieces], v - middle[p.pieces]); goal = np.stack([middle[:, 0] * 0.7 + p.lands[:, 0] + 0.15, middle[:, 1] * 0.7 + p.lands[:, 1], p.lands[:, 2]], 1); here = middle + (goal - middle) * np.stack([e, e, e ** 2], 1); out = local + here[p.pieces]; out[:, 2] = np.where(e[p.pieces] > 0.9, np.maximum(out[:, 2] * 0.35, 0.004), out[:, 2]); return out
    b.warp, b.crisp = shatter, 0.0; style = {"n0": 20, "n1": 18, "n2": 12, "h": -12, "ear": 0}; moves = hoof_moves(b, style, 1.25, 3.7, 1.2, 7.0, 0.5, 0.7, "charge", (4, 8, 6, 8, 2, 6, 5), 1.0, 1.2); b.most, b.steps = 1000, 4
    def lit(name, fn):
        def at_(time):
            q = dict(fn(time) if callable(fn) else keyed(fn, time)); q["heat"] = {"idle": 0.70 + 0.18 * math.sin(TAU * time), "walk": 0.72 + 0.10 * math.sin(TAU * 2 * time), "run": 0.95, "attack": float(np.interp(time, [0, 0.33, 0.46, 0.7, 1], [0.7, 1.25, 1.6, 0.9, 0.7])), "hit": float(np.interp(time, [0, 0.3, 1], [0.8, 1.7, 0.7])), "die": float(np.interp(time, [0, 0.3, 0.6, 1], [1.3, 1.0, 0.5, 0.20])), "charge": 0.7 + 0.8 * time}[name]
            if name == "die": q["shatter"] = float(np.interp(time, [0, 0.45, 0.95], [0, 0, 1]))
            return q
        return at_
    return b, {k: (lit(k, v[0]), *v[1:]) for k, v in moves.items()}


# ---------------------------------------------------------------- splice

def curve(ctrl, n):
    """Catmull-Rom through control points of shape (strands, k, 3)."""
    k = ctrl.shape[1]; t = np.linspace(0, k - 1, n); i = np.minimum(t.astype(int), k - 2); f = (t - i)[None, :, None]
    pad = np.concatenate([2 * ctrl[:, :1] - ctrl[:, 1:2], ctrl, 2 * ctrl[:, -1:] - ctrl[:, -2:-1]], 1); a, b, c, d = (pad[:, i + j] for j in range(4))
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


def reach(top, goal, l1, l2, pole):
    d = goal - top; D = np.linalg.norm(d); R = min(D, (l1 + l2) * 0.995); e = d / max(D, 1e-6); pole = np.asarray(pole, float) - e * (np.asarray(pole) @ e); pole /= max(np.linalg.norm(pole), 1e-6)
    h = (l1 * l1 - l2 * l2 + R * R) / (2 * R); return top + e * h + pole * math.sqrt(max(l1 * l1 - h * h, 0)), top + e * R


class Tangle:
    """Cables hung on a loose figure 2.4 m tall. Every picture lays them anew."""
    crisp, steps = 0.0, 5

    def __init__(self):
        r = np.random.default_rng(21); self.r = r; self.strands = []; self.solid = []; self.dials = {}
        skins = [("black", (0.020, 0.020, 0.022)), ("grey", (0.105, 0.105, 0.103)), ("bone", (0.21, 0.19, 0.150)), ("blue", (0.034, 0.046, 0.064)), ("red", (0.095, 0.026, 0.021)), ("ochre", (0.120, 0.088, 0.044))]; share = [0.58, 0.20, 0.08, 0.05, 0.06, 0.03]
        self.mats = [kit.paint(n, c, vary=0.2) for n, c in skins]
        for m in self.mats: kit.weather(m, space="world", dust=0.30, grime=0.5)
        def add(route, count, wide, size, twist=1.0, stray=0.02, tail=0.0):
            for _ in range(count):
                a = r.uniform(0, TAU); self.strands.append(dict(route=route, a=a, wide=[w * r.uniform(0.35, 1.05) for w in wide], twist=twist * r.uniform(0.5, 1.5) * r.choice([-1, 1]), r=size * r.uniform(0.7, 1.4), jit=r.normal(size=(len(route), 3)) * stray, mat=int(r.choice(6, p=share)), tail=tail * r.uniform(0.5, 1.4), out=r.uniform(0, TAU)))
        for s in "lr":
            add(("hip", s + "hip", s + "thigh", s + "knee", s + "shin", s + "foot", s + "toe"), 12, (0.09, 0.085, 0.075, 0.045, 0.050, 0.055, 0.02), 0.0115, 0.8, 0.012, 0.27)
            add(("chest", s + "shoulder", s + "arm", s + "elbow", s + "fore", s + "wrist", s + "hand"), 11, (0.09, 0.075, 0.055, 0.040, 0.045, 0.040, 0.02), 0.0108, 1.0, 0.010, 0.26)
        add(("hip", "belly", "waist", "chest", "neck", "head"), 27, (0.13, 0.12, 0.085, 0.19, 0.075, 0.07), 0.0128, 1.1, 0.018)
        add(("lhip", "belly", "chest", "rshoulder"), 5, (0.10, 0.12, 0.14, 0.06), 0.0140, 0.8, 0.03); add(("rhip", "belly", "chest", "lshoulder"), 5, (0.10, 0.12, 0.14, 0.06), 0.0140, 0.8, 0.03)
        add(("head", "crown", "nape", "back", "drape"), 12, (0.05, 0.10, 0.12, 0.15, 0.20), 0.0105, 0.4, 0.03, 0.10)
        for a, c, d in (("lshoulder", "chest", 0.45), ("chest", "hip", 0.30), ("relbow", "rshoulder", 0.35), ("lwrist", "lelbow", 0.25), ("rhip", "lhip", 0.38), ("head", "rshoulder", 0.35), ("rwrist", "hip", 0.45), ("lshoulder", "rshoulder", 0.50), ("lknee", "lhip", 0.22)):
            self.strands.append(dict(route=(a, "sag", c), other=d * r.uniform(0.8, 1.2), a=0, wide=[0.04, 0, 0.04], twist=0, r=0.010, jit=r.normal(size=(3, 3)) * 0.05, mat=int(r.choice(6, p=share)), tail=0, out=0))
        for a in ("crown", "lwrist", "rwrist", "lshoulder", "relbow"):
            for _ in range(2): self.strands.append(dict(route=(a, "up1", "up2"), other=r.uniform(0.30, 0.62), a=0, wide=[0.02, 0.02, 0.05], twist=0, r=0.0075, jit=r.normal(size=(3, 3)) * [[0.02] * 3, [0.05] * 3, [0.13, 0.13, 0.05]], mat=int(r.choice([0, 0, 1])), tail=0, out=0))
        self.n, self.sides = 30, 5; F, idx = [], []
        for k, s in enumerate(self.strands): f = tube_faces(self.n, self.sides, k * self.n * self.sides); F += f; idx += [s["mat"]] * len(f)
        self.obj = kit._mesh("cables", np.zeros((len(self.strands) * self.n * self.sides, 3)) + r.normal(size=(len(self.strands) * self.n * self.sides, 3)), F, None, 180)
        for m in self.mats: self.obj.data.materials.append(m)
        self.obj.data.polygons.foreach_set("material_index", idx)
        case = kit.paint("case", (0.085, 0.088, 0.092)); kit.weather(case, rust=0.35, grime=0.5, wear=0.5, dust=0.2); pale = kit.paint("panel", (0.24, 0.235, 0.215)); kit.weather(pale, rust=0.4, grime=0.6); hole = kit.paint("port", (0.012, 0.012, 0.013), vary=0)
        def lamp(name, color): m = kit.paint(name, kit.rgb(color), glow=1.0); n = kit.principled(m).inputs["Emission Strength"]; v = m.node_tree.nodes.new("ShaderNodeValue"); m.node_tree.links.new(v.outputs[0], n); self.dials[name] = v; return m
        red, white = lamp("red", "#ff2614"), lamp("white", "#e8f1ff")
        head = [kit.box((0.30, 0.36, 0.085), (0, 0, -0.04), mat=case, bevel=0.008), kit.box((0.012, 0.33, 0.060), (0.150, 0, -0.030), mat=pale, bevel=0.003)] + [kit.box((0.010, 0.022, 0.020), (0.157, -0.145 + 0.032 * i, -0.022), mat=hole, bevel=0) for i in range(8)]
        head += [kit.box((0.016, 0.050, 0.034), (0.160, 0.118, -0.006), mat=white, bevel=0.002), kit.box((0.014, 0.022, 0.018), (0.160, 0.132, -0.036), mat=red, bevel=0.002), kit.box((0.014, 0.022, 0.018), (0.160, 0.104, -0.036), mat=red, bevel=0.002)] + [kit.box((0.012, 0.012, 0.009), (0.158, -0.145 + 0.032 * i, 0.012), mat=red if i % 3 else white, bevel=0) for i in range(8)]
        self.solid.append((kit.join(head), "head"))
        chest = [kit.box((0.17, 0.46, 0.045), (0.02, 0, 0.10), (6, 0, 0), mat=case, bevel=0.004), kit.box((0.15, 0.44, 0.045), (0.03, 0.01, -0.02), (-9, 4, 0), mat=pale, bevel=0.004), kit.box((0.05, 0.62, 0.035), (-0.05, 0, 0.17), (4, 0, 0), mat=case, bevel=0.004)] + [kit.box((0.014, 0.014, 0.011), (0.112, -0.18 + 0.045 * i, 0.12 + 0.0047 * i), mat=red if i in (1, 2, 6) else white, bevel=0) for i in range(8)] + [kit.box((0.010, 0.012, 0.010), (0.108, -0.14 + 0.07 * i, -0.004 - 0.006 * i), mat=red, bevel=0) for i in range(4)]
        self.solid.append((kit.join(chest), "chest")); hips = [kit.box((0.13, 0.26, 0.05), (0, 0, -0.03), (0, 8, 10), mat=case, bevel=0.004), kit.box((0.01, 0.014, 0.01), (0.075, -0.05, 0.0), mat=red, bevel=0)]; self.solid.append((kit.join(hips), "hip"))
        self.solid = [(o, points(o.data), j) for o, j in self.solid]
        self.tips = [k for k, s in enumerate(self.strands) if s["tail"] > 0.2]; plug = kit.paint("plug", (0.34, 0.34, 0.32)); one = points((b := kit.box((0.011, 0.011, 0.022), mat=plug, bevel=0)).data); f = [tuple(p.vertices) for p in b.data.polygons]; kit.drop(b); self.plug = one
        self.plugs = kit._mesh("plugs", np.tile(one, (len(self.tips), 1)) + r.normal(size=(len(self.tips) * len(one), 3)) * 0.001, [tuple(v + i * len(one) for v in q) for i in range(len(self.tips)) for q in f], plug)
        self.objects = [self.obj, self.plugs] + [o for o, _, _ in self.solid]; self.fall = r.normal(size=(len(self.strands), 8, 3)); self.lag = r.uniform(0, 0.25, len(self.strands))

    # x y z pitch yaw roll of the body; hp hy hr of the head; lh rh: x y z of the wrist from its place; lf rf: x y z of the foot, t its toe; heap 0..1; red white lights
    def pose(self, q, t=0.0):
        g = lambda n, d=0.0: float(q.get(n, d)); move = np.array([g("x"), g("y"), g("z")]); B = turn(g("pitch"), g("yaw"), g("roll")); hip = np.array([0, 0, 1.12]) + move; J = {"hip": hip}
        at = lambda x, y, z: hip + B @ np.array([x, y, z]); C = B @ turn(g("bend"), g("wring")); chest = at(0.02, 0, 0.34) + C @ np.array([0, 0, 0.26]); top = lambda x, y, z: chest + C @ np.array([x, y, z])
        J |= {"belly": at(0.05, 0, 0.14), "waist": at(0.01, 0, 0.32), "chest": chest, "neck": top(0.05, 0, 0.27)}; H = C @ turn(g("hp"), g("hy"), g("hr")); head = J["neck"] + H @ np.array([0.07, 0, 0.17]); J |= {"head": head, "crown": head + H @ np.array([-0.05, 0, 0.12]), "nape": head + H @ np.array([-0.20, 0, 0.0]), "back": top(-0.20, 0, 0.05), "drape": top(-0.24, 0, -0.35)}
        for s, y in (("l", 1), ("r", -1)):
            J[s + "hip"] = at(0, 0.11 * y, -0.03); J[s + "foot"] = foot = np.array([0.02, 0.17 * y, 0.05]) + [g(s + "fx"), g(s + "fy"), g(s + "fz")]; knee, foot = reach(J[s + "hip"], foot, 0.56, 0.56, B @ [1, 0.12 * y, 0]); J[s + "foot"] = foot
            J[s + "knee"], J[s + "thigh"], J[s + "shin"] = knee, (knee + J[s + "hip"]) / 2, (knee + foot) / 2 + B @ [-0.02, 0, 0]; a = rad(g(s + "ft")); J[s + "toe"] = foot + [0.13 * math.cos(a), 0.02 * y, -0.035 + 0.13 * math.sin(a)]
            J[s + "shoulder"] = sh = top(-0.01, 0.29 * y, 0.17); wrist = sh + np.array([0.12, 0.10 * y, -0.98]) + [g(s + "hx"), g(s + "hy") * y, g(s + "hz")]; elbow, wrist = reach(sh, wrist, 0.52, 0.52, C @ [-1, 0.45 * y, 0]); J |= {s + "elbow": elbow, s + "wrist": wrist, s + "arm": (sh + elbow) / 2, s + "fore": (elbow + wrist) / 2}
            d = wrist - elbow; d /= np.linalg.norm(d); d = d * (1 - g("slack", 0.55)) + np.array([0, 0, -1]) * g("slack", 0.55); J[s + "hand"] = wrist + d / np.linalg.norm(d) * 0.16
        up = np.array([0, 0, 1.0]); lines = []; heap = g("heap")
        for k, s in enumerate(self.strands):
            pts = []; n = len(s["route"])
            for i, j in enumerate(s["route"]):
                if j == "sag": e0, e1 = J[s["route"][0]], J[s["route"][2]]; p = (e0 + e1) / 2 - up * s["other"] * (0.8 + 0.2 * math.sin(TAU * t + k)) + [0.05 * math.sin(TAU * t + k * 2), 0.05 * math.cos(TAU * t + k), 0]; pts.append(p + s["jit"][i]); continue
                if j in ("up1", "up2"): pts.append(J[s["route"][0]] + up * s["other"] * (0.5 if j == "up1" else 1.0) * (1 - heap) + s["jit"][i] * (1 + heap * 2) + [0.03 * math.sin(TAU * t + k), 0, 0]); continue
                p = J[j]; before, after = J.get(s["route"][max(i - 1, 0)], p), J.get(s["route"][min(i + 1, n - 1)], p); d = after - before; d /= max(np.linalg.norm(d), 1e-6); u = np.cross(d, [0.9, 0.1, 0.42]); u /= max(np.linalg.norm(u), 1e-6); v = np.cross(d, u); a = s["a"] + s["twist"] * i
                pts.append(p + (u * math.cos(a) + v * math.sin(a)) * s["wide"][i] + s["jit"][i])
            if s["tail"]:
                last, d = pts[-1], pts[-1] - pts[-2]; d /= max(np.linalg.norm(d), 1e-6)
                if s["route"][-1].endswith("toe"): e = last + np.array([-0.55 + 0.75 * math.cos(s["out"]), 0.75 * math.sin(s["out"]), 0]) * s["tail"]; e[2] = 0.012 if last[2] < 0.12 else last[2] - s["tail"] * 0.7
                else: e = last + (d * 0.6 + np.array([math.cos(s["out"]) * 0.45, math.sin(s["out"]) * 0.45, -0.5])) * s["tail"]
                pts.append(e)
            pts = np.array(pts)
            if heap:
                w = float(smooth((heap * 1.25 - self.lag[k]) / 1.0)); f = self.fall[k, :len(pts)]; r0 = 0.20 + 0.16 * np.abs(f[:, :1]); flat = np.stack([hip[0] + (pts[:, 0] - hip[0]) * 0.55 + f[:, 0] * 0.24 + 0.10, pts[:, 1] * 0.8 + f[:, 1] * 0.26, np.abs(f[:, 2]) * 0.085 + 0.02 + 0.10 * np.exp(-((pts[:, 0] - hip[0]) ** 2 + pts[:, 1] ** 2) * 8)], 1)
                pts = pts * (1 - w) + flat * w; pts[:, 2] = np.maximum(pts[:, 2], 0.012)
            lines.append(curve(pts[None], self.n)[0])
        L = np.array(lines); L[..., 2] = np.maximum(L[..., 2], 0.010); size = np.array([s["r"] for s in self.strands])[:, None] * np.ones(self.n)
        self.obj.data.vertices.foreach_set("co", rings(L, size, self.sides).astype("f").ravel()); self.obj.data.update()
        P = [];
        for k in self.tips: d = L[k, -1] - L[k, -3]; P.append(self.plug @ between(np.array([0, 0, 1.0]), d + [1e-4, 0, 0]).T + L[k, -1])
        self.plugs.data.vertices.foreach_set("co", np.concatenate(P).astype("f").ravel()); self.plugs.data.update(); h = float(smooth(heap * 1.1))
        for o, rest, j in self.solid:
            R = {"head": H, "chest": C, "hip": B}[j]; c = J[j]; lay = {"head": ([0.52, -0.20, 0.06], turn(-14, 40, 24)), "chest": ([0.05, 0.10, 0.16], turn(62, 20, 12)), "hip": ([-0.05, -0.05, 0.12], turn(20, 0, 30))}[j]
            if h: R = halfway(R, lay[1], h); c = c * (1 - h) + (np.array(lay[0]) + [hip[0], 0, 0]) * h
            v = rest @ R.T + c; v[:, 2] = np.maximum(v[:, 2], 0.005); o.data.vertices.foreach_set("co", v.astype("f").ravel()); o.data.update()
        for n in ("red", "white"): self.dials[n].outputs[0].default_value = g(n, 0.8)


def jerk(t, n, hold=0.45):
    """Time that runs in tugs, n in a round."""
    k = math.floor(t * n); f = t * n - k; return (k + float(smooth((f - hold * 0.5) / (1 - hold)))) / n


def splice():
    b = Tangle(); hang = {"bend": -10, "hp": -14, "hr": 16, "roll": 2, "lhx": 0.05, "rhx": 0.10, "rhz": 0.10, "lhz": 0.02, "z": -0.02, "lfx": 0.06, "rfx": -0.06}
    def idle(t):
        a = TAU * t; tug = bump(t, 0.38, 0.07) - 0.4 * bump(t, 0.52, 0.06); return plus(hang, {"y": 0.030 * math.sin(a), "roll": 2.5 * math.sin(a), "yaw": 5 * math.sin(a + 1), "hy": 22 * tug, "hr": -34 * tug + 4 * math.sin(a), "hp": 14 * tug, "rhz": 0.26 * tug, "rhx": 0.14 * tug, "lhx": 0.04 * math.sin(a), "lhy": 0.03 * math.sin(a + 1), "z": 0.012 * math.sin(2 * a), "red": 0.85 if (t * 8) % 4 < 2 else 0.35, "white": 0.9 if (t * 8) % 5 < 3 else 0.2})
    def step_(p, s):
        p %= 1
        if p < 0.60: return {s + "fx": 0.27 - 0.54 * p / 0.60}
        e = (p - 0.60) / 0.40; return {s + "fx": -0.27 + 0.54 * float(smooth(e * 1.15)), s + "fz": 0.24 * math.sin(math.pi * min(1, e)) ** 0.8, s + "ft": -70 * math.sin(math.pi * min(1, e * 1.05))}
    def walk(t):
        t2 = jerk(t, 4, 0.30); a = TAU * t2; return plus(hang, {"lfx": -0.06, "rfx": 0.06}, step_(t2, "l"), step_(t2 + 0.5, "r"), {"z": 0.035 * math.cos(2 * a), "roll": 6 * math.sin(a), "yaw": 9 * math.sin(a), "bend": -5 + 5 * math.cos(2 * a), "hr": 12 * math.sin(a + 0.8), "hp": 9 * math.cos(2 * a), "lhx": -0.17 * math.sin(a), "rhx": 0.17 * math.sin(a), "lhz": 0.20 * max(0, math.sin(a)), "rhz": 0.20 * max(0, -math.sin(a)), "red": 0.85 if (t * 10) % 5 < 3 else 0.3, "white": 0.9 if (t * 10) % 4 < 2 else 0.25})
    haul = {"x": -0.10, "z": 0.07, "bend": 16, "pitch": 7, "hp": 34, "hr": -8, "lhx": 0.02, "lhz": 1.72, "lhy": 0.02, "rhx": -0.05, "rhz": 1.86, "rhy": 0.05, "lfx": 0.05, "rfx": -0.05, "lft": -40, "rft": -40, "slack": 0.9, "red": 1.0, "white": 0.2}
    lash = {"x": 0.24, "z": -0.13, "bend": -34, "pitch": -16, "hp": -6, "hr": 6, "lhx": 0.92, "lhz": 0.42, "lhy": -0.18, "rhx": 0.98, "rhz": 0.30, "rhy": -0.16, "lfx": 0.34, "rfx": -0.14, "slack": 0.05, "red": 1.0, "white": 1.0}
    after = plus(lash, {"bend": -10, "z": -0.05, "lhz": -0.34, "rhz": -0.26, "lhx": -0.30, "rhx": -0.38, "hp": -22, "slack": 0.5, "white": -0.6})
    attack = [(0, hang | {"red": 0.8, "white": 0.8}), (0.16, plus(hang, {"lhz": 0.65, "rhz": 0.80, "hp": 10, "bend": 8, "red": 0.8, "white": 0.4})), (0.24, haul), (0.36, plus(haul, {"z": 0.02, "hp": 6, "x": -0.03})), (0.46, lash), (0.60, after), (0.80, plus(hang, {"x": 0.08, "lhx": 0.2, "rhx": 0.2, "red": 0.8, "white": 0.4})), (1.0, hang | {"red": 0.8, "white": 0.8})]
    jolt = {"x": -0.14, "z": -0.04, "bend": 22, "pitch": 8, "roll": -10, "yaw": 20, "hp": 26, "hr": -40, "hy": 24, "lhx": 0.45, "lhz": 0.45, "lhy": 0.30, "rhx": 0.35, "rhz": 0.70, "rhy": 0.32, "lfx": 0.10, "rfx": -0.10, "slack": 0.1, "red": 1.0, "white": 1.0}
    hit = [(0, jolt), (1.0, hang | {"red": 0.8, "white": 0.8})]
    drop = {"z": -0.55, "bend": -30, "pitch": -10, "hp": -50, "hr": 30, "lfx": 0.22, "rfx": -0.10, "lhx": 0.15, "rhx": 0.10, "slack": 1.0, "heap": 0.45, "red": 0.7}
    down = {"z": -0.95, "bend": -50, "pitch": -20, "hp": -60, "hr": 40, "lfx": 0.25, "rfx": -0.12, "lhz": 0.5, "rhz": 0.5, "slack": 1.0, "heap": 1.0}
    die = [(0, jolt), (0.18, plus(jolt, {"hp": 10, "z": 0.05, "white": -1})), (0.45, drop), (0.72, down | {"red": 0.5}), (0.86, down | {"red": 0.05}), (1.0, down | {"red": 0.22})]
    return b, {"idle": (idle, 4, 3.6, True), "walk": (walk, 7, 7 * 0.8 / 0.9, True, 0.9), "attack": (attack, 7, 8, False, {"hit": 0.43}), "hit": (hit, 2, 7, False), "die": (die, 5, 6.7, False)}


# ---------------------------------------------------------------- the Orchard

SLEEPERS = ("Business_Male_06", "Female_Adult_02", "Business_Male_07", "Female_Adult_08")
VIEW = -45


def sleeper(name):
    """An avatar as a rig, with points strewn over it that carry the colour of its photographs."""
    import avatars
    avatars.ROOM = SRC / "people"; files = avatars.avatar(name); a = Rig(files[0], "Bip01", 1.0, 0); me = a.skin.obj.data; r = np.random.default_rng(4)
    uv = np.empty(len(me.loops) * 2, "f"); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2) % 1; tri, loops = triangles(me); of = np.empty(len(tri), "i"); me.loop_triangles.foreach_get("material_index", of); keep, T, B, C = [], [], [], []
    for k, m in enumerate(me.materials):
        f = next((f for f in files if f.name.endswith("_color.png") and any(w in f.name and w in m.name.lower() for w in ("body", "head"))), None); on = np.flatnonzero(of == k)
        if not f or not len(on): continue
        q = a.skin.rest[tri[on]]; area = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2; t = np.repeat(on, np.ceil(area / 1.6e-4).astype(int)); b = r.dirichlet((1, 1, 1), len(t)); at = np.einsum("nk,nki->ni", b, uv[loops[t]])
        px = kit.read(f)[..., :3]; h, w = px.shape[:2]; keep.append(tri[on]); T.append(tri[t]); B.append(b); C.append(kit.linear(px[np.clip(((1 - at[:, 1]) * h).astype(int), 0, h - 1), np.clip((at[:, 0] * w).astype(int), 0, w - 1)]))
    a.tri, a.strewn, a.share_, a.col = map(np.concatenate, (keep, T, B, C)); bpy.data.objects.remove(a.skin.obj); return a


def posture(a, aim, lean=(0, 0, 0), head=(0, 0, 0), bow=0):
    """Points of a person whose limbs point along `aim` (joint: direction), in the frame of the person."""
    G = np.zeros((len(a.names), 4, 4)); child = {"upperarm": "forearm", "forearm": "hand", "thigh": "calf", "calf": "foot"}
    for i, n in enumerate(a.names):
        up = about(a.at[a.id["pelvis"]], turn(*lean)) if a.up[i] < 0 else G[a.up[i]]; G[i] = up
        if n in aim: c = a.id[n.split()[0] + " " + child[n.split()[1]]]; R = up[:3, :3]; new = between(R @ (a.at[c] - a.at[i]), np.array(aim[n], float)) @ R; here = R @ a.at[i] + up[:3, 3]; G[i] = np.eye(4); G[i][:3, :3] = new; G[i][:3, 3] = here - new @ a.at[i]
        elif n in ("spine1", "spine2"): G[i] = up @ about(a.at[i], turn(bow))
        elif n in ("neck", "head"): G[i] = up @ about(a.at[i], turn(*(v / 2 for v in head)))
    v = np.concatenate([a.skin.rest, np.ones((len(a.skin.rest), 1))], 1); out = np.zeros((len(v), 3))
    for k in range(4): out += np.einsum("nij,nj->ni", G[a.skin.j[:, k]][:, :3, :], v) * a.skin.w[:, k, None]
    return out, {n: G[a.id[n]][:3, :3] @ a.at[a.id[n]] + G[a.id[n]][:3, 3] for n in ("l hand", "r hand", "l foot", "r foot", "head", "pelvis")}


class Grove:
    """Eleven people and one tree. One facing: it is rooted and has no front."""
    dirs, crisp, most = 1, 0.0, 2300

    def __init__(self):
        r = np.random.default_rng(11); people = [sleeper(n) for n in SLEEPERS]; polar = lambda deg, rad_, z: np.array([rad_ * math.cos(rad(deg)), rad_ * math.sin(rad(deg)), z])
        # azimuth from the viewer, distance, height of the feet, arms (out, up) left and right, bend of the back, turn of the head, lean
        cast = [(-4, 0.66, -0.34, (0.25, 1.0), (0.10, 1.0), -14, (-20, 30), 4), (52, 0.70, -0.12, (0.50, 0.85), (0.15, 1.0), 10, (10, -50), -6), (-56, 0.70, -0.20, (0.10, 1.0), (0.60, 0.80), -8, (-30, 50), -4), (104, 0.62, 0.00, (0.55, 0.80), (0.75, 0.55), 6, (0, 40), -8), (-108, 0.60, -0.05, (0.80, 0.50), (0.45, 0.90), 12, (15, -30), -10),
                (24, 0.44, 1.52, (0.55, 0.85), (0.20, 1.0), 8, (-25, -40), -8), (-32, 0.42, 1.74, (0.15, 1.0), (0.70, 0.75), 14, (10, 50), -10), (84, 0.40, 1.62, (0.85, 0.55), (0.55, 0.85), -10, (-20, 30), -16), (-88, 0.40, 1.48, (0.60, 0.80), (0.95, 0.40), 10, (0, -40), -18),
                (8, 0.30, 3.05, (0.90, 0.62), (0.75, 0.70), 12, (20, 25), -6), (150, 0.28, 2.95, (0.8, 0.7), (0.9, 0.5), 10, (10, 20), -10)]
        P, D, C, T, W, hands, at = [], [], [], [], [], [], 0
        for k, (deg, dist, z, la, ra, bow, head, lean) in enumerate(cast):
            a = people[k % 4]; wild = lambda: r.normal() * 0.10
            aim = {"l upperarm": (0.25 + wild(), la[0], la[1]), "l forearm": (0.05 + wild(), la[0] * 0.8, la[1] * 1.3), "r upperarm": (0.25 + wild(), -ra[0], ra[1]), "r forearm": (0.05 + wild(), -ra[0] * 0.8, ra[1] * 1.3), "l thigh": (0.10 + wild(), 0.08, -1), "l calf": (-0.12 + wild(), 0.0, -1), "r thigh": (0.22 + wild(), -0.08, -1), "r calf": (-0.35 + wild(), 0.0, -1)}
            v, J = posture(a, aim, (lean, 0, r.normal() * 5), (head[0], head[1], r.normal() * 8), bow); face = turn(0, VIEW + deg + 180 + r.normal() * 14); move = polar(VIEW + deg, dist, z); tall = r.uniform(0.97, 1.06); put = lambda q: (np.asarray(q) * tall) @ face.T + move
            limb = np.zeros(len(v)); [limb.__iadd__(a.share(f"{s} {n}") * w) for s in "lr" for n, w in (("forearm", 0.45), ("hand", 1.0), ("calf", 0.65), ("foot", 1.0))]; [limb.__iadd__(a.share(f"{s} finger*")) for s in "lr"]
            v = put(v); spread = lambda x: np.einsum("nk,nk...->n...", a.share_, x[a.strewn]); P.append(v); D.append(spread(v)); C.append(a.col); T.append(a.tri + at); W.append(spread(np.clip(1 - limb, 0, 1))); at += len(v); hands += [(put(J["l hand"]), k), (put(J["r hand"]), k)]
        P, D, C, T, W = map(np.concatenate, (P, D, C, T, W)); body = kit._mesh("people", P, T, None); lines, self.twigs = [], []
        for i in range(17):
            deg = i * 360 / 17 + r.normal() * 6; far = r.uniform(1.35, 2.25); top = r.uniform(4.9, 5.9); tw = r.choice([1, 1, -1]) * r.uniform(40, 95); bend = lambda k: deg + tw * k
            path = [polar(deg - 14, far, -0.06), polar(deg - 5, far * 0.62, 0.09), polar(deg, 0.72, 0.30), polar(bend(0.1), 0.46, 0.95), polar(bend(0.4), 0.37, 1.9), polar(bend(0.7), 0.28, 2.9), polar(bend(0.9), 0.24, 3.75), polar(bend(1.0), 0.70, 4.45 + r.normal() * 0.2), polar(bend(1.05), r.uniform(1.2, 1.9), top - 0.35), polar(bend(1.1), r.uniform(1.6, 2.35), top)]
            lines.append((np.array(path), np.array([0.030, 0.075, 0.13, 0.15, 0.13, 0.115, 0.105, 0.070, 0.042, 0.018]) * r.uniform(0.75, 1.15)))
        lines.append((np.array([[0, 0, -0.1], [0.02, 0, 1.0], [-0.03, 0.02, 2.0], [0, 0, 3.0], [0, 0, 4.0]]), np.array([0.50, 0.38, 0.30, 0.24, 0.10])))
        for h, k in hands:
            out = h * [1, 1, 0]; out = out / max(np.linalg.norm(out), 0.05); L = r.uniform(0.9, 1.6) if h[2] > 2.4 else r.uniform(0.5, 1.0); side = np.array([-out[1], out[0], 0]) * r.normal() * 0.5
            lines.append((np.array([h - [0, 0, 0.12], h + out * 0.04, h + (out * 0.35 + side * 0.3 + [0, 0, 0.55]) * L * 0.6, h + (out * 0.75 + side + [0, 0, 0.72]) * L, h + (out * 1.15 + side + [0, 0, 0.70]) * L * 1.15]), np.array([0.050, 0.046, 0.036, 0.024, 0.010])))
        V, F, at = [], [], 0; dense = []
        for path, w in lines:
            n = 8 * len(path); L = curve(path[None], n)[0]; w = np.interp(np.linspace(0, len(w) - 1, n), np.arange(len(w)), w); L = L + np.stack([field(L, 2.4, 3 + i) for i in range(3)], 1) * 0.10 * np.clip(w / 0.1, 0.3, 1)[:, None]; ring = rings(L, w * (1 + 0.16 * field(L, 9, 2)), 10); V.append(ring.reshape(-1, 3)); F += tube_faces(n, 10, at); at += n * 10; dense.append((L, w))
        wood = kit._mesh("wood", np.concatenate(V), F, None); whole = kit.join([body, wood], "tree")
        rm = whole.modifiers.new("r", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = 0.0165; rm.use_smooth_shade = True; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(whole.evaluated_get(dg)); bpy.data.objects.remove(whole); tree = bpy.data.objects.new("tree", me); bpy.context.scene.collection.objects.link(tree)
        p = points(me); n = normals(me); from mathutils.kdtree import KDTree
        kd = KDTree(len(D)); [kd.insert(v, i) for i, v in enumerate(D)]; kd.balance(); hit = [kd.find(v) for v in p]; idx, d = np.array([h[1] for h in hit]), np.array([h[2] for h in hit]); flesh = step(d, 0.030, 0.016) * W[idx]; flesh = np.clip(flesh * 1.5 - 0.42 + 0.55 * field(p, 3.6, 4), 0, 1)
        ridges = np.stack([field(p * [1, 1, 0.22], 26, 5 + i) for i in range(2)], 1); p += n * ((1 - flesh) * (0.010 * ridges[:, 0] + 0.006 * ridges[:, 1]))[:, None]; me.vertices.foreach_set("co", p.astype("f").ravel()); me.update()
        me.materials.clear(); me.materials.append(self.bark()); attribute(me, "col", np.concatenate([C[idx], np.ones((len(p), 1))], 1), "FLOAT_COLOR"); attribute(me, "flesh", flesh); kit.rest(tree)
        # thin wood and fruit
        V, F, at, hang = [], [], 0, []; tips = [(L, w) for L, w in dense if L[-1, 2] > 2.0 and w[-1] < 0.03]
        for L, w in tips:
            for _ in range(int(r.integers(5, 9))):
                i = int(r.uniform(0.55, 0.99) * (len(L) - 1)); a = L[i]; out = a * [1, 1, 0]; out /= max(np.linalg.norm(out), 0.1); d = out * r.uniform(0.2, 0.9) + r.normal(size=3) * 0.55 + [0, 0, r.uniform(-0.1, 0.6)]; d /= np.linalg.norm(d); S = r.uniform(0.30, 0.85); kink = r.normal(size=3) * 0.18
                q = curve(np.array([a, a + d * S * 0.4 + kink * S, a + d * S * 0.75 + [0, 0, 0.04], a + d * S + kink * S * 0.8])[None], 9)[0]; V.append(rings(q, np.linspace(min(w[i], 0.019), 0.005, 9), 5).reshape(-1, 3)); F += tube_faces(9, 5, at); at += 45; hang.append(q[-1])
                for m in range(2): e = r.normal(size=3) * 0.6 + d * 0.6 + [0, 0, 0.2]; j = int(r.integers(3, 8)); s = np.linspace(0, 1, 5)[:, None] * e / np.linalg.norm(e) * r.uniform(0.12, 0.34) + q[j]; V.append(rings(s, np.linspace(0.006, 0.003, 5), 4).reshape(-1, 3)); F += tube_faces(5, 4, at); at += 20
        twigs = kit._mesh("twigs", np.concatenate(V), F, me.materials[0], 180); attribute(twigs.data, "flesh", np.zeros(at)); kit.rest(twigs)
        hang = np.array(hang); pick = [];
        for i in r.permutation(len(hang)):
            if hang[i, 2] > 2.3 and all(np.linalg.norm(hang[i] - hang[j]) > 0.34 for j in pick): pick.append(i)
            if len(pick) == 44: break
        self.stem = hang[pick]; self.big = np.where(np.arange(len(pick)) < 7, r.uniform(0.15, 0.20, len(pick)), r.uniform(0.055, 0.115, len(pick))); self.drop = r.uniform(0.05, 0.22, len(pick)); self.phase = r.random(len(pick)); self.fruits(r)
        crust = []; top = np.flatnonzero((n[:, 2] > 0.25) & (field(p, 2.2, 9) > 0.25) & (p[:, 2] < 4.6))
        for i in r.choice(top, 340): L = r.uniform(0.05, 0.17) * (1.6 if p[i, 2] < 0.6 else 1); crust.append((p[i] - n[i] * 0.02, n[i] + r.normal(size=3) * 0.45 + [0, 0, 0.3], L, 0.007 + L * 0.13))
        v, f, piece = shards(crust, 5, 5, 0.6); glass = kit._mesh("crust", v, f, self.glass, 8); attribute(glass.data, "tip", np.tile([*([0.0] * 5), *([0.4] * 5), 1.0], len(crust))); attribute(glass.data, "phase", np.repeat(r.random(len(crust)), 11)); kit.rest(glass)
        self.still = [(tree, p, None), (twigs, np.concatenate(V), None), (glass, v, np.array([c[0] for c in crust])[piece])]; self.objects = [tree, twigs, glass, self.fruit, self.stems, self.seeds]

    def bark(self):
        m = kit.paint("bark", (0.03, 0.03, 0.03), vary=0); t, p = kit.Tree(m), kit.principled(m); at = t.node("Attribute", 1, {"attribute_name": "rest"}); self.clock, self.heat = [], []
        def dial(v, box, tree=t): n = tree.t.nodes.new("ShaderNodeValue"); n.outputs[0].default_value = v; box.append(n); return n.outputs[0]
        self.dial = dial; long = t.node("Mapping", Vector=at, Scale=(1, 1, 0.16)); ridge, fine, big = t.noise(long, 17.0, 3.0), t.noise(at, 40.0, 2.0), t.noise(at, 2.6, 4.0)
        wood = t.mix(ridge, (0.009, 0.009, 0.010, 1), (0.050, 0.047, 0.045, 1)); wood = t.mix(t.mul(t.ramp(big, 0.52, 0.68), 0.55), wood, (0.026, 0.036, 0.036, 1)); cloth = t.node("HueSaturation", Saturation=0.42, Value=0.48, Color=t.node("Attribute", 0, {"attribute_name": "col"})); cloth = t.mix(1.0, cloth, t.mix(t.noise(at, 5.0, 4.0), (0.62, 0.58, 0.50, 1), (0.98, 1.0, 0.96, 1)), "MULTIPLY"); cloth = t.mix(t.mul(t.ramp(t.noise(at, 11.0, 4.0), 0.44, 0.66), 0.80), cloth, wood)
        flesh = t.node("Attribute", 2, {"attribute_name": "flesh"}); t.put(p.inputs["Base Color"], t.mix(flesh, wood, cloth)); web = t.math("SUBTRACT", 1.0, t.ramp(t.node("TexVoronoi", 0, {"feature": "DISTANCE_TO_EDGE"}, Vector=t.node("Mapping", Vector=at, Scale=(1, 1, 0.35)), Scale=4.5), 0.0, 0.030)); z = t.xyz(at, 2)
        zone = t.mul(t.ramp(t.noise(at, 2.4, 3.0), 0.53, 0.68), t.math("MAXIMUM", t.ramp(z, 1.6, 0.0), t.ramp(z, 2.4, 3.8))); beat = t.math("SINE", t.math("SUBTRACT", t.mul(dial(0, self.clock), TAU), t.mul(z, 1.3))); beat = t.math("ADD", 0.62, t.mul(beat, 0.38))
        t.put(p.inputs["Emission Color"], (0.14, 0.46, 0.38, 1)); t.put(p.inputs["Emission Strength"], t.mul(t.mul(t.mul(web, zone), beat), t.mul(0.45, dial(0.8, self.heat)))); t.put(p.inputs["Normal"], t.node("Bump", Strength=0.7, Distance=0.02, Height=t.math("ADD", ridge, t.mul(fine, 0.3)))); return m

    def lit(self, name, deep, bright, base, tip, alpha=1.0):
        m = kit.paint(name, deep, vary=0, alpha=alpha); t, p = kit.Tree(m), kit.principled(m); face = t.node("LayerWeight", 1, Blend=0.45); tips = t.node("Attribute", 2, {"attribute_name": "tip"}); ph = t.node("Attribute", 2, {"attribute_name": "phase"}); beat = t.math("ADD", 0.70, t.mul(t.math("SINE", t.mul(t.math("ADD", self.dial(0, self.clock, t), ph), TAU)), 0.30))
        t.put(p.inputs["Base Color"], t.mix(face, (*deep, 1), (*bright, 1))); t.put(p.inputs["Emission Color"], t.mix(tips, (0.05, 0.15, 0.13, 1), (0.42, 0.80, 0.66, 1))); t.put(p.inputs["Emission Strength"], t.mul(t.mul(t.math("ADD", base, t.mul(t.mul(tips, tips), t.mul(t.math("SUBTRACT", 1.0, t.mul(face, 0.7)), tip))), beat), self.dial(0.8, self.heat, t))); return m

    def fruits(self, r):
        self.glass = self.lit("lattice", (0.045, 0.068, 0.063), (0.250, 0.315, 0.290), 0.0, 0.14); skin = self.lit("fruit", (0.040, 0.066, 0.060), (0.200, 0.270, 0.246), 0.02, 0.85); seed = kit.paint("seed", (0.010, 0.022, 0.024)); n, S = 9, 9; prof = np.array([(0.10, 1.25), (0.16, 1.02), (0.42, 0.72), (0.78, 0.30), (0.98, -0.18), (0.94, -0.58), (0.66, -0.92), (0.30, -1.10), (0.04, -1.16)])
        a = np.arange(S) * TAU / S; one = np.stack([(prof[:, :1] * np.cos(a)).ravel(), (prof[:, :1] * np.sin(a)).ravel(), np.repeat(prof[:, 1], S)], 1); k = len(self.stem); self.shape = np.stack([one * (1 + r.normal(size=(len(one), 1)) * 0.05) * [1, 1, r.uniform(0.95, 1.35)] for _ in range(k)]); f = [tuple(v + i * len(one) for v in q) for i in range(k) for q in tube_faces(n, S)]
        self.fruit = kit._mesh("fruit", self.shape.reshape(-1, 3), f, skin, 25); low = np.clip((0.7 - one[:, 2]) / 1.5, 0, 1); attribute(self.fruit.data, "tip", np.tile(low, k)); attribute(self.fruit.data, "phase", np.repeat(self.phase, len(one)))
        self.stems = kit._mesh("stems", np.zeros((k * 8, 3)) + r.normal(size=(k * 8, 3)), [q for i in range(k) for q in tube_faces(2, 4, i * 8)], seed, 180); ball = np.stack([(np.array([0.0, 0.5, 0.62, 0.4, 0.0])[:, None] * np.cos(a)).ravel(), (np.array([0.0, 0.5, 0.62, 0.4, 0.0])[:, None] * np.sin(a)).ravel(), np.repeat([0.45, 0.2, -0.2, -0.6, -0.8], S)], 1); self.core = ball
        self.seeds = kit._mesh("seeds", np.tile(ball, (7, 1)), [tuple(v + i * len(ball) for v in q) for i in range(7) for q in tube_faces(5, S)], seed, 180)

    def bend(self, P, q, t):
        """Where the tree carries a point. open: boughs up (+) or down (-); twist; lean falls towards the right of the screen; roots lift."""
        g = lambda n: float(q.get(n, 0)); p = P.copy(); r = np.hypot(p[:, 0], p[:, 1]); a = np.arctan2(p[:, 1], p[:, 0]); z = p[:, 2]
        bough = smooth((r - 0.30) / 1.1) * smooth((z - 2.7) / 1.1); r = r * (1 + (0.016 * math.sin(TAU * t) + 0.02 * g("swell")) * step(z, 4.2, 3.0) * step(z, 0.2, 0.9)); th = np.radians(g("open") + 1.6 * np.sin(TAU * t + a * 2)) * bough; dr, dz = r - 0.30, z - 3.35; r, z = np.where(bough > 0, 0.30 + dr * np.cos(th) - dz * np.sin(th), r), np.where(bough > 0, 3.35 + dr * np.sin(th) + dz * np.cos(th), z); r = np.where(r < 0, 0, r)
        root = smooth((np.hypot(P[:, 0], P[:, 1]) - 0.75) / 0.7) * step(P[:, 2], 0.7, 0.3); z = z + root * g("roots") * 0.34; a = a + np.radians(g("twist")) * np.clip(P[:, 2] / 5.5, 0, 1.1) ** 1.2
        h = np.clip(P[:, 2] / 5.5, 0, 1.1) ** 1.7; x, y = r * np.cos(a) + h * (0.055 * math.sin(TAU * t) + g("shove")), r * np.sin(a) + h * (0.045 * math.cos(TAU * t) - g("shove") * 0.3); z = z + g("rise") * step(P[:, 2], 0.3, 1.4)
        if q.get("lean"):
            s = np.linspace(-0.3, 7, 220); ang = rad(g("lean")) * smooth((s - 0.25) / g("hinge")); X = np.cumsum(np.sin(ang)) * (s[1] - s[0]); Z = np.cumsum(np.cos(ang)) * (s[1] - s[0]) - 0.3; X -= np.interp(0, s, X); Z += 0 - np.interp(0, s, Z); across, along = np.array([1, 1]) / math.sqrt(2), np.array([1, -1]) / math.sqrt(2)
            u, w = x * across[0] + y * across[1], x * along[0] + y * along[1]; b = np.interp(z, s, ang); u, z = np.interp(z, s, X) + u * np.cos(b), np.interp(z, s, Z) - u * np.sin(b); x, y = u * across[0] + w * along[0], u * across[1] + w * along[1]
        flat = g("flat"); z = np.where(z < 0.0, np.maximum(z, -0.05) if flat < 0.01 else z * (0.10 * (1 - flat)), z); z = np.where(z > 0.45, 0.45 + (z - 0.45) * (1 - 0.72 * flat), z); return np.stack([x, y, z], 1)

    def pose(self, q, t=0.0):
        g = lambda n, d=0.0: float(q.get(n, d))
        for n in self.clock: n.outputs[0].default_value = t
        for n in self.heat: n.outputs[0].default_value = g("heat", 0.8)
        for o, rest, root in self.still:
            v = self.bend(rest, q, t)
            if root is not None: v = self.bend(root, q, t) + (rest - root)
            o.data.vertices.foreach_set("co", v.astype("f").ravel()); o.data.update()
        a = self.bend(self.stem, q, t); k = len(a); swing = np.stack([np.sin(TAU * (t + self.phase)) * 0.10, np.cos(TAU * (t + self.phase)) * 0.08, -np.ones(k)], 1) + np.array([g("fling") * 1.0, 0, 0]) + self.stem * [1, 1, 0] * g("fling") * 0.5; swing /= np.linalg.norm(swing, axis=1, keepdims=True); size = self.big * np.where(np.arange(k) % 3 == 0, 1 - g("thrown"), 1); c = a + swing * (self.drop + size * 1.1)[:, None]
        fall = np.clip(g("shed") * 1.5 - self.phase * 0.5, 0, 1); ground = size * 0.75; c[:, 2] = np.maximum(c[:, 2] * (1 - fall ** 2) + ground * fall ** 2, ground); c[:, :2] += (self.stem[:, :2] * 0.12 + 0.1 * np.sin(self.phase * 40)[:, None]) * fall[:, None]; squash = np.stack([1 + 0.25 * fall, 1 + 0.25 * fall, 1 - 0.35 * fall], 1)
        self.fruit.data.vertices.foreach_set("co", (self.shape * (size[:, None] * squash)[:, None, :] + c[:, None]).astype("f").ravel()); self.fruit.data.update(); self.seeds.data.vertices.foreach_set("co", (self.core[None] * (size[:7, None] * squash[:7])[:, None, :] * 1.62 * 0.5 + c[:7, None]).astype("f").ravel()); self.seeds.data.update()
        top = a * (1 - fall[:, None]) + c * fall[:, None]; self.stems.data.vertices.foreach_set("co", rings(np.stack([top, c + [0, 0, 0.001]], 1), 0.004, 4).astype("f").ravel()); self.stems.data.update()


def orchard():
    b = Grove()
    def idle(t): return {"heat": 0.75 + 0.12 * math.sin(TAU * t)}
    up = {"open": 34, "twist": 22, "swell": 1.8, "roots": 0.7, "rise": 0.16, "heat": 1.15}; still = {"heat": 0.75}
    slam = {"open": -46, "twist": -26, "swell": -1.5, "roots": -0.05, "rise": -0.10, "heat": 1.6, "fling": 1.0}
    attack = [(0, still), (0.24, up), (0.36, plus(up, {"open": 7, "twist": 5, "heat": 0.25})), (0.46, slam), (0.58, plus(slam, {"open": 14, "thrown": 1, "heat": -0.6, "fling": -0.5})), (0.80, {"open": -10, "twist": -6, "thrown": 1, "heat": 0.6}), (0.92, {"open": -3, "thrown": 0.6, "heat": 0.7}), (1.0, still)]
    hit = [(0, {"shove": 0.34, "open": -12, "twist": 12, "heat": 1.5, "fling": 0.5}), (1.0, {"shove": -0.10, "open": 4, "twist": -4, "heat": 1.0})]
    # Lullaby reaches out low and wide and then gathers; chord closes, burns bright and bursts; shatter shakes the crown.
    lullaby = [(0, {"open": -10, "heat": 0.55}), (0.25, {"open": -30, "twist": 8, "roots": 0.4, "heat": 0.75, "fling": 0.4}), (0.5, {"open": -52, "twist": 14, "roots": 0.8, "rise": -0.06, "heat": 1.0, "fling": 0.9}), (0.75, {"open": 32, "twist": -18, "swell": 1.5, "heat": 1.5, "fling": -0.6}), (1.0, {"open": 10, "twist": -4, "heat": 0.8})]
    chord = [(0, {"open": 12, "heat": 0.6}), (0.25, {"open": 28, "twist": 8, "swell": 1.0, "rise": 0.08, "heat": 1.0}), (0.5, {"open": 42, "twist": 15, "swell": 2.2, "rise": 0.18, "roots": 0.5, "heat": 1.7}), (0.75, {"open": -34, "twist": -14, "swell": -1.0, "heat": 2.2, "fling": 1.0}), (1.0, {"open": -12, "twist": -4, "heat": 0.9})]
    shatter = [(0, {"open": 8, "twist": -16, "shove": 0.10, "heat": 0.8, "fling": -0.4}), (0.25, {"open": 3, "twist": 20, "shove": -0.12, "heat": 1.0, "fling": 0.8}), (0.5, {"open": 10, "twist": -24, "shove": 0.12, "heat": 1.3, "fling": -0.8}), (0.75, {"open": -22, "twist": 12, "thrown": 1, "heat": 1.6, "fling": 1.0}), (1.0, {"open": -6, "thrown": 1, "heat": 0.7})]
    die = [(0, {"shove": 0.25, "open": 14, "heat": 1.6, "hinge": 2.6}), (0.22, {"open": 26, "twist": 20, "heat": 1.2, "hinge": 2.6, "lean": 5}), (0.45, {"open": 4, "twist": 8, "heat": 0.8, "hinge": 2.4, "lean": 34, "shed": 0.25}), (0.66, {"open": -6, "twist": 4, "heat": 0.5, "hinge": 1.9, "lean": 84, "shed": 0.75, "flat": 0.5}), (0.84, {"open": 12, "heat": 0.3, "hinge": 1.8, "lean": 94, "shed": 1.0, "flat": 1.0}), (1.0, {"open": 12, "heat": 0.16, "hinge": 1.8, "lean": 94, "shed": 1.0, "flat": 1.0})]
    return b, {"idle": (idle, 6, 4, True), "walk": "idle", "attack": (attack, 10, 7, False), "hit": (hit, 2, 8, False), "die": (die, 7, 6, False),
        "lullaby": (lullaby, 5, 5, False, {"hit": 0.6, "part": "_c"}), "chord": (chord, 5, 5, False, {"hit": 0.6, "part": "_c"}), "shatter": (shatter, 5, 6, False, {"hit": 0.6, "part": "_c"})}


# ---------------------------------------------------------------- small life

class Rat:
    """A still scan, 30 cm with its tail, bent by hand."""
    def __init__(self):
        o = kit.ph_model("street_rat"); o.data.transform(__import__("mathutils").Matrix.Rotation(math.pi / 2, 4, "Z")); self.p = points(o.data); kit.rest(o); self.k = 2.1; self.objects = [o]
        for m in o.data.materials: over(m, lambda t, c, at: t.mix(t.mul(t.ramp(t.xyz(at, 2), 0.013, 0.005), 0.75), t.mix(1.0, c, (1.55, 1.48, 1.46, 1), "MULTIPLY"), (0.21, 0.185, 0.165, 1)))
        kit.weather(o, space="rest", wet=0.5, scale=20)

    def pose(self, q, t=0.0):
        g = lambda n, d=0.0: float(q.get(n, d)); p = self.p.copy(); x, y, z = p.T; tail = step(x, -0.034, -0.050); L = np.maximum(-0.036 - x, 0); front, hind = bump(x, 0.012, 0.012), bump(x, -0.022, 0.012); low = step(z, 0.012, 0.004) * (1 - tail); s = np.sign(y); head = step(x, 0.010, 0.024) * (1 - low * front)
        for w, ph in ((front, 0.0), (hind, 0.5)): a = TAU * (g("gait") * t + ph) + (s > 0) * (math.pi if g("gait") < 1.5 else 0.6); x += low * w * 0.011 * g("run") * np.cos(a); z += low * w * 0.006 * g("run") * np.maximum(0, np.sin(a))
        z += (1 - low) * (1 - tail) * (0.0025 * g("run") * math.sin(TAU * t * g("gait")) + g("up") * 0.013 * step(x, -0.03, 0.03)); z += head * g("nod") * 0.006; y += head * g("look") * 0.007 * step(x, 0.012, 0.04); y += L * (0.30 * np.sin(TAU * t * max(1, g("gait")) - L * 60) * (0.4 + g("run") * 0.4)); z += L * 0.10 * g("run") - tail * np.maximum(z - 0.004, 0) * 0.75 * (1 - g("run"))
        p = np.stack([x, y, z], 1)
        if g("roll"): p = (p - [0, 0, 0.015]) @ turn(0, 0, g("roll")).T; p[:, 2] += 0.015 + g("roll") / 90 * -0.001; p[:, 2] = np.maximum(p[:, 2], 0.0015)
        p = p * self.k + [0, 0, g("hop")]; o = self.objects[0]; o.data.vertices.foreach_set("co", p.astype("f").ravel()); o.data.update()


def rat():
    b = Rat(); idle = lambda t: {"nod": 0.5 * math.sin(TAU * 3 * t) * (t < 0.6), "look": math.sin(TAU * t) * 1.2, "up": 1.5 * bump(t, 0.45, 0.16)}
    return b, {"idle": (idle, 8, 6, True), "walk": (lambda t: {"run": 0.8, "gait": 1}, 6, 6 * 0.8 / 0.10, True, 0.10), "run": (lambda t: {"run": 1.3, "gait": 2, "hop": 0.012 * abs(math.sin(TAU * t))}, 6, 6 * 2.5 / 0.30, True, 0.30)}


class Crow:
    def __init__(self):
        self.rig = rig = Rig(source("Bird_Sparrow_01", "sparrow") / "Export/Bird_Sparrow_01.fbx", "sparrow", 1.9, 2); p = rig.skin.rest; top = p[:, 0].max(); beak = step(p[:, 0], top - 0.030, top - 0.022) * step(p[:, 2], 0.17, 0.19); p[:, 0] += beak * (p[:, 0] - top + 0.028) * 1.5; head = rig.share("head", "mouth"); c = rig.at[rig.id["head"]]; p += (c - p) * (head * 0.10)[:, None]
        rig.skin.rest = p; me = rig.skin.obj.data; me.vertices.foreach_set("co", p.astype("f").ravel()); kit.rest(rig.skin.obj); d = SRC / "Bird_Sparrow_01/Textures"; m = hide("feathers", d / "sparrow_color.tga", d / "sparrow_bump.tga", (0.5, 0.55, 0.65), 0.1, 0.6)
        over(m, lambda t, c, at: t.mix(0.90, c, t.mix(t.ramp(t.xyz(t.node("NewGeometry", 1), 2), 0.1, 0.8), t.mix(t.noise(at, 30.0), (0.018, 0.019, 0.024, 1), (0.042, 0.045, 0.055, 1)), t.mix(t.noise(at, 30.0), (0.042, 0.049, 0.066, 1), (0.078, 0.092, 0.120, 1))))); me.materials.clear(); me.materials.append(m); V, F = [], []
        def feather(root, deg, long, wide, lift):
            """A vane with a blunt tip, `deg` from straight out (0) to straight back (-90)."""
            d = np.array([math.sin(rad(deg)), math.cos(rad(deg)), 0]); side = np.array([d[1], -d[0], 0]) * wide / 2; k = len(V); r0 = np.array([*root, lift])
            for a, w in ((0, 0.8), (0.45, 1.0), (0.82, 0.95), (0.95, 0.65)): V.extend([r0 + d * long * a - side * w, r0 + d * long * a + side * w])
            V.append(r0 + d * long); F.extend([(k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2) for i in range(3)] + [(k + 6, k + 7, k + 8)])
        for i in range(8): f = i / 7; feather((-0.005 + 0.045 * f, 0.02 + 0.20 * f), -88 + 14 * f, 0.150 + 0.035 * f, 0.040, 0.0005 * i)
        for i in range(9): f = i / 8; feather((0.040 + 0.016 * f, 0.225 + 0.055 * f), -70 + 78 * f, 0.205 + 0.075 * math.sin(math.pi * (0.15 + 0.62 * f)), 0.034, 0.005 + 0.0005 * i)
        k = len(V); V += [np.array(v) for v in ((0.055, 0.0, 0.010), (0.062, 0.12, 0.014), (0.088, 0.235, 0.012), (0.070, 0.300, 0.009), (0.010, 0.290, 0.009), (-0.035, 0.18, 0.010), (-0.060, 0.02, 0.009))]; F.append(tuple(range(k, k + 7)))
        self.wing = np.array(V); black = kit.paint("wing", (0.034, 0.038, 0.049), vary=0.2); self.wings = [kit._mesh(f"wing{s}", self.wing, F, black, 180) for s in "lr"]; self.objects = [rig.skin.obj, *self.wings]

    def pose(self, q, t=0.0):
        g = lambda n, d=0.0: float(q.get(n, d)); a = self.rig; G = np.zeros((len(a.names), 4, 4)); root = about(a.at[a.id["spine"]], turn(g("pitch"), g("yaw"), g("roll")), (g("x"), g("y"), g("z"))); body = {"neck": turn(g("neck"), g("look") * 0.4), "head": turn(g("head"), g("look")), "mouth": turn(-g("caw")), "tail": turn(g("tail"))}
        for i, n in enumerate(a.names):
            up = root if a.up[i] < 0 else G[a.up[i]]; tuck = g("tuck") * (1 if n[2:] == "thigh" else -0.1 if n[2:] == "calf" else 0.6 if n[2:] == "foot" else 0); leg = g("lleg" if n[0] == "l" else "rleg") if n[2:] == "thigh" else 0; back = -g("pitch") if n[2:] == "thigh" and not g("tuck") else 0
            G[i] = up @ about(a.at[i], body.get(n, turn(leg + back - tuck * 72)))
        a.skin.pose(G, 0.0)
        for w, s in zip(self.wings, (1, -1)):
            f = g("flap"); v = self.wing.copy() * [1, 1 - g("fold") * 0.45, 1]; r = v[:, 1]; bendy = np.radians(f + (g("tip", f) - f) * smooth(r / 0.42)); v = np.stack([v[:, 0] - g("fold") * r * 0.5, r * np.cos(bendy), r * np.sin(bendy)], 1) * (1 if g("open") else 0); v[:, 1] *= s; v = v + a.at[a.id["spine1"]] + [0.02, 0.018 * s, 0.022]; v = v @ root[:3, :3].T + root[:3, 3]; v[:, 2] = np.maximum(v[:, 2], 0.004); w.data.vertices.foreach_set("co", v.astype("f").ravel()); w.data.update()


def crow():
    b = Crow(); peck = lambda t: bump(t, 0.55, 0.07) + bump(t, 0.75, 0.07); idle = lambda t: {"pitch": -46 * peck(t), "neck": -30 * peck(t), "head": -20 * peck(t), "look": 36 * math.sin(TAU * t) * (1 - min(1, peck(t))) , "tail": 8 * math.sin(TAU * 2 * t)}
    strut = lambda t: {"z": 0.004 * math.cos(TAU * 2 * t), "pitch": -4, "lleg": 27 * math.cos(TAU * t), "rleg": -27 * math.cos(TAU * t), "neck": 9 * math.cos(TAU * 2 * t), "tail": 4 * math.sin(TAU * t), "roll": 4 * math.sin(TAU * t)}
    air = {"tuck": 1, "open": 1, "neck": 6}
    fly = lambda t: air | {"z": 0.18 - 0.030 * math.sin(TAU * t), "pitch": -8, "flap": 46 * math.cos(TAU * t) + 10, "tip": 46 * math.cos(TAU * (t - 0.10)) + 12, "fold": 0.40 * max(0, math.sin(TAU * t - math.pi)), "tail": -6 + 5 * math.sin(TAU * t)}
    glide = lambda t: air | {"z": 0.18 + 0.006 * math.sin(TAU * t), "pitch": 4, "flap": 9 + 2 * math.sin(TAU * t), "tip": 17 + 4 * math.sin(TAU * t), "roll": 7 * math.sin(TAU * t + 0.5), "tail": -10}
    return b, {"idle": (idle, 10, 7, True), "walk": (strut, 6, 6 * 0.4 / 0.18, True, 0.18), "fly": (fly, 6, 14, True, 1.6), "glide": (glide, 3, 3, True, 1.6)}


# ---------------------------------------------------------------- the run

MADE = {"stray": stray, "stray_b": lambda: stray("_b"), "stray_c": lambda: stray("_c"), "cinderhound": cinderhound, "bleached": bleached, "glassdeer": glassdeer, "splice": splice, "orchard": orchard, "rat": rat, "crow": crow}


def fit(sheet, once=False, most=900 * 1024, steps=7):
    """Saves at the best quality whose files stay below `most` bytes."""
    share = {84: 1.0, 78: 0.92, 72: 0.87, 66: 0.84, 60: 0.815, 54: 0.79, 48: 0.77}
    for c, _, _ in sheet.frames: c[..., 3] = np.round(c[..., 3] / 255 * steps) / steps * 255  # alpha is stored lossless and is half of the file
    sheet.save()
    size = lambda end: Path(f"{sheet.path}{end}").stat().st_size
    while not once and (size(".webp") > most and sheet.q > 48 or size(".relief.webp") > most and sheet.rq > 55):
        if size(".relief.webp") > most: sheet.rq -= 15
        if size(".webp") > most: whole = size(".webp") / share[sheet.q]; sheet.q = next((q for q, r in share.items() if q < sheet.q and whole * r <= most), 48)
        sheet.save()


def pick(name, frames, zoom, dirs):
    """Chosen frames, larger, into .build/animals/<name>-big: `idle:0,charge:4`."""
    kit.reset(samples=16); beast, moves = MADE[name](); sheet = kit.Sheet(str(kit.ROOT / ".build/animals" / f"{name}-big"), sharpen=getattr(beast, "crisp", 0.25))
    for w in frames.split(","):
        anim, i = w.split(":"); fn, n, _, loop, *_ = moves[anim]; t = int(i) / (n if loop else n - 1); beast.pose(fn(t) if callable(fn) else keyed(fn, t), t)
        for o in beast.objects: o.scale = (zoom,) * 3
        for d, f in zip(dirs, kit.shoot(beast.objects, dirs)): sheet.names[f"{anim}{i}_{d}"] = sheet.add(f)
    sheet.save()


# How much of the light that the painter gives to every body in the dark reaches one that lurks.
LIFT = {"stray": 0.55, "stray_b": 0.55, "stray_c": 0.6, "cinderhound": 0.4, "crow": 0.35, "rat": 0.5}


def draw(name, draft=False, only=None):
    kit.reset(samples=12 if draft else 28); beast, moves = MADE[name]()
    sheets = {}
    for anim, move in moves.items():
        if only and anim not in only: continue
        if isinstance(move, str): sheets[""].anims[anim] = dict(sheets[""].anims[move]); continue
        fn, n, fps, loop, *more = move; extra = more[0] if more and isinstance(more[0], dict) else {"metres": round(more[0], 3)} if more else {}
        part = extra.pop("part", ""); full = name + part
        if only and draft: full += "-some"
        if part not in sheets: sheets[part] = kit.Sheet(str(kit.ROOT / ".build/animals" / full) if draft else f"art/beasts/{full}", sharpen=getattr(beast, "crisp", 0.25))
        sheet = sheets[part]; at = (lambda i: i / n) if loop else (lambda i: i / (n - 1)); get = fn if callable(fn) else (lambda t: keyed(fn, t))
        sheet.anim(anim, beast.objects, n, lambda i: beast.pose(get(at(i)), at(i)), round(fps, 2), loop, getattr(beast, "dirs", 5), **extra)
    for part, sheet in sheets.items():
        fit(sheet, draft, getattr(beast, "most", 900) * 1024 * (0.55 if part else 1), getattr(beast, "steps", 7))
        if name in LIFT: about_ = Path(f"{sheet.path}.json"); about_.write_text(json.dumps({**json.loads(about_.read_text()), "lift": LIFT[name]}, separators=(",", ":")))


if __name__ == "__main__":
    a = kit.args(); value = lambda flag, other=None: a[a.index(flag) + 1] if flag in a else other; only = value("--only") and value("--only").split(",")
    for name in [x for x in a if x in MADE] or MADE:
        try: pick(name, value("--pick"), float(value("--zoom", 3)), [int(d) for d in value("--dirs", "1,7,3").split(",")]) if "--pick" in a else draw(name, "--draft" in a, only)
        except Exception: import traceback; print("Error in", name); traceback.print_exc()

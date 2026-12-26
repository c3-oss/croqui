"""Clothes and kit for the bodies of body.py. Cloth is cut around the body in a relaxed pose and then follows its bones.

Angles run round the body: 0 is the front, 90 the left side.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import body as B
import kit
from body import Pose, at, turn

TORSO = ("Pelvis", "Spine", "Spine1", "Spine2", "Neck", "L Clavicle", "R Clavicle")
ARMS = ("L UpperArm", "R UpperArm", "L Forearm", "R Forearm")
LEGS = ("L Thigh", "R Thigh", "L Calf", "R Calf")


# ---------------------------------------------------------------- surfaces

def fabric(name, color, dirt=0.5, folds=1.0, patch=None, mud=0.35, dust=0.15, seed=0.0, stripes=None, blood=0.0, wet=0.0, hide=False):
    """Worn cloth: uneven dye, creases, sewn patches of another colour, dirt. `hide` is leather: scuffs and burns."""
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    p, t = kit.principled(m), kit.Tree(m); at_ = t.node("Attribute", 1, {"attribute_name": "rest"})
    where = t.node("Mapping", Vector=at_, Location=(seed, seed * 2, 0)); n = t.noise(where, 5.0, 6.0, 0.7); f = t.noise(where, 55.0, 3.0)
    dark, light = tuple(c * 0.62 for c in color), tuple(min(1, c * 1.42) for c in color); c = t.mix(t.ramp(n, 0.3, 0.7), (*dark, 1), (*light, 1)); c = t.mix(0.35, c, t.node("CombineColor", _0=f, _1=f, _2=f), "OVERLAY")
    if patch:
        v = t.t.nodes.new("ShaderNodeTexVoronoi"); v.feature = "F1"; v.distance = "CHEBYCHEV"; t.put(v.inputs["Vector"], where); t.put(v.inputs["Scale"], 5.0)
        pick = t.ramp(t.node("SeparateColor", 0, _0=v.outputs["Color"]), 0.72, 0.74); c = t.mix(t.mul(pick, t.ramp(v.outputs["Distance"], 0.50, 0.46)), c, (*patch, 1))
        c = t.mix(t.mul(pick, t.mul(t.ramp(v.outputs["Distance"], 0.36, 0.40), t.ramp(v.outputs["Distance"], 0.50, 0.46))), c, tuple(x * 0.5 for x in patch) + (1,))
    if stripes:
        for z, w, col in stripes:
            h = t.xyz(at_, 2); c = t.mix(t.mul(t.ramp(h, z - w / 2, z - w / 2 + 0.004), t.ramp(h, z + w / 2, z + w / 2 - 0.004)), c, (*col, 1))
    if hide:
        scuff = t.noise(t.node("Mapping", Vector=where, Scale=(1.0, 1.0, 0.16), Rotation=(0.3, 0.5, 0)), 60.0, 3.0); c = t.mix(t.mul(0.55, t.ramp(scuff, 0.56, 0.68)), c, (*(min(1, x * 1.9 + 0.03) for x in color), 1))
        c = t.mix(t.mul(0.8, t.ramp(t.noise(where, 21.0, 2.0), 0.64, 0.70)), c, (0.010, 0.009, 0.008, 1))
    t.put(p.inputs["Base Color"], c)
    crease = t.node("TexNoise", Vector=t.node("Mapping", Vector=at_, Scale=(1, 1, 0.45)), Scale=16.0, Detail=3.0, Distortion=0.8)
    t.put(p.inputs["Normal"], t.node("Bump", Strength=0.55 * folds, Distance=0.02, Height=crease))
    kit.weather(m, space="rest", grime=dirt, dust=dust, mud=mud, blood=blood, wet=wet, seed=seed); return m


def metal(name, color, rust=0.4, wear=0.5, grime=0.4, seed=0.0):
    m = kit.paint(name, color, metal=0.5); kit.weather(m, space="rest", rust=rust, wear=wear, grime=grime, seed=seed); return m


def pane(name="pane", color="#101416"):
    """Dark glass, wiped with a glove: clear in the middle, smeared at the edges."""
    m = kit.paint(name, kit.rgb(color), vary=0); m["close"] = 1; p, t = kit.principled(m), kit.Tree(m); r = t.node("Attribute", 1, {"attribute_name": "rest"}); n = t.noise(t.node("Mapping", Vector=r, Scale=(1, 1, 0.35)), 38.0, 5.0, 0.65)
    t.put(p.inputs["Roughness"], t.node("MapRange", Value=n, From_Min=0.42, From_Max=0.70, To_Min=0.10, To_Max=0.42)); t.put(p.inputs["Base Color"], t.mix(t.ramp(n, 0.55, 0.80), (*kit.rgb(color), 1), (*kit.rgb("#3a3830"), 1))); p.inputs["Specular IOR Level"].default_value = 0.8; return m


def timber(name, color, seed=0.0):
    """Oiled wood with its grain along Y, dark where hands have been."""
    m = kit.paint(name, color, vary=0); p, t = kit.principled(m), kit.Tree(m); r = t.node("Attribute", 1, {"attribute_name": "rest"}); g = t.noise(t.node("Mapping", Vector=r, Scale=(1, 0.05, 1), Location=(seed, 0, 0)), 90.0, 4.0, 0.7)
    t.put(p.inputs["Base Color"], t.mix(t.ramp(g, 0.30, 0.72), tuple(c * 0.42 for c in color) + (1,), tuple(min(1, c * 1.35) for c in color) + (1,))); t.put(p.inputs["Normal"], t.node("Bump", Strength=0.3, Distance=0.002, Height=g)); kit.weather(m, space="rest", grime=0.55, seed=seed); return m


def dye(b, kind, color=None, k=0.8, contrast=0.8, sat=0.7, gain=1.0, skin=False, floor=0.0, **dirt):
    """Recolours a texture of the avatar and dirties it. `skin` spares what looks like skin and gives it the tone of the body; "hands" looks for it on the hands only, "arms" from the middle of the upper arm outward. `floor` lifts what is black in the photograph."""
    m = b.mats.get(kind)
    if not m: print("no material", kind, list(b.mats)); return
    p, t = kit.principled(m), kit.Tree(m); src = t.source(p.inputs["Base Color"]); img = next((n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.outputs[0] == src), None)
    ref, mid = 0.2, None; skin = skin or (kind == "head" and not color)
    if img:
        px = np.empty(len(img.pixels), "f"); img.pixels.foreach_get(px); px = kit.linear(px.reshape(-1, img.channels)[::37, :3]); lum = px @ np.array([0.3, 0.59, 0.11], "f")
        if (lum > 0.004).any(): ref = float(np.percentile(lum[lum > 0.004], 62))
        hot, dim = px.max(1), px.min(1); flesh = (px[:, 0] > px[:, 1]) & (px[:, 1] > px[:, 2]) & (dim < 0.62 * hot) & (dim > 0.10 * hot) & (lum > 0.03)
        if flesh.sum() > 50: mid = np.median(px[flesh], 0)
    c = t.node("HueSaturation", Saturation=sat, Value=1.0, Color=src)
    if color:
        l = t.math("DIVIDE", t.node("RGBToBW", Color=src), ref); l = t.math("MINIMUM", t.math("MAXIMUM", t.math("POWER", l, contrast), floor), 1.7)
        new = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=color); t.put(new.node.inputs[3], l); c = t.mix(k, c, new)
    if gain != 1: g = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=c); t.put(g.node.inputs[3], gain); c = g
    if skin and mid is not None:
        h = t.node("SeparateColor", 0, {"mode": "HSV"}, _0=src); s = t.node("SeparateColor", 1, {"mode": "HSV"}, _0=src); red = t.math("MAXIMUM", t.ramp(h, 0.115, 0.095), t.ramp(h, 0.93, 0.96))
        flesh = t.mul(t.mul(red, t.ramp(s, 0.25, 0.34)), t.ramp(s, 0.93, 0.86)); edge = b.head["L Hand"].x if skin != "arms" else b.head["L UpperArm"].x + 0.55 * (b.head["L Forearm"].x - b.head["L UpperArm"].x) + 0.05 * b.tall
        if skin in ("hands", "arms"): flesh = t.mul(flesh, t.ramp(t.math("ABSOLUTE", t.xyz(t.node("Attribute", 1, {"attribute_name": "rest"}), 0)), edge - 0.06 * b.tall, edge - 0.04 * b.tall))
        c = t.mix(flesh, c, complexion(t, src, mid, b.tone, kind == "head"))
    t.put(p.inputs["Base Color"], c)
    if dirt: kit.weather(m, space="rest", **dirt)


def complexion(t, src, mid, tone, face=False):
    """Skin that lives outdoors: the tone asked for, burnt by the sun, dusty, soot in the creases, its painted shine taken off. Dark faces get light on cheek and nose."""
    pale = float(mid @ np.array([0.3, 0.59, 0.11])); goal = np.array(kit.rgb(tone)) / 1.3 if tone else mid * min(1.0, (0.10 / pale) ** 0.8); by = [float(np.clip(g / m, 0.05, 4)) for g, m in zip(goal, mid)]
    ratio = t.math("DIVIDE", t.node("RGBToBW", Color=src), pale); c = t.node("VectorMath", 0, {"operation": "MULTIPLY"}, _0=src, _1=by); flat = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=c); t.put(flat.node.inputs[3], t.math("MINIMUM", 1.0, t.math("DIVIDE", 1.12, t.math("MAXIMUM", ratio, 0.01)))); c = flat
    even = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=tuple(float(x) for x in goal)); t.put(even.node.inputs[3], t.math("MINIMUM", 1.12, t.math("POWER", ratio, 0.8))); c = t.mix(0.45, c, even); lift = 0.65 * float(np.clip((0.062 - goal @ np.array([0.3, 0.59, 0.11])) / 0.03, 0, 1)) if face else 0.0
    if lift: c = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=c); t.put(c.node.inputs[3], t.math("ADD", 1.0, t.mul(lift, t.ramp(ratio, 0.75, 1.05))))
    r = t.node("Attribute", 1, {"attribute_name": "rest"}); burnt = t.node("VectorMath", 0, {"operation": "MULTIPLY"}, _0=c, _1=(0.96, 0.76, 0.66)); c = t.mix(t.mul(0.42, t.ramp(t.noise(r, 7.0, 3.0), 0.42, 0.62)), c, burnt)
    c = t.mix(t.mul(0.42, t.ramp(t.noise(t.node("Mapping", Vector=r, Location=(3, 1, 0)), 11.0, 5.0, 0.7), 0.48, 0.66)), c, (0.17, 0.135, 0.095, 1)); smear = t.noise(t.node("Mapping", Vector=r, Location=(0, 5, 2), Scale=(1, 1, 0.55)), 17.0, 6.0, 0.72)
    c = t.mix(t.mul(0.70 - 0.5 * lift, t.ramp(smear, 0.48, 0.68)), c, (0.020, 0.017, 0.015, 1)); return t.mix(t.mul(0.55, t.ramp(ratio, 0.80, 0.40)), c, (0.022, 0.017, 0.014, 1))


# ---------------------------------------------------------------- cutting cloth

class Tailor:
    """Knows the skin of a body in the relaxed pose in which cloth is cut."""

    def __init__(self, b, arms=(6, 0.0)):
        self.b = b; p = self.pose = Pose(b); k = b.tall
        for s, o in (("L", 1), ("R", -1)):
            sh = p.place()[f"{s} UpperArm"]; p.reach(s, sh + at(0.10 * k, (0.10 + arms[0] / 100) * o * k, -0.50 * k), at(-0.6, 0.6 * o, -0.2))
        self.co, self.W, self.names = b.weights(); m = b.skinning(p); self.M = np.array([np.array(m[n]) for n in self.names]); T = np.einsum("vb,bij->vij", self.W, self.M)
        self.skin = np.einsum("vij,vj->vi", T, np.hstack([self.co, np.ones((len(self.co), 1))]))[:, :3]
        me = b.mesh.data; self.faces = [tuple(f.vertices) for f in me.polygons]; self.top = self.W.argmax(1); self.trees = {}; self.sewn = []
        key = np.round(self.co * 5000).astype(int); _, inv = np.unique(key, axis=0, return_inverse=True); inv = self.same = inv.ravel(); n = np.array([v.normal for v in me.vertices]); acc = np.zeros((inv.max() + 1, 3)); np.add.at(acc, inv, n); self.normal = acc[inv] / np.maximum(np.linalg.norm(acc[inv], axis=1, keepdims=True), 1e-6)

    def z(self, u): return u * self.b.tall

    def tree(self, bones):
        if bones not in self.trees:
            ok = np.isin(self.top, [self.names.index(k) for k in bones if k in self.names]); self.trees[bones] = BVHTree.FromPolygons([tuple(v) for v in self.skin], [f for f in self.faces if ok[list(f)].all()])
        return self.trees[bones]

    def cloth(self, bones):
        """The skin and all clothes sewn so far, as far as they follow these bones."""
        P, F = [tuple(v) for v in self.skin], []; ids = [self.names.index(k) for k in bones if k in self.names]; ok = np.isin(self.top, ids); F += [f for f in self.faces if ok[list(f)].all()]
        for co, faces, top, _ in self.sewn: ok = np.isin(top, ids); n = len(P); P += [tuple(v) for v in co]; F += [tuple(n + i for i in f) for f in faces if ok[list(f)].all()]
        return BVHTree.FromPolygons(P, F)

    def radius(self, angle, z, bones=TORSO, cy=0.0):
        """Distance from the axis to the outermost skin."""
        a = math.radians(angle); d = Vector((math.sin(a), -math.cos(a), 0)); o = Vector((0, cy, z)) + d * 1.5; hit = self.tree(bones).ray_cast(o, -d, 1.5); return 1.5 - hit[3] if hit[0] else 0.0

    def spot(self, angle, z, gap=0.0, bones=TORSO):
        a = math.radians(angle); r = self.radius(angle, z, bones) + gap; return Vector((math.sin(a) * r, -math.cos(a) * r, z))

    def over(self, tree, p, gap):
        """The point moved out from the spine until it lies on top of the clothes in `tree`."""
        c = Vector((0, 0, min(p.z, 1.33 * self.b.tall))); d = p - c; r = d.length; d = d / max(r, 1e-6); hit = tree.ray_cast(c + d * 1.2, -d, 1.2); return c + d * max(r, 1.2 - hit[3] + gap) if hit[0] else p

    def back(self, pts):
        """From the relaxed pose to the rest pose, with weights W."""
        co, W = pts; T = np.einsum("vb,bij->vij", W, self.M); return np.einsum("vij,vj->vi", np.linalg.inv(T), np.hstack([co, np.ones((len(co), 1))]))[:, :3]

    def dome(self, c, k):
        """The convex hull of the head behind the face."""
        import bmesh
        at_ = np.asarray(self.skin); ok = np.isin(self.top, [self.names.index(n) for n in ("Head", "MJaw") if n in self.names]) & (at_[:, 1] > c.y - 0.05 * k) & (at_[:, 2] > c.z - 0.08 * k); bm = bmesh.new()
        for q in at_[ok]: bm.verts.new(q)
        bmesh.ops.convex_hull(bm, input=bm.verts[:]); tree = BVHTree.FromBMesh(bm); bm.free(); return tree

    def borrow(self, co, bones=None, near=8, soft=0.012):
        """Weights of the nearest skin."""
        from mathutils.kdtree import KDTree
        ok = np.arange(len(self.skin)) if bones is None else np.where(np.isin(self.top, [self.names.index(k) for k in bones if k in self.names]))[0]
        tree = KDTree(len(ok))
        for j, i in enumerate(ok): tree.insert(self.skin[i], int(i))
        tree.balance(); W = np.zeros((len(co), len(self.names)))
        for v, p in enumerate(co):
            for _, i, d in tree.find_n(p, near): W[v] += self.W[i] / (d + soft) ** 2
        return W / W.sum(1, keepdims=True)

    def sew(self, name, co, faces, W, mat, thick=0.0, smooth=True):
        """Makes the object from points in the relaxed pose."""
        co = np.asarray(co, float); W = W / np.maximum(W.sum(1, keepdims=True), 1e-9); self.sewn.append((co, faces, W.argmax(1), thick)); o = kit._mesh(name, self.back((co, W)), faces, mat, 180 if smooth else None)
        for j, n in enumerate(self.names):
            hit = np.where(W[:, j] > 0.01)[0]
            if len(hit):
                g = o.vertex_groups.new(name=B.B + n)
                for i in hit: g.add([int(i)], float(W[i, j]), "REPLACE")
        if thick: s = o.modifiers.new("thick", "SOLIDIFY"); s.thickness = thick; s.offset = 1
        kit.rest(o); self.b._rig(o); return o

    def skirt(self, co, W, hip, stiff=0.18):
        """Below the hips cloth hangs between the pelvis and both legs."""
        ix = {k: self.names.index(k) for k in ("Pelvis", "L Thigh", "R Thigh", "L Calf", "R Calf")}; knee = self.b.head["L Calf"].z
        for i, (x, y, z) in enumerate(co):
            f = min(1, max(0, (hip - z) / 0.12))
            if f <= 0: continue
            l = B.ease((x / self.b.tall + 0.11) / 0.22); down = min(1, max(0, (hip - z) / 0.45)); hold = stiff + (1 - stiff) * (1 - down) * 0.4; low = B.ease((knee + 0.02 - z) / 0.25) * 0.55
            new = np.zeros(len(self.names)); new[ix["Pelvis"]] = hold
            for s, w in (("L", l), ("R", 1 - l)): new[ix[f"{s} Thigh"]] = (1 - hold) * w * (1 - low); new[ix[f"{s} Calf"]] = (1 - hold) * w * low
            W[i] = W[i] * (1 - f) + new * f
        return W

    def flatten(self, deep, lo, hi):
        """Presses what an avatar wears on the chest back to `deep` metres in front of the spine, so that a coat falls straight over it."""
        k = self.b.tall; ok = np.isin(self.top, [self.names.index(n) for n in ("Spine", "Spine1", "Spine2")]) & (self.co[:, 2] > lo * k) & (self.co[:, 2] < hi * k); print("CHEST", np.round(np.percentile(-self.co[ok, 1] / k, (50, 80, 90, 95, 99)), 3))
        for v in (self.co, self.skin): v[ok, 1] = np.maximum(v[ok, 1], -deep * k)
        me = self.b.mesh.data; me.vertices.foreach_set("co", self.co.astype("f").ravel()); me.update(); kit.rest(self.b.mesh); self.trees.clear()

    def tuck(self, bone, wide, lo, hi, keep=0.15):
        """Draws in what stands out sideways from the head, such as the brim of a helmet, so that a hood fits over it. lo and hi count from the eyes."""
        k = self.b.tall; eyes = self.eyes(); ok = np.isin(self.top, [self.names.index(bone)]) & (self.co[:, 2] > eyes.z + lo) & (self.co[:, 2] < eyes.z + hi)
        for v in (self.co, self.skin):
            q = v[ok] - np.array(eyes); r = np.hypot(q[:, 0], q[:, 1]); s = np.where(r > wide * k, (wide * k + (r - wide * k) * keep) / np.maximum(r, 1e-6), 1.0); v[ok, :2] = np.array(eyes)[:2] + q[:, :2] * s[:, None]
        me = self.b.mesh.data; me.vertices.foreach_set("co", self.co.astype("f").ravel()); me.update(); kit.rest(self.b.mesh); self.trees.clear()

    def eyes(self): h = self.b.head["Head"]; return Vector((0, h.y - 0.01, h.z + 0.075 * self.b.tall))

    def glass(self, name, mat, wide, top, low, corner=3.5, nose=None, n=25):
        """A pane over the visor of an avatar. Metres from the point between the eyes; `nose` = (half width, height) leaves room for a filter."""
        c = self.eyes(); tree = self.tree(("Head", "MJaw")); mid, h = (top + low) / 2, (top - low) / 2; X, Z = np.zeros((n, n)), np.zeros((n, n)); Y = np.zeros((n, n))
        for j in range(n):
            v = -0.985 + 1.97 * j / (n - 1); w = wide * (1 - abs(v) ** corner) ** (1 / corner)
            for i in range(n):
                X[j, i] = w * (2 * i / (n - 1) - 1); Z[j, i] = mid + v * h
                if nose and v < 0: Z[j, i] += nose[1] * v * v * math.exp(-(X[j, i] / nose[0]) ** 2)
                hit = tree.ray_cast(Vector((X[j, i], c.y - 0.5, c.z + Z[j, i])), Vector((0, 1, 0)), 0.6); Y[j, i] = hit[0].y if hit[0] else np.nan
        Y = np.where(np.isnan(Y), np.nanmax(Y), Y); S = Y.copy()
        for _ in range(12): q = np.pad(S, 1, mode="edge"); S = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:] + 4 * S) / 8
        S += min(0.0, float((Y - S).min())) * 0.6 - 0.003; co = np.stack([X, S, Z + c.z], -1).reshape(-1, 3); W = np.zeros((n * n, len(self.names))); W[:, self.names.index("Head")] = 1
        return self.sew(name, co, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)], W, mat, 0.003)

    # ---- garments

    def shell(self, name, mat, bones, gap=0.014, lo=None, hi=None, rough=0.4, cut=None, thick=0.0):
        """A second skin over some bones: sleeves, jackets, trousers. lo and hi are heights at rest."""
        ok = np.isin(self.top, [self.names.index(k) for k in bones if k in self.names])
        if lo is not None: ok &= self.co[:, 2] > self.z(lo)
        if hi is not None: ok &= self.co[:, 2] < self.z(hi)
        if cut is not None: ok &= np.array([cut(*c) for c in self.co / self.b.tall])
        faces = [f for f in self.faces if ok[list(f)].all()]; used = sorted({i for f in faces for i in f}); new = {i: j for j, i in enumerate(used)}
        push = np.array([gap * (1 + rough * (kit.noise3(*(self.co[i] * 9)) + 0.6 * kit.noise3(*(self.co[i] * 23)))) for i in used])
        co = self.skin[used] + self._turned(used) * push[:, None]; faces = [tuple(new[i] for i in f) for f in faces]; return self.sew(name, self._trim(co, faces, self.same[used]), faces, self.W[used].copy(), mat, thick)

    def _trim(self, co, faces, ids, rounds=14):
        """Evens out the ragged edge where a garment was cut from the skin."""
        count, near, first = {}, {}, {int(g): i for i, g in enumerate(ids)}
        for f in faces:
            g = [int(ids[i]) for i in f]
            for a, b in zip(g, g[1:] + g[:1]):
                if a != b: e = (min(a, b), max(a, b)); count[e] = count.get(e, 0) + 1
        for (a, b), n in count.items():
            if n == 1: near.setdefault(a, []).append(b); near.setdefault(b, []).append(a)
        P = {g: co[first[g]].copy() for g in near}
        for r in range(rounds * 2):
            step = 0.60 if r % 2 == 0 else -0.62; P = {g: v + (sum(P[n] for n in near[g]) / len(near[g]) - v) * step for g, v in P.items()}
        left = set(near)
        while left:  # a cuff or a hem ends level
            loop, todo = [], [left.pop()]
            while todo:
                g = todo.pop(); loop.append(g); new = [n for n in near[g] if n in left]; left.difference_update(new); todo += new
            z = np.array([P[g][2] for g in loop])
            if len(loop) > 5 and np.ptp(z) < 0.10 * self.b.tall:
                for g in loop: P[g][2] += (z.mean() - P[g][2]) * 0.9
        for i, g in enumerate(ids):
            if int(g) in P: co[i] = P[int(g)]
        return co

    def _turned(self, used):
        T = np.einsum("vb,bij->vij", self.W[used], self.M[:, :3, :3]); n = np.einsum("vij,vj->vi", T, self.normal[used]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)

    def wrap(self, name, mat, top, low, gap=0.02, bones=TORSO + LEGS, flare=0.0, cling=0.0, front=0.0, turn=0.0, folds=0.010, waves=9, n=64, m=30, hip=None, stiff=0.18, hem=0.02, seed=0.0, thick=0.008, blur=3, slope=None, weigh=None, skirt=True):
        """Cloth round the body from height `top` to `low`. `front` opens it by that many degrees round `turn`, `flare` widens it per metre.

        `cling` 1 follows the body inwards, 0 hangs from the widest place. `slope(angle)` moves the hem."""
        top, low = self.z(top), self.z(low); hip = self.z(hip or 0.93); A = [turn + front / 2 + (360 - front) * i / (n if front == 0 else n - 1) for i in range(n)]; R = np.zeros((m, n)); Z = np.zeros((m, n)); raw = np.zeros((m, n))
        for i, a in enumerate(A):
            end = low + (slope(a) if slope else 0) + hem * kit.noise3(math.cos(math.radians(a)) * 2.5 + seed, math.sin(math.radians(a)) * 2.5, seed)
            for j in range(m): Z[j, i] = top + (end - top) * j / (m - 1); raw[j, i] = self.radius(a, Z[j, i], bones)
        for j in range(m):
            if j == 0: R[0] = np.where(raw[0] > 0, raw[0], raw[raw > 0].min() if (raw > 0).any() else 0.1); continue
            dz = (top - low) / (m - 1); R[j] = np.maximum(raw[j], np.where(raw[j] > 0, raw[j], R[j - 1]) * cling + (R[j - 1] + flare * dz) * (1 - cling))
        def round_(v, k):
            for _ in range(k):
                q = np.pad(v, ((0, 0), (1, 1)), "wrap" if front == 0 else "edge"); v = (q[:, :-2] + 2 * q[:, 1:-1] + q[:, 2:]) / 4
                q = np.pad(v, ((1, 1), (0, 0)), "edge"); v = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
            return v
        R = np.maximum(round_(R, blur), raw); R = np.maximum(round_(R, 2), raw) + gap * self.b.tall; co = np.zeros((m * n, 3))
        for j in range(m):
            for i, a in enumerate(A):
                r = math.radians(a); down = j / (m - 1); wave = math.sin(waves * r + 2.6 * kit.noise3(math.cos(r) + seed, math.sin(r), down * 1.5) + seed) + 0.8 * kit.noise3(math.cos(r) * 4 + seed, math.sin(r) * 4, Z[j, i] * 5)
                d = R[j, i] + folds * (0.25 + 1.5 * down) * (wave + 0.7); co[j * n + i] = (math.sin(r) * d, -math.cos(r) * d, Z[j, i])
        ring = n if front == 0 else n - 1; faces = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(m - 1) for i in range(ring)]
        W = self.borrow(co, bones)
        if weigh: W = weigh(co, W, self.names)
        W = self.skirt(co, W, hip, stiff) if skirt else W; V = W.reshape(m, n, -1)
        for _ in range(4):
            q = np.pad(V, ((1, 1), (0, 0), (0, 0)), "edge"); V = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4; q = np.pad(V, ((0, 0), (1, 1), (0, 0)), "wrap" if front == 0 else "edge"); V = (q[:, :-2] + 2 * q[:, 1:-1] + q[:, 2:]) / 4
        W = V.reshape(m * n, -1)
        return self.sew(name, co, faces, W, mat, thick)

    def hood(self, name, mat, gap=0.03, open=62, low=1.42, peak=0.05, up=True, seed=0.0, n=44, m=38, cowl=0.03, drop=0.0, brow=None, round=False):
        """A hood round the head, open to the front. up=False leaves it on the shoulders. `brow` is the angle above the eyes, in degrees, at which the opening ends; without it the slit runs up to the crown. `round` spans hair and headgear instead of following them."""
        k = self.b.tall; h = self.b.head["Head"]; c = Vector((0, h.y - 0.01, h.z + 0.075 * k)); bones = ("Head", "Neck", *TORSO, "MJaw"); tree = self.tree(("Head", "MJaw", "Neck")); co, shut = [], []; dome = self.dome(c, k) if round else None
        for j in range(m):
            e = math.radians(88 - (88 + 40) * j / (m - 1)); tail = max(0, (j - m * 0.62) / (m * 0.38))
            gape = open if brow is None else open * (1 - (max(0.0, math.degrees(e) + 6) / (brow + 6)) ** 3) ** (1 / 3) if math.degrees(e) < brow else 0.0; shut.append(gape == 0)
            for i in range(n):
                a = math.radians(gape / 2 + (360 - gape) * i / (n - 1)); d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); hit = tree.ray_cast(c + d * 0.8, -d, 0.8); r = 0.8 - hit[3] if hit[0] else 0.10 * k
                if dome: far = dome.ray_cast(c + d * 0.8, -d, 0.8); r = max(r, 0.8 - far[3]) if far[0] else r
                back = max(0, math.cos(a - math.pi)); slack = back ** 1.4; deg = math.degrees(e); sag, nape = math.exp(-((deg - 4) / 20) ** 2), math.exp(-((deg + 32) / 11) ** 2)
                r = max(r, 0.100 * k) + gap * k * (0.8 + 0.6 * kit.noise3(d.x * 5 + seed, d.y * 5, d.z * 5)) + k * slack * (0.030 * sag - 0.040 * nape) + 0.005 * k * math.sin(a * 9 + e * 3 + seed) * max(0, math.cos(e)) + 0.006 * k * slack * math.sin(deg * 0.30 + 2 * math.sin(a * 2)) * (deg < 25); p = c + d * r; p.z -= 0.034 * k * slack * sag; edge = 1 - min(1, min(i, n - 1 - i) / (n * 0.16)); edge *= math.exp(-(max(0.0, deg - brow) / 9) ** 2) if brow is not None else 1.0
                p.z += peak * k * max(0, math.sin(e)) ** 2; p.y += peak * k * back * 0.9 * max(0, math.sin(e + 0.4)); p += Vector((0, -cowl * k * edge * max(0, math.cos(e)), 0))
                if tail > 0: s = self.spot(math.degrees(a), max(self.z(low), c.z - 0.115 * k - tail * 0.16 * k), 0.022 * k); p = p.lerp(s, B.ease(tail))
                co.append(p)
        G = np.array(co).reshape(m, n, 3); high = [j for j in range(1, m - 1) if 88 - 128 * j / (m - 1) > 14]
        for _ in range(4):  # a crown without knobs
            G[0] = G[0].mean(0); Q = G.copy()
            for j in high: Q[j] = (G[j - 1] + 2 * G[j] + G[j + 1]) / 4; Q[j, 1:-1] = (Q[j, :-2] + 2 * Q[j, 1:-1] + Q[j, 2:]) / 4
            for j in high:
                if shut[j]: Q[j, 0] = Q[j, -1] = (Q[j, 1] + Q[j, -2] + 2 * Q[j, 0]) / 4
            G = Q
        co = G.reshape(-1, 3); at_ = lambda j, i: j * n + (0 if i == n - 1 and shut[j] else i); faces = [(at_(j, i), at_(j + 1, i), at_(j + 1, i + 1), at_(j, i + 1)) for j in range(m - 1) for i in range(n - 1)]
        W = self.borrow(co, ("Head", "Neck", "Spine2", "L Clavicle", "R Clavicle"), 14, 0.04); return self.sew(name, co, faces, W, mat, 0.008)

    def ribbon(self, name, mat, path, width=0.04, gap=0.012, thick=0.006, bones=TORSO, steps=64, closed=False, across=5, weigh_bones=None, over=False, pull=40):
        """A strap through (angle, height) points, pulled tight over the clothes sewn so far. Sew those first. `pull` 0 lets it follow the path exactly."""
        pts = [Vector((a, self.z(z) * 200)) for a, z in path]; L = [0]
        for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
        def along(s):
            for i in range(len(pts) - 1):
                if s <= L[i + 1] or i == len(pts) - 2: f = (s - L[i]) / max(L[i + 1] - L[i], 1e-6); return pts[i].lerp(pts[i + 1], f)
        line = [along(L[-1] * i / (steps - 1)) for i in range(steps)]; co = []; cloth = self.cloth(bones); lift = 0.005; mid = [self.over(cloth, self.spot(p.x, p.y / 200, 0.0, bones), lift) for p in line]
        for _ in range(max(3, pull)): mid = [self.over(cloth, p, lift) for p in [mid[0]] + [(mid[i - 1] + mid[i] + mid[i + 1]) / 3 for i in range(1, steps - 1)] + [mid[-1]]]
        for _ in range(2): mid = [mid[0]] + [(mid[i - 1] + mid[i] * 2 + mid[i + 1]) / 4 for i in range(1, steps - 1)] + [mid[-1]]
        for i, p in enumerate(mid):
            t = (mid[min(i + 1, steps - 1)] - mid[max(i - 1, 0)]).normalized(); c = Vector((0, 0, min(p.z, 1.33 * self.b.tall))); out = (p - c).normalized(); side = t.cross(out).normalized()
            for k in range(across): q = p + side * width * (k / (across - 1) - 0.5); w = self.over(cloth, q, lift); d = w - q; co.append(q + d * min(1.0, width * 0.45 / max(d.length, 1e-6)) + out * (0.0015 if 0 < k < across - 1 else 0))
        faces = [(i * across + k, i * across + k + 1, (i + 1) * across + k + 1, (i + 1) * across + k) for i in range(steps - 1) for k in range(across - 1)]
        co = np.array(co); return self.sew(name, co, faces, self.borrow(co, weigh_bones or bones, 10, 0.03), mat, thick)

    def muffler(self, name, mat, z=1.475, r=0.036, tail=None, seed=0.0, n=54, c=12, rise=0.0):
        """A scarf wound twice round the neck. `tail` is the angle at which an end hangs down the chest; `rise` lifts the nape."""
        k = self.b.tall; co, faces = [], []; neck = max(0.062 * k, min(0.10 * k, np.median([self.radius(a, self.z(1.51), ("Neck", "Head")) for a in range(0, 360, 30)]))); cy = self.b.head["Neck"].y
        for i in range(n * 2):
            a = 2 * math.pi * i / n + math.pi; coil = i / n; h = self.z(z) + (0.020 - 0.036 * coil) * k + 0.014 * k * math.sin(a * 1.0 + seed) + rise * k * (0.5 - 0.5 * math.cos(a)); ring = neck + r * k * (0.62 + 0.34 * coil)
            for j in range(c):
                b = 2 * math.pi * j / c; w = r * k * (1 + 0.30 * kit.noise3(a * 2.2 + seed, math.cos(b) * 1.3, math.sin(b) * 1.3 + coil * 3) + 0.10 * math.sin(3 * b + a * 2)); d = ring + w * 0.78 * math.cos(b); co.append((math.sin(a) * d, cy - 0.012 * k - math.cos(a) * d * 1.06, h + w * 1.12 * math.sin(b)))
        faces = [(i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j) for i in range(n * 2 - 1) for j in range(c)]; cloth = self.cloth(TORSO)
        for i, q in enumerate(co): q = Vector(q); w = self.over(cloth, q, 0.004); d = w - q; co[i] = q + d * min(1.0, 0.05 * k / max(d.length, 1e-6))
        co = np.array(co); o = self.sew(name, co, faces, self.borrow(co, ("Neck", "Spine2", "L Clavicle", "R Clavicle"), 20, 0.05), mat)
        if tail is not None: self.ribbon(name + "_tail", mat, [(tail, 1.44), (tail + 3, 1.32), (tail - 2, 1.16)], 0.085, 0.050, 0.014, TORSO, 24, across=4)
        return o

    def soles(self, mat, heel=0.088, toe=0.026):
        """Thick working soles that swallow the high heels of an avatar."""
        k = self.b.tall; P, W, names = self.b.weights()
        for side in "LR":
            foot, tip = names.index(f"{side} Foot"), names.index(f"{side} Toe0"); f = P[(W[:, [foot, tip]].sum(1) > 0.5) & (P[:, 2] < 0.15 * k)]; y0, y1 = f[:, 1].min() + 0.001 * k, f[:, 1].max() + 0.012 * k; n, c = 14, 10; co = []
            for i in range(n):
                u = (i / (n - 1)) ** 1.5; y = y0 + (y1 - y0) * u; near = f[np.abs(f[:, 1] - y) < 0.024 * k]; near = near if len(near) > 2 else f; mid = (near[:, 0].min() + near[:, 0].max()) / 2; half = max(0.016 * k, float(np.ptp(near[:, 0])) / 2 + 0.003 * k) * math.sqrt(1 - (1 - min(1, 0.03 + u / 0.16)) ** 2) * (1 - 0.35 * max(0.0, (u - 0.85) / 0.15) ** 2); top = (toe + (heel - toe) * B.ease((u - 0.35) / 0.55)) * k * (0.6 + 0.4 * min(1, u / 0.12))
                co += [(mid + half * math.cos(2 * math.pi * j / c) * (1.0 if math.sin(2 * math.pi * j / c) < 0 else 0.90), y, top * min(1.0, max(0.0, 0.5 + 0.9 * math.sin(2 * math.pi * j / c)))) for j in range(c)]
            faces = [(i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j) for i in range(n - 1) for j in range(c)] + [tuple(range(c))[::-1], tuple((n - 1) * c + j for j in range(c))]; o = kit._mesh("sole", co, faces, mat, 40); at_toe = [i for i in range(len(co)) if i // c < 5]
            o.vertex_groups.new(name=B.B + f"{side} Toe0").add(at_toe, 1.0, "REPLACE"); o.vertex_groups.new(name=B.B + f"{side} Foot").add([i for i in range(len(co)) if i // c >= 5], 1.0, "REPLACE"); self.b._rig(o)

    def belt(self, name, mat, z=0.98, width=0.05, gap=0.004, tilt=0.0, n=72, sag=0.0):
        """A belt pulled tight round everything sewn so far: it bridges hollows as a real one does. `sag` lets it hang at the front."""
        cloth = self.cloth(TORSO + ("L Thigh", "R Thigh")); A = [2 * math.pi * i / n for i in range(n)]; H = [self.z(z + tilt * math.sin(a) - sag * max(0, math.cos(a))) for a in A]; P = []
        for a, h in zip(A, H):
            d = Vector((math.sin(a), -math.cos(a), 0)); hits = [cloth.ray_cast(Vector((0, 0, h + u * width)) + d * 1.2, -d, 1.2) for u in (-0.45, 0, 0.45)]; r = max([1.2 - q[3] for q in hits if q[0]] or [0.1]); P.append((d.x * r, d.y * r))
        def half(q):
            o = []
            for v in q:
                while len(o) > 1 and (o[-1][0] - o[-2][0]) * (v[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (v[0] - o[-2][0]) <= 0: o.pop()
                o.append(v)
            return o[:-1]
        q = sorted(set(P)); hull = half(q) + half(q[::-1]); E = []
        for (x0, y0), (x1, y1) in zip(hull, hull[1:] + hull[:1]): l = math.hypot(x1 - x0, y1 - y0); nx, ny = (y1 - y0) / l, (x0 - x1) / l; E.append((nx, ny, nx * x0 + ny * y0))
        R = [min(c / (nx * math.sin(a) - ny * math.cos(a)) for nx, ny, c in E if nx * math.sin(a) - ny * math.cos(a) > 1e-3) + min(gap, 0.005) for a in A]
        co = [(math.sin(A[i % n]) * (R[i % n] + (0.0015 if k == 1 else 0)), -math.cos(A[i % n]) * (R[i % n] + (0.0015 if k == 1 else 0)), H[i % n] + width * (0.5 - k / 2)) for i in range(n) for k in range(3)]
        faces = [(i * 3 + k, i * 3 + k + 1, (i + 1) % n * 3 + k + 1, (i + 1) % n * 3 + k) for i in range(n) for k in range(2)]; co = np.array(co); return self.sew(name, co, faces, self.borrow(co, TORSO, 10, 0.03), mat, 0.007)

    def hang(self, obj, angle, z, bone="Pelvis", sink=0.004, tilt=0.0, scale=1.0, bones=TORSO + ("L Thigh", "R Thigh")):
        """As `stick`, but on top of whatever is sewn there by now: pouches on a belt, a pack on a coat."""
        a = math.radians(angle); d = Vector((math.sin(a), -math.cos(a), 0)); o = Vector((0, 0, self.z(z))); hit = self.cloth(bones).ray_cast(o + d * 1.2, -d, 1.2); r = 1.2 - hit[3] if hit[0] else 0.12
        obj.data.transform(Matrix.Translation(o + d * (r - sink)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "Y") @ Matrix.Scale(scale * self.b.tall, 4)); return self.b.bind(obj, bone)

    def stick(self, obj, angle, z, bone="Pelvis", gap=0.0, tilt=0.0, bones=TORSO, scale=1.0):
        """Puts a thing, modelled with its back at y = 0 and its face to -Y, on the body."""
        p = self.spot(angle, self.z(z), gap, bones); obj.data.transform(Matrix.Translation(p) @ Matrix.Rotation(math.radians(angle), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "Y") @ Matrix.Scale(scale * self.b.tall, 4)); return self.b.bind(obj, bone)


def fix(b, obj, bone, place, rot=(0, 0, 0), scale=1.0):
    """Binds a thing modelled at the origin to a bone, at a place given at rest as (forward, left, up)."""
    from mathutils import Euler
    obj.data.transform(Matrix.Translation(at(*place) * b.tall) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Scale(scale * b.tall, 4)); return b.bind(obj, bone)


# ---------------------------------------------------------------- things

def mats():
    """One palette for all kit."""
    c = kit.rgb
    return {
        "steel": metal("steel", c("#5d5f60"), 0.35, 0.5), "dark": metal("dark", c("#34363a"), 0.2, 0.6), "rusty": metal("rusty", c("#6b4a36"), 0.8, 0.3),
        "leather": fabric("leather", c("#4a3626"), 0.5, 0.3, dust=0.1), "strap": fabric("strap", c("#4b4538"), 0.5, 0.2, dust=0.1), "canvas": fabric("canvas", c("#6f6750"), 0.55, 0.8),
        "black": fabric("black", c("#2f3032"), 0.3, 0.3), "tape": kit.paint("tape", c("#7d8080")), "rubber": metal("rubber", c("#2a2b2c"), 0.0, 0.0, 0.4), "hose": metal("hose", c("#5b3029"), 0.0, 0.3, 0.6), "wood": timber("wood", c("#5f4329")),
        "amber": kit.paint("amber", c("#ffb04a"), glow=1.0), "red": kit.paint("redlamp", c("#ff4632"), glow=1.0), "green": kit.paint("green", c("#7dffb0"), glow=0.9), "white": kit.paint("whitelamp", c("#e8f2ff"), glow=1.0), "teal": kit.paint("teal", c("#4fe0cf"), glow=0.8)}


def pouch(M, w=0.10, h=0.13, d=0.055, mat="canvas"):
    a = kit.box((w, d, h), (0, -d / 2, -h / 2), bevel=0.012, mat=M[mat]); f = kit.box((w * 1.04, d * 1.08, h * 0.42), (0, -d / 2, h * 0.12), bevel=0.012, mat=M[mat]); s = kit.box((0.02, 0.006, h * 0.25), (0, -d - 0.004, -h * 0.05), bevel=0.002, mat=M["strap"]); return kit.join([a, f, s], "pouch")


def lamp(M, glow="amber"):
    """A small hand lamp that hangs from a belt."""
    a = [kit.cyl(0.032, 0.02, (0, -0.045, 0.035), mat=M["dark"]), kit.cyl(0.026, 0.065, (0, -0.045, -0.03), mat=M[glow]), kit.cyl(0.034, 0.025, (0, -0.045, -0.055), mat=M["dark"]), kit.pipe([(-0.022, -0.045, 0.05), (0, -0.045, 0.085), (0.022, -0.045, 0.05)], 0.003, M["steel"])]
    a += [kit.cyl(0.0025, 0.07, (0.030 * math.cos(q), -0.045 + 0.030 * math.sin(q), -0.032), bevel=0, seg=5, mat=M["steel"]) for q in (0.4, 1.97, 3.54, 5.1)]; return kit.join(a, "lamp")


def coil(M, r=0.10, turns=5, mat="canvas"):
    pts = [(r * math.sin(a) * (1 + 0.06 * math.sin(a * 0.37)), -0.03 - 0.022 * math.sin(a * 0.61), r * 1.2 * math.cos(a) - r) for a in [i * 0.45 for i in range(int(turns * 14))]]; return kit.join([kit.pipe(pts, 0.007, M[mat])], "coil")


def bedroll(M, w=0.42, r=0.07, mat="canvas"):
    a = [kit.cyl(r, w, (-w / 2, -r, 0), (0, 90, 0), bevel=0.02, mat=M[mat])]; kit.dent(a[0], 0.012, 9); a += [kit.lathe([(r * 1.04, -0.012), (r * 1.07, 0), (r * 1.04, 0.012)], (x, -r, 0), (0, 90, 0), mat=M["leather"]) for x in (-w * 0.28, w * 0.28)]; return kit.join(a, "bedroll")


def backpack(M, w=0.34, h=0.46, d=0.19, mat="canvas", roll=True):
    """Modelled with its back at y = 0, to be stuck on at 180 degrees."""
    a = kit.box((w, d, h), (0, -d / 2, -h / 2), bevel=0.05, mat=M[mat]); kit.dent(a, 0.018, 7, cuts=2); p = [a, kit.box((w * 1.03, d * 1.05, h * 0.26), (0, -d / 2, h * 0.28), bevel=0.05, mat=M[mat])]
    for x in (-w * 0.25, w * 0.25): p.append(kit.box((0.028, 0.012, h * 0.8), (x, -d * 1.04, -h * 0.35), bevel=0.003, mat=M["leather"]))
    for x in (-1, 1): p.append(kit.box((0.07, d * 0.6, h * 0.42), (x * (w / 2 + 0.03), -d / 2, -h * 0.42), bevel=0.025, mat=M["strap"]))
    p.append(kit.box((w * 0.62, 0.05, h * 0.36), (0, -d - 0.02, -h * 0.44), bevel=0.02, mat=M["strap"]))
    if roll: r = bedroll(M, w * 1.25, 0.065, "strap"); r.data.transform(Matrix.Translation((0, -d * 0.3, h * 0.60))); p.append(r)
    return kit.join(p, "backpack")


def bottle(M, r=0.075, h=0.44, mat="rusty", band="steel"):
    """A pressure bottle standing on the origin."""
    a = [kit.lathe([(0, 0), (r * 0.7, 0), (r, r * 0.35), (r, h - r), (r * 0.8, h - r * 0.4), (r * 0.35, h - 0.02), (r * 0.3, h + 0.03), (0, h + 0.03)], mat=M[mat]), kit.cyl(r * 0.22, 0.05, (0, 0, h + 0.03), mat=M["steel"]), kit.cyl(0.03, 0.012, (0, 0, h + 0.075), mat=M["rusty"], seg=8)]
    for z in (h * 0.25, h * 0.68): a.append(kit.lathe([(r * 1.01, z - 0.014), (r * 1.06, z), (r * 1.01, z + 0.014)], mat=M[band]))
    return kit.join(a, "bottle")


def twin_bottles(M, mat="rusty", r=0.072, h=0.46):
    a = []
    for x in (-1, 1): q = bottle(M, r, h, mat); q.data.transform(Matrix.Translation((x * r * 1.08, -r - 0.03, -h / 2))); a.append(q)
    a += [kit.box((r * 3.2, 0.03, h * 0.9), (0, -0.015, -h * 0.45), mat=M["dark"]), kit.pipe([(-r * 1.08, -r - 0.03, h / 2 + 0.05), (0, -r - 0.05, h / 2 + 0.10), (r * 1.08, -r - 0.03, h / 2 + 0.05)], 0.010, M["rubber"])]; return kit.join(a, "bottles")


def antenna_rig(M):
    """Battery box, radio and three aerials for the back."""
    a = [kit.box((0.32, 0.13, 0.30), (0, -0.08, -0.24), bevel=0.012, mat=M["dark"]), kit.box((0.26, 0.10, 0.16), (0, -0.075, 0.07), bevel=0.01, mat=M["steel"]), kit.box((0.36, 0.02, 0.56), (0, -0.01, -0.28), mat=M["rusty"])]
    for i in range(4): a.append(kit.cyl(0.022, 0.20, (-0.10 + i * 0.067, -0.155, -0.20), mat=M["canvas" if i % 2 else "rusty"]))
    a += [kit.pipe([(0.13, -0.05, 0.15), (0.14, -0.05, 0.55), (0.19, -0.02, 0.98)], 0.006, M["dark"]), kit.pipe([(-0.13, -0.05, 0.15), (-0.15, -0.06, 0.70)], 0.010, M["steel"])]
    a += [kit.pipe([(-0.15 - 0.16, -0.06, 0.58 + i * 0.055), (-0.15 + 0.16, -0.06, 0.58 + i * 0.055)], 0.005, M["steel"]) for i in range(3)]; a += [kit.box((0.04, 0.012, 0.03), (0.07, -0.13, 0.15), mat=M["amber"]), kit.box((0.015, 0.012, 0.015), (0.0, -0.13, 0.17), mat=M["red"]), kit.ball(0.014, (0.19, -0.02, 0.985), mat=M["red"])]
    for k in range(3): a.append(kit.cable((0.10 - 0.09 * k, -0.13, 0.09), (-0.12 + 0.09 * k, -0.17, -0.02), 0.05, 0.007, M["rubber"]))
    return kit.join(a, "rig")


def headset(M, r=0.095, arch=1.28):
    """Centre between the ears. `arch` is the height of the band over r; below 1 it stays under a cap."""
    arc = [(r * math.sin(a), 0, r * arch * math.cos(a)) for a in [math.radians(d) for d in range(-92, 93, 23)]]; a = [kit.pipe(arc, 0.009, M["dark"])]
    a += [kit.cyl(0.036, 0.034, (s * (r - 0.012), 0, 0), (0, 90 * s, 0), mat=M["black"]) for s in (-1, 1)] + [kit.cyl(0.026, 0.012, (s * (r + 0.02), 0, 0), (0, 90 * s, 0), mat=M["steel"]) for s in (-1, 1)]
    a.append(kit.pipe([(r, -0.01, -0.02), (r * 0.9, -0.07, -0.06), (r * 0.45, -0.115, -0.075)], 0.005, M["dark"])); a.append(kit.ball(0.011, (r * 0.45, -0.115, -0.075), mat=M["black"])); return kit.join(a, "headset")


def goggles(M, glass="dark"):
    a = [kit.cyl(0.029, 0.026, (s * 0.034, 0, 0), (90, 0, 0), mat=M["leather"]) for s in (-1, 1)] + [kit.cyl(0.023, 0.006, (s * 0.034, -0.026, 0), (90, 0, 0), mat=M[glass]) for s in (-1, 1)] + [kit.box((0.03, 0.012, 0.014), (0, -0.008, -0.007), mat=M["leather"])]; return kit.join(a, "goggles")


def gas_mask(M, eye="dark", one=True):
    """Face at -Y, centre of the head at the origin."""
    a = [kit.ball(0.10, (0, -0.012, -0.012), (0.90, 1.05, 1.22), mat=M["rubber"]), kit.cyl(0.040, 0.035, (0, -0.108, -0.070), (90, 0, 0), mat=M["dark"])] + [kit.cyl(0.031, 0.02, (s * 0.040, -0.096, 0.020), (90, 0, s * 14), mat=M["steel"]) for s in (-1, 1)] + [kit.cyl(0.025, 0.006, (s * 0.044, -0.115, 0.020), (90, 0, s * 14), mat=M[eye]) for s in (-1, 1)]
    a.append(kit.cyl(0.044, 0.055, (0.0 if one else 0.06, -0.140, -0.075), (90, 0, 0 if one else 35), mat=M["canvas"]))
    if not one: a.append(kit.cyl(0.044, 0.055, (-0.06, -0.140, -0.075), (90, 0, -35), mat=M["canvas"]))
    return kit.join(a, "mask")


def weld_mask(M):
    """Worn down. Centre of the head at the origin."""
    f = lambda u, v: (0.122 * math.sin((u - 0.5) * 3.3) * (1 - 0.22 * v ** 2), -0.150 * math.cos((u - 0.5) * 2.6) + 0.035 * v ** 2, 0.150 - v * 0.30); plate = metal("mask", kit.rgb("#3b3d3e"), 0.35, 0.8, 0.5, 3.0)
    a = [kit.grid(f, 20, 14, 0.007, plate), kit.box((0.120, 0.022, 0.066), (0, -0.150, 0.012), bevel=0.005, mat=M["steel"]), kit.box((0.094, 0.026, 0.040), (0, -0.152, 0.025), bevel=0.002, mat=M["black"]), kit.box((0.082, 0.004, 0.007), (0, -0.168, 0.041), bevel=0, mat=M["amber"])]
    a += [kit.lathe([(0.104, -0.014), (0.110, 0), (0.104, 0.014)], (0, 0, 0.055), mat=M["leather"]), kit.lathe([(0, 0.108), (0.05, 0.100), (0.092, 0.060), (0.106, 0.0)], (0, 0.004, 0.045), mat=M["leather"])]; return kit.join(a, "weld")


def helmet(M, mat="rusty", r=0.118, brim=0.0, lamp_=None):
    a = [kit.lathe([(0, r * 0.98), (r * 0.45, r * 0.88), (r * 0.82, r * 0.55), (r * 0.99, 0.0), (r * 1.03 + brim, -r * 0.22), (r * 1.0 + brim, -r * 0.24), (r * 0.94, -0.004)], mat=M[mat])]; a[0].data.transform(Matrix.Diagonal((0.93, 1.08, 1.0, 1))); dome = [(-1.0, 0.0), (-0.83, 0.55), (-0.45, 0.88), (0.0, 0.98), (0.45, 0.88), (0.83, 0.55), (1.0, 0.0)]; at_ = lambda u: [float(np.interp(u * 6, range(7), [q[k] for q in dome])) * r for k in (0, 1)]
    a.append(kit.grid(lambda u, v: ((v - 0.5) * 0.030, at_(u)[0] * 1.10, at_(u)[1] + 0.005), 25, 2, 0.005, M["strap"]))
    if lamp_: a += [kit.cyl(0.026, 0.035, (0, -r * 1.08, 0.035), (90, 0, 0), mat=M["dark"]), kit.cyl(0.021, 0.006, (0, -r * 1.08 - 0.034, 0.035), (90, 0, 0), mat=M[lamp_])]
    return kit.join(a, "helmet")


def satchel(M, w=0.26, h=0.20, d=0.09, mat="canvas", mark=None):
    a = [kit.box((w, d, h), (0, -d / 2, -h / 2), bevel=0.02, mat=M[mat]), kit.box((w * 1.03, d * 1.08, h * 0.55), (0, -d / 2 - 0.002, -h * 0.02), bevel=0.018, mat=M[mat])]; kit.dent(a[0], 0.01, 8, cuts=1)
    if mark: a += [kit.box((0.022, 0.004, h * 0.50), (x, -d * 1.05 - 0.001, 0.0), bevel=0, mat=mark) for x in (-0.045, 0.0, 0.045)]
    return kit.join(a, "satchel")


# ---- weapons: the main grip at the origin, tip along -Y, top along +Z

def axe(M):
    out = [(0.0, -0.055), (0.05, -0.06), (0.105, -0.125), (0.150, -0.05), (0.158, 0.02), (0.135, 0.09), (0.05, 0.03), (0.0, 0.03)]
    blade = kit.prism([(y, z) for y, z in out], 0.018, bevel=0.006, mat=M["steel"]); blade.data.transform(Matrix.Translation((-0.009, -0.50, 0)) @ Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1))))
    pick = kit.cyl(0.022, 0.12, (0, -0.50, 0.01), (0, 0, 0), r2=0.004, mat=M["steel"]); a = [kit.pipe([(0, 0.13, 0.012), (0, 0.0, 0), (0, -0.25, 0.004), (0, -0.54, 0)], 0.0165, M["wood"], seg=8), blade, pick, kit.box((0.042, 0.075, 0.06), (0, -0.50, -0.03), bevel=0.006, mat=M["dark"])]
    a += [kit.cyl(0.021, 0.11, (0, 0.05, 0), (90, 0, 0), mat=M["tape"])]; o = kit.join(a, "axe"); o.data.transform(Matrix.Scale(1.18, 4)); return o


def sledge(M):
    head = [kit.box((0.135, 0.125, 0.34), (0, -0.70, -0.17), bevel=0.022, mat=M["steel"]), kit.box((0.150, 0.140, 0.045), (0, -0.70, -0.15), bevel=0.006, mat=M["rusty"]), kit.box((0.150, 0.140, 0.045), (0, -0.70, 0.105), bevel=0.006, mat=M["rusty"]), kit.box((0.09, 0.17, 0.09), (0, -0.70, -0.045), bevel=0.01, mat=M["dark"])]
    a = [*head, kit.cyl(0.019, 1.02, (0, 0.24, 0), (90, 0, 0), mat=M["wood"]), kit.cyl(0.024, 0.16, (0, 0.20, 0), (90, 0, 0), mat=M["leather"]), kit.cyl(0.023, 0.10, (0, -0.52, 0), (90, 0, 0), mat=M["tape"])]; return kit.join(a, "sledge")


def nail_rifle(M):
    a = [kit.box((0.05, 0.36, 0.075), (0, -0.10, 0.02), bevel=0.008, mat=M["dark"]), kit.cyl(0.014, 0.62, (0, -0.26, 0.062), (90, 0, 0), mat=M["steel"]), kit.cyl(0.022, 0.09, (0, -0.86, 0.062), (90, 0, 0), mat=M["dark"]), kit.box((0.036, 0.30, 0.040), (0, -0.40, 0.012), bevel=0.012, mat=M["wood"])]
    stock = kit.prism([(0.06, 0.075), (0.38, 0.05), (0.40, -0.075), (0.33, -0.08), (0.12, 0.018), (0.06, 0.02)], 0.042, bevel=0.008, mat=M["wood"]); stock.data.transform(Matrix(((0, 0, 1, -0.021), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))); a.append(stock)
    a += [kit.box((0.030, 0.045, 0.11), (0, 0.022, -0.085), (-16, 0, 0), bevel=0.008, mat=M["black"]), kit.cyl(0.034, 0.20, (0, -0.02, -0.045), (90, 0, 0), mat=M["rusty"]), kit.cyl(0.020, 0.21, (0, 0.02, 0.135), (90, 0, 0), mat=M["dark"]), kit.cyl(0.026, 0.035, (0, -0.18, 0.135), (90, 0, 0), mat=M["dark"]), kit.box((0.018, 0.10, 0.03), (0, -0.09, 0.09), mat=M["steel"]), kit.box((0.055, 0.05, 0.05), (0, -0.52, 0.035), bevel=0.01, mat=M["tape"])]
    return kit.join(a, "rifle")


def lance(M):
    a = [kit.cyl(0.017, 1.12, (0, 0.22, 0), (90, 0, 0), mat=M["steel"]), kit.cyl(0.034, 0.18, (0, -0.86, 0), (90, 0, 0), r2=0.045, mat=M["rusty"]), kit.cyl(0.030, 0.10, (0, -0.76, 0), (90, 0, 0), mat=M["dark"]), kit.box((0.05, 0.16, 0.07), (0, -0.05, -0.02), bevel=0.01, mat=M["dark"]), kit.pipe([(0, -0.62, 0.0), (0.0, -0.70, -0.055), (0, -0.88, -0.05)], 0.008, M["steel"]), kit.ball(0.016, (0, -0.90, -0.045), mat=M["amber"]), kit.cyl(0.026, 0.13, (0, 0.06, 0), (90, 0, 0), mat=M["leather"]), kit.cyl(0.027, 0.13, (0, -0.38, 0), (90, 0, 0), mat=M["leather"])]; return kit.join(a, "lance")


def injector(M, vial="green"):
    a = [kit.box((0.036, 0.16, 0.05), (0, -0.05, 0.025), bevel=0.008, mat=M["steel"]), kit.box((0.030, 0.042, 0.11), (0, 0.0, -0.075), (-10, 0, 0), bevel=0.008, mat=M["black"]), kit.cyl(0.010, 0.10, (0, -0.13, 0.05), (90, 0, 0), mat=M["dark"]), kit.cyl(0.0035, 0.07, (0, -0.23, 0.05), (90, 0, 0), bevel=0, mat=M["steel"]), kit.cyl(0.022, 0.08, (0, -0.03, 0.075), mat=M[vial]), kit.cyl(0.025, 0.014, (0, -0.03, 0.150), mat=M["dark"]), kit.cyl(0.025, 0.014, (0, -0.03, 0.068), mat=M["dark"])]; o = kit.join(a, "injector"); o.data.transform(Matrix.Scale(1.3, 4)); return o


def prod(M):
    """A hand-made arc pistol."""
    a = [kit.box((0.04, 0.20, 0.055), (0, -0.07, 0.022), bevel=0.008, mat=M["dark"]), kit.box((0.030, 0.042, 0.11), (0, 0.0, -0.075), (-10, 0, 0), bevel=0.008, mat=M["tape"]), kit.lathe([(0.026, 0), (0.030, 0.012), (0.020, 0.024), (0.030, 0.036), (0.020, 0.048), (0.030, 0.06), (0.026, 0.07)], (0, -0.17, 0.05), (90, 0, 0), mat=M["rusty"]), kit.cyl(0.006, 0.10, (0.012, -0.23, 0.06), (90, 0, 0), bevel=0, mat=M["steel"]), kit.cyl(0.006, 0.10, (-0.012, -0.23, 0.06), (90, 0, 0), bevel=0, mat=M["steel"]), kit.ball(0.013, (0, -0.325, 0.06), mat=M["teal"])]; return kit.join(a, "prod")


def terminal(M, screen="amber"):
    """A handheld screen. Held below, its face to +Y and up."""
    a = [kit.box((0.19, 0.035, 0.24), (0, 0, 0.02), bevel=0.012, mat=M["dark"]), kit.box((0.155, 0.006, 0.12), (0, 0.018, 0.115), bevel=0.002, mat=M[screen]), *(kit.box((w, 0.002, 0.004), (x, 0.0225, z), bevel=0, mat=M["dark"]) for x, z, w in ((0.0, 0.160, 0.14), (-0.03, 0.140, 0.07), (0.02, 0.120, 0.09), (-0.045, 0.100, 0.04), (0.03, 0.080, 0.07))), *(kit.box((0.003, 0.002, 0.10), (x, 0.0225, 0.12), bevel=0, mat=M["dark"]) for x in (-0.035, 0.012, 0.050)), *(kit.box((0.012, 0.003, 0.012), (x, 0.0225, z), bevel=0, mat=M["red"]) for x, z in ((-0.012, 0.150), (0.035, 0.100))), kit.box((0.15, 0.010, 0.05), (0, 0.018, 0.045), bevel=0.003, mat=M["steel"]), kit.pipe([(0.08, 0, 0.26), (0.085, 0, 0.36)], 0.005, M["steel"]), kit.box((0.20, 0.04, 0.02), (0, 0, 0.02), bevel=0.004, mat=M["tape"])]; return kit.join(a, "terminal")


def pipe_club(M):
    a = [kit.pipe([(0, 0.12, 0), (0, -0.62, 0)], 0.019, M["rusty"], False), kit.cyl(0.032, 0.07, (0, -0.58, 0), (90, 0, 0), mat=M["steel"]), kit.pipe([(0, -0.62, 0), (0, -0.66, 0), (0, -0.67, 0.09)], 0.022, M["rusty"], True), kit.cyl(0.024, 0.12, (0, 0.06, 0), (90, 0, 0), mat=M["tape"])]; return kit.join(a, "club")


def clipboard(M, paper):
    a = [kit.box((0.23, 0.008, 0.31), (0, 0, -0.04), bevel=0.003, mat=M["wood"]), kit.box((0.205, 0.006, 0.27), (0, 0.006, -0.03), bevel=0, mat=paper), kit.box((0.09, 0.016, 0.025), (0, 0.006, 0.245), bevel=0.004, mat=M["steel"])]; return kit.join(a, "clipboard")


def boat_hook(M):
    a = [kit.cyl(0.017, 1.55, (0, 0.55, 0), (90, 0, 0), mat=M["wood"]), kit.cyl(0.024, 0.12, (0, -0.92, 0), (90, 0, 0), mat=M["rusty"]), kit.cyl(0.013, 0.16, (0, -1.02, 0), (90, 0, 0), r2=0.002, mat=M["steel"]), kit.pipe([(0, -1.02, 0), (0, -1.10, -0.05), (0, -1.06, -0.13), (0, -0.98, -0.11)], 0.012, M["steel"])]; return kit.join(a, "hook")


def door_shield(M, color="#7a3f2c", kind="door"):
    """The outside faces -Y. The arm strap is at the origin."""
    if kind == "door":
        skin = metal("door", kit.rgb(color), 0.55, 0.7, 0.5, 3.0); f = lambda u, v: ((u - 0.5) * 0.66, -0.055 - 0.045 * math.sin(math.pi * v) + 0.010 * kit.noise3(u * 5, v * 5, 2) + (0.012 if 0.42 < v < 0.46 else 0), -0.60 + v * 0.66 + 0.02 * math.sin(u * 3))
        a = [kit.grid(f, 26, 26, 0.02, skin)]; frame = [(-0.33, 0.05), (-0.30, 0.40), (-0.20, 0.52), (0.29, 0.54), (0.33, 0.05)]; a += [kit.pipe([(x, -0.045, z) for x, z in frame], 0.024, skin, False), kit.box((0.52, 0.012, 0.34), (0.0, -0.045, 0.09), bevel=0.002, mat=M["steel"])]
        a += [kit.box((0.13, 0.022, 0.026), (0.19, -0.105, -0.06), bevel=0.006, mat=M["dark"]), kit.box((0.60, 0.012, 0.045), (0, -0.108, -0.27), bevel=0.004, mat=M["rubber"]), kit.box((0.10, 0.008, 0.56), (-0.16, -0.055, -0.02), (0, 0, 0), bevel=0.001, mat=M["tape"])]
        a += [kit.box((0.46, 0.03, 0.05), (0, 0.0, -0.05), bevel=0.01, mat=M["strap"])]
    else:
        skin = metal("sign", kit.rgb(color), 0.72, 1.0, 0.7, 5.0); pale = metal("sign2", kit.rgb("#8d8878"), 0.62, 0.8, 0.75, 6.0); pts = [(0.44 * math.cos(math.radians(22.5 + 45 * i)), 0.52 * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
        def plate(k, y, m): o = kit.prism([(x * k, z * k) for x, z in pts], 0.012, bevel=0.003, mat=m); o.data.transform(Matrix.Translation((0, y, -0.06)) @ Matrix.Rotation(math.radians(90), 4, "X")); return o
        a = [plate(1.0, -0.078, pale), plate(0.92, -0.083, skin), kit.box((0.62, 0.008, 0.10), (0, -0.100, -0.11), bevel=0.002, mat=pale), kit.box((0.05, 0.03, 0.94), (0, -0.058, -0.53), mat=M["rusty"]), kit.box((0.70, 0.03, 0.05), (0, -0.058, 0.16), mat=M["rusty"]), kit.box((0.46, 0.03, 0.05), (0, 0.0, -0.05), bevel=0.01, mat=M["strap"])]; kit.dent(a[1], 0.022, 5)
    return kit.join(a, "shield")


def lamp_pole(M):
    """A pole for trimming lamps: a hook and a snuffing cap at the tip."""
    a = [kit.cyl(0.014, 1.85, (0, 1.05, 0), (90, 0, 0), mat=M["wood"]), kit.pipe([(0, -0.78, 0), (0, -0.90, 0.02), (0, -0.97, -0.04), (0, -0.92, -0.10)], 0.009, M["steel"]), kit.lathe([(0.006, 0.06), (0.030, 0.0), (0.042, -0.06)], (0, -0.92, -0.13), mat=M["rusty"]), kit.cyl(0.018, 0.12, (0, 0.06, 0), (90, 0, 0), mat=M["tape"])]; return kit.join(a, "pole")


def hand_hammer(M): return kit.join([kit.cyl(0.013, 0.34, (0, 0.06, 0), (90, 0, 0), mat=M["wood"]), kit.box((0.05, 0.05, 0.13), (0, -0.27, -0.065), bevel=0.008, mat=M["steel"])], "hammer")


def diving_helmet(M):
    """Centre of the head at the origin."""
    shell = metal("bell", kit.rgb("#6c5a34"), 0.42, 0.9, 0.85, 8.0); kit.weather(shell, space="rest", scale=2.2, seed=3.0, moss=0.5, salt=0.35); a = [kit.ball(0.165, (0, 0, 0.02), (1, 1.04, 1.06), mat=shell), kit.lathe([(0.15, -0.10), (0.19, -0.13), (0.215, -0.17), (0.20, -0.19), (0.15, -0.19)], mat=shell)]
    for ang, r in ((0, 0.066), (72, 0.046), (-72, 0.046)): m = Matrix.Rotation(math.radians(ang), 4, "Z"); w = kit.join([kit.cyl(r, 0.035, (0, -0.150, 0.02), (90, 0, 0), mat=shell), kit.cyl(r * 0.80, 0.008, (0, -0.184, 0.02), (90, 0, 0), mat=M["teal" if ang == 0 else "dark"])] + [kit.cyl(0.005, r * 1.7, (x * r * 0.4, -0.192, 0.02 - r * 0.85), bevel=0, mat=shell) for x in (-1, 1)], "port"); w.data.transform(m); a.append(w)
    a += [kit.cyl(0.028, 0.05, (0, 0.13, 0.13), (-40, 0, 0), mat=shell), kit.pipe([(0, 0.17, 0.16), (0.05, 0.26, 0.08), (0.06, 0.24, -0.20)], 0.020, M["rubber"])]
    a += [kit.ball(0.011, (0.20 * math.cos(q), 0.20 * math.sin(q), -0.155), mat=M["steel"]) for q in [i * 0.628 for i in range(10)]]; return kit.join(a, "bell")


def shards(seed, n, size=(0.05, 0.22), spread=0.06, mat=None, thin=1.0, fan=0.45):
    """A cluster of lattice glass growing along -Y. The attribute `tip` runs from 0 at the root to 1."""
    import random
    r = random.Random(seed); a = []
    for i in range(n):
        h = r.uniform(*size); w = h * r.uniform(0.10, 0.18) * thin; o = kit.lathe([(w * 0.5, 0), (w, h * 0.25), (w * 0.8, h * 0.72), (0.0005, h)], seg=6, mat=mat); o.data.shade_flat()
        o.data.attributes.new("tip", "FLOAT", "POINT").data.foreach_set("value", [min(1.0, max(0.0, v.co.z / h)) for v in o.data.vertices])
        o.data.transform(Matrix.Translation((r.gauss(0, spread), 0.012, r.gauss(0, spread))) @ Matrix.Rotation(r.gauss(0, fan), 4, "Z") @ Matrix.Rotation(math.radians(90) + r.gauss(0, fan), 4, "X")); a.append(o)
    return kit.join(a, "shards")


def scales(M): return kit.join([kit.cyl(0.004, 0.16, (-0.08, -0.03, 0), (0, 90, 0), bevel=0, mat=M["steel"]), kit.cyl(0.004, 0.09, (0, -0.03, 0), bevel=0, mat=M["steel"])] + [kit.lathe([(0.002, -0.085), (0.026, -0.080), (0.034, -0.070)], (x, -0.03, 0), mat=M["rusty"]) for x in (-0.075, 0.075)] + [kit.pipe([(x + d, -0.03, -0.070), (x, -0.03, 0)], 0.0015, M["steel"]) for x in (-0.075, 0.075) for d in (-0.03, 0.03)], "scales")


def cap(M, mat, r=0.108, peak=True):
    a = [kit.lathe([(0, r * 0.62), (r * 0.9, r * 0.60), (r * 1.14, r * 0.40), (r * 1.0, r * 0.08), (r * 0.98, -r * 0.2)], mat=mat), kit.lathe([(r * 1.0, -r * 0.2), (r * 1.02, 0.0)], mat=M["black"])]
    if peak: a.append(kit.grid(lambda u, v: ((u - 0.5) * 2 * r * 0.85, -r * (0.72 + 0.62 * v * (1 - (2 * u - 1) ** 2 * 0.65)) + r * 0.30 * (2 * u - 1) ** 2, -r * 0.18 - 0.022 * v), 14, 5, 0.004, M["black"]))
    return kit.join(a, "cap")

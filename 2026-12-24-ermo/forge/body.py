"""Bodies with a Rocketbox skeleton: loading, borrowed clips, inverse kinematics, poses.

Space here: a body stands at the origin facing -Y, its left is +X. `at(f, l, u)` is forward, left, up in metres.
"""
import json, math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import avatars, kit

B = "Bip01 "
CORE = ["Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head"]
LIMBS = ["Clavicle", "UpperArm", "Forearm", "Hand", "Thigh", "Calf", "Foot", "Toe0"]
FINGERS = [f"Finger{a}{b}" for a in "01234" for b in ("", "1", "2")]
UAL = {"Pelvis": "DEF-hips", "Spine": "DEF-spine.001", "Spine1": "DEF-spine.002", "Spine2": "DEF-spine.003", "Neck": "DEF-neck", "Head": "DEF-head"}
for s in "LR":
    for a, b in zip(LIMBS, ["shoulder", "upper_arm", "forearm", "hand", "thigh", "shin", "foot", "toe"]): UAL[f"{s} {a}"] = f"DEF-{b}.{s}"


def at(f, l, u): return Vector((l, -f, u))
def turn(yaw=0, pitch=0, roll=0):
    """Degrees: yaw to the left, pitch forward, roll to the left."""
    return Quaternion((0, 0, 1), math.radians(yaw)) @ Quaternion((1, 0, 0), math.radians(pitch)) @ Quaternion((0, 1, 0), math.radians(roll))


def frame(d, ref):
    """Rotation with x along d and y as near to ref as it can be."""
    x = d.normalized(); z = x.cross(ref)
    if z.length < 1e-5: z = x.cross(Vector((0.3, 0.5, 0.8)))
    z.normalize(); y = z.cross(x); return Matrix((x, y, z)).transposed().to_quaternion()


# ---------------------------------------------------------------- clips

def clip(name):
    """A clip as world rotations per bone: Rocketbox names, or `ual:Sword_Attack`. Cached as JSON."""
    f = avatars.ROOM / "clips" / (name.replace(":", "_") + ".json")
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True); _ual() if name.startswith("ual:") else _rocketbox(name, f)
    d = json.loads(f.read_text()); return {"R": {k: [Quaternion(q) for q in v] for k, v in d["R"].items()}, "P": [Vector(p) for p in d["P"]], "n": d["n"], "seconds": d["seconds"], "travel": d.get("travel", 0)}


def _save(f, R, P, n, seconds, travel=0.0):
    f.write_text(json.dumps({"n": n, "seconds": seconds, "travel": travel, "R": {k: [[round(x, 5) for x in q] for q in v] for k, v in R.items()}, "P": [[round(x, 5) for x in p] for p in P]}))


def _rocketbox(name, f):
    objs = kit.load(avatars.clip(name)); arm = next(o for o in objs if o.type == "ARMATURE"); sc = bpy.context.scene
    act = arm.animation_data.action; a, b = (round(v) for v in act.frame_range); names = CORE + [f"{s} {l}" for s in "LR" for l in LIMBS + FINGERS]
    R, P, trail = {k: [] for k in names if B + k in arm.pose.bones}, [], []
    helper = next((o for o in objs if o.name.startswith("MotionExtraction")), None)
    for i in range(a, b + 1):
        sc.frame_set(i); m = arm.matrix_world
        for k in R: R[k].append((m @ arm.pose.bones[B + k].matrix).to_quaternion())
        P.append(m @ arm.pose.bones[B + "Pelvis"].head)
        if helper: trail.append(helper.matrix_world.translation.copy())
    drift = P[-1] - P[0]; P = [p - Vector((drift.x, drift.y, 0)) * (i / (len(P) - 1)) for i, p in enumerate(P)]
    tall = 0.9; mid = sum(P, Vector()) / len(P); P = [Vector(((p.x - mid.x) / tall, (p.y - mid.y) / tall, p.z / tall)) for p in P]
    _save(f, R, P, b - a, (b - a) / 30, (trail[-1] - trail[0]).length if trail else 0)
    for o in objs: bpy.data.objects.remove(o)


def _ual():
    """Turns every clip of the Universal Animation Library to the Rocketbox axes at once."""
    room = avatars.ROOM; ref = Body("Police_Male_01", bare=True); objs = kit.load([kit.fetch(f"https://raw.githubusercontent.com/J-Ponzo/gltf-universal-animation-library/main/glTF/{f}", room / "ual" / f) for f in ("AnimationLibrary_Godot_Standard.bin", "AnimationLibrary_Godot_Standard.gltf")][1]); arm = next(o for o in objs if o.type == "ARMATURE"); m = arm.matrix_world
    rest = {k: (m @ arm.data.bones[v].matrix_local).to_quaternion() for k, v in UAL.items()}; head = {k: m @ arm.data.bones[v].head_local for k, v in UAL.items()}
    def bone(n): return m @ arm.data.bones[n].head_local
    fwd, up, fix = Vector((0, -1, 0)), Vector((0, 0, 1)), {}
    for s in "LR":
        h = {n: head[f"{s} {n}"] for n in LIMBS}; t = {n: ref.head[f"{s} {n}"] for n in LIMBS}
        for a, b, r in (("UpperArm", "Forearm", fwd), ("Forearm", "Hand", fwd), ("Thigh", "Calf", fwd), ("Calf", "Foot", fwd), ("Foot", "Toe0", up)):
            fix[f"{s} {a}"] = frame(h[b] - h[a], r) @ frame(t[b] - t[a], r).inverted()
        fix[f"{s} Toe0"] = frame(h["Toe0"] - h["Foot"], up) @ frame(t["Toe0"] - t["Foot"], up).inverted()
        w = bone(f"DEF-f_index.01.{s}") - bone(f"DEF-f_pinky.01.{s}"); v = ref.head[f"{s} Finger1"] - ref.head[f"{s} Finger4"]
        fix[f"{s} Hand"] = frame(bone(f"DEF-f_middle.01.{s}") - h["Hand"], w) @ frame(ref.head[f"{s} Finger2"] - t["Hand"], v).inverted()
    sc = bpy.context.scene; tall = head["Pelvis"].z
    for track in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(track)
    for act in [a for a in bpy.data.actions if "|" not in a.name]:
        arm.animation_data.action = act
        if act.slots: arm.animation_data.action_slot = act.slots[0]
        a, b = act.frame_range; n = max(2, round(b - a)); R, P = {k: [] for k in UAL}, []
        for i in range(n + 1):
            x = a + (b - a) * i / n; sc.frame_set(int(x), subframe=x - int(x))
            for k, v in UAL.items():
                d = (m @ arm.pose.bones[v].matrix).to_quaternion() @ rest[k].inverted(); R[k].append(d @ fix.get(k, Quaternion()) @ ref.rot[k])
            p = m @ arm.pose.bones[UAL["Pelvis"]].head; P.append(Vector((p.x / tall, (p.y - head["Pelvis"].y) / tall, p.z / tall)))
        _save(room / "clips" / f"ual_{act.name}.json", R, P, n, (b - a) / sc.render.fps)
    for o in [*objs, *ref.objects]: bpy.data.objects.remove(o)


# ---------------------------------------------------------------- bodies

class Body:
    def __init__(self, name, tall=1.0, wide=1.0, bare=False):
        """`tall` scales everything, `wide` the girth."""
        files = avatars.avatar(name); objs = kit.load(files[0]); arm = self.arm = next(o for o in objs if o.type == "ARMATURE"); self.name = name; self.tone = None
        bpy.context.view_layer.update(); arm.animation_data_clear(); meshes = [o for o in objs if o.type == "MESH"]
        for o in meshes:
            w = o.matrix_world.copy(); o.parent = None; o.data.transform(Matrix.Scale(tall, 4) @ w); o.matrix_world = Matrix(); o.animation_data_clear()
        w = arm.matrix_world.copy(); arm.parent = None; arm.data.transform(Matrix.Scale(tall, 4) @ w); arm.matrix_world = Matrix()
        for o in objs:
            if o.type not in {"MESH", "ARMATURE"}: bpy.data.objects.remove(o)
        for p in arm.pose.bones: p.matrix_basis = Matrix(); p.rotation_mode = "QUATERNION"
        self.mesh = meshes[0]; self.meshes = meshes; self.extra = []; self.tall = tall
        kit.rest(self.mesh); self.mats = {}
        if not bare:
            for m in self.mesh.data.materials: self._material(m, files)
        self._measure(); self.objects = [arm, *meshes]
        for o in meshes: o.parent = arm
        if wide != 1: self._girth(wide - 1)

    def _material(self, m, files):
        t = kit.Tree(m); p = kit.principled(m); kind = m.name.split(".")[0].split("_")[-1]; self.mats[kind] = m
        images = {f.stem.split("_", 1)[1]: f for f in files if f.suffix != ".fbx"}
        base = next((images[k] for k in sorted(images) if k.startswith(f"{kind}_color")), None)
        for n in list(m.node_tree.nodes):
            if n.type in {"TEX_IMAGE", "NORMAL_MAP"}: m.node_tree.nodes.remove(n)
        def img(path, data):
            n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(path), check_existing=True)
            if data: n.image.colorspace_settings.name = "Non-Color"
            return n
        for s in ("Alpha", "Emission Strength"): p.inputs[s].default_value = 1.0 if s == "Alpha" else 0.0
        if not base: print("no colour for", m.name, sorted(images)); return
        n = img(base, False); m.node_tree.links.new(n.outputs[0], p.inputs["Base Color"])
        if kind == "opacity": m.node_tree.links.new(t.ramp(n.outputs[1], 0.25, 0.6), p.inputs["Alpha"])
        if f"{kind}_normal" in images:
            nm = m.node_tree.nodes.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = 1.3
            m.node_tree.links.new(img(images[f"{kind}_normal"], True).outputs[0], nm.inputs[1]); m.node_tree.links.new(nm.outputs[0], p.inputs["Normal"])

    def _measure(self):
        bones = self.arm.data.bones; self.short = [b.name for b in bones]
        self.head = {b.name.removeprefix(B): b.head_local.copy() for b in bones}; self.rot = {b.name.removeprefix(B): b.matrix_local.to_quaternion() for b in bones}
        self.bl_parent = {b.name.removeprefix(B): b.parent.name.removeprefix(B) if b.parent else None for b in bones}
        self.parent = dict(self.bl_parent)
        for s in "LR": self.parent[f"{s} Thigh"] = "Pelvis"; self.parent[f"{s} Clavicle"] = "Spine2"
        self.order, left = [], list(self.head)
        while left:
            for k in list(left):
                if self.parent[k] is None or self.parent[k] in self.order: self.order.append(k); left.remove(k)
        self.kids = {k: [c for c in self.order if self._under(c, k)] for k in self.order}
        self.leg = self.head["Pelvis"].z; h = self.head
        self.palm = {}
        for s in "LR":
            d = (h[f"{s} Finger2"] - h[f"{s} Hand"]); across = h[f"{s} Finger1"] - h[f"{s} Finger4"]; n = d.cross(across)
            if n.dot(Vector((-0.7 if s == "L" else 0.7, 0, -0.7))) < 0: n = -n
            self.palm[s] = (d.normalized(), across.normalized(), n.normalized())

    def _girth(self, k):
        """Thickens trunk and limbs around their bones, and leaves head, hands and feet."""
        co, W, names = self.weights(); out = np.zeros_like(co)
        for a, b in [("Pelvis", "Spine"), ("Spine", "Spine1"), ("Spine1", "Spine2"), ("Spine2", "Neck")] + [(f"{s} {x}", f"{s} {y}") for s in "LR" for x, y in (("Clavicle", "UpperArm"), ("UpperArm", "Forearm"), ("Forearm", "Hand"), ("Thigh", "Calf"), ("Calf", "Foot"))]:
            p, q = np.array(self.head[a]), np.array(self.head[b]); d = q - p; t = np.clip(((co - p) @ d) / (d @ d), 0, 1)
            if a.endswith("Clavicle"): t[:] = 0.0
            out += (co - p - t[:, None] * d) * W[:, names.index(a)][:, None] * (0.6 if a.endswith("Clavicle") else 1.0)
        self.mesh.data.vertices.foreach_set("co", (co + out * k).astype("f").ravel()); self.mesh.data.update(); kit.rest(self.mesh)

    def _under(self, c, k):
        while c is not None:
            if c == k: return True
            c = self.parent[c]
        return False

    def bone(self, name, head, parent="Pelvis"):
        """Adds a free bone, posed through Pose.M."""
        bpy.context.view_layer.objects.active = self.arm; bpy.ops.object.mode_set(mode="EDIT"); e = self.arm.data.edit_bones.new(B + name)
        e.head = head; e.tail = Vector(head) + Vector((0, 0, 0.1)); e.parent = self.arm.data.edit_bones[B + parent]; bpy.ops.object.mode_set(mode="OBJECT"); self._measure()
        self.arm.pose.bones[B + name].rotation_mode = "QUATERNION"

    def bind(self, obj, bone):
        """Fixes gear, modelled around the body at rest, to one bone."""
        for o in kit.family(obj):
            if o.type != "MESH": raise TypeError(o.name)
            o.vertex_groups.clear(); g = o.vertex_groups.new(name=B + bone); g.add(range(len(o.data.vertices)), 1.0, "REPLACE"); self._rig(o)
            if bone in ("W", "S"): v = o.data.attributes["rest"].data; co = np.empty(len(v) * 3, "f"); v.foreach_get("vector", co); co[2::3] += 1.2; v.foreach_set("vector", co)  # held in the hand, not lying in the mud
        return obj

    def _rig(self, o):
        m = o.modifiers.new("rig", "ARMATURE"); m.object = o.parent = self.arm; self.extra.append(o); kit.rest(o)

    def weights(self):
        """Vertex positions and bone weights of the body as arrays."""
        me = self.mesh.data; co = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); W = np.zeros((len(co), len(self.mesh.vertex_groups)), "f")
        for v in me.vertices:
            for g in v.groups: W[v.index, g.group] = g.weight
        return co, W / np.maximum(W.sum(1, keepdims=True), 1e-6), [g.name.removeprefix(B) for g in self.mesh.vertex_groups]

    def cover(self, obj, tweak=None, near=6, skip=()):
        """Lets cloth follow the body: every point borrows the weights of the nearest skin. `tweak(co, W, names)` may change them."""
        from mathutils.kdtree import KDTree
        co, W, names = self.weights(); keep = np.ones(len(co), bool)
        for k in skip: keep &= W[:, [i for i, n in enumerate(names) if k in n]].sum(1) < 0.3
        idx = np.where(keep)[0]; tree = KDTree(len(idx))
        for j, i in enumerate(idx): tree.insert(co[i], j)
        tree.balance(); me = obj.data; out = np.zeros((len(me.vertices), len(names)), "f")
        for v in me.vertices:
            for _, j, d in tree.find_n(v.co, near): out[v.index] += W[idx[j]] / (d + 0.01) ** 2
        pts = np.array([v.co for v in me.vertices]); out /= out.sum(1, keepdims=True)
        if tweak: out = tweak(pts, out, names); out /= np.maximum(out.sum(1, keepdims=True), 1e-6)
        obj.vertex_groups.clear()
        for j, n in enumerate(names):
            hit = np.where(out[:, j] > 0.01)[0]
            if len(hit):
                g = obj.vertex_groups.new(name=B + n)
                for i in hit: g.add([int(i)], float(out[i, j]), "REPLACE")
        self._rig(obj); return obj

    def skinning(self, pose):
        """Skinning matrices of a pose, per bone."""
        pos = pose.place(); out = {}
        for k in self.order: out[k] = Matrix.Translation(pos[k]) @ (pose.R[k] @ self.rot[k].inverted()).to_matrix().to_4x4() @ Matrix.Translation(-self.head[k])
        return out | pose.M

    def everything(self): return self.arm


# ---------------------------------------------------------------- poses

class Pose:
    """World rotations for all bones and a place for the pelvis. Change it, then `show()`."""

    def __init__(self, body): self.b, self.R, self.P, self.M = body, {k: v.copy() for k, v in body.rot.items()}, body.head["Pelvis"].copy(), {}

    @classmethod
    def of(cls, body, name, phase, loop=True, fingers=0.35):
        """The body in a clip at phase 0..1."""
        p = cls(body); c = clip(name); x = (phase % 1.0 if loop else min(max(phase, 0), 1)) * c["n"]; i = int(x); f = x - i; j = min(i + 1, c["n"])
        for k in body.order:
            if k in c["R"]: p.R[k] = c["R"][k][i].slerp(c["R"][k][j], f)
            elif body.parent[k]: q = body.parent[k]; p.R[k] = p.R[q] @ body.rot[q].inverted() @ body.rot[k]
        p.P = c["P"][i].lerp(c["P"][j], f) * body.leg
        if name.startswith("ual:"): p.curl("L", fingers); p.curl("R", fingers)
        return p

    def copy(self): q = Pose.__new__(Pose); q.b, q.R, q.P, q.M = self.b, {k: v.copy() for k, v in self.R.items()}, self.P.copy(), {k: v.copy() for k, v in self.M.items()}; return q

    def blend(self, other, f):
        q = self.copy(); q.P = self.P.lerp(other.P, f)
        for k in q.R:
            r = other.R[k]; q.R[k] = self.R[k].slerp(r if self.R[k].dot(r) >= 0 else -r, f)
        return q

    def place(self):
        """Joint positions."""
        b, pos = self.b, {}
        for k in b.order:
            q = b.parent[k]; pos[k] = self.P.copy() if q is None else pos[q] + (self.R[q] @ b.rot[q].inverted()) @ (b.head[k] - b.head[q])
        return pos

    def spin(self, bone, q):
        """Turns a bone and what hangs from it, in world axes."""
        for k in self.b.kids[bone]: self.R[k] = q @ self.R[k]
        return self

    def bend(self, yaw=0, pitch=0, roll=0):
        """Spreads a turn over the spine."""
        for k in ("Spine", "Spine1", "Spine2"): self.spin(k, turn(yaw / 3, pitch / 3, roll / 3))
        return self

    def look(self, yaw=0, pitch=0, roll=0): self.spin("Neck", turn(yaw / 3, pitch / 3, roll / 3)); return self.spin("Head", turn(yaw / 1.5, pitch / 1.5, roll / 1.5))

    def whole(self, yaw=0, pitch=0, roll=0):
        self.P = turn(yaw, pitch, roll) @ self.P; return self.spin("Pelvis", turn(yaw, pitch, roll))

    def _limb(self, a, b, c, goal, pole, end_rot=None, twist=0.5):
        body, pos = self.b, self.place(); A = pos[a]; ab = (body.head[b] - body.head[a]).length; bc = (body.head[c] - body.head[b]).length
        d = goal - A; far = min(max(d.length, abs(ab - bc) + 1e-3), (ab + bc) * 0.998); u = d.normalized(); side = pole - u * pole.dot(u)
        side = side.normalized() if side.length > 1e-4 else u.orthogonal().normalized(); x = (ab * ab - bc * bc + far * far) / (2 * far); y = math.sqrt(max(ab * ab - x * x, 0)); mid = A + u * x + side * y; end = A + u * far
        r1, r2 = body.head[b] - body.head[a], body.head[c] - body.head[b]; hinge = r1.cross(r2); now = (mid - A).cross(end - mid)
        if hinge.length < 1e-5: hinge = r1.cross(Vector((0, -1, 0)))
        qa = frame(mid - A, now) @ frame(r1, hinge).inverted(); qb = frame(end - mid, now) @ frame(r2, hinge).inverted()
        for k in body.kids[a]: self.R[k] = (qa if k == a else qb) @ body.rot[k]
        if end_rot is not None:
            w = end_rot @ body.rot[c].inverted(); rel = qb.inverted() @ w; axis = r2.normalized(); t = 2 * math.atan2(Vector(rel[1:]).dot(axis), rel[0]); t = (t + math.pi) % (2 * math.pi) - math.pi
            self.R[b] = qb @ Quaternion(axis, t * twist) @ body.rot[b]
            for k in body.kids[c]: self.R[k] = w @ body.rot[k]
        return self

    def reach(self, side, goal, pole=None, rot=None):
        """Puts a wrist somewhere. `pole` says where the elbow points."""
        out = 1 if side == "L" else -1; pole = pole or at(-0.4, 0.5 * out, -0.8); shoulder = self.place()[f"{side} UpperArm"]; lift = ease((goal.z - shoulder.z + 0.02) / (0.40 * self.b.tall))
        return self._limb(f"{side} UpperArm", f"{side} Forearm", f"{side} Hand", goal, pole.normalized().lerp(at(0.45, 0.88 * out, -0.10), lift), rot)

    def step(self, side, goal, yaw=0, pitch=0, pole=None):
        """Puts an ankle at a place on the ground (goal is the sole: forward, left, up)."""
        g = Vector(goal); q = turn(yaw + (8 if side == "L" else -8), pitch); g = g + q @ Vector((0, 0, self.b.head[f"{side} Foot"].z)) + q @ at(-0.0, 0, 0)
        return self._limb(f"{side} Thigh", f"{side} Calf", f"{side} Foot", g, pole or q @ at(1, 0, 0.05), q @ self.b.rot[f"{side} Foot"], 0.2)

    def feet(self):
        """Where the soles are now, to pin them while the hips move."""
        pos = self.place(); return {s: pos[f"{s} Foot"].copy() for s in "LR"}, {s: self.R[f"{s} Foot"].copy() for s in "LR"}

    def pin(self, feet):
        for s in "LR":
            knee = self.place(); pole = knee[f"{s} Calf"] - (knee[f"{s} Thigh"] + knee[f"{s} Foot"]) / 2; pole = pole if pole.length > 0.03 else at(1, 0, 0)
            self._limb(f"{s} Thigh", f"{s} Calf", f"{s} Foot", feet[0][s], pole + at(0.25, 0, 0), feet[1][s], 0.2)
        return self

    def curl(self, side, amount, thumb=None):
        """Closes a hand: 0 flat, 1 fist."""
        b = self.b; q = self.R[f"{side} Hand"] @ b.rot[f"{side} Hand"].inverted(); d, across, n = b.palm[side]
        for f in "1234":
            for i, s in enumerate(("", "1", "2")):
                k = f"{side} Finger{f}{s}"; axis = d.cross(n); a = amount * (68, 150, 205)[i]
                self.R[k] = q @ Quaternion(axis, math.radians(a)) @ b.rot[k]
        a = amount if thumb is None else thumb
        for i, s in enumerate(("", "1", "2")): k = f"{side} Finger0{s}"; self.R[k] = q @ Quaternion(across, math.radians((-1 if side == "L" else 1) * a * (12, 28, 45)[i])) @ b.rot[k]
        return self

    def grip(self, side, place, axis, close=0.95, elbow=None, roll=0.0, depth=0.075, pos=None):
        """Wraps a hand round a bar at `place`; `axis` runs along the bar towards the thumb."""
        b = self.b; d, across, n = b.palm[side]; axis = axis.normalized(); elbow = elbow or at(-0.9, 0.5 if side == "L" else -0.5, -0.35)
        rest = frame(across, d); shoulder = self.place()[f"{side} UpperArm"]; aim = place - (shoulder.lerp(place, 0.45) + elbow.normalized() * 0.16)
        for _ in range(3):
            along = aim - axis * aim.dot(axis); along = along.normalized() if along.length > 1e-4 else axis.orthogonal(); along = Quaternion(axis, math.radians(roll)) @ along
            q = frame(axis, along) @ rest.inverted(); wrist = place - q @ (d * depth * b.tall + n * 0.032 * b.tall)
            self.reach(side, wrist, elbow, q @ b.rot[f"{side} Hand"]); p = self.place(); aim = place - p[f"{side} Forearm"]
        return self.curl(side, close)

    def bar(self, side):
        """Middle and direction of the bar a closed hand holds."""
        b = self.b; q = self.R[f"{side} Hand"] @ b.rot[f"{side} Hand"].inverted(); d, across, n = b.palm[side]
        return self.place()[f"{side} Hand"] + q @ (d * 0.075 * b.tall + n * 0.032 * b.tall), q @ across, q @ d

    def tool(self, name, place, tip, up):
        """Moves a free bone: gear modelled at the origin with its tip along -Y (forward) and top along +Z."""
        q = frame(tip, up) @ frame(Vector((0, -1, 0)), Vector((0, 0, 1))).inverted(); self.M[name] = Matrix.Translation(place) @ q.to_matrix().to_4x4(); return self

    def show(self, yaw=90):
        """Writes the pose to Blender, facing +X."""
        b = self.b; pos = self.place(); full = {}
        for k in b.order: full[k] = Matrix.Translation(pos[k]) @ self.R[k].to_matrix().to_4x4()
        rest = {k: Matrix.Translation(b.head[k]) @ b.rot[k].to_matrix().to_4x4() for k in b.order}
        for k, m in self.M.items(): full[k] = m @ rest[k]
        for k in b.order:
            q = b.bl_parent[k]; base = full[q] @ rest[q].inverted() @ rest[k] if q else rest[k]; b.arm.pose.bones[B + k].matrix_basis = base.inverted() @ full[k]
        b.arm.rotation_euler = (0, 0, math.radians(yaw)); return self


def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)


def keys(t, *points):
    """Eases between (time, value) pairs. Values may be numbers, tuples, vectors."""
    if t <= points[0][0]: return points[0][1]
    for (a, x), (b, y) in zip(points, points[1:]):
        if t <= b:
            f = ease((t - a) / (b - a)); return tuple(p + (q - p) * f for p, q in zip(x, y)) if isinstance(x, tuple) else x + (y - x) * f
    return points[-1][1]

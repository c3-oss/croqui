"""Rigs for machines: stiff parts on nodes, legs that reach, pistons, hoses, tracks, lamps.

    rig = walker.Rig()
    rig.node("hull", (0, 0, 1.2))                       # a joint, at its place in the rest pose
    rig.add("hull", *parts)                             # parts are modelled where they sit at rest
    rig.leg("fl", "hull", hip, knee, ankle)             # nodes fl.a, fl.b, fl.c; parts go on them the same way
    rig.piston("hull", p, "fl.a", q, 0.03, dark, steel)
    rig.hose("hull", p, "fl.b", q, 0.02, rubber)

    def pose(i):
        rig.clear()
        rig.set("hull", move=(0, 0, 0.05), rot=(0, 4, 0))
        rig.reach("fl", (0.8, 0.5, 0.0))                # where the ankle goes, in model space
        rig.solve()
    sheet.anim("walk", rig.root, 8, pose)

The machine faces +X, +Y is its left. Angles are degrees, moves are metres."""
import math, random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import kit


# ---------------------------------------------------------------- time

def smooth(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)


EASE = {"smooth": smooth, "line": lambda t: t, "in": lambda t: t * t * t, "out": lambda t: 1 - (1 - t) ** 3,
        "hit": lambda t: min(1, t * 1.6) ** 2, "over": lambda t: 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2}


def key(t, *keys):
    """A value at time t from (time, value) or (time, value, ease) keys. Values are numbers or tuples; the ease leads into its key."""
    last = keys[0]
    for k in keys:
        if t < k[0]:
            f = EASE[k[2] if len(k) > 2 else "smooth"]((t - last[0]) / max(1e-6, k[0] - last[0]))
            mix = lambda a, b: a + (b - a) * f
            return tuple(map(mix, last[1], k[1])) if isinstance(k[1], (tuple, list)) else mix(last[1], k[1])
        last = k
    return last[1]


def about(axis, degrees): return Matrix.Rotation(math.radians(degrees), 3, Vector(axis))
def _turn(rot): return rot if isinstance(rot, Matrix) else Euler([math.radians(a) for a in rot]).to_matrix()


def gait(t, stride=0.6, lift=0.2, duty=0.6):
    """Foot offset (forward, up) at phase t. The foot is on the ground for `duty` of the cycle."""
    t %= 1
    if t < duty: return stride * (0.5 - t / duty), 0.0
    s = (t - duty) / (1 - duty); return stride * (smooth(s) - 0.5), lift * math.sin(math.pi * s)


def toss(t, v, floor=0.0, start=0.0, g=9.8, bounce=0.3):
    """Where a thrown part is after t seconds, as a move. `start` is its height above `floor`."""
    x, y, z, vx, vy, vz = 0.0, 0.0, start, *v
    step = 1 / 120
    for _ in range(int(max(0, t) / step)):
        vz -= g * step; x += vx * step; y += vy * step; z += vz * step
        if z < floor: z = floor; vz = -vz * bounce if vz < -0.6 else 0; vx *= 0.7; vy *= 0.7
    return x, y, z - start


# ---------------------------------------------------------------- shapes between points

def _along(a, b, up=(0, 0, 1)):
    """A turn that takes +Z to a->b and keeps +X near `up`."""
    z = (Vector(b) - Vector(a)).normalized(); u = Vector(up)
    if abs(z.dot(u.normalized())) > 0.98: u = Vector((1, 0, 0))
    x = (u - z * u.dot(z)).normalized(); y = z.cross(x)
    return Matrix((x, y, z)).transposed()


def rod(a, b, r, mat=None, r2=None, seg=20, bevel=0.006):
    """A round bar from a to b."""
    o = kit.cyl(r, (Vector(b) - Vector(a)).length, r2=r2, seg=seg, bevel=bevel, mat=mat)
    o.data.transform(Matrix.Translation(a) @ _along(a, b).to_4x4()); return o


def beam(a, b, w, h, mat=None, w2=None, h2=None, bevel=0.012, up=(0, 0, 1), over=0.0):
    """A tapering box from a to b. `h` is its size towards `up`, `w` across. `over` lets it pass both ends."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized() * over; a, b = a - d, b + d; n = (b - a).length
    o = kit.box((h, w, n), bevel=bevel, mat=mat)
    for v in o.data.vertices:
        k = v.co.z / n; v.co.x *= 1 + ((h2 or h) / h - 1) * k; v.co.y *= 1 + ((w2 or w) / w - 1) * k
    o.data.transform(Matrix.Translation(a) @ _along(a, b, up).to_4x4()); o.data.update(); return o


def loft(sections, mat=None, seg=6, angle=40, name="shell"):
    """A rounded shell along X. Sections are (x, width, z0, z1, radius) or (x, width, z0, z1, radius, y)."""
    ring = []
    for s in sections:
        x, w, z0, z1, r = s[:5]; y0 = s[5] if len(s) > 5 else 0; r = min(r, w / 2 - 1e-4, (z1 - z0) / 2 - 1e-4)
        pts = []
        for cy, cz, a0 in ((w / 2 - r, z1 - r, 0), (-w / 2 + r, z1 - r, 90), (-w / 2 + r, z0 + r, 180), (w / 2 - r, z0 + r, 270)):
            for i in range(seg + 1):
                a = math.radians(a0 + 90 * i / seg); pts.append((x, y0 + cy + r * math.cos(a), cz + r * math.sin(a)))
        ring.append(pts)
    n = len(ring[0]); verts = [p for r in ring for p in r]
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(ring) - 1) for i in range(n)]
    faces += [tuple(range(n))[::-1], tuple(range((len(ring) - 1) * n, len(ring) * n))]
    def build(bm):
        v = [bm.verts.new(p) for p in verts]
        for f in faces: bm.faces.new([v[i] for i in f])
    return kit._done(kit._bm(name, build), mat=mat, angle=angle)


def cut(obj, tool):
    """Takes the shape of `tool` out of `obj`."""
    m = obj.modifiers.new("cut", "BOOLEAN"); m.object = tool; m.operation = "DIFFERENCE"; m.solver = "EXACT"
    if not tool.data.materials: tool.data.materials.append(obj.data.materials[0])
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
    obj.modifiers.clear(); obj.data = me; kit.drop(tool); kit._smooth(me, 35); return obj


def bolts(points, normal=(0, 0, 1), r=0.018, h=0.014, mat=None):
    """Bolt heads on a surface, one object."""
    q = _along((0, 0, 0), normal).to_4x4(); made = []
    for p in points:
        o = kit.cyl(r, h, seg=6, bevel=0.003, mat=mat); o.data.transform(Matrix.Translation(p) @ q); made.append(o)
    return kit.join(made, "bolts")


def text(words, size, at, rot=(90, 0, 90), mat=None, deep=0.004):
    """Painted letters. `rot` (90, 0, 90) reads from +X, (90, 0, 0) from -Y, (90, 0, 180) from +Y, (0, 0, 90) from above."""
    cu = bpy.data.curves.new("text", "FONT"); cu.body = words; cu.size = size * 1.2; cu.font = kit.font(); cu.extrude = deep; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.offset = size * 0.006
    o = bpy.data.objects.new("text", cu); bpy.context.scene.collection.objects.link(o)
    if mat: cu.materials.append(mat)
    o.location = at; o.rotation_euler = [math.radians(a) for a in rot]; bpy.context.view_layer.update()
    return kit.join([o], "text")


# ---------------------------------------------------------------- paint

def _base(mat):
    t = kit.Tree(mat); p = kit.principled(mat); mat["gb"] = 0; return t, p, t.source(p.inputs["Base Color"])


def _at(t, axis): return t.xyz(t.node("TexCoord", 3), "xyz".index(axis))


def band(mat, axis, lo, hi, color):
    """Paints a stripe where lo < axis < hi, in the coordinates of the model at rest. Call before `kit.weather`."""
    t, p, c = _base(mat); v = _at(t, axis)
    inside = t.mul(t.math("GREATER_THAN", v, lo), t.math("LESS_THAN", v, hi))
    t.put(p.inputs["Base Color"], t.mix(inside, c, (*color, 1))); return mat


def seams(mat, x=(), y=(), z=(), width=0.014, dark=0.25):
    """Panel gaps drawn as dark lines at these places."""
    t, p, c = _base(mat); line = 0.0
    for axis, places in (("x", x), ("y", y), ("z", z)):
        for at in places:
            line = t.math("MAXIMUM", line, t.math("LESS_THAN", t.math("ABSOLUTE", t.math("SUBTRACT", _at(t, axis), at)), width / 2))
    t.put(p.inputs["Base Color"], t.mix(line, c, t.mix(1.0, c, (dark, dark, dark, 1), "MULTIPLY"))); return mat


def _box_distance(t, lo, hi, r):
    c = [(a + b) / 2 for a, b in zip(lo, hi)]; half = [max(0.0, (b - a) / 2 - r) for a, b in zip(lo, hi)]
    v = t.node("VectorMath", 0, {"operation": "SUBTRACT"}, _0=t.node("TexCoord", 3), _1=c); v = t.node("VectorMath", 0, {"operation": "ABSOLUTE"}, _0=v)
    v = t.node("VectorMath", 0, {"operation": "SUBTRACT"}, _0=v, _1=half); v = t.node("VectorMath", 0, {"operation": "MAXIMUM"}, _0=v, _1=(0, 0, 0))
    return t.math("SUBTRACT", t.node("VectorMath", 1, {"operation": "LENGTH"}, _0=v), r)


def area(mat, lo, hi, color, r=0.05):
    """Paints everything inside a rounded box of model space: windows, panels, labels."""
    t, p, c = _base(mat); t.put(p.inputs["Base Color"], t.mix(t.math("LESS_THAN", _box_distance(t, lo, hi, r), 0.0), c, (*color, 1))); return mat


def outline(mat, lo, hi, width=0.016, dark=0.25, r=0.05):
    """Draws the gap around a door or hatch where a rounded box meets the surface."""
    t, p, c = _base(mat); d = t.math("LESS_THAN", t.math("ABSOLUTE", _box_distance(t, lo, hi, r)), width / 2)
    t.put(p.inputs["Base Color"], t.mix(d, c, t.mix(1.0, c, (dark, dark, dark, 1), "MULTIPLY"))); return mat


def hazard(name, a, b, width=0.10, along=(0, 1, 1)):
    """Diagonal stripes of two linear colours. `along` is the direction they march in."""
    m = kit.paint(name, a); t, p, c = _base(m); n = Vector(along).normalized() / (2 * width)
    d = t.node("VectorMath", 1, {"operation": "DOT_PRODUCT"}, _0=t.node("TexCoord", 3), _1=tuple(n))
    t.put(p.inputs["Base Color"], t.mix(t.math("GREATER_THAN", t.math("FRACT", d), 0.5), c, (*b, 1))); return m


def lamp(name, on, off=None):
    """A light whose strength `glow(mat, k)` sets. Colours are "#hex"."""
    on = kit.rgb(on); off = kit.rgb(off) if off else tuple(v * 0.16 + 0.01 for v in on)
    m = kit.paint(name, off, vary=0); t = kit.Tree(m); p = kit.principled(m)
    p.inputs["Emission Color"].default_value = (*on, 1); v = m.node_tree.nodes.new("ShaderNodeValue"); v.name = "power"; v.outputs[0].default_value = 1
    t.put(p.inputs["Emission Strength"], v.outputs[0]); m["ao"] = 0.4; return m


def glow(mat, k): mat.node_tree.nodes["power"].outputs[0].default_value = max(0.0, min(1.0, k))


def scorched(mats, reach=1.0):
    """Lets `char(mats, k)` blacken these materials from clean (0) to burnt (1). Call after `kit.weather`."""
    for m in mats:
        t, p, c = _base(m); v = m.node_tree.nodes.new("ShaderNodeValue"); v.name = "char"; v.outputs[0].default_value = 0
        n = t.noise(t.node("TexCoord", 3), 2.6 / reach, 5.0, 0.7)
        t.put(p.inputs["Base Color"], t.mix(t.mul(t.ramp(t.math("ADD", n, t.mul(v.outputs[0], 0.62)), 0.72, 0.92), 0.93), c, (0.012, 0.011, 0.010, 1)))


def char(mats, k):
    for m in mats: m.node_tree.nodes["char"].outputs[0].default_value = k


# ---------------------------------------------------------------- the rig

class Rig:
    def __init__(self, name="rig"):
        self.root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(self.root)
        self.rest, self.up, self.parts = {"root": Vector()}, {"root": None}, {}
        self.legs, self.links, self.tracks, self.said, self.aims = {}, [], {}, {}, {}
        self.world, self.free = {}, {}

    def node(self, name, at, parent="root"):
        self.rest[name] = Vector(at); self.up[name] = parent; return name

    def add(self, node, *objs):
        """Fixes parts to a node. Several calls make several objects, which `show` can hide by the returned object."""
        flat = [o for g in objs for o in (g if isinstance(g, (list, tuple)) else [g])]
        o = kit.join(flat, node); o.parent = self.root; self.parts.setdefault(node, []).append(o); return o

    def leg(self, name, parent, hip, knee, ankle):
        """Two bones that bend towards the rest knee, and a foot that stays level."""
        self.node(name + ".a", hip, parent); self.node(name + ".b", knee, name + ".a"); self.node(name + ".c", ankle, name + ".b")
        self.legs[name] = (Vector(hip), Vector(knee), Vector(ankle)); return name

    def piston(self, na, a, nb, b, r, barrel, bar, split=0.55):
        """A hydraulic ram between two nodes."""
        a, b = Vector(a), Vector(b); m = a.lerp(b, split); d = (b - a).normalized()
        one = kit.join([rod(a, m, r, barrel), rod(m - d * 0.04, m + d * 0.02, r * 1.22, barrel), kit.ball(r * 1.3, a, mat=barrel)], "barrel")
        two = kit.join([rod(a.lerp(b, 1 - split * 0.95), b, r * 0.55, bar), kit.ball(r * 1.1, b, mat=barrel)], "bar")
        for o in (one, two): o.parent = self.root
        self.links.append(("piston", na, a, nb, b, one, two))

    def hose(self, na, a, nb, b, r, mat, slack=1.25, out_a=None, out_b=None, side=(0, 0, 0)):
        """A hose of fixed length that hangs between two nodes. `out_a` and `out_b` are the ways it leaves its sockets."""
        a, b = Vector(a), Vector(b); o = kit.pipe([a, a.lerp(b, 0.25), a.lerp(b, 0.5), a.lerp(b, 0.75), b], r, mat); o.parent = self.root
        self.links.append(("hose", na, a, nb, b, o, r, (b - a).length * slack, Vector(out_a or (0, 0, 0)), Vector(out_b or (0, 0, 0)), Vector(side)))
        return o

    def track(self, name, node, wheels, y, width, mats, pitch=0.13, thick=0.035, tooth=0.03):
        """A belt of plates around `wheels` [(x, z, r), ...] at `y`. Move it with `roll(name, metres)`."""
        pts = np.array([(x + r * math.cos(a), z + r * math.sin(a)) for x, z, r in wheels for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
        turns = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        order = sorted(range(len(pts)), key=lambda i: tuple(pts[i])); hull = []
        for seq in (order, order[::-1]):
            part = []
            for i in seq:
                p = pts[i]
                while len(part) > 1 and turns(part[-2], part[-1], p) <= 0: part.pop()
                part.append(p)
            hull += part[:-1]
        hull = np.array(hull + hull[:1]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(hull, axis=0), axis=1))]
        n = round(d[-1] / pitch); step = d[-1] / n
        link = kit.join([kit.box((step * 0.88, width, thick), bevel=0.006, mat=mats[0]), kit.box((step * 0.30, width * 0.96, tooth), (0, 0, thick), bevel=0.006, mat=mats[-1])], "link")
        co = np.array([v.co for v in link.data.vertices]); k = len(co)
        belt = kit.join([kit.copy(link) for _ in range(n)], name); kit.drop(link); belt.parent = self.root
        a = belt.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.tile(co + (0, y, 0), (n, 1)).astype("f").ravel())
        self.tracks[name] = {"node": node, "belt": belt, "co": co, "n": n, "step": step, "hull": hull, "d": d, "y": y, "at": 0.0, "k": k}
        return belt, step

    # -------- posing

    def clear(self): self.said, self.aims, self.free = {}, {}, {}

    def set(self, node, move=(0, 0, 0), rot=(0, 0, 0), size=1.0):
        """Moves and turns a node from its rest place. `rot` is degrees around X, Y, Z or a matrix, such as `about(axis, degrees)`."""
        assert node in self.rest, node
        self.said[node] = (Vector(move), _turn(rot), size)

    def reach(self, leg, to, foot=(0, 0, 0)):
        """Puts the ankle at a point of model space. `foot` turns the foot from level."""
        self.aims[leg] = (Vector(to), Euler([math.radians(a) for a in foot]).to_matrix())

    def put(self, node, at, rot=(0, 0, 0)):
        """Places a node in model space, whatever its parent does. `rot` is in degrees or a matrix."""
        self.free[node] = Matrix.Translation(at) @ _turn(rot).to_4x4()

    def roll(self, track, metres): self.tracks[track]["at"] = metres

    def show(self, objs, on=True):
        for o in objs if isinstance(objs, (list, tuple)) else [objs]: o.hide_render = not on

    def spot(self, node, p): return self.world[node] @ (Vector(p) - self.rest[node])

    def _place(self, name):
        if name in self.world: return self.world[name]
        if name in self.free: self.world[name] = self.free[name]; return self.free[name]
        if name == "root": base = Matrix()
        else: base = self._place(self.up[name]) @ Matrix.Translation(self.rest[name] - self.rest[self.up[name]])
        move, rot, size = self.said.get(name, (Vector(), Matrix.Identity(3), 1.0))
        self.world[name] = base @ Matrix.Translation(move) @ rot.to_4x4() @ Matrix.Diagonal((size, size, size, 1)); return self.world[name]

    def _bend(self, name):
        hip0, knee0, ankle0 = self.legs[name]; to, foot = self.aims[name]
        base = self._place(self.up[name + ".a"]); hip = base @ (hip0 - self.rest[self.up[name + ".a"]])
        l1, l2 = (knee0 - hip0).length, (ankle0 - knee0).length
        def frame(h, k, a): d = (k - h).normalized(); u = (a - h).normalized(); n = u.cross(k - h).normalized(); return Matrix((d, n, d.cross(n))).transposed(), n
        def low(k, a, n): d = (a - k).normalized(); return Matrix((d, n, d.cross(n))).transposed()
        r0, n0 = frame(hip0, knee0, ankle0)
        d = to - hip; far = min(max(d.length, abs(l1 - l2) + 1e-3), (l1 + l2) * 0.9995); u = d.normalized()
        pole = base.to_3x3().normalized() @ (knee0 - hip0); v = (pole - u * pole.dot(u)).normalized()
        a = (l1 * l1 - l2 * l2 + far * far) / (2 * far); knee = hip + u * a + v * math.sqrt(max(0, l1 * l1 - a * a)); ankle = hip + u * far
        r1, n1 = frame(hip, knee, ankle)
        self.world[name + ".a"] = Matrix.Translation(hip) @ (r1 @ r0.transposed()).to_4x4()
        self.world[name + ".b"] = Matrix.Translation(knee) @ (low(knee, ankle, n1) @ low(knee0, ankle0, n0).transposed()).to_4x4()
        self.world[name + ".c"] = Matrix.Translation(ankle) @ foot.to_4x4()

    def solve(self):
        self.world = {}
        for leg in self.aims: self._bend(leg)
        for name in self.rest: self._place(name)
        for name, objs in self.parts.items():
            for o in objs: o.matrix_basis = self.world[name] @ Matrix.Translation(-self.rest[name])
        for l in self.links:
            if l[0] == "piston":
                _, na, a, nb, b, one, two = l; p, q = self.spot(na, a), self.spot(nb, b)
                turn = ((b - a).rotation_difference(q - p)).to_matrix().to_4x4()
                one.matrix_basis = Matrix.Translation(p) @ turn @ Matrix.Translation(-a); two.matrix_basis = Matrix.Translation(q) @ turn @ Matrix.Translation(-b)
            else:
                _, na, a, nb, b, o, r, long, da, db, side = l; p, q = self.spot(na, a), self.spot(nb, b)
                da, db = self.world[na].to_3x3() @ da, self.world[nb].to_3x3() @ db
                d = (q - p).length; sag = 0.45 * math.sqrt(max(0, long * long - d * d)); down = Vector((0, 0, -1)) + side
                line = [p, p.lerp(q, 0.25) + da * 0.8 + down * sag * 0.75, p.lerp(q, 0.5) + (da + db) * 0.3 + down * sag, p.lerp(q, 0.75) + db * 0.8 + down * sag * 0.75, q]
                for i, (bp, c) in enumerate(zip(o.data.splines[0].bezier_points, line)):
                    if 0 < i < 4: c.z = max(c.z, r * 1.2)
                    bp.co = c
        for t in self.tracks.values():
            s = (np.arange(t["n"]) * t["step"] + t["at"]) % t["d"][-1]
            x, z = np.interp(s, t["d"], t["hull"][:, 0]), np.interp(s, t["d"], t["hull"][:, 1]); e = t["step"] * 0.4
            x0, z0 = (np.interp((s - e) % t["d"][-1], t["d"], t["hull"][:, i]) for i in (0, 1)); x1, z1 = (np.interp((s + e) % t["d"][-1], t["d"], t["hull"][:, i]) for i in (0, 1))
            tx, tz = x1 - x0, z1 - z0; m = np.maximum(np.hypot(tx, tz), 1e-6); tx, tz = tx / m, tz / m; nx, nz = tz, -tx
            c = t["co"]; px = x[:, None] + c[:, 0] * tx[:, None] + c[:, 2] * nx[:, None]; pz = z[:, None] + c[:, 0] * tz[:, None] + c[:, 2] * nz[:, None]
            v = np.stack([px, np.broadcast_to(c[:, 1] + t["y"], px.shape), pz], -1).astype("f")
            t["belt"].data.vertices.foreach_set("co", v.ravel()); t["belt"].data.update(); w = t["node"]
            t["belt"].matrix_basis = self.world[w] @ Matrix.Translation(-self.rest[w])
        bpy.context.view_layer.update()

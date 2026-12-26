"""The packs of the Verge. `python3 forge/verge.py` writes content/props/verge.json; in Blender it draws art/props/verge*.

Draw all, or some: `tools/heavy blender -b --factory-startup -P forge/verge.py -- houses places small traces moving`."""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parent.parent

# Walls: axis, where, from, to, height at both ends, openings (kind, from, to). Doors are open to feet.
# Things: kind, x, y, turn. All in game metres from the foot.
HOUSES = {
    "house_ruin_1": {"style": "brick", "size": (10, 8), "walls": [
        ("x", -4, -5, 5, 2.7, 2.5, [("win", -3.4, -2.0), ("win", 1.9, 3.3)]), ("y", -5, -4, 4, 2.7, 1.5, [("win", -0.6, 0.8)]),
        ("y", 0.5, -4, 1.5, 2.5, 0.7, [("door", -1.0, 0.5)]), ("x", 1, -5, 0.5, 1.3, 0.8, [("door", -3.0, -1.5)]),
        ("y", 5, -4, 4, 1.7, 0.6, [("win", -2.6, -1.2), ("door", 1.0, 2.5)]), ("x", 4, -5, 5, 1.0, 0.6, [("door", -1.0, 0.5), ("low", 2.0, 3.6)])],
        "things": [("bed", -3.9, -2.8, 0), ("stove", 3.0, -3.45, 0), ("counter", 1.6, -3.45, 0), ("sofa", -3.6, 3.2, 180), ("bricks", 4.0, 3.1, 0)], "tall": 2.4},
    "house_ruin_2": {"style": "siding", "size": (9, 8), "walls": [
        ("x", -4, -4.5, 4.5, 2.6, 2.6, [("win", -2.6, -1.1), ("win", 1.6, 3.0)]), ("y", -4.5, -4, 4, 2.6, 2.0, [("win", -1.2, 0.3)]),
        ("y", 1, -4, -0.5, 2.5, 1.6, [("door", -2.0, -0.5)]),
        ("y", 4.5, -4, 4, 1.8, 0.5, [("door", 0.5, 2.0)]), ("x", 4, -4.5, 4.5, 0.8, 0.5, [("door", -1.5, 0.0)])],
        "things": [("sofa", -2.2, -3.2, 0), ("floorlamp", -3.9, -3.4, 0), ("tv", -3.9, 0.8, 270), ("fridge", 4.0, -3.4, 0), ("table", 0.2, 2.3, 20)], "tall": 2.4,
        "lamps": [{"at": [-3.85, -3.35, 1.6], "color": "#ffae62", "radius": 7.0, "power": 1.0, "flicker": "failing"}, {"at": [-3.4, 0.8, 0.8], "color": "#8fb4c8", "radius": 3.0, "power": 0.35, "flicker": "failing"}], "sound": "buzz"},
    "house_ruin_3": {"style": "brick", "size": (12, 9), "walls": [
        ("x", -4.5, -6, 2, 2.8, 2.0, [("win", -4.6, -3.0), ("win", -1.0, 0.5)]), ("y", -6, -4.5, 4.5, 2.8, 0.8, [("win", -2.4, -0.9)]),
        ("y", 2, -4.5, 0.5, 2.0, 1.0, [("door", -2.0, -0.5)]), ("x", 0.5, -6, 6, 1.0, 1.4, [("door", -3.5, -2.0), ("door", 3.0, 4.5)]),
        ("y", 6, 0.5, 4.5, 1.4, 0.5, []), ("x", 4.5, -6, 6, 0.6, 0.5, [("door", -0.5, 1.0)])],
        "things": [("chimney", 1.4, -4.0, 0), ("bath", -5.4, 1.5, 90), ("bricks", 4.2, 2.9, 0), ("bricks", -1.6, -3.4, 0), ("counter", 5.4, 2.4, 90)], "tall": 2.4},
    "house_ruin_4": {"style": "frame", "size": (9, 7), "walls": [
        ("x", -3.5, -4.5, 4.5, 2.6, 2.6, [("win", -3.0, -1.6), ("door", 1.0, 2.5)]), ("y", -4.5, -3.5, 3.5, 2.6, 2.2, [("win", -0.7, 0.8)]),
        ("x", 0, -4.5, 0, 2.3, 0.9, [("door", -2.5, -1.0)]),
        ("y", 4.5, -3.5, 3.5, 2.4, 0.7, [("door", 0.0, 1.5)]), ("x", 3.5, -4.5, 4.5, 0.9, 0.7, [("door", -0.5, 1.0)])],
        "things": [("boiler", -3.9, -2.9, 0), ("springs", -2.9, 1.9, 0), ("stove", 3.9, -2.8, 0), ("char", 1.6, 1.0, 0)], "tall": 2.2,
        "fx": [{"kind": "smoke", "at": [1.6, 1.0, 0.4], "size": 0.5}]},
    "house_ruin_5": {"style": "brick", "size": (9, 9), "walls": [
        ("x", -4.5, -4.5, 4.5, 5.4, 2.4, [("win", -3.2, -1.8), ("win", 1.2, 2.6), ("high", -3.2, -1.8)]), ("y", -4.5, -4.5, 4.5, 5.4, 1.6, [("win", -2.6, -1.1), ("high", -3.0, -1.9)]),
        ("y", 0, -4.5, 0, 2.4, 1.2, [("door", -1.5, 0.0)]),
        ("y", 4.5, -4.5, 4.5, 1.6, 0.6, [("win", -3.0, -1.6), ("door", 0.5, 2.0)]), ("x", 4.5, -4.5, 4.5, 0.8, 0.5, [("door", -2.0, -0.5)])],
        "things": [("bricks", 3.3, 3.3, 0), ("stair", 1.65, -3.75, 0), ("sofa", -3.7, 2.6, 270), ("table", 1.9, 0.6, 35)], "tall": 4.0},
    "house_ruin_6": {"style": "siding", "size": (8, 7), "walls": [
        ("x", -3.5, -4, 4, 2.5, 2.5, [("win", -2.6, -1.2), ("win", 1.4, 2.8)]), ("y", -4, -3.5, 3.5, 2.5, 2.3, [("win", -0.5, 0.9)]),
        ("x", 0, -4, 0.5, 2.0, 0.8, [("door", -2.5, -1.0)]),
        ("y", 4, -3.5, 3.5, 2.3, 0.8, [("door", -0.5, 1.0)]), ("x", 3.5, -4, 4, 1.0, 0.7, [("door", 0.5, 2.0)])],
        "things": [("bed", 2.9, -2.4, 0), ("bath", -3.4, -2.6, 90), ("fridge", -3.5, 0.6, 90), ("counter", -2.2, 2.9, 180)], "tall": 2.3},
}
SOLID = {"bed": (1.5, 2.0), "sofa": (2.0, 1.0), "bath": (1.6, 1.0), "stove": (1.0, 1.0), "fridge": (1.0, 1.0), "counter": (1.6, 1.0), "bricks": (2.0, 1.5),
         "chimney": (1.0, 1.0), "boiler": (1.0, 1.0), "springs": (1.5, 2.0), "tv": (1.0, 0.5), "stair": (2.5, 1.0), "char": (1.5, 1.5)}


def house_blocks(plan):
    out = []
    for axis, at, a, b, _, _, opens in plan["walls"]:
        cuts = sorted((o[1], o[2]) for o in opens if o[0] == "door"); start = a
        for c, d in [*cuts, (b, b)]:
            if c - start > 0.05: out.append([start, at - 0.25, c, at + 0.25] if axis == "x" else [at - 0.25, start, at + 0.25, c])
            start = d
    for kind, x, y, turn in plan["things"]:
        if kind in SOLID:
            w, d = SOLID[kind]; w, d = (d, w) if turn % 180 == 90 else (w, d); out.append([x - w / 2, y - d / 2, x + w / 2, y + d / 2])
    return [[round(v, 2) for v in r] for r in out]


def along(half, y=False, gap=None):
    """A thin run of 2 * half metres, with a gap to walk through."""
    runs = [(-half, half)] if not gap else [(-half, gap[0]), (gap[1], half)]
    return [[-0.25, a, 0.25, b] if y else [a, -0.25, b, 0.25] for a, b in runs]


def lamp(x, y, z, color, radius, power=1.0, flicker="steady"): return {"at": [x, y, z], "color": color, "radius": radius, "power": power, "flicker": flicker}


def tower_casts():
    """Tank, pipe and legs of the water tower. The legs lean, so each comes in three pieces."""
    legs = [{"at": [round(q, 2) for q in (sx * c - 0.16, sy * c - 0.16, sx * c + 0.16, sy * c + 0.16)], "from": a, "to": b} for sx in (-1, 1) for sy in (-1, 1) for c, a, b in ((1.88, 0, 3), (1.63, 3, 6), (1.37, 6, 9.4))]
    return [{"at": [-2.2, -2.2, 2.2, 2.2], "from": 9.5, "to": 12.6, "round": True}, {"at": [-0.18, -0.18, 0.18, 0.18], "to": 9.6, "round": True}, *legs]


def registry():
    out = []
    def add(sheet, id, blocks=(), tall=0, **more): out.append({"id": id, "sheet": f"props/{sheet}", "frame": id, "blocks": [list(b) for b in blocks], "tall": tall, **more})
    for id, plan in HOUSES.items():
        add("verge_houses", id, house_blocks(plan), plan["tall"], **{k: plan[k] for k in ("lamps", "fx", "sound") if k in plan})
    add("verge_places", "garage", [(-2, -3, 2, 3)], 2.6)
    add("verge_places", "shed_1", [(-1.25, -1, 1.25, 1)], 2.2)
    add("verge_places", "shed_2", [(-1.5, -1, 1.5, 1)], 2.2)
    add("verge_places", "greenhouse", [(-1.5, -3, 1.5, 3)], 0.8)
    add("verge_places", "gas_station", [(2, -6, 8, -1), (-5.25, 0.75, -4.75, 1.25), (-5.25, 4.75, -4.75, 5.25), (-1.25, 0.75, -0.75, 1.25), (-1.25, 4.75, -0.75, 5.25), (-5, 2.5, -1, 3.5)], 3.2,
        lamps=[lamp(-3, 3, 4.1, "#cfe3d2", 9.0, 0.9, "failing"), lamp(5.0, -0.7, 2.6, "#ffb060", 5.0, 0.6)], sound="buzz")
    add("verge_places", "silo", [(-2, -1, 2, 1), (-1, -2, 1, 2), (-1.5, -1.5, 1.5, 1.5)], 9.0, high=9.6)
    add("verge_places", "water_tower", [(-2.25, -2.25, -1.75, -1.75), (1.75, -2.25, 2.25, -1.75), (-2.25, 1.75, -1.75, 2.25), (1.75, 1.75, 2.25, 2.25), (-0.5, -0.5, 0.5, 0.5)], 6.0, casts=tower_casts(),
        lamps=[lamp(0, 0, 13.7, "#ff4a30", 7.0, 0.7, "beacon")])
    add("verge_places", "pool_empty", [(-2, -4, 2, 4)])
    add("verge_places", "trampoline", [(-1.75, -1, 1.75, 1), (-1, -1.75, 1, 1.75)])
    add("verge_places", "tractor", [(-1.75, -1, 1.75, 1)], 1.6)
    add("verge_places", "pivot_arm_1", [(-6, -1.5, -5, 1.5), (5, -1.5, 6, 1.5)], 0)
    add("verge_places", "pivot_arm_2", [(-1.5, -6, 1.5, -5), (-1.5, 5, 1.5, 6)], 0)
    for i in range(1, 9):
        gap = (-0.5, 1.5) if i in (3, 4) else None; y = i % 2 == 0
        add("verge", f"fence_wood_{i}", along(2, y, gap), 1.8)
        add("verge", f"fence_wire_{i}", along(2, y, gap), 0)
        if i < 5: add("verge", f"fence_picket_{i}", along(2, y, gap), 0.9)
    add("verge", "mailbox", [(-0.25, -0.25, 0.25, 0.25)])
    add("verge", "hay_bale_1", [(-0.75, -0.75, 0.75, 0.75)], 1.4); add("verge", "hay_bale_2", [(-1, -0.75, 1, 0.75)], 1.0)
    for id in ("scarecrow", "scarecrow_2", "scarecrow_3", "scarecrow_4"): add("verge", id, [(-0.25, -0.25, 0.25, 0.25)])
    add("verge", "depot_locker", [(-2, -0.5, 2, 0.5)], 2.1, lamps=[lamp(0, 0.6, 2.2, "#ffab40", 6.0, 0.9), lamp(-0.25, 0.45, 1.3, "#ffd9a0", 2.0, 0.5)], sound="locker")
    add("verge", "drone_pad", lamps=[lamp(-1.4, 1.4, 0.2, "#ffab40", 2.5, 0.5, "strobe"), lamp(1.4, 1.4, 0.2, "#ffab40", 2.5, 0.5, "strobe"), lamp(1.4, -1.4, 0.2, "#ffab40", 2.5, 0.5, "strobe")])
    add("verge", "clothesline", [(-2.25, -0.25, -1.75, 0.25), (1.75, -0.25, 2.25, 0.25)])
    add("verge", "dog_house", [(-0.5, -0.5, 0.5, 0.5)]); add("verge", "bathtub", [(-1, -0.5, 1, 0.5)]); add("verge", "wheelbarrow", [(-0.5, -0.5, 0.5, 0.5)])
    add("verge", "front_door", [(-0.7, -0.25, 0.7, 0.25)], 2.2); add("verge", "stopped_hand", [(-0.4, -0.4, 0.4, 0.4)], 1.7)
    add("verge", "garden_set"); add("verge", "satellite_dish", [(-0.5, -0.5, 0.5, 0.5)]); add("verge", "bird_bath", [(-0.25, -0.25, 0.25, 0.25)])
    for i in range(1, 5): add("verge", f"corn_dead_{i}", sway=0.45); add("verge", f"sunflower_dead_{i}", sway=0.4)
    for i in range(1, 3): add("verge", f"hedge_dead_{i}", along(1.5, i == 2), 1.3, sway=0.08)
    add("verge_traces", "chairs_waiting", [(-2.75, -1.5, -0.75, 2.25), (0.75, -1.5, 2.75, 2.25), (-1.25, -3.0, 1.25, -2.5)])
    line = (-3, -0.25, 3.25, 0.25); add("verge_traces", "water_queue_1", [line]); add("verge_traces", "water_queue_2", [(-0.25, -3, 0.25, 3.25)])
    add("verge_traces", "graves_1", [(-3, -1.25, 3.75, 1.25)]); add("verge_traces", "graves_2", [(-1, -1.25, 1, 1.25), (1, 0, 1.75, 0.75)])
    add("verge_traces", "eviction_1", [(-2, -1, 2.25, 1.25)], 0.9); add("verge_traces", "eviction_2", [(-1.75, -1.25, 2, 1.25)], 0.9)
    for i in range(1, 9): add("verge_traces", f"yard_sign_{i}", [(-0.5, -0.25, 0.5, 0.25)] if i < 5 else [(-0.25, -0.5, 0.25, 0.5)])
    for i in (1, 2): add("verge_traces", f"fence_papers_{i}", along(2, i == 2), 0)
    add("verge_traces", "bale_wrapped_1", [(-0.75, -0.75, 0.75, 0.75)], 1.2); add("verge_traces", "bale_wrapped_2", [(-0.75, -0.75, 0.75, 0.75)], 1.2); add("verge_traces", "hay_tarp", [(-1.75, -1, 1.75, 1)], 1.6); add("verge_traces", "reflector_posts")
    add("verge_traces", "terminus_sign", [(-0.5, -0.5, 0.5, 0.5)], 0.35, casts=[{"at": [-0.36, -0.1, 0.36, 0.1], "from": 0.35, "to": 2.05}, {"at": [-0.86, -0.12, 0.86, 0.12], "from": 2.05, "to": 4.55}, {"at": [-0.72, -0.14, 0.72, 0.14], "from": 4.6, "to": 6.0}],
        lamps=[lamp(0.1, 0.22, 2.0, "#dfe8f0", 6.0, 0.7, "failing")], sound="buzz")
    add("verge_traces", "garden_lamp_1", lamps=[lamp(0, 0.1, 0.42, "#bcd2ff", 2.4, 0.32)]); add("verge_traces", "garden_lamp_2", lamps=[lamp(0.14, 0.05, 0.14, "#bcd2ff", 1.8, 0.28, "failing")])
    add("verge_traces", "sprayer", [(-1.75, -1, 1.5, 1), (1.5, -0.25, 2.5, 0.25)], 1.6); add("verge_traces", "covered_1", [(-1.5, -1, 1.5, 1)]); add("verge_traces", "covered_2", [(-0.5, -1, 0.5, 1)])
    add("verge_moving", "sprinkler", sound="sprinkler"); add("verge_moving", "swing_set", [(-1.75, -0.25, -1.25, 0.25), (1.25, -0.25, 1.75, 0.25)])
    add("verge_moving", "windpump", [(-1, -1, 1, 1)])
    return out


def write_registry(path, props):
    rows = [json.dumps({k: v for k, v in p.items() if v not in ([], 0)}) for p in props]
    Path(path).write_text('{\n  "props": [\n    ' + ",\n    ".join(rows) + "\n  ]\n}\n"); print(path, len(rows))


if __name__ == "__main__" and "bpy" not in sys.modules: write_registry(ROOT / "content/props/verge.json", registry()); sys.exit()


import math, random, traceback
import bmesh, bpy
import numpy as np
import kit
import nature as nat
from mathutils import Matrix, Vector

rgb, cut, tame, blades, toned = kit.rgb, nat.cut, nat.tame, nat.blades, nat.toned


# ---------------------------------------------------------------- building kit

def grain(u, v, scale, seed=0, octaves=3):
    """Smooth noise around 0, about -1 to 1, for arrays."""
    out, k = 0.0, 1.0
    for o in range(octaves):
        r = np.random.default_rng(seed * 7 + o); g = r.uniform(-1, 1, (64, 64)); x, y = np.asarray(u) * scale + 11.3 + o * 5, np.asarray(v) * scale + 7.7 + o * 3; i, j = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - i, y - j; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        q = lambda a, b: g[b % 64, a % 64]; out = out + k * ((q(i, j) * (1 - fx) + q(i + 1, j) * fx) * (1 - fy) + (q(i, j + 1) * (1 - fx) + q(i + 1, j + 1) * fx) * fy); scale, k = scale * 2.1, k * 0.5
    return out


def sheet(field, w, h, step=0.04, mat=None, thick=0.0, put=lambda u, v: (u, 0 * u, v), name="sheet"):
    """The part of a w x h surface where field(u, v) > 0, with smooth torn edges. `put` maps it into space."""
    nu, nv = max(2, round(w / step)), max(2, round(h / step)); U, V = np.meshgrid(np.linspace(0, w, nu + 1), np.linspace(0, h, nv + 1)); f = np.broadcast_to(field(U, V), U.shape); on = f > 0; vid = np.full(U.shape, -1); pts, faces = [], []
    def corner(j, i):
        if vid[j, i] < 0: vid[j, i] = len(pts); pts.append((U[j, i], V[j, i]))
        return int(vid[j, i])
    count = on[:-1, :-1].astype(int) + on[1:, :-1] + on[:-1, 1:] + on[1:, 1:]; edges = {}
    for j, i in np.argwhere(count > 0):
        ring = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
        if count[j, i] == 4: faces.append([corner(*c) for c in ring]); continue
        poly = []
        for a, b in zip(ring, ring[1:] + ring[:1]):
            if on[a]: poly.append(corner(*a))
            if on[a] != on[b]:
                key = (min(a, b), max(a, b))
                if key not in edges: a2, b2 = key; t = f[a2] / (f[a2] - f[b2]); edges[key] = len(pts); pts.append((U[a2] + t * (U[b2] - U[a2]), V[a2] + t * (V[b2] - V[a2])))
                poly.append(edges[key])
        if len(poly) > 2: faces.append(poly)
    if not faces: return None
    P = np.array(pts); xyz = np.stack([np.broadcast_to(c, len(P)) for c in put(P[:, 0], P[:, 1])], -1); o = kit._mesh(name, xyz, faces, mat, 30)
    if thick: m = o.modifiers.new("t", "SOLIDIFY"); m.thickness = thick; m.offset = 0
    return o


def boxes(centers, sizes, colors, mat, turns=None, name="boxes"):
    """Many plain boxes in one mesh, each with its colour. `turns` are rotation matrices."""
    c, s, k = np.asarray(centers, "f"), np.asarray(sizes, "f"), np.asarray(colors, "f"); n = len(c)
    if not n: return None
    s = np.broadcast_to(s, (n, 3)); k = np.broadcast_to(k, (n, 3)); F = np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]); u = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]]) / 2
    V = u[None] * s[:, None]
    if turns is not None: V = np.einsum("nij,nkj->nki", np.asarray(turns, "f"), V)
    V = (V + c[:, None])[:, F.ravel()].reshape(-1, 3); return nat.mesh(name, V, np.arange(len(V)).reshape(-1, 4), np.repeat(k, 24, 0), mat)


def turn_m(rx, ry, rz):
    """Rotation matrices from arrays of radians."""
    rx, ry, rz = np.broadcast_arrays(*(np.atleast_1d(np.asarray(a, "f")) for a in (rx, ry, rz))); cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    return np.stack([np.stack([cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx], -1), np.stack([sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx], -1), np.stack([-sy, cy * sx, cy * cx], -1)], 1)


def shades(r, n, palette, wild=0.12): return nat.pick(r, palette, n) * r.uniform(1 - wild, 1 + wild, (n, 1))


CALM = {"rusty_metal_02": 0.5, "rusty_metal_04": 0.6, "corrugated_iron_02": 0.6, "blue_metal_plate": 0.5, "brown_mud_leaves_01": 0.5, "concrete_pavers_02": 0.5, "square_tiled_wall": 0.6, "plywood": 0.7}


def skin(id, tint=(1, 1, 1), scale=1.0, bump=1.0, tone=False, ao=1.0, sat=None, **dirt):
    """A Poly Haven surface with dirt; with `tone` it also takes the colour of each box."""
    m = kit.texture(id, scale=scale, tint=tint, bump=bump); sat = CALM.get(id) if sat is None else sat
    if sat is not None: p, t = kit.principled(m), kit.Tree(m); t.put(p.inputs["Base Color"], t.node("HueSaturation", Saturation=sat, Color=t.source(p.inputs["Base Color"])))
    if tone: m = toned(base=m, ao=ao)
    if dirt: kit.weather(m, **dirt)
    return m


def concrete(): return skin("concrete_layers_02", (0.98, 0.97, 0.94), 0.5, sat=0.7, grime=0.12, mud=0.08)


def iron(color, **dirt):
    m = kit.paint(f"iron{color}", rgb(color), metal=0.4); kit.weather(m, **{"rust": 0.5, "streaks": 0.35, "grime": 0.3, "wear": 0.2, **dirt}); return m


BRICKS = {"red": ["#835646", "#74493c", "#8d6350", "#694539", "#7d5243", "#9a7462", "#6f5a50"], "pale": ["#8f8272", "#827465", "#9c8f7e", "#776a5c", "#887a69", "#7d6a5a"], "dark": ["#6f463a", "#5f3d33", "#7c5042", "#583a32", "#82584a"]}
CHAR = ["#2e2a28", "#36312e", "#282523", "#3d3733"]
TIMBER = ["#7d6a52", "#6f5d48", "#8b775d", "#64543f"]


class Look:
    """The materials of one house."""
    def __init__(self, bricks="red", siding=("#8f9488", "#868b7f", "#9a9e92"), paper=(1.0, 0.97, 0.9), burnt=0.0, wood=TIMBER, floor=(0.8, 0.76, 0.7)):
        dirt = {"grime": 0.45, "dust": 0.2, "soot": burnt * 0.8}; self.bricks, self.siding, self.wood, self.burnt = BRICKS[bricks], siding, CHAR if burnt > 0.7 else wood, burnt
        self.brick = toned(base=kit.texture("grey_plaster_02", scale=3.0, tint=(1.7, 1.7, 1.7), bump=0.6), ao=0.9); kit.weather(self.brick, **dirt, moss=0.08)
        self.mortar = kit.paint("mortar", rgb("#6f675b")); kit.weather(self.mortar, **dirt)
        self.plaster = skin("white_plaster_rough_01", (0.72, 0.69, 0.62), 0.6, grime=0.4, mud=0.4, soot=burnt * 0.7, streaks=0.15); self.paper = skin("decrepit_wallpaper", paper, 0.55, grime=0.25, mud=0.35, soot=burnt * 0.6)
        self.stud = toned(base=kit.texture("rough_wood", scale=1.4, tint=(1.6, 1.6, 1.6)), ao=0.9); kit.weather(self.stud, grime=0.25, dust=0.04, soot=burnt * 0.5)
        self.deck = toned(base=kit.texture("rough_wood", scale=1.4, tint=(1.7, 1.7, 1.7)), ao=0.9); kit.weather(self.deck, grime=0.3, wear=0.2, soot=burnt * 0.5)
        self.board = toned(base=kit.texture("grey_plaster_02", scale=1.6, tint=(1.65, 1.65, 1.65), bump=0.5), ao=1.0); kit.weather(self.board, grime=0.32, mud=0.2, streaks=0.12, wear=0.25, soot=burnt * 0.7)
        self.dark = kit.paint("sheathing", rgb("#4d463d")); kit.weather(self.dark, grime=0.4); self.frame = kit.paint("sash", rgb("#7f796b")); kit.weather(self.frame, grime=0.5, wear=0.4, soot=burnt * 0.6)
        self.glass = kit.paint("shards", rgb("#7f8d8b"), alpha=0.35); self.slab = skin("damaged_concrete_floor", (0.72, 0.7, 0.67), 0.5, grime=0.4, dust=0.1, soot=burnt * 0.4); self.concrete = concrete()
        self.floors = {"boards": skin("old_wooden_floor_02", floor, 0.55, grime=0.4, dust=0.35, soot=burnt * 0.5), "lino": skin("old_linoleum_flooring_01", (0.55, 0.56, 0.54), 0.6, sat=0.38, grime=0.6, mud=0.45, soot=burnt * 0.4), "tiles": skin("worn_tile_floor", (0.85, 0.85, 0.82), 0.6, grime=0.35)}; self.rug = skin("dirty_carpet", (2.3, 1.35, 1.2), 0.8, grime=0.35)


SILL, HEAD, DOOR = 0.92, 2.08, 2.12


def wall(L, h0, h1, opens, look, style, inside, seed, gable=None, paper=True):
    """A ruined wall along +x from the origin, its seen side towards -y, 0.24 thick. Returns objects and how high it stands."""
    r = np.random.default_rng(seed); out = []; full = max(h0, h1)
    hole = {"win": (SILL, HEAD), "low": (0.45, HEAD), "high": (3.65, 4.8), "door": (-1, DOOR)}
    def top(u):
        t = np.clip(np.asarray(u, "f") / L, 0, 1); k = t * t * (3 - 2 * t); h = h0 + (h1 - h0) * k; rough = 0.10 + 0.55 * np.clip((full - h) / 1.6, 0, 1) if style != "frame" else 0.1; h = h + grain(u, 0 * t, 1.1, seed) * rough + grain(u, 0 * t + 5, 4.5, seed + 1, 2) * rough * 0.35
        if gable: at, rise, fall = gable; h = h + np.maximum(0, rise * (1 - np.abs(np.asarray(u) - at) / fall)) * np.clip((h - 1.6) / 0.8, 0, 1)
        return h
    def solid(u, v, grow=0.0):
        f = top(u) - v
        for kind, a, b in opens: lo, hi = hole[kind]; f = np.minimum(f, np.maximum(np.maximum(a - u, u - b), np.maximum(lo - v, v - hi)) + grow)
        return f
    H = float(top(np.linspace(0, L, 200)).max()) + 0.05
    if style == "brick":
        bw, bh = 0.225, 0.075; C, S, K = [], [], []
        for row in range(int(H / bh) + 1):
            for side, y in ((0, -0.06), (1, 0.06)):
                u = np.arange(-(row + side) % 2 * bw / 2, L + bw, bw); v = (row + 0.5) * bh; a, b = np.clip(u, 0, L), np.clip(u + bw - 0.011, 0, L); m = (a + b) / 2; keep = (b - a > 0.05) & (solid(m, np.full_like(m, v)) + r.uniform(-0.05, 0.05, len(m)) > 0)
                for kind, p, q in opens:
                    lo, hi = hole[kind]
                    if lo < v < hi: cutl, cutr = (a < p) & (b > p) & (m < p), (a < q) & (b > q) & (m > q); b = np.where(cutl, p, b); a = np.where(cutr, q, a)
                n = keep.sum(); C.append(np.c_[(a + b)[keep] / 2, y + r.normal(0, 0.003, n), np.full(n, v)]); S.append(np.c_[(b - a)[keep], np.full(n, 0.112), np.full(n, bh - 0.011)]); K.append(shades(r, n, look.bricks))
        n = sum(len(c) for c in C); out.append(boxes(np.concatenate(C), np.concatenate(S), np.concatenate(K), look.brick, turn_m(r.normal(0, 0.012, n), r.normal(0, 0.006, n), r.normal(0, 0.012, n))))
        out.append(sheet(lambda u, v: solid(u, v) - 0.05, L, H, 0.05, look.mortar, 0.0, lambda u, v: (u, 0 * u - 0.108, v)))
        for kind, a, b in opens:
            lo, hi = hole[kind]
            if top((a + b) / 2) > hi + 0.12: n = int((b - a + 0.3) / 0.077); x = np.linspace(a - 0.12, b + 0.12, n); out.append(boxes(np.c_[x, np.full(n, -0.012), np.full(n, hi + 0.10)], (0.066, 0.225, 0.215), shades(r, n, look.bricks), look.brick))
        face = -0.128
    else:
        xs = np.arange(0.04, L, 0.4); xs = np.append(xs, L - 0.04); C, S = [], []
        for x in xs:
            z0, z1 = 0.09, float(top(x)) + (r.uniform(-0.3, 0.5) if style == "frame" else 0.0)
            for kind, a, b in opens:
                lo, hi = hole[kind]
                if a < x < b: C += [(x, 0, (0.09 + max(lo, 0.09)) / 2)] if lo > 0.2 else []; S += [(0.045, 0.1, lo - 0.09)] if lo > 0.2 else []; z0 = hi + 0.1
            if z1 - z0 > 0.1: C.append((x, 0, (z0 + z1) / 2)); S.append((0.045, 0.1, z1 - z0))
        runs, a0 = [], 0.0
        for kind, a, b in sorted((o for o in opens if o[0] == "door"), key=lambda o: o[1]): runs.append((a0, a)); a0 = b
        for a, b in runs + [(a0, L)]:
            if b - a > 0.1: C.append(((a + b) / 2, 0, 0.045)); S.append((b - a, 0.11, 0.09))
        for kind, a, b in opens:
            lo, hi = hole[kind]
            if min(top(a), top(b)) > hi: C.append(((a + b) / 2, 0, hi + 0.06)); S.append((b - a + 0.12, 0.1, 0.12))
            for x in (a, b):
                if top(x) > 0.5: z = min(hi, float(top(x))); C.append((x, 0, z / 2)); S.append((0.06, 0.1, z))
        step = 0.3; high = np.array([0.0 if any(k == "door" and p - 0.1 < x < e + 0.1 and top((p + e) / 2) < DOOR + 0.1 for k, p, e in opens) else float(top(x)) for x in np.arange(0, L + step, step)]); run = None
        for q, ok in enumerate(np.append(high > min(h0, h1) * 0.92, False)):
            if ok and run is None: run = q
            if not ok and run is not None:
                if q - run > 2 and not gable: a, b = run * step, min((q - 1) * step, L); C.append(((a + b) / 2, 0, high[run:q].min() + 0.0)); S.append((b - a, 0.11, 0.09))
                run = None
        n = len(C); out.append(boxes(C, S, shades(r, n, look.wood), look.stud, turn_m(r.normal(0, 0.008, n), r.normal(0, 0.012, n), 0 * r.random(n))))
        C, S, K, T = [], [], [], []; bh = 0.125; keepall = 0.94 if style == "siding" else 0.16
        for side, y in ((-1, -0.066), (1, 0.066)):
            if side < 0 and inside: continue
            for row in range(int(H / bh) + 1):
                v = (row + 0.5) * bh; u = -r.uniform(0, 1.5)
                while u < L:
                    ln = r.uniform(1.3, 3.0); a, b = max(u, 0), min(u + ln - 0.006, L); u += ln
                    spans = [(a, b)]
                    for kind, p, q in opens:
                        lo, hi = hole[kind]
                        if lo < v < hi: spans = [z for a1, b1 in spans for z in ((a1, min(b1, p)), (max(a1, q), b1))]
                    for a1, b1 in spans:
                        if b1 - a1 < 0.06 or r.random() > keepall: continue
                        x = np.linspace(a1, b1, max(2, int((b1 - a1) / 0.1))); good = top(x) > v + 0.02 + r.uniform(-0.05, 0.1)
                        if not good.any(): continue
                        x = x[good]; a2, b2 = x[0], x[-1]
                        if b2 - a2 < 0.08: continue
                        C.append(((a2 + b2) / 2, y + side * 0.012, v)); S.append((b2 - a2, 0.018, bh + 0.02)); K.append(nat.pick(r, look.siding if r.random() > 0.13 else ["#756853", "#665a48"], 1)[0] * r.uniform(0.85, 1.1)); hang = r.normal(0, 0.006) if r.random() > 0.05 else r.normal(0, 0.09); T.append((side * 0.13, hang, 0))
        if C: T = np.array(T); out.append(boxes(C, S, K, look.board, turn_m(T[:, 0], T[:, 1], T[:, 2])))
        if style == "siding": out.append(sheet(lambda u, v: solid(u, v, -0.02) - 0.12 + grain(u, v, 2.0, seed + 4) * 0.1, L, H, 0.06, look.dark, 0.0, lambda u, v: (u, 0 * u + (0.055 if inside else -0.055), v)))
        face = -0.062
    if inside and style != "frame":
        bare = lambda u, v: 0.42 + grain(u, v, 0.8, seed + 7, 4) * 0.7 - 0.5 * np.clip(1 - (top(u) - v) / 0.7, 0, 1) - look.burnt * 0.15
        out.append(sheet(lambda u, v: np.minimum(solid(u, v, -0.015) - 0.05 + grain(u, v, 5, seed + 5) * 0.03, bare(u, v) * 0.35), L, H, 0.035, look.plaster, 0.014, lambda u, v: (u, 0 * u + face - 0.006, v)))
        if paper:
            curl = lambda u, v: np.clip(0.12 - (0.22 + grain(u, v, 1.3, seed + 8, 4) * 0.8), 0, 1)
            out.append(sheet(lambda u, v: np.minimum(solid(u, v, -0.04) - 0.09, np.minimum(bare(u, v) * 0.35 - 0.04, 0.26 + grain(u, v, 1.3, seed + 8, 4) * 0.62 - look.burnt * 0.12)), L, H, 0.035, look.paper, 0.0, lambda u, v: (u, 0 * u + face - 0.0165 - 0.02 * curl(u, v), v)))
        C = []; start = 0.0
        for kind, a, b in sorted((o for o in opens if o[0] == "door"), key=lambda o: o[1]) + [("", L, L)]:
            if a - start > 0.3: C.append(((start + a) / 2, a - start))
            start = b
        out.append(boxes([(c, face - 0.018, 0.06) for c, _ in C], [(w - 0.02, 0.018, 0.12) for _, w in C], shades(r, len(C), ["#8f8774", "#7f7663"]), look.board))
    if inside and style != "frame":
        for _ in range(int(L / 2)):
            u, v, w, h = r.uniform(0.4, L - 0.4), r.uniform(1.4, 1.75), r.uniform(0.22, 0.4), r.uniform(0.25, 0.42); t = r.normal(0, 0.09) if r.random() > 0.3 else r.normal(0, 0.5)
            if min(float(solid(np.array(u + k * w), np.array(v + q * h))) for k in (-0.7, 0.7) for q in (-0.7, 0.7)) > 0.1: out.append(boxes([(u, face - 0.026, v), (u, face - 0.036, v)], [(w, 0.018, h), (w - 0.05, 0.008, h - 0.05)], [rgb("#4d4030"), nat.pick(r, ["#b0a68a", "#8d9a98", "#b09c84", "#9d9b8c"], 1)[0]], look.board, turn_m(0, [t, t], 0)))
    for kind, a, b in opens:
        lo, hi = hole[kind]
        if kind == "door" or top((a + b) / 2) < lo + 0.05: continue
        out.append(kit.box((b - a + 0.14, 0.3, 0.05), ((a + b) / 2, 0, lo - 0.05), mat=look.frame))
        if min(top(a), top(b)) < hi: continue
        w = b - a; bars = [((a + 0.03, 0, (lo + hi) / 2), (0.05, 0.08, hi - lo)), ((b - 0.03, 0, (lo + hi) / 2), (0.05, 0.08, hi - lo)), (((a + b) / 2, 0, hi - 0.03), (w, 0.08, 0.05)), (((a + b) / 2, 0, (lo + hi) / 2), (w, 0.045, 0.04))]
        if r.random() < 0.8: bars.append((((a + b) / 2, 0, (lo + hi) / 2), (0.035, 0.045, hi - lo)))
        out.append(boxes([q[0] for q in bars], [q[1] for q in bars], [rgb("#8d8778")] * len(bars), look.board)); g = sheet(lambda u, v: grain(u, v, 2.2, seed + int(a * 10) + 31, 3) * 0.5 + np.maximum(np.abs(u / w - 0.5), np.abs(v / (hi - lo) - 0.5)) * 1.5 - 0.62, w, hi - lo, 0.03, look.glass, 0.0, lambda u, v: (u + a, 0 * u, v + lo))
        if g: out.append(g)
        if inside and r.random() < 0.55 and style != "frame":
            cl = CLOTH(r); rag = lambda u, v: 0.5 + grain(u, v, 2.4, seed + 40, 3) * 0.6 - (1 - v / 1.3) * 0.9; s0 = a - 0.1 if r.random() < 0.5 else b - 0.42
            q = sheet(rag, 0.52, 1.3, 0.03, cl, 0.0, lambda u, v: (u * 0.9 + s0, -0.19 + 0.03 * np.sin(u * 42 + v * 2), v + hi - 1.22)); out += [q] if q else []; out.append(kit.pipe([(a - 0.15, -0.19, hi + 0.08), (b + 0.15, -0.19, hi + 0.05)], 0.012, look.frame))
    return [o for o in out if o], top, H


def CLOTH(r): m = kit.paint("curtain", rgb(["#7d6f5d", "#6b7468", "#7a5b4e", "#6d6a78"][r.integers(0, 4)])); kit.weather(m, grime=0.45, dust=0.2); return m


# ---------------------------------------------------------------- sources, things in rooms

def owned(id, height=None, turn=0, scale=1.0, sat=0.7, val=1.0, tint=(1, 1, 1), faces=None, **dirt):
    """A model of .build/sources/verge, standing at the origin."""
    o = kit.load(kit.objaverse(f"{FOLDER[id]}/{id}", kit.SOURCES / "verge" / f"{id}.glb"))
    if faces and len(o.data.polygons) > faces:
        m = o.modifiers.new("less", "DECIMATE"); m.ratio = faces / len(o.data.polygons); o = kit.join([o])
    for m in {k.material for k in o.material_slots if k.material and not kit.principled(k.material)}:
        t = m.node_tree; image = next(n for n in t.nodes if n.type == "TEX_IMAGE"); out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); p = t.nodes.new("ShaderNodeBsdfPrincipled"); p.inputs["Roughness"].default_value = 0.9; t.links.new(image.outputs["Color"], p.inputs["Base Color"]); t.links.new(p.outputs[0], out.inputs["Surface"])
    kit.place(o, rot=(0, 0, -turn), scale=scale, height=height); tame(o, sat, val, tint)
    if dirt: kit.weather(o, **dirt)
    return o


TRACTOR, FRIDGE, BATH, BARROW, DISH, PUMP, KENNEL = "5373c11399564735bf7c9f6cef168684", "9664f9f194ae4256a64ab168f74f8b9b", "2f1706233a3248cf9a74586fc2e7120c", "2be2971dbfa742c292bfff11451d5bb8", "929f056abe02416da19d7b1aa805d235", "4354327e7c52491f9dda58bb2fc0b375", "fc9e3897b3564f36be62748aaf46adb5"
FOLDER = {TRACTOR: "000-096", FRIDGE: "000-019", BATH: "000-052", BARROW: "000-058", DISH: "000-122", PUMP: "000-111", KENNEL: "000-053"}


def ph(id, height=None, turn=0, scale=1.0, sat=0.6, val=0.9, tint=(1, 0.97, 0.92), **dirt):
    o = kit.ph_model(id); kit.place(o, rot=(0, 0, -turn), scale=scale, height=height); tame(o, sat, val, tint); kit.weather(o, **{"grime": 0.45, "dust": 0.4, "mud": 0.2, **dirt}); return o


def scatter(r, at, spread, n, sizes, palette, mat, flat=0.5, pile=0.0):
    """Loose blocks lying about, heaped by `pile` metres in the middle."""
    a, d = r.uniform(0, 6.28, n), np.sqrt(r.random(n)); x, y = at[0] + np.cos(a) * d * spread[0], at[1] + np.sin(a) * d * spread[1]; s = np.array(sizes)[r.integers(0, len(sizes), n)] * r.uniform(0.55, 1.05, (n, 1)); lay = r.random(n) * np.maximum(0, pile * (1 - d ** 1.4)); tilt = flat * np.where(lay > 0.05, 1.0, 0.25)
    return boxes(np.c_[x, y, lay + s[:, 2] / 2 + 0.01], s, shades(r, n, palette, 0.2), mat, turn_m(r.normal(0, tilt, n), r.normal(0, tilt, n), r.uniform(0, 6.28, n)))


BRICK, CHUNK, PLANK = [(0.215, 0.105, 0.065)], [(0.10, 0.09, 0.06), (0.07, 0.06, 0.05), (0.215, 0.105, 0.065), (0.13, 0.1, 0.065)], [(1.6, 0.13, 0.02), (1.1, 0.12, 0.02), (0.7, 0.13, 0.02), (0.4, 0.1, 0.02)]


def heap(r, look, w=0.95, d=0.7, h=0.55, n=420):
    """Fallen masonry, or fallen boards."""
    core = kit.ball(1, mat=look.dirt); core.data.transform(Matrix.Diagonal((w * 0.8, d * 0.8, h * 0.72, 1))); kit.dent(core, 0.12, 3.5, int(r.integers(0, 99))); cut(core)
    lumps = [scatter(r, (0, 0), (w * 1.05, d * 1.05), n // 3, [(0.215, 0.24, 0.15), (0.3, 0.24, 0.225), (0.24, 0.11, 0.15)], look.bricks, look.brick, 0.6, h * 0.95)] if look.masonry else []
    return [core, *lumps, scatter(r, (0, 0), (w * 1.25, d * 1.25), n, CHUNK, look.bricks if look.masonry else look.wood, look.brick if look.masonry else look.stud, 0.7, h), scatter(r, (0, 0), (w * 1.1, d * 1.1), n // 5, [(0.3, 0.2, 0.02), (0.2, 0.15, 0.02), (0.12, 0.1, 0.02)], ["#9b9384", "#8c8474", "#a69e8d"], look.board, 0.6, h * 1.05),
            scatter(r, (0, 0), (w, d), 9, [(1.5, 0.09, 0.05), (1.0, 0.1, 0.045)], look.wood, look.stud, 0.28, h * 1.1)]


def beam(r, a, b, mat, size=(0.09, 0.17), color="#5d4f3f", ragged=True):
    """A timber from a to b with a broken end."""
    a, b = Vector(a), Vector(b); L = (b - a).length; o = kit.box((size[0], size[1], L), bevel=0.008, mat=mat); kit.dent(o, 0.012, 3, float(r.uniform(0, 50)), 3)
    if ragged:
        for v in o.data.vertices:
            if v.co.z > L * 0.93: v.co.z -= abs(kit.noise3(v.co.x * 40, v.co.y * 40, a.x)) * 0.35; v.co.x *= 0.75; v.co.y *= 0.7
    n = len(o.data.vertices); c = np.array(rgb(color)) * r.uniform(0.85, 1.15); o.data.attributes.new("tone", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.tile([*c, 1.0], n).astype("f"))
    o.data.transform(Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()); return o


def thing(kind, r, look):
    """Furniture around the origin, its front towards -y."""
    sooty = {"soot": look.burnt * 0.9}
    if kind == "bed":
        m = kit.paint("mattress", rgb("#8d8371")); kit.weather(m, grime=0.6, mud=0.3, blood=0.0, **sooty); q = kit.box((1.35, 1.9, 0.2), (0, 0, 0.32), bevel=0.05, mat=m); kit.dent(q, 0.05, 2.4, 4, 3); cloth = kit.paint("blanket", rgb("#5f6459")); kit.weather(cloth, grime=0.4, dust=0.3)
        b = kit.grid(lambda u, v: (-0.78 + 1.5 * u, -0.98 + 1.2 * v, 0.56 - 0.46 * max(0, (abs(u - 0.5) - 0.42) * 12) ** 1.0 * min(1, 0.6 + 0.4 * math.sin(v * 9)) + 0.035 * kit.noise3(u * 6, v * 6, 2)), 40, 34, 0.012, cloth)
        wood = [((0, 0.98, 0.5), (1.45, 0.05, 1.0)), ((0, -0.98, 0.3), (1.45, 0.05, 0.6)), ((-0.7, 0, 0.25), (0.04, 1.95, 0.16)), ((0.7, 0, 0.25), (0.04, 1.95, 0.16))]; pillow = kit.ball(0.27, (0.1, 0.68, 0.56), (1.2, 0.75, 0.3), kit.paint("pillow", rgb("#a39a86"))); kit.dent(pillow, 0.04, 5, 2); return [q, b, pillow, boxes([w[0] for w in wood], [w[1] for w in wood], [rgb("#6d5642")] * 4, look.stud)]
    if kind == "sofa": k = int(r.integers(0, 3)); return [ph(["sofa_02", "sofa_03", "Sofa_01"][k], 0.84, 0, sat=0.5, val=(4.0, 0.8, 0.8)[k], tint=[(1.0, 0.8, 0.64), (0.62, 0.72, 0.62), (0.85, 0.68, 0.56)][k], grime=0.45, mud=0.35, **sooty)]
    if kind == "stove": return [ph("electric_stove", 0.92, 0, sat=0.5, rust=0.5, streaks=0.3, **sooty)]
    if kind == "fridge": return [owned(FRIDGE, 1.72, 180, sat=0.7, grime=0.4, mud=0.2, **sooty)]
    if kind == "bath": return [owned(BATH, 0.62, 90, sat=0.6, grime=0.4, mud=0.3, rust=0.15, **sooty)]
    if kind == "tv":
        wood = skin("plywood", (0.5, 0.42, 0.34), 0.8, sat=0.6, grime=0.45, wear=0.3); s = kit.box((0.86, 0.44, 0.4), mat=wood); legs = [kit.box((0.05, 0.05, 0.16), (x, y, 0), mat=wood) for x in (-0.36, 0.36) for y in (-0.16, 0.16)]; s.location.z = 0.12; body = kit.box((0.7, 0.36, 0.5), (0, 0.03, 0.53), bevel=0.02, mat=wood); back = kit.box((0.4, 0.2, 0.34), (0, 0.28, 0.6), mat=look.dark); bezel = kit.box((0.64, 0.03, 0.44), (0, -0.155, 0.56), bevel=0.012, mat=kit.paint("bezel", rgb("#57544c")))
        tube = kit.ball(0.5, (-0.075, -0.15, 0.78), (0.43, 0.12, 0.35), kit.paint("tube", rgb("#8fb4c8"), glow=0.45)); knobs = [kit.cyl(0.024, 0.03, (0.245, -0.17, z), (90, 0, 0), mat=look.dark) for z in (0.9, 0.82)]; grid = [kit.box((0.09, 0.008, 0.008), (0.245, -0.173, 0.61 + q * 0.022), bevel=0, mat=look.dark) for q in range(6)]; ears = [kit.pipe([(0.05, 0.05, 1.03), (0.05 + x, 0.05 + y, 1.03 + z)], 0.004, kit.paint("ear", rgb("#8d8b84"), metal=1)) for x, y, z in ((-0.22, 0.03, 0.42), (0.34, 0.06, 0.2))]
        return [s, *legs, body, back, bezel, tube, *knobs, *grid, *ears]
    if kind == "springs": return [ph("old_bed_frame", 0.95, 0, sat=0.5, rust=0.5, **sooty)]
    if kind == "boiler":
        m = kit.paint("boiler", rgb("#8b8a80")); kit.weather(m, rust=0.55, streaks=0.6, grime=0.4, **sooty); c = kit.cyl(0.27, 1.45, (0, 0, 0.12), bevel=0.05, mat=m); return [c, kit.cyl(0.2, 0.12, mat=look.dark), kit.pipe([(0.1, 0, 1.55), (0.1, 0, 1.9), (0.1, 0.25, 2.05)], 0.022, m), kit.pipe([(-0.1, 0, 1.55), (-0.1, 0, 1.8), (-0.1, 0.25, 1.85)], 0.018, m), kit.box((0.16, 0.06, 0.22), (0, -0.27, 0.35), mat=look.frame)]
    if kind == "counter":
        front = [((x, -0.29, 0.45), (0.46, 0.022, 0.66)) for x in (-0.52, 0.0, 0.52)]; top = kit.box((1.62, 0.64, 0.045), (0, 0, 0.84), mat=look.frame); kit.dent(top, 0.01, 3, 3, 2); c = boxes([(0, 0.02, 0.45), *[f[0] for f in front[:2]], (0.62, -0.42, 0.33), (0, -0.2, 0.05)], [(1.58, 0.56, 0.78), *[f[1] for f in front[:2]], (0.46, 0.022, 0.62), (1.58, 0.4, 0.1)], [rgb(k) for k in ("#5f5546", "#8b8570", "#8f8974", "#867f6c", "#3f3a33")], look.board, turn_m([0, 0, 0, 0.25, 0], [0, 0.03, 0, 0.1, 0], [0, 0, 0, 0.7, 0]))
        sink = kit.box((0.5, 0.36, 0.02), (-0.3, -0.02, 0.88), mat=kit.paint("sink", rgb("#6d6f6d"), metal=1)); tap = kit.pipe([(-0.3, 0.2, 0.88), (-0.3, 0.2, 1.1), (-0.3, 0.08, 1.12), (-0.3, 0.05, 1.05)], 0.012, look.frame); return [top, c, sink, tap]
    if kind == "table":
        t = ph("WoodenTable_02", 0.76, 0, **sooty); a = ph("painted_wooden_chair_01", 0.95, 160, val=0.62, **sooty); b = kit.copy(a); b.data.transform(Matrix.Rotation(math.radians(84), 4, "X")); kit.place(b, rot=(0, 0, 55)); return [t, *nat.shift([a], 0.35, 0.75, 0), *nat.shift([b], -1.0, 0.35, 0)]
    if kind == "floorlamp":
        m = kit.paint("brass", rgb("#5d5138"), metal=1); s = kit.paint("shade", rgb("#e8b878"), glow=0.75); return [kit.cyl(0.15, 0.03, mat=m), kit.cyl(0.012, 1.45, mat=m), kit.lathe([(0.13, 1.68), (0.2, 1.42)], mat=s, seg=24), kit.ball(0.05, (0, 0, 1.5), mat=kit.paint("bulb", rgb("#ffe0b0"), glow=1))]
    if kind == "chimney":
        out = []; n = 78; C, S, K = [], [], []
        for row in range(n):
            z = (row + 0.5) * 0.075; w = 0.95 if row < 22 else 0.62; f = row % 2
            for q in np.arange(-w / 2, w / 2 - 0.05, 0.225):
                for p in ((q + 0.112, -w / 2 + 0.05, 0), (q + 0.112, w / 2 - 0.05, 0), (-w / 2 + 0.05, q + 0.112, 1), (w / 2 - 0.05, q + 0.112, 1)):
                    if row > n - 8 and r.random() < (row - n + 8) * 0.13: continue
                    if row < 12 and p[1] < -0.3 and abs(p[0]) < 0.3 and p[2] == 0: continue
                    x, y = (p[0] + f * 0.05, p[1]) if not p[2] else (p[0], p[1] + f * 0.05); C.append((x, y, z)); S.append((0.214, 0.1, 0.064) if not p[2] else (0.1, 0.214, 0.064)); K.append(1)
        T = turn_m(r.normal(0, 0.015, len(C)), 0 * r.random(len(C)), r.normal(0, 0.015, len(C))); out.append(boxes(C, S, shades(r, len(C), look.bricks), look.brick, T)); out.append(kit.box((0.87, 0.87, 1.6), mat=look.mortar)); out.append(kit.box((0.54, 0.54, n * 0.075 - 0.75), mat=look.mortar)); out.append(kit.box((0.56, 0.02, 0.9), (0, -0.44, 0), mat=kit.paint("hearth", rgb("#231f1c"), vary=0))); out.append(kit.box((1.15, 0.24, 0.07), (0, -0.5, 1.02), mat=look.frame)); return out
    if kind == "stair":
        at = lambda q: (1.0 - q * 0.245, 0.2 * (q + 1)); n = 10; steps = [((at(q)[0], 0, at(q)[1]), (0.28, 0.96, 0.036)) for q in range(n) if q not in (4, 7)]; rise = [((at(q)[0] + 0.125, 0, at(q)[1] - 0.1), (0.02, 0.9, 0.18)) for q in range(n) if q not in (2, 4, 7)]; side = [beam(r, (1.2, y, -0.1), (-1.32, y, 1.93), look.stud, (0.045, 0.22), "#6b5843") for y in (-0.45, 0.45)]; posts = [((at(q)[0], -0.44, at(q)[1] + 0.4), (0.034, 0.034, 0.78)) for q in (0, 1, 3, 5, 6)]; rail = beam(r, (1.1, -0.44, 1.02), (-0.35, -0.44, 2.2), look.stud, (0.05, 0.06), "#5d4a37")
        return [cut(side[0]), cut(side[1]), rail] + [boxes([k[0] for k in steps + rise + posts], [k[1] for k in steps + rise + posts], [*shades(r, len(steps), ["#86725a", "#7a654c", "#917d64"]), *shades(r, len(rise), ["#9a9382", "#8b8474"]), *shades(r, len(posts), ["#918a79"])], look.stud, turn_m(r.normal(0, 0.02, len(steps + rise + posts)), r.normal(0, 0.015, len(steps + rise + posts)), 0))]
    if kind == "char":
        out = [beam(r, (*(np.array([math.cos(a), math.sin(a)]) * 1.0), 0.06), (*(np.array([math.cos(a + 2.7), math.sin(a + 2.7)]) * r.uniform(0.5, 1.0)), r.uniform(0.3, 0.75)), look.stud, (0.09, 0.16), CHAR[int(r.integers(0, 4))]) for a in r.uniform(0, 6.28, 9)]; hot = kit.paint("ember", rgb("#ff6a1e"), glow=1)
        return out + [scatter(r, (0, 0), (0.85, 0.85), 260, CHUNK, CHAR + ["#4a4541", "#5a544e"], look.stud, 0.7, 0.3), kit.debris(46, 0.5, [hot], (0.012, 0.035), seed=3, at=(0, 0, 0.17)), kit.debris(26, 0.3, [hot], (0.012, 0.03), seed=4, at=(0.1, -0.1, 0.24))]
    return heap(r, look)


# ---------------------------------------------------------------- houses

LOOKS = {"house_ruin_1": dict(bricks="red", paper=(0.95, 0.98, 0.86), burnt=0.45), "house_ruin_2": dict(siding=("#a3aca4", "#97a198", "#afb6ad", "#a6aea6"), paper=(1.05, 0.93, 0.78), bricks="pale"),
         "house_ruin_3": dict(bricks="pale", paper=(0.85, 0.95, 1.0)), "house_ruin_4": dict(bricks="red", burnt=0.95, siding=("#4b443d", "#3b3632", "#57504a")), "house_ruin_5": dict(bricks="dark", paper=(1.05, 0.9, 0.85), burnt=0.15),
         "house_ruin_6": dict(siding=("#b3ab96", "#a69e89", "#bdb6a2", "#9b9480"), paper=(0.9, 1.0, 0.88), bricks="pale")}
GABLE = {"house_ruin_1": 1.9, "house_ruin_3": 2.0, "house_ruin_4": 1.6, "house_ruin_6": 1.6, "house_ruin_2": 1.7}
ROOMS = {"house_ruin_1": [(-5, -4, 0.5, 1, "boards"), (0.5, -4, 5, 4, "lino"), (-5, 1, 0.5, 4, "boards")], "house_ruin_2": [(-4.5, -4, 1, 4, "boards"), (1, -4, 4.5, 4, "tiles")], "house_ruin_3": [(-6, -4.5, 2, 0.5, "boards"), (-6, 0.5, 0, 4.5, "tiles"), (0, 0.5, 6, 4.5, "lino")],
         "house_ruin_4": [(-4.5, -3.5, 4.5, 3.5, "boards")], "house_ruin_5": [(-4.5, -4.5, 0, 0, "boards"), (0, -4.5, 4.5, 4.5, "lino"), (-4.5, 0, 0, 4.5, "boards")], "house_ruin_6": [(-4, -3.5, 0.5, 0, "tiles"), (0.5, -3.5, 4, 3.5, "boards"), (-4, 0, 0.5, 3.5, "lino")]}


def roof(id, plan, look, r):
    """What is left overhead: a ridge from the gable, rafters whole near it and broken away from it."""
    w, d = plan["size"]; h = plan["walls"][0][4]; rise = GABLE.get(id); out = []
    if not rise: return out
    cover = {"house_ruin_6": 4.2, "house_ruin_2": 2.6, "house_ruin_3": 1.8, "house_ruin_1": 1.4, "house_ruin_4": 5.5}[id]; col = look.wood; ridge = min(w * 0.8, cover + r.uniform(0.6, 1.4)); z = h + rise; x0 = -w / 2
    out.append(beam(r, (x0 - 0.2, 0, z - 0.05), (x0 + ridge, 0, z - 0.12 - 0.03 * ridge), look.stud, (0.07, 0.2), col[0])); a = np.array([d / 2 + 0.4, h - 0.12]); b = np.array([0.0, z])
    for q, x in enumerate(np.arange(x0 + 0.1, plan["walls"][0][3], 0.6)):
        u = x - x0; f = 1.0 if u < cover else r.uniform(0.0, 0.62) * max(0.0, 1 - (u - cover) / 5.5)
        if f > 0.12: e = a + (b - a) * f; out.append(beam(r, (x, a[0], a[1]), (x + r.normal(0, 0.02), e[0], e[1] - (0.0 if f == 1 else r.uniform(0, 0.12))), look.stud, (0.05, 0.14), col[q % len(col)], f < 1))
        if u < cover * 0.6 and r.random() < 0.75: f = r.uniform(0.22, 0.5); e = np.array([-d / 2 * f, z - rise * f]); out.append(beam(r, (x, 0, z), (x, e[0], e[1]), look.stud, (0.05, 0.14), col[q % len(col)]))
        elif u > cover and r.random() < 0.3: out.append(beam(r, (x, d / 2 - 0.1, min(h, 2.4)), (x + r.uniform(-0.8, 0.8), d / 2 - r.uniform(1.8, 3.2), 0.08), look.stud, (0.05, 0.14), col[q % len(col)]))
    if id != "house_ruin_4":
        s = np.linalg.norm(b - a); L = cover + 0.4; seed = int(r.integers(0, 900)); hole = lambda u, v: np.minimum((L - 0.35 - u) * 0.8, (s * 0.9 - v)) - 0.12 + grain(u, v, 0.9, seed, 4) * 0.42 - 0.25 * np.clip(v / s, 0, 1)
        put = lambda lift: lambda u, v: (x0 - 0.25 + u, (a[0] + (b[0] - a[0]) * v / s), a[1] + (b[1] - a[1]) * v / s + 0.09 + lift); under = sheet(hole, L, s, 0.05, look.dark, 0.0, put(0.0)); out += [under] if under else []
        C, S, T, K = [], [], [], []; tilt = math.atan2(b[1] - a[1], a[0] - b[0])
        for row in range(int(s / 0.16)):
            v = (row + 0.5) * 0.16
            for u in np.arange(-(row % 2) * 0.15, L, 0.3):
                if float(hole(np.array(u + 0.15), np.array(v))) + r.uniform(-0.03, 0.05) > 0.03 and r.random() > 0.05: C.append((x0 - 0.25 + u + 0.15, a[0] + (b[0] - a[0]) * v / s, a[1] + (b[1] - a[1]) * v / s + 0.115)); S.append((0.292, 0.215, 0.012)); T.append((-tilt + 0.05 + r.normal(0, 0.02), r.normal(0, 0.01), r.normal(0, 0.02)))
        if C: T = np.array(T); out.append(boxes(C, S, shades(r, len(C), look.tiles, 0.18), look.board, turn_m(T[:, 0], T[:, 1], T[:, 2])))
    return out


def house(id):
    plan = HOUSES[id]; w, d = plan["size"]; seed = int(id[-1]) * 100; r = np.random.default_rng(seed); look = Look(**LOOKS[id]); out = []
    look.masonry = plan["style"] == "brick"; look.dirt = skin("brown_mud_02", (0.95, 0.93, 0.9), 0.8, sat=0.45, grime=0.25, soot=0.6 * max(0, look.burnt - 0.4)); kept = (lambda x, y: np.maximum(1.75 - x, y - 0.75)) if id == "house_ruin_3" else (lambda x, y: 9 + 0 * x); look.tiles = {"house_ruin_6": ["#5f5a55", "#6d6660", "#544f4b"], "house_ruin_2": ["#5b5f62", "#4f5356", "#686b6c"], "house_ruin_3": ["#7a5546", "#6b4a3d", "#865f4e"], "house_ruin_1": ["#6f4e42", "#5f443a", "#7b594b"]}.get(id, ["#5f5a55"])
    tops = []
    for q, (axis, at, a, b, h0, h1, opens) in enumerate(plan["walls"]):
        inside = at < (d if axis == "x" else w) / 2 - 0.1; main = q < 2; gable = (b, GABLE[id], d / 2 * 1.02) if q == 1 and id in GABLE else None
        if axis == "x": objs, top, H = wall(b - a, h0, h1, [(k, p - a, e - a) for k, p, e in opens], look, plan["style"], inside, seed + q, gable); m = Matrix.Translation((a, -at, 0))
        else: objs, top, H = wall(b - a, h1, h0, [(k, b - e, b - p) for k, p, e in opens], look, plan["style"], inside, seed + q, gable); m = Matrix.Translation((at, -b, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
        for o in objs: o.matrix_world = m @ o.matrix_world
        out += objs; tops.append((axis, at, a, b, top, inside))
    pad = 0.22; out.append(sheet(lambda u, v: np.minimum(np.minimum(np.minimum(u, w + 2 * pad - u), np.minimum(v, d + 2 * pad - v)) - 0.05 + grain(u, v, 1.6, seed) * 0.07, kept(u - w / 2 - pad, v - d / 2 - pad) + 0.6), w + 2 * pad, d + 2 * pad, 0.08, look.slab, 0.0, lambda u, v: (u - w / 2 - pad, d / 2 + pad - v, 0 * u + 0.006)))
    for q, (x0, y0, x1, y1, kind) in enumerate(ROOMS[id]):
        gone = 0.45 if q else 0.7; field = lambda u, v: np.minimum(np.minimum(np.minimum(u, x1 - x0 - u), np.minimum(v, y1 - y0 - v)) - 0.06, gone + grain(u, v, 0.55, seed + 20 + q, 4) * 0.62)
        if kind != "boards": o = sheet(field, x1 - x0, y1 - y0, 0.05, look.floors[kind], 0.0, lambda u, v: (x0 + u, -(y0 + v), 0 * u + 0.014)); out += [o] if o else []; continue
        C, S, K = [], [], []
        for v in np.arange(0.11, y1 - y0 - 0.1, 0.115):
            u = -r.uniform(0, 2.0)
            while u < x1 - x0:
                e = u + r.uniform(1.2, 3.2); us = np.arange(max(u, 0.05), min(e, x1 - x0), 0.08); u = e
                if len(us) < 2 or r.random() < 0.035: continue
                ok = field(us, 0 * us + v) + r.uniform(-0.04, 0.04) > 0; k = shades(r, 1, ["#7d6a53", "#6f5d49", "#86745c", "#65543f", "#776650"] if look.burnt < 0.4 else ["#5f5143", "#4f443a", "#6b5b4a", "#443b33"], 0.12)[0]
                for run in np.split(np.arange(len(us)), np.where(np.diff(ok.astype(int)))[0] + 1):
                    if ok[run[0]] and len(run) > 1: C.append((x0 + (us[run[0]] + us[run[-1]]) / 2, -(y0 + v), 0.013 + r.normal(0, 0.0012))); S.append((us[run[-1]] - us[run[0]] + 0.075, 0.111, 0.018)); K.append(k)
        out.append(boxes(C, S, K, look.deck, turn_m(r.normal(0, 0.012, len(C)), 0, r.normal(0, 0.002, len(C)))))
    silt = sheet(lambda u, v: np.minimum(grain(u, v, 0.42, seed + 50, 5) * 0.55 - 0.26 + grain(u, v, 4.5, seed + 51, 2) * 0.22 + 0.45 * np.clip((u + v) / (w + d) - 0.6, 0, 1), kept(u - w / 2, v - d / 2)), w, d, 0.04, look.dirt, 0.0, lambda u, v: (u - w / 2, d / 2 - v, 0 * u + 0.024)); out += [silt] if silt else []
    for axis, at, a, b, top, inside in tops:
        L = b - a; full = 2.7
        for side in (-1, 1):
            n = int(L * 9); t = r.random(n * 3) * L; miss = np.clip(full - top(t if axis == "x" else L - t), 0, 2.7) / 2.7; t = t[r.random(len(t)) < 0.12 + miss * 0.75][: int(n * 1.6)]; off = side * (0.16 + np.abs(r.normal(0, 0.42, len(t)))); k = len(t)
            if not k: continue
            x, y = (a + t, -(at + off)) if axis == "x" else (at + off, -(a + t)); s = np.array(CHUNK if look.masonry else [(0.5, 0.12, 0.02), (0.3, 0.1, 0.02), (0.12, 0.09, 0.02), (0.18, 0.05, 0.05)])[r.integers(0, 4, k)] * r.uniform(0.6, 1.05, (k, 1))
            out.append(boxes(np.c_[x, y, s[:, 2] / 2 + 0.018 + np.abs(r.normal(0, 0.012, k))], s, shades(r, k, look.bricks if look.masonry else list(look.siding) + look.wood, 0.2), look.brick if look.masonry else look.board, turn_m(r.normal(0, 0.2, k), r.normal(0, 0.2, k), r.uniform(0, 6.28, k))))
            if side < 0 or not inside: continue
            m = int(L * 5); t = r.random(m) * L; off = 0.2 + np.abs(r.normal(0, 0.35, m)); x, y = (a + t, -(at + off)) if axis == "x" else (at + off, -(a + t)); out.append(boxes(np.c_[x, y, np.full(m, 0.03)], np.array([(0.22, 0.16, 0.012), (0.1, 0.08, 0.012), (0.3, 0.2, 0.012)])[r.integers(0, 3, m)] * r.uniform(0.4, 1, (m, 1)), shades(r, m, ["#a19a8a", "#8f8878", "#b0a998"], 0.15), look.board, turn_m(r.normal(0, 0.1, m), r.normal(0, 0.1, m), r.uniform(0, 6.28, m))))
    if not look.burnt > 0.7:
        x0, y0, x1, y1, _ = ROOMS[id][0]; c = ((x0 + x1) / 2 + 0.2, (y0 + y1) / 2 + 0.4); rug = sheet(lambda u, v: np.minimum(np.minimum(np.minimum(u, 2.4 - u), np.minimum(v, 1.7 - v)) + grain(u, v, 6, seed) * 0.03 - 0.04, 0.42 + grain(u, v, 1.1, seed + 60, 4) * 0.6), 2.4, 1.7, 0.03, look.rug, 0.0, lambda u, v: (u - 1.2, v - 0.85, 0 * u + 0.032 + 0.012 * np.abs(grain(u, v, 2.5, 4)))); rug.matrix_world = Matrix.Translation((c[0], -c[1], 0)) @ Matrix.Rotation(r.normal(0, 0.2), 4, "Z"); out.append(rug)
    for q in range(2):
        leaf = boxes([(0, 0, 0.02)] + [(k * 0.18, j, 0.04) for k in (-1, 1) for j in (-0.55, 0.42)], [(0.8, 1.98, 0.036)] + [(0.27, 0.72, 0.006)] * 4, [np.array(rgb(("#8d8672", "#7a6d57")[q])) * k for k in (1, 0.8, 0.8, 0.8, 0.8)], look.board if q == 0 else look.stud); x0, y0, x1, y1, _ = ROOMS[id][-1 - q % len(ROOMS[id])]; leaf.matrix_world = Matrix.Translation((r.uniform(x0 + 1.3, x1 - 1.3), -r.uniform(y0 + 1.3, y1 - 1.3), 0.02)) @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(0.03, 4, "X"); out.append(leaf)
    n = int(w * d * 5); edge = r.random(n) < 0.7; x, y = np.where(edge, -w / 2 + 0.2 + np.abs(r.normal(0, 0.7, n)), r.uniform(-w / 2, w / 2, n)), np.where(edge & (r.random(n) < 0.5), -d / 2 + 0.2 + np.abs(r.normal(0, 0.6, n)), r.uniform(-d / 2, d / 2, n)); hold = kept(x, y) > 0; x, y, n = x[hold], y[hold], hold.sum(); out.append(nat.leaves(np.c_[x, -y, 0.03 + np.abs(r.normal(0, 0.012, n))], np.c_[r.normal(0, 1, (n, 2)), np.full(n, 0.35)], (0.035, 0.07), ["#6d5636", "#5a482f", "#7b6540", "#614a33"], seed, curl=0.3))
    n = int(w * d * 3.2); x, y = r.uniform(-w / 2, w / 2, n), r.uniform(-d / 2, d / 2, n); x, y = x[kept(x, y) > 0], y[kept(x, y) > 0]; n = len(x); out.append(boxes(np.c_[x, -y, np.full(n, 0.036)], np.array([(0.05, 0.04, 0.03), (0.21, 0.29, 0.003), (0.03, 0.03, 0.02), (0.5, 0.05, 0.02)])[r.integers(0, 4, n)] * r.uniform(0.5, 1, (n, 1)), shades(r, n, ["#8b8372", "#6f6555", "#a49c89", "#5b5245"], 0.2), look.board, turn_m(0, 0, r.uniform(0, 6.28, n))))
    if id == "house_ruin_5":
        reach = lambda x: max(0.25, 2.3 - (x + w / 2) * 0.62); out += [beam(r, (x, d / 2 - 0.05, 2.72), (x + r.normal(0, 0.03), d / 2 - reach(x) - r.uniform(0, 0.35), 2.72 - (r.uniform(0, 0.12) if x > -2.5 else 0)), look.stud, (0.055, 0.19), look.wood[0]) for x in np.arange(-w / 2 + 0.3, w / 2 - 0.4, 0.45)]
        C, S = [], []
        for y in np.arange(0.12, 2.1, 0.13): e = -w / 2 + 0.2 + (2.3 - y) / 0.62 * r.uniform(0.6, 0.95); C.append(((-w / 2 + 0.15 + e) / 2, d / 2 - 0.1 - y, 2.83)); S.append((e + w / 2 - 0.15, 0.125, 0.022))
        out.append(boxes(C, S, shades(r, len(C), ["#7d6a53", "#6f5d49", "#86745c", "#65543f"], 0.12), look.deck))
    out += roof(id, plan, look, r)
    for kind, x, y, turn in plan["things"]: out += nat.shift([o for o in thing(kind, r, look) if o], x, y, turn)
    burnt = look.burnt > 0.7
    for axis, at, a, b, top, inside in tops:
        if inside and at > -min(w, d) / 2 + 0.1: continue
        for t in np.arange(a, b, 0.33):
            if r.random() < (0.45 if burnt else 0.72): g = r.uniform(0.18, 0.62); o = 0.28 + abs(r.normal(0, 0.14)); p = (t, -(at + o)) if axis == "x" else (at + o, -t); out.append(blades(int(r.integers(14, 52)), p, 0.09, (g * 0.5, g), (0.005, 0.009), (0.3, 1.8), 0.45, seed=int(r.integers(0, 1 << 30)), seg=6, heads=0.1))
    for _ in range(int(w * d * 0.35) if id != "house_ruin_3" else 14): g = r.uniform(0.08, 0.3); out.append(blades(int(r.integers(8, 26)), (r.uniform(-w / 2 + 0.3, w / 2), r.uniform(-d / 2, d / 2 - 0.3)), 0.05, (g * 0.5, g), (0.005, 0.008), (0.3, 1.8), 0.6, seed=int(r.integers(0, 1 << 30)), seg=4))
    return [o for o in out if o]


def put(s, id, make, turn=0.0):
    try: o = [q for q in make() if q]; s.still(id, o, turn); kit.drop(*o); print("drawn", id, flush=True)
    except Exception: print("FAULT", id); traceback.print_exc()


def houses(only=None, path="art/props/verge_houses"):
    kit.reset(samples=28); s = kit.Sheet(path, quality=84)
    for id in only or HOUSES: put(s, id, lambda: house(id))
    s.save()



# ---------------------------------------------------------------- buildings that stand

def shingles(look, r, org, u_dir, v_dir, L, S, hole, lift=0.0):
    """Shingles on a slope from `org` along u_dir (the eave) and v_dir (upwards), where hole(u, v) > 0."""
    o, U, V = np.array(org, "f"), nat.unit(np.array(u_dir, "f")), nat.unit(np.array(v_dir, "f")); N = np.cross(U, V); N = N if N[2] > 0 else -N; C, S2, K, T = [], [], [], []; out = []
    q = sheet(hole, L, S, 0.06, look.dark, 0.0, lambda u, v: tuple(o[i] + U[i] * u + V[i] * v + N[i] * (0.02 + lift) for i in range(3))); out += [q] if q else []
    base = np.stack([U, V, N], 1) if np.linalg.det(np.stack([U, V, N], 1)) > 0 else np.stack([-U, V, N], 1)
    for row in range(int(S / 0.16)):
        v = (row + 0.5) * 0.16
        for u in np.arange(-(row % 2) * 0.15, L, 0.3):
            a, b = max(u, 0), min(u + 0.292, L)
            if b - a > 0.06 and float(hole(np.array((a + b) / 2), np.array(v))) + r.uniform(-0.03, 0.05) > 0.03 and r.random() > 0.04: C.append(o + U * (a + b) / 2 + V * v + N * (0.045 + lift)); S2.append((b - a, 0.215, 0.012)); T.append(base @ turn_m(0.055 + r.normal(0, 0.015), r.normal(0, 0.01), r.normal(0, 0.02))[0])
    return out + ([boxes(C, S2, shades(r, len(C), look.tiles, 0.16), look.board, np.array(T))] if C else [])


def text(words, size, at, rot, mat, thick=0.012, face=()):
    cu = bpy.data.curves.new("text", "FONT"); cu.body = words; cu.font = kit.font(*face); cu.size = size * 1.15; cu.extrude = thick; cu.align_x = "CENTER"; o = bpy.data.objects.new("text", cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(mat)
    o = kit.join([o]); return kit._done(o, at, rot, None, None)


def on_x(objs, a, at):
    for o in objs: o.matrix_world = Matrix.Translation((a, -at, 0)) @ o.matrix_world
    return objs


def on_y(objs, at, b):
    for o in objs: o.matrix_world = Matrix.Translation((at, -b, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z") @ o.matrix_world
    return objs


def weeds_round(r, w, d, n=40, tall=0.55, sides=(1, 1)):
    """Grass along the two seen sides of a w x d foot."""
    out = []
    for _ in range(n):
        g = r.uniform(0.3, 1) * tall; o = 0.06 + abs(r.normal(0, 0.12)); p = (r.uniform(-w / 2, w / 2), -d / 2 - o) if r.random() < w / (w + d) else (w / 2 + o, r.uniform(-d / 2, d / 2)); out.append(blades(int(r.integers(12, 46)), p, 0.08, (g * 0.5, g), (0.005, 0.009), (0.3, 1.8), 0.45, seed=int(r.integers(0, 1 << 30)), seg=6, heads=0.12))
    return out


def garage():
    r = np.random.default_rng(3); look = Look(bricks="pale", siding=("#b3afa4", "#a6a297", "#bdb9ae", "#a9a59a")); look.board = toned(base=skin("grey_plaster_02", (1.8, 1.82, 1.84), 1.6, 0.5, sat=0.3), ao=1.0); kit.weather(look.board, grime=0.22, mud=0.12, streaks=0.15, wear=0.3); look.slab = skin("damaged_concrete_floor", (1.05, 1.04, 1.02), 0.5, grime=0.25, dust=0.15); look.tiles = ["#5c5753", "#68625d", "#504c48"]; w, d, h = 4.0, 6.0, 2.45; rise = 1.05
    out = on_x(wall(w, h, h, [("door", 0.55, 3.45)], look, "siding", False, 31, (2.0, rise + 0.2, 2.05))[0], -2, 2.9) + on_y(wall(d, h, h, [("win", 3.6, 4.7)], look, "siding", False, 32)[0], 1.9, 3.0)
    out += [kit.box((3.7, 5.6, 0.02), (0, 0, 0.0), mat=look.slab), kit.box((0.1, 5.8, 2.4), (-1.9, 0, 0), mat=look.dark), kit.box((3.8, 0.1, 2.9), (0, 2.8, 0), mat=look.dark)]
    door = kit.paint("roller", rgb("#8a8b82")); kit.weather(door, rust=0.4, streaks=0.5, grime=0.4, mud=0.3); C, S, T = [], [], []
    for q in range(4): z = 1.05 + q * 0.27; C.append((0.02 * q, -2.93 + (0.10 if q == 0 else 0) + r.normal(0, 0.01), z + 0.135)); S.append((2.86, 0.03, 0.262)); T.append((0.16 if q == 0 else 0, [0.045, 0.02, 0.0, 0.0][q], 0))
    T = np.array(T); out.append(boxes(C, S, [rgb(k) for k in ("#7f8c8c", "#77858a", "#85908f", "#7b8887")], toned(ao=0.9), turn_m(T[:, 0], T[:, 1], T[:, 2]))); kit.weather(out[-1], rust=0.45, streaks=0.5, grime=0.4)
    for q in range(4): out.append(kit.box((2.8, 0.012, 0.025), (0, -2.955, 1.10 + q * 0.27), mat=door))
    stuff = [ph("old_tyre", 0.62, 0), ph("metal_trash_can", 0.8, 0, rust=0.4)]; out += nat.shift([stuff[0]], -0.9, 2.2) + nat.shift([stuff[1]], 0.95, 2.1)
    s = math.hypot(2.25, rise + 0.1)
    for side in (1, -1):
        hole = lambda u, v, k=side: np.minimum(np.minimum(u, 6.5 - u), np.minimum(v, s - v)) * 0.5 + 0.02 - np.clip(0.75 - np.hypot(u - 2.3, v - 1.3) / 0.8 + grain(u, v, 1.6, 77 + k, 3) * 0.35, 0, 1) * (1 if k > 0 else 0)
        out += shingles(look, r, (side * 2.25, -3.25, h - 0.08), (0, 1, 0), (-side * 2.25, 0, rise + 0.1), 6.5, s, hole)
        out += [beam(r, (side * 2.2, y, h - 0.14), (0, y, h + rise - 0.06), look.stud, (0.05, 0.13), "#75634c", False) for y in np.arange(-3.0, 3.2, 0.6)]
    out += [boxes([(side * 1.12, -3.27, h + rise / 2 - 0.02) for side in (1, -1)], [(s + 0.1, 0.03, 0.16)] * 2, [rgb("#8f8875")] * 2, look.board, turn_m(0, [math.atan2(rise + 0.1, 2.25), -math.atan2(rise + 0.1, 2.25)], 0))]
    return out + weeds_round(r, 4.1, 6.1, 46) + [scatter(r, (0.3, -3.6), (1.6, 0.5), 24, CHUNK, ["#8b8372", "#6f6555"], look.board)]


def shed(i):
    r = np.random.default_rng(i * 5); look = Look(siding=("#7d7466", "#6e6659", "#8b8273", "#665e52")); out = []
    if i == 1:
        w, d = 2.4, 1.9; mat = look.stud; C, S, K = [], [], []
        for x in np.arange(-w / 2 + 0.07, w / 2, 0.142):
            top = 2.05
            if not -0.95 < x < -0.1: C.append((x, -d / 2, top / 2 + 0.03)); S.append((0.134, 0.022, top)); K.append(1)
            C.append((x, d / 2, 1.2)); S.append((0.134, 0.022, 2.3)); K.append(1)
        for y in np.arange(-d / 2 + 0.07, d / 2, 0.142): z = 2.06 + (y + d / 2) / d * 0.3; C.append((w / 2, y, z / 2 + 0.03)); S.append((0.022, 0.134, z)); K.append(1)
        n = len(C); out.append(boxes(C, S, shades(r, n, ["#857a68", "#766c5b", "#928674", "#6b6252"], 0.14), mat, turn_m(r.normal(0, 0.008, n), r.normal(0, 0.008, n), 0))); out += [kit.box((w - 0.05, d - 0.05, 0.02), mat=look.dark), kit.box((0.02, d - 0.1, 2.0), (-w / 2 + 0.05, 0, 0), mat=look.dark), kit.box((w - 0.1, 0.02, 2.0), (0, d / 2 - 0.04, 0), mat=look.dark)]
        door = boxes([((q - 2.5) * 0.14 + 0.42, 0, 0.98) for q in range(6)] + [(0.42, -0.02, 0.45), (0.42, -0.02, 1.55)], [(0.134, 0.02, 1.88)] * 6 + [(0.82, 0.02, 0.1)] * 2, shades(r, 8, ["#7e7260", "#8b7f6c"]), mat); door.matrix_world = Matrix.Translation((-0.95, -d / 2 - 0.01, 0.03)) @ Matrix.Rotation(-1.15, 4, "Z") @ Matrix.Rotation(0.03, 4, "Y"); out.append(door)
        tin = kit.corrugated(w + 0.35, d + 0.45, mat=skin("rusty_metal_02", (0.8, 0.8, 0.8), 0.7, grime=0.35, dust=0.2), dents=0.012, seed=3); tin.data.transform(Matrix.Translation((0, -d / 2 - 0.22, 2.09)) @ Matrix.Rotation(-math.radians(90 - 9), 4, "X")); out.append(tin); out += nat.shift([ph("rusted_spade_01", 1.05, 0)], 0.62, 1.12) + nat.shift([ph("wooden_bucket_01", 0.32, 0)], 0.95, 1.3); return out + weeds_round(r, w, d, 24, 0.5)
    w, d = 2.9, 1.9; a, b, c = skin("rusty_metal_04", (0.75, 0.75, 0.78), 0.6, grime=0.35, mud=0.4), skin("corrugated_iron_02", (0.7, 0.72, 0.7), 0.5, grime=0.4, mud=0.4, rust=0.35), skin("rusty_metal_02", (0.75, 0.78, 0.76), 0.6, grime=0.3)
    for q, (x, m) in enumerate(((-1.0, a), (0.95, b))): t = kit.corrugated(1.0, 2.05 + 0.05 * q, mat=m, seed=q, dents=0.02); t.data.transform(Matrix.Translation((x, -d / 2, 0.02)) @ Matrix.Rotation(0.02 * (q * 2 - 1), 4, "Y")); out.append(t)
    for q, (y, m) in enumerate(((-0.48, b), (0.47, c))): t = kit.corrugated(1.0, 2.15 + 0.12 * q, mat=m, seed=q + 5, dents=0.02); t.data.transform(Matrix.Translation((w / 2, y, 0.02)) @ Matrix.Rotation(math.pi / 2, 4, "Z")); out.append(t)
    door = kit.corrugated(0.95, 1.95, mat=c, seed=9, dents=0.03); door.data.transform(Matrix.Translation((-0.02, -d / 2 - 0.05, 0.03)) @ Matrix.Rotation(-0.05, 4, "Y")); out.append(door); out += [kit.box((0.06, 0.06, 2.1), (x, y, 0), mat=look.stud) for x in (-1.43, 1.43) for y in (-0.92, 0.92)] + [kit.box((w - 0.1, 0.02, 2.0), (0, d / 2 - 0.05, 0), mat=look.dark), kit.box((0.9, 0.03, 0.07), (0, -d / 2 - 0.09, 1.0), mat=look.stud), kit.cyl(0.035, 0.03, (0.42, -d / 2 - 0.13, 0.95), (90, 0, 0), mat=look.frame)]
    for q, (x, m) in enumerate(((-0.98, c), (0.0, a), (0.98, b))): t = kit.corrugated(1.08, d + 0.5, mat=m, seed=q + 12, dents=0.02); t.data.transform(Matrix.Translation((x, -d / 2 - 0.25, 2.1 + 0.012 * q)) @ Matrix.Rotation(-math.radians(90 - 7), 4, "X")); out.append(t)
    out += nat.shift([ph("old_tyre", 0.5, 0)], -0.5, 0.2) ; out[-1].data.transform(Matrix.Translation((0, 0, 2.33)) @ Matrix.Rotation(math.radians(82), 4, "X") @ Matrix.Translation((0, 0, -0.25))); return out + [scatter(r, (0.6, 0.35), (0.8, 0.3), 4, BRICK, BRICKS["pale"], look.brick, 0.1)][:0] + weeds_round(r, w, d, 26, 0.5)


def greenhouse():
    r = np.random.default_rng(12); look = Look(bricks="pale"); w, d, base, h, top = 2.9, 5.9, 0.6, 1.95, 2.75; out = []
    out += on_x(wall(w, base, base, [], look, "brick", False, 5)[0], -w / 2, d / 2) + on_y(wall(d, base, base, [], look, "brick", False, 6)[0], w / 2, d / 2); C, S, T = [], [], []; bar = 0.035; steel = toned(base=kit.texture("rusty_painted_metal", scale=0.8, tint=(1.5, 1.5, 1.5)), ao=0.9); kit.weather(steel, rust=0.25, grime=0.3); a = math.atan2(top - h, w / 2); s = math.hypot(top - h, w / 2); ys = np.linspace(-d / 2, d / 2, 9)
    for y in ys:
        for x in (-w / 2, w / 2): C.append((x, y, (base + h) / 2)); S.append((bar, bar, h - base)); T.append((0, 0, 0))
        for k in (-1, 1): C.append((k * w / 4, y, (h + top) / 2)); S.append((s, bar, bar)); T.append((0, k * a, 0))
    for x in (-w / 2, w / 2):
        for z in (base + 0.02, 1.3, h): C.append((x, 0, z)); S.append((bar, d, bar)); T.append((0, 0, 0))
    C.append((0, 0, top)); S.append((bar * 1.4, d, bar * 1.4)); T.append((0, 0, 0))
    for y in (-d / 2, d / 2):
        for x in (-0.95, -0.45, 0.45, 0.95): z = top - abs(x) * (top - h) / (w / 2); C.append((x, y, (0.0 if abs(x) < 0.5 else base) / 2 + z / 2)); S.append((bar, bar, z - (0.0 if abs(x) < 0.5 else base))); T.append((0, 0, 0))
        for z in (h,): C.append((0, y, z)); S.append((w, bar, bar)); T.append((0, 0, 0))
    T = np.array(T, "f"); T += r.normal(0, 0.006, T.shape); out.append(boxes(C, S, shades(r, len(C), ["#8f968c", "#7f877d", "#9ba197"]), steel, turn_m(T[:, 0], T[:, 1], T[:, 2])))
    panes = [skin("dirty_concrete", c, 0.8, moss=k, grime=0.3, streaks=0.1) for c, k in (((0.62, 0.72, 0.68), 0.25), ((0.5, 0.6, 0.56), 0.4))]; seed = 0
    def pane(put, a, b, keep):
        nonlocal seed; seed += 1
        if r.random() > keep: return
        whole = r.random() < 0.5; f = (lambda u, v: 1 + 0 * u) if whole else (lambda u, v: 0.25 + grain(u, v, 2.6, seed, 3) * 0.5 - 0.6 * np.abs(v / b - (seed % 2)))
        o = sheet(f, a, b, 0.05, panes[seed % 2], 0.006, put); out.extend([o] if o else [])
    for j in range(8):
        y = ys[j] + 0.02; L = ys[1] - ys[0] - 0.04
        for z0, z1 in ((base + 0.05, 1.28), (1.32, h - 0.02)): pane(lambda u, v, y=y, z0=z0: (0 * u + w / 2, y + u, z0 + v), L, z1 - z0, 0.42)
        pane(lambda u, v, y=y: (w / 2 - v * math.cos(a), y + u, h + v * math.sin(a) + 0.02), L, s - 0.04, 0.5); pane(lambda u, v, y=y: (-w / 2 + v * math.cos(a), y + u, h + v * math.sin(a) + 0.02), L, s - 0.04, 0.55); pane(lambda u, v, y=y: (0 * u - w / 2, y + u, base + 0.05 + v), L, h - base - 0.08, 0.6)
    for x0, x1 in ((-1.43, -0.97), (0.47, 0.93)): pane(lambda u, v, x0=x0: (x0 + u, 0 * u - d / 2, base + 0.05 + v), x1 - x0, h - base - 0.1, 0.6)
    soil = skin("farm_soil", (0.8, 0.75, 0.7), 0.6, dust=0.2); out += [kit.box((0.75, d - 0.5, 0.5), (k * 0.92, 0, 0), mat=soil) for k in (-1, 1)] + [kit.box((1.0, d - 0.2, 0.015), mat=look.slab)]
    for q in range(20): k = 1 if q % 2 else -1; plant = nat.tuft(int(r.integers(1, 6)), q, r.uniform(0.7, 1.4)) if q % 3 else nat.weeds(int(r.choice([2, 3]))); nat.shift(plant, k * r.uniform(0.75, 1.05), r.uniform(-2.6, 2.6)); [setattr(o.location, "z", 0.49) for o in plant]; out += plant
    lines, _ = nat.branches(77, 3.3, 0.03, 0.2, leaders=4, fork=(0.2, 0.6), levels=3, dens=(2, 5, 8, 0)); vine = nat.tubes(lines, toned(ao=0.6), "#74674f"); out += nat.shift([vine], -0.6, 1.4)
    out.append(boxes(np.c_[w / 2 + np.abs(r.normal(0.1, 0.25, 60)), r.uniform(-d / 2, d / 2, 60), np.full(60, 0.01)], r.uniform(0.03, 0.16, (60, 3)) * [1, 1, 0.03], [rgb("#8d9a94")] * 60, look.board, turn_m(0, 0, r.uniform(0, 6, 60)))); return out + weeds_round(r, w, d, 40, 0.5)


def gas_station():
    r = np.random.default_rng(21); look = Look(bricks="pale"); out = []; cream, stripe = kit.paint("cream", rgb("#a39d8a")), kit.paint("stripe", rgb("#6f4a40")); kit.weather(cream, grime=0.4, streaks=0.5, rust=0.2); kit.weather(stripe, grime=0.4, streaks=0.4, rust=0.25, fade=0.8); steel = iron("#8b8f8a", rust=0.45); deck = skin("rusty_metal_02", (0.65, 0.65, 0.66), 0.5, grime=0.5, dust=0.3)
    # canopy
    x0, x1, y0, y1, z = -7.0, 1.0, 0.0, 6.0, 4.1; can = []
    for x in (-5, -1):
        for y in (1, 5): out += [kit.cyl(0.13, z + 0.1, (x, -y, 0), mat=steel, seg=20), kit.box((0.5, 0.5, 0.22), (x, -y, 0), mat=look.concrete), kit.box((0.4, 0.4, 0.03), (x, -y, 0.22), mat=steel)]
    for y in np.arange(y0 + 0.2, y1, 0.8): can.append(kit.box((x1 - x0 - 0.1, 0.08, 0.16), ((x0 + x1) / 2, -y, z + 0.08), bevel=0.005, mat=steel))
    for x in (x0 + 0.1, -5, -3, -1, x1 - 0.1): can.append(kit.box((0.1, y1 - y0 - 0.1, 0.2), (x, -(y0 + y1) / 2, z - 0.05), bevel=0.005, mat=steel))
    hole = lambda u, v: np.where(np.floor(u / 1.0) * 7 % 5 < 3.0 - 2.4 * (v / 6 + u / 16), 0.4, -0.35) + grain(u, v, 0.5, 9, 4) * 0.5 - 0.6 * np.clip((u + v) / 14 - 0.45, 0, 1) - 0.8 * np.maximum(0, 0.03 - np.abs(np.mod(u, 1.0)))
    n = 8 * 60; fold = lambda u, v: (x0 + u, -(y0 + v), z + 0.27 + 0.016 * np.sin(u * 2 * math.pi / 0.16) + 0.03 * grain(u, v, 0.5, 3)); q = sheet(hole, x1 - x0, y1 - y0, 0.04, deck, 0.0, fold); can.append(q)
    def fascia(L, put, seed, lost):
        for z0, hh, m, off in ((z - 0.12, 0.62, cream, 0.0), (z + 0.08, 0.15, stripe, 0.012), (z + 0.30, 0.05, stripe, 0.012)): o = sheet(lambda u, v: np.where((u > lost[0]) & (u < lost[1]), -1, 1) * 0.5 + grain(u, v + z0, 1.2, seed) * 0.1 * (np.abs(u - lost[0]) < 0.5), L, hh, 0.05, m, 0.02, lambda u, v: put(u, off + 0.015 * grain(u, 0 * u, 0.7, seed + 3), z0 + v)); can.extend([o] if o else [])
    fascia(x1 - x0, lambda u, o, zz: (x0 + u, -y1 - o, zz), 1, (6.3, 7.6)); fascia(y1 - y0, lambda u, o, zz: (x1 + o, -y1 + u, zz), 2, (-1, -0.5))
    can.append(text("FUEL", 0.4, (-4.6, -y1 - 0.045, z + 0.14), (90, 0, 0), kit.paint("letters", rgb("#c3b89c")))); can[-1].data.transform(Matrix.Translation((0, 0, 0)))
    hang = sheet(lambda u, v: 1 + 0 * u, 1.3, 0.6, 0.1, cream, 0.02, lambda u, v: (u, 0.02 * np.sin(u * 5), v)); hang.data.transform(Matrix.Translation((-0.75, -y1 - 0.03, z - 0.1)) @ Matrix.Rotation(1.15, 4, "Y") @ Matrix.Rotation(0.12, 4, "Z")); can.append(hang)
    for q, (x, y) in enumerate(((-5.2, 3), (-3, 3), (-0.8, 3))): glow = 1 if q == 1 else 0; can += [kit.box((1.5, 0.3, 0.09), (x, -y, z - 0.15), rot=(0, 14 if q == 2 else 0, 0), mat=cream), kit.box((1.35, 0.2, 0.02), (x, -y, z - 0.17), mat=kit.paint(f"tube{q}", rgb("#dff0e2" if glow else "#83877f"), glow=glow))]
    for o in can: o.matrix_world = Matrix.Translation((-3, -3, z)) @ Matrix.Rotation(math.radians(1.6), 4, "X") @ Matrix.Rotation(math.radians(1.2), 4, "Y") @ Matrix.Translation((3, 3, -z)) @ o.matrix_world
    out += can + [kit.cable((-2.2, -3.3, z - 0.1), (-1.5, -4.4, 2.2), 0.2, 0.012, look.dark), kit.cable((-2.2, -3.3, z - 0.1), (-3.1, -2.5, 2.7), 0.3, 0.01, look.dark)]
    # pumps
    isle = kit.box((4.2, 1.0, 0.16), (-3, -3, 0), bevel=0.04, mat=look.concrete); out.append(isle)
    for q, x in enumerate((-4.3, -1.8)): p = owned(PUMP, 1.75, 0, sat=0.55, grime=0.4, mud=0.3, rust=0.3); p.data.transform(Matrix.Translation((x, -3, 0.15)) @ Matrix.Rotation(math.radians((0, 5)[q]), 4, "Z") @ Matrix.Rotation(math.radians((0, -7)[q]), 4, "Y")); out.append(p); out.append(kit.pipe([(x + 0.25, -3.1, 1.3), (x + 0.5, -3.3, 0.9), (x + 0.42, -3.5, 0.35), (x + 0.6, -3.75, 0.05), (x + 1.0, -3.7, 0.03)], 0.018, look.dark))
    out += nat.shift([ph("metal_trash_can", 0.8, 0, rust=0.4)], -3.05, 3.0); out[-1].location.z = 0.15
    # kiosk
    kx0, kx1, ky0, ky1, h = 2.2, 7.8, -5.8, -1.2, 2.9; body = skin("painted_plaster_wall", (0.75, 0.74, 0.68), 0.45, grime=0.55, mud=0.6, streaks=0.6, moss=0.1); shell = lambda u, v, holes: np.minimum.reduce([np.maximum(np.maximum(a - u, u - b), np.maximum(c - v, v - e)) for a, b, c, e in holes] + [0 * u + 1.0])
    wx, wy = kx1 - kx0, ky1 - ky0; front = [(0.5, 3.1, 0.75, 2.25), (3.6, 4.7, 0.0, 2.2)]; side = [(1.0, 3.6, 0.95, 2.2)]
    out.append(sheet(lambda u, v: shell(u, v, front), wx, h, 0.06, body, 0.12, lambda u, v: (kx0 + u, 0 * u - ky1, v))); out.append(sheet(lambda u, v: shell(u, v, side), wy, h, 0.06, body, 0.12, lambda u, v: (0 * u + kx1, -ky1 + u, v)))
    out += [kit.box((0.1, wy, h), (kx0, -(ky0 + ky1) / 2, 0), mat=body), kit.box((wx, 0.1, h), ((kx0 + kx1) / 2, -ky0, 0), mat=body), kit.box((wx, wy, 0.02), ((kx0 + kx1) / 2, -(ky0 + ky1) / 2, 0), mat=look.floors["lino"])]
    tar = skin("dirty_concrete", (0.6, 0.58, 0.55), 0.6, grime=0.4, dust=0.35); out += [kit.box((wx + 0.15, wy + 0.15, 0.1), ((kx0 + kx1) / 2, -(ky0 + ky1) / 2, h - 0.05), mat=tar)]
    for a, b, c in (((kx0 + kx1) / 2, -ky1, 0), ((kx0 + kx1) / 2, -ky0, 0), (kx1, -(ky0 + ky1) / 2, 1), (kx0, -(ky0 + ky1) / 2, 1)): out.append(kit.box((wx + 0.3, 0.16, 0.4) if not c else (0.16, wy + 0.3, 0.4), (a, b, h - 0.02 - 0.012 * c), mat=cream)); out.append(kit.box((wx + 0.32, 0.18, 0.1) if not c else (0.18, wy + 0.32, 0.1), (a, b, h + 0.12), mat=stripe))
    fr = look.frame; bars = [((kx0 + x, -ky1 - 0.02, (c + e) / 2), (0.05, 0.1, e - c)) for x, c, e in ((0.5, 0.75, 2.25), (1.8, 0.75, 2.25), (3.1, 0.75, 2.25), (3.6, 0, 2.2), (4.7, 0, 2.2))] + [((kx0 + 1.8, -ky1 - 0.02, z), (2.6, 0.1, 0.05)) for z in (0.76, 2.24)] + [((kx1 + 0.02, -ky1 + y, 1.57), (0.1, 0.05, 1.25)) for y in (1.0, 2.3, 3.6)] + [((kx1 + 0.02, -ky1 + 2.3, z), (0.1, 2.6, 0.05)) for z in (0.96, 2.19)]
    out.append(boxes([b[0] for b in bars], [b[1] for b in bars], [rgb("#77756b")] * len(bars), look.board)); ply = skin("plywood", (0.75, 0.68, 0.55), 0.6, grime=0.4, mud=0.2)
    out += [kit.box((1.24, 0.02, 1.45), (kx0 + 1.17, -ky1 - 0.08, 0.77), rot=(0, 0, 0), mat=ply), kit.box((0.02, 1.2, 1.2), (kx1 + 0.08, -ky1 + 2.95, 0.98), mat=ply)]; g = sheet(lambda u, v: grain(u, v, 1.6, 4, 3) * 0.5 + np.maximum(np.abs(u / 1.25 - 0.5), np.abs(v / 1.45 - 0.5)) * 1.6 - 0.55, 1.25, 1.45, 0.03, look.glass, 0.0, lambda u, v: (kx0 + 1.83 + u, 0 * u - ky1 - 0.02, 0.77 + v)); out += [g] if g else []
    out += nat.shift([ph("steel_frame_shelves_01", 1.8, 0)], 4.6, -4.9) + nat.shift([ph("steel_frame_shelves_01", 1.7, 0)], 6.6, -4.9) + nat.shift(thing("counter", r, look), 3.3, -2.6, 0) + nat.shift([ph("vintage_microwave", 0.3, 0)], 5.3, -3.2)
    amber = kit.paint("amber", rgb("#ffb45e"), glow=1); out += [kit.box((0.5, 0.14, 0.12), (5.0, -ky1 - 0.12, 2.42), mat=cream), kit.box((0.42, 0.1, 0.02), (5.0, -ky1 - 0.12, 2.41), mat=amber), text("OPEN", 0.26, (3.95, -ky1 - 0.1, h + 0.10), (90, 0, 0), kit.paint("sign", rgb("#b9ae93")), 0.01)]
    ac = ph("exterior_aircon_unit", 0.7, 0, rust=0.4); ac.data.transform(Matrix.Translation((6.3, 4.2, h + 0.05))); out.append(ac); out += nat.shift([ph("propane_tank", 0.9, 0, rust=0.3)], 7.0, -0.75) + nat.shift([ph("plastic_crate_02", 0.3, 20)], 2.75, -0.75)
    for _ in range(80): a = r.random(); p = (r.uniform(kx0, kx1), -ky1 - 0.12 - abs(r.normal(0, 0.12))) if a < 0.45 else (kx1 + 0.12 + abs(r.normal(0, 0.12)), r.uniform(-ky1, -ky0)) if a < 0.75 else (r.uniform(-5.1, -0.9), -3.6 - abs(r.normal(0, 0.1))); g = r.uniform(0.12, 0.5); out.append(blades(int(r.integers(10, 40)), p, 0.07, (g * 0.5, g), (0.005, 0.009), (0.3, 1.8), 0.45, seed=int(r.integers(0, 1 << 30)), seg=6))
    for q in range(16): o = blades(int(r.integers(12, 44)), (r.uniform(kx0 + 0.3, kx1 - 0.3), r.choice([-ky0 - 0.2, -ky1 + 0.2]) + r.normal(0, 0.06)), 0.1, (0.08, 0.3), (0.005, 0.009), (0.3, 1.8), 0.5, seed=q + 7700, seg=5); o.location.z = h + 0.05; out.append(o)
    n = 420; a = r.random(n) < 0.7; out.append(nat.leaves(np.c_[r.uniform(kx0 + 0.15, kx1 - 0.15, n), np.where(a, -ky0 - 0.12 - np.abs(r.normal(0, 0.3, n)), r.uniform(-ky1 + 0.15, -ky0 - 0.15, n)), h + 0.065 + np.abs(r.normal(0, 0.015, n))], np.c_[r.normal(0, 1, (n, 2)), np.full(n, 0.35)], (0.04, 0.08), ["#6d5636", "#5a482f", "#7b6540", "#614a33"], 77, curl=0.3))
    puddle = kit.paint("stain", rgb("#4d4a43")); q = sheet(lambda u, v: grain(u, v, 0.7, 12, 4) * 0.8 - 0.1 - 0.5 * np.maximum(np.abs(u / wx - 0.5), np.abs(v / wy - 0.5)), wx, wy, 0.05, puddle, 0.0, lambda u, v: (kx0 + u, -ky0 - v, 0 * u + h + 0.055)); out += [q] if q else []
    return out + [scatter(r, (-0.6, -5.6), (1.6, 1.2), 60, [(0.12, 0.1, 0.02), (0.3, 0.2, 0.012), (0.08, 0.05, 0.03)], ["#8e887a", "#77705f", "#6b3b2d"], look.board)]


def silo():
    r = np.random.default_rng(41); m = skin("corrugated_iron_02", (1.2, 1.21, 1.2), 0.4, rust=0.4, streaks=0.8, grime=0.25, mud=0.35); steel = iron("#858985", rust=0.5); base = concrete(); R, H = 1.85, 8.4; seg = 72; out = [kit.cyl(2.05, 0.32, bevel=0.03, seg=64, mat=base)]
    def skin_at(u, v): a = u * 2 * math.pi; z = 0.3 + v * H; dentt = 0.30 * math.exp(-((a - 5.2) / 0.38) ** 2 - ((z - 3.0) / 0.9) ** 2); R2 = R + 0.018 * math.sin(z * 2 * math.pi / 0.11) - dentt; return (R2 * math.cos(a), R2 * math.sin(a), z)
    out.append(kit.grid(skin_at, seg, 420, 0.0, m)); ring = [kit.lathe([(R + 0.03, z), (R + 0.045, z + 0.02), (R + 0.03, z + 0.05)], seg=64, mat=steel) for z in np.arange(0.35, 8.8, 1.05)]; out += ring
    out += [kit.box((0.06, 0.05, H), ((R + 0.02) * math.cos(a), (R + 0.02) * math.sin(a), 0.3), rot=(0, 0, math.degrees(a)), bevel=0.004, mat=steel) for a in np.arange(0, 6.28, 6.283 / 14)]
    cone = kit.lathe([(R + 0.14, 8.66), (R + 0.12, 8.72), (0.36, 9.62), (0.34, 9.9), (0.42, 9.92), (0.40, 10.05), (0.02, 10.16)], seg=48, mat=m); out.append(cone); out += [kit.pipe([((R + 0.1) * math.cos(a), (R + 0.1) * math.sin(a), 8.76), (0.36 * math.cos(a), 0.36 * math.sin(a), 9.66)], 0.022, steel) for a in np.arange(0, 6.28, 6.283 / 18)]
    a0 = math.radians(-52); d = Vector((math.cos(a0), math.sin(a0), 0)); t = Vector((-d.y, d.x, 0)); L = [d * (R + 0.2) + t * k for k in (-0.21, 0.21)]; out += [kit.pipe([tuple(p + Vector((0, 0, 0.4))), tuple(p + Vector((0, 0, 9.0)))], 0.022, steel) for p in L]; out += [kit.pipe([tuple(L[0] + Vector((0, 0, z))), tuple(L[1] + Vector((0, 0, z)))], 0.013, steel) for z in np.arange(0.6, 9.0, 0.3) if abs(z - 3.3) > 0.4]
    for z in np.arange(2.6, 9.1, 0.75): out.append(kit.pipe([tuple(d * (R + 0.2 + 0.62 * math.sin(k)) + t * (0.36 * math.cos(k)) + Vector((0, 0, z))) for k in np.linspace(0, math.pi, 9)], 0.012, steel))
    out += [kit.pipe([tuple(d * (R + 0.2 + 0.62 * math.sin(k)) + t * (0.36 * math.cos(k)) + Vector((0, 0, 2.6))), tuple(d * (R + 0.2 + 0.62 * math.sin(k)) + t * (0.36 * math.cos(k)) + Vector((0, 0, 9.05)))], 0.010, steel) for k in (0.6, 1.57, 2.5)]
    hatch = kit.box((0.75, 0.08, 1.0), (0, 0, 0), mat=steel); hatch.data.transform(Matrix.Rotation(math.radians(-15 + 90), 4, "Z") @ Matrix.Translation((0, -R - 0.02, 0.6))); out.append(hatch); out.append(kit.pipe([(0.35, -0.1, 9.9), (1.6, -1.2, 9.2), (2.0, -1.5, 8.4), (2.02, -1.52, 0.2)], 0.075, steel)); grainy = kit.ball(1, mat=skin("sparse_grass", (0.95, 0.88, 0.75), 1.0, sat=0.4)); grainy.data.transform(Matrix.Translation((1.75, -1.3, 0)) @ Matrix.Diagonal((0.7, 0.7, 0.22, 1))); out.append(cut(grainy))
    for q in range(56): a = r.uniform(-2.4, 0.9); p = (2.12 * math.cos(a), 2.12 * math.sin(a)); g = r.uniform(0.2, 0.75); out.append(blades(int(r.integers(16, 50)), p, 0.09, (g * 0.5, g), (0.005, 0.009), (0.3, 1.8), 0.4, seed=q + 4000, heads=0.15))
    return out


def water_tower():
    r = np.random.default_rng(51); m = kit.paint("tank", rgb("#98a09b")); kit.weather(m, rust=0.42, streaks=0.75, grime=0.35, wear=0.3, fade=0.6); steel = skin("rusty_metal_02", (0.62, 0.62, 0.64), 0.6, grime=0.3); base = concrete(); out = []; Z, R = 9.2, 2.2
    legs = {(sx, sy): (Vector((2.0 * sx, 2.0 * sy, 0)), Vector((1.25 * sx, 1.25 * sy, Z))) for sx in (-1, 1) for sy in (-1, 1)}
    for a, b in legs.values(): out += [kit.box((0.5, 0.5, 0.3), (a.x, a.y, 0), bevel=0.03, mat=base), kit.pipe([tuple(a), tuple(b)], 0.085, steel, seg=8)]
    order = [(1, 1), (1, -1), (-1, -1), (-1, 1), (1, 1)]
    for z0, z1 in ((0.4, 3.2), (3.2, 6.1), (6.1, 9.0)):
        for p, q in zip(order, order[1:]):
            at = lambda k, z: tuple(legs[k][0].lerp(legs[k][1], z / Z)); out.append(kit.pipe([at(p, z1), at(q, z1)], 0.045, steel))
            if not (z0 == 0.4 and p == (1, 1)): out += [kit.pipe([at(p, z0), at(q, z1)], 0.016, steel), kit.pipe([at(q, z0), at(p, z1)], 0.016, steel)]
    out.append(kit.pipe([(1.75, 1.7, 3.1), (1.95, 0.6, 1.5), (2.05, -0.4, 0.12)], 0.016, steel)); out += [kit.cyl(0.17, Z, mat=steel, seg=20), kit.cyl(0.45, 0.35, mat=base, seg=24)]
    out.append(kit.lathe([(0.1, Z - 0.5), (0.9, Z - 0.35), (1.7, Z + 0.05), (R, Z + 0.75), (R, Z + 3.0), (R + 0.12, Z + 3.02), (R + 0.12, Z + 3.08), (1.1, Z + 3.72), (0.2, Z + 4.05), (0.02, Z + 4.08)], seg=56, mat=m)); out += [kit.lathe([(R, z), (R + 0.02, z + 0.01), (R + 0.02, z + 0.05), (R, z + 0.06)], seg=56, mat=m) for z in (Z + 0.75, Z + 1.5, Z + 2.25)] + [kit.box((0.03, 0.05, 2.25), ((R + 0.005) * math.cos(a), (R + 0.005) * math.sin(a), Z + 0.75), rot=(0, 0, math.degrees(a)), bevel=0.003, mat=m) for a in np.arange(0.2, 6.28, 6.283 / 8)]
    walk = Z + 0.62; out.append(kit.lathe([(R, walk), (R + 0.62, walk), (R + 0.62, walk + 0.05), (R, walk + 0.05)], seg=48, mat=steel)); n = 20
    for q in range(n):
        a, b = q * 6.283 / n, (q + 1) * 6.283 / n; lost = q in (15, 16); f = lambda k, z: ((R + 0.58) * math.cos(k), (R + 0.58) * math.sin(k), walk + z)
        if not lost: out += [kit.pipe([f(a, 0), f(a, 1.0)], 0.018, steel)] + [kit.pipe([f(a, z), f((a + b) / 2, z), f(b, z)], 0.014, steel) for z in (0.5, 1.0)]
        out.append(kit.pipe([(1.75 * math.cos(a), 1.75 * math.sin(a), Z + 0.12), f(a, 0)], 0.016, steel))
    top = f = None; k = (1, -1); a, b = legs[k]; d = Vector((0.16, 0.16, 0)); g = lambda z, s: tuple(a.lerp(b, z / Z) + Vector((0.13, -0.05, 0)) + d * s); out += [kit.pipe([g(0.5, s), g(Z + 0.5, s)], 0.016, steel) for s in (-1, 1)] + [kit.pipe([g(z, -1), g(z, 1)], 0.010, steel) for z in np.arange(0.8, Z + 0.5, 0.3)]
    red = kit.paint("red", rgb("#ff4a30"), glow=1); out += [kit.cyl(0.035, 0.42, (0, 0, Z + 4.05), mat=steel), kit.lathe([(0.08, Z + 4.45), (0.09, Z + 4.5), (0.08, Z + 4.62), (0.02, Z + 4.67)], seg=16, mat=red)]
    big = kit.paint("number", rgb("#4a5557")); kit.weather(big, rust=0.4, grime=0.3, fade=0.6); word = text("7", 1.5, (0, 0, 0), (0, 0, 0), big, 0.004); word = kit._done(word, (0, 0, 0), (90, 0, 0), None, None)
    for v in word.data.vertices: q = v.co.x / R - math.pi / 4; v.co = Vector(((R + 0.012) * math.sin(q + math.pi / 2), -(R + 0.012) * math.cos(q + math.pi / 2), v.co.z + Z + 1.25))
    out.append(word)
    for q in range(60): a = list(legs.values())[int(r.integers(0, 4))][0]; g2 = r.uniform(0.15, 0.6); out.append(blades(int(r.integers(12, 44)), (a.x + r.normal(0, 0.28), a.y + r.normal(0, 0.28)), 0.09, (g2 * 0.5, g2), (0.005, 0.009), (0.3, 1.8), 0.45, seed=q + 5000, heads=0.1))
    return out


def pool():
    """Sunk into the ground: a plane that hides what is under it leaves only the opening."""
    r = np.random.default_rng(61); w, d = 4.0, 8.0; hold = bpy.data.materials.new("hold"); hold.use_nodes = True; t = hold.node_tree; t.nodes.clear(); a, b = t.nodes.new("ShaderNodeHoldout"), t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(a.outputs[0], b.inputs[0]); hold["gb"] = 1
    W, D = w / 2 - 0.3, d / 2 - 0.3; E = 3.2; v = [(-W, -D, 0), (W, -D, 0), (W, D, 0), (-W, D, 0), (-W - E, -D - E, 0), (W + E, -D - E, 0), (W + E, D + E, 0), (-W - E, D + E, 0)]; out = [kit._mesh("hold", v, [(4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)], hold)]
    depth = lambda y: 0.95 + 0.75 / (1 + math.exp(-(-y - 0.2) * 2.2)); tile = skin("long_white_tiles", (0.62, 0.74, 0.74), 0.8, grime=0.45, moss=0.15, streaks=0.35); floor = skin("long_white_tiles", (0.62, 0.74, 0.74), 0.8, grime=0.6, mud=0.4, moss=0.15); cop = skin("grey_plaster_02", (1.75, 1.78, 1.8), 1.2, sat=0.35, grime=0.18, streaks=0.1)
    out += [kit.grid(lambda u, q: (-W, -D + 2 * D * u, -depth(-D + 2 * D * u) * (1 - q)), 60, 16, 0, tile), kit.grid(lambda u, q: (-W + 2 * W * u, D, -depth(D) * (1 - q)), 30, 16, 0, tile), kit.grid(lambda u, q: (W, D - 2 * D * u, -depth(D - 2 * D * u) * (1 - q)), 60, 16, 0, tile), kit.grid(lambda u, q: (W - 2 * W * u, -D, -depth(-D) * (1 - q)), 30, 16, 0, tile), kit.grid(lambda u, q: (-W + 2 * W * u, -D + 2 * D * q, -depth(-D + 2 * D * q) + 0.01 * kit.noise3(u * 4, q * 9)), 40, 80, 0, floor)]
    mud = skin("brown_mud_leaves_01", (0.62, 0.58, 0.5), 0.7, grime=0.4); q = sheet(lambda u, v: 0.5 + grain(u, v, 0.8, 8, 4) * 0.5 - np.clip((v - 3.4) / 2.0, -0.3, 2), 2 * W, 2 * D, 0.06, mud, 0.0, lambda u, v: (-W + u, -D + v, np.array([-depth(k) for k in np.ravel(-D + v)]).reshape(np.shape(v)) + 0.05 + 0.03 * grain(u, v, 1.5, 9))); out.append(q)
    C = [(s * (w / 2 - 0.15), y) for s in (-1, 1) for y in np.arange(-d / 2 + 0.25, d / 2, 0.5)] + [(x, s * (d / 2 - 0.15)) for s in (-1, 1) for x in np.arange(-w / 2 + 0.55, w / 2 - 0.4, 0.5)]; keep = [c for c in C if r.random() > 0.06]; out.append(boxes([(x, y, 0.03 + r.normal(0, 0.004)) for x, y in keep], [(0.32, 0.485, 0.07) if abs(x) > w / 2 - 0.2 else (0.485, 0.32, 0.07) for x, y in keep], shades(r, len(keep), ["#a0998a", "#8f8878", "#ada697"], 0.1), toned(base=cop), turn_m(r.normal(0, 0.015, len(keep)), r.normal(0, 0.015, len(keep)), r.normal(0, 0.015, len(keep)))))
    steel = kit.paint("steel", rgb("#8f9490"), metal=1); kit.weather(steel, rust=0.35, grime=0.3); out += [kit.pipe([(-W - 0.35, y, 0.05), (-W - 0.3, y, 0.7), (-W + 0.05, y, 0.72), (-W + 0.1, y, 0.0), (-W + 0.1, y, -0.95)], 0.02, steel) for y in (1.9, 2.4)] + [kit.pipe([(-W + 0.1, 1.9, z), (-W + 0.1, 2.4, z)], 0.016, steel) for z in (-0.25, -0.55, -0.85)]
    chair = ph("plastic_monobloc_chair_01", 0.85, 0, sat=0.3, grime=0.6); chair.data.transform(Matrix.Translation((0.1, -1.7, -1.62)) @ Matrix.Rotation(0.6, 4, "Z") @ Matrix.Rotation(1.45, 4, "X")); out.append(chair); chair2 = kit.ph_model("plastic_monobloc_chair_01"); kit.place(chair2, rot=(0, 0, 35), height=0.85); tame(chair2, 0.3, 0.85); kit.weather(chair2, grime=0.6, dust=0.3); chair2.data.transform(Matrix.Translation((-0.5, 0.6, -1.2))); out.append(chair2)
    can = ph("metal_trash_can", 0.75, 0, rust=0.4); can.data.transform(Matrix.Translation((-0.9, -2.7, -1.45)) @ Matrix.Rotation(1.5, 4, "Y") @ Matrix.Rotation(0.4, 4, "X")); out.append(can); tufts = []
    for q in range(26): y = r.uniform(-D + 0.2, 1.0); g = r.uniform(0.15, 0.5); o = blades(int(r.integers(12, 40)), (r.uniform(-W + 0.15, W - 0.3), y), 0.08, (g * 0.5, g), (0.005, 0.009), (0.3, 1.6), 0.4, seed=q + 6100, palette=["#7f7b58", "#8c845f", "#6b6846", "#9c9170"]); o.location.z = -depth(y) + 0.05; tufts.append(o)
    for q in range(40): s = r.random() < 0.6; p = (w / 2 + 0.05, r.uniform(-d / 2, d / 2)) if s else (r.uniform(-w / 2, w / 2), -d / 2 - 0.05); g = r.uniform(0.12, 0.4); tufts.append(blades(int(r.integers(10, 34)), p, 0.06, (g * 0.5, g), (0.005, 0.009), (0.3, 1.8), 0.5, seed=q + 6200, seg=5))
    return out + tufts


def trampoline():
    r = np.random.default_rng(71); steel = iron("#7f8683", rust=0.6); mat = kit.paint("mat", rgb("#3c3d3e")); kit.weather(mat, dust=0.55, grime=0.2); pad = kit.paint("pad", rgb("#5f7480")); kit.weather(pad, grime=0.45, dust=0.35, fade=0.6); R, h = 1.75, 0.82; tau = 2 * math.pi; ring = lambda rr, z: [(rr * math.cos(a), rr * math.sin(a), z + 0.02 * math.sin(a * 2 + 1)) for a in np.linspace(0, tau, 49)]
    out = [kit.pipe(ring(R, h), 0.025, steel, smooth=False)]
    for q in range(6): a = q * tau / 6 + 0.26; b = a + 0.42; f = lambda k, z, rr=R: (rr * math.cos(k), rr * math.sin(k), z); out.append(kit.pipe([f(a, h), f(a, 0.12), f(a + 0.05, 0.03), f(b - 0.05, 0.03), f(b, 0.12), f(b, h)], 0.022, steel))
    n = 78; hole = lambda u, v: 1.0 - 1.0 * (np.hypot(u - 2.1, v - 1.2) < 0.0) + 0 * u
    disc = lambda u, v: np.minimum(1.42 - np.hypot(u - 1.5, v - 1.5), (np.hypot((u - 1.95) * 1.0, (v - 1.15) * 1.5) - 0.42 + grain(u, v, 1.6, 6, 3) * 0.28) * 0.7); sag = lambda u, v: h - 0.05 - 0.13 * np.clip(1 - (np.hypot(u - 1.5, v - 1.5) / 1.42) ** 2, 0, 1) - 0.4 * np.clip(1 - np.hypot(u - 1.95, v - 1.15) / 0.85, 0, 1) ** 1.5; out.append(sheet(disc, 3.0, 3.0, 0.03, mat, 0.006, lambda u, v: (u - 1.5, v - 1.5, sag(u, v) + 0.01 * grain(u, v, 3, 2))))
    out += [kit.pipe([(1.44 * math.cos(a), 1.44 * math.sin(a), h - 0.04), (R * math.cos(a), R * math.sin(a), h)], 0.008, steel, False) for a in np.linspace(0, tau, 73)[:-1] if r.random() > 0.1]
    for a0, a1, fall in ((0.2, 1.5, 0), (2.0, 3.9, 0), (4.3, 5.2, 0.35)): L = (a1 - a0) * 1.6; out.append(sheet(lambda u, v, L=L: np.minimum(np.minimum(u, L - u), 1) * 0.5 + 0.12 + grain(u, v, 2, 5) * 0.15, L, 0.36, 0.03, pad, 0.02, lambda u, v, L=L, fall=fall, a0=a0: ((1.42 + v) * np.cos(a0 + u / 1.6), (1.42 + v) * np.sin(a0 + u / 1.6), h + 0.03 + 0.012 * grain(u, v, 4, 3) - fall * np.clip(v / 0.36, 0, 1) ** 2 * (u / L))))
    return out + [q for k in range(20) for q in [blades(int(r.integers(14, 44)), (r.uniform(-1.6, 1.6), r.uniform(-1.6, 1.6)), 0.1, (0.15, 0.5), (0.005, 0.009), (0.3, 1.7), 0.4, seed=7100 + k)]]


def nameless(o):
    """Flattens and repaints the side of the bonnet, where the scan carries the name of its maker."""
    me = o.data; n = len(me.vertices); co, no = np.empty(n * 3, "f"), np.empty(n * 3, "f"); me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", no); co, no = co.reshape(-1, 3), no.reshape(-1, 3); x, y, z = co.T
    on = (x > 0.28) & (x < 1.22) & (z > 1.16) & (z < 1.42) & (no[:, 1] < -0.3) & (y < -0.02) & (y > -0.5); base = lambda a, b: np.c_[np.ones(len(a)), a, b, a * b, b * b, a * a]; k, *_ = np.linalg.lstsq(base(x[on], z[on]), y[on], rcond=None); co[on, 1] = base(x[on], z[on]) @ k; me.vertices.foreach_set("co", co.ravel()); me.update(); print("nameless", int(on.sum()))
    for m in {s.material for s in o.material_slots if s.material}:
        p, t = kit.principled(m), kit.Tree(m); at = t.node("TexCoord", 3); X, Y, Z = (t.xyz(at, q) for q in range(3)); band = lambda v, a, b: t.mul(t.ramp(v, a, a + 0.04), t.ramp(v, b, b - 0.03)); hit = t.mul(t.mul(band(X, 0.30, 1.20), band(Z, 1.17, 1.40)), t.mul(band(Y, -0.5, -0.02), t.ramp(t.xyz(t.node("NewGeometry", 1), 1), -0.2, -0.45)))
        t.put(p.inputs["Base Color"], t.mix(hit, t.source(p.inputs["Base Color"]), t.mix(t.ramp(t.noise(at, 22.0, 5.0), 0.35, 0.65), (*rgb("#4b6456")[:3], 1), (*rgb("#6c7a6a")[:3], 1))))


def tractor():
    r = np.random.default_rng(81); o = owned(TRACTOR, None, 0, sat=0.55, val=0.95, faces=220000, rust=0.3, grime=0.35, mud=0.45, dust=0.35); d = o.dimensions
    if d.y > d.x: o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z"))
    kit.place(o, scale=3.5 / max(d.x, d.y)); cut(o, 0.06); nameless(o); return [o] + weeds_round(r, 2.6, 1.3, 30, 0.6) + [q for k in range(12) for q in [blades(40, (r.uniform(-1.4, 1.4), r.uniform(-0.8, 0.6)), 0.12, (0.25, 0.7), seed=8100 + k, heads=0.2)]]


def pivot_arm(seed):
    """One span of a field sprinkler on two wheeled towers."""
    r = np.random.default_rng(seed); steel = skin("rusty_metal_02", (0.72, 0.74, 0.75), 0.6, grime=0.25); thick = iron("#8a918e", rust=0.45); rubber = kit.paint("rubber", rgb("#2f2d2b")); kit.weather(rubber, mud=0.7, dust=0.4); out = []; H = 3.0; x = np.linspace(-6.2, 6.2, 13); arch = lambda u: H + 0.42 * (1 - (u / 6.2) ** 2)
    out.append(kit.pipe([(u, 0, arch(u)) for u in x], 0.085, thick, seg=8)); low = [[(u, s * 0.62, arch(u) - 0.75) for u in np.linspace(-4.6, 4.6, 9)] for s in (-1, 1)]; out += [kit.pipe(q, 0.018, steel) for q in low]
    for i, u in enumerate(np.linspace(-4.6, 4.6, 9)):
        out += [kit.pipe([(u, 0, arch(u)), (u, s * 0.62, arch(u) - 0.75)], 0.022, steel) for s in (-1, 1)] + [kit.pipe([(u, -0.62, arch(u) - 0.75), (u, 0.62, arch(u) - 0.75)], 0.018, steel)]
        if i < 8: u2 = u + 1.15; out += [kit.pipe([(u + 0.58, 0, arch(u + 0.58)), (k, s * 0.62, arch(k) - 0.75)], 0.014, steel) for s in (-1, 1) for k in (u, u2)]
    for s in (-1, 1): out += [kit.pipe([(k * 5.5, 0, arch(5.5)), (k * 4.6, s * 0.62, arch(4.6) - 0.75)], 0.02, steel) for k in (-1, 1)]
    for k in (-1, 1):
        X = k * 5.5; out += [kit.pipe([(X, 0, arch(5.5) - 0.05), (X, s * 1.35, 0.62)], 0.045, thick) for s in (-1, 1)] + [kit.box((0.14, 3.0, 0.14), (X, 0, 0.55), mat=thick), kit.pipe([(X, -0.7, 1.7), (X, 0.7, 1.7)], 0.03, steel), kit.box((0.3, 0.4, 0.3), (X, 0.1, 0.68), mat=thick)]
        for s in (-1, 1):
            tyre = kit.lathe([(0.30, -0.12), (0.46, -0.15), (0.56, -0.12), (0.585, 0), (0.56, 0.12), (0.46, 0.15), (0.30, 0.12)], seg=36, mat=rubber); lugs = [kit.box((0.05, 0.26, 0.05), (0.565 * math.cos(a), 0, 0.565 * math.sin(a) - 0.025), rot=(0, -math.degrees(a), 18), bevel=0.01, mat=rubber) for a in np.arange(0, 6.28, 0.3)]; tyre.data.transform(Matrix.Rotation(math.pi / 2, 4, "X")); hub = kit.cyl(0.31, 0.1, (0, 0.05, 0), (90, 0, 0), mat=thick)
            for o in [tyre, hub, *lugs]: o.data.transform(Matrix.Translation((X + 0.2, s * 1.3, 0.54)) @ Matrix.Rotation(math.pi / 2, 4, "Z")); out.append(o)
    for u in np.linspace(-5.2, 5.2, 9):
        if r.random() < 0.2: continue
        L = r.uniform(1.0, 1.8); lean = r.normal(0, 0.06); out += [kit.pipe([(u, 0, arch(u) + 0.08), (u + 0.08, -0.1, arch(u) + 0.14), (u + 0.12, -0.14, arch(u) - 0.1), (u + 0.12 + lean, -0.14, arch(u) - L)], 0.012, rubber), kit.cyl(0.035, 0.07, (u + 0.12 + lean, -0.14, arch(u) - L - 0.06), mat=thick)]
    out.append(kit.cable((-5.5, 0.1, arch(5.5) - 0.2), (-2.0, 0.05, arch(2) - 0.12), 0.25, 0.012, rubber)); return out + [blades(int(r.integers(16, 50)), (k * 5.5 + r.normal(0, 0.3), r.uniform(-1.6, 1.6)), 0.1, (0.15, 0.6), (0.005, 0.009), (0.3, 1.8), 0.45, seed=seed * 100 + q, heads=0.1) for q in range(24) for k in ((-1, 1)[q % 2],)]


def places():
    kit.reset(samples=28); s = kit.Sheet("art/props/verge_places", quality=84); put(s, "garage", garage); put(s, "shed_1", lambda: shed(1)); put(s, "shed_2", lambda: shed(2)); put(s, "greenhouse", greenhouse); put(s, "gas_station", gas_station); put(s, "silo", silo); put(s, "water_tower", water_tower); put(s, "trampoline", trampoline); put(s, "tractor", tractor)
    put(s, "pivot_arm_1", lambda: pivot_arm(1)); put(s, "pivot_arm_2", lambda: pivot_arm(2), 90); kit.reset(samples=28, ground=False); put(s, "pool_empty", pool); s.save()



# ---------------------------------------------------------------- small things

OLD = ["#e6dece", "#cfc7b8", "#f2ebdd", "#bdb5a6", "#dcd3c2"]


def fence_wood(i):
    r = np.random.default_rng(i * 9); look = Look(); mat = look.stud; C, S, K, T, out = [], [], [], [], []; broken = i in (3, 4); bare = 0.14 if i > 6 else 0.05; gap = (-0.5, 1.5); lean = r.normal(0, 0.05)
    for x in (-1.95, 0.0, 1.95) if not broken else (-1.95, -0.55, 1.95): C.append((x, 0.05, 0.92)); S.append((0.1, 0.1, 1.84)); K.append(1); T.append((r.normal(0, 0.03), r.normal(0, 0.03), 0))
    runs = [(-1.98, 1.98)] if not broken else [(-1.98, -0.42), (1.6, 1.98)]
    for a, b in runs:
        for z in (0.45, 1.45): C.append(((a + b) / 2, 0.0, z)); S.append((b - a, 0.05, 0.09)); K.append(1); T.append((0, r.normal(0, 0.012), 0))
        for x in np.arange(a + 0.07, b, 0.147):
            if r.random() < (bare if not broken else 0.14): continue
            h = r.normal(1.76, 0.025) * (1 if r.random() > (0.06 if not broken else 0.2) else r.uniform(0.35, 0.75)); tilt = r.normal(0, 0.012) if r.random() > 0.08 else r.normal(0, 0.1); C.append((x, -0.036, h / 2 + 0.03)); S.append((0.136, 0.02, h)); K.append(1); T.append((r.normal(lean * 0.3, 0.012), tilt, 0))
    if broken:
        for q in range(6): C.append((r.uniform(-0.6, 1.5), r.uniform(-0.75, 0.25), 0.03 + 0.02 * q)); S.append((0.136, 0.02, r.uniform(0.9, 1.75))); K.append(1); T.append((math.pi / 2 + r.normal(0, 0.05), 0, r.uniform(0, 3.1)))
        C.append((0.4, -0.25, 0.25)); S.append((1.9, 0.05, 0.09)); K.append(1); T.append((0, 0.2, -0.25))
    T = np.array(T); out.append(boxes(C, S, shades(r, len(C), OLD, 0.14), mat, turn_m(T[:, 0], T[:, 1], T[:, 2])))
    for q in range(34): x = r.uniform(-2, 2); g = r.uniform(0.15, 0.7); out.append(blades(int(r.integers(12, 50)), (x, r.choice([-0.12, 0.14]) + r.normal(0, 0.06)), 0.08, (g * 0.5, g), (0.005, 0.009), (0.3, 1.8), 0.4, seed=i * 200 + q, heads=0.15))
    return out


def fence_wire(i):
    r = np.random.default_rng(i * 11); broken = i in (3, 4); steel = skin("rusty_metal_02", (0.8, 0.82, 0.82), 1.0, grime=0.2); wire = toned(ao=0.4); out = []; H = 1.62; posts = (-1.95, 0, 1.95) if not broken else (-1.95, -0.52, 1.95); out += [kit.pipe([(x, 0, 0), (x + r.normal(0, 0.03), r.normal(0, 0.03), H + 0.1)], 0.03, steel, False) for x in posts] + [kit.ball(0.042, (x, 0, H + 0.12), mat=steel) for x in posts]
    if not broken: out.append(kit.cable((-1.95, 0, H), (1.95, 0, H), 0.03, 0.019, steel))
    else: out += [kit.pipe([(-1.95, 0, H), (-0.52, 0, H - 0.02), (-0.2, -0.1, H - 0.25), (0.05, -0.2, H - 0.7)], 0.019, steel)]
    runs = [(-1.95, 1.95)] if not broken else [(-1.95, -0.2)]; lines = []; m = 0.062
    for a, b in runs:
        sagz = lambda x: 0.05 * math.sin(x * 2.1 + i) - (0.0 if not broken else 0.9 * max(0, (x + 0.75) / 0.55) ** 2); bulge = lambda x, z: 0.05 * math.sin(x * 1.7 + i) * math.sin(z * 2) - (0 if not broken else 0.35 * max(0, (x + 0.75) / 0.55) ** 2)
        for k in np.arange(-H, b - a, m):
            for s in (1, -1):
                pts = []
                for z in np.linspace(0.04, H, 14):
                    x = a + k + z if s > 0 else b - k - z
                    if a <= x <= b: pts.append(np.array([x, bulge(x, z) + 0.004 * s, max(0.02, z + sagz(x) * z / H)]))
                if len(pts) > 1: lines.append((pts, [0.0032] * len(pts)))
    out.append(nat.tubes(lines, wire, "#8f938e", "#8f938e")); lines = []
    if broken:
        for k in np.arange(0, 1.5, m):
            for s in (1, -1): f = lambda u, v: np.array([-0.2 + 0.85 * v + 0.1 * math.sin(u * 5), -0.25 - 0.9 * u, 0.05 + 0.18 * math.sin(v * 3.14) ** 2 * (1 - 0.5 * u) + 0.05 * math.sin(u * 7 + v * 3)]); lines.append(([f(np.clip(k + s * t * 0.7 - 0.3, 0, 1), t) for t in np.linspace(0, 1, 10) if 0 <= k + s * t * 0.7 - 0.3 <= 1], None))
        lines = [(p, [0.0032] * len(p)) for p, _ in lines if len(p) > 1]; out.append(nat.tubes(lines, wire, "#857a68", "#857a68"))
    for q in range(3): out.append(kit.pipe([(x, 0.02 * math.sin(x * 9 + q), H + 0.13 + 0.0 * q + 0.02 * math.sin(x * 3 + q)) for x in np.linspace(-1.95, 1.95 if not broken else -0.52, 12)], 0.004, steel)) if q < 1 else None
    if i in (3, 4, 7, 8):
        x0 = (-1.4, -1.5, 0.55, -0.7)[(3, 4, 7, 8).index(i)]; rag = kit.paint("bag", rgb("#a5a59c")); kit.weather(rag, grime=0.35); z = sheet(lambda u, v: 0.3 + grain(u, v, 5, i) * 0.5 - np.abs(u - 0.15) * 1.2, 0.32, 0.45, 0.03, rag, 0.0, lambda u, v: (x0 + u + 0.05 * np.sin(v * 9), -0.03 - 0.06 * np.abs(np.sin(u * 14 + v * 6)), (0.7 if i < 7 else 0.35) + v)); out += [z] if z else []
    if i in (5, 6):  # a climber that died on the wire
        vine, P = [], []
        for q in range(26):
            p = np.array([r.uniform(-1.9, 1.9), -0.03, 0.0]); a = math.pi / 2 + r.normal(0, 0.4); pts = [p]
            for k in range(int(r.integers(14, 40))): a += r.normal(0, 0.3) - 0.12 * (a - math.pi / 2) * (p[2] < H - 0.15); p = p + np.array([math.cos(a), 0, math.sin(a)]) * 0.06; p = np.array([np.clip(p[0], -1.95, 1.95), -0.045 - 0.03 * math.sin(k * 1.3 + q), min(p[2], H + 0.06)]); pts.append(p)
            vine.append((pts, list(np.linspace(0.008, 0.0035, len(pts))))); P += [w + r.normal(0, 0.035, 3) for w in pts[4:] for _ in range(2) if r.random() < 0.62]
        out += [nat.tubes(vine, toned(ao=0.6), "#7d6e59"), nat.leaves(np.array(P), r.normal(0, 0.5, (len(P), 3)) + [0, -0.4, -0.7], (0.04, 0.075), ["#7a6a4e", "#8f8064", "#665a45", "#9a8f78"], i, slim=0.8, curl=0.9)]
    for q in range(40): g = r.uniform(0.2, 0.8); x = r.uniform(-2, 2); out.append(blades(int(r.integers(10, 44)), (x, r.normal(0, 0.1)), 0.08, (g * 0.5, g), (0.005, 0.009), (0.3, 1.6), 0.4, seed=i * 300 + q, heads=0.2))
    return [o for o in out if o]


def fence_picket(i):
    r = np.random.default_rng(i * 15); look = Look(); broken = i > 2; C, S, T, K, V = [], [], [], [], []; white = ["#c9c5b9", "#bdb8ab", "#d2cec3", "#b1ab9d", "#a09478"]; paint = toned(ao=0.8); kit.weather(paint, grime=0.16, streaks=0.1, wear=0.4); runs = [(-2, 2)] if not broken else [(-2, -0.45), (1.55, 2)]; caps = []
    for x in (-1.95, 0, 1.95) if not broken else (-1.95, -0.5, 1.95): C.append((x, 0.05, 0.5)); S.append((0.09, 0.09, 1.0)); T.append((r.normal(0, 0.03), r.normal(0, 0.03), 0))
    for a, b in runs:
        for z in (0.28, 0.72): C.append(((a + b) / 2, 0, z)); S.append((b - a, 0.035, 0.08)); T.append((0, r.normal(0, 0.01), 0))
        for x in np.arange(a + 0.06, b, 0.135):
            if r.random() < (0.07 if not broken else 0.2): continue
            t = r.normal(0, 0.02) if r.random() > 0.12 else r.normal(0, 0.14); C.append((x, -0.03, 0.47)); S.append((0.078, 0.018, 0.82)); T.append((r.normal(0, 0.012), t, 0)); C.append((x + math.sin(t) * 0.415, -0.03, 0.47 + 0.415)); S.append((0.055, 0.018, 0.055)); T.append((0, t + math.pi / 4, 0))
    if broken:
        for q in range(7): C.append((r.uniform(-0.5, 1.5), r.uniform(-0.6, 0.2), 0.03 + 0.012 * q)); S.append((0.078, 0.018, 0.82)); T.append((math.pi / 2, 0, r.uniform(0, 3.1)))
        C.append((0.5, -0.2, 0.06)); S.append((1.9, 0.035, 0.08)); T.append((0, 0.03, 0.2))
    T = np.array(T); out = [boxes(C, S, shades(r, len(C), white, 0.08), paint, turn_m(T[:, 0], T[:, 1], T[:, 2]))]
    return out + [blades(int(r.integers(12, 44)), (r.uniform(-2, 2), r.choice([-0.1, 0.12]) + r.normal(0, 0.05)), 0.08, ((g := r.uniform(0.15, 0.55)) * 0.5, g), (0.005, 0.009), (0.3, 1.8), 0.4, seed=i * 400 + q, heads=0.1) for q in range(34)]


def mailbox():
    r = np.random.default_rng(5); look = Look(); m = kit.paint("tin", rgb("#7f8783"), metal=0.6); kit.weather(m, rust=0.4, streaks=0.3, grime=0.35, wear=0.3); post = beam(r, (0, 0, 0), (0.09, -0.03, 1.08), look.stud, (0.1, 0.1), "#75695a", False); arc = [(0.105 * math.cos(a), 0.12 + 0.105 * math.sin(a)) for a in np.linspace(0, math.pi, 12)] + [(-0.105, 0), (0.105, 0)]; box = kit.prism(arc, 0.5, mat=m); box.data.transform(Matrix.Rotation(math.pi / 2, 4, "X")); kit.dent(box, 0.015, 7, 3)
    door = kit.prism([(x * 0.98, y * 0.98) for x, y in arc], 0.01, mat=m); door.data.transform(Matrix.Translation((0, -0.255, 0.0)) @ Matrix.Rotation(math.radians(150), 4, "X")); hole = kit.prism([(x * 0.86, y * 0.86) for x, y in arc], 0.01, mat=kit.paint("in", rgb("#23211e"), vary=0)); hole.data.transform(Matrix.Translation((0, -0.248, 0.008)) @ Matrix.Rotation(math.pi / 2, 4, "X")); box.data.transform(Matrix.Translation((0, 0.25, 0))); flag = kit.box((0.014, 0.05, 0.2), (0.115, -0.05, 0.1), rot=(-50, 0, 0), mat=kit.paint("flag", rgb("#8a3b2c")))
    paper = boxes([(0.02, -0.27, 0.06), (-0.02, -0.24, 0.08), (0.12, -0.42, -1.05), (-0.1, -0.5, -1.06)], [(0.1, 0.2, 0.004)] * 4, [rgb("#a8a294")] * 4, toned(), turn_m([0.3, 0.1, 0, 0], 0, [0.1, -0.2, 0.7, 2.0])); top = [box, door, hole, flag, paper]
    for o in top: o.matrix_world = Matrix.Translation((0.09, -0.03, 1.08)) @ Matrix.Rotation(0.09, 4, "Y") @ Matrix.Rotation(0.25, 4, "Z")
    return [post, *top] + [blades(40, (r.normal(0, 0.06), r.normal(0, 0.06)), 0.08, (0.15, 0.5), seed=q + 60, heads=0.2) for q in range(4)]


def netted(o, off, keep, mat):
    """A skin over a model, `off` outside of it, where `keep(x, y, z)` holds."""
    n = kit.copy(o); me = n.data; bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    for w in bm.verts: w.co += w.normal * off
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(*f.calc_center_median())], context="FACES"); bm.to_mesh(me); bm.free(); me.materials.clear(); me.materials.append(mat); return n


HAY = ["#b0a898", "#9a9284", "#c2baac", "#817a6d", "#d0c9bc", "#6b655a"]


def bale(w, d, h, seed, axis=2, edge=5.0, n=30000, slump=0.12, wild=0.35, palette=HAY):
    """A bale of old hay on the ground: its body and the stalks on it. It is wound around `axis`; with None it is square."""
    r = np.random.default_rng(seed); nu, nv = 520, 400; a, e = np.meshgrid(np.arange(nu) * 2 * math.pi / nu, np.linspace(-math.pi / 2 + 0.01, math.pi / 2 - 0.01, nv + 1)); P = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], -1); half = np.array([w, d, h]) / 2; q = np.abs(P) / half
    if axis is not None: q = np.stack([q[..., axis], np.hypot(*(q[..., k] for k in range(3) if k != axis))], -1)
    P = P / ((q ** edge).sum(-1) ** (1 / edge))[..., None]; x, y, z = P[..., 0], P[..., 1], P[..., 2] + h / 2; lump = lambda k, s: grain(x + z * 0.8, y - z * 0.7, k, seed * 11 + s)
    P = P * (1 + slump * lump(1.5, 0) + 0.05 * lump(5, 1) + 0.02 * lump(16, 4))[..., None]; P[..., :2] *= (1 + slump * (0.5 - 2.2 * z / h))[..., None]; P[..., 2] = np.maximum(0, (P[..., 2] + h / 2) * (1 - slump * 0.8 * np.clip(lump(0.9, 2), 0, 1)))
    N = np.cross(np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0)); area = np.linalg.norm(N, axis=-1); N /= np.maximum(area, 1e-12)[..., None]
    i = np.arange(nv)[:, None] * nu + np.arange(nu); j = np.arange(nv)[:, None] * nu + np.roll(np.arange(nu), -1); wet = np.clip(0.3 + P[..., 2] / h * 1.4, 0, 1) * (0.27 + 0.36 * np.clip(N[..., 2], 0, 1)) * (1 + 0.5 * lump(2.0, 3))
    V, M, wet = P.reshape(-1, 3), N.reshape(-1, 3), wet.ravel(); body = nat.mesh("bale", V, np.stack([i, j, j + nu, i + nu], -1).reshape(-1, 4), np.array(rgb("#4a4337")) * wet[:, None], toned(ao=0.7), M)
    at = r.choice(len(V), n, p=area.ravel() / area.sum()); at = at[V[at, 2] > 0.02]; n = len(at); up = M[at]; along = np.cross(np.eye(3)[0 if axis is None else axis], up) + r.normal(0, wild, (n, 3)); along -= (along * up).sum(-1, keepdims=True) * up; along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-9); side = np.cross(up, along)
    s = np.linspace(-0.5, 0.5, 5)[None, :, None]; L = r.uniform(0.05, 0.24, (n, 1, 1)); off = np.abs(r.normal(0, 0.005, (n, 1, 1))) + 0.002; stick = (r.random((n, 1, 1)) < 0.03) * r.uniform(0.1, 0.35, (n, 1, 1))
    C = V[at][:, None] + r.normal(0, 0.003, (n, 1, 3)) + along[:, None] * s * L + side[:, None] * (s ** 2 - 0.1) * L * r.normal(0, 0.5, (n, 1, 1)) + up[:, None] * (off - (s * L) ** 2 * 0.7 + np.maximum(0, s) * L * stick * 2)
    C[..., 2] = np.maximum(C[..., 2], 0.003); wide = side[:, None] * r.uniform(0.002, 0.005, (n, 1, 1)); W = np.stack([C - wide, C + wide], 2).reshape(-1, 3); k = np.arange(n * 10).reshape(n, 5, 2); F = np.stack([k[:, :-1, 0], k[:, 1:, 0], k[:, 1:, 1], k[:, :-1, 1]], -1).reshape(-1, 4)
    return body, nat.mesh("stalks", W, F, np.repeat(shades(r, n, palette, 0.25) * wet[at][:, None], 10, 0), toned(ao=0.5), np.repeat(up + r.normal(0, 0.25, (n, 3)), 10, 0))


def hay(i):
    r = np.random.default_rng(i * 17); body, stalks = bale(1.5, 1.5, 1.3, 12, edge=3.2, slump=0.09) if i == 1 else bale(1.86, 1.34, 0.74, 14, 0, 3.4, slump=0.07)
    net = dirty("net", "#728c80", grime=0.2, dust=0.1); top = 1.35 if i == 1 else 0.8
    def held(x, y, z): a, b = (x - y) * 0.8, z + (x + y) * 0.45; return z > top * 0.16 and min((a + b) / 0.085 % 1, (a - b) / 0.085 % 1) < 0.26 and math.sin(x * 2.3 + i) * 0.4 + 1.25 * kit.noise3(x * 1.9, y * 1.9 + i * 3, z * 1.7) + 0.35 * kit.noise3(x * 9, y * 9, z * 9) + (0.35 - z / top) * 0.35 > 0.1
    out = [body, stalks, netted(body, 0.032, held, net)]
    return out + [blades(int(r.integers(16, 60)), (0.95 * math.cos(a) * (0.75 if i == 1 else 1.0), 0.75 * math.sin(a)), 0.16, (0.06, 0.22), (0.004, 0.007), (0.8, 2.6), 0.9, ["#8d887a", "#6f6b5e", "#a19c8b"], seed=i * 70 + q, seg=4, root=0.2) for q, a in enumerate(np.linspace(-2.6, 1.0, 16))] + weeds_round(r, 1.3, 1.1, 12, 0.35)


def scarecrow():
    r = np.random.default_rng(6); look = Look(); cloth = kit.paint("coat", rgb("#5d6152")); kit.weather(cloth, grime=0.4, dust=0.25, mud=0.2, fade=0.8); sack = kit.paint("sack", rgb("#a3967b")); kit.weather(sack, grime=0.4); hat = kit.paint("felt", rgb("#5f574b")); kit.weather(hat, grime=0.4, dust=0.45, fade=0.7); out = [beam(r, (0, 0.03, 0), (0.05, 0.03, 1.8), look.stud, (0.07, 0.07), "#6f6353", False), beam(r, (-0.85, 0.03, 1.52), (0.88, 0.0, 1.62), look.stud, (0.05, 0.05), "#6f6353", False)]
    prof = lambda u, v: (lambda w, a: ((w * math.cos(a)) + 0.04, w * 0.62 * math.sin(a), 0.72 + 0.88 * v))(0.27 - 0.03 * v + 0.05 * (1 - v) ** 2 + 0.022 * math.sin(u * 44 + v * 4) * (1 - v) + (0.0 if v < 0.9 else -(v - 0.9) * 1.4), u * 5.6 + 5.2)
    body = kit.grid(prof, 90, 40, 0.008, cloth); hem = body.data
    for v in hem.vertices:
        if v.co.z < 0.9: v.co.z -= 0.16 * max(0, kit.noise3(v.co.x * 7, v.co.y * 7, 1)); v.co.y -= 0.02
    out.append(body)
    for s in (-1, 1): out.append(kit.grid(lambda u, v, s=s: (s * (0.2 + 0.56 * u) + 0.03, 0.02 + 0.085 * math.cos(v * 6.28) * (1 - 0.1 * u), 1.545 + 0.035 * s * u + 0.075 * math.sin(v * 6.28) - 0.02 - 0.13 * max(0, -math.sin(v * 6.28)) * (0.5 + 0.5 * math.sin(u * 17) ** 2) * u), 26, 28, 0.006, cloth)); out.append(blades(26, (0, 0), 0.03, (0.12, 0.24), (0.004, 0.007), (0.2, 1.6), 0.5, seed=s + 5, root=0.1)); out[-1].matrix_world = Matrix.Translation((s * 0.76 + 0.03, 0.02, 1.56 + 0.035 * s)) @ Matrix.Rotation(s * 1.75, 4, "Y")
    head = kit.ball(0.145, (0.05, 0.0, 1.83), (0.95, 0.95, 1.18), sack); kit.dent(head, 0.035, 8, 3); out += [head, kit.lathe([(0.10, 0), (0.115, 0.012), (0.10, 0.024)], (0.05, 0, 1.655), mat=look.dark), kit.lathe([(0.235, 0.0), (0.22, 0.012), (0.135, 0.02), (0.12, 0.14), (0.02, 0.165)], (0.05, 0.03, 1.945), (-14, 9, 0), seg=26, mat=hat)]
    out += [kit.ball(0.02, (0.05 + x, -0.13, 1.85), (1, 0.4, 1), look.dark) for x in (-0.05, 0.055)] + [boxes([(0.05, -0.165, 1.2), (0.05, -0.15, 1.35), (0.2, -0.14, 1.16)], [(0.03, 0.012, 0.03)] * 2 + [(0.13, 0.012, 0.13)], [rgb("#8d8877"), rgb("#8d8877"), rgb("#7a5a40")], toned())]
    return out + [blades(50, (0.02, -0.02), 0.12, (0.1, 0.3), seed=61), blades(40, (0.0, 0.0), 0.1, (0.25, 0.6), seed=62, heads=0.2)] + [blades(24, (r.normal(0, 0.3), r.normal(0, 0.25)), 0.1, (0.06, 0.14), (0.004, 0.007), (1, 2.6), 1.0, seed=63 + q, root=0.2) for q in range(4)]


def figure(i):
    """Another one of the congregation in the field: 2 in a long raincoat with a bottle for a head, 3 in a house dress with a headset, 4 no taller than a child."""
    r = np.random.default_rng(160 + i); look = Look(); k, tone, hem, arm, lean = [(1.03, "#4d5458", 0.48, -0.30, 0.03), (0.95, "#7a5a50", 0.52, -0.95, -0.05), (0.58, "#a08a4c", 0.62, 0.05, 0.07)][i - 2]; cloth = kit.paint(f"cloth{i}", rgb(tone)); kit.weather(cloth, grime=0.42, dust=0.25, mud=0.25, fade=0.8); wood = "#6f6353"; Z = 1.545
    out = [beam(r, (0, 0.03, 0), (0.03, 0.03, 1.8), look.stud, (0.07, 0.07), wood, False)]; dark = look.dark
    def coat(u, v):
        a = u * (5.7 if i != 3 else 6.283) + 5.0; flare = (1 - v) ** 1.6; w = 0.255 - 0.02 * v + (0.10 if i != 3 else 0.17) * flare + (0.02 + 0.035 * flare) * math.sin(u * (38 if i != 3 else 58) + v * 3) * (1 - v) ** 0.7; w -= 0.0 if v < 0.92 else (v - 0.92) * 1.7
        return (w * math.cos(a) + 0.03 + 0.10 * lean * (1 - v), w * 0.6 * math.sin(a), hem + (Z + 0.06 - hem) * v)
    body = kit.grid(coat, 110, 50, 0.008, cloth)
    for q in body.data.vertices:
        if q.co.z < hem + 0.22: q.co.z -= (0.13 if i != 4 else 0.05) * max(0, kit.noise3(q.co.x * 8 + i, q.co.y * 8, i))
    out.append(body)
    for s in (-1, 1):
        a = arm if s < 0 or i != 3 else -1.45; L = 0.6; d = np.array([math.cos(a) * s, 0.0, math.sin(a)]); up = np.array([-math.sin(a) * s, 0.0, math.cos(a)]); b = np.array([0.17 * s + 0.03, 0.0, Z - 0.02])
        def sleeve(u, v, d=d, up=up, b=b, s=s): c = 2 * math.pi * v; p = b + d * L * u + up * (0.078 * math.sin(c) - 0.09 * u * max(0, -math.sin(c)) * abs(math.cos(a)) * (0.6 + 0.4 * math.sin(u * 15) ** 2)); return (p[0], 0.02 + 0.075 * math.cos(c), p[2] + 0.01 * math.sin(u * 23 + v * 6))
        out.append(kit.grid(sleeve, 28, 28, 0.006, cloth)); e = b + d * (L + 0.16); out.append(beam(r, tuple(b), tuple(e), look.stud, (0.045, 0.045), wood, False))
        glove = dirty(f"glove{i}{s}", ["#5d5141", "#8f8a7c", "#8a3f33"][i - 2]); out += [kit.ball(0.05, tuple(b + d * (L + 0.09)), (0.9, 0.6, 1.1), glove)] + [kit.pipe([tuple(b + d * (L + 0.1) + [0.018 * (f - 1.5) * abs(d[2]), 0, 0.018 * (f - 1.5) * abs(d[0])]), tuple(b + d * (L + 0.19) + [0.026 * (f - 1.5) * abs(d[2]), -0.01, 0.026 * (f - 1.5) * abs(d[0]) - 0.02])], 0.0105, glove) for f in range(4)]
    top = Z + 0.08
    if i == 2:
        jug = ph("plastic_bottle_gallon", 0.34, 0, sat=0.4, val=1.05, grime=0.5, dust=0.3); jug.data.transform(Matrix.Translation((0.04, -0.01, top - 0.02)) @ Matrix.Rotation(0.12, 4, "Y")); hood = lambda u, v: (0.04 + (0.165 - 0.05 * v ** 3) * math.cos(0.35 + u * 5.6 - 1.2), 0.035 + 0.155 * (1 - 0.55 * v ** 3) * math.sin(0.35 + u * 5.6 - 1.2) + 0.03 * v, top - 0.05 + 0.40 * v - 0.03 * v ** 4); out += [jug, kit.grid(hood, 40, 20, 0.007, cloth)]
    else:
        sack = dirty(f"sack{i}", ["", "#9d8f86", "#a89a7c"][i - 2]); size = 0.135 if i == 3 else 0.17; head = kit.ball(size, (0.05, 0.0, top + size * 1.15), (0.95, 0.95, 1.15), sack); kit.dent(head, 0.03, 8, i); out += [head, kit.lathe([(0.09, 0), (0.105, 0.012), (0.09, 0.024)], (0.05, 0, top + 0.005), mat=dark)]
        if i == 3:
            scarf = dirty("scarf", "#6d7480"); out += [kit.grid(lambda u, v: (0.05 + (size + 0.016) * math.cos(u * 6.283) * math.sin(0.02 + v * 1.75), 0.02 + (size + 0.02) * math.sin(u * 6.283) * math.sin(0.02 + v * 1.75), top + size * 1.2 + (size * 1.2 + 0.012) * math.cos(0.02 + v * (1.35 + 0.55 * max(0, math.sin(u * 6.283))))), 34, 18, 0.006, scarf)]
            set_m = dirty("headset", "#33363a", grime=0.2); zc = top + size * 1.2; out += [kit.pipe([(0.05 + (size + 0.03) * math.cos(t), 0.0, zc + (size * 1.2 + 0.025) * math.sin(t)) for t in np.linspace(0.05, math.pi - 0.05, 14)], 0.010, set_m), kit.cyl(0.042, 0.03, (0.05 + size + 0.005, 0, zc), (0, 90, 0), mat=set_m), kit.cyl(0.042, 0.03, (0.05 - size - 0.035, 0, zc), (0, 90, 0), mat=set_m), kit.pipe([(0.05 + size + 0.02, -0.01, zc - 0.03), (0.05 + size * 0.95, -0.11, zc - 0.09), (0.05 + 0.05, -size - 0.03, zc - 0.085)], 0.006, set_m)]
        else: out += [kit.ball(0.021, (0.05 + x, -size * 0.93, top + size * 1.3), (1, 0.4, 1), dark) for x in (-0.055, 0.06)]
    if i == 4: boots = one_of("rubber_boots", "dirt", 0.40); boots.data.transform(Matrix.Translation((0.02, -0.22, 0)) @ Matrix.Rotation(0.1, 4, "Z")); out.append(boots)
    if i == 2: out += [kit.ball(0.013, (0.03, -0.168 - 0.03 * (1 - z), 0.75 + 0.62 * z), (1, 0.5, 1), dark) for z in (0.0, 0.33, 0.66, 1.0)]
    whole = Matrix.Rotation(lean, 4, "Y") @ Matrix.Scale(k, 4)
    for o in out: o.matrix_world = whole @ o.matrix_world
    return out + [blades(40, (0.0, 0.0), 0.12, (0.15, 0.45 if i != 4 else 0.3), seed=1600 + i, heads=0.15), blades(40, (0.05, -0.05), 0.16, (0.08, 0.25), seed=1610 + i)]


def depot():
    r = np.random.default_rng(9); shell = toned(ao=0.9); kit.weather(shell, rust=0.42, streaks=0.5, grime=0.22, mud=0.35); dark = kit.paint("gap", rgb("#26282a"), vary=0); amber = kit.paint("amber", rgb("#ffab40"), glow=1); w, d, h = 3.9, 0.75, 2.05; body = ["#74828a", "#69777f", "#7e8b91"]; out = [kit.box((w + 0.1, d + 0.1, 0.09), mat=skin("damaged_concrete_floor", (1.25, 1.24, 1.2), 0.6, grime=0.22)), kit.box((w - 0.04, d - 0.06, h - 0.15), (0, 0.02, 0.09), mat=dark)]; C, S, K, T = [], [], [], []
    for x in (-w / 2, w / 2): C.append((x, 0, h / 2 + 0.05)); S.append((0.05, d, h - 0.1)); K.append(rgb(body[1])); T.append((0, 0, 0))
    C.append((0, 0.02, h - 0.02)); S.append((w + 0.05, d + 0.04, 0.05)); K.append(rgb(body[0])); T.append((0, 0, 0)); C.append((0, -0.12, h + 0.12)); S.append((w + 0.12, d + 0.35, 0.06)); K.append(rgb("#6b7579")); T.append((0.05, 0, 0))
    cols = np.linspace(-w / 2 + 0.03, w / 2 - 0.03, 9); opened = {(1, 2), (6, 1), (7, 3)}
    for c in range(8):
        a, b = cols[c], cols[c + 1]
        if c == 3: continue
        rows = [[0.12, 0.5, 0.88, 1.26, 1.62, 1.98], [0.12, 0.72, 1.32, 1.65, 1.98], [0.12, 0.34, 0.56, 0.78, 1.3, 1.98]][c % 3]
        for q, (z0, z1) in enumerate(zip(rows, rows[1:])):
            wd = b - a - 0.012; hh = z1 - z0 - 0.012
            if (c, q) in opened: ang = r.uniform(1.2, 2.0); C.append((a + math.cos(ang) * wd / 2, -d / 2 - math.sin(ang) * wd / 2 + 0.02, (z0 + z1) / 2)); T.append((0, 0, -ang)); S.append((wd, 0.016, hh)); K.append(rgb(body[2])); C.append(((a + b) / 2, 0.0, z0 + 0.02)); T.append((0, 0, 0)); S.append((wd, d - 0.1, 0.012)); K.append(rgb("#3c4246")); continue
            if r.random() < 0.05: continue
            C.append(((a + b) / 2, -d / 2 + 0.01, (z0 + z1) / 2)); S.append((wd, 0.02, hh)); K.append(np.array(rgb(body[int(r.integers(0, 3))])) * r.uniform(0.9, 1.1)); T.append((0, 0, 0)); C.append((b - 0.06, -d / 2 - 0.004, (z0 + z1) / 2)); S.append((0.03, 0.016, 0.07)); K.append(rgb("#2f3336")); T.append((0, 0, 0)); C.append((a + 0.06, -d / 2 - 0.002, z1 - 0.07)); S.append((0.05, 0.004, 0.035)); K.append(rgb("#a09b8b")); T.append((0, 0, 0))
    a, b = cols[3], cols[4]; m = (a + b) / 2; C += [(m, -d / 2 + 0.01, 0.55), (m, -d / 2 + 0.01, 1.75)]; S += [(b - a - 0.012, 0.02, 0.86), (b - a - 0.012, 0.02, 0.44)]; K += [rgb(body[0])] * 2; T += [(0, 0, 0)] * 2; T = np.array(T); out.append(boxes(C, S, K, shell, turn_m(T[:, 0], T[:, 1], T[:, 2])))
    screen = kit.paint("screen", rgb("#e8a558"), glow=0.7); out += [kit.box((0.36, 0.04, 0.42), (m, -d / 2 + 0.03, 1.02), rot=(-12, 0, 0), mat=dark), kit.box((0.29, 0.012, 0.2), (m, -d / 2 - 0.012, 1.2), rot=(-12, 0, 0), bevel=0, mat=screen), kit.box((0.2, 0.05, 0.05), (m, -d / 2 - 0.01, 1.03), mat=shell), kit.box((w - 0.1, 0.03, 0.035), (0, -d / 2 - 0.295, h + 0.07), mat=amber)]
    out += [boxes([(m, -d / 2 - 0.022, 1.32 - 0.04 * q) for q in range(3)], [(0.22 - 0.04 * q, 0.004, 0.014) for q in range(3)], [rgb("#3c2a14")] * 3, toned()), text("RETURNS", 0.098, (m, -d / 2 - 0.001, 0.80), (90, 0, 0), kit.paint("ink", rgb("#c9bfa6")), 0.002)]
    out += nat.shift([kit.box((0.34, 0.26, 0.2), mat=skin("cardboard", (1, 1, 1), 1.0) if False else kit.paint("carton", rgb("#8b7455")))], 1.35, 0.72, 25) + nat.shift([kit.box((0.26, 0.2, 0.13), mat=kit.paint("carton2", rgb("#7d684c")))], -1.2, 0.62, -15); kit.weather(out[-2:], grime=0.4, mud=0.35)
    return out + [blades(int(r.integers(10, 40)), (r.uniform(-2, 2), -0.45 - abs(r.normal(0, 0.05))) if q % 4 else (2.02, r.uniform(-0.4, 0.4)), 0.07, (0.1, 0.4), (0.005, 0.009), (0.3, 1.8), 0.45, seed=q + 9000) for q in range(26)]


def drone_pad():
    r = np.random.default_rng(10); plate = skin("metal_plate_02", (0.62, 0.67, 0.72), 0.6, sat=0.4, rust=0.3, grime=0.3, dust=0.08); mark = kit.paint("mark", rgb("#b98a3e")); kit.weather(mark, grime=0.35, dust=0.35, wear=0.5); amber = kit.paint("amber", rgb("#ffab40"), glow=1); s = 1.45; k = 0.42; out = [kit.prism([(s, s - k), (s - k, s), (k - s, s), (-s, s - k), (-s, k - s), (k - s, -s), (s - k, -s), (s, k - s)], 0.07, bevel=0.012, mat=plate)]
    band = lambda R, w: lambda u, v: np.minimum(w / 2 - np.abs(np.hypot(u - 1.3, v - 1.3) - R), 0.10 + grain(u, v, 1.3, 7, 4) * 0.25 + 0.05); out += [sheet(band(1.08, 0.12), 2.6, 2.6, 0.03, mark, 0.0, lambda u, v: (u - 1.3, v - 1.3, 0 * u + 0.074))]
    out += [sheet(lambda u, v: np.minimum(np.minimum(np.minimum(u, 1.2 - u), np.minimum(v, 0.17 - v)), 0.12 + grain(u, v, 1.8, q, 3) * 0.2), 1.2, 0.17, 0.02, mark, 0.0, (lambda u, v: (u - 0.6, v - 0.085, 0 * u + 0.075)) if q == 0 else (lambda u, v, x=(-0.6, 0.6)[q - 1]: (0 * u + x + v - 0.085, u - 0.6, 0 * u + 0.075))) for q in range(3)]
    out += [kit.cyl(0.05, 0.05, (x, y, 0.07), mat=amber, seg=14) for x, y in ((-1.35, -1.35 + 0.42), (1.35 - 0.0, -1.35 + 0.42), (1.35, 1.35 - 0.42))] + [kit.cyl(0.05, 0.05, (-1.35, 0.93, 0.07), mat=kit.paint("dead", rgb("#5e4a2c")), seg=14), kit.pipe([(1.4, 0.4, 0.05), (1.75, 0.5, 0.03), (1.9, 0.1, 0.02), (2.2, 0.0, 0.02)], 0.018, kit.paint("lead", rgb("#2f2d2b")))]
    carton = kit.box((0.42, 0.32, 0.26), mat=kit.paint("carton", rgb("#8b7455"))); lid = [kit.box((0.42, 0.16, 0.006), (0, s * 0.235, 0.27), rot=(s * 35, 0, 0), mat=kit.paint("carton3", rgb("#8b7455"))) for s in (-1, 1)]; hole = kit.box((0.4, 0.3, 0.004), (0, 0, 0.258), bevel=0, mat=kit.paint("in", rgb("#2a251e"))); objs = [carton, *lid, hole]; kit.weather(objs, grime=0.35, mud=0.2); nat.shift(objs, 0.25, 0.15, 24)
    for o in objs: o.location.z = 0.07
    return [o for o in out if o] + objs + [blades(int(r.integers(8, 34)), (1.5 * (1 if q % 2 else r.uniform(-1, 1)), -1.5 * (r.uniform(-1, 1) if q % 2 else 1)), 0.07, (0.08, 0.32), (0.005, 0.009), (0.3, 1.8), 0.5, seed=q + 9100, seg=5) for q in range(26)]


def clothesline():
    r = np.random.default_rng(14); steel = kit.paint("galvanised", rgb("#8b8d88"), metal=0.7); kit.weather(steel, rust=0.6, streaks=0.4, grime=0.3); line = toned(ao=0.4); out = []
    for x, l in ((-2, -0.04), (2, 0.07)): out += [kit.pipe([(x, 0, 0), (x + l, 0, 1.95)], 0.03, steel, False), kit.pipe([(x + l, -0.5, 1.93), (x + l, 0.5, 1.95)], 0.024, steel, False), kit.pipe([(x + l * 0.8, -0.28, 1.93), (x + l * 0.7, 0, 1.6)], 0.015, steel, False)]
    ys = (-0.42, -0.14, 0.14, 0.42); z = lambda x, y: 1.93 - 0.16 * (1 - (x / 2) ** 2) - (0.05 if y > 0 else 0); out.append(nat.tubes([([np.array([x, y, z(x, y)]) for x in np.linspace(-2.02, 2.05, 12)], [0.0045] * 12) for y in ys if y != 0.14], line, "#8a877d", "#8a877d"))
    for x, y, w, h, c, k in ((-1.35, -0.42, 1.15, 1.25, "#9c9788", 1), (0.35, -0.42, 0.5, 0.65, "#6f7a7c", 2), (0.95, -0.14, 0.42, 0.75, "#7d5648", 3), (-0.7, 0.42, 0.7, 0.9, "#7b7d66", 4)):
        m = kit.paint(f"wash{k}", rgb(c)); kit.weather(m, grime=0.45, mud=0.0, dust=0.2, streaks=0.1); out.append(sheet(lambda u, v: np.minimum(0.4 + grain(u, v, 2.2, k * 3, 3) * 0.55, 1) - 0.62 * np.clip(1 - v / h - 0.45, 0, 1), w, h, 0.03, m, 0.006, lambda u, v: (x + u, y + (0.05 * np.sin(u * 13 + k) + 0.09 * np.sin(u * 4 + k)) * (1 - v / h), np.array([z(q, y) for q in np.ravel(x + u)]).reshape(np.shape(u)) - (h - v))))
    return [o for o in out if o] + [blades(30, (x + r.normal(0, 0.1), r.normal(0, 0.1)), 0.1, (0.15, 0.5), seed=1500 + q, heads=0.1) for q in range(8) for x in ((-2, 2)[q % 2],)]


def yard(kind):
    r = np.random.default_rng(len(kind)); look = Look()
    if kind == "dog_house": o = owned(KENNEL, 1.05, 0, sat=0.5, val=0.85, grime=0.4, moss=0.2, mud=0.4); steel = kit.paint("chain", rgb("#5d5a55"), metal=1); kit.weather(steel, rust=0.6); bowl = kit.lathe([(0.09, 0), (0.12, 0.0), (0.105, 0.06), (0.09, 0.06), (0.08, 0.015), (0.01, 0.015)], (0.55, -0.45, 0), mat=steel); t = np.linspace(0, 1, 34); links = [kit.pipe([(0.1 + 0.9 * k + 0.02 * math.cos(q), -0.62 - 0.25 * math.sin(k * 5), 0.012), (0.1 + 0.9 * k + 0.035, -0.62 - 0.25 * math.sin(k * 5 + 0.1), 0.012)], 0.006, steel) for q, k in enumerate(t)]; return [o, bowl, *links] + weeds_round(r, 0.9, 0.9, 16, 0.4)
    if kind == "bathtub": o = owned(BATH, 0.62, 90, sat=0.6, grime=0.35, mud=0.45, rust=0.35, streaks=0.4); d = o.dimensions; soil = kit.box((d.x * 0.78, d.y * 0.66, 0.04), (0, 0, 0.36), mat=skin("brown_mud_leaves_01", (0.65, 0.6, 0.5), 1.0)); up = [blades(60, (r.uniform(-0.5, 0.5), r.uniform(-0.15, 0.15)), 0.09, (0.25, 0.6), seed=1600 + q, heads=0.3) for q in range(6)] + nat.weeds(3); [setattr(q.location, "z", 0.38) for q in up]; return [o, soil, *up] + weeds_round(r, 1.4, 0.6, 18, 0.4)
    if kind == "wheelbarrow": o = owned(BARROW, 0.62, 0, sat=0.6, rust=0.35, mud=0.3, dust=0.3); d = o.dimensions; k = 1.45 / max(d.x, d.y); kit.place(o, scale=k); return [o] + weeds_round(r, 0.7, 0.3, 14, 0.4)
    if kind == "satellite_dish":
        o = owned(DISH, None, 0, sat=0.4, val=1.25, grime=0.3, rust=0.15); k = 0.95 / max(o.dimensions); kit.place(o, scale=k); bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.matrix_world = Matrix(); V = np.empty(len(o.data.vertices) * 3, "f"); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3); c = np.median(V, 0); n = np.linalg.svd(V[::3] - c, full_matrices=False)[2][2]; up = (V - c) @ n; wide = np.linalg.norm(V - c - up[:, None] * n, axis=1); n = n if np.corrcoef(up, wide ** 2)[0, 1] > 0 else -n
        up = (V - c) @ n; arm = V[up > np.quantile(up, 0.97)].mean(0) - c; arm = Vector(arm - n * (arm @ n)).normalized(); n = Vector(n); a = Matrix((arm.cross(n), arm, n)); n2 = Vector((0.3, -0.72, 0.62)).normalized(); arm2 = (Vector((0, 0, -1)) - n2 * -n2.z).normalized(); b = Matrix((arm2.cross(n2), arm2, n2)); o.data.transform((b.transposed() @ a).to_4x4() @ Matrix.Translation(-Vector(c))); o.location = (0.03, -0.1, 1.06); steel = kit.paint("mast", rgb("#7d7f7b"), metal=0.7); kit.weather(steel, rust=0.6, grime=0.3)
        return [o, kit.pipe([(0.02, 0.06, 0), (0, 0, 1.0)], 0.028, steel, False), kit.pipe([(0.3, 0.3, 0.0), (0.01, 0.02, 0.6)], 0.014, steel, False), kit.pipe([(-0.34, 0.22, 0.0), (0.01, 0.02, 0.6)], 0.014, steel, False), kit.box((0.4, 0.4, 0.1), (0.02, 0.06, 0), mat=skin("damaged_concrete_floor", (1.25, 1.24, 1.2), 0.6, grime=0.22)), kit.cable((0.0, -0.1, 0.95), (0.5, -0.45, 0.01), 0.1, 0.007, look.dark)] + weeds_round(r, 0.35, 0.35, 12, 0.4)
    if kind == "garden_set": a = ph("plastic_monobloc_chair_01", 0.85, 0, sat=0.3, grime=0.6, mud=0.4); b = kit.copy(a); kit.place(a, rot=(0, 0, 200)); b.data.transform(Matrix.Rotation(1.52, 4, "X")); kit.place(b, rot=(0, 0, 40)); t = kit.lathe([(0.0, 0.70), (0.42, 0.70), (0.44, 0.685), (0.43, 0.665), (0.05, 0.66), (0.045, 0.1), (0.24, 0.03), (0.24, 0.0)], seg=40, mat=kit.paint("plastic", rgb("#97968a"))); kit.weather(t, grime=0.55, dust=0.4, mud=0.3); bottle = kit.cyl(0.035, 0.2, (0.12, 0.05, 0.7), r2=0.03, mat=kit.paint("bottle", rgb("#4f5b45"))); return [*nat.shift([a], -0.1, -0.85), *nat.shift([b], 0.85, 0.35), t, bottle] + [blades(26, (r.normal(0, 0.6), r.normal(0, 0.6)), 0.1, (0.1, 0.4), seed=1700 + q) for q in range(9)]
    stone = skin("concrete_floor_damaged_01", (1.25, 1.22, 1.16), 1.0, sat=0.6, grime=0.3, moss=0.2); o = kit.lathe([(0.0, 0.0), (0.21, 0.0), (0.21, 0.05), (0.15, 0.08), (0.085, 0.16), (0.075, 0.36), (0.10, 0.42), (0.075, 0.48), (0.08, 0.66), (0.17, 0.73), (0.33, 0.80), (0.36, 0.86), (0.335, 0.87), (0.27, 0.82), (0.0, 0.795)], seg=40, mat=stone); leaves = nat.leaves(np.c_[r.normal(0, 0.1, (16, 2)), np.full(16, 0.83)], np.c_[r.normal(0, 1, (16, 2)), np.zeros(16)], (0.04, 0.07), ["#6d5636", "#5a482f"], 3); o.data.transform(Matrix.Rotation(0.05, 4, "Y")); return [o, leaves] + weeds_round(r, 0.35, 0.35, 10, 0.4)


def front_door():
    """Shut in its frame, with a card pinned to it and no wall on either side."""
    r = np.random.default_rng(71); look = Look(); step = skin("damaged_concrete_floor", (1.35, 1.33, 1.28), 0.6, grime=0.2, dust=0.2); green = toned(ao=0.9); kit.weather(green, wear=0.55, grime=0.25, streaks=0.2, mud=0.15, fade=0.5); white = toned(ao=0.9); kit.weather(white, wear=0.5, grime=0.3, streaks=0.2, mud=0.2); brass = kit.paint("knob", rgb("#8d7443"), metal=1); kit.weather(brass, grime=0.4)
    slabs = [kit.box((1.5, 0.55, 0.15), (0, -0.02, 0), bevel=0.02, mat=step), kit.box((1.2, 0.42, 0.075), (0.02, -0.46, 0), bevel=0.02, mat=step)]; [kit.dent(o, 0.02, 4, 2 + q, 2) for q, o in enumerate(slabs)]; z = 0.15; paint = ["#4f6560", "#48605b", "#566d67"]
    C = [(0, 0, z + 1.02)] + [(x, -0.026, z + h) for x in (-0.2, 0.2) for h in (0.42, 1.2)] + [(0, -0.026, z + 1.8)]; S = [(0.88, 0.042, 2.02)] + [(0.3, 0.016, k) for _ in (0, 1) for k in (0.56, 0.72)] + [(0.7, 0.016, 0.24)]; leaf = boxes(C, S, [np.array(rgb(k)) for k in (paint[0], paint[2], paint[1], paint[1], paint[2], paint[1])], green, turn_m(0, 0, 0 * np.array(C)[:, 0]))
    C = [(-0.5, 0, z + 1.06), (0.5, 0, z + 1.06), (0, 0, z + 2.12), (0, -0.05, z + 2.21), (-0.455, 0.035, z + 1.03), (0.455, 0.035, z + 1.03), (0, 0, z + 0.012)]; S = [(0.105, 0.17, 2.12), (0.105, 0.17, 2.12), (1.12, 0.17, 0.12), (1.26, 0.27, 0.05), (0.03, 0.03, 2.05), (0.03, 0.03, 2.05), (0.9, 0.17, 0.024)]; frame = boxes(C, S, shades(r, 7, ["#b9b4a6", "#aca797", "#c4bfb2"], 0.06), white, turn_m([0.0, 0.006, 0, 0.05, 0, 0, 0], [0.006, -0.004, 0.008, 0.012, 0, 0, 0], 0))
    metal = [kit.ball(0.034, (0.36, -0.075, z + 0.98), mat=brass), kit.cyl(0.012, 0.05, (0.36, -0.03, z + 0.98), (90, 0, 0), mat=brass), kit.cyl(0.03, 0.006, (0.36, -0.022, z + 0.98), (90, 0, 0), mat=brass), kit.box((0.24, 0.01, 0.055), (0, -0.03, z + 0.78), bevel=0.004, mat=brass), kit.box((0.19, 0.006, 0.018), (0, -0.036, z + 0.8), bevel=0, mat=look.dark), text("17", 0.13, (0.0, -0.037, z + 1.755), (90, 0, 0), brass, 0.004)]
    card = boxes([(0.02, -0.046, z + 1.47), (0.02, -0.0495, z + 1.525), *[(0.02 + d, -0.0495, z + 1.475 - 0.022 * q) for q, d in enumerate((0, -0.008, 0.004))], (0.02, -0.052, z + 1.553)], [(0.125, 0.004, 0.19), (0.1, 0.003, 0.02), (0.095, 0.003, 0.006), (0.078, 0.003, 0.006), (0.088, 0.003, 0.006), (0.014, 0.012, 0.014)], [rgb(k) for k in ("#c9c3b2", "#7a2f26", "#4a453e", "#4a453e", "#4a453e", "#8b8577")], toned(ao=0.6), turn_m(0, [0.03] * 6, 0)); mat = kit.box((0.66, 0.36, 0.018), (0.03, -0.44, 0.075), rot=(0, 0, 5), mat=skin("dirty_carpet", (2.3, 1.9, 1.4), 0.5, grime=0.25))
    n = 26; x = np.where(r.random(n) < 0.5, -1, 1) * r.uniform(0.62, 0.8, n); rubble = boxes(np.c_[x, r.normal(0.02, 0.14, n), 0.035 + 0.06 * r.random(n) ** 3], np.array(CHUNK)[r.integers(0, 4, n)] * r.uniform(0.7, 1.05, (n, 1)), shades(r, n, BRICKS["red"], 0.15), look.brick, turn_m(r.normal(0, 0.3, n), r.normal(0, 0.3, n), r.uniform(0, 6.28, n)))
    stub = boxes([(k * (0.56 + 0.1125 + 0.02 * (q % 2)), 0.02, 0.19 + 0.075 * q) for k, m in ((-1, 4), (1, 2)) for q in range(m)], (0.215, 0.1, 0.065), shades(r, 6, BRICKS["red"]), look.brick, turn_m(0, r.normal(0, 0.02, 6), r.normal(0, 0.05, 6)))
    return [*slabs, leaf, frame, *metal, card, mat, rubble, stub] + weeds_round(r, 1.5, 0.5, 22, 0.45) + [blades(30, (k * 0.8, 0.15), 0.08, (0.2, 0.55), seed=7100 + q, heads=0.2) for q, k in enumerate((-1, 1))]


def stopped_hand():
    """The porter of hands.py, without its load, lamp out, a coat over the arm that is nearest."""
    import hands
    rig, poses, _ = hands.porter(); f = poses["attack"]; inner = dict(zip(f.__code__.co_freevars, (c.cell_contents for c in f.__closure__)))
    inner["pose"]({**inner["free"], "lean": 9.0, "roll": 2.5, "nod": 34.0, "pan": -12.0, "hl": (0.80, 0.27, 1.16), "dl": (1, 0, 0.12), "hr": (0.80, -0.30, 1.12), "dr": (1, 0, 0.12), "lamp": 0.0}); rig.glow("lamp", 0); kit.drop(rig.o.pop("load")); _, e, w = rig.at
    cloth = lambda name, color: (lambda m: (kit.weather(m, dust=0.2, grime=0.25, mud=0.12), m)[1])(kit.paint(name, rgb(color)))
    wool, lining, horn = cloth("wool", "#525b70"), cloth("lining", "#8a7d68"), kit.paint("horn", rgb("#2f2b28")); a, b = e.lerp(w, -0.25), e.lerp(w, 0.98); side = (b - a).cross(Vector((0, 0, 1))).normalized(); on = (b - a).normalized()
    def drape(u, v, front=0.54, back=0.46, off=0.0):
        k = (v - 0.5) * 2; near = k > 0; d = abs(k) * (front if near else back) * (1 + 0.10 * kit.noise3(u * 2.3, 4.0, near)); loose = min(1.0, d * 2.4); fold = 0.040 * kit.noise3(u * 4.2 + 0.5 * d, 0.7 * d, 9.0 + near) + 0.016 * kit.noise3(u * 11.0, 1.6 * d, 21.0 + near)
        at = a.lerp(b, 0.5 + (u - 0.5) * (0.86 + 0.34 * loose) + 0.05 * loose * kit.noise3(v * 4, u, 2.0)); return tuple(at + side * (0.070 * (1 - math.exp(-d / 0.05)) + fold * loose + off) * (1 if near else -1) + Vector((0, 0, 0.068 - d + 0.05 * (1 - math.exp(-d / 0.05)))))
    coat = [kit.grid(lambda u, v: drape(u, v), 48, 60, 0.012, wool), kit.grid(lambda u, v: drape(0.86 + 0.17 * u, 0.56 + 0.40 * v, off=0.012), 8, 30, 0.008, lining), kit.grid(lambda u, v: drape(0.02 + 0.16 * u + 0.05 * math.sin(v * 3), 0.40 + 0.26 * v, off=0.018), 10, 20, 0.014, wool)]
    coat += [kit.ball(0.012, tuple(Vector(drape(0.80, v)) + side * 0.012), mat=horn) for v in (0.64, 0.74, 0.84)]
    hang = lambda v: a.lerp(b, 0.40) + side * (0.105 + 0.03 * v) + on * (0.05 * v * v) + Vector((0, 0, -0.04 - 0.50 * v)); swell = lambda u, v: 1 + 0.22 * kit.noise3(u * 3, v * 5, 31.0)
    coat.append(kit.grid(lambda u, v: tuple(hang(v) + side * 0.040 * math.cos(u * 6.283) * swell(math.cos(u * 6.283), v) + on * 0.066 * math.sin(u * 6.283) * swell(math.sin(u * 6.283), v)), 20, 26, 0.008, wool))
    plate = [kit.box((0.006, 0.17, 0.055), (0.196, 0.0, -0.30), bevel=0.002, mat=kit.paint("plate", rgb("#a9a493"))), text("L. BRANDT", 0.034, (0.2, 0.0, -0.283), (90, 0, 90), kit.paint("engraved", rgb("#38342e"), vary=0), 0.001)]
    for o in plate: o.matrix_world = rig.o["body"].matrix_basis @ o.matrix_world
    for o in coat + plate: o.parent = rig.root
    kit.weather([o for o in kit.family(rig.root) if o.type == "MESH" and o not in coat], dust=0.3, moss=0.12, rust=0.2); rig.root.rotation_euler.z = math.radians(8); rig.root.location = (-0.14, 0.0, -0.03)
    r = np.random.default_rng(72); near = [(-0.45, -0.25), (-0.2, -0.42), (0.1, -0.46), (0.38, -0.36), (0.5, -0.05), (0.42, 0.3)]
    return [rig.root] + nat.shift(nat.reeds(2), -0.50, -0.36, 40, 0.62) + nat.shift(nat.reeds(3), 0.40, -0.55, 10, 0.5) + [blades(int(r.integers(22, 44)), (r.normal(-0.1, 0.3), r.normal(0.16, 0.22)), 0.08, (0.2, 0.6), (0.006, 0.010), (0.2, 1.1), 0.4, seed=7200 + q, heads=0.15) for q in range(9)] + [blades(20, at, 0.07, (0.12, 0.30), (0.006, 0.010), (0.2, 1.1), 0.45, seed=7230 + q) for q, at in enumerate(near)]


def ribbons(items, mat, seed=0):
    """Long leaves: (points, width, colour)."""
    V, F, C, N, base = [], [], [], [], 0
    for pts, w, c in items:
        P = np.asarray(pts, "f"); k = len(P); T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-6); S = np.cross(T, [0, 0, 1.0]); S /= np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-3); U = np.cross(S, T); t = np.linspace(0, 1, k)[:, None]; ww = w * np.minimum(1, t * 6 + 0.3) * (1 - t ** 2.2) + 0.002; fold = U * ww * 0.35
        V.append(np.stack([P - S * ww / 2 + fold, P, P + S * ww / 2 + fold], 1).reshape(-1, 3)); i = base + np.arange(k - 1)[:, None] * 3; F += [i + [0, 1, 4, 3], i + [1, 2, 5, 4]]; C.append(np.repeat(np.array(c) * (0.75 + 0.35 * t), 3, 0)); n = U + [0, 0, 0.5]; N.append(np.repeat(n / np.linalg.norm(n, axis=1, keepdims=True), 3, 0)); base += 3 * k
    return nat.mesh("ribbons", np.concatenate(V), np.concatenate(F), np.concatenate(C), mat, np.concatenate(N))


def corn(i):
    r = np.random.default_rng(i * 21); n = [7, 9, 5, 6][i - 1]; h0 = [1.9, 1.7, 1.5, 1.2][i - 1]; stalks, leaf, cobs = [], [], []; pal = ["#978865", "#85764f", "#a4966f", "#756845"]
    for q in range(n):
        x = (q - (n - 1) / 2) * (0.24 if i < 3 else 0.34) + r.normal(0, 0.05); y = r.normal(0, 0.07 if i < 3 else 0.2); h = h0 * r.uniform(0.75, 1.12); pts, rr = nat.stalk(r, (x, y), h, 0.10, 0.013, 12); snap = r.random() < (0.12 if i < 3 else 0.45); k = 12
        if snap: k = int(r.integers(5, 9)); d = nat.unit(np.array([*r.normal(0, 1, 2), -0.4])); pts = pts[:k] + [pts[k - 1] + d * u * h * 0.45 for u in np.linspace(0.08, 1, 5)]; pts = [np.array([*p[:2], max(p[2], 0.015)]) for p in pts]; rr = list(np.linspace(0.013, 0.006, len(pts)))
        stalks.append((pts, rr)); az = r.uniform(0, 6.28)
        for j in range(2, k - 1):
            az += math.pi + r.normal(0, 0.5); L = r.uniform(0.45, 0.8) * (1.1 - 0.5 * j / 12); droop = r.uniform(1.3, 2.7); e = r.uniform(0.6, 1.15); p = np.array(pts[j]); path = [p]; a = e
            for u in range(9): a -= droop / 9 * (1 + u * 0.12); p = p + np.array([math.cos(az) * math.cos(a), math.sin(az) * math.cos(a), math.sin(a)]) * L / 9 if a > -1.45 else p + np.array([math.cos(az) * 0.15, math.sin(az) * 0.15, -0.95]) * L / 9; path.append(np.array([p[0], p[1], max(p[2], 0.01)]))
            if r.random() > 0.12: leaf.append((path, r.uniform(0.038, 0.062), np.array(rgb(pal[int(r.integers(0, 4))])) * r.uniform(0.8, 1.15)))
        if r.random() < 0.55 and not snap: j = int(r.integers(5, 7)); a = r.uniform(0, 6.28); u = nat.unit(np.array([math.cos(a) * 0.6, math.sin(a) * 0.6, 0.75 if r.random() < 0.5 else -0.8])); cobs.append(([pts[j] + u * v for v in (0.0, 0.03, 0.09, 0.16, 0.2)], [0.012, 0.026, 0.03, 0.02, 0.005]))
        if not snap: top = pts[-1]; [stalks.append(([top - [0, 0, 0.05], top + nat.swing(r, np.array([0, 0, 1.0]), r.uniform(0.1, 0.7), v * 1.3) * r.uniform(0.12, 0.24)], [0.004, 0.0032])) for v in range(6)]
    out = [nat.tubes(stalks, toned(ao=0.55), "#8f8060", "#8a7a58"), ribbons(leaf, toned(ao=0.5))] + ([nat.tubes(cobs, toned(ao=0.6), "#a39672", "#a39672")] if cobs else [])
    return out + [blades(int(r.integers(14, 46)), (r.uniform(-0.85, 0.85), r.normal(0, 0.16)), 0.1, (0.08, 0.35), seed=i * 90 + q, seg=5) for q in range(10)]


def sunflower(i):
    """A row that ripened for nobody: heads down, leaves like rags."""
    r = np.random.default_rng(i * 23 + 5); n = [5, 6, 4, 5][i - 1]; h0 = [1.7, 1.5, 1.85, 1.2][i - 1]; stalks, P, D, Q, E, heads = [], [], [], [], [], []; seeds = toned(ao=0.8)
    for q in range(n):
        x = (q - (n - 1) / 2) * 0.4 + r.normal(0, 0.06); y = r.normal(0, 0.09); h = h0 * r.uniform(0.75, 1.12); pts, rr = nat.stalk(r, (x, y), h, 0.10, 0.017, 12); a = r.normal(-0.8, 0.75); out = np.array([math.cos(a), math.sin(a), 0.0]); cut = i == 4 and q % 2; pitch = r.uniform(0.35, 1.15)
        if cut: pts, rr = pts[:7], rr[:7]; stalks.append((pts, rr))
        else:
            up = nat.unit(pts[-1] - pts[-2]); neck = [pts[-1]]
            for t in np.linspace(0.1, 1, 9): ang = math.pi / 2 - (math.pi / 2 + pitch) * t; neck.append(neck[-1] + (out * math.cos(ang) + up * math.sin(ang)) * 0.026)
            stalks.append((pts + neck[1:], rr + [0.0115] * 9)); d = nat.unit(neck[-1] - neck[-2]); R = r.uniform(0.09, 0.14); turn = Vector(d).to_track_quat("Z", "Y").to_matrix().to_4x4()
            dish = kit.lathe([(0.012, -0.012), (R * 0.55, -0.006), (R * 0.95, 0.016), (R, 0.032), (R * 0.9, 0.044), (R * 0.5, 0.034), (0.0, 0.026)], seg=28, mat=None); co = np.array([w.co for w in dish.data.vertices]); face = (co[:, 2] > 0.024) & (np.hypot(co[:, 0], co[:, 1]) < R * 0.97)
            c = np.where(face[:, None], np.array(rgb("#453c33")), np.array(rgb("#877a5e"))) * r.uniform(0.7, 1.25, (len(co), 1)); dish.data.materials.clear(); dish.data.materials.append(seeds); dish.data.attributes.new("tone", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[c, np.ones(len(c))].astype("f").ravel()); kit.dent(dish, 0.022, 11, q); dish.data.transform(Matrix.Translation(neck[-1]) @ turn); heads.append(dish)
            t3 = np.array(turn.to_3x3()); ring = np.arange(24) * 0.2618 + r.normal(0, 0.1, 24); keep = r.random(24) < 0.8
            for k in ring[keep]: P.append(neck[-1] + t3 @ np.array([math.cos(k) * R * 0.95, math.sin(k) * R * 0.95, 0.03])); D.append(t3 @ np.array([math.cos(k), math.sin(k), 0.0]) * 0.7 + np.array([0, 0, -0.55]) + d * 0.35)
        for j in range(2, 6 if cut else 11):
            if r.random() < 0.18: continue
            az = j * 2.4 + a + r.normal(0, 0.3); base = np.array(pts[min(j, len(pts) - 1)]); L = r.uniform(0.06, 0.13); side = np.array([math.cos(az), math.sin(az), 0.0]); tip = base + side * L + [0, 0, -0.25 * L]; stalks.append(([base, base + side * L * 0.55 + [0, 0, 0.012], tip], [0.005, 0.0045, 0.004])); Q.append(tip); E.append(side * 0.3 + [0, 0, -1.0])
    return [nat.tubes(stalks, toned(ao=0.6), "#857860", "#7b6d55"), nat.leaves(np.repeat(np.array(Q), 3, 0) + r.normal(0, 0.012, (len(Q) * 3, 3)), np.repeat(np.array(E), 3, 0), (0.08, 0.2), ["#5d5240", "#6c5f49", "#4f4637", "#77694f"], i, slim=0.45, curl=2.0), nat.leaves(np.array(P), np.array(D), (0.045, 0.085), ["#84734f", "#6f6045", "#94835f", "#5d5140"], i + 9, slim=0.3, curl=1.2), *heads] + [blades(int(r.integers(14, 46)), (r.uniform(-1.0, 1.0), r.normal(0, 0.18)), 0.1, (0.08, 0.35), seed=i * 97 + q, seg=5) for q in range(12)]


def hedge(i):
    r = np.random.default_rng(i * 27); lines, P, D = [], [], []
    for q in range(46):
        x, y = -1.45 + 2.9 * q / 45 + r.normal(0, 0.03), r.normal(0, 0.12); ls, buds = nat.branches(1000 + q + i * 50, 1.25 * r.uniform(0.85, 1.05), 0.017, 0.16, leaders=5, fork=(0.25, 0.8), levels=3, dens=(3, 9, 16, 0), ratio=(0.5, 0.45, 0.4, 0.4), gnarl=(0.08, 0.2, 0.25, 0.2), snap=0.05, tip=0.0028, flare=1.1)
        fit = lambda p: np.array([np.clip(p[0], -0.42, 0.42) + x, np.clip(p[1] + y, -0.36, 0.36), min(p[2], 1.28)]); lines += [([fit(p) for p in a], b) for a, b in ls[:-8]]; keep = [b for b in buds if r.random() < 0.85 + 0.3 * math.sin(x * 2.2 + i)]
        for _ in range(2): P += [fit(b[0] + r.normal(0, 0.03, 3)) for b in keep]; D += [np.array(b[1]) + r.normal(0, 0.4, 3) for b in keep]
    P, D = np.array(P), np.array(D); red = r.random(len(P)) < 0.045; out = [nat.tubes(lines, toned(ao=0.8), "#4d4740", "#554d44"), nat.leaves(P[~red], D[~red], (0.028, 0.05), ["#3f4138", "#4a4a40", "#38392f", "#524d42", "#45423a"], i), nat.leaves(P[red], D[red], (0.034, 0.055), ["#8e3b2b", "#7a3327", "#a04a34"], i + 9)]
    return out + [blades(int(r.integers(14, 50)), (r.uniform(-1.5, 1.5), -0.3 - abs(r.normal(0, 0.1))), 0.1, (0.12, 0.45), seed=i * 95 + q, heads=0.1) for q in range(22)]


def small():
    kit.reset(); s = kit.Sheet("art/props/verge", quality=84)
    for i in range(1, 9):
        t = 0 if i % 2 else 90; put(s, f"fence_wood_{i}", lambda: fence_wood(i), t); put(s, f"fence_wire_{i}", lambda: fence_wire(i), t)
        if i < 5: put(s, f"fence_picket_{i}", lambda: fence_picket(i), t); put(s, f"corn_dead_{i}", lambda: corn(i)); put(s, f"sunflower_dead_{i}", lambda: sunflower(i))
    for i in (1, 2): put(s, f"hay_bale_{i}", lambda: hay(i)); put(s, f"hedge_dead_{i}", lambda: hedge(i), 0 if i == 1 else 90)
    for name, make in (("mailbox", mailbox), ("scarecrow", scarecrow), *((f"scarecrow_{i}", lambda i=i: figure(i)) for i in (2, 3, 4)), ("depot_locker", depot), ("drone_pad", drone_pad), ("clothesline", clothesline), ("front_door", front_door), ("stopped_hand", stopped_hand)): put(s, name, make)
    for name in ("dog_house", "bathtub", "wheelbarrow", "garden_set", "satellite_dish", "bird_bath"): put(s, name, lambda: yard(name))
    s.save()


# ---------------------------------------------------------------- what people left

SHEETS, FADED = ["#b9b3a2", "#a9a18c", "#c4bfb0", "#9c937c", "#b3a68c", "#a8a99f"], ["#8f8b7c", "#7d8488", "#8a7a68", "#77796a", "#8c8274"]


def dirty(name, color, **dirt): m = kit.paint(name, rgb(color)); kit.weather(m, **{"grime": 0.4, "dust": 0.2, **dirt}); return m


HAND = ("CoveredByYourGrace", "coveredbyyourgrace")


def lettered(lines, at, mat, seed=0, rough=0.012, face=HAND):
    """Words painted by hand on a face towards -y: (text, size, x, z) for each line, z from `at`."""
    out = []
    for q, (words, size, x, z) in enumerate(lines):
        o = text(words, size * (1.35 if face == HAND else 1), (0, 0, 0), (0, 0, 0), mat, 0.002, face)
        for v in o.data.vertices: p = v.co; dx, dy = kit.noise3(p.x * 9 / size * 0.3 + seed, p.y * 3 / size, q), kit.noise3(p.x * 2.2 + 7, p.y * 2 / size, seed + q); v.co.x += dx * size * rough * 3; v.co.y += dy * size * rough * 5
        kit._done(o, (at[0] + x, at[1], at[2] + z), (90, 0, 0), None, None); out.append(o)
    return out


def set_down(source, x, y, turn=0.0, z=0.0, tip=(0, 0, 0), scale=1.0):
    """A copy of a standing model at game metres. `tip` lays it over, in degrees, before it is turned."""
    o = kit.copy(source); kit.place(o, rot=tip, scale=scale); o.data.transform(Matrix.Translation((x, -y, z)) @ Matrix.Rotation(-math.radians(turn), 4, "Z")); return o


def one_of(id, word, height, **dirt):
    """The pieces of a Poly Haven set whose name holds `word`, as one model."""
    keep = []
    for o in kit.ph_model(id, join=False): keep.append(o) if word in o.name else kit.drop(o)
    o = kit.place(kit.join(keep), height=height); tame(o, 0.5, 0.9, (1, 0.97, 0.92)); kit.weather(o, **{"grime": 0.45, "dust": 0.4, "mud": 0.35, **dirt}); return o


def tufts(r, n, area, tall=0.4, seed=0, **more):
    x0, y0, x1, y1 = area; out = []
    for q in range(n): g = r.uniform(0.35, 1) * tall; out.append(blades(int(r.integers(10, 42)), (r.uniform(x0, x1), -r.uniform(y0, y1)), 0.08, (g * 0.5, g), (0.005, 0.009), (0.3, 1.8), 0.45, seed=seed * 1000 + q, seg=5, heads=0.12, **more))
    return out


def chairs_waiting():
    """Chairs out of many kitchens, in rows before a board of dates. The last date is not crossed out."""
    r = np.random.default_rng(81); look = Look(); out = []
    kinds = [ph("plastic_monobloc_chair_01", 0.85, sat=0.3, val=0.8, mud=0.35), ph("painted_wooden_chair_01", 0.92, val=0.62, mud=0.3), ph("dining_chair_02", 0.92, val=0.9, mud=0.3), ph("SchoolChair_01", 0.82, val=0.8, rust=0.3, mud=0.3), ph("metal_stool_01", 0.6, val=0.8, rust=0.5)]
    gone = {(3, 4), (1, 0)}; down = {(0, 1), (2, 5), (3, 1), (3, 3)}
    for row in range(4):
        for col in range(6):
            if (row, col) in gone: continue
            k = int(r.choice([0, 0, 0, 1, 1, 2, 2, 3, 4])); x = (-2.45, -1.75, -1.05, 1.05, 1.75, 2.45)[col] + r.normal(0, 0.05); y = -1.15 + row * 1.0 + r.normal(0, 0.05); t = 180 + r.normal(0, 7)
            if (row, col) in down: out.append(set_down(kinds[k], x, y + 0.1, t + r.uniform(-60, 60), 0.0, (0, 88 if r.random() < 0.5 else -88, 0) if col % 2 else (86, 0, 0)))
            else: out.append(set_down(kinds[k], x, y, t))
    kit.drop(*kinds); wheel = ph("wheelchair_01", 0.95, rust=0.35, mud=0.35, dust=0.4, sat=0.4); out.append(set_down(wheel, 0.0, 2.3, 186)); kit.drop(wheel)
    # the board
    ply = skin("plywood", (0.86, 0.85, 0.8), 0.7, sat=0.4, grime=0.4, streaks=0.2, mud=0.1); paint = dirty("lettering", "#2f2b28", grime=0.1, dust=0.1, wear=0.0); red = dirty("strokes", "#62291f", grime=0.3, dust=0.1); B = 2.85
    out += [beam(r, (x, B + 0.04, -0.05), (x + r.normal(0, 0.03), B + 0.06, 2.45), look.stud, (0.09, 0.09), "#75695a", False) for x in (-0.88, 0.88)]; board = kit.box((2.1, 0.03, 1.62), (0, B - 0.03, 0.72), bevel=0.004, mat=ply); kit.dent(board, 0.012, 2, 3, 4); out.append(board)
    rows = [("MARCH 9", 0.29, 0.02, 1.98), ("APRIL 2", 0.29, -0.05, 1.63), ("APRIL 30", 0.29, 0.03, 1.27), ("JUNE 11", 0.29, 0.0, 0.88)]; out += lettered(rows, (0, B - 0.074, 0), paint, 3)
    for q, z in enumerate((2.08, 1.73, 1.37)): w = 0.82 + 0.04 * q; out.append(kit.grid(lambda u, v, z=z, w=w, q=q: (-w + 2 * w * u, B - 0.082, z + (v - 0.5) * 0.04 * (0.6 + 0.4 * math.sin(u * 3.1)) + 0.03 * math.sin(u * 4 + q * 2) + 0.05 * (u - 0.5) * (-1) ** q), 24, 2, 0.0, red))
    # coats over two backs, a flask, books, an umbrella on the ground
    coat = dirty("coat", "#59606a", mud=0.2, dust=0.35); rug = dirty("rug", "#7a5a48", mud=0.3, dust=0.35)
    for (x, y), m, s in (((1.75, 0.02), coat, 1), ((-1.05, 1.95), rug, 2)): out.append(kit.grid(lambda u, v, x=x, y=y, s=s: (x + (u - 0.5) * 0.52 + 0.02 * kit.noise3(v * 5, s), -(y + 0.26) + (0.05 + 0.03 * math.sin(u * 21 + s) * abs(v - 0.4)) * (1 if v < 0.4 else -1) * min(1, abs(v - 0.4) * 9), 0.88 - abs(v - 0.4) * (0.85 + 0.12 * kit.noise3(u * 4, s, 3))), 30, 26, 0.008, m))
    steel = kit.paint("flask", rgb("#7d8580"), metal=0.8); kit.weather(steel, rust=0.3, grime=0.3); out += [kit.cyl(0.045, 0.24, (0.62, -0.55, 0), mat=steel), kit.cyl(0.036, 0.05, (0.62, -0.55, 0.24), mat=dirty("cup", "#7c3b30"))]
    out.append(boxes([(-0.62, 0.62, 0.02), (0.55, 0.3, 0.02), (1.4, -1.95, 0.02), (-0.4, -1.3, 0.02)], [(0.15, 0.21, 0.035)] * 4, [rgb(c) for c in ("#4b4038", "#3f4a4c", "#4b4038", "#5a3d34")], look.board, turn_m(0, 0, [0.3, 1.1, 2.1, 0.8])))
    return out + tufts(r, 90, (-2.9, -1.6, 2.9, 2.6), 0.4, 81) + tufts(r, 14, (-1.0, -3.05, 1.0, -2.75), 0.6, 82)


def water_queue():
    """Whoever had to leave put a vessel in the line. The tap has a plate and a seal."""
    r = np.random.default_rng(83); look = Look(); out = []; names = ["plastic_jerrycan", "wooden_bucket_01", "plastic_bottle_gallon", "metal_jerrycan", "pot_enamel_01", "plastic_jerrycan", "watering_can_metal_01", "metal_jug", "industrial_pastic_container", "wooden_bucket_02", "plastic_bottle_gallon", "metal_jerrycan_green"]
    tall = {"plastic_jerrycan": 0.42, "wooden_bucket_01": 0.34, "plastic_bottle_gallon": 0.34, "metal_jerrycan": 0.47, "pot_enamel_01": 0.26, "watering_can_metal_01": 0.36, "metal_jug": 0.38, "industrial_pastic_container": 0.46, "wooden_bucket_02": 0.32, "metal_jerrycan_green": 0.47}
    made = {n: ph(n, tall[n], sat=0.25 if "container" in n else 0.5, val=0.95, mud=0.4, dust=0.35, rust=0.35 if "metal" in n or "enamel" in n else 0) for n in set(names)}; ink = dirty("numbers", "#33302c", grime=0.0, dust=0.0); tape = dirty("tape", "#b7b09c", grime=0.3)
    for q, n in enumerate(names):
        x = 2.02 - q * 0.42 + r.normal(0, 0.025); y = 0.06 * math.sin(q * 0.8) + r.normal(0, 0.03); over = q in (5, 10); o = set_down(made[n], x, y, r.normal(0, 14) + (90 if q % 3 == 0 else 0), 0.0, (84, 0, 0) if over else (0, 0, 0)); out.append(o)
        if not over: co = np.array([v.co for v in o.data.vertices]); f = co[:, 1].min(); z = co[:, 2].max() * 0.42; out += [kit.box((0.13, 0.006, 0.1), (x, f - 0.004, z), bevel=0, mat=tape), *lettered([(str(q + 1), 0.095, 0, 0.018)], (x, f - 0.008, z), ink, q)]
    kit.drop(*made.values()); steel = iron("#6f7a7c", rust=0.45); slab = kit.box((0.9, 0.9, 0.1), (2.7, 0, 0), bevel=0.02, mat=look.concrete); kit.dent(slab, 0.02, 4, 2, 2); out.append(slab)
    out += [kit.pipe([(2.75, 0.12, 0), (2.75, 0.12, 0.98), (2.75, 0.0, 1.04), (2.75, -0.16, 1.02), (2.75, -0.2, 0.92)], 0.028, steel), kit.box((0.26, 0.17, 0.36), (2.75, 0.14, 0.5), bevel=0.012, mat=dirty("meter", "#7f8783", rust=0.3)), kit.box((0.16, 0.008, 0.07), (2.75, 0.05, 0.74), bevel=0, mat=kit.paint("dark", rgb("#22282a"))), kit.box((0.2, 0.008, 0.14), (2.75, 0.05, 0.54), bevel=0, mat=dirty("plate", "#a9843e"))]
    out += [kit.pipe([(2.66 + 0.1 * math.cos(a), -0.13 + 0.07 * math.sin(a), 0.98 + 0.05 * math.sin(a * 2)) for a in np.linspace(0, 6.28, 14)], 0.008, dirty("chain", "#6b6a66", rust=0.5)), kit.box((0.07, 0.03, 0.08), (2.76, -0.2, 0.8), mat=dirty("lock", "#8a7440"))]
    return out + tufts(r, 56, (-2.9, -0.22, 2.4, 0.3), 0.34, 83) + tufts(r, 12, (2.3, 0.35, 3.2, 0.5), 0.5, 84)


def mound(r, x, y, long, wide, high, mat, seed, turn=0.0):
    """Earth over a body, sunk in the middle after some winters."""
    def fn(u, v):
        a, b = u * 2.4 - 1.2, v * 2.3 - 1.15; edge = 1 - abs(a) ** 2.5 - abs(b) ** 2.8 + 0.3 * kit.noise3(a * 1.7 + seed, b * 3, seed) + 0.12 * kit.noise3(a * 6, b * 11 + seed, 2)
        if edge < 0.02: return (a * wide / 2, b * long / 2, -9)
        lump = 0.035 * kit.noise3(a * 3 + seed, b * 6, 5) + 0.03 * kit.noise3(a * 8, b * 18 + seed, 1) + 0.014 * kit.noise3(a * 22, b * 50, seed); return (a * wide / 2, b * long / 2, high * min(1, edge * 1.25) ** 0.75 * (1 - 0.42 * math.exp(-(a / 0.45) ** 2 - (b / 0.5) ** 2)) + lump * min(1, edge * 5) - 0.004)
    o = kit.grid(fn, 64, 120, 0, mat); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[w for w in bm.verts if w.co.z < -1], context="VERTS"); bm.to_mesh(o.data); bm.free()
    o.data.transform(Matrix.Translation((x, -y, 0)) @ Matrix.Rotation(-math.radians(turn), 4, "Z")); return o


def graves(kind):
    """Neighbours under the numbers of their houses. The last grave is open: nobody was left to fill it."""
    r = np.random.default_rng(85 + kind); look = Look(); soil = skin("brown_mud_02", (0.95, 0.88, 0.78), 0.8, bump=1.4, grime=0.15, dust=0.35); ink = dirty("numbers", "#2f2b28", grime=0.1, dust=0.1); out = []; clods = lambda at, w, n: scatter(r, at, w, n, [(0.07, 0.06, 0.05), (0.11, 0.09, 0.07), (0.04, 0.04, 0.03)], ["#6d5c47", "#7b6a53", "#5d4f3e"], look.board, 0.8, 0.0)
    plank = toned(ao=0.9); kit.weather(plank, grime=0.35, streaks=0.15, mud=0.3, wear=0.4)
    def marker(x, words, color, h=0.62, w=0.5, tilt=0.0):
        made = [boxes([(0, 0, h / 2 + 0.05), (0, 0.03, h * 0.5)], [(w, 0.025, h * 0.62), (0.05, 0.035, h + 0.2)], [np.array(rgb(color)), rgb("#6f6353")], plank), *lettered([(words, 0.27, 0, h / 2 - 0.05)], (0, -0.016, 0), ink, x)]
        for o in made: o.matrix_world = Matrix.Translation((x, 1.18, 0)) @ Matrix.Rotation(tilt, 4, "Y") @ Matrix.Rotation(-0.08, 4, "X")
        return made
    if kind == 2:
        out += [mound(r, -0.5, 0.1, 1.95, 0.72, 0.27, soil, 3, 2), mound(r, 0.42, 0.12, 1.85, 0.7, 0.24, soil, 9, -3), clods((0, 0), (1.1, 1.2), 90)]; out += marker(-0.04, "9", "#8c9a98", 0.72, 0.62, 0.04)
        seat = ph("painted_wooden_chair_01", 0.92, val=0.62, mud=0.35, dust=0.4); out.append(set_down(seat, 1.35, 0.35, 110)); kit.drop(seat); return out + tufts(r, 46, (-1.2, -1.0, 1.7, 1.3), 0.36, 87)
    hold = bpy.data.materials.new("hold"); hold.use_nodes = True; t = hold.node_tree; t.nodes.clear(); a, b = t.nodes.new("ShaderNodeHoldout"), t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(a.outputs[0], b.inputs[0]); hold["gb"] = 1
    for q, (x, words, color, long) in enumerate(((-2.5, "12", "#9a9484", 1.9), (-1.4, "12", "#9a9484", 1.75), (-0.3, "14", "#7f8b86", 1.95), (0.8, "17", "#8d7a62", 1.85))): out.append(mound(r, x + r.normal(0, 0.05), 0.1, long, 0.74, 0.29 - 0.03 * q, soil, q * 5 + 2, r.normal(0, 3))); out += marker(x, words, color, 0.6 + 0.05 * (q % 2), 0.5, r.normal(0, 0.07))
    out.append(clods((-0.9, 0.0), (2.3, 1.2), 160)); X, W, D, deep, E = 2.15, 0.42, 0.98, 1.05, 4.5; edge = lambda u: 0.03 * kit.noise3(u * 9, 3)
    out.append(kit._mesh("hold", [(X - W, -D, -0.002), (X + W, -D, -0.002), (X + W, D, -0.002), (X - W, D, -0.002), (X - W - E, -D - E, -0.002), (X + W + E, -D - E, -0.002), (X + W + E, D + E, -0.002), (X - W - E, D + E, -0.002)], [(4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)], hold))
    rough = lambda u, v, s: 0.05 * kit.noise3(u * 5, v * 6, s) + 0.02 * kit.noise3(u * 17, v * 17, s); w1, d1 = W + 0.05, D + 0.05
    out += [kit.grid(lambda u, v: (X - w1 + rough(u, v, 1), -d1 + 2 * d1 * u, -deep * (1 - v)), 60, 34, 0, soil), kit.grid(lambda u, v: (X - w1 + 2 * w1 * u, d1 + rough(u, v, 2), -deep * (1 - v)), 30, 34, 0, soil), kit.grid(lambda u, v: (X - w1 + 2 * w1 * u, -d1 + 2 * d1 * v, -deep + rough(u, v, 3)), 30, 60, 0, soil), kit.grid(lambda u, v: (X + w1, d1 - 2 * d1 * u, -deep * (1 - v)), 20, 8, 0, soil), kit.grid(lambda u, v: (X + w1 - 2 * w1 * u, -d1, -deep * (1 - v)), 12, 8, 0, soil)]
    out += [mound(r, 3.3, 0.0, 2.0, 0.95, 0.46, soil, 31), clods((3.25, 0.0), (0.75, 1.1), 110)]; spade = ph("rusted_spade_01", 1.12, sat=0.6, rust=0.3, mud=0.4); spade.data.transform(Matrix.Translation((3.3, 0.25, 0.16)) @ Matrix.Rotation(0.16, 4, "Y") @ Matrix.Rotation(-0.1, 4, "X")); out.append(spade)
    return out + tufts(r, 74, (-3.0, -0.95, 1.4, 1.25), 0.3, 86) + tufts(r, 22, (2.8, -1.0, 3.8, 1.2), 0.3, 88) + tufts(r, 10, (1.6, 1.02, 2.7, 1.2), 0.4, 89)


def mattress():
    m = kit.paint("ticking", rgb("#a9a08a")); p, t = kit.principled(m), kit.Tree(m); x = t.xyz(t.node("TexCoord", 3), 0); t.put(p.inputs["Base Color"], t.mix(t.mul(t.ramp(t.math("SINE", t.mul(x, 74.0)), 0.55, 0.75), 0.75), t.source(p.inputs["Base Color"]), (*rgb("#56636e")[:3], 1))); kit.weather(m, grime=0.42, streaks=0.12, dust=0.15)
    o = kit.box((1.35, 1.9, 0.18), (0, 0, -0.09), bevel=0.03, mat=m); kit.dent(o, 0.045, 2.2, 4, 3); hem = dirty("piping", "#6f675a"); a, b = 0.66, 0.935
    return [o] + [kit.pipe([(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z), (-a, -b, z)], 0.011, hem, False) for z in (-0.075, 0.075)] + [kit.ball(0.018, (px, py, 0.088), (1, 1, 0.5), hem) for px in (-0.38, 0, 0.38) for py in (-0.6, -0.2, 0.2, 0.6)]


def tagged(o, r, tag, x=None, z=0.6):
    """A claim tag on the seen side of a thing."""
    co = np.array([o.matrix_world @ v.co for v in o.data.vertices]); near = co[np.abs(co[:, 2] - co[:, 2].min() - z * np.ptp(co[:, 2])) < 0.12 * np.ptp(co[:, 2]) + 0.02]; p = near[np.argmin(near[:, 1] - 0.4 * near[:, 0])] if len(near) else co[np.argmin(co[:, 1])]
    return boxes([(p[0], p[1] - 0.012, p[2]), (p[0], p[1] - 0.016, p[2] + 0.045)], [(0.13, 0.004, 0.19), (0.09, 0.004, 0.02)], [rgb("#a37c45"), rgb("#4a3a24")], tag, turn_m(0.12, r.normal(0, 0.15), 0.35))


def eviction(kind):
    """What was carried out of a house to be collected, and was not."""
    r = np.random.default_rng(90 + kind); look = Look(); tag = toned(ao=0.6); kit.weather(tag, grime=0.25, dust=0.1); wet = {"mud": 0.45, "grime": 0.55, "moss": 0.12, "dust": 0.3}; out, marks = [], []
    def add(id, x, y, turn, height=None, z=0.0, tip=(0, 0, 0), mark=True, scale=1.0, **more):
        o = one_of(id, "_01_", height, **wet) if id == "vintage_suitcase" else ph(id, height, **{"sat": 0.5, "val": 0.85, **wet, **more}); o.data.transform(Matrix.Translation((x, -y, z)) @ Matrix.Rotation(-math.radians(turn), 4, "Z") @ tipped(tip)); out.append(o)
        if mark: marks.append(tagged(o, r, tag))
        return o
    if kind == 1:
        sofa = thing("sofa", np.random.default_rng(3), look); [o.data.transform(Matrix.Translation((-0.9, 0.55, 0)) @ Matrix.Rotation(-0.12, 4, "Z")) for o in sofa]; out += sofa; marks.append(tagged(sofa[0], r, tag, z=0.4)); add("drawer_cabinet", 0.8, -0.65, 4, 1.62); add("ClassicNightstand_01", 1.8, -0.25, -20, 0.62, mark=False, val=1.5); add("Television_01", 1.8, -0.25, -8, 0.42, 0.62, val=1.9); add("painted_wooden_chair_01", 1.5, 0.75, 130, 0.92, val=0.62); add("painted_wooden_chair_01", 0.55, 0.85, 60, 0.92, 0.42, (86, 0, 0), val=0.62, mark=False); add("wall_clock", -0.1, 0.92, 0, 0.3, 0.02, (-70, 0, 0), mark=False)
    else:
        lie = mattress(); stand = Matrix.Translation((-0.9, 0.5, 0.72)) @ Matrix.Rotation(math.radians(68), 4, "X") @ Matrix.Rotation(math.radians(90), 4, "Z")
        for o in lie: o.matrix_world = stand @ o.matrix_world
        out += lie; add("steel_frame_shelves_01", -0.9, -0.95, 0, 1.6, mark=False, rust=0.4); add("electric_stove", 0.55, -0.55, 0, 0.92, rust=0.4); add("WoodenTable_02", 1.55, 0.1, 80, 0.76); add("vintage_suitcase", 1.55, 0.1, 25, 0.5, 0.76); add("GreenChair_01", 0.35, 0.65, 200, 0.95); add("throw_pillows_01", -0.8, 0.75, 20, 0.3, mark=False)
    carton = dirty("carton", "#86704f", mud=0.5, grime=0.5, fade=0.7)
    for q, (x, y, w, d, h, t) in enumerate(((-0.55, 1.05, 0.5, 0.38, 0.33, 12), (-1.2, 1.15, 0.42, 0.42, 0.3, -20), (0.05, 1.2, 0.36, 0.3, 0.24, 40)) if kind == 1 else ((0.95, 1.05, 0.5, 0.4, 0.34, -10), (1.6, 1.0, 0.4, 0.34, 0.28, 24), (0.98, 1.05, 0.4, 0.34, 0.25, 6))): o = kit.box((w, d, h), mat=carton, bevel=0.012); kit.dent(o, 0.045, 3.4, q + kind * 5, 4); out += nat.shift([o], x, y, t); o.location.z = 0.33 if kind == 2 and q == 2 else 0
    lampm = kit.paint("brass", rgb("#5d5138"), metal=1); shade = dirty("shade", "#9b8a6c", mud=0.3); f = [kit.cyl(0.15, 0.03, mat=lampm), kit.cyl(0.012, 1.45, mat=lampm), kit.lathe([(0.13, 1.68), (0.2, 1.42)], mat=shade, seg=24)]
    for o in f: o.data.transform(Matrix.Translation((-0.3 if kind == 1 else -0.2, -1.55 if kind == 1 else -1.35, 0.14)) @ Matrix.Rotation(math.radians(20 if kind == 1 else -14), 4, "Z") @ Matrix.Rotation(math.radians(87), 4, "Y"))
    out += f + [boxes([(r.uniform(-1.8, 1.9), -r.uniform(0.8, 1.7), 0.01 + 0.002 * q) for q in range(16)], [(0.15, 0.21, 0.004)] * 16, shades(r, 16, SHEETS, 0.1), tag, turn_m(r.normal(0, 0.08, 16), r.normal(0, 0.08, 16), r.uniform(0, 6.28, 16)))]
    return out + marks + tufts(r, 84, (-2.0, -1.0, 2.1, 1.6), 0.42, 90 + kind)


def tipped(deg): return Matrix.Rotation(math.radians(deg[2]), 4, "Z") @ Matrix.Rotation(math.radians(deg[1]), 4, "Y") @ Matrix.Rotation(math.radians(deg[0]), 4, "X")


def yard_sign(i):
    """Boards on two stakes: three painted by hand, one left by the service that waters the lawns."""
    r = np.random.default_rng(95 + i); look = Look(); W, H, foot, lines, base, tone = [(1.25, 0.8, 0.5, [("NOTHING", 0.25, 0, 0.45), ("LEFT HERE", 0.19, 0, 0.14)], "#a59c88", "#2f2b28"), (1.3, 0.95, 0.42, [("ADA", 0.25, 0, 0.64), ("WE WENT ON", 0.165, 0, 0.38), ("TO THE COAST", 0.15, 0, 0.13)], "#8c9693", "#ddd6c4"), (0.95, 0.72, 0.34, [("LAWN IN CARE", 0.112, 0, 0.52), ("HOLDER", 0.13, 0, 0.29), ("ABSENT", 0.13, 0, 0.11)], "#b7b4a4", "#4a4a42"), (1.2, 0.72, 0.55, [("NO WORK", 0.25, 0, 0.39), ("PAST HERE", 0.18, 0, 0.12)], "#94805f", "#2f2b28")][i - 1]
    paint = dirty("words", tone, grime=0.12, dust=0.12); face = skin("plywood", tuple(1.9 * c for c in rgb(base)[:3]) if i != 3 else (1, 1, 1), 0.7, sat=0.45, grime=0.4, streaks=0.25, mud=0.15) if i != 3 else dirty("tin", base, rust=0.3, streaks=0.35, grime=0.35)
    board = kit.box((W, 0.022, H), (0, -0.03, foot), bevel=0.003, mat=face); kit.dent(board, 0.014, 2.1, i, 4); out = [board]; lean = (0.05, -0.07, 0.03, 0.09)[i - 1]
    if i == 3: steel = iron("#77807c", rust=0.5); out += [kit.pipe([(x, 0, -0.1), (x, 0, foot + H - 0.05)], 0.016, steel, False) for x in (-0.36, 0.36)] + [kit.box((W, 0.004, 0.1), (0, -0.045, foot + H - 0.1), bevel=0, mat=dirty("band", "#ad7a30", rust=0.2))]; lines = [(a, b, c, d - 0.06) for a, b, c, d in lines]; out += [*lettered(lines, (0, -0.046, foot), paint, i, 0.0, ())]
    else: out += [beam(r, (x, 0.01, -0.1), (x + r.normal(0, 0.03), 0.02, foot + H * r.uniform(0.9, 1.1)), look.stud, (0.07, 0.045), "#75695a", False) for x in (-W * 0.33, W * 0.33)] + lettered(lines, (0, -0.048, foot), paint, i)
    for o in out: o.matrix_world = Matrix.Rotation(lean, 4, "Y") @ Matrix.Rotation(-0.06, 4, "X") @ o.matrix_world
    return out + weeds_round(r, W, 0.1, 16, 0.42) + tufts(r, 6, (-W / 2, -0.15, W / 2, 0.0), 0.5, 95 + i)


def fence_papers():
    """The wire at the depot, with what people hung on it who were waiting for somebody."""
    r = np.random.default_rng(100); out = fence_wire(1); m = toned(ao=0.7); kit.weather(m, grime=0.22, dust=0.05, streaks=0.12); C, S, K, T = [], [], [], []
    for q in range(250):
        x = r.uniform(-1.85, 1.85); z = 0.42 + 1.08 * r.beta(2.2, 1.7); w, h = [(0.15, 0.21), (0.21, 0.15), (0.1, 0.15), (0.21, 0.29), (0.075, 0.12)][int(r.choice(5, p=[0.36, 0.14, 0.24, 0.1, 0.16]))]; y = -0.02 - 0.03 * r.random() - 0.05 * abs(math.sin(x * 1.7 + 1) * math.sin(z * 2)); tilt = r.normal(0, 0.16); lift = abs(r.normal(0, 0.18))
        paper = np.array(rgb(SHEETS[int(r.integers(0, 6))])) * r.uniform(0.72, 1.05); C.append((x, y - 0.02, z)); S.append((w, 0.003, h)); K.append(paper); T.append((-lift, tilt, r.normal(0, 0.12))); kind = r.random()
        if w > 0.12 and kind < 0.45: C.append((x + 0.1 * h * math.sin(tilt), y - 0.026 - 0.12 * h * lift, z + 0.14 * h)); S.append((w * 0.62, 0.003, h * 0.45)); K.append(np.array(rgb(FADED[int(r.integers(0, 5))])) * r.uniform(0.6, 0.95)); T.append(T[-1])
        if w > 0.12: [(C.append((x, y - 0.026, z - h * (0.2 + 0.11 * k))), S.append((w * (0.75 - 0.2 * (k == 2)), 0.003, 0.012)), K.append(np.array(rgb("#5d564a"))), T.append(T[-1])) for k in range(3)] if kind < 0.8 else None
    T = np.array(T); out.append(boxes(C, S, K, m, turn_m(T[:, 0], T[:, 1], T[:, 2]))); n = 46
    out.append(boxes(np.c_[r.uniform(-1.9, 1.9, n), -np.abs(r.normal(0.16, 0.16, n)), 0.012 + 0.03 * r.random(n)], np.array([(0.15, 0.21, 0.003), (0.1, 0.15, 0.003), (0.21, 0.15, 0.003)])[r.integers(0, 3, n)], shades(r, n, SHEETS, 0.2) * 0.8, m, turn_m(r.normal(0, 0.12, n), r.normal(0, 0.12, n), r.uniform(0, 6.28, n))))
    glass = kit.paint("jar", rgb("#7e8b86"), alpha=0.5); wax = dirty("wax", "#a89a7e", grime=0.3)
    for q, x in enumerate((-1.3, -1.12, -0.2, 0.75, 0.9, 1.45)): y = -0.24 - 0.07 * (q % 2); out += [kit.lathe([(0.036, 0.0), (0.04, 0.01), (0.04, 0.1), (0.032, 0.115)], (x, y, 0), mat=glass, seg=16), kit.cyl(0.03, 0.03 + 0.02 * (q % 3), (x, y, 0.004), mat=wax, seg=14)]
    return out


def sprayer():
    """The last crop had Keepsake on it. The tank leaks still."""
    r = np.random.default_rng(104); steel = iron("#77654a", rust=0.5); plastic = kit.paint("tank", rgb("#a7a48d")); kit.weather(plastic, grime=0.45, moss=0.0, mud=0.25, streaks=0.2, dust=0.35); crust = toned(ao=0.8); out = []; L, R = 0.98, 0.58
    prof = [(0.0, -L), (R * 0.55, -L), (R * 0.86, -L + 0.07), (R, -L + 0.2), (R, -0.36), (R * 0.965, -0.33), (R, -0.3), (R, 0.3), (R * 0.965, 0.33), (R, 0.36), (R, L - 0.2), (R * 0.86, L - 0.07), (R * 0.55, L), (0.0, L)]; tank = kit.lathe(prof, seg=44, mat=plastic); tank.data.transform(Matrix.Translation((0.15, 0, 1.22)) @ Matrix.Rotation(math.pi / 2, 4, "Y")); kit.dent(tank, 0.02, 1.7, 3); out.append(tank); out.append(kit.cyl(0.2, 0.1, (0.15, 0, 1.76), mat=dirty("lid", "#3f4240")))
    out += [kit.box((2.9, 0.09, 0.11), (0.1, y, 0.56), mat=steel) for y in (-0.42, 0.42)] + [kit.box((0.09, 0.95, 0.09), (x, 0, 0.57), mat=steel) for x in (-1.2, -0.4, 0.5, 1.45)] + [kit.pipe([(1.5, y, 0.6), (2.45, 0, 0.42)], 0.045, steel, False) for y in (-0.4, 0.4)] + [kit.pipe([(2.4, 0, 0.42), (2.4, 0, 0.0)], 0.035, steel, False), kit.pipe([(x, R * math.cos(a) * 1.02, 1.22 + R * 1.02 * math.sin(a)) for x in (-0.33,) for a in np.linspace(-0.4, math.pi + 0.4, 20)], 0.014, steel)]
    tyre = kit.paint("tyre", rgb("#45423e")); kit.weather(tyre, dust=0.5, mud=0.5); rim = iron("#8a6d3c", rust=0.4)
    for y in (-0.82, 0.82): w = kit.lathe([(0.30, -0.13), (0.44, -0.13), (0.5, -0.07), (0.5, 0.07), (0.44, 0.13), (0.30, 0.13)], seg=40, mat=tyre); w.data.transform(Matrix.Translation((-0.1, y, 0.44 if y > 0 else 0.4)) @ Matrix.Rotation(math.pi / 2, 4, "X")); d = kit.lathe([(0.0, -0.05), (0.2, -0.05), (0.3, -0.1), (0.31, 0.1)], seg=30, mat=rim); d.data.transform(Matrix.Translation((-0.1, y, 0.44 if y > 0 else 0.4)) @ Matrix.Rotation(math.pi / 2, 4, "X")); out += [cut(w), d]
    out.append(kit.pipe([(-0.1, -0.8, 0.42), (-0.1, 0.8, 0.42)], 0.045, steel, False))
    # folded booms at the tail with their nozzles
    bar = lambda p, q, rad=0.018: kit.pipe([p, q], rad, steel, False); X = -1.46; nozzle = dirty("nozzle", "#7a4a3c")
    out += [bar((X, -0.98, z), (X, 0.98, z)) for z in (0.72, 1.2)] + [bar((X, y, 0.72), (X, y, 1.2), 0.012) for y in (-0.98, -0.5, 0.0, 0.5, 0.98)] + [bar((-1.18, y, 0.6), (X, y, 0.74), 0.028) for y in (-0.42, 0.42)]
    for s in (-1, 1):
        for q, top in enumerate((2.5 + 0.06 * s, 2.15)):
            x = X - 0.09 * q; y = s * (0.98 - 0.36 * q); lean = s * (0.05 - 0.07 * q); at = lambda z, inner: (x, y + lean * (z - 0.7) - s * 0.2 * inner, z); steps = np.linspace(0.8, top, 7); out += [bar(at(0.7, k), at(top, k)) for k in (0, 1)] + [bar(at(steps[k], k % 2), at(steps[k + 1], 1 - k % 2), 0.009) for k in range(6)]
            out += [kit.cyl(0.015, 0.07, (x - 0.02, at(z, 0)[1], z), (0, -90, 0), mat=nozzle) for z in np.arange(0.95, top, 0.4)]
        out.append(bar((X, s * 0.8, 2.12), (X - 0.09, s * 0.6, 2.12), 0.016))
    hose = kit.paint("hose", rgb("#35373a")); kit.weather(hose, dust=0.4); out += [kit.pipe([(-0.7, -0.5, 0.8), (-1.0, -0.62, 0.62), (-1.3, -0.45, 0.9), (-1.45, -0.32, 1.4)], 0.022, hose), kit.pipe([(1.0, -0.3, 0.75), (1.3, -0.7, 0.3), (1.0, -1.0, 0.04), (0.5, -1.15, 0.03)], 0.02, hose)]
    ink = dirty("stencil", "#4c5650", grime=0.15, dust=0.15)
    for words, size, z in (("CROP COAT", 0.23, 0.12), ("WITH KEEPSAKE", 0.15, -0.14)):
        o = text(words, size, (0, 0, 0), (0, 0, 0), ink, 0.0); kit.dent(o, 0.0, 1, 0, 2)
        for v in o.data.vertices: a = 0.32 + (v.co.y + z) / R; v.co = (0.15 + v.co.x, -(R + 0.014) * math.cos(a), 1.22 + (R + 0.014) * math.sin(a))
        out.append(o)
    # the crust under the tap, the colour of the Glasswood before it has any light
    n = 520; a, d = r.uniform(0, 6.28, n), np.abs(r.normal(0, 0.55, n)); s = r.uniform(0.015, 0.06, (n, 1)) * [1, 0.8, 0.45] * np.exp(-0.5 * d)[:, None]; out.append(boxes(np.c_[0.95 + np.cos(a) * d * 1.3, -0.75 + np.sin(a) * d * 0.55, s[:, 2] * 0.3], s, shades(r, n, ["#7b867b", "#8d968a", "#68736a", "#a2a89a"], 0.15), crust, turn_m(r.normal(0, 0.5, n), r.normal(0, 0.5, n), r.uniform(0, 6.28, n))))
    drip = r.uniform(-0.25, 0.3, 60); out.append(boxes(np.c_[0.95 + drip, -0.42 - 0.05 * r.random(60), 0.62 + 0.2 * r.random(60)], np.c_[r.uniform(0.01, 0.03, 60), r.uniform(0.01, 0.03, 60), r.uniform(0.04, 0.16, 60)], shades(r, 60, ["#7b867b", "#8d968a", "#a2a89a"], 0.15), crust, turn_m(r.normal(0, 0.15, 60), r.normal(0, 0.15, 60), r.uniform(0, 6.28, 60))))
    return [o for o in out if o] + tufts(r, 26, (-1.6, -0.6, 0.2, 1.1), 0.42, 104) + tufts(r, 10, (1.9, -0.3, 2.6, 0.3), 0.4, 105)


def covered(kind):
    """People laid beside the road, under what was in the cars. Stones hold the cloth."""
    r = np.random.default_rng(110 + kind); look = Look(); out = []; stones = []
    cloths = [("#8f8b80", 0), ("#5f6b72", 1), ("#7b6552", 2)] if kind == 1 else [("#6d7264", 3)]
    for q, (color, s) in enumerate(cloths):
        m = dirty(f"cover{q}", color, mud=0.5, grime=0.5, dust=0.35, moss=0.08); x0 = (q - (len(cloths) - 1) / 2) * 1.05; long = (1.78, 1.7, 1.84, 1.75)[s]; side = r.normal(0, 0.03)
        def body(x, y): t = (y + long / 2) / long; w, h = np.interp(t, [0, 0.05, 0.13, 0.17, 0.24, 0.45, 0.55, 0.75, 0.93, 0.97, 1.0], [0.03, 0.09, 0.09, 0.08, 0.21, 0.19, 0.18, 0.13, 0.11, 0.08, 0.03]), np.interp(t, [0, 0.05, 0.12, 0.17, 0.25, 0.45, 0.6, 0.72, 0.9, 0.96, 1.0], [0.0, 0.14, 0.17, 0.11, 0.16, 0.14, 0.12, 0.12, 0.11, 0.18, 0.0]); return h * math.sqrt(max(0, 1 - min(1, abs(x - side) / (w * 1.5)) ** 2))
        def fn(u, v):
            x, y = (u - 0.5) * 0.98, (v - 0.5) * (long + 0.32); z = 0.0
            for dx, dy, k in ((0, 0, 1), (0.05, 0, 0.92), (-0.05, 0, 0.92), (0, 0.06, 0.94), (0, -0.06, 0.94)): z = max(z, body(x + dx, y + dy) * k)
            fold = kit.noise3(x * 5 + s * 9, y * 2.2, s) * 0.022 + kit.noise3(x * 13, y * 6, s) * 0.010; edge = 0.03 * kit.noise3(u * 7 + v * 5, s * 3); return (x + edge, y + edge, max(0.006, z + 0.018 + fold))
        o = kit.grid(fn, 66, 120, 0.006, m); g = Matrix.Translation((x0, r.normal(0, 0.05), 0)) @ Matrix.Rotation(r.normal(0, 0.05), 4, "Z"); o.matrix_world = g; out.append(o)
        for u, v in ((-0.47, 0.9), (0.46, 0.85), (-0.48, 0.1), (0.47, 0.0), (-0.46, -0.85), (0.45, -0.9), (0.0, 0.98)): p = g @ Vector((u + r.normal(0, 0.02), v + r.normal(0, 0.04), 0.03)); stones.append(p)
    n = len(stones); out.append(boxes([tuple(p) for p in stones], np.array([(0.215, 0.105, 0.065), (0.2, 0.19, 0.1), (0.13, 0.12, 0.08)])[r.integers(0, 3, n)], shades(r, n, ["#7f7a70", "#8d6654", "#6f6b62", "#93897a"], 0.12), look.brick, turn_m(r.normal(0, 0.08, n), r.normal(0, 0.08, n), r.uniform(0, 3.1, n))))
    boots = one_of("rubber_boots", "dirt", 0.35); out.append(set_down(boots, (1.05 if kind == 1 else 0.0) + 0.1, 1.22, 20)); kit.drop(boots)
    return out + tufts(r, 40 if kind == 1 else 20, (-1.65 if kind == 1 else -0.7, 0.85, 1.65 if kind == 1 else 0.7, 1.25), 0.34, 110 + kind) + tufts(r, 30 if kind == 1 else 14, (-1.7 if kind == 1 else -0.7, -1.2, 1.7 if kind == 1 else 0.7, -0.95), 0.5, 112 + kind)


def film_roll(seed, color, stand):
    """A silage bale in stretch film that tore open. What was inside went black."""
    r = np.random.default_rng(seed); R, L = 0.64, 1.18; phi = np.linspace(0, math.pi, 400); bow = lambda c: np.sign(c) * np.abs(c) ** 0.24; ax, ra = -L / 2 * bow(np.cos(phi)), R * bow(np.sin(phi)); s = np.r_[0, np.cumsum(np.hypot(np.diff(ax), np.diff(ra)))]; P, W = s[-1], 2 * math.pi * R
    def skin_at(off):
        def put(u, v):
            u, v = np.asarray(u, "f"), np.asarray(v, "f"); th = u / R; a, q = np.interp(v, s, ax), np.interp(v, s, ra); side = np.clip((q / R - 0.8) * 5, 0, 1); cx, cy = np.cos(th) * q, np.sin(th) * q
            wave = 0.016 * grain(cx * 2 + a, cy * 2 - a * 0.6 + 4, 1.9, seed); band = 0.011 * ((a / 0.17 + th / 6.283 + 0.12 * np.sin(th * 2)) % 1.0); pleat = 0.013 * np.sin(th * 19 + 3 * np.sin(th * 3)) * np.clip(q / R * 1.5, 0, 1); q = q + off + (band + wave) * side; a = a + np.sign(a) * (off + (pleat + wave) * (1 - side)); x, y = np.cos(th) * q, np.sin(th) * q
            if stand: return x * (1 + 0.05 * (a < 0)), y * (1 + 0.05 * (a < 0)), np.maximum(0.0, a + L / 2 - 0.02)
            z = np.maximum(y, -R * 0.9); return a, -x * np.where(z < 0, 1.05, 1.0), z + R * 0.9
        return put
    u0, v0 = (R * 5.35, P * 0.57) if stand else (R * 0.62, P * 0.6); tear = lambda U, V: np.minimum(np.hypot((U - u0) / 1.3, V - v0) - 0.25 - 0.10 * grain(U, V, 5, seed), np.where((V > v0) & (V < v0 + 0.62), np.abs(U - u0 - 0.17 - 0.2 * grain(V, 0 * V, 2.2, seed + 3)) - 0.05 * np.clip(1 - (V - v0) / 0.62, 0, 1), 9))
    film = kit.paint(f"film{seed}", rgb(color), vary=0.03); kit.weather(film, grime=0.3, streaks=0.3, mud=1.0, dust=0.34, salt=0.08); black = skin("brown_mud_02", (0.62, 0.56, 0.48), 1.3, bump=1.6, sat=0.45); o = sheet(tear, W, P, 0.022, film, 0.0, skin_at(0.0), "film"); core = sheet(lambda U, V: 1 + 0 * U, W, P, 0.05, black, 0.0, skin_at(-0.045), "rot"); kit.dent(core, 0.022, 6, seed); out = [o, core]
    at = skin_at(0.004); mid = Vector((0, 0, L / 2 if stand else R * 0.9)); flaps = []
    for q, b in enumerate((-2.7, -2.2, -1.75, -1.2, -0.6, 0.9) if stand else (2.0, 2.5, 3.0, 3.5, 4.0, 0.7)):
        d = r.uniform(0.26, 0.31); p = Vector([float(c) for c in at(u0 + math.cos(b) * d * 1.3, v0 + math.sin(b) * d)]); n = (p - mid) * Vector((1, 1, 0.4)) if stand else (p - mid) * Vector((0.2, 1, 1)); n.normalize(); w, long = r.uniform(0.07, 0.19), r.uniform(0.12, 0.4) * (0.35 if q == 5 else 1); t = n.cross(Vector((0, 0, 1))).normalized()
        flaps.append(kit.grid(lambda u, k: p + n * (0.012 + 0.07 * math.sin(min(1, k * 1.4) * 2.6) + 0.02 * math.sin(k * 9 + q)) + t * ((u - 0.5) * w * (1 - 0.65 * k) + 0.03 * k * math.sin(q * 2.1)) + Vector((0, 0, -long * k)), 4, 12, 0.003, film))
    straw = []
    for q in range(70): p = Vector([float(c) for c in skin_at(-0.04)(u0 + r.normal(0, 0.15), v0 + r.normal(0, 0.13))]); n = ((p - mid) * (Vector((1, 1, 0.2)) if stand else Vector((0.2, 1, 1)))).normalized(); e = n + Vector(r.normal(0, 0.7, 3)); g = r.uniform(0.05, 0.17); straw.append(([np.array(p), np.array(p + e * g * 0.6), np.array(p + e * g + Vector((0, 0, -0.5 * g)))], [0.004, 0.003, 0.002]))
    ooze = dirty("ooze", "#3d3a2c", grime=0.2, dust=0.0); foot = Vector([float(c) for c in at(u0, v0)]); pool = sheet(lambda U, V: 0.42 - np.hypot((U - 0.9) / 1.7, V - 0.5) + 0.14 * grain(U, V, 3, seed), 1.8, 1.0, 0.03, ooze, 0.0, lambda u, v: (u - 0.9 + foot.x, v - 0.5 - (R if stand else R * 0.95) - 0.02, 0 * u + 0.006), "ooze")
    return [*out, *flaps, nat.tubes(straw, toned(ao=0.6), "#6d6350"), pool] + weeds_round(r, 1.25, 1.2, 12, 0.35)


def faded(color, bleached):
    """A plastic sheet: pale where the sun falls on it, dirty at the hem."""
    m = kit.paint("tarp", rgb(color), vary=0.08); t = kit.Tree(m); c = kit.principled(m).inputs["Base Color"]; at = t.node("TexCoord", 3); up = t.xyz(t.node("NewGeometry", 1), 2)
    t.put(c, t.mix(t.mul(t.ramp(t.math("ADD", up, t.mul(t.math("SUBTRACT", t.noise(at, 3.0), 0.5), 0.7)), 0.25, 0.95), 0.85), t.source(c), (*rgb(bleached), 1)))
    kit.weather(m, dust=0.34, grime=0.34, mud=0.62); return m


def pressed(cloth, level, seed, n=84):
    """Pulls the top of a `kit.drape` flat at `level` and lays the straight creases of its folding into the sheet."""
    me = cloth.data; me.update(); normals = [w.normal.copy() for w in me.vertices]
    for w, a in zip(me.vertices, normals):
        c = w.co; u, v = (w.index % (n + 1)) / n, (w.index // (n + 1)) / n
        k = min(1.0, max(0.0, (c.z - level + 0.24) / 0.12)); c.z += k * 0.92 * (level + 0.05 * kit.noise3(c.x * 1.3 + seed, c.y * 1.3) - c.z)
        c += a * 0.035 * max(0.0, 1 - min(abs(u - k) for k in (0.2, 0.4, 0.6, 0.8)) * n / 1.3, 1 - min(abs(v - k) for k in (0.34, 0.67)) * n / 1.3)
    me.update()


def strap(cloth, column, n=84):
    """A flat strap from hem to hem over a draped sheet."""
    vs = cloth.data.vertices; line = [vs[row * (n + 1) + column] for row in range(0, n + 1, 2)]
    return kit.pipe([tuple(w.co + w.normal * 0.012) for w in line], 0.017, kit.paint("strap", rgb("#77746b"), vary=0.1))


def hay_tarp():
    """Square bales that somebody meant to come back for."""
    r = np.random.default_rng(130); parts = bale(1.04, 0.82, 0.8, 3, None, 14, 12000, 0.01, 0.8, ["#ddd4c2", "#c4bba9", "#efe6d5", "#a89f8e"]); stack = []
    for lay in (0, 1):
        for x in (-1, 0, 1):
            for y in (-0.5, 0.5):
                if lay and x == 1 and y < 0: continue
                m = Matrix.Translation((x * 1.12 + r.normal(0, 0.03), y * 0.86 + r.normal(0, 0.02), lay * 0.76)) @ Matrix.Rotation(r.normal(0, 0.03) + math.pi * r.integers(0, 2), 4, "Z")
                for p in parts if (x, y, lay) == (1, -0.5, 0) else parts[:1]: o = kit.copy(p); o.data.transform(m); stack.append(o)
    kit.drop(*parts); blue = faded("#5f7280", "#9da4a5"); cloth = kit.drape(stack, (3.72, 2.06), (0, 0), 0.12, 84, 0.035, 5, blue, "tarp")
    for o in stack: c = sum((w.co for w in o.data.vertices), Vector()) / len(o.data.vertices); o.data.transform(Matrix.Translation(c) @ Matrix.Scale(0.96, 4) @ Matrix.Translation(-c))
    for w in cloth.data.vertices:
        c = w.co; k = max(0.0, 1 - math.hypot((c.x - 1.86) / 1.25, (c.y + 1.03) / 0.95)) ** 1.1; c.z += 0.07 + k * (0.62 + 0.06 * math.sin(c.x * 14)); c.x -= k * 0.34; c.y += k * 0.62
    pressed(cloth, 1.62, 5); source = ph("old_tyre", 0.62, 0); out = [cloth, *(strap(cloth, i) for i in (30, 51))]
    for x, y, z in ((-1.1, -0.2, 1.62), (0.05, 0.28, 1.63), (0.62, -0.42, 1.6)): t = kit.copy(source); t.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(r.uniform(0, 6), 4, "Z") @ Matrix.Rotation(math.pi / 2 + r.normal(0, 0.05), 4, "X") @ Matrix.Translation((0, 0, -0.31))); out.append(t)
    kit.drop(source); rope = kit.paint("rope", rgb("#a49a80")); out.append(kit.pipe([(1.62, -0.9, 0.95), (1.7, -1.05, 0.5), (1.55, -1.25, 0.06), (1.85, -1.4, 0.012), (2.05, -1.25, 0.012), (1.9, -1.1, 0.012)], 0.009, rope))
    return stack + out + [blades(int(r.integers(16, 50)), (r.uniform(-1.8, 1.9), -1.0 - abs(r.normal(0, 0.16))), 0.16, (0.05, 0.2), (0.004, 0.007), (0.8, 2.6), 0.9, ["#8d887a", "#6f6b5e", "#a19c8b"], seed=1300 + q, seg=4, root=0.2) for q in range(18)] + weeds_round(r, 3.4, 1.8, 24, 0.4)


STOPS = ["TETHER", "LOWWATER", "GLASSWOOD", "CINDER", "HALFWAY"]


def terminus():
    """The pylon at the last stop of route 9. One tube in it still burns."""
    r = np.random.default_rng(131); steel = iron("#59605f", rust=0.45); frame = dirty("frame", "#2f4b49", rust=0.35, streaks=0.4, grime=0.3); white = dirty("enamel", "#b9b8ac", rust=0.22, streaks=0.42, grime=0.3); red = dirty("signal", "#9c3427", rust=0.15, grime=0.25); ink = dirty("ink", "#33342f", grime=0.1, dust=0.1); out = []
    slab = kit.box((0.96, 0.96, 0.36), (0, 0, 0), bevel=0.03, mat=concrete()); kit.dent(slab, 0.02, 3, 4, 3); out += [slab, kit.box((0.42, 0.42, 0.03), (0, 0, 0.36), bevel=0.004, mat=steel)] + [kit.cyl(0.018, 0.05, (x, y, 0.39), mat=steel, seg=8) for x in (-0.16, 0.16) for y in (-0.16, 0.16)]
    out += [kit.box((0.13, 0.13, 5.0), (x, 0.03, 0.36), bevel=0.012, mat=steel) for x in (-0.3, 0.3)] + [kit.box((0.5, 0.07, 0.07), (0, 0.03, z), bevel=0.006, mat=steel) for z in (0.8, 1.5)]
    # the board with the stops
    W, z0, H = 1.72, 2.05, 2.5; out += [kit.box((W, 0.2, H), (0, 0, z0), bevel=0.02, mat=frame), kit.box((W - 0.12, 0.02, H - 0.12), (0, -0.105, z0 + 0.06), bevel=0.003, mat=white), kit.box((W - 0.12, 0.022, 0.62), (0, -0.108, z0 + 0.06), bevel=0.002, mat=red)]; kit.dent(out[-2], 0.008, 2.0, 3, 3)
    for q, name in enumerate(STOPS):
        z = z0 + 2.06 - 0.31 * q; t = text(name, 0.235, (0, 0, 0), (0, 0, 0), ink, 0.002); w = t.dimensions.x; kit._done(t, (-0.5 + w / 2, -0.119, z), (90, 0, 0), None, None); out += [t, kit.cyl(0.045, 0.012, (-0.64, -0.112, z + 0.085), rot=(90, 0, 0), mat=ink, seg=16)]
        o = kit.box((w + 0.16, 0.006, 0.036), (-0.5 + w / 2, -0.124, 0), bevel=0, mat=red); o.data.transform(Matrix.Translation((0, 0, z + 0.07)) @ Matrix.Translation((-0.5 + w / 2, 0, 0)) @ Matrix.Rotation(r.normal(0, 0.045), 4, "Y") @ Matrix.Translation((0.5 - w / 2, 0, 0))); out.append(o)
    out += [kit.box((0.022, 0.012, 1.5), (-0.64, -0.112, z0 + 0.72), bevel=0, mat=ink)]; out += [kit._done(text(a, k, (0, 0, 0), (0, 0, 0), white, 0.003), (0, -0.124, z0 + z), (90, 0, 0), None, None) for a, k, z in (("END OF", 0.24, 0.41), ("THE ROUTE", 0.27, 0.13))]
    # the lit nine: light falls off from the one tube on the right
    C, R = z0 + H + 0.74, 0.7; ring = kit.lathe([(R - 0.1, -0.15), (R + 0.02, -0.15), (R + 0.05, -0.1), (R + 0.05, 0.1), (R + 0.02, 0.13), (0.0, 0.13)], seg=64, mat=red); ring.data.transform(Matrix.Translation((0, 0, C)) @ Matrix.Rotation(-math.pi / 2, 4, "X")); out += [ring, kit.box((0.5, 0.1, 0.16), (0, 0, z0 + H - 0.02), bevel=0.01, mat=steel)]
    hole = lambda U, V: np.hypot((U - 0.27) / 0.9, V - 0.42) - 0.17 - 0.05 * grain(U, V, 6, 3); n = 22; step = 2 * (R - 0.09) / n
    for q in range(n):
        x0 = -(R - 0.09) + q * step; g = 0.05 + 0.95 * math.exp(-((x0 + step / 2 - 0.3) / 0.24) ** 2); m = kit.paint(f"face{q}", rgb("#d3d8d4") if g > 0.5 else rgb("#b4b5aa"), glow=round(g, 2)) if g > 0.12 else dirty(f"face{q}", "#b4b5aa", grime=0.3)
        f = lambda U, V: np.minimum((R - 0.09) - np.hypot(U + x0, V - (R - 0.09)), hole(U + x0 + R - 0.09, V)); o = sheet(f, step * 1.02, 2 * (R - 0.09), 0.014, m, 0.0, lambda u, v: (u + x0, 0 * u - 0.12, v + C - (R - 0.09)), "face"); out.append(o)
    dark = kit.paint("inside", rgb("#3a3d3a")); back = kit.cyl(R - 0.08, 0.01, (0, 0, 0), mat=dark, seg=40); back.data.transform(Matrix.Translation((0, 0.05, C)) @ Matrix.Rotation(math.pi / 2, 4, "X")); out.append(back); out += [kit.cyl(0.02, 0.9, (-0.33, -0.05, C - 0.45), mat=dirty("dead tube", "#a9aca6", soot=0.3), seg=10)]
    nine = text("9", 1.02, (0, 0, 0), (0, 0, 0), dirty("nine", "#34312d", grime=0.1, dust=0.05), 0.012); kit._done(nine, (0.03, -0.135, C - 0.4), (90, 0, 0), None, None); out.append(nine)
    out += [kit.cable((-0.7, 0.05, C + 0.1), (-0.62, -0.13, z0 + 1.9), 0.5, 0.012, ink), kit.box((0.34, 0.12, 0.46), (0, -0.06, 0.98), bevel=0.012, mat=frame), kit.box((0.26, 0.01, 0.36), (0, -0.125, 1.03), bevel=0, mat=white)]
    for o in out[7:]: o.matrix_world = Matrix.Rotation(0.022, 4, "Y") @ o.matrix_world
    return out + weeds_round(r, 1.0, 1.0, 26, 0.5) + tufts(r, 8, (-0.7, 0.4, 0.7, 0.75), 0.55, 131)


def reflector_posts():
    """Five posts along a road edge. One was hit, one is gone."""
    r = np.random.default_rng(132); white = dirty("post", "#c3c4bd", mud=0.35, grime=0.35, streaks=0.2); black = dirty("band", "#3a3a38"); lens = kit.paint("reflector", rgb("#d23a28"), glow=0.35); out = []
    for q, x in enumerate((-2.4, -1.2, 0.0, 1.2, 2.4)):
        if q == 3: out += [kit.box((0.11, 0.045, 0.09), (x, 0, 0), bevel=0.004, mat=white)]; continue
        tilt = {1: 62}.get(q, 0); H = 1.02; body = [kit.box((0.12, 0.05, H), (0, 0, 0), bevel=0.016, mat=white), kit.box((0.124, 0.054, 0.2), (0, 0, 0.7), bevel=0.012, mat=black), kit.box((0.055, 0.012, 0.15), (0, -0.031, 0.725), bevel=0.004, mat=lens)]; lean = Matrix.Rotation(r.normal(0, 0.05), 4, "Y") @ Matrix.Rotation(r.normal(0, 0.04), 4, "X")
        for o in body:
            if tilt:
                kit.dent(o, 0.0, 1, 0, 5) if o is body[0] else None
                for w in o.data.vertices: c = w.co; a = math.radians(tilt) * min(1.0, max(0.0, (c.z - 0.24) / 0.16)); z = c.z - 0.24; w.co = Vector((c.x * math.cos(a) + max(0, z) * math.sin(a), c.y - 0.1 * max(0, z), 0.24 + (max(0, z) * math.cos(a) - c.x * math.sin(a) if z > 0 else z)))
            o.data.transform(Matrix.Translation((x, 0, -0.02)) @ lean); out.append(o)
    return out + tufts(r, 16, (-2.7, -0.1, 2.7, 0.12), 0.42, 132)


def garden_lamp(lying):
    """A lamp that charges by day and lights a lawn nobody crosses."""
    r = np.random.default_rng(140 + lying); steel = dirty("steel", "#6d6f6e", rust=0.35, mud=0.3); cap = dirty("cap", "#4a4c4c", rust=0.2, dust=0.45); cell = kit.paint("cell", rgb("#26303f")); milk = kit.paint("milk", rgb("#d5e0f0"), glow=0.9); tin = kit.paint("tin", rgb("#8d918f"), metal=0.6)
    out = [kit.cyl(0.016, 0.36, seg=12, mat=steel), kit.cyl(0.05, 0.03, (0, 0, 0.33), seg=20, mat=cap), kit.cyl(0.066, 0.13, (0, 0, 0.36), r2=0.075, seg=20, mat=milk), *(kit.box((0.008, 0.008, 0.13), (0.074 * math.cos(a), 0.074 * math.sin(a), 0.36), (0, 0, math.degrees(a)), bevel=0.001, mat=cap) for a in (0.4, 1.97, 3.54, 5.11)),
           kit.lathe([(0.001, 0.555), (0.06, 0.55), (0.125, 0.5), (0.13, 0.485), (0.08, 0.49)], seg=28, mat=cap), kit.box((0.1, 0.1, 0.012), (0, 0, 0.55), bevel=0.003, mat=tin), kit.box((0.086, 0.086, 0.004), (0, 0, 0.562), bevel=0.0, mat=cell)]
    pose = Matrix.Translation((-0.2, -0.16, 0.11)) @ Matrix.Rotation(0.62, 4, "Z") @ Matrix.Rotation(math.radians(86), 4, "Y") if lying else Matrix.Rotation(0.12, 4, "Y") @ Matrix.Rotation(0.06, 4, "X")
    for o in out: o.data.transform(pose)
    return out + tufts(r, 5, (-0.25, -0.2, 0.2, 0.0) if lying else (-0.09, -0.07, 0.09, 0.07), 0.26, 140 + lying)


TRACES = {"garden_lamp_1": (lambda: garden_lamp(0), 0), "garden_lamp_2": (lambda: garden_lamp(1), 0), "bale_wrapped_1": (lambda: film_roll(121, "#bfc0b8", False), 0), "bale_wrapped_2": (lambda: film_roll(122, "#838e84", True), 0), "hay_tarp": (hay_tarp, 0), "terminus_sign": (terminus, 0), "reflector_posts": (reflector_posts, 0),
          "chairs_waiting": (chairs_waiting, 0), "water_queue_1": (water_queue, 0), "water_queue_2": (water_queue, 270), "graves_1": (lambda: graves(1), 0), "graves_2": (lambda: graves(2), 0), "eviction_1": (lambda: eviction(1), 0), "eviction_2": (lambda: eviction(2), 0),
          **{f"yard_sign_{i + 4 * k}": (lambda i=i: yard_sign(i), 270 * k) for k in (0, 1) for i in (1, 2, 3, 4)}, "fence_papers_1": (fence_papers, 0), "fence_papers_2": (fence_papers, 270), "sprayer": (sprayer, 0), "covered_1": (lambda: covered(1), 0), "covered_2": (lambda: covered(2), 0)}


def traces(only=None, path="art/props/verge_traces"):
    kit.reset(); s = kit.Sheet(path, quality=84)
    for id in only or TRACES: put(s, id, *TRACES[id])
    s.save()


# ---------------------------------------------------------------- things that move

def group(objs):
    e = bpy.data.objects.new("pivot", None); bpy.context.scene.collection.objects.link(e)
    for o in objs: o.parent = e
    return e


def sprinkler(s):
    """An impact head that ticks through half a turn and swings back."""
    r = np.random.default_rng(31); brass = kit.paint("brass", rgb("#8d7443"), metal=1); kit.weather(brass, grime=0.4, rust=0.15); steel = kit.paint("stake", rgb("#6d6c66"), metal=1); kit.weather(steel, rust=0.6); base = [kit.pipe([(0, 0, 0), (0, 0, 0.34)], 0.014, steel), kit.pipe([(-0.16, 0.05, 0.012), (0, 0, 0.05), (0.15, 0.07, 0.012)], 0.01, steel), kit.pipe([(0, 0, 0.05), (0.02, -0.16, 0.012)], 0.01, steel), kit.pipe([(0, 0, 0.06), (-0.2, 0.2, 0.02), (-0.5, 0.25, 0.015), (-0.8, 0.5, 0.015)], 0.014, kit.paint("hose", rgb("#4c5a44"))), *[blades(26, (r.normal(0, 0.14), r.normal(0, 0.14)), 0.08, (0.1, 0.32), seed=q + 310) for q in range(5)]]
    head = [kit.cyl(0.02, 0.06, (0, 0, 0.33), mat=brass), kit.pipe([(0, 0, 0.375), (0.09, 0, 0.415)], 0.013, brass)]; arm = [kit.pipe([(-0.06, 0, 0.41), (0.0, 0, 0.425), (0.1, 0, 0.43), (0.115, 0, 0.415)], 0.007, brass), kit.ball(0.016, (-0.065, 0, 0.41), mat=brass)]; water = toned(ao=0.0); n = 18; first = len(s.frames)
    H = group(head); A = group(arm)
    for i in range(n):
        go = i < 14; yaw = -0.5 - (i / 14 * 3.0 if go else 3.0 * (1 - (i - 13) / 5)); H.rotation_euler.z = yaw; A.rotation_euler.z = yaw + (0.55 if i % 2 else 0.0); q = np.random.default_rng(i); m = 300 if go else 130; t = q.random(m) ** 0.75; v = q.uniform(0.82, 1.06, m) * (1.0 if go else 0.7); spread = q.normal(0, 0.05, m) * (0.3 + t); reach = 2.3 * v * t; z = 0.42 + reach * 0.62 - 0.33 * reach ** 2; lag = 0.16 * t * (1 if go else -1.6); a = yaw + spread + lag
        keep = z > 0.01; reach, z, a, t = reach[keep], z[keep], a[keep], t[keep]; slope = np.arctan(0.62 - 0.66 * reach); L = 0.10 * (1 - 0.55 * t); w = 0.0022 + 0.0014 * t; col = np.array(rgb("#8a8f90")) * q.uniform(0.6, 1.1, (len(t), 1)); drops = boxes(np.c_[np.cos(a) * reach, np.sin(a) * reach, z], np.c_[L, w, w], col, water, turn_m(0 * a, -slope, a)); k = 34; sp = q.uniform(1.0, 2.35, k); sa = yaw + q.normal(0, 0.2, k); splash = boxes(np.c_[np.cos(sa) * sp, np.sin(sa) * sp, q.uniform(0.01, 0.07, k)], (0.007, 0.007, 0.007), [rgb("#7f8485")] * k, water)
        s.add(kit.shoot([*base, H, A, drops, splash])[0]); kit.drop(drops, splash)
    s.anims["sprinkler"] = {"first": first, "n": n, "dirs": 1, "fps": 9, "loop": True}; kit.drop(*base, H, A)


def swing_set(s):
    r = np.random.default_rng(33); steel = iron("#7d6a5c", rust=0.55); chain = toned(ao=0.4); seat_m = kit.paint("seat", rgb("#6e4a3a")); kit.weather(seat_m, dust=0.4, grime=0.4, fade=0.7); H = 2.12; still = [kit.pipe([(-1.6, 0, H), (0, 0, H - 0.03), (1.6, 0, H + 0.01)], 0.038, steel)]
    for x in (-1.55, 1.55): still += [kit.pipe([(x, 0, H), (x * 1.06, y, 0)], 0.03, steel, False) for y in (-0.72, 0.72)] + [kit.pipe([(x * 1.035, -0.42, 0.88), (x * 1.035, 0.42, 0.88)], 0.018, steel, False)]
    still += [blades(int(r.integers(14, 50)), (x + r.normal(0, 0.14), y + r.normal(0, 0.12)), 0.1, (0.15, 0.55), seed=q + 330, heads=0.1) for q in range(18) for x, y in (((-1.62, -0.72), (1.62, -0.72), (1.62, 0.72), (-1.62, 0.72))[q % 4],)] + [scatter(r, (0.0, 0.0), (1.1, 0.3), 14, [(0.05, 0.04, 0.01)], ["#6d5c40"], toned())]
    def seat(x, L, one=False): pts = [([np.array([x + k * 0.2, 0, z]) for z in np.linspace(0, -L, 24)], [0.0075 if q % 2 else 0.0045 for q in range(24)]) for k in ((-1, 1) if not one else (-1,))]; c = nat.tubes(pts, chain, "#77706a", "#77706a"); b = kit.grid(lambda u, v: (x - 0.21 + 0.42 * u, -0.075 + 0.15 * v, -L - 0.045 * math.sin(u * math.pi)), 14, 5, 0.018, seat_m); b = b if not one else kit._done(b, (0, 0, 0)); return [c, b]
    a = group(seat(-0.72, 1.62)); a.location.z = H - 0.04; two = seat(0.72, 1.62, True); two[1].data.transform(Matrix.Translation((0.52, 0, -1.62)) @ Matrix.Rotation(math.radians(76), 4, "Y") @ Matrix.Translation((-0.52, 0, 1.62))); b = group(two); b.location.z = H - 0.03; loose = nat.tubes([([np.array([0.92, 0.01, H - 0.03 - z]) for z in np.linspace(0, 0.5, 9)], [0.0065] * 9)], chain, "#77706a", "#77706a"); n = 18
    def pose(i): t = i / n * 2 * math.pi; a.rotation_euler.x = 0.17 * math.sin(t); b.rotation_euler.x = 0.05 * math.sin(t + 1.1); b.rotation_euler.y = 0.03 * math.sin(t + 2)
    s.anim("swing_set", [*still, loose, a, b], n, pose, fps=7, dirs=1); kit.drop(*still, loose, a, b)


def windpump(s):
    r = np.random.default_rng(35); steel = skin("rusty_metal_02", (0.68, 0.7, 0.7), 0.7, grime=0.25); vane_m = kit.paint("vane", rgb("#9aa09c"), metal=0.6); kit.weather(vane_m, rust=0.5, streaks=0.4, grime=0.3); Z = 7.6; still = []; leg = lambda sx, sy, z: Vector((0.95 * sx * (1 - z / Z * 0.86), 0.95 * sy * (1 - z / Z * 0.86), z)); order = [(1, 1), (1, -1), (-1, -1), (-1, 1), (1, 1)]
    for k in order[:-1]: still.append(kit.pipe([tuple(leg(*k, 0)), tuple(leg(*k, Z))], 0.032, steel, False)); still.append(kit.box((0.3, 0.3, 0.12), (0.95 * k[0], 0.95 * k[1], 0), mat=skin("damaged_concrete_floor", (1.2, 1.19, 1.15), 0.6) if k == (1, 1) else still[1].data.materials[0]))
    zs = [0.0, 1.7, 3.2, 4.5, 5.6, 6.6, 7.4]
    for z0, z1 in zip(zs, zs[1:]):
        for p, q in zip(order, order[1:]): still += [kit.pipe([tuple(leg(*p, z1)), tuple(leg(*q, z1))], 0.018, steel, False), kit.pipe([tuple(leg(*p, z0)), tuple(leg(*q, z1))], 0.010, steel, False), kit.pipe([tuple(leg(*q, z0)), tuple(leg(*p, z1))], 0.010, steel, False)]
    still += [kit.pipe([(0, 0, 0), (0, 0, Z)], 0.022, steel, False), kit.cyl(0.16, 0.5, mat=steel), kit.pipe([(0, 0, 0.42), (0.5, -0.25, 0.42), (0.62, -0.3, 0.3)], 0.03, steel), kit.box((0.75, 0.75, 0.04), (0, 0, 6.6), mat=steel)]
    top = Matrix.Translation((0, 0, Z + 0.15)) @ Matrix.Rotation(math.radians(-62), 4, "Z"); tail = [kit.box((0.5, 0.2, 0.26), (0, 0, -0.13), bevel=0.04, mat=steel), kit.pipe([(-0.2, 0, 0.05), (-1.75, 0, 0.12)], 0.02, steel, False), kit.pipe([(-0.2, 0, -0.08), (-1.4, 0, 0.0)], 0.014, steel, False)]; tail.append(kit._done(sheet(lambda u, v: np.minimum(0.4 + grain(u, v, 2, 4) * 0.3, np.minimum(v - 0.18 * (1 - u), 0.85 - 0.18 * (1 - u) - v) + 0.02), 1.0, 0.85, 0.04, vane_m, 0.006, lambda u, v: (-1.45 - u, 0 * u, v - 0.32)), (0, 0, 0)))
    n = 14; blade = []
    for q in range(n): b = kit.grid(lambda u, v: ((u - 0.5) * (0.12 + 0.20 * v), 0.05 * math.sin(u * math.pi) - 0.5 * (u - 0.5) * (0.12 + 0.20 * v), 0.42 + 0.8 * v), 5, 8, 0.005, vane_m); b.data.transform(Matrix.Rotation(q * 2 * math.pi / n, 4, "Y")); blade.append(b)
    blade += [kit.pipe([(R * math.sin(a), -0.03, R * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 41)], 0.011, steel, False) for R in (0.55, 1.05)] + [kit.pipe([(0, 0, 0), (1.05 * math.sin(a), -0.03, 1.05 * math.cos(a))], 0.012, steel, False) for a in np.arange(0, 6.28, 2 * math.pi / 7)] + [kit.cyl(0.09, 0.14, (0, 0.07, 0), (90, 0, 0), mat=steel)]
    for o in blade: o.data = o.data if o.type == "MESH" else o.data
    rotor = group(blade); hub = group(tail); hub.matrix_world = top; seat = top @ Matrix.Translation((0.42, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"); still += [blades(int(r.integers(14, 50)), (0.95 * x + r.normal(0, 0.16), 0.95 * y + r.normal(0, 0.16)), 0.1, (0.2, 0.65), seed=q + 350, heads=0.15) for q in range(20) for x, y in (order[q % 4],)]; m = 7
    def pose(i): rotor.matrix_world = seat @ Matrix.Rotation(-i / m * 2 * math.pi / n, 4, "Y")
    s.anim("windpump", [*still, hub, rotor], m, pose, fps=6, dirs=1); kit.drop(*still, hub, rotor)


def moving():
    kit.reset(); s = kit.Sheet("art/props/verge_moving", quality=82)
    for make in (sprinkler, swing_set, windpump):
        try: make(s); print("drawn", make.__name__, flush=True)
        except Exception: print("FAULT", make.__name__); traceback.print_exc()
    s.save()


if __name__ == "__main__":
    for job in kit.args() or ["houses", "places", "small", "traces", "moving"]:
        if job.startswith("house_"): houses([job], f".build/look/verge_{job}")
        else: globals()[job]()

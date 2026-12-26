"""Draws people. `tools/heavy blender -b --factory-startup -P forge/people.py -- warden_m [--preview [--every]] [--only=idle,walk]`"""
import json, math, sys, traceback; from pathlib import Path; sys.path.insert(0, __file__.rsplit("/", 1)[0])
from mathutils import Matrix, Vector

import bmesh
import bpy
import numpy as np

import gear, homeward, kit, moves
from body import Body, at
from gear import ARMS, LEGS, TORSO, Tailor, dye, fabric, fix, metal
from kit import rgb

SKIN = dict(gain=0.62, grime=0.35, dust=0.10)


def head_at(b): h = b.head["Head"]; return (-h.y / b.tall, 0.0, h.z / b.tall)


def hat(b, obj, r, place, rot=(0, 0, 0), dome=False):
    """Puts a cap or helmet of radius r on the head and tucks the hair and skull inside it."""
    me = b.mesh.data; co = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); c = np.array(at(*place) * b.tall); r = r * b.tall; q = co - c; ok = q[:, 2] > -0.02 * r
    if dome: far = np.linalg.norm(q / np.array([0.93, 1.08, 0.98]), axis=1) / (0.86 * r); q[ok] /= np.maximum(far, 1)[ok, None]
    else: far = np.hypot(q[:, 0], q[:, 1]) / (0.88 * r); q[ok, :2] /= np.maximum(far, 1)[ok, None]; q[ok, 2] = np.minimum(q[ok, 2], 0.44 * r)
    me.vertices.foreach_set("co", (q + c).astype("f").ravel()); me.update(); kit.rest(b.mesh); return fix(b, obj, "Head", place, rot)


# ---------------------------------------------------------------- classes

def warden(b, t, M, f):
    """Riot plate over a long canvas coat, a car door on the arm. Ochre."""
    for kind in b.mats:
        if kind != "head": dye(b, kind, rgb("#4d4a40"), 0.75, 0.55, 0.5, 1.15, floor=0.55, grime=0.35, dust=0.35, mud=0.4)
    dye(b, "head", sat=0.8, **SKIN); coat = fabric("coat", rgb("#6a5f45"), 0.6, 1.0, rgb("#7d5a35"), mud=0.5, seed=1 + f)
    t.wrap("skirt", coat, 1.00, 0.50, 0.03, front=24 if f else 46, flare=0.16, folds=0.014, waves=8, seed=2 + f, slope=lambda a: 0.03 * np.sin(np.radians(a * 3)))
    t.shell("sleeves", coat, ("L UpperArm", "R UpperArm", "L Clavicle", "R Clavicle"), 0.022, thick=0.004)
    M["pad"] = metal("pad", rgb("#3d3f3c"), 0.25, 0.9, 0.5, 6.0); plate = metal("plate", rgb("#7c6a45"), 0.5, 0.8, 0.5, 2.0); t.shell("plate", M["canvas"], TORSO, 0.034, 1.02, 1.50, 0.3, cut=lambda x, y, z: z < 1.40 or (y > 0.02 and z < 1.485))
    for z, w in ((1.33, 0.30), (1.23, 0.32), (1.13, 0.30)): t.hang(kit.box((w, 0.022, 0.092), (0, -0.012, -0.046), bevel=0.008, mat=plate), 0, z, "Spine1", 0.012)
    if f: [t.hang(kit.box((w, 0.030, h), (0, -0.015, -h / 2), bevel=0.010, mat=M["pad"]), 180, z, "Spine2", -0.014) for z, w, h in ((1.425, 0.25, 0.105), (1.312, 0.27, 0.105), (1.199, 0.24, 0.090))]
    for s, o in (("L", 1), ("R", -1)):
        pad = kit.grid(lambda u, v: (0.108 * np.sin((u - 0.5) * 2.9) * np.sin(0.42 + 1.15 * v), -0.108 * np.cos((u - 0.5) * 2.9) * np.sin(0.42 + 1.15 * v), 0.080 * np.cos(0.42 + 1.15 * v) - 0.060 * v), 18, 9, 0.012, M["pad"], 60); pad = kit.join([pad], "pad"); sh = b.head[f"{s} UpperArm"]
        pad.data.transform(Matrix.Translation(sh + Vector((0.004 * o, 0, 0.022))) @ Matrix.Rotation(np.radians(-30 * o), 4, "Y") @ Matrix.Rotation(np.radians(90 * o), 4, "Z")); b.bind(pad, f"{s} UpperArm"); pad.vertex_groups[0].add(range(len(pad.data.vertices)), 0.5, "REPLACE"); pad.vertex_groups.new(name="Bip01 " + f"{s} Clavicle").add(range(len(pad.data.vertices)), 0.5, "REPLACE")
    t.belt("belt", M["leather"], 0.985, 0.055); t.hang(gear.pouch(M), 62, 0.985); t.hang(gear.pouch(M, 0.12, 0.15), -118, 0.98); t.hang(gear.lamp(M), -58, 0.95); t.hang(gear.coil(M), 140, 0.98)
    if f: t.glass("visor", gear.pane(), 0.116, 0.044, -0.098, 7)
    t.muffler("scarf", fabric("scarf", rgb("#80633a"), 0.5, 1.2, seed=4), 1.512, 0.044); t.shell("wraps", coat, ("L Forearm", "R Forearm"), 0.020, thick=0.004)
    b.bind(gear.axe(M), "W"); b.bind(gear.door_shield(M, "#6e3b34" if f else "#5f7677", "sign" if f else "door"), "S")


def breaker(b, t, M, f):
    """Bare arms, leather apron to the shins, a welding mask or goggles. Rust red."""
    for kind in b.mats:
        if kind not in ("head", "opacity"): dye(b, kind, rgb("#4a4036"), 0.9, 0.5, 0.8, 1.15, floor=0.55, skin=True, grime=0.45, soot=0.25, mud=0.35)
    dye(b, "head", sat=0.85, gain=0.58, grime=0.45, soot=0.2); hide = fabric("apron", rgb("#54362a"), 0.75, 1.3, rgb("#3f2f26"), mud=0.5, dust=0.25, seed=2 + f, hide=True)
    t.wrap("apron", hide, 0.99, 0.36, 0.026, front=190, turn=180, flare=0.10, folds=0.008, waves=6, seed=3, thick=0.010, hem=0.03); t.wrap("bib", hide, 1.33, 0.98, 0.022, bones=TORSO, front=236, turn=180, cling=1, folds=0.003, skirt=False, m=16, thick=0.010)
    for o in (1, -1): t.ribbon("brace", M["strap"], [(34 * o, 1.31), (42 * o, 1.42), (90 * o, 1.475), (145 * o, 1.40), (195 * o, 1.12), (222 * o, 0.99)], 0.040, 0.018, 0.007)
    t.belt("belt", M["leather"], 0.985, 0.075); t.hang(gear.pouch(M, 0.13, 0.16, 0.06, "leather"), 78, 0.97); t.hang(gear.pouch(M, 0.10, 0.13, 0.05, "leather"), -95, 0.97); t.hang(gear.lamp(M), 118, 0.95)
    wrench = kit.join([kit.cyl(0.010, 0.24, (0, -0.02, -0.20), mat=M["steel"]), kit.box((0.055, 0.016, 0.05), (0, -0.02, 0.03), bevel=0.006, mat=M["steel"])], "wrench"); t.hang(wrench, -66, 0.955)
    t.shell("gloves", M["leather"], ("L Hand", "R Hand") + tuple(f"{s} Finger{a}{c}" for s in "LR" for a in "01234" for c in ("", "1", "2")), 0.006); t.shell("bracers", hide, ("L Forearm", "R Forearm"), 0.016, thick=0.004, cut=lambda x, y, z: z < (1.17 if not f else 1.12))
    y, _, z = head_at(b); b.bind(gear.sledge(M), "W")
    if f: fix(b, gear.goggles(M, "amber"), "Head", (y + 0.106, 0, z + 0.165), (-24, 0, 0))
    else: fix(b, gear.weld_mask(M), "Head", (y + 0.004, 0, z + 0.072))
    t.muffler("rag", fabric("rag", rgb("#5b2c20"), 0.6, 1.2, seed=5), 1.465, 0.026)


def outrider(b, t, M, f):
    """Hooded poncho, pack, long nail rifle. Moss and a bone-white scarf."""
    for kind in b.mats:
        if kind not in ("head", "opacity"): dye(b, kind, rgb("#5a5142"), 0.85, 0.45, 0.5, 1.15, floor=0.62, grime=0.30, mud=0.5, dust=0.25)
    dye(b, "head", sat=0.8, **SKIN); cloak = fabric("poncho", rgb("#474a36"), 0.75, 1.2, rgb("#5a4a34"), mud=0.55, dust=0.35, seed=3 + f); names = t.names; keep = [i for i, n in enumerate(names) if "Arm" in n or "arm" in n or "Hand" in n or "Finger" in n]
    def soft(co, W, names):
        W = W.copy(); arm = W[:, keep].sum(1); W[:, keep] *= 0.55; W[:, names.index("Spine2")] += arm * 0.25; W[:, names.index("Spine1")] += arm * 0.20; return W
    t.wrap("poncho", cloak, 1.475, 0.74, 0.030, bones=TORSO + ("L UpperArm", "R UpperArm", "L Thigh", "R Thigh"), flare=0.05, folds=0.020, waves=7, skirt=False, weigh=soft, seed=5 + f, n=84, m=34, hem=0.04, thick=0.008, slope=lambda a: 0.17 * abs(np.sin(np.radians(a))) ** 1.5 - 0.04 * np.cos(np.radians(a)))
    bone = fabric("scarf", rgb("#8b8168"), 0.65, 1.3, seed=4)
    if f: t.muffler("scarf", bone, 1.470, 0.022, 20)
    t.hood("hood", cloak, 0.026, 84, 1.42, 0.03, seed=2 + f, brow=44, round=bool(f))
    if not f: t.muffler("scarf", bone, 1.485, 0.040, 20)
    pack = gear.backpack(M); t.stick(pack, 180, 1.22, "Spine2", 0.055); t.stick(gear.coil(M, 0.085, 4, "tape"), 214, 1.20, "Spine2", 0.21); t.stick(gear.lamp(M), 152, 1.02, "Spine2", 0.20)
    for o in (1, -1): t.ribbon("strap", M["strap"], [(78 * o, 1.14), (48 * o, 1.24), (36 * o, 1.36), (60 * o, 1.45), (110 * o, 1.475), (155 * o, 1.40)], 0.038)
    t.shell("shins", M["leather"], ("L Calf", "R Calf"), 0.010, 0.12, 0.42, 0.1, thick=0.005); b.bind(gear.nail_rifle(M), "W")


def operator(b, t, M, f):
    """Aerials and batteries on the back, headset, a lit screen in the hand. Petrol blue and amber."""
    for kind in b.mats:
        if kind not in ("head", "opacity"): dye(b, kind, rgb("#4c4d4c"), 0.75, 0.55, 0.5, 1.1, floor=0.55, skin="hands", grime=0.4, mud=0.35, dust=0.15)
    dye(b, "head", sat=0.8, **SKIN); vest = fabric("vest", rgb("#3a4e55"), 0.75, 1.0, rgb("#6e5631"), seed=4 + f, dust=0.35, mud=0.5)
    t.shell("vest", vest, TORSO, 0.028, 0.99, 1.43, 0.5, thick=0.006); t.wrap("tail", vest, 1.02, 0.66, 0.030, front=52, flare=0.12, folds=0.010, waves=8, seed=6 + f, m=20)
    t.stick(gear.antenna_rig(M), 180, 1.26, "Spine2", 0.045); t.belt("belt", M["strap"], 0.99, 0.06); t.hang(gear.pouch(M, 0.12, 0.10, 0.06, "canvas"), 40, 0.99); t.hang(gear.pouch(M, 0.09, 0.14, 0.05, "black"), 100, 0.98); t.hang(gear.lamp(M), -112, 0.95); t.hang(gear.pouch(M, 0.10, 0.12, 0.05, "black"), -38, 0.985)
    for o in (1, -1): t.ribbon("strap", M["strap"], [(24 * o, 1.05), (28 * o, 1.30), (50 * o, 1.44), (110 * o, 1.475), (150 * o, 1.38)], 0.042, 0.034, 0.007)
    for i, z in enumerate((1.30, 1.22, 1.14)): t.hang(kit.cyl(0.014, 0.085, (0, -0.016, -0.04), mat=M["amber" if i == 1 else "steel"]), 25, z, "Spine1", 0.0)
    y, _, z = head_at(b); t.muffler("scarf", fabric("scarf", rgb("#54493a"), 0.6, 1.2, seed=9), 1.465, 0.030)
    if not f: hat(b, gear.cap(M, fabric("cap", rgb("#4b4238"), 0.7, 1.0, seed=8), 0.104, False), 0.104, (y - 0.004, 0, z + 0.142), (-8, 0, 0))
    fix(b, gear.goggles(M, "amber"), "Head", (y + 0.106, 0, z + 0.150), (-18, 0, 0)); fix(b, gear.headset(M, 0.104, 1.28 if f else 0.92), "Head", (y - 0.012, 0, z + 0.080))
    a = t.spot(168, t.z(1.36), 0.10); h = b.head["Head"]; w = kit.join([kit.pipe([a, a.lerp(h, 0.5) + Vector((0.09, 0.09, 0.0)), h + Vector((0.115, 0.02, 0.06))], 0.006, M["rubber"])], "wire"); b.bind(w, "Spine2")
    t.shell("bracer", M["tape"], ("L Forearm",), 0.012, cut=lambda x, y, z: z < 1.16); b.bind(gear.prod(M), "W"); b.bind(gear.terminal(M), "S")


def burner(b, t, M, f):
    """Turnout coat to the knee, full mask, pressure bottles, a spray lance. Burnt orange."""
    for kind in b.mats:
        if kind != "head": dye(b, kind, rgb("#5f4934"), 0.75, 0.5, 0.6, 1.0, floor=0.62, grime=0.4, soot=0.25, mud=0.4)
    dye(b, "head", rgb("#46423a"), 0.55 if f else 0.85, 0.6, 0.5, 0.6, skin=bool(f), grime=0.5, soot=0.35); t.flatten(0.125, 1.02, 1.40); t.glass("visor", gear.pane(), *((0.084, 0.028, -0.052, 7, (0.042, 0.016)) if not f else (0.079, 0.060, -0.043, 4)))
    if f: t.tuck("Head", 0.055, -0.07, 0.10)
    coat = fabric("coat", rgb("#744326"), 0.7, 1.0, rgb("#63402b"), mud=0.55, seed=5 + f, stripes=[(0.60, 0.05, rgb("#8a8671"))])
    t.wrap("skirt", coat, 1.02, 0.46, 0.034, front=30, flare=0.15, folds=0.012, waves=7, seed=7 + f, thick=0.010); t.shell("sleeves", coat, ("L UpperArm", "R UpperArm", "L Clavicle", "R Clavicle", "L Forearm", "R Forearm"), 0.020, None, 1.47, 0.6, thick=0.006); t.wrap("jacket", coat, 1.475, 0.95, 0.012, bones=TORSO, cling=0.7, folds=0.007, waves=6, seed=3, skirt=False, m=40, n=80, thick=0.008)
    if not any(k in b.mats for k in ("mask",)): y, _, z = head_at(b); fix(b, gear.gas_mask(M, "amber" if f else "dark", not f), "Head", (y + 0.012, 0, z + 0.062))
    t.hood("cowl", coat, 0.030, 92, 1.42, 0.01, seed=3 + f, cowl=0.012, brow=38, round=bool(f)); M["tank"] = metal("tank", rgb("#85805f"), 0.55, 0.8, 0.6, 7.0); t.stick(gear.twin_bottles(M, "tank"), 180, 1.24, "Spine2", 0.050 if f else -0.045, scale=1.1); t.belt("belt", M["black"], 0.99, 0.07); t.hang(gear.pouch(M, 0.13, 0.13, 0.06, "leather"), 58, 0.985); t.hang(gear.lamp(M), 108, 0.95); t.hang(gear.pouch(M, 0.10, 0.15, 0.05, "black"), -60, 0.985)
    for o in (1, -1): t.ribbon("strap", M["black"], [(20 * o, 1.02), (26 * o, 1.30), (50 * o, 1.44), (110 * o, 1.475), (150 * o, 1.38)], 0.045)
    t.ribbon("chest", M["black"], [(-27, 1.28), (0, 1.275), (27, 1.28)], 0.035); t.ribbon("placket", coat, [(3, 0.97), (3, 1.20), (3, 1.44)], 0.055, thick=0.006, pull=0); [t.hang(kit.box((0.070, 0.012, 0.020), (0, -0.006, 0), bevel=0.003, mat=M["steel"]), 3, z, "Spine1" if z > 1.1 else "Spine", 0.0) for z in (1.37, 1.20, 1.09)]; b.bind(gear.lance(M), "W"); hose(b, t, M, t.spot(186, t.z(1.04), 0.16), Vector((0, 0.18, 0)))


def hose(b, t, M, start, end, n=26):
    """A hose from the back to the tool, bending between the two bones."""
    o = kit._mesh("hose", *tube(n + 1), M["hose"], 180); b.hose = (o, start, end, n); kit.rest(o); o.parent = b.arm; b.extra.append(o)


def tube(n, seg=7): return [(0, 0, 0)] * (n * seg), [(i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg) for i in range(n - 1) for j in range(seg)]


def bend_hose(b, p, r=0.015, seg=7):
    """Redraws the hose for a pose."""
    o, s, e, n = b.hose; m = b.skinning(p); a = m["Spine2"] @ s; w = p.M["W"]; z = w @ e; d1 = (m["Spine2"].to_3x3() @ Vector((-0.22, 0.10, -0.22)) + Vector((0, 0, -0.32))) * b.tall; d2 = (w.to_3x3() @ Vector((0, 0.28, -0.05)) + Vector((0, 0, -0.10))) * b.tall; pts = []
    from mathutils.geometry import interpolate_bezier
    line = interpolate_bezier(a, a + d1, z + d2, z, n + 1); co = []
    for i, c in enumerate(line):
        c.z = max(c.z, r); t = (line[min(i + 1, n)] - line[max(i - 1, 0)]).normalized(); u = t.cross(Vector((0.1, 0.2, 1))).normalized(); v = t.cross(u)
        for j in range(seg): q = 2 * np.pi * j / seg; co.append(c + (u * np.cos(q) + v * np.sin(q)) * r)
    o.data.vertices.foreach_set("co", np.array(co, "f").ravel()); o.data.update()


def medic(b, t, M, f):
    """A long pale coat gone the colour of tea, satchel with the three green bars of the clinic, a loaded injector. Bone and green."""
    pale = rgb("#a39c86")
    for kind in b.mats:
        if kind not in ("head", "opacity"): dye(b, kind, pale if not f else None, 0.55, 0.6, 0.6, 0.66 if not f else 0.8, skin="hands", grime=0.55, mud=0.6, dust=0.1, blood=0.18)
    dye(b, "head", sat=0.8, **SKIN); coat = fabric("coat", rgb("#938a72"), 0.85, 1.1, rgb("#736850"), mud=0.9, dust=0.0, seed=6 + f, blood=0.45)
    t.wrap("coat", coat, 1.015, 0.36, 0.022, front=34, flare=0.13, folds=0.016, waves=8, seed=8 + f, m=36); t.shell("jacket", coat, (*TORSO, "L UpperArm", "R UpperArm", "L Forearm", "R Forearm"), 0.016, 0.975 if not f else 0.955, None, 0.6, cut=lambda x, y, z: z < (1.53 if not f else 1.54) and not (abs(x) < 0.05 and y < -0.02 and z > 1.0), thick=0.005)
    dirty = metal("clinic", rgb("#3f7455"), 0, 0.3, 0.5); t.belt("belt", M["leather"], 1.00, 0.05); bag = gear.satchel(M, 0.30, 0.23, 0.11, "leather", dirty); t.hang(bag, 98, 0.97); t.ribbon("sling", M["leather"], [(-60, 1.47), (-25, 1.34), (15, 1.18), (60, 1.04), (95, 0.97)], 0.040, 0.030, 0.007, steps=60, over=True); t.ribbon("sling2", M["leather"], [(-60, 1.47), (-120, 1.44), (-165, 1.33), (-205, 1.15), (-255, 0.98)], 0.040, 0.030, 0.007, steps=60, over=True)
    for i in range(4): v = kit.join([kit.cyl(0.013, 0.075, (0, -0.016, -0.04), mat=M["green" if i % 2 else "steel"]), kit.cyl(0.015, 0.012, (0, -0.016, 0.035), mat=M["dark"])], "vial"); t.hang(v, -14 - i * 13, 1.005, "Pelvis", 0.0)
    band = dirty; t.shell("band", band, ("L UpperArm",), 0.026, 1.27, 1.35, 0.1); t.muffler("scarf", fabric("scarf", rgb("#5d6156"), 0.5, 1.2, seed=4), 1.47 if f else 1.505, 0.034 if f else 0.040, rise=0.0 if f else 0.030); t.hang(gear.lamp(M), -120, 0.96)
    y, _, z = head_at(b); g = gear.goggles(M); fix(b, g, "Head", (y + 0.108, 0, z + 0.165) if not f else (y + 0.092, 0, z + 0.192), (-24 if not f else -38, 0, 0)); b.bind(gear.injector(M), "W")


# ---------------------------------------------------------------- the holds

def tint(b, color, k=0.7, gain=1.0, sat=0.55, only=None, skin=True, **dirt):
    dirt = {**dict(grime=0.4, mud=0.35, dust=0.15), **dirt}
    for kind in b.mats:
        if kind not in ("head", "opacity") and (only is None or kind in only): dye(b, kind, color, k, 0.85, sat, gain, skin=skin, **dirt)


def face(b, sat=0.8, **dirt): dye(b, "head", sat=sat, **{**SKIN, **dirt})
def hair(b, sat=0.4, gain=1.0, color=None): dye(b, "opacity", color, 0.6 if color else 0, 1.0, sat, gain) if "opacity" in b.mats else None


def longcoat(b, t, name, color, low=0.45, front=30, flare=0.12, sleeves=True, gap=0.018, collar=True, waves=8, waist=False, **cloth):
    """A coat over what the avatar wears."""
    m = fabric(name, color, **cloth); skirt = t.wrap(name, m, 1.04, low, gap + 0.008, front=front, flare=flare, folds=0.013, waves=waves, seed=cloth.get("seed", 1), m=32)
    if waist: taut(t, skirt, gap + 0.004, 0.86, 0.99)
    t.shell("jacket", m, (*TORSO, "L UpperArm", "R UpperArm") + (("L Forearm", "R Forearm") if sleeves else ()), gap, 1.0, None, 0.5, cut=lambda x, y, z: z < (1.46 if collar else 1.58) and not (abs(x) < 0.045 and y < -0.02 and z > 1.0))
    if collar: t.wrap(name + "_collar", m, 1.52, 1.43, 0.030, bones=("Neck", "Spine2", "L Clavicle", "R Clavicle", "Head"), front=70, folds=0.003, skirt=False, m=6, blur=1)
    return m


def smock(b, t, name, mat, top=1.30, low=0.45, wide=165, ties=True):
    t.wrap(name, mat, 0.99, low, 0.024, front=360 - wide, turn=180, flare=0.06, folds=0.007, waves=6, seed=3); t.wrap(name + "_bib", mat, top, 0.98, 0.020, bones=TORSO, front=240, turn=180, cling=1, folds=0.003, skirt=False, m=16)
    for o in (1, -1) if ties else (): t.ribbon("tie", mat, [(33 * o, top - 0.02), (30 * o, 1.40), (48 * o, 1.475), (100 * o, 1.495), (180 * o, 1.485)], 0.030, 0.016, 0.005, steps=50, over=True)


def scarf(b, t, color, z=1.475, r=0.036, tail=None, **cloth): t.muffler("scarf", fabric("scarf", rgb(color), 0.45, 1.3, seed=4, **cloth), z, r, tail)


def ines(b, t, M, f):
    tint(b, rgb("#3f3a34"), 0.7, skin="hands"); face(b, grime=0.5); hair(b, 0.3, 0.9); longcoat(b, t, "oilskin", rgb("#6d5a2e"), 0.40, 40, patch=rgb("#4b4a3a"), dirt=0.8, mud=0.5, seed=2, wet=0.5)
    t.belt("belt", M["leather"], 0.99, 0.05, 0.035); t.stick(gear.lamp(M), 70, 0.94, gap=0.05); t.stick(gear.pouch(M, 0.12, 0.15, 0.05, "leather"), -80, 0.94, gap=0.04); w = kit.join([kit.cyl(0.011, 0.28, (0, -0.02, -0.24), mat=M["steel"]), kit.box((0.06, 0.018, 0.055), (0, -0.02, 0.03), bevel=0.006, mat=M["steel"])], "w"); t.stick(w, -52, 0.93, gap=0.05); scarf(b, t, "#7a3b28")


def teo(b, t, M, f):
    tint(b, rgb("#5a5148"), 0.35, 0.62, skin="hands"); face(b); longcoat(b, t, "cardigan", rgb("#404c3f"), 0.72, 46, 0.05, seed=4, dirt=0.35, mud=0.1, collar=False, patch=rgb("#716447")); y, _, z = head_at(b); fix(b, gear.headset(M, 0.108), "Head", (y - 0.012, 0, z + 0.080))
    t.belt("belt", M["strap"], 1.0, 0.04, 0.02); t.stick(gear.pouch(M, 0.10, 0.15, 0.05, "black"), 85, 0.97, gap=0.03); t.stick(kit.join([kit.box((0.08, 0.035, 0.15), (0, -0.02, -0.07), mat=M["dark"]), kit.box((0.05, 0.004, 0.02), (0, -0.04, 0.03), mat=M["amber"]), kit.pipe([(0.03, -0.02, 0.08), (0.03, -0.02, 0.30)], 0.004, M["steel"])], "radio"), -80, 0.99, gap=0.03)


def crinkled(name, dark, light):
    """Foil that has been folded and slept in: every facet takes the light its own way."""
    m = kit.paint(name, light, vary=0); p, t = kit.principled(m), kit.Tree(m); at_ = t.node("Attribute", 1, {"attribute_name": "rest"}); h = c = None
    for scale, k in ((17.0, 1.0), (42.0, 0.5)):
        v = t.t.nodes.new("ShaderNodeTexVoronoi"); v.feature = "F1"; t.put(v.inputs["Vector"], t.node("Mapping", Vector=at_, Rotation=(0.4, 0.2, scale))); t.put(v.inputs["Scale"], scale); e, w = t.mul(v.outputs["Distance"], k / scale), t.mul(t.node("SeparateColor", 0, _0=v.outputs["Color"]), k / 1.5); h = t.math("ADD", h, e) if h else e; c = t.math("ADD", c, w) if c else w
    t.put(p.inputs["Base Color"], t.mix(t.ramp(c, 0.15, 0.85), (*dark, 1), (*light, 1))); t.put(p.inputs["Normal"], t.node("Bump", Strength=0.9, Distance=0.35, Height=h)); kit.weather(m, space="rest", grime=0.5, dust=0.2, mud=0.5, seed=3); return m


def mirela(b, t, M, f):
    tint(b, None, 0, 0.55, 0.5, grime=0.3, mud=0.3); face(b, 0.55, grime=0.15); hair(b, 0.5, 0.8); foil = crinkled("foil", rgb("#747b7d"), rgb("#a6adab"))
    t.wrap("blanket", foil, 1.47, 0.62, 0.026, bones=TORSO + ("L UpperArm", "R UpperArm", "L Thigh", "R Thigh"), front=74, flare=0.04, folds=0.026, waves=13, skirt=False, seed=9, n=110, m=40, hem=0.06, thick=0.004, weigh=lambda co, W, names: W)
    h = b.head["L Hand"] / b.tall; t.shell("tag", kit.paint("tag", rgb("#a8984a")), ("L Forearm", "L Hand"), 0.007, cut=lambda x, y, z: 0.018 < (Vector((x, y, z)) - h).length < 0.056)
    t.shell("slippers", kit.paint("paper", rgb("#6b675b")), ("L Foot", "R Foot", "L Toe0", "R Toe0"), 0.006)


def odile(b, t, M, f):
    tint(b, rgb("#474a50"), 0.85, 0.9, grime=0.2, mud=0.15, skin="hands"); face(b, grime=0.1); hair(b, 0.3, 0.7); a = fabric("assay", rgb("#6c7461"), 0.3, 0.6, mud=0.1, dust=0.05, seed=3); smock(b, t, "apron", a, 1.27, 0.56); t.belt("belt", M["leather"], 0.99, 0.04, 0.032)
    for x in (-22, 22): t.stick(gear.pouch(M, 0.14, 0.15, 0.03, "strap"), x, 0.86, gap=0.035)
    t.stick(gear.scales(M), 64, 1.00, gap=0.05); t.stick(gear.pouch(M, 0.09, 0.12, 0.05, "leather"), -72, 0.96, gap=0.04)


def bram(b, t, M, f):
    tint(b, rgb("#3f3d3a"), 0.88, 0.55, soot=0.35); face(b, soot=0.25); hide = fabric("apron", rgb("#54382a"), 0.6, 1.2, rgb("#453225"), seed=5, hide=True); smock(b, t, "apron", hide, 1.34, 0.42, 190); t.belt("belt", M["leather"], 1.0, 0.07, 0.034); t.stick(gear.pouch(M, 0.12, 0.15, 0.05, "leather"), 82, 0.95, gap=0.04)
    t.shell("gloves", kit.paint("chalk", rgb("#6f6759")), tuple(f"{s} Finger{a}{c}" for s in "LR" for a in "01234" for c in ("", "1", "2")), 0.004); t.shell("cuffs", hide, ("L Forearm", "R Forearm"), 0.016, thick=0.004); b.bind(gear.hand_hammer(M), "W")


def sunhee(b, t, M, f):
    q = fabric("quilt", rgb("#4b4d3d"), 0.75, 0.5, rgb("#5e4a30"), mud=0.6, seed=6); p, n = kit.principled(q), kit.Tree(q); r = n.node("Attribute", 1, {"attribute_name": "rest"}); w = [n.node("TexWave", Vector=n.node("Mapping", Vector=r, Rotation=(0, a, 0)), Scale=8.0) for a in (0.785, -0.785)]
    c = n.source(p.inputs["Base Color"]); s = n.ramp(n.math("MINIMUM", *w), 0.02, 0.45); dim = n.node("VectorMath", 0, {"operation": "SCALE"}, _0=c); n.put(dim.node.inputs[3], n.node("MapRange", Value=s, To_Min=0.52, To_Max=1.0)); n.put(p.inputs["Base Color"], dim); n.put(p.inputs["Normal"], n.node("Bump", Strength=0.8, Distance=0.012, Height=s)); q["gb"] = 0
    tint(b, rgb("#4d4a42"), 0.7); face(b); hair(b, 0.4, 0.8); t.shell("overalls", q, (*TORSO, *LEGS, "L UpperArm", "R UpperArm", "L Forearm", "R Forearm"), 0.030, 0.12, 1.50, 0.6); scarf(b, t, "#7a4030", 1.48, 0.034); t.belt("belt", M["leather"], 1.0, 0.06, 0.040); t.stick(gear.pouch(M, 0.13, 0.16, 0.06, "leather"), 70, 0.95, gap=0.05); t.stick(gear.coil(M, 0.07, 4, "rusty"), -80, 1.0, gap=0.05); t.stick(gear.pouch(M, 0.09, 0.12, 0.05, "black"), -45, 0.96, gap=0.05)
    y, _, z = head_at(b); fix(b, gear.goggles(M), "Head", (y + 0.106, 0, z + 0.165), (-24, 0, 0)); t.shell("gloves", M["leather"], ("L Hand", "R Hand") + tuple(f"{s} Finger{a}{c}" for s in "LR" for a in "01234" for c in ("", "1", "2")), 0.005)


def anselm(b, t, M, f):
    tint(b, rgb("#3d3a38"), 0.94, skin="hands"); face(b, 0.7); m = longcoat(b, t, "greatcoat", rgb("#323941"), 0.26, 26, 0.16, patch=rgb("#574b3a"), dirt=0.5, mud=0.5, seed=7, gap=0.026); t.wrap("cape", m, 1.47, 1.12, 0.045, bones=TORSO + ("L UpperArm", "R UpperArm"), front=40, flare=0.12, folds=0.012, waves=7, skirt=False, m=16)
    t.shell("rag", fabric("rag", rgb("#93402a"), 0.4, 1.4, seed=2), ("L UpperArm",), 0.040, 1.24, 1.33, 0.8); t.belt("belt", M["strap"], 1.0, 0.05, 0.045); t.stick(gear.lamp(M), 62, 0.96, gap=0.06); t.stick(gear.coil(M, 0.08, 4, "black"), -70, 0.98, gap=0.055); scarf(b, t, "#7c6f4c", 1.48, 0.042, 12)
    y, _, z = head_at(b); hat(b, gear.cap(M, fabric("wool", rgb("#5b5a52"), 0.4, 1.0), 0.112, False), 0.112, (y - 0.004, 0, z + 0.162))


def wick(b, t, M, f):
    tint(b, rgb("#4b463d"), 0.7, mud=0.5); face(b); c = fabric("smock", rgb("#715d37"), 0.55, 1.0, rgb("#4a4a3c"), mud=0.5, seed=3); t.shell("shirt", c, (*TORSO, "L UpperArm", "R UpperArm"), 0.018, 0.98, 1.46, 0.6); t.wrap("tail", c, 1.02, 0.72, 0.022, flare=0.10, folds=0.010, waves=7, m=18)
    t.wrap("hood", c, 1.50, 1.38, 0.040, bones=("Neck", "Spine2", "L Clavicle", "R Clavicle"), front=60, flare=0.3, folds=0.012, waves=5, skirt=False, m=9); t.belt("belt", M["strap"], 0.99, 0.04, 0.03); t.stick(gear.lamp(M), 75, 0.94, gap=0.04); t.stick(gear.lamp(M), -100, 0.94, gap=0.04); t.stick(gear.pouch(M), 30, 0.95, gap=0.035); b.bind(gear.lamp_pole(M), "W")


def dov(b, t, M, f):
    tint(b, rgb("#4a3a34"), 0.5, grime=0.2, mud=0.15, skin="hands"); face(b, grime=0.1); longcoat(b, t, "good", rgb("#5f3e2d"), 0.46, 40, 0.10, dirt=0.18, mud=0.15, dust=0.05, seed=4); t.wrap("fur", fabric("fur", rgb("#5a4c3c"), 0.2, 2.2, dust=0.0, mud=0), 1.50, 1.30, 0.034, bones=("Neck", "Spine2", "L Clavicle", "R Clavicle"), front=50, folds=0.012, waves=17, skirt=False, m=12)
    t.belt("belt", M["leather"], 1.0, 0.045, 0.034); t.stick(gear.pouch(M, 0.12, 0.13, 0.06, "leather"), 48, 0.97, gap=0.045); t.stick(gear.pouch(M, 0.09, 0.10, 0.05, "leather"), -50, 0.98, gap=0.045); t.ribbon("chain", metal("brass", rgb("#a3823f"), 0.05, 0.5, 0.3), [(-20, 1.14), (0, 1.11), (22, 1.14)], 0.012, 0.030, 0.006)


def pilar(b, t, M, f):
    tint(b, rgb("#33363c"), 0.7, grime=0.25, mud=0.2, skin="hands"); face(b, 0.7, grime=0.12); hair(b, 0.08, 0.6, rgb("#5c5a55")); navy = longcoat(b, t, "harbour", rgb("#272d35"), 0.42, 16, 0.11, dirt=0.6, mud=0.5, dust=0.35, patch=rgb("#3d3a35"), seed=5); kit.weather(navy, space="rest", salt=0.12); brass = metal("brass", rgb("#8f7438"), 0.0, 0.5, 0.35); scarf(b, t, "#5b4638", 1.485, 0.036)
    for z in (1.34, 1.24, 1.14, 1.04):
        for a in (-19, 19): t.stick(kit.ball(0.013, (0, -0.004, 0), (1, 0.6, 1), mat=brass), a, z, "Spine1" if z > 1.1 else "Pelvis", 0.024)
    t.belt("belt", M["leather"], 1.0, 0.045, 0.032); y, _, z = head_at(b); hat(b, gear.cap(M, navy, 0.112), 0.112, (y + 0.004, 0, z + 0.158)); t.stick(gear.pouch(M, 0.11, 0.09, 0.05, "leather"), -60, 0.98, gap=0.04)


def yusra(b, t, M, f):
    tint(b, rgb("#7f7a68"), 0.55, 0.9, grime=0.35, mud=0.45, skin="hands"); dye(b, "head", rgb("#62676b"), 0.92, sat=0.8, skin=True, **{**SKIN, "grime": 0.08}); hair(b, 0.1, 0.55, rgb("#62676b")); c = fabric("clinic", rgb("#a29c88"), 0.45, 0.9, rgb("#8a8269"), mud=0.4, seed=6, blood=0.15); smock(b, t, "apron", c, 1.22, 0.40, 200, False); t.belt("belt", M["leather"], 1.0, 0.045, 0.03); red = metal("cross", rgb("#3f7455"), 0, 0.3, 0.4); t.stick(gear.satchel(M, 0.26, 0.20, 0.10, "canvas", red), -95, 0.94, gap=0.05); t.ribbon("sling", M["strap"], [(60, 1.47), (22, 1.32), (-30, 1.12), (-85, 0.98)], 0.035, 0.034, 0.006); t.shell("band", red, ("L UpperArm",), 0.022, 1.27, 1.34, 0.1)


def hollis(b, t, M, f):
    tint(b, None, 0, 0.42, 0.45, grime=0.7, dust=0.35, skin="hands"); face(b); longcoat(b, t, "mac", rgb("#605237"), 0.50, 60, 0.08, gap=0.030, dirt=0.55, mud=0.4, seed=8, waist=True); t.shell("band", fabric("band", rgb("#7b8a3a"), 0.4), ("L UpperArm",), 0.040, 1.26, 1.34, 0.1); t.belt("belt", M["strap"], 1.0, 0.04, 0.03); t.stick(gear.pouch(M, 0.10, 0.13, 0.04, "leather"), -70, 0.96, gap=0.04); b.bind(gear.clipboard(M, kit.paint("paper", rgb("#aaa48e"))), "S")


def settler(i):
    """Six ways to be cold and still at work."""
    look = [("#5e412d", "#383b40", "#705d43"), ("#42494e", "#42352c", "#75623e"), ("#3a4433", "#383c42", "#6c4c3c"), ("#323f44", "#43382c", "#786641"), ("#573832", "#3b3a44", "#8c7f5b"), ("#48432b", "#3b3e38", "#654638")][i - 1]
    def dress(b, t, M, f):
        coat, legs, patch = (rgb(c) for c in look); tint(b, legs, 0.8, mud=0.5, skin="hands"); face(b, grime=0.4); hair(b, 0.5, 0.8); s = 10 + i
        if i in (1, 4): longcoat(b, t, "coat", coat, 0.62 if i == 4 else 0.48, 36, 0.10, patch=patch, seed=s, dirt=0.6, mud=0.4, waist=True)
        elif i == 2: smock(b, t, "apron", fabric("apron", coat, 0.6, 0.8, patch, seed=s), 1.2, 0.5, 190); t.wrap("shawl", fabric("shawl", patch, 0.8, 1.5, rgb("#4f4a44"), seed=s), 1.48, 0.97, 0.030, bones=TORSO + ("L UpperArm", "R UpperArm"), front=30, flare=0.10, folds=0.014, waves=8, skirt=False, m=18, slope=lambda a: 0.10 * abs(np.sin(np.radians(a))))
        elif i == 3: m = fabric("parka", coat, 0.6, 1.2, patch, seed=s); t.shell("parka", m, (*TORSO, "L UpperArm", "R UpperArm", "L Forearm", "R Forearm"), 0.032, 1.0, 1.46, 0.8); taut(t, t.wrap("hem", m, 1.03, 0.78, 0.036, flare=0.05, folds=0.012, m=14), 0.030, 0.88, 0.99); t.wrap("collar", m, 1.52, 1.40, 0.05, bones=("Neck", "Spine2", "L Clavicle", "R Clavicle"), front=40, folds=0.012, waves=6, skirt=False, m=8)
        elif i == 5: m = fabric("blanket", coat, 0.55, 1.3, patch, seed=s, stripes=[(1.0, 0.05, patch), (0.86, 0.03, patch)]); t.wrap("blanket", m, 1.475, 0.70, 0.030, bones=TORSO + ("L UpperArm", "R UpperArm", "L Thigh", "R Thigh"), front=50, flare=0.05, folds=0.018, waves=8, skirt=False, seed=s, n=84, m=32)
        else: m = fabric("vest", coat, 0.7, 1.0, patch, seed=s); t.shell("vest", m, TORSO, 0.030, 0.98, 1.45, 0.7); t.wrap("tail", m, 1.0, 0.70, 0.030, front=40, flare=0.1, m=18)
        i == 5 or t.belt("belt", M["strap"], 0.99, 0.045); t.stick(gear.pouch(M, 0.12, 0.15, 0.05, ("canvas", "leather", "strap")[i % 3]), 80 if i % 2 else -80, 0.95, gap=0.045)
        if i % 2 == 0: t.stick(gear.lamp(M), -70 if i % 4 else 70, 0.94, gap=0.05)
        if i in (1, 5): t.stick(gear.satchel(M, 0.28, 0.24, 0.12, "canvas"), 172, 1.12, "Spine1", 0.05); t.ribbon("sling", M["strap"], [(60, 1.47), (22, 1.32), (-30, 1.14), (-100, 1.05), (-160, 1.10)], 0.035, 0.036, 0.006)
        if i in (3, 4, 6): scarf(b, t, look[2], 1.475, 0.038, 15 if i == 3 else None)
        if i == 1: b.bind(tin_mug(M), "W")
        if i == 6: y, _, z = head_at(b); hat(b, gear.cap(M, fabric("knit", rgb("#6a5a44"), 0.4, 1.0), 0.104, False), 0.104, (y, 0, z + 0.150))
    return dress


def softly(co, W, names):
    """Cloth over the shoulders follows the arms above and hangs from the trunk below."""
    W = W.copy(); arm = [i for i, n in enumerate(names) if "Arm" in n or "arm" in n or "Hand" in n or "Finger" in n]; up = np.clip((co[:, 2] - 0.98) / 0.36, 0, 1); k = 0.22 + 0.58 * up * up * (3 - 2 * up); lost = W[:, arm].sum(1) * (1 - k); W[:, arm] *= k[:, None]
    W[:, names.index("Spine2")] += lost * 0.45; W[:, names.index("Spine1")] += lost * 0.55; return W


def taut(t, o, gap, low=1.00, high=1.075):
    """Draws the top of a skirt in to the waist."""
    k = t.b.tall
    for v in o.data.vertices:
        x, y, z = v.co; f = min(1.0, max(0.0, (z - t.z(low)) / (t.z(high) - t.z(low))))
        if f > 0: r = math.hypot(x, y); s = 1 + (min(r, t.radius(math.degrees(math.atan2(x, -y)), z, ("Pelvis", "Spine", "Spine1", "Spine2")) + gap * k) / r - 1) * f * f * (3 - 2 * f); v.co.x, v.co.y = x * s, y * s
    return o


def kerchief(b, t, mat, gap=0.012, front=30, side=2, back=-34, n=48, m=22, seed=0.0):
    """Cloth drawn over the hair and tied at the nape. `front`, `side`, `back` are the angles over the middle of the head at which it ends."""
    k = b.tall; h = b.head["Head"]; c = Vector((0, h.y - 0.012 * k, h.z + 0.080 * k)); tree = t.tree(tuple(x for x in t.names if x not in (*TORSO, *ARMS, *LEGS) and not any(w in x for w in ("Hand", "Finger", "Foot", "Toe"))) + ("Neck",)); R = np.zeros((m, n)); E = np.zeros((m, n))
    for i in range(n):
        a = 2 * np.pi * i / n; w = np.cos(a); low = side + (front - side) * max(0, w) ** 1.3 + (back - side) * max(0, -w) ** 1.2
        for j in range(m): e = np.radians(89 + (low - 89) * j / (m - 1)); d = Vector((np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e))); hit = tree.ray_cast(c + d * 0.6, -d, 0.6); E[j, i] = e; R[j, i] = max(0.088 * k, 0.6 - hit[3] if hit[0] else 0.0)
    S = R.copy()
    for _ in range(5): q = np.pad(S, ((0, 0), (1, 1)), "wrap"); q = (q[:, :-2] + 2 * q[:, 1:-1] + q[:, 2:]) / 4; p = np.pad(q, ((1, 1), (0, 0)), "edge"); S = np.maximum((p[:-2] + 2 * p[1:-1] + p[2:]) / 4, R - 0.004)
    co = []
    for j in range(m):
        for i in range(n): a = 2 * np.pi * i / n; e = E[j, i]; pull = abs(np.sin(a)) * j / m; r = S[j, i] + gap * k * (1 + 0.5 * kit.noise3(np.sin(a) * 3 + seed, np.cos(a) * 3, e * 3)) + 0.0045 * k * pull * np.sin(e * 26 + 3 * np.cos(a) + seed); co.append(c + Vector((np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e))) * r)
    faces = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(m - 1) for i in range(n)] + [tuple(range(n))]; W = np.zeros((len(co), len(t.names))); W[:, t.names.index("Head")] = 1; t.sew("kerchief", np.array(co), faces, W, mat, 0.005)
    y, _, z = head_at(b); q = co[(m - 2) * n + n // 2]; fix(b, kit.join([kit.ball(0.017, (0, 0, 0), (1.3, 0.8, 0.9), mat=mat), kit.grid(lambda u, v: (-0.012 + 0.03 * u - 0.035 * v, 0.014 * v, -0.10 * v), 4, 6, 0.004, mat), kit.grid(lambda u, v: (-0.010 + 0.03 * u + 0.030 * v, 0.020 * v, -0.075 * v), 4, 6, 0.004, mat)], "knot"), "Head", (-q.y / k - 0.006, 0, q.z / k))


def elder(b, t, M, f):
    """About seventy. A long robe gone grey, a madder shawl, a stick."""
    tint(b, rgb("#575047"), 0.85, 1.0, mud=0.55, dust=0.35); face(b, 0.7, grime=0.25); wool = fabric("shawl", rgb("#56302a"), 0.55, 1.6, rgb("#4f4a44"), mud=0.1, seed=17, stripes=[(1.12, 0.025, rgb("#77705c")), (1.07, 0.012, rgb("#77705c"))])
    t.wrap("shawl", wool, 1.475, 1.02, 0.030, bones=TORSO + ("L UpperArm", "R UpperArm"), front=16, flare=0.10, folds=0.014, waves=8, skirt=False, m=20, seed=7, hem=0.03, weigh=softly, slope=lambda a: 0.14 * abs(np.sin(np.radians(a))) - 0.10 * max(0, np.cos(np.radians(a - 180)))); t.muffler("scarf", wool, 1.520, 0.058)
    b.bind(walking_stick(M, b.tall), "W")


def walking_stick(M, k=1.0):
    o = kit.join([kit.pipe([(0, 0.0, 0), (0.006, 0.20, 0.004), (-0.004, 0.46, 0), (0.005, 0.72, 0.003), (0, 0.92, 0)], 0.0135, M["wood"]), kit.ball(0.024, (0, 0, 0), (1.0, 1.0, 1.35), mat=M["wood"]), kit.cyl(0.017, 0.05, (0, 0.92, 0), (90, 0, 0), mat=M["rubber"]), kit.cyl(0.0165, 0.06, (0, 0.26, 0), (90, 0, 0), mat=M["strap"])], "stick"); o.data.transform(Matrix.Scale(k, 4)); return o


def full_beard(b, mat, long=0.105):
    """From ear to ear, over chin and lip."""
    p = b.head["MUpperLip"]; y, _, z = head_at(b); lip = p.z / b.tall; fwd = -p.y / b.tall - y; k = b.tall
    def fn(u, v):
        a = (u - 0.5) * np.radians(176); c, s_ = np.cos(a), np.sin(a); hair_ = 0.006 * kit.noise3(u * 16, v * 2.0, 1.0) + 0.004 * np.sin(u * 40 + 3 * v); top = lip - 0.014 + 0.060 * abs(s_) ** 1.5; low = top - 0.030 - long * c ** 0.7; d = (fwd - 0.052 + 0.058 * c + 0.016 * np.sin(np.pi * min(1, v * 1.1)) * c - 0.022 * v * v * c) + hair_
        return (0.078 * s_ * (1 - 0.42 * v) + hair_, -(y + d), top + (low - top) * v)
    a = [kit.grid(fn, 36, 14, 0.010, mat), kit.ball(0.030, (0.018, -(y + fwd + 0.004), lip + 0.004), (0.95, 0.42, 0.36), mat=mat), kit.ball(0.030, (-0.018, -(y + fwd + 0.004), lip + 0.004), (0.95, 0.42, 0.36), mat=mat)]
    o = kit.join(a, "beard"); o.data.transform(Matrix.Scale(k, 4)); return b.bind(o, "Head")


def grandfather(b, t, M, f):
    """About seventy-five, grey beard, a knit cap, a blanket round the shoulders: one who came out of a box, with a photograph."""
    tint(b, rgb("#47413a"), 0.8, mud=0.5, skin="hands"); face(b, 0.7, grime=0.3); y, _, z = head_at(b); wool = fabric("beard", rgb("#6f6b63"), 0.35, 2.2, dust=0.05, mud=0, seed=3); full_beard(b, wool)
    m = fabric("blanket", rgb("#4c5866"), 0.6, 1.4, rgb("#7b7460"), seed=21, mud=0.35, stripes=[(0.94, 0.055, rgb("#8a8470")), (0.83, 0.02, rgb("#8a8470")), (0.79, 0.02, rgb("#6d4438"))])
    t.wrap("blanket", m, 1.485, 0.60, 0.034, bones=TORSO + ("L UpperArm", "R UpperArm", "L Thigh", "R Thigh"), front=34, flare=0.05, folds=0.020, waves=9, skirt=False, seed=21, n=90, m=36, hem=0.05, weigh=softly); t.wrap("fold", m, 1.545, 1.40, 0.050, bones=("Neck", "Spine2", "L Clavicle", "R Clavicle"), front=60, folds=0.013, waves=7, skirt=False, m=10, seed=4)
    knit = fabric("knit", rgb("#5b4a3e"), 0.5, 2.6, dust=0.1, mud=0, seed=9); hat(b, kit.join([kit.lathe([(0, 0.122), (0.034, 0.119), (0.072, 0.098), (0.098, 0.050), (0.106, 0.0), (0.105, -0.030)], mat=knit), kit.lathe([(0.107, -0.040), (0.115, -0.030), (0.116, 0.0), (0.108, 0.012)], mat=knit)], "knit"), 0.106, (y - 0.004, 0, z + 0.128), (-6, 0, 0), dome=True)
    b.bind(kit.join([kit.box((0.082, 0.110, 0.003), (0, -0.055, 0), bevel=0, mat=kit.paint("card", rgb("#b3aa92"), vary=0.4)), kit.box((0.066, 0.074, 0.002), (0, -0.062, 0.0032), bevel=0, mat=kit.paint("photo", rgb("#4a4038"), vary=0.8)), kit.cyl(0.013, 0.002, (0, -0.072, 0.0046), mat=kit.paint("face", rgb("#8d6c55"))), kit.box((0.036, 0.022, 0.002), (0, -0.045, 0.0046), bevel=0, mat=kit.paint("dress", rgb("#77806f")))], "photograph"), "W")


def girl(b, t, M, f):
    """Sixteen, in a rain cape that was somebody else's. A small radio that nearly works."""
    tint(b, rgb("#4a4944"), 0.88, 1.25, mud=0.45, skin="hands"); face(b, 0.85, grime=0.35); hair(b, 0.7, 1.5); trousers = fabric("trousers", rgb("#5b4d3d"), 0.6, 1.3, rgb("#4a4f55"), mud=0.7, seed=13); t.shell("trousers", trousers, LEGS, 0.014, 0.34, 0.90, 0.3); rubber = metal("wellies", rgb("#34372b"), 0.0, 0.2, 0.7, 2.0); t.shell("wellies", rubber, ("L Calf", "R Calf", "L Foot", "R Foot", "L Toe0", "R Toe0"), 0.009, None, 0.38, 0.10, thick=0.005)
    cape = fabric("cape", rgb("#465e60"), 0.60, 1.1, rgb("#7c7a6c"), mud=0.45, dust=0.15, wet=0.5, seed=23); t.wrap("cape", cape, 1.475, 0.70, 0.034, bones=TORSO + ("L UpperArm", "R UpperArm", "L Thigh", "R Thigh"), front=26, flare=0.10, folds=0.016, waves=7, skirt=False, seed=11, n=84, m=34, hem=0.03, weigh=softly, slope=lambda a: 0.10 * abs(np.sin(np.radians(a))))
    t.wrap("hood", cape, 1.52, 1.36, 0.044, bones=("Neck", "Spine2", "L Clavicle", "R Clavicle"), front=70, flare=0.35, folds=0.014, waves=5, skirt=False, m=10, seed=2); b.bind(small_radio(M), "S"); b.bind(kit.join([kit.cyl(0.0105, 0.075, (0, 0.04, 0), (90, 0, 0), mat=M["rusty"]), kit.cyl(0.0035, 0.085, (0, -0.035, 0), (90, 0, 0), bevel=0, mat=M["steel"])], "driver"), "W")


def small_radio(M):
    """Its face to -Y, held at the lower half."""
    case = metal("case", rgb("#8a7a5a"), 0.1, 0.6, 0.6, 4.0); return kit.join([kit.box((0.105, 0.040, 0.165), (0, 0, -0.085), bevel=0.010, mat=case), kit.cyl(0.032, 0.006, (0, -0.020, -0.040), (90, 0, 0), mat=M["dark"]), kit.box((0.070, 0.006, 0.016), (0, -0.021, 0.045), bevel=0.001, mat=M["amber"]), kit.pipe([(0.042, 0, 0.075), (0.050, 0, 0.300)], 0.0035, M["steel"]), kit.box((0.108, 0.043, 0.014), (0, 0, -0.030), bevel=0.003, mat=M["tape"])], "radio")


def loader(b, t, M, f):
    """Broad, in his vest in the cold, a rag round the head, a crate."""
    tint(b, rgb("#5e5a4e"), 0.86, 0.80, grime=0.6, mud=0.55, skin="arms"); face(b, 0.8, grime=0.45); hide = fabric("jerkin", rgb("#4a3a2c"), 0.7, 1.2, rgb("#5e5648"), seed=16, hide=True, mud=0.2); t.shell("jerkin", hide, TORSO, 0.024, 0.93, 1.49, 0.5, thick=0.006, cut=lambda x, y, z: not (y < -0.02 and abs(x) < 0.03 + 0.25 * max(0, z - 1.25)))
    kerchief(b, t, fabric("rag", rgb("#4c332c"), 0.6, 1.6, mud=0, dust=0.1, seed=5), 0.010, 34, 8, -28); t.belt("belt", M["leather"], 0.985, 0.085, 0.030); t.hang(gear.pouch(M, 0.12, 0.15, 0.05, "leather"), -84, 0.985); b.bind(wooden_crate(M), "S")


def wooden_crate(M, w=0.46, d=0.34, h=0.30):
    """Slats, one half under a lid, cans in the other. Centre at the origin."""
    plank = metal("slat", rgb("#7a6243"), 0.0, 0.3, 0.7, 6.0); a = [kit.box((w, 0.016, h * 0.27), (0, s * (d / 2 - 0.008), -h / 2 + i * h * 0.355), bevel=0.003, mat=plank) for s in (-1, 1) for i in range(3)] + [kit.box((0.016, d - 0.03, h * 0.27), (s * (w / 2 - 0.008), 0, -h / 2 + i * h * 0.355), bevel=0.003, mat=plank) for s in (-1, 1) for i in range(3)]
    a += [kit.box((0.034, 0.034, h), (x * (w / 2 - 0.03), y * (d / 2 - 0.03), -h / 2), bevel=0.003, mat=M["wood"]) for x in (-1, 1) for y in (-1, 1)] + [kit.box((w - 0.03, d - 0.03, 0.02), (0, 0, -h / 2), bevel=0, mat=plank), kit.box((w * 0.5, d - 0.05, h * 0.62), (-w * 0.22, 0, -h / 2 + 0.01), bevel=0.02, mat=M["canvas"])] + [kit.box((w * 0.52, d * 0.30, 0.016), (w * 0.24, (i - 1) * d * 0.335, h / 2 - 0.006), bevel=0.003, mat=plank) for i in range(3)]
    for x, y, r, k in ((-0.16, -0.08, 0.050, "rusty"), (-0.06, -0.09, 0.044, "steel"), (-0.15, 0.06, 0.044, "dark"), (-0.05, 0.05, 0.050, "rusty")): a.append(kit.cyl(r, 0.13, (x, y, 0.045), mat=M[k]))
    return kit.join(a, "crate")


def mechanic(b, t, M, f):
    """Overalls that were blue once, a rusty helmet, a cigarette he takes his time over."""
    dye(b, "body", rgb("#4d5760"), 0.92, 0.85, 0.5, 1.0, skin="arms", grime=0.6, mud=0.55, soot=0.25)
    face(b, 0.8, grime=0.55)
    for kind in b.mats:
        if kind == "tools": dye(b, kind, rgb("#4c3a2a"), 0.88, 0.8, 0.5, 0.8, grime=0.6)
        if kind in ("helmet", "cap", "hat"): kit.principled(b.mats[kind]).inputs["Alpha"].default_value = 0.0
    y, _, z = head_at(b); shell = metal("hard", rgb("#6b5f4a"), 0.40, 0.8, 0.6, 5.0); r = 0.118; dome = kit.lathe([(0, r * 0.98), (r * 0.45, r * 0.88), (r * 0.82, r * 0.55), (r * 0.99, 0.0), (r * 1.13, -r * 0.16), (r * 1.10, -r * 0.20), (r * 0.94, -0.004)], mat=shell); dome.data.transform(Matrix.Diagonal((0.93, 1.10, 1.0, 1))); hat(b, dome, r, (y + 0.002, 0, z + 0.150), dome=True); t.shell("patch", fabric("knees", rgb("#4a4640"), 0.7, 1.0, seed=3, mud=0.6), ("L Thigh", "R Thigh", "L Calf", "R Calf"), 0.008, 0.42, 0.60, 0.3, cut=lambda x, q, h: q < 0.0)
    ash = kit.paint("ember", rgb("#ff7a2c"), glow=1.0); b.bind(kit.join([kit.cyl(0.0065, 0.075, (0, 0.03, 0), (90, 0, 0), bevel=0, seg=8, mat=kit.paint("paper", rgb("#b5ae9c"))), kit.ball(0.0095, (0, -0.048, 0), mat=ash)], "smoke"), "W")


def matron(b, t, M, f):
    """About fifty, sleeves down, an apron with work on it, a kerchief."""
    tint(b, rgb("#5d4351"), 0.85, 0.85, mud=0.35, skin="hands"); face(b, 0.75, grime=0.25); hair(b, 0.35, 0.65, rgb("#5f5850")); wool = fabric("skirt", rgb("#46403f"), 0.55, 1.3, rgb("#5d4351"), mud=0.6, seed=8); cut = dict(flare=0.13, folds=0.014, waves=11, seed=14, m=36); taut(t, t.wrap("skirt", wool, 1.10, 0.26, 0.012, hem=0.03, **cut), 0.012); t.shell("stockings", wool, ("L Calf", "R Calf"), 0.006, 0.12, 0.50)
    a = fabric("apron", rgb("#7d775f"), 0.8, 0.9, rgb("#6d5e44"), mud=0.45, seed=18, dust=0.1); taut(t, t.wrap("apron", a, 1.10, 0.38, 0.030, front=190, turn=180, hem=0.015, **cut), 0.024); t.belt("belt", M["strap"], 1.090, 0.045); t.hang(gear.pouch(M, 0.17, 0.13, 0.03, "canvas"), 12, 0.95)
    kerchief(b, t, fabric("kerchief", rgb("#6d5a3c"), 0.5, 1.4, mud=0, dust=0.1, seed=6), 0.012, 32, -14, -42, seed=2)


def tin_mug(M): return kit.join([kit.lathe([(0.0005, -0.045), (0.036, -0.045), (0.039, 0.0), (0.040, 0.045), (0.036, 0.045), (0.034, 0.020), (0.0005, 0.020)], mat=M["steel"]), kit.pipe([(0, 0.039, 0.028), (0, 0.066, 0.022), (0, 0.066, -0.018), (0, 0.038, -0.026)], 0.0045, M["steel"])], "mug")


def broom(M):
    """The stick runs along +Y from the upper hand, bristles at the end."""
    straw = metal("straw", rgb("#7d6434"), 0.0, 0.3, 0.7, 7.0); r = np.random.default_rng(8); a = [kit.cyl(0.0135, 1.24, (0, 1.12, 0), (90, 0, 0), mat=M["wood"]), kit.box((0.30, 0.05, 0.05), (0, 1.13, -0.025), bevel=0.012, mat=M["wood"])]
    for i in range(46): x = -0.14 + 0.28 * (i % 23) / 22; y = -0.012 + 0.024 * (i // 23); a.append(kit.pipe([(x, 1.15, y), (x * 1.10 + float(r.normal(0, 0.004)), 1.21, y * 1.6), (x * 1.22 + float(r.normal(0, 0.010)), 1.285 + float(r.normal(0, 0.008)), y * 2.6)], 0.0052, straw))
    return kit.join(a, "broom")


def sack(M, long=0.30, r=0.155, seed=3):
    """Full, tied at one end, lying along Y."""
    jute = fabric("jute", rgb("#54452e"), 0.75, 2.4, rgb("#46402f"), mud=0.35, seed=seed); jute["gb"] = 0
    def skin(u, v): a, y = 2 * np.pi * u, 1 - 2 * v; w = r * max(0.02, 1 - abs(y) ** 3.2) ** 0.5 * (0.30 + 0.70 * min(1, (1 + y) * 2.6 if y < -0.6 else 1)); w *= 1 + 0.16 * kit.noise3(np.sin(a) * 1.6, np.cos(a) * 1.6, y * 2.2 + seed) + 0.07 * kit.noise3(np.sin(a) * 4, np.cos(a) * 4, y * 7) + 0.05 * abs(y) ** 3 * np.sin(9 * a); return (w * np.sin(a), y * long, w * np.cos(a) * (0.80 if np.cos(a) < 0 else 0.92))
    neck = kit.lathe([(0.030, 0.0), (0.026, 0.020), (0.055, 0.075), (0.050, 0.080)], mat=jute); neck.data.transform(Matrix.Translation((0, -long + 0.012, 0)) @ Matrix.Rotation(np.radians(90), 4, "X")); o = kit.join([kit.grid(skin, 40, 26, 0.004, jute), neck, kit.cyl(0.031, 0.014, (0, -long + 0.006, 0), (90, 0, 0), mat=M["strap"])], "sack"); o.data.transform(Matrix.Rotation(np.pi, 4, "Z") @ Matrix.Diagonal((1.0, 1.0, 0.84, 1))); return o


def carrier(b, t, M, f):
    """Young, sleeves rolled up, a leather over the shoulder and a sack on it."""
    tint(b, rgb("#364246"), 0.88, 0.85, grime=0.5, mud=0.5, skin="arms"); face(b, 0.8, grime=0.45); hide = fabric("pad", rgb("#4c301d"), 0.6, 1.2, seed=19, hide=True, mud=0.1); t.shell("pad", hide, ("Spine2", "L Clavicle", "R Clavicle", "Neck", "R UpperArm"), 0.022, 1.30, 1.52, 0.5, thick=0.006, cut=lambda x, y, z: x > 0.10 - 0.6 * (z - 1.30))
    legs = fabric("legs", rgb("#4b3a24"), 0.6, 1.2, rgb("#6e5c3f"), mud=0.6, seed=20); t.shell("legs", legs, (*LEGS, "Pelvis", "Spine"), 0.013, 0.06, 1.01, 0.4); t.belt("belt", M["leather"], 0.99, 0.05); t.hang(gear.pouch(M, 0.12, 0.14, 0.05, "canvas"), 74, 0.98); hair(b, 0.4, 0.8); b.bind(sack(M), "S")


def sitter(b, t, M, f):
    """On a box, a tin in the left hand, a spoon in the right. The box belongs to the picture."""
    tint(b, rgb("#3a3f36"), 0.8, 0.9, grime=0.5, mud=0.5, skin="hands"); face(b, 0.8, grime=0.4); m = fabric("jacket", rgb("#6f5732"), 0.6, 1.2, rgb("#3d4b52"), mud=0.35, seed=27); t.shell("jacket", m, (*TORSO, "L UpperArm", "R UpperArm", "L Forearm", "R Forearm", "Neck"), 0.024, 0.93, 1.525, 0.6, cut=lambda x, y, z: not (abs(x) < 0.05 and y < -0.02 and z > 1.02))
    t.shell("knees", fabric("knees", rgb("#4c3a28"), 0.7, 1.0, seed=6, mud=0.5), ("L Thigh", "R Thigh", "L Calf", "R Calf"), 0.010, 0.40, 0.62, 0.3, cut=lambda x, y, z: y < 0.0); scarf(b, t, "#444d4d", 1.475, 0.034); y, _, z = head_at(b); hat(b, gear.cap(M, fabric("cap", rgb("#3b3a32"), 0.4, 1.0), 0.112, peak=False), 0.112, (y, 0, z + 0.150))
    b.bone("T", (0, 0, 0)); b.bind(kit.join([kit.lathe([(0.0005, -0.050), (0.037, -0.050), (0.037, 0.050), (0.034, 0.050), (0.034, 0.030), (0.0005, 0.030)], mat=M["rusty"]), kit.cyl(0.0375, 0.060, (0, 0, -0.030), mat=kit.paint("label", rgb("#5c6a3c"), vary=0.5))], "tin"), "S")
    b.bind(kit.join([kit.pipe([(0, 0.075, 0), (0, -0.045, 0.004)], 0.0040, M["steel"], False), kit.ball(0.017, (0, -0.060, 0.002), (0.8, 1.25, 0.35), mat=M["steel"])], "spoon"), "W"); b.bind(wooden_crate(M, 0.50, 0.38, 0.40), "T")


def sweeper(b, t, M, f):
    """An older man with a broom, gray with ash from the shoulders down."""
    tint(b, rgb("#37342f"), 0.9, 0.85, grime=0.5, mud=0.6, skin="hands"); face(b, 0.8, grime=0.35); longcoat(b, t, "kittel", rgb("#4d4449"), 0.44, 30, 0.10, patch=rgb("#6a5d4a"), seed=44, dirt=0.35, mud=0.5, waist=True); smock(b, t, "apron", fabric("apron", rgb("#5b5140"), 0.7, 0.9, rgb("#453b30"), seed=45, mud=0.6), 1.12, 0.56, 120)
    t.belt("belt", M["strap"], 0.99, 0.045); scarf(b, t, "#77705f", 1.475, 0.040); t.hang(gear.pouch(M, 0.13, 0.13, 0.05, "canvas"), -84, 0.97); b.bind(broom(M), "W")


class Sitter(moves.Folk):
    def __init__(self, *a, **k): super().__init__(*a, **k); self.use = ("idle",)


def watch(b, t, M, f):
    """Guards of the holds: plate over a quilted coat, a yellow band, a lamp on the helmet."""
    tint(b, rgb("#4a4a42"), 0.75); face(b); coat = longcoat(b, t, "coat", rgb("#3d4534") if not f else rgb("#4f4232"), 0.58, 34, 0.10, patch=rgb("#6b5a3a"), seed=12 + f, dirt=0.55, mud=0.45, sleeves=True); plate = metal("plate", rgb("#5e6468"), 0.5, 0.8, 0.5, 4.0); t.stick(kit.box((0.29, 0.024, 0.32), (0, -0.012, -0.16), bevel=0.012, mat=plate), 0, 1.24, "Spine1", 0.036); t.stick(kit.box((0.29, 0.024, 0.32), (0, -0.012, -0.16), bevel=0.012, mat=plate), 180, 1.24, "Spine1", 0.036)
    t.shell("band", fabric("band", rgb("#b08a2c"), 0.4), ("R UpperArm",), 0.030, 1.25, 1.34, 0.1); t.belt("belt", M["leather"], 0.99, 0.055, 0.040); t.stick(gear.pouch(M), 60, 0.96, gap=0.045); t.stick(gear.lamp(M), -65, 0.94, gap=0.05); y, _, z = head_at(b)
    for k in ("helmet", "cap", "hat"):
        if k in b.mats: kit.principled(b.mats[k]).inputs["Alpha"].default_value = 0.0
    hat(b, gear.helmet(M, "dark" if f else "rusty", 0.122, 0.010, "amber"), 0.122, (y + 0.004, 0, z + 0.135), dome=True); scarf(b, t, "#736443", 1.475, 0.038); b.bind(gear.nail_rifle(M) if f else gear.lamp_pole(M) if False else gear.nail_rifle(M), "W")


class Guard(moves.Outrider): use = ("idle", "walk")


# ---------------------------------------------------------------- those outside

def mask(t, color): t.shell("mask", fabric("mask", rgb(color), 0.5, 1.2, seed=2), ("MJaw", "Head", "MBottomLip", "MUpperLip", "LMouthBottom", "RMouthBottom", "LCaninus", "RCaninus", "LUpperlip", "RUpperlip", "LMouthCorner", "RMouthCorner", "LMasseter", "RMasseter", "Neck"), 0.010, None, 1.655, 0.4)
def papers(b, M): b.bind(gear.pipe_club(M), "W"); b.bind(gear.clipboard(M, kit.paint("paper", rgb("#b0aa92"))), "S")


def collector(b, t, M, f):
    """A suit that has slept outside, hazard armband, a mask of cloth, pipe and clipboard."""
    tint(b, rgb("#3c3a40"), 0.5, 1.6, mud=0.6, dust=0.35, skin="hands"); face(b, 0.6, grime=0.6); longcoat(b, t, "mac", rgb("#5c4526"), 0.46, 70, 0.10, dirt=0.75, mud=0.6, seed=3, patch=rgb("#6b3a2a")); mask(t, "#8a3326"); scarf(b, t, "#7a3a2c", 1.47, 0.036, 18)
    t.shell("band", fabric("band", rgb("#b7a23a"), 0.4), ("L UpperArm",), 0.028, 1.25, 1.34, 0.1); t.belt("belt", M["leather"], 1.0, 0.055); t.hang(gear.pouch(M, 0.13, 0.16, 0.06, "leather"), 88, 0.95); t.hang(gear.coil(M, 0.09, 4, "strap"), -100, 0.98)
    for o, s in ((1, "L"), (-1, "R")): t.stick(kit.box((0.13, 0.17, 0.03), (0, 0.05, 0), (0, 0, 0), bevel=0.01, mat=M["rusty"]), 90 * o, 1.44, f"{s} Clavicle", -0.02)
    papers(b, M)


def collector_b(b, t, M, f):
    """Broad, in a rain cape cut from a lorry cover, a peaked cap, the yellow band across the chest."""
    tint(b, rgb("#33302c"), 0.8, 0.9, mud=0.6, skin="hands"); face(b, 0.6, grime=0.6); mask(t, "#333a2e"); cape = fabric("cape", rgb("#2a3a3d"), 0.65, 1.1, rgb("#4a3d30"), mud=0.5, dust=0.15, wet=0.6, seed=33)
    t.wrap("cape", cape, 1.475, 0.66, 0.036, bones=TORSO + ("L UpperArm", "R UpperArm", "L Thigh", "R Thigh"), front=40, flare=0.10, folds=0.018, waves=8, skirt=False, seed=33, n=84, m=34, hem=0.05, weigh=softly, slope=lambda a: 0.12 * abs(np.sin(np.radians(a)))); t.wrap("hood", cape, 1.52, 1.36, 0.046, bones=("Neck", "Spine2", "L Clavicle", "R Clavicle"), front=70, flare=0.35, folds=0.014, waves=5, skirt=False, m=10, seed=5)
    y, _, z = head_at(b); r = 0.114; hat(b, kit.join([gear.cap(M, fabric("wool", rgb("#2f2b28"), 0.4, 1.0), r), kit.lathe([(r * 1.05, -r * 0.06), (r * 1.07, r * 0.20)], mat=kit.paint("band", rgb("#a8902c"), vary=0.6))], "cap"), r, (y + 0.004, 0, z + 0.158)); papers(b, M)


def collector_c(b, t, M, f):
    """Thin, hood up, a rifle in a bag as long as her back."""
    tint(b, rgb("#3b3631"), 0.85, 0.8, mud=0.6, skin="hands"); face(b, 0.6, grime=0.6); mask(t, "#352f28"); olive = longcoat(b, t, "parka", rgb("#45442b"), 0.66, 40, 0.07, dirt=0.7, mud=0.5, seed=15, patch=rgb("#5a3324"), waist=True); t.hood("hood", olive, 0.030, 72, 1.42, 0.0, seed=7, cowl=0.02, brow=50)
    t.shell("band", fabric("band", rgb("#b7a23a"), 0.4), ("L UpperArm",), 0.030, 1.25, 1.34, 0.1); t.belt("belt", M["strap"], 0.99, 0.045); t.hang(gear.pouch(M, 0.12, 0.15, 0.05, "leather"), 80, 0.98); t.ribbon("sling", M["leather"], [(58, 1.46), (24, 1.32), (-28, 1.14), (-80, 1.02)], 0.045, 0.014, 0.006, over=True)
    bag = fabric("bag", rgb("#4a3a2b"), 0.6, 1.3, seed=16, mud=0.3); t.hang(kit.join([kit.box((0.165, 0.085, 0.92), (0, -0.045, -0.92), bevel=0.036, mat=bag), *(kit.box((0.172, 0.092, 0.030), (0, -0.045, z), bevel=0.010, mat=M["leather"]) for z in (-0.70, -0.38, -0.12)), kit.cyl(0.028, 0.10, (0, -0.045, -0.02), mat=M["dark"])], "bag"), 178, 1.72, "Spine2", tilt=17, bones=TORSO); papers(b, M)


def collector_n(b, t, M, f):
    """The one with a name: a long oxblood coat, a wide hat, a steel drawer of files on the back."""
    tint(b, rgb("#2b2a2e"), 0.85, 0.8, mud=0.5, skin="hands"); face(b, 0.6, grime=0.5); mask(t, "#26282c"); hide = longcoat(b, t, "oxblood", rgb("#521f1b"), 0.24, 44, 0.17, dirt=0.55, mud=0.5, seed=41, hide=True, waist=True); t.wrap("cape", hide, 1.475, 1.20, 0.040, bones=TORSO + ("L UpperArm", "R UpperArm"), front=70, flare=0.10, folds=0.010, waves=6, skirt=False, m=14, seed=3)
    t.belt("belt", M["leather"], 1.0, 0.075); t.shell("band", fabric("band", rgb("#b7a23a"), 0.4), ("L UpperArm",), 0.060, 1.22, 1.32, 0.1); t.hang(gear.pouch(M, 0.14, 0.16, 0.06, "leather"), -70, 0.98); steel = metal("drawer", rgb("#46543f"), 0.45, 0.8, 0.5, 4.0)
    t.hang(kit.join([kit.box((0.38, 0.24, 0.60), (0, -0.12, -0.60), bevel=0.010, mat=steel), *(kit.box((0.33, 0.014, 0.175), (0, -0.244, z), bevel=0.006, mat=steel) for z in (-0.585, -0.390, -0.195)), *(kit.pipe([(-0.05, -0.25, z), (-0.05, -0.275, z), (0.05, -0.275, z), (0.05, -0.25, z)], 0.006, M["steel"]) for z in (-0.50, -0.305, -0.11)), *(kit.box((0.05, 0.006, 0.03), (0.11, -0.251, z), bevel=0, mat=kit.paint("tag", rgb("#a89c78"))) for z in (-0.52, -0.325, -0.13)), kit.box((0.34, 0.20, 0.05), (0, -0.12, 0.0), (0, 0, 3), bevel=0.012, mat=kit.paint("files", rgb("#8c7f5e"), vary=0.7))], "files"), 180, 1.52, "Spine2", bones=TORSO)
    for o in (1, -1): t.ribbon("strap", M["leather"], [(20 * o, 1.06), (24 * o, 1.28), (42 * o, 1.44), (110 * o, 1.485), (155 * o, 1.42)], 0.045, 0.014, 0.007, over=True)
    felt = fabric("felt", rgb("#26201c"), 0.6, 0.8, mud=0, dust=0.35, seed=2); r = 0.112; dome = kit.lathe([(0, r * 0.90), (r * 0.62, r * 0.98), (r * 0.90, r * 0.72), (r * 0.99, r * 0.05), (r * 1.55, -r * 0.10), (r * 2.02, r * 0.02), (r * 2.02, -r * 0.04), (r * 1.50, -r * 0.18), (r * 0.94, -r * 0.08)], mat=felt); dome.data.transform(Matrix.Diagonal((0.95, 1.08, 1.0, 1))); y, _, z = head_at(b); hat(b, kit.join([dome, kit.lathe([(r * 1.015, r * 0.04), (r * 0.985, r * 0.26)], mat=M["leather"])], "hat"), r, (y, 0, z + 0.150), (-4, 0, 0)); papers(b, M)


def lienman(b, t, M, f):
    """Long dark coat, hat brim of sheet metal, bottle of air for the nail rifle."""
    tint(b, rgb("#383536"), 0.6, 1.4, mud=0.6, dust=0.3, skin="hands"); face(b, 0.6, grime=0.5); longcoat(b, t, "duster", rgb("#4c4038"), 0.24, 40, 0.18, dirt=0.7, mud=0.6, seed=5, patch=rgb("#5f5644")); scarf(b, t, "#7a3a2c", 1.48, 0.042, -20); y, _, z = head_at(b); hat(b, gear.helmet(M, "dark", 0.114, 0.060), 0.114, (y, 0, z + 0.140), dome=True); fix(b, gear.gas_mask(M, "red", True), "Head", (y + 0.010, 0, z + 0.062)); t.stick(gear.bottle(M, 0.06, 0.36, "rusty"), 205, 1.05, "Spine2", 0.09); t.stick(gear.bedroll(M, 0.40, 0.065), 170, 1.06, "Spine1", 0.05); t.belt("belt", M["leather"], 1.0, 0.055); t.hang(gear.pouch(M, 0.13, 0.14, 0.06, "leather"), 50, 0.95); t.shell("band", fabric("band", rgb("#b7a23a"), 0.4), ("L UpperArm",), 0.028, 1.25, 1.33, 0.1)
    t.ribbon("sling", M["leather"], [(60, 1.47), (22, 1.32), (-30, 1.12), (-85, 1.0)], 0.05, 0.034, 0.008); b.bind(gear.nail_rifle(M), "W")


def wader(b, t, M, f):
    """A sealed suit with a brass bell, weights and weed. It never went up."""
    suit = fabric("suit", rgb("#4d5a48"), 0.7, 1.6, rgb("#5f5a3e"), mud=0.6, dust=0.0, seed=4, wet=0.6); kit.weather(suit, space="rest", moss=0.35)
    for kind in b.mats: dye(b, kind, rgb("#4a5546"), 0.85, 0.7, 0.4, grime=0.5, moss=0.2, mud=0.4)
    t.shell("suit", suit, (*TORSO, *LEGS, *ARMS), 0.040, None, 1.47, 0.9); y, _, z = head_at(b); fix(b, gear.diving_helmet(M), "Head", (y + 0.01, 0, z + 0.075), scale=1.05)
    for k in b.mats:
        if k != "body": kit.principled(b.mats[k]).inputs["Alpha"].default_value = 0.0
    t.belt("belt", M["leather"], 1.0, 0.09)
    for a in (-60, -25, 25, 60, 130, -130): t.hang(kit.box((0.09, 0.045, 0.11), (0, -0.022, -0.055), bevel=0.012, mat=M["rusty"]), a, 0.995)
    t.stick(gear.twin_bottles(M, "steel", 0.08, 0.50), 180, 1.25, "Spine2", 0.065, scale=1.1)
    for o in (1, -1): t.ribbon("strap", M["leather"], [(22 * o, 1.02), (28 * o, 1.30), (50 * o, 1.44), (110 * o, 1.475), (150 * o, 1.38)], 0.05, 0.055, 0.009)
    weed = fabric("weed", rgb("#3c5a2c"), 0.4, 1.5, dust=0, mud=0); r = np.random.default_rng(3)
    for i in range(9): a = float(r.uniform(0, 360)); z0 = float(r.uniform(1.0, 1.42)); t.ribbon("weed", weed, [(a, z0), (a + 14, z0 - 0.16), (a + 4, z0 - 0.34)], 0.022, 0.062, 0.003, steps=14)
    b.bind(gear.boat_hook(M), "W")


def attendant(b, t, M, f):
    """White shirt, headset, lanyard, a number on the chest. Pale as paper, eyes lit by a screen."""
    tint(b, rgb("#77705c"), 0.55, 0.62, 0.4, grime=0.8, mud=0.6, dust=0.25, blood=0.10); face(b, 0.35, grime=0.45); y, _, z = head_at(b); fix(b, gear.headset(M), "Head", (y - 0.012, 0, z + 0.075)); screen = kit.paint("screen", rgb("#9fd8ff"), glow=0.9); fix(b, kit.join([kit.box((0.135, 0.012, 0.030), (0, 0, -0.015), bevel=0.004, mat=screen), kit.box((0.15, 0.010, 0.045), (0, 0.006, -0.022), bevel=0.004, mat=M["dark"])], "visor"), "Head", (y + 0.108, 0, z + 0.095))
    vest = fabric("vest", rgb("#33475a"), 0.9, 1.3, rgb("#4a4a42"), mud=0.5, dust=0.3, seed=2); t.shell("vest", vest, TORSO, 0.022, 0.96, 1.50, 0.8, cut=lambda x, y, z: not (y < -0.02 and abs(x) < 0.02 + 0.32 * max(0, z - 1.20)), thick=0.004); t.wrap("flap", vest, 1.02, 0.80, 0.026, front=60, flare=0.06, folds=0.010, waves=9, seed=3, m=14, hem=0.05); t.ribbon("lanyard", M["black"], [(-32, 1.42), (-10, 1.26), (0, 1.20), (10, 1.26), (32, 1.42)], 0.014, 0.026, 0.004); t.stick(kit.join([kit.box((0.075, 0.006, 0.10), (0, 0, -0.05), bevel=0.003, mat=kit.paint("card", rgb("#b9b4a0"))), kit.box((0.05, 0.004, 0.03), (0, -0.005, -0.02), bevel=0, mat=M["red"])], "card"), 0, 1.17, "Spine1", 0.032); t.belt("belt", M["black"], 1.0, 0.035, 0.02)
    h = b.head["Head"]; w = kit.join([kit.pipe([h + Vector((0.10, 0.01, 0.06)), h + Vector((0.13, 0.12, -0.12)), Vector((0.06, 0.17, 1.10)), Vector((0.10, 0.20, 0.70))], 0.006, M["rubber"])], "cord"); b.bind(w, "Spine2"); b.bind(kit.join([gear.clipboard(M, screen), homeward.mark(0.165, (0, 0, 0.115), (90, 0, 0), metal("mark", rgb("#b9772b"), 0.1, 0.5, 0.4), 0.008)], "clipboard"), "S")
    desk = kit.paint("desk", rgb("#8a8268"), vary=0.4); kit.weather(desk, space="rest", grime=0.7, rust=0.3, dust=0.3); t.stick(kit.join([kit.box((0.30, 0.13, 0.30), (0, -0.065, -0.15), bevel=0.018, mat=desk), kit.box((0.21, 0.01, 0.13), (0, -0.133, -0.10), bevel=0.004, mat=screen), *(kit.box((0.05, 0.012, 0.016), (x, -0.134, -0.235), bevel=0.002, mat=M["dark"]) for x in (-0.09, -0.03, 0.03)), kit.box((0.022, 0.012, 0.016), (0.09, -0.134, -0.235), bevel=0.002, mat=M["red"])], "desk"), 180, 1.40, "Spine2", 0.026)
    for o in (1, -1): t.ribbon("strap", M["black"], [(16 * o, 1.06), (24 * o, 1.28), (40 * o, 1.44), (110 * o, 1.475), (155 * o, 1.40)], 0.030, 0.034, 0.005, steps=50, over=True)
    t.hang(gear.coil(M, 0.10, 5, "black"), -78, 0.98); t.hang(gear.coil(M, 0.08, 4, "tape"), 100, 0.97); t.shell("cuff", M["tape"], ("R Forearm",), 0.010, cut=lambda x, y, z: z < 1.12)


def dead_lamp(M):
    """The pole of a lamplighter with a lantern on its hook that nobody lights."""
    soot = metal("soot", rgb("#1d1b1a"), 0.25, 0.4, 0.8, 4.0); x = -0.105; a = [gear.lamp_pole(M), kit.cyl(0.056, 0.022, (0, -0.600, x), (90, 0, 0), mat=soot), kit.cyl(0.041, 0.135, (0, -0.622, x), (90, 0, 0), mat=kit.paint("dead", rgb("#3a3934"), vary=0.6)), kit.cyl(0.060, 0.028, (0, -0.757, x), (90, 0, 0), mat=soot), kit.cyl(0.030, 0.040, (0, -0.785, x), (90, 0, 0), mat=soot), kit.pipe([(0, -0.820, x), (0, -0.905, x)], 0.005, M["steel"])]
    a += [kit.cyl(0.0035, 0.140, (0.047 * math.cos(q), -0.620, x + 0.047 * math.sin(q)), (90, 0, 0), bevel=0, seg=5, mat=M["steel"]) for q in (0.4, 1.97, 3.54, 5.1)]; return kit.join(a, "dead_lamp")


def unlit(b, t, M, f):
    """Burnt blankets over black sheeting, tied with cable. A round hood, soot where the face is."""
    for kind in b.mats: dye(b, kind, rgb("#232426"), 0.9, 0.7, 0.4, grime=0.3, mud=0.5)
    face(b, 0.5, soot=0.95); sheeting = metal("sheeting", rgb("#17191b"), 0.0, 0.2, 0.55, 3.0); t.wrap("sheeting", sheeting, 1.10, 0.10, 0.030, bones=TORSO + LEGS, front=26, flare=0.12, folds=0.020, waves=13, seed=9, n=96, m=36, hem=0.10, thick=0.004, stiff=0.5)
    burnt = fabric("burnt", rgb("#302b27"), 0.75, 1.5, rgb("#41301f"), mud=0.6, dust=0.15, seed=8); t.wrap("blanket", burnt, 1.475, 0.40, 0.040, bones=TORSO + LEGS + ("L UpperArm", "R UpperArm"), front=30, flare=0.10, folds=0.022, waves=8, seed=6, n=96, m=44, hem=0.12, thick=0.009, stiff=0.5, slope=lambda a: 0.16 * np.sin(np.radians(a)))
    t.hood("hood", burnt, 0.030, 60, 1.40, 0.0, seed=4, cowl=0.030, brow=40); check = fabric("check", rgb("#4a3a24"), 0.7, 1.5, rgb("#2b2724"), mud=0.3, seed=12, stripes=[(1.30, 0.035, rgb("#26282a")), (1.18, 0.05, rgb("#48302a")), (1.05, 0.03, rgb("#26282a"))])
    t.wrap("shawl", check, 1.49, 0.98, 0.058, bones=TORSO + ("L UpperArm", "R UpperArm"), front=64, turn=-24, flare=0.08, folds=0.016, waves=7, skirt=False, seed=14, n=80, m=26, hem=0.10, weigh=softly, slope=lambda a: 0.14 * np.cos(np.radians(a + 40)))
    t.belt("cable", M["black"], 0.985, 0.026, tilt=0.012); t.belt("cable2", M["black"], 0.945, 0.022, tilt=-0.014); t.hang(gear.coil(M, 0.085, 5, "black"), -62, 0.96)
    for i in range(4): t.hang(kit.join([kit.lathe([(0.014, 0), (0.024, 0.02), (0.026, 0.05), (0.012, 0.075)], (0, -0.03, -0.09), mat=M["dark"])], "dead_bulb"), 40 + i * 14, 0.96)
    b.bind(dead_lamp(M), "W")


def bloomed(b, t, M, f):
    """One half is a man in a torn shirt. The glass of the wood has taken the other: shoulder, arm, half of the face."""
    for kind in b.mats:  # the shirt of the photograph becomes his chest
        if kind not in ("head", "opacity"): dye(b, kind, rgb("#94725b"), 0.96, 0.12, 0.6, 1.15, skin="arms", grime=0.6, mud=0.6, blood=0.25)
    dye(b, "head", sat=0.7, gain=1.3, skin=True, grime=0.35); hair(b, 0.6, 1.2, rgb("#6a5844"))
    legs = fabric("legs", rgb("#4a4640"), 0.6, 1.2, rgb("#6b5a40"), mud=0.6, seed=20); t.shell("legs", legs, (*LEGS, "Pelvis", "Spine"), 0.014, 0.30, 1.00, 0.4, cut=lambda x, y, z: z > (0.62 if x < 0 else 0.40) + 0.035 * math.sin(38 * x + 25 * y) + 0.025 * math.sin(71 * y))
    shirt = fabric("shirt", rgb("#9a8a6b"), 0.65, 1.3, rgb("#6f5840"), seed=5, mud=0.75, blood=0.4); t.shell("shirt", shirt, (*TORSO, "L UpperArm"), 0.022, 0.80, 1.51, 0.5, cut=lambda x, y, z: x > 0.06 - 0.48 * (1.50 - z) + 0.018 * math.sin(55 * z + 9 * y) and z > 0.90 + 0.035 * math.sin(42 * x + 21 * y))
    m = lattice(); k = b.tall; h = b.head; y, _, up = head_at(b); arm, elbow, hand = h["R UpperArm"], h["R Forearm"], h["R Hand"]; along = (hand - elbow).normalized()
    grow = lambda bone, place, way, n, size, spread, fan, seed, thick=1.0: b.bind(crystals(m, place, way, n, [v * k for v in size], spread * k, fan, seed, thick), bone)
    grow("Spine2", arm + at(-0.03, 0.05, 0.02) * k, at(-0.20, -0.50, 0.85), 6, (0.22, 0.56), 0.060, 0.28, 3, 1.55)
    grow("Spine2", at(-0.09, -0.10, 1.22) * k, at(-0.80, -0.45, 0.40), 5, (0.12, 0.32), 0.055, 0.38, 8, 1.35)
    grow("Spine2", at(0.09, -0.12, 1.30) * k, at(0.70, -0.60, 0.30), 5, (0.10, 0.22), 0.045, 0.40, 13, 1.4)
    grow("R UpperArm", arm.lerp(elbow, 0.45), at(-0.10, -0.95, 0.20), 4, (0.18, 0.32), 0.045, 0.40, 21, 1.8)
    grow("R Forearm", elbow.lerp(hand, 0.25), along * 0.95 + at(-0.10, -0.40, 0.10), 5, (0.24, 0.42), 0.038, 0.24, 34, 1.6)
    grow("R Forearm", elbow, at(-0.75, -0.55, 0.30), 3, (0.14, 0.26), 0.030, 0.35, 55, 1.4)
    grow("R Hand", hand - along * 0.02 * k, along, 4, (0.28, 0.46), 0.030, 0.17, 89, 1.45)
    grow("Head", at(y - 0.03, -0.065, up + 0.15) * k, at(-0.30, -0.70, 0.65), 5, (0.14, 0.30), 0.030, 0.36, 7, 1.7)
    grow("Head", at(y + 0.045, -0.052, up + 0.10) * k, at(0.60, -0.70, 0.30), 6, (0.07, 0.17), 0.030, 0.42, 17, 1.8)
    grow("Pelvis", at(-0.02, -0.14, 0.98) * k, at(-0.15, -0.90, -0.10), 4, (0.10, 0.22), 0.045, 0.42, 29, 1.4)
    grow("R Calf", h["R Calf"].lerp(h["R Foot"], 0.45), at(0.10, -0.60, 0.75), 4, (0.12, 0.24), 0.035, 0.32, 41, 1.4); grow("R Foot", h["R Foot"] + at(0.03, -0.02, -0.02) * k, at(0.30, -0.60, 0.70), 4, (0.08, 0.17), 0.030, 0.40, 43, 1.5)


def lattice():
    """The glass of the Glasswood as paint: dark veins, light at the root, white tips. The second material is the ground edge of the columns."""
    m = kit.paint("lattice", glow=0.1, vary=0); p, t = kit.principled(m), kit.Tree(m); at_ = t.node("Attribute", 1, {"attribute_name": "rest"}); tip = t.node("Attribute", 2, {"attribute_name": "tip"}); face = t.node("Attribute", 2, {"attribute_name": "tone"})
    vein = t.noise(at_, 16.0, 4.0); c = t.mix(t.ramp(t.math("ADD", t.mul(vein, 0.7), t.mul(face, 0.5)), 0.36, 0.72), (*rgb("#15332f"), 1), (*rgb("#4b8578"), 1)); t.put(p.inputs["Base Color"], t.mix(t.mul(t.ramp(tip, 0.50, 1.0), 0.55), c, (*rgb("#a9c2b8"), 1)))
    t.put(p.inputs["Emission Color"], (*rgb("#35b89c"), 1)); t.put(p.inputs["Emission Strength"], t.mul(t.mul(t.ramp(tip, 0.55, 0.0), t.ramp(vein, 0.46, 0.64)), 0.42)); m["ao"] = 0.4; m["gb"] = 0
    e = kit.paint("lattice_edge", rgb("#78aa9d"), glow=0.05, vary=0); e["ao"] = 0.3; e["gb"] = 0; return m, e


def crystals(mats, place, way, n, size, spread, fan, seed, thick=1.0):
    """Six-sided columns with a slanted point from one root, the longest first."""
    r = np.random.default_rng(seed); made = []
    for i in range(n):
        h = (size[0] + (size[1] - size[0]) * (1 - i / n) ** 1.3) * r.uniform(0.88, 1.08); w = h * r.uniform(0.105, 0.150) * thick; cut = r.uniform(0.60, 0.80); turn = r.uniform(0, 6.28); off = r.normal(0, 0.35, 2) * w
        ring = lambda z, q, tilt=0.0: [(q * w * math.cos(turn + a) * r.uniform(0.86, 1.1), q * w * math.sin(turn + a), z * h + tilt * w * math.cos(a)) for a in [j * math.tau / 6 for j in range(6)]]
        pts = ring(0, 0.72) + ring(0.18, 1.0) + ring(cut, 0.90, 0.7) + [(*off, h)]
        def build(bm):
            for q in pts: bm.verts.new(q)
            got = bmesh.ops.convex_hull(bm, input=bm.verts[:]); bmesh.ops.delete(bm, geom=list({g for g in got["geom_interior"] + got["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
            bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(9), verts=bm.verts[:], edges=bm.edges[:])
            for q in bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(0.0045, w * 0.08), segments=1, affect="EDGES", clamp_overlap=True)["faces"]: q.material_index = int(r.random() < 0.8)
        o = kit._bm("crystal", build); me = o.data; me.materials.append(mats[0]); me.materials.append(mats[1]); me.shade_flat()
        me.attributes.new("tip", "FLOAT", "POINT").data.foreach_set("value", [min(1.0, max(0.0, v.co.z / h)) for v in me.vertices]); me.attributes.new("tone", "FLOAT", "FACE").data.foreach_set("value", r.uniform(0, 1, len(me.polygons)).astype("f"))
        d = (Vector(way).normalized() + Vector(r.normal(0, fan if i else fan * 0.3, 3))).normalized(); side = Vector(r.normal(0, spread, 3)); side -= side.dot(d) * d; me.transform(Matrix.Translation(Vector(place) + side - d * 0.03) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()); made.append(o)
    return kit.join(made, "crystals")


# ---------------------------------------------------------------- the cast

def folk(avatar, dress, kind=moves.Folk, tall=1.0, wide=1.0, folder="people", **mv): return (folder, avatar, dress, kind, dict(tall=tall, wide=wide, moves=mv))


CAST = {
    "warden_m": ("people", "Police_Male_02", warden, moves.Warden, dict(tall=1.03, wide=1.04)), "warden_f": ("people", "Police_Female_01", warden, moves.Warden, dict(tall=1.02)),
    "breaker_m": ("people", "Male_Adult_11", breaker, moves.Breaker, dict(tall=1.06, wide=1.10)), "breaker_f": ("people", "Sports_Female_02", breaker, moves.Breaker, dict(tall=1.07, wide=1.10)),
    "outrider_m": ("people", "Male_Adult_18", outrider, moves.Outrider, {}), "outrider_f": ("people", "Female_Adult_04", outrider, moves.Outrider, {}),
    "operator_m": ("people", "Male_Adult_07", operator, moves.Operator, {}), "operator_f": ("people", "Female_Adult_09", operator, moves.Operator, {}),
    "burner_m": ("people", "Fire_Male_04", burner, moves.Burner, dict(tall=1.01, wide=1.03)), "burner_f": ("people", "Fire_Female_01", burner, moves.Burner, dict(tall=1.02)),
    "medic_m": ("people", "Medical_Male_01", medic, moves.Medic, {}), "medic_f": ("people", "Medical_Female_02", medic, moves.Medic, {}),
    "guard_1": ("people", "Military_Male_02", watch, Guard, {}), "guard_2": ("people", "Security_Female_01", watch, Guard, dict(tall=1.01)),
    "settler_1": folk("Wood_Male_01", settler(1), hands=moves.cup, idle=("m_idle_neutral_02", 0.0, 0.4), long=(14, 5)), "settler_2": folk("Female_Adult_14", settler(2), hands=moves.still("warm"), work=("f_work_mid", 0.1, 0.35), idle=("f_idle_neutral_03", 0.0, 0.4)),
    "settler_3": folk("Female_Adult_08", settler(3), hands=moves.still("folded"), work=("f_work_mid", 0.5, 0.75), idle=("f_idle_waiting_01", 0.2, 0.5)), "settler_4": folk("Male_Adult_04", settler(4), hands=moves.still("belt"), work=("m_work_mid", 0.5, 0.75), idle=("m_idle_look_around_01", 0.2, 0.6)),
    "settler_5": folk("Female_Adult_11", settler(5), hands=moves.still("hug", True), tall=0.97, idle=("f_idle_breathe_02", 0.0, 0.5)), "settler_6": folk("Gardener_Male_01", settler(6), hands=moves.still("brow"), tall=0.99, idle=("m_idle_neutral_05", 0.0, 0.3), long=(16, 6)),
    "settler_7": folk("Female_Adult_10", elder, hands=moves.stick, tall=0.94, lean=20.0, walk="m_walk_slow_01", idle=("f_idle_neutral_01", 0.0, 0.3), long=(14, 5)), "settler_8": folk("Male_Adult_14", grandfather, hands=moves.keepsake, tall=0.97, lean=12.0, walk="m_walk_slow_01", idle=("m_idle_neutral_03", 0.0, 0.3), long=(16, 6)),
    "settler_9": folk("Female_Adult_12", girl, hands=moves.mend, tall=0.92, wide=0.96, idle=("f_idle_neutral_03", 0.0, 0.3), long=(16, 6)), "settler_10": folk("Male_Adult_16", loader, hands=moves.crate, tall=1.03, wide=1.20, idle=("m_idle_neutral_02", 0.0, 0.3), long=(16, 6)),
    "settler_11": folk("Construction_Male_04", mechanic, hands=moves.smoke, idle=("m_idle_neutral_05", 0.0, 0.4), long=(16, 5)), "settler_12": folk("Female_Adult_15", matron, hands=moves.bundle, wide=1.10, idle=("f_idle_neutral_02", 0.0, 0.3), long=(14, 5)),
    "settler_13": folk("Male_Adult_01", carrier, hands=moves.sack, tall=1.02, idle=("m_idle_neutral_02", 0.0, 0.3), long=(14, 5)), "settler_14": folk("Male_Adult_05", sitter, Sitter, hands=moves.eat, long=(16, 5)), "settler_15": folk("Male_Adult_13", sweeper, hands=moves.sweep, tall=0.98, idle=("m_idle_neutral_05", 0.0, 0.3), long=(16, 6)),
    "collector_b": ("beasts", "Male_Adult_12", collector_b, moves.Raider, dict(tall=1.03, wide=1.16)), "collector_c": ("beasts", "Female_Adult_09", collector_c, moves.Raider, dict(tall=1.02, wide=0.95)), "collector_n": ("beasts", "Business_Male_07", collector_n, moves.Raider, dict(tall=1.03)),
    "collector": ("beasts", "Business_Male_01", collector, moves.Raider, dict(tall=1.01)), "lienman": ("beasts", "Business_Male_05", lienman, moves.Nailer, dict(tall=1.02)), "wader": ("beasts", "Fire_Male_01", wader, moves.Diver, dict(tall=1.05, wide=1.08)),
    "attendant": ("beasts", "Business_Male_06", attendant, moves.Clerk, {}), "unlit": ("beasts", "Male_Adult_20", unlit, moves.Snuffer, dict(tall=1.03)), "bloomed": ("beasts", "Male_Adult_01", bloomed, moves.Husk, dict(tall=1.02)),
    "ines": folk("Female_Adult_07", ines, work=("f_work_mid", 0.1, 0.35), idle=("f_idle_neutral_01", 0.0, 0.4)), "teo": folk("Male_Adult_02", teo, hands=moves.still("ear"), lean=5.0, work=("m_work_table", 0.1, 0.4), idle=("m_idle_neutral_04", 0.0, 0.4)),
    "mirela": folk("Business_Female_03", mirela, idle=("f_idle_nervous_01", 0.1, 0.4), hands=moves.still("hug", True)), "odile": folk("Business_Female_02", odile, work=("f_work_mid", 0.1, 0.35), idle=("f_idle_neutral_02", 0.0, 0.4)),
    "bram": folk("Male_Adult_12", bram, moves.Smith, 1.08, 1.14, idle=("m_idle_neutral_01", 0.0, 0.4), work="x"), "sunhee": folk("Female_Adult_05", sunhee, hands=moves.still("hips"), tall=0.93, wide=0.97, work=("f_work_mid", 0.5, 0.75), idle=("f_idle_neutral_06", 0.0, 0.4)),
    "anselm": folk("Male_Adult_03", anselm, hands=moves.still("warm"), lean=9.0, walk="m_walk_slow_01", idle=("m_idle_neutral_03", 0.0, 0.4)), "wick": folk("Male_Adult_06", wick, tall=0.97, wide=0.93, idle=("m_idle_neutral_02", 0.0, 0.4), hands=moves.pole_hand),
    "dov": folk("Business_Male_04", dov, tall=0.97, wide=1.06, idle=("m_gestic_talk_neutral_01", 0.1, 0.4)), "pilar": folk("Female_Adult_13", pilar, hands=moves.still("back"), tall=1.0, idle=("f_idle_breathe_01", 0.0, 0.6)),
    "yusra": folk("Female_Adult_06", yusra, hands=moves.still("wipe"), work=("f_work_mid", 0.1, 0.35), idle=("f_idle_neutral_04", 0.0, 0.4)), "hollis": folk("Business_Male_07", hollis, idle=("m_idle_neutral_06", 0.0, 0.4), hands=moves.board_hand),
}

# Skin by daylight. Those without an entry keep the tone of their photograph.
TONE = {"warden_m": "#8c6a4e", "warden_f": "#5a3b2c", "breaker_m": "#8a6248", "breaker_f": "#4a3026", "outrider_m": "#3f2a22", "outrider_f": "#8a6a4e", "operator_m": "#8a6b4a", "operator_f": "#8d6a56", "burner_f": "#553628", "medic_m": "#6b4836", "medic_f": "#573a2b",
    "guard_1": "#744f39", "guard_2": "#8e6549", "settler_1": "#7a5639", "settler_2": "#4b3025", "settler_3": "#987256", "settler_4": "#69472f", "settler_5": "#3c2821", "settler_6": "#98694e", "settler_7": "#7c553d", "settler_8": "#93674d", "settler_9": "#8f6b52", "settler_10": "#5a3b2b", "settler_11": "#80573f", "settler_12": "#8a5f47", "settler_13": "#5f412f", "settler_14": "#8f6a50", "settler_15": "#94705a",
    "collector": "#8b6650", "collector_b": "#6f4b38", "collector_c": "#9a765c", "collector_n": "#7c5a48", "lienman": "#6a4a38", "attendant": "#a79a8c", "ines": "#75503a", "teo": "#96745c", "mirela": "#a07f69", "odile": "#523629", "bram": "#432c23", "sunhee": "#a27e56", "anselm": "#8c6950", "wick": "#967358", "dov": "#7d5a47", "pilar": "#5f4030", "yusra": "#876246", "hollis": "#a38471"}

# Avatars that stand on high heels.
HEELS = {"Female_Adult_04", "Female_Adult_07", "Female_Adult_05", "Female_Adult_08", "Female_Adult_11", "Female_Adult_13", "Business_Female_02", "Business_Female_03", "Medical_Female_02", "Female_Adult_15"}

# People of the holds stand all day beside lamps and stalls: darker than those who fight, who must be seen first.
SHADE = 0.70; HOLD = {n for n, row in CAST.items() if row[0] == "people" and (row[3] in (moves.Folk, moves.Smith, Sitter) or n.startswith("guard"))}

# How far the game raises dark paint at night (`lift`, paint/src/sheet.rs). Without a number it is 1, and a brown coat beside a lamp turns white.
CAP = {"unlit": 0.95, "collector": 1.10, "collector_b": 1.10, "collector_c": 1.10, "collector_n": 1.10}  # dark on purpose: the most their sheet is brightened
LIFT = {**dict.fromkeys(HOLD, 0.55), **dict.fromkeys(("collector", "collector_b", "collector_c", "collector_n"), 0.6), **dict.fromkeys(("lienman", "wader", "attendant", "bloomed"), 0.7), "sleeper": 0.4, "unlit": 0.45}

PREVIEW = {"idle": (0,), "walk": (1, 5), "run": (2,), "attack": (0, 2, 3, 4, 5), "shoot": (1, 2), "cast": (2, 4), "hit": (1,), "die": (3, 7), "work": (0,), "rest": (0,), "roll": (1, 3, 5)}


def build(name):
    """The dressed body and its moves."""
    folder, avatar, dress, kind, size = CAST[name]; size = dict(size); extra = size.pop("moves", {}); f = 1 if name.endswith("_f") or name == "guard_2" else 0
    kit.reset(ao=(0.8, 0.7)); bpy.data.orphans_purge(do_recursive=True); b = Body(avatar, **size); b.hose, b.tone = None, TONE.get(name)
    for n in ("W", "S"): b.bone(n, (0, 0, 0))
    M = gear.mats(); t = Tailor(b); dress(b, t, M, f)
    if avatar in HEELS: t.soles(M["leather"])
    return b, kind(b, "f" if "Female" in avatar else "m", **extra)


def curled(b, forward, left, lift, up=(64, 50), back=(-96, -84), hands=((0.24, 0.10), (0.20, -0.30))):
    """Asleep on the left side with the knees drawn up, the head to the back."""
    k = b.tall; p = moves.Pose(b); p.whole(roll=86); p.P = at(forward, left, lift); p.bend(yaw=-26); p.look(yaw=-14, roll=6)
    for s, u, d in (("L", up[0], back[0]), ("R", up[1], back[1])): p.spin(f"{s} Thigh", moves.turn(u)); p.spin(f"{s} Calf", moves.turn(d))
    head = p.place()["Head"]
    for s, (f, l), z, pole in zip("LR", hands, (0.0, 0.10), (at(0.6, -0.8, 0), at(0.25, -1.0, 0.05))): p.reach(s, Vector((head.x + l * k, head.y - f * k, lift - 0.03 * k + z * k)), pole); p.curl(s, 0.45)
    return p


def sleeper(preview=False):
    """A woman asleep under her coat on a bedroll, and a child inside the coat with her. The head points away from where the sheet faces."""
    kit.reset(ao=(0.8, 0.7)); bpy.data.orphans_purge(do_recursive=True); M = gear.mats(); low = 0.055; from mathutils.bvhtree import BVHTree
    mother, child = Body("Female_Adult_14"), Body("Female_Adult_12", tall=0.62); mother.tone, child.tone = "#8c674e", "#94705a"
    for b, c in ((mother, "#5b4a3c"), (child, "#4a5350")):
        for n in ("W", "S"): b.bone(n, (0, 0, 0))
        tint(b, rgb(c), 0.85, mud=0.0, skin="hands"); face(b, 0.8, grime=0.25); hair(b, 0.5, 1.0)
    t = Tailor(child); kerchief(child, t, fabric("cap", rgb("#7a4338"), 0.4, 2.0, mud=0, seed=4), 0.014, 34, -6, -34); t = Tailor(mother); scarf(mother, t, "#6f6a55", 1.475, 0.034)
    p = curled(mother, 0.0, -0.10, low + 0.150); q = curled(child, 0.285, 0.02, low + 0.100, (78, 66), (-100, -92), ((0.10, -0.24), (0.14, -0.30))); near = q.place()["Spine2"]; p.reach("R", near + at(0.12, -0.10, 0.10), at(0.15, -1.0, 0.10)); p.curl("R", 0.35)
    for x in (p, q): x.whole(yaw=90); x.show()
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); V, F = [], []
    for b in (mother, child):
        turned = b.arm.matrix_world.inverted()
        for o in b.arm.children_recursive:
            e = o.evaluated_get(dg); me = e.to_mesh(); n = len(V); V += [turned @ e.matrix_world @ v.co for v in me.vertices]; F += [tuple(n + i for i in f.vertices) for f in me.polygons]; e.to_mesh_clear()
    tree = BVHTree.FromPolygons(V, F); m, n = 64, 88; X = np.linspace(-0.34, 0.66, m); Y = np.linspace(-0.92, 0.36, n); Z = np.full((m, n), low)
    for i, x in enumerate(X):
        for j, y in enumerate(Y): hit = tree.ray_cast(Vector((x, y, 2.0)), Vector((0, 0, -1)), 2.0); Z[i, j] = max(low, hit[0].z if hit[0] else 0.0)
    S = Z.copy()
    for _ in range(7): e = np.pad(S, 1, "edge"); S = np.maximum((e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:] + 2 * S) / 6, Z)
    top = Vector((0, 0)); co = []
    for i, x in enumerate(X):
        for j, y in enumerate(Y):
            u, v = i / (m - 1), j / (n - 1); edge = min(1.0, 7 * min(u, 1 - u, v)); fold = 0.010 * kit.noise3(x * 9, y * 5, 1.0) + 0.006 * np.sin(y * 34 + 6 * kit.noise3(x * 4, y * 4)); co.append((x + 0.05 * kit.noise3(y * 4, x * 2, 3.0), y + 0.05 * kit.noise3(x * 4, y * 2, 5.0), S[i, j] + 0.016 + edge * abs(fold) + 0.004))
    faces = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(m - 1) for j in range(n - 1)]; coat = kit._mesh("coat", co, faces, fabric("sleep", rgb("#4d4338"), 0.65, 1.3, rgb("#5b5540"), mud=0.25, seed=31), 180); high(coat); solid = coat.modifiers.new("thick", "SOLIDIFY"); solid.thickness = 0.012; solid.offset = 1
    roll = kit.box((0.86, 1.80, low), (0.12, -0.12, 0), bevel=0.02, mat=fabric("bedroll", rgb("#6b6656"), 0.8, 0.8, rgb("#56604f"), mud=0.5, seed=12)); kit.dent(roll, 0.016, 5, cuts=3); high(roll); pad = kit.box((0.56, 0.27, 0.10), (0.12, 0.60, low - 0.01), (0, 0, 6), bevel=0.045, mat=fabric("bundle", rgb("#4c5566"), 0.6, 1.4, seed=9, mud=0)); kit.dent(pad, 0.022, 7, cuts=2); high(pad)
    boots = [kit.join([kit.box((0.09, 0.25, 0.075), (0, 0, 0), bevel=0.03, mat=M["leather"]), kit.cyl(0.043, 0.13, (0, 0.075, 0.04), mat=M["leather"])], "boot") for _ in range(2)]
    for o, x, a in zip(boots, (-0.26, -0.14), (12, -14)): o.data.transform(Matrix.Translation((x, -0.90, low)) @ Matrix.Rotation(np.radians(a), 4, "Z")); high(o)
    rig = mother.arm; child.arm.parent = rig; child.arm.matrix_parent_inverse = rig.matrix_world.inverted()
    for o in (coat, roll, pad, *boots): o.parent = rig
    rest = np.array(co, "f"); chest_ = np.exp(-(((rest[:, 0] - 0.02) / 0.20) ** 2 + ((rest[:, 1] - 0.20) / 0.24) ** 2)); small = np.exp(-(((rest[:, 0] - 0.33) / 0.15) ** 2 + ((rest[:, 1] - 0.22) / 0.18) ** 2))
    def breathe(i, n): now = rest.copy(); a = moves.TAU * i / n; now[:, 2] += 0.024 * (0.5 + 0.5 * np.sin(a)) * chest_ + 0.017 * (0.5 + 0.5 * np.sin(a + 2.3)) * small; coat.data.vertices.foreach_set("co", now.ravel()); coat.data.update()
    sheet = kit.Sheet(".build/look/sleeper_try" if preview else "art/people/sleeper", quality=70, relief_quality=60, sharpen=0.28, saturation=0.92, gain=0.95, ceiling=0.78); sheet.anim("idle", rig, 2 if preview else 10, lambda i: breathe(i, 2 if preview else 10), 3, True); sheet.save(); raised(sheet, "sleeper")


def high(o):
    """Keeps the mud of the ground off cloth that lies low."""
    kit.rest(o); v = o.data.attributes["rest"].data; co = np.empty(len(v) * 3, "f"); v.foreach_get("vector", co); co[2::3] += 1.2; v.foreach_set("vector", co)


def raised(sheet, name):
    if name in LIFT: f = Path(f"{sheet.path}.json"); f.write_text(json.dumps({**json.loads(f.read_text()), "lift": LIFT[name]}, separators=(",", ":")))


def make(name, preview=False, only=None):
    if name == "sleeper": return sleeper(preview)
    folder = CAST[name][0]; b, mv = build(name)
    sheet = kit.Sheet(f".build/look/{name}_try" if preview else f"art/{folder}/{name}", quality=64, relief_quality=52, sharpen=0.28, saturation=0.92, ceiling=0.78)
    def show(anim, i, n):
        p = mv.pose(anim, i, n)
        if b.hose: bend_hose(b, p)
        p.show()
    show("idle", 0, 6); probe = kit.shoot(b.everything(), (1,))[0]; lum = kit.srgb(probe["rgb"]) @ np.array([0.3, 0.59, 0.11]); mean = float(np.average(lum, weights=probe["a"])); gain = (0.33 / mean) ** 1.3 * (SHADE if name in HOLD else 0.84); sheet.look = (sheet.look[0], sheet.look[1], float(np.clip(gain, 0.4, CAP.get(name, 1.6))), 1.0); print(name, "mean", round(mean, 3), "gain", round(sheet.look[2], 2), flush=True)
    for anim in only or mv.use:
        n, fps, loop = mv.FRAMES[anim]
        if preview: pick = tuple(range(n)) if "--every" in sys.argv else PREVIEW[anim] if anim != "idle" or n <= 6 else tuple(n * j // 4 for j in range(4)); sheet.anim(anim, b.everything(), len(pick), lambda i: show(anim, pick[i], n), fps, loop)
        else: sheet.anim(anim, b.everything(), n, lambda i: show(anim, i, n), fps, loop, **{**mv.EXTRA.get(anim, {}), **({"metres": moves.ground(b, getattr(mv, anim))} if anim in ("walk", "run") else {})})
    sheet.save(); raised(sheet, name)


if __name__ == "__main__":
    a = kit.args(); preview = "--preview" in a; only = next((x[7:].split(",") for x in a if x.startswith("--only=")), None); names = [x for x in a if not x.startswith("--")] or list(CAST)
    for name in names:
        try: make(name, preview, only)
        except Exception: print("FAILED", name); traceback.print_exc()
        sys.stdout.flush()

"""People who wait in the Choir: `tools/heavy blender -b --factory-startup -P forge/pews.py [-- pew_sitters_1 ...]`.

Rows on the footprint of `pew_chairs`. Bodies and clothes come from forge/people.py, chairs from forge/choir.py.
"""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
import math, random
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import gear, kit, people
from body import Body, Pose, at, turn
from choir import M, bundle, chair, handsets, lamp, quads, skin
from gear import TORSO, Tailor, fabric, fix
from kit import rgb

GRAY = ("#94979b", "#848b94", "#9c9388", "#828b86", "#aaa79e", "#8f8792")


def dress(b, t, G, way, seed):
    """Six ways to have come here with what one had on."""
    coat, legs, extra = (rgb(GRAY[(seed + k) % 6]) for k in (0, 1, 4)); people.tint(b, legs, 0.85, 1.25, 0.35, grime=0.4, dust=0.35, skin="hands"); people.face(b, 0.6, grime=0.3); people.hair(b, 0.35, 1.2)
    if way == "shawl": t.wrap("shawl", fabric("shawl", extra, 0.7, 1.5, coat, dust=0.3, seed=seed), 1.49, 0.98, 0.032, bones=TORSO + ("L UpperArm", "R UpperArm"), front=28, flare=0.10, folds=0.015, waves=8, skirt=False, m=20, slope=lambda a: 0.12 * abs(np.sin(np.radians(a))))
    elif way == "parka": m = fabric("parka", coat, 0.6, 1.2, extra, dust=0.3, seed=seed); t.shell("parka", m, (*TORSO, "L UpperArm", "R UpperArm", "L Forearm", "R Forearm"), 0.028, 0.98, 1.46, 0.8); t.wrap("collar", m, 1.52, 1.40, 0.045, bones=("Neck", "Spine2", "L Clavicle", "R Clavicle"), front=40, folds=0.012, waves=6, skirt=False, m=8)
    elif way == "hood": m = fabric("cloak", coat, 0.6, 1.4, extra, dust=0.3, seed=seed); t.wrap("cloak", m, 1.47, 0.98, 0.030, bones=TORSO + ("L UpperArm", "R UpperArm"), front=34, flare=0.06, folds=0.016, waves=7, skirt=False, m=20, seed=seed, slope=lambda a: 0.10 * abs(np.sin(np.radians(a)))); t.hood("hood", m, 0.028, 70, 1.42, 0.03, seed=seed, brow=50)
    else: m = fabric("jacket", coat, 0.6, 1.1, extra, dust=0.3, seed=seed); t.shell("jacket", m, (*TORSO, "L UpperArm", "R UpperArm", "L Forearm", "R Forearm"), 0.018, 0.97, 1.47, 0.6, cut=lambda x, y, z: not (y < -0.02 and abs(x) < 0.03 + 0.2 * max(0, z - 1.2))); people.scarf(b, t, GRAY[(seed + 3) % 6], 1.475, 0.034)
    y, _, z = people.head_at(b); r = 0.095 if way != "hood" else 0.112; fix(b, gear.headset(G, r, 1.28 if way != "hood" else 1.36), "Head", (y - 0.012, 0, z + 0.075))
    ear = kit.paint("ear", rgb("#6fb6ff"), glow=1.0)
    for s in (-1, 1): fix(b, kit.ball(0.013, (s * (r + 0.026), -0.006, 0.004), mat=ear), "Head", (y - 0.012, 0, z + 0.075))
    fix(b, kit.ball(0.008, (r * 0.45, -0.122, -0.072), mat=ear), "Head", (y - 0.012, 0, z + 0.075))


def seated(b, how, seed):
    """On a chair whose seat is 0.53 m high. `how` says what the hands do."""
    rnd = random.Random(seed); k = b.tall; p = Pose(b); lean, nod = dict(lap=(24, 34), clasp=(38, 26), hold=(22, 40), ear=(20, 22), back=(-6, 48))[how]; p.spin("Pelvis", turn(0, -10 if how != "back" else -16)); p.P = at(-0.01, 0, 0.53 + 0.095 * k); p.bend(pitch=lean + 8, yaw=rnd.uniform(-5, 5), roll=rnd.uniform(-4, 4)); p.look(pitch=nod, yaw=rnd.uniform(-9, 9), roll=rnd.uniform(-7, 7))
    d = rnd.uniform(-0.05, 0.05); p.step("L", at(0.40 + d, 0.13, 0) * k, 8); p.step("R", at(0.36 - d, -0.12, 0) * k, -8); low = 0.53 + 0.155 * k
    if how in ("lap", "back"): p.reach("L", at(0.22, 0.075, low) * 1.0, at(-0.35, 0.9, -0.1)); p.reach("R", at(0.20, -0.065, low + 0.015), at(-0.35, -0.9, -0.1)); [p.spin(f"{s} Hand", turn(20 * o, 24)) for s, o in (("L", -1), ("R", 1))]
    elif how == "clasp": p.reach("L", at(0.40, 0.035, low + 0.02), at(-0.1, 0.9, -0.3)); p.reach("R", at(0.40, -0.035, low + 0.03), at(-0.1, -0.9, -0.3))
    elif how == "hold": p.reach("L", at(0.27, 0.06, low + 0.07), at(-0.3, 0.8, -0.4)); p.reach("R", at(0.27, -0.06, low + 0.07), at(-0.3, -0.8, -0.4))
    else: h = p.place()["Head"]; p.reach("R", h + at(0.05, -0.15, 0.02), at(0.3, -0.9, -0.4)); p.reach("L", at(0.24, 0.08, low), at(-0.3, 0.9, -0.1))
    for s in "LR": p.curl(s, dict(lap=0.35, back=0.4, clasp=0.75, hold=0.55, ear=0.3)[how])
    return p


FOLK = {  # avatar, size, clothes, skin
    "a": ("Female_Adult_14", 0.98, "shawl", "#6b4a38"), "b": ("Male_Adult_04", 1.0, "parka", "#8d6a52"), "c": ("Female_Adult_10", 0.95, "hood", "#8a6650"), "d": ("Male_Adult_03", 1.0, "jacket", "#6f4c39"), "e": ("Male_Adult_16", 1.02, "hood", "#5a3f30"), "f": ("Female_Adult_12", 0.94, "jacket", "#94705a")}

ROWS = {  # a chair is (who, what the hands do) or None. `away` shows their backs.
    "pew_sitters_1": (False, [("a", "lap"), ("b", "clasp"), None, ("c", "hold")]), "pew_sitters_2": (False, [("d", "ear"), ("f", "lap"), ("e", "back"), ("a", "clasp")]),
    "pew_sitters_3": (True, [("e", "lap"), ("c", "clasp"), ("b", "hold"), ("d", "lap")]), "pew_sitters_4": (True, [("f", "clasp"), None, ("a", "hold"), ("b", "lap")])}


def person(who, how, seed):
    """A seated body as plain meshes around the middle of its chair, facing -Y."""
    avatar, tall, way, tone = FOLK[who]; b = Body(avatar, tall=tall); b.hose, b.tone = None, tone
    for n in ("W", "S"): b.bone(n, (0, 0, 0))
    G = gear.mats(); t = Tailor(b); dress(b, t, G, way, "abcdef".index(who))
    if avatar in people.HEELS: t.soles(G["leather"])
    p = seated(b, how, seed); p.show(0); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = []; parts = [o for o in kit.family(b.arm) if o.type == "MESH"]
    for o in parts: me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.transform(o.matrix_world); n = bpy.data.objects.new(who, me); bpy.context.scene.collection.objects.link(n); out.append(n)
    for o in [*parts, b.arm]: bpy.data.objects.remove(o)
    return out, p.place()


def row(name):
    away, seats = ROWS[name]; rnd = random.Random(name); out = []; phone = handsets(rnd); q = random.Random(name + "w")
    for i, s in enumerate(seats):
        x = -1.5 + i + rnd.uniform(-0.05, 0.05); y = rnd.uniform(-0.05, 0.05); yaw = (180 if away else 0) + rnd.uniform(-8, 8) + (0 if s else rnd.choice((-38, 34))); m = Matrix.Translation((x, y, 0)) @ Euler((0, 0, math.radians(yaw))).to_matrix().to_4x4(); mine = chair((0, 0, 0), -90, not s, 0, ("#5a6067", "#625a5b", "#565f5d", "#67615a")[(i + len(name) + ord(name[-1])) % 4])
        if s:
            o, at_ = person(*s, i * 7 + ord(name[-1])); mine += o; hand = at_["L Hand"].lerp(at_["R Hand"], 0.5)
            if s[1] == "hold": z = kit.copy(phone["white" if not away else "dim"]); z.data.transform(Matrix.Translation(hand + Vector((0, -0.075, 0.0))) @ Euler((math.radians(-48), 0, 0)).to_matrix().to_4x4()); mine.append(z)
            elif s[1] in ("lap", "back"): z = kit.copy(phone["broken"]); z.data.transform(Matrix.Translation(at_["R Calf"].lerp(at_["R Thigh"], 0.25) + Vector((0, 0, 0.075))) @ Euler((math.radians(-82), 0, math.radians(20))).to_matrix().to_4x4()); mine.append(z)
        for o in mine: o.data.transform(m)
        out += mine
        side = 0.36 if away else 0.36; out += bundle([(x + 0.12, y + side, 0.95 if s else 0.6), (x + 0.16, y + side + 0.03, 0.4), (x + 0.3, y + side + 0.04, 0.03), (x + 0.7, y + side, 0.02), (x + 1.0, y + side + 0.05, 0.02)], 2, q, 0.02, (0.006, 0.01)) if not away else bundle([(x + 0.12, y - 0.38, 0.92 if s else 0.6), (x + 0.16, y - 0.42, 0.4), (x + 0.3, y - 0.42, 0.03), (x + 0.7, y - 0.38, 0.02), (x + 1.0, y - 0.44, 0.02)], 2, q, 0.02, (0.006, 0.01))
    kit.drop(*phone.values()); slip = skin("ticket_slip", "#b0a894", grime=0.25, vary=0.3); out.append(quads([((rnd.uniform(-1.9, 1.9), rnd.uniform(-0.6, 0.6), 0.006), (0.05 * math.cos(a), 0.05 * math.sin(a), 0), (-0.09 * math.sin(a), 0.09 * math.cos(a), 0.003)) for a in [rnd.uniform(0, 6.28) for _ in range(14)]], slip)); return out


if __name__ == "__main__":
    M.clear(); kit.reset(ao=(0.8, 0.7)); names = kit.args() or list(ROWS); s = kit.Sheet("art/props/choir_sitters" if set(names) >= set(ROWS) else ".build/look/choir_sitters_try", quality=80, relief_quality=80, sharpen=0.28, saturation=0.85, ceiling=0.78)
    for n in names: o = row(n); s.still(n, o); kit.drop(*o); bpy.data.orphans_purge(do_recursive=True); M.clear()
    s.save()

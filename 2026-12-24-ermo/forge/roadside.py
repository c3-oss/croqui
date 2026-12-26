"""The pack `roadside`: `tools/heavy blender -b --factory-startup -P forge/roadside.py -- [sheet or prop ...]`."""
import re, sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
import halfway as h
from halfway import *
from halfway import _at
from homeward import mark
h.PROPS.clear()

C, V, P, T, BB = "roadside_cars", "roadside_heavy", "roadside_poles", "roadside", "roadside_boards"

# ================================================================ cars

def glass(n, r, at, seed=0):
    """Crumbs of a window."""
    return kit.debris(n, r, [flat("#8fa39c", vary=0.3), flat("#5f7470", vary=0.3)], (0.008, 0.024), 0.5, seed, at)

def stain(r, at, seed=0, color="#1c1b19"): return kit.debris(10, r, [flat(color, vary=0.3)], (0.08, 0.26), 0.012, seed, at)

def wheel(at, r=0.31, flat_=False, tilt=0):
    o = tyre_wheel(0, 0, 0, r, 0.2); o = kit.join(o); o.data.transform(Matrix.Translation((at[0], at[1], at[2] + (r * (0.86 if flat_ else 1)))) @ Euler((math.radians(tilt), 0, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, 0.93 if flat_ else 1, 1))); return o

@prop(C)
def car_wreck_1(): return [put("sedan", (0, 0, 0), 90, size=4.45, axis=1, grime=0.45, rust=0.35, moss=0.2), glass(50, 0.5, (1.0, -1.0, 0), 3), stain(0.6, (1.2, 0.2, 0.0), 4)] + weeds(9, (-2.1, -1.0, 2.1, -0.8), 0, 301, (0.2, 0.42))

@prop(C)
def car_wreck_2(): return [put("mini", (0, 0, 0), 90, size=3.75, axis=1, tint="#bab5a6", grime=0.5, rust=0.5, streaks=0.4, fade=0.7), put("sack2", (-1.0, 0.1, 0.72), 40, size=0.8, axis=0, grime=0.5), put("wooden_crate_01", (-0.6, 0.2, 0.7), 12, grime=0.4), put("old_tyre", (-1.35, -0.1, 0.72), 0, 1, (90, 0)), put("old_tyre", (0.4, -1.15, 0), 20, 1, (90, 0))] + weeds(8, (-1.8, -0.95, 1.8, -0.75), 0, 302, (0.2, 0.4))

SUV = {"X_UCR_CARPAINT": ("#566257", dict(rust=0.62, streaks=0.6, dust=0.6, grime=0.6, moss=0.22, wear=0.3)), "X_UCR_GLASS": ("#2b3432", dict(dust=0.6)), "X_UCR_CHROME": ("#6f7170", dict(rust=0.5)), "X_UCR_GREY": ("#5a5852", dict(rust=0.55, dust=0.5, grime=0.5)), "X_UCR_PLASTIC_GREY": ("#4c4b47", dict(dust=0.6, grime=0.4)), "X_UCR_PLASTIC_BLACK": ("#302f2c", dict(dust=0.55)), "X_UCR_TIRES": ("#33322f", dict(dust=0.7, mud=0.4)), "X_UCR_LIGHT": ("#8d8f7a", dict(grime=0.4)), "X_UCR_GLASS_RED": ("#5e1f1b", dict(grime=0.3)), "X_UCR_LEATHER": ("#6a5c46", dict(grime=0.5)), "G_SNOW": ("#6a675d", dict(dust=0.6))}
def repaint(m):
    k = m.name.split(".")[0]; c = SUV.get(k); return flat(c[0], name="suv" + k, **c[1]) if c else None

@prop(C)
def car_wreck_3():
    # The scan shows three cars side by side; the dented one stands between 3.3 and 8.7. Its open door moves the middle.
    pick = lambda o: 3.3 < sum((o.matrix_world @ v.co).x for v in o.data.vertices) / max(1, len(o.data.vertices)) < 8.7 and not re.search("MAN|WHITE", "".join(s.material.name for s in o.material_slots if s.material))
    return [put(model("suv2", keep=pick, swap=repaint), (0, 0.55, -0.06), 0, 1, (1.2, 0), size=4.75, axis=0), glass(40, 0.5, (1.2, -1.1, 0), 5)] + weeds(8, (-2.2, -1.1, 2.2, -0.9), 0, 303, (0.2, 0.42)) + [put("vintage_suitcase", (-0.3, 0.0, 1.78), 20, 0.8), put("cardboard_box_01", (0.6, 0.1, 1.78), 60, 0.9, grime=0.5), kit.cable((-0.9, -0.5, 1.74), (1.0, 0.45, 1.74), -0.07, 0.008, rope())]

@prop(C)
def car_wreck_4():
    k = model("wreck", rot=(0, 0, 0), size=None, grime=0.4, rust=0.45, dust=0.3, tint="#b3afa3"); s = BANK[k]; bpy.context.view_layer.update(); d = s.dimensions
    if not s.get("fit"): kit.place(s, scale=float(4.1 / max(d.x, d.y))); s["fit"] = 1
    return [put(k, (0, 0, 0), 180 - 27), glass(80, 0.7, (1.5, -1.2, 0), 7), stain(0.7, (1.3, -0.6, 0.0), 8), kit.box((0.9, 0.12, 0.05), (1.9, -1.35, 0.0), (0, 8, 24), 0.02, flat("#55564f", grime=0.5)), put("rusted_wheel_rim_01", (-1.2, -1.35, 0), 10, 1, (80, 0))] + weeds(6, (-1.8, -1.0, 0.5, -0.6), 0, 304, (0.2, 0.4))

@prop(C)
def car_wreck_5():
    o = put("covered_car", (0, 0, 0), 90, 1, grime=0.5, moss=0.1, dust=0.25, wet=0.5, fade=0.7); bpy.context.view_layer.update(); back = o.matrix_world.inverted()
    def tied(x):  # a rope that lies on the cover
        hits = [o.ray_cast(back @ Vector((x, -1.1 + 2.2 * i / 40, 3)), back.to_3x3() @ Vector((0, 0, -1))) for i in range(41)]
        return kit.pipe([o.matrix_world @ h[1] + Vector((0, 0, 0.012)) for h in hits if h[0]], 0.013, rope())
    return [o, tied(-0.7), tied(1.0), kit.box((0.3, 0.16, 0.14), (0.1, -1.05, 0), (0, 0, 15), 0.02, conc2())] + weeds(12, (-2.2, -1.05, 2.2, -0.9), 0, 305, (0.2, 0.45))

@prop(C)
def car_wreck_6():
    k = model("wreck2", grime=0.5, rust=0.5, streaks=0.4, dust=0.35, fade=0.6, tint="#a8b0a8"); s = BANK[k]; bpy.context.view_layer.update(); d = s.dimensions
    if not s.get("fit"): kit.place(s, scale=float(4.4 / max(d.x, d.y))); s["fit"] = 1
    return [put(k, (0, 0, -0.03), 0), kit.cyl(0.075, 0.02, (2.15, -0.6, 0.6), (0, 90, 0), mat=bulb("#ffe2b0")), glass(50, 0.6, (0.4, -1.3, 0), 9), put("vintage_suitcase", (-0.9, -1.4, 0), 25, 0.75), kit.box((0.35, 0.25, 0.05), (-0.4, -1.45, 0), (0, 0, 40), 0.02, cloth("#8a3f33"))] + weeds(6, (-2.1, -1.0, 2.1, -0.85), 0, 306, (0.2, 0.4))

def burnt(i):
    k = f"burnt{i}"
    if k not in BANK:
        o = kit.load(scan("burnt"), join=False); o.sort(key=lambda x: x.name); keep = o.pop(i); kit.drop(*o); bpy.context.view_layer.update(); d = keep.dimensions
        kit.place(keep, rot=(0, 0, 90 if d.y > d.x else 0), scale=float(4.35 / max(d.x, d.y))); kit.weather(keep, rust=0.35, soot=0.4, ash=0.2, fade=0.8); BANK[k] = keep
        for m in {s.material for s in keep.material_slots if s.material}: recolor(m, "#aaa196")
    return k

@prop(C)
def car_burnt_1(): return [put(burnt(0), (0, 0, 0), 0), kit.debris(60, 1.9, [flat("#23211f", ash=0.4), flat("#3a3632", ash=0.5)], (0.02, 0.09), 0.4, 5), glass(40, 0.9, (0.4, -1.1, 0), 11)]

@prop(C)
def car_burnt_2():
    ember = [flat("#ff6a1c", glow=1.0), flat("#ffb347", glow=1.0), flat("#24150e")]
    return [put(burnt(1), (0, 0, 0), 180), kit.debris(50, 1.9, [flat("#23211f", ash=0.4), flat("#3a3632", ash=0.5)], (0.02, 0.09), 0.4, 6), kit.debris(46, 0.42, ember, (0.03, 0.08), 0.7, 8, (1.25, -0.1, 0.55)), kit.debris(24, 0.3, ember, (0.02, 0.05), 0.6, 9, (-0.4, 0.0, 0.42)), kit.debris(16, 0.3, ember, (0.015, 0.04), 0.5, 10, (1.5, -1.05, 0))]

# ================================================================ heavy

@prop(V)
def bus_wreck():
    o = [put("bus", (0.5, 0, -0.14), 90, 1, (0, 1.4), size=11.0, axis=1, fade=0.3, tint="#b3a98c", rust=0.45, streaks=0.6, grime=0.55, dust=0.3)]
    o += [rubble(30, 1.6, (2.5, -1.5, 0), seed=311), glass(120, 1.6, (-1.5, -1.7, 0), 12), put("vintage_suitcase", (-2.6, -1.75, 0), 20, 0.85), put("suitcases", (-1.9, -1.8, 0), -15, size=0.8, axis=2, grime=0.4), put("cardboard_box_01", (0.4, -1.75, 0), 40, 1, grime=0.5), put("vintage_suitcase", (1.0, 0.2, 2.9), 70, 0.9), put("old_tyre", (-3.0, 0.1, 3.0), 0, 1, (90, 0))]
    o += [tarp([(-4.8, 1.15, 3.1), (-2.2, 1.2, 3.1), (-2.3, -1.3, 3.06), (-4.7, -1.3, 3.06)], 0.01, 0.06, seed=4, mat=cloth("#4f6a4e")), hang(2.42, 1.16, (-3.5, -1.34, 3.05), cloth("#4f6a4e"), 6, 0.07, torn=0.7, n=40), text("NOT IN SERVICE", 0.5, (1.5, -1.38, 1.62), (90, 1.4, 0), flat("#c9c3ae", grime=0.3), "CoveredByYourGrace", bold=0.008)]
    return o + weeds(24, (-4.7, -1.55, 4.7, -1.25), 0, 312, (0.25, 0.55))

@prop(V)
def truck_wreck():
    k = model("truck", grime=0.45, rust=0.4, streaks=0.4, fade=0.45, tint="#b5b1a5")
    s = BANK[k]; bpy.context.view_layer.update(); d = s.dimensions
    if not s.get("fit"): kit.place(s, rot=(0, 0, 90), scale=float(6.0 / max(d.x, d.y))); s["fit"] = 1
    return [put(k, (0, 0, -0.05), 0, 1, (0.8, 0))] + weeds(18, (-3.0, -1.5, 3.0, -1.25), 0, 313, (0.25, 0.5)) + [glass(60, 0.8, (2.4, -1.6, 0), 14), rubble(20, 1.2, (-2.5, -1.5, 0), seed=314, size=(0.02, 0.08))]

@prop(V)
def van_wreck():
    k = model("multicab", grime=0.5, rust=0.45, streaks=0.4, fade=0.65, tint="#b8b4a6"); s = BANK[k]; bpy.context.view_layer.update(); d = s.dimensions
    if not s.get("fit"): kit.place(s, rot=(0, 0, 90), scale=float(5.4 / max(d.x, d.y))); s["fit"] = 1
    return [put(k, (0, 0, -0.04), 0), put("plastic_crate_02", (-2.0, -1.35, 0), 30, 1, grime=0.5), put("cardboard_box_01", (-1.4, -1.4, 0), 10, 1, grime=0.5), glass(40, 0.7, (1.4, -1.3, 0), 15)] + weeds(14, (-2.6, -1.25, 2.6, -1.0), 0, 315, (0.2, 0.45))

@prop(V)
def trailer():
    # A freight box that has settled on its nose. Its back doors are open.
    m = coat("#8c8d80", rust=0.35, streaks=0.6, fade=0.9); m2 = coat("#a07a34", rust=0.4, streaks=0.5); f = coat("#4a4d4a", rust=0.6); o = []; l, w, b, t = 10.0, 2.46, 1.05, 2.45
    o += [panel(l, t, (0, -w / 2, b), 0, m, pitch=0.42, depth=0.018), panel(l, t, (0, w / 2 - 0.03, b), 0, m, pitch=0.42, depth=0.018), kit.box((l, w, 0.12), (0, 0, b - 0.1), bevel=0.02, mat=f), panel(w, t, (l / 2, 0, b), 90, m, pitch=0.42, depth=0.018)]
    r = kit.grid(lambda u, v: ((u - 0.5) * l, (v - 0.5) * w, b + t + 0.02 - 0.09 * max(0, kit.noise3(u * 5, v * 2, 3)) * 2 * math.sin(math.pi * v)), 60, 12, 0.02, coat("#77796f", rust=0.4, moss=0.08, dust=0.3, streaks=0.3)); o.append(r)
    o += [kit.box((l, 0.05, 0.14), (0, y, z), bevel=0.01, mat=f) for y in (-w / 2, w / 2) for z in (b, b + t - 0.12)] + [kit.box((0.07, 0.07, t), (x, y, b), mat=f) for x in (-l / 2, l / 2) for y in (-w / 2, w / 2)]
    o += [kit.box((l * 0.94, 0.03, 0.3), (0, -w / 2 - 0.012, b + 1.94), bevel=0, mat=m2), mark(1.15, (-4.05, -w / 2 - 0.035, b + 1.15), (90, 0, 0), flat("#a9692a", name="amber", wear=0.8, grime=0.55, rust=0.3, streaks=0.5, fade=0.85)), text("HOMEWARD", 0.86, (0.35, -w / 2 - 0.035, b + 1.12), mat=flat("#33302b", grime=0.3, rust=0.25), font="SairaStencilOne-Regular"), text("NEVER LATE", 0.26, (3.3, -w / 2 - 0.04, b + 2.09), mat=flat("#2e2c26", grime=0.4), font="BarlowCondensed-SemiBold"), text("0410", 0.3, (l / 2 + 0.03, 0.6, b + 2.1), (90, 0, 90), flat("#3a3a36", grime=0.4))]
    for x in (-3.9, -2.75): o += [w_ for y in (-0.98, 0.98) for w_ in tyre_wheel(x, y, 0.48, 0.48, 0.42)] + [rod((x, -1.0, 0.48), (x, 1.0, 0.48), 0.06, f)]
    o += [kit.box((3.2, 0.12, 0.3), (-3.2, y, 0.65), bevel=0.01, mat=f) for y in (-0.5, 0.5)] + [kit.box((l - 0.4, 0.12, 0.2), (0, y, b - 0.28), bevel=0.01, mat=f) for y in (-0.5, 0.5)] + [beam((2.6, y, 0.95), (2.6, y, 0.05), 0.12, mat=f) for y in (-0.8, 0.8)] + [kit.box((0.3, 0.3, 0.05), (2.6, y, 0), mat=f) for y in (-0.8, 0.8)] + [kit.box((1.8, 0.05, 0.5), (0.2, -1.1, 0.42), bevel=0.02, mat=f)]
    door_ = lambda: kit.join([kit.box((w / 2 - 0.03, 0.05, t - 0.05), (w / 4, 0, 0), bevel=0.01, mat=m), *[kit.box((0.05, 0.03, t - 0.1), (0.3 + 0.5 * i, -0.04, 0.02), bevel=0.004, mat=f) for i in range(2)]])
    o += [_at(door_(), (-l / 2, -w / 2, b), 180 + 38), _at(door_(), (-l / 2, w / 2, b), 180 - 28)]
    o += [put("cardboard_box_01", (-5.5, -1.35, 0), 30, 1, grime=0.5), put("cardboard_box_01", (-4.9, -1.75, 0), -20, 0.9), put("pallet", (-1.4, -1.65, 0), 80, 1, size=1.2, axis=1, grime=0.5), put("cardboard_box_01", (-1.4, -1.65, 0.15), 10, 1), put("cardboard_box_01", (4.0, 0.2, b + t), 10, 1.0)]
    return o + weeds(26, (-4.9, -1.45, 4.9, -1.15), 0, 317, (0.25, 0.55))

# ================================================================ poles

def lamp_post(bend=0.0, seed=0, h_=6.35, reach=1.6, mat=None):
    m = mat or coat("#5f665f", rust=0.5); o = [kit.cyl(0.10, 1.15, (0, 0, 0.02), seg=10, mat=m), kit.box((0.36, 0.36, 0.05), (0, 0, 0), mat=iron()), kit.box((0.1, 0.02, 0.34), (0, -0.1, 0.4), bevel=0.005, mat=iron())] + [kit.cyl(0.015, 0.06, (x, y, 0.04), seg=8, mat=iron()) for x in (-0.13, 0.13) for y in (-0.13, 0.13)]
    pts = [(bend * (z / 6) ** 2, 0, z) for z in (1.0, 2.5, 4.0, 5.4)]; k = pts[-1][0]; o.append(kit.pipe(pts + [(k + 0.10 + bend * 0.2, 0, h_ - 0.35), (k + 0.5, 0, h_ + 0.02), (k + reach, 0, h_ + 0.12)], 0.055, m)); return o, (k + reach, 0, h_ + 0.08)

def cobra(at, tilt=0, light=None):
    m = coat("#6d7169", rust=0.4); o = [kit.ball(0.2, squash=(1.9, 0.75, 0.42), mat=m), kit.ball(0.15, (0.05, 0, -0.055), (1.6, 0.72, 0.42), bulb(light) if light else flat("#4a4d46", grime=0.6))]
    o = kit.join(o); o.data.transform(Matrix.Translation(at) @ Euler((0, math.radians(tilt), 0)).to_matrix().to_4x4()); return o

@prop(P)
def street_lamp_1():
    o, e = lamp_post(); return o + [cobra((e[0] + 0.12, 0, e[2] - 0.02), -4, "#ffd9a8"), paper(0.24, 0.32, (0, -0.105, 1.55), seed=321, lines=4), kit.pipe([(0.06, -0.05, 0.6), (0.12, -0.1, 0.3), (0.3, -0.25, 0.02), (0.5, -0.2, 0.015)], 0.012, rubber())] + weeds(5, (-0.3, -0.3, 0.3, 0.1), 0, 322, (0.2, 0.4))

@prop(P)
def street_lamp_2(light=None):
    o, e = lamp_post(0.75, 2, 6.0, 1.3, coat("#5a625e", rust=0.6)); return o + [cobra((e[0] + 0.1, 0, e[2] - 0.1), 22, light), hang(0.5, 0.9, (e[0] - 0.7, -0.02, e[2] - 0.0), cloth("#8a3f33"), 3, 0.08, torn=0.8, n=12), rubble(16, 0.5, seed=323, size=(0.02, 0.07))] + weeds(6, (-0.35, -0.35, 0.35, 0.15), 0, 324, (0.2, 0.45))

@prop(P)
def street_lamp_2_lit(): return street_lamp_2("#ffd9a8") + [kit.ball(0.17, (2.0, 0, 5.85), (1.5, 0.85, 0.75), bulb("#ffd9a8"))]

@prop(P)
def street_lamp_3():
    m = coat("#5f665f", rust=0.6); o = [kit.cyl(0.10, 1.15, (0, 0, 0.02), seg=10, mat=m), kit.box((0.36, 0.36, 0.05), mat=iron()), kit.pipe([(0, 0, 1.0), (0.02, 0, 2.6), (0.08, 0, 4.1)], 0.055, m), kit.pipe([(0.08, 0, 4.1), (0.35, 0, 4.42), (0.75, 0, 4.3), (0.9, 0, 3.95)], 0.05, m), kit.pipe([(0.9, 0, 3.95), (0.92, 0.0, 3.8), (0.9, 0, 3.62)], 0.012, rubber()), kit.pipe([(0.95, 0, 3.95), (1.0, 0.05, 3.5), (0.96, 0.1, 3.1)], 0.01, rubber())]
    return o + [cobra((0.9, 0, 3.5), 78), sign("HALFWAY >", 0.95, 0.26, (0.02, -0.08, 2.2), "#5a4a35", size=0.18, font="CoveredByYourGrace"), glass(30, 0.4, (0.9, -0.1, 0), 21)] + weeds(6, (-0.35, -0.35, 0.35, 0.15), 0, 325, (0.2, 0.45))

@prop(P)
def traffic_light():
    m = coat("#4a4f49", rust=0.45); o = [kit.cyl(0.13, 0.9, (0, 0, 0), seg=12, mat=m), kit.box((0.4, 0.4, 0.06), mat=conc2()), kit.pipe([(0, 0, 0.8), (0, 0, 5.6)], 0.075, m, False), kit.pipe([(0, 0, 5.15), (0.5, 0, 5.42), (3.2, 0, 5.5)], 0.05, m), kit.pipe([(0, 0, 5.6), (1.6, 0, 5.48)], 0.012, steel(), False), kit.box((0.34, 0.24, 0.62), (0, -0.2, 0.95), bevel=0.02, mat=coat("#6d7168"))]
    def head(x, y, z, on):
        o = [kit.box((0.36, 0.22, 1.0), (x, y, z), bevel=0.03, mat=coat("#8a7430", rust=0.35)), kit.box((0.56, 0.02, 1.2), (x, y + 0.07, z - 0.1), bevel=0.01, mat=flat("#262724", grime=0.4))]
        for i, c in enumerate(("#3b7a55", "#ffa52a", "#8a2a20")):
            zz = z + 0.18 + 0.32 * i; o += [kit.cyl(0.115, 0.012, (x, y - 0.11, zz), (90, 0, 0), mat=bulb(c) if i == on else flat({0: "#22362b", 1: "#4a3a1c", 2: "#3f1d18"}[i], grime=0.3)), kit.grid(lambda u, v: (x + 0.13 * math.cos(math.pi * u), y - 0.11 - 0.18 * v, zz + 0.13 * math.sin(math.pi * u)), 12, 2, 0.006, flat("#262724"))]
        return o
    return o + head(3.0, -0.12, 4.42, 1) + head(1.35, -0.12, 4.38, None) + head(0.0, -0.22, 2.7, 1) + [paper(0.2, 0.3, (0, -0.135, 1.75), seed=326, lines=3)] + weeds(5, (-0.35, -0.35, 0.35, 0.15), 0, 327, (0.2, 0.4))

def plate(shape, w, h_, at, color, lean=(0, 0, 0), **dirt):
    """A sign plate that looks to -y."""
    n = {"oct": 8, "round": 28}.get(shape)
    pts = [(w / 2 * math.cos(math.pi / n + 2 * math.pi * i / n), w / 2 * math.sin(math.pi / n + 2 * math.pi * i / n)) for i in range(n)] if n else [(-w / 2, -h_ / 2), (w / 2, -h_ / 2), (w / 2, h_ / 2), (-w / 2, h_ / 2)]
    o = kit.prism(pts, 0.012, (0, 0.006, 0), (90, 0, 0), 0.003, flat(color, **{**dict(rust=0.4, streaks=0.4, grime=0.4, wear=0.4), **dirt})); return o

def face(parts_, at, lean=(0, 0, 0)):
    o = kit.join(parts_); o.data.transform(Matrix.Translation(at) @ Euler([math.radians(a) for a in lean]).to_matrix().to_4x4()); return o

W_ = lambda: flat("#c4c2b2", name="refl", grime=0.35, rust=0.25)

@prop(P)
def road_sign_1():
    o = [kit.pipe([(0, 0.03, 0), (0, 0.03, 2.95)], 0.032, steel(), False), face([plate("sq", 0.72, 0.72, None, "#c0bda9"), kit.prism([(-0.26, 0.24), (0, 0.3), (0.26, 0.24), (0.3, 0.02), (0.2, -0.2), (0, -0.32), (-0.2, -0.2), (-0.3, 0.02)], 0.004, (0, -0.007, 0), (90, 0, 0), 0, flat("#2c2d2c", grime=0.3)), text("41", 0.4, (0, -0.013, -0.01), mat=W_(), font="Overpass", bold=0.006)], (0, 0, 2.5), (0, 3, 0))]
    o += [face([plate("sq", 0.72, 0.36, None, "#2f5a48"), kit.prism([(-0.26, -0.035), (0.06, -0.035), (0.06, -0.12), (0.28, 0), (0.06, 0.12), (0.06, 0.035), (-0.26, 0.035)], 0.004, (0, -0.007, 0), (90, 0, 0), 0, W_())], (0, 0, 1.92), (0, 3, 0))]
    return o + weeds(6, (-0.3, -0.3, 0.3, 0.2), 0, 331, (0.25, 0.5)) + [kit.cyl(0.12, 0.05, (0, 0.03, 0), mat=conc2())]

@prop(P)
def road_sign_2():
    o = [kit.box((0.1, 0.1, 3.3), (x, 0.06, 0), mat=steel()) for x in (-1, 1)]; g = "#2f5a48"; w = W_()
    rows = (("HALFWAY", "2"), ("LOW WATER", "9"), ("TETHER", "31")); b = [plate("sq", 2.7, 1.5, None, g), *[kit.box((2.58, 0.004, 0.03), (0, -0.008, z), bevel=0, mat=w) for z in (-0.7, 0.67)], *[kit.box((0.03, 0.004, 1.4), (x, -0.008, -0.7), bevel=0, mat=w) for x in (-1.28, 1.28)]]
    for i, (a, n) in enumerate(rows): b += [text(a, 0.32, (-1.15, -0.01, 0.42 - 0.43 * i), mat=w, font="Overpass", bold=0.006, align="LEFT"), text(n, 0.32, (1.12, -0.01, 0.42 - 0.43 * i), mat=w, font="Overpass", bold=0.006, align="RIGHT")]
    b += [kit.box((1.5, 0.004, 0.05), (-0.35, -0.014, -0.46), (0, -4, 0), 0, flat("#8a3f33", grime=0.3)), text("SHUT", 0.3, (0.52, -0.016, -0.42), (90, 6, 0), flat("#8a3f33", grime=0.3), "CoveredByYourGrace")]
    return o + [face(b, (0, 0, 2.45), (0, -1.6, 0))] + weeds(8, (-1.3, -0.3, -0.7, 0.2), 0, 332, (0.25, 0.5)) + weeds(8, (0.7, -0.3, 1.3, 0.2), 0, 333, (0.25, 0.5))

@prop(P)
def road_sign_3():
    o = [kit.pipe([(0, 0.03, 0), (0.02, 0.03, 1.2), (0.09, 0.03, 2.65)], 0.032, steel()), face([plate("oct", 0.86, 0, None, "#b9b5a6"), kit.prism([(0.41 * math.cos(math.pi / 8 + math.pi / 4 * i), 0.41 * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)], 0.003, (0, -0.007, 0), (90, 0, 0), 0, flat("#7e2a22", rust=0.45, grime=0.4, fade=0.85)), text("STOP", 0.27, (0, -0.012, 0.02), mat=W_(), font="Overpass", bold=0.006), text("NO LAMPS", 0.17, (0, -0.014, -0.2), (90, -4, 0), flat("#c9b45a", grime=0.2), "CoveredByYourGrace")], (0.07, 0, 2.25), (0, 5, -6))]
    return o + [kit.box((0.02, 0.01, 0.02), (0.2, -0.03, 2.4), mat=iron())] + weeds(7, (-0.3, -0.3, 0.3, 0.2), 0, 334, (0.25, 0.5))

@prop(P)
def road_sign_4():
    o = [kit.pipe([(0, 0.03, 0), (0.0, 0.03, 0.7), (0.12, 0.03, 1.2), (0.55, 0.05, 1.95)], 0.032, steel()), face([plate("sq", 0.8, 0.8, None, "#a88a2c"), kit.prism([(-0.34, -0.34), (0.34, -0.34), (0.34, 0.34), (-0.34, 0.34)], 0.002, (0, -0.007, 0), (90, 0, 0), 0, flat("#b3932f", grime=0.4, rust=0.35)), *[kit.box((0.05, 0.003, 0.5), (x, -0.011, -0.25), (0, 45, 0), 0, flat("#262724")) for x in (0,)]], (0.5, -0.0, 1.85), (0, 45 + 28, 0)), text("UNLIT WALK HERE", 0.12, (0.5, -0.02, 1.88), (90, 28, 0), flat("#262724"), "BarlowCondensed-SemiBold")]
    return o + weeds(7, (-0.3, -0.3, 0.3, 0.2), 0, 335, (0.25, 0.5)) + [rubble(8, 0.3, seed=336, size=(0.02, 0.05))]

@prop(P)
def phone_booth():
    o = [put("booth", (0, 0, 0), 0, size=2.3, grime=0.45, rust=0.25, moss=0.15, fade=0.8), kit.box((0.7, 0.05, 0.13), (0, -0.44, 2.1), bevel=0.01, mat=flat("#d8f0e4", glow=0.7)), text("PHONE", 0.1, (0, -0.47, 2.165), mat=flat("#1f2a26")), glass(40, 0.4, (0.2, -0.6, 0), 31), paper(0.2, 0.28, (0.1, -0.475, 1.25), seed=337, lines=4), put("cardboard_box_01", (0.65, -0.45, 0), 20, 0.7, grime=0.5)]
    return o + weeds(8, (-0.6, -0.6, 0.6, -0.42), 0, 338, (0.2, 0.4))

@prop(P)
def speaker_pole(): return [put("horns", (0, 0, 0), 20, size=5.3, grime=0.35, rust=0.3), kit.box((0.3, 0.18, 0.42), (0, -0.16, 1.2), bevel=0.012, mat=coat("#6d7168")), kit.pipe([(0.05, -0.12, 1.6), (0.08, -0.09, 3), (0.05, -0.08, 4.4)], 0.014, rubber()), paper(0.22, 0.3, (0, -0.255, 1.36), seed=339, head="04:10", lines=3)] + weeds(6, (-0.3, -0.3, 0.3, 0.2), 0, 340, (0.25, 0.5))

@prop(P)
def power_pole_1():
    w = tex("polewood", "bark_brown_02", 0.8, (0.62, 0.56, 0.5), 0.4, fade=0.5, grime=0.5); o = [kit.cyl(0.15, 8.2, r2=0.11, seg=14, mat=w)]
    for z, l in ((7.6, 2.3), (6.9, 1.9)): o += [beam((-l / 2, -0.12, z), (l / 2, -0.12, z), 0.1, 0.12, wood()), rod((-0.4, -0.14, z - 0.05), (0, -0.1, z - 0.5), 0.014), rod((0.4, -0.14, z - 0.05), (0, -0.1, z - 0.5), 0.014)] + [kit.lathe([(0.02, 0), (0.045, 0.02), (0.03, 0.05), (0.05, 0.07), (0.03, 0.1), (0.035, 0.13), (0, 0.14)], (-l / 2 + 0.12 + (l - 0.24) * i / 3, -0.12, z), seg=14, mat=flat("#7d8a86", grime=0.3)) for i in range(4)]
    o += [kit.cyl(0.24, 0.72, (0.36, -0.14, 5.55), mat=coat("#6d7168", streaks=0.6)), kit.cyl(0.25, 0.03, (0.36, -0.14, 6.27), mat=coat("#6d7168")), *[kit.cyl(0.03, 0.16, (0.28 + 0.16 * i, -0.14, 6.3), mat=flat("#6b3b22")) for i in range(2)], kit.box((0.5, 0.06, 0.1), (0.15, -0.1, 5.9), mat=iron())]
    for i in range(4): x = -1.03 + 2.06 * i / 3; o += [kit.pipe([(x, -0.12, 7.73), (x * 0.9, -0.4, 7.2 - 0.1 * i), (0.36, -0.2, 6.42)], 0.01, rubber())] if i in (1, 2) else [kit.pipe([(x, -0.12, 7.73), (x * 1.15, -0.5, 6.9), (x * 1.1, -0.45, 5.9 - 0.5 * i)], 0.011, rubber())]
    o += [kit.pipe([(0.1, -0.12, 5.6), (0.13, -0.13, 3), (0.13, -0.14, 0.1)], 0.02, steel()), *[rod((-0.02 + s * 0.13, -0.08, 2.4 + 0.4 * i), (s * 0.3, -0.12, 2.4 + 0.4 * i), 0.012) for i in range(8) for s in ((1,) if i % 2 else (-1,))], face([plate("sq", 0.22, 0.3, None, "#a88a2c"), text("41-K", 0.09, (0, -0.012, 0), mat=flat("#262724"))], (0, -0.16, 1.9))]
    return o + weeds(8, (-0.4, -0.4, 0.4, 0.2), 0, 341, (0.25, 0.55))

@prop(P)
def power_pole_2():
    # Without the scan's disc of earth and its three wires that end in the air; the foot stands in the middle.
    t = BANK[model("pole", keep=lambda o: o.name not in ("Object_27", "Object_49", "Object_51", "Object_53"), grime=0.35, fade=0.8)]; low = extent(t)[0][2]; o = put("pole", (0, 0, 0), 30, size=7.4)
    foot = [v.co for v in t.data.vertices if v.co.z < low + 0.3]; foot = o.rotation_euler.to_matrix() @ (sum(foot, Vector()) / len(foot) * o.scale.x); o.location = (-foot.x, -foot.y, 0)
    return [o, rubble(26, 0.7, seed=342, size=(0.02, 0.08)), kit.pipe([(0.9, -0.4, 0.05), (0.5, -0.8, 0.02), (-0.4, -0.6, 0.02), (-0.9, -1.0, 0.02)], 0.012, rubber())] + weeds(6, (-0.4, -0.4, 0.4, 0.2), 0, 343, (0.25, 0.5))

@prop("roadside_pylon")
def pylon():
    m = coat("#6f7672", rust=0.45, streaks=0.4, fade=0.8); o = []; lv = [(0, 1.65), (2.6, 1.32), (4.9, 1.05), (6.9, 0.82), (8.6, 0.63), (10.0, 0.5), (11.3, 0.42), (12.6, 0.36), (13.9, 0.3), (15.2, 0.22)]
    c = lambda i, j: (lv[i][1] * (1, 1, -1, -1)[j], lv[i][1] * (1, -1, -1, 1)[j], lv[i][0])
    ang = lambda a, b, w=0.09: beam(a, b, w, w, m, 0.004)
    for j in range(4):
        o.append(kit.box((0.62, 0.62, 0.3), (c(0, j)[0], c(0, j)[1], 0), bevel=0.05, mat=conc2()))
        for i in range(len(lv) - 1):
            k = (j + 1) % 4; o += [ang(c(i, j), c(i + 1, j), 0.12 if i < 4 else 0.09), ang(c(i, j), c(i + 1, k), 0.045), ang(c(i, k), c(i + 1, j), 0.045), ang(c(i + 1, j), c(i + 1, k), 0.05)]
            if i < 3: mid = (Vector(c(i, j)) + Vector(c(i + 1, k))) / 2; o.append(ang((Vector(c(i, j)) + Vector(c(i + 1, j))) / 2, mid, 0.035))
    for z, l in ((10.0, 3.2), (12.6, 2.7), (15.0, 1.9)):
        for s in (-1, 1):
            tip = Vector((s * l, 0, z + 0.05)); w = 0.45 - (z - 10) * 0.05
            for y in (-w, w): o += [ang((s * w, y, z), tip, 0.06), ang((s * w * 0.85, y, z + 0.75), tip, 0.05)]
            for t in (0.35, 0.65): a = [Vector((s * w, y, z)).lerp(tip, t) for y in (-w, w)]; b = [Vector((s * w * 0.85, y, z + 0.75)).lerp(tip, t) for y in (-w, w)]; o += [ang(a[0], a[1], 0.03), ang(a[0], b[0], 0.03), ang(a[1], b[1], 0.03)]
            for i in range(7): o.append(kit.lathe([(0.02, 0), (0.085, 0.015), (0.02, 0.05)], (tip.x, 0, z - 0.12 - 0.1 * i), seg=12, mat=flat("#7d8a86", grime=0.3)))
            if s > 0 or z > 11: o.append(kit.pipe([(tip.x, 0, z - 0.8), (tip.x + 0.15 * s, -0.3, z - 2.6), (tip.x + 0.05 * s, -0.4, z - 4.2 - 0.6 * (z % 3))], 0.014, rubber()))
    o += [kit.cyl(0.02, 0.9, (0, 0, 15.2), mat=m), kit.ball(0.09, (0, 0, 16.2), (1, 1, 1.3), bulb("#ff3b28")), face([plate("sq", 0.5, 0.36, None, "#a88a2c"), text("DANGER", 0.11, (0, -0.012, 0.06), mat=flat("#262724")), text("41-7", 0.11, (0, -0.012, -0.08), mat=flat("#262724"))], (0, -1.36, 2.6))]
    o += [rod((1.5 - 1.15 * (z / 9.0) * 0.95, 1.5 - 1.05 * (z / 9.0) - 0.1, z), (1.5 - 1.15 * (z / 9.0) * 0.95 + 0.25, 1.5 - 1.05 * (z / 9.0) - 0.1, z), 0.012) for z in [2.6 + 0.4 * i for i in range(14)]]
    return o + [hang(0.7, 1.6, (-0.75, -0.72, 6.9), cloth("#a19c8e"), 5, 0.12, torn=0.9, n=16)] + weeds(26, (-2.1, -2.1, 2.1, -1.4), 0, 345, (0.25, 0.6)) + weeds(14, (1.2, -1.6, 2.1, 2.0), 0, 346, (0.25, 0.6))

# ================================================================ boards

def board_frame(seed):
    m = coat("#5f5a50", rust=0.6); o = []
    for x in (-2.6, 2.6): o += [kit.box((0.26, 0.26, 6.2), (x, 0.18, 0), bevel=0.01, mat=m), kit.box((0.6, 0.8, 0.3), (x, 0.1, 0), bevel=0.04, mat=conc2()), beam((x, 1.3, 0.1), (x, 0.25, 3.6), 0.14, mat=m)]
    o += [beam((-3.6, 0.05, z), (3.6, 0.05, z), 0.12, mat=m) for z in (2.75, 4.3, 5.9)] + [planks(7.2, 0.6, (0, -0.42, 2.42), wood(), 3, 0.04, seed=seed, miss=0.0)] + [beam((x, 0.0, 2.35), (x, -0.75, 2.42), 0.06, mat=m) for x in (-3.2, -1.1, 1.1, 3.2)] + [rod((-3.5, -0.72, 3.3), (3.5, -0.72, 3.3), 0.015, m)] + [rod((x, -0.72, 2.42), (x, -0.72, 3.3), 0.015, m) for x in (-3.5, -1.2, 1.2, 3.5)]
    return o + [rod((2.8, -0.1, 0.3), (2.8, -0.1, 2.5), 0.018, m), rod((3.15, -0.1, 0.3), (3.15, -0.1, 2.5), 0.018, m)] + [rod((2.8, -0.1, 0.45 + 0.3 * i), (3.15, -0.1, 0.45 + 0.3 * i), 0.013, m) for i in range(7)]

def sheets_of_paper(colors, seed, gone=(), w=7.0, h_=3.3, nx=5, ny=2):
    """The face of a billboard in pasted sheets, some of them peeling."""
    o = []
    for i in range(nx):
        for j in range(ny):
            if (i, j) in gone: continue
            a, b = w / nx, h_ / ny; peel = 1.0 if kit.noise3(i * 3.1 + seed, j * 2.3) > 0.18 else 0.12
            fn = lambda u, v: (-w / 2 + a * (i + u), -0.022 - 0.30 * peel * max(0, u + (1 - v) - 1.45) - 0.008 * kit.noise3((i + u) * 4, (j + v) * 4, seed), 2.72 + b * (j + v))
            o.append(kit.grid(fn, 18, 18, 0.004, flat(colors(i, j), name=colors(i, j) + "sheet", grime=0.4, streaks=0.35, wet=0.6, fade=0.85)))
    return o

@prop(BB)
def billboard_1():
    o = board_frame(351) + [planks(7.1, 3.4, (0, 0.03, 4.4), ply(), 5, 0.02, seed=352, rot=(90, 0, 0))] + sheets_of_paper(lambda i, j: "#6f8d8c" if j else "#5f7c7c", 5, gone=((4, 0),))
    k = flat("#ddd8c6", name="ad", grime=0.35, wet=0.5); o += [text("SLEEP NOW.", 0.92, (-0.35, -0.05, 5.2), mat=k, font="BarlowCondensed-SemiBold"), text("WORK LATER.", 0.92, (-0.35, -0.05, 4.4), mat=k, font="BarlowCondensed-SemiBold"), text("DEFERRAL", 0.44, (-1.9, -0.05, 3.3), mat=flat("#d9b45a", grime=0.3, wet=0.4), font="BigShouldersStencilDisplay"), text("we will call you", 0.27, (0.55, -0.05, 3.28), mat=k, font="BarlowCondensed-Medium"), kit.box((4.6, 0.004, 0.03), (-0.75, -0.045, 3.68), bevel=0, mat=k)]
    for x in (-1.8, 0.2, 2.2): o += [rod((x, -0.7, 2.45), (x, -1.0, 2.75), 0.02), _tilt(kit.join([kit.box((0.4, 0.16, 0.1), mat=iron()), kit.box((0.34, 0.12, 0.012), (0, 0, 0.1), bevel=0, mat=bulb("#dfeaf2") if x < -1 else flat("#4a4d46", grime=0.6))]), (x, -1.0, 2.78), -38)]
    return o + weeds(16, (-3.2, -0.4, -2.0, 0.6), 0, 353, (0.3, 0.6)) + weeds(16, (2.0, -0.4, 3.3, 0.6), 0, 354, (0.3, 0.6)) + [rubble(20, 1.0, (0.8, -0.4, 0), seed=355, size=(0.02, 0.08))]

def _tilt(o, at, a): o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(a), 4, "X")); return o

@prop(BB)
def billboard_2():
    o = board_frame(361) + [planks(7.1, 3.4, (0, 0.03, 4.4), ply(), 5, 0.02, seed=362, miss=0.0, rot=(90, 0, 0))] + sheets_of_paper(lambda i, j: "#b0812f", 9, gone=((0, 1), (3, 0), (4, 1), (4, 0)))
    k = flat("#2a2722", name="ad2", grime=0.3, wet=0.4); o += [text("NEVER", 1.25, (-0.75, -0.05, 5.15), mat=k, font="BigShouldersStencil"), text("LATE", 1.25, (-0.95, -0.05, 3.75), mat=k, font="BigShouldersStencil"), kit.box((2.3, 0.004, 0.05), (-2.0, -0.045, 3.12), bevel=0, mat=k), mark(0.4, (-2.9, -0.05, 2.86), (90, 0, 0), k), text("HOMEWARD", 0.3, (-1.85, -0.05, 2.86), mat=k, font="BarlowCondensed-SemiBold"), text("HE LIED", 0.75, (1.9, -0.03, 3.35), (90, -5, 0), flat("#c4c2b2", grime=0.3, wet=0.4), "CoveredByYourGrace")]
    o += [hang(1.2, 1.5, (2.7, -0.06, 5.98), flat("#b0812f", name="peel", grime=0.45, wet=0.6), 4, 0.25, torn=0.9, n=20), hang(0.9, 1.1, (-3.0, -0.05, 4.4), flat("#b0812f", name="peel", grime=0.45, wet=0.6), 8, 0.2, torn=0.9, n=16)]
    return o + weeds(16, (-3.2, -0.4, -2.0, 0.6), 0, 363, (0.3, 0.6)) + weeds(16, (2.0, -0.4, 3.3, 0.6), 0, 364, (0.3, 0.6)) + [put("old_tyre", (1.2, -0.5, 0), 0, 1, (90, 0)), put("cardboard_box_01", (0.5, -0.4, 2.46), 20, 0.9, grime=0.5), kit.box((1.6, 0.5, 0.12), (-0.8, -0.42, 2.46), (0, 0, 3), 0.05, cloth("#5c3a35"))]

# ================================================================ small things

def rail_piece():
    m = coat("#7b7f7c", rust=0.45, streaks=0.5, grime=0.4); prof = [(0.0, 0.0), (-0.035, 0.02), (-0.075, 0.055), (-0.075, 0.09), (-0.03, 0.13), (-0.03, 0.18), (-0.075, 0.22), (-0.075, 0.255), (-0.035, 0.29), (0.0, 0.31)]
    g = kit.grid(lambda u, v: ((u - 0.5) * 4.0, prof[round(v * 9)][0] - 0.14 + 0.05 * math.exp(-((u - 0.62) * 9) ** 2) * 2.2, 0.42 + prof[round(v * 9)][1] - 0.05 * math.exp(-((u - 0.62) * 9) ** 2)), 60, 9, 0.005, m)
    o = [g] + [kit.box((0.13, 0.17, 0.78), (x, 0.04, 0), (R.uniform(-3, 3), 0, 0), 0.008, m) for x in (-1.5, 0.0, 1.5)] + [kit.cyl(0.016, 0.012, (x, -0.2, 0.575), (90, 0, 0), seg=8, mat=iron()) for x in (-1.5, 0, 1.5)] + [kit.box((0.1, 0.012, 0.07), (x, -0.215, 0.6), bevel=0.002, mat=flat("#a88a2c", grime=0.3)) for x in (-0.75,)]
    return o + weeds(12, (-1.9, -0.25, 1.9, 0.2), 0, 371, (0.25, 0.5))

@prop(T)
def guardrail_1(): return rail_piece()

@prop(T)
def guardrail_2(): return turned(rail_piece(), 90)

def jersey(mat=None, l=3.0, gap=None):
    prof = [(-0.3, 0), (0.3, 0), (0.3, 0.07), (0.17, 0.3), (0.1, 0.85), (-0.1, 0.85), (-0.17, 0.3), (-0.3, 0.07)]
    return kit.prism(prof, l, (-l / 2, 0, 0), (90, 0, 90), 0.018, mat or tex("jersey", "concrete_wall_006", 0.6, (0.86, 0.92, 1.0), fade=0.4, streaks=0.45, grime=0.6, moss=0.15))

@prop(T)
def jersey_barrier_1():
    o = [jersey()] + [kit.box((0.34, 0.03, 0.1), (x, -0.262, 0.02), bevel=0.005, mat=flat("#161513")) for x in (-0.8, 0.8)]
    y = flat("#a88a2c", name="jy", grime=0.6, wear=0.5, wet=0.5); o += [_tilt(kit.box((0.42, 0.004, 0.34), (0, 0, 0), bevel=0, mat=y), (-1.05 + 0.7 * i, -0.158, 0.42), -7) for i in range(4)]
    return o + weeds(7, (-1.4, -0.42, 1.4, -0.3), 0, 373, (0.2, 0.4))

@prop(T)
def jersey_barrier_2():
    a, b = jersey(None, 1.5), jersey(None, 1.25); a.data.transform(Matrix.Translation((-0.75, 0, 0)) @ Matrix.Rotation(math.radians(2), 4, "Z")); b.data.transform(Matrix.Translation((0.85, 0.06, -0.02)) @ Euler((0, math.radians(4), math.radians(-7))).to_matrix().to_4x4())
    paint_faces(a, broken(), lambda n, c: n.x > 0.9); paint_faces(b, broken(), lambda n, c: n.x < -0.9)
    o = [a, b] + [kit.pipe([(-0.1, y, z), (0.1, y + 0.03, z + 0.04), (0.3, y + 0.05, z - 0.03)], 0.012, rebar()) for y, z in ((-0.1, 0.2), (0.1, 0.2), (0.0, 0.5), (-0.05, 0.72))] + [rubble(46, 0.5, (0.1, -0.15, 0), seed=374), text("41", 0.4, (-0.9, -0.17, 0.5), (83, 0, 2), flat("#8a3f33", grime=0.3, wet=0.5), "CoveredByYourGrace")]
    return o + weeds(7, (-1.4, -0.42, 1.4, -0.3), 0, 375, (0.2, 0.4))

@prop(T)
def jersey_barrier_3():
    j = jersey(); j.data.transform(Matrix.Translation((0, 0.12, 0.3)) @ Euler((math.radians(-79), 0, math.radians(3))).to_matrix().to_4x4()); co = [v.co.z for v in j.data.vertices]; j.data.transform(Matrix.Translation((0, 0, -min(co)))); cy = sum(v.co.y for v in j.data.vertices) / len(j.data.vertices); j.data.transform(Matrix.Translation((0, -cy, 0)))
    return [j, rubble(40, 1.1, (0.4, -0.45, 0), seed=376), cone((1.25, -0.62, 0), 0, True)] + weeds(9, (-1.4, -0.6, 1.4, -0.45), 0, 377, (0.2, 0.42))

def cone(at, turn=0, fallen=False, h_=0.7):
    c = flat("#b5562a", name="cone", grime=0.5, wear=0.3, fade=0.85); w = flat("#b9b5a6", name="coneband", grime=0.5); prof = lambda z: 0.17 - 0.135 * z / h_
    o = kit.join([kit.box((0.42, 0.42, 0.045), bevel=0.02, mat=flat("#2e2b28", grime=0.3)), kit.lathe([(prof(0), 0.04), (prof(0.28), 0.28)], mat=c), kit.lathe([(prof(0.28) + 0.003, 0.28), (prof(0.44) + 0.003, 0.44)], mat=w), kit.lathe([(prof(0.44), 0.44), (prof(h_), h_), (prof(h_) - 0.012, h_), (0.02, h_ - 0.1)], mat=c)])
    m = Matrix.Translation(at) @ Euler((0, math.radians(97) if fallen else 0, math.radians(turn))).to_matrix().to_4x4(); m = (Matrix.Translation((0, 0, 0.19)) @ m) if fallen else m
    o.data.transform(m); return o

@prop(T)
def cones(): return [cone((-0.45, 0.15, 0), 10), cone((0.15, -0.1, 0), 40), cone((0.62, 0.3, 0), 70), cone((-0.3, -0.55, 0), 215, True)] + [put("WetFloorSign_01", (0.95, -0.3, 0), 20, 1, grime=0.5, fade=0.7)]

@prop(T)
def hydrant():
    if "hydrant" not in BANK:  # the set holds a clean one and an aged one
        p = kit.ph_model("fire_hydrant", join=False); clean = [x for x in p if not x.name.endswith("_aged")]; o = kit.join([x for x in p if x not in clean]); kit.drop(*clean); kit.place(o); kit.weather(o, rust=0.35, grime=0.45); BANK["hydrant"] = o
    return [put("hydrant", (0, 0, 0), 20, 1.1), kit.debris(8, 0.3, [flat("#3a2a20", vary=0.3)], (0.05, 0.14), 0.02, 3)] + weeds(8, (-0.35, -0.35, 0.35, 0.1), 0, 381, (0.2, 0.4))

@prop(T)
def manhole():
    o = [kit.lathe([(0.33, -0.01), (0.33, 0.012), (0.46, 0.014), (0.52, 0.0)], seg=48, mat=tex("rim", "concrete_wall_006", 0.6, (0.7, 0.75, 0.8), fade=0.4, grime=0.6)), kit.cyl(0.335, 0.004, (0, 0, 0.0), bevel=0, mat=flat("#0c0c0c", name="hole", vary=0)), kit.lathe([(0.33, 0.006), (0.29, 0.005)], seg=40, mat=flat("#2c2a27"))]
    return o + [rod((-0.2, 0.18, 0.008), (0.0, 0.27, 0.008), 0.012, rust()), put("water_manhole_cover", (0.62, -0.35, 0.0), 30, 1, rust=0.3, grime=0.4), rubble(16, 0.6, (0.1, 0, 0.01), seed=383, size=(0.01, 0.035))]

def tyre(x, y, z=0, a=0, tilt=(90, 0), s=1.0): return put("old_tyre", (x, y, z), a, s, tilt, grime=0.3)

@prop(T)
def tires_1(): return [tyre(R.uniform(-0.04, 0.04), R.uniform(-0.04, 0.04), 0.165 * i, 40 * i, s=1.12) for i in range(5)] + weeds(5, (-0.4, -0.45, 0.4, -0.3), 0, 384, (0.2, 0.4))

@prop(T)
def tires_2(): return [put("tires", (0, 0, 0), 20, size=0.95, fade=0.5, tint="#a7a4a0", grime=0.4), tyre(-0.75, -0.55, 0, 10, s=1.05), tyre(0.7, -0.45, 0, 60, s=1.05)] + weeds(6, (-0.8, -0.8, 0.8, -0.5), 0, 385, (0.2, 0.42))

@prop(T)
def tires_3(): return [tyre(0, 0, 0, 10, s=1.05), tyre(0.55, -0.35, 0, 80, s=1.05), put("rusted_wheel_rim_01", (-0.45, -0.35, 0.0), 30, 1, (82, 0), rust=0.3)] + weeds(4, (-0.2, -0.2, 0.2, 0.2), 0.05, 386, (0.25, 0.45))

def bag(x, y, z=0, a=0, s=1.0, k="trashbag"): return put(k, (x, y, z), a, s, (R.uniform(-8, 8), R.uniform(-8, 8)), grime=0.35)
def litter(n, r, at=(0, 0, 0), seed=0): return [kit.debris(n, r, [flat("#9a958a", grime=0.4), flat("#6e4a3a", grime=0.4), flat("#5f7a7c", grime=0.4), flat("#8a7c4a", grime=0.4)], (0.02, 0.07), 0.18, seed, at)] + [put(k, (at[0] + R.uniform(-r, r) * 0.7, at[1] + R.uniform(-r, r) * 0.7, 0), R.uniform(0, 360), 1, (90, 0)) for k in ("can_rusted", "plastic_bottle_gallon")]

@prop(T)
def trash_bags_1(): return [bag(-0.25, 0.1, 0, 0, 1.1), bag(0.3, 0.05, 0, 130, 1.0), bag(0.05, -0.3, 0, 60, 0.9)] + litter(16, 0.7, (0, -0.2, 0), 391)

@prop(T)
def trash_bags_2(): return [bag(-0.65, 0.25, 0, 10, 1.15), bag(0.0, 0.3, 0, 120, 1.2), bag(0.62, 0.2, 0, 200, 1.1), bag(-0.35, -0.3, 0, 60, 1.0), bag(0.35, -0.3, 0, 290, 1.05), bag(-0.2, 0.15, 0.42, 30, 1.0), bag(0.35, 0.12, 0.42, 170, 0.95), put("cardboard_box_01", (0.95, -0.4, 0), 30, 1, grime=0.6), put("cardboard_box_01", (-0.95, -0.35, 0), -20, 0.8)] + litter(30, 1.1, (0, -0.4, 0), 392)

def sack(at, turn, lie, size=0.62, seed=0, color="#2b2f33"):
    """A tied bag of plastic, `size` metres high when it stands; `lie` degrees tip it, and what touches the ground is pressed flat."""
    r = random.Random(seed); n = r.randint(9, 11); ph = r.uniform(0, 6); path = ((0, 0.02, 0.0), (0.1, 0.24, 0.0), (0.3, 0.35, 0.12), (0.52, 0.33, 0.34), (0.7, 0.2, 0.52), (0.8, 0.075, 0.6), (0.85, 0.035, 0.635), (0.9, 0.05, 0.67), (1.0, 0.13, 0.76))
    lean = Euler((math.radians(lie), 0, math.radians(turn))).to_matrix()
    def body(u, v):
        i = next(k for k in range(len(path) - 1) if v <= path[k + 1][0] + 1e-6); (v0, r0, z0), (v1, r1, z1) = path[i], path[i + 1]; t = (v - v0) / (v1 - v0); t = t * t * (3 - 2 * t); q, z = r0 + (r1 - r0) * t, z0 + (z1 - z0) * t; a = 2 * math.pi * u; c, d = math.cos(a), math.sin(a)
        fold = abs(math.sin(n * a / 2 + ph + 0.9 * kit.noise3(c * 1.3, d * 1.3, seed + v * 2))) - 0.5; q *= 1 + fold * (0.42 * math.exp(-((v - 0.76) / 0.13) ** 2) + 0.7 * max(0, v - 0.86) / 0.14 + 0.06 * min(1, v * 4))
        lump = kit.noise3(c * 1.7 + seed, d * 1.7, z * 4) * 0.055 + (0.5 - abs(kit.noise3(c * 3.1, d * 3.1 + seed, z * 7)) * 2) * 0.035; q += lump * min(1, v * 5) * max(0, 1 - max(0, v - 0.6) * 4); return lean @ Vector((q * c, q * d, z))
    o = kit.grid(body, 120, 60, 0, flat(color, name="sack" + color, vary=0.05, dust=0.34, grime=0.3)); me = o.data; low = min(p.co.z for p in me.vertices); f = size / 0.76
    for p in me.vertices: z = (p.co.z - low) * f - 0.1 * size; p.co = Vector((p.co.x * f + at[0], p.co.y * f + at[1], at[2] + (z if z > 0.012 else 0.006 + 0.1 * max(z, 0))))
    me.update(); return o

@prop(T)
def trash_bags_3():
    # Two bags thrown down, the big one torn open.
    tear = [flat("#b3aa95", grime=0.4), flat("#8f5a44", grime=0.4), flat("#6f8284", grime=0.4), flat("#a08c55", grime=0.4)]
    o = [sack((-0.12, 0.16, 0), 128, 58, 0.78, 4, "#30353a"), sack((0.15, -0.14, 0), -48, 74, 0.52, 9, "#4a5358")]
    o += [kit.debris(46, 0.21, tear, (0.03, 0.09), 0.3, 394, (0.42, -0.02, 0.02)), kit.debris(16, 0.12, tear, (0.03, 0.07), 0.4, 395, (0.36, 0.0, 0.09))]
    for i, (x, y, t) in enumerate(((0.32, 0.12, 20), (0.5, 0.1, -35), (0.46, -0.16, 60), (0.62, -0.05, 10), (0.3, -0.18, -20))): o.append(_at(kit.grid(lambda u, v, i=i: ((u - 0.5) * 0.16, (v - 0.5) * 0.12, 0.03 + 0.03 * kit.noise3(u * 3 + i, v * 3, i)), 8, 8, 0, tear[i % 4]), (x, y, 0.02), t))
    return o + litter(20, 0.6, (0.35, -0.25, 0), 393) + [put("can_rusted", (0.5, -0.38, 0), 30, 1, (90, 0)), put("russian_food_cans_01", (0.2, -0.52, 0), 70)]

@prop(T)
def trash_bags_4():
    # A steel bin that nobody empties.
    m = coat("#4f6558", rust=0.5, streaks=0.5); side = [(-0.42, 0), (0.5, 0), (0.55, 1.05), (-0.55, 0.92)]; wall = lambda pts, l, x: kit.prism(pts, l, (x, 0, 0.1), (90, 0, 90), 0.004, m)
    o = [wall(side, 0.035, x) for x in (-0.8, 0.765)] + [wall([(-0.42, 0), (-0.38, 0), (-0.51, 0.92), (-0.55, 0.92)], 1.6, -0.8), wall([(0.46, 0), (0.5, 0), (0.55, 1.05), (0.51, 1.05)], 1.6, -0.8), wall([(-0.42, 0), (0.5, 0), (0.5, 0.04), (-0.42, 0.04)], 1.6, -0.8)]
    o += [kit.pipe([(-0.79, -0.54, 1.02), (0.79, -0.54, 1.02), (0.79, 0.54, 1.15), (-0.79, 0.54, 1.15), (-0.79, -0.54, 1.02)], 0.028, m, False), *[wall([(-0.46, 0.02), (-0.42, 0.02), (-0.55, 0.9), (-0.59, 0.9)], 0.07, x) for x in (-0.45, 0.38)], *[kit.box((0.12, 0.8, 0.1), (x, 0, 0), bevel=0.01, mat=iron()) for x in (-0.65, 0.65)], kit.box((1.5, 0.86, 0.02), (0, 0, 0.5), bevel=0, mat=flat("#24221f"))]
    o += [_tilt(kit.box((1.64, 0.05, 1.0), (0, 0, 0), bevel=0.02, mat=flat("#2f3432", grime=0.4, dust=0.3)), (0, 0.58, 1.14), -24)] + [bag(-0.45, 0.02, 0.5, 10, 1.1), bag(0.1, 0.08, 0.52, 100, 1.15), bag(0.52, -0.08, 0.5, 190, 1.0), bag(-0.15, -0.12, 0.78, 250, 0.85), bag(-0.72, -0.85, 0, 20, 1.0), bag(0.75, -0.8, 0, 220, 1.05), put("cardboard_box_01", (0.05, -0.85, 0), 12, 0.9, grime=0.6)]
    return o + litter(24, 1.0, (0, -0.8, 0), 394)

@prop(T)
def shopping_cart(): return [put("cart2", (0, 0, 0), 40, 1, size=1.02, rust=0.55, grime=0.5, fade=0.5), kit.box((0.4, 0.3, 0.12), (0.02, 0.0, 0.48), (0, 0, 40), 0.05, cloth("#3f5f7d")), kit.box((0.34, 0.28, 0.1), (0.05, 0.02, 0.58), (0, 0, 20), 0.045, cloth("#8a3f33")), put("plastic_bottle_gallon", (-0.1, 0.05, 0.6), 0, 0.9)]

@prop(T)
def car_radio_1():
    # A piece of a dashboard with its radio, on a crate, fed by a car battery.
    top = 0.36; dash = flat("#3f3d39", grime=0.4, dust=0.3); face = flat("#26272a", grime=0.2, dust=0.2); amber = flat("#ffb347", glow=1.0, vary=0)
    d = [kit.prism([(-0.25, 0.0), (0.27, 0.0), (0.24, 0.12), (0.29, 0.2), (0.12, 0.235), (0.02, 0.21), (-0.2, 0.225), (-0.28, 0.13)], 0.07, (0, 0, 0), (90, 0, 0), 0.008, dash), kit.box((0.34, 0.17, 0.13), (0, 0.09, 0.05), bevel=0.01, mat=flat("#7c7f80", 0.6, "tinbox", rust=0.4, grime=0.4)),
         kit.box((0.35, 0.03, 0.135), (0, -0.078, 0.045), bevel=0.008, mat=face), kit.box((0.2, 0.012, 0.05), (0, -0.095, 0.105), bevel=0.003, mat=amber), *[kit.box((0.004, 0.004, 0.02 if i % 3 else 0.034), (-0.085 + 0.017 * i, -0.103, 0.112), bevel=0, mat=face) for i in range(11)], kit.box((0.006, 0.005, 0.046), (0.034, -0.104, 0.107), bevel=0, mat=flat("#c8402a", glow=0.6, vary=0)),
         *[kit.cyl(0.026, 0.03, (x, -0.092, 0.118), (90, 0, 0), mat=flat("#9a968a", 0.6, "knob", grime=0.4)) for x in (-0.138, 0.138)], *[kit.box((0.034, 0.014, 0.02), (-0.08 + 0.04 * i, -0.096, 0.062), bevel=0.003, mat=flat("#8d897c", grime=0.4)) for i in range(5)]]
    d = kit.join(d); d.data.transform(Matrix.Translation((-0.06, -0.02, top)) @ Matrix.Rotation(math.radians(8), 4, "Z") @ Matrix.Rotation(math.radians(-12), 4, "X"))
    cone = kit.join([kit.lathe([(0.02, 0.0), (0.045, 0.012), (0.088, 0.05), (0.1, 0.052), (0.1, 0.044)], seg=28, mat=flat("#2d2b28", dust=0.4)), kit.lathe([(0.0, 0.03), (0.03, 0.02), (0.036, 0.01)], seg=20, mat=flat("#6d685c", grime=0.3)), kit.cyl(0.045, 0.05, (0, 0, -0.045), mat=flat("#7c7f80", 0.6, "tinbox"))]); cone.data.transform(Matrix.Translation((0.2, -0.29, 0.12)) @ Matrix.Rotation(math.radians(20), 4, "Z") @ Matrix.Rotation(math.radians(68), 4, "X"))
    return [put("wooden_crate_01", (0, 0.02, 0), 6, size=top, axis=2, grime=0.4), d, put("battery", (-0.32, -0.3, 0), 24, size=0.21), cone, kit.cable((-0.36, -0.28, 0.21), (-0.12, 0.12, top + 0.12), 0.1, 0.007, flat("#8a2f28", vary=0.1)), kit.cable((-0.27, -0.25, 0.21), (-0.02, 0.13, top + 0.1), 0.14, 0.007, rubber()), kit.cable((0.2, -0.24, 0.12), (0.1, 0.12, top + 0.1), 0.12, 0.005, rubber()), rod((0.2, 0.14, top), (0.27, 0.18, top + 0.52), 0.004, steel())]

@prop(T)
def suitcases(): return [put("suitcases", (0.1, 0.1, 0), 20, size=0.82, axis=2, grime=0.45), put("vintage_suitcase", (-0.55, -0.35, 0), 30, 0.75, (0, 0), grime=0.4), kit.box((0.35, 0.26, 0.04), (0.45, -0.5, 0), (0, 0, 30), 0.018, cloth("#8a3f33")), kit.box((0.3, 0.3, 0.03), (0.7, -0.35, 0), (0, 0, 70), 0.014, cloth("#a19c8e")), put("binder_notebook", (0.05, -0.6, 0), 40, 0.6)]

if __name__ == "__main__": run("roadside")

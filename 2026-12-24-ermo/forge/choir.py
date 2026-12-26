"""The Choir: `tools/heavy blender -b --factory-startup -P forge/choir.py -- racks walls ...`.

Pieces in pairs follow forge/fulfilment.py: odd along x and facing +y, even along y and facing +x.
"""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
import math, random
import bpy
import kit
from kit import box, cyl, pipe, rgb, Tree
from mathutils import Euler, Matrix, Vector
from fulfilment import (M, PI, BLACK, RUBBER, bar, chair, drift, fan, hoar, icicles, inst, lamp, quads, skin, text, tote, cartons)

COLD, RED = "#dce8ff", "#ff3020"
kit.OVER["dust"] = ((0.085, 0.084, 0.085), (0.19, 0.187, 0.182))      # Grey, not the tan of the road.


def IRON(): return skin("iron", "#474d52", 0.5, wear=0.45, grime=0.4, dust=0.25)
def CASE(): return skin("case", "#3e444a", 0.4, wear=0.3, grime=0.3, dust=0.35)
def PALE(): return skin("pale", "#767a7a", 0.3, wear=0.3, grime=0.6, dust=0.3, rust=0.15)
def STONE(): return skin("stone", "#676a6a", grime=0.6, dust=0.4, vary=0.25)
def BRASS(): return skin("brass", "#5b4a34", 0.8, wear=0.3, grime=0.85, rust=0.15, dust=0.2, vary=0.35)
def VOID():
    if "void" not in M: M["void"] = kit.paint("void", rgb("#1c1e21"), vary=0)
    return M["void"]
def HOT(): return lamp("led_red", RED)
def LIT(): return lamp("led_white", COLD)

WIRES = (("w0", "#343539"), ("w0", "#343539"), ("w1", "#3b2b28"), ("w2", "#5e2a22"), ("w3", "#34434a"), ("w4", "#514d45"), ("w0", "#343539"))
def wire(rnd): n, c = rnd.choice(WIRES); return skin(n, c, dust=0.35, vary=0.2)


def bundle(points, n, rnd, spread=0.09, r=(0.01, 0.028), drop=True, taper=0.0):
    """Cables that wander along one path. `drop` keeps them on the floor when they reach it."""
    out, pts = [], [Vector(p) for p in points]
    for i in range(n):
        q, a, rad = [], rnd.uniform(0, 2 * PI), rnd.uniform(*r); s = spread * math.sqrt(rnd.random())
        for k, p in enumerate(pts):
            a += rnd.uniform(-0.8, 0.8); f = 1 + taper * k / max(1, len(pts) - 1); d = Vector((math.cos(a) * s * f, math.sin(a) * s * f, math.sin(a * 1.7) * s * (0.8 if not drop else 0.5))); v = p + d
            if drop: v.z = max(v.z, rad)
            q.append(v)
        if len(q) > 4 and drop: q[-1] = q[-2].lerp(q[-1], rnd.uniform(0.15, 1.15)); q[-1].z = max(q[-1].z, rad)
        out.append(pipe(q, rad, wire(rnd), seg=6))
    return out


class Lights:
    """Small lamps that blink over four pictures."""
    def __init__(self, rnd): self.rnd, self.groups = rnd, {}
    def add(self, c, a, b, red=False, mask=None): self.groups.setdefault((red, mask or self.rnd.choice((15, 15, 15, 7, 11, 13, 14, 5, 10, 1, 8, 6, 3))), []).append((c, a, b))
    def make(self): self.parts = [(mask, quads(r, HOT() if red else LIT())) for (red, mask), r in self.groups.items()]; return [o for _, o in self.parts]
    def show(self, i):
        for mask, o in self.parts: o.hide_render = not mask >> i & 1


# ---------------------------------------------------------------- racks

def cabinet(x, w, h, rnd, led, gone=0.12, red=0.3, y=-0.5, z0=0.0, door=False):
    """One bay with its front at `y`."""
    o = []; ir, cs, vd, pl = IRON(), CASE(), VOID(), PALE(); d = 1.0
    o += [box((w - 0.012, d - 0.08, h - 0.02), (x, y + d / 2 + 0.05, z0), bevel=0.012, mat=cs), bar((w - 0.08, 0.01, h - 0.2), (x, y + 0.088, z0 + 0.1), mat=vd)]
    for s in (-1, 1): o.append(box((0.05, 0.1, h), (x + s * (w / 2 - 0.028), y + 0.05, z0), bevel=0.008, mat=ir))
    o += [box((w - 0.01, 0.12, 0.1), (x, y + 0.06, z0), bevel=0.01, mat=ir), box((w - 0.01, 0.12, 0.09), (x, y + 0.06, z0 + h - 0.09), bevel=0.01, mat=ir)]
    iw, z, f = w - 0.12, z0 + 0.115, y + 0.035; hot = rnd.random() < red
    while z < z0 + h - 0.2:
        kind = rnd.choices(("blades", "disks", "switch", "blank", "gone"), (3, 3, 2.2, 1.2, 0.2 + gone * 14))[0]; hh = {"blades": 0.265, "disks": 0.09, "switch": 0.055, "blank": 0.09, "gone": rnd.choice((0.18, 0.27))}[kind]
        if z + hh > z0 + h - 0.1: break
        if kind == "gone":
            if rnd.random() < 0.6: o.append(bar((iw * 0.9, 0.01, 0.012), (x, y + 0.075, z + 0.02), mat=HOT() if hot else ir))
        else:
            o.append(box((iw, 0.05, hh - 0.007), (x, f + 0.03, z), bevel=0.005, mat=pl if kind == "blank" or rnd.random() < 0.2 else cs))
            if kind == "blades":
                n = 8; bw = iw / n
                for i in range(n):
                    if rnd.random() < 0.08: o.append(bar((bw * 0.86, 0.004, hh - 0.03), (x - iw / 2 + (i + 0.5) * bw, f + 0.002, z + 0.012), mat=vd)); continue
                    bx = x - iw / 2 + (i + 0.5) * bw; o.append(box((bw * 0.86, 0.02, hh - 0.03), (bx, f, z + 0.012), bevel=0.004, mat=ir)); o.append(bar((bw * 0.3, 0.02, 0.05), (bx, f - 0.014, z + hh * 0.42), mat=pl))
                    led.add((bx - bw * 0.25, f - 0.012, z + hh - 0.06), (bw * 0.42, 0, 0), (0, 0, 0.012), hot)
                    if rnd.random() < 0.6: led.add((bx - bw * 0.1, f - 0.012, z + 0.03), (0.012, 0, 0), (0, 0, 0.012), rnd.random() < 0.3)
            elif kind == "disks":
                n = 6; bw = iw / n
                for i in range(n):
                    bx = x - iw / 2 + (i + 0.5) * bw; o.append(box((bw * 0.92, 0.02, hh - 0.022), (bx, f, z + 0.007), bevel=0.004, mat=ir)); led.add((bx + bw * 0.24, f - 0.012, z + 0.05), (0.014, 0, 0), (0, 0, 0.012), hot and rnd.random() < 0.6)
                    if rnd.random() < 0.5: led.add((bx + bw * 0.24, f - 0.012, z + 0.03), (0.014, 0, 0), (0, 0, 0.01), hot)
            elif kind == "switch":
                for i in range(12): led.add((x - iw * 0.4 + i * iw * 0.066, f - 0.002, z + 0.036), (0.014, 0, 0), (0, 0, 0.007), hot)
                for i in range(rnd.randint(2, 6)):
                    a = x + rnd.uniform(-0.4, 0.4) * iw; b = x + rnd.choice((-1, 1)) * iw * 0.5; o.append(pipe([(a, f, z + 0.02), (a, f - 0.035, z - 0.01), ((a + b) / 2, f - 0.05, z - rnd.uniform(0.05, 0.16)), (b, f - 0.03, z - rnd.uniform(0.02, 0.25))], 0.006, wire(rnd), seg=4))
            else: o.append(bar((iw * 0.5, 0.004, 0.02), (x, f + 0.002, z + 0.03), mat=vd))
        z += hh
    if door:
        g = [box((w - 0.03, 0.03, h - 0.1), (0, 0, 0), bevel=0.006, mat=ir)] + [bar((w - 0.12, 0.004, 0.018), (0, -0.018, 0.1 + i * 0.05), mat=vd) for i in range(int((h - 0.3) / 0.05))] + [bar((0.025, 0.03, 0.2), (w / 2 - 0.08, -0.03, h * 0.45), mat=pl)]
        j = kit.join(g, "door"); j.data.transform(Matrix.Translation((x - w / 2, y - 0.02, z0 + 0.05)) @ Euler((0, 0, math.radians(-rnd.uniform(4, 22)))).to_matrix().to_4x4() @ Matrix.Translation((w / 2, 0, 0))); o.append(j)
    return o


def flank(x, h, led, z0=0.0, face=1):
    """What the end of a row shows."""
    o = [box((0.03, 0.9, h - 0.1), (x, 0.03, z0 + 0.03), bevel=0.01, mat=CASE())]; f = x + face * 0.017
    for i in range(int((h - 0.9) / 0.06)): o.append(bar((0.006, 0.55, 0.02), (f, 0.05, z0 + 0.45 + i * 0.06), mat=VOID()))
    for y in (-0.36, 0.42): o.append(bar((0.02, 0.03, h - 0.2), (f, y, z0 + 0.1), mat=IRON()))
    o.append(bar((0.006, 0.2, 0.14), (f, -0.12, z0 + 0.22), mat=skin("sticker", "#8d8a7e", grime=0.4))); led.add((f + face * 0.004, -0.36, z0 + h - 0.35), (0, 0.012, 0), (0, 0, 0.2), True, 15); return o


def server(seed, h=2.35, gone=0.1, red=0.25, spill=False, double=False):
    rnd = random.Random(seed); led = Lights(rnd); o = []; hs = [h] * 5
    for i in range(5):
        x = -1.6 + i * 0.8; o += cabinet(x, 0.8, h, rnd, led, 0.5 if spill and i in (1, 3) else gone, red, door=spill and i in (0, 4))
        if double:
            hh = rnd.choice((2.05, 2.05, 1.5)); hs[i] = h + 0.12 + hh; o += [box((0.8, 0.98, 0.12), (x, 0.0, h), bevel=0.01, mat=IRON())] + cabinet(x, 0.8, hh, rnd, led, 0.2, red, z0=h + 0.12)
    for s in (-1, 1): o += flank(s * 1.99, h, led, face=s); o += flank(s * 1.99, hs[0 if s < 0 else 4] - h - 0.12, led, h + 0.12, s) if double else []
    # The tray on top, and what grows out of it.
    if not double:
        for y in (0.02, 0.42): o.append(bar((4, 0.02, 0.07), (0, y, h + 0.12), mat=PALE()))
        for i in range(17): o.append(bar((0.02, 0.4, 0.015), (-1.95 + i * 0.244, 0.22, h + 0.12), mat=PALE()))
        for x in (-1.5, 0, 1.5): o.append(bar((0.04, 0.04, 0.13), (x, 0.02, h - 0.01), mat=IRON()))
        o += bundle([(-2.0, 0.22, h + 0.2), (-1, 0.24, h + 0.17), (0, 0.2, h + 0.22), (1, 0.24, h + 0.17), (2.0, 0.22, h + 0.2)], 16, rnd, 0.13, drop=False)
    top = max(hs)
    for k in range(4 if not double else 6):
        x = rnd.uniform(-1.8, 1.8); i = min(4, int((x + 2) / 0.8)); z = hs[i] + 0.02; e = x + rnd.uniform(-0.6, 0.6)
        o += bundle([(x, 0.25, z + 0.14), (x + 0.05, -0.2, z + 0.12), (x + 0.02, -0.56, z - 0.12), (x + rnd.uniform(-0.2, 0.2), -0.57, z * 0.5), (e, -0.6, 0.12), (e + rnd.uniform(-0.3, 0.3), -0.85, 0.02), (e + rnd.uniform(-0.9, 0.9), -1.25, 0.02)], rnd.randint(3, 6), rnd, 0.05, (0.009, 0.024), taper=1.5)
    if spill:
        for i in (1, 3):
            x = -1.6 + i * 0.8; o += bundle([(x, -0.42, rnd.uniform(1.2, 1.8)), (x + 0.05, -0.62, 1.0), (x - 0.1, -0.66, 0.3), (x + 0.1, -0.8, 0.05), (x + rnd.uniform(-0.6, 0.6), -1.3, 0.03)], 14, rnd, 0.11, (0.006, 0.016), taper=1.6)
        for i in range(4): o.append(box((0.42, 0.55, 0.045), (rnd.uniform(-1.5, 1.5), rnd.uniform(-1.05, -0.8), 0.02 + 0.05 * i), (rnd.uniform(-4, 4), rnd.uniform(-6, 6), rnd.uniform(0, 90)), 0.006, rnd.choice((PALE(), CASE()))))
    return o, led, top


def blink(s, name, o, led, turn=0):
    lights = led.make(); body = kit.join(o, "body"); s.anim(name, [body, *lights], 4, led.show, fps=3, dirs=1, turn=turn); kit.drop(body, *lights)


def toppled(seed):
    rnd = random.Random(seed); led = Lights(rnd); o = []
    a = kit.join(cabinet(0, 0.8, 2.3, rnd, led, 0.3, 1.0) + flank(0.39, 2.3, led) , "a"); lit = led.make()
    for q in (a, *lit): q.data.transform(Matrix.Translation((-1.15, 0.1, 0.52)) @ Euler((math.radians(-90 + 6), 0, math.radians(97))).to_matrix().to_4x4())
    led2 = Lights(rnd); b = kit.join(cabinet(0, 0.8, 2.3, rnd, led2, 0.5, 0.5) + flank(0.39, 2.3, led2), "b"); lit2 = led2.make()
    for q in (b, *lit2): q.data.transform(Matrix.Translation((0.95, 0.35, 0.06)) @ Euler((math.radians(4), math.radians(-52), math.radians(14))).to_matrix().to_4x4())
    led.parts += led2.parts; o += [a, b]
    for i in range(16): o.append(box((0.42, 0.55, rnd.choice((0.045, 0.045, 0.09))), (rnd.uniform(-1.8, 1.9), rnd.uniform(-1.0, 0.6), 0.02 + 0.04 * (i % 4)), (rnd.uniform(-14, 14), rnd.uniform(-14, 14), rnd.uniform(0, 180)), 0.006, rnd.choice((PALE(), CASE(), IRON()))))
    o += bundle([(-1.2, -0.3, 0.9), (-0.7, -0.6, 0.4), (-0.1, -0.7, 0.06), (0.6, -0.8, 0.03), (1.7, -0.95, 0.03)], 16, rnd, 0.14, (0.007, 0.02), taper=0.8) + bundle([(0.75, 0.1, 0.75), (0.7, -0.3, 0.7), (0.9, -0.7, 0.1), (1.6, -0.95, 0.03)], 9, rnd, 0.1, (0.007, 0.02), taper=1.5)
    o.append(kit.debris(60, 1.5, [IRON(), PALE(), BLACK()], (0.01, 0.045), seed=seed)); return o, led, lit + lit2


def racks():
    s = kit.Sheet("art/props/choir_racks", quality=80, relief_quality=84)
    for i, kw in enumerate([dict(seed=1), dict(seed=22), dict(seed=3, spill=True, red=0.8, gone=0.2), dict(seed=14, spill=True, red=0.8, gone=0.2), dict(seed=5, double=True, red=0.45), dict(seed=36, double=True, red=0.45)]):
        o, led, _ = server(**kw); blink(s, f"server_rack_{i + 1}", o, led, -90 if i % 2 else 0)
    for i in (1, 2):
        o, led, lit = toppled(i * 5); body = kit.join(o, "body"); s.anim(f"server_fallen_{i}", [body, *lit], 4, led.show, fps=3, dirs=1, turn=-90 if i == 2 else 0); kit.drop(body, *lit)
    s.save()


# ---------------------------------------------------------------- walls

TALL = 6.0

def lancet(cx, w, z0, z1, rnd, cell=0.105):
    """A pointed window whose panes are status lights."""
    tones = [lamp("pane0", "#55606e", 0.35), lamp("pane1", "#8b9bb2", 0.6), lamp("pane2", COLD, 0.95), lamp("pane3", RED, 0.9), VOID()]; rows = {i: [] for i in range(5)}; nx = int(w / cell); spring = z1 - w * 0.95
    inside = lambda x, z: z < spring or math.hypot(abs(x) + w * 0.5, z - spring) < w * 1.0
    for j in range(int((z1 - z0) / cell)):
        for i in range(nx):
            x, z = -w / 2 + (i + 0.5) * w / nx, z0 + (j + 0.5) * cell
            if not inside(x, z): continue
            k = kit.noise3(x * 2.2 + cx, z * 1.1, 3.0) + rnd.uniform(-0.25, 0.25); t = 3 if abs(x) < cell * 0.6 and rnd.random() < 0.45 else 2 if k > 0.12 else 1 if k > -0.1 else 0 if k > -0.32 else 4
            rows[t].append(((cx + x - cell * 0.41, -0.012, z - cell * 0.41), (cell * 0.82, 0, 0), (0, 0, cell * 0.82)))
    o = [quads(r, tones[t]) for t, r in rows.items() if r]; n = 9; pts = [(-w / 2 - 0.05, z0 - 0.05), (-w / 2 - 0.05, spring)]
    for i in range(1, n + 1): a = (i / n) * math.acos(0.5 * w / (w * 1.05)); pts.append((w * 0.5 - w * 1.05 * math.cos(a), spring + w * 1.05 * math.sin(a)))
    pts += [(-x, z) for x, z in reversed(pts[:-1])]; o.append(pipe([(cx + x, -0.03, z) for x, z in pts], 0.05, IRON(), False, seg=8)); o.append(box((w + 0.3, 0.2, 0.1), (cx, -0.05, z0 - 0.13), bevel=0.02, mat=STONE()))
    for x in (-w / 6, w / 6): o.append(bar((0.025, 0.03, spring - z0 + w * 0.55), (cx + x, -0.03, z0), mat=IRON()))
    return o


def hall(seed, x0=-3.0, x1=3.0, organ=True, windows=False):
    rnd = random.Random(seed); w, m = x1 - x0, (x0 + x1) / 2; end = lambda x: abs(x) == 3 or w == 3; a, b = x0 + 0.01 * end(x0), x1 - 0.01 * end(x1); o = [bar((b - a, 0.44, TALL - 0.42), ((a + b) / 2, 0.28, 0.34), mat=skin("hall", "#5b6264", 0.1, streaks=0.35, grime=0.6, dust=0.2, vary=0.25)), bar((w, 0.62, 0.34), (m, 0.19, 0), mat=STONE()), bar((w, 0.5, 0.1), (m, 0.25, TALL - 0.1), mat=skin("cap2", "#454a4d", 0.3, dust=0.5))]
    for i in range(int(w / 0.75)): o.append(bar((0.02, 0.012, TALL - 0.5), (x0 + (i + 0.5) * 0.75, 0.056, 0.36), mat=IRON()))
    for z in (1.15, 5.2): o.append(bar((w, 0.05, 0.09), (m, 0.05, z), mat=IRON()))
    for i in range(int(w / 0.3)): o.append(bar((0.2, 0.012, 0.35), (x0 + (i + 0.5) * w / int(w / 0.3), 0.054, 0.55), mat=VOID()))
    for s, x in ((1, x0), (-1, x1)):      # Half a pier at each end; two tiles make a whole one.
        if not end(x): continue
        o += [bar((0.32, 0.36, TALL - 0.05), (x + s * 0.165, 0.05, 0), mat=STONE()), bar((0.4, 0.5, 0.55), (x + s * 0.203, 0.02, 0.001), mat=STONE()), bar((0.4, 0.44, 0.16), (x + s * 0.202, 0.03, 4.75), mat=STONE()), bar((0.06, 0.05, TALL - 1.0), (x + s * 0.2, -0.15, 0.55), mat=IRON())]
    if organ:
        n = int((w - 1.1) / 0.215); inner0, inner1 = x0 + (0.55 if end(x0) else 0.15), x1 - (0.55 if end(x1) else 0.15); n = max(2, int((inner1 - inner0) / 0.205))
        for i in range(n):
            x = inner0 + (i + 0.5) * (inner1 - inner0) / n; k = abs((x - m) / (w / 2)); top = 5.0 - 1.9 * (1 - k) ** 0.8 if w > 5 else 4.2 + 0.4 * math.sin(i); r = 0.078 if i % 2 else 0.062
            o.append(cyl(r, top - 1.35, (x, -0.03, 1.35), bevel=0.008, seg=14, mat=BRASS() if i % 3 else PALE())); o.append(cyl(r * 0.5, 0.25, (x, -0.03, 1.12), r2=r, bevel=0, seg=12, mat=IRON())); o.append(bar((r * 1.1, 0.012, 0.07), (x, -0.03 - r - 0.001, 1.62), mat=HOT() if rnd.random() < 0.22 else VOID()))
        for z in (2.05, 2.85): o.append(bar((inner1 - inner0, 0.03, 0.07), ((inner0 + inner1) / 2, -0.115, z), mat=IRON()))
    if windows:
        for cx, z1 in ((-1.65, 4.6), (0, 5.05), (1.65, 4.6)): o += lancet(cx, 0.95, 1.55, z1, rnd)
    if w == 3: o += bundle([(x0, -0.2, 4.95), (x0 + 0.7, -0.24, 4.7), (0, -0.25, 4.6), (x1 - 0.7, -0.24, 4.7), (x1, -0.2, 4.95)], 6, rnd, 0.05, (0.012, 0.026), False)
    if w > 5:
        for k in range(3): sag = rnd.uniform(0.5, 0.9); o += bundle([(x0, -0.2, 4.95), (x0 + 1.2, -0.24, 4.95 - sag * 0.75), (0, -0.25, 4.95 - sag), (x1 - 1.2, -0.24, 4.95 - sag * 0.75), (x1, -0.2, 4.95)], 3, rnd, 0.04, (0.012, 0.026), False) if k < 2 or windows else []
        o += bundle([(x0 + 0.35, -0.18, 4.8), (x0 + 0.42, -0.17, 3), (x0 + 0.36, -0.2, 1.0), (x0 + 0.5, -0.32, 0.15), (x0 + 1.3, -0.5, 0.03), (x0 + 2.2, -0.42, 0.03)], 8, rnd, 0.06, taper=1.5)
    return o


def gateway(seed):
    rnd = random.Random(seed); o = hall(seed, -3, -1.2, False) + hall(seed, 1.2, 3, False) + [bar((2.4, 0.44, TALL - 4.32), (0, 0.28, 4.25), mat=skin("hall", "#5b6264")), bar((2.4, 0.5, 0.1), (0, 0.25, TALL - 0.1), mat=skin("cap2", "#454a4d"))]; w = 2.0
    pts = [(-1.12, 0.0), (-1.12, 2.3)] + [(1.0 - 2.12 * math.cos(a), 2.3 + 2.12 * math.sin(a)) for a in [math.acos(0.472) * i / 9 for i in range(1, 10)]]; pts[-1] = (0, pts[-1][1]); full = pts + [(-x, z) for x, z in reversed(pts[:-1])]
    # Fill between the arch and the square hole, then the ribs.
    f = [kit._mesh("fill", [(x, y, z) for y in (0.06, 0.5) for x, z in [(s * 1.2, 0), *[(s * abs(p[0]), p[1]) for p in pts], (0, 4.25), (s * 1.2, 4.25)]], [tuple(range(len(pts) + 3)), tuple(range(2 * (len(pts) + 3) - 1, len(pts) + 2, -1))], skin("hall", "#5b6264")) for s in (-1, 1)]; o += f
    o.append(kit._mesh("reveal", [(x, y, z) for x, z in full for y in (0.06, 0.5)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(full) - 1)], STONE()))
    for y, r in ((-0.02, 0.09), (0.12, 0.05), (0.46, 0.06)): o.append(pipe([(x * (1.05 if r > 0.08 else 1), y, z * (1.02 if r > 0.08 else 1)) for x, z in full], r, IRON() if r > 0.08 else BRASS(), False, seg=8))
    o += [box((0.34, 0.16, 0.34), (0, -0.1, 4.42), (0, 45, 0), 0.02, IRON()), kit.ball(0.1, (0, -0.2, 4.55), mat=HOT())]
    for s in (-1, 1):
        for k in range(3): o += bundle([(s * (1.5 + 0.2 * k), -0.14, 5.7), (s * (1.4 + 0.15 * k), -0.16, 4.6), (s * 1.42, -0.17, 2.5), (s * (1.5 + 0.1 * k), -0.2, 0.8), (s * (1.6 + 0.2 * k), -0.4, 0.06), (s * (2.2 + 0.3 * k), -0.7, 0.03)], 5, rnd, 0.07, taper=1.2)
        for z in (1.2, 1.5, 1.8, 2.1): o.append(bar((0.1, 0.012, 0.02), (s * 1.35, 0.04, z), mat=HOT()))
    return o


def lowhall(seed, n=12):
    rnd = random.Random(seed); w = n / 2; o = [bar((w - 0.02, 0.44, 0.78), (0, -0.25, 0.04), mat=skin("hall", "#5b6264")), bar((w, 0.5, 0.14), (0, -0.25, 0), mat=STONE()), bar((w, 0.5, 0.08), (0, -0.25, 0.82), mat=skin("cap2", "#454a4d"))]
    for i in range(n): o += [bar((0.36, 0.012, 0.46), (0.25 - w / 2 + i * 0.5, -0.474, 0.24), mat=IRON())] + [bar((0.3, 0.012, 0.022), (0.25 - w / 2 + i * 0.5, -0.482, 0.29 + k * 0.07), mat=VOID()) for k in range(6)]
    for i in range(n * 5 // 12): o.append(bar((0.05, 0.01, 0.02), (0.5 - w / 2 + i * 1.25, -0.478, 0.75), mat=HOT()))
    return o + bundle([(-w / 2, -0.25, 0.93), (-w / 4, -0.3, 0.93), (0, -0.2, 0.93), (w / 4, -0.32, 0.93), (w / 2, -0.25, 0.93)], 7, rnd, 0.1, (0.01, 0.024), False)


def pipes(seed):
    """Conduits and ducts of uneven height in a frame, 6 m long."""
    rnd = random.Random(seed); ir = IRON(); o = [box((6, 0.96, 0.3), (0, 0, 0), bevel=0.02, mat=STONE()), bar((5.9, 0.5, 0.75), (0, 0.12, 0.3), mat=CASE())]; x, i = -2.78, 0
    lag, tin = skin("lagging", "#a3a9a8", 0, grime=0.5, dust=0.2, vary=0.3), skin("tin", "#a9adab", 0.6, wear=0.3, grime=0.45, vary=0.25)
    while x < 2.75:
        k = abs(x) / 2.9; big = rnd.random() < 0.22; r = rnd.uniform(0.13, 0.17) if big else rnd.uniform(0.055, 0.095); x += r + 0.012; top = 4.6 + 2.3 * k ** 1.5 + rnd.uniform(-0.35, 0.35); m = rnd.choice((tin, tin, tin, lag, BRASS()))
        if big and rnd.random() < 0.5: o.append(box((r * 2, 0.3, top - 1.05), (x, 0.05, 1.05), bevel=0.012, mat=lag)); o += [bar((r * 2 + 0.03, 0.33, 0.05), (x, 0.05, z), mat=ir) for z in (1.8, 2.9, 4.0)] + [bar((r * 1.4, 0.01, 0.022), (x, -0.105, 1.25 + j * 0.05), mat=VOID()) for j in range(6)]
        else:
            o += [cyl(r, top - 1.3, (x, 0.0, 1.3), bevel=0.012, seg=16, mat=m), cyl(r * 0.45, 0.28, (x, 0.0, 1.03), r2=r, bevel=0, seg=14, mat=ir), cyl(r * 0.8, 0.012, (x, 0, top - 0.004), bevel=0, seg=14, mat=VOID()), bar((r * 1.0, 0.014, 0.09), (x, -r - 0.001, 1.6 + 0.1 * (i % 3)), mat=HOT() if rnd.random() < 0.3 else VOID())]
            if rnd.random() < 0.35: o.append(kit._done(kit.lathe([(r, 0), (r + 0.03, 0), (r + 0.03, 0.06), (r, 0.06)], mat=ir, seg=16), (x, 0, rnd.uniform(3, 4.2))))
        if rnd.random() < 0.4: xx = x; o.append(cyl(0.05, top * 0.9 - 0.9, (xx, 0.3, 0.9), seg=10, mat=ir))
        x += r; i += 1
    for z in (2.2, 3.5): o += [bar((5.95, 0.04, 0.09), (0, -0.19, z), mat=ir), bar((5.95, 0.04, 0.09), (0, 0.4, z), mat=ir)]
    for s in (-1, 1): o += [bar((0.12, 0.7, 6.9), (s * 2.93, 0.1, 0), mat=ir), box((0.24, 0.86, 0.5), (s * 2.88, 0.05, 0.3), bevel=0.02, mat=STONE())]
    for k in range(5): z = 0.36 + k * 0.13; o.append(bar((5.4, 0.012, 0.05), (0, -0.136, z), mat=VOID()))
    for x in (-1.5, 1.5): o += [box((0.5, 0.1, 0.36), (x, -0.18, 0.56), bevel=0.015, mat=PALE())] + [bar((0.05, 0.01, 0.03), (x - 0.15 + j * 0.1, -0.235, 0.8), mat=HOT()) for j in range(4)]
    for k in range(6): a = rnd.uniform(-2.6, 2.6); b = a + rnd.uniform(-1, 1); o += bundle([(a, -0.2, rnd.uniform(2.3, 3.6)), (a, -0.28, 1.6), (b, -0.3, 0.7), (b, -0.55, 0.05), (b + rnd.uniform(-0.8, 0.8), -0.95, 0.03)], 4, rnd, 0.05, (0.01, 0.026), taper=1.2)
    return o


def rackpillar():
    """Two racks high, closed by a slab. What stood on it is gone, its cables are not."""
    rnd = random.Random(3); led = Lights(rnd); o = [box((1.0, 1.0, 0.3), bevel=0.03, mat=STONE()), box((0.7, 0.7, 4.3), (0, 0, 0.3), bevel=0.02, mat=CASE())]
    for face in (0, 1):
        n = Lights(rnd); part = []
        for k in range(2): part += cabinet(0, 0.7, 2.1, rnd, n, 0.15, 0.4, y=-0.42, z0=0.35 + k * 2.18)
        lit = n.make(); j = kit.join(part + lit, "f"); j.data.transform(Matrix.Scale(0.55, 4, (0, 1, 0))); j.data.transform(Matrix.Translation((0, -0.13, 0)))
        if face: j.data.transform(Euler((0, 0, PI / 2)).to_matrix().to_4x4())
        o.append(j)
    clad, seam = skin("clad", "#8b9296", 0.15, grime=0.45, streaks=0.5, wear=0.4, rust=0.25, dust=0.2), lamp("seam", "#a9bde0", 0.42)
    for z in (0.34, 2.58):
        o += [box((0.5, 0.03, 1.98), (-0.12, -0.455, z), bevel=0.012, mat=clad), box((0.16, 0.03, 1.98), (0.33, -0.455, z), bevel=0.012, mat=clad), bar((0.025, 0.012, 1.7), (0.19, -0.462, z + 0.14), mat=seam)] + [bar((0.34, 0.012, 0.022), (-0.12, -0.474, z + 0.2 + i * 0.06), (-20, 0, 0), VOID()) for i in range(7)]
        o += [cyl(0.014, 0.012, (u, -0.472, z + v), (90, 0, 0), bevel=0, seg=6, mat=IRON()) for u in (-0.34, 0.1, 0.38) for v in (0.06, 1.92)]
    o += [box((0.98, 0.98, 0.14), (0, 0, 2.42), bevel=0.02, mat=PALE()), box((1.04, 1.04, 0.18), (0, 0, 4.58), bevel=0.025, mat=PALE()), bar((0.56, 0.56, 0.02), (0, 0, 4.76), mat=IRON()), bar((0.3, 0.3, 0.012), (0, 0, 4.775), mat=VOID())]
    for u in (-0.36, 0.36): o += [cyl(0.022, 0.1, (u, v, 4.75), seg=6, bevel=0.004, mat=IRON()) for v in (-0.36, 0.36)]
    for k in range(3):
        a0 = rnd.uniform(0, 6.28); o += bundle([(0.05 * math.cos(a0), 0.05 * math.sin(a0), 4.7), (0.2 * math.cos(a0 - 0.6), 0.2 * math.sin(a0 - 0.6), 4.98), (0.5 * math.cos(a0 - 0.3), 0.5 * math.sin(a0 - 0.3), 4.92)] + [((0.72 if t < 1 else 0.58) * math.cos(a0 + t * 0.75), (0.72 if t < 1 else 0.58) * math.sin(a0 + t * 0.75), 4.55 - t * 0.62) for t in range(8)] + [(0.8 * math.cos(a0 + 5.6), 0.8 * math.sin(a0 + 5.6), 0.03)], 3, rnd, 0.04, (0.012, 0.03))
    return o


def treepillar():
    """Pipes around a core, cut at the height of the walls, their ends open."""
    rnd = random.Random(8); pale = skin("pipe_pale", "#9aa1a3", 0.25, wear=0.3, grime=0.5, rust=0.3, streaks=0.4, dust=0.2); o = [cyl(0.95, 0.4, seg=8, bevel=0.04, mat=STONE()), cyl(0.8, 0.25, (0, 0, 0.4), seg=8, bevel=0.03, mat=STONE()), cyl(0.5, TALL - 0.35, seg=16, mat=CASE())]
    for i in range(12): a = i * PI / 6; r = 0.6 + 0.04 * (i % 2); w = 0.085 if i % 2 else 0.12; top = TALL + (0.0, 0.05, -0.04, 0.02)[i % 4]; o += [cyl(w, top - 0.6, (r * math.cos(a), r * math.sin(a), 0.6), seg=14, mat=(BRASS(), pale, pale)[i % 3]), cyl(w - 0.022, 0.006, (r * math.cos(a), r * math.sin(a), top), bevel=0, seg=14, mat=VOID())]
    for z in (0.95, 2.7, 4.4, TALL - 0.35): o.append(kit.lathe([(0.62, z), (0.8, z), (0.8, z + 0.13), (0.62, z + 0.13)], mat=IRON(), seg=24))
    for i in range(9): a = -0.9 + i * 0.35 - PI / 4; o.append(box((0.05, 0.03, 0.16), (0.815 * math.cos(a), 0.815 * math.sin(a), 0.93), (0, 0, math.degrees(a) + 90), 0.004, HOT() if i % 3 else LIT()))
    for k in range(9):
        a = 0.35 + k * 0.571 + rnd.uniform(-0.2, 0.2); f = lambda r, z, d=0.0: (r * math.cos(a + d), r * math.sin(a + d), z); b = rnd.uniform(-0.5, 0.5); o += bundle([f(0.72, rnd.uniform(3.4, 5.6)), f(0.78, 2.6, b * 0.3), f(0.86, 1.2, b * 0.6), f(1.0, 0.45, b * 0.8), f(1.25, 0.06, b), f(1.6, 0.03, b * 1.3)], 4, rnd, 0.07, (0.014, 0.036), taper=1.0)
    return o


def walls():
    s = kit.Sheet("art/props/choir_walls", relief_quality=95); y = -90
    for name, make, turn in [("choir_wall_1", lambda: hall(1), 0), ("choir_wall_2", lambda: hall(4), y), ("choir_wall_3", lambda: gateway(3), 0), ("choir_wall_4", lambda: gateway(7), y), ("choir_wall_5", lambda: hall(5, organ=False, windows=True), 0), ("choir_wall_6", lambda: hall(6, organ=False, windows=True), y),
            ("choir_low_wall_1", lambda: lowhall(1), 0), ("choir_low_wall_2", lambda: lowhall(2), y), ("choir_wall_short_1", lambda: hall(11, -1.5, 1.5), 0), ("choir_wall_short_2", lambda: hall(12, -1.5, 1.5), y), ("choir_low_wall_short_1", lambda: lowhall(3, 6), 0), ("choir_low_wall_short_2", lambda: lowhall(4, 6), y), ("choir_corner", lambda: [box((0.52, 0.52, TALL + 0.05), (-0.25, 0.25, 0), bevel=0.015, mat=STONE()), box((0.6, 0.6, 0.55), (-0.25, 0.25, 0), bevel=0.02, mat=STONE())], 0), ("choir_low_corner", lambda: [box((0.52, 0.52, 0.98), (0.25, -0.25, 0), bevel=0.015, mat=STONE()), bar((0.3, 0.3, 0.02), (0.25, -0.25, 0.98), mat=IRON())], 0),
            ("choir_pipes_1", lambda: pipes(2), 0), ("choir_pipes_2", lambda: pipes(9), y)]:
        o = make(); s.still(name, o, turn=turn); kit.drop(*o)
    s.save()


def pillars():
    s = kit.Sheet("art/props/choir_pillars", relief_quality=95)
    for name, make in (("choir_pillar_1", rackpillar), ("choir_pillar_2", treepillar)): o = make(); s.still(name, o); kit.drop(*o)
    s.save()


# ---------------------------------------------------------------- cables

def root(points, n, rnd, spread, r=(0.014, 0.045), taper=0.5): return bundle(points, n, rnd, spread, r, taper=taper)


def cables():
    s = kit.Sheet("art/props/choir_cables"); rnd = random.Random(2)
    def along(seed):
        q = random.Random(seed); o = []
        for y in (-0.22, 0.0, 0.2): o += root([(-2.3, y + q.uniform(-0.3, 0.3), 0.05), (-1.2, y + q.uniform(-0.2, 0.2), 0.08), (0, y, 0.1), (1.2, y + q.uniform(-0.25, 0.25), 0.07), (2.3, y + q.uniform(-0.4, 0.4), 0.04)], 6, q, 0.12)
        for k in range(5): x = q.uniform(-1.6, 1.4); side = q.choice((-1, 1)); o += root([(x, 0, 0.08), (x + 0.4, side * 0.35, 0.05), (x + 0.7, side * 0.8, 0.03), (x + q.uniform(0.7, 1.5), side * q.uniform(1.0, 1.4), 0.02)], 3, q, 0.05, (0.01, 0.028))
        return o
    def knot():
        q = random.Random(9); o = []
        for k in range(9):
            a = q.uniform(0, 6.28); pts = [(0.75 * math.cos(a + t) * (1 - 0.07 * t), 0.75 * math.sin(a + t) * (1 - 0.07 * t), 0.08 + 0.1 * t + 0.1 * math.sin(3 * t + k)) for t in [i * 0.8 for i in range(8)]]; o += root(pts, 4, q, 0.1)
        for k in range(12): a = k * 0.52 + q.uniform(-0.2, 0.2); o += root([(0.4 * math.cos(a), 0.4 * math.sin(a), 0.7), (0.85 * math.cos(a), 0.85 * math.sin(a), 0.4), (1.15 * math.cos(a + 0.2), 1.15 * math.sin(a + 0.2), 0.05), (1.75 * math.cos(a + 0.4), 1.75 * math.sin(a + 0.4), 0.02)], 3, q, 0.07)
        return o + [box((0.5, 0.42, 0.34), (0.1, -0.1, 0.62), (12, -9, 30), 0.02, CASE()), bar((0.02, 0.004, 0.18), (0.05, -0.36, 0.7), (12, -9, 30), HOT())]
    def trunk():
        q = random.Random(4); o = root([(-2.0, 0.1, 0.05), (-1.4, 0.1, 0.35), (-0.6, 0.0, 0.75), (0.3, -0.05, 0.72), (1.1, 0.05, 0.4), (1.9, -0.1, 0.05)], 34, q, 0.3, (0.02, 0.055), 0)
        for k in range(12): x = q.uniform(-1.3, 1.3); d = q.choice((-1, -1, 1)); o += root([(x, 0, 0.8 - abs(x) * 0.3), (x + q.uniform(-0.2, 0.2), d * 0.36, 0.5 - abs(x) * 0.15), (x + q.uniform(-0.3, 0.3), d * 0.55, 0.05), (x + q.uniform(-0.9, 0.9), d * q.uniform(0.9, 1.4), 0.02)], 3, q, 0.05)
        for x in (-0.75, 0.55): o.append(kit._done(kit.lathe([(0.36, -0.05), (0.4, -0.05), (0.4, 0.05), (0.36, 0.05)], mat=IRON()), (x, 0, 0.6), (0, 90, 0)))
        return o + [box((0.18, 0.1, 0.26), (0.4, -0.42, 0.55), (10, 0, 5), 0.015, CASE()), bar((0.03, 0.01, 0.14), (0.4, -0.48, 0.6), (10, 0, 5), HOT())]
    def star():
        q = random.Random(12); o = []
        for k in range(17): a = k * 0.3696 + q.uniform(-0.15, 0.15); b = q.uniform(-0.6, 0.6); R = q.uniform(1.4, 2.4); o += root([(0.1 * math.cos(a), 0.1 * math.sin(a), 0.22), (0.45 * math.cos(a), 0.45 * math.sin(a), 0.12), (R * 0.5 * math.cos(a + b * 0.4), R * 0.5 * math.sin(a + b * 0.4), 0.04), (R * math.cos(a + b), R * math.sin(a + b), 0.02)], 4, q, 0.06, (0.012, 0.036), 1.2)
        return o + [cyl(0.42, 0.1, bevel=0.03, seg=24, mat=IRON()), cyl(0.3, 0.2, bevel=0.03, seg=24, mat=CASE()), kit._done(kit.lathe([(0.31, 0), (0.33, 0.012), (0.31, 0.024)], mat=HOT()), (0, 0, 0.16))]
    def riser(seed=15, lean=0.0):
        """A trunk of cables that opens at the top and hangs its ends down again, some of them still lit."""
        q = random.Random(seed); top = 2.35 - lean * 0.35; at = lambda z: (lean * 0.30 * z * z / 4, 0.03 * math.sin(z * 2.2)); o = root([(*at(z), z) for z in (0.05, 0.7, 1.4, top)], 30, q, 0.24, (0.02, 0.05), 0.0)
        for k in range(15): a = k * 0.42 + q.uniform(-0.1, 0.1); c, n = math.cos(a), math.sin(a); R = q.uniform(0.9, 1.35); o += root([(0.2 * c, 0.2 * n, 1.2), (0.28 * c, 0.28 * n, 0.5), (0.5 * c, 0.5 * n, 0.07), (R * math.cos(a + 0.4), R * math.sin(a + 0.4), 0.02)], 3, q, 0.06, (0.014, 0.04), 1)
        for z in (0.7, 1.55): o.append(kit._done(kit.lathe([(0.27, 0), (0.33, 0), (0.33, 0.08), (0.27, 0.08)], mat=IRON()), (*at(z), z), (0, lean * 9 * z, 0)))
        x0, y0 = at(top); hot, lit = HOT(), LIT()
        for k in range(74):
            a = q.uniform(-1.9, 1.9) * (0.75 if lean else 1.0) if lean else q.uniform(0, 2 * PI); c, n = math.cos(a), math.sin(a); R = q.uniform(0.35, 1.25) * (1 + 0.25 * lean); up = q.uniform(0.25, 1.05) * (1 - 0.4 * lean); end = max(0.35, top + up - q.uniform(0.7, 2.3)); r = q.uniform(0.008, 0.026); w = lambda: q.uniform(-0.06, 0.06)
            pts = [(x0 + 0.17 * c, y0 + 0.17 * n, top - 0.5), (x0 + 0.2 * c, y0 + 0.2 * n, top), (x0 + (0.2 + R * 0.25) * c + w(), y0 + (0.2 + R * 0.25) * n + w(), top + up * 0.8), (x0 + (0.2 + R * 0.62) * c + w(), y0 + (0.2 + R * 0.62) * n + w(), top + up), (x0 + (0.2 + R * 0.92) * c + w(), y0 + (0.2 + R * 0.92) * n + w(), top + up * 0.55), (x0 + (0.2 + R) * c, y0 + (0.2 + R) * n, (top + end) / 2), (x0 + (0.2 + R) * c + w() * 0.6, y0 + (0.2 + R) * n + w() * 0.6, end)]
            o.append(pipe(pts, r, wire(q), seg=6)); t = q.random()
            if t < 0.5: o.append(cyl(r * 1.7, 0.06, (*pts[-1][:2], end - 0.055), seg=8, mat=CASE()))
            if t < 0.2: o.append(kit.ball(r * 1.25 + 0.004, (*pts[-1][:2], end - 0.062), mat=lit if t < 0.03 else hot))
        return o
    for name, make, turn in [("cable_root_1", lambda: along(1), 0), ("cable_root_2", lambda: along(5), -90), ("cable_root_3", knot, 0), ("cable_root_4", trunk, 0), ("cable_root_5", star, 0), ("cable_root_6", riser, 0), ("cable_root_7", lambda: riser(28, 1.0), 0)]: o = make(); s.still(name, o, turn=turn); kit.drop(*o)
    s.save()


def fading(name, color, lo, hi):
    if name in M: return M[name]
    m = kit.paint(name, rgb(color)); p, t = kit.principled(m), Tree(m); t.put(p.inputs["Alpha"], t.node("MapRange", _0=t.xyz(t.node("NewGeometry", 0), 2), _1=hi, _2=lo, _3=0.0, _4=1.0)); M[name] = m; return m


def curtain(seed, width=4.0, n=74, round_=False):
    rnd = random.Random(seed); mats = [fading(f"fade_{k}", c, 5.4, 7.0) for k, c in WIRES[2:]]; o = []
    for i in range(n):
        if round_: a = rnd.uniform(0, 6.28); d = 0.5 * math.sqrt(rnd.random()); x, y, low = d * math.cos(a), d * math.sin(a), 1.9 + 1.2 * rnd.random() ** 1.5
        else: x = (i + 0.5) / n * width - width / 2 + rnd.uniform(-0.05, 0.05); y = rnd.uniform(-0.12, 0.12); low = 2.1 + 0.9 * math.sin(x * 1.3 + seed) + rnd.uniform(-0.5, 1.4)
        r = rnd.uniform(0.01, 0.026); lean = rnd.uniform(-0.12, 0.12); low = max(1.5 if round_ else 0.5, low); mat = rnd.choice(mats); f = 0.45 if round_ else 1.0
        o.append(pipe([(x * f, y * f, 7.0), (x * (f + 0.1) + lean * 0.4, y * f, 5.2), (x + lean, y + 0.02, (low + 5) / 2), (x + lean * 0.7, y, low)], r, mat, seg=5))
        if rnd.random() < 0.4: o.append(box((r * 3, r * 2.2, 0.07), (x + lean * 0.7, y, low - 0.06), bevel=0.004, mat=PALE()))
        if rnd.random() < 0.16: o.append(bar((0.02, 0.02, 0.03), (x + lean * 0.7, y - 0.004, low - 0.09), mat=HOT() if rnd.random() < 0.6 else LIT()))
    for k in range(3 if not round_ else 1):
        if round_: o += [box((0.5, 0.4, 0.3), (0, 0, 1.9), (0, 7, 25), 0.02, CASE()), bar((0.3, 0.01, 0.03), (0.09, -0.21, 2.02), (0, 7, 25), HOT())]; break
        a, b = sorted((rnd.uniform(-1.9, 1.9), rnd.uniform(-1.9, 1.9))); o.append(pipe([(a, 0, 5.6), ((a + b) / 2, -0.05, rnd.uniform(2.2, 3.4)), (b, 0, 5.6)], 0.02, mats[0]))
    return o


def arch(seed):
    """Two cable ladders that meet like the rib of a vault, 8 m apart."""
    rnd = random.Random(seed); ir, pl = IRON(), PALE(); o = []; R = 7.6; cx = 4.0 - R; end = math.acos(-cx / R) if cx < 0 else 0
    curve = [(4.0, 2.6)] + [(cx + R * math.cos(a), 2.6 + 0.66 * R * math.sin(a)) for a in [end * i / 14 for i in range(1, 15)]]
    for s in (-1, 1):
        o += [box((0.9, 0.9, 0.35), (s * 4, 0, 0), bevel=0.03, mat=STONE()), box((0.62, 0.62, 0.5), (s * 4, 0, 0.35), bevel=0.02, mat=CASE())]
        for y in (-0.2, 0.2): o.append(bar((0.1, 0.07, 2.4), (s * 4, y, 0.3), mat=ir)); o += [pipe([(s * x, y, z) for x, z in curve], 0.045, ir, False, seg=8), pipe([(s * (x - 0.22), y, z - 0.12) for x, z in curve], 0.022, pl, False, seg=6)]
        for (x0, z0), (x1, z1) in zip(curve, curve[1:]):
            for t in (0.25, 0.75): x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t; o.append(pipe([(s * x, -0.2, z), (s * x, 0.2, z)], 0.016, pl, False, seg=4)); o.append(pipe([(s * x, -0.2 if t < 0.5 else 0.2, z), (s * (x - 0.22), -0.2 if t < 0.5 else 0.2, z - 0.12)], 0.012, pl, False, seg=4))
        o += bundle([(s * (x + 0.05), 0, z + 0.07) for x, z in curve[::-2]] + [(s * 4.02, -0.05, 1.5), (s * 4.0, -0.35, 0.5), (s * 3.9, -0.7, 0.05), (s * 3.6, -1.1, 0.02)], 9, rnd, 0.13, (0.014, 0.034), False)
        for k in range(4): i = rnd.randint(4, 12); x, z = curve[i]; o.append(pipe([(s * x, 0.1, z), (s * (x - 0.3), 0.05, z - rnd.uniform(0.6, 1.1)), (s * (x - 0.9), 0.05, curve[min(14, i + 2)][1] - 0.05)], 0.014, wire(rnd)))
        for z in (0.45, 0.55, 0.65): o.append(bar((0.3, 0.01, 0.025), (s * 4, -0.316, z), mat=HOT()))
        o.append(bar((0.01, 0.3, 0.025), (s * 4 + 0.316, 0, 0.6), mat=HOT()))
    top = curve[-1][1]; o += [box((0.3, 0.6, 0.3), (0, 0, top - 0.15), bevel=0.03, mat=ir), pipe([(0, 0, top - 0.1), (0, 0, top - 0.8)], 0.02, BLACK(), False), cyl(0.3, 0.16, (0, 0, top - 0.95), r2=0.08, mat=ir), cyl(0.24, 0.03, (0, 0, top - 0.975), mat=LIT())]
    return o


def shaft(name, color, seed):
    """Light that falls from a hole in the roof, drawn on an upright sheet that faces the viewer."""
    m = kit.paint(name, rgb(color), glow=1); m["ao"] = 0; p, t = kit.principled(m), Tree(m); pos = t.node("TexCoord", 3); z = t.xyz(pos, 2); side = t.mul(t.math("ADD", t.xyz(pos, 0), t.xyz(pos, 1)), 0.7071)
    half = t.math("ADD", 0.55, t.mul(t.math("SUBTRACT", 7.0, z), 0.13)); u = t.math("DIVIDE", side, half); soft = t.math("SUBTRACT", 1.0, t.ramp(t.math("ABSOLUTE", u), 0.0, 0.95))
    ray = t.math("ADD", 0.35, t.mul(t.ramp(t.noise(t.node("CombineXYZ", _0=t.mul(u, 2.6), _1=seed, _2=t.mul(z, 0.05)), 1.6, 3.0, 0.55), 0.25, 0.75), 0.65)); down = t.mul(t.node("MapRange", _0=z, _1=0.0, _2=5.0, _3=0.5, _4=1.0), t.ramp(t.math("ADD", z, t.mul(t.mul(u, u), 1.5)), 7.0, 3.2)); down = t.mul(down, t.ramp(t.math("SUBTRACT", z, t.mul(t.mul(u, u), 0.55)), 0.0, 1.5)); motes = t.math("ADD", 0.8, t.mul(t.noise(pos, 5.0), 0.4))
    full = t.mul(t.mul(t.mul(soft, ray), t.mul(down, motes)), 1.25)
    t.put(p.inputs["Alpha"], t.mul(full, 0.24)); t.put(p.inputs["Emission Strength"], t.mul(t.math("POWER", full, 0.25), 0.55)); return [kit._mesh("shaft", [(-1.2, -1.2, 0.0), (1.2, 1.2, 0.0), (1.2, 1.2, 7.0), (-1.2, -1.2, 7.0)], [(0, 1, 2, 3)], m)]


def hangings():
    s = kit.Sheet("art/props/choir_hangings", relief_quality=90)
    for name, make, turn in [("cable_curtain_1", lambda: curtain(1), 0), ("cable_curtain_2", lambda: curtain(4), -90), ("cable_curtain_3", lambda: curtain(7, n=60, round_=True), 0), ("choir_arch_1", lambda: arch(1), 0), ("choir_arch_2", lambda: arch(6), -90), ("light_shaft_1", lambda: shaft("shaft_w", "#cfdcf2", 1.7), 0), ("light_shaft_2", lambda: shaft("shaft_r", "#e0402c", 6.1), 0)]: o = make(); s.still(name, o, turn=turn); kit.drop(*o)
    s.save()


# ---------------------------------------------------------------- the altar

def INK(): return lamp("ink", "#14171b", 0)
def GLYPH(): return lamp("glyph", "#c9d8ee", 0.95)
def BLOOD(): return lamp("glyph_red", "#e8402c", 0.95)

def screen(w, h, kind, rnd, at=(0, 0, 0), turn=0.0, tip=0.0):
    """A screen centred on its bottom edge, facing -Y."""
    glass = skin("glass_dark", "#23272c", grime=0.3, vary=0.3); o = [box((w + 0.09, 0.1, h + 0.09), (0, 0.06, -0.045), bevel=0.02, mat=IRON()), bar((w, 0.01, h), (0, 0.006, 0), mat=glass), box((w * 0.5, 0.16, h * 0.5), (0, 0.18, h * 0.25), bevel=0.02, mat=CASE())]; y = -0.004; g, r = [], []
    def put(x, z, a, b, red=False): (r if red else g).append(((x, y, z), (a, 0, 0), (0, 0, b)))
    def line(pts, t, red=False):
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]): (r if red else g).append(((x0, y, z0 - t / 2), (x1 - x0, 0, z1 - z0), (0, 0, t)))
    if kind == "sign":
        nx, ny = 5, 8; tones = [lamp(f"sheet{i}", c, g_) for i, (c, g_) in enumerate((("#b4c3d8", 0.8), ("#a9b8cd", 0.72), ("#9aa9be", 0.62), ("#56606d", 0.3)))]; ink = INK()
        o += [bar((w * 0.94 / nx - 0.006, 0.004, h * 0.95 / ny - 0.006), (w * 0.94 * ((i + 0.5) / nx - 0.5), -0.001, h * (0.025 + 0.95 * j / ny) + 0.003), mat=tones[3 if (i, j) in ((4, 0), (0, 7)) else rnd.choice((0, 0, 1, 1, 2))]) for i in range(nx) for j in range(ny)]
        o.append(quads([((-w * 0.47, -0.0045, h * 0.03 + k * 0.035), (w * 0.94, 0, 0), (0, 0, 0.006)) for k in range(int(h * 0.94 / 0.035))], lamp("scan", "#8a98ac", 0.55)))
        for t, size, z in (("CONSIGNMENT", 0.17, 0.90), ("40 000", 0.52, 0.76), ("CONSIGNEE ABSENT", 0.155, 0.635), ("SIGNATURE", 0.27, 0.36), ("REQUIRED", 0.27, 0.275)): o.append(text(t, size * w / 2.2, (0, -0.006, h * z), ink))
        o += [bar((w * 0.78, 0.004, 0.016), (0, -0.006, h * 0.12), mat=ink), text("X", 0.24, (-w * 0.34, -0.006, h * 0.155), lamp("ink_red", "#a02418", 0.5)), bar((w * 0.8, 0.004, 0.012), (0, -0.006, h * 0.58), mat=ink)]
        o.append(quads([((-w * 0.4, -0.0075, h * (0.43 + 0.022 * i)), (w * rnd.uniform(0.35, 0.8), 0, 0), (0, 0, 0.016)) for i in range(6)], ink))
    elif kind == "wave":
        for k in range(7): base = h * (0.14 + 0.12 * k); a = h * 0.045; line([(-w * 0.45 + w * 0.9 * i / 60, base + a * math.sin(i * 0.32 * (1 + k * 0.21) + k) * math.sin(i * 0.05 + k * 0.7)) for i in range(61)], 0.012, k == 3)
    elif kind == "log":
        z = h * 0.94
        while z > h * 0.06: x = -w * 0.44; n = rnd.randint(2, 6); red = rnd.random() < 0.1; [put(x + sum(q[:i]) , z, q[i] * 0.85, 0.022, red) for q in [[rnd.uniform(0.04, w * 0.2) for _ in range(n)]] for i in range(n) if x + sum(q[:i + 1]) < w * 0.44]; z -= 0.05
    elif kind == "grid":
        for i in range(int(w / 0.075)):
            for j in range(int(h / 0.075)):
                if rnd.random() < 0.62: put(-w * 0.46 + i * 0.073 * w / (int(w / 0.075) * 0.075 + 0.01), h * 0.04 + j * 0.073 * h / (int(h / 0.075) * 0.075 + 0.01), 0.05, 0.05, rnd.random() < 0.12)
    elif kind == "count": o += [text("1411", h * 0.3, (0, -0.006, h * 0.62), BLOOD()), text("NO ONE HOME", h * 0.085, (0, -0.006, h * 0.36), GLYPH())]; [put(-w * 0.4 + i * w * 0.082, h * 0.12, w * 0.05, h * 0.1, i > 6) for i in range(10)]
    elif kind == "dead":
        for k in range(9): a = rnd.uniform(0, 6.28); L = rnd.uniform(0.15, 0.5) * h; line([(w * 0.1, h * 0.6), (max(-w / 2, min(w / 2, w * 0.1 + L * 0.5 * math.cos(a))), max(0, min(h, h * 0.6 + L * 0.5 * math.sin(a + 0.2)))), (max(-w / 2, min(w / 2, w * 0.1 + L * math.cos(a))), max(0, min(h, h * 0.6 + L * math.sin(a))))], 0.004)
        o.append(bar((w, 0.005, 0.02), (0, -0.002, h * 0.22), mat=GLYPH()))
    if g: o.append(quads(g, GLYPH()))
    if r: o.append(quads(r, BLOOD()))
    j = kit.join(o, "screen"); j.data.transform(Matrix.Translation(at) @ Euler((math.radians(tip), 0, math.radians(turn))).to_matrix().to_4x4()); return j


def great():
    rnd = random.Random(1); ir = IRON(); o = [box((8.0, 1.4, 0.16), (0, 0.25, 0), bevel=0.02, mat=STONE()), box((6.6, 1.1, 0.16), (0, 0.35, 0.16), bevel=0.02, mat=STONE())]
    for x in (-3.4, -2.2, -1.25, 1.25, 2.2, 3.4):
        top = 6.0 if abs(x) < 2 else 5.0 if abs(x) < 3 else 3.9
        for y in (0.45, 0.85): o.append(bar((0.09, 0.09, top - 0.2), (x, y, 0.2), mat=ir))
        for k in range(int(top / 0.7)): o.append(pipe([(x, 0.45, 0.3 + k * 0.7), (x, 0.85, 0.95 + k * 0.7)], 0.018, ir, False, seg=4))
    for z in (1.6, 3.7, 5.6): o.append(bar((6.9 if z < 3 else 4.6 if z < 5 else 2.7, 0.08, 0.1), (0, 0.45, z), mat=ir))
    o += [screen(2.2, 3.5, "sign", rnd, (0, 0.14, 1.95)), screen(1.15, 2.5, "log", rnd, (-1.86, 0.06, 2.3), 10), screen(1.15, 2.5, "wave", rnd, (1.86, 0.06, 2.3), -10), screen(1.05, 1.6, "grid", rnd, (-2.98, -0.2, 2.2), 20), screen(1.05, 1.6, "count", rnd, (2.98, -0.2, 2.2), -20), screen(1.0, 0.62, "dead", rnd, (-2.9, -0.2, 1.45), 20, -6), screen(1.0, 0.62, "log", rnd, (2.9, -0.2, 1.45), -20, -6), screen(0.8, 0.5, "wave", rnd, (-1.8, 0.1, 5.0), 9, 8), screen(0.8, 0.5, "dead", rnd, (1.8, 0.1, 5.0), -9, 8)]
    for r, mat, t in ((1.72, ir, 0.05), (1.62, HOT(), 0.018), (1.95, BRASS(), 0.03)): o.append(pipe([(r * math.cos(a), 0.36, 4.55 + r * math.sin(a)) for a in [-0.15 + (PI + 0.3) * i / 36 for i in range(37)]], t, mat, False, seg=8))
    for i in range(19): a = -0.1 + (PI + 0.2) * i / 18; long = 0.3 if i % 2 else 0.55; o.append(pipe([(1.95 * math.cos(a), 0.36, 4.55 + 1.95 * math.sin(a)), ((1.95 + long) * math.cos(a), 0.36, 4.55 + (1.95 + long) * math.sin(a))], 0.016, BRASS(), False, seg=6))
    led = Lights(rnd)
    for i in range(6): x = -2.75 + i * 1.1; o.append(box((1.06, 0.62, 0.95), (x, 0.32, 0.3), bevel=0.02, mat=CASE())); o.append(box((1.04, 0.42, 0.05), (x, -0.06, 1.12), (24, 0, 0), 0.01, PALE())); o += [bar((0.05, 0.03, 0.012), (x - 0.42 + (k % 9) * 0.1, -0.16 + (k // 9) * 0.075, 1.125 + (k // 9) * 0.034), (24, 0, 0), VOID() if rnd.random() < 0.8 else HOT() if rnd.random() < 0.5 else LIT()) for k in range(36)]; [led.add((x - 0.42 + k * 0.07, 0.004, 0.95), (0.035, 0, 0), (0, 0, 0.018), True) for k in range(13)]
    o += led.make()
    for k in range(16):
        x = rnd.choice((-1, 1)) * rnd.uniform(0.4, 3.5); z = rnd.uniform(1.6, 5.4) if abs(x) < 2.3 else rnd.uniform(1.5, 3.8); e = x + rnd.uniform(-0.4, 0.4); o += bundle([(x, 0.5, z), (x, 0.15, z * 0.6 + 0.2) if z < 2 else (x, 0.62, z * 0.6), (e, 0.6 if z > 2 else -0.1, 1.15), (e, -0.1, 0.9), (e, -0.28, 0.35), (e + rnd.uniform(-0.3, 0.3), -0.55, 0.05), (e + rnd.uniform(-0.8, 0.8), rnd.uniform(-1.5, -0.8), 0.03)], 5, rnd, 0.08, (0.012, 0.034), taper=1.2)
    for s in (-1, 1): o += bundle([(s * 1.0, 0.6, 6.0), (s * 1.6, 0.62, 5.9), (s * 2.6, 0.6, 5.1), (s * 3.4, 0.6, 3.95), (s * 3.75, 0.5, 2.0), (s * 3.8, 0.3, 0.4), (s * 3.9, -0.4, 0.05), (s * 3.5, -1.1, 0.03)], 14, rnd, 0.15, (0.014, 0.036))
    return o


def shrine():
    rnd = random.Random(5); tv = kit.ph_model("television_02"); kit.weather(tv, dust=0.4, grime=0.5); o = [box((2.9, 0.9, 0.2), (0, 0.0, 0), bevel=0.02, mat=STONE())]; z = 0.2; rows = (5, 4, 4, 3, 1)
    for r, n in enumerate(rows):
        k = 1.36 + 0.1 * (r % 2)
        for i in range(n):
            x = (i - (n - 1) / 2) * 0.6 + rnd.uniform(-0.03, 0.03); turn = rnd.uniform(-9, 9); y = rnd.uniform(-0.04, 0.06) + 0.05 * r; o.append(inst(tv, (x, y, z), turn, k)); on = rnd.random()
            face = lamp("tv_w", "#aebfd8", 0.75) if on < 0.36 else lamp("tv_r", "#b03424", 0.8) if on < 0.55 else None
            if face:
                c, n_ = math.cos(math.radians(turn)), math.sin(math.radians(turn)); w, h = 0.25 * k, 0.185 * k; q = (x + n_ * 0.128 * k - c * w * 0.56, y - c * 0.128 * k - n_ * w * 0.56, z + 0.16 * k)
                o.append(quads([(tuple(q[j] + (0, 0, a * h / 9)[j] for j in range(3)), (c * w, n_ * w, 0), (0, 0, h / 9 * 0.74)) for a in range(9)], face))
        z += 0.405 * k
    o += bundle([(-1.4, 0.2, 2.2), (-0.8, 0.0, 2.55), (0.1, -0.12, 2.95), (0.9, 0.0, 2.4), (1.5, 0.1, 1.6), (1.55, -0.1, 0.4), (1.3, -0.7, 0.03)], 10, rnd, 0.1, (0.01, 0.024), False)
    for k in range(8): x = rnd.uniform(-1.3, 1.3); o += bundle([(x, 0.2, rnd.uniform(0.9, 2.2)), (x + 0.1, -0.25, 0.7), (x, -0.42, 0.25), (x + rnd.uniform(-0.3, 0.3), -0.7, 0.03), (x + rnd.uniform(-0.8, 0.8), -1.1, 0.02)], 3, rnd, 0.05, (0.008, 0.02), taper=1.5)
    return o + votives([(-0.9, -0.62), (-0.65, -0.7), (0.2, -0.75), (0.45, -0.62), (1.0, -0.7)], rnd, "amber")


def last():
    rnd = random.Random(2); o = [box((1.8, 0.9, 0.12), (0, 0.05, 0), bevel=0.02, mat=STONE()), box((0.7, 0.42, 0.72), (0, 0.15, 0.12), bevel=0.03, mat=CASE()), box((1.7, 0.72, 0.07), (0, 0.06, 0.84), (7, 0, 0), 0.02, IRON())]
    o += [box((0.46, 0.2, 0.36), (-0.1, 0.33, 0.96), bevel=0.04, mat=PALE()), bar((0.46, 0.17, 0.022), (-0.1, -0.13, 0.885), (7, 0, 0), PALE()), screen(0.52, 0.38, "blank", rnd, (-0.1, 0.1, 0.99), 0, -10)]
    s = Matrix.Translation((-0.1, 0.1, 0.99)) @ Euler((math.radians(-10), 0, 0)).to_matrix().to_4x4()
    for t, size, z, m in (("SIGN FOR", 0.062, 0.3, GLYPH()), ("40 000", 0.12, 0.2, GLYPH()), ("NAME:", 0.055, 0.075, BLOOD())): a = text(t, size, (0, -0.008, z) if t != "NAME:" else (-0.13, -0.008, z), m); a.data.transform(s); o.append(a)
    a = bar((0.03, 0.004, 0.05), (0.0, -0.008, 0.05), mat=GLYPH()); a.data.transform(s); o.append(a)
    for j in range(4): o += [bar((0.027, 0.028, 0.01), (-0.3 + i * 0.033, -0.19 + j * 0.036, 0.9 + j * 0.0045), (7, 0, 0), CASE()) for i in range(13)]
    o += [box((0.34, 0.26, 0.03), (0.52, -0.08, 0.9), (10, 0, -6), 0.01, CASE()), bar((0.29, 0.2, 0.004), (0.52, -0.08, 0.931), (10, 0, -6), lamp("sheet0", "#b4c3d8", 0.8)), bar((0.22, 0.006, 0.003), (0.52, -0.13, 0.928), (10, 0, -6), INK()), pipe([(0.62, -0.02, 0.97), (0.56, -0.12, 0.95)], 0.007, BLACK(), False), pipe([(0.62, -0.02, 0.97), (0.75, 0.1, 0.97), (0.8, 0.0, 0.9), (0.74, 0.12, 0.88)], 0.005, BLACK())]
    o += [box((0.16, 0.2, 0.2), (-0.66, 0.0, 0.88), bevel=0.02, mat=skin("ticket", "#7a2c22", grime=0.4)), bar((0.07, 0.002, 0.13), (-0.66, -0.105, 0.86), mat=skin("paper", "#a09b8c")), text("0", 0.05, (-0.66, -0.108, 0.93), INK())]
    o += [box((1.25, 0.12, 2.3), (0, 0.52, 0.1), bevel=0.025, mat=CASE()), box((1.35, 0.16, 0.12), (0, 0.52, 2.36), bevel=0.02, mat=IRON()), bar((0.03, 0.01, 0.95), (-0.1, 0.455, 1.38), mat=LIT())] + [bar((0.05, 0.012, 2.2), (x_, 0.455, 0.14), mat=IRON()) for x_ in (-0.58, 0.58)] + [bar((0.34, 0.01, 0.018), (sx * 0.34 - 0.02, 0.455, 1.42 + j * 0.06), mat=VOID() if (j + sx) % 5 else HOT()) for sx in (-1, 1) for j in range(14)]
    for k in range(7): x = rnd.uniform(-0.3, 0.3); o += bundle([(x, 0.4, 2.2), (x * 1.6, 0.62, 2.45), (x * 1.8, 0.64, 1.2)] if k < 3 else [(x, 0.36, 0.7), (x, 0.5, 0.4), (x + rnd.uniform(-0.2, 0.2), 0.62, 0.05), (x + rnd.uniform(-1.2, 1.2), rnd.uniform(0.6, 1.1), 0.02)], 3, rnd, 0.05, (0.01, 0.024), taper=1)
    return o + votives([(-0.8, -0.34), (0.82, -0.36)], rnd, "amber")


def altar():
    s = kit.Sheet("art/props/choir_altar", relief_quality=92)
    for name, make in (("altar_screen_1", great), ("altar_screen_2", shrine), ("terminal_last", last)): o = make(); s.still(name, o); kit.drop(*o)
    s.save()


# ---------------------------------------------------------------- the floor

def votives(spots, rnd, tone="amber", r=0.034, tall=(0.05, 0.24), dead=0.0):
    """Status lamps set in jars, the way people set candles. `dead` is the share that no longer burns."""
    hot = lamp("amber", "#ffab3d") if tone == "amber" else LIT() if tone == "white" else HOT(); shade = {"amber": "#8a5a26", "white": "#7f8894", "red": "#7a2418"}[tone]; wax = lamp(f"wax_{tone}", shade, 0.35 if tone != "white" else 0.2); cold = skin(f"cold_{tone}", shade, vary=0.25, grime=0.4); o = []
    for x, y, *z in spots:
        z = z[0] if z else 0; h = rnd.uniform(*tall); out = rnd.random() < dead; o += [cyl(r * 1.25, 0.03, (x, y, z), seg=12, mat=IRON()), cyl(r, h, (x, y, z + 0.02), bevel=0.004, seg=12, mat=cold if out else wax), cyl(r * 0.42, 0.03, (x, y, z + h + 0.02), r2=r * 0.15, bevel=0, seg=8, mat=VOID() if out else hot)]
    return o


def puddle(x, y, r, rnd, tone="#8f959c", z=0.0, n=9):
    """Wax that ran and set."""
    m = skin("puddle" + tone, tone, vary=0.3, grime=0.35)
    def spill(k, q=rnd.uniform(0, 99)): return kit.grid(lambda u, v: (x + r * v * (0.75 + 0.5 * kit.noise3(math.cos(2 * PI * u) * 1.6, math.sin(2 * PI * u) * 1.6, q + k)) * math.cos(2 * PI * u) * 1.25, y + r * v * (0.75 + 0.5 * kit.noise3(math.cos(2 * PI * u) * 1.6, math.sin(2 * PI * u) * 1.6, q + k)) * math.sin(2 * PI * u), z + 0.022 * (1 - v ** 3) + 0.004), 40, 8, 0, m)
    return [spill(0)] + [cyl(r * 0.16, 0.03, (x + r * rnd.uniform(-0.6, 0.6), y + r * rnd.uniform(-0.45, 0.45), z), r2=r * 0.07, bevel=0.004, seg=14, mat=m) for _ in range(n // 3)]


def pews(seed, tumbled=False):
    rnd = random.Random(seed); o = []
    for i in range(4):
        x = -1.5 + i; seat = rnd.choice(("#5c636a", "#665b5e", "#57625f", "#6d675d"))
        if tumbled and i in (1, 3): o += chair((x + 0.1, 0.1 if i == 1 else -0.2, 0.3), rnd.uniform(20, 160), i == 1, 82, seat); o[-1].data.transform(Matrix.Translation((0, 0, max(0, -min(v.co.z for v in o[-1].data.vertices)))))
        else: o += chair((x + rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06), 0), 90 + rnd.uniform(-9, 9) + (40 if tumbled else 0), True, 0, seat)
        o += bundle([(x, -0.32, 0.6), (x + 0.05, -0.4, 0.2), (x + 0.2, -0.42, 0.02), (x + 0.6, -0.36, 0.02), (x + 1.0, -0.45, 0.02)], 2, rnd, 0.03, (0.006, 0.01))
    if tumbled: o += [quads([((rnd.uniform(-1.9, 1.9), rnd.uniform(-0.8, 0.8), 0.008), (0.2 * math.cos(a), 0.2 * math.sin(a), 0), (-0.27 * math.sin(a), 0.27 * math.cos(a), 0.01)) for a in [rnd.uniform(0, 6) for _ in range(14)]], skin("paper", "#a09b8c", grime=0.3))]
    return o


def tower():
    rnd = random.Random(6); shell = skin("shell", "#657075", 0.2, 0.4, streaks=0.8, rust=0.36, grime=0.6, frost=0.2); st = IRON(); o = [box((3.0, 3.0, 0.3), bevel=0.04, mat=STONE()), cyl(1.25, 3.9, (0, 0, 0.55), seg=48, bevel=0.05, mat=shell), cyl(1.32, 0.3, (0, 0, 0.3), seg=48, mat=st), cyl(1.25, 0.5, (0, 0, 4.4), r2=1.05, seg=48, bevel=0.02, mat=shell), cyl(1.06, 0.12, (0, 0, 4.88), seg=48, mat=st), cyl(0.96, 0.02, (0, 0, 4.985), seg=40, bevel=0, mat=VOID())]
    for z in (1.4, 2.4, 3.4): o.append(kit.lathe([(1.24, z), (1.3, z), (1.3, z + 0.1), (1.24, z + 0.1)], mat=st, seg=48))
    for r in (0.3, 0.55, 0.8): o.append(kit.lathe([(r - 0.012, 5.02), (r, 5.035), (r + 0.012, 5.02), (r, 5.005)], mat=st, seg=36))
    for a in range(0, 180, 30): o.append(bar((1.96, 0.02, 0.02), (0, 0, 5.02), (0, 0, a), st))
    for i in range(26): a = -PI / 2 + (i - 5) * 0.11; o.append(bar((0.06, 0.05, 0.7), (1.265 * math.cos(a), 1.265 * math.sin(a), 0.62), (0, 0, math.degrees(a) + 90), VOID()))
    for y in (-0.2, 0.2): o.append(pipe([(1.42, y - 0.4, 0.3), (1.42, y - 0.4, 5.1), (1.1, y - 0.4, 5.3)], 0.022, skin("yellow", "#a5812c", 0, wear=0.7, grime=0.6), False))
    for i in range(16): o.append(pipe([(1.42, -0.6, 0.5 + i * 0.3), (1.42, -0.2, 0.5 + i * 0.3)], 0.014, st, False, seg=4))
    lag = skin("lagging", "#8d9aa0", 0, grime=0.4, frost=0.7, vary=0.3)
    for x in (-0.55, -0.2): o.append(pipe([(x, -1.15, 3.9), (x, -1.4, 3.9), (x, -1.42, 3.6), (x, -1.42, 0.4), (x, -1.55, 0.12), (x - 0.4, -1.9, 0.12)], 0.09, lag, seg=12))
    o += [box((0.6, 0.12, 0.9), (0.55, -1.27, 1.2), (0, 0, 20), 0.02, CASE()), text("COLD 1", 0.17, (0.57, -1.335, 1.95), skin("letters", "#a9a596"), (90, 0, 20))]
    for k, m in enumerate((HOT(), LIT(), HOT())): o.append(bar((0.34, 0.012, 0.03), (0.57, -1.335, 1.75 - k * 0.09), (0, 0, 20), m))
    for x in (0.42, 0.68): o.append(cyl(0.085, 0.03, (x, -1.31 + (x - 0.42) * 0.36, 1.45), (90, 0, 20), mat=PALE()))
    for k in range(6): a = -1.2 + k * 0.35; o += bundle([(1.2 * math.cos(a), 1.2 * math.sin(a), rnd.uniform(1.5, 3)), (1.4 * math.cos(a), 1.4 * math.sin(a), 1.0), (1.55 * math.cos(a), 1.55 * math.sin(a), 0.35), (1.8 * math.cos(a + 0.2), 1.8 * math.sin(a + 0.2), 0.05), (2.2 * math.cos(a + 0.4), 2.2 * math.sin(a + 0.4), 0.02)], 3, rnd, 0.06, taper=1)
    # Rust under the ladder and the bands, a wet foot, a plate that something hit, and what the pilgrims tied on.
    on = lambda a, z, r=1.258: (r * math.cos(a), r * math.sin(a), z); n3 = kit.noise3; run, wet = skin("rust_run", "#74401f", vary=0.45, grime=0.3), skin("wet", "#262b2a", vary=0.3)
    def streak(a, z, w, long): return kit.grid(lambda u, v: on(a + (u - 0.5) * w * (1 - v) ** 0.7 + 0.02 * n3(v * 6, a, z), z - long * v, 1.257), 3, 14, 0, run)
    o += [streak(a, z, rnd.uniform(0.03, 0.09), rnd.uniform(0.35, 0.95)) for z in (1.38, 2.38, 3.38) for a in [rnd.uniform(-2.2, 0.7) for _ in range(6)] + [-0.33 + rnd.uniform(-0.06, 0.06), -0.18 + rnd.uniform(-0.05, 0.05), -0.45]]
    o += [kit.grid(lambda u, v: on(-2.6 + 3.6 * u, 0.56 + v * (0.34 + 0.12 * n3(u * 14, 2) + 0.05 * n3(u * 50, 5)), 1.256), 90, 3, 0, wet), kit.grid(lambda u, v: (-1.503 + 3.006 * u, -1.503, 0.02 + v * (0.17 + 0.05 * n3(u * 9, 1))), 40, 2, 0, wet), kit.grid(lambda u, v: (1.503, -1.503 + 3.006 * u, 0.02 + v * (0.17 + 0.05 * n3(u * 9, 7))), 40, 2, 0, wet)]
    plate = skin("plate_new", "#87908f", 0.3, wear=0.6, rust=0.5, grime=0.4); dent = lambda u, v: 0.075 * math.exp(-((u - 0.6) ** 2 + (v - 0.45) ** 2) / 0.05)
    o += [kit.grid(lambda u, v: on(-1.75 + 0.62 * u, 2.62 + 0.66 * v + 0.05 * u, 1.345 - dent(u, v)), 26, 20, 0.012, plate, angle=30)] + [cyl(0.02, 0.02, on(-1.72 + 0.56 * i / 4, 2.66 + 0.58 * k + 0.05 * i / 4, 1.35), (0, 90, math.degrees(-1.72 + 0.56 * i / 4)), bevel=0.003, seg=6, mat=st) for i in range(5) for k in (0, 1)]
    phone = handsets(rnd)
    for z, wire_ in ((1.98, "w2"), (2.06, "w1"), (1.9, "w0")): o.append(pipe([on(-2.7 + i * 0.17, z + 0.05 * math.sin(i * 1.7 + z * 9), 1.3) for i in range(23)], 0.014, skin(wire_, dict(WIRES)[wire_], dust=0.35, vary=0.2)))
    for i, a in enumerate((-1.52, -1.3, -0.98, -0.72, 0.02, 0.2)):
        low = rnd.uniform(0.25, 0.62); o.append(pipe([on(a, 1.98, 1.31), on(a + 0.02, 1.98 - low * 0.5, 1.36), on(a, 1.98 - low, 1.34)], 0.006, BLACK())); q = kit.copy(phone[("dim", "white", "broken")[i % 3]]); q.data.transform(Euler((0, 0, a + PI / 2)).to_matrix().to_4x4()); q.location = on(a, 1.83 - low, 1.35); o.append(q)
    kit.drop(*phone.values()); o += puddle(0.75, -1.36, 0.22, rnd, "#6e5531", 0.3) + votives([(0.45, -1.38, 0.3), (0.58, -1.42, 0.3), (0.72, -1.36, 0.3), (0.84, -1.43, 0.3), (0.97, -1.35, 0.3), (1.1, -1.42, 0.3), (1.38, -1.05, 0.3), (1.42, -0.9, 0.3)], rnd, "amber", 0.032, (0.04, 0.17), 0.2)
    return o


def floor():
    s = kit.Sheet("art/props/choir_floor", relief_quality=90); rnd = random.Random(3)
    def first(): return votives([(0.42 * math.sqrt(rnd.random()) * math.cos(a) * 1.3, 0.42 * math.sqrt(rnd.random()) * math.sin(a)) for a in [i * 2.4 for i in range(17)]], rnd, "amber")
    def rackful(state="full"):
        frame = [box((1.0, 0.75, 0.06), (0, 0, 0), bevel=0.015, mat=STONE())] if state != "fallen" else []; o = []; rows = []
        for k in range(4): y, z = -0.28 + k * 0.17, 0.18 + k * 0.2; o += [box((0.94, 0.15, 0.03), (0, y, z), bevel=0.006, mat=IRON()), bar((0.94, 0.012, 0.03), (0, y - 0.075, z + 0.02), mat=BRASS())]; rows.append([(-0.41 + i * 0.117, y, z + 0.03) for i in range(8) if rnd.random() < (0.86 if state == "full" else 0.75)])
        for x in (-0.46, 0.46): o += [pipe([(x, -0.33, 0.06), (x, -0.33, 0.2), (x, 0.3, 0.82), (x, 0.3, 0.06)], 0.018, IRON(), False)]
        if state == "full": return frame + o + votives(sum(rows, []), rnd, "white", 0.03)
        if state == "low":
            for k, row in enumerate(rows): o += votives(row, rnd, "white", 0.032, ((0.03, 0.12), (0.03, 0.1), (0.02, 0.07), (0.02, 0.05))[k], (0.15, 0.35, 1.0, 1.0)[k])
            for k in range(9): x, r = rnd.uniform(-0.42, 0.42), rnd.randrange(4); y, z = -0.28 + r * 0.17 - 0.083, 0.2 + r * 0.2; o.append(pipe([(x, y + 0.03, z + 0.03), (x, y, z + 0.02), (x + 0.005, y - 0.004, z - rnd.uniform(0.05, 0.14))], 0.01, skin("puddle#8f959c", "#8f959c", vary=0.3, grime=0.35)))
            return frame + o + puddle(-0.1, -0.42, 0.22, rnd) + votives([(-0.3, -0.52), (0.36, -0.47)], rnd, "white", 0.03, (0.04, 0.1))
        lying = kit.join(o, "rack"); lying.data.transform(Matrix.Translation((0.05, -0.36, 0.08)) @ Euler((math.radians(97), 0, math.radians(9))).to_matrix().to_4x4()); lying.data.transform(Matrix.Translation((0, 0, 0.01 - min(v.co.z for v in lying.data.vertices)))); o = [lying]
        for _ in range(13): b = kit.join(votives([(0, 0)], rnd, "white", 0.03, (0.06, 0.2), 1.0), "stub"); b.data.transform(Matrix.Translation((rnd.uniform(-0.6, 0.65), rnd.uniform(-1.0, -0.35), 0.035)) @ Euler((PI / 2, 0, rnd.uniform(0, 6.3))).to_matrix().to_4x4()); o.append(b)
        return o + puddle(-0.15, -0.66, 0.34, rnd, n=14) + puddle(0.4, -0.8, 0.2, rnd) + votives([(-0.52, -0.2), (-0.42, -0.98), (0.62, -0.62), (0.1, -1.08)], rnd, "white", 0.03, (0.05, 0.16))
    def second():
        o = [box((0.62, 0.46, 0.07), (0.05, 0.08, 0), (0, 0, 24), 0.008, CASE()), bar((0.5, 0.01, 0.014), (0.15, -0.14, 0.03), (0, 0, 24), lamp("amber_low", "#ffab3d", 0.4))] + puddle(-0.05, 0.02, 0.2, rnd, "#6e5531", 0.07) + puddle(-0.4, -0.22, 0.16, rnd, "#6e5531", 0, 6)
        return o + votives([(-0.12, 0.0, 0.07), (0.02, 0.14, 0.07), (0.16, 0.06, 0.07), (0.24, 0.24, 0.07), (0.08, 0.27, 0.07)], rnd, "amber", 0.045, (0.12, 0.34)) + votives([(-0.5, 0.1), (-0.42, -0.2), (-0.24, -0.33), (0.5, -0.12), (0.58, 0.1), (0.3, -0.34), (-0.36, 0.36)], rnd, "amber", 0.034, (0.03, 0.12), 0.35)
    def pilots(): o = votives([(rnd.uniform(-0.5, 0.5), rnd.uniform(-0.35, 0.35)) for _ in range(11)], rnd, "red", 0.028); return o + [box((0.36, 0.3, 0.1), (0.1, 0.42, 0), (0, 0, 15), 0.01, CASE()), bar((0.24, 0.01, 0.02), (0.14, 0.26, 0.05), (0, 0, 15), HOT())] + bundle([(-0.7, 0.3, 0.02), (-0.2, 0.45, 0.02), (0.4, 0.3, 0.02), (0.75, -0.2, 0.02)], 3, rnd, 0.05, (0.008, 0.014))
    for name, make, turn in [("cooling_tower", tower, 0), ("pew_chairs_1", lambda: pews(1), 0), ("pew_chairs_2", lambda: pews(7), -90), ("pew_chairs_3", lambda: pews(4, True), 0), ("candles_led_1", first, 0), ("candles_led_2", rackful, 0), ("candles_led_3", pilots, 0), ("candles_led_4", second, 0), ("candles_led_5", lambda: rackful("low"), 0), ("candles_led_6", lambda: rackful("fallen"), 0)]: o = make(); s.still(name, o, turn=turn); kit.drop(*o)
    ember = kit.paint("ember", rgb("#c23020"), glow=0.8); p, t = kit.principled(ember), Tree(ember); pos = t.node("TexCoord", 3); d = t.node("VectorMath", 1, {"operation": "LENGTH"}, _0=pos); t.put(p.inputs["Emission Strength"], t.mul(t.math("SUBTRACT", 1.0, t.ramp(d, 0.2, 1.4)), 0.95))
    o = [box((3.0, 3.0, 0.012), (0, 0, 0), bevel=0, mat=IRON()), cyl(1.36, 0.006, (0, 0, 0.012), bevel=0, seg=56, mat=ember), kit.lathe([(1.36, 0.0), (1.36, 0.075), (1.47, 0.075), (1.47, 0.0)], mat=PALE(), seg=56)]
    for i in range(25): x = -1.32 + i * 0.11; half = math.sqrt(max(0, 1.38 ** 2 - x * x)); o.append(bar((0.014, half * 2, 0.02), (x, 0, 0.055), mat=IRON()))
    for y in (-0.7, 0, 0.7): half = math.sqrt(1.38 ** 2 - y * y); o.append(bar((half * 2, 0.03, 0.02), (0, y, 0.052), mat=PALE()))
    for i in range(4): a = PI / 4 + i * PI / 2; o.append(box((0.24, 0.24, 0.02), (1.3 * math.sqrt(2) * math.cos(a) * 0.98, 1.3 * math.sqrt(2) * math.sin(a) * 0.98, 0.012), bevel=0.004, mat=PALE()))
    f = fan(1.32); f.location.z = 0.0; f.scale.z = 0.35; f.location.z = 0.022; body = kit.join(o, "pit")
    def turn(i): f.rotation_euler.z = -(i / 6) * 2 * PI / 5
    s.anim("fan_floor", [body, f], 6, turn, fps=12, dirs=1); s.save()


# ---------------------------------------------------------------- landmarks

def rose():
    """A cooling fan as tall as two people, set up on end the way a church sets its window. Returns what stands and what turns."""
    rnd = random.Random(12); ir, br, pl, st, vd = IRON(), BRASS(), PALE(), STONE(), VOID(); R, top, Z = 2.02, 2.32, 2.98; led = []
    ring = lambda r0, r1, y0, y1, mat, seg=72: kit._done(kit.lathe([(r0, 0), (r1, 0), (r1, y1 - y0), (r0, y1 - y0), (r0, 0)], mat=mat, seg=seg), (0, y1, Z), (90, 0, 0))
    at = lambda r, a, y: (r * math.cos(a), y, Z + r * math.sin(a))
    o = [box((5.0, 1.0, 0.36), bevel=0.03, mat=st), box((4.7, 0.86, 0.28), (0, 0.02, 0.36), bevel=0.025, mat=st)]
    # The fire behind the blades: strong in the middle, dull at the rim.
    ember = kit.paint("rose_ember", rgb("#d23a22"), glow=0.9); p, t = kit.principled(ember), Tree(ember); q = t.node("VectorMath", props={"operation": "SUBTRACT"}, _0=t.node("NewGeometry", 0), _1=(0, 0.3, Z)); d = t.node("VectorMath", 1, {"operation": "LENGTH"}, _0=q)
    t.put(p.inputs["Emission Strength"], t.math("SUBTRACT", 0.97, t.mul(t.ramp(d, 0.3, 2.1), 0.6))); o.append(kit._done(cyl(R + 0.05, 0.02, bevel=0, seg=72, mat=ember), (0, 0.32, Z), (90, 0, 0)))
    # A square wall with a round hole, ribbed like the front of a rack.
    n = 96; edge = lambda a: top / max(abs(math.cos(a)), abs(math.sin(a))); v, f = [], []
    for i in range(n): a = 2 * PI * i / n + PI / 4; v += [at(R + 0.02, a, -0.08), at(edge(a), a, -0.08)]
    for i in range(n): k = (i + 1) % n; f.append((2 * i, 2 * k, 2 * k + 1, 2 * i + 1))
    o += [kit._mesh("rose_wall", v, f, CASE()), ring(R, R + 0.16, -0.26, 0.34, ir), ring(R + 0.15, R + 0.23, -0.2, 0.0, br), ring(R - 0.01, R + 0.02, -0.268, -0.25, HOT())]
    for sx in (-1, 1):
        for sz in (-1, 1):
            for k in range(7): h = 0.1 + k * 0.075; w = 0.74 - k * 0.1; o.append(bar((w, 0.012, 0.03), (sx * (top - 0.08 - w / 2), -0.088, Z + sz * (top - h) - 0.015), mat=vd))
    for sx in (-1, 1): o += [box((0.36, 0.86, 4.7), (sx * 2.34, 0.0, 0.62), bevel=0.02, mat=st), box((0.44, 0.96, 0.5), (sx * 2.34, 0, 0.62), bevel=0.02, mat=st), box((0.46, 0.98, 0.14), (sx * 2.34, 0, 3.0), bevel=0.02, mat=ir), box((0.5, 1.0, 0.16), (sx * 2.34, 0, 5.28), bevel=0.02, mat=ir), kit.lathe([(0.17, 5.44), (0.12, 5.6), (0.0, 6.15)], (sx * 2.34, 0, 0), mat=ir, seg=4)]
    o += [box((4.9, 0.8, 0.2), (0, 0.0, Z + top), bevel=0.02, mat=st), bar((4.4, 0.05, 0.08), (0, -0.42, Z + top + 0.02), mat=br)]
    # Tracery: twelve ribs, twelve eyes between them.
    for i in range(12):
        a = i * PI / 6 + PI / 12; b = a + PI / 12; o += [pipe([at(0.4, a, -0.24), at(1.5, a, -0.24), at(R, a - 0.0, -0.24)], 0.032, ir, False, seg=8), pipe([at(0.4, a, -0.29), at(1.36, a, -0.29)], 0.014, br, False, seg=6)]
        o.append(pipe([tuple(c + d for c, d in zip(at(1.72, b, -0.24), (0.27 * math.cos(u), 0, 0.27 * math.sin(u)))) for u in [2 * PI * k / 20 for k in range(21)]], 0.026, ir, False, seg=8))
        o.append(pipe([at(1.42 + 0.0, a, -0.25), at(1.16, a + 0.09, -0.25), at(0.98, b, -0.25), at(1.16, b + PI / 12 - 0.09, -0.25), at(1.42, b + PI / 12, -0.25)], 0.02, ir, seg=6)); o.append(kit.ball(0.045, at(1.42, a, -0.28), mat=br))
        led.append((at(1.98, a, -0.3), 0.022))
    o += [kit._done(cyl(0.44, 0.16, seg=40, bevel=0.03, mat=ir), (0, -0.16, Z), (90, 0, 0)), ring(0.3, 0.36, -0.36, -0.3, br, 40), kit._done(cyl(0.26, 0.06, seg=32, bevel=0.015, mat=pl), (0, -0.31, Z), (90, 0, 0)), kit._done(cyl(0.06, 0.03, seg=16, bevel=0, mat=HOT()), (0, -0.365, Z), (90, 0, 0))]
    o += [kit._done(cyl(r, 0.02, seg=10, bevel=0, mat=LIT()), c, (90, 0, 0)) for c, r in led]
    # Cable comes down from the hub and out of the piers.
    for k in range(5): e = rnd.uniform(-0.9, 0.9); o += bundle([(0.1 * (k - 2), -0.3, Z - 0.34), (0.12 * (k - 2), -0.34, Z - 1.0), (e * 0.6, -0.36, 1.3), (e, -0.42, 0.75), (e * 1.2, -0.56, 0.42), (e * 1.4, -0.72, 0.05), (e * 1.4 + rnd.uniform(-0.6, 0.6), -1.05, 0.02)], 4, rnd, 0.05, (0.01, 0.026), taper=1.0)
    for sx in (-1, 1): o += bundle([(sx * 2.3, -0.44, 4.9), (sx * 2.36, -0.48, 3.6), (sx * 2.26, -0.5, 2.2), (sx * 2.34, -0.5, 1.0), (sx * 2.2, -0.62, 0.3), (sx * 1.9, -0.95, 0.03)], 9, rnd, 0.09, (0.012, 0.034), taper=1.0)
    o += votives([(x, -0.47, 0.36) for x in (-1.75, -1.6, -1.48, -1.2, 1.25, 1.42, 1.7)], rnd, "amber") + [box((0.52, 0.05, 0.34), (1.95, -0.47, 0.72), bevel=0.012, mat=pl), bar((0.05, 0.01, 0.05), (1.78, -0.5, 0.96), mat=HOT()), bar((0.3, 0.008, 0.03), (2.0, -0.5, 0.94), mat=vd), bar((0.38, 0.008, 0.02), (1.96, -0.5, 0.86), mat=vd)]
    # Nine blades, each a bent sheet.
    metal = skin("rose_blade", "#565c61", 0.4, space="object", grime=0.55, dust=0.3, wear=0.5, rust=0.25); wing = []
    for i in range(9):
        a = i * 2 * PI / 9; wing.append(kit.grid(lambda u, w, a=a: ((r := 0.3 + 1.62 * u) * math.cos(a + (w - 0.5) * (0.42 - 0.08 * u) + 0.22 * u * u), r * math.sin(a + (w - 0.5) * (0.42 - 0.08 * u) + 0.22 * u * u), 0.16 * (w - 0.5) * (1.1 - 0.5 * u)), 10, 6, 0.014, metal))
    return kit.join(o, "rose"), kit.join(wing + [cyl(0.36, 0.12, (0, 0, -0.06), seg=32, mat=ir)], "blades"), Z


def handsets(rnd):
    """Phones by what their glass still shows. They stand on the lower edge and face -Y."""
    case = skin("phone_case", "#33363a", wear=0.5, dust=0.3); case2 = skin("phone_pale", "#83847f", wear=0.4, grime=0.5); glass = skin("phone_glass", "#262b31", vary=0.3, dust=0.2); line = skin("phone_crack", "#9aa6ae"); ink = INK(); kinds = {}
    for name, tone in (("dead", None), ("broken", None), ("white", lamp("phone_w", "#c6d6ee", 0.85)), ("red", lamp("phone_r", "#d8412c", 0.85)), ("amber", lamp("phone_a", "#f0a548", 0.8)), ("dim", lamp("phone_d", "#53657c", 0.4))):
        o = [box((0.084, 0.014, 0.168), bevel=0.006, mat=case2 if name in ("broken", "red") else case), bar((0.074, 0.003, 0.15), (0, -0.0075, 0.009), mat=tone or glass)]
        if name in ("broken", "white", "red"):
            for a in (0.4, 1.7, 2.6, 4.0, 5.2): o.append(bar((0.09 if a < 3 else 0.055, 0.0015, 0.0045), (0.016 * math.cos(a), -0.0095, 0.1 + 0.03 * math.sin(a)), (0, math.degrees(a), 0), line if name == "broken" else ink))
        if name in ("white", "amber", "red"): o += [bar((0.05, 0.0015, 0.012), (0, -0.0095, 0.115 - 0.024 * k), mat=ink) for k in range(3)]
        kinds[name] = kit.join(o, name)
    return kinds


def phones():
    """What people brought to the number that never answers."""
    rnd = random.Random(31); led = Lights(rnd); kinds = handsets(rnd); ir, bk, pl = IRON(), BLACK(), PALE(); o = [cyl(0.74, 0.14, seg=8, bevel=0.025, mat=STONE()), cyl(0.58, 0.12, (0, 0, 0.14), seg=8, bevel=0.02, mat=STONE()), cyl(0.36, 1.5, (0, 0, 0.26), r2=0.25, seg=20, mat=CASE())]
    for j in range(12):
        z = 0.27 + j * 0.122; r = 0.43 - 0.011 * j; n = 14 - j // 3
        for i in range(n):
            if rnd.random() < 0.05: continue
            a = 2 * PI * (i + 0.5 * (j % 2)) / n + rnd.uniform(-0.05, 0.05); k = rnd.choices(("dead", "broken", "white", "red", "amber", "dim"), (6, 5, 1.1, 0.7, 0.7, 1.6))[0]; tip = rnd.uniform(-13, 4)
            o.append(inst(kinds[k], (r * math.cos(a), r * math.sin(a), z), math.degrees(a) + 90 + rnd.uniform(-9, 9), 1.0, rx=tip, ry=rnd.uniform(-12, 12) if rnd.random() < 0.7 else rnd.choice((90, 26, -30))))
            if rnd.random() < 0.13: q = r + 0.03; led.add((q * math.cos(a), q * math.sin(a), z + 0.13), (-0.018 * math.sin(a), 0.018 * math.cos(a), 0), (0, 0, 0.014), rnd.random() < 0.6)
    # Older ones hang by their cords, headsets on top of them.
    for i in range(9):
        a = -PI / 4 + (i - 4) * 0.42; c, s_ = math.cos(a), math.sin(a); r = 0.5; z = 0.62 + 0.42 * (i % 3) + rnd.uniform(-0.08, 0.08); m = (bk, pl, bk, skin("receiver_red", "#74291f", grime=0.4))[i % 4]; g = [box((0.05, 0.036, 0.2), (0, 0, -0.1), bevel=0.014, mat=m), box((0.064, 0.058, 0.06), (0, -0.018, 0.075), bevel=0.02, mat=m), box((0.064, 0.058, 0.06), (0, -0.018, -0.135), bevel=0.02, mat=m)]
        j = kit.join(g, "receiver"); j.data.transform(Matrix.Translation((r * c, r * s_, z)) @ Euler((0, math.radians(rnd.uniform(-22, 22)), a + PI / 2)).to_matrix().to_4x4()); o.append(j)
        o.append(pipe([(r * c, r * s_, z - 0.14), ((r + 0.05) * c, (r + 0.05) * s_, z - 0.32), ((r + 0.02) * math.cos(a + 0.2), (r + 0.02) * math.sin(a + 0.2), z - 0.1), (0.4 * math.cos(a + 0.35), 0.4 * math.sin(a + 0.35), z + 0.2)], 0.009, m))
    for i in range(6):
        a = i * 1.05 - 1.3; r = 0.34; z = 1.5 + 0.1 * (i % 2); c, s_ = math.cos(a), math.sin(a); t = lambda x, y, h: (r * c - s_ * x + c * y, r * s_ + c * x + s_ * y, z + h)
        o += [pipe([t(-0.09, 0.05, -0.1), t(-0.085, 0.04, 0.02), t(0, 0.02, 0.09), t(0.085, 0.04, 0.02), t(0.09, 0.05, -0.1)], 0.01, bk)] + [kit.ball(0.042, t(x, 0.05, -0.11), (1, 1, 1.1), bk) for x in (-0.09, 0.09)] + [pipe([t(0.09, 0.05, -0.13), t(0.05, 0.1, -0.2), t(0.0, 0.12, -0.19)], 0.005, bk)]
    # One tablet at the top is still on hold.
    o += [cyl(0.24, 0.05, (0, 0, 1.75), seg=20, bevel=0.01, mat=ir), box((0.46, 0.04, 0.34), (0.03, -0.03, 1.82), (-14, 0, 40), 0.016, CASE())]; w = Matrix.Translation((0.03, -0.03, 1.82)) @ Euler((math.radians(-14), 0, math.radians(40))).to_matrix().to_4x4()
    for q in (bar((0.41, 0.004, 0.29), (0, -0.0225, 0.025), mat=lamp("sheet0", "#b4c3d8", 0.8)), text("HOLD", 0.155, (0, -0.0265, 0.195), INK()), bar((0.3, 0.003, 0.012), (0, -0.0255, 0.1), mat=INK()), bar((0.13, 0.003, 0.02), (-0.085, -0.0255, 0.06), mat=lamp("ink_red", "#a02418", 0.5))): q.data.transform(w); o.append(q)
    # Slips with numbers, wire, flowers cut out of cable ties, lamps in jars.
    slip = skin("ticket_slip", "#b0a894", grime=0.25, vary=0.3); red = skin("ticket_red", "#8c3a2c", vary=0.2)
    for i in range(38): a, z = rnd.uniform(0, 6.28), rnd.uniform(0.35, 1.72); r = 0.475 - 0.09 * (z - 0.27); o.append(bar((0.045, 0.002, rnd.uniform(0.06, 0.1)), (r * math.cos(a), r * math.sin(a), z), (0, rnd.uniform(-20, 20), math.degrees(a) + 90), slip if i % 4 else red))
    o.append(quads([((r * math.cos(a), r * math.sin(a), 0.008), (0.05 * math.cos(b), 0.05 * math.sin(b), 0), (-0.09 * math.sin(b), 0.09 * math.cos(b), 0.004)) for r, a, b in [(rnd.uniform(0.7, 1.1), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28)) for _ in range(34)]], slip))
    for k in range(7): a = k * 0.9 + 0.3; o += bundle([(0.3 * math.cos(a), 0.3 * math.sin(a), 1.7), (0.47 * math.cos(a + 0.3), 0.47 * math.sin(a + 0.3), 1.1), (0.55 * math.cos(a + 0.7), 0.55 * math.sin(a + 0.7), 0.45), (0.7 * math.cos(a + 0.9), 0.7 * math.sin(a + 0.9), 0.16), (1.0 * math.cos(a + 1.0), 1.0 * math.sin(a + 1.0), 0.02)], 3, rnd, 0.03, (0.005, 0.013), taper=1.0)
    for i in range(5): o.append(inst(kinds[("dead", "broken", "dim", "broken", "white")[i]], ((0.72, 0.4, -0.2, 0.85, 0.1)[i], (-0.35, -0.75, -0.82, 0.1, -0.72)[i], 0.022), rnd.uniform(0, 360), rx=-90))
    o += votives([(0.65 * math.cos(a), 0.65 * math.sin(a), 0.14) for a in (-1.9, -1.5, -1.25, -0.85, -0.5, -0.2, 0.25)] + [(0.95, -0.42), (0.55, -0.92)], rnd, "amber"); kit.drop(*kinds.values()); return o, led


def landmarks():
    s = kit.Sheet("art/props/choir_landmarks", quality=80, relief_quality=84); body, fan_, z = rose(); fan_.location = (0, 0.12, z); fan_.rotation_euler = (PI / 2, 0, 0)
    def turn(i): fan_.rotation_euler.y = (i / 12) * 2 * PI / 9
    s.anim("rose_fan", [body, fan_], 12, turn, fps=10, dirs=1); kit.drop(body, fan_)
    o, led = phones(); blink(s, "phone_shrine", o, led); s.save()


def grate():
    """A round grate in the raised floor of the nave, 6.4 m across. The fight is read on it, so it is dark, even and without light."""
    s = kit.Sheet("art/props/choir_grate"); q = random.Random(21); R = 2.8; deep_ = 1.0
    rim, steel = kit.paint("grate_rim", rgb("#333a3f"), 0.3, vary=0.1), kit.paint("grate_bar", rgb("#4a5257"), 0.35, vary=0.15)
    shaft_, void = kit.paint("shaft_wall", rgb("#23282b"), vary=0.2), kit.paint("shaft_void", rgb("#0b0d0f"), vary=0)
    ring = [i * 2 * PI / 96 for i in range(96)]; cx = cy = deep_ * 0.7071
    def disc(z, mat, reach): v = [(reach(a) * math.cos(a), reach(a) * math.sin(a), z) for a in ring]; return kit._mesh("disc", [(0, 0, z), *v], [(0, i + 1, (i + 1) % 96 + 1) for i in range(96)], mat)
    def far(a): u = cx * math.cos(a) - cy * math.sin(a); return min(R + 0.02, u + math.sqrt(R * R - deep_ ** 2 + u * u))
    o = [disc(-0.03, shaft_, lambda a: R + 0.02), disc(-0.022, void, far), kit.lathe([(R, -0.03), (R, 0.03), (R + 0.02, 0.05), (3.18, 0.05), (3.2, 0.035), (3.2, 0.0)], mat=rim, seg=96), kit.lathe([(R - 0.07, -0.02), (R - 0.07, 0.018), (R, 0.018)], mat=steel, seg=96), kit.lathe([(1.36, -0.02), (1.36, 0.024), (1.44, 0.024), (1.44, -0.02)], mat=steel, seg=64)]
    n = 17
    for k in range(-n, n + 1): y = k * 0.16; h = math.sqrt(max(R * R - y * y, 0)); o.append(bar((2 * h - 0.04, 0.034, 0.034), (0, y, -0.02), mat=steel))
    for x in (-1.9, -0.95, 0.0, 0.95, 1.9): h = math.sqrt(R * R - x * x); o.append(bar((0.075, 2 * h - 0.04, 0.036), (x, 0, -0.016), mat=steel))
    for k in range(24): a = (k + 0.5) * PI / 12; o.append(cyl(0.04, 0.018, (3.0 * math.cos(a), 3.0 * math.sin(a), 0.048), seg=6, bevel=0.005, mat=steel))
    for k in range(8): a = k * PI / 4 + 0.1; o.append(bar((0.4, 0.014, 0.004), (3.0 * math.cos(a), 3.0 * math.sin(a), 0.0485), (0, 0, math.degrees(a)), CASE()))
    for a in (0.45, 1.75, 2.6, 3.7, 4.35, 5.6):
        for j in range(q.randint(3, 5)):
            b = a + q.uniform(-0.07, 0.07); w = b + q.uniform(-0.1, 0.1); end = q.uniform(2.3, 2.62); at = lambda r, t, z: (r * math.cos(t), r * math.sin(t), z)
            o.append(pipe([at(q.uniform(3.6, 4.1), w + q.uniform(-0.08, 0.08), 0.02), at(3.3, w, 0.05), at(3.0, b, 0.085), at(end + 0.14, b, 0.075), at(end, b, 0.0), at(end - 0.02, b, -0.12)], q.uniform(0.014, 0.032), wire(q), seg=7))
    s.still("nave_grate", o); kit.drop(*o); s.save()


SHEETS = {"racks": racks, "walls": walls, "pillars": pillars, "cables": cables, "hangings": hangings, "altar": altar, "floor": floor, "landmarks": landmarks, "grate": grate}

if __name__ == "__main__":
    for name in kit.args() or SHEETS: M.clear(); kit.reset(); SHEETS[name]()

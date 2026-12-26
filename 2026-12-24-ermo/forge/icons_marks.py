#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy", "scipy", "pillow", "skia-python"]
# ///
"""Pictograms stamped in steel: skills, trades, stations, effects. `forge/icons_marks.py [pack ...]` writes art/icons/<pack>.webp and .json."""
import json, math, re, sys
import numpy as np, skia
from skin import CACHE, ROOT, S, Plate, all_of, cut, hexa, nd, poly, press, step, strokes, webp, text, bleed, mix

ON = skia.Paint.kStroke_Style

# Every drawing lives on a square from -50 to 50.
def circle(r, x=0, y=0): return lambda c, q: c.drawCircle(x, y, r, q)
def slab(x0, y0, x1, y1, r=0): return lambda c, q: c.drawRoundRect(skia.Rect(x0, y0, x1, y1), r, r, q)
def line(w, *pts, cap="butt"): return strokes([pts], w, cap)
def ring(r, w, x=0, y=0): return cut(circle(r + w / 2, x, y), circle(r - w / 2, x, y))
def arc(r, a, b, w, x=0, y=0, cap="butt"):
    """Degrees clockwise from the right."""
    def draw(c, q):
        q.setStyle(ON); q.setStrokeWidth(w); q.setStrokeCap(skia.Paint.kRound_Cap if cap == "round" else skia.Paint.kButt_Cap); c.drawArc(skia.Rect(x - r, y - r, x + r, y + r), a, b - a, False, q)
    return draw
def at(draw, x=0, y=0, k=1.0, turn=0.0, flip=False):
    def go(c, q): c.save(); c.translate(x, y); c.rotate(turn); c.scale(-k if flip else k, k); draw(c, q); c.restore()
    return go
def curve(d):
    """A closed or open outline in the letters M L C Q Z, absolute."""
    def draw(c, q):
        p = skia.Path(); t = re.findall(r"[MLCQZ]|-?\d+\.?\d*", d); i = 0; op = "M"
        while i < len(t):
            if t[i].isalpha(): op = t[i]; i += 1
            if op == "Z": p.close(); continue
            n = {"M": 2, "L": 2, "C": 6, "Q": 4}[op]; v = [float(x) for x in t[i:i + n]]; i += n; {"M": p.moveTo, "L": p.lineTo, "C": p.cubicTo, "Q": p.quadTo}[op](*v)
            if op == "M": op = "L"
        c.drawPath(p, q)
    return draw
def path(d, w, cap="round"):
    def draw(c, q): q.setStyle(ON); q.setStrokeWidth(w); q.setStrokeCap(skia.Paint.kRound_Cap if cap == "round" else skia.Paint.kButt_Cap); q.setStrokeJoin(skia.Paint.kRound_Join); curve(d)(c, q)
    return draw
def many(draw, places): return all_of(*[at(draw, *p) for p in places])
def around(draw, n, r=0, start=0): return all_of(*[at(at(draw, 0, -r), 0, 0, 1, start + 360 * i / n) for i in range(n)])
def cog(n, r, r2): return poly([(q * math.cos(a), q * math.sin(a)) for i in range(n) for q, a in ((r2, (i + 0.0) * 6.2832 / n), (r, (i + 0.14) * 6.2832 / n), (r, (i + 0.46) * 6.2832 / n), (r2, (i + 0.6) * 6.2832 / n))])
def arrow(w, *pts, head=2.4):
    (x0, y0), (x1, y1) = pts[-2:]; a = math.atan2(y1 - y0, x1 - x0); h = w * head; tip = (x1 + math.cos(a) * h, y1 + math.sin(a) * h)
    return all_of(line(w, *pts), poly([tip, (x1 + math.cos(a + 1.5708) * h * 0.85, y1 + math.sin(a + 1.5708) * h * 0.85), (x1 - math.cos(a + 1.5708) * h * 0.85, y1 - math.sin(a + 1.5708) * h * 0.85)]))

BOLT = poly([(8, -48), (-22, 5), (-4, 5), (-10, 48), (24, -11), (5, -11), (20, -48)])
FLAME = curve("M 2 -48 C 8 -28 32 -16 32 14 C 32 36 17 48 0 48 C -18 48 -32 35 -32 15 C -32 0 -23 -8 -19 -20 C -14 -14 -11 -9 -10 -3 C -3 -14 4 -28 2 -48 Z")
HEART_OF_FLAME = curve("M 3 -10 C 5 3 17 9 17 25 C 17 36 9 42 0 42 C -10 42 -17 35 -17 25 C -17 16 -11 12 -9 5 C -6 8 -4 11 -3 14 C 1 8 4 0 3 -10 Z")
DROP = curve("M 0 -46 C 8 -24 28 -6 28 16 C 28 34 15 45 0 45 C -15 45 -28 34 -28 16 C -28 -6 -8 -24 0 -46 Z")
SLEDGE = all_of(cut(slab(-30, -48, 30, -20, 3), slab(-19, -48, -15.5, -20), slab(15.5, -48, 19, -20)), line(9, (0, -20), (0, 48)))
DOOR = cut(poly([(-36, -8), (-17, -46), (30, -46), (36, -8), (36, 46), (-26, 46), (-36, 34)]), poly([(-23, -9), (-10, -37), (22, -37), (26, -9)]), slab(14, 3, 28, 9, 2))
BATON = all_of(line(10, (-32, 36), (34, -38), cap="round"), line(9, (-13, 14), (-28, 2), cap="round"))
SYRINGE = all_of(cut(slab(-11, -20, 11, 24, 2), slab(-5, -13, 11, -10.5), slab(-1, -5, 11, -2.5), slab(-5, 3, 11, 5.5), slab(-1, 11, 11, 13.5)), slab(-18, 24, 18, 29), slab(-3.5, 28, 3.5, 42), slab(-12, 41, 12, 47), poly([(-5, -20), (5, -20), (2, -27), (-2, -27)]), line(3, (0, -26), (0, -50)))
BOTTLE = all_of(slab(-8, -46, 8, -37, 2), curve("M -6 -34 L 6 -34 L 6 -22 C 8 -13 22 -11 22 2 L 22 42 C 22 46 20 47 17 47 L -17 47 C -20 47 -22 46 -22 42 L -22 2 C -22 -11 -8 -13 -6 -22 Z"))
ROUND = all_of(curve("M -11 -8 C -11 -28 -4 -40 0 -46 C 4 -40 11 -28 11 -8 Z"), slab(-12, -4, 12, 38), slab(-14, 41, 14, 47, 1))
RIFLE = all_of(poly([(-48, -4), (-20, -9), (14, -9), (14, -5), (50, -5), (50, -1), (14, -1), (10, 3), (-8, 3), (-12, 12), (-19, 12), (-18, 3), (-26, 4), (-46, 14)]), slab(-12, -17, 12, -12, 1), slab(-4, 3, 4, 13))
CELL = all_of(slab(-8, -48, 8, -41, 1), cut(slab(-18, -38, 18, 48, 3), slab(-18, -26, 18, -22), slab(-18, 32, 18, 36)))
PLUS = poly([(-9, -30), (9, -30), (9, -9), (30, -9), (30, 9), (9, 9), (9, 30), (-9, 30), (-9, 9), (-30, 9), (-30, -9), (-9, -9)])
SHIELD = curve("M 0 -46 C 13 -38 26 -35 38 -35 C 39 0 30 32 0 48 C -30 32 -39 0 -38 -35 C -26 -35 -13 -38 0 -46 Z")
SKULL = cut(all_of(circle(26, 0, -12), slab(-15, 6, 15, 30, 4)), circle(7.5, -11, -8), circle(7.5, 11, -8), poly([(0, 2), (5, 11), (-5, 11)]), slab(-8.5, 18, -5.5, 30), slab(-1.5, 18, 1.5, 30), slab(5.5, 18, 8.5, 30))
BUST = all_of(circle(14, 0, -22), curve("M -30 34 C -30 8 -20 -2 0 -2 C 20 -2 30 8 30 34 Z"))
MAN = all_of(circle(9, 0, -39), curve("M -14 -26 L 14 -26 L 19 8 L 12 9 L 9 -8 L 9 46 L 2 46 L 1 12 L -1 12 L -2 46 L -9 46 L -9 -8 L -12 9 L -19 8 Z"))
HAND = all_of(curve("M -20 4 L 22 4 L 20 28 C 18 40 12 46 2 46 C -10 46 -16 40 -22 28 L -40 8 C -42 3 -36 -2 -31 2 L -20 12 Z"), *[line(9.5, (x, 8), (x, y), cap="round") for x, y in ((-15, -32), (-3.5, -42), (8, -37), (18.5, -24))])
BOOT = curve("M -18 -46 L 10 -46 L 11 -4 C 20 6 40 6 42 22 L 42 30 L -20 30 L -20 6 Z")
EYE = cut(curve("M -48 0 Q 0 -44 48 0 Q 0 44 -48 0 Z"), circle(17))
LAMP = all_of(slab(-4, -48, 4, -34), curve("M -10 -34 L 10 -34 L 30 -6 L -30 -6 Z"))
GEAR = cut(cog(9, 44, 33), circle(14))
TANK = all_of(slab(-9, -48, 9, -40, 1), slab(-3, -41, 3, -34), slab(-19, -34, 19, 48, 12))
CRACK = lambda w=5: line(w, (-2, -48), (6, -30), (-8, -14), (7, 4), (-5, 20), (6, 34), (0, 48))
WAVES = lambda x, y, turn, n=3, w=5, r=14, gap=11: all_of(*[arc(r + gap * i, turn - 42, turn + 42, w, x, y) for i in range(n)])
ANVIL = curve("M -50 -18 L -18 -18 L -18 -24 L 46 -24 L 46 -8 L 28 -4 C 15 0 13 10 17 22 L 32 30 L 32 42 L -28 42 L -28 30 L -13 22 C -9 10 -11 2 -21 -2 C -35 -4 -46 -8 -50 -18 Z")
STAR = lambda n, r, r2, x=0, y=0, turn=0: poly([(x + q * math.sin(math.radians(turn + 180 * i / n)), y - q * math.cos(math.radians(turn + 180 * i / n))) for i in range(2 * n) for q in ((r,) if i % 2 == 0 else (r2,))])
SPIKES = lambda n, r0, r1, w, start=0: around(poly([(-w / 2, -r0), (w / 2, -r0), (0, -r1)]), n, 0, start)
VIAL = all_of(slab(-9, -40, 9, -32, 2), cut(slab(-14, -29, 14, 42, 5), slab(-14, -8, 14, -4)))
WHEEL = all_of(ring(38, 10), circle(11), around(slab(-4, -36, 4, 0), 5))
CAN = cut(all_of(curve("M -30 -26 L -16 -40 L 30 -40 L 30 46 L -30 46 Z"), slab(-34, -48, -18, -36, 2)), slab(-10, -33, 22, -26, 2), line(5, (-20, -14), (20, 36)), line(5, (20, -14), (-20, 36)))
MOUTH = lambda n=6: poly([(-40, 0)] + [(-40 + 80 * (i + 0.5) / n, 13 if i % 1 == 0 else 0) if k else (-40 + 80 * i / n, 0) for i in range(n) for k in (0, 1)] + [(40, 0), (40, -9), (-40, -9)])
DRONE = all_of(slab(-15, -9, 15, 13, 4), line(5, (-34, -14), (34, -14)), slab(-36, -20, -30, -10), slab(30, -20, 36, -10), slab(-50, -25, -16, -20.5, 2), slab(16, -25, 50, -20.5, 2))
CHAIN = lambda n=3: all_of(*[at(cut(slab(-9, -15, 9, 15, 9), slab(-3.5, -9, 3.5, 9, 4)) if i % 2 == 0 else slab(-3, -15, 3, 15, 3), 0, (i - (n - 1) / 2) * 23) for i in range(n)])

CRATE = cut(slab(-20, -15, 20, 15, 2), slab(-20, -3, 20, 0), slab(-4, -11, 4, -6))
SPANNER = cut(all_of(line(13, (0, -14), (0, 30)), circle(20, 0, -28), circle(13, 0, 36)), poly([(-9, -54), (9, -54), (9, -30), (4, -23), (-4, -23), (-9, -30)]), circle(6, 0, 36))
KNEE = cut(all_of(line(19, (-14, -48), (6, -4)), line(16, (6, -4), (-8, 34)), slab(-20, 33, 20, 45, 2)), circle(17, 6, -4))
LENS = cut(all_of(slab(-48, -12, -30, 12, 3), slab(-27, -17, 8, 17, 2), poly([(11, -20), (40, -26), (40, 26), (11, 20)])), slab(-20, -17, -16, 17), slab(-10, -17, -6, 17), slab(0, -17, 4, 17))
BLADE = path("M 8 -22 C 12 -2 -20 2 -20 20 C -20 36 4 39 34 35", 12, "butt")

# (what is painted in the colour of the class, what is left in pale enamel)
SKILLS = {
    "warden": {
        "strike": (all_of(arc(40, -100, 5, 9), poly([(33, 2), (51, 2), (42, 17)])), at(BATON, -8, 10, 0.86)),
        "ram": (at(DOOR, 14, 0, 0.88), all_of(line(6, (-48, -24), (-26, -24)), line(6, (-50, 0), (-30, 0)), line(6, (-48, 24), (-26, 24)))),
        "pull": (all_of(path("M 6 -8 L 6 8 C 6 34 -30 34 -30 8 L -30 2", 10), poly([(-41, 7), (-19, 7), (-31, -13)])), all_of(ring(8, 6, 6, -18), line(6, (12, -26), (48, -48)), many(arrow(5, (12, 0), (0, 0)), [(36, 6, 1, 0), (36, 34, 1, 20)]))),
        "plate": (cut(poly([(-40, -30), (-30, -40), (30, -40), (40, -30), (40, 30), (30, 40), (-30, 40), (-40, 30)]), *[circle(6, x, y) for x in (-26, 26) for y in (-26, 26)]), many(circle(3.6), [(-26, -26), (26, -26), (-26, 26), (26, 26)])),
        "slam": (at(DOOR, 0, -14, 0.72, 0), all_of(slab(-46, 26, 46, 33), line(5, (-14, 33), (-22, 48)), line(5, (4, 33), (0, 48)), line(5, (20, 33), (30, 48)), poly([(-46, 20), (-34, 2), (-30, 20)]), poly([(46, 20), (34, 2), (30, 20)]))),
        "footing": (at(cut(all_of(curve("M -13 -46 C 2 -50 16 -40 15 -22 C 14 -8 10 -2 10 8 L -14 8 C -14 -4 -20 -12 -20 -26 C -20 -38 -18 -44 -13 -46 Z"), curve("M -14 14 L 10 14 C 13 34 8 46 -2 46 C -12 46 -16 34 -14 14 Z")), *[slab(-30, y, 30, y + 4) for y in (-36, -26, -16, -6, 24, 33)]), 2, -2, 0.94), all_of(slab(-44, 45, 44, 50))),
        "hold": (at(DOOR, 0, 2, 0.70), all_of(arc(46, -160, -20, 6), arc(46, 20, 60, 6), arc(46, 120, 160, 6), many(poly([(-7, 0), (7, 0), (0, 10)]), [(0, -38, 1, 0), (44, 2, 1, 90), (-44, 2, 1, -90)]))),
        "rhythm": (all_of(arc(36, -80, 200, 8), poly([(-44, -14), (-22, -10), (-37, 8)])), at(BATON, 2, 2, 0.60)),
        "receipts": (cut(curve("M -26 -46 L 26 -46 L 26 40 L 17 46 L 9 40 L 0 46 L -9 40 L -17 46 L -26 40 Z"), slab(-16, -34, 16, -29), slab(-16, -22, 16, -17), slab(-16, -10, 4, -5)), at(all_of(cut(circle(20), circle(14.5)), line(6, (-9, 0), (-2, 7), (10, -7))), 14, 20)),
        "block": (all_of(cut(slab(-46, -22, 46, 6, 2), *[poly([(x, 6), (x + 11, 6), (x + 25, -22), (x + 14, -22)]) for x in (-50, -26, -2, 22)]),), all_of(slab(-38, -30, -31, 42), slab(31, -30, 38, 42), slab(-48, 38, -21, 44), slab(21, 38, 48, 44), circle(6, -34.5, -36), circle(6, 34.5, -36))),
        "grid": (all_of(LAMP, circle(8, 0, 2)), all_of(line(5, (0, 16), (0, 42)), *[line(5, (0, 42), (x, 26 + abs(x) * 0.1), (x * 1.5, 42)) for x in (-26, 26)], slab(-48, 42, 48, 47))),
    },
    "breaker": {
        "strike": (arc(41, 150, 290, 9), at(SLEDGE, 6, 6, 0.88, 38)),
        "drop": (at(SLEDGE, 0, -9, 0.82, 180), all_of(slab(-46, 38, 46, 44), at(line(6, (0, 0), (0, 13)), -40, 18, 1, -40), at(line(6, (0, 0), (0, 13)), 40, 18, 1, 40), line(5, (-40, -44), (-40, -14)), line(5, (40, -44), (40, -14)))),
        "wave": (line(9, (-46, 36), (-24, 14), (-20, 24), (2, 0), (7, 11), (28, -14), (32, -4), (48, -22)), all_of(poly([(-34, 2), (-26, -24), (-14, -8)]), poly([(-10, -14), (2, -46), (12, -22)]), poly([(16, 34), (24, 18), (36, 28)]), poly([(-8, 44), (0, 26), (12, 38)]))),
        "scars": (at(curve("M 0 44 C -60 4 -44 -42 -16 -36 C -6 -34 0 -26 0 -20 C 0 -26 6 -34 16 -36 C 44 -42 60 4 0 44 Z"), 0, 0, 0.96), None),
        "redline": (all_of(arc(40, 150, 290, 10), ), all_of(arc(40, 300, 390, 10), line(7, (0, 8), (30, -20)), circle(9, 0, 8), slab(-22, 32, 22, 40))),
        "weight": (cut(all_of(curve("M -26 -12 L 26 -12 L 42 44 L -42 44 Z")), slab(-24, 14, 24, 20)), cut(circle(17, 0, -28), circle(9, 0, -28))),
        "leap": (all_of(path("M -42 34 C -34 -40 10 -56 26 -4", 8, "butt"), poly([(12, -6), (40, -10), (30, 18)])), all_of(slab(-6, 36, 48, 43), at(SLEDGE, -26, 0, 0.0), *[line(5, (x, 30), (x + d, 18)) for x, d in ((4, -8), (44, 6))], circle(8, -40, 40))),
        "through": (cut(all_of(*[slab(x, y, x + 25, y + 13) for y, o in ((-46, 0), (-30, -14), (-14, 0), (2, -14), (18, 0), (34, -14)) for x in range(-48 + o, 48, 28)]), STAR(9, 34, 20, 2, 2), slab(-90, -60, -48, 60), slab(48, -60, 90, 60)), at(all_of(slab(-14, -14, 14, 14, 5), slab(-12, 12, 12, 30)), 2, 0, 0.9)),
        "stubborn": (at(PLUS, 0, -4, 0.80), all_of(path("M -44 -30 L -44 30 C -44 44 44 44 44 30 L 44 -30", 7, "butt"), poly([(-53, -26), (-35, -26), (-44, -44)]), poly([(53, -26), (35, -26), (44, -44)]))),
        "rings": (all_of(ring(24, 6), ring(42, 6)), all_of(circle(10),)),
        "collapse": (all_of(poly([(-40, -46), (-6, -46), (-12, -22), (-34, -14)]), poly([(4, -46), (40, -46), (38, -8), (10, -18)]), poly([(-44, -6), (-10, -14), (-16, 12), (-38, 16)]), poly([(-4, -10), (26, -2), (18, 16), (-8, 14)])), all_of(slab(-48, 38, 48, 44), poly([(-34, 34), (-24, 22), (-10, 34)]), poly([(0, 34), (12, 20), (28, 34)]))),
    },
    "outrider": {
        "strike": (at(ROUND, 0, 0, 0.98, 45), None),
        "mark": (path("M -28 -30 L 28 30 M 28 -30 L -28 30", 11), all_of(ring(42, 5), )),
        "snare": (all_of(arc(34, 180, 360, 8, 0, 20), *[at(poly([(-7, 0), (7, 0), (0, 17)]), 34 * math.cos(math.radians(a)), 20 + 34 * math.sin(math.radians(a)), 1, a + 90) for a in (200, 226, 253, 287, 314, 340)]), all_of(slab(-48, 20, 48, 29), slab(-12, 30, 12, 42), line(4, (12, 38), (46, 44)))),
        "hands": (HAND, circle(0.1)),
        "long": (all_of(at(RIFLE, 0, 14, 0.98, 0)), all_of(line(4, (-46, -20), (46, -20)), many(ring(8, 4), [(-24, -20), (4, -20), (32, -20)]))),
        "feet": (at(BOOT, 6, -2, 0.88), all_of(line(5, (-48, -28), (-24, -28)), line(5, (-50, -10), (-22, -10)), line(5, (-48, 8), (-24, 8)), slab(-20, 34, 46, 39))),
        "back": (all_of(path("M 10 -30 C -24 -44 -46 -14 -36 18", 8, "butt"), poly([(-52, 14), (-22, 20), (-34, 42)])), STAR(9, 26, 11, 24, 12)),
        "hollow": (cut(at(ROUND, 0, 0, 1), poly([(-6, -50), (6, -50), (3, -22), (-3, -22)])), None),
        "night": (EYE, all_of(circle(10), *[at(line(5, (0, -34), (0, -46)), 0, 0, 1, a) for a in (-36, 0, 36)])),
        "volley": (all_of(*[at(at(ROUND, 0, -32, 0.34), 0, 40, 1.08, a) for a in (-51, -25.5, 0, 25.5, 51)]), all_of(*[at(slab(-1.8, -36, 1.8, -20), 0, 40, 1.08, a) for a in (-51, -25.5, 0, 25.5, 51)], poly([(-11, 48), (-5, 24), (5, 24), (11, 48)]))),
        "zone": (many(at(ROUND, 0, 0, 0.36, 180), [(-28, -30), (0, -34), (28, -30), (-14, -6), (14, -6)]), all_of(lambda c, q: (q.setStyle(ON), q.setStrokeWidth(6), c.drawOval(skia.Rect(-44, 16, 44, 46), q)), line(5, (-8, 31), (8, 31)))),
    },
    "operator": {
        "strike": (WAVES(-26, 26, -45, 3, 8, 22, 17), circle(11, -26, 26)),
        "arc": (line(8, (-38, 24), (-22, 2), (-14, 14), (0, -22), (10, -8), (22, -22), (24, 2), (38, 24)), many(circle(10), [(-38, 32), (0, -34), (38, 32)])),
        "drone": (at(DRONE, 0, -12, 0.98), all_of(circle(5.5, 0, -9), poly([(-5, 8), (5, 8), (22, 46), (-22, 46)]))),
        "contacts": (all_of(slab(-48, -12, -18, 12, 2), slab(18, -12, 48, 12, 2)), all_of(slab(-16, -5, -4, 5), slab(4, -5, 16, 5), line(4, (0, -20), (0, -36)), line(4, (-14, -18), (-22, -30)), line(4, (14, -18), (22, -30)))),
        "hack": (cut(slab(-44, -38, 44, 24, 3), slab(-36, -30, 36, 16)), all_of(line(6, (-24, -18), (-12, -8), (-24, 2)), slab(-6, -2, 16, 4), slab(-16, 24, 16, 30), slab(-28, 34, 28, 40))),
        "spare": (at(CELL, -20, 4, 0.82), at(CELL, 22, 4, 0.82)),
        "jam": (all_of(WAVES(0, -14, 0, 2, 7, 20, 14), WAVES(0, -14, 180, 2, 7, 20, 14)), all_of(circle(8, 0, -14), line(6, (0, -8), (0, 14)), line(6, (0, 10), (-22, 46)), line(6, (0, 10), (22, 46)), line(6, (0, 10), (0, 44)))),
        "short": (at(BOLT, 0, -2, 0.70), all_of(line(8, (-48, 34), (-18, 34)), line(8, (18, 34), (48, 34)), line(5, (-14, 24), (-20, 14)), line(5, (16, 24), (24, 14)))),
        "case": (cut(slab(-46, -26, 46, 40, 4), slab(-46, -2, 46, 3), slab(-34, -16, 34, -10)), all_of(path("M -16 -30 L -16 -42 L 16 -42 L 16 -30", 7, "butt"), slab(-30, -6, -20, 10), slab(20, -6, 30, 10))),
        "live": (line(9, (-22, -8), (-6, 8), (2, -10), (16, 10), (24, -8), (48, 6)), all_of(line(12, (-50, -34), (-32, -20), cap="round"), slab(-34, -22, -18, 4, 3))),
        "grid": (all_of(*[slab(x, y, x + 24, y + 24) for x, y in ((-42, -42), (18, -42), (-42, 18), (18, 18), (-12, 18), (-12, -42))]), all_of(at(BOLT, 0, 0, 0.0), slab(-42, -12, -18, 12), slab(18, -12, 42, 12), line(6, (-11, -11), (11, 11)), line(6, (11, -11), (-11, 11)))),
    },
    "burner": {
        "strike": (at(FLAME, 14, -6, 0.82, 34), all_of(line(11, (-46, 44), (-26, 26)), line(6, (-26, 26), (-16, 17)))),
        "pool": (all_of(at(FLAME, -22, 6, 0.52), at(FLAME, 4, -4, 0.68), at(FLAME, 28, 10, 0.46)), lambda c, q: c.drawOval(skia.Rect(-46, 30, 46, 48), q)),
        "gas": (all_of(circle(19, -20, 6), circle(23, 8, -4), circle(17, 30, 12), slab(-36, 8, 44, 26, 9)), all_of(at(SKULL, 4, 2, 0.0), path("M -38 38 C -26 30 -18 46 -6 38 C 6 30 14 46 26 38", 6), path("M -14 -38 C -4 -46 4 -30 14 -38", 6))),
        "gloves": (at(all_of(HAND, slab(-25, 38, 22, 50, 2)), 0, -3, 0.96), at(slab(-22, 42, 20, 45.5), 0, -3, 0.96)),
        "jet": (curve("M -14 -9 C 10 -34 30 -26 48 -34 C 40 -20 50 -10 44 0 C 50 12 40 20 48 34 C 30 26 10 34 -14 9 Z"), all_of(slab(-48, -7, -24, 7), poly([(-26, -12), (-14, -8), (-14, 8), (-26, 12)]))),
        "mixture": (at(all_of(cut(DROP, circle(0.1))), -18, 4, 0.72), at(all_of(ring(11, 5, 0, 0), ring(7, 4.5, 14, -22), ring(5, 4, -8, -30)), 26, 14, 1.1)),
        "draft": (all_of(*[arrow(8, (x * 46, y * 46), (x * 25, y * 25), head=2) for x, y in ((-0.75, -0.75), (0.75, -0.75), (-0.75, 0.75), (0.75, 0.75))]), at(FLAME, 0, 0, 0.44)),
        "residue": (all_of(slab(-34, 14, 34, 24, 4), at(DROP, -20, 38, 0.24), at(DROP, 12, 40, 0.24), slab(-24, 20, -16, 34), slab(8, 20, 16, 34)), many(ring(6, 4), [(-24, -10), (0, -24), (22, -6), (-4, 2)])),
        "tank": (cut(at(TANK, 0, 0, 0.98), slab(-11, -20, 11, 18, 4)), all_of(slab(-11, 6, 11, 18, 3), line(6, (30, -30), (30, 30)), poly([(22, 28), (38, 28), (30, 42)]))),
        "rain": (all_of(*[line(6, (x, y), (x - 9, y + 20)) for x, y in ((-20, 6), (2, 6), (24, 6), (-30, 28), (-8, 28), (14, 28), (36, 28))]), all_of(circle(15, -20, -20), circle(20, 4, -26), circle(14, 27, -18), slab(-34, -20, 40, -4, 8))),
        "flash": (all_of(SPIKES(10, 30, 50, 13, 18)), at(FLAME, 0, -2, 0.52)),
    },
    "medic": {
        "strike": (all_of(poly([(-34, 50), (-50, 34), (-30, 28), (-20, 18), (-10, 28), (-28, 32)]),line(12, (-18, 18), (14, -14))), line(4.5, (14, -14), (44, -44))),
        "bottle": (cut(at(BOTTLE, -6, 4, 0.92, -16), line(4, (-34, 22), (-14, 12), (-18, 0), (12, -4))), all_of(poly([(28, -36), (42, -30), (32, -20)]), poly([(34, 0), (48, 4), (38, 16)]), poly([(24, 34), (38, 38), (26, 48)]))),
        "call": (at(SYRINGE, -14, 0, 0.94, 0), at(PLUS, 26, 14, 0.60)),
        "hands": (at(HAND, -4, 5, 0.86), at(many(DROP, [(0, 0, 0.24), (12, 26, 0.17), (-2, 44, 0.13)]), 36, -34)),
        "effects": (at(SKULL, 0, -2, 1.12), all_of(line(6, (-46, 44), (-20, 44)), line(6, (-10, 44), (10, 44)), line(6, (20, 44), (46, 44)))),
        "tolerance": (at(BUST, 0, 6, 1.10), at(PLUS, 0, 26, 0.34)),
        "rush": (all_of(line(8, (-48, 6), (-26, 6), (-16, -28), (0, 36), (12, -12), (20, 6), (48, 6))), None),
        "concentrate": (cut(at(VIAL, 0, 0, 1.0), slab(-8, -24, 8, -10, 2)), all_of(line(5, (-40, 24), (-22, 24)), line(5, (40, 24), (22, 24)), line(5, (-40, 6), (-26, 6)), line(5, (40, 6), (26, 6)))),
        "chain": (around(all_of(line(6, (0, 0), (0, -46)), line(5, (0, -30), (-10, -41)), line(5, (0, -30), (10, -41))), 6), circle(9)),
        "line": (all_of(*[at(slab(-9, -3.5, 9, 3.5), 44 * math.cos(math.radians(a)), 44 * math.sin(math.radians(a)), 1, a + 90) for a in range(0, 360, 36)]), at(PLUS, 0, 0, 0.72)),
        "raise": (all_of(arrow(10, (0, 20), (0, -22), head=2.2)), all_of(circle(8, -36, 32), slab(-26, 25, 46, 39, 4))),
    },
    "porter": {
        "strike": (all_of(slab(-48, 36, 48, 43), poly([(-46, 30), (-38, 8), (-30, 30)]), poly([(46, 30), (38, 8), (30, 30)])), all_of(slab(-18, -48, 18, -39, 3), line(9, (0, -42), (0, 14)), slab(-24, 14, 24, 30, 2))),
        "shove": (all_of(circle(13, -35, 4), slab(-26, -5, -4, 13, 2), slab(-1, -1, 18, 9)), all_of(slab(18, -24, 29, 32, 3), *[line(6, (36, y), (50, y)) for y in (-16, 4, 24)])),
        "frame": (all_of(at(CRATE, 6, 20, 0.84), at(CRATE, 6, -10, 0.84), slab(-11, -44, 23, -28, 2)), all_of(slab(-32, -48, -25, 48), slab(-32, 34, 34, 40), slab(-32, 4, 34, 9), slab(-32, -26, 34, -21), line(5, (-28, 48), (-10, 38)))),
        "brace": (KNEE, all_of(ring(12, 6, 6, -4), circle(4.5, 6, -4), slab(24, -8, 42, 0, 1), slab(37, -17, 45, 9, 1), slab(-34, -8, -12, 0, 1), slab(-37, -17, -29, 9, 1))),
        "horn": (all_of(curve("M -34 -8 L 0 -10 C 14 -12 20 -22 24 -32 L 24 32 C 20 22 14 12 0 10 L -34 8 Z"), slab(-46, -13, -37, 13, 3), slab(-20, 12, -13, 30), slab(-30, 30, -3, 36)), WAVES(20, 0, 0, 2, 6, 16, 12)),
        "legs": (all_of(slab(-36, -46, -12, -10, 4), slab(-30, -8, -18, 26), slab(-40, 26, -8, 42, 3)), all_of(slab(12, -46, 24, -30, 2), line(8, (18, -30), (34, -4), (18, 32)), circle(7, 34, -4), slab(8, 32, 38, 39, 2))),
        "stand": (all_of(at(CRATE, -20, 24, 0.92), at(CRATE, -20, -6, 0.92), at(CRATE, -16, -33, 0.72)), at(cut(SHIELD, at(SHIELD, 0, 0, 0.70)), 24, 8, 0.72)),
    },
    "fitter": {
        "strike": (arc(42, -70, 40, 9), at(SPANNER, -6, 2, 0.98, 42)),
        "torch": (at(cut(FLAME, HEART_OF_FLAME), 22, -20, 0.52, 45), all_of(at(all_of(slab(-6, -22, 6, 24, 2), slab(-9, 24, 9, 48, 2), slab(-10, -30, 10, -21, 1)), -10, 14, 0.92, 45), path("M -36 42 C -48 30 -46 10 -34 4", 5, "butt"))),
        "arms": (all_of(line(11, (-34, 40), (-24, -6), (14, -24)), circle(10, -24, -6), slab(-48, 38, -20, 47, 2)), all_of(circle(8, 14, -24), path("M 18 -28 C 24 -46 40 -46 44 -36", 7, "butt"), path("M 20 -20 C 34 -6 46 -14 46 -22", 7, "butt"), circle(4, -24, -6))),
        "snare": (all_of(ring(28, 8, -8, 10), path("M 14 -8 C 26 -20 30 -34 48 -40", 8, "butt")), at(cut(slab(-10, -19, 10, 19, 10), slab(-4, -12, 4, 12, 4), slab(3, -7, 12, 1)), 15, -11, 1.05, 40)),
        "patch": (cut(circle(35, -8, -6), circle(16, -8, -6), ring(26, 2, -8, -6)), all_of(poly([(-8, 29), (44, 29), (48, 34), (44, 38), (48, 43), (-8, 43)]), ring(16, 5, -8, -6))),
        "second": (all_of(cut(slab(-36, 12, 36, 46, 2), slab(-8, 18, 8, 28, 1)), line(8, (-34, 8), (-48, -16)), line(8, (34, 8), (48, -16))), all_of(at(LAMP, 0, -18, 0.66), *[line(5, (x, -18), (x * 1.5, -2)) for x in (-13, 0, 13)])),
        "strip": (at(cut(slab(-32, -26, 32, 26, 3), *[circle(5.5, x, y) for x in (-23, 23) for y in (-17, 17)]), -6, -12, 0.98, -10), all_of(path("M -36 26 L -36 44 L 40 44 L 40 -6", 6, "butt"), *[all_of(slab(x - 6, 22, x + 6, 27, 1), slab(x - 2.5, 27, x + 2.5, 38)) for x in (-16, 4, 24)])),
    },
    "lookout": {
        "strike": (all_of(line(6, (-48, -12), (-22, -12)), line(6, (-50, 0), (-28, 0)), line(6, (-48, 12), (-22, 12))), at(ROUND, 10, 0, 0.84, 90)),
        "mark": (all_of(ring(24, 7, 16, -14), *[at(slab(-3, -36, 3, -20), 16, -14, 1, a) for a in (0, 90, 180, 270)]), all_of(circle(5.5, 16, -14), line(9, (-46, 46), (-22, 22)), poly([(-30, 18), (-18, 30), (-4, 4)]))),
        "legs": (BLADE, all_of(cut(at(slab(-10, -50, 10, -16, 3), 3, 2, 1, -6), at(slab(-12, -26, 12, -23), 3, 2, 1, -6)), slab(-34, 44, 42, 49), line(6, (-46, -30), (-22, -30)), line(6, (-48, -14), (-30, -14)), line(6, (-46, 2), (-34, 2)))),
        "warn": (WAVES(-6, -4, 180, 2, 7, 20, 13), all_of(slab(-15, -30, -8, 22, 2), poly([(-5, -24), (28, -12), (28, 4), (-5, 16)]), slab(31, -11, 42, 3, 2), poly([(12, 13), (23, 9), (29, 38), (18, 38)]))),
        "flare": (all_of(at(FLAME, 18, -24, 0.44, 24), *[at(slab(-2.5, -36, 2.5, -27), 17, -22, 1, a) for a in (-60, 100, 140)]), at(cut(slab(-8, -20, 8, 44, 2), slab(-8, -8, 8, -4), slab(-8, 28, 8, 32)), -8, 12, 1.0, 38)),
        "lens": (LENS, all_of(arc(27, -58, 58, 6, 20, 0), line(5, (0, 24), (0, 44)), slab(-16, 42, 16, 48))),
        "cover": (path("M -40 32 C -40 17 40 17 40 32 C 40 47 -40 47 -40 32 Z", 7), all_of(*[at(ROUND, x, y, 0.46, 180) for x, y in ((-24, -22), (2, 8), (26, -28))], *[line(5, (x, y), (x, y - 13)) for x, y in ((2, -20), (-24, -48 + 6))])),
    },
    "common": {"roll": (all_of(arc(34, -210, 60, 9), poly([(2, 24), (34, 22), (20, 48)])), circle(11, 0, 0))},
}
CLASSES = {
    "warden": (cut(SHIELD, at(DOOR, 0, 0, 0.46)), at(BATON, 0, 0, 0.44)), "breaker": (GEAR, at(SLEDGE, 0, 0, 0.86, 38)), "outrider": (ring(36, 6), all_of(at(RIFLE, 0, 2, 0.86, -36))),
    "operator": (cut(slab(-42, -34, 42, 26, 3), slab(-34, -26, 34, 18)), all_of(at(DRONE, 0, -4, 0.60), slab(-24, 34, 24, 41))), "burner": (cut(FLAME, HEART_OF_FLAME), at(HEART_OF_FLAME, 0, 5, 0.72)), "medic": (ring(38, 6), at(PLUS, 0, 0, 0.92)),
    "porter": (all_of(at(CRATE, 4, 16, 0.92), at(CRATE, 4, -16, 0.92)), all_of(slab(-28, -48, -20, 48), slab(-28, 32, 30, 38), slab(-28, 0, 30, 3), slab(-28, -46, 26, -40), circle(6, 25, -34))), "fitter": (cut(GEAR, at(slab(-13, -60, 13, 60), 0, 0, 1, 42)), at(SPANNER, 0, 0, 0.98, 42)), "lookout": (at(LENS, 0, 12, 0.92), all_of(line(6, (-36, -3), (-36, -26), (12, -40)), circle(5, 15, -41))),
}
EXTRA = {("breaker", "scars"): line(5, (-30, -14), (30, 18)), ("medic", "rush"): None}
ACCENT = {c["id"]: c["accent"] for c in json.loads((ROOT / "content/classes.json").read_text())["classes"]} | {"common": "#b9b09a"}

TRADES = {
    "salvage": (at(all_of(path("M 24 48 L 24 -8 C 24 -36 -10 -44 -26 -24", 10), poly([(-36, -30), (-18, -22), (-34, -4)])), 6, 0, 0.96), at(cut(cog(8, 17, 12), circle(5)), -20, 26)),
    "foundry": (ANVIL, all_of(poly([(-8, -29), (36, -29), (30, -40), (-2, -40)]), line(4, (-26, -30), (-34, -44)), line(4, (30, -30), (38, -44)))),
    "electrics": (at(BOLT, 0, 0, 0.62), all_of(arc(40, 130, 410, 8), slab(-24, 34, -14, 50), slab(14, 34, 24, 50))),
    "chemistry": (curve("M -10 -4 L 10 -4 L 33 36 C 36 42 33 47 27 47 L -27 47 C -33 47 -36 42 -33 36 Z"), all_of(cut(curve("M -11 -46 L 11 -46 L 11 -14 L 41 38 C 46 48 40 50 32 50 L -32 50 C -40 50 -46 48 -41 38 L -11 -14 Z"), curve("M -6 -46 L 6 -46 L 6 -12 L 38 42 C 40 47 36 48 32 48 L -32 48 C -36 48 -40 47 -38 42 L -6 -12 Z")), slab(-16, -50, 16, -44))),
    "tailoring": (all_of(slab(-26, -42, 12, -34, 2), slab(-26, 34, 12, 42, 2), *[slab(-21, y, 7, y + 7.4, 2) for y in range(-31, 31, 9)]), all_of(cut(at(slab(-3.6, -46, 3.6, 46, 3), 30, 0, 1, 12), at(slab(-1.3, -40, 1.3, -26, 1), 30, 0, 1, 12)), path("M 7 24 C 26 30 10 48 22 46", 3.5))),
    "kitchen": (all_of(slab(-36, -4, 36, 40, 6), slab(-48, 2, -34, 10, 2), slab(34, 2, 48, 10, 2), slab(-40, -14, 40, -7, 2)), all_of(path("M -16 -22 C -24 -30 -8 -36 -16 -46", 5), path("M 2 -22 C -6 -30 10 -36 2 -46", 5), path("M 20 -22 C 12 -30 28 -36 20 -46", 5))),
    "armoury": (at(SHIELD, 0, 0, 0.98), at(SLEDGE, 0, 2, 0.60, 0)),
    "coldwork": (cut(slab(-28, -48, 28, 44, 4), slab(-28, -18, 28, -14), slab(14, -40, 19, -26), slab(14, -6, 19, 16)), all_of(at(around(all_of(line(8, (0, 0), (0, -46)), line(7, (0, -28), (-12, -40)), line(7, (0, -28), (12, -40))), 6), -8, 14, 0.36), slab(-22, 46, -14, 50), slab(14, 46, 22, 50))),
}
STATIONS = {
    "workbench": (all_of(slab(-48, -2, 48, 9), slab(-42, 9, -33, 46), slab(33, 9, 42, 46), slab(-33, 26, 33, 32)), all_of(at(cut(SLEDGE, circle(0.1)), -14, -22, 0.44, 70), slab(16, -20, 38, -2), slab(22, -30, 28, -20))),
    "stove": (cut(slab(-36, -20, 36, 40, 3), slab(-22, -2, 22, 26, 3)), all_of(at(FLAME, 0, 12, 0.24), slab(-42, -30, 42, -23), slab(16, -50, 26, -30), slab(-32, 40, -24, 48), slab(24, 40, 32, 48))),
    "furnace": (cut(poly([(-36, 46), (-36, -14), (-16, -34), (-16, -50), (16, -50), (16, -34), (36, -14), (36, 46)]), curve("M -20 46 L -20 14 C -20 -8 20 -8 20 14 L 20 46 Z")), at(FLAME, 0, 24, 0.40)),
    "anvil": (at(ANVIL, 1, -6, 0.96), None),
    "still": (all_of(circle(22, -18, 18), slab(-24, -14, -12, 4), slab(-40, 40, 4, 46)), all_of(path("M -18 -14 L -18 -34 C -18 -44 -4 -44 2 -36 L 30 4", 6, "butt"), slab(22, 10, 42, 46, 3))),
    "loom": (all_of(slab(-46, -44, 46, -36), slab(-46, 36, 46, 44), *[slab(x, -36, x + 4, 36) for x in range(-36, 36, 11)]), all_of(slab(-46, 2, 46, 9), slab(-46, 14, 46, 21), slab(-46, 26, 46, 33))),
    "cold_bench": (TRADES["coldwork"][0], TRADES["coldwork"][1]),
    "bench_fine": (cut(circle(30, -8, -8), circle(21, -8, -8)), all_of(line(11, (15, 15), (42, 42), cap="round"), at(cog(8, 13, 9), -8, -8))),
}
EFFECTS = {  # drawing, colour
    "burn": (FLAME, HEART_OF_FLAME, "#f07a28"), "poison": (cut(DROP, at(SKULL, 0, 16, 0.62)), None, "#8fb23f"), "bleed": (all_of(at(DROP, -10, 0, 0.86), at(DROP, 28, 22, 0.44)), None, "#c22f22"),
    "chill": (around(all_of(line(6, (0, 0), (0, -46)), line(5, (0, -28), (-11, -40)), line(5, (0, -28), (11, -40))), 6), None, "#8fc4da"),
    "slow": (at(BOOT, 2, -8, 0.82), path("M -44 36 C -30 26 -22 46 -8 36 C 6 26 14 46 28 36 C 34 32 40 32 46 36", 6), "#8b96a3"), "root": (at(BOOT, 0, -16, 0.72), all_of(line(6, (-10, 12), (-34, 30), (-44, 48)), line(6, (2, 12), (0, 48)), line(6, (16, 12), (30, 28), (46, 46))), "#a07b48"),
    "stun": (STAR(5, 40, 17, -2, 8), all_of(STAR(5, 13, 5, 34, -34), STAR(5, 9, 3.6, -38, -36)), "#e3bd4c"), "shocked": (BOLT, all_of(line(6, (-46, -10), (-30, 0)), line(6, (46, 10), (30, 0))), "#63c9ea"),
    "weak": (cut(at(SLEDGE, 0, 2, 0.94, 0), poly([(-20, 2), (20, 12), (20, 18), (-20, 8)])), arrow(0.1, (0, 0), (0, 0.1)), "#a59b86"), "exposed": (cut(SHIELD, CRACK(8)), None, "#d9682e"),
    "silence": (all_of(poly([(-46, -14), (-26, -14), (0, -36), (0, 36), (-26, 14), (-46, 14)])), all_of(line(8, (14, -16), (44, 16)), line(8, (44, -16), (14, 16))), "#a88fb5"), "dark": (cut(LAMP, circle(0.1)), all_of(ring(10, 5, 0, 8), line(8, (-38, 42), (38, -34))), "#77808c"),
    "haste": (all_of(poly([(-44, -30), (-26, -30), (2, 0), (-26, 30), (-44, 30), (-16, 0)]), poly([(0, -30), (18, -30), (46, 0), (18, 30), (0, 30), (28, 0)])), None, "#74c57e"),
    "fury": (all_of(at(slab(-22, -18, 22, 20, 7), 0, 0), slab(-16, 18, 18, 46)), all_of(*[line(5, (x, -26), (x * 1.5, -46)) for x in (-22, 0, 22)], *[slab(x, -18, x + 2.6, 4) for x in (-12, -1, 10)]), "#d8412a"),
    "guard": (SHIELD, None, "#7fa3c7"), "regen": (at(PLUS, 0, 0, 0.72), all_of(arc(43, -60, 200, 6), poly([(-52, -12), (-30, -16), (-44, 6)])), "#6fbf66"),
    "shield": (cut(poly([(0, -48), (42, -24), (42, 24), (0, 48), (-42, 24), (-42, -24)]), poly([(0, -36), (31, -18), (31, 18), (0, 36), (-31, 18), (-31, -18)])), poly([(0, -24), (21, -12), (21, 12), (0, 24), (-21, 12), (-21, -12)]), "#9ac4d6"),
    "hidden": (cut(EYE, line(17, (-40, 40), (40, -40))), line(7, (-38, 38), (38, -38)), "#8d9a86"), "marked": (all_of(ring(36, 7), *[at(slab(-3.5, -50, 3.5, -22), 0, 0, 1, a) for a in (0, 90, 180, 270)]), circle(7), "#d5b04b"),
    "fed": (curve("M -44 -2 L 44 -2 C 44 26 26 38 12 40 L 12 46 L -12 46 L -12 40 C -26 38 -44 26 -44 -2 Z"), all_of(path("M -14 -12 C -22 -22 -6 -30 -14 -42", 6), path("M 12 -12 C 4 -22 20 -30 12 -42", 6)), "#c99a56"),
    "warm": (all_of(circle(18), *[at(slab(-3.6, -46, 3.6, -26, 2), 0, 0, 1, a) for a in range(0, 360, 45)]), None, "#e89a3c"), "hacked": (cut(slab(-46, -38, 46, 26, 3), slab(-37, -29, 37, 17)), all_of(line(7, (-24, -18), (-10, -6), (-24, 6)), slab(-4, 2, 20, 9), slab(-22, 34, 22, 41)), "#4fd0b8"),
    "taunted": (all_of(poly([(-34, -46), (34, -46), (12, 14), (-12, 14)]), circle(12, 0, 34)), None, "#d6512c"),
}


def tile(paint, pale, color, plain=False, seed=0):
    """A square of dark steel with the drawing sunk into it. `plain` things sit on a round boss."""
    n = 128; p = Plate(n, n, (seed * 53 % 760, seed * 29 % 760)); out = p.box(-9, -9, n + 9, n + 9); p.solid(out); p.steel(out, "#4a5152", 0.44, dirt=0.7); tint = hexa(color)
    near = np.hypot(p.X - 64, p.Y - 60) / 64; p.col *= (1.08 - 0.62 * step(near, 0.25, 1.35))[..., None]; p.col = mix(p.col, tint * 0.16, 0.30 * step(near, 1.15, 0.1)[..., None])
    if plain: boss = p.disc(64, 64, 57); p.rise(boss, 2.2, 3); groove = 1.7 - np.abs(np.hypot(p.X - 64, p.Y - 64) - 51.5); p.rise(groove, -1.6, 1.5); p.col *= (1 - 0.45 * np.clip(-boss, 0, 1))[..., None]
    k = 0.80 if plain else 1.02
    def sink(draw, tone, bright):
        if draw is None: return
        def go(c, q): c.save(); c.translate(64, 64); c.scale(k, k); draw(c, q); c.restore()
        m = press(go, n, n); d = p.shape(go); rim = np.clip(d + 2.6, 0, 2.6) / 2.6 * (d < 0.6); p.col *= (1 - 0.72 * np.clip(rim, 0, 1))[..., None]; p.z -= 2.6 * np.clip((d + 1.2) / 2.4, 0, 1)
        shade = 0.80 + 0.34 * p.tex("blot", 11, 5); worn = step(p.tex("chip", 300, 50), 0.90, 0.95) * 0.75
        fill = tone * shade[..., None] * bright * (1.12 - 0.34 * p.Y / n)[..., None]; fill = mix(fill, hexa("#2b2a27"), worn[..., None]); p.col += (fill - p.col) * m[..., None]; p.met *= 1 - m; p.rough += (0.55 - p.rough) * m
    sink(paint, tint, 1.18); sink(pale, hexa("#e2dac4"), 0.94)
    p.scratch(out, 0.45, seed * 41, 60); p.dirt(0.28); return p


def finish(p, key=1.45): return p.shot(key=key, grain=0.008)


def pack_of(name):
    kind = name.split("_")[-1]
    if name.startswith("skill_"):
        flat = {s["icon"].split("/")[1]: not s.get("acts") for f in (ROOT / "content/skills").glob("*.json") for s in json.loads(f.read_text()).get("skills", []) if s.get("icon", "").startswith(name + "/")}
        out = {}
        for i, (k, (a, b)) in enumerate(SKILLS[kind].items()):
            extra = EXTRA.get((kind, k)); out[k] = finish(tile(cut(a, extra) if extra else a, b, ACCENT[kind], flat.get(k, False), i * 7 + len(kind)))
        return out
    if name == "classes": return {k: finish(tile(a, b, ACCENT[k], True, i * 11)) for i, (k, (a, b)) in enumerate(CLASSES.items())}
    if name == "effects": return {k: finish(tile(a, b, c, False, i)) for i, (k, (a, b, c)) in enumerate(EFFECTS.items())}
    group, color = (TRADES, "#c98f45") if name == "trades" else (STATIONS, "#8fa39a")
    return {k: finish(tile(a, b, color, False, i * 5)) for i, (k, (a, b)) in enumerate(group.items())}


def save(name, pics):
    """Cells of 128, sixteen across."""
    names = list(pics); rows = -(-len(names) // 16); sheet = np.zeros((128 * rows, 128 * min(16, len(names)), 4), "u1"); frames = []
    for i, n in enumerate(names): x, y = i % 16 * 128, i // 16 * 128; sheet[y:y + 128, x:x + 128] = (bleed(pics[n]) * 255 + 0.5).clip(0, 255).astype("u1"); frames.append([x, y, 128, 128, 64, 64])
    webp(sheet, ROOT / f"art/icons/{name}.webp", 90)
    (ROOT / f"art/icons/{name}.json").write_text(json.dumps({"size": [sheet.shape[1], sheet.shape[0]], "zmax": 1.0, "frames": frames, "names": {n: i for i, n in enumerate(names)}}, separators=(",", ":"))); print(name, len(names), flush=True)


if __name__ == "__main__":
    for name in sys.argv[1:] or [f"skill_{k}" for k in SKILLS] + ["classes", "trades", "stations", "effects"]: save(name, pack_of(name))

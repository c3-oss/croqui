#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy", "scipy", "pillow", "skia-python"]
# ///
"""The word, the chart of the valley and the opening picture.

forge/title.py logo chart     writes art/ui/logo.webp and art/ui/chart.webp
tools/heavy blender -b --factory-startup -P forge/title.py         renders the opening picture, then `title.py title` finishes it
forge/title.py places [map ...]   grades .build/look/place_<map>.png into art/ui/places/<map>.webp"""
import math, random, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / ".build/title_frame"


# ---------------------------------------------------------------- the word

def logo():
    import skin as k
    w, h, size = 1360, 470, 520
    f = dict(name="BigShouldersStencil", wght=900, opsz=72); face = k.font(f["name"], size, wght=900, opsz=72); box = k.press(k.text("ERMO", 40, 700, size, f["name"], "left", wght=900, opsz=72), 1400, 800, 1).max(1).nonzero()[0]; base = 700 - box[-1] + h - 24; size = size * (h - 48) / (box[-1] - box[0]); base = h - 24 - (box[-1] - 700) * (h - 48) / (box[-1] - box[0]); face = k.font(f["name"], size, wght=900, opsz=72); widths = [face.measureText(c) for c in "ERMO"]; gap = 26; x = (w - sum(widths) - gap * 3) / 2; spots = []
    for c, v in zip("ERMO", widths): spots.append((c, x)); x += v + gap
    p = k.Plate(w, h); d = p.shape(lambda c, q: [k.text(l, x, base, size, "BigShouldersStencil", "left", wght=900, opsz=72)(c, q) for l, x in spots])
    p.solid(d); p.steel(d, "#7c7a73", 0.42); p.rise(d, 7.0, 5.0)
    p.enamel(d - 1.0, "#c9bd9d", 0.16, 0.46); low = k.step(p.Y, h * 0.35, h * 0.95) * np.clip(d, 0, 1)
    p.col *= (1 - 0.30 * low * p.tex("cloud", 60, 20))[..., None]
    run = np.zeros((p.h * k.S, p.w * k.S), "f4"); rnd = np.random.default_rng(5)
    for _ in range(46):   # rust runs down from the stencil bridges and the top edges
        cx, top, long, wide = rnd.uniform(60, w - 60), rnd.uniform(40, 300), rnd.uniform(40, 190), rnd.uniform(1.2, 5.5); t = np.clip((p.Y - top) / long, 0, 1); run = np.maximum(run, np.exp(-((p.X - cx + 2.5 * np.sin(p.Y * 0.05 + cx)) / (wide * (1 + 0.5 * t))) ** 2) * (1 - t) * (p.Y > top) * rnd.uniform(0.35, 0.95))
    m = run * np.clip(d - 1, 0, 1) * (0.45 + 0.8 * p.tex("blot", 9, 4)); p.col += (k.hexa("#6a3518") - p.col) * np.clip(m, 0, 0.85)[..., None]; p.rough += (0.8 - p.rough) * np.clip(m, 0, 1)
    hurt = k.step(p.tex("cloud", 210, 90) + 0.35 * k.step(p.Y, h * 0.55, h) + 0.25 * k.step(p.X, w * 0.55, w), 0.62, 0.98); near = np.exp(-np.clip(d, 0, None) / 7)   # wear gathers in a few places and along edges
    v = 0.62 * p.tex("chip", 120, 40) + 0.38 * p.tex("blot", 60, 210) + 0.30 * hurt + 0.24 * near * (0.35 + p.tex("cloud", 30, 300)); on = np.clip(d - 0.5, 0, 1)
    prime, bare, ox = k.step(v, 0.915, 0.93) * on, k.step(v, 0.965, 0.98) * on, k.step(v, 1.0, 1.10) * on
    for m, c, met, r in ((prime, k.hexa("#5a2d1c"), 0, 0.7), (bare, k.hexa("#7d7b74") * (0.6 + 0.8 * p.tex("brush"))[..., None], 1, 0.4), (ox, k.hexa("#5b2a13") * (0.55 + 1.0 * p.tex("blot", 7, 70))[..., None], 0, 0.85)): p.col += (c - p.col) * m[..., None]; p.met += (met - p.met) * m; p.rough += (r - p.rough) * m
    p.z -= 0.9 * prime + 0.5 * bare; p.scratch(d - 1, 0.8, 60, 200); p.scratch(d - 1, 0.5, 330, 90)
    for c, x0 in spots:
        for bx, by in (((x0 + 34), 92), ((x0 + 34), 384)):
            if p.a[int(by * k.S), int(bx * k.S)] > 0.99 and d[int(by * k.S), int(bx * k.S)] > 16: p.screw(bx, by, 10, (bx * 7) % 180)
    p.dirt(0.75, "#1a130c"); return p.shot(key=1.05)


# ---------------------------------------------------------------- the chart

PLACES = dict(halfway=(576, 520), verge=(800, 420), cinder=(1024, 360), lowwater=(640, 720), fulfilment=(1184, 500), tether=(992, 740), white=(1312, 700), relay=(1440, 480), glasswood=(1312, 240), choir=(1504, 120))
W, H = 1600, 1000


def _curve(points, n=14):
    p = np.array([points[0], *points, points[-1]], "f"); out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False): out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array([*out, p[-2]])


def _noise(seed, low, high, slope=1.0):
    """Clouds over the sheet, evenly spread over 0..1, between two wavelengths in pixels."""
    rnd = np.random.default_rng(seed); f = np.fft.rfft2(rnd.standard_normal((H + 200, W + 200))); k = np.hypot(np.fft.fftfreq(H + 200)[:, None], np.fft.rfftfreq(W + 200)[None]); k[0, 0] = 1
    v = np.fft.irfft2(f * (k ** -slope) * (k > 1 / high) * (k < 1 / low), (H + 200, W + 200))[:H, :W].astype("f4"); s = v.std(); return np.clip(0.5 + v / s / 4.4, 0, 1)


def chart(q=1.5):
    """Drawn in units of 1600 x 1000, `q` pixels each."""
    import skia
    import scipy.ndimage as nd
    from skin import font, hexa, mix, srgb, step
    HQ, WQ = int(H * q), int(W * q); Y, X = np.mgrid[0:HQ, 0:WQ].astype("f4") / q; _noise = lambda *a: nd.zoom(globals()["_noise"](*a), q, order=1)[:HQ, :WQ]; G_ = lambda v, s: nd.gaussian_filter(v, s * q); slope = lambda v: [g * q for g in np.gradient(v)]; rnd = random.Random(12); C = skia.Paint
    def sheet(draw, scale=2):
        """Colour (not multiplied) and cover of what `draw(canvas)` paints."""
        s = skia.Surface(WQ * scale, HQ * scale); c = s.getCanvas(); c.clear(0); c.scale(scale * q, scale * q); draw(c); a = s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType); a = sum(a[i::scale, j::scale].astype("f4") for i in range(scale) for j in range(scale)) / (255 * scale ** 2); return a[..., :3], a[..., 3]
    def paint(color, w=0, a=1.0, cap=C.kRound_Cap, dash=None):
        r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5)); q = C(AntiAlias=True, Color=skia.ColorSetARGB(int(a * 255), r, g, b))
        if w: q.setStyle(C.kStroke_Style); q.setStrokeWidth(w); q.setStrokeCap(cap); q.setStrokeJoin(C.kRound_Join)
        if dash: q.setPathEffect(skia.DashPathEffect.Make(dash, 0))
        return q
    def path(points, close=False):
        p = skia.Path(); p.addPoly([skia.Point(float(x), float(y)) for x, y in points], close); return p
    def over(img, layer, k=1.0): c, a = layer; a = (a * k)[..., None]; c = np.divide(c * k, a, out=np.zeros_like(c), where=a > 1e-4); return img + (np.clip(c, 0, 1) - img) * a
    def type_(c, words, x, y, size, color, name="BarlowCondensed-SemiBold", align="center", turn=0, a=1.0, space=0, bold=0):
        f = font(name, size); q = paint(color, a=a); bold and (q.setStyle(C.kStrokeAndFill_Style), q.setStrokeWidth(bold), q.setStrokeJoin(C.kRound_Join)); w = sum(f.measureText(l) + space for l in words) - space if space else f.measureText(words); c.save(); c.translate(x, y); c.rotate(turn); x = -w * {"center": 0.5, "left": 0, "right": 1}[align]
        if space:
            for l in words: c.drawString(l, x, 0, f, q); x += f.measureText(l) + space
        else: c.drawString(words, x, 0, f, q)
        c.restore()

    # the ground: hills in the north and east, flats and water in the south
    hill = _noise(3, 26, 420, 1.7); rise = np.clip(0.18 + 0.75 * step(X, 820, 1560) * step(Y, 620, 60) + 0.35 * step(Y, 330, 0) + 0.25 * step(X, 260, 0) * step(Y, 800, 300), 0, 1); high = rise * (0.35 + hill)
    gy, gx = slope(G_(high, 2) * 60); shade = np.clip((-gx * 0.7 - gy * 0.7), -1, 1)
    coast = _curve([(300, 1000), (352, 930), (430, 868), (520, 846), (560, 800), (640, 792), (712, 800), (760, 846), (850, 838), (905, 800), (962, 806), (1010, 786), (1068, 812), (1130, 872), (1210, 905), (1290, 960), (1330, 1010)]); river = _curve([(1500, 40), (1420, 178), (1352, 330), (1236, 372), (1130, 424), (1010, 492), (900, 540), (812, 604), (742, 640), (700, 700), (668, 760), (650, 830)])
    img = np.empty((HQ, WQ, 3), "f4"); img[:] = [int("d8cfac"[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    green, tan_ = np.array([0.72, 0.76, 0.58], "f4"), np.array([0.80, 0.70, 0.53], "f4"); img = mix(img, green, (0.55 * step(_noise(7, 90, 500, 1.4), 0.42, 0.62) * (1 - step(high, 0.32, 0.5)))[..., None]); img = mix(img, tan_, step(high, 0.34, 0.8)[..., None] * 0.8); img *= (1 + 0.17 * shade)[..., None]
    level = high * 15; line = np.abs(level - np.round(level)) / np.maximum(np.hypot(*slope(level)), 1e-3); fat = (np.round(level) % 5 == 0); img = mix(img, np.array([0.55, 0.40, 0.26], "f4"), (np.clip(1.0 - line / np.where(fat, 1.0, 0.62), 0, 1) * np.where(fat, 0.55, 0.34) * step(high, 0.22, 0.30))[..., None])

    streets = [((640, 700), 150, 118, 12, 15), ((520, 560), 92, 60, -20, 17), ((800, 420), 104, 66, 24, 21), ((700, 330), 70, 48, 8, 20), ((400, 470), 74, 50, -8, 20), ((905, 700), 96, 56, 4, 18), ((1010, 730), 70, 44, -6, 16), ((1110, 560), 70, 46, 20, 20), ((250, 640), 60, 44, 14, 20)]
    def printed(c):
        water = path([*coast, (1330, 1100), (300, 1100)], True); c.drawPath(water, paint("#93b2b4"))
        for i in range(1, 6): c.save(); c.clipPath(water, doAntiAlias=True); c.drawPath(path(coast), paint("#5f8a92", 1.0, 0.55 - 0.08 * i)); c.translate(0, 9 * i); c.drawPath(path(coast), paint("#5f8a92", 0.9, 0.5 - 0.08 * i)); c.restore()
        c.drawPath(path(river), paint("#5f8a92", 9)); c.drawPath(path(river), paint("#93b2b4", 6.5))
        for (x, y), rx, ry, turn, gap in streets:
            edge = path([(x + rx * (0.82 + 0.26 * rnd.random()) * math.cos(a), y + ry * (0.82 + 0.26 * rnd.random()) * math.sin(a)) for a in np.linspace(0, 6.283, 17)[:-1]], True); c.drawPath(edge, paint("#c98f6a", a=0.80)); c.save(); c.clipPath(edge, doAntiAlias=True); c.translate(x, y); c.rotate(turn)
            for i in range(-14, 15): j = i * gap + rnd.uniform(-2, 2); c.drawLine(-240, j, 240, j, paint("#f0e6cc", 3.4 if i % 4 == 0 else 1.8)); j = i * gap * 1.3 + rnd.uniform(-3, 3); c.drawLine(j, -240, j, 240, paint("#f0e6cc", 3.4 if i % 5 == 0 else 1.8))
            c.restore()
        c.drawPath(path([(930, 790), (930, 836), (946, 836), (946, 796), (972, 796), (972, 842), (988, 842), (988, 792), (1016, 788), (1016, 838), (1032, 838), (1032, 798)]), paint("#6d6a5c", 4))
        for x, y in ((1262, 668), (1290, 730), (1350, 742), (1380, 690), (1336, 654)): c.drawPath(path([(x + rnd.uniform(26, 44) * math.cos(a), y + rnd.uniform(14, 24) * math.sin(a)) for a in np.linspace(0, 6.283, 13)[:-1]], True), paint("#ece7d6", a=0.75))
        for _ in range(420):   # woods in the north-east
            a, q = rnd.uniform(0, 6.283), rnd.random() ** 0.6; x, y = 1318 + 140 * q * math.cos(a), 232 + 92 * q * math.sin(a); c.drawCircle(x, y, rnd.uniform(2.2, 4.6), paint(rnd.choice(("#7f9a66", "#8fa873", "#6f8a5a")), a=0.8))
        minor = [[(576, 520), (600, 420), (690, 330), (720, 190), (700, 0)], [(400, 470), (330, 330), (210, 230), (120, 0)], [(400, 470), (250, 640), (180, 800), (60, 900)], [(700, 330), (800, 420)], [(1024, 360), (980, 210), (1040, 90), (1010, 0)], [(1110, 560), (1184, 500), (1300, 520), (1440, 480), (1600, 520)], [(905, 700), (860, 560), (800, 420)], [(1312, 700), (1460, 760), (1600, 748)], [(250, 640), (420, 760), (640, 720)], [(1312, 240), (1180, 170), (1040, 90)], [(1110, 560), (1080, 660), (992, 740)]]
        major = [[(576, 520), (690, 486), (800, 420), (900, 382), (1024, 360)], [(576, 520), (590, 620), (640, 720)], [(1024, 360), (1110, 420), (1184, 500)], [(640, 720), (760, 744), (880, 726), (992, 740)], [(1184, 500), (1110, 640), (992, 740)], [(992, 740), (1150, 744), (1312, 700)], [(1312, 700), (1390, 600), (1440, 480)], [(1440, 480), (1400, 340), (1312, 240)], [(1312, 240), (1400, 160), (1504, 120)], [(1312, 240), (1170, 274), (1024, 360)]]
        trunk = [[(-20, 566), (180, 548), (400, 556), (576, 520), (760, 540), (960, 600), (1150, 610), (1330, 590), (1620, 640)], [(470, -20), (500, 160), (540, 340), (576, 520), (548, 660), (470, 800), (380, 910), (330, 1020)]]
        for l in minor: c.drawPath(path(_curve(l)), paint("#a08b68", 4.6)); 
        for l in minor: c.drawPath(path(_curve(l)), paint("#f2e9d0", 2.8))
        for l in major: c.drawPath(path(_curve(l)), paint("#8d5a2c", 7.4))
        for l in major: c.drawPath(path(_curve(l)), paint("#e2b254", 5))
        for l in trunk: c.drawPath(path(_curve(l)), paint("#7a2f20", 12))
        for l in trunk: c.drawPath(path(_curve(l)), paint("#cf6a43", 9)); c.drawPath(path(_curve(l)), paint("#f2dfb8", 1.4))
        x, y = PLACES["halfway"]
        for a in (45, 135, 225, 315): cx, cy = x + 25 * math.cos(math.radians(a)), y + 25 * math.sin(math.radians(a)); c.drawCircle(cx, cy, 15, paint("#7a2f20", 7)); c.drawCircle(cx, cy, 15, paint("#cf6a43", 4.6))
        rail = _curve([(0, 420), (240, 440), (480, 470), (720, 600), (920, 690), (1040, 660), (1184, 520), (1290, 440), (1600, 400)]); c.drawPath(path(rail), paint("#4a463c", 2.2)); c.drawPath(path(rail), paint("#4a463c", 6.5, cap=C.kButt_Cap, dash=[1.6, 11]))
        for x, y, t in ((250, 552, "9"), (930, 590, "9"), (1480, 612, "9"), (512, 206, "4"), (508, 744, "4")): c.drawRoundRect(skia.Rect.MakeXYWH(x - 16, y - 14, 32, 28), 5, 5, paint("#24524a")); c.drawRoundRect(skia.Rect.MakeXYWH(x - 14, y - 12, 28, 24), 4, 4, paint("#e8e0c8", 1.4)); type_(c, t, x, y + 8.6, 25, "#f0e9d4")
        for x, y, t in ((900, 368, "31"), (1100, 402, "31"), (820, 760, "12"), (1240, 740, "12"), (1398, 560, "18"), (1356, 180, "18")): c.drawOval(skia.Rect.MakeXYWH(x - 20, y - 13, 40, 26), paint("#efe6cb")); c.drawOval(skia.Rect.MakeXYWH(x - 20, y - 13, 40, 26), paint("#4a463c", 1.3)); type_(c, t, x, y + 8, 23, "#2b2822")
        for t, x, y in (("ORCHARD PARK", 672, 276), ("WESTFIELD", 392, 476), ("LONG ACRE", 212, 706), ("MILL SIDE", 868, 652), ("DEPOT ROAD", 1084, 594), ("SOUTH CROSS", 466, 624), ("GARDEN ESTATES", 780, 346)): type_(c, t, x, y, 25, "#2b231a", space=1.4)
        for t, x, y, s, r, sp in (("THE BASIN", 690, 930, 30, 0, 16), ("EAST RANGE", 1500, 300, 24, 62, 7), ("THE FLATS", 1450, 790, 24, 0, 9), ("NORTH DOWNS", 880, 116, 26, -4, 9)): type_(c, t, x, y, s, "#2f5560" if "BASIN" in t else "#5f4630", "BarlowCondensed-Medium", turn=r, space=sp, a=0.85)
        for i in range(9): x = 100 + i * 175; type_(c, "ABCDEFGHI"[i], x + 87, 25, 22, "#4a3d2d"); type_(c, "ABCDEFGHI"[i], x + 87, 987, 22, "#4a3d2d"); c.drawLine(x, 34, x, H - 34, paint("#5f8a92", 0.8, 0.45))
        for i in range(5): y = 90 + i * 175; type_(c, str(i + 1), 20, y + 93, 22, "#4a3d2d"); type_(c, str(i + 1), W - 20, y + 93, 22, "#4a3d2d"); c.drawLine(34, y, W - 34, y, paint("#5f8a92", 0.8, 0.45))
        c.drawRect(skia.Rect.MakeLTRB(35, 35, W - 35, H - 35), paint("#5a4c3a", 2.4)); c.drawRect(skia.Rect.MakeLTRB(41, 41, W - 41, H - 41), paint("#5a4c3a", 0.9))
        c.drawRect(skia.Rect.MakeLTRB(66, 64, 390, 214), paint("#7a2f20")); c.drawRect(skia.Rect.MakeLTRB(72, 70, 384, 208), paint("#e8dcbc", 1.6)); type_(c, "THE VALLEY", 86, 132, 68, "#e8dcbc", align="left"); type_(c, "ROADS AND SERVICES", 88, 166, 27, "#e8dcbc", "BarlowCondensed-Medium", "left"); type_(c, "EDITION 2031      1 : 150 000", 88, 193, 17, "#e8dcbc", "BarlowCondensed-Medium", "left")
        c.drawRect(skia.Rect.MakeLTRB(66, 728, 330, 944), paint("#e6dcbd")); c.drawRect(skia.Rect.MakeLTRB(66, 728, 330, 944), paint("#5a4c3a", 1.8)); type_(c, "LEGEND", 80, 758, 26, "#2b2822", align="left")
        for i, (t, col, w_) in enumerate((("Trunk road", "#cf6a43", 8), ("Main road", "#e2b254", 5), ("Railway", "#4a463c", 2.5), ("Hospital", None, 0), ("Fuel, open at night", None, 0), ("Beach", None, 0))):
            y = 790 + 28 * i
            if col: c.drawLine(82, y - 5, 118, y - 5, paint(col, w_))
            else: c.drawRoundRect(skia.Rect.MakeXYWH(90, y - 16, 21, 21), 3, 3, paint("#2f5f55")); type_(c, "HFB"[i - 3], 100.5, y + 1, 20, "#f0e9d4")
            type_(c, t, 130, y + 2, 25, "#2b2822", "BarlowCondensed-Medium", "left")
        for i in range(4): c.drawRect(skia.Rect.MakeXYWH(1180 + 60 * i, 934, 60, 7), paint("#3d3a32" if i % 2 == 0 else "#e6dcbd")); c.drawRect(skia.Rect.MakeXYWH(1180 + 60 * i, 934, 60, 7), paint("#3d3a32", 1.2)); type_(c, str(i * 5), 1180 + 60 * i, 927, 21, "#2b2822")
        type_(c, "20 km", 1432, 927, 21, "#2b2822"); c.drawPath(path([(1520, 870), (1530, 924), (1520, 914), (1510, 924)], True), paint("#3d3a32")); type_(c, "N", 1520, 862, 22, "#3d3a32")
    img = over(img, sheet(printed)); fade = step(_noise(21, 40, 380, 1.3), 0.40, 0.75); img = mix(img, np.array([0.80, 0.755, 0.62], "f4"), (0.12 + 0.26 * fade)[..., None])

    # by hand: three people, three pens
    red, blue, black = "#8a170d", "#142f55", "#12100d"
    def wob(points, k=1.6): p = _curve(points, 10); return p + np.array([[rnd.gauss(0, k * 0.35), rnd.gauss(0, k * 0.35)] for _ in p])
    def loop(x, y, rx, ry, turns=1.15, a0=-1.9): return [(x + rx * (1 + 0.05 * math.sin(3 * a + x)) * math.cos(a), y + ry * (1 + 0.06 * math.cos(2 * a + y)) * math.sin(a) + 2.5 * (a - a0)) for a in np.linspace(a0, a0 + 6.283 * turns, 46)]
    def note(c, lines, x, y, size, color, turn=0, name="ReenieBeanie", align="center"):
        for i, l in enumerate(lines): t = math.radians(turn); type_(c, l, x - math.sin(t) * i * size * 0.74, y + math.cos(t) * i * size * 0.74, size, color, name, align, turn, bold=1.3)
    def arrow(c, points, color, w=2.6): p = wob(points, 1); c.drawPath(path(p), paint(color, w)); e, d = p[-1], p[-1] - p[-6]; d = d / np.linalg.norm(d); n = np.array([-d[1], d[0]]); c.drawPath(path([e - d * 13 + n * 8, e, e - d * 13 - n * 8]), paint(color, w))
    def hand(c):
        for (x, y), (rx, ry), col in ((PLACES["halfway"], (54, 44), red), (PLACES["tether"], (46, 36), red), (PLACES["relay"], (42, 36), red)): c.drawPath(path(loop(x, y, rx, ry)), paint(col, 3.6, 0.85))
        flood = [(512, 860), (520, 800), (508, 752), (540, 716), (536, 668), (584, 640), (630, 652), (668, 618), (716, 634), (722, 676), (764, 700), (752, 748), (786, 790), (770, 850)]; c.save(); c.clipPath(path([*_curve(flood)], True), doAntiAlias=True)
        for i in range(44): x = 470 + i * 9; c.drawPath(path(wob([(x, 880), (x + 50, 760), (x + 98, 620)], 1.2)), paint(blue, 1.7, 0.50))
        c.restore(); c.drawPath(path(wob(flood)), paint(blue, 2.8, 0.85))
        for i in range(34): a = rnd.uniform(0, 6.283); q = rnd.random() ** 0.5; x, y = 1030 + 74 * q * math.cos(a), 348 + 44 * q * math.sin(a); c.drawPath(path([(x - 9, y + 7), (x - 2, y - 7), (x + 2, y + 5), (x + 9, y - 8)]), paint(black, 1.8, 0.6))
        for i in range(3): c.drawPath(path(wob([(1060 + 13 * i, 318), (1094 + 15 * i, 292), (1112 + 17 * i, 250), (1158 + 15 * i, 224)], 2)), paint(black, 2.2, 0.55))
        for i in range(40): x, y = 1240 + (i % 8) * 19 + (i // 8 % 2) * 9, 662 + (i // 8) * 17; (abs(x - 1312) > 22 or abs(y - 700) > 20) and c.drawLine(x - 4, y + 4, x + 4, y - 4, paint(blue, 1.7, 0.8))
        for _ in range(30): a = rnd.uniform(0, 6.283); q = rnd.uniform(0.35, 1); x, y = 1312 + 122 * q * math.cos(a), 236 + 78 * q * math.sin(a); s = rnd.uniform(5, 11); c.drawPath(path([(x, y - s), (x + s * 0.42, y), (x, y + s * 0.5), (x - s * 0.42, y)], True), paint(blue, 1.6, 0.75))
        for l, x0, y0 in (([(505, 158), (530, 176)], 0, 0), ([(530, 156), (506, 180)], 0, 0), ([(212, 536), (240, 566)], 0, 0), ([(242, 534), (212, 568)], 0, 0), ([(1158, 158), (1184, 184)], 0, 0), ([(1186, 156), (1158, 186)], 0, 0), ([(1530, 616), (1558, 642)], 0, 0), ([(1558, 614), (1530, 644)], 0, 0)): c.drawPath(path(wob(l, 0.6)), paint(red, 4.4, 0.9))
        for y in (869, 897, 925): c.drawPath(path(wob([(80, y), (200, y - 5), (318, y - 1)], 1.2)), paint(red, 2.8, 0.9))
        note(c, ["bridge down"], 554, 180, 42, red, -5, align="left"); note(c, ["nobody came", "back this way"], 226, 606, 42, black, -3); note(c, ["they still deliver"], 1004, 476, 42, blue, -4); note(c, ["DOGS"], 726, 388, 37, red, -10, "CoveredByYourGrace")
        note(c, ["burning since '33.", "wind from the west"], 902, 286, 41, black, -4); note(c, ["water to here.", "do not drink it"], 408, 680, 42, blue, -6, align="center"); note(c, ["lights on all night.", "WHO PAYS?"], 1228, 354, 40, red, -4); note(c, ["boats. good people.", "bring steel"], 1046, 892, 42, black, -3)
        note(c, ["ten thousand mirrors", "cover your eyes"], 1330, 838, 42, blue, 3); note(c, ["they are listening", "be polite"], 1562, 398, 41, black, -4, align="right"); note(c, ["do NOT", "sleep here"], 1170, 124, 45, red, -8, "CoveredByYourGrace"); note(c, ["04:10"], 1424, 86, 44, red, -6, "CoveredByYourGrace"); note(c, ["start here"], 650, 456, 42, red, -8)
        arrow(c, [(1222, 160), (1250, 176), (1268, 200)], red, 3.2); arrow(c, [(1450, 92), (1468, 96), (1486, 106)], red, 3.0); arrow(c, [(1262, 398), (1250, 432), (1216, 470)], red, 2.8); note(c, ["ask before you fold it.  R."], 82, 250, 41, blue, -1, align="left"); note(c, ["sheltered 2 nights", "roof ok, well ok"], 392, 388, 38, blue, -4); c.drawPath(path([(222, 392), (222, 374), (236, 360), (250, 374), (250, 392), (222, 392)]), paint(blue, 2.4, 0.9))
        for i in range(5): c.drawLine(866 + 8 * i, 197, 862 + 8 * i, 224, paint(black, 3.0))
        c.drawLine(852, 218, 908, 204, paint(black, 3.0)); note(c, ["days on foot"], 922, 222, 41, black, -3, align="left")
    img = over(img, sheet(hand))

    # what the years did to the paper
    lum = np.ones((HQ, WQ), "f4"); fold = np.zeros((HQ, WQ), "f4"); worn = np.zeros((HQ, WQ), "f4"); wave = _noise(31, 30, 300, 1.2) - 0.5
    for i, x in enumerate((400, 800, 1200)): d = X - x - wave * 5; s = 1 if i % 2 else -1; lum *= 1 + s * 0.10 * np.exp(-np.abs(d) / 46) * np.sign(d); fold = np.maximum(fold, np.exp(-(d / 1.6) ** 2)); worn = np.maximum(worn, np.exp(-np.abs(d) / 7))
    for i, y in enumerate((334, 667)): d = Y - y - wave * 5; s = 1 if i % 2 else -1; lum *= 1 + s * 0.09 * np.exp(-np.abs(d) / 46) * np.sign(d); fold = np.maximum(fold, np.exp(-(d / 1.6) ** 2)); worn = np.maximum(worn, np.exp(-np.abs(d) / 7))
    speck = _noise(41, 2, 14, 0.4); worn = np.clip(worn * 1.3 * step(speck, 0.40, 0.66), 0, 1); img = mix(img, np.array([0.83, 0.79, 0.68], "f4"), (worn * 0.75)[..., None]); lum *= 1 - 0.42 * fold * (0.4 + 0.8 * speck)
    cross = sum(np.exp(-np.hypot(X - x, Y - y) / (7 + 4 * wave)) for x in (400, 800, 1200) for y in (334, 667)); hole = step(cross + (speck - 0.5) * 0.35, 0.60, 0.66)
    blot = _noise(51, 40, 460, 1.5)
    def soak(x, y, r, k, color, soft=0.10):
        """A dried puddle: faint inside, dark at its rim."""
        nonlocal img; d = np.hypot(X - x, (Y - y) * 1.1) / r + (blot - 0.5) * 1.1; inside = step(d, 1.0, 1.0 - soft); rim = np.exp(-((d - 0.96) / 0.022) ** 2) + 0.5 * np.exp(-((d - 0.90) / 0.05) ** 2) * (d < 0.96); img = img * (1 - (np.clip(inside * 0.20 + rim * 0.50, 0, 1) * k)[..., None] * (1 - np.array(color, "f4")))
    soak(330, 330, 240, 0.75, (0.62, 0.46, 0.28)); soak(1130, 950, 260, 0.8, (0.60, 0.44, 0.27)); soak(1510, 300, 170, 0.6, (0.55, 0.42, 0.30)); soak(760, 180, 150, 0.5, (0.62, 0.48, 0.32))
    cup = np.hypot(X - 455, Y - 296) + (blot - 0.5) * 5; ring = (np.exp(-((cup - 58) / 3.2) ** 2) * 0.8 + np.exp(-((cup - 53) / 5) ** 2) * 0.4) * step(np.sin(np.arctan2(Y - 296, X - 455) * 1.0 + 0.6), -0.95, -0.2); img *= 1 - (ring * 0.6 * (0.6 + 0.6 * speck))[..., None] * np.array([0.45, 0.62, 0.80], "f4")
    grime_ = step(_noise(61, 60, 700, 1.4), 0.36, 0.86); img *= 1 - (grime_ * 0.24)[..., None] * np.array([0.75, 0.88, 1.0], "f4"); edge = np.minimum(np.minimum(X, W - X), np.minimum(Y, H - Y)); img *= 1 - (0.38 * np.exp(-edge / 62) * (0.6 + 0.8 * blot))[..., None] * np.array([0.80, 0.92, 1.0], "f4")
    for _ in range(170): x, y, r = rnd.uniform(0, W), rnd.uniform(0, H), rnd.expovariate(0.6) + 0.6; x0, x1, y0, y1 = (int(max(0, v * q)) for v in (x - r * 2, x + r * 2 + 2, y - r * 2, y + r * 2 + 2)); g = np.exp(-((X[y0:y1, x0:x1] - x) ** 2 + (Y[y0:y1, x0:x1] - y) ** 2) / r ** 2 / 0.8); img[y0:y1, x0:x1] *= 1 - (g * 0.6)[..., None] * np.array([0.6, 0.75, 0.9], "f4")
    for x0, y0, w_, h_, t in ((800, 100, 46, 150, 2), (1200, 860, 44, 130, -3), (170, 667, 150, 44, 1.5)):   # tape over the tears, gone brown
        c_, s_ = math.cos(math.radians(t)), math.sin(math.radians(t)); u, v = (X - x0) * c_ + (Y - y0) * s_, -(X - x0) * s_ + (Y - y0) * c_; m = step(np.minimum(w_ / 2 - np.abs(u), h_ / 2 + 1.5 * np.sin(u * 1.1) - np.abs(v)), 0, 1.5); img = mix(img, img * np.array([0.93, 0.80, 0.55], "f4") + 0.03, (m * 0.8)[..., None]); lum *= 1 + m * 0.05 * np.sin(u * 0.4 + v * 0.05) - 0.18 * np.exp(-(np.minimum(np.abs(w_ / 2 - np.abs(u)), np.abs(h_ / 2 - np.abs(v))) / 1.2) ** 2) * m
    ridge = sum((1 - np.abs(2 * _noise(71 + i, lo, hi, 1.9) - 1)) ** 3 * k for i, (lo, hi, k) in enumerate(((90, 600, 12), (40, 300, 4), (14, 90, 0.7)))); gy, gx = slope(G_(ridge, 1.2)); lum *= 1 + 0.17 * np.tanh((-gx * 0.6 - gy * 0.7) * 2.4); fibre = _noise(81, 1.8, 5, 0.1); lum *= 1 + (fibre - 0.5) * 0.10
    img = img * lum[..., None]; torn = step(edge - 5 - 9 * (blot - 0.35) - 5 * speck, 0, 1.6) * (1 - hole); lip = np.clip(torn - G_(torn, 2.2), 0, 1); img = mix(img, np.array([0.80, 0.76, 0.66], "f4"), (lip * 0.7)[..., None]); table = np.array([0.075, 0.080, 0.075], "f4") * (0.7 + 0.8 * speck[..., None])
    img = mix(table, img * np.array([0.92, 0.905, 0.88], "f4"), torn[..., None]); return np.clip(img, 0, 1)


# ---------------------------------------------------------------- the opening picture: what Blender draws

G = -24.0   # the ground of the hold, under the decks
LENS, TILT, HIGH = 32, 6.0, 3.6   # the eye: millimetres, degrees down, metres over the road


def places(*names):
    """The pictures shown while a map loads: frames of the game's own renderer from .build/look/place_<map>.png, brought to the light of the title."""
    import scipy.ndimage as nd
    from PIL import Image
    from skin import srgb, webp
    for name in names or [f.stem.removeprefix("place_") for f in sorted((ROOT / ".build/look").glob("place_*.png"))]:
        im = Image.open(ROOT / f".build/look/place_{name}.png").convert("RGB"); w, h = 1920, 1080; k = max(w / im.width, h / im.height); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); x, y = (im.width - w) // 2, (im.height - h) // 2; v = np.asarray(im.crop((x, y, x + w, y + h)), "f4") / 255; c = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
        hot = c * np.clip((c.max(-1, keepdims=True) - 0.35) / 0.4, 0, 1); c = c + sum(nd.gaussian_filter(hot, (r, r, 0)) * g for r, g in ((4, 0.10), (20, 0.10), (80, 0.14)))
        Y, X = np.mgrid[0:h, 0:w].astype("f4"); lum = c @ np.array((0.3, 0.59, 0.11), "f4"); gain = np.clip((0.050 / max(float(np.exp(np.log(lum + 0.002).mean())), 1e-4)) ** 0.5, 0.92, 1.3); c = c * gain * (1 - 0.50 * np.clip(np.hypot((X - 1060) / 1250, (Y - 500) / 760) - 0.40, 0, 1))[..., None]
        c = srgb(np.clip(c, 0, 1)); y_ = c.mean(-1, keepdims=True); c = y_ + (c - y_) * 0.94; c = c + np.array((0.010, 0.016, 0.020), "f4") * (1 - y_) + np.random.default_rng(4).standard_normal((h, w, 1)).astype("f4") * 0.009
        path = ROOT / f"art/ui/places/{name}.webp"; path.parent.mkdir(parents=True, exist_ok=True); webp((np.clip(c, 0, 1) * 255 + 0.5).astype("u1"), path, 82); print(name, path.stat().st_size // 1000, "KB", f"gain {gain:.2f}")


def touch(c, z):
    """What is painted over the frame before the weather: the words on the sign, and light on the pillars that carry the broken deck."""
    import scipy.ndimage as nd
    import skia
    from skin import font, step
    h, w = z.shape; f = w / 2560; Y, X = (q / f for q in np.mgrid[0:h, 0:w].astype("f4")); mid, right, down = np.array((2249.0, 735.5)), np.array((111.5, -15.5)), np.array((17.4, 110.5))
    U, V = np.linalg.solve(np.stack([right, down], 1), np.stack([(X - mid[0]).ravel(), (Y - mid[1]).ravel()])).reshape(2, h, w); board = np.abs(U) + np.abs(V) < 0.93; l = c.mean(-1); old = nd.binary_dilation(board & (np.abs(U) < 0.56) & (np.abs(V) < 0.42) & (l < 0.80 * nd.median_filter(l[::4, ::4], 25).repeat(4, 0).repeat(4, 1)[:h, :w]), iterations=max(1, int(3 * f))) & board
    good = (board & ~old).astype("f4"); soft = np.maximum(nd.gaussian_filter(good, 16 * f), 1e-4); fill = np.dstack([nd.gaussian_filter(c[..., i] * good, 16 * f) / soft for i in range(3)]); c = np.where(old[..., None], fill, c)
    s = skia.Surface(w, h); g = s.getCanvas(); m = skia.Matrix(); m.setAll(right[0] * f / 100, down[0] * f / 100, mid[0] * f, right[1] * f / 100, down[1] * f / 100, mid[1] * f, 0, 0, 1); g.concat(m); face = font("BigShouldersStencil", 50, wght=800, opsz=72)
    for word, y in (("LANE", -8), ("ENDS", 40)): g.drawString(word, -face.measureText(word) / 2, y, face, skia.Paint(AntiAlias=True, Color=0xFFFFFFFF))
    ink = np.asarray(s.toarray())[..., 3].astype("f4") / 255; rub = nd.gaussian_filter(np.random.default_rng(3).standard_normal((h, w)).astype("f4"), 2.2 * f); rub = 1 - 0.75 * step(rub / rub.std(), 1.15, 1.9); c = c * (1 - 0.90 * ink * rub)[..., None]
    pillar = step(z, 72, 73.5) * step(z, 94, 92.5) * ((X > 1120) & (X < 1190) | (X > 1245) & (X < 1318)); reach = step(Y, 740, 752) * np.exp(-np.clip(Y - 752, 0, None) / 105); c = c * (1 + 2.6 * pillar * reach)[..., None] + np.array((1.0, 0.56, 0.26), "f4") * (0.010 * pillar * reach)[..., None]
    return c


def title():
    """Sky, smoke, haze, bloom and rain over what Blender drew."""
    import scipy.ndimage as nd
    from skin import srgb, step
    v = np.load(RAW / "colour.npy").astype("f4"); z = np.load(RAW / "depth.npy").astype("f4"); lx, ly = np.load(RAW / "lamp.npy"); h, w = z.shape; k = w / 2560; lx, ly = lx * k, ly * k
    a = v[..., 3:]; c = touch(v[..., :3], z); Y, X = np.mgrid[0:h, 0:w].astype("f4"); X, Y = X / k, Y / k; rnd = np.random.default_rng(4); G_ = lambda q, r: nd.gaussian_filter(q, (r * k, r * k, 0) if q.ndim == 3 else r * k)
    def cloud(seed, scale, wide=1.0, slope=1.7):
        q = np.random.default_rng(seed).standard_normal((h // 4, w // 4)); f = np.fft.rfft2(q); fy, fx = np.fft.fftfreq(h // 4)[:, None], np.fft.rfftfreq(w // 4)[None] * wide; r = np.hypot(fx, fy) + 1e-6; g = np.fft.irfft2(f * r ** -slope * (r > 4 / (scale * k)), (h // 4, w // 4)); g = nd.zoom(np.clip(0.5 + g / g.std() / 4.4, 0, 1), 4, order=1).astype("f4"); return np.pad(g, ((0, h - g.shape[0]), (0, w - g.shape[1])), mode="edge")
    skyline = 0.5 * 1440 - math.tan(math.radians(TILT)) * LENS / 36 * 2560   # where the ground meets the sky
    up = np.clip((skyline - Y) / skyline, -0.3, 1); mass = 0.62 * cloud(3, 1700, 3.2) + 0.38 * cloud(8, 420, 2.2, 1.4); deep, pale, warm = (np.array(q, "f4") for q in ((0.0055, 0.0092, 0.0130), (0.040, 0.060, 0.070), (0.150, 0.070, 0.024)))
    sky = deep + (pale - deep) * (np.exp(-np.clip(up, 0, 1) * 3.4) * 0.80 + 0.42 * step(mass, 0.42, 0.86) * np.exp(-np.clip(up, 0, 1) * 0.7))[..., None]; glow = np.exp(-((X - 1650) / 620) ** 2 - ((Y - skyline) / 170) ** 2); sky = sky + warm * (glow * (0.25 + 0.9 * mass))[..., None] * 0.55
    c = c + sky * (1 - a); far = np.where(a[..., 0] > 0.5, z, 60000)
    def plume(x0, foot, tall, wide, lean, seed, power):
        """Smoke that stands over a burning heap: lit from below, bent by the wind, torn at the top."""
        q = np.random.default_rng(seed); t_ = np.clip((foot - Y) / tall, 0, 1.2); mid = x0 + lean * t_ ** 1.5 * tall + 26 * np.sin(t_ * 5.2 + seed) * t_; half = wide * (0.16 + 0.95 * t_ ** 0.75); puff = cloud(seed, 260, 1.0, 1.5); fine = cloud(seed + 50, 90, 1.0, 1.2); body = np.exp(-(np.abs(X - mid) / half) ** 2.2) * step(t_, 0.0, 0.03) * step(t_, 1.15, 0.45)
        thick = np.clip(body * (0.35 + 1.5 * step(puff * 0.7 + fine * 0.3, 0.30, 0.72)), 0, 1) * power; fire = np.exp(-t_ * 13) * (0.35 + 0.9 * fine); return thick, np.array((0.0085, 0.0095, 0.0105), "f4") * (0.5 + 1.1 * puff[..., None]) + np.array((0.62, 0.20, 0.040), "f4") * fire[..., None] * 0.55
    haze = 1 - np.exp(-(np.minimum(far, 5000) / 520) ** 1.15); low = step(Y, skyline - 40, skyline + 420); dead = step(far, 640, 760) * step(Y, skyline + 4, skyline - 8) * (a[..., 0] > 0.5); air = sky * (0.9 - 0.27 * dead)[..., None] + (np.array((0.030, 0.043, 0.048), "f4") - sky * 0.9) * (0.6 * low)[..., None]; bright = c.max(-1); keep = np.exp(-np.minimum(far, 1600) / 1100)
    c = c * (1 - haze)[..., None] + air * haze[..., None] * (0.75 + 0.5 * cloud(12, 900, 2.6))[..., None] + np.where((bright > 1.2)[..., None], c * (haze * keep)[..., None] * 0.8, 0)
    behind = np.where(a[..., 0] > 0.5, step(far, 560, 700), 1.0)
    for x0, foot, tall, wide, lean, seed, power in ((735, skyline + 26, 620, 104, 0.36, 31, 0.92), (1905, skyline + 20, 420, 70, 0.42, 34, 0.86), (2240, skyline + 24, 720, 130, 0.32, 37, 0.92), (360, skyline + 22, 330, 56, 0.46, 40, 0.80)):
        thick, tint = plume(x0, foot, tall, wide, lean, seed, power); m = (thick * behind)[..., None]; c = c + (tint - c) * m; ember = np.exp(-((X - x0) / 70) ** 2 - ((Y - foot + 8) / 26) ** 2) * behind; c = c + np.array((1.0, 0.34, 0.07), "f4") * (0.30 * ember)[..., None]
    top = c.max(-1, keepdims=True); hot = c * np.minimum(1, 6 / np.maximum(top, 1e-4)) * step(bright, 0.8, 2.0)[..., None]
    veil = (0.22 + 0.78 * step(far, 16, 70))[..., None]
    c = c + hot * 0.55 + (G_(hot, 2.0) * 0.24 + G_(hot, 8) * 0.15 + G_(hot, 32) * 0.12 + G_(hot, 130) * 0.16 * np.array((1.0, 0.76, 0.50), "f4")) * veil
    d = np.hypot(X - lx / k, Y - ly / k); c = c + np.array((1, 0.56, 0.22), "f4") * (0.50 * np.exp(-d / 13) + 0.055 * np.exp(-d / 60) + 0.016 * np.exp(-d / 220))[..., None]
    wet = 1 + 0.55 * step(np.float32(k), 0.5, 1.0); lum = G_(c.mean(-1), 26)   # rain shows where there is light behind it
    for n, long, wide, power, lean in ((8000, 26, 0.7, 0.34, 0.10), (2600, 62, 1.1, 0.40, 0.12), (260, 150, 2.0, 0.26, 0.15)):
        q = np.zeros((h, w), "f4"); ys, xs = rnd.integers(0, h, n), rnd.integers(0, w, n); q[ys, xs] = rnd.uniform(0.3, 1, n); m = int(long * k) | 1; ker = np.zeros((m, m), "f4"); t = np.linspace(0, 1, m * 3); ker[(t * (m - 1)).astype(int), np.clip((m / 2 - (t - 0.5) * m * lean), 0, m - 1).astype(int)] = 1
        from scipy.signal import fftconvolve
        q = nd.gaussian_filter(fftconvolve(q, ker, "same").astype("f4"), wide * k * 0.6); c = c + (q * power * wet)[..., None] * (0.010 + 0.55 * lum)[..., None] * np.array((0.86, 0.96, 1.0), "f4")
    c = c * (1 - 0.40 * np.clip(np.hypot((X - 1500) / 1700, (Y - 760) / 980) - 0.45, 0, 1))[..., None]; c = c * 1.7; film = lambda q: (q * (2.51 * q + 0.03)) / (q * (2.43 * q + 0.59) + 0.14); y_ = np.maximum(c @ np.array((0.3, 0.59, 0.11), "f4"), 1e-5)[..., None]; c = 0.35 * film(c) + 0.65 * np.clip(c / y_, 0, 2.6) * film(y_); c = srgb(np.clip(c, 0, 1)).astype("f4")
    y_ = c.mean(-1, keepdims=True); c = y_ + (c - y_) * 1.08; c = c + rnd.standard_normal((h, w, 1)).astype("f4") * 0.010; c = c + np.array((0.012, 0.018, 0.022), "f4") * (1 - y_); return np.clip(c, 0, 1)


def _lump(kit, rnd, mat):
    """A piece of broken concrete: a ball cut by planes, then chipped."""
    import bmesh
    from mathutils import Vector
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); cuts = [(Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(), rnd.uniform(0.42, 0.86)) for _ in range(17)]; seed = rnd.uniform(0, 90)
    for v in bm.verts: n = v.co.normalized(); far = min([d / max(n.dot(m), 1e-3) for m, d in cuts if n.dot(m) > 0.05] + [1.25]); v.co = n * far * (1 + 0.10 * kit.noise3(n.x * 3 + seed, n.y * 3, n.z * 3) + 0.06 * kit.noise3(n.x * 11 + seed, n.y * 11, n.z * 11))
    verts, faces = [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]; bm.free(); return kit._mesh("lump", verts, faces, mat, 35, link=False).data


def _slabs(kit, parts, mat):
    """Boxes as one mesh: (size, middle of the bottom, tilt about y in degrees)."""
    v, f = [], []
    for (a, b, c), (x, y, z), tilt in parts:
        n = len(v); q = math.radians(tilt); co, si = math.cos(q), math.sin(q)
        for i in (-0.5, 0.5):
            for j in (-0.5, 0.5):
                for k in (0, 1): v.append((x + i * a * co + k * c * si, y + j * b, z - i * a * si + k * c * co))
        f += [tuple(n + e for e in g) for g in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    return kit._mesh("slabs", v, f, mat)


def merge():
    """The mean of the passes that came home becomes the frame that `title` paints."""
    got = [d for d in sorted(RAW.glob("pass*")) if (d / "colour.npy").exists()]; np.save(RAW / "colour.npy", (sum(np.load(d / "colour.npy").astype("f4") for d in got) / len(got)).astype("f2"))
    for n in ("depth", "lamp"): np.save(RAW / f"{n}.npy", np.load(got[0] / f"{n}.npy"))
    print("MERGED", [d.name for d in got])


def scene(draft=False, nth=0):
    """`nth`: one of several passes with other noise, kept apart for `merge`."""
    import bpy
    import gear, portraits, halfway as hw, kit, moves, people
    from body import Body, Pose, at
    from gear import Tailor
    from mathutils import Matrix, Vector
    rnd = random.Random(9); began = time.time(); tick = lambda: f"{time.time() - began:.0f} s"; kit.reset(); s = bpy.context.scene; hw.MATS.clear(); R = hw.ROAD
    r = s.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = 2560, 1440, 50 if draft else 100; r.film_transparent = True; r.use_compositing = False; r.use_sequencer = False
    c = s.cycles; c.device = "GPU" if sys.platform == "darwin" else "CPU"; c.samples = 40 if draft else 48 if nth else 144; c.seed = nth; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 4; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
    s.view_layers[0].use_pass_z = True; r.image_settings.media_type = "MULTI_LAYER_IMAGE"; r.image_settings.file_format = "OPEN_EXR_MULTILAYER"; r.image_settings.color_depth = "16"
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (0.13, 0.21, 0.27, 1); b.inputs[1].default_value = 0.10
    def light(kind, at_, power, color, size=0.1, aim=None):
        l = bpy.data.lights.new("l", kind); l.energy = power; l.color = color; o = bpy.data.objects.new("l", l); s.collection.objects.link(o); o.location = at_
        if kind == "SUN": l.angle = size
        elif kind == "AREA": l.size = size
        else: l.shadow_soft_size = size
        if aim: o.rotation_euler = (Vector(aim) - Vector(at_)).to_track_quat("-Z", "Y").to_euler()
        return o
    def glow(color, power): m = kit.paint(f"glow{color}{power}", color, glow=1.0); p = kit.principled(m); p.inputs["Emission Color"].default_value = (*color, 1); p.inputs["Emission Strength"].default_value = power; return m
    cam = bpy.data.cameras.new("eye"); cam.lens = LENS; cam.clip_end = 6000; eye = bpy.data.objects.new("eye", cam); s.collection.objects.link(eye); s.camera = eye; eye.location = (0, 0, R + HIGH); eye.rotation_euler = (math.radians(90 - TILT), 0, 0)

    # the road that ends
    wet = kit.texture("asphalt_02", "2k", 0.30, (0.62, 0.68, 0.74), 1.4); p = kit.principled(wet); t = kit.Tree(wet); xy = t.node("TexCoord", 3); n = t.noise(xy, 0.42, 5.0, 0.62); pool = t.ramp(n, 0.50, 0.58); old = t.source(p.inputs["Normal"]) if p.inputs["Normal"].is_linked else None
    t.put(p.inputs["Roughness"], t.mix(pool, (0.42,) * 3, (0.035,) * 3)); t.put(p.inputs["Base Color"], t.mix(t.mul(pool, 0.7), t.source(p.inputs["Base Color"]), (0.012, 0.014, 0.015, 1))); ripple = t.node("Bump", Strength=0.10, Distance=0.02, Height=t.noise(xy, 26.0, 2.0)); old and t.put(p.inputs["Normal"], t.mix(pool, old, ripple))
    def edge(y, back, seed, bite=3.4): pts = [(-7.4, back)]; pts += [(x, y + bite * (0.55 + 0.9 * kit.noise3(x * 0.30 + seed, seed * 1.7)) * (1 if y < back else -1) * -1 + 0.35 * kit.noise3(x * 3, seed)) for x in np.linspace(-7.4, 7.4, 90)]; return pts + [(7.4, back)]
    near = edge(13.0, -6, 3, 2.8); top = [(x, y - (0.35 + 0.3 * kit.noise3(x * 2, 5) if y > 0 else 0)) for x, y in near]; hw.slab(near[::-1], R - 0.62, 0.54, hw.conc(), hw.broken()); hw.slab(top[::-1], R - 0.08, 0.08, wet, hw.broken())
    far = edge(43, 60, 8); far_y = lambda x: float(np.interp(x, [q[0] for q in far[1:-1]], [q[1] for q in far[1:-1]])); hw.slab(far, R - 0.62, 0.54, hw.conc(), hw.broken()); hw.slab(far, R - 0.08, 0.08, wet, hw.broken())
    for pts, sign in ((near, 1), (far, -1)):
        for _ in range(70): x, y = rnd.choice(pts[1:-1]); l = rnd.uniform(0.4, 1.7); d = rnd.uniform(0.0, 0.9); kit.pipe([(x, y - 0.3 * sign, R - 0.3), (x + rnd.uniform(-0.1, 0.1), y + l * 0.5 * sign, R - 0.3 - d * l * 0.2), (x + rnd.uniform(-0.4, 0.4), y + l * sign, R - 0.3 - d * l)], 0.014, hw.rebar(), seg=4)
    for x in (-5, -1.7, 1.7, 5): kit.box((0.6, 20, 1.3), (x, 3.6 + rnd.uniform(-1, 1), R - 1.9), mat=hw.conc()); kit.box((0.6, 18, 1.3), (x, 54, R - 1.9), mat=hw.conc())
    prof = [(0, 0), (0.42, 0), (0.42, 0.08), (0.27, 0.32), (0.22, 0.86), (0, 0.86)]
    for sx, y0, y1, gone in ((1, -4, 13.4, ()), (-1, -4, 9.4, ()), (1, 46, 60, ()), (-1, 44.5, 60, ())):
        n = int((y1 - y0) / 2.9)
        for i in range(n): y = y0 + (y1 - y0) * i / n; o = kit.prism([(x * -sx + 7.2 * sx, z) for x, z in prof][::sx], (y1 - y0) / n - 0.04, (0, y + (y1 - y0) / n, R), (90, 0, 0), 0.012, hw.conc2())
        kit.pipe([(7.08 * sx, y0 + (y1 - y0) * i / 8, R + 1.14 + 0.03 * rnd.uniform(-1, 1)) for i in range(9)] + ([(7.0 * sx, y1 + 0.9, R + 0.9), (6.8 * sx, y1 + 1.5, R + 0.2)] if y1 < 20 else []), 0.04, hw.steel()); [hw.rod((7.08 * sx, y0 + (y1 - y0) * (i + 0.5) / n, R + 0.8), (7.08 * sx, y0 + (y1 - y0) * (i + 0.5) / n, R + 1.14), 0.028) for i in range(n)]
    line = hw.flat("#a7a493", name="lane", grime=0.75, wet=0.5)
    for y in np.arange(2, 13, 3.6): kit.box((0.16, 1.9, 0.004), (-0.1, float(y) + 0.95, R + 0.0005), bevel=0, mat=line)
    for x in (-6.2, 6.2): kit.box((0.16, 16, 0.004), (x, 4, R + 0.0005), bevel=0, mat=line)
    lumps = [_lump(kit, rnd, hw.flat("#474744", name="stone", grime=0.5, vary=0.35)) for i in range(14)]
    for cx, cy, wide, deep, n in ((-1.4, 12.9, 1.6, 0.7, 520), (4.6, 13.0, 1.3, 0.6, 420), (-5.4, 11.4, 1.0, 1.0, 300), (1.6, 13.2, 2.6, 0.5, 260), (0, 9, 4.5, 3.0, 170)):
        for _ in range(n):
            size = min(0.24, 0.013 * (rnd.random() + 0.002) ** -0.62) * (0.5 if n == 170 else 1); x, y = rnd.gauss(cx, wide), rnd.gauss(cy, deep)
            if abs(x) > 6.7 or y < 4: continue
            o = bpy.data.objects.new("lump", rnd.choice(lumps)); s.collection.objects.link(o); o.location = (x, y, R + size * 0.12); o.scale = (size * rnd.uniform(0.8, 1.4), size, size * rnd.uniform(0.45, 0.9)); o.rotation_euler = (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(0, 6.3))
    hw.weeds(16, (6.0, 9.5, 6.7, 13.0), R, 3, (0.5, 1.0)); hw.weeds(12, (-6.8, 9, -6.2, 12.5), R, 5, (0.5, 0.9)); hw.put("concrete_road_barrier", (-3.6, 12.2, R), 12, grime=0.5); hw.put("concrete_road_barrier", (-5.8, 11.8, R), -18, grime=0.5); hw.put("old_tyre", (4.3, 11.4, R), 20)
    sign = [kit.prism([(0, -0.62), (0.62, 0), (0, 0.62), (-0.62, 0)], 0.02, mat=hw.flat("#b98a28", name="diamond", rust=0.3, grime=0.45, wear=0.3)), hw.text("LANE\nENDS", 0.27, (0, 0.02, 0.026), (0, 0, 0), hw.flat("#1d1c1a", name="inkk")), hw.rod((0, -0.5, -0.03), (0, -2.4, -0.03), 0.035)]; o = kit.join(sign); o.matrix_world = Matrix.Translation((5.35, 12.5, R + 2.2)) @ Matrix.Rotation(math.radians(-8), 4, "Y") @ Matrix.Rotation(math.radians(82), 4, "X")

    # the rest of the interchange
    def ramp(points, wide, posts=24, head=True):
        pts = _curve(points, 12); n = len(pts); sec = [(-wide, 0.9), (-wide + 0.24, 0.9), (-wide + 0.34, 0), (wide - 0.34, 0), (wide - 0.24, 0.9), (wide, 0.9), (wide, -0.4), (wide * 0.55, -0.7), (wide * 0.42, -1.9), (-wide * 0.42, -1.9), (-wide * 0.55, -0.7), (-wide, -0.4)]; v = []; run = 0; last = -9
        for i, q in enumerate(pts):
            d = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]; d = d / np.linalg.norm(d); side = np.array([d[1], -d[0], 0]); side /= np.linalg.norm(side); v += [tuple(q + side * a + np.array([0, 0, h])) for a, h in sec]
            run += np.linalg.norm(pts[i] - pts[i - 1]) if i else 0
            if run - last > posts:
                last = run; kit.box((2.0, 2.0, q[2] - G - 2.6), (q[0], q[1], G), bevel=0.2, mat=hw.conc()); a = math.degrees(math.atan2(side[1], side[0])); kit.prism([(-wide * 0.8, 1.2), (wide * 0.8, 1.2), (wide * 0.8, 0.8), (1.2, -0.6), (-1.2, -0.6), (-wide * 0.8, 0.8)], 1.8, tuple(q + np.array([-d[0], -d[1], 0]) * 0.9 * -1 + np.array([0, 0, -3.1])), (90, 0, a), 0.03, hw.conc())
        k = len(sec); f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)] + [tuple(range(k)), tuple(range((n - 1) * k, n * k))[::-1]]; kit._mesh("ramp", v, f, hw.conc(), 30); return pts
    def poles(pts, every, side, h=9.0, lit=()):
        for i in range(2, len(pts) - 2, every):
            d = pts[i + 1] - pts[i - 1]; d /= np.linalg.norm(d); o = np.array([d[1], -d[0], 0]) * side; q = pts[i] + o; kit.pipe([tuple(q), tuple(q + [0, 0, h * 0.85]), tuple(q + [0, 0, h] - o * 0.12), tuple(q + [0, 0, h * 1.03] - o * 0.42)], 0.09, hw.iron(), seg=5); kit.box((0.5, 0.9, 0.14), tuple(q + [0, 0, h * 1.02] - o * 0.46), mat=hw.iron())
    main = ramp([(0, 58, R - 0.05), (-1, 90, R - 1), (-10, 130, R - 5), (-34, 180, R - 10), (-80, 235, R - 14)], 7.4); poles(main, 6, 6.6)
    b_ = ramp([(130, 38, R + 13), (70, 66, R + 11), (18, 84, R + 9), (-40, 104, R + 5), (-110, 150, R - 1), (-210, 230, R - 6)], 5.2, 27); poles(b_, 7, -4.6)
    ramp([(-150, 62, -12), (-80, 74, -11), (-20, 92, -10), (40, 118, -9), (110, 140, -5), (200, 150, 0)], 5.2, 26); ramp([(150, 86, 4), (96, 112, 1), (64, 150, -3), (72, 196, -8), (118, 214, -13), (152, 176, -17), (126, 138, -21)], 4.6, 22)
    e_ = ramp([(-420, 330, R - 2), (-160, 300, R - 1), (60, 280, R + 2), (260, 330, R + 4), (520, 420, R + 2)], 7, 34); poles(e_, 8, 6.2, 11)

    # the torn edge of the far deck: lumps on their steel, long bars, two slabs that hang
    dice = random.Random(31); torn = [_lump(kit, dice, hw.broken()) for _ in range(9)]; steel = hw.rebar()
    def chunk(x, y, z, size, turn=None):
        o = bpy.data.objects.new("chunk", dice.choice(torn)); s.collection.objects.link(o); o.location = (x, y, z); o.scale = size; o.rotation_euler = turn or [dice.uniform(-0.4, 0.4) for _ in "xyz"]
    for _ in range(64): x = dice.uniform(-7.3, 7.3); k_ = dice.random() ** 2; chunk(x, far_y(x) + dice.uniform(-0.1, 0.3), R - 0.42 - 0.62 * k_, (0.22 + 0.55 * k_, 0.35, 0.16 + 0.42 * k_))
    for _ in range(46):
        x = dice.uniform(-7.2, 7.2); y, l, lean, curl = far_y(x), dice.uniform(0.7, 2.7), dice.uniform(-0.5, 0.5), dice.uniform(-0.5, 0.9); kit.pipe([(x, y + 0.4, R - 0.32), (x + lean * 0.1, y - 0.35, R - 0.36), (x + lean * 0.5, y - 0.7, R - 0.4 - l * 0.45), (x + lean, y - 0.55, R - 0.4 - l * 0.85), (x + lean * 1.3 + curl * 0.35, y - 0.7, R - 0.4 - l * (0.92 - 0.35 * max(0, curl)))], dice.uniform(0.016, 0.028), steel, seg=5)
    for x, wide, tall, tilt, roll in ((5.1, 1.55, 1.25, 74, 17), (-5.7, 0.95, 0.8, 58, -26)):
        y = far_y(x) - 0.35; chunk(x, y, R - 0.75 - tall, (wide, tall, 0.24), (math.radians(tilt), math.radians(roll), 0.15))
        for u in np.linspace(-0.7, 0.7, 7): kit.pipe([(x + u * wide, y + 0.6, R - 0.33), (x + u * wide, y, R - 0.42), (x + u * wide * 0.96 + dice.uniform(-0.1, 0.1), y - 0.1, R - 0.95 - 0.35 * abs(u) - 0.25 * u * math.sin(math.radians(roll)) * wide)], 0.022, steel, seg=5)

    hw.put("bus", (1.0, 50.4, R - 0.05), 74, tilt=(0, 2), size=11.0, axis=1, fade=0.3, tint="#b3a98c", rust=0.45, streaks=0.6, grime=0.5); light("POINT", (-2.4, 46.4, R + 3.4), 150, (1, 0.56, 0.20), 0.1); light("POINT", (2.2, 50.6, R + 1.7), 40, (1, 0.50, 0.16), 0.1)

    # the hold: the homes and stalls of the game near by, sheds behind them, strings of bulbs
    def kept(fn, i):
        """Something of the game as a collection that can stand in many places."""
        had = set(bpy.data.objects); fn(); g = bpy.data.collections.new(f"kept{i}")
        for o in set(bpy.data.objects) - had: [q.objects.unlink(o) for q in list(o.users_collection)]; o.type != "LIGHT" and g.objects.link(o)
        return g
    def stand(g, at_, yaw, k=1.0): o = bpy.data.objects.new("stand", None); o.instance_type = "COLLECTION"; o.instance_collection = g; s.collection.objects.link(o); o.location = at_; o.rotation_euler = (0, 0, math.radians(yaw)); o.scale = (k,) * 3
    homes = []
    for i, fn in enumerate((hw.container_home_1, hw.container_home_2, hw.container_home_3, hw.container_home_4, hw.stall_1, hw.stall_2, hw.stall_4, hw.stall_6)):
        try: homes.append(kept(fn, i))
        except Exception as e: print("FAULT", fn.__name__, e)
    taken = []
    for _ in range(900):
        x, y = rnd.gauss(26, 40), rnd.uniform(96, 215)
        if any(abs(x - a) < 6.6 and abs(y - b) < 5.4 for a, b in taken): continue
        taken.append((x, y)); g = rnd.choice(homes[:4] if rnd.random() < 0.62 else homes); stand(g, (x, y, G + 0.1), rnd.gauss(0, 9)); g in homes[:4] and rnd.random() < 0.30 and stand(rnd.choice(homes[:4]), (x + rnd.uniform(-0.6, 0.6), y + rnd.uniform(-0.3, 0.3), G + 2.75), rnd.gauss(0, 5))
    print("HOMES", len(taken), sum(len(g.objects) for g in homes), "objects", tick(), flush=True)
    kit.grid(lambda u, v: ((u - 0.5) * 900, 30 + v * 620, G + 1.2 * kit.noise3(u * 40, v * 30)), 60, 40, mat=hw.flat("#2a2c2a", name="mud", wet=0.7, grime=0.5)); walls = [hw.tin(), hw.rust(), hw.board(), hw.coat("#48636b"), hw.coat("#7d4a35")]; panes = [glow((1, 0.50, 0.16), 9), glow((1, 0.62, 0.28), 16), glow((1, 0.42, 0.10), 6), glow((0.55, 0.9, 1), 5)]; bulb = glow((1, 0.62, 0.26), 60)
    for i in range(150):
        x, y = rnd.gauss(30, 56), 212 + 130 * rnd.random() ** 0.9; a, d, h = rnd.uniform(3, 7), rnd.uniform(3, 6), rnd.choice((2.6, 2.8, 3.2, 5.2, 5.6, 8.0)); kit.box((a, d, h), (x, y, G), (0, 0, rnd.uniform(-14, 14)), 0.03, rnd.choice(walls)); kit.box((a * 1.12, d * 1.12, 0.10), (x, y, G + h), (rnd.uniform(-5, 5), rnd.uniform(-5, 5), 0), 0, rnd.choice(walls))
        for _ in range(rnd.choice((0, 1, 1, 2, 3))): kit.box((rnd.uniform(0.5, 1.3), 0.04, rnd.uniform(0.5, 1.1)), (x + rnd.uniform(-a * 0.35, a * 0.35), y - d / 2 - 0.45, G + rnd.uniform(0.8, max(1.0, h - 1.4))), bevel=0, mat=rnd.choice(panes))
    for i in range(46):
        x, y = rnd.gauss(30, 44), rnd.uniform(122, 270); l = rnd.uniform(9, 20); a = rnd.uniform(-0.6, 0.6); z = G + rnd.uniform(4.5, 11); sag = rnd.uniform(0.8, 2.4); k = int(l / 1.3)
        for j in range(k + 1): u = j / k; kit.ball(0.075, (x + l * (u - 0.5) * math.cos(a), y + l * (u - 0.5) * math.sin(a), z - sag * 4 * u * (1 - u)), mat=bulb)
    for i in range(20): light("POINT", (rnd.gauss(30, 40), rnd.uniform(124, 250), G + rnd.uniform(3, 9)), rnd.uniform(1100, 3000), (1, 0.52, 0.18), 0.6)
    light("POINT", (8, 62, G + 9), 2600, (1, 0.50, 0.16), 1.0)

    # far away: hills, dead towers, and the row that still moves
    kit.grid(lambda u, v: ((u - 0.5) * 5200, 620 + v * 2300, G + 10 + 62 * v * (0.5 + 0.9 * kit.noise3(u * 9, v * 4, 2)) + 9 * kit.noise3(u * 40, v * 12)), 160, 30, mat=hw.flat("#23282a", name="hills"))
    bare = hw.conc2()
    for i in range(17):
        x, y, floors, a, d, yaw = rnd.gauss(-330, 130), rnd.uniform(700, 980), rnd.randint(7, 23), rnd.uniform(16, 30), rnd.uniform(14, 24), rnd.uniform(-25, 25); turn = Matrix.Translation((x, y, G + 4)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"); parts = []
        for f in range(floors + 1):
            gone = max(0.0, (f - floors * 0.72) / (floors * 0.28 + 0.1)); w_ = a * (1 - 0.65 * gone * rnd.random()); at_ = (rnd.choice((-1, 1)) * (a - w_) / 2 * (f > floors * 0.6), 0, f * 3.7); parts.append(((w_, d, 0.5), at_, rnd.uniform(-5, 5) * gone))
            for u in (-0.46, -0.16, 0.16, 0.46):
                if abs(u * a - at_[0]) < w_ / 2: parts += [((0.9, 0.9, 3.7), (u * a, v * d, f * 3.7), 0) for v in (-0.46, 0.46) if f < floors or rnd.random() < 0.5]
            if rnd.random() < 0.50: parts.append(((w_ * rnd.uniform(0.2, 0.8), 0.3, 3.4), (at_[0] + rnd.uniform(-0.15, 0.15) * a, -d * 0.44, f * 3.7), 0))
        _slabs(kit, parts, bare).matrix_world = turn
    import roadside
    tower = kept(roadside.pylon, 90); steps = [(-150, 250), (-74, 205), (-14, 330), (86, 420), (214, 520)]
    for x, y in steps: stand(tower, (x, y, G - 1), rnd.uniform(20, 40), 2.7)
    for (x0, y0), (x1, y1) in zip(steps, steps[1:]):
        for o_ in (-2.2, 2.2): kit.pipe([(x0 + (x1 - x0) * u + o_, y0 + (y1 - y0) * u, G + 36 - 34 * u * (1 - u)) for u in np.linspace(0, 1, 14)], 0.07, hw.iron(), seg=4)
    print("FAR", tick(), flush=True); burn = [glow((1, 0.42, 0.05), q) for q in (34, 21, 12, 6)]; sick = glow((1, 0.22, 0.02), 13)
    for i in range(27):   # a third of the lamps is dead, the others fade with the distance
        if i in (2, 3, 7, 11, 12, 16, 20, 24, 25): continue
        x = -330 + i * 25.5 + dice.uniform(-1.8, 1.8)
        for d in (0, 5.5):
            if dice.random() > 0.16: kit.ball(0.95 * dice.uniform(0.7, 1.0), (x + d, 905 + 0.10 * x, R + 11 + 3.0 * math.sin(x * 0.006)), (2.4, 1, 0.8), sick if i == 17 else burn[min(3, max(0, round((22 - i) / 7 + dice.uniform(-0.5, 0.5))))])

    # somebody
    def dress(b, t, M):
        people.tint(b, kit.rgb("#3c3a35"), 0.75); m = people.longcoat(b, t, "coat", kit.rgb("#5c5644"), 0.52, 24, 0.05, patch=kit.rgb("#6a4a32"), dirt=0.6, mud=0.6, seed=5, gap=0.026, wet=0.4); t.wrap("hood", m, 1.49, 1.37, 0.030, bones=("Neck", "Spine2", "L Clavicle", "R Clavicle"), front=58, flare=0.16, folds=0.012, waves=5, skirt=False, m=9)
        sack = gear.backpack(M, 0.36, 0.48, 0.20); used = bpy.data.textures.new("used", "CLOUDS"); used.noise_scale = 0.09; used.noise_depth = 3; m_ = sack.modifiers.new("fine", "SUBSURF"); m_.subdivision_type = "SIMPLE"; m_.levels = m_.render_levels = 3; m_ = sack.modifiers.new("used", "DISPLACE"); m_.texture = used; m_.texture_coords = "LOCAL"; m_.strength = 0.045; m_.mid_level = 0.55
        t.stick(sack, 180, 1.27, "Spine2", 0.05); portraits.worn(b, portraits.marked(M, gear.fabric("wool", kit.rgb("#5b3a2c"), 0.6, 1.0), 0.107, False), 0.107, (0, 0, 0)); t.stick(gear.pouch(M, 0.12, 0.15, 0.06, "leather"), -95, 0.94, gap=0.05)
    b = Body("Business_Male_04", 1.03, 0.96); b.hose = None; [b.bone(k, (0, 0, 0)) for k in ("W", "S")]; M = gear.mats(); dress(b, Tailor(b), M); portraits.near(b.extra)
    p = Pose.of(b, "m_idle_neutral_02", 0.2, False); p.look(yaw=-16, pitch=9); goal = at(0.30, 0.42, 1.08) * b.tall; p.reach("L", goal, at(-0.5, 0.7, -0.5)); p.curl("L", 0.95); hand, _, _ = p.bar("L"); p.show(yaw=186); [setattr(q_, "scale", (0.94,) * 3) for q_ in b.arm.pose.bones if q_.name.split(" ")[-1] == "Head"]; where = Vector((1.95, 10.6, R)); b.arm.location = where
    spin = Matrix.Rotation(math.radians(186), 4, "Z"); q = where + spin @ hand; lit = glow((1, 0.66, 0.30), 55); dark = hw.iron()
    parts = [kit.pipe([(-0.075, 0, -0.17), (-0.085, 0, -0.06), (0, 0, 0.0), (0.085, 0, -0.06), (0.075, 0, -0.17)], 0.006, dark), kit.cyl(0.085, 0.03, (0, 0, -0.19), r2=0.05, mat=dark), kit.cyl(0.055, 0.17, (0, 0, -0.37), mat=lit), kit.cyl(0.095, 0.05, (0, 0, -0.42), mat=dark)] + [hw.rod((0.075 * math.cos(a), 0.075 * math.sin(a), -0.38), (0.075 * math.cos(a), 0.075 * math.sin(a), -0.18), 0.005, dark) for a in (0.4, 1.97, 3.54, 5.1)]
    o = kit.join(parts); o.data.transform(Matrix.Translation(q)); o.visible_shadow = False; light("POINT", q + Vector((0, 0, -0.29)), 150, (1, 0.58, 0.24), 0.06); light("SUN", (0, 0, 60), 0.34, (0.50, 0.70, 1.0), 0.35, (-14, -26, 0)); light("AREA", (-16, 34, R + 16), 420, (0.55, 0.76, 1), 9, (3, 12, R)); rim = light("AREA", (5.6, 14.6, R + 4.6), 190, (0.55, 0.78, 1), 1.2, (1.95, 10.6, R + 1.25)); rim.data.spread = math.radians(38); rim.visible_camera = False; only = bpy.data.collections.new("figure"); [only.objects.link(x) for x in (*b.arm.children_recursive, o) if x.type == "MESH"]; rim.light_linking.receiver_collection = only
    import hands
    hands.lit.__globals__["_lit"].clear(); rig, poses, _ = hands.HANDS["porter"](); poses["idle"](0.15); rig.root.location = (3.75, 11.3, R); rig.root.rotation_euler = (0, 0, math.radians(80)); bpy.context.view_layer.update(); lamp = rig.o["lamp"].matrix_world.translation.copy(); mine = [x for x in rig.root.children_recursive if x.type == "MESH"]; [only.objects.link(x) for x in mine]
    for x in mine:
        for m_ in x.data.materials:
            p_ = m_ and kit.principled(m_)
            if p_ and p_.inputs["Emission Strength"].default_value > 0.05: p_.inputs["Emission Strength"].default_value = 3.5
    light("POINT", lamp + Vector((-0.05, -0.12, 0.05)), 5, (0.50, 1.0, 0.42), 0.05)
    print("READY", tick(), len(bpy.data.objects), "objects", sum(o.type == "LIGHT" for o in bpy.data.objects), "lights", flush=True); out = RAW / f"pass{nth}" if nth else RAW; out.mkdir(parents=True, exist_ok=True); raw = (RAW if sys.platform == "darwin" else Path(tempfile.gettempdir())) / "scene.exr"; s.render.filepath = str(raw); bpy.ops.render.render(write_still=True); f, i = kit.oiio.ImageInput.open(str(raw)), 0
    while f.seek_subimage(i, 0):
        q_ = f.spec(); px = f.read_image(i, 0, 0, q_.nchannels, "float").reshape(q_.height, q_.width, q_.nchannels); names = list(q_.channelnames); i += 1; deep = [k for k, n in enumerate(names) if "depth" in n.lower()]; seen = [names.index(n) for c_ in "RGBA" for n in names if "combined" in n.lower() and n.endswith("." + c_)]
        if deep: np.save(out / "depth.npy", np.minimum(px[..., deep[0]], 60000).astype("f2"))
        if len(seen) >= 4: np.save(out / "colour.npy", px[..., seen[:4]].astype("f2"))
        print("LAYERS", names)
    f.close()
    m = s.camera.matrix_world.inverted(); v = m @ (q + Vector((0, 0, -0.29))); k = LENS / 36 * 2560 / -v.z; np.save(out / "lamp.npy", np.array([1280 + v.x * k, 720 - v.y * k])); print("SCENE done")


if __name__ == "__main__":
    try: import bpy
    except ImportError: bpy = None
    if bpy is None:
        from skin import bleed, webp
        if sys.argv[1:2] == ["places"]: places(*sys.argv[2:]); sys.exit()
        if sys.argv[1:2] == ["merge"]: merge(); sys.exit()
        for name in sys.argv[1:] or ("logo", "chart"):
            v = globals()[name](); v = bleed(v) if v.shape[2] == 4 else v; v = (np.clip(v, 0, 1) * 255 + 0.5).astype("u1"); path = ROOT / f"art/ui/{name}.webp"; webp(v, path); print(name, v.shape, path.stat().st_size // 1000, "KB")
    else:
        import kit
        a = kit.args(); scene("--draft" in a, next((int(x[7:]) for x in a if x.startswith("--pass=")), 0))

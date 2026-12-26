"""The pack `decals`: what lies flat on the ground, 1 to 5 m wide.

    tools/heavy python3 forge/decals.py [names]                      flat marks in NumPy, into .build/tmp/ground/flat/
    tools/heavy blender -b --factory-startup -P forge/decals.py      what has thickness, then the whole sheet art/props/decals
    tools/heavy blender -b --factory-startup -P forge/decals.py -- sheet    the sheet alone, from what is drawn; new names behind it join, for the registry to follow
    tools/heavy blender -b --factory-startup -P forge/decals.py -- bed      waste seen from above, for the ground `rubbish`
"""
import json, math, os, shutil, subprocess, sys, tempfile, traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
FLAT = ROOT / ".build/tmp/ground/flat"
NAMES = [p["id"] for p in json.loads((ROOT / "content/props/decals.json").read_text())["props"]]


# ---------------------------------------------------------------- flat marks

def flat_marks(only):
    import cv2
    import ground as g
    from ground import F, M, N, P, XX, YY, cover, cracks, fbm, hexa, lum, scatter, slopes, soft, step, stones, strew

    X, Y = (XX + 0.5) / P - M / 2, (YY + 0.5) / P - M / 2; R = np.hypot(X, Y); made = {}

    class Mark(g.Layer):
        """A layer with an alpha. Empty places are the dark of a contact shadow."""
        def __init__(self, tone="#15120f"): z = np.zeros((N, N), F); super().__init__(np.ones((N, N, 3), F) * hexa(tone), np.zeros((N, N, 2), F), z, z.copy()); self.a = z.copy()

        def lay(self, c, a, h=None, s=None):
            a = np.clip(a, 0, 1).astype(F); k = a[..., None]; c = hexa(c) if isinstance(c, str) else c; A = a + self.a * (1 - a); w = np.maximum(A, 1e-4)[..., None]
            self.c = np.where(A[..., None] > 1e-3, (c * k + self.c * self.a[..., None] * (1 - k)) / w, self.c).astype(F); self.a = A
            if s is not None: self.s = self.s * (1 - k) + s * k
            if h is not None: self.s = self.s + slopes(h) * np.minimum(1, a * 3)[..., None]; self.h = self.h + h * a
            return self

    def mark(name):
        def add(f): made[name] = f; return f
        return add

    def many(base, n):
        def add(f):
            for i in range(1, n + 1): made[f"{base}_{i}"] = lambda i=i: f(i)
            return f
        return add

    def big(seed, lo=1.5, hi=10, beta=1.0): return fbm(seed, lo, hi, beta, smooth=True)
    def blot(seed, rx, ry=None, rough=0.9, fine=0.12, turn=0.0):
        """Positive inside a ragged spot, 1 in its middle."""
        c, s = math.cos(turn), math.sin(turn); u, v = c * X + s * Y, -s * X + c * Y
        return 1 - np.hypot(u / rx, v / (ry or rx)) + (big(seed, 2, 12) - 0.5) * rough + (fbm(seed + 1, 12, 200, 0.4) - 0.5) * fine
    def line(points, width, shift=3): img = np.zeros((N * 2, N * 2), "u1"); cv2.polylines(img, [np.int32((np.array(points) + M / 2) * P * 2 * 8)], False, 255, max(1, int(width * P * 2)), cv2.LINE_AA, shift); return cv2.resize(img, (N, N), interpolation=cv2.INTER_AREA).astype(F) / 255
    def rect(cx, cy, w, h, soft_=0.008): return step(-soft_, soft_, np.minimum(w / 2 - np.abs(X - cx), h / 2 - np.abs(Y - cy)))

    def turned(m):
        """The same mark, a quarter turn on: what ran along x runs along y."""
        m.c, m.a, m.h, m.g = (np.rot90(v, -1).copy() for v in (m.c, m.a, m.h, m.g)); s = np.rot90(m.s, -1); m.s = np.dstack([-s[..., 1], s[..., 0]]).copy(); return m

    @many("crack", 5)
    def crack(i):
        m = Mark(); k = {1: (2, 0.055, 2.4), 2: (3, 0.045, 2.2), 3: (16, 0.028, 1.3), 4: (6, 0.04, 1.7), 5: (3, 0.06, 2.3)}[i]; cut = step(0.0, 0.5, blot(1000 + i, k[2], k[2] * (0.6 if i in (1, 5) else 0.9), 1.0))
        c = cracks(1010 + i * 7, k[0], k[1], 1.0, 0.5 if i != 3 else 0.12, 0.05) * cut; c = np.maximum(c, cracks(1050 + i * 7, k[0] * 3 + 1, k[1] * 0.4, 0.55, 0.2, 0.03) * step(0.25, 0.7, cut)); core = step(0.05, 0.6, c)
        dust = scatter("dirt", 1100 + i, 4).to("#544f48", 1.2, 0.4); near = step(0.1, 0.9, soft(core, 5) * 2.2) * cover(fbm(1110 + i, 10, 200, 0.4), 0.6, 0.2); m.lay(dust.c, near * 0.28); m.lay("#4a4640", step(0.15, 0.9, soft(core, 3) * 1.6) * 0.45)
        if i == 4:
            v = blot(1120, 0.75, 0.6, 0.8, 0.25); hole = step(0.0, 0.06, v); bed = g.rubble_bed(1121); bed.c *= (0.34 + 0.32 * step(0.0, 0.5, v))[..., None]; m.lay("#7b766d", step(-0.10, 0.0, v) * 0.7); m.lay(bed.c, hole, s=bed.s); m.s += slopes(-0.05 * step(0, 0.2, v)); core = core * (1 - hole)
        m.lay("#1a1816", core * 0.90, h=-0.005 * core)
        if i == 3: v = cracks(1010 + i * 7, k[0], 0.09, 1.0, 0.12, 0.05); m.s += (slopes(-0.004 * v) * cut[..., None])
        if i == 5: g.blades(m, 5200, g.STRAW, (0.05, 0.16), 1130, np.clip(soft(core, 3) * 1.4, 0, 1) * cover(big(1131, 3, 9), 0.6, 0.2), 4); g.blades(m, 900, ("#5d6142", "#6d6f4d"), (0.05, 0.12), 1132, np.clip(soft(core, 3) * 1.2, 0, 1), 2)
        strew(m, stones(1140), 50, (0.02, 0.06), 1141 + i, np.clip(soft(core, 8) * 3, 0, 1) * cut, color=("#5f5b55", "#69645d", "#4f4b46"), gain=(0.7, 1.05), lift=0.0, dark=0.5); return m

    @many("patch", 3)
    def patch(i):
        """An asphalt repair, darker and smoother than what is around it, with a sealed edge."""
        w, l = ((1.2, 0.9), (2.4, 1.2), (3.0, 1.5))[i - 1]; m = Mark("#2a2826"); d = np.minimum(w / 2 - np.abs(X), l / 2 - np.abs(Y)) + (fbm(1160 + i, 10, 120, 0.6) - 0.5) * 0.03; new = scatter("worn_asphalt", 1165 + i, 5, bump=1.2).to(("#4f4d4a", "#54524e", "#4b4a48")[i - 1], 1.0, 0.25); k = cracks(1170 + i, 9, 0.012, 0.35, 0.2)
        m.lay("#2b2927", step(-0.045, -0.01, d + (fbm(1175, 14, 200, 0.4) - 0.5) * 0.03) * 0.75); m.lay(new.c * (0.92 + 0.16 * fbm(1180 + i, 9, 200, 0.4))[..., None], step(-0.008, 0.012, d), s=new.s + slopes(0.012 * step(0, 0.05, d))); m.lay("#262422", k * step(0, 0.03, d) * 0.8); return m

    @many("tar", 3)
    def tar(i):
        """A crack sealed with a brush of tar."""
        rng = np.random.default_rng(1190 + i); L_ = (3.2, 4.4, 3.8)[i - 1]; t = np.linspace(-L_ / 2, L_ / 2, 60); way = np.cumsum(rng.normal(0, 0.05, 60)); way -= np.linspace(way[0], way[-1], 60) * 0.7; a = line(np.stack([t, way], -1), 0.075)
        for _ in range((1, 3, 2)[i - 1]): k = rng.integers(12, 48); n = rng.integers(8, 18); s = rng.choice([-1, 1]); b = np.stack([t[k] + np.linspace(0, rng.uniform(-0.5, 0.9), n), way[k] + s * np.linspace(0, rng.uniform(0.5, 1.2), n) + np.cumsum(rng.normal(0, 0.02, n))], -1); a = np.maximum(a, line(b, 0.06))
        a = step(0.35, 0.65, soft(a, 2.0) + (fbm(1195 + i, 14, 200, 0.4) - 0.5) * 0.35); m = Mark("#242221"); m.lay("#242322", a * 0.92 * (0.8 + 0.2 * fbm(1198, 20, 260, 0.3)), h=0.004 * soft(a, 2)); return m

    @many("puddle", 5)
    def puddle(i):
        """Water in the low places of the road: ragged, shallow at the shore."""
        rx, ry, rough = {1: (0.8, 0.6, 1.3), 2: (1.5, 0.8, 1.5), 3: (2.1, 1.4, 1.7), 4: (2.3, 0.6, 1.5), 5: (1.3, 1.1, 1.8)}[i]; low = fbm(1240 + i, 5, 160, 0.95) - 0.5
        v = blot(1200 + i * 3, rx, ry, rough, 0.0, (0, 0.6, 0.2, 0.78, 2.0)[i - 1]) + low * 0.75 * step(1.2, 0.2, R / max(rx, ry) / 1.4) - 0.05; m = Mark("#0e1216")
        m.lay("#191a1a", step(-0.60, 0.05, v + (fbm(1220 + i, 9, 200, 0.4) - 0.5) * 0.3) * 0.40); m.lay("#12171b", (0.45 * step(-0.02, 0.05, v) + 0.45 * step(0.04, 0.55, v)))
        m.lay("#4d4b44", step(0.05, 0.0, np.abs(v - 0.01)) * cover(fbm(1230 + i, 12, 200, 0.4), 0.3, 0.1) * 0.35); return m

    @many("oil", 3)
    def oil(i):
        """An old leak: soaked in, darkest where it dripped."""
        rng = np.random.default_rng(1300 + i); rx = (0.6, 1.0, 0.45)[i - 1]; v = blot(1310 + i * 3, rx, rx * 0.7, 1.2, 0.0) + (fbm(1325 + i, 6, 200, 0.6) - 0.5) * 0.55; m = Mark("#100e0d"); drops = np.zeros((N, N), F) - 1
        for _ in range((26, 44, 60)[i - 1]): a, d = rng.uniform(0, 6.28), abs(rng.normal(0, 0.75)) * rx + 0.05; r = rng.uniform(0.012, 0.07); drops = np.maximum(drops, 1 - np.hypot(X - math.cos(a) * d, Y - math.sin(a) * d * 0.8) / r)
        drops += (fbm(1330 + i, 14, 260, 0.4) - 0.5) * 0.8; n = 0.75 + 0.5 * fbm(1320 + i, 12, 260, 0.3); m.lay("#2b2723", step(-0.30, 0.45, v) * 0.55 * n); m.lay("#1b1715", step(0.10, 0.75, v) * 0.75 * n); m.lay("#171412", step(0.0, 0.5, drops) * 0.62)
        for tone, at, k in (("#4a4030", 0.18, 0.22), ("#3b2f44", 0.30, 0.22), ("#2c4244", 0.42, 0.20)): m.lay(tone, step(0.06, 0, np.abs(v - at)) * k)
        return m

    @many("leaves", 3)
    def leaves(i):
        m = Mark(); r = (1.1, 1.6, 2.2)[i - 1]; v = blot(1400 + i, r, r * 0.7, 1.0, 0.2, i * 0.9); w = np.clip(step(-0.25, 0.7, v), 0, 1) ** 1.4; tones = ("#4f473a", "#585040", "#423b32", "#625a47", "#4b4136", "#3b352e", "#585442")
        m.lay("#241f19", step(0.0, 0.9, v) * 0.75 * fbm(1410 + i, 10, 120)); strew(m, g.LEAVES, (260, 520, 640)[i - 1], (0.08, 0.17), 1420 + i, w, color=tones, gain=(0.55, 1.15), lift=0.004, dark=0.6); g.blades(m, 260, ("#3b3027", "#55483a"), (0.08, 0.35), 1430 + i, w, 2, 2, 0.3); return m

    def sheets(rng):
        """Pieces of paper: letters, receipts, torn halves, one crushed."""
        out = []; S = 160; y, x = np.mgrid[:S, :S].astype(F); x = (x - S / 2) / (S / 2); y = (y - S / 2) / (S / 2)
        for k in range(26):
            no = lambda n: cv2.resize(rng.random((n, n)).astype(F), (S, S), interpolation=cv2.INTER_CUBIC) - 0.5
            w, l = (0.22, 0.95) if k % 5 == 4 else (0.68, 0.95); al = step(0.012, -0.012, np.maximum(np.abs(x) - l, np.abs(y) - w)); h = no(4) * 0.10 + np.abs((x * rng.uniform(0.5, 1.5) + y * rng.uniform(-1, 1) + rng.random()) % 1 - 0.5) * 0.12
            if k % 4 == 1: al = al * step(-0.01, 0.01, x * rng.uniform(-0.5, 0.5) + y - rng.uniform(-0.3, 0.1) + no(20) * 0.12)
            if k % 4 == 3: h = h + sum(np.abs(((x * math.cos(t) + y * math.sin(t)) * rng.uniform(1, 3) + rng.random()) % 1 - 0.5) for t in rng.uniform(0, 3.1, 7)) * 0.06
            text = ((np.floor(x * 26) % 2) == 0) & (np.abs(y) < w * 0.78) & (np.abs(x) < 0.82) & (no(40) > -0.18) & (rng.random(27)[np.clip(np.floor(x * 13 + 13), 0, 26).astype(int)] > 0.25); tone = 0.42 * (1 - 0.34 * text) * (1 + no(6) * 0.5) * (1 - 0.35 * (no(8) > 0.27)); h = cv2.GaussianBlur(h, (0, 0), 1.5)
            if k % 5 == 0: tone = np.where((np.abs(x + 0.75) < 0.08) & (np.abs(y) < 0.4), 0.12, tone)
            s = np.dstack([np.gradient(h, axis=1), np.gradient(h, axis=0)]) * S / 2; out.append((np.dstack([tone] * 3).astype(F), s.astype(F), h, al.astype(F)))
        return out

    @many("paper", 3)
    def paper(i):
        m = Mark(); r = (0.8, 1.4, 2.0)[i - 1]; v = blot(1500 + i, r, r * 0.65, 0.9, 0.0, i * 1.1); strew(m, sheets(np.random.default_rng(1510 + i)), (16, 40, 46)[i - 1], (0.17, 0.31), 1520 + i, np.clip(step(-0.2, 0.8, v), 0, 1), color=("#a19b8c", "#969083", "#a9a499", "#8b816e", "#8f9390"), gain=(0.75, 1.05), lift=0.004, dark=0.55); return m

    @many("blood", 3)
    def blood(i):
        rng = np.random.default_rng(1600 + i); v = blot(1610 + i, (0.55, 0.4, 0.5)[i - 1], (0.42, 0.34, 0.4)[i - 1], 0.9, 0.05); m = Mark("#1c100d")
        if i == 2:
            for _ in range(150): a = rng.normal(0.5, 0.45); d = abs(rng.normal(0, 0.8)) + 0.2; r = rng.uniform(0.006, 0.045) / (0.6 + d); u, w = X - math.cos(a) * d, Y - math.sin(a) * d; al, ac = u * math.cos(a) + w * math.sin(a), -u * math.sin(a) + w * math.cos(a); v = np.maximum(v, (1 - np.hypot(al / (r * (1 + d * 1.6)), ac / r)) * 0.3)
        if i == 3:
            q = X + 0.2; bend = 0.18 * np.sin(q * 1.6); band = 0.24 - np.abs(Y - bend) + (fbm(1630, 3, 40, 0.8, (0.25, 1.6), smooth=True) - 0.5) * 0.30; v = np.maximum(v, np.minimum(band * 1.4, step(0.0, 0.3, q) * step(2.6, 1.2, q) * 0.5) - 0.03 - 0.10 * step(0.6, 2.4, q))
        edge = step(0.0, 0.04, v); grain = fbm(1640 + i, 16, 300, 0.3); m.lay("#2f211c", edge * (0.62 + 0.25 * grain)); m.lay("#241310", step(0.10, 0.40, v) * 0.75); m.lay("#1f100d", step(0.035, 0.0, np.abs(v - 0.03)) * edge * 0.6); flake = cover(fbm(1650 + i, 20, 300, 0.3), 0.18, 0.05); m.a = m.a * (1 - 0.6 * flake); return m

    @many("scorch", 4)
    def scorch(i):
        r = (1.0, 1.5, 2.1, 1.3)[i - 1]; t = np.arctan2(Y, X); ray = np.interp(t, np.linspace(-np.pi, np.pi, 181), np.r_[(q := np.convolve(np.tile(np.random.default_rng(1700 + i).random(180), 3), np.ones(3) / 3, "same")[180:360]), q[0]]).astype(F)
        v = 1 - R / r / (0.72 + 0.55 * ray * (0.6 if i == 4 else 1)) + (big(1710 + i, 2, 16) - 0.5) * 0.7 + (fbm(1720 + i, 10, 260, 0.35) - 0.5) * 0.55; a = step(-0.10, 0.75, v); m = Mark("#0f0d0c"); soot = scatter("burned_ground_01", 1730 + i, 6).to("#1e1b1a", 0.8, 0.2); m.lay(soot.c, a * 0.96, s=soot.s * 0.6)
        pale = step(0.45, 0.9, v + (fbm(1740 + i, 8, 200, 0.4) - 0.5) * 0.5); m.lay("#5f5a56", pale * 0.45); strew(m, stones(1750 + i), (70, 130, 220, 100)[i - 1], (0.02, 0.09), 1760 + i, step(0.1, 0.7, v), color=("#1b1918", "#292524", "#393330"), gain=(0.7, 1.2), lift=0.0); return m

    def tread(s, d):
        """Blocks of a tyre 26 cm wide: along the way, and across it."""
        w = np.abs(d); lug = step(0.30, 0.42, np.abs(((s + w * 0.9) / 0.085) % 1 - 0.5) * 2); rib = step(0.008, 0.014, np.abs(w - 0.045)) * step(0.008, 0.014, np.abs(w - 0.09)); return step(0.135, 0.120, w) * lug * rib

    @many("tracks", 4)
    def tracks(i):
        if i == 2: return turned(tracks(1))
        m = Mark("#241f1a"); s, d = X, Y + 0.06 * np.sin(X * 1.3); ends = step(2.5, 1.7, np.abs(X + (big(1801) - 0.5)))
        if i == 3: cx, cy, r = -2.6, 2.6, 3.4; t = np.arctan2(Y - cy, X - cx); s, d = t * r, np.hypot(X - cx, Y - cy) - r; ends = step(1.62, 1.3, np.abs(t + np.pi / 4) * 1.55 + (big(1803) - 0.5) * 0.4)
        if i == 4:
            for k, o in ((0, -0.75), (1, 0.75)): b = Y - o - 0.10 * (X + 2) ** 2 * 0.25 + 0.2; w = step(0.12, 0.085, np.abs(b)); streak = fbm(1810 + k, 10, 400, 0.2, (0.05, 1.0), smooth=True); m.lay("#191817", w * step(-2.3, -1.3, X) * step(2.4, 1.6, X) * (0.30 + 0.62 * step(0.15, 0.8, streak + 0.25 * step(-1, 2, X))) * (0.55 + 0.45 * fbm(1812, 60, 400, 0.1)))
            return m
        mud = scatter("brown_mud", 1820, 6).to("#4c4338", 1.0, 0.5)
        for o in (-0.75, 0.75): t_ = tread(s, d - o); w = step(0.17, 0.12, np.abs(d - o)); have = ends * cover(fbm(1830 + int(o > 0), 8, 200, 0.4) * 0.6 + big(1832, 2, 6) * 0.4, 0.72, 0.18); m.lay(mud.c * 0.85, w * have * 0.45); m.lay(mud.c * 1.1, t_ * have * 0.85, h=t_ * have * 0.007)
        cr = cover(fbm(1840, 14, 260, 0.3), 0.06, 0.02) * step(0.45, 0.1, np.minimum(np.abs(d - 0.75), np.abs(d + 0.75))) * ends; m.lay(mud.c, cr * 0.8, h=cr * 0.005); return m

    @mark("skid_ring")
    def skid_ring():
        """Where a heavy van turns every night: three rings of rubber that nearly agree, and one slide. Drawn at half scale, 16 m across."""
        m = Mark("#1b1816"); m.wide = 2; x, y = X * 2, Y * 2
        grain, bars, gone, dust = fbm(1850, 8, 400, 0.15, (0.10, 1.0), smooth=True), fbm(1851, 60, 500, 0.0, (0.05, 1.0), smooth=True), fbm(1852, 7, 60, 0.6, smooth=True), scatter("dirt", 1853, 4).to("#5f564b", 1.1, 0.4)
        for n, (cx, cy, r, load, slide) in enumerate(((0.0, 0.05, 4.62, 0.80, 0.0), (0.30, -0.24, 4.74, 0.62, 0.0), (-0.20, 0.10, 4.58, 0.92, 0.85))):
            t = np.arctan2(y - cy, x - cx); d0 = np.hypot(x - cx, y - cy) - r; q = np.mod(t - 0.35, 2 * np.pi)
            d0 = d0 - slide * step(0.0, 0.42, q) * step(1.05, 0.50, q) - 0.10 * np.sin(2 * t + n * 2.1) - 0.05 * np.sin(5 * t + n)
            for o in (-0.9, 0.9):
                d = d0 - o; u, v = t / np.pi * N, (d + 3 * n + o) * P; at = lambda f: g.wrap_map(f, u, v)
                hot = slide > 0; near = step(0.0, 0.3, q) * step(1.5, 0.9, q) if hot else 0.0
                band = step(0.185, 0.140, np.abs(d)); side = np.exp(-((np.abs(d) - 0.13) / 0.05) ** 2); have = 0.35 + 0.65 * step(0.22, 0.62, at(gone))
                m.lay(dust.c, step(0.55, 0.16, np.abs(d)) * step(0.12, 0.24, np.abs(d)) * step(0.35, 0.8, at(gone)) * 0.12)
                m.lay("#171513", band * np.clip((0.34 + 0.34 * at(grain) + 0.22 * side + 0.45 * near) * (0.7 + 0.45 * at(bars)) * have * load, 0, 0.93))
        crumbs = cover(fbm(1856, 90, 500, 0.05), 0.02, 0.008) * step(0.05, 0.35, soft(m.a, 14)); m.lay("#1d1a18", crumbs * 0.8); return m

    def worn(seed, share=0.72): f = fbm(seed, 9, 300, 0.35) * 0.75 + fbm(seed + 1, 60, 400, 0.05) * 0.25; return cover(f, share, 0.06) * (1 - 0.9 * step(0, 0.3, cracks(seed + 2, 7, 0.02, 0.7, 0.3))) * (0.80 + 0.2 * fbm(seed + 3, 80, 400, 0.05))
    def coat(m, shape, seed, tone, share=0.72): w = shape * worn(seed, share); n = fbm(seed + 5, 8, 200, 0.4)[..., None]; m.lay(hexa(tone) * (0.72 + 0.4 * n), w * 0.95, h=w * 0.0015); m.lay("#47433d", shape * cover(fbm(seed + 6, 8, 260, 0.4), 0.3, 0.2) * 0.35); return m
    WHITE, YELLOW = "#a8a69e", "#a3813a"

    @many("lane_white", 2)
    def lane_white(i): m = coat(Mark("#6b6963"), rect(0, 0, 3.0, 0.15), 1900, WHITE); return m if i == 1 else turned(m)
    @many("lane_yellow", 2)
    def lane_yellow(i): m = coat(Mark("#6b5a35"), np.maximum(rect(0, -0.11, 4.0, 0.11), rect(0, 0.11, 4.0, 0.11)), 1910, YELLOW); return m if i == 1 else turned(m)

    @many("lane_arrow", 4)
    def lane_arrow(i):
        shape = np.maximum(rect(-0.55, 0, 2.3, 0.16), step(-0.008, 0.008, np.minimum(X - 0.5, 0.46 * (1 - (X - 0.5) / 1.15) - np.abs(Y)))); m = coat(Mark("#6b6963"), shape, 1920, WHITE)
        for _ in range(i - 1): m = turned(m)
        return m

    @mark("crosswalk")
    def crosswalk(): return coat(Mark("#6b6963"), np.maximum.reduce([rect(0, k * 0.95, 2.6, 0.48) for k in (-2, -1, 0, 1, 2)]), 1930, WHITE, 0.62)
    @mark("crosswalk_y")
    def crosswalk_y(): return turned(crosswalk())
    @many("parking", 2)
    def parking(i): m = coat(Mark("#6b6963"), np.maximum.reduce([rect(-1.25, 0, 0.10, 5.0), rect(1.25, 0, 0.10, 5.0), rect(0, -2.45, 2.6, 0.10)]), 1940, WHITE, 0.6); return m if i == 1 else turned(m)

    @mark("landing_mark")
    def landing_mark():
        ring = step(0.055, 0.045, np.abs(R - 0.92)); corner = np.maximum.reduce([rect(sx * 1.15, sy * 1.30, 0.42, 0.10) for sx in (-1, 1) for sy in (-1, 1)] + [rect(sx * 1.30, sy * 1.15, 0.10, 0.42) for sx in (-1, 1) for sy in (-1, 1)]); bars = np.maximum.reduce([rect(0, y, 0.62, w) for y, w in ((-0.30, 0.10), (-0.12, 0.05), (0.0, 0.12), (0.17, 0.04), (0.28, 0.09))])
        m = Mark("#5a4c30"); m.lay("#3a3834", step(-0.02, 0.02, 1.42 - np.maximum(np.abs(X), np.abs(Y))) * 0.42 * worn(1955, 0.85)); coat(m, np.maximum(ring, corner), 1950, "#b0823a", 0.78); coat(m, bars, 1960, WHITE, 0.72); return m

    @many("drain", 2)
    def drain(i):
        m = Mark("#1a1816"); m.lay("#2a2825", step(-0.35, 0.5, blot(2000 + i, 0.95, 0.8, 0.9, 0.3)) * 0.6); iron = scatter("rusty_metal_04", 2005, 5).to("#4a443f", 0.9, 0.5)
        if i == 1:
            w, l = 0.52, 0.84; con = g.concrete_base(); m.lay(con.c * 0.8, rect(0, 0, l + 0.24, w + 0.24, 0.02) * 0.95, s=con.s); frame = rect(0, 0, l, w) ; m.lay("#0e0f10", frame, h=-0.02 * frame); slot = np.abs((X / 0.075) % 1 - 0.5) * 2; bar = np.maximum(step(0.45, 0.55, slot), np.maximum(step(0.03, 0.022, np.abs(Y)), 1 - rect(0, 0, l - 0.09, w - 0.09))) * frame; m.lay(iron.c, bar, h=bar * 0.012); return m
        c, s, h, a = max(g.atlas("ManholeCover003"), key=lambda p: p[3].size); ring = step(0.47, 0.44, R); m.lay("#26241f", ring * 0.95); g.stamp(m, (c, s, h, a), M / 2, M / 2, 0.80, 0.5, dark=0.3, gain=0.42, lift=0.001, color=None); m.lay("#54402f", ring * cover(fbm(2010, 9, 200, 0.4), 0.45, 0.2) * 0.45); return m

    @many("rust_stain", 2)
    def rust_stain(i):
        """Old water left it in the cracks; between them there is little."""
        m = Mark("#3a2a20"); r = (0.6, 0.95)[i - 1]; v = blot(2100 + i, r, r * 0.8, 1.2, 0.7); n = fbm(2110 + i, 9, 260, 0.4); seams = np.maximum(cracks(2130 + i, 15, 0.030, 0.95, 0.12, 0.03), cracks(2140 + i, 8, 0.035, 0.9, 0.25, 0.04))
        m.lay("#4c3a2d", step(-0.15, 0.9, v) * n ** 2 * 0.42); m.lay("#4a3122", np.clip(soft(seams, 1.6) * 1.3, 0, 1) * step(-0.25, 0.5, v) * (0.25 + 0.45 * n))
        return m

    def chalked(m, strokes, seed, tone="#a7a59d", width=0.026):
        rng = np.random.default_rng(seed); a = np.zeros((N, N), F)
        for s in strokes: s = np.array(s, F); t = np.linspace(0, 1, max(8, len(s) * 6)); q = np.stack([np.interp(t, np.linspace(0, 1, len(s)), s[:, k]) for k in (0, 1)], -1); a = np.maximum(a, line(q + np.cumsum(rng.normal(0, 0.0035, q.shape), 0) * 0.6, width * rng.uniform(0.8, 1.25)))
        n = cover(fbm(seed + 1, 40, 400, 0.15), 0.62, 0.2) * (0.55 + 0.45 * cover(fbm(seed + 2, 8, 120, 0.4), 0.75, 0.2)); m.lay(tone, a * n * 0.85); m.lay(tone, soft(a, 3) * 0.10); return m
    def arc(cx, cy, r, a0=0, a1=2 * math.pi, n=40): return [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(a0, a1, n)]
    def along(strokes, k=1.0, at=(0, 0)):
        """Drawn upright for the viewer: right on the page is right on the screen."""
        return [[((u + v) * 0.7071 * k + at[0], (-u + v) * 0.7071 * k + at[1]) for u, v in s] for s in strokes]
    DIGIT = {"0": [arc(0, 0, 0.2, 0.3, 6.6, 20)], "4": [[(0.08, -0.26), (-0.16, 0.08), (0.18, 0.08)], [(0.10, -0.10), (0.08, 0.28)]], "1": [[(-0.08, -0.16), (0.04, -0.28), (0.03, 0.28)]], ":": [[(0, -0.10), (0.01, -0.07)], [(0, 0.10), (0.01, 0.13)]]}

    @many("chalk", 3)
    def chalk(i):
        m = Mark("#6f6d67")
        if i == 1:
            s = []; x = -0.95
            for ch in "04:10": x += 0.12 if ch == ":" else 0.24; s += [[(u * 1.05 + x, v * 1.7) for u, v in d] for d in DIGIT[ch]]; x += 0.12 if ch == ":" else 0.24
            return chalked(m, along(s + [arc(0.0, 0.0, 1.25, 0.2, 6.9, 60)], 1.0) + along([[(-0.9, 0.62), (0.95, 0.55)], [(-0.85, 0.70), (0.9, 0.66)]]), 2200)
        if i == 2:
            s = [[(k * 0.13 + g_ * 0.85 + 0.02 * k, -0.26 + 0.02 * (k % 2)), (k * 0.13 + g_ * 0.85, 0.24)] for g_ in range(-1, 2) for k in range(4)] + [[(-0.10 + g_ * 0.85, 0.16), (0.52 + g_ * 0.85, -0.18)] for g_ in range(-1, 2)] + [[(-0.8, 0.62), (0.9, 0.60), (0.62, 0.44)], [(0.9, 0.60), (0.65, 0.78)]]; return chalked(m, along(s), 2210)
        s = [arc(-0.6, -0.2, 0.32, 0, 6.6), arc(0.75, 0.35, 0.22, 0, 6.7), [(-0.28, -0.12), (0.1, 0.0), (0.2, 0.25), (0.52, 0.32)], [(-0.7, -0.3), (-0.5, -0.1)], [(-0.5, -0.32), (-0.72, -0.08)], [(-0.2, 0.7), (0.1, 0.55), (0.45, 0.72), (0.8, 0.62)], [(-0.2, 0.8), (0.1, 0.65), (0.45, 0.82), (0.8, 0.72)], [(0.75, 0.13), (0.72, -0.35)], [(0.6, -0.2), (0.72, -0.37), (0.86, -0.22)], [(-1.1, -0.6), (-0.9, -0.62)], [(-1.1, -0.5), (-0.8, -0.52)]]; return chalked(m, along(s, 1.15), 2220)

    @many("ash_drift", 3)
    def ash_drift(i):
        m = Mark("#5e554d"); rx, ry = ((1.6, 0.6), (2.2, 0.9), (1.2, 1.0))[i - 1]; v = blot(2300 + i, rx, ry, 1.0, 0.25, 0.4 * i); b = g.ash_bed(2310 + i * 7).to("#7f7467", 1.0, 0.3); b.c *= (0.48 + 0.13 * step(0.1, 0.9, v))[..., None]; a = step(-0.10, 1.0, v + (b.h - 0.5) * 0.3 + (fbm(2340 + i, 5, 200, 0.6, (0.6, 1.4)) - 0.5) * 1.1); m.lay(b.c, a * 0.80, s=b.s); m.s += slopes(0.012 * step(-0.1, 1.0, v)) * a[..., None]; strew(m, stones(2330), 24, (0.02, 0.06), 2331 + i, a, color=("#3a3736", "#2c2a2a"), lift=0.0); return m

    @many("frost", 3)
    def frost(i):
        m = Mark("#8d9aa2"); r = (0.9, 1.4, 2.0)[i - 1]; v = blot(2400 + i, r, r * 0.8, 1.0, 0.2); fern = g.ridges(2410 + i, 8, 120, 0.7) ** 2; needle = np.maximum(g.ridges(2420 + i, 20, 200, 0.5, (0.4, 1.6)), g.ridges(2430 + i, 20, 200, 0.5, (1.6, 0.4))) ** 5; a = np.clip(step(-0.15, 0.9, v) * (0.30 + 0.5 * fern) + step(-0.3, 0.4, v) * needle * 0.6, 0, 0.86); m.lay("#a9b5bc", a, h=0.004 * needle * step(-0.2, 0.3, v)); m.lay("#c3ccd0", step(0.4, 1.0, v) * fern * 0.6); return m

    # Beds of dirt for the things drawn in Blender.
    def bed(name, tone, seed, r, sources=("dirt", "rocks_ground_09"), k=0.8):
        def f(): a, b = (scatter(s, seed + q, 4).to(tone, 1.0, 0.35) for q, s in enumerate(sources)); L = g.mix(a, b, cover(fbm(seed + 2, 8, 200, 0.4), 0.5), 0.8); v = blot(seed + 3, r, r * 0.8, 0.9, 0.0) + (fbm(seed + 4, 5, 90, 0.8) - 0.5) * 0.7; m = Mark("#38332d"); m.lay(L.c * 0.66, step(-0.20, 1.10, v + (L.h - 0.5) * 0.3) * k, s=L.s); return m
        made["bed_" + name] = f
    for i in range(1, 7): bed(f"rubble_{i}", ("#77726a", "#6f6a62", "#7a6a5e", "#74706a", "#6e6961", "#79736b")[i - 1], 2500 + i * 10, (1.0, 1.3, 1.5, 1.8, 1.2, 2.0)[i - 1], k=0.38)
    for i in range(1, 13): bed(f"litter_{i}", "#4d4740", 2900 + i * 10, (0.9, 1.1, 1.3, 1.5, 1.2, 1.8)[(i - 1) % 6], ("dirt", "dirt"), 0.26)
    for i in range(1, 4): bed(f"gravel_spill_{i}", ("#75716a", "#6d6962", "#7a7469")[i - 1], 2700 + i * 10, (1.0, 1.5, 2.0)[i - 1], ("low_tide_rocks", "gravel_floor_02"), 0.38)

    def project(m):
        """The mark in the game's projection, cut to what is there. `wide` is how many metres stand in one."""
        wide = getattr(m, "wide", 1); ys, xs = np.where(m.a > 0.01); ex = wide * max(abs(X[0, xs.min()]), abs(X[0, xs.max()]), abs(Y[ys.min(), 0]), abs(Y[ys.max(), 0])); W, H = int(min(ex, 4 * wide) * 160) + 8, int(min(ex, 4 * wide) * 80) + 6; q = 2
        sy, sx = np.mgrid[:2 * H * q, :2 * W * q].astype(F); sx = (sx + 0.5) / q - W; sy = (sy + 0.5) / q - H; u, v = (sx / 160 + sy / 80) / wide, (sy / 80 - sx / 160) / wide; inside = np.maximum(np.abs(u), np.abs(v)) < M / 2 - 0.02; u, v = (u + M / 2) * P - 0.5, (v + M / 2) * P - 0.5
        a = g.wrap_map(m.a, u, v) * inside; k = np.sqrt(1 + (m.s ** 2).sum(-1)); n = -m.s / k[..., None]; down = lambda z: cv2.resize(z, (2 * W, 2 * H), interpolation=cv2.INTER_AREA); A = down(a); w = np.maximum(A, 1e-4)
        get = lambda z: down(g.wrap_map(z.astype(F), u, v) * (a[..., None] if z.ndim == 3 else a)) / (w[..., None] if z.ndim == 3 else w); rgb, n = get(m.c), get(n)
        return dict(rgb=rgb.astype("f2"), a=A.astype("f2"), nx=n[..., 0].astype("f2"), ny=n[..., 1].astype("f2"), foot=np.array([W, H]))

    FLAT.mkdir(parents=True, exist_ok=True); bad = 0
    for name in only or made:
        if name not in made: continue
        try: np.savez(FLAT / f"{name}.npz", **project(made[name]())); g.source.cache_clear(); print(name, flush=True)
        except Exception: traceback.print_exc(limit=-2); print("FAILED", name); bad = 1
    used = ROOT / ".build/tmp/ground/used_decals.txt"; used.write_text("\n".join(sorted(g.USED | set(used.read_text().split() if used.exists() else []))) + "\n"); sys.exit(bad)


# ---------------------------------------------------------------- what has thickness

TINS = ("can_rusted", "oil_tin", "small_oil_can_01", "plastic_bottle_gallon", "bleach_bottle", "garden_gloves_01", "multi_cleaner_bottle", "pot_enamel_01", "lightbulb_01", "circuit_board")


def rendered(only):
    names = NAMES + [n for n in only[1:] if n not in NAMES] if only[:1] == ["sheet"] else NAMES; only = only[:1] if only[:1] == ["sheet"] else only
    import random
    import bpy, kit
    from mathutils import Euler, Matrix
    rgb = kit.rgb

    def shed(o):
        """Forgets an object but keeps its mesh for copies."""
        bpy.context.scene.collection.objects.unlink(o); return o
    def model(id, cache={}):
        if id not in cache:
            try: o = kit.ph_model(id); kit.weather(o, grime=0.55, dust=0.5, mud=0.35, fade=0.6); kit.place(o); cache[id] = shed(o)
            except Exception: traceback.print_exc(limit=-1); cache[id] = None
        return cache[id]
    def twin(src, at, rot=(0, 0, 0), scale=1.0):
        o = bpy.data.objects.new(src.name, src.data); o.matrix_world = Matrix.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Scale(scale, 4); bpy.context.scene.collection.objects.link(o); return o
    def sink(o, z=0.0):
        """Lets a turned object rest on the ground."""
        if o.type == "CURVE": co = np.array([q.co[:3] for s in o.data.splines for q in (s.bezier_points or s.points)], "f") - (0, 0, o.data.bevel_depth)
        else: co = np.empty(len(o.data.vertices) * 3, "f"); o.data.vertices.foreach_get("co", co)
        m = np.array(o.matrix_world); low = (co.reshape(-1, 3) @ m[2, :3]).min() + m[2, 3]; o.matrix_world.translation.z += z - low; return o

    def stuff():
        """Materials, made once for each scene."""
        m = {"concrete": kit.texture("concrete_debris", scale=1.0, tint=(0.62, 0.61, 0.59)), "slab": kit.texture("concrete_floor_worn_001", scale=0.8, tint=(0.80, 0.78, 0.74)), "wood": kit.texture("old_planks_02", scale=0.7, tint=(0.8, 0.78, 0.75))}
        m |= {k: kit.paint(k, rgb(c), metal=q, vary=0.2) for k, c, q in (("brick", "#6d4a3e", 0), ("brick2", "#5f463c", 0), ("rebar", "#4b3527", 1), ("tile", "#8a8a84", 0), ("sheet", "#83807a", 0), ("film", "#4f5a60", 0), ("film2", "#6d6a62", 0), ("card", "#6e5a42", 0), ("rag", "#4f423e", 0), ("rag2", "#45504f", 0), ("black", "#2a2b2d", 0), ("grey", "#434547", 0), ("ochre", "#6a5534", 0), ("red", "#56302a", 0), ("s1", "#706c66", 0), ("s2", "#7d7870", 0), ("s3", "#5d5a55", 0), ("s4", "#6d6459", 0))}
        for k in ("concrete", "slab", "brick", "brick2", "wood", "tile", "s1", "s2"): kit.weather(m[k], dust=0.45, grime=0.4, mud=0.2)
        for k in ("sheet", "film", "film2", "card", "rag", "rag2"): kit.weather(m[k], grime=0.45, mud=0.2, dust=0.25)
        return m

    def lump(r, size, mat, flat=0.5):
        """A broken piece with flat faces."""
        n = r.randint(5, 7); a = sorted(r.uniform(0, 6.283) for _ in range(n)); pts = [(size * r.uniform(0.35, 0.6) * math.cos(t), size * r.uniform(0.35, 0.6) * math.sin(t)) for t in a]
        o = kit.prism(pts, size * flat * r.uniform(0.35, 0.8), bevel=size * 0.02, mat=mat); return kit.dent(o, size * 0.07, 2.2 / size, r.random() * 50, 2)
    def brick(r, mat): o = kit.box((0.22 * r.choice([1, 1, 0.55, 0.7]), 0.105, 0.065), bevel=0.006, mat=mat); return kit.dent(o, 0.008, 14, r.random() * 50, 2)
    def crumpled(r, w, l, mat, high=0.05):
        s = r.random() * 99; f = lambda u, v: ((u - 0.5) * w * (1 - 0.12 * abs(kit.noise3(u * 2, v * 2, s))), (v - 0.5) * l * (1 - 0.12 * abs(kit.noise3(v * 2, u * 2, s + 5))), 0.01 + high * abs(kit.noise3(u * 3.1, v * 3.1, s + 9)) + high * 0.5 * abs(kit.noise3(u * 8, v * 8, s + 3))); return kit.grid(f, 26, 26, mat=mat, angle=40)
    def stick(r, l, mat): return kit.dent(kit.box((l, r.uniform(0.05, 0.12), r.uniform(0.015, 0.03)), bevel=0.003, mat=mat), 0.006, 6, r.random() * 9, 2)
    def bar(r, l, mat): p = [(0, 0, 0)]; d = r.uniform(0, 6.28); return kit.pipe([(l * (k / 5 - 0.5), 0.10 * l * math.sin(k * 1.1 + d), 0.02 + 0.05 * l * (1 + math.sin(k * 1.7 + d)) * (k % 5 > 0)) for k in range(6)], 0.007, mat)

    def heap(r, n, rx, ry, pile, make):
        """Throws pieces, more and higher in the middle."""
        out = []
        for _ in range(n):
            a, d = r.uniform(0, 6.283), abs(r.gauss(0, 0.48)); o = make(); o.matrix_world = Matrix.Translation((rx * d * math.cos(a), ry * d * math.sin(a), 0)) @ Euler((math.radians(r.gauss(0, 16)), math.radians(r.gauss(0, 16)), r.uniform(0, 6.283))).to_matrix().to_4x4(); out.append(sink(o, max(0.0, pile * (1 - d * 1.6)) * r.uniform(0.2, 1) - 0.012))
        return out

    def rubble(i):
        m, r = stuff(), random.Random(300 + i); rx, ry = ((0.8, 0.6), (1.1, 0.8), (1.3, 1.0), (1.6, 1.2), (1.1, 0.9), (1.9, 1.3))[i - 1]; k = rx * ry; o = heap(r, int(60 * k ** 0.6), rx, ry, 0.05, lambda: lump(r, r.uniform(0.04, 0.11), m[r.choice(("concrete", "s1", "s4", "brick2"))]))
        if i in (1, 4, 6): o += heap(r, int(20 * k ** 0.6), rx * 0.8, ry * 0.8, 0.12, lambda: lump(r, r.uniform(0.14, 0.34), m[r.choice(("concrete", "slab"))]))
        if i in (2, 4, 6): o += heap(r, (34, 0, 26, 0, 30)[i - 2], rx * 0.85, ry * 0.85, 0.10, lambda: brick(r, m[r.choice(("brick", "brick2"))]))
        if i in (3, 5, 6): o += heap(r, (5, 0, 7, 4)[i - 3], rx * 0.6, ry * 0.6, 0.12, lambda: lump(r, r.uniform(0.5, 0.85), m["slab"], 0.24))
        if i in (3, 5): o += heap(r, 7 if i == 3 else 13, rx * 0.8, ry * 0.8, 0.10, lambda: bar(r, r.uniform(0.6, 1.3), m["rebar"]))
        if i in (2, 4): o += heap(r, 9, rx * 0.9, ry * 0.9, 0.14, lambda: stick(r, r.uniform(0.4, 1.1), m["wood"]))
        if i == 1: o += heap(r, 12, rx, ry, 0.05, lambda: kit.box((0.15 * r.choice((1, 0.5)), 0.15, 0.008), mat=m["tile"], bevel=0.001))
        return o

    def rubbish(r, m, n, rx, ry, pile=0.05):
        o = heap(r, int(n * 0.5), rx, ry, pile, lambda: crumpled(r, r.uniform(0.12, 0.5), r.uniform(0.1, 0.4), m[r.choice(("sheet", "film", "film2", "card", "rag", "rag2", "black", "sheet"))], r.uniform(0.02, 0.07)))
        tins = [k for k in map(model, TINS) if k]
        o += heap(r, int(n * 0.45), rx, ry, pile, lambda: twin(r.choice(tins), (0, 0, 0), scale=r.uniform(0.8, 1.05))); 
        for q in o[-int(n * 0.45):]: q.matrix_world = q.matrix_world @ Euler((math.radians(r.choice((90, 90, 90, 0))), 0, 0)).to_matrix().to_4x4(); sink(q, 0)
        o += heap(r, int(n * 0.3), rx, ry, pile, lambda: stick(r, r.uniform(0.15, 0.5), m["wood"])); o += heap(r, int(n * 0.5), rx, ry, 0, lambda: lump(r, r.uniform(0.02, 0.06), m[r.choice(("s1", "s3", "s4"))])); return o
    def pale(r, n, rx, ry):
        """The light things on top: newspaper, white bags, cans, a wrapper here and there."""
        m = {k: kit.paint(k, rgb(c), vary=0.1) for k, c in (("news", "#aca797"), ("print", "#6f6c65"), ("bag", "#b9bab6"), ("can", "#85888a"), ("shine", "#d3d6d4"), ("yellow", "#a98c42"), ("reddish", "#8c4238"))}
        for k in ("news", "bag", "yellow", "reddish"): kit.weather(m[k], grime=0.2, mud=0.08, dust=0.1)
        def news():
            o = crumpled(r, r.uniform(0.32, 0.46), r.uniform(0.26, 0.34), m["news"], 0.035); o.data.materials.append(m["print"])
            for f in o.data.polygons: u, v = f.index % 26, f.index // 26; f.material_index = int(1 < u < 24 and u % 8 != 1 and (v in (22, 23) or (1 < v < 20 and v % 2 == 0)))
            return o
        def can():
            q = r.uniform(0.9, 1.1); o = kit.cyl(0.036 * q, 0.13 * q, seg=16, bevel=0.004, mat=m["can"]); o.data.materials.append(m["shine"])
            for f in o.data.polygons: f.material_index = int(abs(f.normal.z) > 0.7 or f.normal.x > 0.8 or f.normal.y > 0.9)
            return o
        o = heap(r, math.ceil(n * 0.13), rx, ry, 0.12, news) + heap(r, 1 + n // 40, rx * 0.8, ry * 0.8, 0.12, lambda: crumpled(r, r.uniform(0.30, 0.42), r.uniform(0.26, 0.36), m["bag"], 0.13))
        c = heap(r, math.ceil(n * 0.09), rx * 1.2, ry * 1.2, 0.08, can)
        for q in c: q.matrix_world = q.matrix_world @ Euler((math.radians(90), 0, 0)).to_matrix().to_4x4(); sink(q, 0.03 * r.random())
        return o + c + heap(r, 1 + n // 24, rx * 1.2, ry * 1.2, 0.06, lambda: crumpled(r, r.uniform(0.10, 0.17), r.uniform(0.07, 0.12), m[r.choice(("yellow", "yellow", "reddish"))], 0.03))
    def litter(i):
        rx, ry, n = ((0.8, 0.6, 26), (1.0, 0.8, 40), (1.2, 0.8, 48), (1.4, 1.1, 56), (1.1, 1.0, 66), (1.7, 1.2, 88))[(i - 1) % 6]; a = i > 6; o = rubbish(random.Random(400 + i), stuff(), n, ry if a else rx, rx if a else ry); return o if a else o + pale(random.Random(700 + i), n, rx, ry)

    def spill(i): m, r = stuff(), random.Random(500 + i); rx = (0.9, 1.4, 1.9)[i - 1]; return heap(r, (260, 420, 620)[i - 1], rx, rx * (0.7, 0.55, 0.65)[i - 1], 0.035, lambda: lump(r, r.uniform(0.02, 0.075), m[r.choice(("s1", "s2", "s3", "s4"))], 0.8))

    def cables(i):
        m, r = stuff(), random.Random(600 + i); o = []
        def run(points, w, mat, z=0.0): o.append(kit.pipe([(x, y, w + z) for x, y in points], w, m[mat]))
        def wander(l, amp, y=0.0, n=9): ph = [r.uniform(0, 6.28) for _ in range(3)]; return [(l * (k / (n - 1) - 0.5), y + amp * sum(math.sin(k * f + p) / f for f, p in zip((0.7, 1.3, 2.1), ph))) for k in range(n)]
        if i in (1, 2):
            for k in range(4): run(wander(4.4, 0.14, (k - 1.5) * 0.10), r.uniform(0.014, 0.026), ("black", "grey", "black", "red")[k], 0.02 * (k % 2))
            o.append(kit.box((0.34, 0.26, 0.09), (0.7, 0.02, 0), (0, 0, 8), mat=m["grey"])); o.append(kit.cyl(0.05, 0.22, (-0.9, 0.05, 0.045), (0, 90, 5), mat=m["ochre"]))
            if i == 2:
                for q in o: q.matrix_world = Matrix.Rotation(math.radians(90), 4, "Z") @ q.matrix_world
        if i == 3:
            for k, (rad, w, mat) in enumerate(((0.42, 0.022, "black"), (0.36, 0.018, "ochre"))): run([((rad + 0.03 * math.sin(t * 1.9 + k)) * math.cos(t) + t * 0.004, (rad + 0.03 * math.cos(t * 2.3)) * math.sin(t)) for t in [q * 0.35 for q in range(80)]], w, mat, 0.03 * k)
            run([(0.42, 0.0), (0.8, -0.25), (1.3, -0.15), (1.7, -0.5)], 0.022, "black"); o.append(kit.box((0.10, 0.06, 0.05), (1.75, -0.53, 0), (0, 0, -35), mat=m["grey"]))
        if i == 4:
            for k in range(9): q = wander(r.uniform(2.0, 3.2), r.uniform(0.3, 0.6), r.uniform(-0.3, 0.3), 11); a = r.uniform(0, 3.14); run([(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in q], r.uniform(0.012, 0.03), r.choice(("black", "black", "grey", "red", "ochre")), 0.018 * k)
        return o

    def blur(a, r):
        for ax in (0, 1):
            for _ in range(2): p = np.pad(a, [(r + 1, r) if k == ax else (0, 0) for k in (0, 1)]).cumsum(ax); a = (np.take(p, range(2 * r + 1, p.shape[ax]), ax) - np.take(p, range(0, p.shape[ax] - 2 * r - 1), ax)) / (2 * r + 1)
        return a

    def together(front, back, pad=26):
        """The rendered things over their bed, with the dark they throw on it."""
        W = max(front["foot"][0], front["a"].shape[1] - front["foot"][0], back["foot"][0] if back else 0) + pad; H = max(front["foot"][1], front["a"].shape[0] - front["foot"][1], back["foot"][1] if back else 0) + pad
        def put(f, k): v = f[k]; c = np.zeros((2 * H, 2 * W, *v.shape[2:]), "f"); y, x = H - int(f["foot"][1]), W - int(f["foot"][0]); c[y:y + v.shape[0], x:x + v.shape[1]] = v; return c
        a = put(front, "a"); near = np.clip(blur(np.roll(a, (2, 2), (0, 1)), 3) * 0.75 + blur(np.roll(a, (4, 6), (0, 1)), 9) * 0.45, 0, 1); dark = np.array([0.012, 0.011, 0.010], "f")
        if back: b = put(back, "a"); c = put(back, "rgb") * (1 - 0.62 * near)[..., None]; bn = {k: put(back, k) for k in ("nx", "ny")}
        else: b = np.zeros_like(a); c = np.zeros((*a.shape, 3), "f"); bn = {k: np.zeros_like(a) for k in ("nx", "ny")}
        sh = np.clip(near * 0.60 - b, 0, 1); B = b + sh * (1 - b); c = (c * b[..., None] + dark * (sh * (1 - b))[..., None]) / np.maximum(B, 1e-4)[..., None]; A = a + B * (1 - a); w = np.maximum(A, 1e-4); over = lambda f, g: (f * a + g * B * (1 - a)) / w
        return {"rgb": (put(front, "rgb") * a[..., None] + c * (B * (1 - a))[..., None]) / w[..., None], "a": A, "nx": over(put(front, "nx"), bn["nx"]), "ny": over(put(front, "ny"), bn["ny"]), "nz": None, "h": over(put(front, "h"), 0), "g": np.zeros_like(a), "foot": (W, H)}

    if only == ["bed"] or not (only or (ROOT / ".build/tmp/ground/bed.npz").exists()):
        above(kit, stuff, rubbish); model.__defaults__[0].clear()
        if only: return
    made = {**{f"rubble_{i}": lambda i=i: rubble(i) for i in range(1, 7)}, **{f"litter_{i}": lambda i=i: litter(i) for i in range(1, 13)}, **{f"gravel_spill_{i}": lambda i=i: spill(i) for i in range(1, 4)}, **{f"cable_{i}": lambda i=i: cables(i) for i in range(1, 5)}}
    keep = ROOT / ".build/tmp/ground/solid"; keep.mkdir(parents=True, exist_ok=True); kit.reset(samples=20)
    for name in made if only != ["sheet"] else ():
        if (only and name not in only) or (not only and (keep / f"{name}.npz").exists()): continue
        try: objs = made[name](); f = kit.shoot(objs)[0]
        except Exception: traceback.print_exc(limit=-3); print("FAILED", name, flush=True); continue
        np.savez(keep / f"{name}.npz", **{k: np.asarray(v, "f2") if k != "foot" else np.array(v) for k, v in f.items() if k != "nz"}); print("DRAWN", name, f["a"].shape, flush=True)
        for o in objs: bpy.data.objects.remove(o)
    sheet = kit.Sheet("art/props/decals", quality=84, sharpen=0.3); load = lambda p: dict(np.load(p)) if p.exists() else None
    for name in names:
        solid, bed = load(keep / f"{name}.npz"), load(FLAT / f"bed_{name}.npz"); flat = load(FLAT / f"{name}.npz") or bed
        if solid: f = together(solid, bed)
        elif flat: f = {k: np.asarray(v, "f") if k != "foot" else (int(v[0]), int(v[1])) for k, v in flat.items()}; f["h"] = f["g"] = np.zeros_like(f["a"])
        else: print("MISSING", name); f = {k: np.zeros((8, 8), "f") for k in ("a", "nx", "ny", "h", "g")} | {"rgb": np.zeros((8, 8, 3), "f"), "foot": (4, 4)}
        f["h"] = np.clip(f["h"], 0, 0.5); sheet.names[name] = sheet.add(f)
    sheet.save(zmax=0.5); slim(ROOT / "art/props/decals.webp", kit.CWEBP)


def slim(path, cwebp="cwebp", q=60):
    """Soft marks have a grainy alpha, which weighs more than the colour. Fourteen levels of it are enough; the colour stays as it is."""
    path, dwebp = Path(path), shutil.which(str(cwebp).replace("cwebp", "dwebp"))
    if not dwebp: print("slim: no dwebp here, the sheet keeps its weight", flush=True); return
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([dwebp, "-quiet", str(path), "-o", f"{t}/a.png"], check=True)
        subprocess.run([cwebp, "-quiet", "-mt", "-q", "5", "-alpha_q", str(q), "-alpha_filter", "best", "-m", "6", f"{t}/a.png", "-o", f"{t}/a.webp"], check=True)
        def parts(b):
            i, out = 12, []
            while i + 8 <= len(b): n = int.from_bytes(b[i + 4:i + 8], "little"); out.append((b[i:i + 4], b[i + 8:i + 8 + n])); i += 8 + n + (n & 1)
            return out
        alpha = dict(parts(Path(f"{t}/a.webp").read_bytes()))[b"ALPH"]; whole = b""
        for name, data in parts(path.read_bytes()): data = alpha if name == b"ALPH" else data; whole += name + len(data).to_bytes(4, "little") + data + b"\0" * (len(data) & 1)
    tmp = path.with_suffix(".tmp"); tmp.write_bytes(b"RIFF" + (len(whole) + 4).to_bytes(4, "little") + b"WEBP" + whole); os.replace(tmp, path)


def above(kit, stuff, rubbish):
    """Eight metres of waste seen from straight above, wrapped at the edges."""
    import random
    import bpy
    kit.reset(samples=24); m, r = stuff(), random.Random(77); objs = rubbish(r, m, 1500, 1, 1, 0.0)
    for o in objs: z = o.matrix_world.translation.z; o.matrix_world.translation = (r.uniform(-4, 4), r.uniform(-4, 4), z - 0.02 + r.uniform(0, 0.10))
    for o in list(objs):
        x, y, z = o.matrix_world.translation
        for dx in (-8, 0, 8):
            for dy in (-8, 0, 8):
                if (dx or dy) and abs(x + dx) < 5 and abs(y + dy) < 5: q = bpy.data.objects.new("wrap", o.data); q.matrix_world = o.matrix_world.copy(); q.matrix_world.translation = (x + dx, y + dy, z); objs.append(q)
    st = kit._stage
    for o in objs:
        for s in o.material_slots: kit._gbuffer(s.material)
        if o.name not in st.collection.objects: st.collection.objects.link(o)
    cam = st.camera; cam.rotation_euler = (0, 0, 0); cam.location = (0, 0, 50); cam.data.ortho_scale = 8; rd = st.render; rd.resolution_x = rd.resolution_y = 2048; path = kit.TMP / "bed.exr"; rd.filepath = str(path); bpy.ops.render.render(write_still=True, scene="stage")
    p = kit._read_exr(path); f = kit._frame(p["Combined"], p["gb_n"], p["gb_h"], (0, 0)); half = lambda v: v.reshape(1024, 2, 1024, 2, *v.shape[2:]).mean((1, 3)); a = half(f["a"]); w = np.maximum(a, 1e-3); get = lambda v: half(v * (f["a"][..., None] if v.ndim == 3 else f["a"])) / (w[..., None] if v.ndim == 3 else w); nz = np.maximum(f["nz"], 0.3)
    np.savez(ROOT / ".build/tmp/ground/bed.npz", c=get(f["rgb"]).astype("f"), s=np.dstack([get(-f["nx"] / nz), get(-f["ny"] / nz)]).astype("f"), h=get(f["h"]).astype("f"), a=a.astype("f")); print("BED", a.mean())


try: import bpy
except ImportError: bpy = None
if __name__ == "__main__":
    if bpy: rendered(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    else: flat_marks(sys.argv[1:])

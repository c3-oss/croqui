"""The grounds: seamless 8 x 8 m squares, mixed in NumPy and OpenCV.

    tools/heavy python3 forge/ground.py [names]          mixes and writes art/ground/
    tools/heavy python3 forge/ground.py try [names]      mixes and draws .build/look/ground_<name>.png
    tools/heavy python3 forge/ground.py pack [names]     writes what was tried
    python3 forge/ground.py wall [names]                 .build/look/ground_wall.png, all of them together

`x` runs right and `y` down the picture, as in the game. A slope is dh/dx, dh/dy in metres to a metre.
"""
import json, os, subprocess, sys, tempfile, traceback
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

cv2.setNumThreads(2)
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / ".build/sources/ground"
AGENT = "asset-tool/1.0"
N, M = 1024, 8.0
P = N / M
F = np.float32
YY, XX = np.mgrid[:N, :N].astype(F)


def lin(v): v = np.asarray(v, F); return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).astype(F)
def srgb(v): v = np.clip(v, 0, 1); return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055).astype(F)
def hexa(h): return lin([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
def lum(c): return c @ np.array([0.2126, 0.7152, 0.0722], F)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def soft(a, r):
    """Blur that wraps. `r` in pixels of the array."""
    p = int(r * 3) + 2; q = cv2.copyMakeBorder(np.ascontiguousarray(a), p, p, p, p, cv2.BORDER_WRAP)
    return cv2.GaussianBlur(q, (0, 0), r)[p:-p, p:-p]


# Sources

def fetch(url, path):
    path = Path(path)
    if path.exists() and path.stat().st_size: return path
    path.parent.mkdir(parents=True, exist_ok=True); tmp = f"{path}.{os.getpid()}"
    subprocess.run(["curl", "-sSfL", "--retry", "3", "-A", AGENT, "-o", tmp, url], check=True); os.replace(tmp, path)
    return path


USED = set()


@lru_cache(3)
def source(id, density):
    """A Poly Haven surface at `density` pixels to a metre: metres across, colour, slopes, height 0..1, roughness."""
    USED.add(id); d = SRC / "ph" / id
    info = json.loads(fetch("https://api.polyhaven.com/assets?type=textures", SRC / "textures.json").read_text())[id]
    files = json.loads(fetch(f"https://api.polyhaven.com/files/{id}", d / "files.json").read_text())
    got = {k: cv2.imread(str(fetch(files[k]["1k"]["jpg"]["url"], d / f"{k}.jpg")), cv2.IMREAD_UNCHANGED).astype(F) / 255 for k in ("Diffuse", "nor_gl", "Rough", "Displacement") if k in files}
    dim = info["dimensions"][0] / 1000; size = min(int(round(dim * density)), 2048)
    fit = lambda a: cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA if a.shape[0] > size else cv2.INTER_CUBIC)
    flat = lambda a: a if a.ndim == 2 else a[..., 0]
    n = got["nor_gl"][..., ::-1] * 2 - 1; z = np.maximum(n[..., 2], 0.25)
    s = fit(np.dstack([-n[..., 0] / z, n[..., 1] / z])); s = s - soft(s, min(0.25 * density, size / 6))
    h = flat(got["Displacement"]) if "Displacement" in got else np.full(n.shape[:2], 0.5, F)
    lo, hi = np.percentile(h, (1, 99)); h = fit(np.clip((h - lo) / max(hi - lo, 1e-3), 0, 1))
    return dim, fit(lin(got["Diffuse"][..., :3][..., ::-1])), s, h, fit(flat(got["Rough"]))


def wrap_map(a, u, v, how=cv2.INTER_CUBIC):
    """Samples a wrapping picture at pixel places."""
    k = a.shape[0]; q = cv2.copyMakeBorder(a, 2, 3, 2, 3, cv2.BORDER_WRAP)
    return cv2.remap(q, (np.mod(u, k) + 2).astype(F), (np.mod(v, k) + 2).astype(F), how)


def take(id, x, y, turn=0.0, scale=1.0):
    """The surface at metres x, y after a turn: everything `source` has, with slopes back in world axes."""
    dim, c, s, h, r = source(id, int(P / scale)); k = c.shape[0] / (dim * scale)
    ca, sa = np.cos(turn), np.sin(turn); u, v = (ca * x - sa * y) * k, (sa * x + ca * y) * k
    s = wrap_map(s, u, v); s = np.dstack([ca * s[..., 0] + sa * s[..., 1], -sa * s[..., 0] + ca * s[..., 1]])
    return wrap_map(c, u, v), s, wrap_map(h, u, v), wrap_map(r, u, v)


def hash01(i, seed):
    """Numbers 0..1 for whole numbers."""
    v = (np.asarray(i).astype(np.int64).astype(np.uint64) + np.uint64(seed * 7919 + 13)) * np.uint64(0x9E3779B97F4A7C15)
    v ^= v >> np.uint64(31); v *= np.uint64(0xBF58476D1CE4E5B9); v ^= v >> np.uint64(29); v *= np.uint64(0x94D049BB133111EB); v ^= v >> np.uint64(32)
    return ((v >> np.uint64(40)).astype(np.float64) / (1 << 24)).astype(F)


class Layer:
    """Colour (linear), slopes, height and gloss (0..1) of the whole square."""

    def __init__(self, c, s, h, g): self.c, self.s, self.h, self.g = c.astype(F), s.astype(F), h.astype(F), g.astype(F)
    def copy(self): return Layer(self.c.copy(), self.s.copy(), self.h.copy(), self.g.copy())

    def to(self, color, contrast=1.0, sat=0.6):
        """Moves the mean to a colour. `contrast` is on the spread, `sat` keeps that much of the hues of the source."""
        m = self.c.reshape(-1, 3).mean(0); r = np.maximum(self.c / m, 1e-3); l = lum(r)[..., None]
        r = np.maximum(l + (r - l) * sat, 1e-3) ** contrast
        self.c = r / r.reshape(-1, 3).mean(0) * hexa(color); return self

    def tint(self, color, amount):
        """Multiplies by a colour seen as a filter, white does nothing."""
        a = np.asarray(amount, F); a = a[..., None] if a.ndim else a
        self.c = self.c * (1 - a + a * hexa(color)); return self

    def paint(self, color, amount, gloss=None, flat=0.0):
        """Covers with a colour."""
        a = np.clip(np.asarray(amount, F) * np.ones((N, N), F), 0, 1); k = a[..., None]
        self.c = self.c * (1 - k) + (hexa(color) if isinstance(color, str) else color) * k
        if gloss is not None: self.g = self.g * (1 - a) + gloss * a
        if flat: self.s = self.s * (1 - k * flat)
        return self

    def rise(self, metres, weight=1.0):
        """Adds a height in metres, with its slopes. `weight` is what it adds to the 0..1 height, to a decimetre."""
        self.s = self.s + slopes(metres); self.h = self.h + metres * 10 * weight; return self

    def shade(self, amount=0.5, r=5):
        """Darkens the low places."""
        d = soft(self.h, r) - self.h; self.c = self.c * np.clip(1 - amount * np.clip(d * 3, -0.35, 1), 0.25, 1.3)[..., None]; return self


def slopes(h, px=1 / P):
    return np.dstack([(np.roll(h, -1, 1) - np.roll(h, 1, 1)), (np.roll(h, -1, 0) - np.roll(h, 1, 0))]).astype(F) / (2 * px)


def mix(a, b, m, high=0.0, sharp=0.18):
    """`b` over `a` by a mask. With `high`, the higher of the two wins first."""
    if high: w = np.clip(m, 0, 1); m = step(0.5 - sharp, 0.5 + sharp, w + (b.h - a.h) * high * 4 * w * (1 - w))
    m = np.clip(m, 0, 1).astype(F); k = m[..., None]
    return Layer(a.c * (1 - k) + b.c * k, a.s * (1 - k) + b.s * k, a.h * (1 - m) + b.h * m, a.g * (1 - m) + b.g * m)


def _down(a): return cv2.resize(a, (N, N), interpolation=cv2.INTER_AREA)


def scatter(id, seed=0, cells=4, turn=True, scale=1.0, bump=1.0, gloss=(0.0, 0.7), rows=None):
    """A surface laid as overlapping patches, each with its own place and turn, so 8 m hold no repeat."""
    x, y = (XX + 0.5) / P, (YY + 0.5) / P; rows = rows or 2 * round(cells * 1.1547 / 2) or 2
    a, b = M / cells, M / rows; v = y / b; u = x / a - 0.5 * v; iu, iv = np.floor(u), np.floor(v); fu, fv = u - iu, v - iv
    low = fu + fv < 1; total = 0; out = None
    for k in range(3):
        if k == 0: i, j, w = np.where(low, iu, iu + 1), np.where(low, iv, iv + 1), np.where(low, 1 - fu - fv, fu + fv - 1)
        elif k == 1: i, j, w = np.where(low, iu + 1, iu), np.where(low, iv, iv + 1), np.where(low, fu, 1 - fu)
        else: i, j, w = np.where(low, iu, iu + 1), np.where(low, iv + 1, iv), np.where(low, fv, 1 - fv)
        turns = np.floor(j / rows); jj = j - turns * rows; ii = np.mod(i + turns * (rows // 2), cells); key = ii + jj * 1009
        px, py = (i + 0.5 * j) * a, j * b
        t = hash01(key, seed) * 2 * np.pi if turn else 0.0
        c, s, h, r = _patch(id, x - px, y - py, t, key, seed, scale)
        w = (w ** 5) * np.exp((h - 0.5) * 3); total = total + w; k_ = w[..., None]
        got = [c * k_, s * k_, h * w, r * w]
        if out is None: out = got
        else: [np.add(o, q, out=o) for o, q in zip(out, got)]
        del c, s, h, r, got
    c, s, h, r = ((o / (total[..., None] if o.ndim == 3 else total)).astype(F) for o in out)
    lo, hi = gloss; return Layer(c, s * bump, h, lo + (1 - r) * (hi - lo))


def _patch(id, x, y, t, key, seed, scale):
    dim = source(id, int(P / scale))[0] * scale; ca, sa = np.cos(t), np.sin(t)
    ox, oy = hash01(key, seed + 1) * dim, hash01(key, seed + 2) * dim
    return take(id, x + ca * ox + sa * oy, y - sa * ox + ca * oy, t, scale)


def pieces(ids, cell, seed=0, turns=4, scale=1.0, along=None, bump=1.0, gloss=(0.0, 0.7)):
    """Each cell of a map of whole numbers takes its own cut of one of the surfaces, all of one brightness, 0.2. `turns` 0 is any angle, 2 keeps the grain."""
    x, y = (XX + 0.5) / P, (YY + 0.5) / P; key = cell.astype(np.int64)
    pick = (hash01(key, seed + 9) * len(ids)).astype(int); out = [np.zeros((N, N, 3), F), np.zeros((N, N, 2), F), np.zeros((N, N), F), np.zeros((N, N), F)]
    q = hash01(key, seed); t = q * 2 * np.pi if turns == 0 else np.floor(q * turns) * 2 * np.pi / turns
    for n, id in enumerate(ids):
        m = pick == n; got = take(id, x + hash01(key, seed + 1) * 53, y + hash01(key, seed + 2) * 59, t + (along[n] if along else 0), scale); k = lum(source(id, int(P / scale))[1]).mean(); got = (got[0] * (0.2 / k), *got[1:])
        for o, g in zip(out, got): o[m] = g[m]
    c, s, h, r = out; lo, hi = gloss; return Layer(c, s * bump, h, lo + (1 - r) * (hi - lo))


# Noise and patterns. Everything wraps.

LARGE = 7  # waves to a square: no spot is wider than about 60 cm, so that nothing is recognized when the square repeats


def fbm(seed, lo=2, hi=64, beta=1.0, stretch=(1, 1), size=N, smooth=False):
    """Noise from `lo` waves to the square upwards, spread evenly over 0..1. Above `hi` it fades, or ends when `smooth`."""
    rng = np.random.default_rng(seed); f = np.fft.rfft2(rng.standard_normal((size, size)))
    ky = np.fft.fftfreq(size)[:, None] * size * stretch[1]; kx = np.fft.rfftfreq(size)[None] * size * stretch[0]; k = np.hypot(kx, ky); k[0, 0] = 1e9
    fade = np.exp(-(k / hi) ** 4) if smooth else (1 + (k / hi) ** 2) ** -0.3
    v = np.fft.irfft2(f * k ** -(beta + (1.0 if smooth else 0.6)) * (1 - np.exp(-(k / (lo if smooth else max(lo, LARGE))) ** 4)) * fade, (size, size))
    return rank(v)


def rank(v):
    """The same picture with its values spread evenly over 0..1."""
    r = np.empty(v.size, F); r[np.argsort(v, axis=None)] = np.linspace(0, 1, v.size, dtype=F); return r.reshape(v.shape)


def cover(noise, share, edge=0.08): return step(1 - share - edge, 1 - share + edge, noise)
def ridges(seed, lo=3, hi=32, beta=1.0, stretch=(1, 1)): return 1 - np.abs(fbm(seed, lo, hi, beta, stretch, smooth=True) * 2 - 1)


def warp(metres, seed, lo=3, hi=24, beta=1.0):
    return (fbm(seed, lo, hi, beta, smooth=True) - 0.5) * 2 * metres, (fbm(seed + 1, lo, hi, beta, smooth=True) - 0.5) * 2 * metres


def voronoi(n, seed=0, jitter=0.85, bend=None):
    """Cells of about 8 / n metres: number of the cell, metres to its edge, and the way from its middle."""
    dx, dy = bend if bend else (0, 0); x, y = (XX + 0.5) / P + dx, (YY + 0.5) / P + dy; c = M / n; ix, iy = np.floor(x / c), np.floor(y / c)
    best = np.full((N, N), 1e9, F); bx = by = bid = 0
    def spot(i, j): key = np.mod(i, n) + np.mod(j, n) * n; return key, (i + 0.5 + (hash01(key, seed) - 0.5) * jitter) * c, (j + 0.5 + (hash01(key, seed + 1) - 0.5) * jitter) * c
    ring = [(i, j) for j in range(-2, 3) for i in range(-2, 3)]
    for i, j in ring:
        key, px, py = spot(ix + i, iy + j); d = (x - px) ** 2 + (y - py) ** 2; m = d < best
        best = np.where(m, d, best); bx, by, bid = np.where(m, px, bx), np.where(m, py, by), np.where(m, key, bid)
    edge = np.full((N, N), 1e9, F)
    for i, j in ring:
        _, px, py = spot(ix + i, iy + j); ex, ey = px - bx, py - by; l = np.hypot(ex, ey)
        d = np.where(l > 1e-4, ((bx + px) / 2 - x) * ex / np.maximum(l, 1e-4) + ((by + py) / 2 - y) * ey / np.maximum(l, 1e-4), 1e9); edge = np.minimum(edge, d)
    return bid.astype(int), edge.astype(F), ((x - bx).astype(F), (y - by).astype(F))


def grid(nx, ny, stagger=0.0, bend=None):
    """Rectangles: number, metres to the edge, and the way from the middle."""
    dx, dy = bend if bend else (0, 0); w, h = M / nx, M / ny; x, y = (XX + 0.5) / P + dx, (YY + 0.5) / P + dy; j = np.floor(y / h)
    u = x / w + np.mod(j, ny) * stagger; i = np.floor(u); fx, fy = (u - i) * w, y - j * h
    return (np.mod(i, nx) + np.mod(j, ny) * nx).astype(int), np.minimum(np.minimum(fx, w - fx), np.minimum(fy, h - fy)).astype(F), ((fx - w / 2).astype(F), (fy - h / 2).astype(F))


def cracks(seed, cells=5, width=0.012, share=0.5, bend=0.25, rough=0.03):
    """Lines 0..1 that come and go."""
    b = warp(bend, seed, 2, 10); f = warp(rough, seed + 5, 20, 160, 0.4); _, e, _ = voronoi(cells, seed, 0.95, (b[0] + f[0], b[1] + f[1]))
    w = width * (0.35 + 1.3 * fbm(seed + 9, 4, 40)) * cover(fbm(seed + 8, 2, 9, smooth=True), share, 0.12); return np.clip(1 - e / np.maximum(w, 1e-4), 0, 1) * (w > 1e-3)


# Things that lie about

@lru_cache(8)
def atlas(id, least=900):
    """The pieces of an ambientCG set: colour, slopes, height, alpha."""
    USED.add("acg/" + id); d = SRC / "acg" / id
    if not d.exists():
        z = fetch(f"https://ambientcg.com/get?file={id}_1K-JPG.zip", SRC / "acg" / f"{id}.zip"); d.mkdir(parents=True); subprocess.run(["unzip", "-qo", str(z), "-d", str(d)], check=True)
    get = lambda k: cv2.imread(str(d / f"{id}_1K-JPG_{k}.jpg")).astype(F)[..., ::-1] / 255
    c, n, a, h = lin(get("Color")), get("NormalGL") * 2 - 1, get("Opacity")[..., 0], get("Displacement")[..., 0]; z = np.maximum(n[..., 2], 0.3)
    s = np.dstack([-n[..., 0] / z, n[..., 1] / z]); _, _, box, _ = cv2.connectedComponentsWithStats((a > 0.5).astype("u1"))
    return [(c[y:y + h_, x:x + w], s[y:y + h_, x:x + w], h[y:y + h_, x:x + w], a[y:y + h_, x:x + w]) for x, y, w, h_, area in box[1:] if area > least]


def stamp(L, piece, x, y, size, turn, dark=0.45, gain=1.0, lift=0.03, squash=1.0, gloss=None, flip=False, color=None):
    """Lays one piece at metres x, y with its longest side `size` metres."""
    c, s, h, a = piece
    if flip: c, s, h, a = c[:, ::-1], s[:, ::-1] * np.array([-1, 1], F), h[:, ::-1], a[:, ::-1]
    k = size * P / max(a.shape); r = int(np.ceil(np.hypot(*a.shape) * k / 2)) + 3; d = 2 * r; ca, sa = np.cos(turn) * k, np.sin(turn) * k
    x0, y0 = int(np.floor(x * P)), int(np.floor(y * P)); q = 4 if k < 0.5 else 2
    m = np.array([[ca, -sa * squash, 0], [sa, ca * squash, 0]], F) * q; m[:, 2] = [(r + x * P - x0) * q, (r + y * P - y0) * q] - m[:, :2] @ np.array([a.shape[1] / 2, a.shape[0] / 2])
    pre = max(1, int(1 / (k * q))); put = lambda v: cv2.resize(cv2.warpAffine(cv2.blur(v, (pre, pre)) if pre > 1 else v, m, (d * q, d * q), flags=cv2.INTER_LINEAR), (d, d), interpolation=cv2.INTER_AREA)
    al = put(np.ascontiguousarray(a)); w = np.maximum(al, 1e-3)[..., None]; cc = put(np.ascontiguousarray(c * a[..., None])) / w; ss = put(np.ascontiguousarray(s * a[..., None])) / w
    ss = np.dstack([ss[..., 0] * np.cos(turn) - ss[..., 1] * np.sin(turn), ss[..., 0] * np.sin(turn) + ss[..., 1] * np.cos(turn)])
    iy, ix = np.ix_(np.arange(y0 - r, y0 + r) % N, np.arange(x0 - r, x0 + r) % N); k3 = al[..., None]
    if dark: sh = np.clip(cv2.GaussianBlur(al, (0, 0), 1.6) * 1.15 - al * 0.2, 0, 1)[..., None]; L.c[iy, ix] *= 1 - dark * sh
    if color is not None: l = lum(cc)[..., None]; cc = l / max(float((l * k3).sum() / max(k3.sum(), 1e-3)), 1e-3) * color
    L.c[iy, ix] = L.c[iy, ix] * (1 - k3) + cc * gain * k3; L.s[iy, ix] = L.s[iy, ix] * (1 - k3) + ss * k3; L.h[iy, ix] += al * lift * 10
    if gloss is not None: L.g[iy, ix] = L.g[iy, ix] * (1 - al) + gloss * al
    if hasattr(L, "a"): L.a[iy, ix] = 1 - (1 - L.a[iy, ix]) * (1 - np.maximum(al, dark * sh[..., 0] * 0.8 if dark else 0))
    return L


def strew(L, sets, count, size, seed, where=None, gain=(0.5, 1.0), color=None, **k):
    """Many pieces. `where` is a mask of how likely each place is."""
    rng = np.random.default_rng(seed); sets = (sets,) if isinstance(sets, str) else sets; all_ = [p for s in sets for p in atlas(s)] if isinstance(sets[0], str) else sets
    while count > 0:
        x, y = rng.uniform(0, M, 2)
        if where is not None and rng.random() > where[int(y * P), int(x * P)]: count -= 0.05; continue
        tone = None if color is None else hexa(color[rng.integers(len(color))]); count -= 1
        stamp(L, all_[rng.integers(len(all_))], x, y, rng.uniform(*size), rng.uniform(0, 2 * np.pi), gain=rng.uniform(*gain), flip=rng.random() < 0.5, color=tone, squash=rng.uniform(0.7, 1), **k)
    return L


def blades(L, count, colors, length, seed, where=None, layers=6, thick=1, curl=0.5, lay=None, dark=(0.45, 1.15), lift=0.05, shadow=0.35):
    """Dead grass or needles: thin strokes from dark below to light above."""
    rng = np.random.default_rng(seed); q = 2; S = N * q; pal = srgb(np.array([hexa(c) for c in colors]))
    for n in range(layers):
        img = np.zeros((S, S, 3), "u1"); al = np.zeros((S, S), "u1"); k = count // layers; tone = dark[0] + (dark[1] - dark[0]) * (n + 0.5) / layers
        p = rng.uniform(0, S, (k, 2))
        if where is not None: p = p[rng.random(k) < where[(p[:, 1] / q).astype(int) % N, (p[:, 0] / q).astype(int) % N]]
        t = rng.uniform(0, 2 * np.pi, len(p)) if lay is None else lay[0][(p[:, 1] / q).astype(int) % N, (p[:, 0] / q).astype(int) % N] + rng.normal(0, lay[1], len(p))
        l = rng.uniform(*length, len(p)) * P * q; bend = rng.normal(0, curl, len(p)); col = pal[rng.integers(len(pal), size=len(p))] * (tone * rng.uniform(0.75, 1.2, len(p)))[:, None]
        for (x, y), a, r, b, cc in zip(p, t, l, bend, np.clip(col, 0, 1) * 255):
            m = (x + np.cos(a) * r * 0.5, y + np.sin(a) * r * 0.5); e = (m[0] + np.cos(a + b) * r * 0.5, m[1] + np.sin(a + b) * r * 0.5)
            for ox in ((0,) if r < x < S - r else (0, S, -S)):
                for oy in ((0,) if r < y < S - r else (0, S, -S)):
                    pts = np.array([[(x + ox) * 8, (y + oy) * 8], [(m[0] + ox) * 8, (m[1] + oy) * 8], [(e[0] + ox) * 8, (e[1] + oy) * 8]], np.int32)
                    cv2.polylines(img, [pts], False, cc.tolist(), thick, cv2.LINE_AA, 3); cv2.polylines(al, [pts], False, 255, thick, cv2.LINE_AA, 3)
        a = _down(al.astype(F) / 255); c = _down(img.astype(F) / 255) / np.maximum(a, 0.02)[..., None]; a = np.clip(a * 1.25, 0, 1); k = a[..., None]
        L.c *= 1 - shadow * np.clip(soft(a, 1.5), 0, 1)[..., None]
        L.c = L.c * (1 - k) + lin(np.clip(c, 0, 1)) * k; L.s = L.s * (1 - k * 0.6) + slopes(a * 0.004) * 1.0; L.h += a * lift; L.g = L.g * (1 - a * 0.7)
        if hasattr(L, "a"): L.a = 1 - (1 - L.a) * (1 - a)
    return L


# Files

def even(L, mean, keep=0.45, lo=0.10, hi=0.80, sharp=0.45):
    """Holds what is wider than half a metre to a tenth of `keep` in brightness and 2% in hue, sets the mean (sRGB 0..255), and keeps the range."""
    low = soft(L.c, 0.28 * P); r = np.log(np.maximum(low, 1e-4) / low.reshape(-1, 3).mean(0)); l = lum(r)[..., None]; h = r - l; a, b = 0.1 * keep, 0.02
    L.c = L.c * np.exp(a * np.tanh(l / a) - l + b * np.tanh(h / b) - h)
    v = srgb(L.c); v = v + (v - soft(v, 1.0)) * sharp
    for _ in range(4): v = lin(np.clip(v, 0.003, 1)); v = srgb(v * (lin(mean / 255) / lum(v).mean()))
    top = hi - 0.1; v = np.where(v > top, top + (hi - top) * (1 - np.exp(-(v - top) / (hi - top))), v); v = np.where(v < lo, lo * 0.55 + v * 0.45, v)
    L.c = lin(v); return L


def webp(px, path, q, limit):
    """Writes at quality `q`, or at the size `limit` in kilobytes."""
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); tmp = ROOT / ".build/tmp/ground"; tmp.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp) as t:
        def run(*how):
            cv2.imwrite(f"{t}/a.png", (np.clip(px if px.ndim == 2 else px[..., ::-1], 0, 1) * 255 + 0.5).astype("u1")); subprocess.run(["cwebp", "-quiet", "-m", "5", "-noalpha", *how, *(["-sharp_yuv"] if px.ndim == 3 else []), f"{t}/a.png", "-o", f"{t}/a.webp"], check=True)
            return os.path.getsize(f"{t}/a.webp") / 1024
        kb = first = run("-q", str(q))
        if first > limit: kb = run("-size", str(int(limit * 1010)), "-pass", "8")
        path.write_bytes(Path(f"{t}/a.webp").read_bytes())
    return round(first), round(kb)


CACHE = ROOT / ".build/tmp/ground"


LOOSE = "dirt dirt_dry dust grass_dead grass_dry gravel mud ash soot silt algae_floor salt brine_crust snow_ash forest_floor forest_frost forest_frost_thin moss_black rubbish".split()


def reach(h, name):
    """Heights in tufts and clods of 5 cm to 1 m that lean to both ends of 0..1: where two loose grounds meet, one reaches into the other."""
    band = soft(h, 1.0) - soft(h, 24); clump = fbm(sum(map(ord, name)), 8, 60, 0.9, size=len(h)) - 0.5; v = rank(band / band.std() + clump / clump.std() * 1.5) * 2 - 1; return 0.5 + 0.5 * np.sign(v) * np.abs(v) ** 0.55


def build(name):
    """Mixes one ground and keeps its planes in `.build/tmp/ground`."""
    f, mean, keep, bump, k = ALL[name]; L = even(f(), mean, keep, **k); s = L.s * bump; k = np.sqrt(1 + (s ** 2).sum(-1)); half = lambda a: cv2.resize(a, (N // 2, N // 2), interpolation=cv2.INTER_AREA)
    n = half(-s / k[..., None]); lo, hi = np.percentile(L.h, (0.5, 99.5)); r = np.vstack([n[..., 0] * 0.5 + 0.5, n[..., 1] * 0.5 + 0.5, (reach(half(L.h), name) if name in LOOSE else half(np.clip((L.h - lo) / max(hi - lo, 1e-3), 0, 1))), half(np.clip(L.g, 0, 1))]); v = srgb(L.c)
    b8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype("u1"); CACHE.mkdir(parents=True, exist_ok=True); np.savez(CACHE / f"{name}.npz", c=b8(v), r=b8(r), **({"g": b8(srgb(half(GLOW[name].astype(F))))} if name in GLOW else {}))
    print(f"{name:14} mean {srgb(lum(L.c).mean()) * 255:.0f}, 1..99% {np.percentile(v, 1) * 255:.0f}..{np.percentile(v, 99) * 255:.0f}", flush=True)


# Mean hue of each ground in CIELAB (a: green to red, b: blue to yellow), and how far its grains spread around it.
# The photographs are all of one warm grey. Roads are cold here and earth is not, so that a road is seen on it by lamp and by sun.
HUE = dict(asphalt=(-0.5, -3.5, 1.0), asphalt_broken=(-0.5, -3.0, 1.2), concrete=(-1.0, 0.5, 1.2), concrete_wet=(-1.5, -2.5, 1.2), tiles_street=(1.0, 3.0, 1.2), gravel=(0.0, -0.5, 1.5),
           dirt=(4.0, 12.0, 1.2), dirt_dry=(4.5, 17.0, 1.2), dust=(3.0, 13.0, 1.2), mud=(4.0, 9.0, 1.2), field_furrows=(5.0, 11.0, 1.2),
           grass_dead=(0.5, 9.0, 1.3), grass_dry=(1.0, 17.0, 1.3), forest_floor=(3.5, 9.0, 1.4), moss_black=(-7.5, 3.5, 1.3), silt=(-6.0, 7.0, 1.2),
           soot=(1.5, 2.0, 1.2), ash=(3.0, 7.0, 1.2), rubbish=(1.5, 6.0, 1.7), planks=(3.0, 9.0, 1.2), epoxy_floor=(-6.0, 1.0, 1.2), raised_floor=(-0.5, -4.0, 1.2),
           salt=(0.3, 2.5, 1.0), salt_cracked=(1.5, 7.5, 1.2), brine_crust=(4.0, 6.5, 1.3), stone_paving=(0.0, 0.0, 1.0), forest_frost_thin=(0.0, 4.5, 1.3), forest_frost=(-2.5, 0.0, 1.2))


def hued(v, name):
    if name not in HUE: return v
    a, b, k = HUE[name]; q = cv2.cvtColor(v.astype(F), cv2.COLOR_RGB2LAB); m = q[..., 1:].mean((0, 1)); q[..., 1:] = (q[..., 1:] - m) * k + np.array([a, b], F)
    return np.clip(cv2.cvtColor(q, cv2.COLOR_LAB2RGB), 0, 1)


def pack(name):
    z = np.load(CACHE / f"{name}.npz"); base = ROOT / "art/ground" / name; f = lambda k: z[k].astype(F) / 255
    a = webp(hued(f("c"), name), f"{base}.webp", 84, 350); b = webp(f("r"), f"{base}.relief.webp", 86, 200); g = webp(f("g"), f"{base}.glow.webp", 84, 120) if "g" in z else ""
    print(f"{name:14} colour {a[1]} KB of {a[0]}, relief {b[1]} KB of {b[0]}{f', glow {g[1]} KB' if g else ''}", flush=True)


# The grounds

ALL = {}
GLOW = {}
def ground(mean, keep=0.45, bump=1.0, **k):
    def add(f): ALL[f.__name__] = (f, mean, keep, bump, k); return f
    return add


LEAVES = ("LeafSet012", "LeafSet024", "LeafSet029")
FADED = ("#5c5246", "#675b4a", "#4e453b", "#6f6555", "#453d36")
STRAW = ("#857b66", "#94886f", "#6c6352", "#a0947a", "#574f42", "#77725f")


def blend(a, b, seed, share=0.5, high=0.9): return mix(a, b, cover(fbm(seed, 9, 240, 0.35), share, 0.35), high)


def haze(L, seed, tone, amount=0.5, lo=8, beta=0.35):
    """Dirt without an edge."""
    n = fbm(seed, lo, 260, beta); L.tint(tone, n * n * amount); return L


def wet(L, seed, amount=1.0, reach=0.5, lo=7):
    """A film of water that thickens in the hollows until it is a mirror. No edge anywhere."""
    n = rank(fbm(seed, lo, 160, 0.5) * 0.6 + (1 - np.clip(L.h, 0, 1)) * 0.4); w = step(1 - reach, 1.0, n) * amount; full = step(1 - reach * 0.32, 1 - reach * 0.08, n) * amount
    L.c *= (1 - 0.34 * w)[..., None]; L.s *= (1 - 0.35 * w - 0.55 * full)[..., None]; L.g = np.maximum(L.g, 0.32 + 0.30 * w + 0.33 * full); return L


# Roads and yards

def asphalt_base():
    L = blend(scatter("tarred_gravel", 11, 4, bump=1.2, gloss=(0.12, 0.5)).to("#5c5955", 1.15, 0.35), scatter("worn_asphalt", 12, 5, bump=1.2, gloss=(0.12, 0.45)).to("#5e5b56", 1.0, 0.3), 14)
    return haze(blend(L, scatter("low_tide_rocks", 13, 4, bump=1.1).to("#625f5a", 1.0, 0.3), 15, 0.3), 16, "#8f8a82", 0.5)


@ground(82, bump=1.3)
def asphalt():
    L = asphalt_base(); k = cracks(17, 5, 0.014, 0.5, 0.4); wide = np.clip(soft(k, 4) * 2.2, 0, 1); L.tint("#8a857c", wide * 0.35).rise(-0.012 * k).paint("#262423", k * 0.8, 0.1); L.paint("#77716a", np.clip(wide - k, 0, 1) * fbm(24, 12, 200, 0.4) * 0.35, 0.05)
    fine = cracks(19, 18, 0.011, 0.4, 0.1); L.rise(-0.006 * fine).paint("#2a2826", fine * 0.6, 0.1); wet(L, 20, 0.5, 0.45); strew(L, stones(21), 700, (0.02, 0.05), 22, color=("#716d66", "#7f7a72", "#5a5752"), gain=(0.75, 1.1), lift=0.05); strew(L, LEAVES, 40, (0.05, 0.08), 23, color=FADED, gain=(0.6, 0.9)); return L


def rubble_bed(seed): return blend(scatter("rocks_ground_09", seed, 4, gloss=(0, 0.3)).to("#6a655d", 0.9, 0.35), scatter("rock_ground", seed + 1, 4, gloss=(0, 0.3)).to("#645f57", 1.0, 0.35), seed + 2).shade(0.5)


@ground(80, 0.8, bump=1.2)
def asphalt_broken():
    """One grey surface: long cracks that meet, a few potholes with gravel, weeds in the seams, two wide stains."""
    L = asphalt_base(); f = warp(0.030, 30, 16, 200, 0.5); b = warp(0.30, 31, 2, 14); x, y = (XX + 0.5) / P, (YY + 0.5) / P; i, e, (u, v) = voronoi(6, 32, 0.95, (f[0] + b[0], f[1] + b[1])); some = fbm(36, 3, 10, smooth=True)
    stain = sum(np.exp(-(((x - cx + M / 2) % M - M / 2) ** 2 + ((y - cy + M / 2) % M - M / 2) ** 2) / r ** 2) for cx, cy, r in ((2.1, 5.7, 1.5), (6.2, 1.9, 1.2))); L.c *= (1 - 0.10 * stain)[..., None]
    gap = 0.003 + 0.012 * step(0.3, 0.9, some) * (0.4 + 1.2 * fbm(38, 9, 60)); L.rise(u * (hash01(i, 33) - 0.5) * 0.020 + v * (hash01(i, 34) - 0.5) * 0.020, 0.4); seam = 1 - step(gap, gap + 0.014, e); L.c *= (0.84 + 0.16 * step(0, 0.05, e - gap))[..., None]
    _, e2, _ = voronoi(17, 40, 0.95, (f[0] + b[0] * 0.5, f[1] + b[1] * 0.5)); fine = (1 - step(0.002, 0.010, e2)) * step(0.62, 0.85, some); s = np.maximum(cracks(42, 11, 0.010, 0.35, 0.2), fine * 0.8)
    v_ = np.full((N, N), -9.0, F); rag = (fbm(48, 4, 60, 0.9) - 0.5) * 0.9
    for cx, cy, r in ((1.3, 2.4, 0.42), (4.9, 6.6, 0.33), (5.6, 3.7, 0.24), (7.4, 5.1, 0.17)): v_ = np.maximum(v_, 1 - np.hypot((x - cx + M / 2) % M - M / 2, ((y - cy + M / 2) % M - M / 2) * 1.25) / r + rag)
    hole = step(0.0, 0.05, v_); lip = step(-0.35, -0.02, v_) * (1 - hole); bed = scatter("gravel_floor_02", 41, 4, bump=1.3).to("#5c5954", 1.1, 0.15); bed.c *= (0.22 + 0.78 * step(0.02, 0.30, v_))[..., None]; bed.h = bed.h * 0.4 - 0.5
    L.rise(-0.010 * s).paint("#2b2826", s * 0.65); L.rise(-0.016 * seam).paint("#262422", seam * 0.85, 0.1); L.tint("#8f8a82", lip * 0.75); L.rise(-0.06 * step(-0.06, 0.08, v_)); L = mix(L, bed, hole); haze(L, 43, "#8c867d", 0.35)
    strew(L, stones(21), 520, (0.02, 0.07), 46, soft(np.clip(hole + lip * 0.3 + seam * 0.15 + 0.02, 0, 1), 3), color=("#7b7872", "#86827b", "#65625d"), gain=(0.8, 1.2), lift=0.06)
    blades(L, 60000, ("#6f7048", "#5f6440", "#857d56", "#968a62"), (0.04, 0.13), 47, np.clip(soft(seam, 2) * 1.6, 0, 1) * step(0.45, 0.8, fbm(49, 4, 16)), 5); return L


def concrete_base():
    L = blend(scatter("concrete_floor_worn_001", 50, 3, bump=1.3, gloss=(0.1, 0.55)).to("#7a7975", 1.5, 0.4), scatter("dirty_concrete", 51, 3, gloss=(0.1, 0.5)).to("#787670", 0.45, 0.35), 52, 0.55, 0.4); L = blend(L, scatter("hangar_concrete_floor", 53, 4, bump=1.2, gloss=(0.1, 0.5)).to("#76736d", 1.3, 0.3), 54, 0.4, 0.6)
    _, e, _ = grid(2, 2); e = e + (fbm(56, 20, 200, 0.4) - 0.5) * 0.016; haze(L, 55, "#8d8577", 0.55, 10); haze(L, 57, "#7f8488", 0.4, 14); L.tint("#8f897d", step(0.30, 0.0, e) * fbm(58, 8, 120, 0.4) * 0.5); L.rise(-0.02 * step(0.020, 0.008, e)).paint("#3a3631", step(0.022, 0.010, e) * 0.85, 0.15)
    k = cracks(59, 4, 0.010, 0.42, 0.4); L.tint("#8f8a80", np.clip(soft(k, 5) * 2.5, 0, 1) * 0.4).rise(-0.01 * k).paint("#35312d", k * 0.75, 0.1); pit = cover(fbm(60, 40, 260, 0.4), 0.02, 0.012); L.rise(-0.004 * pit).tint("#8a847c", pit * 0.7); return L


@ground(108)
def concrete():
    L = concrete_base(); sp = cover(fbm(63, 12, 200, 0.5), 0.03, 0.01); L = mix(L, scatter("concrete_debris", 64, 4).to("#74706a", 0.8, 0.2), sp * 0.8).rise(-0.008 * sp); haze(L, 61, "#a08a78", 0.3, 9)
    strew(L, stones(21), 520, (0.015, 0.05), 65, color=("#77736c", "#6a665f", "#858077"), lift=0.04); strew(L, LEAVES, 26, (0.05, 0.08), 66, color=FADED, gain=(0.7, 1)); return L


@ground(84, 0.9)
def concrete_wet():
    L = concrete_base(); L.g = np.maximum(L.g, 0.36 + 0.16 * fbm(70, 12, 200, 0.4)); haze(L, 71, "#7d857c", 0.5, 10); wet(L, 72, 1.0, 0.62); strew(L, LEAVES, 50, (0.05, 0.09), 73, color=FADED, gain=(0.5, 0.8), gloss=0.5); return L


@ground(100, bump=1.2)
def tiles_street():
    i, e, (u, v) = grid(14, 14, 0.5, warp(0.012, 80, 4, 40)); e = e + (fbm(81, 24, 220, 0.4) - 0.5) * 0.02; L = pieces(["concrete_floor_worn_001", "hangar_concrete_floor", "scuffed_cement"], i, 82, 4, bump=1.2, gloss=(0.1, 0.5)); m = lum(L.c)
    L.c = pick(i, 83, ("#767470", "#706e69", "#7a766e", "#6f6e6c")) * (np.clip(m / 0.2, 0.3, 2.2) ** 1.2)[..., None]; L.rise(u * (hash01(i, 84) - 0.5) * 0.035 + v * (hash01(i, 85) - 0.5) * 0.035 + (hash01(i, 86) - 0.5) * 0.010, 0.6)
    edge = step(0.006, 0.022, e); bed = blend(scatter("dirt", 88, 4), scatter("rocks_ground_09", 89, 4), 97).to("#5a5449", 1.0, 0.4); bed.h = bed.h * 0.4 - 0.35; L.rise(0.014 * edge); L.c *= (0.80 + 0.20 * step(0.0, 0.05, e))[..., None]
    br = cracks(90, 8, 0.012, 0.3, 0.2); L.rise(-0.01 * br).paint("#35312c", br * 0.75); L = mix(L, bed, 1 - edge); haze(L, 92, "#8a8172", 0.55); haze(L, 93, "#7f858a", 0.4, 12); L.paint("#50523f", fbm(94, 8, 120, 0.5) * step(0.03, 0.0, e) * 0.5, 0.1)
    wet(L, 95, 0.45, 0.42); strew(L, LEAVES, 60, (0.05, 0.09), 96, color=FADED, gain=(0.7, 1)); strew(L, stones(21), 400, (0.015, 0.05), 98, color=("#6f6b64", "#7a756d"), lift=0.05); return L


def pick(i, seed, tones): return np.array([hexa(c) for c in tones])[(hash01(i, seed) * len(tones)).astype(int)]


# Soil and fields

@ground(84, bump=1.1)
def dirt():
    L = blend(scatter("dirt", 100, 4, bump=1.5).to("#665a4c", 1.6, 0.5), scatter("brown_mud_rocks_01", 101, 5).to("#625648", 0.8, 0.35), 103); L = blend(L, scatter("dry_ground_rocks", 102, 3).to("#685b4c", 0.8, 0.3), 104, 0.35); haze(L, 105, "#8f8373", 0.5); L.rise((fbm(109, 9, 90, 0.7) - 0.5) * 0.02, 0.4)
    blades(L, 6500, STRAW, (0.03, 0.09), 106, fbm(107, 9, 60) ** 2, 4); strew(L, LEAVES, 90, (0.04, 0.08), 108, color=FADED, gain=(0.7, 1)); strew(L, stones(21), 600, (0.025, 0.085), 99, color=("#6b635a", "#766c61", "#565049"), lift=0.07); return L.shade(0.4)


@ground(104, bump=1.2)
def dirt_dry():
    L = blend(scatter("dry_ground_01", 110, 3, bump=1.3).to("#7f7361", 1.1, 0.45), scatter("dry_mud_field_001", 111, 3, bump=1.3).to("#827563", 1.3, 0.45), 112, 0.38); haze(L, 113, "#978a78", 0.45)
    blades(L, 4200, STRAW, (0.03, 0.09), 114, fbm(115, 9, 60) ** 3, 4); strew(L, stones(21), 500, (0.02, 0.07), 116, color=("#7a7063", "#8a7f70", "#665d52"), lift=0.05); return L.shade(0.4)


@ground(112, bump=1.2)
def dust():
    L = blend(scatter("sandy_gravel", 120, 4, bump=1.6).to("#857b6d", 1.8, 0.45), scatter("sand_02", 122, 4, bump=1.8).to("#83796c", 1.6, 0.45), 123); L = blend(L, scatter("ground_grey", 121, 6).to("#827a70", 0.5, 0.3), 124, 0.35); w = warp(0.18, 125, 2, 16); r = ripple((XX / P + w[0]) * 3 + (YY / P + w[1]) * 5); r = r * fbm(126, 7, 40, 0.8); L.rise(r * 0.007, 0.8); L.c *= (0.93 + 0.14 * r)[..., None]
    haze(L, 130, "#a0927f", 0.4); strew(L, stones(21), 700, (0.015, 0.06), 127, color=("#7d7468", "#8c8275", "#686055"), lift=0.05); blades(L, 900, STRAW, (0.04, 0.09), 128, fbm(129, 9, 40) ** 3, 3); return L


def ripple(q): return (np.sin(q * 2 * np.pi / M * 8) * 0.5 + 0.5) ** 0.8


def field(seed, soil, tones, count, share, length):
    """Matted grass, combed by the weather."""
    L = soil; thick = 0.25 + 0.75 * cover(fbm(seed, 9, 60, 0.8), share, 0.3); L.c *= (1 - 0.32 * thick)[..., None]; way = (fbm(seed + 2, 2, 8, smooth=True) * 3 * np.pi, 0.55); blades(L, count, tones, length, seed + 3, thick, 7, 1, 0.42, way, dark=(0.48, 1.08)); return L


@ground(88, bump=1.1)
def grass_dead():
    soil = blend(scatter("dirt", 130, 4).to("#5f574b", 1.3, 0.4), scatter("grass_path_3", 131, 6).to("#625c4f", 0.8, 0.35), 132); L = field(133, soil, ("#7c7566", "#8b8373", "#686253", "#979079", "#6a6759", "#5c564a"), 56000, 0.7, (0.05, 0.16)); strew(L, LEAVES, 60, (0.04, 0.08), 139, color=FADED, gain=(0.7, 1)); return L


@ground(108, bump=1.1)
def grass_dry():
    soil = blend(scatter("withered_grass", 140, 4).to("#7a6d56", 0.8, 0.4), scatter("dry_mud_field_001", 141, 3).to("#756952", 1.0, 0.4), 142); return field(143, soil, ("#9f8e69", "#b1a07a", "#8a7a58", "#bfb08a", "#928361", "#70634a"), 62000, 0.85, (0.06, 0.17))


@ground(84, 0.9)
def field_furrows():
    w = warp(0.05, 150, 2, 40, 0.8); y = YY / P + w[1]; ridge = (np.cos(y * 2 * np.pi) * 0.5 + 0.5) ** 0.8; L = blend(scatter("farm_soil", 151, 4, bump=1.3).to("#5f5346", 1.1, 0.4), scatter("brown_mud_02", 152, 6).to("#62574b", 0.9, 0.4), 154); L = mix(L, scatter("dry_ground_01", 153, 3).to("#6a5f52", 1.0, 0.4), step(0.45, 0.1, ridge) * 0.8, 0.4)
    clod = fbm(155, 18, 90, 0.7); L.rise(0.09 * ridge + 0.05 * (clod - 0.5) * (0.3 + ridge), 0.6); L.c *= (0.78 + 0.32 * ridge)[..., None]; blades(L, 9000, STRAW, (0.05, 0.15), 156, np.clip(step(0.6, 0.1, ridge) * fbm(157, 8, 60), 0, 1), 5, 1, 0.25, (np.zeros((N, N)), 0.8))
    blades(L, 9000, ("#8c8068", "#7a6f59", "#9c9078"), (0.04, 0.10), 159, step(0.88, 0.98, ridge) * fbm(158, 12, 60) ** 1.5, 4, 1, 0.2); return L.shade(0.3, 10)


@ground(92, bump=1.2)
def gravel():
    L = blend(scatter("gravel_floor_02", 160, 4, bump=1.1).to("#706d67", 0.9, 0.4), scatter("low_tide_rocks", 161, 4, bump=1.2).to("#6c6861", 1.1, 0.4), 163); L = blend(L, scatter("rocks_ground_09", 162, 4).to("#706b64", 0.8, 0.35), 164, 0.4); haze(L, 165, "#8f887c", 0.45)
    strew(L, stones(166), 2600, (0.03, 0.085), 167, 0.35 + 0.65 * fbm(168, 9, 60), gain=(0.75, 1.15), lift=0.08, color=("#736f69", "#7d7972", "#625e58", "#807a70", "#5f5f60")); return L.shade(0.6)


@lru_cache(4)
def stones(seed, n=24):
    """Rounded broken stones, drawn as heights."""
    rng = np.random.default_rng(seed); out = []; S = 96; y, x = np.mgrid[:S, :S].astype(F); x = (x - S / 2) / (S / 2); y = (y - S / 2) / (S / 2)
    for _ in range(n):
        h = np.full((S, S), 9.0, F)
        for a in np.sort(rng.uniform(0, 2 * np.pi, rng.integers(5, 9))): h = np.minimum(h, (rng.uniform(0.62, 0.88) - (x * np.cos(a) + y * np.sin(a))) * rng.uniform(0.8, 2.2))
        top = rng.uniform(0.25, 0.5); g = rng.uniform(-0.25, 0.25, 2); h = np.minimum(h, top + x * g[0] + y * g[1]); no = cv2.resize(rng.random((12, 12)).astype(F), (S, S), interpolation=cv2.INTER_CUBIC); h = h + (no - 0.5) * 0.08
        a = step(0.0, 0.05, h); h = cv2.GaussianBlur(np.maximum(h, 0), (0, 0), 1.5); s = np.dstack([np.gradient(h, axis=1), np.gradient(h, axis=0)]) * S / 2 * 0.8; tone = 0.35 * (0.75 + 0.5 * no) * (0.8 + 0.4 * h / max(h.max(), 0.01)); out.append((np.dstack([tone] * 3).astype(F), s.astype(F), h, a))
    return out


@ground(70, 1.0, bump=1.1)
def mud():
    L = blend(scatter("brown_mud_03", 170, 5, bump=1.0, gloss=(0.35, 0.75)).to("#51483e", 0.8, 0.4), scatter("brown_mud", 171, 6, gloss=(0.35, 0.75)).to("#4f463d", 1.0, 0.4), 173, 0.5, 0.6); L = blend(L, scatter("brown_mud_02", 172, 6, gloss=(0.3, 0.7)).to("#544a40", 0.8, 0.4), 174, 0.35, 0.6)
    lump = fbm(175, 9, 70, 0.9); L.rise((lump - 0.5) * 0.09, 0.6); L.c *= (0.86 + 0.26 * lump)[..., None]; L.h = np.clip(lump + (L.h - 0.5) * 0.2, 0, 1); wet(L, 176, 1.0, 0.55, 12); strew(L, LEAVES, 60, (0.05, 0.09), 177, color=FADED, gain=(0.5, 0.8)); return L


# Burnt ground

def ash_bed(seed):
    L = blend(scatter("ground_grey", seed, 6, bump=1.3).to("#787677", 0.8, 0.2), scatter("snow_01", seed + 1, 4, bump=1.6).to("#7c7a79", 1.4, 0.2), seed + 3); L = blend(L, scatter("rock_ground", seed + 2, 4).to("#6d6b69", 0.8, 0.2), seed + 4, 0.35); d = fbm(seed + 5, 10, 120, 0.7); L.rise((d - 0.5) * 0.03, 0.7); L.c *= (0.88 + 0.24 * d)[..., None]; return L


@ground(95, bump=1.2)
def ash():
    """Fine ash that the wind has combed, thin enough in places to show the black crust below."""
    L = ash_bed(180); haze(L, 186, "#6f6c6d", 0.5); haze(L, 187, "#a8968a", 0.35, 9); w = warp(0.30, 190, 2, 14); q = ((XX / P + w[0]) * 19 + (YY / P + w[1]) * 38) * 2 * np.pi / M
    r = 0.5 + 0.5 * np.sin(q + 0.6 * np.sin(q)); calm = step(0.15, 0.75, fbm(192, 7, 26, smooth=True)); L.rise((r - 0.5) * 0.016 * calm, 0.8); L.c *= (1 + (r - 0.55) * 0.24 * calm)[..., None]
    low = fbm(193, 8, 200, 0.55) * 0.75 + fbm(194, 40, 400, 0.2) * 0.17 + (1 - r * calm) * 0.08; crust = scatter("burned_ground_01", 195, 6, gloss=(0.1, 0.4)).to("#2e2926", 1.0, 0.15); crust.h = crust.h * 0.3 - 0.2; L = mix(L, crust, step(0.80, 0.93, low) * 0.9, 0.3)
    char(L, 188, 700, (0.012, 0.05)); strew(L, scraps(244), 150, (0.04, 0.13), 196, color=("#2f2b29", "#3b3531", "#4a3f37", "#262322"), gain=(0.8, 1.2), lift=0.03, dark=0.4, gloss=0.35); strew(L, "CardboardSet001", 46, (0.04, 0.11), 197, color=("#8d8273", "#7a6d5e", "#5b4c40"), gain=(0.8, 1.0), lift=0.02, dark=0.35)
    blades(L, 900, ("#3a3532", "#453e39", "#5a5048"), (0.03, 0.12), 189, None, 2, shadow=0.2); return L.shade(0.3)


def char(L, seed, count, size=(0.03, 0.11)):
    return strew(L, stones(seed), count, size, seed + 1, cover(fbm(seed + 2, 4, 24), 0.5, 0.2), gain=(0.8, 1.1), color=("#2c2a2b", "#343131", "#262627", "#403c39"), lift=0.05, gloss=0.35)


@ground(64, 0.8, bump=1.4)
def ash_ember():
    f = warp(0.05, 200, 14, 160, 0.6); b = warp(0.16, 201, 2, 14); i, e, (u, v) = voronoi(17, 202, 0.95, (f[0] + b[0], f[1] + b[1])); L = blend(scatter("burned_ground_01", 203, 6).to("#494544", 0.9, 0.2), scatter("dark_rock_02", 204, 4, bump=0.8).to("#4a4745", 1.1, 0.25), 205, 0.5, 0.6); L = blend(L, ash_bed(206).to("#625950", 1.0, 0.2), 212, 0.42, 0.6)
    hot = step(0.50, 1.0, fbm(213, 4, 16, smooth=True)); w = 0.003 + 0.016 * hot * (0.3 + fbm(214, 12, 90)); L.rise(0.05 * step(0, 0.09, e - w) + u * (hash01(i, 215) - 0.5) * 0.10 + v * (hash01(i, 216) - 0.5) * 0.10, 0.8); L.c *= (0.70 + 0.30 * step(-0.005, 0.06, e - w))[..., None]; L.paint("#1d1917", step(0.012, -0.004, e - w) * 0.8, 0.1)
    core = step(0.008, -0.014, e - w) * hot; near = step(0.10, 0.0, e - w) * hot; flick = 0.12 + 0.95 * fbm(217, 14, 160, 0.6) ** 1.6; spark = cover(fbm(218, 90, 300, 0.1), 0.006, 0.004) * hot; L.paint("#7a2f14", core * 0.8, 0.05); L.tint("#8a7068", near * 0.5); char(L, 219, 420, (0.015, 0.08))
    k = np.clip(core * flick, 0, 1.2)[..., None]; GLOW["ash_ember"] = np.clip(k, 0, 1) * hexa("#ff6410") + np.clip(k - 0.7, 0, 1) * 1.2 * hexa("#ffc060") + (soft(core, 6) * 0.35 * flick)[..., None] * hexa("#e03a0c") + (spark * 0.8)[..., None] * hexa("#ff9a3c"); return L


@ground(50, 0.7, bump=1.3, hi=0.6, lo=0.05)
def soot():
    L = blend(scatter("burned_ground_01", 220, 6, gloss=(0.1, 0.5)).to("#2e2c2d", 0.8, 0.12), scatter("dark_rock_02", 221, 4, gloss=(0.15, 0.6)).to("#2c2b2d", 1.0, 0.15), 222, 0.45, 0.6); L = blend(L, scatter("rock_ground", 223, 4).to("#302e2f", 0.9, 0.15), 224, 0.4); L.rise((fbm(225, 10, 90, 0.7) - 0.5) * 0.04, 0.6); L.paint("#5c5857", fbm(226, 12, 160, 0.5) ** 4 * 0.5)
    char(L, 227, 900, (0.02, 0.09)); wet(L, 230, 0.5, 0.45); L.paint("#665b51", cover(fbm(231, 9, 300, 0.45) * 0.8 + (1 - np.clip(L.h, 0, 1)) * 0.2, 0.30, 0.22) * (0.25 + 0.5 * fbm(232, 60, 400, 0.1)), 0.05); return L.shade(0.4)


@ground(84, bump=1.1)
def rubbish():
    L = blend(scatter("dirt", 240, 4).to("#4b453d", 1.3, 0.4), scatter("burned_ground_01", 241, 6).to("#48423d", 0.8, 0.3), 242); L.rise((fbm(243, 8, 40, 0.9) - 0.5) * 0.12, 0.6); bed = ROOT / ".build/tmp/ground/bed.npz"
    if bed.exists(): z = np.load(bed); top = Layer(z["c"], z["s"], z["h"], z["a"] * 0 + 0.3); top.h = top.h * 4 + 0.5; L = mix(L, top, z["a"]); L.c *= (1 - 0.5 * np.clip(soft(z["a"].astype(F), 3) - z["a"], 0, 1))[..., None]
    else: strew(L, scraps(244), 1500, (0.1, 0.4), 245, color=("#6f6c66", "#7f7c75", "#5f676b", "#6f5f50", "#5f4a42", "#4f584f", "#87806f"), gain=(0.7, 1.1), lift=0.07, dark=0.55, gloss=0.3)
    strew(L, scraps(244), 1500, (0.03, 0.10), 246, color=("#6f6c66", "#7f7c75", "#5f676b", "#6b5a4c", "#5f4a42", "#87806f"), gain=(0.7, 1.1), lift=0.03, dark=0.4); strew(L, "CardboardSet001", 130, (0.06, 0.2), 250, gain=(0.35, 0.6), lift=0.03, dark=0.5); strew(L, stones(264), 500, (0.02, 0.07), 265, color=("#6a6864", "#6f5c50", "#55524e"))
    haze(L, 266, "#6f665a", 0.8, 9); return L.shade(0.5)


@lru_cache(2)
def scraps(seed, n=70):
    """Flattened waste: crumpled sheets, torn plastic, tins, bottles, rags, sticks."""
    rng = np.random.default_rng(seed); out = []; S = 128; y, x = np.mgrid[:S, :S].astype(F); x = (x - S / 2) / (S / 2); y = (y - S / 2) / (S / 2)
    def noise(k): return cv2.resize(rng.random((k, k)).astype(F), (S, S), interpolation=cv2.INTER_CUBIC) - 0.5
    for i in range(n):
        kind = i % 7; tone = np.full((S, S), 0.4, F); h = np.zeros((S, S), F)
        if kind in (0, 1, 2):
            r = np.hypot(x * rng.uniform(1, 1.7), y); a = np.arctan2(y, x); edge = 0.72 + 0.18 * np.sin(a * rng.integers(2, 5) + rng.uniform(0, 6)) + noise(9) * 0.35; al = step(0.03, -0.03, r - edge)
            for _ in range(14): t = rng.uniform(0, np.pi); h += np.abs(((x * np.cos(t) + y * np.sin(t)) * rng.uniform(1.5, 4) + rng.random() + noise(5) * 0.4) % 1 - 0.5) * 0.10
            tone += (h - h.mean()) * 1.1
        elif kind == 3:
            w, l = rng.uniform(0.45, 0.6), 0.95; al = step(0.03, 0, np.abs(x) - l) * step(0.03, 0, np.abs(y) - w); h = np.sqrt(np.clip(1 - (y / w) ** 2, 0, 1)) * 0.35 + noise(4) * 0.12; tone = 0.4 + 0.25 * (np.abs(np.abs(x) - 0.6) < 0.05) + 0.3 * noise(6) - 0.12 * (np.abs(x) > 0.88)
        elif kind == 4:
            neck = np.where(x > 0.45, 0.13, 0.32 - 0.19 * step(0.2, 0.45, x)); al = step(0.03, 0, np.abs(x) - 0.93) * step(0.03, 0, np.abs(y) - neck); h = np.sqrt(np.clip(1 - (y / neck) ** 2, 0, 1)) * 0.25 + noise(8) * 0.03; tone = 0.28 + 0.5 * step(0.06, 0, np.abs(y + neck * 0.4)) * (x < 0.8) + 0.2 * noise(5)
        elif kind == 5:
            b = noise(4) * 0.5; w = 0.10 + 0.05 * noise(6); al = step(0.03, 0, np.abs(y + b * 0.4) - w) * step(0.03, 0, np.abs(x) - 0.95); h = np.sqrt(np.clip(1 - ((y + b * 0.4) / 0.13) ** 2, 0, 1)) * 0.14; tone = 0.4 + noise(20) * 0.4
        else:
            u = np.floor(x * 9 + noise(4) * 2) % 2; al = step(0.04, -0.02, np.maximum(np.abs(x) / 0.9, np.abs(y) / 0.6) + noise(8) * 0.4 - 0.95); h = noise(7) * 0.2 + noise(16) * 0.08; tone = 0.4 + 0.10 * u * (rng.random() < 0.5) + noise(7) * 0.5
        h = cv2.GaussianBlur(h, (0, 0), 1.2); s = np.dstack([np.gradient(h, axis=1), np.gradient(h, axis=0)]) * S / 2; tone = np.clip(tone, 0.06, 1) * (0.75 + 0.25 * cv2.GaussianBlur(al.astype(F), (0, 0), 5)); out.append((np.dstack([tone] * 3).astype(F), s.astype(F), h, al.astype(F)))
    return out


# Drowned ground

@ground(78, 0.9)
def silt():
    L = blend(scatter("damp_beach_sand", 270, 4, bump=1.8, gloss=(0.35, 0.75)).to("#54564a", 1.6, 0.4), scatter("brown_mud", 271, 6, gloss=(0.35, 0.75)).to("#505246", 0.8, 0.3), 272, 0.45, 0.5); w = warp(0.30, 273, 2, 18); r = ripple((XX / P + w[0]) * 3 - (YY / P + w[1]) * 2); r = r * (0.35 + 0.65 * fbm(274, 7, 30, 0.9)); L.rise(r * 0.014, 1.0); L.c *= (0.88 + 0.22 * r)[..., None]
    haze(L, 275, "#66785a", 0.6); L.h = np.clip(0.25 + r * 0.6 + (L.h - 0.5) * 0.1, 0, 1); wet(L, 276, 0.95, 0.7, 9); strew(L, LEAVES, 110, (0.04, 0.09), 278, color=("#403e33", "#4a4a3a", "#37372f"), gain=(0.7, 1.0)); strew(L, stones(21), 260, (0.015, 0.05), 279, color=("#6c6b60", "#57584e", "#7d7a6e"), lift=0.03); return L


@ground(76, 0.8, bump=1.2)
def algae_floor():
    L = blend(scatter("mossy_rock", 280, 3, bump=1.0, gloss=(0.35, 0.8)).to("#4b5640", 0.6, 0.4), scatter("concrete_moss", 281, 3, bump=2.0, gloss=(0.4, 0.85)).to("#4d5a3e", 2.0, 0.4), 282, 0.6, 0.5); L = blend(L, scatter("brown_mud", 288, 6, gloss=(0.4, 0.8)).to("#4c5243", 0.9, 0.3), 284, 0.35, 0.6); q = fbm(283, 24, 260, 0.5); L.rise((q - 0.5) * 0.02, 0.6); L.c *= (0.8 + 0.4 * q)[..., None]
    way = (fbm(285, 2, 7, smooth=True) * 2 * np.pi, 0.35); blades(L, 26000, ("#3c4a31", "#46573a", "#55663f", "#333f2b"), (0.08, 0.28), 286, fbm(289, 8, 60) ** 1.4, 5, 1, 0.5, way, dark=(0.6, 1.1), shadow=0.2); L.g = np.maximum(L.g, 0.45); wet(L, 287, 1.0, 0.55, 9); return L


# Laid floors

@ground(84, bump=1.2)
def planks():
    rng = np.random.default_rng(300); rows = 34; h = M / rows; y = (YY + 0.5) / P; j = np.floor(y / h).astype(int); x = (XX + 0.5) / P; cell = np.zeros((N, N)); end = np.full((N, N), 9.0, F)
    for r in range(rows):
        cut = (rng.uniform(0, M) + np.cumsum(rng.dirichlet(np.ones(3) * 9) * M)) % M; m = j == r; d = (x[..., None] - cut) % M; cell[m] = (r * 5 + d.argmin(-1))[m]; near = np.minimum(d.min(-1), (M - d).min(-1)); end[m] = near[m]
    cell = cell.astype(int); fy = y - j * h; wide = (hash01(cell, 301) - 0.3) * 0.010; e = np.minimum(np.minimum(fy, h - fy) - 0.004 - np.maximum(wide, 0), end - 0.004) + (fbm(302, 20, 200, 0.4, (0.3, 1)) - 0.5) * 0.008; L = pieces(["old_planks_02", "weathered_planks", "wood_planks_grey", "old_planks_02"], cell, 303, 2, along=(np.pi / 2,) * 4, bump=0.8, gloss=(0.15, 0.6)); m = lum(L.c)
    hue = 1 + (L.c / np.maximum(m, 1e-3)[..., None] - 1) * 0.2; L.c = pick(cell, 304, ("#69645b", "#625e56", "#706a62", "#67635d", "#6a6054", "#5f5c57", "#736c62")) * hue * (np.clip(m / 0.2, 0.25, 2.5) ** 1.1)[..., None]; grain = fbm(305, 12, 300, 0.4, (0.06, 1)); L.rise((grain - 0.5) * 0.003).c *= (0.74 + 0.52 * grain)[..., None]
    L.rise((fy - h / 2) * (hash01(cell, 306) - 0.5) * 0.06 + (hash01(cell, 307) - 0.5) * 0.010 - 0.006 * ((fy - h / 2) / h * 2) ** 2, 0.8); board = step(-0.002, 0.010, e); L.rise(0.025 * board, 1.0); L.c *= (0.76 + 0.24 * step(0, 0.03, e))[..., None]; L.paint("#191918", (1 - board) * 0.92, 0.25, 0.8)
    nail = np.minimum(np.hypot((x % 1.0) - 0.47, fy - h * 0.22), np.hypot((x % 1.0) - 0.53, fy - h * 0.78)); L.tint("#8a7260", step(0.05, 0.01, nail) * 0.4); L.paint("#2f2925", step(0.011, 0.006, nail) * 0.85, 0.4)
    haze(L, 309, "#7f8578", 0.5); L.h = np.clip(L.h, 0, 1); wet(L, 310, 0.6, 0.5); return L


def checker(x, y):
    """The raised lozenges of a tread plate."""
    k = 8.0; u, v = (x + y) * k / 2, (x - y) * k / 2; i = (np.floor(u) + np.floor(v)) % 2; fu, fv = u % 1 - 0.5, v % 1 - 0.5; a, b = np.where(i > 0, fu, fv), np.where(i > 0, fv, fu); return step(1.0, 0.75, np.hypot(a / 0.40, b / 0.13))


@ground(78, 0.7)
def steel_grate():
    x, y = (XX + 0.5) / P, (YY + 0.5) / P; i, e, _ = grid(4, 8, 0.5); tri = lambda q, n: np.abs((q * n / M) % 1 - 0.5) * M / n; a = step(0.036, 0.029, tri(y, 64)); b = step(0.027, 0.020, tri(x, 24)); rim = step(0.05, 0.043, e); plate = hash01(i, 320) < 0.16; solid = np.where(plate, 1.0, np.maximum(np.maximum(a, b), rim))
    L = blend(scatter("rusty_metal_04", 321, 4, gloss=(0.25, 0.7)).to("#665d57", 0.5, 0.45), scatter("metal_plate_02", 322, 4, gloss=(0.3, 0.75)).to("#635f5c", 1.0, 0.3), 323, 0.5, 0.2); L.s *= 0.5; L.rise(0.012 * a + 0.006 * b * (1 - a) + 0.014 * rim, 1.0); L.c *= (0.74 + 0.36 * np.maximum(a, rim))[..., None]; chk = checker(x, y); L.rise(np.where(plate, chk * 0.004 + 0.01, 0), 1.0); L.c *= np.where(plate, 0.82 + 0.30 * chk, 1.0)[..., None]
    low = scatter("concrete_floor_worn_001", 324, 3).to("#2c2e2f", 0.8, 0.3); low.h = low.h * 0 - 1.2; low.s *= 0.2; low.g = low.g * 0 + 0.3; L = mix(low, L, solid); m = lum(L.c); L.c *= np.where(plate, m[~plate].mean() / m[plate].mean() * 1.05, 1.0)[..., None]; L.paint("#191a1b", step(0.012, 0.004, e) * 0.9, 0.2); haze(L, 325, "#94735c", 0.6); haze(L, 326, "#858079", 0.4, 12); return L


def epoxy_base():
    a = scatter("painted_concrete_02", 330, 2, bump=0.6).to("#7b8385", 1.4, 0.3); a.g = 0.60 + 0.12 * fbm(332, 9, 90) - 0.10 * fbm(333, 30, 260, 0.3); w = scatter("concrete_floor_worn_001", 331, 3, gloss=(0.05, 0.4)).to("#75756f", 1.2, 0.3); a.h = a.h * 0.2 + 0.5; w.h = w.h * 0.2 + 0.3
    _, e, _ = grid(2, 2); rub = cover(fbm(335, 24, 260, 0.35), 0.045, 0.012) * step(0.3, 0.8, fbm(336, 7, 40)); L = mix(a, w, rub * 0.85); L.rise(-0.003 * rub); L.rise(-0.012 * step(0.014, 0.004, e)).paint("#3c3f3f", step(0.018, 0.006, e) * 0.85, 0.2)
    sc = scratches(337, 700, (0.05, 0.6)); L.c *= (1 + 0.14 * sc)[..., None]; L.g -= 0.22 * sc; ty = arcs(338, 14, 0.14) * 0.5; L.tint("#767776", ty * 0.6); L.g -= 0.15 * ty; haze(L, 339, "#9a9588", 0.4, 10); L.tint("#8f918d", step(0.3, 0, e) * fbm(340, 9, 90, 0.4) * 0.35); return L


def scratches(seed, count, length=(0.1, 0.9)):
    rng = np.random.default_rng(seed); a = np.zeros((N, N), "u1")
    for _ in range(count):
        x, y = rng.uniform(0, N, 2); t = rng.uniform(0, 2 * np.pi); l = rng.uniform(*length) * P; b = rng.normal(0, 0.2)
        for ox in (0, N, -N):
            for oy in (0, N, -N): cv2.polylines(a, [np.array([[(x + ox) * 8, (y + oy) * 8], [(x + ox + np.cos(t) * l / 2) * 8, (y + oy + np.sin(t) * l / 2) * 8], [(x + ox + np.cos(t + b) * l) * 8, (y + oy + np.sin(t + b) * l) * 8]], np.int32)], False, int(rng.integers(60, 255)), 1, cv2.LINE_AA, 3)
    return a.astype(F) / 255


def arcs(seed, count, width):
    """Pairs of rubber marks that curve."""
    rng = np.random.default_rng(seed); out = np.zeros((N, N), F)
    for _ in range(count):
        x, y = rng.uniform(0, N, 2); r = rng.uniform(1.5, 6) * P; t0 = rng.uniform(0, 360); d = rng.uniform(15, 50); a = np.zeros((3 * N, 3 * N), "u1")
        for g in (0, 1.0): cv2.ellipse(a, (int((x + N) * 8), int((y + N) * 8)), (int((r + g * P) * 8), int((r + g * P) * 8)), 0, t0, t0 + d, 255, int(width * P), cv2.LINE_AA, 3)
        out = np.maximum(out, a.astype(F).reshape(3, N, 3, N).max((0, 2)) / 255 * rng.uniform(0.3, 0.9))
    return out * (0.35 + 0.65 * fbm(seed + 1, 20, 300, 0.2)) * step(0.05, 0.5, fbm(seed + 2, 3, 20))


@ground(106)
def epoxy_floor(): return strew(epoxy_base(), stones(21), 260, (0.01, 0.03), 341, color=("#6f6f6a", "#8a8980"), lift=0.02)


@ground(138, bump=1.3)
def epoxy_frost():
    L = epoxy_base(); f = fbm(350, 7, 200, 0.45); fern = ridges(351, 12, 120, 0.65) ** 2; needle = np.maximum(ridges(355, 24, 260, 0.5, (0.35, 1.7)), ridges(356, 24, 260, 0.5, (1.7, 0.35))) ** 5; fine = fbm(352, 60, 300, 0.2); thick = step(0.0, 1.5, f * 0.75 + fern * 0.5)
    L.paint("#a0abb2", np.clip(thick * (0.55 + 0.35 * fine) + needle * 0.35, 0, 0.92), 0.38, 0.2); snow = scatter("asphalt_snow", 353, 4, bump=0.9).to("#a9b2b8", 0.7, 0.2); snow.g *= 0.5; L = mix(L, snow, step(0.6, 1.7, f + fern * 0.4) * 0.8); L.rise(0.006 * thick + 0.004 * needle * (1 - thick)); ice = step(0.55, 0.95, 1 - f); L.g = np.maximum(L.g, ice * 0.85); L.s *= (1 - 0.6 * ice)[..., None]; return L


@ground(96, bump=1.2)
def stone_paving():
    f = warp(0.025, 360, 10, 120, 0.6); b = warp(0.12, 361, 2, 10); i, e, (u, v) = voronoi(14, 362, 0.75, (f[0] + b[0], f[1] + b[1])); L = pieces(["marble_cliff_05", "dark_rock_02", "scuffed_cement", "hangar_concrete_floor"], i, 363, 0, scale=0.7, bump=0.7, gloss=(0.1, 0.5)); m = lum(L.c); L.c = pick(i, 364, ("#72706c", "#6d6b69", "#78746e", "#696766", "#746f68", "#6c6e6f")) * (np.clip(m / 0.2, 0.3, 2.2) ** 0.7)[..., None]
    L.rise(u * (hash01(i, 365) - 0.5) * 0.05 + v * (hash01(i, 366) - 0.5) * 0.05 + (hash01(i, 367) - 0.5) * 0.015, 0.6); w = 0.010 + 0.016 * fbm(368, 8, 60); edge = step(w, w + 0.028, e); L.rise(0.03 * edge, 1.0); L.c *= (0.76 + 0.24 * step(0, 0.07, e - w))[..., None]; bed = blend(scatter("dirt", 369, 4).to("#4f4a43", 1.3, 0.3), ash_bed(370).to("#5c5a57", 1.0, 0.2), 376); bed.h = bed.h * 0.4 - 0.3; L = mix(L, bed, 1 - edge)
    k = cracks(377, 8, 0.011, 0.45, 0.2); L.rise(-0.012 * k).paint("#35322e", k * 0.75, 0.1); q = fbm(378, 24, 260, 0.35); L.rise((q - 0.5) * 0.006); L.c *= (0.88 + 0.24 * q)[..., None]; haze(L, 379, "#8b8a78", 0.5); blades(L, 1800, STRAW, (0.03, 0.09), 380, (1 - edge) * fbm(381, 8, 40), 3); strew(L, stones(21), 380, (0.015, 0.05), 382, color=("#6f6d69", "#7b7873"), lift=0.04); return L


@ground(80, 0.7)
def raised_floor():
    i, e, (u, v) = grid(13, 13); x, y = (XX + 0.5) / P, (YY + 0.5) / P; L = pieces(["painted_concrete_02", "scuffed_cement", "concrete_floor_worn_001"], i, 390, 4, bump=0.3, gloss=(0.35, 0.7)); m = lum(L.c); spk = fbm(391, 80, 400, 0.05); L.c = pick(i, 392, ("#54585b", "#515558", "#575b5d", "#4f5357")) * (np.clip(m / 0.2, 0.4, 2) ** 0.7 * (0.76 + 0.48 * spk))[..., None]; L.g = 0.50 + 0.14 * hash01(i, 393) - 0.1 * spk
    q = hash01(i, 394); vent = q < 0.17; k = 13 * 14 / M; hole = step(0.34, 0.24, np.hypot((x * k) % 1 - 0.5, (y * k) % 1 - 0.5)) * vent * (np.abs(u) < 0.25) * (np.abs(v) < 0.25); L.c *= (1 + 0.16 * vent)[..., None]; L.rise(-0.01 * hole).paint("#16181a", hole * 0.9, 0.1); L.rise(u * (hash01(i, 395) - 0.5) * 0.010 + v * (hash01(i, 396) - 0.5) * 0.010 + (hash01(i, 397) - 0.5) * 0.003, 0.6)
    L.paint("#2e3033", step(0.024, 0.018, e) * step(0.005, 0.009, e) * 0.75, 0.45); L.rise(-0.014 * step(0.009, 0.003, e)).paint("#151618", step(0.010, 0.004, e) * 0.92, 0.1); sc = scratches(398, 420, (0.05, 0.5)); L.c *= (1 + 0.28 * sc)[..., None]; L.g -= 0.2 * sc; haze(L, 399, "#94908a", 0.45, 10); d = fbm(400, 9, 160, 0.4) ** 3; L.paint("#6a6866", d * 0.4, 0.2); return L


def ropes(L, seed, count, tones, width=(0.018, 0.05), bundle=(1, 6), wander=0.5, axis=None):
    """Cables that run across the square and come back on the other side."""
    rng = np.random.default_rng(seed); q = np.arange(0, 1.0001, 1 / 260)
    for n in range(count):
        along = axis if axis is not None else rng.integers(2); way = rng.choice([-1, 0, 0, 0, 1]); base = rng.uniform(0, M); w = np.zeros_like(q)
        for k in range(1, 6): w += np.sin(2 * np.pi * (k * q + rng.random())) * wander * rng.normal(0, 1) / k ** 1.3 * 0.6
        many = int(rng.integers(*bundle)); r = rng.uniform(*width); tone = hexa(tones[rng.integers(len(tones))])
        for b in range(many):
            t = q * M; o = base + w + way * q * M + (b - many / 2) * r * 2.1 + np.sin(2 * np.pi * (q * rng.integers(1, 5) + rng.random())) * r * 1.5; rad = r * rng.uniform(0.8, 1.1); img = np.zeros((N, N), "u1"); far = 2 * P * rad
            pts = np.stack([t, o] if along == 0 else [o, t], -1) * P; lift = np.zeros((N, N), F)
            for ox in range(-2 * N, 2 * N + 1, N):
                for oy in range(-2 * N, 2 * N + 1, N):
                    s = pts + (ox, oy)
                    if s[:, 0].max() < -20 or s[:, 0].min() > N + 20 or s[:, 1].max() < -20 or s[:, 1].min() > N + 20: continue
                    cv2.polylines(img, [np.int32(np.round(s * 8))], False, 255, max(1, int(round(2 * rad * P))), cv2.LINE_AA, 3)
            a = img.astype(F) / 255; d = cv2.distanceTransform((np.pad(img, 12, "wrap") > 100).astype("u1"), cv2.DIST_L2, 5)[12:-12, 12:-12] / P; dome = np.sqrt(np.clip(1 - (1 - np.clip(d / rad, 0, 1)) ** 2, 0, 1)); sh = np.clip(soft(np.roll(a, (2, 1), (0, 1)), 2.2) * 1.2, 0, 1); L.c *= (1 - 0.6 * sh)[..., None]
            c = tone * rng.uniform(0.7, 1.2); k = a[..., None]; L.c = L.c * (1 - k) + c * (0.55 + 0.6 * dome)[..., None] * k; L.s = L.s * (1 - k) + slopes(soft(dome, 0.8) * rad) * k; L.h += a * rad * 12; L.g = L.g * (1 - a) + 0.45 * a
    return L


@ground(62, 0.7)
def cables_floor():
    L = raised_floor(); L.c *= 0.8; tones = ("#36393c", "#303235", "#3b3e41", "#424447", "#443938", "#393f45", "#4a4947", "#323437")
    ropes(L, 410, 13, tones, (0.02, 0.045), (2, 7)); L.paint("#5b5856", fbm(411, 9, 120, 0.4) ** 3 * 0.35, 0.2); ropes(L, 412, 15, tones, (0.016, 0.05), (1, 6), 0.8); ropes(L, 413, 9, tones, (0.02, 0.04), (1, 3), 1.2); L.paint("#646160", fbm(414, 9, 160, 0.4) ** 4 * 0.4, 0.15); return L


@ground(68, 0.55, bump=1.3)
def carpet_rot():
    i, e, _ = grid(16, 16); L = pieces(["dirty_carpet"], i, 420, 4, bump=1.2, gloss=(0.0, 0.2)); m = lum(L.c); L.c = pick(i, 422, ("#4b4245", "#483f43", "#4e4447", "#474247")) * (np.clip(m / 0.2, 0.3, 2.4) ** 0.8 * np.where(hash01(i, 421) < 0.5, 1.05, 0.95))[..., None]
    L.rise(np.where(hash01(i, 423) < 0.12, 0.015 * step(0.10, 0.0, e), 0) - 0.004 * step(0.008, 0.002, e), 1.0); L.paint("#272325", step(0.009, 0.003, e) * 0.65); f = fbm(425, 8, 160, 0.5); gone = cover(f * 0.85 + hash01(i, 426) * 0.15, 0.045, 0.012); sub = scatter("concrete_floor_worn_001", 427, 3).to("#5d5953", 1.2, 0.3); sub.h = sub.h * 0.2 - 0.2; L = mix(L, sub, gone)
    r = fbm(429, 8, 200, 0.5); L.tint("#75634f", step(0.3, 1.0, r) * 0.7); L.g = np.maximum(L.g, step(0.5, 1.0, r) * 0.45); L.paint("#737a6d", step(0.75, 1.0, r) * fbm(431, 30, 300, 0.3) ** 2 * 0.55, 0.05); L.paint("#3f4438", step(0.75, 1.0, fbm(432, 9, 200, 0.4)) * 0.4); strew(L, scraps(244), 30, (0.04, 0.10), 433, color=("#77746e", "#67635c", "#55504c"), gain=(0.7, 1.0), lift=0.02); return L


# Pale ground

@ground(186, 0.35, bump=0.9, hi=0.93)
def salt():
    L = blend(scatter("snow_02", 440, 3, bump=1.8, gloss=(0.15, 0.5)).to("#c9c5be", 0.7, 0.15), scatter("stadium_limestone_gravel_floor", 441, 4, bump=1.1, gloss=(0.1, 0.45)).to("#c6c1b9", 1.0, 0.15), 442, 0.45, 0.4); d = fbm(443, 10, 160, 0.6); L.rise((d - 0.5) * 0.03, 0.8); L.c *= (0.92 + 0.14 * d)[..., None]
    k = cracks(446, 10, 0.011, 0.42, 0.12); L.rise(-0.008 * k).paint("#9a938a", k * 0.5); haze(L, 444, "#d6c8bb", 0.5); haze(L, 445, "#bcc6cc", 0.45, 10); gr = cover(fbm(447, 90, 400, 0.1), 0.02, 0.01); L.g = np.maximum(L.g, gr * 0.9); L.c *= (1 + 0.2 * gr)[..., None]; return crumbs(L, 448, 1100)


def crumbs(L, seed, count, size=(0.012, 0.045)): return strew(L, stones(seed), count, size, seed + 1, 0.3 + 0.7 * fbm(seed + 2, 9, 60), gain=(0.95, 1.12), color=("#c9c6c0", "#c3beb6", "#d0cdc8"), lift=0.03, dark=0.22)


@ground(174, 0.6, bump=1.2, hi=0.92)
def salt_cracked():
    f = warp(0.04, 460, 14, 160, 0.5); b = warp(0.10, 461, 2, 10); i, e, _ = voronoi(9, 462, 0.7, (f[0] + b[0], f[1] + b[1])); _, e2, _ = voronoi(30, 463, 0.9, (f[0] + b[0], f[1] + b[1])); L = blend(scatter("snow_02", 464, 3, bump=1.4, gloss=(0.15, 0.5)).to("#b9b4ad", 0.8, 0.15), scatter("mud_cracked_dry_riverbed_002", 465, 4, bump=1.0).to("#b5aea5", 0.8, 0.2), 466); L.c *= (0.97 + 0.06 * hash01(i, 467))[..., None]
    n = fbm(468, 20, 240, 0.4); w = 0.025 + 0.035 * fbm(469, 8, 60); lip = step(w, 0.0, e) * (0.5 + 0.8 * n); L.rise(0.05 * lip, 0.9); L.paint("#d3d0cb", np.clip(lip, 0, 0.85), 0.2); L.tint("#b3a99f", step(0.0, 0.12, e - w) * step(0.30, 0.12, e - w) * 0.35); slit = step(0.010, 0.002, e) * step(0.25, 0.6, n); L.rise(-0.02 * slit).paint("#6f6862", slit * 0.75, 0.1)
    fine = step(0.009, 0.002, e2) * step(0.35, 0.8, fbm(471, 8, 60)) * (1 - np.clip(lip, 0, 1)); L.rise(-0.006 * fine).paint("#918980", fine * 0.6); return crumbs(L, 472, 900)


@ground(142, 0.9, bump=1.1, hi=0.9)
def brine_crust():
    L = blend(scatter("snow_03", 481, 4, bump=0.8, gloss=(0.1, 0.4)).to("#b3aea6", 0.35, 0.15), scatter("snow_02", 482, 3, bump=1.5).to("#aea9a2", 0.8, 0.15), 483, 0.5, 0.5); d = fbm(484, 14, 200, 0.5); L.rise((d - 0.5) * 0.04, 0.8); f = fbm(480, 8, 120, 0.6) * 0.8 + (1 - np.clip(d, 0, 1)) * 0.2; lv = step(0.42, 0.80, f); haze(L, 485, "#b59d92", 0.6)
    L.tint("#a89a90", step(0, 0.5, lv) * 0.4); w = step(0.45, 0.95, lv); L.paint("#7b8583", w * 0.75, 0.95, 0.96); L.tint("#a88880", w * fbm(488, 7, 30) * 0.5); rim = step(0.30, 0.0, np.abs(lv - 0.38)) * (0.3 + 0.8 * fbm(486, 24, 260, 0.35)); L.rise(0.02 * rim, 0.8); L.paint("#c6c2bb", np.clip(rim, 0, 1) * 0.65, 0.2)
    fl = cover(fbm(487, 40, 260, 0.35), 0.12, 0.05) * w; L.rise(0.008 * fl).paint("#bcb8b1", fl * 0.7, 0.25); return crumbs(L, 489, 500)


@ground(150, 0.45, bump=0.8, hi=0.88)
def snow_ash():
    L = blend(scatter("snow_01", 490, 4, bump=1.6, gloss=(0.05, 0.4)).to("#a4a5a8", 1.3, 0.2), scatter("snow_02", 491, 4, bump=1.6, gloss=(0.05, 0.4)).to("#a7a8aa", 1.2, 0.2), 492); d = fbm(493, 7, 60, 1.0); L.rise((d - 0.5) * 0.06, 0.8); L.c *= (0.94 + 0.12 * d)[..., None]
    g = scatter("rock_ground", 494, 4).to("#7a7876", 0.9, 0.2); g.h = g.h * 0.5 - 0.1; L = mix(L, g, cover(fbm(495, 14, 200, 0.45) * 0.75 + (1 - d) * 0.25, 0.07, 0.05) * 0.85, 0.4); haze(L, 496, "#8f8c8a", 0.6); L.paint("#5c5a59", cover(fbm(497, 90, 400, 0.1), 0.03, 0.012) * 0.5); strew(L, stones(498), 420, (0.015, 0.06), 499, color=("#7a7876", "#6a6867")); return L


@ground(90, bump=1.2)
def rock_ridge():
    L = blend(scatter("dark_rock_02", 510, 3, scale=1.3).to("#666462", 1.0, 0.2), scatter("rock_face_04", 511, 3, scale=1.2, bump=0.8).to("#69655f", 0.6, 0.25), 513, 0.5, 0.8); L = blend(L, scatter("lichen_rock", 512, 4, bump=0.9).to("#676664", 0.5, 0.25), 514, 0.35, 0.6); q = fbm(515, 6, 60, 0.9, (0.7, 1.4)) * 5; led = (np.floor(q) + step(0.6, 1.0, q % 1)) / 5
    L.rise(led * 0.12 + (fbm(516, 12, 160, 0.6) - 0.5) * 0.04, 0.8); L.c *= (1 - 0.18 * step(0.6, 0.85, q % 1))[..., None]; k = cracks(517, 8, 0.016, 0.55, 0.2); L.rise(-0.03 * k).paint("#33312f", k * 0.75, 0.1); bed = rubble_bed(518).to("#6a6660", 0.9, 0.3); bed.h = bed.h * 0.5; L = mix(L, bed, step(0.6, 1.0, fbm(528, 9, 160, 0.45)) * 0.9, 0.4)
    i, e, (u, v) = voronoi(12, 532, 1.0, warp(0.22, 533, 3, 40)); a = hash01(i, 534) * 2 * np.pi; L.rise((u * np.cos(a) + v * np.sin(a)) * 0.30 - 0.02 * step(0.03, 0, e), 0.7); L.c *= (1 - 0.25 * step(0.035, 0, e) * fbm(535, 8, 90))[..., None]
    haze(L, 529, "#8c8c78", 0.5); strew(L, stones(530), 700, (0.02, 0.10), 531, color=("#6b6a68", "#605f5d", "#75726c")); return L.shade(0.4)


# The forest

def soil_dark(seed):
    L = blend(scatter("mud_forest", seed, 4, bump=1.4).to("#443e37", 0.7, 0.3), scatter("farm_soil", seed + 1, 4).to("#423b35", 1.1, 0.3), seed + 2); L.rise((fbm(seed + 3, 9, 90, 0.8) - 0.5) * 0.06, 0.6); return L


def bare_earth(): return step(0.42, 0.95, fbm(555, 1, 5, 1.4, smooth=True) + (fbm(556, 6, 90, 0.6) - 0.5) * 0.3)


@ground(72, 1.6, bump=1.2)
def forest_floor():
    L = blend(soil_dark(540), scatter("forest_leaves_03", 544, 4, bump=1.1).to("#4b443b", 0.7, 0.25), 545, 0.55, 0.6); bare = bare_earth(); L = mix(L, soil_dark(557).to("#4f463c", 0.9, 0.3), bare * 0.9, 0.3); ropes(L, 546, 5, ("#3d352d", "#464036"), (0.015, 0.04), (1, 3), 1.6); L.paint("#443e37", fbm(554, 9, 200, 0.4) * 0.6, 0.15)
    strew(L, LEAVES, 4200, (0.05, 0.11), 547, (0.35 + 0.65 * fbm(548, 8, 60)) * (1 - 0.92 * bare), color=("#50463a", "#5a4e3e", "#453d34", "#63584a", "#3f3933", "#544538"), gain=(0.65, 1.1), lift=0.02, dark=0.4); blades(L, 2600, ("#3a3029", "#54493d", "#61564a", "#2f2925"), (0.08, 0.4), 549, 1 - 0.6 * bare, 3, 2, 0.3, shadow=0.45); blades(L, 5000, ("#61553f", "#544a3c"), (0.04, 0.09), 550, fbm(551, 8, 40) ** 2, 3)
    haze(L, 552, "#7d8a6d", 0.6); L.paint("#7fb0aa", cover(fbm(553, 90, 400, 0.1), 0.004, 0.003) * 0.7, 0.9); return L.shade(0.4)


def rime(seed, base, edge, sticks):
    """`forest_floor` under hoarfrost: `base` everywhere, `edge` on the rims of the leaves, `sticks` along the same sticks and needles."""
    L = forest_floor(); d = L.h - soft(L.h, 3); d = d / d.std(); grain = fbm(seed, 120, 500, 0.0); wide = fbm(seed + 1, 7, 90, 0.6); l = lum(L.c); keep = np.clip(l / soft(l, 12), 0.4, 1.9) ** 0.7
    a = base * (0.55 + 0.45 * wide) * (0.35 + 1.0 * grain) + edge * step(0.3, 2.0, d + (grain - 0.5) * 1.2) * (0.4 + 0.6 * wide)
    L.paint(hexa("#95a4a2") * (keep * (0.8 + 0.3 * grain))[..., None], np.clip(a, 0, 0.9), 0.35, 0.1); S = L.copy()
    blades(S, 2600, ("#a4b1af", "#93a19f", "#adb9b6", "#8a9896"), (0.08, 0.4), 549, 1 - 0.6 * bare_earth(), 3, 1, 0.3, dark=(0.85, 1.1), shadow=0.25); blades(S, 5000, ("#9aa8a6", "#8a9997"), (0.04, 0.09), 550, fbm(551, 8, 40) ** 2, 3, dark=(0.8, 1.1), shadow=0.15)
    return mix(L, S, np.clip(sticks * (0.45 + 0.9 * grain), 0, 1)).shade(0.3)


@ground(89, 1.3, bump=1.2)
def forest_frost_thin(): return rime(580, 0.06, 0.55, 0.75)


@ground(111, 1.1, bump=1.3)
def forest_frost(): return rime(584, 0.62, 0.40, 1.0)


@ground(56, bump=0.8, lo=0.09)
def moss_black():
    L = blend(scatter("concrete_moss", 560, 3, bump=2.4).to("#333c38", 2.0, 0.25), scatter("mossy_rock", 561, 3, bump=1.2).to("#353d3a", 0.6, 0.2), 562, 0.4, 0.6); h = fbm(563, 18, 90, 0.8, smooth=True); q = fbm(564, 50, 300, 0.3); L.rise((h - 0.5) * 0.06 + (q - 0.5) * 0.014, 0.8); L.c *= (0.62 + 0.46 * h + 0.34 * q)[..., None]
    s = soil_dark(565).to("#38342f", 1.0, 0.2); s.h = s.h * 0.5 - 0.2; L = mix(L, s, step(0.6, 1.0, fbm(570, 10, 160, 0.45)) * (1 - h) * 1.4, 0.4); blades(L, 9000, ("#3a4642", "#2e3836", "#46534c"), (0.02, 0.06), 571, h ** 2, 3); strew(L, LEAVES, 80, (0.04, 0.08), 573, color=("#37322f", "#443e39"), gain=(0.7, 1.1)); L.paint("#6fa8a4", cover(fbm(574, 90, 400, 0.1), 0.006, 0.004) * 0.6, 0.9); return L.shade(0.5)


@ground(70, 0.8, bump=1.2, lo=0.09)
def glass_ground():
    L = blend(soil_dark(580), scatter("dark_rock_02", 584, 4).to("#403f40", 1.0, 0.2), 585); f = warp(0.03, 586, 10, 80, 0.7); b = warp(0.12, 587, 2, 8); i, e, (u, v) = voronoi(38, 588, 1.0, b); _, e2, _ = voronoi(14, 589, 0.95, (b[0] + f[0], b[1] + f[1])); t = hash01(i, 591) * 2 * np.pi; tilt = (u * np.cos(t) + v * np.sin(t)) * (0.15 + 0.55 * hash01(i, 592))
    G = Layer(pick(i, 590, ("#336468", "#3a7272", "#2e575e", "#44697a", "#48506e", "#2b514a")) * (0.65 + 1.5 * np.clip(tilt * 6 + 0.45, 0, 1))[..., None], np.zeros((N, N, 2)), 0.6 + 0 * u, 0.86 + 0 * u); G.rise(tilt * 0.8 + 0.02 * hash01(i, 593), 0.8); G.c *= (0.8 + 0.4 * fbm(594, 20, 200, 0.4, (1, 0.25)))[..., None]; rim = step(0.009, 0.002, e); G.paint("#74aeaa", rim * 0.6, 0.8); G.s *= (1 - 0.7 * rim)[..., None]
    m = cover(fbm(595, 8, 40, 0.7) * 0.72 + hash01(i, 596) * 0.28, 0.17, 0.012); edge = np.clip(soft(m, 5) * 2 * (1 - m), 0, 1); L.tint("#6f8f90", edge * 0.6); L = mix(L, G, m); vein = step(0.012, 0.002, e2) * step(0.45, 1.0, fbm(597, 7, 60, 0.7)) * (1 - m); L.paint("#3f8583", vein * 0.8, 0.85); L.rise(0.008 * vein); sh = cover(fbm(598, 70, 300, 0.2), 0.015, 0.008); L.paint("#6aa8a3", sh * (1 - m) * 0.7, 0.9)
    pulse = 0.15 + 0.85 * fbm(599, 8, 60) ** 1.5; body = m * (0.03 + 0.16 * step(0.03, 0.0, e) + 0.42 * rim) * pulse; GLOW["glass_ground"] = np.clip((body + vein * 0.70 * pulse + soft(vein * pulse, 4) * 0.20 + soft(m * pulse, 9) * 0.07 + sh * (1 - m) * 0.45)[..., None], 0, 1) * hexa("#2fd6c4"); return L


# Looking

def read(name):
    z = np.load(CACHE / f"{name}.npz"); r = z["r"].astype(F) / 255; p = [cv2.resize(r[k * 512:k * 512 + 512], (N, N), interpolation=cv2.INTER_LINEAR) for k in range(4)]
    return lin(z["c"].astype(F) / 255), p[0] * 2 - 1, p[1] * 2 - 1, p[2], p[3], lin(cv2.resize(z["g"].astype(F) / 255, (N, N))) if "g" in z else None


def iso(name, W, H, zoom=1.0, at=(0.0, 0.0), night=False):
    """The square repeated, in the game's projection, with a low warm light from the left and a cold sky."""
    if zoom < 0.6: half = lambda a: None if a is None else cv2.resize(a, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    else: half = lambda a: a
    planes = [half(a) for a in read(name)]; return np.vstack([_strip(planes, W, H, top, min(80, H - top), zoom, at, night) for top in range(0, H, 80)])


def _strip(planes, W, H, top, rows, zoom, at, night):
    c, nx, ny, h, g, glow = planes; q = 2; sy, sx = np.mgrid[top * q:(top + rows) * q, :W * q].astype(F); sx = (sx / q - W / 2) / zoom; sy = (sy / q - H / 2) / zoom; x, y = (sx / 160 + sy / 80 + at[0]) * P, (sy / 80 - sx / 160 + at[1]) * P
    less = N / c.shape[0]; get = lambda a: wrap_map(a, x / less, y / less, cv2.INTER_LINEAR); c, nx, ny, g = get(c), get(nx), get(ny), get(g); nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0.02, 1))
    k = np.array([-0.45, 0.62, 0.5]); k /= np.linalg.norm(k); d = np.clip(nx * k[0] + ny * k[1] + nz * k[2], 0, 1); eye = np.array([0.612, 0.612, 0.5]); hv = (k + eye) / np.linalg.norm(k + eye); s = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0, 1); p = np.exp2(1.5 + g * 8.5); spec = s ** p * (p + 8) / 25 * (0.04 + 0.1 * g * g)
    sky, sun = (np.array([0.05, 0.065, 0.09]), np.array([0.9, 0.62, 0.36])) if night else (np.array([0.45, 0.5, 0.56]), np.array([1.5, 1.35, 1.1])); fall = np.exp(-(sx ** 2 + (2 * sy) ** 2) / (2 * 520 ** 2)) if night else 1.0
    out = c * (sky * (0.6 + 0.4 * nz)[..., None] + sun * (d * fall)[..., None]) + sun * (spec * fall * 1.5)[..., None] + np.array([0.3, 0.36, 0.42]) * (g ** 4 * (0.10 if night else 0.35))[..., None]
    if glow is not None: out = out + get(glow) * 1.6
    return cv2.resize(srgb(out).astype(F), (W, rows), interpolation=cv2.INTER_AREA)


def save(px, path): path.parent.mkdir(parents=True, exist_ok=True); cv2.imwrite(str(path), (np.clip(px, 0, 1) * 255 + 0.5).astype("u1")[..., ::-1]); print(path)


def look(name):
    """Above: 3 x 2 squares as wide as a screen, side light. Below: the size of the game, by day and in lamp light."""
    save(np.vstack([iso(name, 1600, 640, 0.42), np.hstack([iso(name, 800, 520, 1.0), iso(name, 800, 520, 1.0, (3, 5), True)])]), ROOT / f".build/look/ground_{name}.png")


def label(px, text):
    out = np.ascontiguousarray((np.clip(px, 0, 1) * 255).astype("u1")); at = (6, out.shape[0] - 8)
    for tone, w in (((0, 0, 0), 3), ((255, 255, 255), 1)): cv2.putText(out, text, at, 0, 0.5, tone, w, cv2.LINE_AA)
    return out.astype(F) / 255


def wall(names, night=False, out="ground_wall"):
    tiles = [label(iso(n, 380, 240, 0.8, (2, 2), night), n) for n in names]; tiles += [np.zeros((240, 380, 3), F)] * (-len(tiles) % 5)
    save(np.vstack([np.hstack(tiles[k:k + 5]) for k in range(0, len(tiles), 5)]), ROOT / f".build/look/{out}.png")


def main():
    a = sys.argv[1:]; what = a.pop(0) if a[:1] and a[0] in ("look", "wall", "pack", "try") else "all"; made = [n for n in a or ALL if (CACHE / f"{n}.npz").exists()]; bad = 0
    if what == "wall": wall(made); wall(made, True, "ground_wall_night"); return
    if what in ("look", "pack"): [globals()[what](n) for n in made]; return
    for n in a or ALL:
        try: build(n)
        except Exception: traceback.print_exc(limit=-3); bad = 1; continue
        source.cache_clear(); (look if what == "try" else pack)(n)
    used = CACHE / "used.txt"; used.write_text("\n".join(sorted(USED | set(used.read_text().split() if used.exists() else []))) + "\n"); sys.exit(bad)


if __name__ == "__main__": main()

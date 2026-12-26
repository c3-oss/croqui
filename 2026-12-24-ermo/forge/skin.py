#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy", "scipy", "pillow", "skia-python"]
# ///
"""The interface skin: pressed, painted and chipped in numbers. `forge/skin.py [names]` writes art/ui/skin.webp and skin.json."""
import io, json, math, os, shutil, subprocess, sys, tempfile, urllib.request, zipfile
from pathlib import Path

import numpy as np
import skia
from PIL import Image
from scipy import ndimage as nd
from scipy.special import erf

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".build/sources/icons"
CWEBP = shutil.which("cwebp") or "/opt/homebrew/bin/cwebp"
S = 2       # working pixels per written pixel
P = 768     # period of every surface, in written pixels
KEY = np.array([-0.46, -0.62, 0.64]); KEY /= np.linalg.norm(KEY)


def srgb(v): v = np.clip(v, 0, 1); return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
def linear(v): v = np.asarray(v, "f4"); return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
def hexa(c): return linear([int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]).astype("f4")
def step(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * t


def get(url, path):
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "asset-fetcher/1.0"})).read())
    return path


def font(name, size, **axes):
    folder = {"BigShouldersStencil": "bigshouldersstencil/BigShouldersStencil%5Bopsz,wght%5D", "BarlowCondensed-SemiBold": "barlowcondensed/BarlowCondensed-SemiBold",
              "BarlowCondensed-Medium": "barlowcondensed/BarlowCondensed-Medium", "ReenieBeanie": "reeniebeanie/ReenieBeanie", "CoveredByYourGrace": "coveredbyyourgrace/CoveredByYourGrace"}[name]
    face = skia.Typeface.MakeFromFile(str(get(f"https://raw.githubusercontent.com/google/fonts/main/ofl/{folder}.ttf", CACHE / f"fonts/{name}.ttf")))
    if axes:
        at = skia.FontArguments.VariationPosition.Coordinates([skia.FontArguments.VariationPosition.Coordinate(int.from_bytes(k.encode(), "big"), v) for k, v in axes.items()])
        args = skia.FontArguments(); args.setVariationDesignPosition(skia.FontArguments.VariationPosition(at)); face = face.makeClone(args)
    f = skia.Font(face, size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f


def grime(name):
    """A photographed surface from ambientCG as grey, P written pixels wide and seamless."""
    path = CACHE / f"acg/{name}/{name}_1K-JPG_Opacity.jpg"
    if not path.exists():
        z = get(f"https://ambientcg.com/get?file={name}_1K-JPG.zip", CACHE / f"acg/{name}.zip"); zipfile.ZipFile(z).extractall(CACHE / f"acg/{name}")
    v = np.asarray(Image.open(path).convert("L").resize((P * S, P * S), Image.LANCZOS), "f4") / 255
    return v


def fog(seed, low, high, slope=1.0):
    """Seamless noise between two wavelengths (written pixels), spread evenly over 0..1."""
    n = P * S; rnd = np.random.default_rng(seed); f = np.fft.rfft2(rnd.standard_normal((n, n)))
    k = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]) * S; k[0, 0] = 1
    band = (k > 1 / high) * np.exp(-(k * low) ** 2) / k ** slope; band[0, 0] = 0
    v = np.fft.irfft2(f * band, (n, n)); return ((erf(v / v.std() / 1.4142) + 1) / 2).astype("f4")


def nicks(n=230, seed=11):
    """Short straight scratches, most of them along two directions, seamless."""
    rnd = np.random.default_rng(seed); size = P * S; surf = skia.Surface(size, size); c = surf.getCanvas(); c.clear(0)
    for _ in range(n):
        x, y = rnd.uniform(0, size, 2); a = rnd.choice([-0.35, 1.1, 2.6]) + rnd.normal(0, 0.28); long = min(rnd.exponential(46) + 10, 300) * S / 2; k = rnd.uniform(0.15, 1) ** 1.6
        ex, ey = math.cos(a) * long, math.sin(a) * long; bend = rnd.normal(0, 0.05) * long; path = skia.Path(); path.moveTo(0, 0); path.quadTo(ex / 2 - ey / long * bend, ey / 2 + ex / long * bend, ex, ey)
        q = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=rnd.uniform(0.7, 1.7)); shade = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(ex, ey)], [skia.Color(255, 255, 255, int(255 * k)), skia.Color(255, 255, 255, int(110 * k)), skia.Color(255, 255, 255, 0)]); q.setShader(shade)
        for ox in (-size, 0, size):
            for oy in (-size, 0, size): c.save(); c.translate(x + ox, y + oy); c.drawPath(path, q); c.restore()
    return surf.makeImageSnapshot().toarray()[..., 3].astype("f4") / 255


_made = {}
def noise(name):
    if name not in _made:
        _made[name] = {"cloud": lambda: fog(1, 30, 400, 1.6), "blot": lambda: fog(2, 3, 90, 1.5), "chip": lambda: fog(3, 1.2, 36, 1.25), "speck": lambda: fog(4, 0.5, 3, 0),
                       "grain": lambda: fog(5, 0.35, 1.6, 0), "hammer": lambda: fog(6, 2.6, 7, 0), "scratch": nicks,
                       "brush": lambda: grime("Scratches004"), "smudge": lambda: grime("SurfaceImperfections003"), "pits": lambda: grime("SurfaceImperfections013")}[name]()
    return _made[name]


def press(draw, w, h, s=S):
    """What `draw(canvas, paint)` paints, as a mask 0..1."""
    surf = skia.Surface(int(w * s), int(h * s)); c = surf.getCanvas(); c.clear(0); c.scale(s, s)
    draw(c, skia.Paint(AntiAlias=True, Color=0xFFFFFFFF)); return surf.makeImageSnapshot().toarray()[..., 3].astype("f4") / 255


def distance(mask):
    """Signed distance to the edge of a mask in written pixels, positive inside."""
    on = mask > 0.5; return (nd.distance_transform_edt(on) - nd.distance_transform_edt(~on)).astype("f4") / S + (mask - 0.5) * (np.abs(mask - 0.5) < 0.499) / S


class Plate:
    """A thing seen from the front: height, colour, metal, roughness, own light, alpha."""

    def __init__(p, w, h, at=(0, 0)):
        p.w, p.h = w, h; p.Y, p.X = np.mgrid[0:h * S, 0:w * S].astype("f4"); p.X = (p.X + 0.5) / S; p.Y = (p.Y + 0.5) / S
        shape = p.X.shape; p.z = np.zeros(shape, "f4"); p.met = np.zeros(shape, "f4"); p.rough = np.full(shape, 0.6, "f4"); p.a = np.zeros(shape, "f4")
        p.col = np.zeros((*shape, 3), "f4"); p.glow = np.zeros((*shape, 3), "f4"); p.at = at

    def tex(p, name, dx=0, dy=0, flip=False):
        t = noise(name); t = t.T if flip else t; n = P * S
        iy = (np.arange(p.h * S) + int((p.at[1] + dy) * S)) % n; ix = (np.arange(p.w * S) + int((p.at[0] + dx) * S)) % n; return t[iy][:, ix]

    # shapes: signed distance in written pixels, positive inside
    def box(p, x0, y0, x1, y1, r=0.0, cut=0.0):
        qx = np.abs(p.X - (x0 + x1) / 2) - (x1 - x0) / 2; qy = np.abs(p.Y - (y0 + y1) / 2) - (y1 - y0) / 2
        if cut: return -np.maximum(np.maximum(qx, qy), (qx + qy + cut) * 0.70711)
        qx, qy = qx + r, qy + r; return r - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)
    def disc(p, x, y, r): return r - np.hypot(p.X - x, p.Y - y)
    def shape(p, draw): return distance(press(draw, p.w, p.h))

    def lay(p, d, color, metal=0.0, rough=0.5, alpha=1.0, soft=0.0):
        """Covers where d > 0. `color` may be a picture."""
        m = (np.clip(d * S + 0.5, 0, 1) if not soft else step(d, -soft, soft)) * alpha; color = hexa(color) if isinstance(color, str) else color
        p.col += (color - p.col) * m[..., None]; p.met += (metal - p.met) * m; p.rough += (rough - p.rough) * m; return m

    def rise(p, d, height, width=2.0, round=True):
        """Raises (or sinks) what lies inside by `height`, with a bevel `width` wide."""
        t = np.clip(d / width, 0, 1); p.z += height * (np.sqrt(1 - (1 - t) ** 2) if round else t); return p
    def solid(p, d): p.a = np.maximum(p.a, np.clip(d * S + 0.5, 0, 1)); return p

    def enamel(p, d, color, vary=0.14, rough=0.42, hammer=0.0):
        base = hexa(color); v = 1 + vary * 2 * (p.tex("cloud") - 0.5) + vary * (p.tex("blot") - 0.5)
        m = p.lay(d, base * v[..., None], 0.0, rough); p.rough += m * 0.25 * (p.tex("smudge") - 0.3)
        if hammer: p.z += m * hammer * p.tex("hammer")
        p.z += m * (0.022 * p.tex("grain") + 0.035 * p.tex("blot")); return m

    def steel(p, d, color="#8f918d", rough=0.34, along="x", dirt=0.5):
        b = p.tex("brush", flip=along == "y"); v = 0.78 + 0.5 * b + 0.25 * (p.tex("blot") - 0.5) - dirt * 0.5 * step(p.tex("cloud") + p.tex("blot") * 0.6, 0.7, 1.4)
        m = p.lay(d, hexa(color) * v[..., None], 1.0, rough); p.z += m * 0.10 * b; return m

    def rubber(p, d): m = p.lay(d, hexa("#1b1c1b") * (0.8 + 0.5 * p.tex("blot"))[..., None], 0.0, 0.72); p.z += m * 0.05 * p.tex("grain"); return m

    def chips(p, d, amount=0.5, edge=1.0, reach=3.0, primer="#552a1b", rust=0.6, dx=0, dy=0):
        """Paint lost at raised edges and here and there: a rim of primer, bare steel, rust in the middle."""
        z = p.z; e = np.clip((z - nd.gaussian_filter(z, reach * S)) / 1.6, 0, 1); n = p.tex("chip", dx, dy); worn = p.tex("cloud", dy, dx)
        v = n * 0.75 + e * 0.55 * edge + (worn - 0.5) * 0.35; t = 1.12 - 0.42 * amount
        inside = np.clip(d * S + 0.5, 0, 1); rim = step(v, t - 0.035, t - 0.022) * inside; bare = step(v, t, t + 0.012) * inside; deep = step(v, t + 0.10, t + 0.2) * inside * rust
        p.col += (hexa(primer) - p.col) * rim[..., None]; p.rough += (0.7 - p.rough) * rim
        metal = hexa("#8a8a84") * (0.65 + 0.7 * p.tex("brush", 40, 90))[..., None]
        p.col += (metal - p.col) * bare[..., None]; p.met += (1 - p.met) * bare; p.rough += (0.36 - p.rough) * bare
        ox = mix(hexa("#3a1a0d"), hexa("#7d3d1a"), p.tex("blot", 77, 13)[..., None]); p.col += (ox - p.col) * deep[..., None]; p.met *= 1 - deep; p.rough += (0.85 - p.rough) * deep
        p.z -= 0.55 * rim + 0.35 * bare; return bare

    def scratch(p, d, k=0.5, dx=0, dy=0, light=1.0):
        m = p.tex("scratch", dx, dy) * np.clip(d * S, 0, 1) * k; p.col += (hexa("#9b9c94") * light - p.col) * (m * 0.55)[..., None]; p.z -= m * 0.35; return p

    def dirt(p, k=0.6, color="#15110c"):
        """Dirt collects low and next to walls."""
        low = np.clip((nd.gaussian_filter(p.z, 4 * S) - p.z) / 3.0, 0, 1) + 0.35 * np.clip((nd.gaussian_filter(p.z, 12 * S) - p.z) / 5, 0, 1)
        m = np.clip(low * (0.5 + 0.9 * p.tex("blot", 31, 7)) + 0.22 * step(p.tex("smudge", 3, 5), 0.25, 0.7), 0, 1) * k
        p.col += (hexa(color) - p.col) * m[..., None]; p.met *= 1 - m; p.rough += (0.8 - p.rough) * m; return p

    def screw(p, x, y, r=8, turn=20.0, slot="line", sunk=True):
        d = p.disc(x, y, r); near = np.hypot(p.X - x, p.Y - y)
        if sunk: p.z -= 1.4 * step(p.disc(x, y, r + 3), 0, 2.5)
        m = p.lay(d, hexa("#8c8b84") * (0.7 + 0.5 * p.tex("blot", x * 3, y * 5))[..., None], 1.0, 0.33); p.z += np.sqrt(np.clip(1 - (near / r) ** 2, 0, 1)) * r * 0.42 + 0.6 * m
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); u = (p.X - x) * c + (p.Y - y) * s; v = -(p.X - x) * s + (p.Y - y) * c
        g = np.minimum(r * 0.17 - np.abs(v), r * 0.82 - np.abs(u))
        if slot == "cross": g = np.maximum(g, np.minimum(r * 0.17 - np.abs(u), r * 0.82 - np.abs(v))); g = np.minimum(g, r * 0.62 - near)
        if slot == "hex": a = np.arctan2(v, u); g = r * 0.5 - near * np.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6)
        k = np.clip(g + 0.6, 0, 1) * m; p.z -= k * r * 0.4; p.col *= (1 - 0.75 * k)[..., None]
        ring = step(near, r + 5, r) * (1 - m); p.col += (hexa("#2a1408") - p.col) * (ring * 0.55 * p.tex("chip", x, y))[..., None]
        ox = step(p.tex("chip", x * 7, y * 3), 0.62, 0.8) * m * 0.7; p.col += (hexa("#5a2c14") - p.col) * ox[..., None]; p.met *= 1 - ox; return p

    def bolt(p, x, y, r=9, turn=0.0):
        """A hexagonal head on a washer."""
        near = np.hypot(p.X - x, p.Y - y); w = p.disc(x, y, r * 1.4); m = p.lay(w, "#6f6e69", 1.0, 0.4); p.rise(w, 1.2, 1.5)
        a = np.arctan2(p.Y - y, p.X - x) - math.radians(turn); h = r - near * np.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6)
        p.lay(h, hexa("#85847d") * (0.7 + 0.5 * p.tex("blot", x * 3, y * 5))[..., None], 1.0, 0.36); p.rise(h, 4.2, 2.0)
        ox = step(p.tex("chip", x * 7, y * 3), 0.5, 0.72) * np.clip(w, 0, 1); p.col += (hexa("#5a2c14") - p.col) * (ox * 0.7)[..., None]; p.met *= 1 - ox * 0.8; return p

    def ink(p, mask, color, k=0.9, worn=0.5):
        """Stencil paint or printed marks."""
        m = mask * (1 - worn * step(p.tex("chip", 200, 100), 0.62, 0.72)) * (0.82 + 0.18 * p.tex("speck")) * k
        p.col += ((hexa(color) if isinstance(color, str) else color) - p.col) * m[..., None]; p.met *= 1 - m; p.rough += (0.55 - p.rough) * m; return p

    def engrave(p, mask, depth=1.4, fill="#0d0d0c", k=0.8): p.z -= mask * depth; p.col += (hexa(fill) - p.col) * (mask * k)[..., None]; p.met *= 1 - mask * k; return p

    def light(p, key=1.0, ambient=1.0, warm=0.0, shadow=1.0, spec=1.0, grain=0.012):
        z = p.z * S; gy, gx = np.gradient(z); n = np.stack([-gx, -gy, np.ones_like(z)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        occ = sum(np.clip(nd.gaussian_filter(p.z, s * S) - p.z, 0, None) / s * k for s, k in ((1.5, 0.55), (4, 0.7), (11, 0.7))); ao = np.exp(-occ)
        sh = np.zeros_like(z)
        for i in range(1, 15):
            t = i * 0.9; dx, dy = KEY[0] * t, KEY[1] * t; sh = np.maximum(sh, nd.shift(p.z, (-dy * S, -dx * S), order=1, mode="nearest") - p.z - t * KEY[2] * 0.95)
        lit = 1 - shadow * 0.8 * nd.gaussian_filter(step(sh, 0, 1.6), 0.7 * S)
        kc = np.array([1.0, 0.95, 0.86]) * (1 + warm * np.array([0.35, 0.05, -0.25])); ac = np.array([0.80, 0.93, 1.0])
        d = np.clip(n @ KEY, 0, None) * lit * key
        fill = np.clip(n @ np.array([0.5, 0.55, 0.67]), 0, None) * 0.16 + (0.5 - 0.5 * n[..., 1]) * 0.20 + 0.16
        r = 2 * n * n[..., 2:3]; r[..., 2] -= 1; rough = np.clip(p.rough, 0.08, 1)
        half = (KEY + np.array([0, 0, 1])); half /= np.linalg.norm(half); power = 2 / rough ** 4 + 1
        hot = np.clip(n @ half, 0, 1) ** power * (power + 2) / 9 * lit * key
        env = 0.10 + 0.95 * step(-r[..., 1] * 0.8 - r[..., 0] * 0.45, 0.1 - rough * 0.5, 0.75 + rough * 0.4) + 0.14 * step(r[..., 1], 0.3, 0.95)
        diffuse = p.col * (1 - p.met[..., None]) * (d[..., None] * kc * 0.86 + (fill * ao * ambient)[..., None] * ac)
        f0 = 0.04 + 0.05 * (1 - rough); gloss = (hot * f0 * 1.6 + env * f0 * (1 - rough) * 0.9 * ao)[..., None] * (1 - p.met[..., None]) * spec
        metal = p.col * p.met[..., None] * ((0.42 * d + env * 1.0 * ao * (0.45 + 0.55 * lit))[..., None] * kc + np.minimum(hot, 4)[..., None] * 0.30 * kc * spec + 0.10 * ao[..., None] * ac)
        out = diffuse + gloss * kc + metal + p.glow; out = out * (1 + (p.tex("grain", 9, 9) - 0.5) * grain * 3)[..., None]
        return out

    def shot(p, **k):
        """The lit picture as straight sRGB with alpha, at written size."""
        c = p.light(**k); a = p.a[..., None]; c = np.concatenate([c * a, a], -1)
        c = c.reshape(p.h, S, p.w, S, 4).mean((1, 3)); rgb = c[..., :3] / np.maximum(c[..., 3:], 1e-4); rgb = srgb(rgb / (1 + 0.25 * rgb))
        sharp = rgb + (rgb - nd.gaussian_filter(rgb, (0.8, 0.8, 0))) * 0.35; return np.dstack([np.clip(sharp, 0, 1), c[..., 3]]).astype("f4")


# ---------------------------------------------------------------- the parts

SKIN, SLICES, INNER, HOT, WELLS = {}, {}, {}, {}, {}
FRAME, PLATE, DARK, KNOB = "#343c39", "#272d2c", "#1a1e1e", "#454d49"


def part(slices=None, inner=None):
    def keep(fn): SKIN[fn.__name__] = (fn, slices, inner); return fn
    return keep


def glyph(d): return lambda c, q: c.drawPath(skia.ParsePath.FromSVGString(d) if hasattr(skia, "ParsePath") else skia.Path(), q)


def strokes(lines, w, cap="round"):
    """Draws polylines of width w."""
    def draw(c, q):
        q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(w); q.setStrokeCap(getattr(skia.Paint, f"k{cap.title()}_Cap")); q.setStrokeJoin(skia.Paint.kRound_Join if cap == "round" else skia.Paint.kMiter_Join)
        for l in lines:
            path = skia.Path(); path.moveTo(*l[0]); [path.lineTo(*x) for x in l[1:]]; c.drawPath(path, q)
    return draw


def poly(*shapes):
    def draw(c, q):
        for pts in shapes: path = skia.Path(); path.addPoly([skia.Point(*x) for x in pts], True); c.drawPath(path, q)
    return draw


def text(words, x, y, size, name="BarlowCondensed-SemiBold", align="center", **axes):
    def draw(c, q):
        f = font(name, size, **axes); w = f.measureText(words); c.drawString(words, x - w * {"center": 0.5, "left": 0, "right": 1}[align], y, f, q)
    return draw


def frame_panel(side, plate, frame, cut, band, gasket, seed, chips=0.45, hammer=0.0, corner=True, screws=True):
    n = P + side * 2; p = Plate(n, n, (seed * 131, seed * 57)); out = p.box(0, 0, n, n, cut=cut); p.solid(out)
    p.enamel(out, frame, hammer=hammer); p.rise(out, 7, 5)
    hole = p.box(band, band, n - band, n - band, cut=cut * 0.8); p.rise(hole, -7, 3)
    bed = hole
    if gasket:
        p.rubber(hole, ) ; ring = np.minimum(hole, gasket - hole); p.rise(ring, 4.5, gasket / 2); bed = p.box(band + gasket, band + gasket, n - band - gasket, n - band - gasket, cut=cut * 0.7)
        p.rise(bed, 1.6, 2.5)
    return p, out, hole, bed, n


@part([64] * 4, [30] * 4)
def panel():
    p, out, hole, bed, n = frame_panel(64, PLATE, FRAME, 26, 17, 8, 1)
    p.enamel(bed, PLATE, 0.16, 0.5)
    # gusset plates in the corners
    for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        q = [(4, 34), (4, 27), (27, 4), (34, 4), (58, 4), (58, 13), (40, 20), (20, 40), (13, 58), (4, 58)]; q = [(n - x if sx else x, n - y if sy else y) for x, y in q]
        d = p.shape(poly(q)); p.enamel(d, "#4a524c", 0.2); p.rise(d, 3.4, 2.2)
    band = np.minimum(out, -hole); p.chips(out * (hole < 0) - 99 * (hole >= 0), 0.50, 1.15); p.chips(bed, 0.10, 0.3, dx=300)
    p.scratch(bed, 0.30, 100, 40); p.scratch(band, 0.6); p.dirt(0.75)
    for sx, sy, t in ((0, 0, 25), (1, 0, 110), (0, 1, 70), (1, 1, 160)): p.screw(n - 25 if sx else 25, n - 25 if sy else 25, 8.5, t)
    return p.shot(warm=0.1)


@part([64] * 4, [20] * 4)
def panel_dark():
    p, out, hole, bed, n = frame_panel(64, DARK, "#2c3231", 14, 9, 0, 2)
    p.enamel(bed, "#191c1c", 0.22, 0.34); p.chips(np.where(hole < 0, out, -9), 0.45, 1.1); p.scratch(bed, 0.22, 20, 300, 0.7); p.dirt(0.7)
    return p.shot()


@part([120, 40, 120, 40], [64, 14, 64, 14])
def panel_title():
    w, h = 512, 88; p = Plate(w, h, (40, 210)); out = p.box(0, 0, w, h, cut=16); p.solid(out); p.enamel(out, "#444c47", 0.18); p.rise(out, 6, 4.5)
    bed = p.box(46, 11, w - 46, h - 11, 4); p.rise(bed, -3.4, 2.5); p.lay(bed, "#141514", 0, 0.8)
    tape = p.shape(poly([(52, 16), (w - 51, 15.5), (w - 53, 30), (w - 50, 44), (w - 53, 60), (w - 51, h - 16), (51, h - 15.5), (53, 58), (50, 40), (53, 28)]))
    m = p.lay(tape, hexa("#3a1512") * (0.85 + 0.35 * p.tex("cloud"))[..., None], 0, 0.24); p.rise(tape, 2.6, 1.6); p.z += m * 0.5 * p.tex("blot") * 1.2
    for y in (20.5, h - 20.5): p.engrave(np.clip(1.0 - np.abs(p.Y - y), 0, 1) * (tape > 3) , 0.5, "#7a3a30", 0.35)
    p.chips(np.where(bed < 0, out, -9), 0.5, 1.2); p.chips(tape, 0.16, 0.5, primer="#b9a79c", rust=0, dx=99); p.scratch(tape, 0.45, 60, 200); p.dirt(0.7)
    p.screw(24, h / 2, 9, 35); p.screw(w - 24, h / 2, 9, 120); return p.shot(warm=0.1)


def well(w, h, r, floor, lip=5, depth=6, seed=0, rim="#434b47", chips=0.4):
    p = Plate(w, h, (seed * 97, seed * 41)); out = p.box(0, 0, w, h, r); p.solid(out); p.enamel(out, rim, 0.2); p.rise(out, 3, 2.5)
    bed = p.box(lip, lip, w - lip, h - lip, max(1, r - lip * 0.5)); p.rise(bed, -depth, 3); p.enamel(bed, floor, 0.3, 0.55); return p, out, bed


@part([28] * 4, [12] * 4)
def inset():
    p, out, bed = well(256, 256, 8, "#151818", 5, 6, 3); p.chips(np.where(bed < 0, out, -9), 0.5, 1.0); p.scratch(bed, 0.2, 10, 80, 0.6); p.dirt(0.6); return p.shot()


def tray(seed=4, floor="#181b1b", rim="#434b47", chip=0.42, warm=0.0, key=1.0, extra=None):
    p = Plate(128, 128, (seed * 97, seed * 41)); out = p.box(1, 1, 127, 127, cut=9); p.solid(out); p.enamel(out, rim, 0.2); p.rise(out, 4, 3)
    bed = p.box(9, 9, 119, 119, cut=5); p.rise(bed, -7, 4); p.enamel(bed, floor, 0.3, 0.5)
    if extra: extra(p, out, bed)
    p.chips(np.where(bed < 0, out, -9), chip, 1.1); p.scratch(bed, 0.22, seed * 30, 80, 0.6); p.dirt(0.65); return p, out, bed


@part([24] * 4, [12] * 4)
def slot(): return tray()[0].shot()
@part([24] * 4, [12] * 4)
def slot_hover():
    p, out, bed = tray(floor="#2c2b25", rim="#93906f", chip=0.36); return p.shot(key=1.22, warm=0.35)
@part([24] * 4, [12] * 4)
def slot_blocked():
    def tape(p, out, bed):
        for a, b in (((16, 104), (108, 20)), ((20, 20), (106, 108))):
            d = p.shape(strokes([(a, b)], 13, "butt")); d = np.minimum(d, bed - 1); band = ((p.X * (1 if a[1] < b[1] else -1) + p.Y) % 18) < 9
            p.lay(d, np.where(band[..., None], hexa("#6a2119"), hexa("#8b8570")) * (0.6 + 0.4 * p.tex("blot"))[..., None], 0, 0.5); p.rise(d, 1.6, 1.2)
    p, _, _ = tray(5, "#141414", "#3b3f3d", 0.6, extra=tape); return p.shot(key=0.72)
@part([28] * 4, [14] * 4)
def slot_skill():
    p = Plate(128, 128, (720, 340)); out = p.box(1, 1, 127, 127, cut=22); p.solid(out); p.steel(out, "#77796f", 0.4); p.rise(out, 5, 4)
    ring = p.box(6, 6, 122, 122, cut=19); p.enamel(np.minimum(ring, 7 - ring), "#2f3634"); bed = p.box(13, 13, 115, 115, cut=14); p.rise(bed, -8, 4); p.enamel(bed, "#151716", 0.3, 0.45)
    p.chips(np.where(bed < 0, out, -9), 0.42, 1.0); p.scratch(bed, 0.25, 500, 90, 0.6); p.dirt(0.7)
    for x, y, t in ((13, 13, 10), (115, 115, 80), (115, 13, 50), (13, 115, 130)): p.screw(x, y, 4.6, t, sunk=False)
    return p.shot()


def key(color, up=6.0, light=1.0, warm=0.0, chip=0.42, sunk=False, seed=6):
    w, h = 256, 80; p = Plate(w, h, (seed * 97, seed * 41)); out = p.box(0, 0, w, h, 12); p.solid(out); p.rubber(out); p.rise(out, 3, 3)
    pit = p.box(5, 5, w - 5, h - 5, 9); p.rise(pit, -2.5, 2)
    o = 1.5 if sunk else 0; cap = p.box(8, 8 + o, w - 8, h - 9 + o, 6); p.enamel(cap, color, 0.16, 0.42); p.rise(cap, up, 5)
    dish = p.box(18, 17 + o, w - 18, h - 18 + o, 5); p.rise(dish, -1.3, 4)
    p.chips(cap, chip, 0.9); p.scratch(cap, 0.35, seed * 50, 20); p.dirt(0.6); return p.shot(key=light, warm=warm)


@part([34, 28, 34, 28], [18, 12, 18, 12])
def button(): return key("#4d5953")
@part([34, 28, 34, 28], [18, 12, 18, 12])
def button_hover(): return key("#6b7566", light=1.2, warm=0.35)
@part([34, 28, 34, 28], [18, 14, 18, 10])
def button_down(): return key("#454d42", up=2.4, light=0.9, warm=0.3, sunk=True)
@part([34, 28, 34, 28], [18, 12, 18, 12])
def button_off(): return key("#2a2d2c", up=2.5, light=0.62, chip=0.5)


def lug(color, on):
    w, h = 224, 76; p = Plate(w, h, (333, 610 if on else 90)); out = p.shape(poly([(2, h + 20), (2, 20), (18, 3), (w - 18, 3), (w - 2, 20), (w - 2, h + 20)])); p.solid(out); p.enamel(out, color, 0.18); p.rise(out, 6 if on else 3.5, 5)
    bed = p.shape(poly([(12, h + 30), (12, 24), (23, 13), (w - 23, 13), (w - 12, 24), (w - 12, h + 30)])); p.rise(bed, -2.4, 2.5)
    if on: strip = p.box(26, 16, w - 26, 21, 2); p.lay(strip, "#c98a35", 0, 0.4); p.rise(strip, 1.5, 1.5)
    p.chips(out, 0.42 if on else 0.36, 1.0); p.scratch(out, 0.35, 10, 10); p.dirt(0.6)
    if not on: p.col *= (0.62 + 0.38 * step(h - p.Y, 0, 26))[..., None]
    return p.shot(key=1.05 if on else 0.68, warm=0.15 if on else 0)


@part([36, 36, 36, 12], [20, 18, 20, 6])
def tab(): return lug("#363d3b", False)
@part([36, 36, 36, 12], [20, 26, 20, 6])
def tab_on(): return lug("#4a534d", True)


@part([24] * 4, [14, 10, 14, 10])
def field():
    p, out, bed = well(192, 72, 6, "#0e1111", 6, 7, 8, "#6a6f67"); p.rough = np.where(bed > 0, 0.16, p.rough); p.chips(np.where(bed < 0, out, -9), 0.45, 1.0); p.dirt(0.4)
    sheen = step(bed, 0, 3) * step(p.Y, 40, 8) * 0.020; p.glow += (sheen[..., None] * np.array([0.8, 1, 1])); return p.shot()


@part([8, 24, 8, 24])
def scroll():
    p, out, bed = well(28, 160, 8, "#121414", 5, 6, 9, "#3a413e"); p.chips(np.where(bed < 0, out, -9), 0.45); p.dirt(0.5); return p.shot()


@part([6, 28, 6, 28])
def scroll_grip():
    p = Plate(28, 112, (500, 20)); d = p.box(4, 2, 24, 110, 6); p.solid(d); p.steel(d, "#8d8b7f", 0.42, "y"); p.rise(d, 5, 5)
    k = np.minimum(d - 3, 24 - np.abs(p.Y - 56)); p.z -= np.clip(k, 0, 1) * (1.1 + 1.1 * np.cos(p.Y * 2 * math.pi / 6)); p.col *= (1 - 0.45 * np.clip(k, 0, 1) * (0.5 + 0.5 * np.cos(p.Y * 2 * math.pi / 6)))[..., None]; p.dirt(0.8); return p.shot()


@part([34, 0, 34, 0], [24, 11, 24, 11])
def bar_frame():
    w, h = 384, 48; p = Plate(w, h, (111, 402)); out = p.box(0, 5, w, h - 5, 5); caps = np.maximum(p.box(0, 0, 26, h, cut=8), p.box(w - 26, 0, w, h, cut=8)); body = np.maximum(out, caps); p.solid(body)
    p.enamel(out, "#39403d", 0.2); p.rise(out, 3, 2.5); p.enamel(caps, "#4b534e", 0.2); p.rise(caps, 5, 4)
    bed = p.box(22, 11, w - 22, h - 11, 4); p.rise(bed, -6, 3); p.lay(bed, "#0c0d0d", 0, 0.3)
    p.chips(np.where(bed < 0, body, -9), 0.46, 1.1); p.dirt(0.6)
    for x, t in ((11.5, 20), (w - 11.5, 95)): p.screw(x, h / 2, 6.5, t)
    return p.shot()


def tube(deep, mid, light, bubbles=0.0, seed=0, cells=0, h=26):
    w = 128; p = Plate(w, h, (seed * 71, seed * 200)); v = p.Y / h; body = np.sin(np.pi * np.clip(v, 0, 1)) ** 0.7
    c = mix(hexa(deep), hexa(mid), (body * (0.75 + 0.5 * p.tex("cloud")))[..., None].clip(0, 1)); c = mix(c, hexa(light), (0.55 * np.exp(-((v - 0.27) / 0.085) ** 2) * (0.65 + 0.5 * p.tex("blot")))[..., None])
    c = mix(c, hexa(light), (0.16 * np.exp(-((v - 0.86) / 0.06) ** 2))[..., None])
    if bubbles: c = mix(c, hexa(light), (bubbles * step(p.tex("speck", 20, 20) * p.tex("blot", 4, 9), 0.80, 0.9))[..., None])
    if cells: gap = np.clip(1.6 - np.abs((p.X % cells) - cells / 2), 0, 1); c = c * (1 - 0.72 * gap)[..., None]
    c = c.reshape(h, S, w, S, 3).mean((1, 3)); return np.dstack([srgb(c), np.ones((h, w), "f4")]).astype("f4")


@part([0, 0, 0, 0])
def bar_life(): return tube("#2a0605", "#7d1712", "#d9705c", 0.3, 1)
@part([0, 0, 0, 0])
def bar_charge(): return tube("#04211f", "#1f7f79", "#a9efe2", 0.0, 2, 16)
@part([0, 0, 0, 0])
def bar_xp(): return tube("#2b1c07", "#96702a", "#efd08a", 0.0, 3)


@part([90, 40, 90, 40], [26, 18, 26, 18])
def hotbar():
    w, h = 640, 184; p = Plate(w, h, (60, 480)); out = p.shape(poly([(0, 34), (34, 0), (w - 34, 0), (w, 34), (w, h), (0, h)])); p.solid(out); p.enamel(out, "#353d3a", 0.16); p.rise(out, 7, 5)
    bed = p.box(20, 16, w - 20, h - 14, cut=18); p.rise(bed, -6, 3); p.rubber(bed); ring = np.minimum(bed, 7 - bed); p.rise(ring, 3.5, 3.5); mat = bed - 7; p.enamel(mat, "#1d2120", 0.2, 0.5)
    p.chips(np.where(bed < 0, out, -9), 0.52, 1.2); p.scratch(out, 0.4, 5, 5); p.dirt(0.75)
    for x, y, t in ((22, 40, 30), (w - 22, 40, 110), (11, h - 15, 70), (w - 11, h - 15, 10)): p.screw(x, y, 7 if y == 40 else 5.5, t)
    return p.shot(warm=0.1)


@part([28] * 4, [18] * 4)
def tooltip():
    n = 320; p = Plate(n, n, (260, 130)); out = p.box(0, 0, n, n, cut=10); p.solid(out); p.steel(out, "#7e8077", 0.42); p.rise(out, 3, 2.5)
    bed = p.box(5, 5, n - 5, n - 5, cut=8); p.rise(bed, -3, 2); p.enamel(bed, "#151818", 0.25, 0.4)
    line = np.minimum(bed - 5, 7 - bed); p.lay(line, "#3c4441", 0, 0.5, 0.8); p.chips(np.where(bed < 0, out, -9), 0.3, 0.6); p.dirt(0.6); return p.shot()


@part([40, 0, 40, 0])
def divider():
    w, h = 384, 16; p = Plate(w, h, (0, 333)); fade = step(np.minimum(p.X, w - p.X), 0, 60); d = 2.4 - np.abs(p.Y - 8); p.a = np.clip(d + 1.2, 0, 1) * fade
    p.enamel(d + 9, "#39413e"); p.z -= step(d, -0.5, 1.5) * 3; p.col *= (1 - 0.75 * step(d, 0, 1.4))[..., None]; return p.shot()


def knob(mark, color="#4d5551", n=60, ink="#d8cfb8", chip=0.4):
    p = Plate(n, n, (sum(map(ord, color)) * 3 % 700, 77)); c = n / 2; d = p.disc(c, c, c - 1); p.solid(d); p.steel(d, "#7b7c74", 0.4); p.rise(d, 4, 4)
    e = p.disc(c, c, c - 6); p.rise(e, -3, 2); f = p.disc(c, c, c - 8); p.enamel(f, color, 0.16); p.rise(f, 4.5, 5); m = press(mark, n, n)
    p.chips(f, chip, 0.8); p.scratch(f, 0.4, 9, 9); p.engrave(m, 1.6, ink, 0.92); p.dirt(0.5); return p.shot()


@part()
def close(): return knob(strokes([((21, 21), (39, 39)), ((39, 21), (21, 39))], 5.0, "butt"), "#6e2a20")
@part()
def check(): return knob(strokes([((19, 31), (27, 39), (42, 22))], 5.4, "butt"), "#43523f")
def turned(k):
    pts = [(18, 0), (-8, -13), (-8, 13)]; a = k * math.pi / 2; return poly([(30 + x * math.cos(a) - y * math.sin(a) * 1.0, 30 + x * math.sin(a) + y * math.cos(a)) for x, y in [(15, 0), (-8, -13), (-8, 13)]])
@part()
def arrow_right(): return knob(turned(0))
@part()
def arrow_down(): return knob(turned(1))
@part()
def arrow_left(): return knob(turned(2))
@part()
def arrow_up(): return knob(turned(3))


@part([72] * 4, [26] * 4)
def minimap_frame():
    n = 512; p = Plate(n, n, (90, 640)); out = p.box(0, 0, n, n, cut=44); hole = p.box(26, 26, n - 26, n - 26, cut=34); p.solid(np.minimum(out, 3 - hole))
    p.enamel(out, FRAME, 0.18); p.rise(out, 7, 5); g = p.box(18, 18, n - 18, n - 18, cut=38); p.rise(g, -5, 3); p.rubber(g); p.rise(np.minimum(g, 8.5 - g), 4, 4)
    p.chips(np.where(g < 0, out, -9), 0.5, 1.15); p.scratch(out, 0.4); p.dirt(0.7)
    for x, y, t in ((27, 27, 20), (n - 27, 27, 80), (27, n - 27, 140), (n - 27, n - 27, 50)): p.screw(x, y, 7.5, t)
    v = p.shot(warm=0.1); shade = nd.gaussian_filter((p.box(26, 26, n - 26, n - 26, cut=34)[::S, ::S] < 0).astype("f4"), 7) * 0.75 * (out[::S, ::S] > 1)
    a = np.maximum(v[..., 3], shade); v[..., :3] *= (v[..., 3] / np.maximum(a, 1e-4))[..., None]; v[..., 3] = a; return v


def rim(color, kind, glint=0.0):
    n = 128; p = Plate(n, n, (len(kind) * 90, 300)); out = p.box(1, 1, n - 1, n - 1, cut=9); d = np.minimum(out, {"scrap": 3.0, "plain": 3.4, "sound": 4.0, "fine": 4.4, "master": 5.0, "named": 5.6}[kind] - out)
    arm = {"scrap": 0, "plain": 0, "sound": 26, "fine": 30, "master": 36, "named": 40}[kind]
    if arm:
        ax = np.minimum(p.X, n - p.X); ay = np.minimum(p.Y, n - p.Y); near = np.minimum(arm - np.maximum(ax, ay), out); thick = np.minimum(near, np.minimum(np.maximum(9.5 - out, -99), 99)); d = np.maximum(d, thick)
    if kind == "scrap": gap = np.abs(np.sin(p.X * 0.11 + 1) + np.sin(p.Y * 0.13)) ; d = np.where((gap < 0.16), -1, d)
    if kind in ("master", "named"):
        for x, y in ((n / 2, 5), (n / 2, n - 5), (5, n / 2), (n - 5, n / 2)): d = np.maximum(d, np.minimum(9 - np.abs(p.X - x) - np.abs(p.Y - y), out))
    p.solid(d); v = hexa(color) * (0.75 + 0.5 * p.tex("blot"))[..., None]; p.lay(d, v, 0.35, 0.34); p.rise(d, 3.2, 2.4); p.chips(d, 0.3 if kind != "scrap" else 0.6, 0.4, primer="#241c16"); p.dirt(0.35)
    if kind == "named":
        for x, y in ((13, 13), (n - 13, 13), (13, n - 13), (n - 13, n - 13)): p.screw(x, y, 4.2, x + y, sunk=False)
    return p.shot(key=1.25)


for kind, color in (("scrap", "#5d5b56"), ("plain", "#98958a"), ("sound", "#6d8a69"), ("fine", "#4a7ca3"), ("master", "#cf9230"), ("named", "#bd4f18")):
    SKIN[f"quality_{kind}"] = ((lambda c=color, k=kind: rim(c, k)), [40] * 4, None)


# ---------------------------------------------------------------- the two vessels: 416 square, one over the other

N, MID, HOLE = 416, 208, 140


def flange(at, color):
    p = Plate(N, N, at); p.r = np.hypot(p.X - MID, p.Y - MID); out = p.disc(MID, MID, 204)
    foot = p.shape(poly([(30, 300), (386, 300), (408, 408), (396, 415), (20, 415), (8, 408)])); base = np.maximum(out, foot); p.solid(base)
    p.enamel(foot, "#2a302f", 0.18); p.rise(foot, 5, 5); p.z *= 1 - np.clip(out * S + 0.5, 0, 1); p.enamel(out, color, 0.17); p.rise(out, 13, 8); groove = 3.2 - np.abs(p.r - 191); p.rise(groove, -3, 2.5); return p, out, base


def finish(p, out, base, hole):
    p.chips(np.where(hole < 0, base, -9), 0.50, 1.15); p.scratch(np.where(hole < 0, base, -9), 0.5, 30, 60); p.dirt(0.8)
    for i in range(10):
        a = math.radians(18 + i * 36)
        p.bolt(MID + 175 * math.cos(a), MID + 175 * math.sin(a), 9.5, i * 37)


@part()
def gauge_life_frame():
    p, out, base = flange((10, 10), "#414a45"); ring = p.disc(MID, MID, 157); p.steel(ring, "#8d8a7c", 0.36); p.rise(ring, 4, 4)
    hole = p.disc(MID, MID, HOLE + 6); finish(p, out, base, hole); p.rise(hole, -16, 5); p.rubber(hole); bed = p.disc(MID, MID, HOLE); p.rise(bed, -14, 8)
    p.lay(bed, hexa("#1a1917") * (0.6 + 0.7 * p.tex("cloud"))[..., None], 0, 0.5); stain = step(bed, 34, 0) * step(p.tex("blot"), 0.25, 0.8); p.col += (hexa("#2c0805") - p.col) * (np.clip(bed, 0, 1) * stain * 0.8)[..., None]
    return p.shot(warm=0.1)


@part()
def gauge_life_fill():
    p = Plate(N, N, (300, 300)); d = p.disc(MID, MID, HOLE); r = np.hypot(p.X - MID, p.Y - MID) / HOLE; ball = np.sqrt(np.clip(1 - r * r, 0, 1)); w = P * S
    slow = nd.gaussian_filter(p.tex("cloud") + p.tex("blot"), 14 * S) / 2 ; slow = np.clip((slow - 0.5) * 2.6 + 0.5, 0, 1); near = np.exp(-(((p.X - MID + 38) / 92) ** 2 + ((p.Y - MID + 46) / 80) ** 2))
    depth = np.clip(0.10 + 0.52 * ball ** 1.2 + 0.30 * near + 0.34 * (slow - 0.5), 0, 1); c = mix(hexa("#140202"), hexa("#640c08"), depth[..., None]); c = mix(c, hexa("#8f2014"), (0.42 * near * step(slow, 0.35, 1.0))[..., None])
    c = mix(c, hexa("#e88a66"), (0.10 * step(p.tex("speck", 1, 2) * p.tex("blot", 9, 40), 0.84, 0.93) * ball)[..., None]); c *= (0.72 + 0.42 * step(p.Y, 380, 60))[..., None]
    return flat(p, c, np.clip(d * S + 0.5, 0, 1))


def flat(p, c, a):
    v = np.concatenate([c * a[..., None], a[..., None]], -1).reshape(p.h, S, p.w, S, 4).mean((1, 3)); return np.dstack([srgb(v[..., :3] / np.maximum(v[..., 3:], 1e-4)), v[..., 3]]).astype("f4")


def pane(number, tick, ink="#d9d2bd"):
    """The glass: printed scale, a hard window reflection, dust on the rim."""
    p = Plate(N, N, (77, 500)); d = p.disc(MID, MID, HOLE); r = np.hypot(p.X - MID, p.Y - MID); body = np.clip(d * S + 0.5, 0, 1)
    c = np.zeros((*p.X.shape, 3), "f4"); a = np.zeros(p.X.shape, "f4")
    def over(color, m):
        nonlocal c, a; m = np.clip(m, 0, 1); na = m + a * (1 - m); c = (hexa(color) * m[..., None] + c * (a * (1 - m))[..., None]) / np.maximum(na, 1e-5)[..., None]; a = na
    over("#030404", body * 0.72 * step(r, HOLE * 0.72, HOLE * 1.02) ** 1.6)
    window = press(lambda k, q: k.drawPath(crescent(), q), N, N); window = nd.gaussian_filter(window, 1.4 * S); over("#dfe9e6", body * window * 0.20 * step(p.Y, 215, 60) * (0.65 + 0.5 * p.tex("smudge")))
    low = np.exp(-((r - HOLE * 0.90) / 5) ** 2) * step((p.X - MID) * 0.6 + (p.Y - MID) * 0.8, 40, 130); over("#b9cfcb", body * low * 0.22)
    marks = np.zeros_like(a)
    for i in range(21):
        y = MID + 118 - i * 11.8; long = i % 5 == 0; x1 = MID + 0.93 * math.sqrt(max(0, HOLE ** 2 - (y - MID) ** 2)); x0 = x1 - (26 if long else 13)
        marks = np.maximum(marks, np.clip(np.minimum((1.7 if long else 1.0) - np.abs(p.Y - y), np.minimum(p.X - x0, x1 - p.X)) * S + 0.5, 0, 1))
        if long and 0 < i < 20: marks = np.maximum(marks, press(text(number(i // 5), x0 - 5, y + 7, 21, align="right"), N, N))
    worn = 1 - 0.55 * step(p.tex("chip", 60, 60), 0.80, 0.88); over("#000000", body * nd.shift(marks, (1.5 * S, 1.0 * S), order=0) * worn * 0.45); over(ink, body * marks * worn * 0.80)
    over("#c9c4b4", body * p.tex("scratch", 40, 200) * 0.16); over("#9a917c", body * step(p.tex("smudge", 90, 10), 0.25, 0.75) * step(r, HOLE * 0.55, HOLE) * 0.16)
    return flat(p, c, a)


def crescent():
    a = skia.Path(); a.addCircle(MID, MID, HOLE * 0.88); b = skia.Path(); b.addCircle(MID + 34, MID + 52, HOLE * 0.98); m = skia.Op(a, b, skia.PathOp.kDifference_PathOp); return m


@part()
def gauge_life_glass(): return pane(lambda i: str(i * 25), 0)


def pile(p, lit):
    """Discs of a cell column behind the glass, cut to the round window."""
    d = p.disc(MID, MID, HOLE); bottom, high = MID + HOLE - 4, 27.4; k = np.floor((bottom - p.Y) / high); y = (bottom - p.Y) - k * high; mid = bottom - (k + 0.5) * high
    half = np.sqrt(np.clip((HOLE - 7) ** 2 - (np.abs(mid - MID) + high * 0.42) ** 2, 0, None)); half = np.where(k > 9, 0, half); disc = np.minimum(np.minimum(y - 2.5, high - 2.5 - y), half - np.abs(p.X - MID)); u = (p.X - MID) / np.maximum(half, 1); return d, disc, u, y / high, k


@part()
def gauge_charge_frame():
    p, out, base = flange((400, 90), "#3d4648"); ring = p.disc(MID, MID, 157); p.steel(ring, "#83878a", 0.36); p.rise(ring, 4, 4)
    hole = p.disc(MID, MID, HOLE + 6); finish(p, out, base, hole); p.rise(hole, -16, 5); p.rubber(hole); bed = p.disc(MID, MID, HOLE); p.rise(bed, -14, 8); p.lay(bed, "#0c0e0e", 0, 0.5)
    d, disc, u, v, k = pile(p, False); disc = np.minimum(disc, bed); round_ = np.sqrt(np.clip(1 - u * u, 0, 1)); m = p.lay(disc, hexa("#2a3130") * (0.35 + 0.8 * round_ * (0.7 + 0.5 * p.tex("blot")))[..., None], 0.2, 0.4); p.rise(disc, 4, 5)
    ox = m * step(p.tex("chip", 3, 8), 0.84, 0.94); p.col += (hexa("#4c5a4c") - p.col) * (ox * 0.5)[..., None]; return p.shot()


@part()
def gauge_charge_fill():
    p = Plate(N, N, (55, 230)); d, disc, u, v, k = pile(p, True); round_ = np.sqrt(np.clip(1 - u * u, 0, 1)); body = np.clip(np.minimum(disc, d) * S + 0.5, 0, 1)
    seam = np.exp(-((v - 0.5) / 0.16) ** 2); c = mix(hexa("#0a3a39"), hexa("#2aa79c"), (round_ * (0.45 + 0.5 * p.tex("cloud")) * (0.55 + 0.45 * seam))[..., None].clip(0, 1)); c = mix(c, hexa("#c6fff2"), (0.75 * seam ** 2.2 * round_ ** 0.8 * (0.75 + 0.35 * p.tex("blot", 5, 60)))[..., None].clip(0, 1))
    grid = np.clip(1 - np.abs((np.arcsin(np.clip(u, -1, 1)) * 9) % 1 - 0.5) * 9, 0, 1); c *= (1 - 0.5 * grid * body)[..., None]; dead = step(p.tex("cloud", 340, 70) * p.tex("chip", 340, 70), 0.60, 0.74); c *= (1 - 0.7 * dead)[..., None]
    halo = nd.gaussian_filter(body, 5 * S) * np.clip(d * S, 0, 1) * (1 - body); c = c * body[..., None] + hexa("#0f6f69") * (1 - body)[..., None]; return flat(p, c, np.maximum(body, halo * 0.55))


@part()
def gauge_charge_glass(): return pane(lambda i: str(i * 25), 0, "#cfe0dc")


@part()
def gauge_surface():
    """The lip of the fluid: as wide as the vessel at that level."""
    w, h = 256, 14; p = Plate(w, h); u = (p.X - w / 2) / (w / 2); v = (p.Y - h / 2) / (h / 2); r = 1 - np.sqrt(u * u + v * v); c = mix(hexa("#5a0f0a"), hexa("#d8694a"), step(-v, -0.9, 0.7)[..., None]); return flat(p, c, np.clip(r * 7, 0, 1) * 0.9)


WELLS.update({"gauge_life": [MID - HOLE, MID - HOLE, MID + HOLE, MID + HOLE], "gauge_charge": [MID - HOLE, MID - HOLE, MID + HOLE, MID + HOLE]})


# ---------------------------------------------------------------- marks on the chart and pointers

def badge(outline, mark, color, n=52, ink="#efe6cf"):
    """An enamel badge: `outline` and `mark` are drawings on a square of 52."""
    def make():
        p = Plate(n, n, (sum(map(ord, color)) * 5 % 700, 40)); d = p.shape(outline); p.solid(d); p.lay(d, "#0c0d0c", 0, 0.6); p.rise(d, 2, 2); e = d - 2.4; p.lay(e, hexa(color) * (0.8 + 0.4 * p.tex("blot"))[..., None], 0, 0.4); p.rise(e, 3, 3)
        p.chips(e, 0.22, 0.5, rust=0.3); p.ink(press(mark, n, n) * (e > 0), ink, 1.0, 0.25); return p.shot(key=1.25)
    return make


def circle(r, x=26, y=26): return lambda c, q: c.drawCircle(x, y, r, q)
def all_of(*draws):
    def draw(c, q):
        for d in draws: d(c, skia.Paint(q))
    return draw
def cut(shape, *holes):
    """A shape with holes: drawn on its own layer."""
    def draw(c, q):
        c.saveLayer(); shape(c, skia.Paint(q))
        for h in holes: c.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kDstOut)); h(c, skia.Paint(q)); c.restore()
        c.restore()
    return draw
def ngon(n, r, turn=0, x=26, y=26): return [(x + r * math.cos(math.radians(turn + 360 * i / n)), y + r * math.sin(math.radians(turn + 360 * i / n))) for i in range(n)]
def cog(n, r, r2, x=26, y=26): return [(x + q * math.cos(a), y + q * math.sin(a)) for i in range(n) for q, a in ((r2, (i + 0.02) * 2 * math.pi / n), (r, (i + 0.16) * 2 * math.pi / n), (r, (i + 0.46) * 2 * math.pi / n), (r2, (i + 0.60) * 2 * math.pi / n))]


MARKS = {
    "npc": badge(circle(18), all_of(circle(5.4, 26, 20.5), poly([(15.5, 37), (18, 29.5), (22, 27.5), (30, 27.5), (34, 29.5), (36.5, 37)])), "#5d6b62"),
    "quest": badge(poly([(26, 3), (46, 26), (26, 49), (6, 26)]), all_of(poly([(22.6, 13), (29.4, 13), (28.2, 29), (23.8, 29)]), circle(3.2, 26, 35.5)), "#c07d1f", ink="#1a1208"),
    "gate": badge(poly([(8, 8), (44, 8), (44, 44), (8, 44)]), all_of(strokes([((17, 38), (17, 15), (35, 15), (35, 38))], 4, "butt"), poly([(26, 21), (32.5, 29), (28, 29), (28, 38), (24, 38), (24, 29), (19.5, 29)])), "#38618a"),
    "station": badge(poly(ngon(8, 22, 22.5)), cut(poly(cog(8, 14, 10)), circle(4.8)), "#59605a"),
    "boss": badge(poly([(26, 2), (50, 46), (2, 46)]), all_of(poly([(16, 29), (24, 33), (22, 37), (17, 35)]), poly([(36, 29), (28, 33), (30, 37), (35, 35)]), poly([(24.6, 13), (27.4, 13), (27, 26), (25, 26)]), poly([(18, 40), (34, 40), (33, 43), (19, 43)])), "#8f2118"),
    "crew": badge(circle(15), poly([(26, 15), (35, 33), (26, 28.5), (17, 33)]), "#1f8078"),
    "me": badge(poly([(26, 3), (43, 45), (26, 36), (9, 45)]), poly([(26, 16), (33, 34), (26, 30), (19, 34)]), "#cfc7ae", ink="#2a2a26"),
    "node": badge(poly([(26, 6), (45, 20), (38, 43), (14, 43), (7, 20)]), all_of(strokes([((18, 37), (33, 20))], 4.4, "butt"), strokes([((20, 14.5), (29, 15.5), (36, 22.5), (37.5, 32))], 4.6, "butt")), "#7a6a45"),
}
for name, make in MARKS.items(): SKIN["mark_" + name] = (make, None, None)


def pointer(body, hot, parts=(), color="#c9c2ae", lift=6.0):
    """96 square. A dark rim keeps it readable on salt and in the dark. `parts` are (drawing, colour)."""
    def make():
        n = 96; p = Plate(n, n, (sum(map(ord, color)) % 500, 300)); d = p.shape(all_of(body, *[x[0] for x in parts])); p.solid(d + 4.2); p.lay(d + 4.2, "#080908", 0, 0.8); p.rise(d + 4.2, 2, 2.5)
        b = p.shape(body); m = p.lay(b, hexa(color) * (0.82 + 0.36 * p.tex("blot"))[..., None], 0.25, 0.4); p.rise(b, lift, 5); p.z += m * 0.2 * p.tex("grain")
        for draw, c in parts: e = p.shape(draw); p.lay(e + 1.6, "#0b0c0b", 0, 0.8); p.lay(e, hexa(c) * (0.82 + 0.36 * p.tex("blot"))[..., None], 0.1, 0.4); p.rise(e, 4, 4)
        p.chips(b, 0.24, 0.4, primer="#3b2a20", rust=0.4); return p.shot(key=1.3)
    return make, hot


ARROW = poly([(8, 7), (8, 63), (21.5, 51), (31, 73), (43, 68), (33.5, 46.5), (52, 45)])
SMALL = poly([(6, 6), (6, 44), (15, 36), (21.5, 51), (30, 47.5), (23.5, 33), (36, 32)])
CURSORS = {
    "point": pointer(ARROW, (8, 7)),
    "attack": pointer(poly([(6, 6), (25, 14), (66, 55), (55, 66), (40, 57), (13, 27)]), (6, 6), [(strokes([((62, 62), (83, 83))], 12, "round"), "#34302a"), (all_of(circle(1.9, 68, 68), circle(1.9, 78, 78)), "#b9b09a")], "#cbc5b6"),
    "talk": pointer(SMALL, (6, 6), [(poly([(38, 38), (88, 38), (88, 74), (62, 74), (50, 88), (50, 74), (38, 74)]), "#5f8f86"), (strokes([((47, 50), (79, 50)), ((47, 61), (69, 61))], 5, "butt"), "#e9e2cc")]),
    "take": pointer(all_of(poly([(26, 46), (70, 46), (72, 66), (62, 88), (34, 88), (20, 68)]), strokes([((31, 52), (31, 20))], 11), strokes([((43, 50), (43, 10))], 11), strokes([((55, 50), (55, 13))], 11), strokes([((66, 52), (66, 23))], 10), strokes([((26, 68), (11, 50))], 11)), (43, 8), [(strokes([((30, 80), (64, 80))], 5, "butt"), "#b5782a")]),
    "work": pointer(SMALL, (6, 6), [(cut(all_of(strokes([((52, 52), (80, 80))], 13), circle(15, 48, 48)), poly([(30, 40), (41, 29), (52, 44), (45, 52)])), "#c08a35")]),
    "gate": pointer(SMALL, (6, 6), [(cut(poly([(44, 34), (88, 34), (88, 90), (44, 90)]), poly([(52, 42), (80, 42), (80, 90), (52, 90)])), "#4f7ba3"), (poly([(66, 50), (77, 65), (69.5, 65), (69.5, 86), (62.5, 86), (62.5, 65), (55, 65)]), "#e9e2cc")]),
    "aim": pointer(cut(circle(34, 48, 48), circle(27, 48, 48)), (48, 48), [(strokes([((48, 4), (48, 30)), ((48, 66), (48, 92)), ((4, 48), (30, 48)), ((66, 48), (92, 48))], 6, "butt"), "#c9c2ae"), (circle(4.6, 48, 48), "#d0452c")], lift=3),
    "wait": pointer(all_of(poly([(20, 8), (76, 8), (76, 18), (20, 18)]), poly([(20, 78), (76, 78), (76, 88), (20, 88)]), cut(poly([(26, 20), (70, 20), (52, 48), (70, 76), (26, 76), (44, 48)]), poly([(35, 25), (61, 25), (48, 44)]), poly([(48, 53), (61, 71), (35, 71)]))), (48, 48), [(poly([(41, 33), (55, 33), (48, 43)]), "#d08a2c"), (poly([(48, 62), (57, 71), (39, 71)]), "#d08a2c")]),
}
for name, (make, hot) in CURSORS.items(): SKIN["cursor_" + name] = (make, None, None); HOT["cursor_" + name] = hot


# ---------------------------------------------------------------- small things the panels ask for

@part([24, 14, 24, 14], [14, 12, 14, 12])
def tape():
    w, h = 160, 44; p = Plate(w, h, (410, 150)); d = p.shape(poly([(3, 3), (w - 2, 2.5), (w - 4, 12), (w - 1.5, 22), (w - 4, 33), (w - 2, h - 2.5), (2, h - 3), (4, 30), (1.5, 20), (4, 11)])); p.solid(d)
    p.lay(d, hexa("#171818") * (0.8 + 0.5 * p.tex("cloud"))[..., None], 0, 0.5); p.rise(d, 2.4, 1.6); p.chips(d, 0.14, 0.7, primer="#77746a", rust=0); p.scratch(d, 0.4, 70, 10); p.dirt(0.4, "#2a261f"); return p.shot()


@part([14] * 4, [10] * 4)
def keycap():
    n = 44; p = Plate(n, n, (620, 260)); d = p.box(1, 1, n - 1, n - 1, 7); p.solid(d); p.enamel(d, "#1d2020", 0.1); p.rise(d, 3, 2.5); top = p.box(5, 4, n - 5, n - 8, 5); p.enamel(top, "#3a3f3b", 0.2, 0.5); p.rise(top, 3.5, 3); dish = p.box(9, 8, n - 9, n - 12, 5); p.rise(dish, -0.8, 5)
    p.chips(top, 0.22, 0.5, primer="#1a1a18", rust=0); p.dirt(0.6); return p.shot()


def bust(x, y, k): return all_of(circle(7.2 * k, x, y - 8 * k), poly([(x - 14 * k, y + 15 * k), (x - 11.5 * k, y + 5 * k), (x - 5 * k, y + 2 * k), (x + 5 * k, y + 2 * k), (x + 11.5 * k, y + 5 * k), (x + 14 * k, y + 15 * k)]))
def slab(x0, y0, x1, y1, r=0): return lambda c, q: c.drawRoundRect(skia.Rect(x0, y0, x1, y1), r, r, q)
def mouse(*wells): return cut(slab(13, 5, 43, 51, 15), cut(slab(16.5, 8.5, 39.5, 47.5, 11.5), *wells), strokes([((28, 5), (28, 24))], 3, "butt"))


GLYPHS = {
    "bag": cut(all_of(slab(13, 14, 43, 49, 7), slab(8, 29, 48, 45, 4), strokes([((21, 15), (21, 8), (35, 8), (35, 15))], 4)), strokes([((13, 28), (43, 28))], 2.6, "butt"), slab(24, 24, 32, 34), slab(19, 38, 37, 41)),
    "skills": all_of(strokes([((28, 48), (28, 30)), ((28, 38), (12, 27), (12, 14)), ((28, 38), (44, 27), (44, 14)), ((28, 30), (28, 10))], 3.6, "butt"), circle(5.5, 28, 46), circle(5.5, 12, 13), circle(6.5, 28, 9), circle(5.5, 44, 13), circle(4, 28, 28)),
    "character": bust(28, 28, 1.45),
    "journal": cut(slab(12, 6, 46, 50, 3), slab(18, 6, 20.5, 50), strokes([((25, 17), (41, 17)), ((25, 25), (41, 25)), ((25, 33), (35, 33))], 3, "butt"), circle(1.8, 15, 14), circle(1.8, 15, 28), circle(1.8, 15, 42)),
    "trades": cut(all_of(cut(poly(cog(9, 19, 14, 22, 34)), circle(6, 22, 34)), cut(all_of(strokes([((18, 46), (42, 16))], 11, "butt"), poly([(26, 8), (35, 2), (55, 18), (48, 27)])))), strokes([((13, 44), (36, 15.5))], 2.4, "butt"), strokes([((24, 50), (47, 21))], 2.4, "butt")),
    "crew": cut(all_of(bust(14, 26, 0.86), bust(42, 26, 0.86), cut(circle(0)), bust(28, 32, 1.12)), strokes([((13, 50), (15.5, 38), (21, 34)), ((43, 50), (40.5, 38), (35, 34))], 2.6, "butt")),
    "chart": cut(poly([(5, 13), (19, 7), (19, 43), (5, 49)], [(21, 7), (35, 13), (35, 49), (21, 43)], [(37, 13), (51, 7), (51, 43), (37, 49)]), strokes([((9, 39), (13, 34)), ((16, 31), (23, 28)), ((27, 28), (32, 31))], 3, "butt"), strokes([((40, 20), (47, 28)), ((47, 20), (40, 28))], 3, "butt")),
    "help": text("?", 28, 47, 56, "BigShouldersStencil", wght=900),
    "menu": poly([(8, 12), (48, 12), (48, 19), (8, 19)], [(8, 25), (48, 25), (48, 32), (8, 32)], [(8, 38), (36, 38), (36, 45), (8, 45)]),
    "talk": cut(all_of(slab(6, 9, 50, 39, 4), poly([(14, 38), (28, 38), (14, 50)])), strokes([((13, 19), (43, 19)), ((13, 28), (33, 28))], 3.6, "butt")),
    "mouse": mouse(), "mouse_left": mouse(cut(slab(16.5, 8.5, 25, 26, 0))), "mouse_right": mouse(cut(slab(31, 8.5, 39.5, 26, 0))),
    "lock": cut(all_of(slab(11, 25, 45, 50, 3), strokes([((18, 27), (18, 16), (22, 10), (34, 10), (38, 16), (38, 27))], 5, "butt")), circle(3.8, 28, 35), slab(26.2, 35, 29.8, 44)),
    "weight": cut(all_of(poly([(15, 20), (41, 20), (49, 49), (7, 49)]), cut(circle(9, 28, 13), circle(4.6, 28, 13))), text("KG", 28, 43, 19, "BigShouldersStencil", wght=900)),
    "cell": cut(all_of(slab(18, 11, 38, 52, 2.5), slab(23, 4, 33, 9.4)), slab(18, 18, 38, 20.4), slab(18, 43, 38, 45.4), poly([(26.4, 25), (29.6, 25), (29.6, 30), (34, 30), (34, 33.2), (29.6, 33.2), (29.6, 38), (26.4, 38), (26.4, 33.2), (22, 33.2), (22, 30), (26.4, 30)])),
}


def painted(draw, n=56, color="#e9e0c8"):
    """One flat colour with chips, to be tinted."""
    def make():
        p = Plate(n, n, (sum(ord(x) for x in str(draw)[-6:]) % 90, 40)); m = press(draw, n, n); m *= 1 - 0.85 * step(p.tex("chip", 230, 140), 0.94, 0.97); m *= 0.90 + 0.10 * p.tex("blot"); return flat(p, np.broadcast_to(hexa(color), (*m.shape, 3)).copy(), m)
    return make


for name, draw in GLYPHS.items(): SKIN["glyph_" + name] = (painted(draw), None, None)


@part()
def clock_dial():
    """Twenty-four hours, midnight at the top."""
    n, c = 224, 112; p = Plate(n, n, (150, 480)); r = np.hypot(p.X - c, p.Y - c); out = p.disc(c, c, 111); p.solid(out); p.enamel(out, "#3b4440", 0.16); p.rise(out, 7, 6); face = p.disc(c, c, 95); p.rise(face, -7, 4)
    turn = (np.arctan2(p.X - c, c - p.Y) / (2 * math.pi)) % 1 * 24; day = step(turn, 5.2, 6.8) * step(turn, 19.8, 18.2)
    p.lay(face, mix(hexa("#121514"), hexa("#6f716a"), day[..., None]) * (0.85 + 0.3 * p.tex("cloud"))[..., None], 0, 0.55); p.chips(np.where(face < 0, out, -9), 0.46, 1.1); p.scratch(face, 0.3, 200, 30)
    lines, long = [], []
    for h in range(24):
        a = h / 24 * 2 * math.pi; q = lambda k: (c + k * math.sin(a), c - k * math.cos(a)); (long if h % 6 == 0 else lines).append((q(76 if h % 6 == 0 else 83), q(91)))
    p.ink(press(strokes(lines, 2.2, "butt"), n, n), "#d8d0b9", 0.85, 0.3); p.ink(press(strokes(long, 4.4, "butt"), n, n), "#e4dcc4", 0.95, 0.2)
    for h, x, y in ((0, 0, -58), (6, 61, 0), (12, 0, 61), (18, -61, 0)): p.ink(press(text(f"{h:02d}", c + x, c + y + 9.5, 28), n, n), "#e4dcc4" if h != 12 else "#1a1b19", 0.92, 0.15)
    a = (4 + 10 / 60) / 24 * 2 * math.pi; mark = press(strokes([((c + 52 * math.sin(a), c - 52 * math.cos(a)), (c + 94 * math.sin(a), c - 94 * math.cos(a)))], 4.0, "butt"), n, n); p.ink(mark, "#d23a22", 1.0, 0.05)
    p.dirt(0.55); return p.shot(warm=0.05)


@part()
def clock_hand():
    w, h = 32, 116; p = Plate(w, h, (30, 30)); d = p.shape(all_of(poly([(16, 2), (20.5, 22), (19.4, 88), (12.6, 88), (11.5, 22)]), circle(11, 16, 94))); p.solid(d + 1.5); p.lay(d + 1.5, "#0b0c0b", 0, 0.8); p.lay(d, hexa("#d9cfb4") * (0.8 + 0.35 * p.tex("blot"))[..., None], 0.1, 0.4); p.rise(d, 4, 3.5); p.chips(d, 0.2, 0.5); p.screw(16, 94, 5.5, 40, sunk=False); return p.shot(key=1.2)


HOT["clock_hand"] = (16, 94)


@part([0, 0, 0, 0])
def bar_boss(): return tube("#170505", "#5e1410", "#c78a62", 0.0, 4, 32, 28)
@part()
def phase_notch():
    w, h = 10, 36; p = Plate(w, h, (12, 90)); d = p.shape(poly([(1, 0), (9, 0), (9, 6), (7, 10), (7, 26), (9, 30), (9, 36), (1, 36), (1, 30), (3, 26), (3, 10), (1, 6)])); p.solid(d); p.steel(d, "#b9ae90", 0.4); p.rise(d, 3, 2.5); p.dirt(0.4); return p.shot(key=1.2)


# ---------------------------------------------------------------- the sheet

def pack(sizes, limit=4096, gap=4):
    """Shelves, tallest first."""
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0])); best = None
    for W in range(1024, limit + 1, 128):
        if max(s[0] for s in sizes) > W: continue
        x = y = row = 0; at = [None] * len(sizes)
        for i in order:
            w, h = sizes[i]
            if x + w > W: x, y, row = 0, y + row + gap, 0
            at[i] = (x, y); x += w + gap; row = max(row, h)
        H = y + row
        if H <= limit and (best is None or W * H < best[0] * best[1]): best = (W, H, at)
    return best


def webp(pixels, path, quality=92):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        Image.fromarray(pixels).save(f"{t}/a.png"); subprocess.run([CWEBP, "-quiet", "-q", str(quality), "-alpha_q", "100", "-m", "6", "-sharp_yuv", f"{t}/a.png", "-o", f"{t}/a.webp"], check=True)
        new = path.with_suffix(f".{os.getpid()}"); new.write_bytes(Path(f"{t}/a.webp").read_bytes()); os.replace(new, path)


def bleed(v):
    """Carries colour outwards under clear pixels so that edges stay clean when scaled."""
    a = v[..., 3]; i = nd.distance_transform_edt(a < 0.02, return_distances=False, return_indices=True) if (a >= 0.02).any() else None
    if i is not None: v[..., :3] = v[..., :3][i[0], i[1]]
    return v


def build(names):
    keep = CACHE / "parts"; keep.mkdir(parents=True, exist_ok=True)
    for n in names: np.save(keep / f"{n}.npy", (bleed(SKIN[n][0]()) * 255 + 0.5).clip(0, 255).astype("u1")); print(n, flush=True)
    have = [n for n in SKIN if (keep / f"{n}.npy").exists()]; pics = [np.load(keep / f"{n}.npy") for n in have]
    W, H, at = pack([(q.shape[1], q.shape[0]) for q in pics]); H += H % 2; sheet = np.zeros((H, W, 4), "u1"); rows = []
    for n, q, (x, y) in zip(have, pics, at): h, w = q.shape[:2]; sheet[y:y + h, x:x + w] = q; hx, hy = HOT.get(n, (w // 2, h // 2)); rows.append([x, y, w, h, hx, hy])
    webp(sheet, ROOT / "art/ui/skin.webp"); names = {n: i for i, n in enumerate(have)}
    meta = {"size": [W, H], "scale": 2, "zmax": 1.0, "frames": rows, "names": names, "slices": {n: SKIN[n][1] for n in have if SKIN[n][1] and any(SKIN[n][1])}, "inner": {n: SKIN[n][2] for n in have if SKIN[n][2]},
            "wells": {k: v for k, v in WELLS.items()}, "hot": {k: list(v) for k, v in HOT.items()}}
    (ROOT / "art/ui/skin.json").write_text(json.dumps(meta, separators=(",", ":"))); print(f"skin {W}x{H} {len(have)} parts {os.path.getsize(ROOT / 'art/ui/skin.webp') // 1024} KB")


if __name__ == "__main__": build(sys.argv[1:] or list(SKIN))

"""Faces seen from close by: full photographs of the heads, expressions, wrinkles, wet eyes, hair strand by strand. Runs in Blender.

All heads share one layout of their skin map. Places on it are pixels of a map of 2048, x to the right, y down."""
import json, math, os, subprocess
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import avatars, kit

LOAD, AVATAR, LISTING = kit.load, avatars.avatar, avatars.listing
avatars.listing = lambda: [p for p in LISTING() if not p.endswith((".shader", ".mat"))]   # one avatar has them among its maps
ROOM = kit.SOURCES / "faces"
RAW = "https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/"
S = 2048
MID = 1023.0   # the line through nose and chin


# ---------------------------------------------------------------- sources

def get(name):
    """The rig with facial shapes and the full maps of a head, kept as JPEG."""
    room = ROOM / name; rig = room / f"{name}_facial.fbx"
    if not (rig.exists() and list(room.glob("*_head_color.jpg"))):
        import OpenImageIO as oiio
        tree = avatars.listing(); src = next(p for p in tree if p.startswith("Assets/Avatars/") and p.endswith(f"/{name}/Export/{name}_facial.fbx")); room.mkdir(parents=True, exist_ok=True)
        kit.fetch(RAW + src, rig)
        for p in tree:
            if p.startswith(src.rsplit("/Export/", 1)[0] + "/Textures/") and "_head_" in p and p.endswith(".tga"):
                tmp = kit.fetch(RAW + p.replace(" ", "%20"), room / Path(p).name); b = oiio.ImageBuf(str(tmp)); o = oiio.ImageBufAlgo.channels(b, (0,) if "specular" in p else (0, 1, 2)); o.specmod().attribute("CompressionQuality", 95); o.write(str(tmp.with_suffix(".jpg")), "uint8"); tmp.unlink()
    pick = lambda k: next(iter(sorted(room.glob(f"*_head_{k}*.jpg"))), None)
    return rig, {k: pick(k) for k in ("color", "normal", "specular")}


def borrow(name, face):
    """Makes `body.Body(name)` load the rig with facial shapes, wearing the expression `face`: {shape: weight}."""
    rig, maps = get(name); files = AVATAR(name); avatars.avatar = lambda n: [rig, *files[1:]] if n == name else AVATAR(n)
    def load(path, join=True):
        objs = LOAD(path, join)
        if Path(path) != rig: return objs
        for o in objs:
            if o.type != "MESH" or not o.data.shape_keys: continue
            keys = o.data.shape_keys.key_blocks; n = len(o.data.vertices); base = _co(keys[0].data, n); co = base.copy()
            for k, w in face.items():
                if k not in keys: print("no shape", k); continue
                co += w * (_co(keys[k].data, n) - base)
            o.shape_key_clear(); o.data.vertices.foreach_set("co", co.ravel()); o.data.update()
        return objs
    kit.load = load
    return maps


def _co(data, n): v = np.empty(n * 3, "f"); data.foreach_get("co", v); return v.reshape(-1, 3)


# ---------------------------------------------------------------- pictures of the skin

def blur(a, s):
    """Gaussian blur of a square map."""
    k = np.exp(-2 * (math.pi * s) ** 2 * (np.fft.fftfreq(a.shape[0])[:, None] ** 2 + np.fft.rfftfreq(a.shape[1])[None] ** 2)).astype("f4")
    if a.ndim == 2: return np.fft.irfft2(np.fft.rfft2(a) * k, a.shape).astype("f4")
    return np.dstack([np.fft.irfft2(np.fft.rfft2(a[..., i]) * k, a.shape[:2]).astype("f4") for i in range(a.shape[2])])


def step(v, lo, hi): t = np.clip((v - lo) / (hi - lo), 0, 1); return t * t * (3 - 2 * t)
def lum(c): return c @ np.array([0.27, 0.62, 0.11], "f4")


def clouds(seed, big, small, slope=1.4):
    """Even blotches 0..1 with wavelengths between two sizes in pixels."""
    r = np.random.default_rng(seed); f = np.fft.rfft2(r.standard_normal((S, S)).astype("f4")); k = np.hypot(np.fft.fftfreq(S)[:, None], np.fft.rfftfreq(S)[None]); k[0, 0] = 1
    v = np.fft.irfft2(f * k ** -slope * (k > 1 / big) * (k < 1 / small), (S, S)).astype("f4"); return np.clip(0.5 + v / v.std() / 4.4, 0, 1)


Y, X = np.mgrid[0:S, 0:S].astype("f4")


def spot(x, y, rx, ry=None, both=True):
    """A soft patch, on both sides of the face."""
    ry = ry or rx; f = lambda c: np.exp(-((X - c) / rx) ** 2 - ((Y - y) / ry) ** 2); return np.maximum(f(x), f(2 * MID - x)) if both and abs(x - MID) > 5 else f(x)


def folds(age, seed):
    """Heights of wrinkles in millimetres. `age` has fore, frown, crow, bags, naso, mouth, neck from 0 to 1."""
    h = np.zeros((S, S), "f4"); r = np.random.default_rng(seed)
    def line(points, wide, deep, lip=0.35):
        p = np.array([points[0], *points, points[-1]], "f"); path = []
        for i in range(1, len(p) - 2):
            a, b, c, d = p[i - 1:i + 3]; path += [0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in np.linspace(0, 1, 26, endpoint=False)]
        path = np.array(path); n = len(path); path += np.cumsum(r.normal(0, 0.28, (n, 2)), 0) - np.linspace(0, 1, n)[:, None] * 0; pad = int(wide * 6 + 4); x0, y0 = np.maximum(path.min(0) - pad, 0).astype(int); x1, y1 = np.minimum(path.max(0) + pad, S - 1).astype(int); gx, gy = X[y0:y1, x0:x1], Y[y0:y1, x0:x1]; best = np.full(gx.shape, 1e9, "f4"); size = np.zeros(gx.shape, "f4")
        for i, (x, y) in enumerate(path):
            t = i / (n - 1); d = (gx - x) ** 2 + (gy - y) ** 2; m = d < best; best[m] = d[m]; size[m] = math.sin(math.pi * min(1, max(0, 0.04 + 0.92 * t))) ** 0.6 * (0.75 + 0.25 * math.sin(i * 0.9 + x))
        d = np.sqrt(best); h[y0:y1, x0:x1] += deep * size * (lip * np.exp(-((d - 2.3 * wide) / (1.5 * wide)) ** 2) - np.exp(-(d / wide) ** 2))
    both = lambda pts, *a: (line(pts, *a), line([(2 * MID - x, y + r.uniform(-4, 4)) for x, y in pts], *a))
    g = age.get
    if g("fore"):
        for y, x0, x1, k in ((372, 880, 1180, 0.7), (408, 840, 1210, 1.0), (440, 860, 1190, 0.8), (466, 900, 1130, 0.5)): line([(x0, y + 6), (x0 + (x1 - x0) * 0.25, y - 4), (MID, y + r.uniform(0, 6)), (x0 + (x1 - x0) * 0.75, y - 3), (x1, y + 7)], 4.0, 0.42 * k * age["fore"])
    if g("frown"): line([(996, 468), (1000, 500), (1004, 540)], 3.6, 0.5 * age["frown"]); line([(1052, 474), (1048, 505), (1046, 536)], 3.6, 0.36 * age["frown"]); line([(985, 556), (MID, 562), (1062, 555)], 3.2, 0.3 * age["frown"])
    if g("crow"):
        for pts, k in ((((818, 580), (790, 562), (757, 548)), 0.8), (((816, 590), (785, 588), (748, 586)), 1.0), (((818, 602), (790, 612), (756, 626)), 0.9), (((826, 616), (804, 634), (776, 658)), 0.6)): both(pts, 2.8, 0.34 * k * age["crow"])
    if g("bags"):
        both([(938, 598), (915, 624), (878, 636), (842, 624)], 4.0, 0.36 * age["bags"], 0.5); both([(940, 612), (915, 652), (872, 666), (828, 648)], 7.5, 0.60 * age["bags"], 0.6); both([(922, 566), (898, 540), (868, 536), (834, 558)], 3.0, 0.3 * age["bags"])
    if g("naso"): both([(958, 688), (934, 722), (912, 770), (900, 824)], 7.0, 0.85 * age["naso"], 0.55)
    if g("mouth"): both([(914, 838), (902, 868), (898, 908)], 5.0, 0.6 * age["mouth"], 0.5); line([(962, 912), (MID, 902), (1084, 912)], 6.0, 0.4 * age["mouth"]); [line([(x, 772), (x + (x - MID) * 0.02, 790)], 2.0, 0.15 * age["mouth"]) for x in range(960, 1092, 13)]
    if g("neck"): [line([(740, y + 16), (880, y + 4), (MID, y - 4), (1170, y + 5), (1306, y + 18)], 6.0, 0.7 * age["neck"] * k) for y, k in ((1120, 1.0), (1176, 0.8), (1236, 0.6))]
    return h


def jaw():
    """Where a beard grows."""
    low = step(np.hypot((X - MID) / 330, (Y - 1010) / 175), 1.05, 0.75); lip = np.exp(-((X - MID) / 100) ** 4 - ((Y - 772) / 26) ** 4); chin = np.exp(-((X - MID) / 120) ** 4 - ((Y - 940) / 70) ** 4); side = step(np.abs(X - MID), 250, 330) * step(np.abs(X - MID), 470, 400) * step(Y, 700, 800) * step(Y, 1080, 980); mouth = 1 - step(np.exp(-((X - MID) / 100) ** 2 - ((Y - 832) / 36) ** 2), 0.25, 0.5)
    return np.clip(np.maximum(np.maximum(low, lip), np.maximum(chin, side)) * mouth, 0, 1) * (0.35 + 0.65 * step(Y - 0.22 * np.abs(X - MID), 740, 860))


def skin(maps, seed, tone=None, hair=None, bald=False, cloth=None, age={}, lips=0.55, cold=0.5, dirt=0.5, tired=0.6, even=0.35, shine=0.5, shadow=0.0, line=0, ears=True):
    """The maps of a head, all 0..1: colour (linear), roughness, height in millimetres, how much light goes under the skin, where hair grows, and the way it lies.

    `tone` is the skin by daylight, `hair` its colour, `cloth` the colour of a headscarf that the photograph wears."""
    src = kit.read(maps["color"])[..., :3]; c = kit.linear(src).astype("f4"); l = lum(c); lit = l > 0.003
    cheeks = np.concatenate([q.reshape(-1, 3) for q in (c[660:760, 720:800], c[660:760, 1246:1326], c[380:440, 960:1090])]); mid = np.median(cheeks, 0); chroma = lambda q: q / np.maximum(q.sum(-1, keepdims=True), 1e-4)
    away = np.abs(np.log(np.maximum(l, 0.002) / lum(mid))) * 0.55 + np.abs(chroma(c) - chroma(mid)).sum(-1) * 3.2; fine = l - blur(l, 5); rough_ = np.sqrt(np.maximum(blur(fine ** 2, 14), 0)) / lum(mid)
    hairy = not (bald or cloth); face = step(np.hypot((X - MID) / 335, (Y - 720) / 330), 0.94, 1.12); under = 1 - step(Y, 900, 960) * step(np.abs(X - MID), 520, 430)
    grows = step(blur(away * 0.8 + rough_ * 3.4, 7), 0.34, 0.60) * face * under * lit * (Y < 1290) if not (bald or cloth) else np.zeros((S, S), "f4")
    grows = np.maximum(grows, step(blur(grows, 34), 0.50, 0.70) * lit * (Y < 700)) if hairy else grows   # a bright parting is no bald patch
    if hairy: grows = np.maximum(grows, step(np.hypot((X - MID) / 300, (Y - 700) / 373), 1.20, 1.34) * (Y < 640) * lit)   # the scalp is hair, also where it shines
    if line: grows = grows * step(np.hypot((X - MID) / 255, (Y - 640) / (640 - line)), 0.95, 1.05)
    if ears: grows = grows * (1 - step(spot(500, 690, 70, 105), 0.35, 0.6))
    grows = grows * step(blur(grows, 16) + 0.55 * (clouds(seed + 13, 34, 4, 0.8) - 0.5), 0.36, 0.78); veil = np.zeros((S, S), "f4")
    if cloth: sat = 1 - c.min(-1) / np.maximum(c.max(-1), 1e-3); veil = step(blur(sat, 3), 0.30, 0.20) * face * lit
    flat = 1 - grows * 0.999
    goal = np.array(kit.rgb(tone), "f4") if tone else mid * min(1.0, 0.26 / lum(mid)); by = goal / mid; own = c * by; ratio = np.maximum(l / lum(mid), 0.002)
    # the photographer's light and the make-up go, the skin itself stays
    slow = blur(np.where(lit, np.minimum(ratio, 1.6), 1), 60); own = own * (1 / np.clip(slow, 0.6, 1.5) ** (0.55 * flat))[..., None]
    pale = goal * np.clip(ratio, 0, 1.5)[..., None]; own = own + (pale - own) * even
    mouth = spot(MID, 832, 92, 46, False); mouth = step(mouth, 0.18, 0.55); red = own * 0.42 + 0.58 * goal * np.array([0.92, 0.66, 0.62], "f4") * np.clip(l / np.median(l[810:850, 960:1086]), 0.3, 1.3)[..., None]; own = own + (red - own) * (mouth * lips)[..., None]
    chill = np.clip(0.9 * spot(MID, 695, 62, 60, False) + 0.75 * spot(735, 720, 95, 80) + 0.5 * spot(MID, 985, 80, 50, False) + 0.9 * spot(500, 690, 90, 130), 0, 1) * (0.55 + 0.9 * (clouds(seed + 1, 260, 40) - 0.2)); own = own * (1 - (chill * cold)[..., None] * np.array([0.02, 0.32, 0.30], "f4"))
    hollow = np.clip(spot(885, 632, 62, 30) + 0.7 * spot(948, 588, 26, 34) + 0.35 * spot(880, 540, 66, 26), 0, 1); own = own * (1 - (hollow * tired)[..., None] * np.array([0.34, 0.46, 0.38], "f4"))
    sun = clouds(seed + 2, 420, 60, 1.6); own = own * (1 - 0.20 * (step(sun, 0.45, 0.75))[..., None] * np.array([0.35, 0.9, 1.0], "f4"))
    height = folds(age, seed); deep = step(-height, 0.05, 0.45); own = own * (1 - 0.40 * deep)[..., None]
    smear = step(clouds(seed + 3, 380, 26, 1.5) + 0.12 * (spot(MID, 400, 260, 90, False) + spot(700, 800, 110, 160)), 0.42, 0.95) * (0.65 + 0.5 * clouds(seed + 4, 60, 6, 0.9)); wipe = np.zeros((S, S), "f4"); hand = np.random.default_rng(seed + 9)
    for x, y in ((700, 760), (1330, 730), (960, 420), (1120, 930)):
        if hand.random() > 0.75: continue
        x, y, ang, long = x + hand.uniform(-40, 40), y + hand.uniform(-40, 40), hand.uniform(-0.9, 0.9), hand.uniform(55, 110); u, v = (X - x) * math.cos(ang) + (Y - y) * math.sin(ang), (Y - y) * math.cos(ang) - (X - x) * math.sin(ang); wipe = np.maximum(wipe, np.exp(-(u / long) ** 4 - (v / 20) ** 2) * (0.45 + 0.55 * clouds(int(x), 70, 5, 1.0)))
    speck = step(clouds(seed + 10, 16, 5, 0.3), 0.80, 0.90) * step(clouds(seed + 11, 300, 40), 0.40, 0.75); soot = np.clip(0.62 * smear + 0.75 * wipe + 0.55 * speck, 0, 1) * dirt * face * (1 - 0.8 * mouth); own = own * (1 - 0.58 * soot)[..., None] + np.array([0.010, 0.0085, 0.007], "f4") * (0.6 * soot)[..., None]
    if shadow: own = own * (1 - (0.42 * shadow * jaw() * (0.6 + 0.6 * clouds(seed + 12, 26, 5, 0.4)))[..., None] * np.array([1.0, 0.92, 0.80], "f4"))
    line = blur(np.clip(-(l - blur(l, 9)) / lum(mid), 0, 1), 1.2); own = own * (1 - 0.30 * dirt * np.clip(line * 5, 0, 1) * flat)[..., None]
    if hair is not None: k = np.clip(l / max(float(np.median(l[grows > 0.7])) if (grows > 0.7).any() else 0.1, 0.01), 0.2, 1.7) ** 0.7; mane = np.array(kit.rgb(hair), "f4") * k[..., None]
    else: mane = c * min(1.0, 0.16 / max(float(np.median(l[grows > 0.7])) if (grows > 0.7).any() else 0.1, 0.01)) if (grows > 0.7).any() else c
    own = own + (mane - own) * (np.maximum(blur(grows, 7), 0) ** 1.4)[..., None]
    if cloth: own = own + (np.array(kit.rgb(cloth), "f4") * np.clip(l / max(float(np.median(l[veil > 0.7])), 0.01), 0.3, 1.3)[..., None] * (0.7 + 0.5 * clouds(seed + 5, 300, 20))[..., None] - own) * veil[..., None]
    photo = np.clip((l - blur(l, 5)) / np.maximum(blur(l, 5), 0.01), -0.5, 0.5); pores = clouds(seed + 6, 11, 4, 0.2) - 0.5; oily = np.clip(spot(MID, 640, 60, 130, False) + spot(MID, 410, 190, 60, False) + 0.6 * spot(800, 690, 90, 60) + 0.6 * spot(MID, 980, 70, 40, False), 0, 1)
    height = height + 0.30 * blur(photo, 0.7) * (1 - 0.6 * grows) + 0.050 * pores * (0.5 + 0.8 * oily) * (1 - mouth)
    rough = 0.56 - 0.20 * shine * oily - 0.12 * shine * step(clouds(seed + 7, 160, 18), 0.5, 0.8) + 0.16 * (clouds(seed + 8, 14, 4, 0.2) - 0.5) + 0.22 * soot; rough = rough + (0.40 - rough) * mouth; rough = np.clip(rough + (0.75 - rough) * np.maximum(grows, veil), 0.2, 0.95)
    way = blur(l, 1.6); gy, gx = np.gradient(way); sxx, syy, sxy = blur(gx * gx, 9), blur(gy * gy, 9), blur(gx * gy, 9); lay = 0.5 * np.arctan2(2 * sxy, sxx - syy) + math.pi / 2; sure = np.hypot(sxx - syy, 2 * sxy) / np.maximum(sxx + syy, 1e-12)
    dark = np.clip(1 - l / np.maximum(blur(np.where(lit, l, lum(mid)), 34), 1e-3), 0, 1)
    return dict(colour=np.clip(own, 0.002, 0.9), rough=rough, height=height, mane=np.clip(mane, 0.002, 0.8), under=np.clip(1 - np.maximum(np.maximum(grows, veil), 0.75 * mouth), 0, 1), grows=grows, lay=lay, sure=sure, dark=dark, goal=goal)


def eye(seed, iris="#5b4a33", red=0.5, pale=1.0):
    """An eye without the photographer's windows in it: iris at (539, 1909), 35 pixels wide."""
    r = np.random.default_rng(seed); d = np.hypot(X - 539, Y - 1909.5); a = np.arctan2(Y - 1909.5, X - 539); t = np.zeros((S, S, 3), "f4"); m = np.s_[1640:2048, 380:760]; d, a = d[m], a[m]; h, w = d.shape
    n = clouds(seed, 40, 4, 0.8)[m]; vein = np.abs(clouds(seed + 1, 120, 7, 1.3)[m] - 0.5); vein = step(vein, 0.022, 0.0) * step(d, 45, 80); white = pale * np.array([0.235, 0.205, 0.182], "f4") * (1 - 0.25 * step(d, 60, 120))[..., None]; white = white * (1 - (red * (0.30 * step(d, 40, 105) + 0.55 * vein))[..., None] * np.array([0.15, 1.0, 0.95], "f4")) * (0.93 + 0.14 * n)[..., None]
    q = np.sum([r.uniform(0.3, 1) * np.sin(a * f + r.uniform(0, 6.28) + 0.05 * d) for f in (9, 14, 23, 37, 52, 71)], 0) / 2.2; base = np.array(kit.rgb(iris), "f4"); ring = d / 35.0; body = base * (1.0 + 0.55 * q * step(ring, 0.30, 0.6) + 0.7 * np.exp(-((ring - 0.50) / 0.13) ** 2) - 0.35 * step(ring, 0.66, 1.0))[..., None] * 0.62
    c = white + (body - white) * step(ring, 1.06, 0.94)[..., None]; c = c * (1 - 0.85 * np.exp(-((ring - 1.0) / 0.10) ** 2))[..., None]; c = c + (np.array([0.004, 0.004, 0.005], "f4") - c) * step(ring, 0.40, 0.34)[..., None]
    t[m] = np.clip(c, 0.002, 0.9); return t


def picture(name, a, data=False):
    """A map for the shader. Colours come in linear."""
    a = a if a.ndim == 3 else np.repeat(a[..., None], 3, 2); i = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=False, float_buffer=True); i.colorspace_settings.name = "Non-Color" if data else "Linear Rec.709"; px = np.ones((a.shape[0], a.shape[1], 4), "f4"); px[..., :3] = a[::-1]; i.pixels.foreach_set(px.ravel()); i.update(); return i


def put_on(b, maps, got, look, seed):
    """Gives the head its skin and the eyes a cornea. The cards of painted hair go."""
    m = b.mats["head"]; n = m.node_tree; n.nodes.clear(); t = kit.Tree(m); out = n.nodes.new("ShaderNodeOutputMaterial"); p = n.nodes.new("ShaderNodeBsdfPrincipled"); n.links.new(p.outputs[0], out.inputs[0]); uv = t.node("UVMap")
    def img(name, a, data=False, i=None): q = n.nodes.new("ShaderNodeTexImage"); q.image = i or picture(name, a, data); n.links.new(uv, q.inputs[0]); return q.outputs[0]
    t.put(p.inputs["Base Color"], img("colour", got["colour"])); t.put(p.inputs["Roughness"], img("rough", got["rough"], True))
    p.subsurface_method = "RANDOM_WALK"; t.put(p.inputs["Subsurface Weight"], img("under", got["under"], True)); p.inputs["Subsurface Radius"].default_value = (1.0, 0.36, 0.20); p.inputs["Subsurface Scale"].default_value = 0.0042; p.inputs["IOR"].default_value = 1.42; p.inputs["Specular IOR Level"].default_value = 0.42
    p.inputs["Coat Weight"].default_value = 0.10 * look.get("shine", 0.5); p.inputs["Coat Roughness"].default_value = 0.24; p.inputs["Sheen Weight"].default_value = 0.05; p.inputs["Sheen Roughness"].default_value = 0.4
    old = bpy.data.images.load(str(maps["normal"]), check_existing=True); old.colorspace_settings.name = "Non-Color"; nm = n.nodes.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = 0.8; n.links.new(img("", None, i=old), nm.inputs[1])
    bump = t.node("Bump", Strength=1.0, Distance=0.001, Height=img("height", got["height"], True), Normal=nm.outputs[0]); t.put(p.inputs["Normal"], bump); t.put(p.inputs["Coat Normal"], bump)
    e = bpy.data.materials.new("eye"); e.use_nodes = True; q = kit.principled(e); u = kit.Tree(e); g = e.node_tree.nodes.new("ShaderNodeTexImage"); g.image = picture("iris", eye(seed, look.get("iris", "#4a3a28"), look.get("tired", 0.6), look.get("white", 1.0))); e.node_tree.links.new(u.node("UVMap"), g.inputs[0]); e.node_tree.links.new(g.outputs[0], q.inputs["Base Color"])
    q.inputs["Roughness"].default_value = 0.30; q.inputs["Coat Weight"].default_value = 1.0; q.inputs["Coat Roughness"].default_value = 0.02; q.inputs["Coat IOR"].default_value = 1.45; q.inputs["Subsurface Weight"].default_value = 0.0
    me = b.mesh.data; me.materials.append(e); at = len(me.materials) - 1; head = me.materials.find(m.name); uvs = np.empty(len(me.loops) * 2, "f"); me.uv_layers.active.data.foreach_get("uv", uvs); uvs = uvs.reshape(-1, 2) * S; uvs[:, 1] = S - uvs[:, 1]
    for f in me.polygons:
        if f.material_index == head: q_ = uvs[list(f.loop_indices)].mean(0); f.material_index = at if 415 < q_[0] < 722 and q_[1] > 1715 else head
    if "glasses" in b.mats:
        k = b.mats["glasses"]; n = k.node_tree; n.nodes.clear(); u = kit.Tree(k); i = n.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(str(next(Path(maps["color"]).parent.glob("*_glasses_opacity_color.png")))); i.image.alpha_mode = "CHANNEL_PACKED"; n.links.new(u.node("UVMap"), i.inputs[0])
        clear, shine, frame = (n.nodes.new("ShaderNodeBsdf" + q) for q in ("Transparent", "Glossy", "Principled")); clear.inputs[0].default_value = (0.90, 0.93, 0.92, 1); shine.inputs["Roughness"].default_value = 0.03; frame.inputs["Base Color"].default_value = (0.035, 0.030, 0.026, 1); frame.inputs["Metallic"].default_value = 0.7; frame.inputs["Roughness"].default_value = 0.35
        lens, whole, out = n.nodes.new("ShaderNodeMixShader"), n.nodes.new("ShaderNodeMixShader"), n.nodes.new("ShaderNodeOutputMaterial"); lens.inputs[0].default_value = 0.07
        for a_, b_ in ((clear.outputs[0], lens.inputs[1]), (shine.outputs[0], lens.inputs[2]), (u.ramp(i.outputs[1], 0.4, 0.6), whole.inputs[0]), (lens.outputs[0], whole.inputs[1]), (frame.outputs[0], whole.inputs[2]), (whole.outputs[0], out.inputs[0])): n.links.new(a_, b_)
    if "opacity" in b.mats:
        k = kit.principled(b.mats["opacity"]); gone = kit.Tree(b.mats["opacity"]); [b.mats["opacity"].node_tree.links.remove(l) for l in list(k.inputs["Alpha"].links)]; k.inputs["Alpha"].default_value = 0.0
    return e


# ---------------------------------------------------------------- strands

class Ground:
    """The posed surface of the head on which hair grows."""

    def __init__(self, b, extra=()):
        dg = bpy.context.evaluated_depsgraph_get(); o = b.mesh.evaluated_get(dg); me = o.to_mesh(); me.calc_loop_triangles(); n = len(me.loop_triangles); W = np.array(b.mesh.matrix_world)
        co = _co(me.vertices, len(me.vertices)); co = co @ W[:3, :3].T + W[:3, 3]; tri = np.empty(n * 3, "i"); me.loop_triangles.foreach_get("vertices", tri); loops = np.empty(n * 3, "i"); me.loop_triangles.foreach_get("loops", loops); mat = np.empty(n, "i"); me.loop_triangles.foreach_get("material_index", mat); uv = np.empty(len(me.loops) * 2, "f"); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2) * S; uv[:, 1] = S - uv[:, 1]; vn = np.empty(len(me.vertices) * 3, "f"); me.vertex_normals.foreach_get("vector", vn); vn = vn.reshape(-1, 3) @ W[:3, :3].T
        head = next(i for i, s in enumerate(b.mesh.material_slots) if s.material == b.mats["head"]); keep = np.where(mat == head)[0]; tri = tri.reshape(-1, 3)[keep]; loops = loops.reshape(-1, 3)[keep]; self.P, self.U, self.V = co[tri], uv[loops], vn[tri]; o.to_mesh_clear()
        e1, e2 = self.P[:, 1] - self.P[:, 0], self.P[:, 2] - self.P[:, 0]; d1, d2 = self.U[:, 1] - self.U[:, 0], self.U[:, 2] - self.U[:, 0]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; det = np.where(np.abs(det) < 1e-6, 1e-6, det); self.du = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]; self.dv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]; c = np.cross(e1, e2); self.area = np.linalg.norm(c, axis=1) / 2; self.N = c / np.maximum(self.area[:, None] * 2, 1e-12)
        self.tree = BVHTree.FromPolygons(co.tolist(), tri.tolist()); flat = np.dstack([self.U, np.zeros(self.U.shape[:2] + (1,))]).reshape(-1, 3); self.flat = BVHTree.FromPolygons(flat.tolist(), np.arange(len(flat)).reshape(-1, 3).tolist())
        self.over = []
        for x in extra:
            if x.hide_render or x.type not in ("MESH", "CURVE"): continue
            ev = x.evaluated_get(dg); m = ev.to_mesh(); m.calc_loop_triangles(); w = np.array(x.matrix_world); v = _co(m.vertices, len(m.vertices)) @ w[:3, :3].T + w[:3, 3]; f = np.empty(len(m.loop_triangles) * 3, "i"); m.loop_triangles.foreach_get("vertices", f); ev.to_mesh_clear()
            if len(f): self.over.append((x.name.split(".")[0], v, f.reshape(-1, 3), BVHTree.FromPolygons(v.tolist(), f.reshape(-1, 3).tolist())))

    def scatter(self, n, where, rnd):
        """Roots by area, kept where the map `where` lets them: triangles and their weights."""
        q = self.area.astype("f8"); f = rnd.choice(len(self.P), n * 6, p=q / q.sum()); a, b = rnd.random((2, len(f))); s = a + b > 1; a[s], b[s] = 1 - a[s], 1 - b[s]; w = np.stack([1 - a - b, a, b], 1); uv = np.einsum("ij,ijk->ik", w, self.U[f]); k = rnd.random(len(f)) < look_up(where, uv); f, w = f[k][:n], w[k][:n]; return f, w

    def at(self, points):
        """Triangles and weights under places of the map."""
        f, w = [], []
        for x, y in points: loc, _, i, _ = self.flat.find_nearest(Vector((x, y, 0))); a, b, c = self.U[i]; m = np.array([[a[0], b[0], c[0]], [a[1], b[1], c[1]], [1, 1, 1]]); q = np.linalg.lstsq(m, np.array([loc.x, loc.y, 1]), rcond=None)[0]; f.append(i); w.append(np.clip(q, 0, 1) / max(np.clip(q, 0, 1).sum(), 1e-6))
        return np.array(f), np.array(w)

    def place(self, f, w): n = np.einsum("ij,ijk->ik", w, self.V[f]); return np.einsum("ij,ijk->ik", w, self.P[f]), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), np.einsum("ij,ijk->ik", w, self.U[f])

    def bare(self, p, n, reach=0.06):
        """Which roots have nothing over them."""
        ok = np.ones(len(p), bool)
        for i, (a, d) in enumerate(zip(p, n)): ok[i] = not any(t.ray_cast(Vector(a + d * 0.0006), Vector(d), reach)[0] for _, _, _, t in self.over)
        return ok


def look_up(a, uv): return a[np.clip(uv[:, 1].astype(int), 0, S - 1), np.clip(uv[:, 0].astype(int), 0, S - 1)]
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def grow(g, f, w, got, length, steps, prefer, rnd, follow=0.7, lift=(0.0, 0.001), wild=0.10, stand=0.0):
    """Strands that creep over the skin. `prefer(p)` says where hair wants to go, the photograph bends it, `lift` raises roots and tips, `stand` lets them point outwards."""
    p, n, uv = g.place(f, w); m = len(p); L = np.asarray(length, "f") * np.ones(m); out = np.empty((m, steps, 3), "f"); up = rnd.uniform(0, 1, m) ** 2; base, d = p.copy(), None; kink = rnd.normal(0, wild, (m, 3)); out[:, 0] = p - n * 0.0006
    for i in range(1, steps):
        ang = look_up(got["lay"], uv); way = unit(g.du[f] * np.cos(ang)[:, None] + g.dv[f] * np.sin(ang)[:, None]); want = prefer(base); want = unit(want - n * (want * n).sum(1, keepdims=True)); s = np.sign((way * want).sum(1)); k = follow * look_up(got["sure"], uv) ** 0.5
        e = unit(want * (1 - k)[:, None] + way * (s * k)[:, None] + kink + rnd.normal(0, wild * 0.5, (m, 3))); d = e if d is None else unit(d * 0.55 + e * 0.45); base = base + d * (L / (steps - 1))[:, None]
        for j in range(m):
            loc, nor, idx, _ = g.tree.find_nearest(Vector(base[j]))
            if loc is not None: base[j] = loc; f[j] = idx; n[j] = n[j] * 0.5 + np.array(nor) * 0.5
        n = unit(n); uv = _uv(g, f, base); t = i / (steps - 1); out[:, i] = base + n * ((lift[0] + (lift[1] - lift[0]) * t) * (0.25 + 1.5 * up) + stand * t * L)[:, None]
    return out


def _uv(g, f, p):
    a, b, c = g.P[f, 0], g.P[f, 1], g.P[f, 2]; v0, v1, v2 = b - a, c - a, p - a; d00, d01, d11, d20, d21 = ((x * y).sum(1) for x, y in ((v0, v0), (v0, v1), (v1, v1), (v2, v0), (v2, v1))); q = np.maximum(d00 * d11 - d01 * d01, 1e-18); v, w = (d11 * d20 - d01 * d21) / q, (d00 * d21 - d01 * d20) / q
    return g.U[f, 0] * (1 - v - w)[:, None] + g.U[f, 1] * v[:, None] + g.U[f, 2] * w[:, None]


def tuft(P, rnd, every=22, k=0.6, curl=0.0, wave=0.02):
    """Strands lean towards a leader of their lock, and locks may curl."""
    m, s, _ = P.shape; lead = rnd.choice(m, max(1, m // every), replace=False); tree = KDTree(len(lead))
    for i, j in enumerate(lead): tree.insert(Vector(P[j, 0]), i)
    tree.balance(); near = np.array([tree.find(Vector(p))[1] for p in P[:, 0]]); t = np.linspace(0, 1, s)[None, :, None]; boss = P[lead][near]; keep = (P[:, :1] - boss[:, :1]) * (1 - 0.75 * t); P = P + (boss + keep - P) * (k * t ** 1.2 * rnd.uniform(0.4, 1.0, (m, 1, 1)))
    if curl:
        a = unit(np.gradient(P, axis=1)); u = unit(np.cross(a, rnd.normal(size=(len(lead), 1, 3))[near])); v = np.cross(a, u); run = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)[..., None]; ph = rnd.uniform(0, 6.28, (len(lead), 1, 1))[near] + rnd.normal(0, 0.35, (m, 1, 1)); q = run / (wave * rnd.uniform(0.8, 1.25, (len(lead), 1, 1))[near]) * 2 * math.pi + ph; r = curl * np.minimum(1, t * 3) * rnd.uniform(0.6, 1.2, (len(lead), 1, 1))[near]; P = P + (u * np.cos(q) + v * np.sin(q)) * r - (u * np.cos(ph) + v * np.sin(ph)) * r
    return P


def strands(name, P, colour, thick=0.00005, rough=0.32, tip=0.25):
    """Curves with a colour of their own each."""
    m, s, _ = P.shape; c = bpy.data.hair_curves.new(name); c.add_curves([s] * m); c.position_data.foreach_set("vector", P.astype("f").ravel()); t = np.linspace(0, 1, s); r = np.broadcast_to(np.asarray(thick, "f").reshape(-1, 1) * np.ones((m, 1)) * (1 - (1 - tip) * t ** 2)[None], (m, s))
    a = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", np.ascontiguousarray(r, "f").ravel()); a = c.attributes.new("tint", "FLOAT_COLOR", "CURVE"); q = np.ones((m, 4), "f"); q[:, :3] = colour; a.data.foreach_set("color", q.ravel())
    k = bpy.data.materials.new(name); k.use_nodes = True; n = k.node_tree; n.nodes.clear(); h = n.nodes.new("ShaderNodeBsdfHairPrincipled"); o = n.nodes.new("ShaderNodeOutputMaterial"); g = n.nodes.new("ShaderNodeAttribute"); g.attribute_name = "tint"; h.parametrization = "COLOR"; n.links.new(g.outputs[0], h.inputs["Color"]); h.inputs["Roughness"].default_value = rough; h.inputs["Radial Roughness"].default_value = 0.6; h.inputs["IOR"].default_value = 1.36; n.links.new(h.outputs[0], o.inputs[0]); c.materials.append(k); x = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(x); print("STRANDS", name, m, "x", s, flush=True); return x


def hair(g, got, rnd, up, front, crown, n=22000, long=0.05, style="back", lift=(0.0005, 0.003), curl=0.0, wave=0.02, locks=22, k=0.55, wild=0.10, follow=0.7, stand=0.0, thick=0.00005, stray=0.03, knot=None, low=False, wet=0.0):
    """The hair of the head. `style`: back (to a knot, `low` in the neck), down (from the crown), out (away from the crown), swept (down and back)."""
    f, w = g.scatter(n, got["grows"], rnd); p, nor, uv = g.place(f, w); ok = g.bare(p, nor); f, w = f[ok], w[ok]
    if len(f) < 40: print("no hair"); return
    p, nor, uv = g.place(f, w); knot = crown - front * 0.10 - up * (0.17 if low else 0.05) if knot is None else knot
    prefer = {"back": lambda q: knot - q, "down": lambda q: unit(q - crown) + 0.25 * (-up), "out": lambda q: unit(q - crown), "swept": lambda q: unit(q - crown) * 0.7 - front * 0.55 - up * 0.30}[style]; m = len(f); L = long * rnd.uniform(0.55, 1.15, m); c = look_up(got["mane"], uv); far = rnd.random(m) < stray
    P = grow(g, f, w, got, L * np.where(far, 1.25, 1.0), 9, prefer, rnd, follow, lift, wild, stand); P = tuft(P, rnd, locks, k, curl, wave)
    if far.any(): t = np.linspace(0, 1, 9)[None, :, None] ** 1.6; P[far] += (unit(nor[far] + rnd.normal(0, 0.6, (far.sum(), 3))) * rnd.uniform(0.004, 0.022, (far.sum(), 1)))[:, None] * t
    strands("hair", P, np.clip(c * (1 - 0.5 * wet) * rnd.uniform(0.65, 1.5, (m, 1)) * rnd.normal(1, 0.05, (m, 3)), 0.003, 0.8), thick * rnd.uniform(0.7, 1.2, m) * np.where(far, 0.7, 1.0), 0.32 - 0.14 * wet)


def brows(g, got, rnd, up, front, side, colour, n=900, long=0.009, thick=0.00005):
    shape = np.maximum(np.exp(-((X - 882) / 122) ** 4 - ((Y - 512) / 34) ** 4), np.exp(-((X - 2 * MID + 882) / 122) ** 4 - ((Y - 512) / 34) ** 4)); where = np.clip(got["dark"] * 5 - 0.25, 0, 1) * step(shape, 0.1, 0.4); chance = where.ravel().astype("f8")
    if chance.sum() < 200: print("no brows"); return
    q = rnd.choice(S * S, n, p=chance / chance.sum()); f, w = g.at(np.stack([q % S + rnd.random(n), q // S + rnd.random(n)], 1)); p, nor, uv = g.place(f, w); ok = g.bare(p, nor); f, w, p, uv = f[ok], w[ok], p[ok], uv[ok]
    if len(f) < 20: print("no brows"); return
    s = np.sign(uv[:, 0] - MID)[:, None]; inner = np.clip(1 - np.abs(uv[:, 0] - MID) / 175, 0, 1)[:, None]; way = side * s * (1 - 0.7 * inner) + up * (0.30 + 0.9 * inner); P = grow(g, f, w, got, long * rnd.uniform(0.5, 1.15, len(f)), 6, lambda q: way, rnd, 0.55, (0.0002, 0.0012), 0.12, 0.10); strands("brows", P, np.array(colour) * rnd.uniform(0.6, 1.4, (len(f), 1)), thick * rnd.uniform(0.7, 1.2, len(f)), tip=0.1)


def lashes(g, rnd, up, front, side, colour, long=0.0075):
    P, C = [], []
    for o in (-1, 1):
        for top, n in ((True, 95), (False, 55)):
            t = rnd.uniform(0.02, 0.96, n); x = (836 if top else 840) + 90 * t; y = 589 - 9 * t - 33 * 4 * t * (1 - t) * 0.92 / 1.0 * 0.95 if top else 591 - 4 * t + 17 * 4 * t * (1 - t); x = x if o < 0 else 2 * MID - x; f, w = g.at(np.stack([x, y], 1)); p, nor, _ = g.place(f, w); L = (long if top else long * 0.45) * rnd.uniform(0.6, 1.1, n) * (1 - 0.45 * np.abs(t - 0.35))
            d = unit(front * 0.9 + up * (0.18 if top else -0.55) + side * o * ((0.42 - t) * 1.5)[:, None] + rnd.normal(0, 0.13, (n, 3))); s = np.linspace(0, 1, 6)[None, :, None]; P.append(p[:, None] - front * 0.0004 + d[:, None] * L[:, None, None] * s + up * (0.55 if top else -0.12) * L[:, None, None] * s ** 2)
    P = np.concatenate(P); strands("lashes", P, np.array(colour) * np.ones((len(P), 1)), 0.000045, tip=0.05)


def beard(g, got, rnd, up, front, colour, n=9000, long=0.0025, grey=0.0, full=False, curl=0.0, thick=0.00005, grey_colour=(0.45, 0.43, 0.40)):
    """Stubble or a beard: chin, jaw, lip, throat. `full` follows what the photograph shows."""
    where = jaw(); where = where * (0.45 + 1.3 * np.clip(blur(got["dark"], 10) * 3, 0, 1)) if full else where * (0.5 + 0.8 * clouds(17, 220, 30)); f, w = g.scatter(n, np.clip(where, 0, 1), rnd); p, nor, uv = g.place(f, w); ok = g.bare(p, nor, 0.03); f, w = f[ok], w[ok]; m = len(f)
    if m < 40: return
    P = grow(g, f, w, got, long * rnd.uniform(0.45, 1.2, m), 7 if full else 4, lambda q: np.broadcast_to(-up + 0.25 * front, q.shape), rnd, 0.6 if full else 0.2, (0.0003, 0.003 if full else 0.0006), 0.22, 0.22 if full else 0.45)
    if full: P = tuft(P, rnd, 14, 0.5, curl, 0.016)
    c = np.array(colour) * rnd.uniform(0.6, 1.4, (m, 1)); old = rnd.random(m) < grey; c[old] = np.array(grey_colour) * rnd.uniform(0.7, 1.3, (old.sum(), 1)); strands("beard", P, c, thick * rnd.uniform(0.7, 1.15, m), tip=0.3)


def fluff(g, rnd, eye_, names=("scarf", "rag", "cap", "beanie", "shawl", "cowl", "hood", "kerchief", "knit"), per=900000, long=0.006, thick=0.00005):
    """Loose fibres on wool, where the eye can see them."""
    for name, v, f, _ in g.over:
        if name not in names: continue
        a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; n = np.cross(b - a, c - a); area = np.linalg.norm(n, axis=1) / 2; n = unit(n); mid = (a + b + c) / 3; look = unit(np.array(eye_) - mid); facing = np.abs((n * look).sum(1)); n = n * np.sign((n * look).sum(1))[:, None]; q = area * (facing < 0.98) * (1.25 - facing)
        m = int(min(40000, per * area.sum() * 0.5))
        if m < 30 or q.sum() <= 0: continue
        i = rnd.choice(len(f), m, p=q.astype("f8") / q.astype("f8").sum()); u, w = rnd.random((2, m)); s = u + w > 1; u[s], w[s] = 1 - u[s], 1 - w[s]; p = a[i] + (b - a)[i] * u[:, None] + (c - a)[i] * w[:, None]; d = unit(n[i] * 0.55 + rnd.normal(0, 0.6, (m, 3))); L = long * (0.35 if name in ("cap", "beanie") else 1) * rnd.uniform(0.3, 1.2, (m, 1, 1)); t = np.linspace(0, 1, 6)[None, :, None]; bend = rnd.normal(0, 0.55, (m, 1, 3)); P = p[:, None] + (d[:, None] * t + bend * t ** 2) * L
        yield name, P, thick * rnd.uniform(0.6, 1.2, m), m

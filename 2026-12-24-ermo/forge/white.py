"""The White's props: `tools/heavy blender -b --factory-startup -P forge/white.py -- [sheet ...] [--draft]`.

Every heliostat turns through the same sixteen poses, so a field of them moves as one."""
import functools, math, random, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import bpy, numpy as np
import kit
from kit import box, cyl, ball, lathe, prism, pipe, cable, grid, paint, rgb, weather, noise3
from mathutils import Euler, Matrix, Vector, noise
import tether as T
from tether import trim, coat, shared, place, flat, strut, welded, truss, glow, dark, black, rubber, rail, ladder, smooth, ph

HORSE, COW = "eaca504567604e879b8ab2cf2763025e", "dfa314a5b6bb4ec6b3fdbdc2ab59cbad"
FOLDER = {HORSE: "000-005", COW: "000-089"}
DAY = rgb("#dfe9f2")


# ---------------------------------------------------------------- surfaces

def white(name="w_white", color="#9a9c99", **k):
    """Paint that was white, chalked by salt."""
    return shared(name, lambda: _salted(coat(color, dict(grime=0.25), **{**dict(rust=0.30, streaks=0.45, scale=0.5, fade=0.2, seed=2), **k}), 0.30))

def _salted(m, k, sat=1.0, gain=1.0):
    """Salt the wind has laid: thin and drawn out on what lies flat, caught in the corners, a breath of it on the walls."""
    t, p = kit.Tree(m), kit.principled(m); at = t.node("NewGeometry", 0); up = t.xyz(t.node("NewGeometry", 1), 2); c = t.source(p.inputs["Base Color"])
    if (sat, gain) != (1.0, 1.0): c = t.node("HueSaturation", Saturation=sat, Value=gain, Color=c)
    blown = t.noise(t.node("Mapping", Vector=at, Rotation=(0, 0, 0.5), Scale=(0.35, 1.9, 1.0)), 2.6, 5.0, 0.6); grain = t.noise(at, 55.0, 3.0, 0.7); corner = t.ramp(t.ao(0.22), 0.92, 0.45)
    top = t.mul(t.ramp(up, 0.45, 0.95), t.ramp(t.math("ADD", t.mul(blown, 0.8), t.mul(grain, 0.25)), 0.67 - 0.6 * k, 0.93 - 0.6 * k)); wall = t.math("ADD", t.mul(corner, 0.45), t.mul(t.ramp(grain, 0.45, 0.75), 0.14))
    cover = t.math("MINIMUM", t.math("ADD", t.mul(top, 0.45 + 0.9 * k), t.mul(wall, 0.4 + k)), 0.88); t.put(p.inputs["Base Color"], t.mix(cover, c, t.mix(grain, (*rgb("#b4aea7"), 1), (*rgb("#d1cbc4"), 1)))); return m
def steel(): return shared("w_steel", lambda: _salted(coat("#6d7274", rust=0.42, streaks=0.35, scale=0.7, seed=4), 0.22))
def concrete(): return shared("w_conc", lambda: _salted(kit.texture("concrete_wall_006", scale=0.35, tint=(0.92, 1.0, 1.08)), 0.22, 0.22, 1.6))
def wood(): return shared("w_wood", lambda: _salted(kit.texture("wood_planks_grey", scale=0.6), 0.3))


def salt(name="w_salt", low="#bab4ad", high="#d7d2cc", brine=0.0):
    """Packed salt, the lightest thing on the flat: warm white, paler where it is thin, stained at the foot. `brine` leaves the pink and yellow lines of dried water."""
    def make():
        m = bpy.data.materials.new(name)
        if not m.node_tree: m.use_nodes = True
        t, p = kit.Tree(m), kit.principled(m); at = t.node("TexCoord", 3); up = t.xyz(t.node("NewGeometry", 1), 2); z = t.xyz(t.node("NewGeometry", 0), 2)
        big, mid, fine = t.noise(at, 0.8, 4.0), t.noise(at, 6.0, 6.0, 0.7), t.noise(at, 38.0, 3.0); crease = t.ramp(t.ao(0.18), 0.90, 0.40); grain = t.node("TexVoronoi", 0, Vector=at, Scale=30.0)
        edge = t.ramp(t.math("SUBTRACT", 1.0, t.node("VectorMath", 1, {"operation": "DOT_PRODUCT"}, _0=t.node("Bevel", props={"samples": 6}, Radius=0.05), _1=t.node("NewGeometry", 1))), 0.004, 0.09)
        c = t.mix(t.ramp(t.math("ADD", t.mul(up, 0.45), t.mul(mid, 0.6)), 0.15, 0.62), (*rgb(low), 1), (*rgb(high), 1)); c = t.mix(t.mul(t.ramp(big, 0.52, 0.70), 0.30), c, (*rgb("#c6beb4"), 1))
        if brine:
            where = t.node("NewGeometry", 0); tide = t.math("ADD", z, t.mul(t.math("SUBTRACT", t.noise(where, 1.3, 4.0, 0.6), 0.5), 0.34)); here = t.ramp(t.noise(where, 0.55, 2.0), 0.42, 0.60)
            for level, wide, color, k in ((0.30, 0.050, "#d0a99c", 0.60), (0.41, 0.026, "#cdb888", 0.60), (0.74, 0.034, "#d3b0a3", 0.45), (1.12, 0.050, "#cfbb8d", 0.50), (1.24, 0.022, "#d0a99c", 0.45), (1.85, 0.045, "#d3b0a3", 0.40)):
                c = t.mix(t.mul(t.mul(t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", tide, level)), wide, wide * 0.3), here), k * brine), c, (*rgb(color), 1))
        c = t.mix(t.mul(edge, 0.6), c, (*rgb("#e4dcd3"), 1)); c = t.mix(t.mul(crease, 0.45), c, (*rgb("#9a918b"), 1))
        c = t.mix(t.mul(t.ramp(t.math("ADD", z, t.mul(t.math("SUBTRACT", mid, 0.5), 0.35)), 0.18, 0.0), 0.34), c, (*rgb("#92867d"), 1))
        bent = t.node("VectorMath", 0, {"operation": "ADD"}, _0=at, _1=t.node("VectorMath", 0, {"operation": "MULTIPLY"}, _0=t.node("TexNoise", 1, Vector=at, Scale=5.0), _1=(0.24, 0.24, 0.24)))
        split = lambda scale, wide: t.ramp(t.node("TexVoronoi", 0, {"feature": "DISTANCE_TO_EDGE"}, Vector=bent, Scale=scale), wide, wide * 0.15)
        crack = t.math("MAXIMUM", t.mul(split(2.1, 0.030), t.ramp(big, 0.40, 0.52)), t.mul(split(6.5, 0.050), t.mul(t.ramp(mid, 0.44, 0.58), 0.6)))
        sand, speck = t.ramp(t.noise(at, 85.0, 2.0), 0.30, 0.70), t.ramp(t.noise(at, 47.0, 4.0, 0.75), 0.63, 0.72)
        c = t.mix(t.mul(crack, 0.62), c, (*rgb("#857a70"), 1)); c = t.mix(t.mul(speck, 0.42), c, (*rgb("#8b857d"), 1))
        g = t.math("ADD", 0.86, t.math("ADD", t.mul(fine, 0.10), t.mul(sand, 0.17))); t.put(p.inputs["Base Color"], t.mix(1.0, c, t.node("CombineColor", _0=g, _1=g, _2=g), "MULTIPLY"))
        t.put(p.inputs["Normal"], t.node("Bump", Strength=0.75, Distance=0.03, Height=t.math("SUBTRACT", t.math("ADD", t.math("ADD", t.mul(mid, 0.8), t.mul(grain, 0.4)), t.mul(sand, 0.22)), t.mul(crack, 0.7)))); m["ao"] = 0.5; return m
    return shared(name, make)


def mirror(seed=0, dirt=0.35, cracked=0.0, whole=False):
    """Silvered glass under dust and salt: haze and flat bands of smoke as this face throws them at the camera, and a cold streak that holds at night. `whole` runs one sky over all facets of a mirror, without a sun."""
    def make():
        m = bpy.data.materials.new("mirror")
        if not m.node_tree: m.use_nodes = True
        t, p = kit.Tree(m), kit.principled(m); own = t.node("TexCoord", 3); n = t.node("NewGeometry", 3 if whole else 1); look = Vector((-1, 1, -math.sqrt(2 / 3))).normalized()
        r = t.node("VectorMath", 0, {"operation": "REFLECT"}, _0=tuple(look), _1=n); bow = t.node("VectorMath", 0, {"operation": "SCALE"}, _0=t.node("VectorMath", 0, {"operation": "SUBTRACT"}, _0=t.node("NewGeometry", 0), _1=(0, 0, 2.9))); t.put(bow.node.inputs[3], 0.17 if whole else 0.085); r = t.node("VectorMath", 0, {"operation": "ADD"}, _0=r, _1=bow)
        height = t.xyz(r, 2); bend = t.noise(r, 1.3, 2.0); band = t.noise(t.node("Mapping", Vector=t.node("VectorMath", 0, {"operation": "ADD"}, _0=r, _1=t.node("CombineXYZ", X=0.0, Y=0.0, Z=t.mul(bend, 0.12))), Scale=(0.8, 0.8, 7.0)), 1.5, 3.0, 0.5); v = t.math("ADD", height, t.mul(t.math("SUBTRACT", band, 0.5), 0.12))
        c = t.mix(t.ramp(v, 0.14, 0.48), (*rgb("#e8d6bc"), 1), (*rgb("#857c86"), 1)); c = t.mix(t.ramp(v, 0.44, 0.84), c, (*rgb("#33323f"), 1)); smoke = t.ramp(band, 0.49, 0.62)
        off = functools.reduce(lambda q, w: t.math("MINIMUM", q, w), [t.node("VectorMath", 1, {"operation": "DISTANCE"}, _0=r, _1=thrown(i)) for i in (0.5, 4.0, 8.0, 12.0)]); disc, halo = t.ramp(off, 0.066, 0.050), t.ramp(off, 0.50, 0.04); halo = t.mul(halo, halo); c = t.mix(t.mul(smoke, 0.60), c, (*rgb("#544e58"), 1)); c = t.mix(t.mul(halo, 0.88), c, (*rgb("#f4d9ae"), 1)); c = t.mix(disc, c, (*rgb("#fffaf0"), 1))
        streak = t.ramp(t.math("ABSOLUTE", t.math("ADD", t.math("SUBTRACT", height, 0.61), t.mul(t.math("SUBTRACT", bend, 0.5), 0.05))), 0.011, 0.002)
        if whole:
            c = t.mix(t.ramp(v, 0.24, 0.52), (*rgb("#958684"), 1), (*rgb("#766c78"), 1)); c = t.mix(t.ramp(v, 0.50, 0.84), c, (*rgb("#2b2a38"), 1)); c = t.mix(t.mul(smoke, 0.55), c, (*rgb("#443f4a"), 1))
            line = t.math("ADD", height, t.mul(t.math("SUBTRACT", bend, 0.5), 0.05)); at = lambda z, w: t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", line, z)), w, w * 0.25); wide = at(0.655, 0.050); streak, disc = t.math("ADD", at(0.44, 0.010), t.mul(wide, 0.22)), 0.0; c = t.mix(t.mul(wide, 0.55), c, (*rgb("#a3a7b3"), 1)); c = t.mix(t.mul(at(0.44, 0.010), 0.7), c, (*rgb("#e2d6c6"), 1))
        mid, fine = t.noise(own, 5.0, 5.0, 0.65), t.noise(own, 36.0, 3.0); foot = t.ramp(t.math("ADD", t.xyz(own, 2), t.mul(t.math("SUBTRACT", mid, 0.5), 0.9)), 0.0, -1.7)
        film = t.math("MINIMUM", t.math("ADD", t.mul(foot, 0.55), t.mul(t.ramp(mid, 0.72 - 0.35 * dirt, 0.80), 0.5)), 0.9); c = t.mix(t.mul(film, 0.8), c, (*rgb("#a9a79d"), 1)); run = t.ramp(t.noise(t.node("Mapping", Vector=own, Scale=(1, 1, 0.06)), 16.0, 3.0), 0.58, 0.72); c = t.mix(t.mul(run, 0.12 if whole else 0.28), c, (*rgb("#6f7271"), 1))
        clear = t.math("SUBTRACT", 1.0, t.mul(film, 0.85))
        if cracked:
            hit = random.Random(seed * 7 + 1); dy, dz = (t.math("SUBTRACT", t.xyz(own, a), q) for a, q in ((1, hit.uniform(-0.35, 0.35)), (2, hit.uniform(-0.4, 0.4)))); far = t.math("SQRT", t.math("ADD", t.math("ADD", t.mul(dy, dy), t.mul(dz, dz)), 0.0004))
            star = t.node("CombineXYZ", X=t.math("MULTIPLY", t.math("ARCTAN2", dy, dz), 2.1), Y=t.math("MULTIPLY", t.math("LOGARITHM", far, 2.718), 0.9), Z=seed * 1.7); gap = t.mul(t.node("TexVoronoi", 0, {"feature": "DISTANCE_TO_EDGE"}, Vector=star, Scale=1.0), far); line = t.math("MAXIMUM", t.ramp(gap, 0.011, 0.004), t.ramp(far, 0.05, 0.025))
            if cracked < 0.6: long = t.node("Mapping", Vector=t.node("VectorMath", 0, {"operation": "ADD"}, _0=own, _1=t.node("CombineXYZ", X=seed * 1.7, Y=t.mul(t.math("SUBTRACT", mid, 0.5), 0.10), Z=0.0)), Rotation=(hit.uniform(0.4, 1.1), 0, 0), Scale=(1.0, 0.55, 1.7)); line = t.ramp(t.node("TexVoronoi", 0, {"feature": "DISTANCE_TO_EDGE"}, Vector=long, Scale=1.25), 0.013, 0.005)
            c = t.mix(t.mul(line, 0.85), c, (*rgb("#33393d"), 1)); clear = t.mul(clear, t.math("SUBTRACT", 1.0, line))
        # The sun stands behind a mirror that faces the camera. The relief looks up, so that the sky in the glass is as bright as the ground.
        t.put(p.inputs["Normal"], t.node("VectorMath", 0, {"operation": "NORMALIZE"}, _0=t.node("VectorMath", 0, {"operation": "ADD"}, _0=r, _1=(0, 0, 2.2))))
        t.put(p.inputs["Base Color"], c); t.put(p.inputs["Emission Color"], (*rgb("#a9cfe0"), 1)); t.put(p.inputs["Emission Strength"], t.mul(clear, t.math("ADD", 0.006, t.math("ADD", t.mul(streak, 0.16 if whole else 0.30), t.mul(disc, 0.12))))); m["ao"] = 0.5; return m
    return shared(f"w_mirror {seed} {dirt} {cracked} {whole}", make)


# ---------------------------------------------------------------- scans

def scan(id, height=None, length=None, rx=0, turn=0):
    """A scanned model, centred, standing on the ground, sized by height or by its longest side."""
    key = f"scan {id}"; base = bpy.data.objects.get(key)
    if not base:
        got = kit.load(kit.objaverse(f"{FOLDER[id]}/{id}", kit.SOURCES / "white" / f"{id}.glb"), join=True); base = got if not isinstance(got, list) else kit.join([o for o in got if o.type == "MESH"], key); base.name = key; co = np.array([v.co[:2] for v in base.data.vertices]); w, e = np.linalg.eigh(np.cov((co - co.mean(0)).T)); base.data.transform(Matrix.Rotation(-math.atan2(e[1, 1], e[0, 1]), 4, "Z"))
    o = kit.copy(base); co = np.array([(Matrix.Rotation(math.radians(rx), 3, "X") @ v.co)[:] for v in list(o.data.vertices)[::7]]); size = co.max(0) - co.min(0)
    return kit.place(o, (0, 0, 0), (rx, 0, turn), 1.0 if not (height or length) else (height / size[2] if height else length / max(size[0], size[1])))


def repaint(o, m):
    o.data.materials.clear(); o.data.materials.append(m)
    for f in o.data.polygons: f.material_index = 0
    return o


def bleach(o, tint=(1.0, 1.0, 1.0), gain=1.0, fade=0.15, **k):
    """Takes the colour out of a scan but keeps its photograph, then lays salt on it."""
    for m in {s.material for s in o.material_slots if s.material}:
        if m.get("bleached"): continue
        t, p = kit.Tree(m), kit.principled(m); c = t.source(p.inputs["Base Color"]); c = t.node("HueSaturation", Saturation=fade, Value=gain, Color=c); t.put(p.inputs["Base Color"], t.mix(1.0, c, (*tint, 1), "MULTIPLY")); m["bleached"] = 1
        if k: weather(m, **k)
    return o


def crusted(o, name):
    """Buries the photograph of an animal under salt; the dark of the hide shows where the crust has fallen off."""
    m = shared(f"w_crust {name}", lambda: next(x.material for x in o.material_slots if x.material).copy())
    if not m.get("crust"):
        t, p = kit.Tree(m), kit.principled(m); at = t.node("NewGeometry", 0); mid, fine, big = t.noise(at, 7.0, 6.0, 0.7), t.noise(at, 40.0, 4.0, 0.7), t.noise(at, 2.2, 3.0); up = t.xyz(t.node("NewGeometry", 1), 2)
        hide = t.mix(1.0, t.node("HueSaturation", Saturation=0.25, Value=0.55, Color=t.source(p.inputs["Base Color"])), (0.95, 1.0, 1.05, 1), "MULTIPLY"); hide = t.mix(0.35, hide, (*rgb("#5b5a57"), 1))
        crust = t.mix(t.ramp(t.math("ADD", t.mul(fine, 0.6), t.mul(mid, 0.5)), 0.35, 0.75), (*rgb("#a49d96"), 1), (*rgb("#d1cac2"), 1)); crust = t.mix(t.mul(t.ramp(t.ao(0.12), 0.95, 0.45), 0.6), crust, (*rgb("#857d75"), 1)); k = t.math("ADD", t.math("ADD", t.mul(mid, 0.55), t.mul(big, 0.45)), t.mul(up, 0.13)); on = t.ramp(k, 0.40, 0.47)
        t.put(p.inputs["Base Color"], t.mix(on, hide, crust)); t.put(p.inputs["Normal"], t.node("Bump", Strength=0.8, Distance=0.03, Height=t.math("ADD", t.mul(on, 0.7), t.math("ADD", t.mul(mid, 0.5), t.mul(fine, 0.35))))); m["crust"] = 1
    return kit.dent(repaint(o, m), 0.025, 6.0, 3)


# ---------------------------------------------------------------- heliostats

N = 16
def aim(i):
    """Azimuth and elevation of the mirror's normal in degrees: a slow closed path, like a tracker with nothing to find."""
    a = 2 * math.pi * i / N; return -62 + 15 * math.cos(a), 33 + 7 * math.sin(a)


def thrown(i):
    """Where a mirror at pose i throws the look of the camera."""
    az, el = (math.radians(v) for v in aim(i)); n = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))); look = Vector((-1, 1, -math.sqrt(2 / 3))).normalized(); return tuple(look - 2 * look.dot(n) * n)


def facets(w, h, nx, nz, seed, missing=(), cracked=(), thin=0.02, gap=0.032, back=False, corners=(), whole=False):
    """Mirror panels in the yz plane that face +X, centred on the origin, each a little out of true."""
    rnd = random.Random(seed); out = []; fw, fh = w / nx, h / nz
    for i in range(nx):
        for j in range(nz):
            if (i, j) in missing: continue
            if (i, j) in corners:
                a, b = fw - gap, fh - gap; rest = prism([(-a / 2, -b / 2), (a * 0.12, -b / 2), (a * 0.02, -b * 0.31), (-a * 0.17, -b * 0.16), (-a * 0.22, b * 0.06), (-a / 2, b * 0.21)], thin, bevel=0, mat=mirror(seed * 10, 0.35)); out += place([rest], (0.07, -w / 2 + fw * (i + 0.5), -h / 2 + fh * (j + 0.5)), (90, 0, 90)); continue
            split = (i, j) in cracked; a, b = fw - gap, fh - gap; pane = [box((thin, a, b), (0, 0, -b / 2), bevel=0.004, mat=mirror(seed * 10 + (1 + i * nz + j if split else 0), 0.35, (0.9, 0.5)[(i + j + seed) % 2] if split else 0.0, whole))]; rim = shared("w_rim", lambda: paint("rim", rgb("#cfd3cc"), glow=0.05, vary=0))
            pane += [box((thin + 0.006, a, 0.018), (0, 0, z), bevel=0, mat=rim) for z in (-b / 2, b / 2 - 0.018)] + [box((thin + 0.006, 0.018, b), (0, y, -b / 2), bevel=0, mat=rim) for y in (-a / 2 + 0.009, a / 2 - 0.009)] + ([box((0.012, a, b), (-0.018, 0, -b / 2), mat=shared("w_back", lambda: _salted(coat("#8d8f8a", rust=0.30, streaks=0.4, scale=0.7, seed=21), 0.3)))] if back else [])
            out += place(pane, (0.07, -w / 2 + fw * (i + 0.5), -h / 2 + fh * (j + 0.5)), (0, *(rnd.uniform(-1, 1) * (0.9 if whole else 4.5) for _ in range(2))))
    return out


def frame(w, h, nx, nz):
    m = steel(); parts = [strut((0, -w / 2 + 0.1, z), (0, w / 2 - 0.1, z), 0.06, 0.08, m) for z in np.linspace(-h / 2 + 0.25, h / 2 - 0.25, nz * 2)] + [strut((-0.07, y, -h / 2 + 0.1), (-0.07, y, h / 2 - 0.1), 0.06, 0.08, m) for y in np.linspace(-w / 2 + 0.45, w / 2 - 0.45, max(2, nx))]
    parts += [strut((-0.10, sy * w * 0.36, sz * h * 0.36), (-0.42, 0, 0), 0.045, mat=m) for sy in (-1, 1) for sz in (-1, 1)]; return [welded(parts), cyl(0.13, w * 0.62, (-0.30, w * 0.31, 0), (90, 0, 0), mat=m, seg=18)]


def post(h, r=0.17):
    m = white("w_post", "#8f9190", rust=0.34, streaks=0.5); crust = salt(); fn = lambda u, v: ((r + 0.02 + (0.42 + 0.12 * noise3(math.cos(u * 6.283) * 2, math.sin(u * 6.283) * 2, r * 9)) * v ** 1.6) * math.cos(u * 6.283), (r + 0.02 + (0.42 + 0.12 * noise3(math.cos(u * 6.283) * 2, math.sin(u * 6.283) * 2, r * 9)) * v ** 1.6) * math.sin(u * 6.283), 0.31 * (1 - v) ** 2.2 - 0.02 + 0.022 * noise3(u * 40, v * 9, r))
    return [cyl(r, h, mat=m, seg=22), cyl(r * 1.9, 0.10, mat=concrete(), seg=22), trim(grid(fn, 40, 10, 0, crust)), cyl(r * 1.35, 0.34, (0, 0, h - 0.14), mat=steel(), seg=22), box((0.26, 0.20, 0.42), (0.0, -r - 0.09, 1.05), bevel=0.02, mat=white("w_boxy", "#8a8d8c")), pipe([(0.05, -r - 0.1, 1.05), (0.06, -r - 0.12, 0.5), (0.3, -r - 0.3, 0.03)], 0.015, rubber()), pipe([(0, -r - 0.05, 1.45), (0.02, -r - 0.03, h - 0.2), (0.1, -0.1, h + 0.15)], 0.013, rubber())]


HELIO = {1: dict(w=4.6, h=3.4, nx=3, nz=2, seed=1, cracked=((0, 0),)), 2: dict(w=4.4, h=3.6, nx=2, nz=4, seed=2, missing=((1, 3),), cracked=((0, 2),)), 3: dict(w=3.6, h=3.6, nx=3, nz=3, seed=3, missing=((2, 0),), cracked=((1, 1),))}
def heliostat(k):
    """The still parts, and a pivot that carries the mirror."""
    p = HELIO[k]; tall = p["h"] / 2 + 1.05; still = post(tall); pivot = bpy.data.objects.new("pivot", None); bpy.context.scene.collection.objects.link(pivot); pivot.location = (0, 0, tall + 0.18)
    moving = facets(p["w"], p["h"], p["nx"], p["nz"], p["seed"], p.get("missing", ()), p["cracked"], whole=True) + frame(p["w"], p["h"], p["nx"], p["nz"])
    for o in moving: o.matrix_world = Matrix.Translation((0.42, 0, 0)) @ o.matrix_world; o.parent = pivot
    def pose(i): az, el = aim(i); pivot.rotation_euler = (0, -math.radians(el), math.radians(az)); bpy.context.view_layer.update()
    return still + [pivot], pose


def turning(k):
    def draw(s): objs, pose = heliostat(k); s.anim("turn", objs, N, pose, fps=2.5, dirs=1)
    return draw


def shards(n, r, seed, at=(0, 0, 0)):
    rnd = random.Random(seed); out = []
    for i in range(n):
        a, d = rnd.uniform(0, 6.283), r * rnd.random() ** 0.7; k = rnd.uniform(0.05, 0.24); pts = [(k * rnd.uniform(0.5, 1.2) * math.cos(b), k * rnd.uniform(0.5, 1.2) * math.sin(b)) for b in sorted(rnd.uniform(0, 6.283) for _ in range(rnd.randint(3, 5)))]
        try: out += place([prism(pts, 0.008, bevel=0, mat=mirror(7, 0.3))], (at[0] + d * math.cos(a), at[1] + d * math.sin(a), at[2] + rnd.uniform(0.004, 0.03)), (rnd.uniform(-14, 14), rnd.uniform(-14, 14), 0))
        except ValueError: pass
    return out


def broken_1():
    """Fallen on its face corner, half the glass gone."""
    still = post(1.25); still = still[:3]; bent = place([cyl(0.17, 1.5, mat=white("w_post", "#8f9190", rust=0.34, streaks=0.5), seg=22)], (0, 0, 1.18), (0, 74, -20)); m = facets(4.4, 3.4, 3, 2, 5, ((0, 1),), ((1, 0), (1, 1), (0, 0)), corners=((2, 0),)) + frame(4.4, 3.4, 3, 2)
    return still + bent + place(m, (1.15, 0.15, 0.62), (0, -66, -24)) + shards(26, 1.5, 3, (1.3, -1.0, 0)) + drift(2.6, 1.3, 0.28, 4, (0.9, 0.2, 0))


def broken_2():
    """Upright, a frame with one pane left hanging."""
    tall = 2.75; m = facets(4.6, 3.4, 3, 2, 6, ((0, 0), (1, 1), (2, 0)), ((1, 0), (2, 1)), corners=((0, 1),)) + frame(4.6, 3.4, 3, 2); hung = place(facets(1.45, 1.6, 1, 1, 8, (), ((0, 0),)), (0.10, -1.55, -1.25), (24, 6, 0)); az, el = aim(4)
    return post(tall) + place(m + hung, (0.2, -0.25, tall + 0.18), (0, -(el - 12), az + 26)) + shards(30, 1.15, 9, (0.5, -0.7, 0))


def broken_3():
    """On its face, the back to the sky."""
    m = facets(4.6, 3.4, 3, 2, 15, ((2, 1),), (), back=True) + frame(4.6, 3.4, 3, 2)
    return place(m, (0.1, 0.1, 0.30), (0, 87, 38)) + post(0.5)[1:3] + shards(24, 1.9, 13, (0.2, -1.2, 0)) + drift(3.2, 1.5, 0.36, 14, (0.6, -0.9, 0)) + [pipe([(-0.5, 0.2, 0.62), (0.1, -0.9, 0.52), (0.9, -1.7, 0.03), (1.6, -1.6, 0.02)], 0.014, rubber())]


def broken_4():
    """Nothing left but the frame and one pane."""
    tall = 2.75; az, el = aim(9)
    return post(tall) + place(frame(4.6, 3.4, 3, 2) + facets(1.45, 0.8, 1, 1, 18, (), ((0, 0),)), (0.2, -0.25, tall + 0.18), (0, -(el - 6), az - 20)) + shards(14, 1.0, 19, (0.6, -0.6, 0))


def broken_5():
    """What was swept together: panes on edge, shards in front."""
    lean = [q for i in range(4) for q in place(facets(1.45 - 0.1 * i, 1.55 - 0.16 * (i % 3), 1, 1, 30 + i, (), ((0, 0),) if i % 2 == 0 else ()), ((-0.45, 0.40, -0.05, 0.42)[i], (0.30, 0.42, -0.02, -0.34)[i], 0.66 - 0.09 * i), (0, -30 - 6 * i, (-82, -30, -58, -12)[i]))]
    return lean + shards(70, 0.95, 33, (0.35, -0.45, 0.02)) + shards(30, 0.5, 34, (0.3, -0.3, 0.10)) + drift(2.4, 1.7, 0.22, 35, (0.2, -0.2, 0))


# ---------------------------------------------------------------- salt

def drift(w, d, h, seed, at=(0, 0, 0), m=None):
    """A low bank of blown salt that fades into the ground."""
    def fn(u, v):
        x, y = (u - 0.5) * 2, (v - 0.5) * 2; r = math.sqrt(x * x + y * y) * (1 + 0.18 * noise3(x * 1.6 + seed, y * 1.6)); k = max(0, 1 - r * r); px, py = at[0] + x * w / 2, at[1] + y * d / 2; return px, py, at[2] + h * k ** 1.4 * (0.85 + 0.4 * noise3(x * 2.5, y * 2.5, seed)) - 0.030 + 0.035 * noise3(px * 3.1, py * 3.1, seed) + 0.018 * noise3(px * 13, py * 13, seed) - 0.12 * max(0, r - 0.86)
    return [trim(grid(fn, max(44, int(w * 26)), max(34, int(d * 26)), 0, m or salt()), at[2] + 0.002)]


def cubes(n, spread, size, seed, squash=1.0):
    """Halite: cubes grown through one another, tilted in families."""
    rnd = random.Random(seed); m = crystal(); out = []; families = [(rnd.uniform(-28, 28), rnd.uniform(-28, 28), rnd.uniform(0, 90)) for _ in range(4)]
    for i in range(n):
        a, d = rnd.uniform(0, 6.283), spread * rnd.random() ** 0.8; k = size * (1.15 - 0.75 * d / max(spread, 0.01)) * rnd.uniform(0.55, 1.1); f = rnd.choice(families); rot = tuple(v + rnd.uniform(-5, 5) for v in f)
        out += place([box((k, k * rnd.uniform(0.85, 1.15), k * rnd.uniform(0.9, 1.3) * squash), (0, 0, -k * 0.35), bevel=0.012 * k + 0.004, mat=m)], (d * math.cos(a), d * math.sin(a), k * 0.25), rot)
        if rnd.random() < 0.5: j = k * rnd.uniform(0.35, 0.6); out += place([box((j, j, j), (rnd.uniform(-0.3, 0.3) * k, rnd.uniform(-0.3, 0.3) * k, k * 0.45), bevel=0.006, mat=m)], (d * math.cos(a), d * math.sin(a), k * 0.25), rot)
    return out


def crystal():
    """Clouded crystal: pale on its edges, blue-grey inside, with cleavage lines."""
    def make():
        m = bpy.data.materials.new("crystal")
        if not m.node_tree: m.use_nodes = True
        t, p = kit.Tree(m), kit.principled(m); own = t.node("TexCoord", 3); bevel = t.node("Bevel", props={"samples": 6}, Radius=0.05); edge = t.ramp(t.math("SUBTRACT", 1.0, t.node("VectorMath", 1, {"operation": "DOT_PRODUCT"}, _0=bevel, _1=t.node("NewGeometry", 1))), 0.004, 0.10)
        big, mid = t.noise(own, 2.2, 3.0), t.noise(own, 9.0, 5.0, 0.7); veil = t.ramp(t.noise(t.node("Mapping", Vector=own, Scale=(1, 1, 0.15), Rotation=(0.3, 0.2, 0.5)), 6.0, 4.0), 0.45, 0.62); up = t.xyz(t.node("NewGeometry", 1), 2)
        c = t.mix(t.ramp(t.math("ADD", t.mul(big, 0.6), t.mul(up, 0.35)), 0.25, 0.75), (*rgb("#93a3ad"), 1), (*rgb("#c0cacf"), 1)); c = t.mix(t.mul(veil, 0.5), c, (*rgb("#d0d6d8"), 1)); c = t.mix(t.mul(edge, 0.75), c, (*rgb("#e4e7e6"), 1)); c = t.mix(t.mul(t.ramp(mid, 0.62, 0.74), 0.5), c, (*rgb("#8d8b83"), 1)); c = t.mix(t.mul(t.ramp(t.xyz(t.node("NewGeometry", 0), 2), 0.22, 0.0), 0.5), c, (*rgb("#97968f"), 1))
        t.put(p.inputs["Base Color"], c); t.put(p.inputs["Normal"], t.node("Bump", Strength=0.25, Distance=0.02, Height=mid)); return m
    return shared("w_crystal", make)


def broken(w, d, thick, rnd, m, layers=2):
    """A plate of crust with torn edges. Returns it with its rough outline."""
    n = rnd.randint(5, 8); spin = rnd.uniform(0, 6.283); rough = []
    for q in range(n): a = 2 * math.pi * (q + rnd.uniform(-0.32, 0.32)) / n + spin; r = rnd.uniform(0.74, 1.12); rough.append((w / 2 * r * math.cos(a), d / 2 * r * math.sin(a)))
    def torn(k, by):
        out = []; by *= min(1.0, (w + d) / 1.4)
        for (ax, ay), (bx, by_) in zip(rough, rough[1:] + rough[:1]):
            cuts = max(2, int(math.hypot(bx - ax, by_ - ay) / 0.11))
            for c in range(cuts): t = (c + (rnd.uniform(-0.3, 0.3) if c else 0)) / cuts; j = 1 + (rnd.uniform(-by, by) / max(0.12, math.hypot(ax, ay)) if c else 0); out.append(((ax + (bx - ax) * t) * k * j, (ay + (by_ - ay) * t) * k * j))
        return out
    low = thick * (rnd.uniform(0.45, 0.65) if layers > 1 else 1); parts = [prism(torn(1.0, 0.035), low, bevel=0.008, mat=m)] + ([] if layers < 2 else [prism(torn(rnd.uniform(0.84, 0.97), 0.045), thick - low, (0, 0, low), bevel=0.008, mat=m)])
    return kit.dent(kit.join(parts, "plate"), 0.028, 2.5, rnd.randint(0, 99)), rough


def ridge(L, D, H, seed, clusters=3, breach=None, half=0.85):
    """A pressure ridge: plates of crust pushed up against each other over a bank of rubble."""
    rnd = random.Random(seed); m = salt("w_ridge", brine=0.8); off = lambda x: 0.30 * noise3(x * L * 0.28 + seed, 1.3); cut = lambda x: 1.0 if breach is None else min(1.0, max(0.0, (abs(x * L / 2 - breach) - half) / 0.8)) ** 0.6; wide = lambda x: cut(x) * (1 - abs(x) ** 2.6) ** 0.6 * (0.72 + 0.42 * noise3(x * L * 0.45, seed)) if abs(x) < 1 else 0.0
    high = lambda x: cut(x) * H * max(0.0, 1 - abs(x) ** 3) ** 0.7 * (0.98 + 0.45 * noise3(x * L * 0.33 + seed, 7.7))
    def bank(px, py):
        x, y = px / L * 2, py / D * 2; e = abs(y - off(x)) / max(0.05, wide(x)); k = max(0.0, 1 - e)
        return high(x) * (1 - e * e if e < 1 else 0.0) * (0.70 + 0.24 * noise3(px * 1.6, py * 1.6, seed)) + 0.15 * k ** 0.5 * noise3(px * 3.6, py * 3.6, seed) + (0.02 if k else -0.05), k
    def fn(u, v):
        px, py = (u - 0.5) * L, (v - 0.5) * D; z, k = bank(px, py); far, near = noise.voronoi(Vector((px * 2.3 + 0.35 * noise3(px * 2, py * 2, 5), py * 2.3, seed * 1.7)))
        top = lambda c: 0.20 * noise3(c.x * 7.1, c.y * 7.3, 3.1) + 0.36 * ((px * 2.3 - c.x) * noise3(c.x * 5.3, 1.7, c.y * 5.1) + (py * 2.3 - c.y) * noise3(c.y * 5.7, 9.2, c.x * 5.9))
        own = min(1.0, (far[1] - far[0]) * 1.9); own = own * own * (3 - 2 * own); block = top(near[0]) * (0.5 + own / 2) + top(near[1]) * (0.5 - own / 2) - 0.06 * max(0.0, 1 - (far[1] - far[0]) * 5)
        return px, py, z + min(1.0, k * 4) * block * (0.55 + 0.25 * H) + 0.030 * noise3(px * 11, py * 11, seed)
    out = [trim(grid(fn, int(L * 34), int(D * 34), 0, m, angle=40))]
    ground = lambda px, py: bank(px, py)[0] if abs(px) < L / 2 and abs(py) < D / 2 else 0.0
    laid = []
    for i in range(int(L * 12)):
        big = 1.0 if i < L * 4 else 0.52 if i < L * 8 else 0.36; w, d, thick = rnd.uniform(0.5, 1.5) * (0.6 + 0.3 * H) * big, rnd.uniform(0.45, 1.0) * (0.6 + 0.3 * H) * big, rnd.uniform(0.10, 0.22) * (0.3 + 0.7 * big); slab, pts = broken(w, d, thick, rnd, m); best = None
        for _ in range(40):
            x = rnd.uniform(-0.88, 0.88); side = -1 if rnd.random() < 0.62 else 1; px, py = x * L / 2, (off(x) + side * wide(x) * rnd.uniform(0.12, 0.90)) * D / 2
            if any(math.hypot(px - a, py - b) < 0.36 * (w + d) / 2 + 0.36 * r for a, b, r in laid): continue
            lean = math.atan((ground(px, py + 0.3) - ground(px, py - 0.3)) / 0.6) - side * math.radians(rnd.uniform(9, 26)); lean = max(-1.05, min(1.05, lean)); roll = -math.atan((ground(px + 0.4, py) - ground(px - 0.4, py)) / 0.8)
            m3 = Euler((lean, roll, 0)).to_matrix(); gap = lambda a, b, c: (lambda v: ground(px, py) + v.z - ground(px + v.x, py + v.y))(m3 @ Vector((a, b, c)))
            pierced = max(0.0, -min(gap(a * k, b * k, thick * 0.4) for a, b in pts + [(0, 0)] for k in (0.3, 0.55) if (b * -side >= -0.05))); foot = max(0.0, max(gap(a, b, -thick * 0.6) for a, b in pts if b * side > 0.15 * d) + pierced) if any(b * side > 0.15 * d for a, b in pts) else 0.0
            if best is None or pierced + 2 * foot < best[0]: best = (pierced + 2 * foot, px, py, ground(px, py) + min(pierced, 0.25), lean, roll)
        if best is None or best[0] > 0.45: bpy.data.objects.remove(slab); continue
        _, px, py, z, lean, roll = best; laid.append((px, py, (w + d) / 2))
        for v in slab.data.vertices: v.co.z -= thick * 0.6
        out += [trim(q) for q in place([slab], (px, py, z), (math.degrees(lean), math.degrees(roll), 0))]
    for i in range(int(L * 9)):
        x = rnd.uniform(-0.97, 0.97); side = -1 if rnd.random() < 0.7 else 1; k = rnd.uniform(0.10, 0.34) * rnd.uniform(0.6, 1); px, py = x * L / 2, (off(x) + side * wide(x) * rnd.uniform(0.70, 1.16)) * D / 2 + side * rnd.uniform(0, 0.12)
        out += [trim(q) for q in place([broken(k * 1.3, k, rnd.uniform(0.05, 0.14), rnd, m, 1)[0]], (px, py, max(0.0, ground(px, py)) + 0.01), (rnd.uniform(-34, 34), rnd.uniform(-34, 34), 0))]
    for i in range(clusters): x = rnd.uniform(-0.7, 0.7); out += [trim(q) for q in place(cubes(7, 0.30, 0.30, seed + i), (x * L / 2, (off(x) - 0.55 * wide(x)) * D / 2, high(x) * 0.22), (rnd.uniform(5, 25), 0, 0))]
    return out


def spill(L, D, seed, end):
    """Loose slabs, tilted and half sunk, where a ridge runs out. `end` is 1 or -1 on x."""
    rnd = random.Random(seed); m = salt("w_ridge", brine=0.8); out = []; laid = []
    for i in range(60):
        far = rnd.random(); k = 1.15 - 0.75 * far; w, d, thick = rnd.uniform(0.45, 1.0) * k, rnd.uniform(0.4, 0.8) * k, rnd.uniform(0.07, 0.15); x, y = end * (L / 2 - 0.7 + 2.0 * far), rnd.uniform(-0.42, 0.42) * D * (1 - 0.3 * far)
        if any(math.hypot(x - a, y - b) < 0.42 * (w + e) for a, b, e in laid): continue
        laid.append((x, y, w)); out += [trim(q) for q in place([broken(w, d, thick, rnd, m, 1 + (far < 0.5))[0]], (x, y, 0.10 * w), (rnd.choice((-1, 1)) * rnd.uniform(9, 27), rnd.uniform(-14, 14), rnd.uniform(0, 360)))]
        if len(laid) > 11: break
    for i in range(34): far = rnd.random() ** 1.4; w = rnd.uniform(0.09, 0.24) * (1.1 - 0.5 * far); out += [trim(q) for q in place([broken(w, w * rnd.uniform(0.6, 1.0), w * rnd.uniform(0.35, 0.7), rnd, m, 1)[0]], (end * (L / 2 - 0.9 + 2.3 * far), rnd.uniform(-0.45, 0.45) * D * (1 - 0.3 * far), 0.0), (rnd.uniform(-30, 30), rnd.uniform(-30, 30), rnd.uniform(0, 360)))]
    return out


def ridges(s):
    """Second shapes of the two ridges that stand most often, on the same ground."""
    def one(name, objs): objs = flat(objs); s.still(name, objs); kit.drop(*objs)
    one("salt_ridge_7", ridge(7.9, 2.8, 1.35, 107, 2, 0.5, 0.15) + spill(7.9, 2.8, 5, -1)); one("salt_ridge_8", ridge(5.2, 3.2, 1.35, 129, 2, -0.7, 0.05) + spill(5.2, 3.2, 8, 1))


def blades(seed, n=15, tall=2.1):
    """Selenite: long leaning prisms from one root."""
    rnd = random.Random(seed); m = crystal(); out = []
    for i in range(n):
        a = rnd.uniform(0, 6.283); lean = rnd.uniform(4, 52) if i else 6; h = tall * (1.0 - lean / 95) * rnd.uniform(0.6, 1.05); w = rnd.uniform(0.10, 0.23); pts = [(-w, 0), (-w * 0.55, -w * 0.62), (w * 0.55, -w * 0.62), (w, 0), (w * 0.55, w * 0.62), (-w * 0.55, w * 0.62)]
        o = prism(pts, h, bevel=0.012, mat=m); cut = rnd.uniform(0.6, 1.5)
        for v in o.data.vertices:
            if v.co.z > h * 0.9: v.co.z += v.co.x * cut - abs(v.co.y) * 0.6
        out += place([o], (rnd.gauss(0, 0.22), rnd.gauss(0, 0.18), -0.12), (lean * math.sin(a), lean * math.cos(a), rnd.uniform(0, 180)))
    return out


def pool(w, d, seed):
    """Still brine inside a rim of terraces, thinning out into the ground."""
    m = bpy.data.materials.new("brine")
    if not m.node_tree: m.use_nodes = True
    t, p = kit.Tree(m), kit.principled(m); at = t.node("TexCoord", 3); level = t.node("Attribute", 2, {"attribute_name": "deep"}); mid, fine = t.noise(at, 5.0, 5.0, 0.65), t.noise(at, 30.0, 3.0); k = t.math("ADD", level, t.mul(t.math("SUBTRACT", mid, 0.5), 0.16))
    deepc = t.mix(t.ramp(t.noise(at, 0.6, 2.0), 0.35, 0.65), (*rgb("#56676f"), 1), (*rgb("#7f8f95"), 1)); shelf = t.mix(t.ramp(fine, 0.3, 0.7), (*rgb("#a3aba7"), 1), (*rgb("#c0c3bc"), 1)); crust = t.mix(t.ramp(fine, 0.3, 0.7), (*rgb("#ada7a0"), 1), (*rgb("#cec8c0"), 1))
    c = t.mix(t.ramp(k, 0.20, 0.42), crust, shelf); c = t.mix(t.ramp(k, 0.40, 0.70), c, deepc)
    for a in (0.235, 0.30, 0.375): c = t.mix(t.mul(t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", k, a)), 0.018, 0.004), 0.6), c, (*rgb("#dcd7ce"), 1))
    t.put(p.inputs["Base Color"], c); t.put(p.inputs["Alpha"], t.ramp(t.math("ADD", k, t.mul(t.math("SUBTRACT", fine, 0.5), 0.12)), 0.045, 0.075)); t.put(p.inputs["Emission Color"], c); t.put(p.inputs["Emission Strength"], t.mul(t.ramp(k, 0.40, 0.70), 0.10)); wet = t.ramp(k, 0.40, 0.30); t.put(p.inputs["Normal"], t.node("Bump", Strength=0.5, Distance=0.03, Height=t.mul(wet, t.math("ADD", mid, t.mul(fine, 0.5)))))
    def deep(u, v): x, y = (u - 0.5) * 2, (v - 0.5) * 2; return 1 - math.sqrt(x * x + y * y) * (1 + 0.42 * noise3(x * 1.4 + seed, y * 1.4)) - 0.05 - 4 * max(0, max(abs(x), abs(y)) - 0.84)
    def fn(u, v): k = deep(u, v); return (u - 0.5) * w, (v - 0.5) * d, 0.012 + (0.05 * math.exp(-((k - 0.27) / 0.09) ** 2) if k > -0.1 else 0)
    nu, nv = 90, 72; o = grid(fn, nu, nv, 0, m); a = o.data.attributes.new("deep", "FLOAT", "POINT"); a.data.foreach_set("value", np.array([deep(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)], "f")); out = [o]; rnd = random.Random(seed)
    for i in range(34):
        an = rnd.uniform(0, 6.283); q = next((r for r in np.linspace(1.0, 0.1, 40) if deep(0.5 + r * math.cos(an) / 2, 0.5 + r * math.sin(an) / 2) > 0.27), None)
        if q: s = rnd.uniform(0.03, 0.11); out += place([box((s, s, s), (0, 0, -s * 0.3), bevel=0.004, mat=crystal())], (q * math.cos(an) * w / 2, q * math.sin(an) * d / 2, 0.05), (rnd.uniform(-30, 30), rnd.uniform(-30, 30), rnd.uniform(0, 90)))
    return out


def salts(s):
    def one(name, objs): objs = flat(objs); s.still(name, objs); kit.drop(*objs)
    for i, (l, d, h) in enumerate(((8.4, 2.9, 1.4), (10.4, 3.4, 2.0), (5.4, 3.3, 1.6), (12.4, 4.4, 3.0)), 1): one(f"salt_ridge_{i}", ridge(l, d, h, i * 11, 2 + i % 3))
    one("salt_ridge_5", ridge(12.6, 4.0, 2.5, 71, 3, 0.6)); one("salt_ridge_6", ridge(10.8, 3.9, 2.5, 83, 2))
    one("salt_crystal_1", cubes(26, 0.62, 0.55, 3) + drift(2.0, 1.8, 0.22, 2)); one("salt_crystal_2", cubes(13, 0.34, 0.40, 31, 0.8) + cubes(16, 0.62, 0.13, 37) + drift(1.5, 1.3, 0.14, 5)); one("salt_crystal_3", blades(4) + cubes(16, 0.9, 0.34, 8) + drift(2.9, 2.4, 0.30, 9)); one("salt_crystal_4", cubes(14, 0.8, 0.13, 12) + drift(1.7, 1.4, 0.06, 13))
    one("brine_pool_1", pool(5.0, 4.0, 3)); one("brine_pool_2", pool(3.2, 2.7, 8))
    lying = lambda o, y, z, tilt=0: [trim(q) for q in place([o], (0, y, z), (84, tilt, 0))]; bones = bleach(scan(HORSE, height=1.95), gain=0.92, tint=(1.0, 0.98, 0.93), fade=0.25, grime=0.3); cow = lambda: crusted(scan(COW, height=1.45), "cow")
    one("ribcage", lying(bones, 0.80, 0.10, 4) + drift(2.7, 1.0, 0.20, 21, (0.1, 0.45, 0)) + drift(1.3, 0.8, 0.16, 25, (-0.9, -0.45, 0)))
    one("cow_salt_1", [cow()] + drift(2.0, 1.1, 0.30, 22, (-0.1, 0.05, 0)) + cubes(8, 0.7, 0.14, 6)); one("cow_salt_2", lying(cow(), 0.70, 0.18) + drift(2.3, 1.1, 0.34, 23, (-0.10, -0.42, 0)) + drift(1.5, 0.9, 0.22, 24, (0.5, 0.55, 0)) + cubes(9, 0.8, 0.12, 7))


# ---------------------------------------------------------------- works

def elbow(points, r, m): return pipe(points, r, m, seg=14)


def flange(at, axis, r=0.33):
    rot = {"x": (0, 90, 0), "y": (90, 0, 0), "z": (0, 0, 0)}[axis]; bolts = [place([cyl(0.022, 0.16, (r * 0.84 * math.cos(a), r * 0.84 * math.sin(a), -0.03), mat=T.iron(), seg=8)], (0, 0, 0))[0] for a in np.linspace(0, 2 * math.pi, 9)[:-1]]; return place([cyl(r, 0.045, mat=steel(), seg=26), cyl(r, 0.045, (0, 0, 0.055), mat=steel(), seg=26), kit.join(bolts, "bolts")], at, rot)


def cradle(x, y=0, h=0.32, w=0.85, along="x"): return place([box((0.24, w, h - 0.02), mat=concrete()), box((0.10, w * 0.75, 0.05), (0, 0, h - 0.03), mat=steel())], (x, y, 0), (0, 0, 0 if along == "x" else 90))


def pipes_white(s, one):
    m = white("w_pipe", "#989a98", rust=0.22, streaks=0.4, seams=None); r, z = 0.24, 0.58; bands = lambda xs: [cyl(r + 0.012, 0.05, (x, 0, z), (0, 90, 0), mat=steel(), seg=26) for x in xs]
    one("pipe_white_1", [cyl(r, 4.0, (-2, 0, z), (0, 90, 0), mat=m, seg=30)] + bands((-1.95, -0.95, 0.05, 1.05, 1.9)) + cradle(-1.2) + cradle(1.2) + drift(3.4, 1.2, 0.20, 31, (0.2, 0.1, 0)) + [grid(lambda u, v: (-0.9 + 0.7 * u + 0.05 * noise3(v * 5, 2), (r + 0.012) * math.cos(-0.4 - v * 2.0), z + (r + 0.012) * math.sin(-0.4 - v * 2.0) - 0.10 * v * u), 10, 14, 0.006, shared("w_lag", lambda: _salted(paint("lag", rgb("#6f6a5f"), vary=0.3), 0.2)))])
    one("pipe_white_2", [elbow([(-1.0, 0, z), (-0.45, 0, z), (-0.12, -0.10, z), (0, -0.45, z), (0, -1.0, z)], r, m)] + flange((-0.62, 0, z), "x") + flange((0, -0.72, z), "y") + cradle(-0.75) + cradle(0, -0.8, along="y") + drift(1.8, 1.4, 0.2, 32, (-0.2, -0.2, 0)))
    wheel = [pipe([(0.21 * math.cos(a), 0.21 * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 25)], 0.018, shared("w_wheel", lambda: _salted(coat("#6a3f38", rust=0.5, streaks=0.2, scale=1.2), 0.2)))] + [strut((0, 0, 0), (0.21 * math.cos(a), 0.21 * math.sin(a), 0), 0.02, mat=T.iron()) for a in (0, 1.57, 3.14, 4.71)]
    one("pipe_white_3", [cyl(r, 2.0, (-1, 0, z), (0, 90, 0), mat=m, seg=30), ball(0.36, (0, 0, z), (0.9, 1, 1), white("w_valve", "#858886")), cyl(0.12, 0.42, (0, 0, z + 0.25), mat=steel()), cyl(0.028, 0.32, (0, 0, z + 0.66), mat=T.iron())] + place(wheel, (0, 0, z + 0.95), (8, 6, 0)) + flange((-0.5, 0, z), "x") + flange((0.42, 0, z), "x") + cradle(-0.8) + cradle(0.8) + [cyl(0.075, 0.03, (0.72, -0.27, z + 0.10), (80, 0, 0), mat=shared("w_dial", lambda: paint("di", rgb("#a8a89f"))), seg=20)] + drift(1.7, 1.1, 0.16, 33))
    H = 3.05; one("pipe_white_4", [elbow([(-1.75, 0, 0), (-1.75, 0, H - 0.55), (-1.62, 0, H - 0.13), (-1.2, 0, H), (1.2, 0, H), (1.62, 0, H - 0.13), (1.75, 0, H - 0.55), (1.75, 0, 0)], r, m)] + flange((-1.75, 0, 0.62), "z") + flange((1.75, 0, 0.62), "z") + [cyl(r + 0.012, 0.05, (x, 0, H), (0, 90, 0), mat=steel(), seg=26) for x in (-0.9, 0, 0.9)] + [box((0.62, 0.62, 0.16), (x, 0, 0), mat=concrete()) for x in (-1.75, 1.75)] + [cyl(0.02 * k, 0.24 * k, (x, -0.05, H - r + 0.02), (180, 0, 0), r2=0.003, bevel=0, seg=8, mat=crystal()) for x, k in ((-0.7, 1.2), (-0.55, 0.7), (-0.1, 1.5), (0.05, 0.9), (0.45, 1.1), (0.8, 0.7))])


def windsock(k, n=8):
    """Eight frames of a sock in a light wind, on its pole."""
    a = 2 * math.pi * k / n; cols = [shared("w_sock1", lambda: _salted(paint("so1", rgb("#76584a"), vary=0.15), 0.12)), shared("w_sock2", lambda: _salted(paint("so2", rgb("#a5a49c"), vary=0.12), 0.1))]; out = [cyl(0.055, 5.0, r2=0.035, mat=white("w_post", "#8f9190", rust=0.34, streaks=0.5), seg=14), pipe([(0.10, 0.20 * math.cos(b), 4.85 + 0.20 * math.sin(b)) for b in np.linspace(0, 2 * math.pi, 21)], 0.012, steel()), strut((0, 0, 4.85), (0.10, 0.2, 4.85), 0.015, mat=steel()), strut((0, 0, 4.85), (0.10, -0.2, 4.85), 0.015, mat=steel())]
    droop = lambda u: 0.62 * u * u * 1.7 + 0.07 * math.sin(a + u * 4.5) * u; side = lambda u: 0.16 * math.sin(a * 1 - u * 5.0) * u
    for j in range(5):
        fn = lambda u, v, j=j: ((q := (j + u) / 5), (0.10 + 1.75 * q * (1 - 0.12 * q), side(q) + (0.20 - 0.11 * q) * (1 + 0.10 * math.sin(a * 2 + q * 9 + v * 12.566)) * math.cos(v * 6.283), 4.85 - droop(q) + (0.20 - 0.11 * q) * (1 - 0.25 * q) * math.sin(v * 6.283)))[1]; out.append(grid(fn, 6, 22, 0.005, cols[j % 2]))
    return out


def low(s):
    """What stays under 3.5 m, so that one step of the height plane is about a centimetre."""
    def one(name, objs): objs = flat(objs); s.still(name, objs); kit.drop(*objs)
    one("heliostat_broken_1", broken_1()); one("heliostat_broken_3", broken_3()); one("heliostat_broken_5", broken_5()); pipes_white(s, one); one("truck_salt", salt_truck())
    for i, (w, d, h) in enumerate(((5.0, 1.7, 0.80), (1.9, 4.8, 0.70), (3.3, 2.9, 0.34), (2.2, 1.5, 0.45)), 1): one(f"salt_drift_{i}", drift(w, d, h, 60 + i))
    one("survey_pole", [cyl(0.022, 0.30, (0, 0, 0.30 * i), mat=shared(f"w_band{i % 2}", lambda i=i: _salted(paint("ba", rgb(("#9d9e99", "#6b4a42")[i % 2])), 0.18)), seg=12) for i in range(7)] + [box((0.13, 0.03, 0.13), (0.0, 0, 2.12), bevel=0.02, mat=dark()), cyl(0.045, 0.02, (0, -0.015, 2.185), (90, 0, 0), mat=mirror(9, 0.1), seg=20), grid(lambda u, v: (0.02 + 0.34 * u, 0.03 * math.sin(u * 6) * u, 1.72 - 0.16 * v - 0.16 * u * u), 10, 5, 0.004, T.cloth("#7c5a48"))] + drift(0.7, 0.6, 0.12, 44))


def hut(s):
    def one(name, objs): objs = flat(objs); s.still(name, objs); kit.drop(*objs)
    one("heliostat_broken_2", broken_2()); one("heliostat_broken_4", broken_4())
    # The hut where somebody watched the field.
    w, d, h = 5.0, 3.5, 2.75; shell = white("w_hut", "#94979a", rust=0.30, streaks=0.6, seams=(1.22, 5.0), scale=0.4); out = [box((w, d, h), (0, 0, 0.22), bevel=0.04, mat=shell), box((w - 0.4, d - 0.4, 0.24), mat=concrete()), box((w + 0.3, d + 0.3, 0.12), (0, 0, h + 0.2), bevel=0.02, mat=steel())]
    out += T.door((-1.55, -d / 2 - 0.02, 0.26), "#7c8587", seed=3, lit=DAY) + T.window((0.75, -d / 2 - 0.02, 1.25), 1.9, 0.8, DAY, (4, 1), seed=1, power=0.30) + T.window((w / 2 + 0.02, 0.35, 1.25), 1.2, 0.8, DAY, (2, 1), None, "x", 0.26) + [box((1.2, 0.8, 0.12), (-1.55, -d / 2 - 0.42, 0), mat=wood()), box((1.1, 0.10, 0.06), (0.75, -d / 2 - 0.10, 2.42), bevel=0.01, mat=dark()), box((1.0, 0.06, 0.03), (0.75, -d / 2 - 0.10, 2.40), bevel=0.004, mat=glow(DAY))]
    out += place([box((0.8, 0.32, 0.62), bevel=0.03, mat=shell), cyl(0.24, 0.03, (0.12, -0.165, 0.31), (90, 0, 0), mat=dark(), seg=24)], (w / 2 + 0.2, -1.05, 0.55), (0, 0, 90)) + place([lathe([(0, 0), (0.25, 0.03), (0.44, 0.13)], mat=shell, seg=28), cyl(0.015, 0.3, (0, 0, 0.02), mat=steel())], (1.7, 0.6, h + 0.75), (48, 0, -30)) + [cyl(0.03, 0.6, (1.7, 0.6, h + 0.3), mat=steel()), cyl(0.028, 2.6, (-2.0, 0.9, h + 0.3), mat=steel()), strut((-2.3, 0.9, h + 2.4), (-1.7, 0.9, h + 2.4), 0.02, mat=steel()), strut((-2.2, 0.9, h + 2.65), (-1.8, 0.9, h + 2.65), 0.02, mat=steel())]
    out += [place([box((1.5, 0.95, 0.04), mat=steel()), box((1.42, 0.87, 0.02), (0, 0, 0.035), mat=shared("w_solar", lambda: _salted(paint("sl", rgb("#28323f")), 0.35)))], (-0.3, -0.2, h + 0.55), (22, 0, 0)), strut((-0.8, 0.2, h + 0.3), (-0.8, 0.2, h + 0.72), 0.035, mat=steel()), strut((0.2, 0.2, h + 0.3), (0.2, 0.2, h + 0.72), 0.035, mat=steel())]
    one("control_hut", out + drift(3.6, 1.3, 0.55, 41, (1.5, -d / 2 - 0.05, 0)) + drift(1.2, 3.0, 0.45, 42, (w / 2 + 0.05, 0.7, 0)) + [cable((w / 2, -1.7, 2.6), (w / 2 + 0.02, 1.6, 2.7), 0.12, 0.012, rubber())])
    objs = {}
    def pose(i):
        for o in objs.get("now", []): o.hide_render = True
        objs["now"] = objs[i]
        for o in objs[i]: o.hide_render = False
    for i in range(8): objs[i] = windsock(i)
    every = [o for i in range(8) for o in objs[i]]
    for o in every: o.hide_render = True
    s.anim("windsock", every, 8, pose, fps=6, dirs=1)


def high(s):
    def one(name, objs): objs = flat(objs); s.still(name, objs); kit.drop(*objs)
    # A lattice mast that narrows upwards.
    pm = white("w_pylon", "#8f9290", rust=0.36, streaks=0.4); H = 14.0; half = lambda z: 1.15 * (1 - z / H) ** 1.15 + 0.24; lv = [0, 2.6, 4.9, 6.9, 8.6, 10.1, 11.4, 12.6, 13.7]; c = ((-1, -1), (1, -1), (1, 1), (-1, 1)); P = lambda k, z: (c[k % 4][0] * half(z), c[k % 4][1] * half(z), z); bars = []
    for a, b in zip(lv, lv[1:]):
        for k in range(4): bars += [strut(P(k, a), P(k, b), 0.105, mat=pm), strut(P(k, a), P(k + 1, b), 0.055, mat=pm), strut(P(k + 1, a), P(k, b), 0.055, mat=pm), strut(P(k, b), P(k + 1, b), 0.055, mat=pm)]
    for z, r in ((11.4, 2.3), (13.4, 1.7)):
        for sy in (-1, 1): bars += [strut((-half(z), sy * half(z), z), (0, sy * r, z + 0.12), 0.07, mat=pm), strut((half(z), sy * half(z), z), (0, sy * r, z + 0.12), 0.07, mat=pm), strut((0, sy * half(z + 0.6), min(z + 0.8, 13.9)), (0, sy * r, z + 0.12), 0.05, mat=pm)]
    ins = [lathe([(0.02, 0)] + [(0.085 if i % 2 else 0.04, -0.06 * i) for i in range(1, 11)] + [(0.02, -0.66)], (0, sy * r, z + 0.10), mat=shared("w_ins", lambda: _salted(paint("ins", rgb("#59605f")), 0.2)), seg=14) for z, r in ((11.4, 2.3), (13.4, 1.7)) for sy in (-1, 1)]
    one("pylon_white", [welded(bars)] + ins + [cable((0, -2.3, 10.85), (0.5, -2.35, 5.2), 0.15, 0.018, rubber())] + [box((0.5, 0.5, 0.25), (sx * 1.39, sy * 1.39, 0), mat=concrete()) for sx in (-1, 1) for sy in (-1, 1)])


def salt_truck():
    """A tipper that stopped on the flat with its last load."""
    cab = white("w_cab", "#8c9396", rust=0.42, streaks=0.6, scale=0.55); tub = coat("#6a6f6c", dict(grime=0.3, salt=0.35), rust=0.55, streaks=0.6, scale=0.5, seed=12); ch = T.iron(); out = [box((6.6, 0.16, 0.24), (0, y, 0.72), mat=ch) for y in (-0.42, 0.42)] + [box((0.2, 1.0, 0.2), (x, 0, 0.74), mat=ch) for x in (-3.1, -1.2, 0.8, 3.0)]
    c0 = 2.05; out += [T._solid([(1.15, -1.12, 0.85), (1.15, 1.12, 0.85), (3.35, -1.12, 0.85), (3.35, 1.12, 0.85), (3.42, -1.12, 1.55), (3.42, 1.12, 1.55), (1.15, -1.12, 1.70), (1.15, 1.12, 1.70)], cab, 0.05), T._solid([(1.20, -1.08, 1.68), (1.20, 1.08, 1.68), (3.38, -1.08, 1.55), (3.38, 1.08, 1.55), (3.02, -0.98, 2.52), (3.02, 0.98, 2.52), (1.24, -0.98, 2.58), (1.24, 0.98, 2.58)], cab, 0.07)]
    glass = shared("w_glass", lambda: _salted(paint("gg", rgb("#2f3a40")), 0.35)); out += [T._solid([(3.44, -0.92, 1.66), (3.44, 0.92, 1.66), (3.13, -0.84, 2.38), (3.13, 0.84, 2.38), (3.35, -0.92, 1.66), (3.35, 0.92, 1.66), (3.04, -0.84, 2.38), (3.04, 0.84, 2.38)], glass, 0.01), T._solid([(1.95, -1.10, 1.74), (3.05, -1.10, 1.68), (2.86, -1.02, 2.36), (1.95, -1.02, 2.40), (1.95, -1.02, 1.74), (3.05, -1.02, 1.68), (2.86, -0.95, 2.36), (1.95, -0.95, 2.40)], glass, 0.01)]
    out += [box((0.05, 1.7, 0.34), (3.41, 0, 1.08), bevel=0.02, mat=dark())] + [box((0.03, 1.6, 0.03), (3.44, 0, 1.12 + 0.08 * i), bevel=0.005, mat=steel()) for i in range(4)] + [cyl(0.12, 0.05, (3.40, y, 0.98), (0, 90, 0), mat=glass, seg=20) for y in (-0.88, 0.88)] + [box((0.22, 2.3, 0.24), (3.45, 0, 0.55), bevel=0.04, mat=ch), box((0.02, 0.02, 0.6), (1.78, -1.135, 0.95), bevel=0, mat=black()), box((0.16, 0.03, 0.03), (1.95, -1.15, 1.50), mat=steel()), box((0.12, 0.05, 0.34), (3.15, -1.32, 1.85), bevel=0.02, mat=dark()), strut((3.1, -1.1, 2.1), (3.15, -1.3, 2.0), 0.02, mat=ch), cyl(0.06, 1.5, (1.02, 0.85, 1.0), mat=T.iron())]
    def side(y): return [T._solid([(-3.4, y, 1.0), (0.88, y, 1.0), (1.0, y * 1.06, 2.05), (-3.5, y * 1.06, 2.05), (-3.4, y * 0.95, 1.0), (0.88, y * 0.95, 1.0), (1.0, y * 1.01, 2.05), (-3.5, y * 1.01, 2.05)], tub, 0.02)] + [strut((x, y * 1.02, 1.02), (x, y * 1.09, 2.02), 0.09, mat=tub) for x in np.linspace(-3.2, 0.7, 6)]
    out += side(-1.15) + side(1.15) + [box((4.3, 2.2, 0.10), (-1.25, 0, 0.98), mat=tub), box((0.08, 2.35, 1.1), (0.95, 0, 1.0), mat=tub), box((0.10, 2.4, 0.9), (-3.45, 0, 1.0), (0, 0, 0), mat=tub), strut((-3.5, -1.24, 2.07), (1.0, -1.24, 2.07), 0.10, mat=tub), strut((-3.5, 1.24, 2.07), (1.0, 1.24, 2.07), 0.10, mat=tub), box((0.8, 2.3, 0.05), (1.25, 0, 2.62), mat=tub)]
    out.append(grid(lambda u, v: (-3.38 + 4.25 * u, (v - 0.5) * 2.28, 1.72 + 0.62 * (math.sin(math.pi * u) * math.sin(math.pi * v)) ** 0.7 + 0.12 * noise3(u * 7, v * 4, 3) + 0.05 * noise3(u * 22, v * 14, 5)), 70, 40, 0, salt()))
    tread = shared("w_tyre", lambda: _salted(paint("ty", rgb("#363635"), vary=0.2), 0.3)); hub = steel()
    for x, y, flat_ in ((2.45, -1.0, 0.10), (2.45, 1.0, 0), (-1.55, -0.98, 0.05), (-1.55, 0.98, 0), (-2.65, -0.98, 0.12), (-2.65, 0.98, 0)):
        o = lathe([(0.24, -0.15), (0.46, -0.17), (0.52, -0.12), (0.52, 0.12), (0.46, 0.17), (0.24, 0.15)], mat=tread, seg=36); out += place([o, cyl(0.25, 0.22, (0, 0, -0.11), mat=hub, seg=26), cyl(0.09, 0.32, (0, 0, -0.16), mat=T.iron(), seg=16)], (x, y, 0.50 - flat_), (90, 0, 0)) + ([box((1.25, 0.42, 0.06), (x, y - 0.02, 1.08 if x > 0 else 0.98), bevel=0.02, mat=cab if x > 0 else tub)] if y < 0 else [])
    return out + drift(3.4, 1.5, 0.55, 51, (-2.3, -1.1, 0)) + drift(2.2, 1.6, 0.42, 52, (2.9, -0.9, 0)) + drift(1.8, 2.8, 0.40, 53, (3.4, 0.2, 0)) + cubes(9, 0.6, 0.12, 54)


def receiver(z0, pale, st, R=1.72, h=2.3):
    """The drum of tubes at which the whole field looks: white-hot in the middle, dull red towards its rims."""
    def make():
        m = bpy.data.materials.new("receiver")
        if not m.node_tree: m.use_nodes = True
        t, p = kit.Tree(m), kit.principled(m); at = t.node("NewGeometry", 0); z = t.math("DIVIDE", t.math("SUBTRACT", t.xyz(at, 2), z0), h); patch = t.mul(t.math("SUBTRACT", t.noise(at, 1.6, 4.0, 0.6), 0.5), 0.55)
        far = t.math("ADD", t.math("ABSOLUTE", t.math("SUBTRACT", z, 0.5)), patch); heat = t.ramp(far, 0.50, 0.10); c = t.mix(t.ramp(heat, 0.0, 0.45), (*rgb("#a33a17"), 1), (*rgb("#ff9a48"), 1)); c = t.mix(t.ramp(heat, 0.40, 0.85), c, (*rgb("#fff1d6"), 1))
        t.put(p.inputs["Base Color"], t.mix(heat, (*rgb("#4a443f"), 1), c)); t.put(p.inputs["Emission Color"], c); t.put(p.inputs["Emission Strength"], t.math("ADD", t.mul(heat, 0.92), 0.05)); m["ao"] = 0.2; return m
    m = shared("w_receiver", make); a = [2 * math.pi * i / 30 for i in range(30)]
    out = [cyl(R - 0.1, h, (0, 0, z0), mat=dark(), seg=30), welded([cyl(0.165, h, (R * math.cos(b), R * math.sin(b), z0), mat=m, seg=12) for b in a])]
    out += [lathe([(R - 0.2, z), (R + 0.34, z), (R + 0.34, z + 0.16), (R - 0.2, z + 0.22)], mat=pale, seg=30) for z in (z0 - 0.06, z0 + h - 0.12)] + [strut(((R + 0.26) * math.cos(b), (R + 0.26) * math.sin(b), z0), ((R + 0.26) * math.cos(b), (R + 0.26) * math.sin(b), z0 + h), 0.07, mat=st) for b in a[::5]]
    top = z0 + h + 0.1; return out + [cyl(R + 0.1, 0.45, (0, 0, top), r2=R - 0.25, mat=pale, seg=30), cyl(0.5, 0.35, (0.2, 0.3, top + 0.45), mat=st, seg=20), strut((-0.7, -0.4, top + 0.4), (-0.7, -0.4, top + 1.5), 0.10, mat=st), strut((-0.7, -0.4, top + 1.45), (-1.9, -1.5, top + 1.7), 0.08, mat=st), cable((-1.9, -1.5, top + 1.68), (-1.88, -1.5, top + 0.7), 0.02, 0.014, rubber())]


def tower(s):
    """The foot of the mirror tower: a plinth full of pipes and the stump of the shaft."""
    conc, pale, st = concrete(), white("w_plant", "#90938f", rust=0.34, streaks=0.7, scale=0.35, seams=(2.4, 1.6)), steel(); out = [box((9.0, 9.0, 0.35), bevel=0.05, mat=conc), box((8.2, 8.2, 2.9), (0, 0, 0.3), bevel=0.05, mat=conc), box((8.7, 8.7, 0.22), (0, 0, 3.1), bevel=0.04, mat=conc)]
    n = 12; H = 13.0; R0, R1 = 3.05, 2.35; prof = []; rad = lambda z: R0 + (R1 - R0) * z / H
    sh = shared("w_shaft", lambda: _salted(kit.texture("concrete_wall_006", scale=0.28, tint=(0.92, 1.0, 1.08)), 0.16, 0.20, 1.85)); weather(sh, streaks=0.22, grime=0.25)
    ring = lambda z, k=0.0: [((rad(z) + k) * math.cos(2 * math.pi * (i + 0.5) / n), (rad(z) + k) * math.sin(2 * math.pi * (i + 0.5) / n), z) for i in range(n)]; vs = ring(3.2) + ring(6.4) + ring(9.6) + ring(H); fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)]; out.append(kit._mesh("shaft", vs, fs + [tuple(range(3 * n, 4 * n))], sh, 20))
    for z in (6.4, 9.6): out.append(lathe([(rad(z) - 0.1, z - 0.14), (rad(z) + 0.10, z - 0.12), (rad(z) + 0.10, z + 0.12), (rad(z) - 0.1, z + 0.14)], rot=(0, 0, 15), mat=st, seg=n))
    # The working deck under the receiver.
    deck_ = [cyl(3.7, 0.12, (0, 0, H - 1.0), mat=st, seg=n)] + [strut((3.6 * math.cos(a), 3.6 * math.sin(a), H - 0.98), (2.45 * math.cos(a), 2.45 * math.sin(a), H - 2.3), 0.12, mat=st) for a in [2 * math.pi * (i + 0.5) / n for i in range(n)]]; pts = [(3.62 * math.cos(a), 3.62 * math.sin(a), H - 0.88) for a in [2 * math.pi * (i + 0.5) / n for i in range(n + 1)]]; out += deck_ + rail(pts, 1.05, st, 1.0) + [cyl(2.1, 0.35, (0, 0, H), mat=pale, seg=n)] + receiver(H + 0.35, pale, st)
    out += [ball(0.14, (3.55 * math.cos(a), 3.55 * math.sin(a), H - 1.12), mat=glow(DAY, 0.8)) for a in (-1.3, -0.3)] + ladder((0.7, -rad(8) - 0.18, 3.3), H - 4.3, mat=st)
    # Hot lines climb the shaft and drop into the plinth.
    lag = white("w_pipe", "#989a98", rust=0.22, streaks=0.4)
    for a, r, foot in ((-0.95, 0.26, (2.75, -2.75, 4.2)), (-0.62, 0.26, (3.45, -2.75, 4.2)), (-2.05, 0.17, (-2.1, -3.75, 3.2))):
        c, q = math.cos(a), math.sin(a); f = Vector(foot); out += [elbow([((rad(z) + g) * c, (rad(z) + g) * q, z) for z, g in ((11.9, 0.34), (8, 0.36), (6.0, 0.37), (5.4, 0.42))] + [tuple(f + Vector((-0.12 * c, -0.12 * q, 0.75))), tuple(f + Vector((0, 0, 0.4))), foot], r, lag), cyl(r + 0.10, 0.07, (f.x, f.y, 4.40 if r > 0.2 else 3.32), mat=st, seg=24)] + [cyl(r + 0.03, 0.08, ((rad(z) + 0.36) * c, (rad(z) + 0.36) * q, z), mat=st, seg=22) for z in (6.2, 7.7, 9.2, 10.7)]
    out += T.door((1.0, -4.14, 0.35), "#7a8284", 1.1, 2.1, seed=5, lit=DAY) + [box((1.5, 0.10, 0.07), (1.0, -4.30, 2.66), mat=dark()), box((1.3, 0.07, 0.03), (1.0, -4.30, 2.64), bevel=0.004, mat=glow(DAY)), box((1.8, 0.9, 0.18), (1.0, -4.62, 0), mat=conc)] + T.window((2.95, -4.13, 1.5), 1.6, 0.7, DAY, (4, 1), seed=2, power=0.3)
    out += flat([place([box((1.5, 0.12, 1.5), bevel=0.02, mat=pale)] + [box((1.34, 0.05, 0.05), (0, -0.08, 0.10 + 0.135 * i), (30, 0, 0), bevel=0.004, mat=st) for i in range(10)], (4.14, y, 0.95), (0, 0, 90)) for y in (-2.6, -0.8)]) + T.window((4.13, 1.7, 1.5), 1.4, 0.7, None, (3, 1), None, "x")
    out += [cyl(0.72, 2.0, (3.0, 3.1, 3.3), mat=pale, seg=32), ball(0.72, (3.0, 3.1, 5.3), (1, 1, 0.35), pale), box((1.9, 1.5, 1.1), (3.1, -3.1, 3.3), bevel=0.04, mat=pale), cyl(0.24, 0.10, (3.1, -3.5, 4.4), mat=dark(), seg=28)] + rail([(-3.35, -4.25, 3.32), (4.25, -4.25, 3.32), (4.25, 4.2, 3.32)], 1.0, st, 1.4) + T.stairs(-0.35, -3.35, 0.0, 3.3, -4.78, 0.8, st) + [box((0.95, 0.85, 0.06), (-3.82, -4.76, 3.27), mat=st)] + rail([(-3.38, -5.16, 3.32), (-4.27, -5.16, 3.32), (-4.27, -4.30, 3.32)], 1.0, st) + [strut((-4.2, -5.1, 0), (-4.2, -5.1, 3.27), 0.08, mat=st)]
    s.still("mirror_tower_base", flat(out))


def pump(s):
    """The nodding pump, sixteen poses to a stroke."""
    y, dk = white("w_pump", "#868b88", rust=0.42, streaks=0.5, scale=0.6), T.iron(); st = steel(); piv = Vector((0.35, 0, 3.0)); crank = Vector((-1.75, 0, 1.45)); R_, Lb = 0.55, 2.1; out = [box((5.9, 0.20, 0.24), (0, yy, 0.06), mat=dk) for yy in (-0.55, 0.55)] + [box((0.22, 1.5, 0.2), (x, 0, 0.02), mat=dk) for x in (-2.7, -1.2, 0.3, 1.6)] + [box((3.4, 1.7, 0.12), (-1.2, 0, 0), mat=concrete())]
    out += [strut((x, yy, 0.25), tuple(piv + Vector((0, yy * 0.22, -0.05))), 0.15, mat=y) for x in (-0.55, 1.25) for yy in (-0.62, 0.62)] + [strut((0.0, -0.45, 1.3), (0.0, 0.45, 1.3), 0.09, mat=y), strut((0.72, -0.45, 1.3), (0.72, 0.45, 1.3), 0.09, mat=y), box((0.5, 0.5, 0.18), tuple(piv - Vector((0, 0, 0.15))), mat=st)]
    out += [box((1.0, 0.72, 1.0), (-1.75, 0, 0.28), bevel=0.06, mat=y), cyl(0.12, 1.5, (-1.75, 0.75, 1.45), (90, 0, 0), mat=st), box((0.85, 0.75, 0.62), (-2.75, 0, 0.30), bevel=0.05, mat=y), cyl(0.27, 0.7, (-2.75, 0.35, 0.95), (90, 0, 0), mat=st, seg=26), box((0.4, 0.3, 0.7), (-2.45, -0.72, 0.28), bevel=0.02, mat=st), box((0.16, 0.02, 0.05), (-2.45, -0.88, 0.80), bevel=0.003, mat=glow(rgb("#ffc27a")))] + rail([(-3.0, -0.92, 0.1), (-1.0, -0.92, 0.1)], 1.0, dk, 1.0)
    wx = piv.x + 2.25; out += [cyl(0.20, 0.55, (wx, 0, 0), mat=st), cyl(0.28, 0.07, (wx, 0, 0.5), mat=st), cyl(0.12, 0.42, (wx, 0, 0.57), mat=dk), cyl(0.09, 0.7, (wx, 0, 0.75), (90, 0, 0), mat=st), elbow([(wx, -0.68, 0.75), (wx, -0.85, 0.7), (wx, -0.88, 0.2), (wx - 0.4, -0.9, 0.08), (0.6, -0.9, 0.08)], 0.05, st)]; still = flat(out + drift(3.0, 1.2, 0.3, 71, (1.9, -0.4, 0)) + drift(2.2, 1.2, 0.3, 72, (-2.4, 0.5, 0)))
    head = prism([(0, 0.55), (0.28, 0.42), (0.40, 0.15), (0.43, -0.2), (0.36, -0.55), (0.22, -0.85), (0.0, -0.95), (0.05, -0.3)], 0.22, (0, 0.11, 0), (90, 0, 0), 0.02, y)
    beam = place([box((4.1, 0.20, 0.40), (0.0, 0, 0.0), bevel=0.02, mat=y), box((4.1, 0.32, 0.04), (0, 0, 0.40), mat=y), box((4.1, 0.32, 0.04), (0, 0, -0.03), mat=y)], (0, 0, 0)) + place([head], (1.88, 0, 0.32)); pb = bpy.data.objects.new("beam", None); pc = bpy.data.objects.new("crank", None); arm = bpy.data.objects.new("arm", None); rod = bpy.data.objects.new("rod", None)
    for e in (pb, pc, arm, rod): bpy.context.scene.collection.objects.link(e)
    beam += [box((0.16, 0.86, 0.14), (-2.0, 0, -0.10), bevel=0.02, mat=dk)]
    for o in beam: o.parent = pb
    pb.location = piv; pc.location = crank; weights = []
    for yy in (-0.50, 0.50): weights += [box((1.35, 0.10, 0.22), (0.28, yy, -0.11), mat=dk), prism([(0.0, -0.16), (-0.75, -0.48), (-1.05, -0.30), (-1.05, 0.30), (-0.75, 0.48), (0.0, 0.16)], 0.14, (0, yy + (0.07 if yy > 0 else 0.07), 0), (90, 0, 0), 0.02, y)]
    for o in weights: o.parent = pc
    tail = Vector((-Lb + 0.10, 0, 0)); L = (piv + tail - (crank + Vector((0, 0, 0)))).length; arms = [strut((0, yy, 0), (0, yy * 0.55, L), 0.075, mat=st) for yy in (-0.60, 0.60)]
    for o in arms: o.parent = arm
    rods = [cyl(0.024, 1.75, (0, 0, -0.75), mat=st, seg=10), box((0.30, 0.34, 0.10), (0, 0, 0.72), mat=dk)] + [cyl(0.012, 1.25, (0, yy, 0.78), mat=dk, seg=8) for yy in (-0.10, 0.10)]
    for o in rods: o.parent = rod
    def pose(i):
        a = -2 * math.pi * i / 16; pin = crank + Vector((R_ * math.cos(a), 0, R_ * math.sin(a))); pc.rotation_euler = (0, -a, 0); lo, hi = -0.6, 0.6
        for _ in range(40):
            t = (lo + hi) / 2; end = piv + Vector((tail.x * math.cos(t), 0, tail.x * math.sin(t)))
            if (end - pin).length > L: lo = t
            else: hi = t
        pb.rotation_euler = (0, -t, 0); d = end - pin; arm.location = pin; arm.rotation_euler = (0, math.atan2(d.x, d.z), 0); rod.location = (wx, 0, 1.05 + 2.25 * math.sin(t)); bpy.context.view_layer.update()
    s.anim("pump_jack", still + [pb, pc, arm, rod], 16, pose, fps=5, dirs=1)


def salting(s):
    """Two machines of Cinder's yard that work salt here: the same steel, white loads."""
    import cinder as C
    before = kit._extent, kit.family, C.lay, C.ink, C.smoke, C.soil; C.many(); C.STOCK.clear(); lay = C.lay
    C.lay = lambda me, at, normal=(0, 0, 1), yaw=0.0, roll=(0, 0), k=1.0, sink=0.0, tint=(1, 1, 1), char=0.0: lay(me, at, normal, yaw, roll, k, sink, tuple(max(0.9, v) for v in tint)); C.ink = lambda rnd: (rnd.uniform(0.90, 1.05),) * 3; C.smoke = lambda objs, *a: objs; C.soil = lambda objs, **k: None
    rnd = random.Random(6); m = salt("w_load")
    small = [C.stock(f"lump{i}", lambda i=i: kit.dent(box((rnd.uniform(0.09, 0.20), rnd.uniform(0.08, 0.16), rnd.uniform(0.07, 0.13)), bevel=0.018, mat=m), 0.03, 5.0, i), None, 260) for i in range(9)] + [C.stock(f"chip{i}", lambda i=i: broken(rnd.uniform(0.22, 0.34), rnd.uniform(0.16, 0.26), 0.05, rnd, m, 1)[0], None, 320) for i in range(5)]
    mid = [C.stock(f"slab{i}", lambda i=i: broken(rnd.uniform(0.42, 0.62), rnd.uniform(0.34, 0.50), 0.09, rnd, m, 1)[0], None, 500) for i in range(5)]
    C.MATS["crust"] = m; stuff = (mid, mid, small, small); M = dict(rust=shared("w_rust", lambda: _salted(kit.texture("rusty_metal_03", tint=(0.62, 0.50, 0.44)), 0.25)), steel=steel(), dark=dark(), yellow=shared("w_yellow", lambda: _salted(coat("#957c40", dict(grime=0.4), rust=0.55, streaks=0.6, scale=0.8, fade=0.35, seed=12), 0.42)), window=dark(), black=black())
    try:
        for name, make in (("bulldozer_salt", C.bulldozer), ("conveyor_salt", C.conveyor)): objs = make(stuff, M); s.still(name, objs); kit.drop(*objs)
    finally: kit._extent, kit.family, C.lay, C.ink, C.smoke, C.soil = before


SHEETS = {"heliostat_1": turning(1), "heliostat_2": turning(2), "heliostat_3": turning(3), "salt": salts, "ridges": ridges, "low": low, "hut": hut, "high": high, "tower": tower, "pump": pump, "salting": salting}

if __name__ == "__main__": T.main("white", SHEETS)

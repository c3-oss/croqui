"""Low Water: offices, buses and boats in a metre of green water. The water surface is z = 0.

    tools/heavy blender -b --factory-startup -P forge/lowwater.py -- [towers fronts small signs marks]

`small:kiosk,raft` draws only those, into `.build/look/`.
"""
import functools, math, os, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh, bpy
import numpy as np
from mathutils import Matrix, Vector
import kit
from kit import rgb
import cinder
from cinder import Mound, STOCK, crumple, draw, ink, keep, lay, put, raw, source, span, stock, thin


# ---------------------------------------------------------------- water marks

def soak(m, level=.55, slime=1.0, wet=.85):
    """Marks one material once: stained above `level`, slimy below it, wet at the surface, fading into green under it."""
    p = kit.principled(m)
    if not p or m.get("drowned"): return
    m["drowned"] = 1; m["gb"] = 0; t = kit.Tree(m); at = t.node("NewGeometry", 0); z = t.xyz(at, 2); n, f = t.noise(at, 2.4), t.noise(at, 15.0); c = t.source(p.inputs["Base Color"])
    zz = t.math("ADD", z, t.mul(t.math("SUBTRACT", n, .5), .5)); thin_ = t.node("Mapping", Vector=at, Scale=(1, 1, .05)); drip = t.ramp(t.noise(thin_, 7.0, 3.0), .42, .62)
    c = t.mix(t.mul(t.ramp(zz, level + 1.6, level), t.math("ADD", .25, t.mul(drip, .45))), c, (.045, .042, .026, 1))
    band = t.mul(t.mul(t.ramp(zz, level + .10, level + .03), t.ramp(zz, level - .07, level)), t.ramp(f, .38, .6)); c = t.mix(t.mul(band, .55), c, (.30, .29, .23, 1))
    c = t.mix(t.mul(t.ramp(zz, level + .02, level - .28), .92 * slime), c, t.mix(t.ramp(t.math("ADD", t.mul(f, .4), t.mul(t.noise(t.node("Mapping", Vector=at, Scale=(1, 1, .22)), 11.0, 4.0), .6)), .36, .68), (.018, .027, .011, 1), (.080, .096, .042, 1)))
    c = t.mix(t.mul(t.ramp(t.math("ADD", z, t.mul(t.math("SUBTRACT", f, .5), .12)), .13, .03), wet), c, (.007, .011, .008, 1)); under = t.ramp(z, .004, -.004)
    t.put(p.inputs["Base Color"], t.mix(under, c, (.010, .032, .022, 1))); own = t.source(p.inputs["Alpha"]); show = t.math("MAXIMUM", t.math("SUBTRACT", 1.0, under), t.mul(t.ramp(z, -.26, -.01), .5))
    t.put(p.inputs["Alpha"], show if own == 1.0 else t.mul(show, own))


def drown(objs, level=.55, slime=1.0):
    for m in {s.material for o in objs for s in o.material_slots if s.material}: soak(m, level, slime)
    return objs


def warped(t, at, k=.35, scale=1.4): return t.node("VectorMath", 0, {"operation": "ADD"}, _0=at, _1=t.node("VectorMath", 0, {"operation": "SCALE"}, _0=t.node("TexNoise", 1, Vector=at, Scale=scale, Detail=4.0), Scale=k))


def cracks(t, at, scale, width, where):
    """Thin broken lines, only where the noise `where` = (scale, from) allows them."""
    d = t.node("TexVoronoi", 0, {"feature": "DISTANCE_TO_EDGE"}, Vector=warped(t, at), Scale=scale); return t.mul(t.ramp(d, width, width * .25), t.ramp(t.noise(at, where[0], 2.0), where[1], where[1] + .06))


def age(m, joint=(2.4, 1.2), sill=None):
    """What a facade shows from near: joints, cracks, places where the face came off, black and white runs. `sill` is the height of the lowest one."""
    p = kit.principled(m); t = kit.Tree(m); m["gb"] = 0; at = t.node("NewGeometry", 0); x, y, z = (t.xyz(at, i) for i in range(3)); c = t.source(p.inputs["Base Color"]); run = t.node("Mapping", Vector=at, Scale=(1, 1, .055))
    line = lambda v, w: t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", t.math("FRACT", t.mul(v, 1 / w)), .5)), .5 - .014 / w, .5 - .005 / w)
    if joint: up = t.math("SUBTRACT", 1.0, t.math("ABSOLUTE", t.xyz(t.node("NewGeometry", 1), 2))); c = t.mix(t.mul(t.math("MAXIMUM", line(t.math("ADD", x, y), joint[0]), line(z, joint[1])), t.mul(up, .55)), c, (.040, .036, .029, 1))
    c = t.mix(t.mul(t.mul(t.ramp(t.noise(run, 4.2, 4.0), .50, .70), t.ramp(t.noise(at, .75, 2.0), .40, .62)), .55), c, (.050, .050, .038, 1)); c = t.mix(t.mul(t.mul(t.ramp(t.noise(run, 9.0, 3.0), .62, .74), t.ramp(t.noise(at, .5, 2.0), .52, .66)), .40), c, (.44, .43, .38, 1))
    if sill: below = t.mul(t.math("FRACT", t.mul(t.math("SUBTRACT", sill, z), 1 / 3.5)), 3.5); c = t.mix(t.mul(t.mul(t.ramp(below, 1.5, .0), t.ramp(t.noise(run, 6.5, 3.0), .40, .60)), .82), c, (.024, .024, .018, 1))
    off = t.ramp(t.noise(at, 1.7, 7.0, .68), .665, .685); rough = t.noise(at, 34.0, 3.0); c = t.mix(t.mul(off, .85), c, t.mix(t.ramp(rough, .35, .65), (.075, .060, .046, 1), (.215, .180, .140, 1)))
    t.put(p.inputs["Base Color"], t.mix(t.mul(t.mul(cracks(t, at, .62, .011, (.8, .50)), t.ramp(t.noise(at, .17, 2.0), .50, .56)), .72), c, (.022, .020, .017, 1)))


@functools.cache
def metals():
    M = dict(concrete=kit.texture("concrete_wall_008", scale=.35, tint=(.66, .66, .63)), precast=kit.texture("precast_concrete_wall", scale=.3, tint=(.70, .69, .64)), slab=kit.texture("dirty_concrete", scale=.4, tint=(.55, .54, .51)), tile=kit.texture("rectangular_facade_tiles", scale=.35, tint=(.62, .60, .56)), stone=kit.texture("granite_tile", scale=.45, tint=(.92, .92, .90)),
             brick=kit.texture("brick_wall_006", scale=.45, tint=(.40, .42, .44)), carpet=kit.texture("dirty_carpet", scale=.4, tint=(.36, .37, .36)), plaster=kit.texture("ceiling_interior", scale=.4, tint=(.5, .5, .46)), wood=kit.texture("weathered_planks", scale=.7, tint=(.80, .78, .72)), ply=kit.texture("plywood", scale=.4, tint=(.62, .56, .48)),
             rust=kit.texture("rusty_metal_03", tint=(.62, .50, .44)), steel=kit.texture("rusty_painted_metal", tint=(.42, .46, .48)), alu=kit.paint("alu", rgb("#7d8280"), vary=.1), bronze=kit.paint("bronze", rgb("#54483a"), vary=.1), dark=kit.paint("iron", rgb("#33363a")), black=kit.paint("hole", (.010, .012, .012), vary=0), cable=kit.paint("cable", rgb("#232527")), rope=kit.paint("rope", rgb("#8c7f66")))
    for n, c in (("span_a", "#4a5a5c"), ("span_b", "#5b6058"), ("span_c", "#6d6250")): M[n] = kit.paint(n, rgb(c), vary=.12)
    for k, m in M.items():
        if k not in ("black", "cable"): kit.weather(m, space="world", grime=.45, streaks=.25, moss=0 if k in ("carpet", "ply", "wood", "tile") else .12 if k == "slab" else .20, **({"rust": .25} if k in ("rust", "steel", "alu") else {}))
    for k, joint, sill in (("concrete", (2.4, 1.2), None), ("precast", (2.4, 1.2), 3.25), ("stone", None, None), ("tile", None, 3.60), ("brick", None, 3.60)): age(M[k], joint, sill)
    for n, m, dirt in (("deck", kit.texture("weathered_planks", scale=.7, tint=(1.12, 1.22, 1.26)), {}), ("deck_ply", kit.texture("plywood", scale=.4, tint=(.58, .68, .74)), {}), ("deck_steel", kit.texture("rusty_painted_metal", tint=(.50, .54, .56)), dict(rust=.3)), ("deck_blue", kit.paint("deck_blue", rgb("#53666c"), vary=.15), dict(rust=.2, wear=.5))):
        M[n] = m; kit.weather(m, space="world", grime=.38, streaks=.12, moss=.07, **dirt); soak(m, -.16, .8, .45)
    M["indoors"] = w = kit.paint("indoors", (.012, .020, .017), alpha=.86, vary=.2); w["drowned"] = 1
    for n, c, a in (("glass_a", "#3d4c50", .72), ("glass_b", "#51646a", .80), ("glass_c", "#2d393c", .66), ("glass_d", "#6a7a78", .86)):
        M[n] = g = kit.paint(n, rgb(c), alpha=a, vary=.05); t = kit.Tree(g); p = kit.principled(g); at = t.node("NewGeometry", 0); streak = t.noise(t.node("Mapping", Vector=at, Scale=(1, 1, .09)), 5.0)
        c = t.mix(t.mul(t.ramp(streak, .40, .75), .55), t.source(p.inputs["Base Color"]), (.16, .165, .14, 1)); x, y, z = (t.xyz(at, i) for i in range(3)); sky = t.math("SINE", t.math("ADD", t.mul(t.math("ADD", x, y), 2.1), t.math("ADD", t.mul(z, 1.5), t.mul(t.noise(at, .6, 1.0), 5.0)))); c = t.mix(t.mul(t.ramp(sky, .55, .80), .20), c, (.24, .33, .30, 1))
        film = t.mul(t.ramp(t.noise(at, 2.6, 6.0), .46, .70), .38); c = t.mix(film, c, (.19, .185, .15, 1)); foot = t.mul(t.ramp(t.math("ADD", t.math("FRACT", t.mul(t.math("SUBTRACT", z, 3.26), 1 / 3.5)), t.mul(t.noise(at, 7.0), .16)), .34, .06), .80); c = t.mix(foot, c, (.052, .050, .032, 1))
        split = t.math("MAXIMUM", cracks(t, at, 1.5, .010, (.55, .56)), t.mul(cracks(t, at, 5.0, .030, (.55, .64)), .8)); t.put(p.inputs["Base Color"], t.mix(t.mul(split, .85), c, (.42, .47, .45, 1)))
        t.put(p.inputs["Alpha"], t.math("ADD", a, t.math("ADD", t.math("MAXIMUM", t.mul(foot, .25), t.mul(film, .4)), t.mul(t.ramp(streak, .45, .7), .25)), True))
    M["blind"] = b = kit.paint("blind", rgb("#8d8b7c"), vary=.1); t = kit.Tree(b); p = kit.principled(b); z = t.xyz(t.node("NewGeometry", 0), 2); t.put(p.inputs["Base Color"], t.mix(t.ramp(t.math("SINE", t.mul(z, 70.0)), -.2, .5), (.05, .05, .045, 1), t.source(p.inputs["Base Color"])))
    for n, c, k in (("lit_cold", "#bfe0e4", .62), ("lit_warm", "#ffca85", .62), ("lit_blue", "#cfe0ff", .62)):
        M[n] = w = kit.paint(n, (.05, .06, .06), vary=0); t = kit.Tree(w); p = kit.principled(w); at = t.node("NewGeometry", 0); z = t.xyz(at, 2); slat = t.ramp(t.math("SINE", t.mul(z, 70.0)), -.5, .4)
        t.put(p.inputs["Emission Color"], (*rgb(c), 1)); t.put(p.inputs["Emission Strength"], t.mul(t.mul(t.ramp(t.noise(at, .9), .25, .65), k), t.math("ADD", .35, t.mul(slat, .65))))
    return M


@functools.cache
def office_stock():
    d = dict(grime=.5, dust=.3, moss=.2); S = lambda n, i, s, f=700, **k: stock(n, i, s, f, **{**d, **k}); furniture = [S("o_desk", "metal_office_desk", 1.6, 700), S("o_chair", "675f34f7", .97, 900), S("o_chair2", "af2f07d0", 1.0, 900, fade=.4), S("o_cabinet", "619484b7", 1.4, 500), S("o_cooler", "4b88c4c4", 1.35, 600), S("o_drawer", "drawer_cabinet", .8, 600)]
    paper = kit.paint("paper", rgb("#a9a797"), vary=.2); film = kit.paint("float", rgb("#c9c8c0"), vary=.2); wood = kit.paint("lath", rgb("#8d8271"), vary=.25)
    sheets = [stock(f"o_paper{i}", lambda i=i: crumple(.21, .29, 5, .025, i * 9.1, paper), None, 200, grime=.4) for i in range(3)]
    loose = sheets * 3 + [stock("o_film", lambda: crumple(.5, .4, 9, .09, 4, film), None, 300, grime=.4), stock("o_bottle", lambda: kit.lathe([(.001, 0), (.04, .005), (.04, .17), (.015, .23), (.015, .26), (.001, .262)], seg=10, mat=film), None, 100, grime=.3), stock("o_lath", lambda: kit.box((.9, .09, .025), mat=wood), None, 60, grime=.5), stock("o_board", lambda: kit.box((1.3, .3, .03), mat=wood), None, 60, grime=.5)]
    chunk = stock("o_chunk", lambda: kit.dent(kit.box((.4, .3, .22), mat=kit.paint("chunk", rgb("#85827a"), vary=.2), bevel=.03), .12, 4, 3, cuts=2), None, 200, grime=.4, moss=.3)
    tiles = stock("o_tile", lambda: kit.box((.6, .6, .02), mat=paper), None, 40, grime=.5)
    for m in {m for me in {*sheets, *loose} for m in me.materials}: soak(m, -.22, .4, .22)
    return dict(furniture=furniture, sheets=sheets, loose=loose, chunk=chunk, tile=tiles)


# ---------------------------------------------------------------- offices

class Face:
    """One of the two walls that the viewer sees: u runs along it, o points out of it."""
    def __init__(s, side, W, D): s.side, s.W, s.D, s.L, s.turn = side, W, D, W if side == "front" else D, 0 if side == "front" else 90
    def at(s, u, o, z): return Vector((u, -s.D / 2 - o, z)) if s.side == "front" else Vector((s.W / 2 + o, u, z))
    def box(s, su, so, sz, u, o, z, mat, bevel=.008, tilt=0): return kit.box((su, so, sz), tuple(s.at(u, o, z)), (tilt, 0, s.turn), bevel=bevel, mat=mat)
    def plate(s, pts, u, o, z, mat, th=.012): return kit.prism(pts, th, tuple(s.at(u, o, z)), (90, 0, s.turn), bevel=0, mat=mat)


def pane(f, w, h, u, z, rnd, M, wreck, lit, tints, o=-.02):
    """Glass in one frame: whole, cracked away, boarded, behind blinds, or with the light still on."""
    r = rnd.random()
    if r < lit: return [f.box(w, .02, h, u, o, z, M[rnd.choice(["lit_cold", "lit_cold", "lit_warm", "lit_blue"])], 0)]
    if r < lit + wreck:
        k = rnd.random(); g = M[rnd.choice(tints)]
        if k < .16: return [f.box(w, .03, h * rnd.uniform(.55, 1), u, o + .03, z, M["ply"], .003)]
        if k < .55:
            out = []
            for cx, cz, sx, sz in ((-1, 0, 1, 1), (1, 0, -1, 1), (-1, 1, 1, -1), (1, 1, -1, -1)):
                if rnd.random() < .7: a, b = rnd.uniform(.15, .55) * w, rnd.uniform(.12, .6) * h; out.append(f.plate([(0, 0), (sx * a, 0), (sx * a * .45, sz * b * .35), (0, sz * b)] if sx * sz > 0 else [(0, 0), (0, sz * b), (sx * a * .45, sz * b * .35), (sx * a, 0)], u + cx * w / 2, o, z + cz * h, g))
            return out
        if k < .7: return [f.box(w, .012, h * rnd.uniform(.3, .9), u, o - .10, z + h * .1, M["blind"], 0, rnd.uniform(-3, 3))]
        return []
    out = [f.box(w, .02, h, u, o, z, M[rnd.choice(tints)], 0)]
    if rnd.random() < .22: d = rnd.uniform(.25, .95) * h; out.append(f.box(w - .06, .012, d, u, o - .10, z + h - d, M["blind"], 0))
    return out


def curtain(f, z, h, rnd, M, look, wreck, lit):
    """Glass skin: a dark band per floor and bays of 1.5 m."""
    n = max(1, round(f.L / 1.5)); b = f.L / n; out = []
    for i in range(n):
        u = -f.L / 2 + b * (i + .5)
        if rnd.random() > wreck * .22: out.append(f.box(b - .05, .05, .96, u, .01, z - .28, M[look["span"]], .004, rnd.gauss(0, 1.5) if rnd.random() < wreck * .3 else 0))
        out += pane(f, b - .07, h - 1.04, u, z + .72, rnd, M, wreck, lit, look["glass"])
    for i in range(n + 1): out.append(f.box(.075, .17, h, max(-f.L / 2 + .04, min(f.L / 2 - .04, -f.L / 2 + b * i)), .035, z - .28, M[look["frame"]], .006))
    for zz in (z + .68, z + h - .33): out.append(f.box(f.L, .11, .06, 0, .03, zz, M[look["frame"]], .006))
    return out


def precast(f, z, h, rnd, M, look, wreck, lit):
    """Deep concrete frames with a window sunk in each."""
    n = max(1, round(f.L / 2.6)); b = f.L / n; out = [f.box(f.L, .42, .85, 0, .02, z - .30, M[look["wall"]], .02)]
    for i in range(n + 1): out.append(f.box(.52, .50, h, max(-f.L / 2 + .26, min(f.L / 2 - .26, -f.L / 2 + b * i)), .04, z - .28, M[look["wall"]], .03))
    for i in range(n):
        u = -f.L / 2 + b * (i + .5); w = b - .52; hh = h - .87
        for j in (-1, 1): out += pane(f, w / 2 - .06, hh - .08, u + j * w / 4, z + .58, rnd, M, wreck, lit, look["glass"], -.20)
        out += [f.box(.06, .09, hh, u + x, -.18, z + .55, M[look["frame"]], .004) for x in (-w / 2 + .03, 0, w / 2 - .03)] + [f.box(w, .09, .06, u, -.18, zz, M[look["frame"]], .004) for zz in (z + .55, z + h - .36, z + 1.35)]
        if rnd.random() < .28: out.append(put(stock("o_aircon", cinder.aircon, .85, 900, grime=.5, rust=.3), f.at(u + rnd.uniform(-.4, .4), .32, z + .55), (0, 0, f.turn), 1, (.75,) * 3))
    return out


def ribbon(f, z, h, rnd, M, look, wreck, lit):
    """Long windows between bands of tile or brick."""
    n = max(1, round(f.L / 1.25)); b = f.L / n; out = [f.box(f.L, .30, 1.35, 0, .03, z - .45, M[look["wall"]], .012), f.box(f.L + .02, .40, .07, 0, .05, z + .90, M["concrete"], .01)]
    for i in range(n): out += pane(f, b - .06, h - 1.50, -f.L / 2 + b * (i + .5), z + .98, rnd, M, wreck, lit, look["glass"], -.06)
    out += [f.box(.06, .12, h - 1.42, max(-f.L / 2 + .03, min(f.L / 2 - .03, -f.L / 2 + b * i)), -.03, z + .95, M[look["frame"]], .004) for i in range(n + 1)]
    return out + [f.box(.45, .34, h, u, .04, z - .45, M[look["wall"]], .015) for u in (-f.L / 2 + .22, f.L / 2 - .22)]


def lobby(f, rnd, M, look, sign, wreck):
    """The ground floor from the water up: clad piers, tall panes, a canopy, and the name of whoever paid for it."""
    n = max(1, round(f.L / 3.0)); b = f.L / n; out = [f.box(f.L, .42, .42, 0, .06, 2.28, M[look["base"]], .015)]
    for i in range(n + 1): out.append(f.box(.62, .46, 3.4, max(-f.L / 2 + .31, min(f.L / 2 - .31, -f.L / 2 + b * i)), .05, -1.0, M[look["base"]], .02))
    for i in range(n):
        u = -f.L / 2 + b * (i + .5); w = b - .62
        for j in (-1, 1):
            for lo, hh in ((-.5, 1.82), (1.40, .84)): out += pane(f, w / 2 - .05, hh, u + j * w / 4, lo, rnd, M, wreck * 1.4, .10, look["glass"], -.10)
        out += [f.box(.07, .10, 3.2, u + x, -.08, -.9, M[look["frame"]], .004) for x in (-w / 2 + .03, 0, w / 2 - .03)] + [f.box(w, .10, .07, u, -.08, 1.33, M[look["frame"]], .004)]
    if sign:
        text, u, canopy = sign; name = letters(text, .52, rnd); out += [put_text(o, f, u, 2.86 if canopy else 2.40, .30 if canopy else .25) for o in name]
        if canopy: L = min(f.L * .55, 5.2); out += [f.box(L, 1.5, .20, u, .85, 2.52, M["alu"], .02), f.box(L - .3, 1.3, .03, u, .85, 2.49, M["lit_cold"], 0)] + [kit.pipe([f.at(u + x, 1.5, 2.72), f.at(u + x * .95, .2, 4.0)], .018, M["dark"], False) for x in (-L / 2 + .2, L / 2 - .2)]
    return out


def letters(text, size, rnd, mat=None, depth=.05, tube=0.0, lost=.18):
    """Standing letters, one object each, some of them gone or hanging."""
    mat = mat or kit.paint("letters", rgb("#a39f90"), vary=.15); out, x = [], 0.0
    for ch in text:
        if ch == " ": x += size * .45; continue
        cu = bpy.data.curves.new("letter", "FONT"); cu.body = ch; cu.size = size * 1.2; cu.font = kit.font()
        if tube: cu.fill_mode = "NONE"; cu.bevel_depth = tube; cu.bevel_resolution = 2
        else: cu.extrude = depth / 2; cu.bevel_depth = .004
        o = bpy.data.objects.new("letter", cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); w = o.dimensions.x; cu.materials.append(mat); o["x"], o["w"] = x, w; x += w + size * .13
        if rnd.random() < lost and not tube: bpy.data.objects.remove(o); continue
        o["fall"] = rnd.uniform(-35, 35) if rnd.random() < lost * .6 else rnd.uniform(-1.5, 1.5); out.append(o)
    for o in out: o["x"] -= x / 2
    return out


def put_text(o, f, u, z, out):
    o.matrix_world = Matrix.Translation(f.at(u + o["x"], out, z)) @ Matrix.Rotation(math.radians(f.turn), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(o["fall"]), 4, "Z"); return o


def ragged(w, d, rnd, bite, step=.45):
    """The outline of a broken slab, whole on the two far sides."""
    a = [(x, -d / 2 + max(0, rnd.gauss(bite, bite * .7))) for x in np.arange(-w / 2, w / 2 - bite, step)]; b = [(w / 2 - max(0, rnd.gauss(bite, bite * .7)), y) for y in np.arange(-d / 2 + bite * 1.5, d / 2, step)]
    return a + b + [(w / 2 - .1, d / 2), (-w / 2, d / 2)]


def broken_top(W, D, z, rnd, M, S, tall=3.2):
    """Where the upper floors tore off."""
    out = [kit.prism(ragged(W - .1, D - .1, rnd, .5), .3, (0, 0, z - .3), mat=M["slab"], bevel=.01)]; nx, ny = max(2, round(W / 3.6) + 1), max(2, round(D / 3.6) + 1)
    for i in range(nx):
        for j in range(ny):
            x, y = -W / 2 + .6 + i * (W - 1.2) / (nx - 1), -D / 2 + .6 + j * (D - 1.2) / (ny - 1); far = (j / (ny - 1) + 1 - i / (nx - 1)) / 2; h = max(.25, tall * far * rnd.uniform(.5, 1.05)); c = kit.dent(kit.box((.46, .46, h), (0, 0, 0), bevel=.03, mat=M["concrete"]), .03, 3, i * 7 + j, cuts=1); c.location = (x, y, z); out.append(c)
            out += [kit.pipe([(x + a, y + b, z + h - .1), (x + a * 1.2 + rnd.gauss(0, .05), y + b * 1.2 + rnd.gauss(0, .05), z + h + rnd.uniform(.2, .5)), (x + a * 2 + rnd.gauss(0, .25), y + b * 2 + rnd.gauss(0, .25), z + h + rnd.uniform(.3, .9))], .012, M["rust"]) for a in (-.15, .15) for b in (-.15, .15)]
    if min(W, D) > 4:
        up = kit.prism(ragged(W * .55, D * .5, rnd, .6), .28, (0, 0, 0), mat=M["slab"], bevel=.01); up.matrix_world = Matrix.Translation((-W * .22, D * .22, z + tall * .92)) @ Matrix.Rotation(math.radians(-4), 4, "X"); down = kit.prism(ragged(W * .42, D * .55, rnd, .5), .25, (0, 0, 0), mat=M["slab"], bevel=.01); down.matrix_world = Matrix.Translation((W * .12, 0, z + .75)) @ Matrix.Rotation(math.radians(17), 4, "Y") @ Matrix.Rotation(math.radians(9), 4, "X"); out += [up, down]
    for i in range(int(W * D * 1.6)): x, y = rnd.uniform(-W / 2 + .4, W / 2 - .5), rnd.uniform(-D / 2 + .4, D / 2 - .4); out.append(lay(rnd.choice([S["chunk"]] * 3 + [S["tile"], *S["loose"][-3:]]), (x, y, z), (rnd.gauss(0, .3), rnd.gauss(0, .3), 1), rnd.uniform(0, 6), (rnd.gauss(0, .4), rnd.gauss(0, .4)), rnd.uniform(.4, 1.3), .1, (rnd.uniform(.6, 1),) * 3))
    return out


def parapet(f, z, high, rnd, M, S):
    """The wall around a roof on a side that the viewer sees, with two or three pieces gone."""
    L = f.L + .15
    if f.L < 4: return [f.box(L, .28, high, 0, 0, z - .1, M["concrete"]), f.box(L + .14, .42, .07, 0, 0, z + .85, M["alu"])]
    n = 2 if L < 10 else 3; gaps = []; top, out = [(L / 2, 0), (L / 2, high)], []
    for i in range(n): c = -L / 2 + L * (i + rnd.uniform(.35, .65)) / n; w = rnd.uniform(.45, .95); gaps.append((c - w, c + w))
    for a, b in reversed(gaps):
        deep = rnd.uniform(.35, .75); us = np.linspace(b, a, 7); top += [(b, high)] + [(u + rnd.gauss(0, .04), high - deep * (.55 + .45 * math.sin(math.pi * (j + 1) / 6)) * rnd.uniform(.75, 1.1)) for j, u in enumerate(us[1:-1])] + [(a, high)]
        out += [kit.pipe([f.at(u, 0, z + .1), f.at(u + rnd.gauss(0, .04), rnd.gauss(0, .06), z + .62), f.at(u + rnd.gauss(0, .16), rnd.gauss(.05, .14), z + rnd.uniform(.6, .95))], .011, M["rust"]) for u in np.linspace(a + .15, b - .15, 5)] + [lay(S["chunk"], f.at(rnd.uniform(a - .3, b + .3), -rnd.uniform(.3, 1.1), z), yaw=rnd.uniform(0, 6), k=rnd.uniform(.4, 1.2), tint=(rnd.uniform(.7, 1),) * 3) for _ in range(6)]
        out.append(f.box(rnd.uniform(.8, 1.3), .42, .07, (a + b) / 2 + rnd.uniform(-.3, .3), -.75, z + .03, M["alu"], .01, rnd.uniform(5, 14)))
    out.append(f.plate(top + [(-L / 2, high), (-L / 2, 0)], 0, -.14, z - .1, M["concrete"], .28)); runs = zip([-L / 2 - .07] + [b for _, b in gaps], [a for a, _ in gaps] + [L / 2 + .07])
    for a, b in runs:
        k = max(1, round((b - a) / 1.9)); s = (b - a) / k
        for i in range(k): out.append(f.box(s - .012, .42, .07, a + s * (i + .5), rnd.gauss(0, .012), z + .85 + (.003 if f.turn else 0), M["alu"], .008, rnd.gauss(0, .5)))
    return out


def roof_top(W, D, z, rnd, M, S):
    """A flat roof with its machinery."""
    out = [kit.box((W - .1, D - .1, .3), (0, 0, z - .3), mat=M["slab"]), kit.box((W + .16, .28, .95), (0, D / 2, z - .1), mat=M["concrete"]), kit.box((.284, D + .15, .944), (-W / 2, 0, z - .1), mat=M["concrete"])] + parapet(Face("front", W, D), z, .95, rnd, M, S) + parapet(Face("right", W, D), z, .944, rnd, M, S)
    if min(W, D) > 4:
        out += [kit.box((2.6, 2.0, 2.1), (-W * .2, D * .2, z), mat=M["tile"]), kit.box((2.8, 2.2, .12), (-W * .2, D * .2, z + 2.1), mat=M["slab"]), kit.box((.05, .9, 1.9), (-W * .2 + 1.32, D * .2, z), mat=M["steel"]), kit.box((1.9, 1.4, 1.3), (W * .22, .3, z + .2), mat=M["alu"]), kit.cyl(.5, .12, (W * .22 - .4, .3, z + 1.5), mat=M["dark"]), kit.cyl(.5, .12, (W * .22 + .45, .3, z + 1.5), mat=M["dark"])]
        out += [kit.pipe([(W * .22 - .9, .3, z + .8), (-.4, .4, z + .8), (-.4, D * .2, z + .8), (-W * .2 + 1.2, D * .2, z + .8)], .2, M["alu"], False), kit.pipe([(-W * .32, D * .3, z + 2.2), (-W * .32, D * .3, z + 5.4)], .03, M["dark"], False)] + [kit.pipe([(-W * .32 - w, D * .3, z + h), (-W * .32 + w, D * .3, z + h)], .012, M["dark"], False) for w, h in ((.5, 4.4), (.4, 4.8), (.28, 5.2))]
    return out + [lay(rnd.choice([S["chunk"], S["tile"], *S["loose"]]), (rnd.uniform(-W / 2 + .5, W / 2 - .5), rnd.uniform(-D / 2 + .5, D / 2 - .5), z), yaw=rnd.uniform(0, 6), k=rnd.uniform(.5, 1), tint=(rnd.uniform(.6, 1),) * 3) for _ in range(int(W * D * .4))]


LOOKS = {"teal": dict(span="span_a", frame="alu", glass=["glass_a", "glass_b", "glass_b", "glass_c"], base="stone", skin=curtain), "bronze": dict(span="span_c", frame="bronze", glass=["glass_c", "glass_c", "glass_a"], base="stone", skin=curtain),
         "grid": dict(wall="precast", frame="dark", glass=["glass_a", "glass_c", "glass_d"], base="concrete", skin=precast), "tile": dict(wall="tile", frame="alu", glass=["glass_b", "glass_a", "glass_d"], base="stone", skin=ribbon), "brick": dict(wall="brick", frame="bronze", glass=["glass_a", "glass_c"], base="concrete", skin=ribbon)}


def building(W, D, floors, look, top, seed, sign=None, wreck=.25, lit=.05, cut=None):
    """`floors` above the lobby. `sign` is (text, face 0 or 1, place along it, canopy)."""
    M, S, rnd, L = metals(), office_stock(), random.Random(seed), LOOKS[look]; faces = [Face("front", W, D), Face("right", W, D)]; h = 3.5; z0 = 2.7; levels = [z0 + h * i for i in range(floors + 1)]; H = levels[-1]
    out = [kit.box((.22, D, H + 1.14), (-W / 2 + .11, 0, -1), mat=M["concrete"]), kit.box((W, .22, H + 1.12), (0, D / 2 - .11, -1), mat=M["concrete"]), kit.grid(lambda u, v: ((u - .5) * (W - .2), (v - .5) * (D - .2), .006), 2, 2, 0, M["indoors"])]
    out.append(kit.box((.584, .584, 3.75), (W / 2, -D / 2, -1), bevel=.02, mat=M[L["base"]]))
    if "wall" in L: q = .575 if L["skin"] is precast else .39; out.append(kit.box((q, q, H - z0 + (.2 if top == "roof" else -1.4)), (W / 2, -D / 2, z0 - .02), bevel=.02, mat=M[L["wall"]]))
    if top == "roof": out.append(kit.box((.30, .30, .96), (W / 2, -D / 2, H - .1), mat=M["concrete"]))
    deep = min(W, D) > 4; cx, cy = (W - 6.0, D - 5.6) if deep else (0, 0)
    if deep: out.append(kit.box((max(cx, 1.4), max(cy, 1.4), H - .06), (-W / 2 + max(cx, 1.4) / 2, D / 2 - max(cy, 1.4) / 2, 0), mat=M["plaster"]))
    for z in levels[:-1]:
        out += [kit.box((W - .3, D - .3, .26), (0, 0, z - .28), mat=M["slab"]), kit.box((W - .5, D - .5, .012), (0, 0, z - .02), mat=M["carpet"])]
        for f in faces:
            for u in np.arange(-f.L / 2 + 1.2, f.L / 2 - .8, 3.4): out.append(f.box(.42, .42, h - .3, u, -1.15, z, M["concrete"], .02))
            for _ in range(int(f.L * .7)): out.append(lay(rnd.choice(S["furniture"]), f.at(rnd.uniform(-f.L / 2 + .8, f.L / 2 - .8), -rnd.uniform(.8, min(3.0, min(W, D) - 1.2)), z), yaw=rnd.uniform(0, 6), roll=(0, rnd.choice([0, 0, math.pi / 2])), tint=(rnd.uniform(.5, .85),) * 3))
            for _ in range(int(f.L * 1.6)): out.append(lay(rnd.choice([S["tile"], *S["sheets"], S["tile"]]), f.at(rnd.uniform(-f.L / 2 + .4, f.L / 2 - .4), -rnd.uniform(.3, 2.0), z), yaw=rnd.uniform(0, 6), roll=(rnd.gauss(0, .2), 0), k=rnd.uniform(.6, 1.1), tint=(rnd.uniform(.5, .9),) * 3))
    for i, f in enumerate(faces):
        if f.L < 4: out.append(f.box(f.L, .2, H + 1, 0, -.06, -1, M[L.get("wall", "concrete")], .01)); continue
        out += lobby(f, rnd, M, L, sign[0:1] + sign[2:] if sign and sign[1] == i else None, wreck)
        for k, z in enumerate(levels[:-1]): out += L["skin"](f, z, h, rnd, M, L, min(.8, wreck * (1 + 1.6 * (top == "broken" and k == floors - 1))), lit)
        for _ in range(2): u = rnd.uniform(-f.L / 2 + 1, f.L / 2 - 1); z = rnd.choice(levels[1:]); out.append(kit.pipe([f.at(u, -.5, z + .05), f.at(u + .1, .24, z), f.at(u + rnd.gauss(0, .2), .30, z - 1.2), f.at(u + rnd.gauss(0, .3), .27, z - rnd.uniform(2, 4))], .016, M["cable"]))
    out += broken_top(W, D, H, rnd, M, S, 3.2 if deep else 1.6) if top == "broken" else roof_top(W, D, H, rnd, M, S)
    if cut: out += cut(M, S, rnd, H)
    return drown(out, .62)


def stairs(M, S, rnd, H):
    """A fire stair bolted to the long side, along y."""
    out = []; x = 1.24
    for k in range(4):
        z = 2.7 + 3.0 * k; s = 1 if k % 2 else -1; out += [kit.box((1.0, 3.6, .05), (x + .5, 1.6, z), mat=M["rust"]), *[kit.pipe([(x + .98, 1.6 + y, z), (x + .98, 1.6 + y, z + 1.0)], .018, M["dark"], False) for y in np.linspace(-1.8, 1.8, 7)], kit.pipe([(x + .98, -.2, z + 1.0), (x + .98, 3.4, z + 1.0)], .02, M["dark"], False), kit.pipe([(x + .98, -.2, z + .5), (x + .98, 3.4, z + .5)], .014, M["dark"], False)]
        if k < 3: out += [kit.pipe([(x + dx, 1.6 - s * 1.3, z), (x + dx, 1.6 + s * 1.3, z + 3.0)], .035, M["rust"], False) for dx in (.25, .85)] + [kit.box((.6, .22, .03), (x + .55, 1.6 + s * (-1.3 + 2.6 * i / 11), z + 3.0 * i / 11), mat=M["rust"]) for i in range(1, 11)]
    return out


TOWERS = {
    "office_1": lambda: building(11, 8, 3, "teal", "broken", 5, ("FAIRWEATHER MUTUAL", 0, .4, True), .32, .11),
    "office_2": lambda: building(9, 9, 3, "grid", "roof", 11, ("HOLLOWAY & PYLE", 1, 0, False), .22, .11),
    "office_3": lambda: building(9, 8, 2, "tile", "broken", 23, ("FALLOW TRUST", 0, 0, False), .5, .11),
    "office_4": lambda: building(13, 7, 2, "bronze", "roof", 37, ("EBBWATER", 0, 1.2, True), .28, .11),
}
FRONTS = {
    "office_wall_1": lambda: building(12.2, 2.4, 3, "teal", "broken", 41, None, .30, .11), "office_wall_2": lambda: building(12.2, 2.4, 3, "grid", "roof", 47, ("COURT OF CLAIMS", 0, 0, False), .24, .11),
    "office_wall_3": lambda: building(2.4, 12.2, 3, "brick", "broken", 53, ("CANDLE HOUSE", 1, -1, False), .28, .11), "office_wall_4": lambda: building(2.4, 12.2, 3, "tile", "roof", 59, None, .24, .11, stairs),
}


# ---------------------------------------------------------------- what stands and floats in the street

def afloat(x, y, r, n, seed, more=()):
    """Paper, bottles and boards on the water around a point."""
    S, rnd = office_stock(), random.Random(seed); out = []
    for i in range(n): a, d = rnd.uniform(0, 6.283), r * rnd.random() ** .6; me = rnd.choice(S["loose"]); out.append(lay(me, (x + d * math.cos(a), y + d * math.sin(a), .012), (rnd.gauss(0, .03), rnd.gauss(0, .03), 1), rnd.uniform(0, 6), (math.pi / 2 if me.name == "o_bottle" else 0, 0), rnd.uniform(.7, 1.1), .25, ink(rnd) if me.name in ("o_film", "o_bottle") else (rnd.uniform(.55, .95),) * 3))
    return out + [lay(STOCK[n_], (x + a, y + b, z), (0, 0, 1), math.radians(c), (math.radians(p), math.radians(q)), sink=s, tint=(.8,) * 3) for n_, a, b, z, c, p, q, s in more]


def sunk(id, size, depth, turn, lean=(0, 0), faces=30000, **dirt):
    """A vehicle on the street bed, `depth` metres under."""
    o = source(id, size, (0, 0, turn), faces, **{**dict(grime=.55, moss=.45, dust=.25, rust=.2, streaks=.35), **dirt}); o.matrix_world = Matrix.Translation((0, 0, -depth)) @ Matrix.Rotation(math.radians(lean[0]), 4, "X") @ Matrix.Rotation(math.radians(lean[1]), 4, "Y"); return o


def cut(o, inside):
    """Takes the faces out of a surface whose middle lies `inside`."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if inside(f.calc_center_median())], context="FACES"); bm.to_mesh(o.data); bm.free(); return o


def bus(along_y=False):
    """A city bus that stalled in the street: the water is up to its seats. `along_y` is number 14, mirrored, with its roof torn open."""
    M, rnd = metals(), random.Random(17); L, W = 11.2, 2.5; paint = lambda n, c, **k: (lambda m: (kit.weather(m, space="world", grime=.5, streaks=.5, moss=.10, rust=.38, wear=.6, **k), m)[1])(kit.paint(n, rgb(c), vary=.15))
    cream, teal, seat, dk = paint("bus_cream", "#a39d86"), paint("bus_teal", "#54623c" if along_y else "#3d5f60"), kit.paint("seat", rgb("#8a4f38" if along_y else "#4a5560"), vary=.2), M["dark"]; [soak(m, .24, .85) for m in (cream, teal, seat)]; F, R = Face("front", L, W), Face("right", L, W); out = []
    prof = [(-1.25, 1.34), (-1.25, 1.52), (-1.21, 1.68), (-1.08, 1.80), (-.70, 1.88), (0, 1.90), (.70, 1.88), (1.08, 1.80), (1.21, 1.68), (1.25, 1.52), (1.25, 1.34)]
    def shell(u, v):
        k = v * (len(prof) - 1); a = min(int(k), len(prof) - 2); y, z = (prof[a][q] + (prof[a + 1][q] - prof[a][q]) * (k - a) for q in (0, 1)); x = (u - .5) * L; end = max(0, abs(x) - L / 2 + .35) / .35; return x, y * (1 - .06 * end ** 2), z - .16 * end ** 2 * max(0, (z - 1.4) / .5) + .012 * kit.noise3(x * .8, y * 2, 3)
    torn = lambda c: along_y and c.z > 1.5 and ((c.x + 1.0) / 2.5) ** 2 + (c.y / 1.0) ** 2 < 1 + .55 * kit.noise3(c.x * 1.7, c.y * 2.4, 6)
    out += [cut(kit.grid(shell, 200 if along_y else 90, 80 if along_y else 40, .03, cream, 40), torn)] + [kit.box((L - .1, .05, 1.10), (0, W / 2 - .03, -1), mat=cream), kit.box((L - .1, .06, .26), (0, W / 2 - .03, .10), mat=teal), kit.box((.05, W - .1, 2.5), (-L / 2 + .03, 0, -1), mat=cream), kit.box((L - .2, W - .1, .02), (0, 0, .004), bevel=0, mat=M["indoors"])]
    for a, b in ((-L / 2 + .02, 2.55), (3.75, L / 2 - .02)): out += [F.box(b - a, .05, 1.12, (a + b) / 2, -.02, -1, cream, .01), F.box(b - a, .07, .24, (a + b) / 2, -.02, .12, teal, .01), F.box(b - a, .09, .03, (a + b) / 2, -.02, .37, dk, .005)]
    posts = [-5.45, -4.2, -2.85, -1.5, -.15, 1.2, 2.55, 3.75, 5.35]; out += [kit.box((.10, .06, 1.02), (x, s_ * (W / 2 - .03), .36), mat=cream if i % 8 else dk) for i, x in enumerate(posts) for s_ in (-1, 1)]
    for a, b in zip(posts, posts[1:]):
        if a != 2.55: out += pane(F, b - a - .10, .94, (a + b) / 2, .40, rnd, M, .42, 0, ["glass_a", "glass_c", "glass_c", "glass_b"], -.02) + [F.box(b - a - .1, .03, .03, (a + b) / 2, -.01, 1.08, dk, .003)]
    out += [kit.box((.42, .04, 2.2), (2.75 + .28 * k, -W / 2 - .16 + .05 * k, -.9), (0, 0, 62 - 124 * k), mat=teal) for k in (0, 1)] + [kit.box((.28, .045, .75), (2.75 + .28 * k, -W / 2 - .165 + .05 * k, .42), (0, 0, 62 - 124 * k), mat=M["glass_c"]) for k in (0, 1)] + [kit.pipe([(3.62, -W / 2 + .06, -.4), (3.62, -W / 2 + .06, 1.3)], .018, kit.paint("rail", rgb("#a8842f")), False)]
    out += [R.box(W - .06, .06, 1.15, 0, -.03, -1, cream, .03), R.box(W - .06, .08, .20, 0, -.03, .13, teal, .02), R.box(W - .04, .07, .36, 0, -.05, 1.34, dk, .03), R.box(.07, .07, 1.0, 0, -.03, .34, dk), R.box(W - .1, .05, .04, 0, -.02, .34, dk)] + [R.box(.09, .08, 1.02, s_ * (W / 2 - .06), -.04, .34, cream) for s_ in (-1, 1)]
    out += pane(R, W / 2 - .16, .96, -W / 4 + .02, .37, random.Random(4), M, 0, 0, ["glass_c"], -.04) + [R.plate([(0, 0), (.95, 0), (.62, .30), (.40, .22), (.16, .66), (0, .92)], .08, -.04, .37, M["glass_b"])]
    led = kit.paint("led", rgb("#ffb040"), glow=.75); board, flank, u = (Face("front", W, L), Face("right", W, L), 4.75) if along_y else (R, F, 4.55); text = [put_text(o, board, 0, 1.44, .0) for o in letters("NOT IN SERVICE", .17, random.Random(12 if along_y else 3), led, depth=.01, lost=.1)] + [put_text(o, flank, u, 1.03, .035) for o in letters("14" if along_y else "61", .26, random.Random(1), led, depth=.01, lost=0)] + [flank.box(.62, .05, .34, u, 0, .96, dk, .01)]
    out += [kit.pipe([(5.5, s_ * 1.2, 1.35), (5.95, s_ * 1.42, 1.42), (6.0, s_ * 1.45, 1.15)], .025, dk) for s_ in (-1, 1)] + [kit.box((.07, .2, .42), (6.0, s_ * 1.45, .75), (0, 0, 12 * s_), mat=dk) for s_ in (-1, 1)] + [kit.pipe([(5.62, y, .36), (5.66, y + .25, .62), (5.66, y + .55, .60)], .012, dk, False) for y in (-1.0, .1)]
    for i, x in enumerate(np.arange(-4.9, 4.6, .82)):
        for y in (-.72, .72):
            if y < 0 and 2.2 < x < 4.0: continue
            out += [kit.box((.10, .86, .72), (x, y, -.28), (0, -9 + rnd.gauss(0, 3), 0), .03, seat), kit.box((.42, .86, .10), (x + .24, y, -.02 + .10 * along_y), bevel=.03, mat=seat), kit.pipe([(x - .06, y - .38, .42), (x - .08, y - .38, .52), (x - .08, y + .38, .52), (x - .06, y + .38, .42)], .015, kit.paint("rail", rgb("#a8842f")))]
    out += [kit.pipe([(-5.2, s_ * .42, 1.62), (5.0, s_ * .42, 1.62)], .016, kit.paint("rail", rgb("#a8842f")), False) for s_ in (-1, 1)]
    if along_y:
        curl = lambda x0, way, y0, wide, r, far: kit.grid(lambda u, v: (x0 + way * r * (1 - math.cos(far * v)) + .05 * kit.noise3(u * 4, v * 3, y0), y0 + (u - .5) * wide * (1 - .35 * v) + .05 * kit.noise3(v * 5, u * 2, x0), 1.875 - .05 * abs(y0) + r * math.sin(far * v) + .04 * kit.noise3(u * 5, v * 4, 2)), 16, 14, .012, cream, 40)
        out += [curl(1.42, 1, -.15, 1.05, .34, 2.3), curl(-3.42, -1, .25, .85, .26, 2.6), curl(.6, 1, .82, .6, .20, 2.0)] + [kit.pipe([(x + (.10 * math.sin(3 * y) if x == -.2 else 0), y * .98, z - .05 - (.30 * (1 - y * y) if x == -2.0 else 0)) for y, z in prof], .024, M["rust"]) for x in (-2.9, -2.0, -1.1, -.2, .7)]
        out += [kit.box((.80, .80, .07), (3.3, 0, 1.885), bevel=.02, mat=cream), kit.box((.80, .80, .07), (-4.5, 0, 1.87), bevel=.02, mat=cream)] + [lay(stock(n, i, h_, 5000, grime=.3), (x, y, .10), yaw=a, k=k, tint=(.55, .62, .42)) for n, i, h_, x, y, a, k in (("fern", "fern_02", .8, -2.5, .30, 1, 1.3), ("nettle", "nettle_plant", .75, -2.8, -.35, 2, 1.6), ("fern", "fern_02", .8, -.4, -.05, 4, 1.1), ("nettle", "nettle_plant", .75, .5, .4, 5, 1.4))]
    else: out += [kit.box((2.3, 1.6, .24), (-2.6, .05, 1.84), bevel=.05, mat=cream), *[kit.box((.03, 1.3, .03), (-3.4 + .16 * i, .05, 2.08), mat=dk) for i in range(11)], kit.box((.75, .75, .07), (1.0, 0, 1.88), bevel=.02, mat=M["alu"]), kit.box((.75, .75, .05), (3.4, .2, 1.95), (0, -24, 0), .02, M["alu"])]
    lean = Matrix.Rotation(math.radians(3.2), 4, "X") @ Matrix.Rotation(math.radians(1.3), 4, "Y"); ropes = [] if along_y else [kit.box((1.5, .9, .05), (-.4, .1, 1.98), (4, 2, 12), mat=M["ply"]), kit.box((2.2, .24, .05), (2.1, -.35, 1.95), (4, 2, -20), mat=M["wood"]), kit.pipe([(4.3, .3, 1.95), (4.4, -1.0, 1.84), (4.45, -1.36, 1.3), (4.7, -1.75, -.1)], .03, M["rope"])]
    for o in out: o.matrix_world = lean @ o.matrix_world
    out += ropes + afloat(1, -1.9, 1.8, 24, 3) + afloat(6.2, -.4, .9, 10, 4); swap = Matrix(((0, -1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    if along_y:
        for o in out: o.matrix_world = swap @ o.matrix_world
        lean = swap @ lean @ swap
    for o in text: o.matrix_world = lean @ o.matrix_world
    return out + text


def car(k):
    if k == 1: return [sunk("e2678da9", 4.7, .95, 0, (-2, 1.5), fade=.6, moss=.6)] + afloat(.3, -1.2, 1.4, 14, 5)
    if k == 2: return [sunk("2866efdf", 4.5, 1.08, 90, (2, -3), fade=.6, moss=.55)] + afloat(1.2, .2, 1.3, 12, 6)
    o = sunk("e2678da9", 4.7, 0, 180, fade=.5, rust=.45, moss=.5); o.matrix_world = Matrix.Translation((-.7, 0, -.88)) @ Matrix.Rotation(math.radians(-22), 4, "Y")
    return [o] + afloat(.6, -1.3, 1.4, 14, 7)


def drum(x, y, z, turn, M, tint="rust"): return put(stock("o_drum", "Barrel_01", .9, 700, rust=.45, grime=.4, moss=.3), Vector((x, y, z)) + Matrix.Rotation(math.radians(turn), 3, "Z") @ Vector((.45, 0, 0)), (0, -90, turn), 1, {"rust": (.8, .7, .65), "blue": (.45, .6, .8), "green": (.5, .65, .5)}.get(tint, (.8,) * 3))


def walk(L, W, seed, gap=None):
    """A walkway tied onto drums. The deck lies a hand above the water."""
    M, rnd = metals(), random.Random(seed); out = []; z = .10
    for s in (-1, 1): out.append(kit.box((L, .10, .09), (0, s * (W / 2 - .18), z - .08), mat=M["deck"]))
    for x in np.arange(-L / 2 + .7, L / 2, 1.3): out += [drum(x, s * (W / 2 + .02), -.20, 0 if rnd.random() < .7 else 90, M, rnd.choice(["rust", "blue", "green"])) for s in (-1, 1) if rnd.random() < .85]
    x = -L / 2
    while x < L / 2 - .02:
        w = min(rnd.uniform(.16, .24), L / 2 - x)
        if not (gap and gap[0] < x < gap[1]) and rnd.random() > .04: out.append(kit.box((w - .015, W * rnd.uniform(.92, 1.06), .035), (x + w / 2, rnd.gauss(0, .03), z + rnd.uniform(-.008, .012)), (rnd.gauss(0, .8), rnd.gauss(0, .8), rnd.gauss(0, 1.2)), .004, M["deck"] if rnd.random() < .84 else M["deck_ply"]))
        x += w
    if gap: a, b = gap; out += [kit.box((b - a + .7, .95, .04), ((a + b) / 2, -.55, z + .045), (0, 0, 7), .01, M["deck_steel"]), kit.box((b - a + .5, .85, .03), ((a + b) / 2, .62, z + .045), (0, 0, -5), .004, M["deck_ply"])]
    for x in (-L / 2 + .12, L / 2 - .12): out += [kit.pipe([(x + .05 * math.sin(a * 2), s * (W / 2 - .18) + .10 * math.cos(a), z + .02 + .07 * math.sin(a)) for a in np.linspace(0, 6.6, 12)], .013, M["rope"]) for s in (-1, 1)]
    return out


def junction():
    M, rnd = metals(), random.Random(6); out = [drum(x, y, -.20, t, M, c) for x, y, t, c in ((-1.8, -1.98, 0, "blue"), (-.5, -2.0, 0, "rust"), (.9, -1.98, 0, "green"), (1.98, -1.5, 90, "rust"), (2.0, -.2, 90, "blue"), (-1.9, 1.7, 0, "rust"), (1.98, 1.0, 90, "green"))]
    for y in np.arange(-1.92, 2.0, .21): out.append(kit.box((4.0 + rnd.uniform(-.1, .1), .195, .035), (rnd.gauss(0, .04), y, .10 + rnd.uniform(-.008, .012)), (rnd.gauss(0, .5), 0, rnd.gauss(0, .5)), .004, M["deck"] if rnd.random() < .8 else M["deck_ply"]))
    return out + [kit.box((1.2, .9, .03), (.5, .4, .145), (0, 0, 17), .004, M["deck_ply"]), kit.pipe([(-1.2 + .25 * math.cos(a), -1.0 + .25 * math.sin(a), .17 + .006 * a) for a in np.linspace(0, 19, 46)], .016, M["rope"])]


def doors_walk():
    M, rnd = metals(), random.Random(12); out = []; x = -2.0
    for i, w in enumerate((.95, 1.1, .9, 1.05)):
        for j, y in enumerate((-.72, .72)): out += [kit.box((w - .02, 1.42 + rnd.uniform(-.12, .1), .05), (x + w / 2, y + rnd.gauss(0, .04), .09), (rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 2.5)), .008, [M["deck_steel"], M["deck_ply"], M["deck"], M["deck_blue"], M["deck"]][(i + 2 * j) % 5]), kit.ball(.035, (x + w / 2 + .3, y + .5, .15), mat=M["dark"])]
        x += w
    return out + [drum(x, s * 1.45, -.20, 0, M, rnd.choice(["rust", "blue"])) for x in (-1.6, -.2, 1.0) for s in (-1, 1)] + [kit.pipe([(-2, -1.2, .15), (-.5, -1.24, .16), (.8, -1.18, .15), (2, -1.22, .15)], .013, M["rope"])]


def kiosk():
    """A news stand. The last papers are still on the rack."""
    M, rnd = metals(), random.Random(2); W, D, top = 2.6, 2.3, 1.98; F, R = Face("front", W, D), Face("right", W, D); green = kit.paint("stand", rgb("#4b6058"), vary=.15); kit.weather(green, space="world", grime=.5, streaks=.5, rust=.42, wear=.6, moss=.12)
    mags = [kit.paint(f"mag{i}", rgb(c), vary=.35) for i, c in enumerate(("#8f7f6c", "#7a4038", "#46606e", "#a39a80", "#5a6a4c", "#8a7a3c", "#6a5a6e", "#b0aca0"))]; [soak(m, -.1, .7, .3) for m in mags]
    out = [kit.box((.10, .10, top + 1), (x * (W / 2 - .05), y * (D / 2 - .05), -1), mat=green) for x in (-1, 1) for y in (-1, 1)] + [kit.box((W - .1, .05, top + 1), (0, D / 2 - .04, -1), mat=green), kit.box((.05, D - .1, top + 1), (-W / 2 + .04, 0, -1), mat=green), kit.box((W - .2, D - .2, .01), (0, 0, .004), bevel=0, mat=M["indoors"])]
    out += [F.box(W, .05, 1.36, 0, -.03, -1, green, .01), F.box(W + .1, .34, .05, 0, .08, .36, M["alu"], .01), R.box(D, .05, 1.22, 0, -.03, -1, green, .01), R.box(D, .10, .05, 0, 0, .22, M["alu"], .01)] + [F.box(W, .08, .48, 0, -.01, 1.48, green, .015), R.box(D, .08, .48, 0, -.01, 1.48, green, .015)] + [f.box(f.L + .1, .14, .05, 0, .02, z, M["alu"], .01) for f in (F, R) for z in (1.46, 1.95)]
    out += [kit.box((W + .22, D + .22, .07), (0, 0, top), bevel=.02, mat=M["steel"]), kit.box((W + .05, D + .05, .02), (0, 0, top + .07), mat=M["slab"])]
    for f, u0, u1, back in ((F, -1.15, .35, -.55), (R, -1.0, 1.0, -.12)):
        for k, z in enumerate((.42, .74, 1.06)):
            out.append(f.box(u1 - u0, .05, .02, (u0 + u1) / 2, back + .10 * (1 - k) * (f is F), z - .02, M["dark"], 0))
            for u in np.arange(u0 + .1, u1 - .05, .20):
                if rnd.random() < .78: w, h = rnd.uniform(.15, .185), rnd.uniform(.20, .26); m = rnd.choice(mags); g = back + .10 * (1 - k) * (f is F) + .02; out += [f.box(w, .012, h, u, g, z, m, 0, -9 + rnd.gauss(0, 4)), f.box(w * .86, .006, .045, u, g + .02, z + h * .74, mags[7] if m is not mags[7] else mags[1], 0, -9)]
    out += [kit.corrugated(.82, .72, tuple(F.at(.82, -.02, .76)), (0, 2, 0), pitch=.05, depth=.010, dents=.03, seed=3, mat=M["alu"]), F.box(.07, .07, 1.1, .40, -.02, .38, green, .008)] + pane(R, 1.0, 1.18, -.54, .27, random.Random(3), M, 0, 0, ["glass_b"], -.01) + [R.plate([(0, 0), (.9, 0), (.55, .24), (.32, .16), (.12, .7), (0, .8)], .02, -.01, .27, M["glass_b"]), R.box(.05, .06, 1.2, 0, -.01, .27, green, .005)]
    out += [put_text(t, F, -.35, 1.57, .05) for t in letters("NEWS", .34, rnd, kit.paint("news", rgb("#ffd9a0"), glow=.85), lost=0)] + [put_text(t, R, 0, 1.60, .05) for t in letters("PAPERS", .24, random.Random(9), lost=.25)]
    out += [kit.tarp([(-1.32, -D / 2 - .85, 1.10), (.55, -D / 2 - .80, 1.18), (.62, -D / 2 - .02, 1.50), (-1.32, -D / 2 - .02, 1.50)], .05, .05, seed=5, mat=kit.paint("awning", rgb("#7a4a40"), vary=.2)), *[kit.pipe([F.at(u, 0, 1.2), F.at(u, .84, 1.12)], .014, M["dark"], False) for u in (-1.28, .5)]]
    out += [put(stock("o_aircon", cinder.aircon, .85, 900, grime=.5, rust=.3), (-.65, .4, top + .08), (0, 0, 14), 1, (.7,) * 3), kit.box((1.9, .22, .04), (.45, -.45, top + .10), (0, 3, 31), mat=M["wood"]), kit.tarp([(.2, .1, top + .14), (1.25, .05, top + .11), (1.3, 1.0, top + .10), (.15, 1.05, top + .14)], -.10, .07, seed=9, mat=kit.paint("kiosk_cover", rgb("#4e6068"), vary=.2)), kit.pipe([(-1.1, .9, top), (-1.1, .9, 3.3)], .02, M["dark"], False), kit.pipe([(-1.4, .9, 3.1), (-.8, .9, 3.2)], .01, M["dark"], False), kit.cable((-1.1, .9, 3.2), (1.2, -1.0, top + .1), .35, .012, M["cable"]), F.box(.9, .03, .6, .9, .30, -.15, M["ply"], .004, 14)]
    lean = Matrix.Rotation(math.radians(2.2), 4, "Y")
    for o in out: o.matrix_world = lean @ o.matrix_world
    return out + afloat(.4, -1.8, 1.2, 28, 9)


def underpass():
    """Stairs that go down into the light."""
    M = metals(); out = []; W, D = 4.4, 2.8
    for x, y, w, d, up in ((0, -D / 2, W, .32, 0), (0, D / 2, W, .32, 0), (-W / 2, 0, .32, D - .4, .012)): out += [kit.box((w + .1, d + .02, 1.75), (x, y, -1), mat=M["stone"]), kit.box((w + .22, d + .12, .10), (x, y, .75 + up), mat=M["concrete"])]
    for s in (-1, 1): out += [kit.pipe([(-W / 2, s * D / 2, 1.45), (W / 2, s * D / 2, 1.45)], .03, M["steel"], False)] + [kit.pipe([(x, s * D / 2, .85), (x, s * D / 2, 1.45)], .018, M["steel"], False) for x in np.linspace(-W / 2, W / 2, 12)]
    lamp = kit.paint("globe", rgb("#d4e4ff"), glow=1); rnd = random.Random(1); f = Face("front", W, D)
    for y in (-D / 2, D / 2): x = W / 2 + .02; out += [kit.cyl(.09, 3.3, (x, y, -1), r2=.06, mat=M["dark"]), kit.lathe([(.14, 0), (.10, .08), (.06, .12)], (x, y, 2.25), mat=M["dark"]), kit.ball(.17, (x, y, 2.50), mat=lamp if y < 0 else M["span_a"])]
    out += [kit.pipe([(W / 2, -D / 2, 2.05), (W / 2, -D / 4, 2.35), (W / 2, D / 4, 2.35), (W / 2, D / 2, 2.05)], .035, M["dark"]), kit.box((.09, 1.9, .42), (W / 2, 0, 1.92), mat=M["span_a"])]
    g = Face("right", W, D); out += [put_text(t, g, 0, 2.0, .06) for t in letters("SUBWAY", .30, rnd, lost=.1)]
    pool = kit.grid(lambda u, v: ((u - .5) * (W - .4) + .1, (v - .5) * (D - .4), .012), 40, 30, 0, glimmer("#c4dcf4", 1.5, .75)); return drown(out) + [pool] + drown(afloat(1.6, -2.0, 1.2, 14, 21))


def glimmer(color, size, strength=.6, grid=None):
    """Light that comes up through the water: soft, broken, half there."""
    m = kit.paint(f"glimmer{color}{size}", (.01, .03, .025), vary=0); m["drowned"] = 1; m["ao"] = 0; t = kit.Tree(m); p = kit.principled(m); at = t.node("TexCoord", 3); warp = t.node("VectorMath", 0, {"operation": "ADD"}, _0=at, _1=t.node("VectorMath", 0, {"operation": "SCALE"}, _0=t.node("TexNoise", 1, Vector=at, Scale=1.6, Detail=2.0)))
    warp.node.inputs[1].links[0].from_node.inputs[3].default_value = .35; x, y = t.xyz(warp, 0), t.xyz(warp, 1); far = t.node("VectorMath", 1, {"operation": "LENGTH"}, _0=t.node("Mapping", Vector=t.node("VectorMath", 0, {"operation": "SUBTRACT"}, _0=warp, _1=(.17, .17, .17)), Scale=(1 / size, 1.35 / size, 0))); fade = t.ramp(far, 1.0, .15)
    if grid:
        cell = lambda v, w: t.ramp(t.math("ABSOLUTE", t.math("SUBTRACT", t.math("FRACT", t.mul(v, 1 / w)), .5)), .44, .24); room = t.node("TexWhiteNoise", 0, {"noise_dimensions": "2D"}, Vector=t.node("CombineXYZ", _0=t.math("FLOOR", t.mul(x, 1 / grid[0])), _1=t.math("FLOOR", t.mul(y, 1 / grid[1])), _2=0.0)); fade = t.mul(fade, t.mul(t.mul(cell(x, grid[0]), cell(y, grid[1])), t.ramp(room, .35, .55)))
    ripple = t.math("ADD", .55, t.mul(t.ramp(t.noise(at, 5.0 if grid else 1.3, 2.0 if grid else .5), .3, .7), .45)); k = t.mul(t.mul(fade, ripple), strength); t.put(p.inputs["Emission Color"], (*rgb(color), 1)); t.put(p.inputs["Emission Strength"], t.math("MULTIPLY", k, 1.6, True)); t.put(p.inputs["Alpha"], k); return m


def under_light(k):
    size, grid, color = ((2.0, (.9, .7), "#8ce8bc"), (2.4, None, "#84b6e6"), (2.1, (1.5, .5), "#ffcf8c"))[k]
    return [kit.grid(lambda u, v: ((u - .5) * size * 2.3, (v - .5) * size * 1.9, .004), 20, 20, 0, glimmer(color, size, .46 if grid else .24, grid))]


def lamp_post(alive):
    M = metals(); st = M["steel"]
    if alive: out = [kit.cyl(.10, 5.6, (0, 0, -.6), r2=.055, mat=st), kit.pipe([(0, 0, 4.9), (.15, 0, 5.2), (.6, 0, 5.32), (1.3, 0, 5.34)], .04, st), kit.box((.62, .24, .09), (1.35, 0, 5.28), mat=M["dark"]), kit.box((.5, .18, .015), (1.35, 0, 5.262), mat=kit.paint("bulb", rgb("#ffcf8a"), glow=1)), kit.ball(.075, (1.35, 0, 5.24), (3, 1.2, .5), kit.paint("bulb2", rgb("#ffcf8a"), glow=1))]
    else: out = [kit.pipe([(0, 0, -.6), (.02, 0, 1.6), (.35, -.1, 3.4), (.62, -.2, 3.9), (1.2, -.4, 4.0), (1.7, -.55, 3.7)], .075, st), kit.box((.6, .24, .09), (1.75, -.6, 3.05), (0, 62, -18), mat=M["dark"]), kit.pipe([(1.68, -.55, 3.7), (1.72, -.58, 3.5), (1.75, -.6, 3.4)], .012, M["cable"])]
    return out + [kit.box((.24, .24, .55), (0, 0, -.2), mat=M["alu"]), kit.box((.02, .20, .30), (.13, 0, .02), mat=M["dark"]), kit.cable((0, 0, 3.0), (-.9, .5, .0), .3, .012, M["cable"])] + afloat(.2, -.5, .7, 7, 31 + alive)


def signals():
    M = metals(); out = [kit.cyl(.085, 3.9, (0, 0, -1), mat=M["steel"]), kit.box((.30, .30, .12), (0, 0, .0), mat=M["steel"])]; f = Matrix.Translation((.05, -.05, 0))
    for turn, z in ((-38, 1.75), (58, 1.75)):
        r = Matrix.Rotation(math.radians(turn), 4, "Z"); box_ = [kit.box((.30, .22, .92), (0, -.22, z), mat=M["dark"]), kit.box((.46, .02, 1.08), (0, -.12, z - .08), mat=M["black"])]
        for i, c in enumerate(("#4ddf8a", "#ffb840", "#ff3a24")): on = i == 2; box_ += [kit.cyl(.105, .02, (0, -.33, z + .15 + .30 * i), (90, 0, 0), mat=kit.paint(f"sig{i}", rgb(c) if on else tuple(v * .12 for v in rgb(c)), glow=1 if on else 0)), kit.lathe([(.125, 0), (.125, .17)], (0, -.33, z + .15 + .30 * i), (78, 0, 0), 20, M["dark"])]
        for o in box_: o.matrix_world = r @ o.matrix_world
        out += box_
    lean = Matrix.Rotation(math.radians(5), 4, "Y") @ Matrix.Rotation(math.radians(3), 4, "X")
    for o in out: o.matrix_world = lean @ o.matrix_world
    return out + afloat(0, -.4, .6, 6, 41)


def pump():
    M = metals(); st, ru, y = M["steel"], M["rust"], kit.paint("pump", rgb("#8f7a34"), vary=.2); kit.weather(y, space="world", rust=.4, grime=.5, streaks=.4); out = [drum(x, s * .72, -.26, 0, M, c) for x, c in ((-1.35, "blue"), (-.3, "rust"), (.65, "blue")) for s in (-1, 1)] + [kit.box((2.9, 1.5, .08), (0, 0, .12), mat=M["deck"]), kit.box((2.5, .10, .14), (0, -.45, .20), mat=ru), kit.box((2.5, .10, .14), (0, .45, .20), mat=ru)]
    e = source("c9130ed4", 1.15, (0, 0, 90), 6000, grime=.5, rust=.3, soot=.3); e.location = (-.55, 0, .30); out.append(e); out += [kit.lathe([(.02, 0), (.42, 0), (.46, .05), (.46, .28), (.42, .33), (.2, .35), (.2, .5), (.02, .5)], (.55, .0, .78), (0, 90, 0), mat=y), kit.cyl(.17, .5, (.72, .0, 1.0), mat=y), kit.cyl(.23, .06, (.72, 0, 1.44), mat=ru), kit.pipe([(1.05, 0, .78), (1.45, 0, .78), (1.75, -.1, .5), (1.95, -.2, -.3)], .13, M["dark"]), kit.pipe([(.72, 0, 1.5), (.72, .1, 1.72), (.2, .75, 1.55), (-.3, 1.15, .6), (-.6, 1.5, -.2)], .11, kit.paint("hose", rgb("#6b5a3c")))]
    out += [kit.box((.5, .22, .6), (1.05, -.55, .70), mat=M["alu"]), kit.pipe([(1.05, -.55, .2), (1.05, -.55, .75)], .03, ru, False), kit.box((.09, .03, .06), (1.0, -.68, 1.14), mat=kit.paint("amber", rgb("#ffb45a"), glow=1)), kit.ball(.055, (1.1, -.55, 1.34), mat=kit.paint("amber2", rgb("#ffb45a"), glow=1)), kit.pipe([(-.9, .1, 1.05), (-.9, .1, 1.62), (-.98, .1, 1.72)], .05, ru), kit.cable((.85, -.6, .9), (-.4, -.3, .7), .25, .015, M["cable"]), kit.box((.55, .45, .5), (-1.15, -.3, .26), (0, 0, 12), mat=y)]
    return out + afloat(.4, -1.3, 1.1, 10, 51)


def pipes(kind):
    M = metals(); ru, st = M["rust"], M["steel"]; r = .30; z = .42; fl = lambda p, turn: [kit.cyl(r + .10, .06, p, (0, 90, turn), mat=st)]; out = []
    if kind == 3:
        out += [kit.pipe([(-2, 0, z), (-.5, 0, z), (-.2, -.06, z), (-.06, -.2, z), (0, -.5, z), (0, -2, z)], r, ru), *fl((-1.97, 0, z), 0), *fl((-.9, 0, z), 0), *fl((0, -.9, z), 90), *fl((0, -1.97, z), 90)]; rests = [(-1.4, 0, 0), (0, -1.4, 90)]
    else: out += [kit.pipe([(-2, 0, z), (2, 0, z)], r, ru if kind != 2 else M["steel"], False), *[f for x in (-1.97, 0, 1.91) for f in fl((x, 0, z), 0)]]; rests = [(-1.1, 0, 0), (1.1, 0, 0)]
    for x, y, t in rests: q = Matrix.Rotation(math.radians(t), 3, "Z"); out += [kit.box((.16, 1.0, .12), (x, y, .02), (0, 0, t), mat=M["concrete"])] + [kit.box((.12, .12, 1.1), tuple(Vector((x, y, -.75)) + q @ Vector((0, s * .38, 0))), mat=M["concrete"]) for s in (-1, 1)]
    if kind == 4:
        collar = lambda x: kit.lathe([(r + .04, -.02), (r + .06, 0), (r + .04, .02)], (x, 0, z), (0, 90, 0), mat=M["rope"])
        out += [kit.lathe([(r + .02, -.2), (r + .035, -.18), (r + .035, .18), (r + .02, .2)], (.6, 0, z), (0, 90, 0), mat=kit.paint("patch", rgb("#4c6a78"), vary=.2)), collar(.48), collar(.60), collar(.72)]
        out += [kit.lathe([(.16, 0), (.19, .02), (.16, .04), (.13, .02), (.16, 0)], (-1.0, 0, z + .62), mat=kit.paint("wheel", rgb("#8a3226"))), kit.cyl(.04, .34, (-1.0, 0, z + .28), mat=st), kit.cyl(.12, .12, (-1.0, 0, z + .26), mat=st)]
    if kind == 1: out += [kit.cyl(.2, .22, (.9, 0, z + .24), mat=ru), kit.cyl(.26, .05, (.9, 0, z + .46), mat=st)]
    if kind == 2: out += [kit.tarp([(-.9, -.5, .35), (.1, -.52, .3), (.1, .5, .3), (-.9, .5, .35)], -.42, .04, seed=4, mat=kit.paint("cover", rgb("#4a5a4c")))]
    return out + afloat(0, -.7, .9, 7, 60 + kind)


def turned(objs, angle=90):
    r = Matrix.Rotation(math.radians(angle), 4, "Z")
    for o in objs: o.matrix_world = r @ o.matrix_world
    return objs


def flipped(objs):
    m = Matrix.Diagonal((-1, 1, 1, 1))
    for o in objs: o.matrix_world = m @ o.matrix_world
    return objs


def without(o, reach):
    """Takes away the loose parts of a mesh that reach further than `reach` metres across it: the oars of a boat."""
    bm = bmesh.new(); bm.from_mesh(o.data); lo, hi = span(o.data); across = 0 if hi[1] - lo[1] > hi[0] - lo[0] else 1; mid = 0.0; seen, gone = set(), []
    for v in bm.verts:
        if v in seen: continue
        part, todo = [], [v]; seen.add(v)
        while todo:
            q = todo.pop(); part.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w not in seen: seen.add(w); todo.append(w)
        c = [abs(q.co[across] - mid) for q in part]
        if max(c) > reach: gone += part; print("part", len(part), "across %.2f %.2f" % (min(c), max(c)))
    bmesh.ops.delete(bm, geom=gone, context="VERTS"); bm.to_mesh(o.data); bm.free(); return o


def rowboat():
    """The oars are shipped: they lie along the thwarts."""
    o = without(source("9922d567", 4.4, (0, 0, 0), 9000, grime=.5, moss=.35, dust=.2), .95); lo, hi = span(o.data); o.matrix_world = Matrix.Translation((0, 0, -.10)) @ Matrix.Rotation(math.radians(90 if hi[1] - lo[1] > hi[0] - lo[0] else 0), 4, "Z"); M = metals(); out = [o]
    for y0, y1, z in ((-.30, -.12, .40), (.16, .30, .41)):
        a, b = Vector((-1.45, y0, z)), Vector((.95, y1, z + .03)); yaw = math.degrees(math.atan2(b.y - a.y, b.x - a.x)); out += [kit.pipe([a, b], .021, M["wood"], False), kit.box((.62, .13, .018), tuple(b.lerp(a, -.10) - Vector((0, 0, .009))), (6, 0, yaw), .006, M["wood"])]
    return out + [kit.pipe([(1.7, 0, .45), (2.0, -.2, .1), (2.3, -.5, .02), (2.1, -.9, .01)], .012, M["rope"])]


def lantern_boat():
    o = source("3363d479", 4.6, (0, 0, 0), 4000, grime=.45, moss=.3); o.location.z = -.08; M = metals()
    return [o, kit.pipe([(0, -1.75, .2), (0, -1.8, 1.45), (0, -1.95, 1.55)], .025, M["wood"]), kit.cyl(.075, .16, (0, -1.97, 1.26), mat=kit.paint("wick", rgb("#ffbe6a"), glow=1)), kit.cyl(.09, .03, (0, -1.97, 1.42), r2=.03, mat=M["dark"]), kit.cyl(.09, .03, (0, -1.97, 1.23), mat=M["dark"]), kit.box((.5, .4, .3), (.05, .6, .16), (0, 0, 14), mat=M["wood"]), kit.pipe([(-.3 + .2 * math.cos(a), -.5 + .2 * math.sin(a), .20 + .008 * a) for a in np.linspace(0, 14, 34)], .015, M["rope"])]


def raft():
    M, rnd = metals(), random.Random(3); out = [drum(x, s * 1.02, -.24, 0, M, c) for x, c in ((-1.5, "rust"), (-.45, "blue"), (.6, "green")) for s in (-1, 1)] + [kit.box((w, 2.2, .05), (x, rnd.gauss(0, .04), .16), (0, 0, rnd.gauss(0, 1.5)), mat=m) for x, w, m in ((-1.05, .9, M["deck"]), (-.1, .95, M["deck_blue"]), (.9, .95, M["deck_ply"]))]
    out += [kit.pipe([(-1.35, y, .2), (-1.3, y, 1.35)], .03, M["wood"], False) for y in (-.85, .95)] + [kit.pipe([(-1.32, -.95, 1.32), (-1.32, 1.05, 1.32)], .03, M["wood"], False), kit.tarp([(-1.35, -1.0, 1.34), (-1.35, 1.1, 1.34), (.35, 1.05, .28), (.35, -.95, .28)], .16, .07, seed=6, mat=kit.paint("tent", rgb("#4f5f52"), vary=.15)), lay(stock("o_crate", "plastic_crate_01", .5, 500, grime=.5, fade=.5), (.95, .55, .2), yaw=.3), lay(stock("o_jerry", "plastic_jerrycan", .42, 500, grime=.5, fade=.5), (.95, -.1, .2), yaw=1.0), kit.pipe([(1.35, -.95, .22), (-.6, -1.12, .30), (-2.1, -1.2, .34)], .022, M["wood"], False)]
    return out + afloat(.8, -1.6, .8, 6, 71)


def shoe(at, turn, mat):
    """A bronze shoe with the end of a trouser leg, torn off at the shin."""
    r = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z"); body = kit.join([kit.ball(.15, (.30, 0, .10), (1.5, .92, .62), mat), kit.ball(.14, (.06, 0, .12), (1.5, .85, .85), mat), kit.ball(.12, (-.12, 0, .13), (1.0, .95, 1.05), mat), kit.cyl(.115, .30, (-.05, 0, .12), mat=mat)]); m = body.modifiers.new("blend", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .022; m.use_smooth_shade = True
    sole = [kit.box((.50, .25, .045), (.20, 0, 0), bevel=.02, mat=mat), kit.box((.17, .22, .07), (-.13, 0, 0), bevel=.02, mat=mat)]
    leg = kit.grid(lambda u, v: ((.175 + .015 * math.sin(u * 25 + 5 * v) - .02 * v) * math.cos(u * 6.2832) - .05 + .05 * v, (.150 + .015 * math.sin(u * 31) - .02 * v) * math.sin(u * 6.2832), .20 + v * (.66 + .12 * math.sin(u * 6.2832 + turn) + .05 * math.sin(u * 6.2832 * 5 + turn) + .025 * math.sin(u * 6.2832 * 13))), 64, 20, .02, mat, 50)
    for o in (body, *sole, leg): o.matrix_world = r @ o.matrix_world
    return [body, *sole, leg]


def statue():
    """Someone important stood here. The shoes and the armature are left, and a hand in the water."""
    M = metals(); br = kit.paint("verdigris", rgb("#4d6a5c"), vary=.25); kit.weather(br, space="world", grime=.55, moss=.2, streaks=.2); st = M["stone"]; out = [kit.box((2.0, 2.0, 1.45), (0, 0, -1), bevel=.03, mat=st), kit.box((1.62, 1.62, 1.62), (0, 0, .45), bevel=.02, mat=st), kit.box((1.80, 1.80, .12), (0, 0, 2.05), bevel=.03, mat=st), kit.box((1.9, 1.9, .10), (0, 0, .43), bevel=.03, mat=st), kit.box((.95, .03, .50), (0, -.82, 1.05), mat=M["bronze"]), kit.box((1.2, 1.0, .06), (0, 0, 2.17), mat=br)]
    f = Face("front", 1.62, 1.66); out += [put_text(o, f, 0, z, .02) for text, z in (("HE KEPT", 1.38), ("HIS WORD", 1.18)) for o in letters(text, .13, random.Random(4), br, depth=.02, lost=.12)]
    out += shoe((.16, -.24, 2.23), -58, br) + shoe((-.12, .26, 2.23), -22, br) + [kit.pipe([(x, y, 2.4), (x + .02, y, 3.1), (x + dx * .4, y + dy * .4, 3.55), (x + dx, y + dy, h)], .022, M["rust"]) for x, y, dx, dy, h in ((.12, -.2, .10, -.12, 4.1), (.16, -.26, .35, .05, 3.75), (-.14, .26, -.05, .22, 4.25), (-.18, .22, -.30, -.10, 3.8))]
    hand = [kit.pipe([(0, 0, -.4), (0, 0, .28)], .085, br, False), kit.ball(.12, (0, 0, .36), (1.0, .55, 1.15), br)] + [kit.pipe([(x, 0, .44), (x * 1.25, -.03, .56), (x * 1.3, -.09, .64 - abs(x) * .4)], .028, br) for x in (-.085, -.03, .03, .085)] + [kit.pipe([(.09, 0, .32), (.17, -.03, .42), (.18, -.08, .50)], .03, br)]
    for o in hand: o.matrix_world = Matrix.Translation((1.35, -.75, 0)) @ Matrix.Rotation(math.radians(24), 4, "Y") @ Matrix.Rotation(math.radians(-30), 4, "Z") @ Matrix.Scale(1.25, 4)
    return out + hand + [lay(office_stock()["chunk"], (x, y, z), yaw=a, k=k, sink=.1, tint=(.8,) * 3) for x, y, z, a, k in ((.55, .3, 2.17, 1, .5), (-.5, -.5, 2.17, 2, .4), (1.2, .4, -.1, 3, 1.0))] + afloat(.3, -1.5, 1.0, 12, 81)


def fountain():
    """Three bowls, the highest one broken."""
    M = metals(); st = M["stone"]; basin = kit.lathe([(2.35, -.5), (2.28, .30), (2.24, .36), (2.30, .44), (2.62, .46), (2.68, .38), (2.60, .30), (2.62, -.5)], seg=56, mat=st); kit.dent(basin, .02, 2, 3); bowl = lambda r, z, h: kit.dent(kit.lathe([(.16, z), (r * .55, z + h * .35), (r * .92, z + h * .85), (r, z + h), (r * 1.03, z + h * .97), (r * .97, z + h * .72), (r * .60, z + h * .16), (.20, z - h * .25)], seg=44, mat=st), .012, 3, z)
    out = [basin, kit.lathe([(.60, -.5), (.60, .18), (.44, .30), (.24, .42), (.22, .82), (.34, .95), (.18, 1.02)], seg=30, mat=st), bowl(1.25, .98, .34), kit.lathe([(.26, 1.02), (.15, 1.15), (.13, 1.55), (.24, 1.70), (.12, 1.74)], seg=26, mat=st)]; cup = bowl(.70, 1.72, .24); keep(cup, lambda c: not (c.x > .12 and c.y < .10 + .12 * math.sin(c.x * 17))); out += [cup, kit.lathe([(.11, 1.76), (.08, 1.95), (.10, 2.02), (.02, 2.06)], seg=20, mat=st), kit.pipe([(0, 0, 2.0), (.02, -.01, 2.22), (.10, -.05, 2.34)], .022, M["bronze"])]
    out += [lay(office_stock()["chunk"], (x, y, z), (0, 0, 1), a, (.4, .2), k, .2, (.85,) * 3) for x, y, z, a, k in ((1.45, -.9, -.05, 1, .9), (1.1, -1.35, -.06, 2.2, .7), (.55, -.35, 1.12, .4, .6))]
    return out + [kit.pipe([(2.2 * math.cos(a), 2.2 * math.sin(a), .1), (2.2 * math.cos(a), 2.2 * math.sin(a), .34), (2.05 * math.cos(a), 2.05 * math.sin(a), .42)], .03, M["bronze"]) for a in (-.3, -1.2, -2.2)] + afloat(.9, -1.1, .9, 16, 91) + afloat(1.9, -2.6, .8, 8, 92)


def arc(cx, cy, rx, ry, a, b, n=11): return [(cx + rx * math.cos(math.radians(a + (b - a) * i / n)), cy + ry * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]


# Letters as a glass bender makes them: one line, drawn in a box of height 1. Each is (width, strokes).
BENT = {
    "A": (.66, [[(0, 0), (.33, 1), (.66, 0)], [(.13, .34), (.53, .34)]]), "B": (.54, [[(.28, .52), (0, .52), (0, 1), (.28, 1), *arc(.28, .76, .22, .24, 80, -90), *arc(.29, .26, .25, .26, 80, -90), (0, 0), (0, .46)]]),
    "D": (.62, [[(0, 0), (0, 1), (.2, 1), *arc(.2, .5, .42, .5, 80, -90), (.06, 0)]]), "E": (.5, [[(.5, 1), (0, 1), (0, 0), (.5, 0)], [(.04, .52), (.42, .52)]]), "F": (.5, [[(.5, 1), (0, 1), (0, 0)], [(.04, .52), (.40, .52)]]),
    "G": (.70, [[*arc(.36, .5, .36, .5, 48, 322, 16), (.66, .44), (.40, .44)]]), "H": (.56, [[(0, 0), (0, 1)], [(.56, 0), (.56, 1)], [(.04, .5), (.52, .5)]]), "I": (.0, [[(0, 0), (0, 1)]]), "K": (.54, [[(0, 0), (0, 1)], [(.52, 1), (.05, .44), (.54, 0)]]),
    "L": (.46, [[(0, 1), (0, 0), (.46, 0)]]), "N": (.58, [[(0, 0), (0, 1), (.58, 0), (.58, 1)]]), "O": (.76, [arc(.38, .5, .38, .5, 98, 442, 20)]), "P": (.54, [[(0, 0), (0, 1), (.28, 1), *arc(.28, .74, .26, .26, 80, -90), (.05, .48)]]),
    "R": (.56, [[(0, 0), (0, 1), (.28, 1), *arc(.28, .74, .26, .26, 80, -90), (.05, .48)], [(.30, .44), (.56, 0)]]), "S": (.54, [[*arc(.27, .75, .25, .25, 25, 260), *arc(.27, .25, .27, .25, 80, -155)]]), "T": (.56, [[(0, 1), (.56, 1)], [(.28, .95), (.28, 0)]]),
    "U": (.56, [[(0, 1), (0, .28), *arc(.28, .28, .28, .28, 190, 350), (.56, 1)]]), "V": (.62, [[(0, 1), (.31, 0), (.62, 1)]]), "W": (.86, [[(0, 1), (.22, 0), (.43, .78), (.64, 0), (.86, 1)]]), "'": (.0, [[(0, 1), (0, .78)]]), " ": (.22, []),
    "C": (.64, [arc(.36, .5, .36, .5, 50, 310, 16)]), "M": (.74, [[(0, 0), (.06, 1), (.37, .22), (.68, 1), (.74, 0)]]), "Y": (.60, [[(0, 1), (.30, .48), (.60, 1)], [(.30, .44), (.30, 0)]]),
}


def bent(lines, f, u, z, out, mat, r=.02, flat=1.0, tip=0, about=(0, 0), smooth=False):
    """Lines of (x, y) on a face, as tubes; `flat` presses them against it, `tip` turns them round `about`."""
    made = []
    for line in lines:
        o = kit.pipe([(x - about[0], y - about[1], 0) for x, y in line], r, mat, smooth); o.matrix_world = Matrix.Translation(f.at(u + about[0], out, z + about[1])) @ Matrix.Rotation(math.radians(f.turn), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(tip), 4, "Z") @ Matrix.Diagonal((1, 1, flat, 1)); made.append(o)
    return made


@functools.cache
def glass(color): return kit.paint(f"tube{color}", rgb(color), glow=1) if color else kit.paint("tube_off", rgb("#8b8983"), vary=.1)


def tubes(text, size, color, f, u, z, out, dead=(), half=(), fallen=(), r=.02, body=None, fat=.11, upright=0, gap=.24):
    """A word in neon, centred on u. `dead` letters are grey, `half` ones have lost a tube, `fallen` ones hang. `body` paints a letter behind each."""
    wide = [BENT[c][0] * size for c in text]; total = sum(wide) + gap * size * (len(text) - 1); x, made = -total / 2, []
    for i, c in enumerate(text):
        lines = [[(px * size, py * size) for px, py in line] for line in BENT[c][1]]; at, zz = (u + x, z) if not upright else (u - wide[i] / 2, z - upright * i); x += wide[i] + gap * size; tip, about = (-24, (0, size)) if i in fallen else (0, (0, 0))
        if body: made += bent(lines, f, at, zz, out - .028, body, fat * size, .35, tip, about)
        for j, line in enumerate(lines):
            if i in half and j == len(lines) - 1: line = line[:max(2, len(line) // 2)]
            made += bent([line], f, at, zz, out, glass(None if i in dead or (i in half and j) else color), r, 1, tip, about)
    return made


def ring(f, pts, color, out, r=.017, glow=1): return kit.pipe([f.at(u, out, z) for u, z in pts], r, kit.paint("tube", rgb(color), glow=glow) if glow else kit.paint("tube_off", rgb("#6d6a68")), False)


def painted(name, color, **dirt):
    """Sheet metal of a sign: enamel that rust comes through."""
    m = kit.paint(name, rgb(color), vary=.15); kit.weather(m, space="world", **{**dict(grime=.5, streaks=.55, rust=.38, wear=.5, moss=.08), **dirt}); return m


def tall_hotel(f):
    """HOTEL ANTIPODE: a blade with a globe on its head."""
    M = metals(); skin, edge = painted("sign_plum", "#43394a"), M["alu"]; top = 4.86; post = -.44
    blade = [(-.50, 1.42), (-.42, 1.30), (.42, 1.30), (.50, 1.42), (.50, top), *arc(0, top, .50, .50, 0, 180, 14)]
    out = [kit.cyl(.10, 5.7, tuple(f.at(post, .10, -1)), mat=M["steel"]), f.plate(blade, .08, -.20, 0, edge, .20), f.plate([(x * .93, 1.30 + (y - 1.30) * .985 + .03) for x, y in blade], .08, -.012, 0, skin, .02)]
    out += [f.box(.34, .06, .06, post + .10, -.10, z, M["rust"]) for z in (1.6, 3.2, 4.7)] + tubes("HOTEL", .20, "#ff5236", f, .08, 4.15, .04, r=.015) + bent([[(-.38, 0), (.38, 0)]], f, .08, 4.06, .04, glass("#ff5236"), .012)
    out += tubes("ANTIPODE", .275, "#a884ff", f, .08, 3.70, .04, dead=(2, 6), upright=.325, r=.019, body=M["dark"], fat=.10)
    globe = [arc(0, 0, .34, .34, 0, 360, 26), arc(0, 0, .15, .34, 90, 270, 14), arc(0, 0, .34, .11, 180, 360, 14)]; out += bent(globe, f, .08, top - .02, .04, glass("#d6e6ff"), .013) + bent([arc(0, 0, .15, .34, -90, 90, 14)], f, .08, top - .02, .04, glass(None), .013)
    return out + [kit.pipe([f.at(post, .10, 4.7), f.at(-.2, .10, 5.55), f.at(.08, -.10, 5.38)], .018, M["steel"]), kit.cable(tuple(f.at(post, .05, 3.0)), tuple(f.at(post - .7, .5, .0)), .4, .013, M["cable"])]


def low_noodles(f):
    """NOODLES: a low board, and a bowl that steams over it."""
    M = metals(); skin = painted("sign_soup", "#5a4a34"); out = [kit.box((.11, .11, 3.25), tuple(f.at(x, -.10, -1)), mat=M["steel"]) for x in (-.95, .95)]
    out += [f.box(3.3, .16, .74, 0, -.10, 1.62, skin, .03), f.box(3.4, .22, .05, 0, -.10, 2.36, M["alu"]), f.box(3.4, .22, .05, 0, -.10, 1.585, M["alu"])] + tubes("NOODLES", .42, "#ff3a22", f, .32, 1.78, .03, dead=(3,), half=(5,), r=.022, body=painted("sign_cream", "#a8977a"), fat=.12)
    bowl = [arc(0, 0, .30, .24, 180, 360, 14) + [(-.30, 0)], [(-.12, -.27), (.12, -.27)]]; out += bent(bowl, f, -1.27, 2.10, .03, glass("#fff0d2"), .018) + bent([[(-.02, .02), (.20, .52)], [(.07, .02), (.31, .48)]], f, -1.27, 2.10, .03, glass("#ffb648"), .014)
    steam = lambda x, h: [(x + .045 * math.sin(k * .9), .08 + h * k / 12) for k in range(13)]; out += bent([steam(-.22, .62)], f, -1.27, 2.10, .03, glass("#fff0d2"), .013) + bent([steam(-.12, .74)], f, -1.27, 2.10, .03, glass(None), .013)
    out += [kit.pipe([f.at(-1.55, -.02, 2.38), f.at(-1.55, -.02, 2.9), f.at(-1.0, -.02, 2.9), f.at(-1.0, -.02, 2.38)], .014, M["dark"], False)]
    return out + [kit.cable(tuple(f.at(1.5, 0, 1.6)), tuple(f.at(1.9, .5, 0)), .3, .013, M["cable"]), kit.cable(tuple(f.at(-.95, -.05, 1.6)), tuple(f.at(.95, -.05, 1.6)), .22, .012, M["cable"])]


def round_dental(f):
    """DENTAL: a rounded box on one leg, a tooth beside the word."""
    M = metals(); skin = painted("sign_white", "#8f9a99", rust=.30); w, z0, z1, r = 1.34, 1.70, 2.66, .30
    box_ = [*arc(w - r, z0 + r, r, r, -90, 0, 6), *arc(w - r, z1 - r, r, r, 0, 90, 6), *arc(-w + r, z1 - r, r, r, 90, 180, 6), *arc(-w + r, z0 + r, r, r, 180, 270, 6)]
    out = [kit.cyl(.12, 2.75, tuple(f.at(0, -.10, -1)), mat=M["steel"]), kit.cyl(.20, .08, tuple(f.at(0, -.10, 1.62)), mat=M["alu"]), f.plate(box_, 0, -.22, 0, M["alu"], .22), f.plate([(x * .965, z0 + .03 + (z - z0) * .94) for x, z in box_], 0, -.012, 0, skin, .02)]
    tooth = [(-.02, .30), (-.10, .36), (-.22, .34), (-.27, .20), (-.24, .02), (-.19, -.12), (-.16, -.32), (-.10, -.36), (-.06, -.20), (0, -.12), (.06, -.20), (.10, -.36), (.16, -.32), (.19, -.12), (.24, .02), (.27, .20), (.22, .34), (.10, .36), (.02, .30)]
    out += bent([tooth], f, -.96, 2.18, .04, glass("#f2f7ff"), .018) + tubes("DENTAL", .37, "#4f9bff", f, .36, 1.99, .04, dead=(2,), half=(4,), r=.02, body=painted("sign_navy", "#34455c"), fat=.12) + bent([[(-.75, 0), (.75, 0)]], f, .36, 1.87, .04, glass(None), .013)
    return out + [kit.cable(tuple(f.at(.5, -.1, 1.7)), tuple(f.at(.9, .5, 0)), .25, .013, M["cable"])]


def small_open(f):
    """OPEN, without the N: a box on a bent arm."""
    M = metals(); skin = painted("sign_black", "#2c2f33", rust=.3); out = [kit.cyl(.055, 3.35, tuple(f.at(-.52, -.06, -1)), (0, 0, 0), mat=M["steel"]), kit.pipe([f.at(-.52, -.06, 2.28), f.at(.42, -.06, 2.28)], .022, M["steel"], False)] + [kit.pipe([f.at(x, -.06, 2.28), f.at(x + .01, -.06, z)], .008, M["dark"], False) for x, z in ((-.28, 2.09), (.34, 2.03))]
    hung = [f.box(.98, .10, .50, .04, -.06, 1.56, skin, .04)] + tubes("OPEN", .24, "#ff4238", f, .04, 1.69, .02, dead=(3,), r=.015) + bent([[*arc(.33, .10, .11, .11, -90, 0, 4), *arc(.33, .30, .11, .11, 0, 90, 4), *arc(-.33, .30, .11, .11, 90, 180, 4), *arc(-.33, .10, .11, .11, 180, 270, 4), (.33, -.01)]], f, .04, 1.61, .02, glass("#46b4ff"), .012)
    c = f.at(.04, 0, 1.8); lean = Matrix.Translation(c) @ Matrix.Rotation(math.radians(f.turn), 4, "Z") @ Matrix.Rotation(math.radians(3.5), 4, "Y") @ Matrix.Rotation(math.radians(-f.turn), 4, "Z") @ Matrix.Translation(-c)
    for o in hung: o.matrix_world = lean @ o.matrix_world
    return out + hung


def drowned_bank(f):
    """HIGH GROUND SAVINGS: a stone sign of a bank, in water up to its words."""
    M = metals(); skin = painted("sign_green", "#33463d", rust=.25); out = [f.box(3.5, .46, 1.25, 0, -.23, -1, M["stone"], .03), f.box(3.7, .60, .10, 0, -.23, .25, M["concrete"], .02), f.box(3.3, .24, 1.22, 0, -.23, .35, skin, .02), f.box(3.42, .32, .07, 0, -.23, 1.57, M["bronze"], .01)]
    out += tubes("HIGH GROUND", .30, "#8dffb4", f, .10, 1.09, -.08, dead=(1, 8), half=(6,), r=.017, body=M["bronze"], fat=.10) + tubes("SAVINGS", .30, "#8dffb4", f, .38, .56, -.08, dead=(4, 5), r=.017, body=M["bronze"], fat=.10)
    out += bent([[(-.34, 0), (-.06, .40), (.05, .24), (.14, .34), (.38, 0)], [(-.44, 0), (.48, 0)]], f, -.98, .58, -.08, glass("#ffe39a"), .015)
    c = f.at(0, 0, 0); lean = Matrix.Translation(c) @ Matrix.Rotation(math.radians(f.turn), 4, "Z") @ Matrix.Rotation(math.radians(4.5), 4, "Y") @ Matrix.Rotation(math.radians(-f.turn), 4, "Z") @ Matrix.Translation(-c)
    for o in out: o.matrix_world = lean @ o.matrix_world
    return out + [lay(office_stock()["chunk"], f.at(1.9, .5, -.08), yaw=1, k=.9, tint=(.8,) * 3)]


def life(f):
    """SPARROWHAWK LIFE, WE'LL BE THERE: the sign of an insurance tower, of which the roof is left above the water."""
    M, rnd, S = metals(), random.Random(8), office_stock(); steel, tin, warm = painted("sign_frame", "#4c4a46", rust=.6), painted("sign_tin", "#9a9282", rust=.45), painted("sign_red", "#6e3a30", rust=.4); W = 9.0
    roof = [f.box(W + 1.6, 2.6, 1.3, 0, -.9, -1.05, M["concrete"], .03), f.box(W + 1.76, .30, .30, 0, .32, .20, M["alu"], .02), f.box(1.7, 1.3, .9, -2.9, -1.2, .22, M["tile"], .02), f.box(1.2, 1.0, .75, 2.4, -1.3, .22, M["alu"], .03)] + [lay(rnd.choice([S["chunk"], S["tile"], *S["loose"]]), f.at(rnd.uniform(-4.8, 4.8), rnd.uniform(-1.9, .1), .25), yaw=rnd.uniform(0, 6), k=rnd.uniform(.5, 1.2), tint=(rnd.uniform(.6, 1),) * 3) for _ in range(34)]
    P = lambda u, o, z: f.at(u, o - .55, z); xs = np.linspace(-W / 2, W / 2, 9); out = [kit.pipe([P(x, 0, .2), P(x, 0, 3.72)], .045, steel, False) for x in xs] + [kit.pipe([P(x, -.9, .2), P(x, -.9, 1.9), P(x, 0, 3.5)], .035, steel, False) for x in xs[::2]] + [kit.pipe([P(-W / 2, 0, z), P(W / 2, 0, z)], .04, steel, False) for z in (.92, 1.86, 2.10, 3.24, 3.72)]
    out += [kit.pipe([P(a, 0, .92 if i % 2 else 1.86), P(b, 0, 1.86 if i % 2 else .92)], .022, steel, False) for i, (a, b) in enumerate(zip(xs, xs[1:]))] + [kit.pipe([P(x, 0, z), P(x, -.9, 1.9 if z > 1.5 else .5)], .025, steel, False) for x in xs[::2] for z in (.92, 1.86)] + [P_ for x in (-4.5, 4.5) for P_ in [kit.pipe([P(x, .02, .2), P(x, .02, 3.72)], .05, steel, False)]]
    out += tubes("SPARROWHAWK", .92, "#dff0ff", f, 0, 2.20, -.36, dead=(3, 4, 8), half=(7,), fallen=(9,), r=.032, body=tin, fat=.12, gap=.22) + tubes("LIFE", .74, "#dff0ff", f, -3.48, 1.02, -.36, dead=(2,), r=.03, body=tin, fat=.12) + tubes("WE'LL BE THERE", .60, "#ff8a3a", f, 1.05, 1.08, -.36, r=.03, body=warm, fat=.12)
    wing = [[(.05, .13), (.30, .33), (.66, .46), (1.02, .40), (1.42, .08)], [(1.42, .08), (1.04, .22), (.74, .16), (.46, .03), (.24, -.08), (.13, -.16)]]; tail = [[(-.13, -.16), (-.09, -.34), (-.22, -.64)], [(-.22, -.64), (0, -.52), (.22, -.64)], [(.22, -.64), (.09, -.34), (.13, -.16)]]; head = [[(-.05, .13), (-.08, .24), (-.02, .33), (.06, .32), (.16, .22)], [(.16, .22), (.07, .21), (.05, .13)]]
    bird = [[(-x, y) for x, y in line] for line in wing] + tail + head
    out += [kit.pipe([P(x, 0, 3.72), P(x * .9, 0, 4.45)], .03, steel, False) for x in (-.7, .7)] + [kit.pipe([P(-.7, 0, 4.25), P(.7, 0, 4.25)], .025, steel, False)] + bent(bird, f, 0, 4.38, -.40, glass("#ffd48a"), .026, smooth=True) + bent(wing, f, 0, 4.38, -.40, glass(None), .026, smooth=True)
    out += [kit.cable(tuple(P(-3.4, 0, 1.0)), tuple(f.at(-4.6, .7, .0)), .3, .018, M["cable"]), kit.cable(tuple(P(1.2, 0, 3.7)), tuple(P(3.5, 0, 2.1)), .5, .016, M["cable"])]
    c = f.at(-W / 2, 0, 0); lean = Matrix.Translation(c) @ Matrix.Rotation(math.radians(f.turn), 4, "Z") @ Matrix.Rotation(math.radians(3.2), 4, "Y") @ Matrix.Rotation(math.radians(-f.turn), 4, "Z") @ Matrix.Translation(-c + Vector((0, 0, .22)))
    for o in roof + out: o.matrix_world = lean @ o.matrix_world
    return roof + out + afloat(*f.at(.5, 1.2, 0).xy, 1.8, 22, 208)


def bucket(k):
    """One stands, one lies: tin, with a hand of green water left in it."""
    M = metals(); tin = painted("bucket_tin" if k == 1 else "bucket_blue", "#8b8f8c" if k == 1 else "#41586a", rust=.45, moss=.15); r, R, h = .105, .150, .29
    out = [kit.lathe([(.001, .012), (r, .012), (r, 0), (r + .006, .0), (R, h), (R + .010, h + .004), (R + .010, h + .014), (R - .004, h + .012), (R - .010, h - .004), (r - .004, .03), (.001, .03)], seg=30, mat=tin)] + [kit.lathe([(r + (R - r) * z / h + .004, z - .006), (r + (R - r) * z / h + .009, z), (r + (R - r) * z / h + .006, z + .006)], seg=30, mat=tin) for z in (.09, .20)]
    if k == 1: out += [kit.cyl(R - .022, .004, (0, 0, .20), mat=kit.paint("bucket_water", (.012, .030, .020), vary=.1)), kit.pipe([(R * math.cos(a) * 1.02, R * math.sin(a) * .5 - .02, h - .02 - .11 * math.sin(a)) for a in np.linspace(0, math.pi, 12)], .006, M["dark"])]
    else: out += [kit.pipe([(R * math.cos(a) * 1.02, -.02 - .13 * math.sin(a), h - .015 + .06 * math.sin(a)) for a in np.linspace(0, math.pi, 12)], .006, M["dark"])]
    if k == 2:
        lie = Matrix.Translation((0, .10, R + .006)) @ Matrix.Rotation(math.radians(28), 4, "Z") @ Matrix.Rotation(math.radians(83), 4, "X")
        for o in out: o.matrix_world = lie @ o.matrix_world
    return out


def sign(k):
    M = metals(); st = M["steel"]; out = []
    if k == 1:
        f = Face("front", 0, .30); out += [kit.box((.12, .12, 4.1), (x, .05, -1), mat=st) for x in (-.95, .95)] + [f.box(2.5, .16, 1.15, 0, -.10, 1.95, M["span_a"], .02), f.box(2.6, .22, .06, 0, -.10, 3.09, M["alu"]), f.box(2.6, .22, .06, 0, -.10, 1.91, M["alu"])]
        out += tubes("VESPER", .50, "#ff6a86", f, 0, 2.46, .03, dead=(3,), r=.022, body=M["alu"], fat=.10) + tubes("ROOMS", .22, "#ffd08a", f, -.28, 2.09, .03, r=.015) + [ring(f, [(.55, 2.16), (1.0, 2.16), (.88, 2.26)], "#ffd08a", .03), ring(f, [(1.0, 2.16), (.88, 2.06)], "#ffd08a", .03), kit.cable((.95, .0, 2.9), (1.3, -.3, .0), .5, .014, M["cable"])]
    elif k == 2:
        f = Face("front", 0, .24); out += [kit.cyl(.09, 5.0, (-.32, 0, -1), mat=st), f.box(.62, .20, 2.7, .10, -.10, 1.25, M["dark"], .03), f.box(.70, .24, .05, .10, -.10, 3.95, M["alu"]), f.box(.70, .24, .05, .10, -.10, 1.21, M["alu"])]
        for i, ch in enumerate("ORSINO"): out += tubes(ch, .33, "#6ae4d4", f, .10, 3.47 - .43 * i, .03, dead=(0,) if i == 4 else (), r=.02, body=M["alu"], fat=.10)
        out += [ring(f, [(-.14, 1.32), (.34, 1.32), (.34, 3.90), (-.14, 3.90), (-.14, 1.32)], "#ff7a50", .02, .011), kit.pipe([(-.32, 0, 3.9), (.1, 0, 4.3), (.36, 0, 3.98)], .02, st)]
    else:
        f = Face("right", .30, 0); out += [kit.box((.12, .12, 3.9), (-.05, y, -1), mat=st) for y in (-1.05, 1.05)] + [f.box(2.7, .16, 1.2, 0, -.10, 1.65, M["span_c"], .02), f.box(2.8, .22, .06, 0, -.10, 2.84, M["bronze"]), f.box(2.8, .22, .06, 0, -.10, 1.61, M["bronze"])]
        out += tubes("CANDLE", .42, "#ffb648", f, .30, 2.18, .03, dead=(1,), r=.021, body=M["bronze"], fat=.10) + tubes("DISPENSARY", .20, "#a8e8b4", f, .30, 1.82, .03, dead=(6, 7), r=.013) + [ring(f, [(-1.12 + a, 2.26 + b) for a, b in ((-.08, -.24), (.08, -.24), (.08, -.08), (.24, -.08), (.24, .08), (.08, .08), (.08, .24), (-.08, .24), (-.08, .08), (-.24, .08), (-.24, -.08), (-.08, -.08), (-.08, -.24))], "#8af0a4", .03), kit.cable((0, 1.0, 2.7), (.3, 1.4, 0), .5, .014, M["cable"])]
    return out + afloat(.2, -.5, .8, 7, 100 + k)


def algae(k):
    """A mat of weed with a ragged edge, flat on the water."""
    m = kit.paint(f"weed{k}", rgb("#4a5c2a"), vary=.2); m["drowned"] = 1; t = kit.Tree(m); p = kit.principled(m); at = t.node("TexCoord", 3); size = ((1.6, 1.1), (2.2, 1.5), (1.2, 1.6))[k - 1]; off = t.node("Mapping", Vector=at, Location=(k * 7.3, k * 3.1, 0)); far = t.node("VectorMath", 1, {"operation": "LENGTH"}, _0=t.node("Mapping", Vector=at, Scale=(1 / size[0], 1 / size[1], 0)))
    big, mid, fine = t.noise(off, .9), t.noise(off, 4.0), t.noise(off, 26.0); body = t.math("SUBTRACT", t.math("ADD", 1.0, t.mul(t.math("SUBTRACT", big, .5), 1.6)), far); mask = t.ramp(t.math("ADD", body, t.mul(t.math("SUBTRACT", mid, .5), 1.5)), .30, .42); specks = t.mul(t.ramp(fine, .60, .66), t.ramp(body, .0, .5))
    t.put(p.inputs["Base Color"], t.mix(t.ramp(mid, .35, .7), t.mix(t.ramp(fine, .4, .65), (.020, .032, .010, 1), (.075, .110, .026, 1)), t.mix(t.ramp(fine, .4, .6), (.09, .12, .03, 1), (.19, .20, .075, 1)))); t.put(p.inputs["Alpha"], t.mul(t.math("MAXIMUM", mask, specks), .93)); h = lambda x, y: .012 + .02 * kit.noise3(x * 5, y * 5, k)
    return [kit.grid(lambda u, v: ((u - .5) * size[0] * 2.6, (v - .5) * size[1] * 2.6, h(u * size[0] * 2.6, v * size[1] * 2.6)), 90, 90, 0, m)] + afloat(.1, 0, min(size) * .8, 12, 110 + k)


def cables(k):
    M = metals(); rnd = random.Random(120 + k); c = M["cable"]; out = []
    if k == 1:
        for j in range(3): out.append(kit.pipe([(x, .3 * math.sin(x * 1.3 + j * .4) + .06 * j - .1 * j * x, .03 + .02 * j + .05 * max(0, math.sin(x * 2.1 + j))) for x in np.linspace(-2.6, 1.6, 14)], (.026, .018, .014)[j], c))
        out += [kit.pipe([(1.6, -.42 - .02 * j, .06), (1.72, -.44 + .06 * (j - 1), .13), (1.8 + .02 * j, -.42 + .13 * (j - 1), .2)], .008, kit.paint("strand", rgb("#b0764a"))) for j in range(4)] + [kit.lathe([(.05, 0), (.09, .03), (.05, .06), (.09, .09), (.05, .12), (.09, .15), (.04, .18)], (-.7, .1, .10), (80, 0, 30), mat=kit.paint("insulator", rgb("#6a4a38")))]
    else:
        for j in range(4): out.append(kit.pipe([(.8 * math.cos(a * (1 + .1 * j)) * (1.4 + .5 * math.sin(a * .7 + j)), .6 * math.sin(a) * (1.2 + .4 * math.cos(a * .5 + j)), .03 + .03 * j + .04 * max(0, math.sin(a * 2.3 + j))) for a in np.linspace(0, 7.5 + j, 26)], (.026, .02, .016, .016)[j], c))
        out += [kit.box((1.9, .12, .12), (-.2, .1, .02), (4, 0, 24), mat=M["wood"]), *[kit.lathe([(.04, 0), (.07, .03), (.04, .06), (.07, .09), (.03, .13)], (x, .1 + .43 * x, .13), mat=kit.paint("insulator2", rgb("#6a4a38"))) for x in (-.8, .3)]]
    return out + afloat(0, -.3, 1.3, 8, 130 + k)


def flotsam(k):
    more = [[("o_chair", -.4, .2, .0, 40, 78, 0, .4), ("o_drawer", .6, -.3, 0, 20, 90, 0, .55)], [("o_cooler", .1, .2, 0, 70, 90, 0, .5)], [("o_chair2", .5, .3, 0, 10, 0, 80, .45), ("o_board", -.6, -.2, .02, 30, 0, 0, .3), ("o_board", -.3, .1, .03, 75, 0, 0, .2)], [("o_cabinet", 0, 0, 0, 25, 90, 0, .6)]][k - 1]
    return afloat(0, 0, 1.4, 34, 140 + k, more)


def desk(k):
    if k == 1: more = [("o_desk", 0, .1, -.32, 8, 0, 0, 0), ("o_chair", .2, -.75, -.42, 200, 12, 6, 0), ("tv", -.35, .15, .43, 190, 0, 0, 0)]
    else: more = [("o_cabinet", -.35, .2, -.7, 0, 4, 0, 0), ("o_cabinet", .15, .25, -.72, 6, 0, 5, 0), ("o_drawer", .5, -.3, -.3, 30, 0, 10, 0), ("o_cooler", -.4, -.4, -.65, 80, 0, 7, 0)]
    stock("tv", "television_02", .55, 700, grime=.5, moss=.2); return afloat(.2, -.5, 1.1, 24, 150 + k, more)


def planter(k):
    """1 is long and whole. 2 lost a corner and its soil, and the tree leans out. 3 is split, and the tree broke."""
    M, S, rnd = metals(), office_stock(), random.Random(k); w, d = (2.2, 1.2) if k == 1 else (1.4, 1.4); soil = kit.texture("rubble", tint=(.28, .26, .2)); weed = kit.paint("weed", rgb("#46552a"), vary=.4); wall = M["stone"]; green = [stock("nettle", "nettle_plant", .75, 5000, grime=.3), stock("fern", "fern_02", .8, 5000, grime=.3)]
    F, R = Face("front", w, d), Face("right", w, d); chip = lambda pts: [(u, z + 1 + rnd.uniform(-.022, .006)) for u, z in pts]; line = lambda a, b, z: [(u, z) for u in np.arange(a, b, .11 if b > a else -.11)]
    front = {1: line(1.1, -1.1, .5), 2: [(.7, .02), (.60, .10), (.46, .13), (.36, .27), (.22, .30), (.12, .46)] + line(.02, -.7, .5), 3: line(.7, .15, .5) + [(.10, .40), (-.08, .34), (-.30, .37), (-.42, .29), (-.55, .33)]}[k]
    side = {1: line(.6, -.45, .5), 2: line(.7, -.08, .5) + [(-.12, .44), (-.20, .26), (-.34, .22), (-.42, .08), (-.55, .02)], 3: line(.7, .10, .5) + [(.06, .30), (.02, -.2)]}[k]
    out = [kit.box((w, .14, 1.5), (0, d / 2 - .07, -1), mat=wall), kit.box((.14, d - .285, 1.5), (-w / 2 + .07, 0, -1), mat=wall), F.plate([(-w / 2, 0), (w / 2, 0)] + chip(front) + [(-w / 2, front[-1][1] + 1)], 0, -.14, -1, wall, .14), R.plate([(-d / 2 + .142 if k < 3 else .02, 0), (d / 2 - .142, 0), (d / 2 - .142, 1.5)] + chip([p for p in side if p[0] < d / 2 - .142]) + ([(-d / 2 + .142, side[-1][1] + 1)] if k < 3 else []), 0, -.14, -1, wall, .14)]
    if k == 3: slab = R.plate([(-.50, 0), (.0, 0), (.0, 1.16), (-.06, 1.34), (-.10, 1.49), (-.28, 1.47), (-.50, 1.5)], 0, -.14, -1, wall, .14); c = R.at(0, 0, -1); slab.matrix_world = Matrix.Translation(c + Vector((.02, 0, 0))) @ Matrix.Rotation(math.radians(13), 4, "Y") @ Matrix.Rotation(math.radians(-3), 4, "X") @ Matrix.Translation(-c) @ slab.matrix_world; out.append(slab)
    away = {1: (9, 9), 2: (.7, -.7), 3: (.8, -.15)}[k]; ground = lambda x, y: .38 - .46 * math.exp(-((x - away[0]) ** 2 + (y - away[1]) ** 2) / .42) + .05 * kit.noise3(x * 3, y * 3, k)
    out.append(kit.grid(lambda u, v: (x := (u - .5) * (w - .2), y := (v - .5) * (d - .2), ground(x, y)), 30, 26, 0, soil))
    if k > 1:
        a, b = away; out += [kit.grid(lambda u, v: (a + .1 + (q := .62 * v) * math.cos(u * 6.2832), b - .05 + q * math.sin(u * 6.2832), .13 * (1 - v * v) - .34 * v ** 3 + .05 * kit.noise3(u * 9 if v else 0, v * 5, k)), 26, 9, 0, soil)] + [lay(S["chunk"], (a + x, b + y, z), yaw=x * 9, k=s, tint=(.8,) * 3) for x, y, z, s in ((.25, -.30, -.05, 1.1), (.50, .10, -.08, .8), (-.35, -.42, -.08, .9), (.05, -.62, -.06, .5))]
        out.append(kit.box((.52, .14, .34), (a + (-.55 if k == 2 else .62), b - .52, -.14), (24, 12, 35), .012, wall))
    for f, L in ((F, w), (R, d)):  # weed at the height of the water
        out += [f.plate([(-L / 2, .0), (L / 2, .0)] + [(u, .05 + .05 * abs(kit.noise3(u * 6, k, f.turn)) + .05 * rnd.random()) for u in np.arange(L / 2, -L / 2, -.045)], 0, .004, .0, weed, .012)] if k != 3 or f is F else []
        out += [kit.pipe([f.at(u, .012, z0), f.at(u + rnd.gauss(0, .02), .03, z0 * .5), f.at(u + rnd.gauss(0, .03), .02, -.02)], .005, weed) for u in np.linspace(-L / 2 + .1, L / 2 - .75, 6 if k > 1 else 9) for z0 in (rnd.uniform(.16, .46),)]
    for i in range(9 if k == 1 else 5): x, y = rnd.uniform(-w / 2 + .3, w / 2 - .3), rnd.uniform(-d / 2 + .3, d / 2 - .3); out.append(lay(rnd.choice(green), (x, y, ground(x, y)), yaw=rnd.uniform(0, 6), k=rnd.uniform(.7, 1.25), tint=(.62, .60, .42) if rnd.random() < .5 else (.5, .6, .4)))
    def limb(p, v, r, n):
        q = p + v; made = [kit.pipe([p, p.lerp(q, .5) + Vector((rnd.gauss(0, .05), rnd.gauss(0, .05), 0)), q], r, M["wood"])]
        return made + [m for _ in range(rnd.choice([2, 2, 3])) for m in limb(q, (v * .72 + Vector((rnd.gauss(0, .3), rnd.gauss(0, .3), rnd.gauss(.05, .15))) * v.length), r * .62, n - 1)] if n else made
    if k == 2: out += limb(Vector((-.10, .10, .22)), Vector((.42, -.26, 1.02)), .06, 4) + [kit.pipe([(-.10, .10, .30), (-.10 + a, .10 + b, .26 + .05 * c), (-.10 + 2 * a, .10 + 2 * b, .24 - .20 * c)], .022, M["wood"]) for a, b, c in ((.22, -.10, 1), (.10, -.24, 1), (-.20, .06, 0), (-.05, .22, 0))]
    if k == 3: out += [kit.pipe([(-.1, .05, .2), (-.08, .04, .7), (-.02, .02, 1.02)], .065, M["wood"])] + [kit.pipe([(-.02 + a, .02 + b, .92), (.0 + a * 1.5, .02 + b * 1.5, 1.12 + c)], .014, M["wood"]) for a, b, c in ((.03, .02, .06), (-.03, .02, .0), (.0, -.035, .10))] + limb(Vector((.02, -.02, .98)), Vector((.72, -.50, -.60)), .055, 3)
    return out + afloat(.2, -d / 2 - .4, .8, 8, 160 + k)


def vent():
    M = metals(); out = [kit.box((1.8, 1.4, 1.9), (0, 0, -1), mat=M["stone"]), kit.box((1.95, 1.55, .12), (0, 0, .9), mat=M["concrete"]), kit.box((1.5, 1.1, .02), (0, 0, 1.02), mat=M["black"])] + [kit.box((1.5, .05, .05), (0, y, 1.03), mat=M["steel"]) for y in np.linspace(-.5, .5, 12)] + [kit.box((.05, 1.1, .06), (x, 0, 1.03), mat=M["steel"]) for x in (-.72, 0, .72)] + [f.box(L, .04, .035, 0, .02, z, M["dark"], 0, 25) for f, L in ((Face("front", 1.8, 1.4), 1.3), (Face("right", 1.8, 1.4), .95)) for z in np.arange(.30, .85, .08)]
    return out + afloat(.3, -1.1, .8, 9, 170)


def bollards():
    M = metals(); return [o for i, x in enumerate((-1.6, -.55, .5, 1.6)) for o in (kit.cyl(.10, 1.5, (x, 0, -1), (0, (0, 3, -9, 1)[i], 0), mat=M["steel"]), kit.lathe([(.12, 0), (.12, .06), (.02, .10)], (x + (0, .02, -.24, 0)[i], 0, (.5, .5, .46, .5)[i]), (0, (0, 3, -9, 1)[i], 0), mat=M["alu"]))] + [kit.cable((-1.6, 0, .42), (-.55, 0, .42), .16, .014, M["dark"]), kit.cable((.35, 0, .4), (1.6, 0, .42), .2, .014, M["dark"])] + afloat(0, -.3, 1.2, 8, 175)


# ---------------------------------------------------------------- what one remembers

def slope(x): return 3.62 - (x + 2.6) * math.tan(math.radians(30))


def escalator():
    """Two moving stairs that come out of the water and end at a torn floor. They run down toward +x."""
    M, S, rnd = metals(), office_stock(), random.Random(31); tread, comb = painted("tread", "#5d6163", rust=.3, streaks=.1, moss=.1), kit.paint("comb", rgb("#b08a32"), vary=.2); rubber = kit.paint("handrail", rgb("#26282b"), vary=.1); clad = painted("clad", "#7f8683", rust=.3); glow = kit.paint("skirt_light", rgb("#a8ffd8"), glow=.95); off = kit.paint("skirt_dead", rgb("#5a6460")); out = []
    x0, x1 = -2.6, 5.0; lanes = (-.80, .80)
    for y in lanes:
        for i in range(20):
            x, z = x0 + .20 + .40 * i, slope(x0 + .40 * (i + 1)); sag = -.10 if y > 0 and i in (7, 8) else 0
            if z < -1.0 or (y < 0 and i == 5): continue
            out += [kit.box((.42, .98, .20), (x, y, z - .02 + sag), (0, 4 if sag else 0, 0), .006, tread), kit.box((.035, .98, .006), (x + .185, y, z + .181 + sag), mat=comb)] + [kit.box((.40, .012, .010), (x, y + k * .098, z + .180 + sag), bevel=0, mat=M["dark"]) for k in range(-4, 5)]
        for s in (-1, 1):
            e = y + s * .56; own = (e == lanes[0] - .56); line = [(x0 - .95, e, 3.62 + .95), (x0 - .1, e, 3.62 + .95), (x0 + .35, e, slope(x0 + .35) + 1.02), (x1 - 1.2, e, slope(x1 - 1.2) + 1.02), (x1, e, slope(x1) + 1.02)]
            out += [kit.pipe([(x0 - .95, e, 3.70), (x0 - 1.22, e, 3.86), (x0 - 1.30, e, 4.14), (x0 - 1.20, e, 4.42), *line], .038, rubber)] if not (y > 0 and s < 0) else [kit.pipe(line[:3] + [(x0 + 1.4, e, slope(x0 + 1.4) + 1.0), (x0 + 1.9, e - .16, slope(x0 + 1.9) + .55), (x0 + 2.2, e - .26, slope(x0 + 2.2) + .22), (x0 + 2.7, e - .22, slope(x0 + 2.7) + .20)], .036, rubber)]
            for i in range(6):
                a, b = x0 + .15 + i * 1.12, x0 + .15 + (i + 1) * 1.12 - .05
                if (i, s, y > 0) in ((3, -1, False), (1, -1, True), (4, 1, True)): continue
                pts = [(a, slope(a) + .27), (b, slope(b) + .27), (b, slope(b) + .98), (a, slope(a) + .98)] if (i, s, y > 0) != (2, -1, False) else [(a, slope(a) + .27), (b, slope(b) + .27), (b, slope(b) + .52), (b - .5, slope(b - .5) + .40), (a + .3, slope(a + .3) + .86), (a, slope(a) + .98)]
                out.append(kit.prism(pts, .014, (0, e + .007, 0), (90, 0, 0), 0, M[rnd.choice(["glass_a", "glass_b", "glass_d"])]))
            out.append(kit.prism([(x0 - .9, 3.60), (x0, 3.60), (x1, slope(x1)), (x1, slope(x1) + .26), (x0 + .05, 3.90), (x0 - .9, 3.90)], .07, (0, e + .035, 0), (90, 0, 0), .006, M["alu"]))
            for i in range(9):
                a, b = x0 + .3 + i * .62, x0 + .3 + (i + 1) * .62 - .08; g = off if rnd.random() < .34 else glow; out.append(kit.prism([(a, slope(a) + .20), (b, slope(b) + .20), (b, slope(b) + .235), (a, slope(a) + .235)], .012, (0, e - s * .030 + .006, 0), (90, 0, 0), 0, g))
                if s < 0 and y < 0: out.append(kit.prism([(a, slope(a) + .06), (b, slope(b) + .06), (b, slope(b) + .10), (a, slope(a) + .10)], .012, (0, e - .040, 0), (90, 0, 0), 0, g if rnd.random() < .7 else off))
    side = [(x0 - .9, 3.58), (x0, 3.58), (x1, slope(x1) - .02), (x1, slope(x1) - .95), (x0 + .2, 2.62), (x0 - .9, 2.62)]; out += [kit.prism(side, 2.70, (0, 1.35, 0), (90, 0, 0), .02, clad)] + [kit.prism([(a, slope(a) - .82), (a + .04, slope(a) - .82), (a + .04, slope(a) - .10), (a, slope(a) - .10)], .012, (0, -1.352, 0), (90, 0, 0), 0, M["dark"]) for a in np.arange(x0 + .8, x1 - .4, 1.15)]
    slab = kit.prism([(1.05, -2.0), (.95, -.9), (1.12, 0), (.96, 1.3), (1.1, 2.0), (-1.6, 2.1), (-2.0, .9), (-1.55, .2), (-2.1, -.8), (-1.5, -1.5), (-1.7, -2.1), (-.4, -1.95)], .30, (-4.5, 0, 3.30), mat=M["slab"], bevel=.01); out += [slab, kit.box((1.1, 3.6, .012), (-4.1, 0, 3.602), mat=M["carpet"])]
    for x, y in ((-4.7, 1.3), (-4.6, -1.35)): out += [kit.box((.46, .46, 4.3), (x, y, -1), bevel=.03, mat=M["concrete"]), kit.box((.44, .44, .9 if y > 0 else .35), (x, y, 3.6), bevel=.03, mat=M["concrete"])] + [kit.pipe([(x + a, y + b, 3.9 if y < 0 else 4.4), (x + a * 1.3, y + b * 1.3, 4.3 if y < 0 else 4.9), (x + a * 2.4 + rnd.gauss(0, .15), y + b * 2.4 + rnd.gauss(0, .15), rnd.uniform(4.5, 4.8) + .5 * (y > 0))], .012, M["rust"]) for a in (-.15, .15) for b in (-.15, .15)]
    out += [kit.pipe([(-6.1 - .1 * k, -1.7 + .45 * k, 3.45), (-6.45 - .12 * (k % 3), -1.7 + .45 * k, 3.4), (-6.7 - .1 * (k % 2), -1.72 + .45 * k, 3.05 + .15 * (k % 3))], .012, M["rust"]) for k in range(8)]
    out += [lay(rnd.choice([S["chunk"], S["tile"], *S["loose"]]), (rnd.uniform(-5.9, -3.6), rnd.uniform(-1.7, 1.7), 3.62), yaw=rnd.uniform(0, 6), k=rnd.uniform(.4, 1), tint=(rnd.uniform(.6, .95),) * 3) for _ in range(22)] + [lay(S["furniture"][1], (-4.0, .75, 3.62), yaw=2.4, tint=(.7,) * 3)]
    return out + [lay(rnd.choice(S["sheets"]), (x, y, slope(x) + .30), (.35, 0, 1), rnd.uniform(0, 6), tint=(.8,) * 3) for x, y in ((-1.5, -.9), (-.3, .7), (.6, -.6), (1.4, .9), (2.3, -.8))] + afloat(4.4, 0, 1.2, 20, 211)


def lift_shaft():
    """A glass lift without its building. The cabin hangs between two floors and somebody left the light on."""
    M, S, rnd = metals(), office_stock(), random.Random(37); W = 2.3; H = 9.6; st = painted("shaft", "#59605f", rust=.45); F, R = Face("front", W, W), Face("right", W, W); lit, wall, shut = kit.paint("cabin_light", rgb("#ffe2ae"), glow=1), kit.paint("cabin_wall", rgb("#a58a62"), vary=.15), painted("lift_door", "#8f9694", rust=.2); wall_lit = kit.paint("cabin_glow", rgb("#c99a5c"), glow=.42)
    out = [kit.box((.16, .16, H + 1), (x * (W / 2 - .08), y * (W / 2 - .08), -1), mat=st) for x in (-1, 1) for y in (-1, 1)] + [kit.box((W - .33, .10, H + .8), (0, W / 2 - .07, -1), mat=M["concrete"])]
    for z in (.42, 2.7, 3.35, 6.2, 6.85, H - .16): out += [F.box(W - .05, .12, .14, 0, -.08, z, st, .006), R.box(W - .06, .12, .132, 0, -.08, z + .004, st, .006), kit.box((.12, W - .05, .136), (-W / 2 + .08, 0, z + .002), mat=st)]
    for f in (F, R):
        for lo, hh in ((.56, 2.14), (2.84, .51), (3.49, 2.71), (6.34, .51), (6.99, H - 7.15)):
            for u in (-.54, .54):
                k = rnd.random(); k = k if lo != 3.49 else .1 if (f is F) == (u < 0) else 1  # the cabin shall be seen
                if k < .26 and hh > 1: out.append(f.plate([(-.5, 0), (.5, 0), (.5, .35), (.18, .22), (-.12, .62), (-.32, .5), (-.5, 1.1)] if u < 0 else [(-.5, 0), (.5, 0), (.5, .9), (.3, .5), (0, .28), (-.5, .42)], u, -.05, lo, M["glass_b"]))
                elif k < .9: out.append(f.box(1.02, .016, hh, u, -.05, lo, M[rnd.choice(["glass_a", "glass_b"])], 0))
        out += [f.box(.05, .08, H - .6, 0, -.045, .5, st, .004)]
    c = 3.98; inn = W / 2 - .30  # the cabin
    out += [kit.box((2 * inn, 2 * inn, .10), (0, 0, c), mat=M["dark"]), kit.box((2 * inn, 2 * inn, .02), (0, 0, c + .101), mat=M["carpet"]), kit.box((.05, 2 * inn, 2.2), (-inn, 0, c + .1), mat=wall_lit), kit.box((2 * inn, .05, 2.2), (0, inn, c + .1), mat=wall_lit), kit.box((2 * inn + .06, 2 * inn + .06, .14), (0, 0, c + 2.3), mat=M["alu"]), kit.box((1.2, 1.2, .02), (0, 0, c + 2.278), mat=lit)]
    out += [kit.box((.05, .035, 2.2), (inn, -inn, c + .1), mat=M["alu"]), kit.pipe([(-inn + .07, -inn + .1, c + 1.0), (-inn + .07, inn - .1, c + 1.0)], .022, M["alu"], False), kit.pipe([(-inn + .1, inn - .07, c + 1.0), (inn - .1, inn - .07, c + 1.0)], .022, M["alu"], False), kit.box((.02, .22, .5), (-inn + .035, -.30, c + 1.15), mat=M["alu"])] + [kit.cyl(.02, .01, (-inn + .046, -.34 + .08 * (i % 2), c + 1.24 + .085 * (i // 2)), (0, 90, 0), mat=lit if i == 5 else M["dark"]) for i in range(8)]
    out += [kit.box((.035, .34, 2.12), (inn + .02, inn - .19, c + .12), mat=shut), kit.box((.035, .30, 2.12), (inn + .02, -inn + .17, c + .12), (0, 0, 4), mat=shut)]
    out += [lay(S["furniture"][1], (-.25, .30, c + .12), yaw=-.8, tint=(.8,) * 3), kit.box((.42, .13, .32), (.42, -.45, c + .12), (0, 0, 24), .02, kit.paint("case", rgb("#5a3c28"), vary=.2)), kit.pipe([(.36, -.475, c + .44), (.37, -.47, c + .49), (.47, -.43, c + .49), (.48, -.42, c + .44)], .010, M["dark"])] + [lay(rnd.choice(S["sheets"]), (rnd.uniform(-.6, .6), rnd.uniform(-.6, .6), c + .125), yaw=rnd.uniform(0, 6), tint=(.9,) * 3) for _ in range(7)]
    out += [kit.pipe([(x, y, c + 2.4), (x, y, H + .2)], .014, M["cable"], False) for x, y in ((-.1, -.05), (.05, -.05), (-.1, .1), (.05, .1))] + [kit.pipe([(-.55, .75, c), (-.5, .7, 2.6), (-.3, .72, 1.7), (-.45, .75, 2.9), (-.8, .8, 3.6)], .016, M["cable"]), kit.box((.5, .22, 1.3), (.30, .92, 7.2), mat=M["rust"])] + [kit.pipe([(x, .98, -.8), (x, .98, H)], .022, M["alu"], False) for x in (-.02, .62)]
    out += [kit.box((W + .16, W + .16, .20), (0, 0, H), mat=M["slab"]), kit.box((1.3, .9, .5), (-.2, .2, H + .20), mat=M["steel"]), kit.lathe([(.10, -.07), (.36, -.07), (.40, -.05), (.36, 0), (.40, .05), (.36, .07), (.10, .07)], (-.1, -.42, H + .62), (90, 0, 0), mat=M["rust"]), kit.pipe([(.75, .75, H + .2), (.75, .75, H + 1.5)], .02, M["dark"], False), kit.ball(.05, (.75, .75, H + 1.53), mat=kit.paint("mast_red", rgb("#ff3a2a"), glow=1))]
    for z, deep, seed in ((3.32, 1.7, 1), (6.82, 1.25, 2)):
        q = random.Random(seed); edge = [(-W / 2 - deep * q.uniform(.6, 1), y) for y in np.arange(-W / 2 + .1, W / 2 + deep * .6, .45)] + [(x, W / 2 + deep * q.uniform(.6, 1)) for x in np.arange(-W / 2 - deep * .5, W / 2 + .1, .45)]
        out += [kit.prism([(-W / 2, -W / 2 + .1), *edge, (W / 2, W / 2), (-W / 2, W / 2)], .26, (0, 0, z - .28), mat=M["slab"], bevel=.01)] + [kit.pipe([(x + .15, y, z - .15), (x - .2, y + .1, z - .12), (x - .45, y + q.uniform(-.2, .3), z - q.uniform(.1, .5))], .011, M["rust"]) for x, y in edge[:5]] + [lay(q.choice([S["chunk"], S["tile"], *S["loose"]]), (-W / 2 - q.uniform(.1, .8) * deep, q.uniform(-.8, 1.2), z), yaw=q.uniform(0, 6), k=q.uniform(.4, .9), tint=(q.uniform(.6, .95),) * 3) for _ in range(9)]
    return out + afloat(.5, -1.7, 1.1, 18, 213)


def turnstiles():
    """The gates of a lobby: one still says yes."""
    M = metals(); body, cap = painted("gate_steel", "#8c9391", rust=.25), M["stone"]; no, yes = kit.paint("gate_no", rgb("#ff3a2a"), glow=1), kit.paint("gate_yes", rgb("#58ff9a"), glow=1); out = []; f = Face("right", 1.1, 3.4)
    for i, y in enumerate((-1.5, -.5, .5, 1.5)):
        tip = (0, 0, -7, 0)[i]; out += [kit.box((1.10, .24, .95), (0, y, 0), (tip, 0, 0), .03, body), kit.box((1.16, .30, .06), (0, y - .016 * tip, .95), (tip, 0, 0), .015, cap), f.box(.13, .012, .13, y - .012 * tip, .004, .72, M["black"], .004, 0)]
        dot = yes if i == 1 else no if i in (0, 3) else M["dark"]; g = lambda pts: [kit.pipe([f.at(y + a - .012 * tip, .014, .785 + b) for a, b in pts], .009, dot, False)]
        out += g([(-.035, 0), (.035, 0)]) + g([(.0, .032), (.035, 0), (0, -.032)]) if i == 1 else g([(-.03, -.03), (.03, .03)]) + g([(-.03, .03), (.03, -.03)])
        if i < 3: hub = (.10, y + .16, .74); out += [kit.cyl(.05, .07, (.10, y + .11, .74), (-90, 0, 0), mat=M["dark"])] + [kit.pipe([hub, (.10 + .42 * math.sin(a), y + .50, .74 + .42 * math.cos(a))], .017, M["alu"], False) for a in ((2.1, 4.2, 0), (2.6, 4.7, .5), (2.1, 4.2))[i]]
    return out + [lay(office_stock()["sheets"][k], (x, y, 1.02), yaw=k, tint=(.9,) * 3) for k, (x, y) in enumerate(((.1, -1.5), (-.2, 1.5)))]


def umbrella(at, tilt, turn, color):
    """An open umbrella that drifts on its canopy, handle up."""
    M = metals(); cloth = kit.paint("umbrella", rgb(color), vary=.2); kit.weather(cloth, space="world", grime=.3, dust=.2); soak(cloth, -.30, .3, .25); n = 8
    def skin(u, v): a = u * 2 * math.pi; r = .52 * v * (1 - .07 * (1 - abs(math.cos(a * n / 2))) * v); return r * math.cos(a), r * math.sin(a), .20 * v ** 2 + .015 * kit.noise3(3 * v, a, 2)
    parts = [kit.grid(skin, 64, 8, .004, cloth, 30)] + [kit.pipe([(0, 0, .02), (.26 * math.cos(a), .26 * math.sin(a), .068), (.51 * math.cos(a), .51 * math.sin(a), .20)], .005, M["alu"]) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)] + [kit.pipe([(0, 0, -.06), (0, 0, .70)], .008, M["alu"], False), kit.pipe([(0, 0, .70), (0, 0, .78), (.03, 0, .82), (.07, 0, .80), (.08, 0, .76)], .014, M["wood"])]; m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X")
    for o in parts: o.matrix_world = m @ o.matrix_world
    return parts


def briefcase(at, turn, tip, color, wide=False):
    """`wide` shows it open, with what was in it."""
    M = metals(); hide = kit.paint("hide", rgb(color), vary=.25); kit.weather(hide, space="world", grime=.4, wear=.5); soak(hide, -.24, .4, .3); w, d, h = .44, .32, .055; brass = kit.paint("brass", rgb("#9a7c3e"), vary=.1)
    parts = [kit.box((w, d, h), (0, 0, 0), bevel=.014, mat=hide), kit.pipe([(-.07, -d / 2, .03), (-.06, -d / 2 - .045, .03), (.06, -d / 2 - .045, .03), (.07, -d / 2, .03)], .010, M["dark"])] + [kit.box((.045, .008, .03), (s * .13, -d / 2 - .003, .03), bevel=.002, mat=brass) for s in (-1, 1)]
    if wide: parts += [kit.box((w, .055, d), (0, d / 2 + .06, .03), (-14, 0, 0), .014, hide), kit.box((w - .04, d - .04, .006), (0, 0, h - .002), bevel=0, mat=M["black"])] + [lay(office_stock()["sheets"][k % 3], (x, y, h + .006 * k), yaw=a, k=.85, tint=(.95,) * 3) for k, (x, y, a) in enumerate(((-.08, 0, .2), (.07, .02, -.15), (.0, -.03, .5)))]
    else: parts += [kit.box((w + .004, d + .004, .008), (0, 0, h), bevel=.002, mat=M["dark"]), kit.box((w, d, .045), (0, 0, h + .008), bevel=.014, mat=hide)]
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tip), 4, "X")
    for o in parts: o.matrix_world = m @ o.matrix_world
    return parts


def commuters(k):
    """What the last ones on their way to work let go of."""
    if k == 1: return umbrella((.1, .1, -.05), 24, 40, "#2f3238") + umbrella((-1.0, -.45, -.04), -30, 190, "#6a3431") + afloat(.2, -.2, 1.1, 12, 221)
    return briefcase((.05, .0, .0), 24, 6, "#5b3d29", True) + briefcase((.75, -.45, -.03), 110, 8, "#2e3033") + briefcase((-.70, .35, -.05), -35, -14, "#6b5a3c") + afloat(0, -.1, 1.2, 22, 222)


def second_bus(along_y=False):
    """Two more buses of the line. Along x the nose lies under water and a hatch is open; along y the tail does, and a tarpaulin covers the roof."""
    M, S, rnd = metals(), office_stock(), random.Random(43 if along_y else 41); L, W = 11.2, 2.5
    def coat(n, c, **k): m = kit.paint(n, rgb(c), vary=.15); kit.weather(m, space="world", **{**dict(grime=.55, streaks=.55, moss=.20, rust=.42, wear=.6), **k}); soak(m, .24, .85); return m
    skin, band, seat, dk = coat("bus2_skin", "#8f8c7e" if along_y else "#9a9789"), coat("bus2_band", "#6d4230" if along_y else "#74502c"), coat("bus2_seat", "#4f463c", rust=0), M["dark"]; F, R = Face("front", L, W), Face("right", L, W)
    prof = [(-1.25, 1.34), (-1.25, 1.52), (-1.21, 1.68), (-1.08, 1.80), (-.70, 1.88), (0, 1.90), (.70, 1.88), (1.08, 1.80), (1.21, 1.68), (1.25, 1.52), (1.25, 1.34)]
    def shell(u, v):
        k = v * (len(prof) - 1); a = min(int(k), len(prof) - 2); y, z = (prof[a][q] + (prof[a + 1][q] - prof[a][q]) * (k - a) for q in (0, 1)); x = (u - .5) * L; end = max(0, abs(x) - L / 2 + .35) / .35; return x, y * (1 - .06 * end ** 2), z - .16 * end ** 2 * max(0, (z - 1.4) / .5) + .014 * kit.noise3(x * .8, y * 2, 9)
    hatches = ((1.5, True), (-3.7, False)) if not along_y else ((-1.3, False),)
    out = [cut(kit.grid(shell, 90, 40, .03, skin, 40), lambda c: any(gone and abs(c.x - x) < .36 and abs(c.y) < .36 for x, gone in hatches))]
    for x, gone in hatches:
        out += [kit.box((.10, .92, .09), (x + s_ * .41, 0, 1.86), bevel=.01, mat=dk) for s_ in (-1, 1)] + [kit.box((.72, .10, .088), (x, s_ * .41, 1.858), bevel=.01, mat=dk) for s_ in (-1, 1)]; lid = [kit.box((.84, .84, .05), (.42, 0, 0), bevel=.02, mat=skin), kit.box((.66, .66, .02), (.42, 0, -.021), bevel=.005, mat=M["alu"]), kit.pipe([(.60, -.12, -.03), (.60, -.12, -.08), (.60, .12, -.08), (.60, .12, -.03)], .012, M["rust"], False)]; m = Matrix.Translation((x - .42, 0, 1.955)) @ Matrix.Rotation(math.radians(-112 if gone else 0), 4, "Y")
        for o in lid: o.matrix_world = m @ o.matrix_world
        out += lid
    out += [kit.pipe([(x, y * 1.004, z + .010) for y, z in prof], .013, skin) for x in np.arange(-4.95, 5.1, 1.24)] + [kit.box((L - .1, .05, 2.4), (0, W / 2 - .03, -1.25), mat=skin), kit.box((.05, W - .1, 2.75), (-L / 2 + .03, 0, -1.25), mat=skin), kit.box((L - .2, W - .14, .03), (0, 0, -.32), bevel=0, mat=dk)]
    out += [F.box(L - .04, .05, 1.37, 0, -.02, -1.25, skin, .01), F.box(L - .04, .07, .24, 0, -.02, .12, band, .01), F.box(L - .04, .09, .03, 0, -.02, .37, dk, .005)] + [F.box(.012, .012, .95, x, .006, -.86, dk, 0) for x in (-4.7, -1.9, -.4, 1.1, 2.4)]
    for x in (-3.3, 4.55): out += [kit.cyl(.60, .02, (x, -W / 2 - .006, -.72), (90, 0, 0), mat=M["black"]), kit.cyl(.48, .07, (x, -W / 2 - .02, -.80), (90, 0, 0), bevel=.03, mat=dk), kit.cyl(.23, .09, (x, -W / 2 - .02, -.80), (90, 0, 0), bevel=.02, mat=M["rust"])]
    posts = [-5.45, -4.2, -2.85, -1.5, -.15, 1.2, 2.55, 3.75, 5.35]; out += [kit.box((.10, .06, 1.02), (x, s_ * (W / 2 - .03), .36), mat=skin if i % 8 else dk) for i, x in enumerate(posts) for s_ in (-1, 1)]
    for a, b in zip(posts, posts[1:]):
        if a != 2.55: out += pane(F, b - a - .10, .94, (a + b) / 2, .40, rnd, M, .50, 0, ["glass_a", "glass_c", "glass_b", "glass_d"], -.02) + [F.box(b - a - .1, .03, .03, (a + b) / 2, -.01, 1.08, dk, .003)]
    out += [F.box(.56, .03, 2.0, u, .012, -.68, dk, .02) for u in (2.86, 3.45)] + [F.box(.42, .03, .80, u, .022, z, M["glass_c"], 0) for u in (2.86, 3.45) for z in (-.55, .40)]
    out += [R.box(W - .06, .06, 1.40, 0, -.03, -1.25, skin, .03), R.box(W - .06, .08, .20, 0, -.03, .13, band, .02), R.box(W - .04, .07, .36, 0, -.05, 1.34, dk, .03), R.box(.07, .07, 1.0, 0, -.03, .34, dk), R.box(W - .1, .05, .04, 0, -.02, .34, dk), R.box(W + .02, .16, .22, 0, .05, -.80, dk, .04), R.box(.50, .02, .13, 0, .015, -.42, M["alu"], .004)] + [R.box(.09, .08, 1.02, s_ * (W / 2 - .06), -.04, .34, skin) for s_ in (-1, 1)]
    out += [kit.cyl(.15 - .035 * k, .02 + .012 * k, tuple(R.at(s_ * .88, -.002, -.20)), (0, 90, 0), mat=m_) for s_ in (-1, 1) for k, m_ in enumerate((dk, M["alu"], M["glass_d"]))]
    out += [R.box(W / 2 - .16, .02, .96, -W / 4 + .02, -.04, .37, M["glass_c"], 0), R.box(W / 2 - .14, .03, .78, W / 4 - .02, -.005, .40, M["ply"], .004, 2) if along_y else R.plate([(0, 0), (.95, 0), (.62, .30), (.40, .22), (.16, .66), (0, .92)], .08, -.04, .37, M["glass_b"])]
    out += [F.box(.62, .05, .34, 4.55, 0, .96, dk, .01)] + [kit.pipe([(5.5, s_ * 1.2, 1.35), (5.95, s_ * 1.42, 1.42), (6.0, s_ * 1.45, 1.15)], .025, dk) for s_ in ((1,) if along_y else (-1, 1))] + [kit.box((.07, .2, .42), (6.0, s_ * 1.45, .75), (0, 0, 12 * s_), mat=dk) for s_ in ((1,) if along_y else (-1, 1))]
    for x in np.arange(-4.9, 4.6, .82):
        for y in (-.72, .72): out += [kit.box((.10, .86, .72), (x, y, -.28), (0, -9 + rnd.gauss(0, 4), 0), .03, seat), kit.box((.42, .86, .10), (x + .22, y, -.02), (0, rnd.gauss(0, 3), 0), .03, seat)]
    number = [o for o in letters("2260" if along_y else "2214", 1.0, random.Random(5), coat("bus2_number", "#33383a", rust=.1, moss=.1, wear=.8), depth=.05, lost=0)]; middle = -3.4 if along_y else -1.1
    if along_y:
        blue = coat("bus2_tarp", "#3d5667", rust=0, grime=.7, moss=.20, wear=.45); half = [(0, 1.90), (.70, 1.88), (1.08, 1.80), (1.21, 1.68), (1.27, 1.52), (1.29, .62)]; far = [0.0]
        for p, q in zip(half, half[1:]): far.append(far[-1] + math.dist(p, q))
        def over(x, s_, lift=.035):
            k = min(abs(s_), far[-1]); i = max(j for j in range(len(half) - 1) if far[j] <= k + 1e-9); t = (k - far[i]) / (far[i + 1] - far[i]); y, z = (half[i][q] + (half[i + 1][q] - half[i][q]) * t for q in (0, 1)); hang = max(0, k - 1.15); lump = sum(h * math.exp(-((x - a) ** 2 / .22 + (s_ - b) ** 2 / .16)) for a, b, h in ((1.0, -.25, .34), (2.5, .30, .46), (3.6, -.35, .26)))
            fold = .030 * kit.noise3(x * 2.4, s_ * 2.0, 4) + .075 * hang * math.sin(x * 9 + 3 * kit.noise3(x, 0, 2)); return x + .05 * kit.noise3(s_ * 2, x, 7), math.copysign(y + lift + max(0, fold) * min(1, hang * 3), s_), z + lift + lump * max(0, 1 - hang * 3) + fold * (1 - min(1, hang * 3))
        S_ = far[-1]; out += [kit.grid(lambda u, v: over(.15 + 4.6 * u, (v - .5) * 2 * S_ * (1 - .16 * abs(kit.noise3(u * 7, 3 if v > .5 else 8, 0)))), 90, 70, .006, blue, 50)] + [kit.pipe([over(x, s_, .062) for s_ in np.linspace(-S_, S_, 34)], .016, M["rope"]) for x in (.62, 1.75, 3.05, 4.3)]
        out += [kit.lathe([(.21 + .10 * math.cos(a), .10 + .09 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14)], (x, y, over(x, y)[2] + .01), (rnd.gauss(0, 5), rnd.gauss(0, 5), 0), mat=dk) for x, y in ((1.8, -.55), (3.1, .62))] + [lay(S["furniture"][1], (-1.95, -.35, 1.93), yaw=2.5, tint=(.8,) * 3), kit.cyl(.16, .34, (-2.0, .55, 1.90), mat=M["rust"])]
    tilt, down, roll = (-10, -.28, -2.5) if along_y else (16, -.55, 3.5); lean = Matrix.Translation((0, 0, down)) @ Matrix.Rotation(math.radians(roll), 4, "X") @ Matrix.Rotation(math.radians(tilt), 4, "Y")
    for o in out: o.matrix_world = lean @ o.matrix_world
    out += [kit.box((10.8 if along_y else 10.0, W - .18, .02), (0 if along_y else -.45, 0, .004), bevel=0, mat=M["indoors"])] + afloat(1.5, -1.9, 1.6, 18, 31 + along_y) + (afloat(-5.0, .4, 1.3, 12, 35) if along_y else afloat(5.6, .2, 1.2, 18, 34))
    swap = Matrix(((0, -1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    if along_y:
        for o in out: o.matrix_world = swap @ o.matrix_world
        lean = swap @ lean @ swap
    for o in number: o.matrix_world = lean @ Matrix.Translation((.36, -middle + o["x"], 1.895) if along_y else (middle + o["x"], -.36, 1.895)) @ Matrix.Rotation(math.radians(90 if along_y else 0), 4, "Z")
    return out + number


def edge_paint(name, color, level=.12, **dirt): m = painted(name, color, **{**dict(grime=.5, streaks=.4, moss=.25), **dirt}); soak(m, level, .85); return m


def edge_wall():
    m = kit.texture("concrete_wall_008", scale=.35, tint=(.72, .72, .68)); kit.weather(m, space="world", grime=.45, streaks=.35, moss=.22); age(m, None); soak(m, .12, .85); return m


def roof_edge(f, broken=False):
    """Four metres of the edge of a drowned house: the parapet, and under it the last hand of the windows, with light left in some."""
    M, S, rnd = metals(), office_stock(), random.Random(53 if broken else 51); wall, cope, frame = edge_wall(), edge_paint("coping", "#8b9190", rust=.25), edge_paint("edge_frame", "#4c5253"); bay = 3.04 / 3; at = (-bay - .30, 0, bay + .30)
    light = lambda n, c: (lambda m: (soak(m, -.2, .2, .1), m)[1])(kit.paint(n, rgb(c), glow=.85)); lit = (None, light("edge_green", "#a8f0cc"), None) if broken else (light("edge_warm", "#ffd394"), None, light("edge_dim", "#a98a58"))
    out = [f.box(.18, .26, 1.1, s_ * 1.91, .13, -.86, wall, .008) for s_ in (-1, 1)] + [f.box(.30, .27, 1.1, s_ * (bay / 2 + .15), .135, -.86, wall, .012) for s_ in (-1, 1)]
    if broken: out += [f.plate([(-2, 0), (2, 0), (2, .30), (1.32, .30), (1.20, .22), (1.02, .24), (.88, .10), (.60, .07), (.42, .12), (.18, .05), (-.02, .13), (-.14, .27), (-.30, .30), (-2, .30)], 0, 0, .24, wall, .26)] + [kit.pipe([f.at(u, .13, .32), f.at(u + a, .13 + b, .56), f.at(u + 2.2 * a, .13 + 2 * b, .66 + c)], .010, M["rust"]) for u, a, b, c in ((.10, -.05, .04, .08), (.34, .03, .06, -.02), (.62, .08, .03, .10), (.90, .05, .09, -.10), (1.10, -.04, .02, .06))]
    else: out += [f.box(4.0, .26, .30, 0, .13, .24, wall, .008)]
    for a, b in (((-2.0, -.72), (-.70, -.34), (1.36, 2.0)) if broken else ((-2.0, -.68), (-.66, .64), (.66, 2.0))): out.append(f.box(b - a, .37, .05, (a + b) / 2, .13, .54, cope, .010, rnd.gauss(0, 1.2)))
    if broken: out += [f.box(.95, .37, .05, .72, -.52, .03, cope, .010, 14)] + [lay(S["chunk"], f.at(u, o, 0), yaw=u * 7, k=k, tint=(.85,) * 3) for u, o, k in ((.2, -.30, .8), (.55, -.24, .5), (1.05, -.42, .9), (1.3, -.2, .45), (-.1, -.55, .5))]
    for u, l in zip(at, lit):
        out += [f.box(bay + .02, .02, 1.0, u, .06, -.76, l or M["black"], 0)] + ([] if l else [f.box(bay, .016, 1.0, u, .10, -.76, M["glass_c"], 0)]) + [f.box(.045, .06, 1.0, u + s_, .115, -.76, frame, .004) for s_ in (-bay / 2 + .02, 0, bay / 2 - .02)] + [f.box(bay, .058, .045, u, .115, .195, frame, .004)]
        if l: out += [f.box(bay - .06, .010, .012, u, .085, .17 - .052 * i, M["blind"], 0, 25) for i in range(9 if u < 0 else 4)]
    if broken: out += [kit.cable(tuple(f.at(-1.5, .05, .60)), tuple(f.at(-1.25, .42, -.05)), -.06, .014, M["cable"])]
    else: out += [kit.pipe([f.at(.655, .22, .36), f.at(.655, .34, .36), f.at(.655, .38, .30)], .035, M["rust"]), lay(S["loose"][0], f.at(-1.2, .13, .592), yaw=.8, tint=(.85,) * 3)]
    return out + afloat(*f.at(.4 if broken else -.6, .75, 0).xy, .6, 7, 61 + broken)


def roof_corner():
    """The post where an edge along x meets one along y."""
    return [kit.box((.31, .31, 1.42), (.155, -.155, -.86), bevel=.012, mat=edge_wall()), kit.box((.42, .42, .055), (.135, -.135, .56), bevel=.012, mat=edge_paint("coping", "#8b9190", rust=.25))]


SMALL = {
    "bus_sunk": bus, "bus_sunk_y": lambda: bus(True), "car_sunk_1": lambda: car(1), "car_sunk_2": lambda: car(2), "car_sunk_3": lambda: car(3),
    "boardwalk_1": lambda: walk(4, 3, 1), "boardwalk_2": lambda: walk(4, 3, 2), "boardwalk_3": lambda: walk(4, 3, 3, (-.6, .7)), "boardwalk_4": lambda: walk(4, 3, 4, (.4, 1.3)), "boardwalk_5": junction, "boardwalk_6": doors_walk,
    "kiosk": kiosk, "subway_entrance": underpass, "street_lamp_wet_1": lambda: lamp_post(True), "street_lamp_wet_2": lambda: lamp_post(False), "traffic_light_wet": signals, "pump_unit": pump,
    "pipe_run_1": lambda: pipes(1), "pipe_run_2": lambda: turned(pipes(2)), "pipe_run_3": lambda: pipes(3), "pipe_run_4": lambda: pipes(4), "pipe_run_5": lambda: flipped(pipes(3)), "boat_1": rowboat, "boat_2": lantern_boat, "raft": raft, "statue": statue, "fountain": fountain,
    "sign_neon_1": lambda: sign(1), "sign_neon_2": lambda: sign(2), "sign_neon_3": lambda: sign(3), "algae_1": lambda: algae(1), "algae_2": lambda: algae(2), "algae_3": lambda: algae(3), "cable_fallen_1": lambda: cables(1), "cable_fallen_2": lambda: cables(2),
    **{f"lowwater_glow_{k + 1}": (lambda k=k: under_light(k)) for k in range(3)}, **{f"lowwater_flotsam_{k}": (lambda k=k: flotsam(k)) for k in range(1, 5)},
    "lowwater_desk_1": lambda: desk(1), "lowwater_desk_2": lambda: desk(2), "lowwater_planter_1": lambda: planter(1), "lowwater_planter_2": lambda: planter(2), "lowwater_planter_3": lambda: planter(3), "lowwater_vent": vent, "lowwater_bollards": bollards,
}


FRONT, RIGHT = Face("front", 0, 0), Face("right", 0, 0)
SIGNS = {
    "sign_neon_4": lambda: tall_hotel(FRONT), "sign_neon_5": lambda: low_noodles(FRONT), "sign_neon_6": lambda: round_dental(RIGHT), "sign_neon_7": lambda: small_open(FRONT), "sign_neon_8": lambda: drowned_bank(FRONT), "sign_neon_8_y": lambda: drowned_bank(RIGHT),
    "sign_life": lambda: life(FRONT), "sign_life_y": lambda: life(RIGHT), "bucket_1": lambda: bucket(1), "bucket_2": lambda: bucket(2),
}


MARKS = {"escalator": escalator, "lift_shaft": lift_shaft, "turnstiles": turnstiles, "lowwater_flotsam_5": lambda: commuters(1), "lowwater_flotsam_6": lambda: commuters(2),
         "bus_sunk_2": second_bus, "bus_sunk_2_y": lambda: second_bus(True), "roof_edge_x": lambda: roof_edge(Face("front", 4, 0)), "roof_edge_x_2": lambda: roof_edge(Face("front", 4, 0), True), "roof_edge_y": lambda: roof_edge(Face("right", 0, 4)), "roof_edge_y_2": lambda: roof_edge(Face("right", 0, 4), True), "roof_corner": roof_corner}


def small(*only): draw("lowwater", SMALL, only, lambda id, make: (drown(make(), .38 if id.startswith(("car", "boat", "raft", "pump", "pipe")) else .55), 0))
def signs(*only): draw("lowwater_signs", SIGNS, only, lambda id, make: (make() if id.startswith("bucket") else drown(make(), .30 if id.startswith("sign_life") or "_8" in id else .55), 0))


def marks(*only): draw("lowwater_marks", MARKS, only, lambda id, make: (drown(make(), .30 if id.startswith("turn") else .12 if id.startswith("roof") else .55), 0))


def pairs(names, table, only):
    """Buildings are large: two to a sheet."""
    for i, name in enumerate(names[:1] if only else names): draw(name, table if only else dict(list(table.items())[2 * i:2 * i + 2]), only, lambda id, make: (make(), 0))


def towers(*only): pairs(("lowwater_towers", "lowwater_blocks"), TOWERS, only)
def fronts(*only): pairs(("lowwater_fronts", "lowwater_fronts_2"), FRONTS, only)


if __name__ == "__main__":
    jobs = {"small": small, "signs": signs, "marks": marks, "towers": towers, "fronts": fronts}; kit.reset(samples=int(os.environ.get("SAMPLES", 24)), ao=(.8, .85)); cinder.many()
    for job, _, only in [a.partition(":") for a in kit.args() or jobs]: jobs[job](*[x for x in only.split(",") if x])

"""The table on which maps are laid out. `maps/README.md` explains it."""
import argparse, base64, contextlib, json, math, runpy, sys, zlib
from collections import deque
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "maps"))
import look

WAYS = json.loads((ROOT / "maps/ways.json").read_text())
MARKS, ROADS = ("patch_", "tar_", "lane_", "crosswalk", "parking"), ("asphalt", "concrete", "tiles", "epoxy")  # marks lie on roads only, whatever was painted over them later
MATERIALS = 16  # that one ground may have in the renderer
SETS = ("bedrolls_", "boat_", "cinder_sofa", "cinder_tvs", "clinic_bed", "cooking_", "container_home_", "eviction_", "garden_set", "halfway_cart", "halfway_laundry", "halfway_planters", "halfway_table", "lowwater_desk", "lowwater_planter", "pod_", "relay_spool", "suitcases", "tarp_market", "water_queue_")  # whoever sees one twice knows it again
FINE, GRID = 2, 4  # squares per metre: of walking ground, of the overlap test
GUESS = [  # Footprint and height until the registry has the prop: along x, along y, tall.
    ("house_ruin", 9, 8, 3.2), ("deck_pillar", 2.4, 2.4, 7), ("deck_edge", 10, 1, 7), ("generator_hall", 10, 7, 4.5), ("radio_shack", 4, 3.5, 3), ("clinic_tent", 7, 5, 3), ("container_home", 6.1, 2.6, 5.2),
    ("container_stack", 6.1, 2.5, 5.2), ("container", 6.1, 2.5, 2.6), ("stall", 3, 2, 2.4), ("gate_halfway", 1.5, 9, 4), ("bus", 11, 2.6, 3), ("truck", 8, 2.6, 3.2), ("trailer", 9, 2.6, 3), ("van", 5.6, 2.1, 2.4),
    ("car", 4.4, 1.9, 1.4), ("garage", 6, 5, 2.8), ("shed", 3, 2.6, 2.4), ("greenhouse", 8, 4, 2.6), ("gas_station", 12, 9, 4.5), ("silo", 4, 4, 9), ("water_tower", 4, 4, 11), ("pylon", 3, 3, 18), ("billboard", 6, 0.6, 5),
    ("guardrail", 4, 0.3, 0.8), ("jersey", 2.5, 0.6, 0.9), ("fence", 4, 0.2, 1.6), ("ramp_wall", 6, 1, 3), ("heap_wall", 14, 4.5, 5), ("heap", 6, 5, 3), ("office_wall", 14, 3, 12), ("office", 12, 12, 14), ("rack", 6, 1.4, 8),
    ("wall_panel", 6, 0.4, 5), ("hull_house", 8, 5, 5), ("hull", 25, 7, 8), ("crane", 14, 8, 16), ("pier", 6, 3, 0.4), ("choir_wall", 6, 1, 6), ("glass_wall", 8, 3, 5), ("relay_house", 7, 6, 4), ("dish_great", 10, 10, 6),
    ("salt_ridge", 10, 3, 2), ("server_rack", 4, 1.2, 2.4), ("wall_stone", 5, 0.8, 1.6), ("tree", 0.6, 0.6, 5), ("glass_tree", 0.8, 0.8, 6), ("boulder", 1.8, 1.6, 1.4), ("log", 2.6, 0.6, 0.6), ("hay", 1.6, 1.3, 1.3), ("barricade", 3, 1, 1.4), ("bench", 1.8, 0.6, 0.8)]
BARE = ("grass", "weeds", "bush", "reeds", "bones", "mushrooms", "roots", "paper", "lamp_string", "light_shaft", "algae", "cable", "fire_seam", "landing", "floor_arrow", "frost")
LETTERS = (  # Words that a mirrored picture would turn round. Those of the containers and hulls read the same both ways.
    "sign_", "road_sign_", "gate_halfway", "billboard_", "depot_locker", "trailer", "bus_", "kiosk", "office_1", "office_2", "office_3", "office_4", "stall_", "exchange_counter", "generator_hall",
    "deck_pillar_2", "water_tank", "water_tower", "clinic_tent", "phone_booth", "subway_entrance", "barricade_2", "street_lamp_3", "jersey_barrier_2", "front_door", "fulfilment_inbound_door", "loading_door",
    "yard_sign_", "fence_papers", "chairs_waiting", "water_queue", "graves_", "sprayer", "halfway_food", "halfway_shoes", "halfway_cups", "notice_board")
def words(id): return id.startswith(LETTERS) or id == "halfway_planters"


def content():
    """Every list under `content/`, by the name of the list."""
    out = {}
    for p in sorted((ROOT / "content").rglob("*.json")):
        try: d = json.loads(p.read_text())
        except ValueError as e: print(f"warning: {p.name} cannot be read now: {e}"); continue
        for k, v in d.items() if isinstance(d, dict) else []:
            if isinstance(v, list): out.setdefault(k, {}).update({t["id"]: t for t in v if isinstance(t, dict) and "id" in t})
    return out


def half(v): return math.floor(v + 0.5)


class Map:
    """One map. `x` grows down-right on the screen and `y` down-left. Everything is in metres."""

    def __init__(self, id, base, seed=1, label=None):
        self.id, (self.w, self.h) = id, WAYS[id]["size"]
        self.rng, self.seed, self.calls = np.random.default_rng(seed), seed, 0
        self.known = content(); self.props_known = self.known.get("props", {})
        self.materials, self.cells = [base], np.zeros((self.h, self.w), np.uint8)
        self.solid_ground, self.slow_ground = [], []
        self.props, self.lamps, self.fx_, self.walls, self.spawns, self.nodes_, self.npcs, self.stations, self.notes = [], [], [], [], [], [], [], [], []
        self.places, self.safe_, self.music, self.ambience = [], [], id, [f"{id}_a", f"{id}_b"]
        self.full = np.zeros((self.h * GRID, self.w * GRID), bool)
        self.kept = np.zeros_like(self.full)
        self.frames, self.warned, self.unknown = [(0.0, 0.0, False)], set(), {}
        self.sky_ = dict(ambient="#2b3440", key="#6a7480", fog="#262b30", haze=0.3, grade=["#0c1016", "#6d6a62", "#e8dcc0"])
        names = {k: v["name"] for k, v in self.known.get("maps", {}).items()}
        self.portals = []
        for to, g in WAYS[id]["ways"].items():
            p = dict(to=to, area=g["area"], arrive=WAYS[to]["ways"][id]["arrive"], label=names.get(to, to))
            if "needs" in g: p["needs"] = g["needs"]
            self.portals.append(p)
            (x, y, w, h), (ax, ay) = g["area"], g["arrive"]
            self.keep(min(x, ax - 2), min(y, ay - 2), max(x + w, ax + 2), max(y + h, ay + 2))
        self.start = list(next(iter(WAYS[id]["ways"].values()))["arrive"])

    # ---- where: prefabs move the origin

    @contextlib.contextmanager
    def at(self, x, y, flip=False):
        """Inside `with m.at(x, y):` everything is measured from there. `flip` swaps x and y and mirrors the props."""
        X, Y = self._p(x, y); self.frames.append((X, Y, self.frames[-1][2] != flip))
        try: yield self
        finally: self.frames.pop()

    def _p(self, x, y): ox, oy, f = self.frames[-1]; return (ox + y, oy + x) if f else (ox + x, oy + y)
    def _r(self, x0, y0, x1, y1): (a, b), (c, d) = self._p(x0, y0), self._p(x1, y1); return min(a, c), min(b, d), max(a, c), max(b, d)

    def warn(self, text):
        if text not in self.warned: self.warned.add(text); print(f"  {self.id}: {text}")

    # ---- masks: arrays [y, x], one value per square metre, measured in the current frame

    def _xy(self, fine=1):
        y, x = (np.mgrid[0:self.h * fine, 0:self.w * fine] + 0.5) / fine; ox, oy, f = self.frames[-1]
        return (y - oy, x - ox) if f else (x - ox, y - oy)

    def noise(self, size=8, octaves=3):
        """Smooth noise from about -1 to 1 with features of `size` metres. Each call gives another."""
        self.calls += 1; r = np.random.default_rng((self.seed, self.calls)); out, amp, tot = 0.0, 1.0, 0.0
        for o in range(octaves):
            s = max(size / 2 ** o, 1.0); out = out + amp * look.smooth(r, self.w, self.h, s); tot += amp * amp; amp *= 0.5
        return out / math.sqrt(tot) * 1.6

    def near(self, points, closed=False, fine=1):
        """How far each square is from a polyline."""
        X, Y = self._xy(fine); best = np.full(X.shape, 1e9)
        pts = list(points) + ([points[0]] if closed else [])
        for (ax, ay), (bx, by) in zip(pts, pts[1:] or pts):
            dx, dy = bx - ax, by - ay; t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
            best = np.minimum(best, np.hypot(X - ax - t * dx, Y - ay - t * dy))
        return best

    def inside(self, points):
        """Squares inside a polygon."""
        X, Y = self._xy(); hit = np.zeros(X.shape, bool)
        for (ax, ay), (bx, by) in zip(points, list(points[1:]) + [points[0]]):
            if ay != by: hit ^= ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / (by - ay) + ax)
        return hit

    def box(self, x0, y0, x1, y1): X, Y = self._xy(); return (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
    def of(self, *materials): return np.isin(self.cells, [self.materials.index(m) for m in materials if m in self.materials])

    # ---- ground

    def paint(self, material, mask, on=None):
        """Lays a material where the mask is true. `on` limits it to squares that now have one of these."""
        if material not in self.materials: self.materials.append(material)
        if on: mask = mask & self.of(*on)
        self.cells[mask] = self.materials.index(material)

    def rect(self, material, x0, y0, x1, y1, on=None): self.paint(material, self.box(x0, y0, x1, y1), on)
    def poly(self, material, points, rough=0.0, on=None):
        self.paint(material, self.inside(points) if not rough else (self.inside(points) & (self.near(points, True) > rough * (self.noise(5) + 0.6))) | (self.near(points, True) < rough * self.noise(5) * 0.8), on)
    def disc(self, material, x, y, r, rough=0.2, on=None): self.paint(material, self.near([(x, y)]) < r * (1 + rough * self.noise(max(r, 2))), on)
    def blobs(self, material, amount, size=8, on=None, area=None):
        """Patches that cover about `amount` (0 to 1) of the area."""
        n = self.noise(size); a = self.box(*area) if area else np.ones(n.shape, bool)
        self.paint(material, a & (n > np.quantile(n[a], 1 - amount)), on)

    def road(self, points, width, material="asphalt", broken=0.25, broken_material="asphalt_broken", edge=None, edge_width=1.5, rough=0.5, line="lane_yellow", every=None, gaps=0.35, free=0.6, patches=0.12):
        """A road along a polyline: shoulders, worn patches, painted lines on the straight parts, and a lane that stays free."""
        d, n = self.near(points), self.noise(6)
        if edge: self.paint(edge, d < width / 2 + edge_width * (1 + 0.6 * n))
        self.paint(material, d < width / 2 + rough * n * 0.8)
        if broken: k = self.noise(7) + np.clip(d / (width / 2), 0, 1) * 0.5; self.paint(broken_material, (d < width / 2 + rough * n) & (k > np.quantile(k[d < width / 2], 1 - broken)), on=[material])
        every = every or (4.0 if line == "lane_yellow" else 6.0); apart = np.random.default_rng((self.seed, self.calls, 7))
        if line or patches:
            for (ax, ay), (bx, by) in zip(points, points[1:]):
                L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L
                if min(abs(ux), abs(uy)) > 0.02: continue
                down = abs(uy) > 0.5
                for _ in range(int(L * patches)):
                    s, t = apart.uniform(2, L - 2), apart.uniform(-0.5, 0.5) * max(width - 2, 0); id = f"{'patch' if apart.random() < 0.55 else 'tar'}_{apart.integers(1, 4)}"
                    if id in self.props_known: self.put(id, ax + ux * s + (t if down else 0), ay + uy * s + (0 if down else t), mirror=int(down))
                for i in range(int((L - 4) // every) + 1 if line else 0):
                    if self.rng.random() > gaps: s = 2 + i * every; self.rng.integers(1, 3); self.put(f"{line}_{1 + down}", ax + ux * s, ay + uy * s)
        if free: self.free(points, width * free)

    # ---- ground that stays empty

    def _slice(self, x0, y0, x1, y1, pad=0.0):
        f = lambda v, top: min(max(half(v * GRID), 0), top)
        return slice(f(y0 - pad, self.h * GRID), f(y1 + pad, self.h * GRID)), slice(f(x0 - pad, self.w * GRID), f(x1 + pad, self.w * GRID))
    def keep(self, x0, y0, x1, y1): self.kept[self._slice(*self._r(x0, y0, x1, y1))] = True
    def free(self, points, width=3.0):
        """Nothing solid may be put within this lane."""
        self.kept |= self.near(points, fine=GRID) < width / 2

    # ---- things

    def shape(self, id):
        """Blocks and height of a prop, from the registry or guessed."""
        p = self.props_known.get(id)
        if p: return [tuple(b) for b in p.get("blocks", [])], p.get("tall", 0), p.get("flat", False)
        self.unknown[id] = self.unknown.get(id, 0) + 1
        if id.startswith(BARE): return [], 0, not id.startswith(("grass", "weeds", "bush", "reeds"))
        for k, w, h, t in GUESS:
            if id.startswith(k): return [(-w / 2, -h / 2, w / 2, h / 2)], t, False
        return [(-0.5, -0.5, 0.5, 0.5)], 1.0, False

    def size(self, id, mirror=0):
        """The rectangle around all blocks of a prop: x0, y0, x1, y1 from its foot."""
        b = self.shape(id)[0] or [(0, 0, 0, 0)]; x0, y0, x1, y1 = min(r[0] for r in b), min(r[1] for r in b), max(r[2] for r in b), max(r[3] for r in b)
        return (y0, x0, y1, x1) if mirror else (x0, y0, x1, y1)

    def fits(self, id, x, y, mirror=0, gap=0.0):
        X, Y = self._p(x, y); return self._fits(id, X, Y, mirror ^ int(self.frames[-1][2]), gap)
    def _fits(self, id, X, Y, m, gap=0.0):
        blocks, _, flat = self.shape(id)
        if not (0 <= X < self.w and 0 <= Y < self.h): return False
        if flat and not blocks: return True
        for b in blocks or [(-0.15, -0.15, 0.15, 0.15)]:
            if m: b = (b[1], b[0], b[3], b[2])
            s = self._slice(X + b[0], Y + b[1], X + b[2], Y + b[3], gap - 0.1)
            if self.full[s].any() or (blocks and self.kept[s].any()): return False
        return True

    def put(self, id, x, y, mirror=0, along=None, force=False, quiet=False, gap=0.0):
        """Places a prop by its foot and says whether it fitted. `along="x"` or `"y"` mirrors it so that its long side runs that way."""
        if along: x0, y0, x1, y1 = self.size(id); mirror = int((x1 - x0 >= y1 - y0) != (along == "x"))
        X, Y = self._p(x, y); m = int(mirror) ^ int(self.frames[-1][2])
        if not force and not self._fits(id, X, Y, m, gap):
            if not quiet: self.warn(f"{id} does not fit at {X:.1f}, {Y:.1f}")
            return False
        for b in self.shape(id)[0]:
            if m: b = (b[1], b[0], b[3], b[2])
            self.full[self._slice(X + b[0], Y + b[1], X + b[2], Y + b[3])] = True
        if m and words(id): self.warn(f"{id} at {X:.1f}, {Y:.1f} is mirrored and reads backwards")
        self.props.append((id, round(X, 2), round(Y, 2), m)); return True

    def row(self, ids, start, end, gap=0.0, holes=(), skip=0.0, force=False, quiet=True):
        """Modules one after another along x or y, from start to end: fences, walls, fronts. `holes` are pairs of metres from the start left open."""
        ids = [ids] if isinstance(ids, str) else list(ids); (ax, ay), (bx, by) = start, end; axis = "x" if abs(bx - ax) >= abs(by - ay) else "y"
        L, sign, at, n = max(abs(bx - ax), abs(by - ay)), (1 if (bx - ax) + (by - ay) >= 0 else -1), 0.0, 0
        while at < L:
            id = ids[self.rng.integers(len(ids))]; x0, y0, x1, y1 = self.size(id)
            m = int((x1 - x0 >= y1 - y0) != (axis == "x")); s = self.size(id, m); lo, hi = (s[0], s[2]) if axis == "x" else (s[1], s[3])
            if sign < 0: lo, hi = -hi, -lo
            long = max(hi - lo, 0.5); hole = next((h for h in holes if at < h[1] and at + long > h[0]), None)
            if hole: at = max(hole[1], at + 0.01); continue
            if at + long > L + long * 0.45: break
            c = sign * (at - lo)
            if self.rng.random() >= skip: n += self.put(id, ax + (c if axis == "x" else 0), ay + (c if axis == "y" else 0), m, force=force, quiet=quiet)
            at += long + gap
        return n

    def scatter(self, ids, n=None, per100=None, area=None, mask=None, on=None, off=None, gap=0.0, apart=0.0, mirror=True, same=0.0):
        """Throws props at random. `n` of them, or `per100` square metres. `mask` is a chance 0..1 per square, `on` and `off` are materials, `gap` the space to other solids, `apart` the space between these, `same` the space between two with the same picture."""
        ids = [ids] if isinstance(ids, str) else list(ids); chance = np.ones((self.h, self.w)) if mask is None else np.clip(np.asarray(mask, float), 0, 1)
        if area: chance = chance * self.box(*area)
        if on: chance = chance * self.of(*on)
        if off: chance = chance * ~self.of(*off)
        total = chance.sum()
        if total < 1: return []
        n = n if n is not None else int(total / 100 * per100 + self.rng.random()); cum, put = np.cumsum(chance.ravel()), []
        self.frames.append((0.0, 0.0, False))
        for _ in range(n * 6):
            if len(put) >= n: break
            i = int(np.searchsorted(cum, self.rng.random() * total, "right")); x, y = i % self.w + self.rng.random(), i // self.w + self.rng.random()
            if apart and put and min((a - x) ** 2 + (b - y) ** 2 for a, b in put) < apart * apart: continue
            id, m = ids[self.rng.integers(len(ids))], int(mirror and self.rng.random() < 0.5)
            if same:
                close = {p for p, a, b, _ in self.props if (a - x) ** 2 + (b - y) ** 2 < same * same}
                if id in close: id = next((i for i in self.rng.permutation(ids) if i not in close), None)
                if id is None: continue
            if self.put(str(id), x, y, m, quiet=True, gap=gap): put.append((x, y))
        self.frames.pop(); return put

    # ---- light, air and stops

    def lamp(self, x, y, z, color, radius, power=1.0, flicker="steady"):
        X, Y = self._p(x, y); self.lamps.append(dict(at=[round(X, 2), round(Y, 2), z], color=color, radius=radius, power=power, flicker=flicker))
    def fx(self, kind, x, y, z=0.0, size=1.0): X, Y = self._p(x, y); self.fx_.append(dict(kind=kind, at=[round(X, 2), round(Y, 2), z], size=size))
    def stop(self, x0, y0, x1, y1, bare=False):
        """A wall that is not seen. It stops feet, shots and sight. Props may stand in it when `bare`."""
        r = self._r(x0, y0, x1, y1); self.walls.append([round(v, 2) for v in r])
        if not bare: self.full[self._slice(*r)] = True
    def edge(self, inset, gate=6.0):
        """Unseen walls around the map, `inset` metres in, open at the gates. Scenery may stand behind them."""
        for side, L in (("-x", self.h), ("+x", self.h), ("-y", self.w), ("+y", self.w)):
            mids = sorted((g["area"][1] + g["area"][3] / 2) if "x" in side else (g["area"][0] + g["area"][2] / 2) for g in WAYS[self.id]["ways"].values() if g["side"] == side)
            at = 0.0
            for a, b in [(m - gate, m + gate) for m in mids] + [(L, L)]:
                if a > at:
                    self.stop(*{"-x": (0, at, inset, a), "+x": (self.w - inset, at, self.w, a), "-y": (at, 0, a, inset), "+y": (at, self.h - inset, a, self.h)}[side], bare=True)
                at = b
            for m in mids: self.stop(*{"-x": (0, m - gate, 2, m + gate), "+x": (self.w - 2, m - gate, self.w, m + gate), "-y": (m - gate, 0, m + gate, 2), "+y": (m - gate, self.h - 2, m + gate, self.h)}[side], bare=True)
    def solid(self, *materials): self.solid_ground += materials
    def slow(self, *materials): self.slow_ground += materials
    def sky(self, **k): self.sky_.update(k)

    # ---- who and what

    def spawn(self, monster, x, y, w, h, count, pack=(1, 1), respawn=40, level=None):
        """Creatures of a rectangle, in groups of `pack`. `level` narrows the range of the monster: low near the gate, high far from it."""
        x0, y0, x1, y1 = self._r(x, y, x + w, y + h); s = dict(monster=monster, area=[round(v, 2) for v in (x0, y0, x1 - x0, y1 - y0)], count=count, pack=list(pack), respawn=respawn)
        if level: s["level"] = list(level)
        self.spawns.append(s)
    def shown(self, id, X, Y):
        """The prop a node shows at a spot of the map, and whether it is mirrored. The client uses the same rule."""
        p = self.known.get("nodes", {}).get(id, {}).get("props")
        if not p: return None, 0
        n = int(X) * 7 + int(Y) * 13; return p[n % len(p)], n // len(p) % 2
    def node(self, id, x, y, want=None, quiet=False):
        """Something to gather. The client draws it; the map keeps its ground. The prop follows from the square metre, so `want="car"` searches the nearest one, within 5 m, that shows a prop with such a name."""
        X, Y = self._p(x, y)
        near = sorted(((X + i, Y + j) for i in range(-5, 6) for j in range(-5, 6)), key=lambda q: math.hypot(q[0] - X, q[1] - Y)) if want or words(str(self.shown(id, X, Y)[0])) else [(X, Y)]
        for u, v in near:
            prop, mir = self.shown(id, u, v)
            if want and not (prop or "").startswith(want): continue
            if prop and not self._fits(prop, u, v, mir): continue
            if mir and words(str(prop)): continue
            for q in self.shape(prop)[0] if prop else []:
                if mir: q = (q[1], q[0], q[3], q[2])
                r = (u + q[0], v + q[1], u + q[2], v + q[3]); self.full[self._slice(*r)] = True; self.walls.append([round(t, 2) for t in r])
            self.kept[self._slice(u - 0.8, v - 0.8, u + 0.8, v + 0.8)] = True; self.nodes_.append((id, round(u, 2), round(v, 2))); return True
        if not quiet: self.warn(f"node {id} does not fit at {X:.1f}, {Y:.1f}")
        return False
    def npc(self, id, x, y, facing=1):
        X, Y = self._p(x, y); f = (2 - facing) % 8 if self.frames[-1][2] else facing
        if self.full[self._slice(X - 0.3, Y - 0.3, X + 0.3, Y + 0.3)].any(): self.warn(f"{id} stands inside something at {X:.1f}, {Y:.1f}")
        self.kept[self._slice(X - 0.8, Y - 0.8, X + 0.8, Y + 0.8)] = True; self.npcs.append((id, round(X, 2), round(Y, 2), f))
    def note(self, id, x, y):
        """Something to read, from `content/notes.json`: the spot that lights up, on the thing that carries it, within 2 m of where one can stand."""
        X, Y = self._p(x, y); self.notes.append((id, round(X, 2), round(Y, 2)))
    def station(self, id, x, y, mirror=0, along=None):
        """A station and its prop, from `content/world.json`."""
        self.put(self.known.get("stations", {}).get(id, {}).get("prop", id), x, y, mirror, along); X, Y = self._p(x, y); self.stations.append((id, round(X, 2), round(Y, 2)))
    def place(self, name, label, x, y, w, h):
        """A named rectangle. Quests find it by `name`; the label shows when one walks in, and may be empty."""
        x0, y0, x1, y1 = self._r(x, y, x + w, y + h); self.places.append(dict(name=name, label=label, area=[round(v, 2) for v in (x0, y0, x1 - x0, y1 - y0)]))
    def safe(self, x, y, w, h): x0, y0, x1, y1 = self._r(x, y, x + w, y + h); self.safe_.append([x0, y0, x1 - x0, y1 - y0])

    # ---- the end

    def opened(self):
        """Walking ground in half metres, as `rules/src/map.rs` finds it."""
        stop = [i for i, m in enumerate(self.materials) if m in self.solid_ground or m in ("void", "deep_water")]
        o = ~np.isin(self.cells, stop).repeat(FINE, 0).repeat(FINE, 1); f = lambda v, top: min(max(half(v * FINE), 0), top)
        rects = [(x + (b[1] if m else b[0]), y + (b[0] if m else b[1]), x + (b[3] if m else b[2]), y + (b[2] if m else b[3])) for id, x, y, m in self.props for b in self.shape(id)[0]] + [tuple(w) for w in self.walls]
        for x0, y0, x1, y1 in rects: o[f(y0, self.h * FINE):f(y1, self.h * FINE), f(x0, self.w * FINE):f(x1, self.w * FINE)] = False
        return o

    def reached(self):
        o = np.pad(self.opened(), 1); fit = o.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1): fit &= np.roll(o, (dy, dx), (0, 1))
        fit = fit[1:-1, 1:-1]; free, seen = fit.tolist(), np.zeros_like(fit); H, W = fit.shape
        queue = deque([(int(self.start[0] * 2), int(self.start[1] * 2))])
        while queue:
            x, y = queue.popleft()
            if 0 <= x < W and 0 <= y < H and free[y][x]: free[y][x] = False; seen[y, x] = True; queue.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
        return fit, seen

    def hidden(self):
        """Where a person, seen from the chest up, stands behind something."""
        h, f = np.zeros((self.h * FINE, self.w * FINE), bool), lambda v, top: min(max(half(v * FINE), 0), top)
        for id, x, y, m in self.props + [(p, X, Y, mir) for n, X, Y in self.nodes_ for p, mir in [self.shown(n, X, Y)] if p]:
            over = next((v for k, v in look.OVER.items() if id.startswith(k)), None)
            for b in [over[:4]] if over else self.shape(id)[0]:
                low, high = ((over[4] - 1.2) * 1.22, (over[5] - 1.2) * 1.22) if over else (0, (self.shape(id)[1] - 1.2) * 1.22)
                for t in np.arange(low, high, 0.5): h[f(y + b[1 - m] - t, self.h * FINE):f(y + b[3 - m] - t, self.h * FINE), f(x + b[m] - t, self.w * FINE):f(x + b[2 + m] - t, self.w * FINE)] = True
        return h
    def check(self):
        """What the game's own checker would say, and a little more. Returns the faults."""
        used = [i for i in range(len(self.materials)) if (self.cells == i).any()]; self.cells = np.searchsorted(used, self.cells).astype(np.uint8); self.materials = [self.materials[i] for i in used]
        hard = self.of(*[k for k in self.materials if k.startswith(ROADS)])
        self.props = [p for p in self.props if not p[0].startswith(MARKS) or hard[min(int(p[2]), self.h - 1), min(int(p[1]), self.w - 1)]]
        fit, seen = self.reached(); out = []; self.fit, self.seen = fit, seen
        if len(used) > MATERIALS: out.append(f"{len(used)} ground materials, and the renderer takes {MATERIALS}")
        def near(x, y): i, j = int(x * 2), int(y * 2); return bool(seen[max(j - 4, 0):j + 5, max(i - 4, 0):i + 5].any())
        def share(a): s = np.s_[int(a[1] * 2):int((a[1] + a[3]) * 2), int(a[0] * 2):int((a[0] + a[2]) * 2)]; return seen[s].mean() if seen[s].size else 0
        if not fit[int(self.start[1] * 2), int(self.start[0] * 2)]: out.append("nobody fits at the start")
        for to, g in WAYS[self.id]["ways"].items():
            x, y = g["arrive"]
            if not seen[int(y * 2), int(x * 2)]: out.append(f"nobody arrives from {to} at {x}, {y}")
            if share(g["area"]) < 0.5: out.append(f"the way to {to} is blocked")
        for what in (self.nodes_, self.npcs, self.stations, self.notes):
            for t in what:
                if not near(t[1], t[2]): out.append(f"nobody can reach {t[0]} at {t[1]}, {t[2]}")
        here = self.known.get("maps", {}).get(self.id, {}).get("level", [1, 30])
        for s in self.spawns:
            a, kind = s["area"], self.known.get("monsters", {}).get(s["monster"], {}).get("level", here); low, high = max(kind[0], here[0]), min(kind[1], here[1])
            if "level" not in s: self.warn(f"{s['monster']} at {a} has no level: anything from {low} to {high} appears") if high > low else None
            elif not low <= s["level"][0] <= s["level"][1] <= high: self.warn(f"{s['monster']} at {a} asks for level {s['level']}, but has {low} to {high} here")
            if not near(a[0] + a[2] / 2, a[1] + a[3] / 2) and not near(a[0] + 1, a[1] + 1): out.append(f"{s['monster']} appears where nobody walks, at {a}")
            elif share(a) < 0.35: out.append(f"only {share(a):.0%} of the ground of {s['monster']} at {a} can be walked")
        for p in self.places:
            if share(p["area"]) < 0.05: out.append(f"nobody can stand in the place {p['name']}")
        for t in self.notes:
            for p in self.npcs + self.stations + self.nodes_:
                if math.hypot(p[1] - t[1], p[2] - t[2]) < 1.5: self.warn(f"the note {t[0]} lies under {p[0]}: a click would find the note")
        for id in sorted({p[0] for p in self.props if p[0].startswith(SETS)}):
            at = [(p[1], p[2]) for p in self.props if p[0] == id]; crowd, x, y = max((sum(math.hypot(a - x, b - y) < 25 for a, b in at), x, y) for x, y in at)
            if crowd > 2 or len(at) > 6: self.warn(f"{id} stands {len(at)} times, {crowd} of them within 25 m of {x:.0f}, {y:.0f}")
        lost = (fit & ~seen).sum() / 4
        print(f"  {self.id}: {len(self.props)} props, {len(self.lamps)} lamps, {len(self.spawns)} spawns ({sum(s['count'] for s in self.spawns)} creatures), {len(self.nodes_)} nodes, {len(self.npcs)} people, {len(self.places)} places; {seen.sum() / 4:.0f} m² to walk ({(seen & self.hidden()).sum() / max(seen.sum(), 1):.0%} behind something), {lost:.0f} m² closed off")
        for f in out: print(f"  {self.id}: FAULT {f}")
        return out

    def write(self):
        """Writes `maps/out/<id>.json`. Names that `content/` lacks stay out, because the game would refuse the whole map."""
        def has(kind, id):
            ok = id in self.known.get(kind, {})
            if not ok: self.warn(f"{kind} has no {id} yet, left out")
            return ok
        known = ROOT / "audio/names.txt"; known = known.read_text() if known.exists() else ""
        for a in self.ambience: known and f"amb/{a} " not in known and self.warn(f"audio/names.txt has no amb/{a}")
        for id, n in sorted(self.unknown.items()): self.warn(f"props has no {id} yet, left out")
        d = dict(id=self.id, w=self.w, h=self.h, ground=dict(materials=self.materials, cells=base64.b64encode(self.cells.tobytes()).decode(), solid=[m for m in self.solid_ground if m in self.materials], slow=[m for m in self.slow_ground if m in self.materials]),
            props=[p for p in self.props if p[0] in self.props_known], lamps=self.lamps, fx=self.fx_, walls=self.walls, spawns=[s for s in self.spawns if has("monsters", s["monster"])], nodes=[n for n in self.nodes_ if has("nodes", n[0])],
            npcs=[n for n in self.npcs if has("npcs", n[0])], stations=[s for s in self.stations if has("stations", s[0])], notes=[n for n in self.notes if has("notes", n[0])], portals=self.portals, start=self.start, places=self.places, safe=self.safe_, sky=self.sky_, music=self.music, ambience=self.ambience)
        path = ROOT / f"maps/out/{self.id}.json"; path.parent.mkdir(exist_ok=True)
        rows = lambda v: "[\n" + ",\n".join(json.dumps(i, separators=(",", ":")) for i in v) + "\n]" if isinstance(v, list) and len(v) > 1 and isinstance(v[0], (list, tuple, dict)) else json.dumps(v, separators=(",", ":"))
        tmp = path.with_suffix(".tmp"); tmp.write_text("{\n" + ",\n".join(f'"{k}":{rows(v)}' for k, v in d.items()) + "\n}\n"); tmp.replace(path)

    def done(self):
        """Checks, writes and draws, as the command line asks."""
        a = argparse.ArgumentParser(description="Builds a map and draws it.")
        a.add_argument("--zoom", nargs=4, type=float, metavar=("X", "Y", "W", "H"), help="only this rectangle, larger")
        a.add_argument("--px", type=float, help="pixels to a metre: 12, or 40 with --zoom")
        a.add_argument("--light", action="store_true", help="by the light of the lamps"); a.add_argument("--bare", action="store_true", help="without names, dots and frames")
        a.add_argument("--boxes", action="store_true", help="footprints even where there are sprites"); a.add_argument("--free", action="store_true", help="shows the ground kept free")
        a.add_argument("--no-look", action="store_true"); a.add_argument("--out")
        o = a.parse_args(); faults = self.check()
        if len(self.materials) > MATERIALS: return faults
        self.write()
        if not o.no_look:
            path = Path(o.out) if o.out else ROOT / f".build/look/map_{self.id}{'_zoom' if o.zoom else ''}{'_light' if o.light else ''}.png"
            look.draw(self, path, area=o.zoom, px=o.px or (40 if o.zoom else 12), light=o.light, names=not o.bare, boxes=o.boxes, free=o.free); print(f"  {self.id}: {path}")
        return faults


if __name__ == "__main__":
    want = sys.argv[1:]; sys.argv = [sys.argv[0], "--no-look"]
    for id in WAYS:
        path = ROOT / f"maps/{id}.py"
        if path.exists() and (not want or id in want):
            try: runpy.run_path(str(path), run_name="__main__")
            except Exception as e: print(f"  {id}: {type(e).__name__}: {e}")

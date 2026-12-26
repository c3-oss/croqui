"""Draws a map as the game projects it, roughly, for whoever lays it out."""
import colorsys, functools, json, math, struct, subprocess, zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
GROUND = dict(asphalt="#4a4b4d", asphalt_broken="#565450", concrete="#77756f", concrete_wet="#5f6264", tiles_street="#7a7468", dirt="#6b5842", dirt_dry="#8a7455", dust="#94836a", grass_dead="#7d7450", grass_dry="#94854f", field_furrows="#6f5b3e",
    gravel="#7f7a70", mud="#54452f", ash="#5b5856", ash_ember="#7a4a30", rubbish="#6e6558", soot="#33302e", silt="#5d6350", algae_floor="#4b6040", planks="#80643f", steel_grate="#5a6066", epoxy_floor="#6d7a7c", epoxy_frost="#93a5ac", salt="#c4c0b6",
    salt_cracked="#b0aa9c", brine_crust="#a39a86", snow_ash="#a5a5a6", stone_paving="#7b7770", rock_ridge="#68635c", glass_ground="#3f8a86", moss_black="#38423a", forest_floor="#4a4334", raised_floor="#6a6d74", cables_floor="#454049", carpet_rot="#5c4a44", water="#20403c", deep_water="#142a2c", void="#08080a")
OVER = dict(deck_edge=(-6, -4, 6, 4, 5.2, 6.6), halfway_deck=(-6, -4, 6, 4, 5.2, 7.0))  # Slabs overhead, shown until they are drawn.
FONT = """0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649562050 0008070300 001C224100 0041221C00 2A1C7F1C2A 08083E0808 0080703000 0808080808 0000606000 2010080402 3E5149453E 00427F4000 7249494946 2141494D33 1814127F10 2745454539 3C4A494931
4121110907 3649494936 464949291E 0000140000 0040340000 0008142241 1414141414 0041221408 0201590906 3E415D594E 7C1211127C 7F49494936 3E41414122 7F4141413E 7F49494941 7F09090901 3E41415173 7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F021C027F
7F0408107F 3E4141413E 7F09090906 3E4151215E 7F09192946 2649494932 03017F0103 3F4040403F 1F2040201F 3F4038403F 6314081463 0304780403 6159494D43 007F414141 0204081020 004141417F 0402010204 4040404040 0003070800 2054547840 7F28444438 3844444428 384444287F
3854545418 00087E0902 18A4A49C78 7F08040478 00447D4000 2040403D00 7F10284400 00417F4000 7C04780478 7C08040478 3844444438 FC18242418 18242418FC 7C08040408 4854545424 04043F4424 3C4040207C 1C2040201C 3C4030403C 4428102844 4C9090907C 4464544C44""".split()


def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def smooth(r, w, h, size):
    """Value noise, -1 to 1."""
    gw, gh = int(w / size) + 3, int(h / size) + 3; g = r.random((gh, gw)) * 2 - 1; ox, oy = r.random(2)
    x, y = np.arange(w) / size + ox, np.arange(h) / size + oy; i, j = x.astype(int), y.astype(int); s = lambda t: t * t * (3 - 2 * t); fx, fy = s(x - i), s(y - j)[:, None]
    a, b = g[j][:, i] * (1 - fx) + g[j][:, i + 1] * fx, g[j + 1][:, i] * (1 - fx) + g[j + 1][:, i + 1] * fx
    return a * (1 - fy) + b * fy


def png(px, path):
    path.parent.mkdir(parents=True, exist_ok=True); h, w, _ = px.shape; raw = np.zeros((h, 1 + w * 3), np.uint8); raw[:, 1:] = (np.clip(px, 0, 1) * 255 + 0.5).astype(np.uint8).reshape(h, -1)
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d)); path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw.tobytes(), 3)) + chunk(b"IEND", b""))


@functools.lru_cache(12)
def webp(path):
    d = subprocess.run(["dwebp", "-quiet", str(path), "-pam", "-o", "-"], capture_output=True, check=True).stdout
    head, body = d.split(b"ENDHDR\n", 1); f = dict(l.split(b" ", 1) for l in head.split(b"\n")[1:] if b" " in l); return np.frombuffer(body, np.uint8).reshape(int(f[b"HEIGHT"]), int(f[b"WIDTH"]), -1)


def shrink(px, w, h):
    """Area average down to w × h."""
    H, W = px.shape[:2]; f = lambda a, n, N: np.add.reduceat(a, np.minimum((np.arange(n) * N / n).astype(int), N - 1), 0) / np.maximum(np.diff(np.append((np.arange(n) * N / n).astype(int), N)), 1).reshape(-1, *[1] * (a.ndim - 1))
    return f(f(px, h, H).swapaxes(0, 1), w, W).swapaxes(0, 1)


class Art:
    def __init__(self, k): self.k, self.sheets, self.frames = k, {}, {}
    def sheet(self, name):
        if name not in self.sheets:
            base = ROOT / "art" / name
            try: self.sheets[name] = json.loads(Path(f"{base}.json").read_text()) if Path(f"{base}.webp").exists() and Path(f"{base}.relief.webp").exists() else None
            except (OSError, ValueError): self.sheets[name] = None
        return self.sheets[name]
    def get(self, sheet, frame):
        """Colour with straight alpha, height in metres, foot."""
        if (sheet, frame) in self.frames: return self.frames[sheet, frame]
        s, out = self.sheet(sheet), None
        if s:
            i = s.get("names", {}).get(frame); i = s.get("anims", {}).get(frame, {}).get("first") if i is None else i
            if i is not None:
                try:
                    x, y, w, h, fx, fy = map(int, s["frames"][i][:6]); c = webp(ROOT / f"art/{sheet}.webp")[y:y + h, x:x + w].astype(np.float32) / 255; H = s["size"][1] // 2
                    if c.shape[2] == 3: c = np.dstack([c, np.ones(c.shape[:2], np.float32)])
                    z = webp(ROOT / f"art/{sheet}.relief.webp")[..., 0]; z = z[2 * H + y // 2:2 * H + (y + h) // 2, x // 2:(x + w) // 2].astype(np.float32) / 255 * s["zmax"]
                    W, T = max(1, round(w * self.k)), max(1, round(h * self.k)); a = c[..., 3:]; c = shrink(np.dstack([c[..., :3] * a, a]), W, T); c[..., :3] /= np.maximum(c[..., 3:], 1e-4)
                    z = z[np.minimum((np.arange(T) / self.k / 2).astype(int), z.shape[0] - 1)][:, np.minimum((np.arange(W) / self.k / 2).astype(int), z.shape[1] - 1)]; out = c, z, fx * self.k, fy * self.k
                except Exception as e: print(f"  cannot use {sheet} {frame}: {type(e).__name__} {e}")
        self.frames[sheet, frame] = out; return out


def tone(id):
    h = zlib.crc32(id.rstrip("_0123456789").encode()); return np.array(colorsys.hsv_to_rgb(h % 360 / 360, 0.28, 0.62), np.float32)


def draw(m, path, area=None, px=12, light=False, names=True, boxes=False, free=False):
    k = px / 113.137; A, B, Z = 80 * k, 40 * k, 97.98 * k
    x0, y0, w, h = area or (0, 0, m.w, m.h); up = 6 if area else 14
    left, top = (x0 - y0 - h) * A, (x0 + y0) * B - up * Z; W, H = int((w + h) * A), int((w + h) * B + up * Z)
    sy, sx = np.mgrid[0:H, 0:W].astype(np.float32); sx += left; sy += top
    X, Y = (sx / A + sy / B) / 2, (sy / B - sx / A) / 2; inside = (X >= 0) & (Y >= 0) & (X < m.w) & (Y < m.h)
    r = np.random.default_rng(7); big = 512; wob = [smooth(r, big, big, 3) for _ in range(2)]; ix, iy = (X * 2).astype(int) % big, (Y * 2).astype(int) % big
    cx = np.clip(X + wob[0][iy, ix] * 0.6, 0, m.w - 1).astype(int); cy = np.clip(Y + wob[1][iy, ix] * 0.6, 0, m.h - 1).astype(int); cell = m.cells[cy, cx]
    img = np.zeros((H, W, 3), np.float32)
    for i, name in enumerate(m.materials):
        at = (cell == i) & inside; file = ROOT / f"art/ground/{name}.webp"
        if not at.any(): continue
        tex = None
        if file.exists():
            try: t = webp(file)[..., :3].astype(np.float32) / 255; n = min(1024, 2 ** round(math.log2(8 * px))); tex = shrink(t, n, n)
            except Exception as e: print(f"  cannot use ground {name}: {e}")
        if tex is None: img[at] = rgb(GROUND.get(name, "#a040a0")) * (1 + 0.10 * wob[0][iy, ix][at] + 0.06 * wob[1][(iy * 5) % big, (ix * 5) % big][at])[:, None]
        else: n = tex.shape[0]; img[at] = tex[(Y[at] / 8 * n).astype(int) % n, (X[at] / 8 * n).astype(int) % n]
    if free: img[inside & m.kept[np.clip(Y * 4, 0, m.h * 4 - 1).astype(int), np.clip(X * 4, 0, m.w * 4 - 1).astype(int)]] += [0, 0.10, 0.14]
    if hasattr(m, "fit") and names: lost = (m.fit & ~m.seen)[np.clip(Y * 2, 0, m.h * 2 - 1).astype(int), np.clip(X * 2, 0, m.w * 2 - 1).astype(int)] & inside; img[lost] = img[lost] * 0.6 + np.array([0.35, 0.05, 0.05])
    deep, art = np.full((H, W), -1.0, np.float32), Art(k); zed = np.zeros((H, W), np.float32)

    def window(ax, ay, bx, by): return max(int(ax), 0), max(int(ay), 0), min(int(bx) + 1, W), min(int(by) + 1, H)
    def face(s, hit, z, color):
        hit = hit & (z > deep[s]); deep[s] = np.where(hit, z, deep[s]); zed[s] = np.where(hit, z, zed[s]); img[s] = np.where(hit[..., None], color, img[s])
    def solid(b, tall, color, low=0.0):
        bx0, by0, bx1, by1 = b; u0, v0, u1, v1 = window((bx0 - by1) * A - left, (bx0 + by0) * B - tall * Z - top, (bx1 - by0) * A - left + 1, (bx1 + by1) * B - top + 1)
        if u0 >= u1 or v0 >= v1: return
        s = np.s_[v0:v1, u0:u1]; a, c = sx[s] / A, sy[s]; q = (c + tall * Z) / B; ux, uy = (a + q) / 2, (q - a) / 2
        yy = bx1 - a; z = ((bx1 + yy) * B - c) / Z; face(s, (yy >= by0) & (yy < by1) & (z >= low) & (z <= tall), z, color * 0.55)
        xx = by1 + a; z = ((by1 + xx) * B - c) / Z; face(s, (xx >= bx0) & (xx < bx1) & (z >= low) & (z <= tall), z, color * 0.78)
        face(s, (ux >= bx0) & (ux < bx1) & (uy >= by0) & (uy < by1), np.full(a.shape, tall, np.float32), color)

    glow = [dict(l) for l in m.lamps]
    shown = [(p, n[1], n[2], mir) for n in m.nodes_ for p, mir in [m.shown(*n)] if p]
    for id, x, y, mir in sorted(m.props + shown, key=lambda p: (not m.shape(p[0])[2], p[1] + p[2])):
        p, (blocks, tall, flat) = m.props_known.get(id), m.shape(id)
        for l in p.get("lamps", []) if p else []: a = l["at"]; glow.append({**l, "at": [x + a[mir], y + a[1 - mir], a[2]]})
        got = art.get(p["sheet"], p["frame"]) if p and not boxes else None
        if got:
            c, z, fx, fy = got
            if mir: c, z, fx = c[:, ::-1], z[:, ::-1], c.shape[1] - fx
            u, v = round((x - y) * A - left - fx), round((x + y) * B - top - fy); u0, v0, u1, v1 = max(u, 0), max(v, 0), min(u + c.shape[1], W), min(v + c.shape[0], H)
            if u0 >= u1 or v0 >= v1: continue
            s = np.s_[v0:v1, u0:u1]; c, z = c[v0 - v:v1 - v, u0 - u:u1 - u], z[v0 - v:v1 - v, u0 - u:u1 - u]; a = c[..., 3:] * ((z >= deep[s] - 0.02) if not flat else (deep[s] < 0))[..., None]
            img[s] = img[s] * (1 - a) + c[..., :3] * a
            if not flat: hit = a[..., 0] > 0.4; deep[s] = np.where(hit, z, deep[s]); zed[s] = np.where(hit, z, zed[s])
            continue
        for b in blocks: solid((x + b[mir], y + b[1 - mir], x + b[2 + mir], y + b[3 - mir]), max(tall, 0.15), tone(id))
        slab = next((v for k, v in OVER.items() if id.startswith(k)), None)
        if slab: solid((x + slab[mir], y + slab[1 - mir], x + slab[2 + mir], y + slab[3 - mir]), slab[5], tone(id) * 0.6, slab[4])
        elif not blocks:
            u, v = int((x - y) * A - left), int((x + y) * B - top); d = max(1, int(px / 12))
            if 0 <= u < W and 0 <= v < H: s = np.s_[max(v - d, 0):v + d + 1, max(u - 2 * d, 0):u + 2 * d + 1]; img[s] = img[s] * 0.5 + tone(id) * 0.5
    if light:
        amb = rgb(m.sky_["ambient"]) * 0.75; lit = np.broadcast_to(amb, img.shape).copy(); GX, GY = X + zed * Z / B / 2, Y + zed * Z / B / 2
        for l in glow:
            lx, ly, lz = l["at"]; R = l["radius"]; u0, v0, u1, v1 = window((lx - ly - 1.42 * R) * A - left, (lx + ly - 1.42 * R) * B - (lz + R) * Z - top, (lx - ly + 1.42 * R) * A - left, (lx + ly + 1.42 * R) * B - top)
            if u0 < u1 and v0 < v1: s = np.s_[v0:v1, u0:u1]; q = ((GX[s] - lx) ** 2 + (GY[s] - ly) ** 2 + (zed[s] - lz) ** 2) / (R * R); lit[s] += (np.clip(1 - q, 0, 1) ** 2 * l.get("power", 1) * 1.5)[..., None] * rgb(l["color"])
        img = 1 - np.exp(-1.6 * img * lit)

    def dot(x, y, color, d=2, z=0.0):
        u, v = int((x - y) * A - left), int((x + y) * B - z * Z - top)
        if d <= u < W - d and d <= v < H - d: img[v - d:v + d + 1, u - d:u + d + 1] = 0; img[v - d + 1:v + d, u - d + 1:u + d] = color
    def line(ax, ay, bx, by, color, dash=0):
        n = int(max(math.hypot(bx - ax, by - ay) * px, 2)); t = np.linspace(0, 1, n); u, v = ((ax + (bx - ax) * t - ay - (by - ay) * t) * A - left).astype(int), ((ax + (bx - ax) * t + ay + (by - ay) * t) * B - top).astype(int)
        ok = (u >= 0) & (v >= 0) & (u < W) & (v < H) & ((np.arange(n) // dash % 2 == 0) if dash else True); img[v[ok], u[ok]] = color
    def frame(a, color, dash=0): x, y, w, h = a; line(x, y, x + w, y, color, dash); line(x + w, y, x + w, y + h, color, dash); line(x + w, y + h, x, y + h, color, dash); line(x, y + h, x, y, color, dash)
    def word(text, x, y, color, dy=0, s=1):
        u, v = int((x - y) * A - left) - len(text) * 3 * s, int((x + y) * B - top) + dy
        for n, ch in enumerate(text):
            i = ord(ch) - 32
            if not 0 <= i < len(FONT): continue
            for cx_ in range(5):
                bits = int(FONT[i][cx_ * 2:cx_ * 2 + 2], 16)
                for cy_ in range(8):
                    if bits >> cy_ & 1:
                        a, b = u + (n * 6 + cx_) * s, v + cy_ * s
                        if 0 <= a < W - s - 1 and 0 <= b < H - s - 1: img[b + 1:b + 1 + s, a + 1:a + 1 + s] = 0; img[b:b + s, a:a + s] = color
    if names:
        s = 2 if area else 1
        for l in glow: dot(l["at"][0], l["at"][1], rgb(l["color"]), 1 if not area else 2, l["at"][2])
        for p in m.places: a = p["area"]; frame(a, [0.95, 0.85, 0.3], 4); word(p["name"], a[0] + a[2] / 2, a[1] + a[3] / 2, [1, 0.9, 0.35], -10, s)
        for q in m.spawns: a = q["area"]; frame(a, [0.95, 0.25, 0.2]); word(f"{q['monster']} {q['count']}", a[0] + a[2] / 2, a[1] + a[3] / 2, [1, 0.5, 0.45], 2, s)
        for n in m.nodes_: dot(n[1], n[2], [0.3, 1, 0.4], 2 * s); area and word(n[0], n[1], n[2], [0.6, 1, 0.6], 6, 1)
        for n in m.stations: dot(n[1], n[2], [0.4, 0.7, 1], 3); word(n[0], n[1], n[2], [0.6, 0.8, 1], 6, s)
        for n in m.npcs: dot(n[1], n[2], [1, 1, 1], 2 * s); word(n[0], n[1], n[2], [1, 1, 1], 6, s)
        for q in m.portals: a = q["area"]; frame(a, [0.2, 0.9, 1]); word("to " + q["to"], a[0] + a[2] / 2, a[1] + a[3] / 2, [0.4, 0.95, 1], 0, s)
        dot(*m.start, [1, 0.2, 1], 4)
        for v in range(int(x0 // 20 + 1) * 20, int(x0 + w), 20): line(v, y0, v, y0 + 1.5, [1, 1, 1]); word(str(v), v, y0, [0.8, 0.8, 0.8], -10)
        for v in range(int(y0 // 20 + 1) * 20, int(y0 + h), 20): line(x0, v, x0 + 1.5, v, [1, 1, 1]); word(str(v), x0, v, [0.8, 0.8, 0.8], -10)
    png(img, Path(path))

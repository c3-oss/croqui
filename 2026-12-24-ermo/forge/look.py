"""Contact sheets of finished sheets under a test light. Run it as `forge/look`."""
import argparse, json, math, sys
from pathlib import Path

import numpy as np
import OpenImageIO as oiio

ROOT = Path(__file__).resolve().parent.parent


def read(path):
    f = oiio.ImageInput.open(str(path))
    if not f: raise SystemExit(f"cannot read {path}: {oiio.geterror()}")
    s = f.spec(); px = f.read_image("float"); f.close(); return px.reshape(s.height, s.width, s.nchannels)


def write(px, path):
    path.parent.mkdir(parents=True, exist_ok=True); px = (np.clip(px, 0, 1) * 255 + 0.5).astype("u1")
    f = oiio.ImageOutput.create(str(path)); f.open(str(path), oiio.ImageSpec(px.shape[1], px.shape[0], px.shape[2], "uint8")); f.write_image(np.ascontiguousarray(px)); f.close()


def lin(v): return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
def srgb(v): v = np.clip(v, 0, 1); return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


class Sheet:
    def __init__(self, name):
        base = Path(name) if Path(name).is_absolute() else ROOT / name
        base = Path(str(base).removesuffix(".json").removesuffix(".webp"))
        self.name, self.meta = base.name, json.loads(Path(f"{base}.json").read_text())
        self.color = read(f"{base}.webp"); self.rel = read(f"{base}.relief.webp")[..., 0]
        if self.color.shape[2] == 3: self.color = np.dstack([self.color, np.ones(self.color.shape[:2])])

    def frame(self, i, mirror=False):
        x, y, w, h, fx, fy = self.meta["frames"][i]; H = self.meta["size"][1] // 2
        c = self.color[y:y + h, x:x + w]; planes = [self.rel[k * H + y // 2:k * H + (y + h) // 2, x // 2:(x + w) // 2].repeat(2, 0).repeat(2, 1) for k in range(4)]
        nx, ny, z, g = (p[:h, :w] for p in planes); nx, ny = nx * 2 - 1, ny * 2 - 1
        if mirror: c, nx, ny, z, g, fx = c[:, ::-1], ny[:, ::-1], nx[:, ::-1], z[:, ::-1], g[:, ::-1], w - fx
        return c, nx, ny, z * self.meta["zmax"], g, fx, fy


def light(rgb, nx, ny, z, g, mode):
    """A warm key from the left and a cold sky; `flat` shows the albedo, `night` a low lamp."""
    c = lin(rgb); nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    if mode == "flat": return srgb(c)
    if mode == "normal": return np.dstack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz])
    if mode == "height": return np.dstack([z / max(z.max(), 1e-3)] * 3)
    if mode == "glow": return np.dstack([g] * 3)
    k = np.array([0.15, 0.75, 0.65]); k /= np.linalg.norm(k); key = np.clip(nx * k[0] + ny * k[1] + nz * k[2], 0, 1)[..., None]
    sky, sun = (np.array([0.62, 0.70, 0.80]), np.array([2.1, 1.75, 1.3])) if mode == "day" else (np.array([0.10, 0.13, 0.19]), np.array([1.9, 1.15, 0.5]))
    return srgb(c * (sky * (0.6 + 0.4 * nz[..., None]) + sun * key * (1 - g[..., None])) + c * g[..., None] * 2.5)


def compose(sheet, items, columns, ground, mode, labels, pad=14):
    """items: (frame, mirror). Cells share one foot line so that sliding and jumps show."""
    fr = [sheet.frame(i, m) for i, m in items]
    left = max(f[5] for f in fr) + pad; right = max(f[0].shape[1] - f[5] for f in fr) + pad
    top = max(f[6] for f in fr) + pad; low = max(max(f[0].shape[0] - f[6] for f in fr), 4) + pad
    cw, ch = left + right, top + low; rows = math.ceil(len(fr) / columns); W, H = cw * columns, ch * rows
    if ground is not None:
        yy, xx = np.mgrid[:H, :W]; gx = (xx / 160 + yy / 80) * 128; gy = (yy / 80 - xx / 160) * 128
        out = srgb(lin(ground[gy.astype(int) % ground.shape[0], gx.astype(int) % ground.shape[1], :3]) * (1.0 if mode != "night" else 0.3))
    else: out = np.full((H, W, 3), 0.42 if mode != "night" else 0.13)
    for k, (c, nx, ny, z, g, fx, fy) in enumerate(fr):
        ox, oy = (k % columns) * cw + left, (k // columns) * ch + top; h, w = c.shape[:2]
        s = (slice(oy - fy, oy - fy + h), slice(ox - fx, ox - fx + w)); a = c[..., 3:4]
        out[s] = out[s] * (1 - a) + light(c[..., :3], nx, ny, z, g, mode) * a
        if labels: out[oy - 3:oy + 4, ox] = out[oy, ox - 6:ox + 7] = (1, 0.2, 0.2)
    return out


def main():
    ap = argparse.ArgumentParser(description="Draws a finished sheet on a ground, lit from its relief, into .build/look/")
    ap.add_argument("sheet"); ap.add_argument("--anim", help="one animation, a row per direction"); ap.add_argument("--frame", type=int, help="with no --anim: this frame of each animation")
    ap.add_argument("--dirs", default="0,1,2,3,4", help="rows of --anim; numbers 5 6 7 are the mirrored 6 7 0"); ap.add_argument("--names", help="only these names, comma separated")
    ap.add_argument("--all", action="store_true", help="every frame of every animation, for the rows in --dirs"); ap.add_argument("--ground", help="art/ground/<name>.webp or any picture, 8 x 8 m"); ap.add_argument("--mode", default="day", choices=["day", "night", "flat", "normal", "height", "glow"])
    ap.add_argument("--columns", type=int); ap.add_argument("--zoom", type=float, default=1); ap.add_argument("--foot", action="store_true", help="marks the foot"); ap.add_argument("--out")
    o = ap.parse_args(); s = Sheet(o.sheet); m = s.meta; anims, names = m.get("anims", {}), m.get("names", {})
    g = read(ROOT / o.ground if not Path(o.ground).is_absolute() else o.ground) if o.ground else None
    if o.all:
        rows = [[compose(s, [(a["first"] + int(d) * a["n"] + i, False) for i in range(a["n"])], a["n"], g, o.mode, o.foot, 5) for a in anims.values()] for d in o.dirs.split(",")]; lines = []
        for r in rows:
            line, wide = [], 0
            for b in r + [None]:
                if b is None or (line and wide + b.shape[1] > 1900): h = max(q.shape[0] for q in line); lines.append(np.hstack([np.pad(q, ((h - q.shape[0], 0), (0, 6), (0, 0)), constant_values=0.42) for q in line])); line, wide = [], 0
                if b is not None: line.append(b); wide += b.shape[1] + 6
        W = max(q.shape[1] for q in lines); out = ROOT / f".build/look/{s.name}-all.png"; px = np.vstack([np.pad(q, ((0, 4), (0, W - q.shape[1]), (0, 0)), constant_values=0.42) for q in lines]); write(px, out); print(out, f"{px.shape[1]}x{px.shape[0]}"); return
    if o.anim:
        a = anims[o.anim]; ds = [int(d) for d in o.dirs.split(",")] if a["dirs"] == 5 else [0]
        items = [(a["first"] + (d if d < 5 else 8 - d) * a["n"] + i, d > 4) for d in ds for i in range(a["n"])]; columns = o.columns or a["n"]
    elif anims and not names:
        items = [(a["first"] + d * a["n"] + min(o.frame if o.frame is not None else a["n"] // 2, a["n"] - 1), False) for a in anims.values() for d in range(a["dirs"])]; columns = o.columns or 5
    else:
        pick = o.names.split(",") if o.names else list(names); items = [(names[n], False) for n in pick]
        items += [(a["first"], False) for a in anims.values()] if not o.names else []
        columns = o.columns or max(1, round(math.sqrt(len(items)) * 1.2)); print("order:", " ".join(pick + list(anims)))
    px = compose(s, items, columns, g, o.mode, o.foot)
    if o.zoom != 1:
        H, W = px.shape[:2]; yy = (np.arange(int(H * o.zoom)) / o.zoom).astype(int); xx = (np.arange(int(W * o.zoom)) / o.zoom).astype(int); px = px[yy][:, xx]
    out = Path(o.out) if o.out else ROOT / f".build/look/{s.name}{'-' + o.anim if o.anim else ''}{'-' + o.mode if o.mode != 'day' else ''}.png"
    write(px, out); print(out, f"{px.shape[1]}x{px.shape[0]}")


main()

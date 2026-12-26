"""python3 maps/unseen.py map ...   Who stands where the game's camera does not see them: the share of a standing figure that props cover, by the pixels and heights of their pictures.
Tells people, the middle of places, arrivals and the start, from 40% on. An open roof counts like a wall: the client makes neither transparent."""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]
import numpy as np, look
k = 24 / 113.137; A, B, Z = 80 * k, 40 * k, 97.98 * k; art = look.Art(k)
known = {p["id"]: p for f in (R / "content/props").glob("*.json") for p in json.loads(f.read_text()).get("props", [])}
def covered(props, x, y):
    U, V = (x - y) * A, (x + y) * B; w, lo, hi = int(0.2 * 24), 0.25 * Z, 1.7 * Z; left, top = int(U) - w, int(V - hi); W, H = 2 * w + 1, int(hi - lo); hid = np.zeros((H, W), bool); who = {}
    for id, px, py, m in props:
        p = known.get(id)
        if not p or p.get("flat") or not -7 < px - x < 14 or not -7 < py - y < 14: continue
        got = art.get(p["sheet"], p["frame"])
        if not got: continue
        c, z, fx, fy = got
        if m: c, z, fx = c[:, ::-1], z[:, ::-1], c.shape[1] - fx
        u, v = round((px - py) * A - fx) - left, round((px + py) * B - fy) - top; u0, v0, u1, v1 = max(u, 0), max(v, 0), min(u + c.shape[1], W), min(v + c.shape[0], H)
        if u0 >= u1 or v0 >= v1: continue
        a, zz = c[v0 - v:v1 - v, u0 - u:u1 - u, 3], z[v0 - v:v1 - v, u0 - u:u1 - u]; rows = (np.arange(v0, v1) + top)[:, None]
        hit = (a > 0.5) & ((rows + zz * Z) / B > x + y + 0.35); n = hit.sum() / hid.size
        if n > 0.1: who[id] = round(float(n), 2)
        hid[v0:v1, u0:u1] |= hit
    return hid.mean(), who
for name in sys.argv[1:] if __name__ == "__main__" else []:
    d = json.loads((R / f"maps/out/{name}.json").read_text()); spots = [(n[0], n[1], n[2]) for n in d["npcs"]] + [("start", *d["start"])]
    spots += [("place " + p["name"], p["area"][0] + p["area"][2] / 2, p["area"][1] + p["area"][3] / 2) for p in d["places"]] + [(f"arrival from {to}", *w["arrive"]) for to, w in json.loads((R / "maps/ways.json").read_text())[name]["ways"].items()]
    for id, x, y in spots:
        s, who = covered(d["props"], x, y)
        if s > 0.4: print(f"{name}: {id} at {x:.1f}, {y:.1f}: {s:.0%} covered by {who}")

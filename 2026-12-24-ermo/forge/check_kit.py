"""Draws points at known places and compares them with the projection of design/TECH.md."""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
import kit, numpy as np, time

kit.reset(ao=(0, 0), sky=0)
m = kit.paint("dot", (1, 1, 1), glow=1)
worst = 0
for x, y, z in [(0, 0, 0.5), (2, 0, 0.3), (0, 1.5, 0.3), (1, -2, 1.7), (-1.3, 0.4, 2.2)]:
    a = kit.ball(0.04, (x, -y, z), mat=m); f = kit.shoot([a])[0]
    yy, xx = np.mgrid[:f["a"].shape[0], :f["a"].shape[1]]; w = f["a"].sum()
    got = ((xx + 0.5) * f["a"]).sum() / w - f["foot"][0], ((yy + 0.5) * f["a"]).sum() / w - f["foot"][1]
    want = kit.project(x, y, z); err = np.hypot(got[0] - want[0], got[1] - want[1]); worst = max(worst, err)
    h = f["h"][f["a"] > 0.9].mean(); print((x, y, z), "want", np.round(want, 2), "got", np.round(got, 2), "z", round(float(h), 3)); kit.drop(a)
arrow = kit.ball(0.04, (1, 0, 0.5), mat=m); t = time.time(); fs = kit.shoot([arrow], kit.DIRS)
for d, f in zip(kit.DIRS, fs):
    yy, xx = np.mgrid[:f["a"].shape[0], :f["a"].shape[1]]; w = f["a"].sum()
    got = np.array([((xx + 0.5) * f["a"]).sum() / w - f["foot"][0], ((yy + 0.5) * f["a"]).sum() / w - f["foot"][1]])
    c, s = np.cos(d * np.pi / 4), np.sin(d * np.pi / 4); want = np.array(kit.project(c, s, 0.5)); worst = max(worst, np.abs(got - want).max())
    print("facing", d, "want", want.round(2), "got", got.round(2))
kit.drop(arrow); cube = kit.box((1, 1, 1), bevel=0, mat=kit.paint("c")); f = kit.shoot([cube])[0]; fx, fy = f["foot"]
for name, (px, py), want in [("+x face", kit.project(0.5, 0, 0.5), (1, 0, 0)), ("+y face", kit.project(0, 0.5, 0.5), (0, 1, 0)), ("top", kit.project(0, 0, 1), (0, 0, 1))]:
    q = int(py + fy), int(px + fx); n = np.array([f["nx"][q], f["ny"][q], f["nz"][q]]); print(name, n.round(3)); worst = max(worst, np.abs(n - want).max())
print("OK" if worst < 0.35 else "BAD", "worst", round(float(worst), 3))
sys.exit(worst >= 0.35)

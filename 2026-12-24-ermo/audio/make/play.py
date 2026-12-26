"""Measures what `sound/tests/play.rs` wrote: `python audio/make/play.py [--take] <folder> [map ...]`. Nothing is played.

For each map: loudness second by second, peaks, spectrum, what the place hides of what was asked for, how soon the same recording comes back, how long it is silent.
"""
import re, sys
from pathlib import Path
import numpy as np

STEMS = "effects interface loops weather music echo".split()
EDGES = [30, 90, 180, 355, 710, 1400, 2800, 5600, 11900]
def power(file): return 10 ** ((np.fromfile(file, np.uint8) / 2 - 120) / 10)
def db(x): return 10 * np.log10(np.maximum(x, 1e-12))

def one(folder, name):
    parts = power(folder / f"{name}.bands").reshape(-1, 6, 8).transpose(1, 0, 2); whole = parts.sum(0); total = db(whole.sum(1))
    loud, top = np.loadtxt(folder / f"{name}.loud").T; secs = len(loud); peak = 10 ** (top.max() / 20)
    near = [l.split("\t") for l in (folder / f"{name}.near.tsv").read_text().splitlines()]; danger = np.array([float(l[1]) for l in near])[:secs]
    calm, fight = loud[danger < 0.15], loud[danger > 0.45]
    print(f"\n== {name}: {secs} s, loudness {np.median(loud):.1f} dB (p10 {np.percentile(loud, 10):.1f}, p90 {np.percentile(loud, 90):.1f}); calm {np.median(calm):.1f}; fight {np.median(fight) if len(fight) else float('nan'):.1f} over {len(fight)} s; peak {20 * np.log10(peak):.1f} dB; seconds under -50 dB {int((loud < -50).sum())}")
    print(f"   seconds with the limiter at its top {int((top > -1.7).sum())}")
    print("   stems (median, p90 dB): " + "  ".join(f"{s} {np.median(db(parts[i].sum(1))):.0f}/{np.percentile(db(parts[i].sum(1)), 90):.0f}" for i, s in enumerate(STEMS)))
    print("   each part by band, dB: " + "; ".join(f"{s} " + " ".join(f"{v:.0f}" for v in db(parts[i].mean(0))) for i, s in enumerate(STEMS)))
    share = whole.mean(0) / whole.mean(0).sum(); print("   bands " + " ".join(f"{a}:{100 * s:.0f}%" for a, s in zip(EDGES, share)))
    # What the place hides: each sound alone against the loops, the weather and the music at that moment.
    log = [l.split("\t") for l in (folder / f"{name}.tsv").read_text().splitlines()]
    own = power(folder / f"{name}.alone").reshape(-1, 8)
    back = parts[2:5].sum(0) + parts[5] * 0.5; clear = {}
    for t, what, _, _, far, i in log:
        k = min(int(float(t) * 20), len(back) - 1); what += "" if float(far) > 0.1 else " (own)"; snr = db(own[int(i)]) - db(back[max(0, k - 2):k + 6].mean(0) + 1e-10); clear.setdefault(what, []).append((snr.max(), float(far)))
    takes = {l.split()[0]: int(l.split()[1]) for l in (Path(__file__).resolve().parent.parent / "names.txt").read_text().splitlines() if l.strip() and l[0] != "#"}
    for l in (Path(__file__).resolve().parent.parent / "cues.txt").read_text().splitlines():
        if "=" in l and l[0] != "#": n, made = l.split("=", 1); takes[n.strip()] = min([takes.get(re.split(r"[@*~:]", q)[0], 0) or 9 for q in made.split()])
    allv = np.array([v for w in clear.values() for v, _ in w]); print(f"   {len(log)} sounds, {len(log) / secs * 60:.0f} a minute; under the place {100 * (allv < 0).mean():.0f}%, less than 6 dB over it {100 * (allv < 6).mean():.0f}%")
    weak = sorted(((np.median([v for v, _ in w]), n, len(w), np.median([d for _, d in w])) for n, w in clear.items() if np.median([v for v, _ in w]) < 6))
    print("   weak: " + ", ".join(f"{n} {v:.0f} dB ({c}x, {d:.0f} m)" for v, n, c, d in weak[:30]))
    # Repeats: the same name within a minute.
    counts = {}
    for t, what, *_ in log: counts.setdefault(what, []).append(float(t))
    again = sorted(((max(sum(1 for u in ts if v <= u < v + 60) for v in ts) / max(takes.get(n.removesuffix(" (own)"), 1), 1), n) for n, ts in counts.items()), reverse=True)[:12]; print("   one recording again within a minute: " + ", ".join(f"{n} {c:.0f}x" for c, n in again))
    most = sorted(((max(sum(1 for u in ts if t <= u < t + 60) for t in ts), n) for n, ts in counts.items()), reverse=True)[:14]; print("   most in a minute: " + ", ".join(f"{n} {c}" for c, n in most))
    quiet = total < -50; print(f"   silence: {100 * quiet.mean():.0f}% of the time under -50 dB")
    names = {}
    for l in near:
        for x in (l[5].split() if len(l) > 5 else []): names[x.split(":")[0]] = names.get(x.split(":")[0], 0) + 1
    lp_, wp = db(parts[2].sum(1)), db(parts[3].sum(1)); print(f"   loops of things: p10 {np.percentile(lp_, 10):.0f}, median {np.median(lp_):.0f}, p90 {np.percentile(lp_, 90):.0f} dB; over the weather {100 * (lp_ > wp).mean():.0f}% of the time")
    dist = {}
    for l in near:
        for x in (l[5].split() if len(l) > 5 else []): dist.setdefault(x.split(":")[0], []).append(float(x.split(":")[1]))
    print("   nearest (p10, median, p90 m): " + ", ".join(f"{n} {np.percentile(v, 10):.0f}/{np.median(v):.0f}/{np.percentile(v, 90):.0f}" for n, v in sorted(dist.items(), key=lambda a: -len(a[1]))[:8]))
    print("   seconds in reach: " + ", ".join(f"{n} {c}" for n, c in sorted(names.items(), key=lambda a: -a[1])))
    return loud, danger

def take(folder):
    """Reads what the test printed with `ERMO_PLAY=-`."""
    folder.mkdir(parents=True, exist_ok=True)
    for l in sys.stdin:
        if l.startswith("play ") and re.fullmatch(r"play [a-z]+\.(bands|alone|loud|tsv|near\.tsv) [0-9a-f]*\s*", l): _, name, data = l.split(" ", 2); (folder / name).write_bytes(bytes.fromhex(data.strip()))

if __name__ == "__main__":
    if sys.argv[1] == "--take": del sys.argv[1]; take(Path(sys.argv[1]))
    folder = Path(sys.argv[1]); names = sys.argv[2:] or [p.stem for p in sorted(folder.glob("*.bands"))]
    for n in names: one(folder, n)

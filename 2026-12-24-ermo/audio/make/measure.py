#!/usr/bin/env python3
"""Measures finished sounds: `measure.py [--sheet out.png] name-part ...`. For each: seconds, loudest 50 ms, true peak, seconds to the loudest point, centre of its spectrum and the share above 8 kHz in dB."""
import sys
from kit import *

args = sys.argv[1:]; sheet = None
if args[:1] == ["--sheet"]: sheet, args = args[1], args[2:]
files = [f for e in NAMES.values() for f in e.files() if not args or any(a in f for a in args)]
missing = [f for f in files if not (AUDIO / f"{f}.ogg").exists()]
files = [f for f in files if f not in missing]

def report(f):
    import soundfile
    x, rate = soundfile.read(AUDIO / f"{f}.ogg", always_2d=True)
    if rate != RATE: x = signal.resample_poly(x, RATE // math.gcd(RATE, rate), rate // math.gcd(RATE, rate), axis=0)
    m = x.mean(axis=1)
    over = signal.resample_poly(x, 4, 1, axis=0) if len(x) < 60 * RATE else x
    size = min(len(m), 1 << 18); p = np.abs(np.fft.rfft(m[:size] * np.hanning(size))) ** 2; hz = np.fft.rfftfreq(size, 1 / RATE)
    e = envelope(m, 0.02); top = int(np.argmax(e))
    edge = np.abs(x[-20:]).max()
    return dict(s=len(x) / RATE, loud=loudest(x), peak=20 * math.log10(np.abs(over).max() + 1e-9), top=top / RATE, centre=float((p * hz).sum() / p.sum()), high=10 * math.log10(p[hz > 8000].sum() / p.sum() + 1e-12), edge=20 * math.log10(edge + 1e-9), x=m)

rows = {}
for f in files:
    r = rows[f] = report(f); flags = []
    if r["peak"] > -0.3: flags.append("PEAK")
    if r["high"] > -14: flags.append("bright")
    if r["edge"] > -38: flags.append("edge")
    if f.split("/")[0] in ("hit", "gun", "step", "swing", "shield", "trap", "ui", "cell", "pick", "injector") and r["top"] > 0.16: flags.append("late")
    print(f"{f:24} {r['s']:6.2f} s  loudest {r['loud']:6.1f}  peak {r['peak']:5.1f}  top at {r['top']:5.2f}  centre {r['centre']:5.0f} Hz  over 8k {r['high']:6.1f}  {' '.join(flags)}")
print(len(files), "files,", round(sum((AUDIO / f"{f}.ogg").stat().st_size for f in files) / 1e6, 1), "MB", ("missing: " + " ".join(missing)) if missing else "")

if sheet:
    from PIL import Image, ImageDraw
    across, w, h = 6, 300, 84; img = Image.new("RGB", (across * (w + 6), ((len(files) + across - 1) // across) * (h + 14)), "black"); d = ImageDraw.Draw(img)
    for i, f in enumerate(files):
        x = rows[f]["x"]; size = 1024; hop = max(1, len(x) // w); y = np.pad(x, (size // 2, size)); win = np.hanning(size)
        s = 20 * np.log10(np.array([np.abs(np.fft.rfft(y[k * hop:k * hop + size] * win)) for k in range(w)]).T + 1e-7)
        s = np.clip((s[(np.geomspace(43, 16000, h) / RATE * size).astype(int)] + 45) / 75, 0, 1)[::-1]
        X, Y = (i % across) * (w + 6), (i // across) * (h + 14)
        img.paste(Image.fromarray((s ** 1.2 * 255).astype(np.uint8)), (X, Y + 12)); d.text((X, Y), f"{f} {rows[f]['s']:.2f}s", fill="yellow")
        for hz in (100, 1000, 8000): q = Y + 12 + h - 1 - int(math.log(hz / 43) / math.log(16000 / 43) * h); d.line([X, q, X + 4, q], fill="red")
    img.save(sheet)

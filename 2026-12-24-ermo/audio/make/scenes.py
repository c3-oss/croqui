#!/usr/bin/env python3
"""Measures scenes that `sound/tests/scenes.rs` wrote: `scenes.py [--sheet out.png] file.wav ...`.
Loudness of the whole, the loudest 0.4 s, the quietest tenth, true peak, sides against middle, level by octave against the whole and the share above 8 kHz."""
import sys
from kit import *
import soundfile

args = sys.argv[1:]; sheet = None
if args[:1] == ["--sheet"]: sheet, args = args[1], args[2:]
drawn = []
print(f"{'':26}  LUFS   most  least   peak  sides |" + "".join(f"{v:>5}" for v in ("63", "125", "250", "500", "1k", "2k", "4k", "8k")) + " | over 8k")
for f in args:
    x, rate = soundfile.read(f, always_2d=True, dtype="float32"); x = x[:-(len(x) % 2) or None]
    said = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"], capture_output=True).stderr.decode()
    lines = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-af", "ebur128=metadata=1,ametadata=print:key=lavfi.r128.M:file=-", "-f", "null", "-"], capture_output=True).stdout.decode()
    m = np.array([float(v) for v in re.findall(r"r128\.M=(-?[\d.]+)", lines)])[4:]; whole = float(said.rsplit("I:", 1)[1].split("LUFS")[0]); top = float(said.rsplit("Peak:", 1)[1].split("dBFS")[0])
    mid = x.mean(axis=1); p = np.abs(np.fft.rfft(mid)) ** 2; hz = np.fft.rfftfreq(len(mid), 1 / rate); all = p.sum() + 1e-20
    octave = [10 * math.log10(p[(hz >= c / 1.414) & (hz < c * 1.414)].sum() / all + 1e-12) for c in (63, 125, 250, 500, 1000, 2000, 4000, 8000)]
    side = 10 * math.log10((((x[:, 0] - x[:, 1]) / 2) ** 2).mean() / ((mid ** 2).mean() + 1e-20) + 1e-12)
    print(f"{Path(f).stem:26} {whole:5.1f}  {m.max():5.1f}  {np.percentile(m, 10):5.1f}  {top:5.1f}  {side:5.1f} |" + "".join(f"{v:5.0f}" for v in octave) + f" | {10 * math.log10(p[hz > 8000].sum() / all + 1e-12):6.1f}", flush=True)
    if sheet:
        w, h, size = 1100, 120, 2048; hop = max(1, len(mid) // w); y = np.pad(mid, (size // 2, size)); win = np.hanning(size)
        s = 20 * np.log10(np.array([np.abs(np.fft.rfft(y[i * hop:i * hop + size] * win)) for i in range(w)]).T + 1e-7)[(np.geomspace(35, 15000, h) / rate * size).astype(int)]
        drawn.append((f, np.clip((s + 38) / 75, 0, 1)[::-1], m))
if sheet:
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (1100, 134 * len(drawn)), "black"); d = ImageDraw.Draw(img)
    for i, (f, s, m) in enumerate(drawn):
        img.paste(Image.fromarray((s ** 1.2 * 255).astype(np.uint8)), (0, i * 134 + 13)); d.text((0, i * 134), f"{Path(f).stem}   line: loudness of 0.4 s, -60 to 0 LUFS", fill="yellow")
        d.line([(k / len(m) * 1100, i * 134 + 133 - (max(v, -60) + 60) * 2) for k, v in enumerate(m)], fill="cyan")
    img.save(sheet)

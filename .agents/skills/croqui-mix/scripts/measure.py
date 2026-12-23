#!/usr/bin/env python3
"""Measure finished music. Needs NumPy and FFmpeg.

measure.py audio/*.mp3                          loudness, peaks, spectrum, form
measure.py song.wav --bpm 134                   for files without a tempo tag
measure.py song.mp3 --picture groove.png --start 104 --bars 2
measure.py --stems build/stems                  which channels the others cover
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess

import numpy as np

RATE = 48000
SIZE = 8192
OCTAVES = [31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 14000]


def ffmpeg(path, *args):
    return subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", path, *args],
                          capture_output=True, check=True)


def probe(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_format", "-of", "json", path])
    info = json.loads(out)["format"]
    tags = {k.lower(): v for k, v in info.get("tags", {}).items()}
    return float(info["duration"]), float(tags.get("tbpm", 0))


def blocks(path):
    """Yield stereo blocks so that long files stay out of memory."""
    command = ["ffmpeg", "-nostdin", "-v", "error", "-i", path,
               "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as source:
        while chunk := source.stdout.read(SIZE * 8 * 64):
            usable = len(chunk) // (SIZE * 8) * SIZE * 8
            if usable:
                yield np.frombuffer(chunk[:usable], np.float32).reshape(-1, SIZE, 2)


def loudness(path):
    log = ffmpeg(path, "-af", "ebur128=peak=true", "-f", "null", "-").stderr.decode()
    summary = log[log.rindex("Summary"):]
    return (float(re.search(r"I:\s+(\S+)", summary)[1]),
            float(re.search(r"Peak:\s+(\S+)", summary)[1]))


def spectrum(path):
    window = np.hanning(SIZE)
    power = np.zeros(SIZE // 2 + 1)
    side = total = 0
    for x in blocks(path):
        mid, wide = x.sum(2) / 2, (x[..., 0] - x[..., 1]) / 2
        power += (np.abs(np.fft.rfft(mid * window, axis=1)) ** 2).sum(0)
        side += float((wide ** 2).sum())
        total += float((mid ** 2).sum())
    f = np.fft.rfftfreq(SIZE, 1 / RATE)
    bands = [power[(f >= c / 2 ** .5) & (f < c * 2 ** .5)].sum() for c in OCTAVES]
    level = 10 * np.log10(np.array(bands) + 1e-20)
    return level - level.max(), 10 * np.log10(side / total + 1e-9)


def envelope(path, seconds, count, filters=()):
    """Level in dB for each consecutive span."""
    rate = 4000
    chain = ["-af", ",".join(filters)] if filters else []
    raw = ffmpeg(path, "-v", "error", *chain, "-ac", "1", "-ar", str(rate),
                 "-f", "f32le", "-").stdout
    x = np.frombuffer(raw, np.float32)
    edges = (np.arange(count + 1) * seconds * rate).astype(int)
    return np.array([10 * np.log10(np.mean(x[a:b] ** 2) + 1e-12) if b <= len(x) else -120
                     for a, b in zip(edges, edges[1:])])


def spans(quiet):
    """Quiet stretches of two beats or more, in bars. Lone beats between them count as quiet."""
    quiet = list(quiet)
    for i in range(1, len(quiet) - 2):
        if quiet[i - 1] and not quiet[i] and (quiet[i + 1] or quiet[i + 2]):
            quiet[i] = True
    start, found = None, []
    for beat, value in enumerate([*quiet, False]):
        if value and start is None:
            start = beat
        elif not value and start is not None:
            if beat - start >= 2:
                found.append((start / 4, beat / 4))
            start = None
    return found


def report(path, bpm, tail):
    duration, tagged = probe(path)
    bpm = bpm or tagged
    level, peak = loudness(path)
    bands, side = spectrum(path)
    lines = [f"{Path(path).name}",
             f"  {level:.1f} LUFS   true peak {peak:+.1f} dBTP   side {side:.1f} dB",
             "  Hz   " + "".join(f"{c:>7g}" for c in OCTAVES),
             "  dB   " + "".join(f"{b:7.0f}" for b in bands)]
    if not bpm:
        return "\n".join([*lines, "  Form needs --bpm"])
    bar = 240 / bpm
    bars = round((duration - tail) / bar)
    low = envelope(path, bar / 4, bars * 4, ("highpass=f=38", "lowpass=f=75", "lowpass=f=75"))
    clock = lambda b: "{}:{:02}".format(*divmod(int(b * bar), 60))
    gaps = [f"{a:g}-{b:g} ({clock(a)}-{clock(b)}, {100 * a / bars:.0f}%)"
            for a, b in spans(low < np.median(low) - 7)]
    phrases = envelope(path, bar * 8, bars // 8)
    lines += [f"  {bars} bars at {bpm:g} BPM",
              "  low end out: " + (", ".join(gaps) or "never"),
              "  every 8 bars: " + " ".join(f"{v:.0f}" for v in phrases)]
    return "\n".join(lines)


def picture(path, out, bpm, start, bars):
    """Log-frequency image, tilted toward pink, with a line on every beat or bar."""
    bpm = bpm or probe(path)[1]
    if not bpm:
        raise SystemExit("A picture needs --bpm")
    bar = 240 / bpm
    raw = ffmpeg(path, "-v", "error", "-ss", str(start * bar), "-t", str(bars * bar),
                 "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-").stdout
    x = np.frombuffer(raw, np.float32)
    columns, rows, size = 1400, 96, 4096 if bars > 16 else 2048
    edges = np.geomspace(35, 16000, rows + 1)
    f = np.fft.rfftfreq(size, 1 / RATE)
    first = np.searchsorted(f, edges[:-1])
    last = np.maximum(np.searchsorted(f, edges[1:]), first + 1)
    x = np.pad(x, (size // 2, size))
    window, image = np.hanning(size), np.zeros((rows, columns))
    hop = (len(x) - 1.5 * size) / columns
    for c in range(columns):
        at = int(c * hop)
        power = np.abs(np.fft.rfft(x[at:at + size] * window)) ** 2
        image[:, c] = [power[a:b].sum() for a, b in zip(first, last)]
    level = 10 * np.log10(image + 1e-9) + 1.8 * np.log2(edges[:-1] / 1000)[:, None]
    shade = np.clip((level - np.percentile(level, 99.8) + 60) / 60, 0, 1)[::-1]
    rgb = np.stack([np.clip(3 * shade - k, 0, 1) for k in range(3)], 2)
    rgb = (rgb * 255).astype(np.uint8).repeat(4, 0)
    marks = np.arange(0, bars, .25 if bars <= 8 else 8) * columns / bars
    rgb[:, marks.astype(int)] = [70, 130, 255]
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo",
                    "-pix_fmt", "rgb24", "-s", f"{columns}x{rows * 4}", "-i", "-",
                    "-frames:v", "1", out], input=rgb.tobytes(), check=True)


def stems(folder):
    """Compare each channel with the sum of the others, band by band."""
    size, hop = 2048, 1024
    f = np.fft.rfftfreq(size, 1 / RATE)
    edges = np.geomspace(90, 12000, 23)
    window = np.hanning(size)
    power = {}
    for path in sorted(Path(folder).glob("*.f32")):
        x = np.fromfile(path, np.float32)
        frames = np.lib.stride_tricks.sliding_window_view(x, size)[::hop]
        p = np.abs(np.fft.rfft(frames * window, axis=1)) ** 2
        power[path.stem] = np.stack([p[:, (f >= a) & (f < max(b, a + 24))].sum(1)
                                     for a, b in zip(edges, edges[1:])], 1)
    if len(power) < 2:
        raise SystemExit(f"Expected at least two channels in {folder}")
    total = sum(power.values())
    rows = []
    for name, own in power.items():
        level = own.sum(1)
        if level.max() < 1e-9:
            rows.append((-99, f"  {name:10} silent here"))
            continue
        sounding = level > level.max() * 1e-3
        ratio = 10 * np.log10((own + 1e-12) / (total - own + 1e-12))[sounding]
        best = np.median(ratio.max(1))
        band = np.median(edges[ratio.argmax(1)])
        rows.append((best, f"  {name:10} {best:+6.1f} dB near {band:5.0f} Hz, "
                           f"sounding {100 * sounding.mean():3.0f}% of the time"))
    print("Lead of each channel over the rest, in its clearest band")
    print("\n".join(text for _, text in sorted(rows, reverse=True)))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="*")
    parser.add_argument("--bpm", type=float, default=0, help="defaults to the file's tag")
    parser.add_argument("--tail", type=float, default=3, help="seconds after the last bar")
    parser.add_argument("--picture", metavar="PNG", help="draw one file as an image")
    parser.add_argument("--start", type=float, default=0, help="first bar of the picture")
    parser.add_argument("--bars", type=float, default=2, help="bars in the picture")
    parser.add_argument("--stems", metavar="DIR", help="folder of mono 48 kHz .f32 channels")
    args = parser.parse_args()
    if args.stems:
        stems(args.stems)
        return
    if not args.files:
        parser.error("name a file or use --stems")
    if args.picture:
        if len(args.files) != 1:
            parser.error("--picture takes one file")
        picture(args.files[0], args.picture, args.bpm, args.start, args.bars)
        return
    with ThreadPoolExecutor(max_workers=max(1, min(6, (os.cpu_count() or 2) - 2))) as pool:
        for text in pool.map(lambda f: report(f, args.bpm, args.tail), args.files):
            print(text, flush=True)


if __name__ == "__main__":
    main()

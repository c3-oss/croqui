#!/usr/bin/env python3
"""Look at a film without playing it, and check the finished file. Needs NumPy and FFmpeg.

reel.py sheet take.mov sheet.png                 a picture every 2 s with its time
reel.py sheet film.mp4 cut.png --from 34 --to 36 --every 0.1
reel.py sheet film.mp4 cuts.png --cuts cuts.txt  four pictures around every cut
reel.py check film.mp4 --chapters chapters.txt --cuts cuts.txt
                                                 format, colour, loudness, black, still and silent spans, clicks at cuts
reel.py loud mix.wav loud.wav --lufs -14         gain and limiter, measured again afterward
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys

import numpy as np

# Digits, colon and point as three columns of five bits, because many builds of FFmpeg have no drawtext.
DIGITS = {c: [int(v) for v in rows.split()] for c, rows in {
    "0": "31 17 31", "1": "0 31 0", "2": "29 21 23", "3": "21 21 31", "4": "7 4 31", "5": "23 21 29",
    "6": "31 21 29", "7": "1 1 31", "8": "31 21 31", "9": "23 21 31", ":": "0 10 0", ".": "0 16 0"}.items()}


def run(*command):
    return subprocess.run(command, capture_output=True, check=True)


def probe(path):
    out = run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path).stdout
    info = json.loads(out)
    first = lambda kind: next((s for s in info["streams"] if s["codec_type"] == kind), None)
    return float(info["format"]["duration"]), int(info["format"]["bit_rate"]), first("video"), first("audio")


def clock(t, parts=1):
    tenths = round(t * 10 ** parts)
    minutes, rest = divmod(tenths, 60 * 10 ** parts)
    return f"{minutes}:{rest / 10 ** parts:0{3 + parts if parts else 2}.{parts}f}"


def stamp(picture, text, size):
    """Write a time into the upper left corner, light on dark."""
    columns = [c for ch in text for c in [*DIGITS[ch], 0]]
    bits = np.array([[0, *((c >> row) & 1 for c in columns)] for row in [*range(5)]])
    bits = np.pad(bits, ((1, 1), (0, 0))).repeat(size, 0).repeat(size, 1)
    h, w = min(bits.shape[0], picture.shape[0]), min(bits.shape[1], picture.shape[1])
    picture[:h, :w] = np.where(bits[:h, :w, None], 255, 20)


def sheet(path, out, every, start, end, cuts, columns, width):
    duration, _, video, _ = probe(path)
    last = duration - 1 / 30
    times = np.arange(start, min(end or last, last) + 1e-6, every)
    if cuts:
        fps, columns, every = eval_rate(video["avg_frame_rate"]), 8, 0.01
        # Half a picture early, because the first one at or after the time is taken.
        times = [(round(t * fps) + n - 0.5) / fps for t in marks(cuts) for n in (-8, -1, 0, 8)]
        times = [t for t in times if 0 <= t <= last]
    height = round(width * video["height"] / video["width"] / 2) * 2

    def picture(t):
        raw = run("ffmpeg", "-nostdin", "-v", "error", "-ss", f"{t:.4f}", "-i", path, "-frames:v", "1",
                  "-vf", f"scale={width}:{height}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-").stdout
        if len(raw) != width * height * 3:
            return np.full((height, width, 3), (200, 0, 160), np.uint8)
        image = np.frombuffer(raw, np.uint8).reshape(height, width, 3).copy()
        stamp(image, clock(t, 2 if every < 0.1 else 1), max(2, width // 160))
        return image

    with ThreadPoolExecutor(2) as pool:
        pictures = list(pool.map(picture, times))
    gap = 4
    rows = -(-len(pictures) // columns)
    page = np.zeros((rows * (height + gap), min(columns, len(pictures)) * (width + gap), 3), np.uint8)
    for i, image in enumerate(pictures):
        y, x = i // columns * (height + gap), i % columns * (width + gap)
        page[y:y + height, x:x + width] = image
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                    "-s", f"{page.shape[1]}x{page.shape[0]}", "-i", "-", "-frames:v", "1", out],
                   input=page.tobytes(), check=True)
    print(f"{out}: {len(pictures)} pictures, {page.shape[1]}x{page.shape[0]}")


def loudness(path):
    """Integrated loudness, true peak and the short-term loudness every 100 ms."""
    log = run("ffmpeg", "-nostdin", "-hide_banner", "-i", path, "-vn", "-af", "ebur128=peak=true",
              "-f", "null", "-").stderr.decode()
    summary = log[log.rindex("Summary"):]
    curve = [float(v) for v in re.findall(r"\bS:\s*(-?[\d.]+)", log[:log.rindex("Summary")])]
    find = lambda name: float(re.search(rf"{name}:\s+(\S+)", summary)[1])
    return find("I"), find("Peak"), curve


def moov_first(path):
    with open(path, "rb") as f:
        while len(head := f.read(8)) == 8:
            size, kind = int.from_bytes(head[:4], "big"), head[4:]
            if kind in (b"moov", b"mdat"):
                return kind == b"moov"
            if size == 1:
                size = int.from_bytes(f.read(8), "big") - 8
            if size < 8:
                return False
            f.seek(size - 8, 1)
    return False


def seconds(text):
    value = 0
    for part in text.split(":"):
        value = value * 60 + float(part)
    return value


def marks(path):
    """The times at which lines begin: 0:18 or 18.25, a name may follow."""
    found = (re.match(r"\s*((?:\d+:)*\d+(?:\.\d+)?)(?:\s|$)", line) for line in Path(path).read_text().splitlines())
    return [seconds(m[1]) for m in found if m]


def clicks(path, cuts):
    """How far the greatest step of the sound within 10 ms of a cut stands above those of the 400 ms around, in dB."""
    raw = run("ffmpeg", "-nostdin", "-v", "error", "-i", path, "-vn", "-f", "f32le", "-ac", "2", "-ar", "48000", "-").stdout
    steps = np.abs(np.diff(np.frombuffer(raw, np.float32).reshape(-1, 2), axis=0)).max(1)
    for t in cuts:
        c = round(t * 48000)
        near = steps[max(0, c - 480):c + 480]
        around = np.concatenate([steps[max(0, c - 9600):max(0, c - 480)], steps[c + 480:c + 9600]])
        if len(near) and len(around):
            yield t, 20 * np.log10(max(near.max(), 1e-6) / max(around.max(), 1e-6))


def chapters(path, duration):
    """The rules of YouTube for times in a description."""
    times = [seconds(m[1]) for line in Path(path).read_text().splitlines()
             if (m := re.match(r"\s*((?:\d+:)?\d{1,2}:\d\d)\s+\S", line))]
    faults = []
    if len(times) < 3:
        faults.append(f"{len(times)} chapters, at least 3 are needed")
    if times[:1] != [0]:
        faults.append("the first chapter begins at 0:00")
    for a, b in zip(times, [*times[1:], duration]):
        if b - a < 10:
            faults.append(f"the chapter at {clock(a, 0)} lasts {b - a:.0f} s, at least 10 are needed")
    return times, faults


def check(path, notes, cuts, lufs, peak, still):
    duration, rate, video, audio = probe(path)
    faults = []
    want = lambda right, text: right or faults.append(text)
    fps = eval_rate(video["avg_frame_rate"])
    print(f"{Path(path).name}: {video['width']}x{video['height']}, {fps:g} pictures a second, "
          f"{video['codec_name']} {video['pix_fmt']}, {clock(duration)}, {rate / 1e6:.0f} Mbit/s, "
          f"{Path(path).stat().st_size / 1e6:.0f} MB")
    want(video["r_frame_rate"] == video["avg_frame_rate"], f"uneven rate: {video['r_frame_rate']} and {video['avg_frame_rate']}")
    want(video["pix_fmt"] in ("yuv420p", "yuvj420p"), f"pixels are {video['pix_fmt']}, players expect yuv420p")
    want(moov_first(path), "the index is at the end of the file: -movflags +faststart")
    for name, right in (("color_space", "bt709"), ("color_primaries", "bt709"), ("color_transfer", "bt709"), ("color_range", "tv")):
        want(video.get(name) == right, f"{name} is {video.get(name, 'not set')}, wanted {right}")

    log = run("ffmpeg", "-nostdin", "-hide_banner", "-i", path, "-an", "-vf",
              f"scale=480:-2,blackdetect=d=0.2:pix_th=0.06,freezedetect=n=0.0003:d={still}", "-f", "null", "-").stderr.decode()
    black = [(float(a), float(b)) for a, b in re.findall(r"black_start:(\S+) black_end:(\S+)", log)]
    starts = [float(v) for v in re.findall(r"freeze_start: (\S+)", log)]
    ends = [float(v) for v in re.findall(r"freeze_end: (\S+)", log)]
    frozen = list(zip(starts, [*ends, duration]))
    line = lambda spans: ", ".join(f"{clock(a)} to {clock(b)}" for a, b in spans) or "none"
    print(f"  black: {line(black)}\n  still: {line(frozen)}")

    if audio is None:
        faults.append("no sound")
    else:
        print(f"  sound: {audio['codec_name']}, {audio['sample_rate']} Hz, {audio['channels']} channels")
        want(audio["sample_rate"] == "48000", f"sound at {audio['sample_rate']} Hz, wanted 48000")
        want(audio["channels"] == 2, f"{audio['channels']} channels, wanted 2")
        off = float(audio.get("duration", duration)) - float(video.get("duration", duration))
        want(abs(off) < 0.1, f"sound and picture differ by {off:+.2f} s in length")
        level, top, curve = loudness(path)
        print(f"  {level:.1f} LUFS, true peak {top:+.1f} dBTP")
        want(abs(level - lufs) <= 1, f"{level:.1f} LUFS, wanted {lufs:g} within 1")
        want(top <= peak + 0.05, f"true peak {top:+.1f} dBTP, wanted {peak:g} at most")
        if curve:
            print("  loudness every 10 s: " + " ".join(f"{max(v, -99):.0f}" for v in curve[99::100]))
        hush = run("ffmpeg", "-nostdin", "-hide_banner", "-i", path, "-vn", "-af", "silencedetect=n=-60dB:d=0.3",
                   "-f", "null", "-").stderr.decode()
        a = [max(0, float(v)) for v in re.findall(r"silence_start: (\S+)", hush)]
        b = [float(v) for v in re.findall(r"silence_end: (\S+)", hush)]
        print(f"  silent: {line(list(zip(a, [*b, duration])))}")
        if cuts:
            loudest = [(t, over) for t, over in clicks(path, marks(cuts)) if over > 3]
            print("  clicks at cuts: " + (", ".join(f"{clock(t, 2)} {over:+.0f} dB" for t, over in loudest) or "none"))

    if notes:
        times, wrong = chapters(notes, duration)
        print(f"  chapters: {len(times)}")
        faults += wrong
    for fault in faults:
        print(f"fault: {fault}")
    print(f"{len(faults)} faults" if faults else "no faults")
    return bool(faults)


def eval_rate(text):
    a, b = text.split("/")
    return int(a) / max(int(b), 1)


def loud(path, out, lufs, peak):
    """One gain for the whole film, then a limiter at four times the rate, so that peaks between samples count."""
    level, _, _ = loudness(path)
    if level < -69:
        raise SystemExit(f"{path} is silent")
    gain = lufs - level
    for _ in range(4):
        chain = (f"volume={gain:.2f}dB,aresample=192000,"
                 f"alimiter=limit={10 ** ((peak - 0.3) / 20):.4f}:attack=5:release=80:level=false,aresample=48000")
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", path, "-vn", "-af", chain, "-c:a", "pcm_s24le", out)
        now, top, _ = loudness(out)
        if abs(now - lufs) < 0.2:
            break
        gain += lufs - now
    print(f"{out}: {level:.1f} to {now:.1f} LUFS with {gain:+.1f} dB, true peak {top:+.1f} dBTP")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    jobs = parser.add_subparsers(dest="job", required=True)
    a = jobs.add_parser("sheet", help="pictures with their times on one page")
    a.add_argument("film")
    a.add_argument("out")
    a.add_argument("--every", type=float, default=2, help="seconds between two pictures")
    a.add_argument("--from", type=float, default=0, dest="start")
    a.add_argument("--to", type=float, default=0, dest="end")
    a.add_argument("--cuts", help="text with the time of a cut at the start of each line")
    a.add_argument("--columns", type=int, default=5)
    a.add_argument("--width", type=int, default=384, help="pixels of one picture")
    b = jobs.add_parser("check", help="ends with 1 when something is wrong")
    b.add_argument("film")
    b.add_argument("--chapters", help="text with lines such as 0:18 Halfway")
    b.add_argument("--cuts", help="text with the time of a cut at the start of each line")
    b.add_argument("--still", type=float, default=0.5, help="seconds without motion that are listed")
    c = jobs.add_parser("loud", help="brings a mix to a loudness")
    c.add_argument("sound")
    c.add_argument("out")
    # AAC adds up to 0.8 dB of true peak, so the mix stays lower than the film may be.
    for job, peak in ((b, -1), (c, -2)):
        job.add_argument("--lufs", type=float, default=-14)
        job.add_argument("--peak", type=float, default=peak, help=f"highest true peak, dBTP, usually {peak}")
    args = parser.parse_args()
    if args.job == "sheet":
        sheet(args.film, args.out, args.every, args.start, args.end, args.cuts, args.columns, args.width)
    elif args.job == "check":
        sys.exit(check(args.film, args.chapters, args.cuts, args.lufs, args.peak, args.still))
    else:
        loud(args.sound, args.out, args.lufs, args.peak)


if __name__ == "__main__":
    main()

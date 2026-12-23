"""Render the scores, check the PCM files and package a local listening copy."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import tempfile
from typing import NamedTuple
import wave

SYNTH = Path("build/maschinen")
MIX = Path("build/mix")
AUDIO = Path("audio")
SCORE = Path("score")  # what the players read
REEL = Path("build/mix.wav")  # kept for the film
ALBUM = "Große Maschinen"
RATE = 48000


class Track(NamedTuple):
    number: int
    title: str
    bpm: float
    bars: int

    @property
    def name(self):
        return f"{self.number:02} - {self.title}"

    def frames(self, bars, tail=0):
        return int(RATE * (240 / self.bpm * bars + tail))


def catalog():
    rows = subprocess.check_output([SYNTH, "list"], text=True).splitlines()
    tracks = [Track(int(n), title, float(bpm), int(bars))
              for n, title, bpm, bars in (row.split("\t") for row in rows)]
    if not tracks or len({t.title for t in tracks}) != len(tracks):
        raise ValueError("Expected distinct titles")
    return tracks


def verify(path, expected=None):
    with wave.open(str(path), "rb") as pcm:
        length = pcm.getnframes()
        if pcm.getparams()[:3] != (2, 3, RATE) or abs(length - (expected or length)) > 1:
            raise ValueError(f"Unexpected PCM format or length in {path}")
        edges = pcm.readframes(1)
        pcm.setpos(length - 1)
        edges += pcm.readframes(1)
        if any(edges):
            raise ValueError(f"Nonzero boundary in {path}")
        return length


def encode(source, title, tags=(), chapters=None):
    inputs = ["-i", source]
    if chapters:
        inputs += ["-i", chapters, "-map_chapters", "1"]
    meta = [f"title={title}", f"album={ALBUM}", "genre=Techno", "date=2026", *tags]
    dest = source.with_suffix(".mp3")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs,
                    "-c:a", "libmp3lame", "-b:a", "320k",
                    *(x for m in meta for x in ("-metadata", m)), dest], check=True)
    return dest


def chapters(path, marks, end):
    """Write chapter metadata from (frame, title) pairs."""
    stops = [frame for frame, _ in marks[1:]] + [end]
    with path.open("w", encoding="utf-8") as meta:
        print(";FFMETADATA1", file=meta)
        for (frame, title), stop in zip(marks, stops):
            print("[CHAPTER]", f"TIMEBASE=1/{RATE}", f"START={frame}",
                  f"END={stop}", f"title={title}", sep="\n", file=meta)
    return path


def sampler(tracks, folder):
    reel = folder / "sampler.wav"
    marks, start = [], 0
    with wave.open(str(reel), "wb") as out:
        out.setparams((2, 3, RATE, 0, "NONE", ""))
        for t in tracks:
            with wave.open(str(folder / f"{t.number}-excerpt.wav"), "rb") as clip:
                frames = clip.getnframes()
                out.writeframesraw(clip.readframes(frames))
            marks.append((start, t.title))
            start += frames
    meta = chapters(folder / "sampler.ffmeta", marks, start)
    encode(reel, f"{ALBUM} - Preview", chapters=meta).replace(AUDIO / f"{ALBUM} - Preview.mp3")


def blurb(mix):
    """The video's description. YouTube turns the times into chapters."""
    times = [f"{int(t['start'] // 60)}:{int(t['start'] % 60):02} {t['title']}" for t in mix["tracks"]]
    return "\n".join([mix["title"], "", *times, "",
                      "Every sound is synthesized in C++, with no samples.",
                      "https://github.com/c3-oss/croqui", ""])


def continuous(tracks, folder, keep):
    wav, plan, look = folder / "mix.wav", folder / "mix.json", folder / "mix.bin"
    subprocess.run([MIX, wav, plan, look], check=True)
    frames = verify(wav)
    mix = json.loads(plan.read_text(encoding="utf-8"))
    if [t["title"] for t in mix["tracks"]] != [t.title for t in tracks]:
        raise ValueError("Expected every track in running order")
    if abs(mix["seconds"] * RATE - frames) > 1:
        raise ValueError("The mix and its score file differ in length")
    if keep:
        marks = [(round(t["start"] * RATE), t["title"]) for t in mix["tracks"]]
        meta = chapters(folder / "mix.ffmeta", marks, frames)
        encode(wav, mix["title"], chapters=meta).replace(AUDIO / f"{mix['title']}.mp3")
        plan.replace(SCORE / plan.name)
        look.replace(SCORE / look.name)
        wav.replace(REEL)
        (AUDIO / "youtube.txt").write_text(blurb(mix), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["check", "ep", "mix", "preview", "wav"])
    action = parser.parse_args().action
    tracks = catalog()
    if action != "check":
        AUDIO.mkdir(exist_ok=True)
        SCORE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir="build") as tmp:
        folder = Path(tmp)

        def produce(t):
            full, excerpt = folder / f"{t.number}.wav", folder / f"{t.number}-excerpt.wav"
            notes, look = folder / f"{t.number}.json", folder / f"{t.number}.bin"
            subprocess.run([SYNTH, str(t.number), full, excerpt], check=True,
                           env={**os.environ, "MASCHINEN_SCORE": str(notes), "MASCHINEN_SPECTRUM": str(look)})
            verify(full, t.frames(t.bars, 3))
            verify(excerpt, t.frames(16))
            if action == "ep":
                tags = (f"track={t.number}/{len(tracks)}", f"TBPM={t.bpm:g}")
                encode(full, t.title, tags).replace(AUDIO / f"{t.name}.mp3")
                notes.replace(SCORE / notes.name)
                look.replace(SCORE / look.name)
            if action == "wav":
                full.replace(AUDIO / f"{t.name}.wav")
            else:
                full.unlink()

        if action == "mix":
            return continuous(tracks, folder, keep=True)

        with ThreadPoolExecutor(max_workers=max(1, min(7, (os.cpu_count() or 2) - 1))) as pool:
            jobs = [pool.submit(produce, t) for t in tracks]
            if action == "check":
                jobs.append(pool.submit(continuous, tracks, folder, keep=False))
            for job in jobs:
                job.result()
        if action in ("ep", "preview"):
            sampler(tracks, folder)
        if action == "ep":
            playlist = "".join(f"{t.name}.mp3\n" for t in tracks)
            (AUDIO / f"{ALBUM}.m3u8").write_text(playlist, encoding="utf-8")


if __name__ == "__main__":
    main()

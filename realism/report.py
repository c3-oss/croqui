"""Compare lighting and motion with the paired frames from the Poente walk."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent


def rgb(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.float32)


def report(frames):
    def read(name):
        return rgb(frames / f"{name}.png")

    def motion(name, stop):
        last = read(f"{name}08")
        changes = []
        for i in range(9, stop):
            frame = read(f"{name}{i:02d}")
            changes.append(np.abs(frame - last).mean())
            last = frame
        return np.mean(changes)

    for shot in ("room05", "street11", "grass24", "pan06"):
        image = read(shot)
        for version in ("before", "after"):
            ref = rgb(HERE / f"{shot}-{version}.png")
            if ref.shape == image.shape:
                diff = np.abs(image - ref).mean()
                print(f"{shot} vs {version} {diff:.2f}")
    print(f"Grass with wind {motion('grass', 40):.3f}")
    if (frames / "still31.png").exists():
        print(f"Grass at fixed time {motion('still', 32):.3f}")
    streaks = 0
    for i in range(4, 64):
        frame = read(f"pan{i:02d}")
        sky = frame[:int(frame.shape[0] * 0.3)]
        if (sky.min(axis=2) > 235).any():
            streaks += 1
    print(f"Sky frames above threshold {streaks}/60")
    print(f"Street cut {np.abs(read('street00') - read('street11')).mean():.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path)
    report(parser.parse_args().frames)

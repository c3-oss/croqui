"""Render a fixed walk in Poente and compare it with the reference frames."""

import argparse
import base64
import math
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent


def capture(folder, url, browser_path, lighting=False):
    from playwright.sync_api import sync_playwright

    folder.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=browser_path, args=[
            "--enable-unsafe-webgpu", "--enable-features=Vulkan",
            "--ignore-gpu-blocklist", "--use-angle=vulkan", "--use-gl=angle",
            "--disable-vulkan-surface", "--disable-dev-shm-usage",
        ])
        page = browser.new_page(viewport={"width": 960, "height": 540})
        # Keep the development controls and run the clock ourselves.
        page.add_init_script("""
            const raf = window.requestAnimationFrame
            window.requestAnimationFrame = cb => cb.name === 'tick' ? 0 : raf(cb)
        """)
        page.goto(url)
        page.wait_for_function("window.poente !== undefined", timeout=180000)
        print(browser.version, page.locator("canvas").first.get_attribute("data-backend"))

        def frame(name, i, pose, reset=False):
            encoded = page.evaluate("""async ([pose, dt]) => {
                const { player, draw, view } = window.poente
                if (pose) {
                    const [x, z, yaw, pitch] = pose
                    Object.assign(player, {x, z, yaw, pitch})
                }
                draw(dt)
                const png = document.querySelector('canvas').toDataURL()
                await view.ready()
                return png.split(',')[1]
            }""", [pose, 0 if reset else 1 / 24])
            (folder / f"{name}{i:02d}.png").write_bytes(base64.b64decode(encoded))

        for name, pose, count in [
            ("room", None, 6),
            ("street", [-3, 9.1, -2.32, 0], 12),
            ("grass", [44, 8.64, 0, -0.7], 40),
            ("sun", [-31, 10.5, 2.19, 0.19], 8),
            ("square", [40, 10.5, -1.57, 0.3], 8),
        ]:
            for i in range(count):
                frame(name, i, pose, i == 0 and name not in ("room", "street"))
        for i in range(64):
            t = min(1, max(0, (i - 8) / 40))
            yaw = -0.25 - 0.66 * (1 - math.cos(math.pi * t))
            frame("pan", i, [40, 10.5, yaw, 0.45], i == 0)
        if lighting:
            for i in range(32):
                frame("still", i, [44, 8.64, 0, -0.7], True)
            for shot, pose, count in [
                ("porch", [1.15, 14.35, math.pi, 0.15], 8),
                ("dining", [3, 19.2, math.pi, -0.12], 8),
                ("bed", [-13, 1.44, 0, -0.12], 8),
                ("lamp", [0.7, -0.78, -0.2, 0.06], 12),
                ("off", [0.7, -0.78, -0.2, 0.06], 12),
            ]:
                if shot == "off":
                    page.evaluate("poente.states[0].lamp = false")
                for i in range(count):
                    frame(shot, i, pose, i == 0 and shot != "off")
            page.evaluate("poente.states[0].lamp = true")
            for i in range(96):
                a = (1 - math.cos(min(1, i / 53) * math.pi)) / 2
                if i in (56, 76):
                    page.evaluate("on => poente.states[0].lamp = on", i == 76)
                frame("walk", i, [1.06 - 0.26*a, 2.28 - 3.18*a,
                                  0.405 - 0.62*a, -0.066 + 0.115*a], i == 0)
        browser.close()


def rgb(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.float32)


def difference(a, b):
    return np.abs(a - b).mean()


def report(folder):
    for shot in ["grass24", "pan06", "street00"]:
        image = rgb(folder / f"{shot}.png")
        for state in ["before", "after"]:
            reference = rgb(HERE / f"{shot}-{state}.png")
            print(f"{shot} vs {state} {difference(image, reference):.2f}")
    previous = rgb(folder / "grass08.png")
    changes = []
    for i in range(9, 40):
        current = rgb(folder / f"grass{i:02d}.png")
        changes.append(difference(current, previous))
        previous = current
    print(f"Grass {np.mean(changes):.2f}")
    bright = 0
    for i in range(4, 64):
        image = rgb(folder / f"pan{i:02d}.png")
        sky = image[:int(image.shape[0] * 0.3)]
        if (sky.min(axis=2) > 235).any():
            bright += 1
    print(f"Pan {bright}/60")
    cut = difference(rgb(folder / "street00.png"), rgb(folder / "street11.png"))
    print(f"Street {cut:.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--url")
    parser.add_argument("--browser")
    parser.add_argument("--lighting", action="store_true")
    args = parser.parse_args()
    if args.url:
        capture(args.folder, args.url, args.browser, args.lighting)
    report(args.folder)

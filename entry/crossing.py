"""Measure frame starts on a walk with the regular input and animation loop."""

import argparse
import csv
from pathlib import Path
from playwright.sync_api import sync_playwright

observer = """() => {
    const {player, view} = poente
    const draw = view.draw.bind(view)
    const start = performance.now()
    window.framesLog = []
    view.draw = (dt) => {
        const t = performance.now()
        draw(dt)
        framesLog.push([Math.round(t-start), +player.z.toFixed(3),
                        Math.round(performance.now()-t), view.renderer.domElement.width])
    }
    Object.assign(player, {x:1.97, z:1.8, yaw:Math.PI, pitch:0})
}"""


def crossing(page, url):
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_function("window.poente", timeout=120000)
    print(page.locator('canvas').get_attribute('data-backend'))
    page.evaluate(observer)
    page.locator('#enter').click()
    page.wait_for_function("framesLog.length >= 10", timeout=45000)
    page.keyboard.press('e')
    page.wait_for_function("poente.states[0].angle > 1.5", timeout=20000)
    page.keyboard.down('w')
    page.wait_for_function("poente.player.z >= 8.3", timeout=20000)
    page.keyboard.up('w')
    page.wait_for_timeout(250)
    return page.evaluate("framesLog")


def save(rows, path):
    pairs = list(zip(rows, rows[1:]))
    with path.open('w', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(['start_ms', 'z_m', 'submit_ms', 'width_px', 'until_next_ms'])
        for a, b in pairs:
            writer.writerow([*a, b[0]-a[0]])
    peak = max(b[0]-a[0] for a, b in pairs if 2.9 < a[1] < 3.7)
    print(f"{path} — max interval at door {peak} ms, final width {rows[-1][-1]} px")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url')
    parser.add_argument('csv', type=Path)
    parser.add_argument('--vulkan', action='store_true')
    args = parser.parse_args()
    flags = ['--disable-dev-shm-usage']
    if args.vulkan:
        flags.extend(['--enable-features=Vulkan', '--ignore-gpu-blocklist',
                      '--use-angle=vulkan', '--use-gl=angle', '--disable-vulkan-surface',
                      '--disable-software-rasterizer', '--enable-unsafe-webgpu'])
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=flags)
        page = browser.new_page(viewport={'width': 960, 'height': 540})
        save(crossing(page, args.url), args.csv)
        browser.close()

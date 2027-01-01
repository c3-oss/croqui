# Poente rendering checks

The paired frames and silent clips record the camera path below, first at
`c172a53` and then with the rendering changes in `13a6fb1`. The reference
browser was Chromium 161 with WebGPU on an RTX A4000, at 960 × 540 and
device pixel ratio 1. The clips show the original on the left.

| Clip | Look for | Playback |
| --- | --- | --- |
| [Grass](grass.mp4) | Contact shadows between blades, in a 2× crop | 8 fps |
| [Jacarandas](sky.mp4) | A bright stripe crossing the sky and trails behind branches | 20 fps |
| [Street](street.mp4) | The first frame after leaving the room | 4 fps |

## Repeat on another revision

Run `npm ci && npm run dev` in that revision's Poente directory. In this
worktree, use Python 3.12 with Playwright, Pillow and NumPy.

```sh
python -m pip install playwright pillow numpy
python -m playwright install chromium
python check.py captures --url http://localhost:5173
```

With no URL, the script reads an existing directory of frames. Use
`--browser /path/to/chromium` to select a local executable. It prints the
backend, the mean absolute difference from both reference images at three
points, the successive-frame difference over grass, the change across the
street cut and the number of frames with a bright line in the upper sky.
These are comparisons for the specified shots. Look at the frames as well,
especially when changing browser or graphics hardware.

| Measure | Before | After |
| --- | ---: | ---: |
| Grass, RGB change per frame in 8-bit values | 1.83 | 0.36 |
| Pan, frames with near-white pixels in the upper 30% | 50/60 | 0/60 |
| Street, RGB difference from frame 1 to frame 12 | 20.91 | 5.04 |

The simulation steps at 24 Hz. The camera pauses at the lookout and by the
bandstand before the final pan. Frame numbers start at zero. The path uses
the development controls to drive the same renderer in both revisions.

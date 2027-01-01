# Poente • first walk

Reference route from the living room to the street, at a 960 × 540 viewport.
The original revision was `a8216aa`. The first set of measurements was made
while preparing `6e1512f`. The final revision is `900501c`. Repeat on the same
GPU and browser for each pair. Driver caches, device speed and network access
can change absolute times, especially on the first run.

## Keyboard run

Use the development server of each checkout or build with Vite's development
camera hooks enabled. Use the same mode for both. The saved runs used local
unminified builds with `import.meta.env.DEV` set to true, Chromium, WebGPU and
an RTX 2000 Ada. In each run the camera starts at x 1.97, z 1.8 and faces the
door. The script enters the room, waits for ten draws, presses E, waits until
the door opens and holds W through the doorway. Movement, rendering and
resolution adjustment use the regular animation loop.

```sh
python -m pip install playwright==1.66.1
python -m playwright install chromium
python crossing.py http://localhost:5173/ local.csv --vulkan
```

Omit the Vulkan option for the default browser backend. Check the reported
backend. The trace stores millisecond timestamps of draw starts relative to
the start of the test, the camera's z position in metres, synchronous
submission time, actual drawing buffer width and time to the next draw.
Compute the largest interval for draws that start at 2.9 < z < 3.7. The
threshold is z = 3.26. These intervals include scheduling and GPU backpressure.
They do not measure display scanout. The last sample has no successor.

| Run | Before | After |
| --- | --- | --- |
| First walk with the original resolution policy | [CSV](walk-initial-before.csv) | [CSV](walk-initial-after.csv) |
| Walk with the final changes | [CSV](walk-before.csv) | [CSV](walk-after.csv) |

## Fixed camera measurements

[Samples](samples.csv) come from a separate single-frame probe. Pause the
automatic animation loop, warm the starting view with three draws and set the
player to x 1.97, yaw π, pitch 0. Use these z positions in order.

```
1.8  2.1  2.34  2.68  3.1  3.25  3.27  3.5  4  4.9  6.3  7.7  9.1
```

Set the first door angle to min(1.665, 0.7 × step index). Time draw(1/30)
through the end of view.ready() on WebGPU or a one-pixel readback on WebGL 2.
Count new render pipelines or GL program links during each step, and HTTP
resource entries since the end of loading. Turn at the end, return to the
start, and repeat. The first crossing is `out0.06`, the second exit is
`out1.06`. The first and second runs are the original and the first correction.
The repeat and final pairs wait for the next animation frame before starting
each timer. Each pair uses separate browser launches. The software WebGL 2
comparison used 640 × 360 on a CPU. It serves to check linking and uploads.

## Picture checks

Compare the two loading states, button layout and the placement of window
light, plaster weathering, shutters and door panels. Touch captures use a
390 × 844 emulated viewport. The room, street and porch use the same poses
on each side of the comparison. These pictures and the [silent walk](walk.mp4)
were captured before the last adaptive resolution change, with resolution fixed.
The walk consists of 96 frames rendered one at a time and encoded at 24 fps.
Use it for visibility and shadow continuity. Use the CSVs for elapsed time.

## Timing summary

| Pair | Local startup (s) | Fixed draw at the first crossing (ms) | Peak keyboard interval near the door (ms) |
| --- | ---: | ---: | ---: |
| First device, initial runs | 8.80 → 9.20 | 5,573.6 → 38.3 | 1,367 → 34 |
| First device, repeat | 5.34 → 8.89 | 1,479.3 → 35.9 | — |
| Second device, final pair | 7.11 → 12.91 | 1,995 → 73.7 | 7,183 → 84 |
| CPU fallback | 30.36 → 51.15 | 23,699.7 → 924.7 | — |

The first pair included an extra loading screenshot on the changed build.
On the second device both walks used an 816 px wide buffer when crossing the
threshold. By the end both had reduced detail to about 55% of viewport width.
The final controller still lowers resolution when draws consistently take
more than 36 ms. For a deterministic check of the stable 30 fps case, run
the resolution test in the piece. Run `python plot.py > walk.svg` in this
directory to recreate the step chart. Each horizontal segment shows the
time until the next draw start at the previous camera position.

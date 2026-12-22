---
name: croqui-perihelion
description: Use when editing or debugging perihelion's Metal scenes, Breu score, C++ synthesis, interactive playback or audiovisual sync.
---

# Develop perihelion

Work in `2026-12-12-perihelion/`. The app, renderer and offline export share
the same two-minute timeline.

- `Source/Breu.cpp` synthesizes Breu at 144 BPM and writes one kick accent
  per sixteenth note to `Breu.grid`. `Source/Sound.hpp` holds the sample
  rate, duration and DSP helpers.
- `Source/Soundtrack.swift` maps bar boundaries to eight movements. Its
  visual clock assigns each movement 15 units, while beats follow real
  playback time. `Source/Player.swift` uses the score's tempo for the delay.
- `Source/Renderer.swift` combines `Solar.metal` and `Breu.metal` in one
  library. Keep the Swift and Metal `Frame` layouts aligned. Breu groups
  16 beats per phrase for 18 phrases per loop.

Run `make check` on Apple Silicon with an active desktop. Inspect the
transition at 60 seconds, the return of Breu's kick at bar 40 and the loop
at 120 seconds. A quick preview uses the app's BGRA output from this folder.

```sh
make app
perihelion.app/Contents/MacOS/perihelion --still 1280 720 61.3 |
  ffmpeg -v error -f rawvideo -s 1280x720 -pix_fmt bgra -i - -frames:v 1 -y .build/frame.png
```

`make movie` writes a full 4K60 Breu render to `perihelion-breu.mp4`.
Run it only for a requested export.

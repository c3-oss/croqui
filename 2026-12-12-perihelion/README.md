# `perihelion`

> 12 December 2026 · two minutes · eight movements · stereo

**[Watch on YouTube ↗][video]** · Interactive edition for Apple Silicon

[![Three frames from Breu, a green wire mesh, black ink crossing a red sun and a blue metallic spiral.](art/studies.jpg)][video]

[video]: https://youtu.be/lnOJUyAzIps

At perihelion, a body in orbit comes closest to the Sun. Here the camera
moves so close that the orbit becomes a tunnel. Halfway through, the kick
falls away. A black ribbon crosses a red disc on a field of halftone dots.

**Breu**, the 144 BPM techno score, drives both the recording and the live
piece. A five-step percussion figure shifts against the four-beat pulse.

> **Playback note** &nbsp; The app starts with sound and loops continuously.
> The piece includes pulsing lights, high-contrast patterns and fast camera motion.


## Run

Use an Apple Silicon Mac running macOS 14 or later, Xcode with its command
line tools, and FFmpeg on your path. Homebrew users can install FFmpeg with
`brew install ffmpeg`. Run these commands inside this directory.

```sh
make check
make run
```

The first build synthesizes Breu, bundles the shaders and signs
`perihelion.app` locally. Subsequent runs can launch that app directly.
The menus and movement names are in Portuguese.


## Play

| Input | Effect |
| --- | --- |
| Move the pointer | Shift the camera to reveal depth between layers |
| Hold and drag | Move closer, rotate the sculpture, pan the sound and filter its echoes |
| Release | Return to the scored motion and mix |
| Space · M · F | Pause or resume · mute or unmute · toggle full screen |
| ← · → | Jump to the previous or next movement |
| 1–8 | Select Umbra, Maré, Dobra, Queda, Tinta, Colisão, Fusão or Retorno |
| R · Esc | Restart · leave full screen or close the window |


## How it works

The [C++ synthesizer](Source/Breu.cpp) generates 48 kHz, 24-bit stereo
audio and writes each kick's strength into a grid. The
[playback clock](Source/Soundtrack.swift) maps the score's 72 bars onto
eight movements of different lengths.

The [Metal renderer](Source/Renderer.swift) measures three frequency bands
and uses the audio playhead to animate a 1,024 × 256 mesh and 262,144
particles. [Breu](Source/Breu.metal) adds 1,152 moving solids, a Bayer
matrix and halftone screens to the [rendering passes](Source/Solar.metal).
It changes patterns every four bars, for 18 passages in one loop.

The live renderer targets 60 frames per second and uses the display's
available headroom for highlights. The offline renderer samples the same
timeline at fixed intervals with the pointer centered.


## Build and verify

| Command | Result |
| --- | --- |
| `make app` | Build and sign `perihelion.app` |
| `make run` | Build and open the interactive piece |
| `make check` | Test the GPU output, parallax, timing, movement jumps, echoes and looping in a muted window |
| `make movie` | Render Breu to `perihelion-breu.mp4` at 3840 × 2160 and 60 fps |

The checks use Metal and a logged-in desktop session. Movie export uses
FFmpeg's `hevc_videotoolbox` and `aac_at` encoders and writes about 1 GB.

[![Breu's opening eclipse, a black disc surrounded by a spiral of red light.](art/cover.jpg)][video]

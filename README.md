[![Latest video][watch-shield]][perihelion-video]
[![Last commit][commit-shield]][history]

# `croqui`

> a sketchbook for experiments in image, sound and other media

> **croqui** &nbsp;*Portuguese, noun*
> A quick sketch that captures the shape of an idea.

[![A luminous red ribbon folds over a dark sun. Watch perihelion on YouTube.](2026-12-12-perihelion/art/cover.jpg)][perihelion-video]

**[perihelion][perihelion]** · 12 December 2026 · [Watch on YouTube ↗][perihelion-video]

What happens to an orbit when the kick drum drops out? At the one-minute
mark in *perihelion*, a tunnel of light flattens into a sheet of ink.
In the live piece, moving your hand shifts the camera. Dragging it turns
the sculpture and bends the echoes.

[watch-shield]: https://img.shields.io/badge/YouTube-perihelion-CC0000?logo=youtube&style=flat-square
[commit-shield]: https://img.shields.io/github/last-commit/c3-oss/croqui?logo=github&style=flat-square
[history]: https://github.com/c3-oss/croqui/commits/master/
[grosse-maschinen]: 2026-12-23-grosse-maschinen/
[grosse-maschinen-live]: https://c3-oss.github.io/croqui/2026-12-23-grosse-maschinen/viewer/
[perihelion]: 2026-12-12-perihelion/
[perihelion-video]: https://youtu.be/lnOJUyAzIps


## Works

| Date | Piece | Medium | Recording |
| --- | --- | --- | --- |
| 2026-12-23 | [`große-maschinen`][grosse-maschinen] | Driving, hypnotic techno EP with a control room that reads the score and the sound | [Play in the browser · 22 min][grosse-maschinen-live] |
| 2026-12-12 | [`perihelion`][perihelion] | Real-time 3D animation and 144 BPM techno | [YouTube · 2 min][perihelion-video] |


## Inside the sketchbook

Each piece lives in a dated directory, `YYYY-MM-DD-slug/`. Take one
directory with you and you have its source, assets, instructions and
checks. Each work chooses its own medium and tools.

For the first piece, use an Apple Silicon Mac with macOS 14 or later,
Xcode and FFmpeg.

```sh
git clone https://github.com/c3-oss/croqui.git
cd croqui/2026-12-12-perihelion
make run
```

Press **F** for full screen or **1–8** to jump between movements. The
[piece notes][perihelion] cover the controls, the synthesis and the
rendering process.


## Working with agents

The [agent guide](AGENTS.md) describes the collection's conventions.
Claude Code and Codex share five [local skills](.agents/skills/).

| Skill | Use it to |
| --- | --- |
| [`croqui-add`](.agents/skills/croqui-add/SKILL.md) | Start a work or add its recording to the catalog |
| [`croqui-check`](.agents/skills/croqui-check/SKILL.md) | Test one piece in isolation |
| [`croqui-perihelion`](.agents/skills/croqui-perihelion/SKILL.md) | Work on the score, Metal shaders and playback clock |
| [`croqui-techno`](.agents/skills/croqui-techno/SKILL.md) | Compose driving, hypnotic techno synthesized in code |
| [`croqui-mix`](.agents/skills/croqui-mix/SKILL.md) | Balance and verify synthesized music by measurement |


## License

[Caian Ertl](https://github.com/upsetbit) dedicates the code, music, artwork
and documentation in this repository to the public domain under
[CC0 1.0 Universal](LICENSE).

[![CC0 1.0 Universal](https://img.shields.io/badge/license-CC0_1.0-lightgrey?style=flat-square)](https://creativecommons.org/publicdomain/zero/1.0/)

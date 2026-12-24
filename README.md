[![Last commit][commit-shield]][history]

# `croqui`

> a sketchbook for experiments in image, sound and other media

> **croqui** &nbsp;*Portuguese, noun*
> A quick sketch that captures the shape of an idea.

Music, moving images and interactive pieces, most of them made with code.
The catalog lists them, newest first.

[commit-shield]: https://img.shields.io/github/last-commit/c3-oss/croqui?logo=github&style=flat-square
[history]: https://github.com/c3-oss/croqui/commits/master/
[garoa]: 2026-12-23-garoa/
[garoa-live]: https://c3-oss.github.io/croqui/2026-12-23-garoa/
[garoa-video]: https://youtu.be/uHI_TBSu6ss
[grosse-maschinen]: 2026-12-23-grosse-maschinen/
[grosse-maschinen-live]: https://c3-oss.github.io/croqui/2026-12-23-grosse-maschinen/viewer/
[grosse-maschinen-video]: https://youtu.be/6wH2G4AnM3M
[perihelion]: 2026-12-12-perihelion/
[perihelion-video]: https://youtu.be/lnOJUyAzIps


## Works

| Date | Piece | Medium | Recording |
| --- | --- | --- | --- |
| 2026-12-23 | [<img src="2026-12-23-grosse-maschinen/art/cover.png" alt="" width="200"><br>`große-maschinen`][grosse-maschinen] | Driving, hypnotic techno EP with a control room that reads the score and the sound | [YouTube · 21 min][grosse-maschinen-video] · [Play in the browser][grosse-maschinen-live] |
| 2026-12-23 | [<img src="2026-12-23-garoa/art/cover.jpg" alt="" width="200"><br>`garoa`][garoa] | Isometric São Paulo, Jundiaí, Rio, Brasília and Salvador to explore in ten pixel-art styles, each with its own music | [YouTube · 3 min][garoa-video] · [Play in the browser][garoa-live] |
| 2026-12-12 | [<img src="2026-12-12-perihelion/art/cover.jpg" alt="" width="200"><br>`perihelion`][perihelion] | Real-time 3D animation and 144 BPM techno | [YouTube · 2 min][perihelion-video] |


## Inside the sketchbook

Each piece lives in a dated directory, `YYYY-MM-DD-slug/`. Take one
directory with you and you have its source, assets, instructions and
checks. Each work chooses its own medium and tools.

```sh
git clone https://github.com/c3-oss/croqui.git
cd croqui/YYYY-MM-DD-slug
```

The README in each directory lists what the piece needs, how to run it and
its controls.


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

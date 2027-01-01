[![Last commit][commit-shield]][history]

# `croqui`

> a sketchbook for experiments in image, sound and other media

> **croqui** &nbsp;*Portuguese, noun*
> A quick sketch that captures the shape of an idea.

Music, moving images and interactive pieces, most of them made with code.
The catalog lists them, newest first.

[commit-shield]: https://img.shields.io/github/last-commit/c3-oss/croqui?logo=github&style=flat-square
[history]: https://github.com/c3-oss/croqui/commits/master/
[poente]: 2026-12-31-poente/
[poente-live]: https://c3-oss.github.io/croqui/2026-12-31-poente/
[ermo]: 2026-12-24-ermo/
[ermo-live]: https://c3-oss.github.io/croqui/2026-12-24-ermo/
[ermo-video]: https://youtu.be/rkQdD3u94Fg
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
| 2026-12-31 | [<img src="2026-12-31-poente/public/cover.jpg" alt="" width="200"><br>`poente`][poente] | Explore eight homes, a lookout and a square with a bandstand at sunset in 1986, rendered in Three.js and WebGPU | [Play in the browser][poente-live] |
| 2026-12-24 | [<img src="2026-12-24-ermo/art/cover.jpg" alt="" width="200"><br>`ermo`][ermo] | Isometric role-playing game in Rust about the people who stayed past the last lamp, to play alone or online with others and their AI agents | [YouTube · 4 min][ermo-video] · [Play in the browser][ermo-live] |
| 2026-12-23 | [<img src="2026-12-23-grosse-maschinen/art/cover.png" alt="" width="200"><br>`große-maschinen`][grosse-maschinen] | Driving, hypnotic techno EP with a control room that reads the score and the sound | [YouTube · 21 min][grosse-maschinen-video] · [Play in the browser][grosse-maschinen-live] |
| 2026-12-23 | [<img src="2026-12-23-garoa/art/cover.jpg" alt="" width="200"><br>`garoa`][garoa] | Isometric São Paulo, Jundiaí, Rio, Brasília and Salvador to explore in ten pixel-art styles, each with its own music | [YouTube · 3 min][garoa-video] · [Play in the browser][garoa-live] |
| 2026-12-12 | [<img src="2026-12-12-perihelion/art/cover.jpg" alt="" width="200"><br>`perihelion`][perihelion] | Real-time 3D animation and 144 BPM techno | [YouTube · 2 min][perihelion-video] |


## Inside the sketchbook

Each piece lives in a dated directory, `YYYY-MM-DD-slug/`. Take one
directory with you and you have its source, assets, instructions and
checks. Each work chooses its own medium and tools.

```sh
git clone --filter=blob:none --sparse https://github.com/c3-oss/croqui.git
cd croqui
git sparse-checkout set YYYY-MM-DD-slug
cd YYYY-MM-DD-slug
```

Git loads the files of that one work and those at the root.
`git sparse-checkout add` brings another, and `git sparse-checkout disable`
brings all of them, more than 300 MB, most of it the pictures and sounds of ermo.

The README in each directory lists what the piece needs, how to run it and
its controls.

GitHub Pages serves the works that play in the browser. The page of ermo loads
its pictures, sounds and maps from a static host on Cloudflare.


## Working with agents

The [agent guide](AGENTS.md) describes the collection's conventions.
Claude Code and Codex share nine [local skills](.agents/skills/). In a clone of
one work, `git sparse-checkout add .agents .claude` brings them.

| Skill | Use it to |
| --- | --- |
| [`croqui-add`](.agents/skills/croqui-add/SKILL.md) | Start a work or add its recording to the catalog |
| [`croqui-check`](.agents/skills/croqui-check/SKILL.md) | Test one piece in isolation |
| [`croqui-perihelion`](.agents/skills/croqui-perihelion/SKILL.md) | Work on the score, Metal shaders and playback clock |
| [`croqui-techno`](.agents/skills/croqui-techno/SKILL.md) | Compose driving, hypnotic techno synthesized in code |
| [`croqui-mix`](.agents/skills/croqui-mix/SKILL.md) | Balance and verify synthesized music by measurement |
| [`croqui-ermo`](.agents/skills/croqui-ermo/SKILL.md) | Change, run, test and look at the online game |
| [`croqui-ermo-content`](.agents/skills/croqui-ermo-content/SKILL.md) | Add items, creatures, quests and maps and keep trade and fights sound |
| [`croqui-sprites`](.agents/skills/croqui-sprites/SKILL.md) | Render 3D models to isometric sprites that a game lights itself |
| [`croqui-film`](.agents/skills/croqui-film/SKILL.md) | Film a work picture by picture, cut it and check it for YouTube |


## License

[Caian Ertl](https://github.com/upsetbit) dedicates the code, music, artwork
and documentation in this repository to the public domain under
[CC0 1.0 Universal](LICENSE). Parts by others that a work names in its own
README keep the terms stated there.

The scans, models, sounds and fonts by others in [`ermo`][ermo] are in the public
domain or under the MIT, CC BY and SIL Open Font licenses, and stay under them.
[Its credits](2026-12-24-ermo/design/credits/) list each source with its author,
and [licenses.md](2026-12-24-ermo/design/credits/licenses.md) holds the terms.

[![CC0 1.0 Universal](https://img.shields.io/badge/license-CC0_1.0-lightgrey?style=flat-square)](https://creativecommons.org/publicdomain/zero/1.0/)

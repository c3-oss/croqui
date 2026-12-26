---
name: croqui-sprites
description: Turn 3D models, scans or shapes made in code into isometric sprites that a game lights itself, with the Blender kit of ermo. Use to add or redraw props, creatures, people, ground or icons in ermo, to judge a sprite sheet, or to bring the kit into another croqui work.
---

# Draw lit isometric sprites

`2026-12-24-ermo/forge/kit.py` runs inside Blender 5.2 and renders models to
sheets of three files: color without light, relief (normals, height, glow) and
a JSON with frames. The game adds light, shadow and weather. Run everything in
`2026-12-24-ermo/`. `forge/README.md` lists the calls of the kit, `design/TECH.md`
the format, `design/ASSETS.md` what exists.

`tools/heavy blender` takes Blender from `.build/tools/Blender.app` or else from
the path. `cwebp` has to be installed.

## Choose the source

1. Build simple things in code. The kit has boxes, pipes, cables, sheet metal,
   cloth and debris, and `weather` for rust, mud, dust and snow.
2. Take a model or scan under CC0, MIT or CC BY, and fonts under the OFL. Check
   the license on the author's own page. Leave out brands, logos, sculptures,
   and anything out of a game or film.
3. Write the row on the day of the download, in `design/credits/<pack>.md`:
   `| what | [title](page) | author | terms |`. A changed CC BY model says what
   was changed.
4. `kit.fetch`, `kit.ph_model` and `kit.ph_texture` keep sources in
   `.build/sources/`, outside of git. The script has to work from an empty folder.

## Model it

- One unit is a meter, and sizes are real: a door is 2.1 m, a person 1.8 m.
- The thing stands on `z = 0` with the origin where it touches the ground.
- Whatever turns looks toward Blender's `+X`. The viewer sees the `+X` and `-Y` sides.
- Keep the outline readable at 100 pixels. Exaggerate what tells one thing from
  another, and drop what is smaller than two pixels (2 cm).
- Color is mid to dark, between sRGB 40 and 150 for most surfaces. Paint no light
  and no shadow into it.
- `glow` marks what shines by itself. The light it throws is a lamp in the
  registry of the props, placed at the bulb and outside of the block.

Start from `forge/example_static.py`, or from the script of the pack that the
thing belongs to. One script draws one pack, so that it can be drawn again.

## Render and judge

```sh
tools/heavy blender -b --factory-startup -P forge/example_static.py > .build/look/forge.log 2>&1
grep -E "SHEET|FAULT|FAILED|Error" .build/look/forge.log
forge/look .build/look/example_static --foot
forge/look art/beasts/stray --anim walk --mode night
```

The pictures land in `.build/look/`. Go through
[how to judge a sheet](references/judging.md), then see it in the game with
`still` or `visit` of [croqui-ermo](../croqui-ermo/SKILL.md), at noon and at
22:00, beside a person and on its real ground. A sheet that is fine by itself
can be too bright, too small or unreadable there.

## Register it

A prop needs its entry in `content/props/<pack>.json`: id, sheet, `blocks` for
the feet, `tall`, and lamps. A creature or person names its sheet in `content/`,
an icon its path. The entry and the picture come together. Then:

```sh
make content      # lists sheets, icons and portraits without a picture
make maps         # after a change of blocks or sizes
```

[Sheets](references/sheets.md) has the facings, animations, packing, sizes and
the traps of the kit, and how to use it in another work.

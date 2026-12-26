# Ground

Thirty-seven seamless squares of 8 × 8 m, mixed by `forge/ground.py`.

| File | Size | Holds |
| --- | --- | --- |
| `<name>.webp` | 1024 × 1024 | Colour, unlit. `u` runs along the game's `x`, `v` along `y` |
| `<name>.relief.webp` | 512 × 2048 | Four grey planes from top to bottom: normal `x`, normal `y` (`0.5 + n/2`, world axes, so a normal that points to `+y` is brighter), height, gloss |
| `<name>.glow.webp` | 512 × 512 | Light given off, sRGB colour on black. Added to the lit picture, scaled by a strength of the renderer |

- **Glow** exists for `ash_ember` (orange seams) and `glass_ground` (teal
  shards and veins). The renderer adds the pulse and the violet of the glass.
- **Height** spreads over the whole range in every square: 0 is the bottom of
  its cracks, 1 the top of its stones. It decides which material wins where two
  meet. In loose grounds (earth, grass, ash, mud, salt, moss, rubbish) it lies
  in clumps of 5 cm to 1 m, so that tufts reach into the ground beside them.
- **Gloss**: 0 is dust, 0.3 dry stone, 0.6 a damp film, 0.95 and above standing
  water.
- **One floor, three states**: `forest_floor`, `forest_frost_thin` and `forest_frost`
  hold the same roots, sticks and leaves in the same places. Lay them as rings.
- **Laid straight**, because their joints follow `x` and `y`: `concrete`,
  `concrete_wet`, `epoxy_floor`, `epoxy_frost` (joints every 4 m, so they
  continue into one another), `tiles_street`, `planks` (boards along `x`),
  `steel_grate`, `raised_floor`, `cables_floor`, `carpet_rot`, `stone_paving`,
  `field_furrows` (ridges along `x`, one a metre). All others may be turned.
- **Even tone**: above half a metre, brightness stays within about 5% and hue
  within 2%, so that the square is not recognized when it repeats.
  `forest_floor` varies by about 15%: bare earth and thicker litter. Large marks
  come from decals and from the mixing of materials on the map.
- Mean brightness in sRGB: roads and earth 69 to 111, burnt ground 50 to 95,
  drowned ground 72 to 82, floors 61 to 106, frost, brine, ash snow 136 to 149,
  salt 173 to 185, forest 51 to 69, with rime 89 and 111.
- **Hue** keeps grounds of the same brightness apart, by night and by day. The
  table `HUE` in `forge/ground.py` holds the mean `a` and `b` in CIELAB and how
  far the hue varies; `pack` applies it, brightness stays. Roads are cool (`b`
  below 0), earth is rust (`a` 4 to 5, `b` 9 to 17), grass bleached straw (`a`
  below 1, `b` 9 to 18), concrete and gravel neutral, moss, silt and algae green,
  salt nearly white, ash and soot a warm grey. Grass keeps `a` above 0, so that it
  reads as straw.
- **Bars and gaps** of `steel_grate` are 6 cm wide, about 3 pixels at zoom 1 and
  1920 × 1080. Narrower patterns shimmer in rings.

```sh
tools/heavy python3 forge/ground.py try asphalt  # mixes, draws .build/look/ground_asphalt.png
tools/heavy python3 forge/ground.py pack asphalt # hues and writes the files of what was tried
tools/heavy python3 forge/ground.py wall         # .build/look/ground_wall.png, all side by side
```

The scripts need Python 3 with `numpy` and `opencv-python`, and `cwebp`.
Sources download themselves into `.build/sources/ground/`.

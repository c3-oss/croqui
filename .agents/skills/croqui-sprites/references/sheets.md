# Sheets

## Space

The camera is orthographic, 30° above the ground and turned by 45°. A meter in the
plane of the screen is 113.137 pixels:

```text
screen x = (x - y) * 80
screen y = (x + y) * 40 - z * 97.98
```

Blender's `+X` is the game's `+x`, its `+Y` the game's `-y`. After a change of the
camera, `tools/heavy blender -b --factory-startup -P forge/check_kit.py` compares
drawn points with this formula.

## Files

| File | Holds |
| --- | --- |
| `name.webp` | Color without light, with soft occlusion, straight alpha |
| `name.relief.webp` | Half the size, four planes below each other: normal x, normal y, height over `zmax`, glow |
| `name.json` | `size`, `zmax`, `frames` as `[x, y, w, h, foot x, foot y]`, `names` of still things, `anims` |

A sheet is 4096 × 4096 at most. Split a pack over several (`verge`, `verge_houses`)
when it is larger.

## Facings and movement

- `sheet.anim(name, objs, n, pose, fps, loop, dirs)` draws five facings, and the game
  mirrors the other three. A thing with writing, one arm or one lamp needs `dirs=8`.
  A prop that moves in place has `dirs=1`.
- `sheet.still(name, objs)` and the same with `turn=90` give a wall along x and
  along y. The block `(x, y)` becomes `(y, -x)`.
- `metres` is the ground covered by one cycle of a walk. Measure it from the feet, with
  `moves.ground` in `forge/moves.py`, or they slide.
- `hit` is the share of the animation at which the blow lands.
- `lift` in the JSON says how much brighter than the ground a body is kept at night.
  Black bodies need less than 1, or they turn gray.
- `<name>_b` and `<name>_c` hold more moves when they have no `idle`. With an `idle` they are
  another coat of the same creature.
- A machine larger than the camera is drawn small. `scale` in its content makes it large.

## Packing

- Height has 256 steps over the tallest thing on the sheet. Flat things on a sheet
  with a tower become stairs: put low and tall things on different sheets.
- `quality` 80 to 88 for most, 90 and more for dark machines, whose paint shows what
  WebP throws away. Set it before the first render. Packing a finished sheet again
  loses twice.
- Icons are 128 × 128 pixels, ground is 1024 × 1024 for 8 × 8 m.

## Traps

- A script that catches the fault of one thing goes on with the next, and the run ends
  well. Read the log for `FAULT`, `FAILED` and `Error`, and count the `SHEET` lines.
- Two faces in one plane come out black. Keep 2 mm between them.
- `weather` on a material that several meshes share adds the dirt once for each. Give
  all the meshes to one call.
- Dirt swims on a body that bends. Call `kit.rest(obj)`, then `weather(obj, space="rest")`.
- Leaves and cloth cards need `mat["ao"] = 0`, or they turn dark.
- Things with letters read right along one axis only. Draw both, each with its own letters.
- The loader leaves pixels with a glow above 0.1 as they are. Translucent smoke and glass
  with glow keep pale edges; give them none.
- `--preview --every` of `forge/people.py` writes a draft into `.build/look/`. Use drafts:
  a wrong pose costs a second there.

## The kit in another work

`kit.py`, `look.py` and `look` stand alone. Copy them into a folder `forge/` of the
work, so that the work runs without its neighbor, and keep `.build/` out of git.
Sheets then go to `art/` beside that folder. Another angle or scale changes `project`
and `shoot` in `kit.py` together, and `check_kit.py` proves it.

Change one line of the copy. `write` hands straight alpha to a library that expects the
other kind, and edges come out pale. Ermo corrects this while it loads (`calm` in
`paint/src/load.rs`). In a new work add this after the line that makes `spec`:

```python
spec.attribute("oiio:UnassociatedAlpha", 1)
```

Whoever draws the sprites then uses color with straight alpha: multiply it before
filtering, light it with the normals, and sort by the foot. `paint/src/shaders/sprite.wgsl`
shows one way.

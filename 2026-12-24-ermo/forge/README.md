# The forge

3D models in, 2D sheets with relief out. `kit.py` runs inside Blender 5.2 and
writes the three files of a sheet as `design/TECH.md` describes them.

```sh
tools/heavy blender -b --factory-startup -P forge/example_static.py    # a run
forge/look art/props/verge_a --foot                                    # a look: .build/look/verge_a.png
forge/look art/people/warden_m --anim walk --mode night                # a row per direction
```

Blender 5.2 comes from [blender.org](https://www.blender.org/download/). `tools/heavy`
takes `.build/tools/Blender.app` or else the `blender` in the PATH, `forge/look` the
Python of that app or else `uv`.

One render takes 0.05 to 0.5 s, so put a whole pack in one script. The first
run on a machine compiles shaders for a minute. Any number of processes may run
at once; each has its own folder under `.build/tmp/`.

## Space

Model in meters, standing on `z = 0`, around the origin: the origin is the
`foot`. Blender's `+X` is the game's `+x`. Blender's `+Y` is the game's `-y`,
so what faces the viewer is Blender's `+X` and `-Y` side. A thing that turns
faces Blender `+X`. `kit.project(x, y, z)` gives reference pixels for game
meters. `forge/check_kit.py` compares drawn points with that formula.

## A static pack

```python
import sys; sys.path.insert(0, "forge")
import kit

kit.reset()
sheet = kit.Sheet("art/props/verge_a")

barrel = kit.ph_model("Barrel_01")                       # Poly Haven, cached, joined
kit.weather(barrel, rust=0.6, grime=0.5, dust=0.3)
sheet.still("barrel", barrel); kit.drop(barrel)

wall = kit.corrugated(2.2, 2.0, mat=kit.texture("rusty_metal_02"))
sheet.still("wall_x", wall); sheet.still("wall_y", wall, turn=90)

sheet.save()
```

## A thing that moves

```python
kit.reset()
sheet = kit.Sheet("art/beasts/tote")
body = kit.box((0.5, 0.4, 0.3), (0, 0, 0.08), mat=kit.paint("shell", kit.rgb("#6d6a5f")))
eye = kit.box((0.02, 0.2, 0.04), (0.25, 0, 0.2), mat=kit.paint("eye", kit.rgb("#ffb35a"), glow=1))
eye.parent = body                                        # children come along by themselves

def step(i): body.location.z = 0.03 * abs(math.sin(i / 8 * 2 * math.pi))
sheet.anim("walk", body, 8, step, fps=12)                # five directions, facing +X
sheet.anim("idle", body, 1, None)
sheet.save()
```

`pose(i)` may do anything: move objects, set bones, `scene.frame_set`. A prop
that moves in place passes `dirs=1`. `sheet.anim("walk", ..., metres=1.5)` notes the
ground covered by one cycle and `sheet.anim("attack", ..., hit=0.5)` the moment
of the blow; the client reads both.

## What is in the kit

| Call | What it gives |
| --- | --- |
| `reset(samples, ao, sky)` | Empty scene, camera, renderer |
| `Sheet(name, quality, sharpen, saturation, gain, contrast)` | `.still(name, objs, turn)`, `.anim(name, objs, n, pose, fps, loop, dirs)`, `.save(zmax)` |
| `shoot(objs, dirs, turn)` | The raw frames as float arrays, for special work with `Sheet.add` |
| `ph_model(id, res)`, `ph_texture(id, res)`, `objaverse(id, path)`, `load(path)`, `fetch(url, path)` | Sources, cached in `.build/sources/` |
| `font(name, family)` | A typeface with open terms for letters, cached; `curve.font = kit.font()` |
| `texture(id, res, scale, tint, bump)` | A box-mapped Poly Haven surface, no UVs needed |
| `paint(name, color, metal, glow, alpha, vary)`, `rgb("#hex")` | A plain material. Colors are linear |
| `weather(objs or material, rust, streaks, wear, grime, soot, dust, ash, moss, frost, salt, mud, wet, blood, glass, fade, space, scale, seed)` | Dirt over the color. Amounts 0..1 |
| `box cyl ball lathe prism pipe cable grid corrugated tarp drape debris` | Shapes, returned as objects |
| `dent join place copy drop family rest` | Work on objects |

- Every material is read from its Principled node: base color, alpha, normal
  and emission. `Emission Strength` from 0 to 1 becomes the glow plane.
- Occlusion comes from the renderer, with a ground under the model. A material
  opts out with `mat["ao"] = 0`, which leaves need.
- For a body that bends, call `rest(obj)` and `weather(obj, space="rest")`.
  Noise, dust and mud then stay where they are on the standing body.
- `Sheet(ceiling=0.78)` rolls off albedo that would come out brighter.
- Albedo is mid to dark: most surfaces sit between sRGB 40 and 150. `forge/look
  --mode flat` shows it without light.
- `cut` alpha cards need `Alpha` linked, which glTF import does.

`people.py` and its parts make `art/people/` and the human enemies.
`moves.ground` measures the ground that a body covers in one cycle of its walk
or run; it goes into the sheet as `metres`, so that feet hold the floor.
At night the game keeps bodies brighter than the ground at their feet. `lift` in
the JSON of a sheet sets how much (1 is full, 0.2 the least); `LIFT` in
`people.py` gives people of the holds 0.55. `CAP` bounds the gain of clothes
that are dark on purpose.
Dark machines are packed at quality 90 or more from the start: strong lamps show
what the packing throws away in dark paint.
`--preview --every` draws every frame of a draft into `.build/look/NAME_try.*`.
`forge/look art/people/warden_m --all --dirs 0,1,3` shows every frame of three
facings. `figures.py` draws the classes 900 pixels tall as lit pictures into
`art/figures/`; its `picture(objs, tall, path)` does the same for any model that
stands at the origin and faces +X.

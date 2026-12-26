# Maps

One Python script per map draws `maps/out/<id>.json` with `kit.py`. The format
is `rules/src/map.rs`; sizes, gates and arrivals are in `ways.json` and come in
by themselves.

```sh
python3 maps/cinder.py                          # builds, checks, .build/look/map_cinder.png (12 px to a meter)
python3 maps/cinder.py --zoom 40 60 30 25       # that rectangle at 40 px to a meter: x y w h
python3 maps/cinder.py --light                  # by the light of its lamps; --bare hides names and frames
python3 maps/kit.py [id ...]                    # builds every map again, for when registries grow
```

The game itself draws any spot of a finished map, which is where a sky is judged:
`tools/heavy target/debug/examples/still <map> <x> <y> <out.png> --size 1920x1080 --zoom 1 --hour 22`
(`cargo build -p ermo-paint --example still`).

`python3 maps/unseen.py [id ...]` tells which people, arrivals and middles of places a roof, a wall or a counter covers for the camera.

`--cast 1` leaves one person in the picture, `--count 1` skips the measuring and is the quickest.

`--px N`, `--boxes` (footprints over sprites), `--free` (ground kept free),
`--no-look`, `--out FILE`. The picture uses the ground and sprites under `art/`
once they exist, and flat colors and footprints extruded to `tall` until then.
Red ground is walkable but nobody can get there. Magenta is the start, red
frames are spawns, dotted yellow ones places, green dots nodes, white dots people.

```python
from kit import Map
m = Map("cinder", "ash", seed=4)                # id, the material under everything, the dice

# ground first
m.blobs("rubbish", 0.3, size=10)                # patches over 30%
m.road([(0, 88), (60, 88), (90, 60)], 7, edge="gravel", broken=0.3)
m.poly("soot", [(20, 20), (50, 24), (40, 50)], rough=1.5)
m.paint("ash_ember", m.near([(30, 90), (70, 130)]) < 3 + 2 * m.noise(6), on=["ash"])

# then what must stay free, then large things, then small ones
m.free([(12, 88), (60, 88), (90, 60)], width=5)
m.edge(8)                                       # unseen walls 8 m in, open at the gates
m.row(["heap_wall_1", "heap_wall_2"], (0, 5), (176, 5))
m.put("incinerator", 80, 40); m.put("bus_wreck", 70, 92, along="x")

def hut(m):                                     # a prefab
    m.put("picker_hut_1", 0, 0); m.put("barrel_fire", 3, 2); m.npc("wick", 4, 1, facing=1)
with m.at(60, 120): hut(m)
with m.at(90, 130, flip=True): hut(m)           # x and y swapped, props mirrored

m.scatter([f"heap_{i}" for i in range(1, 6)], n=30, gap=2.5, mask=m.noise(30) > 0.2)
m.scatter(["rubble_1", "litter_2"], per100=3, off=["asphalt"])

m.spawn("raker", 30, 30, 30, 20, count=6, pack=(2, 3), respawn=45, level=(9, 11))
m.node("slag", 70, 70); m.place("camp", "Pickers' camp", 50, 110, 30, 20)
m.lamp(60, 120, 2.4, "#ff9a4a", 7, power=1, flicker="fire"); m.fx("smoke", 60, 120, 2)
m.sky(ambient="#3a4660", key="#e08a50", fog="#2c2f38", haze=0.5, ash=0.6, wind=[1.2, -0.3], grade=["#0b0e18", "#74706e", "#ffd9a8"])
m.done()
```

| Call | What it does |
| --- | --- |
| `rect poly disc blobs road paint(material, mask, on)` | Ground. `on` limits to squares of these materials |
| `noise(size) near(points) inside(points) box(x0,y0,x1,y1) of(materials)` | Masks: arrays `[y, x]`, one value a square meter. Combine with NumPy, use in `paint` and `scatter(mask=)` |
| `free(points, width) keep(x0,y0,x1,y1)` | Ground where nothing solid is put. Gates, arrivals, people and nodes do it by themselves |
| `put(id, x, y, mirror, along, force, gap)` | One prop by its foot. Refuses and warns when it overlaps. `along="x"` or `"y"` turns its long side that way |
| `row(ids, start, end, gap, holes, skip)` | Modules end to end along x or y: fences, fronts, borders. `holes=[(6, 9)]` leaves meters 6 to 9 open |
| `scatter(ids, n or per100, area, mask, on, off, gap, apart, same)` | Random props. Returns where they went. `same=12` keeps 12 m between two with the same picture |
| `size(id, mirror)`, `fits(id, x, y)` | The rectangle round a prop's blocks; whether it would fit |
| `at(x, y, flip)` | Moves the origin for a prefab. Nests |
| `stop(x0,y0,x1,y1)`, `edge(inset)` | Unseen walls |
| `solid(materials) slow(materials)` | Ground that stops feet, or slows them |
| `lamp fx sky spawn node npc station place safe` | As in the format. `station` puts its prop too |
| `note(id, x, y)` | Something to read, from `content/notes.json`, on the thing that carries it, within 2 m of walking ground |
| `music`, `ambience` | Set already: `<id>` and `amb/<id>_a`, `amb/<id>_b` of `audio/names.txt` |
| `start` | `m.start = [x, y]`. The first gate when not set |

Decals have a direction: `lane_white`, `lane_yellow`, `tracks`, `parking` and `cable` run
along x as `_1` and along y as `_2`; `lane_arrow_1` to `_4` point to +x, +y, -x, -y;
`crosswalk` lies on a road along x, `crosswalk_y` on one along y. `road` picks by itself.
Marks of a road whose ground was painted over later (`MARKS` in `kit.py`) are left out when the map is built.

Names that `content/` lacks are guessed for the picture, warned about, and left
out of the file, so it always loads. Build again when the registry arrives.
A node shows one of its props, chosen by the square meter it stands on. The kit
draws it, keeps its ground and makes it solid; `m.node("car_wreck", 70, 70,
want="van")` looks for the nearest spot that shows a van. A station is drawn from
`props`; `stations` says where to use it. Beyond the rim the renderer repeats the
last ground and sinks it into black over 10 m.

## Laying out

- The screen is about 34 m wide along `x - y` and 38 m tall along `x + y`. A
  person sees 15 to 18 m each way, so something worth walking to belongs every
  20 to 30 m, and a landmark (over 6 m tall) every 50.
- The viewer looks toward smaller `x` and `y`. Walls and tall things belong on
  the `-x` and `-y` sides of a path or a yard. Whatever stands on its `+x` or `+y`
  side hides ground behind it for `2.4 * tall` meters: keep that side low or open.
  The report counts the ground where people stand behind something; under 15% plays well.
- People stop at `edge(8)` or so and still see about 18 m further. Fill the strip
  up to the rim; props do not repeat beyond it.
- Leave 3 m between solids where people fight, 5 m for packs, 12 m of open
  ground for a boss with its own frame.
- At most 16 ground materials on one map. The kit counts those in use and writes nothing beyond that.
- Loops, not corridors: two ways into every place that has a spawn.
- `spawn(level=(low, high))` makes danger rise with the distance from the gate. Stay inside
  the range of the map in `content/world.json` and that of the monster; the kit warns.
- Count: 1 creature for 90 to 150 m² where it is dangerous, none near a gate (20 m).
- `sky`: ambient and key never share a hue. Shadows have one color, lights another, and a few
  lamps a third, so that no map is one brown and each is known at a glance.
- Light in pools with dark between, about one light a screen in the wild. A lamp is a promise: something is there.
  `m.lamp` shows as a bulb, so hang it on a wall, a pole or a thing.
- Props with words (`LETTERS` in `kit.py`) read right only with mirror 0, facing `+y`.
  Put them beside a road along x. The kit warns, and `node` avoids mirrored ones.
- Clusters read better than even noise: give `scatter` a mask from `noise`.
- One knows a sofa, a set table or a home again at once (`SETS` in `kit.py`). The kit warns from the third within 25 m, and from the seventh on a map.
- Keep 1.5 m between a note and a person, a station or a node, or a click finds the note. The kit warns.
- A person who sells stands before the front corner of the stall: its roof covers the counter.
- Set `m.rng` anew before a part that draws lots, so that it stays as it is when the ground above it changes.

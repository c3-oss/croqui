# The interface skin

`skin.webp` and `skin.json`, written by `forge/skin.py`. Every part is drawn at
twice its size: 128 pixels of a slot are 64 points on the screen.

| Key in `skin.json` | What it says |
| --- | --- |
| `names`, `frames` | A name gives a frame: `x, y, w, h, foot_x, foot_y` in pixels of the sheet |
| `slices` | Nine-slice borders `left, top, right, bottom` in pixels. The middle is seamless and may be stretched or tiled |
| `inner` | Room for content: distance from each edge in pixels |
| `wells` | The window of each vessel, `x0, y0, x1, y1` in pixels of its frame |
| `hot` | The pixel of a pointer that points. The foot of the frame says the same |

A vessel is three frames of one size, one over the other: `gauge_life_frame`,
`gauge_life_fill` clipped from the top of its well to the level, and
`gauge_life_glass`. `gauge_charge_*` works in the same way. `gauge_surface` is
the lip of the fluid, stretched to the width of the window at that height.

`bar_life`, `bar_charge` and `bar_xp` repeat sideways inside the `inner` room of
`bar_frame`. `bar_boss` is the long frame of a boss, and `phase_notch` stands on it
where a phase ends. `quality_*` lies over a `slot`. Marks on the chart are `mark_*`:
`npc`, `quest`, `gate`, `station`, `boss`, `crew`, `me`, `node`. Pointers are
`cursor_*`: `point`, `attack`, `talk`, `take`, `work`, `gate`, `aim`, `wait`.

Panels are dark: light text reads on all of them. `panel_title` carries a strip
of blank tape for a word in cream.

`tape` is a strip of label tape for one line of dark ink, `keycap` a blank key for
a letter. `glyph_*` are stencilled signs in one colour, made to be tinted: `bag`,
`skills`, `character`, `journal`, `trades`, `crew`, `chart`, `help`, `menu`,
`talk`, `mouse`, `mouse_left`, `mouse_right`, `lock`, `weight`, `cell`.
`clock_dial` carries the hours, and `clock_hand` turns around its foot.

## Pictures

| File | Pixels | What it is |
| --- | --- | --- |
| `title.webp` | 2560 × 1440 | The opening picture. Its left third is calm, for the word |
| `logo.webp` | 1360 × 470, clear ground | The word ERMO |
| `chart.webp` | 2400 × 1500 | The valley as a road map. The ten places lie where `at` in `content/world.json` puts them. Names and marks are drawn over it by the game |
| `places/<map>.webp` | 1920 × 1080 | A view of each map from the game's own renderer, graded like the title. Shown while the map loads; the lower part gets dark and carries the name |
| `portraits/<npc>.webp`, `portraits/class_<class>.webp` | 512 × 640 | People. Where a file is absent the game shows the mark of the class or the first letter of the name |

`forge/title.py` makes the first three and the places, `forge/portraits.py` with `forge/faces.py` the people.

## Icons

`art/icons/<pack>.webp` holds cells of 128 pixels, sixteen across. `<pack>.json` gives the cell of each
name. A path such as `weapons/fire_axe` is a pack and a name.

| Packs | Hold | Made by |
| --- | --- | --- |
| `raw refined goods food parts devices boss story tools weapons wear works` | The things of `content/items` | `forge/icons.py`, `forge/icons_things.py` |
| `skill_<class>`, `skill_common` | The skills of `content/skills`. Passive ones sit on a round boss | `forge/icons_marks.py` |
| `classes`, `trades`, `stations`, `effects` | One mark for each class, trade, station and effect | `forge/icons_marks.py` |

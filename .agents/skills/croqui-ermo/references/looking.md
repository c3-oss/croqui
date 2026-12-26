# Looking and playing without a window

All commands run in `2026-12-24-ermo/`. The programs draw on the GPU into
memory and open no window and no sound device. Start them through
`tools/heavy`. Give every trial a port and a database of its own: 4240 is where
people play.

## Which program

| To see | Use |
| --- | --- |
| Whether a real play works, any screen, any map | `client/examples/visit.rs` |
| A place as the renderer draws it, a pose, its cost on the GPU | `paint/examples/still.rs` |
| One creature or class: walk, each skill, fall | `client/examples/beasts.rs` |
| All panels with made-up data | `ui/examples/panels.rs` |
| A film with sound | `client/examples/film.rs`, see [croqui-film](../../croqui-film/SKILL.md) |
| The browser client | `make play`, `make look`, `make webkit` |

Each file begins with its orders or options. The few that `visit` leaves out of
its table are in `fn order`.

## Play by orders

```sh
visit=target/release/examples/visit
tools/heavy $visit 127.0.0.1:4391 "size 1600 900; into trial; account sorrel a_long_word_1; enter Sorrel; shot here; say; hot"
```

- Orders are separated by `;`. `into trial` puts the pictures into
  `.build/look/trial/`. `size 844 390 2` is a phone.
- `account NAME PASS` opens an account or makes it. `maker CLASS NAME` makes a
  character through the page, `enter NAME` goes in with one, and `join - CLASS`
  does all of it with names of its own.
- `ready` waits until every picture is there. Put it before the first `shot`.
- `walk X Y`, `fight S`, `key I`, `tap buttons/Bag`, `on npc ines` with `click`.
  `hot` lists the names of all controls, `say` tells place, life, errand and
  what is near.
- `hour 22` sets the light of the picture and leaves the clock of the world.
- `far 80 20 1` is a server 80 ms away, with 20 ms of waver and 1% loss.
- `listen FILE` takes orders from a file while it grows, for a play that you
  decide as you go. It ends at the line `end`.

Names of townspeople are refused for characters. Sorrel, Tansy and Juno are free.

## Begin at any level and place

[`cast.py`](../scripts/cast.py) changes the people of a test database while its
server is stopped. It needs Python alone.

```sh
cast=../.agents/skills/croqui-ermo/scripts/cast.py
python3 $cast .build/try.sqlite
python3 $cast .build/try.sqlite Sorrel level=14 at=lowwater,104,118 give=bandage:10,warm_cell:8
python3 $cast .build/try.sqlite Tansy class=medic like=Sorrel level=9 at=verge
python3 $cast .build/try.sqlite hour=22
```

`level` brings the best plain gear of that level and spends all points. `done`,
`step` and `flag` set the state of the story. `hour` is the clock of the world.
Use it on databases of trials, never on somebody's own game.

## One place, one pose

```sh
tools/heavy cargo build -p ermo-paint --example still
still=target/debug/examples/still
tools/heavy $still cinder 97 55 .build/look/cinder.png --size 1920x1080 --zoom 0.8 --hour 21 --cast 1 --count 1
tools/heavy $still verge 42 66 .build/look/lunge.png --size 1000x640 --zoom 1.3 --hour 23 --cast 1 --count 1 \
  --bodies beasts/stray:lunge:3:0.36:43:67
```

The first four words are the map, the place in meters and the file.
`--cast` is the number of test figures and `--count 40` measures. A body is
sheet, animation, facing, seconds, x and y. Townspeople and creatures of the
map stay out of these pictures. `--tour FILE` draws one picture for each line of a file.

## The browser

`make play` builds, then plays the page in Chrome with WebGPU and with WebGL 2,
and on a Mac in the engine of Safari. It needs Node 22, Chrome and a GPU.
Each run has its own server, port and database. `make look` plays the first
quarter of an hour with each class and keeps the pictures. `node check/look.mjs
.build/look medic` does it with one.

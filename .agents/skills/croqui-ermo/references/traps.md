# Traps

Each of these cost somebody an hour or more. Read the part you change.

## Builds and checks

- `tools/heavy cargo … | tail` gives the exit code of `tail`. Write the output
  to a file and read the code of the build itself, or set `pipefail`.
- A change in `rules/` or `content/` builds every crate again. To try numbers
  without that, start a dev build with `ERMO_TRY=<folder of content>`: it reads
  the folder when it starts. `PAINT_WGSL=<file>` does the same for shaders.
- The content check of an older build stops with `index out of bounds` when
  props were added since. Build it again.
- `content()` leaves a faulty entry out and prints `content: …`. A test can pass
  because the thing it looks at is missing. Run `make content` too.
- Tests that look up a name call `rules::content()` first. Names exist once the
  content has been read.
- Several people at work in one tree break each other's runs. `make still` and
  `STILL=1` build and play from a copy of the content and the maps.
- After a change of `Cargo.lock`, `make crates` writes the list of code by others
  in `design/credits/` again.

## Simulation and trade

- `cargo test --release -p ermo-world bosses_fight -- --ignored --nocapture`
  prints a table and judges nothing. Beside it are `packs_fight`,
  `creatures_fight`, `classes_clear_ground`, `falls_in_twenty_minutes`,
  `the_first_creatures` and `what_hands_earn`. `SEED`, `WORLDS`, `HOURS` and
  `ONLY` narrow them, `RUNS`, `CARE` and `LAG` set how people play.
- One run is a story and no number. A hand's income over eight hours differs by
  hundreds of cells between seeds. Compare 36 hours or more, with the same seeds.
- Items are numbered in the order of their names. A new item changes what the
  same seed drops, so tables before and after it differ by chance as well.
- A new reason to refuse a hand needs its line in `advice()` in
  `server/src/agent.rs`, or an agent reads a refusal without a way out.
- Bodies fit through gaps that the half-meter grid of the paths calls closed.

## Server, agents, saves

- A character stays in the world for 8 seconds after its line breaks. Two runs
  with one name in that time meet each other.
- Types for MCP tools carry `#[schemars(inline)]` and `deny_unknown_fields`.
  Some clients do not follow references in a schema, and a misspelled word has
  to come back as an error.
- `PROXY=1` believes the address that a proxy sends. Set it only behind one.
- `world/src/saves.rs` mends characters by id. When you change `Character`, an
  old file has to load: add a test beside the others there.

## The page without a server

`make site` writes plain files. There the world of `solo/` runs in the same
thread as the picture, and `client/src/near.rs` stands where the socket stands
otherwise.

- A change of a message or of the front door concerns both `server/src/game.rs`
  and `solo/src/lib.rs`.
- A fault inside the simulation ends the program of the page, and the page asks
  to be loaded again. Saves go into two slots in turn, every ten seconds, so
  that one good one is left. `solo` and `client/src/slots.rs` test this.
- The world makes at most five steps for one picture. A page in the background
  stands still.
- `make play` plays both kinds. `node check/site.mjs` plays the plain files alone,
  after `make site`.

## Picture

- Chrome refuses `a || b && c` in WGSL. Write the parentheses.
- WebGL 2 has the smaller limits. What draws on the desktop still has to be seen
  with `node check/play.mjs .build/look/webgl --webgl`.
- The driver keeps compiled shaders. The first start after a change is slower
  than any later one, so measure twice.
- Times on the GPU jump while others use it. Repeat each row.
- `calm` in `paint/src/load.rs` corrects the edges that `forge/kit.py` writes.
  Change both together, with every sheet, or neither.

## Client and interface

- The window waits for the screen after a picture and before it reads the next
  clicks (`client/src/window.rs`). Keep that order, or every click comes late.
- The client walks ahead of the server by the same `walk` of `rules/`. A change
  of speed or of bodies in one place alone shows as jerks. `keys 20` in `visit`
  prints how often and how far the server had to correct.
- Test at a server that is far away: `far 80 20 1`.

## Sound

- A new sound needs a line in `audio/names.txt`, a file, a row in
  `design/credits/`, and somebody who plays it. The tests read the names that
  stand in quotes in `client/src/ears.rs`.
- The last column of `names.txt` says on which maps a file is loaded. A sound
  that is silent on one map alone is missing there.
- A new skill needs its line in `audio/cues.txt`. With a wind-up of 0.3 seconds
  or more it also needs `warn/<skill>`.
- `ERMO_WAV=<folder> cargo test -p ermo-sound --test scenes -- --ignored` writes
  scenes as WAV, to measure them.

# Ermo: how it is built

A 2D isometric MMORPG in Rust. The server simulates every map. Clients on the
desktop and in the browser draw pre-rendered sprites and light them live.
Everything that is not code is data that both sides read.

## Folders

| Folder | What it is |
| --- | --- |
| `content/` | Items, recipes, classes, skills, monsters, loot, quests, people, markets, props. JSON |
| `maps/` | One Python script per map, `kit.py`, and the generated `maps/out/<id>.json` |
| `forge/` | Python for Blender. Turns 3D sources into the sprites under `art/` |
| `art/` | Finished pictures and fonts: `ground/`, `props/`, `people/`, `beasts/`, `icons/`, `figures/`, `ui/`, `fonts/` |
| `audio/` | Finished sounds and music, their lists `names.txt` and `cues.txt`, and in `make/` the scripts that cut them |
| `rules/` | Crate `ermo-rules`. Content types, map loading, walking, wire messages, numbers. Compiles the content in |
| `econ/` | Crate `ermo-econ`. Bags, gear, crafting, markets, quests, dialogue. Pure functions, no clock, no network |
| `world/` | Crate `ermo-world`. The simulation, twenty steps a second |
| `server/` | Crate `ermo-server`. Accounts, saves, sockets, files over HTTP, MCP for agents |
| `solo/` | Crate `ermo-solo`. The world for the people of one browser, inside the client |
| `paint/` | Crate `ermo-paint`. The renderer: ground, sprites, light, weather, particles, and the painter for the interface |
| `ui/` | Crate `ermo-ui`. Screens and panels on `egui`. Reads a view of the game, returns wishes |
| `sound/` | Crate `ermo-sound`. Decoder, mixer, ambience, music |
| `client/` | Crate `ermo-client`. Window and page, network, prediction, pathfinding, controls. Glues the rest |
| `web/`, `check/` | The page around the client, and the programs that play it without a window |
| `cdn/` | How pictures, sounds and maps go to another host |
| `tools/` | Balance of fights and trade, the queue for heavy work, the site of plain files |

## Space

One unit is one meter. `x` grows down-right on the screen, `y` grows down-left,
`z` is up. The ground is flat.

The picture is a true orthographic view at an elevation of 30° and an azimuth
of 45°. At reference scale one meter of ground is a diamond of 160 × 80
pixels:

```text
screen_x = (x - y) * 80
screen_y = (x + y) * 40 - z * 97.98
```

That is 113.137 pixels to a meter. A person of 1.8 m is 176 pixels tall. The
client shows about 13.5 m of screen height at zoom 1 (1530 reference pixels),
scaled to the window, and lets the wheel go from 0.75 to 1.5.

Facings are eighths of a turn. `0` is `+x`, `1` is `+x+y` (toward the
viewer), `2` is `+y`, and so on. Sprites hold five of them, in the order
`1, 0, 7, 6, 5`. Facings `2, 3, 4` are `0, 7, 6` mirrored on the screen, and
mirroring swaps the `x` and `y` of the normal. An animation with `"dirs": 8`,
for things with words on them, holds all eight in the order
`1, 0, 7, 6, 5, 4, 3, 2`, and none of them is mirrored.

## Pictures

A sheet is three files with one name:

- `name.webp`: color with straight alpha. Color is unlit albedo with soft
  ambient occlusion baked in. Lossy, quality 80 to 88, alpha lossless.
  Sheets of big machines may go lower; the lowest quality in use is 50.
- `name.relief.webp`: gray, half the size of the color in each direction, four
  planes stacked from top to bottom: normal `x`, normal `y` (both `0.5 + n/2`,
  in world axes), height above the ground (`z / zmax`), and glow (how much the
  pixel gives light of its own color). Lossy, quality 85. Values spread
  outside the silhouette so that edges do not bleed.
- `name.json`:

```text
{
  "size": [2048, 1400],
  "zmax": 2.6,
  "frames": [[x, y, w, h, foot_x, foot_y]],
  "names": {"barrel_red": 0},
  "anims": {"walk": {"first": 0, "n": 8, "dirs": 5, "fps": 8, "loop": true, "metres": 1.5}}
}
```

`foot` is where the origin of the model on the ground falls, in pixels from the
corner of the frame. Frame `i` of direction `d` is `first + d * n + i`. A sheet
is at most 4096 × 4096. Static packs use `names`, moving things use `anims`.
`metres` is the ground that one turn of a walk or run covers, so that feet stay
where they stand, and `hit` the share of a blow at which it lands. Props that
move, and the two machines that never turn, have `"dirs": 1`.

Everybody has `idle` and `walk`. Whoever fights has `attack`, `hit` and `die`
too, and what players control also `run`, `cast`, `shoot`, `work`, `rest`. The
last frame of `die` is the body on the ground. A sheet that lacks an animation
shows `idle`.

Ground is square, seamless, 1024 × 1024 for 8 × 8 m (some 512 × 512):
`art/ground/<name>.webp` (color) and `<name>.relief.webp` (512 × 2048: normal x,
normal y, height, gloss, where white gloss is a wet mirror).

Icons are 128 × 128 in packs of up to 16 across, `art/icons/<pack>.webp` with a
`names` map. They are renders of real models, lit from the upper left, on
transparent ground.

## Light

The renderer (`paint/`, on `wgpu`) writes color, normal, height and glow for every pixel, and a
depth that comes from the height, so a person walks behind a counter and in
front of the wall with one sprite each. Then it lights the picture: the sky,
radiance cascades around the camera for lights and soft shadows, small lamps
at full detail, wet reflections, fog, weather and grading by map.

Metal, DirectX 12 and Vulkan on the desktop, WebGPU in the browser, and WebGL 2
where that is missing. The shaders are in `paint/src/shaders/`.

## Sound

Ogg Vorbis, 44.1 kHz or less. `audio/names.txt` lists every sound with its takes, level, rank and
reach, and `audio/cues.txt` builds the sounds of skills out of them. `audio/amb/` and
`audio/music/` hold two beds and two layers for each map, calm and danger.

## Content

`rules/src/content.rs` has the exact types. Unknown fields and dangling names
are errors. `cargo run -p ermo-rules --bin check` reads everything and lists
what is wrong. Ids are lower-case words joined by `_`. Files with the same kind
of thing are merged, so a folder can hold many. `rules/build.rs` packs them into
every program, and `ERMO_CONTENT` names another folder at build time.

## Maps

`rules/src/map.rs` has the exact type of `maps/out/<id>.json`.

| Field | What it holds |
| --- | --- |
| `id`, `w`, `h`, `start` | Name, size in meters, where newcomers stand |
| `ground` | `materials` by name, `cells` as Base64 of one byte for each square meter, and which materials are `solid` or `slow` |
| `props` | `[name, x, y, mirrored]` |
| `npcs`, `stations`, `nodes`, `notes` | `[name, x, y]`, people with their facing |
| `spawns` | Creature, rectangle, count, size of the packs, seconds until they return, levels |
| `walls`, `safe`, `places`, `portals` | Rectangles in meters |
| `lamps`, `fx`, `sky`, `music`, `ambience` | What it looks and sounds like |

Squares of half a meter tell where feet may go. They come from the solid ground, the feet of
the props and `walls`.

## Messages

Clients and server speak over a WebSocket at `/ws`. Each message is one `Up` or `Down` of
`rules/src/wire.rs` in `postcard`. `wire::VERSION` goes up when they change, and `Hello`
carries it with a mark of the content, so that a client of another build is refused.

- **Up:** what a client asks, at most 2 KB and 120 a second. `Step` is one step of walking with a
  number and a direction. The server walks it by its own rules.
- **Down:** what it hears. `Enter` names a map and a place, `Me` is the whole character when
  something in it changed, `Frame` is what is near.
- **Frame:** ten a second, only what changed. `ack` is the last step that was walked. A
  thing brings its `Intro` when it comes into sight at 24 m and is `gone` beyond 27 m.
  While more than 24 KB wait for a client, frames are merged into one, and the connection
  is cut at 2 MB.
- **News:** what happens once, such as a hit, a shot or a level.

The same port serves `/status`, `/files.json`, the page, `/art`, `/audio`, `/maps` and, for
agents, MCP over HTTP at `/mcp` with the key of the account ([HANDS.md](HANDS.md)).

## Alone in a page

`solo/` runs the whole game in the program that also draws it. `Solo::tell` takes the same `Up` messages as the socket,
`Solo::take` gives the same `Down` messages, and `Solo::step` moves the world by a twentieth of a second. The crate has
no clock, no files, no threads and no random source: whoever uses it gives the ten maps, a seed and the time.

- **Front door.** `Hello` answers with the people of the save. There are up to three, with the rules for names of a server
  (`world::account`). Messages about accounts, keys and hands are refused in words. `Solo::people` gives the same list
  from a save alone, without maps and world, and how many people of it cannot be read.
- **Time.** The world stands still between two steps. When a save is opened, and when more than a minute lies between two
  steps, trade catches up: the exchanges make, use and even out their stock for up to two days, townspeople buy at the
  stalls day by day, and what lay there for three days goes back (`World::away`).
- **Save.** `Solo::save` gives one JSON text: `ermo` is the number of its form, `when` the time, `people` everybody with
  the notes they have not read and what lies on the ground for them (`lies`), `world` the clock, exchanges, stalls and the Intake. Things go by name
  (`world::saves`, as on the server), so a text of an older version opens. What no longer exists is dropped, and a note
  tells it to whoever enters. What cannot be read at all stays in `aside`, and a person there is tried again each time. A text with a
  higher number is refused: `FORM` in `solo/src/lib.rs` goes up when an older page would lose something of a new save.
- **Limits.** Whatever a file says, its numbers come into their limits when it is read: those of people and things in
  `world::saves`, those of exchanges, stalls, town and Intake in the `renew` of each. A server reads its database
  through the same code. A name that breaks the rules, or that two people share, is made to fit, and a note tells the new one.
- **What a load begins anew.** Creatures, places to gather and what creatures left. What somebody dropped by falling lies there
  again for the rest of its twenty minutes.
- **Faults.** A panic in a page ends the program where it stands and leaves the world half changed. `Solo` marks every
  call into the simulation. While the mark stands, `tell` and `step` do nothing and `save` gives the last good text.

One person can finish every quest. The seven bosses can be won alone and are meant for two or three
([COMBAT.md](COMBAT.md)). The list of the Intake begins with goods worth 2,000 cells and grows by about 500 with each container.
One person fills it by making the goods or buying them at the exchanges and shops.

One step costs 0.001 to 0.024 ms on average, depending on the map, and the slowest of 85,800 steps 0.4 ms, each taken from the quicker of two
runs, as WebAssembly in Node on an Apple M1 Pro.
Only the map with the person in it runs. Opening a game takes about 170 ms, saving 0.2 to 2 ms, and a save has 13 to 85 KB.
`cargo run --release -p ermo-solo --example pace` measures it natively. For WebAssembly:

```sh
cargo build -p ermo-solo --example pace --profile web --target wasm32-unknown-unknown
node solo/examples/pace.mjs
```

## As plain files

`make site` writes the game for a host that runs no program of ours, such as GitHub Pages, into `.build/site`:
`index.html`, the icon, the credits, and one folder with the program, its worker and `files.json`. That folder is named
after its content, so a browser never mixes two versions. Every address is relative to the page, and a second folder on
the same host changes nothing.

`files.json` gives each picture, sound and map a mark: the first ten digits of its SHA-256. A server of the game takes
the mark as a question, `art/props/verge.webp?v=<mark>`. As plain files it is in the name,
`art/props/verge.<mark>.webp`. Such an address holds one content for good: a browser may keep it for ever, an unchanged
file keeps its address from version to version, and two versions lie side by side.

Two lines in the head of the page say which kind of place it is:

| Line | Content |
| --- | --- |
| `ermo-home` | `server`: accounts and the world are on the server of the page. `here`: both are in the browser |
| `ermo-assets` | empty: a server of the game hands the files out. `.`: they lie in the folder of the page. `https://…`: they lie there |

`make site` also writes into the page what a server says in headers: the size of the program, for the bar while it loads,
and the policy of what the page may load (CSP). `ermo-release` is the time at which the page was made, in seconds since
1970. `make serve` shows the site on this machine with the headers of GitHub Pages, and `check/site.mjs` plays it in both
forms, from one host and from two.

**Pictures, sounds and maps on another host.** `make assets` writes them to `.build/assets`, with a `_headers` file for
Cloudflare that lets every page read them and every browser keep them, and `releases.json`, the files of the last three
versions. `cdn/missing.js` answers for what is not there, and nobody keeps that answer. `make site ASSETS=https://…`
leaves them out of the page and names that address. The program, its worker and `files.json` stay with the page: a
browser takes a worker only from there.

**When a file does not come.** A refusal is asked again twice, past the cache of the browser. When nothing comes in on
any request for ten seconds, the page drops the requests that wait and asks again, up to five times. Every piece that
arrives counts, so a slow line keeps its requests. A page that the browser had kept, and whose folder has made way for a
newer one, asks to be loaded again.

A new version goes up in this order, so that a page always finds its files:

```sh
make assets ASSETS=https://ermo-assets.example.workers.dev   # the first time without ASSETS
npx wrangler@4.177.0 deploy --config cdn/wrangler.jsonc      # replaces everything at the address
make site ASSETS=https://ermo-assets.example.workers.dev
```

With `ASSETS`, `make assets` reads `releases.json` at the address, fetches what the last two versions there need and the new
one lacks, and puts it beside the new files. A page that was opened before the upload goes on. `make site` ends with an
error when a file of its version is missing at the address. Both go on asking for three and a half minutes, because a new
upload is not everywhere at once. The Pages workflow of the collection builds the page this way and has the address in
`ERMO_ASSETS`, so the upload comes before the push. When the game does not build there, the workflow ends with an error
for the whole collection, and what is published stays as it is.

## Saves

One SQLite file (`DATA`), passwords as Argon2 hashes, characters as JSON with names. The
world runs in a thread of its own and saves every 30 seconds, when somebody leaves and
on shutdown. Whoever loses the connection stays in the world for 8 seconds.

**A game without a server** is JSON in `localStorage` of the browser:

| Key | Content |
| --- | --- |
| `ermo.game.0`, `ermo.game.1` | The game, in turns: a counter, a check sum, the text. The newest one that is whole counts |
| `ermo.before` | The game that an opened file took the place of, until the new one was saved sixty times, about ten minutes of play |
| `ermo.start` | The check sum of a game that is being started. After half a second in which the world runs it is cleared |
| `ermo.turn` | Counts the pages that had the game. A page that was overtaken writes nothing |

The page saves every ten seconds in play, after every change of the people, and when it is hidden or left. A page that breaks
costs the seconds since the last save. When the whole browser or the computer goes down it is up to about a minute, because
the browser brings its store to the disk only now and then.

A file is written to the slots after the world has run with it. A game whose mark still stands stopped the page: the front
door says so, offers it as a file, and tries it again only on a click. Every save and every file names the `ermo-release`
that wrote it, and a page of an earlier release leaves it alone.

## Numbers

`rules/src/numbers.rs` holds those that several crates share.

| What | How much |
| --- | --- |
| Steps and frames a second | 20 and 10 |
| Highest level, highest level of a craft | 30, 20 |
| Places in the bag, the stash, the bar | 40, 80, 8 |
| People and hands of an account, hands awake | 3, 10, 3 |
| Handling charge of an exchange, for a person and for a hand | 4%, 25% |
| Charge that a hand loses outside a hold | 1 in 10 seconds, of 100 |
| A day | 24 minutes |

## Work side by side

- Run Blender, cargo, `still` and long encodes through `tools/heavy`. It runs
  one of each of the first three and two of everything else at a time. All
  crates share one `target/`.
- `make still` keeps a copy of `content/` and `maps/out/` in `.build/still`, and
  `make server web STILL=1` (or `play`, `look`, `run`) builds from it and plays
  on it, so that client and server fit while the originals change. By hand the same is
  `ERMO_CONTENT=<copy>/content` for cargo and `MAPS=<copy>/maps` for the server.
- Every source by others is CC0, in the public domain, MIT, CC BY or, for fonts, OFL, and has a row
  in [credits/](credits): picture or sound, title with link, author, terms.

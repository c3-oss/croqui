---
name: croqui-ermo
description: Change, run, test or debug ermo, the isometric online game in Rust. Use for work on its rules, simulation, server, saves, renderer, interface, sound, browser or desktop client, and to play or picture the game without opening a window.
---

# Work on ermo

`2026-12-24-ermo/` is a game in Rust: a simulation of ten maps, a server
around it, and one client for the browser and the desktop. Run every command
in that folder. Read `design/TECH.md` first: folders, space, sheets, messages
and saves. `design/SYSTEMS.md` tells how it plays, and `design/GUIDE.md`
builds a small copy in twenty steps and says where each part lives here.

Items, creatures, quests, people and maps are data: use
[croqui-ermo-content](../croqui-ermo-content/SKILL.md). For sprites use
[croqui-sprites](../croqui-sprites/SKILL.md), for a video
[croqui-film](../croqui-film/SKILL.md).

## Find the place

| Change | Folder | Check |
| --- | --- | --- |
| Types of content, walking, shared numbers, messages | `rules/` | all crates |
| Bags, crafting, markets, quests, talk | `econ/` | `-p ermo-econ -p ermo-world` |
| Creatures, skills, hands, the clock, saved characters | `world/` | `-p ermo-world` |
| Accounts, sockets, files over HTTP, MCP | `server/` | `-p ermo-server` |
| The game for one person inside a page | `solo/` | `-p ermo-solo` |
| Ground, sprites, light, weather, particles | `paint/` | `-p ermo-paint`, then a picture |
| Screens and panels | `ui/` | `-p ermo-ui`, then a picture |
| Mixer, effects, music, their lists in `audio/` | `sound/` | `-p ermo-sound` |
| Window, network, prediction, controls, loading | `client/` | `-p ermo-client`, then play |
| The page around the browser client | `web/` | `make play` |

The check is `tools/heavy cargo test` and `tools/heavy cargo clippy
--all-targets` with these packages, clippy with `-- -D warnings` at the end.
`tools/heavy` puts builds, Blender and long runs in line, so that several
agents can share a machine.

## Keep these true

- Client and server come from the same `rules/` and `content/`. A mark over
  the content refuses any other pair. `wire::VERSION` goes up when a message
  in `rules/src/wire.rs` changes.
- `econ/` and `world/` know no clock and no network, and all chance comes from
  seeded dice. That is what makes a fault repeatable.
- Content is compiled in. Build again after a change of `content/`.
- After any change of a bag, `world/` calls `tale::check`, or quests that wait
  for a thing miss it.
- `client/` and `check/` press controls by name (`bar/bar/3`, `buttons/Bag`).
  Rename a control in all of them together.
- A refusal is a sentence for the player and leaves everything as it was.

## Look at it

Pictures go to `.build/look/`. Build once, then play by orders:

```sh
tools/heavy cargo build --release -p ermo-server
tools/heavy cargo build --release -p ermo-client --example visit
PORT=4391 DATA=.build/try.sqlite SEED=7 target/release/ermo-server &
tools/heavy target/release/examples/visit 127.0.0.1:4391 \
  "size 1600 900; account sorrel a_long_word_1; maker warden Sorrel; ready; hour 22; shot halfway; say"
```

[Looking and playing](references/looking.md) has the orders, a script that
puts a character at any level and place, single scenes, and films of one
creature. Open the pictures. A run without an error can still show a figure
inside a wall. Sound is measured: say that nobody listened.

## Keep people's things

Saves name items, skills, quests, classes and maps by id, and the step of a
quest by its number. A renamed id costs its owner the thing, and a new step in
the middle moves everybody who is on that quest. Keep old ids, put new steps
at the end, and give a renamed word of `affixes.json` its old name in `was`.
A database is three files, `.sqlite`, `-wal` and `-shm`. End the server with a
plain `kill`, then copy all three.

## The public page

GitHub Pages holds the page, and a static host the pictures, sounds and maps.
Read [publishing](references/publishing.md) before a push that changes those.

## Before you hand it over

1. Read [the traps](references/traps.md) of the part you changed.
2. Run its row of the table, then `make content` and `make check`. The whole
   check takes about ten minutes and wants a tree that stands still. For a copy
   run `make still`, then add `STILL=1` to the command.
3. Play the change once with `visit` or `make play` and look at it.
4. Say what you saw, what only a test saw, and what nobody has seen.

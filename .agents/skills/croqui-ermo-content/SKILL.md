---
name: croqui-ermo-content
description: Add or change an item, recipe, creature, skill, loot, quest, person, text, exchange, shop or map in ermo and prove that trade and fights stay sound. Use for balance, prices, drops, experience, quest steps, talk and map scripts.
---

# Change the content of ermo

Run everything in `2026-12-24-ermo/`. Content is JSON under `content/`, maps are
Python scripts under `maps/`. Both are compiled into the game. *Add something
yourself* at the end of `design/GUIDE.md` is a whole example: a material, what it
becomes, a creature, a price and a place.

## Read the part you touch

| Change | Read |
| --- | --- |
| Item, recipe, price, shop, job | `design/ECONOMY.md` |
| Creature, skill, gear, loot | `design/COMBAT.md` |
| Quest, person, talk | `design/STORY.md`, *How they talk* and *How quests move* |
| Text on signs, notes, speakers | `design/VOICES.md`, and its copy in `content/` |
| Map, spawn, gate | `maps/README.md`, `design/PLACES.md` |
| Every field and its type | `rules/src/content.rs`, `rules/src/map.rs` |

## Make the change

1. Edit the JSON by hand and put a new row at the end of its list. A tool that
   writes the file again loses its layout and hides the change in the diff.
2. Choose the id once: lower case, `_` between words. It goes into saves, so it
   stays when the name on the screen changes. Existing ids keep their spelling.
3. Give a new thing a source, a use and a price. Best is a use in another craft
   than the one that makes it.
4. A creature needs a row in `monsters/`, its skills, a loot table, a place in a
   map script and a sheet. Without a sheet a figure of clay stands in.
5. New steps of a quest go to the end. Saves hold the number of the step.
6. Change a map in its script and run the script. `maps/out/` is written by it.

## Prove it

```sh
python3 tools/economy.py faults    # "sound", under a second
python3 tools/combat.py faults     # "0 outside the limits", about 12 seconds
make content                       # names, talk, places that can be reached, missing pictures
make maps                          # after a change of props, nodes or people
```

`make content` lists missing pictures and goes on. It ends with an error at any
line that begins with `fault:`. [Limits](references/limits.md) says what the two
simulators hold you to and which number to move. When a limit is in the way,
change the content. A new limit is a decision about the game: say so.

To try numbers without touching the tree, copy `content/ maps/ rules/ tools/`
together into one folder and work there:

```sh
mkdir -p .build/trial && cp -R content maps rules tools .build/trial/
python3 .build/trial/tools/economy.py faults
python3 .build/trial/tools/combat.py faults
ERMO_TRY=.build/trial/content MAPS=.build/trial/maps/out tools/heavy cargo run -p ermo-rules --bin check
```

With `ERMO_TRY` a dev build reads that folder when it starts, and nothing is
compiled again.

Then let the real simulation judge. The table that fits the change is in
*Measures* of `design/COMBAT.md`:

```sh
ONLY=stray RUNS=16 tools/heavy cargo test --release -p ermo-world creatures_fight -- --ignored --nocapture
tools/heavy cargo test -p ermo-rules -p ermo-econ -p ermo-world
```

## See it

Build and play by orders as in [croqui-ermo](../croqui-ermo/SKILL.md): put a
character of the right level beside the place, then `fight`, `on npc`, `tap` and
`shot`. For quests, talk and maps read
[quests and maps](references/quests-and-maps.md). Look at a map by day and at 22:00.

## Report

Give the numbers before and after, from the same seeds. Say what was played,
and which part is only a calculation.

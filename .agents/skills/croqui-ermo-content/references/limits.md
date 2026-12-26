# Limits

What `tools/economy.py faults` and `tools/combat.py faults` hold the content to.
Both read the JSON and calculate. The code of the two files is the last word:
look there when a number here and the output differ.

## Trade

| Fault | Limit | Usual cure |
| --- | --- | --- |
| `orphan` | Everything has a source and a use | A recipe of another craft that takes it, or a loot table that drops it |
| `node … cells a minute` | 0.75 to 1.45 of `10 + 3.1 × level + 0.15 × level²` | `seconds`, `charges` or the loot of the node |
| `node … no map has it` | Each node stands on a map | `m.node` in a map script |
| `creature … leaves` | 0.45 to 2 times what its level is worth | Chances and counts of its loot table |
| `loop` | Nothing turns into something and back | Take one of the two recipes out |
| `trade … needs only` | A craft takes from two others and from two maps | An ingredient from elsewhere |
| `trade … nothing new between` | At most 4 levels between two new things, the first at level 1 | A recipe or node in the gap |
| `recipe … nobody needs` | Each product is worn, traded or taken by a recipe | As for an orphan |
| `run … the second run` | The second run pays 75% of the first at most | More distance between `makes` and `uses`, or a smaller `fair` |
| `the best trade run` | 150 cells a minute, mixed cargo 260 | A smaller `fair` in one of the holds |
| `only … trade runs pay` | 8 runs that pay, on 4 roads or more | `makes` in one hold, `uses` in another |
| `without leaving` | Making and selling in one hold pays `90 + 10 × level` a minute at most | Take the raw thing or the product out of that exchange |
| `shop to exchange` | An exchange pays less than a shop asks | Take the item out of the shop |
| `job …` | A job that repeats pays less than its goods cost in the same hold, and no less than an exchange gives | `cells` of the quest |
| `gear … nobody can make it` | Every piece has a recipe | The recipe |
| Pace | First 30 cells in 6 to 12 minutes, a piece of level 10 in 40 to 80, a refrigerator in 9 to 40 hours | The layer below: the price of a raw thing moves all above it |

`python3 tools/economy.py` with `nodes`, `fights`, `runs`, `gear`, `pace`, `uses`,
`trades` or `jobs` prints the table behind a line. In an exchange the price is the
value of the item when the stock is at `fair`. A good made there rests below it, one
used there above. `makes` and `uses` are pieces an hour.

## Fights

| Measure | Limit |
| --- | --- |
| A normal creature against one person of its level | 2 to 5.6 s on average over the classes, 1.2 to 8.8 s for each |
| One of a swarm | 0.4 to 3 s |
| What that fight costs | Half a life at most, for each class |
| Wind-up of a creature's skill | 0.45 s or more |
| One blow | A fifth of an outrider's life at 0.45 s, and 0.9 of a life more for each second of warning |
| A boss, alone and with care | Won 3 times in 10 or more, on average over the classes |
| The three hands | Their share of a class's damage, as `HANDS` in the file says |
| Hours to level 10, 20, 30 | 4, 15, 40, a quarter more or less |

- Too long or too short a fight: `life` first, then `armor`. Too dangerous: the
  damage of the skill, or more wind-up. Keep the warning readable: people avoid
  what they have seen.
- **Experience counts for everybody.** One more creature with much `xp` on an early
  map brings the hours to level 10 below 3 and shows as the only fault. Lower its `xp`.
- The calculation knows no neighbors, walls or company. `bosses_fight` with
  `CREWS=1,2,3` and `packs_fight` in `world/src/bouts.rs` do. A boss for two or
  three people falls in 90 to 240 seconds there.
- Every skill of a person deals its share of damage at each rank:
  `python3 tools/combat.py skills 15`.

## Gear and words

Two pieces of the same kind and level give different things. What one finds stays
below tier 5; the best is made. A word in `affixes.json` fits every kind of gear that
can carry it, because the dice do not ask.

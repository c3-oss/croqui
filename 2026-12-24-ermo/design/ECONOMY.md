# Ermo: the economy

What things are worth, where they come from, and who has to carry them. The
numbers live in `content/`. `python3 tools/economy.py` reads them and reports
costs, margins, trade runs, trades, gear, pace and jobs. `python3 tools/economy.py faults`
prints only what is out of band and ends with an error when there is any.
`python3 tools/economy.py hands` plays some days of a server, with hands and without.

## Money and time

The cell is the only money. `value` is the price of a thing where nobody is
short of it.

| Level | Cells a minute of play | One piece of gear takes |
| --- | --- | --- |
| 1 | 3 | minutes |
| 7 | 6 | about an hour |
| 10 | 11 | 40 to 60 minutes |
| 18 | 20 | a bit over an hour |
| 26 | 26 | an hour and a half to two |

The tool counts 40% of play as work that pays. Selling in one place leaves 72%
of the value, and medicine, cells and mending take a quarter of that. The first
30 cells take ten minutes. A refrigerator is worth 14,000 cells and takes about
thirteen hours of work from the ground up: 1,500 raw things from five maps, a
Shift Lead core and a Pump Six impeller. All of it weighs 266 kg and has to be in one
bag at the cold bench. It is a project for a crew and some evenings.

Prices of gear follow `5.7 × level² + 14`, times the place where it is worn:
body 1, weapon 1.1, weapon for two hands 1.35, pack and device 0.8, offhand 0.75,
head 0.6, hands, feet and tool 0.5. Gear from boss parts costs 1.6 times that.

## Raw things

| Map | From the ground | From what walks there |
| --- | --- | --- |
| Verge | `scrap_iron`, `copper_wire`, `rag`, `spent_cell`, `bittergrass`, `dented_tin` | `stray` hide and meat, `courier` rotor |
| Cinder | `char`, `slag`, `melted_plastic`, `rubber_waste` | `compactor` hydraulic ram, `raker` servo and bearing, `cinderhound` char |
| Low Water | `reed`, `silt_fish`, `brass_fittings`, `sealed_canister` | `attendant` headset, `wader` and `lamprey` brass |
| Fulfillment 9 | `coolant`, `bearing`, `servo`, `foam` | `picker` servo and bearing |
| The White | `salt`, `mirror_shard`, `lithium_brine`, `white_hide` | `bleached` white hide, `tracker` mirror shard, `adjuster` strobe unit |
| Glasswood | `glass_splinter`, `blackwood` | `glassdeer` antler, `bloomed` glass splinter |
| The Choir | `optical_fibre`, `memory_core` | `splice` live cable |

Each trade has a node for beginners and later ones that ask for its level. A node
gives two or three works and fills again in three to seven minutes. Each work brings the
first good of its node, and others by chance.

A creature leaves about `3.2 + 0.55 L + 0.02 L²` cells of things, counting found
gear at what a shop pays. Half to twice that is in band.

### Boss parts

| Boss | Leaves | Goes into |
| --- | --- | --- |
| `van` | `van_spring` | Route 9 soles, Right of Way |
| `foreman` | `sorter_tooth` | Press gauntlets, The Sorter's Fist |
| `pumpsix` | `pump_heart` | Pump regulator, Pump Six, Orchard Thorn, the refrigerator |
| `shiftlead` | `shift_core` | Supervisor visor, Last Dispatch, Noon, the refrigerator |
| `noon` | `noon_mirror` | Mirror door, Noon, Pump Six |
| `orchard` | `orchard_heartwood` | Orchard coat, Orchard Thorn, The Sorter's Fist |
| `lossadjuster` | `adjuster_seal` | Right of Way, Last Dispatch, Settled Claim, Final Notice |

Boss parts can be sold. Bosses sometimes leave the piece of their own level. The
six weapons of level 28 come only from makers, and each needs parts of two bosses,
so the early ones stay worth a visit. Where fewer than three kinds of gear can be found
at the levels of a creature, it leaves gear of the nearest lower levels.

## Who needs whom

| Trade | Works at | Needs from others |
| --- | --- | --- |
| Salvage | any hold | edges and tubes (foundry), fuel (chemistry), boards (electrics) |
| Foundry | Halfway | acid (chemistry), gaskets (tailoring), tallow (kitchen) |
| Electrics | any hold, Saint Relay for lenses, radios and processors | resin (chemistry), glass (foundry), panels (cold work) |
| Chemistry | Tether | glassware (foundry), filters (tailoring), tallow (kitchen) |
| Tailoring | Tether, any hold for simple work | rubber (chemistry), fasteners (foundry), tallow (kitchen) |
| Kitchen | any hold | fuel (chemistry), warm cells (electrics) |
| Armory | Halfway, Saint Relay for the finest | steel (foundry), leather (tailoring), batteries (electrics) |
| Cold work | Tether | motors (electrics), valves (foundry), insulation (tailoring), solvent (chemistry) |

One long chain, as an example. Reed and rags become cloth in Tether, with foam from
Fulfillment 9 it becomes insulation, with steel from Halfway an insulated panel,
with compressors that hold motors, valves and refrigerant a refrigerator.

Stripping turns parts of machines into parts for people: rotors and servos into
bearings, rams into valves, strobes into lenses, live cable into coils.

Refined things and parts keep 9% to 45% over what goes in. Gear costs its maker
about 80% of its plain value, and the quality of a good hand is the profit.

From trade level 7 on, larger works of known things use less for each: six steel
plates at once, a rack of jerky, five tables for the whole hall. They keep the levels
between two new things busy. No trade goes more than four levels without a new recipe
or a new place to gather, and `economy.py trades` names who needs each product: other
makers, the exchanges, whoever wears it, or whoever uses it up.

Five great works leave the hands of their maker at the exchanges: refrigerator, generator set,
radio station, water still and clinic case. Two holds want each of them, have none of
their own, and use one in about two hours.

## A life from one trade

`econ/tests/careers.rs` lets a person live from one trade alone, two hours a day, with the
recipes, exchanges, stalls and maps of the game: it gathers, buys, makes, carries, and
sells to the exchanges and to 36 people on the stalls who buy one piece of gear a day each.
Nobody attacks it. Cells an hour of work, for one who walks as far as its level allows, and
in brackets for one who never goes beyond the Verge:

| Trade | Level 1 | 5 | 10 | 15 | 20 | made at the bench, at 20 | Hours of work to 5, 10, 15, 20 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Armory | 1,009 | 1,088 (1,088) | 1,840 (1,766) | 5,050 (3,016) | 8,170 (7,325) | 79% (84%) | under 1, 5, 9, 14 |
| Chemistry | 1,285 | 1,701 (1,721) | 2,904 (1,998) | 3,725 (2,266) | 4,146 (2,422) | 12% (71%) | under 1, 2, 4, 8 |
| Cold work | 1,247 | 1,548 (1,548) | 3,580 (3,412) | 5,273 (4,044) | 6,639 (5,236) | 76% (82%) | 2, 7, 10, 16 |
| Electrics | 1,368 | 1,487 (1,487) | 2,298 (2,150) | 3,608 (2,953) | 7,078 (5,908) | 77% (98%) | under 1, 3, 6, 10 |
| Foundry | 1,163 | 1,744 (1,703) | 2,996 (2,288) | 3,831 (2,518) | 4,421 (2,713) | 22% (67%) | under 1, 2, 4, 10 |
| Kitchen | 1,061 | 1,345 (1,232) | 1,868 (1,805) | 2,924 (2,231) | 3,461 (2,589) | 50% (55%) | under 1, 1, 3, 9 |
| Salvage | 1,000 | 1,022 (1,022) | 1,697 (1,095) | 2,240 (1,450) | 3,385 (1,882) | 21% (32%) | under 1, 2, 5, 13 |
| Tailoring | 960 | 1,392 (1,366) | 2,354 (1,758) | 3,441 (2,763) | 4,475 (3,356) | 68% (71%) | under 1, 2, 5, 16 |

- Income grows from level to level. Single levels fall up to 13% under the best earlier one, or up
  to 19% for one who never goes beyond the Verge, and two runs differ by about as much.
- The first three levels are mostly gathering, with 0 to 28% from the bench. A walking founder,
  chemist or salvager gathers to the end; at home the first two live from the bench.
- Armory, electrics, cold work and tailoring earn two thirds and more at the bench, with parts
  that other trades make.
- On a server with nobody else, the townspeople are the only buyers of gear. Cells an hour of work for one person there,
  who walks as far as the level allows, without what the town buys and with it (`ALONE=0`, `ALONE=1`); one number
  where both are the same:

  | Trade | Level 1 | 5 | 10 | 15 | 20 |
  | --- | --- | --- | --- | --- | --- |
  | Armory | 1,030 → 1,022 | 1,050 → 1,233 | 1,297 → 1,760 | 2,112 → 2,711 | 2,259 → 2,678 |
  | Electrics | 1,361 → 1,379 | 1,551 → 1,530 | 2,197 → 2,120 | 3,142 → 3,617 | 4,213 → 4,481 |
  | Salvage | 986 → 1,020 | 1,038 → 1,063 | 1,610 → 1,828 | 1,824 → 2,248 | 1,991 → 2,315 |
  | Tailoring | 986 → 979 | 1,400 → 1,339 | 2,259 → 2,618 | 2,906 → 3,206 | 3,147 → 3,698 |
  | Chemistry | 1,280 | 1,648 | 2,951 | 3,938 | 4,068 → 3,907 |
  | Cold work | 1,261 | 1,544 | 1,656 | 2,622 | 2,450 |
  | Foundry | 1,130 | 1,723 | 2,975 | 3,719 | 4,282 |
  | Kitchen | 1,099 | 1,395 | 1,868 | 2,752 | 3,296 |

  From level 4 to 18 every trade that lives from gear stays at or under the best trade without the town, within 3%. Electrics
  is 12% above it at level 19 and 5% at 20, as much as two runs differ, and is among the best there without the town too.
- Each level of a trade asks `30 + 14 × level²` experience. Work far below the level of
  its maker teaches less.

## The three exchanges

Each deals in 45 to 53 goods. Stock rests at `fair + (makes - uses) / 0.45`
(`econ/src/market.rs`), which puts the price of a good at one of five places:

| | Price over value | Halfway | Tether | Saint Relay |
| --- | --- | --- | --- | --- |
| Plenty | 0.72 | iron, steel, fasteners, warm cells, char, bittergrass | salt, reed, fish, solvent, rubber, cord, coolant, acid, jerky | mirror shards, lenses, salt, brine, glass splinters, blackwood |
| Enough | 0.84 | rags, coils, slag, plastic, tubes, tinned stew | cloth, resin, diesel, refrigerant, leather, insulation | glass, lithium salt, fiber, radio cores, white leather |
| Level | 1 | bandages, tins, motors | canisters, bearings, brine, cell packs | servos, boards, ampoules, batteries |
| Wanted | 1.18 | salt, cloth, leather, diesel, blankets, tinctures | iron, valves, glass, motors, wire, char | clinic doses, cloth, tubes, suppers, filters |
| Short | 1.44 | solvent, rubber, jerky, refrigerant, acid, mirror shards, radio cores, cold boxes | steel, coils, bittergrass, rags, fasteners, warm cells, lenses, glass splinters | diesel, blankets, warm cells, tallow, stew, coffee, insulation, cold boxes |

What people make lies there 1.6 times as deep as raw things of the same value, so a maker
can sell a batch before the price gives way.

The best first runs with one good, 45 kg and 400 cells: steel plate from Halfway to
Tether, lenses and glass splinters from Saint Relay to Tether, acid, jerky, rubber and
solvent from Tether to Halfway, refrigerant to Halfway, insulation and diesel to
Saint Relay. They bring 70 to 140 cells a minute. The second run in a row brings
half or less, and an hour gives back a fifth to a third. A mixed cargo holds
longer: 298, 218, 162, 141 for the first four between Halfway and Tether.

Gear, stripped boss parts, processors and compressors change hands on the
stalls, between people. A person has 24 places there in each hold.

## The town

People of a hold buy gear from the stalls there: weapons, clothes, packs, devices and tools that a person or a hand
made. What is found goes to the shops. They pay up to the usual price, which is the value times quality and wear, and
never more. At the usual price a piece lies for 40 to 60 minutes, at half of it for 4 to 6 (`econ::market::Town`).

In a day the town buys from one account, its person and its hands together and in all holds:

- four pieces (`TOWN_BUYS`),
- one of a kind (`TOWN_ALIKE`),
- for 2,500 cells in all (`TOWN_SPENDS`).

Each townsperson buys one piece a day, so Halfway takes 23 from all players together, Tether 22 and Saint Relay 12. What players
buy does not count. The day is that of the clock of the server, from midnight UTC. The stalls keep their 4%. The seller reads
who bought the piece, and under *Yours* what the town still buys today; whoever was away hears at the door what waits.

The purse holds the trades level at the top. A masterwork is worth six times a plain piece, 16,500 cells for a mirror cloak
with parts for 2,200; the town gives 2,500 for it at most, and the rest is for another person to pay.

## Shops

A shop asks 1.4 times the value and always has its goods. It pays 0.3 of the worth
for goods and 0.1 for gear, and at least one cell for any piece of gear. Shops carry what a beginner needs and what keeps
someone alive. Everything above level 9 comes from people, creatures or bosses.

## Jobs

Ten of the 33 jobs can be done again after 4 to 8 hours. One of those pays what the
asked things cost in its own hold at rest, or a little less, and a little more than
the exchange there gives for them. Its wage is experience and trade. A hand pays 25% on
what it buys, so with goods bought in the same hold it loses cells. `w_kilos` pays 65
for slag that costs 36 in Halfway, because Marisol stands in Cinder. A job that is
done once pays for its place in the story.

## Hands

A hand finds less on creatures far below its level: all of it down to 4 levels below, an eighth less for each
level after that, and a quarter from 10 below on (`numbers::hand_finds`). It holds for cells and things. Experience
and jobs stay whole, and so does what a hand gathers. A person finds everything at any level, also beside a beginner.

Gear wears on a hand at half the rate of a person's.

`what_hands_earn` in `world/src/trial.rs` measures an hour of a hand at work: what it slays, how often it
falls, what it pays for charge, mending and bandages. `HOUR` in the tool holds eight such hours for each work, ground and level. Cells an hour
of one hand after all costs, on the ground that paid best, and falls an hour:

| Level | Hunts alone | falls | Hunts as one of three | falls | Gathers | falls |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | 756, Verge | 0.0 | 349, Verge | 0.0 | 567, Verge | 0.0 |
| 10 | 836, Cinder | 0.3 | 899, Verge | 0.1 | 756, Verge | 0.0 |
| 15 | 1,247, Cinder | 0.5 | 1,205, Low Water | 2.2 | 751, Verge | 0.0 |
| 18 | 1,300, Low Water | 0.8 | 1,192, Low Water | 1.5 | | |
| 20 | 883, Low Water | 0.6 | 847, Low Water | 1.2 | 864, Verge | 0.0 |
| 22 | 1,736, Low Water | 1.1 | 1,308, Low Water | 1.3 | | |

A lookout hunts alone; the three are a porter, a lookout and a fitter. Hunting from level 15 on is 36 measured hours
a number, and such a number is good to about 100, on Low Water at level 15 to 160. The others are eight hours, and move
by 100 to 200 where hands fall. At level 10 Cinder and the Verge pay the same within that: 836 and 826
alone, 829 and 899 in a crew. From 15 on the Verge pays a hunter less than ground of its own level: 632 and 577
alone, 384 and 313 in a crew. Level 20 is the weak spot: a hand earns about 30% less there than at 18, alone and in
a crew. The White gives no hand of level 20 a living.

From level 15 to 22 the three together bring 12 to 22% more than the same three each alone on its best ground. The porter
gains by it: alone it earns 227 to 633 cells an hour in Cinder, on Low Water and in Fulfillment 9. A lookout alone earns
more than the average of the three.

On the ground of the table a gatherer spends 4 to 9% of what it earns and a hunter 16 to 53%, most of it on charge, then on bandages.
Mending costs 6 to 125 cells an hour from level 10 on.

### Hands and their person

Whoever has more machines gets further, and that is meant. Three hands of one account, each at work for itself
for eight hours a day, bring 8 to 24 times what their person earns in two hours, alone on a server:

| Level | They gather, cells a day | They hunt | Their person, two hours |
| --- | --- | --- | --- |
| 1 | 5,000 | 14,800 | 620 |
| 5 | 6,900 | 13,600 | 660 |
| 10 | 13,800 | 21,800 | 1,340 |
| 15 | 22,700 | 25,600 | 1,830 |
| 20 | 28,000 | 25,900 | 2,600 |

This table and the next two come from the model in `tools/economy.py`, which plays days of a server with the measured
hours. For hands that gather it is half too low at level 5 and a third too high at level 20. For a lookout alone the hours in
`HOUR` are 15% under the table above at level 15, and 11% at level 20.

What a person has and hands do not:

- **The exchanges.** They add 4% to what a person buys and 25% to what a hand buys, and nothing for a person in the hour
  after a container opens. Whoever makes or carries lives from buying. In the same eight hours, alone on a server, a
  person earns this many cells an hour, and a hand this many:

  | Level | A person makes | A hand makes | A person carries | A hand carries |
  | --- | --- | --- | --- | --- |
  | 5 | 660 | 390 | 1,510 | 570 |
  | 10 | 1,270 | 660 | 1,270 | 530 |
  | 15 | 1,830 | 900 | 1,200 | 450 |
  | 20 | 2,020 | 970 | 1,190 | 440 |

- **Pace.** A node takes a hand three times as long.
- **Charge.** A person walks outside a hold for nothing. A hand loses one charge every ten seconds and fills it with warm cells.
- **The story.** 28 quests that pay 9,000 cells in all, and two of the 33 jobs.

With twenty such accounts and sixteen people without hands, cells an hour of play:

| Three hands of each account | Raw goods, price over value | A person gathers | makes | carries | hunts |
| --- | --- | --- | --- | --- | --- |
| none | 0.94 | 858 | 602 | 448 | 1,001 |
| gather | 0.71 | 614 | 1,165 | 618 | 906 |
| hunt | 0.83 | 793 | 999 | 587 | 941 |
| two gather, one carries | 0.69 | 631 | 996 | 282 | 918 |
| gather, make, carry | 0.90 | 750 | 332 | 169 | 988 |

Hands that gather make raw things cheap: a person who gathers beside them earns a quarter less,
and one who makes things nearly twice as much. Where hands take up a trade themselves, its people feel it.

Trade between two holds is a small pie that fills slowly. All goods between Halfway
and Tether together yield about 650 cells an hour to a person who takes each gap as it
opens, and 298 to a hand, which pays the handling charge. A round every four minutes
with fixed amounts outruns the exchange and loses. `python3 tools/economy.py towns` prints the table.

## Gear

Every piece has a reason and a price: plate slows, a hammer that hits harder
swings slower, glass fingers cost life, a hauler frame costs charge. Armor of a full
heavy set stops about half of a blow at its level, a light one about a fifth.

Weapons follow `8 × 1.075^(level - 1)` damage a second, 1.3 times that for two
hands, 0.82 to 0.9 for those that reach, and 1.12 for those from boss parts.
Drawbacks buy the rest.

| `Stat` | Unit |
| --- | --- |
| `damage`, `*_damage`, `attack_speed`, `crit_*`, `move_speed`, `cooldown`, `healing`, `find`, `yield`, `resist_*` | share, 0.1 is 10% |
| `life`, `charge`, `armor`, attributes, `life_on_hit` | points |
| `life_regen`, `charge_regen` | points a second |
| `carry`, `light` | kilos, meters |

In what one eats and drinks, `regen` and `fed` are life a second (`fed` between
fights), `warm` is a share of cold resisted, `haste` and `fury` are shares.

A kit takes 25 wear off the most worn thing one wears, of a level up to that of the
kit: `patch_kit` 10, `repair_kit` 20, `master_kit` 30.

## Words

`affixes.json` holds 25 words before a name and 24 after it. Every kind of gear
has at least one of each. Amounts run from level 1 to level 30, and a word is
worth about a third of a piece of its level.

A word before a name fits every item of its kinds. It names a condition, a habit or
a character (*Tested*, *Restless*, *Stubborn*), so that it goes with a hammer as well
as with a syringe. Behind a name, places and shifts have capitals (*of Exit 41*) and
other phrases have small letters (*to be returned*), except what is stamped on the
thing (*marked FRAGILE*).

`was` holds former names of a word, so that saved gear keeps it after a new name.

## Changing it

1. Change the content.
2. Run `python3 tools/economy.py faults`. It checks names, margins, loops,
   orphans, trades that lean on nobody, gaps between levels, nodes on no map,
   runs, profits without leaving a hold, loot, pace, and the pay of jobs.
3. Run `cargo run -q -p ermo-rules --bin check`.

A new thing needs a source, a use and a price. When the price of a raw thing
moves, everything above it moves: read the `keeps` column.

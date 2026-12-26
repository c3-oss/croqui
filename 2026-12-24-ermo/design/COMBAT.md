# Ermo: combat

What a skill, a blow and a creature mean. The numbers live in `content/`, and
`tools/combat.py` reads them and measures the fights.

## How a blow is counted

```text
person    roll(weapon) × speed(weapon) × power × (1 + damage + damage of its kind) × fury
creature  power × grown(level)                                     × fury
```

- A skill counts on one second of the weapon, so a slow one and a quick one serve it
  equally: `power` 2 is what the weapon does in two seconds. The free strike counts on
  one blow, without `speed`.
- `roll` is even between the two damages of the weapon. `power` at rank `r` is
  `power + more × (r - 1)`. A blow without `harm` takes the kind of the weapon.
- A blow of a person is critical with `crit_chance`, and then counts
  `1 + crit_damage`. Creatures have no critical blows.
- Then the one who is hit: `× (1 - armor)` for blunt and pierce,
  `× (1 - resist)` for every kind it has a resist for, `× (1 + exposed + marked)`,
  `× (1 - guard)`. A shield is used up before life.
- Blows of creatures vary between 0.9 and 1.1.
- Whoever has outgrown a creature feels it: from the third level of difference on, each takes
  4% off its blows and wounds, at most 40% (`cast::above`).
- Blasts, strikes and beams stop at what is tall.
- Armor of creatures is as written. It does not grow with their level.
  `numbers::stopped` takes the level of the one who strikes.
- Healing by a person counts `1 + healing` of the healer.
- `life_on_hit` pays once for each act that hits somebody, however many it hits.

| Rule | Counts |
| --- | --- |
| Shock on someone who is chilled, or who stands in water | × 1.25 |
| Bleed on a beast | × 1.5 |

## Time

- `windup`, then the acts land, then `recover`. `rest` starts when it lands.
- A skill of a person takes `(windup + recover) / (1 + attack_speed)`. Rest is
  `rest × (1 - cooldown)`, never under half.
- The free strike takes `1 / (speed of the weapon × (1 + attack_speed))` in all,
  with wind-up and recovery in the proportion that is written. Its reach or range
  is that of the weapon.
- Everyone may walk while recovering. Winding up holds the feet.
- The aim is fixed when the wind-up begins: that is what makes it possible to
  dodge. A creature that aims at someone aims at where they stood.
- Steps and skills that arrive during one's own blow wait for its end, in order, at most 16.
  Stun, root, falling and travel let them go.
- The roll and every skill with a `dash` may break off a wind-up or a recovery of
  one's own. What is broken off costs nothing.
- A push or a pull of more than two meters breaks the wind-up of anybody but a boss.

## Acts

They run in the order written.

| Act | Here means |
| --- | --- |
| `strike` | Everyone whose body touches the wedge. `reach` counts from the edge of the body of the one who strikes |
| `shoot` | `count` shots fan evenly over `spread`. With `spread` 360 they go all around. `burst` hurts around the place where the shot ends. `push` below zero brings the one who is hit |
| `blast` | Around the aim: oneself for `own` and `way`, the place for `point`, the creature for `target`. `delay` counts from the landing, and the circle is drawn on the ground meanwhile |
| `field` | `power` is for every tick, not for a second. `heals` too, as a share of life. `more` adds to `power`, or to `heals` in a field without power |
| `dash` | Below zero goes backward. With aim `point` it ends there if that is nearer. It stops at walls. With power it hits everyone it crosses once. What is written after a dash happens where it ends, and what is written before it, where it began |
| `heal` | A share of the whole life of the one who is healed. Below zero it costs life: a person keeps at least 1, a creature may die of it, and then leaves nothing |
| `give` | With `who: foes` and no radius, to the target. With `who: friends` and aim `target`, to the target, or to oneself when nobody is there |
| `push` | From or to the aim, everyone within `radius`. Nobody passes the center. It moves in a quarter of a second, and a blast written after a pull waits for it |
| `beam` | `power` is for a second. `sweep` turns it by that many degrees, half before the aim and half after. The one who holds it stands still and it ends if they are stunned |
| `chain` | The target, then `jumps` times the nearest within `range` that was not hit. Each jump keeps 85% |
| `summon` | At the level of the one who calls. What a creature calls gives no experience or loot and does not call, an ordinary creature calls only below 60% of its life, and nobody calls while two called ones stand near, a boss while as many stand near as people fight it, and one more; what a boss calls has half the life and a third of the blows of its kind. A new helper of the same kind replaces the old one |
| `trap` | Lies until someone comes within `trigger`. One person has at most three |
| `hack` | Works on stale ones that are neither boss nor named, and of a level up to one's own + 2. They keep their skills and fight for the operator |
| `raise` | Everyone who is down within `radius` |

A helper and a hacked machine follow, fight what stands near, and come back when their
owner is more than 16 m away. A helper has the life and the blows of its level, and 15% more for
each rank of the skill after the first. Its blows count as those of its owner.

## Effects

The strongest of a kind holds, and a new one renews the time. Damage effects from
different people add up.

| Effect | `power` |
| --- | --- |
| `burn`, `poison`, `bleed` | Damage a second. From a person, a share of one second of the weapon with their bonuses. From a creature, a number that grows with its level. Fire, toxin and pierce. Armor does not stop them |
| `chill` | Slower to walk and to act by this share |
| `slow` | Slower to walk by this share |
| `root` | Does not walk. May strike and roll |
| `stun` | Does nothing. A second `stun` or `root` lasts half as long, a third a quarter, and the next does nothing until ten seconds pass without a new one |
| `shocked` | Takes this share more from shock |
| `exposed`, `marked` | Takes this share more from everyone. `marked` shows on the ground and on the map |
| `weak` | Hits softer by this share |
| `silence` | Only the first skill of a creature works, or the free strike of a person |
| `dark` | The lamp of a person gives a third, and foes are named and marked only within four meters |
| `haste` | Walks and acts faster by this share |
| `fury` | Hits harder by this share |
| `guard` | Takes this share less. At 1 nothing arrives, not even effects: the roll |
| `fed` | From a meal: life a second, away from fights |
| `warm` | From a meal: this share more resist against cold |
| `regen` | From a skill, a share of life a second. From a thing one uses, life a second |
| `shield` | From a skill, a share of the life of the one who gets it |
| `hidden` | Cannot be aimed at and is hard to see. Ends with the next blow |
| `taunted` | A creature goes for the one who did this |
| `hacked` | Fights for the operator |

Bosses: `stun`, `root`, `silence` and pushes last a quarter as long, and they are
never hacked or pulled.

## People

Everyone knows the free strike of the class and the roll from the start. They cost
no point. The roll is untouchable for its first 0.3 s, and costs 4.

## Creatures

- **Level.** Any between the two of the creature that the map also has.
- **Choice of a skill.** Among those that have rested, whose `near` and `far`
  fit the distance between bodies, one by `weight`. Between two skills a creature
  waits 0.3 to 0.9 s. At most two aim at one person from more than 3 m at the same moment, the others
  wait for their turn; a boss, a swarm and a stampede do not count. A swarm lets at most four act on one
  person at a time, the others circle.
- **Notice.** Within `sight`, half of it in the back and for someone in the dark
  without a lamp. A person with more light than 10 is seen from 25% further. A pack
  tells its members within 9 m. Then it says one of its `lines`, one in three times
  and never two creatures at once. Somebody who already has three after them is noticed by others only
  within 40% of `sight`. A calm boss notices within 14 m: whoever comes nearer begins the fight.
- **Arriving.** A person who arrives on a map is neither chosen nor hurt until the first step, skill or
  touch, at most 90 s. A slow line loads a map in that time. What arrives in the first two seconds was meant for the
  map before and does not end it.
- **Safe places.** Whoever hunts stops at the border, gives up and goes home.
- **Giving up.** A creature chases 18 m from its home, and up to 28 m while blows fall: past 18 m it turns back
  after four seconds in which nobody was hurt. At home it mends in three seconds. It also gives up on somebody it
  has not seen for ten seconds, and a sentinel on somebody who stays beyond its longest skill for as long.
- **A boss and its hall.** A boss that was drawn more than 16 m from its lair walks back while it fights. It keeps
  a fight for 40 s with people behind cover, lets go of those who stay more than 24 m from the lair for five
  seconds, and mends whole when nobody is left. It never begins a fight with a charge. While it fights, creatures
  that live more than 18 m from its lair neither notice nor chase people within 18 m of it. Whoever wounds one of
  them from in there gets the answer.
- **Rewards.** Everyone in the crew within 30 m gets `xp × (0.4 + 0.6 / people)`,
  then `× (1 - 0.1 × (own level - its level - 3))` between 0.1 and 1. Each
  member of a crew of n rolls the loot with a chance of `0.4 + 0.6 / n`; bosses and named
  ones leave everyone who helped the whole table.
- **Bosses in company.** With `n` people within 28 m life counts `1 + 0.75 × (n - 1)` and blows
  `1 + 0.65 × √(n - 1)`: for two 1.75 and 1.65, for three 2.5 and 1.9, for five 4 and 2.3.

| Brain | Does |
| --- | --- |
| `rush` | Walks straight up and strikes. Alone or in twos |
| `pack` | Circles at 4 to 6 m. One goes in at a time, two in packs of four or more. All go for whoever has friends near but stands more than 6 m from them, or is under a third of life |
| `skirmish` | Keeps 6 to 10 m. When one comes under 4 it steps back for up to 1.2 s, and then holds its ground for four seconds |
| `hover` | Flies over walls that are low, stays above its target and drops |
| `ambush` | Stands still or lies until someone is within 6 m, or comes from behind when a friend already fights |
| `sentinel` | Moves little, turns to its target, covers a line |
| `caster` | Keeps 6 to 9 m, stands behind others, and steps back as a skirmisher does |
| `swarm` | Many, straight, all around |
| `stampede` | Lines up, charges through, turns, does it again. Goes for the brightest lamp |
| `boss` | Takes its skills in turn, turns to whoever hurt it most in the last five seconds |

**Named ones.** One in twenty-five from level 2 on, never a swarm or a boss: life × 3,
blows × 1.25, experience × 4, loot rolled three times with at least one piece of
gear, drawn at 1.12, and one gift for as long as it lives: `haste` 0.2, `guard` 0.2,
`fury` 0.2 or a `regen` of 1% a second. People have a first and a last name, machines a unit
number, beasts and glass the name that the nearest hold gave them.

**04:10.** Everything of the family `stale`, bosses too, stops for eleven seconds:
wind-ups end, shots already in the air fly on. They take blows as always. Experience is
the same. Bosses do not mend.

**Pictures.** `motion` of a creature: `attack` plays `attack`, `cast` plays `special` (or `cast`
where a sheet has that), `run` plays `run` or `walk`. The blow in the picture falls at the end of the
wind-up. `fx` has two bursts: the first when it begins, the second when it lands,
and `""` is none. `look` of a field is an emitter of the renderer or one of `rain`,
`rounds`, `flare`; `look` of a shot is one of `bullet`, `bolt`, `dart`, `wave`, `tracer`, `nail`,
`box`, `scrap`, `hook`, `water`, `shelf`, `arm`, `ray`, `glass`, `roots`, `cable`; of a trap `trap`.

## Six ways to stand in the road

The first active skill comes with level 1 and says what the class is for. The skill
points of 30 levels fill about six of the ten skills, so two people of one class
differ.

| Class | First five minutes | Later |
| --- | --- | --- |
| Warden | Runs in behind the door, stuns one, beats it down in its own time. Anyone it beats does less damage | Pulls everyone within seven meters onto one spot and holds them there |
| Breaker | Waits for the opening, lands one enormous blow | Pays with life for eight seconds of being unreasonable, then jumps |
| Outrider | Shoots, chalks a target, never lets it arrive. The trap holds all who stand within two meters of it, also at one's own feet | Traps the approach, leaves a flash and is already elsewhere |
| Operator | Arcs current through a group, charge to spare | Brings a drone, turns a stale machine, silences a place |
| Burner | Sets the ground alight and stands so that they have to cross it | Lays gas, sucks them in, holds the valve open |
| Medic | One bottle that mends friends and poisons the rest | Keeps a crew on its feet, and gets up those who are not |

**Together.** Ground that burns, gas and rain stay in one place, and the pull, the
backdraft, traps and roots decide who stands in it. The chalk mark, marsh gas and
demolition make everybody's blows count for more. Chemical rain chills, and what is chilled or
stands in water takes a quarter more from shock, as Low Water teaches by itself.
Quarantine pushes out of a circle, the tow line pulls into one: one of the two
has to speak first.

## Hands

A hand (`HANDS.md`) is worth taking along and is not a seventh fighter. It has a free strike, the
roll, four active skills and two passive ones, which open at levels 1, 1, 3, 6, 10 and 15. By level 30 it has nearly
every rank, so two of one model differ in gear and attributes only. Outside a hold its charge
only falls, so its skills cost 3 to 9 with long rests, and each is one clear reason to press it.

| Hand | Damage, as a share of a class | Life | What it brings |
| --- | --- | --- | --- |
| Porter | 45% | A warden's | Carries three times what most people do from its fourth pack frame on, and walks an eighth slower with all five. Draws foes with the horn, locks its knees while they strike it, and goes to stand in front of whoever needs it |
| Fitter | 35% | Three quarters of a warden's | One more of what it gathers, up to four times in ten. A snare, tape for people and helpers, and a plate off whatever the crew is hitting |
| Lookout | 60% | Two thirds of a warden's | A mark, a flare that wakes and marks what lies hidden, haste for the crew, a place where nobody gets much done |

The horn draws creatures of every family. The mark and the four screws count for everybody, so the
damage that a hand causes is more than what it deals. In a fight a hand spends up to two charge
a second, which is up to 55 warm cells in an hour of which a third is fights.

## What each one teaches

| Creature | What you see | What you learn | What it punishes |
| --- | --- | --- | --- |
| Stray | Stands and growls for a second before its first bite. Crouches before it crosses four meters | Strike first or leave while it growls. Step to the side of the crouch | Standing apart from the others |
| Courier | Hangs still above a mark | Leave the mark, hit it on the ground | Looking only straight ahead |
| Collector | Opens the clipboard | Hit it before the paragraph ends | Letting it finish: you are weak and open |
| Lienman | Raises the rifle. Three nails after a longer look | Come close, he holds his ground after one step back | Staying at his distance |
| Cinderhound | Embers at the feet, then runs past | It is the place it leaves that burns | Standing still after a miss |
| Compactor | The jaw opens, a second later it closes | Walk around it. It turns slowly | Staying in front, above all when held |
| Raker | Folds its legs | It lands where you were | Moving before it jumps |
| Wader | Lifts the hook | A step to the side; behind a wall is better | Standing in a line with it |
| Lamprey | A wake that comes closer | Kill it before the next arrives | Wading alone with several of them |
| Attendant | Starts reading, along a line | Leave the line. Kill whoever calls the next | Fighting the others first |
| Tote | Beeps three times | Burst them far off, or in the middle of their friends | Backing into a corner |
| Picker | One arm drawn back is reach, two are a slam | Stay close to its side | Running straight away from it |
| Tracker | The mirror turns and finds you | Run with the line, not from it | Open salt without anything to stand behind |
| Bleached | Heads go down together | Let them pass, strike when they turn | A bright lamp in the open |
| Adjuster | Strobe, then three shots. Kneels for the great one | Break the line of sight when it kneels | Standing still while flagged |
| Glass Stag | Rings, on a rising note | Go in after the splinters | Hitting it from within arm's length without looking |
| Bloomed | Breathes in | Fight it on clean ground, and move | Letting it choose the ground |
| Unlit | A raised hand, and the lamp dies | Watch your back for the next two seconds | Standing where only your lamp gives light |
| Splice | A cable drawn back along the floor | It is slow; everything depends on that cable | Believing that you are out of reach |

Packs mix a role that holds and a role that hurts: collectors with a lienman
behind, strays under a courier, a compactor among rakers, waders with
lampreys, one attendant behind anything, pickers over a floor of totes, bleached in
front of a tracker, an adjuster with either, an unlit behind the bloomed, splices
with attendants.

## Bosses

Each has a first part that shows its manners, a second below two thirds of its
life, and a third below one third. It says a line when a part begins. What it calls
falls quickly and is worth doing first.

| Boss | Level | Manner | Below two thirds | Below one third |
| --- | --- | --- | --- | --- |
| Route 9 | 7 | Drives fourteen meters straight, throws boxes from the side, reverses | Calls three couriers | Faster, and fumes where it idles |
| The Sorter | 13 | Claw on a place, sweep all around, three loads thrown | Hot loads that burn on, a raker | Magnet, then the claw |
| Pump Six | 17 | Footsteps, a jet that sweeps, a rising flood | Pulls everyone under itself, three lampreys | Twelve jets with room between them |
| Shift Lead | 19 | Clamps, a row of shelves crossing the floor, lights off, totes | Two pickers, three marks that grow | Everything within seven meters |
| Noon | 22 | White circles, a line like the hand of a clock, glare around the tower | Two trackers, nine rays | Noon: be twelve meters away, or raise a guard |
| The Orchard | 26 | Roots, a branch, violet air | Two bloomed, a chord nine meters wide | Draws you in, then sheds its leaves |
| The Final Adjuster | 30 | Five shots, a stamp, a write-off, a claim on one of you | An adjuster, a line of light across the hall | Two witnesses, then it closes the file |

## Loot

Every creature leaves the materials of its body, and what thinks leaves cells. One
in twenty leaves a piece of gear from one level under its own to one above. A boss
always leaves its own material, which only makers can use, and two or three pieces
of gear, and one time in three the piece that belongs to it: Route 9 soles, press gauntlets,
the pump regulator, the supervisor visor, the mirror door, the orchard coat, and from the
last one Settled Claim or the Final Notice.

## The first quarter of an hour

The Verge begins with single strays of level 1: two 30 m from the gate of Halfway, three more behind
them, out of sight of the first fight. Each growls before it bites. In trials someone who walks up, clicks twice a
second, never rolls and drinks nothing wins that fight with 80 to 95% of life. Pairs of strays and single
couriers begin about 45 m from the gate, collectors at 90 m.

The Verge asks for more in steps. These are shares of life lost, on average over the six classes, in the gear
and at the level of the creatures, 60 fights a class in the simulation (`the_first_creatures`):

| | Only clicks | Skills, medicine and a step or a roll for most announced blows |
| --- | --- | --- |
| Two strays, level 2 | 5% | 1% |
| One courier, level 2 | 6% | under 1% |
| Two couriers, level 2 | 22% | 1% |
| One collector, level 3 | 26% | 1% |
| Two collectors, level 4 | 72%, one in seven falls | 4%, nobody falls |
| Two lienmen, level 4 | 58%, one in sixteen falls | 6%, nobody falls |

Collectors stand alone at level 3. Their pairs begin at level 4, away from the lawns, the service road and
Number 12.

Falls in twenty minutes of hunting without a pause, 110 to 250 creatures, 24 runs a class (`falls_in_twenty_minutes`).
Ordinary attention avoids half of the announced blows and answers 0.2 s later.

| | With care | Ordinary attention |
| --- | --- | --- |
| Levels 1 and 2 | up to 0.1 | up to 0.3 |
| Levels 3 and 4, warden and breaker | 0.3 to 0.5 | 1.1 to 1.8 |
| Levels 3 and 4, the others | up to 0.1 | up to 0.5 |
| Levels 5 and 6, warden and breaker | up to 0.2 | 0.9 to 1.5 |
| Levels 5 and 6, the others | hardly any | up to 0.1 |

## Measures

`tools/combat.py` plays these rules with people of ordinary skill and the gear of
their level: medicine by the handful, a blow in three avoided when it is announced
for half a second, two in three when for a whole one. It prints:

```text
tools/combat.py classes      one normal creature, a named one, a pack of three, by class and level
tools/combat.py creatures    every creature against every class
tools/combat.py charge       a minute of blows: damage, charge spent and regained, when it runs dry
tools/combat.py blows        what each skill of a creature takes, and how long it warns
tools/combat.py hands        what the three hands deal, take, carry and eat
tools/combat.py bosses       alone, with two, with three
tools/combat.py skills 15    what each rank deals and costs at a level
tools/combat.py levels       experience a minute and hours to each level
tools/combat.py faults       only what is outside the limits
```

`world/src/bouts.rs` plays the real simulation on the real maps, with people who see what a client sees, step out of
announced blows, use every skill, and drink. `CARE` is the share of announced blows they answer (0.85), `LAG`
how much later in seconds, `RUNS` the fights a class. `PLAIN=1` gives them plain gear, `KEYS=n` lets them press
only the first `n` skills. Each prints a table:

```text
bosses_fight                 seven bosses, each class, alone and in crews (CREWS=1,2,3; KEEP=1 leaves the neighbours)
packs_fight                  every den of a map, each class
creatures_fight              every kind once, each class
classes_clear_ground         seconds for each creature on the same ground, by class
falls_in_twenty_minutes      the Verge, levels 1 to 6
the_first_creatures          the table of the first quarter of an hour
who_follows_to_the_boss      how many come along with somebody who walks to a boss
three_who_only_stand         three people who do nothing
cargo test -p ermo-world bosses_fight -- --ignored --nocapture
```

Bosses among their neighbours, people of the boss's level in plain gear, 16 fights a class. Share won on average over
the classes, and seconds. Care answers 85% of the announced blows, ordinary attention half and 0.2 s later,
careless people none. The gear is of tier 4 at most, so at level 30 it is of level 22.

| Boss | Alone, care | Alone, ordinary | The weakest class of these | Alone, careless | Two, ordinary | Three, ordinary | Three, careless |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Route 9 | 95%, 155 s | 89% | burner 62% | 62% | 82%, 134 s | 98%, 122 s | 79% |
| The Sorter | 98%, 166 s | 72% | burner 25% | 48% | 72%, 143 s | 96%, 121 s | 83% |
| Pump Six | 99%, 181 s | 80% | breaker 6% | 73% | 97%, 150 s | 100%, 132 s | 98% |
| Shift Lead | 100%, 184 s | 85% | burner 62% | 52% | 89%, 138 s | 100%, 116 s | 99% |
| Noon | 96%, 174 s | 68% | operator 25% | 36% | 90%, 146 s | 100%, 123 s | 95% |
| The Orchard | 90%, 225 s | 79% | warden and breaker 44% | 54% | 95%, 174 s | 100%, 143 s | 99% |
| The Final Adjuster | 77%, 270 s | 48% | breaker 6% | 27% | 83%, 214 s | 98%, 164 s | 93% |

These people use their skills two to three times as often as a person at the keys. A real fight takes longer and hurts more.

| | Limit |
| --- | --- |
| A normal creature, all classes on average | 2 to 5.6 s |
| A named one | 10 to 15 s |
| A swarm one | under 3 s |
| One creature of the Verge against one person of its level who only clicks | never wins |
| A pair of them against two skills, a bandage and a roll for each announced blow | wins at most one fight in five |
| A blow on someone who stands in it | up to a fifth of a life after 0.45 s of warning, half after 0.8 s |
| A boss for two or three | 90 to 240 s, measured in the simulation |
| A boss alone, with care and medicine | won at least three times in ten in the model |
| The slowest class against the quickest on the same ground | at most twice as long |
| Damage of a hand, on average over the levels | within 5 points of the table above, at any one level within three tenths of it |
| Level 10, 20, 30 | about 4, 15 and 40 hours |

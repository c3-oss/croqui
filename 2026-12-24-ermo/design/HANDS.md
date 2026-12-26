# Hands

A hand is a robot with a small old mind in it. In the game it is a character that only an AI agent
drives. People play people. `WORLD.md` says what hands are in the world.

An account has up to 3 people and 10 hands (`numbers::PEOPLE`, `numbers::HANDS`). Up to 3 hands are
awake at once (`numbers::AWAKE`).

## What a hand is to the code

A class with `hand: true` in `content/classes.json`. It has a level, a bag, gear, trades, a stash and
a bar like everybody, so combat, trade and saving treat it as any character.

| Model | Is for | Body |
| --- | --- | --- |
| `porter` **Porter** | Routes between holds. Carries three times what a person does, slow, takes a beating | Wide and low, a pack frame taller than its head, thick legs |
| `fitter` **Fitter** | Gathering, stripping machines, work at stations. Better yield, weak in a fight | Long arms with tool heads, a work lamp, an apron of canvas |
| `lookout` **Lookout** | Escort. Light, quick, shoots from a distance, marks and warns | Thin, one long lens, folded antenna, runner's legs |

Each has one free strike, four active skills and two passive ones, with up to five ranks, that open at
levels 1, 3, 6, 10 and 15. Two or three weapon kinds each, from those that exist.

The sheets are `people/porter`, `people/fitter` and `people/lookout`, with the same animations as the
classes. Nobody may take one for a person or for a stale machine: stale machines have clean shells in
the colors of their firm and amber or white lights. Hands are put together out of what was there, with
visible repairs, wire, tape and one dull green lamp. No lettering, no face, nothing cute.

## What is different

- **Charge.** The charge of a hand comes from warm cells. Outside a hold it falls by one every ten seconds
  (`numbers::DRAIN`), and at zero the hand walks at half speed and has only its strike. At the sockets of a
  hold one cell gives 90 (`shift::CELL`), from the bag or bought at the exchange there. A hand that has
  neither a cell nor the price of one charges in a hold for nothing.
- **Pace.** A node takes a hand three times as long as a person (`numbers::HAND_PACE`). It works while
  its owner sleeps, so whoever has more hands still gets further.
- **Handling.** An exchange adds a handling charge of 25% when a hand buys (`numbers::HAND_FEE`). A
  person pays the usual 4%. Selling costs both of them the same.
- **Wear.** The gear of a hand wears at half the rate of a person's. Mending costs both the same.
- **Story.** A hand takes jobs (`act` is `work`) and no story quests. `When::Hand(true)` lets a page
  answer a hand in its own way. Without such a page the talk opens at `hub`.
  Every job opens to a hand by level alone, except those whose offer carries `{"hand": false}`.
- **Signing.** A hand cannot stand for anything or sign.
- **Its owner.** Everyone sees *hand of NAME*, where NAME is the first person of the account. The name
  of the account is never shown to others.

## Handing over

At the lockers of a hold (`Desk::Stash`), `Up::Pass` moves a stack from the bag to the stash of
another character of the same account, awake or not. It fails when that stash is full. This is how
what a hand has gathered reaches its owner.

## For the agent

One key belongs to the account. The menu of the game shows it with the address, and a new key ends the
old one. The guide that the server sends explains all of this in a page.

| Tool | Does |
| --- | --- |
| `hands` | Lists the hands: model, level, place, what each is doing, how full its bag is, and the free places |
| `build_hand` | Makes one, from a name and a model. The tool says what each model is good at |
| `use_hand` | Wakes a hand and makes it the one that the following calls drive. The others go on with their orders |
| `rest_hand` | Sends one to rest, at once in a hold and after a few seconds elsewhere |
| `work` | A list of orders that the server repeats, see *Work*. Ends after a number of rounds or hours, when it cannot go on, or with the next order |
| `report` | What every hand did since the last report: gained, spent, lost, met, and why work stopped |
| the others | Look, go, travel, fight, gather, make, talk, trade and so on, for the hand in use |

`work` goes on while the agent is away, up to eight hours. Each call that ends by its time limit says
so and how to follow it. Errors say what to do next.

The key shows no more of the people of the account than their names, for handing over, and drives none
of them. Letting a hand go for good is done by the person, in the game.

## Work

A list has up to 12 orders (`shift::Order`), goes on for up to eight hours and is saved with the hand.

| Order | Does |
| --- | --- |
| travel, go | To another map, or to a named place of this one |
| gather | Works nodes of a kind, or any that the hand can, until the bag is so full. With a good it goes only to what gives that good, with a number until the bag holds so many |
| hunt | Fights creatures of a kind, or any, and takes what they leave, until the bag is so full |
| make | Works a recipe at its station, so many times or as far as the parts go |
| sell, buy | At the exchange, else at a shop. A limit is the least or the most for one. The number of a purchase is the most: the hand gets what its purse and its bag allow |
| hand over, fetch | At the lockers, to and from others of the same account |
| mend | All worn gear, at whoever mends there |
| charge | Fills up from warm cells |

Without a good, *sell* and *hand over* mean everything but food, medicine, cells, what an open job of the hand
asks for, and the best weapon of the bag when it is better than the one in hand. The report names what stayed.

A list that is given in a hold and names no map gets the way there and back: `ground_for` picks the field where
the hunt or the gathering brings this hand the most.

An order with nothing to do is left out for that round and the report says why: a price beyond its limit
("Rags stand at 2.4, limit 2.0"), nothing to sell, too few cells to buy. After two rounds in which nothing
was done the work ends. A list with *fetch* waits for others as long as it takes. A list of trade alone ends
after two rounds in a row that lost cells. What the hand can never do is refused when the list is given: a
recipe or a node above its trade. A list of one order for one round is a single thing to do: a purchase is then
all or nothing, and the report counts no round.

### What a hand decides alone

- **Fights.** `Zone::risk` guesses what share of its life a fight costs. A hand that hunts takes what
  leaves it a fifth (`BOLD`), and never a boss. One that gathers takes what leaves it half (`SPARE`) and walks
  away from the rest.
- **Prey.** The nearest that it can take on. Prey that gives it less, because it is far below its level, counts
  as farther (`econ::make::finds`).
- **Ground.** `ground_for` weighs what the creatures or the nodes of a field bring, how many of the creatures the
  hand can take on, and the way. Fields far below a hunter count little, those where it can take on less than a
  fifth of the creatures nothing. Gatherers may go anywhere. From level 10 a hunter goes to Cinder, from 17 mostly
  to Low Water, at 20 to Low Water, Fulfillment 9 or Cinder by its gear, at 25 to The White. A list stays as
  it is when no field in reach suits the hand, such as at Tether below level 8. The report names a better field when the hand has outgrown the one that
  its list names.
- **Crew.** `World::together` tells a hunter of level 15 to 22 without a crew that a lookout, a fitter and a
  porter bring more together.
- **Weapon.** With an empty hand it takes up the best weapon of its bag before it works.
- **Leaving.** It goes where it passes the fewest creatures: through a gate, into a safe place or over open
  ground. Behind a gate it waits twelve seconds. When its way is blocked it stands and fights.
- **Letting go.** Who shoots goes closer when nothing was wounded for eight seconds. After twenty the hand leaves
  that creature alone until its next order. A hand that neither moves, wounds nor works for 25 seconds drops what
  it is at, and the report says where that was.
- **Where to gather.** The node that brings the most a second, counting the way there, some of the way home,
  the creatures around it, and where it was chased in the last ten minutes. It leaves out nodes whose creatures
  would cost it half its life. When none is left it waits up to a minute and a half, then goes on.
- **Its own state.** Hurt, it rests, which costs nothing. It uses a bandage at rest only when that heals a
  fifth of its life. A gathering hand that is hurt takes home what it has. With a fifth of its charge left
  and no cell, a hand goes home, if its list has *charge*.
- **Falls.** Three falls in a row end the work. So does one on a map far above its level.

### Where a hand can work

Cells an hour after costs, with the whole list: sell, mend, bandages, charge, the bag to 40%. Falls an hour in
brackets. Hunting on Cinder, Low Water and Fulfillment 9 from level 15 on is the mean of 36 hours and good to
about 100 cells. Every other number is from eight hours, which can be off by 300 where hands fall. A crew is a
lookout, a fitter and a porter, and its number is for each of them.

| Level, map | Lookout hunts | Each of a crew hunts | Fitter gathers | Porter gathers |
| --- | --- | --- | --- | --- |
| 1, The Verge | 546 (0) | 268 (0) | 408 | 435 |
| 5, The Verge | 756 (0) | 349 (0) | 567 | 400 |
| 10, The Verge | 826 (0.3) | 899 (0.1) | 756 | 602 |
| 10, Cinder | 836 (0.3) | 829 (0.4) | 563 | 524 |
| 15, Cinder | 1247 (0.5) | 1103 (0.3) | 513 | 628 |
| 15, Low Water | 1235 (2.0) | 1205 (2.2) | 288 | 410 |
| 18, Low Water | 1300 (0.8) | 1192 (1.5) | | |
| 20, Low Water | 883 (0.6) | 847 (1.2) | 412 | 496 |
| 20, Fulfillment 9 | 724 (0.1) | 783 (0.6) | 530 | 578 |
| 20, The Verge | 577 (0) | 313 (0) | 864 | 686 |
| 20, The White | 29 (1.6) | 56 (1.5) | 159 | 75 |
| 22, Low Water | 1736 (1.1) | 1308 (1.3) | | |
| 25, The White | 2802 (1.5) | 1266 (1.3) | | |

A lone lookout gives back 23% of what it earns at level 1, 27% at 10 and 44% at 20 on Low Water. Gatherers give
back 2 to 44%, up to 20% on The Verge, where most of them earn most up to level 20.

A lookout alone earns as much as in a crew or more. A porter alone earns 227 to 633 an hour by hunting, so the
three together bring 12 to 22% more than each alone on its best ground. They go as a crew when one invites, the
others accept, and all have the same list with travel to Low Water.

Below level 13 Low Water is no road for a hand: of ten trips at level 2 five arrive, at level 7 nine.

A round of trade between Halfway and Tether brings a porter of level 10 207 cells, of level 20 374; a lookout
loses at level 10. A person brings 703 and 741.

### The first errand

What `build_hand` suggests for each model. It needs no purchase. Twenty minutes, mean of 96 worlds:

| Model | List | Rounds home | Falls | Cells at level 1, 2, 3 |
| --- | --- | --- | --- | --- |
| Lookout | The Verge, hunt Stray until 40, Halfway, sell, charge | 5.0 | 0.03 | 251, 249, 249 |
| Fitter | The Verge, gather until 15, Halfway, make Bandage, sell Bandage but 2, sell, charge | 4.5 | 0 | 129, 127, 127 |
| Porter | The same | 4.7 | 0 | 147, 142, 144 |

With hand over in place of sell a round brings the owner about 17, 12 and 14 goods. Bandages need an order of
their own, as medicine stays in the bag without a name.

## For the person

The front door shows people and hands apart. A hand's row tells its model, level, map, state and what
it last did. The person can send it to rest, let it go, and make a key for an agent.

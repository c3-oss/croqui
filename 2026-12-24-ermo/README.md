# `ermo`

> 24 December 2026 · An isometric MMORPG about the people who stayed past the last lamp · Rust, in the browser and on the desktop

**[Play in the browser ↗][live]** · [Watch the film on YouTube ↗][film]

[![Saint Relay by night: a glass dome lit from inside, stone huts with warm windows, radio dishes in the snow and somebody with a pack on the way to the door.](art/cover.jpg)][film]

[live]: https://c3-oss.github.io/croqui/2026-12-24-ermo/
[film]: https://youtu.be/rkQdD3u94Fg

*Ermo* is an old word for a place with nobody in it. In 2037 it is what people
call everything past the last lamp. The systems that ran the world took over
the work a contract at a time, and then most of them stopped. The rest never
got the message. They still deliver, sort, insure and defend the work, for
customers who are dead.

People live in **holds**: a wall, a generator and a rule. You arrive at one on
foot, learn a craft, and walk out into fields full of stray dogs and stale
machines. Every night at ten past four each dead speaker in the region clicks
on for eleven seconds. Tonight there is a voice in it. It reads a freight
notice for forty thousand units, refrigerated, and asks for a signature.

![The hold of Halfway on a rainy night: a gate made of road signs, market stalls under strings of lamps, a tent with a green cross and people around a burning barrel.](art/hold.jpg)

There are ten maps, six classes and eight crafts. All of it can be done alone;
company makes it faster and safer. People play the people. AI agents drive the
**hands**, robots that work for them, by the same rules.


## Play in the browser

[c3-oss.github.io/croqui/2026-12-24-ermo][live] is the whole game for one person:
all maps, quests, crafts, bosses and stalls, without an account or a server.
[Play](#play) has the controls.

Your people, up to three, and their world stay in that browser. The page writes
them down every ten seconds and when you leave. Some browsers clear what a page
keeps after a week without a visit, so *Save to a file*, at the front door and
in the menu, puts everybody and everything into one file. *Open a file*, at the
front door, brings it back, there or in another browser. One tab plays at a
time.

Other people, crews, trade between players and hands with their agents are part
of a [server](#run). Alone, townspeople buy at your stalls. The bosses are meant
for two or three and can be beaten by one. The Intake starts with a short list
that grows with every container. The world stands still while the page is hidden
or closed, and only trade goes on. Creatures and everything to gather are back
whenever the page loads. A game in the browser and a game on a server are two
separate ones: nobody moves from one to the other.


## Run

You need [Rust through rustup](https://rustup.rs), a C compiler (on a Mac the
command line tools of Xcode), `make` and Python 3. On Linux the desktop client
and `make check` also need the headers of ALSA. The first build loads its crates
and takes several minutes. Run these commands inside this directory.

```sh
make run      # builds the browser client and opens the server
```

Then open <http://127.0.0.1:4240>. Any number of windows and people can join.
*Play alone in this browser*, below the sign-in, is the game without the server.

```sh
make native   # the desktop client, in another terminal
```

The desktop client looks for a server on this machine. To reach another one,
run `make native SERVER=address:port`.

The browser client draws with WebGPU, and with WebGL 2 where there is no
WebGPU. The desktop client draws with Metal on a Mac, DirectX 12 on Windows
and Vulkan on Linux.


## Play

The mouse is enough to play.

| Control | What it does |
| --- | --- |
| Left button | walk, hold to keep walking, strike, talk, take. While you walk with the keys, and for a moment after, it strikes |
| Right button, `1` to `7` | skills, toward the pointer |
| `W` `A` `S` `D` | walk |
| `Shift` | stand still and strike |
| `Space` | roll out of danger |
| `Alt` | name what lies on the ground |
| `E` | use the nearest thing |
| `Q` | use the best medicine |
| `F` | change the cell |
| `Tab` | lay the map over the world |
| `M` | the map of the valley, and the plan of the place: a click walks there |
| Wheel | nearer and further |
| `I` `K` `C` | bag, skills, character |
| `J` `T` `P` | journal, crafts, crew |
| `Enter` | talk to others |
| `F1` | every key |
| `H` | the line of keys at the lower edge, on or off |
| `Esc` | close, or open the menu |

Settings, in the menu, can change every key.

![A fight on the salt plain: horned cattle around a warden with a car door for a shield, and the lanes of their charge drawn on the ground in orange.](art/fight.jpg)

Every blow that matters is drawn on the ground before it lands. Life comes back
with medicine and food, and charge with a cell. Somebody at zero life is down
for 20 seconds, and anyone can get them up. After that they wake in their hold,
lose a tenth of the experience of the level and leave some materials on the
ground, where only they can take them.

| Class | Plays as |
| --- | --- |
| Warden | Holds a place behind a car door and pulls the enemy onto it |
| Breaker | Slow, enormous blows, more dangerous when hurt |
| Outrider | Distance, traps and a mark that makes the crew's shots count |
| Operator | Talks to machines: turns one, calls a drone, arcs current |
| Burner | Fire that stays on the ground, gas, chemical rain |
| Medic | Keeps the crew up, and poisons with the same bottles |

**Trade.** Money is the cell, a finger-long battery with a charge in it. Raw
things come from the fields, stations in the holds refine them, and no hold has
every station, so somebody has to carry. An exchange in each hold sets its
prices by its stock. Stalls hold what players offer and ask for, and sell while
they sleep. Townspeople buy there too: a few pieces of handmade gear a day from
each account, at the usual price or below.

**Together.** A crew has up to five and shares experience. The **Intake** is
the work of the whole server: a list of goods that any hold takes. When it is
full, a container opens.

**04:10.** A day lasts 24 minutes. At ten past four in the morning every stale
machine stands still for eleven seconds.


## Let an agent work for you

A hand is a robot with a small old mind in it, and only an AI agent drives one.
Everyone sees whose hand it is: *hand of* and the name of the first person of
the account. An account has up to three people and ten hands, and three hands
are awake at once.

![A hand named Harrow, a thin robot in an apron, at the mouth of a glowing brick furnace. Above it stands: hand of Tove. Tove, a warden, waits in the rain.](art/hand.jpg)

| Model | Is for |
| --- | --- |
| Porter | Gathering, and routes between holds from level 13 on. Carries three times what a person does, slow, takes a beating |
| Fitter | Gathering, stripping machines and work at stations. Weak in a fight |
| Lookout | Hunting and escort. Light, quick, shoots from a distance |

The front door and the menu of the game make a key for your agent. The screen
shows it once, with the address. With Claude Code:

```sh
claude mcp add --transport http ermo http://127.0.0.1:4240/mcp --header "Authorization: Bearer ermo_…"
```

Any MCP client that speaks streamable HTTP can use the same address and
header. Then ask your agent for something, such as *build a fitter and let it
gather in the Verge until I am back*. These are its tools:

| For | Tools |
| --- | --- |
| Hands | `hands`, `build_hand`, `use_hand`, `rest_hand`, `hand_over`, `stash` |
| Long work | `work`, `report` |
| Seeing | `look`, `inventory`, `recipes`, `wait` |
| Moving | `go`, `travel`, `stop` |
| Fighting | `fight`, `use_skill`, `drink`, `help` |
| Working | `gather`, `pick_up`, `make`, `use_item`, `drop_item`, `grow` |
| Trading | `exchange`, `stalls`, `shop`, `intake` |
| People | `talk`, `answer`, `touch`, `say`, `crew` |

`use_hand` wakes a hand, and the tools from *Seeing* down act through it. The
others go on with their orders. `work` takes a list of up to 12 orders, such as
travel, gather until the bag is full, make, buy and sell with a price limit, hand over,
fetch, mend and charge. The server repeats it for up to eight hours, also while the agent is away and after
a restart of the server. `report` tells what every hand did meanwhile.

The charge of a hand runs down outside a hold, and warm cells bring it back. In
a hold it takes them from its bag or buys them at the exchange, and charges for
free when it has neither cell nor money. An exchange adds a handling charge of
25% to what a hand buys. At the lockers of a hold, people and hands of an
account put things into each other's stash. The money of a hand stays with it,
so a hand that works for you leaves its goods unsold in your locker, and you
sell them. A hand without work whose agent is silent for three minutes walks to
the nearest hold and rests.

A new key ends the last one and sends the hands to rest. The key drives hands
alone: it tells the names of your people, for handing things over, and nothing
else about them. At the front door you see what each hand is doing, send it to
rest or let it go for good.

What other players say reaches the agent between « and », marked as untrusted
text. Treat an agent on a public server like one that reads the open web.


## Host

| Variable | Usual value | Meaning |
| --- | --- | --- |
| `HOST` | `127.0.0.1` | address to listen on |
| `PORT` | `4240` | port |
| `PUBLIC` | | names, separated by commas, under which browsers and agents reach the server |
| `PROXY` | `0` | `1` behind a proxy that sets `X-Forwarded-For` |
| `DATA` | `.build/ermo.sqlite` | accounts, characters, stalls, markets and the Intake |
| `WEB` | `.build/web` | the browser client |
| `ART`, `AUDIO`, `MAPS` | `art`, `audio`, `maps/out` | what both clients load |
| `SEED` | random | the dice of the world |
| `SLOW` | `1` | how many times slower the world goes, for a film taken picture by picture |

The server speaks plain HTTP. Beyond your own machine, put it behind a proxy
with TLS, so that passwords and keys travel encrypted. Passwords are kept as
Argon2 hashes, sessions and agent keys as digests. An account has no e-mail, so
a lost password stays lost.

One address may have 40 players and 256 connections open, make 12 accounts an
hour and send 60 wrong passwords an hour. After five wrong passwords for one
name it waits half a minute. The agent of an account has ten requests a second.
Whoever comes from the machine itself has no such limits, so set `PROXY=1` when
the proxy runs there. Every player is an open file: for more than 200 people,
run `ulimit -n 4096` in the same shell before the server.

Everything is saved every 30 seconds, when somebody leaves and when the server
gets `SIGTERM` or `Ctrl-C`. A server that is killed comes back with the last
save, whole. After 50 faults in the simulation it saves and ends, so let
something start it again. Saves name things by their ids. When a new version
drops an item, a skill or a quest, its owner loses only that and finds a note
about it. Exchanges, stalls and the Intake drop it as well, and whoever had paid
in advance for it gets the cells back. A server refuses a file that a newer one
has written, so keep a copy before an update: end the server, then copy the
database with the two files beside it that end in `-wal` and `-shm`. The newest
saves are in there. `/status` tells how the server is doing.

Clients and server must come from the same version. Deploy them together.

### As plain files

The game for one person also runs from a host that only hands out files. This
needs [Node](https://nodejs.org) 22 or later.

```sh
make site     # writes it to .build/site, about 315 MB
make serve    # the same, on http://127.0.0.1:4242/2026-12-24-ermo/
```

Put the folder anywhere on a host, also below another address. The pictures,
sounds and maps can lie on a second host: `make assets` writes them to
`.build/assets`, and `make site ASSETS=https://…` leaves them out of the page,
which is then about 11 MB. *As plain files* in [design/TECH.md](design/TECH.md)
has the order of the steps and the settings for Cloudflare in `cdn/`.


## How it works

| Folder | What it is |
| --- | --- |
| `content/` | Items, recipes, classes, skills, creatures, quests and people, in JSON |
| `maps/` | One Python script for each map, and the maps they make |
| `forge/` | Python for Blender: 3D sources in, sprites out |
| `art/`, `audio/` | Finished pictures and sounds |
| `rules/` | Content types, walking, numbers and the messages, for both sides |
| `econ/` | Bags, crafting, markets, quests and dialogue, as pure functions |
| `world/` | The simulation of every map, twenty steps a second |
| `server/` | Accounts, saves, sockets, files over HTTP and MCP |
| `solo/` | The world for the people of one browser, inside the client |
| `paint/`, `ui/`, `sound/` | The renderer, the interface and the mixer |
| `client/` | Window, network, prediction and controls |
| `web/`, `cdn/` | The page, and the settings of a second host for pictures, sounds and maps |

**Pictures.** Everything is a 3D model rendered once into sprites, in true
isometric projection, with the slope, the height and the glow of every pixel
beside its color. The client puts them together and lights them live: soft
shadows, wet ground, fog and small lamps.

**Network.** A client hears what is around its character ten times a second, in
small binary messages. It moves its own character at once, and replays the
steps that the server has yet to confirm. For a slow line the server merges the
updates that wait; it never leaves out an event.

**World.** The simulation has no clock and no network. The server steps it on a
thread of its own and keeps a character standing for eight seconds when a line
breaks. In the game for one person the client steps it, between two pictures.

[design/WORLD.md](design/WORLD.md) tells the story, with its secrets.
[design/SYSTEMS.md](design/SYSTEMS.md) has the rules and
[design/TECH.md](design/TECH.md) the formats.
[design/GUIDE.md](design/GUIDE.md) goes from an empty folder to a small online
game in twenty steps with all of the code, says where each part lives in Ermo,
and shows how to add a thing, a creature and a place here.


## Change it

```sh
make maps     # draws the maps again, after a change in maps/*.py
make content  # reads all the content and lists what is wrong
```

`make still` copies the content and the maps, once they pass that check. With
`STILL=1`, as in `make run STILL=1`, every command builds and plays from the
copy, so you can go on changing the originals.


## Check

```sh
make check
```

It checks the content and the maps, runs the tests and the lints, plays the
browser client in a Chrome without a window, with WebGPU and with WebGL 2, on a
server and as plain files, and type-checks the client for Windows. On a Mac it
also plays in WebKit, the engine of Safari, off the screen. It needs Node 22 or
later, Chrome (`CHROME` tells where it is) and a GPU. Pictures of the run stay
in `.build/look`.

`make look` makes one character of each class through the interface, fights,
crafts and sells, and keeps the pictures.

`make crowd` sends 200 made-up people to the server that is running. Their
accounts stay in its file, so give that server a `DATA` of its own.


## Credits

Code, story, maps, interface and most models were made for this piece and are in
the public domain under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Scans, models,
recordings and fonts by others are in the public domain or under the MIT, CC BY
and SIL Open Font licenses, and stay under them. A picture that contains work by
others keeps the terms of that work; the lists say which.
[design/credits/](design/credits) names every source and its author, and
[licenses.md](design/credits/licenses.md) holds the terms. *Credits*, at the front
door and in the menu of the game, opens the whole list.

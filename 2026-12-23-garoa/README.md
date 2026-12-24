# `garoa`

> 23 December 2026 · Brazilian cities in isometric pixel art · 24 hours in a four-minute loop

**[Play in the browser ↗][live]** · [Watch the teaser on YouTube ↗][video] · Mac app and video renderer for Apple Silicon · iPhone app

[![The title Garoa over ten slanted slices of São Paulo, each in its own style: MASP, a lane of lanterns, Ferris wheels, a stepped tower, a pink LED façade, Copan in ruins, hotel guests in open rooms, a yellow tower of blocks, Sesc Pompeia in four greens and the clock tower of Luz in ink.](art/cover.jpg)][video]

[live]: https://c3-oss.github.io/croqui/2026-12-23-garoa/
[video]: https://youtu.be/uHI_TBSu6ss

*Garoa* is the fine drizzle that gave São Paulo its nickname. Here the city
is a miniature you can wander through. MASP, Copan, the Sé cathedral,
Ibirapuera and Paraisópolis share one map with rush-hour traffic, street
markets, helicopters and the capybaras of the Pinheiros river.

Four more cities have maps of their own: **Jundiaí**, **Rio de Janeiro**,
**Brasília** and **Salvador**.

Every city comes in ten styles, and each style builds it anew: a Gothic
town, a theme park, a doll's house, an engraving from 1900. Each has its own
music, street sounds, menu and controls. The avenues, rivers and landmarks
stay where they are, so every place can be found in all of them.

You can explore it by hand or let the **passeio** take over: one continuous
shot that visits the landmarks from dawn to dawn, ready to be recorded. A
three-minute [teaser][video] crosses São Paulo in all ten styles, with their
music.

![Estação da Luz under light rain in the late afternoon, with the bar of keys and styles at the bottom and the small map in the corner.](art/play.jpg)


## Run

**[Open the city in your browser][live]**. It downloads about 3 MB, then
builds the city and synthesizes its music on your machine. It needs WebGL 2
with floating-point colours, which current versions of Chrome, Edge, Firefox
and Safari have.

The Mac app also renders videos. Use an Apple Silicon Mac running macOS 14 or
later and Xcode with its command line tools. Run these commands inside this
directory.

```sh
make check
make run
```

The build produces `garoa.app` and signs it locally. The menus, place names
and controls are in Portuguese.

`make phone` builds the piece for an iPhone with iOS 17 or later and installs
it over the cable. It needs Xcode with the iOS SDK, an Apple Development
certificate on the Mac, and an unlocked iPhone with
[Developer Mode](https://developer.apple.com/documentation/xcode/enabling-developer-mode-on-a-device)
on.


## Play

The piece opens on a small menu over the living city. **Explorar** hands you
the camera, **passeio** starts the tour, and the other lines choose the city,
the style and the volumes of music and street sounds. Use the arrow keys and
Enter, or the mouse. Esc brings the menu back. The piece remembers the city,
the style, the volumes and whether the tube is on.

![The opening menu in the ten styles.](art/menus.jpg)

| Input | Effect |
| --- | --- |
| Space | Start the passeio, or stop it and stay where it is |
| Drag · W A S D · arrows · two-finger scroll | Move across the city |
| Pinch · mouse wheel · + − · double-click | Zoom |
| Q · E | Turn a quarter circle |
| Right-drag or Option-drag | Turn freely, then settle on the nearest quarter |
| [ · ] | Fly to the previous or next landmark |
| Click or drag on the small map | Go to that part of the city |
| , · . | Move the clock back or forward |
| 1–5 | Dawn, morning, midday, late afternoon, night |
| G · L | Garoa · street signs |
| C · Shift-C | Next or previous city |
| Click a slot · ⌘1–⌘0 | Choose one of the ten styles |
| P · Shift-P | Next or previous style |
| M | Smooth miniature, and back |
| T | Cathode-ray tube over pixel art, on from the start · miniature focus over the smooth city |
| N | Sound on or off |
| R | Start or stop recording |
| F · H · Esc | Full screen · hide or show the controls · menu |

On a touch screen, drag with one finger, pinch with two and tap twice to come
closer. The controls there are buttons with a picture and a word, about 44
points tall. An upright screen has them in one bar at the bottom. A wide one
has a group under each thumb, with the styles between them. The browser keeps
⌘1–⌘0 for its tabs.

![The buttons on an upright and on a wide phone.](art/phone.jpg)

Any navigation input during the passeio hands you the camera on the spot.
In the Mac app, the **Cidade** menu lists the cities and **Lugares** the
landmarks of the one on screen. A thin bar at the
bottom keeps every key on screen, with the ten styles in its middle. Keys that
act once also take clicks. The small map in the corner shows the view, the
time and the weather. Bar, map, menu, street signs and pointer are drawn anew
for each style.


## Cities

Each city is a caricature of the real one: a plan with its avenues, waters and
districts, landmarks modelled by hand, and a passeio through its day. North
turns with the map, and the Sun follows the latitude.

![The five cities seen from above.](art/cities.jpg)

| City | Places | Among them | On the map |
| --- | --- | --- | --- |
| São Paulo | 26 | MASP, Copan, Sé, Ibirapuera, Theatro Municipal, Luz, Sesc Pompeia, Museu do Ipiranga | Avenida Paulista, the Pinheiros and the Tietê |
| Jundiaí | 21 | Cathedral, Teatro Polytheama, Ponte Torta, Complexo Argos, Espaço Expressa, Parque da Uva, JundiaíShopping, Maxi Shopping | Avenida Nove de Julho on both sides of the Córrego do Mato, the railway, vineyards and the Serra do Japi |
| Rio de Janeiro | 28 | Cristo Redentor, Pão de Açúcar and its cable car, Maracanã, Sambódromo, Arcos da Lapa, Museu do Amanhã | Copacabana and Ipanema, the lagoon, the forest and the bay |
| Brasília | 22 | Congresso, cathedral, Itamaraty, Teatro Nacional, Torre de TV, Igrejinha, Palácio da Alvorada, Ponte JK | The Eixo Monumental, two wings of superquadras, Lago Paranoá and the cerrado |
| Salvador | 22 | Elevador Lacerda, Pelourinho, São Francisco, Bonfim, Forte São Marcelo, Farol da Barra, Dique do Tororó | An upper and a lower city with a green cliff between them, the bay and the open sea |

Distances are compressed and the avenues run along a grid. Buildings and
squares stand larger than life.


## Styles

Each style has its own buildings, ground, textures, vehicles and people, along
with its resolution, colours, light and outlines. They apply to the passeio,
to free navigation and to videos.

| ![The Sé cathedral at night, its square lit by street lamps among towers full of windows.](art/styles/garoa.jpg) | ![Rua Galvão Bueno as a torchlit lane of stone and slate, crowded with monks and skeletons.](art/styles/masmorra.jpg) |
| :---: | :---: |
| **1 · garoa** · Catedral da Sé | **2 · masmorra** · Liberdade |
| ![Ibirapuera on bright lawns, surrounded by roller coasters and striped tents.](art/styles/parque.jpg) | ![The Anhangabaú valley between brown and glass towers, with factories smoking by the theatre.](art/styles/metropole.jpg) |
| **3 · parque** · Parque Ibirapuera | **4 · metrópole** · Vale do Anhangabaú |
| ![The Fiesp tower with a pink façade among towers of amber and cyan windows.](art/styles/neon.jpg) | ![Copan torn open above dusty streets and ruined blocks.](art/styles/ermo.jpg) |
| **5 · neon** · Edifício Fiesp | **6 · ermo** · Edifício Copan |
| ![Hotel rooms without walls, where guests chat next to Estação da Luz.](art/styles/hotel.jpg) | ![The Theatro Municipal in yellow and cyan blocks on black.](art/styles/espectro.jpg) |
| **7 · hotel** · Estação da Luz | **8 · espectro** · Theatro Municipal |
| ![Sesc Pompeia and the Pacaembu stands in four greens.](art/styles/portatil.jpg) | ![The gardens of the Museu do Ipiranga in black ink on paper.](art/styles/nanquim.jpg) |
| **9 · portátil** · Sesc Pompeia | **10 · nanquim** · Museu do Ipiranga |

| Number | Style | The city it builds | How it is drawn |
| --- | --- | --- | --- |
| 1 | *garoa* | The real one, with apartment slabs, offices, houses and sheds by district | 64 colours of concrete, brick, trees and street lamps |
| 2 | *masmorra* | Gothic keeps, chapels, timber houses, graves, monks, knights, skeletons and a dragon | Stone in the dark, lit by torches |
| 3 | *parque* | Roller coasters, Ferris wheels, castles, mazes, ponds, food stalls and a monorail over the main avenue | Mown lawns, fresh paint and clear blue water |
| 4 | *metrópole* | Square lots on bare earth, zones, power lines, factories, wind farms and arcologies | Hard outlines and coarse dither |
| 5 | *neon* | Stacked megatowers, hives of modules, bridges, signs and lanes of flying cars | Endless night, wet blue asphalt, magenta and cyan |
| 6 | *ermo* | Gutted towers, shacks, wrecks, dunes, camps, wanderers and two-headed cattle | Dust, rust and holes in the landmarks |
| 7 | *hotel* | Rooms without their near walls, with pools and guests who chat. Each building keeps one wallpaper, floor and set of colours | Flat colours with black outlines |
| 8 | *espectro* | Cubes: ziggurats, gates, mazes and castles, each in one colour, with the landmarks rebuilt in blocks and giant ants | One bright colour and black in every block of 8 × 8 |
| 9 | *portátil* | A small town of houses, shops, gyms and pagodas between rows of trees and tall grass | Four greens on a small liquid-crystal screen |
| 10 | *nanquim* | The city in 1900: townhouses, trams, carriages, gas lamps, a gasworks and coffee fields | One bit, with dotted streets, paper pavements and shadows in engraved lines |

The sound changes with them. Street sounds have a day and a night, grow as
you come closer, and take in the rain when the garoa falls.

| Style | Music | Street sounds |
| --- | --- | --- |
| *garoa* | Bossa nova for guitar, flute and vibraphone | Traffic, buses, short horns and bem-te-vis, crickets at night |
| *masmorra* | Steel strings and a distant choir over a drone | Wind, torches, chains, crows and wolves |
| *parque* | Waltz for a fairground organ | Crowd, chain lift, screams on the drop, fireworks at night |
| *metrópole* | Light fusion with electric piano and slapped bass | Hammers, reversing trucks, factories and a far train |
| *neon* | Slow synthesizers with a gated snare | Rain on metal, humming signs, hovering cars, announcements |
| *ermo* | Slide guitar, bowed metal and silence | Desert wind, creaking iron, a Geiger counter, radio static |
| *hotel* | Cha-cha for organ, marimba and wordless voices | Chatter, splashes, glasses and door chimes |
| *espectro* | Two voices, a bass and clicks on a single bit | Marching ants and a tape loader |
| *portátil* | Four voices of a handheld console | Wind, birds and water made of chip noise |
| *nanquim* | Tango for an upright piano, heard through a horn | Hooves, tram bell, pan flute, church bell, steam train |

**M** shows the *maquete*, a smooth miniature at full resolution. In the
commands below it is style 0.


## Make videos

**Live.** Press **R** to record what you see, by hand or during the passeio.
The file goes to your Movies folder as `garoa <date>.mp4`, at the resolution
of the window. An iPhone keeps it in Photos. The video has the sound you hear. The controls, their ticks
and the recording label stay out of it. In the browser the video is a
download, MP4 or WebM according to what the browser can write.

**Rendered.** `make movie` renders the passeio frame by frame, with even
motion at any size.

```sh
make movie                                      # whole loop, 3840 × 2160, 60 fps
make movie SIZE=2160x3840 OUT=vertical.mp4      # vertical
make cues                                       # start time of each stop
make movie FROM=162 TO=180 OUT=trecho.mp4       # one passage
make movie CLEAN=1                              # without title and street signs
make movie CITY=jundiai                         # another city, by name or number
make movie STYLE=masmorra                       # another style, by name or number
make movie STYLE=3 TUBE=0                       # without the cathode-ray tube
make movie STYLE=0                              # smooth miniature
make movie MUTE=1                               # without sound
```

On an M1 Pro the 4K render runs at about 53 frames per second, so the whole
loop takes close to five minutes and about 2 GB. Videos are HEVC with AAC
sound. The picture of the whole loop joins its start, and the sound fades in
and out.

**Teaser.** `make teaser` renders a three-minute film with a beginning, a
middle and an end. It opens on a dictionary entry typed in the dark, crosses
the ten styles over 24 landmarks, shows the controls and the menu, and closes
on the city at night. Each style sweeps over the last view of the one before,
and every cut falls on a beat of the song that plays.

```sh
make teaser                                     # garoa-teaser.mp4, 3840 × 2160, 60 fps
make teaser SIZE=1920x1080 OUT=teaser-1080.mp4  # smaller
make teaser FROM=38 TO=51                       # one style
```

TUBE and MUTE work here too. On an M1 Pro the 4K film takes about four minutes
and 1.4 GB.

For a still, call the app with a landmark or a point on the map:

```sh
garoa.app/Contents/MacOS/garoa --still masp.png --place MASP --hour 19.3 --garoa 0.5 --size 3840x2160
garoa.app/Contents/MacOS/garoa --still centro.jpg --view 26,-122,84 --hour 9 --style parque
```

`--city` chooses the city for a still. `--view` takes x, z, visible height and optional quarter turns. `--caption`
adds the street sign and `--no-tube` removes the cathode-ray tube. `--tilt` sets the
focus of the smooth miniature from 0 to 1. `--controls` draws the bar and the
small map over the picture, `--menu` the opening menu, and `--fingers` makes
either of them the one of a phone. `--teaser --at 157`
takes a frame of the teaser.


## How it works

[Town.swift](Source/Town.swift) describes a city: its avenues, open ground,
districts, places, the hours of its passeio and the side of the compass at the
top. Each city fills that description in a file of its own, such as
[Jundiai.swift](Source/Jundiai.swift), which also models the landmarks by
hand. [Terrain.swift](Source/Terrain.swift) has what several of them share:
beaches, hills, rivers, promenades, churches and stadiums. To add a city,
write such a file and list it in `Town.all`. All styles, editions and checks
take it from there.

[City.swift](Source/City.swift) turns the plan into avenues, parcels and
blocks, which all styles share. It also gives each lot a use and a height
according to its district. Buildings in front of a low landmark stay short
enough to keep it visible.

[Traffic.swift](Source/Traffic.swift) advances vehicles at a fixed step, with
signals, queues and motorcycles between lanes. Rendering the same passage
twice gives the same frames.

[Atmosphere.swift](Source/Atmosphere.swift) follows the Sun over each city on
23 December, when it stands almost directly overhead at noon.
[Garoa.metal](Source/Garoa.metal) draws façades, windows, pavements and
murals procedurally and adds shadows, ink outlines, wet-street reflections,
mist and drizzle. [Tour.swift](Source/Tour.swift) joins the stops of a city's day into
one shot.

A style is a cartridge and a kit. The kit builds: it fills each block and
street, models the vehicles, trees and furniture, paints tiles and sprites
pixel by pixel in code, and turns the shared traffic into carts, trams or
flying cars. [Kit.swift](Source/Kit.swift) holds the base class, which builds
the real city, and the tools for painting. Each of the other nine has a file
of its own, such as [Nanquim.swift](Source/Nanquim.swift). To add a style,
write a kit and list its cartridge in
[Cartridge.swift](Source/Cartridge.swift). [World.swift](Source/World.swift)
sends a finished city to the GPU. The Mac app builds all ten styles of a city
when it opens, in about a second, and those of another city when it is
chosen. A video builds the real city and the one it shows.

The cartridge describes the picture. A style draws the lit city on a canvas
between 320 and 496 pixels across its short side. Lit windows, signs and
sunlit walls throw their colour on the surfaces around them. An ordered
dither then reduces each frame to the colours of the style, compared in OKLab
by [Palette.swift](Source/Palette.swift).

The pixels belong to the city. [Grid.swift](Source/Grid.swift) ties them to
the map: moving the view slides the drawing and zooming enlarges it, so what
stands still in the city keeps its pixels on screen. Past a certain
enlargement, the drawing dissolves into a finer or coarser grid. Vehicles and
people move by whole pixels. Seen from 30 degrees, every street is an even
staircase, two pixels across for each one up. In these styles the passeio
pans from stop to stop and keeps zoom, clock and weather still at each one.

All sound is synthesized. [Voices.swift](Source/Voices.swift) makes the
instruments one note at a time, [Songs.swift](Source/Songs.swift) holds the
ten scores and [Airs.swift](Source/Airs.swift) the street sounds.
[Song.swift](Source/Song.swift) reads notes and chords, gives each part its
loudness and closes the loop, so a tail that passes the end returns at the
start. The build writes the 32 loops as AAC with a small program in
[Score](Score/main.swift). [Sound.swift](Source/Sound.swift) plays them,
fades between styles and follows the clock, the rain and the distance. The
same engine feeds the speakers and the movies.

[Menu.swift](Source/Menu.swift) lists what keys, clicks and menu can ask for.
[Hud.swift](Source/Hud.swift) lays the controls out on a coarse pixel grid,
[Pad.swift](Source/Pad.swift) does so for fingers,
[Skins.swift](Source/Skins.swift) draws the frames, letters, icons and clocks
of each style, and [Panes.swift](Source/Panes.swift) puts them over the city.
[Desk.swift](Source/Desk.swift) turns clicks into commands on the Mac.
[Stage.swift](Source/Stage.swift) draws the live view and records it.

[Teaser.swift](Source/Teaser.swift) is the script of the teaser: shots counted
in beats, with their views, hours, signs and words.
[Projector.swift](Source/Projector.swift) draws the cities of a frame one by
one and lays them over each other in slanted slices.
[Soundtrack.swift](Source/Soundtrack.swift) cuts the songs together at an even
loudness, over the street sounds of the place on screen.

The live view targets 60 frames per second. It draws only the props in sight,
finishes only the part of the canvas on screen, and renews the light that
surfaces throw on each other a quarter at a time, over four frames. Stills
and rendered videos compute everything in every frame. The smooth miniature
adjusts its resolution to keep the pace.

[Visit.swift](Source/Visit.swift) carries out the commands and moves the
camera, and [Board.swift](Source/Board.swift) finds the control under the
pointer. All editions share them.


## In the browser

The page runs the same Swift. The cities, the traffic, the passeio, the
controls and the synthesizer compile to WebAssembly from the files in
[Source](Source), so a change to a style reaches every edition.

[Shims](web/Shims) holds small stand-ins for the parts of Foundation, simd,
Core Graphics and Metal that those files import. The one for
[Metal](web/Shims/Metal.swift) hands each call to
[gl.js](web/page/gl.js), which draws it with WebGL 2, and
[garoa.glsl](web/page/garoa.glsl) is Garoa.metal in GLSL. A change to one
shader has to be made in the other.

[Page.swift](web/Source/Page.swift) is the door between Swift and
[garoa.js](web/page/garoa.js), which brings keys, pointers and fingers, shows
the controls and saves recordings. [sound.js](web/page/sound.js) asks up to
four workers for the four loops of a style, about two seconds on an M1 Pro,
and mixes them with Web Audio.

A city is built in a style when both are first chosen and up to four stay in memory.
A phone keeps two, makes one loop at a time, uses a smaller shadow map and
draws the smooth miniature with up to two million pixels.

`make site` gathers the page in `.build/site/`, about 11 MB, for any static
server. The first time it downloads the Swift SDK for WebAssembly and checks
its hash. The compiler runs in Docker. With Swift 6.4.4 from
[swift.org](https://swift.org/install) on the machine, `make site
WEBC=web/build.sh` does without it. The repository's
[Pages workflow](../.github/workflows/pages.yml) runs the same command on
GitHub.

| Address | Effect |
| --- | --- |
| `?city=jundiai` | Open in a city, by name or number |
| `?style=neon` | Open in a style, by name or number |
| `?tour` | Start with the passeio |
| `?still=26,-122,84&hour=9&style=3&size=1280x720` | Draw one view without controls, like `--still` in the app |


## On an iPhone

The app compiles the same [Source](Source) and shaders as the Mac, with the
music and street sounds made by the Mac build. [ios](ios) holds the Xcode
project and what belongs to the phone. [App.swift](ios/Source/App.swift)
opens the piece, follows calls and the lock screen, and saves recordings.
[Handset.swift](ios/Source/Handset.swift) keeps the controls clear of the
notch and the home bar, and [Fingers.swift](ios/Source/Fingers.swift) reads
the touches.

The silent switch mutes the piece. A recording holds the orientation it
started in. Three cities stay in memory, and a new one is built in the
background while the previous style stays on screen. The shadow map and the
limit of the smooth miniature are those of a phone in the browser.

`make phone` signs with the team of the Apple Development certificate and
takes the first iPhone available. `TEAM` and `PHONE` choose others.


## Build and verify

| Command | Result |
| --- | --- |
| `make app` | Build and sign `garoa.app` |
| `make run` | Build and open the interactive piece |
| `make check` | Test the plans, every city in the ten styles, camera paths, loop, traffic, menu, controls, clicks, touches, sound, rendered frames, live views, the teaser and two short movies |
| `make movie` | Render the passeio to `garoa.mp4` |
| `make teaser` | Render the teaser to `garoa-teaser.mp4` |
| `make cues` | List the stops and their start times |
| `make phone` | Build the iPhone edition in `.build/ios/` and install it |
| `make site` | Build the browser edition in `.build/site/` |
| `make serve` | Build it and serve it at `http://127.0.0.1:8023` |
| `make check-web` | Play the browser edition in Chrome without a window, with keys, mouse and fingers, and compare all styles with the app |

The checks run in six parts side by side, and `make check-cities` runs one of
them: `cities`, `pictures`, `live`, `controls`, `sound` or `movie`. They use Metal, open no window, play nothing aloud and leave no files
outside this directory. `make check-web` also needs Node.js 22 or later and
Google Chrome.

# `große-maschinen`

> December 23, 2026 · four tracks · 22 minutes · stereo · with a player, a nonstop mix and a film

**[Watch on YouTube ↗][video]** · [Play in the browser ↗][live]

[![Pylons, a shipyard, gears and windmills drawn in thin lines on black, one color per track, behind the title Große Maschinen.](art/cover.png)][video]

[video]: https://youtu.be/6wH2G4AnM3M
[live]: https://c3-oss.github.io/croqui/2026-12-23-grosse-maschinen/viewer/

*Große Maschinen* is German for big machines. It is an EP of driving, hypnotic
techno with Afro-Brazilian percussion, plucked strings and a chanting throat.
Everything is synthesized in C++ from oscillators, noise and resonators, with
no samples.

The player is a control room. A spectrum analyzer, an air traffic sector and a
modular sequencer read the score and the sound as it plays, with pylons,
shipyards, gears and mills passing by the window.

![The control room during Knurren: a sector with one aircraft per part, a spectrum with its waterfall, telemetry, a window with gantries, a step grid, note lanes, meters, knobs and pads.](art/console.png)

> **Playback note** &nbsp; The low end is strong and continuous, and three
> tracks drop the kick for several bars before it returns at full level.
> Start at a moderate volume. Headphones or speakers that reach 45 Hz carry
> the bass.


## Listen

**[Open the player in your browser][live]**.
The first visit synthesizes the album there, from the same C++ and the same
scores. The apartment buildings are [next door](https://c3-oss.github.io/croqui/2026-12-23-grosse-maschinen/viewer-old/).

To make it on your own machine you need a C++20 compiler, `make`, Python 3 and FFmpeg with MP3 support.
The player also needs Node.js 20.19, 22.12 or later. Homebrew users can run
`brew install ffmpeg node`. Run these commands inside this directory.

```sh
make ep mix
make play
```

`make ep` writes the four tracks to `audio/` as 320 kbps MP3s, with a playlist
and a two-minute sampler. `make mix` writes the nonstop version. Together they
take about a minute on an eight-core Mac. `make play` builds the player the
first time and opens it in your browser.


## Tracks

| # | Track | BPM | Length | What turns |
| --- | --- | --- | --- | --- |
| 1 | Draht *(wire)* | 136 | 5:42 | A steel wire on a gourd, overdriven until it becomes a machine, over a rolling bass |
| 2 | Knurren *(growl)* | 139 | 5:21 | A friction drum, tamborim and surdo, with four muted strings comping |
| 3 | Ungerade *(odd)* | 137 | 5:39 | Three plucked gates counting three, five and seven, and a glass where five meets seven |
| 4 | Gebet *(prayer)* | 135 | 5:44 | A chanting throat, a second voice, hand drums and a double bell |

Where the bass arrives:

| Track | Time | What happens |
| --- | --- | --- |
| Draht | 0:28, 1:52, 3:03 | The bass comes in, returns after a rest, and returns under the wire alone |
| Knurren | 0:27, 2:45, 3:41 | The bass comes in, returns after a rest, and returns with the kick |
| Ungerade | 0:28, 3:02, 4:29 | The bass comes in and returns twice |
| Ungerade | 1:52, 3:44, 4:40 | Full weight for eight bars after the kick counts 3 3 3 3 4 |
| Gebet | 0:21, 2:22, 3:33, 5:02 | The bass comes in and returns. The kick's rumble steps back while it plays |

### Nonstop

`Große Maschinen (Nonstop).mp3` plays the four tracks in 20:57 at 137 BPM, with
a chapter for each. The scores render again at that tempo, so every pitch stays
where it was written. Each track starts under the end of the one before. The
kick changes hands four bars in, when the old bass leaves, and the new bass
arrives as the old track ends.

| Into | Starts | Kick | Bass |
| --- | --- | --- | --- |
| Knurren | 5:08 | 5:15 | 5:36 |
| Ungerade | 10:02 | 10:09 | 10:30 |
| Gebet | 15:17 | 15:24 | 15:38 |


## Play it

`make play` reads the audio in `audio/` and the score files in `score/`. Every
panel shows something that is in the music.

| Panel | What it reads |
| --- | --- |
| Sector | One aircraft per part. High parts fly in the north and pan pulls a part east or west. Each stroke sends out a ring, a part arrives from the border when it enters the music, and two parts that come close are in conflict. Cymbals circle fast and basses slowly, and the parts of *Ungerade* circle in periods of three, five and seven |
| Spectrum | The finished sound in 64 bands from 30 Hz to 16 kHz, redrawn every sixteenth note, with the last ten bars falling below it, its two strongest frequencies, its loudness and both channels |
| Telemetry | The part being followed: its note as a flight level, strokes per bar as speed, its level, cycle and pan |
| Phase | Left against right. A mono sound draws an upright line |
| Window | One landscape per track, with two places that alternate about every 16 bars. The flight speeds up at a peak and slows down in a break, and so do the mills, cranes and gears. Each machine is lit by one part: the wire shakes the cables, the friction drum hoists the load, the gears light up with their gates and the throat lights the mills |
| Comms, Next | Entrances and exits, called by bar, and the ones to come |
| Steps, Lanes | The current bar of every part as a step sequencer, and the notes about to cross the present |
| Mix | The level of each part |
| Voice | The followed part's tone, velocity, sends and ducking, as the score sets them |
| Phrase | The bar in its phrase of eight, and the cycles of three, five and seven in *Ungerade* |
| Chart | The whole track or set: loudness on top and one line per part. A click goes there |

The panels move at their own paces. Meters and the sweep follow every frame,
aircraft and the levels of the mix move a few times per beat, and readings change by
the beat.

A new track gets ready while the present one plays. It starts on the next beat,
the old one leaves over eight beats at the new tempo, and the panels change over
one after the other. The next track also follows by itself, right after the
last bar.

The player follows each part in turn, starting with whichever has just
entered. The filter panel bends the sound live. Its knobs turn when dragged,
and its pads act while they are held.

| Control | Action |
| --- | --- |
| Space | Play or pause |
| ← → | Move by one bar, or by eight with Shift |
| ↑ ↓, or click a part anywhere | Follow one part. Esc goes back to automatic |
| 1–5 | Choose a track, or the nonstop mix |
| Q | Take the lows out while held |
| W | Dive under a low-pass filter while held |
| E | Send the sound to an echo while held |
| R | Repeat the last beat while held |
| X | Reset the filter panel |
| M | Hold the view still and move on once a bar |
| F | Full screen |

With the filter panel at rest the file plays untouched, and the panel says so.
The page follows the system's reduced-motion setting. Add
`?track=3&bar=131` to the address to open a still.

### The apartment buildings

`make apartments` opens a second player. Each track
is an apartment building at night and each part lives in one of its flats. A
shutter opens when its part enters, and the end of its cable glows with every
note. Below the street are a piano roll, meters, a step grid
and the full arrangement. Its list of controls stays on screen until
you press H. It uses plain JavaScript with no dependencies.


## Film it

`make film` turns the nonstop mix into the [published video][video], at
3840×2160 and 60 frames per second, in `audio/`. It needs Google Chrome. The
sector, the sequencer and the spectrum take turns of sixteen bars, with the
window fixed in the top right corner and the chart of the whole set below.
Each track opens at the window, and so does every return of the kick. Finished
pieces stay in `build/film/`, so an interrupted run goes on from where it
stopped.

```sh
make film FILM="--from 60 --to 80 --out ../build/test.mp4"
make cover
```

The first command films twenty seconds. The second draws a 1920×1080 cover.
`make mix` also writes `audio/youtube.txt`, a description with chapters.


## Put it online

`make site` gathers both players, the MP3s and the score files in `build/site/`,
about 125 MB. Any static server can hold that folder: the control room is at
`viewer/` and the apartment buildings at `viewer-old/`. It needs
[Emscripten](https://emscripten.org) or Docker. The repository's
[Pages workflow](../.github/workflows/pages.yml) runs the same command on
GitHub. `python3 serve.py viewer` opens the result on this machine.

The control room brings the synthesizer along as 565 KB of WebAssembly and
makes the music itself. Its first visit opens on the foundry, which shows every
channel as it is synthesized, bar by bar, with its waveform, a log and the
landscape being drawn. Draht comes first, and the console opens as soon as it
is ready, while the other tracks and the nonstop set go on in the background.
An eight-core Mac has Draht in about 25 seconds and everything in about 65.

![The foundry after 13 seconds: four tracks being synthesized channel by channel, the shipyard half drawn, a waveform and the log.](art/foundry.png)

| Step | What the browser does |
| --- | --- |
| Synthesis | Runs one worker per track, then one per part of the nonstop set, and joins the parts. Up to four work at a time, by the machine's cores and memory, with about 1 GB each |
| Encoding | Writes Opus at 192 kbps in an Ogg file, or a 16-bit WAV where the browser has no Opus encoder or cannot play the file |
| Keeping | Stores the sound and its measured spectrum, about 80 MB, so the next visit opens the console at once. A new version of the synthesizer replaces them |

A track that a browser cannot make comes from the MP3s, and a button on the
page chooses them for everything. Phones, tablets and `viewer/?files` start with
them. Before
encoding, the browser's sound matches the MP3s' source to within −130 dBFS.


## How it works

Each file in [`tracks/`](tracks) is one score. It sequences instruments by
the sixteenth, using short strings of digits for velocity and pitch. Strings
of different lengths drift against the bar, which gives the polymeters.

[`kit.h`](kit.h) holds the instruments: kick, cymbals, modal drums and
metals, a friction drum, strummed strings, a wire, a singing throat, basses,
gates and drones, with more in stock for new tracks. An instrument runs for
the whole song, so its filters and resonances carry over from note to note.
Each bass has an octave above its fundamental, a defined attack and a small
lift for the four bars after it comes in.

[`desk.h`](desk.h) is the mixing desk. A channel sets its loudness against
the kick, its ducking and the bars where it rests. Gain, pan and sends
accept curves over bars. The desk adds a tempo echo, a room, a hall, a bus
compressor and a limiter. It also writes a score file with every note and
the settings and level of every channel. [`spectrum.h`](spectrum.h) measures the
finished sound. [`dsp.h`](dsp.h) contains the filters,
oscillators and delay lines. [`set.h`](set.h) plans the nonstop set
and joins its tracks. [`foundry.cpp`](foundry/foundry.cpp) opens all of it to a
browser, where [`works.svelte.js`](player/src/foundry/works.svelte.js) runs the
workers and [`Foundry.svelte`](player/src/foundry/Foundry.svelte) shows them.

[`flight.js`](player/src/flight.js) turns the score files into readings,
[`sector.js`](player/src/sector.js) moves the traffic and
[`look.js`](player/src/look.js) reads the measured sound.
[`window.js`](player/src/window.js) draws the landscapes pixel by pixel. The
panels are Svelte, built with components from
[totemui](https://github.com/iltimasd/totemui) and arranged after its console
demos. Everything on screen depends only on the position in the music, so a
frame is the same whenever it is drawn. [`film.mjs`](player/film.mjs) relies on
that to film in parallel pieces at 960×540, which FFmpeg enlarges four times.
[`cuts.js`](player/src/cuts.js) chooses the shots,
[`decks.js`](player/src/decks.js) passes from track to track and
[`sound.js`](player/src/sound.js) holds the live effects. [`serve.py`](serve.py) serves both players on this machine
only.


## Build and verify

| Command | Result |
| --- | --- |
| `make ep` | Render the sampler, four MP3s and the playlist to `audio/`, and the score files to `score/` |
| `make mix` | Render the nonstop MP3 and the video description to `audio/` |
| `make play` | Open the player in the browser |
| `make apartments` | Open the apartment buildings in the browser |
| `make film` | Film the nonstop mix to `audio/` |
| `make cover` | Draw the film's cover to `audio/` |
| `make site` | Gather everything a website needs in `build/site/` |
| `make preview` | Render only the sampler |
| `make wav` | Render four 48 kHz, 24-bit WAV files to `audio/`, about 400 MB |
| `make check` | Render every track and the mix and test them, leaving `audio/` as it is |
| `make clean` | Remove `build/` |

Every audio command tests what it renders. A track must have finite samples, a
loudness within 1 dB of −10 LUFS, peaks below −2.1 dBFS, a stereo image, its
exact length in bars and silent first and last samples. `make check` and
`make wav` run without FFmpeg.

Five variables open up a mix. Channel names are in each score.

```sh
make build/maschinen
MASCHINEN_SOLO="five,glass" build/maschinen 3 build/parts.wav      # only these channels
MASCHINEN_METERS=1 build/maschinen 3 build/ungerade.wav            # level of each channel
MASCHINEN_STEMS=64-80 build/maschinen 3 build/ungerade.wav         # these bars to build/stems/
MASCHINEN_SCORE=build/ungerade.json build/maschinen 3 build/ungerade.wav  # every note and level
MASCHINEN_SPECTRUM=build/ungerade.bin build/maschinen 3 build/ungerade.wav  # bands, phase and loudness
```


## Credits

The player uses [totemui](https://github.com/iltimasd/totemui) by Iltimas
Doha, under the MIT license, and its typeface is
[Departure Mono](https://departuremono.com) by Helena Zhang, under the SIL Open
Font License. `npm` downloads both when the player is built. The license texts are
in [`player/public/licenses/`](player/public/licenses) and travel with every
build.

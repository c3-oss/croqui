---
name: croqui-film
description: Film a croqui work picture by picture without a window, with its own sound, then cut, title, mix and check the file for YouTube. Use for trailers, teasers, recordings of a game or live piece, contact sheets, loudness, chapters and covers.
---

# Film a work

A film of a work is rendered. The work draws each picture for a given time, its
sound comes from the same clock, and FFmpeg joins the two. A busy machine makes the
film late, never uneven. Uploading is a separate step that the artist asks for.

## Know the source

| Work | Film |
| --- | --- |
| perihelion | `make movie` |
| garoa | `make movie`, `make teaser`; `make cues` prints when each stop begins |
| große-maschinen | `make film`, `make cover`; `make mix` writes chapters to `audio/youtube.txt` |
| ermo | `client/examples/film.rs`: [filming ermo](references/ermo.md) |

For a new work, build this first:

- one function that draws the state at time `t`, without a look at the real clock;
- pictures at `n / 60` seconds, piped as raw pixels into FFmpeg;
- sound rendered for the same span, 800 frames at 48 kHz for each picture;
- a start and an end as options, so that ten seconds can be tried alone.

What has to run in real time, such as a game with a server, runs several times
slower and is filmed at the usual speed.

## Plan before you render

1. Write a table: start, end, what is seen, what is written, which take. Open with
   the strongest picture. A title stays for as long as it takes to read it twice.
2. Cut to the music. A score in code tells the length of a bar and the place of each
   hit. Give lengths in pictures that add up to whole bars, and let single cuts fall
   between them. Keep the table of shots in one file that one command turns into the
   film, with a still where a take is missing. Then any shot can be replaced alone.
3. Freeze the build, the assets and the state it starts from in a folder of their
   own. A work that changes under a shoot gives shots that do not match.
4. Decide how large things are on a phone, before the first take: letters, the
   interface, the one who acts. Changing it later means filming again.
5. Judge place, hour, light and framing in stills. A still costs a second, a take
   minutes. Film once they are right.

## Take, and read the take

Film each shot without music, one to two seconds longer at both ends. A take that is
filmed again gets a new name: the old one may turn out better. Then look at it,
picture by picture. The script needs NumPy and FFmpeg:

```sh
reel=.agents/skills/croqui-film/scripts/reel.py    # from the root of the collection
python3 $reel sheet take.mov take.png --every 1
python3 $reel sheet take.mov cut.png --from 34 --to 36 --every 0.1
```

Open every sheet. A shot has one star. It stands in the light, with nothing in front
of it, between a quarter and half of the width, and it is still there in the last
second. Most takes that fail, fail here. Then look for somebody who is stuck, an open
window or menu, a picture that is missing, a pointer in the way, words from a test, a
name or address of a real person. Read the log of the renderer as well.

Keep a list: file, in, out, what is seen, faults.

## Finish

[Cut, titles, sound and format](references/finish.md) has commands that work with
the FFmpeg of today, the numbers YouTube asks for, and the form of chapters. At
the end:

```sh
python3 $reel loud mix.wav loud.wav               # -14 LUFS, true peak -2 dBTP
python3 $reel check film.mp4 --chapters chapters.txt --cuts cuts.txt
python3 $reel sheet film.mp4 film.png --every 2
python3 $reel sheet film.mp4 cuts.png --cuts cuts.txt
```

`cuts.txt` has the time of a cut at the start of each line. Measure the encoded file,
not the mix. `check` prints each `fault:` and ends with 1 when there is one. It also
names black, still and silent spans and clicks at cuts: each of them is meant, or it
is a mistake. A forgotten placeholder shows as a still span.

## Report

Give the path, length, size, loudness and peak, the faults that remain, and the
chapters. Say what was looked at. An agent that cannot hear says that the sound
was measured and that nobody listened. For the balance of music use
[croqui-mix](../croqui-mix/SKILL.md), and for the link in the catalog
[croqui-add](../croqui-add/SKILL.md).

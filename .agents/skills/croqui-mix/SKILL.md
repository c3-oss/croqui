---
name: croqui-mix
description: Balance, measure and verify music synthesized in croqui when the agent cannot hear it. Use after composing or changing a track, for feedback about loudness, harshness, muddiness, width or monotony, and before delivering audio.
---

# Mix by measurement

Measurements find faults. They leave taste to the artist. Say in every report
what was measured and that nothing was heard.

## Measure

[`measure.py`](scripts/measure.py) needs NumPy and FFmpeg. From a work's
directory:

```sh
measure=../.agents/skills/croqui-mix/scripts/measure.py
python3 $measure audio/*.mp3
python3 $measure "audio/01 - Draht.mp3" --picture build/form.png --bars 192
python3 $measure "audio/01 - Draht.mp3" --picture build/groove.png --start 124 --bars 2
```

The report gives loudness, true peak, stereo side level, an octave spectrum,
the bars where the low end leaves and the level of each eight-bar phrase. It
reads the tempo from the MP3 tag or from `--bpm`. Open the pictures as images.

The low end includes the bass. A kick break with the bass still playing stays
out of that list, and a listed span ends when either one returns. Read kick
breaks from the score and find them in the picture.

The four tracks of `2026-12-23-grosse-maschinen/` measure as follows. Use the ranges to spot an outlier.

| Hz | 31.5 | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k | 14k |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Highest, dB | −4 | 0 | −5 | −8 | −10 | −10 | −12 | −16 | −15 | −17 |
| Lowest, dB | −23 | 0 | −8 | −12 | −13 | −17 | −16 | −19 | −18 | −22 |

Loudness is −10 LUFS, true peaks reach −0.3 dBTP at most and the side level
runs from −20 to −15 dB.

## Balance

Set `.level` on each channel. It states the part's loudness against the kick,
so an instrument can change without upsetting the mix. These ranges come from
the same EP:

| Part | Level against the kick, dB |
| --- | --- |
| Lead hook | −1 to −5 |
| Bass and sub | −2 to −6 |
| Second hook or partner | −5 to −8 |
| Rumble | −9 to −13 |
| Snare and clap | −9 to −10 |
| Hats | −7 to −8 |
| Hand drums, wood and metal | −3 to −13 |
| Drones | −7 to −8 |
| Shakers and rides | −10 to −13 |
| Breath and air | −12 to −16 |

## Find covered parts

A channel can have a sensible level and still disappear behind the others.
Export a passage where everything plays, then compare each channel with the
rest in its clearest band:

```sh
MASCHINEN_STEMS=64-80 build/maschinen 2 build/knurren.wav
python3 $measure --stems build/stems
```

Remove `build/stems` before exporting another track. The stems are dry, so a
part that lives in its reverb reads low.

One track calibrates the numbers. The artist asked whether a sound in Knurren
was too quiet to hear: the drone led by +1 dB. The cuíca, which they heard
clearly, led by +23 dB. Aim for +10 dB or more on the parts that carry a
passage. Subs and rumble read low because the meter starts at 90 Hz.

Run it again after raising anything. In Knurren, new strings at −3 dB cut the
tamborim's lead from +16 to +3 dB until both were rebalanced. A clear mix is
no sign of a good track: one that was cut for being bad passes this test.

## Check the weight of the bass

Loudness and the meter at 90 Hz both miss a bass that is only a sub. Measure
the bass stem in the passage that should hit and compare it with the kick at
60–120 and 120–250 Hz. The artist missed oomph when it sat 3 to 15 dB below
the kick in the first band and 9 to 13 dB below it in the second. In
the approved EP it sits within 3 dB and 7 dB of the kick. Add an octave or a
filtered edge before adding level.

Then compare the band around each entry, two bars before with two bars after,
in the second half of the beat where the kick has decayed. In Knurren and Gebet it
rose by 0 to 3 dB at most entries, which the artist heard as missing. An added
octave brought most of them to 6 dB or more.

Keep the added harmonics under about 300 Hz and rerun `--stems`. In Ungerade they
fell on the gate of three until the bass filter came down.

A boost in `.gain` raises nothing by itself, because `.level` applies at the
top of the curve. Raise `.level` by the same amount to keep the other passages
where they were.

## Fix

| Finding | First thing to change |
| --- | --- |
| Everything above 1 kHz sits far below the range | Raise the hook and hats, open their filters, add `grit` or kick `drive` |
| 2–8 kHz sits above the range | Lower the distorted layer and hats, then `air` and `grit` |
| 125–500 Hz piles up | Raise `.low` on hooks and drones, shorten the rumble |
| The side level is very low | Pan percussion apart, add `.wide` to hooks and beds |
| The picture shows long unchanged blocks | Add `.rest` spans and move entrances |
| A part leads by less than 5 dB | Move its register or pan, filter what covers it, then raise it |
| True peak passes 0 dBTP in the MP3 | Lower the limiter's ceiling and the loudness target together |

The kick sets the level of a phrase, so eight-bar levels stay almost flat even
when parts come and go. Judge the arrangement from the full-length picture.

## Look at the form

- In a two-bar picture, check that the low end leaves room at each kick, that
  the odd cycle shifts between beats and that quiet strokes are visible.
- In a full-length picture, look for the hook's long gesture and for a change
  at least every 16 bars.
- Compare the "low end out" percentages across a release. Breaks that fall at
  the same place make the tracks feel alike.
- Confirm every time quoted in a README against the report or the picture.

## Isolate a part

The EP prints channel levels with `MASCHINEN_METERS=1` and renders chosen
channels with `MASCHINEN_SOLO`:

```sh
MASCHINEN_SOLO="five,glass" build/maschinen 3 build/parts.wav
```

The program still tests the stereo image, so a centered part such as the sub
needs a wide one beside it. A solo is raised to the release's loudness.
Compare levels in the full mix.

## Finish

1. Run `make check`. It renders every track and tests finite samples, peaks,
   loudness, stereo, length and silent edges.
2. Follow [croqui-check](../croqui-check/SKILL.md) from a clean copy.
3. Render the audio again after the last source change, then measure the
   encoded files. Encoding can raise peaks above the WAV's.

Rendering is parallel. Leave a core free, and read long files in blocks to
keep memory low.

# Score guide

This describes the code in `2026-12-23-grosse-maschinen/`: `desk.h` for the sequencer
and mixer, `kit.h` for the instruments, `dsp.h` for the building blocks.

## Steps and notes

A score is a function that receives a `Song`. `s.play(instrument, score)`
asks for a `Note` on every sixteenth and returns a mono `Stem`.

| `Step a` | Meaning |
| --- | --- |
| `a.n`, `a.bar`, `a.i` | Sixteenths since the start, bar, sixteenth within the bar |
| `a.b` | Position in bars, with fractions |
| `a.hit("9..6.")` | Velocity from digits 1–9. A dot rests |
| `a.note("0..7.")` | Semitones: `0`–`9`, then `a` `b` `c` for 10–12. `z` `y` `x` are −1, −2, −3 |
| `a.luck(3)` | A fixed random value from 0 to 1. Use a different number for each purpose |

`hit` and `note` count from the start of the song, so the string's length is
the cycle. Sixteen characters repeat each bar and five drift across it. Give
both strings the same length to keep each pitch with its stroke.

`Note` is `{vel, pitch, len, tone, times, slide, push}`. Pitch is a MIDI
number and length is in steps. `times` repeats a stroke within its step and
`push` moves it by a fraction of a step. Swing delays the odd sixteenths.

A third argument to `play` turns the instrument's knobs while it sounds:
`[](Gate& v, double b) { v.fold = 1+wave(b,17); }`. A fourth sets the timing
looseness in seconds. The default is 0.001.

## Curves over bars

| Helper | Meaning |
| --- | --- |
| `line(b,{{0,200},{64,900}})` | Straight lines between points, level outside them |
| `wave(b,11)` | A sine from 0 to 1 with a period of 11 bars |
| `in(b,{{16,72},{80,176}})` | True inside the listed spans |
| `db(-6)`, `hz(33)`, `mix(x,y,t)` | Decibels to gain, MIDI to hertz, interpolation |

## Kick, rumble and channels

Call `s.kick` first. It plays the kick and writes the curve that ducks the
other channels. Strokes below 0.6 stay out of that curve, so ghost kicks
leave the mix still. `s.shadow(kick, cutoff, drive, seconds)` turns the
kick's reverb into rumble.

`s.put(stem, {...})` mixes a part. Write the fields in this order:

| Field | Meaning |
| --- | --- |
| `.name` | Name for solos and meters |
| `.level` | Loudness against the kick, in dB, at the highest point of `.gain` |
| `.gain` | Shape of the part over time. Only its contour matters |
| `.pan`, `.room`, `.hall`, `.echo` | Position from −1 to 1 and send amounts |
| `.duck` | How far the kick pushes the part down, from 0 to 1 |
| `.low`, `.high` | High-pass and low-pass corners in Hz |
| `.wide` | Stereo spread for the part's upper range |
| `.rest` | Spans where the part leaves and its echoes remain |

`gain`, `pan`, `room`, `hall` and `echo` accept a number or a function of the
position in bars. Set the shared spaces on the song: `roomTime`, `hallTime`,
`hallTop`, `echoLeft` and `echoRight` in steps, `echoBack`, `warmth`, `air`,
`grit`, `glue`.

Inserts change a stem before `put`:

| Insert | Effect |
| --- | --- |
| `Song::drive(stem, amount, tilt)` | Overdrive. Tilt pushes the upper range harder |
| `Song::crush(stem, hold, levels, wet)` | Lower sample rate and resolution |
| `s.sweep(stem, cutoff, q, kind)` | Filter the whole stem. Kind 0 is low, 1 band, 2 high |
| `s.phaser(stem, bars)` | Six stages with one cycle per given number of bars |
| `s.chop(stem, "6.36.", shape)` | Gate a held sound into steps. With shape 1, repeat a digit to hold it |

In `chop`, a dot is silent and an underscore is a gust, about five times
louder than a 9. Gebet's breath is built on those gusts.

## Instruments

| Role | Instruments |
| --- | --- |
| Drums | `Kick`, `Hat`, `Ride`, `Shaker`, `Clap`, `Snare` |
| Tuned percussion | `Body` with `bodies::conga`, `tom`, `tamborim`, `wood`, `agogo`, `anvil`, `glass`, `pipe` or `clave` |
| Friction | `Cuica`, `Creak` |
| Low end | `Sub`, `Fm`, `Mono` for ladder bass and acid |
| Hooks and partners | `Wire`, `Strum`, `Throat`, `Gate`, `Pair`, `Stab`, `Organ`, `Key` |
| Beds | `Drone`, `Air` |

`Sub` has `body`, an octave above, and `snap`, a pitch drop on the attack.
`arrive` in `desk.h` lifts a part for four bars each time it comes in. The desk
also exports the score file that feeds the players.

An instrument is a struct with `hit(const Hit&)` and `double run()`. A new one
belongs in `kit.h`. Aim for a peak near 1 at full velocity. `level` corrects
the loudness afterwards, while drive and saturation respond to the raw peak.

## A small track

Sixty-four bars with a five-step gate over a kick, sub and hat.

```cpp
#include "../desk.h"

void exemplo(Song& s) {
    const double root = 33;
    s.hallTime = 3; s.echoLeft = 3; s.echoRight = 5;

    Kick k; k.tune = 48; k.drive = 2.5;
    Stem kick = s.kick(k,[](Step a) -> Note {
        // It leaves for seven and a half bars and returns early.
        if (in(a.b,{{32,39.5}})) return {};
        return {a.i%4==0 ? 1. : a.i==11 && a.bar%2 ? .2 : 0};
    },[](Kick&, double) {});
    s.put(kick,{.name="kick"});
    s.put(s.shadow(kick,85,2.4),{.name="shadow",.level=-10});

    Sub low;
    s.put(s.play(low,[&](Step a) -> Note {
        if (!in(a.b,{{8,32},{36,60}})) return {};
        return {a.hit("..9...9...9..89."),root+a.note(a.bar%4==3 ? "0000000000000z00" : "0"),1.2};
    }),{.name="sub",.level=-5,.duck=.55});

    Gate g;
    Stem hook = s.play(g,[](Step a) -> Note {
        return {a.hit("9..6.")*(.85+.15*a.luck(1)),57+a.note("0..7."),1,.5};
    },[](Gate& v, double b) {
        v.fold = .8+line(b,{{0,.2},{39,2.4},{40,.8},{64,.3}})*wave(b,11);
        v.decay = .06+.12*wave(b,7);
    });
    s.put(hook,{.name="gate",.level=-4,.pan=-.3,.room=.2,.hall=.15,
                .echo=[](double b) { return line(b,{{0,.1},{39,.4},{40,.12}}); },
                .duck=.3,.low=120,.wide=.4,.rest={{48,50}}});

    Hat h;
    s.put(s.play(h,[](Step a) -> Note {
        if (!in(a.b,{{16,39},{40,58}})) return {};
        if (a.i%4 == 2) return {.9,0,1,.8};
        return {.2+.3*a.luck(2),0,1,.1};
    }),{.name="hats",.level=-8,.pan=.1,.room=.06,.duck=.25,.rest={{28,32}}});
}
```

## Start a new work

1. Copy `dsp.h`, `kit.h`, `desk.h`, `album.h`, `Makefile`, `.gitignore`,
   `package.py` and `maschinen.cpp` into the new dated directory. Add `mix.cpp`
   for a nonstop mix, and `serve.py` with `apartments/` or `player/` for a player. The copy belongs to the new
   work and can change freely.
2. Rename `maschinen.cpp` and its references in `Makefile`. Rename the
   `MASCHINEN_` variables in `desk.h`.
3. In `album.h`, replace the declarations and the `tracks[]` table. Replace the
   usage text in the renamed file and the `joins` in `mix.cpp`. Each row holds the title, BPM, swing, bars, first bar of the
   16-bar excerpt, seed and score function. The seed fixes a track's noise and
   timing, so give each track its own and keep it when the order changes.
4. In `package.py`, replace the program path, album title, date and output
   names.
5. Write the scores in `tracks/`. The Makefile compiles each file on its own,
   so `make -j7` rebuilds only what changed.

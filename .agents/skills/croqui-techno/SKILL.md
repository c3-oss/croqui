---
name: croqui-techno
description: Compose or revise driving, hypnotic, lightly industrial techno synthesized in code for croqui. Use for a new track or album in this style, for changes to große-maschinen, and for feedback about groove, arrangement, instruments or timbre.
---

# Make driving, hypnotic techno

`2026-12-23-grosse-maschinen/` is the working example: a four-track EP
synthesized in C++, with one score per file in `tracks/`. The artist approved
it as final, so leave its audio as it is. Before writing, read:

- the [listening notes](references/listening.md), which record what the artist
  kept and cut, and why;
- `tracks/ungerade.cpp` and `tracks/gebet.cpp`, the artist's two favorites;
- the [score guide](references/score.md), which explains the notation, lists
  the instruments and includes a track that compiles.

The artist asks for dark and hypnotic music, industrial here and there, with
intricate builds, irregularities, broken expectations, and varied, refined
instruments. The artist's ear decides. Agents work from measurements, so
treat every number here as a starting point.

## Groove

- Keep a four-on-the-floor kick at 130–142 BPM. Let it run nearly the whole
  track, because the hypnosis comes from its continuity.
- Swing the sixteenths, from straight 0.50 to a loose 0.59, and choose one
  value per track. Add quiet ghost strokes between the main ones.
- Leave the first sixteenth of most beats to the kick. The bass answers on
  the other three and ducks under it.
- Set one or two parts in cycles of 3, 5, 7, 9, 11 or 12 steps against the
  16-step bar. Anchor them with parts that do repeat every bar.
- Moderate syncopation gives listeners the
  [strongest urge to move](https://pmc.ncbi.nlm.nih.gov/articles/PMC3989225/).
  Add displaced strokes until the pulse leans, and stop while it is obvious.

## Movement

- Build a track from a hook, a partner that answers or accompanies it, a kick,
  a low end and a few percussion parts. The EP uses 11 to 13 channels per
  track, with some of them resting.
- Keep the notes few. Move the filter, decay, fold, vowel or drive instead,
  on curves whose periods differ, such as 7, 11 and 17 bars.
- Give the hook one long gesture that spans the track, then smaller motion on
  top of it.
- Make the bass audible when it comes in. Give it an octave above the
  fundamental and a defined attack, let the kick's rumble step back while it
  plays, and lift it slightly for the first bars (`arrive` in `desk.h`).
- Pair clean and dirty. Distort a copy or one layer and keep the kick and the
  sub clear.

## Form

- Change something every 4 to 16 bars. Use entrances, exits and `rest` spans
  as the main tool. A rest leaves the part's echoes behind.
- Make one main break per track and give it an idea that belongs to that
  track: the wire alone, a percussion section, a heartbeat kick. The EP's
  breaks last 8 to 16 bars, and Ungerade keeps its kick throughout.
- Break an expectation in small ways. The kick returns half a bar early,
  or counts 3 3 3 3 4 for one bar. The artist also asks for breaks that are
  easier to notice and for passages with few instruments. Add one at a time
  and get a verdict before adding another.
- Place a high, dissonant sound rarely, where two odd cycles meet or at the
  end of a phrase.
- Build tension by removing parts and opening filters. Half-time switches,
  wobble bass, tape stops and the same vacuum before every drop belong to
  other genres.

## Sound

- Give each track a lead instrument of its own, and choose it before the
  pattern. The EP draws on a friction drum, a wire, muted strings, a formant
  voice, low-pass gates and Afro-Brazilian percussion.
- Instruments run for the whole song. Filters and resonances carry over
  between notes, which keeps repeated notes from sounding pasted.
- Vary velocity, tone and timing on every stroke. Use `luck()` for variation
  that stays identical across renders.
- Send little to the reverbs. Keep the kick and sub centered and nearly dry.

## Several tracks

- Start with an EP of about four tracks. Grow it from what the artist keeps.
- Give every track a different hook, percussion set, tempo, swing and root.
- Write each form separately. Compare where the breaks fall as a percentage
  of the length, and move those that line up.

## A nonstop mix

`set.h` in the working example joins the tracks with one rule: the next track
starts under the end of the last, the kick changes hands when the old bass
leaves, and the new bass arrives as the old track ends. Render every score at
one tempo, keep to one bass at a time and add no new sounds.

## Work order

1. Write one line per track: the image, the lead instrument, the odd cycle
   and the surprise.
2. For a new work, follow [croqui-add](../croqui-add/SKILL.md) and the
   [copying steps](references/score.md#start-a-new-work).
3. Render a new instrument on its own first. Check that it is finite, in
   tune and decays as intended.
4. Compose all the parts, then balance and check the form with
   [croqui-mix](../croqui-mix/SKILL.md).
5. Deliver the sampler first. Point to a few times worth hearing, taken from
   the score and confirmed in the render. Say that nothing was heard.
6. On feedback, change what was named and keep the rest of the track. Export
   the stems before and after, and compare them byte for byte to prove that
   only the named parts changed.
7. Record the verdict in the listening notes. Label your own inferences.

Describe sounds in files, comments, tags and commits. Names of reference
artists stay in the conversation.

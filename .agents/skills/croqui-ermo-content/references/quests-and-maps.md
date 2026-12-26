# Quests, talk and maps

## Quests

A step has a text, a goal, and the map and place where its mark lies. Goals are
`talk`, `slay`, `hold`, `reach`, `make`, `gather`, `sell`, `listen`, `touch` and
`supply`; `rules/src/content.rs` has what each takes.

```json
{"text": "Smelt or buy six iron bars", "goal": {"hold": ["iron_bar", 6]}, "map": "halfway", "place": "forge"}
```

- A `talk` step ends only by the deed `advance` in an answer of that person. The page
  for it carries `{"at": [quest, step]}`, and steps count from 0.
- The first page whose `when` holds opens the talk, else the page `hub`. Put pages for
  a step first, offers and news last. A page without `when` is reached by an answer.
- Every page keeps one answer in any state, or somebody is locked in a talk. The
  content check tries every mix of conditions.
- One to three lines a page, 160 letters a line.
- A step names a place that the map script made with `m.place`. Its middle has to be
  free ground that no roof hides.
- A `hold` step ends for good when the bag is full enough. Give the person who waits an
  answer for a visitor who has sold the things since.
- A step that wants things says where they come from, and its mark lies near those.
- `again` is the number of hours until a job can be taken once more.

`tools/heavy cargo test -p ermo-econ -p ermo-world every_quest` plays each quest from
its first step to its pay. `step=<quest>:<n>` of `cast.py` in `croqui-ermo` puts a
character before a step, to see the page itself.

## The voice of the texts

People talk about work: figures, tools, who is owed. Each has a manner of their own in
*How they talk*. Names are invented, and brands, songs, films and living people stay out.
What a text claims, the map shows or cannot deny. The facts all texts agree on are in
`design/STORY.md`; read them before you date or count anything.

## Maps

```sh
python3 maps/verge.py                          # builds, checks, .build/look/map_verge.png
python3 maps/verge.py --zoom 100 122 28 26     # x y w h, 40 pixels to a meter: .build/look/map_verge_zoom.png
python3 maps/unseen.py verge                   # people and places that something covers
```

NumPy is the only library they need. `--no-look` builds without a picture, `--light`
shows the pools of light, `--out FILE` writes the picture elsewhere.

- Read the warnings. `put` leaves out what overlaps, and says so once.
- Draw in this order: ground, what must stay free, large things, small things, sky.
- The viewer looks toward smaller `x` and `y`. A wall on the far side of a yard shows the
  yard; on the near side it hides `2.4 × its height` of it.
- One line more or less moves everything the dice place after it. Set `m.rng` again
  before a part that has to stay as it is.
- Things with words read right only with `mirror` 0. The kit warns.
- 16 grounds a map. Three meters between solids where people fight, five for packs.
- Which picture a node shows depends on the square meter it stands on:
  `want="van"` looks for a spot near by that shows a van.
- Gates and arrivals are in `maps/ways.json`, one entry for both sides.
- Stay inside the levels that `content/world.json` gives the map.

The plan shows where things are. Judge the place in the game: `still` and `visit` of
`croqui-ermo`, by day and at 22:00, then on foot from the gate.

A new map also needs its row in `content/world.json`, its size and gates in
`maps/ways.json`, two pieces of music and two beds of sound in `audio/`, a picture in
`art/ui/places/`, and a person or a quest that sends somebody there.

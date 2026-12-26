# Cut, titles, sound and format

## Cut

Decode the takes, join them and lay the titles on in one go that feeds one encoder.
Every file between costs quality and about 14 MB for a second of 1440p. Judge a draft
of 720p first: four minutes of 1440p with `libx264 -preset medium` at 45 Mbit/s take 20
to 30 minutes on an M1 Pro beside other work.

Cut on whole pictures. At 60 a second, bar lengths rarely fall on one, so compute every
start from the first beat and round each, instead of adding up rounded lengths.

## Titles

Many builds of FFmpeg have no `drawtext`. Draw titles as PNG with alpha at the
size of the film, in the font of the work, and lay them over:

```sh
ffmpeg -y -ss 0.5 -t 4 -i take.mov -loop 1 -framerate 60 -t 4 -i title.png -i loud.wav -filter_complex \
"[1:v]format=rgba,fade=in:st=0.5:d=0.4:alpha=1,fade=out:st=3:d=0.4:alpha=1[t];\
[0:v][t]overlay=0:0:format=auto,format=yuv420p,\
setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[v]" \
-map "[v]" -map 2:a -t 4 -r 60 -c:v libx264 -preset slow -crf 16 -profile:v high -g 30 -bf 2 \
-c:a aac -b:a 384k -movflags +faststart film.mp4
```

- `setparams` at the end of the graph writes the color tags. The options
  `-color_primaries` and `-color_trc` for the output do not reach the file in
  FFmpeg 9.1, and a player then guesses the color.
- On a Mac `-c:a aac_at` is the better encoder. `hevc_videotoolbox` is quick, good
  for takes.
- Titles keep a twentieth of the picture free at each side.
- A title that stands over a cut does not fade at the cut.
- Look at each title over the busiest and the brightest picture it stands on, and once
  at 720p.

## Sound

The takes bring the sound of the work without music. The music goes under it and
steps back where something happens:

```sh
ffmpeg -y -f f32le -ar 48000 -ac 2 -i take.f32 -i music.ogg -filter_complex \
"[0:a]asplit[own][key];[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=-6dB[bed];\
[bed][key]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=400[low];\
[own][low]amix=inputs=2:normalize=0:duration=first[mix]" -map "[mix]" -c:a pcm_f32le mix.wav
python3 reel.py loud mix.wav loud.wav
```

- `normalize=0` keeps `amix` from turning everything down.
- Sound may lead a cut by a few pictures or run on after it. A hard cut in the sound
  of a place is heard as a fault: fade 20 to 50 ms, or let the next place come in earlier.
- `loud` sets one gain for the whole and catches peaks with a limiter. When it has to
  add more than about 10 dB, look at the mix first. With `--lufs -16` for both `loud`
  and `check` a film keeps more distance between its quiet places and its blows.
- AAC adds to the true peak: 0.4 to 0.8 dB in the film of ermo. The mix stays at -2 dBTP
  or lower, so that the file ends below -1.
- `alimiter` needs `level=false`, or it raises the level by itself.

## What YouTube asks for

From its help pages, December 2026:

| | |
| --- | --- |
| Container | MP4 with the index in front (`+faststart`) |
| Picture | H.264 High, progressive, 4:2:0, 2 B-frames, a key picture every half second |
| Bits at 60 pictures | 1080p 12, 1440p 24, 2160p 53 to 68 Mbit/s |
| Sound | AAC-LC, 48 kHz, stereo 384 kbit/s |
| Color | BT.709 |
| Cover | 16:9, JPG or PNG, 640 pixels wide or more, 50 MB at most |

It encodes everything again, so more bits than these are welcome where a film is dark
and full of rain or grain.

## Chapters

One line each in the description, time and name. The first is `0:00`, there are three
or more, in order, and each lasts ten seconds or longer. `reel.py check --chapters`
tests this against the film:

```text
0:00 The speakers
0:18 Halfway
0:34 Nine roads
```

The description also names who made what: music, fonts and models by others under
licenses that ask for it. For ermo these are the lists in `design/credits/`.

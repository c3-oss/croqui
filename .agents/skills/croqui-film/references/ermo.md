# Filming ermo

`client/examples/film.rs` is the real client without a window: 2560 × 1440, 60
pictures a second, the sound of the game with them, and a drawn pointer that glides
like a hand. Its first lines list the orders. Run everything in `2026-12-24-ermo/`.

## Freeze

Client, server and content come from one build, or nobody gets in. Pictures, sounds
and maps are read while the server runs. Copy all of it before the first take:

```sh
tools/heavy cargo build --release -p ermo-server
tools/heavy cargo build --release -p ermo-client --example film --example visit
mkdir -p .build/shoot/takes
cp target/release/ermo-server target/release/examples/film target/release/examples/visit .build/shoot/
cp -R art audio .build/shoot/
cp -R maps/out .build/shoot/maps
```

The server looks for its files in the folder it was built in, unless `ART`, `AUDIO`
and `MAPS` name others. On a Mac `cp -cR` makes copies that take no room.

## Prepare the people

Make an account with `visit`, stop the server, and set people up with `cast.py` of
[croqui-ermo](../../croqui-ermo/SKILL.md): level, gear, bag, place, state of the
story and hour of the world. Keep this database as `.build/shoot/people.sqlite`. Each
take films a copy of it and can be done again. Give people names that fit the world.

## Take

A picture at this size takes longer than a sixtieth of a second. `SLOW=4` for the
server and the film gives each picture four times as long, and the film runs at the
usual speed. Start the server in the same turn as the film: its clock runs on while
others are in line, and with it the hour, the creatures and 04:10.

```sh
cat > .build/shoot/take.sh <<'END'
# take.sh NAME ORDERS
cd "$(dirname "$0")" && export SLOW=4
sqlite3 people.sqlite ".backup take.sqlite" || exit 1
PORT=4391 DATA=take.sqlite SEED=7 ART=art AUDIO=audio MAPS=maps ./ermo-server > server.log 2>&1 &
server=$!
sleep 2
./film 127.0.0.1:4391 "takes/$1" "$2" > "takes/$1.log" 2>&1
kill $server; wait $server
tail -3 "takes/$1.log"
END
tools/heavy sh .build/shoot/take.sh market \
  "in sorrel a_long_word_1; music 0; hints off; enter Sorrel; hour 22; zoom 1; ready; film; wait 1; go 60 60 6; wait 1; cut"
```

`.backup` takes along what still lies in the `-wal` file of the database, which a plain
`cp` of one file leaves behind.

`takes/market.mov` is HEVC of about 14 MB a second, `takes/market.f32` the sound: 48 kHz,
stereo, 32-bit floats. The log ends with the length, how far a picture came behind the
clock, and sounds that were missing. Ten seconds of film take 40 to 90 seconds on an
M1 Pro, most of it for loading the map and waiting in line.

## Orders that matter most

| Order | For |
| --- | --- |
| `music 0` | Takes without music, so that a cut does not cut it |
| `hud off`, `hints off`, `pointer off` | The place without the interface. Both still work |
| `lens X Y Z S` | Without `hud`, a view that moves by itself inside the picture, though the camera follows the person. 1.4 to 1.5 brings people near |
| `still NAME` | A picture through the same lens, to judge the framing |
| `interface S` | Letters that one can read on a phone: 1.3 in fights, 1.35 to 1.5 for windows. Set it before `film` |
| `film NAME` … `cut` | Several takes in one run |
| `go X Y S`, `walk X Y S` | Straight on with the button held, or around what stands in the way |
| `fight S care KEYS` | A fight that uses each skill once and rolls out of marks |
| `prey KIND` | Fights go for this kind and leave its neighbors |
| `before S`, `eleven S` | Waits until S seconds before 04:10, or for it |

## What shows on a sheet of a take

- Somebody walks on the spot at a wall: use `walk`, or another end point.
- A figure of clay, or a dark square: a picture had not come. `ready` goes before `film`.
- The person stands behind a roof. Move the way by three meters.
- A fight that is over before the skill comes: a stronger creature, or a lower level.
- The name of a player who is not in the story. Rename them in the database.

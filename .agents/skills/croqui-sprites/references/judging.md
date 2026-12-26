# How to judge a sheet

`forge/look SHEET` draws a sheet under a test light. It needs the Python with
OpenImageIO and NumPy that comes with Blender; `forge/look` finds the one in
`.build/tools/Blender.app`. With another installation call
`<Blender>/5.2/python/bin/python3.13 forge/look.py` with the same words.

| Option | Shows |
| --- | --- |
| `--names a,b` | These things of a pack |
| `--anim walk --dirs 0,1,3` | One animation, a row for each facing |
| `--frame 3` | One frame of each animation |
| `--all` | Every frame of every animation |
| `--mode day`, `night` | Under light |
| `--mode flat` | The color alone |
| `--mode normal`, `height`, `glow` | The planes of the relief |
| `--ground art/ground/mud.webp` | On a ground |
| `--foot` | A mark where the thing touches the ground |
| `--zoom 2`, `--columns 4`, `--out FILE` | |

Open the picture and go through these, in this order.

1. **Outline.** Can you name the thing from its shape at its real size? Two
   creatures that are met together differ in outline, and so do two facings.
2. **Size.** Beside a person: 176 pixels for 1.8 m. Doors, seats and handles tell at
   once when a scale is wrong.
3. **Foot.** The mark lies where the weight is. What hangs below `z = 0` shows as a
   black skirt.
4. **Color.** In `flat` there is no lit side and no drawn shadow. Nothing is under 12%
   or over 80% gray except soot, salt and snow.
5. **Relief.** In `height` the ground is black and the top white, without steps. In
   `normal` flat sides are even. Speckles mean two faces in one plane.
6. **Glow.** Only what shines. A lamp that is off has none.
7. **Movement.** Feet hold the ground in the game. A blow is widest at its `hit`. The last
   frame leads into the first. Every facing shows what the creature is doing.
8. **Edges.** On a dark and on a light ground there is no pale line around it.
9. **Neighbors.** Three of the kind side by side: a stain or a hole that catches the eye
   gives the copy away. Draw variants, or turn it.

Then in the game:

```sh
tools/heavy cargo build -p ermo-paint --example still
tools/heavy target/debug/examples/still verge 42 66 .build/look/pose.png --size 1000x640 --zoom 1.3 --hour 22 \
  --cast 1 --count 1 --bodies beasts/stray:lunge:3:0.36:43:67
```

A body is `sheet:animation:facing:seconds:x:y`. For the movement itself
`client/examples/beasts.rs` puts frames of the real client side by side.

# Poente lighting references

The frame pairs use the walk in [check.py](../check.py) at 960 × 540.
The previous revision is the merge of #7 at f5c78ec. The lighting revision
is 3224577. The two outdoor clips show both revisions and use the same
timing as the parent checks. The indoor clip approaches the lamp at 24 fps.

Run the Vite development server in the piece directory and follow the
[parent setup](../README.md). From this directory run the two commands below.

```sh
python ../check.py frames --lighting --url http://localhost:5173
python report.py frames
```

The first command also compares with the earlier stability references.
The second prints the mean absolute RGB difference against each lighting
reference, the change between consecutive lawn frames, the sky threshold
count and the change between the first and twelfth street frames.

The lighting option also captures 32 frames at fixed simulation time and
a four-second approach to the reading lamp.

The sky check counts frames with a pixel above 235 in every RGB channel
in the upper 30% of the pan. It is specific to this path. Motion results
include the actual movement of leaves and do not measure flicker alone.

## Before

    room05 vs before 0.00
    room05 vs after 17.00
    street11 vs before 0.00
    street11 vs after 13.47
    grass24 vs before 0.00
    grass24 vs after 12.51
    pan06 vs before 0.00
    pan06 vs after 15.98
    Grass with wind 0.357
    Sky frames above threshold 0/60
    Street cut 5.04

## After

    room05 vs before 17.00
    room05 vs after 0.00
    street11 vs before 13.47
    street11 vs after 0.00
    grass24 vs before 12.51
    grass24 vs after 0.00
    pan06 vs before 15.98
    pan06 vs after 0.00
    Grass with wind 0.492
    Grass at fixed time 0.245
    Sky frames above threshold 0/60
    Street cut 4.64

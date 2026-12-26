# Decals

Eighty-eight marks and low heaps that lie on the ground. Feet are in the middle,
nothing is higher than 0.5 m, and nothing blocks.

| Names | On the ground | Notes |
| --- | --- | --- |
| `crack_1..5` | 3 to 5 m | `_3` is a net, `_4` has a pothole with gravel, `_5` has weeds |
| `patch_1..3` | 1.2 × 0.9, 2.4 × 1.2, 3 × 1.5 m | Asphalt repairs, long side along `x` |
| `tar_1..3` | 3 to 4.5 m | Sealed cracks, along `x` |
| `puddle_1..5` | 1.5 to 5 m | Mirror the sky. For hollows and gutters |
| `oil_1..3` | 1 to 2 m | Under machines and parked cars |
| `rust_stain_1..2` | 1.2 and 1.9 m | Under a barrel, a gutter, a downpipe or a car |
| `lane_white`, `lane_yellow` | 3 × 0.15, 4 × 0.33 m | `_1` along `x`, `_2` along `y` |
| `lane_arrow_1..4` | 3.4 m | Point to `+x`, `+y`, `-x`, `-y` |
| `crosswalk`, `crosswalk_y` | 2.6 × 4.3 m | For a road along `x`, along `y` |
| `parking_1..2` | 2.6 × 5 m | One bay, `_2` a quarter turn on |
| `tracks_1..4` | 5 m | Mud along `x`, along `y`, in a curve; `_4` is burnt rubber |
| `skid_ring` | 12 m across | Rings of black rubber where a van turns, twin tracks 1.8 m apart. For asphalt |
| `drain_1..2` | 1 m | Gully with bars, manhole |
| `leaves`, `paper`, `litter`, `gravel_spill`, `rubble` | 1.5 to 4 m | Grow with their number, `litter_7..12` once more from the start. `litter_1..6` carry newspaper, white bags and cans and read in dim places; `litter_7..12` are dark, for burnt ground. Best against walls and kerbs |
| `blood_1..3` | 1 to 2 m | Old and brown; `_3` is dragged along `x` |
| `scorch_1..4`, `ash_drift_1..3`, `frost_1..3` | 2 to 4.5 m | |
| `chalk_1..3` | 2.5 m | Upright on the screen |
| `landing_mark` | 2.8 m | Where couriers set down |
| `cable_1..4` | 2 to 4.5 m | `_1` along `x`, `_2` along `y`, `_3` a coil, `_4` a tangle |

```sh
tools/heavy python3 forge/decals.py                                     # flat marks
tools/heavy blender -b --factory-startup -P forge/decals.py             # solid things, then the sheet
tools/heavy blender -b --factory-startup -P forge/decals.py -- sheet    # the sheet alone
```

The last step makes the sheet lighter: the edges of the colour file are written
again with 14 steps (`slim` in `forge/decals.py`), its colours stay. It needs
`dwebp` and `cwebp`.

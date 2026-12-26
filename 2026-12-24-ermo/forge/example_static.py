"""A static pack: `tools/heavy blender -b --factory-startup -P forge/example_static.py`."""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0])
import kit

kit.reset()
sheet = kit.Sheet(".build/look/example_static")

barrel = kit.ph_model("Barrel_01")
kit.weather(barrel, rust=0.6, grime=0.5, dust=0.3)
sheet.still("barrel", barrel); kit.drop(barrel)

wall = kit.corrugated(2.2, 2.0, mat=kit.texture("rusty_metal_02", tint=(0.8, 0.85, 0.9)))
frame = [kit.box((0.08, 0.08, 2.1), (x, 0.06, 0), mat=kit.paint("post", kit.rgb("#4a4238"))) for x in (-1.1, 1.1)]
kit.weather([wall, *frame], streaks=0.8, grime=0.5, mud=0.5)
sheet.still("wall_x", [wall, *frame]); sheet.still("wall_y", [wall, *frame], turn=90); kit.drop(wall, *frame)

cloth = kit.paint("cloth", kit.rgb("#5c6048")); wood = kit.texture("rough_wood")
crates = [kit.box((0.9, 0.7, 0.6), (0, 0, 0), mat=wood), kit.box((0.5, 0.5, 0.5), (0.1, 0, 0.6), (0, 0, 20), mat=wood)]
sheet_cloth = kit.drape(crates, (1.8, 1.6), (0, 0), mat=cloth); kit.weather(sheet_cloth, dust=0.6, grime=0.5)
sheet.still("covered", [*crates, sheet_cloth]); kit.drop(*crates, sheet_cloth)

metal = kit.paint("pole", (0.12, 0.12, 0.13), metal=1)
lamp = [kit.pipe([(0, 0, 0), (0, 0, 3), (0.2, 0, 3.4), (0.8, 0, 3.5)], 0.045, metal), kit.box((0.5, 0.18, 0.09), (0.95, 0, 3.42), mat=metal),
        kit.box((0.42, 0.13, 0.02), (0.95, 0, 3.40), mat=kit.paint("bulb", kit.rgb("#ffb35a"), glow=1)), kit.cable((0, 0, 2.8), (-1.2, 0.6, 1.4), 0.3, mat=metal),
        kit.debris(30, 0.5, [kit.paint("chip", kit.rgb("#5b564e")), kit.paint("chip2", kit.rgb("#3a3632"))])]
kit.weather(lamp[0], rust=0.7); kit.weather(lamp[1], rust=0.4, dust=0.5)
sheet.still("lamp", lamp)
sheet.save()

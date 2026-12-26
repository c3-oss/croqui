"""The Verge: lawns, a ditch, dead fields, and the last delivery route still running."""
import numpy as np
from kit import Map

m = Map("verge", "grass_dead", seed=77)
R = m.rng
def some(name, n): return [f"{name}_{i}" for i in range(1, n + 1)]
def one(*names): return names[R.integers(len(names))]
def seen(x, y): m.keep(x - 1, y - 1, x + 5, y + 5)  # no tree between a light and the viewer

MAIN = [(0, 96), (44, 96), (58, 88), (122, 88), (138, 96), (192, 96)]
CRESCENT = [(44, 96), (44, 40), (50, 34), (82, 34), (88, 40), (88, 88)]
ROUTE9 = [(122, 88), (122, 46), (130, 38), (156, 38)]
FILLING = [(130, 92), (130, 132), (138, 142), (164, 142), (173, 132), (173, 96)]
TRACK = [(70, 88), (70, 128), (66, 146), (36, 148), (24, 142)]
DITCH = [(114, -2), (113, 50), (112, 84), (116, 104), (110, 124), (88, 127), (62, 123), (34, 127), (-2, 120)]
TURN = (156, 38)

# ---- ground
m.blobs("grass_dry", 0.34, 16); m.blobs("dirt_dry", 0.13, 10); m.blobs("dirt", 0.06, 6)
lawn = m.near([(47, 109)]); m.paint("grass_dry", lawn < 15 + 3 * m.noise(8)); m.paint("mud", lawn < 3.2 + 1.5 * m.noise(4))
for x0, y0, x1, y1 in ((14, 156, 44, 180), (48, 132, 64, 144), (50, 152, 78, 180), (106, 146, 128, 164), (136, 154, 178, 178), (90, 158, 104, 180)):
    m.paint("field_furrows", m.box(x0, y0, x1, y1) & (m.noise(9) > -0.85)); m.paint("dust", m.box(x0, y0, x1, y1) & (m.noise(7) > 0.75))
m.road(TRACK, 3, "gravel", broken=0.4, broken_material="dirt", line=None, rough=0.9); m.road([(70, 128), (96, 136), (112, 136), (130, 132)], 3, "dirt_dry", broken=0, line=None, rough=0.9)
m.road([(47, 112), (38, 128), (30, 140)], 2.4, "dirt_dry", broken=0, line=None, rough=0.8); m.road([(156, 50), (150, 70), (156, 92)], 2.6, "dirt_dry", broken=0, line=None, rough=0.9); m.road([(18, 30), (20, 90)], 2, "dirt", broken=0, line=None, rough=0.9)
near = m.near(DITCH); n = m.noise(8)
m.road([(53, 100), (48, 106), (45.4, 111)], 1.8, "mud", broken=0, line=None, rough=0.9); m.disc("mud", 43, 113, 3.4, 0.5)  # where the queue walks
m.paint("mud", near < 3.4 + 1.2 * n); m.paint("water", near < 1.9 + 0.8 * n)
for x, y, w, h, stuff in ((66.5, 118, 7, 14, "gravel"), (34, 120, 6, 13, "planks"), (107, 82, 10, 12, "dirt"), (103, 120, 6, 12, "planks"), (107, 57, 12, 5, "planks")): m.rect(stuff, x, y, x + w, y + h, on=["water", "mud"])
for x, y, r in ((51.4, 107, 1.9), (38, 105, 0.9), (124, 159.4, 0.9), (128.8, 159.4, 1.1), (133.6, 159.4, 0.8)): m.disc("mud", x, y, r + 1, 0.5); m.disc("water", x, y, r, 0.35)
m.slow("water")
m.road(FILLING, 6, edge="gravel", broken=0.45, line="lane_white", gaps=0.6); m.road(ROUTE9, 6.5, edge="gravel", broken=0.35, line="lane_white", gaps=0.4); m.road(CRESCENT, 6, edge="concrete", edge_width=1.2, broken=0.35, line="lane_white", gaps=0.7)
m.road(MAIN, 7, edge="gravel", edge_width=2, broken=0.3, line="lane_yellow", gaps=0.3)
m.disc("asphalt_broken", *TURN, 13, 0.08); m.disc("asphalt", *TURN, 10, 0.12); round_ = m.near([TURN])
if "skid_ring" not in m.props_known: m.paint("soot", abs(round_ - 6.2 - 0.6 * m.noise(9)) < 0.75)
m.paint("field_furrows", m.box(116, 11, 143, 31)); off = abs((m._xy()[1] - 10.9) % 5 - 2.5)  # from the nearest row of trunks
m.paint("grass_dry", m.box(116, 11, 143, 31) & (off < 1.35 + 0.5 * m.noise(4))); m.paint("mud", m.box(117, 12, 142, 30.4) & (off > 2.05 - 0.5 * m.noise(5))); m.disc("grass_dead", 134, 22, 4.6, 0.5); m.disc("mud", 161, 163.4, 4.4, 0.5); m.disc("mud", 163, 159.4, 2.6, 0.4)
m.rect("concrete", 91, 93, 113, 112); m.blobs("asphalt_broken", 0.25, 6, on=["concrete"], area=(91, 93, 113, 112))
m.rect("concrete", 136, 120, 158, 139); m.blobs("asphalt_broken", 0.4, 6, on=["concrete"], area=(136, 120, 158, 139)); m.blobs("dirt", 0.2, 5, on=["concrete"], area=(136, 120, 158, 139))
X, Y = m._xy(); far = np.clip((X - 140) / 44, 0, 1); a = m.noise(14)
m.paint("ash", (a * 0.4 + far * 1.35 > 0.98), on=["grass_dead", "grass_dry", "dirt_dry", "dirt", "dust", "field_furrows", "gravel"]); m.paint("soot", m.noise(7) + far * 1.3 > 1.75, on=["ash"])

m.edge(10)
m.free([(122, 88), (122, 46)], 6); m.keep(145, 27, 167, 49)

# ---- houses. Fronts face +y, or +x when flipped; `away` stands with its back to the street
m.rng = R = np.random.default_rng(28)  # the yards stay as they are when the ground changes
YARD = ["trampoline", "bird_bath", "bathtub", "garden_set", "clothesline", "swing_set", "wheelbarrow", "satellite_dish", "dog_house", "shed_1", "shed_2", "pool_empty"]
# what was carried out of two houses, and the lawns that are cared for all the same
m.put("eviction_1", 74, 26); m.put("eviction_2", 39, 48); m.put("yard_sign_3", 50.4, 27.6); m.put("yard_sign_3", 67, 27.4); m.put("yard_sign_7", 38.4, 57); m.put("yard_sign_7", 84, 57)
m.put("yard_sign_5", 39.6, 82.6); m.put("graves_1", 69, 53); m.put("covered_2", 72, 50.6); m.node("road_sign", 91.8, 46)
def plot(m, house, away=False, car=None, garage=True, door=0.0, extras=3, floor="planks"):
    x0, y0, x1, y1 = m.size(house); m.rect(floor, x0, y0, x1, y1); lawn = "grass_dry" if R.random() < 0.7 else "grass_dead"
    if not away: m.paint(lawn, m.box(-8.5, y1 + 0.5, 8.5, 8.5) & (m.noise(4) > -0.7)); m.rect("concrete", door, y1, door + 1.6, 9.5); m.keep(door - 0.2, y1 + 0.2, door + 1.8, 11)
    else: m.keep(-2, y1 + 0.1, 1.2, y1 + 2)
    m.put(house, 0, 0)
    side = -7 if garage and R.random() < 0.5 else 7
    if garage and m.fits("garage", side + (1 if side > 0 else -1), -2): m.put("garage", side + (1 if side > 0 else -1), -2); m.rect("concrete", side - 1, 1, side + 3, 9.5) if not away else None
    if car and not away: m.put(car, side + 0.6, 5.2, along="y", quiet=True)
    f = one("fence_picket", "fence_picket", "hedge_dead"); kinds = [f"{f}_1"] if f != "hedge_dead" else ["hedge_dead_1"]
    m.row(kinds, (-8.6, 8.6), (8.6, 8.6), holes=[(8.6 + door - 0.6, 8.6 + door + 2.4), (8.6 + side - 2, 8.6 + side + 3)] if not away else [(6, 10)], skip=0.18)
    m.row(["fence_wood_1"], (-8.8, -7.6), (8.8, -7.6), skip=0.15, holes=[(3 + R.integers(9), 14)]); m.row(["fence_wood_2"], (-8.8, -7.4), (-8.8, 8), skip=0.25); m.row(["fence_wood_2"], (8.8, -7.4), (8.8, 3), skip=0.35)
    if not away: m.put("mailbox", door - 1, 9.4, quiet=True); m.put("trash_bags_1", door + 3, 9.5, quiet=True)
    for _ in range(extras):
        X0, Y0 = m._p(0, 0); t = one(*[y for y in YARD if not any(p[0] == y and abs(p[1] - X0) + abs(p[2] - Y0) < 44 for p in m.props)] or YARD)
        for _ in range(8):
            if m.put(t, R.uniform(-7.5, 7.5), R.uniform(5.2, 7.6) if R.random() < 0.5 or not away else R.uniform(-7, -5), int(R.random() < 0.5), quiet=True): break
for x, y, h, k in ((31, 42, 6, dict(door=0.6)), (31, 60, 2, dict(door=-1.6, car="car_wreck_2")), (31, 78, 1, dict(door=-1.0, car="car_wreck_5"))):
    with m.at(x, y, flip=True): plot(m, f"house_ruin_{h}", **k)
for x, y, h, k in ((54, 20, 3, dict(door=-0.6)), (72, 20, 5, dict(door=-2.0, car="car_wreck_1"))):
    with m.at(x, y): plot(m, f"house_ruin_{h}", **k)
for x, y, h, k in ((59, 47, 1, {}), (59, 65, 6, {})):
    with m.at(x, y): plot(m, f"house_ruin_{h}", away=True, garage=False, **k)
for y, id in ((43.4, "verge_mailbox_11"), (61.4, "verge_mailbox_9")): m.put("mailbox", 84.2, y, 1); m.note(id, 84.2, y)
for x, y, h, k in ((77, 46, 2, dict(door=-1.6, garage=False)), (77, 64, 3, dict(door=-0.6, garage=False, car="car_wreck_4"))):
    with m.at(x, y, flip=True): plot(m, f"house_ruin_{h}", **k)
for x, y, h, k in ((101.5, 44, 5, {}), (101.5, 67, 1, {})):
    with m.at(x, y): plot(m, f"house_ruin_{h}", away=True, garage=False, **k)

# ---- Number 12, burnt, with a parcel service that never gave up
with m.at(93, 21):
    m.put("house_ruin_4", 0, 0); m.disc("soot", 0, 2, 7, 0.4, on=["grass_dead", "grass_dry", "dirt", "dirt_dry"]); m.put("mailbox", -2.4, 8.2); m.put("landing_mark", 0.6, 7.4); m.put("car_burnt_1", 7.6, 4, along="y")
    m.row(["fence_picket_1"], (-8, 9.6), (8, 9.6), holes=[(6.6, 10.6)], skip=0.4); m.row(["fence_wood_1"], (-8, -8), (10, -8), skip=0.3); m.put("scorch_2", -3, 6, force=True); m.put("scorch_4", 3, 5, force=True)
    for x, y in ((-3.6, 7), (2.8, 8.6), (-1, 6)): m.put(one("litter_2", "litter_4", "paper_2"), x, y, force=True)
    m.place("dog_house", "Number 12", -4.6, 6.4, 6, 6); m.lamp(1.9, 8.6, 0.2, "#ffab40", 3, 0.6, "strobe"); m.lamp(-0.7, 6.2, 0.2, "#ffab40", 3, 0.6, "strobe")
m.free([(88, 38), (93, 33), (93.4, 28)], 3)

# ---- just out of the gate
m.put("billboard_1", 20, 84.6); m.put("jersey_barrier_1", 9, 89.2, along="x"); m.put("jersey_barrier_2", 11.4, 102, along="x"); m.put("jersey_barrier_3", 16, 101.6, along="x"); m.put("road_sign_2", 18, 89.6); m.put("street_lamp_1", 14.4, 91, 1); m.put("bus_wreck", 27.4, 89.6, along="x"); m.lamp(24.6, 91.1, 2.3, "#d8f0dc", 6, 0.8, "failing"); m.put("tires_2", 20.6, 103.4); m.put("cones", 12.6, 92.2, quiet=True)
m.place("service_road", "The service road", 26, 90, 8, 12); m.place("couriers", "", 62, 79, 10, 6); m.put("barrel_fire", 8.4, 102.6); m.put("halfway_drums", 8, 104); m.put("bench_1", 14, 103.8); seen(8.4, 102.6)

# ---- the lawns: sprinklers for nobody
m.put("manhole", 47, 109, force=True); m.place("water_valve", "The lawns", 44.8, 106.8, 4.4, 4.4); m.put("car_radio_1", 42.4, 100.6)
for x, y in ((45, 101.8), (45, 105.8), (49, 105.8)): m.put("garden_lamp_1", x, y)
m.put("garden_lamp_2", 45.5, 104.2)
m.put("sprinkler", 50.4, 106.2); m.put("sprinkler", 37.4, 104.4)
m.put("candles_led_1", 46.6, 112.6, force=True); m.put("street_lamp_1", 58.6, 100.4)
m.put("bench_1", 41.4, 113.8); m.put("garden_set", 47.4, 114); m.put("swing_set", 57, 109, 1); m.put("trampoline", 35.4, 116.6); seen(51.4, 107); seen(53, 109)
m.row(["hedge_dead_1"], (32, 101.6), (62, 101.6), skip=0.25, holes=[(9, 21)]); m.row(["hedge_dead_2"], (31, 103), (31, 119), skip=0.3); m.row(["fence_picket_2"], (62.4, 101), (62.4, 119), skip=0.3, holes=[(6, 11)])

# ---- the depot
m.row(["fence_wire_1"], (90, 92.6), (114, 92.6), holes=[(2.4, 8)]); m.row(["fence_wire_2"], (90, 93), (90, 113), skip=0.1); m.row(["fence_wire_2"], (114.2, 93), (114.2, 101), skip=0.3); m.row(["fence_wire_1"], (90, 113), (108, 113), holes=[(8.6, 13)], skip=0.1)
for i in range(3): m.put("depot_locker", 101 + i * 4.05, 95.2)
m.place("depot", "Parcel depot", 100, 95.9, 9, 4); m.put("drone_pad", 98, 106.4); m.put("drone_pad", 106, 106.4); m.put("landing_mark", 98, 106.4, force=True)
m.put("truck_wreck", 92.6, 107.4, along="y"); m.put("van_wreck", 111.4, 108.6, along="y"); m.put("street_lamp_1", 96.4, 95.4); m.put("crates_3", 94.6, 95.2); m.put("halfway_cart", 104, 111.4); m.put("shopping_cart", 101.8, 110.4); m.put("speaker_pole", 111.6, 97); m.put("power_pole_2", 88.6, 91.4)
for x in (95.5, 99.5, 103.5): m.put("parking_1", x, 101.6, force=True)
m.free([(95, 88), (95, 100), (100, 110), (100, 122), (104, 126), (104, 134)], 3.2)

# ---- the school stop
with m.at(122, 62):
    m.place("route9_school", "The school stop", -4, -5, 9, 10); m.put("phone_booth", 5.2, -4.6); m.put("bench_1", 5.4, -1.6, along="y"); m.put("road_sign_1", 4.8, 1.6); m.put("crosswalk_y", 0, 5, force=True); m.put("suitcases", 6.2, 0.4); m.note("verge_bus_stop", 4.8, 1.8); m.put("bench_1", 5, 13.6); m.put("car_radio_1", 6.6, 13.4)
    m.rect("concrete", 4, -8, 24, 9); m.blobs("asphalt_broken", 0.4, 5, on=["concrete"]); m.put("swing_set", 12, -3.6); m.put("swing_set", 17.4, -3.6); m.put("trampoline", 14.6, 4); m.put("tires_1", 10, 2.8); m.put("tires_3", 18.6, 3); m.put("bus_wreck", 19.6, 7.4, along="x"); m.put("chalk_2", 11, 1, force=True); m.put("chalk_3", 15, 0, force=True)
    m.row(["fence_wire_1"], (4.4, -8.6), (26, -8.6), skip=0.12); m.row(["fence_wire_1"], (7, 9.6), (26, 9.6), skip=0.3, holes=[(8, 12)]); m.put("street_lamp_2", 4.6, 6.6)

# ---- the end of the route
with m.at(*TURN):
    m.place("route9_turn", "End of the route", -5, -5, 10, 10)
    for x, y, h, f in ((-10, -20, 4, 0), (4, -20.4, 5, 0), (18.6, -8, 6, 1)):
        with m.at(x, y, flip=bool(f)): m.put(f"house_ruin_{h}", 0, 0); m.disc("soot", 0, 0, 8, 0.4, on=["grass_dead", "grass_dry", "dirt", "dirt_dry", "ash"])
    m.put("car_burnt_2", -10.6, -13.4, along="x"); m.put("car_burnt_1", 12.4, 14.2, along="x"); m.put("mailbox", -4, -14.2); m.note("verge_card_house", -4, -14.2); m.put("mailbox", 1, -14.2); m.put("mailbox", 14.2, -3); m.put("street_lamp_3", -2, -14.4); m.put("road_sign_4", -14, 4)
    for x, y in ((-14.8, 9), (-8, 13.4), (1.4, 14.6), (9.6, 12.8), (14.4, 7.6)): m.put(one("hedge_dead_1", "trash_bags_2", "tires_2", "log_3"), x, y, quiet=True)
    for id, x, y in (("litter_3", -10.6, -3.4), ("litter_1", -10.4, -1.8), ("paper_1", -9.4, -5.6), ("litter_5", 6.8, 10.8), ("paper_3", 4.6, 10.2), ("litter_3", -3.4, -10.6), ("paper_1", 10.4, -4)): m.put(id, x, y, force=True)
    m.row(["guardrail_2"], (-11.6, -9), (-11.6, 11), gap=0.1, holes=[(5, 9.4)]); m.row(["guardrail_1"], (-6, -11.6), (12, -11.6), gap=0.1, holes=[(8, 12.4)]); m.row(["jersey_barrier_1", "jersey_barrier_3"], (4, 11.8), (11, 11.8), gap=0.5)
    m.put("car_wreck_3", -10.4, -7.4, along="x", force=True); m.put("skid_ring", 0, 0, force=True); m.put("terminus_sign", -5.4, -6.8, force=True); m.put("reflector_posts", -8, 11.6)
    m.put("landing_mark", 0, 0, force=True); m.lamp(5.6, -18, 0.8, "#ff8a3c", 9, 1.1, "fire"); m.fx("fire", 5.6, -18.4, 0.1, 0.9); m.fx("black_smoke", 5.6, -18.6, 1.6, 1.4)

bale = "bale_wrapped_1" if "bale_wrapped_1" in m.props_known else "hay_bale_1"
for x, y in ((121.6, 102.4), (110, 130.6), (146.4, 74)): m.put("tree_dead_13", x, y); m.keep(x, y - 3.4, x + 3.4, y)  # it lies toward -y and +x
# ---- the farm: house, silo, pump, a greenhouse with a light on
m.rng = R = np.random.default_rng(111)
m.put("house_ruin_6", 31, 157); m.put("silo", 19.4, 146.4); m.put("shed_2", 39, 152.2); m.put("windpump", 42, 143.4); m.put("tractor", 23.6, 159.6, along="x"); m.put(bale, 21, 152); m.put("hay_bale_2", 22.8, 153.6); m.put("hay_bale_1", 19.4, 154); m.put("barrels_blue_1", 39.8, 146, quiet=True)
m.put("greenhouse", 22, 132.4, 1); m.place("greenhouse", "The greenhouse", 20, 134.4, 5, 3.6); m.lamp(22, 132.4, 1.6, "#d08cff", 6, 0.9); m.put("barrels_blue_1", 26.4, 131.4); m.put("wheelbarrow", 18, 136.4); m.put("bathtub", 27.4, 134.6); m.put("scarecrow", 30.6, 136.8)
for a, b in (((14, 130), (30, 130)), ((14, 155.6), (24, 155.6)), ((36, 155.6), (46, 155.6))): m.row(["fence_wire_1"], a, b, skip=0.2)
m.row(["fence_wire_2"], (47, 150), (47, 180), skip=0.2, holes=[(8, 13)]); m.row(["fence_wire_1"], (50, 150), (78, 150), skip=0.25, holes=[(9, 14)]); m.row(["fence_wire_2"], (79, 150), (79, 180), skip=0.3, holes=[(12, 18)])
m.put("speaker_pole", 63, 166); m.place("speaker_pole", "", 61, 165, 4, 4); m.lamp(63.2, 166.3, 1.5, "#8ff0c0", 4, 0.6, "pulse"); m.keep(60.4, 163.4, 66, 169); m.put("scarecrow", 28, 170); m.put("pivot_arm_1", 56, 137.6); m.put("pivot_arm_2", 98, 170)

# ---- an orchard in rows, the irrigation line, and a corral that dogs took over
for i in range(6):
    for j in range(4):
        tree = one("tree_dry_1", "tree_dry_2", "tree_dry_4", "tree_dead_2", "stump_1"); there = R.random() < 0.8; x, y = 119 + i * 4.6 + R.uniform(-0.4, 0.4), 13.4 + j * 5 + R.uniform(-0.4, 0.4)
        if (i, j) in ((1, 1), (2, 1)): m.put("tree_dry_1" if i == 1 else "tree_dry_2", 119 + i * 4.6, y)
        elif there: m.put("stump_1" if (i, j) in ((3, 1), (3, 2), (4, 2)) else tree, x, y, quiet=True)
# somebody had a feast here, and its lights are on
m.put("lamp_string_1", 125.9, 18.4, force=True); m.put("garden_set", 127, 20.6); m.put("van_wreck", 136.6, 21); m.put("barrels_blue_1", 131, 25.6); m.put("tree_fallen_2", 138.4, 26, 1)
m.place("orchard_row", "The orchard", 117, 12, 26, 18); m.put("shed_1", 116.6, 30.6); m.put("wheelbarrow", 121, 31.4); m.put("crates_1", 125, 30.4)
for i in range(3): m.put("pivot_arm_1", 111 + i * 12.4, 156 + i * 0.0, quiet=True)
with m.at(160, 163):
    m.rect("dirt", -10, -7, 10, 7); m.row(["fence_wood_1"], (-10, -7), (10, -7), skip=0.1); m.row(["fence_wood_2"], (-10, -7), (-10, 7), skip=0.12); m.row(["fence_wire_1"], (-10, 7), (10, 7), holes=[(7, 12)]); m.row(["fence_wire_2"], (10, -7), (10, 7), holes=[(4, 8)], skip=0.1)
    m.put("shed_2", -6, -4.6); m.put("bathtub", 3, -5); m.put("algae_2", 3.2, -4, force=True); m.put("algae_1", 1.4, -3.6, force=True); m.put("hay_tarp", -0.6, 4.6); m.put("windpump", 7, -4.6); m.put(bale, -7.6, 2); m.put("hay_bale_2", -6, 4.4)
    for i in range(6): m.put(f"bones_{1 + i % 3}", R.uniform(-5, 7), R.uniform(-3, 5), force=True)
    m.place("corral", "The corral", -9, -6, 18, 12); m.lamp(-5.2, -3.5, 2.1, "#ffd9a0", 6, 0.8, "failing"); m.put("candles_led_4", 2.6, 3.6, force=True); seen(-5.2, -3); m.keep(-1, 5, 11, 15)

# ---- the water tower on its rise
m.disc("gravel", 92, 146, 8, 0.25); m.put("water_tower", 92, 145); m.place("water_tower", "The water tower", 86, 147.6, 12, 7); m.row(["fence_wire_1"], (84, 139), (101, 139), skip=0.2); m.row(["fence_wire_2"], (84, 139), (84, 154), skip=0.2); m.put("shed_1", 98.6, 142); m.put("bedrolls_2", 95, 150.4, force=True); m.put("barrel_fire", 96.8, 151); seen(96.8, 151); m.put("crates_1", 89, 141.6)
m.free([(92, 156), (92, 150), (100, 146), (104, 137)], 3)

# ---- the filling station and those who hold it
with m.at(146, 128):
    m.put("gas_station", 0, 0); m.place("filling_station", "The gas station", -9, 1, 18, 11); m.put("barrel_fire", -8, 3); m.put("barrel_fire", 9.6, 6.4); m.put("bedrolls_1", -8.6, -1.6, force=True); m.put("bedrolls_2", -6, -3.4, force=True); m.put("crates_5", -3.4, -4.6); m.put("crates_3", 10.4, -1.6); m.put("suitcases", -1.4, -5.4); m.put("suitcases", 9.8, 1)
    m.row(["barricade_1", "barricade_3"], (-11.6, -8), (-11.6, 6), gap=0.1, skip=0.1); m.row(["barricade_4", "barricade_2"], (-11, -9), (10, -9), gap=0.2, skip=0.15, holes=[(9, 13)]); m.row(["jersey_barrier_1", "jersey_barrier_2"], (-9, 10.8), (12, 10.8), gap=0.6, holes=[(7.6, 13)]); m.put("truck_wreck", 13.6, 0.6, along="y"); m.put("car_wreck_6", -7, 8.4, along="x"); m.put("bench_2", -8.4, 5.2); m.put("generator_small", 9.4, -4); m.note("verge_receipt_pump", -3, 3.7); seen(9.6, 6.4); m.put("oil_1", -3, 5, force=True); m.put("oil_3", 0, 7, force=True)
m.free([(146, 142), (146, 134), (141, 126), (142, 116)], 3)

# ---- towards Cinder
m.place("cinder_road", "", 160, 90, 8, 12); m.put("billboard_2", 150, 86.4); m.keep(147, 87, 160, 95); m.put("truck_wreck", 166.4, 101.8, along="x"); m.put("trailer", 157.6, 102.2, along="x"); m.put("car_burnt_2", 171, 91.2, along="x"); m.put("road_sign_2", 175, 90.6); m.put("jersey_barrier_1", 178.6, 101.4, along="x")
for x, y in ((150, 60), (178, 80), (180, 112)): m.fx("smoke", x, y, 0.2, 0.8)
m.put("log_3", 166, 74); m.put("scorch_3", 166, 74.6, force=True); m.fx("fire", 166, 74.4, 0, 0.8); m.fx("smoke", 166, 74, 1, 1); m.lamp(166, 74.6, 0.6, "#ff8a3c", 8, 0.9, "fire"); seen(166, 74)
with m.at(143, 82):
    m.rect("planks", -4.5, -4, 4.5, 3); m.blobs("soot", 0.4, 3, on=["planks"]); m.put("front_door", 0, 3); m.put("mailbox", -2.2, 5.6); m.note("verge_card_claim", 0, 3.3); m.lamp(0.9, 3.4, 2.2, "#ffc27a", 7, 0.9, "failing"); m.put("rubble_4", -2.6, -1, force=True); m.put("bathtub", 2.6, -2.2); seen(0, 3)

# ---- poles and lamps along the roads, pylons across the fields
for i, x in enumerate(range(24, 184, 16)): y = np.interp(x, [p[0] for p in MAIN], [p[1] for p in MAIN]); m.put(f"power_pole_{1 + (i % 5 == 3)}", x, y - 5.4, quiet=True)
for i, (x, y) in enumerate(((39.8, 52), (39.8, 70), (56, 29.8), (76, 29.8), (92.2, 56), (92.2, 78), (117.8, 74), (134, 34), (126, 104), (126, 122), (152, 138), (169, 120), (36, 100.6), (76, 92.8))): m.put("street_lamp_1" if i in (1, 2, 5, 7) else f"street_lamp_{2 + i % 2 * (i % 3 > 0)}", x, y, int(i % 3 == 0), quiet=True)
for x, y in ((48, 178), (84, 173), (120, 168), (152, 164), (184, 147)): m.put("pylon", x, y, quiet=True)

# ---- lights that nobody has told, on the walls that still stand
for x, y, f, u, v, lamp in ((54, 20, 0, -3.4, -4.1, ("#ffd9a0", 8, 1.0)), (31, 78, 1, -1.6, -3.6, ("#bfe6d8", 7, 0.8, "failing")), (31, 157, 0, -1.6, -3.1, ("#ffc27a", 8, 0.9, "failing")), (101.5, 67, 0, -2, -3.6, ("#ffb870", 8, 0.9)), (59, 65, 0, 1.6, -3.1, ("#bfd4ff", 6, 0.7, "failing"))):
    with m.at(x, y, flip=bool(f)): m.lamp(u, v, 2.1, *lamp)
m.put("jersey_barrier_1", 65.4, 115.4, along="y"); m.lamp(65.4, 115.4, 1.1, "#ffab40", 4, 0.8, "pulse"); m.put("bedrolls_2", 17, 38, force=True); m.put("suitcases", 15.6, 36.6); seen(17, 38)
# ---- told by things. It is trash day: a bag stands by every gate, and somebody still burns them in the meadow and sits down to watch
m.disc("soot", 79, 104.6, 6, 0.5, on=["grass_dead", "grass_dry", "dirt", "dirt_dry", "gravel"]); m.put("heap_3", 79, 103); m.fx("fire", 80.2, 104.4, 1.3, 0.8); m.put("cinder_bags_2", 83.8, 104.6); m.put("trash_bags_2", 82.6, 107); m.put("cinder_sofa", 72.8, 104.4, 1); m.put("wheelbarrow", 75.6, 108.4); m.put("shopping_cart", 78.4, 98.6)
m.put("ash_drift_1", 77, 107, force=True); m.put("scorch_1", 80, 106.6, force=True); m.put("tracks_2", 74, 96, force=True); m.keep(73.4, 99, 91, 114)
# the cars that stood still on a Thursday. One headlight has not noticed
for id, x in (("car_wreck_5", 65), ("car_wreck_1", 73.6), ("car_wreck_6", 79.4)): m.put(id, x, 91.8, along="x")
m.put("suitcases", 67, 94); m.put("tires_3", 82.8, 92.4, force=True)
# a family that walked: their car, and what they let go of, up to the hand that carried it
m.put("car_wreck_2", 118, 138.6, along="x"); m.put("suitcases", 114.6, 138.8); m.note("verge_list_car", 114.6, 139)
m.put("wheelbarrow", 101, 133.2); m.note("verge_list_barrow", 101, 133.4); m.put("cinder_tvs", 98.6, 132); m.put("litter_3", 102, 134.2, force=True); m.put("halfway_cart", 87, 131.6); m.put("suitcases", 91.6, 132)
m.put("scorch_1", 75, 135.6, force=True); m.put("log_1", 75, 133.8); m.put("bedrolls_1", 72.6, 135.4, force=True); m.put("bedrolls_2", 77.4, 136, force=True); m.put("paper_2", 76, 137.2, force=True); m.put("paper_1", 73.8, 137, force=True); m.put("crates_4", 78, 134); m.note("verge_list_camp", 75, 134)
m.put("suitcases", 62.6, 145); m.put("bench_1", 52, 145); m.put("bedrolls_2", 40, 145.4, force=True); m.put("suitcases", 37, 133)
# somebody lives under the lawn and has a machine running
with m.at(41, 25):
    m.disc("dirt", 0, 0, 2.6, 0.4); m.put("manhole", 0, 0, force=True); m.note("verge_hatch", 0, 0); m.lamp(0, 0.1, 0.15, "#ffd08a", 5, 1.0); m.put("halfway_antennas", -2.6, -2.2); m.put("generator_small", 2.4, -1.8); m.put("cable_2", 0.4, -1.4, force=True); m.put("satellite_dish", -3, 1); m.put("garden_set", 3, 2); m.put("car_radio_1", 1.6, 1); m.put("drums_1", 4.8, -0.6); m.keep(-3, -3, 5, 6)
# a table laid in the garden, with the lights on. Nobody came, or everybody left at once
with m.at(62, 79.6):
    m.put("lamp_string_2", -1.6, -1.6, quiet=True); m.put("lamp_string_2", -1.6, 3.2); m.put("halfway_table", -2.6, 0.8); m.put("halfway_table", -0.6, 0.8)
    for x in (-2.7, -0.5): m.put("bench_1", x, 2); m.put("bench_1", x, -0.4)
    m.put("generator_small", 3.6, -1); m.put("cable_1", 1.6, -0.6, force=True); m.put("cinder_sofa", 2.6, 2.6); m.put("paper_1", -1.4, 3, force=True); m.put("paper_3", 0.8, 1.4, force=True); m.keep(-6, -3, 5, 8)
# rows before the speaker, as at a service
for i, k in enumerate(("", "_3", "", "_2", "")): m.put(f"scarecrow{k}", 60 + i * 1.7, 162.4 - (i % 2) * 0.4)
for i, k in enumerate(("_2", "", "", "_3")): m.put(f"scarecrow{k}", 58.6 - (i % 2) * 0.4, 164.4 + i * 1.7, 1)
for i, k in enumerate(("", "_2", "")): m.put(f"scarecrow{k}", 61.4 + i * 1.9, 160)
m.put("scarecrow_4", 69.2, 163)
# Number 12 gets everything that has no other address
with m.at(93, 21):
    for id, x, y in (("parcels_4", -5.4, 7), ("parcels_2", -5.6, 5), ("parcels_3", -3.6, 9), ("parcels_5", 3.6, 6.2), ("parcels_1", 4.4, 8)): m.put(id, x, y)
    m.put("dog_house", -3.2, 5); m.lamp(-3, 5.9, 0.35, "#ffb066", 3.2, 0.9, "failing"); m.lamp(-4.6, 8.3, 1.3, "#cfe0ff", 5, 0.9, "failing")
m.put("garden_lamp_2", 100.2, 134.3)
# one arm of the irrigation still turns its water on, and one strip of the field has believed it
for x in (123.4, 128.2, 133): m.put("sprinkler", x, 158.6)
m.lamp(130, 156.3, 2.2, "#ffb040", 6, 0.9, "pulse"); m.scatter(some("grass_patch", 6) + some("grass_tuft", 8) + some("weeds", 9), n=70, area=(120, 157.4, 137, 162.4), apart=0.7); m.scatter(some("corn_dead", 4), n=16, area=(120, 160.6, 137, 163.6), apart=1)
# a bale that somebody lit to be seen
m.disc("soot", 128, 171.6, 3, 0.4); m.put("hay_bale_2", 128, 171); m.fx("fire", 128.2, 171.6, 0.8, 1.1); m.fx("smoke", 128, 171, 1.6, 1.3); m.lamp(128.3, 172, 1.2, "#ff8a3c", 9, 1.1, "fire"); m.put("scorch_2", 128, 172.6, force=True); m.put("bench_1", 125, 172.4, along="y"); m.put("suitcases", 125.4, 174.8); seen(128, 171)
# where people ask for each other: papers on a fence by the gate, a board at the school stop
m.put("fence_papers_1", 35.4, 91.2); m.put("candles_led_2", 34, 92.2, force=True); m.put("candles_led_1", 36.6, 92.1, force=True); m.lamp(35.4, 92.3, 0.4, "#ffc27a", 4, 0.8)
m.put("yard_sign_6", 117.4, 66.4); m.put("fence_papers_2", 117.4, 61.6)
m.put("yard_sign_4", 167.4, 91.4)
# the line for water still stands, without the people
m.put("water_queue_1", 41.8, 112)
# behind the houses. The last one was dug and not used
m.put("candles_led_3", 68.4, 54.6, force=True); m.lamp(68.4, 54.8, 0.4, "#ffc27a", 4.5, 0.9); seen(68.4, 54)
m.put("graves_2", 40, 163); m.put("covered_1", 163.4, 52)
# they sat down where the ships would come
m.put("chairs_waiting", 110, 170); m.lamp(110, 167.4, 1.9, "#bcd2ff", 6, 0.8, "failing"); m.keep(102, 162, 118, 178)
# a boat two miles from the water, and an order that came to a house that is gone
m.put("boat_2", 90, 167); m.put("nets_1", 92.2, 165.6); m.put("bucket_1", 91.4, 169); m.keep(87, 163.4, 97, 174)
m.put("fulfilment_load_1", 118.4, 43.6); m.put("fulfilment_load_3", 117.2, 44.8); m.put("fulfilment_hand_truck", 119.6, 45); m.lamp(118.8, 44.6, 2, "#8fd0ff", 6, 0.8, "failing"); m.keep(116, 42, 123, 49)
m.put("sprayer", 141.4, 165); m.put("tree_fallen_1", 113.4, 22); m.put("tree_fallen_2", 102, 54)
for j in range(3):
    for i in range(6): m.put(f"sunflower_dead_{1 + (i + j) % 4}", 17 + i * 2, 173.4 + j * 1.6)
for x, y, w in ((41.8, 112, 3), (163.4, 52, 2), (40, 163, 2), (69, 53, 3), (74, 26, 2), (39, 48, 2), (35.4, 91.2, 2), (141.4, 165, 2), (172, 150, 3), (117.4, 64, 1), (93, 28, 5)): m.keep(x - w - 0.6, y - 1.6, x + w + 5, y + 6.4)  # no tree before what one should read
# the ground burns below, further in each year
for id, x, y, k in (("fire_seam_2", 172, 150, 0), ("fire_seam_1", 177, 140, 1), ("fire_seam_3", 176.4, 158, 0), ("fire_seam_1", 178, 112, 1)): m.disc("soot", x, y, 3.4, 0.4); m.put(id, x, y, k)

# ---- things to read
for id, x, y, f, u, v in (("verge_doorframe", 54, 20, 0, -2, 0.5), ("verge_fridge", 31, 78, 1, 3, -2.9), ("verge_peaches", 101.5, 67, 0, 1.6, -2.9), ("verge_receipt_tin", 101.5, 44, 0, 3.3, 3.3), ("verge_card_roof", 31, 60, 1, -1.7, 4.3)):
    with m.at(x, y, flip=bool(f)): m.note(id, u, v)
m.put("stopped_hand", 31.6, 126.2); m.lamp(31.9, 126.5, 1.3, "#9fe6c0", 3.4, 0.6, "pulse"); m.note("verge_hand", 31.6, 126.6); seen(31.6, 126.2)
m.put("traffic_light", 92.8, 83.4, quiet=True); m.put("crosswalk", 92.5, 88, force=True); m.put("lane_arrow_1", 85.6, 89.7, force=True); m.put("lane_arrow_3", 99, 86.3, force=True); m.put("cones", 60, 92.6, quiet=True)
for x, y in ((57.6, 92.4), (133, 90)): m.put("road_sign_4", x, y + 0.4, quiet=True); m.lamp(x, y, 1.1, "#ff2a18", 1.6, 0.4)

# ---- dens
for x, y in ((18, 24), (39, 174), (98, 178), (177, 60)):
    m.disc("dirt", x, y, 5, 0.4); m.put("roots_2", x - 2, y - 2.6, quiet=True); m.put("log_3", x + 3, y - 2, quiet=True); m.put("boulder_3", x - 4.4, y + 0.6, quiet=True)
    for i in range(4): m.put(f"bones_{1 + i % 3}", x + R.uniform(-3, 3), y + R.uniform(-1, 3.4), force=True)

# ---- things to gather. Richer where it is farther
for id, x, y, want in (("bittergrass_patch", 23, 106, None), ("bittergrass_patch", 38, 111, None), ("luggage", 24.6, 101.2, None), ("car_wreck", 37, 90.6, "car"), ("road_sign", 34, 101, None), ("road_sign", 44, 99.6, None), ("road_sign", 20.6, 92.4, None), ("lost_cart", 52.2, 99.4, None), ("lost_cart", 51, 99.2, None), ("lost_cart", 14.6, 100.4, None), ("lost_cart", 16.4, 92.6, None), ("luggage", 28.4, 92.4, None), ("luggage", 31.8, 92.8, None), ("dead_lamp", 20, 99.6, None), ("dead_lamp", 48.6, 100.4, None), ("bittergrass_patch", 56, 117, None),
        ("bittergrass_patch", 24, 52, None), ("luggage", 48, 54, None), ("car_wreck", 47.6, 70, "car"), ("dead_lamp", 50, 39.4, None), ("luggage", 68.4, 42.6, None), ("lost_cart", 68, 77, None), ("car_wreck", 84, 80, "car"), ("bittergrass_patch", 104, 32, None), ("luggage", 106, 78, None),
        ("bittergrass_patch", 17, 164, None), ("bittergrass_patch", 45, 134, None), ("bittergrass_patch", 74, 166, None), ("bittergrass_patch", 100, 162, None), ("dead_lamp", 56, 149, None), ("car_wreck", 76, 143, None), ("road_sign", 72, 108, None),
        ("parcel_lockers", 110.4, 103.6, None), ("lost_cart", 91.6, 100.4, None), ("car_wreck", 118, 116, "van"), ("car_wreck", 137, 108, None), ("burnt_car", 141, 45, None), ("burnt_car", 176.4, 42, None), ("luggage", 148, 24.6, None), ("parcel_lockers", 141, 31, None),
        ("luggage", 137.6, 124.4, None), ("luggage", 153.4, 121.6, None), ("burnt_car", 164.4, 133, None), ("dead_lamp", 161, 146.4, None), ("car_wreck", 176, 126, "truck"), ("bittergrass_patch", 146, 168, None), ("lost_cart", 167, 172, None), ("road_sign", 128, 174, None),
        ("burnt_car", 148.6, 103.4, None), ("burnt_car", 176, 86.6, None), ("dead_lamp", 159, 60, None), ("car_wreck", 172, 44, "car"), ("bittergrass_patch", 178, 70, None)): m.node(id, x, y, want)

m.safe(0, 84, 20, 26); m.safe(176, 86, 16, 20)

# ---- what walks here: alone and weak by the gate, in packs and strong towards Cinder
# where something waits to be read, creatures stay away for three minutes
def spawn(kind, x, y, w, h, n, level, pack=(1, 1), again=45): m.spawn(kind, x, y, w, h, n, pack, again, level)
spawn("stray", 36, 103, 10, 16, 2, (1, 1), again=30); spawn("stray", 21, 50, 20, 34, 5, (1, 2), (1, 2)); spawn("stray", 48, 38, 36, 40, 6, (1, 3), (2, 2)); spawn("stray", 11, 12, 20, 24, 6, (2, 3), (3, 3)); spawn("courier", 50, 78, 34, 8, 4, (2, 2), again=30); spawn("courier", 47, 12, 34, 19, 4, (2, 3)); spawn("courier", 86, 24, 14, 12, 3, (2, 4), (1, 2))
spawn("stray", 36, 132, 32, 14, 3, (1, 3)); spawn("stray", 14, 157, 32, 23, 7, (2, 4), (3, 4)); spawn("stray", 50, 152, 28, 28, 4, (2, 4), (2, 2)); spawn("courier", 74, 100, 14, 22, 2, (2, 3))
spawn("courier", 91, 97, 22, 15, 6, (3, 4), (1, 2), again=120); spawn("collector", 94, 44, 18, 34, 4, (3, 4), again=180); spawn("collector", 126, 54, 20, 18, 4, (4, 5), (2, 2), again=180); spawn("courier", 118, 44, 26, 12, 3, (4, 5), again=180); spawn("stray", 117, 12, 28, 16, 5, (3, 5), (2, 3))
spawn("collector", 85, 139, 20, 18, 4, (4, 5), (2, 2)); spawn("lienman", 86, 146, 16, 12, 1, (4, 5)); spawn("collector", 136, 129, 22, 12, 7, (4, 6), (2, 3)); spawn("lienman", 134, 118, 24, 14, 3, (5, 6)); spawn("lienman", 132, 142, 30, 8, 2, (5, 6))
spawn("stray", 106, 146, 26, 32, 6, (3, 5), (3, 3)); spawn("stray", 150, 156, 20, 14, 5, (4, 5), (4, 5)); spawn("courier", 140, 150, 40, 28, 4, (4, 6), (1, 2)); spawn("courier", 140, 56, 24, 28, 4, (4, 6), (1, 2)); spawn("collector", 146, 98, 22, 12, 4, (5, 7), (2, 2)); spawn("lienman", 156, 84, 18, 10, 2, (6, 7)); spawn("stray", 166, 48, 16, 34, 6, (4, 5), (3, 3)); spawn("collector", 134, 40, 8, 8, 2, (5, 7), (2, 2))
spawn("van", 151, 33, 10, 10, 1, None, again=600)
spawn("stray", 54, 103, 10, 16, 3, (1, 1), again=30)

# ---- the rim: thick and tall far away, low on the near sides
rim = np.minimum(np.minimum(X, Y), np.minimum(m.w - X, m.h - Y)); back = np.minimum(X, Y) < 11
gate = (np.abs(Y - 96) > 7)
m.row(some("thicket", 4), (3, 7.6), (108, 7.6), skip=0.12); m.row(some("thicket", 4), (118, 7.6), (190, 7.6), skip=0.12); m.row(some("thicket", 4), (7.6, 10), (7.6, 88), skip=0.12); m.row(some("thicket", 4), (7.6, 124), (7.6, 188), skip=0.15)
m.row(["fence_wire_1", "fence_wood_1"], (10, 182.6), (182, 182.6), skip=0.2); m.row(["fence_wire_2", "fence_wood_2"], (182.6, 10), (182.6, 88), skip=0.2); m.row(["fence_wire_2"], (182.6, 104), (182.6, 182), skip=0.2)
m.scatter(some("tree_dead", 12) + some("tree_dry", 6), n=90, mask=(rim < 8) & back & gate, apart=2.4, same=9); m.scatter(some("tree_dead", 12), n=34, mask=(rim < 8) & ~back & gate, apart=5, same=16); m.scatter(some("bush_dry", 9) + ["boulder_1", "log_1", "stump_1"], n=90, mask=(rim < 8) & gate, apart=2, same=6)

# ---- growth: in drifts, along the ditch, out of the roads
m.keep(74, 8, 84, 13); m.keep(43, 100, 53, 107); m.keep(57.4, 51.6, 60.4, 57)  # the only way into the yard behind the house at 59, 47
soil = ["grass_dead", "grass_dry", "dirt_dry", "dirt", "dust", "field_furrows", "gravel"]; drift = m.noise(9); inner = rim > 10
for r in ((14, 156, 46, 180), (50, 152, 78, 180), (106, 146, 128, 164), (136, 154, 178, 178)): m.scatter(some("corn_dead", 4), per100=13, area=r, on=["field_furrows"], mask=np.clip((m.noise(10) + 0.25) * 3, 0, 1))
m.scatter(some("reeds", 4), n=170, mask=np.clip(1 - np.abs(near - 2.8) / 1.6, 0, 1), on=["mud", "water"]); m.scatter(["rock_4", "rock_5", "log_2", "tires_1", "shopping_cart"], n=16, mask=(near < 4) & (near > 2.5), apart=7)
m.scatter(some("tree_dry", 6) + some("tree_dead", 12), n=78, mask=np.clip(m.noise(22) + 0.1, 0, 1) * inner, on=soil, off=["field_furrows"], gap=0.8, apart=4, same=14); m.scatter(some("tree_dead", 12), n=30, mask=far * inner, on=soil + ["ash", "soot"], gap=0.8, apart=5, same=14)
m.scatter(some("grass_patch", 6), per100=2.4, mask=np.clip(drift + 0.3, 0, 1), on=soil, same=3); m.scatter(some("grass_tuft", 8), per100=7, mask=np.clip(drift * 1.4 + 0.2, 0, 1), on=soil); m.scatter(some("weeds", 9), per100=2.2, mask=np.clip(0.5 - drift, 0, 1), on=soil + ["concrete", "asphalt_broken"])
m.scatter(some("bush_dry", 9), n=130, mask=np.clip(drift, 0, 1) * inner, on=soil, off=["field_furrows"], apart=1.5, same=6); m.scatter(["boulder_1", "boulder_2", "rock_6", "rock_7", "rock_8", "log_1", "log_4", "stump_1", "stump_2"], n=46, mask=inner * 1.0, on=soil + ["ash"], gap=0.6, apart=6, same=14); m.scatter(some("rock", 3) + some("pebbles", 3) + some("sticks", 3), n=170, on=soil + ["ash"], apart=1)
m.scatter(["hay_bale_1", "hay_bale_2"] + [b for b in ("bale_wrapped_1", "bale_wrapped_2") if b in m.props_known] * 2, n=12, on=["field_furrows"], apart=8, gap=1); m.scatter(["mushrooms_1", "mushrooms_2"], n=14, mask=(near < 7) * 1.0, on=["dirt", "grass_dead"])
m.scatter(some("leaves", 3), n=60, on=["asphalt", "asphalt_broken", "concrete"], apart=4); m.scatter(some("crack", 5), n=70, on=["asphalt", "concrete"], apart=4); m.scatter(some("gravel_spill", 3) + some("rubble", 6), n=50, on=["asphalt", "asphalt_broken", "concrete", "planks"], apart=4); m.scatter(some("litter", 6) + ["trash_bags_3", "paper_1"], n=70, mask=np.clip(1 - m.near(MAIN) / 14, 0, 1) + 0.12); m.scatter(some("ash_drift", 3), n=46, on=["ash", "asphalt", "asphalt_broken"], mask=far)
m.scatter(["oil_1", "oil_2", "tracks_1", "tracks_4"], n=22, on=["asphalt", "asphalt_broken"], apart=6)

# fences wear differently: every third panel or so is another drawing of the same size
wear = np.random.default_rng(5); other = {f"{k}_{a}": [f"{k}_{b}" for b in (a + 4, a + 6)] for k in ("fence_wire", "fence_wood") for a in (1, 2)}
m.props = [(other[p[0]][wear.integers(2)], *p[1:]) if p[0] in other and wear.random() < 0.42 else p for p in m.props]
pools = [(x, y, k) for id, x, y, k in m.props if id == "pool_empty"]  # nothing flat over their sunken floor
m.props = [p for p in m.props if not (m.shape(p[0])[2] and any(abs(p[1] - x) < (4.8 if k else 2.8) and abs(p[2] - y) < (2.8 if k else 4.8) for x, y, k in pools))]

m.sky(ambient="#50608c", key="#f4d49c", fog="#3f4b62", haze=0.32, dust=0.35, wind=[1.6, 0.5], wet=0.12, grade=["#0b1022", "#787880", "#ffe6bc"], saturation=1.14)
# the van that turns here every night keeps its ring clean
m.props = [p for p in m.props if not (p[0].startswith(("rubble_", "litter_", "gravel_spill_", "paper_", "ash_drift_", "puddle_", "tracks_")) and np.hypot(p[1] - TURN[0], p[2] - TURN[1]) < 7.6)]
m.done()

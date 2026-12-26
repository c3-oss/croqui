"""Low Water: a city centre in a metre of green water. Shallow streets are slow, dark water stops feet, whatever is dry is a road."""
from collections import deque

import numpy as np
from kit import Map

m = Map("lowwater", "deep_water", seed=23)
DRY = ["tiles_street", "asphalt", "asphalt_broken", "concrete_wet", "silt", "mud", "algae_floor"]
GLOW = ["lowwater_glow_1", "lowwater_glow_2", "lowwater_glow_3"]
FLOAT = [f"lowwater_flotsam_{i}" for i in range(1, 5)] + ["algae_1", "algae_2", "algae_3"]
REEDS = ["reeds_1", "reeds_2", "reeds_3", "reeds_4"]
UNDER = "#86dcb4"  # Light that is still on below the surface.
CARS = ["car_sunk_1", "car_sunk_2", "car_sunk_3"]

NODES = [  # What, how many, where
    ("reed_bed", 3, (44, 16, 134, 32)), ("reed_bed", 7, (108, 134, 158, 166)), ("reed_bed", 3, (20, 88, 48, 114)), ("fish_hole", 4, (108, 130, 164, 166)), ("fish_hole", 3, (66, 62, 110, 102)), ("fish_hole", 3, (124, 40, 164, 82)),
    ("sunk_pipe", 5, (34, 126, 76, 166)), ("sunk_pipe", 3, (56, 104, 92, 138)), ("sunk_pipe", 3, (124, 58, 164, 82)), ("sunk_kiosk", 5, (84, 106, 160, 130)), ("sunk_kiosk", 3, (20, 40, 60, 86)), ("sunk_kiosk", 3, (134, 32, 164, 60)),
    ("dead_lamp", 3, (66, 62, 110, 102)), ("dead_lamp", 2, (120, 80, 164, 96)), ("luggage", 2, (20, 88, 48, 114)), ("parcel_lockers", 1, (47, 40, 60, 84)), ("lost_cart", 2, (84, 106, 160, 130))]

# ---- streets under water, with their width, and open water one can stand in

STREETS = [
    ([(46, 25), (66, 21), (88, 22), (110, 21), (132, 26)], 11), ([(88, 2), (88, 24)], 14),      # the quay and the ramp
    ([(88, 47), (88, 66)], 13), ([(74, 80), (54, 81), (36, 94)], 12),                            # to the plaza, and west
    ([(53, 45), (47, 62), (51, 80)], 11), ([(33, 66), (31, 92)], 7),                             # the tower's forecourt
    ([(90, 98), (92, 113)], 11), ([(82, 113), (98, 118), (120, 122), (141, 122), (154, 114)], 13),          # neon row
    ([(104, 84), (126, 89), (174, 88)], 13), ([(154, 114), (155, 90)], 10),
    ([(127, 45), (133, 60), (127, 75), (131, 90)], 10), ([(152, 56), (160, 72), (156, 90)], 8),  # the drowned roofs
    ([(127, 122), (131, 140)], 9), ([(149, 145), (163, 126), (158, 98)], 7), ([(120, 152), (107, 155)], 8)]
OPEN = [(88, 82, 20, 19), (32, 100, 14, 12), (135, 150, 21, 13), (54, 147, 19, 18), (93, 52, 9, 6), (151, 47, 10, 9), (78, 130, 9.5, 7.5)]
FLOORS = [(22, 43, 44, 66), (103, 49, 123, 62), (52, 99, 66, 111), (136, 34, 161, 57)]           # lobby, call centre, dive dock, roofs
WALKS = {  # Boards over the dark water: line and width
    "bus_bridge": ([(88, 27), (88, 48)], 5), "west": ([(53, 28), (53, 38), (52, 47)], 3), "east": ([(127, 28), (127, 47)], 3), "pipes": ([(84, 116), (74, 125), (65, 133)], 3.4),
    "south": ([(108, 156), (90, 159), (71, 153)], 3), "subway": ([(35, 109), (40, 121), (44, 132)], 3), "short": ([(62, 62), (72, 72)], 3), "terrace": ([(122, 57), (131, 57)], 4), "dock": ([(60, 100), (70, 92)], 4)}

X, Y = m._xy()
way = np.full(X.shape, 99.0)
for line, width in STREETS: way = np.minimum(way, m.near(line) - width / 2)
for x, y, a, b in OPEN: way = np.minimum(way, (np.hypot((X - x) / a, (Y - y) / b) - 1) * min(a, b))
way += np.clip(m.noise(7), -1, 1) * 0.9
for x0, y0, x1, y1 in FLOORS: way = np.minimum(way, np.maximum(np.maximum(x0 - X, X - x1), np.maximum(y0 - Y, Y - y1)))
wet = way <= 0
m.paint("water", wet); m.slow("water")

# ---- what is dry


def dry(material, mask, rough=0.7, size=4): m.paint(material, wet & (mask + rough * m.noise(size) < 0))


dry("silt", m.near([(110, 153), (130, 154), (150, 148)]) - 6, 3); dry("algae_floor", 1.9 - m.noise(9) * 2.4, 0.4)
dry("mud", m.near([(20, 96), (30, 108), (42, 106)]) - 2.6, 1.6)
for line, width in [([(44, 20), (66, 17), (88, 18), (110, 17), (134, 21)], 4), ([(82.5, 47), (82.5, 62)], 2.6), ([(76, 75.4), (54, 76.4), (47, 78)], 2.4), ([(84, 108), (99, 112.4), (120, 116.4), (141, 116.4), (149, 111)], 3), ([(106, 79), (126, 83.4), (140, 83)], 2.6), ([(128, 47), (128.6, 60), (123.4, 74)], 2)]:
    dry("tiles_street", m.near(line) - width, 0.9)                       # pavements at the feet of the towers
dry("tiles_street", np.abs(np.hypot((X - 88) / 1.05, Y - 82) - 17.4) - 1.5 + 9 * ((X + Y) > 178), 0.5)
dry("tiles_street", np.hypot(X - 88, Y - 80) - 4.6, 0.3)
m.paint("asphalt_broken", m.near([(88, 0), (88, 22)]) < 6 + 0.6 * m.noise(4)); dry("asphalt", m.near([(88, 0), (88, 16)]) - 4.6, 0.4)
dry("asphalt_broken", m.near([(136, 88), (176, 88)]) - 4.6, 0.8); dry("asphalt_broken", m.near([(88, 48), (88, 60)]) - 2.4, 2.2)
m.rect("carpet_rot", 22, 43, 44, 66); m.rect("tiles_street", 40, 48, 46, 60); m.rect("tiles_street", 22, 62, 44, 66)
m.rect("carpet_rot", 103, 49, 123, 58); m.rect("tiles_street", 103, 58, 123, 62)
m.rect("planks", 52, 100, 65, 110)
ROOFS = ((136, 34, 148, 45), (150, 35, 161, 47), (138, 47, 149, 57), (151, 49, 159, 56))
for box in ROOFS: m.rect("concrete_wet", *box)
ring = np.hypot(X - 54, Y - 147)
m.paint("concrete_wet", wet & (ring < 16.6 + 0.8 * m.noise(4)) & (ring > 5)); m.paint("silt", wet & (ring < 14) & (ring > 5) & (m.noise(6) > 0.9)); m.paint("water", wet & (ring > 8.5) & (ring < 16) & (Y - X > 97 + 2 * m.noise(5)))
gutter = np.minimum(np.minimum(np.abs(X - 54), np.abs(Y - 147)), np.abs(np.maximum(np.abs(X - 54), np.abs(Y - 147)) - 9)); m.paint("steel_grate", (ring < 3.4) | (gutter < 0.5) & (ring < 14) & m.of("concrete_wet", "silt"))
for x0, y0, x1, y1 in ((26, 94, 36, 101), (110, 60, 116, 66)): m.rect("tiles_street", x0, y0, x1, y1)

BOARDS, PLATFORM = [f"boardwalk_{i}" for i in (1, 2, 3, 4, 6)], "boardwalk_5"


def deck(id, x, y, a, b, along="x"):
    if along == "y": a, b = b, a
    m.rect("planks", x - a / 2, y - b / 2, x + a / 2, y + b / 2); m.put(id, x, y, along=along)


def boards(line, width):
    """A way of planks: pieces of 4 x 3 m along an axis, two abreast on wide ways, platforms at bends and on slanted ways."""
    m.paint("planks", m.near(line) < width / 2); m.free(line, width - 0.6)
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        dx, dy = abs(bx - ax), abs(by - ay); L = np.hypot(dx, dy); n = max(round(L / 3.8), 1); along = "x" if dx > dy else "y"
        for i in range(n):
            t = (i + 0.5) / n; x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            if min(dx, dy) > 0.5 * max(dx, dy): deck(PLATFORM, x, y, 4, 4); continue
            side = (width - 3) / 2 if width >= 4 else 0
            for o in ((-side, side) if side else (0,)): deck(BOARDS[m.rng.integers(5)], x + o * (along == "y"), y + o * (along == "x"), 4, 3, along)
    for x, y in line[1:-1]: deck(PLATFORM, x, y, 4, 4)


for line, width in WALKS.values(): boards(line, width)
walk = m.of("water", "silt", "algae_floor", "mud", "tiles_street", "asphalt", "asphalt_broken", "carpet_rot", "planks", "concrete_wet", "steel_grate")
for line, width in STREETS: m.free(line, 3.2)
m.keep(44, 137, 64, 157); m.free([(72, 128), (78, 131), (84, 131)], 5)


def put(id, x, y, mirror=0, along=None):
    """At this spot or the nearest that has room, up to 3 m away."""
    for r in np.arange(0, 3.1, 0.5):
        for t in np.arange(0, 6.28, 0.6 / max(r, 0.1)) if r else [0]:
            if m.put(id, x + r * np.cos(t), y + r * np.sin(t), mirror, along, quiet=True): return True
    m.warn(f"no room for {id} near {x}, {y}")


def add(id, *spot, **more):
    """What the pack may not hold yet."""
    if id in m.props_known: put(id, *spot, **more)


# ---- set pieces


def landing():
    for y in (7, 11, 15): put("guardrail_2", 80.6, y); put("guardrail_2", 95.4, y)
    put("street_lamp_1", 81.4, 17.4); put("road_sign_2", 84, 6.4); put("boat_2", 99, 25.4); put("boat_1", 74, 25.6, along="x"); put("barrel_fire", 80, 21.4); put("crates_3", 77.4, 17.6); put("bedrolls_1", 78, 19.4)
    put("jersey_barrier_1", 83, 18.8); put("jersey_barrier_3", 93.4, 18.4); put("traffic_light_wet", 95.6, 21.6); put("speaker_pole", 70, 17.4); put("cones", 92, 16.4); put("car_wreck_2", 104, 17.4, along="x")
    put("street_lamp_wet_1", 56, 19.6); put("street_lamp_wet_1", 121, 18.6); put("kiosk", 64.4, 16.6); put("lowwater_bollards", 112, 26, along="x"); put("lowwater_bollards", 60, 26.4, along="x")
    put("road_sign_1", 82.6, 24.4); put("bench_1", 84.4, 24.2); m.note("lowwater_buses", 82.7, 24.8); put("halfway_pump", 91.4, 23.6); m.note("lowwater_receipt_hand", 91.4, 24.7)
    add("bucket_1", 90.7, 25.1); add("bucket_2", 92.1, 24.6)


def buses():
    for id, x, y in (("bus_sunk_y", 84, 33.6), ("bus_sunk_2_y", 92.4, 40)): put(id, x, y)
    put("car_sunk_2", 84.6, 58.6, along="x"); m.lamp(87.4, 58.8, 0.2, "#ffe6b8", 8, 1.0, "failing")
    put("bus_sunk", 77, 38.3, along="x"); put("bus_sunk_2", 100.4, 33.6, along="x"); put("street_lamp_wet_2", 85, 45.4); put("car_sunk_3", 82.4, 43.6)
    m.lamp(88, 37, 2.4, "#ffb45a", 9, 0.9, "failing"); m.place("bus_bridge", "The buses", 84, 32, 8, 8)


def lobby():
    for id, y in (("office_wall_3", 48.9), ("office_wall_4", 60.9)): m.put(id, 20.6, y, force=True)
    for id, x in (("office_wall_1", 27.4), ("office_wall_2", 39.4)): m.put(id, x, 41.6, force=True)
    put("altar_screen_2", 33, 44); put("ramp_wall_2", 41.4, 45.8, along="x"); put("cinder_tvs", 28.6, 45); put("halfway_table", 37, 45.4)
    for y in (49.6, 52.2, 54.8, 57.4, 60): put("pew_chairs_1", 28.2, y); put("pew_chairs_3" if y == 54.8 else "pew_chairs_1", 37.4, y)
    put("cinder_tvs", 24, 47, mirror=1)
    for x, y in ((23.6, 64.6), (43.2, 62.4), (43.2, 48.2)): put("pillar_steel", x, y)
    put("halfway_planters", 26.4, 64.8, along="x"); put("halfway_planters_2", 40.2, 64.8, along="x"); put("strip_light_1", 33, 56); put("fulfilment_strip_dead_1", 28, 62); put("cable_2", 41, 57.4)
    for x, y in ((31, 47), (35, 58.6), (27, 56), (39, 63.4)): m.put(f"paper_{m.rng.integers(1, 4)}", x, y)
    m.lamp(33, 45.6, 2.2, "#9fd8e8", 11, 1.3, "steady"); m.place("lobby", "Ground floor", 24, 46, 19, 19); m.place("dispatch_board", "", 31, 45, 4, 4)
    add("turnstiles", 43.4, 51.6); add("turnstiles", 43.4, 58.4)
    m.rect("water", 22, 60, 27, 63); put("lowwater_desk_1", 24.4, 61.4); m.lamp(24.3, 61.9, 0.8, "#9fd8e8", 5, 0.7, "failing"); m.note("lowwater_desk", 24.6, 61.8); m.note("lowwater_script", 29.6, 49.8)


def call_centre():
    m.put("office_wall_2", 117, 47.4, force=True); put("cooler_unit_2", 104.6, 49.8); put("shed_1", 108.6, 49); put("stair_scaffold", 120.6, 49.7); m.note("lowwater_arrivals", 122, 50.7); m.note("lowwater_stairs", 120.6, 50.7)
    for id, x in (("cinder_spool", 106.4), ("halfway_table", 109.4), ("lowwater_desk_2", 115), ("workbench", 118.2)): put(id, x, 51.6)
    for x, id in ((106.4, "cinder_tvs"), (118, "crates_4")): put(id, x, 54.4)
    put("halfway_table", 112.4, 55); put("bench_2", 110.4, 56.6); put("bedrolls_2", 115.4, 54.4); put("lamp_string_2", 112, 58.4); put("generator_small", 120.6, 57); put("halfway_laundry", 119, 59.6); put("halfway_planters", 119.6, 61.2, along="x")
    m.lamp(112.4, 54, 2.3, "#ffc27a", 9, 1.1, "steady"); m.npc("sixtyone", 112.4, 53.2, facing=1); m.safe(102, 48, 22, 15); m.place("call_centre", "Customer care, 2nd floor", 103, 49, 20, 13)


def plaza():
    put("statue", 88, 80); put("fountain", 97.6, 74.4); put("street_lamp_wet_1", 74.4, 73.6); put("street_lamp_wet_1", 101.4, 90.4, mirror=1); put("street_lamp_wet_2", 100.6, 71); put("sign_neon_2", 79, 66.4)
    put("lowwater_planter_2", 83, 72); put("lowwater_planter_1", 94, 89)
    for x, y in ((78, 82), (99, 82)): put("bench_1", x, y)
    put("car_sunk_1", 95.4, 95); put("car_sunk_2", 72.6, 85); put("phone_booth", 81.6, 65.4)
    for x, y in ((85, 83), (91.6, 82.6), (88, 75.6), (90.6, 77)): m.put(GLOW[m.rng.integers(2)], x, y)
    add("escalator", 78, 75.4); add("lift_shaft", 75.6, 85); add("sign_neon_8", 115.6, 80.8)
    m.lamp(88, 83, 0.4, UNDER, 9, 0.8, "pulse"); m.place("plaza", "The square", 72, 66, 32, 32)


def subway():
    put("subway_entrance", 31, 95); put("street_lamp_wet_1", 24.4, 95.6); put("lowwater_bollards", 27, 103, along="x"); put("bus_sunk", 25.6, 108, along="x"); put("suitcases", 36, 96.4); put("notice_board", 26.4, 92.6)
    for x, y in ((31, 98.4), (29, 100), (33.6, 99.6)): m.put("lowwater_glow_1", x, y)
    m.lamp(31, 97.6, 0.5, UNDER, 11, 0.9, "pulse"); m.fx("mist", 31, 97.4, 0.2, 5); m.place("basement_two", "Basement Two", 28.6, 96.6, 5, 4.4)


def dive_dock():
    put("raft", 60, 113.4); put("boat_2", 67.4, 105); put("capstan", 58.6, 108.2); put("rope_1", 56.6, 107.4); put("barrels_blue_1", 54, 101.6); put("nets_2", 57.6, 101); put("crates_1", 63, 101); put("barrel_fire", 55, 105); put("bench_2", 53.6, 107)
    put("chain_2", 59.4, 110); m.lamp(60, 109.4, 2.0, "#ffb45a", 9, 0.8, "steady"); m.lamp(60, 113, 0.2, UNDER, 7, 0.7, "pulse"); m.npc("oren", 61, 107, facing=1); m.safe(51, 98, 16, 13); m.place("dive_rope", "The dive rope", 57.6, 106.4, 4.6, 4); m.note("lowwater_slate", 57.7, 108.9)


def neon_row():
    for i, (x, y) in enumerate([(91, 108.4), (101, 111.4), (119, 114.6), (129, 114.6), (139, 114.8), (149.6, 105)]): put(f"sign_neon_{i + 1}" if f"sign_neon_{i + 1}" in m.props_known else f"sign_neon_{i % 3 + 1}", x, y)
    put("kiosk", 110.6, 113); put("garden_set", 108, 116.6); put("garden_set", 113, 117.4); put("bench_2", 111, 116.2); m.lamp(110.6, 115.2, 1.9, "#ffcf8a", 7, 1.0, "steady"); m.place("cafe", "A café", 108.4, 114.4, 5, 4)
    put("bus_sunk", 121, 127, along="x"); put("traffic_light_wet", 95, 110); put("car_sunk_1", 98.4, 122); put("car_sunk_3", 136, 126.4); put("shopping_cart", 116, 115.4); put("lowwater_vent", 134, 114.6); put("depot_locker", 124.6, 114.4)
    for x, y in ((88, 112), (103, 118), (117, 120), (130, 121), (143, 119)): m.put(GLOW[m.rng.integers(3)], x, y)
    m.place("neon_row", "Neon Row", 86, 108, 64, 20)
    add("sign_neon_7", 113.2, 115); add("sign_life", 106.5, 102.5)


def drowned_roofs():
    for x, y in ((139.4, 37), (153, 38), (146, 53.6)): put("cooler_unit_2", x, y)
    put("water_tank", 158.6, 38); put("satellite_dish", 142.6, 36.4); put("antenna_3", 158, 52.6); put("billboard_1", 143, 35.2, along="x"); put("generator_small", 141, 49.4); put("bedrolls_1", 143, 51.4); put("barrel_fire", 142.6, 53.4); put("depot_locker", 154.4, 50.4)
    put("cooking_stove", 146.4, 49.4); m.note("lowwater_receipt_gas", 146.4, 50); put("car_radio_1", 155.6, 43.6, along="x")
    boards([(147, 41), (152, 41)], 3); boards([(143, 44), (143, 48)], 3); boards([(148, 52), (152, 52)], 3); crossed = m.of("planks")
    full = crossed | m.of("concrete_wet")
    for x0, y0, x1, y1 in ROOFS:  # Edges only towards open water, and where no boards lead over them.
        south = [(x, y1) for x in np.arange(x1 - 2, x0 + 1.9, -4) if not (full & m.box(x - 2, y1, x + 2, y1 + 3)).any()]
        east = [(x1, y) for y in np.arange(y1 - 2, y0 + 1.9, -4) if not (full & m.box(x1, y - 2, x1 + 3, y + 2)).any()]
        for n, at in enumerate(south): m.put(("roof_edge_x", "roof_edge_x_2")[n % 2], *at, quiet=True)
        for n, at in enumerate(east): m.put(("roof_edge_y_2", "roof_edge_y")[n % 2], *at, quiet=True)
        if (x1, y1 - 2) in east: m.put("roof_corner", x1, y1, quiet=True)
    m.place("roofs", "Second floor", 137, 35, 23, 21)


def tether_road():
    for x in (142, 146.2, 162, 166.2): put("guardrail_1", x, 82.6); put("guardrail_1", x, 93.8)
    for x in (140, 153, 166): put("street_lamp_1", x, 81.8)
    put("container_home_5", 146, 79.6); put("truck_wreck", 141.6, 92, along="x"); put("road_sign_2", 157.6, 82.8); put("speaker_pole", 151, 83); put("bollard_1", 168.4, 83.4); put("bollard_1", 168.4, 93)
    put("buoy_1", 166, 97.4); m.place("tether_road", "", 146, 83, 8, 10)


def gardens():
    for i, (x, y) in enumerate([(119, 145), (125, 141), (139, 138.6), (147, 142), (152, 150), (129, 151), (141, 156), (121, 159)]): put(f"tree_dead_{i + 1}", x, y)
    put("fountain", 135, 149); put("halfway_planters", 135.6, 145.2); put("halfway_planters_2", 131, 149.4, along="y"); put("bench_1", 131, 145.4); put("bench_1", 139.6, 150, along="y"); put("candles_led_1", 137.6, 151.4); put("street_lamp_wet_1", 129, 141); put("raft", 150, 157); put("boat_1", 114, 157); put("notice_board", 134.6, 139.6)
    m.place("gardens", "The gardens", 116, 138, 37, 25)


def pump_yard():
    for x, y, a in ((41, 134.4, "x"), (54, 130.4, "x"), (66.6, 135, "x"), (37.4, 147, "y"), (41, 160, "x")): put("pump_unit", x, y, along=a)
    for x in (45.6, 49.8, 58.6, 62.4): put(("pipe_run_1", "pipe_run_4")[int(x) % 2], x, 130.6)
    for y in (139, 143, 151, 155): put("pipe_run_2", 37.6, y)
    put("pipe_run_1", 68, 160.4); put("street_lamp_wet_1", 47, 133); put("cinder_light_mast", 69.6, 141, mirror=1); put("cinder_light_mast", 40.4, 152); put("kiosk", 71, 146.6); put("lowwater_vent", 63.6, 162)
    for a in np.arange(0, 6.28, 1.05): m.put(f"drain_{m.rng.integers(1, 3)}", 54 + 9 * np.cos(a), 147 + 9 * np.sin(a))
    put("pipe_run_2", 54, 134.4); put("pipe_run_1", 41.4, 147); put("pipe_run_4", 66.8, 147)
    for x, y in ((45, 138), (63, 138), (63, 156)): m.lamp(x, y, 0.1, UNDER, 4.5, 0.6, "pulse")
    m.lamp(54, 147, 0.4, UNDER, 10, 0.75, "pulse"); m.place("pump_yard", "Pump Six", 51.5, 144.5, 5, 5); m.spawn("pumpsix", 51, 144, 6, 6, count=1, respawn=600)


def pipes():
    for id, x, y in ((4, 79.4, 114), (1, 75.4, 114), (5, 71.4, 114), (2, 71.4, 118), (4, 67.6, 124.4), (1, 63.6, 124.4), (5, 59.6, 124.4), (2, 59.6, 128.4)): m.put(f"pipe_run_{id}", x, y, force=True)
    for x, y in ((71.2, 121.6), (70.4, 124.2)): m.put(f"lowwater_flotsam_{m.rng.integers(2, 5)}", x, y)
    m.lamp(74, 124, 1.6, "#ffb45a", 7, 0.8, "failing")
    put("pump_unit", 84.4, 126.4, along="y"); put("pipe_run_4", 80.6, 124.4, along="x"); put("lowwater_vent", 71.6, 133.6); m.put("lowwater_glow_1", 78, 130)
    m.lamp(78, 129.6, 0.2, UNDER, 8, 0.75, "pulse"); m.place("intake", "The intake", 74, 126, 9, 8)


def waymarks():
    """One thing to walk to wherever a way is long, dark and empty."""
    for x, y in ((58.4, 74.6), (134.6, 58.4), (149.8, 101)): put("street_lamp_wet_1", x, y)
    for x, y in ((55.8, 36.4), (124, 36)): put("boat_2", x, y)
    for x, y in ((37.6, 84.6), (113.4, 84.2)): put("traffic_light_wet", x, y)
    put("raft", 64.8, 61.2); put("car_sunk_1", 42.6, 88.8); put("car_sunk_3", 111, 93.4); put("car_sunk_2", 158, 97)


for piece in (landing, buses, lobby, call_centre, plaza, subway, dive_dock, neon_row, drowned_roofs, tether_road, gardens, pump_yard, pipes, waymarks): piece()

# ---- towers: they rise from the dark water where they hide no road, and face one if they can


def towers(hides, most, apart=0):
    """`hides` is the share of the footprint that may stand before a road."""
    LIKED = dict(office_1=0.4, office_4=0.4, office_3=-0.4); kinds = [(id, x, y) for id, x, y, _ in m.props if id.startswith("office")]
    P = 24; W = np.pad(walk, P); busy = np.pad(m.full.reshape(m.h, 4, m.w, 4).any((1, 3)), P); H, L = W.shape; spots = []
    tall_now = np.zeros(W.shape, bool)
    for id, x, y, _ in m.props:
        if id.startswith("office"): x0, y0, x1, y1 = m.size(id); tall_now[int(y + y0) + P:int(y + y1) + P, int(x + x0) + P:int(x + x1) + P] = True
    for id in ("office_1", "office_2", "office_3", "office_4", "office_wall_1", "office_wall_2", "office_wall_3", "office_wall_4"):
        tall = m.shape(id)[1]; bad = W.copy()
        for k in range(1, int(1.2 * tall) + 1): bad[k:, k:] |= W[:-k, :-k]
        S = np.pad(bad.cumsum(0).cumsum(1), ((1, 0), (1, 0))); T = np.pad(W.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        x0, y0, x1, y1 = (round(v) for v in m.size(id)); w, h = x1 - x0, y1 - y0
        area = lambda A, i0, j0, i1, j1: A[j1, i1] - A[j0, i1] - A[j1, i0] + A[j0, i0]
        for y in range(P - 3, H - P + 3 - h):
            for x in range(P - 3, L - P + 3 - w):
                if area(T, x, y, x + w, y + h) == 0 and area(S, x, y, x + w, y + h) <= hides * w * h:
                    face = (area(T, x + w, y, x + w + 3, y + h) / (3 * h) if "wall_1" not in id and "wall_2" not in id else 0) + (area(T, x, y + h, x + w, y + h + 3) / (3 * w) if "wall_3" not in id and "wall_4" not in id else 0)
                    rim = min(x - P, y - P) < 14
                    spots.append((face * 2 + m.rng.random() * 0.5 + (0.25 if rim else 0) + (0.2 if "wall" not in id else 0), id, x, y, w, h, x0, y0))
    n = 0
    for score, id, x, y, w, h, x0, y0 in sorted(spots, key=lambda s: s[0] + LIKED.get(s[1], 0), reverse=True):
        if n == most: break
        X0, Y0 = x - P - x0, y - P - y0
        if apart and score < 1.1 or any(k == id and abs(X0 - Y0 - a + b) < 34 and abs(X0 + Y0 - a - b) < 40 for k, a, b in kinds): continue  # One of a kind in a view.
        gap = 1 if score > 1.2 else 4; near = lambda A, g: A[max(y - g, 0):y + h + g, max(x - g, 0):x + w + g].any()
        if near(busy, gap) or near(tall_now, apart): continue
        if 0 <= X0 < m.w and 0 <= Y0 < m.h: m.put(id, X0, Y0, force=True); kinds.append((id, X0, Y0)); busy[y:y + h, x:x + w] = tall_now[y:y + h, x:x + w] = True; n += 1


towers(0.06, 99)
towers(0.3, 7, apart=9)


def sunk_roofs(n):
    """Lower houses: flat roofs a hand above the dark water, with what people left on them. Nobody gets there."""
    free = np.pad(m.of("deep_water") & ~m.full.reshape(m.h, 4, m.w, 4).any((1, 3)), 1)
    for _ in range(4000):
        if not n: break
        w, h = m.rng.integers(6, 13, 2); x, y = m.rng.integers(6, m.w - 6 - w), m.rng.integers(6, m.h - 6 - h)
        if not free[y - 1:y + h + 3, x - 1:x + w + 3].all(): continue
        n -= 1; free[y - 3:y + h + 5, x - 3:x + w + 5] = False; m.rect("concrete", x, y, x + w, y + h)
        if m.rng.random() < 0.6: m.rect("gravel", x + 1, y + 1, x + w - 1, y + h - 1)
        for id in m.rng.choice(["cooler_unit_2", "satellite_dish", "antenna_1", "water_tank", "halfway_planters_2", "crates_1", "halfway_antennas", "bedrolls_1", "rubble_3", "rubble_6", "garden_set"], 3, replace=False): m.put(str(id), x + 1.5 + m.rng.random() * (w - 3), y + 1.5 + m.rng.random() * (h - 3), quiet=True)


m.solid("concrete", "gravel")
sunk_roofs(26)
m.edge(5)

# ---- creatures

LOW, HIGH = 10, 17


def walked():
    """Metres on foot from the first gate, over whole square metres."""
    seen = m.reached()[1].reshape(m.h, 2, m.w, 2).any((1, 3)); far = np.full(seen.shape, np.inf); at = (int(m.start[1]), int(m.start[0])); far[at] = 0; queue = deque([at])
    while queue:
        j, i = queue.popleft()
        for dj, di, step in ((0, 1, 1), (0, -1, 1), (1, 0, 1), (-1, 0, 1), (1, 1, 1.41), (1, -1, 1.41), (-1, 1, 1.41), (-1, -1, 1.41)):
            v, u = j + dj, i + di
            if 0 <= v < m.h and 0 <= u < m.w and seen[v, u] and far[j, i] + step < far[v, u] - 0.01: far[v, u] = far[j, i] + step; queue.append((v, u))
    return far


FAR = walked(); FARTHEST = np.percentile(FAR[np.isfinite(FAR)], 96)


def spawn(monster, x, y, w, h, count, pack=(1, 1), respawn=45):
    """Creatures whose level grows with the walk from the first gate."""
    there = FAR[int(y):int(y + h), int(x):int(x + w)]; at = LOW + (HIGH - LOW) * float(np.clip((np.median(there[np.isfinite(there)]) - 35) / (FARTHEST - 35), 0, 1))
    lo, hi = m.known.get("monsters", {}).get(monster, {}).get("level", (LOW, HIGH)); a = int(np.clip(round(at - 0.6), max(lo, LOW), min(hi, HIGH))); b = int(np.clip(round(at + 0.6), a, min(hi, HIGH)))
    m.spawn(monster, x, y, w, h, count, pack=pack, respawn=respawn, level=(a, b))


spawn("lamprey", 44, 20, 22, 10, count=4, pack=(1, 2), respawn=40); spawn("lamprey", 108, 18, 26, 10, count=4, pack=(1, 2), respawn=40)
spawn("lamprey", 82, 48, 13, 14, count=3, pack=(1, 2)); spawn("wader", 82, 50, 12, 12, count=1)
spawn("lamprey", 73, 66, 30, 32, count=7, pack=(2, 3)); spawn("wader", 74, 67, 29, 31, count=4); spawn("attendant", 78, 72, 20, 18, count=2)
# Two pairs at a time, each a den of its own: an attendant alerts its den and calls one more.
spawn("attendant", 29, 45, 6, 5, count=2, pack=(2, 2), respawn=60); spawn("attendant", 30, 66, 7, 6, count=2, pack=(2, 2), respawn=60); spawn("attendant", 45, 71, 9, 10, count=3)
spawn("wader", 46, 76, 14, 10, count=2); spawn("lamprey", 42, 70, 26, 14, count=4, pack=(2, 2))
spawn("lamprey", 20, 90, 18, 20, count=6, pack=(2, 3)); spawn("wader", 20, 90, 20, 20, count=2); spawn("wader", 28, 68, 7, 20, count=1)
spawn("wader", 125, 66, 11, 21, count=3); spawn("lamprey", 125, 69, 11, 17, count=3, pack=(1, 3))
spawn("wader", 153, 69, 10, 7, count=2); spawn("attendant", 138, 39, 4, 4, count=2, pack=(2, 2), respawn=60); spawn("attendant", 156, 45, 4, 5, count=2, pack=(2, 2), respawn=60); spawn("lamprey", 152, 66, 11, 9, count=3, pack=(2, 2))
spawn("attendant", 84, 107, 34, 16, count=5, pack=(1, 3), respawn=60); spawn("wader", 112, 114, 38, 14, count=4); spawn("lamprey", 116, 114, 38, 15, count=5, pack=(2, 3))
spawn("lamprey", 70, 124, 16, 13, count=6, pack=(2, 3)); spawn("lamprey", 112, 84, 26, 9, count=4, pack=(1, 2)); spawn("wader", 108, 82, 30, 11, count=2)
spawn("lamprey", 117, 139, 36, 24, count=8, pack=(2, 4)); spawn("wader", 115, 138, 38, 25, count=5, pack=(1, 2)); spawn("wader", 153, 108, 12, 28, count=2)

# ---- what is there to take

near_deep = np.zeros(walk.shape, bool)
for i in range(-3, 4):
    for j in range(-3, 4): near_deep |= np.roll(~walk, (j, i), (0, 1))
SEEN = m.reached()[1].reshape(m.h, 2, m.w, 2).any((1, 3)) & ~m.box(50, 97, 69, 114) & ~m.box(102, 48, 124, 63)


def twin(id, x, y):
    """Whether the same news stand is in view already."""
    prop = m.shown(id, x, y)[0]
    return prop == "kiosk" and any(k == prop and abs(x - y - a + b) < 34 and abs(x + y - a - b) < 40 for k, a, b in [q[:3] for q in m.props] + [(m.shown(*n)[0], n[1], n[2]) for n in m.nodes_])


WHERE = dict(fish_hole=["water"], reed_bed=["water", "silt", "mud", "algae_floor"], sunk_pipe=["water", "silt", "concrete_wet"], sunk_kiosk=["water", "concrete_wet"])


def gather(id, n, area, apart=6):
    """Spots at the edge of the dark water."""
    ys, xs = np.nonzero(near_deep & SEEN & m.box(*area) & (m.of(*WHERE[id]) if id in WHERE else walk)); got = 0
    for i in m.rng.permutation(len(xs)):
        x, y = xs[i] + 0.5, ys[i] + 0.5
        if got < n and all(np.hypot(x - a, y - b) > apart for _, a, b in m.nodes_) and not twin(id, x, y) and m.node(id, x, y, quiet=True): got += 1
    if got < n: m.warn(f"room for {got} of {n} {id} in {area}")


def prune():
    """Takes away what stands where nobody gets."""
    seen = m.reached()[1]
    for n in list(m.nodes_):
        i, j = int(n[1] * 2), int(n[2] * 2)
        if not seen[max(j - 4, 0):j + 5, max(i - 4, 0):i + 5].any():
            m.nodes_.remove(n); m.walls[:] = [w for w in m.walls if not (w[0] - 0.1 <= n[1] <= w[2] + 0.1 and w[1] - 0.1 <= n[2] <= w[3] + 0.1 and w[2] - w[0] < 12)]; m.warn(f"{n[0]} at {n[1]}, {n[2]} was out of reach")


for what, n, area in NODES: gather(what, n, area)

# ---- what floats, grows and rusts

shallow, deep = m.of("water"), m.of("deep_water")
m.scatter(CARS, n=26, mask=shallow, gap=1.4, apart=9, same=16)
m.scatter(["street_lamp_wet_2", "lowwater_bollards", "lowwater_planter_2", "lowwater_planter_3" if "lowwater_planter_3" in m.props_known else "lowwater_planter_1"], n=22, mask=near_deep & walk & ~m.of("planks") & ~m.box(70, 64, 108, 101) & ~m.box(50, 98, 72, 118) & ~m.box(22, 44, 45, 66) & ~m.box(102, 48, 124, 63), gap=1.2, apart=8, same=26)
bare = m.box(100, 102, 114, 112)
for id, x, y, _ in m.props:
    if id == "barrel_fire": bare |= m.box(x - 1.5, y - 1.5, x + 4, y + 4)  # Reeds here would look as if they burned.
m.scatter(REEDS, per100=7, mask=(shallow | deep) * ~bare * near_deep * np.clip(m.noise(10) + 0.1, 0, 1), apart=1)
m.scatter(REEDS, per100=14, mask=(shallow | m.of("silt", "mud")) * m.box(110, 136, 160, 166) * np.clip(m.noise(7) + 0.2, 0, 1), apart=0.8)
m.scatter(FLOAT, per100=2.2, mask=(shallow | deep) * np.clip(m.noise(9) + 0.5, 0, 1), apart=2)
m.scatter(["lowwater_flotsam_5", "lowwater_flotsam_6"], n=12, mask=shallow, apart=18, same=40)
m.scatter(GLOW, n=34, mask=deep | shallow, apart=13)
m.scatter(["street_lamp_wet_2", "car_sunk_3", "tree_dead_2", "tree_dead_7"], n=36, mask=deep & ~bare, gap=1, apart=9)
m.scatter(["puddle_1", "puddle_2", "puddle_3", "puddle_4", "puddle_5"], per100=2.4, mask=1 - 0.65 * m.box(24, 46, 43, 65), on=["tiles_street", "concrete_wet", "asphalt_broken", "asphalt", "carpet_rot"], apart=2.5)
m.scatter(["litter_1", "litter_3", "leaves_1", "leaves_3", "paper_2", "crack_2", "crack_4"], per100=4, on=["tiles_street", "concrete_wet", "asphalt_broken", "carpet_rot", "silt", "mud"], apart=1.4)



def pools():
    """The foot of this pack is the surface of the water, so the pavement has sunk wherever one of its things stands."""
    drawn = [(id, x, y, mir) for id, x, y, mir in m.props] + [(*m.shown(id, x, y)[:1], x, y, m.shown(id, x, y)[1]) for id, x, y in m.nodes_]
    for id, x, y, mir in drawn:
        if m.props_known.get(id, {}).get("sheet", "").startswith("props/lowwater") and not id.startswith(("boardwalk", "roof_")):
            if id in GLOW: m.disc("water", x, y, 2.8, rough=0.25, on=DRY); continue
            x0, y0, x1, y1 = m.size(id, mir); m.rect("water", x + x0 - 0.7, y + y0 - 0.7, x + x1 + 0.7, y + y1 + 0.7, on=DRY)


def shore():
    """Pavement breaks off where it meets the water: bites, crumbs and mud in place of a cut edge."""
    paved, wet_ = m.of("tiles_street"), m.of("water", "deep_water"); by = lambda a: np.roll(a, 1, 0) | np.roll(a, -1, 0) | np.roll(a, 1, 1) | np.roll(a, -1, 1)
    rim, dice = paved & by(wet_), m.noise(1.3)
    m.paint("water", rim & (dice > 0.55)); m.paint("asphalt_broken", rim & (np.abs(dice) <= 0.55)); m.paint("silt", rim & (dice < -0.9))
    inner = paved & ~rim & by(rim); m.paint("asphalt_broken", inner & (m.noise(1.6) > 0.45))
    m.paint("asphalt_broken", m.of("water") & by(paved) & (m.noise(1.3) > 1.0))


pools(); shore()
for x, y, r in ((88, 38, 9), (88, 84, 14), (66, 112, 9), (54, 147, 11), (135, 150, 14), (112, 92, 10), (40, 78, 9)): m.fx("mist", x, y, 0.1, r)


def windows(apart=9):
    """Offices still lit below the surface, seen where a tower's face stands in the water near a road."""
    ys, xs = np.nonzero(walk); lit = [l["at"][:2] for l in m.lamps]
    for id, x, y, mir in m.props:
        for l in m.props_known.get(id, {}).get("lamps", []):
            if l["at"][2] < 0.5: u, v = l["at"][:2][::-1] if mir else l["at"][:2]; lit.append((x + u, y + v))
    for id, x, y, mir in list(m.props):
        if not id.startswith("office"): continue
        x0, y0, x1, y1 = m.size(id, mir); spots = [(x + x1 + 1, y + (y0 + y1) / 2), (x + (x0 + x1) / 2, y + y1 + 1)]
        for a, b in spots:
            wet = 0 <= a < m.w and 0 <= b < m.h and m.of("water", "deep_water")[int(b), int(a)]
            if wet and np.hypot(xs - a, ys - b).min() < 7 and all(np.hypot(a - u, b - v) > apart for u, v in lit): lit.append((a, b)); m.lamp(a, b, 0.2, UNDER, 8, 0.6, "failing" if m.rng.random() < 0.3 else "steady")


def on_tower(note, x, y):
    """On the tower nearest to this spot, where its face comes closest to walking ground."""
    seen = m.reached()[1]; ys, xs = np.nonzero(seen); faces = []
    for id, a, b, mir in m.props:
        if id.startswith("office") and np.hypot(a - x, b - y) < 30:
            x0, y0, x1, y1 = m.size(id, mir)
            for u, v in [(a + x1 + 0.2, b + t) for t in np.arange(y0 + 1, y1, 1)] + [(a + t, b + y1 + 0.2) for t in np.arange(x0 + 1, x1, 1)]:
                if np.hypot(xs / 2 - u, ys / 2 - v).min() < 1.4: faces.append((np.hypot(u - x, v - y), u, v))
    if faces: m.note(note, *min(faces)[1:])
    else: m.warn(f"no tower for {note}")


windows(); prune()
on_tower("lowwater_glass", 82, 58); on_tower("lowwater_card_tower", 116, 146)
for p in m.places:
    if p["name"] in ("lobby", "call_centre"): p["dry"] = True  # A roof that is not drawn.
m.sky(ambient="#587a2a", key="#9ab6e8", fog="#38482a", haze=0.45, rain=0.8, wet=1.0, wind=[0.6, 0.4], grade=["#0c1604", "#6a6e62", "#dce8ff"], saturation=1.2)
m.done()

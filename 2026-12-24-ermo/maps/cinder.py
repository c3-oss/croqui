"""Cinder: a landfill the size of a district. Ridges of rubbish are the walls, valleys of ash the roads."""
from collections import deque

import numpy as np
from kit import Map

m = Map("cinder", "rubbish", seed=11)
BAGS = ["cinder_bags_1", "cinder_bags_2", "trash_bags_2", "trash_bags_4"]
JUNK = BAGS + ["cinder_spool", "tires_1", "tires_2", "drums_1", "drums_2", "scrap_heap_1", "scrap_heap_2", "shopping_cart", "appliances_4"]
LITTER = [f"cinder_litter_{i}" for i in range(1, 7)] + ["litter_1", "litter_2", "litter_5", "paper_1", "paper_2", "trash_bags_3", "tires_3"] + [f"litter_{i}" for i in range(7, 13)]

NODES = [  # What, how many, where
    ("plastic_drift", 4, (22, 76, 62, 104)), ("lost_cart", 1, (22, 76, 56, 104)), ("luggage", 2, (96, 122, 116, 144)),
    ("ember_seam", 7, (28, 26, 74, 60)), ("ember_seam", 3, (54, 56, 72, 88)), ("slag_heap", 3, (30, 28, 72, 58)),
    ("slag_heap", 6, (84, 66, 118, 104)), ("plastic_drift", 4, (54, 90, 98, 112)), ("tyre_mound", 6, (24, 106, 56, 146)), ("car_wreck", 1, (24, 120, 56, 146)),
    ("gutted_fridge", 4, (56, 132, 100, 143)), ("plastic_drift", 5, (110, 22, 140, 52)), ("slag_heap", 3, (112, 22, 140, 66)),
    ("slag_heap", 5, (144, 32, 166, 54)), ("gutted_fridge", 2, (100, 16, 124, 60)), ("ember_seam", 3, (146, 54, 160, 80)),
    ("burnt_car", 2, (112, 80, 160, 98)), ("tyre_mound", 2, (128, 96, 146, 118)), ("slag_heap", 4, (102, 150, 138, 168)), ("ember_seam", 3, (102, 146, 138, 168)), ("dead_lamp", 2, (78, 16, 106, 46))]

# ---- the valleys: roads with their width, and open ground

HAUL = [(2, 88), (22, 87), (40, 91), (55, 100), (66, 101), (82, 100), (92, 97)]
CONVEYOR = [(104, 96), (117, 92), (132, 88), (174, 88)]
ROADS = [
    (HAUL, 11), (CONVEYOR, 13),
    ([(38, 84), (27, 72), (30, 60), (44, 46)], 9),                      # up to the seams
    ([(62, 36), (76, 24), (88, 29)], 9), ([(88, 34), (88, 2)], 11),     # the pass
    ([(89, 31), (103, 46), (96, 59), (99, 72)], 9),                     # from the pass to the stack
    ([(92, 29), (106, 19), (118, 33)], 8),
    ([(120, 46), (121, 59), (109, 73)], 6),                             # drum yard to the stack, narrow
    ([(136, 34), (155, 43)], 8), ([(156, 46), (149, 60), (158, 73), (149, 88)], 8),
    ([(55, 50), (67, 63), (60, 78), (70, 94)], 6),                      # the cut
    ([(38, 96), (24, 111), (36, 127)], 9),
    ([(47, 122), (57, 113), (70, 101)], 6),
    ([(50, 136), (64, 134), (94, 134)], 10),                            # the canyon of refrigerators
    ([(98, 128), (110, 113), (102, 99)], 9),
    ([(112, 132), (128, 136)], 8), ([(142, 124), (135, 109), (146, 92)], 10),
    ([(104, 142), (111, 157)], 6), ([(116, 160), (131, 158), (138, 146)], 5)]
OPEN = [  # x, y, radius along x, along y
    (37, 90, 14, 12), (73, 97, 13, 9), (99, 84, 19, 18), (47, 41, 20, 15), (63, 38, 12, 10), (88, 29, 10, 9), (125, 38, 16, 13),
    (155, 43, 11, 10), (39, 133, 16, 14), (104, 132, 13, 12), (142, 136, 18, 18), (113, 160, 10, 9), (150, 88, 12, 9), (24, 111, 7, 8), (103, 47, 8, 8), (98, 55.4, 6, 4.6)]
YARDS = [(23, 79, 51, 100), (63, 90, 84, 103), (85, 75, 111, 94), (65, 129, 92, 137), (97, 126, 113, 140), (113, 28, 135, 47), (112, 81, 160, 94), (83, 8, 94, 31), (127, 118, 140, 125), (110, 80, 166, 86)]
ISLES = [(40, 43, 3.4), (55, 37, 2.8), (48, 52, 2.4), (63, 45, 2.4), (33, 137, 2.2), (46, 128, 2.6), (120, 42, 2.0), (132, 32, 2.2), (150, 42, 2.8), (113, 156, 1.8), (152, 88, 0)]

X, Y = m._xy()
way = np.full(X.shape, 99.0)
for line, width in ROADS: way = np.minimum(way, m.near(line) - width / 2)
for x, y, a, b in OPEN: way = np.minimum(way, (np.hypot((X - x) / a, (Y - y) / b) - 1) * min(a, b))
way += -0.7 + np.clip(m.noise(8), -1.2, 1.2) * 1.4 + np.clip(m.noise(18), -1, 1) * 1.6
for x0, y0, x1, y1 in YARDS: way = np.minimum(way, np.hypot(np.maximum(np.maximum(x0 + 2 - X, X - x1 + 2), 0), np.maximum(np.maximum(y0 + 2 - Y, Y - y1 + 2), 0)) - 2 + 1.4 * m.noise(4))
for line, width in ROADS: way = np.minimum(way, m.near(line) - width * 0.32)
for x, y, r in ISLES: way = np.maximum(way, r * (1 + 0.3 * m.noise(3)) - np.hypot((X - x + Y - y) * 0.5, X - x - Y + y))
ridge, floor = way > 0, way <= 0


def heat(points):
    """1 where the rubbish burns, 0 where it is cold."""
    h = np.zeros(X.shape)
    for x, y, r, k in points: h = np.maximum(h, k * np.clip(1.4 - np.hypot(X - x, Y - y) / r, 0, 1))
    return h


HEAT = heat([(47, 42, 24, 1), (64, 66, 15, 1), (99, 72, 14, 0.7), (125, 34, 18, 0.45), (152, 62, 14, 0.7), (142, 136, 26, 0.55), (112, 164, 14, 0.7), (24, 140, 12, 0.5), (140, 104, 10, 0.4), (86, 50, 10, 0.4)])

# ---- how high the rubbish lies: crowns seen from afar, spurs one sees over, gaps with fire in them

CROWNS = [(32, 72, 8), (17, 52, 9), (46, 20, 11), (64, 18, 7), (79, 46, 9), (108, 58, 8), (124, 17, 11), (166, 26, 10), (138, 60, 10), (120, 116, 9), (127, 119, 8), (150, 112, 9), (82, 116, 8), (45, 112, 6), (14, 122, 9), (80, 74, 6), (164, 116, 9), (76, 152, 9)]
SPURS = [(56, 88, 9), (52, 122, 8), (66, 110, 7), (90, 107, 9), (118, 100, 8), (128, 100, 7), (92, 122, 6), (76, 142, 7), (118, 124, 7), (22, 100, 6), (55, 60, 6), (72, 82, 6), (112, 42, 6), (146, 70, 6), (118, 78, 7), (76, 34, 6)]
GAPS = [((56, 86), (63, 72)), ((78, 104), (84, 126)), ((112, 100), (122, 122)), ((36, 74), (52, 56)), ((104, 60), (113, 48)), ((140, 48), (147, 78)), ((62, 118), (56, 128)), ((118, 142), (124, 154)), ((128, 70), (124, 80))]
crest = 2.7 + 1.5 * m.noise(15)
for x, y, r in CROWNS: crest = np.maximum(crest, 6.6 - 3.4 * np.hypot(X - x, Y - y) / r)
for x, y, r in SPURS: crest = np.minimum(crest, 1.5 + 2.2 * np.clip(np.hypot(X - x, Y - y) / r - 0.7, 0, 9))
crest[(X < 9) | (Y < 9) | (X > 167) | (Y > 167)] += 1.4
front = np.full(X.shape, 14.0)                                           # diagonal steps up the screen to open ground
for k in range(13, 0, -1): s = np.zeros(X.shape, bool); s[k:, k:] = floor[:-k, :-k]; front[s] = k
high = np.minimum(np.minimum(np.clip(crest, 1.2, 6.6), 1.3 + 1.1 * np.maximum(way, 0)), (2 * front + 2.2) / 2.4)
gap = np.min([m.near(g) for g in GAPS], 0) < 2.2 + 0.8 * m.noise(4)

# ---- ground

m.paint("soot", way > 1.2)
m.solid("soot")
m.paint("ash", floor)
m.paint("dirt_dry", floor & (m.noise(20) > 0.8), on=["ash"])
for line, _ in ROADS[:3] + ROADS[4:6]:  # Two ruts where the trucks ran.
    away = m.near(line); m.paint("dirt", floor & (away > 0.7) & (away < 1.6) & (m.noise(6) > -0.5), on=["ash", "dirt_dry"])
m.paint("rubbish", floor & (way > -1.6 + 1.1 * m.noise(5)))
for line, width in ((HAUL, 6), (CONVEYOR, 8)):
    m.road(line, width, "gravel" if line is HAUL else "asphalt_broken", broken=0.35, broken_material="dirt", edge="dirt", edge_width=1.2, line=None, free=0)
m.paint("ash_ember", floor & (HEAT > 0.35) & (m.noise(7) > 0.75 - 0.6 * HEAT))
m.rect("concrete", 65, 92, 83, 100, on=["ash", "dirt", "gravel", "rubbish", "dirt_dry"])
m.rect("steel_grate", 69, 94, 81, 98)
m.disc("concrete", 98, 82, 12, 0.18, on=["ash", "dirt_dry", "gravel", "rubbish", "ash_ember"])
m.disc("concrete", 142, 136, 14.5, 0.08); m.disc("steel_grate", 142, 136, 6, 0.0)
pit = np.hypot(X - 142, Y - 136)
m.paint("asphalt_broken", np.abs(pit - 10.4) < 0.8, on=["concrete"])  # Where the Sorter's belts have run for years.
m.disc("mud", 126, 37, 10, 0.3, on=["ash", "rubbish", "dirt_dry"])
m.disc("dirt", 105, 133, 8, 0.25, on=["ash", "rubbish"]); m.disc("dirt", 37, 89, 9, 0.3, on=["ash", "rubbish", "dirt_dry"])
for line, width in ROADS: m.free(line, 3.4)
for loop in ([(24, 111), (23.5, 124), (26, 136), (34, 142), (46, 139), (50, 136)], [(33, 44), (40, 51), (52, 47), (66, 41), (60, 32), (46, 32), (33, 44)], [(155, 43), (147, 37), (158, 50)], [(114, 33), (124, 42), (136, 42)], [(105, 158), (116, 164), (120, 158)]): m.free(loop, 2.6)
m.keep(132, 126, 152, 146)

# ---- set pieces


def put(id, x, y, mirror=0, along=None):
    """At this spot or the nearest that has room, up to 3 m away."""
    for r in np.arange(0, 3.1, 0.5):
        for t in np.arange(0, 6.28, 0.6 / max(r, 0.1)) if r else [0]:
            if m.put(id, x + r * np.cos(t), y + r * np.sin(t), mirror, along, quiet=True): return True
    m.warn(f"no room for {id} near {x}, {y}")


def tents(x, y):
    """A fire, places to sit and things that were carried here."""
    with m.at(x, y): put("barrel_fire", 0, 0); put("bench_1", -0.4, 1.7); put("cinder_sofa", 0.3, -1.8); put("crates_2", 1.9, 0.6); put("bedrolls_2", -2.4, -0.4)


def pickers_row():
    put("picker_hut_1", 32, 81.5); put("picker_hut_2", 39.5, 80.5); put("picker_hut_3", 46.5, 83.5); put("picker_hut_2", 27, 97.5, mirror=1); put("picker_hut_1", 45, 99.3)
    put("generator_small", 35.2, 81); put("water_tank", 24.8, 81); put("halfway_laundry", 43, 80.4); put("halfway_tarp_2", 34.6, 80); put("cooking_stove", 35.6, 98.6)
    tents(40.4, 86); put("lamp_string_2", 33, 97.2); put("lamp_string_1", 36, 84); put("cinder_light_mast", 50, 86); put("workbench", 29, 84.6); put("halfway_cart", 48.4, 97)
    put("crates_3", 36.8, 80.8); put("crates_4", 41, 99.4); put("trash_bags_1", 30.4, 98.6); put("barricade_4", 52.5, 92.5, along="y"); put("barricade_3", 53.5, 102, along="y")
    m.npc("marisol", 37, 84.4, facing=1); m.safe(23, 77, 29, 25)
    m.place("pickers_row", "Pickers' Row", 33, 83, 10, 12)
    for x, y in ((41.5, 83.5), (28.5, 83.5), (43.5, 96.5)): m.node("slag_heap", x, y, want="scrap_heap")  # For the job `w_kilos`.
    m.note("cinder_hut", 32.6, 84.1); m.note("cinder_left", 28, 99.2); m.note("cinder_receipt_coal", 40.8, 100.2)
    put("billboard_1", 18, 81.5); put("power_pole_1", 23, 83.5); put("power_pole_2", 55, 92); put("street_lamp_1", 20, 94.5, mirror=0); put("car_wreck_2", 15, 96)


def weighbridge():
    put("picker_hut_3", 71, 91.5); put("truck_wreck", 78, 91.4, along="x"); put("traffic_light", 66.5, 93.6); put("street_lamp_1", 83, 93.6)
    for x in (67.6, 70.6, 73.6): put("jersey_barrier_1", x, 101.6)
    put("jersey_barrier_2", 83.4, 98.6); put("jersey_barrier_3", 64.5, 100.5, along="y"); put("road_sign_2", 84.8, 91.8); put("cones", 81, 100.4); put("speaker_pole", 63.4, 92.4)
    put("lane_arrow_1", 67, 97.4); put("oil_1", 72, 99); put("oil_2", 78, 97); m.place("weighbridge", "The truck scale", 69, 92.5, 12, 7); m.note("cinder_weighbridge", 71.8, 93.1); m.lamp(72.4, 93, 1.7, "#cfe6ee", 8, 0.9, "steady")


def stack():
    put("incinerator", 97, 80); put("chimney", 103.5, 78.5); put("conveyor_1", 88, 79.4); put("cinder_skip", 90.4, 83.4); put("cinder_skip", 108.6, 83, along="y")
    put("bulldozer", 107, 92, along="x"); put("drums_3", 92, 91.6); put("drums_4", 87.6, 87); put("appliances_3", 104.6, 86); put("drums_2", 101.4, 84.6)
    for x, y in ((99, 84.6), (96, 87), (102, 89)): put(f"scorch_{m.rng.integers(1, 5)}", x, y)
    m.lamp(98, 83.5, 1.0, "#ff7a28", 15, 1.4, "fire"); m.place("stack", "The stack", 86, 74, 26, 22); m.note("cinder_card_cause", 105.6, 92.1)


def returns():
    """Homeward's locker still takes parcels back, in front of a hill that burns."""
    put("heap_8", 92.5, 49); put("depot_locker", 93, 56.6); put("parcels_1", 90.6, 58.6); put("parcels_5", 100.4, 56.8); put("stopped_hand", 100.6, 55); put("cinder_bags_1", 89.4, 56)
    m.keep(95, 51.6, 101.6, 58)
    m.put("paper_2", 94.4, 58); m.put("litter_9", 99.4, 57.4); m.put("scorch_3", 95.6, 52.6)


def pass_road():
    put("bollard_1", 83.6, 17); put("bollard_1", 92.6, 17); put("chain_2", 86, 17); put("chain_2", 90, 17); put("speaker_pole", 94.6, 18.6); m.lamp(94.2, 18.4, 3.4, "#ffe0b8", 10, 1.2); put("road_sign_4", 82.8, 21)
    put("jersey_barrier_1", 84.6, 20.6); put("jersey_barrier_2", 91.4, 20.2); put("glass_cluster_1", 93.2, 11.4); put("glass_grass_2", 91.6, 7.6); put("glass_grass_1", 92.4, 14.4)
    put("puddle_3", 90.8, 26.4); put("puddle_4", 92.4, 28.8); put("glass_grass_1", 92, 25.4); put("glass_grass_2", 92.6, 27.4); m.lamp(90.8, 26.4, 0.3, "#5fe0c8", 6, 0.8, "pulse"); m.lamp(92.6, 29, 0.3, "#5fe0c8", 5, 0.6, "pulse")
    put("car_burnt_1", 94, 29.5, along="y"); put("barrel_fire", 84.6, 27.4); put("bedrolls_1", 83.4, 25.6); m.place("pass_chain", "The pass", 84, 14, 9, 7)


def drum_yard():
    for x, y, d in [(114.5, 30, 4), (117.4, 30, 4), (120.3, 30, 2), (123.4, 29.4, 4), (126.4, 29.4, 4), (115, 40, 4), (115, 43, 1), (129, 45.4, 4), (126, 45.6, 4), (123, 45.4, 2), (133.4, 43, 4), (122.6, 37.4, 3)]: put(f"drums_{d}", x, y)
    for x, y in ((116.6, 36.4), (131.4, 38.8)): put("gas_vent", x, y)
    for x, y, b in ((119.4, 41, 1), (130.6, 32.6, 2), (112.6, 34.4, 3), (125.4, 40.6, 3)): put(f"barrels_blue_{b}", x, y)
    for x, y, c in ((120, 38.6, "#c6e23a"), (126.6, 42, "#c6e23a")): put(f"puddle_{m.rng.integers(1, 6)}", x, y); m.lamp(x, y, 0.3, c, 5, 0.7, "pulse")
    put("cinder_light_mast", 113.4, 27.8); put("shed_2", 134.4, 28.8); m.place("drum_yard", "The drum yard", 118, 33, 4.5, 4.5); m.note("cinder_drum", 122.8, 38.3)


def shelf():
    put("excavator", 150, 36.4); put("tire_mound_2", 160.4, 38); put("cinder_skip", 163, 45, along="y"); put("car_wreck_4", 148.4, 50); put("trailer", 158, 34, along="x"); put("appliances_2", 153.6, 50.6)
    m.place("shelf", "The high shelf", 147, 34, 17, 18)


def tyres():
    for i, x, y in ((2, 31.6, 129.4), (2, 41, 125.6), (1, 45.6, 138.6), (1, 40.6, 141.4), (1, 50.4, 129.4)): put(f"tire_mound_{i}", x, y, mirror=int(m.rng.random() < 0.5))
    put("van_wreck", 49, 125.8, along="y"); put("car_wreck_6", 34, 131.6, along="x"); tents(40.4, 133.4); put("cinder_tvs", 43.4, 130.4); put("barricade_1", 53.6, 131, along="y"); put("barricade_3", 53.6, 139.4, along="y")
    put("notice_board", 37.4, 131); m.place("tyres", "The tires", 28, 125, 24, 17);


def fridge_row():
    for i in range(8): put("appliances_5" if i % 2 and "appliances_5" in m.props_known else "appliances_1", 70 + i * 2.4, 130)
    for x in (67, 74, 81, 88): put("lane_white_1", x, 131.6, mirror=0)
    for i, x, y in ((4, 70, 137), (3, 85, 137.4), (4, 88.4, 136.6)): put(f"appliances_{i}", x, y)
    put("street_lamp_1", 64, 131.4); put("street_lamp_1", 92.4, 129.4); m.lamp(78, 131.4, 1.2, "#cfe6ee", 7, 0.7, "failing"); m.place("fridge_row", "A row of refrigerators", 76, 131, 5, 4); m.note("cinder_receipt_fridges", 70, 130.7)


def impound():
    m.row("cinder_fence_1", (98, 126.6), (112, 126.6), holes=[(5, 9)]); m.row("cinder_fence_1", (98, 140), (112, 140))
    m.row("cinder_fence_2", (98, 126.8), (98, 140), holes=[(4.1, 8.4)]); m.row("cinder_fence_2", (112, 126.8), (112, 140), holes=[(4.1, 8.4)])
    put("picker_hut_3", 109, 128.6); put("halfway_table", 104.4, 130.4); m.npc("hollis", 104.4, 129.2, facing=1); put("lamp_string_3", 106.4, 130.6); put("stash_lockers", 101, 127.6)
    for i, (x, id) in enumerate([(99.6, "appliances_2"), (102, "cinder_spool"), (103.6, "crates_1"), (105.2, "suitcases"), (107.2, "cinder_sofa"), (109.4, "cinder_tvs"), (111, "drums_1")]): put(id, x, 138.4); put(f"paper_{i % 3 + 1}", x + 0.2, 137.2)
    for x, id in ((100, "bathtub"), (102.4, "satellite_dish"), (104.6, "generator_small"), (106.6, "shopping_cart"), (108.6, "crates_4")): put(id, x, 136.4)
    put("halfway_laundry", 108.6, 133.8); m.note("cinder_tag_212", 108.6, 134.2); m.note("cinder_card_name", 98.2, 137.4); put("cinder_light_mast", 114, 128.6); put("chalk_2", 104, 133.4); m.safe(96, 125, 18, 17); m.place("impound", "The impound", 102, 130, 5, 4.6)


def sorting_floor():
    put("magnet_crane", 130.6, 121.4); put("cinder_light_mast", 128.6, 129); put("cinder_light_mast", 155, 127, mirror=1); put("cinder_light_mast", 146.6, 150.4)
    put("conveyor_2", 131.6, 112.6); put("conveyor_2", 131.6, 99.5); put("car_burnt_1", 157.4, 137, along="y")
    for deg, id in ((172, "tire_mound_1"), (188, "tires_1"), (198, "tires_2"), (242, "scrap_heap_2"), (258, "scrap_heap_1"), (276, "scrap_heap_3"), (52, "appliances_2"), (88, "appliances_4"), (104, "appliances_3")):
        a = np.radians(deg); put(id, 142 + 14.4 * np.cos(a), 136 + 14.4 * np.sin(a))  # Sorted: tyres, steel, white goods.
    m.place("sorter_pit", "The sorting floor", 139.5, 133.5, 5, 5); m.spawn("foreman", 139, 133, 6, 6, count=1, respawn=600); m.lamp(133.4, 124.4, 3.2, "#ffc27a", 19, 1.1)


def conveyor_road():
    for x in (116.2, 129.3, 142.4): put("conveyor_1", x, 82.6)
    put("truck_wreck", 134, 85.6, along="x"); put("car_burnt_2", 146.4, 94.6); put("car_burnt_1", 131, 95.4, along="x"); put("bus_wreck", 120, 86, along="x"); put("guardrail_1", 118, 98); put("guardrail_1", 122.4, 97.4); put("jersey_barrier_3", 136.6, 95)
    for x in (126, 152): put("street_lamp_1", x, 85)
    put("street_lamp_3", 139.4, 84.8); put("road_sign_2", 157, 83); put("jersey_barrier_1", 161, 94.4); put("jersey_barrier_2", 164.4, 94.4); put("jersey_barrier_1", 164.6, 82)
    for x in (150, 157, 163): put("floor_arrow_1", x, 88)
    for y in (84.5, 88, 91.5): m.lamp(171.5, y, 3.4, "#bfe2f2", 9, 1.0, "steady"); m.fx("frost", 170, y, 0.2, 1.2)
    for x, y in ((166.6, 85.4), (165, 90), (168.4, 88), (161.6, 87)): put(f"frost_{m.rng.integers(1, 4)}", x, y)
    put("pallet_1", 166.6, 94.6); put("pallet_2", 168, 82); put("parcels_2", 162, 82.2); m.place("conveyor_road", "The conveyor road", 114, 82, 44, 13)


def overspill():
    put("cinder_tvs", 118, 154.6); put("car_burnt_2", 107, 164, along="x"); put("gas_vent", 119.6, 163); put("scrap_heap_3", 109, 153.4); put("bones_2", 113, 160); m.place("overspill", "The overspill", 105, 153, 17, 14)


for piece in (pickers_row, weighbridge, stack, returns, pass_road, drum_yard, shelf, tyres, fridge_row, impound, sorting_floor, conveyor_road, overspill): piece()

# ---- the ridges: mounds of the height that the ground asks for, round what already stands


KIN = {"heap_1": "heap_9", "heap_2": "heap_10", "heap_5": "heap_11", "heap_7": "heap_12"}


def ridges():
    P = 10
    wall = np.pad(ridge, P, constant_values=True); taken = np.pad(m.full.reshape(m.h, 4, m.w, 4).any((1, 3)), P); bare = wall & ~taken & ~np.pad(gap, P, mode="edge"); H, W = wall.shape
    steps_up = np.pad(front, P, constant_values=14.0); want, hot = np.pad(high, P, mode="edge"), np.pad(HEAT, P, mode="edge"); F = np.fft.rfft2; ys_, xs_ = np.mgrid[0:H, 0:W]; hot[np.pad(way > 9, P, constant_values=True)] = 0; ys, xs = np.mgrid[-9:10, -9:10]; twins = {}

    def cells(id, mir, grow):
        k = np.zeros(xs.shape, bool)
        for b in m.shape(id)[0]: b = (b[1], b[0], b[3], b[2]) if mir else b; k |= (xs > b[0] - grow) & (xs < b[2] + grow) & (ys > b[1] - grow) & (ys < b[3] + grow)
        return k

    def spread(k): z = np.zeros((H, W)); i, j = np.nonzero(k); z[(9 - i) % H, (9 - j) % W] = 1; return F(z)
    def count(field, k): return np.fft.irfft2(F(field.astype(float)) * k, (H, W))

    def fill(ids, cover, spill, over, under, burning=None):
        """Mounds of these kinds and their second drawings until none covers enough bare ground. `over` and `under` say how far from the wanted height they may be."""
        shapes = []; ids = ids + [KIN[id] for id in ids if KIN.get(id) in m.props_known]
        for id in ids:
            for mir in (0, 1):
                k = cells(id, mir, 0.4); ks, tall = spread(k), m.shape(id)[1]
                shapes.append((id, mir, k, ks, (count(~wall, ks) <= k.sum() * spill) & (count(taken, spread(cells(id, mir, 0.1))) < 0.5) & (tall <= want + over) & (tall >= want - under) & (count(steps_up < 1.2 * tall - 1.5, ks) <= 0.05 * k.sum())))
        idle = 0
        while idle < 2 * len(shapes):
            id, mir, k, ks, fit = shapes[m.rng.integers(len(shapes))]; gain = count(bare, ks) / k.sum()
            ok = fit & (gain > cover)
            if id in twins: ok &= ~twins[id]
            if burning is not None: ok &= (hot > 0.55 * m.rng.random(hot.shape) + 0.1) == burning
            if not ok.any(): idle += 1; continue
            idle = 0; score = np.where(ok, gain + 0.35 * m.rng.random(hot.shape), 0); y, x = np.unravel_index(score.argmax(), score.shape)
            jx, jy = m.rng.random(2) * 0.6 + 0.2; m.put(id, float(np.clip(x - P + jx, 0, m.w - 0.1)), float(np.clip(y - P + jy, 0, m.h - 0.1)), mir, force=True)
            twins[id] = twins.get(id, False) | (np.abs(xs_ - ys_ - x + y) < 24) & (np.abs(xs_ + ys_ - x - y) < 5)  # No copy beside it on the screen.
            if burning: hot[np.hypot(xs_ - x, ys_ - y) < 11] = 0
            i, c = np.nonzero(k); bare[np.clip(y + i - 9, 0, H - 1), np.clip(x + c - 9, 0, W - 1)] = False

    for burning in (True, False):
        fill(["heap_wall_1", "heap_wall_3", "heap_8"] if burning else ["heap_wall_2", "heap_wall_4", "heap_7"], 0.6, 0.1, 0.4, 1.6, burning)
        fill(["heap_6"] if burning else ["heap_7"], 0.55, 0.12, 0.5, 1.4, burning)
        fill(["heap_4", "heap_3"] if burning else ["heap_5"], 0.5, 0.15, 0.5, 1.2, burning)
    fill(["heap_1", "heap_2", "tire_mound_1", "heap_1"], 0.5, 0.2, 0.7, 1.2)
    fill(["heap_5", "heap_7"], 0.45, 0.18, 0.3, 4)
    fill(["heap_1", "scrap_heap_3", "cinder_bags_2", "heap_2"], 0.4, 0.3, 2, 9)
    low = gap & (way > 0.5)
    m.scatter(["scrap_heap_1", "scrap_heap_2", "scrap_heap_3", "cinder_bags_1", "cinder_bags_2", "appliances_4", "tires_2", "drums_2"], per100=9, mask=low, apart=1.8)
    m.scatter(["fire_seam_1", "fire_seam_2", "fire_seam_3"], per100=5, mask=low, apart=2.6)


ridges()
m.edge(5)

# ---- what burns

for line in ([(33, 34), (42, 38), (50, 44), (58, 43), (68, 37)], [(36, 48), (43, 49), (52, 54), (60, 56), (65, 64), (63, 75), (67, 85)], [(114, 48), (118, 55), (113, 68)], [(152, 54), (155, 62), (152, 72), (157, 78)], [(107, 150), (114, 156), (119, 166)], [(131, 100), (139, 104), (143, 114)], [(24, 116), (30, 122)], [(95, 48), (92, 58)]):
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        n = max(int(np.hypot(bx - ax, by - ay) / 4.2), 1)
        for t in (np.arange(n) + m.rng.random(n) * 0.5) / n:
            x, y = ax + (bx - ax) * t + m.rng.normal() * 0.7, ay + (by - ay) * t + m.rng.normal() * 0.7
            if way[int(y), int(x)] < -0.5: m.put(f"fire_seam_{m.rng.integers(1, 4)}", x, y, mirror=int(m.rng.random() < 0.5))
    m.paint("ash_ember", floor & (m.near(line) < 1.6 + 1.1 * m.noise(4)), on=["ash", "rubbish", "dirt_dry", "dirt", "mud"])

# ---- what is there to take


def gather(id, n, area, apart=6):
    """Spots at the foot of the ridges."""
    x0, y0, x1, y1 = area; got = []; ok = floor & SEEN & (way > -2.6) & (way < -0.9) & m.box(*area)
    ys, xs = np.nonzero(ok)
    for i in m.rng.permutation(len(xs)):
        x, y = xs[i] + 0.5, ys[i] + 0.5
        if len(got) < n and all(np.hypot(x - a, y - b) > apart for _, a, b in m.nodes_) and m.node(id, x, y, quiet=True): got.append((x, y))
    if len(got) < n: m.warn(f"room for {len(got)} of {n} {id} in {area}")


SEEN = m.reached()[1].reshape(m.h, 2, m.w, 2).any((1, 3))


def prune():
    """Takes away what stands where nobody gets."""
    seen = m.reached()[1]
    for n in list(m.nodes_):
        i, j = int(n[1] * 2), int(n[2] * 2)
        if not seen[max(j - 4, 0):j + 5, max(i - 4, 0):i + 5].any():
            m.nodes_.remove(n); m.walls[:] = [w for w in m.walls if not (w[0] - 0.1 <= n[1] <= w[2] + 0.1 and w[1] - 0.1 <= n[2] <= w[3] + 0.1 and w[2] - w[0] < 12)]; m.warn(f"{n[0]} at {n[1]}, {n[2]} was out of reach")


for what, n, area in NODES: gather(what, n, area)

# ---- foot of the ridges and litter

foot = floor * np.clip((way + 3.2) / 1.6, 0, 1) * np.clip(m.noise(9) + 0.45, 0, 1)
m.scatter(["cinder_sofa", "cinder_tvs", "suitcases"], n=6, mask=foot, gap=0.5, apart=20, same=45)
m.scatter(JUNK, per100=9, mask=foot, gap=0.5, apart=1.6, same=7)
m.scatter(["car_burnt_1", "car_wreck_1", "car_wreck_4", "van_wreck", "cinder_skip", "appliances_2", "appliances_3", "tire_mound_1"], n=16, mask=foot > 0.3, gap=1.6, apart=13, same=30)
m.scatter(LITTER, per100=5, mask=floor * np.clip(m.noise(8) + 0.5 + 0.25 * (way > -3), 0, 1), on=["ash", "rubbish", "dirt", "dirt_dry", "mud", "gravel"], same=9)
rusty = [p for p in m.props if p[0].startswith(("drums_", "car_burnt_", "car_wreck_")) and p[0] != "drums_3"]
for i, (id, x, y, _) in enumerate(rusty[::3]): m.put(f"rust_stain_{i % 2 + 1}", x + 0.5, y + 0.5)
swept = floor & (pit > 12.6)  # The Sorter keeps its own floor clean.
m.scatter(["ash_drift_1", "ash_drift_2", "ash_drift_3"], per100=1.6, mask=swept, apart=4)
m.scatter(["scorch_1", "scorch_2", "scorch_3", "scorch_4"], per100=1.8, mask=swept * HEAT, apart=3)
m.scatter(["tracks_1", "tracks_2", "tracks_3", "tracks_4"], n=34, mask=np.minimum(m.near(HAUL), m.near(CONVEYOR)) < 2.6, apart=4)
m.scatter(["bones_1", "bones_3", "sticks_1", "sticks_3", "rubble_2", "rubble_5"], per100=0.8, mask=swept)

# ---- who is there

LOW, HIGH = 6, 13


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


# Nobody sees the way from Pickers' Row by the refrigerators to the impound: Marisol sends people along it.
spawn("collector", 71, 91, 14, 8, count=3, pack=(1, 2)); spawn("compactor", 70, 92, 14, 8, count=2, respawn=70); spawn("collector", 84, 95, 13, 8, count=2, respawn=40)
spawn("cinderhound", 27, 54, 10, 13, count=3, pack=(1, 3))
spawn("cinderhound", 32, 30, 34, 24, count=9, pack=(2, 4)); spawn("cinderhound", 56, 58, 13, 24, count=3, pack=(1, 2))
spawn("collector", 78, 33, 18, 7, count=2, pack=(1, 2)); spawn("lienman", 66, 24, 14, 14, count=2)
spawn("raker", 91, 44, 11, 22, count=3)
spawn("cinderhound", 84, 74, 27, 22, count=4, pack=(2, 2)); spawn("compactor", 86, 84, 24, 11, count=1, respawn=70); spawn("lienman", 90, 70, 18, 14, count=2)
spawn("lienman", 104, 20, 12, 12, count=2); spawn("raker", 113, 28, 23, 20, count=5, pack=(2, 3)); spawn("lienman", 116, 30, 18, 14, count=3)
spawn("raker", 113, 52, 10, 16, count=2)
spawn("compactor", 147, 38, 16, 12, count=2, respawn=70); spawn("raker", 146, 34, 18, 18, count=4, pack=(2, 2))
spawn("cinderhound", 147, 58, 12, 20, count=4, pack=(2, 2))
spawn("raker", 114, 84, 30, 11, count=6, pack=(1, 3)); spawn("compactor", 122, 85, 24, 9, count=2, respawn=70)
spawn("lienman", 22, 106, 12, 14, count=2); spawn("collector", 25, 126, 16, 17, count=6, pack=(2, 3)); spawn("lienman", 27, 128, 13, 13, count=3)
spawn("collector", 20, 106, 12, 14, count=2)
spawn("raker", 120, 156, 12, 6, count=3, pack=(1, 2))
spawn("cinderhound", 102, 95, 10, 8, count=2, pack=(2, 2))
spawn("raker", 133, 98, 10, 16, count=4); spawn("compactor", 134, 100, 9, 12, count=1, respawn=70)
spawn("compactor", 106, 157, 12, 8, count=1, respawn=70); spawn("cinderhound", 105, 153, 16, 13, count=4, pack=(2, 2))



def seeps(n, apart=11):
    """Acid pools at the foot of the ridges, each where the dark is deepest."""
    X, Y = m._xy(); away = np.full(X.shape, 99.0)
    for id, x, y, mir in m.props:
        for l in m.props_known.get(id, {}).get("lamps", []): a, b = l["at"][:2][::-1] if mir else l["at"][:2]; away = np.minimum(away, np.hypot(X - x - a, Y - y - b))
    for l in m.lamps: away = np.minimum(away, np.hypot(X - l["at"][0], Y - l["at"][1]))
    foot = (way < -1.4) & (way > -5) & np.isfinite(FAR) & (pit > 19)
    for i in range(n):
        j, k = np.unravel_index(np.argmax(np.where(foot, away, 0)), away.shape); x, y = k + 0.5, j + 0.5
        if away[j, k] < apart: break
        m.put(f"puddle_{i % 5 + 1}", x, y); m.lamp(x, y, 0.4, "#b8e63a", 7, 0.9, "pulse"); away = np.minimum(away, np.hypot(X - x, Y - y))


prune(); seeps(14)
put("fulfilment_shelf_3", 131.6, 126.2); m.lamp(131.2, 126.5, 1.5, "#6dff8a", 4.5, 0.9, "steady"); m.place("sorter_shelf", "", 130, 126.8, 4, 3)
m.sky(ambient="#34506e", key="#80602e", fog="#2c211a", haze=0.5, ash=0.75, dust=0.25, wind=[1.4, -0.5], wet=0.0, grade=["#08121f", "#6c6c6c", "#ffd09a"], saturation=1.15)
m.done()

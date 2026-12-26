"""Saint Relay: three terraces on a ridge, round a dish that still listens."""
import math

import numpy as np
from kit import Map

m = Map("relay", "snow_ash", seed=9)
R = m.rng
X, Y = m._xy()

# ---- the ridge and its ways

RIDGE = [(0, 40), (9, 38), (11, 26), (9, 15), (18, 6), (34, 5), (46, 9), (56, 14), (62, 7), (74, 3), (87, 6), (92, 15), (88, 26), (83, 33), (87, 40), (96, 41), (96, 56), (88, 57), (90, 68), (83, 78), (72, 83), (62, 90), (44, 92), (28, 88), (16, 82), (7, 72), (10, 60), (0, 56)]
rim = m.near(RIDGE, True); inside = m.inside(RIDGE) & (rim > 1.2 * (m.noise(5) + 0.5))
STREET = [(0, 48), (24, 48), (40, 50), (56, 50), (74, 48), (96, 48)]
WAYS = [[(34, 49), (34, 38), (32, 33)], [(65, 50), (65.5, 32), (72, 21), (82, 17)], [(32, 50), (32, 62), (29, 74)], [(56, 51), (56, 64), (54, 72), (52, 77)], [(74, 49), (74, 62), (77, 69)], [(29, 74), (53, 75), (68, 74), (77, 69)], [(29, 73), (15, 69.6)]]
m.paint("concrete", (Y < 40.6) & (X > 14) & (X < 62) & (rim > 5)); m.paint("snow_ash", (Y < 40) & (m.noise(16) > 0.55) & (m.near([(24, 22), (33, 34)]) > 9))
m.paint("rock_ridge", rim < 4 + 1.5 * m.noise(12))
for w in WAYS: m.paint("stone_paving", m.near(w) < 1.9 + 0.3 * m.noise(12)); m.free(w, 3)
m.paint("stone_paving", m.near(STREET) < 3.5 + 0.5 * m.noise(12))
m.free(STREET, 5)
for x, y, r in [(33, 34, 7), (47, 53.5, 8.5), (82, 17, 7), (49, 81, 7), (71, 44.5, 6), (42, 71, 5)]: m.disc("stone_paving", x, y, r, rough=0.08)
trod = np.minimum.reduce([m.near(w) for w in WAYS] + [m.near(STREET) - 0.5])
m.paint("snow_ash", (trod > 0.9 + 0.5 * m.noise(6)) & (m.noise(5) > 0.05) & (m.near([(47, 55.5)]) > 5), on=["stone_paving"])  # snow lies where nobody walks
m.paint("void", ~inside)

# ---- walls: the gates, then the edges of the terraces

for x in (17, 80):
    m.put("relay_gate", x, 48); m.row(["wall_stone_2"], (x, 38), (x, 44)); m.row(["wall_stone_2"], (x, 52), (x, 62) if x < 50 else (x, 60)); m.put("wall_stone_3", x, 37.4); m.put("wall_stone_3", x, 52.4 if x > 50 else 61, quiet=True)
m.row(["wall_stone_1"], (18, 41.4), (31.6, 41.4)); m.row(["wall_stone_1"], (37, 41.4), (43, 41.4)); m.row(["wall_stone_1", "wall_stone_5"], (52.4, 41.4), (62.6, 41.4)); m.put("wall_stone_3", 31.4, 41.4, quiet=True); m.put("stair_stone_1", 29, 38.6)
m.row(["wall_stone_1", "wall_stone_1", "wall_stone_5"], (18, 61.4), (29.6, 61.4)); m.row(["wall_stone_1", "wall_stone_1", "wall_stone_5"], (34.6, 61.4), (53.4, 61.4)); m.row(["wall_stone_1", "wall_stone_5"], (58.6, 61.4), (71.6, 61.4)); m.put("wall_stone_3", 53.6, 61.4, quiet=True); m.put("stair_stone_2", 60.4, 64)
for i, x in enumerate(range(19, 71, 7)): m.put(f"drift_{1 + i % 3}", x + R.uniform(-2, 2), 42.6, mirror=i % 2); m.put(f"drift_{3 - i % 3}", x + R.uniform(-2, 2), 62.8, mirror=i // 2 % 2)
m.put("drift_4", 58.6, 44.4); m.put("drift_4", 30.6, 69)

# ---- the great dish and those who sit under it

m.put("dish_great", 24, 22, force=True)
with m.at(33, 33):
    m.npc("anselm", -2, -1.6, facing=1); m.put("relay_listener", -4.6, 1.8); m.note("relay_logbook", -4.6, 1.8); m.put("relay_listener", 3.4, -4.2, mirror=1); m.put("bell_speaker", 4.6, 1.6, along="y"); m.note("relay_bell", 5.6, 1.8); m.put("bench_2", -8, 3); m.put("relay_spool", -7, -2.6)
    m.put("relay_lamp", 0.6, -4.6); m.place("great_dish", "The great dish", -6, -5, 12, 11)
m.put("generator_relay", 15.5, 31.5); m.put("halfway_drums", 15.6, 34.4); m.put("relay_spool", 18, 33.6); m.put("relay_crates", 36.6, 23.2, mirror=1); m.put("antenna_2", 54, 18.6); m.put("antenna_4", 33.6, 11); m.put("relay_house_4", 43, 25)
m.put("cable_rags_1", 41, 31.4); m.put("dish_1", 55, 23.4)
m.put("relay_house_1", 43, 14.2); m.note("relay_door", 43.4, 17.3); m.put("drift_2", 47.8, 18.2); m.keep(41, 17.4, 46, 19.6)
def feed(*points):
    """Cable on the ground, along x and y, with a coil at each corner."""
    for (x, y), (u, v) in zip(points, points[1:]):
        n = max(round(math.hypot(u - x, v - y) / 4.6), 1)
        for i in range(n): k = (i + 0.5) / n; m.put("cable_1" if abs(u - x) > abs(v - y) else "cable_2", x + (u - x) * k + R.uniform(-0.15, 0.15), y + (v - y) * k + R.uniform(-0.15, 0.15), mirror=0)
        if (u, v) != points[-1]: m.put("cable_3", u, v)
feed((18, 30.4), (24.4, 30.4), (24.4, 26)); feed((24.4, 30.4), (52.6, 30.4)); feed((61.4, 29), (64, 29), (64, 14), (67, 14))  # everything hangs on one generator
feed((13.4, 34), (13.4, 62.6)); feed((58.4, 35), (58.4, 62.4), (80, 62.4)); m.put("cable_4", 26, 29); m.put("cable_4", 59.6, 35.6)

# ---- the street: the Assay, the hearth, the fine bench

m.put("relay_house_1", 47.6, 36.4)
with m.at(47.6, 44):
    m.put("exchange_counter", 0, 0); m.npc("oksana", 3, 0.9, facing=1); m.place("exchange", "The Assay", -4, -1.5, 8, 5); m.put("relay_crates", -3.6, -1); m.put("crates_4", 3.6, -1)
with m.at(47, 55.5):
    m.put("hearth_oil", 0, 0); m.put("bench_1", -2.8, 0, along="y"); m.put("bench_1", 0, 2.6, along="x"); m.put("bench_2", 2.9, 0.6, along="y"); m.station("stove", -5.4, 0.6, along="y"); m.put("halfway_table", -2.4, 4.4); m.put("crates_2", -5.6, 3.4); m.put("notice_board", 5.4, 1.6, along="y"); m.note("relay_snow", 5.4, 1.6); m.note("relay_receipt_oil", -0.95, -0.75); m.put("barrel_fire", 5.6, -1.6)
    m.place("hearth", "The hearth", -6, -4, 12, 9)
m.put("stash_lockers", 38.8, 45, along="x"); m.lamp(38.8, 45.8, 2, "#ffb066", 4, 0.5); m.place("lockers", "The lockers", 36, 44, 6, 4)
m.put("relay_house_3", 73.4, 37.4)
with m.at(71.6, 43):
    m.station("bench_fine", -2, 0, along="x"); m.station("workbench", 2.6, 0, along="x"); m.npc("fenn", -1.6, 1.4, facing=2); m.put("relay_spool", 5.2, -0.4); m.put("relay_crates", -2.4, -1.8); m.place("fine_bench", "The fine bench", -5, -1, 10, 5)
m.put("tarp_market_1", 60.4, 54.4); m.put("tarp_market_3", 64.6, 54.4); m.put("barrel_fire", 67.8, 57); m.put("bench_1", 62.4, 59, along="x"); m.put("bench_2", 59, 58.2, along="y"); m.put("relay_crates", 68.2, 54.4); m.put("barrels_blue_3", 70.4, 58.4); m.place("stalls", "", 59.6, 56.2, 8, 2.4); m.npc("sr_settler_7", 62.5, 56.4, facing=1); m.put("cooking_stove", 65.6, 57.4, quiet=True); m.put("relay_lamp", 59.4, 56.2, quiet=True)  # one small market round a fire
for id, x, y in [("log_4", 35.4, 54), ("log_4", 35.6, 55.8), ("stump_1", 37.2, 54.6), ("crates_5", 41.4, 46.6), ("log_4", 77.4, 56.4), ("log_4", 77.2, 54.4), ("halfway_drums", 25.6, 52.4), ("log_4", 62, 43.6), ("drums_1", 71.4, 53.2)]: m.put(id, x, y)  # what a village in the snow lives on
m.put("relay_sledge", 53, 46)
for x, y, i in [(30, 48.6, 1), (49, 50.4, 3), (64, 49, 2), (32.4, 56, 2), (65.4, 40, 4)]: m.put(f"tracks_{i}", x, y, mirror=0)
m.put("relay_lamp", 23, 44); m.put("relay_lamp", 60.6, 45.6); m.put("relay_lamp", 84.6, 42); m.put("cable_rags_2", 28, 48, force=True); m.put("cable_rags_2", 76, 48, force=True); m.put("cable_rags_4", 37, 56.6)

# ---- the lower terrace: beds, laundry, prayers

m.put("relay_house_1", 41, 66)
with m.at(42, 71):
    m.npc("yusra", 0.4, 0.4, facing=1); m.put("clinic_bed_1", -3.2, 0.4); m.put("clinic_bed_3", -6.2, 0.4); m.lamp(-1.2, -1.2, 2.4, "#cfe6ff", 6.5, 1.0); m.put("bench_1", 3.6, 0.2, along="x"); m.put("crates_2", 5.4, -0.8); m.place("infirmary", "The infirmary", -4, -1, 9, 5)
m.put("relay_house_2", 23, 65.6); m.put("relay_house_4", 66.6, 66.6); m.put("relay_house_3", 21.6, 79, along="y"); m.put("halfway_laundry", 26.6, 82.4); m.put("bedrolls_1", 61, 70.4); m.put("water_tank", 48, 65); m.put("relay_lamp", 33.6, 77.6); m.put("dish_1", 67.4, 79); m.put("relay_spool", 65, 78.4); m.put("relay_crates", 64.6, 80.4); m.put("barrel_fire", 62, 81.6); m.put("bench_1", 63.6, 83, along="x"); m.put("nets_3", 35, 82, along="x")
with m.at(49, 82.4):
    m.put("shrine_of_radios", -1.8, -3); m.note("relay_radios", -1.7, -1.3); m.npc("marguerite", 1.4, 0.2, facing=2); m.put("cable_rags_1", -0.4, 3.4); m.put("cable_rags_2", -6.4, 0); m.put("cable_rags_2", 6.6, 0); m.note("relay_rag", 6.6, 4); m.put("cable_rags_4", -3.6, -3.4); m.put("candles_led_1", -2.4, -1); m.put("candles_led_3", -0.2, -0.8); m.put("bench_1", -2.6, 1.6, along="x")
    m.place("rag_lines", "The rag lines", -3, -1.8, 6, 5)

# ---- the small dishes, the beacon, the look-out

m.put("dish_2", 12.6, 65); m.place("dish_salt", "", 11, 67, 5, 4)
m.put("dish_3", 69, 11.6); m.place("dish_ridge", "", 67, 14.6, 5, 4); m.put("dish_2", 82.4, 65.4); m.place("dish_glass", "", 79.6, 67.4, 5, 4)
with m.at(82, 17):
    m.put("beacon", -1, -9); m.put("bell_speaker", 3.6, -4, along="x"); m.put("relay_listener", -3.6, -3.4); m.put("bench_1", 1.4, 3.4, along="x"); m.put("wall_stone_5", 6.4, 0, along="y"); m.put("wall_stone_5", 6.4, -4.2, along="y"); m.put("cable_rags_3", -4.4, -6)
    m.place("lookout", "Best heard from here", -5, -5, 10, 10)
m.put("antenna_3", 60, 21); m.put("radome", 57, 31); m.put("antenna_2", 12, 74); m.put("antenna_4", 76, 77); m.put("antenna_1", 72, 27); m.put("dish_1", 70, 31)
for q in m.places: m.keep(q["area"][0], q["area"][1], q["area"][0] + q["area"][2], q["area"][1] + q["area"][3])

# ---- glass has begun at the east gate, salt at the west one

for id, x, y in [("glass_cluster_5", 86, 41.5), ("glass_cluster_1", 90, 40.6), ("glass_cluster_5", 91, 55), ("glass_cluster_8", 87.6, 55.4), ("glass_cluster_6", 84.6, 56), ("glass_grass_4", 88, 43), ("glass_grass_1", 86.4, 53.4), ("glass_root_1", 93, 43)]: m.put(id, x, y, quiet=True)
for id, x, y in [("salt_crystal_2", 7, 41.6), ("salt_crystal_4", 10, 54), ("salt_crystal_1", 5, 54.6), ("road_sign_1", 12, 42.6)]: m.put(id, x, y, quiet=True)

m.put("bench_1", 9.4, 41.5, along="y"); m.note("relay_bench", 9.4, 41.5)

# ---- the brink, and what the wind left

brink = inside & (rim < 5)
m.scatter(["boulder_1", "boulder_2", "boulder_3", "boulder_4", "rock_8", "rock_7"], n=64, mask=inside & (rim < 2.8), gap=0.1)
m.scatter(["rock_4", "rock_5", "rock_6", "rock_1", "rock_2", "rock_3"], n=60, mask=brink, gap=0.2)
m.scatter(["drift_1", "drift_2", "drift_3"], n=26, mask=inside & (m.near(STREET) > 3.4), gap=0.6, apart=5, same=9)
m.scatter(["ash_drift_1", "ash_drift_2", "ash_drift_3", "frost_1", "frost_2"], n=60, mask=inside, off=["snow_ash"])
m.scatter(["relay_crates", "crates_1", "crates_5", "relay_spool"], n=8, mask=inside & (rim > 6), gap=1.2, apart=9)
m.scatter(["pebbles_1", "pebbles_2", "pebbles_3", "litter_1", "litter_4", "litter_7", "litter_9", "paper_2"], n=40, mask=inside)

for i, x, y, f in [(1, 33.6, 43.4, 6), (2, 45, 58.4, 0), (3, 37.8, 31.6, 5), (4, 19.4, 52.4, 4), (5, 44.6, 70.2, 2), (6, 74.6, 20.4, 7)]: m.npc(f"sr_settler_{i}", x, y, facing=f)
for x, y in [(35, 42.2), (76, 19.4)]: m.put("relay_lamp", x, y, force=True)  # Paul sweeps by one, Noor fills the other
m.start = [24.0, 48.0]
m.sky(ambient="#3a3162", key="#8a989a", fog="#3a3750", haze=0.42, ash=0.35, wind=[1.6, 0.9], grade=["#0d0a1e", "#6a6878", "#ffdcb8"], saturation=1.12)
m.music, m.ambience = "relay", ["relay_a", "relay_b"]
m.done()

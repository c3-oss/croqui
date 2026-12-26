"""Halfway: a town under a stacked interchange. Two decks cross over it, and the town crowds on their near side."""
import numpy as np
from kit import Map

m = Map("halfway", "dirt", seed=41)
A, B = 34, 30                                   # middle of the deck along x (its y) and of the deck along y (its x)

# ---- ground: dry and trodden inside, mud and dark outside
town = m.inside([(9, 41), (9, 86), (86, 86), (87, 40), (81, 38), (81, 9), (39, 9), (39, 38)])
m.blobs("gravel", 0.25, 9); m.blobs("mud", 0.2, 6)
m.paint("concrete", town); m.blobs("dirt", 0.22, 5, on=["concrete"], area=(9, 9, 87, 87)); m.paint("dirt", m.box(39, 9, 81, 23) & (m.noise(6) > -0.3)); m.paint("mud", m.box(39, 9, 81, 23) & (m.noise(4) > 0.6))
m.paint("concrete_wet", m.box(0, A - 5, 120, A + 4.5) & (m.noise(6) > -0.7)); m.paint("concrete_wet", m.box(B - 5, 0, B + 4.5, 120) & (m.noise(6) > -0.7))
m.road([(33, 60), (120, 60)], 6, edge="concrete", edge_width=1, broken=0.3, line="lane_yellow", gaps=0.62, free=0.45)
m.road([(60, 62), (60, 120)], 6, edge="concrete_wet", edge_width=1, broken=0.35, line="lane_yellow", gaps=0.45, free=0.45)
m.rect("tiles_street", 62, 38, 85, 56); m.blobs("concrete", 0.2, 4, on=["tiles_street"], area=(62, 38, 85, 56)); m.rect("tiles_street", 41, 50, 57, 57)
m.rect("steel_grate", 42, 43, 52, 49); m.rect("planks", 43, 65, 56, 74); m.rect("planks", 12, 44, 15, 82); m.paint("soot", m.near([(37, 70), (39, 77)]) < 3 + 1.2 * m.noise(4)); m.rect("tiles_street", 66, 70, 78, 75)
m.paint("water", m.box(46, 97, 74, 120) & (m.near([(60, 88), (60, 110)]) * 0.12 + m.noise(6) * 0.6 > 0.42)); m.paint("concrete_wet", m.box(53, 86, 67, 118) & (m.noise(4) > -0.2), on=["dirt", "mud", "gravel", "asphalt"]); m.slow("water")

# ---- ways that stay free
m.free([(34, 60), (22, 60), (14, 60)], 4); m.free([(14, 45), (14, 82), (38, 82)], 2.8); m.free([(38, 80.4), (57, 80.4)], 2.8)
m.free([(59, 58), (59, 20)], 3.4); m.free([(46, 18), (76, 18)], 2.8); m.free([(47, 52), (59, 57)], 4.5); m.free([(47, 52), (40, 58)], 3)
m.free([(64.4, 42.9), (84, 42.9)], 2.6); m.free([(64.6, 48.9), (84, 48.9)], 2.4); m.free([(84, 41), (84, 60)], 2.4); m.free([(63.4, 54.4), (84, 54.4)], 1.6)
m.free([(42.4, 60), (42.4, 80)], 2.8); m.free([(63.6, 64), (63.6, 82)], 2.6); m.free([(63.6, 73), (84, 73)], 2.8); m.free([(83, 73), (83, 60)], 2.6)

# ---- the decks and what holds them
def deck(m, at, along, kinds):
    """Slabs of 12 m over two pillars each. Where a slab fell, stumps stand."""
    for i, (k, u) in enumerate(zip(kinds, at)):
        with m.at(u, along):
            if k: m.put(k, 0, 0, force=True)
            words = 1 if m.frames[-1][2] else 2  # the market banner reads one way only
            for j, x in enumerate((-4, 4)): m.put(f"deck_pillar_{(i + j) % words + 1}" if k else "deck_pillar_3", x, 0, quiet=True)
E, H = [f"deck_edge_{i}" for i in (1, 2, 3)], "halfway_deck"
deck(m, range(6, 121, 12), A, [E[0], None, H, E[1], H, E[2], E[0], H, None, E[1]])
with m.at(0, 0, flip=True): deck(m, range(8, 121, 12), B, [H, E[2], H, E[0], E[1], H, E[2], None, H, E[0]])

# ---- the generator, heart of the hold
m.put("generator_hall", 47, 46); m.npc("ines", 48.4, 50.2, 1); m.place("generator", "The generator", 46, 45.5, 5.2, 3.6); m.start = [55.4, 56.6]; m.put("lamp_string_3", 61.4, 56.3); m.put("lamp_string_2", 59.1, 61.5, 1, force=True); m.lamp(50.6, 47.9, 2.7, "#ffe0b0", 7, 1.1); m.put("crates_1", 46.4, 51.4, force=True)
m.put("halfway_drums", 41.8, 46); m.put("generator_small", 51.6, 46.4); m.put("halfway_cups", 52.7, 48.7); m.put("street_lamp_1", 42.2, 50.4); m.put("bench_1", 41.4, 52.6)
m.put("cable_2", 44, 52, force=True); m.put("cable_1", 50, 53.4, force=True); m.put("oil_2", 46, 51, force=True); m.npc("hw_settler_13", 44.4, 50.3, 1)
for i, y in enumerate((44.6, 51.4)): m.put(f"container_home_{(4, 1)[i]}", 37.4, y, 1)
m.put("container_home_2", 47, 40.6); m.put("container_home_3", 54.2, 42.4); m.put("notice_board", 53.8, 46.2); m.put("halfway_antennas", 40.4, 41.2); m.put("lamp_string_1", 38.9, 56.8, force=True)

# ---- the market: three lanes of stalls between the deck and the street
S = lambda *k: [f"stall_{i}" for i in k]
for k, x in zip(S(5, 2, 4, 1, 3), (66, 69.6, 73.2, 76.8, 80.4)): m.put(k, x, 40.2)
for k, x in zip(S(3, 6, 2, 5), (69.8, 73.4, 77, 80.6)): m.put(k, x, 46.2)
for k, x in zip(S(1, 4, 6), (71.6, 75.2, 78.8)): m.put(k, x, 52.2)
for y in (43.4, 46.1): m.put("stash_lockers", 62.6, y - 0.6, along="y")
m.npc("petra", 64, 42.6, 0); m.place("lockers", "The lockers", 62.1, 40.1, 5, 6.6); m.put("exchange_counter", 65.8, 51.6); m.npc("odile", 64.4, 53.6, 2); m.place("exchange", "The Assay", 63, 52.4, 6, 3.6); m.note("halfway_name", 67.4, 53); m.note("halfway_locker", 62.9, 45.4)
m.npc("dov", 70.4, 53.8, 2); m.npc("hw_settler_6", 75.6, 47.8, 2); m.npc("hw_settler_7", 71.8, 41.8, 2); m.npc("hw_settler_5", 74.2, 42.6, 6); m.npc("hw_settler_8", 83.6, 41.4, 3); m.place("market", "The market", 68.6, 41, 13.4, 15)
for x, y in ((68, 43.2), (75, 43.2), (81, 43.2), (70, 49.2), (77, 49.2)): m.put("lamp_string_1", x, y, force=True)
for x, y in ((64.6, 47.6), (79, 43.2)): m.put("halfway_tarp_2", x, y, force=True)
m.put("halfway_cart", 81.6, 51.2, 1); m.put("crates_2", 83, 39.6)
m.put("barrel_fire", 81.4, 56); m.npc("hw_settler_3", 80.4, 56.6, 7); m.npc("hw_settler_4", 82.6, 56.4, 4); m.put("lamp_string_3", 68.6, 56.5); m.npc("wick", 69.6, 57, 1); m.place("lamp_market", "", 67, 55, 4, 3.4)

# ---- the kitchen, across the street from the generator
m.station("stove", 50.4, 65.2); m.npc("nkechi", 50.4, 66.7, 1); m.put("halfway_food_roof", 50, 66.6, force=True); m.place("kitchen", "The kitchen", 44, 64.6, 11.6, 8.6); m.put("crates_4", 48.5, 64.9); m.put("bucket_1", 53, 65.4); m.put("bucket_2", 44.6, 71.4); m.put("bucket_1", 45.2, 68.2, 1); m.put("notice_board", 45.2, 65); m.note("halfway_glove", 44.6, 65.3); m.note("halfway_shoes", 54.6, 53.6); m.note("halfway_work", 53.2, 46.5); m.note("halfway_new", 54.4, 46.5); m.note("halfway_requests", 56.2, 14.3); m.note("halfway_phone", 56, 65.15); m.note("halfway_cups", 53.4, 49.2); m.note("halfway_singing", 45.8, 65.3); m.put("halfway_drums", 54.1, 65); m.put("rust_stain_1", 53.8, 65.8, force=True)
for x, y in ((47, 69.6), (51.4, 70.2)): m.put("halfway_table", x, y); m.put("bench_1", x, y + 1.15); m.put("bench_1", x, y - 1.1)
m.npc("hw_settler_1", 51.8, 67.4, 5); m.npc("nineteen", 53.8, 68, 5); m.npc("hw_settler_2", 49.2, 71.6, 7); m.put("barrel_fire", 54.6, 71); m.put("lamp_string_1", 49, 73, force=True)

m.put("phone_booth", 56, 64.6); m.put("barrel_fire", 53.2, 58.4); m.put("speaker_pole", 57.2, 48.6); m.put("halfway_shoes", 54.6, 53.2, force=True); m.put("street_lamp_3", 111, 66)

# ---- fuel under a tarp, at the end of the street
m.put("halfway_drums", 37.2, 63.8, 1); m.put("halfway_drums", 37.2, 66, 1); m.put("halfway_fuel_roof", 37.4, 64.8, 1, force=True); m.put("oil_1", 39.6, 64, force=True); m.put("rust_stain_1", 38, 66.4, force=True); m.place("fuel_drums", "", 36.4, 62.2, 4.6, 4.8)

# ---- Bram's, against the deck along y
m.station("furnace", 36.8, 69.6, 1); m.station("anvil", 39.6, 71.6, along="y"); m.station("workbench", 36.4, 73.6, 1); m.note("halfway_chalk", 38, 78); m.npc("bram", 38.2, 71, 0); m.stop(34.2, 67, 37.8, 70.9, bare=True); m.place("forge", "Bram's", 35, 68.4, 6.4, 7.4)
m.put("deck_pillar_3", 36, 77.6, 1); m.put("chalk_1", 37.8, 77.6, force=True); m.place("pillar_four", "Pillar Four", 36, 76, 4, 3.4); m.put("scorch_1", 38, 70, force=True); m.put("crates_3", 39.4, 75, 1); m.put("tires_2", 34, 80)

# ---- homes below the kitchen: an alley with washing over it
m.put("container_home_1", 48, 77.2); m.put("container_home_4", 54.2, 77); m.put("halfway_laundry", 44.6, 75.4, quiet=True); m.put("halfway_planters_2", 44.8, 83.4); m.put("bench_2", 48.6, 83.2); m.put("barrel_fire", 51, 83.4); m.put("halfway_table", 53.6, 83.2); m.put("halfway_pump", 41, 84); m.put("lamp_string_1", 51, 80.6, force=True)
for x in (36.4, 38.6): m.put("halfway_drums", x, 84.6)

# ---- the clinic: its back to the street, its yard to itself
m.put("clinic_tent", 71, 67.6); m.npc("pell", 71.6, 70.7, 1); m.place("clinic", "The clinic", 66, 69.6, 10, 6); m.put("bench_2", 67.2, 70.8); m.put("candles_led_1", 69.5, 73, force=True); m.npc("hw_settler_12", 68.6, 72.2, 0); m.put("generator_small", 74.8, 66)
m.put("crates_2", 69, 64.2); m.place("clinic_fridge", "", 64.4, 67.2, 4, 4)
if "clinic_fridge" in m.props_known: m.put("clinic_fridge", 65.2, 67.2)
m.put("container_home_5", 78.2, 69.4); m.put("halfway_laundry", 77, 75.6); m.put("halfway_cart", 77.4, 64.6); m.put("trash_bags_1", 78.8, 66.6); m.put("shopping_cart", 75.6, 64.4)

# ---- water and the garden
m.put("water_tank", 81.6, 78); m.put("water_tank", 84, 81.4); m.put("halfway_pump", 79.4, 79.6); m.put("puddle_2", 79.6, 81, force=True); m.put("rust_stain_2", 81.8, 79.1, force=True); m.put("rust_stain_1", 84.4, 82.7, force=True); m.rect("dirt", 66, 77, 78, 84)
for x, y, k, id in ((67.6, 78.6, 0, ""), (67.6, 81.4, 0, ""), (72.4, 79.6, 1, "_2")): m.put("halfway_planters" + id, x, y, k)
m.put("bathtub", 70.4, 83); m.put("barrels_blue_1", 75.6, 78.6);
m.put("bench_1", 70.2, 76.8); m.place("garden", "The garden", 66, 76.6, 12, 7.4)

# ---- the stacks: homes behind the deck, the way in is under it
for y, k in ((44.8, 1), (51.4, 2), (58, 4), (67.4, 5), (74.2, 2)): m.put(f"container_home_{k}", 10.4, y, 1)
m.put("stair_scaffold", 10.6, 62.7); m.note("halfway_stairs", 12.1, 63); m.put("halfway_laundry", 17, 48.6, 1); m.put("halfway_laundry", 17.2, 69.6, 1); m.npc("hw_settler_11", 15, 67.4, 1); m.put("barrel_fire", 17, 56); m.put("bench_1", 17.6, 53.8, along="y"); m.put("halfway_planters_2", 17.4, 64.6, 1); m.put("halfway_table", 17.2, 74.4, 1); m.put("crates_4", 17.4, 77)
for y in (47.4, 55, 65.6, 72.4): m.put("lamp_string_1", 14, y, force=True)
m.put("bedrolls_2", 13.6, 42.8, force=True); m.put("halfway_antennas", 17, 43); m.place("homes", "The stacks", 11, 42, 8, 40)
m.stop(20.4, 41, 26, 57); m.stop(20.4, 63, 26, 79.6)

# ---- back lots: the night radio, and past the last trailer a corner with no lamp
m.put("radio_shack", 48, 13); m.npc("teo", 47.4, 16, 1); m.place("radio_shack", "The night radio", 43, 14.4, 12, 8.4); m.put("halfway_antennas", 44, 12.2); m.put("halfway_antennas", 52.4, 11.6); m.put("satellite_dish", 52.6, 14.4); m.put("generator_small", 51.2, 12.6)
m.put("bench_1", 44.6, 21); m.put("bench_1", 49.6, 21.2); m.put("barrel_fire", 47, 21); m.put("container_home_6", 42.2, 17.4, 1, quiet=True); m.put("notice_board", 55.4, 14)
m.put("cinder_spool", 53.4, 18, force=True); m.put("cinder_spool", 54.8, 19.8, 1, force=True); m.put("counter_stools", 51.6, 20); m.put("cable_1", 51.6, 16.8, force=True); m.put("cable_4", 54, 17, force=True); m.put("crates_2", 56.4, 17.4, force=True); m.put("bucket_2", 50.6, 20.6)
m.put("crates_5", 63, 14); m.put("trailer", 69.6, 13.4, along="x"); m.put("crates_3", 62.2, 21.6); m.put("tires_1", 65.4, 21); m.put("trash_bags_2", 68.6, 21.4); m.put("car_wreck_1", 74, 21, along="x")
m.put("cable_3", 77, 14, force=True); m.put("cable_4", 74, 15.6, force=True); m.put("crates_1", 76.4, 11.6); m.place("cable_cut", "", 75.2, 12, 5, 4.4); m.npc("hw_settler_14", 79, 14, 2)
m.stop(39, 23.4, 56.6, 38); m.stop(61.4, 23.4, 88, 38)

# ---- the hold's wall. The far sides may be tall, the near ones are low
turned = "gate_halfway_y" in m.props_known
m.put("ramp_wall_1", 43, 8.6); m.put("ramp_wall_2", 51, 8.6); m.row(["barricade_2"], (55.2, 8.8), (58.8, 8.8)); m.put("trailer", 64, 8.6, along="x"); m.row(["barricade_1"], (69.2, 8.8), (72.6, 8.8)); m.put("truck_wreck", 76.8, 8.6, along="x"); m.row(["barricade_3", "barricade_1"], (40.2, 10), (40.2, 24)); m.row(["barricade_1", "barricade_3"], (81, 11), (81, 24))
m.put("ramp_wall_1", 6.6, 43, along="y"); m.put("ramp_wall_2", 6.6, 51, along="y"); m.put("truck_wreck", 6.6, 59, along="y"); m.put("van_wreck", 6.6, 65.7, along="y"); m.row(["barricade_1", "barricade_3"], (7.4, 68.2), (7.4, 84)); m.row(["jersey_barrier_1", "jersey_barrier_3"], (9.4, 39), (26, 39), gap=0.5); m.row(["barricade_1", "barricade_4", "barricade_2"], (9, 84.6), (34, 84.6))
m.row(["barricade_1", "barricade_4", "barricade_3"], (87, 38.6), (87, 48.8)); m.row(["barricade_3", "barricade_4", "barricade_1"], (87, 71.2 - 2 * turned), (87, 86)); m.row(["barricade_1", "barricade_2", "barricade_3", "barricade_4"], (34, 87), (56, 87)); m.row(["barricade_4", "barricade_2", "barricade_1"], (64.4, 87), (87, 87))
m.put("gate_halfway_y" if turned else "gate_halfway", 88, 60, int(not turned)); m.npc("joss", 84, 59.8, 7); m.keep(82.5, 58, 87.5, 63.5); m.npc("hw_settler_9", 85.6, 57.4, 1); m.place("east_gate", "", 80, 56.4, 6.6, 7.4); m.put("lamp_gate", 80.9, 64.9, 1); m.place("lamp_gate", "", 80.4, 63.2, 3.6, 3.6)
m.put("jersey_barrier_1", 55.6, 89, along="x"); m.put("jersey_barrier_2", 64.6, 91.6, along="x"); m.npc("hw_settler_10", 58, 85.6, 1); m.put("lamp_ramp", 64.6, 84.8); m.put("bedrolls_2", 62.4, 82.4); m.place("lamp_ramp", "", 62.6, 84, 4, 3.8); m.place("south_ramp", "", 56, 82, 8, 6.4); m.put("barrel_fire", 56.2, 85.4)

# ---- the road to the Verge, and the ramp into the water
m.put("sign_exit41", 97, 54.4); m.put("jersey_barrier_1", 92, 55.6, along="y"); m.put("jersey_barrier_3", 92.4, 65, along="y"); m.put("jersey_barrier_2", 102.6, 55, along="x"); m.put("cones", 94, 63.4, quiet=True); m.put("bus_wreck", 102, 50.6, along="x"); m.put("car_wreck_3", 97.6, 68.4, along="y"); m.put("car_burnt_1", 106.6, 67, along="x"); m.put("street_lamp_2", 106.4, 54.4); m.put("suitcases", 101.6, 64.6)
m.put("ramp_wall_1", 53, 97, along="y"); m.put("ramp_wall_2", 53, 105, along="y"); m.row(["guardrail_2"], (54.4, 109.4), (54.4, 119), skip=0.2); m.put("ramp_wall_2", 67.4, 99, along="y"); m.row(["guardrail_2"], (66, 103.4), (66, 119), skip=0.25); m.put("car_wreck_2", 56.4, 99.6, along="y"); m.put("road_sign_2", 63.4, 101.4); m.put("puddle_1", 60, 94, force=True); m.put("puddle_4", 62, 99, force=True); m.put("lane_arrow_4", 61.6, 104, force=True); m.put("lane_arrow_2", 58.4, 91, force=True)

# ---- the dark outside
m.edge(4, gate=5.6)
for r in ((0, 0, 39, 41), (0, 41, 7, 120), (0, 88, 53.4, 120), (69.4, 88, 120, 103), (66.4, 103, 120, 120), (88.6, 71.4, 120, 88), (82, 0, 120, 24), (88.4, 24, 120, 47), (39, 0, 82, 7), (55, 0, 82, 8)): m.stop(*r, bare=True)
wrecks, trees = ["car_wreck_1", "car_wreck_4", "car_burnt_1", "van_wreck", "car_wreck_5"], ["tree_dead_1", "tree_dead_3", "tree_dead_5", "tree_dead_8"]
m.scatter(wrecks + ["truck_wreck"], n=10, area=(90, 4, 119, 118), gap=1.5, apart=9); m.scatter(wrecks[3:] + ["tires_2", "boulder_1"], n=8, area=(71, 90, 118, 118), gap=1, apart=8); m.scatter(["jersey_barrier_1", "jersey_barrier_3", "tires_2", "trash_bags_4", "boulder_2", "rock_8"], n=20, area=(4, 90, 50, 118), gap=1, apart=5)
m.scatter(trees, n=22, area=(2, 1, 118, 6)); m.scatter(trees, n=11, area=(96, 78, 118, 118), gap=1, apart=6); m.scatter(trees, n=10, area=(3, 90, 50, 118), gap=1, apart=6); m.scatter(trees, n=8, area=(88, 6, 118, 28), gap=1, apart=5)

# ---- small things
inner = m.box(9, 9, 87, 87) & town; edges = m.near([(39, 57), (39, 40), (86, 40), (86, 86), (36, 86), (36, 62)]) < 3
m.scatter(["crates_1", "crates_2", "crates_4", "trash_bags_1", "trash_bags_4", "tires_1", "halfway_drums"], n=26, mask=(edges & inner) * 0.9 + inner * 0.03, gap=0.4, apart=2.5)
m.scatter(["weeds_1", "weeds_3", "weeds_5", "grass_tuft_2", "grass_tuft_6"], per100=4, on=["dirt", "mud", "gravel"], mask=(m.noise(6) > 0.2) * 1.0)
for x, y in ((61.4, 56.3), (68.6, 56.5)):
    for a, b in ((-3.3, 1.7), (3.45, 0.45), (0, -3)): m.put("bucket_1", x + a, y + b + 0.05, force=True)
# swept to the walls and posts by those who live here, and away from where they stand
solid = m.full.reshape(m.h, m.full.shape[0] // m.h, m.w, -1).mean((1, 3)); foot = sum(np.roll(solid, d, (0, 1)) for d in ((0, 1), (1, 0), (0, -1), (-1, 0))) > 0.12
heaps = m.scatter([f"litter_{i}" for i in range(1, 7)], n=40, mask=(foot & (solid < 0.35) & town) * 1.0, apart=3, same=9); m.scatter(["paper_1", "paper_2"], n=16, mask=town * 1.0, apart=5)
for i, (x, y) in enumerate(heaps[::3]): m.put(f"litter_{1 + (i * 2 + 1) % 6}", x + 0.6, y - 0.4, i % 2, force=True)
m.scatter([f"cable_{i}" for i in (1, 2, 4)], n=14, mask=m.box(36, 38, 86, 86) * 1.0, apart=7)
m.scatter([f"puddle_{i}" for i in range(1, 6)], n=54, on=["concrete_wet", "asphalt", "asphalt_broken", "mud", "concrete"], apart=3); m.scatter([f"crack_{i}" for i in range(1, 6)], n=44, on=["concrete", "asphalt"], apart=4); m.scatter(["oil_1", "oil_3"], n=11, on=["asphalt", "concrete"], apart=6)
m.scatter(["rubble_1", "rubble_3", "rubble_5", "gravel_spill_1", "gravel_spill_3"], n=44, mask=~town * 0.8 + 0.06, apart=3); m.scatter(["drain_1", "drain_2", "manhole"], n=7, on=["asphalt"], apart=12)
clean = [(p[1], p[2], 2.2) for p in m.npcs] + [(49.6, 51.4, 4), (*m.start, 5), (61.4, 56.4, 3.4)] + [(p[1], p[2], 3.4) for p in m.props if p[0].startswith(("halfway_table", "halfway_planters"))]
def dirty(id, x, y): return id.startswith(("litter_", "cable_", "rubble_", "puddle_")) and 43 < x < 55.6 and 64 < y < 73.4 or id.startswith(("litter_", "cable_", "rubble_")) and any(np.hypot(x - a, y - b) < r for a, b, r in clean)
m.props = [p for p in m.props if not dirty(*p[:3])]

m.safe(0, 0, 120, 120)
m.sky(ambient="#2c4a78", key="#7f8f7a", fog="#22344c", haze=0.35, rain=0.55, wind=[0.5, 0.2], wet=0.85, grade=["#081224", "#6a7078", "#ffdcae"], saturation=1.12)
m.done()

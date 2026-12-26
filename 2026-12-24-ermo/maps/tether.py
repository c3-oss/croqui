"""Tether: a port that kept its ships. A broken hull shelters the market, the cargo hums behind a chain, the sea is fog."""
from kit import Map

m = Map("tether", "gravel", seed=61)
r = m.rng
N = m.noise


def some(name, *n): return [f"{name}_{i}" for i in n]


def new(id, x, y, mirror=0):
    """Puts a prop once the registry has it."""
    return id in m.props_known and m.put(id, x, y, mirror)


# ---------------------------------------------------------------- ground: yard, quay, mud and water

m.blobs("asphalt_broken", 0.45, 9); m.blobs("mud", 0.14, 7); m.blobs("dirt", 0.12, 6)
m.rect("silt", 0, 100, 128, 128)
m.poly("silt", [(0, 82), (12, 84), (24, 91), (40, 94), (46, 100), (0, 106)], rough=2)
m.poly("mud", [(0, 88), (20, 93), (38, 97), (44, 100), (0, 106)], rough=2)
m.rect("deep_water", 0, 114, 128, 128); m.poly("water", [(0, 98), (22, 97), (42, 99), (42, 128), (0, 128)], rough=2)
m.poly("deep_water", [(0, 109), (28, 106), (42, 101), (42, 128), (0, 128)], rough=1.5)
m.rect("deep_water", 42, 98, 128, 128); m.poly("deep_water", [(114, 98), (114, 90), (120, 88), (128, 88), (128, 98)], rough=1); m.rect("deep_water", 114, 93, 128, 128)
m.rect("concrete_wet", 42, 82, 114, 98); m.rect("concrete_wet", 104, 97, 112, 116)     # the quay and the mole
m.rect("steel_grate", 83, 85, 101, 86); m.rect("steel_grate", 83, 94, 101, 95)            # rails of the crane
m.rect("planks", 56, 97, 60, 121); m.rect("planks", 48, 113, 68, 117)
m.solid("water")

m.road([(0, 64), (44, 64)], 8, "asphalt", edge="gravel", broken=0.4, line="lane_white")
m.road([(64, 0), (64, 14), (73, 23), (73, 60)], 8, "asphalt", edge="gravel", broken=0.4, line="lane_white")
m.road([(70, 64), (128, 64)], 8, "asphalt", edge="gravel", broken=0.35, line="lane_white")
m.poly("concrete_wet", [(41, 36), (70, 36), (78, 44), (79, 70), (60, 74), (43, 70)], rough=0.8)  # the square
m.poly("planks", [(33, 28), (45, 28), (45, 38), (33, 38)])
m.road([(58.1, 41.4), (58.1, 60.6)], 2.6, "planks", broken=0.12, line=None, rough=0.3); m.road([(47, 51), (69.5, 51)], 2.4, "planks", broken=0.2, line=None, rough=0.3)      # boards over the wet of the square
m.road([(60, 70), (60, 84)], 7, "concrete_wet", broken=0.2, line=None); m.road([(93, 66), (93, 84)], 6, "asphalt", broken=0.5, line=None)
m.road([(21, 66), (21, 82), (30, 89), (46, 90)], 4, "dirt", broken=0, line=None, rough=1)
m.rect("concrete", 82, 14, 119, 27); m.rect("concrete", 84, 27, 119, 48)                 # Row E and the yard of the Intake
m.paint("salt_cracked", m.near([(128, 64)]) < 13 + 5 * N(5), on=["gravel", "asphalt", "asphalt_broken", "dirt", "mud"])
m.blobs("concrete_wet", 0.35, 5, on=["concrete"])

# ---------------------------------------------------------------- lanes that stay open

m.free([(6, 64), (44, 64), (72, 63), (122, 64)], 4.5); m.free([(64, 6), (64, 14), (73, 23), (73, 62)], 4.5)
m.free([(60, 63), (60, 90)], 4); m.free([(46, 90), (108, 90)], 3.6); m.free([(107.2, 90), (107.2, 112)], 2.4); m.free([(93, 64), (93, 90)], 3.6)
m.free([(58, 97), (58, 120)], 2.2); m.free([(49, 115), (67, 115)], 2.2)
m.free([(21, 64), (21, 82), (30, 89), (48, 90)], 2.6); m.free([(46, 44), (43.5, 40), (43, 33), (36, 33)], 2.2)
m.free([(73, 26), (84, 21.5), (110, 21.5), (108.8, 36), (84, 39), (73, 40)], 3.4); m.free([(46, 51), (71, 51)], 2.6); m.free([(58, 40), (58, 62)], 2.6)
m.edge(7)

# ---------------------------------------------------------------- the broken ship: the bow lies along the square, the stern across its end

m.put("hull_1", 57.5, 32); m.put("hull_2", 37.5, 49.5, mirror=1)
m.station("stove", 39, 29.5); m.put("halfway_tarp_1", 39, 31); m.put("halfway_tarp_2", 36, 35)
for x, k in ((36, 1), (40, 2)): m.put("halfway_table", x, 35.2); m.put(f"bench_{k}", x, 36.2); m.put(f"bench_{k}", x, 34.2)
m.put("water_tank", 34.8, 30); m.put("crates_3", 43.5, 29); m.put("halfway_planters_2", 33.7, 33.5, mirror=1); m.put("halfway_antennas", 46, 27)
m.put("lamp_string_1", 42.5, 36.5); m.fx("smoke", 39.6, 29.2, 4.5)
m.place("kitchen", "", 35, 30, 9, 7)

# ---------------------------------------------------------------- the hull market

m.put("exchange_counter", 54.5, 39); m.npc("benno", 55.6, 38.3, 1)
m.put("stash_lockers", 63.5, 37.5); m.put("stash_lockers", 66.2, 37.5); m.put("notice_board", 47.5, 38.2); m.note("tether_neighbors", 47.5, 38.5); m.note("tether_fish", 64.6, 45.2)
if not new("reefer_shop_1", 65.6, 43.6): m.put("container_2", 65.4, 42.6); m.put("cooler_unit_1", 64.8, 44.5)
m.lamp(65, 46, 1.2, "#bfe6ff", 7, 1.1); m.fx("frost", 65, 45.8, 0.1, 1.6)     # the fish hall: the cold of a reefer, let out on purpose
m.put("barrels_blue_2", 63.6, 47.4); m.put("crates_2", 68.4, 45.6); m.put("bucket_1", 66, 48.2); m.put("bucket_2", 65.9, 46.8)
new("reefer_shop_2", 47, 55.6, 1) or m.put("stall_5", 47.2, 55.6); m.put("cinder_tvs", 48.8, 53); m.put("generator_small", 45.4, 52.6)
for k, x, y, turned in ((2, 51.6, 44.4, 1), (3, 54.6, 46.8, 0), (4, 61.4, 47.8, 1), (1, 53.6, 55.8, 0), (5, 61.6, 55.2, 1)): m.put(f"tarp_market_{k}", x, y, turned)
m.put("nets_1", 66.4, 54.6)
m.put("stall_4", 44.3, 48.5); new("counter_stools", 44.2, 50.1); m.put("stall_2", 44.3, 60); m.npc("ama", 53.6, 48.6, 1)
for x, y, id in ((49.3, 46.4, "crates_3"), (49.4, 42.6, "crates_1"), (50.6, 47.6, "halfway_cart"), (56.2, 57.6, "crates_2"), (51, 57.6, "crates_5"), (62.6, 50.2, "tires_1"), (59.9, 58.2, "halfway_drums"), (54.6, 42.4, "rope_1"), (63.8, 52.9, "crates_4"), (48.3, 60.9, "barrels_blue_3")): m.put(id, x, y, quiet=True)
for y in (43.2, 58.3): m.put("lamp_string_2", 58, y)     # they hang over the lane from the start to the exchange
m.put("barrel_fire", 64, 59.4); m.put("bench_1", 62.2, 59.4, mirror=1); m.put("bench_1", 66, 59.4, mirror=1)
m.put("sodium_lamp_2", 70, 56); m.put("sodium_lamp_1", 45, 63, force=True)
if not new("cart_yonas", 68.8, 57.6): m.put("halfway_cart", 68.8, 57.6); m.put("cinder_spool", 69.6, 56.3); m.put("halfway_pump", 69.5, 59); m.put("halfway_pump", 70.2, 58.7)
for id, x, y in (("cable_3", 56, 44.5), ("cable_1", 61, 51.6), ("cable_4", 48.6, 51.4), ("paper_2", 56.4, 53.4), ("oil_2", 60.4, 53), ("puddle_2", 64.6, 48.4), ("puddle_4", 58.4, 47.4), ("litter_2", 53, 50.4), ("litter_5", 60, 56.6)): m.put(id, x, y)
m.place("market", "The hull market", 46, 38, 22, 20)

# ---------------------------------------------------------------- the west road and the Rows

m.row(some("container_stack", 1, 2), (8, 57.5), (33, 57.5), gap=0.5); m.stop(7, 26, 33, 56, bare=True)
m.stop(1, 1, 55, 26.5, bare=True); m.put("container_4", 56.5, 23, mirror=1); m.stop(76, 6, 126, 10.8, bare=True); m.put("container_7", 75.2, 9.6, mirror=1)
for x in (35, 39, 43, 47): m.put("tether_laundry", x, 27, quiet=True)
m.put("sodium_lamp_1", 19, 60.5); m.put("sodium_lamp_1", 32, 60.5); m.put("barricade_1", 16.5, 69); m.put("barrel_fire", 19.2, 68.6); m.put("jersey_barrier_1", 25.5, 68.5); m.put("jersey_barrier_2", 29, 68.8); m.put("tires_2", 10.5, 70.5)
m.put("hull_house_2", 15, 80); m.put("hull_house_1", 29.5, 79); m.put("hull_house_3", 40, 74); m.put("hull_house_3", 14.5, 88.5, mirror=1); m.note("tether_bunk", 17.1, 88.5)
m.put("tether_laundry", 29, 83.2); m.put("tether_laundry", 33, 74.5); m.put("barrel_fire", 25, 81.5, quiet=True); m.put("bench_1", 32, 85.5)
m.station("loom", 41, 81); m.put("nets_2", 44, 79); m.put("nets_3", 38, 82.5); m.put("nets_1", 44.5, 82); m.put("halfway_tarp_2", 41, 81.5)
m.place("loom", "The net loft", 37.5, 79, 8, 7)
m.put("fish_racks", 27, 92.5); m.put("fish_racks", 32, 93); m.put("fish_racks", 21, 90.5); m.put("boat_1", 38, 94); m.put("boat_2", 17, 96); m.put("rope_1", 35, 92.8); m.put("sodium_lamp_2", 34.5, 86)

# ---------------------------------------------------------------- the quay: office, crane, pier

m.put("harbour_office", 51.5, 80); m.npc("pilar", 53.2, 84.6, 1); m.place("harbour_office", "The harbor office", 48, 83, 9, 6)
m.put("bench_2", 49.5, 84); m.note("tether_log", 49.5, 84); new("winch_quay", 47, 94) or m.put("capstan", 47, 94)
m.put("boat_trestles", 46.4, 85.6); m.put("nets_3", 50.4, 87); m.put("crates_3", 56.6, 87.2); m.put("pallet_1", 47.6, 87.4); m.put("rope_2", 53.6, 87.4); m.put("lane_yellow_1", 52, 88.2); m.put("lane_yellow_1", 55.6, 88.2); m.put("sodium_lamp_1", 63.5, 84); m.put("sodium_lamp_2", 78, 84)
for x in (45, 51, 65, 71, 77, 83, 89, 95, 101): m.put("tether_quay_1", x, 98, force=True)
m.put("container_4", 90, 95.6)
for i, x in enumerate(range(46, 104, 7)): m.put(f"bollard_{1 + i % 2}", x, 96.5, quiet=True)
m.put("container_1", 67.8, 78.5); m.put("container_5", 74.2, 78.5); m.put("container_stack_1", 81, 78.5); m.put("container_7", 86, 82, quiet=True); m.put("crates_3", 96, 82); m.put("fulfilment_load_4", 98.2, 82.4); m.put("barrels_blue_2", 100, 82.2)
m.put("crane_gantry", 92, 90); m.note("tether_crane", 84.3, 87.6); m.put("crane_arm", 73, 95)
m.put("nets_3", 66, 82.5); m.put("rope_1", 44.6, 95.6); m.put("crates_3", 74.5, 82.5); m.put("barrels_blue_2", 77, 82); m.put("fish_racks", 68.6, 93.2); m.put("buoy_2", 48.8, 94.5); m.put("anchor", 53, 95.5)
m.put("lamp_string_2", 63.6, 92.4); m.put("bench_2", 62.6, 93.5); m.put("crates_2", 64, 93.3); m.put("barrel_fire", 65.4, 93.5); m.put("sodium_lamp_2", 71.6, 92.4)   # the best seat in town
for y in (100, 104, 108): m.put("pier_1" if y != 104 else "pier_4", 58, y, mirror=1)
m.put("pier_2", 58, 112, mirror=1); m.put("pier_3", 58, 119, mirror=1)
for x, k in ((50, 1), (54, 4), (62, 2), (66, 3)): m.put(f"pier_{k}", x, 115)
m.put("sodium_lamp_1", 56.5, 117.5); m.put("bollard_1", 48.7, 113.7); m.put("bollard_1", 67.4, 116.4); m.put("crates_2", 63, 113.5); m.put("rope_1", 53, 113.6); m.put("lamp_string_3", 56.5, 105, quiet=True)
for id, x, y in (("boat_1", 51, 111), ("boat_2", 70.5, 114), ("raft", 63, 109.5), ("buoy_1", 80, 108), ("buoy_2", 90, 103), ("buoy_1", 32, 114), ("buoy_2", 40, 108), ("raft", 53, 103)): m.put(id, x, y)

# ---------------------------------------------------------------- the open ground between square and quay: loads that came in and loads that wait to leave

m.put("sodium_lamp_2", 53.5, 71, mirror=1); m.put("sodium_lamp_1", 66.5, 71.6)
for id, x, y in (("crates_3", 50.6, 71.6), ("crates_5", 48.2, 71.4), ("fulfilment_load_1", 50.4, 73.6), ("fulfilment_load_4", 51.6, 73.6), ("pallet_1", 49, 73.6), ("halfway_cart", 55.8, 72.6), ("barrels_blue_2", 66.8, 73.8), ("crates_3", 69, 73.4), ("halfway_drums", 64.4, 73.4)): m.put(id, x, y, quiet=True)
m.put("trailer", 75.8, 87, along="x"); m.note("tether_trailer", 70.7, 87); m.put("crates_2", 56.2, 70.2)

# ---------------------------------------------------------------- the still, and the mole where nobody goes

m.station("still", 103, 76); m.put("barrels_blue_1", 100, 75); m.put("barrels_blue_2", 106, 75.5); m.put("barrels_blue_3", 106, 77.5); m.put("barrels_blue_1", 98.6, 77); m.put("halfway_tarp_1", 103, 76.8); m.put("container_8", 98, 72.3)
m.put("cinder_spool", 109.4, 81.8); m.put("sodium_lamp_1", 110.4, 84.6); m.put("boat_1", 107.4, 85.2); m.put("nets_1", 102.6, 83.4); m.put("anchor", 99.4, 84.2); new("winch_quay", 111.2, 87) or m.put("capstan", 111.2, 87); m.put("rope_1", 104.6, 80.6); m.put("lane_arrow_4", 93, 84)
m.npc("rurik", 102, 78.4, 2); m.place("still", "The still", 98, 74.5, 10, 5.5)
m.put("container_stack_1", 111, 78.5, mirror=1); m.put("container_2", 115, 72.5)
for y in (100, 103.9, 107.8, 111.7): m.put("tether_rail_2", 111.5, y)
for y in (100, 103.9, 107.8, 111.7): m.put("tether_rail_2", 104.5, y)
m.put("tether_rail_1", 107, 115); m.note("tether_ring", 107.8, 114.8)
for y in (101, 107, 113): m.put("tether_quay_2", 112, y, force=True)
m.put("tether_quay_1", 107, 116, force=True); m.put("tether_quay_1", 109, 116, force=True)
m.put("sodium_lamp_1", 105.5, 113.5); m.put("bench_1", 107.5, 112.8, quiet=True); m.put("rope_2", 107, 106); m.put("buoy_1", 110, 102.6); m.put("nets_1", 110, 99.6); m.put("crates_2", 110.2, 106.8); m.put("barrels_blue_3", 105.6, 108.6); m.put("chain_1", 108.6, 104.6, quiet=True)
m.place("sea_rail", "The sea rail", 105, 110, 6, 5)
for x, y in ((112, 122), (120, 104), (98, 108), (84, 112), (58, 124), (36, 110), (10, 106), (74, 104), (122, 94), (100, 119)): m.fx("mist", x, y, 0.3, 9)

# ---------------------------------------------------------------- the cargo: tall stacks on the far side, one box high on the near side

for x, k in ((83.2, 6), (92.85, 2), (99.35, 4), (109, 6), (118.65, 2)): m.put(f"container_stack_{k}", x, 12)
m.note("tether_this_way_up", 93.6, 13.3)
m.row(some("container_stack", 1, 2, 5), (70, 5), (124, 5), gap=0.3)
m.row(some("container", 2, 3, 4, 5, 6, 8), (87, 28.2), (99, 28.2), gap=0.3); m.put("container_open", 103.2, 28.2); m.put("container_5", 114.5, 28.2)
m.put("container_6", 115.4, 21, mirror=1); 
for id, x, y in (("fulfilment_load_2", 90.6, 19), ("pallet_2", 91.9, 19), ("fulfilment_load_5", 98.6, 19), ("pallet_2", 107, 19), ("pallet_2", 88, 24.6), ("fulfilment_load_2", 89.3, 24.6)): m.put(id, x, y)     # charged cells wait for the trucks
m.put("tether_laundry", 105.5, 23.5); m.put("dog_house", 107, 31.5); m.put("rope_2", 108, 32.6, quiet=True)
m.place("row_e", "Row E", 109.5, 19, 4.5, 5)
m.put("container_2", 119.8, 35); m.put("container_6", 119.8, 41.5); m.put("container_3", 119.8, 47)
m.put("chain_1", 84, 17.5); m.put("chain_1", 84, 25.8); m.put("chain_2", 84, 21.5, mirror=1); m.put("tether_rail_2", 84, 14.5, quiet=True); m.put("road_sign_4", 78, 26.5, quiet=True)
m.npc("mirela", 102.5, 31.6, 2); m.put("crates_2", 103.9, 32); m.place("container_open", "E-0001", 100.5, 29.8, 5, 4)
for x, y in ((103, 31), (112, 25)): m.fx("frost", x, y, 0.1, 1.6)
m.fx("mist", 98, 21, 0.2, 7); m.fx("mist", 111, 20, 0.2, 5)
for x, k in ((88.5, 4), (96.3, 6), (104.1, 3)): m.put(f"container_{k}", x, 17)
for x in (92.4, 100.2, 108): m.put("cooler_unit_1", x, 15.4); m.lamp(x, 16.6, 1.0, "#8fc4e8", 8, 0.7); m.fx("frost", x, 17, 0.1, 1.4)

# ---------------------------------------------------------------- the Intake: a yard made ready for people

m.put("halfway_table", 96, 34); m.put("halfway_table", 98.2, 34); m.npc("lio", 97, 35.4, 2)
for x, y, k in ((88.5, 32.5, 1), (91.5, 32.5, 2), (94, 43.5, 1)): m.put(f"bedrolls_{k}", x, y)
m.put("chairs_waiting", 90, 44.4); m.note("tether_dates", 90, 42); m.put("water_tank", 88.4, 36, quiet=True)
m.put("crates_5", 93.8, 31.5); m.put("crates_4", 86, 32); m.put("sodium_lamp_1", 92, 42); m.put("clinic_tent", 105, 40.5); m.put("halfway_drums", 86, 35.2, quiet=True); m.put("suitcases", 101.6, 46.4); m.put("crates_1", 104.6, 45.4); m.put("suitcases", 107, 44.6); m.put("barrel_fire", 97, 41.6); m.put("bench_1", 95, 41.4, mirror=1)
m.place("intake", "The Intake", 91, 32, 9, 9)
m.put("container_7", 81.5, 48.2); m.put("container_3", 79, 31.2, mirror=1); m.put("container_8", 82, 31.4, mirror=1); m.put("buoy_1", 80.5, 26.2, quiet=True); m.note("tether_buoy", 80.5, 27.2); m.put("anchor", 86.8, 41.6, quiet=True); m.put("truck_wreck", 80, 53.5); m.put("tires_1", 85, 45);

# ---------------------------------------------------------------- the breakers' yard: what the sea and Homeward leave, by the kilo

m.put("cinder_light_mast", 81.4, 35.8); m.put("anvil_bench", 78.4, 36.4); m.put("halfway_tarp_2", 78.6, 36.4, force=True)
for id, x, y, mir in (("scrap_heap_3", 80.9, 42.9, 0), ("scrap_heap_2", 78.2, 43.1, 0), ("appliances_3", 83.8, 42.4, 0), ("cinder_spool", 76.4, 43.4, 0), ("hull_plates", 81.5, 41.5, 0), ("drums_4", 84.2, 36.2, 0), ("tires_2", 76.4, 36, 0), ("generator_small", 76.6, 37.2, 0), ("cinder_skip", 76.8, 45.4, 1)): new(id, x, y, mir)
m.scatter(["oil_1", "oil_2", "scorch_1"], 6, area=(76, 33, 84, 44)); m.scatter([f"litter_{i}" for i in range(7, 13)], 6, area=(76, 33, 84, 44))
m.fx("sparks", 80.4, 41.6, 1.2); m.lamp(80.4, 41.8, 1.2, "#cfe6ff", 5, 1.1, "strobe"); m.place("breakers", "Ships, by weight", 76, 33, 8, 13)

# ---------------------------------------------------------------- the cold shop and the warm wall, on the far side of the east road

m.put("container_stack_3", 92, 51); m.station("cold_bench", 88, 55); m.station("workbench", 91.5, 55); m.put("halfway_tarp_1", 88, 55.5); m.put("halfway_tarp_2", 92, 55.8); m.put("cooler_unit_1", 95.5, 54.5); m.put("appliances_1", 85, 56.5); m.put("appliances_4", 96.5, 57.5)
m.npc("sunhee", 89.8, 57.4, 2); m.place("cold_shop", "Pyle, Cold Work", 86, 53.5, 10, 6)
m.put("container_stack_2", 104, 51); m.put("container_stack_1", 111, 51); m.put("hull_house_1", 104.5, 54.4); m.put("tether_laundry", 111.5, 54); m.put("tether_laundry", 111.5, 55.8); m.put("bedrolls_2", 110, 58); m.put("bathtub", 112.5, 58)
m.put("water_queue_1", 93.5, 59); m.put("halfway_cart", 86, 60.6)     # who waits for cold
m.put("halfway_table", 100.5, 79.5); m.put("cooking_stove", 49.5, 49); m.put("cooking_stove", 112.5, 56.5)     # a light beside Dagny, Renske and Lucía
m.note("tether_goodnight", 109, 52.3); m.place("warm_wall", "The warm wall", 109, 55.5, 5, 4); m.put("barrels_blue_3", 100, 57.5)
m.put("sodium_lamp_2", 83, 68.6); m.put("sodium_lamp_1", 101, 68.6); m.put("sodium_lamp_1", 117, 58.5); m.put("truck_salt", 107, 71, quiet=True); m.put("barricade_2", 119, 69.5); m.put("jersey_barrier_2", 87, 68.6); m.put("car_wreck_3", 74.5, 70); m.put("crates_3", 78, 71); m.put("tires_3", 71.5, 71.5)

# ---------------------------------------------------------------- the north road, and the backs of the cargo

m.put("sodium_lamp_1", 60.6, 15); m.put("lane_yellow_1", 63, 16.4); m.put("lane_yellow_1", 66.6, 16.4); m.put("parking_1", 65, 14.4); m.put("sodium_lamp_2", 69.5, 29); m.put("barricade_3", 58.6, 10.5, mirror=1); m.put("jersey_barrier_1", 69.8, 12, mirror=1); m.put("sodium_lamp_1", 77.4, 47.4); m.put("lane_arrow_2", 71, 34); m.put("lane_arrow_4", 75, 36)
m.row(some("container_stack", 2, 4, 1), (53, 3), (53, 26), gap=0.4)
m.row(some("container_stack", 1, 2, 5, 4), (2, 5), (49, 5), gap=0.3); m.row(some("container_stack", 2, 4), (2, 13), (49, 13), gap=0.6); m.row(some("container_stack", 1, 5, 2), (10, 21), (49, 21), gap=0.8)
m.row(some("container_stack", 1, 2, 4), (4, 20), (4, 56), gap=0.4); m.row(some("container_stack", 2, 4, 1), (12, 30), (12, 53), gap=0.6); m.row(some("container", 1, 3, 4, 7), (20, 29), (20, 53), gap=0.6); m.row(some("container", 2, 5, 6), (27, 27), (27, 53), gap=0.6)
m.row(some("container_stack", 1, 5), (124.5, 9), (124.5, 56), gap=0.4); m.row(some("container", 1, 4, 8), (123, 73), (123, 87), gap=0.5); m.row(some("container", 2, 3), (118, 75), (118, 87), gap=0.5)

for id, x, y, f in (("halloran", 99, 36, 2), ("th_settler_1", 16.5, 67.2, 3), ("th_settler_2", 42.6, 83, 5), ("th_settler_3", 111, 57, 1), ("th_settler_4", 109.8, 114.4, 2), ("th_settler_5", 99, 79.6, 0), ("th_settler_6", 41.5, 32.5, 3), ("th_settler_7", 66.8, 47, 3), ("th_settler_8", 65.2, 95.1, 0), ("th_settler_9", 61.2, 94.8, 7), ("th_settler_10", 46.4, 48.9, 1), ("th_settler_11", 43, 50.5, 5), ("th_settler_12", 47.6, 49.2, 1),
                    ("th_settler_13", 67.9, 59.2, 2), ("th_settler_14", 61.6, 13, 0), ("th_settler_15", 79.4, 41.4, 0), ("th_settler_16", 55, 70, 1), ("th_settler_17", 97.6, 38.6, 1)): m.npc(id, x, y, f)

for id, x, y, turned in [p for p in m.props if p[0].startswith(("barrels_blue", "car_wreck", "truck_", "water_tank", "capstan", "anchor"))]:
    x0, y0, x1, y1 = m.size(id, turned); m.put(f"rust_stain_{r.integers(2) + 1}", x + x1 * 0.4, y + y1)
m.scatter([f"puddle_{i}" for i in range(1, 6)], 60, off=["water", "deep_water", "planks"]); m.scatter(some("oil", 1, 2, 3), 20, on=["concrete_wet", "concrete", "asphalt"])
m.scatter(some("litter", 1, 2, 3, 4, 5, 6) + some("rope", 2), 45, off=["water", "deep_water"]); m.scatter(some("weeds", 1, 2, 3, 4) + some("grass_tuft", 1, 2, 3), 80, mask=N(6) > 0.2, on=["gravel", "dirt", "mud"])
m.scatter(some("reeds", 1, 2, 3, 4), 60, area=(0, 84, 42, 104), mask=N(5) > 0, on=["silt", "mud", "water"])
m.scatter(some("tires", 1, 2, 3) + some("crates", 1, 2) + some("barrels_blue", 1, 3), 16, area=(8, 60, 118, 96), on=["gravel", "mud", "dirt"], gap=1)

for id, x, y, want in (("fish_hole", 55.4, 109.5, None), ("fish_hole", 61, 118, None), ("fish_hole", 64, 98.6, None), ("lost_cart", 33, 69, "shopping"), ("dead_lamp", 78, 58.5, "speaker")): m.node(id, x, y, want)


m.sky(ambient="#234468", key="#a3b8c8", fog="#40607c", haze=0.6, wind=[0.6, 0.35], wet=0.6, grade=["#061428", "#68747e", "#ffe2c0"], saturation=1.1)
m.music, m.ambience = "tether", ["tether_a", "tether_b"]
m.start = [56, 61]
m.done()

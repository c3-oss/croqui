"""Fulfillment 9: goods come in from Cinder, go round the building, and leave cold for Tether."""
from kit import Map

m = Map("fulfilment", "void", seed=9)
r = m.rng

FAR = {"W": 1, "D": 3, "P": 5}
TORN = iter([4, 9, 15, 22, 27, 33, 41, 46])
plain = dict(n=0, next=next(TORN))


def room(x0, y0, x1, y1, floor, north="", west="", south="", east=""):
    """Tall walls on the far sides, kerbs on the near ones. A letter is 6 m of wall, a number that many metres open."""
    m.rect(floor, x0 - 1, y0 - 1, x1, y1)
    def run(plan, at, put):
        for t in plan:
            if isinstance(t, str): put(t, at + 3); at += 6
            else: at += t
    def far(t, x, y, side):
        name = f"wall_panel_{FAR[t] + side}"
        if t == "W":
            plain["n"] += 1
            if plain["n"] == plain["next"]: name = f"fulfilment_wall_torn_{1 + side}"; plain["next"] = next(TORN, 0)
        m.put(name, x, y, force=True)
        if t == "D": m.put(f"fulfilment_strips_{1 + side}", x - 0.25 * side, y - 0.25 * (1 - side), force=True)
    run(north, x0, lambda t, c: far(t, c, y0, 0))
    run(west, y0, lambda t, c: far(t, x0, c, 1))
    run(south, x0, lambda t, c: m.put("fulfilment_low_wall_1", c, y1, force=True))
    run(east, y0, lambda t, c: m.put("fulfilment_low_wall_2", x1, c, force=True))
    if north and west: m.put("fulfilment_corner", x0, y0, force=True)
    if south and east: m.put("fulfilment_low_corner", x1, y1, force=True)


def pass_x(x0, x1, y0, floor, wide=6):
    """A way along x between two rooms."""
    m.rect(floor, x0, y0 - 1, x1, y0 + wide)
    for x in [x0 + 3] if x1 - x0 <= 6 else [x0 + 3, x1 - 3]: m.put("wall_panel_1", x, y0, force=True); m.put("fulfilment_low_wall_1", x, y0 + wide, force=True)
    m.keep(x0 - 2, y0 + 1, x1 + 2, y0 + wide - 1)


def pass_y(y0, y1, x0, floor, wide=6):
    m.rect(floor, x0 - 1, y0, x0 + wide, y1)
    # The second panel stands a hand deeper where the two share a stretch, or their pictures fight.
    for i, y in enumerate([y0 + 3] if y1 - y0 <= 6 else [y0 + 3, y1 - 3]): m.put("wall_panel_2", x0 - 0.1 * i, y, force=True); m.put("fulfilment_low_wall_2", x0 + wide + 0.1 * i, y, force=True)
    m.keep(x0 + 1, y0 - 2, x0 + wide - 1, y1 + 2)


def one(new, old):
    """The first of two props that the registry has."""
    return new if new in m.props_known else old


def new(id, x, y, mirror=0):
    """Puts a prop once the registry has it."""
    return id in m.props_known and m.put(id, x, y, mirror)


def shelf(n, x, y):
    """A pick shelf along x (1) or y (2). In every other one the goods have come down to the floor."""
    m.put(f"fulfilment_shelf_{n + 2 * (int(x * 2 + y * 3) % 5 in (0, 2))}", x, y)


TUBES = []


def strips(spots, kind=2, dead=0.0):
    for x, y in spots: TUBES.append((x, y, f"fulfilment_strip_dead_{r.integers(1, 3)}" if r.random() < dead else f"strip_light_{kind}"))


def hang():
    """Hangs the tubes. A tube hides what is 4 m behind it on both axes, so it takes the nearest spot where that is a wall or a rack; the light stays where it was wanted."""
    def bare(x, y): return m.full[int(y * 4) - 2:int(y * 4) + 3, int(x * 4) - 2:int(x * 4) + 3].mean() < 0.3
    for x, y, id in TUBES:
        near = sorted((abs(i) + abs(j), x + i / 2, y + j / 2) for i in range(-6, 7) for j in range(-6, 7) if not bare(x + i / 2 - 4, y + j / 2 - 4) and bare(x + i / 2, y + j / 2))
        if near: m.put(id, near[0][1], near[0][2], quiet=True)
        if "dead" not in id and (not near or near[0][0] > 2): m.lamp(x, y, 4.4, "#cfe2ff", 9, 1.0)


def stack(x0, y0, nx, ny, ids, step=1.3, skip=0.0):
    """Pallets in tidy files."""
    for j in range(ny):
        for i in range(nx):
            if r.random() >= skip: m.put(ids[r.integers(len(ids))], x0 + i * step, y0 + j * step, quiet=True)


# ---------------------------------------------------------------- rooms

m.rect("asphalt_broken", 0, 62, 6, 82); m.rect("gravel", 0, 62, 3, 82)
room(6, 55, 30, 89, "concrete_wet", [12, 6, "W"], ["W", "W", 10, "W", "W"], [6, "L", "L", "L"], ["L", "L", "L", 6, "L", 4])  # receiving
room(12, 7, 66, 49, "concrete", "WWWWWWWWW", "WWWWWWW", ["L", 6, "L", "L", "L", "L", 6, "L", "L"], ["L", "L", "L", "L", "L", 6, "L"])  # aisles
room(36, 55, 66, 85, "epoxy_floor", ["W", "W", 6, "W", "W"], ["W", "W", "W", 6, "W"], ["L", "L", "L", 6, "L"], "LLLLL")  # sorting
room(72, 25, 84, 49, "epoxy_floor", "WW", ["W", "W", 6, "W"], [6, "L"], "LLLL")  # control
room(72, 55, 102, 85, "epoxy_floor", ["D", "W", "W", "D", "W"], "WWPWW", ["L", "L", 6, "L", "L"], "LLLLL")  # the floor
room(90, 7, 120, 49, "epoxy_frost", "WWPWW", "WWWWWWW", [6, "L", "L", 6, "L"], "LLLLLLL")  # cold hall
room(108, 55, 120, 89, "concrete", ["D", "W"], ["W", "W", "W", "W", "W"], "LL", ["L", "L", 10, "L", "L"])  # dock 4
room(6, 97, 30, 121, "carpet_rot", [6, "W", "W", "W"], "WWWW", ["L", "L", 6, "L"], ["L", 6, "L", "L"])  # returns
room(6, 127, 30, 139, "tiles_street", ["W", "W", 6, "W"], "WW", "LLLL", "LL")  # canteen
room(36, 91, 66, 121, "concrete", ["W", "W", "W", 6, "W"], ["W", "W", 6, "W", "W"], "LLLLL", ["L", "L", "L", 6, "L"])  # charging
room(72, 91, 108, 121, "epoxy_floor", ["W", "W", 6, "W", "W", "W"], ["W", "W", "W", 6, "W"], "LLLLLL", "LLLLL")  # packing
m.rect("asphalt_broken", 120, 62, 128, 82); m.rect("gravel", 125, 62, 128, 82)
m.put("wall_panel_2", 107.9, 86, force=True)

pass_x(30, 36, 73, "concrete"); pass_y(49, 55, 18, "concrete"); pass_y(49, 55, 48, "epoxy_floor")
pass_y(85, 91, 54, "concrete"); pass_y(89, 97, 6, "concrete"); pass_y(121, 127, 18, "tiles_street")
pass_x(30, 36, 103, "concrete"); pass_x(66, 72, 109, "concrete"); pass_y(85, 91, 84, "epoxy_floor")
pass_x(66, 72, 37, "epoxy_floor"); pass_y(49, 55, 72, "epoxy_floor"); pass_y(49, 55, 90, "epoxy_frost"); pass_y(49, 55, 108, "epoxy_frost")


# ---------------------------------------------------------------- the frost comes from the cold hall and thins out on the way in

m.paint("epoxy_frost", m.near([(100, 30)]) < 38 + 7 * m.noise(7), on=["epoxy_floor", "concrete"])
m.paint("concrete_wet", m.near([(100, 30)]) < 52 + 9 * m.noise(9), on=["concrete"])
m.blobs("steel_grate", 0.16, 5, on=["concrete"], area=(36, 91, 66, 121))


TURNS = {((0, -1), (1, 0)): ("conveyor_belt_3", 0), ((-1, 0), (0, 1)): ("conveyor_belt_3", 1), ((1, 0), (0, -1)): ("conveyor_belt_4", 0), ((0, 1), (-1, 0)): ("conveyor_belt_4", 1),
         ((0, 1), (1, 0)): ("conveyor_belt_5", 0), ((1, 0), (0, 1)): ("conveyor_belt_5", 1), ((-1, 0), (0, -1)): ("fulfilment_belt_back", 0), ((0, -1), (-1, 0)): ("fulfilment_belt_back", 1)}
STRAIGHT = {(1, 0): (1, 0), (0, 1): (1, 1), (0, -1): (2, 0), (-1, 0): (2, 1)}


def belt(points, still=()):
    """A line that carries from the first point to the last, a gate at each end. Corners are 3 m, straights 4 m."""
    way = [((b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1])) for a, b in zip(points, points[1:])]; n = 0
    for k, (a, b, (dx, dy)) in enumerate(zip(points, points[1:], way)):
        start = 0.5 if k == 0 else 1.5; long = abs(b[0] - a[0]) + abs(b[1] - a[1]) - start - (0.5 if k == len(way) - 1 else 1.5); kind, mirror = STRAIGHT[dx, dy]
        for i in range(round(long / 4)):
            c = start + 2 + 4 * i; m.put(f"{'fulfilment_belt_still' if n in still else 'conveyor_belt'}_{kind}", a[0] + dx * c, a[1] + dy * c, mirror); n += 1
        if k: id, mirror = TURNS[way[k - 1], way[k]]; m.put(id, *a, mirror)
    for (x, y), (dx, _) in ((points[0], way[0]), (points[-1], way[-1])): m.put(f"fulfilment_belt_gate_{1 if dx else 2}", x, y)


def racks(xs, y, ids=(1, 5, 3)):
    for x in xs: m.put(f"rack_{ids[r.integers(len(ids))]}", x, y)


def shelves(xs, y):
    """Two pick shelves on the footprint of a rack, low enough to see over."""
    for x in xs: shelf(1, x - 1.5, y); shelf(1, x + 1.5, y)


def racks_y(x, ys, ids=(2, 6, 4)):
    for y in ys: m.put(f"rack_{ids[r.integers(len(ids))]}", x, y)

# ---------------------------------------------------------------- receiving: the last daylight

m.keep(6, 66, 30, 79)
m.put("fulfilment_inbound_door", 6, 72, force=True)
for x in (8, 12, 16): m.put("dock_door", x, 55, force=True)
m.put("truck_wreck", 25, 58.5, along="x"); m.put("forklift", 15.5, 62, mirror=1)
stack(20, 62.5, 5, 2, ["fulfilment_load_4", "fulfilment_load_1", "fulfilment_load_6", "pallet_4", "fulfilment_load_3"], skip=0.2)
m.put("parcels_2", 9, 60); m.put("fulfilment_cage", 11.5, 60.5); m.put("fulfilment_cage", 12.5, 61.5); m.put("fulfilment_hand_truck", 13, 64)
shelf(1, 21, 88); shelf(1, 24, 88); m.put("parcels_4", 27.5, 86.5); m.put("parcels_3", 25, 85)
stack(14.5, 82, 4, 3, ["pallet_1", "fulfilment_load_4", "pallet_4", "fulfilment_load_6"], skip=0.3); m.put("fulfilment_guard_1", 16, 80); m.put("fulfilment_guard_1", 19.5, 80)
m.put("pillar_steel", 13, 65); m.put("pillar_steel", 24, 65); m.put("pillar_steel", 13, 80); m.put("pillar_steel", 24, 80)
strips([(17, 70), (25, 83)], 2, 0); strips([(17.5, 86.5), (26, 63)], 1, 1)
for x in (15, 20, 25): m.put("floor_arrow_1", x, 76)
m.scatter(["leaves_1", "leaves_2", "ash_drift_1", "ash_drift_2", "tracks_1", "puddle_1", "puddle_3"], 16, area=(6, 62, 18, 84))
m.lamp(4, 72, 4, "#8fa3b8", 15, 1.2);
m.put("notice_board", 10.4, 81.2); m.put("cinder_tvs", 7, 84.6, mirror=1); m.put("stash_lockers", 6.8, 87, mirror=1)     # the corner of the staff
if new("time_clock_2", 6.7, 80): m.note("fulfilment_clock", 7.1, 80)
else: m.note("fulfilment_clock", 7.1, 87)
m.note("fulfilment_cake", 10.4, 81.7)
m.put("tote_dead", 20.6, 74.4, 1, force=True); m.put("parcels_3", 21.8, 75.6, quiet=True); m.put("parcels_2", 19.6, 73, quiet=True); m.put("tracks_1", 17, 74.6); m.put("puddle_2", 18.6, 78); m.put("cones", 19.8, 78.6)
m.place("receiving", "Receiving", 14, 66, 8, 14)

# ---------------------------------------------------------------- aisles: racks to the ceiling, low shelves on the near side

racks([x for x in range(15, 66, 6) if x != 45], 8); m.put(one("rack_nest", "rack_3"), 45, 8); racks_y(13, (12, 24))
racks((15, 21), 20); shelves((27, 45, 51), 20); stack(30.6, 20, 5, 1, ["fulfilment_load_1", "fulfilment_load_3", "fulfilment_load_6"], 1.2); racks((57,), 20, (3, 1))
racks((21,), 32); shelves((27, 39, 51), 32); stack(30.6, 32, 5, 1, ["fulfilment_load_3", "fulfilment_load_6", "fulfilment_load_1"], 1.2); racks((57, 63), 32, (5, 3))
racks_y(38, (12, 27), (4,)); racks_y(62, (12,), (4,))
for x in (20, 23, 26): shelf(1, x, 14)
for x in (46, 49, 52): shelf(1, x, 14)
for x in (18, 21, 32): shelf(1, x, 26)
for x in (46, 49, 55, 58): shelf(1, x, 26)
for x in (20, 23, 26): shelf(1, x, 38)
for x in (52, 55): shelf(1, x, 38)
m.put("rack_fallen_1", 45, 35.5); m.put("rack_fallen_2", 60, 41.5)
racks_y(29, (45,), (4,)); racks_y(36, (45,), (6,)); shelf(2, 36, 37.5); shelf(2, 36, 40.5); racks_y(43, (42,), (4,))
stack(13.5, 40, 2, 5, ["fulfilment_load_4", "fulfilment_load_3", "fulfilment_load_6", "pallet_1"], skip=0.2); stack(38.5, 46.5, 4, 2, ["pallet_1", "fulfilment_load_6", "pallet_4"], skip=0.2)
stack(56, 46.5, 5, 1, ["fulfilment_load_3", "fulfilment_load_1", "fulfilment_load_6"]); shelf(2, 64.5, 16); shelf(2, 64.5, 24)
m.put("fulfilment_cage", 41, 12.5); m.put("fulfilment_cage", 42, 13)
m.scatter(["parcels_3", "parcels_5", "parcels_1"], 12, area=(17, 21, 36, 31), gap=0.4)
m.scatter(["paper_1", "paper_2", "litter_1", "litter_2", "litter_3"], 26, area=(12, 20, 40, 33))
m.scatter([f"litter_{i}" for i in range(7, 13)], 16, area=(13, 9, 66, 18)); m.scatter([f"litter_{i}" for i in range(7, 13)], 14, area=(38, 36, 66, 49))
for x in (24, 30, 48, 54): m.put("picker_rail", x, 23.5)
for x in (24, 48): m.put("picker_rail", x, 35.5)
strips([(27, 23), (16, 36), (54, 35), (45, 17), (62, 45), (32.5, 36), (52, 24), (22, 17)], 1, 0); strips([(35, 11.5), (60, 13.5)], 1, 0); strips([(26, 11), (50, 29), (40, 44)], 1, 1)
m.put("fulfilment_strip_dead_1", 26, 30); m.put("fulfilment_strip_dead_1", 40, 28)
for x, y in ((24.5, 22), (36.5, 30)): m.put("pillar_steel", x, y)
strips([(31, 27)], 1, 0); m.put("floor_arrow_1", 41, 25.5)
for id, x, y in (("parcels_4", 26.5, 28.5), ("parcels_1", 33.5, 22), ("parcels_5", 29.5, 26.5), ("parcels_3", 28, 25.5), ("parcels_3", 31.5, 24.5)): m.put(id, x, y, quiet=True)
for n, x, y in ((3, 54.2, 23), (9, 28.4, 21.2), (14, 41.4, 32.8)): new(f"lane_sign_{n}", x, y)
new("picker_dead", 43.6, 29.2)
m.note("fulfilment_parcel", 29.5, 26.5); m.place("lane_nine", "Lane 9", 26, 21.5, 5, 4); m.lamp(28, 24, 4.4, "#cfe2ff", 9, 0.8)

# ---------------------------------------------------------------- sorting: the belts still run

belt([(37, 58), (47, 58), (47, 72)]); belt([(37, 63), (43, 63), (43, 73)], still=(1, 2)); belt([(65, 62), (59, 62), (59, 73), (65, 73)])
m.put("parcels_4", 63, 66); m.put("parcels_4", 62.5, 69); m.put("parcels_2", 63, 64); m.put("fulfilment_cage", 61.5, 71)
m.put("fulfilment_cage", 50, 71); m.put("fulfilment_cage", 51.2, 71.5); m.put("fulfilment_cage", 50.5, 72.7); m.put("parcels_2", 40, 60.5); m.put("parcels_1", 38.5, 66)
shelf(1, 40, 83.5); shelf(1, 43, 83.5); shelf(1, 46, 83.5); stack(61, 81, 4, 3, ["fulfilment_load_1", "fulfilment_load_3", "pallet_1", "fulfilment_load_6"], 1.3, 0.2)
m.put("pillar_steel", 52, 64); m.put("pillar_steel", 52, 79); m.put("pillar_steel", 38, 81)
for y in (60, 68, 78): m.put("floor_arrow_2", 54.5, y)
for x in (40, 47): m.put("floor_arrow_1", x, 77)
strips([(41, 68), (53, 60), (62, 77), (45, 79)], 2, 0); strips([(55, 72)], 2, 1); strips([(41, 61)], 1, 0)
m.place("sorting", "Sorting", 38, 57, 26, 26); m.scatter(["oil_1", "oil_2", "paper_3", "litter_4"], 14, area=(36, 55, 66, 85)); m.scatter(["parcels_3", "parcels_5"], 6, area=(48, 73, 60, 84), gap=0.6)

# ---------------------------------------------------------------- charging: a field of small amber eyes

for x, y, state in ((39.5, 95.5, ""), (43, 95.5, "_dead"), (46.5, 95.5, ""), (39.5, 99.5, ""), (46.5, 99.5, "_torn"), (39.5, 112, ""), (43, 112, ""), (39.5, 115.5, "_dead"), (43, 115.5, ""), (46.5, 115.5, ""), (43, 119, ""), (46.5, 119, "_dead"),
                    (55, 99, ""), (58.5, 99, ""), (55, 102.5, "_dead"), (58.5, 102.5, "_torn"), (62, 102.5, ""), (55, 118.5, ""), (62, 118.5, "")): new("tote_charger" + state, x, y)
new("tote_dead", 42.8, 99.8); new("tote_dead", 47, 112.4, 1); m.put("picker_dead", 62.4, 98.6)
for id, x, y in (("cable_3", 43, 98), ("cable_1", 45, 101.5), ("cable_4", 46.5, 113.6), ("cable_2", 57, 104.4), ("cable_3", 60, 100.6), ("cable_1", 41, 117.4), ("oil_1", 43, 100.2), ("scorch_2", 47, 100.8), ("scorch_3", 58.6, 103.6)): m.put(id, x, y)
stack(58, 118.3, 2, 1, ["fulfilment_load_3"], 1.25); m.put("parcels_1", 58.5, 116.8, quiet=True)
m.put("pillar_steel", 51, 101); m.put("pillar_steel", 51, 115); m.put("fulfilment_cage", 64, 95); m.put("fulfilment_cage", 65, 96)
m.put("cable_1", 50, 97); m.put("cable_2", 50, 112); m.put("oil_3", 52, 107); m.put("scorch_1", 60, 111)
strips([(52, 106)], 2, 0); strips([(41, 107), (61, 95), (57, 114)], 1, 1); m.scatter([f"litter_{i}" for i in range(7, 13)], 10, area=(36, 91, 66, 121)); m.place("charging", "Charging", 38, 93, 26, 26)

# ---------------------------------------------------------------- packing: nobody has emptied the end of the line for four years

belt([(78, 98), (95, 98)]); belt([(78, 104), (95, 104)], still=(3,)); belt([(82, 118), (99, 118)], still=(0, 1))
for x in (79.5, 82.5, 90): shelf(1, x, 101)
m.put("pillar_steel", 88, 111); m.put("pillar_steel", 101, 111); m.put("mezzanine_stair", 97, 94); shelf(2, 73.5, 97); shelf(2, 73.5, 101); m.put("fulfilment_cage", 74, 105)
for x, y in ((106.5, 93), (104, 93), (106.5, 95.5), (104, 95.5), (106.5, 98), (106.5, 100.5), (104, 98), (106.5, 105), (106.5, 107.5), (104, 106)): m.put("parcels_4", x, y)
m.scatter(["parcels_2", "parcels_1", "parcels_3", "parcels_5"], 22, area=(97, 92, 108, 112), gap=0.1)
m.put("fulfilment_hand_truck", 92, 108)
stack(103, 117.5, 4, 2, ["fulfilment_load_4", "fulfilment_load_2", "fulfilment_load_4", "pallet_1"], skip=0.2)
for x in (76, 80): m.put("floor_arrow_1", x, 112)
m.put("floor_arrow_4", 87, 94.5)
new("tote_dead", 84, 113); m.put("parcels_3", 85.6, 113.8, quiet=True); m.put("parcels_1", 82.4, 114.6, quiet=True); m.put("tracks_1", 80.5, 113.4); m.put("tracks_1", 77, 113.4); m.put("puddle_4", 91, 113); m.put("cones", 90, 114)
strips([(80, 107), (92, 101), (97, 114)], 1, 0); strips([(86, 96), (76, 116)], 1, 1); strips([(104, 102)], 2, 0)
m.scatter(["paper_1", "paper_2", "paper_3", "litter_1", "litter_2", "litter_5"], 30, area=(80, 92, 108, 121)); m.place("packing", "Packing", 74, 95, 32, 24)

m.put("barricade_1", 81.6, 94.2); m.put("barricade_2", 92.4, 93.4); m.put("fulfilment_cage", 83.4, 95.2); m.put("suitcases", 79.6, 95.2); m.put("bedrolls_1", 78, 93.6); m.put("crates_2", 79.7, 92.6)     # the last shift made a stand here
for k, x, y in ((2, 85.5, 95.2), (1, 87.5, 92), (3, 86.6, 88.4)): m.put(f"blood_{k}", x, y)
m.put("tracks_4", 86, 90); m.put("scorch_1", 83, 96.2)

# ---------------------------------------------------------------- returns: a warm counter

m.put(one("returns_counter", "exchange_counter"), 12, 103); m.put("parcels_2", 12.5, 98); m.put("fulfilment_cage", 8.5, 102.5); m.safe(6, 98, 14, 14)
shelf(1, 16.5, 98); shelf(1, 19.5, 98); shelf(1, 22.5, 98); shelf(2, 7, 108); shelf(2, 7, 111)
for y in (108.5, 111): m.put("pew_chairs_1", 13, y)
m.put("fulfilment_guard_1", 16.5, 104); m.put("fulfilment_guard_1", 16.5, 106.5)
m.put("parcels_4", 27.5, 99.5); m.put("parcels_4", 25.5, 101.5); m.put("parcels_2", 28, 102); m.put("parcels_4", 8.5, 118.5); m.put("parcels_4", 11, 118.5); m.put("parcels_2", 14, 119); m.put("fulfilment_cage", 25, 114); m.put("fulfilment_cage", 26.3, 114.5); m.put("fulfilment_cage", 25.2, 115.8)
m.put("shopping_cart", 23, 109); m.put("suitcases", 21, 118)
m.scatter(["parcels_3", "parcels_5", "parcels_1"], 8, area=(20, 98, 30, 121), gap=0.8); m.scatter(["paper_1", "paper_2", "litter_3"], 16, area=(6, 97, 30, 121))
strips([(21, 104)], 1, 0); strips([(14, 114)], 1, 1); m.put("barrel_fire", 8.5, 106.5)
m.npc("returns", 12.2, 102.8, 2); m.note("fulfilment_return_slip", 13.2, 104); m.place("returns_desk", "Returns", 9.5, 103.5, 5, 4)

# ---------------------------------------------------------------- canteen: people used to eat here

for x in (9, 12, 15): m.put("stash_lockers", x, 127.5)
for x, y in ((11, 132), (11, 135.5), (16, 132), (16, 135.5)): m.put("bench_1", x, y); m.put("bench_1", x, y + 1.6)
m.put("halfway_table", 16, 132.8); m.note("fulfilment_cake_scanned", 16, 132.8)     # four seats and no cake
m.put("cinder_tvs", 7.2, 131, mirror=1); m.put("cooking_stove", 27, 128); m.put("trash_bags_4", 28.5, 137); m.put("trash_bags_1", 26.8, 137.5); m.put("crates_2", 8, 137.5)
strips([(13, 134)], 1, 0); strips([(25, 133)], 1, 1)
m.scatter(["litter_1", "litter_2", "paper_1", "blood_1", "crack_2"], 10, area=(6, 127, 30, 139)); m.place("canteen", "The break room", 7, 128, 22, 10)

# ---------------------------------------------------------------- control: where the floor was watched from

m.put("control_booth", 75, 29); m.put("altar_screen_2", 80.5, 26); shelf(2, 82.5, 33); shelf(2, 82.5, 36.5); m.put("stash_lockers", 73, 35, mirror=1)
m.put("pew_chairs_3", 79.5, 29.5)
m.put("server_rack_2", 83, 44); m.put("cable_3", 80, 43); m.put("cable_4", 78, 34)
strips([(79, 41)], 2, 0); strips([(77, 33)], 2, 1); m.scatter(["paper_1", "paper_3", "frost_1", "frost_2"], 10, area=(72, 25, 84, 49)); m.place("control", "Control", 73, 27, 10, 20)

# ---------------------------------------------------------------- the floor: 28 m of nothing to hide behind but four pillars

m.keep(75, 59, 99, 82)
new("shift_board", 87, 55.4) or racks((87,), 56, (1,)); racks((81,), 56, (1,)); racks((99,), 56, (1,)); racks_y(73, (64, 82), (2,))
m.kept[59 * 4:82 * 4, 75 * 4:99 * 4] = False
for x in (79, 95):
    for y in (62, 78): m.put("pillar_steel", x, y)
m.free([(87, 70), (87.1, 70)], 14)
strips([(77, 70), (99.5, 66)], 2, 0); strips([(87, 62), (87, 78)], 1, 0)
for x, y, k in ((87, 60, 1), (87, 81, 3), (76, 70, 4), (76, 64, 4), (76, 76, 4), (98, 64, 4), (98, 76, 4), (98, 70, 2)): m.put(f"floor_arrow_{k}", x, y)
for x in range(77, 98, 4): m.put("lane_yellow_1", x, 58.5); m.put("lane_yellow_1", x, 82.5)
for y in range(61, 82, 4): m.put("lane_yellow_2", 75, y, 1); m.put("lane_yellow_2", 99, y, 1)
m.put("fulfilment_cage", 100.5, 83.5); m.put("fulfilment_cage", 100.5, 82); stack(98, 84, 2, 1, ["pallet_1"]); belt([(74, 83.5), (83, 83.5)], still=(0, 1))
stack(98.5, 63.5, 2, 1, ["fulfilment_load_2"]); stack(75, 76, 2, 1, ["fulfilment_load_3", "pallet_1"], 1.25); m.put("parcels_3", 77, 80.5, quiet=True); m.put("parcels_1", 99.5, 78, quiet=True); m.put("fulfilment_cage", 75, 60)
m.scatter(["oil_1", "oil_2", "oil_3", "scorch_2", "blood_2", "tracks_2", "tracks_3"], 14, area=(74, 57, 100, 84))
for id, x, y in (("blood_3", 74.6, 51.6), ("tracks_2", 76, 53.6), ("blood_2", 75.4, 56.6), ("scorch_3", 93, 52), ("tracks_4", 92, 55.4)): m.put(id, x, y)     # what was dragged in through the doors
m.put("fulfilment_hand_truck", 73.4, 50.2); m.put("suitcases", 77, 49.9, quiet=True)
m.place("shift_floor", "The floor", 75, 58, 24, 24)

# ---------------------------------------------------------------- the cold hall: every compressor on the road

m.free([(93, 47), (93, 28), (105, 28), (105, 12)], 3.4); m.free([(105, 28), (105, 46), (111, 47)], 3.4)
for x in (92.5, 96.5, 100.5, 108.5, 112.5, 116.5): m.put("cooler_unit_1", x, 8)
for y in (12, 16, 20): m.put("cooler_unit_1", 91, y, mirror=1)
for id, x, y in (("cooler_unit_2", 101.8, 24.7), ("cooler_tarp", 108.6, 24.7), ("cooler_dead", 101.8, 31.7), ("cooler_unit_2", 108.6, 31.7)): m.put(id, x, y)     # the four chillers
for x0, nx in ((95.5, 7), (107.5, 9)):
    for y0 in (13, 18.5, 24, 31, 36.5, 42): stack(x0, y0, nx, 2, ["pallet_2", "pallet_3", "pallet_2", "fulfilment_load_5", "fulfilment_load_2", "fulfilment_load_2", "pallet_3", "fulfilment_load_1", "pallet_2"], 1.25, 0.12)
for x in (96, 99, 102): m.put("appliances_1", x, 46.5)
m.put("cooler_open", 118, 28.5)
strips([(105, 16), (105, 40), (113, 28.5), (98, 28.5)], 2, 0); strips([(93, 24), (117, 46)], 2, 1)
for x, y in ((92, 12), (100, 28), (108, 28), (116, 22), (116, 40), (104, 38), (98, 40), (106, 14)): m.fx("mist", x, y, 0.2, 5); m.fx("frost", x + 1, y, 0.1, 1.5)
m.scatter(["frost_1", "frost_2", "frost_3"], 40, area=(90, 7, 120, 49))
for x, y in ((92.8, 36), (107, 28.8), (118, 30.6), (114.5, 10.2), (96.5, 10.2), (93.2, 18)): m.lamp(x, y, 1.0, "#8fc4ff", 10, 1.0)
m.note("fulfilment_spare", 117.5, 43.5); m.place("cooler_hall", "The cold hall", 103, 26, 5, 5)

# ---------------------------------------------------------------- dock 4

m.put("loading_door", 120, 72, force=True); m.safe(108, 65, 12, 14)
m.put("container_3", 116.5, 85); m.put("container_6", 116.5, 58.5); m.put("forklift", 110.5, 80.5, mirror=1)
stack(109, 61.5, 2, 4, ["fulfilment_load_2", "pallet_2", "fulfilment_load_5"], 1.25); stack(109, 86, 3, 2, ["pallet_2", "pallet_3"], 1.25, 0.1); stack(114, 62, 4, 1, ["pallet_3"], 1.25)
shelf(2, 109, 71); m.put("crates_2", 110, 74); m.put("bench_1", 109.5, 76, mirror=1)
strips([(113, 72)], 2, 0); strips([(112, 60)], 2, 1); m.put("barrel_fire", 111.4, 76.8); m.lamp(124, 72, 4, "#8ea0b4", 11, 0.8)
for x in (112, 116): m.put("floor_arrow_1", x, 72)
m.npc("dock", 113.5, 74.5, 1); m.place("loading_door", "Dock 4", 112, 70, 5, 5)
m.scatter(["tracks_1", "tracks_4", "puddle_2", "frost_1", "oil_1"], 10, area=(108, 57, 120, 88))

# ---------------------------------------------------------------- what works here

def S(monster, x, y, w, h, count, pack, level, respawn=40): m.spawn(monster, x, y, w, h, count, (pack, pack), respawn, level and (level, min(level + 1, 17 if monster == "raker" else 19)))


S("tote", 23, 82, 7, 7, 3, 3, 13)                                                                                          # receiving
S("tote", 37, 74, 28, 10, 5, 3, 13); S("picker", 48, 57, 10, 14, 1, 1, 14); S("raker", 37, 74, 10, 8, 2, 1, 13)            # sorting
S("tote", 37, 92, 28, 11, 10, 5, 14, 30); S("tote", 37, 108, 28, 12, 10, 5, 14, 30); S("raker", 49, 108, 16, 12, 2, 2, 15)   # charging
S("raker", 20, 128, 8, 9, 2, 2, 14)                                                                                         # canteen
S("tote", 18, 33, 24, 14, 6, 3, 14); S("raker", 26, 10, 7, 6, 2, 2, 15); S("picker", 14, 21, 22, 10, 2, 1, 15)             # aisles
S("raker", 40, 14, 9, 4, 2, 2, 16); S("tote", 42, 15, 20, 4, 3, 3, 15); S("picker", 40, 21, 24, 10, 2, 1, 16); S("picker", 48, 33, 16, 14, 2, 1, 16)
S("picker", 76, 94, 20, 12, 3, 1, 16); S("tote", 74, 107, 26, 12, 6, 3, 15); S("raker", 92, 111, 15, 7, 2, 2, 16)           # packing
S("picker", 73, 30, 10, 17, 2, 1, 17); S("shiftlead", 84, 64, 8, 8, 1, 1, None, 600)                                        # control, the floor
S("picker", 92, 10, 12, 18, 3, 1, 18); S("picker", 106, 12, 13, 18, 3, 1, 18); S("raker", 92, 29, 27, 10, 2, 2, 17); S("tote", 94, 30, 24, 16, 8, 4, 18)  # cold hall

for id, x, y, want in (("parcels", 27, 70, "parcels"), ("parcels", 16.5, 11.5, "parcels"), ("still_belt", 56, 80.5, "fulfilment_belt"), ("fallen_rack", 17, 34, "rack"), ("parcels", 59, 24, "parcels"), ("fallen_rack", 47, 45, "rack"),
                       ("still_belt", 53, 112, "tote"), ("still_belt", 40, 108, "tote"), ("parcels", 101, 103, "parcels"), ("parcels", 95, 110, "parcels"), ("parcels", 22, 114, "parcels"), ("lost_cart", 21, 137, "fulfilment"), ("cooler", 118, 11.5, "cooler"),
                       ("cooler", 91.5, 37, "cooler"), ("cooler", 115, 47, "cooler"), ("gutted_fridge", 107, 28, "app"), ("lost_cart", 34, 11.5, "fulfilment"), ("cooler", 81, 47, "cooler")): m.node(id, x, y, want)

hang()
m.sky(ambient="#1b2450", key="#3f8486", fog="#133844", haze=0.42, dust=0.25, wind=[0.1, 0.05], wet=0.3, grade=["#040f24", "#58706f", "#f2fff4"], saturation=1.15, inside=True)
m.music, m.ambience = "fulfilment", ["fulfilment_a", "fulfilment_b"]
m.done()

"""Glasswood: ways through a wood that set hard, a clinic inside the glass, and the places where nothing glows."""
import math

import numpy as np
from kit import Map

m = Map("glasswood", "forest_floor", seed=23)
R = m.rng
X, Y = m._xy()

ROAD = [(0, 88), (28, 88), (46, 82), (60, 66), (76, 54), (92, 50)]
WAYS = [  # points, width
    ([(46, 82), (38, 66), (36, 44), (54, 32), (76, 38), (84, 48)], 4.5),
    ([(46, 84), (44, 102), (42, 116), (53, 132), (60, 149), (76, 158), (88, 164), (88, 176)], 4.5),
    ([(60, 148), (68, 144)], 4),
    ([(48, 84), (56, 98), (68, 106), (78, 96), (88, 100), (108, 95)], 4.5),
    ([(96, 52), (100, 72), (90, 86), (88, 100)], 4),
    ([(88, 100), (94, 122), (90, 140), (88, 158)], 4),
    ([(118, 44), (128, 42), (142, 42)], 5),
    ([(142, 48), (146, 66), (138, 78), (134, 88)], 4.5),
    ([(126, 88), (164, 88), (176, 88)], 6.5),
    ([(94, 122), (116, 118), (140, 128), (150, 112), (146, 90)], 4.5),
    ([(90, 142), (112, 146), (130, 138), (140, 128)], 4),
    ([(108, 95), (113, 82), (122, 74), (138, 77)], 4),
    ([(122, 74), (127, 88)], 4),
    ([(44, 122), (38, 138), (33, 150)], 2.6),
    ([(141, 136), (149, 146), (154, 153)], 2.6),
    ([(38, 66), (22, 58), (20, 74), (28, 86)], 3.5),
]
GLADES = {"meadow": (38, 42, 11), "chime": (41, 114, 11), "water": (88, 101, 12), "hollow": (116, 117, 10), "camp": (71, 142, 10), "cold": (140, 128, 11), "orchard": (142, 40, 17), "west": (30, 86, 7), "south": (88, 159, 8), "fork": (112, 146, 7), "nobody": (154, 153, 5.5), "hide": (32, 152, 6)}
DARK = [(70, 144, 21), (140, 128, 17)]
MILE = [(124, 88), (160, 88)]
ORCHARD = (142, 40)
GLASS, MOON = "#a4c3cc", "#8fb0bc"

d = m.near(ROAD) - 3.6
for w, width in WAYS: d = np.minimum(d, m.near(w) - width / 2)
wobble = m.noise(6)
for x, y, r in GLADES.values(): d = np.minimum(d, m.near([(x, y)]) - r * (1 + 0.14 * m.noise(8)))
d = np.minimum(d, m.near([(82, 45), (113, 43)]) - 11)
d = d + 0.7 * wobble                                 # below zero one walks, above it the wood stands
open_ = d < 0
dark = np.clip(1.4 - m.near(MILE) / 15, 0, 1)
for x, y, r in DARK: dark = np.maximum(dark, np.clip(1.4 - m.near([(x, y)]) / r, 0, 1))
lit = 1 - np.clip(dark * 1.6, 0, 1)
bright = np.clip(1.25 - m.near([(96, 42), ORCHARD]) / 70, 0, 1) * lit

def before(n):
    """Squares that stand between a way and the viewer, up to `n` along both axes. A thing hides 1.2 squares for each metre of its height."""
    a = np.zeros_like(open_)
    for k in range(1, n + 1): a[k:, k:] |= open_[:-k, :-k]
    return a & ~open_
front, screen, veil = before(6), before(9), before(14)
behind = np.zeros_like(open_)
for k in range(1, 9): behind[:-k, :-k] |= open_[k:, k:]
behind &= ~open_

# ---- ground

m.paint("moss_black", (m.noise(20) > 0.2) | (dark > 0.6))
m.paint("dirt", (d < -0.3) & (d > -3) & (dark < 0.9)); m.paint("dirt_dry", (d < -0.9) & (d > -3) & (dark < 0.6) & (m.noise(4) > -0.6));
vein = np.abs(m.noise(24, 2))
m.paint("glass_ground", (vein < 0.03 + 0.07 * bright) & (lit > 0.7) & (d > 0.2))  # the ways stay plain, so that one sees them and who walks there
for name in ("meadow", "chime", "hollow"): x, y, r = GLADES[name]; m.disc("glass_ground", x, y, r * 0.66, rough=0.2)
m.disc("moss_black", *ORCHARD, 17, rough=0.18); m.disc("glass_ground", *ORCHARD, 5.5, rough=0.3)
for q in ([(112, 43), (117, 44.6), (123, 43), (128, 41.4), (135, 40.6)], [(157, 41), (152, 42), (147, 40.6)], [(143, 55), (141, 50), (142.6, 45)]): m.paint("dirt", m.near(q) + 0.3 * m.noise(3) < 0.62, on=["moss_black", "forest_floor", "glass_ground"])  # somebody was dragged here
r = m.near([ORCHARD]) + 0.8 * m.noise(6)
for at, wide, much in [(7.6, 0.9, 0.0), (10.6, 0.7, 0.3), (13.8, 0.5, 0.6)]: m.paint("glass_ground", (np.abs(r - at) < wide) & (m.noise(4) > much))  # dust that lies in rings, thinner outward
x, y, r = GLADES["water"]; m.disc("glass_ground", x + 1, y + 2, 7.4, rough=0.2); m.disc("water", x + 1, y + 2, 5.6, rough=0.2)
m.paint("grass_dead", (d > 5.2 + 0.8 * m.noise(5)), on=["forest_floor", "moss_black", "dirt"]); m.solid("grass_dead")  # the undergrowth stops feet, not light
m.road(ROAD, 6.4, "asphalt_broken", broken=0.3, broken_material="moss_black", edge="gravel", line=None, free=0.75)
m.rect("concrete", 80, 47, 104, 57, on=["forest_floor", "moss_black", "dirt", "glass_ground"]); m.paint("asphalt_broken", m.box(80, 48, 100, 56))
m.paint("epoxy_floor", m.box(99, 35.4, 116, 46.6)); m.rect("epoxy_floor", 87.5, 32.5, 96.5, 39.5)
m.paint("glass_ground", m.box(80, 30, 120, 58) & (d > 0) & (m.noise(12) > 0.5))
m.paint("snow_ash", (X < 26) & (m.noise(7) > X / 26 - 0.6)); m.paint("gravel", (X < 14) & (m.noise(6) > 0.3))
m.paint("ash", (Y > 150) & (m.noise(7) > (170 - Y) / 14)); m.paint("asphalt_broken", (Y > 162) & (m.noise(5) > 0.4))
m.paint("cables_floor", (X > 154) & (np.abs(Y - 88) < 8 + 2 * m.noise(5)) & (m.noise(6) > (166 - X) / 9))

SOIL = ["forest_floor", "moss_black", "dirt", "dirt_dry", "gravel", "asphalt_broken"]
def frost(mask):
    """Hoarfrost, and round it a ring where only leaves and sticks are white."""
    ring = mask.copy()
    for _ in range(2): ring[1:] |= ring[:-1].copy(); ring[:-1] |= ring[1:].copy(); ring[:, 1:] |= ring[:, :-1].copy(); ring[:, :-1] |= ring[:, 1:].copy()
    m.paint("forest_frost_thin", ring & (m.noise(3) > -0.5), on=SOIL); m.paint("forest_frost", mask, on=[*SOIL, "forest_frost_thin"])
shade = np.zeros_like(open_)
for k in (1, 2): shade[k:, k:] |= ~open_[:-k, :-k]
frost(shade & (d < 0) & (dark < 0.35) & (m.noise(10) > 0.05) & (X > 18) & (m.near([GLADES["hollow"][:2]]) > 13) & (m.near([(108, 43)]) > 9))  # long and narrow, where the wood keeps the sun away
HOLES = [(129, 89), (141, 87), (153, 89.4), (71, 140.4), (136.4, 123)]  # in the crowns: moon on frost, and dark between
for q in HOLES: frost(m.near([q]) < 1.9 + 0.8 * m.noise(3))
m.free(ROAD, 4)
for w, width in WAYS: m.free(w, 3)

# ---- the road in

with m.at(38, 80):
    m.put("ambulance", 0, 0); m.put("suitcases", -4.4, -1.6); m.put("clinic_bed_1", -3.6, 2); m.put("paper_1", 1, 2.4); m.note("glasswood_leaflet_front", 1, 2.4); m.put("tracks_2", -7, 6.4); m.place("ambulance", "An ambulance", -2.5, 1, 5, 3.4)
m.put("car_wreck_1", 22, 83.4); m.put("ambulance_3", 21, 92); m.put("wall_stone_2", 14.6, 80.4); m.put("wall_stone_5", 14.6, 95.6, along="y"); m.put("road_sign_1", 26, 92.6); m.put("street_lamp_2", 34, 91.6); m.put("street_lamp_2", 49, 70.6); m.put("street_lamp_3", 71, 52)
m.put("car_wreck_3", 63.4, 69.6, along="y"); m.put("litter_10", 61, 72.4); m.put("litter_7", 66, 66.4); m.put("litter_9", 24.4, 85.6); m.put("traffic_light", 52.6, 84); m.put("glass_tree_10", 78.8, 46); m.put("glass_cluster_2", 29.4, 81.4)

for id, x, y, along in [("glass_cable", 52, 67.5, "x"), ("glass_cable", 43, 104, "x"), ("glass_cable", 74.6, 50, "x"), ("glass_car", 92, 55.5, "y"), ("glass_car", 66.5, 55.5, "x"), ("glass_fence", 83.4, 42.2, "x"), ("glass_fence", 28.6, 113.4, "y"), ("glass_fence", 118.6, 52, "x")]: m.put(id, x, y, along=along)  # beside lamps: dull glass needs a light from the side

# ---- the clinic, the desk, the ward

m.put("clinic_ruin_1", 92, 36); m.lamp(93.6, 34.6, 1.9, "#d3e4ee", 4, 1.1, "failing"); m.place("front_desk", "The front desk", 89, 35.8, 4, 3); m.note("glasswood_leaflet_inside", 95.5, 35.2); m.note("glasswood_leaflet_back", 88.5, 38.2); m.place("clinic", "Deferral, Clinic One", 82, 45, 14, 10)
m.put("clinic_sign", 88.4, 45); m.put("ambulance_2", 86, 58.8, along="x"); m.put("ambulance", 104, 54, along="x"); m.put("parking_1", 88, 53); m.put("parking_2", 93, 53); m.put("jersey_barrier_1", 79.4, 58, along="y"); m.put("pod_1", 99.4, 49.4, mirror=1)
m.put("clinic_ruin_2", 104, 33.4); m.put("glass_wall_2", 119.6, 37.6)
m.put("clinic_bed_1", 108.4, 36); m.put("clinic_bed_1", 111, 42.6, mirror=1)  # the second one was dragged towards the Orchard
m.put("sleeper_glass_1", 106.6, 42.4); m.put("shopping_cart", 101.4, 44.6); m.put("suitcases", 114, 47.6)
m.place("ward", "The ward", 103, 38, 5, 3); m.note("glasswood_pillow", 107.4, 37.2); m.note("glasswood_visiting", 110.4, 43.8); m.note("glasswood_night_check", 106.6, 34.3)
m.put("glass_cluster_1", 86, 33, quiet=True)


# ---- the Orchard

def spin(x, y, a, r): return x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))
m.kept |= (m.near([ORCHARD]) < 14.6).repeat(4, 0).repeat(4, 1)
for i in range(11):  # eleven roots, and what is at the end of each
    a = 14 + i * 360 / 11
    x, y = spin(*ORCHARD, a, 3.2 + 0.9 * (i % 2)); m.put(f"glass_root_{(3, 1, 3, 2, 3, 1)[i % 6]}", x, y, mirror=i // 2 % 2, force=True)
    x, y = spin(*ORCHARD, a + R.uniform(-9, 9), 6.2 + R.uniform(-0.4, 0.6))
    if i % 3: m.put(f"sticks_{1 + i % 3}", x, y, mirror=i % 2)
    x, y = spin(*ORCHARD, a, 16.2)
    if i % 3 != 1 and (d[int(y), int(x)] > -4 or i % 2): m.put(["sleeper_glass_2", "", "clinic_bed_6"][i % 3], x, y, quiet=True)
for u, v in [(1, 0), (0, 1), (-1, 0)]:  # three were dragged here in their pods
    m.put("pod_1", ORCHARD[0] + 15.8 * u + 1.4 * v, ORCHARD[1] + 15.8 * v + 1.4 * u, along="x" if u else "y", quiet=True)
for r, a, id, turn in [(16.6, 174, "glass_root_1", 0), (19.4, 169, "glass_root_3", 1), (22, 172, "sticks_2", 0), (15.6, 100, "glass_root_3", 0), (17.4, 106, "sticks_1", 1)]: m.put(id, *spin(*ORCHARD, a, r), mirror=turn, quiet=True)  # they come up again outside the clearing, the farthest on the way from the ward
m.lamp(ORCHARD[0] + 3.4, ORCHARD[1] + 3.4, 5.6, "#d6f4ea", 15, 1.3, "pulse")  # on the side of the viewer, so that the tree is lit
for id, x, y in [("suitcases", 121.6, 45.4), ("clinic_bed_1", 124.6, 39.4), ("sleeper_glass_1", 128.6, 47.4), ("suitcases", 126.8, 42.6)]: m.put(id, x, y, quiet=True)  # they walked here from the ward
m.place("orchard", "The Orchard", ORCHARD[0] - 5, ORCHARD[1] + 3, 10, 6)

# ---- the dark camp, and the other one

with m.at(71, 142):
    m.put("halfway_tarp_2", -3, -3.4); m.put("bedrolls_1", -4.4, -1.6); m.put("suitcases", -0.8, -4.4); m.put("log_3", 0.4, 3.8, along="x"); m.put("log_1", 5.6, 2, along="y"); m.put("crates_2", 5.4, -1.4); m.put("halfway_drums", -2, -7); m.put("stump_1", 0, 0.8)
    m.npc("ilse", 2, 0, facing=1); m.put("lamps_nineteen", 2.5, -5.5); m.note("glasswood_lamps", 3.9, -5.5); m.place("dark_camp", "A camp without a fire", -6, -5, 12, 11); m.safe(-8, -7, 18, 15)
with m.at(140, 126):
    m.put("van_wreck", -4, -4.6); m.put("bedrolls_1", -4.6, -1.8); m.put("street_lamp_3", -8, 4.6); m.put("generator_small", 4.4, -4.6, quiet=True); m.put("crates_5", 6.4, -2.6); m.put("log_3", 1, -7.4, along="x")
    for x, y in [(3, 6), (4.4, 7), (5.6, 5.8)]: m.put("relay_spool", x, y, quiet=True)
    m.place("cold_camp", "They put it out", -7, -6, 14, 13)

for x, y in [(61, 131), (149, 115), (137, 73)]: m.lamp(x, y, 6, MOON, 13, 0.6)  # one far light, so that trunks stand before it
for x, y in HOLES: m.lamp(x, y, *((4, MOON, 8, 1.1) if x == 71 else (5.4, MOON, 7, 0.45)))  # more of it for Ilse, who has no lamp and wants none

# ---- the dark mile and the gate of the Choir

for i, x in enumerate(range(132, 158, 8)): m.put(["street_lamp_2", "power_pole_1", "street_lamp_2", "speaker_pole"][i % 4], x, 83.2)
m.put("bus_wreck", 149.4, 80.6, along="x"); m.put("shopping_cart", 131, 91.8); m.put("car_wreck_6", 135.4, 92.6); m.put("suitcases", 151, 92.6);
m.place("dark_mile", "The dark mile", 126, 84.5, 26, 8)
m.put("choir_arch_2", 160, 88); m.put("cooling_tower", 164.6, 77.4); m.put("cooling_tower", 168.6, 79); m.put("cable_root_4", 157, 82.4); m.put("cable_root_3", 157.6, 94.4); m.put("cable_root_6", 163, 96.6); m.put("cable_root_3", 166, 98.6); m.put("server_fallen_2", 153, 97)
for x, y, i in [(155, 86, 1), (158, 90, 2), (163, 86, 5), (152, 88.6, 2), (166, 91, 1)]: m.put(f"cable_root_{i}", x, y)
m.lamp(162, 80.6, 3.2, "#ff3b2a", 9, 0.9, "pulse"); m.lamp(163, 95.4, 2.4, "#ff3b2a", 7, 0.7, "pulse"); m.place("choir_gate", "", 153, 84, 6, 8)
for i, x in enumerate(range(125, 151, 5)): m.put(["cable_root_1", "cable_root_5", "cable_root_2"][i % 3], x, 88 + 1.6 * math.sin(i * 1.7), force=True)  # in the dark one follows the cable

# ---- the pass to Cinder

m.put("jersey_barrier_2", 79.2, 168); m.put("jersey_barrier_3", 96.8, 168); m.put("chain_1", 98, 161); m.put("heap_wall_2", 73, 172, along="x"); m.put("heap_wall_2", 103, 172, along="x"); m.put("drums_2", 95.6, 163.4); m.put("road_sign_2", 95, 166)
m.put("barrel_fire", 82, 166.4); m.put("barrel_fire", 94.2, 168.8); m.lamp(78, 169, 3.6, "#ff6a2a", 9, 0.8, "fire"); m.fx("embers", 80, 169, 1); m.fx("embers", 97, 170, 1); m.lamp(99, 170, 3.6, "#ff6a2a", 9, 0.8, "fire")

# ---- small landmarks of the ways

for id, x, y in [("sleeper_glass_2", 46.4, 45.6), ("spore_vent", 44, 38.4), ("bones_3", 36, 45), ("spore_vent", 36, 110), ("sleeper_glass_1", 46, 109), ("fallen_trunk_1", 41, 121), ("pod_1", 112, 113), ("spore_vent", 121, 113.4), ("sleeper_glass_2", 110, 120), ("boulder_4", 111, 141.6), ("spore_vent", 95.6, 95.6), ("log_4", 96.4, 105), ("trailer", 17, 64), ("van_wreck", 100, 66), ("phone_booth", 64, 101), ("swing_set", 32, 118)]: m.put(id, x, y, quiet=True)
for id, x, y in [("glass_tree_9", 35, 40.6), ("glass_tree_9", 109.6, 110.4), ("glass_tree_10", 80.6, 93.8), ("glass_tree_11", 149, 150.4), ("glass_tree_11", 35, 107.6), ("glass_wall_6", 79.4, 154.4), ("glass_wall_6", 105, 140), ("glass_wall_5", 37.6, 77.4)]: m.put(id, x, y)  # the few with somebody in them
with m.at(154, 153):
    m.put("pod_2", 0.4, -4.4); m.put("sleeper_glass_2", 2.6, -2.4); m.put("suitcases", -3.6, -0.6); m.lamp(0, 0, 2.6, "#c9b8ff", 7, 0.9, "pulse"); m.place("nobody", "Nobody has been here", -4, -3, 8, 8)
with m.at(32, 152):
    m.put("shed_2", -3.6, -4.6); m.put("log_1", 3, 0.6, along="y"); m.put("bones_3", 0.4, 2); m.put("antenna_1", -4, -1); m.put("crates_2", -4.6, 1.6); m.place("hide", "Somebody watched from here", -4, -2, 8, 7)
m.place("chime", "Hold still", 33, 106, 16, 16); m.place("water", "Still water", 79, 92, 18, 18); m.place("meadow", "The meadow", 29, 33, 18, 18); m.place("hollow", "Somebody lay down here", 108, 109, 16, 16)
for q in m.places: a = q["area"]; m.keep(a[0], a[1], a[0] + a[2], a[1] + a[3])

# ---- what is worth taking, at the edges of the ways

def spot(id, x, y, want=None):
    """A node at the nearest place that is off the way and in reach."""
    for r in np.arange(0, 9, 0.8):
        for a in np.arange(0, 6.28, 0.6):
            u, v = x + r * math.cos(a), y + r * math.sin(a)
            if -2.6 < d[int(v), int(u)] < 0.4 and m.node(id, u, v, want=want, quiet=True): return
    m.warn(f"no room for {id} at {x}, {y}")
for x, y in [(30, 36), (46, 46), (33, 118), (50, 112), (80, 108), (97, 100), (121, 121), (109, 112), (124, 48), (148, 62), (66, 102), (92, 74), (157, 156), (152, 22), (35, 156), (60, 34), (155, 46), (130, 30), (76, 58)]: spot("glass_bloom", x, y)
for x, y in [(38, 60), (24, 60), (44, 96), (52, 128), (78, 152), (90, 132), (104, 120), (122, 142), (150, 120), (132, 124), (116, 80), (140, 74), (108, 90), (70, 40), (28, 149)]: spot("black_log", x, y)
for x, y, want in [(105, 45, "clinic_bed_3"), (110, 46, "clinic_bed_2"), (121, 47, "pod_2"), (90, 57, "clinic_bed_1"), (29, 82, "clinic_bed_2")]: spot("clinic_ward", x, y, want)

# ---- the ground of the clearings gives light of its own

for name, color, power in [("meadow", GLASS, 0.4), ("chime", GLASS, 0.55), ("hollow", GLASS, 0.25), ("water", GLASS, 0.5)]:
    x, y, r = GLADES[name]; m.lamp(x, y, 2.2, color, r * 1.15, power, "pulse"); m.fx("spores", x, y, 0.5, r * 0.6)
m.fx("mist", GLADES["water"][0] + 1, GLADES["water"][1] + 2, 0.2, 6)

# ---- one large light for each view, on the far side of the ways; all other glass is dull

hollow = m.near([GLADES["hollow"][:2]]) < 17
LIT = ("clinic_ruin", "glass_cluster_3", "glass_cluster_4", "glass_cluster_7", "lamps_nineteen")
lights = [(p[1], p[2]) for p in m.props if p[0].startswith(LIT)]
ys, xs = np.nonzero((d > 0.4) & (d < 2.4) & behind & (dark < 0.15) & ~hollow & (X > 18))
for i in R.permutation(len(xs)):
    x, y = xs[i] + 0.5, ys[i] + 0.5
    if min(math.hypot(x - u, y - v) for u, v in lights) > 19 and m.put(["glass_cluster_4", "glass_cluster_7", "glass_cluster_3"][len(lights) % 3], x, y, quiet=True): lights.append((x, y))
near_light = np.min([np.hypot(X - x, Y - y) for x, y in lights], axis=0) < 7

# ---- the wood

wood = d > 0.6
DEAD = [f"tree_dead_{i}" for i in range(1, 9)]
back = wood & ~front
m.edge(8)
glassy = np.clip(0.35 + 0.5 * m.noise(16) + 0.6 * bright, 0, 1) * lit
grove = back & (d > 1.4) & (d < 10) & (m.noise(11) > -0.3) & ~screen  # trees stand in groups, with dark wood between
m.scatter([f"glass_tree_{i}" for i in range(1, 9)], per100=1.1, mask=grove * glassy, gap=0.8, apart=10, same=26)
m.scatter(["glass_wall_1", "glass_wall_2", "glass_wall_3", "glass_wall_4"], per100=0.35, apart=22, mask=(wood & ~screen) * (d > 2.4) * (d < 10) * np.clip(bright * 1.6 + 0.4 * (m.noise(18) > 0.3), 0, 1) * lit, gap=0.1)
m.scatter(DEAD, per100=6.5, mask=wood & ~screen & (d < 14), gap=0.9, apart=2.2, same=6); m.scatter(["tree_dead_5", "tree_dead_7"], per100=1, mask=wood & screen & ~front, gap=0.9, apart=5)
THICK = [f"thicket_{i}" for i in range(1, 5)]
m.scatter(THICK, per100=5, mask=wood & ~screen & (d > 2) & (behind | ~veil), gap=0.0)
m.scatter(THICK, per100=0.8, mask=wood & veil & ~screen & ~behind, gap=0.4)
m.scatter(DEAD, per100=2, mask=wood & ~veil & (d >= 10), gap=0.4)
m.scatter(["log_4"], n=14, mask=wood & (d < 6), gap=0.3, apart=20); m.scatter(["log_3", "log_1", "log_2", "stump_2", "stump_1"], per100=6, mask=(screen | veil) & ~behind & (d > 0.9), gap=0.0)
m.scatter(["boulder_1", "boulder_2"], n=26, mask=(screen | veil) & ~behind & (d > 2), gap=0.4, apart=9)
m.scatter(["stump_1", "stump_2", "log_2"], per100=5, mask=screen & behind & (d > 0.9), gap=0.0)
m.scatter(["weeds_1", "weeds_2", "grass_tuft_5", "grass_tuft_6"], per100=14, on=["grass_dead"], mask=d < 12)
m.scatter(["glass_cluster_1", "glass_cluster_2", "glass_cluster_8"], per100=2.6, mask=wood * (d < 6) * glassy * near_light, gap=0.3, apart=4)
m.scatter(["clinic_bed_2", "clinic_bed_4", "clinic_bed_5", "clinic_bed_6", "shopping_cart", "suitcases"], n=16, mask=(d > -0.6) & (d < 1.6) & (dark < 0.4) & (m.near([(96, 42)]) < 74), gap=0.4, apart=13)  # what they carried out of the clinic
m.scatter(["fallen_trunk_1", "fallen_trunk_2"], n=17, mask=wood & (d < 3) & (dark < 0.15) & ~hollow, gap=0.4, apart=7)
m.scatter(["stump_1", "stump_2", "log_3"], n=33, mask=wood & (d < 3), gap=0.4, apart=5)

# ---- what grows underfoot

m.scatter(["glass_grass_1", "glass_grass_2", "glass_grass_3", "glass_grass_5"], per100=1.8, mask=(d > -1.2) * (d < 6) * lit * (0.25 + 0.75 * (m.noise(6) > 0)))
m.scatter(["glass_grass_4", "glass_cluster_5"], n=16, mask=(np.abs(d) < 3) * glassy, apart=9); m.scatter(["glass_root_1", "glass_root_3"], n=10, mask=(d > 0) * (d < 3) * glassy, apart=9)
ys, xs = np.nonzero((d > 1) & (d < 5) & behind & (dark < 0.5) & (m.near([(92, 36)]) > 13)); fog = []
for i in R.permutation(len(xs)):
    x, y = xs[i], ys[i]
    if len(fog) < 22 and min((math.hypot(x - u, y - v) for u, v in fog), default=99) > 15: m.fx("mist", x, y, 0.2, 5); fog.append((x, y))
m.scatter(["leaves_1", "leaves_2", "leaves_3", "sticks_1", "sticks_2", "sticks_3", "mushrooms_1", "mushrooms_2", "weeds_3", "weeds_6"], per100=1.6, mask=(d > -4) & (d < 5))
m.scatter(["grass_tuft_5", "grass_tuft_6", "weeds_1", "weeds_2"], per100=4, mask=(d > -2) * (d < 5) * dark)
m.scatter(["bones_1", "bones_2", "rubble_2"], n=20, mask=open_); m.scatter(["crack_1", "crack_3"], n=14, on=["asphalt_broken", "concrete", "epoxy_floor"], mask=open_, apart=6)

# ---- who walks here

def level(monster, x, y, w, h):
    """Two levels that rise with the way from Saint Relay."""
    u, v = x + w / 2, y + h / 2; low, high = m.known["monsters"][monster]["level"] if monster in m.known.get("monsters", {}) else (20, 26)
    n = 19.4 + math.hypot(u - 12, v - 88) / 25
    n = min(max(round(n), low, 20), min(high, 26) - 1); return n, n + 1

for area, n, pack in [((28, 32, 22, 20), 7, (2, 4)), ((32, 104, 20, 20), 7, (2, 4)), ((78, 90, 22, 22), 7, (2, 4)), ((56, 32, 24, 12), 4, (2, 2)), ((106, 108, 20, 18), 5, (2, 3)), ((18, 52, 20, 15), 4, (2, 2)), ((96, 60, 12, 24), 3, (1, 2))]: m.spawn("glassdeer", *area, count=n, pack=pack, respawn=80, level=level("glassdeer", *area))
for area, n, pack in [((98, 35, 20, 14), 8, (2, 4)), ((80, 46, 20, 12), 5, (1, 3)), ((108, 110, 18, 16), 5, (1, 3)), ((56, 56, 22, 16), 4, (1, 2)), ((130, 54, 16, 20), 5, (1, 3)), ((89, 114, 10, 26), 4, (1, 2)), ((52, 92, 24, 16), 4, (1, 2)), ((36, 46, 10, 20), 3, (1, 2)), ((104, 140, 22, 10), 4, (1, 2)), ((104, 86, 18, 14), 3, (1, 2))]: m.spawn("bloomed", *area, count=n, pack=pack, respawn=70, level=level("bloomed", *area))
for area, n, pack in [((122, 83, 22, 10), 8, (2, 3)), ((131, 119, 18, 18), 8, (3, 4)), ((142, 104, 10, 14), 4, (2, 2)), ((114, 130, 20, 14), 4, (2, 2)), ((42, 124, 14, 12), 3, (1, 2)), ((108, 72, 24, 12), 4, (2, 2))]: m.spawn("unlit", *area, count=n, pack=pack, respawn=75, level=level("unlit", *area))
m.spawn("orchard", ORCHARD[0] - 1, ORCHARD[1] - 1, 2, 2, count=1, respawn=900)

# ---- small lights with a reason

m.put("candles_led_1", 18.8, 94); m.lamp(18.8, 94.2, 1.2, "#ffb25e", 5, 0.6, "fire")  # somebody left them at the cab of the burnt ambulance
for i, x, y in [(1, 68, 101.5), (2, 87.5, 140), (8, 119, 73.5)]: m.put(f"glass_cluster_{i}", x, y); m.lamp(x + 0.6, y + 0.6, 0.9, GLASS, 6, 0.45, "pulse")  # bends with 27 to 33 m of dark way and no large light within 18 m

m.sky(ambient="#566888", key="#dde2cc", fog="#2a3a40", haze=0.5, dust=0.2, wind=[0.3, 0.2], wet=0.12, grade=["#080512", "#666c78", "#dafff6"], saturation=1.18)
m.music, m.ambience = "glasswood", ["glasswood_a", "glasswood_b"]
m.done()

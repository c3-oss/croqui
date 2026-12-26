"""The White: a salt flat, a road of dead trucks, and a field of mirrors round one tower."""
import math

import numpy as np
from kit import Map

m = Map("white", "salt", seed=16)
R = m.rng
TOWER = (108, 64)
ROAD = [(0, 96), (36, 96), (50, 104), (58, 120), (70, 138), (142, 138), (160, 122), (170, 104), (178, 96), (192, 96)]
AVENUES = [[(104, 132), (106, 118), (108, 64)], [(47, 100), (60, 84), (108, 64)], [(108, 64), (150, 78), (168, 90)], [(108, 64), (124, 22), (150, 16)]]
RIDGES = {8: "salt_ridge_1", 10: "salt_ridge_2", 5: "salt_ridge_3", 12: "salt_ridge_4"}

EMPTY = np.zeros_like(m.full)

def lay(id, x, y, along):
    """Puts a bank of salt that may run into the next one, but never into a way."""
    full, m.full = m.full, EMPTY; mirror = int((m.size(id)[2] >= m.size(id)[3]) != (along == "x")); ok = m.fits(id, x, y, mirror); m.full = full
    return ok and m.put(id, x, y, mirror, force=True)
def spot(id, x, y, want=None):
    """A node at the nearest free place."""
    for r in np.arange(0, 8, 0.7):
        for a in np.arange(0, 6.28, 0.6):
            if m.node(id, x + r * math.cos(a), y + r * math.sin(a), want=want, quiet=True): return
    m.warn(f"no room for {id} at {x}, {y}")

far = m.near([TOWER])
X, Y = m._xy()

# ---- ground

streak = m.noise(26) + 0.5 * np.sin((X * 0.25 + Y) / 5 + 3 * m.noise(40))
m.paint("salt_cracked", streak > 0.45)
m.paint("brine_crust", (m.noise(18) > 0.75) & (Y > 100))
m.paint("dust", (m.noise(14) > 0.95) & (X < 90))
shore = 175 + 4 * m.noise(22) - 7 * np.exp(-((X - 44) / 16) ** 2)
m.paint("brine_crust", Y > shore - 6 + 2 * m.noise(4))
m.paint("water", Y > shore)
m.paint("deep_water", Y > shore + 3.5)
stone = (X - 167) / 12 + (Y - 96) / 120 + 0.7 * m.noise(14)
m.paint("gravel", stone > 0.9)
m.paint("rock_ridge", stone > 1.35)
m.paint("snow_ash", (stone > 1.2) & (m.noise(9) > 0.35))

for r in (23.2, 39.2, 56):
    m.paint("gravel", (np.abs(far - r) < 1.1) & (m.noise(16) > -0.8))
m.disc("salt_cracked", *TOWER, 18.5, rough=0.05)
m.disc("concrete", *TOWER, 14, rough=0.06)
m.disc("brine_crust", TOWER[0] + 2, TOWER[1] + 2, 8, rough=0.15)
for a in AVENUES: m.road(a, 4, "concrete", broken=0.45, broken_material="gravel", line=None, free=1.1)
m.road(ROAD, 8, "asphalt_broken", broken=0.4, broken_material="salt_cracked", edge="gravel", line="lane_white", gaps=0.6, free=0.55)
m.paint("salt", (m.noise(9) > 0.85) & (m.near(ROAD) < 6))

# ---- the way in, the way out

m.put("sodium_lamp_1", 9, 88.5); m.put("bollard_1", 13, 89.5); m.put("rope_1", 10.5, 104); m.put("container_4", 18, 86.5, along="x")
m.put("road_sign_3", 24, 91)
for x, y in [(28, 87), (59, 96)]: m.put("pylon_white", x, y)

with m.at(39, 90):
    m.put("truck_salt", 0, 0, along="x"); m.put("salt_ridge_3", 0.5, -3.2, along="x"); m.put("barrels_blue_3", -5, 0.6); m.put("suitcases", 1, 2.4); m.put("windsock", 6.4, -1)
    m.put("tracks_1", -8, 5); m.put("tracks_3", 2, 6); m.put("tires_1", 4.8, 1.4)
m.place("truck_stop", "The last truck", 34, 91.5, 10, 11); m.note("white_truck", 40.8, 91.2); m.note("white_receipt_truck", 42.6, 89.8)

m.put("relay_lamp", 179, 90); m.note("white_card_lamp", 179, 90); m.put("cable_rags_2", 173, 96, force=True); m.put("cable_rags_3", 176, 103); m.put("road_sign_1", 171, 88)
m.put("boulder_4", 183.5, 86); m.put("boulder_3", 183.5, 106); m.put("antenna_1", 180, 104)
m.place("relay_road", "", 162, 90, 8, 16)

# ---- the convoy

m.keep(66, 135.4, 146, 141.5)
for id, x, y in [("truck_salt", 75, 133.4), ("trailer", 84.4, 133), ("truck_salt", 94, 133.6), ("truck_salt", 111, 133.1), ("van_wreck", 118.4, 133.8), ("truck_wreck", 126, 133), ("trailer", 135.8, 133.4)]: m.put(id, x, y, along="x")
m.put("bus_wreck", 149.6, 145.6, along="x"); m.put("truck_salt", 56, 131, along="y")
for x, y in [(76, 129.8), (112, 129.6), (133, 129.8)]: m.put("salt_ridge_1", x, y, along="x")
for id, x, y in [("suitcases", 93, 143.5), ("crates_1", 99.2, 134), ("suitcases", 121.8, 130.6), ("shopping_cart", 116, 143), ("tires_2", 128, 143.4), ("car_wreck_2", 101, 144.6), ("car_wreck_5", 122, 145.8), ("jersey_barrier_1", 144, 143.4)]: m.put(id, x, y)
for i, x, y in [(1, 97, 135.2), (2, 114, 134.8), (1, 129, 134.6)]: m.put(f"rust_stain_{i}", x, y)
for i, x, y in [(11, 81.6, 136.4), (7, 88.4, 135.6), (10, 104.6, 134.4), (8, 122.6, 136), (12, 131.4, 135.8), (9, 143.4, 146.2)]: m.put(f"litter_{i}", x, y)
for x in range(74, 142, 9): m.put(f"tracks_{R.integers(1, 5)}", x, 139 + R.uniform(-1, 1), mirror=0); m.put(f"paper_{R.integers(1, 4)}", x + 3, 136 + R.uniform(-1, 6))

with m.at(79, 152):  # the post where things are written off
    m.put("survey_pole", 0, 0); m.lamp(0, 0, 2.6, "#eef4ff", 10, 1.4, "strobe"); m.keep(-2.5, -2.5, 2.5, 2.5)
    for x, y in [(1, 1.4), (-1.5, 0.6), (0.8, -1.2)]: m.put(f"paper_{R.integers(1, 4)}", x, y)
    m.put("car_wreck_5", -7, -2); m.put("car_wreck_3", -7, 1.8); m.put("van_wreck", 7.4, 0.5); m.put("trailer", 2.4, -7.4, along="x"); m.put("appliances_2", 3.6, -3.6)
    m.put("chalk_1", -7, 4); m.put("chalk_3", 6, 0.6); m.put("chalk_2", 0, 3.4)
m.place("claims_post", "A steel post", 77, 150, 4, 4)

# ---- the line: poles with rags that lead over the open salt to Saint Relay, each in sight of the next

LINE = [(50, 100), (63, 105.4), (77, 109), (91, 111), (105, 112), (119, 111.4), (133, 109), (147, 105), (160, 100)]
m.free(LINE, 3)
for i, (x, y) in enumerate(LINE): m.put("cable_rags_4" if i % 2 else "cable_rags_3", x, y - 1.2, force=True); m.put(f"tracks_{1 + i % 2 * 2}", x + 6, y + 1.5, mirror=0)
m.put("suitcases", 64.6, 108.4); m.put("paper_1", 66, 107); m.put("paper_3", 68.4, 109.4)
m.put("bench_1", 91.4, 114.6, along="x"); m.put("scorch_2", 91.2, 112.6); m.put("bones_1", 92.4, 113.4); m.keep(89, 113, 97.5, 121)  # somebody sat and watched the tower
m.put("phone_booth", 110.4, 115.6); m.keep(109, 116.2, 112, 118)
m.put("bedrolls_2", 121.6, 114); m.put("candles_led_1", 119.6, 113.6); m.put("cow_salt_2", 134.6, 112.6); m.put("ribcage", 137.4, 111)
m.put("relay_listener", 148.6, 108.2); m.put("relay_crates", 151.4, 107.4)
for (x0, y0), (x1, y1) in zip(LINE, LINE[1:]):  # nothing tall between the line and the viewer
    for i in range(8):
        for k in range(6): x, y = x0 + (x1 - x0) * i / 8 + k, y0 + (y1 - y0) * i / 8 + k; m.keep(x - 1.5, y - 1.5, x + 1.5, y + 1.5)
m.place("the_line", "Follow the rags", 47, 97, 6, 7)

# ---- the herder

with m.at(34, 148):
    m.put("truck_salt", -1, -6.2, along="x"); m.put("salt_ridge_2", 0, -9.4, along="x"); m.put("salt_ridge_4", -9, 0, along="y"); m.put("halfway_tarp_1", -2, -2.6)
    m.put("bedrolls_2", -4.6, -2.6); m.put("barrel_fire", 1.4, -0.6); m.put("crates_2", 3.2, -3.4); m.put("bench_1", 1.6, 1.8, along="x"); m.put("barrels_blue_1", 5, -4.6)
    m.npc("tomas", 0, 0.4, facing=1)
    m.row(["fence_wire_1"], (7, 2), (19, 2)); m.row(["fence_wire_2"], (7, 2.4), (7, 14.4), holes=[(4, 8)]); m.row(["fence_wire_2"], (19, 2.4), (19, 14.4)); m.row(["fence_wire_1"], (7, 14.4), (19, 14.4))
    m.put("cow_salt_1", 10.5, 6); m.put("cow_salt_2", 14.8, 9.8); m.put("cow_salt_1", 15, 5, mirror=1); m.put("bathtub", 11, 11.6)
    m.note("white_tag", 5.4, 3.6); m.place("herder_camp", "The herder's camp", -7, -5, 14, 13); m.safe(-8, -8, 28, 24)
    m.lamp(-2, -2.6, 2.1, "#ffb066", 7, 0.9)

# ---- the brine pans and the works

for i, x0 in enumerate((95, 109, 123, 137)):
    for j, y0 in enumerate((151, 162)):
        dry = (i + j) % 3 == 1
        m.paint("brine_crust", m.box(x0 - 0.5, y0 - 0.5, x0 + 11.5, y0 + 8.5)); m.paint("salt_cracked" if dry else "water", m.box(x0 + 0.7, y0 + 0.7, x0 + 10.3, y0 + 7.3))
        for x, y in [(x0 - 0.6, y0 - 0.6), (x0 + 11, y0 + 8)]: m.put("salt_crystal_4", x + R.uniform(-1, 1), y)
m.put("pump_jack", 107.8, 165.6, along="y"); m.put("pump_jack", 135.8, 154.6, along="y"); m.put("pump_jack", 121.8, 166.4, along="y")
m.row(["pipe_white_1", "pipe_white_1", "pipe_white_3"], (95, 149.4), (150, 149.4), holes=[(9, 13), (25, 30), (39, 43)])
m.place("brine_pans", "The brine pans", 107, 159, 5, 4); m.put("road_sign_4", 106.6, 157.4); m.note("white_water", 106.6, 157.4)
with m.at(158, 150):
    m.put("silo", 0, -4); m.put("silo", 5.2, -4.4); m.put("conveyor_salt", 1, 1.5, along="x"); m.put("control_hut", -4.6, 8.6); m.put("salt_ridge_3", 12, 2.2); m.put("salt_ridge_2", 6.4, 7.2, along="x"); m.put("barrels_blue_2", -1, 7.4); m.put("bulldozer_salt", 1.5, 13, along="x")
    m.put("litter_12", 3.4, 5.2); m.put("litter_8", -5, 4.6)
    m.place("salt_works", "The salt works", -8, -2, 18, 16)

# ---- huts

with m.at(98, 128):
    m.put("control_hut", 0, 0); m.put("barrels_blue_3", -3.4, 1.4); m.put("windsock", -4, -2); m.lamp(3, 2.4, 2.2, "#ffd9a0", 6, 0.8)
    m.place("hut_two", "Control hut 2", -5, 1.8, 12, 5)
with m.at(49, 86):
    m.put("control_hut", 0, -2); m.put("generator_small", 3.6, -2); m.put("crates_2", -3.4, -1.4); m.place("hut_one", "Control hut 1", -4, 0, 9, 6); m.lamp(0, 0.8, 2.3, "#ffd9a0", 7, 0.8)
with m.at(166, 80):
    m.put("control_hut", 0, 0); m.put("car_wreck_1", -6.4, -1.6, along="y"); m.put("bench_1", 1, 2.6, along="x"); m.note("white_hut", 2.3, 2.2); m.place("hut_three", "Control hut 3", -4, 2, 10, 6); m.safe(-5, 1.8, 12, 8); m.lamp(0, 2.8, 2.3, "#ffd9a0", 7, 0.9)

with m.at(178, 132):  # the last one who tried to climb out with a cargo
    m.put("truck_wreck", -4, 0, along="x"); m.put("relay_crates", 1.6, 2.6); m.put("antenna_1", 2.4, -2.6); m.put("suitcases", -2, 3)
for x, y in [(134, 14), (150, 134), (184, 124)]: m.put("windsock" if x < 140 else "pylon_white", x, y, quiet=True)

# ---- a ship with no water

with m.at(38, 30):
    m.put("hull_2", 0, -4, along="x"); m.put("anchor", 13.5, -6); m.put("chain_1", 12, -1.6); m.put("ribcage", -4, 3.6); m.put("ribcage", 4, 5.4, mirror=1); m.put("cow_salt_2", 0, 3); m.put("cow_salt_1", -8, 4.6)
    m.lamp(-9, 0.4, 3.4, "#4dffa0", 8, 0.9, "failing"); m.lamp(9, -0.6, 3.4, "#ff3a24", 5, 0.4, "failing")
    m.place("dry_ship", "Forty kilometers from the water", -14, 1, 28, 9); m.keep(-14, 1, 14, 12)
with m.at(26, 46):
    m.put("survey_pole", 0, 0); m.lamp(0, 0, 2.2, "#ffb54a", 4, 0.7, "failing"); m.keep(-2, -2, 2, 2); m.place("pole_one", "", -2, -2, 4, 4)
with m.at(172, 26):
    m.put("survey_pole", 0, 0); m.lamp(0, 0, 2.2, "#ffb54a", 4, 0.7, "failing"); m.keep(-2, -2, 2, 2); m.place("pole_two", "", -2, -2, 4, 4); m.note("white_pole", 0, 0)
with m.at(172, 164):
    m.put("survey_pole", 0, 0); m.lamp(0, 0, 2.2, "#ffb54a", 4, 0.7, "failing"); m.keep(-2, -2, 2, 2); m.place("pole_three", "", -2, -2, 4, 4)

# ---- the combs: crests of salt across the wind

LONG = {1: 7.4, 2: 9.2, 3: 4.8, 4: 11, 5: 11.8, 6: 10}
for i, (x0, comb) in enumerate([(18, (5, 3, 0, 6)), (34.5, (1, 0, 4, 0, 3)), (51, (6, 0, 5))]):  # 0 is a way through
    y, phase = 50.0 + 3 * (i % 2), 1.9 * i
    for n in comb:
        if n: lay(f"salt_ridge_{n}", x0 + 3 * math.sin(y / 9 + phase), y + LONG[n] / 2, "y")
        y += LONG.get(n, 5.4)
for x, y, n in [(26, 56, 8), (27.2, 77.5, 8), (42.4, 52.5, 5), (43.4, 61, 8), (41.6, 78, 5)]: lay(RIDGES[n], x, y, "x")  # every second one lies across
with m.at(26.6, 66.5):  # and one was dug through, until the machine stopped
    m.put("bulldozer_salt", 0, 0); m.put("salt_ridge_3", -3.4, 3.6, along="x"); m.put("salt_crystal_3", 3.4, 2.8); m.put("tracks_3", 1.6, -3.4, mirror=0); m.keep(-4, -5, 5, 5)
m.place("combs", "The combs", 16, 52, 29, 30)

# ---- the yard of broken mirrors

m.put("heliostat_2", 161.4, 38.6)  # the last whole one, and what is left of the others on both sides of a lane
for i, x, y, turn in [(3, 168.4, 40.2, 0), (5, 175, 38.8, 0), (4, 178.8, 50.6, 0), (3, 169.6, 51.6, 1)]: m.put(f"heliostat_broken_{i}", x, y, mirror=turn)
m.fx("glints", 175, 38.8, 0.4, 1.2); m.keep(157, 42.4, 183, 48.4)
for x, y in [(163, 20), (185, 31), (154, 93)]: m.put("pylon_white", x, y)
m.put("forklift", 168, 57); m.put("crates_3", 165, 33); m.put("trailer", 174, 34, along="x"); m.put("excavator", 168, 15, along="x")
m.place("mirror_yard", "Spares", 158, 36, 24, 20)

# ---- the mirror field

def spin(x, y, a, r): return x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))
def ring(r, step, inner, lack=0.07):
    """Mirrors on a circle, with some gone and some broken. Towards the viewer and away from them only the ring that stands behind its lane is there."""
    n = int(2 * math.pi * r / step); shift = R.uniform(0, 360 / n)
    for i in range(n):
        x, y = spin(*TOWER, shift + 360 * i / n, r + R.uniform(-0.25, 0.25))
        if not (1 < x < 190 and 1 < y < 129) or R.random() < lack: continue
        side = ((x - TOWER[0]) + (y - TOWER[1])) / r / math.sqrt(2)
        if side > 0.5 and (not inner or r < 30 or i % 2) or side < -0.5 and inner or abs(side) < 0.4 and i % 2: continue
        if math.hypot(x - 170, y - 46) < 20: continue  # the yard of the spares has its own
        id = f"heliostat_broken_{R.integers(1, 3)}" if R.random() < 0.05 + 0.10 * (x > 146) else f"heliostat_{R.integers(1, 4)}"
        m.put(id, x, y, quiet=True, gap=0.6)
def berm(r, holes):
    """A bank of salt on a circle. `holes` are (angle, metres)."""
    a = 0.0
    while a < 360:
        hole = next((h for h in holes if abs((a - h[0] + 180) % 360 - 180) < math.degrees(h[1] / 2 / r)), None)
        c, d = abs(math.cos(math.radians(a))), abs(math.sin(math.radians(a))); length = 6.6 if max(c, d) > 0.95 else 3.0
        if not hole:
            x, y = spin(*TOWER, a, r)
            if x > 12 and y > 12: lay("salt_ridge_1" if length > 6 else R.choice(["salt_ridge_3", "salt_ridge_3", "salt_crystal_3"]), x, y, "x" if d > c else "y")
        a += math.degrees(length / r)
m.keep(TOWER[0] - 6, TOWER[1] - 6, TOWER[0] + 6, TOWER[1] + 6)
m.put("mirror_tower_base", *TOWER, force=True); m.put("salt_drift_1", TOWER[0] + 2.6, TOWER[1] + 4.6, force=True); m.put("salt_drift_2", TOWER[0] + 4.6, TOWER[1] - 1.4, force=True)
for x, y in [(-7.6, 7.6), (7.6, -7.6)]: m.put("survey_pole", TOWER[0] + x, TOWER[1] + y); m.lamp(TOWER[0] + x, TOWER[1] + y, 2.4, "#ff3a24", 8, 1.0, "beacon")
m.kept |= (far < 18.6).repeat(4, 0).repeat(4, 1)
berm(31, [(20, 9), (75, 8), (160, 9), (222, 8), (290, 9)])
berm(48, [(17, 9), (52, 9), (92, 9), (128, 9), (163, 9), (200, 9), (292, 10), (335, 9)])
for r, step, inner in [(20.3, 5.2, 1), (26.2, 5.4, 0), (36, 5.4, 1), (42.2, 5.6, 0), (53, 5.8, 1), (59, 6, 0), (68, 6.4, 0), (79, 6.8, 0)]:
    if r < 60: ring(r, step, inner)
    else:  # further out only to the north, where they go on into the haze
        n = int(2 * math.pi * r / step)
        for i in range(n):
            x, y = spin(*TOWER, 360 * i / n, r)
            if 1 < y < 40 and 60 < x < 162 and R.random() < 0.9: m.put(f"heliostat_{R.integers(1, 4)}", x, y, quiet=True, gap=0.6)
for a in range(0, 360, 24): x, y = spin(*TOWER, a + R.uniform(-6, 6), R.uniform(8, 15)); m.put(f"scorch_{R.integers(1, 5)}", x, y)
for a in range(10, 360, 40): x, y = spin(*TOWER, a, 11); m.put(f"cable_{R.integers(1, 4)}", x, y)
m.place("mirror_tower", "Noon", TOWER[0] - 7, TOWER[1] + 4.5, 14, 4)
m.place("mirror_field", "The mirror field", 64, 30, 88, 90)

for q in m.places:
    x, y, w, h = q["area"]
    if w * h < 200: m.keep(x, y, x + w, y + h)

for id, x, y, *_ in list(m.props):
    if id == "pylon_white": m.put("salt_drift_3", x, y, force=True)
    elif id == "silo": m.put("salt_drift_4", x + 1.6, y + 1.9, force=True)
    elif id == "control_hut": m.put("salt_drift_4", x - 1.6, y + 2, mirror=1, force=True)

# ---- the rim

def crest(axis, at, wave, a, b, ids, skip=()):
    p = a
    while p < b:
        id = ids[R.integers(len(ids))]; s = m.size(id); long = max(s[2] - s[0], s[3] - s[1]); off = at + wave * math.sin(p / 13) + R.uniform(-0.6, 0.6)
        if not any(u - 0.5 < p + long and p < v for u, v in skip): lay(id, *((off, p + long / 2) if axis == "y" else (p + long / 2, off)), axis)
        p += long * R.uniform(0.78, 0.92)
m.edge(8)
TALL = ["salt_ridge_4", "salt_ridge_2", "salt_ridge_4", "salt_ridge_1"]
crest("y", 9.5, 1.8, 2, 176, TALL, [(84, 107)]); crest("y", 3.5, 1.2, 0, 186, TALL, [(88, 104)])
crest("x", 9, 0.4, 14, 62, TALL); crest("x", 3, 1.0, 4, 60, TALL)
m.row(["pipe_white_1"], (60, 9), (162, 9)); crest("x", 8.6, 1.0, 162, 186, ["boulder_4", "boulder_3", "salt_ridge_2"])
m.scatter(["boulder_4", "boulder_3", "boulder_2"], per100=9, area=(181, 6, 187, 178), gap=0.1); m.scatter(["rock_8", "boulder_1", "rock_7"], per100=8, area=(180, 6, 185, 178))

# ---- what is worth bending down for

NODES = {
    "salt_crystals": [(24, 106), (52, 128), (18, 124), (50, 168), (22, 166), (66, 150), (84, 166), (152, 148), (166, 158), (21, 62), (30, 68), (39, 58), (62, 16), (150, 166), (88, 122), (132, 17), (160, 134), (174, 138)],
    "broken_mirror": [(84, 40), (74, 62), (84, 92), (122, 106), (140, 92), (146, 58), (134, 36), (96, 26), (172, 36), (163.5, 52), (152, 118), (60, 46), (100, 98), (154, 98)],
    "brine_pool": [(100.5, 155), (128.5, 155), (100.5, 166), (114.5, 166), (142.5, 166), (66, 168), (62, 124)],
    "salted_carcass": [(12.5, 134), (30, 128), (52, 158), (16, 170), (70, 164), (30, 35), (47, 37), (74, 116), (158, 166)],
}
for kind, spots in NODES.items():
    for i, (x, y) in enumerate(spots): spot(kind, x, y, f"heliostat_broken_{[4, 5, 3, 1, 2][i % 5]}" if kind == "broken_mirror" else None)

# ---- what lies about

open_salt = (far > 62) & (m.near(ROAD) > 6)
m.scatter(["salt_ridge_1", "salt_ridge_3", "salt_ridge_2"], n=16, mask=open_salt & (X < 156) & (Y < 172), gap=4, apart=13, off=["water", "deep_water"])
m.scatter(["salt_crystal_1", "salt_crystal_2", "salt_crystal_3", "salt_crystal_4"], n=80, mask=open_salt & (m.noise(12) > 0.55), gap=0.7, off=["water", "deep_water", "rock_ridge"])
m.scatter(["salt_crystal_4", "salt_crystal_2"], n=60, mask=np.abs(Y - shore + 1) < 2.5)
m.scatter(["ribcage", "bones_1", "bones_2", "bones_3", "bones_1"], n=34, mask=open_salt & (X < 80) & (Y > 100), gap=0.8, apart=5, off=["water", "deep_water"])
m.scatter(["boulder_1", "boulder_2", "rock_8", "rock_6", "boulder_3"], n=60, on=["rock_ridge", "gravel"], mask=(X > 150) & (m.noise(10) > 0.1), gap=1.4)
m.scatter(["rock_1", "rock_2", "rock_3", "pebbles_1", "pebbles_2", "pebbles_3"], per100=2.5, on=["rock_ridge", "gravel"], mask=X > 140)
m.scatter([f"crack_{i}" for i in range(1, 6)], per100=0.5, on=["salt", "salt_cracked", "asphalt_broken", "concrete"])
m.scatter(["gravel_spill_1", "gravel_spill_2", "gravel_spill_3"], per100=0.8, on=["gravel", "concrete", "asphalt_broken"])

# ---- what walks

def level(monster, x, y, w, h):
    """Two levels that rise with the way from Tether, and once more towards the tower."""
    u, v = x + w / 2, y + h / 2; low, high = m.known["monsters"][monster]["level"] if monster in m.known.get("monsters", {}) else (16, 22)
    n = 15.3 + math.hypot(u - 12, v - 96) / 38 + 2 * max(0, 1 - math.hypot(u - TOWER[0], v - TOWER[1]) / 60)
    n = min(max(round(n), low, 16), min(high, 22) - 1); return n, n + 1

for area, n, pack in [((14, 118, 30, 13), 10, (4, 6)), ((10, 164, 28, 9), 6, (5, 6)), ((58, 146, 13, 24), 8, (3, 5)), ((60, 106, 24, 12), 6, (5, 6)), ((146, 156, 26, 18), 9, (4, 5)), ((18, 34, 38, 10), 8, (4, 5)), ((60, 14, 26, 14), 5, (4, 5))]: m.spawn("bleached", *area, count=n, pack=pack, respawn=70, level=level("bleached", *area))
for area, n in [((14, 50, 40, 24), 6), ((62, 28, 22, 38), 5), ((62, 74, 26, 30), 4), ((90, 104, 40, 18), 4), ((132, 74, 26, 30), 4), ((130, 24, 22, 40), 5), ((92, 12, 34, 20), 4), ((92, 150, 56, 24), 5), ((148, 112, 14, 22), 2)]: m.spawn("tracker", *area, count=n, respawn=60, level=level("tracker", *area))
for area, n, pack in [((70, 144, 24, 14), 4, (2, 2)), ((98, 142, 46, 6), 4, (1, 2)), ((158, 36, 24, 22), 6, (2, 3)), ((160, 14, 20, 16), 3, (1, 2)), ((160, 154, 20, 18), 4, (2, 2)), ((74, 80, 66, 30), 5, (1, 2)), ((78, 34, 60, 22), 4, (1, 2))]: m.spawn("adjuster", *area, count=n, pack=pack, respawn=75, level=level("adjuster", *area))
m.spawn("noon", TOWER[0] + 7.5, TOWER[1] + 7.5, 1, 1, count=1, respawn=900)

m.sky(ambient="#4153a4", key="#ffe1d2", fog="#9c9fc2", haze=0.36, dust=0.5, wind=[2.6, 0.7], grade=["#0c1440", "#8b8b94", "#fff1e8"], saturation=1.08)
m.music, m.ambience = "white", ["white_a", "white_b"]
# ---- a second shape for the low banks, so that no row repeats itself

SECOND, turned = {"salt_ridge_1": ("salt_ridge_7", -4.9), "salt_ridge_3": ("salt_ridge_8", 3.4)}, []
for i, (id, x, y, mirror) in enumerate(m.props):
    if id not in SECOND or not 14 < x < 180 or any(math.hypot(x - u, y - v) < r for u, v, r in [(26.6, 66.5, 9), (30, 150, 26)]): continue  # the bulldozer's bank and those of the camp stay cover
    new, end = SECOND[id]; u, v = (x, y + end) if mirror else (x + end, y)
    if m.full[m._slice(u - 0.7, v - 0.7, u + 0.7, v + 0.7)].any() or any(math.hypot(x - a, y - b) < 8.5 for a, b in turned): continue  # its loose slabs need open ground
    m.props[i] = (new, x, y, mirror); turned.append((x, y))
print(f"  white: {len(turned)} banks of the second shape")

m.done()

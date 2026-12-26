"""The Choir: a data hall laid out like a church. People wait at one end, and at the other a screen asks for a name."""
import numpy as np
from kit import Map

m = Map("choir", "void", seed=44)
r = m.rng
N = m.noise

WALL = {"W": 1, "D": 3, "L": 5}


def some(name, *n): return [f"{name}_{i}" for i in n]


def new(id, x, y, mirror=0):
    """Puts a prop once the registry has it."""
    return id in m.props_known and m.put(id, x, y, mirror)


def sitters(x, y, mirror=0, full=0.6):
    """A row of four chairs. In some the people have stayed."""
    id = f"pew_sitters_{r.integers(3, 5)}"
    if r.random() >= full or id not in m.props_known: m.put("pew_chairs_2" if mirror else "pew_chairs_1", x, y, quiet=True)
    else: m.put(id, x, y, mirror, quiet=True)


RACKS = iter((2, 5, 2, 5, 2, 6, 5, 2, 5, 2, 6))


def led(k, x, y, quiet=False):
    """Candles: a cluster (1) or a rack (2), of which no two neighbors look alike; red ones (3) stay as they are."""
    if k == 2: return m.put(f"candles_led_{next(RACKS)}", x, y, quiet=quiet)
    led.n += 1; m.put(f"candles_led_{(1, 4)[led.n % 2] if k == 1 else k}", x, y, led.n // 2 % 2, quiet=quiet)
led.n = 0


def room(x0, y0, x1, y1, floor, north="", west="", south="", east=""):
    """Tall walls on the far sides, kerbs on the near ones. A letter is 6 m (wall, door, lit windows), a number that many metres open."""
    m.rect(floor, x0 - 1, y0 - 1, x1, y1)
    def run(plan, at, put):
        for t in plan:
            if isinstance(t, str): put(t, at + 3); at += 6
            else: at += t
    run(north, x0, lambda t, c: m.put(f"choir_wall_{WALL[t]}", c, y0, force=True)); run(west, y0, lambda t, c: m.put(f"choir_wall_{WALL[t] + 1}", x0, c, force=True))
    run(south, x0, lambda t, c: m.put("choir_low_wall_1", c, y1, force=True)); run(east, y0, lambda t, c: m.put("choir_low_wall_2", x1, c, force=True))
    if north and west: m.put("choir_corner", x0, y0, force=True)
    if south and east: m.put("choir_low_corner", x1, y1, force=True)


def pass_x(x0, x1, y0, floor, wide=6):
    m.rect(floor, x0, y0 - 1, x1, y0 + wide); m.keep(x0 - 2, y0 + 1, x1 + 2, y0 + wide - 1)
    m.put("choir_wall_1", (x0 + x1) / 2, y0, force=True); m.put("choir_low_wall_1", (x0 + x1) / 2, y0 + wide, force=True)


def pass_y(y0, y1, x0, floor, wide=6):
    m.rect(floor, x0 - 1, y0, x0 + wide, y1); m.keep(x0 + 1, y0 - 2, x0 + wide - 1, y1 + 2)
    for part, y in [("", y0 + 3)] + ([("_short", y0 + 7.5)] if y1 - y0 == 9 else []): m.put(f"choir_wall{part}_2", x0, y, force=True); m.put(f"choir_low_wall{part}_2", x0 + wide, y, force=True)


# ---------------------------------------------------------------- the crypts: tunnels that cable has dug for itself

CAVES = [(15, 104, 7), (31, 118, 8.5), (51, 106, 6.5), (56, 126, 9), (81, 106, 7.5), (76, 129, 6), (100, 122, 9), (17, 130, 6)]
TUNNELS = [[(15, 87), (15, 104), (31, 118), (56, 126), (76, 129), (100, 122)], [(51, 87), (51, 106), (31, 118)], [(51, 106), (81, 106), (100, 122)], [(81, 90), (81, 106), (76, 129)], [(15, 104), (17, 130), (31, 118)], [(51, 106), (56, 126)]]
dug = np.zeros((m.h, m.w), bool)
for x, y, a in CAVES: dug |= m.near([(x, y)]) < a + 1.6 * N(5)
for t in TUNNELS: dug |= m.near(t) < 3.1 + 0.7 * N(4)
dug &= m.box(4, 90, 120, 140)
m.paint("cables_floor", dug); m.paint("raised_floor", dug & (N(7) > 0.75), on=["cables_floor"])
for t in TUNNELS: m.free(t, 3.6)

# One thing in each cave that can be named, off the lanes.
m.disc("water", 86, 104, 3.4, on=["cables_floor", "raised_floor"]); m.disc("moss_black", 77, 128.6, 2.2, on=["cables_floor", "raised_floor"])
new("phone_shrine", 11, 101.5); led(2, 11.5, 105.5)
new("phone_shrine", 55.4, 100.8); led(2, 53.4, 101.2)
for x, y in ((51.4, 100.4), (50.6, 102.6), (52, 104.8), (54.6, 105.2), (56.8, 103.6)): led(1, x, y)
m.put("light_shaft_1", 55, 131.5); m.put("pew_chairs_3", 53, 132.5); m.put("pew_chairs_3", 58.6, 131.4); m.put("rubble_4", 55.6, 132.6); m.put("rubble_2", 53.6, 130.8); m.put("rubble_5", 57, 133)
m.put("cooling_tower", 86, 101.6)
for id, x, y in (("bedrolls_1", 79.6, 128.4), ("bedrolls_1", 74.4, 128.8), ("bedrolls_2", 77, 126.4), ("suitcases", 79, 130.2), ("candles_led_4", 77.2, 128.6)): m.put(id, x, y)
m.put("choir_pillar_2", 101, 116.4)     # it goes up into the nave
for x, y in ((93.5, 127.5), (103.4, 115.4), (106.4, 118), (98.4, 116)): m.put("cable_root_3", x, y)
for id, x, y in (("server_fallen_1", 13.6, 132.6), ("server_fallen_2", 20.6, 132.4), ("server_fallen_1", 12.4, 128.6)): m.put(id, x, y)
for name, label, x, y in (("crypt_phones", "The switchboard", 12, 104), ("crypt_vigil", "Still on hold", 53, 104), ("crypt_hole", "A hole in the ceiling", 56, 129), ("crypt_sump", "The sump", 83, 105), ("crypt_camp", "Three beds", 76, 130), ("crypt_root", "The other end of the pillar", 101, 120)): m.place(name, label, x - 4, y - 4, 8, 8)

# ---------------------------------------------------------------- halls

m.rect("carpet_rot", 0, 62, 6, 82); m.rect("glass_ground", 0, 67, 3, 77)
room(6, 57, 30, 87, "carpet_rot", ["W", "L", "W", 6], ["W", 3, 12, 3, "W"], [6, "W", "W", "W"], ["W", "W", 6, "W", "W"])          # ticket hall
room(36, 57, 60, 87, "carpet_rot", ["L", "W", 6, "W"], ["W", "W", 6, "W", "W"], ["W", "W", 6, "W"], "WWWWW")                         # the pews
room(24, 36, 102, 48, "raised_floor", ["W", 6, "W", "L", "W", "W", "W", 6, "W", "L", "W", "W", 6], "LW", [6, "W", "W", "W", 6, "W", "W", "W", "W", "W", "W", 6, "W"], "WW")  # the cold aisle
room(6, 6, 42, 30, "steel_grate", "WLWWLW", "WLLW", ["W", "W", "W", "W", 6, "W"], ["W", 3, 6, 3, "W", "W"])                          # cloister
room(48, 6, 78, 30, "raised_floor", "WWLWW", ["W", 3, 6, 3, "W"], ["W", "W", "W", 6, "W"], ["W", 3, 6, 3, "W", "W"])                    # closed files
room(84, 6, 120, 30, "raised_floor", "WWWWWW", ["W", 3, 6, 3, "W"], ["W", "W", 6, "W", "W", "W"], "WWWW")                            # the organ
room(66, 54, 102, 90, "raised_floor", ["L", "W", "W", "W", 6, "L"], ["W", "L", 12, "L", "W"], ["W", "W", 6, "W", "W", "W"], ["W", "W", 12, "W", "W"])  # nave
room(108, 60, 126, 84, "carpet_rot", "WLW", ["W", 12, "W"], "WWW", "WWWW")                                                             # the last chamber
for y in (64.5, 79.5): m.put("choir_wall_short_2", 6, y, force=True)
for x in (42, 48, 78, 84):
    for y in (13.5, 22.5): m.put(f"choir_{'wall' if x in (48, 84) else 'low_wall'}_short_2", x, y, force=True)
pass_x(30, 36, 69, "carpet_rot"); pass_y(48, 57, 24, "raised_floor"); pass_y(48, 57, 48, "raised_floor"); pass_y(48, 54, 90, "raised_floor")
pass_y(30, 36, 30, "steel_grate"); pass_y(30, 36, 66, "raised_floor"); pass_y(30, 36, 96, "raised_floor"); pass_x(42, 48, 15, "steel_grate"); pass_x(78, 84, 15, "raised_floor")
pass_y(87, 96, 12, "cables_floor"); pass_y(87, 96, 48, "cables_floor"); pass_y(90, 96, 78, "cables_floor"); pass_x(102, 108, 69, "carpet_rot")

# what grows out of the walls and along the floor
m.paint("glass_ground", m.near([(2, 72)]) < 3 + 3 * N(5), on=["carpet_rot"])
m.rect("cables_floor", 61, 68, 66, 76); mid = m.near([(84, 73)])
m.rect("carpet_rot", 66, 71, 84, 75); m.paint("cables_floor", mid < 4.6); "nave_grate" in m.props_known or m.paint("steel_grate", mid < 3.1); m.rect("carpet_rot", 100, 69, 108, 75)
m.paint("cables_floor", m.near([(84, 90), (117, 66)]) < 2.2 + 1.6 * N(4), on=["raised_floor"])
m.paint("cables_floor", (m.near([(24, 42), (102, 42)]) > 3.5) & (N(5) > 0.1) & m.box(24, 36, 102, 48))
m.blobs("cables_floor", 0.22, 6, on=["raised_floor"], area=(48, 6, 120, 30)); m.blobs("moss_black", 0.2, 5, on=["steel_grate"], area=(6, 6, 42, 30))

# ---------------------------------------------------------------- ticket hall

m.put("altar_screen_2", 17.5, 58.5); led(2, 14.5, 58.5); led(2, 20.5, 58.5)
for y in (64, 66.5): 
    for x in (13.5, 18.5): m.put(f"pew_chairs_{1 if r.random() < 0.6 else 3}", x, y)
for y in (78, 80.5, 83): 
    for x in (12.5, 17.5, 22.5): sitters(x, y, full=0.7) if r.random() < 0.7 else m.put("pew_chairs_3", x, y, quiet=True)
for x, y in ((11, 60), (22.5, 60), (24, 65), (10, 77)): led(r.integers(2) * 2 + 1, x, y)
for id, x, y in (("glass_root_1", 4, 67.4), ("glass_grass_4", 3, 77.6)): m.put(id, x, y, quiet=True)
m.put("choir_pillar_1", 27.5, 63); m.put("choir_pillar_1", 25.5, 79); m.put("suitcases", 24, 84); m.put("bedrolls_1", 8.5, 85)
for i, (x, y) in enumerate(((26.5, 82), (27.3, 82.5), (26.8, 83.1), (27.6, 81.7), (27.1, 82.4))): m.put(f"paper_{i % 3 + 1}", x, y, i % 2)
m.note("choir_numbers", 27, 82.4); m.note("choir_script", 12.5, 83)
m.npc("clerk", 17.5, 61, 2); new("pew_sitters_1", 10.5, 58); new("pew_sitters_2", 23, 58); m.safe(9, 57, 20, 22); m.place("ticket_hall", "Please take a number", 15, 60, 5, 3.5); led(1, 15.6, 62.6, quiet=True); led(1, 19.4, 62.4, quiet=True); m.put("glass_cluster_5", 3.4, 69.4, quiet=True); m.lamp(3, 71, 0.4, "#38dccb", 6, 0.35)

# ---------------------------------------------------------------- the pews: they sit in rows and wait for the next instruction

for x, y in ((39.5, 67.5), (48, 77), (53.5, 67.5), (43, 77)): led(2, x, y, quiet=True)
for x in (39.5, 43, 46.5, 50, 53.5):
    for y in (63.5, 80.5):
        if r.random() < 0.93: sitters(x, y, 1, full=0.75 if x in (39.5, 53.5) else 0.2)
        sitters(x, y + (4.5 if y > 70 else -4), 1, full=0.85) if x not in (50,) else None
new("phone_shrine", 41, 59.2); m.put("altar_screen_2", 38, 58.5, quiet=True); m.put("altar_screen_2", 44, 58, quiet=True); m.put("server_rack_4", 57.5, 62); m.put("server_rack_2", 57.5, 82); m.put("cable_root_3", 57, 66.5); m.put("cable_root_5", 56, 78)
for x, y in ((42, 72), (52, 72)): m.put("light_shaft_1", x, y)
for x, y in ((37.5, 68), (37.5, 76), (58, 77)): led(3, x, y)
m.note("choir_sticky", 38, 59); m.place("pews", "The pews", 40, 60, 16, 24)

# ---------------------------------------------------------------- the cold aisle: seventy metres between two rows of machines

new("rose_fan", 57, 37)     # the one thing in seventy metres that is not a rack
for x in np.arange(33, 100, 4.2):
    if not (65 < x < 73): m.put(["server_rack_5", "server_rack_5", "server_rack_1", "server_rack_3"][r.integers(4)], round(x * 2) / 2, 37.5, quiet=True)
for x in np.arange(33, 100, 4.6):
    m.put(["server_rack_1", "server_rack_3"][r.integers(2)], round(x * 2) / 2, 46.5, quiet=True)
for x in (41, 58, 75, 91): m.put("fan_floor", x, 42)
m.put("server_fallen_2", 80.5, 43.5); m.put("server_fallen_1", 63, 39.8, quiet=True); m.put("cable_root_6", 50, 39.5); m.put("cable_root_4", 84, 39.5); m.put("cable_curtain_1", 46, 36.5, force=True); m.put("cable_curtain_3", 62, 36.5, force=True); m.put("cable_curtain_1", 87, 36.5, force=True)
for x, y in ((49.5, 42), (66.5, 42.5), (83, 42)): m.fx("frost", x, y, 0.1, 1.5)
m.put("light_shaft_1", 33, 42); m.note("choir_load", 50, 38); m.place("cold_aisle", "The cold aisle", 38, 37, 12, 10)

# ---------------------------------------------------------------- cloister: the heat of all that singing has to go somewhere

m.rect("deep_water", 16, 13, 32, 23); m.rect("water", 15, 12, 33, 13); m.rect("water", 15, 23, 33, 24); m.rect("water", 15, 13, 16, 23); m.rect("water", 32, 13, 33, 23); m.slow("water")
for x, y in ((14, 11), (24, 11), (34, 11), (14, 25), (24, 25), (34, 25)): m.put("choir_pillar_1", x, y)
for x, turned in ((20, 0), (28, 1)): m.put("cooling_tower", x, 18, turned, force=True)
m.put("cooling_tower", 8.5, 8.5); m.put("server_rack_6", 7.5, 21); m.put("server_rack_2", 7.5, 26); m.put("cable_root_2", 38, 8); m.put("cable_root_3", 40, 27.5); m.put("pew_chairs_1", 28, 27.5); led(2, 38.5, 26); m.put("server_rack_1", 36.5, 7.5)
for x, y in ((24, 18), (12, 9), (36, 21), (12, 26)): m.fx("mist", x, y, 0.2, 6)
for x, y in ((20, 14), (28, 22)): m.fx("steam", x, y, 0.2, 1.5)
m.put("light_shaft_1", 24, 18, force=True); m.place("cloister", "The cloister", 8, 8, 32, 20)

# ---------------------------------------------------------------- closed files

for y in (9.5, 13): 
    for x in (56, 60.5, 69, 73.5): m.put(["server_rack_1", "fulfilment_shelf_1", "server_rack_1"][r.integers(3)], x, y)
for y in (22.5, 26):
    for x in (51.5, 56, 60.5): m.put(["server_rack_1", "fulfilment_shelf_1", "server_rack_3"][r.integers(3)], x, y)
m.put("server_fallen_1", 65, 12.5); m.put("server_fallen_2", 74.5, 22); m.put("server_fallen_1", 70, 19.5, quiet=True); m.put("lowwater_desk_1", 64, 19); m.put("crates_1", 75.5, 27); m.put("crates_4", 50, 9)
m.scatter(some("paper", 1, 2, 3) + some("litter", 1, 2, 3), 60, area=(48, 6, 78, 30)); m.scatter(["scorch_1", "scorch_3"], 5, area=(50, 8, 76, 28))
m.put("light_shaft_1", 64, 18.5); m.put("light_shaft_1", 53, 17.5); m.note("choir_file", 60.5, 13.5); m.place("file_room", "Closed files", 62, 16, 5, 5)

# ---------------------------------------------------------------- the organ: fans under the floor, and no lamp that anyone left lit

for x in (92, 96.5, 107.5, 112): m.put("fan_floor", x, 12.5)
m.put("altar_screen_2", 102, 9.5); sitters(102, 12, full=1); led(2, 99.5, 9.5); led(2, 104.5, 9.5)
for x, y in ((98.8, 11), (105.4, 11.2), (100.2, 13)): led(1, x, y)
for x in (93, 99, 105, 111): m.put("choir_pipes_1", x, 7)
for x in (87.5, 116.5): m.put("server_rack_5", x, 7.5, quiet=True)
for x, y in ((93, 18), (115.5, 18), (102, 25)): m.put("choir_pillar_2", x, y)
m.put("fan_floor", 114, 24); m.put("fan_floor", 90, 24.5)
for x, y in ((90, 10.5), (115.5, 11)): m.put("cable_root_6", x, y)
m.put("choir_pipes_2", 85, 10, quiet=True)
m.put("cable_root_3", 116.5, 26); m.put("server_rack_1", 112, 28); m.put("bedrolls_1", 115.5, 20); m.put("bedrolls_1", 113.5, 21.5); m.put("server_fallen_2", 87, 26)
m.place("organ", "The organ", 86, 8, 30, 20)

# ---------------------------------------------------------------- the nave

for i, x in enumerate((70, 76, 82, 88, 94, 100)):
    for y in (60.5, 86) if x in (70, 94, 100) else (60.5,): m.put(f"choir_pillar_{1 + i % 2}", x, y, quiet=True)     # none before the grate: they would cover the fight
led(3, 76, 87); led(3, 87, 87)
m.put("altar_screen_1", 84, 55.5); m.put("choir_arch_2", 66, 72, force=True); m.stop(65, 68, 66, 76, bare=True)
for y in (69, 72, 75): m.put("cable_curtain_2", 66.2, y, force=True)
for id, x, y in (("cable_root_3", 64.5, 69.5), ("server_fallen_2", 63.5, 72), ("cable_root_3", 64.5, 74.8), ("cable_root_3", 67.5, 70.5), ("cable_root_3", 67.8, 74)): m.put(id, x, y, force=True)
m.put("choir_arch_2", 108, 72, force=True)
for x, y, k in ((73, 64, 1), (79, 60.5, 1), (90, 60.5, 1), (97.5, 65, 1), (97, 88, 2)): m.put(f"light_shaft_{k}", x, y)     # at the rim: they would cover the marks of the fight
m.lamp(84, 73, 4.5, "#d6e6ff", 10, 3.5)     # from above, on the grate; the ring round it stays dark, so that marks read
for x, y in ((68, 57), (68, 87), (91, 88.6)): m.put("cable_root_3", x, y)
m.put("server_rack_6", 67.5, 63); m.put("server_rack_6", 67.5, 81); m.put("cable_root_4", 78, 56.5); m.put("cable_root_4", 90, 56.5, mirror=0, quiet=True)
for x, y in ((70, 69.5), (70, 74.5), (99.5, 69), (99.5, 75.5)): led(1 if y < 60 else 3, x, y)
for y in (62.6, 66.1, 69.6): m.put("cable_root_2", 84, y, quiet=True)     # screen, pillars and the last chamber feed one grate
for y in (76.4, 79.9, 83.4): m.put("cable_root_2", 85, y, quiet=True)
for x in (87.4, 90.9, 94.4, 97.9): m.put("cable_root_1", x, 73, quiet=True)
new("nave_grate", 84, 73)
for i, a in enumerate(np.linspace(0.3, 6.1, 13)):     # the last congregation, pushed to the rim
    m.put(("pew_chairs_3", "pew_chairs_2", "pew_chairs_3", "pew_chairs_1")[i % 4], round(84 + 14.2 * np.cos(a), 1), round(73 + 12 * np.sin(a), 1), quiet=True)
m.scatter(some("cable_root", 1, 2, 5), 8, area=(67, 56, 101, 89), mask=mid > 13, same=9); m.scatter(["scorch_1", "scorch_4", "paper_2", "paper_2", "cable_1", "cable_2"], 16, area=(66, 54, 102, 90), mask=mid > 11)
for x, y in ((90.9, 49.6), (95.1, 49.6), (90.9, 53), (95.1, 53), (79, 91.6), (83.2, 91.6), (79, 95), (83.2, 95)): led(3, x, y)     # red candles at both doors
m.place("nave", "The nave", 68, 57, 32, 30)

# ---------------------------------------------------------------- the last chamber

m.put("altar_screen_1", 117, 61.5); m.put("terminal_last", 117, 70); m.npc("carrier", 119.5, 71.5, 3); m.safe(108, 60, 18, 24)
for x, y in ((110, 62), (123.5, 62.5), (124, 78)): m.put("cable_root_3", x, y)
for x, y, k in ((113.5, 66, 1), (120.5, 66, 1), (111, 79, 3), (115, 81.5, 1), (122, 74, 3), (110, 66.5, 1), (124, 68, 1)): led(k, x, y)
for x in (113.5, 119): sitters(x, 80, full=1)
m.put("cable_root_6", 112, 62.5, quiet=True); m.put("cable_root_6", 122, 62, quiet=True); m.place("terminal", "The last terminal", 115, 69, 5, 5)

# ---------------------------------------------------------------- cable along the far edges of the crypts, and what hangs into them

dug = m.of("cables_floor", "raised_floor") & m.box(0, 96, 128, 144)
for y in range(97, 141):
    for x in range(4, 120):
        if not dug[y, x]: continue
        if not dug[y - 1, x] and x % 3 == 0: m.put(["cable_root_4", "cable_root_7", "server_rack_3", "cable_root_6"][r.integers(4)], x + 0.5, y - 0.5, quiet=True)
        if not dug[y, x - 1] and y % 3 == 0: m.put(["cable_root_4", "cable_root_7", "server_rack_3", "cable_root_4"][r.integers(4)], x - 0.5, y + 0.5, mirror=1, quiet=True)
        if (not dug[y + 1, x] or not dug[y, x + 1]) and r.random() < 0.3: m.put(f"cable_root_{[1, 2, 5][r.integers(3)]}", x + 0.5, y + 0.5, quiet=True)
for x, y in ((31, 114), (56, 121), (100, 117), (81, 102), (15, 100)): m.put("cable_curtain_3", x, y, quiet=True)
for x, y in ((31, 121), (58, 129), (102, 124), (76, 131), (17, 132)): m.put("server_fallen_2" if r.random() < 0.5 else "cable_root_3", x, y, quiet=True)
for x, y in ((31, 118), (56, 126), (100, 122), (81, 106)): m.put("fan_floor", x, y); m.lamp(x, y, 0.4, "#ff3020", 9, 0.6, "pulse")
for x, y in ((51, 106), (15, 104), (76, 129), (17, 130), (52.5, 107), (16.4, 105), (75, 127.8), (18.5, 128.8)): led(3, x, y, quiet=True)
for x, y in ((56, 126), (100, 122), (24, 112), (66, 106)): m.fx("mist", x, y, 0.2, 6)
m.place("crypts", "Under the floor", 24, 111, 14, 14)

# ---------------------------------------------------------------- who is here

def S(monster, x, y, w, h, count, pack, level, respawn=45): m.spawn(monster, x, y, w, h, count, (pack, pack), respawn, level and (level, min(level + 1, 28 if monster == "attendant" else 29)))


S("attendant", 37, 64, 22, 19, 8, 2, 25)                                                                                     # the pews
S("splice", 44, 37, 20, 8, 4, 2, 25); S("splice", 66, 38, 35, 6, 5, 2, 27); S("attendant", 86, 37, 15, 8, 2, 1, 27)            # the cold aisle
S("attendant", 13, 24, 11, 6, 2, 2, 26); S("attendant", 31, 14, 10, 6, 2, 2, 26); S("unlit", 31, 21, 10, 9, 2, 1, 26)                                                   # cloister
S("adjuster", 49, 13, 29, 8, 4, 2, 27); S("attendant", 50, 15, 24, 6, 2, 1, 27)                                               # closed files
S("unlit", 104, 17, 15, 9, 5, 3, 28); S("splice", 85, 18, 9, 7, 3, 3, 28)                                                    # the organ
S("splice", 24, 111, 14, 14, 4, 2, 26); S("splice", 13, 123, 10, 10, 2, 2, 26); S("unlit", 45, 101, 12, 10, 3, 3, 26); S("attendant", 60, 103, 14, 6, 2, 2, 27)  # crypts
S("splice", 48, 116, 12, 16, 4, 2, 27); S("unlit", 72, 124, 9, 9, 2, 2, 27); S("splice", 74, 100, 14, 12, 3, 3, 28); S("splice", 93, 115, 14, 14, 4, 2, 28)
S("adjuster", 78, 84, 12, 6, 1, 1, 29); S("lossadjuster", 82, 70, 5, 5, 1, 1, None, 900)                                       # the nave

for id, x, y, want in (("cable_root", 56, 40.5, "cable"), ("cable_root", 13, 28, "cable"), ("cable_root", 34, 122, "cable"), ("cable_root", 60, 121, "cable"), ("cable_root", 104, 126, "cable"), ("cable_root", 85, 108, "cable"), ("cable_root", 117, 16, "cable"), ("fallen_server", 72, 42, "server"),
                       ("fallen_server", 51, 28.5, "server"), ("fallen_server", 104, 21, "server"), ("fallen_server", 53, 124, "server"), ("fallen_server", 78, 126, "server"), ("fallen_server", 18, 107, "server"), ("glass_bloom", 9, 83.5, "glass"), ("fallen_server", 96, 86, "server")): m.node(id, x, y, want)

m.sky(ambient="#520c12", key="#4a6c7c", fog="#1c1018", haze=0.5, dust=0.2, wind=[0.0, 0.0], wet=0.25, grade=["#220206", "#6c5e60", "#ecf4ff"], saturation=1.15, inside=True)
m.music, m.ambience = "choir", ["choir_a", "choir_b"]
m.done()

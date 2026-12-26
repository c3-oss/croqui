"""How people hold their things and move. Every function returns a Pose for phase t in 0..1."""
import math

from mathutils import Vector

import body
from body import Pose, at, ease, keys, turn

TAU = 2 * math.pi


def vec(t): return at(*t)


def chest(p, f, l, u):
    """A point and the turn of the chest."""
    b = p.b; q = p.R["Spine2"] @ b.rot["Spine2"].inverted(); return p.place()["Spine2"] + q @ (at(f, l, u) * b.tall), q


def hold(p, name, spot, tip, up=(0, 0, 1), loose=True):
    """Places a tool in the space of the chest."""
    place, q = chest(p, *spot); p.tool(name, place, q @ vec(tip), q @ vec(up)); return place, (q @ vec(tip)).normalized(), (q @ vec(up)).normalized()


def lay(p, name, spot, tip, up=(0, 0, 1)):
    """Places a tool in the space of the ground."""
    k = p.b.tall; place = at(*spot) * k; p.tool(name, place, vec(tip), vec(up)); return place, vec(tip).normalized(), vec(up).normalized()


def beside(p, name, spot, tip, up):
    """Lays a tool on the ground, measured from under the hips."""
    m = p.place()["Pelvis"]; k = p.b.tall; return lay(p, name, (spot[0] - m.y / k, spot[1] + m.x / k, spot[2]), tip, up)


def guard(b, sink=0.045, left=(0.19, 0.15), right=(-0.21, -0.17), yaw=-28, lean=5, shift=0.0, breath=0.0, open=30, twist=None, side=0.0, pitch=0.0):
    """Standing ready, left foot in front."""
    p = Pose(b); k = b.tall; p.spin("Pelvis", turn(yaw, pitch)); p.P = at(shift * k, side * k, b.leg - sink * k + 0.004 * breath); z = {"L": 0.0, "R": 0.0}
    p.step("L", at(left[0] * k, left[1] * k, (left[2] if len(left) > 2 else 0) * k), 4 + yaw * 0.2); p.step("R", at(right[0] * k, right[1] * k, (right[2] if len(right) > 2 else 0) * k), -open, 0 if len(right) < 4 else right[3])
    p.bend(yaw=(-yaw * 0.7 if twist is None else twist - yaw), pitch=lean - pitch + 1.2 * breath); p.look(yaw=(-yaw * 0.3 if twist is None else -twist * 0.8), pitch=-lean * 0.5)
    for s, o in (("L", 1), ("R", -1)): q, _ = chest(p, 0.10, 0.30 * o, -0.38 + 0.004 * breath); p.reach(s, q, at(-0.6, 0.5 * o, -0.4)); p.curl(s, 0.35)
    return p


def stride(b, run, t, sex="m", load=1.0):
    """The recorded step with the weight thrown a little further from foot to foot. `load` is how heavy the kit is."""
    p = Pose.of(b, f"{sex}_run_neutral" if run else f"{sex}_walk_neutral", t); feet = p.feet(); pos = p.place(); k = b.tall
    ahead = (pos["R Foot"].y - pos["L Foot"].y) / (0.55 * k); low = pos["L Foot"].z - pos["R Foot"].z; over = max(-1, min(1, -low / (0.12 * k)))
    p.P += at(0, 0.022 * k * over * load, -0.012 * k * load - 0.012 * k * abs(ahead) * load); p.bend(yaw=7 * ahead * load, roll=-3.5 * over * load, pitch=(5 if run else 3) * load); p.look(yaw=-5 * ahead * load, roll=2.5 * over * load, pitch=-3 * load); p.ahead, p.over = ahead, over; return p.pin(feet)


def ground(b, pose, n=48):
    """Metres that the floor runs back under a standing foot in one cycle of a walk."""
    places = [pose(i / n).place() for i in range(n)]; pace = []
    for joint in ("L Foot", "R Foot", "L Toe0", "R Toe0"):
        low = min(q[joint].z for q in places) + 0.012 * b.tall; pace += [(b_[joint].y - a[joint].y) * n for a, b_ in zip(places, places[1:] + places[:1]) if a[joint].z < low and b_[joint].z < low]
    pace.sort(); return round(pace[len(pace) // 2], 2)


def hurt(p, t):
    k = keys(t, (0, 0.8), (0.4, 1.0), (1, 0.25)); feet = p.feet(); p.P += at(-0.08 * k, 0, -0.03 * k); p.bend(yaw=16 * k, pitch=-20 * k, roll=6 * k); p.look(pitch=20 * k, yaw=-12 * k); return p.pin(feet)


def buckle(b, t, ready, side):
    """To the knees, then on the face or, with `side`, on the left side with the knees drawn up."""
    k = b.tall; a = Pose(b); a.P = at(-0.02, 0, 0.40) * k; a.step("L", at(-0.42 * k, 0.11 * k, 0.05 * k), 0, 62); a.step("R", at(-0.36 * k, -0.12 * k, 0.05 * k), 0, 62); a.bend(pitch=30, roll=8 if side else 0); a.look(pitch=24)
    for s, o in (("L", 1), ("R", -1)): q, _ = chest(a, 0.16, 0.16 * o, -0.42); a.reach(s, q, at(-0.4, 0.7 * o, -0.5)); a.curl(s, 0.5)
    z = Pose(b)
    if side:
        z.whole(roll=84); z.P = at(0.0, -0.05, 0.150) * k; z.bend(yaw=-42); z.look(yaw=-26, roll=10)
        for s, up, back in (("L", 66, -92), ("R", 48, -80)): z.spin(f"{s} Thigh", turn(up)); z.spin(f"{s} Calf", turn(back))
        z.reach("L", z.P + at(0.36, 0.30, -0.10) * k, at(0.3, -0.6, 0)); z.reach("R", z.P + at(0.26, 0.16, -0.02) * k, at(0.6, -0.2, 0.5))
    else:
        z.whole(pitch=88); z.P = at(0.22, 0.0, 0.125) * k; z.bend(yaw=8); z.look(yaw=0, roll=0); z.spin("Head", turn(46)); z.spin("L Thigh", turn(-16)); z.spin("R Thigh", turn(9))
        z.reach("L", z.P + at(0.66, 0.30, -0.085) * k, at(0.1, 1, 0.1)); z.reach("R", z.P + at(0.12, -0.36, -0.085) * k, at(0.2, -1, 0.2))
    z.curl("L", 0.4); z.curl("R", 0.3); return ready.blend(a, ease(t / 0.42)) if t < 0.42 else a.blend(z, ease((t - 0.42) / 0.45))


def through(t, *stops):
    """Eases from pose to pose. `stops` are (time, pose)."""
    if t <= stops[0][0]: return stops[0][1]
    for (a, p), (z, q) in zip(stops, stops[1:]):
        if t <= z: return p.blend(q, ease((t - a) / (z - a)))
    return stops[-1][1]


def sit_and_tip(b, t, ready):
    """The legs give way: down on the seat, a moment upright, then over onto the right side."""
    k = b.tall; a = Pose(b); a.spin("Pelvis", turn(-14, -20)); a.P = at(-0.16, 0, 0.14) * k; a.bend(pitch=30, roll=-6); a.look(pitch=26); a.step("L", at(0.52, 0.15, 0.0) * k, 14, 0); a.step("R", at(0.40, -0.19, 0.0) * k, -20, 0)
    for s, o in (("L", 1), ("R", -1)): a.reach(s, at(-0.18 if s == "R" else 0.10, 0.36 * o, 0.10) * k, at(-0.7, 0.6 * o, 0.2)); a.curl(s, 0.25)
    z = Pose(b); z.whole(roll=-80); z.P = at(-0.14, -0.10, 0.150) * k; z.bend(yaw=20, roll=-8); z.look(yaw=24, roll=-12)
    for s, up, back in (("R", -34, 58), ("L", -58, 40)): z.spin(f"{s} Thigh", turn(up)); z.spin(f"{s} Calf", turn(back))
    z.reach("R", z.P + at(0.44, -0.62, -0.10) * k, at(0.5, 0.6, 0)); z.reach("L", z.P + at(0.30, -0.12, -0.04) * k, at(0.6, 0.2, 0.6)); z.curl("L", 0.35); z.curl("R", 0.25); return through(t, (0.0, ready), (0.38, a), (0.56, a), (0.92, z))


def fold_up(b, t, ready):
    """Straight down as if put out: knees, then the brow to the ground, a heap of cloth."""
    k = b.tall; a = Pose(b); a.P = at(0.0, 0, 0.44) * k; a.step("L", at(-0.40, 0.10, 0.05) * k, 0, 62); a.step("R", at(-0.40, -0.11, 0.05) * k, 0, 62); a.bend(pitch=14); a.look(pitch=20)
    for s, o in (("L", 1), ("R", -1)): q, _ = chest(a, 0.06, 0.24 * o, -0.48); a.reach(s, q, at(-0.4, 0.7 * o, -0.4)); a.curl(s, 0.3)
    z = Pose(b); z.spin("Pelvis", turn(0, 52)); z.P = at(-0.14, 0, 0.235) * k; z.step("L", at(-0.36, 0.11, 0.05) * k, 4, 74); z.step("R", at(-0.36, -0.12, 0.05) * k, -4, 74); z.bend(pitch=46, yaw=6); z.look(pitch=8, yaw=12)
    for s, o in (("L", 1), ("R", -1)): z.reach(s, at(0.52 if s == "L" else 0.30, 0.24 * o, 0.05) * k, at(0.0, 1.0 * o, 0.1)); z.curl(s, 0.2)
    return through(t, (0.0, ready), (0.34, a), (0.44, a), (0.88, z))


def wheel(b, t, ready):
    """Half round on one heel, arms flung, then on the face with the back up, where the glass stands."""
    k = b.tall; a = Pose(b); a.spin("Pelvis", turn(70, -10)); a.P = at(-0.03, 0.04, 0.80) * k; a.step("L", at(-0.10, 0.12, 0.02) * k, 60, 10); a.step("R", at(0.16, -0.10, 0.0) * k, 40); a.bend(yaw=26, pitch=-24, roll=8); a.look(pitch=-26, roll=12)
    for s, o in (("L", 1), ("R", -1)): q, _ = chest(a, 0.05, 0.46 * o, 0.02 if s == "L" else -0.22); a.reach(s, q, at(-0.4, 0.4 * o, -0.6)); a.curl(s, 0.2)
    z = Pose(b); z.whole(pitch=88); z.P = at(0.0, 0, 0.125) * k; z.bend(yaw=-12, roll=6); z.spin("Head", turn(-58)); z.spin("L Thigh", turn(-34)); z.spin("L Calf", turn(70)); z.spin("R Thigh", turn(5)); z.reach("L", z.P + at(0.52, 0.40, -0.085) * k, at(-0.1, 1, 0.1)); z.reach("R", z.P + at(0.74, -0.16, -0.085) * k, at(0.2, -1, 0.1)); z.curl("L", 0.5); z.curl("R", 0.2); z.whole(yaw=64); return through(t, (0.0, ready), (0.34, a), (0.84, z))


def fall(b, t, tools=(), ready=None, side=False, way=None):
    """Down on the back, or from `ready` over the knees, or by a `way` of one's own. `tools` are (name, spot, tip, up) on the ground."""
    x = min(1.0, t * 0.80) if t < 0.99 else 1.0; p = way(b, t, ready) if way else buckle(b, t, ready, side) if ready else Pose.of(b, "ual:Death01", x, False, 0.4); drop_ = ease((t - 0.14) / 0.50)
    for name, spot, tip, up, start in tools:
        a, d, u = start(p) if callable(start) else start; g = at(*spot) * b.tall; high = 0.25 * math.sin(math.pi * drop_) * (1 - drop_); p.tool(name, a.lerp(g, drop_) + Vector((0, 0, high)), d.lerp(vec(tip), drop_).normalized(), u.lerp(vec(up), drop_).normalized())
    return p


def kneel_work(b, t):
    """On one knee, hands busy with something low in front."""
    p = Pose.of(b, "ual:Fixing_Kneeling", 0.42, False, 0.6); k = b.tall; s, c = math.sin(TAU * t), math.cos(TAU * t); p.bend(pitch=-24 + 3 * s, yaw=5 * c); p.look(pitch=6 - 3 * s); m = p.place()["Pelvis"]; o = Vector((m.x, m.y, 0))
    p.reach("L", o + at(0.50, 0.13, 0.30 + 0.01 * s) * k, at(-0.3, 0.9, 0.1)); p.reach("R", o + at(0.50 + 0.07 * c, -0.10 + 0.05 * s, 0.34 + 0.09 * max(0, s)) * k, at(-0.5, -0.9, 0.2)); p.curl("L", 0.55); p.curl("R", 0.75); return p


def sit(b, t, sex="m"):
    """On the ground, knees up, arms on the knees."""
    k = b.tall; w = math.sin(TAU * t); p = Pose(b); p.spin("Pelvis", turn(0, -18)); p.P = at(-0.10, 0, 0.13 * k / 1.0); p.bend(pitch=34 + 1.5 * w); p.look(pitch=14 + 2 * w)
    p.step("L", at(0.44 * k, 0.15 * k, 0), 8); p.step("R", at(0.36 * k, -0.17 * k, 0), -10); pos = p.place()
    for s, o in (("L", 1), ("R", -1)): p.reach(s, pos[f"{s} Calf"] + at(0.05, -0.03 * o, 0.07) * k, at(-0.2, 0.9 * o, -0.1)); p.spin(f"{s} Hand", turn(0, 35)); p.curl(s, 0.3)
    return p


def crouch(b, t, sink=0.36):
    """Down on the right knee."""
    p = guard(b, sink=sink, left=(0.30, 0.13), right=(-0.30, -0.12, 0.05, 45), yaw=-12, lean=14, open=8); return p


# ---------------------------------------------------------------- the classes

class Moves:
    """Base: `arms(p, mode, t)` puts the hands on the things for idle, walk, run, hit."""
    sex, stand = "m", {}
    FRAMES = {"idle": (4, 3, True), "walk": (8, 8, True), "run": (8, 15, True), "attack": (8, 12, False), "shoot": (6, 12, False), "cast": (8, 11, False), "hit": (2, 8, False), "die": (7, 9, False), "work": (6, 8, True), "rest": (2, 1, True), "roll": (8, 23, False)}
    EXTRA = {"walk": {"metres": 1.5}, "run": {"metres": 2.4}, "attack": {"hit": 0.5}, "cast": {"hit": 0.5}, "shoot": {"hit": 0.33}, "roll": {"hit": 0.001}}
    use = tuple(FRAMES)

    def __init__(self, b, sex="m"): self.b, self.sex = b, sex
    def arms(self, p, mode, t): return p
    def ready(self, breath=0.0, **k): return self.arms(guard(self.b, breath=breath, **{**self.stand, **k}), "idle", 0)
    def idle(self, t): return self.arms(guard(self.b, breath=math.sin(TAU * t), **self.stand), "idle", t)
    def walk(self, t): return self.arms(stride(self.b, False, t, self.sex), "walk", t)
    def run(self, t): return self.arms(stride(self.b, True, t, self.sex), "run", t)
    def hit(self, t): return hurt(self.ready(), t)
    def roll(self, t):
        """Head first over the right shoulder. What the right hand holds lies along the axis of the roll, so that it stays above the ground."""
        p = Pose.of(self.b, "ual:Roll", 0.20 + 0.66 * t, False); low = min(v.z for v in p.place().values()) - 0.10 * self.b.tall
        p.P.z -= max(0.0, low) * min(1.0, 0.6 + 3.2 * t)  # the clip dives from a metre up
        p = self.arms(p, "roll", 0); q = p.R["Spine2"] @ self.b.rot["Spine2"].inverted(); a, d, _ = hold(p, "W", (0.235, -0.12, -0.26), (0.10, -1.0, -0.12), (0.2, 0, 1)); p.grip("R", a, q @ at(0.10, -1.0, -0.12).normalized(), close=0.85); return p
    def stow(self, p): return p
    def work(self, t): return self.stow(kneel_work(self.b, t))
    def rest(self, t): return self.stow(sit(self.b, t))
    def drops(self): return ()
    def die(self, t): return fall(self.b, t, self.drops())
    def attack(self, t): return self.ready()
    def shoot(self, t): return self.ready()
    def cast(self, t): return self.ready()

    def pose(self, anim, i, n):
        loop = self.FRAMES[anim][2]; t = i / n if loop or self.EXTRA.get(anim, {}).get("hit") else i / (n - 1); return getattr(self, anim)(t)

    def hand(self, spot, tip, up=(0, 0, 1), axis="tip", side="R", name="W", ground=False, elbow=None, roll=0):
        """One hand on a tool. Uses self.p."""
        a, d, u = (lay if ground else hold)(self.p, name, spot, tip, up); self.p.grip(side, a, d if axis == "tip" else u, elbow=elbow, roll=roll); return a, d, u


class Warden(Moves):
    stand = dict(sink=0.05, yaw=-30, lean=6)

    def shield(self, p, spot, face=(1, 0.12, 0.0), up=(0, 0, 1), ground=False):
        a, d, u = (lay if ground else hold)(p, "S", spot, face, up); p.grip("L", a - d * 0.05, u, elbow=at(-0.3, 0.9, -0.5)); return a

    def arms(self, p, mode, t):
        self.p = p; s = math.sin(TAU * t)
        if mode == "idle": self.shield(p, (0.38, 0.20, -0.42), (1, 0.30, 0.04)); self.hand((0.12, -0.36, -0.42 + 0.004 * s), (0.75, -0.10, 0.55))
        elif mode == "walk": a, o = p.ahead, p.over; self.shield(p, (0.41 - 0.05 * a, 0.23 + 0.02 * o, -0.43 + 0.025 * o), (1, 0.40 + 0.16 * a, 0.03 - 0.07 * a), (0.02, 0.06 * o, 1)); self.hand((0.05 + 0.16 * a, -0.34, -0.45 + 0.05 * abs(a)), (0.9, -0.08, 0.02 + 0.38 * a))
        elif mode == "run": a, o = p.ahead, p.over; self.shield(p, (0.45 - 0.05 * a, 0.20, -0.36 + 0.03 * o), (1, 0.45 + 0.20 * a, -0.10), (0.05, 0.10 * o, 1)); self.hand((0.13 + 0.15 * a, -0.35, -0.40 + 0.05 * abs(a)), (0.85, -0.1, 0.25 + 0.40 * a), elbow=at(-0.35, -0.9, -0.6))
        elif mode == "roll": self.shield(p, (0.12, 0.31, -0.26), (0.10, 1, 0.05), (0.25, 0, 1))
        return p

    def drops(self):
        return (("W", (0.35, -0.62, 0.03), (0.75, -0.6, 0), (0.6, 0.75, 0.05), lambda p: (*p.bar("R")[:2], at(0, 0, 1))), ("S", (0.10, 0.75, 0.05), (0.1, 0.05, 1), (0.8, 0.5, 0.0), lambda p: (p.bar("L")[0] + at(0.05, 0.02, 0), at(0.7, 0.7, 0), at(0, 0, 1))))

    def stow(self, p):
        """The door stands on the ground at his left, or lies behind him."""
        beside(p, "S", (-0.02, 0.62, 0.62), (0.30, 1, 0.10), (0.02, -0.12, 1)); beside(p, "W", (0.30, -0.62, 0.03), (0.75, 0.5, 0), (-0.5, 0.75, 0.05)); return p

    def attack(self, t):
        y = keys(t, (0, -10.), (0.32, -48.), (0.5, 30.), (0.68, 38.), (1, -8.)); s = keys(t, (0, 0.0), (0.32, -0.08), (0.5, 0.17), (0.7, 0.16), (1, 0.02)); f = keys(t, (0.25, 0.19), (0.48, 0.48), (0.75, 0.46), (1, 0.22))
        p = self.p = guard(self.b, sink=keys(t, (0, 0.05), (0.3, 0.03), (0.5, 0.13), (0.7, 0.13), (1, 0.05)), left=(f, 0.15, 0.05 * math.sin(math.pi * min(1, max(0, (t - 0.25) / 0.25)))), lean=keys(t, (0, 6.), (0.32, -8.), (0.5, 22.), (0.7, 24.), (1, 6.)), shift=s, twist=y)
        self.shield(p, keys(t, (0, (0.38, 0.20, -0.42)), (0.32, (0.40, 0.10, -0.34)), (0.5, (0.20, 0.34, -0.42)), (1, (0.38, 0.20, -0.42))), keys(t, (0, (1, 0.3, 0.)), (0.32, (1, 0.1, 0.)), (0.5, (0.7, 0.8, 0.)), (1, (1, 0.3, 0.))))
        self.hand(keys(t, (0, (0.10, -0.36, 0.95)), (0.32, (-0.12, -0.36, 1.72)), (0.5, (0.74, -0.06, 1.12)), (0.64, (0.60, 0.22, 0.72)), (1, (0.10, -0.36, 0.92))), keys(t, (0, (0.7, -0.1, 0.6)), (0.32, (-0.70, -0.2, 0.75)), (0.5, (0.92, 0.12, -0.10)), (0.64, (0.55, 0.45, -0.7)), (1, (0.75, -0.1, 0.55))), ground=True, up=keys(t, (0, (0, 0, 1)), (0.32, (0.7, 0, 0.7)), (0.5, (0, 0, 1)), (1, (0, 0, 1))))
        return p

    def shoot(self, t):
        k = keys(t, (0, -0.5), (0.17, -0.7), (0.33, 1.0), (0.6, 0.9), (0.9, 0.0)); p = self.p = guard(self.b, sink=0.07 + 0.05 * max(0, k), left=(0.14 + 0.32 * max(0, k), 0.15), lean=6 + 12 * k, shift=0.02 + 0.17 * k, yaw=-30 + 16 * k)
        self.shield(p, (0.46 + 0.10 * k, 0.17 - 0.07 * k, -0.34 + 0.03 * k), (1, 0.18 - 0.1 * k, 0.05)); self.hand((-0.02 - 0.12 * k, -0.40, -0.34), (0.6, -0.3, 0.7)); return p

    def cast(self, t):
        k = keys(t, (0, 0.), (0.3, 0.7), (0.5, 1.), (0.78, 1.), (1, 0.)); z = keys(t, (0, 0.90), (0.32, 1.20), (0.5, 0.63), (0.78, 0.63), (1, 0.90)); p = self.p = guard(self.b, sink=0.05 + 0.20 * keys(t, (0.3, 0.), (0.5, 1.), (0.78, 1.), (1, 0.)), left=(0.26, 0.16), right=(-0.28, -0.18), lean=6 - 4 * k, shift=0.02)
        self.shield(p, (0.46, 0.10, z), (1, 0.05, 0.06), ground=True); self.hand(keys(t, (0, (0.10, -0.36, 0.95)), (0.45, (0.02, -0.34, 1.80)), (0.8, (0.02, -0.34, 1.76)), (1, (0.10, -0.36, 0.95))), keys(t, (0, (0.75, -0.1, 0.55)), (0.45, (0.10, -0.12, 1)), (0.8, (0.10, -0.12, 1)), (1, (0.75, -0.1, 0.55))), ground=True); return p


class Breaker(Moves):
    stand = dict(sink=0.05, left=(0.16, 0.18), right=(-0.16, -0.20), yaw=-22, lean=6)
    SHOULDER = ((0.24, -0.15, -0.04), (-0.80, -0.16, 0.42), (0.42, 0.0, 0.8))

    def arms(self, p, mode, t):
        self.p = p; s = math.sin(TAU * t); spot, tip, up = self.SHOULDER; self.hand((spot[0], spot[1], spot[2] + 0.006 * s), tip, up, elbow=at(0.1, -0.5, -0.9))
        if mode == "idle": q, _ = chest(p, 0.16, 0.27, -0.46); p.reach("L", q, at(-0.7, 0.7, -0.2)); p.curl("L", 0.7)
        return p

    def drops(self): return (("W", (0.25, -0.66, 0.09), (0.55, -0.8, 0), (0.8, 0.55, 0.0), lambda p: (p.bar("R")[0], p.bar("R")[1], at(0, 0, 1))),)
    def stow(self, p): beside(p, "W", (-0.30, -0.62, 0.09), (0.95, 0.20, 0), (0.2, -0.95, 0.0)); return p

    def two(self, spot, tip, up=(0, 0, 1), choke=0.0):
        a, d, u = lay(self.p, "W", spot, tip, up); self.p.grip("L", a - d * 0.14, d); self.p.grip("R", a + d * (0.06 + choke), d); return a

    def attack(self, t):
        up = keys(t, (0, 0.), (0.34, 1.), (0.5, 0.), (1, 0.)); dn = keys(t, (0.34, 0.), (0.5, 1.), (0.68, 1.), (1, 0.)); f = keys(t, (0.22, 0.16), (0.46, 0.50), (0.75, 0.48), (1, 0.18))
        self.p = guard(self.b, sink=0.05 - 0.03 * up + 0.17 * dn, left=(f, 0.17, 0.10 * math.sin(math.pi * min(1, max(0, (t - 0.22) / 0.24)))), right=(-0.20, -0.20), yaw=-22 + 14 * dn, twist=-14 * up + 4 * dn, lean=6 - 20 * up + 40 * dn, shift=-0.05 * up + 0.20 * dn)
        self.two(keys(t, (0, (0.26, -0.16, 1.28)), (0.34, (0.02, -0.06, 1.86)), (0.42, (0.42, -0.03, 1.72)), (0.5, (0.74, 0.0, 0.62)), (0.68, (0.72, 0.0, 0.62)), (1, (0.26, -0.16, 1.26))), keys(t, (0, (-0.75, -0.16, 0.5)), (0.34, (-0.80, -0.10, -0.10)), (0.42, (0.10, 0., 1.)), (0.5, (0.76, 0.0, -0.62)), (0.68, (0.76, 0.0, -0.60)), (0.85, (0.35, -0.1, 0.9)), (1, (-0.75, -0.16, 0.45))), keys(t, (0, (0.4, 0, 0.8)), (0.34, (0.1, 0, 1)), (0.42, (-1, 0, 0.1)), (0.5, (0.62, 0, 0.76)), (0.7, (0.62, 0, 0.76)), (0.85, (-0.9, 0, 0.35)), (1, (0.4, 0, 0.8))), choke=keys(t, (0, 0.2), (0.34, 0.22), (0.5, 0.0), (0.7, 0.0), (1, 0.2)))
        return self.p

    def cast(self, t):
        a = keys(t, (0, -60.), (0.32, -125.), (0.5, 0.), (0.66, 105.), (0.78, 112.), (1, -60.)); r = math.radians(a); z = keys(t, (0, 1.2), (0.32, 1.12), (0.5, 0.95), (0.66, 1.02), (1, 1.2)); y = keys(t, (0, -12.), (0.32, -62.), (0.5, 2.), (0.66, 58.), (0.8, 55.), (1, -12.))
        self.p = guard(self.b, sink=keys(t, (0, 0.05), (0.32, 0.10), (0.66, 0.13), (1, 0.05)), left=(0.26, 0.20), right=(-0.22, -0.24), yaw=-22 + y * 0.35, twist=y, lean=12, shift=keys(t, (0, 0.), (0.32, -0.07), (0.5, 0.06), (1, 0.)))
        self.two((0.16 + 0.34 * math.cos(r), 0.34 * math.sin(r), z), (math.cos(r), math.sin(r), keys(t, (0, 0.35), (0.32, 0.10), (0.5, -0.22), (0.66, 0.10), (1, 0.35))), choke=0.04); return self.p

    def shoot(self, t):
        k = keys(t, (0, -0.4), (0.17, -1.), (0.33, 0.8), (0.55, 1.), (0.95, 0.)); self.p = p = guard(self.b, sink=0.10 - 0.04 * k, left=(0.18, 0.18), right=(-0.16, -0.20), yaw=-22, twist=20 * -k, lean=14 + 4 * k, shift=0.05 * k); spot, tip, up = self.SHOULDER; self.hand(spot, tip, up, elbow=at(0.1, -0.5, -0.9))
        p.reach("L", at(0.22 + 0.42 * k, 0.30 - 0.06 * k, 1.02 + 0.42 * k) * self.b.tall, at(-0.4, 0.8, -0.4)); p.curl("L", 0.9 if k < 0 else 0.1); return p


class Outrider(Moves):
    stand = dict(sink=0.045, yaw=-34, lean=7)

    def rifle(self, spot, tip, up=(0, 0, 1), ground=False, fore=0.36, elbow=(-0.4, -0.9, -0.5)):
        p = self.p; a, d, u = (lay if ground else hold)(p, "W", spot, tip, up); u = (u - d * u.dot(d)).normalized(); p.grip("R", a - u * 0.036 - d * 0.018, (u * 0.95 - d * -0.25).normalized(), elbow=at(*elbow)); p.grip("L", a + d * fore - u * 0.012, d, elbow=at(-0.1, 0.45, -1)); return a

    def arms(self, p, mode, t):
        self.p = p; s = math.sin(TAU * t)
        if mode == "idle": self.rifle((0.27, -0.12, -0.28 + 0.004 * s), (0.42, 0.70, -0.42))
        elif mode == "walk": self.rifle((0.27, -0.12, -0.27 + 0.008 * math.sin(2 * TAU * t)), (0.38, 0.78, -0.22 + 0.03 * s))
        else: self.rifle((0.26, -0.14, -0.24 + 0.02 * math.sin(2 * TAU * t)), (0.32, 0.80, 0.26 + 0.05 * s))
        return p

    def drops(self): return (("W", (0.30, -0.60, 0.04), (0.85, -0.5, 0), (0.5, 0.85, 0.1), lambda p: (p.bar("R")[0], at(0.8, 0.4, -0.1), at(0, 0, 1))),)
    def stow(self, p): beside(p, "W", (-0.10, -0.52, 0.04), (0.95, 0.25, 0), (0.25, -0.95, 0.1)); return p

    def aim(self, k, kick=0.0, sink=0.06):
        self.p = p = guard(self.b, sink=sink, left=(0.24, 0.13), right=(-0.24, -0.16), yaw=-42, twist=-34 * k, lean=7 + 5 * k - 9 * kick, shift=0.03 - 0.05 * kick)
        ready, _ = chest(p, 0.17, -0.15, -0.29); r = self.b.tall; a = Vector((ready.x / r, ready.y / r, ready.z / r)); goal = at(0.36 - 0.075 * kick, -0.13, 1.405 + 0.012 * kick); w = a.lerp(goal, k); self.rifle((-w.y, w.x, w.z), (0.72 + 0.28 * k, 0.42 * (1 - k) + 0.02, -0.36 * (1 - k) + 0.10 * kick), ground=True, fore=0.36); p.look(pitch=8 * k, roll=-14 * k); return p

    def shoot(self, t): return self.aim(keys(t, (0, 0.55), (0.17, 1.), (0.66, 1.), (0.95, 0.4)), keys(t, (0.17, 0.), (0.30, 1.), (0.36, 1.), (0.7, 0.)))

    def attack(self, t):
        k = keys(t, (0, 0.), (0.32, -1.), (0.5, 1.), (0.66, 0.9), (1, 0.)); g = max(0, k); w = max(0, -k); self.p = guard(self.b, sink=0.05 + 0.08 * g, left=(0.20 + 0.26 * keys(t, (0.3, 0.), (0.48, 1.), (0.75, 1.), (1, 0.)), 0.15), yaw=-34 + 12 * g, twist=-30 * w + 14 * g - 8, lean=7 - 6 * w + 14 * g, shift=-0.07 * w + 0.17 * g)
        self.rifle(keys(t, (0, (0.17, -0.15, 1.03)), (0.32, (-0.02, -0.26, 1.16)), (0.5, (0.66, -0.06, 1.24)), (0.66, (0.62, -0.05, 1.22)), (1, (0.17, -0.15, 1.03))), keys(t, (0, (0.72, 0.42, -0.36)), (0.32, (0.95, 0.12, 0.02)), (0.5, (1, 0.03, 0.03)), (0.66, (1, 0.05, 0.)), (1, (0.72, 0.42, -0.36))), ground=True, fore=0.33); return self.p

    def cast(self, t):
        k = keys(t, (0, 0.), (0.42, 1.), (0.72, 1.), (1, 0.)); self.p = p = guard(self.b, sink=0.045 + 0.37 * k, left=(0.19 + 0.14 * k, 0.15), right=(-0.21 - 0.12 * k, -0.16, 0.05 * k, 45 * k), yaw=-34 + 18 * k, lean=7 + 26 * k, open=30 - 20 * k)
        a, d, u = lay(p, "W", keys(t, (0, (0.17, -0.18, 1.03)), (0.42, (0.02, -0.38, 0.62)), (0.72, (0.02, -0.38, 0.62)), (1, (0.17, -0.18, 1.03))), keys(t, (0, (0.6, 0.3, 0.2)), (0.42, (0.25, -0.05, 1)), (0.72, (0.25, -0.05, 1)), (1, (0.7, 0.4, -0.3))), (-1, 0, 0.3)); p.grip("R", a, d)
        g = keys(t, (0, (0.35, 0.14, 1.0)), (0.3, (0.40, 0.16, 0.7)), (0.5, (0.56, 0.12, 0.13)), (0.72, (0.54, 0.12, 0.15)), (1, (0.35, 0.14, 1.0))); p.reach("L", at(*g) * self.b.tall, at(-0.2, 0.9, 0)); p.curl("L", 0.25); return p


class Operator(Moves):
    stand = dict(sink=0.035, left=(0.13, 0.13), right=(-0.14, -0.15), yaw=-18, lean=6)

    def screen(self, spot=(0.30, 0.10, -0.24), tip=(0.80, -0.10, -0.50), up=(0.5, 0, 0.8), ground=False):
        a, d, u = (lay if ground else hold)(self.p, "S", spot, tip, up); self.p.grip("L", a + u * (0.02 if not ground else 0.045), (u + at(0, 0.5, 0)).normalized(), close=0.6, elbow=at(-0.3, 0.6, -0.9)); return a, d, u

    def arc(self, spot, tip, ground=False, up=(0, 0, 1), elbow=(-0.5, -0.7, -0.6)):
        a, d, u = (lay if ground else hold)(self.p, "W", spot, tip, up); self.p.grip("R", a - u * 0.030, u, elbow=at(*elbow)); return a

    def arms(self, p, mode, t):
        self.p = p; s = math.sin(TAU * t)
        if mode == "run": self.screen((0.24, 0.16, -0.26), (0.7, -0.3, -0.5)); self.arc((0.10 - 0.18 * s, -0.30, -0.32), (0.9, 0, -0.3 - 0.3 * s))
        else:
            self.screen((0.30, 0.10, -0.24 + 0.004 * s)); p.look(pitch=14 if mode == "idle" else 6, yaw=6); self.arc((0.10 - (0.10 * s if mode == "walk" else 0), -0.30, -0.44), (0.75, 0.0, -0.65))
        return p

    def drops(self): return (("W", (0.45, -0.55, 0.03), (0.6, -0.8, 0), (0.8, 0.6, 0.1), lambda p: (p.bar("R")[0], at(1, 0, 0), at(0, 0, 1))), ("S", (0.35, 0.62, 0.03), (0.0, 0.1, -1), (0.8, 0.5, 0), lambda p: (p.bar("L")[0], at(0.8, 0, -0.5), at(0.5, 0, 0.8))))
    def stow(self, p): beside(p, "W", (0.20, -0.50, 0.03), (0.9, 0.4, 0), (0.4, -0.9, 0.1)); beside(p, "S", (0.35, 0.50, 0.03), (0.0, 0.1, -1), (0.9, 0.3, 0)); return p

    def attack(self, t):
        k = keys(t, (0, 0.), (0.32, -1.), (0.5, 1.), (0.64, 0.95), (1, 0.)); g, w = max(0, k), max(0, -k); self.p = guard(self.b, sink=0.04 + 0.08 * g, left=(0.13, 0.13), right=(-0.14 + 0.46 * keys(t, (0.3, 0.), (0.48, 1.), (0.72, 1.), (1, 0.)), -0.13), yaw=-18 + 26 * g, twist=-34 * w + 26 * g - 4, lean=6 - 5 * w + 14 * g, shift=-0.05 * w + 0.20 * g, open=20)
        self.screen((0.22, 0.20, -0.24)); self.arc(keys(t, (0, (0.10, -0.30, 0.92)), (0.32, (-0.12, -0.34, 1.20)), (0.5, (0.86, -0.06, 1.30)), (0.64, (0.82, -0.06, 1.28)), (1, (0.10, -0.30, 0.92))), keys(t, (0, (0.8, 0, -0.5)), (0.32, (0.95, 0.1, 0.2)), (0.5, (1, 0.05, -0.02)), (0.64, (1, 0.05, 0.)), (1, (0.8, 0, -0.5))), True); return self.p

    def shoot(self, t):
        k = keys(t, (0, 0.6), (0.17, 1.), (0.66, 1.), (0.95, 0.35)); r = keys(t, (0.17, 0.), (0.30, 1.), (0.36, 1.), (0.7, 0.)); self.p = guard(self.b, sink=0.05, left=(0.14, 0.14), right=(-0.16, -0.15), yaw=-18 + 30 * k, twist=30 * k, lean=5 - 5 * r); self.screen((0.24, 0.16, -0.24)); self.arc((0.10 + (0.60 - 0.09 * r) * k, -0.28 + 0.18 * k, 0.92 + (0.50 + 0.07 * r) * k), (1, 0.03, -0.5 + 0.5 * k + 0.32 * r), True); return self.p

    def cast(self, t):
        k = keys(t, (0, 0.), (0.25, -0.4), (0.5, 1.), (0.75, 1.), (1, 0.)); g = max(0, k); self.p = p = guard(self.b, sink=0.04 + 0.05 * max(0, -k), left=(0.14, 0.16), right=(-0.14, -0.17), yaw=-18 + 18 * g, lean=6 + 10 * max(0, -k) - 12 * g)
        self.screen((0.30 - 0.04 * g, 0.10 + 0.08 * g, 1.08 + 0.58 * g), (0.80, -0.1, -0.5 + 0.55 * g), (0.5 - 0.5 * g, 0, 0.8 + 0.2 * g), True); self.arc((0.10 + 0.05 * g, -0.30 - 0.22 * g, 0.92 + 0.30 * g), (0.8, -0.5 * g, -0.5 + 0.2 * g), True); p.look(pitch=-16 * g); return p


class Burner(Moves):
    stand = dict(sink=0.05, left=(0.18, 0.17), right=(-0.20, -0.19), yaw=-30, lean=7)

    def pole(self, spot, tip, ground=False, fore=0.33):
        a, d, u = (lay if ground else hold)(self.p, "W", spot, tip); self.p.grip("R", a - d * 0.06, d, elbow=at(-0.7, -0.7, -0.2)); self.p.grip("L", a + d * fore, d, elbow=at(-0.1, 0.6, -0.9)); return a

    def arms(self, p, mode, t):
        self.p = p; s = math.sin(TAU * t)
        if mode == "idle": self.pole((0.20, -0.25, -0.34 + 0.004 * s), (0.84, 0.40, -0.10))
        elif mode == "walk": self.pole((0.20, -0.24, -0.33), (0.80, 0.48, -0.02 + 0.04 * s))
        else: self.pole((0.18, -0.24, -0.29), (0.70, 0.56, 0.24 + 0.06 * s))
        return p

    def drops(self): return (("W", (0.35, -0.60, 0.04), (0.9, -0.4, 0), (0, 0, 1), lambda p: (p.bar("R")[0], at(0.9, 0.3, -0.2), at(0, 0, 1))),)
    def stow(self, p): beside(p, "W", (0.0, -0.58, 0.05), (0.95, -0.15, 0), (0, 0, 1)); return p

    def attack(self, t):
        a = keys(t, (0, -10.), (0.3, -72.), (0.5, 0.), (0.68, 62.), (0.8, 60.), (1, -5.)); r = math.radians(a); self.p = guard(self.b, sink=0.09, left=(0.22, 0.19), right=(-0.22, -0.21), yaw=-30 + a * 0.25, twist=a * 0.62 - 6, lean=12, shift=0.03); c, _ = chest(self.p, 0.08, -0.20, -0.32); k = self.b.tall; self.pole((-c.y / k, c.x / k, c.z / k), (math.cos(r), math.sin(r) + 0.12, -0.10), True); return self.p

    def shoot(self, t):
        w = math.sin(TAU * t * 2); k = keys(t, (0, 0.7), (0.17, 1.), (0.8, 1.), (1, 0.7)); self.p = guard(self.b, sink=0.10, left=(0.28, 0.17), right=(-0.26, -0.20), yaw=-34, twist=-10, lean=10 - 5 * k, shift=-0.02); self.pole((0.14 - 0.02 * w, -0.20, 1.06), (1, 0.05 + 0.04 * w, 0.02 + 0.03 * w), True); return self.p

    def cast(self, t):
        k = keys(t, (0, 0.), (0.28, -0.6), (0.5, 1.), (0.78, 1.), (1, 0.)); g = max(0, k); self.p = guard(self.b, sink=0.06 + 0.08 * max(0, -k), left=(0.26, 0.18), right=(-0.24, -0.20), yaw=-30, twist=-8, lean=8 - 20 * g + 10 * max(0, -k), shift=-0.03 * g); self.pole((0.12 + 0.03 * g, -0.22, 1.0 + 0.16 * g), (0.9 - 0.32 * g, 0.18, -0.22 + 1.02 * g + 0.3 * min(0, k)), True); return self.p


class Medic(Moves):
    stand = dict(sink=0.035, left=(0.13, 0.13), right=(-0.15, -0.15), yaw=-20, lean=5)

    def gun(self, spot, tip, ground=False, up=(0, 0, 1), elbow=(-0.6, -0.6, -0.6)):
        a, d, u = (lay if ground else hold)(self.p, "W", spot, tip, up); self.p.grip("R", a - u * 0.040, u, elbow=at(*elbow)); return a, d, u

    def arms(self, p, mode, t):
        self.p = p; s = math.sin(TAU * t)
        if mode == "idle": self.gun((0.20, -0.22, -0.26 + 0.004 * s), (0.72, 0.30, 0.55)); q, _ = chest(p, 0.17, 0.13, -0.13); p.reach("L", q, at(-0.2, 0.9, -0.5)); p.curl("L", 0.8)
        elif mode == "walk": self.gun((0.10 - 0.10 * s, -0.29, -0.40), (0.9, 0.05, -0.2 - 0.2 * s))
        else: self.gun((0.12 - 0.18 * s, -0.28, -0.28), (0.8, 0.1, 0.3 - 0.3 * s))
        return p

    def drops(self): return (("W", (0.45, -0.52, 0.03), (0.7, -0.7, 0), (0.7, 0.7, 0.1), lambda p: (p.bar("R")[0], at(1, 0, 0), at(0, 0, 1))),)
    def stow(self, p): beside(p, "W", (0.28, -0.50, 0.03), (0.9, 0.4, 0), (0.4, -0.9, 0.1)); return p

    def attack(self, t):
        k = keys(t, (0, 0.), (0.32, -1.), (0.5, 1.), (0.64, 0.95), (1, 0.)); g, w = max(0, k), max(0, -k); self.p = p = guard(self.b, sink=0.04 + 0.09 * g, left=(0.13 + 0.26 * keys(t, (0.28, 0.), (0.47, 1.), (0.75, 1.), (1, 0.)), 0.13), yaw=-20 + 20 * g, twist=-40 * w + 28 * g - 4, lean=5 - 4 * w + 18 * g, shift=-0.05 * w + 0.19 * g)
        self.gun(keys(t, (0, (0.20, -0.22, 1.06)), (0.32, (-0.10, -0.36, 1.46)), (0.5, (0.84, 0.0, 1.22)), (0.64, (0.80, 0.02, 1.16)), (1, (0.20, -0.22, 1.06))), keys(t, (0, (0.7, 0.3, 0.5)), (0.32, (0.85, 0.1, 0.35)), (0.5, (1, 0.05, -0.22)), (0.64, (1, 0.05, -0.3)), (1, (0.7, 0.3, 0.5))), True); q, _ = chest(p, 0.24 + 0.1 * w, 0.24, -0.16); p.reach("L", q, at(-0.3, 0.8, -0.6)); p.curl("L", 0.5); return p

    def shoot(self, t):
        k = keys(t, (0, 0.6), (0.17, 1.), (0.66, 1.), (0.95, 0.35)); r = keys(t, (0.17, 0.), (0.30, 1.), (0.36, 1.), (0.7, 0.)); self.p = p = guard(self.b, sink=0.05, left=(0.18, 0.14), right=(-0.18, -0.16), yaw=-22, twist=-8 * k, lean=6 - 5 * r); a, d, u = self.gun((0.20 + (0.40 - 0.08 * r) * k, -0.20 + 0.14 * k, 1.06 + (0.36 + 0.05 * r) * k), (1, 0.3 - 0.27 * k, 0.4 - 0.4 * k + 0.25 * r), True); p.grip("L", a - u * 0.105 + at(0.01, 0.03, 0), (u + at(0, 0.5, 0)).normalized(), elbow=at(-0.2, 0.7, -0.8)); return p

    def cast(self, t):
        k = keys(t, (0, 0.), (0.28, -1.), (0.5, 1.), (0.76, 1.), (1, 0.)); g, w = max(0, k), max(0, -k); self.p = p = guard(self.b, sink=0.04 + 0.06 * w, left=(0.18, 0.14), right=(-0.16, -0.16), yaw=-20 + 14 * g, twist=22 * w - 14 * g, lean=6 + 10 * w - 9 * g, shift=0.05 * g); self.gun((0.12, -0.26 - 0.08 * g, -0.34), (0.8, 0.1 - 0.4 * g, 0.2))
        p.reach("L", at(*keys(t, (0, (0.16, 0.14, 1.2)), (0.28, (0.12, 0.10, 0.98)), (0.5, (0.52, 0.16, 1.78)), (0.76, (0.50, 0.18, 1.76)), (1, (0.16, 0.14, 1.2)))) * self.b.tall, at(-0.3, 0.9, -0.3)); p.curl("L", 0.7 * (1 - g) + 0.05); p.look(pitch=-10 * g); return p


# ---------------------------------------------------------------- townspeople and enemies

class Folk(Moves):
    """Stands and walks as recorded, with small habits. `clips` names the idle and work clips."""
    use = ("idle", "walk"); clips = {"idle": ("m_idle_breathe_01", 0.0, 1.0), "work": ("m_work_mid", 0.0, 0.5)}
    FRAMES = {**Moves.FRAMES, "idle": (6, 3, True), "work": (8, 7, True)}

    def __init__(self, b, sex="m", idle=None, work=None, walk=None, lean=0.0, hands=None, long=None):
        """`long` is (frames, frames a second) of an idle that has something to tell."""
        super().__init__(b, sex); self.i, self.w, self.k, self.lean, self.hands = idle or f"{sex}_idle_breathe_01", work, walk or f"{sex}_walk_neutral", lean, hands
        if long: self.FRAMES = {**self.FRAMES, "idle": (*long, True)}
        self.use = ("idle", "walk") + (("work",) if work else ())

    def loop(self, spec, t, span=1.0):
        """A stretch of a clip, there and back, so that it closes."""
        name, a, z = spec if isinstance(spec, tuple) else (spec, 0.0, span); return Pose.of(self.b, name, a + (z - a) * (0.5 - 0.5 * math.cos(TAU * t)), False)

    def finish(self, p, mode, t): self.p = p; p.bend(pitch=self.lean) if self.lean else p; p.look(pitch=self.lean * -0.5) if self.lean else p; return self.hands(self, p, mode, t) or p if self.hands else p
    def idle(self, t): return self.finish(self.loop(self.i, t), "idle", t)
    def walk(self, t): return self.finish(Pose.of(self.b, self.k, t), "walk", t)
    def work(self, t): return self.finish(self.loop(self.w, t), "work", t)


def carry(side, spot, elbow=None, close=0.4):
    """Keeps one hand at a place on the chest."""
    def go(self, p, mode, t): q, _ = chest(p, *spot); p.reach(side, q, elbow or at(-0.3, 0.8 if side == "L" else -0.8, -0.6)); p.curl(side, close)
    return go


def still(kind, always=False):
    """What the hands do while a person stands: folded, hips, back, warm, wipe, hug, ear, brow, belt."""
    def go(self, p, mode, t):
        if mode != "idle" and not (always and mode == "walk"): return
        s, c, k = math.sin(TAU * t), math.cos(TAU * t), p.b.tall; near = lambda f, l, u: chest(p, f, l, u)[0]; hip = lambda f, l, u: p.place()["Pelvis"] + at(f, l, u) * k; head = lambda f, l, u: p.place()["Head"] + (p.R["Head"] @ p.b.rot["Head"].inverted()) @ (at(f, l, u) * k)
        down = lambda o: at(-0.1, 0.7 * o, -0.8); out = lambda o: at(-0.35, 1.0 * o, 0.0); spots = {}
        if kind == "folded": spots = {"L": (near(0.195, -0.050, -0.075), at(0.1, 0.9, -0.8), 0.6), "R": (near(0.240, 0.050, -0.045 + 0.003 * s), at(0.1, -0.9, -0.8), 0.5)}; p.look(yaw=8 * s, pitch=2)
        elif kind == "hips": spots = {x: (hip(0.03, 0.185 * o, 0.09), out(o), 0.45) for x, o in (("L", 1), ("R", -1))}; p.bend(pitch=-3); p.look(yaw=-10 * s, pitch=4)
        elif kind == "back": spots = {"L": (hip(-0.205, -0.02, 0.10), out(1), 0.5), "R": (hip(-0.215, 0.02, 0.075), out(-1), 0.6)}; p.bend(pitch=-4); p.look(yaw=12 * s, pitch=-3)
        elif kind == "warm": spots = {"L": (near(0.235, 0.045 + 0.006 * s, -0.10 + 0.010 * s), down(1), 0.55), "R": (near(0.245, -0.045 - 0.006 * s, -0.09 - 0.010 * s), down(-1), 0.55)}; p.bend(pitch=5); p.look(pitch=16 + 2 * c)
        elif kind == "wipe": spots = {"L": (near(0.245, 0.055, -0.275), down(1), 0.35), "R": (near(0.265 + 0.012 * c, -0.030 + 0.030 * s, -0.240), down(-1), 0.4)}; p.look(pitch=16, yaw=4)
        elif kind == "hug": spots = {"L": (near(0.165, 0.02, -0.105), down(1), 0.75), "R": (near(0.175, -0.055, -0.185 + 0.004 * s), down(-1), 0.75)}; p.bend(pitch=5); p.look(yaw=9 * s, pitch=6)
        elif kind == "ear": spots = {"R": (head(0.02, -0.135, 0.015), at(0.25, -1.0, -0.35), 0.35), "L": (near(0.20, 0.02, -0.29), down(1), 0.45)}; p.look(roll=-9, yaw=14, pitch=8 + 2 * s)
        elif kind == "brow": spots = {"R": (head(0.13, -0.085, 0.115), at(0.35, -1.0, -0.1), 0.12), "L": (hip(0.03, 0.185, 0.09), out(1), 0.45)}; p.look(yaw=14 * s, pitch=-4)
        elif kind == "belt": spots = {x: (hip(0.135, 0.115 * o, 0.085), at(-0.5, 0.9 * o, -0.3), 0.6) for x, o in (("L", 1), ("R", -1))}; p.look(yaw=16 * s)
        for side, (goal, elbow, close) in spots.items(): p.reach(side, goal, elbow); p.curl(side, close)
    return go


def put(p, side, goal, elbow, close): p.reach(side, goal, elbow); p.curl(side, close)
def bump(t, a, b, c, d): return keys(t, (a, 0.), (b, 1.), (c, 1.), (d, 0.))


def stick(self, p, mode, t):
    """An old body and its stick: both hands on it when it stands, one when it goes."""
    k, L = p.b.tall, 0.92; s = math.sin(TAU * t)
    if mode == "idle":
        up = bump(t, 0.42, 0.55, 0.80, 0.95); p.bend(yaw=5 * up); p.look(yaw=30 * up + 3 * s, pitch=8 - 16 * up); top = at(0.25 + 0.004 * s, -0.02, L - 0.010) * k; foot = at(0.36, -0.06, 0.0) * k; d = (top - foot).normalized()
        p.tool("W", top, d, at(1, 0, 0)); p.grip("R", top - d * 0.03 * k, d, elbow=at(-0.2, -0.9, -0.6)); q = top + at(-0.055, 0.045, 0.055) * k; put(p, "L", q, at(-0.2, 0.9, -0.6), 0.55); return
    x = (t + 0.30) % 1.0; down = x < 0.60; f = 0.50 - 0.75 * (x / 0.60) * 1.0 if down else -0.25 + 0.75 * ease((x - 0.60) / 0.40); lift = 0.0 if down else 0.10 * math.sin(math.pi * (x - 0.60) / 0.40)
    foot = at(f * 0.8 + 0.06, -0.29, lift); hx = 0.24 + 0.30 * (f - 0.1); high = math.sqrt(max(0.1, L * L - (f * 0.8 + 0.06 - hx) ** 2)) + lift; top = at(hx, -0.27, high) * k; d = (top - foot * k).normalized(); p.tool("W", top, d, at(1, 0, 0)); p.grip("R", top - d * 0.03 * k, d, elbow=at(-0.7, -0.6, -0.4)); p.look(pitch=8)


def mend(self, p, mode, t):
    """A small radio in the left hand and a screwdriver in the right. Then she holds it to her ear."""
    if mode != "idle":
        a, d, u = hold(p, "S", (0.20, 0.13, -0.22), (0.8, -0.3, 0.1), (0, 0, 1)); p.grip("L", a - u * 0.045, (u + at(0, 0.4, 0)).normalized(), close=0.7, elbow=at(-0.3, 0.7, -0.9)); p.tool("W", p.bar("R")[0], p.bar("R")[1], at(0, 0, 1)); return
    e = bump(t, 0.55, 0.68, 0.86, 0.99); s = math.sin(TAU * t * 4) * (1 - e); p.bend(pitch=5 - 5 * e); p.look(pitch=12 - 10 * e, roll=13 * e, yaw=-6 * (1 - e) + 14 * e)
    lerp = lambda a, b: tuple(x + (y - x) * e for x, y in zip(a, b)); a, d, u = hold(p, "S", lerp((0.27, 0.050, -0.17), (0.085, 0.150, 0.215)), lerp((0.62, -0.10, 0.75), (0.25, 0.95, 0.10)), lerp((-0.75, 0, 0.62), (0.1, 0, 1)))
    p.grip("L", a - u * 0.045, (u + at(0, 0.4, 0)).normalized(), close=0.7, elbow=at(-0.3, 0.8, -0.8)); w, tip, _ = hold(p, "W", lerp((0.245, -0.055, -0.045), (0.24, -0.09, -0.20)), lerp((0.10, 0.55, -0.80), (0.8, 0.4, -0.2)), (math.cos(s), 0, math.sin(s))); p.grip("R", w, -tip, close=0.8, elbow=at(-0.2, -0.9, -0.5), roll=16 * s)


def crate(self, p, mode, t):
    """Resting with one foot on the crate; on the way it is in his arms."""
    k = p.b.tall; s = math.sin(TAU * t)
    if mode != "idle":
        a, d, u = hold(p, "S", (0.35, 0.0, -0.44), (1, 0, 0.12), (-0.12, 0, 1)); q = p.R["Spine2"] @ p.b.rot["Spine2"].inverted()
        for side, o in (("L", 1), ("R", -1)): p.grip(side, a + q @ at(0.02, 0.235 * o, -0.02) * k, q @ at(1, 0.0, 0.15), close=0.6, elbow=at(-0.8, 0.8 * o, -0.4))
        p.bend(pitch=-9); p.look(pitch=6); return
    wipe = bump(t, 0.30, 0.42, 0.78, 0.92); rub = math.sin(TAU * t * 5) * wipe; lay(p, "S", (0.40, 0.045, 0.150), (1, 0.18, 0), (0, 0, 1)); feet = p.feet(); p.P += at(0.05, -0.02, -0.035) * k; p.pin(feet); p.step("L", at(0.30, 0.16, 0.305), 10); p.step("R", at(-0.10, -0.13, 0) * k, -18); p.bend(pitch=22 - 6 * wipe + 1.5 * s, yaw=8 - 10 * wipe); p.look(pitch=-24 + 22 * wipe, yaw=-16 + 12 * wipe)
    knee = p.place()["L Calf"]; put(p, "L", knee + at(0.0, 0.01, 0.075) * k, at(-0.5, 0.9, 0.1), 0.35); p.spin("L Hand", turn(0, 30)); head = p.place()["Head"]; q = p.R["Head"] @ p.b.rot["Head"].inverted(); rest_ = knee + at(-0.10, -0.10, 0.085) * k; goal = head + q @ (at(0.115, -0.075 + 0.03 * rub, 0.105) * k)
    put(p, "R", rest_.lerp(goal, wipe), at(0.0, -1.0, -0.5), 0.40 - 0.2 * wipe)


def smoke(self, p, mode, t):
    """The left arm across, the right elbow on it, a cigarette that goes up and comes down."""
    if mode == "idle":
        m = bump(t, 0.12, 0.28, 0.44, 0.60); out = bump(t, 0.52, 0.62, 0.74, 0.92); k = p.b.tall; near = lambda f, l, u: chest(p, f, l, u)[0]; p.bend(pitch=-3 * out); p.look(yaw=16 * out - 5 * m, pitch=-10 + 6 * m - 8 * out); put(p, "L", near(0.215, -0.060, -0.185), at(0.0, 0.9, -0.8), 0.6)
        q = p.R["Head"] @ p.b.rot["Head"].inverted(); mouth = p.place()["Head"] + q @ (at(0.155, -0.075, -0.045) * k); put(p, "R", near(0.300, -0.115, 0.035).lerp(mouth, m), at(-0.1, -0.5, -1.0), 0.28)
    else: p.curl("R", 0.28)
    pos = p.place(); a = (pos["R Finger11"] + pos["R Finger21"]) / 2; _, thumb, d = p.bar("R"); p.tool("W", a, (d * 0.35 - p.b.palm["R"][2] * 0.0 + thumb * 0.55 + at(0.5, 0, 0)).normalized(), at(0, 0, 1))


def cup(self, p, mode, t):
    """A tin mug: a sip, then the warm eye on the street again. The other thumb sits in the belt."""
    if mode != "idle": h, thumb, d = p.bar("R"); p.curl("R", 0.6); p.tool("W", h, d, thumb); return
    k = p.b.tall; s = math.sin(TAU * t); m = bump(t, 0.30, 0.44, 0.58, 0.74); p.bend(pitch=-3 * m); p.look(yaw=14 * (1 - m) * math.sin(TAU * t - 0.6) - 3 * m, pitch=2 - 9 * m); q = p.R["Head"] @ p.b.rot["Head"].inverted(); mouth = p.place()["Head"] + q @ (at(0.150, -0.012, -0.050) * k)
    low, _ = chest(p, 0.235, -0.105, -0.130 + 0.004 * s); up = (at(0, 0, 1).lerp(q @ at(-0.75, 0, 0.66), m)).normalized(); a = low.lerp(mouth, m); p.tool("W", a, q @ at(0.3, -1, 0), up); p.grip("R", a, up, close=0.72, elbow=at(-0.2, -0.9, -0.8 + 0.5 * m)); hip = p.place()["Pelvis"] + at(0.135, 0.115, 0.085) * k; put(p, "L", hip, at(-0.5, 0.9, -0.3), 0.6)


def sweep(self, p, mode, t):
    """Two strokes of the broom, then he leans on it and looks who comes."""
    k = p.b.tall
    if mode != "idle": h, thumb, d = p.bar("R"); p.tool("W", h, (d + thumb * 0.1).normalized(), at(0, 0, 1)); p.curl("R", 0.9); return
    rest_ = bump(t, 0.56, 0.68, 0.88, 0.99); go = 1 - rest_; s = math.sin(TAU * t / 0.28) * go; lift = max(0.0, -math.cos(TAU * t / 0.28)) * 0.05 * go; feet = p.feet(); p.P += at(0.02, 0.012 * s, -0.03 * go) * k; p.pin(feet); p.step("L", at(0.12, 0.13, 0) * k, 10); p.step("R", at(-0.10, -0.12, 0) * k, -20)
    p.bend(pitch=16 * go + 3, yaw=11 * s); p.look(pitch=10 * go - 6 * rest_, yaw=-8 * s + 24 * rest_); lerp = lambda a, b: at(*(x + (y - x) * rest_ for x, y in zip(a, b))) * k
    top = lerp((0.20, -0.06 - 0.06 * s, 1.16), (0.24, -0.05, 1.22)); foot = lerp((0.60, 0.06 + 0.24 * s, 0.03 + lift), (0.36, 0.02, 0.02)); d = (top - foot).normalized(); p.tool("W", top, d, at(1, 0, 0)); p.grip("R", top - d * 0.05 * k, d, elbow=at(-0.3, -0.9, -0.4)); p.grip("L", top - d * (0.42 - 0.27 * rest_) * k, d, elbow=at(-0.2, 0.9, -0.5))


def sack(self, p, mode, t):
    """A sack on the right shoulder. Now and then he hitches it up."""
    k = p.b.tall; s = math.sin(TAU * t); jump = bump(t, 0.52, 0.60, 0.64, 0.74) if mode == "idle" else 0.0; dip = bump(t, 0.44, 0.52, 0.56, 0.62) if mode == "idle" else 0.0
    if mode == "idle": feet = p.feet(); p.P += at(0, 0.010 + 0.012 * s, -0.030 * dip) * k; p.pin(feet); p.look(yaw=16 * s)
    p.bend(roll=-7, pitch=5 + 4 * dip); p.look(roll=9, yaw=10); a, d, u = hold(p, "S", (0.020, -0.165, 0.300 + 0.035 * jump), (0.96, 0.22, 0.05), (0.05, 0.22, 1)); q = p.R["Spine2"] @ p.b.rot["Spine2"].inverted()
    put(p, "R", a + q @ (at(0.185, -0.045, -0.105) * k), at(0.4, -1.0, -0.7), 0.45)
    if mode == "idle": put(p, "L", p.place()["Pelvis"] + at(0.03, 0.185, 0.09) * k, at(-0.35, 1.0, 0.0), 0.45)


def eat(self, p, mode, t):
    """Sits on a box with his elbows near his knees: twice into the tin, once a look around."""
    k = p.b.tall; s = math.sin(TAU * t); one, two = bump(t, 0.06, 0.16, 0.24, 0.34), bump(t, 0.38, 0.48, 0.56, 0.66); up = max(one, two); see = bump(t, 0.68, 0.76, 0.90, 0.99); lay(p, "T", (-0.045, 0.0, 0.205), (0, 1, 0), (0, 0, 1)); p.P = at(-0.02, 0.0, 0.415 + 0.105) * 1.0
    p.spin("L Thigh", turn(0, -70)); p.spin("R Thigh", turn(0, -70)); p.step("L", at(0.46, 0.17, 0) * k, 10); p.step("R", at(0.36, -0.16, 0) * k, -14); p.bend(pitch=26 - 8 * see - 3 * up, yaw=4); p.look(pitch=2 + 6 * (1 - up) * (1 - see) - 16 * see, yaw=-4 + 34 * see)
    a, d, u = hold(p, "S", (0.265, 0.060, -0.215), (0.9, -0.2, -0.1), (-0.40, -0.05, 0.92)); p.grip("L", a - u * 0.010, u, close=0.75, elbow=at(-0.4, 0.7, -0.8)); q = p.R["Head"] @ p.b.rot["Head"].inverted(); mouth = p.place()["Head"] + q @ (at(0.150, -0.004, -0.052) * k); dig = a + u * (0.095 + 0.012 * math.sin(TAU * 3 * t) * (1 - see)) * k
    tip = dig.lerp(mouth, up); way = (-u + d * 0.35).normalized().lerp(q @ at(-0.8, 0.55, 0.0), up).normalized(); hand = tip - way * 0.075; p.tool("W", hand, way, at(0, 0, 1) if up > 0.5 else at(1, 0, 0.3)); put(p, "R", hand - way * 0.055 + at(-0.03, -0.045, -0.015), at(-0.2, -0.9, -0.7), 0.6)


def bundle(self, p, mode, t):
    """Arms folded, the weight going from one hip to the other, a long look down the street."""
    if mode != "idle": return
    s = math.sin(TAU * t); feet = p.feet(); p.P += at(0, 0.022 * s, -0.004 * abs(s)) * p.b.tall; p.pin(feet); p.bend(roll=-3.0 * s, pitch=-3); go = bump(t, 0.35, 0.48, 0.80, 0.94); near = lambda f, l, u: chest(p, f, l, u)[0]
    put(p, "L", near(0.200, -0.055, -0.085), at(0.1, 0.9, -0.8), 0.6); put(p, "R", near(0.236, 0.012, -0.060), at(0.1, -0.9, -0.8), 0.7); p.look(yaw=-26 * go + 6, pitch=-9 - 3 * go, roll=3 * s)


def keepsake(self, p, mode, t):
    """One hand holds the blanket closed, the other a photograph. He looks at it, then for that face among the people."""
    near = lambda f, l, u: chest(p, f, l, u)[0]; put(p, "L", near(0.215, 0.035, -0.090), at(-0.2, 0.9, -0.9), 0.85)
    if mode != "idle": h, thumb, d = p.bar("R"); p.tool("W", h, d, thumb); return
    up = bump(t, 0.42, 0.55, 0.86, 0.98); s = math.sin(TAU * t); p.look(pitch=8 - 22 * up, yaw=-10 + 4 * s * up); lerp = lambda a, b: tuple(x + (y - x) * up for x, y in zip(a, b))
    a, d, u = hold(p, "W", lerp((0.255, -0.095, -0.140 + 0.004 * s), (0.400, -0.130, 0.050)), lerp((0.34, 0.10, 0.94), (0.05, 0.05, 1.0)), (-0.94, 0.05, 0.34)); p.grip("R", a + d * 0.012, at(0.1, 1, 0.3).normalized(), close=0.45, elbow=at(-0.3, -0.8, -0.9))


def pole_hand(self, p, mode, t):
    """A long pole in the right hand, upright."""
    a, d, u = hold(p, "W", (0.20, -0.34, -0.16), (0.08, -0.05, 1) if mode != "walk" else (0.25, -0.05, 1), (1, 0, 0)); p.grip("R", a, d, elbow=at(-0.6, -0.8, -0.3))


def board_hand(self, p, mode, t):
    """A clipboard read in the left hand, a pencil in the right."""
    a, d, u = hold(p, "S", (0.29, 0.10, -0.20), (0.75, -0.1, -0.60), (0.6, 0, 0.75)); p.grip("L", a - u * 0.06, (u + at(0, 0.6, 0)).normalized(), close=0.6, elbow=at(-0.3, 0.7, -0.9))
    if mode == "idle": w = math.sin(TAU * t); q, _ = chest(p, 0.24, -0.02 + 0.015 * w, -0.10 + 0.01 * w); p.reach("R", q, at(-0.4, -0.8, -0.7)); p.curl("R", 0.6); p.look(pitch=16)


def hammer(self, t):
    """Forging: hammer in the right hand, the left holding the work."""
    k = keys(t, (0, 0.), (0.4, 1.), (0.55, 0.), (1, 0.)); self.p = p = guard(self.b, sink=0.07, left=(0.22, 0.16), right=(-0.18, -0.18), yaw=-20, twist=6 - 14 * k, lean=20 - 9 * k); a, d, u = lay(p, "W", (0.42 - 0.16 * k, -0.14 - 0.08 * k, 0.98 + 0.52 * k), (0.95 - 0.7 * k, 0.12, -0.15 + 0.95 * k), (0.2, 0, 1)); p.grip("R", a, d); p.reach("L", at(0.44, 0.12, 0.92) * self.b.tall, at(-0.2, 0.9, -0.4)); p.curl("L", 0.8); p.look(pitch=10); return p


class Raider(Warden):
    """Pipe in the right hand, clipboard in the left."""
    use = ("idle", "walk", "run", "attack", "hit", "die")
    def die(self, t): return fall(self.b, t, self.drops(), self.ready(), way=sit_and_tip)

    def shield(self, p, spot, face=(1, 0.12, 0.0), up=(0, 0, 1), ground=False):
        a, d, u = hold(p, "S", (0.27, 0.17, -0.22), (0.75, -0.1, -0.60), (0.6, 0, 0.75)); p.grip("L", a - u * 0.06, (u + at(0, 0.6, 0)).normalized(), close=0.6, elbow=at(-0.3, 0.7, -0.9))

    def drops(self): return (super().drops()[0], ("S", (0.20, 0.62, 0.02), (0.0, 0.1, -1), (0.8, 0.5, 0), lambda p: (p.bar("L")[0], at(0.8, 0, -0.5), at(0.5, 0, 0.8))))


class Nailer(Outrider):
    def die(self, t): return fall(self.b, t, self.drops(), self.ready(), side=True)

    use = ("idle", "walk", "run", "attack", "hit", "die"); stand = dict(sink=0.06, yaw=-34, lean=10)
    def attack(self, t): return self.aim(keys(t, (0, 0.), (0.32, 1.), (0.78, 1.), (1, 0.05)), keys(t, (0.40, 0.), (0.5, 1.), (0.56, 0.9), (0.82, 0.)), 0.09)


class Diver(Burner):
    """A boat hook in two hands. Reaches out, then drags."""
    def die(self, t): return fall(self.b, t, self.drops(), self.ready(), side=False)

    use = ("idle", "walk", "run", "attack", "hit", "die"); stand = dict(sink=0.06, left=(0.20, 0.20), right=(-0.20, -0.22), yaw=-26, lean=12)
    def walk(self, t): return self.arms(Pose.of(self.b, "m_walk_slow_01", t).bend(pitch=10), "walk", t)
    def arms(self, p, mode, t): self.p = p; s = math.sin(TAU * t); self.pole((0.10, -0.24, -0.34 + 0.006 * s), (0.72, 0.45, 0.42 + (0.05 * s if mode == "walk" else 0)), fore=0.46); return p

    def attack(self, t):
        k = keys(t, (0, 0.), (0.32, -1.), (0.5, 1.), (0.58, 1.), (0.82, -0.7), (1, 0.)); g, w = max(0, k), max(0, -k); d = keys(t, (0.58, 0.), (0.82, 1.), (1, 0.))
        self.p = guard(self.b, sink=0.08 + 0.10 * g + 0.05 * d, left=(0.22 + 0.24 * keys(t, (0.3, 0.), (0.48, 1.), (0.7, 1.), (1, 0.)), 0.18), right=(-0.22, -0.22), yaw=-26, twist=-34 * w + 18 * g, lean=12 - 8 * w + 14 * g, shift=0.18 * g - 0.12 * w)
        self.pole(keys(t, (0, (0.14, -0.24, 0.98)), (0.32, (-0.10, -0.32, 1.22)), (0.5, (0.52, -0.08, 1.10)), (0.58, (0.50, -0.08, 1.04)), (0.82, (-0.06, -0.26, 0.86)), (1, (0.14, -0.24, 0.98))), keys(t, (0, (0.72, 0.4, 0.4)), (0.32, (0.86, 0.15, 0.42)), (0.5, (1, 0.05, -0.12)), (0.58, (1, 0.05, -0.2)), (0.82, (0.95, 0.12, -0.08)), (1, (0.72, 0.4, 0.4))), True, 0.46); return self.p


class Clerk(Moves):
    """Reads from a script. The raised hand does the rest."""
    def die(self, t): return fall(self.b, t, self.drops(), self.ready(), side=False)

    use = ("idle", "walk", "run", "attack", "cast", "hit", "die"); stand = dict(sink=0.0, left=(0.03, 0.09), right=(-0.02, -0.09), yaw=0, lean=1, open=8)

    def script(self, lift=0.0):
        a, d, u = hold(self.p, "S", (0.30, 0.09, -0.19 + lift), (0.80, 0, -0.55), (0.55, 0, 0.8)); self.p.grip("L", a - u * 0.06, (u + at(0, 0.6, 0)).normalized(), close=0.6, elbow=at(-0.3, 0.6, -0.9))

    def arms(self, p, mode, t):
        self.p = p; self.script(); p.look(pitch=12 + 2 * math.sin(TAU * t), roll=5)
        if mode == "idle": q, _ = chest(p, 0.02, -0.25, -0.50); p.reach("R", q, at(-0.8, -0.4, -0.1)); p.curl("R", 0.2)
        return p

    def attack(self, t):
        k = keys(t, (0, 0.), (0.34, 0.45), (0.5, 1.), (0.78, 1.), (1, 0.)); self.p = p = guard(self.b, sink=0.02 * k, left=(0.03 + 0.20 * k, 0.09), right=(-0.05, -0.10), yaw=0, twist=20 * k, lean=1 + 7 * k, open=10, shift=0.06 * k); self.script(0.05 * k); q = at(*keys(t, (0, (0.02, -0.27, 0.84)), (0.34, (0.12, -0.30, 1.52)), (0.5, (0.60, -0.10, 1.50)), (0.78, (0.60, -0.08, 1.47)), (1, (0.02, -0.27, 0.84)))) * self.b.tall
        p.reach("R", q, at(-0.3, -0.8, -0.5)); p.spin("R Hand", turn(0, -50 * k)); p.curl("R", 0.05); p.look(roll=9 * k, pitch=-4 * k); return p

    def cast(self, t):
        k = keys(t, (0, 0.), (0.45, 1.), (0.75, 1.), (1, 0.)); self.p = p = guard(self.b, sink=0.0, left=(0.05, 0.10), right=(-0.05, -0.10), yaw=0, twist=0, lean=1 - 8 * k, open=10); self.script(0.04 * k); p.reach("R", at(0.10 + 0.05 * k, -0.27 - 0.10 * k, 0.84 + 0.98 * k) * self.b.tall, at(-0.2, -0.9, -0.2)); p.curl("R", 0.1); p.look(pitch=-22 * k); return p
    def drops(self): return (("S", (0.20, 0.62, 0.02), (0.0, 0.1, -1), (0.8, 0.5, 0), lambda p: (p.bar("L")[0], at(0.8, 0, -0.5), at(0.5, 0, 0.8))),)


class Snuffer(Burner):
    """A long pole with a cap for putting out lamps."""
    use = ("idle", "walk", "run", "attack", "cast", "hit", "die"); stand = dict(sink=0.02, left=(0.08, 0.11), right=(-0.08, -0.12), yaw=-10, lean=8)
    def walk(self, t): return self.arms(Pose.of(self.b, "m_walk_slow_01", t).bend(pitch=6), "walk", t)
    def die(self, t): return fall(self.b, t, self.drops(), self.ready(), way=fold_up)
    def arms(self, p, mode, t): self.p = p; pole_hand(self, p, mode, t); q, _ = chest(p, 0.17, 0.07, -0.20); p.reach("L", q, at(-0.2, 0.9, -0.5)); p.curl("L", 0.3); p.look(pitch=10); return p

    def attack(self, t):
        k = keys(t, (0, 0.), (0.32, -1.), (0.5, 1.), (0.66, 1.), (1, 0.)); g, w = max(0, k), max(0, -k); self.p = guard(self.b, sink=0.04 + 0.07 * g, left=(0.10 + 0.32 * keys(t, (0.3, 0.), (0.48, 1.), (0.75, 1.), (1, 0.)), 0.13), right=(-0.12, -0.15), yaw=-16, twist=-24 * w + 16 * g, lean=8 - 10 * w + 14 * g, shift=0.16 * g - 0.05 * w)
        self.pole(keys(t, (0, (0.16, -0.26, 1.10)), (0.32, (0.02, -0.24, 1.42)), (0.5, (0.42, -0.08, 1.16)), (0.66, (0.42, -0.06, 1.08)), (1, (0.16, -0.26, 1.10))), keys(t, (0, (0.15, 0, 1)), (0.32, (-0.25, 0.05, 1)), (0.5, (1, 0.06, 0.02)), (0.66, (1, 0.06, -0.25)), (1, (0.15, 0, 1))), True, 0.42); return self.p

    def cast(self, t):
        k = keys(t, (0, 0.), (0.5, 1.), (0.78, 1.), (1, 0.)); self.p = p = guard(self.b, sink=0.02, left=(0.08, 0.13), right=(-0.08, -0.14), yaw=-10 + 10 * k, lean=8 - 16 * k); a, d, u = hold(p, "W", (0.20, -0.36 - 0.05 * k, -0.16 + 0.22 * k), (0.08, -0.12, 1), (1, 0, 0)); p.grip("R", a, d, elbow=at(-0.4, -0.9, -0.2)); q, _ = chest(p, 0.16 + 0.12 * k, 0.07 + 0.34 * k, -0.20 + 0.50 * k); p.reach("L", q, at(-0.2, 0.9, -0.4)); p.curl("L", 0.3 - 0.3 * k); p.look(pitch=10 - 26 * k); return p


HEAVY = 18


class Husk(Moves):
    """Slow, bent to the side where the arm is glass. The good hand holds the shoulder."""
    use = ("idle", "walk", "attack", "hit", "die"); stand = dict(sink=0.07, left=(0.10, 0.13), right=(-0.12, -0.16), yaw=-10, lean=22)

    def arms(self, p, mode, t):
        s = math.sin(TAU * t)
        p.bend(roll=-HEAVY)
        for side, place, pole in (("L", (0.21, 0.02, -0.16), (-0.3, 0.8, -0.5)), ("R", (0.06, -0.33, -0.66), (-0.6, -0.7, 0.0))): q, _ = chest(p, place[0] + (0.05 * s if side == "R" and mode == "walk" else 0.0), place[1], place[2] + 0.010 * s); p.reach(side, q, at(*pole)); p.curl(side, 0.45)
        p.look(pitch=-4 + 3 * s, roll=10, yaw=6); return p

    def die(self, t): return fall(self.b, t, self.drops(), self.ready(), way=wheel)
    def walk(self, t): return self.arms(Pose.of(self.b, "m_walk_drunk" if self.sex == "m" else "f_walk_drunk", t).bend(pitch=20, roll=-6), "walk", t)

    def attack(self, t):
        k = keys(t, (0, 0.), (0.34, -1.), (0.5, 1.), (0.7, 1.), (1, 0.)); g, w = max(0, k), max(0, -k); p = guard(self.b, sink=0.07 + 0.08 * g, left=(0.10, 0.14), right=(-0.12 + 0.44 * keys(t, (0.3, 0.), (0.48, 1.), (0.78, 1.), (1, 0.)), -0.16), yaw=-10 + 20 * g, lean=22 - 26 * w + 16 * g, twist=-16 * w + 10 * g, shift=0.16 * g - 0.05 * w)
        for side, o in (("L", 1), ("R", -1)): p.reach(side, at(*keys(t, (0, (0.28, 0.23 * o, 0.92)), (0.34, (0.05, 0.27 * o, 1.72)), (0.5, (0.66, 0.12 * o, 1.00)), (0.7, (0.62, 0.12 * o, 0.86)), (1, (0.28, 0.23 * o, 0.92)))) * self.b.tall, at(-0.3, 0.9 * o, 0.1)); p.curl(side, 0.4)
        p.look(pitch=-14 * g, roll=10); return p


class Smith(Folk):
    def finish(self, p, mode, t):
        self.p = p
        if mode != "work": self.hand((0.06, -0.30, -0.45), (0.45, -0.10, -0.88))
        return p

    def work(self, t): return hammer(self, t)

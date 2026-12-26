#!/usr/bin/env python3
"""Cuts and builds the short sounds: `python3 audio/make/effects.py [part of a name ...]`."""
import sys
from kit import *

MADE = {}
def sound(name, **how):
    """Registers a maker that returns the takes of a name."""
    def keep(f): MADE[name] = (f, how); return f
    return keep

S = src
def E(key, count, start=0.0, end=None, **how): return takes(S(key, start, end), count, **how)
def low(hz, seconds, fall=0.25, drop=1.6):
    """A thump under a blow: a sine that sinks."""
    k = t(seconds); return np.sin(2 * math.pi * np.cumsum(hz * (1 + (drop - 1) * np.exp(-k / 0.03))) / RATE) * 10 ** (-3 * k / fall) * np.minimum(1, k / 0.002)
def more(takes, *speeds): return takes + [pitch(x, r) for r in speeds for x in takes]
def click(hz=1800, seconds=0.03, seed=1): return bp(white(seconds, seed), hz * 0.6, hz * 1.7) * np.exp(-t(seconds) / 0.004)
def speaker(x, a=380, b=3400, drive=2.5):
    """Through a small loudspeaker."""
    y = bp(x, a, b, 3); y = y / (np.abs(y).max() + 1e-9); return warm(peak(y, 1500, 5, 1.2), drive)
def metal(base, seconds, seed=1, count=9, dull=1.0):
    r = rng(seed); f = base * np.array([1, 1.47, 1.93, 2.51, 3.18, 3.77, 4.61, 5.4, 6.7, 7.9][:count]) * r.uniform(0.97, 1.03, count)
    return modes(seconds, [(v, -4 * i * dull - r.uniform(0, 4), seconds * r.uniform(0.5, 1) / (1 + 0.18 * i)) for i, v in enumerate(f)], seed)


# --- feet ------------------------------------------------------------------------------------------------------

@sound("step/asphalt", top=7000)
def _(): a = E("boots-stone", 6, longest=0.32); return a + [pitch(a[1], 0.93), pitch(a[4], 1.07)]
@sound("step/dirt", top=6500, early=0.07)
def _():
    a = [old(f"step-{i}") for i in (1, 2, 3, 5)]; b = E("gravel-single", 4, longest=0.36, shortest=0.2, gap=0.35)
    return a + [mix((0, 0, unit(pitch(x, r))), (0.0, -10, unit(lp(y, 2600)))) for x, y, r in zip(a, b, (0.94, 1.05, 0.96, 1.06))]
@sound("step/grass", top=8000, low=140)
def _(): return E("walk-grass", 8, 0, 30, longest=0.42, shortest=0.2, gap=0.4, above=300, rise=6)
@sound("step/gravel", top=8500, low=90)
def _(): return E("gravel-single", 8, longest=0.42, shortest=0.2, gap=0.35)
@sound("step/water", top=7000, low=110)
def _(): return E("splash-walk", 8, longest=0.55, shortest=0.25, gap=0.35, rise=6, above=250)
@sound("step/metal", top=7000, low=70)
def _(): return [decay(x, 0.75) for x in E("metal-steps", 6, longest=0.55, gap=0.8)]
@sound("step/wood", top=6500)
def _(): return E("work-boots", 8, longest=0.34, gap=0.5)
@sound("step/snow", top=8000, low=120, early=0.09)
def _(): return E("snow-clean", 8, 0, 60, longest=0.45, shortest=0.22, gap=0.45, above=250, rise=6)
@sound("step/glass", top=9500, low=80)
def _():
    shards, boots = E("glass-tiny", 4, longest=0.4, shortest=0.16, gap=0.3, above=600, rise=6), E("boots-stone", 4, longest=0.25)
    return [mix((0, 0, unit(hp(a, 700))), (0, -7, unit(lp(b, 900)))) for a, b in zip(more(shards, 0.88), more(boots, 1.1))]
@sound("step/hoof", top=5000, low=60)
def _(): return [mix((0, 0, unit(pitch(x, 0.82))), (0, -8, unit(low(70, 0.18, 0.2)))) for x in more(E("hooves-mud", 4, longest=0.24, gap=0.28), 0.91, 1.08)]
@sound("step/paw", top=5500, low=120)
def _(): return [pitch(x, 0.85) for x in E("paws", 6, 1, 30, longest=0.16, shortest=0.06, gap=0.2)]
@sound("step/heavy", top=5000, low=35, out=0.5)
def _():
    kick, brick = S("shed-kick", 0.32, 1.2), S("brick-25", 0, 0.5)
    return [mix((0, 0, unit(decay(lp(pitch(kick, r), 2600), 0.9))), (0, -5, unit(lp(pitch(brick, r * 0.8), 2200))), (0, 1, unit(low(f, 0.6, 0.55)))) for r, f in ((0.7, 46), (0.62, 42), (0.78, 50))]


# --- bodies ----------------------------------------------------------------------------------------------------

@sound("cloth/move", top=7000, low=150)
def _(): return E("fabric-soft", 3, longest=0.4, shortest=0.2, gap=0.35, above=300, rise=5)
@sound("cloth/roll", top=6000, low=50)
def _():
    a = S("body-heavy", 0.3, 1.4); b = E("clothing", 3, 4.2, 6.9, longest=0.4)
    return [mix((0, -5, unit(lp(b[i], 5000))), (0.14 + 0.02 * i, 0, unit(fade(pitch(a, r), 0.03, 0.2)))) for i, r in enumerate((1.0, 0.9, 1.08))]
@sound("cloth/tape", top=5500, low=200)
def _(): return [mix((0, 0, unit(swell(shelf(pitch(S("zipper", a, a + 0.75), 0.8), 4500, -4), (0, 0.4), (0.8, 1), (1, 0.6)))), (0.86, -4, unit(lp(S("fabric-grab", 0.0, 0.3), 4000)))) for a in (0.3, 1.8)]
@sound("body/fall", top=6000, low=40)
def _():
    a = S("body-heavy", 0.0, 1.5)
    return [mix((0, 0, unit(a)), (0.36, -5, unit(low(58, 0.4, 0.35)))), mix((0, 0, old("body-1")), (0.02, -4, unit(low(62, 0.4, 0.35)))), mix((0, 0, old("body-2")), (0.02, -4, unit(low(55, 0.4, 0.35))))]

def voice(x, ratio=0.93): return peak(lp(hp(pitch(x, ratio), 110), 5200), 2600, -3, 0.9)
@sound("human/effort", top=6000, low=110)
def _(): return [voice(S("fight-grunts", a, a + 0.36), r) for a, r in ((3.94, 0.74), (7.24, 0.72), (7.76, 0.8), (27.54, 0.82))]
@sound("human/hurt", top=6000, low=110)
def _():
    return [voice(S("groans", a, b), 0.8) for a, b in ((0.12, 0.55), (3.0, 3.36), (5.66, 6.24), (10.15, 10.64))]
@sound("human/die", top=5500, low=100)
def _(): return [mix((0, 0, unit(voice(S(k, a, b), r))), (b - a + g, -3, unit(old(f)))) for k, a, b, r, g, f in (("dying-1", 0.0, 0.92, 0.72, 0.03, "body-1"), ("dying-2", 0.05, 1.0, 0.76, 0.1, "body-2"), ("dying-1", 0.0, 0.92, 0.8, 0.06, "body-2"), ("dying-2", 0.05, 1.0, 0.7, 0.08, "body-1"))]
@sound("human/breath", top=5500, low=130, out=0.4)
def _(): return [S("breath-man", a, b) for a, b in ((2.35, 3.35), (4.5, 5.6), (8.7, 9.75))]

@sound("player/heartbeat", top=900, low=30, rate=22050)
def _(): return [mix(S("heart-clean"), (0, -6, unit(low(48, 0.3, 0.3))))]
@sound("player/down", top=2600, low=28, out=0.7)
def _():
    ring = lp(tone(np.linspace(392, 370, n(3.2)), 3.2), 900) * curve(3.2, (0, 0), (0.12, 1), (1, 0)) ** 1.5
    bow = lib("VSCO-2-CE", "Strings/Solo Contrabass/SusNV/BKCtbss_SusNV_G0_v3_rr1.wav")[:n(3.2)]
    return [mix((0, 0, unit(old("body-2"))), (0.03, 2, unit(low(41, 1.4, 1.5))), (0.1, -6, unit(fade(lp(bow, 420), 0.2, 1.6))), (0.1, -19, unit(ring)))]
@sound("player/rise", top=6000, low=40, out=0.4)
def _():
    breath = S("breath-h5", 16.1, 17.1); bow = lib("VSCO-2-CE", "Strings/Cello Section/susvib/susvib_D2_v1_1.wav")[:n(2.4)]
    return [mix((0, 0, unit(lp(breath, 4500))), (0.55, -2, unit(S("heart-clean"))), (0.2, -7, unit(fade(lp(bow, 1400), 0.7, 0.9))))]
@sound("player/level", top=7500, low=35, out=0.45)
def _():
    trip = [unit(lp(S("relay-loud", 0.03, 0.2), 4500)), unit(lp(S("relay-rotary", 1.46, 1.75), 4500)), unit(lp(S("switch-3", 0, 0.5), 3500))]
    a = lib("VCSL", "Idiophones/Struck Idiophones/Vibraphone/Bowed/Vibes_bowed_D4_rr1_Main.wav")
    b = lib("VCSL", "Chordophones/Zithers/Upright Piano, Knight/Sustains/Player_vl1_rr1_D#1.wav")
    lamp = lp(sum(np.sign(tone(f, 3.4)) * 0.3 for f in (98.0, 98.4)), 900) * curve(3.4, (0, 0), (0.1, 0.5), (0.35, 1), (1, 0))
    return [mix((0, -9, trip[0]), (0.2, -7, trip[1]), (0.42, -4, trip[2]), (0.42, -1, unit(pitch(b, 2 ** (-1 / 12)))[:n(3.4)]), (0.42, -4, unit(low(49, 1.2, 1.2))), (0.35, -6, unit(fade(pitch(a, 1.0)[:n(3.2)], 0.5, 1.4))), (0.42, -17, unit(lamp)))]


# --- blows -----------------------------------------------------------------------------------------------------

@sound("swing/light", top=7000, low=120)
def _(): return [S("bamboo-1"), S("bamboo-2"), S("bamboo-long"), pitch(S("stick-swing"), 1.12), pitch(S("bamboo-2"), 0.88)]
@sound("swing/heavy", top=4500, low=70)
def _(): return [mix((0, 0, unit(pitch(S(k), r))), (0.02, -6, unit(pitch(S("swoosh-low", 0, 0.7), q)))) for k, r, q in (("bamboo-1", 0.66, 1), ("bamboo-long", 0.66, 1), ("stick-swing", 0.66, 1), ("bamboo-2", 0.6, 0.9), ("bamboo-long", 0.58, 1.1))]
@sound("swing/sledge", early=0.16, top=3000, low=50, out=0.4)
def _(): return [mix((0, 0, unit(pitch(S("swoosh-low"), r))), (0.05, -5, unit(pitch(S("bamboo-long"), 0.48))), (0.0, -14, unit(S("clothing", 4.5, 4.8)))) for r in (0.95, 0.82)]
@sound("swing/knife", top=7500, low=200)
def _(): return [mix((0, 0, unit(pitch(S(k), 1.35))), (0.02, -7, unit(fade(shelf(S("sword-swing"), 5000, -6)[:n(0.4)], 0.01, 0.2)))) for k in ("bamboo-1", "bamboo-2")]
@sound("hit/flesh", top=6500, low=50)
def _():
    a = E("apples", 4, longest=0.3, gap=0.4); a += E("cabbage", 2, longest=0.3, gap=0.3) + [pitch(a[1], 0.88), pitch(a[3], 1.1)]; punch = S("punch-major", 0.08, 0.5)
    return [mix((0, 0, unit(lp(a[i], 5500))), (0, -2, unit(lp(pitch(punch, r), 2400))), (0, -3, unit(low(f, 0.16, 0.16)))) for i, (r, f) in enumerate(((1.0, 80), (0.88, 70), (1.12, 88), (0.8, 64), (0.94, 75), (1.06, 84), (0.84, 67), (1.18, 92)))]
@sound("hit/metal", top=7000, low=70, out=0.5)
def _():
    a, b = E("iron-hits", 4, longest=0.45, gap=0.4), E("metal-bar", 4, longest=0.4, gap=0.6)
    return [mix((0, 0, unit(shelf(pitch(a[i % 4], r), 4500, -5))), (0, -4, unit(shelf(pitch(b[(i + i // 4) % 4], r * 0.8), 4000, -6))), (0, -4, unit(low(85, 0.14, 0.14)))) for i, r in enumerate((0.85, 0.75, 0.92, 0.7, 0.66, 0.97, 0.8))]
@sound("hit/glass", top=9500, low=90, out=0.5)
def _(): return [mix((0, 0, unit(shelf(x, 7000, -5))), (0, -7, unit(low(95, 0.1, 0.1)))) for x in more([S("bottle-break"), S("glass-break-2", 0.1, 0.8), E("mason-jar", 9, longest=0.6, gap=0.6)[4]], 0.87)]
@sound("hit/stone", top=6000, low=35, out=0.5)
def _():
    a, b, c = S("brick-25", 0, 0.6), S("brick-bricks", 0.76, 1.3), S("rock-cage", 0, 0.7)
    return [mix((0, 0, unit(pitch(x, r))), (0, 0, unit(low(f, 0.45, 0.4))), (0.05, -13, unit(S("debris", 0.2 + i, 1.1 + i)))) for i, (x, r, f) in enumerate(((a, 0.7, 55), (b, 0.75, 50), (c, 0.65, 47)))]
@sound("hit/crit", top=4000, low=40, out=0.5)
def _(): return [mix((0, 0, unit(S("cabbage", 0.03, 0.5))), (0, 1, unit(lp(S("punch-major", 0.08, 0.7), 3500))), (0.01, -3, unit(old(f"bone-{i}"))), (0, 0, unit(low(60, 0.3, 0.28)))) for i in (1, 3)]

@sound("gun/rifle", level=-12, top=8000, low=40, out=0.6)
def _():
    a, b, c = S("rifle-a", 1.17, 2.0), S("rifle-a", 3.38, 4.2), S("shot-50", 0, 0.75)
    far = S("shot-far", 0, 1.7)
    return [mix((0, 0, unit(shelf(decay(pitch(x, r), 0.8), 5000, -6))), (0, -2, unit(low(f, 0.3, 0.26))), (0.03, -11, unit(fade(lp(pitch(far, r), 2400), 0.03, 0.9)))) for x, r, f in ((a, 1, 62), (b, 1, 62), (c, 1, 62), (a, 0.91, 57), (b, 1.08, 66))]
@sound("gun/pistol", level=-12, top=7500, low=50, out=0.6)
def _(): return [mix((0, 0, unit(shelf(decay(S("range-9mm", 0.02, 0.7), 0.6), 4500, -5))), (0, -5, unit(low(90, 0.14, 0.13)))), mix((0, 0, unit(shelf(decay(S("pistol-b", 0, 0.7), 0.6), 4500, -5))), (0, -4, unit(low(82, 0.14, 0.13))))]
@sound("gun/nail", early=0.03, top=4500, low=60, out=0.5)
def _():
    a = S("nailer", 0.20, 0.52); air = S("air-line", 0.3, 0.7)
    return [mix((0, 0, unit(shelf(pitch(a, r), 5000, -5))), (0.05, -9, unit(fade(lp(air, 6500), 0.004, 0.2))), (0.0, -4, unit(low(100, 0.1, 0.1)))) for r in (1.0, 0.93, 1.07)]
@sound("gun/ricochet", top=7000, low=180, out=0.6)
def _():
    all = [S("ricochet-four", a, b) for a, b in ((0.0, 0.5), (0.97, 1.55), (1.61, 2.3))]
    return [shelf(decay(pitch(x, 0.8), 0.9), 4000, -6) for x in all]
@sound("gun/reload", top=7000, low=100)
def _(): return [S("rifle-bolt-fast", 1.0, 2.5), S("rifle-bolt", 5.6, 7.1)]

@sound("injector/shot", top=4300, low=120)
def _(): return more([mix((0, 0, unit(lp(S("syringe-pop", 1.74, 1.95), 5000))), (0.0, -4, unit(shelf(S("air-rifle", 0.13, 0.4), 5000, -8))), (0.05, -10, unit(fade(lp(S("steam-hiss", 0.3, 0.6), 7000), 0.01, 0.2)))),
                    mix((0, 0, unit(lp(S("syringe-pop-2", 0.59, 0.85), 5000))), (0.0, -4, unit(shelf(pitch(S("air-rifle", 0.13, 0.4), 1.15), 5000, -8))), (0.05, -10, unit(fade(lp(S("soda", 0.9, 1.2), 7000), 0.01, 0.2))))], 0.92, 1.07)
@sound("injector/heal", top=6000, low=90, out=0.5)
def _():
    air = lp(S("steam-hiss", 0.2, 1.2), 5000); glass = S("wine-glass", 0, 1.6)
    return [mix((0, -3, unit(lp(S("syringe-pop", 1.74, 1.95), 3500))), (0.08, -4, unit(fade(air, 0.05, 0.7))), (0.12, -7, unit(fade(lp(pitch(glass, r), 2500), 0.04, 0.9)))) for r in (0.75, 0.67)]

@sound("flame/ignite", top=6000, low=40, out=0.5)
def _():
    body = S("fire-massive", 2, 3.6)
    return [mix((0, -8, unit(S("gas-torch", 4.4, 4.7))), (0.05, 0, unit(swell(lp(pitch(body, r), 3200), (0, 0), (0.09, 1), (0.4, 0.45), (1, 0)))), (0.06, -3, unit(low(48, 0.5, 0.45)))) for r in (1.0, 0.85)]
@sound("flame/burst", top=7000, low=45, out=0.5)
def _():
    a = S("flame-bursts", 2.35, 11); b = S("flame-asphalt", 1.3, 9)
    def one(at, r): x = mix((0, 0, unit(S("flame-bursts", 2.4 + at, 3.4 + at))), (0, -3, unit(lp(b[n(at):n(at + 1.0)], 5000)))); return swell(pitch(x, r), (0, 0), (0.06, 1), (0.35, 0.8), (1, 0))
    return [one(0.0, 1.0), one(2.2, 0.9), one(4.4, 1.1), one(1.1, 0.95), one(3.3, 1.05), one(5.5, 0.92)]
@sound("gas/spray", top=8000, low=150, out=0.4)
def _(): return [shelf(S("aerosol", 0.75, 2.0), 6000, -6), shelf(S("aerosol", 4.25, 5.6), 6000, -6)]
@sound("gas/bottle", top=3800, low=70, out=0.5)
def _(): return [tame(x) for x in (mix((0, 0, unit(shelf(S("bottle-again", 0.48, 1.3), 6000, -4))), (0.06, -7, unit(fade(lp(S("soda", 0.6, 1.9), 7000), 0.05, 0.8))), (0, -8, unit(low(90, 0.12, 0.12)))), mix((0, 0, unit(shelf(S("bottle-smash", 0.02, 0.8), 6000, -4))), (0.06, -7, unit(fade(lp(S("soda", 0.9, 2.2), 7000), 0.05, 0.8))), (0, -6, unit(low(84, 0.12, 0.12)))))]

@sound("shock/arc", top=8000, low=60, out=0.4)
def _():
    z = lambda a, b: shelf(S("arc-weld", a, b), 5000, -5)
    return [mix((0, 0, unit(fade(z(a, a + 0.6), 0.002, 0.25))), (0, -4, unit(shelf(S("stun-gun", c, c + 0.35), 5000, -6))), (0, -6, unit(low(100, 0.12, 0.12)))) for a, c in ((0.78, 0.76), (1.98, 1.44), (2.72, 1.67))]
@sound("shock/hit", top=7500, low=45, out=0.5)
def _(): return [mix((0, 0, unit(shelf(S("stun-gun", a, b), 5000, -5))), (0, 0, unit(low(56, 0.35, 0.3))), (0.03, -8, unit(shelf(S("arc-20kv", 1.2, 1.7), 4500, -6)))) for a, b in ((1.67, 2.1), (0.76, 1.2))]

@sound("shield/raise", top=6000, low=70)
def _(): return [mix((0, -6, unit(S("clothing", 4.75, 5.05))), (0.06, 0, unit(shelf(S("van-door-small", 0.1, 0.55), 4000, -4))), (0.3, -4, unit(lp(S("shed-13", 0.46, 0.9), 2500))))]
@sound("shield/block", top=6500, low=45, out=0.5)
def _():
    d = [S("van-door-small", 3.72, 4.15), S("van-door-small", 4.74, 5.2), S("car-door", 2.76, 3.2)]; p = E("iron-hits", 3, longest=0.4, gap=0.4)
    return [mix((0, 0, unit(x)), (0, -7, unit(shelf(pitch(p[i], 0.62), 3500, -6))), (0, -3, unit(low(66, 0.25, 0.22)))) for i, x in enumerate(d)]
@sound("shield/slam", top=5500, low=35, out=0.6)
def _(): return [mix((0, 0, unit(decay(S("door-slam-dead", 0.97, 2.4), 1.3))), (0, -2, unit(pitch(S("brick-25", 0, 0.5), 0.6))), (0, 1, unit(low(44, 0.8, 0.7)))), mix((0, 0, unit(decay(S("shed-kick", 0.33, 1.7), 1.2))), (0, -2, unit(pitch(S("rock-cage", 0, 0.6), 0.6))), (0, 1, unit(low(41, 0.8, 0.7))))]

def chirp(seed, seconds=0.32):
    """A line of data: two tones that trade places."""
    r = rng(seed); bits = r.integers(0, 2, 24); f = np.repeat(np.where(bits, 1200.0, 1850.0), n(seconds) // 24 + 1)[:n(seconds)]
    return tone(lp(f, 900, 1), seconds) * curve(seconds, (0, 0), (0.04, 1), (0.9, 0.8), (1, 0))
@sound("terminal/hack", top=5000, low=120)
def _(): return [mix((0, 0, unit(lp(S("key-flat", 0, 0.25), 5000))), (0.11, -3, unit(lp(S("key-press", 0, 0.2), 5000))), (0.2, -9, unit(speaker(chirp(i, 0.34)))), (0.52, -4, unit(lp(S("relay-rotary", 1.46, 1.7), 4000)))) for i in (3, 8)]
@sound("terminal/jam", top=5500, low=80, out=0.5)
def _():
    def one(seed):
        s = 0.8; gate = (tone(np.linspace(46, 23, n(s)), s) > -0.2) * 1.0
        return swell(speaker(S("static-1010", 1 + seed, 1 + seed + s)[:len(gate)] * lp(gate, 1500), 200, 3800, 3), (0, 0), (0.03, 1), (0.5, 0.8), (1, 0))
    return [mix((0, 0, unit(one(i))), (0, -5, unit(low(70, 0.3, 0.3))), (0, -8, unit(lp(S("relay-loud", 0.03, 0.2), 4000)))) for i in (0, 2)]
@sound("trap/set", top=6500, low=90)
def _(): return [mix((0, 0, unit(lp(S("socket", 0.05, 0.5), 5500))), (0.5, 1, unit(lp(S("rifle-bolt-slow", 2.0, 2.35), 6000))))]
@sound("trap/spring", top=7500, low=60, out=0.5)
def _(): return [mix((0, 0, unit(shelf(decay(pitch(S("trap-shut", 0.05, 0.8), r), 0.7), 4500, -5))), (0, -3, unit(shelf(pitch(S("iron-hits", a, a + 0.4), 0.7), 4000, -5))), (0, -4, unit(low(74, 0.2, 0.2)))) for r, a in ((1.0, 1.2), (0.86, 1.8))]
@sound("blast/small", level=-12, top=6000, low=32, out=0.7)
def _():
    return [mix((0, 0, unit(lp(pitch(S("shot-50", 0, 0.7), r), 4500))), (0, -1, unit(decay(lp(S("firework-far", 2.36, 4.2), 3200), 3.4))), (0, 1, unit(low(46, 0.7, 0.6))), (0.12, -14, unit(S("debris", 0.5, 2.0)))) for r in (0.7, 0.6)]
@sound("blast/large", level=-11, top=5000, low=28, out=0.75)
def _():
    return [mix((0, 0, unit(lp(pitch(S("shot-50", 0, 0.75), r), 3200))), (0, 0, unit(fade(lp(S("explosion-far", 0, 3.2), 1800), 0.002, 1.8))), (0.0, -2, unit(lp(pitch(S("firework-far", 2.36, 5.0), 0.8), 2600))), (0, 2, unit(low(36, 1.5, 1.3))), (0.25, -13, unit(S("debris-fall", 0.3, 3.0)))) for r in (0.5, 0.43)]


# --- machines --------------------------------------------------------------------------------------------------

def servo(i):
    """One turn of a small motor, lowered until it weighs something."""
    a, b, r = ((10.12, 10.95, 0.62), (11.6, 12.35, 0.55), (12.88, 13.3, 0.5), (10.12, 10.95, 0.45))[i]
    return lp(pitch(S("servo-sg90", a, b), r), 3800)
@sound("machine/servo", top=5000, low=70)
def _():
    bed = S("bed-servo", 0.15, 1.6)
    return [mix((0, 0, unit(servo(i))), (0.02, -7, unit(fade(lp(pitch(bed, 0.6 + 0.08 * i), 2600), 0.05, 0.3)[:len(servo(i))])), (0, -10, unit(lp(S("relay-rotary", 1.46, 1.6), 3000)))) for i in range(4)]
@sound("machine/windup", top=4500, low=45, out=0.12)
def _():
    pump, ramp = S("ramp-press", 3.0, 5.2), S("ramp-van", 6.0, 8.0)
    out = []
    for i, (s, a, b) in enumerate(((1.0, 0.55, 1.25), (0.8, 0.6, 1.4), (1.25, 0.45, 1.1))):
        up = vary(pump[n(0.4 * i):], (0, a), (1, b))[:n(s)]; whine = vary(ramp, (0, a * 0.8), (1, b * 1.1))[:n(s)]
        line = ((0, 0.05), (0.75, 0.8), (1, 1))
        out.append(mix((0, 0, swell(unit(lp(up, 3200)), *line)), (0, -4, swell(unit(lp(whine, 4000)), *line)), (s - 0.03, -4, unit(lp(S("relay-loud", 0.03, 0.2), 3500)))))
    return out
@sound("machine/stomp", top=5000, low=32, out=0.55)
def _():
    pipe = S("big-pipe"); kick = S("shed-kick", 0.33, 1.4); mech = S("mech-walk", 0.1, 1.0)
    return [mix((0, 0, unit(decay(lp(pitch(pipe, r), 2200), 0.9))), (0, -3, unit(decay(lp(pitch(kick, r), 3000), 0.8))), (0, 2, unit(low(f, 0.7, 0.6))), (0.1, -10, unit(fade(lp(pitch(mech, 0.9), 2600), 0.05, 0.4)))) for r, f in ((0.8, 44), (0.7, 40), (0.9, 48), (0.75, 42), (0.85, 46), (0.66, 38))]
@sound("machine/hurt", top=6500, low=60, out=0.5)
def _():
    p = E("iron-hits", 3, longest=0.45, gap=0.4)
    return more([mix((0, 0, unit(shelf(pitch(p[i], 0.6 + 0.05 * i), 3500, -4))), (0.04, -5, unit(vary(S("servo-sg90", 10.2, 10.7), (0, 1.1), (0.3, 0.6), (1, 0.35)))), (0.02, -8, unit(shelf(S("arc-weld", 0.8 + 0.6 * i, 1.0 + 0.6 * i), 4500, -6))), (0, -4, unit(low(72, 0.18, 0.18)))) for i in range(3)], 0.9)
@sound("machine/die", top=6000, low=40, out=0.5)
def _():
    motor = S("servo-sg90", 4, 6); falls = (S("pipe-drop", 0.18, 1.8), S("shed-12", 0.34, 1.6), S("shed-13", 0.46, 1.7))
    out = []
    for i, x in enumerate(falls):
        dying = vary(motor, (0, 0.8 - 0.1 * i), (0.4, 0.4), (1, 0.12))[:n(1.6)]
        out.append(mix((0, -4, swell(unit(lp(dying, 2600)), (0, 1), (1, 0))), (0.0, -8, unit(shelf(S("arc-weld", 1.0, 1.5), 4500, -6))), (0.55, 0, unit(shelf(pitch(x, 0.72), 3500, -5))), (0.57, 0, unit(low(46, 0.7, 0.6))), (1.3, -12, unit(fade(lp(S("steam-hiss", 0.2, 1.3), 5000), 0.05, 0.8)))))
    return out
@sound("hand/step", top=5000, low=60, out=0.5)
def _():
    foot = E("work-boots", 4, longest=0.2, gap=0.5); tin = [S("shed-12", 0.34, 0.6), S("shed-13", 0.46, 0.7), S("gate-hit", 0.0, 0.25), S("shed-13", 0.5, 0.72)]
    return [mix((0, 0, unit(lp(foot[i], 2600))), (0.01, -7, unit(decay(lp(pitch(tin[i], 0.85), 2600), 0.22))), (0.0, -13, unit(fade(pitch(servo(i)[n(0.2):n(0.42)], 1.3), 0.03, 0.08))), (0.16, -15, unit(lp(S("toggle", 0, 0.1), 2500)))) for i in range(4)]
@sound("hand/hurt", top=5500, low=70, out=0.4)
def _(): return [mix((0, 0, unit(decay(lp(pitch(S("shed-kick", 0.33, 0.9), r), 3200), 0.4))), (0.02, -5, unit(vary(S("servo-sg90", 10.3, 10.6), (0, 0.8), (1, 0.45)))), (0.05, -8, unit(lp(S("wood-clatter", 0.62, 1.0), 3000)))) for r in (1.1, 0.95, 1.25)]
@sound("hand/down", top=5000, low=45, out=0.4)
def _(): return [mix((0, -3, unit(swell(vary(S("servo-sg90", 4, 5.4), (0, 0.7), (1, 0.12))[:n(1.9)], (0, 1), (1, 0)))), (0.7, 0, unit(decay(lp(pitch(S("shed-kick", 0.33, 1.6), 0.85), 2800), 1.0))), (0.72, -2, unit(low(60, 0.35, 0.3))), (1.05, -7, unit(lp(S("wood-clatter", 0.6, 1.5), 2600))), (1.9, -6, unit(lp(S("relay-loud", 0.03, 0.2), 2500))))]
@sound("hand/wake", top=5000, low=70, out=0.3)
def _(): return [mix((0, 0, unit(lp(S("relay-rotary", 1.46, 1.75), 3500))), (0.15, -9, unit(fade(lp(np.sign(tone(np.geomspace(60, 118, n(1.0)), 1.0)), 900), 0.1, 0.5))), (0.3, -3, unit(servo(1))), (0.95, -5, unit(pitch(servo(2), 1.2))), (1.2, -5, unit(lp(S("toggle", 0, 0.2), 3000))))]
@sound("hand/call", top=3200, low=200, out=0.15)
def _():
    """Two tones from a cracked speaker: look up."""
    one = lambda f, s: speaker(tone(np.linspace(f * 0.97, f, n(s)), s) + 0.4 * tone(f * 2.01, s) + 0.1 * white(s, 3), 400, 2600, 1.8) * curve(s, (0, 0), (0.08, 1), (0.8, 0.8), (1, 0))
    return [mix((0, -6, unit(lp(S("toggle", 0, 0.12), 3000))), (0.06, 0, unit(one(a, 0.14))), (0.24, 0, unit(one(b, 0.3)))) for a, b in ((440, 622), (466, 698))]
@sound("machine/alert", top=4500, low=120, out=0.25)
def _():
    buzz = lambda f, s: speaker(np.sign(tone(f, s)) * 0.4 + tone(f * 2.01, s) * 0.2, 300, 2600, 1.6) * curve(s, (0, 0), (0.05, 1), (0.9, 1), (1, 0))
    return [mix((0, -3, unit(lp(S("relay-rotary", 1.46, 1.7), 4000))), (0.09, -4, unit(buzz(f, 0.11))), (0.27, -4, unit(buzz(f, 0.2))), (0.05, -7, unit(servo(1)))) for f in (233, 208)]
@sound("machine/claw", top=6000, low=45, out=0.4)
def _():
    scrape = S("pipe-scrape", 1.0, 3.0)
    return [mix((0, -4, unit(lp(S("robot-motor", 0.4, 0.75), 4000))), (0.05, -7, unit(fade(shelf(lp(pitch(scrape, r), 4500), 2500, -5)[:n(0.5)], 0.05, 0.2))), (0.4, 0, unit(shelf(pitch(S("shed-kick", 0.33, 1.3), r), 3500, -4))), (0.4, -1, unit(low(52, 0.4, 0.36)))) for r in (0.8, 0.68)]
@sound("machine/tote", top=5500, low=120)
def _():
    r = S("rollers", 3, 12)
    return [mix((0, 0, unit(fade(lp(r[n(a):n(a + 0.7)], 4500), 0.1, 0.3))), (0, -6, unit(pitch(S("servo-sg90", 11.6, 12.35), k)[:n(0.6)]))) for a, k in ((0.5, 1.0), (2.7, 1.12), (5.1, 0.92))]
@sound("machine/burst", top=8000, low=50, out=0.5)
def _(): return [mix((0, 0, unit(shelf(S("nailer", 0.5, 0.8), 5000, -4))), (0, -2, unit(low(64, 0.35, 0.3))), (0.02, -5, unit(fade(shelf(S("air-line", 0.26, 0.76), 5000, -5), 0.003, 0.3))), (0.03, -6, unit(shelf(S("wood-clatter", 0.6, 1.5), 4000, -4))), (0.0, -8, unit(shelf(S("arc-weld", a, a + 0.3), 4500, -5)))) for a in (0.8, 2.3)]

def bell(note, seconds=1.6):
    x = lib("VCSL", f"Idiophones/Struck Idiophones/Hand Chimes/sus_{note}_r01_main.wav"); return fade(x[:n(seconds)], 0.001, seconds * 0.5)
@sound("carrier/chime", top=5000, low=180, out=0.5)
def _():
    line = lambda *notes: speaker(lp(mix(*[(at, g, bell(k)) for k, at, g in notes]), 3200), 320, 3200, 1.3)
    wow = lambda x, s: vary(x, *[(i / 12, 1 + 0.006 * math.sin(i * 1.7 + s)) for i in range(13)])
    hiss = lambda s: speaker(white(s, 4), 500, 3000, 0.5) * curve(s, (0, 0), (0.03, 1), (0.9, 1), (1, 0))
    return [mix((0, 0, unit(wow(line(*k), i))), (0, -33, unit(hiss(2.0))), (0, -13, unit(lp(S("toggle", 0.0, 0.2), 3500)))) for i, k in enumerate((
        (("G#4", 0.05, 0), ("E4", 0.42, -1)), (("E4", 0.05, 0), ("E4", 0.36, -3)), (("E4", 0.05, -1), ("F#4", 0.3, -2), ("D4", 0.62, 0))))]
@sound("underwriter/click", level=-17, top=4500, low=250, out=0.2)
def _():
    dry = unit(shelf(bp(S("stamp-lock", 0.0, 0.05), 700, 7000), 5000, -4)); wet = unit(bp(S("toy-switch", 0.0, 0.12), 600, 6000)); rel = unit(bp(S("relay-3", 0.0, 0.05), 900, 7000))
    return [mix(*[(i * gap, g, fade(x, 0.0005, 0.02)) for i, (x, g) in enumerate(k)]) for gap, k in (
        (0.085, ((rel, -4), (rel, -4), (rel, -3), (dry, 0))), (0.12, ((rel, -3), (dry, 0), (wet, -4))), (0.06, ((rel, -6), (rel, -5), (rel, -5), (rel, -4), (rel, -4), (dry, 0))))]
@sound("underwriter/strobe", top=8000, low=60, out=0.4)
def _():
    return [mix((0, 0, unit(shelf(S("stun-gun", 1.67, 2.0), 5000, -5))), (0, -2, unit(low(88, 0.16, 0.15))), (0.01, -12, unit(fade(bp(white(0.5, 3), 1500, 5000), 0.002, 0.4))), (0, -9, unit(lp(pitch(S("socket", 0.05, 0.3), r), 3500)))) for r in (1.0, 0.85)]

@sound("van/engine", level=-12, top=5000, low=30, out=0.3)
def _(): return [mix((0, 0, unit(pitch(S("diesel-start", 1.0, 2.9), 0.86))), (1.9, 1, unit(fade(pitch(S("diesel-start", 10.6, 13.0), 0.82), 0.25, 0.6))), (1.9, -3, unit(fade(lp(S("van-inside", 4, 6.4), 300), 0.3, 0.6))))]
@sound("van/door", top=6000, low=45, out=0.4)
def _(): return [mix((0, 0, unit(S("van-door-slide", 0.5, 2.6))), (1.62, -3, unit(low(54, 0.4, 0.35)))), mix((0, 0, unit(pitch(S("van-door-slide", 0.7, 2.6), 0.88))), (1.45, -4, unit(S("van-door-small", 3.72, 4.2))))]
@sound("van/horn", top=4000, low=90, out=0.4)
def _():
    h = S("horn-1929", 0.85, 1.35); g = S("horn-air", 0.3, 2.1)
    y = mix((0, 0, unit(pitch(g, 0.72))), (0, -4, unit(pitch(g, 0.91))), (0, -9, unit(h)))
    return [room(y, 1.1, -13, 1800)]
@sound("mirror/turn", top=4500, low=60, out=0.3)
def _(): return [mix((0, 0, unit(fade(lp(pitch(S("gate-screech", a, a + 1.6), 0.6), 2800), 0.15, 0.6))), (0, -5, unit(fade(lp(pitch(S("ramp-van", 6, 8), 0.6), 2200), 0.2, 0.6))), (0.02, -7, unit(low(70, 0.25, 0.22)))) for a in (1.0, 5.0)]


@sound("van/beep", top=3500, low=250, out=0.05)
def _():
    beep = speaker(tone(1040, 0.42) + 0.2 * tone(2080, 0.42), 500, 3000, 1.2) * curve(0.42, (0, 0), (0.03, 1), (0.95, 1), (1, 0)); return [mix(*[(i * 0.84, 0, beep) for i in range(4)])]
@sound("mirror/bell", top=3500, low=40, out=0.5)
def _():
    bell = lib("VCSL", "Idiophones/Struck Idiophones/Tubular Bells 1/chimes_C3_f_rr1.wav")[:n(7)]
    return [mix((0, 0, unit(fade(lp(pitch(bell, 0.5), 2600)[:n(6)], 0.001, 3))), (0, -4, unit(low(52, 1.4, 1.4))), (0.02, -9, unit(fade(lp(stretch(pitch(bell, 1.0), 1.5), 1800)[:n(6)], 0.4, 3))))]

# --- creatures -------------------------------------------------------------------------------------------------

@sound("dog/bark", top=6500, low=110)
def _():
    all = takes(S("dogs"), 16, longest=0.42, shortest=0.12, gap=0.22)
    all.sort(key=lambda x: -float((x ** 2).mean()))
    return [pitch(x, r) for x, r in zip(all, (0.74, 0.7, 0.78, 0.72))]
@sound("dog/growl", top=5000, low=60, out=0.3)
def _(): return [mix((0, 0, unit(pitch(S("growl-low", 1.45, 3.0), 0.82))), (0, -7, unit(pitch(old("growl-1"), 0.9)))), pitch(old("growl-1"), 0.88), pitch(old("growl-2"), 0.85)]
@sound("dog/hurt", top=6000, low=140)
def _(): return [mix((0, 0, unit(pitch(S("whine-short", 0, 0.6), 0.7))), (0, -6, unit(E("apples", 1, longest=0.2)[0]))), pitch(S("puppy", 0.15, 0.5), 0.62), pitch(S("puppy", 3.05, 3.35), 0.6)]
@sound("dog/die", top=5500, low=80, out=0.5)
def _(): return [mix((0, 0, unit(pitch(S("dog-cry", 0.05, 1.0), 0.66))), (1.25, -3, unit(old("body-1"))), (1.7, -11, unit(fade(lp(S("breath-h5", 17.2, 18.1), 2500), 0.1, 0.5))))]
@sound("cattle/low", top=4500, low=55, out=0.25)
def _(): return [fade(pitch(S("cows", a, b), 0.76), 0.05, 0.3) for a, b in ((0.35, 2.05), (2.75, 4.95), (8.8, 11.2))]
@sound("cattle/snort", top=5000, low=70)
def _(): return [mix((0, 0, unit(pitch(S("horse-snort", 0.15, 0.62), 0.72))), (0, -6, unit(low(60, 0.2, 0.2)))), pitch(S("horse-snort", 6.25, 6.6), 0.7), pitch(old("mule-1"), 0.7)]
@sound("cattle/die", top=4000, low=45, out=0.35)
def _(): return [mix((0, 0, unit(vary(S("cow-limousin", 0.15, 2.25), (0, 0.78), (0.6, 0.7), (1, 0.45)))), (2.3, 1, unit(pitch(old("body-2"), 0.7))), (2.32, 0, unit(low(42, 0.7, 0.6))))]
@sound("deer/bark", top=5500, low=70, out=0.4)
def _():
    ring = lambda r: shelf(pitch(S("cocktail", 0, 1.2), r), 3500, -8)
    return [mix((0, 0, unit(pitch(S("stag-2", a, b), 0.86))), (0.03, -12, unit(ring(r)))) for a, b, r in ((0.45, 1.25, 0.8), (1.3, 2.15, 0.67), (12.2, 12.9, 0.9))]
@sound("deer/die", top=7000, low=60, out=0.5)
def _(): return [mix((0, 0, unit(vary(S("stag-2", 1.3, 2.15), (0, 0.8), (1, 0.45)))), (0.75, -1, unit(shelf(S("bottle-smash", 0.02, 1.1), 6000, -5))), (0.8, -3, unit(pitch(old("body-1"), 0.8))), (0.8, -11, unit(lp(pitch(S("wine-glass", 0, 2.4), 0.8), 3500))))]

@sound("glass/chime", top=7500, low=250, out=0.6)
def _():
    bells = {"a": S("crystal-bell"), "b": S("cocktail", 0, 1.6), "c": S("wine-glass", 0, 3.0)}
    ring = lambda k, r: unit(shelf(pitch(bells[k], r), 4500, -8))
    return [mix((0, 0, ring("c", 1.5)), (0.13, -5, ring("a", 0.55)), (0.31, -8, ring("b", 0.8))), mix((0, 0, ring("b", 0.62)), (0.22, -4, ring("c", 1.12))), mix((0, 0, ring("a", 0.42)), (0.09, -6, ring("c", 1.9))), mix((0, 0, ring("c", 1.0)), (0.4, -7, ring("c", 1.34)), (0.62, -9, ring("a", 0.5)))]
@sound("glass/crack", top=8500, low=120, out=0.45)
def _():
    a = E("ice-sheet", 4, 6, 13, longest=0.3, gap=0.3)
    return [mix((0, 0, unit(shelf(a[i], 6000, -4))), (0.0, -3, unit(S("crack-crunch", b, b + 0.35))), (0.02, -9, unit(shelf(pitch(S("cocktail", 0, 0.8), r), 4500, -8)))) for i, (b, r) in enumerate(((0.98, 0.9), (1.45, 0.75), (2.95, 1.05), (1.45, 0.98)))]
@sound("glass/shatter", top=9000, low=60, out=0.5)
def _(): return [mix((0, 0, unit(shelf(S("mason-jar", a, a + 0.95), 6000, -6))), (0, -3, unit(shelf(S("glass-break-2", 0.1, 1.1), 6000, -5))), (0, -2, unit(low(62, 0.3, 0.26))), (0.1, -10, unit(lp(pitch(S("wine-glass", 0, 1.8), r), 4000)))) for a, r in ((1.95, 0.9), (4.5, 0.7))]
@sound("glass/breath", top=5000, low=90, out=0.35)
def _(): return [mix((0, 0, unit(fade(pitch(S("breath-mask", a, a + 1.5), 0.72), 0.15, 0.6))), (0.2, -15, unit(fade(pitch(S("glass-bowed", c, c + 1.2), 0.5), 0.4, 0.6)))) for a, c in ((2.75, 1.0), (8.0, 4.0), (12.95, 7.0))]

@sound("diver/breath", top=3800, low=70, out=0.3)
def _():
    b = S("breath-machine"); bub = S("bubbles-glass", 2, 6)
    return [mix((0, 0, unit(peak(lp(pitch(b[n(a):n(a + 1.1)], 0.8), 3000), 700, 5, 1.0))), (0.65, -8, unit(fade(lp(pitch(bub[n(i):n(i + 0.9)], 0.55), 1600), 0.1, 0.4)))) for i, a in enumerate((0.3, 5.7, 8.35))]
@sound("diver/hook", top=6000, low=60, out=0.4)
def _(): return [mix((0, 0, unit(shelf(S("chain-drag", a, a + 0.8), 4500, -5))), (0.5, 0, unit(shelf(pitch(S("iron-hits", 1.8, 2.3), 0.6), 3500, -4))), (0.5, -2, unit(low(66, 0.25, 0.22)))) for a in (0.6, 4.95)]
@sound("lamprey/crawl", top=5000, low=80)
def _():
    s = more(E("sponge", 3, longest=0.4, gap=0.4), 0.88); g = S("pipe-scrape", 1, 9)
    return [mix((0, 0, unit(pitch(s[i], 0.72))), (0.03, -5, unit(fade(lp(pitch(g[n(1.2 * i):n(1.2 * i + 0.4)], 0.7), 3000), 0.05, 0.2)))) for i in range(6)]
@sound("lamprey/bite", top=6500, low=60)
def _(): return [mix((0, 0, unit(pitch(S("cone-bite", a, a + 0.3), 0.7))), (0.0, -2, unit(shelf(pitch(S("trap-shut", 0.05, 0.5), 0.8), 3500, -6))), (0.02, -5, unit(pitch(S("sponge", 3.55, 3.9), 0.7))), (0, -3, unit(low(74, 0.18, 0.18)))) for a in (0.55, 2.2)]
@sound("lamprey/die", top=5500, low=60, out=0.45)
def _(): return [mix((0, 0, unit(pitch(S("sponge", 3.5, 4.2), 0.5))), (0.1, -3, unit(vary(S("servo-sg90", 5, 6), (0, 0.6), (1, 0.15)))), (0.35, -4, unit(shelf(pitch(S("pipe-drop", 0.18, 1.2), 0.7), 3500, -5))), (0.5, -9, unit(fade(lp(S("steam-hiss", 0.2, 1.3), 4000), 0.1, 0.7))))]

@sound("water/burst", top=6000, low=45, out=0.5)
def _():
    s = S("splash-walk", 1.0, 8.4)
    return [mix((0, 0, unit(pitch(s[n(a):n(a + 0.7)], 0.5))), (0.03, -3, unit(pitch(s[n(a + 1.6):n(a + 2.3)], 0.62))), (0, -2, unit(swell(lp(white(0.9, i), 1800), (0, 0), (0.05, 1), (0.3, 0.35), (1, 0)))), (0, -1, unit(low(58, 0.5, 0.45))), (0.35, -9, unit(pitch(s[n(a + 3):n(a + 3.8)], 0.8)))) for i, a in enumerate((0.2, 2.4))]

def speech(seconds, seed, base=118, whisper=False, pace=4.6):
    """Someone says something that has no words: a voice source through moving formants, with breath between the syllables."""
    r = rng(seed); m = n(seconds); k = np.arange(m) / RATE
    vowels = [(300, 2200, 2900), (420, 1900, 2550), (620, 1700, 2450), (700, 1150, 2500), (520, 900, 2400), (340, 820, 2300), (480, 1450, 2350)]
    at, marks, gate, air = 0.0, [], np.zeros(m), np.zeros(m)
    while at < seconds:
        long = r.uniform(0.75, 1.35) / pace; marks.append((at, vowels[r.integers(len(vowels))]))
        i, j = n(at), min(m, n(at + long * r.uniform(0.6, 0.85)))
        if r.random() > 0.13 and j > i: gate[i:j] = np.sin(np.linspace(0, math.pi, j - i)) ** 0.5 * r.uniform(0.6, 1)
        if r.random() < 0.5: q = min(m, i + n(0.05)); air[i:q] = r.uniform(0.2, 0.6)
        at += long
    gate, air = lp(gate, 25, 1), lp(air, 60, 1)
    formant = lambda q: lp(np.interp(k, [a for a, _ in marks], [v[q] for _, v in marks]), 9, 1)
    pitch_line = base * (1.12 - 0.22 * (k % 1.9) / 1.9) * (1 + 0.10 * lp(drift(seconds, 0.35, seed, -1, 1), 5, 1))
    phase = np.cumsum(pitch_line) / RATE % 1
    source = white(seconds, seed) * 0.6 if whisper else (np.where(phase < 0.6, np.sin(math.pi * phase / 0.6) ** 2, 0) - 0.3 + white(seconds, seed) * 0.05)
    source = np.diff(source, prepend=0) if not whisper else source
    out = np.zeros(m); size = 512
    for q, gain, width in ((0, 1.0, 80), (1, 0.55, 110), (2, 0.28, 160)):
        f = formant(q); state = np.zeros(2)
        for i in range(0, m, size):
            w = 2 * math.pi * f[min(i + size // 2, m - 1)] / RATE; rad = math.exp(-math.pi * width / RATE)
            b, a = [(1 - rad) * 4], [1, -2 * rad * math.cos(w), rad * rad]
            y, state = signal.lfilter(b, a, source[i:i + size], zi=state); out[i:i + size] += gain * y
    out = peak(shelf(out, 1000, 11 if whisper else 9), 2300, 4, 0.8)
    return out / (np.abs(out).max() + 1e-9) * gate + hp(white(seconds, seed + 9), 2500) * air * (0.10 if whisper else 0.16)
@sound("attendant/script", top=3600, low=250, out=0.12)
def _(): return [mix((0, 0, unit(speaker(speech(1.7, s, 124 + 6 * i), 320, 3100, 1.8))), (0, -30, unit(speaker(white(1.8, s), 500, 3000, 0.5)))) for i, s in enumerate((11, 25, 42))]
@sound("attendant/hold", top=3400, low=300, out=0.25)
def _():
    """A waiting melody that has been copied too often."""
    x = np.zeros(n(3.4))
    for i, hz in enumerate((523.3, 659.3, 587.3, 493.9, 523.3, 392.0)):
        k = tone(hz, 0.62) + 0.35 * tone(hz * 2, 0.62) + 0.12 * tone(hz * 3, 0.62); at = n(i * 0.47); x[at:at + len(k)] += k * np.exp(-t(0.62) / 0.28)
    x = vary(x, *[(i / 16, 0.97 + 0.02 * math.sin(i * 1.9)) for i in range(17)]); return [mix((0, 0, unit(speaker(x, 420, 2800, 2.4))), (0, -24, unit(speaker(white(3.4, 8), 500, 3000, 0.5))))]
@sound("unlit/whisper", top=6500, low=250, out=0.4)
def _(): return [mix((0, 0, unit(speech(1.5, s, whisper=True, pace=4.0))), (0.0, -12, unit(fade(lp(S("crowd-whispers", 3 + i * 4, 4.5 + i * 4), 5000), 0.3, 0.6)))) for i, s in enumerate((5, 16, 31))]
@sound("cable/lash", top=6500, low=70, out=0.4)
def _(): return [mix((0, 0, unit(pitch(S("bamboo-long"), r))), (0.16, -2, unit(shelf(pitch(S("iron-hits", a, a + 0.35), 0.8), 4000, -6))), (0.17, -4, unit(shelf(S("arc-weld", b, b + 0.35), 4500, -5))), (0.16, -4, unit(low(80, 0.16, 0.16)))) for r, a, b in ((0.7, 1.2, 0.78), (0.6, 1.8, 2.0), (0.78, 2.4, 2.7))]
@sound("cable/die", top=6000, low=50, out=0.5)
def _(): return [mix((0, 0, unit(swell(shelf(S("arc-weld", 1.9, 2.8), 4500, -5), (0, 1), (1, 0.1)))), (0.3, -2, unit(shelf(pitch(S("chain-drag", 6.9, 8.2), 0.75), 3500, -5))), (0.35, -2, unit(low(56, 0.4, 0.36))), (0.1, -8, unit(vary(S("mains", 0, 2), (0, 1), (1, 0.3))[:n(1.6)])))]


# --- warnings: what one hears between the first move and the blow ----------------------------------------------

def rise(x, a=0.05, top=0.85): return swell(x, (0, a), (top, 1), (1, 0.7))
def whine(a, b, seconds, power=1.0):
    """A coil that fills up."""
    f = a * (b / a) ** (np.linspace(0, 1, n(seconds)) ** power); return tone(f, seconds) + 0.35 * tone(f * 1.503, seconds) + 0.2 * tone(f * 2.01, seconds)
def mains(seconds, a=300, b=2600, hz=50):
    """The hum of a transformer that opens up."""
    saw = sum(np.sin(2 * math.pi * hz * k * t(seconds) + k) / k ** 0.7 for k in range(1, 40)); k = np.linspace(0, 1, n(seconds)) ** 2
    return lp(saw, a) * (1 - k) + lp(saw, b) * k
@sound("dog/snarl", top=6500, low=90, out=0.2)
def _():
    g = S("growl-low", 1.45, 3.0); x = [g[n(0.1):n(0.75)], g[n(0.7):n(1.35)], old("growl-2")[:n(0.7)]]
    return [warm(rise(vary(unit(v), (0, a), (0.8, b), (1, b * 0.9)), 0.15, 0.8), 2.6) for v, a, b in zip(x, (0.95, 1.05, 0.9), (1.45, 1.55, 1.3))]
@sound("human/shout", top=5500, low=120, out=0.3)
def _(): return [mix((0, 0, unit(voice(S("fight-grunts", a, a + 0.3), r))), (0.19 + 0.02 * i, 1, unit(voice(S("fight-grunts", b, b + 0.42), r * 1.12)))) for i, (a, b, r) in enumerate(((9.06, 11.5, 0.84), (18.3, 21.34, 0.8), (20.44, 22.32, 0.88)))]
@sound("player/hurt", top=5500, low=60, out=0.35)
def _(): return [mix((0, 0, unit(voice(S("groans", a, b), 0.9))), (0, -3, unit(low(f, 0.22, 0.2))), (0, -7, unit(lp(S("punch-major", 0.08, 0.4), 1500)))) for a, b, f in ((1.7, 2.02, 66), (4.24, 4.55, 60), (7.45, 7.76, 70), (8.72, 9.0, 63))]
@sound("machine/leg", top=4500, low=80, out=0.4)
def _():
    foot = E("iron-hits", 4, longest=0.16, gap=0.4)
    return more([mix((0, 0, unit(decay(lp(pitch(foot[i], 0.62 + 0.05 * i), 2200), 0.16))), (0.03, -7, unit(fade(pitch(servo(i)[n(0.15):n(0.4)], 1.35 - 0.08 * i), 0.03, 0.1)))) for i in range(4)], 1.12)
@sound("machine/arm", top=5500, low=90, out=0.15)
def _(): return [mix((0, -9, unit(lp(S("relay-rotary", 1.46, 1.6), 3500))), (0.02, 0, rise(unit(vary(lp(S("servo-sg90", a, a + 0.8), 5200), (0, 0.5), (1, b)))[:n(0.5)], 0.2)), (0.02, -8, rise(unit(vary(S("bed-servo", 0.2, 1.4), (0, 0.6), (1, 1.4)))[:n(0.5)], 0.1))) for a, b in ((10.12, 1.25), (11.6, 1.1), (12.7, 1.35))]
@sound("machine/hoist", top=4000, low=36, out=0.12)
def _():
    motor = S("hoist", 1.02, 3.2)
    return [mix((0, 0, rise(unit(lp(vary(motor, (0, 0.55 * r), (1, 1.05 * r)), 2600))[:n(1.15)], 0.15)), (0.1, -5, rise(unit(lp(pitch(S("rail-scrape", a, a + 0.5), 0.45), 1500))[:n(1.05)], 0.05)), (0.0, -6, rise(unit(low(38, 1.15, 9, 1.0)), 0.2)), (1.08, -5, unit(lp(S("relay-loud", 0.03, 0.2), 3000)))) for r, a in ((1.0, 0.4), (0.85, 1.6))]
@sound("machine/scrape", top=4500, low=80, out=0.2)
def _():
    x = S("pipe-concrete", 1.2, 4.0)
    return [mix((0, 0, rise(unit(lp(pitch(x[n(a):n(a + 0.5)], 0.72), 3800)), 0.3)), (0.05, -5, unit(lp(pitch(S("debris", 0.4 + a, 0.9 + a), 0.8), 2500)))) for a in (0.0, 1.1)]
@sound("machine/charge", top=6500, low=200, out=0.08)
def _(): return [mix((0, 0, rise(unit(whine(a, b, 0.72)), 0.02, 0.95)), (0, -7, rise(unit(lp(mains(0.72, 400, 5000, 100), 4500)), 0.1)), (0, -9, unit(lp(S("relay-3", 0.0, 0.08), 4000)))) for a, b in ((620, 3300), (540, 2900), (700, 3700))]
@sound("machine/hum", top=4500, low=40, out=0.1)
def _():
    arc = lambda a: shelf(S("arc-weld", a, a + 0.4), 3500, -6)
    return [mix((0, 0, rise(unit(warm(mains(1.2, 160, 2800, f), 1.6)), 0.04, 0.95)), (0.55, -11, unit(fade(arc(a), 0.01, 0.1))), (0.95, -8, unit(fade(arc(a + 1.0), 0.01, 0.1)))) for f, a in ((50, 0.6), (47, 1.0))]
@sound("machine/klaxon", top=3200, low=120, out=0.25)
def _():
    horn = lambda x: room(speaker(x, 300, 2600, 1.8), 1.3, -10, 1800)
    return [horn(rise(vary(S("buzzer-factory", 0.0, 1.1), (0, 0.55), (0.6, 0.85), (1, 0.85))[:n(1.15)], 0.3)), horn(rise(vary(S("klaxon-motor", 0.1, 1.2), (0, 0.4), (0.7, 0.72), (1, 0.7))[:n(1.15)], 0.3))]
@sound("machine/tannoy", top=3000, low=180, out=0.35)
def _():
    note = lambda f, s: (tone(f, s) + 0.3 * tone(2 * f, s) + 0.12 * tone(3.01 * f, s)) * np.exp(-t(s) / 0.35)
    return [room(speaker(mix(*[(0.06 + i * 0.27, 0, note(f, 0.7)) for i, f in enumerate(k)], (0, -22, white(1.2, 3))), 350, 2600, 1.6), 1.6, -9, 1700) for k in ((392.0, 311.1, 261.6), (370.0, 311.1, 246.9))]
@sound("carrier/scan", top=4500, low=250, out=0.1)
def _():
    blip = lambda f: tone(np.geomspace(f, f * 1.12, n(0.07)), 0.07) * curve(0.07, (0, 0), (0.1, 1), (0.8, 1), (1, 0))
    return [mix((0, 0, unit(speaker(mix((0, 0, blip(f)), (0.12, 0, blip(f)), (0.24, 0, blip(f * 1.26)), (0, -30, white(0.4, 2))), 500, 3400, 1.4))), (0.36, 0, unit(lp(S("socket", 0.05, 0.4), 4000))), (0.38, -8, unit(servo(2)[:n(0.35)]))) for f in (1180, 1110)]
@sound("van/rev", top=4000, low=34, out=0.15)
def _(): return [mix((0, 0, rise(unit(vary(S("rev-jump", 0.05, 1.3), (0, 0.62 * r), (0.8, 1.02 * r), (1, 0.98 * r)))[:n(1.25)], 0.25)), (0, -3, rise(unit(low(44 * r, 1.25, 9, 1.0)), 0.2))) for r in (0.92, 0.8)]
@sound("metal/drag", top=5500, low=90, out=0.2)
def _(): return [mix((0, 0, unit(fade(shelf(S("pipe-concrete", a, a + 0.8), 4000, -4), 0.05, 0.15))), (0, -10, unit(lp(S("walk-grass", 1.0, 1.4), 2500)))) for a in (1.25, 2.3)]
@sound("paper/unfold", top=6500, low=120, out=0.2)
def _(): return [mix((0, 0, unit(S("map-unfold", 0.3, 1.25))), (0.55, -5, unit(S("paper-open", 0.72, 1.2)))), mix((0, 0, unit(S("paper-open", 1.43, 2.4))), (0.6, -4, unit(S("map-unfold", 0.95, 1.3))))]
@sound("gun/prime", top=5000, low=70, out=0.15)
def _():
    air = S("air-compressor", 1.0, 2.2)
    return [mix((0, -2, unit(lp(S("bolt-22", 0.24, 0.5), 4500))), (0.08, 0, rise(unit(lp(vary(air, (0, 0.6 * r), (1, 1.5 * r)), 3500))[:n(0.5)], 0.2)), (0.1, -9, rise(unit(lp(S("steam-hiss", 0.2, 0.7), 5000)), 0.2)), (0.56, -3, unit(lp(S("socket", 0.05, 0.2), 4500)))) for r in (1.0, 0.88)]
@sound("blade/draw", top=6500, low=250, out=0.35)
def _(): return [mix((0, -6, unit(S("clothing", 4.75, 5.0))), (0.08, 0, unit(fade(shelf(pitch(S("knife-fork", 0.0, 0.5), r), 5500, -5), 0.01, 0.25))), (0.12, -12, unit(fade(shelf(S("sword-swing"), 5000, -8)[:n(0.4)], 0.05, 0.2)))) for r in (0.55, 0.48)]
@sound("chain/whirl", top=5500, low=120, out=0.2)
def _():
    c = S("chain-armed", 1.5, 10); one = lambda a, r: unit(fade(shelf(pitch(c[n(a):n(a + 0.42)], r), 5000, -7), 0.08, 0.12))
    air = lambda r: unit(pitch(S("bamboo-long"), r))
    return [mix((0, -7, one(a, 0.6)), (0.0, -9, air(0.55)), (0.29, -3, one(b, 0.68)), (0.29, -6, air(0.65)), (0.52, 0, one(d, 0.76)), (0.52, -3, air(0.75))) for a, b, d in ((0.02, 1.08, 2.1), (1.08, 3.1, 0.02))]
@sound("valve/turn", top=4500, low=120, out=0.2)
def _():
    v = lambda a, r: unit(fade(shelf(pitch(S("valve-thing", a, a + 0.36), r), 3000, -6), 0.02, 0.1)); w = lambda a: unit(fade(lp(pitch(S("wheel-rusty", a, a + 0.5), 0.8), 3200), 0.05, 0.1))
    return [mix((0, 0, v(0.12, 0.6)), (0.0, -5, w(0.2)), (0.42, 0, v(1.68, 0.68)), (0.42, -6, w(5.7))), mix((0, 0, v(2.72, 0.55)), (0.05, -5, w(2.6)), (0.45, 0, v(0.12, 0.63)), (0.4, -6, w(7.3)))]
@sound("steam/build", top=5500, low=100, out=0.1)
def _():
    hiss = S("steam-safety", 1.3, 3.0)
    return [mix((0, 0, rise(unit(tame(lp(hiss, 5200), -18)[:n(1.15)]), 0.05, 0.95)), (0, -5, rise(unit(tone(np.geomspace(a, b, n(1.15)), 1.15) + 0.4 * tone(np.geomspace(a * 2.02, b * 2.02, n(1.15)), 1.15)), 0.02, 0.95)), (0, -4, rise(unit(low(52, 1.15, 9, 1.0)), 0.1))) for a, b in ((420, 1250), (380, 1080))]
@sound("water/draw", top=4000, low=50, out=0.12)
def _():
    g = S("glug", 1.18, 2.0); d = S("drain-sink", 6.7, 14.0)
    return [mix((0, 0, rise(unit(pitch(d[n(a):n(a + 0.9)], 0.75)), 0.2)), (0.1, -2, rise(unit(vary(g, (0, 0.6), (1, r)))[:n(0.95)], 0.2)), (0, -6, rise(unit(lp(brown(1.1, 3), 500)), 0.05))) for a, r in ((0.6, 0.95), (6.6, 0.8))]
@sound("lamprey/spin", top=5000, low=90, out=0.1)
def _():
    s = E("sponge", 2, longest=0.4, gap=0.4)
    return [mix((0, 0, rise(unit(vary(S("servo-sg90", a, a + 0.7), (0, 0.35), (1, 1.5)))[:n(0.5)], 0.2)), (0, -6, rise(unit(vary(S("hoist", 1.02, 2.0), (0, 0.7), (1, 1.8)))[:n(0.5)], 0.1)), (0.02, -4, unit(pitch(s[i], 0.8)))) for i, a in enumerate((10.12, 11.6))]
@sound("lamprey/notice", top=4500, low=80, out=0.3)
def _():
    s = E("sponge", 3, longest=0.3, gap=0.4)
    return [mix(*[(k * 0.13, -2 * k, unit(pitch(s[(i + k) % 3], 1.05 - 0.1 * k))) for k in range(3)], (0.02, -5, unit(lp(pitch(S("water-drink", 3.45, 3.75), 0.5), 1800)))) for i in range(2)]
@sound("phone/ring", top=5000, low=300, out=0.5)
def _(): return [mix((0, 0, unit(shelf(fade(S("phone-w48", 0.05, 1.9), 0.004, 0.8), 3500, -9)))), mix((0, 0, unit(shelf(fade(pitch(S("phone-usa", 0.5, 2.6), 0.9), 0.004, 0.8), 3500, -9))))]
@sound("attendant/mumble", top=1800, low=180, out=0.3)
def _(): return [speaker(lp(speech(1.9, s, 96, pace=3.6), 1500), 260, 1900, 1.0) for s in (61, 78)]
@sound("attendant/greet", top=3600, low=250, out=0.15)
def _():
    up = lambda s: vary(speech(0.85, s, 128, pace=4.4), (0, 0.95), (0.6, 1.0), (1, 1.35)); return [mix((0, 0, unit(speaker(up(s), 320, 3100, 1.8))), (0, -26, unit(speaker(white(0.9, s), 500, 3000, 0.5)))) for s in (7, 29)]
@sound("attendant/gong", top=3200, low=160, out=0.45)
def _():
    note = lambda f: (tone(f, 1.6) + 0.45 * tone(f * 2.76, 1.6) * np.exp(-t(1.6) / 0.12) + 0.2 * tone(f * 2, 1.6)) * np.exp(-t(1.6) / 0.5)
    x = mix((0.05, 0, note(659.3)), (0.62, -1, note(523.3))); return [room(speaker(vary(x, *[(i / 14, 0.98 + 0.012 * math.sin(i * 1.4)) for i in range(15)]), 320, 2800, 1.7), 1.4, -11, 1700)]
@sound("tote/beep", top=4500, low=250, out=0.05)
def _():
    pip = lambda f: tone(f, 0.05) * curve(0.05, (0, 0), (0.1, 1), (0.85, 1), (1, 0)); at = (0.0, 0.22, 0.4, 0.54, 0.64, 0.715, 0.775, 0.825)
    return [mix(*[(a, -5 + 0.7 * i, unit(speaker(mix((0, 0, pip(f)), (0, -30, white(0.05, i))), 500, 3800, 2.0))) for i, a in enumerate(at)], (0, -9, rise(unit(whine(500, 2100, 0.87)), 0.02, 0.95))) for f in (1480, 1390)]
@sound("mirror/focus", top=5000, low=90, out=0.1)
def _():
    g = S("glass-bowed", 1.0, 9.0)
    return [mix((0, 0, rise(unit(vary(g[n(a):n(a + 1.6)], (0, 0.45), (1, 1.15)))[:n(1.15)], 0.05, 0.95)), (0, -4, rise(unit(mains(1.15, 200, 2400, 60)), 0.05, 0.95)), (0, -8, rise(unit(whine(240, 960, 1.15)), 0.05, 0.95))) for a in (0.2, 4.0)]
@sound("cattle/paw", top=4500, low=60, out=0.2)
def _():
    p = S("horse-paw", 2.9, 12); kick = lambda f: unit(low(f, 0.16, 0.15))
    return [mix((0, 0, unit(pitch(p[n(a):n(a + 0.32)], 0.78))), (0.0, -6, kick(66)), (0.42, 1, unit(pitch(p[n(b):n(b + 0.36)], 0.72))), (0.42, -5, kick(60))) for a, b in ((0.1, 0.75), (3.05, 3.55))]
@sound("deer/snort", top=6000, low=90, out=0.3)
def _(): return [mix((0, 0, unit(pitch(S("horse-snort", a, a + 0.42), 0.92))), (0.02, -13, unit(shelf(pitch(S("cocktail", 0, 0.6), r), 3500, -8)))) for a, r in ((7.95, 0.7), (9.42, 0.82))]
@sound("glass/stress", top=8000, low=200, out=0.1)
def _():
    k = S("ice-hand", 0.4, 6.6); rub = S("glass-bowed", 2.0, 9.0)
    return [mix((0, 0, rise(unit(shelf(vary(k[n(a):n(a + 1.0)], (0, 0.75), (1, 1.2)), 5500, -5))[:n(1.0)], 0.12, 0.95)), (0, -8, rise(unit(vary(rub[n(2 * i):n(2 * i + 1.4)], (0, 0.8), (1, 1.6)))[:n(1.0)], 0.03, 0.95))) for i, a in enumerate((0.9, 3.55, 1.9))]
@sound("glass/groan", top=4000, low=45, out=0.25)
def _():
    ring = lambda r: unit(fade(lp(pitch(S("wine-glass", 0, 1.4), r), 2200), 0.3, 0.4))
    return [mix((0, 0, unit(swell(pitch(S("tree-creak-4", 0.35, 1.45), 0.85), (0, 0.4), (0.7, 1), (1, 0.7)))), (0.1, -11, ring(0.55)), (0, -7, rise(unit(low(44, 1.2, 9, 1.0)), 0.1))), mix((0, 0, unit(swell(pitch(S("tree-creak-2", 0.4, 1.5), 0.9), (0, 0.4), (0.7, 1), (1, 0.7)))), (0.1, -11, ring(0.5)), (0, -7, rise(unit(low(40, 1.2, 9, 1.0)), 0.1)))]
@sound("cable/drag", top=5000, low=70, out=0.12)
def _():
    skin = S("reeds", 1.0, 6.0)
    return [mix((0, 0, rise(unit(bp(vary(skin[n(a):n(a + 0.9)], (0, 0.5), (1, 1.1)), 250, 3200))[:n(0.75)], 0.1, 0.9)), (0, -4, rise(unit(mains(0.75, 200, 1800, 50)), 0.1, 0.9)), (0.05, -9, unit(shelf(pitch(S("chain-drag", b, b + 0.5), 0.6), 2500, -8)))) for a, b in ((0.3, 5.2), (2.4, 7.1))]
@sound("underwriter/aim", top=4200, low=250, out=0.05)
def _():
    tick = unit(bp(S("relay-3", 0.0, 0.05), 900, 7000)); at = [0.0]
    while at[-1] < 1.28: at.append(at[-1] + max(0.045, 0.24 * (1 - at[-1] / 1.5)))
    return [mix(*[(a, -7 + 5 * a, fade(tick, 0.0005, 0.02)) for a in at], (0, -9, rise(unit(speaker(tone(np.geomspace(f, f * 1.5, n(1.32)), 1.32), 400, 3400, 1.0)), 0.05, 0.98))) for f in (880, 830)]


# --- small life ------------------------------------------------------------------------------------------------

@sound("rat/scurry", top=8000, low=500, out=0.25)
def _(): return [swell(hp(pitch(S("skitter", a, a + 1.35), 1.9), 600), (0, 0.6), (0.3, 1), (1, 0.15)) for a in (1.2, 2.5, 4.9)]
@sound("rat/squeak", top=9000, low=700, out=0.2)
def _(): return [pitch(S("mice", 1.36, 2.0), 0.72), pitch(S("rat-one", 0.12, 0.44), 0.85), pitch(S("mice", 9.0, 9.6), 0.66)]
@sound("crow/call", top=5000, low=350, out=0.3)
def _():
    r = S("raven-solo", 0, 14)
    return [fade(hp(S("crow-one", 0, 1.1), 450), 0.01, 0.5), fade(hp(S("crow-two", 0, 1.1), 450), 0.01, 0.5), hp(r[n(0.45):n(1.75)], 450), hp(pitch(r[n(5.75):n(6.95)], 0.94), 450), hp(pitch(S("crow-single", 0.18, 0.72), 0.9), 450)]
@sound("crow/wings", top=5000, low=90, out=0.5)
def _(): return [swell(pitch(S("wings-large", 0.65, 2.3), 1.1), (0, 1), (0.4, 0.8), (1, 0.1)), swell(pitch(S("wings-pigeon", 0.5, 2.3), 0.72), (0, 1), (0.4, 0.7), (1, 0.05)), swell(pitch(S("wings-large", 1.9, 3.3), 1.2), (0, 1), (1, 0.1))]
@sound("crow/peck", top=5000, low=250, out=0.3)
def _():
    tap = lambda r: decay(lp(pitch(S("sticks", 3.48, 3.7), r), 4000), 0.06); return [mix(*[(a, g, unit(tap(r))) for a, g in k]) for r, k in ((1.5, ((0, 0), (0.21, -2))), (1.3, ((0, -2), (0.17, 0), (0.52, -3))), (1.7, ((0, 0),)))]


# --- things ----------------------------------------------------------------------------------------------------

def cell(i, r=1.0):
    """A finger-long battery set down on others."""
    can = metal(2350 * r, 0.16, 7 + i, 6, 1.6); return mix((0, 0, unit(lp(can, 6500))), (0, -3, unit(lp(pitch(old(f"coin-{1 + i % 2}"), 0.72 * r), 5000)[:n(0.3)])), (0, -5, unit(bp(white(0.05, i), 500, 2200) * np.exp(-t(0.05) / 0.008))))
@sound("cell/one", top=7000, low=250)
def _(): return [cell(0), cell(1, 0.94), cell(2, 1.07)]
@sound("cell/many", top=7000, low=250, out=0.35)
def _(): return [mix(*[(at, g, cell(i + k, 0.9 + 0.05 * i)) for i, (at, g) in enumerate(((0, 0), (0.07, -3), (0.12, -1), (0.21, -4), (0.27, -2), (0.38, -6)))]) for k in (0, 3)]
@sound("pick/metal", top=3500, low=120)
def _(): return [tame(mix((0, 0, unit(lp(pitch(S("wrench", 0, 0.2), 0.7), 4200))), (0.03, -4, unit(lp(S("flashlight", a, a + 0.3), 4200))))) for a in (0.33, 3.2, 5.05)]
@sound("pick/cloth", early=0.1, top=6000, low=130)
def _(): return [S("fabric-grab"), S("clothing", 5.44, 5.75), pitch(S("fabric-grab"), 0.86), pitch(S("clothing", 4.75, 5.05), 0.95)]
@sound("pick/glass", top=7000, low=250, out=0.5)
def _(): return [mix((0, 0, unit(shelf(decay(pitch(S("cocktail", 0, 0.5), r), 0.4), 4000, -9))), (0.09, -5, unit(shelf(decay(pitch(S("crystal-bell", 0, 0.4), r * 0.45), 0.3), 4500, -8)))) for r in (0.9, 0.72)]
@sound("pick/paper", top=7000, low=200)
def _(): return [S("paper-2", 0.35, 0.85), S("paper-3", 0.1, 0.6)]
@sound("pick/wood", top=6000, low=100)
def _(): return [S("sticks", 3.48, 3.95), lp(old("log-1"), 5000)[:n(0.5)]]
@sound("pick/liquid", top=5000, low=150)
def _(): return [mix((0, 0, unit(lp(pitch(S("bubbles-glass", 3, 3.7), 1.2), 3500))), (0, -5, unit(shelf(decay(pitch(S("cocktail", 0, 0.4), 0.6), 0.3), 3500, -9))))]
@sound("drop/thing", top=5500, low=70)
def _(): return [mix((0, 0, unit(lp(S("wood-clatter", 0.62, 1.0), 3500))), (0, -3, unit(low(90, 0.12, 0.12)))), mix((0, 0, unit(lp(S("fabric-grab", 0, 0.4), 4000))), (0.05, -1, unit(lp(S("flashlight", 1.82, 2.1), 4000))), (0.05, -3, unit(low(84, 0.12, 0.12))))]
@sound("use/drink", top=4500, low=150)
def _():
    d = S("water-drink"); return [mix((0, 0, unit(d[n(3.45):n(3.75)])), (0.42, -1, unit(d[n(4.75):n(5.1)]))), mix((0, 0, unit(d[n(2.25):n(2.55)])), (0.45, -1, unit(d[n(5.9):n(6.25)])))]
@sound("use/eat", top=5500, low=130)
def _(): return [S("rind", 0.62, 1.9)]
@sound("use/cell", top=6000, low=70, out=0.4)
def _():
    hum = lp(np.sign(tone(np.geomspace(55, 110, n(0.9)), 0.9)) * 0.3 + tone(np.geomspace(110, 220, n(0.9)), 0.9) * 0.4, 1200) * curve(0.9, (0, 0), (0.3, 1), (1, 0))
    return [mix((0, -2, unit(lp(S("flashlight", a, a + 0.25), 5000))), (0.16, 0, unit(lp(S(b, c, c + 0.2), 5000))), (0.2, -9, unit(hum))) for a, b, c in ((4.15, "relay-loud", 0.03), (5.9, "relay-rotary", 1.46))]


# --- work ------------------------------------------------------------------------------------------------------

@sound("gather/dig", top=7500, low=70)
def _(): return [mix((0, 0, unit(pitch(S("shovel-bucket", a, a + 0.45), r))), (0.35, -7, unit(pitch(S("shovel-gravel", b, b + 0.5), r)))) for a, b, r in ((1.42, 3.8, 1), (4.0, 7.2, 1), (7.4, 11.2, 1), (1.42, 7.2, 0.9), (4.0, 11.2, 1.1))]
@sound("gather/pry", top=6000, low=80, out=0.4)
def _(): return [mix((0, -2, unit(fade(lp(pitch(S("gate-screech", a, a + 0.5), r), 3200), 0.05, 0.1))), (0.45, 0, unit(S("branch-crack", b, b + 0.4))), (0.47, -4, unit(shelf(pitch(S("iron-hits", c, c + 0.4), r + 0.05), 3500, -6)))) for a, b, c, r in ((2.0, 0.6, 0.6, 0.7), (6.0, 2.4, 1.2, 0.7), (9.0, 4.1, 2.4, 0.7), (4.0, 2.4, 0.6, 0.62), (7.5, 0.6, 2.4, 0.77))]
@sound("gather/cut", top=5500, low=150)
def _():
    cuts = E("branch-cut", 3, longest=0.4, gap=0.6, above=400); cuts += [pitch(cuts[1], 0.9), pitch(cuts[2], 1.1)]
    return [mix((0, 0, unit(x)), (0.05, -5, unit(fade(shelf(S("walk-grass", a, a + 0.5), 5000, -6), 0.03, 0.3)))) for x, a in zip(cuts, (1.0, 4.0, 8.0, 10.0, 12.5))]
@sound("gather/water", top=5500, low=110)
def _():
    a = E("splash-walk", 4, longest=0.5, gap=0.4)
    return [mix((0, 0, unit(pitch(x, 0.78))), (0.28, -5, unit(pitch(a[(i + 1) % 4], 1.12)))) for i, x in enumerate(a)]
@sound("gather/glass", top=8500, low=150, out=0.4)
def _(): return [mix((0, 0, unit(shelf(S("ice-sheet", a, a + 0.5), 6000, -4))), (0.25, -8, unit(shelf(pitch(S("cocktail", 0, 1.0), r), 4000, -8)))) for a, r in ((4.8, 0.8), (6.45, 1.0))]
@sound("craft/workbench", top=6500, low=70)
def _(): return [mix((0, 0, unit(lp(S("nails", 0.27, 0.6), 5000))), (0.42, -1, unit(lp(S("nails", 0.97, 1.3), 5000)))), S("ratchet", 2.3, 3.4), mix((0, 0, unit(S("panel-pin", 2.68, 3.0))), (0.4, 0, unit(S("panel-pin", 3.08, 3.4))), (0.8, 1, unit(S("panel-pin", 3.49, 3.8))))]
@sound("craft/stove", top=7000, low=120, out=0.4)
def _(): return [mix((0, -3, unit(lp(S("iron-hits", 2.39, 2.7), 3000))), (0.1, 0, unit(fade(S("bacon", a, a + 1.5), 0.05, 0.8)))) for a in (0.7, 4.0)]
@sound("craft/furnace", top=5500, low=45, out=0.4)
def _(): return [mix((0, -3, unit(shelf(pitch(S("door-slam-dead", 0.97, 1.6), 1.1), 3500, -5))), (0.15, 0, unit(fade(lp(S("fire-massive", a, a + 1.6), 2600), 0.1, 0.8)))) for a in (4, 9)]
@sound("craft/anvil", top=7000, low=150, out=0.6)
def _(): return [shelf(lib("VCSL", f"Idiophones/Struck Idiophones/Anvil/Anvil_Hit{i}_v{v}_rr1_Mid.wav")[:n(1.4)], 5000, -7) for i, v in ((1, 2), (2, 3), (3, 2))]
@sound("craft/still", top=5000, low=100, out=0.4)
def _(): return [mix((0, 0, unit(fade(lp(S("bubbles-glass", a, a + 1.5), 3000), 0.05, 0.6))), (0.6, -7, unit(shelf(decay(pitch(S("cocktail", 0, 0.7), 0.7), 0.5), 3500, -9))), (0.1, -9, unit(fade(lp(S("soda", 0.6, 1.9), 5000), 0.2, 0.6)))) for a in (4, 9)]
@sound("craft/loom", top=6000, low=90, out=0.2)
def _(): return [S("sewing", 2.2, 3.7), fade(lp(S("sewing-2", 7.3, 8.8), 5000), 0.05, 0.3)]
@sound("craft/cold_bench", top=6000, low=45, out=0.35)
def _(): return [mix((0, -4, unit(lp(S("relay-loud", 0.03, 0.2), 3500))), (0.05, 0, unit(fade(pitch(S(k, a, a + 1.3), 0.85), 0.08, 0.6))), (0.5, -7, unit(fade(lp(S("steam-hiss", 0.1, 1.2), 5000), 0.1, 0.6)))) for k, a in (("air-compressor", 1.0), ("cold-compressor", 3.0))]
@sound("craft/bench_fine", top=4500, low=250, out=0.3)
def _(): return [mix((0, 0, unit(lp(S("socket", 0.05, 0.25), 5500))), (0.3, -8, unit(fade(hp(white(0.7, i), 2500), 0.1, 0.4))), (0.25, -2, unit(lp(S("toggle", 0, 0.3), 5000)))) for i in (1, 2, 3)]
@sound("craft/screws", top=5000, low=150)
def _():
    r = S("ratchet", 2.3, 3.4)
    return [mix(*[(i * 0.31, -1.5 * (i % 2), unit(pitch(r[n(0.1 * k):n(0.1 * k + 0.2)], 1 + 0.05 * i))) for i, k in enumerate(o)]) for o in ((0, 3, 1, 5), (4, 0, 5, 2))]
@sound("craft/done", top=6000, low=70, out=0.35)
def _(): return [mix((0, 0, unit(lp(S("stamp", 0.46, 1.0), 4500))), (0.24, -4, unit(lp(S("receipt-2", 1.9, 2.9), 5000))), (0.24 + c, -3, unit(lp(S("label", 3.78, 4.1), 5000)))) for c in (0.75, 0.6)]
@sound("mend/gear", top=5500, low=90, out=0.3)
def _():
    r = S("ratchet", 2.3, 3.4); return [mix((0, -3, unit(S("fabric-grab", 0, 0.3))), (0.18, 0, unit(r[n(a):n(a + 0.28)])), (0.55, 0, unit(S("panel-pin", b, b + 0.25))), (0.86, 0, unit(S("panel-pin", c, c + 0.25)))) for a, b, c in ((0.0, 2.68, 3.08), (0.5, 3.08, 3.49))]
@sound("hand/charge", top=3500, low=45, out=0.35)
def _():
    hum = lambda f: lp(np.sign(tone(np.linspace(f, f * 1.12, n(1.8)), 1.8)) * 0.3 + tone(np.linspace(f * 2, f * 2.24, n(1.8)), 1.8) * 0.4, 900) * curve(1.8, (0, 0), (0.15, 0.6), (0.7, 1), (1, 0))
    return [mix((0, 0, unit(lp(S("relay-loud", 0.03, 0.2), 3000))), (0.02, -4, unit(lp(S("arc-weld", a, a + 0.08), 3500))), (0.16, -2, unit(lp(S("socket", 0.05, 0.3), 3500))), (0.2, -5, unit(hum(f)))) for a, f in ((0.8, 50), (1.4, 47))]
@sound("hand/low", top=2600, low=160, out=0.2)
def _():
    one = lambda f, s: speaker(tone(np.linspace(f, f * 0.94, n(s)), s) + 0.35 * tone(np.linspace(f * 2, f * 1.88, n(s)), s) + 0.08 * white(s, 3), 300, 2200, 1.8) * curve(s, (0, 0), (0.08, 1), (0.7, 0.7), (1, 0)); return [mix((0, 0, unit(one(392, 0.22))), (0.34, 0, unit(one(262, 0.5))))]
@sound("player/trade", top=5500, low=60, out=0.45)
def _():
    key = lambda note, s: lib("VCSL", f"Chordophones/Zithers/Upright Piano, Knight/Sustains/Player_vl1_rr1_{note}.wav")[:n(s)]
    return [mix((0, -5, unit(lp(S("ratchet", 2.3, 2.75), 4000))), (0.4, -4, unit(lp(S("stamp", 0.46, 1.0), 3500))), (0.42, 0, unit(fade(lp(key("A2", 2.2), 2600), 0.002, 1.2))), (0.62, -2, unit(fade(lp(pitch(key("D#3", 2.0), 2 ** (1 / 12)), 2800), 0.002, 1.2))))]


# --- interface -------------------------------------------------------------------------------------------------

@sound("ui/hover", top=4500, low=250)
def _(): return [lp(S("key-tap", 0.07, 0.14), 3500), lp(S("torch-switch", 0.2, 0.27), 3500)]
@sound("ui/click", top=5500, low=150)
def _(): return [old("click-1"), old("click-2"), old("click-3")]
@sound("ui/switch", top=6000, low=120)
def _(): return [S("light-switch", 0.47, 0.75), S("light-switch", 1.56, 1.85), S("toggle", 0.0, 0.4)]
@sound("ui/relay", top=5000, low=100)
def _(): return [S("relay-rotary", 1.46, 1.75), lp(S("relay-loud", 0.03, 0.24), 4000), lp(S("radio-switch", 2.52, 2.75), 4500)]
@sound("ui/print", top=5500, low=150, out=0.12)
def _(): return [mix((0, 0, unit(fade(lp(S("label", 0.72, 1.5), 4500), 0.005, 0.02))), (0.85, 0, unit(lp(S("label", 3.78, 4.12), 5000)))), mix((0, 0, unit(fade(lp(S("receipt-2", 0.42, 1.3), 4500), 0.005, 0.02))), (0.93, 0, unit(lp(S("label", 3.78, 4.12), 5000))))]
@sound("ui/drawer_open", top=5000, low=60, out=0.35)
def _(): return [S("drawer-long", 0.35, 1.3), pitch(S("drawer-1", 0.3, 0.75), 0.9)]
@sound("ui/drawer_close", top=5000, low=50, out=0.4)
def _(): return [S("drawer-long", 2.5, 3.4), S("drawer-2", 0.5, 1.4)]
@sound("ui/page", top=7000, low=200)
def _(): return [S("page-1"), S("pages", 1.45, 1.95), S("pages", 3.12, 3.65)]
@sound("ui/type", top=5500, low=150)
def _(): return [S("key-retro", 0.0, 0.14), S("key-tap", 0.07, 0.3), S("key-press", 0, 0.17), S("key-flat", 0, 0.12)]
@sound("ui/deny", top=3000, low=80)
def _(): return [mix((0, 0, unit(lp(S("relay-loud", 0.03, 0.2), 1800))), (0.13, 0, unit(lp(S("relay-loud", 0.03, 0.2), 1500))), (0.0, -10, unit(lp(np.sign(tone(98, 0.24)), 700) * curve(0.24, (0, 0), (0.1, 1), (0.8, 1), (1, 0)))))]
@sound("ui/equip_metal", top=6000, low=80)
def _(): return [mix((0, -3, unit(S("clothing", 4.75, 5.0))), (0.1, 0, unit(lp(S("rifle-bolt-slow", 1.98, 2.35), 5000)))), mix((0, -3, unit(S("clothing", 5.0, 5.25))), (0.1, 0, unit(lp(S("bolt-22", 0.24, 0.6), 5000))))]
@sound("ui/equip_cloth", top=6000, low=120)
def _(): return [mix((0, 0, unit(S("clothing", 4.48, 4.98)))), mix((0, 0, unit(S("clothing", 5.44, 5.9))), (0.25, -6, unit(fade(lp(S("zipper", 0.3, 0.75), 5000), 0.05, 0.1))))]
@sound("ui/stamp", top=5000, low=60)
def _(): return [S("stamp", 0.46, 1.1), pitch(S("stamp", 0.46, 1.1), 0.9)]
@sound("ui/skill", top=5000, low=60, out=0.5)
def _(): return [mix((0, -1, unit(lp(S("relay-rotary", 1.46, 1.75), 4000))), (0.05, -5, unit(servo(1))), (0.55, 0, unit(lp(S("switch-3", 0, 0.5), 3000))), (0.55, -7, unit(lp(bell("D3", 1.8), 1800))))]
def tape(x, seed=1): return warm(vary(x, *[(i / 20, 1 + 0.004 * math.sin(i * 1.3 + seed)) for i in range(21)]) * 1.4, 1.2)
def knight(note, seconds=3, vl=1): return lib("VCSL", f"Chordophones/Zithers/Upright Piano, Knight/Sustains/Player_vl{vl}_rr1_{note}.wav")[:n(seconds)] * curve(seconds, (0, 1), (0.6, 1), (1, 0))
@sound("ui/quest", top=4500, low=50, out=0.5)
def _(): return [mix((0, -5, unit(lp(S("radio-switch", 0.32, 0.6), 4000))), (0.05, -24, unit(bp(white(2.6, 2), 400, 3500) * curve(2.6, (0, 1), (1, 0)))), (0.2, 0, unit(tape(lp(mix((0, 0, pitch(knight("D#2", 2.6), 2 ** (-1 / 12))), (0.34, -3, knight("A2", 2.3))), 2400)))))]
@sound("ui/quest_done", top=5000, low=45, out=0.5)
def _(): return [mix((0, -3, unit(lp(S("stamp", 0.46, 1.0), 3500))), (0.18, 0, unit(tape(lp(mix((0, 0, pitch(knight("D#1", 3.0), 2 ** (-1 / 12))), (0.0, -3, knight("A2", 3.0)), (0.36, -3, pitch(knight("D#3", 2.6), 2 ** (-1 / 12)))), 2600)))), (0.2, -7, unit(fade(lp(lib("VSCO-2-CE", "Strings/Cello Section/susvib/susvib_D2_v1_1.wav")[:n(2.8)], 1200), 0.6, 1.2))))]
@sound("ui/step", top=6000, low=150, out=0.2)
def _(): return [mix((0, 0, unit(fade(hp(S("pages", a, a + 0.22), 900), 0.02, 0.08))), (0.2, -1, unit(lp(S("toggle", 0.0, 0.18), 3500)))) for a in (1.5, 3.2)]
@sound("ui/limit", top=4500, low=90, out=0.2)
def _(): return [mix((0, 0, unit(fade(lp(S("receipt-2", 0.42, 0.82), 4200), 0.005, 0.01))), (0.41, 0, unit(lp(S("relay-loud", 0.03, 0.2), 2200))), (0.41, -5, unit(low(92, 0.14, 0.12))))]
@sound("ui/message", top=4000, low=250, out=0.2)
def _(): return [speaker(mix((0, 0, unit(S("radio-short", 1.0, 1.28))), (0, -4, unit(lp(S("toggle", 0, 0.12), 4000))), (0.28, -5, unit(lp(S("toggle", 0, 0.12), 4000)))), 400, 3200, 1.5)]


# --- the world -------------------------------------------------------------------------------------------------

@sound("world/eleven_on", level=-12, top=4200, low=70, out=0.6)
def _():
    pop = lambda f, s: mix((0, 0, unit(speaker(S("relay-loud", 0.035, 0.12), 350, 3200, 4))), (0, -4, unit(low(f, 0.12, 0.12))), (0.02, -20, unit(speaker(white(s, 6), 500, 3000, 0.6) * curve(s, (0, 1), (0.15, 0.4), (1, 0)))))
    return [room(pop(96, 0.9), 1.4, -13, 2600), room(pop(82, 0.9), 1.4, -13, 2600)]
@sound("world/eleven_off", level=-12, top=4200, low=70, out=0.6)
def _():
    pop = lambda r: mix((0, 0, unit(speaker(pitch(S("relay-loud", 0.25, 0.36), r), 350, 3000, 4))), (0, -5, unit(low(74, 0.14, 0.13))))
    return [room(pop(0.9), 1.6, -12, 2400), room(pop(0.8), 1.6, -12, 2400)]
@sound("world/gate", top=5000, low=45, out=0.4)
def _(): return [mix((0, 0, unit(lp(S("cemetery-gate", 1, 3.4), 3500))), (2.2, 0, unit(S("shed-kick", 0.33, 1.4))), (2.2, -2, unit(low(50, 0.5, 0.45)))), S("large-door", 0.3, 4.0)]
@sound("world/door", top=5500, low=70)
def _(): return [S("metal-door", 0.2, 1.8), S("container-door", 0.3, 2.2)]
@sound("world/container", top=6000, low=35, out=0.45)
def _():
    d = S("container-door-2")
    return [mix((0, 0, unit(d[n(0.3):n(3.4)])), (2.6, 0, unit(low(38, 1.4, 1.3))), (2.7, -3, unit(fade(lp(S("steam-vent", 6, 9.5), 4200), 0.3, 2.2))), (3.0, -5, unit(fade(lp(pitch(S("door-ruin", 1, 4), 0.55), 1500), 0.4, 1.8))))]
@sound("world/portal", top=3500, low=40, out=0.5)
def _(): return [mix((0, 0, unit(stretch(S("swoosh-low"), 1.8, 2048))), (0.2, -3, unit(fade(lp(S("wind-gusty", 5, 7.2), 1600), 0.7, 0.9))), (0.0, -9, unit(S("clothing", 4.48, 5.5))))]
@sound("world/thunder", top=1800, low=28, out=0.5, rate=22050)
def _(): return [fade(S("thunder-roll", 2, 10), 0.4, 3), fade(S("thunder-far", 6, 15), 0.6, 3)]
@sound("world/creak", top=3800, low=120, out=0.35)
def _(): return [pitch(S("saloon-sign", 3, 4.6), 0.75), pitch(S("creak-quiet", 2, 4), 0.8), pitch(S("floor-creak", 2, 3.4), 0.85), pitch(old("creak-1"), 0.72)]
@sound("world/clang", top=2600, low=90, out=0.6)
def _(): return [room(lp(pitch(S(k, a, b), r), 2200), 2.2, -4, 1500, 0.02) for k, a, b, r in (("big-pipe", 0, 1, 0.8), ("shed-kick", 0.33, 1.2, 0.8), ("gate-hit", 0, 1.2, 0.55))]
@sound("world/drip", top=4500, low=250, out=0.5)
def _(): return [mix((0, 0, unit(pitch(x, 0.9)))) for x in E("cave-many", 4, 2, 40, longest=0.35, gap=0.4, above=500, rise=10)]
@sound("world/far_dog", top=1800, low=200, out=0.4, rate=22050)
def _(): return [room(lp(pitch(S("dog-garden", 0.5, 3.4), 0.85), 1500), 1.6, -6, 1200, 0.04), room(lp(pitch(S("dog-morning", 0.85, 3.5), 0.8), 1300), 1.6, -6, 1000, 0.04)]
@sound("world/far_cattle", top=1400, low=70, out=0.4, rate=22050)
def _(): return [room(lp(pitch(S("cow-limousin", 0.1, 2.3), 0.72), 1100), 2.4, -5, 900, 0.05)]
@sound("world/far_deer", top=1800, low=90, out=0.4, rate=22050)
def _(): return [room(lp(pitch(S("stag-2", 10.7, 14.8), 0.78), 1500), 3.0, -4, 1500, 0.05)]
@sound("world/far_horn", top=1100, low=50, out=0.5, rate=22050)
def _(): return [room(lp(pitch(S("foghorn-pvc", 0.3, 5.0), 0.7), 800), 3.4, -4, 700, 0.06), room(lp(pitch(S("foghorn-ship", 0.3, 4.6), 0.6), 700), 3.4, -4, 700, 0.06)]
@sound("world/far_truck", top=900, low=38, out=0.35, rate=22050)
def _(): return [fade(lp(S("truck-noisy", 3, 16), 700), 4, 5), fade(lp(pitch(S("van-pass"), 0.7), 700), 4, 4)]
@sound("world/sprinkler", top=5000, low=300, out=0.2)
def _(): return [fade(S("sprinkler-click", 4, 7), 0.3, 0.6), fade(S("sprinkler-pulse", 3, 6), 0.3, 0.6)]
@sound("world/settle", top=3500, low=50, out=0.5)
def _(): return [mix((0, 0, unit(lp(pitch(S("debris", 0.3, 2.6), 0.6), 2600))), (0.1, -4, unit(low(46, 0.6, 0.55)))), lp(pitch(S("debris-fall", 0.5, 3.0), 0.6), 2400), lp(pitch(S("rubble-bag", 0.4, 2.4), 0.55), 2600)]
@sound("world/bubbles", top=2600, low=70, out=0.4)
def _(): return [pitch(S("bubbles-glass", a, a + 1.6), r) for a, r in ((4.0, 0.42), (8.5, 0.5), (12.0, 0.36))]
@sound("world/ice", top=4500, low=50, out=0.5)
def _(): return [room(lp(S("lake-fractures", a, b), 3800), 2.4, -9, 2400) for a, b in ((9.0, 10.6), (39.9, 41.5), (43.9, 46.0))]
@sound("world/cable", top=4500, low=90, out=0.5)
def _():
    ring = lambda f, i: modes(1.8, [(f * k, -5 * j, 1.6 / (1 + 0.35 * j)) for j, k in enumerate((1, 2.02, 3.05, 4.13, 5.2))], i)
    return [mix((0, 0, unit(lp(pitch(S("iron-hits", a, a + 0.5), 0.7), 3000))), (0, -4, unit(lp(ring(f, i), 2600)))) for i, (a, f) in enumerate(((0.0, 174), (0.6, 147), (2.4, 208)))]
@sound("world/relay_trip", top=4500, low=120, out=0.4)
def _(): return [mix(*[(at, g, unit(lp(x, 4000))) for at, g, x in k]) for k in (
    ((0, 0, S("relay-loud", 0.03, 0.2)), (0.16, -4, S("relay-rotary", 1.46, 1.7))), ((0, 0, S("relay-rotary", 1.46, 1.75)), (0.09, -5, S("claw-relay")), (0.31, -2, S("relay-loud", 0.03, 0.2))), ((0, 0, S("radio-switch", 2.52, 2.8)),))]
@sound("world/voices", top=1700, low=200, out=0.4, rate=22050)
def _(): return [room(fade(lp(S("walla", a, a + 3.5), 1300), 0.8, 1.4), 1.4, -7, 1100, 0.02) for a in (4, 12)]


if __name__ == "__main__":
    wanted = sys.argv[1:]
    for name, (make, how) in MADE.items():
        if wanted and not any(w in name for w in wanted): continue
        e = NAMES[name]; NOW[0] = name
        rows = make()
        if len(rows) != max(1, e.takes): raise SystemExit(f"{name} has {len(rows)} takes and the catalogue says {e.takes}")
        for file, x in zip(e.files(), rows): hit(file, x, **how)
        print(f"{name:22} {len(rows)}  " + " ".join(f"{len(x) / RATE:.2f}" for x in rows), flush=True)
    credit("effects", wanted)

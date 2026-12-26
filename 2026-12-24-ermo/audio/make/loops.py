#!/usr/bin/env python3
"""Builds the sounds that go on and on: `python3 audio/make/loops.py [part of a name ...]`. The mixer runs the end of each into its start."""
import sys
from kit import *
from effects import speaker, speech, metal, low

MADE = {}
def loop(name, **how):
    def keep(f): MADE[name] = (f, how); return f
    return keep
def S(key, a, seconds, r=1.0): x = src(key, a, a + seconds * r + 0.05); return (pitch(x, r) if r != 1 else x)[:n(seconds)]
def lay(*parts): return mix(*[(0, g, unit(x)) for g, x in parts])
def sway(x, every=2.5, seed=1, depth=0.35): return x * drift(len(x) / RATE, every, seed, 1 - depth, 1)[:len(x)]
def pulse(hz, seconds, seed=1, sharp=8): return np.clip(np.cos(2 * math.pi * hz * t(seconds)), 0, 1) ** sharp
def hum(hz, seconds, partials, wobble=0.0005):
    """Mains and motors: partials (times, dB) of one tone that is never quite still."""
    k = np.cumsum(hz * (1 + wobble * drift(seconds, 0.9, int(hz), -1, 1))) / RATE
    return sum(db(g) * np.sin(2 * math.pi * k * m + i * 1.3) for i, (m, g) in enumerate(partials))

@loop("loop/fire", top=6500, low=70)
def _(): return lay((0, hp(S("campfire", 0.2, 12), 110)), (-10, sway(lp(S("fire-massive", 2, 12), 500), 1.7)))
@loop("loop/furnace", top=5000, low=30)
def _(): return lay((0, lp(S("furnace-home", 2, 13, 0.8), 1800)), (-4, sway(lp(S("fire-massive", 1, 13), 900), 1.4, 3)), (-14, S("campfire", 0.1, 12)))
@loop("loop/stove", top=7000, low=80)
def _(): return lay((0, S("bacon", 0.1, 12)), (-4, lp(S("flame-loop", 0, 11.9), 1800)))
@loop("loop/generator", top=4500, low=32)
def _(): return lay((0, S("generator-diesel", 4, 13, 0.85)), (-8, lp(S("generator-cabin", 8, 13), 1200)))
@loop("loop/generator_small", top=4500, low=50)
def _(): return lay((0, lp(S("motor-pump", 0, 6.9), 3200)), (-9, lp(S("generator-cabin", 3, 6.9), 2500)))
@loop("loop/strip_light", top=6500, low=90)
def _():
    pops = np.zeros(n(11)); r = rng(4)
    for at in np.sort(r.uniform(0.6, 10.4, 7)): c = bp(white(0.03, int(at * 99)), 1500, 6000) * np.exp(-t(0.03) / 0.003); pops[n(at):n(at) + len(c)] += c
    return lay((0, S("fluoro", 3, 11)), (-13, pops))
@loop("loop/buzz", top=5000, low=80)
def _(): return lay((0, sway(S("light-buzz", 2, 11), 1.1, 2, 0.5)), (-9, hum(120, 11, ((1, 0), (2, -4), (3, -9), (5, -14)))))
@loop("loop/server", top=5500, low=60)
def _():
    disk = hum(143, 13, ((1, 0), (2, -8), (4, -12)), 0.001)
    ticks = bp(white(13, 8), 1200, 5000) * (lp(rng(3).random(n(13)) > 0.9993, 260, 1) * 12)
    return lay((0, S("server-fans", 5, 13)), (-13, disk), (-19, ticks))
@loop("loop/fan", top=5000, low=45)
def _(): k = 0.72 + 0.28 * np.sin(2 * math.pi * 5.5 * t(12)); return lay((0, lp(S("vent-airy", 4, 12), 2400) * k), (-6, hum(88, 12, ((1, 0), (2, -5), (3, -12)))))
@loop("loop/cooler", top=4500, low=40)
def _(): return lay((0, S("fridge-old", 3, 13, 0.85)), (-9, S("cold-compressor", 8, 13)))
@loop("loop/conveyor", top=5500, low=50)
def _():
    beat = 0.45 + 0.55 * pulse(2.6, 12.3, sharp=3)[:n(12.3)]
    return lay((0, lp(S("squeak-wheels", 2, 12.3), 4000)), (-3, hum(74, 12.3, ((1, 0), (2, -3), (3, -8), (6, -14)))), (-5, lp(S("rollers", 6.5, 12.3), 3500) * beat))
@loop("loop/machine", top=4500, low=38)
def _():
    beat = pulse(1.75, 12, sharp=30); thump = lp(brown(12, 4), 200) * beat
    return lay((0, lp(S("factory", 3, 12), 2200)), (-3, hum(58, 12, ((1, 0), (2, -2), (3, -7), (5, -13), (8, -18)))), (-3, thump), (-13, bp(S("squeak-wheels", 4, 12), 900, 3000) * (0.3 + 0.7 * pulse(0.875, 12, sharp=6))))
@loop("loop/pump", top=4000, low=40)
def _(): return lay((0, S("pump-basement", 2.5, 12, 0.85)), (-4, lp(S("bath", 6, 12), 1500) * (0.4 + 0.6 * pulse(1.1, 12, sharp=2))))
@loop("loop/vent", top=5000, low=50)
def _(): return lay((0, sway(S("vent-rich", 6, 13), 3, 5, 0.25)), (-10, lp(S("vent-airy", 9, 13), 1200)))
@loop("loop/radio", top=3600, low=250)
def _():
    voice = speech(13, 77, 132, pace=4.2) * lp(np.repeat((rng(6).random(9) > 0.35) * 1.0, n(13) // 9 + 1)[:n(13)], 3, 1)
    return speaker(lay((0, voice), (-7, S("radio-ssb", 12, 13)), (-9, S("static-2", 0.5, 13) if len(src("static-2")) > 14 * RATE else white(13, 2))), 350, 3200, 1.5)
@loop("loop/heap", top=5500, low=62)
def _(): return lay((0, sway(lp(S("fire-massive", 0.5, 15, 0.8), 650), 2.6, 11, 0.5)), (-4, tame(hp(S("bonfire-pine", 4, 15), 400), -20)), (-9, sway(lp(S("steam-vent", 3, 15), 1600), 3.1, 12, 0.9)))
@loop("loop/spark", top=6500, low=90, level=-31)
def _():
    k = 13; x = np.zeros(n(k)); r = rng(21); bits = [fade(S("arc-weld", a, 0.22), 0.002, 0.1) for a in (0.8, 1.7, 2.6)] + [fade(S("spark-weld", a, 0.4), 0.002, 0.25) for a in (0.2, 1.25)]
    for at in (0.9, 1.05, 1.32, 4.1, 6.6, 6.72, 7.2, 7.31, 10.4, 11.5): b = unit(pitch(bits[int(r.integers(len(bits)))], r.uniform(0.8, 1.2))) * db(r.uniform(-9, 0)); x[n(at):n(at) + len(b)] += b[:n(k) - n(at)]
    return mix((0, 0, tame(x, -17, 4500)), (0, -21, unit(hum(100, k, ((1, 0), (2, -3), (3, -7), (6, -13))))))
@loop("loop/tube", top=5500, low=90)
def _():
    """A tube that starts, catches for a moment and goes out again."""
    k = 15; gate, ticks = np.zeros(n(k)), np.zeros(n(k)); r = rng(33); at = 0.4; bits = [unit(fade(hp(S("fluoro-fixture", a, 0.3), 500), 0.002, 0.08)) for a in (1.4, 1.9, 2.4, 2.9, 5.1)] + [unit(fade(S("fluoro-on", a, 0.3), 0.002, 0.08)) for a in (3.9, 4.2)]
    while at < k - 1:
        long = r.choice([0.06, 0.09, 0.14, 0.9, 2.4]); gate[n(at):n(at + long)] = r.uniform(0.5, 1); b = bits[int(r.integers(len(bits)))] * r.uniform(0.4, 1); ticks[n(at):n(at) + len(b)] += b[:n(k) - n(at)]; at += long + r.choice([0.05, 0.12, 0.3, 1.6, 2.8])
    buzz = unit(S("light-buzz", 2, k)) + unit(hum(120, k, ((1, 0), (2, -2), (3, -6), (5, -10), (9, -16)))) * 0.5
    return mix((0, 0, buzz * lp(gate, 90, 1)), (0, -4, unit(ticks)), (0, -26, unit(hum(60, k, ((1, 0), (2, -6))))))
@loop("loop/generator_failing", top=4200, low=34)
def _():
    """It misses, sinks, and catches itself."""
    k = 16; good = S("generator-diesel", 4, k + 6, 0.85); load = 1 - 0.38 * np.clip(drift(k, 1.9, 8, -0.7, 1), 0, 1); at = np.cumsum(load) % (len(good) - 2)
    x = np.interp(at, np.arange(len(good)), good); miss = 1 - 0.8 * np.clip(lp((rng(9).random(n(k)) > 0.9999) * 1.0, 6, 1) * 900, 0, 1)
    return lay((0, x * miss * (0.55 + 0.45 * load)), (-7, lp(S("biplane-sputter", 4, k, 0.7), 1500)), (-9, lp(S("generator-cabin", 8, k), 700)))
def station(x, seed, noise=-9):
    """Far away on short waves: it sinks into the static and comes back."""
    k = int(len(x) / RATE * 10) / 10; m = n(k); far = drift(k, 2.7, seed, 0.12, 1); tuning = fade(tame(S("radio-tuning", 0.5, 14), -18), 1, 1.5)
    air = unit(S("radio-ssb", 12, k))[:m] * (1.15 - far) * db(noise + 4); air[n(1):n(1) + len(tuning)] += unit(tuning) * db(noise - 3)
    return speaker(unit(x[:m] * far) + air + unit(white(k, seed)) * db(noise - 4), 350, 3000, 1.4)
@loop("loop/radio_song", top=3200, low=250)
def _():
    """A slow waltz on a piano that nobody tuned."""
    key = lambda note, s: lib("VCSL", f"Chordophones/Zithers/Upright Piano, Knight/Sustains/Player_vl1_rr1_{note}.wav")[:n(s)]
    k = 18; x = np.zeros(n(k) + 4 * RATE); beat = 0.75
    def put(at, note, up, g, s=2.2): y = fade(pitch(key(note, s), 2 ** (up / 12)), 0.002, 0.8) * db(g); i = n(at); x[i:i + len(y)] += y
    for bar, (low_, high) in enumerate((("A1", 0), ("A1", 0), ("A1", 5), ("A1", 5), ("A1", -5), ("A1", -5), ("A1", 0), ("A1", 0))):
        put(bar * 3 * beat, "A1", high, -2); put((bar * 3 + 1) * beat, "A2", high + 3, -9, 1.2); put((bar * 3 + 2) * beat, "A2", high + 7, -9, 1.2)
    for at, up in ((0, 7), (2, 8), (3, 7), (5, 3), (6, 5), (8, 8), (9, 5), (12, 2), (14, 3), (15, -1), (17, 2), (18, 3), (20, 0), (21, 0)): put(at * beat, "D#3", up + 6, -3)
    tail = x[n(k):]; x = x[:n(k)]; x[:len(tail)] += tail; return station(vary(x, *[(i / 24, 1 + 0.008 * math.sin(i * 1.7)) for i in range(25)])[:n(k - 0.2)], 5)
@loop("loop/radio_count", top=3200, low=250)
def _():
    """Somebody reads groups of five to nobody."""
    k = 17; x = np.zeros(n(k)); r = rng(14)
    for group in range(3):
        for i in range(5): w = unit(speech(0.42, 200 + int(r.integers(9)), 172, pace=3.2)); a = n(0.8 + group * 5.3 + i * 0.86); x[a:a + len(w)] += w
        p = unit(tone(1000, 0.09) * curve(0.09, (0, 0), (0.1, 1), (0.9, 1), (1, 0))) * db(-7); a = n(0.25 + group * 5.3); x[a:a + len(p)] += p
    return station(x, 9, -8)
@loop("loop/phone_booth", top=3400, low=200)
def _(): return speaker(lay((0, hum(425, 11, ((1, 0), (2, -22)), 0.0002) * 0.7), (-15, hum(50, 11, ((2, 0), (6, -6), (9, -10)))), (-19, white(11, 5))), 300, 3200, 0.8)
@loop("loop/beacon", top=4000, low=90)
def _():
    x = np.zeros(n(12))
    for i in range(6):
        b = tone(660 if i % 3 else 588, 0.42) * curve(0.42, (0, 0), (0.06, 1), (0.8, 0.8), (1, 0)); at = n(0.7 + i * 2.0 - (0.0 if i % 3 else 0.12)); x[at:at + len(b)] += b
    return lay((0, room(speaker(x, 400, 2600, 0.8), 1.5, -9, 2200)[:n(12)]), (-12, hum(100, 12, ((1, 0), (2, -5), (3, -9)))))
@loop("loop/choir", top=3000, low=45)
def _():
    k = 14; chord = (98.0, 146.8, 196.0, 220.0, 293.7)
    fans = sum(db(-3 * i) * hum(f * (1 + 0.0012 * (i % 3 - 1)), k, ((1, 0), (2, -7 - i), (3, -15)), 0.0016) * drift(k, 3.1, 20 + i, 0.25, 1) for i, f in enumerate(chord))
    air = sum(bp(white(k, 30 + i), f * 0.985, f * 1.015) * drift(k, 2.3, 40 + i, 0.3, 1) for i, f in enumerate(v * 2 for v in chord))
    return lay((0, fans), (-4, air), (-6, lp(S("server-fans", 20, k), 1500)))
@loop("loop/container", top=3500, low=35)
def _(): return lay((0, lp(S("heater", 3, 13), 900)), (-3, hum(49, 13, ((1, 0), (2, -4), (3, -6), (4, -14)))), (-13, sway(lp(pitch(src("wind-inside", 5, 21), 0.9)[:n(13)], 1800), 2.4, 8, 0.6)))
@loop("loop/water", top=6000, low=120)
def _(): return lay((0, S("lap-hudson", 8, 14)), (-5, lp(S("bath", 14, 14), 2500)))
@loop("loop/glass", top=7000, low=200)
def _():
    k = 14; r = rng(12); x = np.zeros(n(k) + RATE * 4)
    for i in range(17):
        ring = shelf(pitch(src("wine-glass", 0, 3), r.choice([1.0, 1.122, 1.335, 1.498, 1.782]) * r.choice([1, 1, 2])), 4500, -8); ring = fade(ring, 0.03, 1); at = n(r.uniform(0, k - 0.2)); x[at:at + len(ring)] += ring * db(r.uniform(-20, -7))
    tail = x[n(k):]; x = x[:n(k)]; x[:len(tail)] += tail[:n(k)]
    return lay((0, x), (-12, lp(S("grass-wind", 4, k), 3000)))
@loop("loop/flag", top=4500, low=70)
def _(): return lay((0, S("flag-cloth", 5, 14)), (-8, lp(S("wind-gusty", 6, 14), 900)))
@loop("loop/still", top=4500, low=90)
def _(): return lay((0, S("bath", 3, 12)), (-3, sway(np.tile(lp(S("bubbles-deep", 0.02, 2.9), 2500), 5)[:n(12)], 1.3, 4, 0.8)), (-9, lp(S("flame-loop", 0, 11.9), 1500)), (-19, sway(lp(np.tile(S("gas-leak", 0.2, 7), 2)[:n(12)], 5000), 1.9, 7, 0.9)))
@loop("loop/sprinkler", top=6500, low=200)
def _(): return lay((0, S("sprinkler-pulse", 1.5, 8.4)), (-5, S("sprinkler-click", 6, 8.4)), (-9, lp(S("rain-light", 4, 8.4), 5000)))
@loop("loop/crowd", top=3200, low=150)
def _(): return lay((0, lp(S("walla", 4, 13), 2200)), (-4, lp(S("men-murmur", 2, 13), 1800)), (-13, bp(S("men-dice", 6, 13), 700, 3500)))
@loop("loop/mirror", top=4000, low=60)
def _(): return lay((0, sway(lp(S("wire-contact", 6, 13), 2500), 2.8, 3, 0.5)), (-4, hum(92, 13, ((1, 0), (2, -6), (3, -8), (5, -15)))), (-15, hum(368, 13, ((1, 0), (1.5, -9))) * drift(13, 2, 6, 0, 1)))
@loop("loop/locker", top=3500, low=80)
def _(): return lay((0, S("fridge-in", 2, 12)), (-7, hum(120, 12, ((1, 0), (2, -6), (4, -11)))))
@loop("loop/rotor", top=5500, low=70)
def _(): return lay((0, pitch(src("drone-fpv", 1, 13), 0.7)[:n(12)]), (-6, S("drone-indoor", 5, 12, 0.8)), (-4, lp(brown(12, 6), 260) * (0.4 + 0.6 * pulse(17, 12, sharp=2))))
@loop("loop/tracks", top=4500, low=32)
def _(): return lay((0, S("tracked", 0.3, 10.5, 0.8)), (-3, S("tank", 3.2, 10.5, 0.85)), (-9, lp(S("generator-diesel", 20, 10.5, 0.7), 700)))
@loop("loop/van", top=4500, low=32)
def _(): return lay((0, S("van-inside", 8, 13)), (-2, pitch(src("generator-diesel", 25, 40), 0.75)[:n(13)]), (-8, hum(41, 13, ((1, 0), (2, -2), (3, -6), (4, -9)), 0.006)))
@loop("loop/flame", top=5500, low=45)
def _(): return lay((0, S("flame-loop", 0, 11.9)), (-2, lp(np.concatenate([S("flame-bursts", 3.0, 9.8), S("flame-bursts", 15.5, 2.1)]), 3500)), (-4, sway(lp(S("fire-massive", 4, 11.9), 600), 0.6, 2, 0.6)))
@loop("loop/arc", top=6000, low=60)
def _():
    z = np.concatenate([fade(S("arc-weld", 1.7, 2.6), 0.05, 0.05), fade(S("arc-20kv", 0.6, 4.6), 0.05, 0.05), fade(S("arc-weld", 0.2, 1.1), 0.02, 0.05)])
    k = len(z) / RATE; return lay((0, tame(z, -19, 4500)), (-3, hum(100, k, ((1, 0), (2, -3), (3, -6), (5, -11), (7, -14)), 0.002)[:len(z)]))
@loop("loop/beam", top=5000, low=50)
def _():
    k = 12; body = hum(110, k, ((1, 0), (2, -3), (3, -5), (4.02, -9), (6.01, -12)), 0.003) * (0.75 + 0.25 * np.sin(2 * math.pi * 9 * t(k)))
    return lay((0, body), (-3, sway(tame(S("hv-buzz", 2, k)), 0.7, 3, 0.5)), (-5, lp(S("flame-loop", 0, 11.9), 2500)))
@loop("loop/gas", top=6000, low=150)
def _(): return lay((0, sway(np.tile(tame(S("gas-leak", 0.2, 7.2), -20, 3500), 2)[:n(13)], 1.7, 5, 0.4)), (-5, lp(S("steam-vent", 5, 13), 2500)))
@loop("loop/line", top=3600, low=180)
def _(): return speaker(lay((0, white(13, 3)), (-7, hum(50, 13, ((2, 0), (4, -5), (6, -7), (9, -9)))), (-14, S("radio-ssb", 14, 13))), 350, 3300, 0.5)

if __name__ == "__main__":
    wanted = sys.argv[1:]
    for name, (make, how) in MADE.items():
        if wanted and not any(w in name for w in wanted): continue
        NOW[0] = name; x = make(); bed(name, x, **how); print(f"{name:22} {len(x) / RATE:.2f}", flush=True)
    credit("loops", wanted)
    left = [k for k in NAMES if k.startswith("loop/") and k not in MADE]
    if left: print("without a maker:", *left)

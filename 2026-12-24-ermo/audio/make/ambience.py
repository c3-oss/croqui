#!/usr/bin/env python3
"""Builds the air of each map, two layers of different length: `python3 audio/make/ambience.py [part of a name ...]`."""
import sys
from kit import *
from effects import speaker, metal, low, speech
from loops import hum, pulse

MADE = {}
def air(name, seconds, **how):
    def keep(f): MADE[name] = (f, seconds, how); return f
    return keep

def weave(key, seconds, a=0.0, b=None, piece=9.0, wide=0.75, r=1.0, seed=None):
    """An endless stretch of a recording: overlapping pieces from random places, others for the left than for the right."""
    x = src(key, a, b, 2) if a or b else src(key, sides=2)
    if r != 1: x = np.stack([pitch(x[:, 0], r), pitch(x[:, 1], r)], 1)
    piece = min(piece, len(x) / RATE * 0.7); over = piece * 0.4; go = rng(seed or f"{key}{seconds}"); total = n(seconds); ramp = np.sin(np.linspace(0, math.pi / 2, n(over)))
    def line():
        out = np.zeros((total + n(piece) * 2, 2)); at = 0
        while at < total + n(over):
            p = int(go.uniform(0, len(x) - n(piece))); y = x[p:p + n(piece)].copy(); y[:len(ramp)] *= ramp[:, None]; y[-len(ramp):] *= ramp[::-1, None]
            if go.random() < 0.5: y = y[:, ::-1]
            out[at:at + len(y)] += y; at += len(y) - len(ramp)
        return out[n(over):n(over) + total]
    one, two = line(), line(); m = math.sqrt(1 - wide * wide)
    y = one * m + np.stack([one[:, 0], two[:, 1]], 1) * wide
    return y / (loudness(y) and db(loudness(y) + 20))

def even(x): return x / db(loudness(x) + 20)
def wide(make, *a, **k): return np.stack([make(*a, seed=1, **k), make(*a, seed=2, **k)], 1)
def sway(x, every, seed=1, low=0.3): s = len(x) / RATE; return x * drift(s, every, seed, low, 1)[:len(x), None]
def soft(x, hz, order=2): return lp(x, hz, order)
def lay(seconds, *parts):
    out = np.zeros((n(seconds), 2))
    for g, x in parts: m = min(len(x), len(out)); out[:m] += even(x)[:m] * db(g)
    return out
def scatter(seconds, sounds, count, seed, quiet=(-14, -4), dull=(900, 3500), space=2.2, wet=-3, near=0.8):
    """Things that happen now and then, each somewhere else and at another distance. What passes the end returns at the start."""
    go = rng(seed); tail = 6; dry = np.zeros((n(seconds + 12), 2)); at = go.uniform(0, seconds / count)
    for i in range(count):
        x = sounds[int(go.integers(len(sounds)))]; x = lp(pitch(x / (loudest(x) and db(loudest(x) + 14)), go.uniform(0.85, 1.15)), go.uniform(*dull)); p = n(at)
        dry[p:p + len(x)] += (pan(x, go.uniform(-near, near)) * db(go.uniform(*quiet)))[:len(dry) - p]
        at += seconds / count * go.uniform(0.5, 1.5)
        if at > seconds: break
    y = room(dry, space, wet, 2200); out = y[:n(seconds)].copy(); rest = y[n(seconds):][:n(seconds)]; out[:len(rest)] += rest; return out

def cluster(seconds, notes, every=4.0, seed=1, width=0.004):
    """Held tones that swell one after another, a little out of tune with themselves."""
    k = np.arange(n(seconds)) / RATE; out = np.zeros((len(k), 2))
    for i, (f, g) in enumerate(notes):
        for side in (0, 1):
            f2 = round(f * (1 + width * (side - 0.5) * (1 if i % 2 else -1)) * seconds) / seconds
            v = np.sin(2 * math.pi * f2 * k + i + side) + 0.3 * np.sin(4 * math.pi * f2 * k + i) + 0.1 * np.sin(6 * math.pi * f2 * k)
            out[:, side] += v * drift(seconds, every, seed * 31 + i * 2 + side, 0.15, 1) ** 1.5 * db(g)
    return out

@air("amb/halfway_a", 57, top=9000)
def _(s): return lay(s, (0, soft(weave("rain-light", s), 5200)), (-6, soft(weave("rain-roof-2", s), 5000)), (-7, soft(weave("rain-porch", s), 2500)), (-7, soft(weave("truck-night", s, 10, 45), 260)))
@air("amb/halfway_b", 47, top=5000)
def _(s):
    knocks = [src("thud-pipe", 0, 0.8), src("wood-clatter", 0.6, 1.4), src("pot", 0, 0.8), src("anvil-2", 0, 1.0)]
    return lay(s, (0, soft(weave("walla", s, 3, 18, 6), 1500)), (-5, soft(weave("men-murmur", s, 1, 15, 5), 1100)), (-3, soft(weave("generator-diesel", s, r=0.85), 420)), (-14, cluster(s, ((100, 0), (200, -5), (300, -9)), 6)), (-13, scatter(s, knocks, 9, 3)))

@air("amb/verge_a", 59, top=9000)
def _(s): return lay(s, (0, sway(soft(weave("grass-wind", s, 0, 16), 4200), 6, 2, 0.35)), (-3, soft(weave("wind-gusty", s, r=0.9), 1800)), (-9, soft(weave("reeds", s), 6500)), (-14, soft(weave("crickets-quiet", s), 6500)))
@air("amb/verge_b", 43, top=7000)
def _(s):
    shutter = [pitch(src("saloon-sign", 3, 4.6), 0.7), pitch(src("creak-quiet", 2, 4), 0.7), pitch(src("floor-creak", 2, 3.4), 0.8)]
    ticks = soft(hp(weave("sprinkler-pulse", s, 1, 10, 6, 0.95), 700), 3800)
    return lay(s, (0, soft(weave("wind-lines", s), 1600)), (-9, room(ticks, 1.2, -4, 2500)), (-12, scatter(s, shutter, 6, 8, dull=(900, 2400))))

@air("amb/cinder_a", 61, top=7000, low=28)
def _(s): return lay(s, (0, sway(soft(weave("fire-massive", s, r=0.7), 500), 5, 3, 0.5)), (-4, soft(weave("rumble-low", s), 300)), (-5, soft(weave("wind-storm", s, r=0.6), 700)), (-9, soft(hp(weave("campfire", s), 900), 5500)))
@air("amb/cinder_b", 46, top=5000, low=30)
def _(s):
    groans = [pitch(src("rail-scrape", 0, 4), 0.35), pitch(src("scrape-dark", 0, 5), 0.4), pitch(src("door-ruin", 1, 5), 0.4), pitch(src("pipe-scrape", 2, 5), 0.32)]
    falls = [pitch(src("debris", 0.3, 2.6), 0.6), pitch(src("debris-fall", 0.5, 3), 0.55), pitch(src("rubble-bag", 0.4, 2.4), 0.5)]
    return lay(s, (0, soft(weave("wind-inside", s, r=0.7), 900)), (-5, scatter(s, groans, 5, 5, dull=(500, 1300), space=4, wet=0)), (-7, scatter(s, falls, 7, 6, dull=(700, 2400), space=2.5)))

@air("amb/lowwater_a", 58, top=8000)
def _(s):
    drops = takes(src("cave-many", 2, 40), 6, longest=0.35, gap=0.4, above=500, rise=10)
    return lay(s, (0, soft(weave("lap-hudson", s), 5000)), (-5, soft(weave("bath", s), 2200)), (-6, soft(weave("wind-plain", s, r=0.8), 700)), (-10, scatter(s, drops, 26, 4, quiet=(-16, -3), dull=(2500, 6000), space=2.6, wet=0)))
@air("amb/lowwater_b", 49, top=3500, low=32)
def _(s):
    hulls = [pitch(src("lap-hull", a, a + 1.2), 0.5) for a in (4, 11, 19, 27)] + [pitch(src("big-pipe"), 0.6)]
    return lay(s, (0, soft(weave("underwater-hum", s, r=0.8), 500)), (-7, room(soft(weave("wind-door", s, r=0.6), 900), 3.5, 0, 900)), (-8, scatter(s, hulls, 9, 7, dull=(500, 1500), space=3.2, wet=0)))

@air("amb/fulfilment_a", 56, top=6000)
def _(s): return lay(s, (0, soft(weave("factory", s), 1600)), (-5, soft(weave("vent-airy", s, r=0.85), 900)), (-9, cluster(s, ((60, 0), (120, -3), (180, -10), (240, -9)), 7)), (-15, soft(weave("fluoro", s, r=0.5), 4000)))
@air("amb/fulfilment_b", 45, top=4500)
def _(s):
    far = [vary(src("ramp-van", 6, 8.4), (0, 0.6), (0.3, 1), (0.8, 1), (1, 0.6)), src("rollers", 6.5, 9), pitch(src("bed-servo", 0.1, 1.6), 0.6), src("shed-13", 0.4, 1.6), pitch(src("hatch", 0, 2), 0.8)]
    belts = soft(weave("squeak-wheels", s, 1, 17, 6, r=0.8), 1500)
    return lay(s, (0, room(belts, 3.2, -1, 1400)), (-6, scatter(s, far, 11, 9, dull=(700, 2600), space=3.6, wet=1)), (-10, soft(weave("rollers", s, 15, 32, 5), 1700)))

@air("amb/tether_a", 60, top=7500, low=32)
def _(s): return lay(s, (0, soft(weave("harbour-calm", s), 1500)), (-4, soft(weave("lap-hull", s, 3, 36), 2400)), (-5, soft(weave("wind-howl", s, r=0.7), 900)), (-12, soft(weave("lap-erie", s), 4500)))
@air("amb/tether_b", 48, top=3500, low=32)
def _(s):
    chains = [pitch(src("chain-drag", 0.5, 2.4), 0.7), pitch(src("chain-drag", 4.9, 6.6), 0.65), pitch(src("creak-slow", 1, 3), 0.6), pitch(src("gate-hit", 0, 1.2), 0.45), pitch(src("crane-shroud", 9.8, 11.6), 0.7)]
    return lay(s, (0, cluster(s, ((49, 0), (49.6, -2), (98.4, -5), (147, -12), (73.6, -11)), 6, 4)), (-3, soft(weave("heater", s, 2, 29), 600)), (-8, soft(weave("crane-shroud", s), 1500)), (-9, scatter(s, chains, 8, 2, dull=(700, 2200), space=3.4, wet=0)))

@air("amb/white_a", 58, top=8000)
def _(s): return lay(s, (0, soft(weave("wind-plain", s), 3000)), (-4, sway(soft(weave("wind-whistle", s, r=0.8), 1500), 8, 5, 0.1)), (-15, sway(soft(hp(weave("salt-pour", s, 1, 15, 5), 2500), 7000), 5, 6, 0.0)))
@air("amb/white_b", 47, top=4500)
def _(s):
    turn = [fade(pitch(src("servo-sg90", a, b), r), 0.1, 0.25) for a, b, r in ((10.12, 10.95, 0.5), (11.6, 12.35, 0.42), (12.88, 13.3, 0.4))]
    return lay(s, (0, cluster(s, ((92, 0), (138, -7), (184.6, -6), (276, -14)), 7, 6)), (-3, soft(weave("wire-contact", s, 24, 40, 6), 1100)), (-8, scatter(s, turn, 24, 5, quiet=(-18, -6), dull=(900, 2200), space=2.4, wet=1, near=1)))

@air("amb/relay_a", 62, top=7000)
def _(s): return lay(s, (0, weave("wind-howl", s, r=0.8)), (-5, soft(weave("wind-winter", s, 4, 43, r=0.85), 1400)), (-7, soft(weave("wind-storm", s, r=0.7), 500)))
@air("amb/relay_b", 48, top=5000)
def _(s):
    bits = [speaker(src("radio-ssb", a, a + 1.6), 400, 2600, 0.6) for a in (12, 20, 28)]
    return lay(s, (0, soft(weave("flag-cloth", s), 2200)), (-3, soft(weave("wire-contact", s, 0, 14, 6), 1400)), (-4, soft(weave("wind-lines", s, r=0.8), 700)), (-15, scatter(s, bits, 5, 3, dull=(1200, 2000), space=1.8)))

@air("amb/glasswood_a", 59, top=7000)
def _(s):
    bowed = stretch(src("glass-bowed", 0.5, 9), 3.0); bowed = bowed[:, None] if bowed.ndim == 1 else bowed; b = np.resize(pitch(bowed[:, 0], 0.5), n(s))
    ring = np.stack([b, np.roll(b, n(7))], 1); join = n(3); w = np.linspace(0, 1, join)[:, None]; ring[:join] *= w ** 0.5
    return lay(s, (0, soft(weave("overhang", s), 2600)), (-4, soft(weave("reeds", s, r=0.8), 4500)), (-9, room(soft(sway(ring, 7, 4, 0.05), 1500), 4, -2, 1800)))
@air("amb/glasswood_b", 50, top=6500)
def _(s):
    rings = [shelf(fade(pitch(src("wine-glass", 0, 3), r), 0.004, 1.2), 4000, -8) for r in (0.75, 0.84, 1.0, 1.122, 1.498)] + [shelf(pitch(src("cocktail", 0, 1.6), r), 4000, -9) for r in (0.6, 0.8)]
    ice = [pitch(src("lake-fractures", a, a + 1.6), 0.8) for a in (9, 39.9, 43.9)]
    return lay(s, (0, scatter(s, rings, 15, 11, quiet=(-16, -7), dull=(1400, 3600), space=5.5, wet=5, near=1)), (-6, scatter(s, ice, 5, 12, dull=(700, 2000), space=4, wet=2)), (-3, soft(weave("wind-whistle", s, r=0.55), 700)))

@air("amb/choir_a", 60, top=5000, low=35)
def _(s): return lay(s, (0, cluster(s, ((49, -4), (98, 0), (146.8, -4), (196, -5), (220, -7), (293.7, -10)), 7, 9)), (-4, soft(weave("server-fans", s), 1200)), (-9, soft(weave("server-room", s, 0, 20), 1800)))
@air("amb/choir_b", 49, top=5000, low=60)
def _(s):
    def voices(notes, seed):
        out = np.zeros((n(s), 2))
        for i, f in enumerate(notes):
            for side in (0, 1):
                x = rng(seed * 100 + i * 2 + side).standard_normal(n(s)); X = np.fft.rfft(x); hz = np.fft.rfftfreq(len(x), 1 / RATE)
                body = sum(db(-7 * (m - 1)) * np.exp(-0.5 * ((hz - f * m) / (f * 0.0035 * m)) ** 2) for m in (1, 2, 3)); out[:, side] += unit(np.fft.irfft(X * body, len(x))) * drift(s, 5, seed + i * 7 + side, 0.05, 1) ** 1.6 * db(-1.5 * i)
        return out
    return lay(s, (0, room(voices((293.7, 440, 493.9, 587.3, 659.3), 3), 3.5, -2, 2600)), (-7, soft(weave("server-binaural", s), 2500)), (-13, soft(weave("bath", s, r=0.6), 900)))

if __name__ == "__main__":
    wanted = sys.argv[1:]
    for name, (make, seconds, how) in MADE.items():
        if wanted and not any(w in name for w in wanted): continue
        NOW[0] = name; x = make(seconds); bed(name, x, quality=2, rate=32000, **how); print(f"{name:22} {len(x) / RATE:.1f} s  sides alike {np.corrcoef(x[:, 0], x[:, 1])[0, 1]:.2f}  {(AUDIO / (name + '.ogg')).stat().st_size / 1e3:.0f} KB", flush=True)
    credit("ambience", wanted)

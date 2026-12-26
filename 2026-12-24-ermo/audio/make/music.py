#!/usr/bin/env python3
"""Plays the music from recorded notes: `python3 audio/make/music.py [piece ...]`.
Each place has one idea. Its calm and its danger share bars, length and harmony, so that one can turn into the other anywhere."""
import os, sys
from kit import *
from effects import metal

STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def midi(name):
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name); return 12 * (int(m[3]) + 1) + STEP[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]]

# instrument: (library, path with the label of the note in {}, labels, semitones from label to sound)
BOX = {
    "bass": ("VSCO-2-CE", "Strings/Solo Contrabass/SusVib/BKCtbss_SusVib_{}_v1_rr1.wav", "F#0 G0 A#0 C1 D1 E1 F#1 G#1 A1 C#2 E2 G#2 B2", 12),
    "bass-hard": ("VSCO-2-CE", "Strings/Solo Contrabass/SusNV/BKCtbss_SusNV_{}_v3_rr1.wav", "E0 F#0 A#0 C1 D1 E1 F#1 G#1 A1 C#2 E2", 12),
    "cello": ("VSCO-2-CE", "Strings/Cello Section/susvib/susvib_{}_v1_1.wav", "C1 E1 G1 B1 D2 F2 A2 C3 E3 G3 B3 D4", 12),
    "cello-trem": ("VSCO-2-CE", "Strings/Cello Section/trem/trem_{}_v1_1.wav", "B1 D2 F2 A2 C3 E3 G3", 12),
    "cello-trem-low": ("VSCO-2-CE", "Strings/Cello Section/trem/trem_{}_v2_1.wav", "C1 E1 G1 B2 D2", 12),
    "viola": ("VSCO-2-CE", "Strings/Viola Section/susvib/ViolaEns_susvib_{}_v1_1.wav", "C2 D2 E2 G2 B2 D3 F3 A3 C4 E4 G4", 12),
    "violin": ("VSCO-2-CE", "Strings/Violin Section/susVib/VlnEns_susVib_{}_v1.wav", "G2 A2 B2 D3 F#3 A3 C4 E4 G4 B4 D5", 12),
    "tuba": ("VSCO-2-CE", "Brass/Tuba/sus/Tuba3_sus_{}_v1_rr1_Mid.wav", "F0 A#0 D#1 F1 A#1 D2 F2 A#2", 12),
    "trombone": ("VSCO-2-CE", "Brass/Tenor Trombone/sus/tenortbn_sus_{}_v1_1.wav", "A#0 C#1 D#1 F1 A#1 D2 F2 C3", 12),
    "trombone-hard": ("VSCO-2-CE", "Brass/Tenor Trombone/sus/tenortbn_sus_{}_v3_1.wav", "D#1 F1 A#1 D2 C3", 12),
    "horn": ("VSCO-2-CE", "Brass/F Horn/sus/MOHorn_sus_{}_v1_1.wav", "A0 C1 D#1 A#1 D2 F2 A2 C3", 12),
    "clarinet": ("VSCO-2-CE", "Woodwinds/Clarinet/susLong/DCClar_susLong_{}_v1_rr1_sum.wav", "D2 F2 A#2 D3 A#3 D4", 12),
    "organ": ("VCSL", "Aerophones/Edge-blown Aerophones/Pipe Organ/Quiet/NT5_Man3Quiet_{}_rr1.wav", "A1 C2 D#2 F#2 A2 C3 D#3 F#3 A3 C4 D#4 F#4 A4", 12),
    "pedal": ("VCSL", "Aerophones/Edge-blown Aerophones/Pipe Organ/Quiet Pedal/NT5_PedalQuiet_{}_rr1.wav", "C1 D#1 F#1 A1 C2 D#2 F#2 A2", 12),
    "pedal-loud": ("VCSL", "Aerophones/Edge-blown Aerophones/Pipe Organ/Loud Pedal/Rode_Pedal_{}.wav", "C1 D#1 F#1 A1 C2 D#2", 0),
    "vibes": ("VCSL", "Idiophones/Struck Idiophones/Vibraphone/Bowed/Vibes_bowed_{}_rr1_Main.wav", "A2 E3 G3 D4 A4 E5", 12),
    "glasses": ("VCSL", "Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow/{}_Main.wav", "D#4 F#4 A#4 D5", 12),
    "piano": ("VCSL", "Chordophones/Zithers/Upright Piano, Knight/Sustains/Player_vl1_rr1_{}.wav", "A-1 C#0 D#0 F0 A0 B0 C#1 D#1 F1 A1 B1 C#2 D#2 F2 A2 B2 C#3 D#3 F3 A3 B3 C#4 D#4 F4 A4", 12),
    "chimes": ("VCSL", "Idiophones/Struck Idiophones/Hand Chimes/sus_{}_r01_main.wav", "C3 D3 E3 F#3 G#3 A#3 C4 D4 E4 F#4 G#4 A4 C5 D5", 12),
    "bells": ("VCSL", "Idiophones/Struck Idiophones/Tubular Bells 1/chimes_{}.wav", "C3 D3 E3 F#3 G#3 A#3", 12),
}
ODD = {"glasses": {"D#4": "glass1_D#4_Slow_1", "F#4": "glass2_F#4_Slow_1", "A#4": "glass3_A#4_Slow_1", "D5": "glass4_D5_Slow_2"}, "bells": {"C3": "C3_pp_rr2", "D3": "D3_pp_rr3", "E3": "E3_pp_rr1", "F#3": "F#3_p_rr1", "G#3": "G#3_p_rr2", "A#3": "A#3_pp_rr1"}}
STRUCK = {"piano", "chimes", "bells"}
SEAT = {"bass": 0.15, "bass-hard": 0.15, "cello": 0.3, "cello-trem": 0.35, "cello-trem-low": 0.25, "viola": -0.1, "violin": -0.4, "tuba": 0.1, "trombone": -0.25, "trombone-hard": -0.25, "horn": -0.35, "clarinet": -0.2, "organ": 0, "pedal": 0, "pedal-loud": 0, "vibes": 0.35, "glasses": -0.3, "piano": -0.12, "chimes": 0.3, "bells": 0.25}

HELD = {}
def tuned(instrument, label, file):
    """How far a recording is from the note it names, in semitones, and where it starts."""
    if (instrument, file) in HELD: return HELD[instrument, file]
    repo, path, labels, up = BOX[instrument]; x = lib(repo, path.format(file)); x = x - x.mean()
    loud = envelope(x, 0.02); first = int(np.argmax(loud > loud.max() * db(-34))); x = x[max(0, first - n(0.004)):]
    want = 440 * 2 ** ((midi(label) + up - 69) / 12); a = n(0.5); piece = x[a:a + n(2.5)] if len(x) > n(3.2) else x[len(x) // 5:]
    size = 1 << 19; spectrum = np.abs(np.fft.rfft(piece * np.hanning(len(piece)), size)); hz = np.fft.rfftfreq(size, 1 / RATE); score = []
    cents = np.arange(-90, 91, 2)
    for c in cents:
        f = want * 2 ** (c / 1200); score.append(sum(np.interp(f * k, hz, spectrum) / k ** 0.3 for k in (1, 2, 3, 4)))
    off = float(cents[int(np.argmax(score))]) / 100
    off = 0.0 if abs(off) > 0.85 or "trem" in instrument else off * (0.5 if instrument == "piano" else 1)
    HELD[instrument, file] = (x[:n(14)].astype(np.float32), off); CACHE.clear(); return HELD[instrument, file]

def sing(instrument, note, seconds, attack=0.25, release=0.9):
    """One note as long as asked. A bow turns inside a long one."""
    repo, path, labels, up = BOX[instrument]; aim = midi(note) if isinstance(note, str) else note
    label = min(labels.split(), key=lambda v: abs(midi(v) + up - aim)); x, off = tuned(instrument, label, ODD.get(instrument, {}).get(label, label))
    x = pitch(x, 2 ** ((aim - midi(label) - up - off) / 12)); total = n(seconds + release)
    if instrument not in STRUCK:
        slow = lp(np.abs(x), 1.5, 1) + 1e-6; usual = np.median(slow[len(x) // 6:len(x) // 2]); held = np.nonzero(slow > usual * db(-7))[0][-1]
        x = (x * (usual / np.maximum(slow, usual * 0.3)) ** 0.6)[:max(int(held * 0.96), n(1.5))]; over = min(n(0.9), len(x) // 4); ramp = np.sin(np.linspace(0, math.pi / 2, over))
        while len(x) < total:
            more = x[int(min(n(0.5), len(x) * 0.15)):].copy(); more[:over] *= ramp; x = np.concatenate([x[:-over], x[-over:] * ramp[::-1] + more[:over], more[over:]])
        x = x[:total]; return fade(x, attack, release) / (loudest(x, 0.4) and db(loudest(x, 0.4) + 20))
    x = x[:total]; return fade(x, 0.001, min(release, len(x) / RATE * 0.6)) / db(loudest(x, 0.4) + 20)

def prepared(note, seconds=2.2, seed=1):
    """A piano string with a bolt on it."""
    x = sing("piano", note, seconds, release=1.0); f = 440 * 2 ** ((midi(note) - 69) / 12)
    dull = decay(lp(x, 1500), 1.5); bolt = metal(f * 2.76, 0.7, seed, 5, 1.2)
    return mix((0, 0, dull), (0, -11, lp(bolt, 3800) / db(loudest(bolt) + 20)), (0, -16, lp(white(0.03, seed), 900) * np.exp(-t(0.03) / 0.006) / 0.02))

def in_turn(x, slow, fast, second):
    """Lets one of two notes through that change places faster and faster, from `slow` to `fast` times a second."""
    phase = np.cumsum(np.linspace(slow, fast, len(x))) / RATE; return x * (0.5 + 0.5 * np.tanh(4 * np.sin(2 * math.pi * phase + second * math.pi)))

class Piece:
    def __init__(self, bar, bars, hall=4.2, wet=-7, damp=2600, seed=1):
        self.bar, self.seconds = bar, bar * bars; self.hall, self.wet, self.damp, self.go = hall, wet, damp, rng(seed); self.dry = np.zeros((n(self.seconds + 14), 2), np.float32)
    def put(self, at, x, level=0.0, p=0.0):
        """A sound at a bar."""
        y = pan(x, p) * db(level) if x.ndim == 1 else x * db(level); i = n(max(0, at * self.bar + self.go.normal(0, 0.018))); y = y[:len(self.dry) - i]; self.dry[i:i + len(y)] += y
    def line(self, instrument, at, text, level=0.0, attack=0.35, release=1.2, over=0.25, lean=0.0, swell=None, dull=None):
        """Notes one after another: `A3:1.5 _:1 D3+A3:2` in bars. `swell` draws the loudness of the whole line."""
        words = [w.split(":") for w in text.split()]; whole = sum(float(b) for _, b in words); start = at
        for notes, bars in words:
            bars = float(bars)
            if notes != "_":
                for i, note in enumerate(notes.split("+")):
                    x = sing(instrument, note, (bars + over) * self.bar if instrument not in STRUCK else max(bars, 1) * self.bar, attack, release)
                    if dull: x = lp(x, dull)
                    k = np.arange(len(x)) / RATE / self.bar + at - start
                    if swell: x = x * db(np.interp(k / whole, [p[0] for p in swell], [p[1] for p in swell]))
                    self.put(at, x, level + self.go.normal(0, 0.5) - 1.5 * i, SEAT[instrument] + lean + 0.12 * i)
            at += bars
    def end(self, level=-20, hiss=-47, tail=6.0, top=9000, wow=0.0016):
        """Adds the hall, the unsteady tape and its noise, piece by piece to stay small in memory."""
        m, long, some = n(self.seconds), n(self.hall * 1.2), 1 << 18; r = rng(5); out = np.zeros((m, 2), np.float32)
        def through(x, *filters):
            for order, hz, kind in filters:
                sos = signal.butter(order, hz, kind, fs=RATE, output="sos"); state = np.zeros((len(sos), 2))
                for i in range(0, len(x), some): x[i:i + some], state = signal.sosfilt(sos, x[i:i + some], zi=state)
        shared = r.standard_normal(long)
        for side in (0, 1):
            x = self.dry[:, side]; k = np.arange(long) / RATE; ir = lp((0.75 * shared + 0.66 * r.standard_normal(long)) * 10 ** (-3 * k / self.hall), self.damp, 1) * (1 - np.exp(-k / 0.012)); ir = np.concatenate([np.zeros(n(0.012)), ir * db(self.wet) / np.sqrt((ir ** 2).sum())]).astype(np.float32)
            y = x.copy(); size = 1 << 20; F = np.fft.rfft(ir, size); hop = size - len(ir)
            for i in range(0, m, hop): w = np.fft.irfft(np.fft.rfft(x[i:i + hop], size) * F, size); j = min(len(y), i + size); y[i:j] += w[:j - i]
            for i in range(0, m, some):
                j = min(m, i + some); k = np.arange(i, j) / RATE; at = k * RATE + RATE * wow * (np.sin(2 * math.pi * 0.31 * k) + 0.5 * np.sin(2 * math.pi * 0.83 * k + 1)); q = max(0, i - 2000); out[i:j, side] = np.interp(at - q, np.arange(min(len(y), j + 2000) - q), y[q:j + 2000])
            through(out[:, side], (2, 30, "highpass"), (2, top, "lowpass"))
        self.dry = None; out /= db(loudness(out) - level); out *= 1.15; np.tanh(out, out=out); out /= 1.15
        for side in (0, 1):
            noise = r.standard_normal(m, np.float32) * 1.39 * db(hiss); through(noise, (2, 300, "highpass"), (2, 4000, "lowpass")); out[:, side] += noise
        for i, j, a, b in ((0, n(0.4), 0, 1), (m - n(tail), m, 1, 0)): out[i:j] *= np.sin(np.linspace(a, b, j - i, dtype=np.float32) * math.pi / 2)[:, None] ** 2
        return out

def drum(name): return {"big": "Membranophones/Struck Membranophones/Bass Drum 2/bassdrum_hit_mp1.wav", "big-soft": "Membranophones/Struck Membranophones/Bass Drum 2/bassdrum_hit_pp1.wav", "big-hard": "Membranophones/Struck Membranophones/Bass Drum 2/bassdrum_hit_f.wav", "big-roll": "Membranophones/Struck Membranophones/Bass Drum 2/bassdrum_roll_pp.wav",
    "hand": "Membranophones/Struck Membranophones/Frame Drum/HDrumL_Hand_rr1_Sum.wav", "frame": "Membranophones/Struck Membranophones/Frame Drum/HDrumL_Hit_v2_rr1_Sum.wav", "frame-2": "Membranophones/Struck Membranophones/Frame Drum/HDrumL_Hit_v2_rr2_Sum.wav", "muted": "Membranophones/Struck Membranophones/Frame Drum/HDrumL_HitMuted_v2_rr1_Sum.wav",
    "brake": "Idiophones/Struck Idiophones/Brake Drum/BrakeDrum1_YarnM_v2_rr1_Mid.wav", "brake-hard": "Idiophones/Struck Idiophones/Brake Drum/BrakeDrum2_Hammer1_v1_rr1_Mid.wav", "brake-bow": "Idiophones/Struck Idiophones/Brake Drum/BrakeDrum1_Bowed_rr2_Mid.wav", "brake-bow-2": "Idiophones/Struck Idiophones/Brake Drum/BrakeDrum2_Bowed_rr1_Mid.wav",
    "gong": "Idiophones/Struck Idiophones/Gong 1/gong_p.wav", "gong-scrape": "Idiophones/Struck Idiophones/Gong 1/gong_scrape_mf.wav", "cymbal-bow": "Idiophones/Struck Idiophones/Suspended Cymbal 1/susCymb1_bow_13.wav", "timpani-roll": "Membranophones/Struck Membranophones/Timpani 1/Roll/Timpani1_Roll_v3_rr1_Sum.wav"}[name]
def strike(name, r=1.0, hz=None, seconds=None):
    x = lib("VCSL", drum(name)); x = x - x.mean(); e = envelope(x, 0.02); x = x[max(0, int(np.argmax(e > e.max() * db(-30))) - n(0.004)):]
    x = pitch(x, r) if r != 1 else x; x = lp(x, hz) if hz else x; x = fade(x[:n(seconds)] if seconds else x, 0.002, 0.4); return x / db(loudest(x, 0.2) + 20)

MADE = {}
def piece(name):
    def keep(f): MADE[name] = f; return f
    return keep
ARC = ((0, -7), (0.35, 0), (0.7, -1), (1, -8))


# --- the title: four falling notes that do not come home --------------------------------------------------------

@piece("title")
def _():
    p = Piece(5.6, 28, hall=5, wet=-6, seed=1)
    p.line("vibes", 0, "D4:2 A3:1.5 C4:2 A3:1.5 D4:3 Bb3:3 D4:3 C4:3 A3:3 D4:5", -8, attack=0.6, release=3, dull=2600)
    p.line("cello", 2, "A3:1.5 G3:0.75 D3:2.5 _:1.25 A3:1.5 G3:0.75 E3:2.5 _:1.25 C4:1.5 A3:0.75 G3:1 D3:2.5 _:1.25 A3:1 G3:1 D3:1 E3:3.5", 0, swell=((0, -3), (0.5, 0), (0.75, 1), (1, -6)))
    p.line("bass", 5, "D2:7 C2:4 Bb1:4 G1:3 A1:3.5", -6, attack=1.2, release=2.5, swell=ARC)
    for at, notes in ((0, "D2"), (7, "C2"), (13.5, "Bb1 F3"), (17.5, "G1"), (21, "A1 E3"), (25.2, "D2 D3")):
        for i, v in enumerate(notes.split()): p.put(at + 0.12 * i, sing("piano", v, 9, release=4), -3 - 3 * i, -0.15 + 0.3 * i)
    return p.end(tail=8),


# --- Halfway: someone plays a worn piano under the road ---------------------------------------------------------

@piece("halfway")
def _():
    calm, danger = Piece(4.8, 30, hall=2.4, wet=-10, seed=2), Piece(4.8, 30, hall=3, wet=-8, seed=3)
    chords = ["F2 C3 A3 G3", "D2 A2 F3 E3", "Bb1 F2 D3 C3", "C2 G2 F3 E3", "G1 D3 Bb3 A3", "D2 A2 F3 E3", "Bb1 F2 D3 F3", "C2 G2 E3 D3", "F2 C3 A3 G3", "D2 A2 F3 C4", "Bb1 F2 D3 C3", "C2 G2 F3 E3", "F1 C3 A3 G3"]
    for i, c in enumerate(chords):
        for k, (note, at, g) in enumerate(zip(c.split(), (0, 0.5, 1.0, 1.5 if i % 2 else 1.25), (0, -5, -2, -6))):
            if not (i in (4, 10) and k == 3): calm.put(1 + i * 2 + at + 0.02 * k, warm(sing("piano", note, 7.5, release=3) * 1.5, 1.1), g, -0.25 + 0.15 * k)
    calm.line("clarinet", 9, "C5:1.5 A4:0.5 G4:2 F4:1 D4:2.5 _:1.5 F4:1 G4:1 A4:2.5 G4:0.5 E4:2 D4:1 F4:3", -1, attack=0.12, release=0.6, over=0.05, swell=((0, -4), (0.6, 0), (1, -7)))
    calm.line("viola", 17, "A3:2 F3:2 F3:2 E3:2 F3:3.5", -7, attack=1.2, release=2, swell=ARC)
    for i in range(-1, 28):
        danger.put(1.02 + i, strike("big", 0.9, 400, 3), -3, 0); danger.put(1.5 + i, strike("hand", 0.8, 900), -10, 0.3)
        if i % 2: danger.put(1.75 + i, strike("muted", 0.8, 900), -12, -0.3)
    danger.line("bass-hard", 0.1, "F1:4.9 D2:4 Bb1:4 C2:4 G1:4 F1:4 Bb1:4", -2, attack=0.6, swell=((0, -4), (0.6, 0), (1, -4)))
    danger.line("cello-trem", 5, "C3:4 D3:4 E3:4 D3:4 C3:4 D3:3.5", -7, attack=1.5, release=1.5, swell=((0, -5), (0.6, 0), (1, -6)))
    return calm.end(top=6500, hiss=-44), danger.end(top=6000)


# --- the Verge: a fifth held over empty fields, and violins that ask once ----------------------------------------

@piece("verge")
def _():
    calm, danger = Piece(5.4, 28, hall=4.5, wet=-5, seed=4), Piece(5.4, 28, hall=3, wet=-9, seed=5)
    calm.line("viola", 0, "E3:4 E3:4 D3:4 E3:4 C#3:4 D3:3 E3:4", -5, attack=2, release=2, over=0.4, swell=((0, -5), (0.5, 0), (1, -7)))
    calm.line("viola", 1, "B3:6 A3:5 B3:6 A3:4 B3:5", -8, attack=2, release=2, over=0.4, lean=0.4)
    calm.line("violin", 4, "B4:2.5 A4:0.75 F#4:3 _:3 E4:0.75 F#4:0.75 C#5:3 B4:2 _:3.25 A4:1 F#4:1 E4:2.5", -3, attack=0.7, release=1.6, swell=((0, -3), (0.5, 1), (1, -5)))
    for at, v in ((3, "E2"), (10, "E2"), (13.5, "B2"), (18, "D2"), (23, "E2")): calm.put(at, prepared(v, 4, int(at)), -4, 0.35)
    for i in range(27):
        for at, d, r, g in ((0, "frame", 0.75, -1), (0.375, "hand", 0.8, -8), (0.625, "frame-2", 0.75, -4)): danger.put(0.5 + i + at, strike(d, r, 1500), g - (4 if i < 2 else 0), 0.25 if d == "hand" else -0.1)
    danger.line("bass-hard", 0.5, "E1:4 E1:4 D2:4 E1:4 C#2:4 D2:3 E1:4", -1, attack=0.4)
    danger.line("cello-trem", 4.5, "G3:4 F#3:4 G3:4 E3:4 F#3:3 G3:3.5", -6, attack=1, swell=((0, -6), (0.5, 0), (1, -4)))
    return calm.end(), danger.end(top=7000)


# --- Cinder: brass breathing out under the ground ----------------------------------------------------------------

@piece("cinder")
def _():
    calm, danger = Piece(6.6, 23, hall=5.5, wet=-5, damp=1600, seed=6), Piece(6.6, 23, hall=3.6, wet=-8, damp=2000, seed=7)
    for at, low, high in ((0.3, "C2", "G2"), (4, "C2", "Ab2"), (8, "Bb1", "F2"), (12, "Ab1", "Eb2"), (16, "Db2", "Ab2"), (19.3, "C2", "G2")):
        calm.line("tuba", at, f"{low}:2.4", -1, attack=1.6, release=2.6, swell=((0, -6), (0.45, 0), (1, -10)))
        calm.line("trombone", at + 0.5, f"{high}:2.0", -5, attack=1.8, release=2.6, swell=((0, -6), (0.45, 0), (1, -10)), dull=1200)
    for at, name, r in ((2.6, "brake-bow", 0.5), (10.4, "brake-bow-2", 0.5), (17.9, "brake-bow", 0.44)): calm.put(at, fade(lp(strike(name, r), 1800), 0.5, 2), -9, 0.4 if r == 0.5 else -0.4)
    for at in (7.1, 15.2): calm.put(at, strike("gong", 0.7, 900), -8, -0.2)
    for i in range(22):
        danger.put(0.4 + i, strike("big-hard", 0.8, 500, 4), 1 if i % 2 == 0 else -3, 0)
        for at, g, r in ((0, -2, 0.6), (0.25, -7, 0.62), (0.5, -3, 0.55), (0.75 if i % 2 else 0.6875, -5, 0.6), (0.875, -8, 0.64)): danger.put(0.4 + i + at, strike("brake-hard" if at == 0.5 else "brake", r, 2600), g, 0.35 if at in (0.25, 0.75) else -0.3)
    grow = ((0, -16), (0.8, 0), (0.93, 1), (1, -20))
    for i, (low, mid, high) in enumerate((("C2", "G2", "Ab2"), ("C2", "Gb2", "G2"), ("Bb1", "F2", "Gb2"), ("Ab1", "Eb2", "E2"), ("C2", "G2", "Ab2"), ("Db2", "Ab2", "A2"), ("C2", "G2", "Db3"))):
        at = 1.4 + i * 3
        danger.line("tuba", at, f"{low}:2.3", -1, attack=0.6, release=0.35, over=0, swell=grow); danger.line("trombone-hard", at, f"{mid}+{high}:2.3", -4, attack=0.6, release=0.35, over=0, swell=grow, dull=2600)
    return calm.end(top=5000), danger.end(top=6500)


# --- Low Water: a clarinet heard from under the surface -----------------------------------------------------------

@piece("lowwater")
def _():
    calm, danger = Piece(6, 25, hall=5.5, wet=-3, damp=1700, seed=8), Piece(6, 25, hall=4.5, wet=-7, damp=1700, seed=9)
    calm.line("vibes", 0, "Bb3+F4:3 Gb3+F4:3 Ab3+Eb4:3 Gb3+Db4:3 Bb3+F4:3 Gb3+F4:3 Eb4+Bb3:3 F4+Bb3:3.5", -5, attack=0.8, release=3, dull=2200)
    calm.line("clarinet", 4, "F4:2 Db4:1 C4:3 _:2 Bb3:1 C4:1 F4:3 _:2.5 Eb4:1 Db4:1 Bb3:3", -4, attack=0.3, release=1.4, over=0.1, swell=((0, -3), (0.5, 0), (1, -7)), dull=1800)
    calm.line("bass", 6, "Gb1:6 Eb2:5 Bb1:6", -7, attack=2, release=3)
    for i in range(24):
        danger.put(0.2 + i, sing("piano", "Bb0", 5, release=2), -3, 0)
        for k, v in enumerate(("Bb1", "B1", "F2", "Gb2", "B1", "F2")): danger.put(0.2 + i + k / 6, prepared(v, 1.6, k), -9 - (k % 3) * 2 + min(i, 8) * 0.4, -0.45 + 0.18 * k)
        if i % 4 == 3: danger.put(0.2 + i, fade(lp(strike("gong", 0.5), 700), 1.2, 4), -5, 0.3)
    for i, (low, high) in enumerate((("F3", "Gb3"), ("Bb3", "B3"), ("F3", "Gb3"), ("Eb3", "E3"), ("Bb3", "B3"), ("Db4", "D4"), ("F4", "Gb4"))):
        x = sum(in_turn(sing("clarinet", v, 2.2 * 6, 0.6, 1.2), 1.1, 3.4, k) for k, v in enumerate((low, high)))
        danger.put(2 + i * 3.1, swell(lp(x, 2000), (0, 0.15), (0.75, 1), (1, 0)), -5, -0.3 if i % 2 else 0.25)
    return calm.end(top=4500, wow=0.004), danger.end(top=5000, wow=0.003)


# --- Fulfilment 9: a figure of seven that keeps picking orders -----------------------------------------------------

@piece("fulfilment")
def _():
    calm, danger = Piece(4, 36, hall=3.4, wet=-8, seed=10), Piece(4, 36, hall=2.6, wet=-10, seed=11)
    cell = ("D4", "A3", "E4", "D4", "G3", "A3", "C4"); keep = [2, 2, 3, 3, 3, 4, 4, 5, 5, 4, 5, 5, 6, 5, 5, 4, 3, 2, 3, 4, 5, 5, 6, 6, 5, 5, 4, 4, 3, 3, 3, 2, 2, 1]
    order = (0, 4, 2, 5, 1, 6)
    for b, many in enumerate(keep):
        for k in order[:many]:
            calm.put(1 + b + k / 7, prepared(cell[k], 1.4, k), -4 - 2 * (k % 3) - (3 if b < 3 else 0), -0.5 + k / 6)
        for k in range(7):
            if k in (0, 4) or (k in (2, 5) and b % 2): danger.put(1 + b + k / 7, prepared(cell[k].replace("4", "2").replace("3", "2"), 1.2, k), 0 if k == 0 else -4, 0.3 - k / 12)
        danger.put(1 + b + 3 / 7, strike("brake", 0.9, 2500), -13, -0.4)
        if b % 2 == 0: danger.put(1 + b, strike("big", 0.85, 400, 4), -2, 0)
    calm.line("organ", 4, "D3:8 C3:8 Bb2:6 A2:8", -9, attack=2.5, release=3, swell=ARC, dull=1500)
    calm.line("violin", 13, "E5:5 D5:4 _:2 E5:3 C5:5", -14, attack=2.5, release=2.5, dull=3500)
    chords = {0: "D3+A3+D4", 8: "C3+G3+D4", 16: "Bb2+F3+C4", 22: "A2+E3+Bb3", 30: "D3+A3+D4"}
    for b in range(-1, 34):
        now = chords[max(k for k in chords if k <= max(b, 0))].split("+"); far = 0.5 if b < 1 else 0
        for at, g in ((0, 0), (3 / 7, -3), (5 / 7, -5)) if b % 4 != 3 else ((0, 0), (2 / 7, -4), (3 / 7, -2), (5 / 7, -4), (6 / 7, -5)):
            for i, v in enumerate(now): danger.put(1 + b + at, fade(lp(sing("organ", v, 0.24, 0.004, 0.12), 3600), 0.003, 0.08), g - 5 - 8 * far - i, -0.4 + 0.4 * i)
        for k in range(14): danger.put(1 + b + k / 14, lp(decay(strike("muted", 2.6, 6000), 0.05), 6000), -8 - 4 * (k % 2) - (3 if k % 7 else 0), 0.5 if k % 2 else -0.5)
    danger.line("pedal", 0.05, "D2:8.95 C2:8 Bb1:6 A1:8 D2:4", -5, attack=0.4)
    return calm.end(tail=5), danger.end(top=7000, tail=5)


# --- Tether: a hymn for people who are asleep -----------------------------------------------------------------------

@piece("tether")
def _():
    calm, danger = Piece(7, 21, hall=5.5, wet=-5, damp=2000, seed=12), Piece(7, 21, hall=4, wet=-8, damp=1900, seed=13)
    calm.line("organ", 0.3, "A3:1.5 G3:1 F3:1.5 E3:2 F3:1.5 D3:1 E3:2.5 _:0.5 A3:1.5 C4:1 B3:1.5 A3:1 G3:1 E3:3", -3, attack=0.6, release=1.6, over=0.12, dull=2200)
    calm.line("organ", 0.3, "D3+F3:2.5 C3:1.5 B2:2 A2+D3:2.5 C3:2.5 _:0.5 D3+F3:2.5 D3:1.5 E3:1 D3:1 A2+D3:3", -8, attack=0.8, release=1.8, over=0.12, dull=1600)
    calm.line("pedal", 0.3, "D2:2.5 A1:3.5 D2:2.5 C2:2.5 _:0.5 D2:2.5 G1:2.5 A1:4", -5, attack=0.8, release=2)
    calm.line("horn", 7.5, "A3:1 G3:0.5 D3:1.75 _:6 A3:1 G3:0.5 E3:2", -7, attack=0.4, release=1.6, dull=1600)
    for i, at in enumerate((0.3, 1.05, 2.4, 3.3, 4.6, 5.2, 6.5, 7.3, 8.7, 9.3, 10.6, 11.5, 12.7, 13.3, 14.6, 15.5, 16.8, 17.4, 18.6)): danger.put(at, lp(sing("bells", ("A3", "E3", "A3", "F3")[i % 4], 7, release=5), 2600), -5 - 3 * (i % 2), 0.45 - 0.9 * (i % 2))
    for i in range(10): danger.put(0.3 + i * 2, strike("big-hard", 0.62, 260, 6), 0, 0); danger.put(1.18 + i * 2, fade(lp(strike("brake-bow-2" if i % 2 else "brake-bow", 0.42), 1300), 0.8, 2), -8, -0.5 + i * 0.1)
    for i, v in enumerate(("D2", "D2", "C2", "D2", "Bb1", "A1")): at = 1.3 + i * 3.1; danger.line("tuba", at, f"{v}:1.5", 0, attack=0.25, release=0.5, over=0, swell=((0, -4), (0.6, 0), (1, 2)), dull=900); danger.line("horn", at + 1.6, f"{v[:-1]}{int(v[-1]) + 1}:0.8", -7, attack=0.5, release=1.6, over=0, dull=1400)
    danger.line("pedal-loud", 6.3, "D2:4 C2:3 Bb1:3 A1:3.5", -8, attack=1.5, release=2.5, dull=500)
    return calm.end(top=6000), danger.end(top=5500)


# --- the White: one high light that does not move, and a bell for a noon that never comes -----------------------------

@piece("white")
def _():
    calm, danger = Piece(8, 19, hall=6, wet=-3, damp=3600, seed=14), Piece(8, 19, hall=4.5, wet=-7, seed=15)
    calm.line("violin", 0, "E5:5 E5:4 D5:4 E5:5.5", -6, attack=3, release=3, over=0.4, swell=((0, -4), (0.5, 0), (1, -5)), dull=3000)
    calm.line("violin", 1.5, "A4:4 G#4:4 A4:4 B4:4.5", -8, attack=3, release=3, over=0.4, lean=0.8, dull=2800)
    calm.line("viola", 4, "A3:6 F#3:4 A3:4.5", -9, attack=3, release=3, dull=1500)
    for at, v, g in ((1, "E4", 0), (3.6, "E4", -3), (5.2, "B3", -2), (8, "E4", 0), (10.4, "F#4", -3), (12.2, "B3", -2), (14.6, "E4", -1), (16.3, "A3", -4)): calm.put(at, lp(sing("chimes", v, 7, release=4), 2800), g - 2, 0.3)
    for i, (low, high) in enumerate((("E5", "F5"), ("E5", "F5"), ("D5", "Eb5"), ("E5", "F5"), ("E5", "F#5"), ("G5", "Ab5"), ("E5", "F5"))):
        long, at = 2.5 * 8, 0.2 + i * 2.5; k = np.arange(n(long + 1.5)) / RATE; phase = np.cumsum(np.interp(k, [0, long * 0.85, long + 1.5], [1.2, 5.5, 6])) / RATE; throb = 0.25 + 0.75 * (0.5 - 0.5 * np.cos(2 * math.pi * phase)) ** 1.5
        for v, side, g in ((low, -0.5, 0), (high, 0.5, -2)): x = sing("violin", v, long, 2, 1.5); danger.put(at, lp(x * throb[:len(x)], 2800), g - 4, side)
        x = sing("viola", ("A3", "Bb3", "A3", "G#3", "A3", "C4", "A3")[i], long, 2, 1.5); danger.put(at, lp(x * throb[:len(x)] ** 0.5, 2200), -6, 0)
    for b in range(18):
        for k in range(8 if b % 3 == 2 else 4): danger.put(0.2 + b + k / (8 if b % 3 == 2 else 4), lp(sing("chimes", "E4" if k % 2 == 0 else "F4", 2.2, release=1.6), 3200), -9 - 2 * (k % 2) + min(b, 8) * 0.4, 0.4 - 0.2 * (k % 4))
        if b % 2 == 0: danger.put(0.2 + b, fade(lp(sing("piano", "A0", 8, release=5), 300), 0.05, 4), -4, 0)
    return calm.end(), danger.end(top=8500)


# --- Saint Relay: one cello, and a carrier wave that listens ----------------------------------------------------------

@piece("relay")
def _():
    calm, danger = Piece(6, 25, hall=4.5, wet=-6, seed=16), Piece(6, 25, hall=3.2, wet=-9, seed=17)
    calm.line("cello", 2, "E3:2 G3:1 F#3:0.5 B2:2.5 _:1 E3:1 A3:1.5 G3:0.5 F#3:3 _:1 B3:2 A3:0.75 E3:0.75 F#3:0.5 D3:2.5 E3:3", 0, attack=0.45, release=1.4, over=0.12, swell=((0, -3), (0.65, 1), (1, -6)))
    calm.line("bass", 0, "E2:7 D2:5 C2:5 E2:7", -8, attack=2.5, release=3, swell=ARC)
    k = t(150); wave = np.sin(2 * math.pi * np.cumsum(1318.5 * (1 + 0.004 * drift(150, 5, 3, -1, 1))) / RATE) * drift(150, 8, 4, 0, 1) ** 2; calm.put(0, wave * 0.14, -25, -0.4)
    for at, v in ((9.6, "B4"), (18.4, "A4")): calm.line("vibes", at, f"{v}:3", -13, attack=1.5, release=4)
    tone_ = np.sin(2 * math.pi * 1318.5 * t(150)); gate, at = np.zeros(n(150)), 9.0; go = rng(77)
    while at < 138:
        for mark in go.permutation([0.09, 0.09, 0.27, 0.09, 0.27])[:int(go.integers(2, 6))]: gate[n(at):n(at + mark)] = 1; at += mark + 0.09
        at += go.choice([0.27, 0.63, 1.8])
    danger.put(0, tone_ * lp(gate, 60, 1) * drift(150, 9, 6, 0.4, 1) * 0.14, -13, -0.45)
    tune = "E2 E2 F2 E2 E2 D2 E2 G2 E2 E2 F2 E2 C2 D2 E2 E2 E2 F2 G2 F2 E2 E2 D2 E2".split()
    for b, v in enumerate(tune):
        many = 6 if b < 8 else 8 if b < 16 else 12
        for k in range(many):
            if (b, k) == (0, 0) or go.random() < 0.94: danger.put(0.3 + b + k / many, sing("cello", v if k % 4 else v[:-1] + str(int(v[-1]) + (k % 8 == 4)), 0.2, 0.012, 0.16), (-1 if k % (many // 2) == 0 else -5) + (-5 if b < 1 else 0), 0.1 + 0.05 * (k % 3))
    danger.line("cello", 8.3, "B3:3 A3:2 C4:3 B3:3 Bb3:2 B3:3", -5, attack=0.8, lean=-0.6, swell=((0, -5), (0.6, 0), (1, -3)))
    return calm.end(), danger.end(top=6500)


# --- the Glasswood: two chords of glass that lean on each other --------------------------------------------------------

@piece("glasswood")
def _():
    calm, danger = Piece(7, 21, hall=7, wet=-2, damp=3200, seed=18), Piece(7, 21, hall=5, wet=-6, damp=2200, seed=19)
    calm.line("glasses", 0, "D#4+A#4:3 D4+A4:3 D#4+A#4:3 E4+B4:3 D#4+A#4:3 D4+A4:2.5 D#4+A#4:3", -3, attack=2.2, release=3.5, over=0.3, dull=3000)
    calm.line("vibes", 2, "F#4:2 _:1.5 G4:2 _:1.5 A#4:2.5 _:1 G#4:2 _:1 F#4:3.5", -9, attack=0.8, release=4, dull=3000)
    for at, v in ((0.6, "F#1"), (6.2, "B0"), (12.1, "E1"), (17.3, "F#1")): calm.put(at, sing("piano", v, 12, release=6), -5, -0.1)
    for i, notes in enumerate(("D#4 E4 A#4", "D4 D#4 A4", "E4 F4 B4", "D#4 E4 A#4", "F4 F#4 C5", "D4 D#4 A4", "D#4 E4 A#4")):
        at = 0.1 + i * 2.75
        for k, v in enumerate(notes.split()): x = sing("glasses", v, 2.9 * 7, 5, 2.5); danger.put(at + 0.18 * k, swell(lp(vary(x, (0, 1), (1, 0.945 if i % 2 else 1.05)), 4500), (0, 0.1), (0.8, 1), (1, 0)), -2 - k, -0.5 + 0.5 * k)
        danger.put(at + 2.15, fade(lp(strike("cymbal-bow", 0.7), 5000), 0.8, 1.2), -9, 0.5 - i % 2)
        danger.put(at + 2.6, fade(lp(strike("gong-scrape", 0.6), 3000), 0.3, 2), -8, 0.4)
    go = rng(5); at = 0.1
    while at < 19: danger.put(at, strike("big-soft", 0.7, 260), -2, 0); danger.put(at + 0.09, strike("big-soft", 0.65, 260), -6, 0); at += go.uniform(1.1, 2.2)
    for i, at in enumerate((0.3, 0.75, 3.1, 5.4, 6.0, 8.3, 9.9, 10.4, 12.7, 13.6, 14.0, 16.1, 17.3)): danger.put(at, mix((0, 0, decay(lp(strike("frame", 1.7 + 0.1 * (i % 3)), 3000), 0.07)), (0.11, -4, decay(lp(strike("frame-2", 2.0), 3000), 0.05)), (0.17, -7, decay(lp(strike("frame", 2.2), 3000), 0.04))), -7, 0.7 - 0.35 * (i % 5))
    return calm.end(), danger.end(top=8000)


# --- the Choir: a chord that is always one step from its end ------------------------------------------------------------

@piece("choir")
def _():
    calm, danger = Piece(8, 19, hall=6.5, wet=-4, damp=2600, seed=20), Piece(8, 19, hall=5, wet=-7, damp=2200, seed=21)
    calm.line("organ", 0, "D3+A3:4 D3+G3:3 C3+G3:4 D3+A3:4 D3+G3:3.7", -5, attack=2.5, release=3, over=0.3, dull=1800)
    calm.line("organ", 1.5, "E4:3 D4:3 E4:4 C4:3 E4:4", -8, attack=2.5, release=3, over=0.3, dull=2400, lean=0.3)
    calm.line("cello", 6, "A3:1 G3:0.5 D3:1.5 E3:2.5 _:1.5 A3:1 G3:0.5 C4:1.5 B3:2.5", -2, attack=0.6, release=2, swell=((0, -3), (0.7, 0), (1, -6)))
    calm.line("pedal", 4, "G1:3 A1:4 Bb1:4 G1:3.5", -7, attack=2, release=3)
    chords = ("D3 A3 E4", "D3 A3 E4", "D3 A3 F4", "D3 G3 E4", "D3 G3 D4", "C3 G3 D4", "C3 G3 E4", "C3 G3 E4", "C3 A3 E4", "D3 A3 F4", "D3 A3 E4", "D3 A3 G4", "D3 A3 F4", "D3 A3 E4", "D3 G3 E4", "D3 G3 D4", "D3 G3 E4", "D3 A3 E4")
    for b, notes in enumerate(chords):
        for half in (0, 0.5):
            for at, g in ((0, 0), (3 / 16, -2), (6 / 16, -3)):
                for i, v in enumerate(notes.split()): danger.put(0.2 + b + half + at, lp(sing("organ", v, 0.62 if at < 0.3 else 0.4, 0.01, 0.3), 3200), g - 4 - i + min(b, 6) * 0.5, -0.4 + 0.4 * i)
        danger.put(0.2 + b, strike("big-hard", 0.7, 400, 6), -3, 0)
    danger.line("pedal-loud", 0.2, "D2:4 G1:3 A1:4 Bb1:4 G1:3", -5, attack=0.3, release=1.5, dull=900)
    danger.line("trombone-hard", 6.2, "A2:1.5 _:1.5 G2:1.5 _:1 E3:1.5 _:1.5 D3:3", -8, attack=2, release=2.5, dull=1800)
    return calm.end(), danger.end(top=6000)


if __name__ == "__main__":
    wanted = sys.argv[1:]
    if len(wanted) != 1:
        for name in wanted or MADE: subprocess.run([sys.executable, __file__, name], check=True, env=dict(os.environ, MallocLargeCache="0"))
        sys.exit()
    for name, make in MADE.items():
        if name != wanted[0]: continue
        NOW[0] = f"music/{name}" if name == "title" else f"music/{name}_calm"; layers = make()
        for x, file in zip(layers, ["title"] if name == "title" else [f"{name}_calm", f"{name}_danger"]):
            out = write(f"music/{file}", hold(x), 4, 32000, 1.95e6); print(f"{file:20} {len(x) / RATE:.1f} s  {out.stat().st_size / 1e6:.2f} MB", flush=True)
    for names in USED.values(): names += [v.replace("_calm", "_danger") for v in names if v.endswith("_calm")]
    credit("music", wanted)

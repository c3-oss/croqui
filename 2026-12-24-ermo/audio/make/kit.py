"""What the scripts beside this file share: fetching, reading, filters, levels and writing Ogg Vorbis. Needs NumPy, SciPy, FFmpeg and SoX."""
import math, re, subprocess, tempfile, time, urllib.parse, urllib.request, wave, zlib
from pathlib import Path
import numpy as np
from scipy import signal

HERE = Path(__file__).resolve().parent
AUDIO = HERE.parent
KEEP = AUDIO.parent / ".build/sources/sound"
RATE = 44100
CC0 = "[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)"


# --- the catalogue ---------------------------------------------------------------------------------------------

class Entry:
    def __init__(self, line):
        f = line.split()
        self.name, self.takes, self.db, self.reach, self.marks, self.maps = f[0], int(f[1]), float(f[2]), float(f[4]), f[5], f[6]
    def files(self): return [self.name] if self.takes == 0 else [f"{self.name}_{i + 1}" for i in range(self.takes)]
NAMES = {e.name: e for e in (Entry(l) for l in (AUDIO / "names.txt").read_text().splitlines() if l.strip() and l[0] != "#")}


# --- sources ---------------------------------------------------------------------------------------------------

def sources():
    """`sources.tsv`: key, number, member, author, title. Freesound, all CC0."""
    all = {}
    for l in (HERE / "sources.tsv").read_text().splitlines():
        if l.strip() and l[0] != "#":
            key, number, member, who, title = l.split("\t")
            all[key] = dict(number=int(number), member=member, who=who, title=title, page=f"https://freesound.org/people/{urllib.parse.quote(who)}/sounds/{number}/", url=f"https://cdn.freesound.org/previews/{int(number) // 1000}/{number}_{member}-hq.ogg", file=f"{number}.ogg")
    return all

def get(url, file):
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        time.sleep(0.7)
        for again in range(9):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "sound-cutter/1.0"}), timeout=90) as answer: data = answer.read()
                break
            except OSError as e:
                if again == 8 or getattr(e, "code", 0) == 404: raise
                time.sleep(4 * (again + 1))
        file.write_bytes(data)
    return file

SOURCES = None
USED = {}  # source key -> names of the sounds made from it
NOW = [None]

def note(key):
    if NOW[0]: USED.setdefault(key, []).append(NOW[0]) if NOW[0] not in USED.get(key, []) else None

def fetch(key):
    global SOURCES
    SOURCES = SOURCES or sources()
    note(key)
    return get(SOURCES[key]["url"], KEEP / "freesound" / SOURCES[key]["file"])

def old(name, start=0.0, end=None):
    """A cut of the earlier game, kept in `old/` with its credits."""
    note(f"old:{name}")
    return decode(HERE / "old" / f"{name}.ogg")[int(start * RATE):None if end is None else int(end * RATE)]

CACHE = {}
def decode(file, sides=1, start=0, end=None):
    file = str(file)
    if (file, sides) not in CACHE or start or end:
        cut = (["-ss", str(start)] if start else []) + (["-t", str(end - start)] if end else [])
        raw = subprocess.run(["ffmpeg", "-v", "error", *cut, "-i", file, "-af", f"aresample={RATE}:filter_size=64", "-ac", str(sides), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).reshape(-1, sides)
        x = x[:, 0] if sides == 1 else x
        if start or end: return x.astype(np.float64)
        CACHE[file, sides] = x
        while len(CACHE) > 1 and sum(c.nbytes for c in CACHE.values()) > 80e6: CACHE.pop(next(iter(CACHE)))
    return CACHE[file, sides].astype(np.float64)

def src(key, start=0.0, end=None, sides=1):
    """A piece of a source, with soft edges where it is cut."""
    x = decode(fetch(key), sides); whole = len(x)
    x = x[int(start * RATE):None if end is None else int(end * RATE)]
    return fade(x, 0.002 if start else 0, 0.012 if end and int(end * RATE) < whole else 0) if start or end else x

def lib(repo, path, sides=1):
    """A note of VCSL or VSCO 2 CE."""
    key = f"{repo}:{path.rsplit('/', 1)[0]}"
    note(key)
    return decode(get(f"https://raw.githubusercontent.com/sgossner/{repo}/master/" + urllib.parse.quote(path), KEEP / repo / path.replace("/", "~")), sides)


# --- signal ----------------------------------------------------------------------------------------------------

def rng(seed): return np.random.default_rng(seed if isinstance(seed, int) else zlib.crc32(str(seed).encode()))
def n(seconds): return max(1, int(round(seconds * RATE)))
def t(seconds): return np.arange(n(seconds)) / RATE
def db(v): return 10 ** (v / 20)
def _shape(g, x): return g if x.ndim == 1 else g[:, None]

def _butter(x, kind, hz, order):
    hz = np.clip(hz, 8, RATE * 0.48)
    return signal.sosfilt(signal.butter(order, hz, kind, fs=RATE, output="sos"), x, axis=0)
def hp(x, hz, order=2): return _butter(x, "highpass", hz, order)
def lp(x, hz, order=2): return _butter(x, "lowpass", hz, order)
def bp(x, a, b, order=2): return _butter(x, "bandpass", [a, b], order)
def peak(x, hz, gain, q=1.0):
    a, w = 10 ** (gain / 40), 2 * math.pi * hz / RATE
    al = math.sin(w) / 2 / q
    b = [1 + al * a, -2 * math.cos(w), 1 - al * a]; c = [1 + al / a, -2 * math.cos(w), 1 - al / a]
    return signal.lfilter(np.array(b) / c[0], np.array(c) / c[0], x, axis=0)
def shelf(x, hz, gain):
    """High shelf."""
    a, w = 10 ** (gain / 40), 2 * math.pi * hz / RATE
    al, c, r = math.sin(w) / 2 * math.sqrt(2), math.cos(w), 2 * math.sqrt(a)
    b = [a * ((a + 1) + (a - 1) * c + r * al), -2 * a * ((a - 1) + (a + 1) * c), a * ((a + 1) + (a - 1) * c - r * al)]
    d = [(a + 1) - (a - 1) * c + r * al, 2 * ((a - 1) - (a + 1) * c), (a + 1) - (a - 1) * c - r * al]
    return signal.lfilter(np.array(b) / d[0], np.array(d) / d[0], x, axis=0)

def pitch(x, ratio):
    """Faster and higher, or slower and lower, like a tape."""
    if ratio == 1: return x
    m = max(1, int(len(x) / ratio))
    at = np.arange(m) * ratio
    if ratio > 1: x = signal.sosfiltfilt(signal.butter(6, min(0.95, 0.92 / ratio), output="sos"), x, axis=0)
    i = np.minimum(at.astype(int), len(x) - 1); f = _shape(at - i, x)
    g = lambda k: x[np.clip(i + k, 0, len(x) - 1)]
    a, b, c, d = g(-1), g(0), g(1), g(2)
    e, h = (c - a) / 2, (d - b) / 2
    return ((2 * (b - c) + e + h) * f + 3 * (c - b) - 2 * e - h) * f * f + e * f + b

def vary(x, *points):
    """Changes its speed along the way: (part of the time, ratio)."""
    m = 0; k = np.interp(np.linspace(0, 1, len(x)), [p[0] for p in points], [p[1] for p in points])
    clock = np.concatenate([[0], np.cumsum(1 / k)]); m = int(clock[-1])
    return np.interp(np.interp(np.arange(m), clock[:-1], np.arange(len(x))), np.arange(len(x)), x)

def stretch(x, by, size=4096, seed=1):
    """Longer without changing its pitch. The phases are loose, so it is for textures and tails."""
    r, hop = rng(seed), size // 4
    w = np.hanning(size)
    sides = x.ndim
    x2 = x[:, None] if sides == 1 else x
    x2 = np.pad(x2, ((size, size), (0, 0)))
    m = int(len(x) * by)
    out = np.zeros((m + 2 * size, x2.shape[1]))
    for at in range(0, m + size, hop):
        k = int(at / by)
        if k + size > len(x2): break
        f = np.fft.rfft(x2[k:k + size] * w[:, None], axis=0)
        f = np.abs(f) * np.exp(1j * r.uniform(0, 2 * math.pi, (f.shape[0], 1)))
        out[at:at + size] += np.fft.irfft(f, size, axis=0) * w[:, None]
    out = out[int(size * min(by, 1)) : int(size * min(by, 1)) + m] / 1.5
    return out[:, 0] if sides == 1 else out

def fade(x, a=0.002, b=0.05):
    x = x.copy(); i, j = min(n(a), len(x)), min(n(b), len(x))
    x[:i] = x[:i] * _shape(np.sin(np.linspace(0, math.pi / 2, i)) ** 2, x[:i])
    x[len(x) - j:] = x[len(x) - j:] * _shape(np.cos(np.linspace(0, math.pi / 2, j)) ** 2, x[len(x) - j:])
    return x
def decay(x, seconds, hold=0.0):
    """Falls by 60 dB in `seconds`."""
    k = np.maximum(0, np.arange(len(x)) / RATE - hold)
    return x * _shape(10 ** (-3 * k / seconds), x)
def curve(seconds, *points):
    """A line through (part of the time, value)."""
    return np.interp(np.linspace(0, 1, n(seconds)), [p[0] for p in points], [p[1] for p in points])
def swell(x, *points):
    """Its loudness follows a line through (part of the time, value)."""
    return x * _shape(np.interp(np.linspace(0, 1, len(x)), [p[0] for p in points], [p[1] for p in points]), x)
def mix(*parts, length=None):
    """Parts are (seconds, dB, sound) or sounds."""
    parts = [(0, 0, p) if isinstance(p, np.ndarray) else p for p in parts]
    sides = max(p[2].ndim for p in parts)
    m = n(length) if length else max(n(a) + len(x) for a, _, x in parts)
    out = np.zeros(m if sides == 1 else (m, 2))
    for a, g, x in parts:
        if sides == 2 and x.ndim == 1: x = np.stack([x, x], 1)
        i = int(a * RATE); x = x[:max(0, m - i)]
        out[i:i + len(x)] += x * db(g)
    return out
def pan(x, p):
    """Mono to a place from -1 to 1."""
    a = (p + 1) * math.pi / 4
    return np.stack([x * math.cos(a), x * math.sin(a)], 1) * math.sqrt(2)
def warm(x, drive=1.0): return np.tanh(x * drive) / math.tanh(drive)
def unit(x, level=-14): return x * db(level - loudest(x))

def white(seconds, seed=1, sides=1): return rng(seed).standard_normal(n(seconds) if sides == 1 else (n(seconds), sides)) * 0.25
def pink(seconds, seed=1, sides=1):
    x = white(seconds, seed, sides)
    f = np.fft.rfft(x, axis=0); k = np.maximum(np.fft.rfftfreq(len(x), 1 / RATE), 20)
    return np.fft.irfft(f * _shape((k / 1000) ** -0.5, f), len(x), axis=0)
def brown(seconds, seed=1, sides=1):
    x = white(seconds, seed, sides)
    f = np.fft.rfft(x, axis=0); k = np.maximum(np.fft.rfftfreq(len(x), 1 / RATE), 25)
    return np.fft.irfft(f * _shape((k / 300) ** -1.0, f), len(x), axis=0) 
def drift(seconds, every, seed=1, low=0.0, high=1.0):
    """Wanders between two values, a new aim each `every` seconds. It ends where it began."""
    r = rng(seed); k = max(3, int(seconds / every)); p = r.uniform(low, high, k); p = np.append(p, p[0])
    at = np.linspace(0, k, n(seconds)); i = np.minimum(at.astype(int), k - 1); f = at - i; f = f * f * (3 - 2 * f)
    return p[i] * (1 - f) + p[i + 1] * f
def tone(hz, seconds, phase=0.0):
    """A sine. `hz` may move."""
    return np.sin(2 * math.pi * np.cumsum(np.broadcast_to(np.asarray(hz, float), n(seconds))) / RATE + phase)
def modes(seconds, partials, seed=1):
    """Struck metal or glass: (hertz, dB, seconds to fall 60 dB)."""
    r = rng(seed)
    return sum(tone(f, seconds, r.uniform(0, 6)) * db(g) * 10 ** (-3 * t(seconds) / d) for f, g, d in partials)

def room(x, seconds=1.2, wet=-12, damp=4000, early=0.0, seed=5, size=None):
    """Adds the echo of a place, wide."""
    m = n(seconds * 1.2); r = rng(seed)
    ir = r.standard_normal((m, 2)) * (10 ** (-3 * np.arange(m) / RATE / seconds))[:, None]
    hi = lp(ir, damp, 1); ir = hi * (1 - np.exp(-np.arange(m) / RATE / 0.012))[:, None]
    ir = np.concatenate([np.zeros((n(0.004 + early), 2)), ir]); ir /= np.sqrt((ir ** 2).sum(axis=0))
    y = x if x.ndim == 2 else np.stack([x, x], 1)
    w = signal.fftconvolve(np.pad(y, ((0, len(ir)), (0, 0))), ir, axes=0)[:len(y) + len(ir)]
    return np.pad(y, ((0, len(ir)), (0, 0))) + w * db(wet)

def loop(x, blend=0.6):
    """Leaves room for the mixer, which runs the end of a loop into its start."""
    return x


# --- takes -----------------------------------------------------------------------------------------------------

def envelope(x, window=0.008):
    m = n(window); p = x if x.ndim == 1 else np.sqrt((x ** 2).mean(axis=1))
    return np.sqrt(np.convolve(p ** 2, np.ones(m) / m, "same") + 1e-12)

def events(x, gap=0.2, rise=9.0, longest=0.6, floor=-24):
    """Where separate sounds begin and end: (start, end, dB, how much it stands out)."""
    step = n(0.004); e = 20 * np.log10(envelope(x, 0.018))[::step]
    tops, info = signal.find_peaks(np.pad(e, 1, constant_values=e.min() - 40), prominence=rise, distance=max(1, int(gap / 0.004)), height=e.max() + floor)
    found = []; tops = tops - 1
    for k, p in enumerate(tops):
        back = tops[k - 1] if k else 0; ahead = tops[k + 1] if k + 1 < len(tops) else len(e)
        s = p; under = e[p] - 28
        while s > back + 1 and p - s < 40 and e[s] > under and e[max(back, s - 6):s].min(initial=99) < e[s]: s -= 1
        j = p + 1
        while j < min(ahead, len(e)) and j - s < longest / 0.004 and e[j] > e[p] - 36: j += 1
        if j >= ahead: j = p + int(np.argmin(e[p:ahead]))
        found.append([s * 0.004, max(j, s + 5) * 0.004, e[p], float(info["prominences"][k])])
    return found

def takes(x, count, longest=0.5, shortest=0.08, gap=0.2, rise=9.0, above=0):
    """The `count` cleanest separate sounds of a recording, in the order they come."""
    all = [e for e in events(hp(x, above) if above else x, gap, rise, longest) if e[1] - e[0] >= shortest]
    if len(all) < count: raise SystemExit(f"{NOW[0]}: {len(all)} sounds found and {count} wanted")
    mid = np.median([e[2] for e in all])
    best = sorted(all, key=lambda e: -(e[3] - 0.9 * abs(e[2] - mid - 2)))[:count]
    return [x[max(0, int((a - 0.004) * RATE)):int(b * RATE)] for a, b, *_ in sorted(best)]


# --- levels and files ------------------------------------------------------------------------------------------

def loudest(x, window=0.05):
    p = x ** 2 if x.ndim == 1 else (x ** 2).mean(axis=1); m = min(len(p), n(window))
    c = np.cumsum(np.concatenate([[0], p])); return 10 * math.log10(((c[m:] - c[:-m]) / m).max() + 1e-12)
def loudness(x):
    y = x[:, None] if x.ndim == 1 else x
    if len(y) < RATE: y = np.tile(y, (int(RATE / len(y)) + 1, 1))
    said = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(RATE), "-ac", str(y.shape[1]), "-i", "-", "-af", "ebur128=peak=true", "-f", "null", "-"], input=memoryview(np.ascontiguousarray(y, np.float32)).cast("B"), capture_output=True).stderr.decode()
    return float(said.rsplit("I:", 1)[1].split("LUFS")[0])
def hold(x, top=0.8, knee=0.5):
    """Bends what passes the knee so that nothing passes `top`."""
    x = x.copy(); loud = np.abs(x) > knee; v = x[loud]; x[loud] = np.sign(v) * (knee + (top - knee) * np.tanh((np.abs(v) - knee) / (top - knee))); return x
def trim(x, under=-38):
    a = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1); on = np.nonzero(a > a.max() * db(under))[0]
    return x[max(0, on[0] - n(0.003)):on[-1] + n(0.03)]

def write(name, x, quality=3, rate=RATE, most=None):
    """Encodes a sound. `most` is the size in bytes that it may have."""
    file = AUDIO / f"{name}.ogg"; file.parent.mkdir(parents=True, exist_ok=True)
    y = x[:, None] if x.ndim == 1 else x
    assert np.isfinite(y).all(), name
    with tempfile.TemporaryDirectory() as folder:
        middle = Path(folder) / "x.wav"
        with wave.open(str(middle), "wb") as w:
            w.setnchannels(y.shape[1]); w.setsampwidth(2); w.setframerate(RATE)
            go = rng(1)
            for i in range(0, len(y), 1 << 18):
                p = y[i:i + (1 << 18)]; w.writeframes((np.clip(p + (go.random(p.shape) - go.random(p.shape)) / 32768, -1, 1) * 32767).astype("<i2").tobytes())
        while True:
            subprocess.run(["sox", middle, "-C", str(quality), "-r", str(rate), file], check=True)
            if not most or file.stat().st_size <= most: break
            quality -= 0.5
    return file

def tame(x, share=-17, hz=6000):
    """Bends the top down until little of the sound sits above 8 kHz."""
    for _ in range(8):
        m = x if x.ndim == 1 else x.mean(axis=1); p = np.abs(np.fft.rfft(m)) ** 2; f = np.fft.rfftfreq(len(m), 1 / RATE)
        if 10 * math.log10(p[f > 8000].sum() / (p.sum() + 1e-20) + 1e-12) < share: break
        x = shelf(x, hz, -3)
    return x

def hit(name, x, level=-14, out=0.3, top=11000, low=45, quality=3, rate=RATE, early=None):
    """A short sound: trimmed, its loudest twentieth of a second at `level`, soft at the end.
    `early` is the most that may come before the loudest point."""
    x = trim(x - x.mean(axis=0)); x = hp(x, low)
    if early: x = fade(x[max(0, int(np.argmax(envelope(x, 0.02))) - n(early)):], 0.01, 0)
    if top: x = tame(lp(x, top, 2))
    x = fade(x, 0.0015, len(x) / RATE * out)
    return write(name, hold(x * db(level - loudest(x))), quality, rate)

def joined(x):
    """Cuts up to a tenth of a second off the end, so that a tone meets its own start in step. The mixer blends 0.6 s."""
    m = x if x.ndim == 1 else x.mean(1); b, room = n(0.6), n(0.1)
    if len(m) < 4 * b: return x
    ramp = np.sin(np.linspace(0, math.pi, b)); end = m[-(b + room):]; fit = signal.correlate(end, m[:b] * ramp, "valid", "fft"); power = np.sqrt(np.maximum(signal.correlate(end ** 2, ramp, "valid", "fft"), 1e-9))
    cut = room - int(np.argmax(fit / power)); return x[:len(x) - cut] if cut else x

def bed(name, x, level=-20, quality=3, rate=RATE, top=None, low=35):
    """A loop: levelled by its loudness."""
    x = joined(hp(x - x.mean(axis=0), low))
    x = tame(lp(x, top, 2) if top else x, -15)
    return write(name, hold(x * db(level - loudness(x))), quality, rate)


# --- credits ---------------------------------------------------------------------------------------------------

def credit(part, wanted=()):
    """Keeps which source went into which sound, for `credits.py`."""
    import json
    file = HERE / "used.json"; all = json.loads(file.read_text()) if file.exists() else {}
    before = all.get(part, {}) if wanted else {}
    made = {n for names in USED.values() for n in names}
    keep = {k: [n for n in v if n not in made] for k, v in before.items()}
    for k, v in USED.items(): keep[k] = sorted(set(keep.get(k, []) + v))
    all[part] = {k: v for k, v in sorted(keep.items()) if v}
    file.write_text(json.dumps(all, indent=1, sort_keys=True) + "\n")

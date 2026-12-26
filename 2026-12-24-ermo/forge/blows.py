"""Which drawn frames each blow of a machine shows, and when it lands: `python3 forge/blows.py raker` writes it into the finished sheets.

The client looks for the name of a skill without its first word. A single word is another name for a whole animation. Otherwise frames
in order, after the name of the animation that holds them, with `|` where the blow lands. Nothing after it means: only a wind-up."""
import json, os, sys
from pathlib import Path

BLOWS = {
    "courier": {"drop": "attack"},
    "raker": {"swipe": "attack", "scrap": "special", "leap": "charge 0 0 1 1 | 2 2 2 3 4 4"},
    "tracker": {"line": "attack 0 1 2 2 | 3 4 3 4 3 4 5 6", "glint": "attack 1 2 2 | 3 4 5 6"},
    "compactor": {"grab": "attack", "squeeze": "attack 0 1 1 2 2 | 3 4 5 4 5 6"},
    "lamprey": {"bore": "attack", "latch": "attack 0 1 2 3 | 4 4 5 5 6 7 8"},
    "van": {"charge": "back 0 0 1 2 1 2 1 2 |", "reverse": "reverse 0 back 0 reverse 0 back 0 reverse 0 back 0 |", "parcels": "special 0 0 0 1 1 | 2 2 2 2 1 0", "door": "special 0 1 1 | 2 2 2 1 0", "attack": "special",
            "staff": "shake 0 idle 0 shake 0 idle 1 shake 0 idle 0 | shake 0 idle 1 shake 0 idle 0", "exhaust": "shake 0 idle 0 shake 0 idle 1 shake 0 idle 0 | shake 0 idle 1 shake 0 idle 0"},
    "foreman": {"claw": "attack 0 0 1 1 1 | 2 2 3 3 4", "throw": "special 0 0 0 | 1 1 seam 2", "seam": "seam 0 0 0 | 1 2 2", "magnet": "seam 2 2 magnet 0 1 0 1 | 1 0 1 0 1 2", "hands": "seam 2 2 magnet 0 0 1 0 | 1 1 seam 2"},
    "pumpsix": {"stomp": "attack 0 0 1 1 2 2 2 | 3 3 4 5", "jet": "jet 0 0 1 1 1 | 2 3 2 3 2 3 2 3 2 3 2 3 4", "flood": "low 0 0 1 2 1 2 | 1 2 1 0", "lampreys": "low 0 0 1 2 1 2 | 1 2 1 0", "special": "low 0 0 1 2 1 2 | 1 2 1 0",
                "drain": "low 0 0 1 2 1 2 | 1 2 1 2 attack 1 1 2 2 2 3", "pressure": "low 0 0 1 2 1 2 | burst 0 0 0 0 low 2 0"},
}


def moment(n):
    """When an `attack` of n frames lands, as a share of them, a hair late so that its frame is there."""
    return round(int(0.45 * n) / n + 0.002, 4)


def arrange(name, folder):
    """Writes the blows of one machine into its sheets. The drawn frames stay first, so that it can run again."""
    paths = [p for p in (Path(folder) / f"{name}{part}.json" for part in ("", "_b", "_c")) if p.exists()]; metas = {p: json.loads(p.read_text()) for p in paths}
    for m in metas.values():
        m["frames"] = m["frames"][:m.setdefault("drawn", len(m["frames"]))]; m["anims"] = {k: dict(a) for k, a in m.setdefault("plain", m["anims"]).items()}
        for a in m["anims"].values():
            if a.get("hit") == 0.45: a["hit"] = moment(a["n"])
    made = []
    for blow, how in BLOWS.get(name, {}).items():
        words = how.split(); m = next((m for m in metas.values() if words[0] in m["plain"]), None)
        if not m: print(f"{name}: no {words[0]} for {blow}"); continue
        last = old = m["plain"][words[0]]; play, lands = [], 0
        if len(words) == 1: made.append((m, blow, dict(m["anims"][words[0]]))); continue
        for w in words:
            if w == "|": lands = len(play)
            elif w.isdigit(): assert int(w) < last["n"], (blow, w); play.append((last["first"], last["n"], int(w)))
            else: last = m["plain"][w]
        n = len(play); first = len(m["frames"]); m["frames"] += [m["frames"][a + d * k + i] for d in range(old["dirs"]) for a, k, i in play]
        made.append((m, blow, {"first": first, "n": n, "dirs": old["dirs"], "fps": old["fps"], "loop": False, "hit": 1.0 if lands == n else round(lands / n + 0.002, 4)}))
    for m, blow, anim in made: m["anims"][blow] = anim
    for p, m in metas.items(): new = p.with_suffix(f".{os.getpid()}"); new.write_text(json.dumps(m, separators=(",", ":"))); os.replace(new, p)
    print(f"BLOWS {name}: {' '.join(b for _, b, _ in made)}")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    for name in [w for w in sys.argv[1:] if "=" not in w] or BLOWS: arrange(name, root / next((w[5:] for w in sys.argv if w.startswith("into=")), "art/beasts"))

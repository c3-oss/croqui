#!/usr/bin/env python3
"""Writes `design/credits/sound.md` from what the makers used: `python3 audio/make/credits.py`."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
used = {}
for part in json.loads((HERE / "used.json").read_text()).values():
    for key, names in part.items(): used.setdefault(key, set()).update(names)
rows = {}
for line in (HERE / "sources.tsv").read_text().splitlines():
    if line and line[0] != "#": key, number, _, who, title = (line.split("\t") + [""] * 5)[:5]; rows[key] = (f"[{title or 'Sound ' + number}](https://freesound.org/people/{who}/sounds/{number}/)", who, "CC0 1.0")
for line in (HERE / "old/credits.tsv").read_text().splitlines():
    if line: name, title, who, terms = line.split("\t"); rows[f"old:{name}"] = (title, who, terms)
LIBRARIES = {"VCSL": "Versilian Community Sample Library", "VSCO-2-CE": "VSCO 2 Community Edition"}

def what(names):
    """`step/snow, hit/glass and 3 more` without the numbers of the takes."""
    names = sorted(names); return ", ".join(f"`{n}`" for n in names[:4]) + (f" and {len(names) - 4} more" if len(names) > 4 else "")

merged, unknown = {}, []
def add(title, who, terms, names): merged.setdefault((title.replace("|", "/"), who, terms), set()).update(names)
for key, names in used.items():
    library, _, place = key.partition(":")
    if library in LIBRARIES: add(f"[{LIBRARIES[library]}: {place}](https://github.com/sgossner/{library}/tree/master/{place.replace(' ', '%20').replace(',', '%2C')})", "Versilian Studios and contributors", "CC0 1.0", names)
    elif key in rows: add(*rows[key], names)
    else: unknown.append(key)
if unknown: raise SystemExit(f"no credit for {unknown}")
out = sorted((min(names), f"| {what(names)} | {title} | {who} | {terms} |") for (title, who, terms), names in merged.items())
text = "# Sound\n\nThe files of `audio/` are cuts and layers of these recordings, filtered, slowed and mixed by the scripts in\n`audio/make/`, with tones and noise from the same scripts. The music is written in `audio/make/music.py` and\nplayed from single recorded notes.\n\n| what | title with link | author | terms |\n| --- | --- | --- | --- |\n"
heard = [l.split()[0] for l in (HERE.parent / "names.txt").read_text().splitlines() if l.strip() and l[0] != "#"]
bare = [n for n in heard if not any(n in names for names in used.values())]
if bare: out.append(("~", "\nMade of tones and noise alone, without a recording: " + ", ".join(f"`{n}`" for n in bare) + "."))
(HERE.parent.parent / "design/credits/sound.md").write_text(text + "\n".join(r for _, r in out) + "\n")
print(len(out), "sources; not used:", *sorted(k for k in rows if k not in used))

#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["fonttools"]
# ///
"""Cuts the fonts of the interface out of the families of Google Fonts: `art/fonts/build.py`."""
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent.parent / ".build/sources/ui"
SOURCE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
LATIN = [*range(0x20, 0x7F), *range(0xA0, 0x180), *range(0x2010, 0x2028), 0x2030, 0x2039, 0x203A, 0x20AC, 0x2122, *range(0x2190, 0x2194), 0x2212, 0x25B2, 0x25BC]


def get(path):
    out = CACHE / path.replace("/", "-").replace("%5Bopsz,wght%5D", "")
    if not out.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        out.write_bytes(urllib.request.urlopen(urllib.request.Request(SOURCE + path, headers={"User-Agent": "asset-fetcher/1.0"})).read())
    return out


def cut(font, name, chars=LATIN, features=("kern", "ccmp", "locl", "mark", "case")):
    options = subset.Options(layout_features=list(features), hinting=False, name_IDs=[0, 1, 2, 3, 4, 5, 6, 13, 14], notdef_outline=True)
    s = subset.Subsetter(options); s.populate(unicodes=chars); s.subset(font)
    font.save(HERE / name); print(name, (HERE / name).stat().st_size)


def even(font):
    """Figures of one width become the usual ones."""
    table, swap = font["GSUB"].table, {}
    for r in table.FeatureList.FeatureRecord:
        if r.FeatureTag == "tnum":
            for i in r.Feature.LookupListIndex:
                for s in table.LookupList.Lookup[i].SubTable: swap |= getattr(s, "ExtSubTable", s).mapping
    for t in font["cmap"].tables:
        for c, g in t.cmap.items(): t.cmap[c] = swap.get(g, g)
    return font


barlow = lambda w: TTFont(get(f"barlowcondensed/BarlowCondensed-{w}.ttf"))
cut(barlow("Medium"), "text.ttf")
cut(barlow("SemiBold"), "strong.ttf")
cut(barlow("Italic"), "note.ttf")
cut(even(barlow("SemiBold")), "figures.ttf", chars=[*range(0x20, 0x7F), 0xD7, 0xB7, 0x2013, 0x2212])
stencil = get("bigshouldersstencil/BigShouldersStencil%5Bopsz,wght%5D.ttf")
cut(instantiateVariableFont(TTFont(stencil), {"wght": 850, "opsz": 60}), "title.ttf")
cut(instantiateVariableFont(TTFont(stencil), {"wght": 800, "opsz": 16}), "label.ttf")
# What notes are written with: a hand, a brush, a typewriter, a terminal and the printer of a receipt.
for name, path in {
    "hand": "nothingyoucoulddo/NothingYouCouldDo", "brush": "sedgwickavedisplay/SedgwickAveDisplay-Regular", "typed": "courierprime/CourierPrime-Regular",
    "terminal": "vt323/VT323-Regular", "receipt": "sharetechmono/ShareTechMono-Regular",
}.items():
    font = TTFont(get(path + ".ttf"))
    # "Share" is a reserved name: what is cut from it may not carry it.
    if name == "receipt":
        for n in font["name"].names:
            if n.nameID in (1, 3, 4, 6): n.string = "ErmoReceipt"
    cut(font, name + ".ttf")
    folder, stem = path.split("/")
    (HERE / f"OFL-{stem.removesuffix('-Regular')}.txt").write_bytes(get(folder + "/OFL.txt").read_bytes())
(HERE / "OFL-BarlowCondensed.txt").write_bytes(get("barlowcondensed/OFL.txt").read_bytes())
(HERE / "OFL-BigShouldersStencil.txt").write_bytes(get("bigshouldersstencil/OFL.txt").read_bytes())

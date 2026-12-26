#!/usr/bin/env python3
"""Put the people of a test database where a trial begins. Run it from the folder of the work, with the server stopped.

cast.py .build/try.sqlite                                              who is there
cast.py .build/try.sqlite Sorrel level=14 at=lowwater,104,118          gear, points and skills follow the level
cast.py .build/try.sqlite Tansy class=medic like=Sorrel level=9        somebody new in the same account
cast.py .build/try.sqlite Sorrel cells=400 give=bandage:10,scrap_iron:40 done=p1_lift,p2_lawns step=a1_minutes:1
cast.py .build/try.sqlite hour=22                                      the clock of the world

More words: body=0|1, gear=no and skills=no keep what there is, flag=name:3, trade=foundry:900 (experience), played=54000 (seconds).
"""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

ROOT = Path.cwd()
WORN = ["weapon", "offhand", "head", "body", "hands", "feet", "pack", "device", None, "tool"]


def read(part, key):
    found = [x for f in sorted((ROOT / "content").glob(part)) for x in json.loads(f.read_text()).get(key, [])]
    return {x["id"]: x for x in found}


def thing(item, count=1):
    return {"item": item, "count": count, "quality": "plain", "extra": [], "words": [None, None], "maker": None, "wear": 0}


def dress(c, items, kind):
    """The best plain piece of the level for each place, first what is made for the class."""
    def fits(i):
        weapon = i["kind"] != "weapon" or i["weapon"]["kind"] in kind["weapons"]
        return weapon and i.get("level", 1) <= c["level"] and c["class"] in (i.get("classes") or [c["class"]])
    best = lambda want: max((i for i in items.values() if i["kind"] == want and fits(i)),
                            key=lambda i: (c["class"] in i.get("classes", []), i.get("level", 1), i["value"]), default=None)
    chosen = [want and best(want) for want in WORN]
    if chosen[0] and chosen[0]["weapon"].get("two_hands"):
        chosen[1] = None
    c["worn"] = [i and thing(i["id"]) for i in chosen]


def teach(c, kind, skills):
    """Spends all points: one rank of everything the level opens, then deeper from the first skill on."""
    top = sorted(range(4), key=lambda i: -kind["attributes"][i])[:2]
    c["attributes"] = [a + (2 * (c["level"] - 1) if i in top else 0) for i, a in enumerate(kind["attributes"])]
    mine = sorted((s for s in skills.values() if s.get("class") == c["class"] and s["id"] != kind["strike"]
                   and s.get("level", 0) <= c["level"]), key=lambda s: s.get("level", 0))
    ranks, left = {}, c["level"]
    for rank in range(1, 6):
        for s in mine:
            if left and rank <= s.get("ranks", 1) and (s.get("needs") is None or s["needs"] in ranks):
                ranks[s["id"]], left = rank, left - 1
    bar = [s["id"] for s in mine if s["id"] in ranks and s.get("acts")]
    c.update(skills=list(map(list, ranks.items())), points=0, skill_points=left, bar=(bar + [None] * 8)[:8])


def change(c, words):
    items, classes = read("items/*.json", "items"), read("classes.json", "classes")
    quests, skills = read("quests/*.json", "quests"), read("skills/*.json", "skills")
    parts = lambda name: [p.split(":") for p in words.get(name, "").split(",") if p]
    known = lambda name, all, what: name if name in all else sys.exit(f"no {what} called {name}")
    if "class" in words:
        c["class"] = known(words["class"], classes, "class")
    if "body" in words:
        c["body"] = int(words["body"])
    if "level" in words:
        c["level"], c["xp"] = int(words["level"]), 0
    if {"level", "class"} & set(words):
        if words.get("gear") != "no":
            dress(c, items, classes[c["class"]])
        if words.get("skills") != "no":
            teach(c, classes[c["class"]], skills)
    if "at" in words:
        name, *at = words["at"].split(",")
        file = ROOT / f"maps/out/{name}.json"
        c["map"] = name if file.exists() else sys.exit(f"no map called {name}")
        c["at"] = [float(v) for v in at] or json.loads(file.read_text())["start"][:2]
        c["seen"] = [*c.get("seen", []), *([] if name in c.get("seen", []) else [name])]
    for name in ("cells", "played"):
        if name in words:
            c[name] = int(words[name])
    for item, count in parts("give"):
        left = int(count)
        stack = items[known(item, items, "item")]["stack"]
        while left > 0:
            if None not in c["bag"]:
                sys.exit("the bag is full")
            c["bag"][c["bag"].index(None)] = thing(item, min(left, stack))
            left -= stack
    for [quest] in parts("done"):
        c["quests"][known(quest, quests, "quest")] = {"Done": {"at": 1}}
    for quest, step in parts("step"):
        c["quests"][known(quest, quests, "quest")] = {"On": {"step": int(step), "count": 0}}
    for name, value in parts("flag"):
        c["flags"][name] = int(value)
    for name, value in parts("trade"):
        c["trades"][name] = int(value)
    c["life"] = c["charge"] = 9999.0


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    if not (ROOT / "content/classes.json").exists():
        sys.exit("run this from the folder of the work")
    path = Path(sys.argv[1])
    if not path.exists():
        sys.exit(f"{path} is not there: start a server on it once and make an account")
    words = dict(w.split("=", 1) for w in sys.argv[2:] if "=" in w)
    names = [w for w in sys.argv[2:] if "=" not in w]
    if words:
        users = subprocess.run(["lsof", "-t", str(path)], capture_output=True, text=True).stdout.split()
        if users:
            sys.exit(f"process {users[0]} holds {path}: stop the server first, or it writes over this")
    db = sqlite3.connect(path)
    people = {low: (row, json.loads(data)) for row, low, data in db.execute("select id, low, data from characters")}
    if "hour" in words:
        world = json.loads(db.execute("select data from world").fetchone()[0])
        world["clock"] = (float(words.pop("hour")) - 6) % 24 / 24 * 1440.0
        db.execute("update world set data = ?", (json.dumps(world),))
    for name in names if words else []:
        low = name.lower()
        if low in people:
            row, c = people[low]
        elif words.get("like", "").lower() in people:
            source, c = people[words["like"].lower()]
            c = {**json.loads(json.dumps(c)), "name": name, "quests": {}, "flags": {}, "follows": None}
            account = db.execute("select account from characters where id = ?", (source,)).fetchone()[0]
            row = db.execute("insert into characters(account, low, data) values (?, ?, '')", (account, low)).lastrowid
            db.execute("insert or ignore into names(low, account) values (?, ?)", (low, account))
        else:
            sys.exit(f"nobody called {name} in {path}. like=NAME copies somebody who is")
        change(c, words)
        db.execute("update characters set data = ? where id = ?", (json.dumps(c, separators=(",", ":")), row))
        people[low] = (row, c)
    db.commit()
    for low, (_, c) in people.items():
        if not names or low in map(str.lower, names):
            print(f"{c['name']}: {c['class']} {c['level']}, {c['map']} {c['at'][0]:.0f} {c['at'][1]:.0f}, {c['cells']} cells, "
                  f"wears {' '.join(w['item'] for w in c['worn'] if w)}, knows {' '.join(f'{s}:{r}' for s, r in c['skills']) or 'nothing'}")


if __name__ == "__main__":
    main()

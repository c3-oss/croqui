#!/usr/bin/env python3
"""Fights the content against itself and prints how long things take.

    tools/combat.py                 everything
    tools/combat.py classes         one normal creature, a named one and a pack, by class and level
    tools/combat.py creatures       each creature against the classes of its level
    tools/combat.py charge          what a minute costs and deals
    tools/combat.py blows           what each skill of a creature takes, and how long it warns
    tools/combat.py hands           what the three hands deal, take, carry and eat
    tools/combat.py bosses          each boss alone, with two and with three people
    tools/combat.py skills [level]  damage, cost and what a rank adds
    tools/combat.py levels          experience a minute and hours to each level
    tools/combat.py faults          only what is outside the limits; ends with 1 when something is

The rules are those of design/COMBAT.md and rules/src/numbers.rs."""
import json, math, random, sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEVELS = [1, 5, 10, 15, 20, 25, 30]
STEP = .05

def load():
    lists = defaultdict(dict)
    for f in sorted((ROOT / "content").glob("**/*.json")):
        try: data = json.loads(f.read_text())
        except ValueError: print(f"skipped {f.name}: not readable now", file=sys.stderr); continue
        for name, things in data.items():
            for t in things: lists[name][t.get("id") or t.get("word") or t.get("map")] = t
    return lists
C = load()

# --- numbers.rs -------------------------------------------------------------------
def need(l): return int(60 * l ** 1.9 + 40 * l)
def grown(base, l): return base * 1.115 ** (max(l, 1) - 1)
def stopped(armor, l): return min(max(armor, 0) / (max(armor, 0) + 40 + 12 * l), .75)

# --- People -----------------------------------------------------------------------
# How a level's four points go, and where skill points go first: `name:rank`, taken when the level allows it.
SPREAD = {"warden": (1.6, 0, 1.8, .6), "breaker": (2.4, 0, 1.2, .4), "outrider": (0, 2.6, .8, .6), "operator": (0, 2, .7, 1.3), "burner": (0, 2.2, 1, .8), "medic": (0, 1.8, 1, 1.2),
          "porter": (1.8, 0, 1.6, .6), "fitter": (1.2, 1, .8, 1), "lookout": (0, 2.6, .7, .7)}
PLAN = {
    "warden": "ram:2 pull:1 plate:1 slam:3 hold:1 slam:5 rhythm:2 block:1 receipts:3 grid:3 receipts:5 rhythm:5 grid:5",
    "breaker": "drop:2 wave:1 scars:1 redline:2 weight:1 leap:3 through:2 rings:3 collapse:3 stubborn:2 through:5 weight:3 redline:3 collapse:5",
    "outrider": "mark:2 snare:1 hands:1 long:3 feet:1 back:1 hollow:2 volley:3 zone:3 hollow:5 night:3 long:5 zone:5",
    "operator": "arc:2 drone:1 contacts:1 hack:1 spare:1 arc:4 jam:1 short:2 live:3 grid:3 contacts:4 live:5 drone:3 short:4 grid:5",
    "burner": "pool:2 gas:1 jet:3 mixture:1 draft:2 residue:1 mixture:3 rain:3 flash:3 mixture:5 jet:5 rain:5 flash:5",
    "medic": "bottle:2 call:1 hands:1 effects:3 tolerance:1 rush:1 concentrate:2 line:3 raise:1 concentrate:4 bottle:4 effects:5 chain:3 line:5",
    "porter": "frame:1 shove:2 brace:1 frame:3 horn:1 shove:4 legs:3 stand:3 frame:5 legs:5 brace:5 shove:5 horn:5",
    "fitter": "arms:1 torch:2 snare:1 arms:3 patch:1 torch:4 second:3 strip:3 arms:5 snare:5 strip:5 torch:5",
    "lookout": "mark:1 legs:1 warn:1 mark:3 flare:1 legs:3 lens:3 cover:4 mark:5 lens:5 warn:4",
}
# The longer a piece is worn the better a copy of it one finds or has made: plain at its level, a master's eight levels on.
def quality(item, level): return min(1 + .05 * max(level - item.get("level", 1), 0), 1.4)

@lru_cache(None)
def person(cls, level, best=False):
    """What someone of a class wears, knows and can do at a level."""
    k = C["classes"][cls]
    ranks, plan = {}, [(f"{cls}_{p.split(':')[0]}", int(p.split(":")[1])) for p in PLAN[cls].split()]
    for l in range(1, level + 1):
        for s, cap in plan + [(s["id"], 5) for s in C["skills"].values() if s.get("class") == cls and s["ranks"] > 1]:
            t = C["skills"][s]
            if ranks.get(s, 0) < cap and t["level"] <= l and (not t.get("needs") or ranks.get(t["needs"])): ranks[s] = ranks.get(s, 0) + 1; break
    s = defaultdict(float)
    for i, a in enumerate(("might", "reflex", "grit", "wit")): s[a] = k["attributes"][i] + round(SPREAD[cls][i] * (level - 1))
    for r, n in ranks.items():
        for stat, amount in C["skills"][r].get("always", []): s[stat] += amount * n
    worn = {}
    def value(i): return i["level"] + (.5 if i["tier"] == 5 else 0)
    for i in C["items"].values():
        slot = i["kind"]
        if slot not in ("weapon", "offhand", "head", "body", "hands", "feet", "device") or i.get("bound") or i.get("level", 0) > level: continue
        if i.get("classes") and cls not in i["classes"] or slot == "weapon" and i["weapon"]["kind"] not in k["weapons"]: continue
        if i["tier"] == 5 and not best: continue
        if slot not in worn or value(i) > value(worn[slot]): worn[slot] = i
    for i in worn.values():
        for stat, amount in i.get("bonus", []): s[stat] += amount * quality(i, level)
    w = dict(worn["weapon"]["weapon"])
    w["damage"] = [d * quality(worn["weapon"], level) for d in w["damage"]]
    ranged = w["reach"] > 3
    s["life"] += k["life"][0] + k["life"][1] * (level - 1) + s["grit"] * 4
    s["charge"] += k["charge"][0] + k["charge"][1] * (level - 1) + s["wit"] * 2
    s["life_regen"] += .6 + s["grit"] * .03
    s["charge_regen"] += 1.6 + s["wit"] * .05
    s["armor"] += s["grit"]
    s["damage"] += (s["reflex"] if ranged else s["might"]) * .012 + s["wit"] * .004
    s["crit_chance"] += .05 + s["reflex"] * .002
    s["crit_damage"] += .6
    s["attack_speed"] += s["reflex"] * .002
    # A wound from a found word or two on each piece.
    s["damage"] += .003 * level; s["life"] += 1.5 * level
    # Outside a hold the charge of a hand only falls: numbers::DRAIN.
    if k.get("hand"): s["charge_regen"] = -.1
    return dict(cls=cls, level=level, stats=s, weapon=w, ranks=ranks, worn={k: v["id"] for k, v in worn.items()}, ranged=ranged, drink=drink(level))

def drink(level):
    """The best medicine that a person of the level has by the handful."""
    best = max((i for i in C["items"].values() if i.get("use", {}).get("life", 0) >= 30 and i["kind"] == "consumable" and i["use"]["rest"] <= 20 and i["tier"] <= 1 + level // 9), key=lambda i: i["use"]["life"], default=None)
    return (best["use"]["life"] + sum(g["power"] * g["seconds"] for g in best["use"].get("gives", []) if g["effect"] == "regen"), best["use"]["rest"]) if best else (0, 99)

# --- Fights -----------------------------------------------------------------------
class Body:
    def __init__(b, side, x, y, radius, level, life):
        b.side, b.x, b.y, b.radius, b.level, b.life, b.whole = side, x, y, radius, level, life, life
        b.effects, b.rests, b.act, b.wait, b.taken, b.dealt, b.charge = {}, {}, None, 0, 0, 0, 0
        b.person = b.kind = b.owner = b.goal = None
        b.boss, b.named, b.dead_at, b.spent, b.drinks = False, False, None, 0, 0
        b.blow = b.shield = 0
    def has(b, e, now): x = b.effects.get(e); return x[1] if x and x[0] > now else 0
    def held(b, now): return b.has("stun", now) > 0
    def resist(b, harm):
        if b.kind: return b.kind.get("resists", {}).get(harm, 0)
        return min(max(b.person["stats"].get("resist_" + harm, 0), -.5), .75)
    def armor(b): return b.kind["armor"] if b.kind else b.person["stats"]["armor"]

def gap(a, b): return math.hypot(a.x - b.x, a.y - b.y) - a.radius - b.radius

class Fight:
    def __init__(f, people, creatures, seed=1, care=.7, named=False, limit=900, drinks=True):
        f.dice, f.now, f.care, f.limit, f.drinks, f.free = random.Random(seed), 0, care, limit, drinks, False
        f.all, f.fields, f.later, f.by = [], [], [], defaultdict(float)
        for i, (cls, level) in enumerate(people):
            p = person(cls, level)
            b = Body(0, -.8 * i, (i % 3 - 1) * 1.6, .35, level, p["stats"]["life"])
            b.person, b.charge = p, p["stats"]["charge"]
            b.skills = [C["skills"][C["classes"][cls]["strike"]]] + [C["skills"][s] for s in p["ranks"] if C["skills"][s].get("acts")]
            f.all.append(b)
        for i, (kind, level) in enumerate(creatures): f.spawn(kind, level, 7.5 + .6 * (i % 2), (i - (len(creatures) - 1) / 2) * 1.6, named)
        f.creatures0 = [b for b in f.all if b.side == 1]
    def spawn(f, kind, level, x, y, named=False, owner=None, rank=1):
        k = C["monsters"][kind]
        people = sum(1 for b in f.all if b.person)
        times = (3 if named else 1) * (1 + .75 * max(people - 1, 0) if k["brain"] == "boss" else 1) * (1 + .15 * (rank - 1))
        b = Body(owner.side if owner else 1, x, y, k["radius"], level, grown(k["life"], level) * times)
        b.kind, b.boss, b.named, b.owner = k, k["brain"] == "boss", named, owner
        b.blow = (1.25 if named else 1) * (1 + .15 * (rank - 1))
        if b.boss: b.blow *= 1 + .65 * max(people - 1, 0) ** .5
        if owner and owner.boss: b.life = b.whole = b.life * .5; b.blow *= .35
        b.wait = f.now + .3
        f.all.append(b)
        return b
    def foes(f, b): return [o for o in f.all if o.side != b.side and o.life > 0]
    def rank(f, b, s): return max(b.person["ranks"].get(s["id"], 1), 1) if b.person else 1

    def amount(f, b, power, harm):
        if b.kind: return grown(power, b.level) * b.blow, False
        s, w = b.person["stats"], b.person["weapon"]
        n = f.dice.uniform(*w["damage"]) * (1 if f.free else w["speed"]) * power * (1 + s["damage"] + s.get(harm + "_damage", 0))
        crit = f.dice.random() < s["crit_chance"]
        return n * (1 + s["crit_damage"] if crit else 1), crit
    def hurt(f, a, b, n, harm, dot=False):
        if b.life <= 0: return
        now = f.now
        if not dot: n *= (1 + a.has("fury", now)) * (1 - a.has("weak", now))
        if harm in ("blunt", "pierce") and not dot: n *= 1 - stopped(b.armor(), a.level)
        n *= 1 - b.resist(harm)
        if harm == "shock": n *= (1 + b.has("shocked", now)) * (1.25 if b.has("chill", now) else 1)
        if dot and harm == "pierce" and b.kind and b.kind["family"] == "beast": n *= 1.5
        n *= (1 + b.has("exposed", now) + b.has("marked", now)) * (1 - b.has("guard", now))
        soak = min(b.shield, n) if b.has("shield", now) else 0
        b.shield -= soak
        n -= soak
        b.life -= n; b.taken += n
        source = a.owner or a
        source.dealt += n; f.by[getattr(a, "using", "") or "dot"] += n
        if b.life <= 0: b.dead_at = now
    def lend(f, a, b, gives, more=0):
        for g in gives:
            e, seconds, power = g["effect"], g["seconds"], g.get("power", 0) + more
            if b.boss and e in ("stun", "root", "silence"): seconds *= .25
            if e == "stun":
                seconds *= .5 ** getattr(b, "stuns", 0) if f.now - getattr(b, "stunned", -99) < 10 else 1
                b.stuns = getattr(b, "stuns", 0) + 1 if f.now - getattr(b, "stunned", -99) < 10 else 1
                b.stunned = f.now
                if b.act: b.act = None; b.wait = f.now + seconds
            if e in ("burn", "poison", "bleed"):
                harm = {"burn": "fire", "poison": "toxin", "bleed": "pierce"}[e]
                w = a.person and a.person["weapon"]["damage"]
                power = power * (sum(w) / 2) * a.person["weapon"]["speed"] * (1 + a.person["stats"]["damage"] + a.person["stats"].get(harm + "_damage", 0)) if w else grown(power, a.level) * a.blow
                b.effects[e] = (f.now + seconds, max(power, b.has(e, f.now)), a, harm)
            elif e == "shield": b.shield = b.whole * power; b.effects[e] = (f.now + seconds, 1)
            else: b.effects[e] = (f.now + seconds, max(power or 1, b.has(e, f.now)))

    def dodged(f, a, b, s, extra=0):
        """Whether a person gets out of what was announced. It costs them a moment."""
        if not b.person or s["aim"] == "target" or b.held(f.now): return False
        chance = min(max((s.get("windup", 0) - .3) / .7, 0) + extra, 1) * f.care * (.5 if b.has("slow", f.now) or b.has("root", f.now) else 1)
        if f.dice.random() >= chance: return False
        if not b.act: b.wait = max(b.wait, f.now + .4)
        return True
    def lands(f, a, s, x, y, goal, acts=None):
        rank, sees = f.rank(a, s), 0
        a.using = s["id"]
        ran = {}
        def out(b, extra=0):
            if id(b) not in ran: ran[id(b)] = f.dodged(a, b, s, extra)
            return ran[id(b)]
        weapon = a.person["weapon"] if a.person else None
        free = f.free = a.person and s["id"] == C["classes"][a.person["cls"]]["strike"]
        for act in acts or s["acts"]:
            do, power = act["do"], act.get("power", 0) + act.get("more", 0) * (rank - 1)
            harm = act.get("harm") or (weapon["harm"] if weapon else "blunt")
            hits, delay = [], act.get("delay", 0)
            miss = .06 if a.person else 0
            if do == "strike":
                reach = max(weapon["reach"], act["reach"]) if free else act["reach"]
                aim = math.atan2(y - a.y, x - a.x)
                for b in f.foes(a):
                    turn = abs((math.atan2(b.y - a.y, b.x - a.x) - aim + math.pi) % math.tau - math.pi)
                    if gap(a, b) <= reach and (turn <= math.radians(act["arc"] / 2 + 12) or b is goal): hits.append(b)
            elif do == "shoot":
                n, spread = act.get("count", 1), act.get("spread", 0)
                aim = math.atan2(y - a.y, x - a.x)
                for b in f.foes(a):
                    d = gap(a, b)
                    if d > act["range"]: continue
                    turn = math.degrees(abs((math.atan2(b.y - a.y, b.x - a.x) - aim + math.pi) % math.tau - math.pi))
                    wide = math.degrees(math.atan2(b.radius + act.get("width", .25) / 2, max(d + a.radius, .4)))
                    if n == 1: times = 1 if turn <= wide or b is goal else 0
                    else:
                        step = spread / (n if spread >= 360 else n - 1)
                        times = min(n, 2 * wide / step) if turn <= spread / 2 + wide else 0
                    if times <= 0: continue
                    whole = int(times) + (f.dice.random() < times % 1)
                    hits += [b] * whole
                    if not act.get("pierce") and n == 1 and not act.get("burst"): break
            elif do == "blast":
                cx, cy = (a.x, a.y) if s["aim"] in ("own", "way") else (x, y)
                hits = [b for b in f.foes(a) if math.hypot(b.x - cx, b.y - cy) - b.radius <= act["radius"]]
            elif do == "dash":
                d = act["distance"]
                aim = math.atan2(y - a.y, x - a.x)
                far = min(abs(d), max(math.hypot(x - a.x, y - a.y) - .6, 0)) if a.person and d > 0 else abs(d)
                nx, ny = a.x + math.cos(aim) * math.copysign(far, d), a.y + math.sin(aim) * math.copysign(far, d)
                if act.get("power"):
                    for b in f.foes(a):
                        t = min(max(((b.x - a.x) * (nx - a.x) + (b.y - a.y) * (ny - a.y)) / max(far * far, .01), 0), 1)
                        if math.hypot(a.x + (nx - a.x) * t - b.x, a.y + (ny - a.y) * t - b.y) <= a.radius + b.radius + .35: hits.append(b)
                a.x, a.y = nx, ny
            elif do == "push":
                for b in f.foes(a):
                    cx, cy = (a.x, a.y) if s["aim"] == "own" else (x, y)
                    d = math.hypot(b.x - cx, b.y - cy)
                    if d - b.radius > act["radius"] or b.boss or d < .1 or out(b): continue
                    to = max(d + act["distance"], a.radius + b.radius + .2) if act["distance"] < 0 else d + act["distance"]
                    b.x, b.y = cx + (b.x - cx) * to / d, cy + (b.y - cy) * to / d
                continue
            elif do == "field":
                cx, cy = (a.x, a.y) if s["aim"] in ("own", "way") else (x, y)
                f.fields.append(dict(a=a, x=cx, y=cy, act=act, power=power, harm=harm, until=f.now + act["seconds"], next=f.now + act["every"], name=s["id"], rank=rank)); continue
            elif do == "heal":
                amount = act["amount"] + act.get("more", 0) * (rank - 1)
                if act["who"] == "me": whom = [a]
                else:
                    whom = [b for b in f.all if b.side == a.side and b.life > 0 and (gap(a, b) < 9)]
                    if not act.get("radius"): whom = [min(whom, key=lambda b: b.life / b.whole)]
                for b in whom:
                    n = b.whole * amount * (1 + (a.person["stats"]["healing"] if a.person and amount > 0 else 0))
                    b.life = min(b.life + n, b.whole)
                    if amount < 0 and b.person: b.life = max(b.life, 1)
                    if b.life <= 0: b.dead_at = f.now
                continue
            elif do == "give":
                more = act.get("more", 0) * (rank - 1)
                if act["who"] == "me": whom = [a]
                elif act["who"] == "friends": whom = [b for b in f.all if b.side == a.side and b.life > 0 and gap(a, b) <= max(act.get("radius", 0), .5)]
                elif act.get("radius"): whom = [b for b in f.foes(a) if math.hypot(b.x - x, b.y - y) <= act["radius"] + b.radius]
                else: whom = [goal] if goal and goal.life > 0 else []
                for b in whom:
                    if b.side == a.side or not out(b): f.lend(a, b, act["gives"], more)
                continue
            elif do == "chain":
                b, left, times = goal, f.foes(a), 1.0
                for _ in range(act["jumps"] + 1):
                    if not b or b not in left: break
                    n, _ = f.amount(a, power * times, harm); f.hurt(a, b, n, harm); f.lend(a, b, act.get("gives", []))
                    left.remove(b); times *= .85
                    b = next((o for o in sorted(left, key=lambda o: gap(b, o)) if gap(b, o) <= act["range"]), None)
                continue
            elif do == "beam":
                for b in f.foes(a):
                    if gap(a, b) > act["length"]: continue
                    aim = math.atan2(y - a.y, x - a.x)
                    turn = abs((math.atan2(b.y - a.y, b.x - a.x) - aim + math.pi) % math.tau - math.pi)
                    wide = math.atan2(b.radius + act["width"] / 2, max(gap(a, b) + a.radius, .5)) + math.radians(act.get("sweep", 0) and abs(act["sweep"]) / 2)
                    if turn > wide and b is not goal: continue
                    share = .9 if a.person else 0 if out(b) else (.55 if not act.get("sweep") else min(.6 / act["seconds"], .55))
                    if share: n, _ = f.amount(a, power * act["seconds"] * share, harm); f.hurt(a, b, n, harm)
                a.wait = max(a.wait, f.now + act["seconds"])
                continue
            elif do == "summon":
                same = [b for b in f.all if b.life > 0 and b.kind and b.kind["id"] == act["monster"] and b.owner is a]
                if a.person:
                    for b in same: b.life = 0
                elif same or a.owner: continue
                for i in range(act["count"]):
                    b = f.spawn(act["monster"], a.level, a.x + 1.5 * math.cos(i * 2.1), a.y + 1.5 * math.sin(i * 2.1), owner=a, rank=rank)
                    b.gone = f.now + act["seconds"]
                continue
            elif do == "trap":
                f.later.append((f.now + .5, a, s, x, y, act["acts"])); continue
            elif do == "hack":
                if goal and goal.kind and goal.kind["family"] == "stale" and not goal.boss and not goal.named: f.lend(a, goal, [{"effect": "stun", "seconds": 4}])
                continue
            if delay: f.later.append((f.now + delay, a, s, x, y, [dict(act, delay=0)])); continue
            seen = set()
            for b in hits:
                if a.person and f.dice.random() < miss or not a.person and out(b, .1 if do == "shoot" else 0): continue
                n, _ = f.amount(a, power, harm)
                f.hurt(a, b, n, harm); f.lend(a, b, act.get("gives", []))
                if act.get("push") and not b.boss and id(b) not in seen:
                    d = max(math.hypot(b.x - a.x, b.y - a.y), .1); to = max(d + act["push"] * (.6 if act["push"] > 0 else 1), a.radius + b.radius + .1)
                    b.x, b.y = a.x + (b.x - a.x) * to / d, a.y + (b.y - a.y) * to / d
                seen.add(id(b))
            if seen and a.person: a.life = min(a.life + a.person["stats"]["life_on_hit"], a.whole)
        a.using = ""

    # What a person does next: the skill that hurts most for the time it takes.
    def worth(f, b, s, goal):
        rank, w, foes = f.rank(b, s), b.person["weapon"], f.foes(b)
        near = lambda x, y, r: [o for o in foes if math.hypot(o.x - x, o.y - y) - o.radius <= r]
        def one(act):
            harm, p = act.get("harm") or b.person["weapon"]["harm"], act.get("power", 0) + act.get("more", 0) * (rank - 1)
            def on(o): return (1 - o.resist(harm)) * ((1 - stopped(o.armor(), b.level)) if harm in ("blunt", "pierce") else 1) * (1 + b.person["stats"].get(harm + "_damage", 0) / (1 + b.person["stats"]["damage"]))
            dots = sum(g.get("power", 0) * g["seconds"] for g in act.get("gives", []) if g["effect"] in ("burn", "poison", "bleed"))
            do = act["do"]
            if do == "strike": return (p + dots * .5) * sum(on(o) for o in foes if gap(b, o) <= max(act["reach"], 1.5 if s["ranks"] > 1 else b.person["weapon"]["reach"]))
            if do == "blast": x, y = (b.x, b.y) if s["aim"] in ("own", "way") else (goal.x, goal.y); return (p + dots * .7) * sum(on(o) for o in near(x, y, act["radius"]))
            if do == "field":
                if act["who"] != "foes": return 0
                x, y = (b.x, b.y) if s["aim"] in ("own", "way") else (goal.x, goal.y); return p * act["seconds"] / act["every"] * .6 * sum(on(o) for o in near(x, y, act["radius"]))
            if do == "shoot": return (p + dots * .7) * on(goal) * (1 + .35 * max(act.get("count", 1) - 1, 0) * min(1, 4 / max(gap(b, goal), 1)))
            if do == "chain": return p * on(goal) * (1 + .7 * (min(len(foes), act["jumps"] + 1) - 1))
            if do == "beam": return p * act["seconds"] * on(goal)
            if do == "dash": return p * on(goal) if gap(b, goal) <= act["distance"] else 0
            if do == "trap": return sum(one(x) for x in act["acts"])
            if do == "summon": return 0 if any(o.owner is b and o.life > 0 and o.kind["id"] == act["monster"] for o in f.all) else 14 if goal.life > 3 * b.person["weapon"]["damage"][1] else 0
            if do == "give" and act["who"] in ("me", "friends"):
                if any(g["effect"] in ("fury", "haste") for g in act["gives"]): return 3 if sum(o.life for o in foes) > 8 * b.person["weapon"]["damage"][1] else 0
                if any(g["effect"] == "guard" for g in act["gives"]): return 4 if goal.boss or goal.named or len(foes) > 2 else 0
            if do == "heal" and act["amount"] > 0:
                hurt = min(o.life / o.whole for o in f.all if o.side == b.side and o.person and o.life > 0)
                return 30 if hurt < .6 else 0
            if do == "push" and act["distance"] < 0: return 2.5 * sum(1 for o in foes if gap(b, o) > 2.2 and gap(b, o) <= act["radius"] and not o.boss)
            if do == "hack": return 8 if goal.kind["family"] == "stale" and not goal.boss and not goal.named else 0
            return 0
        return sum(one(a) for a in s["acts"]) * (1 if s["ranks"] == 1 else w["speed"])
    def play(f, b):
        now, st, w = f.now, b.person["stats"], b.person["weapon"]
        if f.drinks and b.life < .45 * b.whole and b.rests.get("drink", 0) <= now:
            b.life = min(b.life + b.person["drink"][0], b.whole); b.rests["drink"] = now + b.person["drink"][1]; b.drinks += 1
        if b.act or b.wait > now or b.held(now): return
        foes = f.foes(b)
        if not foes: return
        goal = min(foes, key=lambda o: gap(b, o) - (3 if o.life < o.whole * .5 else 0) + (6 if o.boss else 0))
        d, best = gap(b, goal), None
        quick = (1 + st["attack_speed"]) * (1 + b.has("haste", now)) * (1 - b.has("chill", now))
        for i, s in enumerate(b.skills):
            free = i == 0
            reach = w["reach"] if free else max(s.get("range", 0), .1)
            if s["aim"] == "own": reach = min([a["radius"] for a in s["acts"] if a["do"] in ("blast", "push")] or [99])
            rank = f.rank(b, s)
            cost = 0 if free else s["cost"][0] + s["cost"][1] * (rank - 1)
            if b.rests.get(s["id"], 0) > now or cost > b.charge or d > reach: continue
            time = 1 / (w["speed"] * quick) if free else (s["windup"] + s["recover"]) / quick + sum(a["seconds"] for a in s["acts"] if a["do"] == "beam")
            # Every bit of charge should buy something, more so when there is little left.
            v = f.worth(b, s, goal) / max(time, .25) - (0 if free else cost * .02 * (1.5 - b.charge / st["charge"]))
            if best is None or v > best[0]: best = (v, s, time, cost, free)
        if best and best[0] > 0:
            _, s, time, cost, free = best
            part = s["windup"] / (s["windup"] + s["recover"])
            beam = sum(a["seconds"] for a in s["acts"] if a["do"] == "beam")
            b.charge -= cost; b.spent += cost
            b.act = (s, now + (time - beam) * part, now + (time - beam), goal)
            if not free: b.rests[s["id"]] = now + (time - beam) * part + s["rest"] * max(1 - st["cooldown"], .5)
        elif not b.has("root", now):
            keep = min(w["reach"] * .8, 8) if b.person["ranged"] else .6
            if d > keep: f.walk(b, goal, 4.6 * (1 + st["move_speed"]) * (1 - b.has("slow", now)) * (1 + b.has("haste", now)))
    def walk(f, b, goal, speed, away=False):
        d = max(math.hypot(goal.x - b.x, goal.y - b.y), .01)
        step = min(speed * STEP, d) * (-1 if away else 1)
        b.x += (goal.x - b.x) / d * step; b.y += (goal.y - b.y) / d * step
    def beast(f, b):
        now, k = f.now, b.kind
        if b.act or b.wait > now or b.held(now): return
        foes = f.foes(b)
        if not foes: return
        if b.goal is None or b.goal.life <= 0 or now > getattr(b, "until", 0):
            b.goal = min(foes, key=lambda o: gap(b, o) + f.dice.uniform(0, 4)); b.until = now + 5
        goal = b.goal
        d = gap(b, goal)
        tricks = list(k["skills"])
        for p in k.get("phases", []):
            if b.life < p["below"] * b.whole:
                tricks += p["skills"]
                if p["below"] not in b.rests: b.rests[p["below"]] = now; f.lend(b, b, p.get("gives", []))
        crowd = k["brain"] == "swarm" and sum(1 for o in f.all if o.kind and o.side == b.side and o.act and o is not b) >= 4
        can = [t for t in tricks if t["near"] <= max(d, 0) <= t["far"] and b.rests.get(t["skill"], 0) <= now]
        if b.has("silence", now): can = [t for t in can if t is tricks[0]]
        if can and not crowd:
            t = f.dice.choices(can, [t.get("weight", 1) for t in can])[0]
            s = C["skills"][t["skill"]]
            if any(a["do"] == "summon" and any(o.owner is b and o.life > 0 and o.kind["id"] == a["monster"] for o in f.all) for a in s["acts"]): b.rests[s["id"]] = now + 5; return
            q = (1 + b.has("haste", now)) * (1 - b.has("chill", now))
            b.act = (s, now + s["windup"] / q, now + (s["windup"] + s["recover"]) / q, goal)
            b.rests[s["id"]] = now + s["windup"] / q + s["rest"]
            return
        if b.has("root", now): return
        speed = k["speed"][1] * (1 - b.has("slow", now)) * (1 - b.has("chill", now)) * (1 + b.has("haste", now))
        low = {"skirmish": 4, "caster": 4}.get(k["brain"], 0)
        want = {"skirmish": 8, "caster": 8, "sentinel": 9}.get(k["brain"], .4)
        if d < low and now > getattr(b, "tired", 0):
            f.walk(b, goal, speed, True)
            b.back = getattr(b, "back", 0) + STEP
            if b.back > 1.2: b.back, b.tired = 0, now + 4
        elif d > want: f.walk(b, goal, speed)
    def run(f):
        while f.now < f.limit:
            f.now += STEP
            for b in list(f.all):
                if b.life <= 0: continue
                if getattr(b, "gone", 1e9) < f.now: b.life = 0; continue
                if b.person:
                    st = b.person["stats"]
                    b.charge = min(max(b.charge + st["charge_regen"] * STEP, 0), st["charge"])
                    b.life = min(b.life + (st["life_regen"] + b.has("regen", f.now) * (b.effects.get("regen", (0, 0))[0] > f.now) * b.whole) * STEP, b.whole)
                for e in ("burn", "poison", "bleed"):
                    x = b.effects.get(e)
                    if x and x[0] > f.now: f.hurt(x[2], b, x[1] * STEP, x[3], dot=True)
                if b.life <= 0: continue
                if b.act and not b.held(f.now):
                    s, land, end, goal = b.act
                    if land is not None and f.now >= land:
                        b.act = (s, None, end, goal)
                        f.lands(b, s, goal.x, goal.y, goal)
                    if b.act and f.now >= end: b.act = None; b.wait = max(b.wait, f.now + (0 if b.person else 0 if b.owner and b.owner.person else f.dice.uniform(.3, .9)))
                (f.play if b.person else f.beast)(b)
            for t in [t for t in f.later if t[0] <= f.now]: f.later.remove(t); t[1].life > 0 and f.lands(t[1], t[2], t[3], t[4], None, t[5])
            for z in f.fields:
                if z["next"] > f.now: continue
                z["next"] += z["act"]["every"]
                act, a = z["act"], z["a"]
                a.using = z["name"]
                for b in f.all:
                    if b.life <= 0 or math.hypot(b.x - z["x"], b.y - z["y"]) - b.radius > act["radius"]: continue
                    if act["who"] == "friends" and b.side == a.side:
                        heals = act.get("heals", 0) + (act.get("more", 0) * (z["rank"] - 1) if not act.get("power") else 0)
                        b.life = min(b.life + heals * b.whole * (1 + (a.person["stats"]["healing"] if a.person else 0)), b.whole)
                        f.lend(a, b, act.get("gives", []))
                    elif act["who"] == "foes" and b.side != a.side:
                        if b.person and f.dice.random() < f.care * (.75 if b.person["ranged"] else .6): continue
                        n, _ = f.amount(a, z["power"], z["harm"]); f.hurt(a, b, n, z["harm"]); f.lend(a, b, act.get("gives", []))
                a.using = ""
            f.fields = [z for z in f.fields if z["until"] > f.now]
            if not any(b.life > 0 for b in f.creatures0): f.won = True; return f
            if not any(b.life > 0 for b in f.all if b.person): f.won = False; return f
        f.won = False
        return f

def duel(cls, level, kind, at=None, count=1, seeds=5, **k):
    """Seconds to win, share of life lost, share of fights won, charge a second and medicine used, on average."""
    fights = [Fight([(c, level) for c in ([cls] if isinstance(cls, str) else cls)], [(kind, at or level)] * count, seed=s, **k).run() for s in range(seeds)]
    n = len(fights)
    def mean(g): return sum(g(f) for f in fights) / n
    people = lambda f: [b for b in f.all if b.person]
    return dict(time=mean(lambda f: f.now), lost=mean(lambda f: sum(b.taken / b.whole for b in people(f)) / len(people(f))), won=mean(lambda f: f.won), spent=mean(lambda f: sum(b.spent for b in people(f)) / len(people(f)) / f.now), drinks=mean(lambda f: sum(b.drinks for b in people(f)) / len(people(f))))

CLASSES = [c for c in PLAN if not C["classes"][c].get("hand")]
HANDS = {"porter": .45, "fitter": .35, "lookout": .6}
CELL = 45
TRIOS = [("warden", "outrider", "medic"), ("breaker", "burner", "medic"), ("warden", "operator", "burner")]
def normal(m): return m["brain"] not in ("boss", "swarm") and m["loot"] != "nothing"
def around(level): return [m for m in C["monsters"].values() if normal(m) and m["level"][0] <= level <= m["level"][1]] or [min((m for m in C["monsters"].values() if normal(m)), key=lambda m: min(abs(m["level"][0] - level), abs(m["level"][1] - level)))]
def at(m, level): return min(max(level, m["level"][0]), m["level"][1])

def classes():
    print("By class and level: seconds for one normal creature (share of life lost), a named one, a pack of three; charge a second\n")
    print("class      " + "".join(f"{'level ' + str(l):>26}" for l in LEVELS))
    for c in CLASSES:
        row = f"{c:<10} "
        for l in LEVELS:
            ms = around(l)
            one = [duel(c, l, m["id"], at(m, l), drinks=False) for m in ms]
            elite = [duel(c, l, m["id"], at(m, l), named=True, seeds=3) for m in ms]
            pack = [duel(c, l, m["id"], at(m, l), count=3, seeds=3) for m in ms]
            a = lambda r, k: sum(x[k] for x in r) / len(r)
            row += f"{a(one, 'time'):6.1f} {a(one, 'lost') * 100:3.0f}% {a(elite, 'time'):5.1f} {a(pack, 'time'):5.1f} {a(pack, 'spent'):3.1f}"
        print(row, flush=True)

def charge():
    print("A minute against something that does not hit back: damage a second (of it from skills), charge spent and regained a second, seconds until it runs dry\n")
    print("class      " + "".join(f"{'level ' + str(l):>30}" for l in LEVELS))
    for c in CLASSES:
        row = f"{c:<10} "
        for l in LEVELS:
            f = Fight([(c, l)], [("compactor", l)], limit=60)
            b, post = f.all
            post.kind, post.life, post.whole = dict(post.kind, armor=0, resists={}, skills=[], family="person"), 1e9, 1e9
            dry, old = [], f.play
            def play(b): b.charge < 10 and dry.append(f.now); old(b)
            f.play = play
            f.run()
            skills = sum(v for k, v in f.by.items() if not k.endswith("_strike"))
            row += f"{b.dealt / 60:9.0f} {skills / b.dealt * 100:3.0f}% {b.spent / 60:4.1f} {b.person['stats']['charge_regen']:4.1f} {dry[0] if dry else 60:4.0f}s"
        print(row, flush=True)

def drum(cls, level, seconds=60):
    """A fight against something that does not hit back: the one who acts, and the fight."""
    f = Fight([(cls, level)], [("compactor", level)], limit=seconds)
    b, post = f.all
    post.kind, post.life, post.whole = dict(post.kind, armor=0, resists={}, skills=[], family="person"), 1e9, 1e9
    return b, f.run()
def part(hand, level):
    """Damage of a hand as a share of what the six classes deal on average, and its life as a share of a warden's."""
    b, _ = drum(hand, level)
    return b.dealt / (sum(drum(c, level)[0].dealt for c in CLASSES) / len(CLASSES)), b.whole / person("warden", level)["stats"]["life"], b
def hands():
    print("A hand by level: damage as a share of a class, life as a share of a warden's, charge a second and warm cells for an hour of which a third is fights,\nwhat it carries, seconds that two people need for two named creatures without it and with it\n")
    print("hand     " + "".join(f"{'level ' + str(l):>34}" for l in LEVELS))
    for h in HANDS:
        row = f"{h:<9}"
        for l in LEVELS:
            damage, life, b = part(h, l)
            m = around(l)[0]
            pair = [duel(p, l, m["id"], at(m, l), count=2, named=True, seeds=4) for p in (("warden", "burner"), ("warden", "burner", h))]
            row += f"{damage * 100:5.0f}% {life * 100:3.0f}% {b.spent / 60:4.1f} {(b.spent / 60 * 1200 + 360) / CELL:3.0f} {b.person['stats']['carry'] + 40 + 1.5 * b.person['stats']['might']:4.0f} {pair[0]['time']:4.1f} {pair[1]['time']:4.1f}"
        print(row, flush=True)

def share(m, s, cls):
    """How much of a whole life one landing of a skill takes from someone who stands still in it."""
    l = (m["level"][0] + m["level"][1]) // 2
    p, n = person(cls, l), 0
    for a in s["acts"]:
        if a["do"] == "field": continue
        harm, power = a.get("harm") or "blunt", a.get("power", 0) * (a["seconds"] if a["do"] == "beam" and not a.get("sweep") else .4 if a["do"] == "beam" else 1)
        def after(n, h, dot=False): return n * (1 - min(p["stats"].get("resist_" + h, 0), .75)) * (1 if dot or h not in ("blunt", "pierce") else 1 - stopped(p["stats"]["armor"], l))
        n += after(power, harm) + sum(after(g.get("power", 0) * g["seconds"], {"burn": "fire", "poison": "toxin", "bleed": "pierce"}[g["effect"]], True) for g in a.get("gives", []) if g["effect"] in ("burn", "poison", "bleed"))
    return grown(n, l) / p["stats"]["life"]
def blows():
    print("What a landed skill takes of a whole life: a warden's, an outrider's; seconds of warning\n")
    for m in C["monsters"].values():
        if m["loot"] == "nothing": continue
        rows = [C["skills"][t["skill"]] for t in m["skills"] + [t for p in m.get("phases", []) for t in p["skills"]]]
        print(f"{m['id']:<13} " + "  ".join(f"{s['id'].rsplit('_', 1)[1]} {share(m, s, 'warden') * 100:.0f}/{share(m, s, 'outrider') * 100:.0f}% {s['windup']:g}s" for s in rows if share(m, s, "warden") > 0))

def creature(m, seeds=10):
    lo, hi = m["level"]; l = (lo + hi) // 2
    return l, {c: duel(c, l, m["id"], drinks=False, seeds=seeds) for c in CLASSES}
def creatures():
    print("Each creature at the middle of its levels: seconds / share of life lost, by class\n")
    print(f"{'creature':<13}{'lvl':>4}{'life':>7}  " + "".join(f"{c:>13}" for c in CLASSES) + "      all")
    for m in C["monsters"].values():
        if m["brain"] == "boss" or m["loot"] == "nothing": continue
        l, r = creature(m)
        print(f"{m['id']:<13}{l:>4}{grown(m['life'], l):>7.0f}  " + "".join(f"{x['time']:7.1f} {x['lost'] * 100:4.0f}%" for x in r.values()) + f"  {sum(x['time'] for x in r.values()) / 6:5.1f}", flush=True)

def boss(m):
    l = m["level"][0]
    alone = {c: duel(c, l, m["id"], care=.95, seeds=6) for c in CLASSES}
    two = [duel(p, l, m["id"], care=.7, seeds=4) for p in (("warden", "outrider"), ("breaker", "medic"), ("operator", "burner"))]
    three = [duel(t, l, m["id"], care=.7, seeds=4) for t in TRIOS]
    return l, alone, two, three
def bosses():
    print("Bosses: seconds, share of fights won, medicines used by each. Alone means careful\n")
    for m in C["monsters"].values():
        if m["brain"] != "boss": continue
        l, alone, two, three = boss(m)
        show = lambda r: f"{r['time']:4.0f}s {r['won'] * 100:3.0f}% {r['drinks']:4.1f}"
        print(f"{m['id']:<13} level {l}  life {grown(m['life'], l):.0f}\n   alone  " + "  ".join(f"{c} {show(r)}" for c, r in alone.items()))
        print("   two    " + "  ".join(show(r) for r in two) + "\n   three  " + "  ".join(show(r) for r in three), flush=True)

def skills(level=30):
    print(f"Skills at level {level}: seconds of the weapon on one foe, for each rank; cost; what it deals\n")
    for c in CLASSES + list(HANDS):
        p = person(c, level)
        free = p["weapon"]["speed"] * (1 + p["stats"]["attack_speed"])
        avg = sum(p["weapon"]["damage"]) / 2 * (1 + p["stats"]["damage"])
        print(f"{c}: blow {avg:.0f}, free strike {avg * free:.0f} a second, life {p['stats']['life']:.0f}, armour {p['stats']['armor']:.0f} stops {stopped(p['stats']['armor'], level) * 100:.0f}%, charge {p['stats']['charge']:.0f} + {p['stats']['charge_regen']:.1f} a second, wears {' '.join(p['worn'].values())}")
        for s in C["skills"].values():
            if s.get("class") != c or not s.get("acts"): continue
            def total(r, acts):
                n = 0
                for a in acts:
                    power = a.get("power", 0) + a.get("more", 0) * (r - 1)
                    if a["do"] == "field": n += power * a["seconds"] / a["every"]
                    elif a["do"] == "beam": n += power * a["seconds"]
                    elif a["do"] == "trap": n += total(r, a["acts"])
                    elif a["do"] in ("strike", "blast", "shoot", "dash", "chain"): n += power
                    n += sum(g.get("power", 0) * g["seconds"] for g in a.get("gives", []) if g["effect"] in ("burn", "poison", "bleed")) if a["do"] != "field" else 0
                return n
            cost = s.get("cost", [0, 0])
            ranks = [total(r, s["acts"]) for r in range(1, s["ranks"] + 1)]
            time = s["windup"] + s["recover"] + sum(a["seconds"] for a in s["acts"] if a["do"] == "beam")
            print(f"   {s['name']:<20} {' '.join(f'{x:5.2f}' for x in ranks):<30} cost {cost[0]:>3g} to {cost[0] + cost[1] * (s['ranks'] - 1):<4g} rest {s.get('rest', 0):<4g} {ranks[-1] * avg * (1 if s["ranks"] == 1 else p["weapon"]["speed"]):7.0f} at rank {s["ranks"]}")
        print()

HUNT, WALK = .5, 7.0
def pace(level, seeds=2):
    """Experience a minute of hunting: the fight, the way to the next one, taking things up and getting one's breath."""
    rows = []
    for m in around(level):
        n = {"pack": 3, "stampede": 3, "rush": 1, "ambush": 1}.get(m["brain"], 1.5)
        for c in CLASSES:
            r = duel(c, level, m["id"], at(m, level), count=round(n), seeds=seeds)
            st = person(c, level)["stats"]
            breath = max(r["lost"] - .35, 0) * st["life"] / (st["life_regen"] + st["life"] * .02)
            lead = max(1 - .1 * max(level - at(m, level) - 3, 0), .1)
            rows.append(grown(m["xp"], at(m, level)) * round(n) * lead * (1 + 3 / 25) / (r["time"] + WALK + 1.5 * round(n) + breath) * 60)
    return sum(rows) / len(rows)
def levels():
    quests = defaultdict(int)
    for q in C["quests"].values():
        if not q.get("again"): quests[q["level"]] += q.get("xp", 0)
    total = sum(need(l) for l in range(1, 30))
    print(f"Time to level alone. {HUNT * 100:.0f}% of an hour goes to hunting, the rest to talk, roads and trade. The story gives {sum(n for l, n in quests.items() if l < 30) / total * 100:.0f}% of all experience\n")
    known = {l: pace(l) for l in (1, 3, 5, 8, 10, 13, 15, 18, 20, 23, 25, 28, 30)}
    keys, hours, spare, out = sorted(known), 0, 0, {1: 0}
    for l in range(1, 30):
        a, b = max(k for k in keys if k <= l), min(k for k in keys if k >= l)
        rate = known[a] if a == b else known[a] + (known[b] - known[a]) * (l - a) / (b - a)
        spare += quests[l]
        used = min(spare, need(l) * .85)
        spare -= used
        hours += (need(l) - used) / (rate * HUNT) / 60
        out[l + 1] = hours
    for l in LEVELS: print(f"level {l:>2}: {out[l]:5.1f} h   {known[l]:6.0f} xp a minute of hunting, {need(l) if l < 30 else 0:>6} to the next")
    return out

def faults():
    found = []
    def want(what, v, lo, hi, unit=""):
        if not lo <= v <= hi: found.append(f"{what}: {v:.2f}{unit}, wanted {lo:.3g} to {hi:.3g}")
    for m in C["monsters"].values():
        if m["loot"] == "nothing": continue
        for t in m["skills"] + [t for p in m.get("phases", []) for t in p["skills"]]:
            s = C["skills"][t["skill"]]
            hard = share(m, s, "outrider")
            if hard > .2 + (s["windup"] - .45) * .9: found.append(f"{s['id']}: takes {hard * 100:.0f}% of an outrider after {s['windup']} s")
            if s.get("windup", 0) < .45: found.append(f"{s['id']}: a wind-up of {s['windup']}")
        if m["brain"] == "boss":
            # Company is measured in the simulation: `bosses_fight` in world/src/bouts.rs.
            alone = boss(m)[1]
            want(f"{m['id']} won alone with care", sum(r["won"] for r in alone.values()) / 6, .3, 1)
        else:
            l, r = creature(m)
            low, high = (.4, 3) if m["brain"] == "swarm" else (1.8, 6.5)
            want(f"{m['id']}", sum(x["time"] for x in r.values()) / 6, low if m["brain"] == "swarm" else 2, 3 if m["brain"] == "swarm" else 5.6, " s")
            for c, x in r.items(): want(f"{m['id']} against {c}", x["time"], low * .65, high * 1.35, " s"); want(f"{m['id']} hurts {c}", x["lost"], 0, .5)
    for h, much in HANDS.items():
        rows = [part(h, l) for l in LEVELS]
        want(f"{h}: damage as a share of a class", sum(r[0] for r in rows) / len(rows), much - .05, much + .05)
        for l, r in zip(LEVELS, rows): want(f"{h} at level {l}: damage as a share of a class", r[0], much * .7, much * 1.3)
    want("porter: life as a share of a warden's", part("porter", 20)[1], .85, 1.15)
    hours = levels()
    for l, h in ((10, 4), (20, 15), (30, 40)): want(f"hours to level {l}", hours[l], h * .75, h * 1.25)
    for f in found: print(f)
    print(f"{len(found)} outside the limits")
    return bool(found)

if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv): sys.exit(__doc__)
    what = sys.argv[1:] or ["classes", "charge", "hands", "creatures", "bosses", "skills", "levels"]
    code = 0
    for w in what:
        if w.isdigit(): continue
        r = {"classes": classes, "creatures": creatures, "charge": charge, "blows": blows, "hands": hands, "bosses": bosses, "levels": levels, "faults": faults}[w]() if w != "skills" else skills(next((int(x) for x in what if x.isdigit()), 30))
        code |= r is True
        print()
    sys.exit(int(code))

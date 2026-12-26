#!/usr/bin/env python3
"""Reads the content and reports whether the economy of ermo is sound.

    python3 tools/economy.py            everything
    python3 tools/economy.py faults     only what is out of band (exit code 1 when there is any)
    python3 tools/economy.py recipes | nodes | fights | runs | gear | pace | uses | trades | jobs
    python3 tools/economy.py hands      days of a server with hands and without (some minutes);
                                        a word after it picks one row, or those that hold the word
    python3 tools/economy.py towns      what a hand and a person earn by trade between the holds

ERMO_ROOT=<folder> reads content/, maps/ and rules/ from there.
"""
import collections, glob, heapq, json, math, os, random, re, sys

ROOT = os.environ.get('ERMO_ROOT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FEE = 0.04
TOP_TRADE = 20
WALK = 4.6            # metres a second
DETOUR = 1.4          # length of a real way against a straight one, with a little trouble on it
BETWEEN = 16.0        # seconds from one node to the next
KILLS = 4.0           # creatures a minute for someone alone at their level
SHOP_ASKS = 1.4       # share of the value that a shop asks
SCRAP = 0.14          # a shop gives a tenth for gear, and found gear is worth 1.37 times the plain one
COUNTER = 25.0        # seconds of buying and selling at each end
CARGO = 45.0          # kilos of goods that a trader without a pack takes
PURSE = 400.0         # cells that a trader puts into one run
ENGAGED = 0.4         # share of play that earns: the rest is talk, quests, ways and getting lost
KEPT = 0.72 * 0.75    # what selling in one place leaves, and what medicine, cells and mending leave of that


def read():
    lists = collections.defaultdict(list)
    for path in sorted(glob.glob(os.path.join(ROOT, 'content', '**', '*.json'), recursive=True)):
        try:
            for name, things in json.load(open(path)).items(): lists[name] += things
        except (ValueError, AttributeError) as e: print(f'unreadable: {path}: {e}')
    return lists


C = read()
ITEMS = {i['id']: i for i in C['items']}
LOOT = {l['id']: l for l in C['loot']}
RECIPES = C['recipes']
MADE = collections.defaultdict(list)
for r in RECIPES: MADE[r['gives'][0]].append(r)
def BY(i): return MADE.get(i, [])
GEAR = {'weapon', 'offhand', 'head', 'body', 'hands', 'feet', 'pack', 'device', 'tool'}
FAULTS = []
def fault(text): FAULTS.append(text)
def value(i): return ITEMS[i]['value']
def cost(r): return sum(value(i) * n for i, n in r['takes'])
def kilos(things): return sum(ITEMS[i]['weight'] * n for i, n in things)
def is_strip(r): return r['id'].startswith('strip_')

# --- where raw things come from

def mean(loot, seen=()):
    """Items that one roll of a table brings on average."""
    out = collections.Counter()
    for r in LOOT.get(loot, {}).get('rolls', []):
        n = r['chance'] * sum(r.get('count', [1, 1])) / 2
        if r.get('item'): out[r['item']] += n
        if r.get('table') and r['table'] not in seen:
            for i, m in mean(r['table'], (*seen, loot)).items(): out[i] += m * n
    return out

MAP_OF = {}
def maps_of_nodes():
    """Maps by the pack of the pictures of a node, or by the maps that place it."""
    pack = {p['id']: p['sheet'].split('/')[-1].split('_')[0] for p in C['props']}
    places = {'roadside': 'verge', 'verge': 'verge', 'halfway': 'verge', 'nature': None}
    known = {m['id'] for m in C['maps']}
    for path in glob.glob(os.path.join(ROOT, 'maps/out/*.json')):
        try: m = json.load(open(path))
        except ValueError: continue
        for n in m.get('nodes', []): MAP_OF.setdefault(n[0], set()).add(os.path.basename(path)[:-5])
    for n in C['nodes']:
        if n['id'] in MAP_OF: continue
        where = {places.get(pack.get(p), pack.get(p)) for p in n['props']} & known
        MAP_OF[n['id']] = where or {'verge' if n['level'] < 4 else 'lowwater'}
maps_of_nodes()

def node_yield(n):
    """Cells of raw things a minute for someone who walks from one to the next."""
    worth = sum(value(i) * c for i, c in mean(n['loot']).items() if i in ITEMS)
    seconds = n['seconds'] * n['charges'] + BETWEEN
    return worth, worth * n['charges'] / seconds * 60

BEST = {}          # item -> (minutes for one, node)
for n in C['nodes']:
    worth, rate = node_yield(n)
    if not worth: continue
    each = (n['seconds'] + BETWEEN / n['charges']) / 60
    for i, c in mean(n['loot']).items():
        share = value(i) * c / worth
        minutes = each * share / c
        if i not in BEST or minutes < BEST[i][0]: BEST[i] = (minutes, n['id'])

DROPS = collections.defaultdict(set)
for m in C['monsters']:
    for i in mean(m['loot']): DROPS[i].add(m['id'])
IN_LOOT = {i for l in LOOT for i in mean(l)}
SOLD = {i for n in C['npcs'] for i in n.get('sells', [])}
TRADED = {g['item'] for x in C['exchanges'] for g in x['goods']}
QUESTS = json.dumps(C['quests']) + json.dumps(C['npcs']) + json.dumps(C['classes'])

LABOUR, DEPTH = {}, {}
def labour(i, way=()):
    """Minutes of gathering and making, from the ground up. Drops count at what a fight of their value takes."""
    if i in LABOUR: return LABOUR[i]
    rs = [r for r in BY(i) if not is_strip(r) and i not in way]
    if i in BEST: LABOUR[i] = BEST[i][0]
    elif not rs: LABOUR[i] = value(i) / (6 + 0.6 * math.sqrt(value(i)))
    else: LABOUR[i] = min((r['seconds'] / 60 + sum(labour(t, (*way, i)) * n for t, n in r['takes'])) / r['gives'][1] for r in rs)
    return LABOUR[i]
def depth(i, way=()):
    if i in DEPTH: return DEPTH[i]
    rs = [r for r in BY(i) if not is_strip(r) and i not in way]
    DEPTH[i] = 0 if i in BEST or not rs else 1 + max(depth(t, (*way, i)) for r in rs for t, _ in r['takes'])
    return DEPTH[i]
def ground(i, way=()):
    """Raw things and boss parts under an item."""
    rs = [r for r in BY(i) if not is_strip(r) and i not in way]
    if i in BEST or not rs: return collections.Counter({i: 1.0})
    r, out = rs[0], collections.Counter()
    for t, n in r['takes']:
        for g, m in ground(t, (*way, i)).items(): out[g] += m * n / r['gives'][1]
    return out

# --- reports

def names():
    ids = {k: {t['id'] for t in C[k]} for k in ('trades', 'stations', 'maps', 'props', 'loot')}
    def need(kind, name, who):
        if name not in ids[kind]: fault(f'{who}: no {kind[:-1]} called {name}')
    for r in RECIPES:
        need('trades', r['trade'], r['id']); need('stations', r['station'], r['id'])
        for i, _ in r['takes'] + [r['gives']]:
            if i not in ITEMS: fault(f'{r["id"]}: no item called {i}'); 
    for n in C['nodes']:
        need('trades', n['trade'], n['id']); need('loot', n['loot'], n['id'])
        for p in n['props']: need('props', p, n['id'])
    for t in ITEMS.values():
        fits = {k['id'] for k in C['classes'] if t.get('weapon') and t['weapon']['kind'] in k['weapons']}
        if t['kind'] == 'weapon' and set(t.get('classes', [])) != fits: fault(f'weapon {t["id"]}: is for {sorted(t.get("classes", []))}, and {sorted(fits)} know how to hold it')
        for k in t.get('classes', []):
            if k not in {c['id'] for c in C['classes']}: fault(f'{t["id"]}: no class called {k}')
    for x in C['exchanges']:
        need('maps', x['map'], 'exchange')
        for g in x['goods']:
            if g['item'] not in ITEMS: fault(f'exchange {x["map"]}: no item called {g["item"]}')
    for kind in ('items', 'recipes', 'nodes', 'loot'):
        for k, n in collections.Counter(t['id'] for t in C[kind]).items():
            if n > 1: fault(f'{kind}: {n} things are called {k}')
    for k, n in collections.Counter(a['word'] for a in C['affixes']).items():
        if n > 1: fault(f'affixes: {n} words are {k!r}')


def places():
    """Every node stands on some map, once all the maps are made."""
    made = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, 'maps/out/*.json'))}
    if made < {m['id'] for m in C['maps']}: return
    placed = {n[0] for p in glob.glob(os.path.join(ROOT, 'maps/out/*.json')) for n in json.load(open(p)).get('nodes', [])}
    for n in C['nodes']:
        if n['id'] not in placed: fault(f'node {n["id"]}: no map has it')

def recipes(say):
    say(f'\n{"recipe":17}{"trade":10}{"station":11}{"lv":>3}{"cost":>7}{"value":>7}{"keeps":>7}{"a min":>7}{"kg in":>7}{"kg out":>7}{"steps":>6}{"from the ground":>17}')
    for r in sorted(RECIPES, key=lambda r: (r['trade'], r['level'])):
        i, n = r['gives']
        c, v, t = cost(r), value(i) * n, ITEMS[i]
        if t['kind'] == 'key': continue
        share, minute = (v - c) / max(c, 1), (v - c) / r['seconds'] * 60
        low, high = (0.03, 0.7) if is_strip(r) or t.get('level', 0) and t['level'] <= 3 or v < 25 else (0.09, 0.45)
        cap = 45 + 9 * r['level'] if t['kind'] not in GEAR and t['kind'] != 'commodity' else 90 + 55 * r['level']
        bad = []
        if not low <= share <= high: bad.append(f'keeps {share:.0%}, outside {low:.0%} to {high:.0%}')
        if minute > cap: bad.append(f'{minute:.0f} cells a minute, above {cap}')
        if t['kind'] in GEAR and kilos(r['takes']) > 90: bad.append(f'{kilos(r["takes"]):.0f} kg of things go in')
        for b in bad: fault(f'recipe {r["id"]}: {b}')
        say(f'{r["id"]:17}{r["trade"]:10}{r["station"]:11}{r["level"]:3}{c:7}{v:7}{share:7.0%}{minute:7.0f}{kilos(r["takes"]):7.1f}{t["weight"] * n:7.1f}{depth(i):6}{labour(i) * n:13.0f} min{"  !" if bad else ""}')

def loops():
    """Nobody makes cells by turning a thing into another and back."""
    for r in RECIPES:
        for q in RECIPES:
            if r['gives'][0] in dict(map(tuple, q['takes'])) and q['gives'][0] in dict(map(tuple, r['takes'])): fault(f'loop: {r["id"]} and {q["id"]}')


def nodes(say):
    say(f'\n{"node":19}{"map":12}{"trade":10}{"lv":>3}{"a work":>8}{"a minute":>9}{"xp/min":>8}  brings')
    for n in sorted(C['nodes'], key=lambda n: n['level']):
        worth, rate = node_yield(n)
        fair = 10 + 3.1 * n['level'] + 0.15 * n['level'] ** 2
        lo, hi = 0.75 * fair, 1.45 * fair
        if not lo <= rate <= hi: fault(f'node {n["id"]}: {rate:.0f} cells a minute, outside {lo:.0f} to {hi:.0f}')
        each = n['seconds'] * n['charges'] + BETWEEN
        say(f'{n["id"]:19}{"/".join(sorted(MAP_OF[n["id"]])):12}{n["trade"]:10}{n["level"]:3}{worth:8.1f}{rate:9.1f}{n["xp"] * n["charges"] / each * 60:8.0f}  ' + ', '.join(f'{i} {c:.2f}' for i, c in mean(n['loot']).items()))


def uses(say):
    used = {i for r in RECIPES for i, _ in r['takes']}
    made = set(MADE)
    for t in ITEMS.values():
        i = t['id']
        story = f'"{i}"' in QUESTS
        source = i in made or i in BEST or i in IN_LOOT or i in SOLD or story
        end = i in used or t.get('use') or t['kind'] in GEAR or t['kind'] == 'key' or t['kind'] == 'commodity' and i in TRADED or story or i.endswith('_kit')
        if t['kind'] == 'key' and not story: say(f'waits for the story: {i}'); continue
        if not source: (say if not C['monsters'] else fault)(f'orphan: nobody makes, finds or sells {i}')
        if not end: fault(f'orphan: nobody has a use for {i}')
        if i not in TRADED and t['kind'] not in GEAR and t['kind'] != 'key' and t['tier'] < 5: say(f'only on stalls: {i}')
    lone = [i for i in ITEMS if ITEMS[i]['kind'] == 'component' and sum(i in dict(map(tuple, r['takes'])) for r in RECIPES) < 2]
    if lone: say('components with a single use: ' + ', '.join(lone))
    maker = {i: rs[0]['trade'] for i, rs in MADE.items()}
    where = {}
    for t in C['trades']:
        mine = [r for r in RECIPES if r['trade'] == t['id'] and not is_strip(r)]
        others = {maker[i] for r in mine for i, _ in r['takes'] if i in maker} - {t['id']}
        lands = {m for r in mine for i, _ in r['takes'] if i in BEST for m in MAP_OF[BEST[i][1]]}
        halls = {r['station'] for r in mine}
        say(f'{t["id"]:10} needs {", ".join(sorted(others)) or "nobody"}; raw things of {", ".join(sorted(lands)) or "nowhere"}; works at {", ".join(sorted(halls))}')
        if len(others) < 2: fault(f'trade {t["id"]}: needs only {len(others)} other trades')
        if len({m for r in mine for i, _ in r['takes'] for g in ground(i) if g in BEST for m in MAP_OF[BEST[g][1]]}) < 2: fault(f'trade {t["id"]}: lives on one map')
        levels = sorted({r['level'] for r in RECIPES if r['trade'] == t['id']} | {n['level'] for n in C['nodes'] if n['trade'] == t['id']})
        gaps = [(a, b) for a, b in zip(levels, levels[1:] + [TOP_TRADE + 1]) if b - a > 4]
        if levels and levels[0] > 1 or gaps: fault(f'trade {t["id"]}: nothing new between levels {gaps or levels[0]}')

def trades(say):
    """What each trade makes at each level, and who needs it."""
    takers = collections.defaultdict(set)
    for r in RECIPES:
        for i, _ in r['takes']: takers[i].add(r['trade'])
    for t in C['trades']:
        say(f'\n{t["name"]}')
        news = [(r['level'], r['id'], r['gives'][0]) for r in RECIPES if r['trade'] == t['id'] and ITEMS[r['gives'][0]]['kind'] != 'key'] + [(n['level'], n['id'], '') for n in C['nodes'] if n['trade'] == t['id']]
        for level, name, i in sorted(news):
            if not i: say(f'{level:4} {name:24}raw things of {", ".join(sorted(MAP_OF[name]))}'); continue
            holds = [f'{x["map"]} {Market(x).at(i) / value(i):.2f}' for x in C['exchanges'] if any(g['item'] == i for g in x['goods'])]
            needs = ['makers of ' + ', '.join(sorted(takers.get(i, ())))] * (i in takers) + ['exchanges: ' + ', '.join(holds)] * bool(holds) + ['worn by ' + (', '.join(ITEMS[i].get('classes', [])) or 'all')] * (ITEMS[i]['kind'] in GEAR) + ['used up'] * bool(ITEMS[i].get('use') or i.endswith('_kit')) + ['asked for'] * (f'"{i}"' in QUESTS)
            say(f'{level:4} {name:24}{"; ".join(needs)}')
            if not needs: fault(f'recipe {name}: nobody needs {i}')

# --- exchanges

def price(v, stock, fair): return v * min(3.0, max(0.35, ((max(fair, 1) + 4) / (max(stock, 0) + 4)) ** 0.6))

class Market:
    """The same arithmetic as `Exchange` in econ/src/market.rs."""
    ROAD = 0.45
    def __init__(self, x):
        self.goods = {g['item']: g for g in x['goods']}
        self.stock = {i: self.rest(g) for i, g in self.goods.items()}
    def rest(self, g): return round(min(g['fair'] * 3, max(g['fair'] * 0.15, g['fair'] + (g['makes'] - g['uses']) / self.ROAD)))
    def at(self, i): return price(value(i), self.stock[i], self.goods[i]['fair'])
    def pass_(self, hours):
        for i, g in self.goods.items():
            for _ in range(12):
                self.stock[i] = max(0.0, self.stock[i] + (g['makes'] - g['uses'] + (g['fair'] - self.stock[i]) * self.ROAD) * hours / 12)

WAYS = json.load(open(os.path.join(ROOT, 'maps/ways.json')))
ROUTES = {('halfway', 'tether'): ['halfway', 'lowwater', 'tether'], ('tether', 'relay'): ['tether', 'white', 'relay'], ('halfway', 'relay'): ['halfway', 'lowwater', 'tether', 'white', 'relay']}
def minutes(a, b):
    way = ROUTES.get((a, b)) or ROUTES[(b, a)][::-1]
    metres = 0.0
    for k, m in enumerate(way):
        ways, middle = WAYS[m]['ways'], [s / 2 for s in WAYS[m]['size']]
        start = ways[way[k - 1]]['arrive'] if k else middle
        end = ways[way[k + 1]]['arrive'] if k + 1 < len(way) else middle
        metres += math.dist(start, end)
    return (metres * DETOUR / WALK + 2 * COUNTER) / 60

def run(markets, a, b, i, trade=True):
    """Buys one good at `a` and sells it at `b` while each unit still pays. Returns cells, units and kilos."""
    A, B = markets[a], markets[b]
    if i not in A.goods or i not in B.goods: return 0, 0, 0
    s, t, got, n, paid = A.stock[i], B.stock[i], 0.0, 0, 0.0
    v, w = value(i), ITEMS[i]['weight']
    while s >= 1 and (n + 1) * w <= CARGO:
        buy, sell = price(v, s - 1, A.goods[i]['fair']) * (1 + FEE), price(v, t, B.goods[i]['fair']) * (1 - FEE)
        if sell - buy <= 0.05 * v or paid + buy > PURSE: break
        got += sell - buy; paid += buy; s -= 1; t += 1; n += 1
    if trade: A.stock[i], B.stock[i] = s, t
    return got, n, n * w

def runs(say):
    fresh = lambda: {x['map']: Market(x) for x in C['exchanges']}
    markets = fresh()
    if len(markets) < 2: return
    table = []
    for a in markets:
        for b in markets:
            if a == b: continue
            for i in markets[a].goods:
                got, n, kg = run(markets, a, b, i, trade=False)
                if n: table.append((got / minutes(a, b), a, b, i, got, n, kg))
    table.sort(reverse=True)
    say(f'\nTrade runs of one good, with {CARGO:.0f} kg and {PURSE:.0f} cells, and what is left when the same run follows at once')
    good = []
    for rate, a, b, i, got, n, kg in table:
        m = fresh()
        again = [run(m, a, b, i)[0] for _ in range(3)]
        for x in m.values(): x.pass_(1.0)
        hour = run(m, a, b, i)[0]
        if rate >= 12: good.append((a, b, i, again))
        if len([1 for g in good]) <= 30 and rate >= 12: say(f'  {a:8} to {b:8}{i:16}{n:4} units{kg:6.0f} kg{got:7.0f} cells{rate:6.0f} a minute   then {again[1]:.0f}, {again[2]:.0f}; an hour later {hour:.0f}')
    say(f'  {len(good)} runs pay 12 cells a minute or more. Ways: ' + ', '.join(f'{a}-{b} {minutes(a, b):.1f} min' for a, b in ROUTES))
    if len(good) < 8: fault(f'only {len(good)} trade runs pay')
    if len({(a, b) for a, b, *_ in good}) < 4: fault('the trade runs that pay go only one way')
    for a, b, i, again in good:
        if again[1] > 0.75 * again[0]: fault(f'run {a} to {b} with {i}: the second run still pays {again[1] / again[0]:.0%} of the first')
    for x, m in markets.items():
        for i in m.goods:
            if i in SOLD and m.at(i) * (1 - FEE) > SHOP_ASKS * value(i): fault(f'shop to exchange: {i} sells for more in {x} than a shop asks')
    top = table[0][0]
    if top > 150: fault(f'the best trade run pays {top:.0f} a minute')
    # A mixed cargo, and what remains when a line of traders walks the same way.
    for a, b in ROUTES:
        for a, b in ((a, b), (b, a)):
            m, line = fresh(), []
            for _ in range(6):
                room, purse, got = CARGO, PURSE, 0.0
                while True:
                    best = None
                    for i in m[a].goods:
                        if i not in m[b].goods or m[a].stock[i] < 1 or ITEMS[i]['weight'] > room: continue
                        buy, sell = price(value(i), m[a].stock[i] - 1, m[a].goods[i]['fair']) * (1 + FEE), price(value(i), m[b].stock[i], m[b].goods[i]['fair']) * (1 - FEE)
                        if buy <= purse and sell - buy > 0.05 * value(i):
                            score = (sell - buy) / (ITEMS[i]['weight'] / CARGO + buy / PURSE)
                            if best is None or score > best[0]: best = (score, i, buy, sell)
                    if not best: break
                    _, i, buy, sell = best
                    m[a].stock[i] -= 1; m[b].stock[i] += 1; room -= ITEMS[i]['weight']; purse -= buy; got += sell - buy
                line.append(got)
            say(f'  mixed cargo {a} to {b}: ' + ', '.join(f'{g:.0f}' for g in line) + f' cells, first {line[0] / minutes(a, b):.0f} a minute')
            if line[0] / minutes(a, b) > 260: fault(f'mixed cargo {a} to {b} pays {line[0] / minutes(a, b):.0f} a minute')
    m = fresh()
    for x, k in m.items():
        for r in RECIPES:
            i, n = r['gives']
            if i in k.goods and all(t in k.goods for t, _ in r['takes']):
                gain = k.at(i) * n * (1 - FEE) - sum(k.at(t) * c for t, c in r['takes']) * (1 + FEE)
                if gain / r['seconds'] * 60 > 90 + 10 * r['level']: fault(f'{r["id"]} pays {gain / r["seconds"] * 60:.0f} a minute without leaving {x}')

# --- gear and pace

def gear(say):
    say('')
    for kind in ['weapon', 'offhand', 'head', 'body', 'hands', 'feet', 'pack', 'device', 'tool']:
        for t in sorted((t for t in ITEMS.values() if t['kind'] == kind), key=lambda t: (t.get('classes', [''])[0] if kind == 'weapon' else '', t['level'])):
            w = t.get('weapon')
            line = f'{sum(w["damage"]) / 2 * w["speed"]:5.1f} a second {w["harm"]:6} {w["speed"]:.2f} x {sum(w["damage"]) / 2:5.1f} at {w["reach"]:g} m ' if w else ''
            how = 'found, sold or made' if t['id'] in MADE and t['tier'] < 5 else 'made' if t['id'] in MADE else 'found'
            say(f'{kind:8}{t["level"]:3} {t["id"]:16}{t["value"]:6}  {(t.get("classes") or [""])[0]:9}{line}' + ', '.join(f'{s} {a:+g}' for s, a in t.get('bonus', [])) + ('' if how[0] == 'f' and 'made' in how else f'  [{how}]'))
    for t in ITEMS.values():
        if t['kind'] in GEAR and t['id'] not in MADE: fault(f'gear {t["id"]}: nobody can make it')
    cards = collections.Counter(tuple(f'{s} {"+" if a > 0 else "-"}' for s, a in t.get('bonus', [])) + (t['kind'],) for t in ITEMS.values() if t['kind'] in GEAR and t['kind'] != 'weapon')
    for k, n in cards.items():
        if n > 1 and k[-1] != 'tool': fault(f'{n} pieces of {k[-1]} give the same things: {", ".join(k[:-1])}')

def kill(m):
    """Goods, cells and found gear that a creature leaves on average."""
    def look(loot):
        t = LOOT.get(loot, {})
        goods, cells, found = 0.0, sum(t.get('cells', [0, 0])) / 2, 0.0
        for r in t.get('rolls', []):
            n = r['chance'] * sum(r.get('count', [1, 1])) / 2
            if r.get('item') in ITEMS:
                if ITEMS[r['item']]['kind'] in GEAR: found += n * value(r['item'])
                else: goods += n * value(r['item'])
            if r.get('table'):
                a, b, c = look(r['table']); goods += n * a; cells += n * b; found += n * c
            if r.get('gear'):
                worth = [t['value'] for t in ITEMS.values() if t['kind'] in GEAR and t['tier'] < 5 and r['gear'][0] <= t['level'] <= r['gear'][1]]
                found += n * sum(worth) / max(1, len(worth))
        return goods, cells, found
    return look(m['loot'])
def fair_kill(level): return 3.2 + 0.55 * level + 0.02 * level * level
def worth_of(m):
    goods, cells, found = kill(m)
    return goods + cells + found * SCRAP

def fights(say):
    say(f'\n{"creature":15}{"levels":>8}{"goods":>8}{"cells":>8}{"gear":>8}{"worth":>8}{"wanted":>8}')
    for m in sorted(C['monsters'], key=lambda m: m['level']):
        if not m['xp']: continue
        level = sum(m['level']) / 2
        (goods, cells, found), worth, want = kill(m), worth_of(m), fair_kill(level)
        boss = m['brain'] == 'boss'
        if not boss and m['brain'] != 'swarm' and not 0.45 * want <= worth <= 2 * want: fault(f'creature {m["id"]}: leaves {worth:.0f} cells of things, wanted about {want:.0f}')
        say(f'{m["id"]:15}{m["level"][0]:5}-{m["level"][1]:<2}{goods:8.1f}{cells:8.1f}{found:8.1f}{worth:8.1f}' + ('    boss' if boss else f'{want:8.1f}'))

def ways_to_earn(level):
    """Value a minute, while at it: gathering what the level allows, and fighting."""
    trade = max(1, level * 0.6)
    best = sorted((node_yield(n)[1] for n in C['nodes'] if n['level'] <= trade + 0.5), reverse=True)[:4]
    foes = [worth_of(m) for m in C['monsters'] if m['xp'] and m['brain'] not in ('boss', 'swarm') and m['level'][0] <= level <= m['level'][1]]
    fight = KILLS * (sum(foes) / len(foes) if foes else fair_kill(level))
    return sum(best) / len(best), fight
def income(level):
    """Cells a minute of play, half of it gathering and half of it fighting."""
    return sum(ways_to_earn(level)) / 2 * KEPT * ENGAGED

def pace(say):
    say(f'\n{"level":>6}{"cells a minute":>16}{"a piece of gear":>17}{"minutes":>9}')
    for l in (1, 4, 7, 10, 14, 18, 22, 26, 30):
        near = [t['value'] for t in ITEMS.values() if t['kind'] in GEAR - {'tool'} and t['tier'] < 5 and abs(t['level'] - l) <= 2]
        if near: say(f'{l:6}{income(l):16.1f}{sum(near) / len(near):17.0f}{sum(near) / len(near) / income(l):9.0f}')
    first = 30 / income(1)
    say(f'first 30 cells: {first:.0f} minutes')
    if not 6 <= first <= 12: fault(f'the first 30 cells take {first:.0f} minutes')
    ten = [t['value'] for t in ITEMS.values() if t['kind'] in GEAR - {'tool'} and 9 <= t['level'] <= 11]
    hour = sum(ten) / len(ten) / income(10)
    if not 40 <= hour <= 80: fault(f'a piece of level 10 gear takes {hour:.0f} minutes')
    for t in ITEMS.values():
        if t['kind'] != 'commodity' or t['tier'] < 4: continue
        made = labour(t['id']) / ENGAGED / 60
        say(f'{t["id"]:14}{t["value"]:6} cells, {made:5.1f} hours of play from the ground, {sum(ground(t["id"]).values()):5.0f} raw things')
        if t['id'] == 'refrigerator' and not 9 <= made <= 40: fault(f'a refrigerator takes {made:.0f} hours of play')
    say('under a refrigerator: ' + ', '.join(f'{i} {n:.0f}' for i, n in ground('refrigerator').most_common()))

MAPS = {os.path.basename(p)[:-5]: json.load(open(p)) for p in glob.glob(os.path.join(ROOT, 'maps/out/*.json'))}
STANDS = {n[0]: (m, n[1], n[2]) for m, d in MAPS.items() for n in d['npcs']}
HOLDS = [x['map'] for x in C['exchanges']]

def walk(a, b):
    """Minutes on foot between two points (map, x, y), by the shortest way through the maps."""
    first, queue, seen = (a[0], a[1], a[2]), [(0.0, 0, a)], set()
    count = 0
    while queue:
        far, _, (m, x, y) = heapq.heappop(queue)
        if m == b[0] and (x, y) == (b[1], b[2]): return far * DETOUR / WALK / 60
        if (m, x, y) in seen: continue
        seen.add((m, x, y))
        if m == b[0]: count += 1; heapq.heappush(queue, (far + math.dist((x, y), b[1:]), count, b))
        for to, way in WAYS[m]['ways'].items():
            if to in WAYS and m in WAYS[to]['ways']: count += 1; heapq.heappush(queue, (far + math.dist((x, y), way['arrive']), count, (to, *WAYS[to]['ways'][m]['arrive'])))
    return math.inf

def spot(m, name=''):
    """Middle of a named place, or of the map."""
    for p in MAPS[m]['places']:
        if p['name'] == name: x, y, w, h = p['area']; return m, x + w / 2, y + h / 2
    return m, MAPS[m]['w'] / 2, MAPS[m]['h'] / 2

def nearest(a, places): return min(places, key=lambda b: walk(a, b))

def on_sale(i, n, m):
    """Cells that some of a thing cost in a hold, at its exchange at rest or in a shop."""
    found = [math.ceil(value(i) * SHOP_ASKS) * n for x in C['npcs'] if i in x.get('sells', []) and STANDS.get(x['id'], ('',))[0] == m]
    for x in C['exchanges']:
        h = Market(x)
        if x['map'] == m and i in h.goods and h.stock[i] >= n: found.append(math.ceil(area(h.goods[i], h.stock[i] - n, h.stock[i]) * (1 + FEE)))
    return min(found, default=math.inf)

def fetches(i, n, m):
    """Cells that some of a thing bring at the exchange of a hold."""
    return max((area(h.goods[i], h.stock[i], h.stock[i] + n) * (1 - FEE) for x in C['exchanges'] if x['map'] == m for h in [Market(x)] if i in h.goods), default=0.0)

def jobs(say):
    """Jobs outside the story: what the asked things cost, and what an hour of the job brings."""
    starts, takes = {}, collections.defaultdict(collections.Counter)
    for n in C['npcs']:
        for page in n.get('talk', []):
            for a in page.get('answers', []):
                deeds = [d for d in a.get('deeds', []) if isinstance(d, dict)]
                for d in deeds:
                    if 'start' in d: starts[d['start']] = n['id']
                    if 'advance' in d:
                        for t in deeds:
                            if 'take' in t: takes[d['advance']][t['take'][0]] = max(takes[d['advance']][t['take'][0]], t['take'][1])
    say(f'\n{"job":16}{"level":>5}{"again":>6}{"cells":>7}{"things":>7}  {"asked":22}{"cost here":>10}{"cheapest":>9}{"sold":>6}{"walk":>6}{"work":>6}  {"an hour, bought":>15}{"own work":>9}{"gather":>8}{"fight":>7}')
    for q in sorted((q for q in C['quests'] if q['act'] == 'work'), key=lambda q: (not q.get('again'), q['level'])):
        at = here = STANDS[starts[q['id']]]
        far = work = fetch = 0.0
        asked = collections.Counter()
        for s in q['steps']:
            kind, what = next(iter(s['goal'].items()))
            to = at
            if kind == 'talk': to = STANDS[what]
            elif kind in ('touch', 'reach', 'listen'): to = spot(*what)
            elif kind == 'slay': to = nearest(at, [(m, w['area'][0] + w['area'][2] / 2, w['area'][1] + w['area'][3] / 2) for m in MAPS for w in MAPS[m]['spawns'] if w['monster'] == what[0]]); work += what[1] / KILLS
            elif kind == 'hold':
                asked[what[0]] = what[1]
                lies = [(m, x, y) for m in MAPS for k, x, y in MAPS[m]['nodes'] if k == BEST.get(what[0], ('', ''))[1]]
                if lies: fetch += 2 * walk(at, nearest(at, lies))
            far += walk(at, to); at = to
        given = takes[q['id']]
        kept = [i for i in asked if not given[i]]
        pays, things = q.get('cells', 0), sum(value(i) * n for i, n in q.get('gives', []))
        hold = here[0] if here[0] in HOLDS else ''
        cost = sum(on_sale(i, n, hold) for i, n in given.items()) if hold else math.inf if given else 0.0
        least = sum(min(on_sale(i, n, m) for m in HOLDS) for i, n in given.items())
        sold = sum(fetches(i, n, hold) or max(fetches(i, n, m) for m in HOLDS) for i, n in given.items())
        own = sum(labour(i) * n for i, n in given.items())
        inside = all(s.get('map', here[0]) == here[0] or next(iter(s['goal'])) == 'hold' for s in q['steps'])
        minutes_ = far + work + 0.5
        bought = (pays + things - cost) / (minutes_ + COUNTER / 60) * 60
        mine = (pays + things) / (minutes_ + own + fetch) * 60
        gather, fight = (60 * KEPT * c for c in ways_to_earn(q['level']))
        num = lambda c: f'{c:.0f}' if c < math.inf else '-'
        say(f'{q["id"]:16}{q["level"]:5}{q.get("again", 0) or "once":>6}{pays:7}{things:7}  {" ".join(f"{n} {i}" + ("" if given[i] else " (kept)") for i, n in asked.items()):22}{num(cost):>10}{num(least):>9}{num(sold):>6}{far + fetch:6.1f}{work + own:6.1f}  {num(bought) if cost < math.inf else "-":>15}{mine:9.0f}{gather:8.0f}{fight:7.0f}')
        if q.get('again') and inside and cost < pays + things: fault(f'job {q["id"]}: pays {pays + things} for what costs {cost:.0f} in the same hold')
        if kept and q.get('again'): fault(f'job {q["id"]}: asks for {", ".join(kept)} and leaves it with whoever brought it')
        if given and pays + things < sold: fault(f'job {q["id"]}: pays {pays + things} for what an exchange buys for {sold:.0f}')

# --- hands: a week of a server, second by second

def number_in(path, name, usual=None):
    found = re.search(rf'const {name}: \w+ = ([\d.]+)', open(os.path.join(ROOT, path)).read())
    return float(found.group(1)) if found else usual
HAND_FEE = number_in('rules/src/numbers.rs', 'HAND_FEE', FEE)      # what an exchange adds when a hand buys
PACE = number_in('rules/src/numbers.rs', 'HAND_PACE')
EASY, BENEATH, SCRAPS = (number_in('rules/src/numbers.rs', n) for n in ('EASY', 'BENEATH', 'SCRAPS'))
def finds(level, prey):
    """Share that a hand finds with prey of a level, as `numbers::hand_finds`."""
    return 1 - (1 - SCRAPS) * min(1.0, max(0.0, (level - prey - EASY) / (BENEATH - EASY)))
SHOP_PAYS = 0.3       # share of the value that a shop gives for goods
HOURS_HAND = 8.0      # hours a day that hands work, and that a person plays
HOURS_PERSON = 2.0
LURK = 10.0           # fights an hour that come to a person who gathers
FALL = 60.0           # seconds from a fall until it walks again
IN_A_ROW = 3          # falls in one round that end the work of a hand
FETCH = 0.35          # share of the worth of what creatures leave that a sale brings
LEFT = 0.625          # share of the goods in the bag after a fall
CELL = 0.72 * value('warm_cell')      # what a person gets for a warm cell
SEEDS, DAYS = (1,), 4
# An hour at work of one hand, as `what_hands_earn` in world/src/trial.rs measures it:
# (work, map, level) -> creatures whose loot falls to it, falls, and cells paid for charge, mending and bandages
HOUR = {
    ('gather', 'verge', 1): (22.8, 0.0, 32, 3, 0),
    ('gather', 'verge', 5): (39.9, 0.0, 50, 5, 0),
    ('gather', 'verge', 10): (75.6, 0.0, 28, 5, 0),
    ('gather', 'verge', 15): (93.9, 0.0, 31, 18, 0),
    ('gather', 'verge', 20): (107.4, 0.0, 29, 19, 0),
    ('gather', 'cinder', 5): (51.3, 0.0, 122, 6, 38),
    ('gather', 'cinder', 10): (32.4, 0.0, 36, 9, 0),
    ('gather', 'cinder', 15): (108.6, 0.0, 104, 17, 0),
    ('gather', 'cinder', 20): (116.5, 0.0, 106, 15, 0),
    ('gather', 'lowwater', 10): (0.1, 0.0, 0, 0, 0),
    ('gather', 'lowwater', 15): (26.4, 0.1, 215, 17, 56),
    ('gather', 'lowwater', 20): (38.6, 0.0, 274, 19, 8),
    ('gather', 'fulfilment', 15): (129.9, 0.1, 114, 15, 34),
    ('gather', 'fulfilment', 20): (166.9, 0.1, 132, 10, 7),
    ('gather', 'white', 20): (1.4, 0.1, 10, 9, 43),
    ('hunt', 'verge', 1): (282.6, 0.0, 102, 12, 50),
    ('hunt', 'verge', 5): (341.5, 0.0, 325, 15, 2),
    ('hunt', 'verge', 10): (275.2, 0.1, 278, 13, 3),
    ('hunt', 'verge', 15): (630.0, 0.0, 224, 28, 0),
    ('hunt', 'verge', 20): (767.5, 0.0, 181, 30, 9),
    ('hunt', 'cinder', 5): (75.1, 0.0, 195, 8, 72),
    ('hunt', 'cinder', 10): (206.9, 0.3, 233, 18, 60),
    ('hunt', 'cinder', 15): (287.3, 0.4, 179, 27, 44),
    ('hunt', 'cinder', 20): (365.9, 0.4, 216, 40, 12),
    ('hunt', 'lowwater', 10): (40.7, 2.7, 202, 14, 287),
    ('hunt', 'lowwater', 15): (109.8, 2.1, 470, 52, 400),
    ('hunt', 'lowwater', 20): (140.1, 0.9, 556, 57, 238),
    ('hunt', 'fulfilment', 15): (159.8, 1.3, 136, 32, 101),
    ('hunt', 'fulfilment', 20): (178.0, 0.7, 145, 39, 101),
    ('hunt', 'white', 20): (18.3, 1.6, 263, 49, 65),
}
def hour_of(work, m, level):
    rows = {l: v for (w, at, l), v in HOUR.items() if (w, at) == (work, m)}
    return rows[min(rows, key=lambda l: (abs(l - level), l))] if rows else None
CARRIES = {'lookout': [(1, 49), (10, 55), (20, 49), (30, 62)], 'fitter': [(1, 54), (5, 61), (10, 76), (15, 79), (20, 88), (25, 108), (30, 119)], 'porter': [(1, 89), (5, 128), (10, 175), (15, 238), (20, 252), (25, 276), (30, 292)], 'person': [(1, 48), (10, 65), (20, 85), (30, 120)]}
GROUNDS = [('halfway', ['verge']), ('halfway', ['verge', 'cinder']), ('halfway', ['lowwater']), ('tether', ['lowwater']), ('tether', ['fulfilment']), ('tether', ['white']), ('relay', ['white']), ('relay', ['glasswood']), ('relay', ['glasswood', 'choir'])]
STATIONS = {'furnace': ['halfway'], 'anvil': ['halfway'], 'still': ['tether'], 'loom': ['tether'], 'cold_bench': ['tether'], 'bench_fine': ['relay']}

def between(table, level):
    for (a, x), (b, y) in zip(table, table[1:]):
        if a <= level <= b: return x + (y - x) * (level - a) / (b - a)
    return table[-1][1]

def metres(way):
    total = 0.0
    for k, m in enumerate(way):
        ways, middle = WAYS[m]['ways'], [s / 2 for s in WAYS[m]['size']]
        total += math.dist(ways[way[k - 1]]['arrive'] if k else middle, ways[way[k + 1]]['arrive'] if k + 1 < len(way) else middle)
    return total * DETOUR

def area(good, low, high):
    """Sum of the prices of the units between two stocks."""
    f, v = good['fair'] + 4.0, value(good['item'])
    a, b = low + 3.5, high + 3.5
    dear, cheap = f * 3.0 ** (-1 / 0.6), f * 0.35 ** (-1 / 0.6)
    total = 0.0
    if a < dear: total += 3.0 * (min(b, dear) - a)
    if b > cheap: total += 0.35 * (b - max(a, cheap))
    a, b = max(a, dear), min(b, cheap)
    if b > a: total += f ** 0.6 * (b ** 0.4 - a ** 0.4) / 0.4
    return v * total

class Hold(Market):
    def __init__(self, x):
        super().__init__(x)
        self.when, self.sums = {i: 0.0 for i in self.goods}, collections.Counter()
    def look(self, i, now):
        """Stock of a good now, in the five-minute steps of the exchange."""
        steps = int((now - self.when[i]) // 300)
        if steps > 0:
            g = self.goods[i]
            rest = g['fair'] + (g['makes'] - g['uses']) / self.ROAD
            self.stock[i] = rest + (self.stock[i] - rest) * (1 - self.ROAD / 12) ** steps
            self.when[i] += steps * 300
        return self.stock[i]
    def sell(self, i, n, now, trade=True):
        """Cells for some of a good: the exchange first, a shop for what it does not take."""
        got = 0.0
        if i in self.goods:
            g, s = self.goods[i], self.look(i, now)
            m = max(0.0, min(n, 6 * g['fair'] + 20 - s))
            got, n = area(g, s, s + m) * (1 - FEE), n - m
            if trade: self.stock[i] = s + m
        return got + n * value(i) * SHOP_PAYS
    def buy(self, i, n, now, trade=True):
        if i not in self.goods: return None
        s = self.look(i, now)
        if s - n < 0: return None
        if trade: self.stock[i] = s - n
        return area(self.goods[i], s - n, s)

class Server:
    def __init__(self, seed=1):
        self.dice = random.Random(seed)
        self.holds = {x['map']: Hold(x) for x in C['exchanges']}
        kinds = {n['id']: n for n in C['nodes']}
        self.nodes = {}
        for path in glob.glob(os.path.join(ROOT, 'maps/out/*.json')):
            self.nodes[os.path.basename(path)[:-5]] = [[kinds[k], x, y, kinds[k]['charges'], 0.0] for k, x, y in json.load(open(path)).get('nodes', [])]
        self.levels = {m['id']: m['level'][0] for m in C['maps']}
        self.queue, self.count = [], 0
        self.empty = self.found = 0
    def wake(self, when, who):
        self.count += 1
        heapq.heappush(self.queue, (when, self.count, who))

LOOTS = {n['loot']: list(mean(n['loot']).items()) for n in C['nodes']}
MONSTERS = {m['id']: m for m in C['monsters']}
MAP_LEVEL = {m['id']: m['level'] for m in C['maps']}

def foes_of(m):
    """Share of each creature and level among those that one meets on a map, without bosses."""
    often = collections.Counter()
    for w in MAPS[m]['spawns']:
        foe, span = MONSTERS[w['monster']], w.get('level') or MAP_LEVEL[m]
        if foe['brain'] == 'boss': continue
        low = min(foe['level'][1], max(foe['level'][0], span[0]))
        high = min(foe['level'][1], max(low, span[1]))
        for level in range(low, high + 1): often[w['monster'], level] += w['count'] / w['respawn'] / (high - low + 1)
    return {k: v / sum(often.values()) for k, v in often.items()}
FOES = {m: foes_of(m) for m in MAPS}

class Worker:
    """A person or a hand who gathers, makes things or carries for some hours of each day."""
    def __init__(self, does, level, hand=False, starts=18.0, hours=None, pace=None, fee=None, find=None):
        self.does, self.level, self.hand, self.starts = does, level, hand, starts
        self.trade = max(1, round(level * 0.6))
        self.hours = hours or (HOURS_HAND if hand else HOURS_PERSON * ENGAGED)
        self.pace = (pace or PACE) if hand else 1.0
        self.find = 1.0 if find is None else find
        self.fee = 1 + ((HAND_FEE if fee is None else fee) if hand else FEE)
        self.model = {'carry': 'porter', 'hunt': 'lookout'}.get(does, 'fitter') if hand else 'person'
        self.room = between(CARRIES[self.model], level)
        self.purse = 60.0 * level
        self.net, self.parts, self.works = 0.0, collections.Counter(), 0
        tools = [t for t in ITEMS.values() if t['kind'] == 'tool' and t['level'] <= level]
        self.tool = max(tools, key=lambda t: t['level'])
        self.more = dict(map(tuple, self.tool['bonus'])).get('yield', 0) + (0.4 if self.model == 'fitter' and level >= 5 else 0)
        self.at, self.end, self.bag, self.spot, self.over = None, 0.0, {}, None, False
        self.set = 9 * 0.6 * (5.7 * level * level + 14)      # value of what it wears
        self.rates, self.ground = hour_of('gather', 'lowwater', level), 'lowwater'      # for whoever travels between holds
        self.floor = max(0.0, -sum(self.running(3600, 0.5).values())) / 3600 if hand else 0.05      # below this it stays in the hold
        self.known = [r for r in RECIPES if r['level'] <= self.trade and ITEMS[r['gives'][0]]['kind'] not in {*GEAR, 'key'}]

    def earn(self, **parts):
        for k, cells in parts.items(): self.net += cells; self.parts[k] += cells

    def step(self, server, now):
        if self.over:
            self.over = False
            return math.ceil((now - self.starts * 3600) / 86400) * 86400 + self.starts * 3600 - now
        if now >= self.end:
            if self.end and self.at is None:
                start = (math.floor((self.end - 1 - self.starts * 3600) / 86400) + 1) * 86400 + self.starts * 3600
                self.end = 0.0
                if start > now: return start - now
            if not self.end: self.end = now + self.hours * 3600
        if self.does == 'gather': return self.gather(server, now)
        after, road = {'make': self.make, 'carry': self.carry, 'hunt': self.hunt}[self.does](server, now)
        if road: self.earn(**self.running(road, 0.5))
        return after

    def running(self, seconds, often=1.0):
        """What some seconds outside bring and cost, without the goods."""
        h = seconds / 3600 * often
        if not self.hand:
            return {'fights': h * LURK * fair_kill(self.level) * 0.5, 'wear': -h * LURK * 0.043 * 0.01 * self.set, 'medicine': -h * LURK * 0.15 * (4 + self.level)}
        slain, _, charge, mending, bandages = self.rates
        leaves = sum(share * fair_kill(level) * finds(self.level, level) for (_, level), share in FOES[self.ground].items())
        return {'fights': h * slain * leaves * FETCH * self.find, 'wear': -h * mending, 'medicine': -h * bandages, 'charge': -h * charge}

    def falls(self, server, seconds):
        """Falls of a hand in some seconds outside. Enough of them end its work for the day."""
        if not self.hand: return 0
        n, t = 0, server.dice.expovariate(max(0.01, self.rates[1]))
        while t < seconds / 3600 and n < IN_A_ROW: n += 1; t += server.dice.expovariate(max(0.01, self.rates[1]))
        if n == IN_A_ROW: self.end = 0.0; self.over = True
        return n

    def gather(self, server, now):
        if self.at is None: return self.set_out(server, now)
        hold, way = self.at
        full = kilos(self.bag.items()) >= self.room
        if full or now >= self.end - self.back or now > self.until: return self.home(server, now)
        if self.spot and self.spot[3] > 0:
            n = self.spot[0]
            self.spot[3] -= 1
            if self.spot[3] == 0: self.spot[4] = now + n['respawn']
            for i, c in LOOTS[n['loot']]: self.bag[i] = self.bag.get(i, 0) + c * (1 + self.more)
            self.works += 1
            return self.work(n)
        best, wait = None, None
        for t in server.nodes[way[-1]]:
            if t[0]['level'] > self.trade: continue
            if t[3] == 0 and t[4] <= now: t[3] = t[0]['charges']
            if t[3] == 0: wait = min(wait or 1e18, t[4]); continue
            far = math.hypot(t[1] - self.spot[1], t[2] - self.spot[2]) if self.spot else 30.0
            score = self.worth[t[0]['id']] * t[3] / (far * DETOUR / WALK + self.work(t[0]) * t[3])
            if best is None or score > best[0]: best = (score, t, far)
        if best:
            self.spot, server.found = best[1], server.found + 1
            return best[2] * DETOUR / WALK + self.work(best[1][0]) + 1.0
        server.empty += 1
        if wait is None or wait - now > 90 or self.waited > 180: return self.home(server, now)
        self.waited += 5 + wait - now
        return 5 + wait - now

    def work(self, n): return n['seconds'] * (1 - 0.03 * max(0, self.trade - n['level'])) * self.pace

    def prices(self, server, hold, way, now):
        """Cells that a work of each kind of node brings here."""
        h, out = server.holds[hold], {}
        for kind in {t[0]['id']: t[0] for t in server.nodes[way[-1]] if t[0]['level'] <= self.trade}.values():
            out[kind['id']] = sum(h.sell(i, 12, now, trade=False) / 12 * c for i, c in LOOTS[kind['loot']]) * (1 + self.more)
        return out

    def set_out(self, server, now):
        best = None
        for hold, way in GROUNDS:
            if server.levels[way[-1]] > self.level or self.hand and not hour_of('gather', way[-1], self.level): continue
            worth = self.prices(server, hold, way, now)
            open_ = [t for t in server.nodes[way[-1]] if t[0]['id'] in worth and (t[3] or t[4] <= now + 120)]
            if not open_: continue
            size = WAYS[way[-1]]['size']
            walk = 0.7 * math.sqrt(size[0] * size[1] / len(open_)) * DETOUR / WALK
            rates = sorted((worth[t[0]['id']] * t[0]['charges'] / (self.work(t[0]) * t[0]['charges'] + walk) for t in open_), reverse=True)
            rate = sum(rates[:max(3, len(rates) // 2)]) / len(rates[:max(3, len(rates) // 2)])
            road = metres([hold, *way]) / WALK
            rate *= 2400 / (2400 + 2 * road + COUNTER) * server.dice.uniform(0.85, 1.15)
            if self.hand: rate *= LEFT ** hour_of('gather', way[-1], self.level)[1]
            if best is None or rate > best[0]: best = (rate, hold, way, worth, road)
        if not best: return 1800.0
        _, hold, way, self.worth, road = best
        if self.hand: self.rates, self.ground = hour_of('gather', way[-1], self.level), way[-1]
        self.at, self.spot, self.bag, self.waited = (hold, way), None, {}, 0.0
        self.back, self.left_at, self.until = road, now, now + road + 3600
        return road

    def home(self, server, now):
        hold = self.at[0]
        away = now - self.left_at + self.back
        extra = 0.0
        fell = self.falls(server, away)
        for i in self.bag: self.bag[i] *= LEFT ** fell
        extra = fell * (FALL + self.back)
        self.earn(goods=sum(server.holds[hold].sell(i, n, now) for i, n in self.bag.items()), wear=-self.works * 0.0012 * 0.416 * self.tool['value'])
        self.works = 0
        self.earn(**self.running(away + extra))
        self.at, self.spot = None, None
        return self.back + COUNTER + extra

    def make(self, server, now):
        """The best batch: things of one hold, a station, and the hold that pays most."""
        best, H = None, server.holds
        for r in self.known:
            i, each = r['gives']
            seconds = r['seconds'] * (1 - 0.03 * max(0, self.trade - r['level']))
            for a in H:
                if any(j not in H[a].goods for j, _ in r['takes']): continue
                for n in (3, 8, 20, 45):
                    if kilos(r['takes']) * n > self.room: break
                    costs = [H[a].buy(j, c * n, now, False) for j, c in r['takes']]
                    if None in costs or sum(costs) * self.fee > self.purse: break
                    pays = sum(costs) * self.fee
                    if max(h.sell(i, each * n, now, False) for h in H.values()) <= pays: break
                    for b in STATIONS.get(r['station'], H):
                        for c in H:
                            road = (minutes(a, b) * 60 if a != b else COUNTER) + (minutes(b, c) * 60 if b != c else COUNTER)
                            rate = (H[c].sell(i, each * n, now, False) - pays) / (road + seconds * n)
                            if best is None or rate > best[0]: best = (rate, r, n, a, c, road + seconds * n, road)
        if not best or best[0] <= self.floor: return 900.0, 0.0
        _, r, n, a, c, after, road = best
        spent = sum(H[a].buy(j, k * n, now) for j, k in r['takes']) * self.fee
        self.earn(goods=H[c].sell(r['gives'][0], r['gives'][1] * n, now) - spent)
        return after, road

    def carry(self, server, now):
        """The best mixed cargo from any hold to any other."""
        best, H = None, server.holds
        for a in H:
            for b in H:
                if a == b: continue
                room, purse, gain, load = self.room, self.purse, 0.0, []
                gaps = {i: H[b].sell(i, 1, now, False) - (H[a].buy(i, 1, now, False) or 1e9) * self.fee for i in H[a].goods if i in H[b].goods}
                for i in sorted((i for i in gaps if gaps[i] > 0), key=lambda i: -gaps[i] / (ITEMS[i]['weight'] / self.room + value(i) / self.purse)):
                    top = (0.0, 0, 0.0)
                    for n in (1, 2, 3, 5, 8, 12, 18, 27, 40, 60, 90):
                        pays = H[a].buy(i, n, now, False)
                        if n * ITEMS[i]['weight'] > room or pays is None or pays * self.fee > purse: break
                        pays *= self.fee
                        top = max(top, (H[b].sell(i, n, now, False) - pays, n, pays))
                    if top[1] and top[0] > 0.04 * top[2]: gain += top[0]; load.append((i, top[1])); room -= top[1] * ITEMS[i]['weight']; purse -= top[2]
                rate = gain / (minutes(a, b) * 60)
                if load and (best is None or rate > best[0]): best = (rate, a, b, load)
        if not best or best[0] <= self.floor: return 900.0, 0.0
        _, a, b, load = best
        road = minutes(a, b) * 60 * 1.3        # some of the way to the next cargo is empty
        fell = self.falls(server, road * 0.5)
        kept = lambda i: LEFT ** fell if ITEMS[i]['kind'] in ('material', 'component') else 1.0
        self.earn(goods=sum(H[b].sell(i, n * kept(i), now) - H[a].buy(i, n, now) * self.fee for i, n in load))
        return road + FALL * fell, road

    def hunt(self, server, now):
        """A round among the creatures of a map. A person goes where they have two levels to spare."""
        best = None
        for hold, way in GROUNDS:
            rates = hour_of('hunt', way[-1], self.level) if self.hand else (60.0 * KILLS, 0.0, 0.0, 0.0, 0.0)
            if not rates or server.levels[way[-1]] > max(1, self.level - 2 * (not self.hand)): continue
            goods, sure = collections.Counter(), 0.0
            for (m, level), share in FOES[way[-1]].items():
                find = self.find * finds(self.level, level) if self.hand else 1.0
                for i, c in mean(m_loot(m)).items(): goods[i] += c * share * find
                sure += share * find * (sum(LOOT[m_loot(m)].get('cells', [0, 0])) / 2 + kill(MONSTERS[m])[2] * SCRAP)
            found = goods.pop('warm_cell', 0) * CELL + goods.pop('bandage', 0) * value('bandage')
            if not self.hand: sure += found      # a hand uses what it finds, and `HOUR` holds what it buys besides
            goods = {i: c for i, c in goods.items() if ITEMS[i]['kind'] not in GEAR}
            n = min(rates[0] * 0.75, (self.room - 5) * 0.6 / max(0.05, kilos(goods.items())))
            seconds = 2 * metres([hold, *way]) / WALK + COUNTER + 3600 * n / max(1.0, rates[0])
            rate = (n * sure + sum(server.holds[hold].sell(i, n * c, now, False) for i, c in goods.items())) / seconds * LEFT ** rates[1]
            if best is None or rate > best[0]: best = (rate, hold, n, sure, goods, seconds, rates, way[-1])
        if not best: return 1800.0, 0.0
        _, hold, n, sure, goods, seconds, self.rates, self.ground = best
        fell = self.falls(server, seconds)
        self.earn(fights=n * sure, goods=sum(server.holds[hold].sell(i, n * c * LEFT ** fell, now) for i, c in goods.items()))
        costs = self.running(seconds, 1.0 if self.hand else n * 3600 / seconds / LURK)
        self.earn(**{k: v for k, v in costs.items() if k != 'fights'})
        return seconds + fell * FALL * 2, 0.0

def m_loot(m): return MONSTERS[m]['loot']

def week(accounts, crew=('gather',) * 3, guests=(), days=DAYS, hours=None, pace=None, fee=None, find=None, seed=1):
    """Accounts are levels. Each has a person and a crew of hands, and guests are people without hands."""
    server, dice = Server(seed), random.Random(seed)
    trades = ['gather', 'make', 'carry', 'hunt']
    people, hands = [], []
    for k, level in enumerate(accounts):
        people.append(Worker(trades[k % 4], level, starts=dice.uniform(17, 22)))
        start = dice.uniform(0, 24)
        hands += [Worker(does, level, True, start + 0.05 * j, hours, pace, fee, find) for j, does in enumerate(crew)]
    guests = [Worker(does, level, starts=dice.uniform(17, 22)) for does, level in guests]
    for w in people + hands + guests: server.wake(w.starts * 3600, w)
    seen = collections.defaultdict(list)
    queue_end = days * 86400
    marks = [queue_end - 86400 + h * 3600 for h in range(24)]
    while server.queue and server.queue[0][0] < queue_end:
        when, _, who = heapq.heappop(server.queue)
        while marks and when >= marks[0]:
            for m, h in server.holds.items():
                for i in h.goods: h.look(i, marks[0]); seen[m, i].append(h.at(i) / value(i))
            marks.pop(0)
        after = who.step(server, when)
        if after is not None: server.wake(when + max(after, 1.0), who)
    return server, people, hands, guests, {k: sum(v) / len(v) for k, v in seen.items() if v}

def middle(numbers):
    numbers = list(numbers)
    return sum(numbers) / len(numbers) if numbers else 0.0

def hands(only=''):
    TRADES = ('gather', 'make', 'carry', 'hunt')
    if not only: print('\nOne account alone on a server: cells a day from three hands that gather eight hours, and from its person in two')
    for level in (5, 10, 15, 20, 28) if not only else ():
        crew, person, parts = [], [], collections.Counter()
        for seed in SEEDS:
            _, p, h, _, _ = week([level], seed=seed)
            crew.append(sum(w.net for w in h) / DAYS); person.append(p[0].net / DAYS)
            for w in h: parts.update(w.parts)
        print(f'  level {level:2}  hands {middle(crew):7,.0f}   person {middle(person):6,.0f}   ' + '  '.join(f'{k} {v / DAYS / len(SEEDS):,.0f}' for k, v in parts.items()))
    levels, guests = [5, 10, 15, 20, 25] * 4, [(d, l) for l in (5, 10, 15, 20) for d in TRADES]
    raw = {t['id'] for t in ITEMS.values() if t['kind'] == 'material'}
    print(f'\nTwenty accounts of level 5 to 25 and sixteen people without hands, {DAYS} days.')
    print(f'{"":44}{"crew a day at":>29}   {"a person an hour":>33}  {"raw goods":>16}  {"nodes":>6}')
    print(f'{"three hands of each account":44}' + ''.join(f'{l:>9}' for l in (5, 10, 20)) + '   ' + ''.join(f'{d:>8}' for d in TRADES) + f'  {"price":>8}{"lowest":>8}  {"empty":>6}')
    rows = {'nobody has hands': {'crew': ()}, 'gather': {}, 'gather, day and night': {'hours': 23.9}, 'gather, make, carry': {'crew': TRADES[:3]}, 'two gather, one carries': {'crew': ('gather', 'gather', 'carry')},
            'hunt': {'crew': ('hunt',) * 3}, 'gather, hunt, carry': {'crew': ('gather', 'hunt', 'carry')}}
    for find in (0.8, 0.7, 0.6): rows[f'hunt, and find {find:.0%}'] = {'crew': ('hunt',) * 3, 'find': find}
    for fee in (0.35, 0.15):
        rows[f'one of three carries, buys at +{fee:.0%}'] = {'crew': ('gather', 'gather', 'carry'), 'fee': fee}
        rows[f'gather, make, carry, buys at +{fee:.0%}'] = {'crew': TRADES[:3], 'fee': fee}
    for name, how in rows.items():
        if only != name and (only in rows or only not in name): continue
        crews, people, prices, low, empty = collections.defaultdict(list), collections.defaultdict(list), [], [], []
        for seed in SEEDS:
            server, p, h, g, seen = week(levels, guests=guests, seed=seed, **how)
            for w in h: crews[w.level].append(3 * w.net / DAYS)
            for w in p + g: people[w.does].append(w.net / DAYS / HOURS_PERSON)
            of = [v for k, v in seen.items() if k[1] in raw]
            prices += of; low.append(min(of)); empty.append(server.empty)
        print(f'{name:44}' + ''.join(f'{middle(crews[l]):9,.0f}' for l in (5, 10, 20)) + '   ' + ''.join(f'{middle(people[d]):8,.0f}' for d in TRADES) + f'  {middle(prices):8.2f}{middle(low):8.2f}  {middle(empty):6.0f}', flush=True)

def trader(level, hand, fee, towns, days=DAYS):
    """Cells an hour of one trader alone, eight hours a day, who always takes the cargo that pays best and waits when none does. Without falls."""
    server, w = Server(), Worker('carry', level, hand, 9.0, HOURS_HAND, None, fee)
    w.rates, w.floor = (0.0,) * 5, 0.02
    server.holds = {m: h for m, h in server.holds.items() if m in towns}
    server.wake(w.starts * 3600, w)
    while server.queue and server.queue[0][0] < days * 86400:
        when, _, _ = heapq.heappop(server.queue)
        server.wake(when + max(1.0, w.step(server, when)), w)
    return w.net / days / HOURS_HAND

def towns():
    fees = (0.35, 0.3, 0.25, 0.2, 0.15, FEE)
    print(f'\nCells an hour of trade, eight hours a day, and of a hand that gathers\n{"level":>5}  {"between":26}' + ''.join(f'{f"+{f:.0%}":>7}' for f in fees) + f'{"person":>9}{"gathers":>9}')
    for level in (10, 20):
        gathers = middle(w.net / DAYS / HOURS_HAND for seed in SEEDS for w in week([level], seed=seed)[2])
        for pair in (HOLDS[:2], HOLDS[1:], HOLDS[::2], HOLDS):
            print(f'{level:5}  {", ".join(pair):26}' + ''.join(f'{trader(level, True, f, pair):7.0f}' for f in fees) + f'{trader(level, False, None, pair):9.0f}{gathers:9.0f}', flush=True)

def main():
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    loud = lambda name: print if what in ('all', name) else (lambda *_: None)
    names()
    if what == 'hands' and not FAULTS: hands(*sys.argv[2:3])
    elif what == 'towns' and not FAULTS: towns()
    elif not FAULTS:
        places()
        nodes(loud('nodes')); recipes(loud('recipes')); loops(); fights(loud('fights')); uses(loud('uses')); trades(loud('trades')); runs(loud('runs')); gear(loud('gear')); pace(loud('pace')); jobs(loud('jobs'))
    kinds = collections.Counter(t['kind'] for t in ITEMS.values())
    print(f'\n{len(ITEMS)} items ({", ".join(f"{n} {k}" for k, n in kinds.most_common())}), {len(RECIPES)} recipes, {len(C["nodes"])} nodes, {len(C["affixes"])} words')
    for f in FAULTS: print('fault:', f)
    print('sound' if not FAULTS else f'{len(FAULTS)} faults')
    sys.exit(bool(FAULTS))

if __name__ == '__main__': main()

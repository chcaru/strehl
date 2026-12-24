"""Does a plain word search over cards find the right tool, asked in another agent's own words?
Counts how often a fitting card of cards.toml comes first, and among the first three, for 41 complaints: 20 of the
no-kit agent, 15 drawn by a seed from four agents' logs, 6 faults of the hunt's log. 20 of them have no fitting card.
Run from any folder:   python -B find.py REPO     (SQLite FTS5, bm25; standard library; no network, no model)
Weak: the cards' author also typed the right answers, before the first run; the log reader was mended after that run.
"""
import glob
import math
import os
import random
import re
import sqlite3
import sys
import time
import tomllib

cards = tomllib.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cards.toml'), 'rb'))['card']
repo = sys.argv[1]
STOP = set('a an and are as at be by for from had has have i in is it its my no not of on one only or so that the them then there this to was were with which when what would where could but me more any all see cost minutes round missing wrong slow unclear way wanted wrote'.split())


def entries(path):
    t = open(path, encoding='utf8', errors='replace').read()
    m = re.search(r'(?im)^#+.*friction.*$', t)
    b = t[m.end():] if m else t
    o = []
    for l in re.split(r'\n(?=\s*(?:[-*]|\d+[.)]|\|)\s)', b):
        l = ' '.join(l.split())
        if len(l) > 50 and not l.startswith(('#', '| ---')):
            o.append(l)
    return o


base = repo + '/experiments/agent-toolbox-3/eye-and-hand/agents'
no_kit = {}
for l in entries(base + '/no-kit/log.md'):
    if m := re.match(r'(\d+)\. ', l):
        no_kit.setdefault(int(m.group(1)), l)        # the log ends with a second numbered list
drawn = [l for f in sorted(glob.glob(base + '/*/log.md')) for l in entries(f)]
random.seed(20261224)
random.shuffle(drawn)
want_kit = {1: 'peek tiles-with-margin', 2: '', 3: '', 4: '', 5: 'fill-place', 6: 'outline-by-colour outline-by-structure peel-glow',
            7: 'outline-by-colour outline-by-structure', 8: 'hue-ceiling', 9: 'wide-from-fine', 10: '', 11: 'tiles-with-margin', 12: '', 13: '',
            14: 'like-these things-tree fill-place', 15: 'outline-by-structure', 16: 'tiles-with-margin', 17: 'peek compare-masters', 18: '', 19: '', 20: ''}
want_drawn = {0: 'like-these things-tree fill-place', 1: '', 2: '', 3: '', 4: 'things-tree', 8: 'like-these things-tree', 13: 'wide-from-fine',
              16: 'wide-from-fine', 18: '', 20: '', 21: '', 25: 'hue-ceiling', 26: 'like-these things-tree', 27: '', 29: 'mend-level referee'}
hunt = open(repo + '/docs/proposals/2026-12-quality-hunt-log.md', encoding='utf8').read()


def seen(q):
    m = re.search(r'#+ ' + q + r':(.*?)- Evidence', hunt, re.S)
    return q + ' ' + ' '.join(m.group(1).split())


want_hunt = {'Q49': '', 'Q50': '', 'Q51': '', 'Q78': 'strike-reject', 'Q81': '', 'Q83': 'glint-ring'}
Q = [(no_kit[k], v) for k, v in want_kit.items()] + [(drawn[k], v) for k, v in want_drawn.items()] + [(seen(k), v) for k, v in want_hunt.items()]


def words(q):
    return [w for w in re.findall(r'[a-z]{3,}', q.lower()) if w not in STOP]


def run(cols):
    db = sqlite3.connect(':memory:')
    db.execute("create virtual table t using fts5(name, body, tokenize='porter')")
    for c in cards:
        db.execute('insert into t values (?,?)', (c['name'], ' '.join(c[k] for k in cols if k != 'name')))
    one = three = n = 0
    rank = []
    right, none = [], []
    for q, v in Q:
        w = sorted(set(words(q)))
        t0 = time.perf_counter()
        r = db.execute('select name, bm25(t) from t where t match ? order by 2 limit 5', (' OR '.join(w),)).fetchall()
        dt = time.perf_counter() - t0
        names = [x[0] for x in r]
        top = -r[0][1] / math.sqrt(len(w)) if r else 0
        if v:
            n += 1
            ok = set(v.split())
            pos = next((i + 1 for i, x in enumerate(names) if x in ok), None)
            one += pos == 1
            three += pos is not None and pos <= 3
            right.append(top)
            rank.append((pos, q[:70], v, names[:3]))
        else:
            none.append(top)
    print(f"{'+'.join(cols):28} right card first {one} of {n}, in the first three {three} of {n}; last query {dt * 1e3:.2f} ms")
    return rank, right, none


print(len(cards), 'cards,', len(Q), 'queries,', sum(not v for _, v in Q), 'of them with no fitting card')
run(['name'])
run(['name', 'answers'])
rank, right, none = run(['name', 'answers', 'held', 'failed'])
chance = sum(len(v.split()) for _, v in Q if v) / len(rank)
print(f'by chance: first {chance / len(cards):.0%}, in three about {1 - (1 - chance / len(cards)) ** 3:.0%}')
print('misses:')
for p, q, v, got in rank:
    if p is None or p > 3:
        print(' ', p, '|', q, '| wanted', v, '| got', got)
right.sort(), none.sort()
print('top score, queries with a card :', ' '.join(f'{x:.1f}' for x in right))
print('top score, queries without one:', ' '.join(f'{x:.1f}' for x in none))

"""Review of lane frame-blur, seventh pass: is a short-stack verdict better served by another statistic?

  python rb_windows.py

Stacks with every member's rule 2 score at hand (the checker's replay journals of night 4, and the lane's round 1
member files for night 3 and the day 1 / day 2 / night 2 stacks), each plane's used base group in order. For every
window of 8 consecutive judged planes:
- G: planes with a flagged member (the built statistic; the line at 6 of 8);
- M: flagged members (of 32);
- W: the median over the window's planes of the weakest member's score.
Printed per stack: the extremes over its windows; then, over the shaken stacks' quietest windows and the still or
unknown stacks' busiest, the room each statistic leaves.
"""
import gzip
import json
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve()
EXP = HERE.parents[2]
R4 = EXP / 'rig-night' / 'results' / 'night4'
LANE = EXP / 'frame-blur' / 'results'


def from_journal(p):
    planes = {}
    for l in open(p, encoding='utf-8'):
        if not l.strip():
            continue
        v = json.loads(l)
        if v.get('tier', 'base') != 'base' or v.get('members') != 4 or 'flagged' not in (v.get('smear') or {}):
            continue
        planes[v['plane']] = [(m['score'], m['flagged']) for m in v['smear']['members']]
    return [planes[k] for k in sorted(planes)]


def from_members(path, tag):
    g = {}
    for l in gzip.open(path, 'rt'):
        r = json.loads(l)
        if r['tag'] != tag or r.get('tier', 'base') != 'base' or r['s'] is None:
            continue
        g.setdefault(r['ordinal'], {}).setdefault(r['group'], []).append(
            (r['s'], r['s'] < 0.94 and r['aniso'] < 0.96))
    out = []
    for o in sorted(g):
        full = [v for v in g[o].values() if len(v) == 4]
        if full:
            out.append(full[-1])
    return out


stacks = {
    'F-on 1 (shaken)': from_journal(R4 / 'replay-shaken-Fon1' / 'journal.jsonl'),
    'F-on 2 (shaken)': from_journal(R4 / 'replay-shaken-Fon2' / 'journal.jsonl'),
    'C7 (still)': from_journal(R4 / 'replay-still-C7' / 'journal.jsonl'),
    'item 4 (still?)': from_journal(R4 / 'replay-item4-underload' / 'journal.jsonl'),
}
for tag, kind in (('n1', 'still'), ('n2', 'shaken'), ('n3', 'shaken'), ('n4', 'shaken'), ('held', 'still'),
                  ('furn', 'furnace, alike')):
    stacks['%s (%s)' % (tag, kind)] = from_members(LANE / 'members-a.jsonl.gz', tag)
for tag, kind in (('dense', 'still'), ('nstack2', 'held then furnace'), ('product', 'still'), ('B5', 'still')):
    stacks['%s (%s)' % (tag, kind)] = from_members(LANE / 'members-b1.jsonl.gz', tag)

rows = {}
print('%-26s %6s | %-14s %-14s %-16s' % ('stack', 'planes', 'G of 8 min-max', 'M of 32 min-max', 'W min-max'))
for name, planes in stacks.items():
    if len(planes) < 8:
        print('%-26s %6d | fewer than 8 planes' % (name, len(planes)))
        continue
    G, M, W = [], [], []
    for i in range(len(planes) - 7):
        win = planes[i:i + 8]
        G.append(sum(any(f for _, f in p) for p in win))
        M.append(sum(f for p in win for _, f in p))
        W.append(float(np.median([min(s for s, _ in p) for p in win])))
    rows[name] = (G, M, W)
    print('%-26s %6d | %2d - %2d        %2d - %2d        %.3f - %.3f' % (name, len(planes), min(G), max(G), min(M),
                                                                          max(M), min(W), max(W)))
shaken = [n for n in rows if 'shaken' in n]
other = [n for n in rows if 'shaken' not in n and 'furnace' not in n and 'then' not in n]
for k, lab, lower_is_shaken in ((0, 'G', False), (1, 'M', False), (2, 'W', True)):
    if lower_is_shaken:
        sh = max(max(rows[n][k]) for n in shaken)    # the shaken stacks' least shaken window
        st = min(min(rows[n][k]) for n in other)     # the still stacks' most shaken window
        print('%s: shaken windows at most %.3f; still or unknown windows at least %.3f; gap %.3f' % (lab, sh, st, st - sh))
    else:
        sh = min(min(rows[n][k]) for n in shaken)
        st = max(max(rows[n][k]) for n in other)
        print('%s: shaken windows at least %d; still or unknown windows at most %d; gap %d' % (lab, sh, st, sh - st))

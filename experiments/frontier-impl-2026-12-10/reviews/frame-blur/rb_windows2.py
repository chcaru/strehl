"""Review of lane frame-blur, eighth pass: the round 11 short band (8 to 15 judged planes, speaks when flagged
members are at least one in five of the judged planes' members, i.e. 5 * members >= 4 * planes) against every window
of every length from 8 to 15 on the stacks of rb_windows.py.

  python rb_windows2.py

Per length: the line (members needed), the still or unknown stacks' busiest window and the shaken stacks' quietest,
the room below and above, and which stacks would speak somewhere (the furnace stacks listed apart).
"""
import gzip
import json
import math
import pathlib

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
        planes[v['plane']] = sum(bool(m['flagged']) for m in v['smear']['members'])
    return [planes[k] for k in sorted(planes)]


def from_members(path, tag):
    g = {}
    for l in gzip.open(path, 'rt'):
        r = json.loads(l)
        if r['tag'] != tag or r.get('tier', 'base') != 'base' or r['s'] is None:
            continue
        g.setdefault(r['ordinal'], {}).setdefault(r['group'], []).append(r['s'] < 0.94 and r['aniso'] < 0.96)
    out = []
    for o in sorted(g):
        full = [v for v in g[o].values() if len(v) == 4]
        if full:
            out.append(sum(full[-1]))
    return out


stacks = {
    'F-on 1 (shaken)': from_journal(R4 / 'replay-shaken-Fon1' / 'journal.jsonl'),
    'F-on 2 (shaken)': from_journal(R4 / 'replay-shaken-Fon2' / 'journal.jsonl'),
    'C7 (still)': from_journal(R4 / 'replay-still-C7' / 'journal.jsonl'),
    'item 4 (still?)': from_journal(R4 / 'replay-item4-underload' / 'journal.jsonl'),
}
for tag, kind in (('n1', 'still'), ('n2', 'shaken'), ('n3', 'shaken'), ('n4', 'shaken'), ('held', 'still'),
                  ('furn', 'furnace')):
    stacks['%s (%s)' % (tag, kind)] = from_members(LANE / 'members-a.jsonl.gz', tag)
for tag, kind in (('dense', 'still'), ('nstack2', 'furnace from plane 26'), ('product', 'still'), ('B5', 'still')):
    stacks['%s (%s)' % (tag, kind)] = from_members(LANE / 'members-b1.jsonl.gz', tag)
shaken = [n for n in stacks if 'shaken' in n]
still = [n for n in stacks if 'still' in n]
furnace = [n for n in stacks if 'furnace' in n]
for L in range(8, 16):
    line = math.ceil(4 * L / 5)
    def windows(n):
        p = stacks[n]
        return [sum(p[i:i + L]) for i in range(len(p) - L + 1)]
    st = max((max(windows(n)) for n in still if len(stacks[n]) >= L), default=None)
    sh = min((min(windows(n)) for n in shaken if len(stacks[n]) >= L), default=None)
    speak_still = [n for n in still if len(stacks[n]) >= L and max(windows(n)) >= line]
    speak_furn = [n for n in furnace if len(stacks[n]) >= L and max(windows(n)) >= line]
    miss = [n for n in shaken if len(stacks[n]) >= L and min(windows(n)) < line]
    print('%2d planes: line %2d members | still busiest %s, shaken quietest %s | room below %s, above %s | still speaking %s;'
          ' shaken windows silent %s; furnace stacks speaking %s' % (
              L, line, st, sh, None if st is None else line - st, None if sh is None else sh - line, speak_still,
              miss, speak_furn))

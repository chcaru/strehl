"""Lane frame-blur, round 9: the four-shot check's own motion refusals as a stack signal, from stored journals.

  python r9_refusals.py

Per stack: groups judged; refused because "witness tiles disagree locally by X px at p99" (the check's local
motion measure; X is only written when over its limit) or because the offsets "do not cover the four CFA parities"
(a whole-photosite slip); the X values; and the rule-2 smear flags. Also the gate "rule-2 flag OR motion refusal"
by plane, and its share over 8 consecutive planes.
"""
import collections
import gzip
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parents[2]
REPLAYS = HERE / 'rig-night' / 'results' / 'night4'
R5 = HERE / 'frame-blur' / 'results' / 'r5' / 'journals'
DIS = re.compile(r'disagree locally by ([0-9.]+) px')


def journal(path):
    op = gzip.open if str(path).endswith('.gz') else open
    with op(path, 'rt') as f:
        lines = [json.loads(l) for l in f if l.strip()]
    last = collections.OrderedDict()
    for v in lines:
        if 'plane' in v and v.get('tier', 'base') == 'base':
            last[v['plane']] = v
    return [last[p] for p in sorted(last)]


STACKS = [('C7', REPLAYS / 'replay-still-C7' / 'journal.jsonl', 'still'),
          ('item 4', REPLAYS / 'replay-item4-underload' / 'journal.jsonl', 'still, GPU load'),
          ('F-on 1', REPLAYS / 'replay-shaken-Fon1' / 'journal.jsonl', 'furnace running'),
          ('F-on 2', REPLAYS / 'replay-shaken-Fon2' / 'journal.jsonl', 'furnace running')] + \
    [(t, R5 / ('%s.jsonl.gz' % t), k) for t, k in [
        ('n1', 'still'), ('n2', 'shaken'), ('n3', 'shaken'), ('n4', 'shaken'), ('held', 'still'),
        ('furn', 'furnace running'), ('dense2', 'still'), ('product', 'still'), ('B1', 'still'), ('B5', 'still'),
        ('B7', 'still'), ('nstack2', 'held, furnace late'), ('g', 'unknown'), ('nstack1', 'furnace running')]]

print('%-8s %-18s %5s %6s %8s %5s %-7s %-40s' % ('stack', 'kind', 'four', 'flags', 'disagree', 'slip', 'either',
                                                 'disagree px (sorted)'))
for tag, path, kind in STACKS:
    lines = [v for v in journal(path) if v.get('members') == 4]
    fl = [bool(isinstance(v.get('smear'), dict) and v['smear'].get('flagged')) for v in lines]
    dis = [float(m.group(1)) for v in lines for m in [DIS.search(v.get('reason') or '')] if m]
    dflag = [bool(DIS.search(v.get('reason') or '')) for v in lines]
    slip = [('slipped by a whole photosite' in (v.get('reason') or '')) for v in lines]
    either = [a or b or c for a, b, c in zip(fl, dflag, slip)]
    print('%-8s %-18s %5d %6d %8d %5d %-7s %s' % (tag, kind, len(lines), sum(fl), sum(dflag), sum(slip),
                                                  '%d' % sum(either), ' '.join('%.2f' % x for x in sorted(dis))))

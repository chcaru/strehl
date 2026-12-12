"""Lane frame-blur, round 4: a whole-stack verdict that needs no reference: the share of flagged members.

  python r4_share.py <results dir> <rows-r3-slim.jsonl.gz> <rows-r4lib.jsonl.gz>

The in-group detector (fb_detect.detector, rule 2: s < 0.94 and anisotropy < 0.96), unchanged, on every base
four-shot group at hand; per stack the share of members flagged, and the largest share in any window of eight
consecutive planes (32 members). Groups come from round 1's member files (fb_detect output), and for the stacks
measured since (rows-r3 slim: the day 1 B stacks and night 2's N-stack; rows-r4lib: twelve groups of each library
four-shot stack) the detector is run here on their groups. Highlight-tier groups are left out (tiers from each
capture's journal). Then: how many planes the verdict needs, from the binomial tails at the still and shaken rates.
"""
import collections
import gzip
import json
import math
import pathlib
import sys

import numpy as np

import fb_detect as fd

R = pathlib.Path(sys.argv[1])
rows3 = fd.load([sys.argv[2]])
rows4 = fd.load([sys.argv[3]])
CAPS = [pathlib.Path('C:/strehl-scratch/impl/rig/caps'), pathlib.Path('D:/StrehlCaptures'),
        pathlib.Path('C:/strehl-scratch/frontier/caps'), pathlib.Path('C:/strehl-scratch/impl/rig/caps/night3'),
        pathlib.Path('C:/strehl-scratch/impl/rig/caps/day2')]
tier_cache = {}


def tier(stack, frame):
    if stack not in tier_cache:
        t = {}
        for c in CAPS:
            ev = c / stack / 'events.jsonl'
            if ev.exists():
                for l in open(ev, encoding='utf-8'):
                    e = json.loads(l)
                    if e['event'] == 'capture_buffered':
                        for f in e['data']['response'].get('files') or []:
                            t[f['name'] + '.straw'] = f.get('tier') or e['data'].get('tier') or 'base'
                break
        tier_cache[stack] = t
    return tier_cache[stack].get(frame, 'base')


def members_from_rows(rows):
    out = []
    groups = collections.OrderedDict()
    for r in rows:
        if tier(r['stack'], r['frame']) != 'base':
            continue
        groups.setdefault((r['tag'], r['stack'], r['ordinal'], r['group']), []).append(r)
    for key, mem in groups.items():
        if len(mem) != 4:
            continue
        mem.sort(key=lambda r: r['member'])
        d = fd.detector(mem, 'sec')
        for i, m in enumerate(mem):
            out.append(dict(tag=key[0], stack=key[1], ordinal=key[2], group=key[3], member=m['member'],
                            s=None if d is None else d['s'][i], aniso=None if d is None else d['aniso'][i]))
    return out


mem = []
for f in ('members-a', 'members-b1', 'r2/members-r2a', 'r2/members-r2b'):
    for l in gzip.open(R / (f + '.jsonl.gz'), 'rt'):
        m = json.loads(l)
        if m.get('tier', 'base') == 'base':
            mem.append(m)
mem += members_from_rows([r for r in rows3 if r['tag'] in ('B1', 'B2', 'B3', 'B4', 'B6', 'B7', 'nstack1')])
lib = members_from_rows(rows4)
for m in lib:
    m['tag'] = 'lib ' + m['stack'][6:]
mem += lib

KIND = {'n1': 'still (beetle)', 'held': 'still', 'dense': 'still', 'B1': 'still', 'B2': 'still', 'B3': 'still',
        'B4': 'still', 'B5': 'still', 'B6': 'still', 'B7': 'still', 'product': 'still', 'nstack2': 'held, furnace from plane 26',
        'n2': 'shaken (beetle)', 'n3': 'shaken (beetle)', 'n4': 'shaken (beetle)', 'furn': 'furnace running',
        'nstack1': 'furnace running', 'slide1': 'slide', 'slide2': 'slide'}
by = collections.OrderedDict()
for m in mem:
    by.setdefault(m['tag'], []).append(m)
print('%-26s %-28s %6s %8s %8s %16s' % ('stack', 'kind', 'groups', 'flagged', 'share', 'max share, 8 planes'))
table = []
for t, ms in by.items():
    v = [m for m in ms if m['s'] is not None]
    if not v:
        continue
    fl = [m for m in v if m['s'] < 0.94 and m['aniso'] < 0.96]
    planes = collections.OrderedDict()
    for m in sorted(v, key=lambda m: m['ordinal']):
        planes.setdefault(m['ordinal'], []).append(m['s'] < 0.94 and m['aniso'] < 0.96)
    pl = list(planes.values())
    win = max((sum(sum(x) for x in pl[i:i + 8]) / sum(len(x) for x in pl[i:i + 8]) for i in range(max(1, len(pl) - 7))),
              default=0)
    kind = KIND.get(t, 'library sample' if t.startswith('lib') or t in ('weevil', 'scarab-old', 'butterfly', 'gscarab')
                    else 'out of focus' if t.startswith('n3a') else '')
    print('%-26s %-28s %6d %8d %8.3f %16.3f' % (t, kind, len(pl), len(fl), len(fl) / len(v), win))
    table.append(dict(stack=t, kind=kind, groups=len(pl), members=len(v), flagged=len(fl), share=len(fl) / len(v),
                      max_window=win))
(R / 'r4' / 'share.json').write_text(json.dumps(table, indent=1))


def tail_ge(n, p, k):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


print('\nPlanes needed (32 members = 8 planes): a verdict "shaken" at >= t flagged members; still rate 0.012, shaken 0.15')
for planes in (4, 8, 16, 32):
    n = 4 * planes
    for t in range(1, n + 1):
        if tail_ge(n, 0.012, t) < 0.01:
            break
    print('  %2d planes (%3d members): threshold %2d flags; false alarm %.4f; miss at 0.15: %.3f; at 0.30: %.4f' % (
        planes, n, t, tail_ge(n, 0.012, t), 1 - tail_ge(n, 0.15, t), 1 - tail_ge(n, 0.30, t)))

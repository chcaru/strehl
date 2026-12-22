"""qf-specks: the sites the ENGINE took, judged by signs its test never read.

    python -I judge.py <stack> <render.log of the on render> <its map> <out txt>

The engine's own log names every site it changed (file, site, value). Two independent signs, neither part of its test:
  planes  the same scene place in the planes before and after, through the render's own map: the largest same-colour
          site of a 5 x 5 window in any of their four shots, over that window's surroundings, as a share of the site's
          excess. A point of light is defocused by one step, not gone (tables/optics.txt); a strike is.
  short   where the plane has a shorter group at a tenth of the time or longer: the same site of the same shot there,
          scaled by the times. A point of light reads about 1, a strike 0.
A site is a hit when every sign present reads under 0.15, a glint when any reads over 0.35, else open.
Controls on the same planes: lone sites of the same strength on a background as dim that the other three shots do see
(real points of light) must be called glints; the taken sites read 60 sites aside must be called hits."""
import re
import sys
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pic
import sp

name, log, mp, out = sys.argv[1:5]
folder = sp.STACKS.get(name, name)
pic.CFG['x'] = dict(log=log, map=mp)
pl = pic.Place('x')
G = [g for g in sp.groups(folder) if len(g['files']) == 4]
B = sp.base(folder)
top = max(g['shutter'] for g in G)
order = sorted(B)
idx = {o: i for i, o in enumerate(order)}
where = {f.lower().split('.')[0]: (o, m) for o in order for m, f in enumerate(B[o]['files'])}
short = {}
for g in G:
    if g['ordinal'] in B and .1 * top <= g['shutter'] < .9 * top:
        short[g['ordinal']] = g
L = []


def say(s):
    L.append(s)
    print(s, flush=True)


@lru_cache(maxsize=10)
def shots(o, tier):
    g = B[o] if tier == 'base' else short[o]
    return [sp.decode(folder, f) for f in g['files']]


seen, S = set(), []
for line in open(log, encoding='utf-8', errors='replace'):
    if not line.startswith('site hits       : plane '):
        continue
    for f, x, y, v, r, e, two in re.findall(r'(\S+?)\.ARW\S* \((\d+), (\d+)\) (\d+) -> (\d+) \(\+(\d+) DN(, second look)?\)', line):
        o, m = where[f.lower()]
        k = (o, m, int(x), int(y))
        if k not in seen:
            seen.add(k)
            S.append(k + (int(v) - int(r), int(r) - 512, int(e), bool(two)))
say('%s: the engine took %d sites, %d of them on the second look, in %d groups (%d shots)' % (name, len(S), sum(s[7] for s in S), len(order), 4 * len(order)))


def window(A, x, y, col):
    """The largest same-colour site within 2 of (x, y) on the lattice of shot 1, any shot, over its surroundings."""
    best = -1e9
    for m, a in enumerate(A):
        cx, cy = x - sp.SEQ[m][1], y - sp.SEQ[m][0]
        c = a[cy - 8:cy + 9, cx - 8:cx + 9].astype(np.float32)
        if c.shape != (17, 17):
            continue
        yy, xx = np.mgrid[cy - 8:cy + 9, cx - 8:cx + 9]
        q = sp.colour(xx, yy) == col
        near = (abs(yy - cy) <= 2) & (abs(xx - cx) <= 2)
        far = (abs(yy - cy) >= 5) | (abs(xx - cx) >= 5)
        best = max(best, c[q & near].max() - np.median(c[q & far]))
    return best


def judge(o, m, x, y, rise, aside=0):
    i, r = idx[o], []
    X, Y = pl.to_master(i, m, x + aside, y)
    for j in (i - 1, i + 1):
        if 0 <= j < len(order) and j in pl.m:
            u, v = pl.to_sensor(j, X, Y)
            r.append(window(shots(order[j], 'base'), int(round(u)), int(round(v)), int(sp.colour(x, y))) / rise)
    planes = max(r) if r else np.nan
    s = np.nan
    if o in short:
        a = shots(o, 'short')[m]
        xx = x + aside
        if 4 < xx < sp.W - 4:
            q = sp.GR if (x + y) & 1 else sp.RB
            s = (float(a[y, xx]) - np.median([a[y + dy, xx + dx] for dy, dx in q])) * B[o]['shutter'] / short[o]['shutter'] / rise
    t = [v for v in (planes, s) if np.isfinite(v)]
    return planes, s, ('open' if not t else 'hit' if max(t) < .15 else 'glint' if max(t) > .35 else 'open')


def tally(v):
    return ', '.join('%d %s' % (sum(q == k for q in v), k) for k in ('hit', 'glint', 'open'))


S.sort()
J, A, C = [], [], []
rng = np.random.default_rng(5)
first = [s for s in S if not s[7]]
for s in first:
    J.append(judge(*s[:5]))
    A.append(judge(*s[:5], aside=60)[2])
for o in order[2::max(1, len(order) // 12)]:
    r = sp.specks(shots(o, 'base'), 100)
    r = r[(r[:, 4] >= 129.3) & (r[:, 6] >= .25) & (r[:, 7] == 0) & (r[:, 5] < .5 * r[:, 4])]
    for q in r[rng.permutation(len(r))[:25]]:
        C.append(judge(o, int(q[0]), int(q[1]), int(q[2]), float(q[3] - q[5]))[2])
say('  control, points of light the other shots do see: %s' % tally(C))
say('  control, the taken sites read 60 sites aside: %s' % tally(A))
say('  THE SITES TAKEN (first look): %s; %d of them had a shorter group' % (tally([j[2] for j in J]), sum(np.isfinite(j[1]) for j in J)))
say('  their backgrounds, DN: median %.0f, 90 %% %.0f, most %.0f' % tuple(np.percentile([s[5] for s in first] or [0], [50, 90, 100])))
for s, j in zip(first, J):
    if j[2] != 'hit':
        say('    %s: plane %d shot %d (%d, %d) +%d DN on %d: neighbour planes %.2f, shorter shot %.2f' % (j[2], s[0], s[1] + 1, s[2], s[3], s[6], s[5], j[0], j[1]))
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')

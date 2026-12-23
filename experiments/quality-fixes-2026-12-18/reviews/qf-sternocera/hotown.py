"""Question 3: is each site of the map a sensor site? The reviewer's own matching.   python hotown.py MAP.txt OUT.json

MAP: the program's own list (result.tiff.hot-sites.txt of the arm Bhot), so the count is the program's, not a script's copy of its rule.
For every site, the excess over the mean of its nearest same-colour neighbours (four for green, four for red and blue; the author's figure uses
the median of eight) in: the last dark set at 6 s and 25 s, the first dark set, eight groups of pass B, and the single frames of WHITE PAPER lit by the
same lamp, taken hours earlier on the same sensor. A site is called hot when its excess in the 6 s or 25 s dark groups is over 5 sigma of the mean of
the group's four shots. The paper tells what the dark set cannot: a photosite that answers to light more strongly than its neighbours is dark
in the dark and stands out on an evenly lit sheet, by the same share. Placebo: the same places moved by (10, 6)."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-c25/experiments/quality-fixes-2026-12-18/qf-hotsites/scripts')
sys.dont_write_bytecode = True
import hs  # noqa: E402

S = pathlib.Path('C:/strehl-scratch/impl/qf-review-sternocera')
hs.ROOT = S
hs.TOOL = 'C:/strehl-scratch/impl/qf-hotsites/bin/strehl-raw-archive.exe'
CAPS = 'C:/strehl-scratch/impl/rig/caps/sternocera/'
rows = [x.split() for x in open(sys.argv[1]).read().split('\n')[2:] if x]
X = np.array([int(r[0]) for r in rows])
Y = np.array([int(r[1]) for r in rows])
low, high, ng = (np.array([float(r[i]) for r in rows]) for i in (2, 3, 4))
N = len(X)
X2, Y2 = np.r_[X, np.clip(X + 10, 4, 9499)], np.r_[Y, np.clip(Y + 6, 4, 6331)]
green = (X2 + Y2) % 2 == 1
off = {True: [(-1, -1), (-1, 1), (1, -1), (1, 1)], False: [(-2, 0), (2, 0), (0, -2), (0, 2)]}


def ex(a):
    """Excess and level at every place, and the highest of the ring."""
    a = a.astype(np.float32)
    r = np.stack([np.where(green, a[Y2 + g[0], X2 + g[1]], a[Y2 + b[0], X2 + b[1]]) for g, b in zip(off[True], off[False])])
    return a[Y2, X2] - r.mean(0), r.mean(0), r.max(0), a[Y2, X2]


def read(folder, pick):
    out = []
    for g in pick:
        out.append(np.array([ex(f) for f in hs.frames(CAPS + folder, g['files'])]))      # shots, 4, places
        print(folder, g['shutter'], g['tier'], 'done', flush=True)
    return out


d2, d1 = hs.groups(CAPS + 'stack-1798035902616-651'), hs.groups(CAPS + 'stack-1798023666379-651')
b = [g for g in hs.groups(CAPS + 'stack-1798032169768-651') if g['tier'] == 'base']
paper = hs.groups(CAPS + 'stack-1798003982809-651')
print([(g['shutter'], len(g['files'])) for g in paper])
D2 = read('stack-1798035902616-651', d2)
D1 = read('stack-1798023666379-651', d1)
B = read('stack-1798032169768-651', [b[round(i * 168 / 7)] for i in range(8)])
P = [p for g, p in zip(paper, read('stack-1798003982809-651', paper)) if 1 < g['shutter'] < 3]
sig6 = float(hs.sigma(0)) * np.sqrt(1 + 1 / 4) / 2
s6 = np.array([v[:, 0].mean(0) for g, v in zip(d2, D2) if g['shutter'] < 10])
s25 = np.array([v[:, 0].mean(0) for g, v in zip(d2, D2) if g['shutter'] > 10])
f6 = np.array([v[:, 0].mean(0) for g, v in zip(d1, D1) if g['shutter'] < 10])
hot = (np.median(s6, 0) > 5 * sig6) | (np.median(s25, 0) > 5 * sig6)
Be, Bl, Bm = (np.array([v[:, k].mean(0) for v in B]) for k in (0, 1, 2))
Pe, Pl = (np.concatenate([v[:, k] for v in P]) for k in (0, 1))
o = {'sites': N, 'hot in the last dark set (own matching)': int(hot[:N].sum()), 'placebo': int(hot[N:].sum()), 'not': int((~hot[:N]).sum()),
     'paper frames': len(Pe), 'paper: share of excess over level at places that are no site, median and 99.9 % of its absolute value': [round(float(v), 4) for v in np.percentile(np.abs(np.median(Pe / Pl, 0)[N:]), [50, 99.9])]}
tab = []
for i in np.where(~hot[:N])[0]:
    st = Be[:, i] > .02 * np.maximum(Bl[:, i], 50)
    tab.append(dict(x=int(X[i]), y=int(Y[i]), colour='G' if green[i] else 'RB', map_dn=[round(low[i]), round(high[i])], groups=int(ng[i]), dark6=round(float(np.median(s6, 0)[i]), 1), dark25=round(float(np.median(s25, 0)[i]), 1),
                    B_level=Bl[:, i].round().astype(int).tolist(), B_excess=Be[:, i].round().astype(int).tolist(), B_highest_neighbour=Bm[:, i].round().astype(int).tolist(),
                    paper_level=round(float(np.median(Pl[:, i]))), paper_excess=round(float(np.median(Pe[:, i])), 1), paper_share=round(float(np.median(Pe[:, i] / Pl[:, i])), 4)))
o['sites that are not hot'] = tab
json.dump(o, open(sys.argv[2], 'w'), indent=1)
np.savez_compressed(sys.argv[2].replace('.json', '.npz'), X=X, Y=Y, hot=hot, s6=s6, s25=s25, f6=f6, Be=Be, Bl=Bl, Pe=Pe, Pl=Pl, low=low)
print(json.dumps({k: v for k, v in o.items() if k != 'sites that are not hot'}, indent=1))
for t in tab:
    print(t['x'], t['y'], t['colour'], t['map_dn'], t['groups'], 'dark', t['dark6'], t['dark25'], 'paper', t['paper_level'], t['paper_excess'], t['paper_share'], '\n    level', t['B_level'], '\n    excess', t['B_excess'])

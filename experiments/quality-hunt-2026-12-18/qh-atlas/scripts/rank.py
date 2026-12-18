"""Lane qh-atlas: rank tiles per indicator and summarise.  python -I rank.py <name> [<top>]"""
import csv
import math
import pathlib
import sys

import numpy as np

name = sys.argv[1]
top = int(sys.argv[2]) if len(sys.argv) > 2 else 6
rows = list(csv.DictReader(open(pathlib.Path('C:/strehl-scratch/impl/qh-atlas/tiles') / (name + '.csv'))))


def f(r, k):
    try:
        v = float(r[k])
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def rank(key, desc=True, cond=lambda r: True, fmt='%.4g'):
    vals = [(f(r, key), r) for r in rows if f(r, key) is not None and cond(r)]
    vals.sort(key=lambda t: -t[0] if desc else t[0])
    arr = np.array([v for v, _ in vals]) if vals else np.array([np.nan])
    print('%-10s n=%d median %s p90 %s | top: %s' % (
        key, len(vals), fmt % np.median(arr), fmt % np.percentile(arr, 90 if desc else 10),
        ', '.join('(%s,%s) %s' % (r['x'], r['y'], fmt % v) for v, r in vals[:top])))


subj = lambda r: f(r, 'subj') is not None and f(r, 'subj') > 0.5
print('tiles', len(rows), 'subject tiles (>0.5)', sum(subj(r) for r in rows),
      'ground tiles (frac>0.9)', sum((f(r, 'ground_frac') or 0) > 0.9 for r in rows))
rank('ground_mean', fmt='%.2e')
rank('ground_p99', fmt='%.2e')
rank('ground_bg', fmt='%.2e')
rank('ground_rg', fmt='%.2e')
rank('glow_mean', fmt='%.2e')
rank('glow_med', fmt='%.2e')
rank('fringe_r', fmt='%.2f', cond=lambda r: (f(r, 'grad99') or 0) > 0.01)
rank('fringe_b', fmt='%.2f', cond=lambda r: (f(r, 'grad99') or 0) > 0.01)
rank('per05', fmt='%.1f')
rank('perdiag', fmt='%.1f')
rank('per025', fmt='%.1f')
rank('perc05', fmt='%.1f')
rank('percdiag', fmt='%.1f')
rank('ring_min', desc=False, fmt='%.2e')
rank('ring_frac', fmt='%.3f')
rank('noise_rel', fmt='%.4f')
rank('banding', fmt='%.3f')
rank('clip_any', fmt='%.4f')
rank('clip_part', fmt='%.3f', cond=lambda r: (f(r, 'clip_any') or 0) > 1e-4)
rank('specks', fmt='%d')
rank('double', fmt='%.3f')
# soft islands: block energy against the median of its 8 neighbours across tile borders
grid = {}
for r in rows:
    tx, ty = int(r['tx']), int(r['ty'])
    vals = [float(v) for v in r['sharp'].split(';')]
    for i, v in enumerate(vals):
        grid[(ty * 8 + i // 8, tx * 8 + i % 8)] = v
isl = []
for (by, bx), v in grid.items():
    if not math.isfinite(v):
        continue
    nb = [grid.get((by + dy, bx + dx), math.nan) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
    nb = [u for u in nb if math.isfinite(u)]
    if len(nb) < 6:
        continue
    med = float(np.median(nb))
    if med > 0:
        isl.append((v / med, bx * 32, by * 32, med))
isl.sort()
allmed = np.median([m for _, _, _, m in isl]) if isl else 0
strong = [t for t in isl if t[3] > allmed]
print('soft islands (32 px block energy / its neighbours, among blocks whose neighbours are above the median): '
      'n=%d share<0.3 %.4f top: %s' % (len(strong), np.mean([t[0] < 0.3 for t in strong]) if strong else 0,
                                       ', '.join('(%d,%d) %.2f' % (x, y, q) for q, x, y, _ in strong[:top])))

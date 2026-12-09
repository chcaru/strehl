"""--norm=<arm>: every arm in that arm's tile-mean units (gain fixed per tile; review row 9), not its own.

Summarise local.py (windows) or bt.py (tiles) output: pooled T, U per class and arm, 90 % bootstrap.

  python summ.py <out.json> [arm ...]

Classes: local.py's far / near / rim windows (and all), plus ground P_M / N medians per band.
For a bt.py file (key 'tiles'), the class is the tile's depth purity given by --purity=<json> (not used
here; bt.py files are pooled as 'all').
"""
import json
import sys

import numpy as np

d = json.load(open(sys.argv[1]))
rows = d.get('windows') or d.get('tiles')
arms_all = list(rows[0]['arms'])
NORM = next((a.split('=', 1)[1] for a in sys.argv[2:] if a.startswith('--norm=')), None)
arms = [a for a in sys.argv[2:] if not a.startswith('--')] or arms_all
rng = np.random.default_rng(3)
BANDS = ['B1', 'B2', 'B3']


def pooled(sel, arm, b):
    S = np.array([r['S'][b] for r in sel])
    g = np.array([r['arms'][arm]['m'] / r['arms'][NORM]['m'] if NORM and 'm' in r['arms'][arm] else 1.0 for r in sel])
    C = np.array([r['arms'][arm]['C'][b] for r in sel]) * g
    PM = np.array([r['arms'][arm]['PM'][b] for r in sel]) * g * g
    N = np.array([r['N'][b] for r in sel])
    ok = S > 0
    S, C, PM, N = S[ok], C[ok], PM[ok], N[ok]
    if len(S) < 3:
        return None
    T = C.sum() / S.sum()
    U = (PM.sum() - T * T * S.sum()) / N.sum()
    bs = []
    for _ in range(400):
        i = rng.integers(0, len(S), len(S))
        bs.append(C[i].sum() / S[i].sum())
    lo, hi = np.percentile(bs, [5, 95])
    return T, lo, hi, U, len(S), float(N.sum() / (2 * S.sum()))


subj = [r for r in rows if r.get('kind', 'subject') == 'subject']
classes = {'all': subj}
if 'cls' in subj[0]:
    for c in ('far', 'near', 'rim'):
        classes[c] = [r for r in subj if r['cls'] == c]
for c, sel in classes.items():
    print(f'\n{c} ({len(sel)} windows)')
    print('arm'.ljust(18) + ''.join(f'| {b}: T [90%]  U  bias n'.ljust(40) for b in BANDS))
    for arm in arms:
        line = arm.ljust(18)
        for b in BANDS:
            p = pooled(sel, arm, b)
            line += ('| -' if p is None else f'| {p[0]:.3f} [{p[1]:.3f},{p[2]:.3f}] {p[3]:.2f} {p[5]:.3f} {p[4]}').ljust(40)
        print(line)
gr = [r for r in rows if r.get('kind') == 'ground']
if gr:
    print(f'\nground ({len(gr)}): median P_M / N per band')
    for arm in arms:
        print(arm.ljust(18) + '  '.join(
            f"{b} {np.median([r['arms'][arm]['PM'][b] / r['N'][b] for r in gr if r['N'][b] > 0]):.3f}" for b in BANDS))

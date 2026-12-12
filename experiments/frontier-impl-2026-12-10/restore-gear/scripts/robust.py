"""Lane restore-gear, round 2: would a tile-weighted blend estimate be steadier than the power-weighted one?

  python robust.py > results/round2/robust.txt

Not the engine's estimator (an emulation in numpy on the probes' per-tile spectra; a proposal's evidence only). Green,
0.10-0.20 cycles/px. Pooled = sqrt(sum S_out / sum S_ref) over the subset's tiles, what the engine's summed spectra
give (before its cubic and monotone envelope). Tile median = the median of the tiles' own sqrt(S_out / S_ref). Tile
median, shallow = the same over tiles whose confident cells span at most 8 frames (10th to 90th percentile), where the
two reference frames can stand for the merge; None when the subset has none. Draws: 200 subsets per size, fixed seed.
"""
import json
import pathlib

import numpy as np

PR = pathlib.Path('C:/strehl-scratch/impl/restore-gear/probes')
rng = np.random.default_rng(20261211)


def per_tile(name):
    v = json.loads((PR / (name + '.json')).read_text())
    rows = []
    for t in v['tiles']:
        so = np.array(t['own'][1]['signal'])[10:20].mean()
        sr = np.array(t['reference'][1]['signal'])[10:20].mean()
        f = t['focus_p10_p50_p90']
        rows.append((so, sr, f[2] - f[0]))
    return np.array(rows)


def est(a):
    pooled = np.sqrt(max(a[:, 0].sum(), 0) / a[:, 1].sum())
    r = np.sqrt(np.clip(a[:, 0], 0, None) / np.maximum(a[:, 1], 1e-30))
    sh = r[a[:, 2] <= 8]
    return pooled, float(np.median(r)), (float(np.median(sh)) if len(sh) else np.nan)


for name in ('sc-A', 'sc-C', 'prod-A', 'bf-A', 'ld-A', 'held-A', 'g-A', 'b5-A', 'b5-C', 'b6-A', 'b6-C'):
    a = per_tile(name)
    full = est(a)
    print('%-7s %3d tiles: full pooled %.3f, tile median %.3f, shallow median %.3f' % (name, len(a), *full))
    for k in (8, 16):
        if k >= len(a):
            continue
        e = np.array([est(a[rng.choice(len(a), k, replace=False)]) for _ in range(200)])
        out = []
        for j, lab in enumerate(('pooled', 'tile median', 'shallow median')):
            v = e[:, j][np.isfinite(e[:, j])]
            out.append('%s %.3f sd %.3f' % (lab, np.median(v), (np.percentile(v, 84) - np.percentile(v, 16)) / 2)
                       if len(v) else '%s -' % lab)
        print('   %2d tiles: %s' % (k, '; '.join(out)))

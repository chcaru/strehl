"""Compare two stacks of the same subject tile by tile: through-focus peak signal per band.

  python compare_refs.py <ref A json> <ref B json> [--max-shift-tiles 0]

Each stack's through-focus fit gives its own peak per tile and band (analyse.py --reference), so a
focus offset between the stacks (creep, a different plane grid) does not enter. Reported: B / A as the
ratio of sums over tiles valid in both, with a bootstrap error over tiles, and the same for the noise of
one group at the chosen plane. Tiles are matched by index (the stacks must share framing).
"""
import json
import sys

import numpy as np

A = json.load(open(sys.argv[1]))
B = json.load(open(sys.argv[2]))
ta = {(t['j'], t['i']): t for t in A['tiles']}
tb = {(t['j'], t['i']): t for t in B['tiles']}
common = sorted(set(ta) & set(tb))
rng = np.random.default_rng(3)
out = {'A': A['label'], 'B': B['label'], 'common_tiles': len(common)}
for b, name in enumerate(('B1', 'B2', 'B3')):
    pa = np.array([ta[k]['peak_fit'][b] if ta[k]['peak_fit'][b] is not None else np.nan for k in common], float)
    pb = np.array([tb[k]['peak_fit'][b] if tb[k]['peak_fit'][b] is not None else np.nan for k in common], float)
    ok = np.isfinite(pa) & np.isfinite(pb)
    sa, sb = pa[ok], pb[ok]
    r = sb.sum() / sa.sum() if ok.sum() else np.nan
    bs = [sb[s].sum() / sa[s].sum() for s in (rng.integers(0, ok.sum(), ok.sum()) for _ in range(500))] if ok.sum() > 5 else [np.nan]
    na = np.array([ta[k]['noise'][b] for k in common])
    nb_ = np.array([tb[k]['noise'][b] for k in common])
    ca = np.array([ta[k]['signal'][b] for k in common])
    cb = np.array([tb[k]['signal'][b] for k in common])
    out[name] = {'tiles': int(ok.sum()), 'peak_B_over_A': round(float(r), 4), 'se': round(float(np.std(bs)), 4),
                 'chosen_plane_signal_B_over_A': round(float(cb.sum() / ca.sum()), 4),
                 'noise_one_group_B_over_A_median': round(float(np.median(nb_ / na)), 4)}
print(json.dumps(out, indent=1))

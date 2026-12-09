"""E1: is each exposure linear up to the fusion's hand-over, per colour? Member 1 of the three groups of
one plane (0.4 s, 1/10 s, 1/160 s at the same focus within seconds), decoded with the audit's loader.

  python linearity.py <E1 stack> <out.json> PLANE [PLANE ...]

Per pair (0.4 s / 1/10 s and 1/10 s / 1/160 s) and colour lattice (R, G1, G2, B): both lattices smoothed
(Gaussian 2 lattice px, so sub-photosite drift between the groups and noise do not dominate), the ratio
long / short binned by the long frame's smoothed level as a fraction of the clip (16383 - black), sites
whose 5 x 5 lattice neighbourhood holds a clipped long sample left out. Normalised by the median ratio
at 0.10-0.40 of the clip. A linear sensor reads 1.000 in every bin; compression near the clip reads
under 1 in the top bins (the long frame saturates softly). Control: the 0.10-0.40 bins themselves
(must read 1.00 +- the noise) and the short frame's own top bins in the next pair.
"""
import json
import os
import pathlib
import sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
os.environ.setdefault('AUDIT_SCRATCH', r'C:\strehl-scratch\sw\e1m1\audit')
import common  # noqa: E402

stack, outp, planes = sys.argv[1], sys.argv[2], [int(p) for p in sys.argv[3:]]
G = common.groups(stack)
CLIP = 16383 - 512
edges = np.array([0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0])
out = {}
for p in planes:
    gs = sorted([g for g in G if g['plane'] == p], key=lambda g: -g['shutter'])
    frames = {}
    for g in gs:
        cfa, clip, pattern, meta = common.decode(stack, g['files'][0])
        frames[g['shutter']] = (cfa, clip, pattern)
    rec = {}
    sh = sorted(frames, reverse=True)
    for lo_t, hi_t in zip(sh[:-1], sh[1:]):
        L, Lc, pat = frames[lo_t]
        S, _, _ = frames[hi_t]
        pair = {}
        for col in ('R', 'G1', 'G2', 'B'):
            l, (y, x) = common.lattice(L, pat, col)
            s = S[y::2, x::2]
            c = Lc[y::2, x::2]
            ls, ss = ndimage.gaussian_filter(l, 2.0), ndimage.gaussian_filter(s, 2.0)
            bad = ndimage.maximum_filter(c.astype(np.uint8), size=5) > 0
            f = ls / CLIP
            ok = ~bad & (ss > 5)
            r = ls[ok] / ss[ok]
            fb = f[ok]
            base = np.median(r[(fb >= 0.1) & (fb < 0.4)])
            rows = []
            for k in range(len(edges) - 1):
                sel = (fb >= edges[k]) & (fb < edges[k + 1])
                if sel.sum() < 200:
                    continue
                rows.append({'lo': float(edges[k]), 'hi': float(edges[k + 1]), 'n': int(sel.sum()),
                             'ratio_norm': float(np.median(r[sel]) / base)})
            pair[col] = {'ratio_at_0.1-0.4': float(base), 'bins': rows}
        rec['%g/%g' % (lo_t, hi_t)] = pair
        del L, S
    out[p] = rec
    for k, pair in rec.items():
        print('plane', p, k)
        for col, v in pair.items():
            print('  %-2s ratio %.4f  ' % (col, v['ratio_at_0.1-0.4']) + ' '.join('%.2f:%.4f' % (b['lo'], b['ratio_norm']) for b in v['bins']), flush=True)
json.dump(out, open(outp, 'w'), indent=1)

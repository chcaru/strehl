"""Reviewer qf-review-hdrneg: one region of a dump, bright negative pixels.

usage: python region.py <name> <x0> <y0> <w> <h> [min nits of refY]
Prints the colour of the master (placed), pre, pass, odd and the hue-keeping
references, as R:G:B over Y in linear BT.709 and in ITP (chroma, hue).
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-hdrneg/scripts')
from analyse import M2020_709, chroma, de, dhue, itp, load, pc  # noqa: E402

name = sys.argv[1]
x0, y0, w, h = map(int, sys.argv[2:6])
lo = float(sys.argv[6]) if len(sys.argv) > 6 else 203.0
idx, rec, meta = load(name)
W = meta['width']
neg = (idx & 0x80000000) != 0
i = (idx & 0x7FFFFFFF).astype(np.int64)
x, y = i % W, i // W
placed, pre, lp, lo_, ly, lm, lg = [rec[:, 3 * k:3 * k + 3] for k in range(7)]
Y2020 = np.array([0.2627, 0.6780, 0.0593])
Y709 = np.array([0.2126, 0.7152, 0.0722])
inr = (x >= x0) & (x < x0 + w) & (y >= y0) & (y < y0 + h)
for lab, sel in (('negative', neg), ('in-gamut sample', ~neg)):
    g = inr & sel & ((ly @ Y2020) >= lo)
    print(f'{name} region {x0},{y0} {w}x{h}, {lab}, refY >= {lo} nits: n={g.sum()}')
    if g.sum() < 5:
        continue
    to709 = lambda L: L @ M2020_709.T
    for k, v in (('master', placed[g]), ('pre', pre[g]), ('pass', to709(lp[g])), ('odd', to709(lo_[g])),
                 ('refY', to709(ly[g])), ('refM', to709(lm[g]))):
        r = np.median(v / (v @ Y709)[:, None], axis=0)
        print(f'  {k:6s} R:G:B over Y median {r[0]:+.3f} : {r[1]:.3f} : {r[2]:.3f}   Y709 p50 {np.median(v @ Y709):.3g}')
    a, b, r = itp(lp[g]), itp(lo_[g]), itp(ly[g])
    print(f'  ITP chroma p50: pass {np.median(chroma(a)):.4f} odd {np.median(chroma(b)):.4f} refY {np.median(chroma(r)):.4f}')
    print(f'  ITP hue p50 (deg): pass {np.median(np.degrees(np.arctan2(a[:, 2], a[:, 1]))):.1f} '
          f'odd {np.median(np.degrees(np.arctan2(b[:, 2], b[:, 1]))):.1f} refY {np.median(np.degrees(np.arctan2(r[:, 2], r[:, 1]))):.1f}')
    print(f'  dE ITP to refY p50/p95: pass {pc(de(a, r), (50, 95))} odd {pc(de(b, r), (50, 95))}; odd nearer {100 * np.mean(de(b, r) < de(a, r)):.1f} %')
    print(f'  chroma/refY p50: pass {np.median(chroma(a) / chroma(r)):.3f} odd {np.median(chroma(b) / chroma(r)):.3f}; '
          f'|hue turn| p50 pass {np.median(np.abs(dhue(a, r))):.2f} odd {np.median(np.abs(dhue(b, r))):.2f}')
    print(f'  intensity I p50: pass {np.median(a[:, 0]):.4f} odd {np.median(b[:, 0]):.4f} refY {np.median(r[:, 0]):.4f}')

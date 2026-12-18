"""Review of qh-shadow: how hard each close-up render's restoration lifts the fine band, at the club and the pronotum.

    python -I restore_gain.py > ../results/restore-gain.txt

For each render with and without the restoration (same frames, same alignment, same geometry), per 96 px tile of a
region: sqrt(P restored / P unrestored), green clipped at 0.5, by band; median over tiles with a level over 0.02.
Renders: n11-p34e / n11-p34o (qh-capture: even / odd planes inside the full stack's alignment, its cache copied in),
n11-p17 (the full stack), e2-infocus / e2-ladder (this review: the even planes self-aligned, in-focus map and the
ordinary map forced).
"""
import sys

import numpy as np
import tifffile

sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qh-review-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts')
import shadow as S  # noqa: E402

C = r'C:\strehl-scratch\impl\qh-capture\r'
R = r'C:\strehl-scratch\impl\qh-review-shadow\render'
pairs = {'p34e': (C + r'\n11-p34e', C + r'\n11-p34e-nr'), 'p34o': (C + r'\n11-p34o', C + r'\n11-p34o-nr'),
         'full': (C + r'\n11-p17', C + r'\n11-p17-nr'), 'e2inf': (R + r'\e2-infocus', R + r'\e2-infocus-nr'),
         'e2lad': (R + r'\e2-ladder', R + r'\e2-ladder-nr')}
B = [(0.15, 0.25), (0.25, 0.30), (0.30, 0.35), (0.35, 0.40), (0.40, 0.45)]
print('bands', B)
for reg, (x0, x1, y0, y1) in (('club', (1450, 1930, 1450, 2410)), ('pronotum', (3400, 3880, 5050, 5530))):
    for k, (a, b) in pairs.items():
        A = tifffile.memmap(a + r'\master.tiff')
        Bm = tifffile.memmap(b + r'\master.tiff')
        g = []
        for y in range(y0, y1 - 96 + 1, 96):
            for x in range(x0, x1 - 96 + 1, 96):
                ta = np.minimum(np.asarray(A[y:y + 96, x:x + 96, 1], np.float64), 0.5)
                tb = np.minimum(np.asarray(Bm[y:y + 96, x:x + 96, 1], np.float64), 0.5)
                if tb.mean() < 0.02:
                    continue
                g.append([np.sqrt(S.band_power(ta, lo, hi) / S.band_power(tb, lo, hi)) for lo, hi in B])
        print(reg, k, 'tiles', len(g), 'median gain', np.round(np.median(g, 0), 3).tolist(), flush=True)

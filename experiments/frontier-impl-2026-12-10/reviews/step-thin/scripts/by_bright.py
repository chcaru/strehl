"""Review of step-thin: full-depth halved scarab, T2 by the tile's brightest green (where highlight fusion acts).

  python -I by_bright.py

Tile set as sameset.py (64 px, sW-r level floor x 100, green mean over 0.02 of the box's 99.5th percentile).
Tiles split by their maximum green in sW-r: under 1 (no clipping-level sample), 1 to 3, over 3 (glints).
Median and p10 of T2 for each pair in each class.
"""
import sys
import pathlib

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fulldepth import FX6, FY6, M6, W6, geom, level_floor, load  # noqa: E402
import tiles as TL  # noqa: E402

R = load('sW-r')
Rg = R[..., 1].astype(np.float64)
H, Wd = Rg.shape
top = np.percentile(Rg[::8, ::8], 99.5)
pos = [(y, x) for y in range(48, H - 112, 32) for x in range(48, Wd - 112, 32)]
P2, lv, mx = [], [], []
for y, x in pos:
    a = Rg[y:y + 64, x:x + 64]
    S = np.fft.fft2(W6 * (a - a.mean()))
    P2.append(float(np.sum(np.abs(S[M6['B2']]) ** 2)))
    lv.append(max(float(a.mean()), 1e-6))
    mx.append(float(a.max()))
P2, lv, mx = map(np.array, (P2, lv, mx))
keep = (P2 > 100 * level_floor(P2, lv)) & (lv > 0.02 * top)
cls = {'max<1': keep & (mx < 1), '1-3': keep & (mx >= 1) & (mx < 3), '>3': keep & (mx >= 3)}
print('top %.3f; tiles %d: %s' % (top, keep.sum(), ', '.join('%s %d' % (k, v.sum()) for k, v in cls.items())))
for wt, xt in (('sW-r', 'sK2h-r'), ('sW-nr', 'sK2h-nr'), ('sW-f', 'sK2h-f')):
    Wm, Xm = load(wt), load(xt)
    g = geom(Wm, Xm)
    Wg, Xg = Wm[..., 1].astype(np.float64), Xm[..., 1].astype(np.float64)
    T2 = np.full(len(pos), np.nan)
    for j in np.nonzero(keep)[0]:
        y, x = pos[j]
        a = Wg[y:y + 64, x:x + 64]
        S = np.fft.fft2(W6 * (a - a.mean()))
        sy, sx = TL.shift_at(g, y + 32, x + 32)
        iy, ix = int(round(sy)), int(round(sx))
        b = Xg[y + iy:y + iy + 64, x + ix:x + ix + 64]
        SX = np.fft.fft2(W6 * (b - b.mean())) * np.exp(2j * np.pi * (FY6 * (sy - iy) + FX6 * (sx - ix)))
        T2[j] = (S * np.conj(SX)).real[M6['B2']].sum() / np.sum(np.abs(S[M6['B2']]) ** 2)
    print('%-8s ' % xt + ' | '.join('%s T2 %.3f [p10 %.3f]' % (k, np.median(T2[m]), np.percentile(T2[m], 10))
                                    for k, m in cls.items()), flush=True)

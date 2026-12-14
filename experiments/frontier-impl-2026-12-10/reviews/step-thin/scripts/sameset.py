"""Review of step-thin: the three full-depth scarab pairs on one fixed tile set.

  python -I sameset.py

Tile set fixed once: 64 px tiles (32 px grid) whose B2 power in sW-r is over 100 x the level floor and whose green
mean is over 0.02 of the box's 99.5th percentile (drops the black ground); glint tiles = the top 2 % of display
difference between sW-r (rungs fused) and sW-f (fusion off) among them. Also 256 px tiles on the lane's grid with
the same two rules. Pairs: as installed with rungs (sW-r, sK2h-r), restoration off with rungs (sW-nr, sK2h-nr),
rungs left out (sW-f, sK2h-f). Prints median, p10, p1 of T2 (green, 0.15-0.30 cycles/px) and the median T3 for
glint and other tiles, and the 256 px medians.
"""
import json
import sys
import pathlib

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fulldepth import FX6, FY6, M6, W6, geom, level_floor, load  # noqa: E402
import tiles as TL  # noqa: E402

R = load('sW-r')
F = load('sW-f')
Rg = R[..., 1].astype(np.float64)
H, Wd = Rg.shape
top = np.percentile(Rg[::8, ::8], 99.5)
gain = 0.8416


def disp(v):
    v = np.clip(gain * v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055) * 255


pos = [(y, x) for y in range(48, H - 112, 32) for x in range(48, Wd - 112, 32)]
P2, lv, dd = [], [], []
Fg = F[..., 1].astype(np.float64)
for y, x in pos:
    a = Rg[y:y + 64, x:x + 64]
    S = np.fft.fft2(W6 * (a - a.mean()))
    P2.append(float(np.sum(np.abs(S[M6['B2']]) ** 2)))
    lv.append(max(float(a.mean()), 1e-6))
    dd.append(float(np.sqrt(np.mean((disp(a) - disp(Fg[y:y + 64, x:x + 64])) ** 2))))
P2, lv, dd = map(np.array, (P2, lv, dd))
keep = (P2 > 100 * level_floor(P2, lv)) & (lv > 0.02 * top)
q = np.percentile(dd[keep], 98)
gl = keep & (dd >= q)
ot = keep & (dd < q)
print('tiles kept %d (glint %d, display difference >= %.1f levels; other %d)' % (keep.sum(), gl.sum(), q, ot.sum()))
out = dict(kept=int(keep.sum()), glint=int(gl.sum()), q=float(q), pairs={})
for wt, xt in (('sW-r', 'sK2h-r'), ('sW-nr', 'sK2h-nr'), ('sW-f', 'sK2h-f')):
    Wm = load(wt)
    Xm = load(xt)
    g = geom(Wm, Xm)
    Wg = Wm[..., 1].astype(np.float64)
    Xg = Xm[..., 1].astype(np.float64)
    T2 = np.full(len(pos), np.nan)
    T3 = np.full(len(pos), np.nan)
    for j in np.nonzero(keep)[0]:
        y, x = pos[j]
        a = Wg[y:y + 64, x:x + 64]
        S = np.fft.fft2(W6 * (a - a.mean()))
        sy, sx = TL.shift_at(g, y + 32, x + 32)
        iy, ix = int(round(sy)), int(round(sx))
        b = Xg[y + iy:y + iy + 64, x + ix:x + ix + 64]
        SX = np.fft.fft2(W6 * (b - b.mean())) * np.exp(2j * np.pi * (FY6 * (sy - iy) + FX6 * (sx - ix)))
        C = (S * np.conj(SX)).real
        T2[j] = C[M6['B2']].sum() / np.sum(np.abs(S[M6['B2']]) ** 2)
        T3[j] = C[M6['B3']].sum() / np.sum(np.abs(S[M6['B3']]) ** 2)
    row = {}
    for name, m in (('glint', gl), ('other', ot)):
        t = T2[m]
        row[name] = dict(median=float(np.median(t)), p10=float(np.percentile(t, 10)), p1=float(np.percentile(t, 1)),
                         T3=float(np.median(T3[m])))
    # 256 px tiles, same rules on the lane's grid
    t256 = []
    for y, x in TL.grid(H, Wd):
        a = Rg[y:y + 256, x:x + 256]
        if a.mean() < 0.02 * top:
            continue
        sub = [j for j, (py, px) in enumerate(pos) if y <= py < y + 192 and x <= px < x + 192]
        if not sub or keep[sub].mean() < 0.5:
            continue
        FW = TL.spec(Wm[y:y + 256, x:x + 256, 1:2])
        FXc = TL.cut(Xm[..., 1:2], g, y, x)
        if FXc is None:
            continue
        C = TL.bandsum((FW * np.conj(FXc)).real)
        P = TL.bandsum(np.abs(FW) ** 2)
        t256.append([float(C[k][0] / P[k][0]) for k in ('B1', 'B2', 'B3')])
    t256 = np.array(t256)
    row['t256'] = dict(n=len(t256), B1=float(np.median(t256[:, 0])), B2=float(np.median(t256[:, 1])),
                       B2p10=float(np.percentile(t256[:, 1], 10)), B3=float(np.median(t256[:, 2])))
    oi = np.nonzero(ot)[0]
    oi = oi[np.argsort(T2[oi])]
    row['worst_other'] = [(pos[j][0], pos[j][1], float(T2[j]), float(T3[j])) for j in oi[:10]]
    print('  worst other:', ', '.join('(%d,%d) %.2f' % w[:3] for w in row['worst_other']))
    out['pairs'][xt] = row
    print('%-8s vs %-6s geom %.3f | glint T2 %.3f [p10 %.3f, p1 %.3f] T3 %.3f | other T2 %.3f [p10 %.3f, p1 %.3f] T3 %.3f'
          ' | 256 px (%d tiles, half or more kept) B1 %.3f B2 %.3f [p10 %.3f] B3 %.3f' % (
              xt, wt, g['rms'], row['glint']['median'], row['glint']['p10'], row['glint']['p1'], row['glint']['T3'],
              row['other']['median'], row['other']['p10'], row['other']['p1'], row['other']['T3'], row['t256']['n'],
              row['t256']['B1'], row['t256']['B2'], row['t256']['B2p10'], row['t256']['B3']), flush=True)
pathlib.Path('C:/strehl-scratch/impl/review-step/analysis/sameset.json').write_text(json.dumps(out, indent=1) + '\n')

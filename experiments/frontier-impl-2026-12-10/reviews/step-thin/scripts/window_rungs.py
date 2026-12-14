"""Review of step-thin: scarab window 79-119 with rungs, whole against every second plane with rungs on every second
arm plane (as a halved plan places them) and with rungs on every arm plane.

  python -I window_rungs.py <kind>      kind: r (as installed) or nr (restoration off)

One tile set, fixed on sWwh-<kind>: 64 px tiles (32 px grid) with B2 power over 100 x the level floor, green mean over
0.02 of the box's 99.5th percentile, and focus (sWwh-r's depth map, the window's targets) at least 40 units inside
the window. Glint tiles: the top 5 % of those by the tile's maximum green. Prints median, p10, p1 of T2 and the
median T3 for glint and other tiles, per arm, and the worst glint tiles.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fulldepth import FX6, FY6, M6, W6, geom, level_floor, load, OUT  # noqa: E402
import tiles as TL  # noqa: E402

kind = sys.argv[1]
W = load('sWwh-' + kind)
Wg = W[..., 1].astype(np.float64)
H, Wd = Wg.shape
by, bx = (int(v) for v in (OUT / ('sWwh-' + kind) / 'box.txt').read_text().split(',')[:2])
top = np.percentile(Wg[::8, ::8], 99.5)
dm = tifffile.TiffFile(str(OUT / 'sWwh-r' / 'result.depth.tif')).pages[0].asarray().astype(np.float64)
cell = json.loads((OUT / 'sWwh-r' / 'result.depth.json').read_text())['cell_plane_px'] * 2
tg = json.loads(pathlib.Path('C:/strehl-scratch/impl/review-step/logs/selection-sWwh.json').read_text())['targets']
lo, hi = tg[0] + 40, tg[-1] - 40
pos = [(y, x) for y in range(48, H - 112, 32) for x in range(48, Wd - 112, 32)]
P2, lv, mx, fz = [], [], [], []
for y, x in pos:
    a = Wg[y:y + 64, x:x + 64]
    S = np.fft.fft2(W6 * (a - a.mean()))
    P2.append(float(np.sum(np.abs(S[M6['B2']]) ** 2)))
    lv.append(max(float(a.mean()), 1e-6))
    mx.append(float(a.max()))
    c = dm[(by + y) // cell:(by + y + 64) // cell + 1, (bx + x) // cell:(bx + x + 64) // cell + 1]
    c = c[np.isfinite(c) & (c >= 0)]
    fz.append(float(np.interp(np.median(c), np.arange(len(tg)), tg)) if c.size else np.nan)
P2, lv, mx, fz = map(np.array, (P2, lv, mx, fz))
keep = (P2 > 100 * level_floor(P2, lv)) & (lv > 0.02 * top) & (fz >= lo) & (fz <= hi)
q = np.percentile(mx[keep], 95)
gl = keep & (mx >= q)
ot = keep & (mx < q)
print('%s: tiles %d (glint %d: tile max green >= %.2f, the 95th percentile; other %d); window focus %d..%d' % (
    kind, keep.sum(), gl.sum(), q, ot.sum(), lo, hi))
out = dict(kind=kind, kept=int(keep.sum()), glint=int(gl.sum()), arms={})
for xt in ('sK2wh-' + kind, 'sK2wa-' + kind):
    X = load(xt)
    g = geom(W, X)
    Xg = X[..., 1].astype(np.float64)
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
    gi = np.nonzero(gl)[0]
    gi = gi[np.argsort(T2[gi])]
    row['worst_glint'] = [(pos[j][0], pos[j][1], float(T2[j])) for j in gi[:8]]
    out['arms'][xt] = row
    print('%-9s geom %.3f | glint T2 %.3f [p10 %.3f, p1 %.3f] T3 %.3f | other T2 %.3f [p10 %.3f, p1 %.3f] T3 %.3f' % (
        xt, g['rms'], row['glint']['median'], row['glint']['p10'], row['glint']['p1'], row['glint']['T3'],
        row['other']['median'], row['other']['p10'], row['other']['p1'], row['other']['T3']))
    print('  worst glint:', ', '.join('(%d,%d) %.2f' % w for w in row['worst_glint']))
pathlib.Path('C:/strehl-scratch/impl/review-step/analysis/window-rungs-%s.json' % kind).write_text(
    json.dumps(out, indent=1) + '\n')

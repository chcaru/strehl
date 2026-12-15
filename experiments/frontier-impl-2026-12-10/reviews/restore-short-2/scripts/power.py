"""Review restore-short-2: restored strength at the planner's step, golden beetle.

  python -I power.py <W tag> <X tag> [<W tag> <X tag> ...]

Masters: out/<tag>/master.npy (subject box, float16). Per pair: robust affine placement (tiles.py); 256 px tiles of
the box whose green mean is over 0.02 of the first W's 99.5th percentile; textured = the top third by the first W's
B2 power over its level floor, smooth = the bottom third. Per band (green): median T = Re sum C(W, X) / sum P(W) and
median own power P(X) / P(W). Bands as the step-thin review: B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.41 cycles/px.
"""
import sys
import pathlib

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fulldepth import geom, level_floor, load  # noqa: E402
import tiles as TL  # noqa: E402

args = sys.argv[1:]
pairs = list(zip(args[0::2], args[1::2]))
W0 = load(pairs[0][0])
g0 = W0[..., 1].astype(np.float32)
top = np.percentile(g0[::8, ::8], 99.5)
H, Wd = g0.shape
grid = [(y, x) for y, x in TL.grid(H, Wd) if g0[y:y + 256, x:x + 256].mean() > 0.02 * top]
P2 = np.array([TL.bandsum(np.abs(TL.spec(W0[y:y + 256, x:x + 256, 1:2])) ** 2)['B2'][0] for y, x in grid])
lv = np.array([max(float(g0[y:y + 256, x:x + 256].mean()), 1e-6) for y, x in grid])
r = P2 / level_floor(P2, lv)
lo_q, hi_q = np.percentile(r, [33, 67])
cls = {'textured': r >= hi_q, 'smooth': r <= lo_q}
print('subject tiles %d (textured %d, smooth %d)' % (len(grid), cls['textured'].sum(), cls['smooth'].sum()))
for wt, xt in pairs:
    Wm, Xm = load(wt), load(xt)
    g = geom(Wm, Xm)
    rows = []
    for y, x in grid:
        FW = TL.spec(Wm[y:y + 256, x:x + 256, 1:2])
        FX = TL.cut(Xm[..., 1:2], g, y, x)
        if FX is None:
            rows.append(None)
            continue
        C = TL.bandsum((FW * np.conj(FX)).real)
        PW = TL.bandsum(np.abs(FW) ** 2)
        PX = TL.bandsum(np.abs(FX) ** 2)
        rows.append({k: (C[k][0] / PW[k][0], PX[k][0] / PW[k][0]) for k in ('B1', 'B2', 'B3')})
    out = '%-8s vs %-8s geom %.2f' % (xt, wt, g['rms'])
    for name, m in cls.items():
        sel = [rw for rw, k in zip(rows, m) if k and rw is not None]
        out += ' | %s: ' % name + ' '.join('%s T %.3f P %.2f' % (b, np.median([s[b][0] for s in sel]),
                                                               np.median([s[b][1] for s in sel])) for b in ('B1', 'B2', 'B3'))
    print(out, flush=True)

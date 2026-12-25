"""Planes alone, before any fold: pit P1, P2 through focus; the whole render; a cut along a line."""
import sys, pathlib, numpy as np, bench
from bench.detail import band, steady, picture, save_png
G = pathlib.Path('G:/strehl-work/qf-pitdiscs')
w = bench.Window(G / 'store/beetle', G / 'bin/strehl-r5.exe', G / 'store').wide
print(w); print(w.where(0, 0), w.shape, 'planes', w.numbers[0], w.numbers[-1], 'sizes', w.sizes, 'recipe', w.recipe)
P = {'P1': (4950, 3580), 'P2': (4587, 3810)}
x0, y0 = w.where(0, 0); H = 60
whole = w.whole
keep = {p: [] for p in P}
for k in range(len(w.planes)):
    a = w.planes[k]
    for p, (x, y) in P.items(): keep[p].append(a[y - y0 - H:y - y0 + H, x - x0 - H:x - x0 + H].copy())
np.savez(G / 'out/pits-planes.npz', **{p: np.array(v) for p, v in keep.items()}, **{p + 'w': whole[y - y0 - H:y - y0 + H, x - x0 - H:x - x0 + H] for p, (x, y) in P.items()})
for p in P:
    v = np.array(keep[p])[..., 1]; m = np.s_[H - 12:H + 12, H - 12:H + 12]
    d = np.array([band(steady(g))[m].std() for g in v])
    print(p, 'whole: mean %.1f band sd %.2f' % (whole[P[p][1] - y0 - 12:P[p][1] - y0 + 12, P[p][0] - x0 - 12:P[p][0] - x0 + 12, 1].mean(), 0))
    for k in range(0, len(v), 3): print('  %3d mean %7.1f min %7.1f max %7.1f fine %.2f' % (w.numbers[k], v[k][m].mean(), v[k][m].min(), v[k][m].max(), d[k]))
save_png(picture(whole[::4, ::4], 1), G / 'out/wide-quarter.png')

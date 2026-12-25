"""Does the merge there equal the darkest of all planes, pixel for pixel? No fold: the kept whole render against the kept planes."""
import pathlib, numpy as np
from bench.detail import band, steady, save_png, picture
G = pathlib.Path('G:/strehl-work/qf-pitdiscs'); d = np.load(G / 'out/pits-planes.npz')
H = 60
for p, k in (('P1', 83), ('P2', 95)):
    v, w = d[p], d[p + 'w']; lo = v.min(0); who = v.argmin(0)
    eq = np.abs(w - lo) < 1e-3
    for h in (8, 12, 18, 24, 36, 60):
        m = np.s_[H - h:H + h, H - h:H + h]
        print(p, 'half', h, 'equal to darkest plane R G B', np.round(eq[m].mean((0, 1)), 3), 'whole mean', np.round(w[m].mean((0, 1)), 0), 'darkest', np.round(lo[m].mean((0, 1)), 0), 'plane %d' % k, np.round(v[k][m].mean((0, 1)), 0))
    m = np.s_[H - 18:H + 18, H - 18:H + 18]
    u, c = np.unique(who[m][..., 1], return_counts=True); o = c.argsort()[::-1][:14]
    print('  the darkest plane, green, 36 px: %s; planes in all %d; within 4 of %d: %.2f' % (' '.join('%d:%d' % (u[i], c[i]) for i in o), len(u), k, (np.abs(who[m][..., 1] - k) <= 4).mean()))
    # map of equality, green
    e = eq[..., 1][::4, ::4]; print('\n'.join('  ' + ''.join('#' if q else '.' for q in r) for r in e))
    S = lambda a: a.repeat(6, 0).repeat(6, 1)
    f = G / f'out/{p}-sheet.png'; f.unlink(missing_ok=True)
    white = np.array([2.0, 1, 1.6])
    row = np.concatenate([S(x * white) for x in (v[k - 2], v[k], v[k + 2], w, lo)], 1)
    save_png(picture(row, 0, 700), f)

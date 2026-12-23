"""Question 3: what stays in place on the mirror patches, light or a property of the photosites?   python mirror.py OUT.npz

Every 4th plane of pass B, all four shots. In the two patches that hold the 19 sites which are not hot in the dark: each site's excess over the mean of its four same-colour
neighbours at two px, as a share of their mean (d), where the level is between 1,500 and 13,000 DN. Averaged by photosite over all shots and planes ("sensor") and, as the null, after moving
each plane's shares by its own amount of 2 to 12 px in steps of two ("scrambled", the same data with no fixed place)."""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-c25/experiments/quality-fixes-2026-12-18/qf-hotsites/scripts')
sys.dont_write_bytecode = True
import hs  # noqa: E402

hs.ROOT = __import__('pathlib').Path('C:/strehl-scratch/impl/qf-review-sternocera')
hs.TOOL = 'C:/strehl-scratch/impl/qf-hotsites/bin/strehl-raw-archive.exe'
CAP = 'C:/strehl-scratch/impl/rig/caps/sternocera/stack-1798032169768-651'
g = [x for x in hs.groups(CAP) if x['tier'] == 'base'][::4]
box = {'upper': (1850, 2300, 3900, 4400), 'lower': (4700, 4860, 4360, 4560)}
got = {k: [] for k in box}
for i, a in enumerate(hs.frames(CAP, [f for x in g for f in x['files']])):
    for k, (y0, y1, x0, x1) in box.items():
        got[k].append(a[y0 - 2:y1 + 2, x0 - 2:x1 + 2].copy())
res = {}
rng = np.random.default_rng(1)
for k, v in got.items():
    v = np.array(v, np.float32)
    r = (v[:, :-4, 2:-2] + v[:, 4:, 2:-2] + v[:, 2:-2, :-4] + v[:, 2:-2, 4:]) / 4
    mx = np.max([v[:, :-4, 2:-2], v[:, 4:, 2:-2], v[:, 2:-2, :-4], v[:, 2:-2, 4:], v[:, 2:-2, 2:-2]], 0)
    d = np.where((r > 1500) & (mx < 13000), v[:, 2:-2, 2:-2] / np.maximum(r, 1) - 1, np.nan)
    s = d.copy()
    for p in range(0, len(s), 4):
        q = 2 * rng.integers(-6, 7, 2)
        s[p:p + 4] = np.roll(s[p:p + 4], q, (1, 2))
    n = np.isfinite(d).sum(0)
    m, z = np.nanmean(d, 0), np.nanmean(s, 0)
    o = np.nanmean(d[::2], 0), np.nanmean(d[1::2], 0)
    e, w = np.nanmean(d[:len(d) // 2], 0), np.nanmean(d[len(d) // 2:], 0)
    ok = n > 60
    y0, _, x0, _ = box[k]
    yy, xx = np.mgrid[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]
    print(k, 'sites with over 60 readings', ok.sum())
    for c, sel in (('R', (yy % 2 == 0) & (xx % 2 == 0)), ('G1', (yy % 2 == 0) & (xx % 2 == 1)), ('G2', (yy % 2 == 1) & (xx % 2 == 0)), ('B', (yy % 2 == 1) & (xx % 2 == 1))):
        t = sel & ok & np.isfinite(e) & np.isfinite(w)
        print('  ', c, t.sum(), 'spread of the mean share: sensor %.4f scrambled %.4f' % (np.std(m[t]), np.nanstd(z[sel & np.isfinite(z)])), 'first half of the planes against the second, correlation %.3f' % np.corrcoef(e[t], w[t])[0, 1],
              'odd shots against even %.3f' % np.corrcoef(o[0][t], o[1][t])[0, 1], 'over +5 %%: %d, scrambled %d; under -5 %%: %d' % ((m[t] > .05).sum(), (z[sel & ok] > .05).sum(), (m[t] < -.05).sum()))
    res['m_' + k], res['n_' + k] = m, n
np.savez_compressed(sys.argv[1], **res)

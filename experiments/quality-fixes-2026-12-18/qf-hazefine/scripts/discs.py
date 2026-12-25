"""The flat green discs in the beetle's pits, old against new, by place.    python -B discs.py      (light)
Columns: today, the rule of today, from size 1, the sharp captured plane. 96 px, native x3, upright, one transform a row. Printed: over the middle 30 px, the green's mean light, its fine contrast
(0.8 less 3 px, rms over the light), and the change from the rule of today."""
import json
import sys
import cv2
import numpy as np
import own
sys.path.insert(0, '../../../../scripts')
import bench      # noqa: E402
S, F = 'G:/strehl-work/tb3-window/store2/beetle', 'G:/strehl-work/qf-hazefine/'
x, y, w, h = json.load(open(S + '/window.json'))['rect']
q, W, rows = np.load(F + 'out/judge-beetle.npz'), bench.Window(S), []
p = {n: np.stack([own.pic(np.fromfile(F + 'folds/mine-beetle-%s/light-card.f32' % n, '<f4').reshape(12, h, w), c) for c in (2, 1, 0)], 2) for n in ('off', 'old', 'new')}
for name, ux, uy in (('P1', 4963, 3598), ('P2', 4593, 3801), ('i', 4526, 3723), ('m', 5238, 3715)):
    i, j = ux - 2 * y, 9503 - uy - 2 * x
    s, m = np.s_[i - 48:i + 48, j - 48:j + 48], np.s_[i - 15:i + 15, j - 15:j + 15]
    k = int(q['pair'][i // 48, j // 48])
    pl = W._read(k)[:12]
    v = p | {'plane %d' % k: np.stack([own.pic(pl, c) for c in (2, 1, 0)], 2)}
    wh = 4 * np.median(v['plane %d' % k][s][28:68, 28:68].max(2))
    rows.append(np.hstack([np.pad((np.clip(np.rot90(a[s]) / wh, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).repeat(3, 0).repeat(3, 1), ((2, 2), (2, 2), (0, 0)), constant_values=255) for a in v.values()]))
    t = '%-3s upright origin (%d, %d), white at %.0f DN' % (name, ux - 48, uy - 48, wh)
    for n, a in v.items():
        g = a[..., 1]
        f = cv2.GaussianBlur(g, (0, 0), .8) - cv2.GaussianBlur(g, (0, 0), 3)
        t += ' | %s: light %.1f, fine %.1f %%' % (n, g[m].mean(), 100 * np.sqrt((f[m] ** 2).mean()) / g[m].mean())
    d = np.abs(p['new'] - p['old'])[..., 1][m]
    print(t + ' | new less rule: median %.2f, most %.1f DN' % (np.median(d), d.max()))
cv2.imwrite('../crops/discs.png', np.vstack(rows))

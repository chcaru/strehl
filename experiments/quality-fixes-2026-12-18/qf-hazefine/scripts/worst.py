"""Where the rule from size 1 is WORSE than the rule of today: the four cells a subject with the most foreign light added, picked by the measure, not by lot.    python -B worst.py      (light)
Columns: the rule of today, from size 1, the cell's sharp captured plane. 128 px, native x2, upright, one transform a row (white at 4 x the median of the plane's middle)."""
import json
import sys
import cv2
import numpy as np
import own
sys.path.insert(0, '../../../../scripts')
import bench      # noqa: E402
S, F, rows = 'G:/strehl-work/tb3-window/store2/', 'G:/strehl-work/qf-hazefine/', []
G = lambda v: cv2.GaussianBlur(v, (0, 0), 1.5)      # noqa: E731
for t in ('beetle', 'scarab'):
    x, y, w, h = json.load(open(S + t + '/window.json'))['rect']
    q, W = np.load(F + 'out/judge-%s.npz' % t), bench.Window(S + t)
    p = {n: np.stack([own.pic(np.fromfile(F + 'folds/mine-%s-%s/light-card.f32' % (t, n), '<f4').reshape(12, h, w), c) for c in (2, 1, 0)], 2) for n in ('old', 'new')}
    R, C = q['ok'].shape
    f = {n: (G(v[..., 1]) > np.maximum(1.2 * q['top'], q['top'] + 3))[:R * 48, :C * 48].reshape(R, 48, C, 48).mean((1, 3)) for n, v in p.items()}
    d = np.where(q['ok'], f['new'] - f['old'], 0)
    print('%s: judged cells with more foreign light by over 2 %% of their px: %d; with less: %d' % (t, (d > .02).sum(), (d < -.02).sum()))
    for i in np.argsort(-d, axis=None)[:4]:
        r, c = divmod(int(i), C)
        a, b, k = r * 48 + 24, c * 48 + 24, int(q['pair'][r, c])
        s = np.s_[max(a - 64, 0):a + 64, max(b - 64, 0):b + 64]
        pl = W._read(k)[:12]
        pl = np.stack([own.pic(pl, m) for m in (2, 1, 0)], 2)
        wh = 4 * float(np.median(pl[s][32:96, 32:96].max(2)))
        rows.append(np.hstack([np.pad((np.clip(np.rot90(v[s]) / wh, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).repeat(2, 0).repeat(2, 1), ((2, 2), (2, 2), (0, 0)), constant_values=255) for v in (p['old'], p['new'], pl)]))
        print('   upright origin (%d, %d), plane %d, white at %.0f DN: foreign px %.1f to %.1f %%' % (2 * y + a - 64, 9503 - 2 * x - b - 64, k, wh, 100 * f['old'][r, c], 100 * f['new'][r, c]))
cv2.imwrite('../crops/worst.png', np.vstack(rows))

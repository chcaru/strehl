"""The hold-out by eye: eight places of the green scarab's kept window, drawn by seed, never picked.    python -B keep-scarab.py      (light; after hold.py)
Rows 1 to 4: drawn from the lost cells; rows 5 to 8: from all judged cells. 128 px (the committed sheet is native x1), camera colour, one transform a row (white at 4 x the median of the plane's middle).
Columns: engine today, engine haze rule, part 1 (replay), form c 0.03 (replay), the sharp captured plane."""
import json
import sys
import cv2
import numpy as np
import own
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb3-window/scripts')
import bench      # noqa: E402
K, S = own.OUT + 'keep/', 'G:/strehl-work/tb3-window/store2/scarab'
x, y, w, h = json.load(open(S + '/window.json'))['rect']
q, z = np.load(own.OUT + 'out/hold-scarab.npz'), np.load(K + 'scarab-replay.npz')
rgb = lambda p: np.stack([own.pic(p, c) for c in (2, 1, 0)], 2)      # noqa: E731
col = [rgb(np.fromfile(K + 'scarab-%s/light-card.f32' % p, '<f4').reshape(12, h, w)) for p in ('off', 'haze')] + [np.moveaxis(z[n][::-1], 0, 2) for n in ('cf from 1', 'form .03')]
bw, g, rows = bench.Window(S), np.random.default_rng(7), []
inside = np.zeros_like(q['ok'])
inside[3:-3, 3:-3] = True
for m in (q['lost'] & inside, q['ok'] & inside):
    for r, c in g.permutation(np.argwhere(m))[:4]:
        pl, a, b = rgb(bw._read(int(q['pair'][r, c]))[:12]), r * 48 + 24, c * 48 + 24
        s = np.s_[a - 64:a + 64, b - 64:b + 64]
        wh = 4 * np.median(pl[s][32:96, 32:96].max(2))
        rows.append(np.hstack([np.pad((np.clip(np.rot90(v[s]) / wh, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).repeat(2, 0).repeat(2, 1), ((2, 2), (2, 2), (0, 0)), constant_values=255) for v in col + [pl]]))
        print('crop upright origin (%d, %d), plane %d, white at %.0f DN, lost %s' % (2 * y + a - 64, 9503 - 2 * x - b - 64, q['pair'][r, c], wh, q['lost'][r, c]))
cv2.imwrite('../crops/next-scarab.png', np.vstack(rows))

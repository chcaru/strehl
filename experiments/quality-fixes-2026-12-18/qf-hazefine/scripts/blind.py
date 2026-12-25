"""The blind sheet: twelve places a subject, drawn by lot, the rule of today against the rule from size 1, at full size.    python -B blind.py      (light; after judge.py)
Places: seed 20261224, from judge.py's judged cells, 4 cells in from the edge, no two nearer than 160 px. Six from ALL judged cells, six from the cells where the two folds differ by over 5 % of the light
in over 2 % of the px (a place where nothing differs tells the eye nothing). Which six is in the key too. Sides by lot.
Sheet: crops/blind-<window>.png, twelve rows, three columns: left, right, the sharpest captured plane of the cell. 128 px a crop, native x2 without resampling, camera colour, one transform a row
(white at 4 x the median of the plane's middle, power 1/2.2), upright. Key: crops/blind-key.json. THE SHEET DOES NOT SAY WHICH IS WHICH; look before you open the key."""
import json
import pathlib
import sys
import cv2
import numpy as np
import own
sys.path.insert(0, '../../../../scripts')
import bench      # noqa: E402
S, F = 'G:/strehl-work/tb3-window/store2/', 'G:/strehl-work/qf-hazefine/'
g, key = np.random.default_rng(20261224), {}
O = pathlib.Path('../crops')
for t in ('beetle', 'scarab'):
    x, y, w, h = json.load(open(S + t + '/window.json'))['rect']
    q, W = np.load(F + 'out/judge-%s.npz' % t), bench.Window(S + t)
    p = {n: np.stack([own.pic(np.fromfile(F + 'folds/mine-%s-%s/light-card.f32' % (t, n), '<f4').reshape(12, h, w), c) for c in (2, 1, 0)], 2) for n in ('old', 'new')}
    R, C = q['ok'].shape
    a, b = p['old'][..., 1], p['new'][..., 1]
    moved = (np.abs(b - a) > .05 * np.maximum(a, 5))[:R * 48, :C * 48].reshape(R, 48, C, 48).mean((1, 3)) > .02
    inside = np.zeros((R, C), bool)
    inside[4:-4, 4:-4] = True
    took, rows, key[t] = [], [], []
    for kind, m in (('any judged cell', q['ok'] & inside), ('a cell that differs', q['ok'] & inside & moved)):
        k = 0
        for r, c in g.permutation(np.argwhere(m)):
            if k == 6 or any(max(abs(r - i), abs(c - j)) * 48 < 160 for i, j in took):
                continue
            took.append((r, c))
            k += 1
    for n in g.permutation(12):
        r, c = took[n]
        i, j = r * 48 + 24, c * 48 + 24
        s = np.s_[i - 64:i + 64, j - 64:j + 64]
        pl = W._read(int(q['pair'][r, c]))[:12]
        pl = np.stack([own.pic(pl, k) for k in (2, 1, 0)], 2)
        wh = 4 * float(np.median(pl[s][32:96, 32:96].max(2)))
        side = ['old', 'new'][::1 if g.random() < .5 else -1]
        rows.append(np.hstack([np.pad((np.clip(np.rot90(v[s]) / wh, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).repeat(2, 0).repeat(2, 1), ((2, 2), (2, 2), (0, 0)), constant_values=255) for v in (p[side[0]], p[side[1]], pl)]))
        d = np.abs(b - a)[s]
        key[t].append(dict(row=len(rows), left=side[0], right=side[1], drawn='any judged cell' if n < 6 else 'a cell that differs', upright_origin=[int(2 * y + i - 64), int(9503 - 2 * x - j - 64)], plane=int(q['pair'][r, c]),
                           white_dn=round(wh), lost_today=bool(q['lost'][r, c]), px_that_differ_by_5_percent=round(float((d > .05 * np.maximum(a[s], 5)).mean()), 3), most_dn=round(float(d.max()), 1)))
    print(t, 'judged inside', int((q['ok'] & inside).sum()), 'of these differ', int((q['ok'] & inside & moved).sum()))
    for n in (0, 1):
        cv2.imwrite(str(O / ('blind-%s-%d.png' % (t, n + 1))), np.vstack(rows[6 * n:6 * n + 6]))
json.dump(key, open(O / 'blind-key.json', 'w'), indent=1)

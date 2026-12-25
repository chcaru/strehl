"""Where foreign light rises the most and falls the most, and places by lot, at full size.    python -B show.py <tag> <out.png> [cells a kind = 2]      (light; after read.py)
Columns: the rule of today, from size 1, the cell's sharp captured plane. 128 px, native, each px doubled, upright, one transform a row (white at 4 x the median of the plane's middle).
Rows: the cells that rise most, those that fall most, then judged cells drawn by lot (seed 11)."""
import sys
import cv2
import numpy as np
tag, out, *many = sys.argv[1:]
sys.argv[1:] = []
import read as r      # noqa: E402
many = int(many[0]) if many else 2
d, f = r.FOLDS[tag]
import json      # noqa: E402
x, y, w, h = json.load(open(d / 'window.json'))['rect']
W = r.bench.Window(d, place=[2 * v for v in (x, y, w, h)])
z, s2 = np.load(r.MINE / 'out' / ('hold-%s.npz' % tag)), np.load(r.MINE / 'out' / ('second-%s.npz' % tag))
P = {a: np.fromfile((f % a) + '/light-card.f32', '<f4').reshape(12, h, w) for a in ('old', 'new')}
g, ok = s2['change'], z['ok']
R, K = ok.shape
rise = np.argsort(-np.where(ok, g, -9), axis=None)[:many]
fall = np.argsort(np.where(ok, g, 9), axis=None)[:many]
lot = np.random.default_rng(11).choice(np.flatnonzero(ok), many, replace=False)
rows = []
for kind, cells in (('rises', rise), ('falls', fall), ('lot', lot)):
    for i in cells:
        a, b = divmod(int(i), K)
        a, b, k = a * 48 + 24, b * 48 + 24, int(z['pair'].flat[i])
        c = np.s_[max(a - 64, 0):a + 64, max(b - 64, 0):b + 64]
        rgb = lambda u: r.fold.picture(u)[::-1].transpose(1, 2, 0)[c]      # noqa: E731
        p = rgb(W._read(k)[:12])
        wh = 4 * float(np.median(p[32:96, 32:96].max(2)))
        rows.append(np.hstack([np.pad((np.clip(np.rot90(u) / wh, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).repeat(2, 0).repeat(2, 1), ((2, 2), (2, 2), (0, 0)), constant_values=255) for u in (rgb(P['old']), rgb(P['new']), p)]))
        print('%s %s: upright origin (%d, %d), plane %d, white at %.0f DN: foreign light new less old %+.1f points of px' % (tag, kind, 2 * y + a - 64, 9503 - 2 * x - b - 64, k, wh, 100 * g.flat[i]))
cv2.imwrite(out, np.vstack(rows))

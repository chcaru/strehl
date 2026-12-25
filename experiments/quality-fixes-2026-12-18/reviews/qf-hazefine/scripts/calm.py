"""The noise in calm cells, by eye and by a second yardstick.    python -B calm.py <beetle|scarab> ...      (light, under 3 GB; the lane's folds and its cells, read only)
The lane's figure: new noise over the rule's, in the ten calmest judged cells of 96 px. Here the same figure again from its folds, for every judged cell; beside it the noise of the cell's own
sharp captured plane, which is what the camera gave. The sheet: the worst calm cell and the worst judged cell: the rule of today, from size 1, the plane, and both folds of the noisy copy.
128 px round the cell, native, each px doubled, one transform a row (white at 4 x the median of the plane's middle)."""
import json
import pathlib
import sys
import cv2
import numpy as np
E = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(E / 'qf-pitfloor/scripts'), str(E.parents[2] / 'scripts')]
import bench      # noqa: E402
import own      # noqa: E402
G0, Q = 'G:/strehl-work/', 96
G = lambda v, s: cv2.GaussianBlur(v, (0, 0), s, borderType=cv2.BORDER_REPLICATE)      # noqa: E731
rows = []
for t in sys.argv[1:]:
    W = bench.Window(pathlib.Path(G0 + 'tb3-window/store2/' + t))
    x, y, w, h = W.about['rect']
    raw = lambda who, a: np.fromfile(G0 + 'qf-hazefine/folds/%s-%s-%s/light-card.f32' % (who, t, a), '<f4').reshape(12, h, w)      # noqa: E731
    z = np.load(G0 + 'qf-hazefine/out/judge-%s.npz' % t)
    R = {(k, a): raw(k, a) for k in ('mine', 'noisy') for a in ('off', 'old', 'new')}
    P = {k: own.pic(v) for k, v in R.items()}
    H, X = P['mine', 'off'].shape
    ok = z['ok'][:H // Q * 2, :X // Q * 2].reshape(H // Q, 2, X // Q, 2).all((1, 3))
    calm = {tuple(c) for c in z['calm']}
    out, light6 = [], np.maximum(G(P['mine', 'off'], 6), 8)
    for i, j in np.argwhere(ok):
        s = np.s_[i * Q:i * Q + Q, j * Q:j * Q + Q]
        d = {a: (P['noisy', a] - P['mine', a])[s] for a in ('off', 'old', 'new')}
        n = {a: float(np.sqrt((v ** 2).mean())) for a, v in d.items()}
        e = {a: float(np.sqrt(((v / light6[s]) ** 2).mean())) for a, v in d.items()}      # the lane's own measure: noise over the local light, px by px
        k = int(z['pair'][2 * i, 2 * j])
        v = W._read(k)
        q = np.s_[i * Q // 2:(i + 1) * Q // 2, j * Q // 2:(j + 1) * Q // 2]
        out.append((e['new'] / e['old'], i, j, n['off'], n['old'], n['new'], float(np.sqrt(np.maximum(v[12][q], 0).mean())), float(P['mine', 'old'][s].mean()), k, n['new'] / n['old'], (i, j) in calm))
    out.sort(reverse=True)
    r = np.array([o[0] for o in out])
    b = np.array([o[5] / o[6] for o in out])
    a = np.array([o[4] / o[6] for o in out])
    print('%s: %d cells | new over rule: median %.2f, 90 %% %.2f, most %.2f | noise over one plane\'s own: rule median %.2f, most %.2f; new median %.2f, most %.2f; cells over it: rule %d, new %d' % (
        t, len(out), np.median(r), np.percentile(r, 90), r.max(), np.median(a), a.max(), np.median(b), b.max(), (a > 1).sum(), (b > 1).sum()))
    first = next(o for o in out if o[-1])
    for what, o in (('worst calm', first), ('worst judged', out[0])):
        rr, i, j, n0, n1, n2, np1, light, k, dn, _ = o
        a, c = i * Q + Q // 2, j * Q + Q // 2
        s = np.s_[max(a - 64, 0):a + 64, max(c - 64, 0):c + 64]
        v = W._read(k)[:12]
        rgb = lambda u: np.stack([own.pic(u, m) for m in (2, 1, 0)], 2)[s]      # noqa: E731
        p = rgb(v)
        wh = 4 * float(np.median(p[32:96, 32:96].max(2)))
        row = [rgb(R['mine', 'old']), rgb(R['mine', 'new']), p, rgb(R['noisy', 'old']), rgb(R['noisy', 'new'])]
        rows.append(np.hstack([np.pad((np.clip(np.rot90(u) / wh, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).repeat(2, 0).repeat(2, 1), ((2, 2), (2, 2), (0, 0)), constant_values=255) for u in row]))
        print('   %s: %.2f times (%.2f in DN);'
              ' upright origin (%d, %d), plane %d, light %.0f DN, white at %.0f; noise DN: today %.2f, rule %.2f, new %.2f, the plane %.2f' % (
            what, rr, dn, 2 * y + a - 64, 9503 - 2 * x - c - 64, k, light, wh, n0, n1, n2, np1), flush=True)
cv2.imwrite(str(E / 'qf-hazefine/crops/calm.png'), np.vstack(rows))

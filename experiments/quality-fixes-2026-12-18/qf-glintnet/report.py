"""The net before and after, over the engine's own folds.     python report.py nets <window> <before> <after>  |  report.py crops <window> <before> <after> <file.jpg> <stops> x,y,shot ...

nets: the hunt's measure over the whole window, within 48 px of light over the long exposure's white in any plane, and further off; and the worst places of `before` with the count after.
crops: native crops of 80 px, doubled four times: the single shot, before, after. `shot` is a plane of the stack, or `-`: the plane whose finest detail is strongest over the crop's
dark part (the median of the cells of 8 px that no light over white touches)."""
from common import *


def got(name, arm): return np.load(OUT / 'folds' / f'{name}-{arm}.npy', mmap_mode='r')


def hot(name):
    p = OUT / f'hot-{name}.npy'
    if not p.exists():
        w = opened(name); a = np.zeros(w.shape, 'f4')
        for k in range(len(w.frames)): np.maximum(a, w.planes[k].max(-1), out=a)
        np.save(p, a > FULL)
    return cv2.distanceTransform(1 - np.load(p).astype('u1'), cv2.DIST_L2, 5)


def shots(w, cuts):
    """For each cut the plane with the strongest finest detail in its dark part; every plane read once."""
    e = np.zeros((len(cuts), len(w.frames)))
    for k in range(len(w.frames)):
        P, V = w._both(k)
        for n, c in enumerate(cuts):
            p, v = P[c][..., 1], V[c]; d = (p - cv2.GaussianBlur(p, (0, 0), 1.2))**2 / np.maximum(v, 1); d[p > 4000] = np.nan
            h, q = (m // 8 * 8 for m in d.shape); d = d[:h, :q].reshape(h // 8, 8, q // 8, 8).mean((1, 3)); e[n, k] = np.nanmedian(d) if np.isfinite(d).any() else 0
    return e.argmax(1)


if __name__ == '__main__':
    how, name, before, after = sys.argv[1:5]; w = opened(name); X, Y = w.where(0, 0)
    a, b = np.array(got(name, before)), np.array(got(name, after))
    if how == 'nets':
        near = hot(name) < 48; inner = np.zeros(near.shape, bool); inner[256:-256, 256:-256] = True; r = {}
        for n, v in ((before, a), (after, b)):
            r[n] = nets(v, name)
            for m, q in (('whole window', None), ('under 48 px from light over white', near), ('further off', ~near), ('256 px inside the cut edges', inner)): print(said(n[:14] + ' ' + m[:19], *r[n], q))
        s, o, _ = r[before]; m = cv2.dilate(s.astype('u1'), np.ones((9, 9), 'u1')); n, lab, _, mid = cv2.connectedComponentsWithStats(m); px = np.bincount(lab[s], minlength=n); po = np.bincount(lab[o], minlength=n)
        rank = [q for q in (px - po).argsort()[::-1][:14] if q]; now = np.bincount(lab[r[after][0]], minlength=n)
        print('worst places before, px of net before and after:', '; '.join('%d,%d %d %d' % (X + mid[q][0], Y + mid[q][1], px[q], now[q]) for q in rank))
        d = np.abs(a - b).max(-1); print('values moved by over 1 DN: %.2f %%, over 10 DN: %.2f %%, over 100 DN: %.3f %%; of the px moved by over 10 DN %.0f %% lie under 48 px from light over white' % (
            100 * (d > 1).mean(), 100 * (d > 10).mean(), 100 * (d > 100).mean(), 100 * near[d > 10].mean()))
        q = lambda v: .25 * (v[::2, ::2] + v[1::2, ::2] + v[::2, 1::2] + v[1::2, 1::2]); e = np.abs(q(a) - q(b)).max(-1); print('the mean of the four sites: moved by over 1 DN in %.3f %% of the quads' % (100 * (e > 1).mean()))
    else:
        rows, st, h = [], float(sys.argv[6]), 40; at = [s.split(',') for s in sys.argv[7:]]; at = [(int(x), int(y), k) for x, y, k in at]
        cuts = [np.s_[y - Y - h:y - Y + h, x - X - h:x - X + h] for x, y, _ in at]; best = shots(w, cuts) if any(k == '-' for _, _, k in at) else [0] * len(at)
        for (x, y, k), c, q in zip(at, cuts, best):
            k = q if k == '-' else w.numbers.index(int(k))
            rows.append(net.mat.row([net.mat.show(linear(np.array(v), name), st) for v in (w.planes[k][c], a[c], b[c])], ['shot %d' % w.numbers[k], '%d, %d before' % (x, y), 'after'], 4))
        half = (len(rows) + 1) // 2; col = [np.vstack(rows[:half]), np.vstack(rows[half:] + [np.zeros_like(rows[0])] * (2 * half - len(rows)))] if len(rows) > 3 else [np.vstack(rows)]
        cv2.imwrite(sys.argv[5], np.hstack(col)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90]); print(sys.argv[5], [r.shape for r in rows])

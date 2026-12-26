"""Z and R over a whole picture, in tiles. python scan.py <kind> <subject> [z|r|zr]
kind: linear (whole master), final (the owner's chosen), seen (window as developed), nolayer (the same without the glint
layer). Writes <scratch>/<kind>-<subject>-z.npy and -r.npy: a row for each place, x, y in MASTER px:
rank, x, y, px, x0, y0, w, h, then for z the channel and the mode, for r the shift of red (x, y) and of blue."""
import sys

import lines as L
from lines import mat
import numpy as np

OUT = mat.G / 'qf-hunt2/h4'
WIN = {'seen': 'today', 'nolayer': 'today-no-layer', 'finished': 'today'}


def reader(kind, s):
    """size (h, w), corner in the master, and a function (x, y, w, h) in its own px giving codes."""
    if kind == 'linear':
        return (9504, 6336), (0, 0), lambda x, y, w, h: L.codes(mat.linear(s, x, y, w, h))
    if kind == 'final':
        return mat.final_shape(s), mat.frame(s), lambda x, y, w, h: mat.final(s, x, y, w, h).astype('f4') / 257
    if kind.startswith('m'):                                      # another whole master by its folder: m3 = at +3 stops
        import tifffile
        t = tifffile.memmap(mat.G / 'qf-glintring/out' / s.replace('.', '-') / 'master.tiff', mode='r')
        st = float(kind[1:] or 0)
        return t.shape[1::-1], (0, 0), lambda x, y, w, h: L.codes(np.rot90(np.array(t[x:x + w, t.shape[1] - y - h:t.shape[1] - y]), 1), st)
    a = mat.finished(s) if kind == 'finished' else mat.seen(s, WIN.get(kind, 'today'))
    if kind == 'bright':
        a = mat.seen(s, 'today', 'bright')
    f = L.codes if kind == 'finished' else lambda v: np.array(v, 'f4')
    return a.shape[:2], mat.corner(s), lambda x, y, w, h: f(a[y:y + h, x:x + w])


def tiles(H, W, n=1024, pad=80):
    for y in range(0, H, n):
        for x in range(0, W, n):
            x0, y0 = max(x - pad, 0), max(y - pad, 0)
            x1, y1 = min(x + n + pad, W), min(y + n + pad, H)
            yield x, y, x0, y0, x1 - x0, y1 - y0, np.s_[y - y0:min(y + n, H) - y0, x - x0:min(x + n, W) - x0]


if __name__ == '__main__':
    mat.guard()
    kind, s, which = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else 'zr')
    (H, W), (X, Y), read = reader(kind, s)
    Z, R, lit = [], [], 0
    for x, y, x0, y0, w, h, in_ in tiles(H, W):
        a = read(x0, y0, w, h)
        light = a[..., 1] > 12
        lit += int(light[in_].sum())
        if light[in_].mean() < .001:
            continue
        ys, xs = in_[0].start, in_[1].start
        if 'z' in which:
            z, what = L.zipper(a, x0 + X, y0 + Y)
            for p in L.places(z[in_]):
                i, j = int(p[2]) + ys, int(p[1]) + xs
                q = z[max(i - 4, 0):i + 5, max(j - 4, 0):j + 5]
                k = what[max(i - 4, 0):i + 5, max(j - 4, 0):j + 5].ravel()[q.argmax()]
                Z.append((p[0], p[1] + x + X, p[2] + y + Y, *p[3:4], p[4] + x + X, p[5] + y + Y, *p[6:], k // 3, k % 3))
        if 'r' in which:
            r, b, c, n, g = L.register(a)
            for i, m in enumerate((r, b)):
                if np.isfinite(m).sum() < 200:
                    continue
                vx, vy = m * c, m * n
                # the slow part (lens, light): least squares of a constant vector from shifts known across lines only
                ok = np.isfinite(m)
                f = lambda u: L.cv2.GaussianBlur(np.where(ok, u, 0).astype('f4'), (0, 0), 90)
                cc, nn, cn, mc, mn = f(c * c), f(n * n), f(c * n), f(m * c), f(m * n)
                e = .02 * (cc + nn) + 1e-6
                d = (cc + e) * (nn + e) - cn * cn
                ux, uy = ((nn + e) * mc - cn * mn) / d, ((cc + e) * mn - cn * mc) / d
                left = np.where(ok, m - (ux * c + uy * n), 0)
                score = np.where(np.abs(left) >= .75, np.abs(left) * np.minimum(g, 40), 0)
                for p in L.places(score[in_], 2, 12):
                    a_, b_ = int(p[2]) + ys, int(p[1]) + xs
                    bx = np.s_[p[5] + ys:p[5] + ys + p[7], p[4] + xs:p[4] + xs + p[6]]
                    on = score[bx] > 0
                    R.append((p[0], p[1] + x + X, p[2] + y + Y, p[3], p[4] + x + X, p[5] + y + Y, *p[6:],
                              i, float(np.median(np.abs(left[bx][on]))), float(np.median(np.abs(m[bx][on]))), float(g[bx][on].mean())))
    for name, q in (('z', Z), ('r', R)):
        if name in which:
            q = np.array(sorted(q, reverse=True), 'f8')
            np.save(OUT / f'{kind}-{s}-{name}.npy', q)
            print(kind, s, name, 'places', len(q), 'px flagged', int(q[:, 3].sum()) if len(q) else 0, 'lit px', lit,
                  'share %.5f %%' % (100 * q[:, 3].sum() / max(lit, 1) if len(q) else 0), flush=True)

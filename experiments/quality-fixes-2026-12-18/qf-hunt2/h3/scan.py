"""The whole of a picture through steps.py, in tiles.   python scan.py <name> [...]   writes G:/strehl-work/qf-hunt2/h3/<name>.npz

Names: linear-<s>  final-<s>  finished-<s>  nolayer-<s>  seen-<s>  shot-<s>-<k>  fold-<s>  arm-<qf-scarabfaults fold>  out-<folder of qf-glintring/out>"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                   # first: it sets the thread limits before numpy      # noqa: E402

import numpy as np                                                                                                              # noqa: E402
import tifffile                                                                                                                 # noqa: E402

import steps as S                                                                                                               # noqa: E402

OUT = pathlib.Path('G:/strehl-work/qf-hunt2/h3')
T, P = 1024, 48


def source(name):
    """crop(x, y, w, h) in codes, the corner in master px, and the size."""
    kind, s = name.split('-', 1)
    if kind == 'linear':
        return (lambda x, y, w, h: S.codes(mat.linear(s, x, y, w, h))), (0, 0), (6336, 9504)
    if kind == 'out':
        a = tifffile.memmap(mat.G / 'qf-glintring/out' / s / 'master.tiff', mode='r')
        return (lambda x, y, w, h: S.codes(np.rot90(np.array(a[x:x + w, a.shape[1] - y - h:a.shape[1] - y]), 1))), (0, 0), (6336, 9504)
    if kind == 'final':
        H, W = mat.final_shape(s)
        return (lambda x, y, w, h: mat.final(s, x, y, w, h).astype('f4') / 257), mat.frame(s), (W, H)
    if kind == 'shot':
        s, k = s.rsplit('-', 1)
        X, Y = mat.corner(s)
        a = S.codes((mat.plane(s, int(k)) / mat.WHITE) @ np.array(mat.MATRIX[s], 'f4').T)
    elif kind == 'arm':                                      # the scarab's window folded again by qf-scarabfaults, one switch at a time
        X, Y = mat.corner('scarab')
        w = np.load(mat.G / 'qf-scarabfaults/arr' / ('fold-%s.npy' % s), mmap_mode='r')
        M = np.array(mat.MATRIX['scarab'], 'f4').T
        H, W = w.shape[:2]
        return (lambda x, y, w_, h: S.codes((np.array(w[y:y + h, x:x + w_]) / mat.WHITE) @ M)), (X, Y), (W, H)
    elif kind == 'fold':                                     # the merge before the finish (no restoration, no glint layer)
        X, Y = mat.corner(s)
        w = mat._window(s).whole
        M = np.array(mat.MATRIX[s], 'f4').T
        H, W = w.shape[:2]
        return (lambda x, y, w_, h: S.codes((np.array(w[y:y + h, x:x + w_]) / mat.WHITE) @ M)), (X, Y), (W, H)
    else:
        X, Y = mat.corner(s)
        a = mat.seen(s) if kind == 'seen' else mat.finished(s, {'finished': 'today', 'nolayer': 'today-no-layer'}[kind])
    H, W = a.shape[:2]
    f = (lambda q: np.asarray(q, 'f4')) if kind in ('seen', 'shot') else S.codes
    return (lambda x, y, w, h: f(np.array(a[y:y + h, x:x + w]))), (X, Y), (W, H)


_k = {}


def kernels(n):
    """Rows of a blurred stripe pattern at the frequencies j / 8 and at 7 / 16, one row for every fourth px."""
    if n not in _k:
        c = np.arange(2, n, 4)[:, None]
        x = np.arange(n)[None]
        g = np.exp(-(x - c)**2 / 32.)
        g /= g.sum(1, keepdims=True)
        _k[n] = {j: (g * np.exp(-2j * np.pi * j / 16 * x)).astype('c8') for j in (0, 2, 4, 6, 7, 5, 8, 9, 10)}
    return _k[n]


def weave(p):
    """[period 2, 4, 16/7] each [y / 4, x / 4]: strength in codes, ratio, way."""
    import cv2
    h, w = p.shape[:2]
    KX, KY = kernels(w), kernels(h)
    out = [np.zeros((3, len(KY[0]), len(KX[0])), 'f4') for _ in range(3)]
    for c in range(3):
        v = p[..., c] - cv2.GaussianBlur(p[..., c], (0, 0), 3)
        X = {j: v @ KX[j].T for j in KX}
        M = {}

        def amp(i, j):
            i, j = i % 16, j % 16
            if (j > 8 and j != 9 and j != 10) or i not in KX or j not in KY:
                i, j = -i % 16, -j % 16                      # the mirror frequency has the same strength in a real picture
            if i not in KX or j not in KY:                   # one of the two past the half: made on the spot
                kx = KX[i] if i in KX else np.conj(KX[-i % 16])
                ky = KY[j] if j in KY else np.conj(KY[-j % 16])
                return np.abs(ky @ (v @ kx.T))**2
            if (i, j) not in M:
                M[i, j] = np.abs(KY[j] @ X[i])**2
            return M[i, j]
        for o, f in zip(out, (8, 4, 7)):
            for n, (i, j) in enumerate(((f, 0), (0, f), (f, f), (f, -f))):
                if f == 8 and n == 3:
                    continue
                a = amp(i, j) * (1 if f == 8 else 4)
                if n == 0:
                    near = ((i - 2, 0), (i, 2), (i, -2), (i - 2, 2))
                elif n == 1:
                    near = ((0, j - 2), (2, j), (-2, j), (2, j - 2))
                else:
                    near = ((i - 2, j), (i, j - 2 * np.sign(j)), (i - 2, j - 2 * np.sign(j)), (i - 2, j + 2 * np.sign(j)))
                b = sum(amp(*q) for q in near) / 4 * (1 if f == 8 else 4)
                r = a / (b + .01)
                g = (r > 25) & (np.sqrt(a) > o[0])
                o[0][g], o[1][g], o[2][g] = np.sqrt(a)[g], r[g], c * 4 + n
    return out


def scan(name):
    import cv2
    crop, (X, Y), (W, H) = source(name)
    R, B, lit, Z = [], [[], [], []], 0, []
    for y in range(0, H, T):
        for x in range(0, W, T):
            x0, y0 = max(x - P, 0), max(y - P, 0)
            p = np.ascontiguousarray(crop(x0, y0, min(x + T + P, W) - x0, min(y + T + P, H) - y0))
            w, h = min(T, W - x), min(T, H - y)
            lit += int((p[y - y0:y - y0 + h, x - x0:x - x0 + w].max(2) > 12).sum())
            r = S.runs(p)
            gx = np.where(r[:, 0] == 0, r[:, 2], r[:, 3]) + x0
            gy = np.where(r[:, 0] == 0, r[:, 3], r[:, 2]) + y0
            k = (gx >= x) & (gx < x + w) & (gy >= y) & (gy < y + h)
            r[:, 2] += np.where(r[:, 0] == 0, x0, y0)
            r[:, 3] += np.where(r[:, 0] == 0, y0, x0)
            R.append(r[k])
            p = p[:p.shape[0] // 4 * 4, :p.shape[1] // 4 * 4]
            for b, o in zip(B, weave(p)):
                m = (o[0] >= 2).astype('u1')
                n, l, st, _ = cv2.connectedComponentsWithStats(m)
                if n > 1:
                    from scipy import ndimage as nd
                    for i, (a, c) in enumerate(nd.maximum_position(o[0], l, range(1, n)), 1):
                        xx, yy = c * 4 + 2 + x0, a * 4 + 2 + y0
                        if x <= xx < x + w and y <= yy < y + h:
                            b.append((xx, yy, o[0][a, c], o[1][a, c], st[i, 4] * 16, o[2][a, c]))
    r = np.concatenate(R)
    r[:, 2] += np.where(r[:, 0] == 0, X, Y)                  # everything in master px from here
    r[:, 3] += np.where(r[:, 0] == 0, Y, X)
    B = [np.array(b, 'f8').reshape(-1, 6) + [X, Y, 0, 0, 0, 0] for b in B]
    np.savez(OUT / (name + '.npz'), runs=r, w2=B[0], w4=B[1], w229=B[2], lit=lit, corner=(X, Y), size=(W, H))
    m = S.merged(r)
    print('%-22s lit %5.1f Mpx, runs %6d, places %6d, cornered %5d | weave 2 px %d (%.3f %% of lit), 4 px %d, 2.29 px %d'
          % (name, lit / 1e6, len(r), len(m), (m[:, 7] > 0).sum(), len(B[0]), 100 * B[0][:, 4].sum() / lit, len(B[1]), len(B[2])), flush=True)


if __name__ == '__main__':
    mat.guard()
    for n in sys.argv[1:]:
        scan(n)

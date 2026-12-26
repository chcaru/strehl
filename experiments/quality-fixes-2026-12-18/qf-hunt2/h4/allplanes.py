"""One pass over every placed plane of a window. python allplanes.py <subject>
1. For each plane: the signed alternation of red, green and blue (columns, rows, checker) as a share of the level, the
   mean over all px over 1 % of white that lie in this plane's sharp cells and over all such px. A difference in light
   between the four shots shows here whatever the picture is.
2. The same alternation's product with itself 7 px on (see lines.locked), summed: its root is what the plane carries
   of any pattern locked to the lattice, also one that changes sign from place to place.
3. The strongest bright line over all planes at each px (<scratch>/lines-<subject>.npy), codes, for the twins."""
import sys

import lines as L
from lines import mat
import numpy as np

if __name__ == '__main__':
    mat.guard()
    s = sys.argv[1]
    M = np.array(mat.MATRIX[s], 'f4')
    H, W = mat.shape(s)
    X, Y = mat.corner(s)
    best = np.argmax(np.asarray(mat.energy(s)), 0)
    best = np.repeat(np.repeat(best, 16, 0), 16, 1)
    best = np.pad(best, ((0, H - best.shape[0]), (0, W - best.shape[1])), mode='edge')
    top = np.zeros((H, W), 'f2')
    out = []
    sx = (1 - 2 * ((np.arange(W) + X) & 1)).astype('f4')[None]
    sy = (1 - 2 * ((np.arange(H) + Y) & 1)).astype('f4')[:, None]
    for k in range(mat.count(s)):
        p = mat.plane(s, k)
        r = [k]
        for c in range(3):
            v = np.ascontiguousarray(p[..., c]) / mat.WHITE
            lev = L.cv2.GaussianBlur(v, (0, 0), 3)
            ok = (lev > .01) & (lev < .8)
            a, b = L.second(v, 1), L.second(v, 0)
            own = ok & (best == k)
            for d, (lx, ly) in ((a * sx, (7, 0)), (b * sy, (0, 7)), (L.second(a, 0) * sx * sy, (7, 0))):
                q = np.clip(d / np.maximum(lev, .01), -.3, .3)
                both = ok & np.roll(ok, (ly, lx), (0, 1))
                m = float((q * np.roll(q, (ly, lx), (0, 1)))[both].mean()) if both.any() else 0
                r += [float(q[ok].mean()) if ok.any() else 0, float(q[own].mean()) if own.sum() > 2000 else np.nan,
                      np.sign(m) * abs(m)**.5]
        g = L.codes(np.maximum(p @ M[1] / mat.WHITE, 0))
        top = np.maximum(top, L.ridges(np.ascontiguousarray(g))[0].astype('f2'))
        out.append(r)
        del p
    np.save(L.mat.G / f'qf-hunt2/h4/lines-{s}.npy', top)
    o = np.array(out)
    np.save(L.mat.G / f'qf-hunt2/h4/shots-{s}.npy', o)
    names = [f'{c}{m}' for c in 'RGB' for m in 'xyc']
    for j, t in enumerate(('signed mean, all lit px', 'signed mean, sharp cells', 'locked at 7 px, root')):
        q = o[:, 1 + j::3] * 100
        print(s, t, ', per cent of level: median over planes, then the largest and its plane')
        for i, n in enumerate(names):
            v = np.nan_to_num(q[:, i])
            print('   ', n, '%6.3f' % np.nanmedian(q[:, i]), '%6.2f' % v[np.abs(v).argmax()], 'plane', int(np.abs(v).argmax()))

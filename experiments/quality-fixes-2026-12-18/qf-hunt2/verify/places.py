"""h5-1, h5-2, h5-4, h4-2, last test: at the px where the extra (or the missing) light is greatest, which planes hold as much light as the merge, and does the merge lie on the floor?

ball: the merge's light blurred by 6 px, by colour, against every plane's there. Named: the planes that hold 0.9 of it in all three colours, the nearest of them to the sharp plane.
hollow: of the px in the hole (40 px round) where the merge has under 0.6 of the sharp shot's green: the share that lies on the least value of all planes; and in other px as light.
"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
from engine import mat, np, cv2, g, PLACES, OUT, load, merge
from stream import DOF

if __name__ == '__main__':
    mat.guard(2.4)
    for s, fs in (('dragonfly', ('h5-1', 'h4-2')), ('beetle', ('h5-4',))):
        X, Y = mat.corner(s); W = merge(s); V = np.load(OUT / f'{s}-veil.npz')['V'].astype('f4'); P = []
        for f in fs:
            for x, y in PLACES[f][s]:
                i, j = (y - Y) // 2, (x - X) // 2; b = np.s_[i - 20:i + 20, j - 20:j + 20]; q = np.unravel_index(V[b].argmax(), V[b].shape); P.append((f, x, y, 2 * (i - 20 + q[0]), 2 * (j - 20 + q[1])))
        cut = lambda a, i, j: g(np.ascontiguousarray(a[i - 30:i + 31, j - 30:j + 31]).astype('f4'), 6)[30, 30]
        T = np.array([cut(W, p[3], p[4]) for p in P]); R = np.zeros((len(P), mat.count(s), 3))
        for k in range(mat.count(s)):
            p = mat.plane(s, k)
            for n, q in enumerate(P): R[n, k] = cut(p, q[3], q[4])
        for n, (f, x, y, i, j) in enumerate(P):
            k0 = mat.sharp(s, j + X, i + Y); r = (R[n] / np.maximum(T[n], 1)).min(1); ok = np.flatnonzero(r >= .9)
            print(f, (x, y), 'peak at', (j + X, i + Y), 'sharp %d (depth of field %d) | merge' % (k0, DOF[s]), T[n].round(0), 'sharp shot', R[n, k0].round(0), '| planes that hold 0.9 of it:', ('%d of %d, the nearest %+d away, the median %+d' % (len(ok), len(r), ok[np.abs(ok - k0).argmin()] - k0, np.median(ok) - k0)) if len(ok) else 'none; the best holds %.2f, %+d away' % (r.max(), r.argmax() - k0))
        if s == 'dragonfly':
            lo, = load(s, 'lo')
            for x, y in PLACES['h5-2'][s]:
                i, j = y - Y, x - X; k = mat.sharp(s, x, y); b = np.s_[i - 40:i + 40, j - 40:j + 40]; p = np.array(mat.plane(s, k)[b]); w, l = W[b], lo[b]
                m = g(w, 1.2)[..., 1] < .6 * g(p, 1.2)[..., 1]; fl = w <= l * 1.0005 + .5
                print('h5-2', (x, y), 'plane %d: %d of 6400 px hold under 0.6 of the shot\'s green: shot' % (k, m.sum()), np.median(p[m], 0).round(0), 'merge', np.median(w[m], 0).round(0), 'floor', np.median(l[m], 0).round(0), '| on the floor R G B %', (100 * fl[m].mean(0)).round(0), '| the other px %', (100 * fl[~m].mean(0)).round(0))

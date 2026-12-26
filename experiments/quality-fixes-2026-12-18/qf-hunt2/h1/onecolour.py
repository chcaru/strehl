"""Points that stand out in one colour only, over whole masters: no shot needed.   python -B onecolour.py <subject> [comp|<folder of qf-glintring/out>]
Camera colours of the finished linear master. A point: a local top (7 x 7) of red, green or blue after a blur of 0.8 px. Its height over the middle of
the ring 5 to 7 px round it, as a share of the ring. One-coloured: a height of 0.5 or more in one colour, and no more than a tenth of that in both others.
And seen: L .15 or more and D 5 or more in plain sRGB at the picture's own gain. comp: the window's sharp shots, where such points should not be."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from whole import *

R = np.hypot(*np.mgrid[-7:8, -7:8])
RING = np.argwhere((R >= 5) & (R <= 7.3)) - 7


def points(a, s):
    inv = np.linalg.inv(np.array(mat.MATRIX.get(s, mat.MATRIX['beetle']), 'f4').T).astype('f4')
    D, L = odd(mat.show(a * GAIN[s]))
    c = cv2.GaussianBlur((a @ inv).astype('f4'), (0, 0), .8)
    out = []
    for ch in range(3):
        v = c[..., ch]
        i, j = np.nonzero((v == cv2.dilate(v, np.ones((7, 7)))) & (cv2.dilate(D, np.ones((3, 3))) >= 5) & (L >= .15))
        k = (i > 8) & (j > 8) & (i < len(v) - 9) & (j < v.shape[1] - 9)
        i, j = i[k], j[k]
        if not len(i):
            continue
        ring = np.median(c[i[:, None] + RING[:, 0], j[:, None] + RING[:, 1]], 1)
        h = (c[i, j] - ring) / np.maximum(ring, 1e-4)
        o = np.delete(h, ch, 1).max(1)
        out.append(np.stack([np.full(len(i), ch), i, j, h[:, ch], o, D[i, j]], 1))
    return np.concatenate(out) if out else np.zeros((0, 6))


def told(name, P):
    ok = P[:, 3] >= .5
    one = ok & (P[:, 4] <= .1 * P[:, 3])
    print('%-26s points %6d | one-coloured: red %4d of %5d, green %4d of %5d, blue %4d of %5d' % (name, ok.sum(), *sum(([(one & (P[:, 0] == c)).sum(), (ok & (P[:, 0] == c)).sum()] for c in range(3)), [])), flush=True)
    return P[one]


if __name__ == '__main__':
    mat.guard(1.8)
    s, what = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'whole'
    if what == 'comp':
        X, Y = mat.corner(s)
        for name, a in (('finished window', mat.finished(s)), ('without the layer', mat.finished(s, 'today-no-layer')), ('rule, no layer', mat.finished(s, 'rule-no-layer')), ('sharp shots', np.load(OUT / f'{s}-comp.npy', mmap_mode='r'))):
            q = told(s + ' ' + name, np.concatenate([points(np.array(a[y:y + 860]), s) + (0, y, 0, 0, 0, 0) for y in range(0, a.shape[0] - 860, 840)]))
            np.save(OUT / f'one-{s}-{name.replace(" ", "-").replace(",", "")}.npy', q)
    else:
        if what != 'whole':
            mat.MASTER[s] = pathlib.Path('G:/strehl-work/qf-glintring/out') / what / 'master.tiff'
        q = told(s + ' ' + what, np.concatenate([points(mat.linear(s, 0, y, 6336, 1000), s) + (0, y, 0, 0, 0, 0) for y in range(0, 8504, 984)]))
        q = q[np.argsort(-q[:, 5] * np.minimum(q[:, 3], 4))]
        np.save(OUT / f'whole-{s}-one{"" if what == "whole" else what}.npy', np.c_[q[:, 5], q[:, 2], q[:, 1], q[:, 0], q[:, 3], q[:, 4]])
        for z in q[:12]:
            print('   %s %d,%d  height %.1f, others %.2f, D %.0f' % (('red', 'green', 'blue')[int(z[0])], z[2], z[1], z[3], z[4], z[5]))

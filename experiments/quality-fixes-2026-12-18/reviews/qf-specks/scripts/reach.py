"""qf-review-specks: which one-shot strikes reach the master, with the switch off and on.

    python -I reach.py <run off> <run on> <warp map> <sites npy: plane shot x y ...> <out npy>

A site goes to the master through the stack's own map and its shot's measured position. Read there, in DN of the base shot
(the master times 15871): the largest of the 5 x 5 px round it, per colour, less the median of the ring 8 to 10 px out,
off and on. Control: the same 25 px beside. Columns: X, Y, off, on (the colour with the most), beside off, colour."""
import re
import sys

import numpy as np
import tifffile

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap


def placer(run, mp):
    M, O = cap.read_map(mp), cap.offsets(run)
    cover = float(re.findall(r'field of view scaled to ([0-9.]+)', open(run + '/run.log', encoding='utf-8', errors='replace').read())[-1])

    def f(p, m, x, y):
        o = (O[p][0] or cap.OFF)[m]
        a, b = M[p]
        z = (((x - o[0] + .5 - cap.W / 2) + 1j * (y - o[1] + .5 - cap.H / 2)) / 2 - b) / a / cover
        return 2 * z.real + cap.W / 2 - .5, 2 * z.imag + cap.H / 2 - .5
    return f


yy, xx = np.mgrid[-10:11, -10:11]
D = np.maximum(abs(yy), abs(xx))


def read(A, X, Y, c=None):
    X, Y = int(round(X)), int(round(Y))
    if not (10 <= X < cap.W - 10 and 10 <= Y < cap.H - 10):
        return np.full(3, np.nan)
    w = A[Y - 10:Y + 11, X - 10:X + 11] * 15871
    return np.array([w[..., k][D <= 2].max() - np.median(w[..., k][D >= 8]) for k in range(3)])


if __name__ == '__main__':
    A, B = (tifffile.imread(r + '/master.tiff')[..., :3] for r in sys.argv[1:3])
    f = placer(sys.argv[1], sys.argv[3])
    S = np.load(sys.argv[4])
    out = []
    for s in S:
        X, Y = f(*(int(v) for v in s[:4]))
        a, b = read(A, X, Y), read(B, X, Y)
        q = np.maximum(read(A, X + 25, Y), read(A, X - 25, Y))
        k = int(np.nanargmax(a)) if np.isfinite(a).any() else 0
        out.append((X, Y, a[k], b[k], q[k], k))
    R = np.array(out)
    np.save(sys.argv[5], R)
    v = np.isfinite(R[:, 2])
    print(len(S), 'sites,', int(v.sum()), 'inside the picture; over 20 DN off', int((R[v, 2] - R[v, 4] > 20).sum()), 'on', int((R[v, 3] - R[v, 4] > 20).sum()))

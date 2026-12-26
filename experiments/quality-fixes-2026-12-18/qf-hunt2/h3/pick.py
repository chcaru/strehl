"""The worst places of a scan by its own rank.   python pick.py <scan> S|W <how many> [skip] [grid]     (grid: only runs on even gaps)"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat                                                                                                                      # noqa: E402

import numpy as np                                                                                                              # noqa: E402

import steps as S                                                                                                               # noqa: E402


def places(name, what, n, skip=0, grid=False):
    z = np.load('G:/strehl-work/qf-hunt2/h3/%s.npz' % name)
    if what == 'S':
        r = z['runs']
        q = S.merged(r[r[:, 2] % 2 == 0] if grid else r, 40)
        q = [(int(a[0]), int(a[1]), '%s%dx%d%s' % ('ul'[int(a[4])], a[5], a[6], 'c' if a[7] else '')) for a in q]
    else:
        w = z['w2']
        out = []
        for a in w[np.argsort(-w[:, 2])]:
            if all(max(abs(a[0] - b[0]), abs(a[1] - b[1])) > 40 for b in out):
                out.append(a)
        q = [(int(a[0]), int(a[1]), 'A%.0f' % a[2]) for a in out]
    X, Y = z['corner']
    W, H = z['size']
    e = 300 if name.split('-')[0] not in ('linear', 'final', 'out') else 0
    q = [a for a in q if X + e <= a[0] < X + W - e and Y + e <= a[1] < Y + H - e]
    return q[skip:skip + n], len(q)


if __name__ == '__main__':
    mat.guard()
    import look
    name, what, n, skip = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 0
    q, total = places(name, what, n, skip, 'grid' in sys.argv)
    s = name.split('-')[2] if name.startswith('out') else name.split('-')[1]
    s = {'gs': 'scarab', 'dfly': 'dragonfly', 'jav': 'second'}.get(s, s)
    print(name, what, 'of', total, q)
    out = 'G:/strehl-work/qf-hunt2/h3/%s-%s-%d.jpg' % (name, what, skip)
    look.page(out, s, 80, 3, 1. if s == 'beetle' else 0., [a[:2] for a in q], [str(skip + i + 1) + ' ' + a[2] for i, a in enumerate(q)])

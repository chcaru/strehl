"""Crops of the places: the sharp shot, the shot with the nearest colour, the merge without the glint layer, the merge, as developed.
    python -B sheet.py <subject> <variant> <how many> <least F> [from]"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import importlib
import sys

s, variant, n, low = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
start = int(sys.argv[5]) if len(sys.argv) > 5 else 0
sys.argv = ['count', s, str(low)]
from count import *

STOPS = {'beetle': -2.6, 'scarab': -.4, 'dragonfly': 0}[s]
arm = variant if variant.startswith(('today', 'rule')) else 'today'


def line(x, y, half=24, zoom=5):
    """x, y in window px."""
    x0, y0 = int(np.clip(x - half, 0, W - 2 * half)), int(np.clip(y - half, 0, H - 2 * half))
    k = mat.sharp(s, x + X, y + Y)
    z = np.load(OUT / f'{s}-{variant}.npz')
    t = np.argmin(np.hypot(z['i'] - y, z['j'] - x))
    q = int(z['which'][t])
    cut = lambda a: np.array(a[y0:y0 + 2 * half, x0:x0 + 2 * half])
    cells = [mat.show(mat.shot(s, m, x0 + X, y0 + Y, 2 * half, 2 * half), STOPS) for m in (k, q if q >= 0 else k)]
    cells += [mat.show(cut(mat.finished(s, 'today-no-layer')), STOPS), mat.show(cut(mat.finished(s, arm)), STOPS), cut(mat.seen(s, arm))]
    return mat.row(cells, [f'shot {k}', f'shot {q}, nearest', 'no layer', arm + ' linear', f'seen {x + X},{y + Y}'], zoom), k, q


if __name__ == '__main__':
    mat.guard(1.6)
    p, c, *_ = found(variant, arm)
    out = []
    for u, (score, x, y, px, nar) in enumerate(p[start:start + n]):
        r, k, q = line(x, y)
        z = np.load(OUT / f'{s}-{variant}.npz')
        m = (abs(z['i'] - y) < 4) & (abs(z['j'] - x) < 4) & (z['F'] < 900)
        print('%d  %d,%d  score %.0f  %d px, narrow %d  D %.1f  F %.1f  Fall %.1f  shot %d, nearest %d' % (u + start + 1, x + X, y + Y, score, px, nar, z['D'][m].max(), z['F'][m].max(), z['A'][m][z['F'][m].argmax()], k, q))
        out.append(r)
    for a in range(0, len(out), 5):
        f = OUT / f'sheet-{s}-{variant}-{int(low)}-{start + a + 1}.png'
        cv2.imwrite(str(f), np.vstack(out[a:a + 5])[..., ::-1])
        print(f)
    import psutil
    print('peak GB %.2f' % (psutil.Process().memory_info().peak_pagefile / 2**30))

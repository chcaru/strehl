"""Crops of the places of whole.py: the sharp shot where a window holds the place, the merge, the chosen picture.
    python -B wsheet.py <subject> linear|final <how many> [from] | <subject> at x,y x,y ..."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import sys

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from whole import *


def line(s, x, y, half=24, zoom=5, alike=True):
    """alike: shot and merge are lit up to the chosen picture's light (its 95th part in a hundred), by one factor for both."""
    x0, y0, n = x - half, y - half, 2 * half
    m = mat.linear(s, x0, y0, n, n)
    c = picture(s, 'final', x0, y0, n, n) if s in mat.FINAL else None
    g = np.quantile(light(DEC[c]), .95) / max(np.quantile(light(m), .95), 1e-6) if alike and c is not None else GAIN[s]
    cells, names = [], []
    if s in mat.SUBJECTS:
        X, Y = mat.corner(s)
        H, W = mat.shape(s)
        if X <= x0 < X + W - n and Y <= y0 < Y + H - n:
            k = mat.sharp(s, x, y)
            cells, names = [mat.show(mat.shot(s, k, x0, y0, n, n) * g)], [f'shot {k}']
        else:
            cells, names = [np.zeros((n, n, 3), np.uint8)], ['no window']
    cells.append(mat.show(m * g)); names.append(f'merge {x},{y} x{g:.1f}')
    if c is not None:
        cells.append(c); names.append('chosen')
    return mat.row(cells, names, zoom)


if __name__ == '__main__':
    mat.guard(1.6)
    s, what = sys.argv[1:3]
    if what == 'at':
        P = [tuple(map(int, a.split(','))) for a in sys.argv[3:]]
        tag = 'at-%d-%d' % P[0]
    else:
        n, a = int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 0
        P = [(int(q[1]), int(q[2])) for q in np.load(OUT / f'whole-{s}-{what}.npy')[a:a + n]]
        tag = f'{what}-{a}'
    R = [line(s, *p) for p in P]
    R += [np.zeros_like(R[0])] * (len(R) % 2)
    h = (len(R) + 1) // 2
    for u in range(0, h, 5):
        f = OUT / f'w-{s}-{tag}-{u}.png'
        cv2.imwrite(str(f), np.vstack([np.hstack(R[2 * v:2 * v + 2]) for v in range(u, min(u + 5, h))])[..., ::-1])
        print(f)

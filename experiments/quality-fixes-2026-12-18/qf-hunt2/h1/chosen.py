"""Hues in a chosen picture that its own master does not hold.   python -B chosen.py <subject> [control]
For each odd px of the chosen picture (D >= 8, L >= .25, beside light): the least distance, square to the direction of the colour, from the px's a, b to
that of the master's 3 x 3 px there and their 3 x 3 and 5 x 5 means, at the px's own lightness. So more or less saturation costs nothing: only another hue
does. P >= 8 counts. control: the master itself through a strong grade (saturation x 1.6, light x 8 with a shoulder) in the chosen picture's place."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from whole import *


def graded(a):
    y = np.clip(light(a), 1e-6, None)[..., None]
    c = np.clip(y + (a - y) * 1.6, 0, None)
    return mat.show(c * (1 - np.exp(-8 * y)) / y)


def square(want, have):
    """The part of `want` square to `have`; all of it if they point apart."""
    n = np.linalg.norm(have, axis=-1)
    dot = (want * have).sum(-1)
    side = abs(want[..., 0] * have[..., 1] - want[..., 1] * have[..., 0]) / np.maximum(n, 1e-6)
    return np.where((dot <= 0) | (n < .5), np.linalg.norm(want, axis=-1), side)


def search(s, control=False):
    x0, y0, x1, y1 = area(s, 'final' if not control else 'linear')
    rows, px = [], []
    for y in range(y0, y1, 1000):
        a, b = max(y - 30, y0), min(y + 1030, y1)
        m = mat.linear(s, x0, a, x1 - x0, b - a)
        p = graded(m) if control else picture(s, 'final', x0, a, x1 - x0, b - a)
        D, L = odd(p)
        i, j = np.nonzero((D >= TD) & (L >= TL) & near_light(p))
        if not len(i):
            continue
        t = DEC[p[i, j]]
        at, want = light(t), lab(t)[:, 1:]
        best = np.full(len(i), 999, 'f4')
        H, W = D.shape
        for Q, u, v in [(m, u, v) for u in (-1, 0, 1) for v in (-1, 0, 1)] + [(cv2.blur(m, (3, 3)), 0, 0), (cv2.blur(m, (5, 5)), 0, 0)]:
            c = np.clip(Q[np.clip(i + u, 0, H - 1), np.clip(j + v, 0, W - 1)], 0, None)
            best = np.minimum(best, square(want, lab(c * (at / np.maximum(light(c), 1e-7))[:, None])[:, 1:]))
        P = np.zeros_like(D)
        P[i, j] = best
        on = P >= 8
        rows += [(q[0], q[1] + x0, q[2] + a, *q[3:]) for q in places(on, np.minimum(D, P) * on) if y <= q[2] + a < y + 1000]
        k = (i + a >= y) & (i + a < y + 1000)
        px.append(np.stack([j + x0, i + a, D[i, j], best, *want.T], 1)[k].astype('f4'))
    return sorted(rows, reverse=True), np.concatenate(px)


if __name__ == '__main__':
    mat.guard(1.8)
    s, control = sys.argv[1], len(sys.argv) > 2
    R, A = search(s, control)
    print(s, 'control' if control else 'chosen', 'odd px beside light %d, of another hue than the master (P 8 or more) %d, places %d; middle P %.1f' % (len(A), (A[:, 3] >= 8).sum(), len(R), np.median(A[:, 3])))
    if not control:
        np.save(OUT / f'whole-{s}-hue.npy', np.array(R))
        np.save(OUT / f'huepx-{s}.npy', A)
        for q in R[:20]:
            print('%.0f  %d,%d  %d px, narrow %d' % q)

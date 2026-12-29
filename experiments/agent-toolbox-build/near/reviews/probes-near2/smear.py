"""A light of one or two px that a change smears: does `fallen` name it? python -B smear.py
First the place that the picture lane found, 4068,5271 in blue, in its own two files. Then narrow lights of the scarab's finished picture, blurred in their own colour alone, 60 px apart.
The px measure beside it is mine: the brightest px within 1 px less the median of the ring from 2.8 to 5.6 px, and it fell where under four fifths is kept."""
import numpy as np
import cv2
from base import COL, IN, R, high
from bench import fallen
F = 'G:/strehl-work/qf-mends/out/finished-%s.npy'
RING = (R > 2.8) & (R < 5.6)
ri, rj = np.nonzero(RING)


def peak(a):
    """The px measure over a whole picture in steps of 255."""
    a = np.ascontiguousarray(a, np.float32)
    ring = np.stack([np.roll(a, (6 - i, 6 - j), (0, 1)) for i, j in zip(ri[::3], rj[::3])])
    return a - np.median(ring, 0)


old, new = (np.load(F % n, mmap_mode='r') for n in ('both-3', 'both-4'))
print('the files', old.shape, old.dtype)
for dx, dy in ((0, 0), (0, 181), (-44, 181), (44, -181), (0, -181)):                 # the place is given in the photograph's address; the file may begin elsewhere
    x, y = 4068 + dx, 5271 + dy
    a, b = (np.float32(v[y - 40:y + 41, x - 40:x + 41, :3]) / 257 for v in (old, new))
    if abs(a - b).max() < 3 or abs(a - b)[36:45, 36:45].max() < 3:
        continue
    print('moved at', x, y, 'blue px, old and new:', a[37:44, 37:44, 2].max().round(1), b[37:44, 37:44, 2].max().round(1), '| mean less ring:', high(a)[38:43, 38:43, 2].max().round(1), high(b)[38:43, 38:43, 2].max().round(1),
          '| px less ring:', peak(a)[38:43, 38:43, 2].max().round(1), peak(b)[38:43, 38:43, 2].max().round(1))
    at = np.s_[y - 300:y + 301, x - 300:x + 301]
    for least in (6, 5, 4, 3, 2):
        f = fallen(np.array(old[at]), np.array(new[at]), least=least)
        near = [(p.x - 300, p.y - 300, p.colour, p.before, p.after) for p in f.all if abs(p.x - 300) < 6 and abs(p.y - 300) < 6]
        print(f'  least={least}: {len(f.all)} named in 601 px about it; within 5 px of it: {near}')
for n0, n1 in (('newer', 'both-3'), ('both-3', 'both-4')):
    a, b = np.load(F % n0, mmap_mode='r'), np.load(F % n1, mmap_mode='r')
    if a.shape == b.shape:
        s = np.s_[1500:3700, 2000:4200]
        print(n0, 'to', n1, 'over 2200 px of it: named with least=6, 4, 3:', [len([p for p in fallen(np.array(a[s]), np.array(b[s]), least=q).all if p.after < p.before]) for q in (6, 4, 3)])

a = np.array(np.load(IN / 'finished-newer.npy', mmap_mode='r')[2000:3600, 2400:4000, :3])
f = np.float32(a) / 257
pk, hi = peak(f), high(f)
rng = np.random.default_rng(29)
narrow = lambda i, j, c: (f[i - 2:i + 3, j - 2:j + 3, c] > f[i, j, c] - pk[i, j, c] / 2).sum() <= 5         # px that stand over half of its height
top = (f >= cv2.dilate(f, np.ones((3, 3), np.uint8))) & (pk > 12) & (f < 235)
top[:40] = top[-40:] = False
top[:, :40] = top[:, -40:] = False
some, taken = np.argwhere(top), []
for i, j, c in some[rng.permutation(len(some))]:
    if len(taken) == 400:
        break
    if narrow(i, j, c) and all(max(abs(i - s), abs(j - t)) >= 60 for s, t, _ in taken):
        taken.append((i, j, c))
for sigma in (.7, 1., 1.5):
    g = f.copy()
    for i, j, c in taken:
        s = np.s_[i - 9:i + 10, j - 9:j + 10, c]
        d = np.hypot(*np.mgrid[-9:10, -9:10])
        t = np.clip((5 - d) / 1.5, 0, 1)
        g[s] = f[s] * (1 - t) + t * cv2.GaussianBlur(f[s], (0, 0), sigma)
    q = peak(g)
    b = np.uint16(np.clip(g * 257 + .5, 0, 65535))
    for least in (6, 3):
        named = {}
        for p in fallen(a, b, least=least).all:
            if p.after < p.before:
                named.setdefault((p.y // 30, p.x // 30), []).append(p)
        has = lambda i, j, c: any(p.colour == COL[c] and abs(p.y - i) <= 2 and abs(p.x - j) <= 2 for u in (-1, 0, 1) for v in (-1, 0, 1) for p in named.get((i // 30 + u, j // 30 + v), []))
        rows = [(hi[i - 1:i + 2, j - 1:j + 2, c].max(), q[i - 1:i + 2, j - 1:j + 2, c].max() / pk[i, j, c], has(i, j, c)) for i, j, c in taken]
        fell = [r for r in rows if r[1] < .8]
        said = lambda lo, up: f'{sum(r[2] for r in fell if lo <= r[0] < up)} of {sum(lo <= r[0] < up for r in fell)}'
        print(f'blurred by {sigma}, least={least}: {len(taken)} narrow lights of 12 steps or more at the px; {len(fell)} keep under four fifths there, in the middle {np.median([r[1] for r in fell]) if fell else 1:.2f}. '
              f'Named: mean height under 6: {said(-99, 6)}; 6 to 12: {said(6, 12)}; over 12: {said(12, 999)}', flush=True)

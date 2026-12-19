"""Review qf-restack: a second, independent pit counter (not the hunt's pits.py).

    python -I holes.py <a.npy> [...]        python -I holes.py --control <a.npy>

A hole: a pixel whose brightest channel is under 0.004 of reference white (0.8 nits) while at least 6 of its 8
neighbours have a brightest channel over 0.2 of reference white (41 nits). Counted per pixel, then joined by
8-connectivity into holes. Reads PQ arrays (Rec.2020, 10 bit). Fooled by a real dark pore of one or two pixels
inside a glint (counted) and by a hole larger than about three pixels across (its inner pixels have dark
neighbours; only its rim pixels count).

--control plants five 1 x 1 and five 2 x 2 black holes into a copy of the given array's brightest 512 px strip
(the five largest bright blobs) and reports how many of the ten are found.
"""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'qf-restack' / 'scripts'))
from rv import pq_to_rel  # noqa: E402


def holes(rel):
    mx = rel.max(-1)
    dark = mx < 0.004
    bright = (mx > 0.2).astype(np.int32)
    nb = ndi.convolve(bright, np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]]), mode='constant')
    hit = dark & (nb >= 6)
    lab, n = ndi.label(hit, structure=np.ones((3, 3)))
    return n, int(hit.sum()), lab


def run(path):
    a = np.load(path, mmap_mode='r')
    total, pix = 0, 0
    for y0 in range(0, a.shape[0], 1024):
        y1 = min(a.shape[0], y0 + 1024)
        ya, yb = max(0, y0 - 1), min(a.shape[0], y1 + 1)
        rel = pq_to_rel(np.asarray(a[ya:yb]))
        n, p, lab = holes(rel)
        inner = lab[y0 - ya:y0 - ya + (y1 - y0)]
        ids = np.unique(inner[inner > 0])
        total += len(ids)
        pix += int((inner > 0).sum())
    print('%s holes %d pixels %d' % (path, total, pix))


def control(path):
    a = np.load(path, mmap_mode='r')
    h = a.shape[0]
    best, by = -1, 0
    for y0 in range(0, h - 512, 512):
        s = np.asarray(a[y0:y0 + 512:8, ::8]).max(-1)
        v = int((s > 600).sum())
        if v > best:
            best, by = v, y0
    rel = pq_to_rel(np.asarray(a[by:by + 512])).copy()
    mx = rel.max(-1)
    core = ndi.binary_erosion(mx > 0.5, iterations=3)
    ys, xs = np.nonzero(core)
    rng = np.random.default_rng(11)
    pick = rng.choice(len(ys), 10, replace=False)
    n0, p0, _ = holes(rel)
    for k, i in enumerate(pick):
        s = 1 if k < 5 else 2
        rel[ys[i]:ys[i] + s, xs[i]:xs[i] + s] = 0
    n1, p1, lab = holes(rel)
    found = sum(1 for i in pick if lab[ys[i], xs[i]] > 0)
    print('control on %s rows %d..%d: before %d holes; ten planted; after %d holes; planted found %d of 10' % (
        path, by, by + 512, n0, n1, found))


if __name__ == '__main__':
    if sys.argv[1] == '--control':
        control(sys.argv[2])
    else:
        for p in sys.argv[1:]:
            run(p)

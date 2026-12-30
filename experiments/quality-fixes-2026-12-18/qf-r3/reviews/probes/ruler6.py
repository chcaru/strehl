"""The ruler and the readers for question 6 (`../question-6.md`). No place, no figure and no outcome of any window stands here.

Rows and columns i, j are px of the upright merge. The finished picture's address is x = j + 44, y = i - 181; the kept array of it lacks the 44.
Import it from a program that has set its memory guard and its lane's folders. It writes nothing."""
import os
import sys
import cv2
import numpy as np
import tifffile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 5))
G = 'G:/strehl-work/'
KEPT = G + 'qf-mends/store/through/green-scarab-a2-af04061c57ee-8ccb7fcf3872d7/'
os.environ['REMAKE_WORK'] = KEPT                                                # the finish reads its kept wide field there
sys.path.insert(0, os.path.join(ROOT, 'finishes', 'green-scarab-a2'))
import finals                                                                   # noqa: E402
import light as finish                                                          # noqa: E402

FLOOR, COUNTS, GONE, HELD, NEAR, ROUND = 30, 20, .25, .8, 1.5, 43
alpha = np.load(KEPT + 'alpha.npy', mmap_mode='r')                              # 128 and more is the animal
file = np.load(G + 'qf-mends/out/finished-both-5.npy', mmap_mode='r')           # the finished file, 16 bits
restored = np.rot90(tifffile.memmap(G + 'qf-scarabglints/mixed-final/master.tiff', mode='r'), 1)
WIDE = np.load(KEPT + 'wide-90.npy')
# camera colours to the master's: light @ MATRIX. Fitted by least squares; one camera and one master, so one matrix
MATRIX = np.float32([[1.8075e-04, -1.9470e-05, -3.7384e-06], [-1.8784e-05, 1.08189e-04, -2.34639e-05], [-3.7094e-05, -7.7973e-05, 2.41625e-04]])
yy, xx = np.mgrid[-7:8, -7:8]
RING = np.argwhere((np.hypot(yy, xx) >= 4) & (np.hypot(yy, xx) <= 7))


class At:
    """An array that stands for the square of the whole that begins at row i, column j."""
    def __init__(self, v, i, j):
        self.v, self.i, self.j = v, i, j

    def __getitem__(self, c):
        return self.v[c[0].start - self.i:c[0].stop - self.i, c[1].start - self.j:c[1].stop - self.j]


def cut(v, i, j, n, corner=(0, 0)):
    """n x n px from i, j with the 43 px round them that the look reads. corner: the row and column at which the array v begins."""
    a, b = i - ROUND - corner[0], j - ROUND - corner[1]
    if min(a, b) < 0 or a + n + 2 * ROUND > v.shape[0] or b + n + 2 * ROUND > v.shape[1]:
        raise IndexError('the array does not reach there')
    return np.array(v[a:a + n + 2 * ROUND, b:b + n + 2 * ROUND], np.float32)


def look(v, i, j, n, blur=True):
    """The finish's last row over n x n px; v from `cut`, in the master's colours. blur=False: without its blur at dark skin."""
    M = finish.Master.__new__(finish.Master)
    M.K, M.fields, (M.H, M.W) = 1., {finals.A['wide']: WIDE}, alpha.shape
    M.v, M.a = At(np.float32(v), i - ROUND, j - ROUND), At(cut(alpha, i, j, n), i - ROUND, j - ROUND)
    return np.float32((M.window(i, i + n, j, j + n, finals.A if blur else finals.A | {'quiet': 0.}) * 65535 + .5).astype(np.uint16)) / 257


def in_file(i, j, n):
    return np.float32(file[i - 181:i - 181 + n, j:j + n]) / 257


def heights(v):
    """The ruler, for each colour by itself: the light after a blur of .7 px, less the middle of the ring 4 to 7 px off."""
    b = cv2.GaussianBlur(np.float32(v), (0, 0), .7)
    p = np.pad(b, ((7, 7), (7, 7), (0, 0)), 'reflect')
    h, w = b.shape[:2]
    return b - np.median(np.stack([p[a:a + h, c:c + w] for a, c in RING]), 0)


def at(h, i, j):
    """Red, green, blue at a spot: in each colour the highest of 3 x 3 px."""
    return h[i - 1:i + 2, j - 1:j + 2].reshape(-1, 3).max(0)


def tops(h, q, floor=FLOOR):
    """In colour q alone: the tops of 3 x 3 px of `floor` or more, 10 or more in a second colour, at most 7 px wide at half height."""
    c, out = h[..., q], []
    for i, j in np.argwhere((c >= floor) & (c == cv2.dilate(c, np.ones((3, 3), np.uint8)))):
        if min(i, j) < 9 or i >= c.shape[0] - 9 or j >= c.shape[1] - 9 or np.sort(at(h, i, j))[1] < 10:
            continue
        _, lab = cv2.connectedComponents(np.uint8(c[i - 6:i + 7, j - 6:j + 7] >= c[i, j] / 2))
        if np.ptp(np.argwhere(lab == lab[6, 6]), 0).max() + 1 <= 7:
            out.append((int(i), int(j), float(c[i, j])))
    return out


def lights(one, two):
    """The lights of two shots, from their heights WITHOUT the look's blur: [((i, j) in the first, (i, j) in the second, height, colour)].
    A light has a top of 30 or more in one and the same colour in both shots, at most 1.5 px apart. Every colour is asked. Tops of
    several colours within 3 px of each other are one light, and the highest names its place."""
    some = []
    for q in range(3):
        free = tops(two, q)
        for a in tops(one, q):
            d = [np.hypot(a[0] - b[0], a[1] - b[1]) for b in free]
            if d and min(d) <= NEAR:
                b = free.pop(int(np.argmin(d)))
                some.append((a[:2], b[:2], min(a[2], b[2]), q))
    out = []
    for p in sorted(some, key=lambda p: -p[2]):
        if all(np.hypot(p[0][0] - k[0][0], p[0][1] - k[0][1]) > 3 for k in out):
            out.append(p)
    return out


def word(state, low):
    """What a state has of a light. state, low: red, green, blue; low is the weaker shot in each colour, with the blur on like every state."""
    own = low >= COUNTS
    if not own.any():
        return 'no colour counts'
    share = state[own] / low[own]
    return 'gone' if (share < GONE).all() else 'held' if (share >= HELD).all() else 'between'


def pair(small, large):
    """The sharp pair of a tile, as the place of its first plane, or None. small, large: for each plane in order, the sum over the 20 and the 68 px
    square round the tile's middle of the squares of bench.sharpest's `_finest(root(green))`, px of the animal alone."""
    def named(has):
        m = np.array([np.median(has[max(k - 1, 0):k + 2]) for k in range(len(has))])
        best = np.flatnonzero(m >= .8 * m.max())
        return int(m.argmax()) if m.max() >= 1.5 * np.median(m) and best[-1] - best[0] <= 12 else None
    a, k = named(small), named(large)
    if a is None or k is None or abs(a - k) > 5 or not 2 <= k <= len(large) - 3:
        return None
    return min(k, max((k - 1, k + 1), key=lambda q: large[q]))


def spot(v, i, j, light, wide=1.):
    """A round spot laid into light: `light` (red, green, blue) more at its middle, a bell of `wide` px."""
    a, b = np.ogrid[:v.shape[0], :v.shape[1]]
    return v + np.exp(-((a - i) ** 2 + (b - j) ** 2) / (2 * wide * wide))[..., None].astype(np.float32) * np.float32(light)

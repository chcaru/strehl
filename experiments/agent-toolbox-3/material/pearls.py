"""Glints as the lens itself drew them: the stack read along the animal's own surface, shifted by some planes, where every glint is a round disc.
Everything in 'pearls' is captured light; 'both' adds the discs' light to the sharp picture.
    python planes.py stern 2 && python pearls.py OUT-DIR [PLANES=-12] [SMOOTH=40]"""
import glob
import sys

import cv2
import numpy as np

import kit
from tree import Tree

out, dz, soft = sys.argv[1], float((sys.argv + [-12])[2]) if len(sys.argv) > 2 else -12., float(sys.argv[3]) if len(sys.argv) > 3 else 40.
F = sorted(glob.glob(str(kit.G / 'planes/stern/p*.npy')))


def along(z, step=2):
    """The light of the stack at plane z(x, y), between the two nearest planes kept."""
    t = np.clip(z / step, 0, len(F) - 1.001)
    a = np.floor(t).astype(np.int16)
    f = (t - a).astype(np.float32)[..., None]
    o = np.zeros((*z.shape, 3), np.float32)
    for i in range(len(F)):
        A, B = a == i, a == i - 1
        if A.any() or B.any():
            p = np.load(F[i]).astype(np.float32)
            o += p * (A[..., None] * (1 - f) + B[..., None] * f)
    return o


m = np.maximum(kit.small('stern', 2) - 2.9e-4, 0)
k = kit.keep('stern', 2)
z, _ = kit.depth('stern', 2)
on = (k > .5).astype(np.float32)
B = lambda a: cv2.GaussianBlur(a, (0, 0), soft)      # noqa: E731
z = B(z * on) / np.maximum(B(on), 1e-3)
p = np.maximum(along(z + dz) - 2.9e-4, 0)
y = kit.lum(p)
T = Tree(y, stops=10, floor=1e-3)
UM = 2 * kit.PITCH / kit.LIFE['stern']
dia = 2 * np.sqrt(T.area / np.pi) * UM
top = T.stat(y)
base = T.H[T.par]
t, rows = T.pick(T.canon & (dia > 40) & (dia < 700) & (top > 1.3 * base) & (T.long < 3 * T.short))
form = np.maximum(T.regain(T.spread(t, (rows, np.zeros(len(rows), np.float32)))), 0)
disc = p * (np.maximum(y - form, 0) / np.maximum(y, 1e-9))[..., None]
print(len(rows), 'discs; light in them', round(float(disc.sum() / p.sum()), 3), 'of the plane')
R = lambda a: np.rot90(a).copy()      # noqa: E731
W = .20
im = dict(capture=kit.show(R(m), W, R(k)), pearls=kit.show(R(p), W, R(k)), both=kit.show(R(m + 1.5 * disc), W, R(k)))
for n, v in im.items():
    kit.save(v, f'{out}/pearls-{n}.jpg', 93)
kit.save(cv2.resize(np.hstack(list(im.values())), None, fx=.33, fy=.33, interpolation=cv2.INTER_AREA), f'{out}/pearls-row.jpg', 93)
P = dict(neck=(1300, 1000), mirror=(700, 2350), back=(1000, 3100), brush=(2150, 2150))
kit.sheet([[(f'{q}: {n}; ({x},{yy})', v[yy:yy + 400, x:x + 400]) for n, v in im.items()] for q, (x, yy) in P.items()], f'{out}/pearls-crops.jpg')

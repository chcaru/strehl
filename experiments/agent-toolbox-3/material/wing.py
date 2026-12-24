"""A dragonfly's wing without its dust: things picked by what they are, taken off down to their feet, the membrane behind filled from its neighbours.
    python wing.py OUT-DIR        half size; the whole wing about a minute on one core"""
import sys
import time

import cv2
import numpy as np

import kit
import traits
from fill import fill
from tree import Tree

out = sys.argv[1]
LEVEL = 9.6e-4
X0, Y0, X1, Y1 = 700, 200, 4752, 3060
q = np.maximum(kit.small('dfly', 2) - LEVEL, 0)[Y0:Y1, X0:X1]
k = kit.keep('dfly', 2)[Y0:Y1, X0:X1]
y = kit.lum(q)
g = np.log2(y + 4e-4).astype(np.float32)
g = np.minimum(g, cv2.GaussianBlur(g, (0, 0), 12) + 1.5)
s, _ = traits.line(g, 41, 3, 20)                                   # trait: how much a vein runs through here
t = time.time()
T = Tree(y, stops=8, floor=3e-4)
c = T.crisp()                                                       # stops over which the outline stays the same: a flake has a wall, a sheen has none
el, fil = T.long / np.maximum(T.short, 1), T.area / (np.pi / 4 * T.long * T.short + 1)
S = T.stat(np.clip(s, -1, 3))
Z = q / np.maximum(q.sum(-1, keepdims=True), 1e-9)
TOUCH = [(2140, 870), (2070, 790), (2045, 1010), (2290, 870)]             # four flakes touched: their colour is what 'a flake' means here
flakes = np.median(np.concatenate([Z[b - 8:b + 9, a - 8:a + 9].reshape(-1, 3) for a, b in TOUCH]), 0)
print('colour of the touched flakes, shares of r g b:', flakes.round(3))
C = T.stat(np.abs(Z - flakes).sum(-1))                                      # how far from it, pixel by pixel
flake = (T.area >= 60) & (T.area < 20000) & (c > .9) & (T.width > 3) & (fil > .5) & (el < 5) & (C < .20)
speck = (T.area < 60) & (T.area >= 2) & (c > .7) & (S < .45) & (C < .30)
fibre = (T.area < 900) & (T.area >= 20) & (c > .8) & (el > 4) & (T.width > 1) & (T.long < 60) & (S < .5)
b = T.best(np.where((flake | speck | fibre) & T.canon, c, 0), 4.0)
_, rows = T.pick(b)
th, rows = T.foot(rows, 1.7)
hole = cv2.dilate((th >= 0).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
vein = (s > .75) & ~(T.pick(b & flake)[0] >= 0)
hole &= ~vein
print(len(rows), 'things,', round(100 * hole.mean(), 1), '% of the box,', round(time.time() - t, 1), 's after the trait')
# the membrane behind: only from clean places that are not half a stop brighter than their surroundings
f = np.log2(y + 3e-4).astype(np.float32)
base = fill(f[..., None], hole | vein)[..., 0]
low = cv2.GaussianBlur(base, (0, 0), 8)
near = cv2.dilate(hole.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
good = ~vein & (f < low + .5)
e = fill(q, hole, good=good)
# grain: the clean membrane's own fine structure, carried from a place 97 px away and scaled to the light it lands on (moved, not made)
v = cv2.GaussianBlur(e, (0, 0), 3)
r = np.where((hole | vein | near)[..., None], 0, (e - v) / (kit.lum(v)[..., None] + 3e-4)).clip(-.6, .6)
was = hole.copy()
for dy, dx in ((97, 0), (0, 97), (-97, 0), (0, -97), (61, 61)):
    m = np.roll(r, (dy, dx), (0, 1))
    use = hole & (np.abs(m).sum(-1) > 0)
    e = np.where(use[..., None], np.maximum(e + m * (kit.lum(v)[..., None] + 3e-4), 0), e)
    hole = hole & ~use
a = cv2.GaussianBlur(was.astype(np.float32), (0, 0), 1.0)[..., None]           # soft edge, inside the thing's own foot
e = q * (1 - a) + e * a
W = .10
A, B = kit.show(q, W, k), kit.show(e, W, k)
kit.save(A, f'{out}/wing-before.jpg', 93)
kit.save(B, f'{out}/wing-after.jpg', 93)
kit.save(cv2.resize(np.vstack([A, B]), None, fx=.42, fy=.42, interpolation=cv2.INTER_AREA), f'{out}/wing.jpg', 92)
P = dict(membrane=(1500, 1500), spot=(420, 700), veins=(2600, 600), dense=(1950, 450))
kit.sheet([[(f'{n}: {l}, half size, at ({x + X0},{yy + Y0})', im[yy:yy + 400, x:x + 400]) for l, im in (('capture', A), ('cleaned', B))] for n, (x, yy) in P.items()], f'{out}/wing-crops.jpg')

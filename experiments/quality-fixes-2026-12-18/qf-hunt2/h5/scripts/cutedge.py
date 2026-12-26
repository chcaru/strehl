"""Where a chosen picture's animal ends against pure black: how high is the step, and does the master's light go on across it?
    python cutedge.py <second|beetle|scarab>
Along the outline of the largest black ground (strongest colour under 2 of 255), read 2 to 4 px inside and 2 to 4 px outside.
A step is seen when the inside is 20 of 255 or more. Smooth skin that ends there is no fault, so the master is read too: the
same light on both sides (ratio 0.7 or more) means that the cut runs through a glow and not along the animal."""
import mat  # first: it sets the thread limits
import sys
import cv2
import numpy as np
from scipy import ndimage as nd

mat.guard()
s = sys.argv[1]
H, W = mat.final_shape(s)
fx, fy = mat.frame(s)
G = np.zeros((H, W), 'u1')
for y in range(0, H, 500):
    f = mat.final(s, 0, y, W, min(500, H - y))[..., :3]
    G[y:y + 500] = (f >> 8 if f.dtype == np.uint16 else f).max(2)
black = G < 2
lab, n = nd.label(black)
size = np.bincount(lab.ravel())
size[0] = 0
ground = np.isin(lab, np.flatnonzero(size > 100000))
del lab
near = lambda a, r: cv2.dilate(a.astype('u1'), np.ones((2 * r + 1, 2 * r + 1), 'u1')) > 0
inside, outside = near(ground, 4) & ~near(ground, 1), ground & near(~ground, 4) & ~near(~ground, 1)
edge = ground & near(~ground, 1)
ys, xs = np.nonzero(edge)
print(s, 'outline px', len(ys))
rows = []
for y in range(0, H, 64):                               # pieces of 64 px of the outline
    for x in range(0, W, 64):
        b = np.s_[y:y + 64, x:x + 64]
        if edge[b].sum() < 40 or inside[b].sum() < 60 or outside[b].sum() < 60:
            continue
        X, Y = x + fx, y + fy
        hh, ww = G[b].shape
        if X < 0 or Y < 0 or X + ww > 6336 or Y + hh > 9504:
            continue
        m = mat.linear(s, X, Y, ww, hh).max(2) * mat.WHITE
        i, o = np.median(m[inside[b]]), np.median(m[outside[b]])
        rows.append((np.median(G[b][inside[b]]), i, o, X + 32, Y + 32))
r = np.array(rows)
seen = r[:, 0] >= 20
glow = seen & (r[:, 2] >= .7 * r[:, 1])
print(' pieces', len(r), '; step of 20 or more: %.2f' % seen.mean(), '; and the master goes on across it: %.2f' % glow.mean(), '; middle step %.0f of 255' % np.median(r[:, 0]))
q = r[glow]
for p in q[np.argsort(-q[:, 0])][:14]:
    print('   master px %d,%d: chosen %.0f inside, 0 outside; master %.0f DN inside, %.0f outside' % (p[3], p[4], p[0], p[1], p[2]))
q = r[seen]
q = q[np.random.default_rng(7).permutation(len(q))[:8]]
print('by lot:', ' '.join('%d,%d,%.0f' % (p[3], p[4], p[0]) for p in q))

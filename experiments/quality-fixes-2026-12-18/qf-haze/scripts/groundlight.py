"""Bare ground of r2: the captured planes' own light, and how much of the default and of an arm lies on the clamp's floor (each photosite's least value of all planes).

    python groundlight.py <name> [...]
"""
import sys

import cv2
import numpy as np

import blocks as B
import fold as F

R = B.Rect(2)
_, _, w, h = F.RECTS[2]
g = ~cv2.dilate(B.K.animal(B.z['L'])[R.s].astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
g[:12] = g[-12:] = 0
g[:, :12] = g[:, -12:] = 0
px = np.repeat(np.repeat(g, 16, 0), 16, 1)
H, W = px.shape
pas = F.last()[0]
lo, med = np.full((h, w), 1e9, np.float32), []
for j in range(107):
    v = np.memmap(F.D / ('p%d-f%03d-r2.f32' % (pas, j)), np.float32, 'r', shape=(13, h, w))
    a = np.array(v[1])
    lo = np.minimum(lo, a)
    med.append(float(np.mean(a[:H, :W][px])))
med = np.array(med)
print('mean ground of the planes, one green site: least %.2f (plane %d), median %.2f, most %.2f DN' % (med.min(), med.argmin(), np.median(med), med.max()))
for n in sys.argv[1:]:
    a = np.array(np.memmap('C:/strehl-scratch/impl/qf-haze/arms/r2-%s.f32' % n, np.float32, 'r', shape=(12, h, w))[1])
    d = (a - lo)[:H, :W][px]
    print('%-10s mean ground %.2f DN; on the floor %.1f %% of the px' % (n, a[:H, :W][px].mean(), 100 * (d < 1e-3).mean()))

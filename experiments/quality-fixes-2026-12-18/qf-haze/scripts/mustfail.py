"""Inputs that must fail judge.py's measures, made from a good arm: python mustfail.py <rect> <good.f32> <folder>
blur      the arm blurred by 1.5 px: `kept` must fall
double    twice the contrast about a 9 px mean: `kept` goes over 1, the way it is fooled
ring      5 % more light 3 to 12 px outside bright things, bright things 5 % dimmer: `ring` and `bright` must move
holes     0.5 % of the pixels at zero: `black` and `dark spots` must rise
"""
import sys

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, uniform_filter

import fold as F

r, p, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
_, _, w, h = F.RECTS[r]
s = np.fromfile(p, np.float32).reshape(12, h, w)
np.stack([gaussian_filter(v, 1.5) for v in s]).tofile(out + '/r%d-f-blur.f32' % r)
np.stack([2 * v - uniform_filter(v, 9) for v in s]).tofile(out + '/r%d-f-double.f32' % r)
hot = s[F.SLOTS['g']].mean(0) > 2000
d = cv2.distanceTransform((~hot).astype(np.uint8), cv2.DIST_L2, 5)
(s * np.where(hot, .95, np.where((d > 3) & (d < 12), 1.05, 1)).astype(np.float32)).tofile(out + '/r%d-f-ring.f32' % r)
(s * (np.random.default_rng(0).random((h, w)) > .005)).astype(np.float32).tofile(out + '/r%d-f-holes.f32' % r)

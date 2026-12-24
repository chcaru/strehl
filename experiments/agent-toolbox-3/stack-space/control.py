"""How near the prototype's fold is to the product's master, on the animal and on the bare ground (the flat control)."""
import sys

import cv2
import numpy as np

import look
import sheet

s = sys.argv[1]
M = sheet.matrix(s)
for name, r in (('animal', (1500, 1900, 800, 800)), ('ground', (100, 3700, 500, 500))):
    a, b = sheet.get(s, 'engine', r)[..., 1] * 14848, (sheet.get(s, 'fold', r) @ M.T)[..., 1] * 14848
    for t, f in (('finest detail', lambda v: v - cv2.GaussianBlur(v, (0, 0), 1)), ('detail about 8 px', lambda v: cv2.GaussianBlur(v, (0, 0), 3) - cv2.GaussianBlur(v, (0, 0), 6)), ('light', lambda v: cv2.GaussianBlur(v, (0, 0), 20))):
        p, q = f(a), f(b)
        print('%s, %s: spread engine %.2f prototype %.2f, correlation %.3f, mean %.1f %.1f' % (name, t, p.std(), q.std(), np.corrcoef(p.ravel(), q.ravel())[0, 1], p.mean(), q.mean()))

"""Fields for the fold programs in programs/: python -B fields.py SUBJECT FOCUS KEEP STRENGTH OUT_DIR  -> focus.npy (1,4,h,w), surface.npy (1,1,h,w)"""
import sys

import cv2
import numpy as np

import refocus as R
import run
import weave as W

subject, a, out = sys.argv[1], list(map(float, sys.argv[2:5])), sys.argv[5]
D, *_ = run.ground(subject)
D = cv2.medianBlur(D, 5)
n = W.Stack(subject).n
S = R.surface(D, R.falloff(*a), run.law(subject), front=-1, n=n)
t = np.clip(np.abs(S - D) * .12, 1.2, 6)
sharp = (np.abs(S - D) < 2).astype(np.float32)
t = np.where(sharp > 0, 6, t)
S = np.where(sharp > 0, D, S)
z = np.arange(n)[:, None, None]
norm = n / np.exp(-.5 * ((z - S) / t) ** 2).sum(0)
small = lambda v: cv2.resize(v.astype(np.float32), (594, 396), interpolation=cv2.INTER_AREA)      # noqa: E731
np.save(out + '/focus.npy', np.stack([small(v) for v in (S, t, norm, sharp)])[None].astype('<f4'))
np.save(out + '/surface.npy', small(D)[None, None].astype('<f4'))
print(subject, a, 'S', S.min(), S.max(), 'norm', norm.min(), norm.max())

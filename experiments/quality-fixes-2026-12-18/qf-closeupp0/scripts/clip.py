"""qf-closeupp0: light and highlights, the survey stack (single shots) against night 11 (four-shot, highlight groups).

    python -I clip.py <survey master> <night 11 master> <reg json, survey -> night 11> <out txt>

Linear masters, both normalised by the engine to the same white. Night 11 is resampled onto the survey (bilinear on
2 x 2 px means, where 0.3 px of leftover shift matters little). Only cells sharp in both count: the fine contrast of
night 11 at least half the survey's in a 128 px neighbourhood (night 11 holds the back and the knee only).
Gives the level ratio on ordinary cells, and what night 11 reads where the survey is brightest: a clipped survey levels
off while night 11 goes on rising. Null: the survey against itself levels off nowhere.
"""
import json
import sys

import cv2
import numpy as np
import tifffile

sv, n11, reg, out = sys.argv[1:]
A = tifffile.imread(sv)
B = tifffile.imread(n11)
H, W = A.shape[:2]
M = np.array(json.load(open(reg))['M_close_to_wide'])
S = np.array([[2, 0, .5], [0, 2, .5], [0, 0, 1.0]])
a = cv2.resize(A, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
b = cv2.warpAffine(cv2.blur(B, (2, 2), anchor=(0, 0)), M @ S - np.array([[0, 0, .5], [0, 0, .5]]), (W // 2, H // 2), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
del B


def fine(x):
    g = x[..., 1]
    return cv2.blur((g - cv2.GaussianBlur(g, (0, 0), 2)) ** 2, (64, 64))


both = (fine(b) > .25 * fine(a)) & (cv2.blur(a[..., 1], (64, 64)) > .01)
L = ['cells sharp in both: %.1f %% of the frame' % (100 * both.mean())]
for k, ch in enumerate('RGB'):
    p, q = a[..., k][both], b[..., k][both]
    mid = (p > .03) & (p < .15)
    L.append('%s: level night 11 / survey on ordinary cells: %.3f; survey max %.3f (per px %.3f), night 11 max %.3f' % (ch, np.median(q[mid] / p[mid]), p.max(), A[..., k].max(), q.max()))
    for lo, hi in ((.2, .3), (.3, .4), (.4, .6), (.6, .8), (.8, 1.0), (1.0, 1.5), (1.5, 9)):
        s = (q >= lo) & (q < hi)
        if s.sum() > 20:
            L.append('   night 11 %.1f-%.1f: %7d cells, survey median %.3f (10 %%: %.3f, 90 %%: %.3f), survey / night 11 %.2f' % (lo, hi, s.sum(), *np.percentile(p[s], [50, 10, 90]), np.median(p[s] / q[s])))
h = A.max(2)
L.append('survey, largest channel, share of the whole frame: ' + ', '.join('over %.2f %.4f %%' % (t, 100 * (h > t).mean()) for t in (.3, .5, .7, .9, 1, 1.3)))
L.append('histogram of the green channel near the top (px): ' + ' '.join('%.2f:%d' % (e, c) for e, c in zip(np.arange(.5, 1.5, .05), np.histogram(A[..., 1], np.arange(.5, 1.55, .05))[0])))
print('\n'.join(L))
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')

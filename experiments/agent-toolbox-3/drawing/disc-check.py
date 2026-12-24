"""How wide is the blur of this stack, and does undoing it with the right width give the lost detail back? python disc-check.py"""
import cv2
import numpy as np
import psutil

from common import W
from learn import J, depth_at, disc, score, wiener

t = np.load(W / 'planes/tiles.npy', mmap_mode='r')
S = []
for i in range(t.shape[1]):
    d = depth_at(*J['rects']['t%03d' % i])
    p = int(round(float(np.median(d))))
    if np.percentile(d, 98) - np.percentile(d, 2) < 5 and 1 < p < t.shape[0] - 10 and len(S) < 10:
        S.append([np.array(t[p + o, i], np.float32) for o in (0, 2, 3, 4, 6, 8)])
print('flat places', len(S))
c = np.s_[36:-36, 36:-36]
for r in (1.4, 1.75, 2.1, 2.4, 2.7, 3.0):
    print('radius %.2f px a plane: misfit' % r, ' '.join('%d off %.3f' % (o, np.median([np.abs(cv2.filter2D(s[0], -1, disc(r * o))[c] - s[k][c]).mean() / (s[k][c] - 256).mean() for s in S])) for k, o in ((3, 4), (4, 6), (5, 8))))
for k, o in ((1, 2), (2, 3), (3, 4), (4, 6), (5, 8)):
    print(o, 'off: as it is r %.2f e %.2f' % tuple(np.median([score(s[k], s[0]) for s in S], 0)), '| undone', ' '.join('r%.1f,k%g: %.2f %.2f' % ((r, q) + tuple(np.median([score(np.maximum(wiener(s[k], r * o, q), 0), s[0]) for s in S], 0))) for r in (2.1, 2.4) for q in (.003, .03)))
print('peak %.1f GB' % (psutil.Process().memory_info().peak_wset / 2 ** 30))

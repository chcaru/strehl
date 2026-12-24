"""Does the floor cut small things anywhere, against the default?   python -B points.py <tag> <default> <rule> <floor> ...   (groups of four)
Every small bright point of the DEFAULT master's green: the greatest in 9 x 9 px, over its surroundings (gauss of 4 px) by 12 times the noise and by 15 % of them.
Its height in rule and floor over that in the default. A point that keeps under half with the floor and over 80 % with the rule is the floor's own cut."""
import sys

import cv2
import numpy as np
import tifffile

a = sys.argv[1:]
for t, *f in (a[i:i + 4] for i in range(0, len(a), 4)):
    h = []
    for p in f:
        g = np.asarray(tifffile.memmap(p, mode='r')[..., 1], np.float32) * 15872
        s = cv2.GaussianBlur(g, (0, 0), 4)
        h.append(cv2.GaussianBlur(g, (0, 0), .7) - s)
        if len(h) == 1:
            sur = s
        del g
    k = (h[0] == cv2.dilate(h[0], np.ones((9, 9)))) & (h[0] > 12 * np.sqrt(.202 * sur.clip(0) + .9)) & (h[0] > .15 * sur) & (sur > 0)
    y, x = np.nonzero(k)
    b, r, l = (v[y, x] for v in h)
    cut = (l < .5 * b) & (r > .8 * b)
    print('%-6s %6d points | keep of the default\'s height, 1st, 5th, 50th percentile: rule %s, floor %s | under half: rule %d, floor %d, floor alone %d%s' % (
        t, len(y), *(' '.join('%.2f' % v for v in np.percentile(q / b, (1, 5, 50))) for q in (r, l)), (r < .5 * b).sum(), (l < .5 * b).sum(), cut.sum(),
        ': ' + ' '.join('%d,%d' % (x[i], y[i]) for i in np.flatnonzero(cut)[np.argsort(-b[cut])[:6]]) if cut.any() else ''))

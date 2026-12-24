"""Question 1: what the lamp's white really gives red, green and blue photosites, from a frame of white paper.   python paper.py"""
import numpy as np

from common import CAPS, hs

P = CAPS + 'stack-1798003982809-651'
g = hs.groups(P)
print(len(g), 'groups', [(v['shutter'], v['tier'], len(v['files'])) for v in g[:4]])
for a in hs.frames(P, g[0]["files"][:1], workers=1):
    a = np.array(a)
for name, s in (('middle, 2000 px', (slice(2168, 4168), slice(3752, 5752))), ('the whole frame', (slice(0, 6336), slice(0, 9504)))):
    c = a[s].astype(np.float32)
    r, gr, b = np.median(c[::2, ::2]), np.median(np.concatenate([c[::2, 1::2].ravel(), c[1::2, ::2].ravel()])), np.median(c[1::2, 1::2])
    print('%-18s R %.0f G %.0f B %.0f DN: R/G %.3f, B/G %.3f; the balance says %.3f, %.3f' % (name, r, gr, b, r / gr, b / gr, 1 / 1.7842, 1 / 2.5732))

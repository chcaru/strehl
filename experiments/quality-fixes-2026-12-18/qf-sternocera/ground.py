"""Share of the ground at exact black in a developed 16-bit file, and the bright specks left in it.

    python ground.py MEMBER.npy TIF [turned]       MEMBER: plate.py's key map, a mean of 8 x 8 px, in the frame as shot

Ground: outside the filled outline of the animal (the key map under 0.5, closed over 25 blocks, its largest piece, holes filled) grown by
4 blocks (32 px). The control: the same count inside the body, which must not be near one.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

m = np.load(sys.argv[1])
s = np.pad(m < .5, 40, mode='edge')
s = nd.binary_fill_holes(nd.binary_closing(s, np.hypot(*np.mgrid[-12:13, -12:13]) <= 12))[40:-40, 40:-40]
l, n = nd.label(s)
body = l == 1 + np.argmax(nd.sum(s, l, range(1, n + 1)))
ground = ~nd.binary_dilation(body, iterations=4)
np.save(sys.argv[1].replace('.npy', '-body.npy'), body)
if len(sys.argv) > 3:
    body, ground = np.rot90(body), np.rot90(ground)
t = tifffile.imread(sys.argv[2])
h, w = body.shape
for name, k in (('ground', ground), ('body', body)):
    z = np.kron(k, np.ones((8, 8), bool))
    v = t[:h * 8, :w * 8].max(-1)
    lit = z & (v > 0)
    pieces = nd.label(lit)[1] if name == 'ground' else None
    print(name, 'share of the frame %.3f' % k.mean(), 'at exact black %.5f' % (1 - lit.sum() / z.sum()), 'pieces', pieces,
          'over 1/255: %d px' % (z & (v > 257)).sum(), 'median code of 255 %.2f' % (np.median(v[z]) / 257))

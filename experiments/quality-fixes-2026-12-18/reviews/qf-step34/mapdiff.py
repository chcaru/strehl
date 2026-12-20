"""Review of qf-step34: how far apart do two arms' alignment maps place the same RAW?

    python -I mapdiff.py <map A> <k A> <map B> <k B> [x,y ...]

A map's frame i is plane i * k of night 11 (k = 1 for step 17, 2 for step 34's even arm). For every plane
both maps place, the placement difference (A minus B) is evaluated at the given points (output px of the
9504 x 6336 master; plane px = output px / 2, relative to the plane centre, as align.rs's Similarity), after
removing the difference at the reference plane (both arms' reference is plane 32). Reported in output px:
per point the spread over planes (the part a per-tile registration of the two masters cannot remove, since
different planes supply different pixels of a tile) and the extreme planes.
"""
import struct
import sys

import numpy as np

PW, PH = 4752, 3168


def f64(h):
    return struct.unpack('>d', bytes.fromhex(h))[0]


def load(p):
    rows = {}
    for line in open(p, encoding='utf-8'):
        t = line.split('#')[0].split()
        if len(t) == 6 and t[1] == 'placed':
            a = complex(f64(t[2]), f64(t[3]))
            b = complex(f64(t[4]), f64(t[5]))
            rows[int(t[0])] = (a, b)
    return rows


ma, ka, mb, kb = load(sys.argv[1]), int(sys.argv[2]), load(sys.argv[3]), int(sys.argv[4])
pts = [tuple(map(float, s.split(','))) for s in sys.argv[5:]] or [(4752, 3168), (500, 500), (9000, 500),
                                                                   (500, 5800), (9000, 5800), (1824, 5792)]
pa = {i * ka: v for i, v in ma.items()}
pb = {i * kb: v for i, v in mb.items()}
planes = sorted(set(pa) & set(pb))
print('planes placed by both: %d (%d .. %d)' % (len(planes), planes[0], planes[-1]))
for (x, y) in pts:
    z = complex(x / 2 - PW / 2, y / 2 - PH / 2)
    d = np.array([(pa[p][0] * z + pa[p][1]) - (pb[p][0] * z + pb[p][1]) for p in planes]) * 2  # output px
    if 32 in planes:
        d = d - d[planes.index(32)]
    mag = np.abs(d)
    dev = np.abs(d - d.mean())
    i = int(np.argmax(mag))
    print('point (%5d, %5d): difference over planes rms about its mean %.3f px, max |diff| %.3f px at plane %d '
          '(%+.2f, %+.2f); planes 0, 16, 48, 62: %s' % (
              x, y, np.sqrt((dev ** 2).mean()), mag[i], planes[i], d[i].real, d[i].imag,
              ' '.join('%+.2f%+.2fi' % (d[planes.index(p)].real, d[planes.index(p)].imag) for p in (0, 16, 48, 62)
                       if p in planes)))

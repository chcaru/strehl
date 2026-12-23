"""The bare ground in finished HDR exports, both arms.   python -B ground-export.py <name>=<default avif>,<rule avif> ...

Bare ground: what is joined to the picture's border and dark (light blurred by 4 px under 0.2 nits) in BOTH exports, then 8 px in from its edge, and only
where a disc of 120 px gets in from the border, so a wing's dark cells do not count. "One arm only" is the ground of one export that is not
the other's, so ground that an arm fills with light shows there and not in the counts. Counted on the bare ground: px exactly black (all three codes 0), px over 0.02, 0.1 and 0.5 nits, the most light.
Faint shapes: blocks of 8 px whose mean light differs between the arms by over 0.01 nits; the clusters that differ most are listed with both lights.
"""
import pathlib
import sys

import cv2
import imagecodecs
import numpy as np

m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
p = np.power(np.arange(1024) / 1023, 1 / m2)
LUT = (10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)
LUM = np.array([.2627, .678, .0593], np.float32)


def read(f):
    a = imagecodecs.avif_decode(pathlib.Path(f).read_bytes())
    y = sum(LUT[a[..., c]] * LUM[c] for c in range(3))
    d = (cv2.GaussianBlur(y, (0, 0), 4) < .2).astype(np.uint8)
    n, lab = cv2.connectedComponents(d)
    e = np.zeros(n, bool)
    e[np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))] = 1
    e[0] = 0
    return (a == 0).all(-1), y, e[lab]


for q in sys.argv[1:]:
    n, f = q.split('=')
    (z0, y0, g0), (z1, y1, g1) = (read(v) for v in f.split(','))
    # only ground that a disc of 120 px reaches from the border: the dark cells of a wing are not ground. Then back to 8 px from the edge of what is dark.
    far = cv2.distanceTransform(np.pad((g0 & g1).astype(np.uint8), 200, constant_values=1), cv2.DIST_L2, 5)
    c, lab = cv2.connectedComponents((far > 60).astype(np.uint8))
    near = cv2.distanceTransform((lab != lab[0, 0]).astype(np.uint8), cv2.DIST_L2, 5) < 52
    g = (near & (far > 8))[200:-200, 200:-200]
    del far, lab, near
    print('%s: bare ground %d px (%.1f %% of the picture); ground in one arm only: default %d, rule %d px' % (n, g.sum(), 100 * g.mean(), (g0 & ~g1).sum(), (g1 & ~g0).sum()))
    for t, z, y in (('default', z0, y0), ('rule', z1, y1)):
        print('   %-8s exactly black %.3f %%; over 0.02 nits %d px, 0.1 %d, 0.5 %d; most %.3f nits' % (t, 100 * z[g].mean(), (y[g] > .02).sum(), (y[g] > .1).sum(), (y[g] > .5).sum(), y[g].max()))
    h, w = (v // 8 for v in g.shape)
    b = lambda v: v[:h * 8, :w * 8].reshape(h, 8, w, 8).mean((1, 3))  # noqa: E731
    a0, a1, ok = b(y0), b(y1), b(g.astype(np.float32)) == 1
    for t, k in (('brighter', a1 - a0 > .01), ('darker', a0 - a1 > .01)):
        k = k & ok
        c, lab, st, ce = cv2.connectedComponentsWithStats(k.astype(np.uint8), connectivity=8)
        o = sorted(((float(np.abs(a1 - a0)[lab == i].sum()), int(st[i, 4]), int(ce[i][0] * 8), int(ce[i][1] * 8), float(a0[lab == i].mean()), float(a1[lab == i].mean())) for i in range(1, min(c, 4000))), reverse=True)
        print('   %s with the rule: %d blocks of %d; %s' % (t, k.sum(), ok.sum(), '; '.join('%d,%d (%d blocks) %.3f to %.3f nits' % (v[2], v[3], v[1], v[4], v[5]) for v in o[:4])))

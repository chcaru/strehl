"""The conditions P1, P2, P4 and P5 written before the runs, for one arm after another, on the three crops.

    python conditions.py <out json> <arm> [...]          arms/r<0|1|2>-<arm>.f32; `default` is always the reference
P1  the hunt's lost blocks keep 0.8 or more of the sharp plane's texture, on r0 and r1 (median)
P2  bare ground of r2: green median and 99.9 % within 5 % of the default's; light 3 to 12 picture px outside the animal's outline at most 1.01 of it
P4  bright things (green over 2000 DN in the default): light at least the default's; light 1 to 24 level-0 px outside them no further from the captured planes'
    than the default's by over 0.01; px of the animal at or under zero no more than the default's
P5  arm less default, green, rms in a block, against the rms of the default's own noise there (haze-replay HAZE_NOISE less the plain run):
    the three clean blocks, every held dark block, and smooth blocks (below); passes when 95 % of the blocks lie under 1
Smooth blocks: on the animal, 64 level-0 px from anything over 2000 DN, detail under 3 px no more than 1.2 of the noise, shape (9 to 33 px box band)
over 3 times the noise in the same band.
Where the arm differs by over the noise, `nearer captured` is the share of those blocks whose mean light is nearer the sharp plane's with the arm than with the
default (r0 and r1; the sharp plane of a smooth block is that of the nearest textured one, so there it is weak). `black, captured` is the same count in sharp12.py's.
Fooled by: P1 by added contrast; P5 cannot say which of the two is right.
"""
import json
import sys

import cv2
import numpy as np
from scipy.ndimage import uniform_filter

import blocks as B
import fold as F

A = 'C:/strehl-scratch/impl/qf-haze/arms/'
ND = {0: (74, 75, 76), 1: (64, 65, 66)}
CLEAN = [(3488, 4448), (3616, 4192), (3840, 4256)]
rs = lambda v, h, w: v[:h * 16, :w * 16].reshape(h, 16, w, 16)  # noqa: E731


class Crop:
    def __init__(s, r):
        s.r, s.R = r, B.Rect(r)
        s.x, s.y, s.w, s.h = F.RECTS[r]
        s.bh, s.bw = s.R.k.shape
        s.on = B.K.animal(B.z['L'])[s.R.s]
        s.inner = np.zeros(s.on.shape, bool)
        s.inner[(12 if s.y else 0):(None if s.y + s.h >= 3168 else -12), 12:-12] = 1
        s.px = lambda b: np.repeat(np.repeat(b, 16, 0), 16, 1)
        s.rms = lambda v: np.sqrt(rs(v ** 2, s.bh, s.bw).mean((1, 3)))
        s.d, dark = s.load('default')
        s.noise = s.load('default', 'n')[0] - s.d
        body = np.zeros(s.d.shape, bool)
        q = s.px(s.on & s.inner)
        body[:q.shape[0], :q.shape[1]] = q
        s.body = body
        s.black = s.under(dark)
        s.hot = (s.d > 2000)
        s.dist = cv2.distanceTransform((~s.hot).astype(np.uint8), cv2.DIST_L2, 5)
        near = cv2.erode((s.dist > 64).astype(np.uint8), np.ones((3, 3), np.uint8))
        far = rs(near.astype(float), s.bh, s.bw).min((1, 3)) > 0
        lo = lambda v: v - uniform_filter(v, 3)  # noqa: E731
        mid = lambda v: uniform_filter(v, 9) - uniform_filter(v, 33)  # noqa: E731
        s.smooth = s.on & s.inner & far & (s.rms(lo(s.d)) < 1.2 * s.rms(lo(s.noise))) & (s.rms(mid(s.d)) > 3 * s.rms(mid(s.noise)))
        if r in ND:
            pas = F.last()[0]
            s.near = sum(np.array(np.memmap(F.D / ('p%d-f%03d-r%d.f32' % (pas, j, r)), np.float32, 'r', shape=(13, s.h, s.w))[i]) for j in ND[r] for i in F.SLOTS['g']) / (4 * len(ND[r]))

    def load(s, n, p='r'):
        """Green, and where any of the 12 site planes is at or under zero; one plane in memory at a time."""
        m = np.memmap(A + '%s%d-%s.f32' % (p, s.r, n), np.float32, 'r', shape=(12, s.h, s.w))
        g, dark = np.zeros((s.h, s.w), np.float32), np.zeros((s.h, s.w), bool)
        for i in range(12):
            v = np.array(m[i])
            dark |= v <= 0
            if i in F.SLOTS['g']:
                g += v / 4
        return g, dark

    def under(s, dark):
        return int((dark & s.body).sum())


C = [Crop(r) for r in range(3)]
c = C[2]
gr = np.zeros(c.d.shape, bool)
q = c.px(~cv2.dilate(c.on.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & c.inner)
gr[:q.shape[0], :q.shape[1]] = q
# the animal's outline to the pixel: ten times the ground's median, the parts that touch the hunt's block mask
sm = cv2.GaussianBlur(c.d, (0, 0), 1)
n, lab = cv2.connectedComponents((sm > 10 * np.median(c.d[gr])).astype(np.uint8))
hit = np.unique(lab[c.body])
an = np.isin(lab, hit[hit > 0])
out = cv2.distanceTransform((~an).astype(np.uint8), cv2.DIST_L2, 5) * 2
v = np.zeros_like(an)
v[192:-192, 192:-192] = 1
halo = (out >= 3) & (out <= 12) & v
print('smooth blocks: %s; outline ring %d level-0 px; ground %d' % ([int(q.smooth.sum()) for q in C], halo.sum(), gr.sum()))
CAP, CAPB = zip(*[(g, C[r].under(k)) for r in (0, 1) for g, k in [C[r].load('sharp')]])
res = {}
for a in ['default'] + sys.argv[2:]:
    G, under = zip(*[(g, q.under(k)) for q in C for g, k in [q.load(a)]])
    o = {}
    o['P1'] = [float(np.median(C[r].R.kept(G[r])[C[r].R.lost])) for r in (0, 1)]
    o['P2'] = [float(np.median(G[2][gr]) / np.median(c.d[gr])), float(np.percentile(G[2][gr], 99.9) / np.percentile(c.d[gr], 99.9)), float(G[2][halo].sum() / c.d[halo].sum())]
    o['P4 bright'] = [float(G[r][C[r].hot & C[r].body].sum() / C[r].d[C[r].hot & C[r].body].sum()) for r in range(3)]
    ring, worse = [], 0
    for r in (0, 1):
        for p, q in ((1, 3), (3, 6), (6, 12), (12, 24)):
            m = (C[r].dist > p) & (C[r].dist <= q) & C[r].body
            x, y = [float(v[m].sum() / C[r].near[m].sum()) for v in (G[r], C[r].d)]
            ring.append((round(x, 3), round(y, 3)))
            worse += abs(x - 1) > abs(y - 1) + .01
    o['P4 rings (arm, default over captured)'] = ring
    o['P4 black'] = list(under)
    o['P4 black, default'] = [q.black for q in C]
    D = [C[r].rms(G[r] - C[r].d) / C[r].rms(C[r].noise) for r in range(3)]
    o['black, captured'] = list(CAPB)
    bm = lambda v, q: rs(v, q.bh, q.bw).mean((1, 3))  # noqa: E731
    for n, wh in (('held', [q.R.held for q in C]), ('smooth', [q.smooth for q in C]), ('lost', [q.R.lost for q in C])):
        t = np.concatenate([(np.abs(bm(G[r], C[r]) - bm(CAP[r], C[r])) < np.abs(bm(C[r].d, C[r]) - bm(CAP[r], C[r])))[wh[r] & (D[r] > 1)] for r in (0, 1)])
        o['nearer captured, ' + n] = [int(t.size), float(t.mean()) if t.size else 0.]
    o['P5 clean three'] = [float(D[0][(y // 2 - C[0].y) // 16, (x // 2 - C[0].x) // 16]) for x, y in CLEAN]
    for n, w in (('held', [q.R.held for q in C]), ('smooth', [q.smooth for q in C])):
        t = np.concatenate([D[r][w[r]] for r in range(3)])
        o['P5 ' + n] = [int(t.size), float(np.median(t)), float(np.percentile(t, 95)), float((t < 1).mean())] if t.size else [0]
    o['pass'] = {'P1': min(o['P1']) >= .8, 'P2': abs(o['P2'][0] - 1) <= .05 and abs(o['P2'][1] - 1) <= .05 and o['P2'][2] <= 1.01,
                 'P4': min(o['P4 bright']) >= 1 and not worse and all(x <= y for x, y in zip(o['P4 black'], o['P4 black, default'])),
                 'P5': max(o['P5 clean three']) < 1 and all(o['P5 ' + n][-1] >= .95 for n in ('held', 'smooth') if o['P5 ' + n][0])}
    o['pass'] = {k: bool(x) for k, x in o['pass'].items()}
    res[a] = o
    f = lambda t: ' '.join('%.3f' % x if isinstance(x, float) else str(x) for x in t)  # noqa: E731
    print('== %s  %s' % (a, ' '.join('%s %s' % (k, 'pass' if x else 'FAIL') for k, x in o['pass'].items())))
    for k, x in o.items():
        if k != 'pass':
            print('    %-38s %s' % (k, f(x)), flush=True)
json.dump(res, open(sys.argv[1], 'w'), indent=1)

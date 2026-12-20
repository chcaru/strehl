"""qf-veilbuild: the audit's noise line split by where the plan acted.

    python -I split_noise.py <audit tiles.npz> <plan dump prefix> [ratio]

The audit's smooth set (as audit.py: lit = today's tile mean over 0.01; the smoothest tenth by today's band-1 rms
over mean). Per smooth tile: the band-1 ratio arm / today and the share of its plan cells (8 master px) the plan
acted on. Prints the p90 over all smooth tiles, over tiles the plan never touched, and lists tiles over `ratio`
(default 1.5) with their act share, so a noise rise outside the acted area (harm elsewhere) is visible.
"""
import sys

import numpy as np

z = np.load(sys.argv[1])
pre = sys.argv[2]
thr = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
info = dict(line.split(' ', 1) for line in open(pre + '-grid.txt').read().splitlines() if ' ' in line)
w, h = int(info['width']), int(info['height'])
act = np.fromfile(pre + '-act.f32', dtype='<f4').reshape(h, w)
mt, b1t, b1a = z['mt'], z['b1t'], z['b1a']
lit = mt > 0.01
rel = np.where(lit, b1t / np.maximum(mt, 1e-12), np.inf)
cut = np.percentile(rel[lit], 10)
smooth = lit & (rel <= cut)
ratio = b1a / np.maximum(b1t, 1e-12)
ty, tx = np.nonzero(smooth)
c = int(round(w / mt.shape[1]))  # plan cells a 64 px tile: 8 on a four-shot master, 16 on a plane-sized one
share = np.array([(act[y * c:y * c + c, x * c:x * c + c] > 0).mean() for y, x in zip(ty, tx)])
r = ratio[ty, tx]
print('smooth tiles %d: ratio median %.3f p90 %.3f' % (r.size, np.median(r), np.percentile(r, 90)))
un = share == 0
for name, m in (('never acted on', un), ('acted on (any cell)', ~un)):
    if m.any():
        print('  %s: %d tiles, median %.3f p90 %.3f, max %.3f' % (name, m.sum(), np.median(r[m]),
                                                                np.percentile(r[m], 90), r[m].max()))
    else:
        print('  %s: 0 tiles' % name)
order = np.argsort(-r)
print('tiles over %.2f (x, y master px of the tile corner; ratio; act share; today mean):' % thr)
for i in order:
    if r[i] <= thr:
        break
    print('  (%d, %d): %.2f, %.2f, %.4f' % (tx[i] * 64, ty[i] * 64, r[i], share[i], mt[ty[i], tx[i]]))
print('cells a tile %d' % c)

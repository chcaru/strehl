"""Lane qh-shadow, test 1: the owner-view pair, today's finished close-up against the same master with the
variance-told Wiener denoiser applied to a few regions (the strongest setting measured, kappa 3).

    python pair_dn.py <master.tiff> <dn json (model)> <n_eff> <out master copy> y,x,size ...

The master is copied (scratch), each region (plus a 32 px margin, so the window edge is outside the crop) is
denoised channel by channel with the noise variance (a G + b) / n_eff, the model measured on the repeat set
(eval_dn.py's, per single group, G the green level smoothed 2 px) and n_eff the finished stack's effective number of
groups (test 2). The copy is then developed by the same command and recipe as today's (no recipe). Nothing else in
the file changes; the crops' coordinates are master px.
"""
import json
import shutil
import sys

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

import denoise as DN

src, dnj, neff, dst = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
regions = [tuple(int(v) for v in s.split(',')) for s in sys.argv[5:]]
model = json.load(open(dnj))['model']
shape = json.load(open(dnj))['shape']
prof = np.array(shape)
pf = np.arange(len(prof)) / 32.0


def shape_of_f(f):
    return np.interp(f, pf, prof / prof[1:12].mean())


shutil.copyfile(src, dst)
m = tifffile.memmap(dst, mode='r+')
for (y, x, s) in regions:
    M = 32
    blk = np.asarray(m[y - M:y + s + M, x - M:x + s + M, :3], dtype=np.float64)
    g = gaussian_filter(blk[..., 1], 2.0)
    out = np.empty_like(blk)
    for c in range(3):
        a, b = model[c]
        nmap = (a * np.maximum(g, 0) + b) / neff
        out[..., c] = DN.wiener(blk[..., c], nmap, shape_of_f, 3.0)
    m[y:y + s, x:x + s, :3] = out[M:M + s, M:M + s].astype(np.float32)
    d = out[M:M + s, M:M + s] - blk[M:M + s, M:M + s]
    print('region', (y, x, s), 'rms change (linear) R G B', np.sqrt((d ** 2).mean(axis=(0, 1))).round(6).tolist(),
          'mean level', blk[M:M + s, M:M + s].reshape(-1, 3).mean(0).round(5).tolist(), flush=True)
m.flush()
del m

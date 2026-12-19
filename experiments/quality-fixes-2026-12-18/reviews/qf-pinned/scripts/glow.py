"""qf-review-pinned: where white changes the master and the HDR file, by distance from the pixels it changes most.

    python -I glow.py <off master> <white master> <off.npy> <white.npy> <out.txt> [<core master>]

Distance rings around the "core change" (master pixels whose largest channel moved by 0.01 of white or more),
computed on the frame shrunk 4 x (each 4 x 4 block's largest change) with a Euclidean distance transform, in
master px. Per ring: pixels, the master's luma ratio white / off (median and the 5th / 95th percentile over
pixels with off luma >= 0.003), the share of pixels moved by 1e-4 of white or more, the HDR file's share moved
by 4 PQ codes or more, and the mean signed code change of G. The HDR arrays are rv.py's decodes (uint16, PQ codes).
Control: a copy of the off master scaled by 1.02 beyond 200 px of the core must read ratio 1.02 there and 1 inside.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

offp, whtp, offn, whtn, outp = sys.argv[1:6]
corep = sys.argv[6] if len(sys.argv) > 6 else whtp   # the master the core change is taken from (control)
mo = tifffile.memmap(offp, mode='r')
mw = tifffile.memmap(whtp, mode='r')
mc = tifffile.memmap(corep, mode='r')
H, W = mo.shape[:2]
h4, w4 = H // 4, W // 4
big = np.zeros((h4, w4), np.float32)
for y0 in range(0, H, 512):
    a = np.asarray(mo[y0:y0 + 512], np.float32)
    b = np.asarray(mc[y0:y0 + 512], np.float32)
    d = np.abs(a - b).max(axis=2)
    hh = d.shape[0] // 4
    big[y0 // 4:y0 // 4 + hh] = d[:hh * 4].reshape(hh, 4, w4, 4).max(axis=(1, 3))
core = big >= 0.01
dist = ndi.distance_transform_edt(~core) * 4.0
rings = [(0, 1), (1, 16), (16, 32), (32, 64), (64, 128), (128, 256), (256, 512), (512, 1024), (1024, 1e9)]
eo = np.load(offn, mmap_mode='r')
ew = np.load(whtn, mmap_mode='r')
acc = {r: {'n': 0, 'ratios': [], 'm4': 0, 'e4': 0, 'eg': 0.0, 'lum': []} for r in rings}
for y0 in range(0, H, 512):
    a = np.asarray(mo[y0:y0 + 512], np.float32)
    b = np.asarray(mw[y0:y0 + 512], np.float32)
    ya = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    yb = 0.2126 * b[..., 0] + 0.7152 * b[..., 1] + 0.0722 * b[..., 2]
    md = np.abs(a - b).max(axis=2)
    ca = np.asarray(eo[y0:y0 + 512], np.int32)
    cb = np.asarray(ew[y0:y0 + 512], np.int32)
    ed = np.abs(ca - cb).max(axis=2)
    eg = (cb[..., 1] - ca[..., 1]).astype(np.float64)
    dd = np.repeat(np.repeat(dist[y0 // 4:(y0 + a.shape[0] + 3) // 4], 4, axis=0), 4, axis=1)[:a.shape[0], :W]
    for r in rings:
        s = (dd >= r[0]) & (dd < r[1])
        if not s.any():
            continue
        x = acc[r]
        x['n'] += int(s.sum())
        lit = s & (ya >= 0.003)
        if lit.any():
            rr = yb[lit] / ya[lit]
            x['ratios'].append(rr[:: max(1, rr.size // 20000)])
            x['lum'].append(ya[lit][:: max(1, rr.size // 20000)])
        x['m4'] += int((s & (md >= 1e-4)).sum())
        x['e4'] += int((s & (ed >= 4)).sum())
        x['eg'] += float(eg[s].sum())
with open(outp, 'w') as f:
    f.write('# ring (master px from the core change) | px | share of frame | master luma white/off p5 p50 p95 '
            '(off luma >= 0.003) | off luma median | master moved >= 1e-4 | HDR moved >= 4 codes (share of ring, '
            'share of frame) | mean G code change\n')
    tot = H * W
    for r in rings:
        x = acc[r]
        if not x['n']:
            continue
        rr = np.concatenate(x['ratios']) if x['ratios'] else np.array([np.nan])
        lu = np.concatenate(x['lum']) if x['lum'] else np.array([np.nan])
        f.write('%s-%s\t%d\t%.4f\t%.4f %.4f %.4f\t%.4f\t%.4f\t%.4f %.4f\t%+.3f\n' % (
            r[0], r[1] if r[1] < 1e8 else 'inf', x['n'], x['n'] / tot, *np.percentile(rr, [5, 50, 95]),
            np.median(lu), x['m4'] / x['n'], x['e4'] / x['n'], x['e4'] / tot, x['eg'] / x['n']))
print(open(outp).read())

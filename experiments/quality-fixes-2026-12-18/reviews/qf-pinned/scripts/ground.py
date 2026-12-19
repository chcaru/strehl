"""qf-review-pinned: the ground (dark background) in two HDR files of the same picture.

    python -I ground.py <off master> <off.npy> <white.npy> <out.txt>

Ground = master pixels with luma under 2e-4 of white (the off master; the background's median luminance is about
6e-5 by the render log) and more than 64 px from any pixel over 0.01. Per file: the share of ground pixels at
code 0 in all channels, at most 4, at most 16; median and p99 of each channel's code; the light (nits) median.
And white - off: mean signed change per channel, share moved by 4 codes or more, largest change.
Control: off against itself reads 0 change.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-pinned/scripts')
from rv import pq_to_rel  # noqa: E402

offp, offn, whtn, outp = sys.argv[1:5]
m = tifffile.memmap(offp, mode='r')
H, W = m.shape[:2]
f = 8
lum = np.zeros((H // f, W // f), np.float32)
mx = np.zeros((H // f, W // f), np.float32)
for y0 in range(0, H // f * f, 512):
    a = np.asarray(m[y0:y0 + 512, :W // f * f], np.float32)
    y = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    hh = y.shape[0] // f
    blk = y[:hh * f].reshape(hh, f, W // f, f)
    lum[y0 // f:y0 // f + hh] = blk.max(axis=(1, 3))
far = ndi.distance_transform_edt(lum < 0.01) * f > 64
ground_blk = far & (lum < 2e-4)
ground = np.repeat(np.repeat(ground_blk, f, 0), f, 1)
eo = np.load(offn, mmap_mode='r')
ew = np.load(whtn, mmap_mode='r')
gh, gw = ground.shape
out = open(outp, 'w')
out.write('# ground pixels: %d (%.1f %% of the frame)\n' % (ground.sum(), 100.0 * ground.sum() / (H * W)))
stats = {}
diff = np.zeros(3)
moved = 0
big = 0
for name, e in (('off', eo), ('white', ew)):
    z0 = z4 = z16 = 0
    vals = []
    for y0 in range(0, gh, 512):
        g = ground[y0:y0 + 512]
        c = np.asarray(e[y0:y0 + g.shape[0], :gw])[g]
        mxc = c.max(axis=1)
        z0 += int((mxc == 0).sum())
        z4 += int((mxc <= 4).sum())
        z16 += int((mxc <= 16).sum())
        vals.append(c[::50])
    v = np.concatenate(vals)
    out.write('%s: all channels 0 in %.2f %%, <= 4 in %.2f %%, <= 16 in %.2f %%; codes median %s p99 %s; light median '
              '%.5f nits\n' % (name, 100.0 * z0 / ground.sum(), 100.0 * z4 / ground.sum(), 100.0 * z16 / ground.sum(),
                               np.median(v, axis=0).tolist(), np.percentile(v, 99, axis=0).tolist(),
                               float(np.median(pq_to_rel(v) * 203.0))))
for y0 in range(0, gh, 512):
    g = ground[y0:y0 + 512]
    a = np.asarray(eo[y0:y0 + g.shape[0], :gw])[g].astype(np.int32)
    b = np.asarray(ew[y0:y0 + g.shape[0], :gw])[g].astype(np.int32)
    d = b - a
    diff += d.sum(axis=0)
    moved += int((np.abs(d).max(axis=1) >= 4).sum())
    big = max(big, int(np.abs(d).max()) if d.size else 0)
out.write('white - off on the ground: mean signed change R G B %s codes; moved by 4 or more %.2f %%; largest %d codes\n'
          % (np.round(diff / ground.sum(), 3).tolist(), 100.0 * moved / ground.sum(), big))
out.close()
print(open(outp).read())

"""Lane qh-compute, lead 4 prototype on a whole master's regions: the local per-frequency restoration
(qhc.local_restore) applied to the UNRESTORED master, regions pasted into a copy for one develop.

    python -I local_master.py <unrestored master> <out.tiff> <lead1.json> <mode> [ng=<meter calibration>] <y,x,size> ...

- lift per channel: today's delivered response on the rich tiles (lead1.json, rich class, per-ring median of
  restored over unrestored), so that where a window's S/N is high the prototype gives what today gives;
- W per window and ring designed on GREEN (under the colour carry red and blue take their fine detail from
  green) and applied to all three channels with each channel's own lift;
- noise level per window from green's own band past 1.10 x 0.43 cycles/px (the stopband meter), taken as
  flat across the band (see the comment at the shape);
- stopband at 1.07 x each channel's band end (R 0.40, G 0.43, B 0.55);
- mode 'lift' (never below the unrestored inside the band) or 'shrink'.
Each region is processed with a 64 px margin and pasted without it.
"""
import json
import shutil
import sys

import numpy as np
import tifffile

sys.path.insert(0, __file__.rsplit('\\', 1)[0] if '\\' in __file__ else '.')
import qhc  # noqa: E402

src, dst, l1p, mode = sys.argv[1:5]
NG = 1.0
rest = sys.argv[5:]
if rest and rest[0].startswith('ng='):
    NG = float(rest[0][3:]); rest = rest[1:]
regions = [[int(v) for v in s.split(',')] for s in rest]
L1 = json.load(open(l1p))
FC = [0.40, 0.43, 0.55]
rich = L1['rich']
cen = [0.0] + rich['green_ring_gain']['centres']
lifts = []
for key in ('red_ring_gain', None, 'blue_ring_gain'):
    g = rich['green_ring_gain']['median'] if key is None else rich[key]
    g = [1.0] + [v if v == v else 1.0 for v in g]
    lifts.append(qhc.interp_gain(cen, g))
shutil.copyfile(src, dst)
m = tifffile.memmap(dst, mode='r+')
H, W, _ = m.shape
# noise shape: flat. The ground tiles are not a noise measure here (their power rises 20-fold from 0.6 to
# 0.1 cycles/px: specks, hairs, the ground's own structure), and a half-stack difference carries the
# planes' focus difference as well as noise. A flat shape makes each window's in-band noise equal to its
# measured past-band level; the fold's fine bands, which select, are the noisiest, so this is close where
# the lift is large and conservative (over-states noise) at low frequency, where signal dominates.
shape_fn = lambda f: np.ones_like(f)  # noqa: E731
P = 64
for y, x, s in regions:
    y0, x0 = max(0, y - P), max(0, x - P)
    y1, x1 = min(H, y + s + P), min(W, x + s + P)
    blk = np.array(m[y0:y1, x0:x1, :3], dtype=np.float64)
    g = blk[:, :, 1]
    _, gains, lev = qhc.local_restore(g, lifts[1], shape_fn, 1.07 * FC[1], mode=mode, stop_lo=1.10 * FC[1],
                                      stop_hi=0.5, noise_gain=NG)
    out = np.empty_like(blk)
    for ch in range(3):
        # the green design's W, re-expressed against this channel's own lift and band end:
        # gain_ch = 1 + (lift_ch - 1) * W   (lift mode) or lift_ch * W (shrink), W from green
        f = qhc.freq_grid(32, 32)
        lg = lifts[1](f)
        lc = lifts[ch](f)
        keep_g = (f < 1.07 * FC[1]).astype(float)
        keep_c = (f < 1.07 * FC[ch]).astype(float)
        if mode == 'lift':
            Wm = np.where(lg - 1 > 1e-6, (gains / np.where(keep_g > 0, 1, 1) - 1) / np.maximum(lg - 1, 1e-6), 1.0)
            gc = (1 + (lc - 1) * np.clip(Wm, 0, 1)) * keep_c
        else:
            Wm = np.where(lg > 1e-6, gains / np.maximum(lg, 1e-6), 1.0)
            gc = lc * np.clip(Wm, 0, 1) * keep_c
        gc[..., 0, 0] = 1.0
        base, det = qhc.split_base(blk[:, :, ch], 3.0)
        out[:, :, ch] = qhc.radial_filter(base, lifts[ch]) + qhc.apply_local(det, gc)
    iy, ix = y - y0, x - x0
    m[y:y + s, x:x + s, :3] = out[iy:iy + s, ix:ix + s].astype(np.float32)
    print('region', y, x, s, 'noise level map (green, window units) median %.3g' % float(np.median(lev)), flush=True)
m.flush()
del m

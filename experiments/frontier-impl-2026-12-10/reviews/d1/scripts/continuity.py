"""Are repaired holes continuous with their neighbours, and how far do never-hole pixels move?

  python continuity.py <master> <base key-off tiff> <fix key-off tiff>

Repaired: bright (master max > 5 % of white), base 8-bit black, fix not black. Neighbours: the 5 x 5 window's
pixels that were not black in the base (so they are the picture the hole sat in, unchanged by the hole fix
except where they themselves had a negative channel). For each repaired pixel: the largest per-channel 8-bit
difference to the neighbours' mean, and the same statistic for a reference set (bright pixels with a negative
channel that were never holes, against their own 5 x 5 non-black neighbours, in the fix) so 'continuous' is
judged against the picture's own local variation. Then never-hole changed pixels: the largest per-channel
8-bit change, split into brighter / darker."""
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage

mp, bp, fp = sys.argv[1:4]
with tifffile.TiffFile(mp) as t:
    white = float(re.search(r'"white"\s*:\s*([0-9.eE+-]+)', t.pages[0].description).group(1))
m = tifffile.memmap(mp, mode='r')
b = tifffile.memmap(bp, mode='r')
f = tifffile.memmap(fp, mode='r')
H, W = m.shape[:2]
rep_d, ref_d, nh_d, nh_up = [], [], [], []
rng = np.random.default_rng(0)
for ys in range(0, H, 512):
    y0, y1 = max(0, ys - 2), min(H, ys + 512 + 2)
    mc = np.asarray(m[y0:y1, :, :3], np.float32)
    b8 = ((np.asarray(b[y0:y1, :, :3]).astype(np.int32) + 128) // 257)
    f8 = ((np.asarray(f[y0:y1, :, :3]).astype(np.int32) + 128) // 257)
    bright = mc.max(axis=2) > 0.05 * white
    negc = mc.min(axis=2) < 0
    bb = (b8 == 0).all(axis=2)
    fb = (f8 == 0).all(axis=2)
    ok = (~bb).astype(np.float32)
    cnt = ndimage.uniform_filter(ok, 5, mode='constant') * 25
    means = np.stack([ndimage.uniform_filter(f8[..., c] * ok, 5, mode='constant') * 25 for c in range(3)], -1)
    with np.errstate(invalid='ignore', divide='ignore'):
        means = means / cnt[..., None]
    core = np.zeros_like(bright)
    core[ys - y0: ys - y0 + min(512, H - ys)] = True
    rep = core & bright & bb & ~fb & (cnt >= 3)
    rep_d.append(np.abs(f8[rep] - means[rep]).max(axis=1))
    ref = core & bright & negc & ~bb & (cnt >= 3)
    # exclude the pixel itself from its neighbours' mean for the reference
    own = f8 * ok[..., None]
    mref = (means * cnt[..., None] - own) / np.maximum(cnt - 1, 1)[..., None]
    rd = np.abs(f8[ref] - mref[ref]).max(axis=1)
    if rd.size > 2000:
        rd = rng.choice(rd, 2000, replace=False)
    ref_d.append(rd)
    changed = core & (b8 != f8).any(axis=2) & ~bb
    d = (f8[changed] - b8[changed])
    nh_d.append(np.abs(d).max(axis=1))
    nh_up.append((d.sum(axis=1) > 0))
rep_d, ref_d = np.concatenate(rep_d), np.concatenate(ref_d)
nh_d, nh_up = np.concatenate(nh_d), np.concatenate(nh_up)
q = lambda a: [round(float(np.percentile(a, p)), 1) for p in (50, 90, 99, 100)] if a.size else None
print('repaired', rep_d.size, 'max-channel 8-bit distance to 5x5 non-hole mean p50/p90/p99/max', q(rep_d))
print('reference (bright, negative channel, never a hole)', ref_d.size, 'same statistic', q(ref_d))
print('never-hole pixels changed in 8 bits', nh_d.size, 'largest channel change p50/p90/p99/max', q(nh_d),
      'brighter', int(nh_up.sum()), 'over 4 codes', int((nh_d > 4).sum()))

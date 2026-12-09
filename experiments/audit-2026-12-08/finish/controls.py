"""Controls for the band-transfer metric and the ground/banding metrics. Run first.
python controls.py <dump-dir-with-disp.f32>   (uses a 1024x1024 subject crop as real texture)
"""
import sys, json
import numpy as np
from scipy import ndimage as ndi
import fa

rng = np.random.default_rng(7)
disp, meta = fa.load_dump(sys.argv[1], 'disp.f32')
H, W = disp.shape[:2]
y = fa.luma(disp)
# the busiest 1024 block on a coarse grid is the real-texture patch
best, at = -1, (0, 0)
for yy in range(0, H - 1024, 512):
    for xx in range(0, W - 1024, 512):
        v = float(np.var(y[yy:yy + 1024:4, xx:xx + 1024:4]))
        if v > best:
            best, at = v, (yy, xx)
a = y[at[0]:at[0] + 1024, at[1]:at[1] + 1024].astype(np.float32)
out = {'patch_origin_yx': at}
def row(t):
    return [round(r['gain'], 3) for r in t], [round(r['nsr'], 4) for r in t]
out['null_identity'] = row(fa.transfer(a, a))
out['positive_blur_sigma1'] = row(fa.transfer(a, ndi.gaussian_filter(a, 1.0)))
out['positive_blur_sigma0.5'] = row(fa.transfer(a, ndi.gaussian_filter(a, 0.5)))
n = rng.normal(0, 0.02, a.shape).astype(np.float32)
out['added_noise_0.02'] = row(fa.transfer(a, a + n))
# energy ratio (the naive metric) under the same added noise: fooled upward
eb = [float(np.sum(b2 ** 2) / np.sum(b1 ** 2)) for b1, b2 in zip(fa.bands(a), fa.bands(a + n))]
out['naive_energy_ratio_added_noise'] = [round(e, 3) for e in eb]
out['quantise_8bit'] = row(fa.transfer(a, np.floor(a * 255 + 0.5) / 255))
# flat ROI control: a featureless field with noise in, the same field re-noised out
flat = 0.2 + rng.normal(0, 0.002, (1024, 1024)).astype(np.float32)
out['flat_independent_noise'] = row(fa.transfer(flat, 0.2 + rng.normal(0, 0.002, (1024, 1024)).astype(np.float32)))
print(json.dumps(out, indent=1))

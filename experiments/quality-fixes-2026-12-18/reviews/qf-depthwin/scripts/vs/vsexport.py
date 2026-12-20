"""qf-review-depthwin, the veil prototype's review: the close-up's eye in the finished exports, in nits, on the review's
own edge rule (section 9b: the far edge from P10to20, which uses neither arm).

    python -I vsexport.py <today export.avif> <arm export.avif> <scale> <label>

Decodes each AVIF (imagecodecs/libavif; Rec.2020 PQ, 10-bit), applies the PQ EOTF to nits and BT.2020 luminance
weights, then reads per row (rows 4100..4250 master px, mapped by <scale>) the mean nits in bands at d = 8, 16, 24,
32, 48, 64, 96 px into the eye from the edge (each band +-4 master px), the eye's level 100..150 px in, and the
bright side +4..+40 px. The edge per row is the P10to20 rule's (computed on the master grid, then scaled).
Prints medians over rows for each export and the change.
"""
import sys

import imagecodecs
import numpy as np
import tifffile
from scipy import ndimage as ndi

M1, M2, C1, C2, C3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
Y2020 = np.array([0.2627, 0.6780, 0.0593])
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def nits(path, y0, y1, x1):
    a = imagecodecs.avif_decode(open(path, 'rb').read())
    full = float((1 << 10) - 1) if a.dtype == np.uint16 and a.max() < 1024 else float(np.iinfo(a.dtype).max)
    e = a[y0:y1, :x1, :3].astype(np.float64) / full
    del a
    p = e ** (1 / M2)
    lin = 10000.0 * (np.maximum(p - C1, 0) / (C2 - C3 * p)) ** (1 / M1)
    return lin @ Y2020


tp, ap, s, lab = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
# The far edge on the master grid (P10to20 at (+55, -13)), as vsrule.py.
m = tifffile.memmap('C:/strehl-scratch/impl/qf-review-depthwin/work/P10to20/master.tiff', mode='r')
Y0 = 3900
p10 = np.asarray(m[Y0 - 13:4450 - 13, 55:1255, :3], np.float32).astype(np.float64) @ LUMA
f = ndi.uniform_filter1d(p10, 5, axis=1)
allrows = np.arange(4060, 4321) - Y0
e = []
for r in allrows:
    mid = 0.5 * (f[r, 660:700].mean() + np.percentile(f[r, 760:860], 60))
    hit = np.nonzero(f[r, 700:841] > mid)[0]
    e.append(700 + int(hit[0]) if hit.size else 840)
e = ndi.median_filter(np.array(e), 9, mode='nearest')
rows = np.arange(4100, 4250)
edge = {r: int(e[r - 4060]) for r in rows}
ya, yb, xb = int(4000 * s), int(4350 * s) + 2, int(1300 * s) + 2
DS = (8, 16, 24, 32, 48, 64, 96)
res = {}
for name, p in (('today', tp), ('arm', ap)):
    im = nits(p, ya, yb, xb)

    def band(r, lo, hi):
        yy = int(round(r * s)) - ya
        x0, x1 = int(round(lo * s)), max(int(round(hi * s)), int(round(lo * s)) + 1)
        return im[yy, x0:x1].mean()

    prof = np.array([[band(r, edge[r] - d - 4, edge[r] - d + 4) for d in DS] for r in rows])
    base = np.array([band(r, edge[r] - 150, edge[r] - 100) for r in rows])
    bright = np.array([band(r, edge[r] + 4, edge[r] + 40) for r in rows])
    res[name] = (np.median(prof, 0), float(np.median(base)), float(np.median(bright)))
print('%s (scale %.5f), edge rule P10to20 (median %d), rows 4100..4250' % (lab, s, int(np.median(e))))
for name, (prof, base, bright) in res.items():
    print('  %-5s nits at %s px: %s | eye level 100..150 px %.3f | bright +4..+40 %.3f'
          % (name, ','.join(map(str, DS)), ' '.join('%.3f' % v for v in prof), base, bright))
d = res['arm'][0] - res['today'][0]
print('  change (nits): %s | eye level %+.3f | bright %+.3f'
      % (' '.join('%+.3f' % v for v in d), res['arm'][1] - res['today'][1], res['arm'][2] - res['today'][2]))

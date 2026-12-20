"""qf-veilbuild: the far differences in absolute terms.

    python -I far_abs.py <today master> <arm master> <plan dump prefix> [far px]

Far: more than `far` master px (default 64) from the plan's support (acted cells grown by 3 cells, as support.py).
For every far pixel that differs: |arm - today| per channel (linear, the master's units: the tone line's white is
about 1.15), its size against the pixel's own value, and the same difference in 16-bit sRGB-curve codes of a
display at white 1.0 (code = 65535 x srgb(v), the display transform of the crops), and in 10-bit codes of that
curve (1023 x srgb(v)). Also where they lie: the share of far differing pixels by distance band, and whether any
far pixel's 10-bit code moves by 1 or more.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

pt, pa, pre = sys.argv[1:4]
FAR = float(sys.argv[4]) if len(sys.argv) > 4 else 64.0
info = dict(line.split(' ', 1) for line in open(pre + '-grid.txt').read().splitlines() if ' ' in line)
gw, gh = int(info['width']), int(info['height'])
act = np.fromfile(pre + '-act.f32', dtype='<f4').reshape(gh, gw)
mt, ma = tifffile.memmap(pt, mode='r'), tifffile.memmap(pa, mode='r')
H, W = mt.shape[:2]
s = W // gw
sup_c = ndi.binary_dilation(act > 0, structure=np.ones((3, 3), bool), iterations=3)
dist_c = ndi.distance_transform_edt(~sup_c) * s  # master px to the support, at cell resolution


def srgb(v):
    v = np.clip(v, 0.0, 1.0)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


absd, reld, c16, c10, dist = [], [], [], [], []
for y0 in range(0, H, 512):
    y1 = min(y0 + 512, H)
    t = np.asarray(mt[y0:y1, :, :3], np.float64)
    a = np.asarray(ma[y0:y1, :, :3], np.float64)
    dc = np.repeat(np.repeat(dist_c[y0 // s:(y1 + s - 1) // s], s, 0), s, 1)[:y1 - y0, :W]
    diff = (t != a).any(axis=2) & (dc > FAR)
    if not diff.any():
        continue
    tt, aa = t[diff], a[diff]
    absd.append(np.abs(aa - tt).max(axis=1))
    reld.append((np.abs(aa - tt) / np.maximum(np.abs(tt), 1e-9)).max(axis=1))
    c16.append(np.abs(np.round(65535 * srgb(aa)) - np.round(65535 * srgb(tt))).max(axis=1))
    c10.append(np.abs(np.round(1023 * srgb(aa)) - np.round(1023 * srgb(tt))).max(axis=1))
    dist.append(dc[diff])
if not absd:
    print('far (over %.0f px from the support): no pixel differs' % FAR)
    sys.exit(0)
absd, reld, c16, c10, dist = (np.concatenate(v) for v in (absd, reld, c16, c10, dist))
print('far (over %.0f px from the support): %d px differ (%.4f of the frame)' % (FAR, absd.size, absd.size / (H * W)))
print('  |d| linear: median %.2e p99 %.2e max %.2e' % (np.median(absd), np.percentile(absd, 99), absd.max()))
print('  |d| / value: median %.2e p99 %.2e max %.2e' % (np.median(reld), np.percentile(reld, 99), reld.max()))
print('  16-bit display codes: median %.0f p99 %.0f max %.0f; 10-bit display codes: px moving 1 or more %d, max %.0f'
      % (np.median(c16), np.percentile(c16, 99), c16.max(), int((c10 >= 1).sum()), c10.max()))
for lo, hi in ((64, 128), (128, 256), (256, 512), (512, 1024), (1024, 1e9)):
    m = (dist > lo) & (dist <= hi)
    if m.any():
        print('  %4d..%s px: %d px, |d| max %.2e, 16-bit codes max %.0f' % (lo, '%d' % hi if hi < 1e9 else 'inf',
                                                                             m.sum(), absd[m].max(), c16[m].max()))

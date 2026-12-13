"""Lane p2-hits: the brightest glints and the ground level of two masters (off and on), and every pixel that
changed.

    python -I glints.py <arm off> <arm on> [n=200]

Masters are render/<arm>/master.tiff (full resolution, BT.709 linear float). Glints: the n brightest local maxima of
luma (0.2126 R + 0.7152 G + 0.0722 B) in the off master, at least 15 px apart (maximum filter 15 x 15). For each, the
peak of each channel and of luma over its 5 x 5 window in both masters; a glint "falls" when any of the on
master's window peaks is lower than the off master's by more than tol (default 0) of the glint's luma.
Ground: pixels keyed to exactly (0, 0, 0) in the off arm's key-on.tiff; their master mean and median per channel.
Changed pixels: count, how many lie on the ground, the largest drop and rise of luma.
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

ROOT = pathlib.Path('C:/strehl-scratch/impl/p2-hits/render')
off_arm, on_arm = sys.argv[1], sys.argv[2]
kv = dict(s.split('=', 1) for s in sys.argv[3:] if '=' in s)
n = int(kv.get('n', 200))
TOL = float(kv.get('tol', 0.0))
a = tifffile.imread(str(ROOT / off_arm / 'master.tiff'))[..., :3].astype(np.float32)
b = tifffile.imread(str(ROOT / on_arm / 'master.tiff'))[..., :3].astype(np.float32)
assert a.shape == b.shape, (a.shape, b.shape)
W3 = np.array([0.2126, 0.7152, 0.0722], np.float32)
ya = a @ W3
yb = b @ W3
mx = ndi.maximum_filter(ya, size=15)
peaks = np.argwhere((ya == mx) & (ya > 0))
vals = ya[peaks[:, 0], peaks[:, 1]]
order = np.argsort(-vals)[:n]
fell = 0
rose = 0
rose_max = 0.0
abs_drop = 0.0
abs_rise = 0.0
worst = 0.0
rows = []
for i in order:
    y, x = peaks[i]
    sa = a[max(0, y - 2):y + 3, max(0, x - 2):x + 3].reshape(-1, 3).max(axis=0)
    sb = b[max(0, y - 2):y + 3, max(0, x - 2):x + 3].reshape(-1, 3).max(axis=0)
    la = ya[max(0, y - 2):y + 3, max(0, x - 2):x + 3].max()
    lb = yb[max(0, y - 2):y + 3, max(0, x - 2):x + 3].max()
    # relative to the glint's luma peak, so a near-zero channel does not blow it up
    drop = max(float(np.max(sa - sb)), float(la - lb)) / max(float(la), 1e-12)
    rise = max(float(np.max(sb - sa)), float(lb - la)) / max(float(la), 1e-12)
    rose_max = max(rose_max, rise)
    abs_drop = max(abs_drop, float(np.max(sa - sb)), float(la - lb))
    abs_rise = max(abs_rise, float(np.max(sb - sa)), float(lb - la))
    rose += rise > TOL
    if drop > TOL:
        fell += 1
        worst = max(worst, drop)
        rows.append((int(x), int(y), float(la), float(lb)))
print('%s -> %s: %d brightest glints (luma %.4g to %.4g): %d fell, worst relative drop %.3g; %d rose, largest '
      'relative rise %.3g' % (off_arm, on_arm, len(order), float(vals[order[0]]), float(vals[order[-1]]), fell, worst,
                               rose, rose_max))
# 1.0 in the master is the sensor's reference white at the base exposure (its TIFF description): about
# white - black = 16383 - 512 = 15 871 DN of the A7CR's raw scale, before the colour matrix mixes channels.
print('  largest absolute change of a peak: drop %.3g, rise %.3g master units = %.2f / %.2f DN of the base '
      'exposure (x 15 871)' % (abs_drop, abs_rise, abs_drop * 15871, abs_rise * 15871))
for r in rows[:10]:
    print('  fell at (%d, %d): luma %.6g -> %.6g' % r)
key = ROOT / off_arm / 'key-on.tiff'
if key.exists():
    k = tifffile.imread(str(key))[..., :3]
    ground = k.max(axis=2) == 0
    print('ground (keyed to black in %s): %.4f of the picture' % (off_arm, ground.mean()))
    for name, m in (('off', a), ('on', b)):
        g = m[ground]
        print('  %s master on the ground: mean %s, median %s' % (
            name, np.array2string(g.mean(axis=0), precision=6), np.array2string(np.median(g, axis=0), precision=6)))
else:
    ground = np.zeros(ya.shape, bool)
diff = np.any(a != b, axis=2)
d = yb - ya
rel = np.abs(d) / np.maximum(np.abs(ya), 1e-6)
print('changed pixels: %d (%d on the ground); luma change: largest drop %.4g, largest rise %.4g; |change| over '
      '|luma| at changed pixels: median %.3g, 99.9th pct %.3g; pixels changed by more than 1e-3 of their luma '
      'and more than 1e-4 absolute: %d' % (
          int(diff.sum()), int((diff & ground).sum()), float(-d.min()), float(d.max()),
          float(np.median(rel[diff])) if diff.any() else 0.0, float(np.percentile(rel[diff], 99.9)) if diff.any() else 0.0,
          int(((rel > 1e-3) & (np.abs(d) > 1e-4)).sum())))

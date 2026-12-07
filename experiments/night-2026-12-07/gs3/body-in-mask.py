# python body-in-mask.py <base master> <arm master> <dump prefix> name=x,y,w,h [...]
"""Does the layer soften the body it replaces around the glints? Per crop (master px), over the
samples where the arm's mask is at least 0.5 and neither render's green is above 2 x the crop's
median green (body, not glint): fine-band energy (Gaussian 0.7 minus 1.6 of green, squared, mean)
of the arm over the base, and the same ratio where the mask is zero (must be exactly 1)."""
import json, sys
import numpy as np, tifffile
from scipy import ndimage

A = tifffile.memmap(sys.argv[1])
B = tifffile.memmap(sys.argv[2])
meta = json.loads(open(sys.argv[3] + '.json').read())
mask = np.fromfile(sys.argv[3] + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
out = {}
for spec in sys.argv[4:]:
    name, xywh = spec.split('=')
    x, y, w, h = (int(v) for v in xywh.split(','))
    a = np.asarray(A[y:y + h, x:x + w, 1]).astype(np.float64)
    b = np.asarray(B[y:y + h, x:x + w, 1]).astype(np.float64)
    m = np.repeat(np.repeat(mask, 2, 0), 2, 1)[y:y + h, x:x + w] if False else \
        np.repeat(np.repeat(mask[y // 2:(y + h) // 2 + 1, x // 2:(x + w) // 2 + 1], 2, 0), 2, 1)[y % 2:y % 2 + h, x % 2:x % 2 + w]
    med = float(np.median(a))
    band = lambda f: ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)
    ea, eb = band(a) ** 2, band(b) ** 2
    body = (m >= 0.5) & (a < 2 * med) & (b < 2 * med)
    body = ndimage.binary_erosion(body, iterations=2)
    outside = ndimage.binary_erosion(m <= 0, iterations=4)
    out[name] = {'body_in_mask_share': float(body.mean()),
                 'body_in_mask_energy_ratio': float(eb[body].mean() / ea[body].mean()) if body.any() else None,
                 'body_in_mask_level_ratio': float(b[body].mean() / a[body].mean()) if body.any() else None,
                 'outside_energy_ratio': float(eb[outside].mean() / ea[outside].mean()) if outside.any() else None,
                 'mask_share': float((m > 0).mean())}
print(json.dumps(out, indent=1))

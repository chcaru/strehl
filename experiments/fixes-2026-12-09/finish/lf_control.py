"""Control for the low-frequency quantisation-error estimator (banding_fix.py): a ramp of one code
per 24 px along x, with Gaussian noise of 0, 0.1, 0.2, 0.3 and 0.5 code rms already in the float
signal, rounded versus TPDF-dithered (one code, numpy RNG seed 1; same law as dither.rs).
Low-passed error rms at sigma 4 and 8 px. The estimator must fail rounding on the clean ramp.
"""
import json
import numpy as np
from scipy import ndimage as ndi
rng = np.random.default_rng(1)
x = np.tile(np.arange(2048) / 24.0, (512, 1)) + 40
out = {}
for sn in (0.0, 0.1, 0.2, 0.3, 0.5):
    f = x + rng.normal(0, sn, x.shape) if sn else x
    t = rng.random(x.shape) - rng.random(x.shape)
    row = {}
    for arm, c in (('round', np.round(f)), ('tpdf', np.round(f + t))):
        e = c - x
        row[arm] = {f's{s}': float(np.sqrt((ndi.gaussian_filter(e, s)[64:-64, 64:-64] ** 2).mean())) for s in (4, 8)}
        row[arm]['total'] = float(np.sqrt(((c - f) ** 2).mean()))
    out[f'noise_{sn}'] = row
print(json.dumps(out, indent=1))

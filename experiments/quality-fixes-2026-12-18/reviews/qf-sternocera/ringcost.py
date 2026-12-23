"""Question 4: what STREHL_GLINT_LAYER_RING=layer costs in the ring round the glints.   python ringcost.py DUMP_PREFIX DEFAULT.tiff RING.tiff OFF.tiff OUT.json
Pixels under the layer's mask (over a half) and outside its grown core: median of the green's fine part (the picture less a Gaussian of 1.5 px, magnitude) and median light, each over the default's. Null: the
pixels outside the mask, where the three must agree. Medians, so that the glints' own flanks do not rule."""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

pre, *f, out = sys.argv[1:]
j = json.load(open(pre + '.json'))
rd = lambda n: np.fromfile(pre + '-%s.f32' % n, np.float32).reshape(j['h'], j['w'])      # noqa: E731
up = lambda v: np.kron(v, np.ones((2, 2), bool))      # noqa: E731
mask, core = rd('mask'), nd.maximum_filter(rd('core'), 3)
cl = {'ring (mask over a half, no core)': up((mask > .5) & (core <= 0)), 'outer ring (mask under a half)': up((mask > 0) & (mask <= .5) & (core <= 0)), 'outside the mask, within 24 px of it': up((mask <= 0) & (nd.maximum_filter(mask, 25) > 0))}
rows = {}
for n, p in zip(('default', 'ring=layer', 'layer off'), f):
    v = np.array(tifffile.memmap(p)[..., 1])
    h = np.abs(v - nd.gaussian_filter(v, 1.5))
    rows[n] = {c: (float(np.median(h[k])), float(np.median(v[k]))) for c, k in cl.items()}
res = {c: {'px': int(k.sum())} | {n: {'fine part over default': round(rows[n][c][0] / rows['default'][c][0], 3), 'light over default': round(rows[n][c][1] / rows['default'][c][1], 3)} for n in ('ring=layer', 'layer off')} for c, k in cl.items()}
print(json.dumps(res, indent=1))
json.dump(res, open(out, 'w'), indent=1)

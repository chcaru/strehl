"""Review of lane expose-long: the glint window in the product's own display rendering (result.tiff) and in the
linear masters (1 s units), both arms: pixels at the top code by channel pattern, and the linear peak values."""
import json
import sys

import numpy as np
import tifffile

SCR = 'C:/strehl-scratch/impl/review-expose'
out = {}
for t, (y0, x0) in json.loads(sys.argv[1]).items():
    r = tifffile.imread('%s/out/%s/result.tiff' % (SCR, t))[y0:y0 + 384, x0:x0 + 384, :3]
    top = r >= 65535
    tag = t if t != 'B6-d2' else 'B6-d'
    g = json.load(open('%s/tiles/%s.geom.json' % (SCR, tag)))
    m = np.load('%s/out/%s/master16.npy' % (SCR, tag), mmap_mode='r')[y0:y0 + 384, x0:x0 + 384].astype(np.float64)
    m = m / np.array(g['scale'])
    d = dict(all_three_at_top=int(top.all(-1).sum()), green_only_at_top=int((top[..., 1] & ~top[..., 0] & ~top[..., 2]).sum()),
             any_at_top=int(top.any(-1).sum()), pixels=384 * 384,
             linear_peak_1s_units=m.max((0, 1)).tolist(),
             linear_999_percentile=np.percentile(m.reshape(-1, 3), 99.9, 0).tolist(),
             linear_g_over_r_at_green_peak_top20=float(np.median((m[..., 1] / np.maximum(m[..., 0], 1e-9)).ravel()[np.argsort(m[..., 1].ravel())[-20:]])))
    out[t] = d
    print(t, json.dumps(d))

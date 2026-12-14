"""Review: OKLab colour difference (x100) of each D3 proxy against today on a crop. 1 is near a just-noticeable
difference for OKLab x100 at side-by-side viewing (about 2 for single colours); the numbers are for comparing the
two proxies, not a visibility verdict."""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/review-screen/scripts')
import d3spec as d  # noqa: E402

for tag, x, y, s in [('harl', 6800, 3000, 400), ('scarab', 6400, 3000, 400), ('moth', 1600, 1400, 400),
                     ('harl', 6300, 2500, 1494)]:
    o = np.asarray(d.load(tag)[y:y + s, x:x + s])
    m = np.asarray(d.master(tag)[y:y + s, x:x + s], np.float64)
    new, _ = d.d3(o)
    lane = d.lane_proxy(o, m)
    lo = d.oklab(d.dec(o / 65535.0))
    lit = lo[..., 0] > 0.2
    out = [tag, x, y, s]
    for name, p in (('spec', new), ('lane', lane)):
        lp = d.oklab(d.dec(p / 65535.0))
        de = 100 * np.linalg.norm(lp - lo, axis=-1)[lit]
        dl = 100 * (lp[..., 0] - lo[..., 0])[lit]
        dc = 100 * (np.hypot(lp[..., 1], lp[..., 2]) - np.hypot(lo[..., 1], lo[..., 2]))[lit]
        out.append('%s dE med %.2f p95 %.2f | dL med %+.2f | dC med %+.2f' % (
            name, np.median(de), np.percentile(de, 95), np.median(dl), np.median(dc)))
    print(*out)

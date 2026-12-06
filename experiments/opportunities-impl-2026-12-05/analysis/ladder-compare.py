"""Ladder on against off on the same capture: are the linear masters on one scale, and where do they differ?

  python ladder-compare.py <on/master.tiff> <off/master.tiff>

Both masters are pre-tone linear (the merge's units). Sites are binned by the brightest colour of the
mean of the two masters (binning on one arm biases the ratio toward it); per bin the median ratio on/off (level agreement) and the spread of on - off in 8 x 8 blocks'
local residual (noise: each master minus its own 3 x 3 box mean, robust sigma), on and off separately.
"""
import sys

import numpy as np
import tifffile
from scipy.ndimage import uniform_filter


def load(p):
    a = tifffile.memmap(p) if True else None
    return np.asarray(a, dtype=np.float32)


def main():
    on, off = load(sys.argv[1]), load(sys.argv[2])
    assert on.shape == off.shape, (on.shape, off.shape)
    print('shape', on.shape)
    top_off = off.max(2)
    top_mean = (0.5 * (on + off)).max(2)
    ref = np.percentile(top_off[top_off > 0], 99.0)
    print('off p99 of brightest colour %.4f, max %.3f; on max %.3f' % (ref, top_off.max(), on.max()))
    edges = ref * np.array([0.02, 0.1, 0.3, 0.6, 1, 2, 4, 8, 16, 32, 64])
    resid = {}
    for name, a in (('on', on), ('off', off)):
        g = a[..., 1]
        resid[name] = g - uniform_filter(g, 3)
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = (top_mean >= lo) & (top_mean < hi)
        n = int(sel.sum())
        if n < 200:
            continue
        r = []
        for c in range(3):
            o, f = on[..., c][sel], off[..., c][sel]
            ok = f > 1e-6
            r.append(float(np.median(o[ok] / f[ok])))
        mad = lambda x: 1.4826 * float(np.median(np.abs(x - np.median(x))))
        so, sf = mad(resid['on'][sel]), mad(resid['off'][sel])
        diff = (on[..., 1] - off[..., 1])[sel]
        print('mean level %7.3f-%7.3f x p99: n %9d | on/off median R %.4f G %.4f B %.4f | green local sigma on %.5f off %.5f (on/off %.2f) | |on-off| p50 %.5f p99 %.5f'
              % (lo / ref, hi / ref, n, r[0], r[1], r[2], so, sf, so / max(sf, 1e-12),
                 float(np.median(np.abs(diff))), float(np.percentile(np.abs(diff), 99))))

    # sites at or above 0.95 of a level, per arm (the base pin is near 8 x p99 here; scanned)
    for lvl in (0.8, 0.9, 1.0, 1.1):
        print('brightest colour >= %.2f: on %.4f %%, off %.4f %%' % (lvl, 100 * float((on.max(2) >= lvl).mean()), 100 * float((off.max(2) >= lvl).mean())))


main()

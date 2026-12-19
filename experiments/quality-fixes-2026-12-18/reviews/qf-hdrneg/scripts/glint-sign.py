"""Reviewer qf-review-hdrneg: the sign of the glints' hue turn in u'v' (positive =
counter-clockwise around D65), dragonfly re-stack, negative pixels over 203 nits."""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-hdrneg/scripts')

from analyse import load  # noqa: E402

M709_XYZ = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
M2020_XYZ = np.array([[0.6370, 0.1446, 0.1689], [0.2627, 0.6780, 0.0593], [0.0000, 0.0281, 1.0610]])
WP = np.array([0.19784, 0.46832])


def uv(rgb, m):
    xyz = rgb @ m.T
    d = xyz[:, 0] + 15 * xyz[:, 1] + 3 * xyz[:, 2]
    return np.stack([4 * xyz[:, 0] / d, 9 * xyz[:, 1] / d], axis=1) - WP


def ang(c):
    return np.degrees(np.arctan2(c[:, 1], c[:, 0]))


idx, rec, meta = load(sys.argv[1])
neg = (idx & 0x80000000) != 0
pre, lp, lo, ly, lg = rec[:, 3:6], rec[:, 6:9], rec[:, 9:12], rec[:, 12:15], rec[:, 18:21]
yl = ly @ np.array([0.2627, 0.6780, 0.0593])
peak = 0.999 * meta['peak']
hit = np.maximum.reduce([lp.max(1), lo.max(1), ly.max(1), lg.max(1)]) >= peak
up = uv(pre, M709_XYZ)
g_ = uv(np.array([[0.0, 1.0, 0.0]]), M709_XYZ)[0]
b_ = uv(np.array([[0.0, 0.0, 1.0]]), M709_XYZ)[0]
print(f'hue angle (deg) of the BT.709 green primary {np.degrees(np.arctan2(g_[1], g_[0])):.1f}, blue primary {np.degrees(np.arctan2(b_[1], b_[0])):.1f}')
for lab, m in (('no arm at the peak', neg & (yl >= 203) & ~hit), ('an arm at the peak', neg & (yl >= 203) & hit)):
    a0 = ang(up[m])
    print(f'{lab}: n={m.sum()}, pre hue p50 {np.median(a0):.1f} deg')
    for an, L in (('today', lp), ('odd', lo), ('gain', lg), ('refY', ly)):
        d = (ang(uv(L[m], M2020_XYZ)) - a0 + 180) % 360 - 180
        print(f'   {an}: signed hue turn p50 {np.median(d):+.2f} deg (p10 {np.percentile(d, 10):+.1f}, p90 {np.percentile(d, 90):+.1f})')

"""Controls for repeat.py, on one real master M (B5's default): the 'default' pair is M and M plus fresh noise; the
'exact' pair is (a) M plus noise four times the power, each capture its own (repeating detail must read 1.00,
own power far over 1); (b) a [1 2 1] blur of M, with fresh noise (repeating detail must fall as the blur's
squared transfer: about 0.84 / 0.45 / 0.15 / 0.02 at the rings' centres).

  python repeat_ctl.py <master> <scratch dir>
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy.ndimage import convolve1d, shift as ndshift

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import repeat  # noqa: E402

M = tifffile.imread(sys.argv[1]).astype(np.float32)[..., :3]
d = pathlib.Path(sys.argv[2])
rng = np.random.default_rng(5)
sd = 0.002 * float(np.percentile(M, 99))


def noisy(img, k):
    return (img + rng.standard_normal(img.shape).astype(np.float32) * sd * k).astype(np.float32)


second = ndshift(M, (1.3, -0.7, 0), order=3).astype(np.float32)          # the other capture: moved, re-noised
tifffile.imwrite(d / 'c-d5.tif', M)
tifffile.imwrite(d / 'c-d6.tif', noisy(second, 1))
tifffile.imwrite(d / 'c-e5.tif', noisy(M, 2))
tifffile.imwrite(d / 'c-e6.tif', noisy(second, 2))
print('== control a: exact arm = the same masters with 4x the noise power')
repeat.main(*(str(d / ('c-%s.tif' % k)) for k in ('d5', 'd6', 'e5', 'e6')), str(d / 'c-a.json'))
k = np.array([0.25, 0.5, 0.25], np.float32)
blur = lambda im: convolve1d(convolve1d(im, k, 0), k, 1)
tifffile.imwrite(d / 'c-e5.tif', noisy(blur(M), 1))
tifffile.imwrite(d / 'c-e6.tif', noisy(blur(second), 1))
print('== control b: exact arm = a [1 2 1] blur of the same masters')
repeat.main(*(str(d / ('c-%s.tif' % k)) for k in ('d5', 'd6', 'e5', 'e6')), str(d / 'c-b.json'))
for k in ('d5', 'd6', 'e5', 'e6'):
    (d / ('c-%s.tif' % k)).unlink()

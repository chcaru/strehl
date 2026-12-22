"""python fringe.py OFF.tiff ARM.tiff [ARM.tiff ...]
What a rim arm costs where it acts (the pixels the first ARM changes against OFF). Per file: purple pixels per
million (red and blue both over 1.2 x green + 0.01: a purple line where green dips), colour speckle (median absolute
deviation of (R-G)/(R+G+B) and (B-G)/(R+G+B) from their 5 x 5 mean, x1000, where the sum is over 0.05), and green's
fine band (the median of |G - its 3 x 3 mean| / (its 3 x 3 mean + 0.01), x1000)."""
import pathlib, sys
import numpy as np, tifffile
from scipy import ndimage as ndi
off = np.nan_to_num(tifffile.imread(sys.argv[1])[..., :3], copy=False)
where = None
for f in sys.argv[1:]:
    if f == sys.argv[1]:
        m = off
        first = np.nan_to_num(tifffile.imread(sys.argv[2])[..., :3], copy=False)
        where = (first != off).any(2)
        del first
    else:
        m = np.nan_to_num(tifffile.imread(f)[..., :3], copy=False)
    purple = ((np.minimum(m[..., 0], m[..., 2]) > 1.2 * np.maximum(m[..., 1], 0) + .01) & where).sum() / where.sum() * 1e6
    s = np.maximum(m.sum(2), .05)
    lit = where & (s > .05)
    out = []
    for c in (0, 2):
        q = (m[..., c] - m[..., 1]) / s
        out.append(1000 * np.median(np.abs(q - ndi.uniform_filter(q, 5))[lit]))
    g = np.maximum(m[..., 1], 0)
    b = ndi.uniform_filter(g, 3)
    fine = 1000 * np.median((np.abs(g - b) / (b + .01))[lit])
    print('%-16s where %.2f %%; purple %7.0f per million; colour speckle R-G %.1f B-G %.1f; green fine band %.1f' % (
        pathlib.Path(f).parent.name, 100 * where.mean(), purple, *out, fine), flush=True)

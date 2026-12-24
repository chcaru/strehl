"""depth.npy: the depth map of a default render with its unsure cells filled from the nearest sure one, median 5 x 5.

    python -B depthfield.py <result.depth.tif> <out.npy>
"""
import sys
import numpy as np
import tifffile
from scipy.ndimage import distance_transform_edt, median_filter

with tifffile.TiffFile(sys.argv[1]) as t:
    d, c = [p.asarray().astype('f4') for p in t.pages]
unsure = ~np.isfinite(d) | (np.nan_to_num(c) < 4) | (d <= 0)
near = distance_transform_edt(unsure, return_distances=False, return_indices=True)
np.save(sys.argv[2], median_filter(d[tuple(near)], 5).astype('<f4'))

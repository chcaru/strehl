"""Shared by seam_metric.py: the depth map read and a plane's hard share, as seam.py makes them."""
import numpy as np
import tifffile
from scipy import ndimage

CELL = 16


def depth_px(run, ox, oy, S):
    t = tifffile.TiffFile(run + "/result.depth.tif")
    dep, con = t.pages[0].asarray(), t.pages[1].asarray()
    valid = con > 0
    ys = (np.arange(oy, oy + S) + 0.5) / CELL - 0.5
    xs = (np.arange(ox, ox + S) + 0.5) / CELL - 0.5
    yy, xx = np.meshgrid(ys, xs, indexing="ij")
    d = ndimage.map_coordinates(dep, [yy, xx], order=1, mode="nearest")
    v = ndimage.map_coordinates(valid.astype(float), [yy, xx], order=1, mode="nearest") > 0.5
    return d, v


def hard(d, v, k):
    return ndimage.gaussian_filter(((np.rint(d) == k) & v).astype(np.float32), 2.0)

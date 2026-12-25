"""rims.py's two functions, for any picture"""
import numpy as np; from scipy import ndimage as nd
def band(v, edge=32):
    hot = v[..., 1] > 6000; lab, n = nd.label(hot); sz = nd.sum(hot, lab, range(1, n + 1)); hot = np.isin(lab, 1 + np.flatnonzero(sz >= 12)); k = (nd.distance_transform_edt(~hot) <= 10) & (nd.distance_transform_edt(hot) <= 4); k[:edge] = k[-edge:] = False; k[:, :edge] = k[:, -edge:] = False; return k
def torn(v):
    out = np.zeros(v.shape[:2], bool)
    for c in range(3): x = np.ascontiguousarray(v[..., c]).astype(np.float32); m = np.maximum(nd.median_filter(x, 5), 20); out |= (x < .5 * m - 10) | (x > 2 * m + 10)
    return out

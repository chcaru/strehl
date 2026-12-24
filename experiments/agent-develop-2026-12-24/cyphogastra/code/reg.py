"""warp(m): a picture in the crossed frame (already moved by whole pixels, +6, -1) onto the harsh one: the rest of the plain fit in shift.json, one cubic resampling."""
import cv2, json, numpy as np
from where import W
f = np.array(json.load(open(W + 'src/crossed/shift.json'))['fit']); f[0] -= (-6, 1)      # rows: shift, per 1000 px of x, of y, from the middle (3168, 4752)
M = np.array([[1 + f[1, 0] / 1000, f[2, 0] / 1000, f[0, 0] - 3.168 * f[1, 0] - 4.752 * f[2, 0]], [f[1, 1] / 1000, 1 + f[2, 1] / 1000, f[0, 1] - 3.168 * f[1, 1] - 4.752 * f[2, 1]]])
def warp(m): return cv2.warpAffine(m, M, m.shape[1::-1], flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)

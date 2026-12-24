"""What the weevil plates share: the two developed stacks, their places in each other, the relief, the ruler."""
import json

import cv2
import numpy as np
import tifffile
from scipy.ndimage import binary_erosion, binary_opening, gaussian_filter, label, median_filter

from geomgw import master_to_plate
from sheet import decode

G = 'G:/strehl-work/tb3-plate-and-motion/'
S = 'C:/strehl-scratch/impl/tb3-plate-and-motion/'
PLATES = 'C:/strehl-scratch/impl/qf-plates/plates/'
CLOSE = 'C:/Users/chris/Pictures/Strehl/strehl-1795477911678-55588-0/'
RUN = 'C:/strehl-scratch/impl/qf-c25/runs/u-gw/'

UM = 3.87              # um a master pixel of the whole weevil, +/- 4 % (slide, registration, end of the lens)
CLOSER = 2.9137        # the close stack over the whole, by registration
UM_CLOSE = UM / CLOSER
UM_PLANE = 57.5        # um a focal plane, +/- 10 %, from how fast a sharp surface blurs; see depthscale.py

M2P = master_to_plate()
C2M = np.array(json.load(open(S + 'regclose.json'))['A'])


def join(a, b):
    """a after b, both 2 x 3."""
    return np.c_[a[:, :2] @ b[:, :2], a[:, :2] @ b[:, 2] + a[:, 2]]


C2P = join(M2P, C2M)


def look(name):
    """A developed plate as linear light, Display P3."""
    a = tifffile.memmap(PLATES + f'glitter-weevil-{name}-16bit.tif', mode='r')
    out = np.empty(a.shape, np.float32)
    for y in range(0, len(a), 512):
        out[y:y + 512] = decode(a[y:y + 512].astype(np.float32) / 65535)
    return out


def close_like(main, src=CLOSE + 'master.tiff'):
    """The close master through one matrix and one curve fitted to the whole weevil's develop where the two
    overlap: the inset takes the plate's look."""
    m = tifffile.memmap(src, mode='r')
    c = np.array(m, np.float32)
    s = 12
    small = c[:6336 // s * s, :9504 // s * s].reshape(6336 // s, s, 9504 // s, s, 3).mean((1, 3))
    T = C2P.copy()
    T[:, :2] *= s
    T[:, 2] = C2P[:, :2] @ np.array([s / 2 - .5] * 2) + C2P[:, 2]
    soft = cv2.GaussianBlur(main, (0, 0), s / CLOSER / 2)
    there = cv2.warpAffine(soft, T, small.shape[1::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    h, w = small.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    inside = ((xx * s - 4300) / 1900) ** 2 + ((yy * s - 3300) / 1900) ** 2 < 1
    a, b = small[inside], there[inside]
    ok = (b.max(1) < .5) & (b.min(1) >= 0)
    P3 = np.array([[.8225, .1774, 0], [.0332, .9669, 0], [.0171, .0724, .9108]])
    a = a @ P3.T
    # One gain and one saturation, so that level and colourfulness agree cell for cell in the median.
    lum = lambda v: v @ np.array([.2290, .6917, .0793])
    col = lambda v, k: np.median((lambda q: (q.max(1) - q.min(1)) / q.max(1))(np.maximum(lum(v)[:, None] + k * (v - lum(v)[:, None]), 1e-6)))
    want = np.median((b[ok].max(1) - b[ok].min(1)) / b[ok].max(1))
    k = min(np.arange(.8, 2.5, .01), key=lambda k: abs(col(a[ok], k) - want))
    g = np.median(lum(b[ok]) / lum(a[ok]))
    print('look: gain %.2f saturation %.2f' % (g, k))
    c = c @ P3.T.astype(np.float32)
    l = lum(c)[..., None].astype(np.float32)
    out = np.maximum(l + np.float32(k) * (c - l), 0) * np.float32(g)
    # A shoulder, as the plate has: values over 0.6 are bent to stay under 1.
    top = out.max(2, keepdims=True)
    k0 = .5
    bent = np.where(top > k0, k0 + (1 - k0) * (1 - np.exp(-(top - k0) / (1 - k0))), top)
    return out * bent / np.maximum(top, 1e-6)


def relief(main, step=8):
    """The depth map on the plate's grid (one value every `step` px): planes, and the subject's own mask."""
    z = tifffile.imread(RUN + 'result.depth.tif', key=0).astype(np.float32)
    # A silhouette's cells answer with the far planes; they are taken out and closed from inside.
    cell = np.array([[16., 0, 7.5], [0, 16., 7.5]])
    T = join(M2P, cell)
    inv = cv2.invertAffineTransform(T)
    H, W = main.shape[0] // step, main.shape[1] // step
    grid = np.array([[step, 0, step / 2 - .5], [0, step, step / 2 - .5]], float)
    zz = cv2.warpAffine(z, join(inv, grid), (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=np.nan)
    lum = main[:H * step, :W * step].max(2).reshape(H, step, W, step).mean((1, 3))
    lum = gaussian_filter(lum, 3)
    mask = binary_opening(lum > .0012, iterations=3)
    n, _ = label(mask)
    keep = np.bincount(n.ravel())
    mask = (keep > 1500)[n] & (n > 0)
    return zz, mask


def smooth_inside(z, mask, s, edge=4):
    """Smoothed with values from inside the mask only."""
    inner = binary_erosion(mask, iterations=edge) & np.isfinite(z)
    v = median_filter(np.where(inner, z, np.nanmedian(z[inner])), 9)
    w = gaussian_filter(inner.astype(np.float32), s)
    return np.where(mask, gaussian_filter(np.where(inner, v, 0).astype(np.float32), s) / np.maximum(w, 1e-3), np.nan)

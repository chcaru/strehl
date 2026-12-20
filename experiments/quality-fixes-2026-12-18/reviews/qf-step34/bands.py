"""Review of qf-step34: per-cell band powers of a linear master, optionally after a planted defect.

    python -I bands.py <master.tiff> <out.npz> [plant]

Same measure as the lane's audit.py (cube-root luma; difference-of-Gaussian bands B0 sigma 0.5/1, B1 1/2,
B2 2/4; per 16 px cell the band power), read in strips so memory stays near 1 GB. Also stores the cell level,
the cell's peak linear luma (for the glint mask) and, for a plant, nothing else.

plant (made from the given master, which should be step 17's):
  blur:<s>                     Gaussian of s px everywhere (variance-matched below 0.8 px, see blur()).
  band:<a>:<truth>             focus banding that grows with distance to the nearest step-34 plane:
                               sigma = a * dist, dist in step-17 planes (0 on a kept plane, 1 midway),
                               the distance taken from <truth>: d17 (the step-17 depth map, which the measure
                               also uses: the lane's assumption) or d34 (step 34's own map x 2 where it measured
                               with contrast >= 10, else d17: an independent estimate of where focus lies).
  warp:<f>:<d>                 step 17 resampled (cubic spline) at a scale f about the frame centre plus a shift of
                               d px on both axes: f = 1.0018 is the two arms' coverage-scale difference (0.9890 /
                               0.9872); f = 1 with d = 0.37 is the interpolation alone, cells still aligned.
  step:<a>:<truth>             the lane's kind: sigma a only where dist >= 0.75, else none.
"""
import os
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

CELL, STRIP, MARGIN = 16, 1024, 32
RUNS = 'C:/strehl-scratch/impl/qf-step34/runs'
master, out = sys.argv[1], sys.argv[2]
plant = sys.argv[3] if len(sys.argv) > 3 else ''
m = tifffile.memmap(master)
H, W = m.shape[:2]
hc, wc = H // CELL, W // CELL


def luma_lin(y0, y1):
    a = np.asarray(m[y0:y1], dtype=np.float32)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def cellsum(x):
    return x[: hc * CELL if x.shape[0] >= hc * CELL else x.shape[0] // CELL * CELL, : wc * CELL].reshape(
        -1, CELL, wc, CELL).sum(axis=(1, 3))


def blur(x, s):
    """A Gaussian of standard deviation s px whose variance is right also below 0.8 px.

    scipy's sampled Gaussian is nearly the identity under about 0.4 px (its taps at +-1 px are exp(-1/2s^2)),
    so small plants made with it plant nothing. Below 0.8 px this uses the separable three-tap kernel
    [a, 1 - 2a, a] with a = s^2 / 2, whose variance is exactly s^2.
    """
    if s >= 0.8:
        return ndi.gaussian_filter(x, s)
    a = s * s / 2
    k = np.array([a, 1 - 2 * a, a], np.float32)
    return ndi.convolve1d(ndi.convolve1d(x, k, axis=0, mode='reflect'), k, axis=1, mode='reflect')


sigma_px = None
if plant.startswith(('band:', 'step:')):
    kind, a, truth = plant.split(':')
    a = float(a)
    d17 = tifffile.imread(RUNS + '/s17-def/result.depth.tif').astype(np.float64)
    depth = d17[0].copy()
    if truth == 'd34':
        d34 = tifffile.imread(RUNS + '/s34-giv/result.depth.tif').astype(np.float64)
        v, c = np.unique(d34[0][d34[1] > 0], return_counts=True)
        f34 = v[np.argmax(c)]
        use = (d34[1] >= 10) & (d34[0] != f34)
        depth[use] = 2 * d34[0][use]
    dist = np.abs(depth - 2 * np.round(depth / 2))
    end = (depth < 0.5) | (depth > 62.5)
    if kind == 'band':
        s = a * np.clip(dist, 0, 1)
    else:
        s = np.where(dist >= 0.75, a, 0.0)
    s[end] = 0
    sigma_px = s  # per cell
    levels = np.unique(np.round(s / max(a, 1e-9) * 8) / 8 * a)


def transform(x, y0, y1):
    if plant.startswith('blur:'):
        return blur(x, float(plant.split(':')[1]))
    if sigma_px is None:
        return x
    r0 = y0 // CELL
    rows = -(-(y1 - y0) // CELL) + 1
    sc = sigma_px[r0:r0 + rows]
    sc = np.round(sc / max(float(plant.split(':')[1]), 1e-9) * 8) / 8 * float(plant.split(':')[1])
    pix = np.repeat(np.repeat(sc, CELL, 0), CELL, 1)
    off = y0 - r0 * CELL
    pix = pix[off:off + (y1 - y0), : x.shape[1]]
    if pix.shape[1] < x.shape[1]:
        pix = np.pad(pix, ((0, 0), (0, x.shape[1] - pix.shape[1])))
    if pix.shape[0] < x.shape[0]:
        pix = np.pad(pix, ((0, x.shape[0] - pix.shape[0]), (0, 0)), mode='edge')
    y = x.copy()
    for lv in np.unique(pix):
        if lv <= 0:
            continue
        sel = pix == lv
        y[sel] = blur(x, lv)[sel]
    return y


def warped(y0, y1):
    f, d = (float(v) for v in plant.split(':')[1:3])
    cy, cx = (H - 1) / 2, (W - 1) / 2
    yy = cy + (np.arange(y0, y1) - cy) / f + d
    xx = cx + (np.arange(W) - cx) / f + d
    r0, r1 = max(0, int(np.floor(yy.min())) - 4), min(H, int(np.ceil(yy.max())) + 5)
    src = luma_lin(r0, r1)
    gy, gx = np.meshgrid(yy - r0, xx, indexing='ij')
    return ndi.map_coordinates(src, [gy, gx], order=3, mode='nearest').astype(np.float32)


P = np.zeros((3, hc, wc))
L = np.zeros((hc, wc))
PK = np.zeros((hc, wc))
for s0 in range(0, hc * CELL, STRIP):
    s1 = min(s0 + STRIP, hc * CELL)
    y0, y1 = max(0, s0 - MARGIN), min(H, s1 + MARGIN)
    lin = warped(y0, y1) if plant.startswith('warp:') else luma_lin(y0, y1)
    lin = transform(lin, y0, y1) if plant.startswith('blur:') else lin
    x = np.cbrt(np.maximum(lin, 0))
    if plant and not plant.startswith(('blur:', 'warp:')):
        # the banding plants act on the cube-root image, as the lane's plants act on the measured image
        x = transform(x, y0, y1)
    g = [ndi.gaussian_filter(x, s) for s in (0.5, 1.0, 2.0, 4.0)]
    bands = [g[0] - g[1], g[1] - g[2], g[2] - g[3]]
    a_, b_ = s0 - y0, s1 - y0
    r0, r1 = s0 // CELL, s1 // CELL
    for i in range(3):
        P[i, r0:r1] = cellsum(bands[i][a_:b_] ** 2)
    L[r0:r1] = cellsum(x[a_:b_]) / CELL ** 2
    PK[r0:r1] = lin[a_:b_, : wc * CELL].reshape(-1, CELL, wc, CELL).max(axis=(1, 3))
np.savez(out, P=P, L=L, PK=PK, master=master, plant=plant)
print('wrote', out, 'shape', P.shape, 'plant', plant or 'none')

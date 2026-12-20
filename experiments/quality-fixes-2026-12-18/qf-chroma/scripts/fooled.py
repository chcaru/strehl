"""qf-chroma: can line 3's colour-noise measure be fooled by structure? A NOISELESS synthetic scene of scale-like
blobs and hair-like strands (bright saturated colours on a dark ground of another colour, edges blurred by a
0.7 px Gaussian as optics would), run through each filter. With no noise at all, any "colour noise" the measure
reads is scene structure; the truth (the unfiltered scene) shows what a perfect filter would read.

    python fooled.py <render log for the camera matrix>
"""
import sys

import numpy as np
from scipy import ndimage as ndi

import chromalib as L

c = L.cam_from_out(sys.argv[1])
ci = np.linalg.inv(c)
rng = np.random.default_rng(5)
n = 400
yy, xx = np.mgrid[0:n, 0:n]
cam = np.zeros((n, n, 3))
cam[:] = [0.010, 0.012, 0.016]  # dark blue-grey ground
cols = np.array([[0.55, 0.45, 0.05], [0.20, 0.50, 0.10], [0.50, 0.25, 0.04], [0.30, 0.40, 0.35]])
for _ in range(260):  # scales: ellipses at random orientations
    cx, cy = rng.uniform(0, n, 2)
    a, b = rng.uniform(4, 14), rng.uniform(2, 7)
    th = rng.uniform(0, np.pi)
    u = (xx - cx) * np.cos(th) + (yy - cy) * np.sin(th)
    v = -(xx - cx) * np.sin(th) + (yy - cy) * np.cos(th)
    m = (u / a) ** 2 + (v / b) ** 2 < 1
    cam[m] = cols[rng.integers(len(cols))] * rng.uniform(0.5, 1.0)
for _ in range(60):  # hairs: thin strands
    x0, y0 = rng.uniform(0, n, 2)
    th = rng.uniform(0, np.pi)
    t = np.linspace(-40, 40, 400)
    px = np.clip((x0 + t * np.cos(th)).astype(int), 0, n - 1)
    py = np.clip((y0 + t * np.sin(th)).astype(int), 0, n - 1)
    cam[py, px] = [0.60, 0.50, 0.30]
cam = np.stack([ndi.gaussian_filter(cam[..., k], 0.7) for k in range(3)], -1).astype(np.float32)
truth = cam.astype(np.float64) @ ci.T
white = 1.2 * (truth @ L.LUMA).max()
arms = {'truth (raw)': cam, 'default': L.smooth_chroma(cam)}
for k in (3, 10, 30):
    arms['guided:%d' % k] = L.guided(cam, 14848.0, 0.229, 0.99, k)
cl = L.classes(truth, cam, white, 0.0)
lab_t = L.oklab(truth)
print('noiseless scene %d px; classes: bright %d, dark %d, lit %d' % (n, cl['bright'].sum(), cl['dark'].sum(), cl['lit'].sum()))
for arm, v in arms.items():
    lab = L.oklab(v.astype(np.float64) @ ci.T)
    q = {name: L.measure(lab_t, lab, cl[name]) for name in ('bright', 'dark', 'lit')}
    print('  %-12s bright: chroma x%.3f "noise" a/b %.2f/%.2f | dark: chroma x%.3f "noise" %.2f/%.2f | lit "noise" %.2f/%.2f' % (
        arm, q['bright']['ratio'], q['bright']['na'], q['bright']['nb'], q['dark']['ratio'], q['dark']['na'],
        q['dark']['nb'], q['lit']['na'], q['lit']['nb']))

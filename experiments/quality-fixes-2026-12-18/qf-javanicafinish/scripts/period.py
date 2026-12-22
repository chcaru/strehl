"""Does the light of the union follow the pass (every third plane) or the highlight groups (three planes with, three without)?

    python period.py <p1 master> <union run folder> <register json, p1 to union>

Per 16 px cell of the union's depth map (page 0 is the plane index): log2 of the union's light over pass 1's at the same place of
the animal, less its blur over 21 cells. Averaged by plane index modulo 3 and modulo 6; the null gives every plane a class at random
(cells of one plane stay together), 400 times. Controls: the cells of pass 2 and 3 made 3.4 % and 5.7 % brighter, the step the
captures have, must be found by the first; planes 1 to 3 of every six made 3 % brighter must be found by the second.
Fooled: a cell whose light comes from several planes shows less of a step than one plane would.
"""
import json
import sys

import cv2
import numpy as np
import tifffile

L = np.array([.2126, .7152, .0722], np.float32)
p1, run, reg = sys.argv[1:]
m = np.array(json.load(open(reg))['affine'], float)
b = np.maximum(np.asarray(tifffile.memmap(run + '/master.tiff')) @ L, 0)
a = np.maximum(np.asarray(tifffile.memmap(p1)) @ L, 0)
a = cv2.warpAffine(a, m, (b.shape[1], b.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)
z = np.squeeze(tifffile.imread(run + '/result.depth.tif'))
z = z[0] if z.ndim == 3 else z
H, W = z.shape
near = cv2.dilate((b > .25).astype(np.uint8), np.ones((33, 33), np.uint8)) > 0
ca, cb = (cv2.resize(np.minimum(v, .25), (W, H), interpolation=cv2.INTER_AREA) for v in (a, b))
near = cv2.resize(near.astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA) > 0
ok = (ca > .001) & (cb > .001)
r = np.where(ok, np.log2(np.maximum(cb, 1e-9) / np.maximum(ca, 1e-9)), 0).astype(np.float32)
r -= cv2.blur(r, (21, 21)) / np.maximum(cv2.blur(ok.astype(np.float32), (21, 21)), .05)
iz = np.round(z).astype(int)
rng = np.random.default_rng(0)


def by(v, i, cls, n):
    return np.array([v[cls[i] == j].mean() for j in range(n)])


for name, k in (('body, away from bright flakes', ok & ~near), ('within 16 px of light over 0.25 (flakes and glints)', ok & near)):
    v, i = np.clip(r[k], -.5, .5), iz[k]
    print('%s: %d cells, deviation %.4f stops' % (name, len(v), 1.4826 * np.median(np.abs(v - np.median(v)))))
    N = iz.max() + 7
    for n, t, plant in ((3, 'by pass', np.log2([1.057, 1, 1.034])), (2, 'three with, three without a highlight group', np.array([np.log2(1.03), 0]))):
        base = np.arange(N) % 3 if n == 3 else ((np.arange(N) - 1) // 3) % 2     # plane 1 is pass 1's first plane
        s = np.ptp(by(v, i, base, n))
        null = [np.ptp(by(v, i, rng.permutation(base), n)) for _ in range(400)]
        print('  %s: means %s stops, spread %.4f (%.2f %%); null 95 %% under %.4f; planted: spread %.4f' % (
            t, np.round(by(v, i, base, n), 4).tolist(), s, 100 * (2 ** s - 1), np.percentile(null, 95), np.ptp(by(v + plant[base[i]], i, base, n))))

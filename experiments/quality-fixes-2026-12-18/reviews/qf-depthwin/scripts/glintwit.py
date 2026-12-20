"""qf-review-depthwin: small glints against the in-focus witness (line 2b; the builder's dimmed-glint finding).

    python -I glintwit.py <today> <arm> <plane master> <depth.tif> <plane index> [tolerance]

Components of today's largest channel over 1 (8-connected, 2 px or more) whose median depth (the render's depth
map, cells of 16 master px) lies within `tolerance` (default 2) planes of the witness plane. Per component: peak
luma in today, the arm, and the plane registered (phase correlation of log green over 512 px about it; the plane's
peak over the component grown by 2 px, to forgive sub-pixel registration). Split by whether today's component holds
a negative channel. Reports, per class, the median of arm / today and plane / today, and the share of components
where the arm is nearer the plane than today is (|log arm/plane| < |log today/plane|).
How it fools: a single plane is noisier and unrestored, and a glint sharp in a neighbouring plane reads dimmer in
this one; registration fails on featureless regions (peak under 0.1: dropped and counted).
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-depthwin/scripts')
from witness import shift  # noqa: E402

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
CELL = 16


def main():
    pt, pa, pp, pd, k = sys.argv[1:6]
    k = float(k)
    tol = float(sys.argv[6]) if len(sys.argv) > 6 else 2.0
    mt = tifffile.memmap(pt, mode='r')
    ma = tifffile.memmap(pa, mode='r')
    mp = tifffile.memmap(pp, mode='r')
    depth = tifffile.imread(pd).astype(np.float32)
    if depth.ndim == 3:
        depth = depth[0] if depth.shape[0] <= 4 else depth[..., 0]
    H, W = mt.shape[:2]
    mx = np.empty((H, W), np.float32)
    mn = np.empty((H, W), np.float32)
    for y0 in range(0, H, 512):
        a = np.asarray(mt[y0:y0 + 512, :, :3], dtype=np.float32)
        mx[y0:y0 + 512] = a.max(-1)
        mn[y0:y0 + 512] = a.min(-1)
    lab, n = ndi.label(mx > 1.0, structure=np.ones((3, 3)))
    objs = ndi.find_objects(lab)
    rows = []
    dropped = 0
    cache = {}
    for i, s in enumerate(objs):
        comp = lab[s] == i + 1
        if comp.sum() < 2:
            continue
        cy, cx = (s[0].start + s[0].stop) // 2, (s[1].start + s[1].stop) // 2
        dy, dx = min(cy // CELL, depth.shape[0] - 1), min(cx // CELL, depth.shape[1] - 1)
        d = depth[max(dy - 1, 0):dy + 2, max(dx - 1, 0):dx + 2]
        d = d[d > 0]
        if d.size == 0 or abs(float(np.median(d)) - k) > tol:
            continue
        key = (cy // 256, cx // 256)
        if key not in cache:
            cache[key] = shift(mt, mp, cx, cy)
        sh = cache[key]
        if sh[2] < 0.1:
            dropped += 1
            continue
        sx, sy = int(sh[0]), int(sh[1])
        y0, y1, x0, x1 = s[0].start - 2, s[0].stop + 2, s[1].start - 2, s[1].stop + 2
        if y0 + sy < 0 or x0 + sx < 0 or y1 + sy > H or x1 + sx > W or y0 < 0 or x0 < 0 or y1 > H or x1 > W:
            continue
        lt = np.asarray(mt[s], dtype=np.float32)[..., :3] @ LUMA
        la = np.asarray(ma[s], dtype=np.float32)[..., :3] @ LUMA
        lp = np.asarray(mp[y0 + sy:y1 + sy, x0 + sx:x1 + sx], dtype=np.float32)[..., :3] @ LUMA
        grown = ndi.binary_dilation(np.pad(comp, 2), iterations=2)
        neg = bool((mn[s][comp] < 0).any())
        rows.append((float(lt[comp].max()), float(la[comp].max()), float(lp[grown].max()), neg, int(comp.sum()),
                     s[1].start, s[0].start))
    print('%s / %s / plane %s (index %g, tolerance %g): components %d; dropped for registration %d' % (
        pt, pa, pp, k, tol, len(rows), dropped))
    for name, sel in (('negative channel', True), ('no negative channel', False)):
        r = [x for x in rows if x[3] == sel]
        if not r:
            print('  %s: none' % name)
            continue
        t = np.array([x[0] for x in r])
        a = np.array([x[1] for x in r])
        p = np.array([x[2] for x in r])
        nearer = np.abs(np.log(a / p)) < np.abs(np.log(t / p))
        print('  %s: n %d; arm / today median %.3f (under 0.8: %d); plane / today median %.3f; arm nearer the plane '
              'than today %.2f' % (name, len(r), np.median(a / t), int((a / t < 0.8).sum()), np.median(p / t),
                                   nearer.mean()))
        for x in sorted(r, key=lambda x: x[1] / x[0])[:6]:
            print('    %d px at (%d, %d): today %.3f arm %.3f plane %.3f' % (x[4], x[5], x[6], x[0], x[1], x[2]))


if __name__ == '__main__':
    main()

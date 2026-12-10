"""Veil lane: the mean picture of a compact glint and its surround (is the skirt round?).

  python glint_stack.py <fullres dir> <out prefix> <plane>... [--m2 2.4] [--half 32]

A lens halo is the same round figure about every glint. The surface's own light (a pit's wall
mirroring the lamp's surround) has a direction: fixed by where the lamp is, so the same lopsided
figure about every glint. For the compact glints of the named planes (glints.py's detections;
second moment under --m2, neighbours within 40 px under --iso times its energy) the green HDR patch of +-HALF px is cut,
the median of its 80-112 px ring (from glints.py) removed, and divided by the glint's core energy.
The patches are stacked by median and by mean. Printed, per ring: the stack's mean (share of core
energy per px), and the amplitude and direction of its first and second angular harmonics as a
fraction of the ring mean. Control: the same after each patch is turned by a random multiple of 90
degrees (a fixed direction must vanish; a round halo must not change).
Writes <prefix>-stack.png (median stack, square-root tone, 6x nearest-neighbour) and <prefix>-stack.npy.
"""
import argparse
import pathlib

import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('dir')
ap.add_argument('prefix')
ap.add_argument('planes', type=int, nargs='+')
ap.add_argument('--m2', type=float, default=2.4)
ap.add_argument('--half', type=int, default=32)
ap.add_argument('--colour', type=int, default=1)
ap.add_argument('--source', default='hdr', choices=['hdr', 'base', 'tier'], help='base and tier: that exposure alone, reference = the median of the patch beyond 28 px; base sites over 9000 DN are left out of the stack')
ap.add_argument('--iso', type=float, default=0.5, help='neighbours within 40 px carry at most this multiple of the core energy')
a = ap.parse_args()
d = pathlib.Path(a.dir)
R = a.half
patches = []
for p in a.planes:
    z = np.load(d / ('g%03d.npz' % p))
    hdr = np.load(d / ('f%03d-%s.npy' % (p, a.source)), mmap_mode='r')[a.colour]
    scale = 1.0
    if a.source == 'tier':
        import json
        scale = json.load(open(d / ('f%03d.json' % p)))['tiers'][0]['scale_to_base']
    H, W = hdr.shape
    e = z['e'][:, 1]
    sel = (z['m2'] < a.m2) & (e > 0) & (z['n40'] < a.iso * e) & (z['y'] > R + 2) & (z['y'] < H - R - 2) & (z['x'] > R + 2) & (z['x'] < W - R - 2)
    ref = z['meds'][:, a.colour, -1]
    for i in np.nonzero(sel)[0]:
        y, x = int(z['y'][i]), int(z['x'][i])
        patch = np.asarray(hdr[y - R:y + R + 1, x - R:x + R + 1], dtype=np.float64)
        if a.source != 'hdr':
            patch = patch * scale
            far = np.hypot(*np.mgrid[-R:R + 1, -R:R + 1]) > 28
            if a.source == 'base':
                patch = np.where(patch > 9000, np.nan, patch)
            patches.append((patch - np.nanmedian(patch[far])) / z['e'][i, a.colour])
            continue
        patches.append((patch - ref[i]) / z['e'][i, a.colour])
    print('plane', p, 'glints used', int(sel.sum()))
patches = np.array(patches)
print('patches', patches.shape)
rng = np.random.default_rng(5)
turned = np.array([np.rot90(pt, k) for pt, k in zip(patches, rng.integers(0, 4, len(patches)))])
yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
rr = np.hypot(yy, xx)
th = np.arctan2(yy, xx)
for name, stack_src in (('as shot', patches), ('turned (control)', turned)):
    med = np.nanmedian(stack_src, 0)
    mean = np.nanmean(stack_src, 0)
    print(name)
    for r0, r1 in ((3.5, 5), (5, 7), (7, 10), (10, 14), (14, 20), (20, 28)):
        ring = (rr >= r0) & (rr < r1)
        for nm, st in (('median', med), ('mean', mean)):
            v = np.nan_to_num(st[ring])
            m0 = v.mean()
            c1 = (v * np.exp(-1j * th[ring])).mean() * 2
            c2 = (v * np.exp(-2j * th[ring])).mean() * 2
            print('  %-6s ring %4.1f-%4.1f px: mean %.3e per px (share %.4f); first harmonic %.2f of the mean toward %4.0f deg; second %.2f at %4.0f deg'
                  % (nm, r0, r1, m0, m0 * ring.sum(), abs(c1) / abs(m0), np.degrees(np.angle(c1)), abs(c2) / abs(m0), np.degrees(np.angle(c2)) / 2))
    if name == 'as shot':
        med = np.nan_to_num(med)
        np.save(a.prefix + '-stack.npy', np.stack([med, mean]).astype(np.float32))
        v = np.clip(med / np.percentile(med, 99.9), 0, 1) ** 0.5
        img = (np.kron(v, np.ones((6, 6))) * 255).astype(np.uint8)
        Image.fromarray(img).save(a.prefix + '-stack.png')
        # the skirt alone: core masked, linear, white = the 5-7 px ring's level x 3
        lv = med[(rr >= 5) & (rr < 7)].mean() * 3
        v2 = np.clip(med / lv, 0, 1)
        Image.fromarray((np.kron(v2, np.ones((6, 6))) * 255).astype(np.uint8)).save(a.prefix + '-stack-skirt.png')

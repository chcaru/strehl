"""qf-veilbuild: the seam signature found at (536, 6242) on the close-up: a thin dark line along a bright edge, at a
mixed step, that today does not have.

    python -I seam_detect.py <today master> <arm master> <plan dump prefix> [box x0,y0,x1,y1 ...]

The detector, all four together, per master pixel. g is the unit gradient of today's log luma (Gaussian sigma 4),
pointing from dark to bright; p- = p - 12 g, p+ = p + 12 g; values bilinear.
1. Undershoot: the arm at p is at most 0.85 of the arm at p-. The arm dips below its own dark side.
2. New: today at p is at least today at p- (today's ramp rises there, with no dip).
3. Along a bright edge: today at p+ is at least 1.5 x today at p-.
4. At a depth step the plan acted on: the plan's step zone (ds over 25 x 25 cells spans 12 frames or more, as the
   plan's own zone) and some cell within 2 cells acted. The close-up's case (536, 6242) is a clean diagonal step in
   the cells (the near/far label crosses once), so "mixed" here means the light, not the depth: a dark ground beside
   a bright near surface.
Pixels darker than today's 20th luma percentile are not read (as audit.py).
Components: 8-connected, 30 px or more, and elongated (the larger second moment over the smaller at least 4).
Prints each component (size, place, mean d) and the count and total area; with boxes, the count inside each box.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
pt, pa, pre = sys.argv[1:4]
boxes = [tuple(int(v) for v in b.split(',')) for b in sys.argv[4:]]
info = dict(line.split(' ', 1) for line in open(pre + '-grid.txt').read().splitlines() if ' ' in line)
gw, gh = int(info['width']), int(info['height'])
grid = lambda n: np.fromfile('%s-%s.f32' % (pre, n), dtype='<f4').reshape(gh, gw)
ds, act = grid('ds'), grid('act')
mt, ma = tifffile.memmap(pt, mode='r'), tifffile.memmap(pa, mode='r')
H, W = mt.shape[:2]
s = W // gw

# 4. mixed step, on cells
dsf = np.where(np.isfinite(ds), ds, np.nan)
lo = -ndi.maximum_filter(np.where(np.isfinite(dsf), -dsf, -np.inf), size=25)
hi = ndi.maximum_filter(np.where(np.isfinite(dsf), dsf, -np.inf), size=25)
near_act = ndi.maximum_filter((act > 0).astype(np.uint8), size=5) > 0
mixed_c = (hi - lo >= 12) & near_act & np.isfinite(dsf)

floor = None
hits = np.zeros((H, W), bool)
PAD = 32
for y0 in range(0, H, 512):
    y1 = min(y0 + 512, H)
    a0, a1 = max(0, y0 - PAD), min(H, y1 + PAD)
    t = np.asarray(mt[a0:a1, :, :3], np.float32) @ LUMA
    a = np.asarray(ma[a0:a1, :, :3], np.float32) @ LUMA
    if floor is None:
        floor = max(float(np.percentile(np.asarray(mt[::16, ::16, :3], np.float32) @ LUMA, 20)), 1e-5)
    lt = np.log(np.maximum(t, floor))
    gy = ndi.gaussian_filter(lt, 4, order=(1, 0))
    gx = ndi.gaussian_filter(lt, 4, order=(0, 1))
    gn = np.maximum(np.hypot(gx, gy), 1e-12)
    yy, xx = np.mgrid[0:a1 - a0, 0:W].astype(np.float32)
    ny, nx = (gy / gn).astype(np.float32), (gx / gn).astype(np.float32)
    at = lambda img, sgn: ndi.map_coordinates(img, [yy + sgn * 12 * ny, xx + sgn * 12 * nx], order=1, mode='nearest')
    a_lo, t_lo, t_hi = at(a, -1), at(t, -1), at(t, 1)
    ok = (t > floor) & (t_lo > floor)
    dip = (a <= 0.85 * a_lo) & ok
    new = t >= t_lo
    edge = t_hi >= 1.5 * t_lo
    del yy, xx
    m = np.repeat(np.repeat(mixed_c[a0 // s:(a1 + s - 1) // s], s, 0), s, 1)[a0 % s:a0 % s + (a1 - a0), :W]
    hits[y0:y1] = (dip & new & edge & m)[y0 - a0:y1 - a0]
labl, n = ndi.label(hits, structure=np.ones((3, 3)))
objs = ndi.find_objects(labl)
found = []
for i, sl in enumerate(objs):
    mm = labl[sl] == i + 1
    k = int(mm.sum())
    if k < 30:
        continue
    yy, xx = np.nonzero(mm)
    ev = np.linalg.eigvalsh(np.cov(np.vstack([xx, yy]).astype(np.float64)) + 1e-9 * np.eye(2))
    if ev[1] < 4.0 * max(ev[0], 1e-9):
        continue
    found.append((k, sl[1].start, sl[0].start, sl[1].stop, sl[0].stop))
found.sort(reverse=True)
print('seam signature: %d components, %d px' % (len(found), sum(f[0] for f in found)))
for k, x0, y0, x1, y1 in found[:30]:
    print('  %5d px at x %d..%d, y %d..%d' % (k, x0, x1, y0, y1))
for b in boxes:
    inb = [f for f in found if f[1] < b[2] and f[3] > b[0] and f[2] < b[3] and f[4] > b[1]]
    print('box x %d..%d y %d..%d: %d components, %d px' % (b[0], b[2], b[1], b[3], len(inb), sum(f[0] for f in inb)))

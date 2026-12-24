"""New light on black, sorted by the captured planes: a thing that is there, or light that is not.

    python -B groundreal.py <name> <default avif> <rule avif> <scan folder> <whole.py's npz> <rule master> <default master>        about 8 GB: under locked.py

Shapes as in ground.py (black in the default's export, lit in the rule's, 8 neighbours, no gap closed, 12 px or more, over 12 px from lit parts of the default, over 0.02
nits at most). For each, on the masters' green at half size, in the shape's box and 6 px round it:
  like the raws   correlation of the rule master's fine detail (1 to 8 picture px) with the sharp plane's
  light           the rule's mean light over the shape less the raws' sharp plane there, in DN, and the default's
Three groups: detail that the raws have (correlation over 0.6); else light within 25 % or 15 DN of the raws (smooth light that is there, which the ground key
lets through); else false. What can fool it: a shape under 30 half px has too few px for a correlation (counted apart).
"""
import pathlib
import sys

import cv2
import imagecodecs
import numpy as np
import tifffile

m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
p = np.power(np.arange(1024) / 1023, 1 / m2)
LUT = (10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)
LUM = np.array([.2627, .678, .0593], np.float32)
name, f0, f1, scan, npz, on, off = sys.argv[1:]
G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)  # noqa: E731
band = lambda a: G(a, .7) - G(a, 4)  # noqa: E731


def read(f):
    a = imagecodecs.avif_decode(pathlib.Path(f).read_bytes())
    return sum(LUT[a[..., c]] * LUM[c] for c in range(3)), (a == 0).all(-1)


A = np.load(npz)['A']
R = np.array(np.load(pathlib.Path(scan) / 'refc.npy', mmap_mode='r')[1], np.float32)
L1, L0 = (np.asarray(tifffile.memmap(f, mode='r')[..., :3]).reshape(3168, 2, 4752, 2, 3).mean((1, 3), dtype=np.float32) @ A for f in (on, off))
bR, b1 = band(R), band(L1)
y1, z1 = read(f1)
z0 = read(f0)[1]
n, lab, st, _ = cv2.connectedComponentsWithStats((~z0).astype(np.uint8), connectivity=8)
big = st[:, 4] >= 2000
big[0] = 0
far = cv2.distanceTransform((~big[lab]).astype(np.uint8), cv2.DIST_L2, 5)
n, lab, st, ce = cv2.connectedComponentsWithStats((z0 & ~z1).astype(np.uint8), connectivity=8)
rows = []
for i in np.flatnonzero(st[:, 4] >= 12):
    if not i:
        continue
    x, y, w, h, a = st[i]
    s = np.s_[y:y + h, x:x + w]
    q = lab[s] == i
    if far[s][q].max() <= 12 or y1[s][q].max() <= .02:
        continue
    H = np.s_[max(y // 2 - 3, 0):(y + h) // 2 + 4, max(x // 2 - 3, 0):(x + w) // 2 + 4]
    m = np.zeros((h + 2, w + 2), np.uint8)
    yy, xx = np.nonzero(q)
    k = np.zeros(R[H].shape, bool)
    k[(yy + y) // 2 - H[0].start, (xx + x) // 2 - H[1].start] = 1
    k2 = cv2.dilate(k.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    c = np.corrcoef(bR[H][k2], b1[H][k2])[0, 1] if k2.sum() >= 30 and b1[H][k2].std() > 0 else np.nan
    r, l1, l0 = (15872 * float(v[H][k].mean()) for v in (R, L1, L0))
    kind = 'small' if np.isnan(c) else 'detail' if c > .6 else 'smooth' if abs(l1 - r) < max(.25 * r, 15) else 'FALSE'
    rows.append((kind, int(a), int(ce[i][0]), int(ce[i][1]), float(y1[s][q].max()), c, r, l0, l1))
print('%s: %d new shapes on black over 0.02 nits, over 12 px from lit parts' % (name, len(rows)))
for g in ('detail', 'smooth', 'FALSE', 'small'):
    o = sorted((v for v in rows if v[0] == g), key=lambda v: -v[1])
    print('   %-7s %4d shapes, %6d px; largest: %s' % (g, len(o), sum(v[1] for v in o), '; '.join('%d,%d (%d px, most %.2f nits, like the raws %.2f, raws %.0f default %.0f rule %.0f DN)' % (v[2], v[3], v[1], *v[4:]) for v in o[:9])))

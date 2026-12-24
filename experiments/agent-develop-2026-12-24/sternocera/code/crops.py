"""The hard places, bar and versions side by side: same crop, same size, no transform. python crops.py OUTDIR"""
import sys, cv2, numpy as np
from see import load
F = ['bar-b1.tiff', 'a1.tiff', 'b1.tiff', 'c1.tiff']; N = ['bar', 'A tone only', 'B showpiece', 'C full light']
P = [('1-limb-against-ground', 1950, 760, 400, 1), ('2-brightest-flash', 2000, 5350, 400, 1), ('3-darkest-skin', 2700, 1900, 400, 1), ('4-leg-and-body', 5400, 3250, 400, 1),
     ('5-wing-surface', 1800, 7600, 400, 1), ('6-four-times-pit-rim', 2380, 2930, 100, 4), ('7-master-patches-crescents', 2500, 2900, 400, 1)]
for n, x, y, s, z in P:
    r = []
    for f, t in zip(F, N):
        a = load(f)[y - s // 2:y + s // 2, x - s // 2:x + s // 2]; a = np.ascontiguousarray((a.astype(np.uint32) * 255 + 32767) // 65535).astype(np.uint8)[..., ::-1]
        a = a.repeat(z, 0).repeat(z, 1); a = np.pad(a, ((22, 0), (0, 6), (0, 0)), constant_values=60); cv2.putText(a, t, (4, 15), 0, .45, (255, 255, 255), 1); r.append(a)
    cv2.imwrite(sys.argv[1] + '/%s-x%d-y%d.jpg' % (n, x, y), np.hstack(r), [1, 95])

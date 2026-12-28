import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# cover on the two real faults of the beetle's newer picture, and on a real crumb-like speck beside hairs; what changed is counted here, not by the call
import cv2, numpy as np, tifffile, json, os
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-outline/scripts'); from bench import cover
G = 'G:/strehl-work/'; O = G + 'tb-review-outline/'; F = G + 'tb-finish2/out/remade/beetle.tif'; os.makedirs(O + 'out', exist_ok=True)
pink = np.zeros((9504, 6336), np.uint8); cv2.ellipse(pink, (5272, 3960), (26, 30), 0, 0, 360, 1, -1)
c = cover(F, [(2590, 4091, 13), pink], out=O + 'out/cov.tif', why='a real fault'); print(c); json.dump(c.covers, open('cov.json', 'w'))
a, b = tifffile.TiffFile(F).asarray(out='memmap'), tifffile.TiffFile(O + 'out/cov.tif').asarray(out='memmap'); s = t = 0
for y in range(0, 9504, 528): d = np.any(np.asarray(a[y:y+528]) != np.asarray(b[y:y+528]), 2); t += int(d.sum()); s += int((d & (c.mask[y:y+528] == 0)).sum())
print('my count: px changed', t, 'outside the mask', s, 'mask', int(c.mask.sum()))
P = [G + 'finals-2026-12-26/sternocera-b-deep.tiff', F, O + 'out/cov.tif', G + 'tb-finish2/final/sternocera-b-deep-newer-merge.tif']; A = [tifffile.TiffFile(p).asarray(out='memmap') for p in P]
V = np.vstack([np.hstack([(np.asarray(q[y-60:y+60, x-60:x+60]) >> 8).astype(np.uint8).repeat(3, 0).repeat(3, 1) for q in A]) for x, y in ((2590, 4091), (5272, 3960))]); cv2.imwrite('cov.png', V[..., ::-1])

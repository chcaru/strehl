import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# mend.py: would the two missing checks work without crying wolf? 1 the light of each SOURCE, chosen merge against another; 2 what the chosen outline shows and another merge's does not
import json, numpy as np, cv2, tifffile
cv2.setNumThreads(4)
K = json.load(open(r'C:\strehl-scratch\impl\wt\tb-review-finish\finishes\green-scarab-a2\chosen\things.json'))['things']['crumbs']; Z = np.load(r'C:\strehl-scratch\impl\wt\tb-review-finish\finishes\green-scarab-a2\chosen\round-the-fills.npz')
P = dict(chosen='G:/strehl-work/qf-pitcard/whole/scarab-unset', newer='G:/strehl-work/qf-pitcard/whole/scarab-cure3', plant2='G:/strehl-work/tb-review-finish/plant-2'); M = {k: tifffile.memmap(v + '/master.tiff', mode='r') for k, v in P.items()}
box = lambda m, x0, y0, w, h: np.rot90(np.asarray(m[x0:x0 + w, 9503 - (y0 + h) + 1:9503 - y0 + 1]), 1).mean(-1)
q = lambda m: cv2.GaussianBlur(np.log2(np.maximum(m.astype(np.float32) * 14848, 0) + 4), (0, 0), 1)
for t in K:
    h, w = Z[t['name']].shape; w -= 68; h -= 68; x = t['corner'][0] + 34 + t['source'][0]; y = t['corner'][1] + 34 + t['source'][1]; a = q(box(M['chosen'], x, y, w, h)); s = t['name']
    for k in ('newer', 'plant2'): b = q(box(M[k], x, y, w, h)); s += '  %s: like %.3f, most off %.2f stops' % (k, float(np.corrcoef(a.ravel(), b.ravel())[0, 1]), float(np.abs(a - b).max()))
    print(s)
c = tifffile.imread('G:/strehl-work/finals-2026-12-26/green-scarab-a2.tif').max(-1)
for k, f in (('newer', 'out/wave/again.tif'), ('plant2', 'out/p2/again.tif')):
    d = tifffile.imread(f).max(-1); dark = cv2.dilate((d > 0).astype(np.uint8), np.ones((5, 5), np.uint8)) == 0; m = ((c > 8 * 257) & dark).astype(np.uint8); n, l, st, mid = cv2.connectedComponentsWithStats(m); L = sorted(((int(st[i, 4]), int(mid[i][0]) - 44, int(mid[i][1]) + 181) for i in range(1, n) if st[i, 4] >= 60), reverse=True); print(k, 'pieces lit in the chosen picture and black here, 60 px or more:', len(L), L[:8]); del d

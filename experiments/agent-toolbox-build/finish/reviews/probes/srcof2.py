import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# srcof2.py: the sources of crumbs 2 and 8 in the two readers' JPGs, by another measure: smallest spread of the ratio of fine grain, all px offsets
import numpy as np, cv2
K = 'G:/strehl-work/tb-finish/keep/line-e/'
for n, f in (('chosen', 'G:/strehl-work/finals-2026-12-26/green-scarab-a2.jpg'), ('one', K + 'new-merge.jpg'), ('two', K + 'green-scarab-a2-new-merge.jpg')):
    a = cv2.imread(f); print(n, a.shape)
    for c, (x, y) in (('crumb 2', (4595, 977)), ('crumb 8', (1182, 6040))):
        X, Y = x + 44, y - 181; P, r = 150, 12; v = np.log2(a[Y-P:Y+P, X-P:X+P].astype(np.float32) + 3); h = v - cv2.GaussianBlur(v, (0, 0), 3)
        t = cv2.matchTemplate(h, h[P-r:P+r, P-r:P+r], cv2.TM_CCOEFF_NORMED); t[P-r-6:P-r+7, P-r-6:P-r+7] = -1
        best = []
        for _ in range(2):
            i = np.unravel_index(t.argmax(), t.shape); best.append((round(float(t[i]), 2), int(i[1]) - P + r, int(i[0]) - P + r)); t[max(i[0]-3,0):i[0]+4, max(i[1]-3,0):i[1]+4] = -1
        print('  ', c, best)
    del a

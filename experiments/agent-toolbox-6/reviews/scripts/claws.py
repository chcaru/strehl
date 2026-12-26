import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, cv2
K = r'G:\strehl-work\tb-wild2\kit\\'
a = np.load(K + 'scarab-full.npy', mmap_mode='r'); print(a.shape)
d = np.load(K + 'scarab-q-depth.npy'); s = np.load(K + 'scarab-q-sure.npy'); m = np.load(K + 'scarab-q-mask.npy')
# lowest part of the animal: the hind claws
ys, xs = np.where(m > 0); y1 = ys.max(); print('lowest row', y1, 'cols', xs[ys == y1].min(), xs[ys == y1].max())
v = np.asarray(a[4 * (y1 - 120):4 * (y1 + 12), 2700:4000]).max(2) / 65535
print('window', v.shape)
for th in (.005, .01, .022, .03, .05):
    for close in (0, 5):
        b = (v > th).astype(np.uint8)
        if close: b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (5, 5)))
        n, lab, st, _ = cv2.connectedComponentsWithStats(b, connectivity=8)
        o = np.argsort(st[1:, 4])[::-1][:3] + 1
        print('threshold', th, 'close', close, [(int(st[i, 0]), int(st[i, 0] + st[i, 2]), int(st[i, 4])) for i in o])
cv2.imwrite(r'G:\strehl-work\tb-review-wild2\frames\claws.png', (np.asarray(a[4 * (y1 - 60):4 * (y1 + 12), 2900:3700, ::-1]) >> 8).astype(np.uint8))
c0 = 3300 // 4
for c in range(c0 - 100, c0 + 101, 10):
    col = m[y1 - 60:y1 + 1, c] > 0
    if col.any():
        dd = d[y1 - 60:y1 + 1, c][col]; ss = s[y1 - 60:y1 + 1, c][col]
        print(c * 4, 'rows', int(col.sum()), 'depth med %.1f' % np.median(dd), 'sure %.2f' % np.median(ss))

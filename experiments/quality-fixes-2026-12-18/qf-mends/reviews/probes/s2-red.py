"""The three glints that lost red only (and two of the lane's discs beside them, for scale): no finish at all. Root of the light in the camera's colours, each colour over its ring, and
the bare level of red at the px: the merge, the mend, each plane near the mend's shot. If the shots held a red point that the mend lacks, it shows here."""
from base import *
yy, xx = np.mgrid[-6:7, -6:7]; rr = np.hypot(yy, xx); K = ((rr < 1.3) / (rr < 1.3).sum() - ((rr > 2.8) & (rr < 5.6)) / ((rr > 2.8) & (rr < 5.6)).sum()).astype(np.float32)
Q = {'one': [(4123, 4511), (4294, 4882)], 'three': [(3931, 2677), (3100, 1875)]}; who, mends = parts()
for n, some in Q.items():
    w = win(n); x0, y0 = w.where(0, 0); q = np.load(A / f'out/mends-{n}-chosen.npz'); light = q['light']; b = np.load(A / f'out/base-{n}.npy', mmap_mode='r')
    for x, y in some:
        s = np.s_[y - y0 - 9:y - y0 + 10, x - x0 - 9:x - x0 + 10]; c = who[y - Y - 6:y - Y + 7, x - 6:x + 7]; k0 = mends[int(np.bincount(c[c >= 0]).argmax())]['shot']
        def f(a): r = np.sqrt(np.maximum(np.array(a, np.float32), 0)); return cv2.filter2D(r, cv2.CV_32F, K)[8:11, 8:11].max((0, 1)).round(1).tolist(), 'red at the px', round(float(r[9, 9, 0]), 1), 'red of the ring', round(float(np.median(r[..., 0][np.hypot(*np.mgrid[-9:10, -9:10]) > 3.5])), 1)
        print((x, y), 'merge', *f(b[s]), '| mend', *f(light[s]))
        for k in range(k0 - 4, k0 + 7): print('   plane', k, *f(w.planes[k][s]), '<- shot' if k == k0 else '')

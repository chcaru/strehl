"""The row of faint green specks inside the carried part at 3413,2201: each speck's own top (green and blue over the ring, best within 2 px), newer, second, shot."""
from base import *
yy, xx = np.mgrid[-6:7, -6:7]; rr = np.hypot(yy, xx); K = ((rr < 1.3) / (rr < 1.3).sum() - ((rr > 2.8) & (rr < 5.6)) / ((rr > 2.8) & (rr < 5.6)).sum()).astype(np.float32)
s = np.s_[2195 - Y:2245 - Y, 3395:3475]; f = [cv2.filter2D(np.float32(pic(n)[s]) / 257, cv2.CV_32F, K) for n in ('newer', 'candidate', 'shots-whole')]; new = parts_two(True)[2][s]
for c, name in ((1, 'green'), (2, 'blue'), (0, 'red')):
    near = [cv2.dilate(q[..., c], np.ones((5, 5))) for q in f]; tops = np.argwhere((f[2][..., c] > 6) & (f[2][..., c] == cv2.dilate(f[2][..., c], np.ones((5, 5)))) & (new > 0)); tn = np.argwhere((f[0][..., c] > 6) & (f[0][..., c] == cv2.dilate(f[0][..., c], np.ones((5, 5)))) & (new > 0))
    print(name, 'tops of the shot [newer second shot]:', [((int(x) + 3395, int(y) + 2195), [int(round(float(q[y, x]))) for q in near]) for y, x in tops]); print('   tops of the newer that fell by over a fifth:', [((int(x) + 3395, int(y) + 2195), [int(round(float(q[y, x]))) for q in near]) for y, x in tn if near[1][y, x] < .8 * near[0][y, x]])

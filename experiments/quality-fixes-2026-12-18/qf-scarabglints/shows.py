"""At which size does the change show? python -B shows.py <work folder of finished.py>      the picture made smaller by the mean of n x n px, and how much of the animal then parts by 4 or 8 of 255"""
from base import *
Z = pathlib.Path(sys.argv[1]); A, B = (np.load(Z / f'{k}.npy', mmap_mode='r') for k in ('old', 'new')); H, W = A.shape[:2]; m = np.load(Z / 'mask-in-file.npy', mmap_mode='r')
s = np.zeros(6); 
for y in range(0, H, 500):
    q = m[y:y + 500] >= 128; a, b = A[y:y + 500][q].astype(float) / 257, B[y:y + 500][q].astype(float) / 257; s += [*(b - a).sum(0), len(a), np.abs(a.max(1) - b.max(1)).sum(), ((b.max(1) - a.max(1)) < -8).sum()]
print(f'under the mask: red, green, blue on the whole {s[0] / s[3]:+.1f} {s[1] / s[3]:+.1f} {s[2] / s[3]:+.1f} of 255; darker by over 8: {s[5] / s[3]:.0%}')
for n in (1, 2, 3, 4, 6, 8):
    h, w = H // n * n, W // n * n; tot = c4 = c8 = 0
    for y in range(0, h, 480):
        k = min(480, h - y) // n * n; f = lambda p: cv2.resize(np.asarray(p[y:y + k, :w], np.float32) / 257, (w // n, k // n), interpolation=cv2.INTER_AREA); a, b = f(A), f(B); on = a.max(2) > 8; d = np.abs(a - b).max(2)[on]; tot += on.sum(); c4 += (d > 4).sum(); c8 += (d > 8).sum()
    print(f'1 : {n} ({w // n} x {h // n} px): over 4 of 255 {c4 / tot:.2%} of the animal, over 8 {c8 / tot:.2%}')

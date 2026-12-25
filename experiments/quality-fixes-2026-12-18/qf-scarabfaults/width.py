"""width.py x,y,plane [...]: how wide a glint is in the folds and in its own sharp plane: pixels brighter than a third of the glint's
own top (99th percentile of green in 32 px). Fooled if two glints share the 32 px, or if a fold dims the top."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crop, shots
A = 'unset haze fine fine_low haze_pool8 haze_nolift'.split(); F = {a: np.load(crop.O + 'fold-%s.npy' % a, mmap_mode='r') for a in A}
print('place'.ljust(12), 'plane', *A)
for p in sys.argv[1:]:
    x, y, k = map(int, p.split(',')); i, j = y - 3916 - 16, x - 3584 - 16; n = lambda q: int((q > np.percentile(q, 99) / 3).sum())
    print(p.ljust(12), n(np.asarray(shots.window().planes[k][i:i + 32, j:j + 32, 1], np.float32)), *[n(F[a][i:i + 32, j:j + 32, 1]) for a in A])
a, b = (np.asarray(F[q][384:1184, 616:1416, 1], np.float32) for q in ('haze', 'fine')); r = np.log2(np.maximum(b, 30) / np.maximum(a, 30))
print('fine against haze over the window: over a quarter stop apart %.4f of pixels, darker %.4f, brighter %.4f' % ((abs(r) > .25).mean(), (r < -.25).mean(), (r > .25).mean()))
q = np.abs(r); import cv2; q = cv2.blur(q, (33, 33)); q[300:-300, 300:-300] = q[300:-300, 300:-300]
for _ in range(4): i, j = np.unravel_index(q.argmax(), q.shape); print('  most changed about', 4200 + j, 4300 + i, '%.2f stops' % q[i, j]); q[max(i - 60, 0):i + 60, max(j - 60, 0):j + 60] = 0

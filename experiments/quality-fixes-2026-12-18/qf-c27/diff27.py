"""Where do two masters differ most?  python -B diff27.py <a> <b>     (blocks of 32 px, in the display's terms: sRGB of a fixed gain)"""
import sys, numpy as np, tifffile      # noqa: E401
A, B = (tifffile.memmap(p, mode='r') for p in sys.argv[1:3]); GAIN = float(sys.argv[3]) if len(sys.argv) > 3 else 2      # noqa: E702
def s(a):                              # noqa: E302
    a = np.clip(a * GAIN, 0, 1); return np.where(a <= .0031308, 12.92 * a, 1.055 * a ** (1 / 2.4) - .055)      # noqa: E702
H, W = A.shape[:2]; mean = np.zeros((H // 32, W // 32)); sign = mean.copy(); n = {.5: 0, 1.5: 0, 5.5: 0, 20.5: 0}; total = 0      # noqa: E702
for y in range(0, H // 32 * 32, 32):
    d = (s(np.asarray(B[y:y + 32, :W // 32 * 32])) - s(np.asarray(A[y:y + 32, :W // 32 * 32]))) * 255
    m = np.abs(d).max(2); total += m.size                                        # noqa: E702
    for k in n: n[k] += int((m > k).sum())                                       # noqa: E701
    b = d.reshape(32, W // 32, 32, 3); mean[y // 32] = np.abs(b).max(3).mean((0, 2)); sign[y // 32] = b.mean((0, 2, 3))      # noqa: E702
print('pixels that differ by more than 0.5, 1.5, 5.5, 20.5 of 255: ' + ', '.join('%.2f %%' % (100 * v / total) for v in n.values()))
left = mean.copy()
for k in range(12):
    y, x = np.unravel_index(left.argmax(), left.shape)
    print('block mean |d| %.1f signed %+.1f  master x %d y %d  upright x %d y %d' % (left[y, x], sign[y, x], x * 32 + 16, y * 32 + 16, y * 32 + 16, 9503 - x * 32 - 16))
    left[max(0, y - 10):y + 11, max(0, x - 10):x + 11] = 0
np.save('work/diff.npy', mean)

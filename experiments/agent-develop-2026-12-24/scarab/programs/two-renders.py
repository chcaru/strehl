"""two-renders.py: the two finished renders of the green scarab's stack, side by side where they differ."""
import numpy as np, tifffile, cv2
from scipy import ndimage as nd
a = np.load('G:/strehl-work/tb3-eye-and-hand/bare1/master.npy', mmap_mode='r')
b = tifffile.memmap('C:/strehl-scratch/impl/restack/green-scarab/master.tiff', mode='r')
L = np.array([.2126, .7152, .0722], np.float32)
tot = 0; n = 0; big = []
T = 264
for y in range(0, 6336, T):
    p, q = np.array(a[y:y + T]), np.array(b[y:y + T]); d = np.abs(p - q).max(-1); n += (d > 0).sum(); tot += d.size
    r = np.log2(np.maximum(p @ L, 1e-3) / np.maximum(q @ L, 1e-3))
    for x in range(0, 9504, T): big.append(((np.abs(r[:, x:x + T]) > .5).mean(), y, x, r[:, x:x + T].mean()))
print('pixels that differ: %.2f %%' % (100 * n / tot))
big.sort(reverse=True); print(big[:14])
full = lambda m: (sum(int((np.array(m[y:y + T]).max(-1) > 1).sum()) for y in range(0, 6336, T)), max(float(np.array(m[y:y + T]).max()) for y in range(0, 6336, T)))
print('pixels over sensor white, largest: bare1', full(a), 'green-scarab', full(b))


def show(c, ev):
    c = np.maximum(c * 2 ** ev, 0); m = c.max(-1, keepdims=True) + 1e-9; c = c * (m / (1 + m) * (1 + m / 64)) / m
    c = np.clip(c, 0, 1); return (np.where(c < .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055)[..., ::-1] * 255 + .5).astype(np.uint8)


rows = []
for s, y, x, _ in [big[0], big[3], big[8]]:
    y, x = y + 32, x + 32
    P = [np.array(m[y:y + 200, x:x + 200]) for m in (a, b)]
    row = [cv2.resize(show(c, ev), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST) for c in P for ev in (1.0,)]
    row += [cv2.resize(show(c, -2.0), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST) for c in P]
    rows.append(np.hstack(row)); print('crop', y, x, s)
cv2.imwrite('G:/strehl-work/agent-develop-scarab/look/two-renders.png', np.vstack(rows))

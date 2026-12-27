"""Where do F and N part? By distance from the window's cut edge, and the largest places."""
from rv import *
for name in NAMES:
    w = inner(name); x0, y0 = w.where(0, 0); h, wd = w.shape; W, H = w._size; F = np.load(HIS / f'both2-{name}.npy'); N = np.load(R / f'out/N-{name}.npy'); C = cut(MASTER['cure'], y0, x0, h, wd); mc = np.load(HIS / f'cure2-{name}.npy'); d = np.abs(N - F).max(2); dc = np.abs(C - mc).max(2)
    ix = np.full((h, wd), 9999); jj = np.arange(wd)[None]; ii = np.arange(h)[:, None]
    v = wide(name); ox, oy = v.where(0, 0); print(name, 'inner', (x0, y0, wd, h), 'wide', (ox, oy, *v.shape[::-1]))
    e = np.minimum(np.minimum(jj if x0 else 9999, wd - 1 - jj if x0 + wd < 6336 else 9999), np.minimum(ii if y0 else 9999, h - 1 - ii if y0 + h < 9504 else 9999)) + np.zeros((h, wd))
    for lo, hi in ((0, 32), (32, 64), (64, 128), (128, 256), (256, 512), (512, 9999)):
        q = (e >= lo) & (e < hi)
        if q.any(): print(f'  {lo:3} to {hi:4} px from the cut edge: F against N 99 % {np.quantile(d[q], .99):.6f} 99.9 % {np.quantile(d[q], .999):.5f} most {d[q].max():.3f} | cure fold against cure master 99 % {np.quantile(dc[q], .99):.6f} most {dc[q].max():.4f}')
    z = blur(d, 2); at = []
    for _ in range(8):
        a, b = np.unravel_index(z.argmax(), z.shape); at.append((int(b + x0), int(a + y0), round(float(d[max(a - 5, 0):a + 6, max(b - 5, 0):b + 6].max()), 3), int(e[a, b]))); z[max(a - 40, 0):a + 40, max(b - 40, 0):b + 40] = 0
    print('  largest: x, y, most, px from the cut edge', at)

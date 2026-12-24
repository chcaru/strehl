"""The black jewel beetle's three whole renders -> the camera's green in DN, by my own fit of the engine's fold to the master.    python -B ground1.py      (light, under 3 GB)
Writes gr/<cell>.npy (green DN, master px). Run ground1 to ground5 in order."""
import numpy as np
import tifffile
import own
M = 'G:/strehl-work/qf-pitfloor/masters/be-%s/'
O = own.OUT + 'gr/'
W = own.opened('be/w0')
at = {}
for cell in ('off', 'relative', 'contrast'):          # the three files' heads differ in length
    p = tifffile.memmap(M % cell + 'master.tiff', mode='r')
    at[cell], shape = p.offset, p.shape
    del p


def rows(cell, y, n):
    return np.fromfile(M % cell + 'master.tiff', '<f4', n * shape[1] * 3, offset=at[cell] + 4 * y * shape[1] * 3).reshape(n, shape[1], 3)


g = own.pic(W.fold)
r0, c0 = W.y, W.x
sq = lambda v: v[:1280].reshape(80, 16, 80, 16, -1).mean((1, 3)).reshape(6400, -1)      # noqa: E731
a = sq(rows('off', r0 + 100, 1280)[:, c0 + 100:c0 + 1380].astype(np.float64))
b = sq(g[100:1380, 100:1380].astype(np.float64))[:, 0]
lim = b < 500
k = np.linalg.lstsq(a[lim] / (b[lim, None] + 5), b[lim] / (b[lim] + 5), rcond=None)[0]
e = (a @ k - b)[lim]
print('rect', W.x, W.y, W.w, W.h, 'fold', g.shape, 'fit', k, '| left over by 16 px squares under 500 DN: median light', np.median(b[lim]), 'off by, median median', np.median(np.abs(e)), '99 %', np.percentile(np.abs(e), 99))
for cell in ('off', 'relative', 'contrast'):
    v = np.concatenate([rows(cell, y, min(512, shape[0] - y)) @ k.astype(np.float32) for y in range(0, shape[0], 512)])
    np.save(O + cell + '.npy', v)
    print(cell, v.shape, np.percentile(v[::7, ::7], (1, 5, 25, 50, 75, 95, 99)).round(2))

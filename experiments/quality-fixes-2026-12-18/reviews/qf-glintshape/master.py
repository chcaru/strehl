"""The scarab window cut out of the engine's own whole masters (glint layer, restoration and all; kept by an earlier lane), and how far my layer without the engine stands from it. python master.py"""
import numpy as np, tifffile; from orient import AT
O = 'G:/strehl-work/qf-review-pitfit/out/'; X, Y = AT['scarab']; t = np.load(O + 'scarab-up-today.npy', mmap_mode='r'); h, wd = t.shape[:2]
g = lambda a: np.asarray(a[300:-300:3, 300:-300:3, 1]).ravel().astype(float)
for n in ('ring-floor-hits', 'unset'):
    m = tifffile.memmap(f'G:/strehl-work/qf-c27/masters/green-scarab/{n}/master.tiff', mode='r'); W = m.shape[1]; c = np.rot90(np.asarray(m[X:X + wd, W - Y - h:W - Y]).astype(np.float32), 1).copy(); print(n, m.shape, m.dtype, c.shape)
    for k in ('today', 'lay-today', 'form', 'lay-form'):
        a = np.load(O + 'scarab-' + (k if 'lay' in k else 'up-' + k) + '.npy', mmap_mode='r'); a = np.stack([np.asarray(a[..., i]) for i in (1,)], -1); s = np.median(c[..., 1]) / np.median(a[..., 0]); d = np.abs(np.log((c[300:-300, 300:-300, 1] + 20 * s) / (np.maximum(a[300:-300, 300:-300, 0], 0) * s + 20 * s))); print('   green against %-10s: scale %.3g; |log| 50 90 99 %%: %s' % (k, s, np.quantile(d, (.5, .9, .99)).round(3)))
    np.save(O + f'scarab-master-{n}.npy', c)

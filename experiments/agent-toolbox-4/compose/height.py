"""The same `apart`, with other panes: the finished beetle in seven slices by height, read from the stack's own depth file."""
import compose as c, numpy as np, cv2, tifffile
from states import framed
t = tifffile.TiffFile('G:/strehl-work/agent-develop-cyphogastra/src/ring-floor-hits/result.depth.tif')
d = np.rot90(t.pages[0].asarray()).astype(np.float32); q = np.rot90(t.pages[1].asarray()).astype(np.float32); print(d.shape, d.min(), d.max(), q.min(), q.max())
b = cv2.resize(np.load('G:/strehl-work/agent-develop-cyphogastra/m/floor/alpha.npy', mmap_mode='r'), (d.shape[1], d.shape[0]), interpolation=cv2.INTER_AREA) > 100
w = (b & np.isfinite(d) & (q > np.percentile(q[b], 25))).astype(np.float32); d = np.nan_to_num(d)
d = cv2.medianBlur(np.where(w > 0, d, np.median(d[w > 0])).astype(np.float32), 5)
z = cv2.GaussianBlur(d * w, (0, 0), 2) / np.maximum(cv2.GaussianBlur(w, (0, 0), 2), 1e-4); far = cv2.GaussianBlur(d * w, (0, 0), 14) / np.maximum(cv2.GaussianBlur(w, (0, 0), 14), 1e-4)
z = np.where(cv2.GaussianBlur(w, (0, 0), 2) > .05, z, far)
Z = cv2.resize(framed(cv2.resize(z, (6336, 9504), interpolation=cv2.INTER_LINEAR)), (1839, 2400), interpolation=cv2.INTER_AREA); al = c.s_('alpha'); F = c.s_('7-ground')
np.save('height.npy', Z)
p = np.percentile(Z[al > .5], [1, 99]); print('planes 1..99 %', p)
e = np.linspace(p[0], p[1], 8); e[0], e[-1] = -1e9, 1e9; up = Z[200:, 900:950][al[200:, 900:950] > .5].mean() > np.median(Z[al > .5]); print('body has the higher plane numbers:', up)
P = []
for i in range(7):
    a = np.clip((Z - e[i]) / 1.5 + .5, 0, 1) * np.clip((e[i + 1] - Z) / 1.5 + .5, 0, 1) * al
    P.append(c.Pane('%.0f to %.0f' % (max(e[i], p[0]), min(e[i + 1], p[1])), c.glass(F, a), 'by height', 'planes of focus', i if up else 6 - i))
c.apart('height.jpg', P, gap=58, turn=48, page=(470, 250))

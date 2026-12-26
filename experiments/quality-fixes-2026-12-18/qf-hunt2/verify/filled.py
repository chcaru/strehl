"""h1-2 and h3-2: are the odd pieces the hand's fill? The finishing agent's kept arrays: `up` its master, `clean` after the fill, `fill` where it filled. At each place, 44 px wide: the share
filled, and the likeness of the chosen picture to `clean` and to `up` in the filled px. Control: the same picture 200 px to the right of each place (outside or inside a field, not chosen by eye)."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat
import numpy as np
import cv2
mat.guard(2.4)
D = mat.G / 'agent-develop-sternocera/m/hits'; up, cl = (np.load(D / n, mmap_mode='r') for n in ('up.npy', 'clean.npy')); fill = cv2.imread(str(D / 'fill.png'), 0)
def logl(a, n): l = np.log2(np.maximum(a.astype('f4').mean(-1), 0) + n); return l - cv2.GaussianBlur(l, (0, 0), 6)
def like(a, b, m): a, b = a[m] - a[m].mean(), b[m] - b[m].mean(); return (a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-9)
print('sizes', up.shape, fill.shape)
for n, x, y in (('h1-2', 5663, 5714), ('h1-2', 5664, 5340), ('h1-2', 593, 5198), ('h1-2', 5631, 5695), ('h1-2', 4390, 7919), ('h3-2', 601, 5337), ('h3-2', 560, 5485), ('h3-2', 1095, 4850), ('h3-2', 5727, 4923), ('h3-2', 463, 8116)):
    for what, dx in ((n, 0), ('  beside', 200)):
        b = np.s_[y - 22:y + 22, x + dx - 22:x + dx + 22]; f = fill[b] > 0
        c = mat.final('beetle', x + dx - 22, y - 22, 44, 44) / 65535.
        if f.sum() < 30: print(what, (x + dx, y), 'filled %.0f %%' % (100 * f.mean())); continue
        print(what, (x + dx, y), 'filled %.0f %%; in those px the chosen picture is like the filled one %.2f, like the unfilled master %.2f' % (100 * f.mean(), like(logl(c, .02), logl(cl[b], 5e-4), f), like(logl(c, .02), logl(up[b], 5e-4), f)))

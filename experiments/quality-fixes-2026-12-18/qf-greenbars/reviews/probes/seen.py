"""What would a person see? No fold: each px from its sharpest plane, as read and with the blue of the filled rows written new (led by green and red), one plain display with colour 1.75 times stronger, as the finish has.
How many px change by how much, and two crops at true size and one at 3 times."""
from base import *
import cv2
from scipy.ndimage import gaussian_filter
from cure_core import new, sides
BETA = (.76, .08); best = np.full((HI, WI), -1., np.float32); A = np.zeros((HI, WI, 3), np.float32); B = np.zeros((HI, WI), np.float32); on = np.zeros((HI, WI), bool)
for n in range(len(NUM)):
    p = np.maximum(plane(n), 0); g = p[..., 1]; e = gaussian_filter(np.hypot(np.gradient(g, axis=0), np.gradient(g, axis=1)), 3); m = e > best; best[m] = e[m]; row = sensor(NUM[n], True)[0]; i, s = sides(row, 0); b = new(p, i, s, BETA); A[m] = p[m]; B[m] = b[m]; k = np.broadcast_to((kind(row) == 0)[None], m.shape); on[m] = k[m]
C = A.copy(); C[..., 2] = B; WH = np.asarray(w.whole, np.float32); white = float(np.quantile(A[..., 1], .997)) * 1.6
def show(v):
    v = np.maximum(v @ M, 0) / white; y = v @ np.float32([.21, .72, .07]); v = np.clip(y[..., None] + 1.75 * (v - y[..., None]), 0, 1) if False else np.clip(y[..., None] + 1.75 * (v - y[..., None]), 0, None); v = v / np.maximum(v.max(-1, keepdims=True), 1); return 255 * np.where(v < .0031, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
a, c, h = show(A), show(C), show(WH); d = abs(a - c).max(-1); N = d.size
print('px whose blue comes from a filled row', round(on.mean(), 3)); print('of a million px of the window, changed by over 2, 8, 20, 40 steps of 255:', [int(1e6 * (d > t).mean()) for t in (2, 8, 20, 40)], '; in light px (over 100)', [int(1e6 * (d > t)[a.max(-1) > 100].mean()) for t in (2, 8, 20, 40)])
u = d[d > 8]; b8 = gaussian_filter(a, (1.2, 1.2, 0)) - gaussian_filter(c, (1.2, 1.2, 0)); print('the same seen from farther (1.2 px of blur): over 2, 8, 20', [int(1e6 * (abs(b8).max(-1) > t).mean()) for t in (2, 8, 20)])
dy = 1e3 * np.array([(c @ np.float32([.21, .72, .07]) - a @ np.float32([.21, .72, .07]))[d > 8].mean(), np.median((c - a)[..., 2][d > 8]), np.median((c - a)[..., 1][d > 8])]) / 1e3; print('where it changes by over 8: brightness', dy.round(2), '(mean brightness, middle blue, middle green)')
bar = lambda x: (lambda g, l, r: (g[:, 1:-1] >= 100) & (x[:, 1:-1, 1] > x[:, 1:-1, 0] + 8) & (x[:, 1:-1, 1] > x[:, 1:-1, 2] + 8) & (x[:, :-2, 2] > x[:, :-2, 1]) & (x[:, 2:, 2] > x[:, 2:, 1]))(x[..., 1], 0, 0)
print('green px between two violet ones: as read', int(bar(a).sum()), ', cured', int(bar(c).sum()), ', the window\'s own merge', int(bar(h).sum())); ii = np.pad(bar(a) & ~bar(c), ((0, 0), (1, 1))); dens = gaussian_filter(ii.astype(np.float32), 60); i, j = np.unravel_index(dens[200:-200, 200:-200].argmax(), (HI - 400, WI - 400)); i += 200; j += 200; print('fullest at', X0 + j, Y0 + i)
for nm, half, z in (('one', 200, 1), ('three', 66, 3), ('six', 33, 6)):
    r = [np.repeat(np.repeat(x[i - half:i + half, j - half:j + half], z, 0), z, 1) for x in (h, a, c)]; cv2.imwrite(str(OUT / f'seen-{nm}.png'), np.hstack([np.pad(x, ((0, 0), (0, 8), (0, 0))) for x in r])[..., ::-1].clip(0, 255).astype(np.uint8))

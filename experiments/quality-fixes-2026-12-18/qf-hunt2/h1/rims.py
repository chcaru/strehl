"""Do a glint's three colours lie on one another? Camera colours; dim glints against glints over the sensor's full scale.
    python -B rims.py <subject>
For each lone glint (half-height region of green, 6 to 400 px): red's and blue's centre less green's, in px, over the region grown by 3 px,
the ring's middle taken off. In the merge, in the merge without the layer, and in the sharpest shot there. Control: red moved by 0.5 px."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import sys

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from false import *

mat.guard(1.6)
s = sys.argv[1]
X, Y = mat.corner(s)
inv = np.linalg.inv(np.array(mat.MATRIX[s], 'f4').T).astype('f4')
A = {'merge': np.array(mat.finished(s)), 'no layer': np.array(mat.finished(s, 'today-no-layer'))}
A = {k: (a @ inv).astype('f4') for k, a in A.items()}
A['merge, red moved 0.5'] = A['merge'].copy()
A['merge, red moved 0.5'][:, 1:, 0] = (A['merge'][:, 1:, 0] + A['merge'][:, :-1, 0]) / 2
g = cv2.GaussianBlur(A['merge'][..., 1], (0, 0), .8)
H, W = g.shape
top = (g == cv2.dilate(g, np.ones((25, 25)))) & (g > .08)
G_ = []
yy, xx = np.mgrid[-16:17, -16:17]
for i, j in np.argwhere(top[40:-40, 40:-40]) + 40:
    c = g[i - 16:i + 17, j - 16:j + 17]
    tag, _ = nd.label(c >= c[16, 16] / 2)
    m = tag == tag[16, 16]
    if 6 <= m.sum() <= 400 and not (m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()):
        G_.append((i, j, c[16, 16], cv2.dilate(m.astype(np.uint8), np.ones((7, 7))) > 0))


def off(a, m):
    ring = (cv2.dilate(m.astype(np.uint8), np.ones((5, 5))) > 0) & ~m
    v = np.clip(a - np.median(a[ring], 0), 0, None) * m[..., None]
    t = np.maximum(v.sum((0, 1)), 1e-6)
    x, y = (v * xx[..., None]).sum((0, 1)) / t, (v * yy[..., None]).sum((0, 1)) / t
    return x[0] - x[1], y[0] - y[1], x[2] - x[1], y[2] - y[1]


R = {k: np.array([off(a[i - 16:i + 17, j - 16:j + 17], m) for i, j, p, m in G_]) for k, a in A.items()}
del A
shot = np.full((len(G_), 4), np.nan)
ks = np.array([mat.sharp(s, j + X, i + Y) for i, j, *_ in G_])
sp = np.zeros(len(G_))
for k in np.unique(ks):
    P = mat.plane(s, k) / mat.WHITE
    for t in np.flatnonzero(ks == k):
        i, j, _, m = G_[t]
        c = P[i - 16:i + 17, j - 16:j + 17]
        shot[t], sp[t] = off(c, m), c[13:20, 13:20].max()
R['sharp shot'] = shot
peak = np.array([p for _, _, p, _ in G_])
np.savez(OUT / f'{s}-rims.npz', at=[(j + X, i + Y) for i, j, *_ in G_], peak=peak, k=ks, shotpeak=sp, **{k.replace(' ', '_').replace(',', ''): v for k, v in R.items()})
print(s, len(G_), 'glints')
for n, w in (('peak .08 to .5', (peak < .5)), ('.5 to 1', (peak >= .5) & (peak < 1)), ('1 to 3', (peak >= 1) & (peak < 3)), ('3 and more', peak >= 3)):
    for k, v in R.items():
        q = v[w]
        print('%-15s %-22s %4d | red-green x %+.2f y %+.2f, size %.2f | blue-green x %+.2f y %+.2f, size %.2f' % (n, k, len(q), *np.nanmedian(q[:, :2], 0), np.nanmedian(np.hypot(*q[:, :2].T)), *np.nanmedian(q[:, 2:], 0), np.nanmedian(np.hypot(*q[:, 2:].T))))

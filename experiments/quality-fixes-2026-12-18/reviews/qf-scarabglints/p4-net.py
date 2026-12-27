"""Point 4: the net of 2 px, by my own measure: the light's root folded down by (-1)^x, (-1)^y, (-1)^(x+y), smoothed over 2.5 px; strength = root of the sum of the squares. Flat control and planted mesh FIRST."""
from rv import *
def net(v):
    v = np.sqrt(np.clip(v, 0, None)); v = v if v.ndim == 2 else v[..., 1]; h, w = v.shape; a, b = (-1.) ** np.arange(w)[None], (-1.) ** np.arange(h)[:, None]
    v = v - blur(v, 1.5); v = np.clip(v, -.2, .2)
    return np.sqrt(sum(blur((v * q).astype(np.float32), 2.5) ** 2 for q in (a, b, a * b)))
rng = np.random.default_rng(3); n = 300; yy, xx = np.mgrid[:n, :n]
f = (.2 + .004 * rng.normal(size=(n, n))).astype(np.float32) ** 2; print('flat with noise .004 of the root: middle %.4f, 99 of 100 %.4f' % (np.median(net(f)), np.percentile(net(f), 99)))
g = ((np.hypot(xx - 150, yy - 150) < 12) * 2.).astype(np.float32) + .04; g = blur(g, .8); print('a clean round glint, no net: most in the ring round it %.4f' % net(g)[(np.hypot(xx - 150, yy - 150) > 13) & (np.hypot(xx - 150, yy - 150) < 24)].max())
for amp in (.005, .01, .02, .04):
    for k, q in (('checker', (-1.) ** (xx + yy)), ('columns', (-1.) ** xx)):
        p = (np.sqrt(g) + amp * q * (xx < 150)).astype(np.float32) ** 2; e = net(p); s = (np.hypot(xx - 150, yy - 150) > 16) & (np.hypot(xx - 150, yy - 150) < 26); print(f'planted {k} {amp}: beside the glint, planted half {np.median(e[s & (xx < 145)]):.4f}, other half {np.median(e[s & (xx > 155)]):.4f}')
for name in NAMES:
    A = {k: np.load(R / f'out/{k}-{name}.npy') for k in ('merge-cure', 'merge-both', 'fin-cure', 'fin-both')}; m = np.load(R / f'out/mask-{name}.npy'); mix = M.mix(A['fin-both'], A['fin-cure'], m)
    for k in ('merge-cure', 'merge-both'): A[k] = np.clip(A[k], 0, None) / 14848
    if A['merge-cure'].ndim == 2: print('merge arrays are photosites', A['merge-cure'].shape)
    E = {k: net(v) for k, v in {**A, 'mix': mix}.items()}; on = m > .5; din = cv2.distanceTransform(on.astype(np.uint8), 2, 5); dout = cv2.distanceTransform((~on).astype(np.uint8), 2, 5)
    dark = np.sqrt(np.clip(A['fin-cure'].max(2), 0, None)) < .6; Z = {'inside 2 to 9': (din > 2) & (din < 9) & dark, 'outside 2 to 9': (dout > 2) & (dout < 9) & dark, 'far from any': (dout > 60) & dark}
    print('##', name)
    for z, s in Z.items(): print(f'  {z:<15}', '; '.join(f'{k} {np.median(e[s]):.4f} / {np.percentile(e[s], 90):.4f} / {np.percentile(e[s], 99):.4f}' for k, e in E.items()))
    # patchwork: per piece of edge, inside less outside, in the mix, against both arms by themselves
    c, lab = cv2.connectedComponents(cv2.dilate(on.astype(np.uint8), np.ones((19, 19), np.uint8))); rows = []
    for t in range(1, c):
        i, o = Z['inside 2 to 9'] & (lab == t), Z['outside 2 to 9'] & (lab == t)
        if i.sum() > 60 and o.sum() > 60: rows.append([E[k][i].mean() - E[k][o].mean() for k in ('mix', 'fin-both', 'fin-cure')])
    r = np.array(rows); print(f'  step of the net over the edge, {len(r)} masks (middle, 9 of 10 of its size):', '; '.join(f'{k} {np.median(r[:, j]):+.4f}, {np.percentile(abs(r[:, j]), 90):.4f}' for j, k in enumerate(('mix', 'both alone', 'cure alone'))))
    q = (E['mix'] - E['fin-cure']) * on * dark; at = []
    for _ in range(5):
        a, b = np.unravel_index(q.argmax(), q.shape); w = inner(name); X, Y = w.where(0, 0); at.append((int(b + X), int(a + Y), round(float(E['fin-cure'][a, b]), 3), round(float(E['mix'][a, b]), 3))); q[max(a - 30, 0):a + 30, max(b - 30, 0):b + 30] = 0
    print('  most net brought in (x, y, cure, mix):', at)

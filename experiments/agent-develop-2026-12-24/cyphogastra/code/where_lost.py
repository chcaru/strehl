"""python where_lost.py : where the crossed version holds fine detail that the mix lacks, and whether the harsh master has it.
Fine detail = spread (rms over some 60 px) of the band 1.5 to 6 px. In the masters it is taken on log2(DN + 6), in the pictures on L*. Saves look/y/lost.npz, prints a table by part and the worst grid places."""
import cv2, numpy as np, tifffile
from where import W
from hand import TRUNK
from reg import warp
cv2.setNumThreads(4); G = lambda m, s: cv2.GaussianBlur(m, (0, 0), s); Y = np.array([.2126, .7152, .0722], np.float32)
def spread(v): d = G(v, 1.) - G(v, 5.); return cv2.resize(np.sqrt(np.maximum(cv2.resize(G(d * d, 15), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), 0)), None, fx=1, fy=1)
def level(m): return np.log2(np.maximum(m @ Y, 0) * 14848 + 6).astype(np.float32)
def light(a): return cv2.cvtColor(a.astype(np.float32) / 65535, cv2.COLOR_RGB2LAB)[..., 0]
if __name__ == '__main__':
    al = np.load(W + 'm/floor/alpha.npy'); q = lambda m: cv2.resize(m, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); S = {}; V = {}
    V['harsh master'] = level(np.load(W + 'm/floor/up.npy', mmap_mode='r')); V['crossed master'] = level(warp(np.load(W + 'm/crossed/up.npy')))
    V['crossed, crumbs out'] = level(warp(np.load(W + 'm/crossed/specks.npy')))
    V['C finished'] = light(tifffile.imread(W + 'look/finished.tiff')); V['crossed picture'] = light(np.rint(warp(tifffile.imread(W + 'look/x/x5.tiff').astype(np.float32))).clip(0, 65535)); V['mix'] = light(tifffile.imread(W + 'look/x/mix2.tiff')); V['mended'] = light(tifffile.imread(W + 'look/y/mend3.tiff'))
    for n, v in V.items(): S[n] = spread(v); S[n + ' /level'] = q(G(v, 8))
    z = np.zeros(al.shape, np.uint8); cv2.fillPoly(z, [np.array(TRUNK, np.int32)], 1); z = q(z.astype(np.float32)) > .5; a = q((al > 200).astype(np.float32)) > .5; yy = np.arange(a.shape[0])[:, None] * 4
    K = cv2.resize(cv2.imread(W + 'look/x/mix-map.png', 0), a.shape[::-1]) / 255.; hb = S['C finished /level']; P = {'head and feelers': a & ~z & (yy < 1840), 'legs and rims': a & ~z & (yy >= 1840), 'shield': z & (yy < 3050), 'wings, harsh taken, light': z & (yy > 3150) & (K < .3) & (hb > 25), 'wings, harsh taken, dark': z & (yy > 3150) & (K < .3) & (hb <= 25), 'wings, crossed taken': z & (yy > 3150) & (K > .7)}
    N = list(V); print('%-28s' % 'median spread' + ''.join('%20s' % n for n in N))
    for p, m in P.items(): print('%-28s' % p + ''.join('%20.2f' % np.median(S[n][m]) for n in N)); print('%-28s' % '   level' + ''.join('%20.1f' % np.median(S[n + ' /level'][m]) for n in N))
    np.savez(W + 'look/y/lost.npz', **{n: v for n, v in S.items()}, K=K, a=a, z=z)
    r = []
    for y in range(20, a.shape[0] - 40, 40):
        for x in range(20, a.shape[1] - 40, 40):
            s = np.s_[y - 20:y + 20, x - 20:x + 20]
            if a[s].mean() > .6: r.append((S['crossed picture'][s].mean() - S['mix'][s].mean(), x * 4, y * 4) + tuple(S[n][s].mean() for n in N) + (K[s].mean(),))
    r.sort(reverse=True); print('worst places (upright master px): lack, x, y, then as above, share of crossed'); [print(' '.join('%7.2f' % v for v in t)) for t in r[:24]]

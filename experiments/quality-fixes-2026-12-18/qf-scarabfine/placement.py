"""How well the planes lie on each other where they are sharp: python -B placement.py <window> ...
Least squares per cell on detail of 1 to 3 px: the shift, in px, of shot b, of the planes before and behind, and of today's merge, against
shot a. Control: shot a moved by 0.30, 0.20 px through a spline must read back. What a mean of two planes set apart by d loses of a wave of f
cycles/px is 1 - cos(pi f d)."""
from common import *

band = lambda v: blur(v, .7) - blur(v, 2.)


def slope(v):
    """The exact slope of a picture, by its waves: a 3 px filter reads short on detail this fine."""
    h, wd = v.shape; F = np.fft.rfft2(v); fx = np.fft.rfftfreq(wd)[None].astype(np.float32); fy = np.fft.fftfreq(h)[:, None].astype(np.float32)
    return np.fft.irfft2(F * (2j * np.pi) * fx, s=v.shape).astype(np.float32), np.fft.irfft2(F * (2j * np.pi) * fy, s=v.shape).astype(np.float32)


def shift(p, q, c, use):
    P, Q = band(p), band(q); M = (P + Q) / 2
    gx, gy = slope(M); t = Q - P
    xx, xy, yy, xt, yt = (c.mean(v)[use] for v in (gx * gx, gx * gy, gy * gy, gx * t, gy * t))
    det = xx * yy - xy * xy; good = det > .02 * (xx + yy) ** 2
    return np.stack([(yy * xt - xy * yt) / det, (xx * yt - xy * xt) / det], 1), good


for name in sys.argv[1:]:
    w = window(name); c = Cells(w); bend = J._steady(w); s = shots(name); a = np.array(s['a']); q = s['pair']; i, j = np.indices(q.shape); th = s['through']
    side = lambda d: np.where((q + d >= 0) & (q + d < len(th)), th[np.clip(q + d, 0, len(th) - 1), i, j], 0) / np.maximum(s['best'], 1e-9)
    use = s['real'] & c.inside & (np.maximum(side(-10), side(10)) < .25)
    y, x = np.indices(a.shape, np.float32); moved = cv2.remap(a, x - .3, y - .2, cv2.INTER_LANCZOS4)
    print('##', name, int(use.sum()), 'cells')
    for n, p in {'moved .30 .20': moved, 'shot b': np.array(s['b']), 'before': np.array(s['before']), 'behind': np.array(s['behind']), 'today, merge': np.nan_to_num(bend(np.load(G / 'out' / f'arm-{name}-m-today.npy')))}.items():
        v, good = shift(p, a, c, use); k = q[use][good]; v = v[good]; r = np.hypot(*v.T); m = np.median(v, 0)
        by = ' by the plane, even and odd: %+.2f %+.2f;' % tuple(np.median(v[k % 2 == z, 0]) for z in (0, 1))
        far = np.quantile(r, [.5, .9])
        print(f'{n:<14} middle {m[0]:+.3f} {m[1]:+.3f} px,{by} length: middle {far[0]:.3f}, worst tenth over {far[1]:.3f}; a mean of the two would lose '
              + ', '.join(f'{1 - np.cos(np.pi * f * far[0]):.1%} / {1 - np.cos(np.pi * f * far[1]):.1%} at {f}' for f in (.4, .19, .1)))

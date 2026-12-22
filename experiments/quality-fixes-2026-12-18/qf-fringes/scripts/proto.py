"""qf-fringes: the two-part red outside the engine, on a master made with one scale.
python -I proto.py <name> <master> <applied red ppm> <tx> <ty> <own ppm> <own tx> <own ty> <share raw> [out crops png x,y ...]
Camera colour. The master's red at p is the raw red at p + d (d the correction applied). Of the raw red, a G stays with
green; the rest is moved by its own scale. New red at p = M(p + d_own - d) - a G(p + d_own) + a G(p). One resampling
(Lanczos); green and blue untouched. Prints the offsets before and after, and after the placebo (own scale on the wrong side
of the applied one by the same amount)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import cv2, numpy as np, fr
n, f = sys.argv[1:3]; s, tx, ty, e, ex, ey, a = map(float, sys.argv[3:10]); a *= 1.7841797; m = fr.master(f); c = fr.cam(m).astype(np.float32); H, W = c.shape[:2]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dx, dy = (xx - W / 2) * 1e-6, (yy - H / 2) * 1e-6; look = lambda im, u, v: cv2.remap(im, xx + u.astype(np.float32), yy + v.astype(np.float32), cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
R, G = np.ascontiguousarray(c[..., 0]), np.ascontiguousarray(c[..., 1])


def two(e, ex, ey): return look(R, (e - s) * dx + ex - tx, (e - s) * dy + ey - ty) - a * look(G, e * dx + ex, e * dy + ey) + a * G


print(fr.summary(fr.tiles(c), n + ' before')[0], flush=True); new = two(e, ex, ey); d = c.copy(); d[..., 0] = new; T = fr.tiles(d); np.save('C:/strehl-scratch/impl/qf-fringes/out/%s-proto.npy' % n, T); print(fr.summary(T, n + ' two-part')[0], flush=True)
q = d.copy(); q[..., 0] = two(2 * s - e, 2 * tx - ex, 2 * ty - ey); print(fr.summary(fr.tiles(q), n + ' placebo')[0], flush=True); del q
if len(sys.argv) > 10:
    B = np.linalg.lstsq(c[::97, ::89].reshape(-1, 3), m[::97, ::89].reshape(-1, 3), rcond=None)[0]; P, L = [], []
    for o in sys.argv[11:]:
        x, y = map(int, o.split(',')); z = np.s_[y:y + 200, x:x + 200]; g = .8 / np.percentile(m[z].max(-1), 97)
        for v, l in ((m[z], 'as it is'), (d[z] @ B, 'two-part red')): P.append(fr.srgb8(v * g)); L.append('%s (%d,%d)' % (l, x, y))
    fr.sheet(P, L, sys.argv[10], 4, 4)

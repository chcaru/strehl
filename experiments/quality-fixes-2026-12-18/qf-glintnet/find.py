"""The measure's controls, and where the nets of the kept windows lie.     python find.py control | places

control: a flat field with noise, a planted mesh on it, a planted mesh on the scarab's own skin, and real fine texture: the sharpest single shots, whose detail no merge has touched.
places: every net of each kept window's merge (the program's own, whole.f32), the largest first, with its distance to the cut edge.
"""
from common import *

if __name__ == '__main__':
    how = sys.argv[1]
    if how == 'control':
        r = np.random.default_rng(1); y, x = np.mgrid[:600, :600]
        flat = np.full((600, 600, 3), 900, 'f4') + 20 * r.standard_normal((600, 600, 3)).astype('f4')
        disc = (np.hypot(x - 300, y - 300) < 16)[..., None]
        mesh = ((1 - 2. * (x % 2)) * (1 + (1 - 2. * (y % 2))) / 2)[..., None].astype('f4')
        print(said('flat, noise of 20 DN', *nets(flat)))
        for a in (15, 30, 60):
            print(said('the same, a mesh of %d DN, 32 px' % a, *nets(flat + a * mesh * disc)))
        w = opened('a')
        E = []
        for k in range(20, len(w.frames), 12):                              # single shots over the whole window, their own nets
            p = w.planes[k]; s, o, lit = nets(p); g = p[..., 1]
            f = g - cv2.GaussianBlur(g, (0, 0), 1.2); e = cv2.GaussianBlur(f * f, (0, 0), 6) / np.maximum(w.variance[k], 1)
            fine = e > np.percentile(e, 98)                                 # its finest 2 %: hairs, scale dots, glints' rims
            print(said('shot %d' % w.numbers[k], s, o, lit), '|', said('its finest 2 %', s, o, lit, fine), flush=True)
            if k in (68, 80):
                pl = np.zeros(p.shape[:2], bool); yy, xx = np.mgrid[:p.shape[0], :p.shape[1]]; q = np.random.default_rng(k); q0 = p.copy(); n = hit = 0
                sign = ((1 - 2. * (xx % 2)) * (1 + (1 - 2. * (yy % 2))) / 2)[..., None]
                for _ in range(60):
                    i, j = q.integers(40, p.shape[0] - 40), q.integers(40, p.shape[1] - 40)
                    if not lit[i, j]: continue
                    m = np.hypot(yy - i, xx - j) < 14; q0[m] += (.12 * p[i - 8:i + 8, j - 8:j + 8].mean((0, 1)) * sign[m]).astype('f4'); pl |= m; n += 1
                a, b, _ = nets(q0)
                lab = cv2.connectedComponents(pl.astype('u1'))[1]
                print('   planted on it: %d meshes of 12 %% of the light, 28 px; found in %d; by chance %d' % (n, len(np.unique(lab[a & pl])), len(np.unique(lab[b & pl]))))
    else:
        for name in sys.argv[2:] or ('a', 'b', 'c'):
            w = opened(name); u = w.whole; s, o, lit = nets(u, name); H, W = s.shape
            print('\n==', name, 'corner', w.where(0, 0), 'shape', w.shape, 'recipe', w.recipe); print(said('its merge', s, o, lit))
            m = cv2.dilate(s.astype('u1'), np.ones((9, 9), 'u1')); n, lab, st, mid = cv2.connectedComponentsWithStats(m)
            px = np.bincount(lab[s], minlength=n)
            for q in px.argsort()[::-1][:25]:
                if q == 0 or px[q] < 40: continue
                x, y = mid[q]; X, Y = w.where(int(y), int(x)); print('   %5d, %5d  %5d px  opposite %4d  %4d px from the cut' % (X, Y, px[q], o[lab == q].sum(), min(x, y, W - x, H - y)))

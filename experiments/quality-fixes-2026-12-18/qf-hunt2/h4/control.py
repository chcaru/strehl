"""The controls of measure.md. No picture is shown: only counts."""
import lines as L
from lines import mat
import cv2
import numpy as np

mat.guard()
rng = np.random.default_rng(4)


def bright_lines(g, n, gap=60, margin=80, straight=False):
    """n places on a line, at random, apart."""
    r, th = L.ridges(g)
    y, x = np.nonzero((r > 8) & (g > 25) & (g < 215))
    one = L.oneway(g, 4.)[0]
    y, x = np.nonzero((r > 8) & (g > 25) & (g < 215) & (one > .7)) if straight else (y, x)
    o = rng.permutation(len(y))
    got = []
    for i in o:
        p = (x[i], y[i])
        if min(p[0], p[1], g.shape[1] - p[0], g.shape[0] - p[1]) < margin:
            continue
        if all((p[0] - q[0])**2 + (p[1] - q[1])**2 > gap * gap for q in got):
            got.append((*p, th[y[i], x[i]]))
        if len(got) == n:
            break
    return got


def disc(shape, at, r):
    yy, xx = np.ogrid[:shape[0], :shape[1]]
    m = np.zeros(shape, 'f4')
    for x, y, *_ in at:
        s = np.s_[max(y - r, 0):y + r, max(x - r, 0):x + r]
        q = np.clip(r - np.hypot(yy[s[0]] - y, xx[:, s[1]] - x), 0, 1)
        m[s] = np.maximum(m[s], q)
    return m


for s in mat.SUBJECTS:
    H, W = mat.shape(s)
    y0, x0 = H // 2 - 700, W // 2 - 700
    a = np.array(mat.seen(s)[max(y0, 0):y0 + 1400, max(x0, 0):x0 + 1400], 'f4')
    soft = cv2.GaussianBlur(a, (0, 0), 1.) + rng.normal(0, 1.2, a.shape).astype('f4')
    base = L.places(L.zipper(soft)[0])
    print(s, 'Z clean: places', len(base), 'px', sum(p[3] for p in base), flush=True)
    at = bright_lines(soft[..., 1], 100)
    for m in ('dx', 'dy', 'dc'):
        for amp in (5, 8):
            b = soft.copy()
            for x, y, _ in at:
                yy, xx = np.mgrid[-7:8, -7:8]
                on = (abs(yy) <= 2) if m == 'dx' else (abs(xx) <= 2) if m == 'dy' else abs(yy) + abs(xx) <= 7
                sign = {'dx': xx, 'dy': yy, 'dc': xx + yy}[m] & 1
                b[y - 7:y + 8, x - 7:x + 8] += (np.where(on, 1 - 2 * sign, 0) * amp)[..., None]
            z = L.zipper(b)[0]
            hit = sum(z[y - 6:y + 7, x - 6:x + 7].max() > 0 for x, y, _ in at)
            print(s, 'Z', m, 'amp', amp, 'found', hit, 'of', len(at), 'all places', len(L.places(z)), flush=True)
    # register
    def reg(u):
        r, b, nx, ny, g = L.register(u)
        return r, g
    r, g = reg(a)
    at = bright_lines(a[..., 1], 100, 90, straight=True)
    M = np.float32([[1, 0, 1], [0, 1, 0]])
    hit = seen = 0
    d = disc(a.shape[:2], at, 20)
    for name, M in (('x', [[1, 0, 1], [0, 1, 0]]), ('y', [[1, 0, 0], [0, 1, 1]])):
        b = a.copy()
        moved = cv2.warpAffine(np.ascontiguousarray(a[..., 0]), np.float32(M), a.shape[1::-1], flags=cv2.INTER_CUBIC)
        b[..., 0] = a[..., 0] * (1 - d) + moved * d
        r2, _ = reg(b)
        q = [(r2[y, x] - r[y, x]) for x, y, t in at if abs((np.cos if name == 'x' else np.sin)(t)) > .9]
        t = [np.sign((np.cos if name == 'x' else np.sin)(t)) for x, y, t in at if abs((np.cos if name == 'x' else np.sin)(t)) > .9]
        q = np.array(q)
        ok = np.isfinite(q)
        print(s, 'R moved 1 px in', name, ': trusted', ok.sum(), 'of', len(q), 'read |shift| median %.2f' % np.median(abs(q[ok])), 'over 0.75:', (abs(q[ok]) > .75).sum(), flush=True)
    # twins
    X, Y = mat.corner(s)
    G = a[..., 1]
    clean = L.places(L.twins(G, G), 2, 10)
    at = bright_lines(G, 60, 90, straight=True)
    hit = 0
    for x, y, t in at:
        dx, dy = 5 * np.cos(t), 5 * np.sin(t)
        c = G[y - 40:y + 41, x - 40:x + 41]
        mv = cv2.warpAffine(np.ascontiguousarray(c), np.float32([[1, 0, dx], [0, 1, dy]]), c.shape[::-1], borderMode=cv2.BORDER_REFLECT)
        two = np.maximum(c, .85 * mv)
        z = L.twins(two, np.ascontiguousarray(c))
        hit += any(p[3] >= 10 for p in L.places(z[20:61, 20:61], 2, 10))
    print(s, 'D same against itself:', len(clean), 'places; laid over 5 px away: found', hit, 'of', len(at), flush=True)

# drawn edges and lines at 36 angles, supersampled by 8 so that they are sampled as a sensor does
n = bad = 0
for lens in (0, .6):
  for wide in (1, 2, 3, 99):
    for k in range(36):
        t = np.deg2rad(k * 5 + rng.uniform(0, 5))
        yy, xx = np.mgrid[:512, :512] / 8 - 32
        d = (xx * np.cos(t) + yy * np.sin(t)) + rng.uniform(0, 1)
        im = ((d > 0) & (d < wide)).astype('f4').reshape(64, 8, 64, 8).mean((1, 3)) * 180 + 20
        im = cv2.GaussianBlur(im, (0, 0), lens) if lens else im
        z = L.zipper(np.repeat(im[..., None], 3, 2))[0][8:-8, 8:-8]
        n += 1
        if z.max() > 0:
            bad += 1
            print('drawn', 'lens' if lens else 'no lens', wide, 'px at', round(np.rad2deg(t), 1), 'flagged', int((z > 0).sum()), 'px, most %.1f' % z.max())
  print('COUNT drawn hard edges and lines, lens blur', lens, ':', bad, 'of', n, 'flagged')
  n = bad = 0

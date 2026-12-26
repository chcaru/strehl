"""Finds h3-1 and h4-1, the net of 2 px beside glints: how wide, at which stage, and which cause.   python net.py control|width|stage|gather|cause

A net is an alternation at exactly 2 px that keeps its phase. At each px the demodulated second difference (columns, rows, checker) is averaged
over two boxes of 8 x 8 px, 4 px apart ALONG the alternation. A net: both means are T codes or more and have the SAME sign.
Its own control: both are T or more with OPPOSITE signs, which is what an edge or noise gives as often. True net = same less opposite.
Fails on (shown by `control`): a ramp and an edge (0), noise (same = opposite), a net narrower than 20 px or turning its phase.
"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat
import numpy as np
import cv2

OUT = pathlib.Path('G:/strehl-work/qf-hunt2/verify')
PURE = .6                                   # of the alternation in each box at least this share must keep one phase (added after the first run: edges in glints gave as many of both signs)
ARR = mat.G / 'qf-scarabfaults/arr'


def codes(a, st=0.):
    v = np.clip(np.asarray(a, 'f4') * 2.**st, 0, 1)
    return np.where(v < .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9)**(1 / 2.4) - .055).astype('f4') * 255


def shift(a, dy, dx):
    return cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (a.shape[1], a.shape[0]), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT)


def net(c, T):
    """c: one colour in codes, first px at an even master px or not, no matter. Returns same, opposite (px)."""
    H, W = c.shape
    sx = 1. - 2. * (np.arange(W, dtype='f4')[None] % 2)
    sy = 1. - 2. * (np.arange(H, dtype='f4')[:, None] % 2)
    dx = cv2.filter2D(c, -1, np.float32([[-.25, .5, -.25]]))
    dy = cv2.filter2D(c, -1, np.float32([[-.25], [.5], [-.25]]))
    dc = cv2.filter2D(dx, -1, np.float32([[-.5], [1.], [-.5]])) * .5
    same = np.zeros((H, W), bool); opp = np.zeros((H, W), bool)
    for d, (a, b) in ((dx * sx, (0, 6)), (dy * sy, (6, 0)), (dc * sx * sy, (0, 6)), (dc * sx * sy, (6, 0))):
        m = cv2.boxFilter(d, -1, (8, 8))
        p, q = shift(m, a, b), shift(m, -a, -b)
        e = cv2.boxFilter(np.abs(d), -1, (8, 8)); u, v = shift(e, a, b), shift(e, -a, -b)
        big = (np.minimum(np.abs(p), np.abs(q)) >= T) & (np.abs(p) >= PURE * u) & (np.abs(q) >= PURE * v)
        same |= big & (p * q > 0); opp |= big & (p * q < 0)
    return same, opp


def score(c3, T, lit=8):
    s = o = False
    for i in range(3):
        a, b = net(c3[..., i], T); s = s | a; o = o | b
    L = cv2.GaussianBlur(c3.max(-1), (0, 0), 4) > lit
    return s & L, o & L, L


def whole(s, kind, T, st=0.):
    """Strips along the way the file lies: level for a chosen picture, upright for a linear master."""
    if kind == 'chosen':
        H, W = mat.final_shape(s); get = lambda y, h: mat.final(s, 0, y, W, h).astype('f4') / 257
    else:
        import tifffile
        a = tifffile.memmap(mat.MASTER[s], mode='r'); H, W = a.shape[0], a.shape[1]
        get = lambda x, w: codes(mat.linear(s, x, 0, w, W), st).transpose(1, 0, 2)
    n = np.zeros((len(T), 2)); L = 0
    for y in range(0, H, 512):
        a0 = max(y - 16, 0); a0 -= a0 % 2; c = np.ascontiguousarray(get(a0, min(y + 528, H) - a0))
        cut = slice(y - a0, y - a0 + min(512, H - y))
        for i, t in enumerate(T):
            p, q, l = score(c, t); n[i] += p[cut].sum(), q[cut].sum()
        L += l[cut].sum()
    return n, L


if __name__ == '__main__':
    mat.guard(2.4)
    how = sys.argv[1]
    if how == 'control':
        r = np.random.default_rng(5); y, x = np.mgrid[:400, :400].astype('f4')
        blank = np.zeros((400, 400), 'f4')
        tests = {'ramp 3 codes a px': 3 * x % 1e9, 'edge 0 to 200 at 8 deg': np.clip((x - 200 - .14 * y) * 80 + 100, 0, 200),
                 'noise 8 codes': 60 + 8 * r.standard_normal((400, 400)).astype('f4'),
                 'net 3 codes, 40 px': 60 + 3 * (1 - 2 * (x % 2)) * ((abs(x - 200) < 20) & (abs(y - 200) < 20)),
                 'net 3 codes, 10 px': 60 + 3 * (1 - 2 * (x % 2)) * ((abs(x - 200) < 5) & (abs(y - 200) < 5)),
                 'net 3 codes, phase turned at 200': 60 + 3 * (1 - 2 * (x % 2)) * np.sign(x - 199.5),
                 'checker 3 codes, 40 px': 60 + 3 * (1 - 2 * ((x + y) % 2)) * ((abs(x - 200) < 20) & (abs(y - 200) < 20))}
        for n, a in tests.items():
            p, q = net((blank + a).astype('f4'), 2.); print('%-34s same %5d  opposite %5d' % (n, p[20:-20, 20:-20].sum(), q[20:-20, 20:-20].sum()))
    if how == 'width':
        T = (1.5, 2, 3, 4)
        for s, k in (('scarab', 'chosen'), ('scarab', 'linear'), ('beetle', 'chosen'), ('second', 'chosen'), ('dragonfly', 'linear')):
            n, L = whole(s, k, T)
            print('%-10s %-7s lit %5.1f Mpx |' % (s, k, L / 1e6), '  '.join('%.1f codes: %6d - %5d = %.3f %%' % (t, a, b, 100 * (a - b) / L) for t, (a, b) in zip(T, n)), flush=True)
    if how == 'stage':
        M = np.array(mat.MATRIX['scarab'], 'f4').T
        g = lambda n: np.load(ARR / f'fold-{n}.npy').astype('f4')
        w = np.array(mat._window('scarab').whole); u = g('unset')
        print('store whole / fold-unset, middle ratio', np.median(w[::7, ::7]) / np.median(u[::7, ::7]), 'corr', np.corrcoef(w[::7, ::7, 1].ravel(), u[::7, ::7, 1].ravel())[0, 1])
        f = np.median(w[::7, ::7]) / np.median(u[::7, ::7]); f = 1. if abs(f - 1) < .05 else mat.WHITE if f > 2 else 1.
        c = {'window merge, before the finish': w / mat.WHITE @ M}
        for n in ('unset', 'haze', 'haze_nolift', 'haze_noclamp'):
            c['fold ' + n] = g(n) * f / mat.WHITE @ M
        for k in (int(sys.argv[2]) if len(sys.argv) > 2 else 120, 140):
            c['plane %d' % k] = mat.plane('scarab', k) / mat.WHITE @ M
        for n in ('today-no-layer', 'today', 'rule-no-layer', 'rule'):
            c['finished ' + n] = np.array(mat.finished('scarab', n))
        for n in list(c):
            q = codes(c.pop(n), 2.); r = [score(q, t) for t in (2, 4)]
            print('%-34s' % n, '  '.join('%d codes: %6d - %5d = %.3f %%' % (t, p.sum(), o.sum(), 100 * (p.sum() - o.sum()) / L.sum()) for t, (p, o, L) in zip((2, 4), r)), flush=True)

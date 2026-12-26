"""Part 1, step 2: the flags and the places of measure.md.  python places.py <subject> <folder of planes.py>"""
import mat  # first: it sets the thread limits
import json
import sys
import cv2
import numpy as np
from scipy import ndimage as nd

mat.guard()
s, out = sys.argv[1], sys.argv[2]
W = {'beetle': 4, 'scarab': 9, 'dragonfly': 7}[s]
G = 3 * W
X0, Y0 = mat.corner(s)
load = lambda n: np.load(f'{out}/{n}.npy')
own, sure, least = load('own'), load('sure'), load('least')
TONE = None
h, w = own.shape
blur = lambda a, r: cv2.GaussianBlur(a, (0, 0), r)
detail = lambda a: (lambda f: blur(f, 1) - blur(f, 4))(a[..., 1].astype('f4'))


def steps():
    """1 where the plane jumps by G to a nearer-in-number, 2 to a higher-in-number one, 3 both."""
    o, q = own[2::4, 2::4], sure[2::4, 2::4] > 10
    r = np.zeros(o.shape, 'u1')
    for t in range(int(own.max()) + 1):
        for bit, far, here in ((2, o >= t + G, o == t), (1, o <= t - G, o == t)):
            if here.any():
                c = cv2.boxFilter((q & far).astype('f4'), -1, (33, 33), normalize=False, borderType=cv2.BORDER_CONSTANT)
                r[here & (c >= 12.5)] |= bit
    return cv2.resize(r, (w, h), interpolation=cv2.INTER_NEAREST)


Dp = detail(load('ref'))
pp = blur(Dp * Dp, 8)
yes = sure > 10


def flags(m8):
    Dm = detail(m8)
    mp, mm = blur(Dm * Dp, 8), blur(Dm * Dm, 8)
    g = mp / np.maximum(pp, 1e-3)
    rp = np.sqrt(np.maximum(pp, 0))
    like = mp / np.sqrt(np.maximum(mm * pp, 1e-6))
    other = np.sqrt(np.maximum(mm - np.clip(g, 0, None) * mp, 0))
    v = blur(m8.astype('f4').mean(2), 6) - least
    c = np.zeros_like(v)
    if TONE is not None:
        c = np.interp(least + v, np.arange(256), TONE) - np.interp(least, np.arange(256), TONE)
    return {'VC': np.where(yes & (c >= 25), c - 24, 0),
            'L': np.where(yes & (rp >= 6) & (g < .4), rp * (1 - np.maximum(g, 0)), 0),
            'V': np.where(yes & (v >= 25), v - 24, 0),
            'X': np.where(yes & (other >= 6) & (rp >= 6) & (other >= .55 * np.maximum(rp, np.sqrt(np.maximum(mm, 0)))), other - 5, 0)}


def places(f, step):
    a = []
    lab, n = nd.label(f > 0)
    size = np.bincount(lab.ravel())
    for i, b in enumerate(nd.find_objects(lab), 1):
        if size[i] < 100:
            continue
        m = lab[b] == i
        y, x = np.nonzero(m)
        c = int(np.argmin((x - x.mean())**2 + (y - y.mean())**2))
        x, y = int(x[c]) + b[1].start, int(y[c]) + b[0].start
        if min(x, y, w - x, h - y) < 300:
            continue
        a.append(dict(x=x + X0, y=y + Y0, px=int(size[i]), step=float((step[b][m] > 0).mean()), rank=float(f[b][m].sum()),
                      own=int(np.median(own[b][m])), box=[b[1].start, b[0].start, b[1].stop, b[0].stop]))
    return sorted(a, key=lambda p: -p['rank'])


if __name__ == '__main__':
    st = steps()
    np.save(out + '/step.npy', st)
    inner = np.zeros((h, w), bool)
    inner[300:-300, 300:-300] = True
    ok = inner & yes
    print(s, 'sure px inside %.3g' % ok.sum(), 'at a step %.4f' % (st[ok] > 0).mean())
    today = mat.show(np.ascontiguousarray(mat.finished(s)))
    bare = mat.show(np.ascontiguousarray(mat.finished(s, 'today-no-layer')))
    print('median gain, whole', np.median((blur(detail(today) * Dp, 8) / np.maximum(pp, 1))[ok & (pp > 36)]))
    if s in mat.FINAL:                                      # the chosen picture's tones
        fx, fy = mat.frame(s)
        a = mat.final(s, X0 - fx, Y0 - fy, w, h)[::4, ::4, :3] / 257
        a, b = a.mean(2).ravel(), today[::4, ::4].mean(2).astype(int).ravel()
        TONE = np.array([np.median(a[b == i]) if (b == i).sum() > 50 else np.nan for i in range(256)])
        TONE = np.maximum.accumulate(np.interp(np.arange(256), np.flatnonzero(~np.isnan(TONE)), TONE[~np.isnan(TONE)]))
        print('tones of the chosen picture at 5 10 20 40 80 160', TONE[[5, 10, 20, 40, 80, 160]].round())
    F, B, C = flags(today), flags(bare), flags(load('next'))
    whole = np.ascontiguousarray(mat._window(s).whole[..., 1]).astype('f4')
    floor = blur(whole, 1) <= load('low') * 1.02 + 2
    del whole
    told = {}
    for kind in ('L', 'V', 'VC', 'X'):
        P = places(F[kind], st)
        lab = B[kind] > 0
        for p in P:
            x0, y0, x1, y1 = p['box']
            m = F[kind][y0:y1, x0:x1] > 0
            p['bare'] = float(lab[y0:y1, x0:x1][m].mean())
            p['floor'] = float(floor[y0:y1, x0:x1][m].mean())
            p['kind'] = kind
        told[kind] = P
        on = [p for p in P if p['step'] >= .5]
        c = places(C[kind], st)
        a = ok & (st > 0)
        b = ok & (st == 0)
        print(kind, 'places', len(P), 'at a step', len(on), '| px share at steps %.5f, elsewhere %.5f' % ((F[kind][a] > 0).mean(), (F[kind][b] > 0).mean()),
              '| of those at steps: layer\'s own', sum(p['bare'] < .5 for p in on), 'at the darkest', sum(p['floor'] > .5 for p in on),
              '| clean control', len(c), 'at steps', sum(p['step'] >= .5 for p in c), flush=True)
    json.dump(told, open(out + '/places.json', 'w'))
    # made faults
    rng = np.random.default_rng(5)
    made, where = today.copy(), {}
    free = ok & (st > 0) & (F['L'] == 0) & (F['V'] == 0) & (F['X'] == 0) & (pp > 64)
    yy, xx = np.nonzero(free)
    taken = []
    disc = (np.hypot(*np.mgrid[-20:21, -20:21]) <= 16)[..., None].astype('f4')
    disc = cv2.GaussianBlur(disc, (0, 0), 1.5)[..., None]
    for kind in 'LVX':
        where[kind] = []
        for i in rng.permutation(len(xx)):
            x, y = xx[i], yy[i]
            if len(where[kind]) == 12:
                break
            if all(np.hypot(x - a, y - b) > 90 for a, b in taken):
                taken.append((x, y))
                where[kind].append((x, y))
                c = np.s_[y - 20:y + 21, x - 20:x + 21]
                a = today[c].astype('f4')
                if kind == 'L':
                    new = blur(today[y - 45:y + 46, x - 45:x + 46].astype('f4'), 6)[25:66, 25:66]
                elif kind == 'V':
                    new = a + 40
                else:
                    big = today[y - 45:y + 46, x - 45:x + 46].astype('f4')
                    big = big - blur(big, 6)
                    new = a + .7 * big[20:61, 18:59]
                made[c] = np.clip(a + disc * (new - a), 0, 255)
    N = flags(made)
    for kind in 'LVX':
        print('made', kind, 'found', sum((N[kind][y - 10:y + 11, x - 10:x + 11] > 0).sum() >= 100 for x, y in where[kind]), 'of', len(where[kind]))

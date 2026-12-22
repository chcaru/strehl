"""qf-unionnoise: what a picture's fine "noise" is made of, from pictures of the same animal on one pixel grid.

    python noise.py lum     <out.npy> <master.tiff | HDR.avif>              luminance, one plane
    python noise.py nits    <out.json> <p1 lum.npy> <p1 developed lum.npy>  developed nits by master light, block medians
    python noise.py control <union lum.npy> <out.json> <nits.json>                  planted noise and planted fixed pattern
    python noise.py split   <out.json> <nits.json | -> <a> <b> <c> [<name>=<picture on the same grid> ...]
    python noise.py pair    <out.json> <nits.json | -> <classes from> <a> <b> [<a2> <b2> ...]

`split`: a, b and c are three independent pictures (passes). Each is brought to the light of a by one gain. The fine part is the
luminance less its blur of 1 px (the finish lane's measure); two coarser parts are taken as well. In blocks of 32 px:

    temporal     variance of (a - b) / 2      what differs between two captures: noise that averages
    common       covariance of a and b        what both show at the same place: the animal, and a pattern that stays put
    spatial      variance of a                 = temporal + common, what the finish lane's measure sees

A shift of b against a (alignment left over) would read as noise. b, c and the others are laid on a first in tiles of 128 px
(`register`; `noreg` leaves that out). What is left after that is fitted again and its first-order effect taken out: "shift out". The blocks are sorted by light and, within that, by how flat they
are IN PICTURE C, which takes no part in the figures: choosing and measuring on one picture would favour blocks that happen to be quiet.
All figures are standard deviations over the block's light, in per cent, from the mean variance of the group.

A pattern fixed on the sensor lands elsewhere in b, because the camera or the animal moved between the passes. `split` gives the
covariance at the lags in LAGS so that a peak at that offset can be told from the animal's at zero."""
import json
import sys

import cv2
import numpy as np

N = 32
EDGE = 256
FINE = (('fine, under 1 px', 0, 1), ('1 to 2 px', 1, 2), ('2 to 4 px', 2, 4))
CLASSES = ((.05, .15), (.15, .4), (.4, 1), (1, 3), (3, 10), (10, 30))


def blur(y, s):
    return y if s == 0 else cv2.GaussianBlur(y, (0, 0), s, borderType=cv2.BORDER_REFLECT)


def blocks(v):
    H, W = (s // N * N for s in v.shape)
    return v[:H, :W].reshape(H // N, N, W // N, N).transpose(0, 2, 1, 3).reshape(H // N, W // N, N * N)


def cov(p, q):
    """Covariance per block, means taken out."""
    p, q = blocks(p), blocks(q)
    return (p * q).mean(2, dtype=np.float64) - p.mean(2, dtype=np.float64) * q.mean(2, dtype=np.float64)


def rsd(p):
    b = blocks(p)
    return 1.4826 * np.median(np.abs(b - np.median(b, 2, keepdims=True)), 2)


def med(y):
    return np.median(blocks(y), 2)


def gain(a, b, m=None):
    ma, mb = med(a), med(b)
    k = (ma > np.percentile(ma, 60)) & (mb > 0)
    return float(np.median(ma[k] / mb[k]))


def unshift(a, b, tile=128, most=1.):
    """b's difference from a that a small shift per tile explains, from the part between 1.5 and 6 px; (dx, dy) per tile."""
    s = blur((a + b) / 2, .7)
    gx, gy = cv2.Sobel(s, cv2.CV_32F, 1, 0, ksize=3, scale=1 / 8), cv2.Sobel(s, cv2.CV_32F, 0, 1, ksize=3, scale=1 / 8)

    def coarse(v):
        return blur(v, 1.5) - blur(v, 6)
    d, X, Y = coarse(b - a), coarse(gx), coarse(gy)

    def ts(v):
        H, W = (n // tile * tile for n in v.shape)
        return v[:H, :W].reshape(H // tile, tile, W // tile, tile).sum((1, 3), dtype=np.float64)
    # One loud place must not steer a tile: weights fall with the local light, squared.
    w = 1 / np.maximum(blur(s, 8), 1e-5) ** 2
    A, B, C, U, V = ts(w * X * X), ts(w * X * Y), ts(w * Y * Y), ts(w * X * d), ts(w * Y * d)
    D = np.maximum(A * C - B * B, 1e-30)
    dx, dy = (C * U - B * V) / D, (A * V - B * U) / D
    dx, dy = np.clip(dx, -most, most).astype(np.float32), np.clip(dy, -most, most).astype(np.float32)
    big = (a.shape[1], a.shape[0])
    ex = np.zeros_like(a)
    H, W = dx.shape[0] * tile, dx.shape[1] * tile
    ex[:H, :W] = np.kron(dx, np.ones((tile, tile), np.float32)) * gx[:H, :W] + np.kron(dy, np.ones((tile, tile), np.float32)) * gy[:H, :W]
    del big
    return ex, dx, dy


def register(a, b, tile=128, pad=32, rounds=3):
    """b laid on a, tile by tile. The shift is a phase ramp on a window of tile + 2 pad: it moves noise without lowering it, which any
    short interpolation would. Returns b on a, and the shifts (dx, dy): b shows at x what a shows at x + dx."""
    H, W = (n // tile for n in a.shape)
    X, Y = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    P = np.pad(b, pad, mode='reflect')
    n = tile + 2 * pad
    f = np.fft.fftfreq(n)
    out = b.copy()
    for _ in range(rounds):
        _, dx, dy = unshift(a, out, tile, 3.)
        # A tile with no texture has no shift of its own to give: it takes the middle value of the tiles round it.
        X, Y = cv2.medianBlur(X + dx, 3), cv2.medianBlur(Y + dy, 3)
        for i in range(H):
            w = np.stack([P[i * tile:i * tile + n, j * tile:j * tile + n] for j in range(W)])
            F = np.fft.fft2(w)
            F *= np.exp(-2j * np.pi * (f[None, None, :] * X[i][:, None, None] + f[None, :, None] * Y[i][:, None, None]))
            v = np.fft.ifft2(F).real[:, pad:-pad, pad:-pad].astype(np.float32)
            out[i * tile:(i + 1) * tile, :W * tile] = v.transpose(1, 0, 2).reshape(tile, W * tile)
    return out, X, Y


def inside(shape):
    ok = np.zeros((shape[0] // N, shape[1] // N), bool)
    e = EDGE // N
    ok[e:-e, e:-e] = True
    return ok


def classes(m, nits):
    """Open ground (dark, in big regions) and the light classes, by block."""
    if nits is None:
        v = m
    else:
        v = np.interp(np.log(np.maximum(m, 1e-9)), nits['log_light'], nits['nits'])
    low = np.percentile(m, 10)
    d = ((m > 0) & (m <= 2 * low)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(d, connectivity=4)
    g = np.isin(lab, [i for i in range(1, n) if st[i, 4] >= .002 * m.size])
    core = cv2.erode(g.astype(np.uint8), np.ones((3, 3), np.uint8), borderValue=1) > 0
    out = {'open ground': core}
    for lo, hi in CLASSES:
        out['%g to %g nits' % (lo, hi)] = ~g & (v >= lo) & (v < hi)
    return out


def level(m, cl, ok):
    """Open ground: some blocks have hardly any light, so all of it is measured against its median light."""
    m = m.copy()
    k = cl['open ground']
    if (k & ok).any():
        m[k] = np.median(m[k & ok])
    return m


def groups(k, flat):
    """Within a class: the flattest tenth, the next, the middle, all but the loudest fiftieth; by the third picture."""
    f = np.where(k, flat, np.nan)
    p = np.nanpercentile(f, (10, 25, 40, 60, 98))
    return {'flattest tenth': k & (flat <= p[0]), 'next to a quarter': k & (flat > p[0]) & (flat <= p[1]),
            'middle fifth': k & (flat > p[2]) & (flat <= p[3]), 'all but the loudest 2 %': k & (flat <= p[4])}


def pct(v, k, m):
    """Mean of variance over light squared, as a signed standard deviation in per cent."""
    if not k.any():
        return None
    x = float((v[k] / m[k] ** 2).mean())
    return round(100 * np.sign(x) * abs(x) ** .5, 2)


def split(a, b, c, extra, nits, lags=(), truth=None, reg=True, keep=None):
    gb, gc = gain(a, b), gain(a, c)
    b, c = b * gb, c * gc
    where = {}
    if reg:
        b, *where['b'] = register(a, b)
        c, *where['c'] = register(a, c)
    m = med((a + b + c) / 3)
    ok = inside(a.shape) & (m > 0)
    ex, dx, dy = unshift(a, b)
    out = {'gain to a': [gb, gc], 'shift of b left in 128 px tiles, px, median and 90th': [
        round(float(np.median(np.hypot(dx, dy))), 3), round(float(np.percentile(np.hypot(dx, dy), 90)), 3)]}
    more = {k: v * gain(a, v) for k, v in extra.items()}
    if reg:
        for k in more:
            more[k], *where[k] = register(a, more[k])
        out['laid on a by, px: median, 90th'] = {k: [round(float(np.percentile(np.hypot(*v), q)), 3) for q in (50, 90)] for k, v in where.items()}
        if keep is not None:
            keep.update(where)
    out['gain to a, others'] = {k: gain(a, v) for k, v in extra.items()}
    cl = classes(m, nits)
    m = level(m, cl, ok)
    for name, lo, hi in FINE:
        def part(v):
            return blur(v, lo) - blur(v, hi)
        A, B, C, E = part(a), part(b), part(c), part(ex)
        flat = rsd(C) / np.maximum(m, 1e-9)
        q = {'spatial a': cov(A, A), 'spatial b': cov(B, B), 'temporal': cov(A - B, A - B) / 2,
             'temporal, shift out': cov(A - B + E, A - B + E) / 2, 'common a b': cov(A, B)}
        M = (A + B + C) / 3
        q['spatial, mean of a b c'] = cov(M, M)
        r = {'spatial a': rsd(A), 'temporal': rsd(A - B) / 2 ** .5, 'spatial, mean of a b c': rsd(M)}
        for k, v in more.items():
            V = part(v)
            q['spatial ' + k] = cov(V, V)
            q['common of a and ' + k] = cov(A, V)
            r['spatial ' + k] = rsd(V)
        for k, v in (truth or {}).items():
            q['planted ' + k] = cov(part(v), part(v))
        for (u, v) in lags:
            q['common, b moved by (%d, %d)' % (u, v)] = cov(A, np.roll(B, (v, u), (0, 1)))
        rec = {}
        for cn, k in cl.items():
            k = k & ok
            if k.sum() < 60:
                continue
            for gn, g in groups(k, flat).items():
                rec.setdefault(cn, {})[gn] = {'blocks': int(g.sum()), **{n: pct(v, g, m) for n, v in q.items()},
                                              'robust': {n: round(100 * float(np.median(v[g] / m[g])), 2) for n, v in r.items()}}
        out[name] = rec
    return out


def pair(maps, cls, nits):
    """Temporal noise of several pairs, blocks and flatness from one picture that is in none of them."""
    m0 = med(cls)
    ok = inside(cls.shape) & (m0 > 0)
    cl, out = classes(m0, nits), {}
    m0 = level(m0, cl, ok)
    for name, lo, hi in FINE[:2]:
        flat = rsd(blur(cls, lo) - blur(cls, hi)) / np.maximum(m0, 1e-9)
        for pn, (fa, fb) in maps.items():
            a, b = np.load(fa), np.load(fb)
            b = b * gain(a, b)
            b, sx, sy = register(a, b)
            if lo == 0:
                print(pn, 'laid on each other by, px: median %.3f, 90th %.3f' % tuple(np.percentile(np.hypot(sx, sy), (50, 90))))
            m = med((a + b) / 2)
            m = level(m, cl, ok & (m > 0))
            ex, dx, dy = unshift(a, b)
            A, B, E = (blur(v, lo) - blur(v, hi) for v in (a, b, ex))
            q = {'spatial': (cov(A, A) + cov(B, B)) / 2, 'temporal': cov(A - B, A - B) / 2, 'temporal, shift out': cov(A - B + E, A - B + E) / 2, 'common': cov(A, B)}
            r = {'spatial': rsd(A), 'temporal': rsd(A - B) / 2 ** .5, 'mean of both': rsd((A + B) / 2)}
            for cn, k in cl.items():
                k = k & ok & (m > 0)
                if k.sum() < 60:
                    continue
                for gn, g in groups(k, flat).items():
                    out.setdefault(name, {}).setdefault(cn, {}).setdefault(gn, {})[pn] = {
                        'blocks': int(g.sum()), **{n: pct(v, g, m) for n, v in q.items()}, 'light': float(np.median(m[g])),
                        'robust': {n: round(100 * float(np.median(v[g] / m[g])), 2) for n, v in r.items()}}
    return out


def table(rec, band, group, keys):
    print('\n%s, %s: %% of the light' % (band, group))
    print('  %-16s %7s ' % ('', 'blocks') + ' '.join('%22s' % k[-22:] for k in keys))
    for cn, g in rec[band].items():
        r = g[group]
        print('  %-16s %7d ' % (cn, r['blocks']) + ' '.join('%22s' % r.get(k, '') for k in keys))


def control(u, out, nits):
    """The scene is the real union picture. Planted: noise in every pass, a pattern that stays, a pattern that moves by (2, -1)."""
    rng = np.random.default_rng(20261222)
    light = np.maximum(blur(u, 4), 1e-6)

    def field(sd):
        n = blur(rng.standard_normal(u.shape).astype(np.float32), .6)
        return n / n.std() * sd * light
    zero = np.zeros_like(u)
    res = {}
    for name, sn, sf, moved in (('noise 6 %', .06, 0, 0), ('fixed pattern 6 %, stays', 0, .06, 0), ('noise 6 %, fixed 4 %', .06, .04, 0),
                                ('noise 6 %, fixed 4 % moved (2, -1)', .06, .04, 1), ('nothing', 0, 0, 0), ('b shifted by 0.2 px', 0, 0, 2)):
        F = field(sf) if sf else zero
        n = [field(sn) if sn else zero for _ in range(3)]
        G = np.roll(F, (-1, 2), (0, 1)) if moved else F
        v = cv2.warpAffine(u, np.float32([[1, 0, .2], [0, 1, 0]]), u.shape[::-1], flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT) if moved == 2 else u
        a, b, c = u + n[0] + F, (v + n[1] + G) / 1.034, (u + n[2] + (np.roll(F, (3, -3), (0, 1)) if moved else F)) / 1.057
        s = split(a, b, c, {}, nits, lags=((2, -1), (-2, 1)) if moved == 1 else (), truth={'noise': n[0], 'fixed': F, 'scene': u})
        res[name] = s
        print('\n==', name, '| gain read', [round(x, 4) for x in s['gain to a']], '| shift read', s['shift of b left in 128 px tiles, px, median and 90th'])
        for g in ('flattest tenth', 'middle fifth'):
            table(s, FINE[0][0], g, ['planted scene', 'planted noise', 'planted fixed', 'spatial a', 'temporal', 'temporal, shift out', 'common a b']
                  + ['common, b moved by (%d, %d)' % t for t in (((2, -1), (-2, 1)) if moved == 1 else ())])
    json.dump(res, open(out, 'w', newline='\n'), indent=1)


def lum(path):
    if path.endswith('.avif'):
        import imagecodecs
        m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
        p = (np.arange(1024) / 1023.) ** (1 / m2)
        lut = (10000 * (np.maximum(p - c1, 0) / (c2 - c3 * p)) ** (1 / m1)).astype(np.float32)
        return lut[imagecodecs.avif_decode(open(path, 'rb').read())] @ np.array([.2627, .6780, .0593], np.float32)
    import tifffile
    return tifffile.imread(path)[..., :3].astype(np.float32) @ np.array([.2126, .7152, .0722], np.float32)


if __name__ == '__main__':
    cv2.setNumThreads(6)
    v, a = sys.argv[1], sys.argv[2:]
    if v == 'lum':
        np.save(a[0], lum(a[1]))
    elif v == 'nits':
        x, y = med(np.load(a[1])), med(np.load(a[2]))
        k = inside((x.shape[0] * N, x.shape[1] * N)) & (x > 0) & (y > 0)
        lx, q = np.log(x[k]), np.quantile(np.log(x[k]), np.linspace(.002, .998, 60))
        i = np.digitize(lx, q)
        cx = [float(np.median(lx[i == j])) for j in range(1, 60)]
        cy = np.maximum.accumulate([float(np.median(y[k][i == j])) for j in range(1, 60)]).tolist()
        spread = np.std(np.log(y[k]) - np.interp(lx, cx, np.log(cy)))
        json.dump({'log_light': cx, 'nits': cy, 'spread_log': float(spread)}, open(a[0], 'w'), indent=1)
        print('spread of nits at one light (natural log):', round(float(spread), 3))
        for t in (.05, .15, .4, 1, 3, 10, 30):
            print('  %5.2f nits at light %.6f' % (t, np.exp(np.interp(t, cy, cx))))
    elif v == 'control':
        control(np.load(a[0]), a[1], json.load(open(a[2])))
    elif v == 'split':
        nits = None if a[1] == '-' else json.load(open(a[1]))
        extra = dict(s.split('=', 1) for s in a[5:] if not s.startswith('lag=') and s != 'noreg')
        lags = [tuple(int(t) for t in s[4:].split(',')) for s in a[5:] if s.startswith('lag=')]
        keep = {}
        r = split(*(np.load(f) for f in a[2:5]), {k: np.load(f) for k, f in extra.items()}, nits, lags, None, 'noreg' not in a, keep)
        np.savez(a[0].replace('.json', '-shifts.npz'), **{k + s: v[i] for k, v in keep.items() for i, s in enumerate(('_dx', '_dy'))})
        json.dump(r, open(a[0], 'w', newline='\n'), indent=1)
        print({k: v for k, v in r.items() if k not in [f[0] for f in FINE]})
        keys = ['spatial a', 'temporal', 'temporal, shift out', 'common a b', 'spatial, mean of a b c'] + ['spatial ' + k for k in extra]
        for band in (FINE[0][0], FINE[1][0]):
            for g in ('flattest tenth', 'middle fifth', 'all but the loudest 2 %'):
                table(r, band, g, keys + ['common, b moved by (%d, %d)' % t for t in lags])
    elif v == 'pair':
        nits = None if a[1] == '-' else json.load(open(a[1]))
        maps = {}
        for s in a[3:]:
            n, f = s.split('=', 1)
            maps[n] = f.split(',')
        r = pair(maps, np.load(a[2]), nits)
        json.dump(r, open(a[0], 'w', newline='\n'), indent=1)
        for band, rb in r.items():
            for g in ('flattest tenth', 'middle fifth', 'all but the loudest 2 %'):
                print('\n%s, %s: temporal (shift out) / common / spatial, %% of the light' % (band, g))
                for cn, gr in rb.items():
                    print('  %-16s' % cn + '  '.join('%s robust %.2f of %.2f |' % (p, t['robust']['temporal'], t['robust']['spatial']) for p, t in gr[g].items()))
                    print('  %-16s' % '' + '  '.join('%s %.2f (%.2f) / %.2f / %.2f' % (p, t['temporal'], t['temporal, shift out'], t['common'], t['spatial']) for p, t in gr[g].items()))

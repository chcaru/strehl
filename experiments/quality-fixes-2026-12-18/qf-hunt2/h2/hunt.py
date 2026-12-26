"""h2: the four tests of measure.md over whole pictures. Upright px of the master everywhere.

    python hunt.py run CASE ...        prints the counts, writes CASE.json (places) to the scratch folder
    python hunt.py control CASE        the planted and the clean controls of measure.md

CASE  final-beetle final-scarab final-second    the chosen pictures
      key-dragonfly key-lanternfly key-scarab key-beetle key-crossed    Develop with its key, against the same without
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'scripts'))
sys.path.insert(0, str(HERE.parents[1] / 'qf-groundkey'))
import mat                                    # noqa: E402  first: it sets the threads
import cv2                                    # noqa: E402
import numpy as np                            # noqa: E402
import common as K                            # noqa: E402
import outline as KO                          # noqa: E402

OUT = pathlib.Path('G:/strehl-work/qf-hunt2/h2')
H, W = 9504, 6336
KEYNAME = {'beetle': 'sternocera', 'second': 'night'}
cv2.setNumThreads(4)
FIRST = False                                 # True: test A as first written
up = lambda a: np.ascontiguousarray(np.rot90(a, 1))
el = lambda d: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))


def name(case):
    s = case.split('-', 1)[1]
    return KEYNAME.get(s, s)


def lum(case):
    return up(np.load(K.W / 'prep' / (name(case) + '-y.npy'), mmap_mode='r'))


def structure(case):
    n = name(case)
    p = OUT / (n + '-st.npy')
    if not p.exists():
        np.save(p, KO.structure(n).astype('f4'))
    return up(np.load(p))


def top_final(s):
    """The chosen picture's brightest channel as 8 bit codes, in the master's frame, and where it has a px at all."""
    fx, fy = mat.frame(s)
    h, w = mat.final_shape(s)
    t, ok = np.zeros((H, W), np.uint8), np.zeros((H, W), bool)
    for y in range(0, h, 512):
        a = K.code(mat.final(s, 0, y, w, 512).max(-1))
        Y0, Y1, X0, X1 = max(y + fy, 0), min(y + fy + a.shape[0], H), max(fx, 0), min(fx + w, W)
        if Y1 > Y0:
            t[Y0:Y1, X0:X1] = a[Y0 - y - fy:Y1 - y - fy, X0 - fx:X1 - fx]
            ok[Y0:Y1, X0:X1] = True
    return t, ok


def tone(y, t, inside):
    """The middle code that the picture gives to master light of the same amount, 64 steps."""
    a, b = np.log(np.maximum(y[inside][::11], 1e-6)), t[inside][::11]
    k = b > 2
    e = np.quantile(a[k], np.linspace(0, 1, 65))
    i = np.clip(np.searchsorted(e, a[k]) - 1, 0, 63)
    m = np.array([np.median(b[k][i == j]) for j in range(64)])
    m = np.maximum.accumulate(m)
    c = (e[1:] + e[:-1]) / 2
    lo = np.exp(c[0])
    return lambda v: np.where(v < lo, m[0] * np.maximum(v, 0) / lo, np.interp(np.log(np.maximum(v, 1e-6)), c, m)).astype(np.float32)


def load(case):
    y, st = lum(case), structure(case)
    big = st >= 12
    shut = cv2.morphologyEx(big.astype(np.uint8), cv2.MORPH_CLOSE, el(3))
    _, lab, s, _ = cv2.connectedComponentsWithStats(shut, connectivity=8)
    ok = s[:, 4] >= 400
    ok[0] = False
    joined = ok[lab]
    if case.startswith('final'):
        t, valid = top_final(case.split('-')[1])
        body = cv2.erode(cv2.morphologyEx(joined.astype(np.uint8), cv2.MORPH_CLOSE, el(9)), el(7))
        f = tone(y, t, K.up(body, 4) > 0)
        e = np.empty_like(t)
        for a in range(0, H, 528):
            e[a:a + 528] = np.clip(f(y[a:a + 528]), 0, 255)
    else:
        t, e = (up(K.top(name(case), arm)) for arm in ('on', 'off'))
        t, e = K.code(t), K.code(e)
        valid = np.ones((H, W), bool)
    skip = None
    if case.startswith('key'):                             # inside the line of qf-groundkey: counted there already
        q = up(np.load(K.W / 'prep' / (name(case) + '-animal.npy')))
        q = q if q.shape == (H, W) else K.up(q, H // q.shape[0])
        skip = cv2.erode(q.astype(np.uint8), el(25))
    return dict(y=y, st=st, joined=joined, t=t, e=e, valid=valid, skip=skip)


def cells(a, f):
    return f(f(a.reshape(H // 4, 4, W // 4, 4), 3), 1)


def places(m, w, least, scale=1, conn=8, by='weight'):
    """Touching px of m are one place: x, y of its middle, size, score (the sum of w)."""
    n, lab, st, ce = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=conn)
    i = np.flatnonzero(m)
    s = np.bincount(lab.ravel()[i], np.asarray(w).ravel()[i], n)
    r = [dict(x=int(ce[i, 0] * scale + scale / 2), y=int(ce[i, 1] * scale + scale / 2), px=int(st[i, 4]) * scale**2, w=int(st[i, 2]) * scale, h=int(st[i, 3]) * scale,
              score=round(float(s[i]), 1), i=int(i)) for i in np.flatnonzero(st[:, 4] * scale**2 >= least) if i]
    r = sorted(r, key=lambda q: -q['score'])
    for q in r[:60]:                                                          # the middle can lie outside a bent place: its densest px instead
        i = q.pop('i')
        x0, y0, w0, h0, _ = st[i]
        a = (lab[y0:y0 + h0, x0:x0 + w0] == i).astype('f4')
        u = np.unravel_index(np.argmax(cv2.blur(a, (max(3, 96 // scale),) * 2, borderType=cv2.BORDER_CONSTANT) * a), a.shape)
        q['x'], q['y'] = int((x0 + u[1]) * scale + scale // 2), int((y0 + u[0]) * scale + scale // 2)
    for q in r[60:]:
        q.pop('i')
    return r


def test_a(d):
    dark = cells(d['t'], np.max) <= 2
    e = cells(cv2.blur(d['e'], (3, 3)), np.max).astype('f4')
    if not FIRST:                                          # the two later conditions of measure.md
        lit = (d['joined'] & ~dark).astype('f4')
        f = lambda a: cv2.boxFilter(a * lit, -1, (65, 65), normalize=False)
        e = np.where(f(lit) > 50, e * f(cells(d['t'].astype('f4'), np.mean)) / np.maximum(f(cells(d['e'].astype('f4'), np.mean)), 1), e)
        dark &= e >= .5 * cv2.dilate(e.astype('f4'), el(7))
    m = d['joined'] & (d['st'] >= 12) & dark & (e >= 12) & cells(d['valid'], np.min)
    if d['skip'] is not None:
        m &= ~(cells(d['skip'], np.max) > 0)
    return places(m, m * e, 96, 4), m


def test_b(d):
    m = np.zeros((H, W), np.uint8)
    f = lambda a: cv2.boxFilter(np.asarray(a, 'f4'), -1, (9, 9), normalize=False)
    for a in range(0, H, 792):                                                # strips, 8 px more on each side
        p, q = max(a - 8, 0), min(a + 800, H)
        t, y = d['t'][p:q], np.maximum(d['y'][p:q], 0)
        b, l = (t <= 2) & d['valid'][p:q], t >= 16
        nb, nl = f(b), f(l)
        near = (nb >= 10) & (nl >= 10)
        ratio = np.zeros_like(y)
        np.divide(f(np.where(l, y, 0)) * nb, np.maximum(f(np.where(b, y, 0)) * nl, 1e-9), out=ratio, where=near)
        k = near & (ratio < 1.5) & (f(np.where(b, d['e'][p:q], 0)) / np.maximum(nb, 1) >= 12)
        m[a:a + 792] = k[a - p:a - p + 792]
    if d['skip'] is not None:
        m &= d['skip'] == 0
    return places(m, m, 30), m


def test_c(d):
    calm = cv2.dilate((d['st'] >= 6).astype(np.uint8), el(3)) == 0            # 4 px cells: none within one cell and a half
    black = (d['t'] <= 2) & d['valid']
    black = cv2.morphologyEx(black.astype(np.uint8), cv2.MORPH_OPEN, el(5))
    near = cv2.distanceTransform(1 - black, cv2.DIST_L2, 3) < 40
    m = (d['t'] >= 5) & (K.up(calm.astype(np.uint8), 4) > 0) & near
    return places(m, d['t'], 400), m


def open_ground(d):
    far = cv2.distanceTransform(1 - d['joined'].astype(np.uint8), cv2.DIST_L2, 5) > 25
    body = cv2.morphologyEx(d['joined'].astype(np.uint8), cv2.MORPH_CLOSE, el(31))
    n, lab, st, _ = cv2.connectedComponentsWithStats((far & (body == 0)).astype(np.uint8), connectivity=4)
    ok = st[:, 4] > 20000                                                     # over 0.3 Mpx: open, no wing cell and no patch of skin
    ok[0] = False
    return ok[lab]


def test_d(d, seed=1):
    g = open_ground(d)
    G = K.up(g.astype(np.uint8), 4) > 0
    G &= d['valid']
    t = d['t'][G]
    lit = places(G & (d['t'] >= 1), d['t'], 1)
    y = np.where(np.isfinite(d['y']), d['y'], 0)[:H // 32 * 32, :W // 32 * 32].reshape(H // 32, 32, W // 32, 32).mean((1, 3))
    q = g[:H // 32 * 8, :W // 32 * 8].reshape(H // 32, 8, W // 32, 8).min((1, 3)) > 0
    steps = {}
    for ax in (0, 1):
        a, k = (y, q) if ax == 0 else (y.T, q.T)
        k4 = k[:-3] & k[1:-2] & k[2:-1] & k[3:]
        s = (a[2:-1] - a[1:-2]) - ((a[1:-2] - a[:-3]) + (a[3:] - a[2:-1])) / 2
        run = lambda v: np.cumsum(np.pad(v, ((0, 0), (1, 0))), 1)
        n = run(k4.astype('f8'))
        c = run(np.where(k4, s, 0))
        full = n[:, 16:] - n[:, :-16] == 16
        m = (c[:, 16:] - c[:, :-16])[full] / 16
        if m.size < 50:
            steps['across y' if ax == 0 else 'across x'] = 'too little ground'
            continue
        rng = np.random.default_rng(seed)
        r = 1.4826 * np.median(np.abs(rng.choice(m, 200)))
        i, j = np.nonzero(full)
        o = np.argsort(-np.abs(m))[:3]
        steps['across y' if ax == 0 else 'across x'] = dict(
            over6=int((np.abs(m) / r > 6).sum()), of=int(m.size),
            worst=[(int((j[u] + 8) * 32 if ax == 0 else (i[u] + 2) * 32), int((i[u] + 2) * 32 if ax == 0 else (j[u] + 8) * 32), round(float(m[u] / r), 1), round(float(m[u] * 14848), 3)) for u in o])
    return dict(ground_px=int(G.sum()), not_zero=round(100 * float((t > 0).mean()), 4), highest=int(t.max()) if t.size else 0, pieces=len(lit), biggest=lit[:6],
                ground_dn=round(float(np.median(y[q])) * 14848, 2) if q.any() else None, steps=steps)


TESTS = dict(A=test_a, B=test_b, C=test_c)


def run(case):
    d = load(case)
    body = int(16 * cv2.morphologyEx(d['joined'].astype(np.uint8), cv2.MORPH_CLOSE, el(9)).sum())
    o = dict(case=case, animal_px=body)
    for k, f in TESTS.items():
        p, _ = f(d)
        o[k] = p[:400]
        o[k + '_count'], o[k + '_px'] = len(p), sum(q['px'] for q in p)
        print(case, k, 'places', len(p), 'px', o[k + '_px'], 'share of the animal %.4f %%' % (100 * o[k + '_px'] / body), flush=True)
    o['D'] = test_d(d)
    print(case, 'D', json.dumps(o['D']), flush=True)
    (OUT / (case + '.json')).write_text(json.dumps(o))


def hit(p, at, r=30):
    return sum(any(abs(q['x'] - x) < q['w'] / 2 + r and abs(q['y'] - y) < q['h'] / 2 + r for q in p) for x, y in at)


def control(case):
    """Planted on a perfect cut of the same picture, so that nothing but the plants can be found."""
    d = load(case)
    d['skip'] = None
    rng = np.random.default_rng(7)
    solid = K.up(cv2.morphologyEx(cv2.dilate(d['joined'].astype(np.uint8), el(3)), cv2.MORPH_CLOSE, el(9)), 4)
    _, lab, st, _ = cv2.connectedComponentsWithStats(1 - solid, connectivity=4)
    ok = st[:, 4] > 20000
    ok[0] = False
    ground = ok[lab]
    del lab
    clean = np.where(ground, 0, np.maximum(d['e'], 3)).astype(np.uint8)
    d['t'] = clean
    for k, f in TESTS.items():
        p = f(d)[0]
        print(case, 'clean', k, 'places', len(p), 'px', sum(q['px'] for q in p), flush=True)
    base = {k: f(d)[0] for k, f in TESTS.items()}
    edge = cv2.dilate(ground.astype(np.uint8), el(13)) & (~ground).astype(np.uint8)

    def pick(m, n=30, apart=120):
        ys, xs = np.nonzero(m[60:-60, 60:-60])
        got = []
        for i in rng.permutation(len(xs))[:200000]:
            p = (int(xs[i]) + 60, int(ys[i]) + 60)
            if all(abs(p[0] - a) + abs(p[1] - b) > apart for a, b in got):
                got.append(p)
                if len(got) == n:
                    break
        return got

    def disc(t, at, r, v=0, half=None):
        for i, (x, y) in enumerate(at):
            j, k = np.ogrid[-r:r + 1, -r:r + 1]
            m = j * j + k * k <= r * r
            if half:
                m &= (k * half[i][0] + j * half[i][1]) >= 0
            q = t[y - r:y + r + 1, x - r:x + r + 1]
            q[m] = np.maximum(q[m], v) if v else 0
        return t
    good = K.up((d['joined'] & (d['st'] >= 14)).astype(np.uint8), 4).astype(bool) & (cv2.blur(d['e'], (9, 9)) >= 20) & (edge > 0)
    at = pick(good)
    d['t'] = disc(clean.copy(), at, 12)
    print(case, 'planted A', len(at), 'found', hit(test_a(d)[0], at), flush=True)
    c = cells(cv2.blur(d['e'], (3, 3)), np.max).astype('f4')                  # and things of their own cut whole: a hair's tip, a crumb
    own = d['joined'] & (d['st'] >= 14) & (c >= 20) & (c >= .95 * cv2.dilate(c, el(9))) & (cv2.dilate(cells(ground, np.max).astype(np.uint8), el(15)) > 0)
    at = pick(K.up(own.astype(np.uint8), 4) > 0)
    d['t'] = disc(clean.copy(), at, 16)
    print(case, 'planted A, the lightest thing of its place cut', len(at), 'found', hit(test_a(d)[0], at), flush=True)
    off = pick(ground & (cv2.blur(ground.astype('f4'), (41, 41)) > .999))
    d['t'] = disc(clean.copy(), off, 12)
    print(case, 'planted A on ground', len(off), 'found', hit(test_a(d)[0], off), flush=True)
    skin = (cv2.blur((d['e'] >= 24).astype('f4'), (49, 49)) > .97) & (cv2.dilate(ground.astype(np.uint8), el(121)) > 0)
    at = pick(skin)
    d['t'] = disc(clean.copy(), at, 24, half=[(np.cos(a), np.sin(a)) for a in rng.uniform(0, 6.28, len(at))])
    print(case, 'planted B', len(at), 'found', hit(test_b(d)[0], at), 'cut on the true edge', len(base['B']), flush=True)
    at = pick(cv2.dilate(edge, el(81)).astype(bool) & (cv2.blur(ground.astype('f4'), (41, 41)) > .999))
    d['t'] = disc(clean.copy(), at, 20, 9)
    found = hit([q for q in test_c(d)[0] if q not in base['C']], at)
    print(case, 'planted C', len(at), 'found', found, flush=True)
    # D: steps in the master's ground
    d['t'] = clean
    g = open_ground(d)
    q = g[:H // 32 * 8, :W // 32 * 8].reshape(H // 32, 8, W // 32, 8).min((1, 3)) > 0
    y = d['y'][:H // 32 * 32, :W // 32 * 32].reshape(H // 32, 32, W // 32, 32).mean((1, 3))
    s = np.diff(y, axis=0)[q[1:] & q[:-1]]
    size = 1.5 * 1.4826 * np.median(np.abs(s - np.median(s))) / 2**.5
    before = test_d(d)['steps']
    fit = np.argwhere(cv2.erode(q.astype(np.uint8), np.ones((9, 19), np.uint8), borderValue=0))
    n, found = 0, 0
    for i in rng.permutation(len(fit))[:10]:
        r, c = fit[i] * 32
        keep = d['y'][r:r + 128, c - 256:c + 256].copy()
        d['y'][r:r + 128, c - 256:c + 256] += size
        a = test_d(d)['steps']['across y']
        found += a['over6'] > before['across y']['over6']
        n += 1
        d['y'][r:r + 128, c - 256:c + 256] = keep
    print(case, 'planted D', n, 'found', found, 'step %.3f DN' % (size * 14848), 'before', json.dumps(before), flush=True)


if __name__ == '__main__':
    mat.guard()
    for c in sys.argv[2:]:
        (control if sys.argv[1] == 'control' else run)(c)

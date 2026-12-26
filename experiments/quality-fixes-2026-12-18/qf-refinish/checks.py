"""The checks of qf-refinish: each one must fail on the old picture and pass on the new. python checks.py fill|things|glow|rims|hairs|diff

Every measure reads the same master for old and new, and prints the named places first, then the whole picture. ROOT holds base/ (the scripts and what
they wrote, run again unmodified: the chosen pictures to the px) and new/ (the mended ones)."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
import json, cv2, numpy as np, tifffile
ROOT = 'G:/strehl-work/qf-refinish/'; FIN = 'G:/strehl-work/finals-2026-12-2'; DN = 14848.; cv2.setNumThreads(4); H, W = 9504, 6336
sys.path.insert(0, ROOT + 'new/beetle/code'); B = lambda k: ROOT + k + '/beetle/m/hits/'; S = lambda k: ROOT + k + '/scarab-hits/'; C = {'base': 'G:/strehl-work/agent-develop-cyphogastra/m/floor/', 'new': ROOT + 'new/second/m/floor/'}
disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2); g = lambda x, s: cv2.GaussianBlur(x.astype(np.float32), (0, 0), s)
say = lambda name, a, b, ok: print('%-74s old %9s  new %9s  %s' % (name, a, b, 'PASS' if ok else 'FAIL'))


def oklab(c):
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); l = np.cbrt(np.maximum(c @ np.array([[.4122214708, .2119034982, .0883024619], [.5363325363, .6806995451, .2817188376], [.0514459929, .1073969566, .6299787005]]), 0))
    return (l @ np.array([[.2104542553, 1.9779984951, .0259040371], [.7936177850, -2.4285922050, .7827717662], [-.0040720468, .4505937099, -.8086757660]])) * [100, 100, 100]


def pieces(pic, mask, keep=None):
    """the hunters' own measure (qf-hunt2/h1/patches.py), on any picture and any mask: a cover is seen as cut out if the step across its outline and its colour
    against the skin 3 to 8 px round it are both over the 95th part in a hundred of the same outline laid on skin where nothing was covered, and it is light enough to see"""
    from hand import F
    rng = np.random.default_rng(1); rows = []
    for f, p in enumerate(F):
        p = np.array(p); (x0, y0), (x1, y1) = p.min(0) - 20, p.max(0) + 20; v = oklab(np.asarray(pic[y0:y1, x0:x1]).astype(np.float64) / 65535); q = mask[y0:y1, x0:x1]; inside = cv2.fillPoly(np.zeros_like(q), [p.astype(np.int32) - [x0, y0]], 1); n, tag, st, _ = cv2.connectedComponentsWithStats(q * inside, connectivity=8); h_, w_ = q.shape
        def step(M, y, x):
            h, w = M.shape; u = v[y:y + h, x:x + w]; i, j = np.nonzero(M - cv2.erode(M, np.ones((3, 3), np.uint8))); d = []
            for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)): k = M[i + di, j + dj] == 0; d.append(np.linalg.norm(u[i[k], j[k]] - u[i[k] + di, j[k] + dj], axis=1))
            r = (cv2.dilate(M, np.ones((17, 17), np.uint8)) - cv2.dilate(M, np.ones((7, 7), np.uint8))) > 0; return np.median(np.concatenate(d)), np.hypot(*(np.median(u[M > 0], 0) - np.median(u[r], 0))[1:]), u[M > 0][:, 0].max()
        for k in range(1, n):
            a, b, w, h, size = st[k]
            if size < 12 or a < 12 or b < 12 or a + w > w_ - 12 or b + h > h_ - 12: continue
            M = np.pad((tag[b:b + h, a:a + w] == k).astype(np.uint8), 10); real = step(M, b - 10, a - 10); ctl = []
            for _ in range(60):
                y, x = rng.integers(0, h_ - M.shape[0]), rng.integers(0, w_ - M.shape[1])
                if inside[y:y + M.shape[0], x:x + M.shape[1]].all() and not (q[y:y + M.shape[0], x:x + M.shape[1]] & cv2.dilate(M, np.ones((5, 5), np.uint8))).any():
                    ctl.append(step(M, y, x))
                    if len(ctl) == 8: break
            if keep is not None: keep.append((y0 + b, x0 + a, tag[b:b + h, a:a + w] == k))
            rows.append((a + x0 + w // 2, b + y0 + h // 2, size, *real, *(np.median(ctl, 0) if ctl else (np.nan,) * 3)))
    return np.array(rows)


def fill():
    pic = {'base': tifffile.memmap(FIN + '4/sternocera-b-deep.tiff', mode='r'), 'new': tifffile.memmap(ROOT + 'new/beetle/look/t1.tiff', mode='r')}; mask = {k: (cv2.imread(B(k) + 'fill.png', 0) > 0).astype(np.uint8) for k in pic}; K = {'base': [], 'new': []}; r = {k: pieces(pic[k], mask[k], K[k]) for k in pic}
    lim, off = np.nanquantile(r['base'][:, 6], .95), np.nanquantile(r['base'][:, 7], .95); bad = {k: r[k][(r[k][:, 3] > lim) & (r[k][:, 4] > off) & (r[k][:, 5] > 35)] for k in r}; print('limits, from bare skin of the old picture: step %.1f, colour %.1f' % (lim, off)); ctl = {k: int(((r[k][:, 6] > lim) & (r[k][:, 7] > off)).sum()) for k in r}
    B_ = {}
    for k in r:
        B_[k] = np.zeros((H, W), bool)
        for z, (y, x, M) in zip(r[k], K[k]):
            if z[3] > lim and z[4] > off and z[5] > 35: B_[k][y:y + M.shape[0], x:x + M.shape[1]] |= M
    cv2.imwrite(B('new') + 'unlike.png', B_['base'].astype(np.uint8) * 255)
    for x, y in ((601, 5337), (5663, 5714), (5664, 5340), (560, 5485), (1095, 4850), (5727, 4923), (593, 5198), (5631, 5695), (4390, 7919)): w = np.s_[y - 20:y + 21, x - 20:x + 21]; a, b = int(B_['base'][w].sum()), int(B_['new'][w].sum()); say('covers of a wrong colour, px of 41 x 41 at %d,%d' % (x, y), a, b, a > 0 and b < .2 * a)
    a, b = bad['base'], bad['new']; say('covers of a wrong colour, whole picture', '%d/%d' % (len(a), len(r['base'])), '%d/%d' % (len(b), len(r['new'])), len(b) < .25 * len(a)); print('   px: %d and %d; the control, bare skin by the same limits: %d and %d' % (a[:, 2].sum(), b[:, 2].sum(), ctl['base'], ctl['new'])); [print('   left: %d,%d  %d px, step %.1f, colour %.1f, light %.0f' % tuple(z[:6])) for z in b[np.argsort(-b[:, 4] * np.sqrt(b[:, 2]))][:14]]
    o = cv2.imread(B('new') + 'round.png', 0) > 0; a, b = (np.load(B(k) + 'clean.npy', mmap_mode='r') for k in ('base', 'new')); ys, xs = np.nonzero(o); same = np.array([np.array_equal(a[y, x], b[y, x]) for y, x in zip(ys, xs)]); say('px brought round from the far side of a box', len(ys), int(same.sum()), len(ys) > 0 and same.sum() == 0)
    print('   farthest source of a new cover: %d px in x or y' % json.load(open(B('new') + 'grains.json'))['reach'])


def mattes():
    """what lay over the old picture: grade.py's matte and the hand's marks (cut-deep); and over the new"""
    return {'base': (np.load(B('new') + 'alpha-old.npy') * (1 - np.load(B('base') + 'cut-deep.npy').astype(np.float32) / 255)).astype(np.uint8), 'new': np.load(B('new') + 'alpha-deep.npy')}


def light(m, y0=0, y1=H):
    return np.asarray(m[y0:y1]).astype(np.float32).max(-1) * DN


def things():
    """a lit thing at the outline is cut where one part of it is shown and the part next to it, no darker, is black"""
    m = np.load(B('base') + 'clean-deep.npy', mmap_mode='r'); L = np.empty((H, W), np.float32)
    for y in range(0, H, 1056): a = max(y - 40, 0); L[y:y + 1056] = g(np.minimum(light(m, a, min(y + 1096, H)), 1500), .8)[y - a:y - a + min(1056, H - y)]
    q = cv2.resize(np.minimum(L, 400), (W // 4, H // 4), interpolation=cv2.INTER_AREA); bg = cv2.resize(g(cv2.morphologyEx(q, cv2.MORPH_OPEN, disc(13)), 2), (W, H)); T = L - bg; peak = g(cv2.dilate(np.minimum(T, 1000), disc(6)), 3); lit = (T > np.maximum(12, .35 * peak)); A = mattes(); cut = {}
    for k in A:
        on, off = (lit & (A[k] > 170)).astype(np.uint8), (lit & (A[k] < 50)).astype(np.uint8); e = cv2.dilate(on, disc(3)) & off; n, lab, st, mid = cv2.connectedComponentsWithStats(cv2.dilate(e, disc(2)), connectivity=8); c = np.bincount(lab.ravel(), e.ravel(), n); keep = c >= 12; keep[0] = False; cut[k] = keep[lab].astype(np.uint8) & e, int(keep.sum())
    for x, y in ((2334, 1630), (1910, 2306), (446, 8156), (463, 8116)): w = np.s_[y - 45:y + 46, x - 45:x + 46]; a, b = (int(cut[k][0][w].sum()) for k in ('base', 'new')); say('a lit thing cut through, px of the cut near %d,%d' % (x, y), a, b, a >= 12 and b == 0)
    for x, y, what in ((474, 6454, 'flake'), (449, 8116, 'glint'), (918, 3970, 'hair')):
        w = np.s_[y - 70:y + 71, x - 70:x + 71]; n, lab, st, mid = cv2.connectedComponentsWithStats((T[w] > .45 * np.minimum(peak[w], 400)).astype(np.uint8) & (T[w] > 8).astype(np.uint8), connectivity=8); k = lab == lab[70 - 8:70 + 9, 70 - 8:70 + 9].max(); a, b = (100. * (A[s][w][k] < 128).mean() for s in ('base', 'new')); say('%s at %d,%d: share of its px that are hidden, %%' % (what, x, y), '%.0f' % a, '%.0f' % b, a > 10 and b < 5)
    say('lit things cut through at the outline, whole picture', cut['base'][1], cut['new'][1], cut['new'][1] < .35 * cut['base'][1])
    n, lab, st, mid = cv2.connectedComponentsWithStats(cv2.dilate(cut['new'][0], disc(4))); print('   still cut:', [tuple(np.round(t).astype(int)) for t in mid[1:25]])


def glow():
    """At the old outline, wherever the light has no edge of its own there (8 px outside still over 40 % of what it is 8 px inside, over 5.5 DN, and falling away
    beyond: under 70 % of that at 24 px): how much of the matte falls within 12 px? 1: a hard cut. New: the same places, the same px"""
    m = np.load(B('base') + 'clean-deep.npy', mmap_mode='r'); r = np.empty((H // 4, W // 4), np.float32)
    for y in range(0, H, 1056): r[y // 4:(y + 1056) // 4] = cv2.resize(np.clip(np.asarray(m[y:y + 1056, :, 0]).astype(np.float32) * DN, -5, 300), (W // 4, 264), interpolation=cv2.INTER_AREA)
    f = g(cv2.dilate(np.abs(g(r, .8) - g(r, 3)), disc(1)), 1.5); r = g(r, 1.2); A = {k: cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 for k, a in mattes().items()}
    b = cv2.morphologyEx((A['base'] > .5).astype(np.uint8), cv2.MORPH_OPEN, disc(4)); sd = g(cv2.distanceTransform(b, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - b, cv2.DIST_L2, 5), 1.5); gx, gy = cv2.Sobel(sd, cv2.CV_32F, 1, 0), cv2.Sobel(sd, cv2.CV_32F, 0, 1); z = np.hypot(gx, gy) + 1e-6; gx, gy = gx / z, gy / z
    Y, X = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32); at = lambda q, d: cv2.remap(q, X + d * gx, Y + d * gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    e = (b > 0) & (cv2.erode(b, disc(1)) == 0) & (at(r, -2.) > 5.5) & (at(r, -2.) > .4 * at(r, 2.)) & (at(r, -2.) < 1.2 * at(r, 2.)) & (at(r, -6.) < .7 * at(r, -2.)) & (f < .15 * r + 1.5); n, lab, st, mid = cv2.connectedComponentsWithStats(cv2.dilate(e.astype(np.uint8), disc(2)), connectivity=8); c = np.bincount(lab.ravel(), e.ravel(), n); c[0] = 0; e &= (c >= 8)[lab]
    D = {k: at(A[k], 1.5) - at(A[k], -1.5) for k in A}
    for x, y in ((6082, 5065), (33, 5891), (564, 5192), (4507, 2066), (54, 8658)):
        w = np.s_[max(y // 4 - 30, 0):y // 4 + 31, max(x // 4 - 30, 0):x // 4 + 31]; k = e[w]
        if k.sum() < 5: print('soft light near %d,%d: no such outline there by this rule (%d px); see the crops' % (x, y, k.sum() * 4)); continue
        o, q = (D[s][w][k].mean() for s in ('base', 'new')); say('soft light near %d,%d: share of the matte that falls within 12 px' % (x, y), '%.2f' % o, '%.2f' % q, o > .6 and q < .6 * o)
    o, q = ((D[s][e] > .6).sum() * 4 for s in ('base', 'new')); say('soft light cut hard, px of outline, whole picture', o, q, q < .35 * o); h = e & (D['new'] > .6); n, lab, st, mid = cv2.connectedComponentsWithStats(cv2.dilate(h.astype(np.uint8), disc(3))); print('   still cut:', [(int(t[0] * 4), int(t[1] * 4), int(k)) for t, k in zip(mid[1:20], st[1:20, 4])])


def rims():
    """the outline of each wing case row by row, less its own running median over 201 rows: how far it wanders, the most it jumps from one row to the next"""
    A = {k: np.load(C[k] + 'alpha.npy', mmap_mode='r') for k in C}
    for side, s, y0, y1, a, b in (('left', -1, 5450, 6700, 1700, 3000), ('right', 1, 5518, 6420, 3400, 4500), ('left, below, untouched', -1, 6760, 7700, 1700, 3000)):
        r = {}
        for k in A:
            q = np.asarray(A[k][y0:y1, a:b]) > 127; q = np.stack([cv2.morphologyEx(q.astype(np.uint8), cv2.MORPH_OPEN, disc(3))])[0] > 0; x = np.array([(np.flatnonzero(t)[0 if s < 0 else -1] if t.any() else -1) for t in q], float); m = np.array([np.median(x[max(i - 100, 0):i + 101]) for i in range(len(x))]); lin = np.array([np.polyval(np.polyfit(np.arange(max(i - 60, 0), min(i + 61, len(x))), x[max(i - 60, 0):i + 61], 1), i) for i in range(len(x))]); r[k] = np.percentile(np.abs(x - lin), 90), (np.abs(np.diff(x)) > 3).sum()
        t = side.startswith('left, b'); say('%s rim: 90 %% of rows lie within so many px of a straight run' % side, '%.1f' % r['base'][0], '%.1f' % r['new'][0], r['new'][0] <= r['base'][0] if t else r['new'][0] < .5 * r['base'][0]); say('%s rim: rows with a jump over 3 px' % side, r['base'][1], r['new'][1], r['new'][1] <= r['base'][1] if t else r['new'][1] < .4 * r['base'][1])


def hairs():
    a, b = np.load(S('new') + 'alpha-rim.npy'), np.load(S('new') + 'alpha.npy')
    for x, y in ((3694, 6550), (3602, 6634), (4790, 6806), (3870, 6390), (2402, 8178)): w = np.s_[y - 30:y + 31, x - 30:x + 31]; h = np.load(S('new') + 'hairs.npy', mmap_mode='r')[w]; print('hair near %d,%d: px given back in 61 x 61: %d' % (x, y, h.sum()))
    for x, y, long, top, *_ in json.load(open(S('new') + 'hairs.json')):
        w = np.s_[y - 60:y + 61, x - 60:x + 61]; h = np.load(S('new') + 'hairs.npy', mmap_mode='r')[w] > 0; say('hair at %d,%d, %d px long, %.1f DN over its ground: median cover %%' % (x, y, long, top), round(float(np.median(a[w][h])) / 2.55), round(float(np.median(b[w][h])) / 2.55), np.median(a[w][h]) < 60 and np.median(b[w][h]) > 150)


def most(a, b, k):
    return max([0.] + [float(np.abs(np.asarray(a[y:y + 1000]).astype(int) - np.asarray(b[y:y + 1000]).astype(int)).max(-1)[k[y:y + 1000]].max(initial=0)) / 655.35 for y in range(0, len(k), 1000)])


def diff():
    """every px that differs, by the mend that explains it. What no mend explains must be none"""
    T = lambda p: tifffile.memmap(p, mode='r') if p.endswith('tiff') else tifffile.imread(p)
    for name, off in (('sternocera-b-deep.tiff', (0, 0)), ('cyphogastra-c-finished.tiff', (100, 604)), ('green-scarab-a2.tif', (-44, 181))):
        a, b = T(FIN + '4/' + name), T(FIN + '6/' + name); assert a.shape == b.shape and a.dtype == b.dtype; h, w = a.shape[:2]; d = np.zeros((h, w), np.uint8); dark = np.zeros((h, w), np.uint8); more = 0
        for y in range(0, h, 1000): p, q = np.asarray(a[y:y + 1000]).astype(int), np.asarray(b[y:y + 1000]).astype(int); t = np.abs(p - q).max(-1); d[y:y + 1000] = np.where(t > 0, 1, 0) + (t > 655); more = max(more, t.max())
        def frame(m, fill=0): o = np.zeros((h, w), np.uint8); x0, y0 = off; y1, x1 = min(h, m.shape[0] - y0), min(w, m.shape[1] - x0); o[max(-y0, 0):y1, max(-x0, 0):x1] = m[max(y0, 0):y1 + y0, max(x0, 0):x1 + x0]; return o
        if name[0] == 's':
            f = np.zeros((H, W), np.uint8); p, q = (np.load(B(k) + 'clean-deep.npy', mmap_mode='r') for k in ('base', 'new'))
            for y in range(0, H, 1056): f[y:y + 1056] = np.abs(np.asarray(p[y:y + 1056]) - np.asarray(q[y:y + 1056])).max(-1) > 0
            o, n = (t.astype(np.float32) for t in mattes().values()); z = cv2.resize(np.load(B('new') + 'zone4.npy'), (W, H)) > .02; c = ~np.load(B('new') + 'alpha-same.npy'); M = {'1 covers': f, '8 soft glow': (c & z).astype(np.uint8), '4 things at the outline, dust, the hand\'s edges': (c & ~z).astype(np.uint8)}
        elif name[0] == 'c': o, n = (np.load(C[k] + 'alpha.npy').astype(int) for k in ('base', 'new')); M = {'5 rims': (o != n).astype(np.uint8)}
        else: o, n = np.load(S('new') + 'alpha-rim.npy'), np.load(S('new') + 'alpha.npy'); M = {'10 hairs': (o != n).astype(np.uint8)}
        left = d > 0; print('%s: %d px differ (%.3f %%), %d of them by more than 1 %% of white' % (name, left.sum(), 100 * left.mean(), (d > 1).sum()))
        for k, m in M.items(): m = cv2.dilate(frame(m), disc(2)) > 0; t = left & m; print('   mend %-52s %8d px, %8d by more than 1 %%' % (k, t.sum(), (t & (d > 1)).sum())); left &= ~m
        near = cv2.dilate(frame(np.maximum.reduce(list(M.values()))), np.ones((37 if name[0] != 'g' else 101,) * 2, np.uint8)) > 0; t = left & near; print('   the tone curve reads the light round each px: within %d px of a mend   %8d px, %8d by more than 1 %%' % (18 if name[0] != 'g' else 50, t.sum(), (t & (d > 1)).sum())); left &= ~near
        ys, xs = np.nonzero(left); print('   explained by none: %d px, by more than 1 %%: %d; the most: %.2f %% of white' % (len(ys), (left & (d > 1)).sum(), most(a, b, left))); black = [sum(int((np.asarray(t[y:y + 1000]).max(-1) == 0).sum()) for y in range(0, h, 1000)) for t in (a, b)]; print('   px of pure black: old %d, new %d (%.2f %% and %.2f %%)' % (*black, 100 * black[0] / h / w, 100 * black[1] / h / w))


if __name__ == '__main__': [globals()[k]() for k in sys.argv[1:] if not print('==', k)]

"""The finishing hand's finds: h1-2 and h3-2, h2-1 and h5-3, h2-3, h2-4, h2-5.   python finish.py fill|rim|hair|lobe|cut"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat
import numpy as np
import cv2

SHIFTS = ((23, 41), (-29, 37), (31, -43), (-37, -31), (53, 7), (-59, 11), (13, 71), (-17, -79))      # y, x: read in the finishing agent's clean.py
FIELDS = [(5790, 4850, 6030, 5160), (5330, 4900, 5820, 5950), (4230, 7900, 4640, 8650), (560, 4850, 1100, 5500)]   # x0, y0, x1, y1
lum = lambda a: a.astype('f4').mean(-1)


def logl(a, n):
    l = np.log2(np.maximum(lum(a), 0) + n); return l - cv2.GaussianBlur(l, (0, 0), 6)


def ncc(a, b, m):
    a, b = a[m] - a[m].mean(), b[m] - b[m].mean(); return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-9))


def fill():
    """Where did the odd piece come from? The chosen picture's drawing in the changed px of a place is sought in the MASTER at every shift up to 95 px and
    at every wrap round the field's box. Found at one of the eight shifts of the fill, or its wrap: the fill made it. Control: px that were not changed
    (must be found at shift 0), and a place turned upside down (must be found nowhere)."""
    P = [(5663, 5714, 'h1-2'), (5664, 5340, 'h1-2'), (593, 5198, 'h1-2'), (5631, 5695, 'h1-2'), (4390, 7919, 'h1-2'), (601, 5337, 'h3-2'), (560, 5485, 'h3-2'), (580, 5480, 'h3-2'), (1095, 4850, 'h3-2'),
         (5727, 4923, 'h3-2'), (463, 8116, 'h3-2')]
    for x, y, n in P:
        F = next((f for f in FIELDS if f[0] - 5 <= x <= f[2] + 5 and f[1] - 5 <= y <= f[3] + 5), None)
        if F is None:
            print(n, (x, y), 'lies in none of the four fields'); continue
        x0, y0, x1, y1 = F; w, h = x1 - x0, y1 - y0
        A = mat.final('beetle', x0, y0, w, h).astype('f4') / 65535; M = mat.linear('beetle', x0, y0, w, h)
        a, m = logl(A, .02), logl(M, 5e-4)
        j, i = min(max(x - x0, 0), w - 1), min(max(y - y0, 0), h - 1)
        box = np.zeros((h, w), bool); box[max(i - 22, 0):i + 22, max(j - 22, 0):j + 22] = True
        near = cv2.blur(a * m, (9, 9)) / np.sqrt(cv2.blur(a * a, (9, 9)) * cv2.blur(m * m, (9, 9)) + 1e-9)
        ch = box & (near < .3); same = box & (near > .8)
        def best(a, t):
            r = []
            for dy in range(-95, 96):
                for dx in range(-95, 96):
                    r.append((ncc(a, np.roll(m, (dy, dx), (0, 1)), t), dy, dx))
            return max(r)
        if ch.sum() < 60: print(n, (x, y), 'too few changed px', ch.sum()); continue
        # crop for speed: px index lists
        ii, jj = np.nonzero(ch)
        def fast(a, ii, jj, flip=False):
            v = a[ii[::-1], jj] if flip else a[ii, jj]
            v = v - v.mean(); top = []
            for dy in range(-95, 96):
                for dx in range(-95, 96):
                    u = m[(ii - dy) % h, (jj - dx) % w]; u = u - u.mean()
                    top.append((float((u * v).sum() / np.sqrt((u * u).sum() * (v * v).sum() + 1e-9)), dy, dx))
            top.sort(reverse=True); return top[0]
        b = fast(a, ii, jj); c = fast(a, ii, jj, True); s = fast(a, *np.nonzero(same)) if same.sum() > 60 else (0, 0, 0)
        # each of the eight on its own, by px: share of changed px that agree best with one of them
        wrap = np.mean([(i0 - b[1] < 0) or (i0 - b[1] >= h) or (j0 - b[2] < 0) or (j0 - b[2] >= w) for i0, j0 in zip(ii, jj)])
        k = [ncc(a, np.roll(m, d, (0, 1)), ch) for d in SHIFTS]
        print('%s %s changed px %4d: best shift y %d x %d (%.2f), of the eight: %s; from round the box %.0f %% | unchanged px: y %d x %d (%.2f) | upside down %.2f' % (
            n, (x, y), ch.sum(), b[1], b[2], b[0], (b[1], b[2]) in SHIFTS, 100 * wrap, s[1], s[2], s[0], c[0]), ' eight: ' + ' '.join('%.2f' % q for q in k), flush=True)
    # the wrap alone: the upright line at box edge + 41 in all four fields, and level at + 23
    for f in FIELDS:
        x0, y0, x1, y1 = f; A = lum(mat.final('beetle', x0, y0, x1 - x0, y1 - y0)) / 257; M = lum(mat.linear('beetle', x0, y0, x1 - x0, y1 - y0)) * 2000
        sx = np.abs(np.diff(A, axis=1)); r = (sx > 12).sum(0); sy = np.abs(np.diff(A, axis=0)); q = (sy > 12).sum(1)
        print('field', f, 'steps over 12 codes on the line at +41: %d, the 20 lines round it: %.1f (most %d) | level at +23: %d, round it %.1f (most %d)' % (r[40], np.delete(r[30:51], 10).mean(), np.delete(r[30:51], 10).max(), q[22], np.delete(q[12:33], 10).mean(), np.delete(q[12:33], 10).max()))


def rim():
    """The torn left rim of the second beetle. For each row the outermost px of the LARGEST joined piece: of the chosen picture (over 3 codes), and of the master by the finishing agent's own
    limits with and without what it takes off beside bright things (2 % of the brightest near by, less half a DN). Rough: the mean |outline less its running middle over 61 rows|.
    Is the strip between the two skin or only glow? Skin carries specks: px over 5 times the ground's own scatter after a blur of 3 px is taken off, in the strip, in open ground, in skin.
    Fails on: the right rim, where the matte did no harm (shown)."""
    from scipy.ndimage import median_filter
    fx, fy = mat.frame('second')
    def big(m):
        n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype('u1'), connectivity=8); return lab == 1 + st[1:, 4].argmax()
    W = mat.final_shape('second')[1]
    for name, x0, x1, y0, y1, side in (('left rim', 1860, 2420, 5440, 6460, 0), ('right rim', 0, 0, 5440, 6460, 1)):
        if side:
            q = big(cv2.blur(lum(mat.final('second', W // 2, y0 - fy, W - W // 2, y1 - y0)), (3, 3)) / 257 > 3); e = np.median([np.flatnonzero(r)[-1] for r in q if r.any()]) + W // 2 + fx; x0, x1 = int(e) - 280, int(e) + 280
        F = lum(mat.final('second', x0 - fx, y0 - fy, x1 - x0, y1 - y0)) / 257; M = mat.linear('second', x0, y0, x1 - x0, y1 - y0) * mat.WHITE
        c = cv2.GaussianBlur(np.clip(M, -5, 60), (0, 0), 1.1); t = np.maximum(np.maximum(c[..., 0] - 3.6, c[..., 1] - 4.2), .7 * (c[..., 2] - 7))
        top = cv2.GaussianBlur(cv2.dilate(np.clip(cv2.blur(M[..., :2], (4, 4)).max(-1), 0, 4000), np.ones((13, 13))), (0, 0), 16); glow = np.clip(.02 * top - .5, 0, 25)
        out = {}
        for k, m in (('chosen', cv2.blur(F, (3, 3)) > 3), ('limits with the 2 %', cv2.morphologyEx((t - glow > 1.8).astype('u1'), cv2.MORPH_CLOSE, np.ones((3, 3)))), ('limits without it', cv2.morphologyEx((t > 1.8).astype('u1'), cv2.MORPH_CLOSE, np.ones((3, 3))))):
            m = big(m); col = np.array([(np.flatnonzero(r)[-1] if side else np.flatnonzero(r)[0]) if r.any() else -1 for r in m]).astype('f4'); out[k] = col
            print('%-10s %-20s rough %.2f px, largest jump from row to row %d px, middle column %d' % (name, k, np.abs(col - median_filter(col, 61)).mean(), np.abs(np.diff(col)).max(), np.median(col) + x0))
        a, b = out['chosen'], out['limits without it']; s = np.zeros(F.shape, bool); g_ = np.zeros(F.shape, bool); k_ = np.zeros(F.shape, bool)
        for i in range(len(a)):
            p, q = sorted((int(a[i]), int(b[i]))); s[i, p + 1:q - 1] = True
            if side: g_[i, q + 30:q + 90] = True; k_[i, max(p - 200, 0):p - 60] = True
            else: g_[i, max(p - 90, 0):max(p - 30, 0)] = True; k_[i, q + 60:q + 200] = True
        G_ = M[..., :2].mean(-1); r = G_ - cv2.GaussianBlur(G_, (0, 0), 3); sd = 1.4826 * np.median(np.abs(r[g_] - np.median(r[g_])))
        print('           strip between chosen and that: %d px in the middle row, %d px in all; its light %.1f DN, ground %.1f; specks (over 5 sigma of the ground): strip %.2f %%, ground %.2f %%, skin %.2f %%' % (np.median(np.abs(a - b)), s.sum(), np.median(G_[s]) if s.any() else 0, np.median(G_[g_]), 100 * (r[s] > 5 * sd).mean() if s.any() else 0, 100 * (r[g_] > 5 * sd).mean(), 100 * (r[k_] > 5 * sd).mean()))
    for x, y in ((2050, 6100), (2145, 6420), (1965, 4348), (2315, 6920), (1208, 7540)):
        c = lum(mat.final('second', x - fx - 40, y - fy - 4, 80, 8)).mean(0) / 257; m = (mat.linear('second', x - 40, y - 4, 80, 8) * mat.WHITE).max(-1).mean(0)
        print('h5-3', (x, y), 'codes across, every 5 px:', c[::5].round(0).astype(int).tolist(), '| master DN:', m[::5].round(0).astype(int).tolist())


def hair():
    """Hairs of the scarab: contrast of the line in the master and in the chosen picture, the saved matte, and the matte worked out again on a crop with and without its last step."""
    import importlib.util
    D = mat.G / 'agent-develop-scarab'; al = np.load(D / 'alpha.npy', mmap_mode='r'); bo = np.load(D / 'body.npy', mmap_mode='r'); fx, fy = mat.frame('scarab')
    print('matte', al.shape, 'chosen', mat.final_shape('scarab'))
    for x, y in ((3694, 6550), (3602, 6634), (2402, 8178), (4790, 6806), (3870, 6390)):
        n = 60; M = mat.linear('scarab', x - n, y - n, 2 * n, 2 * n) * mat.WHITE; F = mat.final('scarab', x - fx - n, y - fy - n, 2 * n, 2 * n).astype('f4') / 257
        A = np.array(al[y - n:y + n, x - n:x + n]).astype('f4') / 255
        l = lum(M); r = l - cv2.GaussianBlur(l, (0, 0), 6); g = cv2.GaussianBlur(l, (0, 0), 1.)
        ground = lum(F) < 1.5; line = ground & (cv2.GaussianBlur(r, (0, 0), .8) > 1.5); k, lab, st, _ = cv2.connectedComponentsWithStats(line.astype('u1'), connectivity=8)
        long = [j for j in range(1, k) if max(st[j, 2:4]) >= 12]
        m = np.isin(lab, long)
        print((x, y), 'lines of 12 px or more in the master that lie on pure ground in the chosen picture: %d, longest %d px, %d px in all; their light %.0f DN, ground %.1f; matte there %.2f; chosen %.1f codes' % (
            len(long), max([max(st[j, 2:4]) for j in long] + [0]), m.sum(), np.median(l[m]) if m.any() else 0, np.median(l[ground & ~cv2.dilate(line.astype('u1'), np.ones((7, 7))).astype(bool)]) if ground.any() else 0, A[m].mean() if m.any() else 0, lum(F)[m].mean() if m.any() else 0))


def lobe():
    """Codes going outward over the soft glow, chosen against the plain curve lifted to the same light at the body; the steepest step over 3 px."""
    for x, y in ((6082, 5065), (33, 5891), (564, 5192), (4507, 2066)):
        n = 100; X = min(max(x - n, 0), 6336 - 2 * n); Y = y - n
        F = lum(mat.final('beetle', X, Y, 2 * n, 2 * n)) / 257; M = lum(mat.linear('beetle', X, Y, 2 * n, 2 * n))
        S = lum(mat.show(mat.linear('beetle', X, Y, 2 * n, 2 * n), 2.))
        f, m = (cv2.GaussianBlur(q, (0, 0), 1.5) for q in (F, S))
        edge = (F < 1).astype('u1'); d = cv2.distanceTransform(1 - edge, cv2.DIST_L2, 5) - cv2.distanceTransform(edge, cv2.DIST_L2, 5)
        i, j = y - Y, x - X; near = np.hypot(*np.ogrid[-i:2 * n - i, -j:2 * n - j]) < 60
        far = cv2.GaussianBlur(S, (0, 0), 5) - cv2.GaussianBlur(cv2.erode(S, np.ones((3, 3))), (0, 0), 5)
        p = [(np.median(f[near & (abs(d - t) < 1)]), np.median(m[near & (abs(d - t) < 1)])) for t in range(-24, 28, 4) if (near & (abs(d - t) < 1)).sum() > 10]
        print((x, y), 'from outside in, every 4 px, chosen:', [int(a) for a, _ in p], '| master at +2 stops:', [int(b) for _, b in p])


def cut():
    """Things half removed: how much of a joined bright thing in the master lies on px that are exactly black in the chosen picture, and is the border a drawn line?"""
    for x, y in ((2334, 1630), (1910, 2306), (474, 6454), (446, 8156), (463, 8116), (918, 3970)):
        n = 80; X, Y = max(x - n, 0), y - n; F = mat.final('beetle', X, Y, 2 * n, 2 * n).astype('f4').max(-1) / 257; M = mat.linear('beetle', X, Y, 2 * n, 2 * n).max(-1) * mat.WHITE
        r = M - cv2.erode(cv2.GaussianBlur(M, (0, 0), 3), np.ones((41, 41))); t = max(12, .25 * np.percentile(r, 97)); b = (r > t).astype('u1')
        k, lab, st, ce = cv2.connectedComponentsWithStats(b, connectivity=8); out = []
        for j in range(1, k):
            m = lab == j
            if m.sum() < 25: continue
            o = (F[m] < 2).mean()
            if .1 < o < .9: out.append((int(m.sum()), round(float(o), 2), (int(ce[j][0]) + X, int(ce[j][1]) + Y), round(float(np.median(M[m & (F < 2)])), 0), round(float(np.median(M[m & (F >= 2)])), 0)))
        print((x, y), 'limit %.0f DN; bright things partly on black (px, share gone, where, DN gone, DN kept):' % t, sorted(out, reverse=True)[:4])


mat.guard(2.4)
{'fill': fill, 'rim': rim, 'hair': hair, 'lobe': lobe, 'cut': cut}[sys.argv[1]]()

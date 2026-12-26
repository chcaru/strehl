"""The program's finds against every placed plane: h1-1 (red), h2-2 (violet), h5-1 (balls), h5-2 (hollow), h5-4 (fog).

python engine.py red <subject> | violet | veil <subject> | bands <subject> | noclamp

All in camera light (DN) of the merge BEFORE any finish, so that no fitted colour table comes in; stream.py made the least and greatest of all planes.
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
ARR = mat.G / 'qf-scarabfaults/arr'
g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
PLACES = {'h1-1': {'dragonfly': [(2778, 3037), (2812, 3236), (2780, 2924), (2870, 3056)], 'beetle': [(3603, 3811), (4914, 2962), (4904, 3229)]},
          'h5-1': {'dragonfly': [(2628, 2984), (1824, 3471), (2212, 4552), (2712, 3636), (3163, 5371)]},
          'h5-2': {'dragonfly': [(2828, 3200), (2843, 3018), (2800, 3280), (2839, 3122), (2766, 3722)]},
          'h5-4': {'beetle': [(3759, 3168), (3546, 3873)]},
          'h4-2': {'dragonfly': [(1650, 3896)]}}


def load(s, *names):
    z = np.load(OUT / f'{s}-stream.npz')
    return [z[n] for n in names]


def merge(s): return np.array(mat._window(s).whole)


def line(name, f, c, extra=''):
    print('  %-28s false %5.1f %%   others as light %5.1f %%  %s' % (name, 100 * f, 100 * c, extra))


def red(s):
    """False red: red over green AND red over blue of the merge (blur 1.2 px) both over 1.35 times the greatest that any plane within one depth of field has there; lit; a patch of
    4 px or more. Fails on: a wrong sharp plane (so the share of patches at a sure place is given), and, as a check, one plane 2 away from the sharp one put in the merge's place."""
    lo, hi, rg, rb, near, sure = load(s, 'lo', 'hi', 'rg', 'rb', 'near', 'sure')
    W = merge(s); X, Y = mat.corner(s); H, w = W.shape[:2]
    def find(A):
        B = np.maximum(g(A, 1.2), 1); L = B.max(-1)
        m = ((B[..., 0] / B[..., 1] > 1.35 * rg) & (B[..., 0] / B[..., 2] > 1.35 * rb) & (B[..., 0] > 60)).astype('u1')
        n, lab, st, ce = cv2.connectedComponentsWithStats(m, connectivity=8); k = st[:, 4] >= 4; k[0] = False
        return k[lab], n, lab, st, ce
    # the check: a plane near the sharp one in the merge's place
    from stream import DOF
    K = near[np.minimum(np.arange(H) // 16, near.shape[0] - 1)[:, None], np.minimum(np.arange(w) // 16, near.shape[1] - 1)[None]]
    q = np.zeros_like(W)
    for k in range(int(K.min()), int(K.max()) + 1):
        t = K == k
        if t.any(): q[t] = mat.plane(s, min(max(k + DOF[s] + 3, 0), mat.count(s) - 1))[t]
    c = find(q)[0]; del q
    f, n, lab, st, ce = find(W)
    B = np.maximum(g(W, 1.2), 1); L = np.log2(B.max(-1)); lit = B.max(-1) > 60
    print(s, 'false red: %d px in %d patches, %.4f %% of the lit; with a plane three beyond the depth of field in the merge\'s place: %d px' % (f.sum(), (st[1:, 4] >= 4).sum(), 100 * f.sum() / lit.sum(), c.sum()))
    # others as light: lit px that are not false, drawn to the same spread of light
    b = np.floor(L * 2).astype(int); r = np.random.default_rng(1); pick = np.zeros_like(f)
    for i in np.unique(b[f]):
        a = np.flatnonzero((b == i) & ~cv2.dilate(f.astype('u1'), np.ones((9, 9))).astype(bool) & lit); pick.ravel()[r.choice(a, min(len(a), 20 * int((b[f] == i).sum())), replace=False)] = True
    tol = 1.0005
    for i, n_ in enumerate(('red', 'green', 'blue')):
        fl = W[..., i] <= lo[..., i] * tol + .5; near5 = W[..., i] <= lo[..., i] * 1.05 + .5
        line(n_ + ' ON the floor', fl[f].mean(), fl[pick].mean(), '| within 5 %%: %.1f against %.1f; merge over floor, middle: %.2f against %.2f' % (100 * near5[f].mean(), 100 * near5[pick].mean(), np.median(W[..., i][f] / np.maximum(lo[..., i][f], 1)), np.median(W[..., i][pick] / np.maximum(lo[..., i][pick], 1))))
    np.save(OUT / f'{s}-red.npy', f)
    for x, y in PLACES['h1-1'].get(s, []):
        i, j = y - Y, x - X; bx = np.s_[i - 20:i + 20, j - 20:j + 20]; m = f[bx]; k = mat.sharp(s, x, y); P = mat.plane(s, k)[bx]
        if not m.any():
            v = W[bx]; m = (v[..., 0] / np.maximum(v[..., 1], 1)) > np.percentile(v[..., 0] / np.maximum(v[..., 1], 1), 97)
            note = '(not flagged: its reddest 3 % of px)'
        else: note = '%d px' % m.sum()
        print('  ', (x, y), note, 'merge R G B', np.median(W[bx][m], 0).round(0), '| sharp shot', np.median(P[m], 0).round(0), '| floor', np.median(lo[bx][m], 0).round(0), '| on the floor R G B', ((W[bx] <= lo[bx] * tol + .5)[m].mean(0) * 100).round(0))


def violet():
    """h2-2. In a strip at the outline: px that the sharp shot shows well over the ground and the merge holds at under half; which colour lies on the floor; then the kept merges of the
    same window: haze rule, haze rule with no clamp."""
    s = 'scarab'; lo, = load(s, 'lo'); W = merge(s); X, Y = mat.corner(s)
    A = {n: np.load(ARR / f'fold-{n}.npy').astype('f4') for n in ('unset', 'haze', 'haze_noclamp')}
    r = np.median(W[::9, ::9, 1]) / np.median(A['unset'][::9, ::9, 1]); print('unit', r, '| kept merge against fold-unset, middle |difference| %.2f DN' % np.median(np.abs(W[::3, ::3] - A['unset'][::3, ::3] * (mat.WHITE if r > 100 else 1))))
    if r > 100: A = {n: a * mat.WHITE for n, a in A.items()}
    def tell(name, bx, lift=1.6):
        k = mat.sharp(s, bx[1].start + (bx[1].stop - bx[1].start) // 2 + X, bx[0].start + (bx[0].stop - bx[0].start) // 2 + Y)
        P = np.stack([g(np.array(mat.plane(s, q)[bx]), .8) for q in range(max(k - 9, 0), min(k + 10, mat.count(s)), 3)]); P = P[P[..., 1].mean((1, 2)).argsort()[len(P) // 2]]
        w = W[bx]; m = (P[..., 1] > 60) & (g(w, .8)[..., 1] < .5 * P[..., 1])
        if m.sum() < 5: print(name, 'plane', k, 'px under half of the shot\'s green: %d of %d lit' % (m.sum(), (P[..., 1] > 60).sum())); return
        f = lambda a: np.median(a[bx][m], 0).round(0)
        print(name, 'plane', k, '| under half: %d of %d lit px | shot' % (m.sum(), (P[..., 1] > 60).sum()), np.median(P[m], 0).round(0), 'merge', f(W), 'floor', f(lo), 'on the floor R G B %', ((w <= lo[bx] * 1.0005 + .5)[m].mean(0) * 100).round(0), '| haze rule', f(A['haze']), 'the same with no clamp', f(A['haze_noclamp']))
    for x, y in ((5025, 5356), (5021, 5496), (5007, 5785), (4989, 5615), (4990, 5857), (4992, 5437)):
        i, j = y - Y, x - X; tell(str((x, y)), np.s_[max(i - 40, 0):min(i + 40, W.shape[0]), max(j - 24, 0):j + 24])
    for x, y in ((4500, 4800), (4300, 5300), (4700, 4600)):
        i, j = y - Y, x - X; tell('control on the body ' + str((x, y)), np.s_[i - 40:i + 40, j - 24:j + 24])


def noclamp():
    """What does the clamp do: does it take light away, or hold up light that the sum of the sizes had put lower still?  Haze rule with and without the clamp, the green scarab."""
    lo, hi = load('scarab', 'lo', 'hi'); a, b = (np.load(ARR / f'fold-{n}.npy').astype('f4') for n in ('haze', 'haze_noclamp'))
    if np.median(a) < 5: a *= mat.WHITE; b *= mat.WHITE
    for i, n in enumerate(('red', 'green', 'blue')):
        f = a[..., i] <= lo[..., i] * 1.0005 + .5
        print(n, 'on the floor: %.1f %% of px; there the unclamped sum is lower in %.1f %% of them, by %.0f DN in the middle; under 0 in %.1f %%' % (100 * f.mean(), 100 * (b[..., i] < a[..., i])[f].mean(), np.median((a - b)[..., i][f]), 100 * (b[..., i] < 0)[f].mean()))


def veil(s):
    """Light that no plane near the sharp depth has: the merge blurred by 6 px over the GREATEST of the planes within one depth of field (extra), or under the LEAST (missing).
    Check: a made picture of planes one depth of field off."""
    lo6, hi6, near = load(s, 'nlo6', 'nhi6', 'near'); W = merge(s); X, Y = mat.corner(s); h, w = W.shape[0] // 2, W.shape[1] // 2
    B = g(cv2.resize(W, (w, h), interpolation=cv2.INTER_AREA), 3)
    c = lambda a: mat.show(np.maximum(a, 0) / mat.WHITE * 1.8, 0.).astype('f4').mean(-1)             # 1.8: about the finished picture's light
    V, S = c(B) - c(hi6), c(lo6) - c(B); lit = c(B) > 8
    print(s, 'extra light 12 codes or more: %.3f %% of the window, missing light 25 codes or more: %.3f %%' % (100 * (V > 12).mean(), 100 * (S > 25).mean()))
    for f in ('h5-1', 'h5-2', 'h5-4', 'h4-2'):
        for x, y in PLACES[f].get(s, []):
            i, j = (y - Y) // 2, (x - X) // 2; b = np.s_[max(i - 20, 0):i + 20, max(j - 20, 0):j + 20]
            q = np.unravel_index((V if f != 'h5-2' else S)[b].argmax(), V[b].shape); p = (b[0].start + q[0], b[1].start + q[1])
            print('  %s %s sharp plane %d: extra %.0f codes (%d px), missing %.0f codes (%d px); merge %.0f, near planes %.0f to %.0f' % (f, (x, y), mat.sharp(s, x, y), V[b].max(), 4 * (V[b] > 12).sum(), S[b].max(), 4 * (S[b] > 25).sum(), c(B)[p], c(lo6)[p], c(hi6)[p]))
    r = np.random.default_rng(3); H, WW = V.shape; n = [(r.integers(20, H - 20), r.integers(20, WW - 20)) for _ in range(400)]
    print('  400 places drawn by lot: extra over 12 codes at %d, missing over 25 at %d' % (sum((V[i - 20:i + 20, j - 20:j + 20] > 12).sum() > 20 for i, j in n), sum((S[i - 20:i + 20, j - 20:j + 20] > 25).sum() > 20 for i, j in n)))
    np.savez(OUT / f'{s}-veil.npz', V=V.astype('f2'), S=S.astype('f2'))


def bands(s):
    """Which plane gave each size of detail? The merge and every plane are split into sizes (differences of blurs: under 2 px, 2-4, 4-8, 8-16, 16-32, over 32). In a box of 48 px the
    plane whose band is nearest to the merge's (least squares, no scale) is named, with what is left over it. The claim says: coarse sizes from planes far from the sharp one.
    Control: ten places drawn by lot where no veil and no hole is."""
    X, Y = mat.corner(s); Z = np.load(OUT / f'{s}-veil.npz'); V, S = Z['V'], Z['S']; H, W_ = mat.shape(s)
    r = np.random.default_rng(8); P = [(f, x, y) for f in ('h5-1', 'h5-2', 'h5-4', 'h4-2') for x, y in PLACES[f].get(s, [])]
    E = np.array(mat.energy(s)); q = E.max(0)
    while sum(p[0] == 'control' for p in P) < 12:
        i, j = r.integers(150, H - 150), r.integers(150, W_ - 150)
        a = np.s_[i // 2 - 20:i // 2 + 20, j // 2 - 20:j // 2 + 20]
        if V[a].max() < 6 and S[a].max() < 12 and q[i // 16, j // 16] > np.median(q): P.append(('control', j + X, i + Y))
    n, m = 24, 110; sig = (1, 2, 4, 8, 16)
    def split(a):
        b = [a] + [g(a, t) for t in sig]; c = slice(m - n, m + n)
        return [(b[i] - b[i + 1])[c, c] for i in range(5)] + [b[5][c, c]]
    boxes = [np.s_[max(y - Y - m, 0):y - Y + m, max(x - X - m, 0):x - X + m] for _, x, y in P]
    boxes = [(np.s_[y - Y - m:y - Y + m, x - X - m:x - X + m]) for _, x, y in P]
    W = merge(s); T = [split(W[b]) for b in boxes]; del W
    R = np.zeros((len(P), 6, mat.count(s)))
    for k in range(mat.count(s)):
        p = mat.plane(s, k)
        for i, b in enumerate(boxes):
            t = split(np.array(p[b]))
            for j in range(6): R[i, j, k] = ((t[j] - T[i][j])**2).mean()
    for i, (f, x, y) in enumerate(P):
        k0 = mat.sharp(s, x, y); e = np.array([(t**2).mean() for t in T[i]]); e[5] = T[i][5].var() + 1
        b = R[i].argmin(1)
        print('%-8s %s sharp %3d | nearest plane by size, away from sharp: %s | left over: %s | left over with the sharp plane: %s' % (f, (x, y), k0, ' '.join('%4d' % (v - k0) for v in b), ' '.join('%4.2f' % min(v, 99) for v in R[i].min(1) / e), ' '.join('%5.2f' % min(v, 99) for v in R[i][:, k0] / e)), flush=True)


if __name__ == '__main__':
    mat.guard(2.4)
    globals()[sys.argv[1]](*sys.argv[2:])

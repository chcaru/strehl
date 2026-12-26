"""The program's five faults under the engine's other switches, on another lane's folds of the same three windows (read only; armfit.py proves where they lie).

    python arms.py near <subject>       a picture of the nearest-focus plane of each cell, and one three planes beyond the depth of field (the check)
    python arms.py table <subject>      every fault, every arm: the named places, and the whole window with what each arm takes away and adds
    python arms.py root <subject>       is it one root? the three tests below

The measures and their limits are those of engine.py and net.py, unchanged: red over 1.35 times any near plane's, 4 px or more; under half of the shot's green; 12 codes extra, 25
missing; net 2 codes at 2 stops up. Two things are new, both fixed before the first run: the violet rule over a whole window (under half of the near plane's green AND blue over green
1.35 times that plane's), and what counts as taken away or added: a patch with no px of the other picture's fault within 4 px (8 for the net) of it.

WRITTEN BEFORE THE RUN. The claim: one root, the sum of sizes that come from different shots. A px that the clamp set to the least plane has a free sum below it by the clamp's own
definition, so "on the floor, therefore below" proves nothing and is not used. What would refute the claim on the dragonfly and the beetle:
  1. The free sum (no-clamp) is under every plane, by over 3 DN and 2 % in one colour at least, in under half of ALL the red, violet or hollow px, or not in 1.5 times as many as in
     other px of the same light. Then that fault is not a sum that sank.
  2. At those px, and at the balls and the fog, the planes that win the sizes of 16 to 64 px are more than two depths of field from the sharp one no more often (under 1.1 times) than
     in other px of the same light. Then "from different shots" is wrong for that fault.
  3. The arms that change nothing but which plane wins (haze, haze-from-1, pits) take away half of the red and the holes but under a quarter of the balls and the fog, or the other way
     round. Then it is not one root but two.
Known before the run, from the other lane's record: its free sum is far below black at one wing place and dark in 46 % of the beetle's drawn squares. So 1 is not a blind guess.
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
import net
from stream import DOF
from engine import PLACES, OUT, load

LOST, OFF = mat.G / 'qf-lostdrawing/out', 256
ARMS = 'today', 'haze', 'haze-from-1', 'pits', 'one-exposure', 'per-level', 'no-clamp', 'lift'
g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
wide = lambda m, r: cv2.dilate(m.astype('u1'), np.ones((2 * r + 1, 2 * r + 1), 'u1')).astype(bool)
VIOLET = {'scarab': [(5025, 5356), (5021, 5496), (4989, 5615), (4992, 5437)]}
NET = {'scarab': []}


def cutto(a, half=False):
    o = OFF // 2 if half else OFF
    return a[o:-o, o:-o]


def fold(s, arm):
    p = LOST / s / (arm + '.npy')
    return np.array(np.load(p, mmap_mode='r'), 'f4') if p.exists() else None


def patches(m, least):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype('u1'), connectivity=8); k = st[:, 4] >= least; k[0] = False
    return k[lab], int(k.sum()), lab


def change(a, b, r, least):
    """a: today's fault, b: the arm's. Patches and px taken away and added."""
    A, na, la = patches(a, least); B, nb, lb = patches(b, least)
    def lone(m, lab, other):
        hit = np.unique(lab[m & wide(other, r)]); all_ = np.unique(lab[m]); k = np.setdiff1d(all_, hit); return len(k), int(np.isin(lab, k[k > 0]).sum())
    return na, int(A.sum()), nb, int(B.sum()), lone(A, la, B), lone(B, lb, A)


class Rules:
    def __init__(self, s):
        self.s = s; self.lo, self.rg, self.rb, self.near = load(s, 'lo', 'rg', 'rb', 'near'); H, W = self.lo.shape[:2]
        self.lo, self.rg, self.rb = (cutto(a).copy() for a in (self.lo, self.rg, self.rb)); self.nlo, self.nhi = (cutto(a, True).copy() for a in load(s, 'nlo6', 'nhi6'))
        n = self.near; self.K = cutto(n[np.minimum(np.arange(H) // 16, n.shape[0] - 1)[:, None], np.minimum(np.arange(W) // 16, n.shape[1] - 1)[None]])
        X, Y = mat.corner(s); self.X, self.Y = X + OFF, Y + OFF
        self.N = np.load(OUT / f'{s}-near.npy').astype('f4')
        self.pg = g(self.N, .8)

    def red(self, A):
        B = np.maximum(g(A, 1.2), 1)
        return patches((B[..., 0] / B[..., 1] > 1.35 * self.rg) & (B[..., 0] / B[..., 2] > 1.35 * self.rb) & (B[..., 0] > 60), 4)[0]

    def half(self, A): return (self.pg[..., 1] > 60) & (g(A, .8)[..., 1] < .5 * self.pg[..., 1])

    def violet(self, A):
        a = np.maximum(g(A, .8), 1); p = np.maximum(self.pg, 1)
        return self.half(A) & (a[..., 2] / a[..., 1] > 1.35 * p[..., 2] / p[..., 1]) & (a[..., 2] > 30)

    def veil(self, A):
        h, w = A.shape[0] // 2, A.shape[1] // 2; B = g(cv2.resize(A, (w, h), interpolation=cv2.INTER_AREA), 3)
        c = lambda a: mat.show(np.maximum(a, 0) / mat.WHITE * 1.8, 0.).astype('f4').mean(-1)
        return c(B) - c(self.nhi), c(self.nlo) - c(B)

    def box(self, x, y, r, half=False):
        i, j = y - self.Y, x - self.X; d = 2 if half else 1; i, j = i // d, j // d
        return np.s_[max(i - r, 0):i + r, max(j - r, 0):j + r]


def near(s):
    K = Rules.__new__(Rules); n, = load(s, 'near'); H, W = mat.shape(s)
    K = cutto(n[np.minimum(np.arange(H) // 16, n.shape[0] - 1)[:, None], np.minimum(np.arange(W) // 16, n.shape[1] - 1)[None]])
    a = np.zeros(K.shape + (3,), 'f4'); b = np.zeros_like(a); N = mat.count(s)
    for k in range(N):
        t = K == k; u = np.minimum(K + DOF[s] + 3, N - 1) == k
        if t.any() or u.any():
            P = cutto(mat.plane(s, k)); a[t] = P[t]; b[u] = P[u]
    np.save(OUT / f'{s}-near.npy', a); np.save(OUT / f'{s}-off.npy', b); print(s, 'near pictures', a.shape, flush=True)


def table(s):
    R = Rules(s); T = {}; M = np.array(mat.MATRIX[s], 'f4').T; n = R.K.size
    def netof(a, scale):
        p, o, L = net.score(net.codes(a, 2.), 2); return p, o, L.sum()
    for arm in ARMS + ('CHECK: plane beyond focus',):
        A = np.load(OUT / f'{s}-off.npy') if arm[0] == 'C' else fold(s, arm)
        if A is None: continue
        r, v, (V, S) = R.red(A), R.violet(A), R.veil(A); m = {'red': (r, 4, 4), 'violet': (v, 4, 4), 'extra': (V > 12, 2, 5), 'missing': (S > 25, 2, 5)}
        p, o, L = netof(A / mat.WHITE @ M, 0)
        q = LOST / s / f'finished-{arm}.npy'; fin = netof(np.array(np.load(q, mmap_mode='r'), 'f4'), 0) if q.exists() else None
        if arm == 'today': T = {k: x[0] for k, x in m.items()}; T['net'], T['fin'] = (p, o), fin
        print('\n==', s, arm)
        for k, (x, rad, least) in m.items():
            na, pa, nb, pb, gone, new = change(T[k], x, rad, least); f = 4 if k in ('extra', 'missing') else 1
            print('  %-8s patches %5d, px %7d, %.3f %% of the window | taken away: %d patches, %d px | added: %d patches, %d px' % (k, nb, pb * f, 100 * pb / x.size, gone[0], gone[1] * f, new[0], new[1] * f))
        def lone(a, b): return int((a & ~wide(b, 8)).sum())
        for k, now, was in (('net', (p, o, L), T['net']), ('net, fin', fin, T['fin'])):
            if now is None: continue
            print('  %-8s px %d less %d by chance = %.3f %% of the lit | taken away %d less %d, added %d less %d' % (k, now[0].sum(), now[1].sum(), 100 * (now[0].sum() - now[1].sum()) / now[2], lone(was[0], now[0]), lone(was[1], now[1]), lone(now[0], was[0]), lone(now[1], was[1])))
        for x, y in PLACES['h1-1'].get(s, []):
            b = R.box(x, y, 20); t = T['red'][b]; w = np.median(A[b][t], 0) if t.any() else np.zeros(3)
            print('    h1-1 %s red px %d (today %d); in today\'s red px R G B %s' % ((x, y), r[b].sum(), t.sum(), w.round(0)))
        for x, y in VIOLET.get(s, []):
            i, j = y - R.Y, x - R.X; b = np.s_[max(i - 40, 0):i + 40, max(j - 24, 0):j + 24]; k = mat.sharp(s, x, y); key = (x, y)
            if key not in _shots:
                full = np.s_[b[0].start + OFF:b[0].stop + OFF, b[1].start + OFF:b[1].stop + OFF]
                P = np.stack([g(np.array(mat.plane(s, q)[full]), .8) for q in range(max(k - 9, 0), min(k + 10, mat.count(s)), 3)]); _shots[key] = P[P[..., 1].mean((1, 2)).argsort()[len(P) // 2]][:A[b].shape[0], :A[b].shape[1]]
            P = _shots[key]; a = g(A[b], .8); h = (P[..., 1] > 60) & (a[..., 1] < .5 * P[..., 1])
            if arm == 'today': _today[key] = h
            t = _today[key]; print('    h2-2 %s px under half of the shot\'s green %d (today %d); there green is %.2f of the shot\'s, blue %.2f' % (key, h.sum(), t.sum(), np.median(a[..., 1][t] / P[..., 1][t]), np.median(a[..., 2][t] / np.maximum(P[..., 2][t], 1))))
        for f in ('h5-1', 'h5-4', 'h5-2'):
            for x, y in PLACES[f].get(s, []):
                b = R.box(x, y, 20, True); print('    %s %s extra %.0f codes over %d px, missing %.0f codes over %d px' % (f, (x, y), V[b].max(), 4 * (V[b] > 12).sum(), S[b].max(), 4 * (S[b] > 25).sum()))
        sys.stdout.flush()


_shots, _today = {}, {}


def root(s):
    R = Rules(s); A, F = fold(s, 'today'), fold(s, 'no-clamp'); V, S = R.veil(A); h, w = A.shape[0] // 2 * 2, A.shape[1] // 2 * 2; up = lambda m: np.repeat(np.repeat(m, 2, 0), 2, 1)
    kinds = {'red': R.red(A), 'violet': R.violet(A), 'missing': up(S > 25), 'extra': up(V > 12)}; every = np.zeros(A.shape[:2], bool)
    for m in kinds.values(): every |= m
    hi = cutto(load(s, 'hi')[0]).copy(); lim = np.maximum(3, .02 * np.abs(R.lo)); below = F < R.lo - lim; above = F > hi + np.maximum(3, .02 * hi); need = (R.lo - F).max(-1)
    z = np.load(LOST / s / 'winner-today.npz'); num = np.array(mat._window(s).numbers); W = z['winner']; print(s, 'winners are numbers', W.min(), 'to', W.max(), '| planes', num.min(), 'to', num.max())
    kn = num[R.K[::2, ::2]].astype('i4'); far = np.stack([np.abs(W[k].astype('i4') - kn) > 2 * DOF[s] for k in range(8)])
    L = np.floor(np.log2(np.maximum(self_light(R), 1)) * 2).astype(int); free = ~wide(every, 4) & (self_light(R) > 60); rg = np.random.default_rng(4)
    for n, m in kinds.items():
        c = np.zeros_like(m)
        for i in np.unique(L[m]):
            a = np.flatnonzero((L == i) & free); c.ravel()[rg.choice(a, min(len(a), 10 * int((L[m] == i).sum())), replace=False)] = True
        if m.sum() < 30 or not c.any(): print(n, 'too few px', m.sum()); continue
        t = lambda q: 'below every plane in one colour %.1f %% (R %.0f G %.0f B %.0f), above every plane %.1f %%, by %.0f DN in the middle' % (100 * below[q].any(-1).mean(), *(100 * below[q].mean(0)), 100 * above[q].any(-1).mean(), np.median(need[q]))
        print('%-8s %7d px: free sum %s\n   others as light:  %s' % (n, m.sum(), t(m), t(c)))
        mh, ch = m[::2, ::2], c[::2, ::2]
        print('   winner over two depths of field off, sizes 2 to 256 px: false %s | others %s | 16 to 64 px together: %.2f against %.2f' % (' '.join('%.2f' % f[mh].mean() for f in far), ' '.join('%.2f' % f[ch].mean() for f in far), far[3:6][:, mh].mean(), far[3:6][:, ch].mean()))


def self_light(R): return g(R.N, 3).max(-1)


if __name__ == '__main__':
    mat.guard(2.4)
    globals()[sys.argv[1]](*sys.argv[2:])

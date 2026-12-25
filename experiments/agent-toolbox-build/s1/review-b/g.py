"""Is `texture`'s rule for the unsure cells sound? The judge is the plane that the engine's own merge names at 32 px, which the rule never sees."""
import sys, os, numpy as np, bench, pathlib, importlib; from scipy import ndimage as nd
M = importlib.import_module('bench.measure'); H = pathlib.Path('G:/strehl-work/tb-review-s1b'); W = os.environ['WIN']; z = np.load(H / f'run/{W}/f3.npz')
w = bench.Window(H / 'store' / W, H / 'bin/strehl-merged.exe', H / 'store'); w = w if W == 'dragonfly' else w.wide; num = np.array(w.numbers)
A = z['light']; t = bench.texture(w, A); p = M._picks(w, 24); k = p.dim(); s = p.strong(); C = 24; c = [np.arange(n) * C + C // 2 for n in k.shape]; s1 = z['win'][np.ix_(*c)]
fit = (p.shared(k) > .7) & (k > 1) & (k < p.n - 2) & (p.light[k, p.i, p.j] > 20); agree = np.abs(k - s) <= 5; un = fit & ~agree; right = (np.abs(num[k] - s1) <= 5) & (s1 >= 0); weak = t.weak
def near(tol, share):
    q = np.pad(k.astype('f4'), 1, constant_values=np.nan); h, v = k.shape; r = np.array([q[1 + a:1 + a + h, 1 + b:1 + b + v] for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]); return (np.abs(r - k) <= tol).sum(0) >= share * np.isfinite(r).sum(0)
f = lambda m, n: '%5d cells, right %.2f' % (m.sum(), n[m].mean() if m.any() else np.nan)
print('=====', W, w.shape, repr(t)); print('fit', fit.sum(), 'sure', f(t.sure, right), '| sure and weak', f(t.sure & weak, right))
for nm, m in (('all', un), ('weak', un & weak)): print(' not sure,', nm, ': counted', f(m & t.unsure, right), '| left out', f(m & ~t.unsure, right), '| of the right ones the rule keeps %.2f' % (m & t.unsure & right).sum().__truediv__(max((m & right).sum(), 1)))
print(' not fit, lit, weak:', f(~fit & weak & (p.light[k, p.i, p.j] > 20), right))
print(' weak, not sure: tolerance x share -> kept, right, kept of the right ones'); m = un & weak
for tol in (2, 5, 10): print('  ', tol, ['%.2f: %d %.2f %.2f' % (q, (m & near(tol, q)).sum(), right[m & near(tol, q)].mean(), (m & near(tol, q) & right).sum() / max((m & right).sum(), 1)) for q in (.25, .375, .5, .625, .75, 1)])
lab, n = nd.label(m & t.unsure & ~right, np.ones((3, 3))); sz = nd.sum(m & t.unsure & ~right, lab, range(1, n + 1)) if n else []; print(' the wrong ones among the counted lie in', n, 'groups, largest', sorted(map(int, sz))[::-1][:6])
lab, n = nd.label(m & ~t.unsure & right, np.ones((3, 3))); sz = nd.sum(m & ~t.unsure & right, lab, range(1, n + 1)) if n else []; print(' the right ones among the left out lie in', n, 'groups, largest', sorted(map(int, sz))[::-1][:6])
# a cure whose truth is known: the light of the right plane, laid into every weak cell where the plane is right (sure or not), and nowhere else
def cured(where):
    B = A.copy(); own = np.kron(np.where(where, k, -1), np.ones((C, C), int)); full = np.full(A.shape[:2], -1); full[:own.shape[0], :own.shape[1]] = own
    for q in np.unique(k[where]): x = full == q; B[x] = np.asarray(w.planes[q])[x]
    return bench.texture(w, B)
def both(a): return int((a.weak & a.sure).sum()), int((a.weak & a.unsure).sum())
all_ = fit & weak & right; b0 = both(t)
for nm, wh in (('every right weak cell mended', all_), ('half of them, by lot', all_ & (np.random.default_rng(1).random(k.shape) < .5))):
    b = cured(wh); b1 = both(b); print(' made cure:', nm, '| truth %.2f' % ((~b.weak)[all_].mean()), '| both counts', b0, '->', b1, 'mended %.2f' % (1 - sum(b1) / sum(b0)), '| sure alone %.2f' % (1 - b1[0] / max(b0[0], 1)))
np.savez(H / f'run/{W}/g.npz', k=k, s=s, s1=s1, fit=fit, weak=weak, un=t.unsure, sure=t.sure)

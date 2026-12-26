"""pits.py: is the pit claim's measure sound? The scarab's kept window, haze on. One card fold (the merge without its clamp); all arms
are then made in numpy, which section 2 of made.py shows to be the card's own result. The author's `near`, today's light and rule are
read from its lights. Written before any figure of it was seen. Lines:
 - 'rule less q': the rule with the very plane that it is judged against left out. If the gain is copied from that plane it goes.
 - placebos to both sides, 12 and 24.
 - 'rule, near+q': the array replaced by the hand-picked sharp plane (what a right array would give).
 - level: mean light over the sharp plane's, for the clamp only lifts."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(4)
import os, pathlib
G = pathlib.Path('G:/strehl-work/tb-review-s3')
os.environ.update(BENCH_PROGRAM='G:/strehl-work/tb-build-s3/bin/strehl-s3d.exe', BENCH_HOME=str(G / 'home'), BENCH_STORE=str(G / 'home'))
sys.path.insert(0, 'G:/strehl-work/tb-review-s3/at-head/scripts')
import numpy as np, bench
from bench.measure import _fine as fine

HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
L = pathlib.Path('G:/strehl-work/tb-build-s3/home/lights')
TWELVE = {(4276, 4444): 134, (3950, 3940): 142, (4137, 4517): 140, (4484, 5320): 124, (4371, 4937): 131, (3990, 4785): 144,
          (4190, 5240): 138, (4290, 4640): 134, (3960, 4561): 142, (3889, 5698): 142, (4866, 4974): 91, (4500, 4720): 126}
w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3/scarab'), os.environ['BENCH_PROGRAM'], G / 'home', 1).wide
near = np.load(L / 'scarab-near.npy')
# No fold is needed: every arm's floor lies at or over that of all planes, so the unclamped light and today's give the same result.
today, rule = np.load(L / 'scarab-today.npy'), np.load(L / 'scarab-rule.npy'); opened = today
n = np.array(w.numbers, 'f4'); x0, y0 = w.where(0, 0)


def cut(a, p, h=32):
    j, i = p[0] - x0, p[1] - y0
    r, c = (np.clip(np.arange(at - h, at + h), 0, m - 1) for at, m in zip((i, j), a.shape))
    return np.asarray(a)[np.ix_(r, c)]


def grain(a, q):
    f, g = (fine(np.ascontiguousarray(v[..., 1], np.float32)) for v in (a, q)); f = f[8:-8, 8:-8]
    best = max((np.corrcoef(f.ravel(), g[8 + i:56 + i, 8 + j:56 + j].ravel())[0, 1], f.std() / g[8 + i:56 + i, 8 + j:56 + j].std()) for i in (-1, 0, 1) for j in (-1, 0, 1))
    return best


arms = ('today', 'rule', 'rule less q', 'rule less q+-1', 'near is q', 'near is q, less q', 'placebo 24', 'placebo -24', 'placebo 12', 'placebo -12', 'q+4 alone')
print('likeness (strength) [level] for each arm;', arms)
table = {}
for p, sharp in TWELVE.items():
    P = np.array([cut(w.planes[k], p) for k in range(len(n))]); q = P[w.numbers.index(sharp)]
    N, o = cut(near[..., None], p)[..., 0], cut(opened, p)
    lo0, hi0 = P.min(0), P.max(0)

    def by(told, out=(), N=N):
        may = np.abs(told[:, None, None] - N[None]) <= 4
        may &= ~np.isin(n, out)[:, None, None]
        lo = np.where(may[..., None], P, np.inf).min(0); lo = np.where(np.isfinite(lo), lo, lo0)
        return np.minimum(np.maximum(o, lo), hi0)
    r = {'today': np.minimum(np.maximum(o, lo0), hi0), 'rule': by(n), 'rule less q': by(n, (sharp,)), 'rule less q+-1': by(n, (sharp - 1, sharp, sharp + 1)),
         'near is q': by(n, (), np.full_like(N, sharp)), 'near is q, less q': by(n, (sharp,), np.full_like(N, sharp)),
         'q+4 alone': P[w.numbers.index(sharp) + 4]}
    for on in (24, -24, 12, -12):
        r[f'placebo {on}'] = by(np.roll(n, -on))
    assert np.array_equal(r['today'], cut(today, p)) and np.array_equal(r['rule'], cut(rule, p)), p
    g = {a: grain(r[a], q) for a in arms}; table[p] = {a: g[a][0] for a in arms}
    print(p, sharp, 'leads', int(cut(near[..., None], p)[32, 32, 0]), ' '.join(f'{a}: {g[a][0]:.2f} ({g[a][1]:.2f}) [{r[a][8:-8, 8:-8, 1].mean() / q[8:-8, 8:-8, 1].mean():.2f}];' for a in arms))
for a in arms[1:]:
    d = np.array([table[p][a] - table[p]['today'] for p in TWELVE])
    print(f'{a:<20} rises by 0.05 or more at {int((d >= .05).sum())} of 12, falls so at {int((d <= -.05).sum())}, median {np.median(d):+.3f}')
d = np.abs(rule - today)[..., 1]; t = np.maximum(today[..., 1], 1)
print('whole window, green: changed', float((d > 0).mean()), 'DN at 50, 90, 99, 99.9 % of all px', np.quantile(d, (.5, .9, .99, .999)).round(2), '; share of px changed by over 10 % and 2 DN', float(((d > .1 * t) & (d > 2)).mean()),
      '; lifted', float((rule > today)[..., 1].mean()), 'lowered', float((rule < today)[..., 1].mean()))
dark = today[..., 1] < 100
print('skin and ground under 100 DN: share', float(dark.mean()), 'mean light today and rule', float(today[..., 1][dark].mean()), float(rule[..., 1][dark].mean()))

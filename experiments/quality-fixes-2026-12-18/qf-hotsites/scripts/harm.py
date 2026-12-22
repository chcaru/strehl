"""qf-hotsites: how many repairs fell on something real, from truth.py's readings.

    python harm.py <truth npz> [<seed> <n>]

A witness is the twin (greens) or, where there is none, the mean of the planes before and after. Real light: the witness
stands over the hot site's ring by 4 sigma and by 10 DN. Took real light: the repaired sample is under the witness by 4
sigma of the difference and by a tenth of the witness's level and 10 DN. The null is the same test on the unmapped site
(6, 10) px away, untouched. With a seed: n repairs drawn at random where the ring is lit (30 DN), and the interval
from resampling whole sites (repairs of one site are not independent)."""
import sys

import numpy as np

T = np.load(sys.argv[1])
var = lambda v: .404 * np.maximum(v, 0) + 1.334 ** 2                                       # noqa: E731
g = lambda k: T[k].astype(np.float64)                                                     # noqa: E731


def witness(pre):
    a = g(pre + 'twin')
    nx = (g(pre + 'before') + g(pre + 'after')) / 2
    return np.where(np.isnan(a), nx, a), np.isnan(a)


def took(v, w):
    s = np.sqrt(var(v) + var(w))
    return (w - v > 4 * s) & (w - v > .1 * np.maximum(w, 0)) & (w - v > 10), (v - w > 4 * s) & (v - w > .1 * np.maximum(w, 0)) & (v - w > 10)


v, new, med = g('v'), g('new'), g('med')
w, second = witness('')
wp, _ = witness('p_')
vp = g('p_v')
sig = np.sqrt(var(med))
ok = np.isfinite(w) & (new != v)
okp = np.isfinite(wp) & np.isfinite(vp)
real = ok & (w - med > 4 * sig) & (w - med > 10)
low, high = took(new, w)
lowp, highp = took(vp, wp)
lit = med >= 30


def line(name, k, kp):
    print('%-36s repairs %5d | on real light %4d | took real light %4d (%.2f %%) | left some excess %4d (%.2f %%) | null, both ways: %.2f %% %.2f %%'
          % (name, k.sum(), (real & k).sum(), (low & k).sum(), 100 * low[k].mean(), (high & k).sum(), 100 * high[k].mean(),
             100 * lowp[kp].mean(), 100 * highp[kp].mean()))


for name, k in (('all', ok), ('dark ring (under 30 DN)', ok & ~lit), ('lit ring', ok & lit), ('lit, twin witness', ok & lit & ~second),
                ('lit, planes beside', ok & lit & second), ('on real light', real), ('ring 30 to 100', ok & lit & (med < 100)),
                ('ring 100 to 300', ok & (med >= 100) & (med < 300)), ('ring over 300', ok & (med >= 300))):
    kp = okp & (np.abs(vp) >= 0) & (k if name != 'on real light' else ok & lit)
    line(name, k, kp)
mid = ((g('low') + g('high')) / 2)[:, None, None] * np.ones_like(v)
if (mid < 20).sum():
    for nm, m in (('under 20 DN mapped', mid < 20), ('20 DN and over', mid >= 20)):
        for lv, r in (('ring under 30', ~lit), ('ring 30 to 100', lit & (med < 100)), ('100 to 300', (med >= 100) & (med < 300)), ('over 300', med >= 300)):
            k, kp = ok & m & r, okp & m & r
            if not k.any() or not kp.any():
                continue
            line(nm + ', ' + lv, k, kp)
            print('     sample less witness, rms of the middle 99 %%: before %.2f, after %.2f, null %.2f DN; median before %.1f, after %.1f' % (
                *(np.sqrt(np.mean(np.clip(q, *np.percentile(q, [.5, 99.5])) ** 2)) for q in ((v - w)[k], (new - w)[k], (vp - wp)[kp])),
                np.median((v - w)[k]), np.median((new - w)[k])))
i = np.argwhere(ok & lit & low)
d = (w - new)[tuple(i.T)]
print('largest losses, DN:', [(int(T['x'][a]), int(T['y'][a]), int(b), int(c), 'was %d now %d witness %d ring %d' % (v[a, b, c], new[a, b, c], w[a, b, c],
                                                                                                          med[a, b, c]))
                              for a, b, c in i[np.argsort(-d)[:8]]])
if len(sys.argv) > 2:
    rng, n = np.random.default_rng(int(sys.argv[2])), int(sys.argv[3])
    q = np.argwhere(ok & lit)
    s = q[rng.choice(len(q), n, replace=False)]
    f = lambda m: int(m[tuple(s.T)].sum())                                                # noqa: E731
    print('drawn %d of %d: on real light %d, took real light %d, left excess %d' % (n, len(q), f(real), f(low), f(high)))
    for nm, m in (('took real light', low), ('left some excess', high), ('null took', lowp)):
        base = okp if nm.startswith('null') else ok
        per = [(int((m & base & lit)[a].sum()), int((base & lit)[a].sum())) for a in range(len(v))]
        per = np.array([p for p in per if p[1]])
        r = per[rng.integers(0, len(per), (4000, len(per)))].sum(1)
        print('  %s, lit ring, all sites: %.2f %%, 95 %% interval %.2f to %.2f %% (%d sites)' % (
            nm, 100 * per[:, 0].sum() / per[:, 1].sum(), *np.percentile(100 * r[:, 0] / r[:, 1], [2.5, 97.5]), len(per)))

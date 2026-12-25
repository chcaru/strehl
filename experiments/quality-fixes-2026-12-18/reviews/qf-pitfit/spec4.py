"""The page's form again with the mask's noise taken from the merge's own variance planes (of the planes that hold the least and the greatest light at a site).   python spec4.py <window>"""
import sys; sys.argv = [sys.argv[0], sys.argv[1], 'base']
import numpy as np, spec3 as s; from spec3 import m, w, B, F, PAGE, W, n
lo = np.full(m.shapes[0], np.inf, F); hi = -lo; vl = np.zeros_like(lo); vh = np.zeros_like(lo)
for q in range(n):
    d = w._read(q); l = .5 * (d[1] + d[2]); a = l < lo; vl[a] = d[-1][a]; lo[a] = l[a]; a = l > hi; vh[a] = d[-1][a]; hi[a] = l[a]
page, M = s.make(s.S['page'], PAGE); s.keep('page', page, M)
print('spread by the merge over spread by hand, at the least light: %s; at the greatest: %s (1, 50, 99, 99.9 %%)' % (*[np.round(np.quantile(np.sqrt(2 * v / (1.8 + .4 * np.maximum(x, 0))), (.01, .5, .99, .999)), 2) for v, x in ((vl, lo), (vh, hi))],))
import types; src = open(s.__file__).read(); a = src.index('def make('); b = src.index('def keep('); code = src[a:b].replace('slo, shi = sp(lo), sp(hi)', 'slo, shi = np.sqrt(2 * vl)[None], np.sqrt(2 * vh)[None]'); assert 'vl' in code
s.vl, s.vh = vl, vh; exec(code, s.__dict__); own, Mo = s.make(s.S['page'], PAGE); s.keep('own-noise', own, Mo)
c = (slice(None), *(slice(150, -150),) * 2); g = hi > 1.5 * 14000; d = np.abs(own - page)[c]; t = s.today; np.save(s.H / f'out/{W}-today.npy', t); moved = np.abs(page - t)[c]
print('mask acts on %.4f by hand, %.4f by the merge\'s noise; means %.4f %.4f; mask differs by over 0.05 on %.4f of the sites' % ((M > 0).mean(), (Mo > 0).mean(), M.mean(), Mo.mean(), (np.abs(M - Mo) > .05).mean()))
G = g[c[1:]]
for name, k in (('some plane over 21,000 DN', G), ('elsewhere', ~G)): print(name, 'share %.4f; the light differs by over 5 DN on %.5f of the values and over 1 %% and 5 DN on %.5f; the form moves %.4f by over 5 DN' % (k.mean(), (d[:, k] > 5).mean(), ((d[:, k] > 5) & (d[:, k] > .01 * page[c][:, k])).mean(), (moved[:, k] > 5).mean()))
g2 = [dict(x, best=x['bestw']) for x in s.S['page']]; exec(src[a:b], s.__dict__); q, Mq = s.make(g2, PAGE); s.keep('best-of-weighted', q, Mq); d = np.abs(q - page)[c]
print('the 1/1000 asked of planes that have a weight: the light differs by over 5 DN on %.5f of the values, by over 1 %% and 5 DN on %.5f; farthest %.0f; mask acts on %.4f, mean %.4f' % ((d > 5).mean(), ((d > 5) & (d > .01 * page[c])).mean(), d.max(), (Mq > 0).mean(), Mq.mean()))
for name, v in (('evidence 2 to 7', dict(ev=(2., 7.))), ('evidence 2 to 7.5', dict(ev=(2., 7.5))), ('nobody 0.9e-3', dict(nobody=.9e-3)), ('noise 1.9 + 0.4 v', dict(noise=(1.9, .4))), ('noise 1.8 + 0.404 v', dict(noise=(1.8, .404)))): x, Mx = s.make(s.S['page'], PAGE | v); s.keep(name.replace(' ', '_'), x, Mx)
from numpy.lib.stride_tricks import sliding_window_view as sw
f = (2 * vl > 1.1 * (1.8 + .4 * np.maximum(lo, 0))) | (2 * vh > 1.1 * (1.8 + .4 * np.maximum(hi, 0))); np.save(s.H / f'out/{W}-fused.npy', f); near = np.pad(f, 16); near = sw(sw(near, 33, 0).any(-1), 33, 1).any(-1); d = np.abs(own - page)[c]; N = near[c[1:]]
print('sites where the merge\'s own noise at an extreme plane is over 1.1 of the hand\'s variance: %.4f; within 16 sites of one: %.4f' % (f.mean(), near.mean()))
for name, k in (('within 16 sites', N), ('farther', ~N)): print('   %s: light over 5 DN off on %.5f of the values, the mask over 0.05 off on %.5f of the sites' % (name, (d[:, k] > 5).mean(), (np.abs(M - Mo)[c[1:]][k] > .05).mean()))

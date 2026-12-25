"""How often the picture of round 4 is still written by the last clamp where the form acts (mask over a half), green, in runs of 20 px or more together: the disc by its own mark, not by its look."""
import sys, numpy as np, last5 as l; from scipy import ndimage as nd; from orient import upright, grid, AT
W = sys.argv[1]; s = l.St(W); X, Y = AT[W]; lo = upright(0, s.low)[..., 1]; e = np.zeros(lo.shape, bool); e[300:-300, 300:-300] = True; old = upright(0, s.sum0)[..., 1]; sp = np.sqrt(1.8 + .4 * np.maximum(lo, 0)); R = {}
for n, kw in (('today', None), ('reviewed', dict(A=0, B=0, C='old', D=0)), ('round 4', {})):
    if kw is None: raw, m = old, None
    else: x, m, L = l.make(s, **kw); raw = upright(0, l.total(L))[..., 1]
    if m is None: mm = grid(l.make(s)[1]) > .5
    out = (raw < lo - 6 * sp) & e & (lo > 40); lab, N = nd.label(out & mm); z = nd.sum(out & mm, lab, range(1, N + 1)); R[n] = (lab, z); print('%s %-9s green over 6 spreads under the least of the planes on %.3f of the px (where that least is over 40 DN), %.3f of those the form acts on (over a half); patches of 20 px and more %d, of 100 and more %d; px in them %d' % (W, n, out[e].mean(), out[mm & e].mean(), (z >= 20).sum(), (z >= 100).sum(), z[z >= 20].sum()), flush=True)
lab, z = R['round 4']; 
for i in np.argsort(-z)[:25]: a = np.nonzero(lab == i + 1); print('   %d,%d: %d px' % (X + np.median(a[1]), Y + np.median(a[0]), z[i]), end=';')
print()

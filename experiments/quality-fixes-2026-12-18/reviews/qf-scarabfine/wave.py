"""Where the review's "finest band" and the lane's sizes truly sit: the filter's own peak, and the middle of the shared power that it lets through."""
from rv import *
import rv
RV = rv._f
g = lambda s, f: np.exp(-2 * np.pi ** 2 * s * s * f * f)
S = {'under 1': (0, .8), '1 to 2': (.8, 1.6), '2 to 4': (1.6, 3.2), 'review': (1.2, float(np.hypot(1.2, 1.5)))}
for name in ('scarab-3', 'scarab-2', 'beetle', 'dragonfly'):
    d = np.load(R / 'out' / f'pairs-{name}.npz'); use = (d['best'] > .5) & (d['alike'] > .9) & (d['rim'] < .25)
    c = ((spectra(d['p_a'])[use] * spectra(d['p_b'])[use].conj()).real * W2)
    c = c / c.sum((1, 2), keepdims=True)                                         # each cell alike
    c = c.mean(0)
    for n, (a, b) in S.items():
        p = c * (g(a, RV) - g(b, RV)) ** 2
        o = np.argsort(RV.ravel()); s = np.cumsum(p.ravel()[o]); s /= s[-1]; q = [RV.ravel()[o][np.searchsorted(s, t)] for t in (.1, .5, .9)]
        print(f'{name:<10} {n:<8} shared power: a tenth over {1/q[0]:.1f} px, half over {1/q[1]:.1f} px, nine tenths over {1/q[2]:.1f} px a wave')

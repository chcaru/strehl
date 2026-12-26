"""The hairs' contrast in the green search: a light on the merge's grid, drawn up to px, by hairtell's own measure."""
import sys, numpy as np, importlib, green as g
def judge(name):
    sys.argv = ['hairtell', name]; import hairtell as h; h = importlib.reload(h)
    def kept(v): v = g.upright(v).repeat(2, 0).repeat(2, 1); return np.array([h.one(v, x) for x in h.P])
    def tell(G, word, v, base=[None]):
        a = kept(v)
        if base[0] is None: base[0] = a; print(name, 'today', np.round(a, 2)); return
        t = base[0]; q = a / t; held = t >= .5; print('   %-10s %-24s %s least of held %.2f (at %d), under 0.9: %d of %d' % (name, word, np.round(a, 2), q[held].min(), np.flatnonzero(held)[q[held].argmin()], (q[held] < .9).sum(), held.sum()), flush=True)
    return tell

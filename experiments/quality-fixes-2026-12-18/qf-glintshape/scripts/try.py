"""python try.py <window,...> "<name>=<expression of forms, with G>" ...   the quick figures of green.Judge and hairgreen for each."""
import gc, sys, green as g, hairgreen as hg, forms; from forms import *
def cr():
    import cross as c, json, numpy as np; P = json.load(open(c.OUT / 'ref/cross.json')); w = c.window('scarab'); own = {k: np.asarray(w.planes[k][..., 1]).copy() for k in {p['plane'] for p in P}}
    def tell(G, n, v): v = g.upright(v).repeat(2, 0).repeat(2, 1); k = c.kept(v, None, P, own); print('   cross %-20s on the glint %s | held %d, mean %.2f' % (n, np.round(k[:, 0], 2), (k[:, 0] >= .5).sum(), np.nanmean(k[:, 0])), flush=True)
    return tell
def run(windows, F, **kw):
    out = {}
    for W in windows.split(','):
        G = g.Green(W); print('==', W)
        if W in ('nine', 'eighteen'): J = hg.judge(W); J(G, 'today', G.light(G.level)); tell = lambda n, v: J(G, n, v)
        elif W == 'cross': J = cr(); J(G, 'today', G.light(G.level)); tell = lambda n, v: J(G, n, v)
        else: J = g.Judge(G); J.tell('today', G.light(G.level)); tell = J.tell
        for n, e in F.items(): f = eval(e, dict(vars(forms), G=G)); v = G.light(G.merge(f[0] if isinstance(f, tuple) else f, **kw)); tell(n, v); out[W, n] = v; del v
        del G, J, tell; gc.collect()
    return out
if __name__ == '__main__': a = sys.argv[1:]; run(a[0], dict(x.split('=', 1) for x in a[1:]))

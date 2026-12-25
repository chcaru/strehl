"""python try.py <window,...> "<name>=<expression of forms, with G>" ...   the quick figures of green.Judge and hairgreen for each."""
import gc, sys, green as g, hairgreen as hg, forms; from forms import *
def run(windows, F, **kw):
    out = {}
    for W in windows.split(','):
        G = g.Green(W); print('==', W)
        if W in ('nine', 'eighteen'): J = hg.judge(W); J(G, 'today', G.light(G.level)); tell = lambda n, v: J(G, n, v)
        else: J = g.Judge(G); J.tell('today', G.light(G.level)); tell = J.tell
        for n, e in F.items(): v = G.light(G.merge(eval(e, dict(vars(forms), G=G)), **kw)); tell(n, v); out[W, n] = v; del v
        del G, J, tell; gc.collect()
    return out
if __name__ == '__main__': a = sys.argv[1:]; run(a[0], dict(x.split('=', 1) for x in a[1:]))

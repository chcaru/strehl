"""Guards by the site's own sharpest shot, relative to its light. H, H2, G, beetle, and the twelve largest changes, for today (lowpass 4) and ring 8."""
from sim import *
from cls import places, miss
H2 = dict(scarab=[(4869, 4976, 'light')], dragonfly=[(3274, 3108, 'light'), (2794, 3190, 'fold'), (2836, 2718, 'haze')], beetle=[])
S = {}
for n in ('dragonfly', 'beetle', 'scarab'):
    l = Layer(n); z = np.load(ME/f'stack/{n}-own.npz'); V = np.load(ME/f'stack/{n}-v.npy', mmap_mode='r'); L0 = np.asarray(l.L[l.K//2]).ravel()[::97]; b, a = np.polyfit(L0, np.asarray(V[l.K//2]).ravel()[::97], 1); l.sd = np.sqrt(np.maximum(a+b*np.maximum(l.m, 0), .1))
    rel = lambda q: np.maximum(box((q-blur(q, 1.))**2, 2)-0, 0)/np.maximum(box(q, 2), 1.)**2
    l.s, l.light, l.rm, l.rg, l.v1 = z['rel_s'], z['rel_l'], rel(l.m), rel(l.g), np.load(ME/f'stack/{n}-guard.npy'); S[n] = (l, Arm(l, 'lowpass', 4), Arm(l, 'layer', 8))
def g3(l, tol=.12, lo=.4, hi=.7, more=(1.5, 3.), r=2, gr=0):
    hold = np.clip(2-np.abs(l.m-l.light)/np.maximum(l.light, 1e-6)/tol, 0, 1)*(l.light > 0); hold = np.clip((box(hold, r)-lo)/(hi-lo), 0, 1); q = np.minimum(l.s, l.rm)/np.maximum(l.rg, 1e-9); s = hold*np.clip((np.log(np.maximum(q, 1e-9))-np.log(more[0]))/np.log(more[1]/more[0]), 0, 1)
    return box(big(s, gr) if gr else s, 1)
def draw(l, A, g, refuse):
    if refuse is None: return A.draw(g)
    c0 = A.core, A.mask, A.k; c = A.core*(1-refuse); A.core = c.astype(F); A.mask = np.where(l.den > 0, box(big(A.core, A.R), A.R//2), 0); A.k = big(A.core, 1); q = A.draw(g); A.core, A.mask, A.k = c0; return q
def judge(tag, f, refuse=False):
    print(tag)
    for n, (l, *arms) in S.items():
        g = f(l); o = []
        for A in arms:
            p, q = A.draw(), draw(l, A, g, g if refuse else None); h = []
            for P in PLACES[n]: i, j = map(int, l.w.site(*P)); c = np.s_[max(j-6, 0):j+7, i-6:i+7]; h.append(share(q, l.m, i, j) if n != 'scarab' else q[c].sum()/p[c].sum())
            h = '%.3f..%.3f' % (min(h), max(h)) if n == 'scarab' else ' '.join('%.2f' % x for x in h)
            for x, y, w in H2[n]:
                i, j = map(int, l.w.site(x, y)); c = np.s_[j-3:j+4, i-3:i+4]
                if w == 'light': b = np.percentile(l.m[j-12:j+13, i-12:i+13], 30); h += ' L%.2f' % ((q[c]-b).clip(0).sum()/(l.m[c]-b).clip(0).sum())
                elif w == 'fold': h += ' F%.2f' % share(q, l.m, i, j, 6)
                else: c = np.s_[j-12:j+13, i-12:i+13]; u = (np.abs(q-l.m) > 4*l.sd)[c] & (A.k[c] < .5); h += ' Z%d' % u.sum()
            v = [miss(l.L, q, *x)[0]/miss(l.L, p, *x)[0] for x in places(q, p)]; o.append(h+' +%d-%d' % (sum(x < .95 for x in v), sum(x > 1.05 for x in v)))
        print('   ', n, ' || '.join(o), '| mask spared %.2f %.2f' % tuple(float((A.mask*g).sum()/A.mask.sum()) for A in arms), flush=True)
if __name__ == '__main__':
    judge('none', lambda l: np.zeros(l.m.shape, F)); judge('v1', lambda l: l.v1); judge('v1 refusing cores', lambda l: l.v1, True)
    for k in (dict(), dict(gr=1), dict(lo=.25, hi=.5), dict(lo=.55, hi=.85), dict(r=3), dict(more=(1, 2)), dict(more=(3, 6)), dict(tol=.2, lo=.6, hi=.85)): judge(f'v3 {k}', lambda l: g3(l, **k))
    judge('v3 + v1', lambda l: np.maximum(l.v1, g3(l))); judge('v3 + v1 refusing', lambda l: np.maximum(l.v1, g3(l)), True)

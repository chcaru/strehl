"""Both rules in one replay.  python pair.py read <window> cure <name>=<form> ...  -> <window>/pair/cure.pt, form-<name>.pt : each rule's new levels and what its place needs.
The pit cure is round 4, from q3-spec.md alone. Class Pair does the last steps from those files, in seconds."""
import sys, numpy as np, torch, green as g, forms, full
from full import Full, B, TT, D
KEYS = {0: ((2, .7),), 1: ((2, .7), (3, .25)), 2: ((3, .5),), 3: ((4, .5),)}; N = lambda v: 1.8 + .4 * v.clamp(min=0)
def read_cure(s, shift=0):
    """Steps 1 to 3 of the page; ulow and uhigh of round 4, D. shift: the keys of the plane so many further (the placebo)."""
    G = s.G; now = [g.reduce]; a = TT(B.lifted(torch.minimum(torch.maximum(s.sum0, s.low), s.high).numpy()))[4:5]; now = [a[0]]
    for _ in range(5): a = g.reduce(a); now.append(a[0])
    now = [x.clamp(min=0) for x in now]; most = {j: G.held[j].amax(0).clamp(min=1 / 16) for j in (2, 3, 4)}; coarse = [g.expand(now[k + 1][None], G.sh[k])[0] for k in (0, 1)]
    num = [torch.zeros(12, *G.sh[k]) for k in range(4)]; den = [torch.zeros(G.sh[k], dtype=torch.float64) for k in range(4)]; best = [torch.zeros(G.sh[k]) for k in range(4)]; lo = torch.full(G.sh[0], 1e9); hi = -lo; ul = torch.ones(G.sh[0]); uh = ul.clone()
    for q in range(G.n):
        p = s.w._read(q); luma, var = TT(.5 * (p[1] + p[2])), TT(p[-1].copy()); r = var / (N(luma) / 2)
        k = luma < lo; lo[k] = luma[k]; ul[k] = r[k]; k = luma > hi; hi[k] = luma[k]; uh[k] = r[k]; own = [G.g[j][q].clamp(min=0) for j in range(6)]; a = TT(B.lifted(p[:-1])); z = int((q + shift) % G.n)
        for k in range(4):
            b = g.reduce(a); L = a - g.expand(b, G.sh[k]); a = b; f = torch.ones(G.sh[k])
            for j, h in KEYS[k]: f = f * (G.up(G.held[j][z] / most[j], j, k)[0].clamp(min=0) / h).clamp(max=1) ** 16
            d = 0
            for j in (k + 1, k + 2):
                if j <= 5: x = torch.log((own[j] + 20) / (now[j] + 20)); d = d + G.up(torch.where(x > 0, ((x - .5).clamp(min=0) / .1) ** 2, (x / 100) ** 2), j, k)[0].clamp(min=0)
            if k < 2: d = d * (1 - (-torch.log((own[k] + 20) / (coarse[k] + 20)) / .3).clamp(0, 1))
            f = f * torch.exp(-d.clamp(max=60)); w = G.w[k][q]; best[k] = torch.maximum(best[k], torch.where(w > 0, f, torch.zeros(()))); v = w.double() * f; num[k] += v.float() * L; den[k] += v
    new = []
    for k in range(4):
        t = torch.where(den[k] > 0, s.mean[k] + G.b[k] * (num[k] / den[k].clamp(min=1e-38).float() - s.mean[k]), s.mean[k]); u = (torch.log(best[k].clamp(min=1e-38) / 1e-12) / np.log(1e9)).clamp(0, 1); new.append(s.level[k] + u * (t - s.level[k]))
    return dict(new=new, ul=ul, uh=uh, most2=most[2])
def read_forms(s, F, power={}):
    """The levels of several forms in one read, twelve channels, split; power: a form's weight is today's to that power (1 today's own, 0 the shares alone)."""
    G = s.G; dt = lambda k: torch.float64 if k > 1 else torch.float32; num = {n: [torch.zeros(12, *G.sh[k], dtype=dt(k)) for k in range(8)] for n in F}; den = {n: [torch.zeros(G.sh[k], dtype=torch.float64) for k in range(8)] for n in F}; two = {n: torch.zeros(G.sh[0], dtype=torch.float64) for n in F}
    for q in range(G.n):
        a = TT(B.lifted(s.w._read(q)[:-1]))
        for k in range(8):
            if k == 7: L = a
            else: b = g.reduce(a); L = a - g.expand(b, G.sh[k]); a = b
            w = G.w[k][q].double()
            for n, f in F.items(): p = power.get(n, 1); v = (w if p == 1 else w.pow(p) if p else 1.) * f(q, k).double(); num[n][k] += v.to(dt(k)) * L; den[n][k] += v; k or two[n].add_(v * v)
    out = {}
    for n in F: out[n] = [torch.where(d > 1e-30, (s.mean[k] + G.b[k] * (num[n][k] / d.clamp(min=1e-300).to(dt(k)) - s.mean[k])).float(), s.level[k]) for k, d in enumerate(den[n])]
    s.count = {n: (den[n][0] ** 2 / two[n].clamp(min=1e-300)).float() for n in F}; return out
class Pair:
    def __init__(s, W): s.s = Full(W, light=True); s.W = W; s.D = s.s.D / 'pair'; s.cure = torch.load(s.D / 'cure.pt'); s.F = {}; s.sh = s.s.G.sh
    def form(s, n):
        if n not in s.F: s.F = {n: torch.load(s.D / f'form-{n}.pt')}
        return s.F[n]
    def out(s, x): c = s.cure; return torch.maximum((s.s.low - x) / (N(s.s.low) * c['ul']).sqrt(), (x - s.s.high) / (N(s.s.high) * c['uh']).sqrt()).amax(0)
    def total(s, L): return TT(B.unlifted(s.s.collapse(L).numpy()))
    @staticmethod
    def calm(L, mean, times=2., passes=1, only=None):
        """Step 6's differences: from the mean of all planes from 4 px up; at 2 px the smooth part taken away `times` times, never more than is there."""
        L = [x.clone() for x in L]
        for k in range(1, 8): L[k][D] = mean[k][D]
        x = L[0][D] - mean[0][D]; e = x
        for _ in range(passes): e = g.smooth(e)
        L[0][D] = L[0][D] - torch.where(e * x > 0, x.sign() * torch.minimum(times * e.abs(), x.abs()), torch.zeros(())); return L
    def mix(s, base, new, m):
        L = []; mk = m[None]
        for k in range(8): L.append(base[k] + mk * (new[k] - base[k]) if k < len(new) else base[k]); mk = g.reduce(mk)
        return L
    def place(s, base, times=2.):
        """Steps 4 and 5, for the sum that `base` makes: where the cure acts."""
        raw = s.total(base); o0 = s.out(raw); m = torch.nn.functional.max_pool2d(((o0 - 6) / 6).clamp(0, 1)[None, None], 9, 1, 4)[0]; m = g.smooth(g.smooth(m))[0]
        m = m * s.s.G.up((torch.log(s.cure['most2'] / 2) / np.log(4)).clamp(0, 1), 2, 0)[0].clamp(min=0); o1 = s.out(s.total(s.calm(s.mix(base, s.cure['new'], m), s.s.mean, times)))
        x = ((o1 / o0.clamp(min=2) - .5) / .5).clamp(0, 1) * ((o1 - 2) / 2).clamp(0, 1); return m * (1 - g.smooth(x[None])[0])
    def make(s, form=None, order='form over', times=2., passes=1, reach=None):
        """order: 'cure' alone; 'form' alone; 'form over': the cure from today, the form over it; 'cure over': the form first, the cure where the form's own sum still lies out of range; 'cure today': the form first, the cure in its place from today."""
        base = s.s.level
        if order == 'cure': m = s.place(base, times); L = s.mix(base, s.cure['new'], m); mf = None
        else:
            f = s.form(form); new, mf = f['new'], f['m']
            if order == 'form': L = s.mix(base, new, mf); m = None
            elif order == 'form over': f = new = None; s.F = {}; m = s.place(base, times); L = s.mix(base, s.cure['new'], m); s.cure = {k: v for k, v in s.cure.items() if k != 'new'} if s.W == 'dragonfly' else s.cure; new = s.form(form)['new']; s.F = {}; L = s.mix(L, new, mf); f = new = None
            else: L = s.mix(base, new, mf); m = s.place(L if order == 'cure over' else base, times); L = s.mix(L, s.cure['new'], m)
        if times is not None: L = s.calm(L, s.s.mean, times, passes)
        t = s.total(L); return torch.minimum(torch.maximum(t, s.s.low), s.s.high), t, m, mf
    def keep(s, n, r):
        v, t, m, mf = r; d = s.s.D; np.save(d / f'v-{n}.npy', s.s.upright(v).astype(np.float32)); np.save(d / f'p-{n}.npy', v.numpy()); np.save(d / f'sum-{n}.npy', s.s.upright(t)[..., 1].astype(np.float32)); one = torch.zeros(s.sh[0]); np.save(d / f'm-{n}.npy', torch.maximum(one if m is None else m, one if mf is None else mf).numpy())
if __name__ == '__main__' and sys.argv[1] == 'read':
    W = sys.argv[2]; s = Full(W); P = s.D / 'pair'; P.mkdir(exist_ok=True)
    F, M, Q = {}, {}, {}                                       # "<name>[@power]=<form>"
    for a in sys.argv[3:]:
        if a.startswith('cure'): torch.save(read_cure(s, int(a[4:] or 0)), P / f'{a}.pt'); print(W, a, 'read', flush=True); continue
        n, e = a.split('=', 1); n, _, p = n.partition('@'); F[n], M[n] = eval(e, dict(vars(forms), G=s.G)); Q[n] = float(p or 1)
    if F:
        new = read_forms(s, F, Q)
        for n in F: torch.save(dict(new=new[n], m=M[n].float(), count=s.count[n], core=s.G.core.float()), P / f'form-{n}.pt'); print(W, n, 'read', flush=True)
if __name__ == '__main__' and sys.argv[1] == 'make':                                                   # python pair.py make <window> "<name>=<arguments of make>" ...
    p = Pair(sys.argv[2])
    for a in sys.argv[3:]: n, e = a.split('=', 1); p.keep(n, eval(f'p.make({e})')); print(sys.argv[2], n, 'made', flush=True)

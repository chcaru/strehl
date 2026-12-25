"""A form in full colour: python full.py <window> "<name>=<expression>" ... -> <window>/v-<name>.npy (upright, before the glint layer), m-<name>.npy (where it acts), new-<name>-<k>.npy (its levels)
An expression makes (factor, mask) from G. Every plane is read once for all forms. FINISH: diff 'own', the nine site differences from the chosen planes; 'mean', from the mean of all planes from 4 px up and their smooth part taken away at 2 px, as the pit form does, where the form acts."""
import sys, importlib, numpy as np, torch, green as g, forms, bench; from forms import *
B = importlib.import_module('bench.replay'); B.THREADS = 2; TT = torch.from_numpy; SIZES = range(8); D = [i for i in range(12) if i not in (0, 4, 5)]
class Full:
    def __init__(s, W, shift=0, light=False):
        s.G = g.Green(W, light); s.W = W; s.D = s.G.D
        if W in ('nine', 'eighteen', 'cross'): from plant import planted as opened
        else: from common import window as opened
        s.w = opened(W); s.level = [TT(np.load(s.D / f'level{k}.npy')) for k in range(8)]; s.mean = [TT(np.load(s.D / f'mean{k}.npy')) for k in range(8)]
        s.low, s.high, s.sum0 = (TT(np.load(s.D / f'{n}.npy')) for n in ('low', 'high', 'sum0'))
        if __import__('os').environ.get('BASE') == 'r4':       # over the pit cure's round 4 in place of today: its picture, cut into the same sizes (its sum before the clamp is not kept)
            from common import REF; v = np.rot90(np.load(REF / f'{W}-q3-r4.npy'), -s.w.turn); p = np.stack([v[dy::2, dx::2, c] for dx, dy, c in s.w.about['sites']]); assert np.abs(s.upright(TT(p.copy())) - np.load(REF / f'{W}-q3-r4.npy')).max() == 0
            a = TT(B.lifted(p.copy())); mine, s.level = s.level, []
            for k in range(7): b = g.reduce(a); s.level.append(a - g.expand(b, s.G.sh[k])); a = b
            s.level.append(a); s.level[4:] = mine[4:]          # that form leaves today's sizes from 32 px on; its picture's own hold what the last clamp wrote
    def new(s, F, sizes=SIZES):
        """{name: factor} -> {name: {k: level}}, with the averaging gate as it stands; nobody let in: today's level."""
        s.group = {}; G = s.G; num = {n: {k: torch.zeros(12, *G.sh[k], dtype=torch.float64 if k > 1 else torch.float32) for k in sizes} for n in F}; den = {n: {k: torch.zeros(G.sh[k], dtype=torch.float64) for k in sizes} for n in F}; top = {n: {k: torch.zeros(G.sh[k], dtype=torch.float64) for k in sizes} for n in F}
        even = {n: torch.zeros(9, *G.sh[0]) for n in F}; whole = {n: torch.zeros(9, *G.sh[0]) for n in F}; one = {n: {k: torch.zeros(G.sh[k], dtype=torch.float64) for k in sizes} for n in F}; DT = torch.tensor(D)
        for q in range(G.n):
            a = TT(B.lifted(s.w._read(q)[:-1])); full = a; lap = {}
            for k in range(max(sizes) + 1):
                if k == 7: lap[k] = a; break
                b = g.reduce(a); lap[k] = a - g.expand(b, G.sh[k]); a = b
            for k in sizes:
                w = G.w[k][q].double()
                for n, f in F.items(): v = w * f(q, k).double(); num[n][k] += (v.to(num[n][k].dtype) * lap[k]); den[n][k] += v; u = f(q, k).double(); one[n][k] += u; k or whole[n].add_(v.to(torch.float32) * full[DT]); k or even[n].add_(u.to(torch.float32) * full[DT])
        out = {}
        for n in F:
            out[n] = {}
            for k in sizes: d = den[n][k]; t = num[n][k] / d.clamp(min=1e-300).to(num[n][k].dtype); t = s.mean[k] + G.b[k] * (t - s.mean[k]); out[n][k] = torch.where(d > 1e-30, t.to(torch.float32), s.level[k])
            d = den[n][0].clamp(min=1e-300).to(torch.float32); e = even[n] / one[n][0].clamp(min=1e-12).to(torch.float32); s.group[n] = e + G.b[0] * (whole[n] / d - e); s.group[n][:, den[n][0] <= 1e-30] = 0
        return out
    def finish(s, new, m, diff='own', group=None):
        L = [x.clone() for x in s.level]; mk = m[None].float()
        for k in range(8):
            if k in new:
                x = new[k].clone()
                if diff == 'one': x[D] = group if k == 0 else 0  # the nine differences in one piece, unsplit, from the planes that the 2 px size takes
                if diff in ('calm', 'calm2'):                    # and without what of them holds along more than a few samples: a weave over the light, that the shots of one plane bring
                    if k: x[D] = 0
                    else:
                        d0 = group
                        for _ in range(1 if diff == 'calm' else 2):
                            e = d0
                            for _ in range(4): e = g.smooth(e)
                            d0 = d0 - e
                        x[D] = d0
                if diff == 'mean' and k: x[D] = s.mean[k][D]
                if diff == 'mean' and not k:
                    e = x[D] - s.mean[0][D]
                    for _ in range(4): e = g.smooth(e)
                    x[D] = x[D] - e
                L[k] = L[k] + mk * (x - L[k])
            mk = g.reduce(mk)
        total = TT(B.unlifted(s.collapse(L).numpy())); return torch.minimum(torch.maximum(total, s.low), s.high), total
    def collapse(s, L):
        a = L[7]
        for k in range(6, -1, -1): a = g.expand(a, s.G.sh[k]) + L[k]
        return a
    def upright(s, x): return s.w._stand(bench._picture(s.w, x.numpy()))
if __name__ == '__main__':
    W = sys.argv[1]; s = Full(W); G = s.G; F, M = {}, {}
    for a in sys.argv[2:]: n, e = a.split('=', 1); F[n], M[n] = eval(e, dict(vars(forms), G=G))
    new = s.new(F)
    for n in F:
        if 'KEEP' in __import__('os').environ: torch.save((new[n], s.group[n], M[n]), s.D / f'pre-{n}.pt')
        for diff in ('one',): v, t = s.finish(new[n], M[n], diff, s.group[n]); np.save(s.D / f'v-{n}.npy', s.upright(v).astype(np.float32)); np.save(s.D / f'sum-{n}.npy', s.upright(t)[..., 1].astype(np.float32)); np.save(s.D / f'm-{n}.npy', M[n].numpy())
        print(W, n, 'acts on %.3f of the sites, wholly on %.3f' % ((M[n] > .01).float().mean(), (M[n] > .95).float().mean()), flush=True)

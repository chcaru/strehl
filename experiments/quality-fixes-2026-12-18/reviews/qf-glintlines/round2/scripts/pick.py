import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
"""The places of rule.txt, from the arrays in cols/ (or the author's, with `author`). Also counts the glint tops that lose light with each guard. Shows no picture."""
import re; sys.path.insert(0, 'G:/strehl-work/qf-review-glintlines/py'); from w import *; from scipy import ndimage as nd
AU = 'author' in sys.argv; HIS = dict(today='today', r1='today+guard', r2='today+guard3'); HIS['layer-off'] = 'layer-off'
arr = lambda n, a: np.load(R/f'qf-glintlines/fin/{n}/{HIS[a]}.npy' if AU else G/f'cols/{n}/{a}.npy')
rt = lambda v: np.sqrt(np.maximum(v, 0)); SPENT = json.loads((R/'qf-glintlines/work/spent.json').read_text()); D = {}; T = {}
rec = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-glintlines/experiments/quality-fixes-2026-12-18/reviews'); txt = (rec/'qf-glintlines.md').read_text(encoding='utf8')+''.join(f.read_text(encoding='utf8') for f in (rec/'qf-glintlines/scripts').glob('*.py'))
mine = [(int(a), int(b)) for a, b in re.findall(r'\b(\d{4})[,-] ?(\d{4})\b', txt)]+[(q['x'], q['y']) for q in json.loads((rec/'qf-glintlines/scripts/s-key.json').read_text()).values()]
for n in ('dragonfly', 'scarab', 'beetle'):
    X, Y = corner(WIN[n]); A = {a: arr(n, a) for a in ('today', 'r1', 'r2', 'layer-off')}; H, W = A['today'].shape[:2]; f = json.loads((R/f'qf-glintlines/work/twelve-{n}-today3.json').read_text())+json.loads((R/f'qf-glintlines/work/twelve-{n}-today2.json').read_text())
    spent = [tuple(p) for p in SPENT[n]]+[(q['x'], q['y']) for q in f]+mine; S = {}; used = []; inside = lambda x, y: 256 <= x-X < W-256 and 256 <= y-Y < H-256
    free = lambda x, y, more: all(np.hypot(x-u, y-v) >= 60 for u, v in spent+more)
    for deck, a, b, m in (('S', 'today', 'r2', 12), ('D', 'r1', 'r2', 8)):
        d = nd.uniform_filter(np.sqrt(((rt(A[a])-rt(A[b]))**2).sum(-1)), 7); pk = np.argwhere((d == nd.maximum_filter(d, 21)) & (d > .001)); pk = pk[np.argsort(-d[tuple(pk.T)])]; got = []
        for y, x in pk:
            x, y, v = int(x)+X, int(y)+Y, float(d[y, x])
            if inside(x, y) and free(x, y, used+got): got.append((x, y)); S.setdefault(deck, []).append((x, y, round(v, 4)))
            if len(got) == m: break
        used += got
    g = nd.gaussian_filter(A['today'][..., 1], .7); med = nd.zoom(nd.median_filter(g[::4, ::4], 9), 4, order=1)[:H, :W]; med = np.pad(med, ((0, H-med.shape[0]), (0, W-med.shape[1])), 'edge')
    ch = nd.maximum_filter(np.abs(A['today']-A['layer-off']).max(-1), 5) > 1e-5; top = (g == nd.maximum_filter(g, 9)) & (g > 4*np.maximum(med, 1e-5)) & ch; L = {a: nd.uniform_filter(A[a][..., 1], 5) for a in A}; P = np.argwhere(top); P = P[(P[:, 0] > 40) & (P[:, 1] > 40) & (P[:, 0] < H-40) & (P[:, 1] < W-40)]; t0 = L['today'][tuple(P.T)]; out = {}
    for a in ('r1', 'r2'):
        r = L[a][tuple(P.T)]/t0; out[a] = r; print(n, a, f'tops {len(P)}; lose over 1 %: {(r < .99).sum()} ({100*(r < .99).mean():.1f} %), over 5 %: {(r < .95).sum()}, over 20 %: {(r < .8).sum()}; gain over 1 %: {(r > 1.01).sum()}, over 20 %: {(r > 1.2).sum()}', flush=True)
    r = out['r2']; o = np.argsort(r); got = []
    for i in o:
        y, x = P[i]; x, y = int(x)+X, int(y)+Y
        if inside(x, y) and free(x, y, used+got) and r[i] < .99: got.append((x, y)); S.setdefault('G', []).append((x, y, round(float(r[i]), 4)))
        if len(got) == 4: break
    T[n] = [(int(P[i][1])+X, int(P[i][0])+Y, round(float(out['r1'][i]), 4), round(float(r[i]), 4), round(float(t0[i]), 4)) for i in o[:60]]; D[n] = S; print(n, {k: len(v) for k, v in S.items()}, 'changes S', S['S'][0][2], S['S'][-1][2], 'D', S['D'][0][2], S['D'][-1][2], 'G', [q[2] for q in S.get('G', [])], flush=True)
name = 'places-author' if AU else 'places'; (G/f'r2/{name}.json').write_text(json.dumps(D)); (G/f'r2/{name}-tops.json').write_text(json.dumps(T))

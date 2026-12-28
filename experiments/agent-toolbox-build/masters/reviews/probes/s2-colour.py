"""The short look at the colour line: own and crossed records, the fourteen unseen restorations, tints at three windows, all with kept folds. No card."""
from common import *
import importlib, collections; fool = importlib.import_module('p2-fool'); S = collections.Counter(); part = []
def folds(n, what):
    G = {p.stem.split(f'{what}-', 1)[1].replace('_', ' ', 1): np.load(p) for p in sorted((R / 'out').glob(f'{n}-{what}-with*.npy'))}; return {k: G[k] for k in sorted(G, key=lambda k: k != 'with all')}
def note(what, q, *more):
    S[what, q.holds is True] += 1; g = q.figures; print(what, *more, q.holds, q.kind, 'green %.4f red %.4f blue %.4f' % (g['light'], g['red'], g['blue']), flush=True); return max(abs(g[c] / g['light'] - 1) for c in ('red', 'blue'))
for n in WIN:
    w = opened(n); A = {k: L.cut(v, w) for k, v in {'N': N, 'C': C, 'T': T}.items()}; G = {k: folds(n, k) for k in A}
    for a in A:
        for g in G:
            p = note('own' if a == g else 'crossed', fool.ask(A[a], w, G[g]), n, a, 'on', g)
            if a == g: part.append(p)
    for f in sorted((R / 'out').glob(f'{n}-other-*.npy')):
        right = f.stem.endswith('right'); p = note('unseen right' if right else 'unseen, lift missing', fool.ask(np.load(f), w, G['N']), f.stem)
        if right: part.append(p)
    for c, name in ((0, 'red'), (2, 'blue')):
        for x in (-3, -2, -1.5, -1, -.8, -.5, .5, .8, 1, 1.5, 2, 3):
            k = np.ones(3, np.float32); k[c] = 1 + x / 100; note(f'tint {abs(x)} %', fool.ask(A['N'] * k, w, G['N']), n, name, x)
    for r, b in ((1.01, .99), (1.005, .995), (.99, .99)): note('two colours', fool.ask(A['N'] * np.float32([r, 1, b]), w, G['N']), n, r, b)
print('sound renders part by', [round(p, 5) for p in part], 'most', max(part))
for (k, ok), v in sorted(S.items(), key=str): print(f'{k}: {"passed" if ok else "refused"} {v}')

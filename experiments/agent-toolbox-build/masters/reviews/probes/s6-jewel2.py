"""Point 7, on: crossed against each other's folds, how large the rest is, how much of the picture was asked, and whether place and shots are of one record. No card."""
from common import *
import importlib; fool = importlib.import_module('p2-fool')
w = opened.__globals__['window']
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): w = window(W + 'tb3-window/store3/beetle', store=str(R / 'store'))
P = {'newest': W + 'qf-pitcard/whole/beetle-cure/master.tiff', 'control0': W + 'qf-pitcard/whole/beetle-unset/master.tiff'}; at = L._inside(w)
G = {k: {p.stem.split(f'jewel-{k}-')[1]: np.load(p) for p in sorted((R / 'out').glob(f'jewel-{k}-with*.npy'))} for k in P}; G = {k: {n: g[n] for n in sorted(g, key=lambda n: n != 'with_all')} for k, g in G.items()}
A = {k: L.cut(p, w) for k, p in P.items()}
for k in P:
    f = G[k]['with_all']; d = np.abs(A[k] - f)[at] * 65535; near = L._glints(A[k], f)[at]
    print(k, 'inside', d.shape[:2], 'share of the picture %.2f %%' % (100 * d.shape[0] * d.shape[1] / (9504 * 6336)), 'of 65535: 99 %% %.2f greatest %.1f; away from glints 99.9 %% %.2f greatest %.1f; px beside glints %.1f %%' % (np.quantile(d, .99), d.max(), np.quantile(d[~near], .999), d[~near].max(), 100 * near.mean()), 'white', float(A[k].max()), 'middle of green', float(np.median(A[k][at][..., 1])))
    o = 'control0' if k == 'newest' else 'newest'; q = fool.ask(A[k], w, G[o]); print('  on the folds of the other:', q.holds, q.kind, {n: v for n, v in q.way.items()}, 'cells %.3f' % q.figures['cells'])
s = {k: first_look(p) for k, p in P.items()}; print('one stack', s['newest'].shots == s['control0'].shots, 'one map', s['newest'].placing == s['control0'].placing, 'the map of the window is it', any(str(w.about['map_sha256'])[:12] in str(v.placing) for v in s.values()), type(s['newest'].placing).__name__, s['newest'].program)
print('  given or measured:', F_.beyond({'x': 1}) if False else '', w.build[:12])
for tint in (1.01, .99):
    for c in (0, 2):
        t = np.ones(3, np.float32); t[c] = tint; print('tint', c, tint, fool.ask(A['newest'] * t, w, G['newest']).kind)

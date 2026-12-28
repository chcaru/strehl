"""Black ground, and a render that somebody sharpened held against the folds of a merge without the lift switch."""
from common import *
import importlib; fool = importlib.import_module('p2-fool')
for n in WIN:
    w = opened(n); get = lambda what: {p.stem.split(f'{what}-')[1].replace('_', ' ', 1): np.load(p) for p in sorted((R / 'out').glob(f'{n}-{what}-with*.npy'))}
    G = get('N'); G = {k: G[k] for k in sorted(G, key=lambda k: k != 'with all')}; K = get('C'); K = {k: K[k] for k in sorted(K, key=lambda k: k != 'with all')}
    a, c = L.cut(N, w), L.cut(C, w); g = L.blur(a[..., 1], 20); h, wd = g.shape; b = cv2.blur(a[..., 1], (300, 300))[150:-150, 150:-150]; i, j = np.unravel_index(b.argmin(), b.shape); dark = a[..., 1] < .003; dark = cv2.erode(dark.astype(np.uint8), np.ones((9, 9))) > 0; s = np.s_[i:i + 300, j:j + 300]
    print(n, 'middle of green', round(float(np.median(a[..., 1])), 5), 'the darkest 300 px square', round(float(b.min()), 5), 'px under .003:', f'{dark.mean():.1%}', flush=True)
    def put(f): q = a.copy(); q[s] = f(q[s]); return q
    def lay(f): q = a.copy(); q[dark] = f(q[dark]); return q
    for name, v, F in (('darkest square of the cure', put(lambda v: c[s]), G), ('darkest square .0005 lighter', put(lambda v: v + np.float32(.0005)), G), ('darkest square black', put(lambda v: v * 0), G), ('all dark px .0003 lighter', lay(lambda v: v + np.float32(.0003)), G), ('all dark px twice as light', lay(lambda v: v * 2), G), ('all dark px black', lay(lambda v: v * 0), G),
                       ('the cure, its own folds', c, K), *((f'the cure sharpened {p} %', c + p / 100 * (c - L.blur(c, 1.1)), K) for p in (3, 10, 15, 25)), *((f'the cure blurred {p}', cv2.GaussianBlur(c, (5, 5), p), K) for p in (.3, .4))):
        q = fool.ask(v, w, F); print(f'  {name:<34}', q.holds, q.kind, round(q.figures.get('filter') or 0, 2), round(q.figures['away'], 5), round(q.figures['cells'], 3), flush=True)

"""The glint layer over pictures of a window, by the review's layer.py (kept in this lane's folder rev/).  python after.py <window> <name>[:<ring>:<radius>[:<new name>]] ...   -> v-<new name>.npy; the layer's planes once a window."""
import sys, os, numpy as np; sys.path.insert(1, 'G:/strehl-work/qf-glintshape/rev' + ('-long' if os.environ.get('PLANES') == 'mended' else '')); import layer
from common import OUT, window; from plant import SET, planted
W = sys.argv[1]; w = planted(W) if W in SET else window(W); f = layer.H / f'out/{W}-layer.npz'
class One: Window = staticmethod(lambda *a, **k: type('x', (), dict(wide=w))())
if not f.exists(): layer.bench = One; layer.make(W)
for a in sys.argv[2:]:
    n, r, R, new = (a.split(':') + ['lowpass', '4', ''][len(a.split(':')) - 1:])[:4]; new = new or n + '-layer'; v = np.load(OUT / W / (f'v-{n}.npy' if n != 'today' else 'today.npy')); x = np.rot90(v, -w.turn); x = np.stack([x[dy::2, dx::2, c] for dx, dy, c in w.about['sites']])
    p, m = layer.apply(W, x, new, ring=r, R=int(R)); np.save(OUT / W / f'v-{new}.npy', np.rot90(p, w.turn))

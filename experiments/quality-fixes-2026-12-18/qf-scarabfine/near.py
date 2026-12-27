"""The fold with planes near the sharp one only, in the numpy copy of the merge, which the bench holds against the engine first:
python -B near.py scarab-1. Each px knows the plane that is sharp in its cell; far planes are taken out at all sizes, at the fine ones, or at
the coarse ones. Not an engine result."""
import memguard_first                                                           # noqa: F401  (6 GB: alone, `replay` keeps all weights)
from common import *
from bench import render
import arms

name = sys.argv[1]
w = arms.place(name, 256); full = window(name); c = Cells(full)
d = np.load(G / 'out' / f'skin-{name}.npz'); s = shots(name)
good = (d['best'] > 9 * J._white() ** 2) & (d['alike'] > J.SAME) & (d['side'] < .25)
k = np.where(good, d['pair'], s['pair']).astype(np.float32) + .5                # between the two shots
lay = np.zeros(full.shape, np.float32); lay[c.on] = c.spread(k); x0, y0 = full.where(0, 0)


def near(reach, sizes):
    def vote(h):
        out = {}
        for q in range(len(h.sizes) - 1) if sizes is None else sizes:
            x, y = h.at(q); at = lay[np.clip(np.int32(y) - y0, 0, lay.shape[0] - 1), np.clip(np.int32(x) - x0, 0, lay.shape[1] - 1)]
            out[q] = lambda p, q=q, at=at: h.weights[q][p] * (np.abs(p - at) <= reach)
        return out
    return vote


ARMS = {'near 1': (1, None), 'near 4': (4, None), 'near 8': (8, None), 'near 16': (16, None), 'near 8 at 2 and 4 px': (8, (0, 1)), 'near 8 at 2 px': (8, (0,)),
        'near 8 from 8 px up': (8, (2, 3, 4, 5, 6)), 'near 40': (40, None)}
sys.modules['bench.replay'].THREADS = 3
for arm, (reach, sizes) in ARMS.items():
    with render.held('scarabfine replay', need=14):
        a = bench.replay(w, arms.HAZE, vote=near(reach, sizes), choose=None, filled_by=w.build)
    np.save(arms.path(name, 'r-' + arm), arms.full(name, a.light[..., 1], w))
    if arm == 'near 1':
        np.save(arms.path(name, 'm-today'), arms.full(name, a.today[..., 1], w)); print('off the engine, DN (99 %, most):', a.off)
    print(arm, 'done', flush=True)

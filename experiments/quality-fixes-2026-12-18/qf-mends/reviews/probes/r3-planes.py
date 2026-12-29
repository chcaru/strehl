"""All planes of the window round each fallen light, 31 px square, as they were shot: out/planes-<window>.npz. One window: python r3-planes.py <name>"""
from base import *
name = sys.argv[1]; g = json.loads((O / 'fell.json').read_text())['fell']; L = [tuple(q[:2]) + (1,) for q in g] + [(o['x'], o['y'], 0) for o in json.loads((A / 'out/check-lights.json').read_text())['fell'] if all(np.hypot(o['x'] - q[0], o['y'] - q[1]) > 2 for q in g)]
w = win(name); x0, y0 = w.where(0, 0); h, W = w.shape; r = 15; mine = [q for q in L if x0 + r <= q[0] < x0 + W - r and y0 + r <= q[1] < y0 + h - r]
v = np.zeros((len(mine), len(w.numbers), 31, 31, 3), np.float32)
for k in range(len(w.numbers)):
    p = w.planes[k]
    for q, (x, y, _) in enumerate(mine): v[q, k] = p[y - y0 - r:y - y0 + r + 1, x - x0 - r:x - x0 + r + 1]
np.savez(O / f'planes-{name}.npz', at=np.array(mine), light=v); print(name, len(mine), 'of', len(L), 'lights', v.nbytes >> 20, 'MB')

"""One pass over a window's planes: python -B shots.py <window>. Writes the two sharp shots of every cell to G:."""
from common import *

name = sys.argv[1]
w = window(name); c = Cells(w); bend = J._steady(w); n = len(w.numbers)
best = np.full((c.ny, c.nx), -np.inf, np.float32); pair = np.zeros((c.ny, c.nx), np.int16); alike = np.zeros_like(best)
greens = [None] * 4; bandof = [None] * 2
out = {k: np.lib.format.open_memmap(G / 'out' / f'shots-{name}-{k}.npy', 'w+', np.float32, w.shape) for k in ('a', 'b', 'before', 'behind')}
through = np.zeros((n - 1, c.ny, c.nx), np.float32)                             # shared drawing of k and k+1, by plane: for the depth of focus
own = np.zeros((n, c.ny, c.nx), np.float32)
prev = None; held = []
for k in range(n):
    g = bend(J._green(w, k)); b = J._band(g)
    own[k] = c.mean(b * b)
    if prev is not None:
        through[k - 1] = c.mean(b * prev[1])
    prev = (g, b)
pair = through.argmax(0).astype(np.int16); best = through.max(0)
i, j = np.indices(pair.shape)
alike = best / np.sqrt(np.maximum(own[pair, i, j] * own[pair + 1, i, j], 1e-9))
want = {'before': pair - 1, 'a': pair, 'b': pair + 1, 'behind': pair + 2}
need = {int(k) for v in want.values() for k in np.unique(v) if 0 <= k < n}
for k in sorted(need):
    g = bend(J._green(w, k))[c.on]
    for q, v in want.items():
        here = c.spread(np.clip(v, 0, n - 1) == k)
        if here.any():
            part = out[q][c.on]; part[here] = g[here]; out[q][c.on] = part
for q in out.values():
    q.flush()
floor = 9 * J._white() ** 2
real = (best > floor) & (alike > J.SAME)
np.savez(G / 'out' / f'shots-{name}.npz', pair=pair, best=best, alike=alike, real=real, through=through, own=own, inside=c.inside)
print(name, w.shape, 'at', w.where(0, 0), 'planes', n, 'cells', pair.size, 'real', int(real.sum()), 'inside', int((real & c.inside).sum()), 'floor', floor)

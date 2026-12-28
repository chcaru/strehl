"""Point 2: a cure tried on a window it was not made on. On scarab-1 and scarab-3: the call's worst twenty, and the worst twenty when a place must hold a fifth
of its drawing in the finest band (.5 to 1 px) and is ranked by how strongly it was drawn times what is gone. In ONE shuffled sheet, so that I read them blind.
python -B rank2.py <window> -> out/mixed-<window>-<n>.png, out/mixed-<window>.json"""
from base import *
n = int(sys.argv[1]); w = wide(SCARAB[n], 500); f = OUT / f'nets-{n}.pickle'
if f.exists(): w.__dict__.setdefault('_measured', {})['nets', 16] = pickle.loads(f.read_bytes())
g = lost(w, at='grid'); f.exists() or f.write_bytes(pickle.dumps(w._measured['nets', 16], protocol=5)); nets = w._measured['nets', 16]
D = sys.modules['bench.drawing']; x0, y0 = w.where(0, 0); print(g)
fine = lambda a: cv2.GaussianBlur(a, (0, 0), .5) - cv2.GaussianBlur(a, (0, 0), 1.)
share, top = {}, {}
for (a, b), d in zip([(0, 0), (0, 8), (8, 0), (8, 8)], nets):       # the pair's bands are kept; the finest band is read again of the pair
    for i in range(d.top.shape[0]):
        for j in range(d.top.shape[1]): top[x0 + b + j * 16 + 8, y0 + a + i * 16 + 8] = d.top[i, j]
by = {}
for c in g.cells: by.setdefault(w.numbers.index(c[2]), []).append(c)
for k in sorted(by):
    A, B = (np.ascontiguousarray(np.asarray(w.planes[v])[..., 1]) for v in (k, k + 1)); F, G = fine(A) * fine(B), D._band(A) * D._band(B)
    for x, y, p, kept in by[k]:
        s = np.s_[y - y0 - 8:y - y0 + 8, x - x0 - 8:x - x0 + 8]; share[x, y] = float(F[s].sum() / max(G[s].sum(), 1e-6))
def place(p):
    x, y, r, pl, _ = p; mine = [c for c in g.cells if abs(c[0] - x) <= r and abs(c[1] - y) <= r and abs(c[2] - pl) <= 3]
    return max((top[c[0], c[1]] * (1 - max(c[3], 0)) * (share[c[0], c[1]] > .2) for c in mine), default=0)
s = np.array([place(p) for p in g.places]); print('places', len(s), 'with a fifth in the finest band', int((s > 0).sum()))
old, new = list(range(20)), np.argsort(-s)[:20].tolist(); mixed = np.random.default_rng(5).permutation(sorted({*old, *new})).tolist()
(OUT / f'mixed-{n}.json').write_text(json.dumps({'old': old, 'new': new, 'mixed': mixed}))
whole, half = np.asarray(w.whole), 30
pad = lambda v, x, y: np.pad(v, ((half, half), (half, half), (0, 0)))[y - y0:y - y0 + 2 * half, x - x0:x - x0 + 2 * half]
for page in range(0, len(mixed), 10):
    rows = []
    for q in range(page, min(page + 10, len(mixed))):
        x, y, rr, p, _ = g.places[mixed[q]]; v = [pad(whole, x, y), pad(w.planes[w.numbers.index(p)], x, y)]; white = max(np.quantile(np.stack(v)[..., 1], .99), 60)
        c = [show(z, white).repeat(4, 0).repeat(4, 1) for z in v]; [cv2.circle(z, (120, 120), int(rr * 4), (255, 0, 255), 1) for z in c]
        t = np.zeros((240, 50, 3), np.uint8); cv2.putText(t, str(q), (4, 40), FACE, .8, (255, 255, 255), 1); rows.append(np.hstack([t, *c]))
    rows += [np.zeros_like(rows[0])] * (10 - len(rows)); cv2.imwrite(str(OUT / f'mixed-{n}-{page // 10}.png'), np.hstack([np.vstack(rows[:5]), np.vstack(rows[5:])])[..., ::-1])

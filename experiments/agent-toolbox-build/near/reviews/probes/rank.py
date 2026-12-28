"""Point 2: what would put the real losses first? My 70 labels (fifty by lot, the worst twenty) against four figures of each place."""
from base import *
from scipy.ndimage import maximum_filter
w = wide(SCARAB[1], 500); nets = pickle.loads((OUT / 'nets-1.pickle').read_bytes()); w.__dict__.setdefault('_measured', {})['nets', 16] = nets
g = lost(w, at='grid'); lot = json.loads((OUT / 'lot-1.json').read_text())['lot']; x0, y0 = w.where(0, 0)
FALSE = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19, 30, 64, 128, 245, 396, 582, 712, 746, 904, 1283, 1418, 1512}
numbers = np.array(w.numbers); cell = {}
fine = lambda a: cv2.GaussianBlur(a, (0, 0), .5) - cv2.GaussianBlur(a, (0, 0), 1.)
top = np.zeros((*w.shape,), np.float32); plane = np.zeros(w.shape, np.int16)
for (a, b), d in zip([(0, 0), (0, 8), (8, 0), (8, 8)], nets):
    ny, nx = d.top.shape
    for i in range(ny):
        for j in range(nx):
            cell[x0 + b + j * 16 + 8, y0 + a + i * 16 + 8] = (d.top[i, j], int(d.pair[i, j]))
xs = np.array(list(cell)); ts = np.array([v[0] for v in cell.values()]); ps = np.array([v[1] for v in cell.values()])
def figures(p):
    x, y, r, pl, kept = p; k = w.numbers.index(pl)
    mine = [c for c in g.cells if abs(c[0] - x) <= r and abs(c[1] - y) <= r and abs(c[2] - pl) <= 3]
    c = min(mine, key=lambda c: c[3]); t, q = cell[c[0], c[1]]
    n = (np.abs(xs - c[:2]).max(1) <= 32); far = n & (np.abs(ps - q) >= 5)
    over = float(ts[far].max() / t) if far.any() else 0.              # how much stronger something of another depth close by is drawn
    s = np.s_[c[1] - y0 - 8:c[1] - y0 + 8, c[0] - x0 - 8:c[0] - x0 + 8]; S = np.s_[s[0].start - 6:s[0].stop + 6, s[1].start - 6:s[1].stop + 6]
    A, B = (np.ascontiguousarray(np.asarray(w.planes[v])[S][..., 1]) for v in (q, min(q + 1, len(numbers) - 1)))
    D = sys.modules['bench.drawing']; f = (fine(A) * fine(B))[6:-6, 6:-6].sum(); b = (D._band(A) * D._band(B))[6:-6, 6:-6].sum()
    return dict(kept=c[3], top=t, over=over, fine=f / max(b, 1e-6))
ks = sorted({*range(20), *lot}); F = {k: figures(g.places[k]) for k in ks}
def auc(key, sign, some): 
    a = [sign * F[k][key] for k in some if k not in FALSE]; b = [sign * F[k][key] for k in some if k in FALSE]
    return np.mean([(p > q) + .5 * (p == q) for p in a for q in b])
for key, sign in (('kept', -1), ('top', 1), ('over', -1), ('fine', 1)): print(f'{key:5} real before false: by lot {auc(key, sign, lot):.2f}, all 70 {auc(key, sign, ks):.2f}')
for k in ks: print(k, 'false' if k in FALSE else 'real', {q: round(float(v), 3) for q, v in F[k].items()})
allf = [figures(p) for p in g.places]
json.dump([{q: float(v) for q, v in f.items()} for f in allf], open(OUT / 'figures.json', 'w'))
for lim in (.05, .08, .1, .15): print('fine over', lim, ':', sum(f['fine'] > lim for f in allf), 'of', len(allf), 'places left; of my labels real', sum(F[k]['fine'] > lim for k in ks if k not in FALSE), 'false', sum(F[k]['fine'] > lim for k in ks if k in FALSE))
for lim in (1, 1.5, 2, 3): print('over under', lim, ':', sum(f['over'] < lim for f in allf), 'left; real', sum(F[k]['over'] < lim for k in ks if k not in FALSE), 'false', sum(F[k]['over'] < lim for k in ks if k in FALSE))

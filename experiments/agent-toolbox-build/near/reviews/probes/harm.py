"""Point 2: what fold(w, inside=what lost gave) does at the worst twenty and at the fifty by lot: before, after, the plane it named. -> out/harm.npz, sheets"""
from base import *
w = wide(SCARAB[1], 500); w.__dict__.setdefault('_measured', {})['nets', 16] = pickle.loads((OUT / 'nets-1.pickle').read_bytes())
g = lost(w, at='grid'); lot = json.loads((OUT / 'lot-1.json').read_text())['lot']; some = sorted({*range(20), *lot})
g.places, g.inside = [g.places[k] for k in some], [g.inside[k] for k in some]
with card('what lost gave'): a = fold(w, inside=g, into=np.asarray(w.whole), filled_by=w.build)
np.savez(OUT / 'harm.npz', after=a.light, laid=a.laid); print(len({n.planes for n in a.near}), 'merges')
x0, y0 = w.where(0, 0); whole, half = np.asarray(w.whole), 30
pad = lambda v, x, y: np.pad(v, ((half, half), (half, half), (0, 0)))[y - y0:y - y0 + 2 * half, x - x0:x - x0 + 2 * half]
FALSE = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19, 30, 64, 128, 245, 396, 582, 712, 746, 904, 1283, 1418, 1512]
for name, ks in (('false', FALSE), ('real', [k for k in some if k not in FALSE])):
    rows = []
    for k in ks:
        x, y, rr, p, kept = g.places[some.index(k)]; v = [pad(whole, x, y), pad(a.light, x, y), pad(w.planes[w.numbers.index(p)], x, y)]
        white = max(np.quantile(v[0][..., 1], .985), 60); c = [show(q, white).repeat(3, 0).repeat(3, 1) for q in v]
        moved = float(np.abs(v[1] - v[0])[..., 1].mean() / max(v[0][..., 1].mean(), 1)); share = float(pad(a.laid[..., None], x, y).mean())
        t = np.zeros((180, 80, 3), np.uint8)
        for l, s in enumerate((f'#{k}', f'k {kept}', f'mv {moved:.2f}', f'on {share:.2f}')): cv2.putText(t, s, (2, 24 + 26 * l), FACE, .45, (255, 255, 255), 1, cv2.LINE_AA)
        rows.append(np.hstack([t, *c])); print(name, k, f'moved {moved:.3f} laid {share:.2f}')
    for page in range(0, len(rows), 12):
        r = rows[page:page + 12]; r += [np.zeros_like(rows[0])] * (12 - len(r)); cv2.imwrite(str(OUT / f'harm-{name}-{page // 12}.png'), np.hstack([np.vstack(r[:6]), np.vstack(r[6:])])[..., ::-1])

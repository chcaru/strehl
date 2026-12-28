"""Point 2. lost(at='grid') on scarab-2, 500 px off its cut edges: fifty of its places by lot, and its worst twenty, each beside the shot.
python -B fifty.py <window 0..2> <seed> -> out/lot-<window>.pickle, out/lot-<window>-<n>.png"""
from base import *
n, seed = int(sys.argv[1]), int(sys.argv[2])
w = wide(SCARAB[n], 500); f = OUT / f'nets-{n}.pickle'
if f.exists(): w.__dict__.setdefault('_measured', {})['nets', 16] = pickle.loads(f.read_bytes())
g = lost(w, at='grid')
if not f.exists(): f.write_bytes(pickle.dumps(w._measured['nets', 16], protocol=5))
print(g); print('shape', w.shape, 'places', len(g), 'cells', len(g.cells), 'asked', g.asked, 'judged', g.judged)
r = np.array([p[2] for p in g]); print('half widths', np.quantile(r, [0, .5, 1]), 'share of the window that the places cover', g._over(g.cells).mean().round(3))
lot = sorted(np.random.default_rng(seed).permutation(len(g))[:50].tolist()); worst = list(range(20))
x0, y0 = w.where(0, 0); whole, half = np.asarray(w.whole), 30
pad = lambda v, x, y: np.pad(v, ((half, half), (half, half), (0, 0)))[y - y0:y - y0 + 2 * half, x - x0:x - x0 + 2 * half]
for name, some in (('lot', lot), ('worst', worst)):
    for page in range(0, len(some), 10):
        rows = []
        for k in some[page:page + 10]:
            x, y, rr, p, kept = g.places[k]; q = w.numbers.index(p)
            cells = [pad(whole, x, y), pad(w.planes[q], x, y), pad(w.planes[min(q + 1, len(w.numbers) - 1)], x, y)]
            white = max(np.quantile(np.stack(cells)[..., 1], .99), 60)
            c = [show(v, white).repeat(4, 0).repeat(4, 1) for v in cells]
            for v in c: cv2.circle(v, (120, 120), int(rr * 4), (255, 0, 255), 1)
            t = np.zeros((240, 90, 3), np.uint8)
            for l, s in enumerate((f'#{k}', f'{x}', f'{y}', f'pl {p}', f'k {kept}', f'r {rr}')): cv2.putText(t, s, (2, 30 + 30 * l), FACE, .5, (255, 255, 255), 1, cv2.LINE_AA)
            rows.append(np.hstack([t, *c]))
        left, right = np.vstack(rows[:5]), np.vstack(rows[5:])
        cv2.imwrite(str(OUT / f'{name}-{n}-{page // 10}.png'), np.hstack([left, right])[..., ::-1])
(OUT / f'lot-{n}.json').write_text(json.dumps({'lot': lot, 'places': g.places}))

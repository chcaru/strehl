"""Failing inputs for the calls under trial, after mends.py has run: python -B gaps.py WINDOW OUT

The new picture is the sharp shot itself, taken through the same finish and laid into the chosen file at the mended places. Nothing can be nearer to the shot than this. `nearer` must say nearer
everywhere, and `fallen` must call nothing that was added false."""
from mends import *                                                             # noqa: F403

k = Work(*sys.argv[1:3])
w, t, (x0, y0) = k.w, k.t, k.w.where(0, 0)
base, a = k.merged('base')['light'], pickle.loads(min(k.out.glob('fold-mended-*.pkl'), key=os.path.getmtime).read_bytes())
places = [n[:3] for n in a['near']]
sharp = [one['plane'] for one in nearer(base, a['light'], places, shots=w).places]
i, j = np.ogrid[:w.shape[0], :w.shape[1]]
light, on = base.copy(), np.zeros(w.shape, bool)
for (x, y, r), p in zip(places, sharp):
    m = np.hypot(i + y0 - y, j + x0 - x) <= r
    light[m], on = w.planes[w.numbers.index(p)][m], on | m
truth = t.lay((w, k.finished(light), np.float32(on)))
n = nearer(t, truth, places, shots=w)
print('nearer, the finished shot itself as the new picture:', n.count, n.controls, flush=True)
f = fallen(t, truth, shots=w)
print('fallen, the same:', f.counts)
(k.out / 'gaps.json').write_text(json.dumps({'nearer': n.count, 'controls': n.controls, 'fallen': f.counts, 'places': n.places}, indent=1), 'utf-8')

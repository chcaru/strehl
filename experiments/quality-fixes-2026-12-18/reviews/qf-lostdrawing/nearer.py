"""C, the whole window: is an arm nearer to the two sharp planes than today, or farther?   python -B nearer.py <subject>
Fixed before any figure was seen. Every strong cell of extent.py. Root of the light (+4.4 DN), three colours, blurred by 1 px. Distance = the middle of the px' greatest colour distance from the
mean of the cell's best pair. NEARER / FARTHER = by over a tenth of today's distance and by over 0.15 (half of one shot's noise there, 0.32 before the blur is 1/2 sqrt(0.4)).
Limit: where the pair is unsharp or two surfaces lie in one cell the pair is not the truth. Null: today against itself with one shot's noise drawn on it."""
from lib import *
n = sys.argv[1]; z = np.load(OUT / n / 'extent.npz'); q = z['q']; S = z['strong'] & z['inside']; Z, G0 = 40, 13; x0, y0, WW, HH = frame(n); ny, nx = q.shape
cells = lambda a: a[G0:G0 + ny * Z, G0:G0 + nx * Z].reshape(ny, Z, nx, Z, 3).swapaxes(1, 2).reshape(ny, nx, Z * Z, 3)
f = lambda v: cv2.GaussianBlur(np.sqrt(np.maximum(v, 0) + 4.4), (0, 0), 1.); ref = np.zeros((ny, nx, Z * Z, 3), 'f4')
for k in range(len(numbers(n))):
    s = S & ((q == k) | (q + 1 == k))
    if s.any(): ref[s] += cells(f(plane(n, k)))[s] / 2
D = {}; arms = ['today', 'haze', 'haze from 1', 'pits', 'one exposure', 'null'] + (['two reads on size 1'] if (OUT / n / 'form1.npy').exists() else [])
for a in arms:
    u = np.array(np.load(OUT / n / 'form1.npy') if a.startswith('two') else arm(n, 'today' if a == 'null' else a)); 
    if a == 'null': u += np.random.default_rng(4).standard_normal(u.shape).astype('f4') * np.sqrt(1.8 + .4 * np.maximum(u, 0))
    v = np.zeros((HH, WW, 3), 'f4'); v[OFF:OFF + u.shape[0], OFF:OFF + u.shape[1]] = u; D[a] = np.median(np.abs(cells(f(v)) - ref).max(-1), -1)
t = D['today']
for a in arms[1:]: d = D[a] - t; far, near = S & (d > .15) & (d > .1 * t), S & (d < -.15) & (d < -.1 * t); print('%-9s %-20s of %d cells nearer %d (%.1f %%), farther %d (%.1f %%); middle distance %.2f, today %.2f' % (n, a, S.sum(), near.sum(), 100 * near.sum() / S.sum(), far.sum(), 100 * far.sum() / S.sum(), np.median(D[a][S]), np.median(t[S])), flush=True)
d = np.where(S, D['pits'] - t, 0); o = np.argsort(-d.ravel())[:14]; print('  farthest by two reads:', ' '.join('%d,%d:%.2f(%.2f)' % (z['x'].flat[k], z['y'].flat[k], d.flat[k], t.flat[k]) for k in o)); np.savez(OUT / n / 'nearer.npz', **{slug(a): v for a, v in D.items()})

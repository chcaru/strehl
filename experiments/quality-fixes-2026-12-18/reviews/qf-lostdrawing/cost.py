"""C, smooth light that no near plane has.  python -B cost.py <subject>
Fixed before any figure was seen. All strong cells of extent.py. Each colour blurred by 4 px. A px is TOO LIGHT if in any colour it lies over the greatest of planes q-4 to q+5 (q the
cell's best pair) by over a quarter and 10 DN, TOO DARK if as far under the least. A cell counts with 0.15 of its px. NEW: counts under the cure, not today. GONE: the other way.
Control that must fail: today with the middle 20 px of each cell lit by half and 20 DN."""
from lib import *
n = sys.argv[1]; z = np.load(OUT / n / 'extent.npz'); q = z['q']; S = z['strong'] & z['inside']; Z, G0 = 40, 13; x0, y0, WW, HH = frame(n); ny, nx = q.shape
cells = lambda a: a[G0:G0 + ny * Z, G0:G0 + nx * Z].reshape(ny, Z, nx, Z).swapaxes(1, 2).reshape(ny, nx, -1)
gb = lambda a: cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), 4., borderType=cv2.BORDER_REPLICATE)
hi = np.full((ny, nx, Z * Z, 3), -1e9, 'f4'); lo = -hi
for k in range(len(numbers(n))):
    s = S & (k >= q - 4) & (k <= q + 5)
    if not s.any(): continue
    v = gb(plane(n, k))
    for c in range(3): b = cells(v[..., c])[s]; hi[s, :, c] = np.maximum(hi[s, :, c], b); lo[s, :, c] = np.minimum(lo[s, :, c], b)
res = {}; mid = np.zeros((Z, Z), bool); mid[10:30, 10:30] = True
for a in ('today', 'haze', 'haze from 1', 'pits', *sys.argv[2:], 'must fail'):
    v = np.zeros((HH, WW, 3), 'f4'); u = arm(n, 'today' if a == 'must fail' else a); v[OFF:OFF + u.shape[0], OFF:OFF + u.shape[1]] = u; v = gb(v); o = np.zeros((ny, nx, Z * Z), bool); d = o.copy()
    for c in range(3):
        b = cells(v[..., c]).copy()
        if a == 'must fail': b[..., mid.ravel()] = b[..., mid.ravel()] * 1.5 + 20
        o |= b > hi[..., c] * 1.25 + 10; d |= b < lo[..., c] * .75 - 10
    res[slug(a) + '_o'], res[slug(a) + '_d'] = o.mean(-1), d.mean(-1); O, D = o.mean(-1) > .15, d.mean(-1) > .15; T, U = res['today_o'] > .15, res['today_d'] > .15
    print('%s %-12s of %d cells: too light %.1f %% (new %d, gone %d), too dark %.1f %% (new %d, gone %d)' % (n, a, S.sum(), 100 * O[S].mean(), (S & O & ~T).sum(), (S & T & ~O).sum(), 100 * D[S].mean(), (S & D & ~U).sum(), (S & U & ~D).sum()), flush=True)
np.savez(OUT / n / ('cost.npz' if len(sys.argv) < 3 else 'cost-1.npz'), **res)

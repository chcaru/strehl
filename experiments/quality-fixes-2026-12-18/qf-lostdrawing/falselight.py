"""Question 4, the price that the measures of fine structure do not see: smooth light that no sharp shot shows (torn patches, coloured veils).
    python -B falselight.py <subject> <arm> ...
RULE, fixed before the first run: over the real squares only (their depth is known). Each colour blurred by 3 px. A px holds FALSE LIGHT if in
any colour it lies over the brightest of the 11 planes round the square's sharp one by more than a quarter and 10 DN, or under the darkest by as
much. A square counts with a tenth of its px false. Must-fail: today's merge with its middle 16 px lit by half and 20 DN."""
from common import *
import places as P
from folds import folder, slug
name, *arms = sys.argv[1:]
f, q = folder(name), P.Squares(name)
z = np.load(f / 'squares.npz')
real, best, OFF = z['real'] & z['inside'], z['best'], 256
m = np.load(f / 'arms.npz')
lost = real & (m['today-slope'] < .5)
n = len(q.w.frames)
hi, lo = np.full((q.ny, q.nx, 1024, 3), -1e9, 'f4'), np.full((q.ny, q.nx, 1024, 3), 1e9, 'f4')
for k in range(n):
    s = real & (np.abs(best - k) <= 5)
    if s.any():
        v = np.array(q.w.planes[k])
        for c in range(3):
            b = q.cells(P.gb(np.ascontiguousarray(v[..., c]), 3.))[s]
            hi[s, :, c], lo[s, :, c] = np.maximum(hi[s, :, c], b), np.minimum(lo[s, :, c], b)
core = np.zeros((32, 32), bool)
core[8:24, 8:24] = True
print(name, real.sum(), 'real squares, of which', lost.sum(), 'lost today')
for a in (*arms, 'must fail'):
    v = np.load(f / (slug('today' if a == 'must fail' else a) + '.npy'), mmap_mode='r')
    over, under = np.zeros((q.ny, q.nx, 1024), bool), np.zeros((q.ny, q.nx, 1024), bool)
    for c in range(3):
        g = np.zeros((q.H, q.W), 'f4')
        g[OFF:-OFF, OFF:-OFF] = v[..., c]
        b = q.cells(P.gb(g, 3.)).copy()
        if a == 'must fail':
            b[..., core.ravel()] = b[..., core.ravel()] * 1.5 + 20
        over |= b > hi[..., c] * 1.25 + 10
        under |= b < lo[..., c] * .75 - 10
    o, u = over.mean(-1) > .1, under.mean(-1) > .1
    print('  %-15s too light in %.1f %% of the real squares (of those lost today %.1f %%), too dark in %.1f %% (%.1f %%)' % (a, 100 * o[real].mean(), 100 * o[lost].mean(), 100 * u[real].mean(), 100 * u[lost].mean()), flush=True)
    if a not in ('today', 'must fail'):
        s = np.argwhere(real & o)
        r = np.random.default_rng(2512).permutation(s)[:5]
        print('       too light, five by lot:', ' '.join('%d,%d,0' % (q.x[i, j], q.y[i, j]) for i, j in r))

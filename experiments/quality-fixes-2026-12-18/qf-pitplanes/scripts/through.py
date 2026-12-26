"""Reads every plane of a kept window once, and keeps numbers for cells of 16 px. Single shots only: no merge has a say.
  fine    the rule's: green detail of 1 to 2 px over the noise the engine's model gives that plane there, the middle of its size in the cell. White noise gives 1.
  shared  the judge's: what planes k and k + 1 have in common in detail of 0.8 to 2.5 px (sigmas), weighed by light, mean over the cell (as the bench's drawing does)
  power   the same of a plane with itself; light: the middle of its green."""
from common import *
C = 16
r = np.random.default_rng(2).standard_normal((512, 512)).astype('f4')
narrow = lambda a: blur(a, 1.) - blur(a, 2.)
ONE = float(np.median(np.abs(narrow(r)[50:-50, 50:-50]))) * 1.4826
for n in sys.argv[1:]:
    w = win(n); N = len(w.numbers); print(n, w.shape, w.where(0, 0), N, flush=True)
    ny, nx = w.shape[0] // C, w.shape[1] // C
    fine, light, power, shared = (np.zeros((N, ny, nx), 'f4') for _ in range(4)); last = None
    for k in range(N):
        a, v = w._both(k); g = np.ascontiguousarray(a[..., 1]); v = np.ascontiguousarray(v, 'f4')
        fine[k] = 1.4826 * np.median(np.abs(cells(narrow(g) / np.sqrt(np.maximum(blur(v, 2.), 1e-6)), C)), -1) / ONE
        light[k] = np.median(cells(g, C), -1)
        b = (blur(g, .8) - blur(g, 2.5)) / np.sqrt(np.maximum(blur(g, 3.), 0) + 4.5)
        power[k] = cells(b * b, C).mean(-1)
        if last is not None: shared[k - 1] = cells(b * last, C).mean(-1)
        last = b
        if k % 40 == 0: print(k, flush=True)
    np.savez(D / f'through-{n}.npz', fine=fine, light=light, power=power, shared=shared, corner=w.where(0, 0), numbers=w.numbers)

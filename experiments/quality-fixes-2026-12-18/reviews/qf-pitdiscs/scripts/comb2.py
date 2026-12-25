import io, contextlib, sys
with contextlib.redirect_stdout(io.StringIO()): import comb as q
import numpy as np
for n in sys.argv[1:]: v = q.g(n); c = q.comb(v)[:q.H, :q.W] / q.L; print(q.r.W, n, 'over 3 %% of the light in %.2f %% of the places, 99 %% %.4f' % (100 * (c[q.k] > .03).mean(), np.quantile(c[q.k], .99)))
w = q.w; s = np.load(q.r.G / 'out/blocks.npz')['s1']; P = np.kron(s, np.ones((24, 24), int)); R = np.zeros(P.shape, np.float32)
for k in np.unique(s): m = P == k; R[m] = q.comb(np.ascontiguousarray(w.planes[k][..., 1]))[:q.H, :q.W][m]
print('the plane named at 32 px itself: over 3 %% in %.2f %%, 99 %% %.4f' % (100 * ((R / q.L)[q.k] > .03).mean(), np.quantile((R / q.L)[q.k], .99)))
n = len(w.frames); M = sum(np.ascontiguousarray(w.planes[k][..., 1]) for k in range(0, n, 6)) / len(range(0, n, 6)); c = q.comb(M)[:q.H, :q.W] / q.L; print('the mean of every sixth plane: over 3 %% in %.2f %%' % (100 * (c[q.k] > .03).mean()))

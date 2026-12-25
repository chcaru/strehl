"""The whole window in tiles of 24 px, any picture against the shots (my own count, not evaluate.py). A tile's own plane: where two planes next to each other share most fine detail (covariance of 0.7 less 2.5 px, over the light); judged only if those two agree at 0.6.
Fails: fine marks alike under 0.5 or strength under 0.5 against that plane. Foreign light: green blurred by 1.5 px over 1.2 times the greatest of the planes within 8 of the tile's own, and 3 DN more. Told apart: tiles within 24 px of a glint of today's (over 6000 DN), and the rest.
   python tiles.py <window> <name>=<file> ..."""
import sys, pathlib, numpy as np, cv2, bench; from scipy import ndimage as nd
W = sys.argv[1]; w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; n = len(w.frames); K = 24; e = 684 if W == 'dragonfly' else 48; g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
P = {k: np.ascontiguousarray(np.load(f, mmap_mode='r')[..., 1]).astype('f4') for k, f in (a.split('=') for a in sys.argv[2:])}; H, V = next(iter(P.values())).shape; h, v = H // K, V // K
cut = lambda a: a[:h * K, :v * K].reshape(h, K, v, K).mean((1, 3), dtype=np.float64); fine = lambda a: (lambda b: (g(a, .7) - b) / (np.maximum(b, 0) + 20))(g(a, 2.5)); cov = lambda a, b: cut(a * b) - cut(a) * cut(b)
F = {k: fine(a) for k, a in P.items()}; best = np.full((h, v), -1e9); own = np.zeros((h, v), int); r = np.zeros((h, v)); last = None; C = {k: np.zeros((h, v)) for k in P}; S = {k: np.zeros((h, v)) for k in P}; vf = {k: cov(a, a) for k, a in F.items()}; anyc = {k: np.full((h, v), -1.) for k in P}
for q in range(n):
    f = fine(np.ascontiguousarray(w.planes[q][..., 1]).astype('f4')); va = cov(f, f)
    if last is not None: c = cov(f, last[0]); m = c > best; best[m] = c[m]; own[m] = q; r[m] = (c / np.sqrt(np.maximum(va * last[1], 1e-20)))[m]
    else: m = np.ones((h, v), bool)
    for k in P: c = cov(F[k], f); a = c / np.sqrt(np.maximum(va * vf[k], 1e-20)); C[k][m] = a[m]; S[k][m] = (c / np.maximum(va, 1e-20))[m]; anyc[k] = np.maximum(anyc[k], a)
    last = f, va
top = np.zeros((H, V), 'f4'); big = np.zeros((H, V), int); big[:h * K, :v * K] = own.repeat(K, 0).repeat(K, 1)
for q in range(n):
    m = np.abs(big - q) <= 8
    if m.any(): a = g(np.ascontiguousarray(w.planes[q][..., 1]).astype('f4'), 1.5); top[m] = np.maximum(top, a)[m]
t0 = next(iter(P.values())); near = nd.distance_transform_edt(t0 <= 6000) < 24; near = cut(near.astype('f4')) > .5; ok = (r > .6) & (cut(t0) > 40); i = e // K; ok[:i] = ok[-i:] = False; ok[:, :i] = ok[:, -i:] = False; pz = np.zeros((H, V), bool); pz[:h * K, :v * K] = ok.repeat(K, 0).repeat(K, 1); nz = np.zeros_like(pz); nz[:h * K, :v * K] = near.repeat(K, 0).repeat(K, 1); print(W, 'tiles judged %d, near glints %d' % (ok.sum(), (ok & near).sum()), flush=True); base = None
for k in P:
    bad = (C[k] < .5) | (S[k] < .5); base = bad if base is None else base; fo = g(P[k], 1.5) > np.maximum(1.2 * top, top + 3); print('  %-14s fail near glints %.3f (%d), elsewhere %.3f (%d); new against the first %d + %d | alike, middle %.3f / %.3f; to any one shot %.3f / %.3f | foreign light near %.2f %%, elsewhere %.2f %%' % (k, bad[ok & near].mean(), bad[ok & near].sum(), bad[ok & ~near].mean(), bad[ok & ~near].sum(), (bad & ~base & ok & near).sum(), (bad & ~base & ok & ~near).sum(), np.median(C[k][ok & near]), np.median(C[k][ok & ~near]), np.median(anyc[k][ok & near]), np.median(anyc[k][ok & ~near]), 100 * fo[pz & nz].mean(), 100 * fo[pz & ~nz].mean()), flush=True)
np.savez(f'../out/{W}-tiles.npz', own=own, ok=ok, near=near, **{'c_' + k: C[k] for k in P}, **{'s_' + k: S[k] for k in P})

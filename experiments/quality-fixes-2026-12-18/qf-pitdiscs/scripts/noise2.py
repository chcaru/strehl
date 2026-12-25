"""After the fact, no pass line: what is the extra spread in the calm cells? Noise: the picture from the planes with their own noise added once more, less the clean picture, a cell's spread.
Detail: how alike the fine detail is to that of plane A, the sharp one by the group's choice, and to its neighbour (two exposures, so noise does not repeat)."""
import json, numpy as np, replay as r, cure as c
from foreign import band
w = r.window(); S = np.rot90(c.coarse_share(r.weights(True), 4).numpy(), 1, (1, 2)); cells = json.load(open(r.G / 'out/choice.json'))['cells']; g = lambda p: np.load(r.G / p, mmap_mode='r')[..., 1].astype(np.float32)
arms = {n: (g(f'out/{n}.npy'), g(f'noisy/out/{n}.npy')) for n in ('my-rule', 'c2', 'c3')}; tot = {n: [] for n in arms}
for i, j in cells:
    s = np.s_[i:i + 32, j:j + 32]; p = int(S[:, (i + 16) // 32, (j + 16) // 32].argmax()); P = [band(w.planes[k][..., 1].copy())[s] for k in (p, p + 1)]; row = []
    for n, (a, b) in arms.items():
        d = band(b - a)[s].std(); x = band(a)[s]; tot[n].append(d); row.append('%s noise %.2f, detail %.2f, alike to planes %d and %d: %.2f %.2f' % (n, d, x.std(), p, p + 1, *(np.corrcoef(x.ravel(), q.ravel())[0, 1] for q in P)))
    print((3072 + j + 16, 2560 + i + 16), 'the two planes alike %.2f |' % np.corrcoef(P[0].ravel(), P[1].ravel())[0, 1], ' | '.join(row))
b = np.array(tot['my-rule'])
for n in ('c2', 'c3'): print(n, 'added noise against the baseline, ten cells:', np.round(np.array(tot[n]) / b, 2))
sk = np.load(r.G / 'out/foreign.npz')['skin']
for n, (a, bb) in arms.items(): d = band(bb - a); lit = sk & (a > 5) & (a < 400); print(n, 'over all skin under 400 DN: added noise, median size %.3f, rms %.3f, 99.9 %% %.1f' % (np.median(np.abs(d[lit])), d[lit].std(), np.quantile(np.abs(d[lit]), .999)))

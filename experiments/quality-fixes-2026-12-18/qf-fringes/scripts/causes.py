"""qf-fringes: what the tiles' leftover offsets go with. python -I causes.py <name.npy> [depth.npy]
Every candidate is given the same freedom (a shift and a scale that change with it) and scored on tiles left out, in
blocks of the picture (6 x 4), so neighbours cannot lend each other the answer. Each has its own placebo: the same values
dealt to other tiles. Candidates: green over the colour; distance from the centre squared; the tile's sharpness; its light;
the tile's correlation of colour and green; depth, where a depth map is given."""
import sys, numpy as np
f = sys.argv[1]; t = np.load(f); t = t[t[:, 3] >= np.percentile(t[:, 3], 50)]; rng = np.random.default_rng(5)
D = np.load(sys.argv[2]) if len(sys.argv) > 2 else None
for c, m, k in ((4, 12, 'red'), (8, 13, 'blue')):
    q = t[t[:, c + 3] > 0]; n = len(q); p = (q[:, :2] - [4752, 3168]) / 1000; o, z = np.ones(n), np.zeros(n); v = np.r_[q[:, c], q[:, c + 1]]
    blk = (q[:, 0] // 1584).astype(int) + 6 * (q[:, 1] // 1584).astype(int); ff = np.r_[blk, blk]
    C = {'green over colour': np.log(q[:, 2] / np.maximum(q[:, m], 1e-9)), 'radius squared': (p ** 2).sum(1), 'sharpness': np.log(q[:, 3] / q[:, 2]), 'light': np.log(q[:, 2]), 'likeness': q[:, c + 2]}
    if D is not None:
        s = D.shape[0] / 6336; C['depth'] = np.array([np.nanmedian(D[int((y - 128) * s):int((y + 128) * s), int((x - 128) * s):int((x + 128) * s)]) for x, y in q[:, :2]])
    def cv(a):
        A = np.r_[np.c_[p[:, 0], o, z], np.c_[p[:, 1], z, o]]
        if a is not None: a = np.nan_to_num((a - np.nanmean(a)) / np.nanstd(a)).clip(-3, 3); A = np.c_[A, A * np.r_[a, a][:, None]]
        e = np.zeros(2 * n)
        for b in np.unique(blk):
            w = np.ones((ff != b).sum())
            for _ in range(10): h = np.linalg.lstsq(A[ff != b] * w[:, None], v[ff != b] * w, rcond=None)[0]; w = np.sqrt(1 / np.maximum(1, np.abs(v[ff != b] - A[ff != b] @ h) / .1))
            e[ff == b] = v[ff == b] - A[ff == b] @ h
        return np.median(np.hypot(e[:n], e[n:]))
    print(f.split('/')[-1][:-4], k, n, 'tiles; as it is %.3f, one shift and scale %.3f;' % (np.median(np.hypot(*q[:, c:c + 2].T)), cv(None)), '; '.join('%s %.3f (placebo %.3f)' % (a, cv(b), np.median([cv(rng.permutation(b)) for _ in range(8)])) for a, b in C.items()))

"""qf-fringes stage 2: does a patch's red (blue) offset go with how that patch slides through focus?
python -I drift.py measure <name> <groups.json> <first> <last> <step> ; python -I drift.py read <name>
A glossy patch lights only part of the lens opening, so its image slides sideways as the focus moves. If red focuses a
distance dz behind green, red then lies dz times that slide away from green. From independently decoded raw frames
(member 1, own sites, nothing corrected): at plane k the patch's red and blue against green, and its green at planes
k + 1 and k - 1 against plane k. 'read' takes each patch at its sharpest plane, removes from the slide what one shift and
scale explain (the lens's breathing), and scores the prediction on blocks of the picture left out, beside a placebo (the
slides dealt to other patches)."""
import json, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np
OUT = pathlib.Path('C:/strehl-scratch/impl/qf-fringes/out')


def lsq(A, v):
    w = np.ones(len(v))
    for _ in range(15): h = np.linalg.lstsq(A * w[:, None], v * w, rcond=None)[0]; w = np.sqrt(1 / np.maximum(1, np.abs(v - A @ h) / .1))
    return h


if sys.argv[1] == 'measure':
    import fr, raws
    name = sys.argv[2]; G = {g['plane']: g for g in json.load(open(sys.argv[3]))['groups']}; a, b, s = map(int, sys.argv[4:7]); R = []
    for k in range(a, b + 1, s):
        f = {j: raws.own(raws.raw(G[j]['member1'])) for j in (k - 1, k, k + 1)}
        c = fr.tiles(f[k]); d = fr.tiles(np.dstack([f[k + 1][..., 1], f[k][..., 1], f[k - 1][..., 1]])); n = min(len(c), len(d)); assert (c[:, :2] == d[:, :2]).all()
        R.append(np.c_[np.full(n, k), c, d[:, 4:12]]); np.save(OUT / ('drift-%s.npy' % name), np.vstack(R)); print(k, len(c), (c[:, 7] > 0).sum(), (d[:, 7] > 0).sum(), flush=True)
else:
    a = np.load(OUT / ('drift-%s.npy' % sys.argv[2])); B = {}
    for r in a:
        q = (r[1], r[2])
        if q not in B or r[4] > B[q][4]: B[q] = r
    t = np.array(list(B.values())); t = t[t[:, 4] >= np.percentile(t[:, 4], 40)]; rng = np.random.default_rng(1)
    n0 = t.shape[1] - 8; g1, g2 = t[:, n0:n0 + 4], t[:, n0 + 4:n0 + 8]
    for c, k in ((5, 'red'), (9, 'blue')):
        ok = (t[:, c + 3] > 0) & (g1[:, 3] > 0) & (g2[:, 3] > 0); q = t[ok]; n = len(q); p = (q[:, 1:3] - [4752, 3168]) / 1000; o, z = np.ones(n), np.zeros(n)
        A = np.r_[np.c_[p[:, 0], o, z], np.c_[p[:, 1], z, o]]; st = lambda u: np.r_[u[:, 0], u[:, 1]]; v = st(q[:, c:c + 2]); sl = st((g1[ok, :2] - g2[ok, :2]) / 2); sl = sl - A @ lsq(A, sl)
        blk = (q[:, 1] // 1584).astype(int) + 6 * (q[:, 2] // 1584).astype(int); ff = np.r_[blk, blk]; mag = lambda e: np.median(np.hypot(e[:n], e[n:]))
        def cv(x):
            M = A if x is None else np.c_[A, x]; e = np.zeros(2 * n)
            for b in np.unique(blk): e[ff == b] = v[ff == b] - M[ff == b] @ lsq(M[ff != b], v[ff != b])
            return mag(e)
        P = [rng.permutation(n) for _ in range(20)]; h = lsq(np.c_[A, sl], v); rr = v - A @ lsq(A, v)
        print('%s %-4s %3d patches: slide per plane %.3f px median; offset as it is %.3f px, one shift and scale %.3f, with the slide %.3f (placebo %.3f to %.3f); red-behind-green distance %+.2f planes; correlation of leftover and slide %+.2f'
              % (sys.argv[2], k, n, mag(sl), mag(v), cv(None), cv(sl), *(lambda u: (min(u), max(u)))([cv(np.r_[sl[:n][i], sl[n:][i]]) for i in P]), h[3], np.corrcoef(rr, sl)[0, 1]))

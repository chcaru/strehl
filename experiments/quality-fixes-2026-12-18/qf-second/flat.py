"""The flat controls, first: grain at every flat dark cell, and the ground.   python -B flat.py harsh|crossed"""
from lib import *
c = sys.argv[1]; z = np.load(OUT / f'cells-{c}.npz'); P = np.argwhere(z['flat']); arms = have(c); rng = np.random.default_rng(5); G = {}; V = windows(c); Q = z['shot'][P[:, 0], P[:, 1]]; pair = np.zeros((len(P), 40, 40), 'f4')
for q, k in sorted({(int(a), int(b) + d) for a, b in Q for d in (0, 1)}):      # the mean of the two shots that share most
    x0, y0, w = V[q]; g = green(w, k)
    for i in np.flatnonzero((Q[:, 0] == q) & ((Q[:, 1] == k) | (Q[:, 1] == k - 1))): r, s = P[i] * 40; pair[i] += band(g[r - y0 - 16:r - y0 + 56, s - x0 - 16:s - x0 + 56])[16:56, 16:56] / 2
def grain(a):
    """In each flat cell the spread of the fine band of each colour, DN, and of green once what follows the two sharpest shots is taken off."""
    o = np.zeros((len(P), 4), 'f4')
    for y in range(0, H, 880):
        k = np.flatnonzero((P[:, 0] * 40 >= y) & (P[:, 0] * 40 < y + 880))
        if not len(k): continue
        y0 = max(y - 40, 0); b = part(c, a, y0, min(y + 920, H)); b = np.stack([band(b[..., q]) for q in range(3)], -1)
        for i in k: r = P[i, 0] * 40 - y0; s = P[i, 1] * 40; v = b[r:r + 40, s:s + 40]; m = pair[i] - pair[i].mean(); t = v[..., 1] - v[..., 1].mean(); o[i, :3] = v.std((0, 1)); o[i, 3] = (t - m * (t * m).mean() / (m * m).mean()).std()
    return o
u = grain('unset'); print(c, 'flat dark cells', len(P), 'spread of unset in R G B, and green without the shots own drawing, middle, DN', np.median(u, 0).round(3))
for a in arms[1:]: G[a] = grain(a); r = G[a] / u; print('  grain, %-11s over unset: middle %s, worst tenth %s, over 1.25: %d of %d in green' % (a, np.median(r, 0).round(3), np.percentile(r, 90, axis=0).round(3), (r[:, 1] > 1.25).sum(), len(r)))
for e in (.1, .25):       # grain laid in: noise of the cell's own spread times root((1+e)^2 - 1), through the same band
    y = P[:, 0]; q = []
    for i in rng.permutation(len(P))[:200]:
        r, s = P[i] * 40; v = part(c, 'unset', max(r - 16, 0), r + 56, max(s - 16, 0), s + 56)[..., 1]; b0 = band(v)[16:56, 16:56].std(); w = rng.standard_normal(v.shape).astype('f4'); w *= b0 / band(w)[16:56, 16:56].std() * np.sqrt((1 + e) ** 2 - 1); q.append(band(v + w)[16:56, 16:56].std() / b0)
    print('  must fail, %d %% more grain laid in: middle %.3f' % (100 * e, np.median(q)))
m = cv2.dilate(np.load(OWN / 'm/floor/mask4.npy').astype('u1'), np.ones((21, 21), 'u1')); far = cv2.resize(m, (W, H), interpolation=cv2.INTER_NEAREST) == 0; T = {a: np.zeros(3) for a in arms}; S = {(a, t): np.zeros(2, 'i8') for a in arms for t in (0, 2)}; n = 0
for y in range(0, H, 528):
    b = {a: part(c, a, y, y + 528) for a in arms}; k = far[y:y + 528] & (gb(b['unset'][..., 1], 12) < 16); n += k.sum(); v = {(a, t): lit(seen(f'{c}-{a}')[y:y + 528], t).astype('i4').max(-1)[k] for a in arms for t in (0, 2)}
    for a in arms: T[a] += b[a][k].sum(0, dtype='f8'); [S[a, t].__iadd__([((v[a, t] - v['unset', t]) > 2).sum(), ((v[a, t] - v['unset', t]) < -2).sum()]) for t in (0, 2)]
print('ground: %d px; unset holds %s DN' % (n, (T['unset'] / n).round(3)))
for a in arms[1:]: print('  %-11s mean change %s DN; as shown, over 2 of 255 brighter / darker: %d / %d; 2 stops up: %d / %d' % (a, ((T[a] - T['unset']) / n).round(4), *S[a, 0], *S[a, 2]))
print('  must fail, 0.2 DN laid in: the mean reads', ((T['unset'] + .2 * n - T['unset']) / n).round(3))

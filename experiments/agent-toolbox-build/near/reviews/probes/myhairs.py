"""Point 2: 22 lines on the dragonfly chosen by my eye, and wiped my way (light carried across from 7 px on each side), 30 px long. How many are named?"""
from base import *
from scipy.ndimage import map_coordinates
w = wide('dragonfly', 500); f = OUT / 'nets-d.pickle'
if f.exists(): w.__dict__.setdefault('_measured', {})['nets', 16] = pickle.loads(f.read_bytes())
L = [(2243,4290,2240,4345),(2225,4165,2231,4185),(2260,4017,2330,4037),(2370,4062,2440,4073),(2250,4103,2310,4120),(2360,4134,2420,4145),(2250,4187,2310,4207),(2330,4213,2390,4221),
     (2190,4252,2240,4275),(2095,4277,2160,4275),(2110,3970,2150,3990),(2822,4420,2814,4500),(2810,4690,2840,4695),(2760,4407,2850,4402),(2880,4495,2980,4480),(2745,4606,2870,4616),
     (2885,4665,2980,4655),(3045,4660,3065,4662),(2760,4708,2860,4710),(2874,4340,2874,4395),(3010,4750,3070,4728),(2975,4568,3060,4555)]
whole, (x0, y0) = np.asarray(w.whole).copy(), w.where(0, 0); I, J = np.indices(w.shape, sparse=True)
def wiped(v, lines, keep=0., aside=0):
    out = v.copy()
    for a, b, c, d in lines:
        n = np.hypot(c - a, d - b); u = np.array([c - a, d - b]) / n; q = np.array([-u[1], u[0]]); mx, my = (a + c) / 2 - x0 + q[0] * aside, (b + d) / 2 - y0 + q[1] * aside
        s = np.s_[int(my) - 24:int(my) + 25, int(mx) - 24:int(mx) + 25]; i, j = np.mgrid[s]; al, ac = (j - mx) * u[0] + (i - my) * u[1], (j - mx) * q[0] + (i - my) * q[1]
        m = np.clip(5 - np.abs(ac), 0, 1) * np.clip(16 - np.abs(al), 0, 1); t = np.clip((ac + 7) / 14, 0, 1)[..., None]
        side = lambda e: np.stack([map_coordinates(cv2.GaussianBlur(v[..., k], (0, 0), 1.), [my + al * u[1] + e * q[1], mx + al * u[0] + e * q[0]], order=1) for k in range(3)], -1)
        out[s] += (m * (1 - keep))[..., None] * (side(-7) * (1 - t) + side(7) * t - v[s])
    return out
def named(g, lines, aside=0):
    out = []
    for a, b, c, d in lines:
        n = np.hypot(c - a, d - b); q = np.array([-(d - b), c - a]) / n; x, y = (a + c) / 2 + q[0] * aside, (b + d) / 2 + q[1] * aside
        out.append(min((np.hypot(p[0] - x, p[1] - y) - p[2] for p in g), default=99) <= 0)
    return np.array(out)
real = lost(w, at='grid'); f.exists() or f.write_bytes(pickle.dumps(w._measured['nets', 16], protocol=5))
print('before:', len(real), 'places; my lines named', named(real, L).sum(), 'of', len(L), [k for k, v in enumerate(named(real, L)) if v])
for keep in (0., .3, .6):
    g = lost(w, at='grid', master=wiped(whole, L, keep)); y = named(g, L); print(f'wiped, {keep:.0%} of the line left: named {y.sum()} of {len(L)}; not', [k for k, v in enumerate(y) if not v], len(g), 'places')
    if keep == 0:
        rank = [min((k for k, p in enumerate(g.places) if np.hypot(p[0] - (a + c) / 2, p[1] - (b + d) / 2) <= p[2]), default=-1) for a, b, c, d in L]; print('  where each stands in the list:', rank, 'of', len(g))
        D = sys.modules['bench.drawing']; fine = lambda a: cv2.GaussianBlur(a, (0, 0), .5) - cv2.GaussianBlur(a, (0, 0), 1.); sh = []
        for r in rank:
            if r < 0: sh.append(None); continue
            x, y_, rr, p, _ = g.places[r]; k = w.numbers.index(p); s = np.s_[y_ - y0 - 14:y_ - y0 + 14, x - x0 - 14:x - x0 + 14]; A, B = (np.ascontiguousarray(np.asarray(w.planes[v])[s][..., 1]) for v in (k, k + 1))
            sh.append(round(float((fine(A) * fine(B))[6:-6, 6:-6].sum() / (D._band(A) * D._band(B))[6:-6, 6:-6].sum()), 2))
        print('  share of the finest band:', sh)
g = lost(w, at='grid', master=wiped(whole, L, 0., 22)); s0, s1 = named(real, L, 22), named(g, L, 22); print('sham, the same wiping 22 px aside of each line: newly named', (s1 & ~s0).sum(), 'of', len(L))

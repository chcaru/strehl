import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
"""Deck M: the 8 largest differences of round 1 against round 2 a window, spent places not left out, those of decks D and L left out. Written before they were looked at.
those of deck S left out. Many were used to tune round 2, so they cannot judge line S2; they say what the guard does where it does most."""
sys.path.insert(0, 'G:/strehl-work/qf-review-glintlines/py'); from w import *; from scipy import ndimage as nd
rt = lambda v: np.sqrt(np.maximum(v, 0)); P0 = json.loads((G/'r2/places-author.json').read_text()); D = {}; PL = json.loads((G/'r2/places-L.json').read_text())
for n in P0:
    X, Y = corner(WIN[n]); a, b = (np.load(R/f'qf-glintlines/fin/{n}/{f}.npy') for f in ('today+guard', 'today+guard3')); H, W = a.shape[:2]; d = nd.uniform_filter(np.sqrt(((rt(a)-rt(b))**2).sum(-1)), 7); pk = np.argwhere((d == nd.maximum_filter(d, 21)) & (d > .001)); pk = pk[np.argsort(-d[tuple(pk.T)])]; got = []; old = [q[:2] for q in P0[n]['D']+PL[n]['L']]
    for y, x in pk:
        x, y, v = int(x)+X, int(y)+Y, float(d[y, x])
        if 256 <= x-X < W-256 and 256 <= y-Y < H-256 and all(np.hypot(x-q[0], y-q[1]) >= 60 for q in got+old): got.append((x, y, round(v, 4)))
        if len(got) == 8: break
    D[n] = {'M': got}; print(n, got[0][2], got[-1][2])
(G/'r2/places-M.json').write_text(json.dumps(D))

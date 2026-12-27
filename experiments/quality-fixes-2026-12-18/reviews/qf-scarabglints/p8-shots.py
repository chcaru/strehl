"""The refused master, lines 3 and 4: both mixes and the cure against the single sharp shot through A2, at the touched cells 64 px or more from a cut edge."""
from fin8 import *
from see import shot, P
def ab(v): return cv2.GaussianBlur(cv2.cvtColor(v.astype(np.float32) / 65535, cv2.COLOR_RGB2LAB), (0, 0), 1.2)
for name in NAMES:
    w, (x0, y0), F, cv = his(name); h, wd = w.shape; mF = np.load(R / f'out/maskF-{name}.npy'); mN = np.load(R / f'out/maskN-{name}.npy'); V = {'cure': cv, 'F': np.load(R / f'out/mixF-{name}.npy'), 'N': np.load(R / f'out/mixN-{name}.npy')}; d = P[name]; q0 = rimmed(name); rows, by, bad = [], {}, {k: np.zeros((h, wd), bool) for k in 'FN'}
    for k in np.flatnonzero((d['best'] > .5) & (d['alike'] > .85)):
        X, Y = int(d['X'][k]), int(d['Y'][k]); s = np.s_[Y - y0 - 20:Y - y0 + 20, X - x0 - 20:X - x0 + 20]; q = mF[s]
        if q.size == 1600 and q.mean() > .02 and q0[s].all() and min(X - x0, Y - y0, x0 + wd - X, y0 + h - Y) > 90: by.setdefault(int(d['pair'][k]), []).append((X, Y))
    for k, some in by.items():
        S = shot(name, w, k)
        for X, Y in some:
            a = {n: owner(v, x0, y0, X - 48, Y - 48, 96, 96) for n, v in (('S', S), *V.items())}; s = np.s_[Y - y0 - 48:Y - y0 + 48, X - x0 - 48:X - x0 + 48]; m = mF[s] > .5; L = {n: ab(v) for n, v in a.items()}; dc = {n: np.hypot(*np.moveaxis((L[n] - L['S'])[..., 1:], 2, 0)) for n in V}
            rows.append([X, Y, k, *(float(np.sqrt((((a[n].astype(np.float32) - a['S']) / 257)[m] ** 2).mean())) for n in V)])
            c = np.s_[20:76, 20:76]
            for n in 'FN': bad[n][s][c] |= ((mF[s] > .3) & (dc[n] > 14) & (dc[n] > dc['cure'] + 7))[c]
    r = np.array(rows); md = np.median(r[:, 3:], 0); print(f'## {name}: {len(r)} cells; off the shot, codes, middle: cure {md[0]:.2f} F {md[1]:.2f} N {md[2]:.2f}; farther than the cure: F {(r[:, 4] > r[:, 3]).sum()} N {(r[:, 5] > r[:, 3]).sum()}; N against F: nearer {(r[:, 5] < r[:, 4]).sum()} farther {(r[:, 5] > r[:, 4]).sum()}, most {(r[:, 5] - r[:, 4]).max():+.2f} | colour spoilt px: F {bad["F"].sum()} N {bad["N"].sum()}, in N alone {(bad["N"] & ~bad["F"]).sum()}', flush=True)

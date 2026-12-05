"""Per-range fits of the span-1 and span-2 in-focus tile shifts: scale, rotation and translation per plane step,
with bootstrap errors, to see what the data itself supports before any global prior.
"""
import sys
import numpy as np

R = np.load(sys.argv[1])["rows"]
i, j = R[:, 0].astype(int), R[:, 1].astype(int)
px, py, dx, dy = R[:, 2], R[:, 3], R[:, 4], R[:, 5]
a11, a12, a22, wsum, resid, cover = R[:, 6], R[:, 7], R[:, 8], R[:, 9], R[:, 10], R[:, 11]
det = a11 * a22 - a12 * a12
tr = a11 + a22
lam_min = 0.5 * (tr - np.sqrt(np.maximum(tr * tr - 4 * det, 0)))
sig2 = resid / np.maximum(lam_min, 1e-30)
ok = (cover > 0.05) & (sig2 < 0.25 ** 2) & (np.hypot(dx, dy) < 6)
rng = np.random.default_rng(1)


def fit(sel, with_rot=True):
    x, y, u, v = px[sel], py[sel], dx[sel], dy[sel]
    s = (j - i)[sel].astype(float)
    u, v = u / s, v / s
    cols = [np.concatenate([x, y]), np.concatenate([np.ones_like(x), np.zeros_like(x)]), np.concatenate([np.zeros_like(x), np.ones_like(x)])]
    if with_rot:
        cols.insert(1, np.concatenate([-y, x]))
    A = np.stack(cols, axis=1)
    b = np.concatenate([u, v])
    w = np.ones(len(b))
    for _ in range(5):
        sol, *_ = np.linalg.lstsq(A * w[:, None], b * w, rcond=None)
        r = b - A @ sol
        sc = 1.4826 * np.median(np.abs(r)) + 1e-6
        w = np.where(np.abs(r) > 2 * sc, 2 * sc / np.abs(r), 1.0)
    return sol, sc


print("range      span tiles   g ppm/plane        rot urad/plane     tx px/plane   ty px/plane   robust sd px/plane | no-rot fit g")
for lo in range(0, 180, 15):
    hi = lo + 15
    for s in (1, 2):
        sel = ok & (i >= lo) & (j <= hi) & ((j - i) == s)
        if sel.sum() < 30:
            print(f"{lo:3d}-{hi:3d}   {s}   {int(sel.sum())}  too few")
            continue
        sol, sc = fit(sel)
        idx = np.flatnonzero(sel)
        boots = []
        for _ in range(40):
            pick = rng.choice(idx, len(idx))
            m = np.zeros(len(sel), bool)
            bs, _ = fit(pick)
            boots.append(bs)
        sd = np.std(boots, axis=0)
        s0, _ = fit(sel, with_rot=False)
        xs, ys = px[sel], py[sel]
        print(f"{lo:3d}-{hi:3d}   {s}  {int(sel.sum()):5d}   {sol[0] * 1e6:+7.1f} +-{sd[0] * 1e6:5.1f}   {sol[1] * 1e6:+7.1f} +-{sd[1] * 1e6:5.1f}   {sol[2]:+.3f} +-{sd[2]:.3f}  {sol[3]:+.3f} +-{sd[3]:.3f}   {sc:.3f}  | {s0[0] * 1e6:+7.1f}   x-extent {xs.min():+.0f}..{xs.max():+.0f} y {ys.min():+.0f}..{ys.max():+.0f}")

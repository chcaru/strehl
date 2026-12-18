"""Estimator check for the colour focus offsets: the engine's peak (axial-colour.rs `peak`: two [1,2,1]/4
smoothings, the run above 30 % of the amplitude over the floor, a weighted parabola in log) against this
lane's (3-plane box smoothing, parabola through the maximum and its neighbours), on the band energies saved
by axialband.py. Usage: python peakcheck.py NPZ..."""
import sys
import numpy as np

def engine_peak(c):
    n = len(c); s = c.astype(float).copy()
    for _ in range(2):
        p = s.copy(); s = 0.25 * np.r_[p[0], p[:-1]] + 0.5 * p + 0.25 * np.r_[p[1:], p[-1]]
    floor = s.min(); k = int(np.argmax(s)); amp = s[k] - floor
    if amp <= 0 or k < 2 or k + 3 > n or amp < max(floor, 1e-300): return None
    lo = hi = k
    while lo > 0 and s[lo - 1] - floor > 0.3 * amp and k - lo < 12: lo -= 1
    while hi + 1 < n and s[hi + 1] - floor > 0.3 * amp and hi - k < 12: hi += 1
    if hi - lo < 3: return None
    t = np.arange(lo, hi + 1) - k; e = s[lo:hi + 1] - floor; e = np.maximum(e, 1e-300)
    w = e * e; A = np.stack([np.ones_like(t), t, t * t], 1).astype(float)
    sol = np.linalg.lstsq(A * np.sqrt(w)[:, None], np.log(e) * np.sqrt(w), rcond=None)[0]
    if sol[2] >= -1e-6: return None
    off = -sol[1] / (2 * sol[2])
    return k + off if abs(off) < 2.5 else None

def lane_peak(c):
    n = len(c); s = np.convolve(np.pad(c, 1, mode="edge"), np.ones(3) / 3, mode="valid"); i = int(np.argmax(s))
    if i in (0, n - 1): return None
    a, b, d = s[i - 1], s[i], s[i + 1]; den = a - 2 * b + d
    return i + (float(np.clip(0.5 * (a - d) / den, -0.5, 0.5)) if den < 0 else 0.0)

for f in sys.argv[1:]:
    z = np.load(f); E = z["E"].astype(float); n = E.shape[0]
    step = float(np.median(np.abs(np.diff(z["focus"]))))
    for bi, b in enumerate(("fine", "mid", "coarse")):
        out = []
        for est, fn in (("engine", engine_peak), ("lane", lane_peak)):
            o = {"R": [], "B": [], "G1-G2": []}
            for y in range(E.shape[3]):
                for x in range(E.shape[4]):
                    g = fn((E[:, 1, bi, y, x] + E[:, 2, bi, y, x]) / 2)
                    if g is None or g < 3 or g > n - 4: continue
                    for key, cv in (("R", E[:, 0, bi, y, x]), ("B", E[:, 3, bi, y, x])):
                        p = fn(cv)
                        if p is not None: o[key].append(p - g)
                    p1, p2 = fn(E[:, 1, bi, y, x]), fn(E[:, 2, bi, y, x])
                    if p1 is not None and p2 is not None: o["G1-G2"].append(p1 - p2)
            out.append(f"{est}: " + ", ".join(f"{k} {np.median(v):+.2f} ({np.median(v) * step:+.0f} u, n {len(v)})" for k, v in o.items() if v))
        print(f"{f.split('/')[-1]} {b:6s} | " + " | ".join(out), flush=True)

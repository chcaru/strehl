"""Per-pixel depth from an aligned focal volume (volume.py), at plane px.

usage: python finedepth.py <vol.npy> <out.npz> [window sigma, plane px; default 1.5] [rows y0:y1]

Focus measure: the green plane minus its Gaussian (sigma 1 plane px; the engine's finest band,
depth-guide.rs), squared, averaged in a Gaussian window of the given sigma. Per pixel the curve over
frames is smoothed once ([1,2,1]/4) and a log-parabola is fitted by least squares over the five
frames about its maximum (sub-frame peak). Contrast is (peak - floor) / floor of the smoothed curve,
the engine's definition. A second peak: the highest local maximum at least 5 frames from the first,
with its height above the floor relative to the first's.

Also fitted, the same way, on the odd frames alone and the even frames alone (each with half the
sampling): their difference is a model-free reading of the estimate's noise (`odd`, `even`).
"""
import sys
import time

import numpy as np
from scipy.ndimage import gaussian_filter


def band_energy(g, sw):
    hp = g - gaussian_filter(g, 1.0)
    return gaussian_filter(hp * hp, sw)


def peak_fit(E, kidx):
    """E: (K, n) energies; kidx: (K,) frame index of each row. Returns depth, contrast, 2nd."""
    K, n = E.shape
    S = E.copy()
    S[1:-1] = 0.25 * E[:-2] + 0.5 * E[1:-1] + 0.25 * E[2:]
    floor = S.min(0)
    k0 = S.argmax(0)
    top = S[k0, np.arange(n)]
    con = (top - floor) / np.maximum(floor, 1e-12)
    # five-point log-parabola about k0 (clipped to the ends)
    lo = np.clip(k0 - 2, 0, K - 5)
    rows = lo[None, :] + np.arange(5)[:, None]
    v = np.log(np.maximum(S[rows, np.arange(n)[None, :]], 1e-12))
    t = rows - k0[None, :]
    w = np.ones_like(v)
    # weighted least squares of v = a + b t + c t^2, per column
    T0 = w.sum(0); T1 = (w * t).sum(0); T2 = (w * t * t).sum(0)
    T3 = (w * t ** 3).sum(0); T4 = (w * t ** 4).sum(0)
    V0 = (w * v).sum(0); V1 = (w * v * t).sum(0); V2 = (w * v * t * t).sum(0)
    M = np.stack([np.stack([T0, T1, T2], -1), np.stack([T1, T2, T3], -1),
                  np.stack([T2, T3, T4], -1)], -2)
    rhs = np.stack([V0, V1, V2], -1)[..., None]
    coef = np.linalg.solve(M, rhs)[..., 0]
    b, c = coef[:, 1], coef[:, 2]
    off = np.where(c < 0, -b / (2 * np.where(c < 0, c, -1)), 0.0)
    off = np.clip(off, -2, 2)
    kk = k0 + off
    # frame index (fractional), mapped through kidx (linear between rows)
    depth = np.interp(kk, np.arange(K), kidx)
    # a second peak: local maxima at least 5 rows away
    locmax = np.zeros_like(S, bool)
    locmax[1:-1] = (S[1:-1] >= S[:-2]) & (S[1:-1] >= S[2:])
    far = np.abs(np.arange(K)[:, None] - k0[None, :]) >= 5
    cand = np.where(locmax & far, S, -np.inf)
    k2 = cand.argmax(0)
    s2 = cand[k2, np.arange(n)]
    rel2 = np.where(np.isfinite(s2), (s2 - floor) / np.maximum(top - floor, 1e-12), 0.0)
    return depth.astype(np.float32), con.astype(np.float32), np.interp(k2, np.arange(K), kidx).astype(np.float32), rel2.astype(np.float32)


def main():
    vpath, out = sys.argv[1:3]
    sw = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
    vol = np.load(vpath, mmap_mode="r")
    K, H, W, _ = vol.shape
    if len(sys.argv) > 4:
        y0, y1 = (int(v) for v in sys.argv[4].split(":"))
    else:
        y0, y1 = 0, H
    strip, m = 256, 16
    keys = ["depth", "con", "d2", "rel2", "odd", "even", "odd_con", "even_con"]
    res = {k: np.zeros((y1 - y0, W), np.float32) for k in keys}
    t0 = time.time()
    for s in range(y0, y1, strip):
        a, b = max(s - m, 0), min(s + strip + m, H)
        E = np.empty((K, b - a, W), np.float32)
        for k in range(K):
            E[k] = band_energy(vol[k, a:b, :, 1].astype(np.float32), sw)
        lo, hi = s - a, s - a + min(strip, y1 - s)
        Ec = E[:, lo:hi].reshape(K, -1)
        d, c, d2, r2 = peak_fit(Ec, np.arange(K, dtype=np.float64))
        do, co, _, _ = peak_fit(Ec[1::2], np.arange(1, K, 2, dtype=np.float64))
        de, ce, _, _ = peak_fit(Ec[0::2], np.arange(0, K, 2, dtype=np.float64))
        sl = slice(s - y0, s - y0 + hi - lo)
        for k, v in zip(keys, (d, c, d2, r2, do, de, co, ce)):
            res[k][sl] = v.reshape(hi - lo, W)
        print(f"rows {s}..{s + hi - lo} {time.time() - t0:.0f} s", flush=True)
    np.savez_compressed(out, y0=y0, sw=sw, **res)


if __name__ == "__main__":
    main()

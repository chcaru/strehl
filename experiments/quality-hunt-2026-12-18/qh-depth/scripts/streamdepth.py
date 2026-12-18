"""Per-pixel depth and focus contrast at plane px, streamed over a capture's frames (no volume kept).

usage: python streamdepth.py <capture> <render dir> <warpmap> <out.npz> [window sigma, default 1.5]

The same measure as finedepth.py (green minus its sigma-1 Gaussian, squared, Gaussian window; the
curve smoothed once with [1,2,1]/4 over frames, the engine's end rule), but with a three-point
log-parabola about the maximum, kept with O(1) frames in memory. A peak in the first two or last two
frames is not interior: contrast 0 there (the engine's rule, axial-colour.rs `peak`).
"""
import json
import os
import sys
import time

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(__file__))
import dcommon as dc  # noqa: E402


def main():
    cap, rdir, wpath, out = sys.argv[1:5]
    sw = float(sys.argv[5]) if len(sys.argv) > 5 else 1.5
    frames = json.load(open(os.path.join(rdir, "result.depth.json")))["frames"]
    warps, (w, h) = dc.read_warpmap(wpath)
    K = len(frames)
    assert len(warps) == K
    t0 = time.time()

    def energy(k):
        arw = dc.restore(os.path.join(cap, frames[k]))
        cfa, pat = dc.read_cfa(arw)
        os.remove(arw)
        g = dc.quad_rgb(cfa, pat)[..., 1]
        del cfa
        a, b = warps[k]
        mx, my = dc.pull_maps(a, b, w, h)
        g = cv2.remap(g, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        hp = g - gaussian_filter(g, 1.0)
        return gaussian_filter(hp * hp, sw)

    Ep, Ec = None, energy(0)
    top = np.full((h, w), -np.inf, np.float32)
    floor = np.full((h, w), np.inf, np.float32)
    left = np.zeros((h, w), np.float32)
    right = np.zeros((h, w), np.float32)
    kb = np.zeros((h, w), np.int16)
    Sprev = None
    for k in range(K):
        En = energy(k + 1) if k + 1 < K else Ec
        Ep_ = Ec if Ep is None else Ep
        S = 0.25 * Ep_ + 0.5 * Ec + 0.25 * En
        if k > 0:
            pend = kb == k - 1
            right[pend] = S[pend]
        up = S > top
        top[up] = S[up]
        kb[up] = k
        left[up] = (Sprev if Sprev is not None else S)[up]
        np.minimum(floor, S, out=floor)
        Sprev = S
        Ep, Ec = Ec, En
        print(f"{k + 1}/{K} {time.time() - t0:.0f} s", flush=True)
    pend = kb == K - 1
    right[pend] = top[pend]
    l, c, r = (np.log(np.maximum(v, 1e-12)) for v in (left, top, right))
    den = l - 2 * c + r
    off = np.where(den < 0, 0.5 * (l - r) / np.where(den < 0, den, -1), 0.0)
    depth = kb + np.clip(off, -1, 1)
    con = (top - floor) / np.maximum(floor, 1e-12)
    interior = (kb >= 2) & (kb + 3 <= K)
    con = np.where(interior, con, 0.0)
    np.savez_compressed(out, depth=depth.astype(np.float32), con=con.astype(np.float32),
                        top=top, floor=floor, K=K, sw=sw)


if __name__ == "__main__":
    main()

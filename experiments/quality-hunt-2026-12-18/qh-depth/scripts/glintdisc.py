"""The defocus disc's growth per frame, from glints in the aligned focal volume.

usage: python glintdisc.py <vol.npy> <master.tiff> <out.txt>

Glints: the brightest isolated compact maxima of the master's green (reduced to plane px by 2 x 2
means). Per glint: its best frame (the frame where its 3 x 3 peak is highest); in frames +-d from it
(d = 6 ... 30) its light in a 121 px window, less the window's median, kept above 2 % of that
frame's maximum; radius from the second moment, r = 2 sqrt(var per axis) (a uniform disc of radius
r has var r^2 / 4 per axis). The slope of r against |d| is the disc radius growth per frame.
Control: a synthetic uniform disc of radius 10 px through the same moment reads back 10.
"""
import sys

import numpy as np
import tifffile
from scipy.ndimage import maximum_filter, gaussian_filter

HALF = 60
RING = float(__import__("os").environ.get("RING", "0.3"))


def radius(win):
    b = np.median(win)
    v = win - b
    v[v < 0.02 * v.max()] = 0
    s = v.sum()
    if s <= 0:
        return np.nan
    y, x = np.mgrid[:win.shape[0], :win.shape[1]]
    cx, cy = (v * x).sum() / s, (v * y).sum() / s
    var = 0.5 * ((v * (x - cx) ** 2).sum() + (v * (y - cy) ** 2).sum()) / s
    return 2 * np.sqrt(var)


def control():
    y, x = np.mgrid[:121, :121]
    disc = ((x - 60) ** 2 + (y - 60) ** 2 <= 100).astype(float) * 50 + 3
    return radius(disc)


def main():
    vpath, mpath, out = sys.argv[1:4]
    vol = np.load(vpath, mmap_mode="r")
    K, H, W, _ = vol.shape
    g = tifffile.imread(mpath)[..., 1]
    g = g[: 2 * H, : 2 * W].reshape(H, 2, W, 2).mean((1, 3))
    sm = gaussian_filter(g, 1.0)
    mx = maximum_filter(sm, 81)
    cand = np.argwhere((sm == mx) & (sm > np.percentile(sm, 99.9)))
    cand = cand[(cand[:, 0] > HALF + 5) & (cand[:, 0] < H - HALF - 5) & (cand[:, 1] > HALF + 5) & (cand[:, 1] < W - HALF - 5)]
    # isolation: the 81 px max is the peak and the ring 20-60 px holds little light
    rows = []
    order = np.argsort(-sm[cand[:, 0], cand[:, 1]])
    for y, x in cand[order][:200]:
        cube = np.asarray(vol[:, y - HALF:y + HALF + 1, x - HALF:x + HALF + 1, 1], np.float32)
        pk = cube[:, HALF - 1:HALF + 2, HALF - 1:HALF + 2].mean((1, 2))
        kb = int(pk.argmax())
        ring = cube[kb].copy()
        ring[HALF - 15:HALF + 16, HALF - 15:HALF + 16] = 0
        if ring.max() > RING * pk[kb]:
            continue
        for d in range(6, 31, 4):
            for sgn in (-1, 1):
                k = kb + sgn * d
                if 0 <= k < K:
                    rows.append((y, x, kb, sgn * d, radius(cube[k])))
    rows = np.array(rows)
    with open(out, "w") as f:
        f.write(f"control: synthetic disc radius 10 -> {control():.2f}\n")
        f.write(f"glints used: {len(np.unique(rows[:, :2], axis=0))}\n")
        for sgn in (-1, 1):
            sel = np.sign(rows[:, 3]) == sgn
            ds = np.abs(rows[sel, 3]); rs = rows[sel, 4]
            ok = np.isfinite(rs)
            A = np.stack([ds[ok], np.ones(ok.sum())], 1)
            slope, icpt = np.linalg.lstsq(A, rs[ok], rcond=None)[0]
            meds = [(d, np.median(rs[ok][ds[ok] == d])) for d in range(6, 31, 4)]
            f.write(f"side {'before' if sgn < 0 else 'after'} the best frame: slope {slope:.3f} plane px "
                    f"radius per frame, intercept {icpt:.2f}; median r by |d|: "
                    + ", ".join(f"{d}:{m:.1f}" for d, m in meds) + "\n")
            # per-glint slopes for spread
            sl = []
            for key in np.unique(rows[sel][:, :2], axis=0):
                m = (rows[sel][:, 0] == key[0]) & (rows[sel][:, 1] == key[1]) & ok
                if m.sum() >= 4:
                    sl.append(np.polyfit(ds[m], rs[m], 1)[0])
            if sl:
                f.write(f"   per-glint slopes: n {len(sl)}, median {np.median(sl):.3f}, quartiles "
                        f"{np.percentile(sl, 25):.3f} {np.percentile(sl, 75):.3f}\n")
    print(open(out).read())


if __name__ == "__main__":
    main()

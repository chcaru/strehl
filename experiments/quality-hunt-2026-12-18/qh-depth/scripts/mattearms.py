"""The matte arms against one fixed outline: today's file, a level cut alone, focus evidence alone, and
the two united (the hybrid), at several levels.

usage: python mattearms.py <tag> <stream.npz> <today.tiff> <unkeyed.tiff> <out dir> [T] [r]

The stream map is first resampled onto the master's grid (dcommon.page_to_stream_affine; the first
version of this table omitted it and its evidence sat up to 20 plane px off at the frame's edges).
Fixed reference outline: unkeyed develop luminance over 1 nit (2 x 2 means at plane px, holes
filled), the same for every arm. For each arm: mean nits and the share of non-zero pixels by
distance outside that outline; and the risk, pixels the arm zeroes that are over 0.5 / 2 nits in the
unkeyed develop. Arms (matte.py's construction, plane px, then master px with a 1 px feather):
  level L     : 2 x 2 mean luminance over L nits, holes under 20 000 plane px filled (a level key
                with no protecting disc: lane qh-code's proto 2 in spirit, not its code)
  evidence    : focus contrast >= T, specks dropped, dilated 3 plane px, holes filled
  hybrid L    : the union of the two, holes filled
The difference between `level L` and `hybrid L` in the risk count is what the focus evidence keeps
that a level alone would cut (the control for the evidence's worth).
"""
import json
import os
import sys

import cv2
import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(__file__))
from matte import lin, nits, build, BINS  # noqa: E402


def fill(m):
    holes = ndi.binary_fill_holes(m) & ~m
    lab, n = ndi.label(holes)
    sizes = ndi.sum(holes, lab, np.arange(1, n + 1))
    small = np.zeros(n + 1, bool)
    small[1:] = sizes < 20000
    return m | small[lab]


def up(m):
    mm = np.repeat(np.repeat(m, 2, 0), 2, 1).astype(np.float32)
    return cv2.GaussianBlur(mm, (0, 0), 1.0)


def main():
    tag, spath, tpath, upath, od = sys.argv[1:6]
    T = float(sys.argv[6]) if len(sys.argv) > 6 else 20.0
    rr = int(sys.argv[7]) if len(sys.argv) > 7 else 3
    os.makedirs(od, exist_ok=True)
    con = np.load(spath)["con"]
    # the stream map lives on the alignment reference frame; the develop on the master's grid
    import dcommon as dc
    aff, cc = dc.page_to_stream_affine(os.path.join(dc.ATLAS, os.environ.get("RTAG", tag.split("-")[0])), con)
    con = dc.to_master(con, aff)
    h2, w2 = con.shape
    H, W = 2 * h2, 2 * w2
    un = lin(tifffile.imread(upath)[:H, :W])
    n_un = nits(un)
    del un
    n_today = nits(lin(tifffile.imread(tpath)[:H, :W]))
    lev = n_un.reshape(h2, 2, w2, 2).mean((1, 3))
    ref = fill(lev > 1.0)
    refm = np.repeat(np.repeat(ref, 2, 0), 2, 1)
    dist = cv2.distanceTransform((~refm).astype(np.uint8), cv2.DIST_L2, 5)
    ev = build(con, T, rr)
    arms = {"today": None, "evidence": ev}
    for L in (0.1, 0.2, 0.5):
        arms[f"level {L}"] = fill(lev > L)
        arms[f"hybrid {L}"] = fill(ev | (lev > L))
    out = {}
    L_ = [f"{tag}: stream map moved to the master grid (ECC {cc:.3f}, scale {aff[0, 0]:.4f} / {aff[1, 1]:.4f}); fixed outline = unkeyed over 1 nit ({ref.mean() * 100:.1f} % of the frame); T {T}, r {rr}",
          "arm | " + " | ".join(f"{a}-{b if b < 10 ** 6 else 'inf'} px" for a, b in BINS)
          + " | cut px > 0.5 nit | > 2 nit"]
    for name, m in arms.items():
        nv = n_today if m is None else n_un * up(m)
        row = []
        for a, b in BINS:
            s = (dist >= a) & (dist <= b)
            row.append((float(nv[s].mean()), float((nv[s] > 1e-6).mean())))
        zero = (n_today == 0) if m is None else (up(m) < 0.5)
        c05 = int((zero & (n_un > 0.5)).sum())
        c2 = int((zero & (n_un > 2.0)).sum())
        out[name] = dict(bins=row, cut05=c05, cut2=c2)
        L_.append(f"{name} | " + " | ".join(f"{v:.4f} ({s * 100:.0f} %)" for v, s in row) + f" | {c05} | {c2}")
    row = []
    for a, b in BINS:
        s = (dist >= a) & (dist <= b)
        row.append(float(n_un[s].mean()))
    L_.append("unkeyed | " + " | ".join(f"{v:.4f}" for v in row))
    open(os.path.join(od, f"{tag}-arms.txt"), "w").write("\n".join(L_) + "\n")
    json.dump(out, open(os.path.join(od, f"{tag}-arms.json"), "w"), indent=1)
    print("\n".join(L_))


if __name__ == "__main__":
    main()

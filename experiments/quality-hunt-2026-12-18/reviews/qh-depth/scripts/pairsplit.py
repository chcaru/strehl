"""Split a pairgeom.py field by depth confidence and NCC, and say where vertical disparity lives.

usage: python pairsplit.py <field.npy> <con.npy (grid of the field)> <block> <label>
"""
import sys

import numpy as np
from scipy.stats import spearmanr


def summ(r, tag):
    xs, ys, dx, dy, ncc, d = r.T
    if len(r) < 5:
        return f"  {tag}: {len(r)} blocks"
    p = np.polyfit(d, dx, 1)
    res = dx - np.polyval(p, d)
    return (f"  {tag}: blocks {len(r)}; slope {p[0]:+.4f} px a frame, Spearman {spearmanr(d, dx).correlation:+.3f}, "
            f"resid robust sd {1.4826 * np.median(np.abs(res - np.median(res))):.2f}, |res|>2 px {100 * np.mean(np.abs(res) > 2):.1f} %; "
            f"dy median {np.median(dy):+.3f}, p95 |dy| {np.percentile(np.abs(dy), 95):.2f}, |dy|>1 px {100 * np.mean(np.abs(dy) > 1):.1f} %")


def main():
    f, cpath, B, label = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    r = np.load(f)
    con = np.load(cpath)
    frac = []
    for x, y in r[:, :2]:
        x0, y0 = int(x - B / 2), int(y - B / 2)
        frac.append((con[y0:y0 + B, x0:x0 + B] >= 20).mean())
    frac = np.array(frac)
    print(label)
    print(summ(r, "all textured blocks"))
    print(summ(r[frac >= 0.7], "depth confident (contrast >= 20 on >= 70 % of the block)"))
    print(summ(r[frac < 0.1], "depth not measured (< 10 % confident: out of range, filled)"))
    print(summ(r[(frac >= 0.7) & (r[:, 4] >= 0.9)], "confident and NCC >= 0.9"))


if __name__ == "__main__":
    main()

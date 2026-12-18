"""The fine depth map against the engine's page, and its precision from odd / even half-stacks.

usage: python finecheck.py <finedepth.npz> <render tag> <um per frame> <out dir>

Writes <out>/finecheck.txt and an orientation overview (resized). Precision: the robust sd of
(odd - even) over pixels with contrast >= 20, divided by sqrt 2 for one half-stack and again by
sqrt 2 for the full stack (DERIVED: the full stack has twice the samples; an upper bound, since
odd and even also differ by the parabola fit's sampling bias). Placebo: odd against even with the
even map shifted 40 px sideways must read far worse (it is the same statistic on unrelated pixels).
"""
import os
import sys

import cv2
import numpy as np
import tifffile

sys.path.insert(0, os.path.dirname(__file__))
import dcommon as dc  # noqa: E402


def rsd(v):
    v = v[np.isfinite(v)]
    return 1.4826 * np.median(np.abs(v - np.median(v)))


def page_up(page, H, W):
    """The engine's cell page at plane px (nearest cell; cells of 8 plane px)."""
    up = np.repeat(np.repeat(page, 8, 0), 8, 1)
    out = np.full((H, W), np.nan, np.float32)
    out[: up.shape[0], : up.shape[1]] = up[:H, :W]
    return out


def main():
    fpath, tag, umf, od = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
    os.makedirs(od, exist_ok=True)
    f = np.load(fpath)
    dep, con, odd, even, rel2 = f["depth"], f["con"], f["odd"], f["even"], f["rel2"]
    H, W = dep.shape
    page, pcon, meta = dc.depth_map(os.path.join(dc.ATLAS, tag))
    pu = page_up(page, H, W)
    pc = page_up(pcon, H, W)
    L = []
    for th in (5, 20, 50):
        s = con >= th
        dh = (odd - even)[s]
        sh = rsd(dh)
        L.append(f"contrast >= {th}: {s.mean() * 100:.1f} % of pixels; odd - even robust sd {sh:.3f} frames "
                 f"-> one half-stack {sh / np.sqrt(2):.3f}, full stack {sh / 2:.3f} frames "
                 f"= {sh / 2 * umf:.1f} um; median odd - even {np.median(dh):+.3f}")
    s = con >= 20
    sh_pl = rsd((odd - np.roll(even, 40, 1))[s & np.roll(s, 40, 1)])
    L.append(f"placebo (even shifted 40 px): odd - even robust sd {sh_pl:.3f} frames")
    both = s & (pc >= 20)
    dd = (dep - pu)[both]
    L.append(f"fine minus the engine's page where both are confident: median {np.median(dd):+.3f}, "
             f"robust sd {rsd(dd):.3f}, p95 |d| {np.percentile(np.abs(dd), 95):.2f} frames ({both.mean() * 100:.1f} % of pixels)")
    L.append(f"engine page filled from neighbours (contrast 0): {np.mean(pcon == 0) * 100:.1f} % of cells; "
             f"fine map pixels with contrast < 1: {np.mean(con < 1) * 100:.1f} %")
    sub = con >= 5
    for r in (0.3, 0.5):
        L.append(f"second peak >= {r} of the first, 5+ frames away, among contrast >= 5 pixels: "
                 f"{np.mean(rel2[sub] >= r) * 100:.1f} %")
    open(os.path.join(od, "finecheck.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    # orientation overview, resized by 8
    n = 64
    def col(d, c):
        dd = (np.clip(d / (n - 1), 0, 1) * 255).astype(np.uint8)
        im = cv2.applyColorMap(dd, cv2.COLORMAP_TURBO)
        im[c < 5] = (im[c < 5] * 0.25).astype(np.uint8)
        return im
    sm = lambda a: cv2.resize(a, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    pan = np.concatenate([sm(col(dep, con)), sm(col(pu, pc))], 1)
    cv2.imwrite(os.path.join(od, f"{tag}-fine-vs-page-overview-resized.png"), pan)


if __name__ == "__main__":
    main()

"""A ground matte from focus evidence, against today's develop (keyed or not).

usage: python matte.py <tag> <stream.npz> <today.tiff> <unkeyed.tiff> <out dir> [T] [r] [L]

Evidence: per-pixel focus contrast from streamdepth.py (plane px) >= T (default 20: the far ground of
the green scarab reads 16.6 at its 99.9th percentile), components under 40 plane px dropped (specks),
dilated by r plane px (default 3), the 40 plane px at the frame edge excluded (the warps replicate
the edge there, which reads as huge contrast); in the hybrid, united with pixels brighter than L nits
in the unkeyed develop (2 x 2 mean); holes under 20 000 plane px filled. Upsampled to master px
(nearest), feathered by a Gaussian of 1 master px, and applied to the unkeyed develop in linear light
(sRGB decoded, multiplied, encoded).

Measured, in nits (linear luminance x 203, SDR white): by distance from the matte's outline outside
it (1-2, 3-4, 5-8, 9-16, 17-32, 33-64 px, and beyond 64), the mean and the share of non-zero pixels in
today's file and in the matted file; the risk: pixels the matte zeroes that are over 0.5 nit in the
unkeyed develop, as connected components, the largest listed and cropped; and the same count for
today's key where today's file is keyed (pixels it zeroes that are over 0.5 nit unkeyed).
"""
import json
import os
import sys

import cv2
import numpy as np
import tifffile
from scipy import ndimage as ndi

BINS = [(1, 2), (3, 4), (5, 8), (9, 16), (17, 32), (33, 64), (65, 10 ** 6)]


def lin(srgb16):
    v = srgb16.astype(np.float32) / 65535.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def enc(v):
    v = np.clip(v, 0, 1)
    s = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    return (s * 65535 + 0.5).astype(np.uint16)


def nits(l):
    return 203.0 * (0.2126 * l[..., 0] + 0.7152 * l[..., 1] + 0.0722 * l[..., 2])


def build(con, T, r, level=None, L=0.0):
    e = con >= T
    e[:40] = 0; e[-40:] = 0; e[:, :40] = 0; e[:, -40:] = 0     # warp replication at the frame edge
    lab, n = ndi.label(e)
    sizes = ndi.sum(e, lab, np.arange(1, n + 1))
    keep = np.zeros(n + 1, bool)
    keep[1:] = sizes >= 40
    e = keep[lab]
    if r > 0:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        e = cv2.dilate(e.astype(np.uint8), k) > 0
    if level is not None and L > 0:
        e = e | (level > L)                                      # hybrid: or brighter than L nits
    holes = ndi.binary_fill_holes(e) & ~e
    lab, n = ndi.label(holes)
    sizes = ndi.sum(holes, lab, np.arange(1, n + 1))
    small = np.zeros(n + 1, bool)
    small[1:] = sizes < 20000
    return e | small[lab]


def main():
    tag, spath, tpath, upath, od = sys.argv[1:6]
    T = float(sys.argv[6]) if len(sys.argv) > 6 else 20.0
    r = int(sys.argv[7]) if len(sys.argv) > 7 else 3
    Lh = float(sys.argv[8]) if len(sys.argv) > 8 else 0.0
    os.makedirs(od, exist_ok=True)
    con = np.load(spath)["con"]
    import dcommon as dc
    aff, _ = dc.page_to_stream_affine(os.path.join(dc.ATLAS, os.environ.get("RTAG", tag.split("-")[0])), con)
    con = dc.to_master(con, aff)          # onto the master's grid (see mattearms.py)
    h2, w2 = con.shape
    H, W = 2 * h2, 2 * w2
    un = lin(tifffile.imread(upath)[:H, :W])
    lev = nits(un).reshape(h2, 2, w2, 2).mean((1, 3))
    m = build(con, T, r, lev, Lh)
    if Lh > 0:
        tag = f"{tag}-hyb{Lh:g}"
    mm = np.repeat(np.repeat(m, 2, 0), 2, 1).astype(np.float32)
    soft = cv2.GaussianBlur(mm, (0, 0), 1.0)
    today = lin(tifffile.imread(tpath)[:H, :W])
    out = un * soft[..., None]
    tifffile.imwrite(os.path.join(od, f"{tag}-matted.tiff"), enc(out), compression="zlib")
    n_un, n_today, n_out = nits(un), nits(today), nits(out)
    hard = mm > 0.5
    dist = cv2.distanceTransform((~hard).astype(np.uint8), cv2.DIST_L2, 5)
    L = [f"{tag}: T {T}, r {r} plane px, level union over {Lh} nit (0: none); matte covers {hard.mean() * 100:.1f} % of the frame"]
    L.append("distance px | today mean nits, share > 0 | matted mean nits, share > 0 | unkeyed mean nits")
    rows = {}
    for a, b in BINS:
        s = (dist >= a) & (dist <= b)
        if not s.any():
            continue
        rows[f"{a}-{b}"] = (float(n_today[s].mean()), float((n_today[s] > 0).mean()), float(n_out[s].mean()),
                            float((n_out[s] > 1e-6).mean()), float(n_un[s].mean()))
        v = rows[f"{a}-{b}"]
        L.append(f"{a}-{b if b < 10 ** 6 else 'inf'} | {v[0]:.4f}, {v[1]:.3f} | {v[2]:.4f}, {v[3]:.3f} | {v[4]:.4f}")
    # risk: what the matte cuts that was visible
    cut = (soft < 0.5) & (n_un > 0.5)
    lab, n = ndi.label(cut)
    L.append(f"matte cuts {cut.sum()} px over 0.5 nit unkeyed in {n} components")
    comps = []
    if n:
        sizes = ndi.sum(cut, lab, np.arange(1, n + 1))
        peaks = ndi.maximum(n_un, lab, np.arange(1, n + 1))
        objs = ndi.find_objects(lab)
        order = np.argsort(-sizes)
        for i in order[:12]:
            sl = objs[i]
            comps.append(dict(area=int(sizes[i]), peak_nits=float(peaks[i]), y=int(sl[0].start), x=int(sl[1].start),
                              h=int(sl[0].stop - sl[0].start), w=int(sl[1].stop - sl[1].start)))
            L.append(f"   component area {int(sizes[i])} px, peak {peaks[i]:.2f} nits, at ({sl[1].start}, {sl[0].start}) "
                     f"size {sl[1].stop - sl[1].start} x {sl[0].stop - sl[0].start}")
    for th in (2.0, 5.0, 20.0):
        L.append(f"matte cuts {int(((soft < 0.5) & (n_un > th)).sum())} px over {th} nit unkeyed")
    keyed = (n_today == 0).mean() > 0.2
    if keyed:
        kc = (n_today == 0) & (n_un > 0.5)
        L.append(f"today's key zeroes {int(kc.sum())} px over 0.5 nit unkeyed "
                 f"({int(((n_today == 0) & (n_un > 2)).sum())} over 2 nit, {int(((n_today == 0) & (n_un > 5)).sum())} over 5)")
        both = kc & (soft < 0.5)
        L.append(f"   of which the matte also cuts {int(both.sum())}")
    open(os.path.join(od, f"{tag}-matte.txt"), "w").write("\n".join(L) + "\n")
    json.dump(dict(rows=rows, comps=comps), open(os.path.join(od, f"{tag}-matte.json"), "w"), indent=1)
    np.save(os.path.join(od, f"{tag}-matte-plane.npy"), m)
    print("\n".join(L))


if __name__ == "__main__":
    main()
